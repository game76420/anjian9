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
MacroID=04c64161-63d5-4de9-988a-580e246abf89
Description=子程序和函數演示
Enable=0
AutoRun=0
[Repeat]
Type=0
Number=1
[SetupUI]
Type=2
QUI=
[Relative]
SetupOCXFile=
[Comment]

[Script]
Call 打招呼("chang")
MessageBox "1+2+...+100 = " & 累加(100)
Sub 打招呼(名字)
    MessageBox "你好，" & 名字
End Sub
Function 累加(n)
    Dim s, i
    s = 0
    For i = 1 To n
        s = s + i
    Next
    累加 = s
End Function

