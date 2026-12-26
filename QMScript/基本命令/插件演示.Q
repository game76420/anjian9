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
MacroID=16ab03c5-1900-48f1-a8df-88c82f2eb2d9
Description=插件演示
Enable=0
AutoRun=0
[Repeat]
Type=0
Number=1
[SetupUI]
Type=2
QUI=
[Relative]
SetupOCXFile=
[Comment]

[Script]
// 系統插件：取得螢幕解析度與剪貼簿
寬 = Plugin.Sys.GetScRX()
高 = Plugin.Sys.GetScRY()
MessageBox "螢幕解析度：" & 寬 & " x " & 高
Call Plugin.Sys.SetCLB("按鍵精靈9 Python復刻版")
MessageBox "剪貼簿內容：" & Plugin.Sys.GetCLB()
MessageBox "MD5：" & Plugin.Encrypt.Md5String("anjian")

