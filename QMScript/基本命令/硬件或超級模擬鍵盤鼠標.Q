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
MacroID=e84c7ec5-de87-49f9-be5f-8e9161ba3291
Description=硬件或超級模擬鍵盤鼠標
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
// 硬件或超級模擬鍵盤鼠標示範（安全版）
// 模擬方式有三種：0 普通模擬、1 硬件模擬、2 超級模擬，
// 用 SetSimMode 切換；命令名後加 H 是硬件版、加 S 是超級版，
// 例如 KeyPressH、LeftClickS、MoveToH。
// 本示範不真的送出任何鍵鼠動作，只說明切換方式；
// 要實際使用時，把下方旗標改為 1 並取消註解即可。
允許送出 = 0
SetSimMode 0
TracePrint "目前使用普通模擬（SetSimMode 0）"
TracePrint "硬件模擬：SetSimMode 1，搭配 KeyPressH / LeftClickH 等命令"
TracePrint "超級模擬：SetSimMode 2，搭配 KeyPressS / LeftClickS 等命令"
If 允許送出 = 1 Then
    // SetSimMode 1
    // KeyPressH 65, 1
    // MoveToH 500, 300
    // LeftClickH 1
    TracePrint "已送出硬件模擬動作"
Else
    TracePrint "安全示範：未送出任何鍵鼠動作"
End If
SetSimMode 0
