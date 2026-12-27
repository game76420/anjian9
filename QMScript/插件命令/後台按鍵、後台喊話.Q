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
MacroID=a67441b2-779a-4b6d-bfed-f8346005dd2c
Description=後台按鍵、後台喊話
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
// 後台按鍵、後台喊話示範（安全版）
// 後台喊話是把一串文字送到指定窗口（例如遊戲聊天框），
// 常用 Plugin.Bkgnd.SendString(句柄, 文字) 配合後台按鍵送出。
// 本示範預設不送出任何文字或按鍵，只說明流程；
// 確認目標窗口與內容無誤後，把旗標改為 1 並取消註解。
窗口句柄 = Plugin.Window.Foreground()
TracePrint "目標窗口：" & Plugin.Window.GetText(窗口句柄) & "（句柄 " & 窗口句柄 & "）"
喊話內容 = "大家好，這是後台喊話示範"
允許喊話 = 0
If 允許喊話 = 1 Then
    // Call Plugin.Bkgnd.SendString(窗口句柄, 喊話內容)
    // Call Plugin.Bkgnd.KeyPress(窗口句柄, 13)
    TracePrint "已送出喊話內容"
Else
    TracePrint "安全示範：未送出文字。預定內容是「" & 喊話內容 & "」"
End If
