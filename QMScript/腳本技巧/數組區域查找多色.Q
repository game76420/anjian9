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
MacroID=cd33adec-c323-4485-99a8-555536980821
Description=數組區域查找多色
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
// 數組區域查找多色示範（唯讀）
// 把要找的顏色放進陣列，逐一在指定區域內 FindColor，
// 找到就記錄座標。適合「出現任一種顏色就處理」的情境。
// 本示範只找色、不移動滑鼠、不點擊。
Dim 顏色表(2)
顏色表(0) = "0000FF"
顏色表(1) = "00FF00"
顏色表(2) = "FF0000"
找到數 = 0
For i = 0 To UBound(顏色表)
    FindColor 0, 0, 400, 300, 顏色表(i), intX, intY
    If intX > -1 Then
        找到數 = 找到數 + 1
        TracePrint "找到顏色 " & 顏色表(i) & "，座標 " & intX & "," & intY
    Else
        TracePrint "區域內沒有顏色 " & 顏色表(i)
    End If
Next
TracePrint "共找到 " & 找到數 & " 種顏色"
