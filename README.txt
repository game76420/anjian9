按鍵精靈9 — Python 復刻版 Step14
================================

【這是什麼】
以純 Python（標準函式庫）復刻按鍵精靈 9.51 的功能與介面：
繁體中文介面、UI icon 為原版導出圖（image/ 資料夾）、不用任何插件 DLL/OCX、不用 pip 安裝套件。
腳本與原版通用：直接讀寫原版 .Q 腳本檔（熱鍵、循環、附件、UserVar），
Q 語言（VBScript 超集）直譯執行，舊腳本的 Plugin.X.Y() 寫法也能跑，
但背後是本程式自己的 Python 實作，不是呼叫原版插件。

【如何啟動】
1. 安裝 Python 3.10 以上（安裝時勾選 Add Python to PATH）。
2. 雙擊「啟動按鍵精靈9.bat」，或執行：python 按鍵精靈9.py
3. 主視窗左邊選分類、右邊勾選腳本啟用熱鍵（預設 F10 啟動、F12 停止），
   雙擊腳本開啟編輯器。

把你原版的 QMScript 資料夾內容複製進本程式的 QMScript/ 即可沿用舊腳本。

【Step14N 新增】補未做到功能（工人N）
- Web 插件 22 方法（HtmlClick/HtmlInput/HtmlCheck/HtmlSelect/HtmlGet/
  HtmlExists/RunJS/Back/Forward/Refresh/TabNew/TabGoto/TabClose/
  ScrollTo/GetURL/GetTitle/GetHwnd/GetDialogContent/SetSize/
  ClearCookie/ClearHistory/ClearTemp）：純 Python CDP（自寫 WebSocket
  client）連本機 Chrome 除錯埠。啟用：關閉 Chrome 後以
  chrome.exe --remote-debugging-port=9222 --user-data-dir=C:\qm-chrome
  啟動（埠可用環境變數 QM_WEB_CDP_PORT 改）；連不上明確報錯附說明。
  特徵碼依原版網頁範例（tag:INPUT&type:submit、id:、txt*:、index:）；
  ClearHistory CDP 無 API 明確報錯，GetHwnd/GetDialogContent 降級，
  TabGoto 序號 0 起算、RunJS 類型語意為推定。
- Sys.GetProcessID(窗口句柄)[PID]：推定簽名（無原版證據）。
- Media.OCR：推定簽名 OCR(圖片路徑)/OCR(x1,y1,x2,y2)；Windows 先嘗試
  WinRT（未實機驗證），退回模板比對降級（ASCII 大寫/數字/符號，
  中文辨識不了）。
- 簡單遊 qmn：自有 zip 封裝匯出/匯入（qm_tools.export_qmn/import_qmn，
  含 manifest/腳本/說明/附件）；與原版加密 qmn 不互通、未加密。
- 硬件模擬 H/S：SendInput 掃描碼模式＋隨機延遲擬人化（S 另加滑鼠
  路徑插值微抖）；非真硬件（需驅動），SetSimMode 1/2 同效。
- FindPic 相似度：證據僅 STRING 61933「0.5到1之間」＋範例 0.9；
  引擎/插件對齊為每通道容差 tol=int((1-sim)*255)（推定公式），
  移除插件版舊「允許壞像素」雙重放寬。

【Step14 新增】整個關閉停止腳本（join全部引擎/子執行緒/熱鍵/托盤/錄製/抓抓/調試）；
反編譯修正200+項（清單 反編譯修正清單3.md）；基本命令連續捲動+捲軸、編輯器多分頁、
設計器/附件/小精靈/抓抓照原圖影片對齊；神盾六型用戶態降級（原版內核驅動無法複刻）；
小精靈多腳本+PyInstaller打包路徑；Web22方法CDP、GetProcessID/OCR/qmn/H-S補齊降級明標。
test_engine 401項全過，截圖42張。

【Step12 新增】反編譯查證修正246項（清單見 反編譯修正清單2.md）：STRING/DIALOG/qmacro.ini/annotation、command.xml逐條、66範例+syntax、plugin ini、whatsnew+icon對映、整合收尾。test 320全過。

