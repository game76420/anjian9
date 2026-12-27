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
MacroID=ae1da41b-1fef-486d-a6f5-2882a673c3b6
Description=鼠標鎖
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
// 鼠標鎖示範（安全版）
// LockMouse 把滑鼠鎖定在目前位置，UnlockMouse 解除；
// 常用於防止誤碰滑鼠干擾腳本。鎖定後一定要記得解鎖，
// 並建議設定自動解鎖時間。
// 本示範預設不鎖定滑鼠，把旗標改為 1 才會鎖定 3 秒後自動解鎖。
GetCursorPos 滑鼠X, 滑鼠Y
TracePrint "滑鼠目前位置：" & 滑鼠X & "," & 滑鼠Y
允許鎖定 = 0
If 允許鎖定 = 1 Then
    LockMouse
    TracePrint "滑鼠已鎖定，3 秒後自動解鎖"
    Delay 3000
    UnlockMouse
    TracePrint "滑鼠已解鎖"
Else
    TracePrint "安全示範：未鎖定滑鼠（把允許鎖定改為 1 可體驗）"
End If
