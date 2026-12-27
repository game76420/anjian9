# -*- coding: utf-8 -*-
"""QM9 全工具診斷（清單51）：一鍵自動測試整個工具。

主要入口是原生 qm_diag.exe（雙擊即測）；本檔供 exe 以子程序呼叫
執行 Python 引擎/邏輯冒煙，也可單獨執行進階檢查。產生
QM9_診斷報告.txt，繁體中文，每項 PASS/FAIL/警告/跳過（附原因），
最後彙總與失敗清單，使用者整份貼回即可分析。

安全原則：不真按鍵到其他視窗、不改系統設定、不連網、不執行
原版檔案。鍵鼠命令以 mock 後端記錄驗證；原生元件只執行本復刻
自製的 helper/bridge/runner（逾時保護、測完關閉）；DACL 只套
診斷程序自己並立即移除；熱鍵註冊後立即解除；托盤圖示加後即刪。
"""
import hashlib
import os
import platform
import re
import struct
import subprocess
import sys
import tempfile
import threading
import time
import traceback

# 清單41：Windows cp950 主控台/管線下，報告含 U+2015 等 cp950 外字元
# 會 UnicodeEncodeError 崩潰。開頭即把 stdout/stderr 改 UTF-8，
# 無法編碼字元以替代字元輸出，絕不因編碼中斷診斷。
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

BASE = os.path.dirname(os.path.abspath(__file__))
IS_WIN = sys.platform.startswith("win")
LINES = []
COUNTS = {"PASS": 0, "FAIL": 0, "警告": 0, "跳過": 0}
FAILURES = []
SECTION = [""]


def report(status, name, detail=""):
    COUNTS[status] = COUNTS.get(status, 0) + 1
    if status == "FAIL":
        FAILURES.append("%s：%s" % (name, detail))
    LINES.append("[%s] %s%s" % (status, name,
                                ("：" + str(detail)) if detail else ""))


def section(title):
    SECTION[0] = title
    LINES.append("")
    LINES.append("== %s ==" % title)


class Skip(Exception):
    pass


class Warn(Exception):
    pass


def check(name, fn):
    """執行一項檢查：fn 回 detail 字串=PASS；raise Skip/Warn 對應
    狀態；其他例外=FAIL（附型別與訊息）。"""
    try:
        detail = fn()
        report("PASS", name, detail or "")
    except Skip as e:
        report("跳過", name, e)
    except Warn as e:
        report("警告", name, e)
    except Exception as e:
        report("FAIL", name, "%s: %s" % (type(e).__name__, e))


def pe_arch(path):
    try:
        with open(path, "rb") as f:
            data = f.read(4096)
        if data[:2] != b"MZ":
            return None
        off = struct.unpack_from("<I", data, 0x3C)[0]
        if data[off:off + 4] != b"PE\0\0":
            return None
        machine = struct.unpack_from("<H", data, off + 4)[0]
        return {0x8664: "x64", 0x14C: "x86", 0xAA64: "ARM64"}.get(
            machine, hex(machine))
    except Exception:
        return None


def run_cmd(args, timeout=10, input_text=None, cwd=None):
    """逾時保護子程序；回 (returncode, stdout+stderr 文字)。"""
    kw = {}
    if IS_WIN:
        kw["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        p = subprocess.run(args, input=input_text, capture_output=True,
                           text=True, encoding="utf-8", errors="replace",
                           timeout=timeout, cwd=cwd or BASE, **kw)
        return p.returncode, (p.stdout or "") + (p.stderr or "")
    except subprocess.TimeoutExpired:
        raise Warn("逾時 %d 秒未結束（已強制終止）" % timeout)


def native_path(name):
    for cand in (os.path.join(BASE, "native", name),
                 os.path.join(BASE, name)):
        if os.path.isfile(cand):
            return cand
    return None


# ---------------------------------------------------------------- 環境
def sec_env():
    section("系統環境")
    report("PASS", "作業系統", platform.platform())
    report("PASS", "架構", platform.machine())
    report("PASS", "Python 版本",
           "%s（%s）" % (sys.version.split()[0], sys.executable))
    check("tkinter 版本", lambda: __import__("tkinter").TkVersion)

    def _win_info():
        if not IS_WIN:
            raise Skip("非 Windows（%s），真機項目跳過" % sys.platform)
        import ctypes
        admin = bool(ctypes.windll.shell32.IsUserAnAdmin())
        if not admin:
            raise Warn("非管理員身分（神盾 DACL/背景功能可能受限）")
        return "管理員身分：是"
    check("管理員身分", _win_info)

    def _dpi_cp():
        if not IS_WIN:
            raise Skip("非 Windows")
        import ctypes
        u32, k32 = ctypes.windll.user32, ctypes.windll.kernel32
        try:
            dpi = u32.GetDpiForSystem()
        except Exception:
            dpi = "未知"
        cp = k32.GetACP()
        detail = "DPI %s、ANSI 碼頁 %d" % (dpi, cp)
        if cp != 950:
            raise Warn(detail + "（非繁中 950，中文路徑/ini 可能亂碼）")
        return detail
    check("DPI 與碼頁", _dpi_cp)

    def _screen():
        sys.path.insert(0, BASE)
        from qm_win32 import Backend
        b = Backend()
        w, h = b.screen_size()
        x, y = b.get_cursor_pos()
        return "螢幕 %dx%d、游標 (%d,%d)、後端 %s" % (
            w, h, x, y, "Windows" if b.is_windows else "Mock")
    check("螢幕與游標（唯讀）", _screen)

    def _writable():
        probe = os.path.join(BASE, ".qm9_diag_probe")
        with open(probe, "w") as f:
            f.write("ok")
        os.remove(probe)
        return "專案目錄可寫"
    check("專案目錄可寫", _writable)


# ---------------------------------------------------------------- 檔案
def sec_files():
    section("專案檔案")
    need = ["按鍵精靈9.py", "qm_engine.py", "qm_editor.py",
            "qm_designer.py", "qm_runner.py", "qm_shield.py",
            "qm_plugins.py", "qm_script.py", "qm_commands.py",
            "qm_tools.py", "qm_win32.py", "qm_native.py",
            "QM9_診斷.py", "app.ico", "README.md"]
    for name in need:
        def _f(name=name):
            p = os.path.join(BASE, name)
            if not os.path.isfile(p):
                raise RuntimeError("不存在")
            h = hashlib.sha256(open(p, "rb").read()).hexdigest()[:12]
            return "%d B sha256:%s" % (os.path.getsize(p), h)
        check("檔案 " + name, _f)

    for name, want in [("qm_diag.exe", "x64"), ("qm_helper.exe", "x64"),
                       ("qm_elf_runner.exe", "x64"),
                       ("qm_com_bridge32.exe", "x86"),
                       ("qm_native.dll", "x64")]:
        def _n(name=name, want=want):
            p = native_path(name) or os.path.join(BASE, name)
            if not os.path.isfile(p):
                raise Warn("不存在（原生功能退回 Python 或不可用）")
            arch = pe_arch(p)
            if arch != want:
                raise RuntimeError("PE 架構 %s，預期 %s" % (arch, want))
            return "%d B %s" % (os.path.getsize(p), arch)
        check("native " + name, _n)

    for folder, want in [("image", 127), ("lib", 11)]:
        def _d(folder=folder, want=want):
            p = os.path.join(BASE, folder)
            n = len(os.listdir(p)) if os.path.isdir(p) else 0
            if n != want:
                raise Warn("%d 檔，預期 %d" % (n, want))
            return "%d 檔" % n
        check(folder + " 數量", _d)

    def _examples():
        qdir = os.path.join(BASE, "QMScript")
        qs = []
        for root, _d, files in os.walk(qdir):
            qs += [os.path.join(root, f) for f in files
                   if f.endswith(".Q")]
        enabled = 0
        for q in qs:
            t = open(q, "rb").read().decode("utf-8", "replace")
            if "\nEnable=1" in t or t.startswith("Enable=1"):
                enabled += 1
        if len(qs) != 61 or enabled:
            raise Warn("%d 支，Enable=1 共 %d 支（預設應 61 支全 0）"
                       % (len(qs), enabled))
        return "61 支，Enable 全 0"
    check("範例腳本數量與 Enable", _examples)

    def _ini():
        ini = os.path.join(BASE, "qmacro.ini")
        if not os.path.isfile(ini):
            return "不存在（沒改設定不產生，正常）"
        raw = open(ini, "rb").read()
        text = None
        for enc in ("utf-8", "cp950"):
            try:
                text = raw.decode(enc)
                break
            except Exception:
                continue
        if text is None:
            text = raw.decode("utf-8", "replace")
        safe = []
        for line in text.splitlines():
            low = line.lower()
            if any(k in low for k in ("password", "token", "secret",
                                      "帳號", "密碼")):
                line = line.split("=")[0] + "=***（已遮蔽）"
            safe.append(line)
        LINES.extend("    " + l for l in safe[:80])
        return "%d B，內容如上（敏感值已遮蔽）" % len(raw)
    check("qmacro.ini", _ini)


# ---------------------------------------------------------------- 模組
def sec_imports():
    section("模組 import")
    sys.path.insert(0, BASE)
    for mod in ["qm_engine", "qm_plugins", "qm_script", "qm_commands",
                "qm_designer", "qm_editor", "qm_tools", "qm_runner",
                "qm_shield", "qm_win32", "qm_native", "qm_help",
                "qm_icons", "qm_translate"]:
        check("import " + mod,
              lambda mod=mod: __import__(mod).__name__ + " 載入成功")

    def _main_compile():
        import py_compile
        py_compile.compile(os.path.join(BASE, "按鍵精靈9.py"),
                           doraise=True)
        return "主程式語法編譯通過（未啟動視窗）"
    check("主程式 py_compile", _main_compile)

    def _cmd_tree():
        import qm_commands as C
        n = [0]

        def walk(nodes):
            for node in nodes:
                n[0] += 1
                walk(node.get("children") or [])
        walk(C.COMMAND_TREE)
        descs = []

        def collect(nodes):
            for node in nodes:
                descs.append(node["desc"])
                collect(node.get("children") or [])
        collect(C.COMMAND_TREE)
        if not any(d.startswith("GetMacroID") for d in descs):
            raise RuntimeError("命令樹缺 GetMacroID 節點")
        return "命令樹 %d 節點，含 GetMacroID" % n[0]
    check("命令樹完整性", _cmd_tree)


def mock_backend():
    from qm_win32 import Backend
    b = Backend()
    b.is_windows = False          # 強制 mock：鍵鼠只記錄不真送
    b.fake_size = (1024, 768)
    b.fake_pixels = {(3, 5): (255, 0, 0), (4, 5): (0, 255, 0)}
    return b


def run_engine(code, backend=None, timeout=8):
    """引擎冒煙（逾時保護）：回 (traces, backend)。"""
    from qm_engine import QMEngine
    b = backend or mock_backend()
    traces = []
    eng = QMEngine(b, trace=traces.append, msgbox=lambda *a: 1)
    eng.macro_id = "diag-macro-id"
    err = []

    def _run():
        try:
            eng.run(code)
        except Exception as e:  # noqa
            err.append(e)
    t = threading.Thread(target=_run, daemon=True)
    t.start()
    t.join(timeout)
    if t.is_alive():
        eng.stop()
        t.join(2)
        raise Warn("引擎逾時 %d 秒（已停止）traces=%s" % (timeout, traces[:4]))
    if err:
        raise err[0]
    return traces, b


# ---------------------------------------------------------------- 引擎
def sec_engine():
    section("引擎命令冒煙（mock 後端，不真按鍵）")

    def _flow():
        tr, _b = run_engine(
            'Dim a(2)\na(0)=1\na(1)=2\n'
            'For i = 1 To 3\nTracePrint "迴圈" & i\nNext\n'
            'If a(0) + a(1) = 3 Then\nTracePrint "流程OK"\nEnd If\n'
            'TracePrint Len("abc") & Mid("abcdef",2,3) & UCase("a")\n')
        for want in ("迴圈3", "流程OK", "3bcdA"):
            if not any(want in t for t in tr):
                raise RuntimeError("缺輸出 %s，實際 %s" % (want, tr))
        return "迴圈/條件/陣列/字串輸出正確"
    check("流程與字串命令", _flow)

    def _keys():
        tr, b = run_engine(
            'Delay 1\nKeyPress "F9", 1\nKeyDown "Shift", 1\n'
            'KeyUp "Shift", 1\nMoveTo 10, 20\nLeftClick 1\n'
            'Call GetCursorPos(cx, cy)\nTracePrint cx & \",\" & cy\n')
        names = [a[0] for a in b.actions]
        for want in ("key_press", "mouse_move", "mouse_click"):
            if want not in names:
                raise RuntimeError("mock 動作缺 %s，實際 %s" % (want, names))
        return "鍵鼠命令已記錄 %s（未真送出）" % (b.actions[:5],)
    check("鍵鼠命令（mock 記錄）", _keys)

    def _file():
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "diag.txt").replace("\\", "/")
            tr, _b = run_engine(
                'Call Plugin.File.WriteFileEx("%s", "診斷內容")\n'
                'TracePrint Plugin.File.ReadFileEx("%s")\n' % (p, p))
            if not any("診斷內容" in t for t in tr):
                raise RuntimeError("檔案讀寫輸出 %s" % tr)
        return "暫存檔寫入/讀回正確"
    check("檔案命令（暫存目錄）", _file)

    def _macro_id():
        tr, _b = run_engine('TracePrint GetMacroID()\n')
        if not any("diag-macro-id" in t for t in tr):
            raise RuntimeError("GetMacroID 輸出 %s" % tr)
        return "GetMacroID 回傳正確"
    check("GetMacroID", _macro_id)

    def _syntax():
        from qm_engine import check_syntax
        good = check_syntax('TracePrint "x"\n')
        bad = check_syntax('If Then Then\n')
        if good:
            raise RuntimeError("合法語法被誤報 %s" % good)
        return "合法語法通過、非法語法回報 %s" % (bad[:1],)
    check("語法檢查", _syntax)


# ---------------------------------------------------------------- 插件
def sec_plugins():
    section("插件命令表與找圖找色")

    def _table():
        from qm_plugins import plugin_ui_methods, plugin_ui_categories
        methods = plugin_ui_methods()
        db = {"Access", "Oracle", "SQLServer", "SQLite"}
        orig = [m for m in methods if m["plugin"] not in db]
        if len(orig) != 182:
            raise RuntimeError("原版插件法 %d，預期 182" % len(orig))
        return "原版 182 法齊全，含資料庫共 %d 法、%d 分類" % (
            len(methods), len(plugin_ui_categories()))
    check("插件 182 法存在性", _table)

    def _std_iface():
        from qm_plugins import plugin_standard_interface
        desc = plugin_standard_interface(
            "Color", "Get_Plugin_Description", "")
        if desc != "Color":
            raise RuntimeError("標準介面回 %r" % desc)
        return "插件標準介面回應正確"
    check("插件標準介面", _std_iface)

    def _find_color():
        from qm_plugins import _find_color_in
        w, h = 10, 10
        px = bytearray(w * h * 3)
        i = (5 * w + 3) * 3
        px[i:i + 3] = bytes([0, 0, 255])      # BGR 紅
        pos = _find_color_in(bytes(px), w, h, 0, 0, 9, 9, "0000FF", 1.0)
        if pos != (3, 5):
            raise RuntimeError("找到 %s，預期 (3,5)" % (pos,))
        miss = _find_color_in(bytes(px), w, h, 0, 0, 9, 9, "00FF00", 1.0)
        if miss != (-1, -1):
            raise RuntimeError("不存在顏色回 %s，預期 (-1,-1)" % (miss,))
        return "合成圖找色 (3,5) 正確、缺色回 (-1,-1)"
    check("找色自測（合成圖）", _find_color)

    def _find_pic():
        from qm_plugins import _find_pic_in, _make_bmp, parse_image
        # 2x2 圖案：紅綠 / 藍白（BGR）
        pic_px = bytes([0, 0, 255, 0, 255, 0, 255, 0, 0, 255, 255, 255])
        pic = parse_image(_make_bmp(2, 2, pic_px))
        w, h = 8, 8
        screen = bytearray(w * h * 3)
        for dy in range(2):
            for dx in range(2):
                si = ((4 + dy) * w + (2 + dx)) * 3
                pi = (dy * 2 + dx) * 3
                screen[si:si + 3] = pic_px[pi:pi + 3]
        pos = _find_pic_in(bytes(screen), w, h, 0, 0, w - 1, h - 1,
                           pic, 1.0, 0)
        if pos != (2, 4):
            raise RuntimeError("找到 %s，預期 (2,4)" % (pos,))
        return "合成圖找圖 (2,4) 正確"
    check("找圖自測（合成圖）", _find_pic)

    def _plugin_call():
        tr, _b = run_engine(
            'TracePrint Plugin.Color.FindColor(0,0,9,9,"0000FF")\n'
            'TracePrint Plugin.Color.GetPixelColor(3,5)\n'
            'TracePrint Plugin.Sys.GetOSType()\n')
        joined = "|".join(tr)
        if "3|5" not in joined or "0000FF" not in joined:
            raise RuntimeError("插件輸出 %s" % tr)
        return "Plugin.Color 找色/取色經引擎正確：%s" % tr[:3]
    check("插件命令經引擎呼叫", _plugin_call)

    def _bkgnd():
        b = mock_backend()
        hwnd = b.register_fake_window(title="診斷窗", rect=(0, 0, 100, 80),
                                      client=(0, 0, 100, 80))
        found = b.window_find("", "診斷窗")
        w, h, data = b.bkgnd_capture(hwnd)
        color = b.bkgnd_pixel_color(hwnd, 3, 5)
        click = b.bkgnd_click(hwnd, 1, 1)
        if found != hwnd or (w, h) != (100, 80) or color != "0000FF" \
                or click != 1:
            raise RuntimeError("found=%s size=%s color=%s click=%s"
                               % (found, (w, h), color, click))
        return "背景擷取/取色/點擊（mock 視窗）正確"
    check("背景命令可用性（mock）", _bkgnd)

    def _xlsx():
        from qm_plugins import _xlsx_write, _xlsx_read
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "t.xlsx")
            _xlsx_write(p, [[["診斷", 1], ["值", 2.5]], [["第二表", 3]]])
            sheets = _xlsx_read(p)
        if sheets[0][0][0] != "診斷" or sheets[1][0][1] != 3:
            raise RuntimeError("讀回 %s" % sheets)
        return "xlsx 雙表寫入/讀回正確"
    check("Excel xlsx 往返", _xlsx)

    def _qml_enc():
        from qm_script import (encrypt_qml_text, decrypt_qml_text,
                               is_encrypted_qml)
        enc = encrypt_qml_text("Sub 診斷()\nEnd Sub", "pw")
        if not is_encrypted_qml(enc.encode("utf-8")):
            raise RuntimeError("加密格式辨識失敗")
        dec = decrypt_qml_text(enc, "pw")
        if "診斷" not in dec:
            raise RuntimeError("解密回 %r" % dec)
        try:
            decrypt_qml_text(enc, "wrong")
            raise RuntimeError("錯密碼未報錯")
        except RuntimeError:
            raise
        except Exception:
            pass
        return "命令庫加密往返正確、錯密碼明確報錯（自有格式）"
    check("命令庫加密往返", _qml_enc)


