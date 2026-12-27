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
MacroID=f40b2779-7311-4e53-8fd2-0d653f9921ab
Description=調用E語言插件演示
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
// 調用 E 語言插件演示說明（安全版）
// E 語言（易語言）寫的插件同樣是外部 DLL，呼叫方式與
// 其他第三方插件相同：DLL 放進 plugin 目錄後，
// 用 Plugin.插件名.函數名(參數) 呼叫，參數型別要與
// 插件說明一致。本復刻版不載入第三方 DLL，
// 這裡示範流程，並用內建插件驗證呼叫方式。
插件路徑 = "plugin\E語言範例.dll"
If Plugin.File.ExistFile(插件路徑) = 1 Then
    TracePrint "找到插件檔案：" & 插件路徑
Else
    TracePrint "找不到 " & 插件路徑 & "，請先把 DLL 放到 plugin 目錄"
End If
TracePrint "呼叫寫法範例（已註解）：結果 = Plugin.E語言範例.某函數(參數)"
TracePrint "內建插件驗證：MD5(anjian9) = " & Plugin.Encrypt.Md5String("anjian9")
