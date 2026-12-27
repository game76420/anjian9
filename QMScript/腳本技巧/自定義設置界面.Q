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
MacroID=590c98d1-29b7-4d26-8aba-42223ef14479
Description=自定義設置界面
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
// 自定義設置界面示範
// 用 UserVar 定義設置項目，運行前會出現設置界面讓使用者填寫；
// 下拉型用 DropList，文字與數值直接給預設值。
// 進階的視覺化界面可在編輯器「界面」頁設計（QUI）。
UserVar 使用者名稱="小明" "你的名字"
UserVar 重複次數=3 "要顯示幾次"
UserVar 速度=DropList{"慢速":"1000"|"中速":"500"|"快速":"100"}=1 "顯示間隔"
TracePrint "使用者：" & 使用者名稱
For i = 1 To 重複次數
    TracePrint "第 " & i & " 次顯示，間隔 " & 速度 & " 毫秒"
    Delay Clng(速度)
Next
TracePrint "自定義設置界面示範結束"
