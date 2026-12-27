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
MacroID=390d7465-527d-419c-9d2b-f1c0c087df4e
Description=網絡Net插件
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
// 網絡 Net 插件示範（唯讀版）
// Plugin.Net.IsOnline 檢查目前是否連上網路；
// DialUp / HangUp 是撥號連線年代的命令。
// 本示範只查詢連線狀態，不撥號、不斷線、不連網傳輸。
If Plugin.Net.IsOnline() Then
    TracePrint "目前網路狀態：已連線"
Else
    TracePrint "目前網路狀態：未連線"
End If
TracePrint "撥號範例（已註解）：Call Plugin.Net.DialUp(""連線名稱"")"
TracePrint "斷線範例（已註解）：Call Plugin.Net.HangUp()"
