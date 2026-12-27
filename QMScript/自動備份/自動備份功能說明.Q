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
MacroID=a86cc9ba-52f2-483b-8fb8-958e2bea0a0f
Description=自動備份功能說明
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
// 自動備份功能說明
// 編輯器提供自動備份：修改腳本時會定期把副本存進
// 「自動備份」目錄，改壞了可以從備份還原舊版本。
// 建議：重要腳本除了自動備份，也手動複製一份到其他位置。
// 本示範只檢查備份目錄是否存在，並示範備份檔名怎麼組成。
If Plugin.File.ExistFile("自動備份") = 2 Then
    TracePrint "找到「自動備份」目錄，備份檔會放在裡面"
Else
    TracePrint "尚未找到「自動備份」目錄，第一次備份時會自動建立"
End If
備份檔名 = "腳本備份_" & Year(Now()) & Right("0" & Month(Now()), 2) & Right("0" & Day(Now()), 2) & ".Q"
TracePrint "以日期命名的備份檔範例：" & 備份檔名
TracePrint "還原方式：到自動備份目錄找到舊檔，複製回 QMScript 即可"
