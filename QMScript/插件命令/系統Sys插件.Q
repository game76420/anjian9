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
MacroID=95625e1e-29c7-4762-aea4-0386f26ffce2
Description=系統Sys插件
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
// 系統 Sys 插件示範（唯讀版）
// Sys 插件查詢系統資訊：螢幕解析度、色彩深度、時間、
// 目錄與剪貼簿。本示範只讀取，不改設定、不動剪貼簿內容。
TracePrint "螢幕解析度：" & Plugin.Sys.GetScRX() & " x " & Plugin.Sys.GetScRY()
TracePrint "色彩深度：" & Plugin.Sys.GetScDep() & " 位元"
TracePrint "目前日期時間：" & Plugin.Sys.GetDateTime()
TracePrint "系統目錄查詢結果：" & Plugin.Sys.GetDir(0)
TracePrint "剪貼簿目前內容：" & Plugin.Sys.GetCLB()
TracePrint "寫入剪貼簿範例（已註解）：Call Plugin.Sys.SetCLB(""要複製的文字"")"
TracePrint "關機類命令（ExitOS）風險高，本示範不提供啟用方式"
