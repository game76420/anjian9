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
MacroID=a2bf8db4-76ad-40bb-a9fc-032253a89ab4
Description=命令庫調用演示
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
// 命令庫調用演示
// 命令庫（lib 目錄下的 .qml）把常用函數集中管理，
// 用 Lib.命令庫名.函數名(參數) 直接呼叫；
// 也可先 Import 匯入，之後像自己的函數一樣呼叫。
結果 = Lib.測試.加法(3, 4)
TracePrint "Lib.測試.加法(3, 4) = " & 結果
距離 = Lib.常用函數.兩點距離(0, 0, 3, 4)
TracePrint "Lib.常用函數.兩點距離(0,0,3,4) = " & 距離
Import "常用函數.qml"
TracePrint "Import 後直接呼叫兩點距離(0,0,6,8) = " & 兩點距離(0, 0, 6, 8)
TracePrint "把自己常用的函數寫進命令庫，多支腳本就能共用"
