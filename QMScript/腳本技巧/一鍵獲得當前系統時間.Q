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
MacroID=d25aea8f-cd74-4b49-bf2d-0007f8f64289
Description=一鍵獲得當前系統時間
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
// 一鍵獲得當前系統時間
// Now() 回傳完整日期時間，Date() 只有日期；
// Year / Month / Day / Hour / Minute / Second 可拆出各部分，
// Weekday 回傳星期幾（1 是星期日）。
現在 = Now()
TracePrint "完整時間：" & 現在
TracePrint "日期：" & Year(現在) & "/" & Month(現在) & "/" & Day(現在)
TracePrint "時刻：" & Hour(現在) & ":" & Minute(現在) & ":" & Second(現在)
Select Case Weekday(現在)
Case 1
    TracePrint "今天是星期日"
Case 7
    TracePrint "今天是星期六"
Case Else
    TracePrint "今天是平日（星期" & (Weekday(現在) - 1) & "）"
End Select
MessageBox "現在時間：" & 現在
