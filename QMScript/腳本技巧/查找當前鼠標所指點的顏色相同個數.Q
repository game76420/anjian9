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
MacroID=85961bb7-4f06-4b33-bb2c-f756c53c72d4
Description=查找當前鼠標所指點的顏色相同個數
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
// 查找當前鼠標所指點的顏色相同個數（唯讀）
// 先取得滑鼠所在點的顏色，再用 CountColor 統計周圍區域內
// 相同顏色的點數，可粗略判斷該色塊的大小。
// 全程只讀取螢幕，不移動滑鼠。
GetCursorPos 滑鼠X, 滑鼠Y
顏色 = GetPixelColor(滑鼠X, 滑鼠Y)
TracePrint "滑鼠位置 (" & 滑鼠X & "," & 滑鼠Y & ")，顏色 " & 顏色
數量 = Plugin.Color.CountColor(滑鼠X - 50, 滑鼠Y - 50, 滑鼠X + 50, 滑鼠Y + 50, 顏色, 0.9)
If 數量 < 0 Then
    TracePrint "此環境無法統計相同顏色個數（CountColor 回傳 " & 數量 & "）"
Else
    TracePrint "周圍 100x100 區域內，相同顏色的點共 " & 數量 & " 個"
End If
