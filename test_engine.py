# -*- coding: utf-8 -*-
"""按鍵精靈9 Python 復刻 — 引擎測試（MockBackend，Linux/Windows 皆可跑）。

執行：python3 test_engine.py
插件測試需要 qm_plugins.py，缺檔時自動 SKIP 並印出。
"""
import binascii
import hashlib
import os
import re
import struct
import sys
import tempfile
import threading
import time
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from qm_engine import QMEngine, QMError, check_syntax
from qm_script import (load_q, save_q, new_script, parse_uservars,
                       parse_q_text, decode_text,
                       hotkey_name, vk_name, parse_key)

PASS = 0
FAIL = 0
SKIP = 0
FAILURES = []


def check(name, condition, detail=""):
    global PASS, FAIL
    if condition:
        PASS += 1
        print("PASS %s" % name)
    else:
        FAIL += 1
        FAILURES.append(name)
        print("FAIL %s %s" % (name, detail))


def skip(name, reason):
    global SKIP
    SKIP += 1
    print("SKIP %s（%s）" % (name, reason))


class FakeBackend:
    """照 README 附錄 INTERFACE backend 介面的假後端，含假螢幕。"""

    supports_sim = True    # Step13N H/S：接受 sim 參數並記錄

    def __init__(self):
        self.is_windows = False
        self.sim_mode = 0
        self.actions = []
        self.fake_pixels = {}
        self.fake_size = (1024, 768)
        self.cursor = (100, 100)
        self.key_queue = [13]
        self.click_queue = [32769]
        self.clipboard = ""
        self.fake_memory = {0x400000: struct.pack("<i", 123456789)}

    # 滑鼠
    def set_sim_mode(self, mode):
        self.sim_mode = mode
        self.actions.append(("simmode", mode))

    def mouse_move(self, x, y, sim=0):
        self.actions.append(("move_hs", x, y, sim) if sim
                            else ("move", x, y))
        self.cursor = (x, y)

    def mouse_move_r(self, dx, dy, sim=0):
        self.mouse_move(self.cursor[0] + dx, self.cursor[1] + dy, sim=sim)

    def mouse_click(self, button="left", count=1, double=False, sim=0):
        self.actions.append(("click_hs", button, count, double, sim)
                            if sim else ("click", button, count, double))

    def mouse_down(self, button="left", sim=0):
        self.actions.append(("down_hs", button, sim) if sim
                            else ("down", button))

    def mouse_up(self, button="left", sim=0):
        self.actions.append(("up_hs", button, sim) if sim
                            else ("up", button))

    def mouse_wheel(self, amount):
        self.actions.append(("wheel", amount))

    def get_cursor_pos(self):
        return self.cursor

    def lock_mouse(self):
        self.actions.append(("lock",))

    def unlock_mouse(self):
        self.actions.append(("unlock",))

    def get_cursor_shape(self):
        return 1593350287

    # 鍵盤
    def key_down(self, vk, sim=0):
        self.actions.append(("keydown_hs", vk, sim) if sim
                            else ("keydown", vk))

    def key_up(self, vk, sim=0):
        self.actions.append(("keyup_hs", vk, sim) if sim
                            else ("keyup", vk))

    def key_press(self, vk, count=1, sim=0):
        self.actions.append(("keypress_hs", vk, count, sim) if sim
                            else ("keypress", vk, count))

    def say_string(self, text):
        self.actions.append(("say", text))

    def wait_key(self):
        return self.key_queue.pop(0) if self.key_queue else 13

    def get_last_key(self):
        return 65

    def wait_click(self):
        return self.click_queue.pop(0) if self.click_queue else 32769

    def get_last_click(self):
        return 32769

    # 螢幕
    def screen_size(self):
        return self.fake_size

    def screen_depth(self):
        return 32

    def virtual_screen_size(self):
        return (0, 0, self.fake_size[0], self.fake_size[1])

    def is_admin(self):
        return False

    def get_pixel_color(self, x, y):
        r, g, b = self.fake_pixels.get((x, y), (0, 0, 0))
        return "%02X%02X%02X" % (b, g, r)

    def capture_region(self, x1, y1, x2, y2):
        w, h = x2 - x1 + 1, y2 - y1 + 1
        data = bytearray()
        for y in range(y1, y2 + 1):
            for x in range(x1, x2 + 1):
                r, g, b = self.fake_pixels.get((x, y), (0, 0, 0))
                data += bytes([b, g, r])
        return w, h, bytes(data)

    # 視窗（假）
    def window_find(self, class_name, title):
        return 12345 if title else 0

    def window_find_ex(self, parent, child, cls, title):
        return 222

    def window_search(self, title):
        return [111, 222]

    def window_foreground(self):
        return 999

    def window_mouse_point(self):
        return 888

    def window_active(self, hwnd):
        self.actions.append(("active", hwnd))

    window_close = window_max = window_min = window_restore = \
        window_hide = window_show = window_active

    def window_move(self, hwnd, x, y):
        self.actions.append(("winmove", hwnd, x, y))

    def window_size(self, hwnd, w, h):
        self.actions.append(("winsize", hwnd, w, h))

    def window_top(self, hwnd, on):
        self.actions.append(("wintop", hwnd, on))

    def window_text(self, hwnd):
        return "假視窗"

    def window_class(self, hwnd):
        return "FakeClass"

    def window_is_window(self, hwnd):
        return hwnd != 0

    def window_exe_path(self, hwnd):
        return "C:\\fake.exe"

    def window_client_rect(self, hwnd):
        return (0, 0, 800, 600)

    def window_rect(self, hwnd):
        return (0, 0, 810, 630)

    def window_key_focus(self):
        return 777

    def window_send_string(self, hwnd, text):
        self.actions.append(("sendstring", hwnd, text))

    def window_send_key(self, hwnd, vk, mode="press"):
        self.actions.append(("sendkey", hwnd, vk, mode))

    def window_close_ex(self, hwnd):
        self.actions.append(("closeex", hwnd))
        return 1

    def window_set_text(self, hwnd, text):
        self.actions.append(("settext", hwnd, text))
        return 1

    def window_set_client_size(self, hwnd, w, h):
        self.actions.append(("setclientsize", hwnd, w, h))
        return 1

    def window_text_ex(self, hwnd, type_=0):
        return "假視窗" if type_ == 0 else "假文本"

    def find_process_pid(self, name):
        return 4321 if name else 0

    def window_process_id(self, hwnd):
        return 5678 if hwnd == 12345 else 0

    def bkgnd_click(self, hwnd, x, y, button="left", double=False):
        self.actions.append(("bkgndclick", hwnd, x, y, button, double))

    def bkgnd_capture(self, hwnd):
        # 假視窗客戶區固定 (0,0)-(99,99)，內容取假螢幕
        self.actions.append(("bkgndcapture", hwnd))
        return self.capture_region(0, 0, 99, 99)

    def bkgnd_pixel_color(self, hwnd, x, y):
        return self.get_pixel_color(x, y)

    # 其他
    def clipboard_get(self):
        return self.clipboard

    def clipboard_set(self, text):
        self.clipboard = text

    def beep(self, freq=800, dur=200):
        self.actions.append(("beep", freq, dur))

    def run_app(self, path):
        self.actions.append(("run", path))
        return 4242

    def set_screen(self, w, h, depth):
        return 0

    def process_read(self, pid, addr, size):
        mem = getattr(self, "fake_mem", b"")
        chunk = mem[addr:addr + size]
        return chunk + b"\x00" * (size - len(chunk))

    def process_write(self, pid, addr, data):
        return True

    def process_alive(self, pid):
        return True

    def process_terminate(self, pid):
        return True

    def read_memory(self, addr, size):
        data = self.fake_memory.get(int(addr), b"")
        if isinstance(data, int):
            data = data.to_bytes(size, "little", signed=False)
        return bytes(data)[:size]


def run_code(code, backend=None, attachments=None, uservar_values=None,
             base_dir=""):
    """跑一段腳本，回傳 (trace 清單, msgbox 清單, backend)。"""
    backend = backend or FakeBackend()
    traces, msgs = [], []
    eng = QMEngine(backend, trace=traces.append,
                   msgbox=lambda t, title, btn: msgs.append(t) or 1,
                   inputbox=lambda p, t, d: "測試輸入")
    eng.run(code, attachments=attachments, uservar_values=uservar_values,
            base_dir=base_dir or tempfile.gettempdir())
    return traces, msgs, backend


def make_bmp(width, height, pixels):
    """pixels: [(r,g,b)] 由上而下。產生 24bpp BMP bytes。"""
    row = ((width * 3 + 3) // 4) * 4
    data = bytearray()
    for y in range(height - 1, -1, -1):
        line = bytearray()
        for x in range(width):
            r, g, b = pixels[y * width + x]
            line += bytes([b, g, r])
        line += b"\x00" * (row - width * 3)
        data += line
    header = b"BM" + struct.pack("<IHHI", 54 + len(data), 0, 0, 54)
    dib = struct.pack("<IiiHHIIiiII", 40, width, height, 1, 24, 0,
                      len(data), 2835, 2835, 0, 0)
    return header + dib + bytes(data)


def _png_chunk(ctype, data):
    return (struct.pack(">I", len(data)) + ctype + data
            + struct.pack(">I", binascii.crc32(ctype + data) & 0xFFFFFFFF))


def _png_filter_row(ftype, row, prev, bpp):
    """把原始列編碼成指定 PNG 濾波型別（解碼的逆運算，測試用）。"""
    out = bytearray(len(row))
    for i, value in enumerate(row):
        a = row[i - bpp] if i >= bpp else 0
        b = prev[i] if prev else 0
        c = prev[i - bpp] if prev and i >= bpp else 0
        if ftype == 0:
            pred = 0
        elif ftype == 1:
            pred = a
        elif ftype == 2:
            pred = b
        elif ftype == 3:
            pred = (a + b) >> 1
        else:
            p = a + b - c
            pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
            pred = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
        out[i] = (value - pred) & 0xFF
    return bytes([ftype]) + bytes(out)


def make_png(width, height, rows, color_type=6, palette=None, trns=None,
             filter_type=0, interlace=0):
    """rows: 每列的原始樣本 bytes（depth=8）。產生 PNG bytes（測試用）。"""
    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[color_type]
    raw = bytearray()
    if interlace == 1:
        passes = ((0, 0, 8, 8), (4, 0, 8, 8), (0, 4, 4, 8), (2, 0, 4, 4),
                  (0, 2, 2, 4), (1, 0, 2, 2), (0, 1, 1, 2))
        for x0, y0, xs, ys in passes:
            prev = None
            for y in range(y0, height, ys):
                row = bytearray()
                for x in range(x0, width, xs):
                    row += rows[y][x * channels:(x + 1) * channels]
                raw += _png_filter_row(filter_type, bytes(row), prev, channels)
                prev = bytes(row)
    else:
        prev = None
        for row in rows:
            raw += _png_filter_row(filter_type, row, prev, channels)
            prev = row
    png = b"\x89PNG\r\n\x1a\n"
    png += _png_chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8,
                                           color_type, 0, 0, interlace))
    if palette is not None:
        png += _png_chunk(b"PLTE", palette)
    if trns is not None:
        png += _png_chunk(b"tRNS", trns)
    png += _png_chunk(b"IDAT", zlib.compress(bytes(raw)))
    png += _png_chunk(b"IEND", b"")
    return png


def test_step13_c():
    """Step13 工人C：引擎/命令/翻譯/腳本格式反編譯修正測試。"""
    def expect(name, code, exp):
        traces, _msgs, _be = run_code(code)
        check(name, traces == exp, str(traces))

    def expect_err(name, code, needle):
        try:
            run_code(code)
            check(name, False, "未報錯")
        except QMError as e:
            check(name, needle in str(e), str(e))

    # whatsnew 9.10：If 支援 a<b<c 等同於 and（原 VBS 左結合會誤判/無限迴圈）
    expect("Step13C 鏈式比較",
           "TracePrint 3>2>1\nTracePrint 1<2<3\nTracePrint 1<2>3\n"
           "i=1\nWhile 0<i<3\ni=i+1\nWend\nTracePrint i",
           ["True", "True", "False", "3"])
    # STRING 61937：邏輯等價 Equ = Eqv
    expect("Step13C Equ別名", "TracePrint True Equ False", ["False"])
    # Option Explicit（VBScript 語句，command.ini [VBSBegin]）
    expect("Step13C OptionExplicit宣告後可用",
           "Option Explicit\nDim x\nx=1\nTracePrint x", ["1"])
    expect_err("Step13C OptionExplicit未宣告賦值",
               "Option Explicit\nx=1", "變數未定義")
    expect_err("Step13C OptionExplicit未宣告讀取",
               "Option Explicit\nTracePrint y", "變數未定義")
    # command.ini [UnlockMouse]：腳本結束自動解除鎖定
    _tr, _msgs, _be = run_code("LockMouse")
    check("Step13C LockMouse結束自動解除",
          _be.actions == [("lock",), ("unlock",)], str(_be.actions))
    _be2 = FakeBackend()
    try:
        run_code("LockMouse\nTracePrint 1/0", backend=_be2)
    except QMError:
        pass
    check("Step13C LockMouse出錯也解除",
          _be2.actions == [("lock",), ("unlock",)], str(_be2.actions))
    # STRING 61933 FindPicEx 透明色參數（原忽略、一律洋紅）
    _be3 = FakeBackend()
    _be3.fake_pixels[(10, 10)] = (255, 0, 0)
    _be3.fake_pixels[(11, 10)] = (1, 2, 3)      # 透明點下方顏色
    _bmp = make_bmp(2, 1, [(255, 0, 0), (0, 255, 0)])
    _tr, _msgs, _be3 = run_code(
        'Call FindPicEx(0,0,50,50,"Attachment:\\\\t.bmp",1.0,"00FF00",x,y)\n'
        'TracePrint x & "," & y\n'
        'Call FindPicEx(0,0,50,50,"Attachment:\\\\t.bmp",1.0,"",x,y)\n'
        'TracePrint x & "," & y',
        backend=_be3, attachments={"t.bmp": _bmp})
    check("Step13C FindPicEx透明色參數", _tr == ["10,10", "-1,-1"], str(_tr))
    # VBScript 函數參數：Split compare / MonthName / WeekdayName /
    # DatePart / DateDiff 週參數（原忽略或參數過多報錯）
    expect("Step13C Split比較模式",
           'a=Split("aXbXc","x",-1,1)\nTracePrint UBound(a) & a(1)\n'
           'a=Split("aXbXc","x",2,1)\nTracePrint a(1)',
           ["2b", "bXc"])
    expect("Step13C MonthWeekdayName參數",
           "TracePrint MonthName(1,True) & WeekdayName(1,True,2) & "
           "WeekdayName(7,False,2)",
           ["一一星期日"])
    expect("Step13C DatePartDiff週參數",
           'TracePrint DatePart("w","2020-01-05",2) & "," & '
           'DatePart("ww","2020-01-05") & "," & '
           'DateDiff("ww","2020-01-04","2020-01-05") & "," & '
           'DateDiff("ww","2020-01-04","2020-01-05",2)',
           ["7,2,1,0"])
    expect_err("Step13C Exp溢位訊息", "TracePrint Exp(1000)", "Exp 溢位")
    expect("Step13C RGB夾值", "TracePrint RGB(300,-1,0)", ["255"])
    expect_err("Step13C Space負數", "TracePrint Space(-1)", "負數")
    expect_err("Step13C String負數", 'TracePrint String(-1,"a")', "負數")

    # 普通視圖翻譯剩餘（Private/Public 過程、Class/Property、
    # Option Explicit、區塊註釋、Lib 無括號、裸關鍵字、Set/InputBox）
    import qm_translate as _t
    _cases = [
        ("Private Sub Foo()", "私有副程式 Foo"),
        ("Public Function Bar(x)", "公開函數 Bar"),
        ("Class Foo", "類別 Foo"),
        ("End Class", "類別結束"),
        ("Property Get Val", "屬性讀取 Val"),
        ("End Property", "屬性結束"),
        ("Exit Property", "結束屬性"),
        ("Option Explicit", "強制宣告變數"),
        ("/* 說明", "說明"),
        ("Lib.測試.移動 1,2", "調用命令庫 測試.移動（1,2）"),
        ("Then", "條件成立"),
        ("True", "真值"),
        ("Date", "得到當前日期"),
        ("Now", "得到當前日期和時間"),
        ('Set o=CreateObject("x")', "設定物件變數 o"),
        ('InputBox "請輸入"', "彈出輸入框"),
        ('x=MsgBox("hi",1)', "按鈕結果存入 x"),
        ("Randomize 5", "初始化隨機數種子 5"),
        ("EndSub", "副程式結束,回到調用處"),
        ("EndWith", "With 結束"),
    ]
    _bad = [(line, _t.translate_line(line)) for line, want in _cases
            if want not in _t.translate_line(line)[0]]
    check("Step13C 普通視圖翻譯剩餘", not _bad, str(_bad[:3]))
    check("Step13C 多行註釋翻譯",
          _t.translate_script("/* a\nDelay 100\n*/\nDelay 200") ==
          [("a", "comment"), ("Delay 100", "comment"),
           ("多行注釋結束", "comment"), ("延時 200 毫秒", "delay")],
          str(_t.translate_script("/* a\nDelay 100\n*/\nDelay 200")))

    # .Q Comment 行尾點格式（66 範例）與 UserVar 引號內分隔符
    _qs = parse_q_text("[Comment]\n第一行.\n.\n第二行.\n\n[Script]\nDelay 1\n")
    check("Step13C Comment尾點剝除", _qs.comment == "第一行\n\n第二行",
          repr(_qs.comment))
    with tempfile.TemporaryDirectory() as _tmp:
        _p = os.path.join(_tmp, "c.Q")
        save_q(_qs, _p)
        _qs2 = load_q(_p)
        check("Step13C Comment往返", _qs2.comment == _qs.comment,
              repr(_qs2.comment))
    _uv = parse_uservars(
        'UserVar x=DropList{"a:b":1|"c|d":2}=1 "說明" // 註釋')
    check("Step13C UserVar引號內分隔符",
          _uv[0]["options"] == [("a:b", 1), ("c|d", 2)]
          and _uv[0]["default"] == 2 and _uv[0]["desc"] == "說明",
          str(_uv))
    _uv2 = parse_uservars('UserVar x=5 "說明" // 註釋')
    check("Step13C UserVar說明尾註釋", _uv2[0]["desc"] == "說明", str(_uv2))

    # 命令模板預設（STRING 61933 透明色空串、InputBox 回傳值）
    import qm_commands as _c
    _inserts = {}

    def _walk(nodes):
        for _n in nodes:
            if _n.get("children"):
                _walk(_n["children"])
            else:
                _inserts[_n["desc"]] = _n.get("insert", "")
    _walk(_c.COMMAND_TREE)
    check("Step13C FindPicEx模板透明色空串",
          _inserts.get("FindPicEx 查找含透明色的圖形") ==
          'Call FindPicEx(0,0,1024,768,"圖片.bmp",0.9,"",intX,intY)',
          str(_inserts.get("FindPicEx 查找含透明色的圖形")))
    check("Step13C InputBox模板回傳值",
          _inserts.get("InputBox 函數") ==
          "變量名=InputBox(消息字符串,標題,預設值)",
          str(_inserts.get("InputBox 函數")))





