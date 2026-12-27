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
MacroID=f2749de2-7f4b-48de-a464-ef2d4b1632c1
Description=顏色Color插件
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
// 顏色 Color 插件示範（唯讀）
// 顏色以 BGR 十六進位字串表示，例如 "0000FF" 是紅色。
// ColorToRGB 把顏色拆成 R、G、B 三個分量；
// GetRGB 反過來把分量合成顏色；FindMutiColor 多點找色，
// 結果是 "X|Y" 字串，找不到時是 "-1|-1"。
Call Plugin.Color.ColorToRGB("0000FF", 紅, 綠, 藍)
TracePrint "0000FF 拆解：R=" & 紅 & " G=" & 綠 & " B=" & 藍
合成 = Plugin.Color.GetRGB(255, 0, 0)
TracePrint "GetRGB(255, 0, 0) 合成：" & 合成
GetCursorPos 滑鼠X, 滑鼠Y
TracePrint "滑鼠位置 (" & 滑鼠X & "," & 滑鼠Y & ") 的顏色：" & Plugin.Color.GetPixelColor(滑鼠X, 滑鼠Y)
結果 = Plugin.Color.FindMutiColor(0, 0, 200, 200, "0000FF", "0|0|0000FF", 0.9)
TracePrint "多點找色結果：" & 結果 & "（-1|-1 表示沒找到）"