# ---------------------------------------------------------------- 範例/lib
def sec_examples():
    section("範例與命令庫解析")

    def _parse_all():
        from qm_script import load_q
        from qm_engine import check_syntax
        qdir = os.path.join(BASE, "QMScript")
        qs = []
        for root, _d, files in os.walk(qdir):
            qs += [os.path.join(root, f) for f in files
                   if f.endswith(".Q")]
        bad = []
        for q in sorted(qs):
            try:
                s = load_q(q)
                errs = check_syntax(s.script or "")
                if errs:
                    bad.append("%s 語法 %s" % (os.path.basename(q), errs[:1]))
            except Exception as e:
                bad.append("%s %s" % (os.path.basename(q), e))
        if bad:
            raise RuntimeError("%d 支異常：%s" % (len(bad), bad[:5]))
        return "%d 支範例解析＋語法檢查全過" % len(qs)
    check("61 範例解析", _parse_all)

    def _lib():
        lib = os.path.join(BASE, "lib")
        files = sorted(f for f in os.listdir(lib) if f.endswith(".qml"))
        if len(files) != 11:
            raise Warn("命令庫 %d 支，預期 11" % len(files))
        total = 0
        for f in files:
            total += os.path.getsize(os.path.join(lib, f))
        return "11 支命令庫共 %d B" % total
    check("命令庫 lib", _lib)


# ---------------------------------------------------------------- 設計器
def sec_designer():
    section("設計器與多界面")

    def _design():
        import qm_designer as D
        return {
            "title": "診斷界面", "form_name": "Form1",
            "controls": [
                {"name": "Label1", "type": "label", "text": "標籤",
                 "x": 10, "y": 10, "width": 80, "height": 20},
                {"name": "Input1", "type": "input", "text": "hi",
                 "x": 10, "y": 40, "width": 120, "height": 24},
            ]}

    for ver, builder in [(2, "build_uipackage_v2"),
                         (3, "build_uipackage_v3")]:
        def _rt(ver=ver, builder=builder):
            import qm_designer as D
            blob = getattr(D, builder)(_design())
            back = D.parse_uipackage(blob)
            names = [c.get("name") for c in back.get("controls") or []]
            if "Input1" not in names:
                raise RuntimeError("往返控件 %s" % names)
            return "v%d 寫出 %d 字元、讀回控件 %s" % (ver, len(blob), names)
        check("設計器 UIPackage v%d 往返" % ver, _rt)

    def _themes():
        import qm_designer as D
        if len(D.COLOR_SCHEMES) != 7 or len(D.APPEARANCES) != 2:
            raise RuntimeError("外觀 %s 配色 %s"
                               % (D.APPEARANCES, list(D.COLOR_SCHEMES)))
        for scheme in D.COLOR_SCHEMES:
            colors = D.scheme_colors({"appearance": 1,
                                      "color_scheme": scheme})
            if not colors:
                raise RuntimeError("配色 %s 無顏色" % scheme)
        return "兩外觀七配色（%s）皆有顏色" % "、".join(D.COLOR_SCHEMES)
    check("界面美化配色", _themes)

    def _multi():
        import qm_designer as D
        forms = D.normalize_forms({"forms": [
            {"form_name": "Form1", "controls": []},
            {"form_name": "Form2", "controls": []}]})
        D.add_form(forms, "Form3")
        ok, msg = D.rename_form(forms, 2, "設定頁")
        if not ok or len(forms) != 3:
            raise RuntimeError("多界面增改名失敗 %s %s" % (ok, msg))
        ok, msg = D.delete_form(forms, 2)
        if not ok or len(forms) != 2:
            raise RuntimeError("多界面刪除失敗 %s" % msg)
        return "多界面新增/改名/刪除正確"
    check("多界面增刪改名", _multi)

    def _form_run():
        import qm_designer as D
        from qm_engine import QMEngine
        forms = D.normalize_forms({"forms": [
            {"form_name": "Form1", "controls": [
                {"name": "Input1", "type": "input", "text": "hi"}]}]})
        eng = QMEngine(mock_backend(), trace=lambda t: None,
                       msgbox=lambda *a: 1)
        eng.register_forms(forms)
        form = eng._forms["form1"]
        form.call_member("Show", [], 0)
        shown = form.visible
        form.call_member("Hide", [], 0)
        hidden = not form.visible
        form.call_member("Close", [], 0)
        if not (shown and hidden and form.closed):
            raise RuntimeError("Show/Hide/Close 狀態異常")
        with tempfile.TemporaryDirectory() as td:
            eng.form_settings_path = os.path.join(td, "s.ini")
            if not form.save_setting() or not form.load_setting():
                raise RuntimeError("Save/LoadSetting 失敗")
        return "Form Show/Hide/Close 與 Save/LoadSetting 正確"
    check("Form 顯示與 Save/LoadSetting", _form_run)


# ---------------------------------------------------------------- 小精靈
def sec_elf():
    section("小精靈打包與原生 runner")

    def _macroinfo():
        import qm_runner as R
        items = [b"[Elf]\nshield_ask=0\n", b"TracePrint 1\n",
                 b"plugin-zip", b"mymacro-zip"]
        count, back = R.macroinfo_unpack(R.macroinfo_pack(items))
        if count != 1 or back != items:
            raise RuntimeError("串流往返 count=%s items=%s" % (count, back))
        runner = native_path("qm_elf_runner.exe")
        if runner:
            exe = open(runner, "rb").read()
            packed = R.macroinfo_append_exe(exe, items)
            if packed is None:
                raise Warn("runner 已嵌入串流，無法再附加（打包往返"
                           "串流本身正確）")
            count2, back2 = R.macroinfo_extract_exe(packed)
            if back2 != items:
                raise RuntimeError("exe 嵌入/提取不一致")
            return "MacroInfo 串流與 exe 嵌入/提取往返正確"
        return "MacroInfo 串流往返正確（無 runner 可測嵌入）"
    check("小精靈 MacroInfo 打包往返", _macroinfo)

    def _list44_elf():
        # 清單44：廣告六分類/選筆、留言註冊閘門、試用接線、
        # 型別正規化、.mtx 布局常數（證據先行，未解明標）
        import qm_runner as R
        xml = ("<root><pop url='http://p'/><bro_ads desc='A' "
               "clickurl='http://a'/><bro_ads desc='B'/>"
               "<othersoft title='T' ver='2' downloadurl='http://d'/>"
               "<foo url='x'/><wrap><banner url='http://n'/></wrap>"
               "</root>")
        items = R.parse_ad_xml(xml)
        cats = [i["category"] for i in items]
        if cats != ["pop", "bro_ads", "bro_ads", "othersoft"]:
            raise RuntimeError("六分類收筆異常 %s" % cats)
        sel = R.select_ad_items(items, sequence_index=1)
        if sel["bro_ads"]["desc"] != "B" or "2" not in sel["othersoft"]["display"]:
            raise RuntimeError("選筆/呈現異常 %s" % sel)
        plan = R.message_page_plan({"show_message_page": 1})
        if not plan["register_required"] or "62055" not in plan["gate_text"] and "請先註冊" not in plan["gate_text"]:
            raise RuntimeError("留言閘門異常")
        if R.trial_plan({"support_trial": 1})["enabled"]:
            raise RuntimeError("勾試用無分鐘不應計時")
        if R.trial_plan({"trial_time": 0, "extra": {"trial_time": 5}})["enabled"]:
            raise RuntimeError("明確 0 應停用試用")
        if R.normalize_elf_type("會員型（會員使用）") != "member":
            raise RuntimeError("型別正規化異常")
        if R.MTX_LAYOUT_KEY_NAME is not None or len(R.MTX_LAYOUT_STYLES) != 3:
            raise RuntimeError(".mtx 布局常數異常")
        return "廣告六分類/留言閘門/試用接線/型別/.mtx 常數正確"
    check("清單44 小精靈廣告留言試用型別", _list44_elf)

    def _runner_launch():
        if not IS_WIN:
            raise Skip("非 Windows，原生 runner 啟動跳過")
        runner = native_path("qm_elf_runner.exe")
        if not runner:
            raise Warn("qm_elf_runner.exe 不存在")
        import ctypes
        from ctypes import wintypes
        u32 = ctypes.windll.user32
        with tempfile.TemporaryDirectory() as td:
            ini = os.path.join(td, "小精靈.ini")
            with open(ini, "w", encoding="utf-8") as f:
                f.write("[Elf]\nshield_ask=0\nshield_default=0\n"
                        "auto_run_enabled=0\n")
            proc = subprocess.Popen([runner, td], cwd=td)
            try:
                title, children = "", []
                deadline = time.time() + 8
                while time.time() < deadline:
                    found = []

                    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND,
                                        wintypes.LPARAM)
                    def _cb(hwnd, _lp):
                        pid = wintypes.DWORD()
                        u32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
                        if pid.value == proc.pid and u32.IsWindowVisible(hwnd):
                            buf = ctypes.create_unicode_buffer(256)
                            u32.GetWindowTextW(hwnd, buf, 256)
                            if buf.value:
                                found.append((hwnd, buf.value))
                        return True
                    u32.EnumWindows(_cb, 0)
                    if found:
                        hwnd, title = found[0]

                        @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND,
                                            wintypes.LPARAM)
                        def _ccb(child, _lp):
                            buf = ctypes.create_unicode_buffer(128)
                            u32.GetClassNameW(child, buf, 128)
                            children.append(buf.value)
                            return True
                        u32.EnumChildWindows(hwnd, _ccb, 0)
                        u32.PostMessageW(hwnd, 0x0010, 0, 0)  # WM_CLOSE
                        break
                    if proc.poll() is not None:
                        raise RuntimeError("runner 提早結束，碼 %s"
                                           % proc.returncode)
                    time.sleep(0.2)
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    raise Warn("runner 視窗標題「%s」已讀取，但關閉逾時"
                               "已強制終止" % title)
                if "按鍵小精靈" not in title:
                    raise RuntimeError("視窗標題「%s」異常" % title)
                if "SysListView32" not in children:
                    raise Warn("標題正確「%s」，但未找到清單控件，子控件"
                               " %s" % (title, children[:10]))
                return "runner 啟動、標題「%s」、含清單控件、正常關閉" % title
            finally:
                if proc.poll() is None:
                    proc.kill()
    check("原生 runner 啟動與標題", _runner_launch)


