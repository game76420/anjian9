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
MacroID=aa672b24-c763-479c-b7a9-fa7d8c7969ad
Description=循環與條件演示
Enable=0
AutoRun=0
[Repeat]
Type=0
Number=1
[SetupUI]
Type=2
QUI=
[Relative]
SetupOCXFile=
[Comment]

[Script]
For i = 1 To 5
    If i Mod 2 = 0 Then
        TracePrint "偶數：" & i
    Else
        TracePrint "奇數：" & i
    End If
Next
Select Case Weekday(Date)
Case 1
    MessageBox "今天是星期日"
Case 7
    MessageBox "今天是星期六"
Case Else
    MessageBox "今天是平日"
End Select

