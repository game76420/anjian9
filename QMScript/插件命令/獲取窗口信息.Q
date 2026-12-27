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
MacroID=48fcd50e-e65f-4821-b126-82d1a2d0981a
Description=獲取窗口信息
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
// 獲取窗口信息示範（唯讀）
// 先取得前景窗口句柄，再查詢它的標題、類名、執行檔路徑
// 與範圍，全程只讀取、不改變窗口狀態。
窗口句柄 = Plugin.Window.Foreground()
TracePrint "前景窗口句柄：" & 窗口句柄
TracePrint "窗口標題：" & Plugin.Window.GetText(窗口句柄)
TracePrint "窗口類名：" & Plugin.Window.GetClass(窗口句柄)
TracePrint "執行檔路徑：" & Plugin.Window.GetExePath(窗口句柄)
TracePrint "窗口範圍（左|上|右|下）：" & Plugin.Window.GetWindowRect(窗口句柄)
TracePrint "客戶區範圍（左|上|右|下）：" & Plugin.Window.GetClientRect(窗口句柄)
If Plugin.Window.IsWindow(窗口句柄) = 1 Then
    TracePrint "IsWindow 確認：這是一個有效的窗口"
End If