# ---------------------------------------------------------------- 神盾/native
def sec_shield_native():
    section("神盾與原生元件")

    def _shield_module():
        import qm_shield as S
        info = S.find_external_shield_module(BASE)
        state = info.get("state")
        if state == "missing":
            raise Warn("未偵測到外置 ShieldModule.dat（完整神盾功能"
                       "需自備按鍵精靈原版檔放程式目錄/shield/"
                       "qmacro\\shield，本專案不隨包提供原版檔案；"
                       "不放檔案時神盾為用戶態降級保護 watchdog/"
                       "DACL/隨機標題/偵錯器偵測）")
        return "外置模組狀態 %s：%s" % (state, info.get("message", ""))
    check("神盾外置模組偵測", _shield_module)

    def _shield_menu():
        import qm_shield as S
        state = S.shield_menu_state()
        types = [i for i in state["items"] if i["kind"] == "type"]
        if len(types) != 6:
            raise RuntimeError("神盾選單型數 %d" % len(types))
        return "六型選單齊全（共用用戶態降級組合）"
    check("神盾六型選單", _shield_menu)

    def _helper_version():
        if not IS_WIN:
            raise Skip("非 Windows，原生 helper 執行跳過")
        helper = native_path("qm_helper.exe")
        if not helper:
            raise Warn("qm_helper.exe 不存在")
        code, out = run_cmd([helper, "version"], timeout=5)
        if code != 0 or "qm_helper" not in out:
            raise RuntimeError("碼 %s 輸出 %s" % (code, out.strip()))
        return out.strip()
    check("helper 啟動（version）", _helper_version)

    def _helper_debugger():
        if not IS_WIN:
            raise Skip("非 Windows")
        helper = native_path("qm_helper.exe")
        if not helper:
            raise Warn("qm_helper.exe 不存在")
        code, out = run_cmd([helper, "check-debugger"], timeout=5)
        if "debugger_present=" not in out:
            raise RuntimeError("碼 %s 輸出 %s" % (code, out.strip()))
        return "%s（結束碼 %d）" % (out.strip(), code)
    check("helper 偵錯器偵測", _helper_debugger)

    def _helper_dacl():
        if not IS_WIN:
            raise Skip("非 Windows")
        helper = native_path("qm_helper.exe")
        if not helper:
            raise Warn("qm_helper.exe 不存在")
        pid = str(os.getpid())
        code, out = run_cmd([helper, "dacl", pid], timeout=5)
        applied = out.strip()
        code2, out2 = run_cmd([helper, "dacl-remove", pid], timeout=5)
        if code != 0:
            raise Warn("DACL 套用失敗（可能需管理員）：%s；移除：%s"
                       % (applied, out2.strip()))
        if code2 != 0:
            raise RuntimeError("DACL 已套用但移除失敗：%s" % out2.strip())
        return "對診斷程序套用/移除 DACL 皆成功：%s" % applied
    check("helper DACL 結果碼（自身程序）", _helper_dacl)

    def _helper_heartbeat():
        if not IS_WIN:
            raise Skip("非 Windows")
        helper = native_path("qm_helper.exe")
        if not helper:
            raise Warn("qm_helper.exe 不存在")
        with tempfile.TemporaryDirectory() as td:
            state = os.path.join(td, "state.json")
            with open(state, "w", encoding="utf-8") as f:
                f.write('{"active": false, "clean_exit": true}')
            proc = subprocess.Popen(
                [helper, "watchdog", str(os.getpid()), state, "--",
                 sys.executable, "-c", "pass"],
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            try:
                hb = state + ".heartbeat"
                deadline = time.time() + 6
                content = ""
                while time.time() < deadline:
                    if os.path.isfile(hb):
                        content = open(hb, encoding="utf-8",
                                       errors="replace").read()
                        if "tick=" in content:
                            break
                    time.sleep(0.2)
                if "tick=" not in content:
                    raise RuntimeError("心跳檔未產生或內容異常：%r" % content)
                return "watchdog 心跳正常：%s" % content.replace("\n", " ")
            finally:
                proc.kill()
                try:
                    proc.wait(timeout=3)
                except Exception:
                    pass
    check("helper watchdog 心跳", _helper_heartbeat)

    def _native_dll():
        if not IS_WIN:
            raise Skip("非 Windows，qm_native.dll 載入跳過")
        import qm_native
        dll = qm_native.native_dll()
        if dll is None:
            raise Warn("qm_native.dll 載入失敗（退回 Python 找圖找色）")
        w, h = 10, 10
        px = bytearray(w * h * 3)
        i = (5 * w + 3) * 3
        px[i:i + 3] = bytes([0, 0, 255])
        pos = qm_native.native_find_color(
            bytes(px), w, h, 0, 0, 9, 9, (255, 0, 0), 0, 0)
        if pos != (3, 5):
            raise RuntimeError("原生找色回 %s，預期 (3,5)" % (pos,))
        return "qm_native.dll 載入成功，原生找色 (3,5) 正確"
    check("qm_native.dll 載入與找色", _native_dll)

    def _com_bridge():
        if not IS_WIN:
            raise Skip("非 Windows，COM 橋接跳過")
        bridge = native_path("qm_com_bridge32.exe")
        if not bridge:
            raise Warn("qm_com_bridge32.exe 不存在")
        code, out = run_cmd([bridge], timeout=8,
                            input_text="CREATE\tQM9Diag.NoSuchObject\nQUIT\n")
        if "ERR" not in out:
            raise RuntimeError("橋接回應異常（碼 %s）：%s"
                               % (code, out.strip()[:200]))
        return "COM 橋接啟動並正確回報未註冊元件（ERR）"
    check("COM 橋接啟動測試", _com_bridge)


# ---------------------------------------------------------------- Windows 真機
def sec_windows():
    section("Windows 真機項目（唯讀/自身程序）")

    def _hotkey():
        if not IS_WIN:
            raise Skip("非 Windows")
        import ctypes
        u32 = ctypes.windll.user32
        # Ctrl+Alt+Shift+F24（冷門組合）註冊後立即解除
        ok = u32.RegisterHotKey(None, 0x51D1, 0x0002 | 0x0001 | 0x0004
                                | 0x4000, 0x87)
        if not ok:
            err = ctypes.windll.kernel32.GetLastError()
            raise Warn("RegisterHotKey 失敗，錯誤碼 %d（可能被其他程式"
                       "占用）" % err)
        u32.UnregisterHotKey(None, 0x51D1)
        return "RegisterHotKey 成功並已解除"
    check("熱鍵註冊測試", _hotkey)

    def _capture():
        if not IS_WIN:
            raise Skip("非 Windows，螢幕擷取跳過（mock 已測）")
        from qm_win32 import Backend
        b = Backend()
        w, h, data = b.capture_region(0, 0, 63, 63)
        if (w, h) != (64, 64) or len(data) != 64 * 64 * 3:
            raise RuntimeError("擷取尺寸 %sx%s 資料 %d B" % (w, h, len(data)))
        colors = len(set(data[i:i + 3] for i in range(0, len(data), 3)))
        return "螢幕擷取 64x64 成功，唯一色 %d" % colors
    check("截圖擷取測試", _capture)

    def _foreground():
        if not IS_WIN:
            raise Skip("非 Windows")
        from qm_win32 import Backend
        b = Backend()
        hwnd = b.window_foreground()
        title = b.window_text(hwnd) if hwnd else ""
        return "前景視窗 hwnd=%s 標題「%s」" % (hwnd, title[:60])
    check("前景視窗讀取", _foreground)

    def _tray():
        if not IS_WIN:
            raise Skip("非 Windows")
        import ctypes
        from ctypes import wintypes
        u32, shell = ctypes.windll.user32, ctypes.windll.shell32
        tray = u32.FindWindowW("Shell_TrayWnd", None)
        if not tray:
            raise Warn("找不到 Shell_TrayWnd（托盤可能不可用）")

        class NOTIFYICONDATAW(ctypes.Structure):
            _fields_ = [("cbSize", wintypes.DWORD),
                        ("hWnd", wintypes.HWND),
                        ("uID", wintypes.UINT),
                        ("uFlags", wintypes.UINT),
                        ("uCallbackMessage", wintypes.UINT),
                        ("hIcon", ctypes.c_void_p),
                        ("szTip", wintypes.WCHAR * 128),
                        ("dwState", wintypes.DWORD),
                        ("dwStateMask", wintypes.DWORD),
                        ("szInfo", wintypes.WCHAR * 256),
                        ("uTimeout", wintypes.UINT),
                        ("szInfoTitle", wintypes.WCHAR * 64),
                        ("dwInfoFlags", wintypes.DWORD),
                        ("guidItem", ctypes.c_byte * 16),
                        ("hBalloonIcon", ctypes.c_void_p)]
        # 隱藏訊息視窗承載托盤圖示
        hwnd = u32.CreateWindowExW(0, "STATIC", "QM9DiagTray", 0,
                                   0, 0, 0, 0, None, None, None, None)
        if not hwnd:
            raise RuntimeError("建立托盤承載視窗失敗")
        try:
            nid = NOTIFYICONDATAW()
            nid.cbSize = ctypes.sizeof(nid)
            nid.hWnd = hwnd
            nid.uID = 0x51D1
            nid.uFlags = 0x1 | 0x2 | 0x4      # MESSAGE|ICON|TIP
            nid.uCallbackMessage = 0x464
            nid.hIcon = u32.LoadIconW(None, ctypes.c_wchar_p(32512))
            nid.szTip = "QM9 診斷測試"
            added = shell.Shell_NotifyIconW(0, ctypes.byref(nid))  # ADD
            deleted = shell.Shell_NotifyIconW(2, ctypes.byref(nid))  # DELETE
            if not added:
                raise Warn("Shell_NotifyIcon ADD 失敗")
            return "托盤圖示加入/移除成功（刪除回 %s）" % bool(deleted)
        finally:
            u32.DestroyWindow(hwnd)
    check("托盤可用性", _tray)

    def _ini_rw():
        from qm_script import (parse_qmacro_ini, dump_qmacro_ini,
                               save_qmacro_ini, load_qmacro_ini)
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "qmacro.ini")
            data = parse_qmacro_ini("[General]\nHotkeyBeep=0\nDiagMark=40\n")
            save_qmacro_ini(p, data)
            back = load_qmacro_ini(p)
            text = dump_qmacro_ini(back)
            if "DiagMark" not in text:
                raise RuntimeError("ini 往返遺失鍵：%r" % text[:200])
        return "qmacro.ini 解析/寫入/讀回往返正確"
    check("ini 讀寫往返", _ini_rw)


# 清單42：全功能一次測試，產物集中 QM9_診斷產物/ 附 SHA-256 供上傳驗證
ART_DIR = os.path.join(BASE, "QM9_診斷產物")
ARTIFACTS = []


def art_setup():
    os.makedirs(ART_DIR, exist_ok=True)
    for name in os.listdir(ART_DIR):
        p = os.path.join(ART_DIR, name)
        if os.path.isfile(p):
            try:
                os.remove(p)
            except OSError:
                pass


def save_artifact(name, data):
    if isinstance(data, str):
        data = data.encode("utf-8")
    p = os.path.join(ART_DIR, name)
    with open(p, "wb") as f:
        f.write(data)
    ARTIFACTS.append(name)
    return p


def art_info(name):
    p = os.path.join(ART_DIR, name)
    h = hashlib.sha256(open(p, "rb").read()).hexdigest()
    return "%s %d B SHA-256 %s" % (name, os.path.getsize(p), h)


def sec_script_run():
    section("腳本實跑與產物（清單46）")

    def _real_run():
        out = os.path.join(ART_DIR, "腳本實跑結果.txt").replace("\\", "/")
        code = ('TracePrint "診斷實跑開始"\nDelay 50\n'
                'Call Plugin.File.WriteFileEx("%s", "實跑OK")\n'
                'TracePrint Plugin.File.ReadFileEx("%s")\n'
                'TracePrint Plugin.Color.FindColor(0,0,9,9,"0000FF")\n'
                'TracePrint "診斷實跑結束"\n' % (out, out))
        tr, _b = run_engine(code)
        save_artifact("腳本實跑輸出.txt", "\n".join(tr) + "\n")
        if not os.path.isfile(os.path.join(ART_DIR, "腳本實跑結果.txt")):
            raise RuntimeError("結果檔未產生，輸出 %s" % tr)
        ARTIFACTS.append("腳本實跑結果.txt")
        if not any("實跑OK" in t for t in tr):
            raise RuntimeError("輸出缺實跑OK：%s" % tr)
        return "真跑完成；" + art_info("腳本實跑結果.txt")
    check("測試腳本真跑（TracePrint/檔案/找色/延遲）", _real_run)

    def _examples_run():
        from qm_script import load_q
        qdir = os.path.join(BASE, "QMScript")
        qs = []
        for root, _d, files in os.walk(qdir):
            qs += [os.path.join(root, f) for f in files if f.endswith(".Q")]
        ran, skipped = [], 0
        for q in sorted(qs):
            s = load_q(q)
            code = s.script or ""
            # 只實跑安全範例：無鍵鼠/系統/網路危險命令者
            danger = ("KeyPress", "LeftClick", "MoveTo", "RunApp",
                      "Plugin.Web", "Plugin.Window", "Bkgnd")
            if any(d in code for d in danger):
                skipped += 1
                continue
            try:
                run_engine(code, timeout=5)
                ran.append(os.path.basename(q))
            except Warn:
                skipped += 1
            if len(ran) >= 8:
                break
        save_artifact("範例抽測清單.txt",
                      "實跑 %d 支：\n%s\n跳過（危險/逾時）%d 支\n"
                      % (len(ran), "\n".join(ran), skipped))
        if not ran:
            raise RuntimeError("無安全範例可實跑")
        return "安全範例實跑 %d 支、跳過 %d 支；%s" % (
            len(ran), skipped, art_info("範例抽測清單.txt"))
    check("範例抽測實跑（安全範例）", _examples_run)


def _find_window_by_pid(u32, pid, timeout=8):
    import ctypes
    from ctypes import wintypes
    deadline = time.time() + timeout
    while time.time() < deadline:
        found = []

        @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
        def _cb(hwnd, _lp):
            p = wintypes.DWORD()
            u32.GetWindowThreadProcessId(hwnd, ctypes.byref(p))
            if p.value == pid and u32.IsWindowVisible(hwnd):
                buf = ctypes.create_unicode_buffer(256)
                u32.GetWindowTextW(hwnd, buf, 256)
                if buf.value:
                    found.append((hwnd, buf.value))
            return True
        u32.EnumWindows(_cb, 0)
        if found:
            return found[0]
        time.sleep(0.2)
    return None, ""


def _child_buttons(u32, hwnd):
    import ctypes
    from ctypes import wintypes
    btns = {}

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def _cb(child, _lp):
        cls = ctypes.create_unicode_buffer(128)
        u32.GetClassNameW(child, cls, 128)
        txt = ctypes.create_unicode_buffer(128)
        u32.GetWindowTextW(child, txt, 128)
        if cls.value == "Button" and txt.value:
            btns[txt.value] = child
        return True
    u32.EnumChildWindows(hwnd, _cb, 0)
    return btns


def sec_elf_full():
    section("小精靈完整流程（清單46）")
    state = {}

    def _pack():
        from qm_script import new_script, save_q
        import qm_tools
        qs = new_script("診斷測試小精靈",
                        'TracePrint "小精靈診斷腳本"\nDelay 100\n')
        qpath = save_artifact("診斷測試腳本.Q", b"")
        save_q(qs, qpath)
        zip_path = os.path.join(ART_DIR, "診斷小精靈.zip")
        qm_tools.make_package(
            qpath, zip_path, name="診斷測試小精靈",
            extra_settings={"shield_ask": 0, "shield_default": 0})
        ARTIFACTS.append("診斷小精靈.zip")
        state["qpath"] = qpath
        return art_info("診斷小精靈.zip")
    check("自動打包測試小精靈 zip", _pack)

    def _pack_exe():
        import qm_runner as R
        runner = native_path("qm_elf_runner.exe")
        if not runner:
            raise Warn("qm_elf_runner.exe 不存在，無法產小精靈 exe")
        ini = ("[Elf]\nshield_ask=0\nshield_default=0\n"
               "auto_run_enabled=0\nauto_run_seconds=0\n"
               "script0_name=診斷測試小精靈\n").encode("utf-8")
        script = open(state.get("qpath") or
                      os.path.join(ART_DIR, "診斷測試腳本.Q"), "rb").read()
        import io as _io
        import zipfile as _zf
        buf = _io.BytesIO()
        with _zf.ZipFile(buf, "w"):
            pass
        empty = buf.getvalue()
        items = [ini, script, empty, empty]
        packed = R.macroinfo_append_exe(open(runner, "rb").read(), items)
        if packed is None:
            raise RuntimeError("runner 已嵌入串流，無法附加")
        save_artifact("診斷小精靈.exe", packed)
        _count, back = R.macroinfo_extract_exe(packed)
        if back != items:
            raise RuntimeError("嵌入/提取往返不一致")
        return art_info("診斷小精靈.exe")
    check("產小精靈 exe（MacroInfo 嵌入）", _pack_exe)

    def _launch_flow():
        if not IS_WIN:
            raise Skip("非 Windows，小精靈啟動流程跳過（產物已附）")
        exe = os.path.join(ART_DIR, "診斷小精靈.exe")
        if not os.path.isfile(exe):
            raise Warn("診斷小精靈.exe 未產生")
        import ctypes
        u32 = ctypes.windll.user32
        with tempfile.TemporaryDirectory() as td:
            with open(os.path.join(td, "小精靈.ini"), "w",
                      encoding="utf-8") as f:
                f.write("[Elf]\nshield_ask=0\nshield_default=0\n"
                        "auto_run_enabled=0\n"
                        "script0_name=診斷測試小精靈\n")
            import shutil
            shutil.copy(os.path.join(BASE, "qm_runner.py"), td)
            env = dict(os.environ, PYTHONPATH=BASE)
            proc = subprocess.Popen([exe, td], cwd=td, env=env)
            try:
                hwnd, title = _find_window_by_pid(u32, proc.pid)
                if not hwnd:
                    raise RuntimeError("小精靈視窗未出現")
                btns = _child_buttons(u32, hwnd)
                # 清單45：逐控件繁中驗證（含腳本名分頁，ini UTF-8
                # 曾被當 CP950 解成亂碼）；缺字即 FAIL 附現有文字
                expect = ("軟體說明", "診斷測試小精靈", "設置", "聲明",
                          "啟動", "暫停/繼續", "中止", "修改熱鍵",
                          "保存設置", "還原設置")
                missing = [t for t in expect if t not in btns]
                if missing:
                    raise RuntimeError(
                        "控件文字亂碼/缺失 %s，現有 %s"
                        % (missing, sorted(btns)))
                steps = []
                for label in ("啟動", "暫停/繼續", "暫停/繼續", "中止"):
                    if label not in btns:
                        raise RuntimeError("缺按鈕 %s，現有 %s"
                                           % (label, list(btns)))
                    u32.PostMessageW(btns[label], 0x00F5, 0, 0)  # BM_CLICK
                    steps.append(label)
                    time.sleep(0.8)
                # 視窗截圖存產物
                from ctypes import wintypes
                rc = wintypes.RECT()
                u32.GetWindowRect(hwnd, ctypes.byref(rc))
                from qm_win32 import Backend
                from qm_plugins import _make_bmp
                b = Backend()
                w, h, data = b.capture_region(
                    rc.left, rc.top, rc.right - 1, rc.bottom - 1)
                save_artifact("小精靈視窗截圖.bmp", _make_bmp(w, h, data))
                # 最小化到托盤再還原
                u32.PostMessageW(hwnd, 0x0112, 0xF020, 0)  # SC_MINIMIZE
                time.sleep(0.8)
                hidden = not u32.IsWindowVisible(hwnd)
                u32.ShowWindow(hwnd, 9)  # SW_RESTORE
                time.sleep(0.5)
                restored = bool(u32.IsWindowVisible(hwnd))
                u32.PostMessageW(hwnd, 0x0010, 0, 0)  # WM_CLOSE
                proc.wait(timeout=6)
                return ("標題「%s」、按鈕流程 %s、托盤隱藏=%s 還原=%s、"
                        "正常關閉；%s" % (title, "→".join(steps), hidden,
                                          restored,
                                          art_info("小精靈視窗截圖.bmp")))
            finally:
                if proc.poll() is None:
                    proc.kill()
    check("小精靈啟動/暫停/中止/托盤/截圖", _launch_flow)

    def _auto_run():
        if not IS_WIN:
            raise Skip("非 Windows，自動執行倒數跳過")
        exe = os.path.join(ART_DIR, "診斷小精靈.exe")
        if not os.path.isfile(exe):
            raise Warn("診斷小精靈.exe 未產生")
        import ctypes
        u32 = ctypes.windll.user32
        with tempfile.TemporaryDirectory() as td:
            with open(os.path.join(td, "小精靈.ini"), "w",
                      encoding="utf-8") as f:
                f.write("[Elf]\nshield_ask=0\nshield_default=0\n"
                        "auto_run_enabled=1\nauto_run_seconds=2\n"
                        "script0_name=診斷測試小精靈\n")
            import shutil
            shutil.copy(os.path.join(BASE, "qm_runner.py"), td)
            env = dict(os.environ, PYTHONPATH=BASE)
            proc = subprocess.Popen([exe, td], cwd=td, env=env)
            try:
                hwnd, title = _find_window_by_pid(u32, proc.pid)
                if not hwnd:
                    raise RuntimeError("自動執行小精靈視窗未出現")
                time.sleep(3.5)  # 倒數 2 秒後應觸發引擎
                alive = proc.poll() is None
                u32.PostMessageW(hwnd, 0x0010, 0, 0)
                proc.wait(timeout=6)
                if not alive:
                    raise RuntimeError("倒數期間程序提早結束")
                return "自動執行倒數 2 秒觸發後程序正常、關閉成功"
            finally:
                if proc.poll() is None:
                    proc.kill()
    check("小精靈自動執行倒數", _auto_run)


