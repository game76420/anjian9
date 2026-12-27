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
MacroID=57a502f9-fec6-4b16-aa13-79c9376c2bb8
Description=論壇發腳本的格式自動編排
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
// 論壇發腳本的格式自動編排示範
// 把腳本每一行加上行號、包上代碼標籤，貼到論壇時版面整齊。
// 本示範把編排結果輸出到日誌；複製到剪貼簿的寫法列在註解裡。
Dim 原始行(2)
原始行(0) = "TracePrint ""你好"""
原始行(1) = "Delay 500"
原始行(2) = "MessageBox ""完成"""
編排結果 = "[code]" & Chr(13) & Chr(10)
For i = 0 To UBound(原始行)
    編排結果 = 編排結果 & Right("00" & (i + 1), 2) & "  " & 原始行(i) & Chr(13) & Chr(10)
Next
編排結果 = 編排結果 & "[/code]"
TracePrint 編排結果
TracePrint "複製到剪貼簿範例（已註解）：Call Plugin.Sys.SetCLB(編排結果)"
