# -*- coding: utf-8 -*-
"""Step15-D 引擎/格式邊界查證測試（清單片段 /tmp/step15D.md）。

證據：doc/command.ini、doc/syntax.xml、plugin/*.ini、原版 66 範例 Q、
lib/*.qml、VBScript 語意（Q 為 VBScript 超集）。推定項於清單明標。
執行：python3 test_audit15D.py
"""
import glob
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from qm_engine import QMEngine, QMError, check_syntax
from qm_script import (decode_text, load_q, new_script, parse_q_text,
                       parse_uservars, save_q)

PASS = FAIL = 0
FAILURES = []


def check(name, cond, detail=""):
    global PASS, FAIL
    if cond:
        PASS += 1
        print("PASS %s" % name)
    else:
        FAIL += 1
        FAILURES.append(name)
        print("FAIL %s %s" % (name, detail))


class FakeBackend:
    supports_sim = True
    is_windows = False

    def __init__(self):
        self.actions = []
        self.cursor = (100, 100)
        self.clipboard = ""

    def __getattr__(self, name):
        def _any(*a, **k):
            self.actions.append((name,) + a)
            return 0
        return _any

    def set_sim_mode(self, mode):
        self.actions.append(("simmode", mode))

    def mouse_move(self, x, y, sim=0):
        self.actions.append(("move", x, y))
        self.cursor = (x, y)

    def get_cursor_pos(self):
        return self.cursor

    def key_press(self, vk, count=1, sim=0):
        self.actions.append(("keypress", vk, count))

    def mouse_click(self, button="left", count=1, double=False, sim=0):
        self.actions.append(("click", button, count))

    def mouse_wheel(self, amount):
        self.actions.append(("wheel", amount))

    def wait_key(self):
        return 13

    def get_last_key(self):
        return 65

    def get_pixel_color(self, x, y):
        return "000000"

    def capture_region(self, x1, y1, x2, y2):
        w, h = max(0, x2 - x1 + 1), max(0, y2 - y1 + 1)
        return w, h, bytes(w * h * 3)

    def screen_size(self):
        return (1024, 768)

    def screen_depth(self):
        return 32

    def window_find(self, cls, title):
        return 0


def run(code):
    traces, backend = [], FakeBackend()
    eng = QMEngine(backend, trace=traces.append,
                   msgbox=lambda t, ti, btn: 1,
                   inputbox=lambda p, t, d: "in")
    eng.run(code, base_dir=tempfile.gettempdir())
    return traces, backend


def expect(name, code, want):
    try:
        traces, _ = run(code)
        check(name, traces == want, "got=%r want=%r" % (traces, want))
    except Exception as e:  # noqa: BLE001
        check(name, False, "ERR %s" % e)


def expect_err(name, code, needle):
    try:
        run(code)
        check(name, False, "未報錯")
    except QMError as e:
        check(name, needle in str(e), "got=%s" % e)
    except Exception as e:  # noqa: BLE001
        check(name, False, "非 QMError: %r" % e)


# ---- A 指令邊界（command.ini 格式行；推定明標見清單）----
expect("A1 Delay負/浮點/字串不卡死", 'Delay -100\nDelay 1.9\nDelay "5"\n'
       'TracePrint "done"', ["done"])
_traces, _b = run("KeyPress 65, 0\nKeyPress 65, -1\nLeftClick 0\n"
                  'TracePrint "done"')
check("A2 次數0/負為不動作（推定）",
      _traces == ["done"] and not [a for a in _b.actions
                                   if a[0] in ("keypress", "click")],
      repr(_b.actions))
expect("A3 KeyPress字串鍵名", 'KeyPress "A", 1\nTracePrint "done"', ["done"])
expect("A4 MoveTo浮點銀行家捨入（推定）",
       "MoveTo 10.5, 20.5\nDim x, y\nGetCursorPos x, y\n"
       'TracePrint x & "," & y', ["10,20"])