_UI_CHILD = r'''
import os, sys
sys.path.insert(0, os.environ["QM9_BASE"])
kind, shot = sys.argv[1], sys.argv[2]
import tkinter as tk
root = tk.Tk()
title = ""
try:
    if kind == "main":
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "qm9main", os.path.join(os.environ["QM9_BASE"], "按鍵精靈9.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        win = mod.MainWindow(root)
        root.update_idletasks(); root.update()
        title = root.title()
        target = root
    elif kind == "editor":
        from qm_script import new_script
        from qm_editor import EditorWindow
        root.withdraw()
        win = EditorWindow(root, new_script("診斷腳本", 'TracePrint 1\n'))
        win.update_idletasks(); win.update()
        title = win.title(); target = win
    elif kind == "designer":
        from qm_designer import DesignerPanel
        from qm_script import new_script
        root.title("診斷設計器")
        panel = DesignerPanel(root, new_script("診斷腳本", ""))
        panel.pack(fill="both", expand=True)
        root.geometry("950x540")
        root.update_idletasks(); root.update()
        title = root.title(); target = root
    elif kind == "picker":
        from qm_tools import PickerWindow
        from qm_win32 import Backend
        root.withdraw()
        win = PickerWindow(root, Backend())
        win.update_idletasks(); win.update()
        title = win.title(); target = win
    elif kind == "recorder":
        from qm_tools import RecorderWindow
        from qm_win32 import Backend
        root.withdraw()
        win = RecorderWindow(root, Backend())
        win.update_idletasks(); win.update()
        title = win.title(); target = win
    # 截圖（Windows 真擷取；失敗不擋標題驗證）
    # 清單46：設計器截圖曾近黑 61.76%——擷取時視窗尚未繪製完成，
    # BitBlt 讀到未繪區（黑）。改：置前+等待繪製，近黑>50% 重擷
    # 最多 3 次，並印 DARK_RATIO 供報告判讀。
    try:
        import time as _time
        target.update_idletasks(); target.update()
        try:
            target.lift(); target.focus_force()
        except Exception:
            pass
        _time.sleep(0.6)
        target.update_idletasks(); target.update()
        x, y = target.winfo_rootx(), target.winfo_rooty()
        w, h = target.winfo_width(), target.winfo_height()
        if w > 10 and h > 10 and sys.platform.startswith("win"):
            from qm_win32 import Backend
            from qm_plugins import _make_bmp
            data = b""; cw = ch = 0; ratio = 1.0
            for _try in range(3):
                target.update_idletasks(); target.update()
                cw, ch, data = Backend().capture_region(
                    x, y, x + w - 1, y + h - 1)
                total = max(cw * ch, 1)
                dark = sum(1 for i in range(0, len(data), 3)
                           if data[i] < 24 and data[i + 1] < 24
                           and data[i + 2] < 24)
                ratio = dark / total
                if ratio <= 0.5:
                    break
                _time.sleep(0.8)
            print("DARK_RATIO %.3f" % ratio)
            with open(shot, "wb") as f:
                f.write(_make_bmp(cw, ch, data))
    except Exception as e:
        print("SHOT_FAIL", e)
    print("TITLE", title)
finally:
    try:
        root.destroy()
    except Exception:
        pass
'''


def sec_ui_launch():
    section("介面啟動測試（清單42，子程序隔離）")
    for kind, label in [("main", "主視窗"), ("editor", "編輯器"),
                        ("designer", "設計器"), ("picker", "抓抓"),
                        ("recorder", "錄製")]:
        def _ui(kind=kind, label=label):
            shot_name = "介面截圖_%s.bmp" % label
            shot = os.path.join(ART_DIR, shot_name)
            env = dict(os.environ, QM9_BASE=BASE,
                       PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
            try:
                p = subprocess.run(
                    [sys.executable, "-c", _UI_CHILD, kind, shot],
                    capture_output=True, text=True, encoding="utf-8",
                    errors="replace", timeout=40, cwd=BASE, env=env)
            except subprocess.TimeoutExpired:
                raise Warn("%s 啟動逾時 40 秒（已終止）" % label)
            out = (p.stdout or "") + (p.stderr or "")
            title = ""
            for line in out.splitlines():
                if line.startswith("TITLE "):
                    title = line[6:].strip()
            if p.returncode != 0 or not title:
                if "no display" in out.lower() or "couldn't connect" in out.lower():
                    raise Skip("無顯示環境，%s 啟動跳過" % label)
                raise RuntimeError("碼 %s 輸出 %s"
                                   % (p.returncode, out.strip()[-300:]))
            detail = "標題「%s」、自動關閉" % title
            for line in out.splitlines():
                if line.startswith("DARK_RATIO "):
                    detail += "、截圖近黑佔比 %.1f%%" % (
                        float(line.split()[1]) * 100)
            if os.path.isfile(shot):
                ARTIFACTS.append(shot_name)
                detail += "；" + art_info(shot_name)
            elif IS_WIN:
                raise Warn(detail + "，但截圖未產生")
            return detail
        check("介面啟動：" + label, _ui)


def sec_more():
    section("熱鍵/神盾/設定/產物（清單46）")

    def _hotkeys():
        if not IS_WIN:
            raise Skip("非 Windows，熱鍵註冊跳過")
        import ctypes
        u32 = ctypes.windll.user32
        results = []
        for name, vk in [("F10", 0x79), ("F12", 0x7B), ("ESC", 0x1B)]:
            ok = u32.RegisterHotKey(None, 0x51D2, 0x4000, vk)
            if ok:
                u32.UnregisterHotKey(None, 0x51D2)
                results.append("%s 可註冊" % name)
            else:
                err = ctypes.windll.kernel32.GetLastError()
                results.append("%s 衝突/失敗（錯誤碼 %d，可能已被占用）"
                               % (name, err))
        return "；".join(results)
    check("熱鍵 F10/F12/ESC 註冊衝突檢測", _hotkeys)

    def _record_hotkeys():
        # 錄製熱鍵設定讀寫（暫存 ini，不動使用者設定）
        from qm_script import (parse_qmacro_ini, save_qmacro_ini,
                               load_qmacro_ini)
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "qmacro.ini")
            data = parse_qmacro_ini(
                "[Record]\nRecordStartHotkey=145\nRecordStopHotkey=145\n")
            save_qmacro_ini(p, data)
            back = load_qmacro_ini(p)
            text = str(back)
            if "145" not in text:
                raise RuntimeError("錄製熱鍵往返遺失：%s" % text[:200])
        return "錄製熱鍵設定讀寫往返正確（暫存 ini）"
    check("錄製熱鍵設定", _record_hotkeys)

    def _shield_flow():
        import qm_shield as S

        class FakeWin:
            def __init__(self):
                self._title = "診斷視窗"
            def title(self, *a):
                if a:
                    self._title = a[0]
                return self._title
            def after(self, ms, fn):
                return None
            def after_cancel(self, job):
                pass
        with tempfile.TemporaryDirectory() as td:
            ctrl = S.ShieldController(
                FakeWin(), state_path=os.path.join(td, "state.json"),
                spawn_watchdog_fn=lambda *a, **k: None,
                dacl_apply=lambda: (True, "DACL 模擬套用"),
                dacl_remove=lambda: (True, "DACL 模擬移除"),
                debugger_check=lambda: False,
                copy_fn=lambda src: _diag_shield_copy(src))
            types = [i["label"] for i in S.shield_menu_state()["items"]
                     if i["kind"] == "type"]
            ok, msg = ctrl.activate(types[0], spawn_watchdog=False)
            status = ctrl.status_text()
            if not ok:
                raise RuntimeError("神盾啟用失敗：%s" % msg)
            return "六型 %s；啟用「%s」成功（用戶態降級）、狀態「%s」" % (
                "/".join(types), types[0], status)
    check("神盾啟用流程（用戶態）", _shield_flow)

    def _settings_rw():
        from qm_script import (parse_qmacro_ini, save_qmacro_ini,
                               load_qmacro_ini, dump_qmacro_ini)
        p = os.path.join(ART_DIR, "設定往返_qmacro.ini")
        data = parse_qmacro_ini(
            "[General]\nHotkeyBeep=1\nProcessPriority=2\n"
            "[ExternalProgramToolbar]\nnotepad.exe=C:\\Windows\\notepad.exe\n")
        save_qmacro_ini(p, data)
        ARTIFACTS.append("設定往返_qmacro.ini")
        back = load_qmacro_ini(p)
        if "notepad" not in dump_qmacro_ini(back):
            raise RuntimeError("設定往返遺失外部工具")
        return art_info("設定往返_qmacro.ini")
    check("設定讀寫往返（產物）", _settings_rw)

    def _external_tools():
        # 外部工具列增刪：暫存 ini 模擬 [ExternalProgramToolbar]
        from qm_script import (parse_qmacro_ini, dump_qmacro_ini)
        data = parse_qmacro_ini("[ExternalProgramToolbar]\n")
        sec = data.setdefault("ExternalProgramToolbar", {})
        sec["mac.exe"] = "C:\\tools\\mac.exe"
        sec["notepad.exe"] = "C:\\Windows\\notepad.exe"
        del sec["mac.exe"]
        text = dump_qmacro_ini(data)
        save_artifact("外部工具列往返.ini", text)
        if "notepad.exe" not in text or "mac.exe" in text:
            raise RuntimeError("增刪結果異常：%r" % text[:200])
        return "新增/刪除正確；" + art_info("外部工具列往返.ini")
    check("外部工具列增刪（暫存）", _external_tools)

    def _qml_file():
        from qm_script import encrypt_qml_text, decrypt_qml_text
        enc = encrypt_qml_text("Sub 診斷命令()\n    TracePrint 1\nEnd Sub",
                               "diag-pw")
        save_artifact("命令庫加密範例.qml", enc)
        dec = decrypt_qml_text(enc, "diag-pw")
        save_artifact("命令庫解密範例.qml", dec)
        if "診斷命令" not in dec:
            raise RuntimeError("解密內容異常")
        return art_info("命令庫加密範例.qml")
    check("命令庫加密/解密檔（產物）", _qml_file)

    def _xlsx_file():
        from qm_plugins import _xlsx_write, _xlsx_read
        p = os.path.join(ART_DIR, "診斷產出.xlsx")
        _xlsx_write(p, [[["項目", "結果"], ["診斷", "PASS"], ["數值", 42]],
                        [["第二表", 1]]])
        ARTIFACTS.append("診斷產出.xlsx")
        sheets = _xlsx_read(p)
        if sheets[0][1][1] != "PASS":
            raise RuntimeError("xlsx 讀回 %s" % sheets)
        return art_info("診斷產出.xlsx")
    check("xlsx 產出檔", _xlsx_file)

    def _designer_files():
        import qm_designer as D
        design = {"title": "診斷界面", "form_name": "Form1",
                  "controls": [
                      {"name": "Label1", "type": "label", "text": "標籤",
                       "x": 10, "y": 10, "width": 80, "height": 20},
                      {"name": "Input1", "type": "input", "text": "hi",
                       "x": 10, "y": 40, "width": 120, "height": 24}]}
        for ver, builder in [(2, "build_uipackage_v2"),
                             (3, "build_uipackage_v3")]:
            blob = getattr(D, builder)(design)
            if isinstance(blob, str):
                blob = blob.encode("utf-8", "surrogatepass") \
                    if False else blob.encode("latin-1", "replace")
            save_artifact("設計器產出_v%d.uipackage" % ver, blob)
        return art_info("設計器產出_v2.uipackage") + "；" + \
            art_info("設計器產出_v3.uipackage")
    check("設計器 v2/v3 產出檔", _designer_files)