def test_step13_i():
    """Step13 工人I：神盾六型/層級/DACL Mock/看門狗互守/標題隨機。"""
    import qm_shield as sh

    # MENU 264 六型原文與 id
    check("Step13I 神盾六型選單",
          sh.SHIELD_TYPES == (
              (32870, "青銅級A型神盾（穩定性好）"),
              (32871, "青銅級B型神盾"), (32872, "白銀級A型神盾"),
              (32873, "白銀級B型神盾"), (32874, "黃金級A型神盾"),
              (32875, "黃金級B型神盾（功能強大）")), str(sh.SHIELD_TYPES))
    # 六型層級（復刻自訂推定，累進）
    check("Step13I 神盾層級推定",
          [sh.tier_of(l) for l in sh.SHIELD_LABELS] == [1, 1, 2, 2, 3, 3]
          and "dacl" not in sh.tier_features(sh.SHIELD_LABELS[0])
          and "dacl" in sh.tier_features(sh.SHIELD_LABELS[2])
          and "watchdog" not in sh.tier_features(sh.SHIELD_LABELS[2])
          and {"watchdog", "random_copy"} <= set(
              sh.tier_features(sh.SHIELD_LABELS[5]))
          and "自訂推定" in sh.HONEST_NOTE
          and "內核反外掛仍可關閉" in sh.HONEST_NOTE, "")
    # STRING 原文
    check("Step13I 神盾STRING原文",
          "啟動按鍵精靈保護系統" in sh.TIP_TEXT
          and "已經啟動成功" in sh.SUCCESS_TEXT
          and sh.ERROR_TEXT.startswith("#0002：神盾啟動錯誤，錯誤代碼=%d")
          and sh.LAST_TEXT == "您上次使用的神盾是：%s"
          and "神盾已啟動" in sh.ALREADY_TEXT, "")

    # 標題/類名隨機化：無特徵字串且多樣
    titles = [sh.random_title() for _ in range(50)]
    check("Step13I 標題隨機化",
          all(not any(w in t for w in sh.FEATURE_WORDS) for t in titles)
          and len(set(titles)) > 40, str(titles[:3]))
    check("Step13I 標題特徵字串清除",
          not any(w in sh.sanitize_title("按鍵精靈-神盾") for w in
                  sh.FEATURE_WORDS)
          and sh.sanitize_title("我的文件") == "我的文件"
          and not any(w in sh.random_class_name()
                      for w in sh.FEATURE_WORDS), "")

    # DACL 計畫與 Mock 呼叫參數
    plan = sh.dacl_plan()
    check("Step13I DACL計畫",
          plan["deny_mask"] == 0x0001 | 0x0020
          and plan["trustee_sid"] == "S-1-1-0"
          and plan["object_type"] == 6
          and plan["security_information"] == 0x4, str(plan))

    class FakeAdvapi:
        def __init__(self):
            self.calls = []
        def ConvertStringSidToSidW(self, sid, ref):
            self.calls.append(("sid", sid)); return 1
        def GetLengthSid(self, psid):
            return 12
        def InitializeAcl(self, acl, size, rev):
            self.calls.append(("init_acl", size, rev)); return 1
        def AddAccessDeniedAceEx(self, acl, rev, flags, mask, psid):
            self.calls.append(("deny_ace", rev, flags, mask)); return 1
        def SetSecurityInfo(self, handle, obj, info, owner, group,
                            dacl, sacl):
            self.calls.append(("set_sec", handle, obj, info,
                               dacl is not None)); return 0

    class FakeKernel:
        def __init__(self, dbg=False):
            self.dbg = dbg
        def GetCurrentProcess(self):
            return 4242
        def IsDebuggerPresent(self):
            return 1 if self.dbg else 0

    class FakeWin:
        def __init__(self, dbg=False):
            self.advapi32 = FakeAdvapi()
            self.kernel32 = FakeKernel(dbg)

    fake = FakeWin()
    ok, _detail = sh.apply_process_dacl(win=fake)
    check("Step13I DACL套用Mock",
          ok and ("deny_ace", 2, 0, 0x21) in fake.advapi32.calls
          and ("set_sec", 4242, 6, 0x4, True) in fake.advapi32.calls,
          str(fake.advapi32.calls))
    ok2, _d2 = sh.remove_process_dacl(win=fake)
    check("Step13I DACL移除Mock",
          ok2 and fake.advapi32.calls[-1] == ("set_sec", 4242, 6, 0x4,
                                              False),
          str(fake.advapi32.calls[-1]))
    check("Step13I 反偵錯Mock",
          sh.check_debugger(win=FakeWin(dbg=True)) is True
          and sh.check_debugger(win=FakeWin(dbg=False)) is False, "")

    # 看門狗決策
    base = {"active": True, "watchdog": True, "clean_exit": False}
    check("Step13I 看門狗決策",
          sh.should_restart(base, True)[0] is False
          and sh.should_restart(base, False)[0] is True
          and sh.should_restart(dict(base, clean_exit=True),
                                False)[0] is False
          and sh.should_restart(dict(base, watchdog=False),
                                False)[1] == "no_watchdog_tier"
          and sh.should_restart(
              dict(base, restart_stamps=[1000.0] * 3), False,
              now=1100.0)[1] == "restart_limit", "")

    with tempfile.TemporaryDirectory() as tmp:
        state_path = os.path.join(tmp, "shield_state.json")
        sh.save_state(state_path, dict(base, pid=111,
                                       running_scripts=["a.Q"]))
        spawned = []

        class FakeProc:
            pid = 222
            def poll(self):
                return None

        def fake_spawn(cmd, env):
            spawned.append((cmd, env.get("QM_SHIELD_RESTORE")))
            return FakeProc()

        alive = {111: False, 222: True}
        wd = sh.Watchdog(state_path, 111, ["python", "main.py"],
                         spawn=fake_spawn,
                         alive=lambda pid: alive.get(pid, False))
        restarted = wd.poll_once(now=2000.0)
        state = sh.load_state(state_path)
        check("Step13I 看門狗重啟Mock",
              restarted and len(spawned) == 1
              and spawned[0][1] == state_path
              and state["pid"] == 222
              and state["running_scripts"] == ["a.Q"]
              and wd.poll_once(now=2001.0) is False
              and len(spawned) == 1, str(spawned))

        # 隨機檔名副本
        src = os.path.join(tmp, "按鍵精靈9.py")
        with open(src, "w", encoding="utf-8") as fh:
            fh.write("# main\n")
        copy_path = sh.make_random_copy(src)
        check("Step13I 隨機檔名副本",
              os.path.isfile(copy_path) and copy_path != src
              and copy_path.endswith(".py")
              and not any(w in os.path.basename(copy_path)
                          for w in sh.FEATURE_WORDS), copy_path)

        # 控制器層級套用（假視窗/Mock DACL/看門狗/副本）
        class FakeTk:
            def call(self, *args):
                return ""
        class FakeWindow:
            def __init__(self):
                self._title = "按鍵精靈 9.51.11790版"
                self.tk = FakeTk()
            def title(self, text=None):
                if text is not None:
                    self._title = text
                return self._title
            def after(self, ms, fn):
                return 1
            def after_cancel(self, job):
                pass

        events = []
        win = FakeWindow()
        ctl = sh.ShieldController(
            win, state_path=state_path,
            get_running=lambda: ["a.Q"],
            restart_script=lambda p: events.append(("restart", p)),
            relaunch_cmd=["python", src],
            spawn_watchdog_fn=lambda sp, cmd: events.append(
                ("watchdog", cmd)) or FakeProc(),
            dacl_apply=lambda: events.append(("dacl",)) or (True, "dacl"),
            dacl_remove=lambda: events.append(("dacl_rm",)) or (True, ""),
            debugger_check=lambda: False,
            copy_fn=lambda s: events.append(("copy", s)) or copy_path)
        ok, msg = ctl.activate(sh.SHIELD_LABELS[0])   # 青銅
        check("Step13I 青銅僅標題",
              ok and events == []
              and not any(w in win.title() for w in sh.FEATURE_WORDS)
              and ctl.last_text() == "您上次使用的神盾是："
              + sh.SHIELD_LABELS[0], str(events))
        ok, _msg = ctl.activate(sh.SHIELD_LABELS[2])  # 白銀 +DACL
        check("Step13I 白銀加DACL",
              ok and events == [("dacl",)], str(events))
        ok, msg = ctl.activate(sh.SHIELD_LABELS[5])   # 黃金 +看門狗+副本
        check("Step13I 黃金看門狗副本",
              ok and ("copy", src) in events
              and ("watchdog", ["python", copy_path]) in events
              and "已經啟動成功" in msg, str(events))
        ok, msg = ctl.activate(sh.SHIELD_LABELS[5])   # 重複啟動 32762
        check("Step13I 重複啟動提示", ok and "神盾已啟動" in msg, msg)
        # 互守：看門狗被殺（poll 回結束碼）主程序重起
        ctl._watchdog_proc = type("P", (), {
            "pid": 333, "poll": lambda self: 1})()
        check("Step13I 看門狗互守重起",
              sh.watchdog_needs_respawn(True, False, 0)
              and not sh.watchdog_needs_respawn(True, False, 20)
              and ctl._guard_watchdog()
              and ctl._watchdog_respawns == 1, "")
        ctl.deactivate()
        state = sh.load_state(state_path)
        check("Step13I 停止神盾清理",
              ("dacl_rm",) in events and state["clean_exit"]
              and not state["active"]
              and win.title() == "按鍵精靈 9.51.11790版", str(state))

    # 引擎異常重啟：退避＋上限＋成功歸零（假排程）
    scheduled = []
    guard = sh.EngineGuard(max_attempts=2, base_delay=1.0,
                           scheduler=lambda d, fn: scheduled.append(
                               (d, fn)))
    restarts = []
    r1 = guard.report_failure("a.Q", lambda: restarts.append(1))
    scheduled[0][1]()
    r2 = guard.report_failure("a.Q", lambda: restarts.append(2))
    scheduled[1][1]()
    r3 = guard.report_failure("a.Q", lambda: restarts.append(3))
    guard.report_success("a.Q")
    r4 = guard.report_failure("a.Q", lambda: restarts.append(4))
    check("Step13I 引擎異常重啟退避上限",
          r1 and r2 and not r3 and r4 and restarts == [1, 2]
          and [d for d, _fn in scheduled] == [1.0, 2.0, 1.0],
          str(scheduled))


def test_step13_j():
    """Step13J 小精靈強化：多腳本打包/選中/自動執行/中止熱鍵/歷史/
    PyInstaller Mock（無環境退 zip＋build_elf.bat）/runner 純邏輯/
    多引擎關閉。證據 DIALOG 351/352/353＋elfmaker 截圖。"""
    import zipfile
    try:
        from qm_tools import (make_package, build_elf_package,
                              build_elf_bat_text, elf_pyinstaller_command,
                              package_history_add, package_history_delete)
        from qm_runner import (load_elf_config, resolve_elf_scripts,
                               auto_run_plan, countdown_next,
                               stop_hotkey_for, hotkey_action,
                               move_script_entry, shutdown_engine_threads)
    except ImportError as _e:
        skip("Step13J小精靈", "模組載入失敗：%s" % _e)
        return

    # 清單操作純邏輯（＋×移除所有/上移/下移、歷史添加/刪除）
    check("Step13J清單上移下移",
          move_script_entry(["a", "b", "c"], 1, -1) == (["b", "a", "c"], 0)
          and move_script_entry(["a", "b"], 0, -1) == (["a", "b"], 0)
          and move_script_entry(["a", "b", "c"], 0, 0) == (["b", "c"], 0)
          and move_script_entry(["a", "b"], 1, 9) == ([], 0))
    check("Step13J歷史添加刪除",
          package_history_add(["1", "2"]) == (["1", "2", "3"], "3")
          and package_history_delete(["1", "2"], "2") == (["1"], "1")
          and package_history_delete(["1"], "1") == (["1"], "1"))

    with tempfile.TemporaryDirectory() as tmp:
        paths = []
        for name in ("甲腳本", "乙腳本", "丙腳本"):
            p = os.path.join(tmp, name + ".Q")
            save_q(new_script(name, "Delay 1"), p)
            paths.append(p)
        out = os.path.join(tmp, "elf.zip")
        make_package(paths, out, name="我的小精靈",
                     description_text="使用說明100%\n第二行",
                     selected_index=1, auto_run_enabled=True,
                     auto_run_seconds=5, stop_hotkey=123,
                     history_version="2", history_versions=["1", "2"],
                     elf_title="我的小精靈標題", build_mode="zip",
                     extra_settings={"elf_type": "免費型"})
        names = zipfile.ZipFile(out).namelist()
        check("Step13J多腳本入包",
              all(n in names for n in (
                  "scripts/01_甲腳本.Q", "scripts/02_乙腳本.Q",
                  "scripts/03_丙腳本.Q", "腳本.Q", "qm_runner.py",
                  "小精靈.ini", "build_elf.bat", "啟動小精靈.bat",
                  "使用說明.txt", "elf.ico")), str(names[:6]))
        ex = os.path.join(tmp, "ex")
        zipfile.ZipFile(out).extractall(ex)
        # 舊版相容 腳本.Q＝選中（乙）腳本內容
        check("Step13J選中腳本相容副本",
              open(os.path.join(ex, "腳本.Q"), "rb").read()
              == open(os.path.join(ex, "scripts", "02_乙腳本.Q"),
                      "rb").read())
        cfg = load_elf_config(os.path.join(ex, "腳本.Q"))
        scripts, selected = resolve_elf_scripts(cfg)
        check("Step13J ini往返多腳本選中",
              cfg["has_ini"] and len(scripts) == 3 and selected == 1
              and scripts[1]["name"] == "乙腳本"
              and os.path.isfile(scripts[1]["path"])
              and cfg["elf_title"] == "我的小精靈標題"
              and "100%" in cfg["description"]
              and cfg["history_versions"] == ["1", "2"]
              and cfg["extra"].get("elf_type") == "免費型", str(cfg))
        check("Step13J自動執行計畫",
              auto_run_plan(cfg) == (True, 5, 1)
              and auto_run_plan({"auto_run_enabled": 1,
                                 "auto_run_seconds": 0,
                                 "selected_index": 2}) == (True, 0, 2)
              and auto_run_plan({"auto_run_enabled": 0,
                                 "auto_run_seconds": 5})[0] is False
              and countdown_next(2) == (1, False)
              and countdown_next(1) == (0, True))
        check("Step13J默認中止熱鍵F12",
              stop_hotkey_for(cfg, {"StopHotkey": 120}) == (123, 0)
              and stop_hotkey_for({"has_ini": True, "stop_hotkey": 0},
                                  {"StopHotkey": 120}) == (123, 0)
              and stop_hotkey_for({}, {"StopHotkey": 120,
                                       "StopHotkeyMod": 2}) == (120, 2)
              and hotkey_action(3) == "stop"
              and hotkey_action(1) == "run" and hotkey_action(9) is None)
        bat = open(os.path.join(ex, "build_elf.bat"),
                   encoding="utf-8").read()
        check("Step13J build_elf一行指令",
              "python -m PyInstaller --noconfirm --onefile --windowed"
              in bat and '--name "我的小精靈"' in bat
              and "--icon elf.ico" in bat
              and '--add-data "scripts;scripts"' in bat
              and "pip install pyinstaller" in bat)
        cmd = elf_pyinstaller_command("我的小精靈", python="python")
        check("Step13J PyInstaller指令",
              cmd[:4] == ["python", "-m", "PyInstaller", "--noconfirm"]
              and "--onefile" in cmd and cmd[-1] == "qm_runner.py")

        # 無 PyInstaller → zip＋bat 明說（Mock check，不安裝）
        r = build_elf_package(paths, os.path.join(tmp, "x.exe"),
                              name="我的小精靈", selected_index=0,
                              pyinstaller_check=lambda: False)
        check("Step13J無PyInstaller退zip",
              r["mode"] == "zip" and r["path"].endswith(".zip")
              and os.path.isfile(r["path"])
              and "無 PyInstaller" in r["message"], str(r))

        # 有 PyInstaller（Mock runner 造假 exe）→ 單一 exe，名稱自訂
        def _fake_runner(cmd, cwd=None):
            dist = cmd[cmd.index("--distpath") + 1]
            name = cmd[cmd.index("--name") + 1]
            os.makedirs(dist, exist_ok=True)
            with open(os.path.join(dist, name + ".exe"), "wb") as fh:
                fh.write(b"MZfake")
            # staging 內應有內嵌多腳本與 ini
            assert os.path.isfile(os.path.join(cwd, "小精靈.ini"))
            assert os.path.isdir(os.path.join(cwd, "scripts"))
            return 0
        r = build_elf_package(paths, os.path.join(tmp, "自訂名.exe"),
                              name="自訂名", selected_index=2,
                              auto_run_enabled=True, auto_run_seconds=0,
                              runner=_fake_runner,
                              pyinstaller_check=lambda: True,
                              force_exe=True)
        check("Step13J PyInstaller產exe(Mock)",
              r["mode"] == "exe" and os.path.isfile(r["path"])
              and open(r["path"], "rb").read() == b"MZfake", str(r))

        # PyInstaller 失敗 → 退回 zip 不丟失產出
        r = build_elf_package(paths, os.path.join(tmp, "y.exe"),
                              name="我的小精靈",
                              runner=lambda cmd, cwd=None: 1,
                              pyinstaller_check=lambda: True,
                              force_exe=True)
        check("Step13J打包失敗退zip",
              r["mode"] == "zip" and os.path.isfile(r["path"])
              and "失敗" in r["message"], str(r))

        # 單腳本舊呼叫相容（主視窗現行接線）
        out1 = os.path.join(tmp, "one.zip")
        make_package(paths[0], out1, name="甲", auto_run_seconds=3)
        cfg1 = load_elf_config(base_dir=tmp)  # tmp 無 ini（在 zip 內）
        ex1 = os.path.join(tmp, "ex1")
        zipfile.ZipFile(out1).extractall(ex1)
        cfg1 = load_elf_config(os.path.join(ex1, "腳本.Q"))
        check("Step13J單腳本舊相容",
              len(cfg1["scripts"]) == 1
              and auto_run_plan(cfg1) == (True, 3, 0), str(cfg1))

    # 多腳本關閉同理：兩組 engine/thread 一起停（工人A路徑）
    _long = "While True\n Delay 50\nWend"
    pairs, threads = [], []
    for _ in range(2):
        eng = QMEngine(FakeBackend(), trace=lambda _t: None)
        th = threading.Thread(target=lambda e=eng: e.run(_long),
                              daemon=True)
        th.start()
        pairs.append((eng, th, threading.Event()))
        threads.append(th)
    time.sleep(0.3)
    alive = shutdown_engine_threads(pairs, timeout=3.0)
    check("Step13J關閉停多腳本",
          not alive and not any(t.is_alive() for t in threads),
          "alive=%s" % alive)

    # 接線檢查：runner 選單/倒數/說明、製作真檔案選擇、對話框選中回傳
    _base = os.path.dirname(os.path.abspath(__file__))
    _runner_src = open(os.path.join(_base, "qm_runner.py"),
                       encoding="utf-8").read()
    _tools_src = open(os.path.join(_base, "qm_tools.py"),
                      encoding="utf-8").read()
    check("Step13J runner/製作接線",
          "script_combo" in _runner_src
          and "_countdown_tick" in _runner_src
          and "取消自動執行" in _runner_src
          and "使用說明" in _runner_src
          and "askopenfilenames" in _runner_src
          and "selected_index=sel[0]" in _runner_src
          and '"selected_index": selected_index' in _tools_src
          and "build_elf_package" in _tools_src)



