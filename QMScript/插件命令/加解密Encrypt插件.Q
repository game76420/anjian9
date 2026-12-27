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
MacroID=ec86f041-2eeb-4b6e-9565-f5a63f61936b
Description=加解密Encrypt插件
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
// 加解密 Encrypt 插件示範
// Plugin.Encrypt.Md5String 計算字串的 MD5 摘要，
// Plugin.Encrypt.Md5File 計算檔案的 MD5，常用來比對內容
// 是否被更動。本示範只計算字串與一個不存在的檔案。
摘要 = Plugin.Encrypt.Md5String("anjian9")
TracePrint "字串 anjian9 的 MD5：" & 摘要
再算一次 = Plugin.Encrypt.Md5String("anjian9")
If 摘要 = 再算一次 Then
    TracePrint "相同內容算出的 MD5 相同，可用來驗證完整性"
End If
檔案摘要 = Plugin.Encrypt.Md5File("不存在的檔案.txt")
If 檔案摘要 = "" Then
    TracePrint "檔案不存在時 Md5File 回傳空字串"
Else
    TracePrint "檔案 MD5：" & 檔案摘要
End If