【Step11 新增】（反編譯證據修正425項，UI為主，見 反編譯修正清單.md）
- 主視窗像素級逼近原版截圖（1057x762量測）：無選單列（移入設置▾）、
  藍橫幅/四分頁/新手入門/工具列、左分類145px、表格欄寬60/110/110/326、
  右側腳本屬性樹格面板（保存/恢復灰階、基本/熱鍵/運行/自定義組列灰底、
  快查移入自定義區）、底部藍條。
- 425項逐項證據：對話框/抓抓/錄製44、編輯器45、命令插入UI資料256、
  插件命令UI資料40、設計器/小精靈/幫助40（DIALOG/MENU/STRING編號、
  command.xml/ini、plugin ini、66範例、原版截圖量測）。
- 整合接線：編輯器插件命令面板改用 PLUGIN_UI（17分類182方法中文名/
  參數/插入格式，分類篩選、選取自動填參數與返回值）；
  發佈→製作按鍵小精靈改用 show_elf_maker（DIALOG 351/352/353）；
  新建改用 show_new_script_dialog（名稱/熱鍵/循環寫入.Q）；
  關於改用 qm_help.show_about（DIALOG 100）。
- ReadMemory 內建實作（syntax.xml/STRING 61933/全面測試.Q：
  Call ReadMemory(&H400000,2,val)，類型0位元組/1整數/2長整數；
  Windows ReadProcessMemory 讀前景程序，Mock 假記憶體/明確報錯；
  Plugin.Memory.ReadMemory 同簽名別名）。
- test_engine 293項全過（新增ReadMemory 6項）。

【Step10 新增】（照 chang 原版截圖對齊主視窗/編輯器/抓抓）
- 主視窗：藍色9版預設、四分頁寫/找/賣/會員、新手入門、工具列原版圖條
  bmp151切片、左分類7項、有效/啟動熱鍵藍/中止熱鍵紅/描述、右屬性
  保存恢復、底部藍條官方教程...官網論壇
- 編輯器：工具列照圖順序、左欄腳本/界面/附件、手風琴灰藍、鍵盤/滑鼠
  表單照圖、普通視圖藍字逐行核對、右屬性樹、底部小技巧
- 抓抓：標題2.41.11036、顏色獲取/放大鏡/滑鼠獲取三頁照圖
- test_engine 287項全過。

【Step9 新增】（Q語言全面查證462項，修21組bug）
- ReDim Preserve多維、Const保護、參數過多報錯、括號ByVal、Goto例外包裝
- ^左結合、Mod/整除銀行家捨入、Null傳播三值邏輯、DateSerial進位、
  Chr/Left/Mid範圍報錯、CInt/CLng/CSng溢位報錯、FormatNumber分組
- Dictionary Item/Key/Keys索引、New RegExp、ADODB.Stream內建、
  ExpandEnvironmentStrings展開。test_engine 287項全過。

【Step8 新增】（全方面大檢查，照反編譯證據修）
- Windows後端嚴重bug修復：鍵盤SendInput結構大小（64位元必失敗）、
  DEVMODE結構、約70函式argtypes/restype、SayString emoji、剪貼簿防護。
- 滑鼠熱鍵（MENU209）、抓抓圖像頁（DIALOG289）、設計器補齊16控件、
  命令插入範本24項、普通視圖翻譯補15行、保存所有腳本。
- 格式：66範例.Q往返0遺失、GBK誤解修復、插件邊界442例崩潰修到0。
- 122內建參數逐項對齊；UI全比對（35+畫面截圖在 截圖/）；
  icon透明查證：僅精確(192,192,192) MFC透明色鍵轉透明。
- test_engine 265項全過。整體完成度估計約91%（見交付說明，
  Windows真機未驗證）。

【Step7 新增】
- Q語法全測試：syntax.xml 142關鍵字建173項測試矩陣逐項實跑，
  173全支援（詳見 語法支援度.md）；修多維陣列索引、陣列賦值複製、
  Err.Raise編號、DimEnv跨RestartScript。test_engine 253項全過。
