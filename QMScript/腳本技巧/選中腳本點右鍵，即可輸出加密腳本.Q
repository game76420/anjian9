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
MacroID=76230d28-96f4-446c-827a-7f2a03d895a8
Description=選中腳本點右鍵，即可輸出加密腳本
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
// 輸出加密腳本說明
// 在主界面選中腳本按右鍵，選擇輸出加密腳本，
// 就能產生加密後的腳本檔，分享給別人使用時保護原始碼。
// 這是編輯器的功能，不需要寫程式；本示範用 MD5 讓你
// 感受「內容變成摘要」的概念，加密腳本則是可還原執行的格式。
範例內容 = "TracePrint ""你好"""
TracePrint "原始內容：" & 範例內容
TracePrint "MD5 摘要：" & Plugin.Encrypt.Md5String(範例內容)
TracePrint "步驟：主界面選中腳本 → 按右鍵 → 輸出加密腳本 → 選擇保存位置"
TracePrint "提醒：加密前先備份原始 .Q 檔，以免日後無法修改"
