[General]
SyntaxVersion=2
BeginHotkey=49
BeginHotkeyMod=2
PauseHotkey=0
PauseHotkeyMod=0
StopHotkey=123
StopHotkeyMod=0
RunOnce=1
EnableWindow=
MacroID=ecb675c4-94af-4eeb-9ce9-52253d1fc8bc
Description=多種循環體演示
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
// 多種循環體演示：For / While / Do...Loop / For Each
// 四種寫法都能重複執行，差別在判斷時機與適用情境。
TracePrint "--- For：次數已知時最方便 ---"
For i = 1 To 3
    TracePrint "For 第 " & i & " 次"
Next
TracePrint "--- While：條件成立才繼續（先判斷）---"
i = 1
While i <= 3
    TracePrint "While 第 " & i & " 次"
    i = i + 1
Wend
TracePrint "--- Do...Loop While：先做一次再判斷 ---"
i = 1
Do
    TracePrint "Do 第 " & i & " 次"
    i = i + 1
Loop While i <= 3
TracePrint "--- For Each：逐一取出陣列元素 ---"
For Each 水果 In Array("蘋果", "香蕉", "橘子")
    TracePrint "水果：" & 水果
Next
TracePrint "多種循環體演示結束"
