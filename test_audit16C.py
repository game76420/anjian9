# -*- coding: utf-8 -*-
"""Step16 工人C 反編譯查證測試（引擎/插件/格式）。

證據：evidence/original/QuickMacroPortable/{doc/command.xml,doc/syntax.xml,
doc/command.ini,plugin/*.ini,lib/*.qml,QMScript 範例,doc/whatsnew.txt}。
執行：python3 test_audit16C.py
"""
import os
import sys
import tempfile

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
os.chdir(BASE)

from qm_engine import QMEngine
from qm_win32 import Backend
from qm_script import parse_uservars, parse_key, parse_q_text, save_q
from qm_translate import translate_line
import qm_commands
import qm_runner

PASS, FAIL = [], []


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print("%s %s %s" % ("PASS" if cond else "FAIL", name, detail))


def run(code):
    out = []
    backend = Backend()
    backend.sim_sleep = lambda s: None
    engine = QMEngine(backend, trace=lambda t: out.append(str(t)),
                      msgbox=lambda *a: 1, inputbox=lambda *a: "")
    try:
        engine.run(code, base_dir=tempfile.gettempdir())
        return out, backend.actions, None
    except Exception as exc:  # noqa: BLE001 - 測試收集錯誤訊息
        return out, backend.actions, str(exc)


def expect(name, code, want):
    out, _actions, err = run(code)
    check(name, err is None and out == want, "out=%r err=%r" % (out, err))


