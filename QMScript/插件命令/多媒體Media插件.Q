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
MacroID=84afaf0e-cc50-4566-9048-3d011af7e700
Description=多媒體Media插件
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
// 多媒體 Media 插件示範
// Plugin.Media.Beep(頻率, 毫秒) 發出嗶聲；
// Plugin.Media.Play 播放聲音檔，Plugin.Media.Stop 停止，
// Plugin.Media.Vol 設定音量。本示範只嗶一聲，不播放檔案。
Call Plugin.Media.Beep(523, 200)
TracePrint "已發出嗶聲（523Hz，200 毫秒）"
TracePrint "播放寫法範例（已註解）：Call Plugin.Media.Play(""提示音.wav"")"
TracePrint "停止播放：Call Plugin.Media.Stop()；設定音量：Call Plugin.Media.Vol(50)"
