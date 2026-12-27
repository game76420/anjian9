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
MacroID=1bd03e28-69c2-4053-804d-0860e0d4f415
Description=按下熱鍵，訪問腳本倉庫，上千腳本任您下載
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
// 按下熱鍵訪問腳本倉庫示範（安全版）
// 概念：按下啟動熱鍵後，用 RunApp 開啟瀏覽器前往腳本倉庫，
// 挑選需要的腳本下載。本示範預設不開啟瀏覽器、不連網；
// 把旗標改為 1 並換上正確網址後才會開啟。
倉庫網址 = "https://example.com"
允許開啟 = 0
TracePrint "預定開啟的腳本倉庫網址：" & 倉庫網址 & "（請換成實際網址）"
If 允許開啟 = 1 Then
    // RunApp 倉庫網址
    TracePrint "已開啟瀏覽器前往腳本倉庫"
Else
    TracePrint "安全示範：未開啟瀏覽器、未連網"
End If
TracePrint "下載腳本後，把 .Q 檔放進 QMScript 目錄即可使用"
