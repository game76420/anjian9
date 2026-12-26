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
MacroID=d206f566-b4a0-481b-9228-54eb5e1b3d2c
Description=界面設計演示
Enable=0
AutoRun=0
[Repeat]
Type=0
Number=1
[SetupUI]
Type=1
QUI={"title": "界面設計演示設置", "width": 440, "height": 300, "controls": [{"type": "label", "name": "標籤1", "text": "要執行幾次？", "value": "", "options": [], "x": 20, "y": 20, "w": 140, "h": 26}, {"type": "input", "name": "次數", "text": "", "value": "3", "options": [], "x": 170, "y": 20, "w": 120, "h": 26}, {"type": "label", "name": "標籤2", "text": "速度", "value": "", "options": [], "x": 20, "y": 60, "w": 140, "h": 26}, {"type": "combo", "name": "速度", "text": "", "value": "中速", "options": ["慢速", "中速", "快速"], "x": 170, "y": 60, "w": 120, "h": 26}, {"type": "check", "name": "啟用提示", "text": "完成時跳提示", "value": 1, "options": [], "x": 20, "y": 100, "w": 180, "h": 26}, {"type": "button", "name": "開始按鈕", "text": "開始", "value": "", "options": [], "x": 170, "y": 150, "w": 120, "h": 32}]}
[Relative]
SetupOCXFile=
[Comment]

[Script]
// 界面設計演示：運行前會彈出設置界面（編輯器「界面」頁可修改）
TracePrint "你輸入的次數：" & 次數
TracePrint "選擇的速度：" & 速度
If 啟用提示 = 1 Then
    MessageBox "演示完成，次數=" & 次數 & "，速度=" & 速度
End If
Event 開始按鈕.Click
    MessageBox "你按了開始按鈕！"
End Event
