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
MacroID=2a17ac3f-cd96-4ab1-b1fb-f9c6d2d941cf
Description=定義私有和全局變量演示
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
// 定義私有和全局變量演示
// DimEnv 宣告的是全局（環境）變量：所有子程序、子線程共用，
// 腳本重啟後也保留。
// 在 Sub 裡用 Dim 宣告的是私有（區域）變量：只在該子程序內有效，
// 子程序結束就消失，不會影響外面的同名變量。
DimEnv 全局計數
全局計數 = 0
Call 累加一次()
Call 累加一次()
TracePrint "全局計數 = " & 全局計數
TracePrint "子程序裡的私有變量在外面讀不到，這正是封裝的好處"
Sub 累加一次()
    Dim 私有暫存
    私有暫存 = 10
    全局計數 = 全局計數 + 1
    TracePrint "子程序內：私有暫存 = " & 私有暫存 & "，全局計數 = " & 全局計數
End Sub
