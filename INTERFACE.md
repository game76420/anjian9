# 按鍵精靈9 Python 復刻 Step1 — 模組介面規格（開發用，交付時可保留）

全繁體中文介面與註解。純 Python 標準函式庫（tkinter/ctypes），無圖片素材，
不用 pip 套件。目標 Windows 執行；Linux 上引擎與測試要能跑（MockBackend）。
專案目錄：~/workspace/anjian9/anjian9_step1/，程式檔全部攤平一層。

原版證據（~/workspace/anjian9/evidence/original/QuickMacroPortable/）：
- 版本 9.51.11790；doc/command.xml 命令樹、doc/syntax.xml 關鍵字、doc/command.ini 說明
- QMScript/**/*.Q 範例腳本格式、lib/*.qml 命令庫、plugin/*.ini 插件
- .Q 格式：[General] SyntaxVersion/BeginHotkey/BeginHotkeyMod/PauseHotkey/StopHotkey/
  RunOnce/EnableWindow/MacroID/Description/Enable/AutoRun；[Repeat] Type/Number；
  [SetupUI] Type/QUI；[Relative] SetupOCXFile；[Comment]；[Attachment]/[UIPackage]/
  [RelativeFile] 為 base64 zip；[Script] 之後為腳本本文。編碼 Big5/GBK/UTF-8 皆要能讀，
  存檔用 Big5（無法編碼時 UTF-8）以利與原版互通。
- 顏色格式為 BGR 十六進位字串，如 "0000FF"=紅、"FF0000"=藍（原版慣例）。
- 插件呼叫寫法：Call Plugin.Window.Move(hwnd,x,y)、x=Plugin.Sys.GetTime()，
  也要接受 Window.Move(...) 這種省略 Plugin. 的寫法。
- UserVar 寫法：UserVar Var1=DropList{"低於10%":"0.1"|"低於20%":"0.2"}=2 "說明"
  與 UserVar Var2=0 "說明"、UserVar txt="文字" "說明"。

## qm_script.py
- dataclass QScript: path(str|None), general(dict), repeat(dict), setupui(dict),
  comment(str), script(str), attachments(dict[str,bytes]), extra_sections(dict[str,str])
  屬性便利存取：description, begin_hotkey, pause_hotkey, stop_hotkey, enable, macro_id
- load_q(path)->QScript；save_q(qs,path=None)；new_script(description,code="")->QScript
- hotkey_name(vk:int,mod:int)->str（如 F10、Ctrl+1、Alt+F9；mod 位元 1=Alt? 原版
  BeginHotkeyMod: 0無 1Shift? 需查範例：BeginHotkey=49('1') Mod=2 常見為 Ctrl+1，
  故 1=Alt,2=Ctrl,4=Shift，與 qmacro.ini StepOverHotkeyMod=4=Shift+F10 一致）
- parse_uservars(code)->list[dict{name,default,desc,kind('value'|'droplist'),options[(label,value)]}]
- VK 名稱表 KEY_NAMES: dict[str,int]（"Enter"=13,"F10"=121,"A"=65...）與 vk_name(vk)->str

## qm_win32.py
- class Backend（Windows 用 ctypes WinAPI；非 Windows 自動降級為 Mock 行為但介面相同）
  屬性 is_windows:bool, actions:list（Mock 時記錄動作，測試用）
  方法：
  - mouse_move(x,y), mouse_move_r(dx,dy), mouse_click(button='left',count=1,double=False),
    mouse_down(button), mouse_up(button), mouse_wheel(amount),
    get_cursor_pos()->(x,y), lock_mouse()/unlock_mouse(), get_cursor_shape()->int
  - key_down(vk), key_up(vk), key_press(vk,count=1), say_string(text),
    wait_key()->vk（阻塞，輪詢 GetAsyncKeyState；Mock 回傳佇列或 13）,
    get_last_key()->vk, wait_click()->int, get_last_click()->int
  - screen_size()->(w,h), get_pixel_color(x,y)->"BBGGRR" 字串,
    capture_region(x1,y1,x2,y2)->(w,h,bytes) 每像素 BGR 三位元組、由上而下
    Mock 假螢幕：self.fake_pixels dict[(x,y)]->(r,g,b)，self.fake_size=(1024,768)，
    capture_region 依 fake_pixels 產生（未設為黑）
  - window_find(class_name,title)->hwnd, window_find_ex(parent,child,cls,title),
    window_search(title_substr)->list[hwnd], window_foreground(), window_mouse_point(),
    window_active(hwnd), window_close/max/min/restore/hide/show(hwnd),
    window_move(hwnd,x,y), window_size(hwnd,w,h), window_top(hwnd,on),
    window_text(hwnd), window_class(hwnd), window_is_window(hwnd),
    window_exe_path(hwnd), window_client_rect(hwnd)->(x1,y1,x2,y2),
    window_rect(hwnd), window_key_focus(), window_send_string(hwnd,text),
    window_send_key(hwnd,vk,down/up/press), bkgnd_click(hwnd,x,y,button,double)
  - clipboard_get()->str, clipboard_set(text), beep(freq=800,dur=200),
    run_app(path)->pid, set_screen(w,h,depth)（Windows ChangeDisplaySettings，失敗回 0）
  - process_read(pid,addr,size)->bytes, process_write(pid,addr,data),
    process_alive(pid), process_terminate(pid)
- 全域熱鍵：class HotkeyListener(callback) Windows 用 RegisterHotKey+訊息迴圈執行緒，
  register(id,vk,mod)/unregister_all()/start()/stop()；非 Windows 為 no-op。
- 低階錄製 hook：class InputRecorder(on_event) Windows WH_KEYBOARD_LL/WH_MOUSE_LL，
  start()/stop()，事件 dict{type:'key_down'|'key_up'|'mouse_move'|'mouse_down'|'mouse_up'|'wheel',...}

## qm_engine.py
- class QMError(Exception): line, message
- class Ref: value 屬性 get/set（ByRef 傳遞用）
- class QMEngine:
  __init__(backend, trace=None, msgbox=None, inputbox=None, log=None)
    trace(text) 調試輸出；msgbox(text,title,buttons)->int；inputbox(prompt,title,default)->str
    未提供時用預設（print / tkinter 由 UI 注入；引擎本身不 import tkinter）
  run(code, filename='', attachments=None, uservar_values=None, base_dir='')->None
    阻塞執行（UI 放在執行緒跑）；stop()、pause()/resume()、is_running、is_paused
    current_line 屬性（調試顯示用）；on_line callback 可選（單步/高亮）
  語言（Q 語言 = VBScript 超集，大小寫不分，中文識別字可）：
  - 註釋 //、'、Rem 標籤、/* */ 多行；行續 _；冒號分隔多句；VBSBegin..VBSEnd 區塊
  - Dim/ReDim [Preserve]/Const/Public/Private/Global/DimEnv/Erase/Set/Declare Function Lib
    （Declare 用 ctypes 載入 DLL 呼叫，基本型別 Long/String）
  - If/ElseIf/Else/End If（單行 If..Then 句）、Select Case/Case Else、
    For..To..Step..Next、For Each..In..Next、For 次數..Next（原版普通循環）、
    Do [While|Until]..Loop [While|Until]、While..Wend、Exit For/Do/Sub/Function、
    Goto 標籤、Call、Sub/Function（ByRef 預設、ByVal、Optional 預設值）、
    Event 子程序定義（先接受定義）、With..End With、On Error Resume Next/Goto 0、Err 物件
  - 運算子：^ - * / \ Mod + - & = <> < > <= >= And Or Xor Not Eqv Imp Is，
    VBScript Variant 語意：& 連接轉字串、+ 數字相加或字串連接、Empty/Null/True=-1? 
    （VBScript True 轉數字為 -1，比較時 True 視為真；CInt(True)=-1）
  - 陣列：Dim a(10)、a(i) 讀寫、Array()、Split/Join/Filter/UBound/LBound、巢狀索引 a(i)(j)
  - 物件：CreateObject("Scripting.FileSystemObject"/"Scripting.Dictionary"/
    "WScript.Shell"/"VBScript.RegExp") 以 Python 實作常用方法屬性；
    其他 ProgID 在 Windows 嘗試 win32com（有才用），否則 QMError 明確訊息。
    成員存取 obj.Method(args)/obj.Prop、預設成員 dict(key)。
  - 基本命令（command.xml 全部）：KeyPress/KeyDown/KeyUp（含 H/S 後綴與 "Enter" 字串鍵名）、
    WaitKey/GetLastKey、LeftClick/LeftDown/LeftUp/LeftDoubleClick/Right*/Middle*
    （含 H/S）、MoveTo/MoveR（含 H/S）、MouseWheel、SaveMousePos/RestoreMousePos、
    LockMouse/UnlockMouse、WaitClick/GetLastClick、GetCursorPos x,y（ByRef）、
    GetCursorShape(n)、IfColor x,y,"顏色",mode Then..Else..End If（mode 0等於 1不等於
    2近似等於 3近似不等於，近似容差）、GetPixelColor(x,y)、
    FindColor/FindColorEx/FindCenterColor/FindPic/FindPicEx（ByRef intX,intY，
    找不到設 -1,-1；FindPic 支援 bmp 圖檔與 Attachment:\檔名、相似度 0~1，
    BMP 解析自己寫，不靠 PIL）、Delay、SayString、MessageBox、MsgBox、Beep、
    RunApp、UserVar（執行時以 uservar_values 覆蓋預設）、SetSimMode、Import
    （.qml/.Q/.vbs 載入函數庫；.dll 插件名登記）、PutAttachment 路徑,檔名、
    TracePrint、LogStart/LogStop、EndScript/ExitScript/RestartScript、
    DimEnv/Global、BeginThread 過程名 或 BeginThread(過程名)、StopThread/PauseThread/
    ContinueThread/GetThreadID、OnScriptLoad/OnScriptExit/OnThreadExit 事件子程序、
    Randomize/Rnd。
  - VBS 標準函數：Abs/Atn/Cos/Exp/Fix/Int/Log/Oct/Hex/Sgn/Sin/Rnd/Round/Sqr/Tan、
    Asc/Chr/InStr/InStrRev/Join/LCase/Left/Len/LTrim/Mid/Replace/Right/RTrim/Space/
    StrComp/StrReverse/String/Trim/UCase、Array/Filter/LBound/Split/UBound、
    CBool/CByte/CCur/CDate/CDbl/CInt/CLng/CSng/CStr/RGB、Date/Time/Now/Day/Month/Year/
    Hour/Minute/Second/Weekday/DateAdd/DateDiff/DatePart/DateSerial/DateValue/
    TimeSerial/TimeValue/MonthName/WeekdayName、InputBox/IsArray/IsDate/IsEmpty/
    IsNull/IsNumeric/IsObject/TypeName/VarType/Eval/FormatNumber/FormatDateTime/
    FormatCurrency/FormatPercent/ScriptEngine*、常數 vbCrLf/vbTab/vbOKOnly 等常用。
  - Plugin.X.Y(...) 與 X.Y(...) 轉交 qm_plugins.call_plugin(engine,name,method,refs)
    refs 為 Ref 清單（可寫回 ByRef 結果）。
  - 暫停/停止檢查點：每句執行前檢查（Delay 可中斷）。
