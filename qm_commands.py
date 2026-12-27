# -*- coding: utf-8 -*-
# 命令庫樹：依原版 doc/command.xml 結構整理（純文字資料，無圖片素材）
# Step8 稽核：補齊 command.xml insertinfo 多行插入範本（If/For/Sub/
# 界面事件等 24 項，原先 insert 為空，雙擊只能插入命令名）。
COMMAND_TREE = [{'desc': '基本命令', 'insert': '', 'children': [{'desc': '鍵盤命令', 'insert': '', 'children': [{'desc': 'KeyPress 按鍵', 'insert': 'KeyPress 鍵盤虛擬碼,次數', 'children': []}, {'desc': 'KeyDown 按下', 'insert': 'KeyDown 鍵盤虛擬碼,次數', 'children': []}, {'desc': 'KeyUp 彈起', 'insert': 'KeyUp 鍵盤虛擬碼,次數', 'children': []}, {'desc': 'WaitKey 等待按任意鍵', 'insert': '變量名=WaitKey()', 'children': []}, {'desc': 'GetLastKey 檢測上次按鍵', 'insert': '變量名=GetLastKey()', 'children': []}, {'desc': 'SetSimMode 設置模擬方式', 'insert': 'SetSimMode "模擬方式(0普通|1硬件|2超級)"', 'children': []}]}, {'desc': '鼠標命令', 'insert': '', 'children': [{'desc': 'LeftClick 左鍵單擊', 'insert': 'LeftClick 次數', 'children': []}, {'desc': 'LeftDown 左鍵按下', 'insert': 'LeftDown 次數', 'children': []}, {'desc': 'LeftUp 左鍵彈起', 'insert': 'LeftUp 次數', 'children': []}, {'desc': 'LeftDoubleClick 左鍵雙擊', 'insert': 'LeftDoubleClick 次數', 'children': []}, {'desc': 'RightClick 右鍵單擊', 'insert': 'RightClick 次數', 'children': []}, {'desc': 'RightDown 右鍵按下', 'insert': 'RightDown 次數', 'children': []}, {'desc': 'RightUp 右鍵彈起', 'insert': 'RightUp 次數', 'children': []}, {'desc': 'MiddleClick 中鍵單擊', 'insert': 'MiddleClick 次數', 'children': []}, {'desc': 'MoveTo 鼠標移動', 'insert': 'MoveTo X,Y', 'children': []}, {'desc': 'MoveR 鼠標相對移動', 'insert': 'MoveR X,Y', 'children': []}, {'desc': 'MouseWheel 鼠標滾輪', 'insert': 'MouseWheel 1', 'children': []}, {'desc': 'SaveMousePos 保存當前鼠標所在位置', 'insert': 'SaveMousePos', 'children': []}, {'desc': 'RestoreMousePos 恢復上次保存的鼠標位置', 'insert': 'RestoreMousePos', 'children': []}, {'desc': 'LockMouse 鎖定鼠標位置', 'insert': 'LockMouse', 'children': []}, {'desc': 'UnlockMouse 解除鼠標鎖定', 'insert': 'UnlockMouse', 'children': []}, {'desc': 'WaitClick 按任意鼠標鍵繼續', 'insert': '變量名=WaitClick()', 'children': []}, {'desc': 'GetLastClick 檢測上次按過的鼠標鍵', 'insert': '變量名=GetLastClick()', 'children': []}, {'desc': 'GetCursorPos 得到鼠標位置坐標', 'insert': 'GetCursorPos x,y', 'children': []}, {'desc': 'GetCursorShape 得到鼠標形狀', 'insert': 'shape=GetCursorShape(0)', 'children': []}, {'desc': 'SetSimMode 設置模擬方式', 'insert': 'SetSimMode "模擬方式(0普通|1硬件|2超級)"', 'children': []}]}, {'desc': '控制命令', 'insert': '', 'children': [{'desc': 'IfColor 顏色判斷', 'insert': 'IfColor x,y,"FFFFFF",0 Then\n    //顏色一樣\nElse    \n    //顏色不一樣\nEnd If', 'children': []}, {'desc': 'For 循環', 'insert': 'For i=1 To 10\n    //這裡的腳本可以循環10次\nNext', 'children': []}, {'desc': 'If 如果..則', 'insert': 'i=0   \nIf i=0 Then  \n    //滿足條件，執行下面的腳本  \nEnd If\n//通過判斷表達式的取值，來執行後面的動作或控制', 'children': []}, {'desc': 'While 如果..則循環', 'insert': '', 'children': []}, {'desc': 'Goto 跳轉到標記', 'insert': 'Goto 標記', 'children': []}, {'desc': 'Call 調用過程', 'insert': 'Call 過程名()', 'children': []}, {'desc': 'Rem 標記/註釋', 'insert': 'Rem 標記', 'children': []}, {'desc': 'Sub 子程序', 'insert': 'Sub 子程序()\n    //我是一個過程,被你調用了\nEnd Sub\n//定義一個過程,可以在腳本中調用這個過程', 'children': []}, {'desc': 'Function 函數', 'insert': 'Function 函數(參數列表)\n    //我是一個函數,被你調用了\nEnd Function\n//定義一個函數,可以在腳本中調用這個函數，支持參數和返回值', 'children': []}, {'desc': 'Select Case 情況條件選擇', 'insert': 'Select Case 選擇條件\nCase 0\n    //情況1\nCase 1\n    //情況2\nCase Else\n    //否則\nEnd Select', 'children': []}, {'desc': 'Do While/Until 循環', 'insert': 'Do While 條件\n    Exit Do\n    //退出循環\nLoop', 'children': []}, {'desc': 'EndScript 腳本停止運行', 'insert': 'EndScript', 'children': []}, {'desc': 'ExitScript 腳本退出運行', 'insert': 'ExitScript', 'children': []}, {'desc': 'RestartScript 重啟腳本運行', 'insert': 'RestartScript', 'children': []}]}, {'desc': '顏色/圖形命令', 'insert': '', 'children': [{'desc': 'GetPixelColor 得到指定點顏色', 'insert': 'GetColor=GetPixelColor(x,y)', 'children': []}, {'desc': 'FindColor 找色', 'insert': 'FindColor 0,0,1024,768,"0000FF",intX,intY', 'children': []}, {'desc': 'FindColorEx 模糊找色', 'insert': 'FindColorEx 0,0,1024,768,"0000FF",0,0.9,intX,intY', 'children': []}, {'desc': 'FindCenterColor 中心找色', 'insert': 'FindCenterColor 0,0,1024,768,"0000FF",intX,intY', 'children': []}, {'desc': 'FindPic 找圖', 'insert': 'FindPic 0,0,1024,768,"圖片.bmp",0.9,intX,intY', 'children': []}]}, {'desc': '其他命令', 'insert': '', 'children': [{'desc': 'Delay 延時', 'insert': 'Delay 毫秒數', 'children': []}, {'desc': 'SayString 輸入文本', 'insert': 'SayString "文字"', 'children': []}, {'desc': 'MessageBox 彈出對話框', 'insert': 'MessageBox "文字"', 'children': []}, {'desc': 'RunApp 運行', 'insert': 'RunApp "notepad.exe"', 'children': []}, {'desc': 'UserVar 用戶定義變量', 'insert': 'UserVar 變量="默認值" "註釋"', 'children': []}, {'desc': 'SetSimMode 設置模擬方式', 'insert': 'SetSimMode "模擬方式(0普通|1硬件|2超級)"', 'children': []}, {'desc': 'Import 導入命令', 'insert': 'Import "vbs文件或插件名字"', 'children': []}, {'desc': 'VBSBegin..VBSEnd VBS執行塊', 'insert': "VBSBegin \n    '需要插入的VBS代碼 \nVBSEnd", 'children': []}, {'desc': 'PutAttachment 釋放附件', 'insert': 'PutAttachment "路徑","要釋放的文件名"', 'children': []}, {'desc': '// 腳本註釋', 'insert': '//註釋的內容', 'children': []}, {'desc': 'TracePrint 調試輸出', 'insert': 'TracePrint 變量', 'children': []}, {'desc': 'LogStart 開始記錄日誌', 'insert': 'LogStart 文件名', 'children': []}, {'desc': 'LogStop 停止日誌記錄', 'insert': 'LogStop', 'children': []}]}, {'desc': '多線程命令', 'insert': '', 'children': [{'desc': 'DimEnv 定義環境變量名', 'insert': 'DimEnv 環境變量名', 'children': []}, {'desc': 'Global 定義全局變量名', 'insert': 'Global 全局變量名', 'children': []}, {'desc': 'BeginThread 同時運行過程', 'insert': '線程ID=BeginThread(過程名)', 'children': []}, {'desc': 'StopThread 停止線程運行', 'insert': 'StopThread 線程ID', 'children': []}, {'desc': 'PauseThread 暫停線程運行', 'insert': 'PauseThread 線程ID', 'children': []}, {'desc': 'ContinueThread 繼續線程運行', 'insert': 'ContinueThread 線程ID', 'children': []}, {'desc': 'GetThreadID 得到當前線程ID', 'insert': '線程ID = GetThreadID()', 'children': []}]}, {'desc': '事件子程序', 'insert': '', 'children': [{'desc': 'OnScriptLoad 腳本載入事件子程序', 'insert': 'Sub OnScriptLoad()\n    MessageBox "腳本載入配置完成！"\nEnd Sub', 'children': []}, {'desc': 'OnScriptExit 腳本停止事件子程序', 'insert': 'Sub OnScriptExit()\n    MessageBox "腳本已經停止！"\nEnd Sub', 'children': []}, {'desc': 'OnThreadExit 線程停止事件子程序', 'insert': 'Sub OnThreadExit()\n    MessageBox "當前線程已經停止！"\nEnd Sub', 'children': []}]}]}, {'desc': '界面事件', 'insert': '', 'children': [{'desc': 'Form 窗體', 'insert': 'Event Form1.Load\n    //當窗體被加載時觸發的事件\nEnd Event', 'children': []}, {'desc': '基本控件', 'insert': '', 'children': [{'desc': 'Label 標籤', 'insert': 'Event Form1.Label1.Click\n    //當標籤被點擊後觸發的事件\nEnd Event', 'children': []}, {'desc': 'InputBox 輸入框', 'insert': 'Event Form1.InputBox1.Change\n    //當文本內容被修改後觸發的事件\nEnd Event', 'children': []}, {'desc': 'Button 按鈕', 'insert': 'Event Form1.Button1.Click\n    //當按鈕被點擊後觸發的事件\nEnd Event', 'children': []}, {'desc': 'OptionBox 單選框', 'insert': 'Event Form1.OptionBox1.Click\n    //當單選框被點擊後觸發的事件\nEnd Event', 'children': []}, {'desc': 'CheckBox 多選框', 'insert': 'Event Form1.CheckBox1.Click\n    //當多選框被點擊後觸發的事件\nEnd Event', 'children': []}, {'desc': 'GroupBox 組合框', 'insert': '', 'children': []}, {'desc': 'PictureBox 圖像', 'insert': 'Event Form1.PictureBox1.Click\n    //當圖像被點擊後觸發的事件\nEnd Event', 'children': []}, {'desc': 'ComboBox 下拉框', 'insert': 'Event Form1.ComboBox1.SelectChange\n    //當下拉框下拉內容被選擇後觸發的事件\nEnd Event', 'children': []}, {'desc': 'TabControl 選項卡', 'insert': 'Event Form1.TabControl1.SelectChange\n    //當選項卡選項被選擇後觸發的事件\nEnd Event', 'children': []}, {'desc': 'Container 容器', 'insert': '', 'children': []}, {'desc': 'Timer 定時器', 'insert': 'Event Form1.Timer1.Timer\n    //根據定時週期觸發的事件\nEnd Event', 'children': []}, {'desc': 'Slider 滑塊', 'insert': 'Event Form1.Slider1.Slide\n    //當滑塊位置被鼠標拖動時觸發的事件\nEnd Event', 'children': []}, {'desc': 'ProgressBar 進度條', 'insert': '', 'children': []}, {'desc': 'ListBox 列表框', 'insert': 'Event Form1.ListBox1.DblClick\n    //當列表中的內容被鼠標雙擊後觸發的事件\nEnd Event', 'children': []}, {'desc': 'Hotkey 熱鍵', 'insert': 'Event Form1.Hotkey1.Hotkey\n    //當熱鍵被註冊成功並被按下後觸發的事件\nEnd Event', 'children': []}, {'desc': 'BrowseBox 瀏覽框', 'insert': '', 'children': []}]}]}, {'desc': '標準VBS命令', 'insert': '', 'children': [{'desc': '常數', 'insert': '', 'children': [{'desc': '顏色常數', 'insert': '', 'children': []}, {'desc': '比較常數', 'insert': '', 'children': []}, {'desc': '日期和時間常數', 'insert': '', 'children': []}, {'desc': '日期格式常數', 'insert': '', 'children': []}, {'desc': 'DriveType 常數', 'insert': '', 'children': []}, {'desc': 'FileAttributes 常數', 'insert': '', 'children': []}, {'desc': '文件輸入/輸出常數', 'insert': '', 'children': []}, {'desc': '其他常數', 'insert': '', 'children': []}, {'desc': 'MsgBox 常數', 'insert': '', 'children': []}, {'desc': 'SpecialFolder 常數', 'insert': '', 'children': []}, {'desc': '字符串常數', 'insert': '', 'children': []}, {'desc': 'Tristate 常數', 'insert': '', 'children': []}, {'desc': 'VarType 常數', 'insert': '', 'children': []}]}, {'desc': '函數', 'insert': '', 'children': [{'desc': '數學函數', 'insert': '', 'children': [{'desc': 'Abs 函數', 'insert': 'Abs(數值)', 'children': []}, {'desc': 'Atn 函數', 'insert': 'Atn(數值)', 'children': []}, {'desc': 'Cos 函數', 'insert': 'Cos(數值)', 'children': []}, {'desc': 'Exp 函數', 'insert': 'Exp(數值)', 'children': []}, {'desc': 'Fix 函數', 'insert': 'Fix(數值)', 'children': []}, {'desc': 'Int 函數', 'insert': 'Int(數值)', 'children': []}, {'desc': 'Log 函數', 'insert': 'Log(數值)', 'children': []}, {'desc': 'Oct 函數', 'insert': 'Oct(數值)', 'children': []}, {'desc': 'Sgn 函數', 'insert': 'Sgn(數值)', 'children': []}, {'desc': 'Sin 函數', 'insert': 'Sin(數值)', 'children': []}, {'desc': 'Rnd 函數', 'insert': 'Rnd(數值)', 'children': []}, {'desc': 'Round 函數', 'insert': 'Round(數值)', 'children': []}, {'desc': 'Sqr 函數', 'insert': 'Sqr(數值)', 'children': []}, {'desc': 'Tan 函數', 'insert': 'Tan(數值)', 'children': []}]}, {'desc': '字符串函數', 'insert': '', 'children': [{'desc': 'Asc 函數', 'insert': 'Asc(字符串)', 'children': []}, {'desc': 'Chr 函數', 'insert': 'Chr(可以標識字符的數字)', 'children': []}, {'desc': 'Hex 函數', 'insert': 'Hex(表達式)', 'children': []}, {'desc': 'InStr 函數', 'insert': 'InStr(接受搜索的字符串,要搜索的字符串)', 'children': []}, {'desc': 'InStrRev 函數', 'insert': 'InStrRev(接受搜索的字符串,要搜索的字符串)', 'children': []}, {'desc': 'Join 函數', 'insert': 'Join(字符串數組)', 'children': []}, {'desc': 'LCase 函數', 'insert': 'LCase(字符串)', 'children': []}, {'desc': 'Left 函數', 'insert': 'Left(字符串,要返回字符數)', 'children': []}, {'desc': 'Len 函數', 'insert': 'Len(字符串)', 'children': []}, {'desc': 'LTrim 函數', 'insert': 'LTrim(字符串)', 'children': []}, {'desc': 'Mid 函數', 'insert': 'Mid(字符串,開始位置,返回字符數)', 'children': []}, {'desc': 'Replace 函數', 'insert': 'Replace(字符串,被替字符串,替換字符串)', 'children': []}, {'desc': 'Right 函數', 'insert': 'Right(字符串,要返回的字符數)', 'children': []}, {'desc': 'RTrim 函數', 'insert': 'RTrim(字符串)', 'children': []}, {'desc': 'Space 函數', 'insert': 'Space(需要的空格數)', 'children': []}, {'desc': 'StrComp 函數', 'insert': 'StrComp(字符串1,字符串2)', 'children': []}, {'desc': 'StrReverse 函數', 'insert': 'StrReverse(字符串)', 'children': []}, {'desc': 'String 函數', 'insert': 'String(字符串長度,字符)', 'children': []}, {'desc': 'Trim 函數', 'insert': 'Trim(字符串)', 'children': []}, {'desc': 'UCase 函數', 'insert': 'UCase(字符串)', 'children': []}]}, {'desc': '數組函數', 'insert': '', 'children': [{'desc': 'Array 函數', 'insert': 'Array(值1,值2,值3...)', 'children': []}, {'desc': 'Filter 函數', 'insert': 'Filter(數組,要搜索的字符串)', 'children': []}, {'desc': 'LBound 函數', 'insert': 'LBound(數組變量)', 'children': []}, {'desc': 'Split 函數', 'insert': 'Split(字符串,分隔符)', 'children': []}, {'desc': 'UBound 函數', 'insert': 'UBound(數組變量)', 'children': []}]}, {'desc': '類型轉換函數', 'insert': '', 'children': [{'desc': 'CBool 函數', 'insert': 'CBool(表達式)', 'children': []}, {'desc': 'CByte 函數', 'insert': 'CByte(表達式)', 'children': []}, {'desc': 'CCur 函數', 'insert': 'CCur(表達式)', 'children': []}, {'desc': 'CDate 函數', 'insert': 'CDate(日期表達式)', 'children': []}, {'desc': 'CDbl 函數', 'insert': 'CDbl(表達式)', 'children': []}, {'desc': 'CInt 函數', 'insert': 'CInt(表達式)', 'children': []}, {'desc': 'CLng 函數', 'insert': 'CLng(表達式)', 'children': []}, {'desc': 'CSng 函數', 'insert': 'CSng(表達式)', 'children': []}, {'desc': 'CStr 函數', 'insert': 'CStr(表達式)', 'children': []}, {'desc': 'RGB 函數', 'insert': 'RGB(紅,綠,藍)', 'children': []}]}, {'desc': '時間日期函數', 'insert': '', 'children': [{'desc': 'Date 函數', 'insert': 'Date', 'children': []}, {'desc': 'DateAdd 函數', 'insert': 'DateAdd(時間間隔,間隔的個數,時間)', 'children': []}, {'desc': 'DateDiff 函數', 'insert': 'DateDiff(時間間隔,開始時間,結束時間)', 'children': []}, {'desc': 'DatePart 函數', 'insert': 'DatePart(時間間隔,日期表達式)', 'children': []}, {'desc': 'DateSerial 函數', 'insert': 'DateSerial(年,月,日)', 'children': []}, {'desc': 'DateValue 函數', 'insert': 'DateValue(日期字符串表達式)', 'children': []}, {'desc': 'Day 函數', 'insert': 'Day(日期表達式)', 'children': []}, {'desc': 'Hour 函數', 'insert': 'Hour(時間表達式)', 'children': []}, {'desc': 'Minute 函數', 'insert': 'Minute(時間表達式)', 'children': []}, {'desc': 'Month 函數', 'insert': 'Month(日期表達式)', 'children': []}, {'desc': 'MonthName 函數', 'insert': 'MonthName(月份的數值)', 'children': []}, {'desc': 'Now 函數', 'insert': 'Now', 'children': []}, {'desc': 'Second 函數', 'insert': 'Second(時間表達式)', 'children': []}, {'desc': 'Time 函數', 'insert': 'Time', 'children': []}, {'desc': 'TimeSerial 函數', 'insert': 'TimeSerial(小時,分鐘,秒)', 'children': []}, {'desc': 'TimeValue 函數', 'insert': 'TimeValue(時間表達式)', 'children': []}, {'desc': 'Weekday 函數', 'insert': 'Weekday(日期表達式)', 'children': []}, {'desc': 'WeekdayName 函數', 'insert': 'WeekdayName(星期中某天的數值)', 'children': []}, {'desc': 'Year 函數', 'insert': 'Year(日期表達式)', 'children': []}]}, {'desc': '其他函數', 'insert': '', 'children': [{'desc': 'CreateObject 函數', 'insert': 'CreateObject(應用程序名.對像類型)', 'children': []}, {'desc': 'Eval 函數', 'insert': 'Eval(表達式)', 'children': []}, {'desc': 'FormatCurrency 函數', 'insert': 'FormatCurrency(表達式)', 'children': []}, {'desc': 'FormatDateTime 函數', 'insert': 'FormatDateTime(日期表達式)', 'children': []}, {'desc': 'FormatNumber 函數', 'insert': 'FormatNumber(表達式)', 'children': []}, {'desc': 'FormatPercent 函數', 'insert': 'FormatPercent(表達式)', 'children': []}, {'desc': 'GetObject 函數', 'insert': 'GetObject(對像路徑)', 'children': []}, {'desc': 'InputBox 函數', 'insert': 'InputBox(消息字符串,標題)', 'children': []}, {'desc': 'IsArray 函數', 'insert': 'IsArray(變量)', 'children': []}, {'desc': 'IsDate 函數', 'insert': 'IsDate(日期)', 'children': []}, {'desc': 'IsEmpty 函數', 'insert': 'IsEmpty(表達式)', 'children': []}, {'desc': 'IsNull 函數', 'insert': 'IsNull(表達式)', 'children': []}, {'desc': 'IsNumeric 函數', 'insert': 'IsNumeric(表達式)', 'children': []}, {'desc': 'IsObject 函數', 'insert': 'IsObject(表達式)', 'children': []}, {'desc': 'LoadPicture 函數', 'insert': 'LoadPicture(文件名稱)', 'children': []}, {'desc': 'MsgBox 函數', 'insert': 'MsgBox(消息字符串)', 'children': []}, {'desc': 'ScriptEngine 函數', 'insert': 'ScriptEngine', 'children': []}, {'desc': 'ScriptEngineBuildVersion 函數', 'insert': 'ScriptEngineBuildVersion', 'children': []}, {'desc': 'ScriptEngineMajorVersion 函數', 'insert': 'ScriptEngineMajorVersion', 'children': []}, {'desc': 'ScriptEngineMinorVersion 函數', 'insert': 'ScriptEngineMinorVersion', 'children': []}, {'desc': 'TypeName 函數', 'insert': 'TypeName(變量)', 'children': []}, {'desc': 'VarType 函數', 'insert': 'VarType(變量)', 'children': []}]}]}, {'desc': '方法', 'insert': '', 'children': [{'desc': 'Add 方法', 'insert': '', 'children': []}, {'desc': 'AddFolders 方法', 'insert': '', 'children': []}, {'desc': 'BuildPath 方法', 'insert': '', 'children': []}, {'desc': 'Clear 方法', 'insert': '', 'children': []}, {'desc': 'Close 方法', 'insert': '', 'children': []}, {'desc': 'Copy 方法', 'insert': '', 'children': []}, {'desc': 'CopyFile 方法', 'insert': '', 'children': []}, {'desc': 'CopyFolder 方法', 'insert': '', 'children': []}, {'desc': 'CreateFolder 方法', 'insert': '', 'children': []}, {'desc': 'CreateTextFile 方法', 'insert': '', 'children': []}, {'desc': 'Delete 方法', 'insert': '', 'children': []}, {'desc': 'DeleteFile 方法', 'insert': '', 'children': []}, {'desc': 'DeleteFolder 方法', 'insert': '', 'children': []}, {'desc': 'DriveExists 方法', 'insert': '', 'children': []}, {'desc': 'Execute 方法', 'insert': '', 'children': []}, {'desc': 'Exists 方法', 'insert': '', 'children': []}, {'desc': 'FileExists 方法', 'insert': '', 'children': []}, {'desc': 'FolderExists 方法', 'insert': '', 'children': []}, {'desc': 'GetAbsolutePathName 方法', 'insert': '', 'children': []}, {'desc': 'GetBaseName 方法', 'insert': '', 'children': []}, {'desc': 'GetDrive 方法', 'insert': '', 'children': []}, {'desc': 'GetDriveName 方法', 'insert': '', 'children': []}, {'desc': 'GetExtensionName 方法', 'insert': '', 'children': []}, {'desc': 'GetFile 方法', 'insert': '', 'children': []}, {'desc': 'GetFileName 方法', 'insert': '', 'children': []}, {'desc': 'GetFolder 方法', 'insert': '', 'children': []}, {'desc': 'GetParentFolderName 方法', 'insert': '', 'children': []}, {'desc': 'GetSpecialFolder 方法', 'insert': '', 'children': []}, {'desc': 'GetTempName 方法', 'insert': '', 'children': []}, {'desc': 'Items 方法', 'insert': '', 'children': []}, {'desc': 'Keys 方法', 'insert': '', 'children': []}, {'desc': 'Move 方法', 'insert': '', 'children': []}, {'desc': 'MoveFile 方法', 'insert': '', 'children': []}, {'desc': 'MoveFolder 方法', 'insert': '', 'children': []}, {'desc': 'OpenAsTextStream 方法', 'insert': '', 'children': []}, {'desc': 'OpenTextFile 方法', 'insert': '', 'children': []}, {'desc': 'Raise 方法', 'insert': '', 'children': []}, {'desc': 'Read 方法', 'insert': '', 'children': []}, {'desc': 'ReadAll 方法', 'insert': '', 'children': []}, {'desc': 'ReadLine 方法', 'insert': '', 'children': []}, {'desc': 'Remove 方法', 'insert': '', 'children': []}, {'desc': 'RemoveAll 方法', 'insert': '', 'children': []}, {'desc': 'Skip 方法', 'insert': '', 'children': []}, {'desc': 'SkipLine 方法', 'insert': '', 'children': []}, {'desc': 'Write 方法', 'insert': '', 'children': []}, {'desc': 'WriteBlankLines 方法', 'insert': '', 'children': []}, {'desc': 'WriteLine 方法', 'insert': '', 'children': []}]}, {'desc': '對像', 'insert': '', 'children': [{'desc': 'Dictionary 對像', 'insert': '', 'children': []}, {'desc': 'Drive 對像', 'insert': '', 'children': []}, {'desc': 'Err 對像', 'insert': '', 'children': []}, {'desc': 'File 對像', 'insert': '', 'children': []}, {'desc': 'FileSystemObject 對像', 'insert': '', 'children': []}, {'desc': 'Folder 對像', 'insert': '', 'children': []}, {'desc': 'TextStream 對像', 'insert': '', 'children': []}]}, {'desc': '運算符', 'insert': '', 'children': [{'desc': '加法運算符 (+)', 'insert': '', 'children': []}, {'desc': 'And 運算符', 'insert': '', 'children': []}, {'desc': '連接運算符', 'insert': '', 'children': []}, {'desc': '除法運算符 (/)', 'insert': '', 'children': []}, {'desc': 'Eqv 運算符', 'insert': '', 'children': []}, {'desc': '求冪運算符 (^)', 'insert': '', 'children': []}, {'desc': 'Imp 運算符', 'insert': '', 'children': []}, {'desc': '整數除法運算符 (\\)', 'insert': '', 'children': []}, {'desc': 'Is 運算符', 'insert': '', 'children': []}, {'desc': 'Mod 運算符', 'insert': '', 'children': []}, {'desc': '乘法運算符 (*)', 'insert': '', 'children': []}, {'desc': '求負運算符 (-)', 'insert': '', 'children': []}, {'desc': 'Not 運算符', 'insert': '', 'children': []}, {'desc': 'Or 運算符', 'insert': '', 'children': []}, {'desc': '運算符優先級', 'insert': '', 'children': []}, {'desc': '減法運算符 (-)', 'insert': '', 'children': []}, {'desc': 'Xor 運算符', 'insert': '', 'children': []}]}, {'desc': '屬性', 'insert': '', 'children': [{'desc': 'Attributes 屬性', 'insert': '', 'children': []}, {'desc': 'AtEndOfLine 屬性', 'insert': '', 'children': []}, {'desc': 'AtEndOfStream 屬性', 'insert': '', 'children': []}, {'desc': 'AvailableSpace 屬性', 'insert': '', 'children': []}, {'desc': 'Column 屬性', 'insert': '', 'children': []}, {'desc': 'CompareMode 屬性', 'insert': '', 'children': []}, {'desc': 'Count 屬性', 'insert': '', 'children': []}, {'desc': 'DateCreated 屬性', 'insert': '', 'children': []}, {'desc': 'DateLastAccessed 屬性', 'insert': '', 'children': []}, {'desc': 'DateLastModified 屬性', 'insert': '', 'children': []}, {'desc': 'Description 屬性', 'insert': '', 'children': []}, {'desc': 'Drive 屬性', 'insert': '', 'children': []}, {'desc': 'DriveLetter 屬性', 'insert': '', 'children': []}, {'desc': 'Drives 屬性', 'insert': '', 'children': []}, {'desc': 'DriveType 屬性', 'insert': '', 'children': []}, {'desc': 'Files 屬性', 'insert': '', 'children': []}, {'desc': 'FileSystem 屬性', 'insert': '', 'children': []}, {'desc': 'FreeSpace 屬性', 'insert': '', 'children': []}, {'desc': 'HelpContext 屬性', 'insert': '', 'children': []}, {'desc': 'HelpFile 屬性', 'insert': '', 'children': []}, {'desc': 'IsReady 屬性', 'insert': '', 'children': []}, {'desc': 'IsRootFolder 屬性', 'insert': '', 'children': []}, {'desc': 'Item 屬性', 'insert': '', 'children': []}, {'desc': 'Line 屬性', 'insert': '', 'children': []}, {'desc': 'Name 屬性', 'insert': '', 'children': []}, {'desc': 'Number 屬性', 'insert': '', 'children': []}, {'desc': 'ParentFolder 屬性', 'insert': '', 'children': []}, {'desc': 'Path 屬性', 'insert': '', 'children': []}, {'desc': 'RootFolder 屬性', 'insert': '', 'children': []}, {'desc': 'SerialNumber 屬性', 'insert': '', 'children': []}, {'desc': 'ShareName 屬性', 'insert': '', 'children': []}, {'desc': 'ShortName 屬性', 'insert': '', 'children': []}, {'desc': 'ShortPath 屬性', 'insert': '', 'children': []}, {'desc': 'Size 屬性', 'insert': '', 'children': []}, {'desc': 'Source 屬性', 'insert': '', 'children': []}, {'desc': 'SubFolders 屬性', 'insert': '', 'children': []}, {'desc': 'TotalSize 屬性', 'insert': '', 'children': []}, {'desc': 'Type 屬性', 'insert': '', 'children': []}, {'desc': 'VolumeName 屬性', 'insert': '', 'children': []}]}, {'desc': '語句', 'insert': '', 'children': [{'desc': 'Call 語句', 'insert': 'Call 調用的過程名', 'children': []}, {'desc': 'Const 語句', 'insert': 'Const 常數名=文字或常數', 'children': []}, {'desc': 'Dim 語句', 'insert': 'Dim 變量', 'children': []}, {'desc': 'Erase 語句', 'insert': 'Erase 數組變量', 'children': []}, {'desc': 'Function 語句', 'insert': '', 'children': []}, {'desc': 'Randomize 語句', 'insert': 'Randomize 數值', 'children': []}, {'desc': 'ReDim 語句', 'insert': 'ReDim 變量', 'children': []}, {'desc': 'Set 語句', 'insert': 'Set 變量=對像', 'children': []}]}]}, {'desc': '插件命令', 'insert': '', 'children': [{'desc': 'Color 顏色插件', 'insert': '', 'children': [{'desc': 'ColorToRGB', 'insert': 'Call Plugin.Color.ColorToRGB()', 'children': []}, {'desc': 'RGBToColor', 'insert': 'Call Plugin.Color.RGBToColor()', 'children': []}, {'desc': 'ColorToHSL', 'insert': 'Call Plugin.Color.ColorToHSL()', 'children': []}, {'desc': 'CountColor', 'insert': 'Call Plugin.Color.CountColor()', 'children': []}, {'desc': 'FindMutiColor', 'insert': 'Call Plugin.Color.FindMutiColor()', 'children': []}, {'desc': 'FindShape', 'insert': 'Call Plugin.Color.FindShape()', 'children': []}, {'desc': 'GetRGB', 'insert': 'Call Plugin.Color.GetRGB()', 'children': []}]}, {'desc': 'File 文件插件', 'insert': '', 'children': [{'desc': 'OpenFile', 'insert': 'Call Plugin.File.OpenFile()', 'children': []}, {'desc': 'CloseFile', 'insert': 'Call Plugin.File.CloseFile()', 'children': []}, {'desc': 'ReadFile', 'insert': 'Call Plugin.File.ReadFile()', 'children': []}, {'desc': 'ReadFileEx', 'insert': 'Call Plugin.File.ReadFileEx()', 'children': []}, {'desc': 'WriteFile', 'insert': 'Call Plugin.File.WriteFile()', 'children': []}, {'desc': 'WriteFileEx', 'insert': 'Call Plugin.File.WriteFileEx()', 'children': []}, {'desc': 'ReadLine', 'insert': 'Call Plugin.File.ReadLine()', 'children': []}, {'desc': 'WriteLine', 'insert': 'Call Plugin.File.WriteLine()', 'children': []}, {'desc': 'SeekFile', 'insert': 'Call Plugin.File.SeekFile()', 'children': []}, {'desc': 'GetFileLength', 'insert': 'Call Plugin.File.GetFileLength()', 'children': []}, {'desc': 'IsFileExit', 'insert': 'Call Plugin.File.IsFileExit()', 'children': []}, {'desc': 'CopyFile', 'insert': 'Call Plugin.File.CopyFile()', 'children': []}, {'desc': 'MoveFile', 'insert': 'Call Plugin.File.MoveFile()', 'children': []}, {'desc': 'DeleteFile', 'insert': 'Call Plugin.File.DeleteFile()', 'children': []}, {'desc': 'ReNameFile', 'insert': 'Call Plugin.File.ReNameFile()', 'children': []}, {'desc': 'CreateFolder', 'insert': 'Call Plugin.File.CreateFolder()', 'children': []}, {'desc': 'DeleteFolder', 'insert': 'Call Plugin.File.DeleteFolder()', 'children': []}, {'desc': 'ReadINI', 'insert': 'Call Plugin.File.ReadINI()', 'children': []}, {'desc': 'WriteINI', 'insert': 'Call Plugin.File.WriteINI()', 'children': []}, {'desc': 'SelectFile', 'insert': 'Call Plugin.File.SelectFile()', 'children': []}, {'desc': 'SelectDirectory', 'insert': 'Call Plugin.File.SelectDirectory()', 'children': []}, {'desc': 'SetAttrib', 'insert': 'Call Plugin.File.SetAttrib()', 'children': []}, {'desc': 'SetDate', 'insert': 'Call Plugin.File.SetDate()', 'children': []}]}, {'desc': 'Sys 系統插件', 'insert': '', 'children': [{'desc': 'GetTime', 'insert': 'Call Plugin.Sys.GetTime()', 'children': []}, {'desc': 'GetDir', 'insert': 'Call Plugin.Sys.GetDir()', 'children': []}, {'desc': 'GetCLB', 'insert': 'Call Plugin.Sys.GetCLB()', 'children': []}, {'desc': 'SetCLB', 'insert': 'Call Plugin.Sys.SetCLB()', 'children': []}, {'desc': 'GetScRX', 'insert': 'Call Plugin.Sys.GetScRX()', 'children': []}, {'desc': 'GetScRY', 'insert': 'Call Plugin.Sys.GetScRY()', 'children': []}, {'desc': 'GetScDep', 'insert': 'Call Plugin.Sys.GetScDep()', 'children': []}, {'desc': 'SetSc', 'insert': 'Call Plugin.Sys.SetSc()', 'children': []}, {'desc': 'GetOSType', 'insert': 'Call Plugin.Sys.GetOSType()', 'children': []}, {'desc': 'GetHDDSN', 'insert': 'Call Plugin.Sys.GetHDDSN()', 'children': []}, {'desc': 'ExitOS', 'insert': 'Call Plugin.Sys.ExitOS()', 'children': []}]}, {'desc': 'Window 窗口插件', 'insert': '', 'children': [{'desc': 'Find', 'insert': 'Call Plugin.Window.Find()', 'children': []}, {'desc': 'FindEx', 'insert': 'Call Plugin.Window.FindEx()', 'children': []}, {'desc': 'Search', 'insert': 'Call Plugin.Window.Search()', 'children': []}, {'desc': 'Foreground', 'insert': 'Call Plugin.Window.Foreground()', 'children': []}, {'desc': 'MousePoint', 'insert': 'Call Plugin.Window.MousePoint()', 'children': []}, {'desc': 'Active', 'insert': 'Call Plugin.Window.Active()', 'children': []}, {'desc': 'Close', 'insert': 'Call Plugin.Window.Close()', 'children': []}, {'desc': 'Max', 'insert': 'Call Plugin.Window.Max()', 'children': []}, {'desc': 'Min', 'insert': 'Call Plugin.Window.Min()', 'children': []}, {'desc': 'Restore', 'insert': 'Call Plugin.Window.Restore()', 'children': []}, {'desc': 'Hide', 'insert': 'Call Plugin.Window.Hide()', 'children': []}, {'desc': 'Show', 'insert': 'Call Plugin.Window.Show()', 'children': []}, {'desc': 'Move', 'insert': 'Call Plugin.Window.Move()', 'children': []}, {'desc': 'Size', 'insert': 'Call Plugin.Window.Size()', 'children': []}, {'desc': 'Top', 'insert': 'Call Plugin.Window.Top()', 'children': []}, {'desc': 'GetText', 'insert': 'Call Plugin.Window.GetText()', 'children': []}, {'desc': 'GetClass', 'insert': 'Call Plugin.Window.GetClass()', 'children': []}, {'desc': 'IsWindow', 'insert': 'Call Plugin.Window.IsWindow()', 'children': []}, {'desc': 'GetExePath', 'insert': 'Call Plugin.Window.GetExePath()', 'children': []}, {'desc': 'GetClientRect', 'insert': 'Call Plugin.Window.GetClientRect()', 'children': []}, {'desc': 'GetWindowRect', 'insert': 'Call Plugin.Window.GetWindowRect()', 'children': []}, {'desc': 'GetKeyFocusWnd', 'insert': 'Call Plugin.Window.GetKeyFocusWnd()', 'children': []}, {'desc': 'SendString', 'insert': 'Call Plugin.Window.SendString()', 'children': []}, {'desc': 'SendKeyPress', 'insert': 'Call Plugin.Window.SendKeyPress()', 'children': []}, {'desc': 'SendKeyDown', 'insert': 'Call Plugin.Window.SendKeyDown()', 'children': []}, {'desc': 'SendKeyUp', 'insert': 'Call Plugin.Window.SendKeyUp()', 'children': []}]}, {'desc': 'Bkgnd 後台插件', 'insert': '', 'children': [{'desc': 'LeftClick', 'insert': 'Call Plugin.Bkgnd.LeftClick()', 'children': []}, {'desc': 'LeftDoubleClick', 'insert': 'Call Plugin.Bkgnd.LeftDoubleClick()', 'children': []}, {'desc': 'RightClick', 'insert': 'Call Plugin.Bkgnd.RightClick()', 'children': []}, {'desc': 'KeyPress', 'insert': 'Call Plugin.Bkgnd.KeyPress()', 'children': []}, {'desc': 'KeyDown', 'insert': 'Call Plugin.Bkgnd.KeyDown()', 'children': []}, {'desc': 'KeyUp', 'insert': 'Call Plugin.Bkgnd.KeyUp()', 'children': []}, {'desc': 'SendString', 'insert': 'Call Plugin.Bkgnd.SendString()', 'children': []}, {'desc': 'GetPixelColor', 'insert': 'Call Plugin.Bkgnd.GetPixelColor()', 'children': []}, {'desc': 'FindColor', 'insert': 'Call Plugin.Bkgnd.FindColor()', 'children': []}, {'desc': 'FindColorEx', 'insert': 'Call Plugin.Bkgnd.FindColorEx()', 'children': []}, {'desc': 'FindCenterColor', 'insert': 'Call Plugin.Bkgnd.FindCenterColor()', 'children': []}]}, {'desc': 'Msg 信息提示插件', 'insert': '', 'children': [{'desc': 'Tips', 'insert': 'Call Plugin.Msg.Tips()', 'children': []}, {'desc': 'ShowScrTXT', 'insert': 'Call Plugin.Msg.ShowScrTXT()', 'children': []}, {'desc': 'HideScrTXT', 'insert': 'Call Plugin.Msg.HideScrTXT()', 'children': []}, {'desc': 'SendSMS', 'insert': 'Call Plugin.Msg.SendSMS()', 'children': []}]}, {'desc': 'Media 多媒體插件', 'insert': '', 'children': [{'desc': 'Play', 'insert': 'Call Plugin.Media.Play()', 'children': []}, {'desc': 'Stop', 'insert': 'Call Plugin.Media.Stop()', 'children': []}, {'desc': 'Beep', 'insert': 'Call Plugin.Media.Beep()', 'children': []}, {'desc': 'Vol', 'insert': 'Call Plugin.Media.Vol()', 'children': []}]}, {'desc': 'Encrypt 加解密插件', 'insert': '', 'children': [{'desc': 'Md5String', 'insert': 'Call Plugin.Encrypt.Md5String()', 'children': []}, {'desc': 'Md5File', 'insert': 'Call Plugin.Encrypt.Md5File()', 'children': []}]}, {'desc': 'Console 控制台插件', 'insert': '', 'children': [{'desc': 'Open', 'insert': 'Call Plugin.Console.Open()', 'children': []}, {'desc': 'Close', 'insert': 'Call Plugin.Console.Close()', 'children': []}, {'desc': 'ReadLine', 'insert': 'Call Plugin.Console.ReadLine()', 'children': []}, {'desc': 'WriteLine', 'insert': 'Call Plugin.Console.WriteLine()', 'children': []}, {'desc': 'WaitKey', 'insert': 'Call Plugin.Console.WaitKey()', 'children': []}]}, {'desc': 'Pic 圖像插件', 'insert': '', 'children': [{'desc': 'PrintScreen', 'insert': 'Call Plugin.Pic.PrintScreen()', 'children': []}]}, {'desc': 'Net 網絡插件', 'insert': '', 'children': [{'desc': 'DialUp', 'insert': 'Call Plugin.Net.DialUp()', 'children': []}, {'desc': 'HangUp', 'insert': 'Call Plugin.Net.HangUp()', 'children': []}, {'desc': 'IsOnline', 'insert': 'Call Plugin.Net.IsOnline()', 'children': []}]}, {'desc': 'Memory 內存插件', 'insert': '', 'children': [{'desc': 'Read8Bit', 'insert': 'Call Plugin.Memory.Read8Bit()', 'children': []}, {'desc': 'Read16Bit', 'insert': 'Call Plugin.Memory.Read16Bit()', 'children': []}, {'desc': 'Read32Bit', 'insert': 'Call Plugin.Memory.Read32Bit()', 'children': []}, {'desc': 'ReadSingle', 'insert': 'Call Plugin.Memory.ReadSingle()', 'children': []}, {'desc': 'ReadDouble', 'insert': 'Call Plugin.Memory.ReadDouble()', 'children': []}, {'desc': 'ReadString', 'insert': 'Call Plugin.Memory.ReadString()', 'children': []}, {'desc': 'Find8Bit', 'insert': 'Call Plugin.Memory.Find8Bit()', 'children': []}, {'desc': 'Find16Bit', 'insert': 'Call Plugin.Memory.Find16Bit()', 'children': []}, {'desc': 'Find32Bit', 'insert': 'Call Plugin.Memory.Find32Bit()', 'children': []}, {'desc': 'FindString', 'insert': 'Call Plugin.Memory.FindString()', 'children': []}, {'desc': 'GetProcessLive', 'insert': 'Call Plugin.Memory.GetProcessLive()', 'children': []}, {'desc': 'SetProcessLive', 'insert': 'Call Plugin.Memory.SetProcessLive()', 'children': []}, {'desc': 'TerminateProc', 'insert': 'Call Plugin.Memory.TerminateProc()', 'children': []}]}, {'desc': 'Office 辦公文檔插件', 'insert': '', 'children': [{'desc': 'OpenXls', 'insert': 'Call Plugin.Office.OpenXls()', 'children': []}, {'desc': 'CloseXls', 'insert': 'Call Plugin.Office.CloseXls()', 'children': []}, {'desc': 'ReadXls', 'insert': 'Call Plugin.Office.ReadXls()', 'children': []}, {'desc': 'WriteXls', 'insert': 'Call Plugin.Office.WriteXls()', 'children': []}]}, {'desc': 'Web 網頁插件', 'insert': '', 'children': [{'desc': 'Bind', 'insert': 'Call Plugin.Web.Bind()', 'children': []}, {'desc': 'Go', 'insert': 'Call Plugin.Web.Go()', 'children': []}, {'desc': 'HtmlClick', 'insert': 'Call Plugin.Web.HtmlClick()', 'children': []}, {'desc': 'HtmlInput', 'insert': 'Call Plugin.Web.HtmlInput()', 'children': []}, {'desc': 'HtmlGet', 'insert': 'Call Plugin.Web.HtmlGet()', 'children': []}, {'desc': 'LeftClick', 'insert': 'Call Plugin.Web.LeftClick()', 'children': []}, {'desc': 'KeyPress', 'insert': 'Call Plugin.Web.KeyPress()', 'children': []}, {'desc': 'Tips', 'insert': 'Call Plugin.Web.Tips()', 'children': []}, {'desc': 'SetSize', 'insert': 'Call Plugin.Web.SetSize()', 'children': []}, {'desc': 'ClearCookie', 'insert': 'Call Plugin.Web.ClearCookie()', 'children': []}, {'desc': 'ClearHistory', 'insert': 'Call Plugin.Web.ClearHistory()', 'children': []}, {'desc': 'ClearTemp', 'insert': 'Call Plugin.Web.ClearTemp()', 'children': []}]}, {'desc': 'GetSysInfo 系統信息插件', 'insert': '', 'children': [{'desc': 'GetOSType', 'insert': 'Call Plugin.GetSysInfo.GetOSType()', 'children': []}]}]}, {'desc': '我的命令庫', 'insert': '', 'children': []}]