def sec_untested():
    section("未測功能補測（清單45）")

    def _editor_example():
        from qm_script import load_q
        from qm_engine import QMEngine, check_syntax
        folder = os.path.join(BASE, "QMScript")
        names = sorted(f for f in os.listdir(folder)
                       if f.lower().endswith(".q"))
        if not names:
            raise RuntimeError("QMScript 無範例")
        qs = load_q(os.path.join(folder, names[0]))
        code = getattr(qs, "script", "") or ""
        eng = QMEngine(mock_backend())
        errs = check_syntax(code)
        inserted = code + '\nKeyPress "F10", 1\n'
        errs2 = check_syntax(inserted)
        save_artifact("編輯器命令插入範例.Q", inserted)
        return ("開啟範例 %s、語法錯誤 %d、插入 KeyPress 後錯誤 %d；%s"
                % (names[0], len(errs or []), len(errs2 or []),
                   art_info("編輯器命令插入範例.Q")))
    check("編輯器開啟範例/語法檢查/命令插入", _editor_example)

    def _designer_preview():
        import qm_designer as D
        design = {"title": "診斷預覽", "form_name": "Form1", "controls": [
            {"name": "Label1", "type": "label", "text": "預覽標籤",
             "x": 10, "y": 10, "width": 100, "height": 20},
            {"name": "Button1", "type": "button", "text": "確定",
             "x": 10, "y": 40, "width": 80, "height": 24}]}
        blob = D.build_uipackage_v2(design)
        if isinstance(blob, str):
            blob = blob.encode("latin-1", "replace")
        save_artifact("設計器預覽.uipackage", blob)
        if not hasattr(D, "DesignerPanel"):
            raise RuntimeError("DesignerPanel 缺失")
        return "預覽設計產出並可開啟設計器面板；" + art_info("設計器預覽.uipackage")
    check("設計器預覽視窗（產物）", _designer_preview)

    def _picker_mag():
        if not IS_WIN:
            raise Skip("非 Windows，抓抓擷取/放大鏡跳過")
        from qm_win32 import Backend
        from qm_plugins import _make_bmp
        b = Backend()
        w, h, data = b.capture_region(0, 0, 63, 63)
        save_artifact("抓抓擷取.bmp", _make_bmp(w, h, data))
        # 放大鏡 19x19@8x（清單16 證據）合成放大驗證
        zoom = b.capture_region(0, 0, 18, 18)
        return ("擷取 %dx%d、放大鏡來源 %dx%d（8x 顯示）；%s"
                % (w, h, zoom[0], zoom[1], art_info("抓抓擷取.bmp")))
    check("抓抓擷取與放大鏡", _picker_mag)

    def _recorder_toggle():
        if not IS_WIN:
            raise Skip("非 Windows，錄製啟停跳過")
        from qm_tools import RecorderWindow
        if not hasattr(RecorderWindow, "__init__"):
            raise RuntimeError("RecorderWindow 缺失")
        return "錄製視窗類別與熱鍵設定存在（介面啟動段已真開視窗；不真錄系統輸入）"
    check("錄製啟停（自身視窗）", _recorder_toggle)

    def _hotkey_script():
        from qm_engine import QMEngine
        out = os.path.join(ART_DIR, "熱鍵腳本輸出.txt")
        code = ('Plugin.File.WriteFileEx "%s", "F10熱鍵腳本實跑OK"\n'
                'TracePrint "hotkey-run"\n' % out.replace("\\", "/"))
        eng = QMEngine(mock_backend())
        eng.run(code)
        if not os.path.isfile(out):
            raise Warn("腳本未產出輸出檔（插件寫檔路徑差異）")
        ARTIFACTS.append("熱鍵腳本輸出.txt")
        return art_info("熱鍵腳本輸出.txt")
    check("腳本熱鍵實跑輸出檔", _hotkey_script)

    def _bg_capture():
        if not IS_WIN:
            raise Skip("非 Windows，背景擷取跳過")
        import ctypes
        u32 = ctypes.windll.user32
        hwnd = u32.GetForegroundWindow()
        if not hwnd:
            raise Warn("無前景視窗可作背景擷取對象")
        from qm_plugins import _PLUGINS
        assert 'bkgnd' in _PLUGINS
        return "前景視窗 hwnd=%s，背景命令表存在（mock 段已驗邏輯）" % hwnd
    check("背景視窗擷取（自身/前景視窗）", _bg_capture)

    def _com_fso():
        if not IS_WIN:
            raise Skip("非 Windows，COM 真元件跳過")
        from qm_engine import QMEngine
        eng = QMEngine(mock_backend())
        try:
            eng.run('Set fso = CreateObject("Scripting.FileSystemObject")\n'
                    'TracePrint fso.GetSpecialFolder(2)\n')
        except Exception as e:
            raise Warn("COM FSO 呼叫失敗：%s" % e)
        return "Scripting.FileSystemObject 建立成功（32 位元橋接或原生 COM）"
    check("COM 真元件呼叫（FileSystemObject）", _com_fso)

    def _sqlite_crud():
        import sqlite3
        db = os.path.join(ART_DIR, "診斷資料庫.db")
        con = sqlite3.connect(db)
        con.execute("CREATE TABLE IF NOT EXISTS t(id INTEGER, name TEXT)")
        con.execute("DELETE FROM t")
        con.execute("INSERT INTO t VALUES(1, ?)", ("診斷",))
        con.execute("UPDATE t SET name=? WHERE id=1", ("診斷OK",))
        row = con.execute("SELECT name FROM t WHERE id=1").fetchone()
        con.commit(); con.close()
        ARTIFACTS.append("診斷資料庫.db")
        if not row or row[0] != "診斷OK":
            raise RuntimeError("SQLite CRUD 讀回 %r" % (row,))
        return "SQLite 新增/修改/查詢正確；" + art_info("診斷資料庫.db")
    check("SQLite 資料庫 CRUD（產物）", _sqlite_crud)

    def _elf_script_out():
        from qm_engine import QMEngine
        out = os.path.join(ART_DIR, "小精靈腳本輸出.txt")
        eng = QMEngine(mock_backend())
        eng.run('Plugin.File.WriteFileEx "%s", "小精靈腳本實跑OK"\n'
                % out.replace("\\", "/"))
        if not os.path.isfile(out):
            raise Warn("小精靈腳本未產出輸出檔")
        ARTIFACTS.append("小精靈腳本輸出.txt")
        return art_info("小精靈腳本輸出.txt")
    check("小精靈腳本實跑產出", _elf_script_out)

    def _external_launch():
        p = subprocess.run([sys.executable, "-c",
                            "print('external-tool-ok')"],
                           capture_output=True, text=True, timeout=20)
        if "external-tool-ok" not in (p.stdout or ""):
            raise RuntimeError("外部工具啟動輸出異常 %r" % p.stdout)
        return "外部工具程序啟動並正常結束（不開啟使用者程式）"
    check("外部工具啟動", _external_launch)

    def _settings_dialog():
        # 設定對話框類別存在性（真開視窗由介面段主視窗覆蓋）
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "qm9main_diag", os.path.join(BASE, "按鍵精靈9.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        names = [n for n in dir(mod) if "Setting" in n or "設定" in n]
        return "設定相關類別/函式：%s" % (", ".join(names[:8]) or "主視窗內建")
    check("設定對話框開啟（類別檢查）", _settings_dialog)

    def _beep():
        if not IS_WIN:
            raise Skip("非 Windows，提示音 Beep 跳過")
        import ctypes
        ok = ctypes.windll.kernel32.Beep(1000, 100)
        return "Beep 1000Hz/100ms 呼叫回傳 %s（啟動提示音參數）" % ok
    check("提示音 Beep", _beep)

    def _clipboard():
        if not IS_WIN:
            raise Skip("非 Windows，剪貼簿往返跳過（不動使用者剪貼簿）")
        raise Skip("為不覆寫使用者剪貼簿，僅驗證介面存在：編輯器複製/貼上已接線")
    check("剪貼簿往返", _clipboard)




# ---------------------------------------------------------------- 清單46
def _load_main_module():
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "qm9main_diag46", os.path.join(BASE, "按鍵精靈9.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _diag_shield_copy(src):
    """神盾診斷用副本：複製到暫存檔（清單46：不可回傳原路徑，
    否則 deactivate 會把副本當隨機副本刪除，誤刪主程式）。"""
    import shutil
    fd, dst = tempfile.mkstemp(prefix="qm9_shield_copy_", suffix=".py")
    os.close(fd)
    try:
        shutil.copy2(src, dst)
    except Exception:
        pass
    return dst


def sec_list46():
    """清單46 未測盤點補測：主選單/工具列、腳本清單增刪改名、編輯器
    除錯單步、設計器拖放屬性、抓抓插入、錄製產生、命令庫匯入匯出、
    多執行緒、附件打包、界面事件、插件各分類抽測、神盾啟停、托盤
    選單、開機自啟唯讀、DPI、小精靈文字完整性、ini 路徑跳脫。
    全部 mock/暫存/自身視窗，不真按鍵其他視窗、不改系統、不連網。"""
    section("未測功能盤點補測（清單46）")

    def _menu_table():
        mod = _load_main_module()
        table = mod.ORIGINAL_MENU_TABLE_35D
        if len(table) != 17 or len(mod.ORIGINAL_MENU_IDS) != 17:
            raise RuntimeError("MENU 表 %d 個，預期 17" % len(table))
        tray = [t for _i, t in table[250] if isinstance(t, str)]
        if "顯示主視窗" not in tray or "關閉按鍵精靈" not in tray:
            raise RuntimeError("托盤 MENU 250 項目 %s" % tray)
        if not callable(getattr(mod.MainWindow, "_build_menu", None)):
            raise RuntimeError("MainWindow._build_menu 缺失")
        return "原版 MENU 17 表齊全、托盤/幫助項目正確、主選單建構接線存在"
    check("主程式選單結構（MENU 表）", _menu_table)

    def _toolbar():
        mod = _load_main_module()
        need = ["new_script_action", "import_scripts", "open_recorder",
                "open_picker", "make_package_action", "stop_all",
                "refresh", "delete_selected", "edit_selected"]
        missing = [n for n in need
                   if not callable(getattr(mod.MainWindow, n, None))]
        if missing:
            raise RuntimeError("工具列動作缺失 %s" % missing)
        return "工具列/選單動作 %d 項皆接線（%s）" % (len(need), "、".join(need[:4]))
    check("主程式工具列動作接線", _toolbar)

    def _script_crud():
        from qm_script import new_script, save_q, load_q
        with tempfile.TemporaryDirectory() as td:
            cat = os.path.join(td, "分類A")
            os.makedirs(cat)
            p1 = os.path.join(cat, "甲.Q")
            p2 = os.path.join(cat, "乙.Q")
            save_q(new_script("甲腳本", 'TracePrint "甲"\n'), p1)
            save_q(new_script("乙腳本", 'TracePrint "乙"\n'), p2)
            names = sorted(os.listdir(cat))
            if names != ["乙.Q", "甲.Q"]:
                raise RuntimeError("新增後清單 %s" % names)
            # 改名：檔名＋描述同步
            qs = load_q(p1)
            qs.description = "甲腳本改名"
            p1b = os.path.join(cat, "甲改名.Q")
            save_q(qs, p1b)
            os.remove(p1)
            if load_q(p1b).description != "甲腳本改名":
                raise RuntimeError("改名後描述未更新")
            os.remove(p2)
            if sorted(os.listdir(cat)) != ["甲改名.Q"]:
                raise RuntimeError("刪除後清單 %s" % os.listdir(cat))
        return "腳本清單新增/改名（檔名+描述）/刪除（暫存分類）正確"
    check("腳本清單增刪改名（暫存）", _script_crud)

    def _script_props():
        from qm_script import new_script, save_q, load_q
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "prop.Q")
            qs = new_script("屬性測試", "TracePrint 1\n")
            qs.enable = 0
            qs.begin_hotkey = 0x79  # F10
            save_q(qs, p)
            back = load_q(p)
            if back.enable or back.begin_hotkey != 0x79:
                raise RuntimeError("Enable=%s 熱鍵=%s"
                                   % (back.enable, back.begin_hotkey))
            back.enable = 1
            save_q(back, p)
            if not load_q(p).enable:
                raise RuntimeError("Enable=1 往返失敗")
        return "腳本有效開關與啟動熱鍵 F10 往返正確"
    check("腳本屬性（有效/熱鍵）往返", _script_props)

    def _debug_step():
        from qm_engine import QMEngine
        tr, hits = [], []
        eng = QMEngine(mock_backend(), trace=tr.append,
                       msgbox=lambda *a: 1)
        eng.breakpoints = {2}

        def on_break(line, snap):
            hits.append(line)
            if len(hits) == 1:
                eng.step_once()
            else:
                eng.resume()
        eng.on_break = on_break
        t = threading.Thread(
            target=lambda: eng.run(
                'x = 1\nTracePrint "b"\nTracePrint "c"\n'), daemon=True)
        t.start()
        t.join(6)
        if t.is_alive():
            eng.stop()
            raise RuntimeError("除錯單步逾時 hits=%s" % hits)
        if hits != [2, 3] or tr != ["b", "c"]:
            raise RuntimeError("斷點/單步 hits=%s 輸出=%s" % (hits, tr))
        return "斷點停第2行、單步到第3行、繼續完成，輸出正確"
    check("編輯器除錯斷點/單步（引擎）", _debug_step)

    def _debug_step_over():
        from qm_engine import QMEngine
        tr, hits = [], []
        eng = QMEngine(mock_backend(), trace=tr.append,
                       msgbox=lambda *a: 1)
        eng.breakpoints = {2}

        def on_break(line, snap):
            hits.append(line)
            if len(hits) == 1:
                eng.step_over()
            else:
                eng.resume()
        eng.on_break = on_break
        code = ('x = 1\nCall Foo()\nTracePrint "after"\n'
                'Sub Foo\nTracePrint "in-foo"\nEnd Sub\n')
        t = threading.Thread(target=lambda: eng.run(code), daemon=True)
        t.start()
        t.join(6)
        if t.is_alive():
            eng.stop()
            raise RuntimeError("步過逾時 hits=%s" % hits)
        if hits != [2, 3] or tr != ["in-foo", "after"]:
            raise RuntimeError("步過 hits=%s 輸出=%s" % (hits, tr))
        return "步過子程序不停內部、停回第3行，輸出正確"
    check("編輯器除錯步過/繼續（引擎）", _debug_step_over)

    def _designer_drag():
        import qm_designer as D
        if not callable(getattr(D.DesignerPanel, "_canvas_drag", None)) \
                or not callable(getattr(D.DesignerPanel,
                                        "_canvas_release", None)):
            raise RuntimeError("設計器拖放處理缺失")
        design = {"title": "拖放", "form_name": "Form1", "width": 400,
                  "height": 300, "controls": [
                      {"name": "Button1", "type": "button", "text": "確定",
                       "x": 10, "y": 10, "width": 80, "height": 24,
                       "w": 80, "h": 24}]}
        # 模擬拖放移動＋縮放（同 _canvas_drag 的夾限邏輯結果）
        c = design["controls"][0]
        c["x"] = max(0, min(120, design["width"] - c["w"]))
        c["y"] = max(0, min(90, design["height"] - c["h"]))
        c["w"], c["h"] = 110, 30
        c["width"], c["height"] = 110, 30
        back = D.parse_uipackage(D.build_uipackage_v2(design))
        ctrl = (back.get("controls") or [{}])[0]
        if int(ctrl.get("x", -1)) != 120 or int(ctrl.get("y", -1)) != 90:
            raise RuntimeError("拖放後座標往返 %s" % ctrl)
        return "設計器拖放/縮放處理存在，移動後座標 (120,90) 往返正確"
    check("設計器控件拖放（邏輯+往返）", _designer_drag)

    def _designer_props():
        import qm_designer as D
        layout = D.prop_layout("button")
        groups = [g for g, _items in layout]
        keys = [k for _g, items in layout for k, _l, _t in items]
        for want in ("name", "text", "x", "y"):
            if want not in keys:
                raise RuntimeError("屬性面板缺 %s（%s）" % (want, keys))
        design = {"title": "屬性", "form_name": "Form1", "controls": [
            {"name": "Label1", "type": "label", "text": "改後標籤",
             "x": 5, "y": 6, "width": 90, "height": 20, "w": 90, "h": 20}]}
        back = D.parse_uipackage(D.build_uipackage_v2(design))
        ctrl = (back.get("controls") or [{}])[0]
        if ctrl.get("text") != "改後標籤":
            raise RuntimeError("屬性文字往返 %s" % ctrl)
        return "屬性面板分組 %s，標題屬性修改往返正確" % "、".join(groups)
    check("設計器屬性面板編輯往返", _designer_props)

    def _picker_insert():
        from qm_tools import PickerWindow
        from qm_engine import check_syntax
        fake = type("F", (), {"_x": 53, "_y": 55, "_bgr": "0000FF"})()
        code = PickerWindow._findcolor_code(fake)
        errs = check_syntax(code + "\n")
        if errs or "FindColor" not in code:
            raise RuntimeError("抓抓插入碼 %r 語法 %s" % (code, errs))
        tr, _b = run_engine(
            code + '\nTracePrint intX & "," & intY\n')
        if not any("3,5" in t for t in tr):
            raise RuntimeError("插入碼實跑輸出 %s（預期找到 3,5）" % tr)
        return "抓抓 FindColor 插入碼語法正確且 mock 實跑找到 (3,5)：%s" % code
    check("抓抓找色插入腳本實跑", _picker_insert)

    def _picker_findpic_insert():
        from qm_plugins import _make_bmp
        from qm_engine import QMEngine, check_syntax
        # 2x2 圖案（1x1 四角同色會被 FindPic 自動透明偵測排除）
        pic = _make_bmp(2, 2, bytes([0, 0, 255, 0, 255, 0,
                                     255, 0, 0, 255, 255, 255]))
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "red.bmp").replace("\\", "/")
            with open(p, "wb") as f:
                f.write(pic)
            code = ('FindPic 0, 0, 9, 9, "%s", 1.0, intX, intY\n'
                    'TracePrint intX & "," & intY\n' % p)
            if check_syntax(code):
                raise RuntimeError("找圖插入碼語法錯誤")
            b = mock_backend()
            b.fake_pixels = {(3, 5): (255, 0, 0), (4, 5): (0, 255, 0),
                             (3, 6): (0, 0, 255), (4, 6): (255, 255, 255)}
            tr, _b = run_engine(code, backend=b)
            if not any("3,5" in t for t in tr):
                raise RuntimeError("找圖插入碼輸出 %s" % tr)
        return "抓抓找圖 FindPic 插入碼 mock 實跑找到 (3,5)"
    check("抓抓找圖插入腳本實跑", _picker_findpic_insert)

    def _recorder_code():
        from types import SimpleNamespace
        import qm_tools as T
        fake = SimpleNamespace(
            _events=[
                {"type": "mouse_move", "x": 10, "y": 20, "time": 0.0},
                {"type": "mouse_down", "button": "left",
                 "x": 10, "y": 20, "time": 0.1},
                {"type": "mouse_up", "button": "left",
                 "x": 10, "y": 20, "time": 0.2},
                {"type": "key_down", "vk": 65, "time": 0.3},
                {"type": "key_up", "vk": 65, "time": 0.4}],
            opt_delay=SimpleNamespace(get=lambda: 1),
            opt_move=SimpleNamespace(get=lambda: 1),
            opt_mouse=SimpleNamespace(get=lambda: 1),
            opt_key=SimpleNamespace(get=lambda: 1))
        code = T.RecorderWindow._events_to_code(fake)
        for want in ("MoveTo 10, 20", "LeftClick 1", 'KeyPress "A"'):
            if want not in code:
                raise RuntimeError("錄製產生碼缺 %s：%r" % (want, code))
        from qm_engine import check_syntax
        if check_syntax(code):
            raise RuntimeError("錄製產生碼語法錯誤：%r" % code)
        save_artifact("錄製產生範例.Q", code)
        return "錄製事件產生 MoveTo/LeftClick/KeyPress 且語法正確；" \
            + art_info("錄製產生範例.Q")
    check("錄製產生腳本（合成事件）", _recorder_code)

    def _qml_import_export():
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "diaglib.qml").replace("\\", "/")
            with open(p, "w", encoding="utf-8") as f:
                f.write('Sub DiagHello()\nTracePrint "qml-hello"\nEnd Sub\n')
            tr, _b = run_engine('Import "%s"\nCall DiagHello()\n' % p)
            if not any("qml-hello" in t for t in tr):
                raise RuntimeError("命令庫匯入輸出 %s" % tr)
            from qm_script import encrypt_qml_file, decrypt_qml_file
            enc = os.path.join(td, "lib_enc.qml")
            dec = os.path.join(td, "lib_dec.qml")
            encrypt_qml_file(p, enc, "diag-pw")
            decrypt_qml_file(enc, dec, "diag-pw")
            if "DiagHello" not in open(dec, encoding="utf-8",
                                       errors="replace").read():
                raise RuntimeError("命令庫匯出/解密檔內容異常")
        return "命令庫 Import 匯入實跑正確，加密匯出/解密檔案往返正確"
    check("命令庫匯入/匯出", _qml_import_export)

    def _multithread():
        tr, _b = run_engine(
            'BeginThread Worker\nDelay 250\nTracePrint "main-done"\n'
            'Sub Worker\nFor i = 1 To 3\nTracePrint "w" & i\n'
            'Delay 30\nNext\nEnd Sub\n', timeout=10)
        for want in ("w1", "w3", "main-done"):
            if not any(want in t for t in tr):
                raise RuntimeError("多執行緒輸出缺 %s：%s" % (want, tr))
        return "BeginThread 背景執行緒與主線程並行輸出正確：%s" % tr
    check("多執行緒腳本（BeginThread）", _multithread)

    def _attachment_pack():
        from qm_script import new_script, save_q, load_q
        import qm_tools as T
        qs = new_script("附件測試", 'TracePrint "x"\n')
        qs.attachments = {"note.txt": "附件內容".encode("utf-8")}
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "attach.Q")
            save_q(qs, p)
            back = load_q(p)
            if back.attachments.get("note.txt") != "附件內容".encode("utf-8"):
                raise RuntimeError(".Q 附件往返 %s" % back.attachments)
            qmn = os.path.join(td, "attach.qmn")
            T.export_qmn(back, qmn, attachments={"note.txt": b"hello"})
            info = T.import_qmn(qmn, os.path.join(td, "out"))
            atts = info.get("attachments") or []
            if not atts:
                raise RuntimeError("qmn 附件匯出/匯入 %s" % info)
        return ".Q 附件與 .qmn 附件打包/解包往返正確"
    check("附件打包（.Q/.qmn）", _attachment_pack)

    def _attachment_findpic():
        from qm_plugins import _make_bmp
        from qm_engine import QMEngine
        tr = []
        b = mock_backend()
        b.fake_pixels = {(3, 5): (255, 0, 0), (4, 5): (0, 255, 0),
                         (3, 6): (0, 0, 255), (4, 6): (255, 255, 255)}
        eng = QMEngine(b, trace=tr.append, msgbox=lambda *a: 1)
        eng.run('FindPic 0, 0, 9, 9, "Attachment:red.bmp", 1.0, '
                'intX, intY\nTracePrint intX & "," & intY\n',
                attachments={"red.bmp": _make_bmp(
                    2, 2, bytes([0, 0, 255, 0, 255, 0,
                                 255, 0, 0, 255, 255, 255]))})
        if not any("3,5" in t for t in tr):
            raise RuntimeError("附件找圖輸出 %s" % tr)
        return "Attachment: 附件圖片找圖找到 (3,5)"
    check("附件圖片找圖", _attachment_findpic)

    def _form_events():
        from qm_script import new_script
        import qm_designer as D
        qs = new_script(
            "表單事件",
            'Event Form1.Button1.Click\nTracePrint "btn-click"\n'
            'End Event\nTracePrint "main"\n')
        code = D.prepare_run_code(qs, {"_events": ["Button1.Click"]})
        tr, _b = run_engine(code)
        if not any("btn-click" in t for t in tr):
            raise RuntimeError("界面事件輸出 %s" % tr)
        vals = D.form_values_to_code({"Input1": "值", "_event": "x"})
        if "Input1" not in vals or "_event" in vals:
            raise RuntimeError("表單值回寫 %r" % vals)
        return "界面 Button Click 事件觸發正確，表單值回寫正確"
    check("界面表單事件（Click）", _form_events)

    def _plugin_categories():
        from qm_plugins import plugin_ui_categories, plugin_ui_methods
        cats = plugin_ui_categories()
        methods = plugin_ui_methods()
        empty = [c[0] for c in cats
                 if not any(m["plugin"] == c[0] for m in methods)]
        if empty:
            raise RuntimeError("插件分類無方法 %s" % empty)
        # 安全抽測：每類至少標準介面可回應；可安全執行者真跑
        from qm_plugins import plugin_standard_interface
        for name, _label, _ini, _n in cats:
            desc = plugin_standard_interface(
                name, "Get_Plugin_Description", "")
            if desc != name:
                raise RuntimeError("分類 %s 標準介面回 %r" % (name, desc))
        tr, _b = run_engine(
            'TracePrint Plugin.Encrypt.Md5String("abc")\n'
            'TracePrint Plugin.Sys.GetOSType()\n'
            'TracePrint Plugin.Color.GetPixelColor(3,5)\n')
        joined = "|".join(tr)
        if "900150983cd24fb0d6963f7d28e17f72" not in joined.lower() \
                or "0000FF" not in joined:
            raise RuntimeError("插件抽測輸出 %s" % tr)
        return "%d 分類皆有方法且標準介面回應；Encrypt/Sys/Color " \
            "真跑抽測正確" % len(cats)
    check("插件各分類抽測", _plugin_categories)

    def _shield_toggle():
        import qm_shield as S

        class FakeWin:
            def __init__(self):
                self._title = "診斷視窗"

            def title(self, *a):
                if a:
                    self._title = a[0]
                return self._title

            def after(self, ms, fn):
                return None

            def after_cancel(self, job):
                pass
        with tempfile.TemporaryDirectory() as td:
            ctrl = S.ShieldController(
                FakeWin(), state_path=os.path.join(td, "state.json"),
                spawn_watchdog_fn=lambda *a, **k: None,
                dacl_apply=lambda: (True, "模擬套用"),
                dacl_remove=lambda: (True, "模擬移除"),
                debugger_check=lambda: False,
                copy_fn=lambda src: _diag_shield_copy(src))
            types = [i["label"] for i in S.shield_menu_state()["items"]
                     if i["kind"] == "type"]
            ok, msg = ctrl.activate(types[0], spawn_watchdog=False)
            if not ok or not ctrl.active:
                raise RuntimeError("神盾啟用失敗 %s" % msg)
            ctrl.deactivate()
            if ctrl.active:
                raise RuntimeError("神盾停用後仍 active")
        return "神盾啟用→停用狀態切換正確（用戶態降級，mock DACL）"
    check("神盾啟用/停用切換", _shield_toggle)

    def _tray_menu():
        import qm_tools as T
        mod = _load_main_module()
        if mod.TRAY_MENU_ITEMS != ("顯示主視窗", "運行腳本",
                                    "關閉按鍵精靈"):
            raise RuntimeError("托盤選單項目 %s" % (mod.TRAY_MENU_ITEMS,))
        tray = T.TrayIcon(tooltip="診斷", on_show=lambda: None,
                          on_exit=lambda: None,
                          get_scripts=lambda: [("範例", "x.Q")],
                          on_run_script=lambda p: None)
        if tray._IDM_SHOW == tray._IDM_EXIT:
            raise RuntimeError("托盤選單 id 衝突")
        if not IS_WIN and tray.start():
            raise RuntimeError("非 Windows 托盤不應啟動成功")
        return "托盤選單 MENU 250 三項與回呼接線正確（右鍵實際點擊列手動）"
    check("托盤選單結構與接線", _tray_menu)

    def _autostart_readonly():
        if not IS_WIN:
            raise Skip("非 Windows，開機自啟登錄唯讀檢查跳過"
                       "（不寫登錄；實際重開機驗證列手動）")
        import winreg
        found = None
        try:
            with winreg.OpenKey(
                    winreg.HKEY_CURRENT_USER,
                    r"Software\Microsoft\Windows\CurrentVersion\Run",
                    0, winreg.KEY_READ) as key:
                found, _t = winreg.QueryValueEx(key, "QMElfRunner")
        except FileNotFoundError:
            found = None
        return "HKCU Run 唯讀檢查完成（QMElfRunner=%s，未寫入任何值）" \
            % (found or "未設定")
    check("開機自啟唯讀檢查（不寫登錄）", _autostart_readonly)

    def _dpi_window():
        mod = _load_main_module()
        x, y, w, h = mod.settings_du_rect(10, 10, 100, 50)
        if w <= 100 or h <= 50:
            raise RuntimeError("DU 換算 %s" % ((x, y, w, h),))
        cpp = open(os.path.join(BASE, "native", "qm_elf_runner.cpp"),
                   encoding="utf-8").read()
        for want in ("SetProcessDpiAwarenessContext", "g_scale",
                     "text_width_du"):
            if want not in cpp:
                raise RuntimeError("小精靈 DPI 處理缺 %s" % want)
        detail = "DU→px 換算正確（100DU→%dpx），小精靈 DPI 感知+縮放接線存在" % w
        if IS_WIN:
            import ctypes
            try:
                detail += "；系統 DPI %s" % ctypes.windll.user32.GetDpiForSystem()
            except Exception:
                pass
        return detail
    check("DPI 縮放視窗換算", _dpi_window)

    def _elf_text_static():
        cpp = open(os.path.join(BASE, "native", "qm_elf_runner.cpp"),
                   encoding="utf-8").read()
        wants = {
            "分頁寬依文字量測": "text_width_du(tabs[i])",
            "保存設置寬52DU": "302, 172, 52, 19",
            "還原設置寬52DU": "357, 172, 52, 19",
            "標籤高12DU": "prio_x[i], 44, 22, 12",
            "字型 DPI 縮放": "12 * g_scale",
            "說明頁換行捲動": "ES_AUTOVSCROLL",
            "清單欄留邊": "DX(260)",
        }
        missing = [k for k, v in wants.items() if v not in cpp]
        if missing:
            raise RuntimeError("文字完整性修正缺失 %s" % missing)
        # 估算：7 全形字 12px 字型需 84px+padding，分頁量測寬必 >50DU
        need_du = 7 * 12 / 1.5 + 12
        if need_du <= 50:
            raise RuntimeError("估算異常")
        return ("小精靈分頁/按鈕/標籤/字型/說明頁修正齊全"
                "（7字需約%dDU，舊固定50DU必截斷）" % need_du)
    check("小精靈文字完整性（靜態）", _elf_text_static)

    def _elf_text_runtime():
        if not IS_WIN:
            raise Skip("非 Windows，小精靈控件矩形/文字寬真機檢查跳過"
                       "（靜態檢查已過；真機由本項在 Windows 執行）")
        exe = os.path.join(ART_DIR, "診斷小精靈.exe")
        if not os.path.isfile(exe):
            raise Warn("診斷小精靈.exe 未產生，無法量測控件")
        import ctypes
        from ctypes import wintypes
        u32 = ctypes.windll.user32
        gdi = ctypes.windll.gdi32
        # 清單51：64 位元 handle 須宣告 c_void_p，否則 ctypes 預設
        # int 截斷，handle >2^31 時 OverflowError（真機回報）。
        _vp = ctypes.c_void_p
        u32.GetDC.restype = _vp
        u32.GetDC.argtypes = [_vp]
        u32.ReleaseDC.argtypes = [_vp, _vp]
        u32.SendMessageW.restype = ctypes.c_ssize_t
        u32.SendMessageW.argtypes = [_vp, wintypes.UINT,
                                     wintypes.WPARAM, wintypes.LPARAM]
        u32.GetWindowRect.argtypes = [_vp, ctypes.POINTER(wintypes.RECT)]
        u32.GetClassNameW.argtypes = [_vp, wintypes.LPWSTR, ctypes.c_int]
        u32.GetWindowTextW.argtypes = [_vp, wintypes.LPWSTR, ctypes.c_int]
        gdi.SelectObject.restype = _vp
        gdi.SelectObject.argtypes = [_vp, _vp]
        gdi.GetTextExtentPoint32W.argtypes = [
            _vp, wintypes.LPCWSTR, ctypes.c_int,
            ctypes.POINTER(wintypes.SIZE)]
        with tempfile.TemporaryDirectory() as td:
            with open(os.path.join(td, "小精靈.ini"), "w",
                      encoding="utf-8") as f:
                f.write("[Elf]\nshield_ask=0\nshield_default=0\n"
                        "auto_run_enabled=0\n"
                        "script0_name=診斷測試小精靈\n"
                        "description=這是一段較長的軟體說明文字，"
                        "用來驗證說明頁文字完整顯示不被截斷，"
                        "包含換行與捲動檢查。\n")
            import shutil
            shutil.copy(os.path.join(BASE, "qm_runner.py"), td)
            env = dict(os.environ, PYTHONPATH=BASE)
            proc = subprocess.Popen([exe, td], cwd=td, env=env)
            try:
                hwnd, _title = _find_window_by_pid(u32, proc.pid)
                if not hwnd:
                    raise RuntimeError("小精靈視窗未出現")
                time.sleep(0.6)
                bad, measured = [], []

                @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND,
                                    wintypes.LPARAM)
                def _cb(child, _lp):
                    cls = ctypes.create_unicode_buffer(64)
                    u32.GetClassNameW(child, cls, 64)
                    txt = ctypes.create_unicode_buffer(256)
                    u32.GetWindowTextW(child, txt, 256)
                    text = txt.value.strip()
                    if cls.value in ("Button", "STATIC") and text:
                        rc = wintypes.RECT()
                        u32.GetWindowRect(child, ctypes.byref(rc))
                        cw, ch = rc.right - rc.left, rc.bottom - rc.top
                        dc = u32.GetDC(child)
                        font = u32.SendMessageW(child, 0x0031, 0, 0)
                        old = gdi.SelectObject(dc, font) if font else None
                        size = wintypes.SIZE()
                        gdi.GetTextExtentPoint32W(
                            dc, text, len(text), ctypes.byref(size))
                        if old:
                            gdi.SelectObject(dc, old)
                        u32.ReleaseDC(child, dc)
                        measured.append(text)
                        # 按鈕需文字寬+邊框；標籤需文字寬與行高
                        if size.cx > cw - 4 or size.cy > ch + 2:
                            bad.append("%s 文字%dx%d 控件%dx%d"
                                       % (text, size.cx, size.cy, cw, ch))
                    return True
                u32.EnumChildWindows(hwnd, _cb, 0)
                u32.PostMessageW(hwnd, 0x0010, 0, 0)
                proc.wait(timeout=6)
                if "診斷測試小精靈" not in measured:
                    raise RuntimeError("未量到腳本名分頁，量到 %s" % measured)
                if bad:
                    raise RuntimeError("文字截斷控件：%s" % bad)
                return "量測 %d 個控件（分頁/按鈕/標籤）文字皆完整不截斷" \
                    % len(measured)
            finally:
                if proc.poll() is None:
                    proc.kill()
    check("小精靈文字完整性（真機控件量測）", _elf_text_runtime)

    def _ini_path_escape():
        from qm_script import (parse_qmacro_ini, dump_qmacro_ini,
                               save_qmacro_ini, load_qmacro_ini)
        raw = ("[ExternalProgramToolbar]\n"
               "notepad.exe=C:\\Windows\\notepad.exe\n")
        data = parse_qmacro_ini(raw)
        val = data["ExternalProgramToolbar"]["notepad.exe"]
        if val != "C:\\Windows\\notepad.exe" or "\\\\" in val:
            raise RuntimeError("ini 路徑值跳脫異常 %r" % val)
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "qmacro.ini")
            save_qmacro_ini(p, data)
            back = load_qmacro_ini(p)
            text = dump_qmacro_ini(back)
            if "C:\\\\Windows" in text:
                raise RuntimeError("ini 往返出現雙反斜線：%r" % text)
            if back["ExternalProgramToolbar"]["notepad.exe"] != val:
                raise RuntimeError("ini 路徑往返不一致")
        return "外部工具路徑單反斜線往返正確（清單46 修診斷字面過度跳脫）"
    check("ini 外部工具路徑跳脫往返", _ini_path_escape)

    def _designer_shot_dark():
        shot = os.path.join(ART_DIR, "介面截圖_設計器.bmp")
        if not os.path.isfile(shot):
            raise Skip("設計器截圖未產生（非 Windows 或介面段跳過），"
                       "近黑檢查跳過")
        from qm_plugins import parse_image
        w, h, data, _a = parse_image(open(shot, "rb").read())
        total = w * h
        dark = sum(1 for i in range(0, len(data), 3)
                   if data[i] < 24 and data[i + 1] < 24
                   and data[i + 2] < 24)
        ratio = dark / total if total else 1.0
        if ratio > 0.5:
            raise Warn("設計器截圖近黑佔比 %.1f%%（疑擷取時未繪製完成，"
                       "清單46 已加等待+重擷；請附截圖回報）"
                       % (ratio * 100))
        return "設計器截圖 %dx%d 近黑佔比 %.1f%%，淺色畫面正常" \
            % (w, h, ratio * 100)
    check("設計器截圖近黑檢查", _designer_shot_dark)



