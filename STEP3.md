# Step3 規格（基底 step2，UI 更接近＋功能更完整）

新證據（網路截圖描述）：
- 按鍵抓抓助手：三個視窗/頁籤——「放大鏡」（放大像素格、座標 x/y、顏色碼、
  RGB、偏差值、儲存點清單 座標/顏色＋熱鍵 Ctrl+Alt+1~9）；
  「顏色」（指定視窗句柄取色、X/Y 輸入、取得鈕、16進位/10進位轉換、
  RGB 與 HSB/HSL 欄位）；「找圖找色測試」（查找範圍左上/右下、選取範圍、
  顏色值、自動循環查找勾選、結果顯示 -1,-1、開始測試鈕、
  產生腳本區 回傳變數 X:intX Y:intY）。
- 新建腳本對話框：綠色標題列「新建腳本」，兩個大選項圖磚
  「空白腳本」（空白文件 icon）/「帶界面的腳本」（綠色標題文件 icon，
  選中綠框），左下「不再顯示此對話框」勾選，右下 確定/取消。

原則不變：純 Python 標準函式庫、無圖片素材、無插件、全繁體中文。
不要改其他代理負責的檔案。

## A 工具視窗與主視窗（qm_tools.py、按鍵精靈9.py、qm_runner.py）
- 抓抓重做照證據：頁籤 放大鏡/顏色/找圖找色測試。
  放大鏡：跟隨滑鼠、像素格放大（可調倍率）、座標、顏色碼 BGR/RGB、
  RGB 分量、偏差輸入（與儲存點比對顯示偏差）、儲存點清單（加入目前點、
  Ctrl+Alt+1~9 標記、雙擊複製/插入 GetPixelColor 或 IfColor 碼、刪除、清空）。
  顏色：視窗句柄輸入（0=螢幕）、X/Y、取得、16/10 進位互轉、RGB↔HSL 互轉欄位。
  找圖找色測試：範圍輸入＋「選取範圍」（全螢幕半透明框選，Windows/Linux 皆可
  用 tk 全螢幕視窗拖曳）、顏色/圖片檔、相似度、自動循環、開始測試、
  結果座標、產生腳本碼（FindColor/FindPic 含 intX/intY）複製/插入編輯器。
  PickerWindow(parent, backend, on_insert) 建構不變。
- 新建腳本對話框照證據（主視窗新建與快速引導圖磚都走它；
  不再顯示存設定，之後直接建空白；帶界面＝新建後開編輯器並切到界面頁）。
- 製作小精靈對話框：小精靈名稱、說明、輸出 zip 路徑、包含界面表單勾選，
  取代直接存檔對話框（make_package 介面可擴充參數，保持相容）。
- 小精靈執行器 qm_runner.py：綠色主題照主視窗、整合界面設計表單
  （qm_designer）與 UserVar、運行/暫停/停止、熱鍵顯示。
- 設置對話框分頁：基本（腳本目錄、啟動顯示引導、運行最小化、開機自啟勾選
  ——Windows 寫 HKCU Run 註冊表，非 Windows 停用並註明）、
  熱鍵（全域停止/全部中止擷取）、運行（禁止重複預設等既有項整理）。
- 系統托盤（Windows）：最小化到托盤、托盤選單 顯示主視窗/全部停止/退出；
  非 Windows 不啟用。實作放 qm_tools.py 的 TrayIcon 類（ctypes
  Shell_NotifyIcon＋訊息迴圈執行緒），主視窗整合，失敗不崩潰。

## B 編輯器進階（qm_editor.py、qm_translate.py 擴充）
- 普通視圖可編輯：雙擊中文行，若該行是 Delay/KeyPress/KeyDown/KeyUp/
  MoveTo/MoveR/LeftClick 等滑鼠/For 循環/MessageBox/TracePrint，
  彈出參數表單修改後回寫原始檔案對應行並刷新普通視圖；
  其他行雙擊跳原始檔案（維持 step2）。
- 程式碼補全：原始檔案輸入時（Ctrl+Space 或輸入字母自動）下拉提示
  命令/關鍵字/插件方法（資料 qm_commands＋qm_help），Enter/Tab 插入。
- 斷點調試：行號區點擊切換斷點（紅點）、調試運行到斷點暫停、
  繼續/單步（下一行）/停止按鈕、變數監視面板（名稱/值，暫停時更新）。
  引擎介面由 C 節提供（見下），若引擎介面與預期不同以實際為準並容錯。
- 書籤：Ctrl+F2 切換、F2 跳下一個書籤，行號區標記。
- Sub/Function 折疊：行號區或右鍵折疊/展開區塊（tk tag elide）。

## C 引擎與後端（qm_engine.py、qm_win32.py、qm_plugins.py、test_engine.py）
- 斷點/單步 API：engine.breakpoints=set[int]、engine.on_break(line, snapshot)
  回呼（在引擎執行緒呼叫，回呼內可阻塞等待 UI 決定）、
  engine.step_once()、engine.resume()、engine.variables_snapshot()->dict
  （全域＋目前程序區域變數，值轉字串安全表示）；暫停/停止既有行為不變。
  單步語意：執行下一條語句後再觸發 on_break。
- FindPic 支援 PNG 圖片（自寫 PNG 解碼：zlib、色彩型別 2/6/3/0、
  位元深度 8、隔行 Adam7 可不支援但要明確錯誤或支援，二選一註明；
  透明像素視為透明比對，洋紅透明維持）。引擎與插件找圖共用。
- 後端 DPI 感知：Windows 啟動時 SetProcessDpiAwareness/SetProcessDPIAware
  （ctypes，失敗忽略）；Backend 新增 is_admin()（IsUserAnAdmin）與
  screen_size 多螢幕虛擬桌面尺寸（SM_XVIRTUALSCREEN 等），Mock 對應。
- Plugin.Sys 新增（查 ini 證據，有才做）：GetProcessID 等 step2 缺的；
  沒有證據的不編造。
- 測試新增：斷點觸發/單步/變數快照、PNG 找圖（測試內產生 PNG bytes
  寫檔或附件）、DPI/admin Mock 行為。python3 test_engine.py 全過，
  原版 66 範例語法回歸全過。