- 功能補齊：腳本格式設定接線（字體/12類代碼顏色/自動保存/補全/
  縮進去空行/導出批注檔）、自動縮進F4、智慧糾錯、Ctrl+點擊跳轉、
  設計器右鍵（剪下/複製/粘帖/置頂/置底/鎖定）、熱鍵模式五式接線、
  定期備份四選項、工具選單自訂工具、抓抓新增句柄頁/滑鼠形狀頁、
  錄製選項與提示原文對齊。

【Step6 新增】（照反編譯證據對齊，無證據不自創）
- 證據：原版 exe 靜態解析 46 對話框/17 選單/630 字串。
- 主視窗右鍵選單照 MENU156/157：複製/移動到分類、查看原始檔案、
  導出腳本、對比腳本、分享腳本源碼、備份所有腳本、全部有效/無效；
  導入腳本/關於/設置/循環執行對話框照原版模板；托盤選單照 MENU250。
- 編輯器右鍵照 MENU139/158/214（語句下移/上移/刪除/列印/中斷點）、
  跳轉到行、批註高亮（annotation.xml 九色）、附件面板照 DIALOG207、
  VB Script生成器、自定義界面 605x246。
- 腳本通用：122 內建命令全實跑（95 已支援/27 降級 H/S 硬件模擬）、
  插件 185 方法（140/23/22 未支援為 Web 需 WQM）、VBScript 90 全支援；
  詳見 支援度.md。測試 80 項全過。
- 無證據未做：製作簡單遊腳本 qmn 格式、Media.OCR、Sys.GetProcessID。

【Step5 新增】
- 主視窗右側原版樣式「腳本屬性」面板（保存/快查搜尋過濾）、
  綠色/藍色主題切換（藍色為9版風）、橫幅設置/反饋原版圖、
  底部連結列（官方網站/命令大全/腳本庫/運行日誌/論壇）、
  定時運行（延遲/每日）、運行日誌視窗。
- 編輯器程式碼左側小icon工具列、底部幫助原版文案+紅字
  [我知道了，以後不必提示]、普通視圖行類別小圖、學習中心視窗。
- 相容性：Gosub/Return、lib命令庫路徑、SpecialFolders直接呼叫；
  原版66範例實跑 46 成功、20 合理跳過（無限迴圈/WQM/COM等）；
  錯誤自動截圖、FindColor全螢幕 1307ms→6ms。

【Step4 新增】
- UI icon 全部換原版圖：由原版 按鍵精靈9.exe/picker.exe 靜態導出
  （BITMAP/ICON/GIF 資源，未執行原版），精選 56 張放 image/，
  主視窗/編輯器/抓抓/快速引導/新建對話框/小精靈/視窗 icon 全套用，
  自繪 icon 已移除。製作小精靈會一併打包 image/。

【Step3 新增】
- 抓抓照原版助手重做三頁籤：放大鏡（倍率/偏差/儲存點 Ctrl+Alt+1~9）、
  顏色（句柄取色/進位與 RGB↔HSL 轉換）、找圖找色測試（框選範圍/
  開始測試/產生腳本碼）。
- 新建腳本對話框（空白/帶界面圖磚）、製作小精靈對話框、設置分頁
  （基本/熱鍵/運行，含開機自啟）、系統托盤（Windows，最小化到托盤）、
  小精靈執行器綠色主題＋界面表單。
- 普通視圖雙擊參數表單編輯回寫、程式碼補全、斷點調試
  （斷點/單步/變數監視）、書籤、Sub/Function 折疊。
- FindPic 支援 PNG（自寫解碼含透明/隔行）、DPI 感知、
  管理員權限偵測、多螢幕虛擬桌面尺寸。