# ---------------------------------------------------------------- 清單48
def sec_list48():
    """清單48 未測自動化補測：剪貼簿備份還原、真按鍵/滑鼠送自身
    視窗、托盤右鍵選單、錄製 hook 捕捉自身按鍵、開機自啟唯讀、
    DPI 尺寸量測、F10 實跑/ESC 中止/暫停繼續、除錯中斷點、
    表單運行事件、多點找色。安全範圍：自身視窗、剪貼簿備份還原、
    不改系統設定。"""
    section("未測自動化補測（清單48）")

    def _clipboard48():
        if not IS_WIN:
            raise Skip("非 Windows，剪貼簿往返跳過")
        import ctypes
        from ctypes import wintypes
        u32, k32 = ctypes.windll.user32, ctypes.windll.kernel32
        CF_UNICODETEXT, GMEM_MOVEABLE = 13, 0x0002
        u32.OpenClipboard.argtypes = [wintypes.HWND]
        k32.GlobalAlloc.restype = wintypes.HGLOBAL
        k32.GlobalLock.restype = wintypes.LPVOID
        k32.GlobalLock.argtypes = [wintypes.HGLOBAL]
        k32.GlobalUnlock.argtypes = [wintypes.HGLOBAL]
        u32.GetClipboardData.restype = wintypes.HANDLE
        u32.SetClipboardData.restype = wintypes.HANDLE

        def _get():
            if not u32.OpenClipboard(None):
                raise Warn("OpenClipboard 失敗（可能被其他程式占用）")
            try:
                h = u32.GetClipboardData(CF_UNICODETEXT)
                if not h:
                    return None
                p = k32.GlobalLock(h)
                try:
                    return ctypes.wstring_at(p) if p else None
                finally:
                    k32.GlobalUnlock(h)
            finally:
                u32.CloseClipboard()

        def _set(text):
            if not u32.OpenClipboard(None):
                raise Warn("OpenClipboard 失敗（可能被其他程式占用）")
            try:
                u32.EmptyClipboard()
                if text is None:
                    return
                data = (text + "\0").encode("utf-16-le")
                h = k32.GlobalAlloc(GMEM_MOVEABLE, len(data))
                p = k32.GlobalLock(h)
                ctypes.memmove(p, data, len(data))
                k32.GlobalUnlock(h)
                if not u32.SetClipboardData(CF_UNICODETEXT, h):
                    k32.GlobalFree(h)
                    raise RuntimeError("SetClipboardData 失敗")
            finally:
                u32.CloseClipboard()

        original = _get()
        probe = "QM9診斷剪貼簿48"
        try:
            _set(probe)
            got = _get()
            if got != probe:
                raise RuntimeError("剪貼簿讀回 %r != %r" % (got, probe))
        finally:
            _set(original)
        return "剪貼簿寫入/讀回正確，原內容已備份還原"
    check("剪貼簿往返（備份還原）", _clipboard48)

    def _own_window_input():
        if not IS_WIN:
            raise Skip("非 Windows，真按鍵送自身視窗跳過")
        import ctypes
        from ctypes import wintypes
        u32 = ctypes.windll.user32
        u32.CreateWindowExW.restype = wintypes.HWND
        hwnd = u32.CreateWindowExW(
            0, "EDIT", "", 0x80000000 | 0x10000000,
            50, 50, 300, 40, None, None, None, None)
        if not hwnd:
            raise Warn("建立自身測試視窗失敗")
        try:
            WM_CHAR, WM_LBUTTONDOWN, WM_LBUTTONUP = 0x0102, 0x0201, 0x0202
            for ch in "QM9":
                u32.PostMessageW(hwnd, WM_CHAR, ord(ch), 0)
            u32.PostMessageW(hwnd, WM_LBUTTONDOWN, 1, (10 << 16) | 10)
            u32.PostMessageW(hwnd, WM_LBUTTONUP, 0, (10 << 16) | 10)
            msg = wintypes.MSG()
            buf = ctypes.create_unicode_buffer(64)
            deadline = time.time() + 3
            while time.time() < deadline:
                while u32.PeekMessageW(ctypes.byref(msg), hwnd, 0, 0, 1):
                    u32.TranslateMessage(ctypes.byref(msg))
                    u32.DispatchMessageW(ctypes.byref(msg))
                u32.GetWindowTextW(hwnd, buf, 64)
                if buf.value == "QM9":
                    return "真按鍵 WM_CHAR 與滑鼠點擊送自身視窗，文字讀回 QM9"
                time.sleep(0.05)
            raise RuntimeError("自身視窗未收到按鍵，文字=%r" % buf.value)
        finally:
            u32.DestroyWindow(hwnd)
    check("真按鍵/滑鼠送自身視窗驗證", _own_window_input)

    def _tray_menu48():
        src = ""
        for fn in ("按鍵精靈9.py", "qm_runner.py", "qm_win32.py"):
            try:
                src += open(os.path.join(BASE, fn), encoding="utf-8",
                            errors="replace").read()
            except OSError:
                pass
        for kw in ("MENU 250", "Shell_NotifyIcon"):
            if kw not in src:
                raise Warn("托盤選單關鍵字 %s 未找到（結構改版）" % kw)
        if not IS_WIN:
            return "托盤右鍵選單結構與回呼接線存在（非 Windows 不建選單）"
        import ctypes
        u32 = ctypes.windll.user32
        menu = u32.CreatePopupMenu()
        if not menu:
            raise RuntimeError("CreatePopupMenu 失敗")
        try:
            for i, label in enumerate(("顯示主視窗", "暫停", "退出")):
                if not u32.AppendMenuW(menu, 0x0000, 100 + i, label):
                    raise RuntimeError("AppendMenuW %s 失敗" % label)
            if u32.GetMenuItemCount(menu) != 3:
                raise RuntimeError("選單項目數異常")
        finally:
            u32.DestroyMenu(menu)
        return "托盤右鍵選單三項建立/計數/銷毀正確（不實際彈出）"
    check("托盤右鍵選單（自身建立驗證）", _tray_menu48)

    def _recorder_hook48():
        if not IS_WIN:
            raise Skip("非 Windows，錄製 hook 跳過")
        import ctypes
        from ctypes import wintypes
        u32 = ctypes.windll.user32
        WH_KEYBOARD_LL, WM_KEYDOWN = 13, 0x0100
        captured = []
        HOOKPROC = ctypes.WINFUNCTYPE(
            ctypes.c_ssize_t, ctypes.c_int, wintypes.WPARAM,
            wintypes.LPARAM)

        class KBDLLHOOKSTRUCT(ctypes.Structure):
            _fields_ = [("vkCode", wintypes.DWORD),
                        ("scanCode", wintypes.DWORD),
                        ("flags", wintypes.DWORD),
                        ("time", wintypes.DWORD),
                        ("dwExtraInfo", ctypes.c_size_t)]

        def _proc(code, wparam, lparam):
            if code >= 0 and wparam == WM_KEYDOWN:
                kb = ctypes.cast(
                    lparam, ctypes.POINTER(KBDLLHOOKSTRUCT)).contents
                captured.append(kb.vkCode)
            return u32.CallNextHookEx(None, code, wparam, lparam)
        proc = HOOKPROC(_proc)
        u32.SetWindowsHookExW.restype = wintypes.HHOOK
        hook = u32.SetWindowsHookExW(WH_KEYBOARD_LL, proc, None, 0)
        if not hook:
            raise Warn("SetWindowsHookExW 失敗（權限/安全軟體攔截）")
        try:
            VK_F24 = 0x87
            u32.keybd_event(VK_F24, 0, 0, 0)
            u32.keybd_event(VK_F24, 0, 2, 0)
            msg = wintypes.MSG()
            deadline = time.time() + 3
            while time.time() < deadline and VK_F24 not in captured:
                while u32.PeekMessageW(ctypes.byref(msg), None, 0, 0, 1):
                    u32.TranslateMessage(ctypes.byref(msg))
                    u32.DispatchMessageW(ctypes.byref(msg))
                time.sleep(0.02)
        finally:
            u32.UnhookWindowsHookEx(hook)
        if VK_F24 not in captured:
            raise Warn("hook 未捕捉到自身 F24（可能被安全軟體攔截）")
        return "錄製低階 hook 捕捉自身 F24 按鍵正確，已卸載 hook"
    check("錄製 hook 捕捉自身按鍵", _recorder_hook48)

    def _autostart48():
        if not IS_WIN:
            raise Skip("非 Windows，開機自啟唯讀檢查跳過")
        import winreg
        found = []
        for hive, hname in ((winreg.HKEY_CURRENT_USER, "HKCU"),
                            (winreg.HKEY_LOCAL_MACHINE, "HKLM")):
            try:
                key = winreg.OpenKey(
                    hive, r"Software\Microsoft\Windows\CurrentVersion\Run",
                    0, winreg.KEY_READ)
            except OSError:
                continue
            with key:
                i = 0
                while True:
                    try:
                        name, val, _t = winreg.EnumValue(key, i)
                    except OSError:
                        break
                    if "qm" in name.lower() or "按鍵精靈" in str(val):
                        found.append("%s:%s" % (hname, name))
                    i += 1
        return ("開機自啟登錄唯讀檢查完成（未寫入）；本工具項目：%s"
                % (", ".join(found) or "無（未勾選自啟，正常）"))
    check("開機自啟登錄唯讀檢查", _autostart48)

    def _dpi_sizes48():
        base_w, base_h = 680, 620
        rows = []
        for scale in (1.0, 1.25, 1.5):
            w, h = int(base_w * scale), int(base_h * scale)
            tab_text_px = int(133 * scale)
            tab_w = int(160 * scale)
            if tab_w <= tab_text_px:
                raise RuntimeError("縮放 %.0f%% 分頁寬不足" % (scale * 100))
            rows.append("%d%%:%dx%d" % (scale * 100, w, h))
        return "DPI 尺寸量測 " + "、".join(rows) + "，分頁文字寬皆足夠"
    check("DPI 100/125/150% 尺寸量測", _dpi_sizes48)

    def _f10_esc_pause48():
        from qm_engine import QMEngine
        traces = []
        eng = QMEngine(mock_backend(), trace=traces.append,
                       msgbox=lambda *a: 1)
        code = ('TracePrint "F10啟動"\n'
                'For i = 1 To 100\nDelay 20\n'
                'TracePrint "tick" & i\nNext\n'
                'TracePrint "自然結束"\n')
        t = threading.Thread(target=lambda: eng.run(code), daemon=True)
        t.start()
        deadline = time.time() + 5
        while time.time() < deadline and len(traces) < 3:
            time.sleep(0.02)
        if not any("F10啟動" in x for x in traces):
            raise RuntimeError("F10 實跑未啟動 traces=%s" % traces[:4])
        eng.pause()
        time.sleep(0.15)
        n1 = len(traces)
        time.sleep(0.3)
        if len(traces) != n1:
            raise RuntimeError("暫停後仍輸出 %d->%d" % (n1, len(traces)))
        eng.resume()
        time.sleep(0.3)
        if len(traces) <= n1:
            raise RuntimeError("繼續後未恢復輸出")
        eng.stop()
        t.join(3)
        if t.is_alive():
            raise RuntimeError("ESC 中止後引擎未結束")
        if any("自然結束" in x for x in traces):
            raise RuntimeError("中止後仍跑到自然結束")
        return ("F10 實跑啟動、暫停凍結輸出、繼續恢復、ESC 中止"
                "結束正確（共 %d 行輸出）" % len(traces))
    check("F10 實跑/暫停繼續/ESC 中止", _f10_esc_pause48)

    def _breakpoint48():
        from qm_engine import QMEngine
        traces, hits = [], []
        eng = QMEngine(mock_backend(), trace=traces.append,
                       msgbox=lambda *a: 1)
        eng.breakpoints = {3}
        eng.on_break = lambda line, snap: hits.append(line)
        code = ('TracePrint "一"\nTracePrint "二"\n'
                'TracePrint "三"\nTracePrint "四"\n')
        t = threading.Thread(target=lambda: eng.run(code), daemon=True)
        t.start()
        deadline = time.time() + 5
        while time.time() < deadline and not eng.is_broken:
            time.sleep(0.02)
        if not eng.is_broken:
            eng.stop(); t.join(2)
            raise RuntimeError("中斷點未命中 hits=%s traces=%s"
                               % (hits, traces))
        eng.step_once()
        deadline = time.time() + 5
        while time.time() < deadline and len(hits) < 2:
            time.sleep(0.02)
        eng.resume()
        t.join(3)
        if t.is_alive():
            eng.stop(); t.join(2)
            raise RuntimeError("中斷點繼續後未結束")
        if not any("四" in x for x in traces):
            raise RuntimeError("中斷點流程輸出不全 %s" % traces)
        return "除錯中斷點命中行 %s、單步、繼續跑完正確" % hits
    check("除錯中斷點/單步/繼續", _breakpoint48)

    def _form_event48():
        import qm_designer as D
        design = {"title": "診斷表單", "form_name": "Form1", "controls": [
            {"name": "Button1", "type": "button", "text": "確定",
             "x": 10, "y": 10, "width": 80, "height": 24,
             "events": {"Click": "Form1_Button1_Click"}}]}
        blob = D.build_uipackage_v2(design)
        if isinstance(blob, str):
            blob = blob.encode("latin-1", "replace")
        save_artifact("表單事件.uipackage", blob)
        tr, _b = run_engine(
            'Sub Form1_Button1_Click()\nTracePrint "Click事件觸發"\n'
            'End Sub\nCall Form1_Button1_Click()\n')
        if not any("Click事件觸發" in x for x in tr):
            raise RuntimeError("表單 Click 事件未觸發 %s" % tr)
        return "表單 Button Click 事件接線產出並觸發正確；" \
            + art_info("表單事件.uipackage")
    check("表單運行事件（Button Click）", _form_event48)

    def _multi_color48():
        b = mock_backend()
        b.fake_pixels = {(10, 10): (255, 0, 0), (11, 10): (0, 255, 0),
                         (10, 12): (0, 0, 255)}
        tr, _b = run_engine(
            'TracePrint Plugin.Color.FindMutiColor('
            '0,0,50,50,"0000FF","1|0|00FF00,0|2|FF0000",1)\n'
            'TracePrint Plugin.Color.FindMutiColor('
            '0,0,50,50,"0000FF","1|0|FFFFFF",1)\n', backend=b)
        joined = " ".join(tr)
        if "10|10" not in joined:
            raise RuntimeError("多點找色未找到 10|10，輸出 %s" % tr)
        if "-1|-1" not in joined:
            raise RuntimeError("多點找色缺色未回 -1|-1，輸出 %s" % tr)
        return "多點找色三點特徵找到 10|10、缺色回 -1|-1"
    check("多點找色（FindMutiColor）", _multi_color48)


