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
MacroID=c8dd4cf4-c019-4db9-b4db-d6811d385ec8
Description=文件File插件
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
// 文件 File 插件示範（唯讀版）
// File 插件可檢查、讀寫檔案與 INI 設定檔。
// 本示範只做唯讀查詢：檔案是否存在、檔案大小、讀 INI；
// 寫入與刪除的寫法列在註解裡，不會真的更動任何檔案。
測試檔 = "不存在的範例.txt"
If Plugin.File.IsFileExit(測試檔) Then
    TracePrint 測試檔 & " 存在，大小 " & Plugin.File.GetFileLength(測試檔) & " 位元組"
Else
    TracePrint 測試檔 & " 不存在（IsFileExit 回傳 False）"
End If
設定值 = Plugin.File.ReadINI("小節名", "鍵名", "不存在的設定.ini")
TracePrint "ReadINI 讀到的值：[" & 設定值 & "]（檔案不存在時回傳空字串）"
TracePrint "寫入 INI 範例（已註解）：Call Plugin.File.WriteINI(""小節名"", ""鍵名"", ""值"", ""設定.ini"")"
TracePrint "刪除檔案範例（已註解）：Call Plugin.File.DeleteFile(""要刪除的檔案.txt"")"
