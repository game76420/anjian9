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
MacroID=a05783fd-665e-430f-b7b0-c919f443b13f
Description=日誌信息記錄演示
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
// 日誌信息記錄演示
// LogStart 之後，TracePrint 的內容會同時寫進日誌檔，
// LogStop 停止記錄。長時間掛機時可用日誌回顧發生過什麼事。
// 日誌檔會建立在腳本所在目錄，檔名可自行修改。
LogStart "範例日誌.log"
TracePrint "日誌開始：" & Now()
For i = 1 To 3
    TracePrint "第 " & i & " 筆記錄，時間 " & Time()
    Delay 100
Next
TracePrint "日誌結束"
LogStop
TracePrint "已停止記錄，請到腳本目錄查看「範例日誌.log」"
