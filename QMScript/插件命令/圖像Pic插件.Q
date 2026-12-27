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
MacroID=7aed3328-259a-47ae-89db-10fc4f2910ef
Description=圖像Pic插件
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
// 圖像 Pic 插件示範（安全版）
// Plugin.Pic.PrintScreen 把螢幕指定區域截圖存成 BMP 檔：
// Plugin.Pic.PrintScreen(左, 上, 右, 下, 保存路徑)
// 截圖會寫入檔案，本示範預設不截圖，把旗標改為 1 才執行。
允許截圖 = 0
TracePrint "螢幕解析度 " & Plugin.Sys.GetScRX() & " x " & Plugin.Sys.GetScRY()
If 允許截圖 = 1 Then
    Call Plugin.Pic.PrintScreen(0, 0, 320, 240, "截圖範例.bmp")
    TracePrint "已截圖並保存為 截圖範例.bmp"
Else
    TracePrint "安全示範：未截圖（把允許截圖改為 1 可截取左上角 320x240）"
End If