expect_err("A5 SetSimMode 99明確報錯", "SetSimMode 99", "只能是 0")
expect("A6 Beep無參預設800/200（推定）", 'Beep\nTracePrint "done"', ["done"])
expect("A7 GetPixelColor越界回000000（推定）",
       "TracePrint GetPixelColor(-1, -1)", ["000000"])
expect("A8 FindColorEx相似度>1夾值（推定）",
       'Dim x, y\nFindColorEx 0, 0, 10, 10, "000000", 2, 2, x, y\n'
       'TracePrint x & "," & y', ["10,10"])
expect("A9 WaitKey/GetLastKey形式", "k = WaitKey\nTracePrint k & GetLastKey()",
       ["1365"])
expect("A10 TracePrint無參空行", "TracePrint", [""])
expect("A11 IfColor命中/未命中",
       'IfColor 0, 0, "000000", 0 Then\nTracePrint "m"\nElse\n'
       'TracePrint "n"\nEnd If', ["m"])

# ---- B Q 語法邊界（syntax.xml + VBScript 語意）----
expect_err("B1 For Step 0報錯", "For i = 1 To 3 Step 0\nNext", "Step 不可為 0")
expect("B2 For浮點Step不含0.3",
       "For i = 0 To 0.3 Step 0.1\nTracePrint i\nNext",
       ["0", "0.1", "0.2"])
expect_err("B3 Dim負陣列報錯", "Dim a(-1)", "不可為負數")
expect("B4 Dim a() UBound=-1", "Dim a()\nTracePrint UBound(a)", ["-1"])
expect("B5 陣列浮點索引捨入", 'Dim a(2)\na(0) = "x"\na(1) = "y"\n'
       "TracePrint a(0.6)", ["y"])
expect("B6 And/Or不短路（VBScript）",
       'Function F()\nTracePrint "called"\nF = True\nEnd Function\n'
       "TracePrint False And F()\nTracePrint True Or F()",
       ["called", "False", "called", "True"])
expect_err("B7 次方負底分數指數繁中報錯（修）",
           "TracePrint (-8) ^ (1 / 3)", "負數不可開分數次方")
expect_err("B8 次方溢位報錯（修）", "TracePrint 10 ^ 400", "溢位")
expect_err("B9 零負次方報錯（修）", "TracePrint 0 ^ -1", "負次方")
expect("B10 0^0=1/2^10整數", 'TracePrint 0 ^ 0 & "," & 2 ^ 10', ["1,1024"])
expect("B11 Split count=0空陣列（修）",
       'a = Split("a,b,c", ",", 0)\nTracePrint UBound(a)', ["-1"])
expect("B12 Split空分隔符單元素",
       'a = Split("abc", "")\nTracePrint UBound(a) & "," & a(0)', ["0,abc"])
expect("B13 IsObject/VarType Nothing（修）",
       "TracePrint IsObject(Nothing) & \",\" & VarType(Nothing)", ["True,9"])
expect_err("B14 Set純量報錯（修）", "Set x = 5", "Set 賦值需要物件")
expect("B15 Set Nothing/Set物件正常",
       'Set d = CreateObject("Scripting.Dictionary")\nSet d = Nothing\n'
       'TracePrint IsObject(d)', ["True"])
expect("B16 Let陳述式（修）", "Let x = 5\nTracePrint x", ["5"])
expect_err("B17 Const前向引用報錯（修）", "Const A = B\nConst B = 3",
           "Const 運算式引用")
expect("B18 Const引用已定義常數/內建常數",
       "Const A = 2\nConst B = A * 3\nConst C = vbCrLf\n"
       "TracePrint B & Len(C)", ["62"])
expect("B19 重複Rem標籤Goto取第一處（修，推定）",
       "Goto L\nRem L\nTracePrint 1\nEndScript\nRem L\nTracePrint 2", ["1"])
expect("B20 重複Dim保留原值（推定）", "Dim a\na = 1\nDim a\nTracePrint a",
       ["1"])
expect("B21 Erase純量變Empty（推定寬容）",
       "a = 5\nErase a\nTracePrint IsEmpty(a)", ["True"])
expect("B22 Sub當值回Empty（推定寬容）",
       "Sub S()\nEnd Sub\nTracePrint IsEmpty(S())", ["True"])
