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
MacroID=25f1f114-8cc4-4293-aa9e-04375645f180
Description=鼠標形狀比較功能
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
// 鼠標形狀比較功能示範
// GetCursorShape 取得目前滑鼠游標形狀代碼；把先前記錄的
// 代碼拿來比較，就能判斷游標是否變成等待、連結等狀態，
// 常用來等待程式忙碌結束。本示範只讀取、不移動滑鼠。
形狀1 = GetCursorShape(0)
TracePrint "第一次讀到的游標形狀代碼：" & 形狀1
Delay 500
形狀2 = GetCursorShape(0)
TracePrint "第二次讀到的游標形狀代碼：" & 形狀2
If 形狀1 = 形狀2 Then
    TracePrint "兩次形狀相同，游標狀態沒有變化"
Else
    TracePrint "游標形狀已改變，程式狀態可能不同了"
End If
TracePrint "實務用法：迴圈讀取直到形狀變回箭頭，再進行下一步"
