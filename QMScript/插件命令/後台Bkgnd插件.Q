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
MacroID=0bd7918d-be7e-4478-88d1-821b119483cc
Description=後台Bkgnd插件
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
// 後台 Bkgnd 插件示範（唯讀版）
// 後台插件針對指定窗口操作，窗口不必在前景。
// 本示範只做唯讀查詢：取窗口內某點顏色、在窗口內找色；
// 後台按鍵與點擊用旗標控制、預設關閉，不會送出任何動作。
窗口句柄 = Plugin.Window.Foreground()
TracePrint "前景窗口句柄：" & 窗口句柄
顏色 = Plugin.Bkgnd.GetPixelColor(窗口句柄, 10, 10)
TracePrint "窗口內座標 (10,10) 的顏色：" & 顏色
結果 = Plugin.Bkgnd.FindColor(窗口句柄, 0, 0, 200, 200, "0000FF")
TracePrint "在窗口內找紅色（0000FF）的結果：" & 結果 & "（-1|-1 表示沒找到）"
允許後台動作 = 0
If 允許後台動作 = 1 Then
    // Call Plugin.Bkgnd.KeyPress(窗口句柄, 65)
    // Call Plugin.Bkgnd.LeftClick(窗口句柄, 50, 50)
    TracePrint "已送出後台按鍵與點擊"
Else
    TracePrint "安全示範：未送出後台按鍵或點擊"
End If
