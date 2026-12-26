# -*- coding: utf-8 -*-
"""Step14 工人E：範例腳本逐個行為核對修正測試。

證據：evidence/original/QuickMacroPortable/QMScript/**/*.Q（66 支範例）
以 Mock backend 實跑後，針對 qm_engine.py / qm_runner.py 的修正逐項驗證。
執行：python3 test_audit14E.py
"""
import os
import sys
import tempfile
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from test_engine import FakeBackend, run_code
from qm_engine import QMEngine, QMError

PASS = 0
FAIL = 0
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


def expect(name, code, exp, **kw):
    traces, _msgs, _be = run_code(code, **kw)
    check(name, traces == exp, str(traces))


def main():
    tmp = tempfile.mkdtemp(prefix="qm14e_")

    # 1. OnScriptExit 執行期錯誤也觸發（OnScriptExit子程序.Q:11-14）
    traces = []
    eng = QMEngine(FakeBackend(), trace=traces.append,
                   msgbox=lambda *a: 1)
    try:
        eng.run('TracePrint "main"\nTracePrint 1/0\n'
                'Sub OnScriptExit()\nTracePrint "exit"\nEnd Sub',
                base_dir=tmp)
        check("E01 OnScriptExit錯誤觸發", False, "未拋錯")
    except QMError:
        check("E01 OnScriptExit錯誤觸發", traces == ["main", "exit"],
              str(traces))

    # 2. EndScript/ExitScript exit_requested（QQ消息發送器.Q:27、退出演示.Q:5）
    for label, code in (("EndScript", "EndScript"),
                        ("ExitScript", "ExitScript")):
        eng = QMEngine(FakeBackend(), trace=lambda t: None)
        eng.run(code, base_dir=tmp)
        check("E02 %s exit_requested" % label, eng.exit_requested is True)
    eng = QMEngine(FakeBackend(), trace=lambda t: None)
    eng.run('TracePrint "normal"', base_dir=tmp)
    check("E02 正常結束不設旗標", eng.exit_requested is False)
    # 子執行緒 ExitScript 不設旗標（多線程測試.Q:41）
    eng = QMEngine(FakeBackend(), trace=lambda t: None)
    eng.run("BeginThread t\nDelay 100\nSub t()\nExitScript\nEnd Sub",
            base_dir=tmp)
    check("E02 子執行緒ExitScript不設旗標", eng.exit_requested is False)
    # 子執行緒 EndScript 結束整支
    traces = []
    eng = QMEngine(FakeBackend(), trace=traces.append)
    eng.run("BeginThread t\nDo\nDelay 10\nLoop\n"
            "Sub t()\nDelay 30\nEndScript\nEnd Sub", base_dir=tmp)
    check("E02 子執行緒EndScript停整支", eng.exit_requested is True)

    # 3. runner：log/trace 不重複＋exit_requested 停 Repeat
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "qm_runner.py"), encoding="utf-8") as fh:
        runner_src = fh.read()
    check("E03 runner不重複TracePrint",
          "log=self.bridge.trace" not in runner_src)
    check("E03 runner EndScript停Repeat",
          "exit_requested" in runner_src)
    # 引擎層 log==trace 同 callback 只送一次
    seen = []
    eng = QMEngine(FakeBackend(), trace=seen.append, log=seen.append)
    eng.run('TracePrint "once"', base_dir=tmp)
    check("E03 引擎log==trace去重", seen == ["once"], str(seen))

    # 4. FSO Windows 路徑正規化（建立備忘錄.Q:4-9）
    expect("E04 FSO反斜線路徑",
           'set fso=CreateObject("Scripting.FileSystemObject")\n'
           'set f=fso.CreateTextFile("%s\\\\sub\\\\a.txt")\n'
           'f.WriteLine "hi"\nf.Close\n'
           'TracePrint fso.FileExists("%s/sub/a.txt")' % (tmp, tmp),
           ["True"], base_dir=tmp)
    # 5. FSO 磁碟機路徑映射 base/C（全面測試.Q:89 c:\sys.txt）
    expect("E05 FSO磁碟機映射",
           'set fso=CreateObject("Scripting.FileSystemObject")\n'
           'set f=fso.CreateTextFile("c:\\\\sys.txt")\n'
           'f.WriteLine "data"\nf.Close\n'
           'set g=fso.OpenTextFile("c:\\\\sys.txt",1)\n'
           'TracePrint g.ReadLine',
           ["data"], base_dir=tmp)
    check("E05 映射檔位置", os.path.isfile(os.path.join(tmp, "C", "sys.txt")))

    # 6. TextStream 增量寫入效能（查找相同顏色.Q:62-65 寫 7931 行）
    t0 = time.time()
    expect("E06 WriteLine大量增量",
           'set fso=CreateObject("Scripting.FileSystemObject")\n'
           'set f=fso.CreateTextFile("%s/big.txt")\n'
           'For i=1 To 8000\nf.WriteLine i&",123"\nNext\nf.Close\n'
           'TracePrint "done"' % tmp,
           ["done"], base_dir=tmp)
    check("E06 WriteLine效能", time.time() - t0 < 2.0,
          "%.2fs" % (time.time() - t0))
    # 7. CreateTextFile 立即建檔
    expect("E07 CreateTextFile立即建檔",
           'set fso=CreateObject("Scripting.FileSystemObject")\n'
           'set f=fso.CreateTextFile("%s/c.txt")\n'
           'TracePrint fso.FileExists("%s/c.txt")\nf.Close' % (tmp, tmp),
           ["True"], base_dir=tmp)
    # 8. OpenTextFile create=True 先建檔（論壇格式.Q:55）
    expect("E08 OpenTextFile create",
           'set fso=CreateObject("Scripting.FileSystemObject")\n'
           'set f=fso.OpenTextFile("%s/new.txt",1,True)\n'
           'TracePrint f.AtEndOfStream\nf.Close' % tmp,
           ["True"], base_dir=tmp)
    # 9. ReadLine 讀過結尾報錯 62（查找相同顏色.Q:40 AtEndOfStream 守衛）
    try:
        run_code('set fso=CreateObject("Scripting.FileSystemObject")\n'
                 'set f=fso.CreateTextFile("%s/e.txt")\n'
                 'f.WriteLine "one"\nf.Close\n'
                 'set g=fso.OpenTextFile("%s/e.txt",1)\n'
                 'TracePrint g.ReadLine\nTracePrint g.ReadLine' % (tmp, tmp),
                 base_dir=tmp)
        check("E09 ReadLine結尾報錯", False, "未拋錯")
    except QMError as e:
        check("E09 ReadLine結尾報錯", e.err_number == 62, str(e))

    # 10. TypeName 原版型別名（全面測試.Q:508）
    expect("E10 TypeName物件",
           'set f=CreateObject("Scripting.FileSystemObject")\n'
           'set d=CreateObject("Scripting.Dictionary")\n'
           'set s=CreateObject("WScript.Shell")\n'
           'TracePrint TypeName(f)&"/"&TypeName(d)&"/"&TypeName(s)',
           ["FileSystemObject/Dictionary/WshShell"], base_dir=tmp)
    # 11. Excel.Application 降級（全面測試.Q:507）
    traces, _m, _b = run_code(
        'set o=CreateObject("Excel.Application")\n'
        'TracePrint TypeName(o)\no.Visible=True\n'
        'TracePrint o.Visible\no.Quit', base_dir=tmp)
    check("E11 Excel降級物件", traces[-2:] == ["Application", "True"],
          str(traces))
    # 12. UserAccounts.CommonDialog 降級（論壇格式.Q:20-29）
    traces, _m, _b = run_code(
        'set d=CreateObject("UserAccounts.CommonDialog")\n'
        'd.Filter="腳本文件|*.txt"\nd.InitialDir="c:\\\\"\n'
        'TracePrint d.ShowOpen&"/"&d.Filter', base_dir=tmp)
    check("E12 CommonDialog降級", traces[-1] == "0/腳本文件|*.txt",
          str(traces))
    # 13. WMI GetObject 降級（全面測試.Q:109/164-169）
    traces, _m, _b = run_code(
        'Set w=GetObject("WinMgmts:")\n'
        'Set objs=w.InstancesOf("Win32_Process")\n'
        'For Each o In objs\nTracePrint o.Description\nNext\n'
        'Set svc=GetObject("winmgmts:\\\\." & "\\root\\cimv2")\n'
        'Set col=svc.ExecQuery("select * from win32_processor")\n'
        'TracePrint col.Count&"/done"', base_dir=tmp)
    check("E13 WMI降級空集合", traces[-1] == "0/done", str(traces))

    # 13b. member 參數只求值一次（Trim(f.ReadLine) 不可吃兩行）
    expect("E13b Trim(ReadLine)只讀一行",
           'set fso=CreateObject("Scripting.FileSystemObject")\n'
           'set f=fso.CreateTextFile("%s/t.txt")\n'
           'f.WriteLine " one "\nf.WriteLine "two"\nf.Close\n'
           'set g=fso.OpenTextFile("%s/t.txt",1)\n'
           'TracePrint Trim(g.ReadLine)&"/"&g.ReadLine' % (tmp, tmp),
           ["one/two"], base_dir=tmp)

    # 14. WshShell.Run cmd 翻譯（全面測試.Q:88）
    expect("E14 Shell Run cmd轉向",
           'set ws=createobject("wscript.shell")\n'
           'ws.run"cmd /c echo hello>>c:\\\\out.txt",0,true\n'
           'set fso=CreateObject("Scripting.FileSystemObject")\n'
           'set f=fso.OpenTextFile("c:\\\\out.txt",1)\n'
           'TracePrint Trim(f.ReadLine)',
           ["hello"], base_dir=tmp)
    # 15. WshShell.Run 未等待回傳 0（全面測試.Q:107）
    expect("E15 Shell Run未等待回0",
           'set ws=CreateObject("WScript.Shell")\n'
           'TracePrint ws.Run("notepad.exe",0)',
           ["0"], base_dir=tmp)
    # 16. Popup 逾時回 -1（獲取窗口信息.Q:13）
    eng = QMEngine(FakeBackend(), trace=lambda t: None,
                   msgbox=lambda *a: (time.sleep(2), 1)[1])
    traces = []
    eng.trace = traces.append
    t0 = time.time()
    eng.run('set ws=CreateObject("WScript.Shell")\n'
            'x=ws.Popup("hi",0.2,"title",0)\nTracePrint x', base_dir=tmp)
    check("E16 Popup逾時回-1",
          traces == ["-1"] and time.time() - t0 < 1.5, str(traces))

    # 17. 無 Call 陳述式呼叫括號第一參數（全面測試.Q:105）
    expect("E17 陳述式呼叫括號參數",
           'set ws=CreateObject("WScript.Shell")\n'
           'ws.run ("cmd /c echo ok"),0,True\nTracePrint "done"',
           ["done"], base_dir=tmp)

    # 18. Declare 模擬 GetForegroundWindow/GetWindowText/GetWindow
    #     （調用API演示.Q:9-11,50-57）
    expect("E18 Declare窗口API模擬",
           'Declare Function GetForegroundWindow Lib "user32" () As Long\n'
           'Private Declare Function GetWindowText Lib "user32" '
           'Alias "GetWindowTextA" (ByVal hwnd As Long, '
           'ByVal lpString As String, ByVal cch As Long) As Long\n'
           'Public Declare Function GetNextWindow Lib "user32" '
           'Alias "GetWindow" (ByVal hwnd As Long, '
           'ByVal wFlag As Long) As Long\n'
           'hwd=GetForegroundWindow()\n'
           '標題=Space(255)\n'
           '長度=GetWindowText(hwd,標題,255)\n'
           'TracePrint hwd&":"&Left(標題,長度)\n'
           'TracePrint GetNextWindow(hwd,2)',
           ["999:假視窗", "0"], base_dir=tmp)
    # 19. Declare Sleep/GetTickCount/MessageBox/URLDownloadToFile
    traces, msgs, _b = run_code(
        'Declare Sub Sleep Lib "kernel32" (ByVal dw As Long)\n'
        'Declare Function GetTickCount Lib "kernel32" () As Long\n'
        'Private Declare Function URLDownloadToFile Lib "urlmon" '
        'Alias "URLDownloadToFileA" (ByVal pCaller As Long, '
        'ByVal szURL As String, ByVal szFileName As String, '
        'ByVal dwReserved As Long, ByVal lpfnCB As Long) As Long\n'
        'Sleep 1\n'
        'TracePrint GetTickCount()>0\n'
        '判斷=URLDownloadToFile(0,"http://x/y.gif","c:\\\\logo.gif",0,0)\n'
        'TracePrint 判斷<>0', base_dir=tmp)
    check("E19 Declare其他API模擬",
          [t for t in traces if t == "True"] == ["True", "True"],
          str(traces))
    # 20. Declare ByVal String 緩衝區寫回（ctypes 路徑，原始碼守衛）
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "qm_engine.py"), encoding="utf-8") as fh:
        engine_src = fh.read()
    check("E20 Declare ByVal String寫回",
          "create_string_buffer" in engine_src
          and "ByVal String 傳的是字串緩衝區" in engine_src)

    # 21. LogStart Windows 路徑＋建目錄（日誌演示.Q:2）
    expect("E21 LogStart路徑",
           'LogStart "C:\\\\a.log"\nTracePrint "hello"\nLogStop\n'
           'TracePrint "after"',
           ["hello", "after"], base_dir=tmp)
    log_path = os.path.join(tmp, "C", "a.log")
    check("E21 日誌檔位置與內容",
          os.path.isfile(log_path)
          and "hello" in open(log_path, encoding="utf-8").read()
          and "after" not in open(log_path, encoding="utf-8").read())
    # 22. PutAttachment 路徑正規化＋DLL 登記（VB插件測試.Q:1-4）
    att_dir = tempfile.mkdtemp(prefix="qm14e_att_")
    traces, _m, _b = run_code(
        'PutAttachment ".\\plugin","*.*"\nTracePrint "ok"',
        base_dir=att_dir,
        attachments={"QMVBPlugin.dll": b"MZ", "a.txt": b"hi"})
    check("E22 PutAttachment路徑",
          os.path.isfile(os.path.join(att_dir, "plugin", "QMVBPlugin.dll"))
          and traces == ["ok"], str(traces))
    # 23. FindPic 缺檔回 -1,-1（全面測試.Q:575-580）
    traces, _m, _b = run_code(
        'FindPic 0,0,10,10,"nope.bmp",0.9,x,y\nTracePrint x&","&y\n'
        'FindPic 0,0,10,10,"Attachment:\\\\nope.bmp",0.9,x,y\n'
        'TracePrint x&","&y', base_dir=tmp)
    check("E23 FindPic缺檔回-1",
          [t for t in traces if t == "-1,-1"] == ["-1,-1", "-1,-1"],
          str(traces))

    # 24. FindCenterColor/FindColorEx 效能與正確性
    #     （數組區域查找多色.Q:14、區域模糊找色.Q:1）
    be = FakeBackend()
    be.fake_pixels[(512, 384)] = (255, 255, 255)
    t0 = time.time()
    traces, _m, _b = run_code(
        'FindCenterColor 0,0,1023,767,"FFFFFF",x,y\n'
        'TracePrint x&","&y\n'
        'FindCenterColor 0,0,1023,767,"00FFFF",x,y\n'
        'TracePrint x&","&y\n'
        'FindColorEx 0,0,1023,767,"FFFFFF",1,0.8,x,y\n'
        'TracePrint x&","&y',
        backend=be, base_dir=tmp)
    check("E24 中心/模糊找色正確",
          traces == ["512,384", "-1,-1", "512,384"], str(traces))
    check("E24 中心/模糊找色效能", time.time() - t0 < 2.0,
          "%.2fs" % (time.time() - t0))
    # 25. FindColorEx 方向模式（全面測試.Q:553-572 mode 0/1/2）
    be = FakeBackend()
    be.fake_pixels[(5, 5)] = (255, 255, 255)
    be.fake_pixels[(90, 90)] = (255, 255, 255)
    expect("E25 FindColorEx方向",
           'FindColorEx 0,0,100,100,"FFFFFF",0,1,x,y\n'
           'TracePrint x&","&y\n'
           'FindColorEx 0,0,100,100,"FFFFFF",2,1,x,y\n'
           'TracePrint x&","&y',
           ["5,5", "90,90"], backend=be, base_dir=tmp)

    # 26. WaitKey/WaitClick 可停止（網游帳號輸入器.Q:18）
    class BlockBackend(FakeBackend):
        def wait_key(self):
            time.sleep(30)
            return 13

        def wait_click(self):
            time.sleep(30)
            return 32769
    for label, code in (("WaitKey", "x=WaitKey()"),
                        ("WaitClick", "x=WaitClick()")):
        eng = QMEngine(BlockBackend(), trace=lambda t: None)
        th = threading.Thread(target=lambda: eng.run(code, base_dir=tmp),
                              daemon=True)
        th.start()
        time.sleep(0.3)
        eng.stop()
        th.join(2)
        check("E26 %s可停止" % label, not th.is_alive())

    # 27. 座標/索引銀行家捨入（OnScriptExit.Q:5-6 sin 座標）
    _t, _m, be = run_code("MoveTo 1.6,2.5\nMoveTo -1.6,-2.5", base_dir=tmp)
    check("E27 MoveTo捨入",
          be.actions == [("move", 2, 2), ("move", -2, -2)], str(be.actions))
    expect("E27 陣列索引捨入",
           "Dim a(5)\na(1)=10:a(2)=20\nTracePrint a(1.6)&\",\"&a(2.5)",
           ["20,20"], base_dir=tmp)

    # 28. 範例子集實跑（證據存在時）：調用API/論壇/數組多色/日誌
    evidence = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "..", "evidence", "original",
                            "QuickMacroPortable", "QMScript")
    if os.path.isdir(evidence):
        from qm_script import load_q
        orig_delay = QMEngine._delay
        QMEngine._delay = lambda self, ms, line=0: orig_delay(
            self, min(float(ms or 0), 5), line)
        try:
            cases = [
                ("基本命令/調用API演示（測試）.Q", "找到的窗口，它是："),
                ("腳本技巧/論壇發腳本的格式自動編排.Q", None),
                ("腳本技巧/數組區域查找多色.Q", "找到顏色Cor(1)"),
                ("基本命令/日誌信息記錄演示.Q", "日誌記錄完成"),
            ]
            for rel, needle in cases:
                path = os.path.join(evidence, rel)
                qs = load_q(path)
                msgs = []
                eng = QMEngine(FakeBackend(), trace=lambda t: None,
                               msgbox=lambda t, ti, b: msgs.append(t) or 1,
                               inputbox=lambda p, t, d: d or "123")
                try:
                    eng.run(qs.script, filename=path,
                            attachments=qs.attachments, base_dir=tmp)
                    ok = needle is None or any(needle in m for m in msgs)
                    check("E28 範例 %s" % rel, ok, str(msgs[-2:]))
                except BaseException as e:
                    check("E28 範例 %s" % rel, False, repr(e))
        finally:
            QMEngine._delay = orig_delay
    else:
        print("SKIP E28 範例子集（無證據目錄）")

    print("=" * 40)
    print("PASS %d / FAIL %d" % (PASS, FAIL))
    if FAILURES:
        print("失敗項目：%s" % "、".join(FAILURES))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
