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
MacroID=5f3cab3d-8116-4f30-a7f3-40ec8aafa066
Description=網頁Web插件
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
// 網頁 Web 插件說明（安全版）
// Web 插件要先 Bind 綁定瀏覽器進程，之後才能 Go 開啟網址、
// Refresh 刷新、GetTitle 取得標題、HtmlClick 點擊網頁元素等。
// 本示範不綁定瀏覽器、不開啟任何網頁，只列出常用寫法；
// 實際使用前請先確認瀏覽器與插件版本相容。
TracePrint "綁定瀏覽器：進程ID = Plugin.Web.Bind(""瀏覽器進程名"")"
TracePrint "開啟網址：Call Plugin.Web.Go(""https://example.com"")"
TracePrint "取得標題：標題 = Plugin.Web.GetTitle()"
TracePrint "刷新頁面：Call Plugin.Web.Refresh(0)"
TracePrint "安全示範：未連網、未操作瀏覽器"
