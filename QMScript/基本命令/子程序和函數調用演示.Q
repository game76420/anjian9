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
MacroID=ed0de6ba-ccac-447d-be94-82db742b064c
Description=子程序和函數調用演示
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
// 子程序和函數調用演示
// Sub 子程序：做一件事，不回傳值，用 Call 呼叫（也可省略 Call）。
// Function 函數：算出一個結果並回傳，可直接放進運算式。
// 子程序裡也能再呼叫函數，層層分工。
Call 印標題("成績統計")
總分 = 相加(85, 92)
平均 = 總分 / 2
TracePrint "總分 " & 總分 & "，平均 " & 平均
TracePrint "評語：" & 評語(平均)
Sub 印標題(文字)
    TracePrint "==== " & 文字 & " ===="
End Sub
Function 相加(a, b)
    相加 = a + b
End Function
Function 評語(分數)
    If 分數 >= 90 Then
        評語 = "優秀"
    ElseIf 分數 >= 60 Then
        評語 = "及格"
    Else
        評語 = "再加油"
    End If
End Function
