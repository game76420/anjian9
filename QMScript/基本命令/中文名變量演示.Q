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
MacroID=8f1bfdf1-c393-49a8-90a5-01e77c5edf27
Description=中文名變量演示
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
// 中文名變量演示
// 按鍵精靈的變量、子程序、函數都可以用中文命名，
// 讀起來更直觀；注意名稱中不能有空格與運算符號。
Dim 單價, 數量, 總金額
單價 = 120
數量 = 3
總金額 = 計算總額(單價, 數量)
TracePrint "單價 " & 單價 & " 元，數量 " & 數量 & "，總金額 " & 總金額 & " 元"
Call 顯示結語("中文變量")
Function 計算總額(價格, 件數)
    計算總額 = 價格 * 件數
End Function
Sub 顯示結語(主題)
    TracePrint 主題 & "演示結束"
End Sub
