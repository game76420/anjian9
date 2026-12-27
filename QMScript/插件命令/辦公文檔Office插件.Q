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
MacroID=9849c046-17b2-45bf-8a71-ce7a96ba9d55
Description=辦公文檔Office插件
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
// 辦公文檔 Office 插件說明（安全版）
// Office 插件讀寫 Excel 檔：OpenXls 開啟、ReadXls 讀格、
// WriteXls 寫格、CloseXls 關閉。
// 本示範只檢查範例檔是否存在，不開啟、不寫入任何文件；
// 實際使用時把旗標改為 1 並準備好 xls 檔。
範例檔 = "範例表格.xls"
If Plugin.File.IsFileExit(範例檔) Then
    TracePrint 範例檔 & " 存在，可以進行讀寫示範"
Else
    TracePrint 範例檔 & " 不存在，請先準備一個 xls 檔再試"
End If
允許讀寫 = 0
If 允許讀寫 = 1 Then
    // Call Plugin.Office.OpenXls(範例檔)
    // 內容 = Plugin.Office.ReadXls(1, 1, 1)
    // Call Plugin.Office.WriteXls(1, 1, 2, "寫入示範")
    // Call Plugin.Office.CloseXls()
    TracePrint "已完成 Excel 讀寫示範"
Else
    TracePrint "安全示範：未開啟任何辦公文檔"
End If
