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
MacroID=8ec63d40-77f5-4e1e-967c-e87f6f88339c
Description=下拉型用戶自定義變量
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
// 下拉型用戶自定義變量示範
// UserVar 配合 DropList，運行前會在設置界面出現下拉選單，
// 使用者選好後，腳本拿到的就是選項對應的值（冒號後面的內容）。
// 格式：UserVar 名稱=DropList{"顯示文字":"值"|...}=預設索引 "說明"
UserVar 間隔=DropList{"慢速":"1000"|"中速":"500"|"快速":"100"}=1 "每步間隔（毫秒）"
UserVar 次數=3 "要執行幾次"
TracePrint "你選擇的間隔是 " & 間隔 & " 毫秒，共執行 " & 次數 & " 次"
For i = 1 To 次數
    TracePrint "第 " & i & " 次"
    Delay Clng(間隔)
Next
TracePrint "下拉型變量示範結束"
