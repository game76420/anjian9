[General]
SyntaxVersion=2
BeginHotkey=122
BeginHotkeyMod=0
PauseHotkey=0
PauseHotkeyMod=0
StopHotkey=123
StopHotkeyMod=0
RunOnce=1
EnableWindow=
MacroID=1f81c1c9-11f5-4969-834b-db7b38625bd6
Description=附件直接查找圖形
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
// 附件直接查找圖形示範
// 把 BMP 圖片加入腳本附件後，FindPic 可直接用附件檔名找圖，
// 不必另外準備圖片路徑；找到時 intX、intY 為圖片左上角座標，
// 找不到時兩者都是 -1。
// 本示範附件裡沒有範例圖，所以結果會是「找不到」，屬正常現象；
// 使用前請先在編輯器把「範例圖.bmp」加入附件。
FindPic 0, 0, 1024, 768, "範例圖.bmp", 0.9, intX, intY
If intX > -1 Then
    TracePrint "找到圖片，座標 " & intX & "," & intY
    // 需要點擊時再寫：MoveTo intX, intY 之後 LeftClick 1
Else
    TracePrint "沒有找到範例圖（請確認圖片已加入附件、檔名正確）"
End If
TracePrint "相似度 0.9 表示九成相似即可，數值越小越寬鬆"
