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
MacroID=e5ad6936-f14d-4496-8132-5be0b3a5a159
Description=全面測試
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
// 全面測試（安全自檢版）
// 逐項檢查基本功能是否正常：運算、字串、陣列、迴圈、
// 系統插件與加解密插件，全程不送鍵鼠、不連網、不寫檔。
通過 = 0
總項 = 0
總項 = 總項 + 1
If 1 + 2 * 3 = 7 Then
    通過 = 通過 + 1
    TracePrint "通過：四則運算"
End If
總項 = 總項 + 1
If Len("繁體中文") = 4 And InStr("abcdef", "cd") = 3 Then
    通過 = 通過 + 1
    TracePrint "通過：字串函數"
End If
總項 = 總項 + 1
Dim 陣列(2)
陣列(0) = 10
陣列(1) = 20
陣列(2) = 30
合計 = 0
For i = 0 To UBound(陣列)
    合計 = 合計 + 陣列(i)
Next
If 合計 = 60 Then
    通過 = 通過 + 1
    TracePrint "通過：陣列與迴圈"
End If
總項 = 總項 + 1
If Plugin.Sys.GetScRX() > 0 And Plugin.Sys.GetScRY() > 0 Then
    通過 = 通過 + 1
    TracePrint "通過：系統插件（解析度 " & Plugin.Sys.GetScRX() & " x " & Plugin.Sys.GetScRY() & "）"
End If
總項 = 總項 + 1
If Len(Plugin.Encrypt.Md5String("test")) = 32 Then
    通過 = 通過 + 1
    TracePrint "通過：加解密插件 MD5"
End If
TracePrint "全面測試結果：" & 通過 & " / " & 總項 & " 項通過"
