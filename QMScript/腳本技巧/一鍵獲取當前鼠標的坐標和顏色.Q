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
MacroID=5f28f49b-8f11-43ca-853b-c0a3b447e077
Description=一鍵獲取當前鼠標的坐標和顏色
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
// 一鍵獲取當前鼠標的坐標和顏色
// GetCursorPos 取得滑鼠座標，GetPixelColor 取得該點顏色，
// 再用 ColorToRGB 拆出 R、G、B 分量，方便寫找色腳本時參考。
// 全程只讀取，不移動滑鼠。
GetCursorPos 滑鼠X, 滑鼠Y
顏色 = GetPixelColor(滑鼠X, 滑鼠Y)
Call Plugin.Color.ColorToRGB(顏色, 紅, 綠, 藍)
TracePrint "滑鼠座標：" & 滑鼠X & "," & 滑鼠Y
TracePrint "該點顏色（BGR）：" & 顏色
TracePrint "拆解分量：R=" & 紅 & " G=" & 綠 & " B=" & 藍
MessageBox "座標 " & 滑鼠X & "," & 滑鼠Y & "，顏色 " & 顏色
