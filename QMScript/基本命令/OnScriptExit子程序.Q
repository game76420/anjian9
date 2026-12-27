[General]
SyntaxVersion=2
BeginHotkey=121
BeginHotkeyMod=0
PauseHotkey=0
PauseHotkeyMod=0
StopHotkey=123
StopHotkeyMod=0
RunOnce=1
EnableWindow=
MacroID=65d64152-b4ec-4574-a8ac-3ee629e060c4
Description=OnScriptExit子程序
Enable=0
AutoRun=0
[Repeat]
Type=1
Number=1
[SetupUI]
Type=2
QUI=
[Relative]
SetupOCXFile=
[Comment]

[Script]
// OnScriptExit 子程序示範
// 腳本正常結束、被停止或發生錯誤時，引擎會呼叫名為
// OnScriptExit 的子程序，適合放收尾工作：還原滑鼠位置、
// 關閉日誌、顯示結束訊息等。
// 本示範只讀取滑鼠位置並輸出訊息，不移動滑鼠。
GetCursorPos 起始X, 起始Y
TracePrint "腳本開始，滑鼠目前在 " & 起始X & "," & 起始Y
For i = 1 To 3
    TracePrint "工作中……第 " & i & " 步"
    Delay 200
Next
TracePrint "主程序即將結束，接著會自動執行 OnScriptExit"
Sub OnScriptExit()
    TracePrint "OnScriptExit：執行收尾（例如還原滑鼠位置、關閉檔案）"
    // 真正需要還原位置時，可在這裡寫：MoveTo 起始X, 起始Y
    TracePrint "OnScriptExit：收尾完成"
End Sub
