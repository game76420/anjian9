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
MacroID=4497b226-58a9-4b13-9309-54b52c310c2f
Description=自動刷網頁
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
// 自動刷網頁示範（安全版）
// 概念：間隔一段時間刷新一次頁面，重複指定次數後停止。
// 頻繁刷新可能造成網站負擔，本示範預設不真的刷新，
// 只示範次數與間隔的控制流程；次數有上限，不會無限迴圈。
刷新次數 = 3
間隔毫秒 = 5000
允許刷新 = 0
For i = 1 To 刷新次數
    If 允許刷新 = 1 Then
        // KeyPress 116, 1
        TracePrint "第 " & i & " 次刷新（已送出 F5）"
    Else
        TracePrint "第 " & i & " 次刷新（安全示範，未真的刷新）"
    End If
    If i < 刷新次數 Then
        Delay 間隔毫秒
    End If
Next
TracePrint "自動刷網頁示範結束，共 " & 刷新次數 & " 次"
