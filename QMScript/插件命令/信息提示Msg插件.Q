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
MacroID=dccc6d53-1f76-423e-b9f2-d5fcf86c5a62
Description=信息提示Msg插件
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
// 信息提示 Msg 插件示範
// Plugin.Msg.Tips 在螢幕角落顯示短暫提示；
// Plugin.Msg.ShowScrTXT 在螢幕指定區域顯示文字；
// Plugin.Msg.HideScrTXT 隱藏該文字。
// 本示範只顯示一則 Tips，螢幕文字部分用旗標控制、預設關閉。
Call Plugin.Msg.Tips("這是 Msg 插件的提示訊息")
TracePrint "已顯示 Tips 提示"
允許螢幕文字 = 0
If 允許螢幕文字 = 1 Then
    Call Plugin.Msg.ShowScrTXT(100, 100, 500, 160, "螢幕上的文字", "0000FF")
    Delay 2000
    Call Plugin.Msg.HideScrTXT()
Else
    TracePrint "螢幕文字示範未啟用（把允許螢幕文字改為 1 可顯示）"
End If