expect("B23 Rnd負種子重複/Rnd(0)重演",
       "Randomize 5\nTracePrint Rnd(-1) = Rnd(-1)", ["True"])
expect("B24 Join省略分隔符為空格", 'TracePrint Join(Array("a", "b"))',
       ["a b"])
expect("B25 Replace start越界回空字串",
       'TracePrint "[" & Replace("abc", "a", "x", 10) & "]"', ["[]"])
expect("B26 Option Compare Text支援（Step16C）",
       'Option Compare Text\nTracePrint "a"="A"', ["True"])
expect_err("B27 Val未定義（VBA專有、無證據）", 'TracePrint Val("12a")',
           "未定義")

# ---- C .Q 格式邊界 ----
_qs = parse_q_text("\ufeff[General]\r\nDescription=x\r\n[Script]\r\n"
                   "TracePrint 1\r\n", path="/tmp/x.Q")
check("C1 BOM .Q正確解析（修）",
      _qs.description == "x" and _qs.script == "TracePrint 1",
      repr((_qs.description, _qs.script)))
_qs = parse_q_text("[general]\ndescription=x\nbeginhotkey=112\n[script]\n"
                   "TracePrint 1", path="/tmp/x.Q")
check("C2 小寫區段/鍵正規化（修）",
      _qs.description == "x" and _qs.begin_hotkey == 112
      and "description" not in _qs.general, repr(_qs.general))
_qs = parse_q_text("[General]\nDescription=first\nDescription=second\n"
                   "BeginHotkey=abc\n[Script]\nTracePrint 1", path="/tmp/x.Q")
check("C3 重複鍵後者勝/壞熱鍵回0（推定）",
      _qs.description == "second" and _qs.begin_hotkey == 0)
_qs = parse_q_text("[General]\nDescription=a=b=c\nEnable=\n[Script]\n"
                   "TracePrint 1", path="/tmp/x.Q")
check("C4 Description含=/Enable空為停用",
      _qs.description == "a=b=c" and _qs.enable is False)
_qs = parse_q_text("[Foo]\nBar=1\n[Script]\nTracePrint 1", path="/tmp/x.Q")
check("C5 未知區段保留", _qs.extra_sections.get("Foo") == "Bar=1",
      repr(_qs.extra_sections))
_qs = parse_q_text("[Attachment]\n!!!notb64!!!\n[Script]\nTracePrint 1",
                   path="/tmp/x.Q")
_p = os.path.join(tempfile.gettempdir(), "audit15d_badattach.Q")
save_q(_qs, _p)
check("C6 損壞附件原文保留往返（修）",
      "!!!notb64!!!" in decode_text(open(_p, "rb").read()))
_qs = new_script("測試", 'TracePrint "中文"')
_qs.comment = "說明..\n\n第二行"
_p = os.path.join(tempfile.gettempdir(), "audit15d_rt.Q")
save_q(_qs, _p)
_qs2 = load_q(_p)
check("C7 Comment尾點/空行往返",
      _qs2.comment == "說明..\n\n第二行" and _qs2.script == 'TracePrint "中文"',
      repr(_qs2.comment))
_uv = parse_uservars('UserVar c=DropList{"甲":"1"|"乙":"2"}=0 "丙"')
check("C8 UserVar DropList預設取選項值",
      _uv and _uv[0]["kind"] == "droplist" and _uv[0]["default"] == "1",
      repr(_uv))

# ---- D 插件參數預設/邊界（plugin/*.ini）----
expect("D1 Color.GetRGB夾值0~255（推定）",
       'TracePrint Plugin.Color.GetRGB(300, -1, 0)', ["0000FF"])
expect("D2 Color.ColorToRGB短色碼",
       'Dim r, g, b\nPlugin.Color.ColorToRGB "FF", r, g, b\n'
       'TracePrint r & "," & g & "," & b', ["255,0,0"])
expect_err("D3 Color.ColorToRGB壞色碼報錯",
           'Dim r, g, b\nPlugin.Color.ColorToRGB "ZZZZZZ", r, g, b',
           "顏色格式錯誤")
