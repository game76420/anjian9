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
MacroID=768e682e-a13f-4af7-b874-7ff5c8075c4b
Description=重啟腳本運行演示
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
// 重啟腳本運行演示（安全版）
// RestartScript 會讓腳本從頭重新執行；DimEnv 全局變量
// 在重啟後保留，所以能用它記錄重啟次數、避免無限重啟。
// 本示範預設不重啟；把旗標改為 1 後會重啟一次就停。
DimEnv 重啟次數
允許重啟 = 0
TracePrint "目前是第 " & (重啟次數 + 1) & " 次執行"
If 允許重啟 = 1 And 重啟次數 < 1 Then
    重啟次數 = 重啟次數 + 1
    TracePrint "即將重啟腳本……"
    RestartScript
Else
    TracePrint "安全示範：未重啟（把允許重啟改為 1 可體驗重啟一次）"
End If
重啟次數 = 0
TracePrint "示範結束，重啟次數已歸零"