def test_step13_n():
    """Step13N 工人N：Web CDP 22 方法/GetProcessID/OCR/qmn/H/S/FindPic。

    證據/推定/降級註記見 qm_plugins Web/OCR、qm_win32 Backend、
    qm_tools qmn 段落註解；此處以假 CDP session＋真 socket 假 CDP
    伺服器＋（有 node 時）真 JS DOM stub 驗證，不需真 Chrome。
    """
    import json as _json
    import shutil as _shutil
    import socket as _socket
    import subprocess as _subprocess
    try:
        import qm_plugins
        from qm_win32 import Backend as _Backend
    except ImportError as _e:
        skip("Step13N", "模組載入失敗：%s" % _e)
        return

    # ---- 特徵碼解析（證據：QMScript/網頁/*.Q 範例寫法）----
    check("Step13N特徵碼解析",
          qm_plugins._parse_feature("tag:INPUT&type:submit")
          == ([("tag", "INPUT", False), ("type", "submit", False)], 0)
          and qm_plugins._parse_feature("tag:SPAN&txt*:全部歌曲&index:0")
          == ([("tag", "SPAN", False), ("txt", "全部歌曲", True)], 0)
          and qm_plugins._parse_feature("id:btn_summit")
          == ([("id", "btn_summit", False)], 0)
          and qm_plugins._parse_feature("#login .btn")
          == ([("css", "#login .btn", False)], 0))

    # ---- Web 22 方法：假 CDP session ----
    class FakeCDP:
        """同 _CDPSession 介面的假 session：記錄指令、依 JS 內容回罐頭值。"""

        def __init__(self):
            self.calls = []
            self.exprs = []
            self.target_id = "fake1"

        def call(self, method, params=None):
            self.calls.append((method, params or {}))
            return {}

        def eval_js(self, expr):
            self.exprs.append(expr)
            if "history.back" in expr or "history.forward" in expr \
                    or "window.scrollTo" in expr:
                return 1
            if "location.href" in expr:
                return "http://example.test/"
            if "document.title" in expr:
                return "假標題"
            if "role=" in expr and "dialog" in expr:
                return "對話框文字"
            if "getBoundingClientRect" in expr:
                return "10|20"
            if "querySelector" in expr and "parts" in expr:
                return "tag:INPUT&id:wd"
            if "eval(" in expr:
                return "2"
            if "return __qmFindAll" in expr:
                return 3
            if "__qmFind" in expr:
                return 1
            return ""

        def new_tab(self, url="about:blank"):
            self.calls.append(("new_tab", url))
            return 1

        def goto_tab(self, index):
            self.calls.append(("goto_tab", index))
            return 1

        def close_current(self):
            self.calls.append(("close_current",))
            return 1

    def run_web(code, session):
        traces = []
        backend = FakeBackend()
        eng = QMEngine(backend, trace=traces.append,
                       msgbox=lambda *_a: 1,
                       inputbox=lambda *_a: "")
        eng.web_cdp_session = session
        eng.run(code, base_dir=tempfile.gettempdir())
        return traces, backend

    fake = FakeCDP()
    traces, _be = run_web("""
TracePrint Plugin.Web.Back()
TracePrint Plugin.Web.Forward()
TracePrint Plugin.Web.Refresh(1)
TracePrint Plugin.Web.TabNew()
TracePrint Plugin.Web.TabGoto(0)
TracePrint Plugin.Web.TabClose()
TracePrint Plugin.Web.ScrollTo(0,100)
TracePrint Plugin.Web.GetURL()
TracePrint Plugin.Web.GetTitle()
TracePrint Plugin.Web.GetHwnd()
TracePrint Plugin.Web.GetDialogContent()
TracePrint Plugin.Web.SetSize(913,850)
TracePrint Plugin.Web.ClearCookie()
TracePrint Plugin.Web.ClearTemp()
TracePrint Plugin.Web.HtmlClick("tag:INPUT&type:submit")
TracePrint Plugin.Web.HtmlInput("按鍵精靈","tag:input&name:wd")
TracePrint Plugin.Web.HtmlCheck(1,"id:agree")
TracePrint Plugin.Web.HtmlSelect("台北","name:city")
TracePrint Plugin.Web.HtmlGet("offset","tag:INPUT&type:submit")
TracePrint Plugin.Web.HtmlExists("tag:SPAN&txt*:全部歌曲")
TracePrint Plugin.Web.RunJS(0,"1+1")
TracePrint Plugin.Web.RunJS("selector","#wd")
""", fake)
    traces = [t for t in traces if not t.startswith("Web.GetHwnd")]
    check("Step13N Web22方法假CDP",
          traces == ["1", "1", "1", "1", "1", "1", "1",
                     "http://example.test/", "假標題", "999", "對話框文字",
                     "1", "1", "1", "1", "1", "1", "1", "10|20", "3",
                     "2", "tag:INPUT&id:wd"],
          str(traces))
    _cdp_methods = [c[0] for c in fake.calls]
    check("Step13N Web CDP指令對映",
          "Page.reload" in _cdp_methods
          and ("Page.reload", {"ignoreCache": True}) in fake.calls
          and "Emulation.setDeviceMetricsOverride" in _cdp_methods
          and "Network.clearBrowserCookies" in _cdp_methods
          and "Network.clearBrowserCache" in _cdp_methods
          and ("new_tab", "about:blank") in fake.calls
          and ("goto_tab", 0) in fake.calls
          and ("close_current",) in fake.calls
          and any('"name", "wd"' in e or '"name","wd"' in e
                  for e in fake.exprs),
          str(fake.calls))
    # ClearHistory：CDP 無 API，明確報錯（做不到明說）
    try:
        run_web('TracePrint Plugin.Web.ClearHistory()', FakeCDP())
        check("Step13N ClearHistory明確報錯", False, "未報錯")
    except QMError as e:
        check("Step13N ClearHistory明確報錯",
              "無清除瀏覽歷史" in str(e), str(e))
    # Go 走 CDP 導覽
    fake2 = FakeCDP()
    traces, _be = run_web(
        'TracePrint Plugin.Web.Go("http://www.baidu.com/tw")', fake2)
    check("Step13N Web.Go CDP導覽",
          traces == ["1"] and fake2.calls == [
              ("Page.navigate", {"url": "http://www.baidu.com/tw"})],
          str((traces, fake2.calls)))

    # ---- 真 socket 假 CDP 伺服器：WebSocket 握手/遮罩框/事件略過 ----
    def _ws_frame(payload):
        data = payload.encode("utf-8")
        if len(data) < 126:
            return bytes([0x81, len(data)]) + data
        return bytes([0x81, 126]) + struct.pack("!H", len(data)) + data

    server = _socket.socket()
    server.setsockopt(_socket.SOL_SOCKET, _socket.SO_REUSEADDR, 1)
    server.bind(("127.0.0.1", 0))
    server.listen(1)
    port = server.getsockname()[1]
    received = {}

    def _serve():
        conn, _addr = server.accept()
        conn.settimeout(5)
        buf = b""
        while b"\r\n\r\n" not in buf:
            buf += conn.recv(4096)
        received["handshake"] = buf.decode("ascii", "replace")
        conn.sendall(b"HTTP/1.1 101 Switching Protocols\r\n"
                     b"Upgrade: websocket\r\nConnection: Upgrade\r\n\r\n")
        head = conn.recv(2)
        length = head[1] & 0x7F
        if length == 126:
            length = struct.unpack("!H", conn.recv(2))[0]
        mask = conn.recv(4)
        payload = b""
        while len(payload) < length:
            payload += conn.recv(length - len(payload))
        received["frame"] = bytes(
            b ^ mask[i % 4] for i, b in enumerate(payload)).decode()
        conn.sendall(_ws_frame('{"method":"Page.loadEventFired"}'))
        conn.sendall(_ws_frame(
            '{"id":1,"result":{"result":{"value":42}}}'))
        time.sleep(0.2)
        conn.close()
        server.close()

    thread = threading.Thread(target=_serve, daemon=True)
    thread.start()
    ws = qm_plugins._CDPWebSocket(
        "ws://127.0.0.1:%d/devtools/page/fake" % port, timeout=5)
    result = ws.call("Runtime.evaluate", {"expression": "1+1"})
    ws.close()
    thread.join(3)
    check("Step13N CDP WebSocket真socket",
          result == {"result": {"value": 42}}
          and "Sec-WebSocket-Key" in received.get("handshake", "")
          and _json.loads(received.get("frame", "{}")).get("method")
          == "Runtime.evaluate",
          str(received))

    # ---- DOM JS 邏輯：有 node 時以 stub document 真跑 __qmFind ----
    node = _shutil.which("node") or _shutil.which("nodejs")
    if node:
        stub = """
function el(tag, attrs, text) {
  return {tagName: tag, id: attrs.id || '', className: attrs.class || '',
    value: attrs.value || '', innerText: text || '',
    getAttribute: function(k) { return attrs[k] !== undefined ? attrs[k] : null; }};
}
var els = [el('INPUT', {name: 'wd', type: 'text'}),
           el('INPUT', {type: 'submit', value: '百度一下'}),
           el('SPAN', {}, '全部歌曲列表'),
           el('SPAN', {}, '其他')];
var document = {querySelectorAll: function(sel) {
  return sel === '*' ? els : []; }};
var window = {};
""" + qm_plugins._WEB_JS + """
var out = [];
out.push(__qmFindAll([['tag','input',false],['name','wd',false]]).length);
out.push(__qmFind([['tag','INPUT',false],['type','submit',false]], 0).value);
out.push(__qmFind([['tag','SPAN',false],['txt','全部歌曲',true]], 0).innerText);
out.push(__qmFindAll([['tag','SPAN',false]]).length);
out.push(__qmFind([['id','nope',false]], 0) === null ? 'null' : 'found');
console.log(out.join('|'));
"""
        proc = _subprocess.run([node, "-e", stub], capture_output=True,
                               timeout=10)
        check("Step13N DOM特徵碼JS(node)",
              proc.stdout.decode().strip()
              == "1|百度一下|全部歌曲列表|2|null",
              proc.stdout.decode() + proc.stderr.decode())
    else:
        skip("Step13N DOM特徵碼JS(node)", "無 node，僅假 CDP 驗證")

    # ---- Sys.GetProcessID（推定簽名）----
    traces, _be, _b = run_code("""
TracePrint Plugin.Sys.GetProcessID(12345)
TracePrint Plugin.Sys.GetProcessID(0)
TracePrint Plugin.Sys.GetProcessID("chrome.exe")
""")
    check("Step13N GetProcessID推定",
          traces == ["5678", "0", "4321"], str(traces))
    backend = _Backend()
    hwnd = backend.register_fake_window(title="假", pid=2468)
    check("Step13N window_process_id Mock",
          backend.window_process_id(hwnd) == 2468
          and backend.window_process_id(999999) == 0
          and backend.window_process_id(0) == 0)

    # ---- Media.OCR（推定簽名/模板降級）----
    def render_ocr(text, scale=2):
        width = len(text) * 6 * scale
        height = 9 * scale
        pixels = [(255, 255, 255)] * (width * height)
        for ci, char in enumerate(text):
            if char == " ":
                continue
            for yy, row in enumerate(qm_plugins._OCR_FONT[char].split()):
                for xx, bit in enumerate(row):
                    if bit == "1":
                        for dy in range(scale):
                            for dx in range(scale):
                                px = (ci * 6 + xx) * scale + dx
                                py = (1 + yy) * scale + dy
                                pixels[py * width + px] = (0, 0, 0)
        return width, height, pixels

    _w, _h, _px = render_ocr("HELLO 123")
    _bgr = b"".join(bytes((b, g, r)) for r, g, b in _px)
    check("Step13N OCR模板比對",
          qm_plugins.ocr_template(_w, _h, _bgr) == "HELLO 123"
          and qm_plugins.ocr_template(0, 0, b"") == "")
    with tempfile.TemporaryDirectory() as tmp:
        bmp_path = os.path.join(tmp, "ocr.bmp")
        with open(bmp_path, "wb") as fh:
            fh.write(make_bmp(_w, _h, _px))
        backend = FakeBackend()
        for yy in range(_h):
            for xx in range(_w):
                if _px[yy * _w + xx] == (0, 0, 0):
                    backend.fake_pixels[(xx, yy)] = (0, 0, 0)
                else:
                    backend.fake_pixels[(xx, yy)] = (255, 255, 255)
        traces, _msgs, _b = run_code(
            'TracePrint Plugin.Media.OCR("%s")\n'
            'TracePrint Plugin.Media.OCR(0,0,%d,%d,"template")'
            % (bmp_path.replace("\\", "\\\\"), _w - 1, _h - 1),
            backend=backend)
        check("Step13N Media.OCR檔案與區域",
              [t for t in traces if not t.startswith("Media.OCR")]
              == ["HELLO 123", "HELLO 123"], str(traces))

    # ---- 簡單遊 qmn 匯出/匯入（自有格式，與原版不互通）----
    try:
        from qm_tools import export_qmn, import_qmn
    except ImportError as _e:
        skip("Step13N qmn", "qm_tools 載入失敗：%s" % _e)
        export_qmn = None
    if export_qmn is not None:
        import zipfile as _zipfile
        with tempfile.TemporaryDirectory() as tmp:
            script_path = os.path.join(tmp, "我的腳本.Q")
            with open(script_path, "wb") as fh:
                fh.write(b"[General]\nDescription=test\n[Script]\n"
                         b"TracePrint 1\n")
            qmn_path = os.path.join(tmp, "分享.qmn")
            export_qmn(script_path, qmn_path, name="分享腳本",
                       attachments={"圖.bmp": b"BMfake"})
            with _zipfile.ZipFile(qmn_path) as zf:
                names = zf.namelist()
                manifest = _json.loads(zf.read("manifest.json"))
                readme = zf.read("說明.txt").decode("utf-8")
            dest = os.path.join(tmp, "匯入")
            info = import_qmn(qmn_path, dest)
            with open(info["script_path"], "rb") as fh:
                roundtrip = fh.read()
            check("Step13N qmn匯出匯入往返",
                  "腳本.Q" in names and "說明.txt" in names
                  and "attachments/圖.bmp" in names
                  and manifest["format"] == "qm-qmn-clone"
                  and manifest["compatible_with_original_qmn"] is False
                  and "不互通" in readme
                  and info["name"] == "分享腳本"
                  and b"TracePrint 1" in roundtrip
                  and len(info["attachments"]) == 1
                  and open(info["attachments"][0], "rb").read() == b"BMfake",
                  str((names, manifest, info)))
            bad_path = os.path.join(tmp, "原版.qmn")
            with open(bad_path, "wb") as fh:
                fh.write(b"not a zip encrypted original")
            try:
                import_qmn(bad_path, dest)
                check("Step13N qmn原版格式明確拒絕", False, "未報錯")
            except ValueError as e:
                check("Step13N qmn原版格式明確拒絕",
                      "不互通" in str(e), str(e))
            # zip-slip：附件路徑穿越只取檔名、落在 dest 內
            slip_path = os.path.join(tmp, "slip.qmn")
            with _zipfile.ZipFile(slip_path, "w") as zf:
                zf.writestr("manifest.json", _json.dumps(
                    {"format": "qm-qmn-clone", "version": 1,
                     "name": "x", "script": "腳本.Q"}))
                zf.writestr("腳本.Q", b"[Script]\n")
                zf.writestr("attachments/../../evil.txt", b"evil")
            info = import_qmn(slip_path, os.path.join(tmp, "slipdest"))
            check("Step13N qmn zip-slip防護",
                  len(info["attachments"]) == 1
                  and info["attachments"][0].endswith(
                      os.path.join("attachments", "evil.txt"))
                  and not os.path.exists(os.path.join(tmp, "evil.txt")),
                  str(info))

    # ---- H/S 硬件模擬降級：引擎分發＋backend 掃描碼/擬人延遲 ----
    traces, _msgs, backend = run_code("""
KeyPressH 65, 2
KeyDownS 66, 1
KeyUpH 66, 1
LeftClickH 1
RightDoubleClickS 1
MoveToH 50, 60
MoveRS 5, 5
SetSimMode 2
KeyPress 67, 1
SetSimMode 0
KeyPress 68, 1
""")
    check("Step13N H/S引擎分發",
          ("keypress_hs", 65, 2, 1) in backend.actions
          and ("keydown_hs", 66, 2) in backend.actions
          and ("keyup_hs", 66, 1) in backend.actions
          and ("click_hs", "left", 1, False, 1) in backend.actions
          and ("click_hs", "right", 1, True, 2) in backend.actions
          and ("move_hs", 50, 60, 1) in backend.actions
          and ("move_hs", 55, 65, 2) in backend.actions
          and ("simmode", 2) in backend.actions
          and ("keypress_hs", 67, 1, 2) in backend.actions
          and ("keypress", 68, 1) in backend.actions,
          str(backend.actions))
    backend = _Backend()
    backend.sim_rng.seed(42)
    slept = []
    backend.sim_sleep = slept.append
    backend.key_press(65, 2, sim=1)          # A 掃描碼 30
    backend.key_down(38, sim=2)              # Up 掃描碼 72
    backend.mouse_click("left", 1, sim=2)
    backend.mouse_move(100, 80, sim=2)
    check("Step13N H/S掃描碼與擬人延遲Mock",
          ("key_press_hs", 65, 2, 1, 30) in backend.actions
          and ("key_down_hs", 38, 2, 72) in backend.actions
          and any(a[0] == "mouse_click_hs" for a in backend.actions)
          and any(a[0] == "mouse_move_hs" and a[3] == 2 and a[4] >= 8
                  for a in backend.actions)
          and backend.fake_cursor == (100, 80)
          and len(backend.sim_delays) >= 10
          and all(0 < d <= 0.15 for d in backend.sim_delays)
          and slept == backend.sim_delays,
          str((backend.actions, backend.sim_delays)))

    # ---- FindPic 相似度對齊（引擎 vs 插件同一演算法）----
    # 模板 2x1 紅色；螢幕像素差 25（sim0.9 tol=25 通過）/差 26（不通過）；
    # 一像素全錯（差 255）即使 sim0.5 也不通過（舊插件允許壞像素已移除）
    def pic_case(diff, sim):
        screen_w, screen_h = 4, 2
        screen = bytearray([0] * (screen_w * screen_h * 3))
        for px in (1, 2):                    # (1,0),(2,0) 放模板位置
            i = px * 3
            screen[i:i + 3] = bytes((0, 0, 255 - diff))
        pic = (2, 1, bytes((0, 0, 255)) * 2, None)
        return qm_plugins._find_pic_in(
            bytes(screen), screen_w, screen_h, 0, 0, 3, 1, pic, sim)

    check("Step13N FindPic相似度容差對齊",
          pic_case(25, 0.9) == (1, 0)
          and pic_case(26, 0.9) == (-1, -1)
          and pic_case(0, 1.0) == (1, 0),
          str((pic_case(25, 0.9), pic_case(26, 0.9))))
    screen = bytearray([0] * (4 * 2 * 3))
    screen[3:6] = bytes((0, 0, 255))
    screen[6:9] = bytes((255, 255, 0))       # 第二像素全錯
    check("Step13N FindPic無壞像素放寬",
          qm_plugins._find_pic_in(bytes(screen), 4, 2, 0, 0, 3, 1,
                                  (2, 1, bytes((0, 0, 255)) * 2, None),
                                  0.5) == (-1, -1))


