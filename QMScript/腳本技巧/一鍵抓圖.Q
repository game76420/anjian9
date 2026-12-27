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
MacroID=aa3b15f2-5b03-4e43-851d-05bc824a84a5
Description=一鍵抓圖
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
// 一鍵抓圖示範（安全版）
// 按下熱鍵就把螢幕截圖存檔，常用 Plugin.Pic.PrintScreen。
// 截圖會寫入檔案，本示範預設不截圖；把旗標改為 1 後，
// 會把全螢幕截圖存成以時間命名的 BMP 檔。
允許截圖 = 0
寬 = Plugin.Sys.GetScRX()
高 = Plugin.Sys.GetScRY()
檔名 = "截圖_" & Year(Now()) & Month(Now()) & Day(Now()) & "_" & Hour(Now()) & Minute(Now()) & Second(Now()) & ".bmp"
TracePrint "螢幕大小 " & 寬 & " x " & 高 & "，預定檔名 " & 檔名
If 允許截圖 = 1 Then
    Call Plugin.Pic.PrintScreen(0, 0, 寬, 高, 檔名)
    TracePrint "已截圖並保存為 " & 檔名
Else
    TracePrint "安全示範：未截圖（把允許截圖改為 1 即可一鍵抓圖）"
End If