【Step2 新增】
- UI 照原版截圖重做：主視窗綠色主題＋左 icon 直欄＋快速引導頁（大圖磚、
  最近修改的腳本）、表格欄位 有效/描述/啟動熱鍵/中止熱鍵/修改時間；
  編輯器大 icon 工具列、基本命令手風琴表單（插入→）、普通/原始檔案分頁
  （普通視圖中文逐行翻譯）、右側腳本屬性樹、底部幫助（命令大全說明）。
  原版雲腳本/找腳本/賣腳本為線上服務，左欄改放本機功能（錄製/抓抓/設置）。
- 界面設計器：工具箱拖拉控件做腳本設置界面，運行前彈表單、按鈕觸發
  Event 按鈕名.Click。設計存 [SetupUI] QUI 為 JSON（本復刻格式，
  與原版 OCX 界面不互通；附「界面設計演示.Q」可直接試）。
- 腳本任務管理器、導入腳本、自動備份輪替（QMScript/自動備份）、
  資源庫視窗、.Qe 加密腳本開啟運行、禁止重複運行、全部中止熱鍵（預設 F11）。
- 引擎：Class/Property/New/Me、後台找圖 Bkgnd.FindPic、FindPic 加速
  （精確比對約 180 倍）、命令說明資料 qm_help（122+47 條）。

【功能清單】
- 主視窗：腳本分類/列表、啟用勾選、全域熱鍵（啟動/暫停/停止）、
  運行/暫停/停止、循環方式（按次數/到停止鍵）、UserVar 設置、
  製作小精靈（打包獨立執行 zip）、輸出加密腳本、系統設置
- 腳本編輯器：命令庫樹（基本命令/界面事件/標準VBS命令/插件命令/我的命令庫，
  雙擊插入）、語法高亮、行號、界面（UserVar 預覽）/附件分頁、
  腳本屬性（熱鍵擷取、循環、啟用）、調試運行、語法檢查、查找/取代
- 抓點抓色（抓抓）：跟隨滑鼠顯示座標與 BGR/RGB 顏色、放大鏡、
  複製 GetPixelColor/FindColor 程式碼片段
- 錄製腳本：錄製滑鼠/鍵盤操作產生腳本文字（Windows）
- 腳本引擎：Dim/Const/Global/DimEnv、If/Select Case/For/Do/While、
  Goto/Rem、Sub/Function（ByRef/ByVal/Optional）、陣列、With、
  On Error Resume Next、Err、CreateObject（FileSystemObject/Dictionary/
  WScript.Shell/RegExp 以 Python 實作）、Declare Function Lib（ctypes）、
  Import 命令庫（.qml）、多線程 BeginThread/StopThread/PauseThread、
  OnScriptLoad/OnScriptExit 事件、UserVar（含 DropList 下拉）
- 基本命令：KeyPress/KeyDown/KeyUp、滑鼠全套、MoveTo/MoveR、MouseWheel、
  WaitKey/WaitClick、GetCursorPos、IfColor、GetPixelColor、
  FindColor/FindColorEx/FindCenterColor、FindPic/FindPicEx（含附件圖
  Attachment:\檔名、多圖 | 分隔、洋紅透明）、Delay、SayString、
  MessageBox、RunApp、PutAttachment、TracePrint、LogStart/LogStop 等
- 內建插件命令（純 Python 實作，無插件檔）：Color、File、Sys、Window、
  Bkgnd（後台點擊/按鍵/找色）、Msg、Media、Encrypt、Console、Pic、Net、
  Memory（程序記憶體讀寫/搜尋）、Office、GetSysInfo
- VBS 標準函數與常數全套（字串/數學/陣列/日期時間/型別轉換/Format*）

【驗證狀況（誠實清單）】
- 自動測試 test_engine.py：53 項全過（循環/條件/ByRef/陣列/找色/找圖/
  UserVar/多線程/插件命令/.Q 存讀往返等）。執行：python test_engine.py