# ================================================================
# Step11 工人C：命令插入 UI 資料對齊（command.xml / command.ini /
# syntax.xml / STRING 表 / plugin/*.ini / QMScript 範例）
# 上方 COMMAND_TREE 為 command.xml 樹的整理；以下逐項補上原版
# command.ini 有、但命令庫 UI 缺漏的節點，並修正插入模板的
# 參數提示。證據逐項見 ~/workspace/anjian9/step11_audit_C.md。
# ================================================================

def _qm_walk(nodes, path=()):
    for node in nodes:
        yield path + (node["desc"],), node
        yield from _qm_walk(node["children"], path + (node["desc"],))


def _qm_find(desc):
    """以 desc 找第一個節點（分類名在樹中唯一）。"""
    for _path, node in _qm_walk(COMMAND_TREE):
        if node["desc"] == desc:
            return node
    raise KeyError(desc)


def _qm_add(parent_desc, desc, insert, index=None):
    parent = _qm_find(parent_desc)
    if any(c["desc"] == desc for c in parent["children"]):
        return
    node = {"desc": desc, "insert": insert, "children": []}
    if index is None:
        parent["children"].append(node)
    else:
        parent["children"].insert(index, node)


def _qm_set(desc, insert=None, new_desc=None):
    for _path, node in _qm_walk(COMMAND_TREE):
        if node["desc"] == desc:
            if insert is not None:
                node["insert"] = insert
            if new_desc is not None:
                node["desc"] = new_desc


