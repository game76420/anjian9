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
MacroID=d8f90b31-4a11-4dad-b045-2882260b6b14
Description=按順序輸出數字序列號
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
// 按順序輸出數字序列號
// 用 For 迴圈依序產生編號，再用 Right 補零對齊位數，
// 例如 001、002、003……常用於批量命名或依序填表。
起始 = 1
結束 = 10
For i = 起始 To 結束
    編號 = Right("000" & i, 3)
    TracePrint "序列號：" & 編號
Next
TracePrint "也可以加上前綴，例如："
For i = 1 To 3
    TracePrint "NO-" & Right("00" & i, 2)
Next
TracePrint "序列號輸出完成"