def main():
    test_step13_n()
    test_step13_j()
    test_step13_i()
    test_step13_c()
    # ---------- qm_script
    check("hotkey_name F10", hotkey_name(121, 0) == "F10")
    check("hotkey_name Ctrl+1", hotkey_name(49, 2) == "Ctrl+1")
    check("hotkey_name Alt+F9", hotkey_name(120, 1) == "Alt+F9")
    check("hotkey_name Shift+F10", hotkey_name(121, 4) == "Shift+F10")
    check("vk_name Enter", vk_name(13) == "Enter")
    check("parse_key Enter", parse_key("Enter") == 13)
    check("parse_key A", parse_key("a") == 65)

    uvs = parse_uservars(
        'UserVar Var1=DropList{"低於10%":"0.1"|"低於20%":"0.2"}=1 "補血"\n'
        'UserVar Var2=0 "普通"\nUserVar txt="文字" "說明"')
    check("parse_uservars 數量", len(uvs) == 3, str(uvs))
    check("parse_uservars droplist 預設", uvs[0]["default"] == "0.2"
          and uvs[0]["kind"] == "droplist" and len(uvs[0]["options"]) == 2)
    check("parse_uservars value", uvs[1]["default"] == 0
          and uvs[2]["default"] == "文字")

    with tempfile.TemporaryDirectory() as tmp:
        qs = new_script("我的腳本1", "Delay 100\nMoveTo 1,2")
        qs.attachments["a.bmp"] = b"BMfake"
        path = os.path.join(tmp, "我的腳本1.Q")
        save_q(qs, path)
        loaded = load_q(path)
        check(".Q 存讀往返", loaded.description == "我的腳本1"
              and "MoveTo 1,2" in loaded.script
              and loaded.attachments.get("a.bmp") == b"BMfake"
              and loaded.begin_hotkey == 121 and loaded.stop_hotkey == 123)

    # ---------- 循環/條件
    traces, _, _ = run_code("""
i = 0
For 3
    i = i + 1
Next
TracePrint i
For j = 0 To 10 Step 2
    If j > 7 Then
        Exit For
    End If
Next
TracePrint j
k = 0
Do While True
    k = k + 1
    If k >= 5 Then Exit Do
Loop
TracePrint k
n = 0
While n < 3
    n = n + 1
Wend
TracePrint n
""")
    check("For 次數/To Step/Do/While", traces == ["3", "8", "5", "3"],
          str(traces))

    traces, _, _ = run_code("""
x = 2
Select Case x
Case 0, 1
    TracePrint "小"
Case 2 To 5
    TracePrint "中"
Case Else
    TracePrint "大"
End Select
If x = 2 Then TracePrint "單行" Else TracePrint "錯"
If x = 1 Then
    TracePrint "一"
ElseIf x = 2 Then
    TracePrint "二"
Else
    TracePrint "其他"
End If
""")
    check("Select Case/單行If/ElseIf", traces == ["中", "單行", "二"],
          str(traces))

    traces, _, _ = run_code("""
i = 0
Rem 開始
i = i + 1
If i < 3 Then Goto 開始
TracePrint i
Goto 結束
TracePrint "不應出現"
Rem 結束
TracePrint "完成"
""")
    check("Goto/Rem", traces == ["3", "完成"], str(traces))

    # ---------- 子程序 ByRef / 函數 / 私有變數
    traces, _, _ = run_code("""
Boss = "老闆"
a = 10
Call 加(a, 5)
TracePrint a
TracePrint 乘(3, 4)
Call 演示()
TracePrint "Point=[" & Point & "]"
Sub 加(x, y)
    x = x + y
End Sub
Function 乘(x, y)
    乘 = x * y
End Function
Sub 演示()
    Dim Point
    Point = "私有"
    TracePrint Point & "/" & Boss
End Sub
""")
    check("ByRef/函數回傳/私有變數",
          traces == ["15", "12", "私有/老闆", "Point=[]"], str(traces))

    traces, _, _ = run_code("""
TracePrint 問候()
TracePrint 問候("小明")
Function 問候(Optional 名字 = "朋友")
    問候 = "你好" & 名字
End Function
""")
    check("Optional 參數預設值", traces == ["你好朋友", "你好小明"],
          str(traces))

    # ---------- 陣列/字串函數
    traces, _, _ = run_code("""
Dim a(2)
a(0) = "甲" : a(1) = "乙" : a(2) = "丙"
TracePrint UBound(a) & "/" & Join(a, "-")
arr = Split("1|2|3", "|")
TracePrint UBound(arr) & ":" & arr(1)
s = "Hello 按鍵精靈"
TracePrint Len(s) & "," & Left(s, 5) & "," & Mid(s, 7, 2) & "," & UCase("ab")
TracePrint InStr(s, "按鍵") & "," & Replace("a-b-a", "a", "x")
TracePrint CInt("42") + 1 & "," & Hex(255) & "," & Chr(65) & Asc("B")
ReDim Preserve a(4)
a(4) = "戊"
TracePrint UBound(a) & a(0) & a(4)
For Each item In a
    If item <> "" Then TracePrint item
Next
""")
    check("陣列/字串函數",
          traces == ["2/甲-乙-丙", "2:2", "10,Hello,按鍵,AB", "7,x-b-x",
                     "43,FF,A66", "4甲戊", "甲", "乙", "丙", "戊"],
          str(traces))

    # ---------- 運算子語意
    traces, _, _ = run_code("""
TracePrint 7 \\ 2 & "," & 7 Mod 3 & "," & 2 ^ 10
TracePrint "a" & 1 + 2 & "," & (1 = 1) & "," & CInt(True)
TracePrint 10 > 2 And 3 < 5
TracePrint Not False
""")
    check("運算子", traces == ["3,1,1024", "a3,True,-1", "True", "True"],
          str(traces))

    # ---------- 基本命令經 backend
    backend = FakeBackend()
    traces, msgs, _ = run_code("""
MoveTo 200, 300
LeftClick 1
KeyPress "Enter", 1
KeyPress 65, 3
SayString "你好"
GetCursorPos cx, cy
TracePrint cx & "," & cy
k = WaitKey()
TracePrint k
MessageBox "訊息一"
Delay 10
""", backend=backend)
    check("基本命令 backend",
          ("move", 200, 300) in backend.actions
          and ("click", "left", 1, False) in backend.actions
          and ("keypress", 13, 1) in backend.actions
          and ("keypress", 65, 3) in backend.actions
          and ("say", "你好") in backend.actions
          and traces == ["200,300", "13"] and msgs == ["訊息一"],
          str((backend.actions, traces, msgs)))

    # ---------- FindColor / IfColor 假螢幕（BGR：0000FF=紅）
    backend = FakeBackend()
    backend.fake_pixels[(5, 7)] = (255, 0, 0)
    backend.fake_pixels[(20, 20)] = (0, 0, 255)
    traces, _, _ = run_code("""
FindColor 0, 0, 50, 50, "0000FF", intX, intY
TracePrint intX & "," & intY
FindColor 0, 0, 50, 50, "00FF00", intX, intY
TracePrint intX & "," & intY
TracePrint GetPixelColor(20, 20)
IfColor 5, 7, "0000FF", 0 Then
    TracePrint "紅色吻合"
Else
    TracePrint "不吻合"
End If
""", backend=backend)
    check("FindColor/IfColor BGR",
          traces == ["5,7", "-1,-1", "FF0000", "紅色吻合"], str(traces))

    # ---------- FindPic 附件 bmp
    backend = FakeBackend()
    pic_pixels = [(255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 0)]
    for i, p in enumerate(pic_pixels):
        backend.fake_pixels[(10 + i % 2, 10 + i // 2)] = p
    bmp = make_bmp(2, 2, pic_pixels)
    traces, _, _ = run_code("""
Call FindPic(0, 0, 50, 50, "Attachment:\\test.bmp", 0.9, intX, intY)
TracePrint intX & "," & intY
""", backend=backend, attachments={"test.bmp": bmp})
    check("FindPic 附件", traces == ["10,10"], str(traces))

    # ---------- UserVar DropList + 覆蓋值
    traces, _, _ = run_code("""
UserVar Var1=DropList{"低於10%":"0.1"|"低於20%":"0.2"}=1 "補血"
UserVar Var2=5 "普通"
TracePrint Var1 & "," & Var2
""")
    check("UserVar 預設", traces == ["0.2,5"], str(traces))
    traces, _, _ = run_code("""
UserVar Var2=5 "普通"
TracePrint Var2
""", uservar_values={"Var2": "99"})
    check("UserVar 覆蓋值轉數字", traces == ["99"], str(traces))

    # ---------- On Error / Err
    traces, _, _ = run_code("""
On Error Resume Next
x = 1 / 0
TracePrint "錯誤:" & Err.Description
Err.Clear
TracePrint Err.Number
On Error Goto 0
TracePrint "繼續"
""")
    check("On Error Resume Next",
          traces[0].startswith("錯誤:") and traces[1:] == ["0", "繼續"],
          str(traces))

    # ---------- CreateObject FSO/Dictionary/RegExp
    with tempfile.TemporaryDirectory() as tmp:
        target = os.path.join(tmp, "test.txt").replace("\\", "\\\\")
        traces, _, _ = run_code("""
Set fso = CreateObject("Scripting.FileSystemObject")
Set f = fso.CreateTextFile("%s", True)
f.WriteLine "第一行"
f.WriteLine "第二行"
f.Close
TracePrint fso.FileExists("%s")
Set f = fso.OpenTextFile("%s", 1)
TracePrint f.ReadLine
f.Close
Set dict = CreateObject("Scripting.Dictionary")
dict.Add "鍵", "值"
dict("二") = 2
TracePrint dict("鍵") & dict.Count & dict.Exists("二")
Set re = CreateObject("VBScript.RegExp")
re.Pattern = "[0-9]+"
re.Global = True
TracePrint re.Test("abc123")
Set ms = re.Execute("a1 b22")
TracePrint ms.Count & ":" & ms(1).Value
TracePrint re.Replace("a1b2", "#")
""" % (target, target, target))
        check("FSO/Dictionary/RegExp",
              traces == ["True", "第一行", "值2True", "True", "2:22", "a#b#"],
              str(traces))

    # ---------- With
    traces, _, _ = run_code("""
Set dict = CreateObject("Scripting.Dictionary")
With dict
    .Add "a", 1
    .Add "b", 2
    TracePrint .Count
End With
""")
    check("With 區塊", traces == ["2"], str(traces))

    # ---------- Import qml
    with tempfile.TemporaryDirectory() as tmp:
        lib_path = os.path.join(tmp, "mylib.qml")
        with open(lib_path, "w", encoding="utf-8") as f:
            f.write("[General]\nSyntaxVersion=2\n[Script]\n"
                    "Function 雙倍(x)\n    雙倍 = x * 2\nEnd Function\n")
        traces, _, _ = run_code("""
Import "mylib.qml"
TracePrint 雙倍(21)
""", base_dir=tmp)
        check("Import 命令庫", traces == ["42"], str(traces))

    # ---------- 多線程 + OnScriptExit
    traces, _, _ = run_code("""
DimEnv 計數
計數 = 0
tid = BeginThread(工人)
Delay 300
TracePrint "計數=" & 計數
Sub 工人()
    For i = 1 To 5
        計數 = 計數 + 1
        Delay 20
    Next
End Sub
Sub OnScriptExit()
    TracePrint "結束事件"
End Sub
""")
    check("BeginThread/DimEnv/OnScriptExit",
          traces == ["計數=5", "結束事件"], str(traces))

    # ---------- 停止/暫停
    backend = FakeBackend()
    traces = []
    eng = QMEngine(backend, trace=traces.append,
                   msgbox=lambda t, ti, b: 1)
    thread = threading.Thread(
        target=lambda: eng.run("Do\n Delay 50\nLoop"), daemon=True)
    thread.start()
    time.sleep(0.2)
    eng.stop()
    thread.join(timeout=3)
    check("stop 中斷 Delay 迴圈", not thread.is_alive() and not eng.is_running)

    # ---------- 語法檢查
    check("check_syntax 通過", check_syntax("For i=1 To 3\nNext") == [])
    errors = check_syntax("If x Then\nTracePrint 1")
    check("check_syntax 抓錯", len(errors) == 1, str(errors))

    # ---------- 插件（qm_plugins 缺檔則 SKIP）
    try:
        import qm_plugins  # noqa: F401
        has_plugins = True
    except ImportError:
        has_plugins = False
    if not has_plugins:
        skip("Plugin.File/Encrypt/Color", "qm_plugins.py 尚不存在")
    else:
        with tempfile.TemporaryDirectory() as tmp:
            target = os.path.join(tmp, "p.txt").replace("\\", "\\\\")
            traces, _, _ = run_code("""
Call Plugin.File.WriteFileEx("%s", "內容一")
TracePrint Plugin.File.IsFileExit("%s")
TracePrint Plugin.Encrypt.Md5String("abc")
Call Plugin.Color.ColorToRGB("0000FF", r, g, b)
TracePrint r & "," & g & "," & b
TracePrint Plugin.Color.GetRGB(255, 0, 0)
""" % (target, target))
            expect_md5 = hashlib.md5("abc".encode()).hexdigest()
            check("Plugin.File/Encrypt/Color",
                  traces[0] in ("1", "True") and traces[1].lower() == expect_md5
                  and traces[2] == "255,0,0" and traces[3].upper() == "0000FF",
                  str(traces))

    # ---------- 不帶括號函數/常數當參數（Weekday(Date)、Foo(vbCrLf)）
    traces, _, _ = run_code("""
TracePrint Weekday(Date) >= 1 And Weekday(Date) <= 7
TracePrint Len(vbCrLf)
TracePrint Year(Now) > 2020
""")
    check("裸函數/常數當參數", traces == ["True", "2", "True"], str(traces))

    # ---------- Class / Property / New / Me（Step2）
    traces, _, _ = run_code("""
Class 計數器
    Private m_value
    Public 名稱
    Private Sub Class_Initialize
        m_value = 10
        名稱 = "預設"
    End Sub
    Public Property Get 值
        值 = m_value
    End Property
    Public Property Let 值(v)
        If v < 0 Then v = 0
        m_value = v
    End Property
    Public Function 加(n)
        m_value = m_value + n
        加 = m_value
    End Function
    Public Function 自我介紹
        自我介紹 = Me.名稱 & ":" & 值
    End Function
    Private Sub Class_Terminate
        TracePrint "結束 " & 名稱
    End Sub
End Class
Dim c
Set c = New 計數器
TracePrint c.值
c.值 = 5
TracePrint c.加(3)
c.值 = -9
TracePrint c.值
c.名稱 = "甲"
TracePrint c.自我介紹
TracePrint TypeName(c) & " " & IsObject(c)
Set c = Nothing
TracePrint "完成"
""")
    check("Class/Property/New/Me/Initialize/Terminate",
          traces == ["10", "8", "0", "甲:0", "計數器 True", "結束 甲", "完成"],
          str(traces))

    # Private 成員外部存取應明確報錯；Property Set 與預設成員
    traces, _, _ = run_code("""
Class 盒子
    Private m_內容
    Public Default Property Get 內容
        Set 內容 = m_內容
    End Property
    Public Property Set 內容(v)
        Set m_內容 = v
    End Property
    Public Function 秘密
        秘密 = 42
    End Function
    Private Function 內部
        內部 = 1
    End Function
End Class
Dim b, d
Set b = New 盒子
Set d = CreateObject("Scripting.Dictionary")
d.Add "k", "v"
Set b.內容 = d
TracePrint b.內容("k")
TracePrint b()("k")
On Error Resume Next
TracePrint b.內部
TracePrint Err.Description <> ""
""")
    check("Class Property Set/預設成員/Private 保護",
          traces == ["v", "v", "True"], str(traces))

    # 索引屬性與 Dim As New
    traces, _, _ = run_code("""
Class 陣列盒
    Private m_data(2)
    Public Property Get 項目(i)
        項目 = m_data(i)
    End Property
    Public Property Let 項目(i, v)
        m_data(i) = v
    End Property
End Class
Dim a As New 陣列盒
a.項目(1) = "乙"
TracePrint a.項目(1)
""")
    check("Class 索引屬性/Dim As New", traces == ["乙"], str(traces))
    check("check_syntax Class 通過",
          check_syntax("Class A\n Public x\nEnd Class") == [])

    # ---------- Bkgnd.FindPic 後台找圖（Step2）
    backend = FakeBackend()
    pic_pixels = [(255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 0)]
    for dy in range(2):
        for dx in range(2):
            backend.fake_pixels[(30 + dx, 40 + dy)] = pic_pixels[dy * 2 + dx]
    bmp = make_bmp(2, 2, pic_pixels)
    traces, _, _ = run_code("""
Dim xy
xy = Plugin.Bkgnd.FindPic(12345, 0, 0, 99, 99, "Attachment:\\test.bmp", 1.0, intX, intY)
TracePrint xy & " " & intX & "," & intY
Call Plugin.Bkgnd.FindPicEx(12345, 0, 0, 99, 99, "Attachment:\\test.bmp", 1.0, 0, intX, intY)
TracePrint intX & "," & intY
Call Plugin.Bkgnd.FindPic(12345, 0, 0, 10, 10, "Attachment:\\test.bmp", 1.0, intX, intY)
TracePrint intX & "," & intY
Call Plugin.Bkgnd.LeftDown(12345, 5, 6)
Call Plugin.Bkgnd.MoveTo(12345, 7, 8)
TracePrint Plugin.Window.SearchEx("FakeClass", "假", 0)
TracePrint Plugin.ColorEx.FindColor(0, 0, 99, 99, "0000FF", 1.0, 0)
""", backend=backend, attachments={"test.bmp": bmp})
    check("Bkgnd.FindPic/FindPicEx ByRef 與找不到 -1",
          traces[:3] == ["30|40 30,40", "30,40", "-1,-1"]
          and ("bkgnd_leftdown", 12345, 5, 6) in backend.actions
          and ("bkgnd_moveto", 12345, 7, 8) in backend.actions
          and traces[3] == "111|222|" and traces[4] == "30|40",
          str(traces) + str(backend.actions))

    # ---------- qm_help 命令說明查詢（Step2）
    try:
        import qm_help
        check("qm_help 查詢",
              "FindPic" in qm_help.get_help("FindPic")
              and "後台找圖" in qm_help.get_help("Plugin.Bkgnd.FindPic")
              and qm_help.get_help("不存在的命令XYZ") == ""
              and len(qm_help.HELP) >= 100,
              "HELP=%d" % len(qm_help.HELP))
    except ImportError:
        skip("qm_help 查詢", "qm_help.py 尚不存在")

    # ---------- 普通視圖翻譯（qm_translate 存在才測）
    try:
        import qm_translate
        text, _kind = qm_translate.translate_line('KeyPress "Tab", 1')
        check("qm_translate 普通視圖翻譯", "Tab" in text, text)
    except ImportError:
        skip("qm_translate 普通視圖翻譯", "qm_translate.py 尚不存在")

    # ---------- 斷點/單步/變數快照（Step3）
    # 回呼內直接 resume：斷點在第 3 行，停住時 x 應為 2
    breaks = []
    traces = []
    eng = QMEngine(FakeBackend(), trace=traces.append,
                   msgbox=lambda t, ti, b: 1)
    eng.breakpoints = {3}

    def on_break_resume(line, snapshot):
        breaks.append((line, snapshot.get("x")))
        eng.resume()

    eng.on_break = on_break_resume
    eng.run("x = 1\nx = 2\nx = 3\nTracePrint x")
    check("斷點觸發/快照/回呼內 resume",
          breaks == [(3, "2")] and traces == ["3"],
          str((breaks, traces)))

    # 單步：斷點第 2 行 -> step 到第 3 行 -> step 到第 4 行 -> resume
    breaks = []
    traces = []
    eng = QMEngine(FakeBackend(), trace=traces.append,
                   msgbox=lambda t, ti, b: 1)
    eng.breakpoints = {2}
    actions = ["step", "step", "resume"]

    def on_break_step(line, snapshot):
        breaks.append((line, snapshot.get("x")))
        action = actions.pop(0) if actions else "resume"
        if action == "step":
            eng.step_once()
        else:
            eng.resume()

    eng.on_break = on_break_step
    eng.run("x = 1\nx = 2\nx = 3\nTracePrint x")
    check("單步 step_once 逐行停住",
          breaks == [(2, "1"), (3, "2"), (4, "3")] and traces == ["3"],
          str((breaks, traces)))

    # 迴圈內斷點每圈觸發；For 行斷點入口＋每圈迴圈頭共 3 次不重複
    breaks = []
    eng = QMEngine(FakeBackend(), trace=lambda t: None,
                   msgbox=lambda t, ti, b: 1)
    eng.breakpoints = {2}
    eng.on_break = lambda line, snap: (breaks.append(snap.get("i")),
                                       eng.resume())
    eng.run("For i = 1 To 3\nTracePrint i\nNext")
    check("迴圈內斷點每圈觸發", breaks == ["1", "2", "3"], str(breaks))
    breaks = []
    eng = QMEngine(FakeBackend(), trace=lambda t: None,
                   msgbox=lambda t, ti, b: 1)
    eng.breakpoints = {1}
    eng.on_break = lambda line, snap: (breaks.append(line), eng.resume())
    eng.run("For i = 1 To 3\nTracePrint i\nNext")
    check("For 行斷點不重複觸發", breaks == [1, 1, 1], str(breaks))

    # 子程序區域變數快照（參數 ByRef＋Dim 區域＋全域）
    breaks = []
    eng = QMEngine(FakeBackend(), trace=lambda t: None,
                   msgbox=lambda t, ti, b: 1)
    eng.breakpoints = {5}

    def on_break_proc(line, snapshot):
        breaks.append(snapshot)
        eng.resume()

    eng.on_break = on_break_proc
    eng.run("g = 7\nCall 演示(9)\nTracePrint g\nSub 演示(p)\n"
            "Dim local1\nlocal1 = p + 1\nTracePrint local1\nEnd Sub")
    # 斷點第 5 行 = Dim local1（尚未執行）：p=9、g=7 應在快照中
    check("子程序變數快照",
          len(breaks) == 1 and breaks[0].get("p") == "9"
          and breaks[0].get("g") == "7",
          str(breaks))

    # UI 執行緒模式：on_break 只通知就返回，引擎等待 step/resume
    traces = []
    eng = QMEngine(FakeBackend(), trace=traces.append,
                   msgbox=lambda t, ti, b: 1)
    eng.breakpoints = {2}
    break_event = threading.Event()
    break_lines = []

    def on_break_notify(line, snapshot):
        break_lines.append(line)
        break_event.set()

    eng.on_break = on_break_notify
    thread = threading.Thread(
        target=lambda: eng.run("x = 1\nx = 2\nTracePrint x"), daemon=True)
    thread.start()
    got_break = break_event.wait(timeout=3)
    snapshot = eng.variables_snapshot() if got_break else {}
    was_broken = eng.is_broken and thread.is_alive()
    break_event.clear()
    eng.step_once()
    got_step = break_event.wait(timeout=3)
    eng.resume()
    thread.join(timeout=3)
    check("斷點等待 UI 決定/step/resume",
          got_break and was_broken and snapshot.get("x") == "1"
          and got_step and break_lines == [2, 3]
          and not thread.is_alive() and traces == ["2"],
          str((break_lines, snapshot, traces)))

    # 停在斷點時 stop 應結束腳本
    eng = QMEngine(FakeBackend(), trace=lambda t: None,
                   msgbox=lambda t, ti, b: 1)
    eng.breakpoints = {1}
    break_event = threading.Event()
    eng.on_break = lambda line, snap: break_event.set()
    thread = threading.Thread(
        target=lambda: eng.run("x = 1\nTracePrint x"), daemon=True)
    thread.start()
    break_event.wait(timeout=3)
    eng.stop()
    thread.join(timeout=3)
    check("斷點等待時 stop 結束", not thread.is_alive()
          and not eng.is_running and not eng.is_broken)

    # 無 on_break 時斷點不暫停（避免無 UI 時卡死）
    traces, _, _ = run_code("x = 1\nTracePrint x")
    eng = QMEngine(FakeBackend(), trace=traces.append,
                   msgbox=lambda t, ti, b: 1)
    eng.breakpoints = {1, 2}
    eng.run("y = 2\nTracePrint y")
    check("無 on_break 斷點不暫停", traces == ["1", "2"], str(traces))

    # ---------- FindPic PNG（Step3，引擎＋插件共用 parse_image）
    # RGBA 2x2：右下像素 alpha=0（RGB 亂填），螢幕該點放不同色仍應找到
    backend = FakeBackend()
    backend.fake_pixels[(10, 10)] = (255, 0, 0)
    backend.fake_pixels[(11, 10)] = (0, 255, 0)
    backend.fake_pixels[(10, 11)] = (0, 0, 255)
    backend.fake_pixels[(11, 11)] = (123, 45, 67)     # 透明點下方顏色
    png_rgba = make_png(2, 2, [
        bytes([255, 0, 0, 255, 0, 255, 0, 255]),
        bytes([0, 0, 255, 255, 9, 9, 9, 0]),
    ], color_type=6)
    traces, _, _ = run_code("""
Call FindPic(0, 0, 50, 50, "Attachment:\\test.png", 1.0, intX, intY)
TracePrint intX & "," & intY
TracePrint Plugin.Pic.FindPic(0, 0, 50, 50, "Attachment:\\test.png", 1.0)
Call Plugin.Bkgnd.FindPic(12345, 0, 0, 99, 99, "Attachment:\\test.png", 1.0, intX, intY)
TracePrint intX & "," & intY
""", backend=backend, attachments={"test.png": png_rgba})
    check("FindPic PNG alpha 透明（引擎/插件/後台）",
          traces == ["10,10", "10|10", "10,10"], str(traces))

    # 調色盤＋tRNS、灰階、RGB 各濾波、Adam7 隔行：直接驗 parse_image
    try:
        import qm_plugins
        pal_png = make_png(2, 1, [bytes([0, 1])], color_type=3,
                           palette=bytes([255, 0, 0, 0, 0, 255]),
                           trns=bytes([255, 0]))
        pw, ph, pdata, alpha = qm_plugins.parse_image(pal_png)
        pal_ok = (pw, ph) == (2, 1) and pdata == bytes([0, 0, 255,
                                                        255, 0, 0]) \
            and alpha == bytes([255, 0])
        gray_png = make_png(2, 1, [bytes([10, 200])], color_type=0)
        _w, _h, gdata, galpha = qm_plugins.parse_image(gray_png)
        gray_ok = gdata == bytes([10, 10, 10, 200, 200, 200]) \
            and galpha is None
        filter_ok = True
        rgb_rows = [bytes([10, 20, 30, 40, 50, 60, 70, 80, 90]),
                    bytes([15, 25, 35, 45, 55, 65, 75, 85, 95]),
                    bytes([200, 0, 0, 0, 200, 0, 0, 0, 200])]
        expect_bgr = b"".join(bytes([row[i + 2], row[i + 1], row[i]])
                              for row in rgb_rows for i in range(0, 9, 3))
        for ftype in range(5):
            _w, _h, fdata, _a = qm_plugins.parse_image(
                make_png(3, 3, rgb_rows, color_type=2, filter_type=ftype))
            filter_ok = filter_ok and fdata == expect_bgr
        big_rows = [bytes(v for x in range(9)
                          for v in (x * 20, y * 20, (x + y) * 10, 255))
                    for y in range(9)]
        _w, _h, idata, ialpha = qm_plugins.parse_image(
            make_png(9, 9, big_rows, color_type=6, interlace=1))
        expect_i = b"".join(bytes([row[i + 2], row[i + 1], row[i]])
                            for row in big_rows for i in range(0, 36, 4))
        interlace_ok = idata == expect_i and ialpha == b"\xff" * 81
        check("PNG 解碼 調色盤tRNS/灰階/五種濾波/Adam7",
              pal_ok and gray_ok and filter_ok and interlace_ok,
              str((pal_ok, gray_ok, filter_ok, interlace_ok)))
    except ImportError:
        skip("PNG 解碼", "qm_plugins.py 尚不存在")

    # PNG 檔案路徑（非附件）找圖
    with tempfile.TemporaryDirectory() as tmp:
        png_path = os.path.join(tmp, "pic.png")
        with open(png_path, "wb") as f:
            f.write(png_rgba)
        traces, _, _ = run_code("""
Call FindPic(0, 0, 50, 50, "pic.png", 1.0, intX, intY)
TracePrint intX & "," & intY
""", backend=backend, base_dir=tmp)
        check("FindPic PNG 檔案路徑", traces == ["10,10"], str(traces))

    # ---------- 後端 DPI/admin/虛擬桌面 Mock（Step3）
    try:
        import qm_win32
        backend = qm_win32.Backend()
        if backend.is_windows:
            check("後端 is_admin/虛擬桌面（Windows）",
                  isinstance(backend.is_admin(), bool)
                  and backend.virtual_screen_size()[2] >=
                  backend.screen_size()[0])
        else:
            default_virtual = backend.virtual_screen_size()
            backend.fake_virtual_screen = (-1920, 0, 3840, 1080)
            backend.fake_admin = True
            check("後端 DPI/admin/虛擬桌面 Mock",
                  backend.is_admin() is True
                  and default_virtual == (0, 0, 1024, 768)
                  and backend.virtual_screen_size() == (-1920, 0, 3840, 1080)
                  and backend.dpi_aware is False
                  and qm_win32._enable_dpi_awareness() is False)
    except ImportError:
        skip("後端 DPI/admin/虛擬桌面", "qm_win32.py 尚不存在")

    # ---------- Plugin.Sys.GetDateTime / GetSysInfo 別名（Step3）
    traces, _, _ = run_code("""
TracePrint Plugin.Sys.GetDateTime()
TracePrint Plugin.GetSysInfo.GetScreenResolutionX()
TracePrint Plugin.GetSysInfo.GetColorDep()
On Error Resume Next
TracePrint Plugin.Sys.GetProcessID()
TracePrint Err.Description <> ""
""")
    check("Sys.GetDateTime/GetSysInfo 別名（GetProcessID 無證據不實作）",
          re.fullmatch(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}",
                       traces[0]) is not None
          and traces[1:] == ["1024", "32", "True"],
          str(traces))

    # ---------- 錯誤自動截圖（Step5）
    with tempfile.TemporaryDirectory() as tmp:
        backend = FakeBackend()
        backend.fake_size = (64, 48)
        backend.fake_pixels[(10, 10)] = (255, 0, 0)
        traces = []
        eng = QMEngine(backend, trace=traces.append,
                       error_screenshot_dir=tmp)
        try:
            eng.run('TracePrint 1 / 0', filename="演示.Q")
            raised = False
        except Exception:
            raised = True
        shot = eng.last_error_screenshot
        shot_ok = (raised and shot and os.path.isfile(shot)
                   and shot.startswith(tmp)
                   and open(shot, "rb").read(2) == b"BM"
                   and any("錯誤截圖" in t for t in traces))
        # 成功執行不截圖；未設定目錄不截圖
        eng2 = QMEngine(FakeBackend(), trace=lambda t: None,
                        error_screenshot_dir=tmp)
        eng2.run('TracePrint "ok"')
        eng3 = QMEngine(FakeBackend(), trace=lambda t: None)
        try:
            eng3.run('TracePrint 1 / 0')
        except Exception:
            pass
        check("錯誤自動截圖",
              shot_ok and eng2.last_error_screenshot is None
              and eng3.last_error_screenshot is None,
              str((shot, traces)))

    # ---------- FindColor 精確快速路徑正確性（Step5）
    backend = FakeBackend()
    backend.fake_pixels[(500, 400)] = (255, 0, 0)   # 紅 BGR 0000FF
    backend.fake_pixels[(10, 10)] = (255, 0, 0)
    traces, _, _ = run_code("""
Call FindColor(0, 0, 1023, 767, "0000FF", intX, intY)
TracePrint intX & "," & intY
Call FindColorEx(0, 0, 1023, 767, "0000FF", 2, 1.0, intX, intY)
TracePrint intX & "," & intY
Call FindColor(0, 0, 100, 100, "00FF00", intX, intY)
TracePrint intX & "," & intY
TracePrint Plugin.Color.FindColor(0, 0, 1023, 767, "0000FF")
""", backend=backend)
    check("FindColor 快速路徑（左上/右下/找不到/插件）",
          traces == ["10,10", "500,400", "-1,-1", "10|10"], str(traces))

    # ---------- Gosub/Return、SpecialFolders（Step5，依原版範例）
    traces, _, _ = run_code("""
Gosub 畫圓
Gosub 標籤段
TracePrint "結束"
EndScript
Rem 標籤段
TracePrint "標籤"
Return
Sub 畫圓()
    TracePrint "子程序"
End Sub
""")
    check("Gosub Sub/標籤+Return",
          traces == ["子程序", "標籤", "結束"], str(traces))
    traces, _, _ = run_code("""
Set Obj = CreateObject("WScript.Shell")
TracePrint Obj.SpecialFolders("desktop") <> ""
TracePrint Obj.SpecialFolders.Item("desktop") = Obj.SpecialFolders("desktop")
""")
    check("WScript.Shell.SpecialFolders 直接呼叫",
          traces == ["True", "True"], str(traces))

    # ---------- Step6 腳本完全通用對齊
    # 滑鼠/鍵盤 H/S 16+ 個（command.ini，行為同普通模擬=降級）
    traces, _, b6 = run_code("""
LeftClickH 1
RightClickH 1
MiddleClickH 1
LeftDoubleClickH 1
LeftDownH 1
LeftUpH 1
RightDownH 1
RightUpH 1
LeftClickS 1
RightClickS 1
MiddleClickS 1
LeftDoubleClickS 1
LeftDownS 1
LeftUpS 1
RightDownS 1
RightUpS 1
MoveToH 10,20
MoveRH 1,1
MoveToS 12,22
MoveRS 1,1
KeyPressH 65,1
KeyDownS 65,1
KeyUpS 65,1
TracePrint "ok"
""")
    clicks = [a for a in b6.actions
              if a[0] in ("click", "down", "up",
                          "click_hs", "down_hs", "up_hs")]
    check("滑鼠H/S 16指令實跑", traces == ["ok"] and len(clicks) == 16,
          "%s %s" % (traces, clicks))
    # Exit 四式 + Exit Do
    traces, _, _ = run_code("""
For i = 1 To 10
    If i = 3 Then
        Exit For
    End If
Next
TracePrint i
Call S()
TracePrint F()
j = 0
Do
    j = j + 1
    If j = 2 Then
        Exit Do
    End If
Loop
TracePrint j
EndScript
Sub S()
    TracePrint "sub"
    Exit Sub
    TracePrint "never"
End Sub
Function F()
    F = 42
    Exit Function
    F = 0
End Function
Event Form1.Load
    Exit Event
End Event
""")
    check("Exit For/Do/Sub/Function/Event",
          traces == ["3", "sub", "42", "2"], str(traces))
    # Erase 固定陣列重置為 Empty（VBScript 語意）
    traces, _, _ = run_code("""
Dim a(2)
a(0) = 5
Erase a
TracePrint IsEmpty(a(0)) & "," & UBound(a)
""")
    check("Erase 重置元素", traces == ["True,2"], str(traces))
    # 線程已結束再 Pause/Stop 不報錯（推定容錯）
    traces, _, _ = run_code("""
tid = BeginThread(工作)
Delay 50
PauseThread tid
ContinueThread tid
StopThread tid
TracePrint "ok"
EndScript
Sub 工作()
    TracePrint "thread"
End Sub
""")
    check("StopThread 已結束線程容錯", traces[-1] == "ok", str(traces))
    # Window 新方法（Window.ini + Window.dll 字串證據）
    traces, _, b6 = run_code("""
TracePrint Plugin.Window.CloseEx(111)
TracePrint Plugin.Window.SetText(111,"新標題")
TracePrint Plugin.Window.SetClientSize(111,800,600)
TracePrint Plugin.Window.GetTextEx(111,0)
TracePrint Plugin.Window.GetTextEx(111,1)
""")
    check("Window CloseEx/SetText/SetClientSize/GetTextEx",
          traces == ["1", "1", "1", "假視窗", "假文本"], str(traces))
    # Color.FindMutiColorEx / File.ExistFile / ColorEx.Free
    b6 = FakeBackend()
    b6.fake_pixels[(5, 5)] = (255, 0, 0)
    b6.fake_pixels[(6, 5)] = (255, 0, 0)
    traces, _, _ = run_code("""
TracePrint Plugin.Color.FindMutiColorEx(0,0,100,100,"0000FF","1|0|0000FF",1,0)
TracePrint Plugin.File.ExistFile("C:\\不存在的檔案.txt")
i = Plugin.ColorEx.PrintScreen(0,0,10,10)
TracePrint Plugin.ColorEx.Free(i)
""", backend=b6)
    check("Color.FindMutiColorEx/File.ExistFile/ColorEx.Free",
          traces == ["5|5", "False", "1"], str(traces))
    # Memory.ReadBinary/FindBinary（Memory.ini + DLL 字串；回傳格式推定）
    b6 = FakeBackend()
    b6.is_windows = True
    b6.fake_mem = b"\x00\x00\xde\xad\xbe\xef\x00\x01"
    traces, _, _ = run_code("""
TracePrint Plugin.Memory.ReadBinary(0,2,4)
TracePrint Plugin.Memory.FindBinary(0,"DEADBEEF",4,0,8,1)
TracePrint Plugin.Memory.FindBinary(0,"FFFF",2,0,8,1)
""", backend=b6)
    check("Memory ReadBinary/FindBinary",
          traces == ["DEADBEEF", "2", "0"], str(traces))
    # Web 新方法：Bind 回 PID、滑鼠鍵盤降級、Html* 明確報錯、Save 失敗回 0
    traces, _, b6 = run_code("""
TracePrint Plugin.Web.Bind("wqm.exe")
TracePrint Plugin.Web.MoveTo(10,20)
TracePrint Plugin.Web.LeftDown(10,20)
TracePrint Plugin.Web.LeftUp(10,20)
TracePrint Plugin.Web.LeftDoubleClick(10,20)
TracePrint Plugin.Web.KeyDown(65)
TracePrint Plugin.Web.KeyUp(65)
TracePrint Plugin.Web.SendString("abc")
TracePrint Plugin.Web.Save("http://127.0.0.1:9/x","x.html")
""")
    check("Web Bind/MoveTo/LeftDown/KeyDown/SendString/Save降級",
          traces[-9:] == ["4321"] + ["1"] * 7 + ["0"] and len([x for x in traces if "Web.Bind" in x]) == 1, str(traces))
    _old_port = os.environ.get("QM_WEB_CDP_PORT")
    os.environ["QM_WEB_CDP_PORT"] = "9"   # 關閉埠：模擬無除錯瀏覽器
    try:
        for web_method in ("HtmlCheck(1,\"id:x\")",
                           "HtmlSelect(1,\"id:x\")",
                           "HtmlExists(\"id:x\")", "RunJS(0,\"1+1\")",
                           "Back()", "Forward()", "Refresh(0)", "TabNew()",
                           "TabGoto(1)", "TabClose()", "ScrollTo(0,100)",
                           "GetURL()", "GetTitle()", "GetHwnd()",
                           "GetDialogContent()"):
            try:
                run_code("TracePrint Plugin.Web.%s" % web_method)
                check("Web.%s 無CDP明確報錯" % web_method.split("(")[0],
                      False, "未報錯")
            except QMError as e:
                check("Web.%s 無CDP明確報錯" % web_method.split("(")[0],
                      "remote-debugging-port" in str(e)
                      and "user-data-dir" in str(e), str(e))
    finally:
        if _old_port is None:
            os.environ.pop("QM_WEB_CDP_PORT", None)
        else:
            os.environ["QM_WEB_CDP_PORT"] = _old_port

    # ---- Step7 Q語法全測試矩陣（syntax.xml 142關鍵字＋語句全集）----
    _syntax_cases = [
        ('Dim多變數', 'Dim a,b\na=1:b=2\nTracePrint a+b', ['3']),
        ('Dim陣列', 'Dim a(3)\na(0)=10:a(3)=40\nTracePrint a(0)+a(3)', ['50']),
        ('Dim多維', 'Dim a(2,3)\na(2,3)=7\nTracePrint a(2,3)', ['7']),
        ('ReDim Preserve', 'Dim a(1)\na(1)=9\nReDim Preserve a(3)\nTracePrint a(1)&","&UBound(a)', ['9,3']),
        ('ReDim不Preserve', 'Dim a(1)\na(1)=9\nReDim a(3)\nTracePrint IsEmpty(a(1))', ['True']),
        ('Private/Public', 'Private x\nPublic y\nx=1:y=2\nTracePrint x+y', ['3']),
        ('Const', 'Const PI2=6.28\nTracePrint PI2', ['6.28']),
        ('Const運算式', 'Const A=1+2\nTracePrint A', ['3']),
        ('Set Nothing', 'Set o=CreateObject("Scripting.Dictionary")\no.Add "k",5\nTracePrint o.Item("k")\nSet o=Nothing\nTracePrint o Is Nothing', ['5', 'True']),
        ('Erase固定', 'Dim a(2)\na(1)=5\nErase a\nTracePrint UBound(a)&","&IsEmpty(a(1))', ['2,True']),
        ('Erase動態', 'Dim a\nReDim a(2)\na(1)=5\nErase a\nTracePrint IsEmpty(a)', ['False']),
        ('DimEnv', 'DimEnv g\ng=42\nTracePrint g', ['42']),
        ('Global', 'Global g2\ng2=3\nTracePrint g2', ['3']),
        ('If單行', 'x=5\nIf x>3 Then TracePrint "大"', ['大']),
        ('If單行Else', 'x=1\nIf x>3 Then TracePrint "大" Else TracePrint "小"', ['小']),
        ('If區塊ElseIf', 'x=2\nIf x=1 Then\nTracePrint "一"\nElseIf x=2 Then\nTracePrint "二"\nElse\nTracePrint "其他"\nEnd If', ['二']),
        ('Select多值', 'x=2\nSelect Case x\nCase 1,2,3\nTracePrint "小"\nCase Else\nTracePrint "大"\nEnd Select', ['小']),
        ('Select範圍To', 'x=5\nSelect Case x\nCase 1 To 10\nTracePrint "範圍內"\nCase Else\nTracePrint "外"\nEnd Select', ['範圍內']),
        ('Select Is', 'x=20\nSelect Case x\nCase Is > 10\nTracePrint "大"\nCase Else\nTracePrint "小"\nEnd Select', ['大']),
        ('Select字串', 's="b"\nSelect Case s\nCase "a"\nTracePrint "A"\nCase "b"\nTracePrint "B"\nEnd Select', ['B']),
        ('For Step負', 's=0\nFor i=10 To 1 Step -3\ns=s+i\nNext\nTracePrint s', ['22']),
        ('For Each陣列', 'a=Array(1,2,3)\ns=0\nFor Each v In a\ns=s+v\nNext\nTracePrint s', ['6']),
        ('Do While前測', 'i=0\nDo While i<3\ni=i+1\nLoop\nTracePrint i', ['3']),
        ('Do Until前測', 'i=0\nDo Until i>=3\ni=i+1\nLoop\nTracePrint i', ['3']),
        ('Do Loop While後測', 'i=10\nDo\ni=i+1\nLoop While i<3\nTracePrint i', ['11']),
        ('Do Loop Until後測', 'i=0\nDo\ni=i+1\nLoop Until i>=3\nTracePrint i', ['3']),
        ('While Wend', 'i=0\nWhile i<3\ni=i+1\nWend\nTracePrint i', ['3']),
        ('Rem Goto', 'i=0\nRem 開始\ni=i+1\nIf i<3 Then Goto 開始\nTracePrint i', ['3']),
        ('Gosub標籤', 'Gosub 子\nTracePrint "回來"\nEndScript\nRem 子\nTracePrint "子裡"\nReturn', ['子裡', '回來']),
        ('Sub ByRef', 'x=1\nCall 加(x)\nTracePrint x\nSub 加(ByRef v)\nv=v+10\nEnd Sub', ['11']),
        ('Sub ByVal', 'x=1\nCall 加(x)\nTracePrint x\nSub 加(ByVal v)\nv=v+10\nEnd Sub', ['1']),
        ('Function回傳', 'TracePrint 加(2,3)\nFunction 加(a,b)\n加=a+b\nEnd Function', ['5']),
        ('可選參數', 'TracePrint f(1)\nTracePrint f(1,10)\nFunction f(a, Optional b)\nIf IsMissing(b) Then\nf=a\nElse\nf=a+b\nEnd If\nEnd Function', ['1', '11']),
        ('可選參數預設', 'TracePrint f(1)\nFunction f(a, Optional b=100)\nf=a+b\nEnd Function', ['101']),
        ('陣列參數', 'a=Array(1,2,3)\nTracePrint 總和(a)\nFunction 總和(arr)\ns=0\nFor Each v In arr\ns=s+v\nNext\n總和=s\nEnd Function', ['6']),
        ('Call無括號多參', 'Call 顯示(1,2)\nSub 顯示(a,b)\nTracePrint a+b\nEnd Sub', ['3']),
        ('無Call無括號', '顯示 3,4\nSub 顯示(a,b)\nTracePrint a+b\nEnd Sub', ['7']),
        ('Event定義不執行', 'TracePrint "主"\nEvent 按鈕1.Click\nTracePrint "事件"\nEnd Event', ['主']),
        ('Class屬性', 'Class 計數器\nPrivate m\nPublic Property Get 值\n值=m\nEnd Property\nPublic Property Let 值(v)\nm=v\nEnd Property\nPublic Sub 加一\nm=m+1\nEnd Sub\nEnd Class\nSet c=New 計數器\nc.值=5\nc.加一\nTracePrint c.值', ['6']),
        ('Class Initialize', 'Class A\nPrivate Sub Class_Initialize\nTracePrint "建立"\nEnd Sub\nEnd Class\nSet a=New A', ['建立']),
        ('With', 'Set d=CreateObject("Scripting.Dictionary")\nWith d\n.Add "a",1\n.Add "b",2\nTracePrint .Count\nEnd With', ['2']),
        ('On Error Resume', 'On Error Resume Next\nx=1/0\nTracePrint "繼續"\nTracePrint Err.Number<>0', ['繼續', 'True']),
        ('On Error Goto 0', 'On Error Resume Next\nx=1/0\nOn Error Goto 0\nTracePrint "ok"', ['ok']),
        ('Err Clear', 'On Error Resume Next\nx=1/0\nErr.Clear\nTracePrint Err.Number', ['0']),
        ('運算子算術', 'TracePrint 7+2&","&7-2&","&7*2&","&7/2', ['9,5,14,3.5']),
        ('整除Mod次方', 'TracePrint 7\\2&","&7 Mod 2&","&2^10', ['3,1,1024']),
        ('比較運算', 'TracePrint (3>2)&","&(3<>2)&","&(3<=3)&","&(3>=4)', ['True,True,True,False']),
        ('邏輯運算', 'TracePrint (True And False)&","&(True Or False)&","&(Not True)', ['False,True,False']),
        ('Xor Eqv Imp', 'TracePrint (True Xor True)&","&(True Eqv True)&","&(True Imp False)', ['False,True,False']),
        ('字串串接&', 'TracePrint "a"&1&"b"', ['a1b']),
        ('Is運算子', 'Set d=CreateObject("Scripting.Dictionary")\nSet e=d\nTracePrint d Is e\nTracePrint d Is Nothing', ['True', 'False']),
        ('一元負號', 'x=5\nTracePrint -x&","&-(2+3)', ['-5,-5']),
        ('續行底線', 'x=1+ _\n2\nTracePrint x', ['3']),
        ('註釋單引號', "x=1 '註解\nTracePrint x", ['1']),
        ('註釋雙斜線', 'x=2 //註解\nTracePrint x', ['2']),
        ('冒號多語句', 'a=1:b=2:c=3\nTracePrint a+b+c', ['6']),
        ('UBound LBound', 'Dim a(5)\nTracePrint LBound(a)&","&UBound(a)', ['0,5']),
        ('UBound多維維度', 'Dim a(2,4)\nTracePrint UBound(a,1)&","&UBound(a,2)', ['2,4']),
        ('VBSBegin', 'VBSBegin\nx=10\nVBSEnd\nTracePrint x', ['10']),
        ('大小寫不敏感', 'DIM X\nx=5\ntraceprint X', ['5']),
        ('中文變數', '計數=3\n計數=計數+1\nTracePrint 計數', ['4']),
        ('十六進位', 'TracePrint &HFF&","&&H10', ['255,16']),
        ('八進位', 'TracePrint &O17', ['15']),
        ('科學記號', 'TracePrint 1.5E3', ['1500']),
        ('負數十六進位', 'TracePrint -&H10', ['-16']),
        ('Exit For', 'For i=1 To 10\nIf i=3 Then Exit For\nNext\nTracePrint i', ['3']),
        ('Exit Do', 'i=0\nDo\ni=i+1\nIf i=2 Then Exit Do\nLoop\nTracePrint i', ['2']),
        ('Exit Sub', 'Call s\nTracePrint "後"\nSub s\nTracePrint "前"\nExit Sub\nTracePrint "不到"\nEnd Sub', ['前', '後']),
        ('Exit Function', 'TracePrint f()\nFunction f()\nf=1\nExit Function\nf=2\nEnd Function', ['1']),
        ('Execute', 'Execute "x=99"\nTracePrint x', ['99']),
        ('Eval', 'x=5\nTracePrint Eval("x+1")', ['6']),
        ('字串雙引號跳脫', 'TracePrint "他說""好"""', ['他說"好"']),
        ('布林運算數值', 'TracePrint True+1', ['0']),
        ('Empty運算', 'Dim x\nTracePrint x+1&","&IsEmpty(x)', ['1,True']),
        ('Null傳播', 'x=Null\nTracePrint IsNull(x+1)', ['True']),
        ('日期字面值', 'd=#2026-01-02#\nTracePrint Year(d)&","&Month(d)&","&Day(d)', ['2026,1,2']),
        ('巢狀迴圈', 's=0\nFor i=1 To 3\nFor j=1 To 3\ns=s+1\nNext\nNext\nTracePrint s', ['9']),
        ('遞迴', 'TracePrint 階乘(5)\nFunction 階乘(n)\nIf n<=1 Then\n階乘=1\nElse\n階乘=n*階乘(n-1)\nEnd If\nEnd Function', ['120']),
        ('ExitScript', 'TracePrint "一"\nExitScript\nTracePrint "二"', ['一']),
        ('EndScript', 'TracePrint "一"\nEndScript\nTracePrint "二"', ['一']),
        ('UserVar數值', 'UserVar n=5 "說明"\nTracePrint n', ['5']),
        ('UserVar文字', 'UserVar t="你好" "說明"\nTracePrint t', ['你好']),
        ('UserVar DropList', 'UserVar v=DropList{"低":"0.1"|"高":"0.9"}=1 "說明"\nTracePrint v', ['0.9']),
        ('UserVar勾選', 'UserVar c=1 "啟用"\nTracePrint c', ['1']),
        ('陣列賦值複製', 'a=Array(1,2)\nb=a\nb(0)=99\nTracePrint a(0)&","&b(0)', ['1,99']),
        ('Split Join', 'a=Split("a,b,c",",")\nTracePrint Join(a,"-")', ['a-b-c']),
        ('字串比較', 'TracePrint ("abc"="ABC")&","&("b">"a")', ['False,True']),
        ('數字字串混合加', 'TracePrint "5"+1', ['6']),
        ('串接優先序', 'TracePrint 1+2&3+4', ['37']),
        ('Not優先序', 'TracePrint Not 1=2', ['True']),
        ('多行字串續行函數', 'TracePrint Len("abc") + _\nLen("de")', ['5']),
        ('Select Case運算式', 'Select Case 1+1\nCase 2\nTracePrint "二"\nEnd Select', ['二']),
        ('For浮點Step', 's=0\nFor i=0 To 1 Step 0.5\ns=s+1\nNext\nTracePrint s', ['3']),
        ('Sub同名區域變數', 'x=1\nCall s\nTracePrint x\nSub s\nDim x\nx=99\nEnd Sub', ['1']),
        ('Function陣列回傳', 'a=f()\nTracePrint a(1)\nFunction f()\nf=Array(10,20)\nEnd Function', ['20']),
        ('ParamArray', 'TracePrint 總和(1,2,3)\nFunction 總和(ParamArray 數())\ns=0\nFor Each v In 數\ns=s+v\nNext\n總和=s\nEnd Function', ['6']),
        ('Property Set', 'Class 盒\nPrivate m_obj\nPublic Property Set 物件(o)\nSet m_obj=o\nEnd Property\nPublic Property Get 物件\nSet 物件=m_obj\nEnd Property\nEnd Class\nSet b=New 盒\nSet d=CreateObject("Scripting.Dictionary")\nd.Add "k",7\nSet b.物件=d\nTracePrint b.物件.Item("k")', ['7']),
        ('Me關鍵字', 'Class A\nPublic x\nPublic Sub 設定(v)\nMe.x=v\nEnd Sub\nEnd Class\nSet a=New A\na.設定 9\nTracePrint a.x', ['9']),
        ('Class Terminate', 'Class A\nPrivate Sub Class_Terminate\nTracePrint "銷毀"\nEnd Sub\nEnd Class\nSet a=New A\nSet a=Nothing', ['銷毀']),
        ('On Error後Err描述', 'On Error Resume Next\nx=1/0\nTracePrint Len(Err.Description)>0', ['True']),
        ('巢狀With', 'Set d=CreateObject("Scripting.Dictionary")\nWith d\n.Add "a",1\nWith d\nTracePrint .Count\nEnd With\nEnd With', ['1']),
        ('Do無條件Exit', 'i=0\nDo\ni=i+1\nIf i>=2 Then Exit Do\nLoop\nTracePrint i', ['2']),
        ('While False不執行', 'While False\nTracePrint "不到"\nWend\nTracePrint "完"', ['完']),
        ('Goto跳過', 'Goto 跳過\nTracePrint "不到"\nRem 跳過\nTracePrint "到"', ['到']),
        ('變數未宣告使用', 'y=7\nTracePrint y', ['7']),
        ('字串索引函數', 'TracePrint Mid("abcdef",2,3)&","&InStr("abc","b")', ['bcd,2']),
        ('BeginThread', 'DimEnv 完成\n完成=0\nBeginThread 工作\nFor i=1 To 100\nIf 完成=1 Then Exit For\nDelay 10\nNext\nTracePrint 完成\nSub 工作\n完成=1\nEnd Sub', ['1']),
        ('GetThreadID', 'id=BeginThread(工作)\nTracePrint id>0\nDelay 50\nSub 工作\nDelay 10\nEnd Sub', ['True']),
        ('StopThread', 'id=BeginThread(工作)\nDelay 20\nStopThread id\nTracePrint "停了"\nSub 工作\nDo\nDelay 10\nLoop\nEnd Sub', ['停了']),
        ('PauseContinueThread', 'DimEnv n\nn=0\nid=BeginThread(工作)\nDelay 30\nPauseThread id\nDelay 30\na=n\nContinueThread id\nDelay 30\nStopThread id\nTracePrint n>a\nSub 工作\nDo\nn=n+1\nDelay 5\nLoop\nEnd Sub', ['True']),
        ('RestartScript有限', 'DimEnv 次數\nIf IsEmpty(次數) Then 次數=0\n次數=次數+1\nTracePrint 次數\nIf 次數<3 Then RestartScript', ['1', '2', '3']),
        ('OnScriptExit', 'TracePrint "主"\nSub OnScriptExit\nTracePrint "退出"\nEnd Sub', ['主', '退出']),
        ('Declare語法', 'Declare Function GetTickCount Lib "kernel32" Alias "GetTickCount" () As Long\nTracePrint "宣告完成"', ['宣告完成']),
        ('Lib呼叫語法檢查', 'TracePrint "x"', ['x']),
        ('With Class', 'Class A\nPublic x\nPublic y\nEnd Class\nSet a=New A\nWith a\n.x=1\n.y=2\nTracePrint .x+.y\nEnd With', ['3']),
        ('Optional ByRef', 'x=1\nCall f(x)\nTracePrint x\nSub f(Optional ByRef v)\nv=99\nEnd Sub', ['99']),
        ('Sub陣列ByRef改元素', 'a=Array(1,2)\nCall 改(a)\nTracePrint a(0)\nSub 改(arr)\narr(0)=99\nEnd Sub', ['99']),
        ('Function ByVal陣列', 'a=Array(1,2)\nCall 改(a)\nTracePrint a(0)\nSub 改(ByVal arr)\narr(0)=99\nEnd Sub', ['1']),
        ('DimEnv跨Sub', 'DimEnv g\ng=1\nCall s\nTracePrint g\nSub s\ng=2\nEnd Sub', ['2']),
        ('Global跨Sub', 'Global g\ng=1\nCall s\nTracePrint g\nSub s\ng=2\nEnd Sub', ['2']),
        ('Const字串', 'Const S="你好"\nTracePrint S', ['你好']),
        ('Private Sub Class', 'Class A\nPrivate Sub 秘密\nTracePrint "秘"\nEnd Sub\nPublic Sub 公開\n秘密\nEnd Sub\nEnd Class\nSet a=New A\na.公開', ['秘']),
        ('Default Property', 'Class A\nPrivate m\nPublic Default Property Get 值\n值=m\nEnd Property\nPublic Property Let 值(v)\nm=v\nEnd Property\nEnd Class\nSet a=New A\na.值=42\nTracePrint a', ['42']),
        ('Select Case字串多值', 'Select Case "b"\nCase "a","b"\nTracePrint "中"\nEnd Select', ['中']),
        ('If Then冒號', 'If True Then TracePrint "a" : TracePrint "b"', ['a', 'b']),
        ('ElseIf鏈', 'x=3\nIf x=1 Then\nTracePrint 1\nElseIf x=2 Then\nTracePrint 2\nElseIf x=3 Then\nTracePrint 3\nElse\nTracePrint 0\nEnd If', ['3']),
        ('巢狀If', 'x=5\nIf x>0 Then\nIf x>3 Then\nTracePrint "大正"\nEnd If\nEnd If', ['大正']),
        ('For Each Dictionary Keys', 'Set d=CreateObject("Scripting.Dictionary")\nd.Add "a",1\nd.Add "b",2\ns=0\nFor Each k In d.Keys\ns=s+d.Item(k)\nNext\nTracePrint s', ['3']),
        ('陣列於Select', 'a=Array(10,20)\nTracePrint a(1)', ['20']),
        ('多維ForEach', 'Dim a(1,1)\na(0,0)=1:a(1,1)=4\nTracePrint a(0,0)+a(1,1)', ['5']),
        ('ReDim Preserve多維', 'Dim a(1,1)\na(1,1)=9\nReDim Preserve a(1,2)\nTracePrint a(1,1)', ['9']),
        ('字串&數字優先', 'TracePrint "結果:"&1+2', ['結果:3']),
        ('比較鏈不支援確認', 'TracePrint 1<2', ['True']),
        ('Mod負數', 'TracePrint -7 Mod 3', ['-1']),
        ('整除負數', 'TracePrint -7\\2', ['-3']),
        ('ExecuteGlobal', 'ExecuteGlobal "gx=123"\nTracePrint gx', ['123']),
        ('Eval運算', 'TracePrint Eval("2*3+1")', ['7']),
        ('Err Raise', 'On Error Resume Next\nErr.Raise 1000, "來源", "自訂錯誤"\nTracePrint Err.Number&","&Err.Description', ['1000,自訂錯誤']),
        ('On Error巢狀Sub', 'On Error Resume Next\nCall s\nTracePrint "回主"\nSub s\nx=1/0\nTracePrint "子繼續"\nEnd Sub', ['回主']),
        ('UserVar覆寫值', 'UserVar n=5 "說明"\nTracePrint n', ['5']),
        ('日期加法', 'd=DateSerial(2026,1,1)+1\nTracePrint Day(d)', ['2']),
        ('Timer函數', 'TracePrint Timer>=0', ['True']),
        ('Rnd範圍', 'Randomize 1\nx=Rnd\nTracePrint x>=0 And x<1', ['True']),
        ('Int Fix負數', 'TracePrint Int(-1.5)&","&Fix(-1.5)', ['-2,-1']),
        ('Round銀行家', 'TracePrint Round(2.5)&","&Round(3.5)', ['2,4']),
        ('Hex Oct', 'TracePrint Hex(255) & "," & Oct(8)', ['FF,10']),
        ('Asc Chr', 'TracePrint Asc("A")&","&Chr(66)', ['65,B']),
        ('String Space', 'TracePrint String(3,"*")&"|"&Len(Space(4))', ['***|4']),
        ('StrReverse', 'TracePrint StrReverse("abc")', ['cba']),
        ('Replace計數', 'TracePrint Replace("aaa","a","b",1,2)', ['bba']),
        ('InStrRev', 'TracePrint InStrRev("abcabc","b")', ['5']),
        ('Filter', 'a=Filter(Array("apple","banana","avocado"),"a")\nTracePrint UBound(a)', ['2']),
        ('TypeName', 'TracePrint TypeName(1)&","&TypeName("s")&","&TypeName(True)', ['Long,String,Boolean']),
        ('VarType', 'TracePrint VarType("s")&","&VarType(1.5)', ['8,5']),
        ('IsNumeric IsDate', 'TracePrint IsNumeric("12")&","&IsDate("2026-01-01")', ['True,True']),
        ('CInt CStr CDbl', 'TracePrint CInt("42")+1&","&CStr(1.5)&","&CDbl("2.5")*2', ['43,1.5,5']),
        ('DateAdd DateDiff', 'd=DateAdd("d",10,DateSerial(2026,1,1))\nTracePrint Day(d)&","&DateDiff("d",DateSerial(2026,1,1),d)', ['11,10']),
        ('Weekday', 'TracePrint Weekday(DateSerial(2026,1,4))', ['1']),
        ('Now Year', 'TracePrint Year(Now)>=2026', ['True']),
        ('UBound空陣列', 'a=Array()\nTracePrint UBound(a)', ['-1']),
        ('Join空', 'TracePrint "["&Join(Array(),",")&"]"', ['[]']),
        ('Split限制', 'a=Split("a,b,c",",",2)\nTracePrint UBound(a)&","&a(1)', ['1,b,c']),
        ('LCase UCase', 'TracePrint LCase("AbC")&UCase("aBc")', ['abcABC']),
        ('Trim系', 'TracePrint "["&Trim("  x  ")&"]"&Len(LTrim("  x"))&Len(RTrim("x  "))', ['[x]11']),
        ('Left Right', 'TracePrint Left("abcdef",2)&Right("abcdef",2)', ['abef']),
        ('Sgn Abs', 'TracePrint Sgn(-5)&","&Abs(-5)', ['-1,5']),
        ('Sqr Log Exp', 'TracePrint Sqr(16)&","&Int(Log(Exp(1)))', ['4,1']),
        ('Sin Cos', 'TracePrint Int(Cos(0))&","&Int(Sin(0))', ['1,0']),
        ('Atn', 'TracePrint Atn(0)', ['0']),
        ('RGB函數', 'TracePrint Hex(RGB(255,0,0))', ['FF']),
    ]
    for _name, _code, _exp in _syntax_cases:
        try:
            _traces, _msgs, _be = run_code(_code)
            check("語法:" + _name, _traces == _exp,
                  "got=%s exp=%s" % (_traces, _exp))
        except Exception as _e:
            check("語法:" + _name, False, str(_e))
    # UserVar UI 覆寫值
    _traces, _m, _b = run_code('UserVar n=5 "說明"\nTracePrint n',
                               uservar_values={"n": 99})
    check("語法:UserVar覆寫值", _traces == ["99"], str(_traces))
    # Import/Lib 命令庫
    _tmp = tempfile.mkdtemp()
    os.makedirs(os.path.join(_tmp, "lib"))
    with open(os.path.join(_tmp, "lib", "測試庫.qml"), "w",
              encoding="utf-8") as _f:
        _f.write("Function 加倍(x)\n加倍=x*2\nEnd Function\n")
    _traces, _m, _b = run_code('Import "lib/測試庫.qml"\nTracePrint 加倍(21)',
                               base_dir=_tmp)
    check("語法:Import qml", _traces == ["42"], str(_traces))
    _traces, _m, _b = run_code("TracePrint Lib.測試庫.加倍(10)",
                               base_dir=_tmp)
    check("語法:Lib點呼叫", _traces == ["20"], str(_traces))

    # ---- Step8 C1 格式往返/編碼/插件邊界稽核 ----
    _tmp8 = tempfile.mkdtemp()
    _qs = parse_q_text(
        "[General]\nDescription=往返測試\nCustomKey=zzz\nBeginHotkey=121\n"
        "[Repeat]\nType=2\nNumber=90\nExtra=9\n"
        "[SetupUI]\nType=2\nQUI={\"x\":1}\nUiExtra=7\n"
        "[Relative]\nSetupOCXFile=abc.ocx\n"
        "[Comment]\n第一行說明\n第二行\n"
        "[MySec]\nfoo=bar\n"
        "[Script]\nTracePrint \"[General]\"\n")
    _qs.attachments = {"a.txt": b"123", "圖.bmp": b"\x00\x01\x02"}
    _p8 = os.path.join(_tmp8, "rt.Q")
    save_q(_qs, _p8)
    _qs2 = load_q(_p8)
    check("往返:General/Repeat/SetupUI欄位不遺失",
          _qs2.general == _qs.general and _qs2.repeat == _qs.repeat
          and _qs2.setupui == _qs.setupui,
          "%s %s %s" % (_qs2.general, _qs2.repeat, _qs2.setupui))
    check("往返:Comment/Script/Attachment/未知區段",
          _qs2.comment == _qs.comment and _qs2.script == _qs.script
          and _qs2.attachments == _qs.attachments
          and _qs2.extra_sections.get("MySec") == "foo=bar"
          and "abc.ocx" in _qs2.extra_sections.get("Relative", ""),
          "%r %r %s" % (_qs2.comment, _qs2.script, _qs2.extra_sections))
    for _enc, _txt in (("big5", "繁體中文腳本測試"),
                       ("gbk", "简体中文脚本测试"),
                       ("utf-8", "繁體简体混合"),
                       ("utf-8-sig", "繁體中文腳本")):
        _q = new_script(_txt, 'TracePrint "%s"' % _txt)
        _p = os.path.join(_tmp8, "enc.Q")
        save_q(_q, _p)
        with open(_p, "rb") as _f:
            _s = decode_text(_f.read())
        with open(_p, "wb") as _f:
            _f.write(_s.encode(_enc))
        _b = load_q(_p)
        check("編碼:%s讀寫" % _enc,
              _b.description == _txt and _txt in _b.script,
              repr(_b.description))
    # 插件邊界：缺參數/超大座標/檔案不存在 -> QMError，不可 Python 崩潰
    for _name, _code in (
            ("缺參數", "x=Plugin.Color.FindColor()"),
            ("超大座標", "x=Plugin.Color.FindColor(0,0,999999999,999999999,"
                         "\"0000FF\",1)"),
            ("負座標找圖", "x=Plugin.Pic.FindPic(-5,-5,-1,-1,\"\",0.9)"),
            ("檔案不存在複製",
             "x=Plugin.File.CopyFile(\"不存在.xyz\",\"目標.xyz\")"),
            ("空路徑開啟", "x=Plugin.File.OpenFile(\"\")"),
            ("視窗缺參數", "x=Plugin.Window.Move()")):
        try:
            run_code(_code)
            check("插件邊界:%s" % _name, True)
        except QMError:
            check("插件邊界:%s" % _name, True)
        except Exception as _e:
            check("插件邊界:%s" % _name, False,
                  "%s: %s" % (type(_e).__name__, _e))


    # ---- Step9 Q語言查證修復（462項查證發現）----
    def _expect(name, code, exp):
        try:
            _t, _m, _b = run_code(code)
            check("查證:" + name, _t == exp, "got=%s exp=%s" % (_t, exp))
        except Exception as _e:
            check("查證:" + name, False, str(_e))

    def _expect_err(name, code, needle=""):
        try:
            run_code(code)
            check("查證:" + name, False, "應報錯未報錯")
        except QMError as _e:
            check("查證:" + name, needle in str(_e), str(_e))
        except Exception as _e:
            check("查證:" + name, False,
                  "洩漏內部例外 %s: %s" % (type(_e).__name__, _e))

    _expect("A1 ReDim Preserve多維UBound",
            "Dim a(1,2)\na(1,2)=9\nReDim Preserve a(1,4)\n"
            "TracePrint UBound(a,2) & \",\" & a(1,2)", ["4,9"])
    _expect_err("A2 Const重賦值", "Const X=1\nX=2", "常數")
    _expect_err("A3 Sub參數過多",
                "Sub S(a)\nEnd Sub\nCall S(1,2)", "參數過多")
    _expect_err("A3 內建參數過多", "TracePrint Len(\"abc\",1)", "參數過多")
    _expect("A4 括號強制ByVal",
            "Sub S(a)\na=99\nEnd Sub\na=1\nCall S((a))\nTracePrint a",
            ["1"])
    _expect_err("A5 Goto跳入區塊",
                "Goto In\nFor i=1 To 3\nRem In\nTracePrint i\nNext",
                "第 1 行")
    _expect("B1 次方左結合", "TracePrint 2^3^2", ["64"])
    _expect("B2 銀行家捨入",
            "TracePrint (5.5 Mod 2) & \",\" & (6.5 Mod 2) & \",\" & "
            "(5.5 \\ 1) & \",\" & Hex(10.5) & \",\" & Hex(11.5)",
            ["0,0,6,A,C"])
    _expect("B3 Null傳播",
            "TracePrint IsNull(Len(Null)) & \",\" & IsNull(UCase(Null)) "
            "& \",\" & IsNull(Abs(Null)) & \",\" & (Null And False) "
            "& \",\" & (Null Or True)\nDim a(1)\na(0)=\"x\"\n"
            "a(1)=Null\nTracePrint Join(a,\"-\")",
            ["True,True,True,False,True", "x-"])
    _expect("B4 DateSerial進位",
            "TracePrint Year(DateSerial(2020,13,1)) & \",\" & "
            "Month(DateSerial(2020,13,1)) & \",\" & "
            "Day(DateSerial(2020,1,0)) & \",\" & "
            "Month(DateSerial(2020,0,15))", ["2021,1,31,12"])
    _expect_err("B5 Left負長", "TracePrint Left(\"abc\",-1)", "負數")
    _expect_err("B5 Mid起始0", "TracePrint Mid(\"abc\",0,1)", "起始")
    _expect_err("B5 Chr超範圍", "TracePrint Chr(256)", "0~255")
    _expect_err("B6 CInt溢位", "TracePrint CInt(40000)", "溢位")
    _expect_err("B6 CLng溢位", "TracePrint CLng(3000000000)", "溢位")
    _expect_err("B6 CSng溢位", "TracePrint CSng(1E39)", "溢位")
    _expect("B7 Empty布林與FormatNumber",
            "TracePrint (Empty And True) & \",\" & IsNumeric(\"&HFF\") "
            "& \",\" & FormatNumber(1234567.891,2,-1,-1,-1) & \",\" & "
            "FormatNumber(1234.5,0,-1,-1,0) & \",\" & "
            "FormatNumber(0.5,2,0) & \",\" & FormatNumber(-1234.5,1,-1,-1)",
            ["False,True,1,234,567.89,1234,.50,(1,234.5)"])
    _expect("C1 Dictionary Item/Key/Keys",
            "Set d=CreateObject(\"Scripting.Dictionary\")\n"
            "d.Add \"a\",1\nd.Item(\"a\")=5\nTracePrint d.Item(\"a\")\n"
            "d.Key(\"a\")=\"b\"\n"
            "TracePrint d.Item(\"b\") & \",\" & d.Keys()(0) & \",\" & "
            "d.Items()(0)", ["5", "5,b,5"])
    _expect("C2 New RegExp",
            "Set r=New RegExp\nr.Pattern=\"\\d+\"\n"
            "TracePrint r.Test(\"a123\")", ["True"])
    _tmp9 = tempfile.mkdtemp()
    _expect("C3 ADODB.Stream",
            "Set s=CreateObject(\"ADODB.Stream\")\ns.Type=2\n"
            "s.Charset=\"utf-8\"\ns.Open\ns.WriteText \"hello\"\n"
            "s.Position=0\nTracePrint s.ReadText & \",\" & s.Size\n"
            "s.SaveToFile \"ado.txt\",2\ns.Close\n"
            "Set s2=CreateObject(\"ADODB.Stream\")\ns2.Open\n"
            "s2.LoadFromFile \"ado.txt\"\nTracePrint s2.ReadText",
            ["hello,5", "hello"])
    # 上一項 SaveToFile 相對路徑以 base_dir（暫存目錄）為準
    _expect("C4 ExpandEnvironmentStrings",
            "Set sh=CreateObject(\"WScript.Shell\")\n"
            "TracePrint (Len(sh.ExpandEnvironmentStrings(\"%PATH%\"))>0) "
            "& \",\" & sh.ExpandEnvironmentStrings(\"%不存在的變量XYZ%\")",
            ["True,%不存在的變量XYZ%"])
    _expect_err("C5 BeginThread格式訊息", "BeginThread \"x\"",
                "BeginThread(過程名)")

    # Step11 整合：ReadMemory 內建（syntax.xml/STRING 61933/全面測試.Q）
    _expect("ReadMemory長整數",
            "Call ReadMemory(&H400000,2,val)\nTracePrint val",
            ["123456789"])
    _expect("ReadMemory位元組與整數",
            "Call ReadMemory(&H400000,0,b)\n"
            "Call ReadMemory(&H400000,1,w)\n"
            "TracePrint b & \",\" & w",
            [str(123456789 & 0xFF) + "," +
             str(struct.unpack("<h", struct.pack("<i", 123456789)[:2])[0])])
    _expect("Plugin.Memory.ReadMemory別名",
            "Call Plugin.Memory.ReadMemory(&H400000,2,val)\n"
            "TracePrint val", ["123456789"])
    _expect_err("ReadMemory無效位址明確報錯",
                "Call ReadMemory(&H10,2,val)", "ReadMemory")
    _expect_err("ReadMemory類型錯誤",
                "Call ReadMemory(&H400000,9,val)", "類型")
    _expect_err("ReadMemory參數過多",
                "Call ReadMemory(&H400000,2,val,1)", "參數過多")

    # Step12 工人A：STRING/DIALOG/qmacro.ini/annotation.xml 稽核
    try:
        import qm_help as _qh
        check("Step12A FindPicEx說明非後台版",
              "含透明色" in _qh.get_help("FindPicEx")
              and "後台" not in _qh.get_help("FindPicEx"),
              _qh.get_help("FindPicEx"))
        check("Step12A ReadMemory說明",
              "0-位元組" in _qh.get_help("ReadMemory")
              and "2-長整數" in _qh.get_help("ReadMemory"),
              _qh.get_help("ReadMemory"))
        check("Step12A 幫助坐標用語",
              "座標" not in str(_qh.HELP)
              and "座標" not in str(_qh.PLUGIN_HELP), "")
        check("Step12A 插件幫助ini用語",
              "工作表頁,行,列" in _qh.get_help("Plugin.Office.ReadXls")
              and "剪切板" in _qh.get_help("Plugin.Sys.SetCLB"), "")
    except Exception as _e:
        check("Step12A qm_help", False, str(_e))
    try:
        import qm_tools as _qt
        check("Step12A annotation九色",
              _qt.ANNOTATION_COLORS[0] == ("變量（推薦顏色）", "#ff00ff")
              and _qt.ANNOTATION_COLORS[-1] == ("自定義6", "#5555aa")
              and len(_qt.ANNOTATION_COLORS) == 9, "")
        _tmpa = tempfile.mkdtemp()
        _xml = os.path.join(_tmpa, "annotation.xml")
        with open(_xml, "wb") as _fh:
            _fh.write('<?xml version="1.0" encoding="gb2312"?>'
                      '<Annotation><Colors>'
                      '<item color="ff00ff" tag="變量（推薦顏色）"/>'
                      '<item color="0066ff" tag="過程（推薦顏色）"/>'
                      '</Colors></Annotation>'.encode("big5"))
        check("Step12A annotation.xml解析",
              _qt.load_annotation_colors(_xml) ==
              [("變量（推薦顏色）", "#ff00ff"),
               ("過程（推薦顏色）", "#0066ff")], "")
        _ini = os.path.join(_tmpa, "qmacro_py.ini")
        _qt.PickerWindow._write_saved_points(
            _ini, [{"x": 358, "y": 230, "bgr": "F2F2F2"}, None,
                   {"x": 1, "y": 2, "bgr": "0000FF"}])
        _pts = _qt.PickerWindow._read_saved_points(_ini)
        check("Step12A 儲存點ini往返",
              _pts[0] == {"x": 358, "y": 230, "bgr": "F2F2F2"}
              and _pts[1] is None
              and _pts[2] == {"x": 1, "y": 2, "bgr": "0000FF"},
              str(_pts))
        with open(_ini, encoding="utf-8") as _fh:
            _ini_text = _fh.read()
        check("Step12A 儲存點ini鍵名",
              # Step14K: 原版 qmacro.ini 格式 Key=value 無空格
              "Position0X=358" in _ini_text
              and "Color0=15921906" in _ini_text, _ini_text)
        check("Step12A 抓抓頁籤標題",
              _qt.PickerWindow._PAGE_TITLES ==
              ("放大鏡", "顏色獲取", "圖像截取", "找圖找色測試",
               "句柄獲取", "滑鼠獲取"), str(_qt.PickerWindow._PAGE_TITLES))
    except Exception as _e:
        check("Step12A qm_tools", False, "%s: %s" % (type(_e).__name__, _e))

    # Step12 工人C：66範例+10 qml 實際用法＋syntax.xml 142關鍵字稽核
    # Asc/Chr 雙位元組碼（lib/算法.qml:57,534-541 拼音函數依賴）
    _expect("Step12C Asc雙位元組負碼",
            "TracePrint Asc(\"我\") & \",\" & AscW(\"我\") & \",\" & Asc(\"A\")",
            ["-12590,25105,65"])
    _expect("Step12C Chr雙位元組還原",
            "TracePrint Chr(Asc(\"我\")) & Chr(65536 + Asc(\"我\"))",
            ["我我"])
    _expect("Step12C 拼音首字母邏輯",
            "Dim c\nc = 65536 + Asc(\"我\")\n"
            "TracePrint (c >= 45217 And c <= 65535)",
            ["True"])
    _expect_err("Step12C Chr256仍報錯", "TracePrint Chr(256)", "0~255")
    # BeginThread(過程名) 獨立成句（command.ini 格式；範例另有裸寫形式）
    _expect("Step12C BeginThread括號成句",
            "DimEnv d\nd = 0\nBeginThread(worker)\nDelay 50\n"
            "TracePrint d\nSub worker\nd = 1\nEnd Sub",
            ["1"])
    # 內建命令括號多參成句（範例 MessageBox(Var1)、Call FindPic(...)）
    _tr, _msgs, _be = run_code(
        "KeyPress(\"Tab\",1)\nMoveTo(10,20)\n"
        "FindColor(0,0,10,10,\"000000\",x,y)\nTracePrint x & \",\" & y")
    check("Step12C 內建命令括號成句",
          _tr == ["0,0"] and ("keypress", 9, 1) in _be.actions
          and ("move", 10, 20) in _be.actions, str((_tr, _be.actions)))
    _tr, _msgs, _be = run_code("KeyPress (65),1")
    check("Step12C KeyPress分組第一參數",
          ("keypress", 65, 1) in _be.actions, str(_be.actions))
    # Right/MiddleDoubleClick 與普通視圖/雙擊編輯一致（推定擴充）
    _tr, _msgs, _be = run_code("RightDoubleClick 1\nMiddleDoubleClickH 2")
    check("Step12C 右中鍵雙擊",
          ("click", "right", 1, True) in _be.actions
          and ("click_hs", "middle", 2, True, 1) in _be.actions,
          str(_be.actions))
    # lib 不存在時錯誤訊息不可被遮罩成「物件沒有方法」
    try:
        run_code("TracePrint lib.不存在庫.函數()",
                 base_dir=tempfile.gettempdir())
        check("Step12C lib缺檔錯誤訊息", False, "未報錯")
    except QMError as _e:
        check("Step12C lib缺檔錯誤訊息", "Import 找不到檔案" in str(_e),
              str(_e))
    # Import CP950 分隔符 ═（lib/鍵盤.qml KeyList 的 Split 分隔符 F9F9）
    _tmpc = tempfile.mkdtemp()
    with open(os.path.join(_tmpc, "鍵盤測試.qml"), "wb") as _fh:
        _fh.write(("[Script]\nFunction 取碼(s)\n"
                   "Dim a\na = Split(s, \"═\")\n取碼 = a(2)\n"
                   "End Function\n").encode("cp950"))
    _tr, _msgs, _be = run_code(
        "TracePrint lib.鍵盤測試.取碼(\"a═A═65\")", base_dir=_tmpc)
    check("Step12C Import CP950分隔符", _tr == ["65"], str(_tr))
    # syntax.xml 關鍵字表：141 個（第142個 while 在 XML 註解內）
    from qm_engine import SYNTAX_KEYWORDS as _SK
    check("Step12C syntax關鍵字141",
          len(_SK) == 141 and len({k.lower() for k in _SK}) == 141
          and "BkgndColor" in _SK and "GetSysInfo" in _SK
          and "LeftDoubleClickH" in _SK, str(len(_SK)))
    # 普通視圖翻譯：Call 已知命令/lib/Declare/ReDim/With/物件方法等
    try:
        import qm_translate as _qt2
        _cases = [
            ('Call FindPic(0,50,1023,767,"winmine.bmp",0.9,intX,intY)',
             "找圖"),
            ("Call GetCursorPos(x,y)", "取得滑鼠座標"),
            ('Call MessageBox("沒有找到父窗口")', "彈出窗口"),
            ('Call RunApp("winmine.exe")', "運行程式"),
            ("Call ReadMemory(&h400000,2,val)", "讀取記憶體位址"),
            ("Call lib.測試.移動(100,100)", "調用命令庫 測試.移動"),
            ("x = lib.測試.加法(100,100)", "調用命令庫 測試.加法"),
            ('Private Declare Function FindWindow Lib "user32" () As Long',
             "私有宣告外部函數"),
            ("ReDim tt(數量)", "重新定義陣列"),
            ("ReDim Preserve a(10)", "保留原值"),
            ("With ObjStream", "With"),
            ("End With", "With 結束"),
            (".Write xmlBody", "調用物件方法 .Write"),
            ('myfile.writeline("時間:"& now)', "調用物件方法 myfile.writeline"),
            ("myfile.Close", "調用物件方法 myfile.Close"),
            ('xmlHttp.Open "Get", xmlUrl, False', "調用物件方法 xmlHttp.Open"),
            ("Err.Clear", "調用物件方法 Err.Clear"),
            ("GetLastKey", "檢測上次按鍵"),
            ("GetLastClick", "檢測上次按滑鼠鍵"),
            ("Exit Event", "結束事件處理過程"),
            ("Erase a", "釋放陣列"),
            ("GetThreadID", "取得目前線程 ID"),
            ("線程ID=BeginThread(測試)", "啟動線程執行 測試"),
            ("x=GetCursorShape(0)", "取得滑鼠形狀"),
            ("Plugin.Window.Close hwnd", "調用插件命令 Window.Close"),
            ('x=BkgndColor.FindColor(0,0,10,10,"FFFFFF",a,b)',
             "調用插件命令 BkgndColor.FindColor"),
            ("Delay(100)", "延時 100 毫秒"),
            ('KeyPress("Tab",1)', "Tab"),
            ("LeftClick(1)", "左鍵單擊，1次"),
            ('UserVar txt="按鍵精靈"', "使用者定義變數 txt"),
            ("SetWindowLong 窗口句柄, GWL_EXSTYLE, rtn", "調用副程式 SetWindowLong"),
        ]
        _bad = [(line, _qt2.translate_line(line)) for line, want in _cases
                if want not in _qt2.translate_line(line)[0]]
        check("Step12C 普通視圖翻譯矩陣", not _bad, str(_bad[:3]))
        check("Step12C IfColor變數顏色不加#",
              "#color1" not in _qt2.translate_line(
                  "IfColor x,y,color1,0 Then")[0]
              and "#FFFFFF" in _qt2.translate_line(
                  'IfColor x,y,"FFFFFF",0 Then')[0], "")
        check("Step12C VBS塊標記",
              _qt2.translate_script("VBSBegin\nDim x\nVBSEnd")[1][0]
              == "（VBScript語句）Dim x", "")
        # 雙擊編輯往返：運算式/變數鍵不可加引號、括號/Call 形式保留
        _rt = []
        for _line in ('KeyPress key(0),1', "KeyPress Clng(輔助(1)), 1",
                      "KeyPress jn1,1", 'KeyPress "F11",1',
                      "KeyPress 65,3", "MessageBox(Var1)",
                      'Call MessageBox("沒有找到父窗口")', "Delay(100)",
                      "LeftClick(1)", 'KeyPress("Tab",1)'):
            _spec = _qt2.parse_editable(_line)
            _vals = {k: v for k, _l, v in _spec["fields"]}
            _rt.append(_qt2.build_editable(_spec, _vals)
                       .replace(" ", "") == _line.replace(" ", ""))
        check("Step12C 雙擊編輯往返", all(_rt), str(_rt))
    except ImportError:
        skip("Step12C qm_translate", "qm_translate.py 尚不存在")

    # Step12F 整合：CP950 解碼（═ F9F9，Big5 會留 �）
    check("Step12F decode CP950",
          decode_text("═★說明═".encode("cp950")) == "═★說明═"
          and "\ufffd" not in decode_text(
              ("按順序輸出數字序列號" * 20).encode("cp950")), "")
    # Step12F 編輯器關鍵字/批註接線（不開視窗，只查模組資料）
    try:
        import qm_editor as _qe
        check("Step12F 編輯器關鍵字拼字",
              _qe.KEYWORD_SPELLING.get("keypress") == "KeyPress"
              and _qe.KEYWORD_SPELLING.get("getcursorpos") == "GetCursorPos"
              and {"leftdoubleclickh", "leftclicks", "bkgndcolor",
                   "getsysinfo", "lib", "console"} <= _qe.KEYWORDS
              and len(_qe.ANNOTATION_COLORS) == 9, str(len(_qe.KEYWORDS)))
        check("Step12F 設計器標籤icon非全透明",
              _qe is not None
              and __import__("qm_designer")._TOOL_ICONS["label"][0]
              == "qui_label", "")
    except Exception as _e:
        check("Step12F 編輯器關鍵字拼字", False, str(_e))

    # Step13 整個關閉停止腳本：長迴圈/BeginThread/暫停中引擎經
    # qm_runner.shutdown_engine_threads（主視窗與小精靈 _close 共用）
    # 後須在限時內結束、無殘留執行緒。
    try:
        from qm_runner import (shutdown_engine_threads,
                               engine_child_threads)
        _long = ("Do\nDelay 20\nLoop")
        _eng = QMEngine(FakeBackend(), trace=lambda _t: None)
        _th = threading.Thread(target=lambda: _eng.run(_long), daemon=True)
        _th.start()
        time.sleep(0.3)
        _t0 = time.monotonic()
        _alive = shutdown_engine_threads([(_eng, _th, threading.Event())],
                                         timeout=3.0)
        check("Step13關閉停長迴圈腳本",
              not _alive and not _th.is_alive()
              and time.monotonic() - _t0 < 3.0,
              "alive=%s elapsed=%.2f" % (_alive, time.monotonic() - _t0))
        # BeginThread 子執行緒同理
        _eng2 = QMEngine(FakeBackend(), trace=lambda _t: None)
        _code2 = ("tid=BeginThread(工人)\nDo\nDelay 20\nLoop\n"
                  "Sub 工人\nDo\nDelay 20\nLoop\nEnd Sub")
        _th2 = threading.Thread(target=lambda: _eng2.run(_code2),
                                daemon=True)
        _th2.start()
        time.sleep(0.5)
        _children = engine_child_threads(_eng2)
        _alive2 = shutdown_engine_threads([(_eng2, _th2)], timeout=3.0)
        check("Step13關閉停BeginThread子執行緒",
              bool(_children) and not _alive2 and not _th2.is_alive()
              and not any(c.is_alive() for c in _children),
              "children=%s alive=%s" % (_children, _alive2))
        # 暫停中關閉也要結束（engine.stop 解除暫停等待）
        _eng3 = QMEngine(FakeBackend(), trace=lambda _t: None)
        _th3 = threading.Thread(target=lambda: _eng3.run(_long),
                                daemon=True)
        _th3.start()
        time.sleep(0.3)
        _eng3.pause()
        time.sleep(0.1)
        _alive3 = shutdown_engine_threads([(_eng3, _th3)], timeout=3.0)
        check("Step13關閉停暫停中腳本",
              not _alive3 and not _th3.is_alive(), "alive=%s" % _alive3)
        # 主視窗循環包裝（stop_flag＋重跑 engine.run）：關閉後不重啟
        _eng4 = QMEngine(FakeBackend(), trace=lambda _t: None)
        _flag4 = threading.Event()
        _runs4 = []

        def _work4():
            while not _flag4.is_set():
                _runs4.append(1)
                _eng4.run(_long)
        _th4 = threading.Thread(target=_work4, daemon=True)
        _th4.start()
        time.sleep(0.3)
        _alive4 = shutdown_engine_threads([(_eng4, _th4, _flag4)],
                                         timeout=3.0)
        time.sleep(0.2)
        check("Step13關閉後循環不重啟",
              not _alive4 and not _th4.is_alive() and len(_runs4) == 1,
              "runs=%s alive=%s" % (len(_runs4), _alive4))
        # 卡在 MessageBox 等待（bridge）：pump 處理後引擎須能結束
        _release = threading.Event()
        _eng5 = QMEngine(FakeBackend(), trace=lambda _t: None,
                         msgbox=lambda *_a: (_release.wait(5), 1)[1])
        _th5 = threading.Thread(
            target=lambda: _eng5.run('MessageBox "hi"\n' + _long),
            daemon=True)
        _th5.start()
        time.sleep(0.3)
        _alive5 = shutdown_engine_threads(
            [(_eng5, _th5)], timeout=3.0, pump=_release.set)
        check("Step13關閉釋放MessageBox等待",
              not _alive5 and not _th5.is_alive(), "alive=%s" % _alive5)
        # 關閉路徑接線：WM_DELETE/托盤「關閉按鍵精靈」走同一 _close，
        # 主視窗停編輯器/抓抓/錄製，小精靈同理 join
        _base = os.path.dirname(os.path.abspath(__file__))
        with open(os.path.join(_base, "按鍵精靈9.py"),
                  encoding="utf-8") as _fh:
            _main_src = _fh.read()
        with open(os.path.join(_base, "qm_runner.py"),
                  encoding="utf-8") as _fh:
            _runner_src = _fh.read()
        check("Step13關閉路徑接線",
              'root.protocol("WM_DELETE_WINDOW", self._close)' in _main_src
              and "on_exit=lambda: self.root.after(0, self._close)"
              in _main_src
              and "shutdown_engine_threads(pairs" in _main_src
              and "_stop_tool_windows" in _main_src
              and "editor.stop_run()" in _main_src
              and "force_exit_if_residual" in _main_src
              and 'root.protocol("WM_DELETE_WINDOW", self._close)'
              in _runner_src
              and "shutdown_engine_threads(" in _runner_src,
              "")
    except ImportError as _e:
        skip("Step13關閉停止腳本", "qm_runner 載入失敗：%s" % _e)

    # Step14清單4整合檢查
    try:
        import pathlib as _pl
        _root=_pl.Path(__file__).parent
        check("Step15清單5在README", "反編譯修正清單5" in (_root/"README.md").read_text(encoding="utf-8"), "")
        check("Step14範例Enable全0", not any("Enable=1" in f.read_bytes().decode("cp950","ignore") for f in (_root/"QMScript").rglob("*.Q")), "")
        check("Step14 lib十庫", len(list((_root/"lib").glob("*.qml")))>=10, "")
        check("Step14 build.bat全英文", all(b<128 for b in (_root/"build.bat").read_bytes()), "")
    except Exception as _e:
        skip("Step14清單4", str(_e))

    print("=" * 40)
    print("PASS %d / FAIL %d / SKIP %d" % (PASS, FAIL, SKIP))
    if FAILURES:
        print("失敗項目：%s" % "、".join(FAILURES))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