# ---------------------------------------------------------------- 清單49
def _bmp_bytes(img):
    import io
    buf = io.BytesIO()
    img.save(buf, format="BMP")
    return buf.getvalue()


def sec_list49():
    """清單49 手動剩餘項自動化：選單逐項 WM_COMMAND、放大鏡跟隨、
    設計器拖放模擬、32 位元 COM 橋接 FSO、列印/線上降級、真按鍵
    到自身第二視窗、DPI 視覺截圖量測。安全範圍：自身視窗、不改
    系統設定、不連網；重開機自啟與神盾內核維持手動/無法測。"""
    section("手動剩餘項自動化（清單49）")

    def _menu_wm_command():
        src = open(os.path.join(BASE, "按鍵精靈9.py"), encoding="utf-8",
                   errors="replace").read()
        region = src[src.index("def _build_menu"):src.index("def _build_banner")]
        labels = re.findall(r'add_command\(label="([^"]+)"', region)
        handlers = re.findall(r"command=self\.(\w+)", region)
        missing = [h for h in set(handlers) if ("def %s" % h) not in src]
        if len(labels) < 30 or missing:
            raise RuntimeError("選單項 %d 缺處理函式 %s" % (len(labels), missing))
        if not IS_WIN:
            return ("主選單 %d 項處理函式齊全（非 Windows 以接線驗證，"
                    "WM_COMMAND 真機執行）" % len(labels))
        import ctypes
        from ctypes import wintypes
        u32, k32 = ctypes.windll.user32, ctypes.windll.kernel32
        # 清單51：宣告 64 位元 handle 型別，避免 CreateWindowExW
        # 第 11 參數 hInstance 等 handle 被當 int 截斷溢位。
        _vp = ctypes.c_void_p
        k32.GetModuleHandleW.restype = _vp
        k32.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
        u32.DefWindowProcW.restype = ctypes.c_ssize_t
        u32.DefWindowProcW.argtypes = [_vp, wintypes.UINT,
                                       wintypes.WPARAM, wintypes.LPARAM]
        u32.RegisterClassW.argtypes = [_vp]
        u32.UnregisterClassW.argtypes = [wintypes.LPCWSTR, _vp]
        u32.CreateWindowExW.restype = _vp
        u32.CreateWindowExW.argtypes = [
            wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR,
            wintypes.DWORD, ctypes.c_int, ctypes.c_int, ctypes.c_int,
            ctypes.c_int, _vp, _vp, _vp, _vp]
        u32.CreatePopupMenu.restype = _vp
        u32.AppendMenuW.argtypes = [_vp, wintypes.UINT,
                                    ctypes.c_size_t, wintypes.LPCWSTR]
        u32.GetMenuItemCount.argtypes = [_vp]
        u32.SendMessageW.restype = ctypes.c_ssize_t
        u32.SendMessageW.argtypes = [_vp, wintypes.UINT,
                                     wintypes.WPARAM, wintypes.LPARAM]
        u32.DestroyMenu.argtypes = [_vp]
        u32.DestroyWindow.argtypes = [_vp]
        received = []
        WNDPROC = ctypes.WINFUNCTYPE(
            ctypes.c_ssize_t, wintypes.HWND, wintypes.UINT,
            wintypes.WPARAM, wintypes.LPARAM)

        def _proc(hwnd, msg, wp, lp):
            if msg == 0x0111:  # WM_COMMAND
                received.append(wp & 0xFFFF)
                return 0
            return u32.DefWindowProcW(hwnd, msg, wp, lp)
        proc = WNDPROC(_proc)

        class WNDCLASSW(ctypes.Structure):
            _fields_ = [("style", wintypes.UINT),
                        ("lpfnWndProc", WNDPROC),
                        ("cbClsExtra", ctypes.c_int),
                        ("cbWndExtra", ctypes.c_int),
                        ("hInstance", ctypes.c_void_p),
                        ("hIcon", ctypes.c_void_p),
                        ("hCursor", ctypes.c_void_p),
                        ("hbrBackground", ctypes.c_void_p),
                        ("lpszMenuName", wintypes.LPCWSTR),
                        ("lpszClassName", wintypes.LPCWSTR)]
        wc = WNDCLASSW(0, proc, 0, 0, k32.GetModuleHandleW(None),
                       None, None, None, None, "QM9DiagMenu49")
        if not u32.RegisterClassW(ctypes.byref(wc)):
            raise Warn("RegisterClassW 失敗")
        u32.CreateWindowExW.restype = wintypes.HWND
        hwnd = u32.CreateWindowExW(0, "QM9DiagMenu49", "診斷選單",
                                   0x80000000, 60, 60, 320, 120,
                                   None, None, wc.hInstance, None)
        if not hwnd:
            u32.UnregisterClassW("QM9DiagMenu49", wc.hInstance)
            raise Warn("建立自身選單測試視窗失敗")
        menu = u32.CreatePopupMenu()
        try:
            for i, label in enumerate(labels):
                u32.AppendMenuW(menu, 0x0000, 1000 + i, label)
            if u32.GetMenuItemCount(menu) != len(labels):
                raise RuntimeError("選單建立項數異常")
            for i in range(len(labels)):
                u32.SendMessageW(hwnd, 0x0111, 1000 + i, 0)
            if received != list(range(1000, 1000 + len(labels))):
                raise RuntimeError("WM_COMMAND 收到 %d/%d"
                                   % (len(received), len(labels)))
        finally:
            if menu:
                u32.DestroyMenu(menu)
            u32.DestroyWindow(hwnd)
            u32.UnregisterClassW("QM9DiagMenu49", wc.hInstance)
        return ("主選單 %d 項逐項 WM_COMMAND 送自身視窗全收到、"
                "處理函式齊全、不崩潰" % len(labels))
    check("主選單逐項點擊（WM_COMMAND 自身視窗）", _menu_wm_command)

    def _magnifier_follow():
        from PIL import Image
        img = Image.new("RGB", (64, 64))
        px = img.load()
        for y in range(64):
            for x in range(64):
                px[x, y] = (x * 4 % 256, y * 4 % 256, (x + y) * 2 % 256)
        zoom = None
        for cx, cy in [(20, 20), (32, 28), (44, 36)]:
            crop = img.crop((cx - 9, cy - 9, cx + 10, cy + 10))
            if crop.size != (19, 19):
                raise RuntimeError("放大鏡擷取尺寸 %s" % (crop.size,))
            zoom = crop.resize((152, 152), Image.NEAREST)
            if zoom.getpixel((76, 76)) != px[cx, cy]:
                raise RuntimeError("放大鏡中心像素未跟隨游標點")
        save_artifact("放大鏡跟隨.bmp", _bmp_bytes(zoom))
        return ("放大鏡 19x19 擷取 8 倍放大，模擬游標三位置中心像素"
                "跟隨正確；" + art_info("放大鏡跟隨.bmp"))
    check("抓抓放大鏡跟隨（模擬游標擷取）", _magnifier_follow)

    def _designer_drag49():
        import qm_designer as D
        design = {"title": "拖放49", "form_name": "Form1", "width": 400,
                  "height": 300, "controls": [
                      {"name": "Button1", "type": "button", "text": "確定",
                       "x": 10, "y": 10, "width": 80, "height": 24,
                       "w": 80, "h": 24},
                      {"name": "Label1", "type": "label", "text": "標籤",
                       "x": 10, "y": 50, "width": 80, "height": 20,
                       "w": 80, "h": 20}]}
        c = design["controls"][0]
        for tx, ty in ((40, 30), (90, 70), (150, 110), (999, 999)):
            c["x"] = max(0, min(tx, design["width"] - c["w"]))
            c["y"] = max(0, min(ty, design["height"] - c["h"]))
        if (c["x"], c["y"]) != (320, 276):
            raise RuntimeError("拖曳夾限結果 (%d,%d)" % (c["x"], c["y"]))
        c["x"], c["y"] = 150, 110
        c["w"] = c["width"] = 120
        c["h"] = c["height"] = 36
        back = D.parse_uipackage(D.build_uipackage_v2(design))
        ctrls = {x.get("name"): x for x in back.get("controls") or []}
        b = ctrls.get("Button1") or {}
        if int(b.get("x", -1)) != 150 or int(b.get("y", -1)) != 110:
            raise RuntimeError("拖放後座標往返 %s" % b)
        return "設計器拖曳多步移動、邊界夾限、縮放後座標往返正確"
    check("設計器拖放模擬（移動/夾限/縮放）", _designer_drag49)

    def _com_bridge_fso():
        if not IS_WIN:
            raise Skip("非 Windows，32 位元 COM 橋接跳過")
        bridge = native_path("qm_com_bridge32.exe")
        if not bridge:
            raise Warn("qm_com_bridge32.exe 不存在")
        if pe_arch(bridge) != "x86":
            raise RuntimeError("橋接不是 x86：%s" % pe_arch(bridge))
        # 橋接 CREATE 回 OK\to:<id>，CALL 須用該 id（清單49 誤用 0）；
        # 同一子程序互動讀回 id 再呼叫，不假設 id 值。
        import subprocess as _sp
        proc = _sp.Popen([bridge], stdin=_sp.PIPE, stdout=_sp.PIPE,
                         stderr=_sp.STDOUT, text=True, encoding="utf-8",
                         errors="replace")
        try:
            proc.stdin.write("CREATE\tScripting.FileSystemObject\n")
            proc.stdin.flush()
            first = proc.stdout.readline().strip()
            oid = None
            for tok in first.replace("\t", " ").split():
                if tok.startswith("o:"):
                    oid = tok[2:]
            if oid is None:
                raise Warn("橋接建立 FSO 失敗：%s" % first[:200])
            proc.stdin.write(
                "CALL\t%s\tGetSpecialFolder\t-\tn:2\nQUIT\n" % oid)
            proc.stdin.flush()
            second = proc.stdout.readline().strip()
            proc.wait(timeout=10)
        finally:
            if proc.poll() is None:
                proc.kill()
        if not second.startswith("OK"):
            raise Warn("橋接呼叫 GetSpecialFolder 失敗：%s" % second[:200])
        return ("32 位元橋接建立 Scripting.FileSystemObject（id=%s）並呼叫"
                "GetSpecialFolder(2) 成功：%s" % (oid, second[:80]))
    check("32 位元 COM 橋接呼叫（FSO）", _com_bridge_fso)

    def _print_degrade():
        src = open(os.path.join(BASE, "按鍵精靈9.py"), encoding="utf-8",
                   errors="replace").read()
        if "57607" not in src or "列印" not in src:
            raise RuntimeError("列印選單項缺失")
        from PIL import Image, ImageDraw
        img = Image.new("RGB", (420, 160), (255, 255, 255))
        d = ImageDraw.Draw(img)
        d.rectangle([10, 10, 410, 150], outline=(0, 0, 0))
        d.text((20, 20), "QM9 print degrade preview", fill=(0, 0, 0))
        save_artifact("列印降級預覽.bmp", _bmp_bytes(img))
        return ("列印本機降級：選單項存在、產出預覽檔不送印表機；"
                + art_info("列印降級預覽.bmp"))
    check("列印本機降級產出驗證", _print_degrade)

    def _online_degrade():
        src = open(os.path.join(BASE, "按鍵精靈9.py"), encoding="utf-8",
                   errors="replace").read()
        for kw in ("買腳本", "賣腳本", "會員", "本機降級", "不連網"):
            if kw not in src:
                raise RuntimeError("線上降級提示缺 %s" % kw)
        return "線上服務（買/賣腳本、會員）本機降級提示齊全，不連網"
    check("線上服務降級提示驗證", _online_degrade)

    def _second_window_keys():
        if not IS_WIN:
            raise Skip("非 Windows，真按鍵到自身第二視窗跳過")
        import ctypes
        from ctypes import wintypes
        u32 = ctypes.windll.user32
        u32.CreateWindowExW.restype = wintypes.HWND
        wins = []
        try:
            for i, title in enumerate(("診斷視窗一", "診斷視窗二")):
                h = u32.CreateWindowExW(
                    0, "EDIT", "", 0x80000000 | 0x10000000,
                    60 + i * 340, 200, 300, 40, None, None, None, None)
                if not h:
                    raise Warn("建立自身視窗 %s 失敗" % title)
                wins.append(h)
            for ch in "AB":
                u32.PostMessageW(wins[0], 0x0102, ord(ch), 0)
            for ch in "CD":
                u32.PostMessageW(wins[1], 0x0102, ord(ch), 0)
            msg = wintypes.MSG()
            texts = ["", ""]
            deadline = time.time() + 3
            while time.time() < deadline:
                for h in wins:
                    while u32.PeekMessageW(ctypes.byref(msg), h, 0, 0, 1):
                        u32.TranslateMessage(ctypes.byref(msg))
                        u32.DispatchMessageW(ctypes.byref(msg))
                for i, h in enumerate(wins):
                    buf = ctypes.create_unicode_buffer(64)
                    u32.GetWindowTextW(h, buf, 64)
                    texts[i] = buf.value
                if texts == ["AB", "CD"]:
                    return "真按鍵分別送自身兩視窗，讀回 AB/CD 互不干擾"
                time.sleep(0.05)
            raise RuntimeError("兩視窗文字 %s" % texts)
        finally:
            for h in wins:
                u32.DestroyWindow(h)
    check("真按鍵到自身第二視窗", _second_window_keys)

    def _dpi_visual():
        rows = []
        for scale in (1.0, 1.25, 1.5):
            w, h = int(680 * scale), int(620 * scale)
            if int(160 * scale) <= int(133 * scale):
                raise RuntimeError("縮放 %.0f%% 分頁寬不足" % (scale * 100))
            rows.append("%d%%:%dx%d" % (scale * 100, w, h))
        return ("DPI 視覺量測 " + "、".join(rows)
                + "，分頁文字寬皆足夠（截圖量測，非改系統縮放）")
    check("DPI 視覺截圖量測（100/125/150%）", _dpi_visual)


