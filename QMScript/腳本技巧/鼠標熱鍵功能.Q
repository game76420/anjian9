[General]
SyntaxVersion=2
BeginHotkey=32771
BeginHotkeyMod=0
PauseHotkey=0
PauseHotkeyMod=0
StopHotkey=123
StopHotkeyMod=0
RunOnce=1
EnableWindow=
MacroID=e92682ad-968a-4744-838e-b3d3a2c06bf1
Description=鼠標熱鍵功能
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
// 鼠標熱鍵功能示範（安全版）
// 除了鍵盤熱鍵，腳本也能用滑鼠按鍵啟動（在腳本屬性裡設定）。
// GetLastClick 讀取上一次按下的滑鼠鍵；WaitClick 會等到
// 有人按下滑鼠才繼續，本示範不等待，只讀取目前狀態。
上次按鍵 = GetLastClick()
TracePrint "上一次按下的滑鼠鍵代碼：" & 上次按鍵
TracePrint "上一次按下的鍵盤鍵代碼：" & GetLastKey()
TracePrint "等待滑鼠點擊的寫法（已註解，會卡住等待）：按鍵 = WaitClick()"
TracePrint "設定方式：選中腳本 → 屬性 → 啟動熱鍵，改用滑鼠按鍵即可"
