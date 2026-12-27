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
MacroID=f265c100-b02e-4dda-8736-1b9b9bef56fd
Description=內存進程Memory插件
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
// 內存進程 Memory 插件說明（安全版）
// Memory 插件可讀寫其他進程的記憶體，例如
// Plugin.Memory.Read32Bit(窗口句柄, 地址) 讀取 32 位元數值，
// 也有 Read8Bit / Read16Bit / ReadString / Find32Bit 等。
// 讀寫記憶體必須先知道正確地址，寫錯可能讓目標程式當掉，
// 所以本示範只查詢前景窗口句柄，不讀寫任何記憶體。
窗口句柄 = Plugin.Window.Foreground()
TracePrint "前景窗口句柄：" & 窗口句柄
TracePrint "窗口標題：" & Plugin.Window.GetText(窗口句柄)
TracePrint "讀取寫法範例（已註解）：數值 = Plugin.Memory.Read32Bit(窗口句柄, &H400000)"
TracePrint "安全示範：未讀寫記憶體。實作前請先確認地址與型別"