- 語法檢查：check_syntax(code)->list[(line,message)]（編輯器用，不執行）

## qm_plugins.py
- call_plugin(engine, name, method, refs)->value；未知插件/方法 raise QMError 明確訊息
- 實作：Color/ColorEx、File、Sys、Window、Bkgnd、BkgndColor、Msg、Media、Encrypt、
  Console、Pic、Net、GetSysInfo、Memory、Office、Web（Web.Bind/Go 等無 WQM 時
  以明確錯誤或以系統瀏覽器開啟 URL 的降級行為，文件註明）、
  每個方法參數/回傳依範例腳本用法（evidence QMScript/插件命令/*.Q）。
  ByRef 輸出經 refs[i].value=... 寫回（如 ColorToRGB(color,r,g,b)）。
- Msg.Tips/ShowScrTXT：經 engine 的 ui callback（engine.show_tip(text) 若有，否則 trace）

## UI（純 tkinter/ttk，無圖片；圖示用文字/Unicode 符號與 Canvas 繪製）
- 按鍵精靈9.py：主視窗。標題「按鍵精靈9 — Python 復刻版」。
  選單：文件（新建/打開/保存/另存為/刪除腳本/退出）、編輯（修改腳本/腳本屬性/腳本設置）、
  查看（刷新/全部腳本）、工具（錄製腳本/抓點抓色/製作小精靈/記事本/計算器/小畫家）、
  幫助（使用說明/關於）。
  工具列按鈕：新建、打開、保存、刪除、屬性、錄製、抓抓、運行、暫停、停止、調試、小精靈、設置、幫助。
  左：分類樹（全部腳本 + QMScript 子資料夾）。中：腳本列表（勾選啟用、腳本名稱、
  啟動熱鍵、暫停熱鍵、停止熱鍵、描述、修改時間），雙擊開編輯器，右鍵選單
  （運行/修改/屬性/設置/複製/刪除/輸出加密腳本=base64 封裝 .Qe？簡單實作並註明）。
  下：狀態列（就緒/正在運行腳本名、熱鍵提示）。
  全域熱鍵：啟用腳本的 Begin/Pause/Stop 熱鍵（HotkeyListener），F12 全域停止。
  運行：Repeat Type 0=循環到停止鍵? 原版 Repeat Type: 0 循環次數? 依範例：
  Type=0 Number=1 多為範例、Type=1 Number=1 我的腳本1。推定：Type 0=按次數循環
  （Number 次）、1=循環到按停止鍵、2=循環到指定時間？介面屬性對話框提供
  「循環次數/循環到停止鍵」兩種，Type 值對應寫回（0=次數、1=到停止鍵）並註明推定。
  UserVar 設置：運行前若有 UserVar 且未設置過，彈出設置對話框（下拉/輸入/勾選），
  值存 QMScript 同名 .ini（[UserVar] 區段）。
  設置對話框：停止熱鍵、啟動時最小化、腳本目錄。存 qmacro_py.ini。
  製作小精靈：把選中腳本 + 引擎檔複製成獨立資料夾 + 啟動 bat + 內嵌腳本，
  產出 zip；小精靈主程式為 qm_runner.py（簡易視窗：腳本名、啟動/停止熱鍵、運行/停止鈕、
  UserVar 設置區）。
- qm_editor.py：EditorWindow(parent, qscript, backend, on_saved)。
  左：命令庫樹（qm_commands.COMMAND_TREE）雙擊插入 insert 文字、搜尋框。
  中：程式碼編輯（行號、語法高亮：關鍵字藍/字串紅/註釋綠/數字紫、目前行高亮）、
  分頁：腳本（源文件）/界面（UserVar 預覽表單）/附件（清單、加入/移除/釋放）。
  右：腳本屬性（描述、熱鍵擷取、循環方式、啟用）。
  下：調試輸出。工具列：保存、調試運行、停止、語法檢查、查找/取代、抓抓、錄製插入、關閉。
  調試運行在執行緒跑 QMEngine，TracePrint/MessageBox 導到本視窗。
- qm_tools.py：PickerWindow（抓抓：跟隨滑鼠顯示座標/顏色 BGR 與 RGB、放大鏡 Canvas
  以 capture_region 畫像素格、按鍵複製 FindColor/GetPixelColor 程式碼片段）、
  RecorderWindow（錄製：開始/停止、選項記錄滑鼠移動/延時、產生腳本文字回傳 callback）、
  UserVarDialog、HotkeyCapture 按鈕元件、make_package(qscript, out_zip) 製作小精靈。
- qm_runner.py：小精靈執行器（也可單獨 python qm_runner.py 腳本.Q 執行）。

## 測試 test_engine.py
MockBackend 下跑：循環/條件/Select/Goto/子程序 ByRef/函數/陣列/字串函數/
FindColor 假螢幕/FindPic 附件 bmp/UserVar DropList/Plugin.File/Encrypt/Color/
多線程 BeginThread/OnScriptExit/FSO+Dictionary+RegExp/Import qml/語法檢查。
python3 test_engine.py 全過並印 PASS 數。
