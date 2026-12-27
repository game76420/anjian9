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
MacroID=8f4fc150-b19f-49f7-b8a3-2f821a1af52d
Description=窗口Window插件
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
// 窗口 Window 插件示範（唯讀版）
// Window 插件可依類名或標題查找窗口，也能啟動、移動、
// 關閉窗口。本示範只查找與查詢，不改變任何窗口狀態。
句柄 = Plugin.Window.Find(0, "未命名 - 記事本")
If 句柄 > 0 Then
    TracePrint "找到記事本窗口，句柄 " & 句柄
Else
    TracePrint "沒有找到標題為「未命名 - 記事本」的窗口"
End If
清單 = Plugin.Window.Search("記事本")
TracePrint "標題含「記事本」的窗口句柄清單：" & 清單
前景 = Plugin.Window.Foreground()
TracePrint "目前前景窗口：" & Plugin.Window.GetText(前景)
TracePrint "啟動窗口範例（已註解）：Call Plugin.Window.Active(句柄)"
TracePrint "關閉窗口範例（已註解）：Call Plugin.Window.Close(句柄)"