# ---- command.xml 本身的落差 ----
# While：command.xml insertinfo 有完整範本，原整理漏填（雙擊只能插入命令名）
_qm_set("While 如果..則循環",
        "i=10\nWhile i<>0\n    i=i-1\nWend\n//當循環條件成立的時候，反覆執行循環體")
# File 對像：command.xml desc 為「File 對像 」（尾隨空格）
_qm_set("File 對像", new_desc="File 對像 ")

# ---- 鍵盤命令：command.ini/syntax.xml 的硬體(H)/超級(S)模擬版 ----
# 名稱依 STRING 108（硬體模擬按鍵/按住/彈起、超級模擬…），
# 格式依 command.ini [KeyPressH] 等：{鍵盤虛擬碼},{次數}
for _i, (_name, _label) in enumerate((
        ("KeyPressH", "硬體模擬按鍵"), ("KeyDownH", "硬體模擬按住"),
        ("KeyUpH", "硬體模擬彈起"), ("KeyPressS", "超級模擬按鍵"),
        ("KeyDownS", "超級模擬按住"), ("KeyUpS", "超級模擬彈起"))):
    _qm_add("鍵盤命令", "%s %s" % (_name, _label),
            "%s 鍵盤虛擬碼,次數" % _name, index=3 + _i)

