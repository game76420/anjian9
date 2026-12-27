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
MacroID=be2c4f32-7d9e-498d-81cd-47aa62d8e96f
Description=多線程暫停、繼續和停止演示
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
// 多線程暫停、繼續和停止演示
// BeginThread 啟動子線程並回傳線程 ID，之後可用
// PauseThread 暫停、ContinueThread 繼續、StopThread 停止。
// 主線程與子線程共用的變量要用 DimEnv 宣告。
DimEnv 進度
進度 = 0
線程ID = BeginThread(背景工作)
Delay 350
Call PauseThread(線程ID)
TracePrint "已暫停子線程，目前進度 " & 進度
Delay 300
Call ContinueThread(線程ID)
TracePrint "已繼續子線程"
Delay 800
Call StopThread(線程ID)
TracePrint "已停止子線程，最終進度 " & 進度
Sub 背景工作()
    For i = 1 To 10
        進度 = i
        TracePrint "子線程：第 " & i & " 步"
        Delay 150
    Next
End Sub
