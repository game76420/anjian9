[General]
SyntaxVersion=2
BeginHotkey=122
BeginHotkeyMod=0
PauseHotkey=0
PauseHotkeyMod=0
StopHotkey=123
StopHotkeyMod=0
RunOnce=1
EnableWindow=
MacroID=fffaf698-86dc-4260-8fae-64223e478e9b
Description=多線程測試(升級版)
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
// 多線程測試（升級版）：同時啟動兩個子線程
// 兩個線程各做各的，主線程等兩邊都完成才結束。
// 等待迴圈設了上限次數，避免子線程異常時無限等待。
DimEnv 完成數
完成數 = 0
線程甲 = BeginThread(工作甲)
線程乙 = BeginThread(工作乙)
等待次數 = 0
While 完成數 < 2 And 等待次數 < 50
    Delay 100
    等待次數 = 等待次數 + 1
Wend
TracePrint "兩個子線程都完成了，完成數 = " & 完成數
Sub 工作甲()
    For i = 1 To 3
        TracePrint "甲：第 " & i & " 步"
        Delay 120
    Next
    完成數 = 完成數 + 1
End Sub
Sub 工作乙()
    For i = 1 To 2
        TracePrint "乙：第 " & i & " 步"
        Delay 180
    Next
    完成數 = 完成數 + 1
End Sub
