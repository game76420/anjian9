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
MacroID=6bbee2fd-2d66-4a1c-af00-48d22006c6cf
Description=找色演示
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
// 在全螢幕找紅色（BGR 0000FF），找到就把滑鼠移過去
FindColor 0, 0, 1920, 1080, "0000FF", intX, intY
If intX > -1 Then
    MoveTo intX, intY
    MessageBox "找到紅色，座標 " & intX & "," & intY
Else
    MessageBox "螢幕上沒有找到純紅色"
End If

