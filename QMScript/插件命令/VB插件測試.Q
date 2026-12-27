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
MacroID=ed0f7faf-42c5-4704-b28a-c450c6155db7
Description=VB插件測試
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
// VB 插件測試說明（安全版）
// 第三方 VB 插件是外部 DLL，使用前要把 DLL 放進 plugin 目錄
// （或加入附件後用 PutAttachment 釋放），再用
// Plugin.插件名.函數名(參數) 呼叫。
// 本復刻版不直接載入第三方 DLL，所以這裡只示範流程與
// 內建插件的等效寫法，不會真的呼叫外部插件。
PutAttachment ".\plugin"
TracePrint "步驟1：把插件 DLL 放到 plugin 目錄，或加入附件後釋放"
TracePrint "步驟2：呼叫寫法範例（已註解，不會執行）："
TracePrint "        結果 = Plugin.VB插件.某函數(參數)"
TracePrint "步驟3：先用內建插件驗證呼叫方式，例如系統插件取解析度："
TracePrint "螢幕解析度 " & Plugin.Sys.GetScRX() & " x " & Plugin.Sys.GetScRY()