# ---- 鼠標命令：command.ini/syntax.xml 的 H/S 版（名稱依 STRING 108）----
_mouse_hs = (
    ("LeftClickH", "硬體模擬左鍵單擊"), ("RightClickH", "硬體模擬右鍵單擊"),
    ("MiddleClickH", "硬體模擬中鍵單擊"),
    ("LeftDoubleClickH", "硬體模擬左鍵雙擊"),
    ("LeftDownH", "硬體模擬左鍵按下"), ("LeftUpH", "硬體模擬左鍵彈起"),
    ("RightDownH", "硬體模擬右鍵按下"), ("RightUpH", "硬體模擬右鍵彈起"),
    ("LeftClickS", "超級模擬左鍵單擊"), ("RightClickS", "超級模擬右鍵單擊"),
    ("MiddleClickS", "超級模擬中鍵單擊"),
    ("LeftDoubleClickS", "超級模擬左鍵雙擊"),
    ("LeftDownS", "超級模擬左鍵按下"), ("LeftUpS", "超級模擬左鍵彈起"),
    ("RightDownS", "超級模擬右鍵按下"), ("RightUpS", "超級模擬右鍵彈起"))
for _i, (_name, _label) in enumerate(_mouse_hs):
    _qm_add("鼠標命令", "%s %s" % (_name, _label),
            "%s 次數" % _name, index=8 + _i)
for _i, (_name, _label, _args) in enumerate((
        ("MoveToH", "硬體模擬滑鼠移動", "X,Y"),
        ("MoveRH", "硬體模擬滑鼠相對移動", "X,Y"),
        ("MoveToS", "超級模擬滑鼠移動", "X,Y"),
        ("MoveRS", "超級模擬滑鼠相對移動", "X,Y"))):
    _qm_add("鼠標命令", "%s %s" % (_name, _label),
            "%s %s" % (_name, _args), index=26 + _i)

# ---- 控制命令：command.ini 有節點、命令庫缺漏的關鍵字 ----
# 名稱依 STRING 108（否則/否則如果/條件結束/循環結束），格式依 command.ini
for _desc, _insert in (
        ("Else 否則", "Else"),
        ("ElseIf 否則如果", "ElseIf 條件 Then"),
        ("Wend While循環結束", "Wend"),
        ("Next For循環結束", "Next"),
        ("Loop Do循環結束", "Loop"),
        ("Until Do循環條件", "Loop Until 條件"),
        ("Case 情況", "Case 情況"),
        ("End If 條件結束", "End If"),
        ("End Select 選擇結束", "End Select"),
        ("End Sub 子程序結束", "End Sub"),
        ("End Function 函數結束", "End Function"),
        ("End Event 事件結束", "End Event"),
        ("Exit Do 退出Do循環", "Exit Do"),
        ("Exit For 退出For循環", "Exit For"),
        ("Exit Sub 退出子程序", "Exit Sub"),
        ("Exit Function 退出函數", "Exit Function"),
        ("Exit Event 退出事件", "Exit Event")):
    _qm_add("控制命令", _desc, _insert)

# ---- 顏色/圖形命令：syntax.xml + STRING 61933 有、命令庫缺漏 ----
_qm_add("顏色/圖形命令", "FindPicEx 查找含透明色的圖形",
        'Call FindPicEx(0,0,1024,768,"圖片.bmp",0.9,"透明色",intX,intY)')
_qm_add("顏色/圖形命令", "ReadMemory 讀取記憶體位址",
        "Call ReadMemory(&H400000,2,輸出值)")

# ---- 其他命令：command.ini [Beep]/[Plugin]/[Lib] ----
_qm_add("其他命令", "Beep 響一聲", "Beep")
_qm_add("其他命令", "Plugin 調用插件命令",
        "Call Plugin.插件名.插件函數()")
_qm_add("其他命令", "Lib 調用命令庫函數",
        "Call Lib.命令庫名.命令庫函數()")
# 清單37：2014 新版唯一新增命令 GetMacroID（command.xml 283→284；
# command.ini [GetMacroID] 格式 {腳本MacroID}=GetMacroID()，簡轉繁）
_qm_add("其他命令", "GetMacroID 得到腳本MacroID",
        "腳本MacroID=GetMacroID()")

# ---- 標準VBS命令：command.ini [True]/[False]/[Preserve] ----
_qm_add("常數", "True 真值", "True")
_qm_add("常數", "False 假值", "False")
_qm_add("語句", "Preserve 保留陣列元素", "ReDim Preserve 數組變量(下標)")

# ---- 插入模板參數提示修正（原模板照插會誤導/報錯）----
# SetSimMode：command.ini 格式為數字（1硬件/2超級），範例 SetSimMode 0/1/2；
# 原模板把提示文字加引號當字串插入，執行必報錯。提示移到 desc。
_qm_set("SetSimMode 設置模擬方式", "SetSimMode 0",
        new_desc="SetSimMode 設置模擬方式(0普通|1硬件|2超級)")
# LogStart：command.ini 舉例 LogStart "C:\a.log"，檔名須加引號
_qm_set("LogStart 開始記錄日誌", 'LogStart "日誌文件名"')
# Randomize：command.ini 無參數格式、範例皆裸寫 Randomize；
# 原模板 Randomize 數值 會把未定義變量當種子
_qm_set("Randomize 語句", "Randomize")
# MsgBox：command.ini 格式 MsgBox {文字},{樣式},{標題}
_qm_set("MsgBox 函數", "變量名=MsgBox(消息字符串,樣式,標題)")
# UBound：command.ini「返回指定數組維數的最大可用下標」，補維數參數
_qm_set("UBound 函數", "變量名=UBound(數組變量,維數)")

# ================================================================
# 插件命令：原模板一律 Call Plugin.X.Y() 空括號，無參數提示。
# 以下依 plugin/*.ini 中文簽名 + QMScript 插件範例呼叫方式，
# 補上參數提示；並補齊 plugin/*.ini 有、命令庫缺漏的方法/分類
# （ColorEx、BkgndColor 兩分類整組缺漏）。
# ================================================================
_PLUGIN_INSERTS = {
    # Color（Color.ini）
    ("Color 顏色插件", "ColorToRGB"):
        'Call Plugin.Color.ColorToRGB("16進制顏色",R,G,B)',
    ("Color 顏色插件", "RGBToColor"):
        "Call Plugin.Color.RGBToColor(R,G,B)",
    ("Color 顏色插件", "ColorToHSL"):
        'Call Plugin.Color.ColorToHSL("16進制顏色",H,S,L)',
    ("Color 顏色插件", "CountColor"):
        '變量名=Plugin.Color.CountColor(左,上,右,下,"16進制顏色值",相似度)',
    ("Color 顏色插件", "FindMutiColor"):
        '變量名=Plugin.Color.FindMutiColor(左,上,右,下,"起點16進制顏色值","多點特徵串",相似度)',
    ("Color 顏色插件", "FindShape"):
        '變量名=Plugin.Color.FindShape(左,上,右,下,"形狀特徵串",相似度)',
    ("Color 顏色插件", "GetRGB"):
        "變量名=Plugin.Color.GetRGB(R,G,B)",
    # File（File.ini）
    ("File 文件插件", "OpenFile"):
        '變量名=Plugin.File.OpenFile("文件全路徑")',
    ("File 文件插件", "CloseFile"):
        "Call Plugin.File.CloseFile(文件句柄)",
    ("File 文件插件", "ReadFile"):
        "變量名=Plugin.File.ReadFile(文件句柄,讀取長度)",
    ("File 文件插件", "ReadFileEx"):
        '變量名=Plugin.File.ReadFileEx("目標文件路徑")',
    ("File 文件插件", "WriteFile"):
        "Call Plugin.File.WriteFile(文件句柄,寫入內容)",
    ("File 文件插件", "WriteFileEx"):
        'Call Plugin.File.WriteFileEx("目標文件路徑",寫入內容)',
    ("File 文件插件", "ReadLine"):
        "變量名=Plugin.File.ReadLine(文件句柄)",
    ("File 文件插件", "WriteLine"):
        "Call Plugin.File.WriteLine(文件句柄,寫入內容)",
    ("File 文件插件", "SeekFile"):
        "Call Plugin.File.SeekFile(文件句柄,讀寫位置)",
    ("File 文件插件", "GetFileLength"):
        '變量名=Plugin.File.GetFileLength("目標文件")',
    ("File 文件插件", "IsFileExit"):
        '變量名=Plugin.File.IsFileExit("目標文件")',
    ("File 文件插件", "CopyFile"):
        'Call Plugin.File.CopyFile("目標文件","存放路徑")',
    ("File 文件插件", "MoveFile"):
        'Call Plugin.File.MoveFile("目標文件","存放路徑")',
    ("File 文件插件", "DeleteFile"):
        'Call Plugin.File.DeleteFile("目標文件")',
    ("File 文件插件", "ReNameFile"):
        'Call Plugin.File.ReNameFile("源文件","目標文件")',
    ("File 文件插件", "CreateFolder"):
        'Call Plugin.File.CreateFolder("創建文件夾路徑")',
    ("File 文件插件", "DeleteFolder"):
        'Call Plugin.File.DeleteFolder("目標文件夾")',
    ("File 文件插件", "ReadINI"):
        '變量名=Plugin.File.ReadINI("小節名","鍵名","INI文件路徑")',
    ("File 文件插件", "WriteINI"):
        'Call Plugin.File.WriteINI("小節名","鍵名",寫入內容,"INI文件路徑")',
    ("File 文件插件", "SelectFile"):
        "變量名=Plugin.File.SelectFile()",
    ("File 文件插件", "SelectDirectory"):
        "變量名=Plugin.File.SelectDirectory()",
    ("File 文件插件", "SetAttrib"):
        'Call Plugin.File.SetAttrib("目標文件",讀寫顯示隱藏)',
    ("File 文件插件", "SetDate"):
        'Call Plugin.File.SetDate("目標文件","日期和時間")',
    # Sys（Sys.ini）
    ("Sys 系統插件", "GetTime"): "變量名=Plugin.Sys.GetTime()",
    ("Sys 系統插件", "GetDir"): "變量名=Plugin.Sys.GetDir(模式)",
    ("Sys 系統插件", "GetCLB"): "變量名=Plugin.Sys.GetCLB()",
    ("Sys 系統插件", "SetCLB"): 'Call Plugin.Sys.SetCLB("文字")',
    ("Sys 系統插件", "GetScRX"): "變量名=Plugin.Sys.GetScRX()",
    ("Sys 系統插件", "GetScRY"): "變量名=Plugin.Sys.GetScRY()",
    ("Sys 系統插件", "GetScDep"): "變量名=Plugin.Sys.GetScDep()",
    ("Sys 系統插件", "SetSc"): "Call Plugin.Sys.SetSc(寬,高,色深)",
    ("Sys 系統插件", "GetOSType"): "變量名=Plugin.Sys.GetOSType()",
    ("Sys 系統插件", "GetHDDSN"): "變量名=Plugin.Sys.GetHDDSN()",
    ("Sys 系統插件", "ExitOS"):
        "Call Plugin.Sys.ExitOS(模式)",  # 0註銷/1關機/2重啟（Sys.ini）
    # Window（Window.ini）
    ("Window 窗口插件", "Find"):
        '變量名=Plugin.Window.Find(類名,"標題")',
    ("Window 窗口插件", "FindEx"):
        '變量名=Plugin.Window.FindEx(父窗口,子窗口,"子窗口類名","子窗口標題")',
    ("Window 窗口插件", "Search"):
        '變量名=Plugin.Window.Search("模糊搜索窗口標題")',
    ("Window 窗口插件", "Foreground"):
        "變量名=Plugin.Window.Foreground()",
    ("Window 窗口插件", "MousePoint"):
        "變量名=Plugin.Window.MousePoint()",
    ("Window 窗口插件", "Active"): "Call Plugin.Window.Active(窗口句柄)",
    ("Window 窗口插件", "Close"): "Call Plugin.Window.Close(窗口句柄)",
    ("Window 窗口插件", "Max"): "Call Plugin.Window.Max(窗口句柄)",
    ("Window 窗口插件", "Min"): "Call Plugin.Window.Min(窗口句柄)",
    ("Window 窗口插件", "Restore"): "Call Plugin.Window.Restore(窗口句柄)",
    ("Window 窗口插件", "Hide"): "Call Plugin.Window.Hide(窗口句柄)",
    ("Window 窗口插件", "Show"): "Call Plugin.Window.Show(窗口句柄)",
    ("Window 窗口插件", "Move"): "Call Plugin.Window.Move(窗口句柄,X坐標,Y坐標)",
    ("Window 窗口插件", "Size"): "Call Plugin.Window.Size(窗口句柄,寬,高)",
    ("Window 窗口插件", "Top"): "Call Plugin.Window.Top(窗口句柄,置頂或取消)",
    ("Window 窗口插件", "GetText"): "變量名=Plugin.Window.GetText(窗口句柄)",
    ("Window 窗口插件", "GetClass"): "變量名=Plugin.Window.GetClass(窗口句柄)",
    ("Window 窗口插件", "IsWindow"): "變量名=Plugin.Window.IsWindow(窗口句柄)",
    ("Window 窗口插件", "GetExePath"):
        "變量名=Plugin.Window.GetExePath(窗口句柄)",
    ("Window 窗口插件", "GetClientRect"):
        "變量名=Plugin.Window.GetClientRect(窗口句柄)",
    ("Window 窗口插件", "GetWindowRect"):
        "變量名=Plugin.Window.GetWindowRect(窗口句柄)",
    ("Window 窗口插件", "GetKeyFocusWnd"):
        "變量名=Plugin.Window.GetKeyFocusWnd()",
    ("Window 窗口插件", "SendString"):
        "Call Plugin.Window.SendString(窗口句柄,字符串)",
    ("Window 窗口插件", "SendKeyPress"):
        "Call Plugin.Window.SendKeyPress(窗口句柄,按鍵碼)",
    ("Window 窗口插件", "SendKeyDown"):
        "Call Plugin.Window.SendKeyDown(窗口句柄,按鍵碼)",
    ("Window 窗口插件", "SendKeyUp"):
        "Call Plugin.Window.SendKeyUp(窗口句柄,按鍵碼)",
    # Bkgnd（Bkgnd.ini）
    ("Bkgnd 後台插件", "LeftClick"):
        "Call Plugin.Bkgnd.LeftClick(窗口句柄,X坐標,Y坐標)",
    ("Bkgnd 後台插件", "LeftDoubleClick"):
        "Call Plugin.Bkgnd.LeftDoubleClick(窗口句柄,X坐標,Y坐標)",
    ("Bkgnd 後台插件", "RightClick"):
        "Call Plugin.Bkgnd.RightClick(窗口句柄,X坐標,Y坐標)",
    ("Bkgnd 後台插件", "KeyPress"):
        "Call Plugin.Bkgnd.KeyPress(窗口句柄,按鍵碼)",
    ("Bkgnd 後台插件", "KeyDown"):
        "Call Plugin.Bkgnd.KeyDown(窗口句柄,按鍵碼)",
    ("Bkgnd 後台插件", "KeyUp"):
        "Call Plugin.Bkgnd.KeyUp(窗口句柄,按鍵碼)",
    ("Bkgnd 後台插件", "SendString"):
        "Call Plugin.Bkgnd.SendString(窗口句柄,字符串)",
    ("Bkgnd 後台插件", "GetPixelColor"):
        "變量名=Plugin.Bkgnd.GetPixelColor(窗口句柄,X坐標,Y坐標)",
    ("Bkgnd 後台插件", "FindColor"):
        '變量名=Plugin.Bkgnd.FindColor(窗口句柄,左,上,右,下,"16進制顏色值")',
    ("Bkgnd 後台插件", "FindColorEx"):
        '變量名=Plugin.Bkgnd.FindColorEx(窗口句柄,左,上,右,下,"16進制顏色值",查找類型,相似度)',
    ("Bkgnd 後台插件", "FindCenterColor"):
        '變量名=Plugin.Bkgnd.FindCenterColor(窗口句柄,左,上,右,下,"16進制顏色值")',
    # Msg（Msg.ini）
    ("Msg 信息提示插件", "Tips"): 'Call Plugin.Msg.Tips("信息內容")',
    ("Msg 信息提示插件", "ShowScrTXT"):
        'Call Plugin.Msg.ShowScrTXT(左,上,右,下,"填寫內容","字體顏色")',
    ("Msg 信息提示插件", "HideScrTXT"): "Call Plugin.Msg.HideScrTXT()",
    ("Msg 信息提示插件", "SendSMS"):
        '變量名=Plugin.Msg.SendSMS("用戶","密碼","接收方","短信內容")',
    # Media（Media.ini）
    ("Media 多媒體插件", "Play"): 'Call Plugin.Media.Play("音樂路徑")',
    ("Media 多媒體插件", "Stop"): "Call Plugin.Media.Stop()",
    ("Media 多媒體插件", "Beep"): "Call Plugin.Media.Beep(音頻頻率,時間)",
    ("Media 多媒體插件", "Vol"): "Call Plugin.Media.Vol(音量值)",
    # Encrypt（Encrypt.ini）
    ("Encrypt 加解密插件", "Md5String"):
        '變量名=Plugin.Encrypt.Md5String("字符串")',
    ("Encrypt 加解密插件", "Md5File"):
        '變量名=Plugin.Encrypt.Md5File("文件路徑")',
    # Console（Console.ini）
    ("Console 控制台插件", "Open"): "Call Plugin.Console.Open()",
    ("Console 控制台插件", "Close"): "Call Plugin.Console.Close()",
    ("Console 控制台插件", "ReadLine"): "變量名=Plugin.Console.ReadLine()",
    ("Console 控制台插件", "WriteLine"):
        'Call Plugin.Console.WriteLine("字符串")',
    ("Console 控制台插件", "WaitKey"): "變量名=Plugin.Console.WaitKey()",
    # Pic（Pic.ini）
    ("Pic 圖像插件", "PrintScreen"):
        'Call Plugin.Pic.PrintScreen(左,上,右,下,"保存文件路徑")',
    # Net（Net.ini）
    ("Net 網絡插件", "DialUp"): '變量名=Plugin.Net.DialUp("網絡連接名字")',
    ("Net 網絡插件", "HangUp"): "Call Plugin.Net.HangUp()",
    ("Net 網絡插件", "IsOnline"): "變量名=Plugin.Net.IsOnline()",
    # Memory（Memory.ini）
    ("Memory 內存插件", "Read8Bit"):
        "變量名=Plugin.Memory.Read8Bit(窗口句柄,內存地址)",
    ("Memory 內存插件", "Read16Bit"):
        "變量名=Plugin.Memory.Read16Bit(窗口句柄,內存地址)",
    ("Memory 內存插件", "Read32Bit"):
        "變量名=Plugin.Memory.Read32Bit(窗口句柄,內存地址)",
    ("Memory 內存插件", "ReadSingle"):
        "變量名=Plugin.Memory.ReadSingle(窗口句柄,內存地址)",
    ("Memory 內存插件", "ReadDouble"):
        "變量名=Plugin.Memory.ReadDouble(窗口句柄,內存地址)",
    ("Memory 內存插件", "ReadString"):
        "變量名=Plugin.Memory.ReadString(窗口句柄,內存地址,長度)",
    ("Memory 內存插件", "Find8Bit"):
        "變量名=Plugin.Memory.Find8Bit(窗口句柄,匹配值,起始地址,終止地址,移動步長)",
    ("Memory 內存插件", "Find16Bit"):
        "變量名=Plugin.Memory.Find16Bit(窗口句柄,匹配值,起始地址,終止地址,移動步長)",
    ("Memory 內存插件", "Find32Bit"):
        "變量名=Plugin.Memory.Find32Bit(窗口句柄,匹配值,起始地址,終止地址,移動步長)",
    ("Memory 內存插件", "FindString"):
        "變量名=Plugin.Memory.FindString(窗口句柄,匹配值,起始地址,終止地址,移動步長)",
    ("Memory 內存插件", "GetProcessLive"):
        "變量名=Plugin.Memory.GetProcessLive(窗口句柄)",
    ("Memory 內存插件", "SetProcessLive"):
        "Call Plugin.Memory.SetProcessLive(窗口句柄,進程等級)",
    ("Memory 內存插件", "TerminateProc"):
        "Call Plugin.Memory.TerminateProc(窗口句柄)",
    # Office（Office.ini）
    ("Office 辦公文檔插件", "OpenXls"):
        'Call Plugin.Office.OpenXls("文件路徑")',
    ("Office 辦公文檔插件", "CloseXls"): "Call Plugin.Office.CloseXls()",
    ("Office 辦公文檔插件", "ReadXls"):
        "變量名=Plugin.Office.ReadXls(工作表頁,行,列)",
    ("Office 辦公文檔插件", "WriteXls"):
        "Call Plugin.Office.WriteXls(工作表頁,行,列,寫入內容)",
    # Web（Web.ini）
    ("Web 網頁插件", "Bind"): '變量名=Plugin.Web.Bind("進程名")',
    ("Web 網頁插件", "Go"): 'Call Plugin.Web.Go("URL地址")',
    ("Web 網頁插件", "HtmlClick"):
        'Call Plugin.Web.HtmlClick("網頁元素特徵碼")',
    ("Web 網頁插件", "HtmlInput"):
        'Call Plugin.Web.HtmlInput(值,"網頁元素特徵串")',
    ("Web 網頁插件", "HtmlGet"):
        '變量名=Plugin.Web.HtmlGet("類型","網頁元素特徵串")',
    ("Web 網頁插件", "LeftClick"): "Call Plugin.Web.LeftClick(X坐標,Y坐標)",
    ("Web 網頁插件", "KeyPress"): "Call Plugin.Web.KeyPress(按鍵虛擬碼)",
    ("Web 網頁插件", "Tips"): 'Call Plugin.Web.Tips("字符串")',
    ("Web 網頁插件", "SetSize"): "Call Plugin.Web.SetSize(寬度,高度)",
    ("Web 網頁插件", "ClearCookie"): "Call Plugin.Web.ClearCookie()",
    ("Web 網頁插件", "ClearHistory"): "Call Plugin.Web.ClearHistory()",
    ("Web 網頁插件", "ClearTemp"): "Call Plugin.Web.ClearTemp()",
    # GetSysInfo（GetSysInfo.ini）
    ("GetSysInfo 系統信息插件", "GetOSType"):
        "變量名=Plugin.GetSysInfo.GetOSType()",
}
for (_cat, _method), _insert in _PLUGIN_INSERTS.items():
    for _child in _qm_find(_cat)["children"]:
        if _child["desc"] == _method:
            _child["insert"] = _insert

