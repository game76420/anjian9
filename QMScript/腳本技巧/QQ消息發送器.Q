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
MacroID=32dc5142-25de-4958-8001-f0858d1cf7b4
Description=QQ消息發送器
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
// QQ 消息發送器示範（安全版）
// 原理：找到 QQ 聊天窗口，用後台送字把訊息寫進輸入框，
// 再送出 Enter。自動發送訊息前務必確認對象與內容，
// 本示範預設不送出任何訊息，只檢查目前前景窗口。
窗口句柄 = Plugin.Window.Foreground()
TracePrint "目前前景窗口：" & Plugin.Window.GetText(窗口句柄)
訊息內容 = "你好，這是示範訊息"
允許發送 = 0
If 允許發送 = 1 Then
    // 先確認窗口句柄真的是目標聊天窗口，再取消下面註解：
    // Call Plugin.Bkgnd.SendString(窗口句柄, 訊息內容)
    // Call Plugin.Bkgnd.KeyPress(窗口句柄, 13)
    TracePrint "已送出訊息"
Else
    TracePrint "安全示範：未送出訊息。預定內容是「" & 訊息內容 & "」"
End If
