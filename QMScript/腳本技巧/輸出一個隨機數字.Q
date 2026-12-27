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
MacroID=651f2fc8-8a5a-4ef1-9f3c-cacc7f07465f
Description=輸出一個隨機數字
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
// 輸出一個隨機數字
// Randomize 用目前時間做種子，Rnd() 回傳 0 到 1 之間的小數；
// Int(Rnd() * 範圍) + 起始值 就能得到指定範圍的整數。
Randomize
隨機數 = Int(Rnd() * 100) + 1
TracePrint "1 到 100 的隨機數字：" & 隨機數
TracePrint "再產生 5 個 1 到 6 的骰子點數："
For i = 1 To 5
    TracePrint "第 " & i & " 顆骰子：" & (Int(Rnd() * 6) + 1)
Next
