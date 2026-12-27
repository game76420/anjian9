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
MacroID=507e6523-5a93-4cbe-a25a-91980c4e84f3
Description=引用其他目錄下的插件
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
// 引用其他目錄下的插件說明（安全版）
// 插件 DLL 預設放在 plugin 目錄；放在其他目錄時，
// 要先確認路徑正確，必要時用 PutAttachment 把附件釋放出來。
// 本復刻版不載入第三方 DLL，這裡示範如何檢查檔案是否存在，
// 以及呼叫寫法（已註解，不會執行）。
插件路徑 = "plugin\範例插件.dll"
If Plugin.File.ExistFile(插件路徑) = 1 Then
    TracePrint "找到插件檔案：" & 插件路徑
Else
    TracePrint "找不到 " & 插件路徑 & "，請先把 DLL 放到正確目錄"
End If
TracePrint "呼叫寫法範例（已註解）：結果 = Plugin.範例插件.某函數(參數)"
TracePrint "提醒：插件名稱要與 DLL 提供的名稱一致，大小寫不分"