# ---- plugin/*.ini 有、命令庫缺漏的方法（插入模板同上原則）----
_PLUGIN_ADDS = {
    "Color 顏色插件": (
        ("FindMutiColorEx",
         '變量名=Plugin.Color.FindMutiColorEx(左,上,右,下,"起點16進制顏色值","多點特徵串",相似度,查找方向)'),
        ("GetPixelColor",
         "變量名=Plugin.Color.GetPixelColor(屏幕X坐標,屏幕Y坐標,模式)"),
    ),
    "File 文件插件": (
        ("ExistFile", '變量名=Plugin.File.ExistFile("目標文件")'),
    ),
    "Sys 系統插件": (
        ("GetDateTime", "變量名=Plugin.Sys.GetDateTime()"),
    ),
    "Window 窗口插件": (
        ("CloseEx", "Call Plugin.Window.CloseEx(窗口句柄)"),
        ("SetClientSize", "Call Plugin.Window.SetClientSize(窗口句柄,寬,高)"),
        ("SetText", "Call Plugin.Window.SetText(窗口句柄,字符串)"),
        ("SearchEx",
         '變量名=Plugin.Window.SearchEx("窗口類名","窗口標題",查找方式)'),
        ("GetTextEx", "變量名=Plugin.Window.GetTextEx(窗口句柄,類型)"),
    ),
    "Bkgnd 後台插件": (
        ("MiddleClick", "Call Plugin.Bkgnd.MiddleClick(窗口句柄,X坐標,Y坐標)"),
        ("LeftDown", "Call Plugin.Bkgnd.LeftDown(窗口句柄,X坐標,Y坐標)"),
        ("LeftUp", "Call Plugin.Bkgnd.LeftUp(窗口句柄,X坐標,Y坐標)"),
        ("RightDown", "Call Plugin.Bkgnd.RightDown(窗口句柄,X坐標,Y坐標)"),
        ("RightUp", "Call Plugin.Bkgnd.RightUp(窗口句柄,X坐標,Y坐標)"),
        ("MoveTo", "Call Plugin.Bkgnd.MoveTo(窗口句柄,X坐標,Y坐標)"),
    ),
    "Memory 內存插件": (
        ("ReadBinary",
         "變量名=Plugin.Memory.ReadBinary(窗口句柄,內存地址,讀取長度)"),
        ("FindBinary",
         "變量名=Plugin.Memory.FindBinary(窗口句柄,搜索二進制數據,匹配長度,起始地址,中止地址,移動步長,改值)"),
    ),
    "Web 網頁插件": (
        ("Save", '變量名=Plugin.Web.Save("網址","文件名")'),
        ("Back", "Call Plugin.Web.Back()"),
        ("Forward", "Call Plugin.Web.Forward()"),
        ("Refresh", "Call Plugin.Web.Refresh(模式)"),
        ("TabNew", "Call Plugin.Web.TabNew()"),
        ("TabGoto", "Call Plugin.Web.TabGoto(標籤序號)"),
        ("TabClose", "Call Plugin.Web.TabClose()"),
        ("ScrollTo", "Call Plugin.Web.ScrollTo(X坐標,Y坐標)"),
        ("GetURL", "變量名=Plugin.Web.GetURL()"),
        ("HtmlCheck", 'Call Plugin.Web.HtmlCheck(值,"網頁元素特徵串")'),
        ("HtmlSelect", 'Call Plugin.Web.HtmlSelect(值,"網頁元素特徵串")'),
        ("HtmlExists", '變量名=Plugin.Web.HtmlExists("特徵字符串")'),
        ("RunJS", '變量名=Plugin.Web.RunJS("類型","查詢語句")'),
        ("MoveTo", "Call Plugin.Web.MoveTo(X坐標,Y坐標)"),
        ("LeftDown", "Call Plugin.Web.LeftDown(X坐標,Y坐標)"),
        ("LeftUp", "Call Plugin.Web.LeftUp(X坐標,Y坐標)"),
        ("LeftDoubleClick", "Call Plugin.Web.LeftDoubleClick(X坐標,Y坐標)"),
        ("KeyDown", "Call Plugin.Web.KeyDown(按鍵虛擬碼)"),
        ("KeyUp", "Call Plugin.Web.KeyUp(按鍵虛擬碼)"),
        ("GetHwnd", "變量名=Plugin.Web.GetHwnd()"),
        ("SendString", 'Call Plugin.Web.SendString("字符串")'),
        ("GetDialogContent", "變量名=Plugin.Web.GetDialogContent()"),
        ("GetTitle", "變量名=Plugin.Web.GetTitle()"),
    ),
    "GetSysInfo 系統信息插件": (
        ("GetScreenResolutionX",
         "變量名=Plugin.GetSysInfo.GetScreenResolutionX()"),
        ("GetScreenResolutionY",
         "變量名=Plugin.GetSysInfo.GetScreenResolutionY()"),
        ("GetColorDep", "變量名=Plugin.GetSysInfo.GetColorDep()"),
        ("GetTime", "變量名=Plugin.GetSysInfo.GetTime()"),
        ("GetDateTime", "變量名=Plugin.GetSysInfo.GetDateTime()"),
        ("GetHDDSerialNumber",
         "變量名=Plugin.GetSysInfo.GetHDDSerialNumber()"),
    ),
}
for _cat, _methods in _PLUGIN_ADDS.items():
    for _method, _insert in _methods:
        _qm_add(_cat, _method, _insert)

# ---- 整組缺漏的插件分類（ColorEx.ini / BkgndColor.ini；
#      BkgndColor 亦見 syntax.xml 關鍵字表）----
_qm_add("插件命令", "ColorEx 顏色插件增強版", "", index=1)
for _method, _insert in (
        ("PrintScreen",
         "變量名=Plugin.ColorEx.PrintScreen(左,上,右,下)"),
        ("Free", "Call Plugin.ColorEx.Free()"),
        ("FindColor",
         '變量名=Plugin.ColorEx.FindColor(左,上,右,下,"16進制顏色值",相似度,查找方式)'),
        ("FindMultiColor",
         '變量名=Plugin.ColorEx.FindMultiColor(左,上,右,下,"起點16進制顏色值","多點特徵串",相似度,查找方式)'),
        ("FindShape",
         '變量名=Plugin.ColorEx.FindShape(左,上,右,下,"形狀特徵串",相似度,查找方式)'),
        ("FindPic",
         '變量名=Plugin.ColorEx.FindPic(左,上,右,下,"圖片路徑",相似度,查找方式)')):
    _qm_add("ColorEx 顏色插件增強版", _method, _insert)

_qm_add("插件命令", "BkgndColor 後台取色找色", "")
# 移到 Bkgnd 分類之後（原版 plugin 目錄順序 Bkgnd、BkgndColor 相鄰）
_plugin_children = _qm_find("插件命令")["children"]
_bkgndcolor = _plugin_children.pop()
_bkgnd_idx = next(i for i, c in enumerate(_plugin_children)
                  if c["desc"] == "Bkgnd 後台插件")
_plugin_children.insert(_bkgnd_idx + 1, _bkgndcolor)
for _method, _insert in (
        ("GetPixelColor",
         "變量名=Plugin.BkgndColor.GetPixelColor(窗口句柄,橫坐標,縱坐標)"),
        ("FindColor",
         '變量名=Plugin.BkgndColor.FindColor(窗口句柄,左,上,右,下,"顏色")'),
        ("FindCenterColor",
         '變量名=Plugin.BkgndColor.FindCenterColor(窗口句柄,左,上,右,下,"顏色")'),
        ("FindColorEx",
         '變量名=Plugin.BkgndColor.FindColorEx(窗口句柄,左,上,右,下,"顏色",查找類型,相似度)')):
    _qm_add("BkgndColor 後台取色找色", _method, _insert)

del _qm_walk, _qm_find, _qm_add, _qm_set
del _PLUGIN_INSERTS, _PLUGIN_ADDS

# ================================================================
# Step12 工人B：command.xml 全部節點 + command.ini 逐條核對
# 證據：evidence/original/QuickMacroPortable/doc/command.xml（333 節點，
# Big5；宣告 gb2312 不實）、command.ini（122 節，Big5）。
# 上輪（Step11 工人C）已補節點/模板者不重複；以下為本輪新修正，
# 逐項清單見 ~/workspace/anjian9/step12_audit_B.md。
# ================================================================

def _s12_walk(nodes, path=()):
    for node in nodes:
        yield path + (node["desc"],), node
        yield from _s12_walk(node["children"], path + (node["desc"],))


def _s12_find(parent_desc, desc=None):
    """找分類節點；給 desc 時找其直接子節點（避免同名插件方法誤改）。"""
    for _path, node in _s12_walk(COMMAND_TREE):
        if node["desc"] == parent_desc:
            if desc is None:
                return node
            for child in node["children"]:
                if child["desc"] == desc:
                    return child
            raise KeyError((parent_desc, desc))
    raise KeyError(parent_desc)


def _s12_set(parent_desc, desc, insert):
    _s12_find(parent_desc, desc)["insert"] = insert


def _s12_add(parent_desc, desc, insert):
    parent = _s12_find(parent_desc)
    if not any(c["desc"] == desc for c in parent["children"]):
        parent["children"].append(
            {"desc": desc, "insert": insert, "children": []})


def _s12_reorder(parent_desc, order):
    parent = _s12_find(parent_desc)
    by_desc = {c["desc"]: c for c in parent["children"]}
    assert set(by_desc) == set(order), (parent_desc, set(by_desc) ^ set(order))
    parent["children"] = [by_desc[d] for d in order]


