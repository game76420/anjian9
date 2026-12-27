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
MacroID=d8d972b1-9672-44ad-a027-a3d40d839a45
Description=控制台Console插件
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
// 控制台 Console 插件說明（安全版）
// Console 插件另外開啟一個控制台視窗：
// Plugin.Console.Open 開啟、WriteLine 寫一行、
// ReadLine 等待使用者輸入一行、Close 關閉。
// ReadLine 會一直等到有人輸入為止，本示範不開啟控制台，
// 只把寫法列出來，避免腳本卡住等待輸入。
TracePrint "開啟控制台：Call Plugin.Console.Open()"
TracePrint "寫一行文字：Call Plugin.Console.WriteLine(""你好"")"
TracePrint "讀一行輸入：輸入內容 = Plugin.Console.ReadLine()"
TracePrint "關閉控制台：Call Plugin.Console.Close()"
TracePrint "安全示範：未開啟控制台。需要互動輸入時再取消註解使用"
