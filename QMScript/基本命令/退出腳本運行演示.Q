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
MacroID=28a5273b-2b1d-4c07-a88b-4dce34e17f43
Description=退出腳本運行演示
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
// 退出腳本運行演示
// ExitScript：立刻結束整個腳本，後面的程式碼不會再執行。
// EndScript 用途相近；若只想跳出子程序，用 Exit Sub；
// 只想跳出迴圈，用 Exit For / Exit Do。
For i = 3 To 1 Step -1
    TracePrint "倒數 " & i & " 秒後退出……"
    Delay 300
Next
TracePrint "現在執行 ExitScript，腳本結束"
ExitScript
TracePrint "這一行永遠不會被執行到"