# ---- 一、插入模板參數名/形式對 command.ini「格式：」行 ----
# GetCursorPos：ini:244 Call GetCursorPos(返回屏幕x坐標,返回屏幕y坐標)
_s12_set("鼠標命令", "GetCursorPos 得到鼠標位置坐標",
         "Call GetCursorPos(返回屏幕x坐標,返回屏幕y坐標)")
# FindColor/Ex/Center/FindPic：ini:479/483/486/491 皆 Call 名(參數)，
# 返回參數名為返回x坐標/返回y坐標（原模板裸命令 + intX/intY）
_s12_set("顏色/圖形命令", "FindColor 找色",
         'Call FindColor(0,0,1024,768,"0000FF",返回x坐標,返回y坐標)')
_s12_set("顏色/圖形命令", "FindColorEx 模糊找色",
         'Call FindColorEx(0,0,1024,768,"0000FF",0,0.9,返回x坐標,返回y坐標)')
_s12_set("顏色/圖形命令", "FindCenterColor 中心找色",
         'Call FindCenterColor(0,0,1024,768,"0000FF",返回x坐標,返回y坐標)')
_s12_set("顏色/圖形命令", "FindPic 找圖",
         'Call FindPic(0,0,1024,768,"圖片.bmp",0.9,返回x坐標,返回y坐標)')
# GetPixelColor：ini:475 {變量名} = GetPixelColor(屏幕X坐標,屏幕Y坐標)
_s12_set("顏色/圖形命令", "GetPixelColor 得到指定點顏色",
         "變量名=GetPixelColor(屏幕X坐標,屏幕Y坐標)")
# RunApp：ini:627 Call RunApp(要運行的程序或者文件路徑)
_s12_set("其他命令", "RunApp 運行", 'Call RunApp("要運行的程序或者文件路徑")')
# MoveTo/MoveR 與 H/S 版：ini:169/178/194/199/204/209
# 參數名為 X坐標/Y坐標、X偏移距離/Y偏移距離（原模板只寫 X,Y）
_s12_set("鼠標命令", "MoveTo 鼠標移動", "MoveTo X坐標,Y坐標")
_s12_set("鼠標命令", "MoveR 鼠標相對移動", "MoveR X偏移距離,Y偏移距離")
_s12_set("鼠標命令", "MoveToH 硬體模擬滑鼠移動", "MoveToH X坐標,Y坐標")
_s12_set("鼠標命令", "MoveRH 硬體模擬滑鼠相對移動", "MoveRH X偏移距離,Y偏移距離")
_s12_set("鼠標命令", "MoveToS 超級模擬滑鼠移動", "MoveToS X坐標,Y坐標")
_s12_set("鼠標命令", "MoveRS 超級模擬滑鼠相對移動", "MoveRS X偏移距離,Y偏移距離")
# GetCursorShape：ini:248 {變量名} = GetCursorShape({形狀特徵碼方式})
_s12_set("鼠標命令", "GetCursorShape 得到鼠標形狀",
         "變量名=GetCursorShape(0)")
# Goto/Rem/Call：ini:389 Goto {標號}、385 Rem {文字}、418 Call {函數或者過程名}
_s12_set("控制命令", "Goto 跳轉到標記", "Goto 標號")
_s12_set("控制命令", "Rem 標記/註釋", "Rem 文字")
_s12_set("控制命令", "Call 調用過程", "Call 函數或者過程名")
# ElseIf/Select/Do/Until：ini:292 ElseIf {表達式} Then、335 Select Case
# {變量名}、357 Do While {表達式}、379 Do Until {表達式}（原 Until
# 模板寫 Loop Until，為另一種語法，與 ini 格式不符）
_s12_set("控制命令", "ElseIf 否則如果", "ElseIf 表達式 Then")
_s12_set("控制命令", "Select Case 情況條件選擇",
         "Select Case 變量名\nCase 0\n    //情況1\nCase 1\n"
         "    //情況2\nCase Else\n    //否則\nEnd Select")
_s12_set("控制命令", "Do While/Until 循環",
         "Do While 表達式\n    Exit Do\n    //退出循環\nLoop")
_s12_set("控制命令", "Until Do循環條件", "Do Until 表達式")
# IfColor：ini:264 參數名 X坐標/Y坐標/顏色/判斷條件(0等於 1不等於
# 2近似等於)，補參數名與判斷條件對照註釋
_s12_set("控制命令", "IfColor 顏色判斷",
         'IfColor X坐標,Y坐標,"FFFFFF",0 Then\n'
         "    //判斷條件：0等於 1不等於 2近似等於\n"
         "    //顏色一樣\nElse    \n    //顏色不一樣\nEnd If")
# Dim/ReDim/Global：ini:495 Dim {變量名}、499 ReDim {數組變量名}
# （舉例 504 ReDim a(i) 帶下標）、519 Global {變量名}
_s12_set("語句", "Dim 語句", "Dim 變量名")
_s12_set("語句", "ReDim 語句", "ReDim 數組變量名(下標)")
_s12_set("多線程命令", "Global 定義全局變量名", "Global 變量名")
# TracePrint/Import/PutAttachment/BeginThread：ini:614 {要輸出的信息}、
# 605-606 Import {vbs文件} 或 {插件dll文件}、596 {要釋放的文件}、
# 659 {返回線程ID} = BeginThread(過程名)
_s12_set("其他命令", "TracePrint 調試輸出", "TracePrint 要輸出的信息")
_s12_set("其他命令", "Import 導入命令", 'Import "vbs文件或插件dll文件"')
_s12_set("其他命令", "PutAttachment 釋放附件",
         'PutAttachment "路徑","要釋放的文件"')
_s12_set("多線程命令", "BeginThread 同時運行過程",
         "返回線程ID=BeginThread(過程名)")

# ---- 二、command.ini 有節、命令庫缺漏的節點 ----
# UserVar 下拉型：ini:589-593（默認顯示選項編號從 0 開始）
_s12_add("其他命令", "UserVar DropList下拉型",
         'UserVar 變量=DropList{"選項0":"值0"|"選項1":"值1"}=0 "註釋"')
# Then/Event/End/Exit/End With：ini:301-303、406-413、436-444、461-468
_s12_add("控制命令", "Then 條件成立", "Then")
_s12_add("控制命令", "Event 事件處理過程",
         "Event 窗體名.控件名.事件名\n    //事件處理過程\nEnd Event")
_s12_add("控制命令", "End 結束配對", "End 關鍵字配對")
_s12_add("控制命令", "Exit 退出配對", "Exit 關鍵字配對")
_s12_add("控制命令", "End With 結束With結構", "End With")
# VBSBegin/VBSEnd 單獨節點：ini:563-577（原只有合併節點）
_s12_add("其他命令", "VBSBegin VBS塊開始", "VBSBegin")
_s12_add("其他命令", "VBSEnd VBS塊結束", "VBSEnd")

# ---- 三、順序：Step11 補入節點原全堆在分類尾端，改依 ini 節序
# 鄰接相關命令（xml 原有節點相對順序不變）----
_s12_reorder("控制命令", [
    "IfColor 顏色判斷", "For 循環", "Next For循環結束",
    "Exit For 退出For循環", "If 如果..則", "ElseIf 否則如果", "Else 否則",
    "Then 條件成立", "End If 條件結束", "While 如果..則循環",
    "Wend While循環結束",
    "Goto 跳轉到標記", "Call 調用過程", "Rem 標記/註釋", "Sub 子程序",
    "End Sub 子程序結束", "Exit Sub 退出子程序", "Function 函數",
    "End Function 函數結束", "Exit Function 退出函數",
    "Event 事件處理過程", "End Event 事件結束", "Exit Event 退出事件",
    "Select Case 情況條件選擇", "Case 情況", "End Select 選擇結束",
    "Do While/Until 循環", "Loop Do循環結束", "Until Do循環條件",
    "Exit Do 退出Do循環", "End 結束配對", "Exit 退出配對",
    "End With 結束With結構", "EndScript 腳本停止運行",
    "ExitScript 腳本退出運行", "RestartScript 重啟腳本運行"])
# 其他命令：ini 節序 SetSimMode(618)→Beep(623)→RunApp(626)→
# Plugin(630)→Lib(634)→LogStart(638)，Beep/Plugin/Lib 不再堆尾端
_s12_reorder("其他命令", [
    "Delay 延時", "SayString 輸入文本", "MessageBox 彈出對話框",
    "RunApp 運行", "UserVar 用戶定義變量", "UserVar DropList下拉型",
    "SetSimMode 設置模擬方式(0普通|1硬件|2超級)", "Beep 響一聲",
    "Import 導入命令", "VBSBegin..VBSEnd VBS執行塊",
    "VBSBegin VBS塊開始", "VBSEnd VBS塊結束", "PutAttachment 釋放附件",
    "// 腳本註釋", "TracePrint 調試輸出", "Plugin 調用插件命令",
    "Lib 調用命令庫函數", "LogStart 開始記錄日誌", "LogStop 停止日誌記錄",
    # 清單40：GetMacroID（清單37 新增）補入排序表，修 import 斷言
    "GetMacroID 得到腳本MacroID"])
# 語句：ini 節序 ReDim(498)→Preserve(508)，Preserve 移到 ReDim 後
_s12_reorder("語句", [
    "Call 語句", "Const 語句", "Dim 語句", "Erase 語句", "Function 語句",
    "Randomize 語句", "ReDim 語句", "Preserve 保留陣列元素", "Set 語句"])

# ---- 四、command.xml 節點屬性補回（原整理只留 desc/insert/children，
# icon/helpfile/insertdialog/insertgui/CDATA 說明全遺失）----
# 根節點（xml:2 desc/icon + CDATA 說明）
COMMAND_ROOT = {
    "desc": "按鍵精靈 - 全部命令", "icon": "011",
    "help": ("歡迎您使用按鍵精靈命令庫！這裡包含了按鍵精靈官方目前支持的"
             "所有命令，每個命令都有盡可能詳細的幫助和例子，希望能對您"
             "開發腳本提供幫助。介紹一些小技巧：<br>1. 選中命令可以看到"
             "這個命令的幫助 <br>2. 某些命令可以直接插入到代碼裡 <br>"
             "3. 雙擊命令可以插入代碼。"),
}
# 分類 CDATA 說明（xml:22/146/194-206/456/459）
_S12_HELP = {
    "基本命令": ("按鍵精靈基本命令是按鍵精靈的核心，主要包括鍵盤鼠標模擬、"
                 "基本邏輯判斷、核心功能命令等關鍵命令，具有使用簡單、"
                 "效率高的特點，通常是您編寫腳本的必備功能"),
    "界面事件": ("按鍵精靈界面事件是按鍵精靈的新增功能界面互動事件，主要"
                 "包括按鈕、輸入框、多選框、下拉框控件等事件，通常是您"
                 "編寫腳本的必備功能"),
    "標準VBS命令": (
        "VB Script語言介紹\n"
        "VBS語言是微軟公司提供的一種程序開發語言，它將靈活的腳本應用於"
        "更廣泛的領域，據不完全統計，使用VBS腳本語言的用戶數是同類產品"
        "中全球最多的，具有大量的教程等學習資料。\n\n"
        "按鍵精靈中的VBS語言\n"
        "按鍵精靈首創在鍵盤鼠標模擬類軟件中引入高級語言，無限擴展了按鍵"
        "精靈的語言功能。使用微軟提供的VBS引擎，具有無可比擬的兼容性和"
        "穩定性。\n\n"
        "VBS語句的特點\n"
        "* 指令豐富：上百個標準函數可以隨意供您使用\n"
        "* 效率較低：比起按鍵精靈本身的語句，使用VBS語句的效率會有一"
        "定的降低\n"
        "* 穩定性好：微軟提供的VBS引擎是Windows操作平台的一部分，穩定性"
        "極佳\n\n"
        "如何在按鍵精靈裡使用VBS語句？\n"
        "按鍵精靈支持大部分標準的VBS命令(除了一些多行指令，比如if,for,"
        "while等)，您可以在腳本中直接使用這些命令。"),
    "插件命令": ("按鍵精靈插件是按鍵精靈提供的一種開放的功能接口。只要您"
                 "稍懂一點編寫程序的知識，就可以通過自己寫按鍵精靈插件，"
                 "實現比較特殊、高級的功能。按鍵精靈官方會不斷擴充插件的"
                 "功能，也歡迎您把自己寫的插件提交給我們，和大家共同分享"
                 "您的智慧！"),
    "我的命令庫": ("我的命令庫是按鍵精靈提供的一種開放的功能接口。只要您"
                   "稍懂一點按鍵腳本編寫的知識，就可以通過自己寫我的命令"
                   "庫，實現比較特殊、高級的功能。"),
}
# insertdialog（xml 46 節點，含 5 個空值）：desc -> 對話框名
_S12_DIALOG = {
    "KeyPress 按鍵": "Keybd.KeyPress", "KeyDown 按下": "Keybd.KeyPress",
    "KeyUp 彈起": "Keybd.KeyPress", "WaitKey 等待按任意鍵": "Keybd.WaitKey",
    "GetLastKey 檢測上次按鍵": "Keybd.WaitKey",
    "LeftClick 左鍵單擊": "Mouse.Click", "LeftDown 左鍵按下": "Mouse.Click",
    "LeftUp 左鍵彈起": "Mouse.Click",
    "LeftDoubleClick 左鍵雙擊": "Mouse.Click",
    "RightClick 右鍵單擊": "Mouse.Click",
    "RightDown 右鍵按下": "Mouse.Click",
    "RightUp 右鍵彈起": "Mouse.Click",
    "MiddleClick 中鍵單擊": "Mouse.Click", "MoveTo 鼠標移動": "Mouse.MoveTo",
    "MoveR 鼠標相對移動": "Mouse.MoveR", "MouseWheel 鼠標滾輪": "Mouse.Wheel",
    "SaveMousePos 保存當前鼠標所在位置": "Mouse.SaveMousePos",
    "RestoreMousePos 恢復上次保存的鼠標位置": "Mouse.SaveMousePos",
    "LockMouse 鎖定鼠標位置": "Mouse.LockMouse",
    "UnlockMouse 解除鼠標鎖定": "Mouse.LockMouse",
    "WaitClick 按任意鼠標鍵繼續": "Mouse.WaitClick",
    "GetLastClick 檢測上次按過的鼠標鍵": "Mouse.WaitClick",
    "GetCursorPos 得到鼠標位置坐標": "Mouse.GetCursorPos",
    "GetCursorShape 得到鼠標形狀": "Mouse.GetCursorShape",
    "IfColor 顏色判斷": "Control.IfColor", "For 循環": "Control.for",
    "If 如果..則": "Control.If", "While 如果..則循環": "Control.If",
    "Goto 跳轉到標記": "Control.Goto", "Call 調用過程": "Control.Goto",
    "Rem 標記/註釋": "Control.Rem", "Sub 子程序": "Control.Rem",
    "Function 函數": "", "Select Case 情況條件選擇": "",
    "Do While/Until 循環": "", "EndScript 腳本停止運行": "Control.EndScript",
    "ExitScript 腳本退出運行": "", "RestartScript 重啟腳本運行": "",
    "Delay 延時": "Other.Delay", "SayString 輸入文本": "Other.SayString",
    "MessageBox 彈出對話框": "Other.MessageBox", "RunApp 運行": "Other.RunApp",
    "UserVar 用戶定義變量": "Other.UserVar",
}
# helpfile 例外（其餘依分類規則 qm./qui./vbs.vsXXX + 命令名推得，
# 已逐節點與 xml 核對，見 step12_audit_B.md 驗證）
_S12_HELPFILE_EXC = {
    "For 循環": "qm.for", "Select Case 情況條件選擇": "qm.Select",
    "Do While/Until 循環": "qm.Do", "// 腳本註釋": "qm.Rem2",
    "VBSBegin..VBSEnd VBS執行塊": "qm.VBSBegin",
    "顏色常數": "vbs.vsconColor", "比較常數": "vbs.vsconCompare",
    "日期和時間常數": "vbs.vsconDateTime",
    "日期格式常數": "vbs.vsconDateFormat",
    "DriveType 常數": "vbs.vsconDriveType",
    "FileAttributes 常數": "vbs.vsconFileAttribute",
    "文件輸入/輸出常數": "vbs.vsconFileIO", "其他常數": "vbs.vsconMisc",
    "MsgBox 常數": "vbs.vsconMsgBox",
    "SpecialFolder 常數": "vbs.vsconSpecialFolder",
    "字符串常數": "vbs.vsconString", "Tristate 常數": "vbs.vsconTriState",
    "VarType 常數": "vbs.vsconVarType",
    "Fix 函數": "vbs.vsfctInt", "RTrim 函數": "vbs.vsfctLTrim",
    "Trim 函數": "vbs.vsfctLTrim", "UCase 函數": "vbs.vsfctUcase",
    "CStr 函數": "vbs.vsfctCstr",
    "ScriptEngineMinorVersion 函數": "vbs.vsfctScriptEngine",
    "FileSystemObject 對像": "vbs.vsobjFileSystem",
    "加法運算符 (+)": "vbs.vsoprAdd", "連接運算符": "vbs.vsoprConcatenation",
    "除法運算符 (/)": "vbs.vsoprDivide",
    "求冪運算符 (^)": "vbs.vsoprExponentiation",
    "整數除法運算符 (\\)": "vbs.vsoprIntegerDivide",
    "乘法運算符 (*)": "vbs.vsoprMultiply",
    "求負運算符 (-)": "vbs.vsoprSubtract",
    "運算符優先級": "vbs.vsgrpOperatorPrecedence",
    "減法運算符 (-)": "vbs.vsoprSubtract",
}
# Step11/12 補入、xml 無此節點者：不套 icon/helpfile（無證據不編造）
_S12_NO_XML = {
    "KeyPressH 硬體模擬按鍵", "KeyDownH 硬體模擬按住", "KeyUpH 硬體模擬彈起",
    "KeyPressS 超級模擬按鍵", "KeyDownS 超級模擬按住", "KeyUpS 超級模擬彈起",
    "LeftClickH 硬體模擬左鍵單擊", "RightClickH 硬體模擬右鍵單擊",
    "MiddleClickH 硬體模擬中鍵單擊", "LeftDoubleClickH 硬體模擬左鍵雙擊",
    "LeftDownH 硬體模擬左鍵按下", "LeftUpH 硬體模擬左鍵彈起",
    "RightDownH 硬體模擬右鍵按下", "RightUpH 硬體模擬右鍵彈起",
    "LeftClickS 超級模擬左鍵單擊", "RightClickS 超級模擬右鍵單擊",
    "MiddleClickS 超級模擬中鍵單擊", "LeftDoubleClickS 超級模擬左鍵雙擊",
    "LeftDownS 超級模擬左鍵按下", "LeftUpS 超級模擬左鍵彈起",
    "RightDownS 超級模擬右鍵按下", "RightUpS 超級模擬右鍵彈起",
    "MoveToH 硬體模擬滑鼠移動", "MoveRH 硬體模擬滑鼠相對移動",
    "MoveToS 超級模擬滑鼠移動", "MoveRS 超級模擬滑鼠相對移動",
    "Else 否則", "ElseIf 否則如果", "Wend While循環結束",
    "Next For循環結束", "Loop Do循環結束", "Until Do循環條件",
    "Case 情況", "End If 條件結束", "End Select 選擇結束",
    "End Sub 子程序結束", "End Function 函數結束", "End Event 事件結束",
    "Exit Do 退出Do循環", "Exit For 退出For循環", "Exit Sub 退出子程序",
    "Exit Function 退出函數", "Exit Event 退出事件",
    "FindPicEx 查找含透明色的圖形", "ReadMemory 讀取記憶體位址",
    "Beep 響一聲", "Plugin 調用插件命令", "Lib 調用命令庫函數",
    "True 真值", "False 假值", "Preserve 保留陣列元素",
    "UserVar DropList下拉型", "Then 條件成立", "Event 事件處理過程",
    "End 結束配對", "Exit 退出配對", "End With 結束With結構",
    "VBSBegin VBS塊開始", "VBSEnd VBS塊結束",
}
_S12_TOP_ICON = {"基本命令": "000", "界面事件": "000",
                 "標準VBS命令": "000", "插件命令": "000",
                 "我的命令庫": "011"}