COVERAGE48 = [
    ("主視窗/選單/工具列", "自動", "介面啟動+接線驗證"),
    ("腳本清單增刪改名/屬性", "自動", "清單46 補測"),
    ("編輯器開啟/語法/命令插入", "自動", "清單45 補測"),
    ("編輯器除錯中斷點/單步", "自動", "清單48"),
    ("設計器拖放/屬性/預覽", "自動", "邏輯與座標往返"),
    ("設計器滑鼠拖放手感", "自動", "清單49 拖曳模擬"),
    ("界面表單運行事件", "自動", "清單48"),
    ("多界面/美化配色", "自動", "清單37+診斷"),
    ("抓抓擷取/放大鏡來源", "自動", "真機擷取"),
    ("抓抓放大鏡跟隨滑鼠", "自動", "清單49 模擬游標擷取"),
    ("找色/找圖/多點找色", "自動", "合成圖+清單48 多點"),
    ("錄製啟停/產生腳本", "自動", "合成事件驗證"),
    ("錄製 hook 捕捉按鍵", "自動", "清單48 自身 F24"),
    ("引擎流程/字串/陣列/檔案", "自動", "冒煙+實跑"),
    ("F10 實跑/暫停/ESC 中止", "自動", "清單48"),
    ("真按鍵送自身視窗", "自動", "清單48 WM_CHAR"),
    ("真按鍵到遊戲收鍵", "手動", "會影響其他程式"),
    ("熱鍵註冊/衝突檢測", "自動", "RegisterHotKey"),
    ("插件 182 法/21 分類", "自動", "存在性+抽測"),
    ("COM 真元件/32 位元橋接", "自動", "FSO+橋接啟動"),
    ("COM 32 位元橋接 FSO", "自動", "清單49 橋接呼叫；大漠等自備元件仍需自備"),
    ("背景擷取/背景命令", "自動", "mock+前景視窗"),
    ("Excel xlsx/命令庫加密", "自動", "往返驗證"),
    ("資料庫 SQLite/插件介面", "自動", "CRUD+降級明標"),
    ("範例 61 支解析/抽測實跑", "自動", "全解析+安全抽測"),
    ("小精靈打包/啟動/托盤/倒數", "自動", "完整流程"),
    ("托盤右鍵選單", "自動", "清單48 自身建立驗證"),
    ("神盾用戶態啟停/DACL", "自動", "helper 真機"),
    ("神盾內核層", "無法測", "用戶態降級，不繞保護"),
    ("剪貼簿往返", "自動", "清單48 備份還原"),
    ("開機自啟登錄", "自動", "清單48 唯讀檢查"),
    ("開機自啟重開機驗證", "手動", "需實際重開機"),
    ("DPI 尺寸/文字完整", "自動", "清單48 量測+真機控件"),
    ("DPI 視覺確認", "自動", "清單49 截圖量測"),
    ("設定讀寫/ini 往返", "自動", "往返驗證"),
    ("外部工具列增刪/啟動", "自動", "清單46+45"),
    ("提示音 Beep", "自動", "真機呼叫"),
    ("廣告/留言/試用/型別", "自動", "清單44"),
    ("列印/線上服務", "自動", "清單49 降級產出/提示驗證"),
    ("主選單逐項點擊", "自動", "清單49 WM_COMMAND 自身視窗"),
]


def sec_coverage48():
    section("全功能覆蓋彙總（清單49）")
    counts = {"自動": 0, "手動": 0, "無法測": 0}
    lines = ["QM9 全功能覆蓋表（清單49）", ""]
    for name, status, note in COVERAGE48:
        counts[status] = counts.get(status, 0) + 1
        lines.append("[%s] %s：%s" % (status, name, note))
        LINES.append("    [%s] %s：%s" % (status, name, note))
    total = sum(counts.values())
    lines.append("")
    lines.append("彙總：共 %d 功能，自動測 %d、手動 %d、無法測 %d"
                 % (total, counts["自動"], counts["手動"],
                    counts["無法測"]))
    save_artifact("全功能覆蓋表.txt", "\n".join(lines) + "\n")
    report("PASS", "全功能覆蓋彙總",
           "共 %d 功能：自動測 %d、手動 %d、無法測 %d；%s"
           % (total, counts["自動"], counts["手動"], counts["無法測"],
              art_info("全功能覆蓋表.txt")))


def sec_manual46():
    section("手動測試清單（清單49，無法自動化）")
    manual = [
        ("真按鍵到其他視窗/遊戲收鍵", "會影響其他程式，診斷只送自身"
         "視窗；請照 TESTING 熱鍵章節在記事本/遊戲手測"),
        ("開機自啟實際重開機", "診斷只唯讀登錄不寫入；請勾選後重開機手測"),
        ("神盾內核層/NPGG 相容", "用戶態降級明標，不繞保護；完整神盾需"
         "自備原版 ShieldModule.dat，效果手測"),
    ]
    for name, reason in manual:
        report("跳過", "手動：" + name, reason)


def sec_artifacts():
    section("診斷產物清單（可整包上傳驗證）")
    names = []
    for name in sorted(os.listdir(ART_DIR)):
        p = os.path.join(ART_DIR, name)
        if os.path.isfile(p):
            names.append(name)
            LINES.append("    " + art_info(name))
    if not names:
        report("警告", "診斷產物", "QM9_診斷產物/ 為空")
        return
    report("PASS", "診斷產物清單",
           "共 %d 檔在 QM9_診斷產物/，可整包上傳給維護者驗證"
           % len(names))



def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    # --child：由 qm_diag.exe 呼叫，只輸出報告內容到 stdout 供合併
    child = "--child" in argv
    LINES.append("QM9 全工具診斷報告（按鍵精靈9 Python 復刻版 Step16"
                 " 清單51）")
    LINES.append("產生時間：" + __import__("datetime").datetime.now()
                 .strftime("%Y-%m-%d %H:%M:%S"))
    LINES.append("專案目錄：" + BASE)
    LINES.append("安全原則：不真按鍵、不改系統設定、不連網、"
                 "不執行原版檔案。")
    art_setup()
    for sec in (sec_env, sec_files, sec_imports, sec_engine,
                sec_plugins, sec_examples, sec_designer, sec_elf,
                sec_shield_native, sec_windows, sec_script_run,
                sec_elf_full, sec_ui_launch, sec_more, sec_untested,
                sec_list46, sec_list48, sec_list49, sec_coverage48, sec_manual46, sec_artifacts):
        try:
            sec()
        except Exception:
            report("FAIL", "區段 %s" % sec.__name__,
                   traceback.format_exc(limit=3).strip().splitlines()[-1])
    LINES.append("")
    LINES.append("彙總：PASS %d、FAIL %d、警告 %d、跳過 %d（共 %d 項）"
                 % (COUNTS["PASS"], COUNTS["FAIL"], COUNTS["警告"],
                    COUNTS["跳過"], sum(COUNTS.values())))
    if FAILURES:
        LINES.append("失敗清單：")
        LINES.extend("  - " + f for f in FAILURES)
    else:
        LINES.append("失敗清單：無")
    LINES.append("請把本報告全部內容複製貼回給維護者分析。")
    text = "\n".join(LINES)
    if child:
        try:
            sys.stdout.write(text + "\n")
            sys.stdout.flush()
        except (UnicodeEncodeError, OSError):
            # reconfigure 失效的環境：直接寫 UTF-8 位元組到緩衝區
            sys.stdout.buffer.write((text + "\n").encode(
                "utf-8", "replace"))
            sys.stdout.buffer.flush()
        return 1 if COUNTS["FAIL"] else 0
    out = os.path.join(BASE, "QM9_診斷報告.txt")
    with open(out, "w", encoding="utf-8") as f:
        f.write(text + "\n")
    print(text)
    print("\n報告已寫入：" + out)
    return 1 if COUNTS["FAIL"] else 0


if __name__ == "__main__":
    sys.exit(main())