def main():
    # ---- Q語言/VBS 邊界（command.xml VBS 章節、syntax.xml）----
    expect("C01 具名參數重排",
           "Function F(a,b)\nF=a*10+b\nEnd Function\n"
           "TracePrint F(b:=2,a:=1)", ["12"])
    out, _a, err = run("Function F(a)\nF=a\nEnd Function\n"
                       "TracePrint F(z:=1)")
    check("C02 具名參數未知報錯", err is not None and "具名參數不存在" in err,
          str(err))
    expect("C03 Option Compare Text 等號",
           'Option Compare Text\nTracePrint ("a"="A")', ["True"])
    expect("C04 Option Compare InStr 預設",
           'Option Compare Text\nTracePrint InStr("aA","A")', ["1"])
    expect("C05 Option Compare StrComp 預設",
           'Option Compare Text\nTracePrint StrComp("a","A")', ["0"])
    expect("C06 Option Compare Select Case",
           'Option Compare Text\nSelect Case "A"\nCase "a"\n'
           'TracePrint 1\nCase Else\nTracePrint 2\nEnd Select', ["1"])
    expect("C07 Option Compare Binary 還原",
           'Option Compare Text\nOption Compare Binary\n'
           'TracePrint ("a"="A")', ["False"])
    expect("C08 Static 跨呼叫保留",
           "Function F()\nStatic c\nc=c+1\nF=c\nEnd Function\n"
           "TracePrint F() & F()", ["12"])
    expect("C09 Erase 動態陣列 IsArray",
           "Dim a()\nReDim a(2)\nErase a\nTracePrint IsArray(a)",
           ["False"])
    out, _a, err = run("Dim a()\nReDim a(2)\nErase a\nTracePrint UBound(a)")
    check("C10 Erase 動態陣列 UBound 報錯",
          err is not None and "Erase" in err, str(err))
    expect("C11 Erase 固定陣列重置",
           "Dim a(2)\na(0)=5\nErase a\nTracePrint UBound(a) & IsEmpty(a(0))",
           ["2True"])
    out, _a, err = run("TracePrint 1 Is 1")
    check("C12 Is 非物件報錯", err is not None and "Is 運算子" in err,
          str(err))
    expect("C13 Err.Number 除以零=11",
           "On Error Resume Next\nx=1/0\nTracePrint Err.Number", ["11"])
    expect("C14 Err.Number 型別不符=13",
           'On Error Resume Next\nx=CInt("abc")\nTracePrint Err.Number',
           ["13"])
    expect("C15 Err.Number 索引超出=9",
           "On Error Resume Next\nDim a(1)\nx=a(5)\nTracePrint Err.Number",
           ["9"])
    expect("C16 Err.Raise Source 保留",
           'On Error Resume Next\nErr.Raise 5,"mysrc","desc"\n'
           "TracePrint Err.Number & \":\" & Err.Source & \":\" & "
           "Err.Description", ["5:mysrc:desc"])
    expect("C17 DateDiff w 完整週數",
           'TracePrint DateDiff("w",#2026-01-04#,#2026-01-11#)', ["1"])
    expect("C18 CBool(Null) 報錯 Err=13",
           "On Error Resume Next\nx=CBool(Null)\nTracePrint Err.Number",
           ["13"])
    expect("C19 ScriptEngine 無括號",
           "TracePrint ScriptEngine & \"|\" & ScriptEngineMajorVersion",
           ["VBScript|5"])
    expect("C20 GetRef 呼叫",
           "Function F(x)\nF=x*2\nEnd Function\n"
           'Set f=GetRef("F")\nTracePrint f(21)', ["42"])
    expect("C21 Dictionary CompareMode 已有資料不可改",
           'Set d=CreateObject("Scripting.Dictionary")\nd.Add "A",1\n'
           "On Error Resume Next\nd.CompareMode=1\n"
           "TracePrint Err.Number<>0", ["True"])
    expect("C22 Dictionary CompareMode 值域",
           'Set d=CreateObject("Scripting.Dictionary")\n'
           "On Error Resume Next\nd.CompareMode=9\n"
           "TracePrint Err.Number<>0", ["True"])
    expect("C23 Dictionary Remove 不存在鍵報錯",
           'Set d=CreateObject("Scripting.Dictionary")\n'
           "On Error Resume Next\nd.Remove \"x\"\n"
           "TracePrint Err.Number<>0", ["True"])
    expect("C24 RegExp SubMatches 括號寫法",
           'Set r=New RegExp\nr.Pattern="(\\d+)-(\\d+)"\n'
           'Set m=r.Execute("12-34")\nTracePrint m(0).SubMatches(1)',
           ["34"])
    expect("C25 FSO BuildPath Windows 路徑字串",
           'Set f=CreateObject("Scripting.FileSystemObject")\n'
           'TracePrint f.BuildPath("c:\\x","y.txt")', [r"c:\x\y.txt"])
    expect("C26 FSO GetParentFolderName Windows 路徑",
           'Set f=CreateObject("Scripting.FileSystemObject")\n'
           'TracePrint f.GetParentFolderName("c:\\x\\y.txt")', [r"c:\x"])
    expect("C27 全形標點正規化",
           "UserVar v=DropList{\"a\"：1|\"b\"：2}=1 \"d\"\nTracePrint v",
           ["2"])
    expect("C28 qml 算法庫函數",
           'TracePrint Lib.算法.提取字串符中所有數字("a12b3")', ["123"])
    expect("C29 qml 常用函數兩點距離",
           'Import "常用函數.qml"\nTracePrint 兩點距離(0,0,3,4)', ["5"])

    # ---- UserVar 形式（command.ini [UserVar]、範例 .Q）----
    check("C30 UserVar 運算式預設",
          parse_uservars('UserVar n=1+2 "d"')[0]["default"] == 3)
    check("C31 UserVar 字串串接預設",
          parse_uservars('UserVar s="a" & "b" "d"')[0]["default"] == "ab")
    check("C32 UserVar 冒號分隔兩句",
          len(parse_uservars('UserVar a=1 "d" : UserVar b=2 "e"')) == 2)
    expect("C33 UserVar 運算式引擎播種",
           'UserVar n=1+2 "d"\nTracePrint n', ["3"])
    check("C34 parse_key 數字鍵", parse_key("1") == 49
          and parse_key("65") == 65)

    # ---- .Q 格式保留 ----
    qs = parse_q_text("[General]\nDescription=a=b\nEnable=0\n"
                      "[Custom]\nX=1\n[Script]\nTracePrint 1\n")
    with tempfile.TemporaryDirectory() as folder:
        path = os.path.join(folder, "rt.Q")
        save_q(qs, path)
        text = open(path, "rb").read().decode("big5", "replace")
    check("C35 .Q 未知區段與 Enable=0 保留",
          "[Custom]" in text and "X=1" in text and "Enable=0" in text,
          text[:200])

    # ---- 插件 ini 參數（plugin/*.ini）----
    expect("C36 Sys.GetPath 別名",
           "TracePrint Len(Plugin.Sys.GetPath(0))>0", ["True"])
    out, actions, err = run("Call Plugin.Window.Top(0,True)\n"
                            'TracePrint "ok"')
    check("C37 Window.Top 布林參數", err is None and out == ["ok"],
          "out=%r err=%r" % (out, err))
    expect("C38 Bkgnd 句柄0 回0",
           "TracePrint Plugin.Bkgnd.LeftClick(0,10,10)", ["0"])
    out, _a, err = run("Call Plugin.Sys.SetSc(1024,768,7)")
    check("C39 Sys.SetSc 色深值域", err is not None and "色深" in err,
          str(err))
    out, actions, err = run("Call Plugin.Window.Move(0,10.6,20.4)")
    check("C40 插件座標銀行家捨入",
          ("window_move", 0, 11, 20) in actions, str(actions))

    # ---- 翻譯普通檢視文字（plugin/*.ini 模板，逐插件類別）----
    plugin_cases = [
        ("Color", 'Call Plugin.Color.ColorToRGB("0000FF",r,g,b)',
         "分解顏色"),
        ("ColorEx", "Plugin.ColorEx.Free()", "釋放屏幕截圖信息"),
        ("File", 'Plugin.File.WriteINI("s","k","v","a.ini")',
         "寫入配置文件"),
        ("Sys", "x=Plugin.Sys.GetScRX()", "獲得屏幕分辨率寬度"),
        ("Window", "Plugin.Window.Move(hwnd,10,20)", "移動窗口hwnd"),
        ("Bkgnd", "Plugin.Bkgnd.LeftClick(hwnd,10,20)", "單擊鼠標左鍵"),
        ("BkgndColor", "x=Plugin.BkgndColor.GetPixelColor(hwnd,1,2)",
         "得到窗口hwnd中坐標"),
        ("Msg", 'Call Plugin.Msg.Tips("hi")', "顯示提示信息"),
        ("Media", "Call Plugin.Media.Beep(800,100)", "蜂鳴器發音"),
        ("Encrypt", 'x=Plugin.Encrypt.MD5String("abc")', "MD5"),
        ("Console", 'Call Plugin.Console.WriteLine("hi")', "向控制台寫入"),
        ("Pic", 'Call Plugin.Pic.PrintScreen(0,0,10,10,"a.bmp")',
         "截圖保存為"),
        ("Net", "x=Plugin.Net.IsOnline()", "判斷網絡是否斷開"),
        ("Memory", "x=Plugin.Memory.Read32Bit(hwnd,&H400000)",
         "讀取32位數值"),
        ("Office", 'Call Plugin.Office.OpenXls("a.xls")', "打開Excel文檔"),
        ("Web", 'Call Plugin.Web.Go("http://example.com")', "打開網址"),
        ("GetSysInfo", "x=Plugin.GetSysInfo.GetOSType()",
         "操作系統類型"),
    ]
    for idx, (name, line, want) in enumerate(plugin_cases):
        text, _cat = translate_line(line)
        check("C41-%02d 普通檢視 %s 模板" % (idx + 1, name),
              want in text, text)
    check("C42 普通檢視 Option Compare",
          "不分大小寫" in translate_line("Option Compare Text")[0])
    check("C43 普通檢視 Static",
          "靜態變數" in translate_line("Static c")[0])
    check("C44 普通檢視 Resume Next",
          "繼續下一句" in translate_line("Resume Next")[0])

    # ---- win32 後端邊界（command.ini 次數/滾動量）----
    backend = Backend()
    backend.sim_sleep = lambda s: None
    backend.mouse_click("left", 0)
    backend.mouse_wheel(0)
    backend.key_press(65, 0)
    check("C45 後端次數0不動作", backend.actions == [],
          str(backend.actions))
    check("C46 後端超大擷取回空圖",
          backend.capture_region(0, 0, 100000, 100000) == (0, 0, b""))
    backend.mouse_down("bogus")
    check("C47 後端未知滑鼠鍵退左鍵",
          backend.actions[-1] == ("mouse_down", "left"),
          str(backend.actions))

    # ---- runner / commands ----
    check("C48 runner 中止熱鍵非數字不崩",
          qm_runner.stop_hotkey_for({}, {"StopHotkey": "abc"}) == (123, 0))
    check("C49 runner 倒數非數字不崩",
          qm_runner.countdown_next("abc") == (0, True))
    check("C50 commands 常用函數命令庫",
          len(qm_commands.builtin_lib_commands()) == 49
          and any("兩點距離" in insert
                  for _disp, insert in qm_commands.builtin_lib_commands()))

    print("=" * 40)
    print("PASS %d / FAIL %d" % (len(PASS), len(FAIL)))
    if FAIL:
        print("失敗項目：%s" % "、".join(FAIL))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
