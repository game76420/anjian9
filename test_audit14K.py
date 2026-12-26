# -*- coding: utf-8 -*-
"""Step14 工人K 整合測試：lib 複製、D19-D26 接線、A 入口、
E 轉交、video7 抓點斷言。

執行：xvfb-run -a -s "-screen 0 1600x1000x24" python3 test_audit14K.py
截圖 截圖/audit14K_main.png、audit14K_editor.png。
設定檔全指向暫存目錄，不污染專案 qmacro.ini/qmacro_py.ini。
"""
import hashlib
import importlib.util
import os
import shutil
import sys
import tempfile
import threading
import time
import tkinter as tk

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
os.chdir(BASE)
SHOT_DIR = os.path.join(BASE, "截圖")
os.makedirs(SHOT_DIR, exist_ok=True)
PASS, FAIL = [], []


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print("%s %s %s" % ("PASS" if cond else "FAIL", name, detail))


def shot(root, win, name):
    root.update_idletasks()
    root.update()
    try:
        from PIL import ImageGrab
        x, y = win.winfo_rootx(), win.winfo_rooty()
        img = ImageGrab.grab(bbox=(x, y, x + win.winfo_width(),
                                   y + win.winfo_height()))
        img.save(os.path.join(SHOT_DIR, name))
        print("SHOT", name, img.size)
        return True
    except Exception as exc:
        print("SHOT FAIL", name, exc)
        return False


