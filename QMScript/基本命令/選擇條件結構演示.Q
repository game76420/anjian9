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
MacroID=8e25c240-ad87-4f05-9467-9e8ed077a907
Description=選擇條件結構演示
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
// 選擇條件結構演示：If / ElseIf / Else 與 Select Case
// 兩種寫法都能多路分支；Select Case 適合對同一個值做多種比對。
分數 = 85
If 分數 >= 90 Then
    TracePrint "If 判斷：優秀"
ElseIf 分數 >= 60 Then
    TracePrint "If 判斷：及格"
Else
    TracePrint "If 判斷：不及格"
End If
Select Case 分數
Case 90 To 100
    TracePrint "Select 判斷：優秀"
Case 80 To 89
    TracePrint "Select 判斷：良好"
Case 60 To 79
    TracePrint "Select 判斷：及格"
Case Else
    TracePrint "Select 判斷：不及格"
End Select
星期 = Weekday(Date)
Select Case 星期
Case 1
    TracePrint "今天是星期日"
Case 7
    TracePrint "今天是星期六"
Case Else
    TracePrint "今天是平日"
End Select
