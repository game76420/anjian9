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
MacroID=fcbef3ca-eeaf-4a5c-8b22-39cd8df12152
Description=調用API演示（測試）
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
// 調用 API 演示（測試，安全版）
// Declare 用來宣告 Windows 系統 DLL 裡的函數，宣告後就能
// 像一般函數一樣呼叫。格式：
// Declare Function 名稱 Lib "DLL檔名" Alias "實際函數名" (參數) As 回傳型別
// 本示範只宣告、不呼叫，避免在不熟悉參數時誤觸系統功能；
// 確認參數無誤後，把旗標改為 1 即可實際呼叫。
Declare Function GetTickCount Lib "kernel32" Alias "GetTickCount" () As Long
允許呼叫 = 0
TracePrint "已宣告 kernel32 的 GetTickCount（回傳系統開機至今的毫秒數）"
If 允許呼叫 = 1 Then
    毫秒 = GetTickCount()
    TracePrint "GetTickCount = " & 毫秒
Else
    TracePrint "安全示範：只宣告未呼叫。呼叫寫法：毫秒 = GetTickCount()"
End If
TracePrint "提醒：API 參數型別寫錯可能讓腳本出錯，先查文件再呼叫"
