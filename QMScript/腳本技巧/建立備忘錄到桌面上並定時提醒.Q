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
MacroID=17a0aa9a-5676-4801-823b-378d6b841f02
Description=建立備忘錄到桌面上並定時提醒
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
// 建立備忘錄到桌面上並定時提醒示範（安全版）
// 概念：把提醒內容寫成文字檔放到桌面，等待指定秒數後跳出提醒。
// 本示範預設不寫檔，只示範倒數與提醒；把旗標改為 1 才寫備忘錄。
提醒內容 = "記得喝水、站起來活動一下"
提醒秒數 = 3
允許寫檔 = 0
TracePrint "備忘錄內容：" & 提醒內容
If 允許寫檔 = 1 Then
    // 寫檔範例（取消註解前請確認桌面路徑）：
    // 句柄 = Plugin.File.OpenFile("桌面路徑\備忘錄.txt")
    // Call Plugin.File.WriteLine(句柄, 提醒內容)
    // Call Plugin.File.CloseFile(句柄)
    TracePrint "已建立備忘錄檔案"
Else
    TracePrint "安全示範：未寫入任何檔案"
End If
For i = 提醒秒數 To 1 Step -1
    TracePrint i & " 秒後提醒……"
    Delay 1000
Next
MessageBox "提醒：" & 提醒內容
