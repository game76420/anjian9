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
MacroID=cc36c6bb-8617-4804-ada4-9bdc9400da0b
Description=用戶變量演示
Enable=0
AutoRun=0
[Repeat]
Type=0
Number=1
[SetupUI]
Type=2
QUI=
[Relative]
SetupOCXFile=
[Comment]

[Script]
UserVar 次數=3 "要顯示幾次"
UserVar 速度=DropList{"慢速":"1000"|"中速":"500"|"快速":"100"}=1 "顯示間隔"
For i = 1 To 次數
    TracePrint "第 " & i & " 次，共 " & 次數 & " 次，間隔 " & 速度 & " 毫秒"
    Delay Clng(速度)
Next
MessageBox "演示結束"