expect("D4 Encrypt.Md5String空字串",
       'TracePrint Plugin.Encrypt.Md5String("")',
       ["d41d8cd98f00b204e9800998ecf8427e"])
expect_err("D5 Encrypt.Md5File不存在報錯",
           'TracePrint Plugin.Encrypt.Md5File("/tmp/nope15d.bin")',
           "找不到文件")
expect_err("D6 Sys.GetDir模式99報錯（Sys.ini）",
           "TracePrint Plugin.Sys.GetDir(99)", "模式 99")
expect_err("D7 Sys.ExitOS模式99報錯（Sys.ini）", "Plugin.Sys.ExitOS 99",
           "模式應為")
expect("D8 Window.Find空條件回0（推定）",
       'TracePrint Plugin.Window.Find("", "")', ["0"])
expect("D9 File.ReadINI缺檔回空字串（推定）",
       'TracePrint "[" & Plugin.File.ReadINI("s", "k", '
       '"/tmp/nope15d.ini") & "]"', ["[]"])
expect("D10 File.IsFileExit空路徑False",
       'TracePrint Plugin.File.IsFileExit("")', ["False"])
expect_err("D11 未知插件明確報錯", "TracePrint Plugin.NoSuch.X()",
           "未知的插件")
expect_err("D12 未知方法明確報錯", "TracePrint Plugin.Sys.NoSuchXYZ()",
           "沒有方法")
expect("D13 Media.Play缺檔警告不中斷（推定）",
       'Plugin.Media.Play "/tmp/nope15d.wav"\nTracePrint "done"',
       ["Media.Play（播放音頻）：找不到音樂文件 /tmp/nope15d.wav", "done"])

# ---- E 範例逐支（原版證據目錄存在時；專案內範例必跑）----
_proj = sorted(glob.glob(os.path.join(os.path.dirname(
    os.path.abspath(__file__)), "QMScript", "**", "*.Q"), recursive=True))
_bad = []
for _f in _proj:
    try:
        check_syntax(load_q(_f).script)
    except Exception as e:  # noqa: BLE001
        _bad.append((_f, str(e)))
check("E1 專案範例逐支語法 %d支" % len(_proj), not _bad, repr(_bad[:3]))

_orig_root = os.path.expanduser(
    "~/workspace/anjian9/evidence/original/QuickMacroPortable")
_orig = sorted(glob.glob(os.path.join(_orig_root, "QMScript", "**", "*.Q"),
                         recursive=True))
if _orig:
    _bad, _diff = [], []
    for _f in _orig:
        try:
            _qs = load_q(_f)
            check_syntax(_qs.script)
            _p = os.path.join(tempfile.gettempdir(),
                              "audit15d_" + os.path.basename(_f))
            save_q(_qs, _p)
            _qs2 = load_q(_p)
            if _qs.script.strip() != _qs2.script.strip() or \
                    _qs.comment != _qs2.comment or \
                    set(_qs.attachments) != set(_qs2.attachments):
                _diff.append(_f)
        except Exception as e:  # noqa: BLE001
            _bad.append((_f, str(e)))
    check("E2 原版範例逐支語法 %d支" % len(_orig), not _bad, repr(_bad[:3]))
    check("E3 原版範例.Q往返不遺失 %d支" % len(_orig), not _diff,
          repr(_diff[:3]))
    _libs = sorted(glob.glob(os.path.join(_orig_root, "lib", "*.qml")))
    _bad = []
    for _f in _libs:
        try:
            check_syntax(decode_text(open(_f, "rb").read()))
        except Exception as e:  # noqa: BLE001
            _bad.append((_f, str(e)))
    check("E4 原版lib qml逐支語法 %d支" % len(_libs), not _bad,
          repr(_bad[:3]))
else:
    print("SKIP E2-E4（無原版證據目錄）")

print("PASS %d / FAIL %d" % (PASS, FAIL))
if FAILURES:
    print("FAILURES:", FAILURES)
sys.exit(1 if FAIL else 0)