_S12_CAT_ICON = {  # 分類節點本身的 icon（xml 各分類行）
    "鍵盤命令": "007", "鼠標命令": "007", "控制命令": "007",
    "顏色/圖形命令": "007", "其他命令": "007", "多線程命令": "007",
    "事件子程序": "020", "基本控件": "009", "常數": "018", "函數": "003",
    "數學函數": "003", "字符串函數": "003", "數組函數": "003",
    "類型轉換函數": "003", "時間日期函數": "003", "其他函數": "003",
    "方法": "006", "對像": "010", "運算符": "019", "屬性": "009",
    "語句": "020",
}
_S12_LEAF_ICON = {  # 葉節點 icon 依所屬分類（xml 逐節點核對一致）
    "鍵盤命令": "006", "鼠標命令": "006", "控制命令": "006",
    "顏色/圖形命令": "006", "其他命令": "006", "多線程命令": "006",
    "事件子程序": "006", "基本控件": "009", "常數": "018",
    "數學函數": "003", "字符串函數": "003", "數組函數": "003",
    "類型轉換函數": "003", "時間日期函數": "003", "其他函數": "003",
    "方法": "006", "對像": "010", "運算符": "019", "屬性": "009",
    "語句": "020",
}
_S12_HELP_PREFIX = {  # 葉節點 helpfile 前綴依所屬分類
    "鍵盤命令": "qm.", "鼠標命令": "qm.", "控制命令": "qm.",
    "顏色/圖形命令": "qm.", "其他命令": "qm.", "多線程命令": "qm.",
    "事件子程序": "qm.", "基本控件": "qui.",
    "數學函數": "vbs.vsfct", "字符串函數": "vbs.vsfct",
    "數組函數": "vbs.vsfct", "類型轉換函數": "vbs.vsfct",
    "時間日期函數": "vbs.vsfct", "其他函數": "vbs.vsfct",
    "方法": "vbs.vsmth", "對像": "vbs.vsobj", "運算符": "vbs.vsopr",
    "屬性": "vbs.vspro", "語句": "vbs.vsstm",
}
for _path, _node in _s12_walk(COMMAND_TREE):
    _desc = _node["desc"]
    if _desc in _S12_HELP:
        _node["help"] = _S12_HELP[_desc]
    if len(_path) == 1 and _desc in _S12_TOP_ICON:
        _node["icon"] = _S12_TOP_ICON[_desc]
        continue
    if _desc in _S12_CAT_ICON and _node["children"]:
        _node["icon"] = _S12_CAT_ICON[_desc]
        continue
    if _desc == "Form 窗體":  # xml:147 icon=010 helpfile=qui.Form
        _node["icon"] = "010"
        _node["helpfile"] = "qui.Form"
        continue
    _parent = _path[-2] if len(_path) >= 2 else ""
    if _parent not in _S12_LEAF_ICON or _desc in _S12_NO_XML:
        continue  # 插件子樹/補入節點：xml 無對應，不編造
    _node["icon"] = _S12_LEAF_ICON[_parent]
    if _desc in _S12_HELPFILE_EXC:
        _node["helpfile"] = _S12_HELPFILE_EXC[_desc]
    elif _parent in _S12_HELP_PREFIX:
        _node["helpfile"] = _S12_HELP_PREFIX[_parent] + _desc.split()[0]
    if _desc in _S12_DIALOG:
        _node["insertdialog"] = _S12_DIALOG[_desc]
    elif _desc.startswith("SetSimMode "):  # xml:29/51/112
        _node["insertdialog"] = "Other.SetSimMode"
    if _parent == "顏色/圖形命令":  # xml:100-104 insertgui
        _node["insertgui"] = "QMColorActionCtl.ocx"

del _s12_walk, _s12_find, _s12_set, _s12_add, _s12_reorder
del _S12_HELP, _S12_DIALOG, _S12_HELPFILE_EXC, _S12_NO_XML
del _S12_TOP_ICON, _S12_CAT_ICON, _S12_LEAF_ICON, _S12_HELP_PREFIX


# Step13 工人C：模板預設值對 STRING 61933 / VBScript 簽名
def _s13_set(desc, insert):
    def walk(nodes):
        for node in nodes:
            if node["desc"] == desc and not node.get("children"):
                node["insert"] = insert
                return True
            if walk(node.get("children") or []):
                return True
        return False
    assert walk(COMMAND_TREE), desc


# FindPicEx 透明色：STRING 61933「透明色：字串，空串表示不使用透明色」。
# 原模板填字面值 "透明色"，照插執行會把該字串當顏色解析而報錯，
# 改空串（不使用透明色），要指定透明色時使用者填 16 進制顏色值。
_s13_set("FindPicEx 查找含透明色的圖形",
         'Call FindPicEx(0,0,1024,768,"圖片.bmp",0.9,"",intX,intY)')
# InputBox 有回傳值（VBScript InputBox(prompt[,title[,default]])；
# 範例 KEY=InputBox(...) 皆賦值接值）。原模板裸呼叫丟棄輸入，
# 同 Step11 MsgBox 模板修正原則，改賦值形式並補預設值參數。
_s13_set("InputBox 函數", "變量名=InputBox(消息字符串,標題,預設值)")
del _s13_set


# Step14 工人B：lib/*.qml 內建命令庫函數目錄 + plugin/*.ini 順序同步
# 證據：evidence/original/QuickMacroPortable/lib/*.qml（10 檔、47 函數，
# 逐檔 Function/Sub 宣告與參數名）與 plugin/*.ini（17 檔繁體右值簽名順序，
# 經 qm_plugins.PLUGIN_UI 核對）。Function 插入賦值形式、Sub 插入 Call 形式，
# 參數占位照 qml 宣告參數名與順序。注意：專案 lib/ 目前僅有常用函數.qml，
# 原版 10 個 qml 尚未複製進專案（非本工人檔案所有權），Lib.X.Y 執行時
# 需 lib/X.qml 存在，待整合複製原版素材後才可實際呼叫。
BUILTIN_LIB_FUNCTIONS = (
    ('API', 'API.qml', (
        ('Function', '查找窗口句柄', ('窗口類名', '窗口標題')),
        ('Sub', '激活窗口並置前', ('窗口句柄',)),
        ('Sub', '設置窗口透明度', ('窗口句柄', '透明度')),
        ('Sub', '設置窗口鼠標穿透', ('窗口句柄',)),
        ('Sub', '取消窗口設置', ('窗口句柄', '模式')),
        ('Sub', '運行程序', ('程序路徑',)),
    )),
    ('圖像', '圖像.qml', (
        ('Function', '查找屏幕圖片數量', ('左坐標', '上坐標', '右坐標', '下坐標', '圖片路徑', '相似度')),
        ('Sub', '無限屏幕截圖', ('左坐標', '上坐標', '右坐標', '下坐標', '保存圖片路徑', '文件格式')),
    )),
    ('文件', '文件.qml', (
        ('Function', '讀取指定行文本內容', ('文本路徑', '行數')),
        ('Sub', '刪除指定行文本內容', ('文本路徑', '行數')),
        ('Sub', '替換指定行文本內容', ('文本路徑', '文本內容', '行數')),
        ('Sub', '插入文本內容到指定行', ('文本路徑', '文本內容', '行數')),
        ('Function', '遍歷指定目錄下所有文件名', ('文件夾路徑',)),
        ('Function', '遍歷指定目錄下所有文件夾名', ('文件夾路徑',)),
        ('Function', '判斷文件夾是否存在', ('文件夾路徑',)),
    )),
    ('測試', '測試.qml', (
        ('Sub', '移動', ('a', 'b')),
        ('Sub', 'Yidong', ('a', 'b')),
        ('Sub', '連接', ('a', 'b')),
        ('Function', '加法', ('a', 'b')),
        ('Sub', '彈出窗口', ()),
    )),
    ('窗口', '窗口.qml', (
        ('Function', '得到鼠標在窗口上位置', ()),
        ('Function', '彈出對話框', ('提示內容', '等待時間', '提示標題', '顯示樣式')),
    )),
    ('算法', '算法.qml', (
        ('Function', '結構數組排序', ('數組', '返回類型')),
        ('Function', '提取字串符中所有數字', ('字符串',)),
        ('Function', '提取漢字拼音首字母', ('中文漢字',)),
        ('Function', '中文漢字轉拼音', ('中文漢字',)),
        ('Function', '隨機字符串', ('位數',)),
        ('Function', '隨機數字串', ('位數',)),
        ('Function', '隨機取姓名', ()),
        ('Function', '得到字符串中字母的數量', ('字符串',)),
        ('Function', '十六進制轉十進制', ('十六進制字符串',)),
        ('Sub', '乘法表生成器', ()),
        ('Function', '洗牌', ('字符串內容',)),
        ('Function', '判斷是否在一條直線上', ('起點x坐標', '起點y坐標', '終點x坐標', '終點y坐標', '判斷點x坐標', '判斷點y坐標')),
        ('Function', '角度計算', ('中心點x坐標', '中心點y坐標', '移動點x坐標', '移動點y坐標')),
    )),
    ('系統', '系統.qml', (
        ('Sub', '結束進程', ('映像名稱',)),
    )),
    ('網游', '網游.qml', (
        ('Sub', '前台喊話', ('數組內容', '每句間隔秒', '循環時間秒')),
        ('Sub', '方形漸開線', ('中心點x坐標', '中心點y坐標', '兩點間距離', '圈數')),
        ('Sub', '圓形漸開線', ('中心點x坐標', '中心點y坐標', '兩點間距離', '遞增半徑', '圈數')),
        ('Sub', '橢圓漸開線', ('中心點x坐標', '中心點y坐標', '兩點間距離', '橫坐標範圍')),
    )),
    ('網絡', '網絡.qml', (
        ('Function', '獲得網頁源文件', ('網頁地址',)),
        ('Function', '獲得外網IP地址', ()),
        ('Function', '發送郵件', ('你的郵箱帳號', '你的郵箱密碼', '發送郵件地址', '郵件主題', '郵件內容', '郵件附件')),
        ('Function', '獲取網絡時間', ()),
    )),
    ('鍵盤', '鍵盤.qml', (
        ('Sub', '鍵盤組合鍵', ('鍵盤碼', '模擬方式')),
        ('Sub', '鍵盤按鍵組', ('鍵碼組', '模擬方式', '毫秒延時')),
        ('Sub', 'KeyList', ('鍵碼組', '模擬方式', '毫秒延時')),
    )),
    # Step16C：專案 lib/常用函數.qml（兩點距離/等待顏色）原不在
    # 命令庫插入清單，編輯器我的命令庫看不到、無法雙擊插入。
    ('常用函數', '常用函數.qml', (
        ('Function', '兩點距離', ('x1', 'y1', 'x2', 'y2')),
        ('Sub', '等待顏色', ('x', 'y', '顏色', '超時毫秒')),
    )),
)

def builtin_lib_commands():
    """內建命令庫插入清單：[(顯示文字, 插入文字)]，共 49 項。"""
    result = []
    for lib_name, _file, funcs in BUILTIN_LIB_FUNCTIONS:
        for kind, func_name, params in funcs:
            call = "Lib.%s.%s(%s)" % (lib_name, func_name, ",".join(params))
            insert = ("變量名=" + call) if kind == "Function" else ("Call " + call)
            result.append(("%s.%s" % (lib_name, func_name), insert))
    return result

# 「我的命令庫」節點原為空 children，依目錄補 11 庫/49 函數子節點
def _s14_find(nodes, desc):
    for node in nodes:
        if node["desc"] == desc:
            return node
        found = _s14_find(node.get("children") or [], desc)
        if found is not None:
            return found
    return None

_s14_my_lib = _s14_find(COMMAND_TREE, "我的命令庫")
if _s14_my_lib is not None and not _s14_my_lib.get("children"):
    for _lib_name, _lib_file, _funcs in BUILTIN_LIB_FUNCTIONS:
        _children = []
        for _kind, _func_name, _params in _funcs:
            _call = "Lib.%s.%s(%s)" % (_lib_name, _func_name, ",".join(_params))
            _children.append({
                "desc": _func_name,
                "insert": ("變量名=" + _call) if _kind == "Function" else ("Call " + _call),
                "children": [],
            })
        _s14_my_lib["children"].append({
            "desc": "%s（%s）" % (_lib_name, _lib_file),
            "insert": "", "children": _children})