- 原版 66 個範例 .Q 與 10 個 lib/*.qml 語法檢查全數通過；
  6 個純邏輯範例實際執行結果正確。
- UI 在 Linux 虛擬顯示器實際開啟截圖（見 截圖/ 資料夾）；
  Windows 真機的鍵盤滑鼠模擬、全域熱鍵、錄製 hook、後台點擊
  尚未實機驗證，需要你在 Windows 上回報。

【已知限制】
- 硬件/超級模擬（KeyPressH/S 等 H/S 後綴、SetSimMode 1/2）為
  SendInput 掃描碼＋隨機延遲擬人化降級，非真硬件（需要驅動）。
- Web 插件改連本機 Chrome 除錯埠（CDP）：需以 --remote-debugging-port
  啟動 Chrome（見 Step14N）；ClearHistory 無 API 明確報錯。
- Office 插件：有 Excel COM 時用 COM，否則 CSV 降級（僅第一張表）。
- FindPic 相似度公式為推定（tol=int((1-sim)*255)），與原版可能不一致；IfColor 近似容差、
  FindColorEx 查找方式為推定值。
- 自定義界面設計為本復刻 JSON 格式，與原版 OCX 界面不互通；表單按鈕點擊即關閉表單執行事件（非原版常駐表單）。
- 輸出加密腳本 .Qe 為本復刻版封裝格式，原版無法開啟。
- Repeat Type 對應（0=按次數、1=到停止鍵）依原版範例推定。

【神盾（Step14，用戶態降級）】
主視窗/編輯器工具列「神盾」下拉六型選單，文字照原版 MENU 264
（青銅級A型（穩定性好）/青銅級B型/白銀級A型/白銀級B型/
黃金級A型/黃金級B型（功能強大）），並記錄上次使用型號。
靜態查證：原版主 exe 匯入 CreateServiceA/StartServiceA/
OpenServiceA/DeleteService/DeviceIoControl，含字串
\hknm_tmp.sys、qmacro\shield\、sm20k、\\.\hkSymbolicLink、
DeviceIoControl(JDY_HOTKEY_CLEAN)、\drivers\mouclass.sys、
kbdclass.sys、\\.\PhysicalDrive0——原版神盾與硬件模擬共用
內核驅動（執行期釋放 hknm_tmp.sys 建服務），保護代碼在驅動內、
無原始碼可提取，純 Python 無法複刻內核保護。
本版為用戶態盡量加強（六型層級為復刻版自訂推定、非原版證據）：
青銅＝視窗標題/類名隨機化隱藏特徵字串；白銀＝＋程序 DACL
（ctypes SetSecurityInfo 拒絕 PROCESS_TERMINATE/VM_WRITE）；
黃金＝＋看門狗互守（主程序與看門狗互相監控，被外部終止自動
重啟並依 shield_state.json 恢復運行中腳本）＋隨機檔名副本執行
避程序名黑名單。各型皆含引擎異常自動重啟（上限+退避）與
IsDebuggerPresent 偵錯器提示（僅提示不阻擋）。
誠實限制：管理員可取得所有權改 DACL、內核反外掛不受 DACL
限制，仍可關閉本程式；註冊綁定/解除綁定（DIALOG 203）為原版
會員線上服務，本版不連網、不假裝綁定成功。正常關閉程式會標記
clean_exit，看門狗不會把正常關閉誤判為被攻擊而重啟。

【檔案說明】
按鍵精靈9.py   主程式（主視窗）
qm_editor.py   腳本編輯器
qm_tools.py    抓抓/錄製/UserVar 設置/打包小精靈
qm_runner.py   小精靈執行器
qm_engine.py   Q 語言直譯器
qm_script.py   .Q 腳本檔讀寫
qm_win32.py    Windows 操作（ctypes）/非 Windows 降級
qm_plugins.py  內建插件命令實作（純 Python，非插件檔）
qm_commands.py 命令庫資料（依原版 doc/command.xml 整理）
qm_translate.py 普通視圖中文翻譯
qm_designer.py 界面設計器與運行表單
qm_help.py     命令大全說明資料
qm_shield.py   神盾用戶態保護（六型/看門狗/DACL/標題隨機化）
QMScript/      腳本資料夾（附 7 個演示腳本）
lib/           命令庫資料夾（附 常用函數.qml）
截圖/          各介面截圖