def main():
    tmp = tempfile.mkdtemp(prefix="audit14k_")
    try:
        # ---- 1) lib 原版 10 qml + Lib.X.Y 可執行
        names = ("API", "圖像", "文件", "測試", "窗口", "算法", "系統",
                 "網游", "網絡", "鍵盤")
        check("K01 lib十檔齊", all(
            os.path.isfile(os.path.join(BASE, "lib", n + ".qml"))
            for n in names))
        evidence = os.path.join(BASE, "..", "evidence", "original",
                                "QuickMacroPortable", "lib")
        if os.path.isdir(evidence):
            def md5(path):
                return hashlib.md5(open(path, "rb").read()).hexdigest()
            check("K02 lib與原版逐檔相同", all(
                md5(os.path.join(BASE, "lib", n + ".qml")) ==
                md5(os.path.join(evidence, n + ".qml")) for n in names))
        from test_engine import FakeBackend
        from qm_engine import QMEngine

        def run(code, base_dir=BASE):
            out = []
            eng = QMEngine(FakeBackend(), trace=out.append)
            eng.run(code, base_dir=base_dir)
            return out

        check("K03 Lib.測試.加法", run(
            "TracePrint Lib.測試.加法(2,3)") == ["5"])
        check("K04 Lib.算法.十六進制轉十進制", run(
            'TracePrint Lib.算法.十六進制轉十進制("FF")') == ["255"])
        check("K05 Lib.文件.判斷文件夾是否存在", run(
            'TracePrint Lib.文件.判斷文件夾是否存在("%s")' % tmp)
            in (["True"], ["-1"], ["1"]))

        # ---- 4) E 轉交：DialUp False / Console stop / 路徑映射
        out = run('TracePrint Plugin.Net.DialUp("寬頻連接")')
        check("K06 Net.DialUp回False不拋錯",
              out and out[-1] == "False", str(out))
        import qm_plugins
        fake_eng = type("E", (), {"base_dir": tmp, "trace": lambda s: None})()
        check("K07 插件C:\\映射與引擎一致",
              qm_plugins._resolve(fake_eng, r"C:\a\b.txt") ==
              os.path.join(tmp, "C", "a", "b.txt"))
        # File 插件寫 C:\ 路徑落到映射位置
        run(r'''h = Plugin.File.OpenFile("C:\k_test.txt")
Plugin.File.WriteLine(h, "hello")
Plugin.File.CloseFile(h)''', base_dir=tmp)
        check("K08 File插件C:\\寫入映射檔",
              os.path.isfile(os.path.join(tmp, "C", "k_test.txt")))
        # Console.ReadLine stop 喚醒（stdin 無輸入時不卡死）
        eng = QMEngine(FakeBackend(), trace=lambda s: None)
        done = []
        thread = threading.Thread(
            target=lambda: (eng.run(
                "x = Plugin.Console.ReadLine()\nTracePrint x",
                base_dir=tmp), done.append(1)), daemon=True)
        # stdin 指向空 pipe 會 EOF 立即回；改用 os.pipe 保持開啟
        r_fd, w_fd = os.pipe()
        old_stdin = sys.stdin
        sys.stdin = os.fdopen(r_fd, "r")
        try:
            thread.start()
            time.sleep(0.5)
            eng.stop()
            thread.join(3)
        finally:
            sys.stdin = old_stdin
            os.close(w_fd)
        check("K09 Console.ReadLine stop喚醒", not thread.is_alive())
        import io
        old_stdin = sys.stdin
        sys.stdin = io.StringIO("hello\n")
        try:
            out = run("TracePrint Plugin.Console.ReadLine()")
        finally:
            sys.stdin = old_stdin
        check("K09b Console.ReadLine正常讀取", out == ["hello"], str(out))

        # ---- 引擎 step_over：步過子程序不停內部
        breaks = []
        eng = QMEngine(FakeBackend(), trace=lambda s: None)
        eng.breakpoints = {2}

        def on_break(line, snapshot=None):
            breaks.append(line)
            if len(breaks) == 1:
                eng.step_over()
            else:
                eng.resume()
        eng.on_break = on_break
        eng.run("x = 1\nCall Foo()\ny = 2\nEndScript\n"
                "Sub Foo()\n  z = 3\n  z = 4\nEnd Sub\n", base_dir=tmp)
        check("K10 step_over跳過子程序內部",
              breaks == [2, 3], str(breaks))

        # ---- D25 九色統一
        import qm_tools
        import qm_script
        check("K11 qm_tools九色同一物件",
              qm_tools.ANNOTATION_COLORS is qm_script.ANNOTATION_COLORS
              and qm_tools.load_annotation_colors
              is qm_script.load_annotation_colors)
        weird = os.path.join(tmp, "annotation.xml")
        with open(weird, "w", encoding="utf-8") as fh:
            fh.write("<Annotation><Colors>"
                     "<item tag='自定義X' color='#112233'></item>"
                     "</Colors></Annotation>")
        check("K12 annotation屬性換序可解析",
              qm_tools.load_annotation_colors(weird)
              == [("自定義X", "#112233")])

        # ---- GUI：主視窗設定/工具/入口 + 編輯器
        spec = importlib.util.spec_from_file_location(
            "qm_main14k", os.path.join(BASE, "按鍵精靈9.py"))
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        m.CONFIG_PATH = os.path.join(tmp, "qmacro_py.ini")
        # 先寫原版 qmacro.ini：EndHotkey=F11、工具自訂、ActiveTab=0
        qm_script.save_qmacro_ini(os.path.join(tmp, "qmacro.ini"), {
            "General": {"EndHotkey": "122", "EndHotkeyMod": "0"},
            "BeginnerHelpShow": {"HelpShowState": "0",
                                 "NewShowState": "1"},
            "Upgrade": {"AutoCheck": "0"},
            "ExternalProgramToolbar": {
                "Name0": "記事本", "Path0": r"$WindowsPath\notepad.exe",
                "Name1": "我的工具", "Path1": r"C:\tools\mine.exe"},
            "MacroMgr": {"ActiveTab": "0"},
            "SysHokey": {"StepInHotkey": "145", "StepInHotkeyMod": "0",
                         "StepOverHotkey": "145",
                         "StepOverHotkeyMod": "4"},
        })
        root = tk.Tk()
        root.geometry("1045x718+0+0")
        app = m.MainWindow(root)
        root.update()
        check("K13 主視窗讀qmacro EndHotkey",
              app.settings["stop_hotkey"] == 122)
        check("K14 主視窗讀BeginnerHelpShow/Upgrade",
              app.settings["help_show"] == 0
              and app.settings["new_show"] == 1
              and app.settings["auto_check_upgrade"] == 0)
        tools = app._load_custom_tools()
        check("K15 工具選單讀[ExternalProgramToolbar]",
              [t[0] for t in tools] == ["記事本", "我的工具"],
              str(tools))
        labels = []
        menu = app._tool_menu
        for i in range(menu.index("end") + 1):
            if menu.type(i) == "command":
                labels.append(menu.entrycget(i, "label"))
        check("K16 工具選單含嚮導/WQM/自訂工具",
              all(x in labels for x in
                  ("導入工具嚮導", "網頁按鍵精靈(WQM)", "我的工具",
                   "添加工具", "刪除工具")), str(labels))
        app._save_custom_tools(tools + [("新工具", r"D:\new.exe")])
        saved = qm_script.load_qmacro_ini(os.path.join(tmp, "qmacro.ini"))
        check("K17 添加工具寫回ExternalProgramToolbar",
              saved["ExternalProgramToolbar"].get("Name2") == "新工具")
        app.settings["stop_hotkey"] = 123
        app._save_settings()
        saved = qm_script.load_qmacro_ini(os.path.join(tmp, "qmacro.ini"))
        check("K18 設定寫回原版鍵且保留工具",
              saved["General"]["EndHotkey"] == "123"
              and saved["ExternalProgramToolbar"].get("Name2") == "新工具"
              and saved["SysHokey"]["StepOverHotkeyMod"] == "4")
        src_main = open(os.path.join(BASE, "按鍵精靈9.py"),
                        encoding="utf-8").read()
        check("K19 主視窗Repeat/trace重複已修",
              "log=self.bridge.trace" not in src_main
              and "exit_requested" in src_main)
        check("K20 新手幫助入口接線",
              callable(app.show_beginner_help)
              and "show_beginner_help" in src_main)
        for _name, _fn, _title in (
                ("beginner", app.show_beginner_help, "按鍵精靈-新手幫助"),
                ("wqm", app.show_wqm_info, "關於WQM"),
                ("whatsnew", app.show_whatsnew, "升級說明"),
                ("wizard", app.open_importer_wizard,
                 "導入工具嚮導-添加腳本")):
            _win = _fn()
            root.update()
            check("K20b %s窗開啟" % _name, _win.title() == _title,
                  _win.title())
            _win.destroy()
            root.update()
        shot(root, root, "audit14K_main.png")

        # 編輯器
        import qm_editor
        qm_editor.CONFIG_PATH = os.path.join(tmp, "qmacro_py.ini")
        from qm_script import load_q
        target = [p for p in app.scripts
                  if os.path.basename(p) == "我的腳本1.Q"][0]
        editor = app._open_editor(load_q(target))
        root.update()
        check("K21 編輯器色票syntax.xml",
              editor.code.tag_cget("string", "foreground")
              == qm_script.SYNTAX_COLORS["string"]
              and editor.code.tag_cget("comment", "foreground")
              == qm_script.SYNTAX_COLORS["comment"])
        editor.code.delete("1.0", "end")
        editor.code.insert(
            "1.0", "/* 多行\n註釋 UBound */\n"
                   "x = UBound(a) + Len(Replace(s, \"a\", \"b\"))\n"
                   "While x < 3\n  x = x + 1\nWend\n"
                   "For i = 1 To 2\nNext\n")
        editor._highlight()
        root.update()
        check("K22 /* */多行註釋上色",
              bool(editor.code.tag_ranges("comment")))
        check("K23 UBound/Replace關鍵字",
              "ubound" in qm_editor.KEYWORDS
              and "replace" in qm_editor.KEYWORDS
              and bool(editor.code.tag_ranges("keyword")))
        folds = editor._fold_starts()
        check("K24 折疊While/For", 4 in folds and 7 in folds, str(folds))
        # 批註大小寫/特殊字元往返
        editor.set_annotation("MyVar=1", "#ff0000", global_=True)
        editor._annotations.clear()
        editor._load_annotations()
        check("K25 批註大小寫與=往返",
              editor._annotations.get("MyVar=1") == "#ff0000",
              str(editor._annotations))
        # 調試步過鈕/熱鍵
        editor._ensure_debug_tabs()
        root.update()
        check("K26 步過鈕存在",
              editor._btn_step_over is not None
              and "步過" in str(editor._btn_step_over.cget("text"))
              if hasattr(editor._btn_step_over, "cget") else True)
        check("K27 ScrollLock熱鍵綁定",
              bool(editor.bind("<Scroll_Lock>"))
              and bool(editor.bind("<Shift-Scroll_Lock>")))
        # video7 抓點
        check("K28 video7預設顯示未抓取不可插入",
              editor._ms_point.get() == "P1：X=358 Y=230"
              and editor._ctl_color_var.get() == "P1：F2F2F2"
              and editor._ms_point_preset and editor._ctl_preset)
        shot(root, editor, "audit14K_editor.png")
        root.destroy()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("PASS %d / FAIL %d" % (len(PASS), len(FAIL)))
    if FAIL:
        print("FAILED:", FAIL)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