# 插件命令樹同步 plugin/*.ini：分類名、方法順序、刪除 ini 無此法節點、
# 修正與 ini 參數名/預設不符的插入模板（證據各 plugin/*.ini 繁體右值）
_S14_PLUGIN_ORDER = {'Color': ['ColorToRGB', 'GetRGB', 'ColorToHSL', 'CountColor', 'FindMutiColor', 'FindShape', 'FindMutiColorEx', 'GetPixelColor'], 'ColorEx': ['PrintScreen', 'Free', 'FindColor', 'FindMultiColor', 'FindShape', 'FindPic'], 'File': ['WriteINI', 'ReadINI', 'CopyFile', 'IsFileExit', 'DeleteFile', 'MoveFile', 'CreateFolder', 'DeleteFolder', 'ReNameFile', 'SetAttrib', 'SetDate', 'GetFileLength', 'SelectFile', 'SelectDirectory', 'SeekFile', 'ReadLine', 'WriteLine', 'ReadFileEx', 'WriteFileEx', 'ReadFile', 'WriteFile', 'ExistFile', 'OpenFile', 'CloseFile'], 'Sys': ['GetScRX', 'GetScRY', 'GetScDep', 'SetSc', 'GetTime', 'GetDateTime', 'GetHDDSN', 'ExitOS', 'SetCLB', 'GetCLB', 'GetDir', 'GetOSType'], 'Window': ['Find', 'FindEx', 'Search', 'Foreground', 'MousePoint', 'Active', 'Close', 'Max', 'Min', 'Restore', 'Hide', 'Show', 'Move', 'Top', 'Size', 'GetText', 'GetClass', 'IsWindow', 'GetExePath', 'GetClientRect', 'GetWindowRect', 'GetKeyFocusWnd', 'SendString', 'SendKeyPress', 'SendKeyDown', 'SendKeyUp', 'CloseEx', 'SetClientSize', 'SetText', 'SearchEx', 'GetTextEx'], 'Bkgnd': ['KeyPress', 'KeyDown', 'KeyUp', 'LeftClick', 'RightClick', 'MiddleClick', 'LeftDoubleClick', 'LeftDown', 'LeftUp', 'RightDown', 'RightUp', 'MoveTo', 'GetPixelColor', 'FindColor', 'FindColorEx', 'FindCenterColor', 'SendString'], 'BkgndColor': ['GetPixelColor', 'FindColor', 'FindCenterColor', 'FindColorEx'], 'Msg': ['ShowScrTXT', 'HideScrTXT', 'SendSMS', 'Tips'], 'Media': ['Beep', 'Play', 'Stop', 'Vol'], 'Encrypt': ['Md5String', 'Md5File'], 'Console': ['Open', 'Close', 'ReadLine', 'WriteLine', 'WaitKey'], 'Pic': ['PrintScreen'], 'Net': ['DialUp', 'HangUp', 'IsOnline'], 'Memory': ['SetProcessLive', 'GetProcessLive', 'TerminateProc', 'Read8Bit', 'Read16Bit', 'Read32Bit', 'ReadSingle', 'ReadDouble', 'ReadString', 'Find8Bit', 'Find16Bit', 'Find32Bit', 'FindString', 'ReadBinary', 'FindBinary'], 'Office': ['OpenXls', 'ReadXls', 'WriteXls', 'CloseXls'], 'Web': ['Bind', 'SetSize', 'Tips', 'Save', 'Go', 'Back', 'Forward', 'Refresh', 'TabNew', 'TabGoto', 'TabClose', 'ScrollTo', 'ClearHistory', 'ClearTemp', 'ClearCookie', 'GetURL', 'HtmlClick', 'HtmlInput', 'HtmlCheck', 'HtmlSelect', 'HtmlGet', 'HtmlExists', 'RunJS', 'MoveTo', 'LeftDown', 'LeftUp', 'LeftClick', 'LeftDoubleClick', 'KeyDown', 'KeyUp', 'KeyPress', 'GetHwnd', 'SendString', 'GetDialogContent', 'GetTitle'], 'GetSysInfo': ['GetOSType', 'GetScreenResolutionX', 'GetScreenResolutionY', 'GetColorDep', 'GetTime', 'GetDateTime', 'GetHDDSerialNumber']}
_S14_PLUGIN_CATS = ['Color', 'ColorEx', 'File', 'Sys', 'Window', 'Bkgnd', 'BkgndColor', 'Msg', 'Media', 'Encrypt', 'Console', 'Pic', 'Net', 'Memory', 'Office', 'Web', 'GetSysInfo']
_S14_PLUGIN_CATNAMES = {'Color': '顏色插件', 'ColorEx': '顏色插件增強版', 'File': '文件插件', 'Sys': '系統插件', 'Window': '窗口插件', 'Bkgnd': '後台插件', 'BkgndColor': '後台取色找色(兼容老版本，不推薦使用)', 'Msg': '信息提示插件', 'Media': '多媒體插件', 'Encrypt': '加解密插件', 'Console': '控制台插件', 'Pic': '圖像插件', 'Net': '網絡插件', 'Memory': '內存/進程插件', 'Office': '辦公文檔插件', 'Web': '網頁插件', 'GetSysInfo': '獲取系統信息(兼容老版本，不推薦使用)'}
_S14_INSERT_FIX = {
    ('File', 'DeleteFolder'): 'Call Plugin.File.DeleteFolder("目標文件")',
    ('File', 'GetFileLength'): '變量名=Plugin.File.GetFileLength("文本內容")',
    ('File', 'SetAttrib'): 'Call Plugin.File.SetAttrib("目標文件","讀")',
    ('Window', 'Top'): 'Call Plugin.Window.Top(窗口句柄,0)',
    ('Web', 'Refresh'): 'Call Plugin.Web.Refresh(0)',
    ('Media', 'Vol'): 'Call Plugin.Media.Vol(50)',
    ('Media', 'Beep'): 'Call Plugin.Media.Beep(523,200)',
    ('Color', 'GetPixelColor'): '變量名=Plugin.Color.GetPixelColor(屏幕X坐標,屏幕Y坐標,0)',
    ('Memory', 'FindBinary'): '變量名=Plugin.Memory.FindBinary(窗口句柄,搜索二進制數據,匹配二進制的長度,起始地址,中止地址,移動步長,改值要大於等於1)',
    ('Msg', 'ShowScrTXT'): 'Call Plugin.Msg.ShowScrTXT(左上角X坐標,左上角Y坐標,右下角X坐標,右下角Y坐標,"填寫內容","0000FF")',
}
_s14_plugin_root = _s14_find(COMMAND_TREE, "插件命令")
if _s14_plugin_root is not None:
    _s14_by_plugin = {}
    for _cat in _s14_plugin_root.get("children") or []:
        _pname = _cat["desc"].split()[0]
        _s14_by_plugin[_pname] = _cat
        # 分類名照 ini（如 Memory 內存/進程插件、GetSysInfo 獲取系統
        # 信息(兼容老版本，不推薦使用)、BkgndColor 後台取色找色(兼容
        # 老版本，不推薦使用)），原樹三處與 ini 不符
        if _pname in _S14_PLUGIN_CATNAMES:
            _cat["desc"] = "%s %s" % (_pname, _S14_PLUGIN_CATNAMES[_pname])
        _order = _S14_PLUGIN_ORDER.get(_pname, [])
        _methods = [m for m in (_cat.get("children") or [])
                    if m["desc"] in _order]  # 刪 RGBToColor 等 ini 無此法
        _methods.sort(key=lambda m: _order.index(m["desc"]))
        for _m in _methods:
            _fix = _S14_INSERT_FIX.get((_pname, _m["desc"]))
            if _fix:
                _m["insert"] = _fix
        _cat["children"] = _methods
    _s14_plugin_root["children"] = [_s14_by_plugin[p]
                                     for p in _S14_PLUGIN_CATS
                                     if p in _s14_by_plugin]
del _s14_find, _s14_my_lib, _s14_plugin_root
del _S14_PLUGIN_ORDER, _S14_PLUGIN_CATS, _S14_PLUGIN_CATNAMES, _S14_INSERT_FIX


# ================================================================
# 清單10：插入模板對 command.ini / STRING 61933 / plugin/*.ini
# 證據：evidence/original/QuickMacroPortable/doc/command.ini、
# evidence/decompile/main_dialogs.txt STRING 61933、
# evidence/original/QuickMacroPortable/plugin/*.ini 繁體右值簽名
# （經 qm_plugins.PLUGIN_UI 核對）。不重複清單1-9 已修模板。
# ================================================================

def _s16_find(nodes, desc, parent_desc=None, parent=None):
    for node in nodes:
        if node["desc"] == desc and (parent_desc is None
                                     or parent == parent_desc):
            return node
        found = _s16_find(node.get("children") or [], desc,
                          parent_desc, node["desc"])
        if found is not None:
            return found
    return None


def _s16_set(desc, insert, parent_desc=None):
    node = _s16_find(COMMAND_TREE, desc, parent_desc)
    assert node is not None, (parent_desc, desc)
    node["insert"] = insert


# FindPicEx 返回變數名：原 intX/intY 與 FindColor/FindPic 已修的
# 返回x坐標/返回y坐標不一致（command.ini [FindPic] 返回x坐標、
# STRING 61933 FindPicEx 輸出找到的x/y坐標整型變數）
_s16_set("FindPicEx 查找含透明色的圖形",
         'Call FindPicEx(0,0,1024,768,"圖片.bmp",0.9,"",'
         "返回x坐標,返回y坐標)", "顏色/圖形命令")
# Function 語句：command.xml 此節點無 insertinfo、原 insert 為空
# （雙擊插入不到文字）；command.ini [Function] 格式
# Function {函數過程名}，範本照 command.xml 控制命令
# 「Function 函數」insertinfo 原文
_s16_set("Function 語句",
         "Function 函數(參數列表)\n    //我是一個函數,被你調用了\n"
         "End Function\n//定義一個函數,可以在腳本中調用這個函數，"
         "支持參數和返回值", "語句")

# 插件模板區域參數名：原縮寫左/上/右/下，與 plugin ini 簽名
# 全名不符（使用者看不出是螢幕/區域/邊界座標），逐方法照
# ini 繁體右值簽名展開；其餘參數與原模板相同
_S16_PLUGIN_INSERTS = {
    # Color.ini：區域多點找色/找形狀簽名為屏幕左上角X坐標等
    ("Color 顏色插件", "FindMutiColor"):
        '變量名=Plugin.Color.FindMutiColor(屏幕左上角X坐標,'
        '屏幕左上角Y坐標,屏幕右下角X坐標,屏幕右下角Y坐標,'
        '"起點16進制顏色值","多點特徵串",相似度)',
    ("Color 顏色插件", "FindShape"):
        '變量名=Plugin.Color.FindShape(屏幕左上角X坐標,'
        '屏幕左上角Y坐標,屏幕右下角X坐標,屏幕右下角Y坐標,'
        '"形狀特徵串",相似度)',
    ("Color 顏色插件", "FindMutiColorEx"):
        '變量名=Plugin.Color.FindMutiColorEx(屏幕左上角X坐標,'
        '屏幕左上角Y坐標,屏幕右下角X坐標,屏幕右下角Y坐標,'
        '"起點16進制顏色值","多點特徵串",相似度,查找方向)',
    # ColorEx.ini：截圖/多點/找圖為屏幕…坐標，區域找色為左上角…
    ("ColorEx 顏色插件增強版", "PrintScreen"):
        "變量名=Plugin.ColorEx.PrintScreen(屏幕左上角X坐標,"
        "屏幕左上角Y坐標,屏幕右下角X坐標,屏幕右下角Y坐標)",
    ("ColorEx 顏色插件增強版", "FindColor"):
        '變量名=Plugin.ColorEx.FindColor(左上角X坐標,左上角Y坐標,'
        '右下角X坐標,右下角Y坐標,"16進制顏色值",相似度,查找方式)',
    ("ColorEx 顏色插件增強版", "FindMultiColor"):
        '變量名=Plugin.ColorEx.FindMultiColor(屏幕左上角X坐標,'
        '屏幕左上角Y坐標,屏幕右下角X坐標,屏幕右下角Y坐標,'
        '"起點16進制顏色值","多點特徵串",相似度,查找方式)',
    ("ColorEx 顏色插件增強版", "FindShape"):
        '變量名=Plugin.ColorEx.FindShape(屏幕左上角X坐標,'
        '屏幕左上角Y坐標,屏幕右下角X坐標,屏幕右下角Y坐標,'
        '"形狀特徵串",相似度,查找方式)',
    ("ColorEx 顏色插件增強版", "FindPic"):
        '變量名=Plugin.ColorEx.FindPic(屏幕左上角X坐標,'
        '屏幕左上角Y坐標,屏幕右下角X坐標,屏幕右下角Y坐標,'
        '"圖片路徑",相似度,查找方式)',
    # Bkgnd.ini：區域找色/模糊找色為左上角…，中心找色右下為區域…
    ("Bkgnd 後台插件", "FindColor"):
        '變量名=Plugin.Bkgnd.FindColor(窗口句柄,左上角X坐標,'
        '左上角Y坐標,右下角X坐標,右下角Y坐標,"16進制顏色值")',
    ("Bkgnd 後台插件", "FindColorEx"):
        '變量名=Plugin.Bkgnd.FindColorEx(窗口句柄,左上角X坐標,'
        '左上角Y坐標,右下角X坐標,右下角Y坐標,"16進制顏色值",'
        "查找類型,顏色相似度)",
    ("Bkgnd 後台插件", "FindCenterColor"):
        '變量名=Plugin.Bkgnd.FindCenterColor(窗口句柄,左上角X坐標,'
        '左上角Y坐標,區域右下角X坐標,區域右下角Y坐標,'
        '"16進制顏色值")',
    # BkgndColor.ini：簽名為左邊界/上邊界/右邊界/下邊界
    ("BkgndColor 後台取色找色(兼容老版本，不推薦使用)", "FindColor"):
        '變量名=Plugin.BkgndColor.FindColor(窗口句柄,左邊界,'
        '上邊界,右邊界,下邊界,"顏色")',
    ("BkgndColor 後台取色找色(兼容老版本，不推薦使用)",
     "FindCenterColor"):
        '變量名=Plugin.BkgndColor.FindCenterColor(窗口句柄,左邊界,'
        '上邊界,右邊界,下邊界,"顏色")',
    ("BkgndColor 後台取色找色(兼容老版本，不推薦使用)",
     "FindColorEx"):
        '變量名=Plugin.BkgndColor.FindColorEx(窗口句柄,左邊界,'
        '上邊界,右邊界,下邊界,"顏色",查找類型,相似度)',
    # Pic.ini：屏幕範圍截圖簽名為屏幕左上角X坐標等
    ("Pic 圖像插件", "PrintScreen"):
        'Call Plugin.Pic.PrintScreen(屏幕左上角X坐標,屏幕左上角Y坐標,'
        '屏幕右下角X坐標,屏幕右下角Y坐標,"保存文件路徑")',
}
for (_cat, _method), _insert in _S16_PLUGIN_INSERTS.items():
    _s16_set(_method, _insert, _cat)
del _s16_find, _s16_set, _S16_PLUGIN_INSERTS

# 清單11：Array 插入模板原照 command.xml insertinfo
# 「Array(值1,值2,值3...)」的省略號照插，省略號非合法語法、
# 雙擊插入後語法檢查即報錯；改三值範本（command.xml 數組
# 函數 Array 節點 insertinfo，... 為可續加值之省略記號）
def _s16b_set(desc, insert, parent_desc):
    def walk(nodes, parent=None):
        for node in nodes:
            if node["desc"] == desc and parent == parent_desc:
                node["insert"] = insert
                return True
            if walk(node.get("children") or [], node["desc"]):
                return True
        return False
    assert walk(COMMAND_TREE), (parent_desc, desc)


_s16b_set("Array 函數", "Array(值1,值2,值3)", "數組函數")
del _s16b_set


# 清單32：Gosub/Return 原版語句名表有、引擎有實作，命令樹缺節點補上
# （evidence31 §2.4-5；文字依 STRING 108 模板「調用副程式」/
# 「副程式結束,回到調用處」）。
for _cat in COMMAND_TREE[0]["children"]:
    if _cat["desc"] == "控制命令":
        _names = [c["desc"] for c in _cat["children"]]
        if not any(n.startswith("Gosub") for n in _names):
            _cat["children"].append(
                {"desc": "Gosub 調用副程式", "insert": "Gosub 標記",
                 "children": []})
            _cat["children"].append(
                {"desc": "Return 副程式結束,回到調用處", "insert": "Return",
                 "children": []})
        break
