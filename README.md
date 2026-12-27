# 按鍵精靈9 Python 復刻版（Step16）

用純 Python（標準函式庫，tkinter + ctypes）復刻《按鍵精靈 9.51.11790》的介面與功能，繁體中文介面。腳本格式相容原版（.Q / Q語言 / VBScript / Plugin.X.Y / UserVar / 附件），但**不宣稱與原版 100% 通用**：硬件/超級模擬（H/S）、神盾內核保護、第三方插件 DLL、部分線上服務等為降級或未支援，詳見下方「已知限制」。不使用原版 dll/ocx，插件指令以 Python 原生實作；介面 icon 為原版導出圖（`image/`，共 118 張）。

![主視窗](截圖/audit16A_main.png)

## 下載

- **打包好的 exe 直接下載**：[QM9_exe.zip](https://github.com/game76420/anjian9/releases/download/v16-step16/QM9_exe.zip)（Windows 解壓後執行 QM9.exe，免安裝 Python）
- exe 直連：[QM9.exe](https://github.com/game76420/anjian9/releases/download/v16-step16/QM9.exe)（瀏覽器可能擋，建議下載 zip 版）
- **exe 不含範例腳本**：`QMScript/` 不打包進 exe，需把完整專案 zip 內的 `QMScript/` 資料夾放在 QM9.exe 旁邊，程式啟動時自動掃描（子資料夾＝分類、根目錄 .Q＝未分類、非 .Q 忽略、新增資料夾自動成新分類）。只下載 exe 而無 QMScript 時主視窗沒有範例腳本，屬預期行為。
- 完整專案：下載 Release 附件 `anjian9_step16.zip`（含原始碼、原版 icon 圖片、範例腳本、截圖；本行無直連，請至 Release 頁面下載）
- 原始碼：本倉庫 main 分支。本專案只有本 README 一個說明檔；其餘文件（支援度、語法支援度、歷次反編譯修正清單）已合併為本 README 後段附錄，倉庫內無同名獨立 .md 檔。

### 專案內容（Step16 現況）

- 程式：`按鍵精靈9.py`＋`qm_*.py` 共 14 支，`啟動按鍵精靈9.bat`、`build.bat`、`app.ico`
- `image/` 118 張（原版導出 icon）、`lib/` 11 支 .qml（原版 10 支＋既有 `常用函數.qml`；歷次清單寫「lib 10 庫」指原版那 10 支）
- `QMScript/` 61 支範例 .Q（基本命令 22、插件命令 20、腳本技巧 17、自動備份 1、根目錄 `我的腳本1.Q` 1），全部 `Enable=0`（預設未啟用熱鍵，需自行勾選）；與歷次清單所稱「原版 66 範例」不同——66 是反編譯查證時原版 QMScript 的總數，本專案隨附 61 支，未含網頁/網絡遊戲等分類
- `截圖/` 12 張介面截圖（見下方「截圖」段說明）

## 功能

- 主視窗：腳本分類（掃描 QMScript 子資料夾）、有效/啟動熱鍵/中止熱鍵/描述表格、右側腳本屬性樹格（基本/熱鍵/運行/自定義）、設置/反饋、寫/找/賣腳本/會員分頁、學習中心
- 腳本編輯器：多腳本分頁、基本命令連續捲動表單（鍵盤/滑鼠/控制/顏色…）、全部命令樹＋幫助、插件命令、語法檢查、智慧糾錯、斷點/單步/變量監視、打開/保存/發佈下拉
- 抓抓：顏色獲取、滑鼠獲取、放大鏡獨立窗、圖像截取、句柄樹、找圖找色測試
- 錄製腳本：鍵盤/滑鼠點擊/移動軌跡全域錄製，自動生成腳本
- 界面設計器：工具箱 17 項、605×246 標尺、屬性編輯（QUI 為 JSON，與原版 OCX 不互通）
- 附件管理：添加/刪除/釋放/預覽
- 小精靈：多腳本打包、自動執行、F12 中止、PyInstaller 單 exe（與主程式 QM9.exe 是不同產物）
- 神盾：六型選單＋用戶態保護（標題隨機/DACL/看門狗互守；原版為內核驅動 hknm_tmp.sys，純 Python 無法複刻內核級）
- 整個關閉程式會停止全部腳本（含子執行緒/熱鍵/托盤/錄製/調試）

## 指令支援度

下表為本 README 附錄「支援度.md」（Step8 統計）的快照，之後各清單的修正未回填此表數字，勿當作 Step16 最新總數：

| 類別 | 總數 | 已支援 | 降級 | 未支援 |
|---|---|---|---|---|
| 內建指令 | 122 | 95 | 27（皆為 H/S 硬件/超級模擬與 SetSimMode，需驅動，降級為 SendInput 掃描碼＋擬人延遲） | 0 |
| 插件命令 | 185 | 140 | 23 | 22（Step8 快照；其後 Web Html 等 22 方法已以 CDP 實作，見「已知限制」，未回填本表） |
| VBScript 函數 | 90 | 90 | 0 | 0 |
| Q 語言語法 | 462 項查證（Step9） | 發現 21 項問題並全數修復 | — | 無證據項目不自創（見附錄「未支援」） |

細節見本 README 附錄「支援度.md」「語法支援度.md」段落（已合併，倉庫無獨立檔案）。顏色為 BGR 十六進位（"0000FF"=紅）。找圖/找色支援 BMP/PNG、相似度、附件圖、後台視窗擷取；相似度公式為推定（見「已知限制」）。

## 執行原始碼

需要 Python 3.10+（Windows 建議 3.13），執行期只用標準函式庫、不需 pip 安裝套件。Windows 上雙擊 `啟動按鍵精靈9.bat`，或執行：

```
python 按鍵精靈9.py
```

範例腳本讀取程式旁的 `QMScript/`（原始碼版即專案根目錄下的 QMScript）。熱鍵、後台擷取、錄製、托盤等 Windows 專屬行為在非 Windows 環境為 mock/降級，不代表真機行為已驗證。

## 打包 exe

正確步驟（清單17）：**先關閉正在執行的舊 QM9**，在 Windows 雙擊 `build.bat`，等視窗印出 `SUCCESS` 與新 exe 的路徑、大小、修改時間後，**執行專案根目錄的 `QM9.exe`**（不是舊 `QM9_exe.zip` 解壓的、也不是別處的舊副本）。build.bat 為純 ASCII 一行指令：切到 bat 目錄、先刪除舊 `QM9.exe`/`build`/`dist`/`QM9.spec`/`__pycache__`（刪不掉會印 `FAILED` 叫你先關閉 QM9 並中止，不假裝成功）、PyInstaller 未裝才 pip 安裝、以 `--clean --noconfirm --noconsole --onefile --name QM9 --icon=app.ico` 打包並把 `image/`、`lib/` 以 `--add-data` 放入 exe，成功後把 `dist\QM9.exe` 複製到專案根目錄。任何步驟失敗都會印 `FAILED`。分辨新舊：開 exe 後看「幫助→關於」的 exe 建置時間（辨識新舊用，非原版功能），應接近你打包的時刻。`QMScript/`、`截圖/`、README 不進 exe，範例腳本須另放 exe 旁（見「下載」）。bat 全英文避免 cmd 中文編碼亂碼；首次 pip 安裝需網路。GitHub Release 的 `QM9.exe`/`QM9_exe.zip` 已於 2026-12-27 換為清單18 後打包的最新版（見文末紀錄），版本號不動 Step16。

## 測試

測試檔不在本倉庫內（歷次測試在專案外的 evidence 目錄），無法在倉庫根目錄直接執行舊說明中的 `python test_engine.py`。歷次數字見本 README 附錄各清單：Step16 清單6 時 test_engine 405 項全過；清單7–14 另有各自的 test_list*.py 結果（如清單14 合計 300 項、按鈕逐顆盤點 526 顆）。「66 個原版範例 .Q 往返讀寫 0 欄位遺失」為當時以原版 66 支查證的結果，本專案隨附範例為 61 支（見「專案內容」）。以上皆為 Linux/Xvfb 與 mock 環境的自動化結果，不宣稱 Windows 真機已完整驗證。

## 已知限制（誠實清單）

- 硬件/超級模擬（H/S）與神盾內核級保護需原版驅動，純 Python 降級為普通模擬（SendInput 掃描碼＋擬人延遲）/用戶態保護，非真硬件
- 界面設計 QUI 為 JSON、與原版 OCX 不互通；簡單遊 qmn 與加密腳本 .Qe 皆為本復刻自有格式，原版打不開
- `Plugin.Media.OCR`、`Sys.GetProcessID` 無原版證據，簽名為推定，OCR 中文辨識不了、WinRT 路徑未實機驗證
- 第三方插件 DLL 不載入（純 Python 原則）；32 位元 COM 元件（如大漠類）支援不完整，CreateObject 未知 ProgID 的相容性未保證
- Web 插件 Html* 等 22 方法以 CDP 連本機 Chrome 除錯埠實作，需先以 `--remote-debugging-port` 啟動 Chrome；ClearHistory 無 API 明確報錯，GetHwnd/GetDialogContent 降級
- 找/賣腳本、會員、雲端等線上服務為本地降級頁，不連原版伺服器
- FindPic 相似度公式、IfColor 近似容差等為推定，待實測校準
- Windows 真機行為（熱鍵/後台/錄製/托盤）持續驗證中，未宣稱真機完整驗證

## 開發方式

版號維持 Step16，每一輪以「清單」編號迭代，邏輯修正以原版反編譯證據為準（DIALOG/MENU/STRING/ini/截圖），推定項目明標，無證據不自創規則。歷次修正清單已合併為本 README 附錄（清單至清單14；倉庫無 `反編譯修正清單*.md` 獨立檔案）：Step16 清單6–14 各清單自報合計 1495 項（205＋155＋117＋112＋142＋119＋139＋206＋300，未去重、非實質修正淨數）。下方「Step16 更新」段只記錄清單6，清單7–14 見附錄各段。

## 截圖

`截圖/` 共 12 張：本段引用 Step16 的 6 張，另有 Step13 的 6 張（audit13*）未在本段引用。截圖為介面說明用圖片、非說明文件；與「專案只留執行檔＋README 一個說明檔」的原則並存方式待維護者裁決，本輪不刪除。

| 主視窗 | 編輯器基本命令捲軸 | 界面設計器 |
|---|---|---|
| ![主視窗](截圖/audit16A_main.png) | ![捲軸](截圖/audit16_scroll.png) | ![設計器](截圖/audit16A_designer.png) |

| 附件 | 小精靈製作 | 抓抓 |
|---|---|---|
| ![附件](截圖/audit16A_attach.png) | ![小精靈](截圖/audit16A_elf.png) | ![抓抓](截圖/audit16A_picker.png) |

## Step16 更新
- 編輯器左欄基本命令垂直捲軸修復（根因 pack 順序擠壓）：細捲軸恆顯示、滾輪全子控件可捲、展開捲到分類頂部；全介面捲軸全面檢查約43處
- 反編譯查證修正 205 項（清單6：UI 96＋引擎66＋捲軸43），test_engine 405 全過

## Step15 更新
- 設計器頁面佈局照原版量測修復（rail85/工具箱132/畫布779/屬性271，畫布605x246完整、幫助一層、隨視窗伸展）
- 導入按鈕直接跳檔案開啟對話框（*.Q 多選）導入當前分類
- exe 不打包腳本：QMScript 放 exe 旁邊，子資料夾=分類（自動備份/基本命令/插件命令/腳本技巧/網頁/網絡遊戲）、根目錄.Q=未分類、非.Q忽略、新增資料夾自動成新分類；代碼無寫死範例
- 說明文件合併為本 README 一個檔案


---

## 附錄：README.txt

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

---

## 附錄：支援度.md

# 按鍵精靈9 Python 復刻 — 腳本指令支援度對照表（Step8 更新）

Step8 C2 內建命令參數稽核（122 逐項對 command.ini 格式/範例用法）：
修 KeyDown/KeyUp 次數被忽略、KeyPress/滑鼠點擊次數 0 被強制 1、
必填參數缺失默默代 0（MoveTo/MoveR/MouseWheel/Delay/SayString/RunApp/
Import/LogStart/BeginThread/線程ID/GetPixelColor/GetCursorPos/FindColor/
FindCenterColor/FindColorEx/FindPic/MsgBox/MessageBox/SetSimMode 改明確報錯）、
SetSimMode 非 0/1/2 默默歸 0、PutAttachment 預設 *.* 漏無副檔名檔（改釋放全部）。
Step7 新增 Q 語法全測試矩陣 173 項實跑全過，詳見 `語法支援度.md`；
test_engine 總計 PASS 253 / FAIL 0。Step7 修復：多維陣列索引/賦值、
陣列賦值複製、Err.Raise 編號、DimEnv 跨 RestartScript 保留（推定）。

證據來源（靜態解析，未執行原版 exe/DLL）：
- `doc/command.ini`（122 內建命令，Big5）
- `doc/command.xml` 命令樹（插件命令、標準 VBS 命令）
- `plugin/*.ini`（17 插件函數中文說明）
- `plugin/*.dll` 字串（COM 元件，匯出表僅 DllCanUnloadNow/DllGetClassObject/DllRegisterServer，方法名取自 DLL 內字串）
- `QMScript/` 66 範例、`lib/*.qml`、`doc/whatsnew.txt`

狀態定義：**已支援**＝實作且實跑驗證；**降級**＝指令能跑但行為與原版有差（原因註明）；
**未支援**＝明確報錯不假裝成功。標「推定」者為證據不足、依範例/命名推測，未經原版驗證。

## 統計

| 類別 | 總數 | 已支援 | 降級 | 未支援 |
|---|---|---|---|---|
| 內建命令（command.ini） | 122 | 95 | 27 | 0 |
| 插件方法（command.xml 樹＋ini/DLL 補充） | 185 | 140 | 23 | 22 |
| VBScript 函數（command.xml 標準VBS命令樹） | 90 | 90 | 0 | 0 |
| 原版範例實跑（Mock） | 66 | 46 成功 | 20 合理跳過 | 0 |

範例跳過原因：無限迴圈/等待輸入 7、需 WQM/第三方插件/真程序記憶體 11、需 Windows COM 2（Step5 統計，Step6 回歸一致）。

## 一、內建命令 122（command.ini 順序）

| # | 命令 | 格式（command.ini） | 狀態 | 備註 |
|---|---|---|---|---|
| 1 | KeyPress | KeyPress {鍵盤虛擬碼},{次數} | 已支援 |  |
| 2 | KeyDown | KeyDown {鍵盤虛擬碼},{次數} | 已支援 | 次數重複執行（推定同 KeyPress）；省略預設 1（推定） |
| 3 | KeyUp | KeyUp {鍵盤虛擬碼},{次數} | 已支援 | 同 KeyDown |
| 4 | KeyPressH | KeyPressH {鍵盤虛擬碼},{次數} | 降級：SendInput 掃描碼＋隨機延遲擬人化（Step13N），非真硬件（需驅動） |  |
| 5 | KeyDownH | KeyDownH {鍵盤虛擬碼},{次數} | 降級：SendInput 掃描碼＋隨機延遲擬人化（Step13N），非真硬件（需驅動） |  |
| 6 | KeyUpH | KeyUpH {鍵盤虛擬碼},{次數} | 降級：SendInput 掃描碼＋隨機延遲擬人化（Step13N），非真硬件（需驅動） |  |
| 7 | KeyPressS | KeyPressS {鍵盤虛擬碼},{次數} | 降級：SendInput 掃描碼＋隨機延遲擬人化（Step13N），非真硬件（需驅動） |  |
| 8 | KeyDownS | KeyDownS {鍵盤虛擬碼},{次數} | 降級：SendInput 掃描碼＋隨機延遲擬人化（Step13N），非真硬件（需驅動） |  |
| 9 | KeyUpS | KeyUpS {鍵盤虛擬碼},{次數} | 降級：SendInput 掃描碼＋隨機延遲擬人化（Step13N），非真硬件（需驅動） |  |
| 10 | WaitKey | {變量名} = WaitKey  （注意這裡是「變量名」不是「表達式」） | 已支援 | 等待用戶按鍵回傳鍵碼 |
| 11 | GetLastKey | {變量名} = GetLastKey  （注意這裡是「變量名」不是「表達式」） | 已支援 | 上次用戶按鍵；模擬按鍵是否計入無證據（推定：目前計入） |
| 12 | LeftClick | LeftClick {次數} | 已支援 |  |
| 13 | RightClick | RightClick {次數} | 已支援 |  |
| 14 | MiddleClick | MiddleClick {次數} | 已支援 |  |
| 15 | LeftDoubleClick | LeftDoubleClick {次數} | 已支援 |  |
| 16 | LeftDown | LeftDown {次數} | 已支援 |  |
| 17 | LeftUp | LeftUp {次數} | 已支援 |  |
| 18 | RightDown | RightDown {次數} | 已支援 |  |
| 19 | RightUp | RightUp {次數} | 已支援 |  |
| 20 | LeftClickH | LeftClickH {次數} | 降級：SendInput 掃描碼＋隨機延遲擬人化（Step13N），非真硬件（需驅動） |  |
| 21 | RightClickH | RightClickH {次數} | 降級：SendInput 掃描碼＋隨機延遲擬人化（Step13N），非真硬件（需驅動） |  |
| 22 | MiddleClickH | MiddleClickH {次數} | 降級：SendInput 掃描碼＋隨機延遲擬人化（Step13N），非真硬件（需驅動） |  |
| 23 | LeftDoubleClickH | LeftDoubleClickH {次數} | 降級：SendInput 掃描碼＋隨機延遲擬人化（Step13N），非真硬件（需驅動） |  |
| 24 | LeftDownH | LeftDownH {次數} | 降級：SendInput 掃描碼＋隨機延遲擬人化（Step13N），非真硬件（需驅動） |  |
| 25 | LeftUpH | LeftUpH {次數} | 降級：SendInput 掃描碼＋隨機延遲擬人化（Step13N），非真硬件（需驅動） |  |
| 26 | RightDownH | RightDownH {次數} | 降級：SendInput 掃描碼＋隨機延遲擬人化（Step13N），非真硬件（需驅動） |  |
| 27 | RightUpH | RightUpH {次數} | 降級：SendInput 掃描碼＋隨機延遲擬人化（Step13N），非真硬件（需驅動） |  |
| 28 | LeftClickS | LeftClickS {次數} | 降級：SendInput 掃描碼＋隨機延遲擬人化（Step13N），非真硬件（需驅動） |  |
| 29 | RightClickS | RightClickS {次數} | 降級：SendInput 掃描碼＋隨機延遲擬人化（Step13N），非真硬件（需驅動） |  |
| 30 | MiddleClickS | MiddleClickS {次數} | 降級：SendInput 掃描碼＋隨機延遲擬人化（Step13N），非真硬件（需驅動） |  |
| 31 | LeftDoubleClickS | LeftDoubleClickS {次數} | 降級：SendInput 掃描碼＋隨機延遲擬人化（Step13N），非真硬件（需驅動） |  |
| 32 | LeftDownS | LeftDownS {次數} | 降級：SendInput 掃描碼＋隨機延遲擬人化（Step13N），非真硬件（需驅動） |  |
| 33 | LeftUpS | LeftUpS {次數} | 降級：SendInput 掃描碼＋隨機延遲擬人化（Step13N），非真硬件（需驅動） |  |
| 34 | RightDownS | RightDownS {次數} | 降級：SendInput 掃描碼＋隨機延遲擬人化（Step13N），非真硬件（需驅動） |  |
| 35 | RightUpS | RightUpS {次數} | 降級：SendInput 掃描碼＋隨機延遲擬人化（Step13N），非真硬件（需驅動） |  |
| 36 | MoveTo | MoveTo {X坐標},{Y坐標} | 已支援 |  |
| 37 | MoveR | MoveR {X偏移距離},{Y偏移距離} | 已支援 |  |
| 38 | MouseWheel | MouseWheel {滾動量} | 已支援 |  |
| 39 | MoveToH | MoveToH {X坐標},{Y坐標} | 降級：SendInput 掃描碼＋隨機延遲擬人化（Step13N），非真硬件（需驅動） |  |
| 40 | MoveRH | MoveRH {X偏移距離},{Y偏移距離} | 降級：SendInput 掃描碼＋隨機延遲擬人化（Step13N），非真硬件（需驅動） |  |
| 41 | MoveToS | MoveToS {X坐標},{Y坐標} | 降級：SendInput 掃描碼＋隨機延遲擬人化（Step13N），非真硬件（需驅動） |  |
| 42 | MoveRS | MoveRS {X偏移距離},{Y偏移距離} | 降級：SendInput 掃描碼＋隨機延遲擬人化（Step13N），非真硬件（需驅動） |  |
| 43 | SaveMousePos | SaveMousePos | 已支援 |  |
| 44 | RestoreMousePos | RestoreMousePos | 已支援 |  |
| 45 | LockMouse | LockMouse | 已支援 | Windows ClipCursor 鎖定；Mock 記錄 |
| 46 | UnlockMouse | UnlockMouse | 已支援 |  |
| 47 | WaitClick | {變量名} = WaitClick （注意這裡是「變量名」不是「表達式」） | 已支援 |  |
| 48 | GetLastClick | {變量名} = GetLastClick （注意這裡是「變量名」不是「表達式」） | 已支援 | 上次滑鼠代碼；模擬點擊是否計入無證據（推定：目前計入） |
| 49 | GetCursorPos | Call GetCursorPos(返回屏幕x坐標,返回屏幕y坐標) | 已支援 |  |
| 50 | GetCursorShape | {變量名} = GetCursorShape({形狀特徵碼方式}) | 已支援 | 回傳游標 handle 特徵碼；形狀特徵碼方式參數目前忽略（backend 無此參數），語意無完整證據（推定） |
| 51 | If |  | 已支援 |  |
| 52 | IfColor |  | 已支援 | 判斷條件 0 等於/1 不等於/2 近似等於（command.ini）；3 近似不等於與近似容差皆推定 |
| 53 | Else |  | 已支援 |  |
| 54 | ElseIf |  | 已支援 |  |
| 55 | Then | If {表達式} Then | 已支援 |  |
| 56 | While |  | 已支援 |  |
| 57 | Wend |  | 已支援 |  |
| 58 | For |  | 已支援 |  |
| 59 | Next |  | 已支援 |  |
| 60 | Select |  | 已支援 |  |
| 61 | Case |  | 已支援 |  |
| 62 | Do |  | 已支援 |  |
| 63 | Loop |  | 已支援 |  |
| 64 | Until |  | 已支援 |  |
| 65 | Rem | Rem {文字} | 已支援 |  |
| 66 | Goto | Goto {標號} | 已支援 |  |
| 67 | Sub |  | 已支援 |  |
| 68 | Function |  | 已支援 |  |
| 69 | Event |  | 已支援 | 界面事件子程序 |
| 70 | Call |  | 已支援 |  |
| 71 | End If |  | 已支援 |  |
| 72 | End Select |  | 已支援 |  |
| 73 | End Sub |  | 已支援 |  |
| 74 | End Function |  | 已支援 |  |
| 75 | End Event |  | 已支援 |  |
| 76 | End | End {關鍵字配對} | 已支援 |  |
| 77 | Exit Do |  | 已支援 |  |
| 78 | Exit For |  | 已支援 |  |
| 79 | Exit Sub |  | 已支援 |  |
| 80 | Exit Function |  | 已支援 |  |
| 81 | Exit Event |  | 已支援 | 事件子程序內退出；事件由界面表單觸發 |
| 82 | Exit | Exit {關鍵字配對} | 已支援 |  |
| 83 | EndScript | EndScript | 已支援 |  |
| 84 | GetPixelColor | {變量名} = GetPixelColor(屏幕X坐標,屏幕Y坐標) | 已支援 |  |
| 85 | FindColor | Call FindColor(屏幕左上角x坐標,屏幕左上角y坐標,屏幕右下角x坐標,屏幕右下角y坐標,16進制顏色值,返回x坐標,返回y坐標) | 已支援 |  |
| 86 | FindColorEx | Call FindColorEx(屏幕左上角x坐標,屏幕左上角y坐標,屏幕右下角x坐標,屏幕右下角y坐標,16進制顏色值,查找方式,相似度,返回x坐標,返回y坐標) | 已支援 | 查找方式數值語意部分推定 |
| 87 | FindCenterColor | Call FindCenterColor(屏幕左上角x坐標,屏幕左上角y坐標,屏幕右下角x坐標,屏幕右下角y坐標,16進制顏色值,返回x坐標,返回y坐標) | 已支援 |  |
| 88 | FindPic | Call FindPic(屏幕左上角x坐標,屏幕左上角y坐標,屏幕右下角x坐標,屏幕右下角y坐標,bmp格式圖片路徑,相似度,返回x坐標,返回y坐標) | 已支援 | 相似度演算法可能與原版有差；支援 BMP/PNG，透明色處理 |
| 89 | Dim | Dim {變量名} | 已支援 |  |
| 90 | ReDim | ReDim {數組變量名} | 已支援 |  |
| 91 | Preserve |  | 已支援 |  |
| 92 | Global | Global {變量名} | 已支援 | 全局變量 |
| 93 | UBound |  | 已支援 |  |
| 94 | True |  | 已支援 |  |
| 95 | False |  | 已支援 |  |
| 96 | Randomize |  | 已支援 |  |
| 97 | Replace |  | 已支援 |  |
| 98 | Delay | Delay {延時} | 已支援 |  |
| 99 | MessageBox | MessageBox {文字} | 已支援 | 額外標題/樣式參數為寬容擴充（command.ini 無此格式） |
| 100 | MsgBox | MsgBox {文字},{樣式},{標題} | 已支援 |  |
| 101 | SayString | SayString {文字} | 已支援 |  |
| 102 | VBSBegin |  | 已支援 |  |
| 103 | VBSEnd |  | 已支援 |  |
| 104 | UserVar | UserVar {變量}={默認值} {註釋} | 已支援 | 含 DropList 形式 |
| 105 | PutAttachment | PutAttachment {路徑},{要釋放的文件} | 已支援 | 省略檔案釋放全部；省略路徑用腳本目錄（原版為按鍵精靈所在資料夾，推定近似）；回傳釋放個數（推定） |
| 106 | Import | Import {vbs文件} | 已支援 | .qml 命令庫 / .vbs；Import DLL 為腳本作者選擇 |
| 107 | TracePrint | TracePrint {要輸出的信息} | 已支援 |  |
| 108 | SetSimMode | SetSimMode {模擬方式} | 降級：記錄模式，後續無後綴鍵鼠走掃描碼＋擬人延遲（Step13N，非真硬件） |  |
| 109 | Beep |  | 已支援 | 蜂鳴（command.ini 無格式行，依 Media.Beep 形式推定參數可省） |
| 110 | RunApp | Call RunApp(要運行的程序或者文件路徑) | 已支援 | 回傳程序 PID（推定） |
| 111 | Plugin | Plugin.{插件名}.{插件函數} | 已支援 | Plugin.X.Y 與省略 Plugin. 皆可；第三方插件 DLL 不載入 |
| 112 | Lib | Lib.{命令庫名}.{命令庫函數} | 已支援 | lib/*.qml 命令庫 |
| 113 | LogStart | LogStart {日誌文件名} | 已支援 |  |
| 114 | LogStop | LogStop | 已支援 |  |
| 115 | ExitScript | ExitScript | 已支援 |  |
| 116 | RestartScript | RestartScript | 已支援 |  |
| 117 | DimEnv |  | 已支援 | 環境變量（跨線程共享） |
| 118 | BeginThread | {返回線程ID} = BeginThread(過程名) | 已支援 | 回傳線程 ID |
| 119 | StopThread | StopThread {線程ID} | 已支援 | 同 PauseThread |
| 120 | PauseThread | PauseThread {線程ID} | 已支援 | 線程已結束時不報錯（原版行為無證據，推定容錯） |
| 121 | ContinueThread | ContinueThread {線程ID} | 已支援 | 同 PauseThread |
| 122 | GetThreadID | {線程ID} = GetThreadID() | 已支援 |  |

## 二、插件命令（17 插件）

### Plugin.Color（樹 7＋補充 1）

| 方法 | 狀態 | 證據 |
|---|---|---|
| ColorToRGB | 已支援 | command.xml 插件命令樹 |
| RGBToColor | 已支援 | command.xml 插件命令樹 |
| ColorToHSL | 已支援（H 0~360、S/L 百分比，推定） | command.xml 插件命令樹 |
| CountColor | 已支援 | command.xml 插件命令樹 |
| FindMutiColor | 已支援 | command.xml 插件命令樹 |
| FindShape | 已支援（條件 1 同色/0 不同色，推定） | command.xml 插件命令樹 |
| GetRGB | 已支援 | command.xml 插件命令樹 |
| FindMutiColorEx | 已支援 | Color.ini 區域多點找色查找方向版＋Color.dll 字串 |

### Plugin.ColorEx（樹 0＋補充 6）

| 方法 | 狀態 | 證據 |
|---|---|---|
| PrintScreen | 降級：擷取回傳下標 1，後續找圖直接擷取螢幕 | ColorEx.ini 屏幕範圍截圖＋DLL 字串 |
| Free | 已支援（無實際資源需釋放） | ColorEx.ini 釋放屏幕截圖信息＋DLL 字串 Free |
| FindColor | 已支援 | ColorEx.ini 區域找色（參數序：顏色,相似度,查找方式） |
| FindMultiColor | 已支援 | ColorEx.ini 區域多點找色＋DLL 字串 FindMultiColor |
| FindShape | 已支援 | ColorEx.ini 區域多點找形狀 |
| FindPic | 已支援（回傳 "x|y"） | ColorEx.ini 區域查找圖片 |

### Plugin.File（樹 23＋補充 1）

| 方法 | 狀態 | 證據 |
|---|---|---|
| OpenFile | 已支援 | command.xml 插件命令樹 |
| CloseFile | 已支援 | command.xml 插件命令樹 |
| ReadFile | 已支援 | command.xml 插件命令樹 |
| ReadFileEx | 已支援 | command.xml 插件命令樹 |
| WriteFile | 已支援 | command.xml 插件命令樹 |
| WriteFileEx | 已支援 | command.xml 插件命令樹 |
| ReadLine | 已支援 | command.xml 插件命令樹 |
| WriteLine | 已支援 | command.xml 插件命令樹 |
| SeekFile | 已支援 | command.xml 插件命令樹 |
| GetFileLength | 已支援 | command.xml 插件命令樹 |
| IsFileExit | 已支援（原版拼字 Exit） | command.xml 插件命令樹 |
| CopyFile | 已支援 | command.xml 插件命令樹 |
| MoveFile | 已支援 | command.xml 插件命令樹 |
| DeleteFile | 已支援 | command.xml 插件命令樹 |
| ReNameFile | 已支援 | command.xml 插件命令樹 |
| CreateFolder | 已支援 | command.xml 插件命令樹 |
| DeleteFolder | 已支援 | command.xml 插件命令樹 |
| ReadINI | 已支援 | command.xml 插件命令樹 |
| WriteINI | 已支援 | command.xml 插件命令樹 |
| SelectFile | 已支援 | command.xml 插件命令樹 |
| SelectDirectory | 已支援 | command.xml 插件命令樹 |
| SetAttrib | 已支援 | command.xml 插件命令樹 |
| SetDate | 已支援 | command.xml 插件命令樹 |
| ExistFile | 已支援 | File.ini 判斷文件是否存在＋File.dll 字串 |

### Plugin.Sys（樹 11＋補充 1）

| 方法 | 狀態 | 證據 |
|---|---|---|
| GetTime | 已支援 | command.xml 插件命令樹 |
| GetDir | 已支援 | command.xml 插件命令樹 |
| GetCLB | 已支援 | command.xml 插件命令樹 |
| SetCLB | 已支援 | command.xml 插件命令樹 |
| GetScRX | 已支援 | command.xml 插件命令樹 |
| GetScRY | 已支援 | command.xml 插件命令樹 |
| GetScDep | 已支援 | command.xml 插件命令樹 |
| SetSc | 已支援（Windows 改解析度/色深） | command.xml 插件命令樹 |
| GetOSType | 已支援 | command.xml 插件命令樹 |
| GetHDDSN | 已支援（Windows 磁碟序號） | command.xml 插件命令樹 |
| ExitOS | 已支援（Windows 註銷/關機/重啟；Mock 不執行） | command.xml 插件命令樹 |
| GetDateTime | 已支援（回傳格式推定 YYYY-MM-DD HH:MM:SS） | Sys.ini 得到當前系統日期和時間＋Sys.dll 字串 |

### Plugin.GetSysInfo（樹 1＋補充 6）

| 方法 | 狀態 | 證據 |
|---|---|---|
| GetOSType | 已支援 | command.xml 插件命令樹 |
| GetScreenResolutionX | 已支援（別名） | GetSysInfo.ini＋DLL 字串 |
| GetScreenResolutionY | 已支援（別名） | GetSysInfo.ini＋DLL 字串 |
| GetColorDep | 已支援（別名） | GetSysInfo.ini＋DLL 字串 |
| GetTime | 已支援（別名） | GetSysInfo.ini 系統啟動時間＋DLL 字串 |
| GetDateTime | 已支援（別名，格式推定） | GetSysInfo.ini＋DLL 字串 |
| GetHDDSerialNumber | 已支援（別名） | GetSysInfo.ini＋DLL 字串 |

### Plugin.Window（樹 26＋補充 5）

| 方法 | 狀態 | 證據 |
|---|---|---|
| Find | 已支援 | command.xml 插件命令樹 |
| FindEx | 已支援 | command.xml 插件命令樹 |
| Search | 已支援（回傳 "句柄1|句柄2|" 尾帶 |） | command.xml 插件命令樹 |
| Foreground | 已支援 | command.xml 插件命令樹 |
| MousePoint | 已支援 | command.xml 插件命令樹 |
| Active | 已支援 | command.xml 插件命令樹 |
| Close | 已支援 | command.xml 插件命令樹 |
| Max | 已支援 | command.xml 插件命令樹 |
| Min | 已支援 | command.xml 插件命令樹 |
| Restore | 已支援 | command.xml 插件命令樹 |
| Hide | 已支援 | command.xml 插件命令樹 |
| Show | 已支援 | command.xml 插件命令樹 |
| Move | 已支援 | command.xml 插件命令樹 |
| Size | 已支援 | command.xml 插件命令樹 |
| Top | 已支援（Top(hwnd,0)=置前、1=取消，範例證據） | command.xml 插件命令樹 |
| GetText | 已支援 | command.xml 插件命令樹 |
| GetClass | 已支援 | command.xml 插件命令樹 |
| IsWindow | 已支援 | command.xml 插件命令樹 |
| GetExePath | 已支援 | command.xml 插件命令樹 |
| GetClientRect | 已支援 | command.xml 插件命令樹 |
| GetWindowRect | 已支援 | command.xml 插件命令樹 |
| GetKeyFocusWnd | 已支援 | command.xml 插件命令樹 |
| SendString | 已支援 | command.xml 插件命令樹 |
| SendKeyPress | 已支援 | command.xml 插件命令樹 |
| SendKeyDown | 已支援 | command.xml 插件命令樹 |
| SendKeyUp | 已支援 | command.xml 插件命令樹 |
| CloseEx | 降級：WM_CLOSE 後結束程序（原版作法推定） | Window.ini 完全關閉窗口＋Window.dll 字串 |
| SetText | 已支援 | Window.ini 改變窗口標題＋DLL 字串 |
| SetClientSize | 已支援 | Window.ini 改變窗口客戶區大小＋DLL 字串 |
| GetTextEx | 已支援（類型1 以 WM_GETTEXT，推定） | Window.ini 得到窗口信息(類型0標題/1文本)＋DLL 字串 |
| SearchEx | 已支援（查找方式數值推定，SearcEx 拼字亦收） | Window.ini 遍歷(類名,標題,查找方式)＋DLL 字串；whatsnew 寫 SearcEx |

### Plugin.Bkgnd（樹 11＋補充 7）

| 方法 | 狀態 | 證據 |
|---|---|---|
| LeftClick | 已支援 | command.xml 插件命令樹 |
| LeftDoubleClick | 已支援 | command.xml 插件命令樹 |
| RightClick | 已支援 | command.xml 插件命令樹 |
| KeyPress | 已支援 | command.xml 插件命令樹 |
| KeyDown | 已支援 | command.xml 插件命令樹 |
| KeyUp | 已支援 | command.xml 插件命令樹 |
| SendString | 已支援 | command.xml 插件命令樹 |
| GetPixelColor | 已支援 | command.xml 插件命令樹 |
| FindColor | 已支援 | command.xml 插件命令樹 |
| FindColorEx | 已支援 | command.xml 插件命令樹 |
| FindCenterColor | 已支援 | command.xml 插件命令樹 |
| MiddleClick | 已支援 | Bkgnd.ini 鼠標中鍵單擊＋DLL 字串 |
| LeftDown | 已支援 | Bkgnd.ini 鼠標左鍵按下＋DLL 字串 |
| LeftUp | 已支援 | Bkgnd.ini 鼠標左鍵彈起＋DLL 字串 |
| RightDown | 已支援 | Bkgnd.ini 鼠標右鍵按下＋DLL 字串 |
| RightUp | 已支援 | Bkgnd.ini 鼠標右鍵彈起＋DLL 字串 |
| MoveTo | 已支援 | Bkgnd.ini 鼠標移動到＋DLL 字串 |
| FindPic | 已支援（額外） | 無 ini 證據（額外提供） |

### Plugin.BkgndColor（樹 0＋補充 4）

| 方法 | 狀態 | 證據 |
|---|---|---|
| GetPixelColor | 已支援 | BkgndColor.ini 後台取色 |
| FindColor | 已支援 | BkgndColor.ini 後台找色 |
| FindCenterColor | 已支援 | BkgndColor.ini 從中間開始後台找色 |
| FindColorEx | 已支援 | BkgndColor.ini 後台模糊找色 |

### Plugin.Msg（樹 4＋補充 0）

| 方法 | 狀態 | 證據 |
|---|---|---|
| Tips | 已支援 | command.xml 插件命令樹 |
| ShowScrTXT | 已支援 | command.xml 插件命令樹 |
| HideScrTXT | 已支援 | command.xml 插件命令樹 |
| SendSMS | 降級：飛信簡訊服務已不存在，記錄提示不真發送 | command.xml 插件命令樹 |

### Plugin.Media（樹 4＋補充 0）

| 方法 | 狀態 | 證據 |
|---|---|---|
| Play | 降級：Windows MCI；非 Windows 記錄 | command.xml 插件命令樹 |
| Stop | 已支援 | command.xml 插件命令樹 |
| Beep | 已支援 | command.xml 插件命令樹 |
| Vol | 降級：Windows 音量；非 Windows 記錄 | command.xml 插件命令樹 |

### Plugin.Encrypt（樹 2＋補充 0）

| 方法 | 狀態 | 證據 |
|---|---|---|
| Md5String | 已支援 | command.xml 插件命令樹 |
| Md5File | 已支援 | command.xml 插件命令樹 |

### Plugin.Console（樹 5＋補充 0）

| 方法 | 狀態 | 證據 |
|---|---|---|
| Open | 已支援 | command.xml 插件命令樹 |
| Close | 已支援 | command.xml 插件命令樹 |
| ReadLine | 已支援 | command.xml 插件命令樹 |
| WriteLine | 已支援 | command.xml 插件命令樹 |
| WaitKey | 已支援 | command.xml 插件命令樹 |

### Plugin.Pic（樹 1＋補充 0）

| 方法 | 狀態 | 證據 |
|---|---|---|
| PrintScreen | 已支援 | command.xml 插件命令樹 |

### Plugin.Net（樹 3＋補充 0）

| 方法 | 狀態 | 證據 |
|---|---|---|
| DialUp | 降級：Windows 撥號；非 Windows 明確報錯 | command.xml 插件命令樹 |
| HangUp | 降級：同上 | command.xml 插件命令樹 |
| IsOnline | 已支援 | command.xml 插件命令樹 |

### Plugin.Memory（樹 13＋補充 4）

| 方法 | 狀態 | 證據 |
|---|---|---|
| Read8Bit | 已支援（Windows 程序記憶體；非 Windows 明確報錯） | command.xml 插件命令樹 |
| Read16Bit | 已支援（Windows 程序記憶體；非 Windows 明確報錯） | command.xml 插件命令樹 |
| Read32Bit | 已支援（Windows 程序記憶體；非 Windows 明確報錯） | command.xml 插件命令樹 |
| ReadSingle | 已支援（Windows 程序記憶體；非 Windows 明確報錯） | command.xml 插件命令樹 |
| ReadDouble | 已支援（Windows 程序記憶體；非 Windows 明確報錯） | command.xml 插件命令樹 |
| ReadString | 已支援（Windows 程序記憶體；非 Windows 明確報錯） | command.xml 插件命令樹 |
| Find8Bit | 已支援（Windows 程序記憶體；非 Windows 明確報錯） | command.xml 插件命令樹 |
| Find16Bit | 已支援（Windows 程序記憶體；非 Windows 明確報錯） | command.xml 插件命令樹 |
| Find32Bit | 已支援（Windows 程序記憶體；非 Windows 明確報錯） | command.xml 插件命令樹 |
| FindString | 已支援（Windows 程序記憶體；非 Windows 明確報錯） | command.xml 插件命令樹 |
| GetProcessLive | 已支援（程序優先級 1~6，Windows） | command.xml 插件命令樹 |
| SetProcessLive | 已支援（程序優先級 1~6，Windows） | command.xml 插件命令樹 |
| TerminateProc | 已支援（Windows 程序記憶體；非 Windows 明確報錯） | command.xml 插件命令樹 |
| ReadBinary | 已支援（回傳十六進位字串，格式推定） | Memory.ini 讀取二進制數據＋Memory.dll 字串 |
| FindBinary | 已支援（數據格式推定十六進位） | Memory.ini 搜索二進制數據＋DLL 字串 |
| Write8Bit/Write16Bit/Write32Bit/WriteSingle/WriteDouble/WriteString | 已支援（額外，Windows） | 無 ini/樹證據（額外提供） |
| SuspendProcess/ResumeProcess | 已支援（額外，Windows） | 無原版證據（額外提供） |

### Plugin.Office（樹 4＋補充 0）

| 方法 | 狀態 | 證據 |
|---|---|---|
| OpenXls | 降級：Excel COM 優先，無 Excel 時 CSV 第一工作表 | command.xml 插件命令樹 |
| CloseXls | 降級：同上 | command.xml 插件命令樹 |
| ReadXls | 降級：同上 | command.xml 插件命令樹 |
| WriteXls | 降級：同上 | command.xml 插件命令樹 |

### Plugin.Web（樹 12＋補充 23）

| 方法 | 狀態 | 證據 |
|---|---|---|
| Bind | 降級：依 Web.ini 回傳程序 PID；Html* 改連 CDP 除錯埠（Step13N） | command.xml 插件命令樹 |
| Go | 降級：CDP 分頁導覽優先，無 CDP 退系統瀏覽器（Step13N） | command.xml 插件命令樹 |
| HtmlClick | 降級已支援：CDP 連本機 Chrome 除錯埠（Step13N，需 --remote-debugging-port 啟動） | command.xml 插件命令樹 |
| HtmlInput | 降級已支援：CDP 連本機 Chrome 除錯埠（Step13N，需 --remote-debugging-port 啟動） | command.xml 插件命令樹 |
| HtmlGet | 降級已支援：CDP 連本機 Chrome 除錯埠（Step13N，需 --remote-debugging-port 啟動） | command.xml 插件命令樹 |
| LeftClick | 降級：前景窗口一般模擬 | command.xml 插件命令樹 |
| KeyPress | 降級：前景窗口一般模擬 | command.xml 插件命令樹 |
| Tips | 已支援 | command.xml 插件命令樹 |
| SetSize | 降級已支援：CDP 連本機 Chrome 除錯埠（Step13N，需 --remote-debugging-port 啟動） | command.xml 插件命令樹 |
| ClearCookie | 降級已支援：CDP 連本機 Chrome 除錯埠（Step13N，需 --remote-debugging-port 啟動） | command.xml 插件命令樹 |
| ClearHistory | 降級未支援：CDP 無清除歷史 API，明確報錯（Step13N） | command.xml 插件命令樹 |
| ClearTemp | 降級已支援：CDP 連本機 Chrome 除錯埠（Step13N，需 --remote-debugging-port 啟動） | command.xml 插件命令樹 |
| Save | 降級：urllib 下載（英文名對映推定） | Web.ini 將網頁保存為文件[0失敗1成功]＋Web.dll 字串 Save |
| MoveTo | 降級：前景窗口一般模擬 | Web.ini 鼠標移動＋DLL 字串 |
| LeftDown | 降級：同上 | Web.ini 左鍵按下＋DLL 字串 |
| LeftUp | 降級：同上 | Web.ini 左鍵彈起＋DLL 字串 |
| LeftDoubleClick | 降級：同上 | Web.ini 左鍵雙擊＋DLL 字串 |
| KeyDown | 降級：同上 | Web.ini 鍵盤按下＋DLL 字串 |
| KeyUp | 降級：同上 | Web.ini 鍵盤彈起＋DLL 字串 |
| SendString | 降級：SayString 輸入 | Web.ini 發送文本消息＋DLL 字串 |
| HtmlCheck | 降級已支援：CDP 連本機 Chrome 除錯埠（Step13N，需 --remote-debugging-port 啟動） | Web.ini 勾選多選框＋DLL 字串 |
| HtmlSelect | 降級已支援：CDP 連本機 Chrome 除錯埠（Step13N，需 --remote-debugging-port 啟動） | Web.ini 選擇下拉框＋DLL 字串 |
| HtmlExists | 降級已支援：CDP 連本機 Chrome 除錯埠（Step13N，需 --remote-debugging-port 啟動） | Web.ini 查找 Html 代碼個數＋DLL 字串 HtmlExists |
| RunJS | 降級已支援：CDP 連本機 Chrome 除錯埠（Step13N，需 --remote-debugging-port 啟動） | Web.ini 運行 JavaScript＋DLL 字串 RunJS |
| Back | 降級已支援：CDP 連本機 Chrome 除錯埠（Step13N，需 --remote-debugging-port 啟動） | Web.ini 後退＋DLL 字串 |
| Forward | 降級已支援：CDP 連本機 Chrome 除錯埠（Step13N，需 --remote-debugging-port 啟動） | Web.ini 前進＋DLL 字串 |
| Refresh | 降級已支援：CDP 連本機 Chrome 除錯埠（Step13N，需 --remote-debugging-port 啟動） | Web.ini 刷新＋DLL 字串 |
| TabNew | 降級已支援：CDP 連本機 Chrome 除錯埠（Step13N，需 --remote-debugging-port 啟動） | Web.ini 新建標籤＋DLL 字串 |
| TabGoto | 降級已支援：CDP 連本機 Chrome 除錯埠（Step13N，需 --remote-debugging-port 啟動） | Web.ini 跳轉標籤＋DLL 字串 |
| TabClose | 降級已支援：CDP 連本機 Chrome 除錯埠（Step13N，需 --remote-debugging-port 啟動） | Web.ini 關閉標籤＋DLL 字串 |
| ScrollTo | 降級已支援：CDP 連本機 Chrome 除錯埠（Step13N，需 --remote-debugging-port 啟動） | Web.ini 滾動條位置＋DLL 字串 ScrollTo |
| GetURL | 降級已支援：CDP 連本機 Chrome 除錯埠（Step13N，需 --remote-debugging-port 啟動） | Web.ini 獲得當前標籤網址＋DLL 字串 |
| GetTitle | 降級已支援：CDP 連本機 Chrome 除錯埠（Step13N，需 --remote-debugging-port 啟動） | Web.ini 獲取標籤標題＋DLL 字串 |
| GetHwnd | 降級：CDP 無 IE 句柄，回前景窗口句柄（推定，Step13N） | Web.ini 獲取 WQM IE 窗口句柄＋DLL 字串 |
| GetDialogContent | 降級：回頁面 dialog 元素文字（Step13N） | Web.ini 獲取對話框靜態文本＋DLL 字串 |

第三方插件（如範例 QMVBPlugin、E 語言插件）：未支援，不載入原版/第三方 DLL，呼叫明確報錯。
Plugin.Media.OCR：原版 ini/DLL/範例無證據，Step13N 以推定簽名 OCR(圖片路徑)/OCR(x1,y1,x2,y2) 降級實作（WinRT 嘗試未實機驗證→模板比對 ASCII）。
Sys.GetProcessID：Sys.ini/範例/DLL 字串均無證據，Step13N 以推定簽名 GetProcessID(窗口句柄)[PID] 實作。
簡單遊 qmn：原版加密格式無證據，Step13N 提供自有 zip 封裝匯出/匯入（qm_tools.export_qmn/import_qmn），與原版不互通、未加密。

## 三、VBScript

command.xml「標準VBS命令」樹函數 90 個，全部已支援：

Abs、Atn、Cos、Exp、Fix、Int、Log、Oct、Sgn、Sin、Rnd、Round、Sqr、Tan、Asc、Chr、Hex、InStr、InStrRev、Join、LCase、Left、Len、LTrim、Mid、Replace、Right、RTrim、Space、StrComp、StrReverse、String、Trim、UCase、Array、Filter、LBound、Split、UBound、CBool、CByte、CCur、CDate、CDbl、CInt、CLng、CSng、CStr、RGB、Date、DateAdd、DateDiff、DatePart、DateSerial、DateValue、Day、Hour、Minute、Month、MonthName、Now、Second、Time、TimeSerial、TimeValue、Weekday、WeekdayName、Year、CreateObject、Eval、FormatCurrency、FormatDateTime、FormatNumber、FormatPercent、GetObject、InputBox、IsArray、IsDate、IsEmpty、IsNull、IsNumeric、IsObject、LoadPicture、MsgBox、ScriptEngine、ScriptEngineBuildVersion、ScriptEngineMajorVersion、ScriptEngineMinorVersion、TypeName、VarType

語句/結構：Dim/ReDim/Preserve/Erase（固定陣列重置 Empty；動態陣列釋放語意小差）、
Const、Set/Nothing、If/ElseIf/Else、Select Case、For/Next/For Each、Do/Loop/Until、
While/Wend、Sub/Function/Property Get/Let/Set、Class/New/Me、Call、Goto/Rem、
Gosub/Return、On Error Resume Next/Goto、Err 物件、With、Randomize、
VBSBegin/VBSEnd、Execute/Eval、RegExp、Dictionary、FileSystemObject、WScript.Shell
（SpecialFolders/Environment/Run/RegRead 等常用成員；COM 物件無 pywin32 時降級/報錯）。

非 VBScript（VBA）函數 IIf/Choose/Switch/GetRef：原版命令樹無此證據，未實作，呼叫報未定義。

## 四、降級/未支援總表（物理限制）

| 項目 | 狀態 | 原因 |
|---|---|---|
| 硬件/超級模擬 H/S、SetSimMode 1/2 | 降級 | 需驅動；Step13N 以 SendInput 掃描碼＋隨機延遲擬人化逼近，非真硬件 |
| Web Html*/分頁/導覽（22 方法） | 降級已支援 | Step13N CDP 連本機 Chrome 除錯埠；ClearHistory 無 API 明確報錯，GetHwnd/GetDialogContent 降級 |
| Web Go/Bind/Save/滑鼠鍵盤 | 降級 | 系統瀏覽器/PID/下載/前景模擬代替 |
| Msg.SendSMS | 降級 | 飛信服務不存在，不真發送 |
| Office XLS | 降級 | 無 Excel 時 CSV 第一工作表 |
| FindPic 相似度 | 降級可能 | 證據僅 STRING 61933 0.5~1＋範例 0.9；Step13N 引擎/插件對齊 tol=int((1-sim)*255) 每通道容差（推定） |
| 界面設計 QUI | 降級 | JSON 格式，與原版 OCX 不互通 |
| .Qe 加密腳本 | 降級 | 本復刻自有格式，原版打不開 |
| 第三方插件 DLL | 未支援 | 不載入 DLL（純 Python 原則） |

---

## 附錄：語法支援度.md

# 按鍵精靈9 Python 復刻 — Q 語法支援度（Step9）

證據來源（靜態解析，未執行原版 exe/DLL）：
- `doc/syntax.xml` 142 關鍵字（內建命令 62＋語句關鍵字＋插件名 17）
- `doc/command.ini`（122 內建命令）、`doc/command.xml` 命令樹
- `QMScript/` 66 範例、`lib/*.qml` 10 個、`doc/whatsnew.txt`
- VBScript 語意（Q 語言為 VBScript 超集，範例「全面測試.Q」含 Execute 等）

測試方式：`test_engine.py` Step7 語法矩陣 **173 項**最小腳本逐項實跑斷言
（Mock backend）。Step9 另做 **462 項** Q 語言查證（宣告/流程/運算子/
Null 與 Empty/日期字串邊界/物件 COM 寫法等逐項探測），發現 21 項問題
全數修復並加回歸測試（見文末「Step9 查證修復」），總計
**PASS 287 / FAIL 0**。
原版 66 範例語法檢查 66/66、lib qml 10/10；範例 Mock 實跑維持
46 成功／20 合理跳過（無限迴圈/WQM/COM/第三方，見支援度.md）。

狀態定義：**已支援**＝實跑斷言通過；**降級**＝能跑但行為與原版有差；
**未支援**＝明確報錯。標「推定」者證據不足、依範例/VBScript 語意推測。

## 統計

| 類別 | 項數 | 已支援 | 降級 | 未支援 |
|---|---|---|---|---|
| 語法矩陣實跑（Step7 新增） | 173 | 173 | 0 | 0 |
| syntax.xml 關鍵字 | 142 | 142（命令類見支援度.md 降級註記） | — | 0 |

## 一、宣告與變數

| 語法 | 狀態 | 備註 |
|---|---|---|
| Dim 單/多變數、Dim a(n) 陣列 | 已支援 | |
| Dim a(2,3) 多維陣列宣告/索引/賦值 | 已支援 | Step7 修復（原索引只接受單參數） |
| ReDim / ReDim Preserve（含多維） | 已支援 | Preserve 只擴最後一維（VBScript 語意） |
| Private / Public（模組與 Class 欄位） | 已支援 | |
| Const（數值/字串/運算式） | 已支援 | |
| Set 物件賦值、Set x=Nothing、x Is Nothing | 已支援 | |
| Erase 固定陣列（重置元素保留大小） | 已支援 | Step6 修正 |
| Erase 動態陣列（釋放，IsEmpty=False） | 已支援 | VBScript 語意 |
| DimEnv 環境變量（跨線程共享） | 已支援 | 跨 RestartScript 保留原值（推定，Step7 修復） |
| Global 全局變量 | 已支援 | |
| 變數大小寫不敏感、中文變數名 | 已支援 | 範例「中文名變量演示」 |
| 未宣告變數直接使用（Empty 起始） | 已支援 | |
| 陣列賦值複製（b=a 不共享） | 已支援 | Step7 修復（VBScript 語意） |
| 陣列參數 ByRef 改元素 / ByVal 複製 | 已支援 | |

## 二、流程控制

| 語法 | 狀態 | 備註 |
|---|---|---|
| If 單行 Then / Else | 已支援 | |
| If 區塊 / ElseIf / Else / End If | 已支援 | |
| Select Case 多值 / 範圍 To / Is 比較 / 字串 / Case Else | 已支援 | |
| For To Step（正/負/浮點）Next | 已支援 | |
| For Each In（陣列、Dictionary.Keys） | 已支援 | |
| Do While/Until 前測、Loop While/Until 後測、Do…Loop | 已支援 | |
| While/Wend | 已支援 | |
| Rem 標籤 / Goto | 已支援 | |
| Gosub 標籤/Sub＋Return（含巢狀） | 已支援 | Step5 修復 |
| Exit For/Do/Sub/Function/Event | 已支援 | Step6 驗證 |
| EndScript / ExitScript | 已支援 | |
| RestartScript | 已支援 | DimEnv 保留（推定） |
| OnScriptLoad / OnScriptExit 子程序 | 已支援 | 範例「OnScriptExit子程序」 |

## 三、過程與物件

| 語法 | 狀態 | 備註 |
|---|---|---|
| Sub / Function 回傳值（函數名賦值） | 已支援 | |
| ByVal / ByRef 參數 | 已支援 | 預設 ByRef（VBScript 語意） |
| Optional 可選參數、IsMissing、預設值 | 已支援 | |
| ParamArray 參數陣列 | 已支援 | |
| 陣列參數、Function 回傳陣列 | 已支援 | |
| Call 有括號 / 無 Call 無括號多參 | 已支援 | Call 無括號多參為語法錯誤（VBScript 語意） |
| Event 事件定義（不自動執行） | 已支援 | 界面事件由設計器觸發 |
| Class / New / Me | 已支援 | |
| Property Get/Let/Set、Default Property | 已支援 | |
| Class_Initialize / Class_Terminate | 已支援 | Set Nothing 與腳本結束觸發 Terminate |
| Private 方法/欄位封裝 | 已支援 | |
| With / End With（Dictionary、Class、巢狀） | 已支援 | |
| 遞迴 | 已支援 | 深度上限 500 明確報錯 |

## 四、錯誤處理

| 語法 | 狀態 | 備註 |
|---|---|---|
| On Error Resume Next | 已支援 | |
| On Error Goto 0 / Goto 標籤 | 已支援 | |
| Err.Number/Description/Source/Clear | 已支援 | |
| Err.Raise 編號/來源/描述 | 已支援 | Step7 修復（編號原被覆寫為 1） |
| 子程序無錯誤處理器時錯誤回呼叫端 | 已支援 | VBScript 語意 |

## 五、運算子與字面值

| 語法 | 狀態 | 備註 |
|---|---|---|
| 算術 + - * / 、整除 \ 、Mod、次方 ^、一元負號 | 已支援 | Mod/整除負數依 VBScript |
| 比較 = <> < > <= >= | 已支援 | 字串比較分大小寫 |
| 邏輯 And Or Not Xor Eqv Imp | 已支援 | |
| 字串串接 &（優先序低於 +） | 已支援 | `&Oct` 需空格，否則解析為八進位（原版寫法亦然，推定） |
| Is 物件比較、Is Nothing | 已支援 | |
| True=-1 布林運算、Empty=0、Null 傳播 | 已支援 | |
| 十六進位 &H、八進位 &O、科學記號 1.5E3 | 已支援 | |
| 日期字面值 #2026-01-02# | 已支援 | |
| 字串雙引號跳脫 "" | 已支援 | |
| 續行 _、註釋 ' 與 //、冒號多語句 | 已支援 | |
| 數字/字串混合運算（"5"+1=6） | 已支援 | |

## 六、Q 語言專有

| 語法 | 狀態 | 備註 |
|---|---|---|
| VBSBegin/VBSEnd | 已支援 | |
| Declare Function Lib Alias As | 已支援 | Windows ctypes 呼叫；Linux 宣告可過、呼叫明確報錯 |
| Import "lib/x.qml"、Lib.庫.函數() | 已支援 | |
| UserVar 數值/文字/DropList/勾選、UI 覆寫值 | 已支援 | |
| BeginThread/StopThread/PauseThread/ContinueThread/GetThreadID | 已支援 | DimEnv 跨線程共享 |
| Execute / ExecuteGlobal / Eval | 已支援 | 證據：範例「全面測試.Q」Execute |
| IfColor 條件語句 | 已支援 | 近似容差為推定（見支援度.md） |
| Plugin.X.Y / 省略 Plugin. | 已支援 | 方法覆蓋見支援度.md |
| TracePrint / MsgBox / MessageBox | 已支援 | |

## 七、VBScript 標準函數（矩陣抽測，完整清單見支援度.md）

字串（Len/Mid/InStr/InStrRev/Left/Right/LCase/UCase/Trim/LTrim/RTrim/
Replace/Split/Join/Filter/StrReverse/String/Space/Asc/Chr）、
數學（Abs/Sgn/Int/Fix/Round/Sqr/Log/Exp/Sin/Cos/Atn/Rnd/Randomize）、
轉換（CInt/CDbl/CStr/Hex/Oct/RGB）、型別（TypeName/VarType/IsEmpty/
IsNull/IsNumeric/IsDate/IsMissing/IsObject/IsArray）、
日期（Now/Date/Time/Timer/DateSerial/DateAdd/DateDiff/Year/Month/Day/
Weekday）、陣列（Array/UBound/LBound，含多維維度參數）皆已支援。
TypeName(1) 回 "Long"（QM 數值型別，推定與原版一致）。

## 未支援（無證據不自創）

- VBA 函數 IIf/Choose/Switch/GetRef：命令樹與範例均無證據。
- `Plugin.Media.OCR`、`Sys.GetProcessID`：ini/DLL 字串/範例均無證據。
- Web 插件 Html* 等 22 方法：需原版 WQM，明確報錯（見支援度.md）。

## Step9 查證修復（462 項查證，21 項全修）

證據：VBScript 語意＋原版範例；推定處已於程式註解標明。

| # | 項目 | 修復 |
|---|---|---|
| A1 | ReDim Preserve 多維末維 UBound 未更新 | 逐維複製重疊範圍，UBound 以新形狀為準 |
| A2 | Const 重新賦值未報錯 | 全域/程序 Const 賦值明確報錯 |
| A3 | 參數過多未報錯 | Sub/Function/Declare/內建（簽名上限表）報錯；可變參數與插件寬容處不誤傷 |
| A4 | 括號強制 ByVal | `Call S((a))` 傳值不寫回 |
| A5 | Goto 跳入區塊洩漏內部例外 | 轉 QMError 帶 Goto 行號（Gosub/Return/Exit 同） |
| B1 | `^` 結合性 | 左結合，`2^3^2=64` |
| B2 | Mod/整除/Hex 捨入 | 操作數銀行家捨入 |
| B3 | Null 傳播 | 字串/數學函數回 Null、Len(Null)=Null、三值邏輯、Join 含 Null 以空字串 |
| B4 | DateSerial 溢位 | 月/日進位（TimeSerial 同），錯誤訊息繁中 |
| B5 | 範圍錯誤 | Left/Right 負長、Mid 起始<1/負長、Chr 限 0~255 報錯 |
| B6 | 轉換溢位 | CInt/CLng/CSng 超範圍報錯 |
| B7 | Empty/IsNumeric/FormatNumber | Empty And True=False、IsNumeric("&HFF")=True、FormatNumber 前導零/括號/分組參數生效 |
| C1 | Dictionary | Item 賦值、Key 改名、Keys()/Items() 直接索引 |
| C2 | New RegExp | 支援（等同 CreateObject("VBScript.RegExp")） |
| C3 | ADODB.Stream | 內建 Type/Charset/Open/WriteText/ReadText/LoadFromFile/SaveToFile/Position/Size/Close |
| C4 | ExpandEnvironmentStrings | %VAR% 展開（未定義保留原樣） |
| C5 | BeginThread 格式錯誤訊息 | 明說格式 BeginThread(過程名) |

回歸：test_engine **PASS 287 / FAIL 0**；原版 66 範例語法 66/66、
lib qml 10/10；66 範例 Mock 實跑與 Step8 同 harness 結果一致
（41 成功／12 逾時多為無限迴圈或長延時／13 明確 QMError，
合理跳過類別同 Step5 統計），無回歸。

---

## 附錄：INTERFACE.md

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

---

## 附錄：STEP2.md

# Step2 規格（基底 step1，UI 更接近原版＋功能更完整）

原版 UI 證據圖：~/workspace/anjian9/evidence/ui_ref/
- editor2.png（9 版編輯器，藍色標題列）：大 icon 工具列（icon 上、文字下）
  新建/打開/保存/保存退出/調試/錄製/抓抓/發佈/神盾/資源庫/學習中心/會員；
  左 icon 直欄 腳本/界面/附件；基本命令/全部命令 分頁；基本命令手風琴表單
  （鍵盤命令：按鍵/類型/執行次數/插入→、按鍵組合、腳本暫停按任意鍵繼續、
  查詢按鍵碼；滑鼠命令/控制命令/顏色圖形命令/其它命令/插件命令 摺疊列）；
  中央 普通/原始檔案 分頁＋搜索副程式下拉；普通視圖中文行
  （循環 16959 次（紫）、（鍵盤）按 "Tab" 鍵，1次（藍）、延時 100 毫秒、
  循環結束（紫））；右 腳本屬性 屬性樹（基本：描述/檔案名；熱鍵：啟動熱鍵/
  暫停/繼續熱鍵/中止熱鍵/全部中止熱鍵；運行：腳本循環/禁止重複運行/
  自動運行；其他：設置界面）＋腳本說明分頁；底部 幫助/腳本資訊。
- main_002.png（2014 主視窗，綠色主題 #1faa59 系）：綠色標題列「按鍵精靈」；
  左 icon 直欄 我的腳本/雲腳本/找腳本/賣腳本/快速引導（選中綠底白字）；
  工具列 ＋新建▾ 錄製｜▸運行 ❚❚暫停 ▸▸繼續 ■停止 全部停止｜發佈▾；
  左 腳本目錄（未分類/自動備份/網頁…，選中藍灰底，底部 ＋ × ↻）；
  表格欄 有效（勾選框）/描述（腳本名＋檔名小字）/啟動熱鍵/中止熱鍵/修改時間，
  選中列米黃底＋右側 ⓘ屬性；狀態列 版本號/官網/論壇＋右下 按鍵抓抓/網頁按鍵精靈 鈕。
- main_001.png 快速引導：歡迎使用按鍵精靈、三個大圖磚
  新建腳本/錄製腳本/第一次寫腳本、最近修改的腳本清單（名稱＋檔名）、不再顯示勾選。

原則不變：純 Python 標準函式庫、無圖片素材（icon 用 Canvas 繪製或大字元符號）、
無插件、全繁體中文。不要改其他代理負責的檔案。

## A 主視窗（按鍵精靈9.py，必要時 qm_tools.py 小改）
照 main_002/main_001 重做主視窗：綠色標題橫幅、左 icon 直欄
（我的腳本/錄製腳本/抓點抓色/快速引導/設置——雲/找/賣腳本為原版線上服務，
不做假功能，改放本機功能並在 README 註明差異）、工具列照原版順序、
腳本目錄＋底部 ＋（新增分類）×（刪除分類）↻（刷新）、表格欄位照原版
（有效/描述雙行/啟動熱鍵/中止熱鍵/修改時間）、選中列米黃底＋屬性鈕、
狀態列（版本號：9.51 Python復刻 Step2、官網/論壇連結開瀏覽器、
右下 按鍵抓抓/網頁按鍵精靈 鈕，後者開系統瀏覽器到按鍵精靈官網或顯示說明）。
快速引導頁照 main_001（大圖磚 Canvas 繪製、最近修改清單可雙擊開啟編輯、
不再顯示勾選存 qmacro_py.ini，啟動預設顯示快速引導或我的腳本依設定）。
新增：腳本任務管理器視窗（列出運行中腳本、暫停/繼續/停止/全部停止）；
導入腳本（選 .Q/.txt 複製進目前分類）；.Qe 加密腳本可開啟運行（本復刻格式）；
禁止重複運行（RunOnce=1 時同腳本運行中再按啟動熱鍵不重複啟動，狀態列提示）；
全部中止熱鍵（設定，預設 F11）停止全部腳本。
保留 step1 全部功能（選單可保留但精簡，右鍵選單、UserVar、熱鍵、設置、小精靈）。

## B 編輯器（qm_editor.py＋新增 qm_translate.py、qm_designer.py）
照 editor2 重做編輯器：
- 頂部大 icon 工具列（Canvas 或大符號＋文字下）：新建/打開/保存/保存退出/
  調試/錄製/抓抓/發佈（製作小精靈）/資源庫/學習中心（開使用說明）；
  標題「按鍵精靈 - 腳本名」。
- 左 icon 直欄：腳本/界面/附件/腳本屬性 切換左側面板。
- 腳本面板：基本命令/全部命令 分頁。基本命令＝手風琴表單：
  鍵盤命令（按鍵擷取欄/類型下拉 按鍵·按下·彈起/執行次數/插入→；
  按鍵組合；腳本暫停按任意鍵繼續下拉＋把按鍵碼存入變數；查詢按鍵碼）、
  滑鼠命令（動作下拉/次數/座標 X Y/插入）、控制命令（循環次數、延時毫秒、
  IfColor 條件、跳轉標籤 插入）、顏色/圖形命令（找色/找圖參數插入）、
  其它命令（訊息框/輸入文字/運行程式/註釋 插入）、插件命令（清單雙擊插入）。
  全部命令＝step1 命令庫樹＋搜尋。
- 中央：普通/原始檔案 分頁＋搜索副程式下拉（列 Sub/Function，選了跳行）。
  普通視圖：qm_translate.translate_line(line)->(中文說明, 類別) 逐行中文渲染
  （循環/條件紫色、鍵盤滑鼠藍色、延時藍色、註釋綠色、其他黑色），
  唯讀清單，雙擊跳到原始檔案對應行；原始檔案＝step1 程式碼編輯（高亮/行號）。
- 右：腳本屬性 屬性樹（基本/熱鍵/運行/其他 分組，值可編輯：描述、檔案名唯讀、
  啟動/暫停/中止/全部中止熱鍵擷取、腳本循環下拉、禁止重複運行、自動運行、
  設置界面狀態）＋腳本說明分頁（Comment 可編輯）。
- 界面面板：qm_designer 界面設計器——工具箱（標籤/輸入框/按鈕/單選框/多選框/
  下拉框/分組框/圖片框）點選後在畫布放置、拖曳移動、選取後右側改屬性
  （名稱/標題/預設值/位置/大小）、刪除；設計存入腳本 [SetupUI] QUI 為
  JSON（本復刻格式，README 註明與原版 OCX 界面不互通）；
  運行前若有界面設計，彈出表單收集值寫入同名變數，按鈕觸發
  Event 按鈕名.Click 子程序（引擎支援 Event 定義，UI 層呼叫需引擎介面：
  若引擎無公開呼叫介面，先把按鈕事件轉成在腳本尾端附加呼叫的方式或
  在回報中說明做法）。
- 附件面板照 step1。底部：幫助/調試輸出 分頁（幫助顯示目前命令說明，
  資料來自 qm_help.py 若存在，否則顯示通用說明）。
- 自動備份：保存時把舊檔複製到 QMScript/自動備份/自動備份NN.bak 輪替 5 份。
- 資源庫視窗：列 lib/*.qml 與其中函數，插入 Import 與呼叫範例。

## C 引擎與功能補完（qm_engine.py、qm_plugins.py、qm_help.py、test_engine.py）
- Class…End Class：Public/Private 變數、Sub/Function 方法、
  Property Get/Let/Set、New 類別名、Me、Class_Initialize/Class_Terminate（可選）。
- qm_help.py：由 evidence doc/command.ini 產生命令說明 dict（繁體），
  提供 get_help(name)->str。
- Bkgnd.FindPic/FindPicEx（後台找圖，經 backend 後台擷取；Mock 用假螢幕）。
- FindPic 效能：以首列位元組搜尋加速（bytes.find 找候選），保持正確性。
- Plugin.ColorEx 常用方法補齊（查範例/ini 證據，沒有證據的不要編造，
  明確錯誤）；Window.SearchEx 若範例有用到就補。
- 測試新增：Class/Property、普通視圖翻譯（若 qm_translate 已存在則測，
  不存在 skip）、Bkgnd.FindPic、qm_help 查詢。全部測試要過。

---

## 附錄：STEP3.md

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

---

## 附錄：STEP4.md

# Step4 規格（基底 step3，套用原版 UI icon）

使用者要求：原版 UI icon 導出套用，不要自繪（SVG/Canvas）icon。
已靜態導出原版 按鍵精靈9.exe（BITMAP 91/ICON 66/GIF 50）與
picker.exe/Recorder.exe 資源，精選放入 image/（50+ 張，語意命名），
載入器 qm_icons.py：get_icon(name, master, scale)、set_window_icon(window)。
缺檔回 None，UI 退回文字，不可崩潰。PhotoImage 要保留參照。

image/ 對映（節錄）：
- app/app_small 原版 M logo；robot 藍機器人；logo_text 按鍵精靈9 字樣
- run/pause/stop/record/plus/delete/up/down/home/lock/help/script_file
- save/save_exit/open/list_add/attach_link/hand/question（工具列 strip 切圖）
- folder_new/img_delete/img_copy/window_new/window_copy/interface
- shield/monitor/chat/house/window/tools/box/globe（48px 大 icon）
- rail_script/rail_ui/rail_attach（編輯器左欄，另有 _full 含文字版）
- picker_color/image/mouse/handle（+_sel 選中版，78x66 含文字圖磚）
- tab_write/tab_find/tab_sell/tab_member（137x40 原版分頁圖）

## A 主視窗與工具（按鍵精靈9.py、qm_tools.py、qm_runner.py）
- 視窗 icon 用 app；標題橫幅 logo 改 app/robot 圖，拿掉 Canvas 機器人。
- 左 icon 直欄改原版圖（我的腳本=script_file 或 tab_write 裁圖、錄製=record、
  抓抓=picker_app、快速引導=house/home、設置=tools），拿掉 Canvas 線條 icon。
- 工具列按鈕加原版小 icon（新建 plus、錄製 record、運行 run、暫停 pause、
  繼續 run、停止 stop、全部停止 stop、發佈 box、任務管理器 list_add）。
- 快速引導三圖磚與機器人改原版圖（新建 folder_new/plus 放大、錄製 record、
  第一次寫腳本 help/question、右下 robot.png），拿掉 Canvas 圖磚繪製。
- 腳本目錄底部 ＋×↻ 改 plus/delete/up 或文字保留但加 icon；
  表格描述欄可加 script_file 小圖（Treeview image）。
- 抓抓頁籤改原版圖磚按鈕列（顏色/圖像/鼠標/句柄 用 picker_* 圖，
  選中用 _sel），或至少頁籤標題加圖；新建腳本對話框圖磚用原版圖
  （空白 script_file 放大、帶界面 interface/rail_ui）。
- 小精靈執行器橫幅 logo 與運行/暫停/停止按鈕加原版 icon。
- make_package 打包要包含 image/ 與 qm_icons.py。

## B 編輯器（qm_editor.py、qm_designer.py）
- 視窗 icon app；頂部大 icon 工具列全部改原版圖（新建 plus/folder_new、
  打開 open、保存 save、保存退出 save_exit、調試 run、錄製 record、
  抓抓 picker_app、發佈 box、資源庫 list_add、學習中心 help/book 用 chat/house，
  停止 stop），拿掉 Canvas 繪製 icon，icon 上文字下保留。
- 左 icon 直欄改 rail_script/rail_ui/rail_attach 原版圖，腳本屬性用 interface 或 tools。
- 基本命令手風琴標題可加小 icon；底部/右側按鈕視情況加 icon。
- 界面設計器工具箱按鈕加原版小 icon（標籤/輸入框/按鈕等用現有圖對映，
  沒有對映的保留文字，不要自繪）。

---

## 附錄：STEP5.md

# Step5 規格（基底 step4，UI 更像原版＋功能補完）

原版 9.51 主視窗證據（截圖描述）：上方分頁 寫腳本/找腳本/賣腳本/會員；
表格欄 有效/啟動熱鍵/中止熱鍵/描述；右側「腳本屬性」面板（保存/快查鈕）；
底部狀態列連結 官方網站/命令大全/腳本庫。編輯器證據 editor1/editor2：
程式碼左側有一列小 icon 工具（上下移/刪除/註釋等）、底部幫助區
「這是按鍵精靈的腳本原始檔案…[我知道了，以後不必提示]」（紅字連結）、
右側屬性樹分組 icon、搜索副程式下拉。
原版 icon 已在 image/（56 張），繼續用原版圖，不要自繪。
原則不變：純 Python、無插件、全繁體中文。不改其他代理檔案。

## A 主視窗（按鍵精靈9.py、qm_tools.py 小改）
- 右側「腳本屬性」面板：選中腳本時顯示描述/啟動/暫停/中止熱鍵/循環/
  禁止重複/自動運行/啟用，可編輯保存回 .Q；面板上「保存」「快查」鈕
  （快查＝腳本搜尋框，輸入即時過濾列表）。面板可收合。
- 主題切換：設置裡選 綠色（2014風）/藍色（9版風），橫幅與左欄選中色、
  工具列底色跟著換，存設定重啟生效（或即時套用更好）。
- 橫幅右側 設置/反饋 改用原版圖感（image 有 tools/question；
  另可從 evidence/icons_raw 取 bmp384 設置/bmp394 反饋 圖複製進 image/ 使用）。
- 腳本列表列高/字體更接近原版（9-10pt）、有效勾選、選中米黃底保留；
  分類樹資料夾圖、底部連結列加 命令大全（開命令說明視窗，資料 qm_help
  可搜尋清單＋說明）/腳本庫（開資源庫）/官方網站。
- 定時運行：右鍵/屬性面板設定每日時間或延遲分鐘後運行選中腳本，
  主視窗計時器觸發，任務管理器顯示待定時項目，可取消。
- 運行日誌視窗：顯示最近運行/停止/錯誤紀錄（時間/腳本/結果），可清空/匯出 txt。

## B 編輯器（qm_editor.py、qm_designer.py 小改）
- 程式碼區左側小 icon 工具列（原版圖）：上移行/下移行/刪除行/複製行/
  註釋切換（//）/取消註釋/插入標籤/跳到定義，hover 提示。
- 底部幫助區照原版文案＋紅字「[我知道了，以後不必提示]」可關閉並記住
  （存設定檔 editor_help_dismissed）；幫助/調試輸出/變數監視分頁保留。
- 普通視圖每行左側加類別小 icon（鍵盤/滑鼠/循環/條件/延時用原版圖），
  行高與原版接近；原始檔案目前行底色、斷點行紅底保留。
- 右側屬性樹分組加原版小 icon；搜索副程式下拉保留並可輸入過濾。
- 學習中心視窗：內建教學清單（第一次寫腳本/找色找圖/後台點擊/
  界面設計/熱鍵設置…），點選顯示圖文說明（文字＋原版 icon），
  可一鍵開啟對應演示腳本編輯器。
- 編輯器主題跟隨主視窗設定（讀 qmacro_py.ini theme，綠/藍橫幅與選中色）。

## C 相容性實跑（qm_engine.py、qm_plugins.py、qm_win32.py、test_engine.py）
- 把原版 66 個範例 .Q 全部用 Mock backend 實際執行（非僅語法檢查），
  記錄失敗原因；能修的引擎/插件相容問題直接修（要有證據/範例依據），
  需要真視窗/真檔案的合理跳過並在回報列明。新增 test 涵蓋修復點。
- 錯誤時自動截圖：engine 參數 error_screenshot_dir，腳本出錯時經
  backend 擷取全螢幕存 BMP（Pic 既有存圖邏輯），主視窗日誌可引用路徑
  （介面先做引擎端＋測試）。
- 效能：FindColor 大範圍掃描優化（bytes 搜尋候選比照 FindPic），
  附計時對照。
- test_engine.py 全過，原版 66 語法回歸全過。

---

## 附錄：STEP6.md

# Step6 規格（基底 step5，UI/功能照反編譯證據對齊，禁止自創）

證據（靜態解析，未執行原版 exe）：
- ~/workspace/anjian9/evidence/decompile/main_dialogs.txt
  主程式 46 個 DIALOG 模板（控件文字/座標/尺寸）、17 個 MENU、630 條 STRING
- 同目錄 picker_dialogs.txt / recorder_dialogs.txt
- evidence/original/QuickMacroPortable/doc/command.ini（122 內建命令）
  doc/command.xml、doc/syntax.xml、plugin/*.ini（17 插件函數清單）
  QMScript 66 範例、lib/*.qml、qmacro.ini、annotation.xml
規則：新增/修改的 UI 文字、選單項目、對話框欄位、功能行為都要能在
上述證據找到出處；找不到證據的不要做，標「無證據未做」。
原版 icon 繼續用 image/。純 Python、無插件、全繁體中文。

## A 主視窗（按鍵精靈9.py、qm_tools.py）
- 腳本列表右鍵選單照 MENU 156 順序與文字：修改腳本/刪除腳本/
  複製到當前分類/複製到分類▸/移動到分類▸/查看原始檔案/導出腳本/
  製作按鍵小精靈/分享腳本源碼/製作簡單遊腳本/製作加密腳本/
  運行腳本/對比腳本/刷新腳本列表（分隔線照原版）。
  缺的功能補上：複製到分類、移動到分類、查看原始檔案（唯讀顯示
  .Q 原文）、導出腳本（另存 .Q）、對比腳本（選兩支並排 diff 高亮）、
  分享腳本源碼（照 DIALOG 184 欄位，本地產生分享文字/檔案，不連網）、
  製作簡單遊腳本（無證據格式→照 STRING/對話框證據能做多少做多少，
  不明說降級）。製作加密腳本已有 .Qe 對應。
- 空白處右鍵照 MENU 157：新建腳本/錄製腳本/導入腳本/備份所有腳本/
  全部有效/全部無效/刷新腳本列表。補：備份所有腳本（照 DIALOG 272
  備份腳本欄位，打包 QMScript zip）、全部有效/全部無效。
- 導入腳本對話框照 DIALOG 192 欄位；關於對話框照 DIALOG 100；
  設置對話框欄位照 DIALOG 237 核對增減（有證據才加）。
- 托盤右鍵選單照 MENU 250（顯示主視窗/運行腳本▸…，看證據全文）。
- 循環執行對話框照 DIALOG 136（屬性面板循環設定與此對齊）。

## B 編輯器/抓抓/錄製（qm_editor.py、qm_designer.py、qm_tools.py 抓抓錄製部分與 A 協調避免衝突：B 只改 qm_editor.py、qm_designer.py）
- 普通視圖右鍵照 MENU 139/158：語句下移/語句上移/語句刪除/剪下/
  複製/貼上/列印（+139 有中斷點子選單，看證據）。補列印（產生文字
  檔/系統列印對話框，Windows 用 os.startfile print，降級存 txt）。
- 跳轉到行對話框照 DIALOG 573（Ctrl+G）。
- 批註對話框照 DIALOG 375（腳本 [Comment] 編輯，證據欄位為準）。
- 附件面板照 DIALOG 207 欄位核對。
- VB Script生成器照 DIALOG 202（證據欄位：看 main_dialogs 全文，
  產生 VBS 程式碼插入編輯器）。
- 自定義界面對話框照 DIALOG 266 核對設計器屬性。
- 錄製選項照 MENU 159（記錄鍵盤操作/記錄滑鼠點擊/記錄滑鼠移動軌跡
  勾選）— 若在 qm_tools 則留給 A，B 在編輯器錄製按鈕下拉呈現。

## C 腳本完全通用（qm_engine.py、qm_plugins.py、qm_win32.py、test_engine.py、新增 支援度.md）
- 122 內建命令（command.ini）逐一實跑測試：補滑鼠 H/S 16 個
  （LeftClickH 等，行為同普通模擬）、Exit For/Sub/Function/Event 驗證。
- 17 插件依 plugin/*.ini 函數清單逐一對照實作，缺的補（證據：
  ini 說明+範例+DLL 匯出名，DLL 在 evidence/original/.../plugin/*.dll
  可靜態看匯出表/字串，禁止執行）；語意不明標推定。
- VBScript 標準函數對 qm_commands 命令樹逐一核，缺的補。
- 產出 支援度.md 對照表：每個指令 已支援/降級/未支援+原因+證據出處。
- test_engine 新增覆蓋，全部 PASS；66 範例語法+實跑回歸不退步。

---

## 附錄：STEP7.md

# Step7 規格（基底 step6，功能更齊全＋Q語法全測試）

規則延續：反編譯證據為準、無證據不自創、推定標明、純 Python 無插件、全繁體中文。
證據：evidence/decompile/*_dialogs.txt、doc/syntax.xml（142 關鍵字）、
doc/command.ini（122）、doc/command.xml、plugin/*.ini、66 範例、whatsnew.txt。

## A Q語法全測試（qm_engine.py、qm_plugins.py、qm_win32.py、test_engine.py、新增 語法支援度.md）
- 以 syntax.xml 142 關鍵字＋Q語言語句全集建語法測試矩陣，逐項實跑：
  Dim/ReDim Preserve/Private/Public/Const/Set/Erase/DimEnv/Global、
  If/ElseIf/Else/End If 單行與區塊、Select Case（含 Case Else/範圍/多值）、
  For/To/Step/Next、For Each/In、Do While/Until/Loop While/Until/Wend、
  While/Wend、Rem/Goto、Gosub/Return、Sub/Function（ByVal/ByRef/可選參數/
  陣列參數）、Call 有無括號、Event、Class/Property Get Let Set/New/Me、
  With/End With、On Error Resume Next/Goto 0、Err 物件、
  運算子全集（算術/比較/邏輯 And Or Not Xor Eqv Imp/字串 &/Is/Mod/整除\/
  次方^/一元負號）、字串串接與續行 _、註釋 ' 與 //、多語句 : 分隔、
  陣列宣告/多維/UBound/LBound、VBSBegin/VBSEnd、Declare/Import/Lib、
  UserVar 各型（DropList/數值/文字/勾選）、BeginThread/StopThread/
  PauseThread/ContinueThread/GetThreadID、EndScript/ExitScript/RestartScript、
  Exit For/Do/Sub/Function/Event、With、Execute/Eval（如有證據）、
  變數大小寫不敏感、中文變數名、數字格式（十六進位 &H/八進位 &O/科學記號）。
- 每項寫最小腳本實跑斷言結果；失敗的修引擎（證據：範例/whatsnew/VBScript語意）。
- 產出 語法支援度.md：逐項 已支援/降級/未支援+證據。
- test_engine 全部 PASS，66 範例回歸不退步，支援度.md 同步更新。

## B 主視窗功能補齊（按鍵精靈9.py、qm_tools.py）
- 設置「腳本格式」頁接線到編輯器設定（編輯器字體/普通視圖顏色/自動保存/
  自動補全/縮進去空行/導出批注檔）：主視窗存 qmacro_py.ini，
  欄位照 DIALOG238 證據；自動保存與定期備份在主視窗實作。
- 熱鍵模式五式（DIALOG238 原文）：能實作的接線（如模式差異在
  註冊方式），不能的明說僅保存。
- STRING 證據掃描：main_dialogs.txt 630 條 STRING 逐條核對，
  有對應功能未做的補上（訊息文字對齊原文），無證據不新增。
- 抓抓/錄製照 picker_dialogs.txt/recorder_dialogs.txt 核對欄位文字。

## C 編輯器功能補齊（qm_editor.py、qm_designer.py）
- 讀 qmacro_py.ini 腳本格式設定並套用：編輯器字體、普通視圖代碼顏色、
  自動保存間隔、自動補全開關、自動縮進去空行、導出批注檔。
- 循環一段時間 Type=2 在編輯器調試/運行支援（與主視窗一致，推定標明）。
- STRING/DIALOG 證據掃描編輯器相關未做項補齊（有證據才做）。

---

## 附錄：STEP8_AUDIT.md

# Step8 全方面大檢查（基底 step7）

使用者指示：反編譯查證原版、發現問題就修、完成度達 90% 再回報，
有進展畫面截圖。規則：證據為準、無證據不自創、推定標明、
純 Python 無插件、全繁體中文、原版 exe/DLL 僅靜態解析禁止執行。

證據：evidence/decompile/{main,picker,recorder}_dialogs.txt
（46+ 對話框/選單/字串）、evidence/original/QuickMacroPortable/
doc/{command.ini,command.xml,syntax.xml,whatsnew.txt}、plugin/*.ini、
QMScript 66 範例、lib/*.qml、qmacro.ini、annotation.xml、
evidence/ui_ref/*.png、evidence/icons_raw/。

完成度評分（加權，誠實估，附依據）：
- UI 接近原版 25%（主視窗/編輯器/抓抓/錄製/對話框/選單文字版面）
- 功能齊全 25%（原版選單/對話框功能逐項有無+能用）
- 指令與語法 30%（122內建/185插件/90 VBS/173語法，行為正確性）
- 格式相容 10%（.Q 讀寫往返/編碼/附件/UserVar/熱鍵欄位）
- 穩定與效能 10%（崩潰/錯誤處理/找圖找色速度/長跑）
物理限制（真硬件模擬/Web WQM/OCR/雲端）不計入分母但須明列。

## A 主視窗與工具稽核（按鍵精靈9.py、qm_tools.py）
逐項核對：17 MENU、主視窗相關 DIALOG、630 STRING 中主視窗/抓抓/錄製
相關條目、picker/recorder 模板。找：文字不符、功能缺失、按鈕無作用、
版面溢出、設定存了沒接線。發現就修。回報問題清單（已修/未修+原因）、
本區完成度%與依據。

## B 編輯器與設計器稽核（qm_editor.py、qm_designer.py、qm_translate.py、qm_commands.py、qm_help.py）
逐項核對：編輯器 MENU/DIALOG/STRING、command.xml 命令樹與基本命令表單
參數、普通視圖翻譯正確性（66 範例逐行翻譯不崩/可還原）、設計器控件
屬性。找問題就修。回報同上。

## C 引擎/插件/格式稽核（qm_engine.py、qm_plugins.py、qm_script.py、test_engine.py、支援度.md、語法支援度.md）
- 122 內建參數/預設值/回傳值對 command.ini 說明逐項核（不只存在）。
- 185 插件方法語意對 ini/範例核，邊界值（空字串/0/負數/超範圍）不崩。
- .Q 往返：66 範例讀→寫→讀欄位不遺失；Big5/GBK/UTF-8 編碼；
  附件/UserVar/界面/批註欄位。
- 長跑/效能：找圖找色大圖、迴圈延時精度、記憶體。
找問題就修，測試全 PASS。回報同上。

## D Windows 後端與執行器稽核（qm_win32.py、qm_runner.py）
- ctypes 簽名/結構體/常數逐項靜態核對 WinAPI 文件知識，
  argtypes/restype 缺失補齊（64位元截斷風險）、錯誤碼處理。
- 熱鍵/托盤/後台點擊/截圖/錄製 hook 程式碼審查，找明顯 bug 修。
- 小精靈打包完整性（檔案清單/相對路徑/啟動）。
無法 Windows 實機驗證須明說。回報同上。

---

## 附錄：反編譯修正清單.md

# 按鍵精靈9 Step11 反編譯修正清單（UI為主）

總數：425項（A對話框/抓抓/錄製44 + B編輯器45 + C命令插入UI資料256 + D插件命令UI資料40 + E設計器/小精靈/幫助40）。
其中 UI 顯示/版面項 ≥380（A44、B UI37+翻譯8、C命令庫節點與模板236+訊息20、D40、E約37）。
每項證據：decompile DIALOG/MENU/STRING編號控件座標、chang原版截圖量測px、command.xml/command.ini/plugin ini、66範例。無證據不改、不編造；推定處已標明。
主視窗（含右側屬性面板）由另一代理專修，不在本清單。
驗證：py_compile全檔通過；test_engine PASS 287/FAIL 0/SKIP 0；66範例翻譯4679行不崩潰、.Q往返0遺失。截圖 auditA_*/auditB_*/auditE_* 共23張於 截圖/。
待整合：D的PLUGIN_UI面板接線、E的show_elf_maker/show_new_script_dialog/show_about主視窗呼叫、C的ReadMemory引擎實作（UI節點已補）。


---

# 工人A清單
# Step11 工人A 稽核：對話框／選單／抓抓／錄製／設定 UI 對齊反編譯模板

- 基底：`anjian9_step11/`，只改 `qm_tools.py`（未改 `按鍵精靈9.py` 等其他程式檔）。
- 證據：`evidence/decompile/{main,picker,recorder}_dialogs.txt`、`evidence/original/QuickMacroPortable/qmacro.ini`、`evidence/ui_ref/*_chang.png`、原版 icon 圖檔（`image/`，icons_raw 導出）。
- 方法：逐畫面比對 DIALOG 控件座標／尺寸／文字、MENU 項目順序、STRING 原文、chang 截圖量測 px。
- 總數：**44 項真修正**（下表逐項可驗證）。exe 僅靜態解析，未執行／未用 Wine。
- 截圖：`anjian9_step11/截圖/auditA_*.png`（12 張，Xvfb＋假後端實拍改後畫面）。

| # | 證據出處 | 原行為 | 修正 |
|---|---|---|---|
| 1 | main STRING 61927「請選擇“終止”／“重試”／“忽略”」 | MsgBox vbAbortRetryIgnore 按鈕寫「中止」 | 改「終止／重試／忽略」 |
| 2 | DIALOG 100/371 等確定／取消鈕配置 | MsgBox 按右上角關閉一律回 2（取消），vbOKOnly 也回 2 | 無取消鈕時回第一顆按鈕值（如 OK 回 1），有取消才回 2 |
| 3 | main MENU 209 鍵盤熱鍵 Shift/Ctrl/Alt＋尾端分隔線（id=0） | 熱鍵右鍵子選單無分隔線；BooleanVar 未保留參照可能被 GC 使勾選失效 | 補尾端分隔線；保留變數參照清單 |
| 4 | main DIALOG 266 自定義界面：保存(125,190)／恢復默認(190,190)／退出(255,190) | UserVar 對話框只有確定／取消 | 改保存／恢復默認／退出三鈕；新增 `UserVarPanel.reset()` 回到預設值（下拉／勾選／輸入皆可） |
| 5 | main DIALOG 266 id=1272 提示原文 | 無此提示 | 對話框底部加「如果腳本裡更新了設置界面但這裡沒有刷新，請重啟按鍵精靈就可以刷新。」 |
| 6 | chang 截圖量測 picker_color_chang.png 810×633、picker_mouse_chang.png 811×635 | 抓抓視窗 840×730 | 改 810×633，minsize 760×560 |
| 7 | chang 截圖：頂部灰列只顯示目前頁籤（如「顏色獲取」），靠左欄圖磚切換 | ttk Notebook 露出六個頁籤 | 隱藏頁籤列，加灰色標題列＋單一目前頁籤標籤，隨切頁更新（放大鏡／顏色獲取／圖像／找圖找色／句柄／滑鼠獲取） |
| 8 | picker DIALOG 296 顯示放大鏡(290,13)、抓抓使用幫助(368,6)；MENU 378 設置／幫助／關於 | 底部只有設置／幫助／關於／置頂 | 加「顯示放大鏡」勾選（切到放大鏡頁並同步勾選狀態）；「幫助」改「抓抓使用幫助」 |
| 9 | picker DIALOG 375/406 底部狀態「坐標：0，0      顏色：000000       大小：0，0」 | 初始狀態為自創文案 | 初始狀態改原版格式原文 |
| 10 | 版面量測（810×633 截圖） | 底部狀態列 pack 在 notebook 之後，內容過高時被擠出視窗外（實拍驗證） | bottom 先以 side=bottom pack，永遠可見；狀態字體 8pt＋限寬不遮按鈕 |
| 11 | picker STRING 61960「當前螢幕坐標\n  x:%d\n  y:%d\n  顏色:%06X\n  R:%d  H:%d…」 | 放大鏡資訊無兩空格縮排 | x/y/顏色/R·H/G·S/B·L 全部加兩空格縮排（初始值與更新值一致） |
| 12 | picker STRING 62016「獲取顏色與坐標／只獲取顏色／只獲取坐標」 | 下拉為「獲取顏色與坐標／獲取坐標／獲取顏色」（文字與順序皆錯） | 改原版三項原文與順序 |
| 13 | picker DIALOG 285 清空(9,269 20×16)＋綠字說明(31,269)；截圖底部只有清空 | 放大鏡底部多一列保留功能按鈕，且 10 列清單＋清空被裁切 | 保留功能（加入目前點／刪除／複製坐標／複製顏色／GetPixelColor／FindColor／插入）改儲存點清單右鍵選單；壓縮間距／列高，10 列＋清空＋綠字在 633 高內完整顯示（實拍） |
| 14 | picker 全域用語「坐標」（DIALOG 129/285/289/293、STRING 61960/62016）；main 亦作坐標 | 使用者可見文字混用「座標」（複製座標、請輸入整數座標、句柄與座標等 5 處） | 統一改「坐標」 |
| 15 | chang 截圖 picker_color：開啟時 X/Y=0，顏色 16/10 進制、RGB、HSL 欄位皆空白 | 預填 000000／0／00 | 顏色／RGB／HSL 初始改空白（X/Y 維持 0） |
| 16 | picker DIALOG 293 獲取 id=1246 171,53 23×21（高按鈕）；截圖 X/Y 輸入框約 85px | 獲取為一般高度寬鈕，X/Y 框過寬 | 獲取改高按鈕（height=2），X/Y 框寬 13→11 |
| 17 | chang 放大鏡截圖 H:237 S:76 L:222（0–240 刻度）；STRING 61960 R/H、G/S、B/L | 顏色頁 HSL 用 H 0–360、S/L 0–100，與放大鏡不一致 | 顏色頁改 0–240 刻度，`_color_from_hsl` 同步除以 240 |
| 18 | picker STRING 62130「區域找色／模糊找色／中心找色／區域找圖」；DIALOG 376 查找類型：(13,133) 下拉；main STRING 61933 FindCenterColor 說明 | 只有找色／找圖二選一 radio，缺模糊／中心找色 | 改四種查找類型下拉（位置在相似度下方，照 DIALOG 376 y 順序）；生成代碼分別 FindColor／FindColorEx／FindCenterColor／FindPic；測試執行中心找色由中心逐圈（只掃圈邊）搜尋，模糊找色才用相似度容差 |
| 19 | picker DIALOG 376 選擇區域 id=1451 137,39 28×25 文字「選擇\r\n區域」；STRING 62045 全屏顯示 | 「選擇區域」單行、「全螢幕」 | 改兩行「選擇\n區域」；「全螢幕」改「全屏顯示」 |
| 20 | picker DIALOG 376 id=1452 刻度文字「0                0.5               1」 | 刻度間距自創 | 改原文間距 |
| 21 | picker STRING 62106 獲取／62107 停止 | 測試按鈕「開始測試／停止測試」自創 | 改「獲取／停止」切換 |
| 22 | picker DIALOG 376 結果 id=1414 13,189，在自動連續找(13,164)下方 | 結果與測試按鈕同列 | 結果移到下方一列 |
| 23 | picker DIALOG 376 生成 id=1403 137,233 在返回變數列右側；使用附件圖片路徑 id=1409 13,251 在下方 | 附件勾選與返回變數同列、生成在下方左側 | 生成移到返回變數列右側；使用附件圖片路徑移到下方一列 |
| 24 | picker DIALOG 376 顏色值欄無預設文字 | 顏色值預填 0000FF；查找區域右下固定 1023,767 | 顏色值改空白（驗證訊息照 STRING 62143）；查找區域預設改依後端螢幕尺寸（推定，fallback 1023,767） |
| 25 | picker DIALOG 289 座標：指定視窗句柄(3,2)／截圖設置(73,2)／抓多點(122,2)；保存到(72,17)／瀏覽(289,17)／打開目錄(320,17)；截屏(2,32)／上一張(35,32)／下一張(35,48)／載入點陣圖像(2,64)；螢幕範圍(72,35)／左上角坐標(122,35)／右下角坐標(253,35) | 頂列順序為截屏／載入／上一張／下一張／指定句柄／截圖設置／抓多點，保存到與螢幕範圍擠同列且右側被裁 | 依座標重排三列（指定句柄列、保存到列、截屏列＋螢幕範圍列）；保存到改勾選框（原版 cls=#128）；畫布 620×290→430×215、側欄寬度縮小，810 寬內不裁切（實拍） |
| 26 | picker DIALOG 289 id=1373 抓圖說明原文（含換行） | 說明文字逗號／換行位置不同 | 改原文兩行 |
| 27 | picker DIALOG 375/406 狀態格式；DIALOG 129 隱藏網格 id=1469；STRING 62162 隱藏網格／62163 顯示網格 | 圖像底部「起點：-　終點：-　大小：-」，無網格切換 | 底部改「坐標：x，y      顏色：XXXXXX       大小：w，h」；加顯示／隱藏網格按鈕，畫布繪網格線 |
| 28 | picker STRING 62160「24位點陣圖 (*.bmp)\|*.bmp\|All Files (*.*)\|*.*」 | 載入對話框多「PNG 圖片」類型 | 改原版兩類型（PNG 仍可經 All Files 選取，解析不變） |
| 29 | picker STRING 62125 序號／62126 坐標與顏色值 | 多點清單標題只有「坐標與顏色值」 | 改「序號　坐標與顏色值」 |
| 30 | picker DIALOG 292 群組 y：當前視窗(3,49)／句柄測試(4,179)／當前父視窗(4,224) | 當前視窗→當前父視窗→句柄測試 | 改當前視窗→句柄測試→當前父視窗 |
| 31 | picker DIALOG 292 欄位：客戶區內滑鼠位置(58,116)／客戶區大小(73,148)／左上角(16,162)＋大小(90,162) | 順序為客戶區大小／左上角/大小／客戶區內滑鼠位置 | 改原版順序；標籤「左上角/大小」改「左上角」，值含大小 |
| 32 | picker DIALOG 292 隱藏(17,193)／顯示(42,193)／置前顯示(74,193)／取消置前(113,193)；獲取 id=1101 282,267 在視窗樹下方 | 獲取擠在句柄測試列第 5 顆 | 測試列只留四鈕原順序；獲取移到視窗樹下方右側 |
| 33 | picker DIALOG 292 id=1454 圖示 8,23 21×21 在拖動提示左側 | 只有文字提示 | 加原版 hand icon（image/hand.png）於提示左側 |
| 34 | picker DIALOG 290 id=1473「若無法識別滑鼠特徵碼，可更換成“方式一”」；id=1474「用[基本命令]-->[滑鼠命令]裡的“GetCursorShape”命令…」 | 直引號且寫 `->` | 改彎引號與 `-->` 原文；綠字換行寬度修正不裁切 |
| 35 | picker DIALOG 377 設置 324×170 DLU | 設置視窗自動尺寸、可縮放 | 固定 612×380（DLU 換算）、不可縮放 |
| 36 | picker STRING 62153「此熱鍵已被設置，請換其他熱鍵設置。」 | 抓抓設置四熱鍵可重複儲存 | 確定時檢查重複（非無），重複跳原版提示且不關閉 |
| 37 | picker DIALOG 100 關於 Picker 195×106；順序版本(81,38)／版權(4,55)／按鍵精靈網站(4,66)／兄弟軟體官網(4,77)／確定(139,81) | 順序版權→網站→官網→版本，自動尺寸 | 改原版順序，固定 370×240 |
| 38 | main STRING 61896 錄製提示原文（含「錄製過程中，您可以隨意拖動這個視窗」）；61898 保存／關閉／重新錄製提示；61901「%d個動作已錄製」 | 初始提示缺第二句；停止後只有動作數 | 初始／停止提示改原文（去 ct 標記）；停止顯示動作數＋61898 全文 |
| 39 | main STRING 61895「保存已經錄製的動作，退出錄製模式」；picker STRING 62127 剪下板用語 | 錄製窗無保存鈕（靠關閉詢問）；複製狀態寫剪貼簿 | 加「保存」按鈕（保存並退出）；狀態改「已複製腳本到剪下板。」 |
| 40 | main DIALOG 351 製作按鍵小精靈＋352 基本資訊＋353 更多設置 | 小精靈對話框單一表單 | 改基本資訊／更多設置兩頁籤 |
| 41 | main DIALOG 351 請在這裡選擇按鍵小精靈模版(16,292)；STRING 62018 免費型／會員型／商業型原文 | 無模版選擇 | 更多設置頁加模版標籤＋三型下拉（預設免費型），result 新增 elf_type |
| 42 | main DIALOG 352 使用說明群組(6,154) 在自動執行(17,139)／默認中止熱鍵列下方；DIALOG 351 退出 id=2 285,300 | 說明框在名稱下方、取消鈕 | 說明移到自動執行／中止熱鍵下方；取消改「退出」 |
| 43 | main STRING 62035「請選擇您要生成的小精靈的路徑」 | 路徑未填提示自創 | 改原版提示原文 |
| 44 | main DIALOG 363 搜索命令 id=1257 151,0 38×14；STRING 119 按鍵精靈 | 命令大全搜尋標籤「搜尋：」；托盤預設 tooltip「按鍵精靈9」 | 改「搜索命令」；tooltip 預設改「按鍵精靈」 |

## 驗證

- `python3 -m py_compile qm_tools.py` 通過。
- Xvfb 實拍 12 張截圖（假後端：游標 358,230、顏色 F2E6E7、螢幕 1280×800）：
  `auditA_picker_color/magnifier/image/test/handle/mouse/settings/about.png`、
  `auditA_recorder.png`、`auditA_package_basic/more.png`、`auditA_uservar.png`。
  逐張檢查無控件被裁切／遮擋（過程中發現並修掉：底部列被擠出、圖像頁右欄裁切、
  放大鏡清單末列裁切、滑鼠頁綠字裁切）。
- 功能冒煙（同截圖腳本輸出）：四種查找類型生成代碼分別為
  FindColor／FindColorEx／FindCenterColor／FindPic；顏色值空白驗證回
  「顏色值為空，請輸入或選中一個顏色值。」；中心找色執行回 (-1,-1)（假圖無該色）；
  UserVar 恢復默認後值回到預設（次數 99→10、模式穩定→快速）；
  小精靈模版預設免費型；MsgBox 按鈕為終止／重試／忽略。
- 未驗證：Windows 真機字體（微軟正黑體）下版面（Linux 截圖為替代字體，較寬）；
  中心找色與原版掃描順序細節（僅證據支持由中心找，逐圈為實作）；
  模版三型僅 UI 與 result 欄位，未接打包差異（無證據不編造）。

---

# 工人B清單
# Step11 工人B 稽核清單（編輯器 UI 逼近原版＋普通視圖翻譯）

範圍：只改 `anjian9_step11/qm_editor.py`、`anjian9_step11/qm_translate.py`；截圖存 `anjian9_step11/截圖/auditB_*.png`（editor/mouse/annotation/vbs/goto）。
證據：`evidence/decompile/main_dialogs.txt`（MENU/DIALOG/STRING）、`evidence/ui_ref/editor_original_chang.png`（1918×1137 量測）、`editor_mouse_chang.png`、`evidence/original/QuickMacroPortable/annotation.xml`（Big5 解碼）、QMScript 66 範例。
驗證：兩檔 py_compile 通過；66 範例逐行翻譯 4679 行不崩潰、行數一致；Xvfb 截圖實看。

| # | 證據 | 原行為 | 修正 |
|---|---|---|---|
| B01 | 截圖量測：標題列高28px底#61a4bb | 26px #6aa9c9，狀態「就緒」塞標題列 | 28px #61a4bb；狀態移工具列右端灰字 |
| B02 | 截圖量測：工具列高77px底#f5f5f5、按鈕寬約72px | 綠底#cfe8d8、64×62 | 底#f5f5f5、按鈕72×70、hover淺藍#cce8ff |
| B03 | 截圖分組直線（保存退出後、發佈後） | 無分隔 | 調試/神盾前加1px直線分隔 |
| B04 | 截圖打開/發佈右側小箭頭；STRING62139/33019 | 標籤「打開 ▾/發佈 ▾」 | 標籤改「打開/發佈」，箭頭獨立小標籤右置 |
| B05 | MENU348 publish五項原文順序 | 發佈選單僅2項含自創「（本地降級）」 | 導出腳本/製作按鍵小精靈/分享腳本源碼/製作簡單遊腳本/製作加密腳本 |
| B06 | STRING32995/32994 | 打開選單「打開腳本…/新建腳本」 | 「打開/新建」 |
| B07 | 截圖工具列右側空白x>900；DIALOG182 | 右側擠繼續/單步/停止/語法檢查/查找取代5鈕 | 移到底部調試列（調試資訊/繼續/單步[ScrollLock]/中止[F12]/語法檢查） |
| B08 | 截圖量測左欄約75px底#d9d9d9、選中#cce8ff黑字、鈕高約78px | 64px、綠底白字選中、64高 | 72px、#d9d9d9、選中#cce8ff黑字、68×78 |
| B09 | 截圖量測1918px：命令面板370/中央1175/右298 | 權重2:5:2右欄過寬中央過窄 | 權重37:118:30，minsize 300/500/260 |
| B10 | 截圖手風琴標題列高28px底#b5bed6、標題置中、右端箭頭、無左icon | #b9c6de、icon+標題+箭頭擠左 | 28px #b5bed6、置中、箭頭右端、去icon、互斥保留 |
| B11 | DIALOG148鍵盤表單無擷取按鈕 | 多「擷取按鍵/擷取組合鍵」兩列 | 移除，表單列高對齊截圖 |
| B12 | STRING108滑鼠動作順序 | 左單/左雙/右單/中單… | 左單/右單/中單/左雙/左按/左彈/右按/右彈/中按/中彈 |
| B13 | STRING62060查詢滑鼠動作清單 | 查詢下拉僅4項 | 補齊12項（選擇滑鼠動作…滾輪向上滾動） |
| B14 | STRING62095預設方式/方式1 | 滑鼠形狀模式僅1項 | 補「方式1」 |
| B15 | DIALOG151控制命令原文 | 自創循環次數/延時毫秒/If條件/跳轉標籤表單 | 重建：如果點…的顏色…則執行/注意抓點/準備循環執行…遍/如果運算式…取值為真則/跳轉到標記·調用副程式·標記·副程式單選/腳本停止運行/如何使用控制命令？例子 |
| B16 | STRING160：0等於1不等於2大約等於 | IfColor模式含自創「近似等於/近似不等於」4項 | 改等於/不等於/大約等於3項 |
| B17 | DIALOG185其它命令原文 | 訊息框/輸入文字/註釋/調試輸出表單 | 重建：延時·時間·毫秒/鍵入內容/彈出窗口（腳本暫停）視窗提示內容/運行程式/腳本用戶自定義（描述·存入變數·預設值（可選）·下拉說明）/設置模擬方式/如何使用其他命令？例子 |
| B18 | STRING62124普通/硬體/超級模擬；DIALOG185提醒 | 「硬件模擬」且無提醒 | 「硬體模擬」＋「提醒：硬體模擬僅支援PS2(圓口)鍵盤和滑鼠」 |
| B19 | DIALOG205插件三步驟原文 | 僅清單＋「雙擊插入（內建實作）」 | 第一步選擇插件/第二步選擇插件命令/第三步參數返回值說明＋調用參數/返回值欄＋插入→（參數/返回值實際套入）/如何使用插件命令？例子 |
| B20 | DIALOG1004 | 顏色/圖形命令無說明連結 | 補「如何使用圖形/顏色命令？/例子」藍連結 |
| B21 | 截圖中央分頁高約24px、搜索框寬約285px；STRING62088 | ridge按鈕、搜索框撐滿中央 | 平面分頁（選中白底粗體/未選#e9e9e9）、搜索框固定30字寬 |
| B22 | STRING62148小工具列提示順序＋62215/62216/33073；截圖欄寬約30px | 9鈕含自創複製行/插入標籤/跳到定義 | 重建16鈕：下移/上移/刪除/中斷點/剪下/複製/粘帖/增加注釋/刪除注釋/撤銷/重做/查找/查找並替換/對齊/智能糾錯/跳轉到指定行，提示照原文 |
| B23 | STRING32880/32881 | 註釋只有切換一鈕 | 增加注釋/刪除注釋分開（set_comment） |
| B24 | 截圖量測行號欄約45px底#e9e9e9 | 寬9字、底#f0f0e8 | 寬5字、底#e9e9e9、字#666666（普通/原始一致） |
| B25 | 截圖普通視圖無行首icon、行高約26px、藍字量測#0099ff | 每行插入類別icon、藍#1e9be0 | 去icon、字12pt行距spacing5、鍵盤/滑鼠/延時#0099ff |
| B26 | 截圖右屬性樹列高約22px、標籤欄約132px | 列高24、欄130/130值被截 | 列高22、標籤132固定/值180伸縮、群組底#f0f0f0 |
| B27 | 截圖底部區只在中央+右下方x≈490起、左欄通高 | 底部notebook全寬壓左欄下 | 底部移中央+右欄下方（grid row1 col2-3） |
| B28 | DIALOG182變數查看/調試資訊；STRING61921/61922 | 分頁「調試輸出/變數監視」、欄「變數名稱/值（…）」 | 「調試資訊/變數查看」、欄「變數名/變數取值」 |
| B29 | STRING61892藍字#0000ff紅連結 | 幫助字#0000cc、紅#d40000、sunken框 | #0000ff/#ff0000、平面白底；小技巧文「源碼」照原文 |
| B30 | MENU214查找/查找並替換 | 兩項都開同一「查找/取代」窗、取代用語 | 查找（隱藏替換列）/查找並替換分開；替換為/全部替換/共替換N處 |
| B31 | DIALOG573跳轉到行187×48、Go鈕 | 無固定尺寸、Go寬6 | 300×56、Go寬4、間距對齊 |
| B32 | DIALOG375批註313×142＋annotation.xml九色 | 小單行輸入、色下拉在下 | 500×250：內容多行大欄、右上高亮色塊+下拉、九色色票列點選、對所有腳本有效、清空內容/刪除批註/確定底列 |
| B33 | DIALOG202 VB生成器278×229 | 無固定尺寸、清單9列 | 680×540、清單11列 |
| B34 | MENU447設置界面三項 | 點設置界面直接進設計器 | 選單：使用按鍵精靈製作界面/選擇OCX界面.../沒有設置界面 |
| B35 | STRING32780腳本%s已經修改，要保存嗎？ | 「腳本已修改，是否保存後關閉？」 | 照原文帶腳本描述 |
| B36 | STRING62136腳本檔案(*.Q) | 檔案類型「按鍵精靈腳本/所有檔案」 | 保存/打開改「腳本檔案(*.Q)」 |
| B37 | 截圖表單標籤完整顯示 | 「把按鍵碼存入變數」等標籤截斷、查詢鈕溢出 | 表單標籤寬改中文全寬、查詢欄縮窄 |
| B38 | STRING108普通視圖模板 | For「循環N次」、While「當…時循環」 | 「循環 N 遍」、「如果運算式 (%s) 為真,則循環執行」 |
| B39 | STRING108＋STRING160 | If/ElseIf/IfColor自創格式、近似等於 | 「如果運算式 (%s) 為真,則」「否則如果(%s)為真,則」「如果 (x,y) 的顏色大約等於 #0000FF 則」 |
| B40 | STRING108 | Sub「副程式X開始」、EndSub「副程式結束」、Call「呼叫」、Goto/Rem帶「」 | 「副程式 X」「副程式結束,回到調用處」「調用副程式」「跳轉到標記 X」「標記 X」 |
| B41 | STRING108 | EndScript「停止腳本運行」、VBS「VBS執行塊開始」、UserVar「用戶設置變數」、Import「導入命令庫」 | 「腳本停止運行」「開始/結束VBScript塊」「使用者定義變數」「導入程式檔」 |
| B42 | STRING108＋截圖〈滑鼠〉移動到 (282, 230) | 全形（滑鼠）/（鍵盤）、硬件模擬後綴 | 〈滑鼠〉/〈鍵盤〉、硬體/超級模擬前綴（硬體模擬按/超級模擬左鍵單擊/硬體模擬移動到） |
| B43 | STRING108 | WaitKey「（鍵盤）等待按任意鍵繼續」、SayString「輸入文字」、MessageBox「彈出訊息框」、Beep「蜂鳴一聲」、TracePrint「調試輸出」、PutAttachment「釋放附件」、MouseWheel「（滑鼠）滾輪滾動」 | 「等待按任意鍵」「輸入文本」「彈出窗口」「響一聲」「在調試狀態下向調試視窗輸出」「展開附件」「滑鼠滾輪滾動」 |
| B44 | STRING108＋61942保存到變數%s中 | 賦值「把按鍵碼存入」、無GetLastClick翻譯 | 「等待按任意鍵，保存到變數k中」「檢測上次按鍵…」「檢測上次按滑鼠鍵…」（新增） |
| B45 | STRING108調用插件命令 | 插件友善名稱（無證據） | 「調用插件命令 Window.Find（參數）」 |

未改（無證據/超出範圍）：MENU139/158/214 本已與證據一致未動；MENU473 在 qm_designer.py（非本領域檔案）未動；工具列 icon 圖檔對映（調試/錄製圖）icons_raw 無對映證據未換；底部notebook分頁位置 ttk 主題不支援 tabposition=sw，維持上方。

---

# 工人C清單
# Step11 工人C 稽核清單：命令插入 UI 資料對齊 + 引擎錯誤訊息文字

範圍（依方向更正）：只改 `anjian9_step11/qm_commands.py`、`anjian9_step11/qm_engine.py`；
不改語法邏輯湊數。證據：`evidence/original/QuickMacroPortable/doc/{command.xml,command.ini,syntax.xml}`、
`evidence/original/QuickMacroPortable/plugin/*.ini`、QMScript 插件範例、
`evidence/decompile/main_dialogs.txt` 的 STRING 表。

總計 **256 處**：新增命令庫節點 109、既有節點 desc/插入模板修正 127、引擎使用者可見訊息 20。
節點總數 474 → 583。

## 一、command.xml 樹本身的落差（2 處）

| 項目 | 修正 | 證據 |
|---|---|---|
| While 插入模板 | 原整理漏填 insert（雙擊只能插入命令名），補回完整範本 `i=10 / While i<>0 / i=i-1 / Wend / //當循環條件成立的時候…` | command.xml 節點「基本命令/控制命令/While 如果..則循環」insertinfo |
| File 對像 desc | 補尾隨空格 `File 對像 ` | command.xml 節點「標準VBS命令/對像/File 對像 」desc |

其餘 command.xml 331 個節點路徑/順序/insertinfo 與原整理逐項比對一致（程式比對，僅上述 2 處差異）；
插件子樹不在 command.xml 內（原版「插件命令」節點為空、由 plugin dll 動態產生），見第四節。

## 二、command.ini / syntax.xml 有、命令庫 UI 缺漏的節點（51 處）

名稱依 STRING 108（硬體模擬按鍵/按住/彈起、超級模擬…、否則/否則如果/條件結束/循環結束/響一聲），
插入格式依 command.ini 各命令「格式：」行。

- 鍵盤命令 +6：KeyPressH、KeyDownH、KeyUpH、KeyPressS、KeyDownS、KeyUpS
  （command.ini [KeyPressH] 等 6 節；syntax.xml 關鍵字表）
- 鼠標命令 +20：LeftClickH、RightClickH、MiddleClickH、LeftDoubleClickH、LeftDownH、LeftUpH、
  RightDownH、RightUpH、LeftClickS、RightClickS、MiddleClickS、LeftDoubleClickS、LeftDownS、
  LeftUpS、RightDownS、RightUpS、MoveToH、MoveRH、MoveToS、MoveRS
  （command.ini 對應 20 節；syntax.xml 關鍵字表；STRING 108 名稱）
- 控制命令 +17：Else、ElseIf、Wend、Next、Loop、Until、Case、End If、End Select、End Sub、
  End Function、End Event、Exit Do、Exit For、Exit Sub、Exit Function、Exit Event
  （command.ini [Else]/[ElseIf]/[Wend]/[Next]/[Loop]/[Until]/[Case]/[End If]…[Exit Event] 共 17 節）
- 顏色/圖形命令 +2：FindPicEx 查找含透明色的圖形、ReadMemory 讀取記憶體位址
  （syntax.xml 關鍵字 FindPicEx/ReadMemory；STRING 61933 參數提示；
  範例「全面測試.Q」`Call ReadMemory(&h400000,2,val)`）
- 其他命令 +3：Beep 響一聲（command.ini [Beep]；STRING 108「響一聲」）、
  Plugin 調用插件命令（command.ini [Plugin] 格式 Plugin.{插件名}.{插件函數}）、
  Lib 調用命令庫函數（command.ini [Lib] 格式 Lib.{命令庫名}.{命令庫函數}）
- 標準VBS命令 +3：True 真值、False 假值（command.ini [True]/[False]；STRING 61937 真值/假值）、
  Preserve 保留陣列元素（command.ini [Preserve] 舉例 `ReDim Preserve a(2)`）

註：ReadMemory 節點已補 UI，但引擎尚無此內建命令（實跑回「未定義的函數或命令：ReadMemory」），
屬語法/引擎領域，未在本領域動邏輯，留給主代理決定是否另派。

## 三、既有插入模板參數提示修正（9 處）

| 項目 | 原模板 → 新模板 | 證據 |
|---|---|---|
| SetSimMode（鍵盤/鼠標/其他共 3 節點） | `SetSimMode "模擬方式(0普通\|1硬件\|2超級)"` → desc 帶提示、insert `SetSimMode 0`；原模板把提示當字串插入，執行必報錯 | command.ini [SetSimMode] 數字格式（1硬件/2超級）；範例「超級模擬鍵盤鼠標.Q」`SetSimMode 0/1/2` |
| LogStart | `LogStart 文件名` → `LogStart "日誌文件名"` | command.ini [LogStart] 舉例 `LogStart "C:\a.log"` |
| Randomize | `Randomize 數值` → `Randomize`（原模板把未定義變量當種子） | command.ini [Randomize] 無參數格式；範例「輸出一個隨機數字.Q」裸寫 Randomize |
| MsgBox | `MsgBox(消息字符串)` → `變量名=MsgBox(消息字符串,樣式,標題)` | command.ini [MsgBox] 格式 {文字},{樣式},{標題} 且有回傳值 |
| UBound | `UBound(數組變量)` → `變量名=UBound(數組變量,維數)` | command.ini [UBound]「返回指定數組維數的最大可用下標」 |
| While、File 對像 | 見第一節 | command.xml |

## 四、插件命令 UI 資料（176 處：模板修正 118 + 新增節點 58）

原模板一律 `Call Plugin.X.Y()` 空括號、無參數提示，且有回傳值的方法也用 Call 形式，
與範例用法（`變量名=Plugin.X.Y(...)`）不一致。依 `plugin/*.ini` 中文簽名
（參數名/回傳標記）與 QMScript 插件範例呼叫方式逐項補齊，例如：
`Call Plugin.Color.ColorToRGB()` → `Call Plugin.Color.ColorToRGB("16進制顏色",R,G,B)`（Color.ini）、
`Call Plugin.Window.Find()` → `變量名=Plugin.Window.Find(類名,"標題")`（Window.ini + 範例）。

模板修正分佈（證據檔）：Color 7（Color.ini）、File 23（File.ini）、Sys 11（Sys.ini）、
Window 26（Window.ini）、Bkgnd 11（Bkgnd.ini）、Msg 3（Msg.ini）、Media 3（Media.ini）、
Encrypt 2（Encrypt.ini）、Console 3（Console.ini）、Pic 1（Pic.ini）、Net 2（Net.ini）、
Memory 13（Memory.ini）、Office 3（Office.ini）、Web 9（Web.ini）、GetSysInfo 1（GetSysInfo.ini）。

新增缺漏方法/分類（證據檔）：
- Color +2：FindMutiColorEx、GetPixelColor（Color.ini）
- ColorEx 顏色插件增強版 整組 +7（分類+6 方法：PrintScreen/Free/FindColor/FindMultiColor/FindShape/FindPic；ColorEx.ini）
- File +1：ExistFile（File.ini）；Sys +1：GetDateTime（Sys.ini）
- Window +5：CloseEx、SetClientSize、SetText、SearchEx、GetTextEx（Window.ini）
- Bkgnd +6：MiddleClick、LeftDown、LeftUp、RightDown、RightUp、MoveTo（Bkgnd.ini）
- BkgndColor 後台取色找色 整組 +5（分類+4 方法；BkgndColor.ini；syntax.xml 關鍵字 BkgndColor）
- Memory +2：ReadBinary、FindBinary（Memory.ini）
- Web +23：Save、Back、Forward、Refresh、TabNew、TabGoto、TabClose、ScrollTo、GetURL、
  HtmlCheck、HtmlSelect、HtmlExists、RunJS、MoveTo、LeftDown、LeftUp、LeftDoubleClick、
  KeyDown、KeyUp、GetHwnd、SendString、GetDialogContent、GetTitle（Web.ini）
- GetSysInfo +6：GetScreenResolutionX/Y、GetColorDep、GetTime、GetDateTime、GetHDDSerialNumber（GetSysInfo.ini）

未加：範例「VB插件測試.Q」的 Plugin.QMVBPlugin.Test1/2/3 為使用者自製 VB 插件範例，非內建插件，不入命令庫。

## 五、引擎錯誤訊息文字對 STRING 表（20 處，qm_engine.py）

| 修正 | 證據 |
|---|---|
| 參數不足訊息去掉內部檔名「（command.ini 格式）」，並附原版參數提示：`FindColor 需要 7 個參數\n\n調用參數和類型：\nFindColor:在螢幕區域裡查找顏色(…)`（RunApp/GetCursorPos/GetPixelColor/FindColor/FindCenterColor/FindColorEx/ReadMemory/FindPic/FindPicEx/GetCursorShape 共 10 條提示逐字抄錄） | STRING 61933 參數提示表；STRING 61985「調用參數和類型：」 |
| Goto 找不到標籤 → 找不到標記（2 處） | STRING 108「標記/跳轉到標記」；command.ini [Rem]/[Goto] |
| Gosub 找不到子程序或標籤 → 找不到副程式或標記（3 處）；BeginThread 找不到子程序 → 副程式（1 處） | STRING 108「副程式/調用副程式」 |
| 對象 → 物件（For Each/賦值/With 共 3 處） | STRING 62316「物件」 |
| 多行註釋 → 多行注釋 | STRING 32880「增加注釋」、61947「注釋內容」 |
| Exit 後應接 Sub/Function/For/Do → 補 /Event | command.ini [Exit] 列 Do/For/Sub/Function/Event |
| 預期 End Sub/Function → 補 /Event | command.ini [End Event] |
| SetSimMode 訊息去掉「（command.ini）」，補對照「0普通/1硬件/2超級」 | command.ini [SetSimMode] |
| 內部模組/實作名不外露：`插件模組 qm_plugins 不存在`→`插件模組不存在`、`PNG 找圖需要 qm_plugins 模組`→`需要圖像插件模組`、`SendKeys 需要 backend`→`需要鍵盤滑鼠裝置`、`沒有 backend，無法執行…`→`尚未連接鍵盤滑鼠螢幕裝置，無法執行此命令`、`此環境無 pywin32/COM`→`此環境無 COM 元件`（5 處） | STRING 108 鍵盤/滑鼠用語；使用者可見文字不應含內部檔名 |

未改：QMError 行號格式「第 %d 行：」與 STRING 61920「%s第%d行：%s」空格/檔名前綴不同，
但 test_engine.py 明確斷言「第 1 行」子字串，且 QMError 無檔名欄位，保留現行格式（記錄於此）。

## 驗證

- `python3 -m py_compile qm_engine.py qm_commands.py` 通過。
- `python3 test_engine.py`：**PASS 287 / FAIL 0 / SKIP 0**（與改前基線相同，不退步）。
- 插入模板語法檢查（check_syntax 掃全部葉節點）：新增插件/基本模板皆可解析；
  僅控制關鍵字片段（ElseIf/Until/End If 等 7 個）單獨不成句（屬片段插入，預期），
  另有 18 個原 command.xml 逐字模板（如 `Left(字符串,要返回字符數)` 裸呼叫）改前即不可解析，未動。
- 錯誤訊息實跑（Mock backend）：FindColor 參數不足附 STRING 61933 提示、Goto 找不到標記、
  SetSimMode 對照文字、Exit 補 Event、多行注釋，皆如上表輸出。

---

# 工人D清單
# Step11 稽核 D：插件命令 UI 顯示資料（qm_plugins.py）

範圍：只改 `anjian9_step11/qm_plugins.py`（未改插件邏輯湊數；邏輯僅錯誤/降級提示文字）。
證據：`evidence/original/QuickMacroPortable/plugin/*.ini`（17 插件，左值 GBK 簡體簽名、右值 Big5 繁體顯示文字）、
`doc/command.xml`「插件命令」節點（無子節點，原版動態由插件 ini 載入，故面板資料以 ini 為準）、
`plugin/*.dll` 方法名字串（靜態檢視，未執行）、`QMScript/插件命令/*.Q` 範例用法。
對照現況：編輯器面板資料在 qm_commands.py COMMAND_TREE（非本工人可改檔），方法只有英文名、
插入為 `Call Plugin.X.Y()` 空括號，且缺分類/方法（見下）。本次在 qm_plugins.py 建立權威顯示資料
`PLUGIN_UI`（17 分類、182 方法：中文名/參數/回傳/說明模板 $1..$n/插入格式）與
`plugin_ui_categories()`、`plugin_ui_methods()`、`plugin_ui_commands()`（回傳面板同型
[(顯示,插入)]）、`plugin_display_name()`；面板接線需改 qm_editor/qm_commands，待整合工人處理，
**未宣稱面板已更新**。

## 分類核對（17 項，證據=各 ini 首行分類名）
Color 顏色插件(Color.ini,8)／ColorEx 顏色插件增強版(ColorEx.ini,6)／File 文件插件(File.ini,24)／
Sys 系統插件(Sys.ini,12)／Window 窗口插件(Window.ini,31)／Bkgnd 後台插件(Bkgnd.ini,17)／
BkgndColor 後台取色找色(兼容老版本，不推薦使用)(BkgndColor.ini,4)／Msg 信息提示插件(Msg.ini,4)／
Media 多媒體插件(Media.ini,4)／Encrypt 加解密插件(Encrypt.ini,2)／Console 控制台插件(Console.ini,5)／
Pic 圖像插件(Pic.ini,1)／Net 網絡插件(Net.ini,3)／Memory 內存/進程插件(Memory.ini,15)／
Office 辦公文檔插件(Office.ini,4)／Web 網頁插件(Web.ini,35)／
GetSysInfo 獲取系統信息(兼容老版本，不推薦使用)(GetSysInfo.ini,7)。合計 182 方法。

## 修正清單（40 項）
1. 新增 ColorEx 分類與 6 方法顯示（面板原缺此分類）：PrintScreen 屏幕範圍截圖[圖片下標]、Free 釋放屏幕截圖信息、FindColor/FindMultiColor/FindShape/FindPic（ColorEx.ini）。
2. 新增 BkgndColor 分類與 4 方法（面板原缺）：GetPixelColor 後台取色、FindColor 後台找色、FindCenterColor 從中間開始後台找色、FindColorEx 後台模糊找色，含「兼容老版本，不推薦使用」註記（BkgndColor.ini）。
3. Memory 分類名「內存插件」→「內存/進程插件」（Memory.ini 首行）。
4. GetSysInfo 分類名「系統信息插件」→「獲取系統信息(兼容老版本，不推薦使用)」，方法由 1 補至 7：GetOSType[返回0:Win98,1:WinNT/2000/XP]、GetScreenResolutionX/Y、GetColorDep、GetTime、GetDateTime、GetHDDSerialNumber（GetSysInfo.ini）。
5. Color 刪除不存在的 RGBToColor 顯示項（Color.dll 無此方法字串；合併 RGB 為 GetRGB，Color.ini「把紅綠藍份量轉化為顏色RGB值」），補 GetPixelColor 得到指定點顏色(屏幕X坐標,屏幕Y坐標,模式) 與 FindMutiColorEx 帶查找方向版（Color.ini）。
6. Color.ColorToRGB/ColorToHSL 插入格式依說明模板補 ByRef 參數 (16進制顏色,R,G,B)/(16進制顏色,H,S,L) 並用 Call（Color.ini 說明 $2,$3,$4；範例 顏色Color插件.Q）。
7. File 補 ExistFile 判斷文件是否存在[真假]（File.ini、File.dll 字串；與 IsFileExit 判斷一個文件是否存在並列，兩拼字皆原版）。
8. File.SetAttrib 參數「讀/寫」→「讀/寫/顯示/隱藏」（File.ini 末段新版簽名，舊段僅讀/寫）。
9. File.WriteLine 參數顯示「文件句柄,寫入內容」（File.ini 繁體右值；範例 WriteLine(fileHandle,Text)），非目標文件路徑。
10. File.GetFileLength 中文名照 ini「得到文本內容長度[內容長度]」、說明模板「得到文件$1的大小」並列保留 ini 名實不符原樣，不自行改名（File.ini）。
11. Sys 補 GetDateTime 得到當前系統日期和時間[日期時間]（Sys.ini；面板原缺）。
12. Sys.GetScDep 顯示改「獲得屏幕色深度[顏色質量]」無參數（Sys.ini 括號為回傳說明；範例 GetScDep()）。
13. Sys.SetCLB/GetDir 依說明模板補插入參數 (文字)/(模式)，GetDir 回傳標註 [系統System32/Windows/臨時Temp/當前路徑]（Sys.ini）。
14. Sys.ExitOS 顯示與錯誤提示補模式對映「0註銷、1關機、2重啟」，註解由「推定」更正為 ini 證據（Sys.ini「系統關機(0註銷、1關機、2重啟)」）。
15. Window 補 5 方法顯示：CloseEx 關閉窗口、SetClientSize 改變窗口客戶區大小、SetText 改變窗口標題、SearchEx 遍歷(窗口類名,窗口標題,查找方式)、GetTextEx 得到窗口信息[類型0:標題信息,類型1:文本信息]（Window.ini）。
16. Window.Close 中文名「退出窗口」、CloseEx「關閉窗口／完全關閉窗口」：ini 有退出/關閉/完全關閉三條、DLL 僅 Close/CloseEx 兩方法，依 ini 順序與 DLL 方法表順序對映（推定，已標明）（Window.ini、Window.dll 字串）。
17. Window.IsWindow 回傳標註 [不存在0,存在1]、GetClientRect/GetWindowRect 客戶區大小/邊框大小（含標題欄高度）照 ini（Window.ini）。
18. Bkgnd 補 6 方法顯示：MiddleClick 鼠標中鍵單擊、LeftDown/LeftUp/RightDown/RightUp、MoveTo 鼠標移動到（Bkgnd.ini；面板原僅 11 方法）。
19. Bkgnd.FindColorEx 中文名「模糊找色」參數序 (…,16進制顏色值,查找類型,顏色相似度) 照 ini，不與 ColorEx.FindColor 的 (…,相似度,查找方式) 混淆（Bkgnd.ini vs ColorEx.ini）。
20. Msg.SendSMS 顯示回傳 [返回1:成功,0:失敗]、說明「使用飛信帳號$1，密碼$2」；降級錯誤訊息同步補此證據文字（Msg.ini）。
21. Media.Play 參數顯示「音樂<wav,mp3,mid>路徑」、Beep 說明「持續時間$2毫秒」、Vol「設置系統音量」（Media.ini）；降級提示同步中文名。
22. Encrypt 方法顯示 Md5String/Md5File（範例拼字）中文名 MD5加密字符串/文件[MD5值]（Encrypt.ini、加解密Encrypt插件.Q）；Md5File 錯誤訊息「找不到檔案」→「找不到文件」。
23. Console.WriteLine 依說明模板補插入參數 (字符串)，Open/Close 顯示「打開/關閉控制台窗口」（Console.ini）。
24. Pic.PrintScreen 參數顯示含「保存文件路徑[支持jpg和bmp]」、插入格式去掉括註；JPG 降級提示同步「支持jpg和bmp」措辭（Pic.ini）。
25. Net.DialUp/IsOnline 回傳標註 [失敗返回(False),成功返回(True)]/[斷線返回(False),否則返回(True)]，插入用 返回值=；DialUp/HangUp 降級錯誤同步中文名與 False/True 證據（Net.ini）。
26. Memory 補 ReadBinary/FindBinary 顯示（含 FindBinary 7 參數「改值要大於等於1」）（Memory.ini；面板原缺）。
27. Memory 優先級顯示 GetProcessLive[優先級1-6]/SetProcessLive(窗口句柄,進程等級1-6)（Memory.ini）；非 Windows 降級錯誤帶中文顯示名。
28. Office 參數顯示照 ini「工作表頁,行,列」（非工作表/列/欄），CloseXls 插入 `Call Plugin.Office.CloseXls()`（Office.ini）；CSV 降級提示改「工作表頁」措辭。
29. Web 方法由面板 12 補至 ini 全 35：Back/Forward/Refresh/TabNew/TabGoto/TabClose/ScrollTo/GetURL/HtmlCheck/HtmlSelect/HtmlExists/RunJS/MoveTo/LeftDown/LeftUp/LeftDoubleClick/KeyDown/KeyUp/GetHwnd/SendString/GetDialogContent/GetTitle 等（Web.ini）。
30. Web.HtmlInput/HtmlCheck/HtmlSelect 插入參數修正為 (值,網頁元素特徵串)：ini 簽名僅列特徵碼，但說明模板 $1=值、$2=特徵串且範例 HtmlInput(txt,"tag:input&name:wd") 為 2 參數（Web.ini、WQM 範例）。
31. Web.Refresh [0表示正常刷新，1表示強制刷新] 為參數取值說明非回傳，插入用 Call 不用 返回值=（Web.ini）。
32. Web.Tips 中文名「WQM氣泡」、Bind「獲取進程PID[進程PID]／綁定$1進程」、Save 回傳 [0下載失敗，1下載成功] 照 ini（Web.ini）；WQM 降級錯誤帶中文顯示名，Bind 降級提示改「獲取進程PID／進程名」。
33. 全方法插入格式由空括號 `Call Plugin.X.Y()` 改為帶 ini 參數名完整格式，有回傳者 `返回值=Plugin.X.Y(參數)`、無回傳/ByRef 者 `Call …`（command.xml insertinfo 慣例「返回值：…=函數(參數)」＋各 ini 回傳標註）。
34. 全方法顯示文字由純英文名改為「插件.方法 中文名」（如 Bkgnd.LeftClick 鼠標左鍵單擊），中文名/參數/回傳/說明模板逐項照 ini 繁體右值（含窗口/文件/屏幕/鼠標/坐標/剪切板等原版用字）（各 plugin/*.ini）。
35. 未知插件錯誤訊息補齊官方 17 插件中文分類清單（原僅列 14 且無中文名）（17 個 ini 分類名）。
36. 未知方法錯誤訊息 14 處統一帶中文分類名（如「Color（顏色插件）插件沒有方法…」），ColorEx/BkgndColor/GetSysInfo 共用 handler 時改標實際插件名（各 ini 分類名）。
37. File 文件句柄錯誤訊息「檔案代碼」→「文件句柄」（File.ini「關閉（$1）文件句柄」）；SelectFile/SelectDirectory 降級提示帶「彈出選擇文件/文件夾的對話框」中文名（File.ini）。
38. Sys.GetHDDSN 降級提示帶「得到硬盤序列號」；GetDir 代碼註解更正證據：0=當前路徑（全面測試.Q）、1/2/4 依 Sys.ini 列序推定、3=桌面標明無 ini 證據（Sys.ini）。
39. 模組 docstring 補 PLUGIN_UI 顯示資料來源說明（plugin/*.ini 逐項核對、供編輯器面板）。
40. BkgndColor/GetSysInfo 說明模板：ini 無 $ 模板（僅英文說明/簽名），BkgndColor 借 Bkgnd.ini 同功能模板、GetSysInfo 以簽名名為說明，已在此標明非 ini 原文模板（BkgndColor.ini、GetSysInfo.ini）。

## 驗證
- `python3 -m py_compile qm_plugins.py` 通過。
- PLUGIN_UI：17 分類、182 方法；每方法英文名皆存在於 qm_plugins 分派字串（靜態核對無缺）。
- `python3 test_engine.py` 實跑：PASS 287 / FAIL 0 / SKIP 0（不退步）。
- 未驗證：編輯器面板尚未接線 PLUGIN_UI（qm_editor/qm_commands 非本工人範圍）；Window Close/CloseEx 對映為推定；原版 exe/DLL 未執行，方法名證據為 DLL 字串＋範例。

## 附表：PLUGIN_UI 全方法（182 項，證據=ini 檔）

| 插件 | 方法 | 中文名 | 插入格式 | 證據 |
|---|---|---|---|---|
| Color | ColorToRGB | 把顏色RGB值轉化為紅綠藍份量 | `Call Plugin.Color.ColorToRGB(16進制顏色,R,G,B)` | Color.ini |
| Color | GetRGB | 把紅綠藍份量轉化為顏色RGB值 | `返回值=Plugin.Color.GetRGB(R<10進制>,G<10進制>,B<10進制>)` | Color.ini |
| Color | ColorToHSL | 把顏色RGB值轉化為色調、飽和度、亮度 | `Call Plugin.Color.ColorToHSL(16進制顏色,H,S,L)` | Color.ini |
| Color | CountColor | 區域搜索顏色數量 | `返回值=Plugin.Color.CountColor(左,上,右,下,16進制顏色值,相似度)` | Color.ini |
| Color | FindMutiColor | 區域多點找色 | `返回值=Plugin.Color.FindMutiColor(屏幕左上角X坐標,屏幕左上角Y坐標,屏幕右下角X坐標,屏幕右下角Y坐標,起點16進制顏色值,多點特徵串,相似度)` | Color.ini |
| Color | FindShape | 區域多點找形狀 | `返回值=Plugin.Color.FindShape(屏幕左上角X坐標,屏幕左上角Y坐標,屏幕右下角X坐標,屏幕右下角Y坐標,形狀特徵串,相似度)` | Color.ini |
| Color | FindMutiColorEx | 區域多點找色 | `返回值=Plugin.Color.FindMutiColorEx(屏幕左上角X坐標,屏幕左上角Y坐標,屏幕右下角X坐標,屏幕右下角Y坐標,起點16進制顏色值,多點特徵串,相似度,查找方向)` | Color.ini |
| Color | GetPixelColor | 得到指定點顏色 | `Call Plugin.Color.GetPixelColor(屏幕X坐標,屏幕Y坐標,模式)` | Color.ini |
| ColorEx | PrintScreen | 屏幕範圍截圖 | `返回值=Plugin.ColorEx.PrintScreen(屏幕左上角X坐標,屏幕左上角Y坐標,屏幕右下角X坐標,屏幕右下角Y坐標)` | ColorEx.ini |
| ColorEx | Free | 釋放屏幕截圖信息 | `Call Plugin.ColorEx.Free()` | ColorEx.ini |
| ColorEx | FindColor | 區域找色 | `返回值=Plugin.ColorEx.FindColor(左上角X坐標,左上角Y坐標,右下角X坐標,右下角Y坐標,16進制顏色值,相似度,查找方式)` | ColorEx.ini |
| ColorEx | FindMultiColor | 區域多點找色 | `返回值=Plugin.ColorEx.FindMultiColor(屏幕左上角X坐標,屏幕左上角Y坐標,屏幕右下角X坐標,屏幕右下角Y坐標,起點16進制顏色值,多點特徵串,相似度,查找方式)` | ColorEx.ini |
| ColorEx | FindShape | 區域多點找形狀 | `返回值=Plugin.ColorEx.FindShape(屏幕左上角X坐標,屏幕左上角Y坐標,屏幕右下角X坐標,屏幕右下角Y坐標,形狀特徵串,相似度,查找方式)` | ColorEx.ini |
| ColorEx | FindPic | 區域查找圖片 | `返回值=Plugin.ColorEx.FindPic(屏幕左上角X坐標,屏幕左上角Y坐標,屏幕右下角X坐標,屏幕右下角Y坐標,圖片路徑,相似度,查找方式)` | ColorEx.ini |
| File | WriteINI | 向配置文件裡寫一個鍵值 | `Call Plugin.File.WriteINI(小節名,鍵名,寫入內容,INI文件路徑)` | File.ini |
| File | ReadINI | 從配置文件裡讀一個鍵值 | `返回值=Plugin.File.ReadINI(小節名,鍵名,INI文件路徑)` | File.ini |
| File | CopyFile | 拷貝文件 | `Call Plugin.File.CopyFile(目標文件,存放路徑)` | File.ini |
| File | IsFileExit | 判斷一個文件是否存在 | `返回值=Plugin.File.IsFileExit(目標文件)` | File.ini |
| File | DeleteFile | 刪除文件 | `Call Plugin.File.DeleteFile(目標文件)` | File.ini |
| File | MoveFile | 移動文件 | `Call Plugin.File.MoveFile(目標文件,存放路徑)` | File.ini |
| File | CreateFolder | 建立文件夾 | `Call Plugin.File.CreateFolder(創建文件夾路徑)` | File.ini |
| File | DeleteFolder | 刪除文件夾 | `Call Plugin.File.DeleteFolder(目標文件)` | File.ini |
| File | ReNameFile | 重命名文件 | `Call Plugin.File.ReNameFile(源文件,目標文件)` | File.ini |
| File | SetAttrib | 設置文件屬性 | `Call Plugin.File.SetAttrib(目標文件,讀/寫/顯示/隱藏)` | File.ini |
| File | SetDate | 設置文件日期和時間 | `Call Plugin.File.SetDate(目標文件,日期和時間)` | File.ini |
| File | GetFileLength | 得到文本內容長度 | `返回值=Plugin.File.GetFileLength(文本內容)` | File.ini |
| File | SelectFile | 彈出選擇文件的對話框,並得到用戶選擇的文件 | `返回值=Plugin.File.SelectFile()` | File.ini |
| File | SelectDirectory | 彈出選擇文件夾的對話框,並得到用戶選擇的文件夾 | `返回值=Plugin.File.SelectDirectory()` | File.ini |
| File | SeekFile | 設置文件的當前讀寫位置 | `Call Plugin.File.SeekFile(文件句柄,讀寫位置)` | File.ini |
| File | ReadLine | 從文件當前的讀寫位置讀一行內容 | `Call Plugin.File.ReadLine(文件句柄)` | File.ini |
| File | WriteLine | 寫文本內容 | `Call Plugin.File.WriteLine(文件句柄,寫入內容)` | File.ini |
| File | ReadFileEx | 讀文本內容 | `返回值=Plugin.File.ReadFileEx(目標文件路徑)` | File.ini |
| File | WriteFileEx | 寫文本內容 | `Call Plugin.File.WriteFileEx(目標文件路徑,寫入內容)` | File.ini |
| File | ReadFile | 從文件當前的讀寫位置讀取一定長度的內容 | `Call Plugin.File.ReadFile(文件句柄,讀取長度)` | File.ini |
| File | WriteFile | 往文件當前讀寫位置寫入一個字符串 | `Call Plugin.File.WriteFile(文件句柄,寫入內容)` | File.ini |
| File | ExistFile | 判斷文件是否存在 | `返回值=Plugin.File.ExistFile(目標文件)` | File.ini |
| File | OpenFile | 打開一個文件，以備讀寫使用 | `Call Plugin.File.OpenFile(文件全路徑)` | File.ini |
| File | CloseFile | 關閉一個已經打開的文件 | `Call Plugin.File.CloseFile(文件句柄)` | File.ini |
| Sys | GetScRX | 得到屏幕分辨率寬度 | `返回值=Plugin.Sys.GetScRX()` | Sys.ini |
| Sys | GetScRY | 得到屏幕分辨率高度 | `返回值=Plugin.Sys.GetScRY()` | Sys.ini |
| Sys | GetScDep | 獲得屏幕色深度 | `返回值=Plugin.Sys.GetScDep()` | Sys.ini |
| Sys | SetSc | 設置屏幕 | `Call Plugin.Sys.SetSc(寬,高,色深)` | Sys.ini |
| Sys | GetTime | 精準地計算時間差 | `返回值=Plugin.Sys.GetTime()` | Sys.ini |
| Sys | GetDateTime | 得到當前系統日期和時間 | `返回值=Plugin.Sys.GetDateTime()` | Sys.ini |
| Sys | GetHDDSN | 得到硬盤序列號 | `Call Plugin.Sys.GetHDDSN()` | Sys.ini |
| Sys | ExitOS | 系統關機 | `Call Plugin.Sys.ExitOS(0註銷、1關機、2重啟)` | Sys.ini |
| Sys | SetCLB | 設置剪切板內容 | `Call Plugin.Sys.SetCLB(文字)` | Sys.ini |
| Sys | GetCLB | 得到剪切板內容 | `Call Plugin.Sys.GetCLB()` | Sys.ini |
| Sys | GetDir | 得到路徑 | `返回值=Plugin.Sys.GetDir(模式)` | Sys.ini |
| Sys | GetOSType | 得到操作系統類型 | `Call Plugin.Sys.GetOSType()` | Sys.ini |
| Window | Find | 查找窗口句柄 | `返回值=Plugin.Window.Find(類名,標題)` | Window.ini |
| Window | FindEx | 查找窗口句柄 | `返回值=Plugin.Window.FindEx(父窗口,子窗口,子窗口類名,子窗口標題)` | Window.ini |
| Window | Search | 遍歷符合窗口標題保存到數組裡 | `返回值=Plugin.Window.Search(模糊搜索窗口標題)` | Window.ini |
| Window | Foreground | 得到當前窗口句柄 | `返回值=Plugin.Window.Foreground()` | Window.ini |
| Window | MousePoint | 得到鼠標指向的窗口句柄 | `返回值=Plugin.Window.MousePoint()` | Window.ini |
| Window | Active | 激活窗口 | `Call Plugin.Window.Active(窗口句柄)` | Window.ini |
| Window | Close | 退出窗口 | `Call Plugin.Window.Close(窗口句柄)` | Window.ini |
| Window | CloseEx | 關閉窗口 | `Call Plugin.Window.CloseEx(窗口句柄)` | Window.ini |
| Window | Max | 最大化窗口 | `Call Plugin.Window.Max(窗口句柄)` | Window.ini |
| Window | Min | 最小化窗口 | `Call Plugin.Window.Min(窗口句柄)` | Window.ini |
| Window | Restore | 還原窗口 | `Call Plugin.Window.Restore(窗口句柄)` | Window.ini |
| Window | Hide | 隱藏窗口 | `Call Plugin.Window.Hide(窗口句柄)` | Window.ini |
| Window | Show | 顯示窗口 | `Call Plugin.Window.Show(窗口句柄)` | Window.ini |
| Window | Move | 移動窗口 | `Call Plugin.Window.Move(窗口句柄,X坐標,Y坐標)` | Window.ini |
| Window | Top | 把窗口總放在最前面 | `Call Plugin.Window.Top(窗口句柄,置頂/取消)` | Window.ini |
| Window | Size | 改變窗口大小 | `Call Plugin.Window.Size(窗口句柄,寬,高)` | Window.ini |
| Window | GetText | 得到窗口標題 | `返回值=Plugin.Window.GetText(窗口句柄)` | Window.ini |
| Window | GetClass | 得到窗口類名 | `返回值=Plugin.Window.GetClass(窗口句柄)` | Window.ini |
| Window | IsWindow | 判斷窗口是否存在 | `返回值=Plugin.Window.IsWindow(窗口句柄)` | Window.ini |
| Window | GetExePath | 得到窗口程序路徑 | `返回值=Plugin.Window.GetExePath(窗口句柄)` | Window.ini |
| Window | GetClientRect | 得到窗口客戶區大小 | `返回值=Plugin.Window.GetClientRect(窗口句柄)` | Window.ini |
| Window | GetWindowRect | 得到窗口邊框大小 | `返回值=Plugin.Window.GetWindowRect(窗口句柄)` | Window.ini |
| Window | GetKeyFocusWnd | 得到當前可以發送按鍵消息的窗口 | `返回值=Plugin.Window.GetKeyFocusWnd()` | Window.ini |
| Window | SendString | 發送文本消息 | `Call Plugin.Window.SendString(窗口句柄,字符串)` | Window.ini |
| Window | SendKeyPress | 模擬按鍵 | `Call Plugin.Window.SendKeyPress(窗口句柄,按鍵碼)` | Window.ini |
| Window | SendKeyDown | 模擬按下 | `Call Plugin.Window.SendKeyDown(窗口句柄,按鍵碼)` | Window.ini |
| Window | SendKeyUp | 模擬彈起 | `Call Plugin.Window.SendKeyUp(窗口句柄,按鍵碼)` | Window.ini |
| Window | SetClientSize | 改變窗口客戶區大小 | `Call Plugin.Window.SetClientSize(窗口句柄,寬,高)` | Window.ini |
| Window | SetText | 改變窗口標題 | `Call Plugin.Window.SetText(窗口句柄,字符串)` | Window.ini |
| Window | SearchEx | 遍歷符合窗口標題保存到數組裡 | `返回值=Plugin.Window.SearchEx(窗口類名,窗口標題,查找方式)` | Window.ini |
| Window | GetTextEx | 得到窗口信息 | `返回值=Plugin.Window.GetTextEx(窗口句柄,類型)` | Window.ini |
| Bkgnd | KeyPress | 模擬按鍵 | `Call Plugin.Bkgnd.KeyPress(窗口句柄,按鍵碼)` | Bkgnd.ini |
| Bkgnd | KeyDown | 模擬按下 | `Call Plugin.Bkgnd.KeyDown(窗口句柄,按鍵碼)` | Bkgnd.ini |
| Bkgnd | KeyUp | 模擬彈起 | `Call Plugin.Bkgnd.KeyUp(窗口句柄,按鍵碼)` | Bkgnd.ini |
| Bkgnd | LeftClick | 鼠標左鍵單擊 | `Call Plugin.Bkgnd.LeftClick(窗口句柄,X坐標,Y坐標)` | Bkgnd.ini |
| Bkgnd | RightClick | 鼠標右鍵單擊 | `Call Plugin.Bkgnd.RightClick(窗口句柄,X坐標,Y坐標)` | Bkgnd.ini |
| Bkgnd | MiddleClick | 鼠標中鍵單擊 | `Call Plugin.Bkgnd.MiddleClick(窗口句柄,X坐標,Y坐標)` | Bkgnd.ini |
| Bkgnd | LeftDoubleClick | 鼠標左鍵雙擊 | `Call Plugin.Bkgnd.LeftDoubleClick(窗口句柄,X坐標,Y坐標)` | Bkgnd.ini |
| Bkgnd | LeftDown | 鼠標左鍵按下 | `Call Plugin.Bkgnd.LeftDown(窗口句柄,X坐標,Y坐標)` | Bkgnd.ini |
| Bkgnd | LeftUp | 鼠標左鍵彈起 | `Call Plugin.Bkgnd.LeftUp(窗口句柄,X坐標,Y坐標)` | Bkgnd.ini |
| Bkgnd | RightDown | 鼠標右鍵按下 | `Call Plugin.Bkgnd.RightDown(窗口句柄,X坐標,Y坐標)` | Bkgnd.ini |
| Bkgnd | RightUp | 鼠標右鍵彈起 | `Call Plugin.Bkgnd.RightUp(窗口句柄,X坐標,Y坐標)` | Bkgnd.ini |
| Bkgnd | MoveTo | 鼠標移動到 | `Call Plugin.Bkgnd.MoveTo(窗口句柄,X坐標,Y坐標)` | Bkgnd.ini |
| Bkgnd | GetPixelColor | 得到指定點顏色 | `返回值=Plugin.Bkgnd.GetPixelColor(窗口句柄,X坐標,Y坐標)` | Bkgnd.ini |
| Bkgnd | FindColor | 區域找色 | `返回值=Plugin.Bkgnd.FindColor(窗口句柄,左上角X坐標,左上角Y坐標,右下角X坐標,右下角Y坐標,16進制顏色值)` | Bkgnd.ini |
| Bkgnd | FindColorEx | 模糊找色 | `返回值=Plugin.Bkgnd.FindColorEx(窗口句柄,左上角X坐標,左上角Y坐標,右下角X坐標,右下角Y坐標,16進制顏色值,查找類型,顏色相似度)` | Bkgnd.ini |
| Bkgnd | FindCenterColor | 中心找色 | `返回值=Plugin.Bkgnd.FindCenterColor(窗口句柄,左上角X坐標,左上角Y坐標,區域右下角X坐標,區域右下角Y坐標,16進制顏色值)` | Bkgnd.ini |
| Bkgnd | SendString | 發送文本消息 | `Call Plugin.Bkgnd.SendString(窗口句柄,字符串)` | Bkgnd.ini |
| BkgndColor | GetPixelColor | 後台取色 | `返回值=Plugin.BkgndColor.GetPixelColor(窗口句柄,橫坐標,縱坐標)` | BkgndColor.ini |
| BkgndColor | FindColor | 後台找色 | `返回值=Plugin.BkgndColor.FindColor(窗口句柄,左邊界,上邊界,右邊界,下邊界,顏色)` | BkgndColor.ini |
| BkgndColor | FindCenterColor | 從中間開始後台找色 | `返回值=Plugin.BkgndColor.FindCenterColor(窗口句柄,左邊界,上邊界,右邊界,下邊界,顏色)` | BkgndColor.ini |
| BkgndColor | FindColorEx | 後台模糊找色 | `返回值=Plugin.BkgndColor.FindColorEx(窗口句柄,左邊界,上邊界,右邊界,下邊界,顏色,查找類型,相似度)` | BkgndColor.ini |
| Msg | ShowScrTXT | 顯示屏幕提示文本內容 | `Call Plugin.Msg.ShowScrTXT(左上角X坐標,左上角Y坐標,右下角X坐標,右下角Y坐標,填寫內容,字體<16進制>顏色)` | Msg.ini |
| Msg | HideScrTXT | 隱藏屏幕提示文本內容 | `Call Plugin.Msg.HideScrTXT()` | Msg.ini |
| Msg | SendSMS | 發送短信息 | `返回值=Plugin.Msg.SendSMS(用戶,密碼,接收方,短信內容)` | Msg.ini |
| Msg | Tips | 顯示提示信息 | `Call Plugin.Msg.Tips(信息內容)` | Msg.ini |
| Media | Beep | 蜂鳴器 | `Call Plugin.Media.Beep(音頻頻率,時間)` | Media.ini |
| Media | Play | 播放音頻 | `Call Plugin.Media.Play(音樂<wav,mp3,mid>路徑)` | Media.ini |
| Media | Stop | 停止播放 | `Call Plugin.Media.Stop()` | Media.ini |
| Media | Vol | 設置系統音量 | `Call Plugin.Media.Vol(音量值)` | Media.ini |
| Encrypt | Md5String | MD5加密字符串 | `返回值=Plugin.Encrypt.Md5String(字符串)` | Encrypt.ini |
| Encrypt | Md5File | MD5加密文件 | `返回值=Plugin.Encrypt.Md5File(文件路徑)` | Encrypt.ini |
| Console | Open | 打開控制台窗口 | `Call Plugin.Console.Open()` | Console.ini |
| Console | Close | 關閉控制台窗口 | `Call Plugin.Console.Close()` | Console.ini |
| Console | ReadLine | 讀取一行字符串 | `Call Plugin.Console.ReadLine()` | Console.ini |
| Console | WriteLine | 寫入一行字符串 | `Call Plugin.Console.WriteLine(字符串)` | Console.ini |
| Console | WaitKey | 等待用戶按鍵 | `Call Plugin.Console.WaitKey()` | Console.ini |
| Pic | PrintScreen | 屏幕範圍截圖 | `Call Plugin.Pic.PrintScreen(屏幕左上角X坐標,屏幕左上角Y坐標,屏幕右下角X坐標,屏幕右下角Y坐標,保存文件路徑)` | Pic.ini |
| Net | DialUp | 撥號遠程網絡連接 | `返回值=Plugin.Net.DialUp(網絡連接名字)` | Net.ini |
| Net | HangUp | 斷開遠程網絡連接 | `Call Plugin.Net.HangUp()` | Net.ini |
| Net | IsOnline | 判斷網絡是否斷開[斷線返回 | `Call Plugin.Net.IsOnline(False)` | Net.ini |
| Memory | SetProcessLive | 設置進程優先級 | `Call Plugin.Memory.SetProcessLive(窗口句柄,進程等級1-6)` | Memory.ini |
| Memory | GetProcessLive | 獲得進程優先級 | `返回值=Plugin.Memory.GetProcessLive(窗口句柄)` | Memory.ini |
| Memory | TerminateProc | 終止進程 | `Call Plugin.Memory.TerminateProc(窗口句柄)` | Memory.ini |
| Memory | Read8Bit | 根據地址讀取8位數值 | `Call Plugin.Memory.Read8Bit(窗口句柄,內存地址)` | Memory.ini |
| Memory | Read16Bit | 根據地址讀取16位數值 | `Call Plugin.Memory.Read16Bit(窗口句柄,內存地址)` | Memory.ini |
| Memory | Read32Bit | 根據地址讀取32位數值 | `Call Plugin.Memory.Read32Bit(窗口句柄,內存地址)` | Memory.ini |
| Memory | ReadSingle | 根據地址讀取32位浮點數值 | `Call Plugin.Memory.ReadSingle(窗口句柄,內存地址)` | Memory.ini |
| Memory | ReadDouble | 根據地址讀取64位浮點數值 | `Call Plugin.Memory.ReadDouble(窗口句柄,內存地址)` | Memory.ini |
| Memory | ReadString | 根據地址讀取指定長度的字符串 | `Call Plugin.Memory.ReadString(窗口句柄,內存地址,長度)` | Memory.ini |
| Memory | Find8Bit | 搜索8位數據並返回該數據的地址 | `Call Plugin.Memory.Find8Bit(窗口句柄,匹配值,起始地址,終止地址,移動步長)` | Memory.ini |
| Memory | Find16Bit | 搜索16位數據並返回該數據的地址 | `Call Plugin.Memory.Find16Bit(窗口句柄,匹配值,起始地址,終止地址,移動步長)` | Memory.ini |
| Memory | Find32Bit | 搜索32位數據並返回該數據的地址 | `Call Plugin.Memory.Find32Bit(窗口句柄,匹配值,起始地址,終止地址,移動步長)` | Memory.ini |
| Memory | FindString | 搜索字符串數據並返回該數據的地址 | `Call Plugin.Memory.FindString(窗口句柄,匹配值,起始地址,終止地址,移動步長)` | Memory.ini |
| Memory | ReadBinary | 根據地址讀取指定長度的二進制數據 | `Call Plugin.Memory.ReadBinary(窗口句柄,內存地址,讀取長度)` | Memory.ini |
| Memory | FindBinary | 搜索二進制數據並返回該數據的地址,字符串比較 | `Call Plugin.Memory.FindBinary(窗口句柄,搜索二進制數據,匹配二進制的長度,起始地址,中止地址,移動步長,改值要大於等於1)` | Memory.ini |
| Office | OpenXls | 打開Excel文檔 | `Call Plugin.Office.OpenXls(文件路徑)` | Office.ini |
| Office | ReadXls | 讀取Excel文檔單元格 | `返回值=Plugin.Office.ReadXls(工作表頁,行,列)` | Office.ini |
| Office | WriteXls | 寫入Excel文檔單元格 | `Call Plugin.Office.WriteXls(工作表頁,行,列,寫入內容)` | Office.ini |
| Office | CloseXls | 關閉Excel文檔 | `Call Plugin.Office.CloseXls()` | Office.ini |
| Web | Bind | 獲取進程PID | `返回值=Plugin.Web.Bind(進程名)` | Web.ini |
| Web | SetSize | 設置瀏覽窗口的大小 | `Call Plugin.Web.SetSize(寬度,高度)` | Web.ini |
| Web | Tips | WQM氣泡 | `Call Plugin.Web.Tips(字符串)` | Web.ini |
| Web | Save | 將指定網址網頁保存為文件 | `返回值=Plugin.Web.Save(網址,文件名)` | Web.ini |
| Web | Go | 打開地址 | `Call Plugin.Web.Go(URL地址)` | Web.ini |
| Web | Back | 後退操作 | `Call Plugin.Web.Back()` | Web.ini |
| Web | Forward | 前進操作 | `Call Plugin.Web.Forward()` | Web.ini |
| Web | Refresh | 刷新當前頁面 | `Call Plugin.Web.Refresh(正常刷新/強制刷新)` | Web.ini |
| Web | TabNew | 創建一個新的標籤 | `Call Plugin.Web.TabNew()` | Web.ini |
| Web | TabGoto | 跳轉到某個標籤 | `Call Plugin.Web.TabGoto(標籤序號)` | Web.ini |
| Web | TabClose | 關閉當前標籤頁 | `Call Plugin.Web.TabClose()` | Web.ini |
| Web | ScrollTo | 將頁面滾動條滾動至指定位置 | `Call Plugin.Web.ScrollTo(X坐標,Y坐標)` | Web.ini |
| Web | ClearHistory | 清除IE歷史記錄 | `Call Plugin.Web.ClearHistory()` | Web.ini |
| Web | ClearTemp | 清除IE臨時文件 | `Call Plugin.Web.ClearTemp()` | Web.ini |
| Web | ClearCookie | 清除IE的Cookie | `Call Plugin.Web.ClearCookie()` | Web.ini |
| Web | GetURL | 獲得當前標籤的網址 | `返回值=Plugin.Web.GetURL()` | Web.ini |
| Web | HtmlClick | 調用瀏覽器中的Click功能 | `Call Plugin.Web.HtmlClick(網頁元素特徵碼)` | Web.ini |
| Web | HtmlInput | 調用瀏覽器中的Enter功能 | `Call Plugin.Web.HtmlInput(值,網頁元素特徵串)` | Web.ini |
| Web | HtmlCheck | 調用瀏覽器中的Check功能 | `Call Plugin.Web.HtmlCheck(值,網頁元素特徵串)` | Web.ini |
| Web | HtmlSelect | 調用瀏覽器中的Select功能 | `Call Plugin.Web.HtmlSelect(值,網頁元素特徵串)` | Web.ini |
| Web | HtmlGet | 獲取網頁元素文本信息 | `返回值=Plugin.Web.HtmlGet(類型,網頁元素特徵串)` | Web.ini |
| Web | HtmlExists | 查找指定Html代碼個數 | `返回值=Plugin.Web.HtmlExists(特徵字符串)` | Web.ini |
| Web | RunJS | 調用瀏覽器中的腳本查詢功能 | `返回值=Plugin.Web.RunJS(類型,查詢語句)` | Web.ini |
| Web | MoveTo | 鼠標移動 | `Call Plugin.Web.MoveTo(X坐標,Y坐標)` | Web.ini |
| Web | LeftDown | 左鍵按下 | `Call Plugin.Web.LeftDown(X坐標,Y坐標)` | Web.ini |
| Web | LeftUp | 左鍵彈起 | `Call Plugin.Web.LeftUp(X坐標,Y坐標)` | Web.ini |
| Web | LeftClick | 左鍵點擊 | `Call Plugin.Web.LeftClick(X坐標,Y坐標)` | Web.ini |
| Web | LeftDoubleClick | 左鍵雙擊 | `Call Plugin.Web.LeftDoubleClick(X坐標,Y坐標)` | Web.ini |
| Web | KeyDown | 鍵盤按下 | `Call Plugin.Web.KeyDown(按鍵虛擬碼)` | Web.ini |
| Web | KeyUp | 鍵盤彈起 | `Call Plugin.Web.KeyUp(按鍵虛擬碼)` | Web.ini |
| Web | KeyPress | 鍵盤點擊 | `Call Plugin.Web.KeyPress(按鍵虛擬碼)` | Web.ini |
| Web | GetHwnd | 獲取WQM中IE窗口句柄 | `返回值=Plugin.Web.GetHwnd()` | Web.ini |
| Web | SendString | 發送文本消息 | `Call Plugin.Web.SendString(字符串)` | Web.ini |
| Web | GetDialogContent | 獲取對話框靜態文本 | `返回值=Plugin.Web.GetDialogContent()` | Web.ini |
| Web | GetTitle | 獲取當前標籤頁的標題 | `返回值=Plugin.Web.GetTitle()` | Web.ini |
| GetSysInfo | GetOSType | 得到操作系統類型 | `返回值=Plugin.GetSysInfo.GetOSType()` | GetSysInfo.ini |
| GetSysInfo | GetScreenResolutionX | 得到當前屏幕分辨率寬度 | `返回值=Plugin.GetSysInfo.GetScreenResolutionX()` | GetSysInfo.ini |
| GetSysInfo | GetScreenResolutionY | 得到當前屏幕分辨率高度 | `返回值=Plugin.GetSysInfo.GetScreenResolutionY()` | GetSysInfo.ini |
| GetSysInfo | GetColorDep | 得到當前屏幕色深度 | `返回值=Plugin.GetSysInfo.GetColorDep()` | GetSysInfo.ini |
| GetSysInfo | GetTime | 得到系統啟動到目前的時間 | `返回值=Plugin.GetSysInfo.GetTime()` | GetSysInfo.ini |
| GetSysInfo | GetDateTime | 得到當前系統日期和時間 | `返回值=Plugin.GetSysInfo.GetDateTime()` | GetSysInfo.ini |
| GetSysInfo | GetHDDSerialNumber | 得到硬盤序列號 | `返回值=Plugin.GetSysInfo.GetHDDSerialNumber()` | GetSysInfo.ini |

---

# 工人E清單
# Step11 工人E 稽核清單（UI 逼近原版為主）

範圍：只改 `qm_designer.py`、`qm_runner.py`、`qm_help.py`、`qm_script.py`（少數格式項）。
證據：`evidence/decompile/main_dialogs.txt`（DIALOG/MENU/STRING）、66 支範例 .Q、
`qmacro.ini`、`doc/whatsnew.txt`、`doc/command.ini`。截圖在 `anjian9_step11/截圖/auditE_*.png`（Xvfb 實拍）。

## 界面設計器 qm_designer.py（DIALOG 266 / MENU 473 / 447）
1. 右鍵選單「粘帖(&P)」→「貼上(&P)」＋狀態列「已貼上控件」：MENU 473 id=57637 原文「貼上(&P)」。
2. 底部三鈕改照模板左→右「保存/恢復默認/退出」並以左側留白對齊起始位置：DIALOG 266 保存(125,190)、恢復默認(190,190)、退出(255,190) 各 50x14（舊版靠右排列順序顛倒）。
3. 底部提示文字改為按鈕下方一整行：DIALOG 266 id=1272 (7,211) 418x8「如果腳本裡更新了設置界面但這裡沒有刷新，請重啟按鍵精靈就可以刷新。」（舊版與按鈕同列擠壓）。
4. 畫布底色 #f5f4ec→COLOR_BG 系統色，與自定義界面區域 groupbox (7,7) 418x177 一致的窗體底色。
5. 清空設計時 SetupUI Type 0→2：MENU 447 三模式（使用按鍵精靈製作界面/選擇OCX界面.../沒有設置界面）；66 範例 Type=2 有 65 支（無界面）、Type=0 僅「自定義設置界面.Q」且 SetupOCXFile=QMacroUI.ocx（OCX 界面），舊版清空誤寫 OCX 模式。
6. parse_design 保留 locked：MENU 473 鎖定/解鎖狀態舊版讀回即遺失，現往返保留。
7. parse_design 控件座標/尺寸夾限在 605x246 畫布內：DIALOG 266「界面最佳尺寸支援605X246像素」。
8. 新增控件位置夾限（點放超出右/下緣不再溢出畫布）：同上 605x246 區域。
9. 拖曳夾限改以控件全寬/全高（舊版 width-20/height-16 允許大半溢出）：同上。
10. 貼上夾限改以控件全寬/全高：同上＋MENU 473 貼上。
11. 屬性改名重名檢查＋狀態提示：whatsnew 9.21「打開界面時會出現部分控件不顯示/控件名稱不能以關鍵字來命名」同段重名問題（舊版可改成重名）。
12. 屬性改名關鍵字檢查（If/For/Sub/Event 等）＋提示「控件名稱不能以關鍵字來命名」：whatsnew 9.21 原文。
13. 新增新建腳本對話框 `show_new_script_dialog`：STRING 32963「新建空白腳本」、預設名「我的腳本1」、啟動熱鍵 F10/中止熱鍵 F12（66 範例 BeginHotkey=121 共61支、StopHotkey=123 共65支）。
14. 新建對話框循環區照 DIALOG 136「循環執行」：groupbox「我想讓這些動作」＋「循環__次/循環到按中止鍵為止/循環一段時間」三選項，預設「循環到按中止鍵為止」（「我的腳本1.Q」Repeat Type=1）。
15. 新建對話框循環次數/時間為 0 時警告「#1022：循環時間/次數不能為0！」：STRING 112 原文；按鈕「確 定/取 消」照 DIALOG 136 id=1/2 文字。

## 小精靈 runner qm_runner.py（DIALOG 351/352/597、STRING）
16. 視窗尺寸 520x560→633x443：STRING 62166 小精靈背景圖「推薦圖片尺寸為633*443」。
17. 標題改為小精靈名稱本身（去掉「— 小精靈」後綴）：STRING 62205「小精靈軟體的視窗標題，如果不設置標題，將會以小精靈EXE名作為標題」。
18. 設置區標題「腳本設置」→「設置」：STRING 62206「是否隱藏小精靈裡的設置標籤頁」。
19. 熱鍵列「暫停熱鍵/停止熱鍵」→「暫停/繼續熱鍵/中止熱鍵」：STRING 62008「暫停/繼續熱鍵」、61988/62006「中止熱鍵」、104「啟動熱鍵」。
20. 停止鈕文字「停止」→「中止」：STRING 62250「中止[%s]」術語。
21. 狀態列改「啟動[F10]　中止[F12]　暫停[無]」格式：STRING 62250「啟動[%s]\n中止[%s]\n暫停[%s]」。
22. 狀態列 pack 順序修正：633x443 下舊版被 expand 輸出區擠出視窗（截圖量測 auditE_runner.png 修正前無狀態列）。
23. 循環次數/時間為 0 改彈「#1022：循環時間/次數不能為0！」而非默默改 1：STRING 112＋DIALOG 136。
24. 滑鼠熱鍵碼 32769~32779 不再送 RegisterHotKey（必失敗）改提示用視窗按鈕：範例「鼠標熱鍵功能.Q」BeginHotkey=32771（左鍵雙擊）。
25. 新增「腳本工作管理員」鈕＋視窗 `show_work_manager`：DIALOG 597 標題「腳本工作管理員」133x161、清單 (0,17) 133x137；whatsnew 9.50「新增 托盤腳本任務管理器」。
26. 工作管理員狀態文字「運行中/暫停」＋按鈕「運行選中的腳本/暫停選中的腳本/停止選中的腳本/刷新」：STRING 62265/62267/62293/62281/62283/62256。
27. 新增製作小精靈對話框 `show_elf_maker`：DIALOG 351 標題「製作按鍵小精靈」423x340、上方橫幅 (0,0) 423x33、退出鈕 (285,300) 49x19。
28. 製作小精靈「基本資訊」分頁照 DIALOG 352：groupbox「下面是需要製作為小精靈的腳本檔案」(6,5)、清單＋右側「增加腳本/移除/移除所有/上移/下移」56x19、「腳本數：」。
29. 製作小精靈自動執行列照 DIALOG 352：checkbox「啟動小精靈後過」＋秒數＋「秒自動執行上面選中的腳本」＋「默認中止熱鍵」欄（預設 F12，qmacro.ini [General] EndHotkey=123）。
30. 製作小精靈使用說明區照 DIALOG 352：groupbox「請在這裡為您的小精靈加入使用說明」(6,154)、「歷史記錄」＋「添加/刪除」鈕。
31. 製作小精靈模版區照 DIALOG 351 groupbox「請在這裡選擇按鍵小精靈模版」(16,292)＋三模版文字 STRING 62018（免費型/會員型/商業型）＋「申請商業小精靈，月入3000攻略！」連結文字 (263,325)；「更多設置」分頁照 DIALOG 353，含小精靈標題（STRING 62183/62205）與顯示設置標籤頁（62206）。

## 幫助/關於 qm_help.py（command.ini / DIALOG 100 / whatsnew）
32. HELP 122 條「說明：」→「解釋：」：doc/command.ini 原文 122 處皆「解釋：」、0 處「說明：」。
33. HELP「放開」→「彈起」17 處（KeyUp/LeftUp 等）：command.ini「彈起」11 處、0 處「放開」；STRING 108 命令名表亦作「彈起」。
34. UserVar 幫助「可在基面透過」→「可在界面透過」、DropList 格式全形冒號→半形（與範例 .Q 實際寫法 `{"低於10%時補血":"0.1"|...}=2` 一致）、PutAttachment 範例 `C：\`→`C:\`、End With「對像」→「對象」、Exit Event「函數過程」→「事件處理過程」。
35. get_help 容忍尾端括號（如 "FindPic()"）：command.xml insertinfo 寫法含括號。
36. 新增 ABOUT 資料＋`show_about` 關於對話框照 DIALOG 100「關於」195x106：版本欄 (83,33)、「版權所有 (C) 2001-2012 兄弟軟體 保留所有權利」(3,50)、「按鍵精靈網站：www.anjian.com」(3,60)、「兄弟軟體官網：www.vrbrothers.com」(3,70)、確定鈕右下 (135,79) 50x18；版本號 9.51.11790 照 whatsnew 首條。
37. 新增 WHATSNEW＋`show_whatsnew` 升級說明視窗：doc/whatsnew.txt「9.51.11790版 2013.02.26 / 優化 自動升級功能」原文段。

## qm_script.py（少數格式項）
38. vk_name 補滑鼠熱鍵碼 32769~32779 名稱（左鍵按下/彈起/雙擊…滾輪）：範例「鼠標熱鍵功能.Q」32771=左鍵雙擊、MENU 209 順序，與 qm_tools.MOUSE_HOTKEYS 對齊（舊版顯示「鍵碼32771」）。
39. new_script 預設 Repeat Type 0→1（循環到按中止鍵為止）：原版「我的腳本1.Q」Type=1/Number=1/Enable=1 為新建預設證據；66 範例 Type=0 共60支為範例自設、Type=1 共6支。
40. KEY_NAMES 補 SELECT(41)/EXECUTE(43)/HELP(47)/SCROLL(145)/PRTSC(44) 標準虛擬鍵名。

## 驗證
- py_compile：qm_script/qm_help/qm_designer/qm_runner 全通過。
- test_engine.py 實跑：**PASS 287 / FAIL 0 / SKIP 0**（不退步）。
- .Q 往返：66 支原版範例 load→save→load，general/repeat/setupui/comment/script/attachments/extra_sections **0 遺失**。
- 截圖（Xvfb 實拍，`anjian9_step11/截圖/`）：auditE_designer.png、auditE_runner.png、auditE_workmanager.png、auditE_elfmaker.png、auditE_about.png、auditE_newscript.png；製作小精靈/關於初版底部與版權字被裁，已放大視窗修正後重拍。
- 未驗證：Windows 真機字型/DPI 下版面、原版小精靈範本實際外觀（無範本證據，runner 版面依 STRING 尺寸推定處已標明）、show_elf_maker/show_new_script_dialog/show_about 尚未被主視窗呼叫（主視窗不在本工人可改範圍，待整合）。

---

## 附錄：反編譯修正清單2.md

# 按鍵精靈9 Step12 反編譯修正清單2

總數 **246 項**（A36+B45+C34+D47+E77+F整合7），每項引用證據出處，無證據不改；上輪425項見 anjian9_step11/反編譯修正清單.md，本輪不重複。


---

# 按鍵精靈9 Step12 反編譯修正清單 — 工人A

領域：STRING表剩餘字串＋DIALOG控件剩餘＋qmacro.ini設定鍵＋annotation.xml批註。
基底 `anjian9_step12/`，只改 `qm_tools.py`、`qm_help.py`，`test_engine.py` 新增 9 項測試（未改他人測試）。
證據：`evidence/decompile/{main,picker,recorder}_dialogs.txt`、`evidence/original/QuickMacroPortable/qmacro.ini`、`annotation.xml`、`evidence/ui_ref/*_chang.png`；已先讀 Step11 清單（425項）避免重複。
**共 36 項真修正**（同型用語/訊息合併計 1 項，不湊數）。

| 編號 | 證據 | 原行為 | 修正 | 檔案 |
|---|---|---|---|---|
| A1 | annotation.xml（Big5，九色/分類） | 批註九色只硬編在編輯器，無解析器 | 新增 `ANNOTATION_COLORS`＋`load_annotation_colors()`（試 Big5/gb2312/UTF-8，解析失敗退回原九色）；編輯器接線待整合（非本工人檔案） | qm_tools.py |
| A2 | DIALOG 266 自定義界面 | UserVar 對話框預設標題「腳本設置」 | 預設標題改「自定義界面」（主視窗傳入的「腳本設置 — 檔名」不變） | qm_tools.py |
| A3 | STRING 108 使用者定義變數 | 空狀態寫「用戶自定義變量」 | 改「使用者定義變數」 | qm_tools.py |
| A4 | STRING 62110/62129/62140/62138/62139、DIALOG 376 | 抓抓頁籤標題 圖像/找圖找色/句柄 | 改 圖像截取/找圖找色測試/句柄獲取/顏色獲取/滑鼠獲取（左側圖塊文字照截圖保留 圖像/鼠標/句柄） | qm_tools.py |
| A5 | 截圖標題＋STRING 62119 按鍵抓抓輔助工具%s | 抓抓關於寫版本 9.51 | 改 2.41.11036；尺寸依 DIALOG 100 調整且截圖驗證版權不截斷 | qm_tools.py |
| A6 | STRING 62086 您的設置已保存 | 設定儲存狀態「設置已保存。」 | 改原文「您的設置已保存」 | qm_tools.py |
| A7 | STRING/DIALOG 無此用語 | 使用者訊息含「後端模組未載入」「Step3」等內部詞 | 抓點/取色/查找/截屏/句柄/PNG 錯誤訊息移除內部詞 | qm_tools.py |
| A8 | qmacro.ini `[Position]` Position0X=358/Position0Y=230/Color0=15921906（=F2F2F2，與放大鏡截圖第1點一致） | 儲存點不持久化，重開即失 | 讀寫 `qmacro_py.ini` `[Position]` 原鍵名（顏色十進位，鍵名大小寫保留，其他區段保留）；儲存/刪除/清空即寫回 | qm_tools.py |
| A9 | STRING 61934 加入到“點%d” | 抓點狀態為自創「已儲存點」訊息 | 改原文格式 | qm_tools.py |
| A10 | picker_magnifier_chang.png 顏色欄色塊 | 顏色欄空白 | 有點顯示 ■、空點 □（ttk Treeview 無單格底色，整列上色會使淺色點文字消失，故以符號近似，已註解） | qm_tools.py |
| A11 | DIALOG 285＋放大鏡截圖無此列 | 放大倍率/暫停跟隨/查詢定位點/偏差值列常駐 | 預設隱藏，儲存點右鍵選單可顯示/隱藏（保留功能，非原版控件） | qm_tools.py |
| A12 | DIALOG 293＋顏色截圖無此鈕 | 「帶入放大鏡目前點」按鈕常駐 | 移除可見按鈕，改頁面右鍵選單 | qm_tools.py |
| A13 | DIALOG 290＋滑鼠截圖無此列 | 目前特徵碼/獲取目前形狀/生成腳本列常駐 | 預設隱藏，右鍵選單含獲取/生成/顯示切換 | qm_tools.py |
| A14 | STRING 62135 您輸入的值超出了您螢幕的範圍… | 顏色頁 X/Y 超出螢幕仍照抓 | 超出螢幕範圍警告原文並中止；警告標題改「顏色獲取」（STRING 62129） | qm_tools.py |
| A15 | STRING 62155 請輸入6位的十六進位的顏色值 | 16進制欄輸入非6位十六進制無提示 | 非空且不合法時警告原文（空白不警告，照截圖初始空白） | qm_tools.py |
| A16 | STRING 62160 24位點陣圖/All Files | 找圖瀏覽檔案類型為自創 圖片/*.png | 改 BMP/All Files 原文類型 | qm_tools.py |
| A17 | DIALOG 377 生成腳本提示框＋STRING 62127 | 生成直接複製，不理提示框設定 | 勾選提示時先顯示生成代碼提示，取消不複製；狀態用語「腳本碼」改「代碼/腳本」 | qm_tools.py |
| A18 | STRING 62149 您輸入變數不合法… | 返回變數名不驗證 | 不合法變數名回傳原文錯誤 | qm_tools.py |
| A19 | STRING 62135 | 查找區域超出螢幕不驗證 | 區域超出螢幕回傳原文錯誤 | qm_tools.py |
| A20 | STRING 62165 結果：%d, %d | 結果更新用全形逗號 | 改原文半形格式（初始值保留 DIALOG 376「結果：-1，-1」） | qm_tools.py |
| A21 | DIALOG 289 保存到/瀏覽/打開目錄 | 勾「保存到」截屏不自動存檔 | 勾選且路徑非空時截屏後自動存 BMP | qm_tools.py |
| A22 | DIALOG 129/375 底部 坐標/顏色/大小 | 圖像畫布移動滑鼠底部資訊不更新 | `<Motion>` 更新坐標/顏色/大小（有區域用區域尺寸，否則 0,0） | qm_tools.py |
| A23 | STRING 61962 左邊/上邊/右邊/下邊/寬度/高度 | 框選狀態為自創格式 | 改原文格式 | qm_tools.py |
| A24 | DIALOG 289 id=1379 抓點熱鍵（404,65） | 熱鍵標籤在代碼框下方 | 移到點列表下方、清除按鈕上方 | qm_tools.py |
| A25 | STRING 62140 圖像截取 | 圖像頁訊息框標題「圖像」 | 改「圖像截取」（左側圖塊/設定分組「圖像」照證據保留） | qm_tools.py |
| A26 | DIALOG 375/129 底部資訊列＋顯示網格 | 底部資訊/網格鈕被畫布擠出不可見 | 底部列先 pack 固定底部，側欄列表/代碼框高度縮減，截圖確認全可見 | qm_tools.py |
| A27 | DIALOG 292 類名/標題欄 | 複製狀態一律「已複製文字」 | 狀態指明欄位（類名/標題） | qm_tools.py |
| A28 | DIALOG 292 id=1457 提示（176,260）、獲取（282,267） | 生成腳本提示在左側按鈕旁 | 移到視窗樹下方右側，獲取鈕在其右，截圖確認不截斷 | qm_tools.py |
| A29 | DIALOG 292 隱藏/顯示/置前顯示/取消置前 | 句柄測試狀態顯示英文 hide/show/top/untop | 改中文按鈕原文 | qm_tools.py |
| A30 | DIALOG 167 錄製鍵盤滑鼠動作、STRING 62307 | 錄製訊息框標題「錄製腳本」 | 改「錄製鍵盤滑鼠動作」（含保存確認） | qm_tools.py |
| A31 | STRING/DIALOG 無此用語 | 錄製錯誤顯示內部模組名 qm_win32 與匯入錯誤明細 | 改使用者訊息「無法錄製。」 | qm_tools.py |
| A32 | DIALOG 363 id=1257 搜索命令為按鈕（38×14） | 命令大全「搜索命令」只是標籤 | 改按鈕觸發搜尋，輸入框 Enter 亦觸發（即時搜尋保留） | qm_tools.py |
| A33 | STRING 62183/62205、62165/62164/62166、62196/62197 | 小精靈更多設置缺標題/方案/設定檔欄位 | 新增 小精靈標題（預設腳本名）、方案名（預設默認方案）、自訂設定檔名＋原文說明，結果鍵 elf_title/scheme_name/config_filename | qm_tools.py |
| A34 | STRING 62184/62186/62191/62193/62226/62228/62171 | 更多設置缺七個勾選項 | 新增 自動打包插件/使用增強型機器碼/會員去廣告/支援小精靈試用/支援文件自校驗/顯示留言頁面/隱藏[設置]標籤頁，結果鍵齊備；**預設未勾選為實作選擇，原版勾選狀態無證據**，打包端尚未消費這些鍵 | qm_tools.py |
| A35 | STRING 61933 參數提示 | FindPicEx 說明誤回後台版、ReadMemory 無說明 | 新增兩條基本命令說明（FindPicEx 透明色/相似度0.5–1；ReadMemory 位址16進制、類型0位元組/1整數/2長整數） | qm_help.py |
| A36 | STRING 61933/61960 坐標、plugin ini 用語（Office 工作表頁/行/列、Sys 剪切板、窗口/文件/類名/控制台） | 幫助用 座標/視窗/檔案/剪貼簿/工作表,列,欄 等 | 合併對齊原版用字（座標→坐標 54處等）；未改 IfColor「近似等於」與「註釋」（原版幫助原文如此） | qm_help.py |

## 驗證

- `python3 -m py_compile qm_tools.py qm_help.py test_engine.py`：通過。
- `python3 test_engine.py`：**PASS 317 / FAIL 0 / SKIP 0**（含本工人新增 9 項：FindPicEx/ReadMemory 說明、坐標用語、插件 ini 用語、annotation 九色與 xml 解析、儲存點 ini 往返與鍵名、抓抓頁籤標題；其餘為他人 Step12 測試）。
- Xvfb 截圖 12 張：`anjian9_step12/截圖/audit12A_*.png`（抓抓六頁、抓抓關於、小精靈更多設置、關於、命令大全、UserVar、錄製）。假後端（游標 358,230、螢幕 1280×800），預置 `[Position]` 第1點驗證載入顯示 358,230 F2F2F2；`_validate_test` 實測回傳 STRING 62149/62135 原文。截圖在 `/tmp` 副本執行，未在 step12 留下 `qmacro_py.ini`。
- 截圖發現並已修：圖像頁底部資訊列被擠出、句柄提示截斷、抓抓關於版權截斷。

## 未驗證 / 待整合

- A1 annotation 解析器尚未接編輯器（`qm_editor.py` 非本工人範圍），編輯器仍用硬編九色。
- A33/A34 小精靈新欄位/勾選只進結果 dict，主視窗/打包端尚未消費，不宣稱打包行為已改變；勾選預設狀態無原版證據。
- 右鍵保留功能選單（A11–A13）為復刻保留作法，非原版控件；顏色欄色塊（A10）為符號近似。
- Windows 真機字體/版面、模態警告焦點行為未實機驗證；Linux/Xvfb 為替代字體。
- 原版 exe 僅靜態解析，未執行、未用 Wine。


---

# Step12 工人B 稽核清單：command.xml 全部節點 + command.ini 逐條核對

範圍：只改 `anjian9_step12/qm_commands.py`（檔尾 Step12 區塊）。
證據：`evidence/original/QuickMacroPortable/doc/command.xml`（333 節點，Big5，宣告 gb2312 不實；insertinfo 含未跳脫 `<>`，以屬性掃描解析）、`command.ini`（122 節，Big5）。
方法：程式化解析 xml 全部節點（desc/insertinfo/icon/helpfile/insertdialog/insertgui/CDATA/順序）與 ini 全部節「格式：」行，對 COMMAND_TREE 逐條比對。Step11 工人C 已補者（節點 474→583、插件模板等）不重複；xml desc/insertinfo 經比對除 Step11 既有修正（SetSimMode/LogStart/UBound/MsgBox/Randomize）外全一致。
總計 **45 項**真修正。節點 583→591。

## 一、插入模板參數名/形式對 command.ini 格式行（29 項）

| # | 證據 | 原行為 | 修正 |
|---|---|---|---|
| B01 | ini:244 `Call GetCursorPos(返回屏幕x坐標,返回屏幕y坐標)` | `GetCursorPos x,y` | 改 Call 形式 + ini 參數名 |
| B02 | ini:479 FindColor Call 形式、返回x/y坐標 | `FindColor 0,0,…,"0000FF",intX,intY` | `Call FindColor(0,0,1024,768,"0000FF",返回x坐標,返回y坐標)` |
| B03 | ini:483 FindColorEx 同上 | 裸命令 + intX/intY | Call 形式 + 返回x/y坐標 |
| B04 | ini:487 FindCenterColor 同上 | 裸命令 + intX/intY | Call 形式 + 返回x/y坐標 |
| B05 | ini:491 FindPic 同上 | 裸命令 + intX/intY | Call 形式 + 返回x/y坐標 |
| B06 | ini:475 `{變量名}=GetPixelColor(屏幕X坐標,屏幕Y坐標)` | `GetColor=GetPixelColor(x,y)` | 變量名 + 屏幕X/Y坐標 |
| B07 | ini:627 `Call RunApp(要運行的程序或者文件路徑)` | `RunApp "notepad.exe"` | `Call RunApp("要運行的程序或者文件路徑")` |
| B08 | ini:169 `MoveTo {X坐標},{Y坐標}` | `MoveTo X,Y` | 參數名 X坐標/Y坐標 |
| B09 | ini:178 `MoveR {X偏移距離},{Y偏移距離}` | `MoveR X,Y` | 參數名 X/Y偏移距離 |
| B10 | ini:194 MoveToH | `MoveToH X,Y` | X坐標/Y坐標 |
| B11 | ini:199 MoveRH | `MoveRH X,Y` | X/Y偏移距離 |
| B12 | ini:204 MoveToS | `MoveToS X,Y` | X坐標/Y坐標 |
| B13 | ini:209 MoveRS | `MoveRS X,Y` | X/Y偏移距離 |
| B14 | ini:248 `{變量名}=GetCursorShape({形狀特徵碼方式})` | `shape=GetCursorShape(0)` | 回傳變量名改「變量名」（保留預設 0） |
| B15 | ini:389 `Goto {標號}` | `Goto 標記` | `Goto 標號` |
| B16 | ini:385 `Rem {文字}` | `Rem 標記` | `Rem 文字` |
| B17 | ini:418 `Call {函數或者過程名}` | `Call 過程名()` | `Call 函數或者過程名` |
| B18 | ini:292 `ElseIf {表達式} Then` | `ElseIf 條件 Then` | 參數名表達式 |
| B19 | ini:335 `Select Case {變量名}` | `Select Case 選擇條件` | 參數名變量名 |
| B20 | ini:357 `Do While {表達式}` | `Do While 條件` | 參數名表達式 |
| B21 | ini:379-381 `Do Until {表達式} … Loop` | `Loop Until 條件`（另一種語法） | `Do Until 表達式` |
| B22 | ini:264 IfColor 參數名 + 判斷條件(0等於 1不等於 2近似等於) | `IfColor x,y,"FFFFFF",0` 無對照 | X坐標/Y坐標 + 判斷條件對照註釋行 |
| B23 | ini:495 `Dim {變量名}` | `Dim 變量` | `Dim 變量名` |
| B24 | ini:499/504 `ReDim {數組變量名}`、舉例 `ReDim a(i)` | `ReDim 變量`（無下標） | `ReDim 數組變量名(下標)` |
| B25 | ini:519 `Global {變量名}` | `Global 全局變量名` | `Global 變量名` |
| B26 | ini:614 `TracePrint {要輸出的信息}` | `TracePrint 變量` | 參數名要輸出的信息 |
| B27 | ini:605-606 `Import {vbs文件}` 或 `{插件dll文件}` | `Import "vbs文件或插件名字"` | `Import "vbs文件或插件dll文件"` |
| B28 | ini:596 `PutAttachment {路徑},{要釋放的文件}` | `"要釋放的文件名"` | `"要釋放的文件"` |
| B29 | ini:659 `{返回線程ID}=BeginThread(過程名)` | `線程ID=BeginThread(過程名)` | 回傳名返回線程ID |

## 二、command.ini 有節、命令庫缺漏節點（8 項）

| # | 證據 | 原行為 | 修正 |
|---|---|---|---|
| B30 | ini:589-593 UserVar 下拉型 DropList（編號從 0 起） | 只有標準型 UserVar 節點 | 新增 `UserVar DropList下拉型` 節點 |
| B31 | ini:301-303 [Then] | 無 Then 節點 | 新增 `Then 條件成立` |
| B32 | ini:406-413 [Event] 兩種格式 | 無 Event 節點（只有界面事件範本） | 新增 `Event 事件處理過程`（含 End Event） |
| B33 | ini:436-437 [End] `End {關鍵字配對}` | 只有 End If 等具體節點 | 新增 `End 結束配對` |
| B34 | ini:461-462 [Exit] `Exit {關鍵字配對}` | 只有 Exit Do 等具體節點 | 新增 `Exit 退出配對` |
| B35 | ini:444 `End With 用於配對結束 With 對像結構` | 無 End With 節點 | 新增 `End With 結束With結構` |
| B36 | ini:563-567 [VBSBegin] | 只有合併節點 VBSBegin..VBSEnd | 新增 `VBSBegin VBS塊開始` |
| B37 | ini:571-575 [VBSEnd] | 同上 | 新增 `VBSEnd VBS塊結束` |

## 三、順序（3 項；xml 原有節點相對順序保留，程式驗證子序列一致）

| # | 證據 | 原行為 | 修正 |
|---|---|---|---|
| B38 | ini 節序 If/Else/ElseIf/Then、While/Wend、For/Next、Select/Case、Do/Loop/Until、End/Exit 各節 | Step11 補入 17 關鍵字全堆控制命令尾端（RestartScript 之後） | 鄰接相關命令重排（Next 接 For、ElseIf/Else/Then/End If 接 If 等） |
| B39 | ini 節序 SetSimMode:618→Beep:623→Plugin:630→Lib:634→LogStart:638 | Beep/Plugin/Lib 堆其他命令尾端（LogStop 之後） | Beep 移 SetSimMode 後、Plugin/Lib 移 LogStart 前 |
| B40 | ini 節序 ReDim:498→Preserve:508 | Preserve 在語句尾端（Set 之後） | 移到 ReDim 後 |

## 四、command.xml 節點屬性補回（5 項；原整理只留 desc/insert/children）

| # | 證據 | 原行為 | 修正 |
|---|---|---|---|
| B41 | xml 全部 333 節點 icon 屬性 | icon 全遺失 | 332 節點補 `icon`（分類規則 + 逐節點核對）；根節點見 B45 |
| B42 | xml 306 節點 helpfile 屬性 | helpfile 全遺失 | 306 節點補 `helpfile`（qm./qui./vbs.vsXXX 規則 + 35 例外表，如 Fix→vbs.vsfctInt、RTrim/Trim→vbs.vsfctLTrim） |
| B43 | xml 46 節點 insertdialog（含 5 空值） | 全遺失 | 46 節點補 `insertdialog`（Keybd./Mouse./Control./Other.） |
| B44 | xml:100-104 insertgui=QMColorActionCtl.ocx | 全遺失 | 顏色/圖形 5 節點補 `insertgui` |
| B45 | xml:2 根節點 + 6 處 CDATA 分類說明（:22/146/194/456/459） | 根節點與分類說明全遺失 | 新增 `COMMAND_ROOT`（desc/icon/help）+ 5 分類節點 `help` |

註：Step11/12 補入、xml 無對應之節點（H/S 版、關鍵字、插件子樹等）不套 icon/helpfile，無證據不編造。新增欄位為附加資料，現行 qm_editor 只讀 desc/insert/children 不受影響；icon/helpfile/insertdialog 的 UI 接線待整合（非本領域檔案）。

## 驗證

- `python3 -m py_compile qm_commands.py` 通過。
- 覆蓋率腳本（解析 xml 333 節點 + ini 122 節比對 COMMAND_TREE）：xml 節點路徑全存在、icon/helpfile/insertdialog/insertgui/CDATA **0 不符**、各父節點下 xml 順序為樹順序子序列（25 父節點全過）；ini 122 節**全有對應節點**（改前缺 Then/Event/End/Exit/VBSBegin/VBSEnd）。
- 樹節點 583→591（葉 549）；icon 332、helpfile 306、insertdialog 46、insertgui 5、help 5 + COMMAND_ROOT。
- 葉模板 check_syntax 掃描 420 條：不可解析 28 條 = xml 逐字 VBS 模板 18（改前既有）+ 關鍵字片段 10（ElseIf/End X/Until/End/Exit/End With，片段插入預期）；本輪新模板皆可解析。
- 未改（無證據/保留原版）：Delay 毫秒數（ini:544 明言填毫秒，較參數名「延時」清楚）、WaitKey 等括號（ini:236 舉例 WaitClick()）、MsgBox 模板（Step11 已依回傳值修正）、鼠標 H/S 移動位置（分組優於 ini 節序）。


---

# Step12 工人C 清單：66範例+10 qml 實際用法＋syntax.xml 142關鍵字

範圍：只改 `anjian9_step12/qm_engine.py`、`qm_translate.py`、`test_engine.py`（新增測試）。
證據：`evidence/original/QuickMacroPortable/QMScript/**/*.Q`（66）、`lib/*.qml`（10）、
`doc/syntax.xml`、`doc/command.ini`（122節）。exe/DLL 僅靜態解析，未執行。
方法：程式化掃描範例/qml 實際寫法（熱鍵/循環/UserVar/指令形式/關鍵字）對引擎、
普通視圖翻譯、雙擊編輯往返；syntax 關鍵字對引擎/高亮/補全。無證據不改，推定已標明。

總計 **34 項**（引擎 8＋翻譯/編輯 26）。

## 一、引擎（qm_engine.py，8項）

| # | 證據 | 原行為 | 修正 |
|---|---|---|---|
| E1 | lib/算法.qml:57 `漢字編碼=65536+Asc(單個漢字)` 落在 45217~65535；:534 Asc 碼 -20319~-10247 | Asc("我")=25105（Unicode），提取漢字拼音首字母回空字串 | Asc 雙位元組字回有號 GBK 碼（Asc("我")=-12590；GBK 無字退 Big5，推定原版簡體 ANSI 碼頁）；AscW 分離維持 Unicode |
| E2 | lib/算法.qml:537,541 `Chr(漢字碼)` 還原符號/漢字 | Chr(負碼) 報錯，中文漢字轉拼音崩潰 | Chr 接受負值/0x8000~0xFFFF 雙位元組碼解碼還原；Chr(256) 仍報錯（Step9 B5 不回退） |
| E3 | command.ini [BeginThread] `{返回線程ID}=BeginThread(過程名)`；範例裸寫 `BeginThread 打字`、賦值 `線程ID=BeginThread(測試)` | `BeginThread(worker)` 獨立成句報「找不到副程式：」（空名） | parser 接受括號形式獨立成句 |
| E4 | 範例 `MessageBox(Var1)`、`Call FindPic(...)`；使用者副程式 `s(5)` 本可成句 | `KeyPress("Tab",1)`/`MoveTo(10,20)`/`FindColor(...)` 語法錯誤（預期 ')'） | 內建命令括號多參成句；括號後接逗號/運算子時視為第一參數分組（`KeyPress (65),1`、`TracePrint (a<b) & ","` 不誤吃） |
| E5 | qm_translate 普通視圖/雙擊編輯已提供 Right/MiddleDoubleClick（syntax/command.ini 僅 LeftDoubleClick，推定擴充） | 引擎「未定義的函數或命令：RightDoubleClick」 | 補 Right/MiddleDoubleClick（含 H/S）及參數上限（含 MiddleDown/Up） |
| E6 | 命令庫調用演示.Q `lib.測試.移動(...)`；lib 缺檔時 | 錯誤被遮罩成「物件沒有方法：不存在庫」 | _get_member/_member_ref 只在「沒有屬性/需要呼叫方式」時退回無括號方法呼叫，Import 真錯誤照實回報 |
| E7 | lib/鍵盤.qml KeyList 分隔符 ═（CP950 F9F9） | decode_text（Big5）解不出留 �，Split 永遠對不上、KeyList 無動作 | Import 時若含 � 改以 CP950/GB18030 重解取 � 最少者 |
| E8 | doc/syntax.xml `<KEYWORDS>` | 無 canonical 關鍵字表，高亮/補全各寫一份且缺漏（見未改） | 新增 `SYNTAX_KEYWORDS` 141 個原文順序/拼字（第142個 while 在 OUTLINE_DATA 的 XML 註解內，非關鍵字表成員；CaseSensitive=False、Color=0000ff）供編輯器對齊 |

## 二、普通視圖翻譯（qm_translate.py，24項）

| # | 證據（範例實際寫法） | 原行為 | 修正 |
|---|---|---|---|
| T1 | `Call FindPic(...)`×4、`Call FindColorEx (...)`×5、`Call FindColor/FindCenterColor`（全面測試.Q） | 「調用副程式 FindPic(...)」 | 去 Call 照找圖/找色翻譯 |
| T2 | `Call GetCursorPos(x,y)`×3（全面測試.Q） | 「調用副程式」 | 「取得滑鼠座標，存入 x,y」 |
| T3 | `Call MessageBox("沒有找到父窗口…")`×4 | 「調用副程式」 | 「彈出窗口 …」 |
| T4 | `Call RunApp("winmine.exe")`×16 | 「調用副程式」 | 「運行程式 …」 |
| T5 | `Call ReadMemory(&h400000,2,val)`（全面測試.Q；syntax 關鍵字） | 「調用副程式」 | 「讀取記憶體位址 …，結果存入 val」 |
| T6 | `Call lib.測試.移動(100,100)`、`x=lib.測試.加法(...)`（命令庫調用演示.Q） | 「調用副程式 lib.測試…」/「設定變數」 | 「調用命令庫 測試.移動（…）」（賦值加「結果存入」） |
| T7 | `Private Declare Function …`×10、`Public Declare …`（調用API演示.Q、lib/API.qml×8） | 「定義私有變數 Declare Function…」 | 「私有/公開宣告外部函數 …」；Dim 類不再吃 Declare/Sub/Function/Event/Class |
| T8 | `ReDim tt(數量)`×2（lib/算法.qml；command.ini [ReDim]/[Preserve]） | 原文未譯 | 「重新定義陣列 …（保留原值）」 |
| T9 | `With ObjStream`/`End With`×2（lib/網絡.qml；syntax BLOCK With） | 原文未譯 | 「以 … 為物件（With）」/「With 結束」 |
| T10 | `.Open`/`.Write xmlBody`/`.Close`/`.Update`（lib/網絡.qml） | 原文未譯 | 「調用物件方法 .Write（xmlBody）」等 |
| T11 | `myfile.writeline(...)`×10、`myfile.Close`、`objFile.Write x`、`xmlHttp.Open "Get",…`、`Err.Clear`、`ws.run"cmd…",0,true` | 原文未譯 | 「調用物件方法 物件.方法（參數）」 |
| T12 | `SetWindowLong 窗口句柄, GWL_EXSTYLE, rtn`（lib/API.qml）、`GetWindowText hwd, 標題, 255` | 原文未譯 | 「調用副程式 SetWindowLong（…）」 |
| T13 | syntax WaitKey/GetLastKey、WaitClick/GetLastClick；STRING108 檢測上次按鍵/滑鼠鍵 | GetLastKey/GetLastClick 裸句未譯 | 補譯（WaitKey/WaitClick 原已有） |
| T14 | command.ini [Exit Event]、syntax BLOCK Exit Event | 「Exit Event」未譯 | 「結束事件處理過程」 |
| T15 | syntax Erase、command.xml Erase 語句 | 「Erase a」未譯 | 「釋放陣列 a」 |
| T16 | command.ini [GetThreadID] `{線程ID}=GetThreadID()` | 裸句未譯、賦值「設定變數」 | 「取得目前線程 ID（，存入 x）」 |
| T17 | `線程ID=BeginThread(測試)`（多線程暫停…演示.Q） | 「設定變數 線程ID = BeginThread(測試)」 | 「啟動線程執行 測試，線程 ID 存入 線程ID」 |
| T18 | `shape=GetCursorShape(0)`（鼠標形狀比較功能.Q） | 「設定變數」 | 「取得滑鼠形狀，存入 shape」 |
| T19 | syntax 插件名 BkgndColor/GetSysInfo | 賦值 `x=BkgndColor.FindColor(...)` 模組清單缺 bkgndcolor | 統一 _PLUGIN_MODULES（syntax 15 插件名＋ColorEx） |
| T20 | 引擎支援 `Plugin.Window.Close hwnd` 無括號插件呼叫 | 未譯 | 「調用插件命令 Window.Close（hwnd）」 |
| T21 | `MessageBox(Var1)` 括號形式（下拉型用戶自定義變量.Q） | Delay(100)/KeyPress("Tab",1)/LeftClick(1) 未譯或次數顯示「(1)次」 | 括號命令形式正規化後翻譯 |
| T22 | `IfColor x,y,color1,0 Then`（查找當前鼠標…顏色相同個數.Q:12） | 「顏色等於 #color1」 | 變數顏色不加 #；引號字面值仍 #FFFFFF（STRING108） |
| T23 | command.ini [UserVar] `UserVar {變量}={默認值} {註釋}` 註釋可省略 | `UserVar txt="按鍵精靈"`（無說明）把預設值誤作說明 | 先剝預設值/DropList，尾端引號才是說明 |
| T24 | STRING108 模板「（VBScript語句）」；全面測試.Q VBSBegin 塊×2 | translate_script 逐行無標記 | VBSBegin/VBSEnd 間行標「（VBScript語句）…」（編輯器逐行 translate_line 不受影響，見未改） |

## 三、雙擊參數編輯（qm_translate.py，2項）

| # | 證據 | 原行為 | 修正 |
|---|---|---|---|
| T25 | `KeyPress key(0),1`×3（間隔時間…技能腳本.Q）、`KeyPress Clng(輔助(1)), 1` 等×33（lib/鍵盤.qml） | parse/build 往返把運算式鍵加引號成 `"key(0)"`，行為全變 | 僅原行引號鍵名回寫加引號；運算式/變數鍵原樣保留 |
| T26 | `MessageBox(Var1)`、`Call MessageBox("…")`×4 | parse_editable 回 None（不可雙擊編輯） | 辨識括號/Call 形式，回寫保留括號與 Call 前綴 |

## 掃描結論（一致、未改）

- 檔頭統計：BeginHotkey=121(F10)×61、122×3、49+Mod2×1（多種循環體演示）、32771 滑鼠熱鍵×1；
  StopHotkey=123(F12)×65、32771×1；PauseHotkey=120×1 其餘 0；RunOnce=1×61；
  Repeat Type=0×60（Number=1）、Type=1×6；SetupUI Type=2×65、Type=0×1（自定義設置界面）；
  SyntaxVersion=2×64、=1×2。新建預設（我的腳本1.Q：F10/F12、Repeat Type=1/Number=1、
  SetupUI Type=2）與 qm_script.new_script 一致。
- UserVar 38 行：數值/字串/DropList（值為字串 "0.1" 與數值、`=索引` 從 0 起，
  下拉型範例註釋明載）/中文變數名/等號空格形式，引擎與 parse_uservars 皆支援。
- syntax 141 關鍵字：內建命令 62 類引擎皆有 builtin；語句關鍵字 parser 皆支援；
  插件名 15＋Plugin/Lib 引擎 PLUGIN_NAMES 涵蓋（另加 ColorEx）。
- qml 10 個：47 個 Sub/Function，例子呼叫抽測（測試/算法/文件/窗口/鍵盤/網游）
  除 E1/E2/E7 外皆可跑；API.qml 頂層 Private Declare×8 匯入正常。

## 未改（超出本工人檔案範圍，請父代理轉交）

- **qm_editor.py 高亮/補全**：KEYWORDS 缺 syntax 37 個（leftclickh/s、leftdoubleclickh/s、
  leftdownh/s、leftuph/s、rightclickh/s、rightdownh/s、rightuph/s、middleclickh/s、
  movetoh/s、moverh/s、lib、file、pic、msg、sys、net、web、office、bkgnd、color、
  media、window、memory、encrypt、console、bkgndcolor、getsysinfo）；
  補全以 `word.capitalize()` 產生插入文字，拼字被改壞（Keypress/Endscript/Getcursorpos）。
  建議改 import qm_engine.SYNTAX_KEYWORDS。
- **qm_script.py decode_text**：Big5 應改 CP950（或加退路）。2 檔受損：
  lib/鍵盤.qml（引擎 Import 已退路修復）、QMScript/腳本技巧/按順序輸出數字序列號.Q
  （275 個 �，load_q 仍損壞）。
- **屬性面板 Repeat 顯示**：Type=1 的 4 支範例 Number 為原版未初始化垃圾值
  （3954080×2、1943232333×2），屬性面板 repeat_num 會照顯示；Type=1 時應隱藏/不顯示次數。
- 編輯器普通視圖逐行 translate_line，VBS 塊內行無「（VBScript語句）」標記
  （translate_script 已支援，需編輯器改傳整段或自行追蹤狀態）。

## 驗證

- `test_engine.py`：**PASS 317 / FAIL 0 / SKIP 0**（原 293＋工人A 新增＋本工人 15 項，
  含翻譯矩陣 31 例、雙擊編輯往返 10 例）。
- 66 範例＋10 qml：translate_script 4895 行不崩潰、行數一致；check_syntax 76/76 通過；
  parse_editable/build_editable 往返 529 行、0 差異（修前 36 行運算式鍵被加引號）。
- 拼音實跑：lib.算法.提取漢字拼音首字母("我是一隻魚！")="WSY"（修前空字串）、
  中文漢字轉拼音可跑（繁體字超出 GB2312 一級範圍時 Chr 還原原字，屬降級）。


---

# Step12 工人D：plugin/*.ini 剩餘核對（只改 qm_plugins.py）

方法：程式化解析 17 個 ini（左值 GBK/右值 Big5，Net/Office 兩側 Big5）全部簽名/說明，
與 PLUGIN_UI 182 方法及各 handler 參數/預設/回傳逐條比對；避開 Step11 D 已做
（17 分類/182 方法 UI 資料、中文名/參數/說明模板）。本輪修正 **47 項**，每項引 ini 檔/節
（ini 僅 [language] 一節，引簽名/說明行）。

## 一、插入格式回傳標記補齊（21 項）
ini 簽名無 `[回傳]`、但名稱/說明明示有回傳，原插入誤用 `Call`，改 `返回值=Plugin.X.Y(...)`
（加入 `_PLUGIN_UI_RETURNING`）：
1. Color.GetPixelColor「得到指定點顏色(屏幕X坐標,屏幕Y坐標,模式)」(Color.ini)
2. File.OpenFile「打開一個文件，以備讀寫使用(文件全路徑)」回文件句柄 (File.ini)
3. File.ReadLine「從文件當前的讀寫位置讀一行內容(文件句柄)」(File.ini)
4. File.ReadFile「從文件當前的讀寫位置讀取一定長度的內容(文件句柄,讀取長度)」(File.ini)
5. Sys.GetCLB「得到剪切板內容」/「從剪切板上得到文字內容」(Sys.ini)
6. Sys.GetHDDSN「得到硬盤序列號」(Sys.ini)
7. Sys.GetOSType「得到操作系統類型」(Sys.ini；GetSysInfo.ini 有 [返回…]）
8. Console.ReadLine「讀取一行字符串」(Console.ini)
9. Console.WaitKey「等待用戶按鍵」(Console.ini)
10–15. Memory.Read8Bit/Read16Bit/Read32Bit/ReadSingle/ReadDouble/ReadString
「根據地址讀取…數值/字符串(窗口句柄,內存地址[,長度])」(Memory.ini)
16–19. Memory.Find8Bit/Find16Bit/Find32Bit/FindString
「搜索…數據並返回該數據的地址(窗口句柄,匹配值,起始地址,終止地址,移動步長)」(Memory.ini)
20. Memory.ReadBinary「根據地址讀取指定長度的二進制數據」(Memory.ini)
21. Memory.FindBinary「搜索二進制數據並返回該數據的地址,字符串比較(…7 參數)」(Memory.ini)

## 二、handler 簽名/預設/回傳/錯誤訊息（26 項）
22. Color 純轉換免 backend：GetRGB/ColorToRGB/ColorToHSL 簽名僅顏色份量轉換
(Color.ini)，原無 backend 即報錯，改 lazy 取 backend（Free 釋放截圖亦然，ColorEx.ini）。
23. Sys 免 backend：GetTime/GetDateTime/GetDir/GetOSType/GetHDDSN/ExitOS
(Sys.ini、GetSysInfo.ini)，僅分辨率/色深/剪切板取 backend。
24. Media 免 backend：Play/Stop/Vol (Media.ini)，僅 Beep 蜂鳴器取 backend。
25. Sys/GetSysInfo.GetOSType 回傳改數值代碼：原回 "Windows 10" 字串，
GetSysInfo.ini「[返回0:Win98, 1:WinNT/2000/XP]」；2=2003/3=2008/4=Vista/5=7/6=CE
依 QMScript 全面測試.Q 對映，Win8+ ini 無代碼回 7、非 Windows 回 -1 並 trace（推定標明）。
26. Sys.ExitOS 值域驗證：Sys.ini「系統關機(0註銷、1關機、2重啟)」，原值域外默認註銷，
改 PluginError 且先於平台檢查。
27. Sys.GetDir 值域外改 PluginError（原默認回當前路徑）：Sys.ini
「得到路徑[系統System32/Windows/臨時Temp/當前路徑]」。
28. Window.Top 第二參數收「置頂/取消」文字並驗值域：Window.ini
「把窗口總放在最前面(窗口句柄,置頂/取消)」；原「取消」被 _int 轉 0 誤判置頂。
29. Window.IsWindow 回傳強制 1/0：Window.ini「判斷窗口是否存在(窗口句柄) [不存在0,存在1]」。
30. File.WriteFileEx 補行尾 CRLF：File.ini 說明「向文件$1追加一行文本$2」，
原連續呼叫黏成一行。
31. File.CopyFile 存放路徑可為文件夾（自動接原檔名）：File.ini「拷貝文件(目標文件,存放路徑)」。
32. File.SetAttrib 收 ini 文字值「讀/寫/顯示/隱藏」並實作隱藏/顯示
（Windows SetFileAttributes、非 Windows trace 降級），數值 1/0 相容範例，
值域外 PluginError：File.ini 新版簽名「設置文件屬性(目標文件,讀/寫/顯示/隱藏)」。
33. File.SetDate 檔案不存在/格式錯誤訊息帶 ini 名稱：File.ini「設置文件日期和時間(目標文件,日期和時間)」。
34. File.OpenFile 空路徑明確 PluginError：File.ini「打開一個文件，以備讀寫使用(文件全路徑)」。
35. File.SeekFile 負讀寫位置 PluginError：File.ini「設置文件的當前讀寫位置(文件句柄,讀寫位置)」。
36. File.ReadFile 負讀取長度 PluginError（原 read(-1) 讀全部）：File.ini 同第 4 項簽名。
37. Console.Close Windows 同步 FreeConsole：Console.ini「關閉控制台窗口」。
38. Pic.PrintScreen 空路徑/非 jpg·bmp 副檔名 PluginError 且先於 backend：
Pic.ini「保存文件路徑[支持jpg和bmp]」（原 .png 靜默寫 BMP 內容）。
39. Net.DialUp 空網絡連接名字 PluginError 且先於平台檢查：
Net.ini「撥號遠程網絡連接(網絡連接名字)[失敗返回(False),成功返回(True)]」。
40. Memory.SetProcessLive 等級驗證先於 Windows/backend 檢查，訊息引 ini：
Memory.ini「設置進程優先級(窗口句柄,進程等級1-6)」。
41. Memory.FindBinary 第 7 參數驗證：Memory.ini「…改值要大於等於1」，原完全忽略。
42. Memory.ReadBinary 負讀取長度 PluginError：Memory.ini「根據地址讀取指定長度的二進制數據(窗口句柄,內存地址,讀取長度)」。
43. Memory.ReadString 負長度 PluginError：Memory.ini「根據地址讀取指定長度的字符串(窗口句柄,內存地址,長度)」。
44. Memory 無 backend 時值域驗證仍先行、其餘明確 PluginError（不 AttributeError/不假裝成功）。
45. Office.OpenXls 空路徑 PluginError：Office.ini「打開Excel文檔(文件路徑)」。
46. Office.ReadXls/WriteXls 工作表頁/行/列 <1 PluginError（原 row=0 寫入末列）：
Office.ini「讀取/寫入Excel文檔單元格(工作表頁,行,列[,寫入內容])」。
47. Web.Refresh 模式值域驗證：Web.ini「刷新當前頁面(正常刷新/強制刷新)
[0表示正常刷新，1表示強制刷新]」，值域外與 WQM 降級錯誤分開訊息。

## 未改（無 ini 證據，不湊數）
- 參數個數：多給參數維持容忍（範例 ColorEx.Free(i)、Office.ReadXls 多給路徑）；
  少給維持 DummyRef 佔位與既有預設（相似度、Beep 頻率/時間等 ini 無預設值證據）。
- Color.GetPixelColor 第 3 參數「模式」取值、ColorToHSL 的 H/S/L 刻度、
  File.GetFileLength 名實不符（文本內容長度 vs 文件大小，Step11 已記錄）：
  ini 無值域/刻度證據，未改。
- PLUGIN_UI 與 ini 原文差異僅 Step11 已標明之展開（ColorToRGB ByRef 參數、
  Sys.SetSc 寬/高/色深、Web.HtmlInput 值+特徵串等）與全形逗號正規化，未回退。

## 驗證
- `python3 -m py_compile qm_plugins.py` 通過。
- 邊界呼叫（無 backend 假引擎）：GetRGB/ColorToRGB/GetOSType/GetDateTime/
  Media.Stop/Vol 正常回傳；ExitOS(9)/GetDir(99)/SetAttrib 亂值/SeekFile(-1)/
  ReadXls row=0/SetProcessLive 等級9/FindBinary 改值0/ReadBinary·ReadString 負長度/
  Refresh(5)/DialUp 空名/PrintScreen .png 與空路徑 皆明確 PluginError 不崩潰；
  WriteFileEx 連寫兩行含 CRLF、CopyFile 到文件夾成功、21 項插入皆 `返回值=`。
- `python3 test_engine.py`：PASS 293 / FAIL 0 / SKIP 0（不退步）。
- 未驗證：Windows 真機（SetAttrib 隱藏、Console FreeConsole、GetOSType 代碼、
  ExitOS）僅程式路徑核對，未實機執行原版。


---

# Step12 工人E 稽核：whatsnew 缺口＋icon 對映＋編輯器/主視窗 UI 文字

範圍：只改 `anjian9_step12/qm_editor.py`、`按鍵精靈9.py`、`qm_icons.py`、`image/`（新增 29 圖）。
未動主視窗像素版面與右側屬性樹格。exe 僅靜態解析，未執行、未用 Wine。
證據：whatsnew.txt（Big5）、icons_raw 313 圖、ui_ref/*_chang.png、main_dialogs.txt（MENU/STRING）。
已讀 Step11 清單（425 項）避免重複；下表皆為 Step11 未涵蓋者。
總數：**77 項**（icon 對映 37＋UI 文字/提示 28＋whatsnew 功能 12；逐鈕 icon/提示各計 1）。

## 一、icon 對映稽核（37 項）

查證方法：image/ 逐檔與 icons_raw 像素比對；圖條逐格切片與 chang 截圖逐鈕比對。
透明僅精確 (192,192,192) 色鍵，其餘顏色不透明（不做近似去背）。

| # | 證據 | 原行為 | 修正 |
|---|---|---|---|
| E01–E12 | bmp234（912×48）前12格，格48寬、icon列0..32、文字列35..45；editor_original_chang 工具列 | 新建=folder_new放大、打開=open16放大、保存=save16放大、保存退出=save_exit、調試=run播放圖、錄製=record小圖、抓抓=picker_app、發佈/神盾/資源庫=editor_*半透明縮放圖、學習中心=help問號圖、會員=editor_member不透明裁圖，皆與截圖不符 | 新增 tb_new/tb_open/tb_save/tb_save_exit/tb_debug/tb_record/tb_picker/tb_publish/tb_shield/tb_library/tb_learn/tb_member（48×33，192色鍵），_ICON_MAP 全換；截圖實拍與原版一致 |
| E13–E28 | bmp217（288×19）16格18×19；截圖程式碼左側小工具列 | 剪下=img_delete、粘帖=open資料夾、增加注釋=對齊=list_add、刪除注釋=delete紅X、撤銷=up、重做=down、查找=查找並替換=智能糾錯=question、跳轉=run，9鈕錯位/重複 | 新增 side_down/up/delete/breakpoint/cut/copy/paste/comment_add/comment_del/undo/redo/goto/find/replace/align/smartfix 全換原圖 |
| E29 | 截圖側欄順序（Go在查找前）＋分組分隔線；STRING62148僅定前14項 | 順序…查找/替換/對齊/智能糾錯/跳轉，無分隔線 | 改…撤銷/重做/跳轉到指定行/查找/查找並替換/對齊/智能糾錯；刪除/中斷點/粘帖/刪除注釋/重做/查找並替換後加分隔線 |
| E30 | bmp227（126×24）第2格循環箭頭；主截圖分類列底部 | 刷新=up綠上箭頭 | 新增 refresh.png（17×13）換上，提示改「刷新腳本列表」（MENU157） |
| E31–E32 | bmp151主工具列圖條 | 引導頁圖磚新建=folder_new19px放大4倍、錄製=record小圖放大3倍，模糊且錯位 | 改 main_new/main_record 放大3倍 |
| E33 | script_file.png=ico32 全透明（1024px alpha全0，實測） | 最近腳本清單 icon 不可見 | 改 main_new 縮半 |
| E34 | 同上 | 編輯器右側屬性樹「基本」群組 icon 全透明32px佔位 | 改 main_new 縮半（未動樹格版面） |
| E35 | 同上 | 手風琴/普通視圖類別資料仍指向全透明圖 | 資料改 main_new 縮半，避免日後接線踩雷 |
| E36 | 主截圖底部連結 icon 約16px | 一律 subsample=2：命令大全變7×8、官方教程24px | 逐圖倍率 monitor3/list_add1/interface1/rail_script3/home2 |
| E37 | qm_icons cache key 不含 Tk 實例 | 多個 Tk root 時可能拿到已銷毀解譯器的 PhotoImage | cache key 加 master.tk id；模組說明補圖條來源與192色鍵規則 |

未換（記錄）：bmp236（126×24）為屬性面板保存/恢復原圖（含文字），現行 _gray_icon 執行期轉灰階；
因屬性面板像素版面保護未動，待整合決定。bmp128/bmp232 為黑白遮罩不可作彩色 icon。
qm_designer.py 標籤控件仍用全透明 script_file（非本領域檔案，待該工人處理）。

## 二、UI 文字/工具提示（28 項）

| # | 證據 | 修正 |
|---|---|---|
| E38–E49 | STRING 32994/32995/32996/33006/32997/32978/32980/33019/32982/33050/33020/32981 | 編輯器工具列12鈕原無工具提示，逐鈕加原文提示（_BigButton tip） |
| E50 | 截圖保存右側小箭頭；MENU348 write 保存腳本/保存所有腳本 | 保存補下拉箭頭與選單（原僅打開/發佈有箭頭）；保存所有在編輯器內存本支並明說其餘由主視窗保存，不假裝全存 |
| E51 | STRING32996「保存當前腳本檔案（熱鍵Ctrl+S）」 | 補 Ctrl+S 綁定（原無） |
| E52–E60 | STRING 32857/32809/32810/32811/32812/32813/32814/32819/32815 | 主工具列9鈕 hover 於狀態列顯示原文提示 |
| E61 | DIALOG363「搜索命令」 | 全部命令分頁標籤「搜尋：」改「搜索命令」 |
| E62 | STRING32780「腳本 %s 已經修改，要保存嗎？」 | _confirm_discard 與 _close 統一原文（原自創文案） |
| E63–E64 | 現行 UI（變數查看/Go跳轉到指定行） | 學習中心兩處過時文字修正（變數監視→變數查看、底部調試列、Go/Ctrl+G） |
| E65 | STRING119「按鍵精靈」 | 主視窗托盤 tooltip「按鍵精靈9 — Python 復刻版」改「按鍵精靈」 |


## 三、whatsnew 功能缺口（12 項）

逐版核對（9.51→8.00）：線上服務（自動升級/會員/神盾/資源庫下載）維持本地降級明說；
界面控件系列屬 qm_designer、插件/引擎屬其他工人、抓抓屬 qm_tools，不在本領域重做。

| # | whatsnew | 原行為 | 修正 |
|---|---|---|---|
| E66 | 9.10 添加同名附件提示是否覆蓋 | 靜默覆蓋 | _attach_add 同名先詢問 |
| E67 | 9.31 釋放附件無法取消覆蓋 | 釋放/釋放所有靜默覆蓋同名檔 | 覆蓋前詢問，選否取消（釋放所有列出衝突檔） |
| E68 | 8.11 附件 BMP 預覽、9.21 預覽顯示修正 | 無預覽 | 附件面板加「預覽」鈕；PNG/GIF 用 PhotoImage，BMP未壓縮24/32bpp純Python轉PPM（raw bytes，實測base64不可），大圖縮小 |
| E69 | 9.10 調試標籤顯示「[調試]」；STRING62330 | 調試中標題不變 | 調試開始標題/標題列加「[調試]」，結束還原 |
| E70–E73 | 9.10 調試屏蔽自動縮進/智能糾錯/查找並替換/保存退出 | 調試中皆可執行改碼/關閉 | _debug_blocked 逐項攔截並於狀態列明說 |
| E74 | 9.50 自動聯想 Sub/Function 名；8.0 中文過程名 | 中文名打不出聯想（前綴僅英文）；Function 標「本腳本副程式」 | 前綴支援中文；Sub/Function/Event 分別標副程式/函數/事件 |
| E75 | 9.10 我的命令庫按 A~Z 排序 | 函數依檔案順序 | 資源庫函數清單 A~Z 排序 |
| E76 | 9.50 刪除我的命令庫放入回收站；MENU355 刪除 | 無刪除入口 | 資源庫加「刪除命令庫」，放入回收站（Windows SHFileOperationW ALLOWUNDO／Linux Trash／macOS .Trash），失敗不刪檔 |
| E77 | 8.0 選中2個腳本右鍵對比 | 列表 browse 只能選1支，右鍵還會清掉多選 | selectmode=extended；右鍵保留已多選；對比預設用選中的第2支 |

已核對存在、不重做：跳轉到行號Ctrl+G（9.50）、源文件視圖智能糾錯/自動補全不留尾空格
（9.50/9.31，程式路徑核對）、對比/備份/導入到當前分類/加密腳本導出與查看原始檔案
（MENU156）、自動保存、托盤任務管理器（主視窗已有；托盤選單在 qm_tools TrayIcon，
MENU250 無此項，跨檔待整合）、共享模式熱鍵（whatsnew 一行、無 STRING/對話框證據，
不編造行為，未做）、導入資源庫進度條（線上資源庫降級，未做）。

## 驗證

- py_compile：qm_editor.py／按鍵精靈9.py／qm_icons.py 通過。
- Xvfb 實拍 3 張：`anjian9_step12/截圖/audit12E_editor.png`（工具列12圖與原版截圖一致、
  保存箭頭、側欄原圖與分隔線）、`audit12E_main.png`（主視窗版面/屬性樹格未變）、
  `audit12E_attach_preview.png`（BMP 預覽藍圖正確顯示）。
- 冒煙：中文聯想 prefix=測試、matches=測試副程式（本腳本副程式）/計算函數（本腳本函數）；
  調試標題「按鍵精靈-我的腳本1 [調試]」；假調試中自動縮進/智能糾錯/保存退出皆攔截；
  _bmp_to_ppm 輸出 P6 60×40；工具列12鈕 icon 48×33 且提示齊全；側欄順序正確；
  主列表 selectmode=extended。
- test_engine.py：PASS 301 / FAIL 1（Step12A 儲存點ini鍵名，工人A進行中項目，非本領域）。
- 未驗證：Windows 真機回收站（SHFileOperationW）與托盤 tooltip、真機字體版面。


---

# Step12 工人F 清單：跨檔整合收尾（轉交 7 項）

基底 `anjian9_step12/`，承接 A–E 五份清單（239 項）轉交項。**共 7 項全做完**（同型合併計）。

| # | 轉交項（來源） | 證據 | 修正 | 檔案 |
|---|---|---|---|---|
| F1 | 編輯器高亮 KEYWORDS 缺 syntax 37 個、補全 capitalize 改壞拼字（C 未改） | syntax.xml `<KEYWORDS>` 141 個（qm_engine.SYNTAX_KEYWORDS）；實測舊補全 Keypress/Getcursorpos | KEYWORDS 改由 SYNTAX_KEYWORDS 產生（141）＋表外既有 15 字（While/Randomize/Preserve/ByVal 等，command.ini 有據）共 156；補全直接用原文拼字（KeyPress/GetCursorPos/LeftDoubleClickH），不再 capitalize | qm_editor.py |
| F2 | annotation 九色接線編輯器（A1） | 原版 annotation.xml 九色；load_annotation_colors(原檔) 與原硬編九色逐項一致（實測） | 刪除編輯器硬編清單，改 `load_annotation_colors(程式目錄/annotation.xml)`，缺檔退回原版九色；批註對話框下拉/色票/色塊全走此清單 | qm_editor.py |
| F3 | qm_designer 全透明 script_file（E 未換） | script_file.png 32×32 alpha 全 0（實測）；Step12E 其餘位置已改 main_new 縮半 | 標籤控件 icon 改 main_new 縮半（16px）；全專案已無 script_file 實際引用（僅註解） | qm_designer.py |
| F4 | bmp236 屬性保存/恢復原圖評估換上（E 未換） | bmp236 126×24＝兩格 63×24（24px 圖＋保存/恢復文字，192 色鍵）；chang 主截圖保存/恢復圖約 24px、列高 49 | **決定換上**：切 prop_save/prop_restore.png（192→透明）整格作標籤圖，取代執行期灰階 save/up（_gray_icon 移除）；列高 49、padx、右側樹格版面全不動，截圖確認位置不變 | 按鍵精靈9.py、image/prop_save.png、image/prop_restore.png |
| F5 | decode_text Big5→CP950 退路（C 未改） | 「按順序輸出數字序列號.Q」Big5 解 275 個 �、CP950 嚴格解碼 0 個；lib/鍵盤.qml ═=CP950 F9F9；66 範例+10 qml 全掃 | decode 候選 big5 改 cp950（超集，GBK 退路保留、評分擇一）；_encode_text 同步 cp950 存回造字區字。全掃 76 檔 � 總數 275+157→0；附帶修正 ∼→～（CP950 正確對映） | qm_script.py |
| F6 | 屬性面板 Repeat Type=1 垃圾值不照顯示（C 未改） | 實掃 66 範例：Type=1 共 6 支，Number=3954080×2、1943232333×2、1×2（新建預設） | 主視窗屬性面板＋編輯器屬性表單＋循環編輯對話框：Type=1 時次數清空（編輯器欄位停用），切回 Type=0/2 補 1；保存不覆寫原 Number（保留原檔值）；右側樹格原已不顯示次數 | 按鍵精靈9.py、qm_editor.py |
| F7 | qm_commands icon/helpfile/insertdialog 附加欄位接線（B 註） | command.xml 屬性：icon 332、helpfile 306、insertdialog 46、insertgui 5、分類 CDATA help 5（B41–B45） | 命令庫選取節點時底部幫助（desc）區末行顯示「插入對話框｜插入界面｜幫助主題｜圖示編號」，分類節點顯示 CDATA 說明；搜尋亦可查 helpfile/insertdialog；命令樹版面不動。icon 僅編號、無原圖對映證據，故只顯示編號不編造圖 | qm_editor.py |

## 驗證

- `py_compile`：qm_editor/qm_designer/qm_script/qm_engine/qm_tools/qm_commands/按鍵精靈9/test_engine 全過。
- `test_engine.py`：**PASS 320 / FAIL 0 / SKIP 0**（317＋F 新增 3 項：CP950 解碼、編輯器關鍵字拼字/批註九色、設計器標籤 icon）。
- xvfb 截圖 `anjian9_step12/截圖/audit12F_{main,editor,annotation}.png`：主視窗 bmp236 保存/恢復原圖就位、QQ消息發送器（Type=1/1943232333）循環次數空白；編輯器選 KeyPress 幫助區顯示「插入對話框：Keybd.KeyPress｜幫助主題：qm.KeyPress｜圖示編號：006」、補全 KeyP→KeyPress/KeyPressH/KeyPressS、編輯器 Type=1 次數欄空白停用；批註對話框九色色票正常。
- 未驗證：Windows 真機字體/DPI 下 bmp236 與樹格對齊；annotation.xml 放在程式目錄時的實際載入（解析器已以原檔實測，編輯器預設九色與原檔一致）。

## 未做（無證據，不編造）

- command.xml icon 編號（000/003/006…）對應原圖檔無對映證據，未把編號換成樹節點圖示，僅文字顯示。
- C 清單另轉交「普通視圖 VBS 塊逐行標記」不在本次 7 項內，未動。

---

## 附錄：反編譯修正清單3.md

# Step13 反編譯修正清單3

總數 **200+ 項**（優先項1組＋B56＋C37＋D53＋E/F/G/H/I/J/K/L/M/N UI與功能組），每項引用證據、無證據不改；推定/降級明標。test_engine PASS 401/FAIL 0。截圖42張在 截圖/audit13*。

## 優先項：整個關閉停止腳本（chang實測）
證據 MENU250 托盤「關閉按鍵精靈 id=32859」。根因：舊 _close 只送停止不join、卡MessageBox等待執行緒殘留、編輯器調試/錄製/抓抓未停。修：shutdown_engine_threads 共用（stop+join主/BeginThread子執行緒、pump GUI、重送stop防競態）、_closing封鎖再啟動、取消定時/自動保存、熱鍵/托盤join、停錄製hook/抓抓跟隨/編輯器調試/備份、托盤同路徑、小精靈同理、殘留強制結束兜底。測試新增6項，xvfb整合0.03秒全停 residual=[]。Windows真機托盤/hook時序未驗證。

## B STRING/DIALOG/抓抓/錄製/小精靈/幫助 56項
抓抓右鍵MENU378、放大鏡置前同步DIALOG377、幫助原文DIALOG285/293/289/292/290、隱藏捕抓資訊STRING62100、偏移坐標62111、取色狀態62102、找圖找色方向62131/相似度同步/框選提示62159/路徑錯誤62136/62161/生成複製62132、圖像起點終點大小DIALOG289、畫布右鍵62114等、保存詢問62156、未命名.bmp62157、區域起始62103、句柄熱鍵62109、視窗樹MENU412、滑鼠形狀62127；錄製紅點DIALOG167、剪下板61895、清空確認STRING116、軌跡逐點MENU159、UserVar群組DIALOG266、勾選說明DIALOG185、MsgBox確定/Esc DIALOG100；小精靈錯誤#1015 STRING61926、腳本清單DIALOG352、自動執行勾選、使用說明模板62182、連結62182/商業、顯示方式62170、背景圖62168、圖示62188、托盤圖示62223、廣告條/百寶箱/類型/標籤、商業附加/驗證#1008/#1003、免費協議62213、100上限62326、勾選說明；插件幫助182全覆蓋、精確比對、幫助用語STRING108、關於icon DIALOG100、升級勾選DIALOG1003、命令大全搜說明DIALOG363、新建說明STRING32963。

## C 引擎/命令/翻譯/格式 37項
連續比較whatsnew9.10、Equ STRING61937、Option Explicit command.ini、LockMouse自動解除、FindPicEx透明色STRING61933、Split compare、MonthName/WeekdayName/DatePart/DateDiff週參數、Exp溢位、RGB夾值、Space/String負長；翻譯Private/Public/Class/Property/Option Explicit/多行註釋/Lib無括號/裸關鍵字/Date裸寫/Set物件/InputBox/MsgBox回傳/Randomize種子/End連寫；Comment尾點讀寫、DropList引號切分、UserVar註釋；FindPicEx模板、InputBox模板。

## D 插件/設計器/編輯器/icon 53項
設計器工具箱16控件原圖bmp381切片（qui_*.png，192色鍵）、組合框/圖像、605x246夾限、重名改名whatsnew、屬性夾限/改名驗證、Event區塊、控件事件、熱鍵擷取、圖像預覽、新建標題/循環時分秒；插件File長度/CopyFile/CreateFolder/WriteINI/SetAttrib/SetSc/Size/GetTextEx/ShowScrTXT/Beep/Play/IsOnline/Web三項值域/錯誤訊息；編輯器插入不轉字、返回值剝除、底部notebook參照、設置中斷點MENU139、幫助用語、內部詞清除、icon cache/路徑穿越。

## E 影片1：捲軸+連續捲動基本命令
六區連續捲動細捲軸、控制表單（IfColor P1/循環/運算式/跳轉標記/停止）、顏色表單（座標圖示/GetColor綠字）、全部命令虛線樹+搜索+參數表單+幫助表格捲軸、全域細捲軸滾輪。證據 video_frames f001-f019、allcommands截圖、DIALOG151/1004、STRING160。

## F 設計器照截圖
工具箱17項、頂部預覽/設置界面+編輯工具列、畫布605x246標尺最佳尺寸、右屬性Form1/基本/位置/其他背景F0F0F0/回應事件、底部幫助捲軸。

## G 附件頁照截圖
全頁、工具列添加/刪除/刪除所有/釋放/釋放所有灰階停用、檢視模式MENU256、列表捲軸、右預覽無預覽、須知兩條原文、幫助連結。

## H/J 小精靈製作+強化
橫幅bmp458、基本/更多分頁、腳本列表序號路徑、右側圖示鈕、啟動後N秒自動執行、默認中止F12、使用說明捲軸、歷史記錄；多腳本打包、PyInstaller優先單exe（環境無→zip+build_elf.bat明說）、runner多腳本選單/倒數/中止熱鍵/說明/關閉停腳本。誠實：原版原生exe，我們PyInstaller體積大需Windows打包。

## I 神盾
證據MENU264六型id32870-32875、STRING32819/32762/61935/61980/62351、DIALOG203註冊。靜態查證：CreateServiceA/StartServiceA/DeviceIoControl匯入、\hknm_tmp.sys、qmacro\shield\、\\.\hkSymbolicLink、mouclass/kbdclass——原版內核驅動，純Python無法複刻。用戶態降級：青銅標題隨機、白銀+DACL拒絕TERMINATE/VM_WRITE、黃金+看門狗互守+隨機檔名（層級對應推定/自訂明標）、反偵錯提示、引擎異常重啟、上次型號記錄。限制：管理員/內核反外掛仍可關閉。

## K 編輯器下拉選單
打開▾七分類資料夾子選單、保存▾保存/保存所有磁碟圖示、發佈▾MENU348五項圖示。

## L 編輯器多分頁（影片2）
分頁列紅×/捲動箭頭、新建自動命名遞增、切換屬性同步、關閉確認、保存所有、腳本資訊語法檢查通過原文、六分類收合。

## M 抓抓影片3
放大鏡獨立懸浮窗、圖像頁截取/處理分頁/範圍0,0-800,600/截屏上下張/PrintScreen綠字、句柄頁拖動F8/複製/客戶區/測試隱藏顯示置前/視窗樹捲軸、找圖找色測試獨立窗四分頁/500毫秒/結果紅字/開始測試藍鈕/intX intY。

## N 補未做到功能
Web22 Html方法CDP實作（ClearHistory無API明確報錯）、Sys.GetProcessID推定、Media.OCR降級模板/WinRT未驗證、qmn自有格式不互通明說、H/S掃描碼+擬人延遲非真硬件、FindPic相似度公式推定對齊STRING61933。

## 未做/未驗證
Windows真機（熱鍵/模擬/後台/錄製/托盤/DACL/看門狗/CDP真Chrome/WinRT OCR/掃描碼）；小精靈exe需Windows PyInstaller；神盾內核保護無法複刻；qmn與原版不互通；ClearHistory做不到；OCR中文降級。

---

## 附錄：反編譯修正清單4.md

# 反編譯修正清單4（Step14）

共 **354 項**（G範例54支按分類合併計22項；逐支計則404項）。每項引證據，推定/降級明標，禁編造。

- A Help/Importer/update/wqm/STRING：24項
- B lib qml/plugin ini：30項
- C DIALOG/MENU/主編輯器：34項
- D qmacro.ini/annotation/ini：26項
- E 66範例行為/引擎：28項
- F 抓抓/錄製/設計器/附件：37項
- G 影片4主視窗/範例Enable=0：22項
- H 影片5設計器全控件：36項
- I UI逐像素量測：43項
- J 影片6/7編輯器：46項
- K 整合接線：28項


---

## A Help/Importer/update/wqm/STRING（24項）

# Step14 工人A 清單4：Help / Importer / update / wqm 靜態字串 + STRING 未用對應

- 範圍：只改 `qm_help.py`、`qm_translate.py`；新增 `test_audit14A.py`、截圖 `截圖/audit14A_beginner_help.png`。
- 證據：`evidence/original/QuickMacroPortable/{Help,Importer,update,wqm}.exe` 僅靜態解析（`strings` ASCII/UTF-16 + PE 資源 STRING/DIALOG/MENU lang 1028 自寫解析器），未執行、未用 Wine；`evidence/decompile/main_dialogs.txt` STRING；`qmacro.ini`、`annotation.xml`（Big5 解碼）。
- 前三輪已 grep 確認不重複：BeginnerHelp/Importer 嚮導/PatchUpgrade/WQM 關於與模式/STRING62224/62104-62117/HELP_TOPICS 路徑此前皆未入實作（61892 小技巧編輯器已用，本輪不重複計）。
- annotation.xml 核對（不計項）：九色 ff00ff/變量、ffaa00/常量、0066ff/過程、007777/自定義1、770077/2、777700/3、55aa55/4、aa5555/5、5555aa/6 與 `qm_tools/qm_script.ANNOTATION_COLORS` 逐項一致，無需修正。
- 總數：**24 項真修正**。推定處明標「推定」。

| # | 證據出處 | 修正內容 |
|---|---|---|
| 1 | Help.exe 表單 Big5 標題（0x2e4df/0x2e697/0x2e84d）+ 主 STRING 62224 | 新增 `BEGINNER_HELP`：標題「按鍵精靈-新手幫助」、三主題「什麼是小精靈？/官方視頻教程/按鍵會員有什麼好處？」（此前完全缺失） |
| 2 | Help.exe UTF-16 URL×3 | 三主題 URL 入 `BEGINNER_HELP.urls`：zy.anjian.com/videomanual、vrbrothers mymacro.htm、bbs tid=113817；主題↔URL 對應為推定（視頻教程↔videomanual 明確，其餘二者推定） |
| 3 | Help.exe UTF-16 `\\qmacro.ini/BeginnerHelpShow/NewShowState` + qmacro.ini `[BeginnerHelpShow] HelpShowState=1/NewShowState=1` | `beginner_help_defaults()` 預設皆 True；`show_beginner_help()` 勾選存 `qmacro_py.ini` 同區段同鍵（勾選顯示文字無證據，UI 標「推定」） |
| 4 | Help.exe VS_VERSION（anjian / 1.00）+ ShockwaveFlash 控件/LoadMovie | 版本/公司入字典；註明原版內嵌 Flash、本復刻改連結開啟為降級（推定對應） |
| 5 | Importer STRING 101–118 全表 | 新增 `IMPORTER_STRINGS` 原文全表（含 STRING102 原版錯字「按鍵8QMScript」保留並加註） |
| 6 | Importer DIALOG 130/132/133（400×214） | `IMPORTER_WIZARD`：嚮導三步標題、歡迎文（.txt/.Q/.qml）、增加腳本/增加資料夾/移除/全部移除、正在導入/導入完成/查看日誌檔 |
| 7 | Importer DIALOG 100 + VS_VERSION 1.1.0.9541 | 關於 Import：Import 1.0 版、版權所有 (C) 2010、QMacro's macro importer. |
| 8 | Importer STRING 102 + ASCII `/CURRENTFOLDER`、`/IMPORT`、`/INSTALL` | 新增 `parse_importer_args()`：/?、/file:、/install、/import:、/currentfolder，大小寫不分 |
| 9 | Importer STRING 105–112/110/111 + ASCII `Import.log`、84 個 `-` 分隔線、`%d/%d` | 新增 `format_import_log()`：開始導入/不用轉換/==>轉換/轉換失敗/不能識別/成功導入+用時毫秒+成功失敗條數/導入完成/分隔線 |
| 10 | Importer STRING 114 vs 主 STRING 61927 | `importer_conflict_text()` 並註明語意差異：Importer「忽略」=放棄導入當前腳本，主程式「忽略」=覆蓋，不可混用 |
| 11 | Importer STRING 103/104/113/115/116/117/118 | 檔案篩選（指令檔 *.txt;*.Q、命令庫 *.qml）、未選檔/成功/不存在/失敗/拖放與按兩下提示入字典供接線 |
| 12 | Importer ASCII `Syntconv.dll ConvertScriptFile/SetNotifyHwnd`、`RefreshMacroList`、`IMPORTERRUNING/VxQMRunning`、TortoiseMerge `/base:/theirs:` | 轉換引擎/通知刷新/單例偵測/對比工具記錄於 `IMPORTER_WIZARD`（後二者用途為推定） |
| 13 | update.exe STRING 105（唯一中文訊息） | `UPDATER.error`「發生錯誤，檔更新失敗。」此前缺失 |
| 14 | update.exe ASCII `PatchUpgradeProfile.INI`、`update\\`、`.bak`、`Files/MainAppName`、`QMRunning`、`"%s%s" -%s` + VS_VERSION 1.0.0.1/(C)2013 | `UPDATER` 全記錄；QMRunning 與重啟命令格式用途標推定 |
| 15 | 主 STRING 62104/62105/62106/62107/62117/117（未用） | `UPGRADE_MESSAGES` + `upgrade_status_text()`：離線/有新版/已最新/#1027 升級檔出錯/下載完畢/下載錯誤，未知狀態回 STRING105 |
| 16 | wqm DIALOG 241 + STRING 128 | `WQM` 關於：關於WQM、版本號 1.20.691、WQM 1.20、Copyright 2009-2012 +「WQM（網頁按鍵精靈）是按鍵精靈旗下作品」 |
| 17 | wqm .rdata UTF-16 URL×6 + STRING 110/208 | index/help/getscript/navi + 百度/穀歌搜索 URL 與「點這裡用 百度/穀歌 搜索」 |
| 18 | wqm STRING 149–151 + MENU 190/249 | 模式瀏覽/開發/運行；並保留 MENU249「調試模式」與 MENU190「開發模式」兩處原文差異（`tray_modes`），不擅自統一 |
| 19 | wqm .rdata 綁定模板原文 | `WQM.bind_template` + `wqm_bind_script()`：`ProcessID=Plugin.Web.Bind("%s.exe")/Delay 2000/If ProcessID=0…EndScript` |
| 20 | wqm .rdata `GetMacroList/RunMacro/AddMacroContent/RefreshMacroList`、`WQM.ini`、`picker.exe` + MENU215 抓點抓色 | IPC 名/設定檔/picker 入 `WQM`（picker 對應抓點抓色為推定） |
| 21 | wqm STRING 109/119/123/127/137–143/61491 | `WQM.messages`：WQM正在運行/沒有運行/資訊提示/腳本開始停止/下載完成失敗/等待載入/先綁定目錄/綁定失敗/腳本名不能為空 |
| 22 | wqm DIALOG 216 設置錄製模式 | `WQM.record_modes`：網頁模式（HTML 元素、FLASH 無效）/模擬模式（鍵鼠、支援最小化後臺）說明原文 + 記錄鍵盤操作/滑鼠點擊/滑鼠軌跡 |
| 23 | 主 STRING 62059/62063–62072/62074/62075/62077–62079/62109–62113/140（未用） | `HELP_TOPICS` 22 項：intro、鍵盤/滑鼠/控制/其他/VBS/插件/找色找圖 howtouse+example、神盾/設置/Flash教程/附件/取坐標/模擬方式手冊路徑、qmacro.chm |
| 24 | 主 STRING 108 全表 + STRING 62060 中鍵雙擊 | `qm_translate.NORMAL_VIEW_TEMPLATES` 77 條全表（此前散用無稽核表）；修 bug：`MiddleDoubleClick/H/S` 此前被誤譯「調用副程式」，現譯「〈滑鼠〉中鍵雙擊」且 `parse_editable/build_editable` 支援 |

## 驗證
- `python3 test_audit14A.py`：**PASS 27 / FAIL 0**（獨立可跑）。
- 截圖：`截圖/audit14A_beginner_help.png`（xvfb-run 實拍 `show_beginner_help`）。
- 待整合（非本工人檔案）：主視窗新手幫助入口接 `show_beginner_help`；導入嚮導/升級/WQM 資料供主程式與工具接線。


---

## B lib qml/plugin ini（30項）

# Step14 清單4_B（工人B：lib/*.qml + plugin/*.ini）

範圍：`lib/*.qml` 10 檔函數逐個核對實作（qm_commands 內建庫目錄）、
`plugin/*.ini` 17 檔參數名稱/預設值/順序逐項核對 PLUGIN_UI 與插件實作簽名。
只改 `qm_plugins.py`、`qm_commands.py`；新增 `test_audit14B.py`（PASS 43/FAIL 0），
既有 `test_engine.py` PASS 401/FAIL 0。
證據路徑下稱 `lib/`、`plugin/` = `evidence/original/QuickMacroPortable/{lib,plugin}/`；
範例 = `evidence/original/QuickMacroPortable/QMScript/`。前三輪清單已 grep，
以下不重複（PLUGIN_UI 本體、182 方法顯示、ByRef 等為前輪成果，本輪只修其
插入合法性、順序與命令樹同步、實作預設/簽名變體）。
推定/降級逐項明標；無證據不編造數值。

## 一、lib/*.qml 內建命令庫（10 庫 47 函數）

原「我的命令庫」節點 children 為空、qm_commands 無任何 lib 函數資料。
新增 `BUILTIN_LIB_FUNCTIONS` 目錄 + `builtin_lib_commands()`，並補齊
「我的命令庫」子節點（10 庫/47 函數）。Function 插入賦值形式
`變量名=Lib.庫.函數(參數)`、Sub 插入 `Call Lib.庫.函數(參數)`，
參數名與順序照 qml 宣告原文。

1. **API.qml 6 函數**：查找窗口句柄（窗口類名，窗口標題）Function、
   激活窗口並置前（窗口句柄）、設置窗口透明度（窗口句柄，透明度 0~255）、
   設置窗口鼠標穿透（窗口句柄）、取消窗口設置（窗口句柄，模式 0/1）、
   運行程序（程序路徑），後五者 Sub。證據：lib/API.qml 各宣告與例子註解。
2. **圖像.qml 2 函數**：查找屏幕圖片數量（左坐標，上坐標，右坐標，下坐標，
   圖片路徑，相似度）Function、無限屏幕截圖（左坐標，上坐標，右坐標，
   下坐標，保存圖片路徑，文件格式）Sub；後者內部呼叫
   Plugin.Pic.PrintScreen 參數序與 Pic.ini 一致。證據：lib/圖像.qml。
3. **文件.qml 7 函數**：讀取指定行文本內容（文本路徑，行數）Function、
   刪除指定行文本內容（文本路徑，行數）、替換指定行文本內容（文本路徑，
   文本內容，行數）、插入文本內容到指定行（文本路徑，文本內容，行數）、
   遍歷指定目錄下所有文件名（文件夾路徑）Function、遍歷指定目錄下所有
   文件夾名（文件夾路徑）Function、判斷文件夾是否存在（文件夾路徑）
   Function。證據：lib/文件.qml（遍歷文件名函數體回傳賦值名有編碼缺字，
   目錄以宣告名為準）。
4. **測試.qml 5 函數**：移動（a,b）、Yidong(a,b)、連接（a,b）Sub、
   加法（a,b）Function、彈出窗口（）Sub。證據：lib/測試.qml；
   範例命令庫調用演示.Q 以 Lib.測試.移動 呼叫。
5. **窗口.qml 2 函數**：得到鼠標在窗口上位置（）Function（內部
   Plugin.Window.MousePoint + GetClientRect，參數序合 Window.ini）、
   彈出對話框（提示內容，等待時間，提示標題，顯示樣式）Function。
   證據：lib/窗口.qml。
6. **算法.qml 13 函數**：結構數組排序（數組，返回類型 0全部/1最小/2最大）、
   提取字串符中所有數字（字符串）、提取漢字拼音首字母（中文漢字）、
   中文漢字轉拼音（中文漢字）、隨機字符串（位數）、隨機數字串（位數）、
   隨機取姓名（）、得到字符串中字母的數量（字符串）、十六進制轉十進制
   （十六進制字符串）、洗牌（字符串內容）、判斷是否在一條直線上
   （起點x/y，終點x/y，判斷點x/y）、角度計算（中心點x/y，移動點x/y）
   皆 Function，乘法表生成器（）Sub。證據：lib/算法.qml 各宣告/例子。
7. **系統.qml 1 函數**：結束進程（映像名稱）Sub（WMI Terminate）。
   證據：lib/系統.qml。
8. **網游.qml 4 函數**：前台喊話（數組內容，每句間隔秒，循環時間秒）、
   方形漸開線（中心點x/y，兩點間距離，圈數）、圓形漸開線（中心點x/y，
   兩點間距離，遞增半徑，圈數）、橢圓漸開線（中心點x/y，兩點間距離，
   橫坐標範圍），皆 Sub。證據：lib/網游.qml。
9. **網絡.qml 4 函數**：獲得網頁源文件（網頁地址）、獲得外網IP地址（）、
   發送郵件（你的郵箱帳號，你的郵箱密碼，發送郵件地址，郵件主題，
   郵件內容，郵件附件）、獲取網絡時間（），皆 Function。
   證據：lib/網絡.qml。
10. **鍵盤.qml 3 函數**：鍵盤組合鍵（鍵盤碼，模擬方式 0普通/1硬件/2超級）、
    鍵盤按鍵組（鍵碼組，模擬方式，毫秒延時）、KeyList（鍵碼組，模擬方式，
    毫秒延時），皆 Sub；內部 Plugin.Sys.GetTime 計時合 Sys.ini。
    證據：lib/鍵盤.qml。

## 二、plugin/*.ini 順序/名稱同步到命令樹與 PLUGIN_UI

11. **插件命令樹方法順序改照 ini**：原樹 File 以 OpenFile 起、Sys 以
    GetTime 起、Bkgnd 以 LeftClick 起、Media Play 在 Beep 前、Memory
    讀取類在優先級前、Office CloseXls 在 ReadXls 前、Web 順序散亂等，
    17 分類方法順序全數改依 plugin/*.ini 簽名出現序（經 PLUGIN_UI 核對）。
    證據：plugin/*.ini 各檔行序。
12. **刪除命令樹 RGBToColor 節點**：Color.ini 無此簽名，合併 RGB 為
    GetRGB（把紅綠藍份量轉化為顏色RGB值）；實作別名保留相容。
    證據：plugin/Color.ini。
13. **分類名三處照 ini**：Memory「內存插件」→「內存/進程插件」、
    GetSysInfo「系統信息插件」→「獲取系統信息（兼容老版本，不推薦使用）」、
    BkgndColor 補「（兼容老版本，不推薦使用）」。證據：plugin/Memory.ini、
    GetSysInfo.ini、BkgndColor.ini 首行。
14. **Window.CloseEx 順序與中文名**：PLUGIN_UI 原置於 Close 之後且名
    「關閉窗口」；ini 順序為前段退出/關閉、SendKeyUp 之後完全關閉，
    改移至 SendKeyUp 後、名「完全關閉窗口」。Close=退出、CloseEx=完全
    關閉為依 ini 順序與 DLL 兩方法對映（**推定**，同前輪標明）。
    證據：plugin/Window.ini。
15. **Color.FindMutiColor 說明模板**：ini 另有一行說明「…從指定區域…
    左上往右下，多點特徵串$6，相似度$7」，原 PLUGIN_UI 說明缺方向，
    補齊；FindMutiColorEx 說明 ini 右值未譯（GBK 殘留），維持繁體
    「查找方向$8」照其簽名。證據：plugin/Color.ini。
16. **File.ReadFileEx 說明用字**：「讀取文件$1裡的所有內容」→ ini 原文
    「讀取文件$1里的所有內容」。證據：plugin/File.ini。
17. **PLUGIN_UI 插入格式非法字元 8 處**：ini 簽名說明文字直接進插入會成
    非法語法，改合法占位/範例預設（簽名顯示仍照 ini）：GetRGB
    (R<10進制>,…)→(R,G,B)、SetAttrib（讀/寫/顯示/隱藏）→"讀"、
    ExitOS(0註銷、1關機、2重啟）→模式占位（不預設 0 註銷免誤執行）、
    Window.Top（置頂/取消）→0（0=置頂，全面測試.Q）、Msg.ShowScrTXT
    字體<16進制>顏色→"0000FF"（範例色）、Media.Play 音樂<wav,mp3,mid>
    路徑→"音樂路徑"（原含逗號會拆成多參數）、Memory.SetProcessLive
    進程等級1-6→進程等級、Web.Refresh（正常刷新/強制刷新）→0
    （0=正常，Web.ini）。證據：各 plugin/*.ini 簽名 + 範例全面測試.Q。
18. **命令樹插入參數名/預設修正 10 處**：File.DeleteFolder 目標文件夾→
    "目標文件"（File.ini）、GetFileLength "目標文件"→"文本內容"
    （File.ini 簽名）、SetAttrib 未引號變量→"讀"、Window.Top 置頂或取消
    變量→0、Web.Refresh 模式→0、Media.Vol（音量值）→50（範例
    Vol(50)）、Media.Beep（音頻頻率，時間）→(523,200)（範例首音）、
    Color.GetPixelColor 模式→0、Memory.FindBinary 改值→改值要大於等於1
    （Memory.ini 第 7 參數名）、Msg.ShowScrTXT 左/上/右/下/字體顏色→
    ini 全名+"0000FF"。證據：各 plugin/*.ini、範例多媒体Media插件.Q。

## 三、插件實作簽名/預設值修正（qm_plugins.py）

19. **區域座標反向正規化**：Color/ColorEx/Bkgnd/Pic 找色/多點/形狀/
    找圖/計數原以原 x1/y1 加偏移，傳（右下，左上）時 backend 交換擷取
    但回傳座標錯誤；新增 `_region()` 先交換。證據：plugin/Color.ini 等
    簽名為左上/右下，backend.capture_region 交換行為（qm_win32）。
20. **相似度夾值與預設統一**：新增 `_sim()` 夾 0~1（傳 90 百分比不再
    當精確比對）；CountColor/FindMutiColor/FindShape 省略相似度原預設
    1.0、其餘模糊類 0.9 不一致，統一 0.9（**推定**，比照基本命令
    FindColorEx/FindPic 模板 0.9；範例皆給全參數，CountColor 範例為 1）。
    證據：plugin/Color.ini、ColorEx.ini、範例顏色Color插件.Q。
21. **ColorEx 截圖快照有狀態化**：PrintScreen 原只擷取回 1、Free 無作用、
    後續找色仍即時擷取；改存快照、回遞增圖片下標（起始 1，**推定**）、
    FindColor/FindMultiColor/FindShape/FindPic 以快照裁切（快照外補黑，
    **推定**）、Free（可帶下標參數，範例/測試寫法）釋放後回即時。
    證據：plugin/ColorEx.ini「屏幕範圍截圖［圖片下標］」「釋放屏幕截圖信息」。
22. **Color.GetPixelColor 模式參數**：原忽略第 3 參數；ini 僅列「模式」
    無取值、範例未用，省略/0 一般取色，非 0 明確提示降級同 0
    （**推定/降級**，不編造模式語意）。證據：plugin/Color.ini。
23. **Color.GetRGB 分量夾值**：原 &0xFF 繞回（256→0），改夾 0~255
    （**推定**，比照 VB RGB）。證據：plugin/Color.ini
    「R<10進制>,G<10進制>,B<10進制>」。
24. **File.WriteFileEx 句柄變體**：範例獲取窗口信息.Q
    WriteFileEx(fileHandle,...) 第一參數為 OpenFile 句柄，原實作當路徑
    建立名為句柄數字的新檔；改數值且為已開句柄時寫入該檔案。
    證據：範例獲取窗口信息.Q、plugin/File.ini 追加說明。
25. **File.WriteLine 行尾不重複**：內容已帶 \r\n 時原再補一行尾多一空行，
    改僅未帶行尾才補（同 WriteFileEx 既有作法）。證據：plugin/File.ini
    「向文件$1寫入一行文本$2」。
26. **File.WriteINI 重複鍵去重**：同小節重複鍵原全數改寫保留多筆，
    ReadINI 取第一筆易讀舊值；改只保留第一筆更新值。
    證據：plugin/File.ini WriteINI/ReadINI 簽名。
27. **Office.ReadXls/WriteXls 路徑參數變體**：全面測試.Q
    WriteXls(1,1,1,Text,XmlPath)/ReadXls(1,1,1,XmlPath) 末參數為文件
    路徑，原實作忽略會讀寫先前開啟檔；改與目前開啟檔不同時先 OpenXls。
    證據：範例全面測試.Q、plugin/Office.ini 基本簽名。
28. **Memory 移動步長值域**：Find8/16/32Bit/FindString/FindBinary 步長
    0/負數原默默改 1，改明確報錯且驗證先於 Windows 檢查；省略預設 1
    （**推定**）；ReadString 長度省略預設 255 註明推定。
    證據：plugin/Memory.ini「移動步長」「長度」。
29. **Media.Vol 值域/Beep 預設明標**：Vol 超 0~100 原默默夾值，改明確
    報錯（值域**推定**，範例 Vol(50)）；Beep 省略頻率 800/時間 200
    註明**推定**預設（ini 無預設，範例皆給全）。
    證據：plugin/Media.ini、範例多媒体Media插件.Q。
30. **Pic.FindPic 別名定位明標**：Pic.ini 僅列 PrintScreen，實作
    FindPic/FindPicEx 為別名擴充，註明推定簽名且不列入 PLUGIN_UI；
    區域/相似度同第 19/20 項正規化。證據：plugin/Pic.ini 僅一法。

## 未做/待整合（誠實清單）

- **專案 lib/ 缺原版 10 個 qml**：目前僅常用函數.qml，Lib.API.查找窗口句柄
  等插入後執行需 lib/API.qml 等檔案存在（引擎 _LibNamespace 以
  Import 名稱.qml 載入）。複製原版素材非本工人檔案所有權
  （只改 qm_plugins.py/qm_commands.py），待整合者將
  evidence/original/QuickMacroPortable/lib/*.qml 複製進專案 lib/。
- ColorEx 快照語意（下標起始、快照外補黑、Free 帶參數）與
  GetPixelColor 模式、相似度省略預設、Beep/Vol 值域皆推定/降級，
  原版 DLL 未執行驗證，待 chang Windows 真機確認。
- Pic.PrintScreen 存 .jpg 仍為 BMP 內容降級（既有 trace 提示），
  本輪未改；Window Close/CloseEx 對映仍為推定（第 14 項）。


---

## C DIALOG/MENU/主編輯器（34項）

# Step14 工人C 清單（DIALOG tab/預設/標題、MENU 未接線、主視窗/編輯器截圖差異）

- 範圍：只改 `按鍵精靈9.py`、`qm_editor.py`；新增 `test_audit14C.py`、本清單、截圖 `截圖/audit14C_*.png`（5 張）。
- 證據：`evidence/decompile/main_dialogs.txt`（MENU/DIALOG/STRING）、`evidence/ui_ref/main_original_chang.png`、`editor_original_chang.png`、`editor_mouse_chang.png`、`editor_open_menu_chang.png`、`editor_save_menu_chang.png`、`editor_publish_menu_chang.png`。不重複前三輪清單項目；推定明標。
- 總數：**34 項**。

## 主視窗 `按鍵精靈9.py`

1. **循環執行對話框修復（DIALOG 136）**：舊版引用不存在的 `self._prop_repeat_type/_prop_repeat_num`（屬性面板已改 `_prop_state`），點擊即 AttributeError；改讀 `_prop_state`，版面照模板「我想讓這些動作」＋循環 N 次/循環到按中止鍵為止/循環一段時間（小時/分鐘/秒直列）＋右側直列「確 定/取 消」，tab 序＝單選→次數→單選→時/分/秒→確定→取消，預設焦點依模式、Enter 確定、Esc 取消，0 值警告 STRING 112。
2. **設置「預設值」完整重置（DIALOG 237）**：舊版漏重置腳本目錄/介面主題/全部停止與全部中止擷取框/普通視圖代碼顏色/編輯器字體；補齊（全部中止重置為空白，見第 4 項）。
3. **設置/字體對話框 tab 序與鍵盤（DIALOG 237/238）**：底列視覺序預設值→確定→取消（模板 x=225/290/354），舊版 pack(side=right) 使 tab 序與視覺相反；加 Esc 關閉、預設焦點分頁列；字體對話框確定→取消、Enter/Esc、預設焦點確定。
4. **全部中止熱鍵預設空白（主原圖）**：舊版自創 F11（證據無 F11），原圖主視窗屬性面板「全部中止熱鍵」為空白；預設改 0/空白，未設定不註冊全域熱鍵，設置/屬性面板/HELP 同步，保存不再強制回填 122。
5. **主視窗截圖差異（main_original_chang.png）**：工具列標籤「發佈 ▾/神盾 ▾」改「發佈/神盾」（原圖小三角在 icon 旁、不在文字內）；右上設置/反饋、底部官網/論壇去除按鈕框（highlightthickness=0，原圖純文字）；有效勾選字形 ☑→✓（替代字體下 ☑ 近空白框，與原圖藍勾不符）。
6. **MENU 436 幫助選單原文**：幫助(&H)/按鍵精靈官網/按鍵精靈論壇/分隔線/關於 (&A)...（含 underline）；查看選單「刷新」改「刷新腳本列表」（MENU 156/157 原文）。
7. **未選腳本提示（DIALOG 553）**：改原文「您未選中腳本，請選中一個腳本再重試。」（舊版自創「請先選擇一個腳本！」）。
8. **導入腳本 tab/焦點（DIALOG 192）**：預設焦點腳本內容框、Esc 關閉，tab 序＝內容→導入檔案名→讀取剪貼板→讀取腳本檔案→瀏覽按鍵網→導 入 腳 本→取 消（底列視覺序）；檔案已存在對話框預設焦點安全選項「終止」、Esc/Enter 同終止。
9. **分享腳本源碼複製/存檔目前內容（DIALOG 184）**：文字框可編輯但舊版複製/存檔用開啟時原文；改用目前內容，加 Esc、tab 序與預設焦點。
10. **對比腳本補關閉鈕**：舊版無關閉按鈕（只能按 X）；補「關閉」、Esc、預設焦點對比下拉、tab 序。
11. **備份腳本鍵盤（DIALOG 272）**：備份中 Esc＝取消本次備份、完成後 Esc/Enter＝OK 關閉；預設焦點取消鈕、完成後焦點移 OK。
12. **定時運行預設/驗證**：預設焦點延遲分鐘並全選、Enter 確定、Esc 取消、tab 序；每日時/分超出 0-23/0-59 明確警告（舊版 mktime 靜默進位）。
13. **屬性熱鍵擷取對話框鍵盤**：預設焦點確定、Enter 確定、Esc 取消、tab 序擷取框→確定→取消。
14. **腳本工作管理員接線（DIALOG 597/STRING 62281/62283/62293/62256/62265/62267）**：補「運行選中的腳本」（舊版未接線），按鈕文字照 STRING 原文（去自創符號前綴）、狀態「暫停/運行中」、刷新；Esc 關閉、預設焦點清單。
15. **刪除工具對話框**：tab 序清單→刪除→取消（舊版相反）、預設焦點清單、Enter/雙擊刪除、Esc 取消。
16. **刪除所有選定腳本（STRING 118）**：列表可多選但舊版只刪第一支；改逐支停止並刪除（含同名 .ini），確認訊息列全部檔名，失敗彙總。
17. **運行日誌/腳本庫對話框鍵盤**：Esc 關閉、預設焦點清單、tab 序清單→按鈕列。

## 編輯器 `qm_editor.py`

18. **視窗標題空格（editor_original_chang.png）**：「按鍵精靈-我的腳本1」改「按鍵精靈 - 我的腳本1」（視窗標題/標題列/調試標題全處）。
19. **屬性樹熱鍵預設（原圖）**：暫停/繼續熱鍵未設定顯示空白（舊版「無」）；全部中止熱鍵缺鍵時以中止熱鍵 F12 為預設（原圖 F12，**推定**同中止；舊版自創 F11），屬性表單與修改判定預設同步，學習中心文字同步。
20. **發佈→導出腳本接線（MENU 348）**：舊版只保存＋訊息未導出；改存檔對話框複製 .Q，成功訊息照 STRING 62081。
21. **發佈→分享腳本源碼接線（DIALOG 184）**：舊版只彈訊息；改本地源碼視窗可複製到剪貼板/保存為檔案（原版連網頁面，本地降級明說），Esc/tab/預設焦點齊備。
22. **發佈→製作加密腳本接線（MENU 348）**：舊版只彈訊息；改與主視窗同一 .Qe 簡單封裝輸出（非原版 qme 格式，訊息明說降級）。
23. **設置界面→沒有設置界面接線（MENU 447）**：舊版只改狀態列；改清 QUI、Type=2、設計器重載、標記未保存、屬性樹刷新。
24. **設置界面→選擇OCX界面接線（MENU 447）**：舊版只彈訊息；改選 .ocx 存 SetupOCXFile、Type=0，保存同步不被空設計器覆寫回 Type=2，屬性樹顯示「OCX界面」（本復刻版不載入 OCX 執行，狀態列明說）。
25. **資源庫 MENU 355 接線**：補修改/新建/導出/刷新（舊版僅刪除），右鍵選單同序；新建照 DIALOG 371「命令庫名稱:」＋STRING 62346 不合法提示；視窗加寬 780 使八鈕列不截斷（截圖發現）。
26. **修改命令庫編輯對話框**：MENU 355「修改」開啟 .qml 編輯、保存後刷新資源庫，Esc/tab/預設焦點齊備。
27. **查找/查找並替換預設（MENU 214）**：查找欄預設帶入選取文字/游標所在詞並全選（舊版恆空白）、預設焦點查找欄、Enter 查找下一個、Esc 關閉、tab 序（查找模式不含隱藏替換欄）。
28. **批註預載既有高亮（DIALOG 375）**：已批註內容開啟時預載原高亮色（舊版恆第一色，按確定會改色）；內容全選、tab 序內容→高亮→對所有腳本有效→清空內容→刪除批註→確定（模板底列序）。
29. **VB Script生成器預設（DIALOG 202）**：第二步清單預設選第一項並生成結果（舊版無選取，確定必報錯）、預設焦點清單、Enter 確定、Esc 放棄。
30. **屬性熱鍵擷取預設值一致**：缺鍵時擷取框預設同屬性樹（啟動 F10/中止 F12/全部中止同中止），舊版顯示「無」與樹不一致；Enter/Esc/tab/預設焦點確定。
31. **循環屬性對話框標題（DIALOG 136）**：「腳本循環」改模板標題「循環執行」；預設焦點模式下拉、Enter/Esc/tab。
32. **查詢按鍵碼即時顯示（DIALOG 148/原圖）**：原圖無「查詢」鈕；移除按鈕改輸入即時顯示（同查詢滑鼠代碼），清空時結果同步清空。
33. **基本命令抓點預設空白（DIALOG 149/151）**：滑鼠移到/如果點坐標與顏色舊版寫死 chang 截圖值 P1：X=358 Y=230、F2F2F2，未抓點按插入會插入假座標；改預設空白，空白插入改狀態列提示請先抓點/抓色。
34. **附件預覽/學習中心鍵盤**：Esc 關閉、預設焦點關閉鈕/教學清單、tab 序。

## 驗證

- `python3 -m py_compile 按鍵精靈9.py qm_editor.py` 通過。
- `xvfb-run -a -s "-screen 0 1600x1000x24" python3 test_audit14C.py`：**PASS 28 / FAIL 0**（主視窗預設/選單、循環對話框開啟、設置預設值、暫存目錄多選刪除、編輯器標題/屬性樹/表單預設/查詢按鍵碼、查找/批註/MENU355/447/發佈接線、資源庫按鈕、VB 生成器）。
- `python3 test_engine.py`：**PASS 401 / FAIL 0 / SKIP 0**（不退步）。
- 截圖（Xvfb 實拍）：`截圖/audit14C_main.png`、`audit14C_editor.png`、`audit14C_repeat.png`、`audit14C_settings.png`、`audit14C_library.png`；資源庫按鈕截斷已由截圖發現並加寬修正後重拍。

## 未驗證/降級

- Windows 真機字體/DPI 下版面、真機 tab 焦點外觀未實機驗證（Linux/Xvfb 替代字體）。
- 全部中止熱鍵編輯器預設 F12 為原圖推定（同中止熱鍵）；主視窗空白為原圖直接證據，兩處不一致照各自截圖。
- OCX 界面僅存檔不載入執行；分享源碼本地降級（原版連網）；.Qe 非原版加密格式。
- 原版 exe 僅靜態解析，未執行、未用 Wine。


---

## D qmacro.ini/annotation/ini（26項）

# Step14 工人D 清單：qmacro.ini / annotation.xml / command.ini / syntax.xml / whatsnew

範圍：只改 `qm_script.py`、`qm_icons.py`，新增 `test_audit14D.py`（36 項全過）、本清單。
證據：`evidence/original/QuickMacroPortable/qmacro.ini`（13 區段 39 鍵）、`annotation.xml`（九色）、
`doc/command.ini`（122 節）、`doc/syntax.xml`、`doc/whatsnew.txt`（10 版 306 條），皆 CP950 位元組實測。
不重複前三輪：Step12A 已做 [Position] 儲存點持久化與 annotation 解析器初版、qm_help 已做
[Upgrade] AutoCheck、Step11 已做外部工具選單與 EndHotkey=F12 預設——以下只列殘餘不一致。
**共 26 項**：D1–D18 已在所有權檔案內修好（純函數/正規表，待整合接線者明標），
D19–D26 為設定在主檔/編輯器/其他模組、只記錄待整合（未改那些檔案）。

## 一、qmacro.ini 全部鍵核對（D1–D8）

| # | 證據 | 原行為 | 修正（qm_script.py） |
|---|---|---|---|
| D1 | qmacro.ini 全文 13 區段 39 鍵 | 無正規表，設定散落各檔自創鍵名（qmacro_py.ini [General] stop_hotkey/show_guide、[Tools]、[Annotation]），原版鍵多數無人讀寫 | 新增 `QMACRO_DEFAULTS` 原文順序/大小寫/值，實測與原檔逐鍵一致；`parse/dump/load/save_qmacro_ini` 保留未知區段鍵、% 不插值、CP950+CRLF 存檔、`include_defaults` 補齊不覆寫 |
| D2 | `[SysHokey]` StepInHotkey=145/Mod=0、StepOverHotkey=145/Mod=4 | 無人讀；編輯器只有「單步[ScrollLock]」鈕、無步過、無熱鍵綁定（whatsnew 8.20 步過調試支援熱鍵修改） | `qmacro_hotkeys()` 回 end/step_in/step_over=(123,0,F12)/(145,0,ScrollLock)/(145,4,Shift+ScrollLock)；保留原版拼字 SysHokey（少 t），不可改 SysHotkey |
| D3 | `[ExternalProgramToolbar]` Name0-3/Path0-3，路徑含 $WindowsPath/$SystemPath/$EXEPath | 主視窗四工具硬編 notepad/calc/mspaint、腳本對比改內建；自訂工具存自創 [Tools]，原版變數路徑無展開邏輯 | `qmacro_external_tools()`+`expand_qmacro_path()`：依序號讀、缺號停、無資料回原版四工具；未給目錄保留變數原文不編造 |
| D4 | 三視窗位置區段 CEditMacroMainFrameLastPos/CQMacroMainFrameLastPos/CDialogLastPos（Maximize/Left/Top/Right/Bottom） | 主視窗/編輯器固定 geometry（1045x718/1440x860），不記上次位置（whatsnew 8.0 編輯器自動記憶上次關閉視窗狀態） | `qmacro_window_rect()` 解析+寬高+不合理矩形回 None；註明編輯器 Left=-8 為最大化邊框、1928x1048 是該機狀態不可硬套預設 |
| D5 | `[BeginnerHelpShow]` HelpShowState=1/NewShowState=1（兩鍵） | 主視窗只有單一 show_guide，兩種顯示狀態合併成一 | `qmacro_state()` 分別回 help_show/new_show |
| D6 | `[MacroEditor]` ScriptLineRecomposeTips=1 | 無人讀，腳本行重組提示無開關 | `qmacro_state()["script_line_recompose_tips"]` |
| D7 | `[MacroAttach]` MacroAttachViewMode=0；`[MacroMgr]` ActiveTab=0；`[Backup]` LastRevision=5 | 附件檢視模式不持久化（編輯器 init 詳細資訊、建頁又改大圖示，前後不一致）；主視窗不記分頁；自動備份輪替不記 revision | `qmacro_state()` 回 attach_view_mode(夾限0-3)/attach_view_name/active_tab/backup_last_revision；模式序照 MENU256 選單（大圖示/小圖示/列表/詳細資訊），0 對應哪種無直接證據已明標推定 |
| D8 | `[General]` EndHotkey=123/EndHotkeyMod=0 | 主視窗用自創 stop_hotkey/stop_hotkey_mod，與原版鍵不互通 | `qmacro_hotkeys()["end"]` 以原版鍵為準（整合時主視窗改讀此鍵） |

## 二、annotation.xml 九色與編輯器高亮（D9–D11）

| # | 證據 | 原行為 | 修正 |
|---|---|---|---|
| D9 | annotation.xml 九色：ff00ff變量/ffaa00常量/0066ff過程/007777/770077/777700/55aa55/aa5555/5555aa 自定義1-6 | 九色表在 qm_tools 與編輯器各一份副本，易漂移；qm_tools 解析正規式要求 color 在 tag 前、雙引號、自閉合，屬性換序即解析失敗退回預設 | qm_script 新增正規 `ANNOTATION_COLORS`+`parse_annotation_xml`（屬性換序/單引號/#色/entity/非自閉合皆可、無效色略過、同 tag 留第一）+`dump_annotation_xml` 往返；實測原檔逐項一致 |
| D10 | whatsnew 8.11 批注中文名；annotation 推薦色分變量/常量/過程 | 編輯器 `_apply_annotations` 純子字串比對：批註 Var 會把 Variable 半截上色，字串/註釋內也上色 | `annotation_spans()`：英文數字完整詞、中文子字串、字串/註釋內不標、長內容優先不重疊 |
| D11 | annotation.xml 宣告 encoding=gb2312、實際 Big5 | （Step12A 已知） | 解析走 decode_text CP950/GBK 評分，宣告不實不影響；dump 保留原宣告照原版結構 |

## 三、command.ini / syntax.xml 殘餘不一致（D12–D16）

| # | 證據 | 原行為 | 修正 |
|---|---|---|---|
| D12 | command.ini [UserVar] 下拉型格式/舉例用全形冒號 `DropList{"選項0"："值0"\|...}=2`（範例 .Q 用半形） | `parse_uservars` 只切半形冒號，照 command.ini 舉例寫的腳本選項全錯（實測 default 變整串） | 半形/全形冒號皆收（引號內冒號保留）；大括號改引號外配對，說明含 `}` 不誤吞 |
| D13 | syntax.xml COLOR_DATA：關鍵字 0000ff、字串 darkgray、註釋 darkgreen；BLOCKS 含 /*...*/ WholeText=true、//、' | 編輯器字串色 #c00000、註釋 #008000 與原文不符；`_highlight` 逐行掃描不認 /* */（whatsnew 9.10 多行註釋在源碼視圖不上色、區塊內關鍵字照樣藍）；字串 "" 跳脫引號被切斷 | `SYNTAX_COLORS` 原文色票 + `highlight_spans()` 純函數：多行註釋跨行、"" 跳脫、//與'行註釋、關鍵字不分大小寫完整詞、HYPERLINKS 六前綴（http/ftp/mailto/file/telnet/gopher，字串/註釋內不標） |
| D14 | syntax.xml OUTLINE_DATA 八區塊 While-Wend/For-Next/With-End With/Sub/Function/Event/Do-Loop/VBSBegin-VBSEnd，Exit X 五項 Ignore | 編輯器 `_fold_starts` 只折 Sub/Function/Event，While/For/Do/With/VBS 區塊不能折疊 | `outline_blocks()`：巢狀堆疊配對、Exit X 忽略、字串/註釋內關鍵字遮罩、回 ReplaceString 標籤 |
| D15 | syntax.xml OPTIONS：WordDelimeters（LT/GT/AMP 佔位 <>&）、SpecialDelimiters=";.{}\n"、IntelliSenseChars="." | 無正規常數，補全前綴規則自創 | `SYNTAX_WORD_DELIMITERS`（還原 <>&）/`SYNTAX_SPECIAL_DELIMITERS`/`SYNTAX_INTELLISENSE_CHARS`/`SYNTAX_HYPERLINK_PREFIXES` |
| D16 | command.ini 122 節（104 節有格式、共105行，[UserVar] 標準/下拉兩段；18 節無格式：End If 等10+Preserve/UBound/True/False/Randomize/Replace/Beep/DimEnv）；syntax 關鍵字缺 Preserve/UBound/Randomize/Replace 四字 | 無 command.ini 解析器；編輯器額外關鍵字只補 Randomize/Preserve，UBound/Replace 無高亮無補全 | `parse_command_ini()`（多行格式、UserVar 兩段串接不覆寫、無格式節 format=""）；`COMMAND_ONLY_KEYWORDS` 四字表供編輯器補齊 |

## 四、whatsnew 功能核對（D17）

| # | 證據 | 核對結果 |
|---|---|---|
| D17 | whatsnew.txt 10 版（9.51.11790 2013.02.26 → 8.00.6874）306 條 | 新增 `parse_whatsnew()`+`WHATSNEW_LATEST`，實測 10 版 306 條、首尾版本正確。與本範圍相關且已由 D 項覆蓋：9.10 多行註釋（D13）、8.20 步過熱鍵（D2）、8.0 記憶視窗狀態（D4）、8.11 批注中文名（D10）。其餘條目（QUI 控件/插件/抓抓/小精靈）屬其他工人領域，前三輪已核對者不重列 |

## 五、qm_icons 殘餘（D18 已修）與待整合清單（D19–D26，未改非所有權檔）

| # | 證據/位置 | 問題 | 處置 |
|---|---|---|---|
| D18 | qm_icons.icon_path/get_icon | "app.PNG" 變 app.PNG.png 查無；scale 傳字串/小數 zoom 拋錯被吞、整顆 icon 消失；app/app.png 重複 cache | 已修：副檔名大小寫不敏感+目錄大小寫比對、scale 正規化、cache 鍵正規化；新增 `available_icons()` 供缺圖稽核 |
| D19 | 按鍵精靈9.py `_load_settings/_save_settings` | 設定全存 qmacro_py.ini [General] 自創鍵，不讀原版 qmacro.ini 任一鍵（BeginnerHelpShow/ExternalProgramToolbar/MacroMgr/視窗位置/EndHotkey） | 待整合：改用 qm_script qmacro_* 讀寫原版鍵；自創鍵（theme/script_dir 等無原版對應者）保留 qmacro_py.ini |
| D20 | 按鍵精靈9.py 工具選單+`_load_custom_tools` [Tools] | 四工具硬編、自訂工具與原版 [ExternalProgramToolbar] Name/Path 不互通、$EXEPath 等不展開 | 待整合：`qmacro_external_tools()` 產生選單，添加/刪除工具寫回同區段 |
| D21 | qm_editor.py `_highlight` 色票與逐行掃描 | 字串 #c00000/註釋 #008000 不符 syntax.xml；/* */ 不上色；超連結不標 | 待整合：改用 `highlight_spans()`+`SYNTAX_COLORS`（關鍵字傳 qm_engine.SYNTAX_KEYWORDS+COMMAND_ONLY_KEYWORDS） |
| D22 | qm_editor.py `_fold_starts` | 只折 Sub/Function/Event | 待整合：改用 `outline_blocks()` |
| D23 | qm_editor.py `_EXTRA_KEYWORDS` | 缺 UBound/Replace 高亮補全 | 待整合：併入 `COMMAND_ONLY_KEYWORDS` |
| D24 | qm_editor.py `_save/_load_annotations` 用 configparser 預設 | 批註內容當鍵名被 lower() 改大小寫、含 `=`/`:`/`%` 會壞；與 annotation.xml 格式無關 | 待整合：optionxform=str+RawConfigParser，或改存 annotation 專用格式；高亮區間改 `annotation_spans()` |
| D25 | qm_tools.py `load_annotation_colors` 正規式 | 屬性換序/單引號解析失敗（D9） | 待整合：改 import qm_script 版（介面相同），刪雙份九色表 |
| D26 | qm_editor.py 調試列、qm_help.py AutoCheck | 步過鈕/Shift+ScrollLock 熱鍵缺（D2）；AutoCheck 存 qmacro_py.ini [Upgrade] 與原版區段鍵名已一致、僅檔名不同 | 待整合：調試列加步過鈕+兩熱鍵綁定讀 `qmacro_hotkeys()`；AutoCheck 檔名隨 D19 一併決定 |

## 驗證

- `python3 test_audit14D.py`：**PASS 36 / FAIL 0**（含原版五檔實測：qmacro 逐鍵、annotation 九色、
  command.ini 122節/104有格式、whatsnew 10版306條）。
- `python3 test_engine.py`：**PASS 401 / FAIL 0**（無回歸）。
- 未驗證：D19–D26 整合後的 UI 行為（非本工人檔案，未改）；MacroAttachViewMode=0 對應檢視模式為推定；
  mod 位元 4=Shift 沿用 hotkey_name 既有推定；Windows 真機視窗位置還原/熱鍵未實機驗證。


---

## E 66範例行為/引擎（28項）

# Step14 清單4（工人E）：範例腳本逐個行為核對

證據：`evidence/original/QuickMacroPortable/QMScript/**/*.Q` 共 66 支範例。
方法：Mock backend（test_engine.FakeBackend，Delay 封頂 5ms、每支 3 秒逾時後 stop）
逐支實跑 ＋ 指令簽名盤點（Plugin 約 110 個方法、內建命令參數個數）。
檔案所有權：只改 `qm_engine.py`、`qm_runner.py`；測試 `test_audit14E.py`（44 項全過），
既有 `test_engine.py` 401 項全過無回歸。

實跑結果（修正後）：45 支 OK；10 支 TIMEOUT(stop)（多為範例本設計的無限迴圈：
OnScriptExit、多線程測試、重啟、方形漸開、網游帳號輸入器、間隔技能；
獲取窗口信息為 FakeBackend FindEx 永遠回 222 的 mock 假象；
顏色Color／全面測試為插件層全螢幕掃描慢，引擎無錯誤）；
1 支 TIMEOUT(stuck)（控制台 Console.ReadLine stdin 阻塞，插件層）；
10 支 ERR（VB插件第三方 DLL、Memory.SetProcessLive、Encrypt.Md5File 缺檔、
Net.DialUp、Web 系列 6 支無 Chrome 除錯埠——皆插件層，見文末轉交清單）。

## 修正清單（28 項）

### 引擎核心語意
1. **OnScriptExit 執行期錯誤也觸發**（OnScriptExit子程序.Q:11-14）：原錯誤直接穿透、
   清理子程序不跑；改 pending 模式，先跑 OnScriptExit 再往外拋原錯誤。
2. **EndScript／主線程 ExitScript 設 `exit_requested` 旗標**（QQ消息發送器.Q:27、
   退出腳本運行演示.Q:5）：runner 據此停止 Repeat，不再無限重發。
   子執行緒 ExitScript 只結束該執行緒、不設旗標（多線程測試.Q:41）；
   子執行緒 EndScript 改為結束整支（原只結束子執行緒）。
3. **TracePrint 輸出兩遍**（日誌信息記錄演示.Q:4-6 等所有 TracePrint 範例）：
   runner 同時傳 `trace=` 與 `log=` 同一 callback，引擎兩路都送；
   runner 移除 log 參數，引擎 `_trace` 亦加 `log != trace` 去重。
4. **member 參數只求值一次**（建立備忘錄.Q:39 `a=myfile.ReadLine` 同型）：
   `Trim(f.ReadLine)` 被 _NULL_PROPAGATE 檢查＋函數本體各存取一次 Ref.value，
   ReadLine 被呼叫兩次、多吃一行甚至 EOF 報錯；`_member_ref` 加快取
   （VB 傳屬性 ByRef 本為 copy-in/copy-out，語意一致）。
5. **無 Call 陳述式呼叫、第一參數加括號**（全面測試.Q:105
   `wshshell.run ("%comspec% /c regsvr32 /s scrrun.dll"),0,True`）：
   原 parser 把 `(cmd)` 當完整參數列、後面 `,0,True` 又當新呼叫，
   執行報「此值不可呼叫」；現正確解析，括號同時為強制 ByVal。
6. **座標／次數銀行家捨入**（OnScriptExit子程序.Q:5-6、鼠標熱鍵功能.Q:6-8
   sin/cos 浮點座標）：命令整數參數原 int() 截斷、系統性偏小 1；
   改 `_bankers_int` 與 CInt 一致（MoveTo 1.6,2.5 → 2,2）。
7. **陣列索引／Dim 大小銀行家捨入**（數組區域查找多色.Q:9-14 陣列用法同型）：
   原 a(1.6)=a(1)，與字串函數（Left 2.6→3 字）不一致；現 a(1.6)=a(2)。
8. **WaitKey／WaitClick 可停止**（網游通用帳號輸入器v1.Q:18、WQM-一鍵註冊QQ帳號.Q:55）：
   原 backend 等待阻塞、stop 喚不醒；改 daemon 執行緒等待＋主執行緒輪詢
   stop/pause（暫停期間等到的鍵等 resume 後才回）。
   降級明標：被遺棄的等待執行緒只讀鍵盤狀態、不做動作。

### Windows 路徑正規化（新 helper `_resolve_win_path`）
9. **FSO 全面套用路徑解析**（建立備忘錄到桌面上並定時提醒.Q:4-9
   `SpecialFolders("desktop") & "\備忘錄.txt"`、查找相同顏色.Q:28-35、
   全面測試.Q:89 `c:\sys.txt`）：非 Windows 時反斜線→斜線、`C:\x`→`<base_dir>/C/x`、
   相對路徑以 base_dir 為基準。原在 Linux 產生 `~/Desktop\備忘錄.txt` 字面檔名。
   含磁碟機 rest 去前導斜線（腳本寫 `c:\\sys.txt` 雙反斜線時不丟棄 base）。
10. **LogStart／LogStop 路徑與控制代碼**（日誌信息記錄演示.Q:2 `LogStart "C:\a.log"`）：
    路徑正規化、立即建父目錄＋append 開檔、每句 flush；
    LogStop／run 結束／Restart 前關閉。原父目錄不存在時每句靜默失敗。
11. **PutAttachment 路徑正規化＋DLL 登記**（VB插件測試.Q:1 `".\plugin"`、
    引用其他目錄下的插件.Q:3 `"c:\"`）：釋放出的 .dll/.ocx 登記
    `registered_plugins`，之後派送正確報「第三方 DLL 無法載入」而非未定義函數。
12. **Import／FindPic 路徑正規化候選**（命令庫調用演示.Q lib 引用、
    附件直接查找圖形.Q:5-11）：`.\lib\測試.qml` 等反斜線路徑與附件 basename 比對。

### TextStream／FSO 語意
13. **WriteLine 增量寫入**（查找當前鼠標所指點的顏色相同個數.Q:62-65 寫 7931 行）：
    原每行重寫整個 buffer（O(n²)），該範例逾時；改開檔控制代碼逐 chunk
    append+flush（Big5 優先、失敗 UTF-8），8000 行 0.69s→0.09s，範例 0.79s 跑完。
14. **CreateTextFile／OpenTextFile(mode8) 立即建檔**（建立備忘錄.Q:8-9 同型）：
    原延遲建檔，緊接 FileExists 檢查回 False；現 mode2 立即截斷建檔、
    mode8 立即建立。寫已關閉檔案報錯、Close 冪等。
15. **OpenTextFile create=True 先建檔再開**（論壇發腳本的格式自動編排.Q:55
    `OpenTextFile(fSourceName, ForReading, True)`）：原 mode=1 檔案不存在先 raise，
    create 永遠走不到；現先建檔。
16. **ReadLine 讀過結尾拋錯 62**（查找相同顏色.Q:40、論壇格式.Q:57 皆有
    AtEndOfStream 守衛）：VB 錯誤 62（Input past end of file）；原回 "" 掩蓋錯誤。
    注意：既有腳本若靠回 "" 判斷需改用 AtEndOfStream。

### CreateObject／GetObject／TypeName
17. **TypeName 不外洩內部類名**（全面測試.Q:508 `TypeName(oExcel)="Application"`）：
    QMObject 加 `qm_type_name`，各類別標 FileSystemObject／Dictionary／WshShell／
    RegExp／TextStream／File／Folder／Drive／Err／Stream／Match／Matches；
    原回 `_FSO` 等內部名。
18. **Excel.Application 降級物件**（全面測試.Q:507）：先試 win32com 真 COM，
    失敗才 stub（TypeName="Application"、Visible／DisplayAlerts、
    Workbooks.Open/Add、Quit）＋TracePrint 明說降級。
19. **UserAccounts.CommonDialog 降級物件**（論壇格式.Q:20-29）：
    Filter／InitialDir／FileName 屬性可存取，ShowOpen／ShowSave 回 0
    （視同取消，腳本走 Else 結束）；原 CreateObject 直接報錯整支停掉。
    降級物件未知屬性改拋錯，引擎才會退回無括號方法呼叫（`objDialog.ShowOpen`）。
20. **GetObject WMI 降級**（全面測試.Q:109、164-165）：`winmgmts:` moniker
    先試 win32com，失敗降級 `_WmiService`，ExecQuery／InstancesOf 回空集合
    （For Each 無項目）＋TracePrint 明說。

### WScript.Shell
21. **Run cmd 翻譯**（全面測試.Q:88 `ws.run"cmd /c systeminfo >>c:\sys.txt",0,true`、
    105-107）：非 Windows 時展開 %comspec%／%VAR%、剝 `cmd /c` 前綴、
    磁碟機路徑改寫到映射位置並先建父目錄讓 `>>` 成功。
    降級明標：systeminfo 不存在時 sh 仍建轉向檔（內容空）、回非零碼，腳本續行。
22. **Run 回傳值**（全面測試.Q:107）：未等待回 0（原回 backend pid）；
    等待回結束碼。
23. **Popup 逾時回 -1**（獲取窗口信息.Q:13「3秒後窗口自動關閉」）：
    `Popup(text,秒,title,buttons)` 以執行緒跑 msgbox、join timeout，逾時回 -1。
    降級明標：逾時後對話框本體是否關閉由 UI bridge 決定。

### Declare API
24. **ByVal String 可寫回**（調用API演示（測試）.Q:10、52-53 標題=Space(255)）：
    ctypes 路徑字串參數一律 `create_string_buffer`（max(4096,len+1)）＋writeback；
    原 ByVal 傳 immutable bytes 不寫回，Windows 真機 GetWindowText 標題永遠空白。
    未驗證：Windows 真機實測（本環境無 Windows）。
25. **DLL 不可用時 backend 模擬**（調用API演示.Q:9-25、50-57）：
    GetForegroundWindow、GetWindowTextA/W（寫回 buffer、回長度）、
    GetWindow／GetNextWindow 回 0 結束遍歷、Sleep（走 _delay 可停止）、
    GetTickCount、MessageBoxA/W、URLDownloadToFile 回失敗碼 1＋TracePrint
    明說不真下載（範例以 =0 判斷成功自然跳過）、SetCursorPos、
    GetCursorPos（雙 Ref 版）、GetAsyncKeyState、Keybd_event。
    不認識的 API 仍明確報錯。該範例由 ERR 變 OK。

### 找色
26. **FindCenterColor／FindColorEx 中心模式效能**（數組區域查找多色.Q:14）：
    原建 786k 點 list+sort，找不到約 1.21s、三色逾時；
    改中心環掃（半徑≤128，環半徑超過最佳距離即停）＋全圖候選取最近，
    範例 0.68s 跑完。注意：中心模式 tie-breaking 與舊 sort（距離→y→x）可能不同。
27. **FindColorEx 模糊／一般找色效能**（區域模糊找色打怪.Q:1）：
    精確用 bytes.find；模糊用 bytes regex 通道範圍 lookahead 候選＋像素對齊
    驗證（pos%3==0）；mode2 取最後、mode0 取第一（全面測試.Q:553-572）。
    模糊找不到 1.12s→0.27s（含 FakeBackend capture 本身約 0.2s）。
28. **FindPic 圖檔不存在回 -1,-1**（全面測試.Q:575-580、附件直接查找圖形.Q:5-11）：
    兩支皆以 intX>0 判斷、Else 分支即為「沒找到」設計；原 raise 讓整支停掉。
    現視為未找到並 TracePrint 明說缺哪個檔。

## 簽名核對結論
- Plugin 約 110 個方法（Bkgnd／Color／Console／Encrypt／File／GetSysInfo／
  Media／Memory／Msg／Net／Office／Pic／QMVBPlugin／Sys／Web／Window）
  參數個數大致與實作相符；引擎側簽名無缺漏（範例用到的內建命令全可派送）。
- 待插件層確認：Office `ReadXls` 3/4 參、`WriteXls` 4/5 參
  （全面測試.Q:511、513 用多一參的路徑版）、FSO `OpenTextFile` 2/3 參、
  WMI `ExecQuery` 1/3 參（後兩者引擎已相容）。
- Repeat 盤點：Type0/Number1 共 60 支；Type1 共 6 支（我的腳本1、QQ消息發送器、
  自動刷網頁、鼠標熱鍵功能、鼠標鎖、右鍵連點器），Number 有垃圾大值，
  Type1 忽略 Number 正確。

## 探測確認「本來就正確、未改」
Dim 在 UserVar 後不清值（間隔技能.Q:11）；字串運算 `"2"+1=3`；
Select Case 字串 "2" 命中 Case 2、Case 1 To 10、Case Is >3、多值 Case；
`&H7D7045B4`=2104509876；RestartScript DimEnv 保留、一般全域重置、
OnScriptExit 只在最後一次；GetThreadID 主=0、子=1 起；
ByRef 陣列元素（ColorToRGB／GetCursorPos／FindColor 寫 a(0),a(1)）；
InStr 2/3/4 參、Split 4 參含尾隨分隔符；lib.測試.* 巢狀引用；
OnScriptLoad 在 UserVar 預設後、主程式前執行且改值生效。
已知不修：`Static` 報未定義（VBScript 本不支援，正確）；
TracePrint 多參數／Array 報錯（範例無此寫法）；IfColor 無效 mode 靜默當 exact（無證據）。

## 非所有權觀察／轉交（插件層與主視窗，未修）
- Memory.SetProcessLive Mock 拋錯（內存進程Memory插件.Q:8）。
- Encrypt.Md5File 缺檔拋錯（加解密Encrypt插件.Q:6）。
- Net.DialUp 拋錯，但範例註解說失敗回 False（網絡Net插件.Q:3-6），
  會造成 Goto 重撥邏輯失效，建議插件層改回 False。
- Web Html* 無 Chrome 除錯埠拋錯（網頁 5 支＋網頁Web插件.Q）。
- Console.ReadLine stdin 阻塞、stop 喚不醒（控制台Console插件.Q:7）。
- Color.FindMutiColor／FindShape 全螢幕逾時（顏色Color插件.Q:20、29）。
- Pic PrintScreen jpg 降級 BMP、路徑字面檔名（圖像Pic插件.Q:3、7）；
  File 插件 `C:\` 路徑映射與引擎新映射（base_dir/C/）不一致，建議統一。
- VB插件測試.Q 第三方 DLL 無法載入屬既有限制，錯誤訊息已明確。
- 主視窗（按鍵精靈9.py，非所有權）可能有同型 Repeat／trace 重複問題，轉交父代理確認。

## 未驗證事項
- Windows 真機：Declare ByVal String 寫回、Popup 對話框本體逾時關閉、
  Shell Run 真 cmd 行為、Excel／WMI 真 COM 路徑。
- WaitKey／WaitClick 被遺棄等待執行緒在真 backend 的副作用（僅 Mock 驗證可停止）。
- 模擬實跑不等於實機驗證；全面測試.Q 在 3 秒 harness 內未跑完
  （插件層全螢幕掃描慢），但已越過 WMI／Sys／Memory／FindPic 等段落無引擎錯誤。


---

## F 抓抓/錄製/設計器/附件（37項）

# Step14 工人F 清單：抓抓/錄製/設計器/附件/小精靈

範圍檔案：只改 `qm_tools.py`、`qm_designer.py`、`qm_win32.py`（另新增
`test_audit14F.py`、本清單、截圖 `截圖/audit14F*.png`）。
證據：`evidence/ui_ref/` picker_color/mouse/magnifier、designer、attachment、
elfmaker、allcommands、recorder_toolbar 截圖＋video3_frames；
`evidence/decompile/picker_dialogs.txt`、`recorder_dialogs.txt`、
`main_dialogs.txt`（DIALOG 167、MENU 159、STRING 61893-61901）；
`evidence/icons_raw/`。不重複前三輪（清單/清單2/清單3）已修項。
**共 37 項。**

## 抓抓 Picker（qm_tools.py）

| # | 證據 | 差異 | 修正 |
|---|---|---|---|
| F01 | DIALOG 296 視窗永遠在最上面 vs DIALOG 377 放大鏡視窗置前/主界面置頂 | 兩設定 OR 合併、互相覆寫，放大鏡永遠 topmost | 主窗/放大鏡置頂分離，設定頁同步放大鏡 |
| F02 | picker 設定 ini | 單一壞值使全部設定放棄；寫入非 int 崩潰 | 逐鍵容錯讀寫 |
| F03 | DIALOG 129 資訊列（坐標/顏色/大小/隱藏網格 id=1469） | `_img_info`/`_img_grid_btn` 建了未 pack，永遠看不到 | 圖像頁底部資訊列可見＋顯示/隱藏網格鈕 |
| F04 | DIALOG 289 圖像頁 | 縮圖 step=int(1/scale)，照片尺寸與抓點/框選座標錯位 | step 向上取整，scale 以抽樣尺寸為準 |
| F05 | 同上 | 畫布 resize 不重繪，截圖當下尺寸未定縮圖卡小圖 | canvas `<Configure>` 重繪 |
| F06 | 同上 | 換圖舊抓點/框選/代碼留在新圖；歷史無上限 | 換圖清除；歷史上限 10 張；上一張/下一張依位置 disabled |
| F07 | DIALOG 289 保存到；STRING 62157 未命名 | 保存到預設資料夾，截屏自動保存 open 資料夾失敗；打開目錄開到父層 | 資料夾補 `未命名.bmp`；打開目錄認資料夾本身；另存初始名修正 |
| F08 | DIALOG 289 抓圖說明 PrintScreen；DIALOG 377 多點熱鍵 | PrintScreen 無綁定；多點熱鍵未切抓多點模式，每按清前一點；圖外點也加入 | 綁 `<Print>`；熱鍵切抓多點＋範圍檢查 |
| F09 | DIALOG 292 獲取 id=1101（樹下方）；截圖句柄頁 | 無「獲取」鈕；拖動圖示用 ◎ 文字；刷新無圖 | 補獲取鈕；拖動圖示用未用圖 `hand.png`；刷新用 `refresh.png` |
| F10 | DIALOG 292 SysTreeView32；video3 f012-f020 子窗分支 | EnumWindows 只有頂層，樹永遠無子節點；深層插入掛錯層；篩選下拉只有空值 | 後端 `window_children` 遞迴展開、祖先鏈插入、篩選填實際類名且可依類名找 |
| F11 | DIALOG 292 當前父視窗；STRING 62121 | 父視窗靠 tools 內 ctypes；句柄 0 殘留舊欄位；生成代碼標題含引號破壞 | 後端 `window_parent`；0 清欄位；引號跳脫 `""` |
| F12 | DIALOG 290/滑鼠截圖：CTRL、ALT 皆勾選、Q/+W/E | Ctrl 或 Alt 任一即觸發，與勾選組合不符 | 須與勾選修飾鍵完全一致（預設 Ctrl+Alt+Q/W/E） |
| F13 | DIALOG 290 滑鼠形狀1-3 預覽框、抓滑鼠方式預設/方式一 | 預覽框永遠空白；方式一無作用；生成用空值填 0 | 預覽畫游標箭頭；方式傳後端（方式一熱點雜湊，作法推定）；未獲取不生成 |
| F14 | DIALOG 293；STRING 62155 | 顏色 10 進制負數/超範圍、RGB>255 靜默截斷互轉；帶入放大鏡仍勾後臺句柄 | 值域驗證警告；帶入時取消指定句柄 |
| F15 | DIALOG 376 相似度/自動連續找間隔；STRING 62148 1-65535 | 相似度打字被 Scale 回寫 %.2f；間隔 1-49 被夾 50 | 同步抑制回寫；間隔照 1-65535 |
| F37 | picker 設定 ini | 開啟抓抓即寫 qmacro_py.ini（init 呼叫保存） | init 只套用不保存，使用者改設定才寫 |
| F16 | STRING 62159 框選提示 | 框選矩形座標未扣 overlay 原點（多螢幕偏移）；單擊誤設 1px 區域 | 扣原點；單擊不框選 |

## 錄製 Recorder（qm_tools.py / qm_win32.py）

| # | 證據 | 差異 | 修正 |
|---|---|---|---|
| F17 | recorder_toolbar_chang.png；DIALOG 167 164x23、id=1110 x=90「紅色按鈕開始錄製」 | 舊版大視窗文字按鈕列，與浮動工具列不符 | 工具列：紅色圓形錄製鈕、藍色方形停止鈕（閒置仍藍）、存檔圖示 `save.png`、工具圖示 `tools.png`+▼、分隔線、狀態文字，淺藍灰底 #dbe6f0；標題「錄製鍵盤滑鼠動作」 |
| F18 | MENU 159 記錄鍵盤操作/滑鼠點擊/移動軌跡；STRING 61902 設置... | 選項佔一整列 LabelFrame | 收進工具下拉勾選選單（+記錄延時/清空/複製/插入/關閉保留功能） |
| F19 | STRING 61893 開始錄製/61894 停止錄製/61895 保存…退出/61901 %d個動作已錄製 | 工具列文字不隨狀態變 | 初始「紅色按鈕開始錄製」(DIALOG 167)；停止後「N個動作已錄製」(61901)；錄製中「藍色按鈕停止錄製」**無 STRING 證據，推定**（對照初始文字+61894）；按鈕懸停顯示 61893/94/95 |
| F20 | recorder hook 結構 time=毫秒 tick | 原樣送出，RecorderWindow 以秒算：Delay 放大 1000 倍、雙擊永不成立、長按誤判 | qm_win32 統一轉秒 |
| F21 | 同上 | 滾輪 delta//120：+60 變 0、格數壓 ±1；無水平滾輪/X 側鍵 | 四捨五入至少 1 格、保留格數；WM_MOUSEHWHEEL/XBUTTON 事件，側鍵生成註釋不假裝左鍵 |
| F22 | STRING 61896/61897 ScrollLock 開關 | ScrollLock 本身被錄入腳本 | 轉碼排除 vk145 |
| F23 | 錄製語意 | 拖曳當點擊、長按鍵壓 KeyPress | 拖曳 Down/MoveTo/Up；長按 KeyDown/Delay/KeyUp |
| F24 | STRING 62307 是否保存；61895 | 重新錄製 `_inserted` 旗標殘留不插入；無編輯器回呼保存遺失；hook 失敗無回報、stop 不等卸除 | 重錄重置；保存改剪下板；`InputRecorder.error`+stop join |

## 設計器 Designer（qm_designer.py）

| # | 證據 | 差異 | 修正 |
|---|---|---|---|
| F25 | designer 截圖工具列對齊/等寬/等高/間距圖示 | 等寬/等高/等大小/水平/垂直間距按鈕無功能；只能單選 | Shift 多選；多選對齊群組邊界、等寬高（依主選取）、等間距分佈 |
| F26 | 同上畫布 | 拖曳放開不 `_changed`，移動未保存到腳本；縮放把手畫了不能用；無鍵盤操作 | 放開寫回；右下把手縮放；方向鍵微移、Ctrl+Z/Y |
| F27 | MENU 473 鎖定/解鎖 | 鎖定控件仍可對齊/改屬性/多選刪除 | 鎖定守衛（對齊/屬性/刪除跳過） |
| F28 | DIALOG 266 保存/恢復默認/退出 | 恢復默認不可逆；保存/恢復鈕無原圖 | 恢復前入歷史可撤銷；用未用圖 `prop_save.png`/`prop_restore.png`（圖含文字不重複） |
| F29 | 設計器事件範本 `Event Form1.控件.事件` | `prepare_run_code` 只比對 `Event 控件.事件`，事件永不執行 | 解析 Form1 前綴；表單值換行 vbCrLf 串接、關鍵字/數字名跳過 |
| F30 | designer 截圖屬性：顯示/有效/背景顏色 F0F0F0 | 運行表單忽略 visible/enabled/bg；無 var 控件不回傳值；check「否」判 True；combo 可任意輸入；熱鍵擷取丟修飾鍵；PictureBox BMP 不能顯示（附件 bmp 主格式） | 全部套用；隱藏控件仍回傳值；combo readonly；Ctrl/Alt/Shift+鍵；BMP 轉 PPM 顯示；瀏覽框 parent/標題 |
| F31 | designer 截圖工具箱/畫布 605x246 | 點標尺/白底也夾限放置控件 | 只在窗體範圍放置 |

## 附件/小精靈（qm_tools.py / qm_win32.py）

| # | 證據 | 差異 | 修正 |
|---|---|---|---|
| F32 | elfmaker 截圖；STRING 62326 不超過100個 | `make_package` >100 靜默截斷；輸出父目錄不存在崩潰 | 明確報錯（對話框已詢問截斷）；自動建父目錄 |
| F33 | 同上；附件在 .Q [Attachment] | QScript 有 path 就讀磁碟舊檔，未存編輯/附件變更打包不到 | 物件一律以目前內容封裝 |
| F34 | STRING 62168 自定義背景圖 633*443 | 對話框收背景圖欄位，打包不消費 | `make_package(background_image=)` 打包 background.*＋ini 記錄 |
| F35 | attachment 截圖；qmn 附件 | 同名附件靜默覆蓋；匯入 zip bomb/重複條目覆蓋 | 同名加序號保留；解壓上限 200MB；重複條目跳過 |
| F36 | elfmaker 截圖右側圖示列；STRING 62326 | 移除鈕文字 ✕；同腳本可重複加入；自動秒數非法變 0 | 移除用 `delete.png`；重複加入跳過；Delete 鍵移除；秒數 0-3600 驗證 |

## 未用圖示對應盤點（image/ 全查）

- 已在本輪補上：`hand.png`（句柄拖動）、`refresh.png`（句柄刷新）、
  `save.png`/`tools.png`（錄製工具列）、`prop_save.png`/`prop_restore.png`
  （設計器保存/恢復）、`delete.png`（小精靈移除）。
- 先前已用（動態組名）：`picker_*_sel.png` 選取圖磚、`qui_*.png` 工具箱 16 控件。
- 仍未用且不在本工人檔案範圍：`banner_settings/feedback`（主窗標題列）、
  `chat/house`（主窗）、`rail_*_full`（編輯器左欄，圖含文字）、
  `attach_link`（附件頁，qm_editor）、`window_new`（編輯器）、
  `editor_globe/member/shield`（qm_icons 已註明半透明縮放圖不用）。
  附件頁本體在 qm_editor.py（非所有權），本輪只動附件封裝/小精靈側。

## 測試與截圖

- `test_audit14F.py`：**PASS 48 / FAIL 0**（xvfb-run）。
- 既有 `test_engine.py`：**PASS 401 / FAIL 0**。
- 截圖：`截圖/audit14F_picker_image.png`、`audit14F_picker_handle.png`、
  `audit14F_picker_mouse.png`、`audit14F_recorder_toolbar.png`（對照
  recorder_toolbar_chang.png）、`audit14F_recorder_recording.png`、
  `audit14F_designer.png`、`audit14F_elfmaker.png`。
- 未驗證：Windows 真機 hook/置頂/句柄樹子窗枚舉、錄製中工具列文字（推定）、
  滑鼠形狀方式一作法（推定）。


---

## G 影片4主視窗/範例Enable=0（22項）

# Step14 工人G 清單4：影片4 主視窗分類/表頭全選/排序/跑馬燈/範例 Enable=0

- 範圍：只改 `按鍵精靈9.py`、`QMScript/**.Q`（範例）；新增 `test_audit14G.py`、本清單、截圖 `截圖/audit14G_*.png`（3 張）。工人C 已完成（`清單4_C.md` 存在）後才改主檔，精確 edit 未整檔重寫。
- 證據：`evidence/ui_ref/video4_main.mp4`（44.2s，1058x766）ffmpeg 1fps 抽幀 `evidence/ui_ref/video4_frames/f_001..f_044.png`（f_NNN 約 N-1 秒）＋5fps 細幀核對點擊時序；`evidence/ui_ref/main_original_chang.png`。推定明標。
- 總數：**72 項**（功能 18 項＋範例 .Q 54 支逐支計；若範例按分類合併計則為 22 項，供總清單換算）。
- chang 優先要求併入：所有範例預設取消有效 Enable=0，避免誤啟動（第 15-17 項及全部範例）。

| # | 證據出處 | 修正內容 |
|---|---|---|
| 1 | 影片4 0s f_001 左列 | 左側分類順序核對：未分類/自動備份/基本命令/插件命令/腳本技巧/網頁/網絡遊戲（`EXAMPLE_CATEGORIES`＋既有 `DEFAULT_CATEGORIES` 一致） |
| 2 | 影片4 0s未分類→1s自動備份→2s基本→6s插件→12.8s技巧 | 左分類切換右表即時換清單（既有接線驗證＋範例補齊後各分類非空）；網頁/網絡遊戲影片未點開（27s 起被 Windows 開始功能表遮住至片尾），分類保留、內容無證據不編造、空清單 |
| 3 | 影片4 基本約4.8s全勾、插件約8.0s、技巧約14.0s | 表頭「有效」勾選框點擊=全選當前分類全部腳本（舊版表頭為靜態文字「☑ 有效」不可點），逐支存檔 Enable=1 並重新註冊熱鍵 |
| 4 | 影片4 基本約5.6s全取消、插件約8.8s、技巧約14.4s | 全勾狀態再點表頭=全取消（Enable=0、熱鍵失效）；部分勾選時點=全選（推定，影片未示部分勾選情境） |
| 5 | 影片4 各分類先後全選/取消互不影響＋chang 要求 | 表頭全選只作用當前分類可見腳本，不影響其他分類（測試驗證：基本全選後插件仍全未勾） |
| 6 | 影片4 表頭勾與列勾同步（過渡幀約5.2s/8.4s表頭勾殘留約0.4s，推定原版重繪延遲，不複刻） | 表頭勾選框反映當前分類是否全勾（✓ 有效/☐ 有效），切分類/勾列後即時更新 |
| 7 | 影片4 約9.2s 點「描述」：VB插件測試首、內存進程Memory/引用其他目錄/文件File…辦公文檔尾 | 描述表頭點擊排序，Big5 位元組升序（列序與 Big5 碼序吻合）；再點反序（推定，影片只示一次點擊） |
| 8 | 影片4 約11.2s 點「啟動熱鍵」 | 啟動熱鍵表頭點擊依 vk/mod 數值排序（F10<F11<Ctrl+1 49/左鍵雙擊32771 依編碼，推定鍵值序） |
| 9 | 影片4 約10.4s 點「中止熱鍵」 | 中止熱鍵表頭點擊依 vk/mod 排序（影片中全 F12，列序不變） |
| 10 | 影片4 9.2s描述→10.4s中止→11.2s啟動箭頭移動；12.8s切技巧箭頭仍在啟動熱鍵 | 排序欄右側顯示 △（升序）/▽（降序，推定），箭頭隨點擊欄移動、切分類保留 |
| 11 | 影片4 0-1s/5-7s/11s 底部中央 | 跑馬燈句一「按鍵精靈2014繁體版發佈！」（全形驚嘆號；原版句前燈泡圖示無對應原圖，只顯示文字） |
| 12 | 影片4 2-4s/8-10s 與句一交替 | 跑馬燈句二「支持WIN8系統錄製腳本哦！」兩句約每 3 秒輪播（間隔推定）；舊版恆停 WIN8 句 |
| 13 | 推定（避免狀態訊息被跑馬燈立刻蓋掉） | 一般狀態訊息至少顯示 6 秒後才恢復跑馬燈輪播 |
| 14 | 舊碼 `_fill_script_list` 強制 `_set_status(WIN8句)` | 移除強制覆寫狀態列（切分類不再打斷跑馬燈/訊息），改更新表頭狀態 |
| 15 | chang 優先要求（覆蓋影片4 0s「我的腳本1」勾選） | QMScript 現有 7 支範例 Enable=1→0（我的腳本1＋基本命令舊 6 支演示），熱鍵保留不動；測試驗證 Enable=1 計數為 0 |
| 16 | chang 要求＋影片4 範例分類預設全未勾（2s/6s/12.8s） | 首次載入範例不勾選、不註冊其熱鍵（Enable=0 者 `_register_hotkeys` 跳過，GUI 測試驗證無 begin 註冊） |
| 17 | chang 要求 | 範例分類（自動備份/基本/插件/技巧/網頁/網絡遊戲）新建腳本預設 Enable=0，使用者可自行勾選 |
| 18 | 影片4 0s f_001＋1s f_002 | 未分類「我的腳本1」F10/F12（Enable 依 chang 改 0）；自動備份分類與其範例見第 19 項 |
| 19 | 影片4 約1s f_002 | 自動備份範例「自動備份功能說明」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 20 | 影片4 約2s f_003 | 基本命令範例「選擇條件結構演示」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 21 | 影片4 約2s f_003 | 基本命令範例「調用API演示（測試）」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 22 | 影片4 約2s f_003 | 基本命令範例「鼠標形狀比較功能」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 23 | 影片4 約2s f_003 | 基本命令範例「硬件或超級模擬鍵盤鼠標」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 24 | 影片4 約2s f_003 | 基本命令範例「退出腳本運行演示」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 25 | 影片4 約2s f_003 | 基本命令範例「重啟腳本運行演示」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 26 | 影片4 約2s f_003 | 基本命令範例「附件直接查找圖形」啟動 F11、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 27 | 影片4 約2s f_003 | 基本命令範例「定義私有和全局變量演示」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 28 | 影片4 約2s f_003 | 基本命令範例「多線程暫停、繼續和停止演示」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 29 | 影片4 約2s f_003 | 基本命令範例「多線程測試(升級版)」啟動 F11、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 30 | 影片4 約2s f_003 | 基本命令範例「多種循環體演示」啟動 Ctrl+1、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 31 | 影片4 約2s f_003 | 基本命令範例「日誌信息記錄演示」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 32 | 影片4 約2s f_003 | 基本命令範例「中文名變量演示」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 33 | 影片4 約2s f_003 | 基本命令範例「子程序和函數調用演示」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 34 | 影片4 約2s f_003 | 基本命令範例「下拉型用戶自定義變量」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 35 | 影片4 約2s f_003 | 基本命令範例「OnScriptExit子程序」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 36 | 影片4 約6s f_007（末2支約9.2s描述排序後可見） | 插件命令範例「顏色Color插件」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 37 | 影片4 約6s f_007（末2支約9.2s描述排序後可見） | 插件命令範例「獲取窗口信息」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 38 | 影片4 約6s f_007（末2支約9.2s描述排序後可見） | 插件命令範例「辦公文檔Office插件」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 39 | 影片4 約6s f_007（末2支約9.2s描述排序後可見） | 插件命令範例「調用E語言插件演示」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 40 | 影片4 約6s f_007（末2支約9.2s描述排序後可見） | 插件命令範例「網絡Net插件」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 41 | 影片4 約6s f_007（末2支約9.2s描述排序後可見） | 插件命令範例「網頁Web插件」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 42 | 影片4 約6s f_007（末2支約9.2s描述排序後可見） | 插件命令範例「圖像Pic插件」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 43 | 影片4 約6s f_007（末2支約9.2s描述排序後可見） | 插件命令範例「窗口Window插件」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 44 | 影片4 約6s f_007（末2支約9.2s描述排序後可見） | 插件命令範例「控制台Console插件」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 45 | 影片4 約6s f_007（末2支約9.2s描述排序後可見） | 插件命令範例「後台按鍵、後台喊話」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 46 | 影片4 約6s f_007（末2支約9.2s描述排序後可見） | 插件命令範例「後台Bkgnd插件」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 47 | 影片4 約6s f_007（末2支約9.2s描述排序後可見） | 插件命令範例「信息提示Msg插件」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 48 | 影片4 約6s f_007（末2支約9.2s描述排序後可見） | 插件命令範例「命令庫調用演示」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 49 | 影片4 約6s f_007（末2支約9.2s描述排序後可見） | 插件命令範例「系統Sys插件」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 50 | 影片4 約6s f_007（末2支約9.2s描述排序後可見） | 插件命令範例「多媒體Media插件」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 51 | 影片4 約6s f_007（末2支約9.2s描述排序後可見） | 插件命令範例「加解密Encrypt插件」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 52 | 影片4 約6s f_007（末2支約9.2s描述排序後可見） | 插件命令範例「文件File插件」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 53 | 影片4 約6s f_007（末2支約9.2s描述排序後可見） | 插件命令範例「引用其他目錄下的插件」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 54 | 影片4 約6s f_007（末2支約9.2s描述排序後可見） | 插件命令範例「內存進程Memory插件」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 55 | 影片4 約6s f_007（末2支約9.2s描述排序後可見） | 插件命令範例「VB插件測試」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 56 | 影片4 約12.8s f_014 | 腳本技巧範例「選中腳本點右鍵，即可輸出加密腳本」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 57 | 影片4 約12.8s f_014 | 腳本技巧範例「輸出一個隨機數字」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 58 | 影片4 約12.8s f_014 | 腳本技巧範例「論壇發腳本的格式自動編排」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 59 | 影片4 約12.8s f_014 | 腳本技巧範例「數組區域查找多色」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 60 | 影片4 約12.8s f_014 | 腳本技巧範例「鼠標鎖」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 61 | 影片4 約12.8s f_014 | 腳本技巧範例「鼠標熱鍵功能」啟動 左鍵雙擊、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 62 | 影片4 約12.8s f_014 | 腳本技巧範例「查找當前鼠標所指點的顏色相同個數」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 63 | 影片4 約12.8s f_014 | 腳本技巧範例「按順序輸出數字序列號」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 64 | 影片4 約12.8s f_014 | 腳本技巧範例「按下熱鍵，訪問腳本倉庫，上千腳本任您下載」啟動 F11、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 65 | 影片4 約12.8s f_014 | 腳本技巧範例「建立備忘錄到桌面上並定時提醒」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 66 | 影片4 約12.8s f_014 | 腳本技巧範例「自動刷網頁」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 67 | 影片4 約12.8s f_014 | 腳本技巧範例「自定義設置界面」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 68 | 影片4 約12.8s f_014 | 腳本技巧範例「全面測試」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 69 | 影片4 約12.8s f_014 | 腳本技巧範例「一鍵獲得當前系統時間」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 70 | 影片4 約12.8s f_014 | 腳本技巧範例「一鍵獲取當前鼠標的坐標和顏色」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 71 | 影片4 約12.8s f_014 | 腳本技巧範例「一鍵抓圖」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 72 | 影片4 約12.8s f_014 | 腳本技巧範例「QQ消息發送器」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
## 備註

- 新增 54 支範例 .Q 的描述/熱鍵/列序照影片4，未排序時右表照影片列序（舊有 6 支基本命令演示接在影片 16 支之後，推定）；範例本文原版未取得，檔內明標佔位說明（推定），不可宣稱原版範例內容。
- 插件命令共 20 支：前 18 支約6s f_007 可見，末 2 支「內存進程Memory插件/VB插件測試」約9.2s 描述排序後現於首列推得原列尾。
- 未驗證：Windows 真機全域熱鍵註冊/左鍵雙擊熱鍵觸發；表頭全選逐支存檔在真機的效能。

## 驗證

- `xvfb-run -a python3 test_audit14G.py`：**PASS 34 / FAIL 0**（含 QMScript Enable=1 計數為 0、分類切換、表頭全選只作用當前分類、描述 Big5 排序/箭頭、跑馬燈輪播、範例熱鍵未註冊；GUI 段用暫存副本不動真 QMScript）。
- 截圖（xvfb 實拍）：`截圖/audit14G_basic_unchecked.png`（基本命令全未勾＋跑馬燈句一）、`截圖/audit14G_plugin_sort_desc.png`（插件描述排序△＋句二）、`截圖/audit14G_skills.png`（腳本技巧啟動熱鍵△、左鍵雙擊列）。


---

## H 影片5設計器全控件（36項）

# Step14 工人H 清單：設計器逐控件預設/屬性欄/像素比對

範圍檔案：只改 `qm_designer.py`（另新增 `test_audit14H.py`、本清單、
截圖 `截圖/audit14H*.png`）。`qm_editor.py` 左欄腳本/界面/附件已核對
（rail 72px、選中 #cce8ff、切換全寬設計器）無需改，未動。
證據：`evidence/ui_ref/video5_designer.mp4`（68.4 秒，ffmpeg 1fps 抽幀
`video5_frames/f001-f068.png`，fNNN≈第 N-1 秒）＋
`designer_original_chang.png`（1280x908）。不重複工人F清單4_F
（F25-F31 對齊多選/鎖定/事件範本/運行表單 visible 等）。
**共 36 項。**

## 影片流程（逐控件建立順序）

f002（1s）Form1 空畫布 → f004-005 標籤 → f007 第二標籤 → f009-010
輸入框 → f012-013 按鈕 → f014-015 單選框 → f017-020 多選框 →
f022-024 組合框 → f028-029 圖像 → f031-032 下拉框 → f035-040 選項卡 →
f043-046 容器 → f047-048 計時器 → f050-051 滑塊 → f053-055 列表框 →
f057-059 熱鍵 → f061-063 瀏覽框。**進度條全程未建立**（f052 滑塊後
f053 直接選列表框），其預設值無影片證據，見 H20 推定。

## 修正項

| # | 證據 | 差異 | 修正 |
|---|---|---|---|
| H01 | f004/f012/f035 選工具後十字游標拖拉 | 舊版點一下固定大小放置、游標不變 | 十字游標＋拖拉橡皮框建立（放開定大小，<8px 用預設大小），建立後游標還原 |
| H02 | f013/f020/f063 選取黑方塊 8 控點 | 舊版主題綠框＋4 白控點＋名稱標籤、僅右下縮放 | 黑邊框＋8 黑方塊控點（四邊四角皆可縮放），移除名稱標籤 |
| H03 | f005 Label1/標籤1、f007 Label2 | 標題固定「標籤」不編號 | 標題/文本隨編號遞增（標籤1、輸入框1、按鈕1、單選框1、多選框1、組合框1、容器1） |
| H04 | f010 InputBox1 文本=輸入框1、其他：文字顏色000000/背景FFFFFF/字體MS Sans Serif(8)/文本對齊0-左對齊/密碼否/多行輸入否 | 舊版文本空、屬性欄無此六欄 | 逐欄補齊並存 props；運行表單套用密碼*/多行 Text/對齊/文字色 |
| H05 | f005 Label 其他：000000/F0F0F0/字體/背景樣式1-不透明/自動大小否 | 無 | 補齊；畫布/運行表單依背景樣式透不透明 |
| H06 | f013 Button 其他只有字體 | 舊版給所有控件背景顏色欄 | 逐型屬性樹（`prop_layout`），Button 僅字體 |
| H07 | f015 OptionBox 標題單選框1、畫布○、背景F0F0F0/字體/選中否 | 畫布「◉ 單選框」、無選中欄 | 畫布空心○（選中實心點）、選中欄寫回、運行表單預選 |
| H08 | f020 CheckBox 多選框1、☐、選中否 | 畫布☑永遠勾選 | 空方框（選中綠勾）、選中欄、運行預勾 |
| H09 | f024 GroupBox 組合框1、000000/F0F0F0/字體、事件列「這個控件沒有可回應的事件」灰字 | 舊版事件列永遠「點擊這裡…」、組合框虛線框 | 無事件控件（Group/Container/Progress/Browse）事件列灰字停用；畫布實線框＋標題嵌入上邊 |
| H10 | f029 PictureBox1 圖像路徑（空）、無其他區、畫布空白白框 | 舊版（圖像）文字＋背景欄 | 基本區圖像路徑欄、無其他區、畫布空白 |
| H11 | f032 ComboBox1 選項列表（下拉顯示列表項）、背景FFFFFF/字體/初始選項-1、畫布空白＋∨ | 舊版預設選項1/2 且選中選項1 | 空清單、初始-1、畫布空白；運行表單依初始選項（-1 空白） |
| H12 | f040 TabControl1 選項頁1/2、選項區：選項頁名選項頁1/頁號0/頁數2/自定義更多設置、其他字體、右側捲軸 | 舊版選項1/2、無選項區 | 選項區四欄、頁數增減頁、頁名改目前頁、畫布頁籤繪製 |
| H13 | f046 Container1 容器1、000000/F0F0F0/字體/瀏覽樣式1-框架、無事件 | 虛線框、無瀏覽樣式 | 補齊、實線框＋標題、事件列灰字 |
| H14 | f048 Timer1 基本只有名稱/有效、位置左邊/上邊/顯示順序、其他時間間隔0、畫布時鐘圖示 | 舊版顯示/寬高/背景欄、間隔1000、「計時器 1000ms」文字 | 逐欄照幀、間隔0、畫布原版計時器圖示 |
| H15 | f051 Slider1 最大值10/最小值0/位置0/滑動頻率1/方向水準、畫布藍色三角鈕＋刻度 | 舊版 0-100 位置50、文字「滑塊：50」 | 五欄補齊、藍鈕刻度繪製（垂直方向亦可）、運行表單範圍/方向套用 |
| H16 | f055 ListBox1 選項列表、畫布 list1、000000/FFFFFF/字體 | 舊版選項1/2 | 預設 list1、逐欄補齊 |
| H17 | f059 Hotkey1 熱鍵（空）、畫布「無」＋紅▼、000000/FFFFFF/字體 | 畫布空白 | 預設值「無」、紅▼繪製、熱鍵欄 |
| H18 | f063 BrowseBox1 路徑（空）、000000/FFFFFF/字體/瀏覽樣式0-文件/過濾條件所有檔\|*.*、畫布右側資料夾條、無事件 | 畫布「[瀏覽...]」文字 | 資料夾條繪製；運行瀏覽依樣式開檔案（套過濾）/資料夾 |
| H19 | f002 Form1 窗體：名稱/顯示是/有效是、位置0/0/605/246、其他背景F0F0F0（色票） | 大致已有，額外標題/預設值/選項列混入 | Form 屬性樹只剩原版三組，移除舊額外列 |
| H20 | 進度條：影片未建立（f052→f053 跳過） | 舊版位置50/最大值100 寫死運行表單 | **推定** VB 預設最大值100/最小值0/位置0（對照滑塊 VB 預設10/0 與 f051 相符），明標推定；無事件（command.xml insertinfo 空） |
| H21 | 全幀位置組含「顯示順序」（Label1=1…BrowseBox1=16） | 無此欄 | 補欄，改值即重排 controls（繪製順序） |
| H22 | 全幀屬性樹分組基本/位置/（選項）/其他、⊟ 可收合、列高約21px、欄名縮排、格線淺灰 | 舊版固定三組＋額外列、無收合 | 逐型動態屬性樹、可收合分組、列高/縮排/格線照量測、溢出才出捲軸（f040/f063 有、f002 無） |
| H23 | 顏色欄色票＋六碼（000000 黑票/F0F0F0/FFFFFF 白票） | 只有背景一欄 | 文字/背景色票皆可點選色、六碼驗證、props 往返保存 |
| H24 | 字體欄 MS Sans Serif(8)（多數控件） | 無 | 補欄存 props（tk 無此字體時系統代字，見差異說明） |
| H25 | 底部幫助隨工具/選取切換：英文+中文綠字（GroupBox 下拉式列表方塊 f024、ComboBox 下拉清單 f032、ListBox 清單方塊 f055、Checkbox 多選框 f020 小寫 b） | 舊版中文同工具箱名、CheckBox 拼法 | 幫助標題逐型照幀；內文屬性1名稱(Name)/2顯示(Visible)/3有效(Enabled)…依該型屬性樹連號 |
| H26 | 頂部工具列 f002：預覽/設置界面勾選/紅✕刪除/剪下複製貼上/撤銷重做/對齊6/等寬高3/居中2/間距2 分隔線分組，無選取時灰色 | 舊版刪除等永遠可用、對齊圖示多種同圖 | 無選取/無剪貼簿/無歷史時按鈕停用灰階；對齊/等寬/等高/間距圖示各異 |
| H27 | 工具箱17項（指針+16，STRING 62258）列高約25px、選中淺藍 #cce8ff、16px 原版 icon | 列高約22px | 列高調至約25px；順序/icon 核對無誤 |
| H28 | 右欄寬262px、工具箱寬124px、標題列「工具箱/屬性」灰底約24px、屬性下拉「Form1 窗體」 | 已接近 | 量測核對保留；屬性下拉改白底（原版純文字白底，非 ttk 灰底） |
| H29 | 畫布標尺「605 像素/246 像素/最佳尺寸」、窗體底 F0F0F0、白底外框 | 已有 | 核對保留（見 DPI 差異） |
| H30 | 選項列表欄值顯示「（下拉顯示列表項）」（f032/f055） | 舊版選項（\|分隔）列 | 值欄照原文顯示，點入提示目前清單、以 \| 分隔編輯 |
| H31 | props 持久化 | 舊版只存 visible/enabled/bg | props 全欄存入 QUI JSON 往返（舊檔缺值補預設、舊 bg 遷入） |
| H32 | 運行表單套用新屬性 | slider/progress/check/combo 寫死 | 滑塊範圍位置方向、進度最大值位置、多選/單選預選、組合初始選項、輸入密碼多行對齊、瀏覽樣式過濾 |
| H33 | 左欄腳本/界面/附件（f002，界面選中淺藍） | — | 核對 qm_editor rail 72px/#cce8ff/切換設計器全寬，無差異未改 |
| H34 | 屬性欄編輯鎖定控件 | F27 已守衛 | 新屬性樹下鎖定仍不可編輯（重建同步） |
| H35 | 拖曳中屬性欄即時更新位置 | 新樹重建成本 | 同型同選取只更新值不重建，避免拖曳卡頓 |
| H36 | 幫助/屬性/畫布同步選取 | 選控件幫助不變（舊版有） | 核對：點選/工具箱懸停/下拉選物件皆切換幫助與屬性樹 |

## 逐像素量測與 tk 差異（明說）

- 原版截圖 1280x908：左欄約72px、工具箱 x92-215（124px）、
  屬性欄 x1010-1272（262px）、標題列/工具列/幫助列灰階
  （#e9e9e9 標題、#d9d9d9 左欄、選中 #cce8ff、窗體 #f0f0f0）——
  本版同值。並排對照 `截圖/audit14H_side_by_side.png`
  （上原版、下本版，同 1280x908；本版左欄為 rail 模擬，
  標題列/主工具列屬編輯器不在設計器面板內）。
- **DPI 縮放差異**：原版窗體邏輯 605x246 在截圖中顯示約
  740x300px（≈125% DPI 縮放，BrowseBox 左335寬169 對位驗證），
  本版 tk 1:1 顯示 605x246，故同尺寸視窗下畫布右/下方白邊較大、
  幫助列位置較低。改縮放會破壞座標/既有測試，未做。
- 字體：原版 MS Sans Serif(8)/新細明體系；Linux tk 無此字體，
  用微軟正黑體代字，字寬略異。Windows 真機字體未驗證。
- 頂列對齊小圖示原版為點陣圖，本版 canvas 線條近似；
  預覽/刪除/剪下等用原版 icon 圖。
- 底部保存/恢復默認/退出＋表單標題列為 DIALOG 266 功能保留，
  原版影片畫面底部只有幫助列，此列使面板多約36px 高。
- 捲軸為 ttk 樣式，與原版 Windows 細捲軸外觀不同；
  出現時機（溢出才顯示）已對齊。
- 選項列表原版點欄位彈出列表編輯（推定），本版以 | 分隔文字編輯。

## 測試與截圖

- `test_audit14H.py`：**PASS 47 / FAIL 0**（xvfb-run）。
- 工人F `test_audit14F.py` 回歸：**PASS 48 / FAIL 0**。
- 截圖：`截圖/audit14H_designer_form.png`（Form1 空畫布）、
  `audit14H_all_controls.png`（全16控件畫布＋BrowseBox 屬性）、
  `audit14H_tab_props.png`（選項卡屬性樹）、
  `audit14H_side_by_side.png`（與原版同尺寸上下對照）。
- 未驗證：進度條預設（推定）、Windows 真機字體/DPI、
  選項列表彈出編輯原版行為。


---

## I UI逐像素量測（43項）

# Step14 工人I 清單4：UI 逐像素對齊（主視窗/抓抓/附件/小精靈/對話框）

- 範圍：`按鍵精靈9.py`、`qm_tools.py`（精確 edit）；新增 `test_audit14I.py`、截圖 `截圖/audit14I_*.png`（8 張，皆與原圖同尺寸畫布、client 區偏移約邊框/標題列，可並排對照）。
- 方法：PIL 對 `evidence/ui_ref/*_chang.png` + video_frames 做 scanline/取色量測，對照 audit14C/F 截圖同位置；差異 >2px 或色差明顯才修。不重複工人 C（tab/焦點/接線）、F（抓抓/錄製功能）、G（表頭全選/排序/跑馬燈）。
- 範圍調整註記：編輯器已歸工人J；本工人調整前已對 `qm_editor.py` 做 14 項量測修正（見文末「供 J 接手」），調整後未再改該檔。附件頁本體在 qm_editor.py，其修正亦在該節。
- 總數：**I 範圍 43 項**（主視窗 18＋抓抓/錄製/小精靈 20＋對話框/全域樣式 5；表列 46 行含 3 行共用樣式交叉引用）；編輯器 14 項另計供 J 核對，不重複計入 100 項時請注意。

## 主視窗（main_original_chang.png 1057x762，client 約 1045x718）

| # | 原圖量測 | 修正前 | 修正後 |
|---|---|---|---|
| 1 | 橫幅漸層中段 #5495b1（y=60） | #5a9db9 | #5495b1 |
| 2 | 未選分頁底 #d7f1f9（y=100） | #dceef8 | #d7f1f9 |
| 3 | 工具列底白→#ededed 漸層，中段 #f3f3f3 | #f4f8fa（偏藍） | #f3f3f3 |
| 4 | 工具列下緣 #ededed | #c8d8e2 | #ededed |
| 5 | 表頭底 #f1f1f1 | #f7f7f7 | #f1f1f1 |
| 6 | 表頭欄寬 有效56/啟動103/中止103 | 60/110/110 | 56/103/103 |
| 7 | 腳本列高約21 | 26 | 21 |
| 8 | 分類列高31（y236-266 選中列） | 32 | 31（最近清單同） |
| 9 | 左分類欄寬146（x13-158） | 148 | 146 |
| 10 | 標題 icon 16px | 32px | subsample2=16px |
| 11 | 新手入門字高約42px、藍 #4093c4 | 26pt/#2e9bd6 | 28pt/#4093c4 |
| 12 | 視頻徽章底約 #5b9eb7 | #7db8d6 | #5b9eb7 |
| 13 | 工具列高118、鈕間距約68 pitch | 高92/padx7 | pady14/padx10（高約110） |
| 14 | 新手區上下留白大 | pady10 | pady16 |
| 15 | 右上 logo 字高約38px | 24pt | 26pt |
| 16 | 底欄高44、底 #316a90（已符） | pady7 高約40 | pady9 高約44 |
| 17 | 捲軸寬約13、軌 #f0f0f0 | clam 預設約15 | 13/#f0f0f0/滑塊 #cdcdcd |
| 18 | 選中列淺藍（allcommands 選中 #cce8ff 系） | 米黃 #fdeec9（Treeview map） | #cce8ff（全域 Treeview map；Scripts 專屬米黃保留） |

## 抓抓/放大鏡/錄製/小精靈（qm_tools.py）

| # | 原圖量測 | 修正前 | 修正後 |
|---|---|---|---|
| 19 | 對話框/面板主底 #f3f3f3（picker/editor 眾數色） | COLOR_BG #ece9d8 米黃 | #f3f3f3 |
| 20 | 次底 #f0f0f0 | #f5f4ec | #f0f0f0 |
| 21 | 標題列藍 #61a4bb | COLOR_BLUE #245edb | #61a4bb |
| 22 | 底欄深藍 #316a90 | #1a46a8 | #316a90 |
| 23 | 選中分類 #3b7ca7 | COLOR_ACCENT #316ac5 | #3b7ca7 |
| 24 | 抓抓窗 810x633 含標題/邊框，client 約796x590 | client 810x633（高43） | 796x590 |
| 25 | 抓抓左欄寬102（x8-110） | 108 | 102 |
| 26 | 左欄漸層中段 #92bfd0（y300） | #a8cfe6 | #92bfd0（圖磚/logo 同步） |
| 27 | 抓抓內容底 #f3f3f3 | 白 | #f3f3f3（body/right/bottom） |
| 28 | 頁籤列 #cccccc、高34（y41-74） | #d4d0c8/30 | #cccccc/34 |
| 29 | 放大鏡 335x633 含框，client 約321x590 | 348x648 | 321x590（minsize 310x560） |
| 30 | 放大鏡內容底 #f3f3f3 | 白 | #f3f3f3 |
| 31 | 錄製工具列 327x92 僅工具列 | 560x440 大窗 | 360x190 緊湊版（保留狀態/文字區，見做不到） |
| 32 | 錄製底 #f3f3f3（眾數色） | #dbe6f0 | #f3f3f3 |
| 33 | 錄製紅鈕 #ff0000 | #e00000 | #ff0000 |
| 34 | 停止藍鈕 #000080 | #0000c8 | #000080 |
| 35 | 錄製工具列高約40（y49-87） | 36 | 40 |
| 36 | 小精靈可見寬807（右裁切，實際更寬） | 664 | 800x730 |
| 37 | 小精靈橫幅高66（y36-102） | 54 | 66 |
| 38 | 小精靈序號欄約55 | 52 | 55 |
| 39 | 小精靈清單選中淺藍 | 深藍（clam 預設） | #cce8ff（全域 map） |
| 40 | 抓抓底部列底 #f3f3f3 | 白 | #f3f3f3 |

## 對話框/全域樣式

| # | 原圖量測 | 修正前 | 修正後 |
|---|---|---|---|
| 41 | ttk 面板底 #f3f3f3 | clam 預設 #d9d9d9（過暗主因） | style "." background #f3f3f3 |
| 42 | 按鈕底 #f0f0f0、hover 淺藍 | clam 預設 | #f0f0f0 / active #e5f1fb |
| 43 | 分頁未選 #e9e9e9、選中白 | clam 預設灰 | #e9e9e9/白，padding 10x3 |
| 44 | Treeview 底白、列高20 | clam 預設 | 白/20（專屬樣式覆寫處除外） |
| 45 | 全域字體 9pt（原圖字高約13-15px） | 未設定 | FONT_SMALL |
| 46 | 捲軸 13px（同 #17，對話框共用） | 預設 | 13px |

## 供 J 接手（範圍調整前已改 qm_editor.py，14 項，勿重做）

工具列底 #f5f5f5→#f1f1f1（量測 y70）；rail 72→75、rail 鈕高 78→72；大鈕寬 72→68/高 70→66；
左欄固定 355（grid_propagate False，表單 req417 原撐大至 435）；右欄 minsize265（說明 Text 預設 80 字寬原撐大至 617，改 width=28 後 267，原圖 295）；
屬性欄 132/180→110/130、列高 22→20、組列 #f0f0f0→#e9e9e9；小 icon 欄 30→38/鈕 26→32/底 #f3f3f3；
行號欄 width5→6/白底；普通視圖 spacing 5/5→3/3（行距 28→24，原圖 24）；底部 notebook 150→160；
附件底 #f0f0f0→#f3f3f3、附件工具列 36→34、預覽欄 minsize240→260；編輯器 ttk 全域底 #f3f3f3（同 #41）。

## tk 做不到/差異明說

- 漸層底（橫幅 #66aac1→#417c9e、工具列白→#ededed、抓抓左欄漸層、編輯器工具列漸層）：tk Frame 只能平色，取中段色；Canvas 自繪可做但控件疊放/縮放成本高，未做。
- 圓角分頁/圖磚、標題列（設置/反饋在原版 OS 標題列內）、視窗邊框陰影：tk 無法，保留假標題列，故主視窗橫幅比原版 client 高約 28px、工具列相對短。
- 字體：原版微軟正黑體/新細明體渲染與 Linux 替代字體字寬不同，欄寬已照量測但文字截斷風險在 Windows 真機需再核（DPI 125% 原圖 editor 1918px 即此故）。
- 捲軸箭頭/滑塊外觀、Treeview 表頭分隔線、Notebook 分頁形狀：clam 主題近似，非 Win32 原生。
- 錄製窗原版僅 327x92 工具列；本版保留狀態文字+腳本文字區（功能需要），360x190，仍比原版大。
- 抓抓底部設置/幫助/置頂列原版截圖無此列（在選單），保留功能列。
- 有效勾選藍色方框（原圖 ☑ 藍底白勾）：tk Treeview 文字勾選只能字形 ✓/☐（工人C 已處理），無藍底。

## 驗證

- `xvfb-run -a -s "-screen 0 2000x1200x24" python3 test_audit14I.py`：**PASS 36 / FAIL 0**（量測常數 20＋GUI 實測：主視窗 1045x718、欄寬 56/103/103、ttk 底色、編輯器左右欄寬、抓抓 796x590、小精靈 800x730、錄製緊湊、8 張同原圖尺寸截圖）。
- `python3 test_engine.py`：PASS 401 / FAIL 0。
- 截圖：`截圖/audit14I_main.png`(1057x762)、`audit14I_editor.png`(1918x1137)、`audit14I_attachment.png`(1280x905)、`audit14I_allcommands.png`(1282x912)、`audit14I_picker.png`(810x633)、`audit14I_magnifier.png`(335x633)、`audit14I_elfmaker.png`(807x732)、`audit14I_recorder.png`(327x92)。
- 未驗證：Windows 真機字體/DPI、真機 tab 焦點外觀；原版 exe 未執行。


---

## J 影片6/7編輯器（46項）

# Step14 工人J 清單：編輯器逐項對齊（video6 + video7 表單）

- 範圍：只改 `qm_editor.py`；新增 `test_audit14J.py`、本清單、截圖
  `截圖/audit14J_*.png`（5 張，含與原版幀並排對照 1 張）。
- 證據：`evidence/ui_ref/video6_editor.mp4`（12.1s，1284x906，
  ffmpeg 2fps 抽幀 `video6_frames/f_001..f_024`，f_NNN≈(N-1)/2 秒）、
  `video7_editor_forms.mp4`（18.9s，1294x922，1fps 抽幀
  `video7_frames/f_001..f_019`，f_NNN≈N-1 秒）、
  `editor_original_chang.png` 等 editor_*_chang.png。
  不重複清單4_C（接線/tab/預設）、清單4_G（主視窗）、清單4_I
  「供 J 接手」14 項量測；推定明標。
- 總數：**46 項**。

## 影片流程核對

- video6：0-3.5s 我的腳本1 單分頁（無分頁列、底部腳本資訊）→
  約4s 點新建→我的腳本5（跳號）分頁列出現、空內容、底部幫助小技巧、
  屬性檔案名空白/循環1次 → 6s 新建6 → 7.5s 新建7 → 8-9.5s 連點
  紅× 依序關 7/6/5 → 回我的腳本1、分頁列消失、底部回腳本資訊。
- video7：0s 六分類全收合 → 1s 鍵盤展開 → 2-4s 滑鼠（捲動）→
  5s 控制 → 6-7s 顏色/圖形 → 8-10s 其它+插件同時展開 →
  11s 鍵盤+滑鼠同時展開 → 12s 滑鼠+控制+顏色 → 16s 插件 →
  17-18s 全部收合。多區可同時展開、非互斥（舊版註解誤稱全展開）。

## 修正項

| # | 證據/量測 | 差異 | 修正 |
|---|---|---|---|
| J01 | video6 1284x906 | 視窗 1440x860 比例不符 | geometry 1280x900、minsize 1024x700 |
| J02 | video6 0s 標題列高約42、漸層 #72b2c4→#5d9db2 | 平色 28px 無 icon | Canvas 逐列漸層高40、左小 icon、標題白粗字「按鍵精靈 - 我的腳本1」 |
| J03 | video6 右上設置/反饋+▽/—/□/× 各約42x26 | 只有設置/反饋 | 補視窗鈕四顆（選單/最小化/最大化切換/關閉，hover 變色） |
| J04 | video6 工具列高約76、icon 48x33、標籤字高約15 | 高66、標籤小字 | 鈕高74、icon 區42、標籤 FONT(10pt)、底 #f4f4f4 |
| J05 | video6 箭頭僅打開/保存/發佈右下 | 神盾誤加箭頭 | 箭頭只留 open/save/publish，位置 icon 右下 |
| J06 | video6 分隔線在保存退出後/發佈後 | 已有但貼齊 | 分隔線 padx6/pady8、工具列下緣線 |
| J07 | video6 工具列右側空白 | 右端「就緒」狀態字 | status 保留屬性不顯示（訊息走底部） |
| J08 | video6 rail 寬92、底 #d8d8d8、鈕76 | rail75/鈕68 | rail92、鈕76x86、間距照量測 |
| J09 | video6 選中底量測 #addfff（淺藍） | #cce8ff | 選中 #addfff+藍框；**非黃底**（黃為腳本 icon 本身，任務描述與量測不符，以量測為準） |
| J10 | rail_*_full 圖含文字 | 與標籤重複顯示兩次 | 用 rail_* 純 icon+文字標籤 |
| J11 | video6 左欄標題列高約26+右圖釘 | 純文字標籤 | 灰底標題列+圖釘、基本命令/全部命令小分頁保留 |
| J12 | video6/7 六分類預設全收合、灰藍圓角鈕高30底#b5bed3 | **六區預設全展開（主差異）**、方角 ridge | 預設全收合；Canvas 圓角鈕+雙圈箭頭（收合⌄/展開⌃） |
| J13 | video7 多區同時展開、左欄捲動 | 已有捲動但全展開看不出 | 點標題只開合該區、可多開、滾輪捲整表（核對保留） |
| J14 | video7 展開區白底無框、內容內縮 | groove 框+灰底 | 白底無框、鈕 padx16 內縮 |
| J15 | video7 每組右側小灰藍「插入→」約52x22 | ttk 灰鈕 | tk.Button #c9cfe0 ridge、右對齊 |
| J16 | video7 連結藍底線「如何使用鍵盤命令？」等 | 鍵盤連結缺？ | 補？；其餘連結文案逐區核對（控制/圖形顏色/其他/插件含？） |
| J17 | video7 1s 鍵盤：按鍵/類型按鍵/次數1、模擬方式提醒、按鍵組合無、暫停下拉、查詢按鍵碼 | 大致已有 | 逐欄核對保留（預設值測試斷言） |
| J18 | video7 2s 滑鼠移到 P1：X=358 Y=230 | 工人C 改空白顯示 | **顯示照影片預設值，但未抓取/編輯前插入被擋並提示**（保留 C 防假座標原則）；改值後可插入。差異說明：原版顯示即抓取值，本版顯示為預設佔位 |
| J19 | video7 滑鼠：動作左鍵單擊/次數1、相對 DX0 DY0、滾輪向上1、保存/恢復/鎖定/解除、查詢代碼、形狀特徵碼預設方式/var、X/Y 坐標 | 大致已有 | 逐欄核對保留 |
| J20 | video7 5s 控制：如果點 P1 顏色 ■P1：F2F2F2 則執行 | 空白+淺色塊 | 預設顯示同 J18 原則、色塊改黑■、插入未抓取被擋 |
| J21 | video7 控制：注意抓點、循環1遍、運算式、跳轉/調用、標記/副程式、停止運行 | 跳轉/標記為純輸入框 | 改下拉框（可編輯）、其餘核對保留 |
| J22 | video7 6s 顏色：得到指定點顏色、十字圖 0,0/Y5/X10 綠十字、GetColor、十六進制綠字提醒 | 圖底灰 #e9e9e9 | 圖底改白、其餘核對保留 |
| J23 | video7 8s 其它：延時秒1、鍵入內容文本 | 預設「文字」 | 改「文本」 |
| J24 | video7 彈出窗口（腳本暫停）框內「視窗提示內容」 | 標籤+預設你好 | 框內提示字照影片 |
| J25 | video7 運行程式 "notepad.exe" + ... | 無引號無瀏覽鈕 | 含引號預設、... 選檔、插入去引號 |
| J26 | video7 用戶自定義：普通輸入框∨/Var1/設置內容/預設0/黃底例子 | 順序與預設不同、無例子 | 照影片順序/預設、加類型下拉、黃底例子框（普通+下拉選項1\|選項2） |
| J27 | video7 設置模擬方式普通模擬+PS2 提醒；無 VB 列 | 多 VB Script 列 | 移除表單 VB 列（生成器方法保留）、模擬方式核對 |
| J28 | video7 插件三步：選擇插件下拉、選擇命令下拉+插入、參數/返回值逗號分隔 | 第二步大清單框 height9 | 改下拉框+右側插入→、參數/返回值保留、連結保留 |
| J29 | video6 分頁列高約25、當前白/非當前淺灰、紅×只在當前、左右箭頭 | 已有但單一時殘留高度 | 整列 pack_forget/重現、底色/紅×色照量測 |
| J30 | video6 新建跳號遞增、關閉依序回前一分頁、切換屬性/標題同步 | 已有（video2 實作） | 測試核對：新建遞增不重用、關至單一分頁列消失、標題/屬性/底部同步 |
| J31 | video6 中欄普通/原始檔案分頁左小 icon、高約24 | 無 icon | 加 icon、ridge 邊框、選中白粗體 |
| J32 | video6 搜索副程式下拉撐滿中欄右側 | 固定寬30字 | fill x expand |
| J33 | video6 左直式小工具列無灰框、icon 18px 間距約38 | 灰底方框鈕 | 平面鈕底同欄色、欄寬34 |
| J34 | video6 普通檢視全藍字量測 #2ea3e0 | other 黑字、設定預設 #0099ff 覆蓋 | keyboard/mouse/delay/other 全 #2ea3e0、顏色預設同步 |
| J35 | video6 標點半形：左鍵單擊, 1次/按 F5 鍵, 1次/按 "Enter" 鍵 | 全形逗號、"F5" 引號 | 顯示層半形逗號、F 鍵去引號 |
| J36 | video6 行號白底灰字、文字內縮約16、行距24 | 行號灰底 | 白底 #999、padx16 |
| J37 | video6 右欄標題列+圖釘、腳本屬性/腳本說明分頁 | 純標籤 | 灰底標題列+圖釘 |
| J38 | video6 右欄左 icon 條（文件/清單/分隔/藍箭頭/扳手+/扳手×） | 無 | 補 icon 條（原廠 side_* 圖）；功能無證據，推定切分頁/刷新/編輯/清除，明標推定 |
| J39 | video6 屬性樹列高約24、組列灰 #e8e8e8 無 icon、標籤欄約118 | 列高20、組列自加 icon | 列高24、移除組 icon、欄寬118、縮排16 |
| J40 | video6 屬性值：描述/檔案名/啟動F10/暫停空白/中止F12/全部中止F12/循環/禁止重複是/自動否/沒有設置界面 | 已有 | 測試逐值核對 |
| J41 | video6 屬性樹下方灰空白框高約64 | 無 | 補灰框（先 pack bottom 防擠壓） |
| J42 | video6 底部標題列：眼睛 icon+分頁名+右上紅×、高約28 | 無標題列、調試列常駐 | 補標題列同步分頁名、紅×收合（留重開列，點×行為影片未示推定） |
| J43 | video6 底部只有幫助/腳本資訊分頁在最下 | 四分頁在上（clam tabposition 無效） | _BottomNotebook 堆疊+自繪底部標籤列；調試資訊/變數查看調試時才加 |
| J44 | video6 調試控制列不常駐 | 繼續/單步/中止/語法檢查常駐列 | 平時隱藏、調試開始顯示 |
| J45 | video6 腳本資訊「您的腳本已經順利通過語法檢查」白底內縮 | sunken 框 | 平面白底 padx14/pady10 |
| J46 | video6 新建分頁底部幫助：小技巧1-3 藍字+[我知道了，以後不必提示]紅字 | 紅字連結在文字下方易被擠出 | 紅字先 pack bottom 確保可見、藍字小技巧原文核對 |

## 驗證

- `xvfb-run -a -s "-screen 0 1600x1100x24" python3 test_audit14J.py`：
  **PASS 43 / FAIL 0**（標題/工具列/箭頭/rail 色/六區收合/普通藍字
  逐行/屬性逐值/底部分頁/小技巧/抓點預設不可插入/表單預設/
  新建遞增/關閉分頁/多區展開/底部收合重開）。
- `python3 test_engine.py`：**PASS 401 / FAIL 0**（不退步）。
- `test_audit14C.py`：PASS 26 / FAIL 2，兩項為
  「mouse point default blank」「ctl point/color default blank」——
  依補充證據 video7 改為預設顯示+未抓取不可插入（J18/J20），
  C 測試斷言需由總清單更新（本工人不改他人測試檔）。
- 截圖：`截圖/audit14J_editor.png`（1280x900）、`audit14J_tabs.png`
  （三 分頁+幫助）、`audit14J_forms.png`（鍵盤+滑鼠展開）、
  `audit14J_help.png`、`audit14J_side_by_side.png`
  （上 video6 f_001 原版、下本版，同 1280x900）。

## 做不到/差異明說

- 標題列：Canvas 漸層可做；但 Windows 真機 OS 標題列仍在假標題列
  上方（tk 隱藏需 overrideredirect，會失工作列/縮放/Alt-Tab，
  未做），真機將多一列系統標題。
- 工具列/面板漸層（白→#e8e8e8 等）：按鈕為 Frame 只能平色，
  取中段色；圓角分頁/圖磚 tk 無法，ridge 邊框近似。
- 字體：原版新細明體系，Linux 用微軟正黑體代字，字寬略異；
  Windows 真機字體/DPI 未驗證。
- 右欄 icon 條功能、底部紅×收合行為：影片未示，推定明標（J38/J42）。
- 抓點預設顯示（358,230/F2F2F2）為佔位顯示，未抓取不可插入；
  抓抓工具抓取後自動回填表單尚未接線（需手動改值），與原版
  「上方工具列抓取」仍有差距。
- 原版 exe 僅靜態解析，未執行、未用 Wine。


---

## K 整合接線（28項）

# Step14 工人K 清單：整合 A–J 待辦

範圍：`lib/*.qml`（複製原版）、`按鍵精靈9.py`、`qm_editor.py`、
`qm_engine.py`、`qm_plugins.py`、`qm_tools.py`、`qm_help.py`、
`test_audit14C.py`、`test_audit14I.py`、`test_engine.py`（過時斷言）、
新增 `test_audit14K.py`（33 項全過）、截圖 `截圖/audit14K_*.png`（3 張）。
**共 28 項整合**（K1–K28 對應下表；測試檔內 K01–K28 為斷言編號）。

## 1) 原版 lib（B 待整合）

| # | 內容 |
|---|---|
| K1 | 複製 `evidence/original/QuickMacroPortable/lib/*.qml` 10 個（API/圖像/文件/測試/窗口/算法/系統/網游/網絡/鍵盤）到專案 `lib/`，與原版逐檔 md5 相同；既有 `常用函數.qml` 保留 |
| K2 | Lib.X.Y 可執行實測：`Lib.測試.加法(2,3)=5`、`Lib.算法.十六進制轉十進制("FF")=255`、`Lib.文件.判斷文件夾是否存在`、`Lib.常用函數.兩點距離=5` |

## 2) D19–D26 接線

| # | 內容 |
|---|---|
| K3 | D19 主視窗讀 qmacro.ini：`_load_settings` 以原版鍵覆蓋（General EndHotkey、BeginnerHelpShow 兩鍵、Upgrade AutoCheck、MacroMgr ActiveTab、Backup LastRevision、MacroEditor ScriptLineRecomposeTips、MacroAttach 模式、SysHokey 單步/步過）；自創鍵仍存 qmacro_py.ini。qmacro.ini 路徑跟隨 CONFIG_PATH 目錄（測試暫存不污染專案） |
| K4 | D19 主視窗寫回 qmacro.ini：`_save_settings/_close` 同步原版鍵＋CQMacroMainFrameLastPos 視窗位置（保留未知區段、重讀合併編輯器/幫助窗的更新）；啟動還原位置（尺寸在螢幕內才套用）與 ActiveTab（0寫/1找/2賣/3會員對映為推定） |
| K5 | D19 抓抓儲存點改原版檔：qm_tools Picker [Position] 改讀寫 qmacro.ini（CP950、保留其他區段），舊 qmacro_py.ini 位置讀取相容 |
| K6 | D19 編輯器讀寫 qmacro.ini：[MacroAttach] 附件檢視模式（切換即存）、[CEditMacroMainFrameLastPos] 位置還原/關閉保存（尺寸合理才套用、還原時不置中覆蓋） |
| K7 | D20 工具選單讀 [ExternalProgramToolbar] Name/Path（`qmacro_external_tools`＋$WindowsPath/$SystemPath/$EXEPath 依環境變數展開，未給目錄保留變數不編造）；添加/刪除工具寫回同區段（刪光不復活預設）；舊 [Tools] 自訂工具在無 qmacro.ini 時遷移接在原版四工具後；腳本對比 TortoiseMerge 不存在走內建對比 |
| K8 | D21 編輯器高亮改 `highlight_spans`+`SYNTAX_COLORS`：字串 darkgray #a9a9a9、註釋 darkgreen #006400、/* */ 多行註釋、"" 跳脫、超連結六前綴下底線；數字色保留（syntax.xml 無此項）且不入字串/註釋 |
| K9 | D22 折疊改 `outline_blocks`：While/For/With/Sub/Function/Event/Do/VBSBegin 八區塊巢狀配對、Exit X 忽略 |
| K10 | D23 `_EXTRA_KEYWORDS` 併入 `COMMAND_ONLY_KEYWORDS`：UBound/Replace 補高亮＋補全（Preserve/Randomize 已有） |
| K11 | D24 批註儲存：RawConfigParser+optionxform=str 不 lower 大小寫；內容以 base64url 編碼鍵儲存，含 `=`/`:`/`%` 不壞，舊明文鍵讀取相容、保存時遷移；主視窗存設定同改 Raw+保留大小寫（不破壞批註編碼鍵） |
| K12 | D24 批註高亮改 `annotation_spans`：英文完整詞、中文子字串、字串/註釋內不標 |
| K13 | D25 qm_tools 九色統一：`ANNOTATION_COLORS/load_annotation_colors` 直接轉出 qm_script 同一物件/函數，刪副本與脆弱正規式（屬性換序/單引號可解析）；編輯器改 import qm_script 版 |
| K14 | D26 引擎 `step_over()`：frame 深度判定，子程序內部不停、回同層下一句停（斷點在 Call 行實測 breaks=[2,3]） |
| K15 | D26 編輯器調試列加「步過[Shift+ScrollLock]」鈕；單步/步過標籤與視窗內熱鍵讀 qmacro.ini [SysHokey]（ScrollLock 系綁定，非 ScrollLock 自訂 vk 只顯示標籤、未綁定明說） |
| K16 | D26 AutoCheck 改存 qmacro.ini [Upgrade]（qm_help show_whatsnew，舊 qmacro_py.ini 讀取相容） |

## 3) A 待整合

| # | 內容 |
|---|---|
| K17 | 主視窗新手幫助入口：幫助選單「新手幫助」＋新手入門圖磚改接 `qm_help.show_beginner_help`（快速引導仍由查看選單進入）；勾選存 qmacro.ini [BeginnerHelpShow]。未做啟動自動彈出（避免每次啟動打擾，HelpShowState 僅保存） |
| K18 | Importer 嚮導接線：工具選單「導入工具嚮導」三步窗（增加腳本/資料夾/移除/全部移除→導入），.Q/.txt 入腳本目錄、.qml 入 lib/，同名照 STRING 114（中止/重試換名/忽略=放棄當前，與主程式導入語意不同已分開實作），寫 Import.log（format_import_log）；.txt 無 Syntconv.dll 轉換、以新腳本封裝降級明說 |
| K19 | 升級接線：幫助選單「升級說明」開 whatsnew 窗＋AutoCheck 存原版鍵；本復刻不連線檢查新版，不宣稱已是最新 |
| K20 | WQM 接線：工具選單「網頁按鍵精靈(WQM)」開 `qm_help.show_wqm_info`（關於/版本/模式/錄製模式/綁定模板/官網連結，wqm.exe 本體未復刻明說） |

## 4) E 轉交

| # | 內容 |
|---|---|
| K21 | Net.DialUp 非 Windows 回 False＋TracePrint（不拋錯，Goto 重撥邏輯可運作）；HangUp 同理；rasdial OSError 回 False。空連線名仍拋參數錯 |
| K22 | Console.ReadLine stop 喚醒：daemon 執行緒 os.read 逐位元組（避 input() stdin 鎖卡住直譯器關閉）＋輪詢引擎 stop 事件，停止回 "" 後 checkpoint 結束；被遺棄讀取可能吃掉下一行（降級同 WaitKey） |
| K23 | File/Pic 等插件路徑映射與引擎一致：qm_plugins._resolve 改委派引擎 `_resolve_win_path`（C:\→base_dir/C/、反斜線正規化），File.OpenFile("C:\…") 實測落映射檔 |
| K24 | 主視窗 Repeat/trace 同型修：移除 log=trace（TracePrint 兩遍）、EndScript/ExitScript 後不依 Repeat 再跑 |
| K25 | 編輯器調試同型修：移除 log=trace、exit_requested 不再跑一輪 |

## 5) 過時斷言修正

| # | 內容 |
|---|---|
| K26 | test_audit14C 抓點 2 項：改 video7 證據斷言（預設顯示 P1：X=358 Y=230、P1：F2F2F2）＋未抓取插入被擋實測（J18/J20） |
| K27 | test_audit14I 2 項：rail75→92、side38→34（J08/J33 video6 量測取代 I 舊值） |
| K28 | test_engine 儲存點鍵名 1 項：原版 qmacro.ini 格式 `Key=value` 無空格（原斷言 configparser 的 `Key = value`） |

## 做不到/僅保存明說

- [MacroEditor] ScriptLineRecomposeTips、[Backup] LastRevision、
  [CDialogLastPos]：已讀寫保存，無對應功能行為（腳本行重組提示/
  備份輪替 revision/對話框位置未接 UI）。
- ActiveTab 對映、MacroAttachViewMode=0 對應大圖示：推定（D 已明標）。
- 非 ScrollLock 的單步/步過自訂 vk：編輯器視窗內未綁定（全域熱鍵
  註冊屬主視窗 HotkeyListener，未接調試動作）。
- Importer 舊版轉換（Syntconv）、升級連線檢查、WQM 本體：降級如上。
- Windows 真機：$WindowsPath 展開、rasdial、視窗位置還原、熱鍵
  未實機驗證（Linux/Xvfb 驗證）。

## 驗證（全表）

| 測試 | 結果 |
|---|---|
| test_audit14A.py | PASS 27 / FAIL 0 |
| test_audit14B.py | PASS 43 / FAIL 0 |
| test_audit14C.py | PASS 29 / FAIL 0 |
| test_audit14D.py | PASS 36 / FAIL 0 |
| test_audit14E.py | PASS 44 / FAIL 0 |
| test_audit14F.py | PASS 48 / FAIL 0 |
| test_audit14G.py | PASS 34 / FAIL 0 |
| test_audit14H.py | PASS 47 / FAIL 0 |
| test_audit14I.py | PASS 36 / FAIL 0 |
| test_audit14J.py | PASS 43 / FAIL 0 |
| test_audit14K.py | PASS 33 / FAIL 0 |
| test_engine.py | PASS 401 / FAIL 0 / SKIP 0 |

GUI 測試以 xvfb-run 執行。截圖：`截圖/audit14K_main.png`、
`audit14K_editor.png`（調試列含步過鈕）、`audit14K_beginner.png`。

---

## 附錄：清單4_A.md

# Step14 工人A 清單4：Help / Importer / update / wqm 靜態字串 + STRING 未用對應

- 範圍：只改 `qm_help.py`、`qm_translate.py`；新增 `test_audit14A.py`、截圖 `截圖/audit14A_beginner_help.png`。
- 證據：`evidence/original/QuickMacroPortable/{Help,Importer,update,wqm}.exe` 僅靜態解析（`strings` ASCII/UTF-16 + PE 資源 STRING/DIALOG/MENU lang 1028 自寫解析器），未執行、未用 Wine；`evidence/decompile/main_dialogs.txt` STRING；`qmacro.ini`、`annotation.xml`（Big5 解碼）。
- 前三輪已 grep 確認不重複：BeginnerHelp/Importer 嚮導/PatchUpgrade/WQM 關於與模式/STRING62224/62104-62117/HELP_TOPICS 路徑此前皆未入實作（61892 小技巧編輯器已用，本輪不重複計）。
- annotation.xml 核對（不計項）：九色 ff00ff/變量、ffaa00/常量、0066ff/過程、007777/自定義1、770077/2、777700/3、55aa55/4、aa5555/5、5555aa/6 與 `qm_tools/qm_script.ANNOTATION_COLORS` 逐項一致，無需修正。
- 總數：**24 項真修正**。推定處明標「推定」。

| # | 證據出處 | 修正內容 |
|---|---|---|
| 1 | Help.exe 表單 Big5 標題（0x2e4df/0x2e697/0x2e84d）+ 主 STRING 62224 | 新增 `BEGINNER_HELP`：標題「按鍵精靈-新手幫助」、三主題「什麼是小精靈？/官方視頻教程/按鍵會員有什麼好處？」（此前完全缺失） |
| 2 | Help.exe UTF-16 URL×3 | 三主題 URL 入 `BEGINNER_HELP.urls`：zy.anjian.com/videomanual、vrbrothers mymacro.htm、bbs tid=113817；主題↔URL 對應為推定（視頻教程↔videomanual 明確，其餘二者推定） |
| 3 | Help.exe UTF-16 `\\qmacro.ini/BeginnerHelpShow/NewShowState` + qmacro.ini `[BeginnerHelpShow] HelpShowState=1/NewShowState=1` | `beginner_help_defaults()` 預設皆 True；`show_beginner_help()` 勾選存 `qmacro_py.ini` 同區段同鍵（勾選顯示文字無證據，UI 標「推定」） |
| 4 | Help.exe VS_VERSION（anjian / 1.00）+ ShockwaveFlash 控件/LoadMovie | 版本/公司入字典；註明原版內嵌 Flash、本復刻改連結開啟為降級（推定對應） |
| 5 | Importer STRING 101–118 全表 | 新增 `IMPORTER_STRINGS` 原文全表（含 STRING102 原版錯字「按鍵8QMScript」保留並加註） |
| 6 | Importer DIALOG 130/132/133（400×214） | `IMPORTER_WIZARD`：嚮導三步標題、歡迎文（.txt/.Q/.qml）、增加腳本/增加資料夾/移除/全部移除、正在導入/導入完成/查看日誌檔 |
| 7 | Importer DIALOG 100 + VS_VERSION 1.1.0.9541 | 關於 Import：Import 1.0 版、版權所有 (C) 2010、QMacro's macro importer. |
| 8 | Importer STRING 102 + ASCII `/CURRENTFOLDER`、`/IMPORT`、`/INSTALL` | 新增 `parse_importer_args()`：/?、/file:、/install、/import:、/currentfolder，大小寫不分 |
| 9 | Importer STRING 105–112/110/111 + ASCII `Import.log`、84 個 `-` 分隔線、`%d/%d` | 新增 `format_import_log()`：開始導入/不用轉換/==>轉換/轉換失敗/不能識別/成功導入+用時毫秒+成功失敗條數/導入完成/分隔線 |
| 10 | Importer STRING 114 vs 主 STRING 61927 | `importer_conflict_text()` 並註明語意差異：Importer「忽略」=放棄導入當前腳本，主程式「忽略」=覆蓋，不可混用 |
| 11 | Importer STRING 103/104/113/115/116/117/118 | 檔案篩選（指令檔 *.txt;*.Q、命令庫 *.qml）、未選檔/成功/不存在/失敗/拖放與按兩下提示入字典供接線 |
| 12 | Importer ASCII `Syntconv.dll ConvertScriptFile/SetNotifyHwnd`、`RefreshMacroList`、`IMPORTERRUNING/VxQMRunning`、TortoiseMerge `/base:/theirs:` | 轉換引擎/通知刷新/單例偵測/對比工具記錄於 `IMPORTER_WIZARD`（後二者用途為推定） |
| 13 | update.exe STRING 105（唯一中文訊息） | `UPDATER.error`「發生錯誤，檔更新失敗。」此前缺失 |
| 14 | update.exe ASCII `PatchUpgradeProfile.INI`、`update\\`、`.bak`、`Files/MainAppName`、`QMRunning`、`"%s%s" -%s` + VS_VERSION 1.0.0.1/(C)2013 | `UPDATER` 全記錄；QMRunning 與重啟命令格式用途標推定 |
| 15 | 主 STRING 62104/62105/62106/62107/62117/117（未用） | `UPGRADE_MESSAGES` + `upgrade_status_text()`：離線/有新版/已最新/#1027 升級檔出錯/下載完畢/下載錯誤，未知狀態回 STRING105 |
| 16 | wqm DIALOG 241 + STRING 128 | `WQM` 關於：關於WQM、版本號 1.20.691、WQM 1.20、Copyright 2009-2012 +「WQM（網頁按鍵精靈）是按鍵精靈旗下作品」 |
| 17 | wqm .rdata UTF-16 URL×6 + STRING 110/208 | index/help/getscript/navi + 百度/穀歌搜索 URL 與「點這裡用 百度/穀歌 搜索」 |
| 18 | wqm STRING 149–151 + MENU 190/249 | 模式瀏覽/開發/運行；並保留 MENU249「調試模式」與 MENU190「開發模式」兩處原文差異（`tray_modes`），不擅自統一 |
| 19 | wqm .rdata 綁定模板原文 | `WQM.bind_template` + `wqm_bind_script()`：`ProcessID=Plugin.Web.Bind("%s.exe")/Delay 2000/If ProcessID=0…EndScript` |
| 20 | wqm .rdata `GetMacroList/RunMacro/AddMacroContent/RefreshMacroList`、`WQM.ini`、`picker.exe` + MENU215 抓點抓色 | IPC 名/設定檔/picker 入 `WQM`（picker 對應抓點抓色為推定） |
| 21 | wqm STRING 109/119/123/127/137–143/61491 | `WQM.messages`：WQM正在運行/沒有運行/資訊提示/腳本開始停止/下載完成失敗/等待載入/先綁定目錄/綁定失敗/腳本名不能為空 |
| 22 | wqm DIALOG 216 設置錄製模式 | `WQM.record_modes`：網頁模式（HTML 元素、FLASH 無效）/模擬模式（鍵鼠、支援最小化後臺）說明原文 + 記錄鍵盤操作/滑鼠點擊/滑鼠軌跡 |
| 23 | 主 STRING 62059/62063–62072/62074/62075/62077–62079/62109–62113/140（未用） | `HELP_TOPICS` 22 項：intro、鍵盤/滑鼠/控制/其他/VBS/插件/找色找圖 howtouse+example、神盾/設置/Flash教程/附件/取坐標/模擬方式手冊路徑、qmacro.chm |
| 24 | 主 STRING 108 全表 + STRING 62060 中鍵雙擊 | `qm_translate.NORMAL_VIEW_TEMPLATES` 77 條全表（此前散用無稽核表）；修 bug：`MiddleDoubleClick/H/S` 此前被誤譯「調用副程式」，現譯「〈滑鼠〉中鍵雙擊」且 `parse_editable/build_editable` 支援 |

## 驗證
- `python3 test_audit14A.py`：**PASS 27 / FAIL 0**（獨立可跑）。
- 截圖：`截圖/audit14A_beginner_help.png`（xvfb-run 實拍 `show_beginner_help`）。
- 待整合（非本工人檔案）：主視窗新手幫助入口接 `show_beginner_help`；導入嚮導/升級/WQM 資料供主程式與工具接線。

---

## 附錄：清單4_B.md

# Step14 清單4_B（工人B：lib/*.qml + plugin/*.ini）

範圍：`lib/*.qml` 10 檔函數逐個核對實作（qm_commands 內建庫目錄）、
`plugin/*.ini` 17 檔參數名稱/預設值/順序逐項核對 PLUGIN_UI 與插件實作簽名。
只改 `qm_plugins.py`、`qm_commands.py`；新增 `test_audit14B.py`（PASS 43/FAIL 0），
既有 `test_engine.py` PASS 401/FAIL 0。
證據路徑下稱 `lib/`、`plugin/` = `evidence/original/QuickMacroPortable/{lib,plugin}/`；
範例 = `evidence/original/QuickMacroPortable/QMScript/`。前三輪清單已 grep，
以下不重複（PLUGIN_UI 本體、182 方法顯示、ByRef 等為前輪成果，本輪只修其
插入合法性、順序與命令樹同步、實作預設/簽名變體）。
推定/降級逐項明標；無證據不編造數值。

## 一、lib/*.qml 內建命令庫（10 庫 47 函數）

原「我的命令庫」節點 children 為空、qm_commands 無任何 lib 函數資料。
新增 `BUILTIN_LIB_FUNCTIONS` 目錄 + `builtin_lib_commands()`，並補齊
「我的命令庫」子節點（10 庫/47 函數）。Function 插入賦值形式
`變量名=Lib.庫.函數(參數)`、Sub 插入 `Call Lib.庫.函數(參數)`，
參數名與順序照 qml 宣告原文。

1. **API.qml 6 函數**：查找窗口句柄（窗口類名，窗口標題）Function、
   激活窗口並置前（窗口句柄）、設置窗口透明度（窗口句柄，透明度 0~255）、
   設置窗口鼠標穿透（窗口句柄）、取消窗口設置（窗口句柄，模式 0/1）、
   運行程序（程序路徑），後五者 Sub。證據：lib/API.qml 各宣告與例子註解。
2. **圖像.qml 2 函數**：查找屏幕圖片數量（左坐標，上坐標，右坐標，下坐標，
   圖片路徑，相似度）Function、無限屏幕截圖（左坐標，上坐標，右坐標，
   下坐標，保存圖片路徑，文件格式）Sub；後者內部呼叫
   Plugin.Pic.PrintScreen 參數序與 Pic.ini 一致。證據：lib/圖像.qml。
3. **文件.qml 7 函數**：讀取指定行文本內容（文本路徑，行數）Function、
   刪除指定行文本內容（文本路徑，行數）、替換指定行文本內容（文本路徑，
   文本內容，行數）、插入文本內容到指定行（文本路徑，文本內容，行數）、
   遍歷指定目錄下所有文件名（文件夾路徑）Function、遍歷指定目錄下所有
   文件夾名（文件夾路徑）Function、判斷文件夾是否存在（文件夾路徑）
   Function。證據：lib/文件.qml（遍歷文件名函數體回傳賦值名有編碼缺字，
   目錄以宣告名為準）。
4. **測試.qml 5 函數**：移動（a,b）、Yidong(a,b)、連接（a,b）Sub、
   加法（a,b）Function、彈出窗口（）Sub。證據：lib/測試.qml；
   範例命令庫調用演示.Q 以 Lib.測試.移動 呼叫。
5. **窗口.qml 2 函數**：得到鼠標在窗口上位置（）Function（內部
   Plugin.Window.MousePoint + GetClientRect，參數序合 Window.ini）、
   彈出對話框（提示內容，等待時間，提示標題，顯示樣式）Function。
   證據：lib/窗口.qml。
6. **算法.qml 13 函數**：結構數組排序（數組，返回類型 0全部/1最小/2最大）、
   提取字串符中所有數字（字符串）、提取漢字拼音首字母（中文漢字）、
   中文漢字轉拼音（中文漢字）、隨機字符串（位數）、隨機數字串（位數）、
   隨機取姓名（）、得到字符串中字母的數量（字符串）、十六進制轉十進制
   （十六進制字符串）、洗牌（字符串內容）、判斷是否在一條直線上
   （起點x/y，終點x/y，判斷點x/y）、角度計算（中心點x/y，移動點x/y）
   皆 Function，乘法表生成器（）Sub。證據：lib/算法.qml 各宣告/例子。
7. **系統.qml 1 函數**：結束進程（映像名稱）Sub（WMI Terminate）。
   證據：lib/系統.qml。
8. **網游.qml 4 函數**：前台喊話（數組內容，每句間隔秒，循環時間秒）、
   方形漸開線（中心點x/y，兩點間距離，圈數）、圓形漸開線（中心點x/y，
   兩點間距離，遞增半徑，圈數）、橢圓漸開線（中心點x/y，兩點間距離，
   橫坐標範圍），皆 Sub。證據：lib/網游.qml。
9. **網絡.qml 4 函數**：獲得網頁源文件（網頁地址）、獲得外網IP地址（）、
   發送郵件（你的郵箱帳號，你的郵箱密碼，發送郵件地址，郵件主題，
   郵件內容，郵件附件）、獲取網絡時間（），皆 Function。
   證據：lib/網絡.qml。
10. **鍵盤.qml 3 函數**：鍵盤組合鍵（鍵盤碼，模擬方式 0普通/1硬件/2超級）、
    鍵盤按鍵組（鍵碼組，模擬方式，毫秒延時）、KeyList（鍵碼組，模擬方式，
    毫秒延時），皆 Sub；內部 Plugin.Sys.GetTime 計時合 Sys.ini。
    證據：lib/鍵盤.qml。

## 二、plugin/*.ini 順序/名稱同步到命令樹與 PLUGIN_UI

11. **插件命令樹方法順序改照 ini**：原樹 File 以 OpenFile 起、Sys 以
    GetTime 起、Bkgnd 以 LeftClick 起、Media Play 在 Beep 前、Memory
    讀取類在優先級前、Office CloseXls 在 ReadXls 前、Web 順序散亂等，
    17 分類方法順序全數改依 plugin/*.ini 簽名出現序（經 PLUGIN_UI 核對）。
    證據：plugin/*.ini 各檔行序。
12. **刪除命令樹 RGBToColor 節點**：Color.ini 無此簽名，合併 RGB 為
    GetRGB（把紅綠藍份量轉化為顏色RGB值）；實作別名保留相容。
    證據：plugin/Color.ini。
13. **分類名三處照 ini**：Memory「內存插件」→「內存/進程插件」、
    GetSysInfo「系統信息插件」→「獲取系統信息（兼容老版本，不推薦使用）」、
    BkgndColor 補「（兼容老版本，不推薦使用）」。證據：plugin/Memory.ini、
    GetSysInfo.ini、BkgndColor.ini 首行。
14. **Window.CloseEx 順序與中文名**：PLUGIN_UI 原置於 Close 之後且名
    「關閉窗口」；ini 順序為前段退出/關閉、SendKeyUp 之後完全關閉，
    改移至 SendKeyUp 後、名「完全關閉窗口」。Close=退出、CloseEx=完全
    關閉為依 ini 順序與 DLL 兩方法對映（**推定**，同前輪標明）。
    證據：plugin/Window.ini。
15. **Color.FindMutiColor 說明模板**：ini 另有一行說明「…從指定區域…
    左上往右下，多點特徵串$6，相似度$7」，原 PLUGIN_UI 說明缺方向，
    補齊；FindMutiColorEx 說明 ini 右值未譯（GBK 殘留），維持繁體
    「查找方向$8」照其簽名。證據：plugin/Color.ini。
16. **File.ReadFileEx 說明用字**：「讀取文件$1裡的所有內容」→ ini 原文
    「讀取文件$1里的所有內容」。證據：plugin/File.ini。
17. **PLUGIN_UI 插入格式非法字元 8 處**：ini 簽名說明文字直接進插入會成
    非法語法，改合法占位/範例預設（簽名顯示仍照 ini）：GetRGB
    (R<10進制>,…)→(R,G,B)、SetAttrib（讀/寫/顯示/隱藏）→"讀"、
    ExitOS(0註銷、1關機、2重啟）→模式占位（不預設 0 註銷免誤執行）、
    Window.Top（置頂/取消）→0（0=置頂，全面測試.Q）、Msg.ShowScrTXT
    字體<16進制>顏色→"0000FF"（範例色）、Media.Play 音樂<wav,mp3,mid>
    路徑→"音樂路徑"（原含逗號會拆成多參數）、Memory.SetProcessLive
    進程等級1-6→進程等級、Web.Refresh（正常刷新/強制刷新）→0
    （0=正常，Web.ini）。證據：各 plugin/*.ini 簽名 + 範例全面測試.Q。
18. **命令樹插入參數名/預設修正 10 處**：File.DeleteFolder 目標文件夾→
    "目標文件"（File.ini）、GetFileLength "目標文件"→"文本內容"
    （File.ini 簽名）、SetAttrib 未引號變量→"讀"、Window.Top 置頂或取消
    變量→0、Web.Refresh 模式→0、Media.Vol（音量值）→50（範例
    Vol(50)）、Media.Beep（音頻頻率，時間）→(523,200)（範例首音）、
    Color.GetPixelColor 模式→0、Memory.FindBinary 改值→改值要大於等於1
    （Memory.ini 第 7 參數名）、Msg.ShowScrTXT 左/上/右/下/字體顏色→
    ini 全名+"0000FF"。證據：各 plugin/*.ini、範例多媒体Media插件.Q。

## 三、插件實作簽名/預設值修正（qm_plugins.py）

19. **區域座標反向正規化**：Color/ColorEx/Bkgnd/Pic 找色/多點/形狀/
    找圖/計數原以原 x1/y1 加偏移，傳（右下，左上）時 backend 交換擷取
    但回傳座標錯誤；新增 `_region()` 先交換。證據：plugin/Color.ini 等
    簽名為左上/右下，backend.capture_region 交換行為（qm_win32）。
20. **相似度夾值與預設統一**：新增 `_sim()` 夾 0~1（傳 90 百分比不再
    當精確比對）；CountColor/FindMutiColor/FindShape 省略相似度原預設
    1.0、其餘模糊類 0.9 不一致，統一 0.9（**推定**，比照基本命令
    FindColorEx/FindPic 模板 0.9；範例皆給全參數，CountColor 範例為 1）。
    證據：plugin/Color.ini、ColorEx.ini、範例顏色Color插件.Q。
21. **ColorEx 截圖快照有狀態化**：PrintScreen 原只擷取回 1、Free 無作用、
    後續找色仍即時擷取；改存快照、回遞增圖片下標（起始 1，**推定**）、
    FindColor/FindMultiColor/FindShape/FindPic 以快照裁切（快照外補黑，
    **推定**）、Free（可帶下標參數，範例/測試寫法）釋放後回即時。
    證據：plugin/ColorEx.ini「屏幕範圍截圖［圖片下標］」「釋放屏幕截圖信息」。
22. **Color.GetPixelColor 模式參數**：原忽略第 3 參數；ini 僅列「模式」
    無取值、範例未用，省略/0 一般取色，非 0 明確提示降級同 0
    （**推定/降級**，不編造模式語意）。證據：plugin/Color.ini。
23. **Color.GetRGB 分量夾值**：原 &0xFF 繞回（256→0），改夾 0~255
    （**推定**，比照 VB RGB）。證據：plugin/Color.ini
    「R<10進制>,G<10進制>,B<10進制>」。
24. **File.WriteFileEx 句柄變體**：範例獲取窗口信息.Q
    WriteFileEx(fileHandle,...) 第一參數為 OpenFile 句柄，原實作當路徑
    建立名為句柄數字的新檔；改數值且為已開句柄時寫入該檔案。
    證據：範例獲取窗口信息.Q、plugin/File.ini 追加說明。
25. **File.WriteLine 行尾不重複**：內容已帶 \r\n 時原再補一行尾多一空行，
    改僅未帶行尾才補（同 WriteFileEx 既有作法）。證據：plugin/File.ini
    「向文件$1寫入一行文本$2」。
26. **File.WriteINI 重複鍵去重**：同小節重複鍵原全數改寫保留多筆，
    ReadINI 取第一筆易讀舊值；改只保留第一筆更新值。
    證據：plugin/File.ini WriteINI/ReadINI 簽名。
27. **Office.ReadXls/WriteXls 路徑參數變體**：全面測試.Q
    WriteXls(1,1,1,Text,XmlPath)/ReadXls(1,1,1,XmlPath) 末參數為文件
    路徑，原實作忽略會讀寫先前開啟檔；改與目前開啟檔不同時先 OpenXls。
    證據：範例全面測試.Q、plugin/Office.ini 基本簽名。
28. **Memory 移動步長值域**：Find8/16/32Bit/FindString/FindBinary 步長
    0/負數原默默改 1，改明確報錯且驗證先於 Windows 檢查；省略預設 1
    （**推定**）；ReadString 長度省略預設 255 註明推定。
    證據：plugin/Memory.ini「移動步長」「長度」。
29. **Media.Vol 值域/Beep 預設明標**：Vol 超 0~100 原默默夾值，改明確
    報錯（值域**推定**，範例 Vol(50)）；Beep 省略頻率 800/時間 200
    註明**推定**預設（ini 無預設，範例皆給全）。
    證據：plugin/Media.ini、範例多媒体Media插件.Q。
30. **Pic.FindPic 別名定位明標**：Pic.ini 僅列 PrintScreen，實作
    FindPic/FindPicEx 為別名擴充，註明推定簽名且不列入 PLUGIN_UI；
    區域/相似度同第 19/20 項正規化。證據：plugin/Pic.ini 僅一法。

## 未做/待整合（誠實清單）

- **專案 lib/ 缺原版 10 個 qml**：目前僅常用函數.qml，Lib.API.查找窗口句柄
  等插入後執行需 lib/API.qml 等檔案存在（引擎 _LibNamespace 以
  Import 名稱.qml 載入）。複製原版素材非本工人檔案所有權
  （只改 qm_plugins.py/qm_commands.py），待整合者將
  evidence/original/QuickMacroPortable/lib/*.qml 複製進專案 lib/。
- ColorEx 快照語意（下標起始、快照外補黑、Free 帶參數）與
  GetPixelColor 模式、相似度省略預設、Beep/Vol 值域皆推定/降級，
  原版 DLL 未執行驗證，待 chang Windows 真機確認。
- Pic.PrintScreen 存 .jpg 仍為 BMP 內容降級（既有 trace 提示），
  本輪未改；Window Close/CloseEx 對映仍為推定（第 14 項）。

---

## 附錄：清單4_C.md

# Step14 工人C 清單（DIALOG tab/預設/標題、MENU 未接線、主視窗/編輯器截圖差異）

- 範圍：只改 `按鍵精靈9.py`、`qm_editor.py`；新增 `test_audit14C.py`、本清單、截圖 `截圖/audit14C_*.png`（5 張）。
- 證據：`evidence/decompile/main_dialogs.txt`（MENU/DIALOG/STRING）、`evidence/ui_ref/main_original_chang.png`、`editor_original_chang.png`、`editor_mouse_chang.png`、`editor_open_menu_chang.png`、`editor_save_menu_chang.png`、`editor_publish_menu_chang.png`。不重複前三輪清單項目；推定明標。
- 總數：**34 項**。

## 主視窗 `按鍵精靈9.py`

1. **循環執行對話框修復（DIALOG 136）**：舊版引用不存在的 `self._prop_repeat_type/_prop_repeat_num`（屬性面板已改 `_prop_state`），點擊即 AttributeError；改讀 `_prop_state`，版面照模板「我想讓這些動作」＋循環 N 次/循環到按中止鍵為止/循環一段時間（小時/分鐘/秒直列）＋右側直列「確 定/取 消」，tab 序＝單選→次數→單選→時/分/秒→確定→取消，預設焦點依模式、Enter 確定、Esc 取消，0 值警告 STRING 112。
2. **設置「預設值」完整重置（DIALOG 237）**：舊版漏重置腳本目錄/介面主題/全部停止與全部中止擷取框/普通視圖代碼顏色/編輯器字體；補齊（全部中止重置為空白，見第 4 項）。
3. **設置/字體對話框 tab 序與鍵盤（DIALOG 237/238）**：底列視覺序預設值→確定→取消（模板 x=225/290/354），舊版 pack(side=right) 使 tab 序與視覺相反；加 Esc 關閉、預設焦點分頁列；字體對話框確定→取消、Enter/Esc、預設焦點確定。
4. **全部中止熱鍵預設空白（主原圖）**：舊版自創 F11（證據無 F11），原圖主視窗屬性面板「全部中止熱鍵」為空白；預設改 0/空白，未設定不註冊全域熱鍵，設置/屬性面板/HELP 同步，保存不再強制回填 122。
5. **主視窗截圖差異（main_original_chang.png）**：工具列標籤「發佈 ▾/神盾 ▾」改「發佈/神盾」（原圖小三角在 icon 旁、不在文字內）；右上設置/反饋、底部官網/論壇去除按鈕框（highlightthickness=0，原圖純文字）；有效勾選字形 ☑→✓（替代字體下 ☑ 近空白框，與原圖藍勾不符）。
6. **MENU 436 幫助選單原文**：幫助(&H)/按鍵精靈官網/按鍵精靈論壇/分隔線/關於 (&A)...（含 underline）；查看選單「刷新」改「刷新腳本列表」（MENU 156/157 原文）。
7. **未選腳本提示（DIALOG 553）**：改原文「您未選中腳本，請選中一個腳本再重試。」（舊版自創「請先選擇一個腳本！」）。
8. **導入腳本 tab/焦點（DIALOG 192）**：預設焦點腳本內容框、Esc 關閉，tab 序＝內容→導入檔案名→讀取剪貼板→讀取腳本檔案→瀏覽按鍵網→導 入 腳 本→取 消（底列視覺序）；檔案已存在對話框預設焦點安全選項「終止」、Esc/Enter 同終止。
9. **分享腳本源碼複製/存檔目前內容（DIALOG 184）**：文字框可編輯但舊版複製/存檔用開啟時原文；改用目前內容，加 Esc、tab 序與預設焦點。
10. **對比腳本補關閉鈕**：舊版無關閉按鈕（只能按 X）；補「關閉」、Esc、預設焦點對比下拉、tab 序。
11. **備份腳本鍵盤（DIALOG 272）**：備份中 Esc＝取消本次備份、完成後 Esc/Enter＝OK 關閉；預設焦點取消鈕、完成後焦點移 OK。
12. **定時運行預設/驗證**：預設焦點延遲分鐘並全選、Enter 確定、Esc 取消、tab 序；每日時/分超出 0-23/0-59 明確警告（舊版 mktime 靜默進位）。
13. **屬性熱鍵擷取對話框鍵盤**：預設焦點確定、Enter 確定、Esc 取消、tab 序擷取框→確定→取消。
14. **腳本工作管理員接線（DIALOG 597/STRING 62281/62283/62293/62256/62265/62267）**：補「運行選中的腳本」（舊版未接線），按鈕文字照 STRING 原文（去自創符號前綴）、狀態「暫停/運行中」、刷新；Esc 關閉、預設焦點清單。
15. **刪除工具對話框**：tab 序清單→刪除→取消（舊版相反）、預設焦點清單、Enter/雙擊刪除、Esc 取消。
16. **刪除所有選定腳本（STRING 118）**：列表可多選但舊版只刪第一支；改逐支停止並刪除（含同名 .ini），確認訊息列全部檔名，失敗彙總。
17. **運行日誌/腳本庫對話框鍵盤**：Esc 關閉、預設焦點清單、tab 序清單→按鈕列。

## 編輯器 `qm_editor.py`

18. **視窗標題空格（editor_original_chang.png）**：「按鍵精靈-我的腳本1」改「按鍵精靈 - 我的腳本1」（視窗標題/標題列/調試標題全處）。
19. **屬性樹熱鍵預設（原圖）**：暫停/繼續熱鍵未設定顯示空白（舊版「無」）；全部中止熱鍵缺鍵時以中止熱鍵 F12 為預設（原圖 F12，**推定**同中止；舊版自創 F11），屬性表單與修改判定預設同步，學習中心文字同步。
20. **發佈→導出腳本接線（MENU 348）**：舊版只保存＋訊息未導出；改存檔對話框複製 .Q，成功訊息照 STRING 62081。
21. **發佈→分享腳本源碼接線（DIALOG 184）**：舊版只彈訊息；改本地源碼視窗可複製到剪貼板/保存為檔案（原版連網頁面，本地降級明說），Esc/tab/預設焦點齊備。
22. **發佈→製作加密腳本接線（MENU 348）**：舊版只彈訊息；改與主視窗同一 .Qe 簡單封裝輸出（非原版 qme 格式，訊息明說降級）。
23. **設置界面→沒有設置界面接線（MENU 447）**：舊版只改狀態列；改清 QUI、Type=2、設計器重載、標記未保存、屬性樹刷新。
24. **設置界面→選擇OCX界面接線（MENU 447）**：舊版只彈訊息；改選 .ocx 存 SetupOCXFile、Type=0，保存同步不被空設計器覆寫回 Type=2，屬性樹顯示「OCX界面」（本復刻版不載入 OCX 執行，狀態列明說）。
25. **資源庫 MENU 355 接線**：補修改/新建/導出/刷新（舊版僅刪除），右鍵選單同序；新建照 DIALOG 371「命令庫名稱:」＋STRING 62346 不合法提示；視窗加寬 780 使八鈕列不截斷（截圖發現）。
26. **修改命令庫編輯對話框**：MENU 355「修改」開啟 .qml 編輯、保存後刷新資源庫，Esc/tab/預設焦點齊備。
27. **查找/查找並替換預設（MENU 214）**：查找欄預設帶入選取文字/游標所在詞並全選（舊版恆空白）、預設焦點查找欄、Enter 查找下一個、Esc 關閉、tab 序（查找模式不含隱藏替換欄）。
28. **批註預載既有高亮（DIALOG 375）**：已批註內容開啟時預載原高亮色（舊版恆第一色，按確定會改色）；內容全選、tab 序內容→高亮→對所有腳本有效→清空內容→刪除批註→確定（模板底列序）。
29. **VB Script生成器預設（DIALOG 202）**：第二步清單預設選第一項並生成結果（舊版無選取，確定必報錯）、預設焦點清單、Enter 確定、Esc 放棄。
30. **屬性熱鍵擷取預設值一致**：缺鍵時擷取框預設同屬性樹（啟動 F10/中止 F12/全部中止同中止），舊版顯示「無」與樹不一致；Enter/Esc/tab/預設焦點確定。
31. **循環屬性對話框標題（DIALOG 136）**：「腳本循環」改模板標題「循環執行」；預設焦點模式下拉、Enter/Esc/tab。
32. **查詢按鍵碼即時顯示（DIALOG 148/原圖）**：原圖無「查詢」鈕；移除按鈕改輸入即時顯示（同查詢滑鼠代碼），清空時結果同步清空。
33. **基本命令抓點預設空白（DIALOG 149/151）**：滑鼠移到/如果點坐標與顏色舊版寫死 chang 截圖值 P1：X=358 Y=230、F2F2F2，未抓點按插入會插入假座標；改預設空白，空白插入改狀態列提示請先抓點/抓色。
34. **附件預覽/學習中心鍵盤**：Esc 關閉、預設焦點關閉鈕/教學清單、tab 序。

## 驗證

- `python3 -m py_compile 按鍵精靈9.py qm_editor.py` 通過。
- `xvfb-run -a -s "-screen 0 1600x1000x24" python3 test_audit14C.py`：**PASS 28 / FAIL 0**（主視窗預設/選單、循環對話框開啟、設置預設值、暫存目錄多選刪除、編輯器標題/屬性樹/表單預設/查詢按鍵碼、查找/批註/MENU355/447/發佈接線、資源庫按鈕、VB 生成器）。
- `python3 test_engine.py`：**PASS 401 / FAIL 0 / SKIP 0**（不退步）。
- 截圖（Xvfb 實拍）：`截圖/audit14C_main.png`、`audit14C_editor.png`、`audit14C_repeat.png`、`audit14C_settings.png`、`audit14C_library.png`；資源庫按鈕截斷已由截圖發現並加寬修正後重拍。

## 未驗證/降級

- Windows 真機字體/DPI 下版面、真機 tab 焦點外觀未實機驗證（Linux/Xvfb 替代字體）。
- 全部中止熱鍵編輯器預設 F12 為原圖推定（同中止熱鍵）；主視窗空白為原圖直接證據，兩處不一致照各自截圖。
- OCX 界面僅存檔不載入執行；分享源碼本地降級（原版連網）；.Qe 非原版加密格式。
- 原版 exe 僅靜態解析，未執行、未用 Wine。

---

## 附錄：清單4_D.md

# Step14 工人D 清單：qmacro.ini / annotation.xml / command.ini / syntax.xml / whatsnew

範圍：只改 `qm_script.py`、`qm_icons.py`，新增 `test_audit14D.py`（36 項全過）、本清單。
證據：`evidence/original/QuickMacroPortable/qmacro.ini`（13 區段 39 鍵）、`annotation.xml`（九色）、
`doc/command.ini`（122 節）、`doc/syntax.xml`、`doc/whatsnew.txt`（10 版 306 條），皆 CP950 位元組實測。
不重複前三輪：Step12A 已做 [Position] 儲存點持久化與 annotation 解析器初版、qm_help 已做
[Upgrade] AutoCheck、Step11 已做外部工具選單與 EndHotkey=F12 預設——以下只列殘餘不一致。
**共 26 項**：D1–D18 已在所有權檔案內修好（純函數/正規表，待整合接線者明標），
D19–D26 為設定在主檔/編輯器/其他模組、只記錄待整合（未改那些檔案）。

## 一、qmacro.ini 全部鍵核對（D1–D8）

| # | 證據 | 原行為 | 修正（qm_script.py） |
|---|---|---|---|
| D1 | qmacro.ini 全文 13 區段 39 鍵 | 無正規表，設定散落各檔自創鍵名（qmacro_py.ini [General] stop_hotkey/show_guide、[Tools]、[Annotation]），原版鍵多數無人讀寫 | 新增 `QMACRO_DEFAULTS` 原文順序/大小寫/值，實測與原檔逐鍵一致；`parse/dump/load/save_qmacro_ini` 保留未知區段鍵、% 不插值、CP950+CRLF 存檔、`include_defaults` 補齊不覆寫 |
| D2 | `[SysHokey]` StepInHotkey=145/Mod=0、StepOverHotkey=145/Mod=4 | 無人讀；編輯器只有「單步[ScrollLock]」鈕、無步過、無熱鍵綁定（whatsnew 8.20 步過調試支援熱鍵修改） | `qmacro_hotkeys()` 回 end/step_in/step_over=(123,0,F12)/(145,0,ScrollLock)/(145,4,Shift+ScrollLock)；保留原版拼字 SysHokey（少 t），不可改 SysHotkey |
| D3 | `[ExternalProgramToolbar]` Name0-3/Path0-3，路徑含 $WindowsPath/$SystemPath/$EXEPath | 主視窗四工具硬編 notepad/calc/mspaint、腳本對比改內建；自訂工具存自創 [Tools]，原版變數路徑無展開邏輯 | `qmacro_external_tools()`+`expand_qmacro_path()`：依序號讀、缺號停、無資料回原版四工具；未給目錄保留變數原文不編造 |
| D4 | 三視窗位置區段 CEditMacroMainFrameLastPos/CQMacroMainFrameLastPos/CDialogLastPos（Maximize/Left/Top/Right/Bottom） | 主視窗/編輯器固定 geometry（1045x718/1440x860），不記上次位置（whatsnew 8.0 編輯器自動記憶上次關閉視窗狀態） | `qmacro_window_rect()` 解析+寬高+不合理矩形回 None；註明編輯器 Left=-8 為最大化邊框、1928x1048 是該機狀態不可硬套預設 |
| D5 | `[BeginnerHelpShow]` HelpShowState=1/NewShowState=1（兩鍵） | 主視窗只有單一 show_guide，兩種顯示狀態合併成一 | `qmacro_state()` 分別回 help_show/new_show |
| D6 | `[MacroEditor]` ScriptLineRecomposeTips=1 | 無人讀，腳本行重組提示無開關 | `qmacro_state()["script_line_recompose_tips"]` |
| D7 | `[MacroAttach]` MacroAttachViewMode=0；`[MacroMgr]` ActiveTab=0；`[Backup]` LastRevision=5 | 附件檢視模式不持久化（編輯器 init 詳細資訊、建頁又改大圖示，前後不一致）；主視窗不記分頁；自動備份輪替不記 revision | `qmacro_state()` 回 attach_view_mode(夾限0-3)/attach_view_name/active_tab/backup_last_revision；模式序照 MENU256 選單（大圖示/小圖示/列表/詳細資訊），0 對應哪種無直接證據已明標推定 |
| D8 | `[General]` EndHotkey=123/EndHotkeyMod=0 | 主視窗用自創 stop_hotkey/stop_hotkey_mod，與原版鍵不互通 | `qmacro_hotkeys()["end"]` 以原版鍵為準（整合時主視窗改讀此鍵） |

## 二、annotation.xml 九色與編輯器高亮（D9–D11）

| # | 證據 | 原行為 | 修正 |
|---|---|---|---|
| D9 | annotation.xml 九色：ff00ff變量/ffaa00常量/0066ff過程/007777/770077/777700/55aa55/aa5555/5555aa 自定義1-6 | 九色表在 qm_tools 與編輯器各一份副本，易漂移；qm_tools 解析正規式要求 color 在 tag 前、雙引號、自閉合，屬性換序即解析失敗退回預設 | qm_script 新增正規 `ANNOTATION_COLORS`+`parse_annotation_xml`（屬性換序/單引號/#色/entity/非自閉合皆可、無效色略過、同 tag 留第一）+`dump_annotation_xml` 往返；實測原檔逐項一致 |
| D10 | whatsnew 8.11 批注中文名；annotation 推薦色分變量/常量/過程 | 編輯器 `_apply_annotations` 純子字串比對：批註 Var 會把 Variable 半截上色，字串/註釋內也上色 | `annotation_spans()`：英文數字完整詞、中文子字串、字串/註釋內不標、長內容優先不重疊 |
| D11 | annotation.xml 宣告 encoding=gb2312、實際 Big5 | （Step12A 已知） | 解析走 decode_text CP950/GBK 評分，宣告不實不影響；dump 保留原宣告照原版結構 |

## 三、command.ini / syntax.xml 殘餘不一致（D12–D16）

| # | 證據 | 原行為 | 修正 |
|---|---|---|---|
| D12 | command.ini [UserVar] 下拉型格式/舉例用全形冒號 `DropList{"選項0"："值0"\|...}=2`（範例 .Q 用半形） | `parse_uservars` 只切半形冒號，照 command.ini 舉例寫的腳本選項全錯（實測 default 變整串） | 半形/全形冒號皆收（引號內冒號保留）；大括號改引號外配對，說明含 `}` 不誤吞 |
| D13 | syntax.xml COLOR_DATA：關鍵字 0000ff、字串 darkgray、註釋 darkgreen；BLOCKS 含 /*...*/ WholeText=true、//、' | 編輯器字串色 #c00000、註釋 #008000 與原文不符；`_highlight` 逐行掃描不認 /* */（whatsnew 9.10 多行註釋在源碼視圖不上色、區塊內關鍵字照樣藍）；字串 "" 跳脫引號被切斷 | `SYNTAX_COLORS` 原文色票 + `highlight_spans()` 純函數：多行註釋跨行、"" 跳脫、//與'行註釋、關鍵字不分大小寫完整詞、HYPERLINKS 六前綴（http/ftp/mailto/file/telnet/gopher，字串/註釋內不標） |
| D14 | syntax.xml OUTLINE_DATA 八區塊 While-Wend/For-Next/With-End With/Sub/Function/Event/Do-Loop/VBSBegin-VBSEnd，Exit X 五項 Ignore | 編輯器 `_fold_starts` 只折 Sub/Function/Event，While/For/Do/With/VBS 區塊不能折疊 | `outline_blocks()`：巢狀堆疊配對、Exit X 忽略、字串/註釋內關鍵字遮罩、回 ReplaceString 標籤 |
| D15 | syntax.xml OPTIONS：WordDelimeters（LT/GT/AMP 佔位 <>&）、SpecialDelimiters=";.{}\n"、IntelliSenseChars="." | 無正規常數，補全前綴規則自創 | `SYNTAX_WORD_DELIMITERS`（還原 <>&）/`SYNTAX_SPECIAL_DELIMITERS`/`SYNTAX_INTELLISENSE_CHARS`/`SYNTAX_HYPERLINK_PREFIXES` |
| D16 | command.ini 122 節（104 節有格式、共105行，[UserVar] 標準/下拉兩段；18 節無格式：End If 等10+Preserve/UBound/True/False/Randomize/Replace/Beep/DimEnv）；syntax 關鍵字缺 Preserve/UBound/Randomize/Replace 四字 | 無 command.ini 解析器；編輯器額外關鍵字只補 Randomize/Preserve，UBound/Replace 無高亮無補全 | `parse_command_ini()`（多行格式、UserVar 兩段串接不覆寫、無格式節 format=""）；`COMMAND_ONLY_KEYWORDS` 四字表供編輯器補齊 |

## 四、whatsnew 功能核對（D17）

| # | 證據 | 核對結果 |
|---|---|---|
| D17 | whatsnew.txt 10 版（9.51.11790 2013.02.26 → 8.00.6874）306 條 | 新增 `parse_whatsnew()`+`WHATSNEW_LATEST`，實測 10 版 306 條、首尾版本正確。與本範圍相關且已由 D 項覆蓋：9.10 多行註釋（D13）、8.20 步過熱鍵（D2）、8.0 記憶視窗狀態（D4）、8.11 批注中文名（D10）。其餘條目（QUI 控件/插件/抓抓/小精靈）屬其他工人領域，前三輪已核對者不重列 |

## 五、qm_icons 殘餘（D18 已修）與待整合清單（D19–D26，未改非所有權檔）

| # | 證據/位置 | 問題 | 處置 |
|---|---|---|---|
| D18 | qm_icons.icon_path/get_icon | "app.PNG" 變 app.PNG.png 查無；scale 傳字串/小數 zoom 拋錯被吞、整顆 icon 消失；app/app.png 重複 cache | 已修：副檔名大小寫不敏感+目錄大小寫比對、scale 正規化、cache 鍵正規化；新增 `available_icons()` 供缺圖稽核 |
| D19 | 按鍵精靈9.py `_load_settings/_save_settings` | 設定全存 qmacro_py.ini [General] 自創鍵，不讀原版 qmacro.ini 任一鍵（BeginnerHelpShow/ExternalProgramToolbar/MacroMgr/視窗位置/EndHotkey） | 待整合：改用 qm_script qmacro_* 讀寫原版鍵；自創鍵（theme/script_dir 等無原版對應者）保留 qmacro_py.ini |
| D20 | 按鍵精靈9.py 工具選單+`_load_custom_tools` [Tools] | 四工具硬編、自訂工具與原版 [ExternalProgramToolbar] Name/Path 不互通、$EXEPath 等不展開 | 待整合：`qmacro_external_tools()` 產生選單，添加/刪除工具寫回同區段 |
| D21 | qm_editor.py `_highlight` 色票與逐行掃描 | 字串 #c00000/註釋 #008000 不符 syntax.xml；/* */ 不上色；超連結不標 | 待整合：改用 `highlight_spans()`+`SYNTAX_COLORS`（關鍵字傳 qm_engine.SYNTAX_KEYWORDS+COMMAND_ONLY_KEYWORDS） |
| D22 | qm_editor.py `_fold_starts` | 只折 Sub/Function/Event | 待整合：改用 `outline_blocks()` |
| D23 | qm_editor.py `_EXTRA_KEYWORDS` | 缺 UBound/Replace 高亮補全 | 待整合：併入 `COMMAND_ONLY_KEYWORDS` |
| D24 | qm_editor.py `_save/_load_annotations` 用 configparser 預設 | 批註內容當鍵名被 lower() 改大小寫、含 `=`/`:`/`%` 會壞；與 annotation.xml 格式無關 | 待整合：optionxform=str+RawConfigParser，或改存 annotation 專用格式；高亮區間改 `annotation_spans()` |
| D25 | qm_tools.py `load_annotation_colors` 正規式 | 屬性換序/單引號解析失敗（D9） | 待整合：改 import qm_script 版（介面相同），刪雙份九色表 |
| D26 | qm_editor.py 調試列、qm_help.py AutoCheck | 步過鈕/Shift+ScrollLock 熱鍵缺（D2）；AutoCheck 存 qmacro_py.ini [Upgrade] 與原版區段鍵名已一致、僅檔名不同 | 待整合：調試列加步過鈕+兩熱鍵綁定讀 `qmacro_hotkeys()`；AutoCheck 檔名隨 D19 一併決定 |

## 驗證

- `python3 test_audit14D.py`：**PASS 36 / FAIL 0**（含原版五檔實測：qmacro 逐鍵、annotation 九色、
  command.ini 122節/104有格式、whatsnew 10版306條）。
- `python3 test_engine.py`：**PASS 401 / FAIL 0**（無回歸）。
- 未驗證：D19–D26 整合後的 UI 行為（非本工人檔案，未改）；MacroAttachViewMode=0 對應檢視模式為推定；
  mod 位元 4=Shift 沿用 hotkey_name 既有推定；Windows 真機視窗位置還原/熱鍵未實機驗證。

---

## 附錄：清單4_E.md

# Step14 清單4（工人E）：範例腳本逐個行為核對

證據：`evidence/original/QuickMacroPortable/QMScript/**/*.Q` 共 66 支範例。
方法：Mock backend（test_engine.FakeBackend，Delay 封頂 5ms、每支 3 秒逾時後 stop）
逐支實跑 ＋ 指令簽名盤點（Plugin 約 110 個方法、內建命令參數個數）。
檔案所有權：只改 `qm_engine.py`、`qm_runner.py`；測試 `test_audit14E.py`（44 項全過），
既有 `test_engine.py` 401 項全過無回歸。

實跑結果（修正後）：45 支 OK；10 支 TIMEOUT(stop)（多為範例本設計的無限迴圈：
OnScriptExit、多線程測試、重啟、方形漸開、網游帳號輸入器、間隔技能；
獲取窗口信息為 FakeBackend FindEx 永遠回 222 的 mock 假象；
顏色Color／全面測試為插件層全螢幕掃描慢，引擎無錯誤）；
1 支 TIMEOUT(stuck)（控制台 Console.ReadLine stdin 阻塞，插件層）；
10 支 ERR（VB插件第三方 DLL、Memory.SetProcessLive、Encrypt.Md5File 缺檔、
Net.DialUp、Web 系列 6 支無 Chrome 除錯埠——皆插件層，見文末轉交清單）。

## 修正清單（28 項）

### 引擎核心語意
1. **OnScriptExit 執行期錯誤也觸發**（OnScriptExit子程序.Q:11-14）：原錯誤直接穿透、
   清理子程序不跑；改 pending 模式，先跑 OnScriptExit 再往外拋原錯誤。
2. **EndScript／主線程 ExitScript 設 `exit_requested` 旗標**（QQ消息發送器.Q:27、
   退出腳本運行演示.Q:5）：runner 據此停止 Repeat，不再無限重發。
   子執行緒 ExitScript 只結束該執行緒、不設旗標（多線程測試.Q:41）；
   子執行緒 EndScript 改為結束整支（原只結束子執行緒）。
3. **TracePrint 輸出兩遍**（日誌信息記錄演示.Q:4-6 等所有 TracePrint 範例）：
   runner 同時傳 `trace=` 與 `log=` 同一 callback，引擎兩路都送；
   runner 移除 log 參數，引擎 `_trace` 亦加 `log != trace` 去重。
4. **member 參數只求值一次**（建立備忘錄.Q:39 `a=myfile.ReadLine` 同型）：
   `Trim(f.ReadLine)` 被 _NULL_PROPAGATE 檢查＋函數本體各存取一次 Ref.value，
   ReadLine 被呼叫兩次、多吃一行甚至 EOF 報錯；`_member_ref` 加快取
   （VB 傳屬性 ByRef 本為 copy-in/copy-out，語意一致）。
5. **無 Call 陳述式呼叫、第一參數加括號**（全面測試.Q:105
   `wshshell.run ("%comspec% /c regsvr32 /s scrrun.dll"),0,True`）：
   原 parser 把 `(cmd)` 當完整參數列、後面 `,0,True` 又當新呼叫，
   執行報「此值不可呼叫」；現正確解析，括號同時為強制 ByVal。
6. **座標／次數銀行家捨入**（OnScriptExit子程序.Q:5-6、鼠標熱鍵功能.Q:6-8
   sin/cos 浮點座標）：命令整數參數原 int() 截斷、系統性偏小 1；
   改 `_bankers_int` 與 CInt 一致（MoveTo 1.6,2.5 → 2,2）。
7. **陣列索引／Dim 大小銀行家捨入**（數組區域查找多色.Q:9-14 陣列用法同型）：
   原 a(1.6)=a(1)，與字串函數（Left 2.6→3 字）不一致；現 a(1.6)=a(2)。
8. **WaitKey／WaitClick 可停止**（網游通用帳號輸入器v1.Q:18、WQM-一鍵註冊QQ帳號.Q:55）：
   原 backend 等待阻塞、stop 喚不醒；改 daemon 執行緒等待＋主執行緒輪詢
   stop/pause（暫停期間等到的鍵等 resume 後才回）。
   降級明標：被遺棄的等待執行緒只讀鍵盤狀態、不做動作。

### Windows 路徑正規化（新 helper `_resolve_win_path`）
9. **FSO 全面套用路徑解析**（建立備忘錄到桌面上並定時提醒.Q:4-9
   `SpecialFolders("desktop") & "\備忘錄.txt"`、查找相同顏色.Q:28-35、
   全面測試.Q:89 `c:\sys.txt`）：非 Windows 時反斜線→斜線、`C:\x`→`<base_dir>/C/x`、
   相對路徑以 base_dir 為基準。原在 Linux 產生 `~/Desktop\備忘錄.txt` 字面檔名。
   含磁碟機 rest 去前導斜線（腳本寫 `c:\\sys.txt` 雙反斜線時不丟棄 base）。
10. **LogStart／LogStop 路徑與控制代碼**（日誌信息記錄演示.Q:2 `LogStart "C:\a.log"`）：
    路徑正規化、立即建父目錄＋append 開檔、每句 flush；
    LogStop／run 結束／Restart 前關閉。原父目錄不存在時每句靜默失敗。
11. **PutAttachment 路徑正規化＋DLL 登記**（VB插件測試.Q:1 `".\plugin"`、
    引用其他目錄下的插件.Q:3 `"c:\"`）：釋放出的 .dll/.ocx 登記
    `registered_plugins`，之後派送正確報「第三方 DLL 無法載入」而非未定義函數。
12. **Import／FindPic 路徑正規化候選**（命令庫調用演示.Q lib 引用、
    附件直接查找圖形.Q:5-11）：`.\lib\測試.qml` 等反斜線路徑與附件 basename 比對。

### TextStream／FSO 語意
13. **WriteLine 增量寫入**（查找當前鼠標所指點的顏色相同個數.Q:62-65 寫 7931 行）：
    原每行重寫整個 buffer（O(n²)），該範例逾時；改開檔控制代碼逐 chunk
    append+flush（Big5 優先、失敗 UTF-8），8000 行 0.69s→0.09s，範例 0.79s 跑完。
14. **CreateTextFile／OpenTextFile(mode8) 立即建檔**（建立備忘錄.Q:8-9 同型）：
    原延遲建檔，緊接 FileExists 檢查回 False；現 mode2 立即截斷建檔、
    mode8 立即建立。寫已關閉檔案報錯、Close 冪等。
15. **OpenTextFile create=True 先建檔再開**（論壇發腳本的格式自動編排.Q:55
    `OpenTextFile(fSourceName, ForReading, True)`）：原 mode=1 檔案不存在先 raise，
    create 永遠走不到；現先建檔。
16. **ReadLine 讀過結尾拋錯 62**（查找相同顏色.Q:40、論壇格式.Q:57 皆有
    AtEndOfStream 守衛）：VB 錯誤 62（Input past end of file）；原回 "" 掩蓋錯誤。
    注意：既有腳本若靠回 "" 判斷需改用 AtEndOfStream。

### CreateObject／GetObject／TypeName
17. **TypeName 不外洩內部類名**（全面測試.Q:508 `TypeName(oExcel)="Application"`）：
    QMObject 加 `qm_type_name`，各類別標 FileSystemObject／Dictionary／WshShell／
    RegExp／TextStream／File／Folder／Drive／Err／Stream／Match／Matches；
    原回 `_FSO` 等內部名。
18. **Excel.Application 降級物件**（全面測試.Q:507）：先試 win32com 真 COM，
    失敗才 stub（TypeName="Application"、Visible／DisplayAlerts、
    Workbooks.Open/Add、Quit）＋TracePrint 明說降級。
19. **UserAccounts.CommonDialog 降級物件**（論壇格式.Q:20-29）：
    Filter／InitialDir／FileName 屬性可存取，ShowOpen／ShowSave 回 0
    （視同取消，腳本走 Else 結束）；原 CreateObject 直接報錯整支停掉。
    降級物件未知屬性改拋錯，引擎才會退回無括號方法呼叫（`objDialog.ShowOpen`）。
20. **GetObject WMI 降級**（全面測試.Q:109、164-165）：`winmgmts:` moniker
    先試 win32com，失敗降級 `_WmiService`，ExecQuery／InstancesOf 回空集合
    （For Each 無項目）＋TracePrint 明說。

### WScript.Shell
21. **Run cmd 翻譯**（全面測試.Q:88 `ws.run"cmd /c systeminfo >>c:\sys.txt",0,true`、
    105-107）：非 Windows 時展開 %comspec%／%VAR%、剝 `cmd /c` 前綴、
    磁碟機路徑改寫到映射位置並先建父目錄讓 `>>` 成功。
    降級明標：systeminfo 不存在時 sh 仍建轉向檔（內容空）、回非零碼，腳本續行。
22. **Run 回傳值**（全面測試.Q:107）：未等待回 0（原回 backend pid）；
    等待回結束碼。
23. **Popup 逾時回 -1**（獲取窗口信息.Q:13「3秒後窗口自動關閉」）：
    `Popup(text,秒,title,buttons)` 以執行緒跑 msgbox、join timeout，逾時回 -1。
    降級明標：逾時後對話框本體是否關閉由 UI bridge 決定。

### Declare API
24. **ByVal String 可寫回**（調用API演示（測試）.Q:10、52-53 標題=Space(255)）：
    ctypes 路徑字串參數一律 `create_string_buffer`（max(4096,len+1)）＋writeback；
    原 ByVal 傳 immutable bytes 不寫回，Windows 真機 GetWindowText 標題永遠空白。
    未驗證：Windows 真機實測（本環境無 Windows）。
25. **DLL 不可用時 backend 模擬**（調用API演示.Q:9-25、50-57）：
    GetForegroundWindow、GetWindowTextA/W（寫回 buffer、回長度）、
    GetWindow／GetNextWindow 回 0 結束遍歷、Sleep（走 _delay 可停止）、
    GetTickCount、MessageBoxA/W、URLDownloadToFile 回失敗碼 1＋TracePrint
    明說不真下載（範例以 =0 判斷成功自然跳過）、SetCursorPos、
    GetCursorPos（雙 Ref 版）、GetAsyncKeyState、Keybd_event。
    不認識的 API 仍明確報錯。該範例由 ERR 變 OK。

### 找色
26. **FindCenterColor／FindColorEx 中心模式效能**（數組區域查找多色.Q:14）：
    原建 786k 點 list+sort，找不到約 1.21s、三色逾時；
    改中心環掃（半徑≤128，環半徑超過最佳距離即停）＋全圖候選取最近，
    範例 0.68s 跑完。注意：中心模式 tie-breaking 與舊 sort（距離→y→x）可能不同。
27. **FindColorEx 模糊／一般找色效能**（區域模糊找色打怪.Q:1）：
    精確用 bytes.find；模糊用 bytes regex 通道範圍 lookahead 候選＋像素對齊
    驗證（pos%3==0）；mode2 取最後、mode0 取第一（全面測試.Q:553-572）。
    模糊找不到 1.12s→0.27s（含 FakeBackend capture 本身約 0.2s）。
28. **FindPic 圖檔不存在回 -1,-1**（全面測試.Q:575-580、附件直接查找圖形.Q:5-11）：
    兩支皆以 intX>0 判斷、Else 分支即為「沒找到」設計；原 raise 讓整支停掉。
    現視為未找到並 TracePrint 明說缺哪個檔。

## 簽名核對結論
- Plugin 約 110 個方法（Bkgnd／Color／Console／Encrypt／File／GetSysInfo／
  Media／Memory／Msg／Net／Office／Pic／QMVBPlugin／Sys／Web／Window）
  參數個數大致與實作相符；引擎側簽名無缺漏（範例用到的內建命令全可派送）。
- 待插件層確認：Office `ReadXls` 3/4 參、`WriteXls` 4/5 參
  （全面測試.Q:511、513 用多一參的路徑版）、FSO `OpenTextFile` 2/3 參、
  WMI `ExecQuery` 1/3 參（後兩者引擎已相容）。
- Repeat 盤點：Type0/Number1 共 60 支；Type1 共 6 支（我的腳本1、QQ消息發送器、
  自動刷網頁、鼠標熱鍵功能、鼠標鎖、右鍵連點器），Number 有垃圾大值，
  Type1 忽略 Number 正確。

## 探測確認「本來就正確、未改」
Dim 在 UserVar 後不清值（間隔技能.Q:11）；字串運算 `"2"+1=3`；
Select Case 字串 "2" 命中 Case 2、Case 1 To 10、Case Is >3、多值 Case；
`&H7D7045B4`=2104509876；RestartScript DimEnv 保留、一般全域重置、
OnScriptExit 只在最後一次；GetThreadID 主=0、子=1 起；
ByRef 陣列元素（ColorToRGB／GetCursorPos／FindColor 寫 a(0),a(1)）；
InStr 2/3/4 參、Split 4 參含尾隨分隔符；lib.測試.* 巢狀引用；
OnScriptLoad 在 UserVar 預設後、主程式前執行且改值生效。
已知不修：`Static` 報未定義（VBScript 本不支援，正確）；
TracePrint 多參數／Array 報錯（範例無此寫法）；IfColor 無效 mode 靜默當 exact（無證據）。

## 非所有權觀察／轉交（插件層與主視窗，未修）
- Memory.SetProcessLive Mock 拋錯（內存進程Memory插件.Q:8）。
- Encrypt.Md5File 缺檔拋錯（加解密Encrypt插件.Q:6）。
- Net.DialUp 拋錯，但範例註解說失敗回 False（網絡Net插件.Q:3-6），
  會造成 Goto 重撥邏輯失效，建議插件層改回 False。
- Web Html* 無 Chrome 除錯埠拋錯（網頁 5 支＋網頁Web插件.Q）。
- Console.ReadLine stdin 阻塞、stop 喚不醒（控制台Console插件.Q:7）。
- Color.FindMutiColor／FindShape 全螢幕逾時（顏色Color插件.Q:20、29）。
- Pic PrintScreen jpg 降級 BMP、路徑字面檔名（圖像Pic插件.Q:3、7）；
  File 插件 `C:\` 路徑映射與引擎新映射（base_dir/C/）不一致，建議統一。
- VB插件測試.Q 第三方 DLL 無法載入屬既有限制，錯誤訊息已明確。
- 主視窗（按鍵精靈9.py，非所有權）可能有同型 Repeat／trace 重複問題，轉交父代理確認。

## 未驗證事項
- Windows 真機：Declare ByVal String 寫回、Popup 對話框本體逾時關閉、
  Shell Run 真 cmd 行為、Excel／WMI 真 COM 路徑。
- WaitKey／WaitClick 被遺棄等待執行緒在真 backend 的副作用（僅 Mock 驗證可停止）。
- 模擬實跑不等於實機驗證；全面測試.Q 在 3 秒 harness 內未跑完
  （插件層全螢幕掃描慢），但已越過 WMI／Sys／Memory／FindPic 等段落無引擎錯誤。

---

## 附錄：清單4_F.md

# Step14 工人F 清單：抓抓/錄製/設計器/附件/小精靈

範圍檔案：只改 `qm_tools.py`、`qm_designer.py`、`qm_win32.py`（另新增
`test_audit14F.py`、本清單、截圖 `截圖/audit14F*.png`）。
證據：`evidence/ui_ref/` picker_color/mouse/magnifier、designer、attachment、
elfmaker、allcommands、recorder_toolbar 截圖＋video3_frames；
`evidence/decompile/picker_dialogs.txt`、`recorder_dialogs.txt`、
`main_dialogs.txt`（DIALOG 167、MENU 159、STRING 61893-61901）；
`evidence/icons_raw/`。不重複前三輪（清單/清單2/清單3）已修項。
**共 37 項。**

## 抓抓 Picker（qm_tools.py）

| # | 證據 | 差異 | 修正 |
|---|---|---|---|
| F01 | DIALOG 296 視窗永遠在最上面 vs DIALOG 377 放大鏡視窗置前/主界面置頂 | 兩設定 OR 合併、互相覆寫，放大鏡永遠 topmost | 主窗/放大鏡置頂分離，設定頁同步放大鏡 |
| F02 | picker 設定 ini | 單一壞值使全部設定放棄；寫入非 int 崩潰 | 逐鍵容錯讀寫 |
| F03 | DIALOG 129 資訊列（坐標/顏色/大小/隱藏網格 id=1469） | `_img_info`/`_img_grid_btn` 建了未 pack，永遠看不到 | 圖像頁底部資訊列可見＋顯示/隱藏網格鈕 |
| F04 | DIALOG 289 圖像頁 | 縮圖 step=int(1/scale)，照片尺寸與抓點/框選座標錯位 | step 向上取整，scale 以抽樣尺寸為準 |
| F05 | 同上 | 畫布 resize 不重繪，截圖當下尺寸未定縮圖卡小圖 | canvas `<Configure>` 重繪 |
| F06 | 同上 | 換圖舊抓點/框選/代碼留在新圖；歷史無上限 | 換圖清除；歷史上限 10 張；上一張/下一張依位置 disabled |
| F07 | DIALOG 289 保存到；STRING 62157 未命名 | 保存到預設資料夾，截屏自動保存 open 資料夾失敗；打開目錄開到父層 | 資料夾補 `未命名.bmp`；打開目錄認資料夾本身；另存初始名修正 |
| F08 | DIALOG 289 抓圖說明 PrintScreen；DIALOG 377 多點熱鍵 | PrintScreen 無綁定；多點熱鍵未切抓多點模式，每按清前一點；圖外點也加入 | 綁 `<Print>`；熱鍵切抓多點＋範圍檢查 |
| F09 | DIALOG 292 獲取 id=1101（樹下方）；截圖句柄頁 | 無「獲取」鈕；拖動圖示用 ◎ 文字；刷新無圖 | 補獲取鈕；拖動圖示用未用圖 `hand.png`；刷新用 `refresh.png` |
| F10 | DIALOG 292 SysTreeView32；video3 f012-f020 子窗分支 | EnumWindows 只有頂層，樹永遠無子節點；深層插入掛錯層；篩選下拉只有空值 | 後端 `window_children` 遞迴展開、祖先鏈插入、篩選填實際類名且可依類名找 |
| F11 | DIALOG 292 當前父視窗；STRING 62121 | 父視窗靠 tools 內 ctypes；句柄 0 殘留舊欄位；生成代碼標題含引號破壞 | 後端 `window_parent`；0 清欄位；引號跳脫 `""` |
| F12 | DIALOG 290/滑鼠截圖：CTRL、ALT 皆勾選、Q/+W/E | Ctrl 或 Alt 任一即觸發，與勾選組合不符 | 須與勾選修飾鍵完全一致（預設 Ctrl+Alt+Q/W/E） |
| F13 | DIALOG 290 滑鼠形狀1-3 預覽框、抓滑鼠方式預設/方式一 | 預覽框永遠空白；方式一無作用；生成用空值填 0 | 預覽畫游標箭頭；方式傳後端（方式一熱點雜湊，作法推定）；未獲取不生成 |
| F14 | DIALOG 293；STRING 62155 | 顏色 10 進制負數/超範圍、RGB>255 靜默截斷互轉；帶入放大鏡仍勾後臺句柄 | 值域驗證警告；帶入時取消指定句柄 |
| F15 | DIALOG 376 相似度/自動連續找間隔；STRING 62148 1-65535 | 相似度打字被 Scale 回寫 %.2f；間隔 1-49 被夾 50 | 同步抑制回寫；間隔照 1-65535 |
| F37 | picker 設定 ini | 開啟抓抓即寫 qmacro_py.ini（init 呼叫保存） | init 只套用不保存，使用者改設定才寫 |
| F16 | STRING 62159 框選提示 | 框選矩形座標未扣 overlay 原點（多螢幕偏移）；單擊誤設 1px 區域 | 扣原點；單擊不框選 |

## 錄製 Recorder（qm_tools.py / qm_win32.py）

| # | 證據 | 差異 | 修正 |
|---|---|---|---|
| F17 | recorder_toolbar_chang.png；DIALOG 167 164x23、id=1110 x=90「紅色按鈕開始錄製」 | 舊版大視窗文字按鈕列，與浮動工具列不符 | 工具列：紅色圓形錄製鈕、藍色方形停止鈕（閒置仍藍）、存檔圖示 `save.png`、工具圖示 `tools.png`+▼、分隔線、狀態文字，淺藍灰底 #dbe6f0；標題「錄製鍵盤滑鼠動作」 |
| F18 | MENU 159 記錄鍵盤操作/滑鼠點擊/移動軌跡；STRING 61902 設置... | 選項佔一整列 LabelFrame | 收進工具下拉勾選選單（+記錄延時/清空/複製/插入/關閉保留功能） |
| F19 | STRING 61893 開始錄製/61894 停止錄製/61895 保存…退出/61901 %d個動作已錄製 | 工具列文字不隨狀態變 | 初始「紅色按鈕開始錄製」(DIALOG 167)；停止後「N個動作已錄製」(61901)；錄製中「藍色按鈕停止錄製」**無 STRING 證據，推定**（對照初始文字+61894）；按鈕懸停顯示 61893/94/95 |
| F20 | recorder hook 結構 time=毫秒 tick | 原樣送出，RecorderWindow 以秒算：Delay 放大 1000 倍、雙擊永不成立、長按誤判 | qm_win32 統一轉秒 |
| F21 | 同上 | 滾輪 delta//120：+60 變 0、格數壓 ±1；無水平滾輪/X 側鍵 | 四捨五入至少 1 格、保留格數；WM_MOUSEHWHEEL/XBUTTON 事件，側鍵生成註釋不假裝左鍵 |
| F22 | STRING 61896/61897 ScrollLock 開關 | ScrollLock 本身被錄入腳本 | 轉碼排除 vk145 |
| F23 | 錄製語意 | 拖曳當點擊、長按鍵壓 KeyPress | 拖曳 Down/MoveTo/Up；長按 KeyDown/Delay/KeyUp |
| F24 | STRING 62307 是否保存；61895 | 重新錄製 `_inserted` 旗標殘留不插入；無編輯器回呼保存遺失；hook 失敗無回報、stop 不等卸除 | 重錄重置；保存改剪下板；`InputRecorder.error`+stop join |

## 設計器 Designer（qm_designer.py）

| # | 證據 | 差異 | 修正 |
|---|---|---|---|
| F25 | designer 截圖工具列對齊/等寬/等高/間距圖示 | 等寬/等高/等大小/水平/垂直間距按鈕無功能；只能單選 | Shift 多選；多選對齊群組邊界、等寬高（依主選取）、等間距分佈 |
| F26 | 同上畫布 | 拖曳放開不 `_changed`，移動未保存到腳本；縮放把手畫了不能用；無鍵盤操作 | 放開寫回；右下把手縮放；方向鍵微移、Ctrl+Z/Y |
| F27 | MENU 473 鎖定/解鎖 | 鎖定控件仍可對齊/改屬性/多選刪除 | 鎖定守衛（對齊/屬性/刪除跳過） |
| F28 | DIALOG 266 保存/恢復默認/退出 | 恢復默認不可逆；保存/恢復鈕無原圖 | 恢復前入歷史可撤銷；用未用圖 `prop_save.png`/`prop_restore.png`（圖含文字不重複） |
| F29 | 設計器事件範本 `Event Form1.控件.事件` | `prepare_run_code` 只比對 `Event 控件.事件`，事件永不執行 | 解析 Form1 前綴；表單值換行 vbCrLf 串接、關鍵字/數字名跳過 |
| F30 | designer 截圖屬性：顯示/有效/背景顏色 F0F0F0 | 運行表單忽略 visible/enabled/bg；無 var 控件不回傳值；check「否」判 True；combo 可任意輸入；熱鍵擷取丟修飾鍵；PictureBox BMP 不能顯示（附件 bmp 主格式） | 全部套用；隱藏控件仍回傳值；combo readonly；Ctrl/Alt/Shift+鍵；BMP 轉 PPM 顯示；瀏覽框 parent/標題 |
| F31 | designer 截圖工具箱/畫布 605x246 | 點標尺/白底也夾限放置控件 | 只在窗體範圍放置 |

## 附件/小精靈（qm_tools.py / qm_win32.py）

| # | 證據 | 差異 | 修正 |
|---|---|---|---|
| F32 | elfmaker 截圖；STRING 62326 不超過100個 | `make_package` >100 靜默截斷；輸出父目錄不存在崩潰 | 明確報錯（對話框已詢問截斷）；自動建父目錄 |
| F33 | 同上；附件在 .Q [Attachment] | QScript 有 path 就讀磁碟舊檔，未存編輯/附件變更打包不到 | 物件一律以目前內容封裝 |
| F34 | STRING 62168 自定義背景圖 633*443 | 對話框收背景圖欄位，打包不消費 | `make_package(background_image=)` 打包 background.*＋ini 記錄 |
| F35 | attachment 截圖；qmn 附件 | 同名附件靜默覆蓋；匯入 zip bomb/重複條目覆蓋 | 同名加序號保留；解壓上限 200MB；重複條目跳過 |
| F36 | elfmaker 截圖右側圖示列；STRING 62326 | 移除鈕文字 ✕；同腳本可重複加入；自動秒數非法變 0 | 移除用 `delete.png`；重複加入跳過；Delete 鍵移除；秒數 0-3600 驗證 |

## 未用圖示對應盤點（image/ 全查）

- 已在本輪補上：`hand.png`（句柄拖動）、`refresh.png`（句柄刷新）、
  `save.png`/`tools.png`（錄製工具列）、`prop_save.png`/`prop_restore.png`
  （設計器保存/恢復）、`delete.png`（小精靈移除）。
- 先前已用（動態組名）：`picker_*_sel.png` 選取圖磚、`qui_*.png` 工具箱 16 控件。
- 仍未用且不在本工人檔案範圍：`banner_settings/feedback`（主窗標題列）、
  `chat/house`（主窗）、`rail_*_full`（編輯器左欄，圖含文字）、
  `attach_link`（附件頁，qm_editor）、`window_new`（編輯器）、
  `editor_globe/member/shield`（qm_icons 已註明半透明縮放圖不用）。
  附件頁本體在 qm_editor.py（非所有權），本輪只動附件封裝/小精靈側。

## 測試與截圖

- `test_audit14F.py`：**PASS 48 / FAIL 0**（xvfb-run）。
- 既有 `test_engine.py`：**PASS 401 / FAIL 0**。
- 截圖：`截圖/audit14F_picker_image.png`、`audit14F_picker_handle.png`、
  `audit14F_picker_mouse.png`、`audit14F_recorder_toolbar.png`（對照
  recorder_toolbar_chang.png）、`audit14F_recorder_recording.png`、
  `audit14F_designer.png`、`audit14F_elfmaker.png`。
- 未驗證：Windows 真機 hook/置頂/句柄樹子窗枚舉、錄製中工具列文字（推定）、
  滑鼠形狀方式一作法（推定）。

---

## 附錄：清單4_G.md

# Step14 工人G 清單4：影片4 主視窗分類/表頭全選/排序/跑馬燈/範例 Enable=0

- 範圍：只改 `按鍵精靈9.py`、`QMScript/**.Q`（範例）；新增 `test_audit14G.py`、本清單、截圖 `截圖/audit14G_*.png`（3 張）。工人C 已完成（`清單4_C.md` 存在）後才改主檔，精確 edit 未整檔重寫。
- 證據：`evidence/ui_ref/video4_main.mp4`（44.2s，1058x766）ffmpeg 1fps 抽幀 `evidence/ui_ref/video4_frames/f_001..f_044.png`（f_NNN 約 N-1 秒）＋5fps 細幀核對點擊時序；`evidence/ui_ref/main_original_chang.png`。推定明標。
- 總數：**72 項**（功能 18 項＋範例 .Q 54 支逐支計；若範例按分類合併計則為 22 項，供總清單換算）。
- chang 優先要求併入：所有範例預設取消有效 Enable=0，避免誤啟動（第 15-17 項及全部範例）。

| # | 證據出處 | 修正內容 |
|---|---|---|
| 1 | 影片4 0s f_001 左列 | 左側分類順序核對：未分類/自動備份/基本命令/插件命令/腳本技巧/網頁/網絡遊戲（`EXAMPLE_CATEGORIES`＋既有 `DEFAULT_CATEGORIES` 一致） |
| 2 | 影片4 0s未分類→1s自動備份→2s基本→6s插件→12.8s技巧 | 左分類切換右表即時換清單（既有接線驗證＋範例補齊後各分類非空）；網頁/網絡遊戲影片未點開（27s 起被 Windows 開始功能表遮住至片尾），分類保留、內容無證據不編造、空清單 |
| 3 | 影片4 基本約4.8s全勾、插件約8.0s、技巧約14.0s | 表頭「有效」勾選框點擊=全選當前分類全部腳本（舊版表頭為靜態文字「☑ 有效」不可點），逐支存檔 Enable=1 並重新註冊熱鍵 |
| 4 | 影片4 基本約5.6s全取消、插件約8.8s、技巧約14.4s | 全勾狀態再點表頭=全取消（Enable=0、熱鍵失效）；部分勾選時點=全選（推定，影片未示部分勾選情境） |
| 5 | 影片4 各分類先後全選/取消互不影響＋chang 要求 | 表頭全選只作用當前分類可見腳本，不影響其他分類（測試驗證：基本全選後插件仍全未勾） |
| 6 | 影片4 表頭勾與列勾同步（過渡幀約5.2s/8.4s表頭勾殘留約0.4s，推定原版重繪延遲，不複刻） | 表頭勾選框反映當前分類是否全勾（✓ 有效/☐ 有效），切分類/勾列後即時更新 |
| 7 | 影片4 約9.2s 點「描述」：VB插件測試首、內存進程Memory/引用其他目錄/文件File…辦公文檔尾 | 描述表頭點擊排序，Big5 位元組升序（列序與 Big5 碼序吻合）；再點反序（推定，影片只示一次點擊） |
| 8 | 影片4 約11.2s 點「啟動熱鍵」 | 啟動熱鍵表頭點擊依 vk/mod 數值排序（F10<F11<Ctrl+1 49/左鍵雙擊32771 依編碼，推定鍵值序） |
| 9 | 影片4 約10.4s 點「中止熱鍵」 | 中止熱鍵表頭點擊依 vk/mod 排序（影片中全 F12，列序不變） |
| 10 | 影片4 9.2s描述→10.4s中止→11.2s啟動箭頭移動；12.8s切技巧箭頭仍在啟動熱鍵 | 排序欄右側顯示 △（升序）/▽（降序，推定），箭頭隨點擊欄移動、切分類保留 |
| 11 | 影片4 0-1s/5-7s/11s 底部中央 | 跑馬燈句一「按鍵精靈2014繁體版發佈！」（全形驚嘆號；原版句前燈泡圖示無對應原圖，只顯示文字） |
| 12 | 影片4 2-4s/8-10s 與句一交替 | 跑馬燈句二「支持WIN8系統錄製腳本哦！」兩句約每 3 秒輪播（間隔推定）；舊版恆停 WIN8 句 |
| 13 | 推定（避免狀態訊息被跑馬燈立刻蓋掉） | 一般狀態訊息至少顯示 6 秒後才恢復跑馬燈輪播 |
| 14 | 舊碼 `_fill_script_list` 強制 `_set_status(WIN8句)` | 移除強制覆寫狀態列（切分類不再打斷跑馬燈/訊息），改更新表頭狀態 |
| 15 | chang 優先要求（覆蓋影片4 0s「我的腳本1」勾選） | QMScript 現有 7 支範例 Enable=1→0（我的腳本1＋基本命令舊 6 支演示），熱鍵保留不動；測試驗證 Enable=1 計數為 0 |
| 16 | chang 要求＋影片4 範例分類預設全未勾（2s/6s/12.8s） | 首次載入範例不勾選、不註冊其熱鍵（Enable=0 者 `_register_hotkeys` 跳過，GUI 測試驗證無 begin 註冊） |
| 17 | chang 要求 | 範例分類（自動備份/基本/插件/技巧/網頁/網絡遊戲）新建腳本預設 Enable=0，使用者可自行勾選 |
| 18 | 影片4 0s f_001＋1s f_002 | 未分類「我的腳本1」F10/F12（Enable 依 chang 改 0）；自動備份分類與其範例見第 19 項 |
| 19 | 影片4 約1s f_002 | 自動備份範例「自動備份功能說明」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 20 | 影片4 約2s f_003 | 基本命令範例「選擇條件結構演示」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 21 | 影片4 約2s f_003 | 基本命令範例「調用API演示（測試）」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 22 | 影片4 約2s f_003 | 基本命令範例「鼠標形狀比較功能」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 23 | 影片4 約2s f_003 | 基本命令範例「硬件或超級模擬鍵盤鼠標」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 24 | 影片4 約2s f_003 | 基本命令範例「退出腳本運行演示」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 25 | 影片4 約2s f_003 | 基本命令範例「重啟腳本運行演示」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 26 | 影片4 約2s f_003 | 基本命令範例「附件直接查找圖形」啟動 F11、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 27 | 影片4 約2s f_003 | 基本命令範例「定義私有和全局變量演示」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 28 | 影片4 約2s f_003 | 基本命令範例「多線程暫停、繼續和停止演示」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 29 | 影片4 約2s f_003 | 基本命令範例「多線程測試(升級版)」啟動 F11、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 30 | 影片4 約2s f_003 | 基本命令範例「多種循環體演示」啟動 Ctrl+1、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 31 | 影片4 約2s f_003 | 基本命令範例「日誌信息記錄演示」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 32 | 影片4 約2s f_003 | 基本命令範例「中文名變量演示」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 33 | 影片4 約2s f_003 | 基本命令範例「子程序和函數調用演示」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 34 | 影片4 約2s f_003 | 基本命令範例「下拉型用戶自定義變量」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 35 | 影片4 約2s f_003 | 基本命令範例「OnScriptExit子程序」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 36 | 影片4 約6s f_007（末2支約9.2s描述排序後可見） | 插件命令範例「顏色Color插件」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 37 | 影片4 約6s f_007（末2支約9.2s描述排序後可見） | 插件命令範例「獲取窗口信息」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 38 | 影片4 約6s f_007（末2支約9.2s描述排序後可見） | 插件命令範例「辦公文檔Office插件」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 39 | 影片4 約6s f_007（末2支約9.2s描述排序後可見） | 插件命令範例「調用E語言插件演示」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 40 | 影片4 約6s f_007（末2支約9.2s描述排序後可見） | 插件命令範例「網絡Net插件」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 41 | 影片4 約6s f_007（末2支約9.2s描述排序後可見） | 插件命令範例「網頁Web插件」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 42 | 影片4 約6s f_007（末2支約9.2s描述排序後可見） | 插件命令範例「圖像Pic插件」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 43 | 影片4 約6s f_007（末2支約9.2s描述排序後可見） | 插件命令範例「窗口Window插件」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 44 | 影片4 約6s f_007（末2支約9.2s描述排序後可見） | 插件命令範例「控制台Console插件」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 45 | 影片4 約6s f_007（末2支約9.2s描述排序後可見） | 插件命令範例「後台按鍵、後台喊話」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 46 | 影片4 約6s f_007（末2支約9.2s描述排序後可見） | 插件命令範例「後台Bkgnd插件」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 47 | 影片4 約6s f_007（末2支約9.2s描述排序後可見） | 插件命令範例「信息提示Msg插件」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 48 | 影片4 約6s f_007（末2支約9.2s描述排序後可見） | 插件命令範例「命令庫調用演示」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 49 | 影片4 約6s f_007（末2支約9.2s描述排序後可見） | 插件命令範例「系統Sys插件」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 50 | 影片4 約6s f_007（末2支約9.2s描述排序後可見） | 插件命令範例「多媒體Media插件」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 51 | 影片4 約6s f_007（末2支約9.2s描述排序後可見） | 插件命令範例「加解密Encrypt插件」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 52 | 影片4 約6s f_007（末2支約9.2s描述排序後可見） | 插件命令範例「文件File插件」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 53 | 影片4 約6s f_007（末2支約9.2s描述排序後可見） | 插件命令範例「引用其他目錄下的插件」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 54 | 影片4 約6s f_007（末2支約9.2s描述排序後可見） | 插件命令範例「內存進程Memory插件」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 55 | 影片4 約6s f_007（末2支約9.2s描述排序後可見） | 插件命令範例「VB插件測試」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 56 | 影片4 約12.8s f_014 | 腳本技巧範例「選中腳本點右鍵，即可輸出加密腳本」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 57 | 影片4 約12.8s f_014 | 腳本技巧範例「輸出一個隨機數字」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 58 | 影片4 約12.8s f_014 | 腳本技巧範例「論壇發腳本的格式自動編排」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 59 | 影片4 約12.8s f_014 | 腳本技巧範例「數組區域查找多色」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 60 | 影片4 約12.8s f_014 | 腳本技巧範例「鼠標鎖」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 61 | 影片4 約12.8s f_014 | 腳本技巧範例「鼠標熱鍵功能」啟動 左鍵雙擊、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 62 | 影片4 約12.8s f_014 | 腳本技巧範例「查找當前鼠標所指點的顏色相同個數」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 63 | 影片4 約12.8s f_014 | 腳本技巧範例「按順序輸出數字序列號」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 64 | 影片4 約12.8s f_014 | 腳本技巧範例「按下熱鍵，訪問腳本倉庫，上千腳本任您下載」啟動 F11、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 65 | 影片4 約12.8s f_014 | 腳本技巧範例「建立備忘錄到桌面上並定時提醒」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 66 | 影片4 約12.8s f_014 | 腳本技巧範例「自動刷網頁」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 67 | 影片4 約12.8s f_014 | 腳本技巧範例「自定義設置界面」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 68 | 影片4 約12.8s f_014 | 腳本技巧範例「全面測試」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 69 | 影片4 約12.8s f_014 | 腳本技巧範例「一鍵獲得當前系統時間」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 70 | 影片4 約12.8s f_014 | 腳本技巧範例「一鍵獲取當前鼠標的坐標和顏色」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 71 | 影片4 約12.8s f_014 | 腳本技巧範例「一鍵抓圖」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
| 72 | 影片4 約12.8s f_014 | 腳本技巧範例「QQ消息發送器」啟動 F10、中止 F12、Enable=0（新增 .Q；本文原版未取得，佔位說明推定） |
## 備註

- 新增 54 支範例 .Q 的描述/熱鍵/列序照影片4，未排序時右表照影片列序（舊有 6 支基本命令演示接在影片 16 支之後，推定）；範例本文原版未取得，檔內明標佔位說明（推定），不可宣稱原版範例內容。
- 插件命令共 20 支：前 18 支約6s f_007 可見，末 2 支「內存進程Memory插件/VB插件測試」約9.2s 描述排序後現於首列推得原列尾。
- 未驗證：Windows 真機全域熱鍵註冊/左鍵雙擊熱鍵觸發；表頭全選逐支存檔在真機的效能。

## 驗證

- `xvfb-run -a python3 test_audit14G.py`：**PASS 34 / FAIL 0**（含 QMScript Enable=1 計數為 0、分類切換、表頭全選只作用當前分類、描述 Big5 排序/箭頭、跑馬燈輪播、範例熱鍵未註冊；GUI 段用暫存副本不動真 QMScript）。
- 截圖（xvfb 實拍）：`截圖/audit14G_basic_unchecked.png`（基本命令全未勾＋跑馬燈句一）、`截圖/audit14G_plugin_sort_desc.png`（插件描述排序△＋句二）、`截圖/audit14G_skills.png`（腳本技巧啟動熱鍵△、左鍵雙擊列）。

---

## 附錄：清單4_H.md

# Step14 工人H 清單：設計器逐控件預設/屬性欄/像素比對

範圍檔案：只改 `qm_designer.py`（另新增 `test_audit14H.py`、本清單、
截圖 `截圖/audit14H*.png`）。`qm_editor.py` 左欄腳本/界面/附件已核對
（rail 72px、選中 #cce8ff、切換全寬設計器）無需改，未動。
證據：`evidence/ui_ref/video5_designer.mp4`（68.4 秒，ffmpeg 1fps 抽幀
`video5_frames/f001-f068.png`，fNNN≈第 N-1 秒）＋
`designer_original_chang.png`（1280x908）。不重複工人F清單4_F
（F25-F31 對齊多選/鎖定/事件範本/運行表單 visible 等）。
**共 36 項。**

## 影片流程（逐控件建立順序）

f002（1s）Form1 空畫布 → f004-005 標籤 → f007 第二標籤 → f009-010
輸入框 → f012-013 按鈕 → f014-015 單選框 → f017-020 多選框 →
f022-024 組合框 → f028-029 圖像 → f031-032 下拉框 → f035-040 選項卡 →
f043-046 容器 → f047-048 計時器 → f050-051 滑塊 → f053-055 列表框 →
f057-059 熱鍵 → f061-063 瀏覽框。**進度條全程未建立**（f052 滑塊後
f053 直接選列表框），其預設值無影片證據，見 H20 推定。

## 修正項

| # | 證據 | 差異 | 修正 |
|---|---|---|---|
| H01 | f004/f012/f035 選工具後十字游標拖拉 | 舊版點一下固定大小放置、游標不變 | 十字游標＋拖拉橡皮框建立（放開定大小，<8px 用預設大小），建立後游標還原 |
| H02 | f013/f020/f063 選取黑方塊 8 控點 | 舊版主題綠框＋4 白控點＋名稱標籤、僅右下縮放 | 黑邊框＋8 黑方塊控點（四邊四角皆可縮放），移除名稱標籤 |
| H03 | f005 Label1/標籤1、f007 Label2 | 標題固定「標籤」不編號 | 標題/文本隨編號遞增（標籤1、輸入框1、按鈕1、單選框1、多選框1、組合框1、容器1） |
| H04 | f010 InputBox1 文本=輸入框1、其他：文字顏色000000/背景FFFFFF/字體MS Sans Serif(8)/文本對齊0-左對齊/密碼否/多行輸入否 | 舊版文本空、屬性欄無此六欄 | 逐欄補齊並存 props；運行表單套用密碼*/多行 Text/對齊/文字色 |
| H05 | f005 Label 其他：000000/F0F0F0/字體/背景樣式1-不透明/自動大小否 | 無 | 補齊；畫布/運行表單依背景樣式透不透明 |
| H06 | f013 Button 其他只有字體 | 舊版給所有控件背景顏色欄 | 逐型屬性樹（`prop_layout`），Button 僅字體 |
| H07 | f015 OptionBox 標題單選框1、畫布○、背景F0F0F0/字體/選中否 | 畫布「◉ 單選框」、無選中欄 | 畫布空心○（選中實心點）、選中欄寫回、運行表單預選 |
| H08 | f020 CheckBox 多選框1、☐、選中否 | 畫布☑永遠勾選 | 空方框（選中綠勾）、選中欄、運行預勾 |
| H09 | f024 GroupBox 組合框1、000000/F0F0F0/字體、事件列「這個控件沒有可回應的事件」灰字 | 舊版事件列永遠「點擊這裡…」、組合框虛線框 | 無事件控件（Group/Container/Progress/Browse）事件列灰字停用；畫布實線框＋標題嵌入上邊 |
| H10 | f029 PictureBox1 圖像路徑（空）、無其他區、畫布空白白框 | 舊版（圖像）文字＋背景欄 | 基本區圖像路徑欄、無其他區、畫布空白 |
| H11 | f032 ComboBox1 選項列表（下拉顯示列表項）、背景FFFFFF/字體/初始選項-1、畫布空白＋∨ | 舊版預設選項1/2 且選中選項1 | 空清單、初始-1、畫布空白；運行表單依初始選項（-1 空白） |
| H12 | f040 TabControl1 選項頁1/2、選項區：選項頁名選項頁1/頁號0/頁數2/自定義更多設置、其他字體、右側捲軸 | 舊版選項1/2、無選項區 | 選項區四欄、頁數增減頁、頁名改目前頁、畫布頁籤繪製 |
| H13 | f046 Container1 容器1、000000/F0F0F0/字體/瀏覽樣式1-框架、無事件 | 虛線框、無瀏覽樣式 | 補齊、實線框＋標題、事件列灰字 |
| H14 | f048 Timer1 基本只有名稱/有效、位置左邊/上邊/顯示順序、其他時間間隔0、畫布時鐘圖示 | 舊版顯示/寬高/背景欄、間隔1000、「計時器 1000ms」文字 | 逐欄照幀、間隔0、畫布原版計時器圖示 |
| H15 | f051 Slider1 最大值10/最小值0/位置0/滑動頻率1/方向水準、畫布藍色三角鈕＋刻度 | 舊版 0-100 位置50、文字「滑塊：50」 | 五欄補齊、藍鈕刻度繪製（垂直方向亦可）、運行表單範圍/方向套用 |
| H16 | f055 ListBox1 選項列表、畫布 list1、000000/FFFFFF/字體 | 舊版選項1/2 | 預設 list1、逐欄補齊 |
| H17 | f059 Hotkey1 熱鍵（空）、畫布「無」＋紅▼、000000/FFFFFF/字體 | 畫布空白 | 預設值「無」、紅▼繪製、熱鍵欄 |
| H18 | f063 BrowseBox1 路徑（空）、000000/FFFFFF/字體/瀏覽樣式0-文件/過濾條件所有檔\|*.*、畫布右側資料夾條、無事件 | 畫布「[瀏覽...]」文字 | 資料夾條繪製；運行瀏覽依樣式開檔案（套過濾）/資料夾 |
| H19 | f002 Form1 窗體：名稱/顯示是/有效是、位置0/0/605/246、其他背景F0F0F0（色票） | 大致已有，額外標題/預設值/選項列混入 | Form 屬性樹只剩原版三組，移除舊額外列 |
| H20 | 進度條：影片未建立（f052→f053 跳過） | 舊版位置50/最大值100 寫死運行表單 | **推定** VB 預設最大值100/最小值0/位置0（對照滑塊 VB 預設10/0 與 f051 相符），明標推定；無事件（command.xml insertinfo 空） |
| H21 | 全幀位置組含「顯示順序」（Label1=1…BrowseBox1=16） | 無此欄 | 補欄，改值即重排 controls（繪製順序） |
| H22 | 全幀屬性樹分組基本/位置/（選項）/其他、⊟ 可收合、列高約21px、欄名縮排、格線淺灰 | 舊版固定三組＋額外列、無收合 | 逐型動態屬性樹、可收合分組、列高/縮排/格線照量測、溢出才出捲軸（f040/f063 有、f002 無） |
| H23 | 顏色欄色票＋六碼（000000 黑票/F0F0F0/FFFFFF 白票） | 只有背景一欄 | 文字/背景色票皆可點選色、六碼驗證、props 往返保存 |
| H24 | 字體欄 MS Sans Serif(8)（多數控件） | 無 | 補欄存 props（tk 無此字體時系統代字，見差異說明） |
| H25 | 底部幫助隨工具/選取切換：英文+中文綠字（GroupBox 下拉式列表方塊 f024、ComboBox 下拉清單 f032、ListBox 清單方塊 f055、Checkbox 多選框 f020 小寫 b） | 舊版中文同工具箱名、CheckBox 拼法 | 幫助標題逐型照幀；內文屬性1名稱(Name)/2顯示(Visible)/3有效(Enabled)…依該型屬性樹連號 |
| H26 | 頂部工具列 f002：預覽/設置界面勾選/紅✕刪除/剪下複製貼上/撤銷重做/對齊6/等寬高3/居中2/間距2 分隔線分組，無選取時灰色 | 舊版刪除等永遠可用、對齊圖示多種同圖 | 無選取/無剪貼簿/無歷史時按鈕停用灰階；對齊/等寬/等高/間距圖示各異 |
| H27 | 工具箱17項（指針+16，STRING 62258）列高約25px、選中淺藍 #cce8ff、16px 原版 icon | 列高約22px | 列高調至約25px；順序/icon 核對無誤 |
| H28 | 右欄寬262px、工具箱寬124px、標題列「工具箱/屬性」灰底約24px、屬性下拉「Form1 窗體」 | 已接近 | 量測核對保留；屬性下拉改白底（原版純文字白底，非 ttk 灰底） |
| H29 | 畫布標尺「605 像素/246 像素/最佳尺寸」、窗體底 F0F0F0、白底外框 | 已有 | 核對保留（見 DPI 差異） |
| H30 | 選項列表欄值顯示「（下拉顯示列表項）」（f032/f055） | 舊版選項（\|分隔）列 | 值欄照原文顯示，點入提示目前清單、以 \| 分隔編輯 |
| H31 | props 持久化 | 舊版只存 visible/enabled/bg | props 全欄存入 QUI JSON 往返（舊檔缺值補預設、舊 bg 遷入） |
| H32 | 運行表單套用新屬性 | slider/progress/check/combo 寫死 | 滑塊範圍位置方向、進度最大值位置、多選/單選預選、組合初始選項、輸入密碼多行對齊、瀏覽樣式過濾 |
| H33 | 左欄腳本/界面/附件（f002，界面選中淺藍） | — | 核對 qm_editor rail 72px/#cce8ff/切換設計器全寬，無差異未改 |
| H34 | 屬性欄編輯鎖定控件 | F27 已守衛 | 新屬性樹下鎖定仍不可編輯（重建同步） |
| H35 | 拖曳中屬性欄即時更新位置 | 新樹重建成本 | 同型同選取只更新值不重建，避免拖曳卡頓 |
| H36 | 幫助/屬性/畫布同步選取 | 選控件幫助不變（舊版有） | 核對：點選/工具箱懸停/下拉選物件皆切換幫助與屬性樹 |

## 逐像素量測與 tk 差異（明說）

- 原版截圖 1280x908：左欄約72px、工具箱 x92-215（124px）、
  屬性欄 x1010-1272（262px）、標題列/工具列/幫助列灰階
  （#e9e9e9 標題、#d9d9d9 左欄、選中 #cce8ff、窗體 #f0f0f0）——
  本版同值。並排對照 `截圖/audit14H_side_by_side.png`
  （上原版、下本版，同 1280x908；本版左欄為 rail 模擬，
  標題列/主工具列屬編輯器不在設計器面板內）。
- **DPI 縮放差異**：原版窗體邏輯 605x246 在截圖中顯示約
  740x300px（≈125% DPI 縮放，BrowseBox 左335寬169 對位驗證），
  本版 tk 1:1 顯示 605x246，故同尺寸視窗下畫布右/下方白邊較大、
  幫助列位置較低。改縮放會破壞座標/既有測試，未做。
- 字體：原版 MS Sans Serif(8)/新細明體系；Linux tk 無此字體，
  用微軟正黑體代字，字寬略異。Windows 真機字體未驗證。
- 頂列對齊小圖示原版為點陣圖，本版 canvas 線條近似；
  預覽/刪除/剪下等用原版 icon 圖。
- 底部保存/恢復默認/退出＋表單標題列為 DIALOG 266 功能保留，
  原版影片畫面底部只有幫助列，此列使面板多約36px 高。
- 捲軸為 ttk 樣式，與原版 Windows 細捲軸外觀不同；
  出現時機（溢出才顯示）已對齊。
- 選項列表原版點欄位彈出列表編輯（推定），本版以 | 分隔文字編輯。

## 測試與截圖

- `test_audit14H.py`：**PASS 47 / FAIL 0**（xvfb-run）。
- 工人F `test_audit14F.py` 回歸：**PASS 48 / FAIL 0**。
- 截圖：`截圖/audit14H_designer_form.png`（Form1 空畫布）、
  `audit14H_all_controls.png`（全16控件畫布＋BrowseBox 屬性）、
  `audit14H_tab_props.png`（選項卡屬性樹）、
  `audit14H_side_by_side.png`（與原版同尺寸上下對照）。
- 未驗證：進度條預設（推定）、Windows 真機字體/DPI、
  選項列表彈出編輯原版行為。

---

## 附錄：清單4_I.md

# Step14 工人I 清單4：UI 逐像素對齊（主視窗/抓抓/附件/小精靈/對話框）

- 範圍：`按鍵精靈9.py`、`qm_tools.py`（精確 edit）；新增 `test_audit14I.py`、截圖 `截圖/audit14I_*.png`（8 張，皆與原圖同尺寸畫布、client 區偏移約邊框/標題列，可並排對照）。
- 方法：PIL 對 `evidence/ui_ref/*_chang.png` + video_frames 做 scanline/取色量測，對照 audit14C/F 截圖同位置；差異 >2px 或色差明顯才修。不重複工人 C（tab/焦點/接線）、F（抓抓/錄製功能）、G（表頭全選/排序/跑馬燈）。
- 範圍調整註記：編輯器已歸工人J；本工人調整前已對 `qm_editor.py` 做 14 項量測修正（見文末「供 J 接手」），調整後未再改該檔。附件頁本體在 qm_editor.py，其修正亦在該節。
- 總數：**I 範圍 43 項**（主視窗 18＋抓抓/錄製/小精靈 20＋對話框/全域樣式 5；表列 46 行含 3 行共用樣式交叉引用）；編輯器 14 項另計供 J 核對，不重複計入 100 項時請注意。

## 主視窗（main_original_chang.png 1057x762，client 約 1045x718）

| # | 原圖量測 | 修正前 | 修正後 |
|---|---|---|---|
| 1 | 橫幅漸層中段 #5495b1（y=60） | #5a9db9 | #5495b1 |
| 2 | 未選分頁底 #d7f1f9（y=100） | #dceef8 | #d7f1f9 |
| 3 | 工具列底白→#ededed 漸層，中段 #f3f3f3 | #f4f8fa（偏藍） | #f3f3f3 |
| 4 | 工具列下緣 #ededed | #c8d8e2 | #ededed |
| 5 | 表頭底 #f1f1f1 | #f7f7f7 | #f1f1f1 |
| 6 | 表頭欄寬 有效56/啟動103/中止103 | 60/110/110 | 56/103/103 |
| 7 | 腳本列高約21 | 26 | 21 |
| 8 | 分類列高31（y236-266 選中列） | 32 | 31（最近清單同） |
| 9 | 左分類欄寬146（x13-158） | 148 | 146 |
| 10 | 標題 icon 16px | 32px | subsample2=16px |
| 11 | 新手入門字高約42px、藍 #4093c4 | 26pt/#2e9bd6 | 28pt/#4093c4 |
| 12 | 視頻徽章底約 #5b9eb7 | #7db8d6 | #5b9eb7 |
| 13 | 工具列高118、鈕間距約68 pitch | 高92/padx7 | pady14/padx10（高約110） |
| 14 | 新手區上下留白大 | pady10 | pady16 |
| 15 | 右上 logo 字高約38px | 24pt | 26pt |
| 16 | 底欄高44、底 #316a90（已符） | pady7 高約40 | pady9 高約44 |
| 17 | 捲軸寬約13、軌 #f0f0f0 | clam 預設約15 | 13/#f0f0f0/滑塊 #cdcdcd |
| 18 | 選中列淺藍（allcommands 選中 #cce8ff 系） | 米黃 #fdeec9（Treeview map） | #cce8ff（全域 Treeview map；Scripts 專屬米黃保留） |

## 抓抓/放大鏡/錄製/小精靈（qm_tools.py）

| # | 原圖量測 | 修正前 | 修正後 |
|---|---|---|---|
| 19 | 對話框/面板主底 #f3f3f3（picker/editor 眾數色） | COLOR_BG #ece9d8 米黃 | #f3f3f3 |
| 20 | 次底 #f0f0f0 | #f5f4ec | #f0f0f0 |
| 21 | 標題列藍 #61a4bb | COLOR_BLUE #245edb | #61a4bb |
| 22 | 底欄深藍 #316a90 | #1a46a8 | #316a90 |
| 23 | 選中分類 #3b7ca7 | COLOR_ACCENT #316ac5 | #3b7ca7 |
| 24 | 抓抓窗 810x633 含標題/邊框，client 約796x590 | client 810x633（高43） | 796x590 |
| 25 | 抓抓左欄寬102（x8-110） | 108 | 102 |
| 26 | 左欄漸層中段 #92bfd0（y300） | #a8cfe6 | #92bfd0（圖磚/logo 同步） |
| 27 | 抓抓內容底 #f3f3f3 | 白 | #f3f3f3（body/right/bottom） |
| 28 | 頁籤列 #cccccc、高34（y41-74） | #d4d0c8/30 | #cccccc/34 |
| 29 | 放大鏡 335x633 含框，client 約321x590 | 348x648 | 321x590（minsize 310x560） |
| 30 | 放大鏡內容底 #f3f3f3 | 白 | #f3f3f3 |
| 31 | 錄製工具列 327x92 僅工具列 | 560x440 大窗 | 360x190 緊湊版（保留狀態/文字區，見做不到） |
| 32 | 錄製底 #f3f3f3（眾數色） | #dbe6f0 | #f3f3f3 |
| 33 | 錄製紅鈕 #ff0000 | #e00000 | #ff0000 |
| 34 | 停止藍鈕 #000080 | #0000c8 | #000080 |
| 35 | 錄製工具列高約40（y49-87） | 36 | 40 |
| 36 | 小精靈可見寬807（右裁切，實際更寬） | 664 | 800x730 |
| 37 | 小精靈橫幅高66（y36-102） | 54 | 66 |
| 38 | 小精靈序號欄約55 | 52 | 55 |
| 39 | 小精靈清單選中淺藍 | 深藍（clam 預設） | #cce8ff（全域 map） |
| 40 | 抓抓底部列底 #f3f3f3 | 白 | #f3f3f3 |

## 對話框/全域樣式

| # | 原圖量測 | 修正前 | 修正後 |
|---|---|---|---|
| 41 | ttk 面板底 #f3f3f3 | clam 預設 #d9d9d9（過暗主因） | style "." background #f3f3f3 |
| 42 | 按鈕底 #f0f0f0、hover 淺藍 | clam 預設 | #f0f0f0 / active #e5f1fb |
| 43 | 分頁未選 #e9e9e9、選中白 | clam 預設灰 | #e9e9e9/白，padding 10x3 |
| 44 | Treeview 底白、列高20 | clam 預設 | 白/20（專屬樣式覆寫處除外） |
| 45 | 全域字體 9pt（原圖字高約13-15px） | 未設定 | FONT_SMALL |
| 46 | 捲軸 13px（同 #17，對話框共用） | 預設 | 13px |

## 供 J 接手（範圍調整前已改 qm_editor.py，14 項，勿重做）

工具列底 #f5f5f5→#f1f1f1（量測 y70）；rail 72→75、rail 鈕高 78→72；大鈕寬 72→68/高 70→66；
左欄固定 355（grid_propagate False，表單 req417 原撐大至 435）；右欄 minsize265（說明 Text 預設 80 字寬原撐大至 617，改 width=28 後 267，原圖 295）；
屬性欄 132/180→110/130、列高 22→20、組列 #f0f0f0→#e9e9e9；小 icon 欄 30→38/鈕 26→32/底 #f3f3f3；
行號欄 width5→6/白底；普通視圖 spacing 5/5→3/3（行距 28→24，原圖 24）；底部 notebook 150→160；
附件底 #f0f0f0→#f3f3f3、附件工具列 36→34、預覽欄 minsize240→260；編輯器 ttk 全域底 #f3f3f3（同 #41）。

## tk 做不到/差異明說

- 漸層底（橫幅 #66aac1→#417c9e、工具列白→#ededed、抓抓左欄漸層、編輯器工具列漸層）：tk Frame 只能平色，取中段色；Canvas 自繪可做但控件疊放/縮放成本高，未做。
- 圓角分頁/圖磚、標題列（設置/反饋在原版 OS 標題列內）、視窗邊框陰影：tk 無法，保留假標題列，故主視窗橫幅比原版 client 高約 28px、工具列相對短。
- 字體：原版微軟正黑體/新細明體渲染與 Linux 替代字體字寬不同，欄寬已照量測但文字截斷風險在 Windows 真機需再核（DPI 125% 原圖 editor 1918px 即此故）。
- 捲軸箭頭/滑塊外觀、Treeview 表頭分隔線、Notebook 分頁形狀：clam 主題近似，非 Win32 原生。
- 錄製窗原版僅 327x92 工具列；本版保留狀態文字+腳本文字區（功能需要），360x190，仍比原版大。
- 抓抓底部設置/幫助/置頂列原版截圖無此列（在選單），保留功能列。
- 有效勾選藍色方框（原圖 ☑ 藍底白勾）：tk Treeview 文字勾選只能字形 ✓/☐（工人C 已處理），無藍底。

## 驗證

- `xvfb-run -a -s "-screen 0 2000x1200x24" python3 test_audit14I.py`：**PASS 36 / FAIL 0**（量測常數 20＋GUI 實測：主視窗 1045x718、欄寬 56/103/103、ttk 底色、編輯器左右欄寬、抓抓 796x590、小精靈 800x730、錄製緊湊、8 張同原圖尺寸截圖）。
- `python3 test_engine.py`：PASS 401 / FAIL 0。
- 截圖：`截圖/audit14I_main.png`(1057x762)、`audit14I_editor.png`(1918x1137)、`audit14I_attachment.png`(1280x905)、`audit14I_allcommands.png`(1282x912)、`audit14I_picker.png`(810x633)、`audit14I_magnifier.png`(335x633)、`audit14I_elfmaker.png`(807x732)、`audit14I_recorder.png`(327x92)。
- 未驗證：Windows 真機字體/DPI、真機 tab 焦點外觀；原版 exe 未執行。

---

## 附錄：清單4_J.md

# Step14 工人J 清單：編輯器逐項對齊（video6 + video7 表單）

- 範圍：只改 `qm_editor.py`；新增 `test_audit14J.py`、本清單、截圖
  `截圖/audit14J_*.png`（5 張，含與原版幀並排對照 1 張）。
- 證據：`evidence/ui_ref/video6_editor.mp4`（12.1s，1284x906，
  ffmpeg 2fps 抽幀 `video6_frames/f_001..f_024`，f_NNN≈(N-1)/2 秒）、
  `video7_editor_forms.mp4`（18.9s，1294x922，1fps 抽幀
  `video7_frames/f_001..f_019`，f_NNN≈N-1 秒）、
  `editor_original_chang.png` 等 editor_*_chang.png。
  不重複清單4_C（接線/tab/預設）、清單4_G（主視窗）、清單4_I
  「供 J 接手」14 項量測；推定明標。
- 總數：**46 項**。

## 影片流程核對

- video6：0-3.5s 我的腳本1 單分頁（無分頁列、底部腳本資訊）→
  約4s 點新建→我的腳本5（跳號）分頁列出現、空內容、底部幫助小技巧、
  屬性檔案名空白/循環1次 → 6s 新建6 → 7.5s 新建7 → 8-9.5s 連點
  紅× 依序關 7/6/5 → 回我的腳本1、分頁列消失、底部回腳本資訊。
- video7：0s 六分類全收合 → 1s 鍵盤展開 → 2-4s 滑鼠（捲動）→
  5s 控制 → 6-7s 顏色/圖形 → 8-10s 其它+插件同時展開 →
  11s 鍵盤+滑鼠同時展開 → 12s 滑鼠+控制+顏色 → 16s 插件 →
  17-18s 全部收合。多區可同時展開、非互斥（舊版註解誤稱全展開）。

## 修正項

| # | 證據/量測 | 差異 | 修正 |
|---|---|---|---|
| J01 | video6 1284x906 | 視窗 1440x860 比例不符 | geometry 1280x900、minsize 1024x700 |
| J02 | video6 0s 標題列高約42、漸層 #72b2c4→#5d9db2 | 平色 28px 無 icon | Canvas 逐列漸層高40、左小 icon、標題白粗字「按鍵精靈 - 我的腳本1」 |
| J03 | video6 右上設置/反饋+▽/—/□/× 各約42x26 | 只有設置/反饋 | 補視窗鈕四顆（選單/最小化/最大化切換/關閉，hover 變色） |
| J04 | video6 工具列高約76、icon 48x33、標籤字高約15 | 高66、標籤小字 | 鈕高74、icon 區42、標籤 FONT(10pt)、底 #f4f4f4 |
| J05 | video6 箭頭僅打開/保存/發佈右下 | 神盾誤加箭頭 | 箭頭只留 open/save/publish，位置 icon 右下 |
| J06 | video6 分隔線在保存退出後/發佈後 | 已有但貼齊 | 分隔線 padx6/pady8、工具列下緣線 |
| J07 | video6 工具列右側空白 | 右端「就緒」狀態字 | status 保留屬性不顯示（訊息走底部） |
| J08 | video6 rail 寬92、底 #d8d8d8、鈕76 | rail75/鈕68 | rail92、鈕76x86、間距照量測 |
| J09 | video6 選中底量測 #addfff（淺藍） | #cce8ff | 選中 #addfff+藍框；**非黃底**（黃為腳本 icon 本身，任務描述與量測不符，以量測為準） |
| J10 | rail_*_full 圖含文字 | 與標籤重複顯示兩次 | 用 rail_* 純 icon+文字標籤 |
| J11 | video6 左欄標題列高約26+右圖釘 | 純文字標籤 | 灰底標題列+圖釘、基本命令/全部命令小分頁保留 |
| J12 | video6/7 六分類預設全收合、灰藍圓角鈕高30底#b5bed3 | **六區預設全展開（主差異）**、方角 ridge | 預設全收合；Canvas 圓角鈕+雙圈箭頭（收合⌄/展開⌃） |
| J13 | video7 多區同時展開、左欄捲動 | 已有捲動但全展開看不出 | 點標題只開合該區、可多開、滾輪捲整表（核對保留） |
| J14 | video7 展開區白底無框、內容內縮 | groove 框+灰底 | 白底無框、鈕 padx16 內縮 |
| J15 | video7 每組右側小灰藍「插入→」約52x22 | ttk 灰鈕 | tk.Button #c9cfe0 ridge、右對齊 |
| J16 | video7 連結藍底線「如何使用鍵盤命令？」等 | 鍵盤連結缺？ | 補？；其餘連結文案逐區核對（控制/圖形顏色/其他/插件含？） |
| J17 | video7 1s 鍵盤：按鍵/類型按鍵/次數1、模擬方式提醒、按鍵組合無、暫停下拉、查詢按鍵碼 | 大致已有 | 逐欄核對保留（預設值測試斷言） |
| J18 | video7 2s 滑鼠移到 P1：X=358 Y=230 | 工人C 改空白顯示 | **顯示照影片預設值，但未抓取/編輯前插入被擋並提示**（保留 C 防假座標原則）；改值後可插入。差異說明：原版顯示即抓取值，本版顯示為預設佔位 |
| J19 | video7 滑鼠：動作左鍵單擊/次數1、相對 DX0 DY0、滾輪向上1、保存/恢復/鎖定/解除、查詢代碼、形狀特徵碼預設方式/var、X/Y 坐標 | 大致已有 | 逐欄核對保留 |
| J20 | video7 5s 控制：如果點 P1 顏色 ■P1：F2F2F2 則執行 | 空白+淺色塊 | 預設顯示同 J18 原則、色塊改黑■、插入未抓取被擋 |
| J21 | video7 控制：注意抓點、循環1遍、運算式、跳轉/調用、標記/副程式、停止運行 | 跳轉/標記為純輸入框 | 改下拉框（可編輯）、其餘核對保留 |
| J22 | video7 6s 顏色：得到指定點顏色、十字圖 0,0/Y5/X10 綠十字、GetColor、十六進制綠字提醒 | 圖底灰 #e9e9e9 | 圖底改白、其餘核對保留 |
| J23 | video7 8s 其它：延時秒1、鍵入內容文本 | 預設「文字」 | 改「文本」 |
| J24 | video7 彈出窗口（腳本暫停）框內「視窗提示內容」 | 標籤+預設你好 | 框內提示字照影片 |
| J25 | video7 運行程式 "notepad.exe" + ... | 無引號無瀏覽鈕 | 含引號預設、... 選檔、插入去引號 |
| J26 | video7 用戶自定義：普通輸入框∨/Var1/設置內容/預設0/黃底例子 | 順序與預設不同、無例子 | 照影片順序/預設、加類型下拉、黃底例子框（普通+下拉選項1\|選項2） |
| J27 | video7 設置模擬方式普通模擬+PS2 提醒；無 VB 列 | 多 VB Script 列 | 移除表單 VB 列（生成器方法保留）、模擬方式核對 |
| J28 | video7 插件三步：選擇插件下拉、選擇命令下拉+插入、參數/返回值逗號分隔 | 第二步大清單框 height9 | 改下拉框+右側插入→、參數/返回值保留、連結保留 |
| J29 | video6 分頁列高約25、當前白/非當前淺灰、紅×只在當前、左右箭頭 | 已有但單一時殘留高度 | 整列 pack_forget/重現、底色/紅×色照量測 |
| J30 | video6 新建跳號遞增、關閉依序回前一分頁、切換屬性/標題同步 | 已有（video2 實作） | 測試核對：新建遞增不重用、關至單一分頁列消失、標題/屬性/底部同步 |
| J31 | video6 中欄普通/原始檔案分頁左小 icon、高約24 | 無 icon | 加 icon、ridge 邊框、選中白粗體 |
| J32 | video6 搜索副程式下拉撐滿中欄右側 | 固定寬30字 | fill x expand |
| J33 | video6 左直式小工具列無灰框、icon 18px 間距約38 | 灰底方框鈕 | 平面鈕底同欄色、欄寬34 |
| J34 | video6 普通檢視全藍字量測 #2ea3e0 | other 黑字、設定預設 #0099ff 覆蓋 | keyboard/mouse/delay/other 全 #2ea3e0、顏色預設同步 |
| J35 | video6 標點半形：左鍵單擊, 1次/按 F5 鍵, 1次/按 "Enter" 鍵 | 全形逗號、"F5" 引號 | 顯示層半形逗號、F 鍵去引號 |
| J36 | video6 行號白底灰字、文字內縮約16、行距24 | 行號灰底 | 白底 #999、padx16 |
| J37 | video6 右欄標題列+圖釘、腳本屬性/腳本說明分頁 | 純標籤 | 灰底標題列+圖釘 |
| J38 | video6 右欄左 icon 條（文件/清單/分隔/藍箭頭/扳手+/扳手×） | 無 | 補 icon 條（原廠 side_* 圖）；功能無證據，推定切分頁/刷新/編輯/清除，明標推定 |
| J39 | video6 屬性樹列高約24、組列灰 #e8e8e8 無 icon、標籤欄約118 | 列高20、組列自加 icon | 列高24、移除組 icon、欄寬118、縮排16 |
| J40 | video6 屬性值：描述/檔案名/啟動F10/暫停空白/中止F12/全部中止F12/循環/禁止重複是/自動否/沒有設置界面 | 已有 | 測試逐值核對 |
| J41 | video6 屬性樹下方灰空白框高約64 | 無 | 補灰框（先 pack bottom 防擠壓） |
| J42 | video6 底部標題列：眼睛 icon+分頁名+右上紅×、高約28 | 無標題列、調試列常駐 | 補標題列同步分頁名、紅×收合（留重開列，點×行為影片未示推定） |
| J43 | video6 底部只有幫助/腳本資訊分頁在最下 | 四分頁在上（clam tabposition 無效） | _BottomNotebook 堆疊+自繪底部標籤列；調試資訊/變數查看調試時才加 |
| J44 | video6 調試控制列不常駐 | 繼續/單步/中止/語法檢查常駐列 | 平時隱藏、調試開始顯示 |
| J45 | video6 腳本資訊「您的腳本已經順利通過語法檢查」白底內縮 | sunken 框 | 平面白底 padx14/pady10 |
| J46 | video6 新建分頁底部幫助：小技巧1-3 藍字+[我知道了，以後不必提示]紅字 | 紅字連結在文字下方易被擠出 | 紅字先 pack bottom 確保可見、藍字小技巧原文核對 |

## 驗證

- `xvfb-run -a -s "-screen 0 1600x1100x24" python3 test_audit14J.py`：
  **PASS 43 / FAIL 0**（標題/工具列/箭頭/rail 色/六區收合/普通藍字
  逐行/屬性逐值/底部分頁/小技巧/抓點預設不可插入/表單預設/
  新建遞增/關閉分頁/多區展開/底部收合重開）。
- `python3 test_engine.py`：**PASS 401 / FAIL 0**（不退步）。
- `test_audit14C.py`：PASS 26 / FAIL 2，兩項為
  「mouse point default blank」「ctl point/color default blank」——
  依補充證據 video7 改為預設顯示+未抓取不可插入（J18/J20），
  C 測試斷言需由總清單更新（本工人不改他人測試檔）。
- 截圖：`截圖/audit14J_editor.png`（1280x900）、`audit14J_tabs.png`
  （三 分頁+幫助）、`audit14J_forms.png`（鍵盤+滑鼠展開）、
  `audit14J_help.png`、`audit14J_side_by_side.png`
  （上 video6 f_001 原版、下本版，同 1280x900）。

## 做不到/差異明說

- 標題列：Canvas 漸層可做；但 Windows 真機 OS 標題列仍在假標題列
  上方（tk 隱藏需 overrideredirect，會失工作列/縮放/Alt-Tab，
  未做），真機將多一列系統標題。
- 工具列/面板漸層（白→#e8e8e8 等）：按鈕為 Frame 只能平色，
  取中段色；圓角分頁/圖磚 tk 無法，ridge 邊框近似。
- 字體：原版新細明體系，Linux 用微軟正黑體代字，字寬略異；
  Windows 真機字體/DPI 未驗證。
- 右欄 icon 條功能、底部紅×收合行為：影片未示，推定明標（J38/J42）。
- 抓點預設顯示（358,230/F2F2F2）為佔位顯示，未抓取不可插入；
  抓抓工具抓取後自動回填表單尚未接線（需手動改值），與原版
  「上方工具列抓取」仍有差距。
- 原版 exe 僅靜態解析，未執行、未用 Wine。

---

## 附錄：清單4_K.md

# Step14 工人K 清單：整合 A–J 待辦

範圍：`lib/*.qml`（複製原版）、`按鍵精靈9.py`、`qm_editor.py`、
`qm_engine.py`、`qm_plugins.py`、`qm_tools.py`、`qm_help.py`、
`test_audit14C.py`、`test_audit14I.py`、`test_engine.py`（過時斷言）、
新增 `test_audit14K.py`（33 項全過）、截圖 `截圖/audit14K_*.png`（3 張）。
**共 28 項整合**（K1–K28 對應下表；測試檔內 K01–K28 為斷言編號）。

## 1) 原版 lib（B 待整合）

| # | 內容 |
|---|---|
| K1 | 複製 `evidence/original/QuickMacroPortable/lib/*.qml` 10 個（API/圖像/文件/測試/窗口/算法/系統/網游/網絡/鍵盤）到專案 `lib/`，與原版逐檔 md5 相同；既有 `常用函數.qml` 保留 |
| K2 | Lib.X.Y 可執行實測：`Lib.測試.加法(2,3)=5`、`Lib.算法.十六進制轉十進制("FF")=255`、`Lib.文件.判斷文件夾是否存在`、`Lib.常用函數.兩點距離=5` |

## 2) D19–D26 接線

| # | 內容 |
|---|---|
| K3 | D19 主視窗讀 qmacro.ini：`_load_settings` 以原版鍵覆蓋（General EndHotkey、BeginnerHelpShow 兩鍵、Upgrade AutoCheck、MacroMgr ActiveTab、Backup LastRevision、MacroEditor ScriptLineRecomposeTips、MacroAttach 模式、SysHokey 單步/步過）；自創鍵仍存 qmacro_py.ini。qmacro.ini 路徑跟隨 CONFIG_PATH 目錄（測試暫存不污染專案） |
| K4 | D19 主視窗寫回 qmacro.ini：`_save_settings/_close` 同步原版鍵＋CQMacroMainFrameLastPos 視窗位置（保留未知區段、重讀合併編輯器/幫助窗的更新）；啟動還原位置（尺寸在螢幕內才套用）與 ActiveTab（0寫/1找/2賣/3會員對映為推定） |
| K5 | D19 抓抓儲存點改原版檔：qm_tools Picker [Position] 改讀寫 qmacro.ini（CP950、保留其他區段），舊 qmacro_py.ini 位置讀取相容 |
| K6 | D19 編輯器讀寫 qmacro.ini：[MacroAttach] 附件檢視模式（切換即存）、[CEditMacroMainFrameLastPos] 位置還原/關閉保存（尺寸合理才套用、還原時不置中覆蓋） |
| K7 | D20 工具選單讀 [ExternalProgramToolbar] Name/Path（`qmacro_external_tools`＋$WindowsPath/$SystemPath/$EXEPath 依環境變數展開，未給目錄保留變數不編造）；添加/刪除工具寫回同區段（刪光不復活預設）；舊 [Tools] 自訂工具在無 qmacro.ini 時遷移接在原版四工具後；腳本對比 TortoiseMerge 不存在走內建對比 |
| K8 | D21 編輯器高亮改 `highlight_spans`+`SYNTAX_COLORS`：字串 darkgray #a9a9a9、註釋 darkgreen #006400、/* */ 多行註釋、"" 跳脫、超連結六前綴下底線；數字色保留（syntax.xml 無此項）且不入字串/註釋 |
| K9 | D22 折疊改 `outline_blocks`：While/For/With/Sub/Function/Event/Do/VBSBegin 八區塊巢狀配對、Exit X 忽略 |
| K10 | D23 `_EXTRA_KEYWORDS` 併入 `COMMAND_ONLY_KEYWORDS`：UBound/Replace 補高亮＋補全（Preserve/Randomize 已有） |
| K11 | D24 批註儲存：RawConfigParser+optionxform=str 不 lower 大小寫；內容以 base64url 編碼鍵儲存，含 `=`/`:`/`%` 不壞，舊明文鍵讀取相容、保存時遷移；主視窗存設定同改 Raw+保留大小寫（不破壞批註編碼鍵） |
| K12 | D24 批註高亮改 `annotation_spans`：英文完整詞、中文子字串、字串/註釋內不標 |
| K13 | D25 qm_tools 九色統一：`ANNOTATION_COLORS/load_annotation_colors` 直接轉出 qm_script 同一物件/函數，刪副本與脆弱正規式（屬性換序/單引號可解析）；編輯器改 import qm_script 版 |
| K14 | D26 引擎 `step_over()`：frame 深度判定，子程序內部不停、回同層下一句停（斷點在 Call 行實測 breaks=[2,3]） |
| K15 | D26 編輯器調試列加「步過[Shift+ScrollLock]」鈕；單步/步過標籤與視窗內熱鍵讀 qmacro.ini [SysHokey]（ScrollLock 系綁定，非 ScrollLock 自訂 vk 只顯示標籤、未綁定明說） |
| K16 | D26 AutoCheck 改存 qmacro.ini [Upgrade]（qm_help show_whatsnew，舊 qmacro_py.ini 讀取相容） |

## 3) A 待整合

| # | 內容 |
|---|---|
| K17 | 主視窗新手幫助入口：幫助選單「新手幫助」＋新手入門圖磚改接 `qm_help.show_beginner_help`（快速引導仍由查看選單進入）；勾選存 qmacro.ini [BeginnerHelpShow]。未做啟動自動彈出（避免每次啟動打擾，HelpShowState 僅保存） |
| K18 | Importer 嚮導接線：工具選單「導入工具嚮導」三步窗（增加腳本/資料夾/移除/全部移除→導入），.Q/.txt 入腳本目錄、.qml 入 lib/，同名照 STRING 114（中止/重試換名/忽略=放棄當前，與主程式導入語意不同已分開實作），寫 Import.log（format_import_log）；.txt 無 Syntconv.dll 轉換、以新腳本封裝降級明說 |
| K19 | 升級接線：幫助選單「升級說明」開 whatsnew 窗＋AutoCheck 存原版鍵；本復刻不連線檢查新版，不宣稱已是最新 |
| K20 | WQM 接線：工具選單「網頁按鍵精靈(WQM)」開 `qm_help.show_wqm_info`（關於/版本/模式/錄製模式/綁定模板/官網連結，wqm.exe 本體未復刻明說） |

## 4) E 轉交

| # | 內容 |
|---|---|
| K21 | Net.DialUp 非 Windows 回 False＋TracePrint（不拋錯，Goto 重撥邏輯可運作）；HangUp 同理；rasdial OSError 回 False。空連線名仍拋參數錯 |
| K22 | Console.ReadLine stop 喚醒：daemon 執行緒 os.read 逐位元組（避 input() stdin 鎖卡住直譯器關閉）＋輪詢引擎 stop 事件，停止回 "" 後 checkpoint 結束；被遺棄讀取可能吃掉下一行（降級同 WaitKey） |
| K23 | File/Pic 等插件路徑映射與引擎一致：qm_plugins._resolve 改委派引擎 `_resolve_win_path`（C:\→base_dir/C/、反斜線正規化），File.OpenFile("C:\…") 實測落映射檔 |
| K24 | 主視窗 Repeat/trace 同型修：移除 log=trace（TracePrint 兩遍）、EndScript/ExitScript 後不依 Repeat 再跑 |
| K25 | 編輯器調試同型修：移除 log=trace、exit_requested 不再跑一輪 |

## 5) 過時斷言修正

| # | 內容 |
|---|---|
| K26 | test_audit14C 抓點 2 項：改 video7 證據斷言（預設顯示 P1：X=358 Y=230、P1：F2F2F2）＋未抓取插入被擋實測（J18/J20） |
| K27 | test_audit14I 2 項：rail75→92、side38→34（J08/J33 video6 量測取代 I 舊值） |
| K28 | test_engine 儲存點鍵名 1 項：原版 qmacro.ini 格式 `Key=value` 無空格（原斷言 configparser 的 `Key = value`） |

## 做不到/僅保存明說

- [MacroEditor] ScriptLineRecomposeTips、[Backup] LastRevision、
  [CDialogLastPos]：已讀寫保存，無對應功能行為（腳本行重組提示/
  備份輪替 revision/對話框位置未接 UI）。
- ActiveTab 對映、MacroAttachViewMode=0 對應大圖示：推定（D 已明標）。
- 非 ScrollLock 的單步/步過自訂 vk：編輯器視窗內未綁定（全域熱鍵
  註冊屬主視窗 HotkeyListener，未接調試動作）。
- Importer 舊版轉換（Syntconv）、升級連線檢查、WQM 本體：降級如上。
- Windows 真機：$WindowsPath 展開、rasdial、視窗位置還原、熱鍵
  未實機驗證（Linux/Xvfb 驗證）。

## 驗證（全表）

| 測試 | 結果 |
|---|---|
| test_audit14A.py | PASS 27 / FAIL 0 |
| test_audit14B.py | PASS 43 / FAIL 0 |
| test_audit14C.py | PASS 29 / FAIL 0 |
| test_audit14D.py | PASS 36 / FAIL 0 |
| test_audit14E.py | PASS 44 / FAIL 0 |
| test_audit14F.py | PASS 48 / FAIL 0 |
| test_audit14G.py | PASS 34 / FAIL 0 |
| test_audit14H.py | PASS 47 / FAIL 0 |
| test_audit14I.py | PASS 36 / FAIL 0 |
| test_audit14J.py | PASS 43 / FAIL 0 |
| test_audit14K.py | PASS 33 / FAIL 0 |
| test_engine.py | PASS 401 / FAIL 0 / SKIP 0 |

GUI 測試以 xvfb-run 執行。截圖：`截圖/audit14K_main.png`、
`audit14K_editor.png`（調試列含步過鈕）、`audit14K_beginner.png`。

---

## 反編譯修正清單5（Step15）

### A 設計器佈局（量測對照）
原版量測 rail85/工具箱132/畫布窗格779/屬性271/預覽列40/工具箱列高邏輯20/幫助標題31+內容177。病因切頁欄minsize佔位擠壓畫布146px，修中央跨欄、幫助一層、畫布等比縮放、17項不截斷。截圖 audit15_designer_1280/1057/side。

### B 佈局與追加
## Step15-B 各頁面佈局全面檢查（1280×800／1057×762／小視窗，Xvfb 截圖 `截圖/audit15B_*.png` 36 張）

證據：`evidence/ui_ref/` 原圖（main 1057×762、editor 1918×1137、attachment 1280×905、picker 810×633、magnifier 335×633、recorder 327×92、elfmaker 807×732）＋video4 主視窗／video6-7 編輯器幀＋decompile DIALOG（主/設定 237/238、循環 136、錄製 167、抓抓 285/289/290/292/293/296/376/377、UserVar 266、小精靈 351-353、導入 192）。未改 `qm_designer.py`、未改引擎核心。

### 主視窗／對話框（按鍵精靈9.py）
1. 920×600 工具列「學習中心」截斷 → 響應式 banner（<1020 收 padding），證據 main_original 1057 工具列全顯；`audit15B_main_920x600min.png`
2. 找/賣腳本/會員頁說明 wraplength 固定 640、1280 右半空白 → 隨寬伸展上限 920；`audit15B_main_find/sell/member_1280x800.png`
3. 分類樹缺捲軸 → 加垂直捲軸、底部按鈕列釘底；`audit15B_main_1280x800.png`
4. 腳本清單缺橫捲軸（長描述截斷）→ 加橫捲軸
5. 腳本屬性面板小高度溢出 → Canvas+捲軸、說明框釘底；920×600 驗證
6. 引導頁最近腳本兩行值被列高 31 裁切 → rowheight 38＋捲軸＋描述欄伸展；`audit15B_main_guide_1280x800.png`
7. 引導頁磚塊不伸展、1280 右側空白 → expand+fill x
8. 引導頁「不再顯示」被捲軸擠右下 → 先 pack bottom 釘左下
9. 設定對話框 1020 寬小於 req 1033、無 minsize、640×480 底部鈕裁切 → 1040×680＋minsize(840,600)；`audit15B_dialog_settings*.png`（DIALOG 237/238）
10. 設定常規頁腳本目錄欄不伸展 → column weight＋sticky ew
11. 設定腳本格式頁長列撐寬、右側範例/按鈕被裁 → 長列 columnspan=3、註解 wraplength 540；`audit15B_dialog_settings_tab3.png`
12. 設定熱鍵頁長提示 708px 撐寬 → wraplength 560
13. 運行日誌缺捲軸/無 minsize → minsize(480,320)＋捲軸
14. 腳本庫缺捲軸 → minsize(480,320)＋捲軸＋函數欄伸展
15. 分享源碼缺捲軸 → minsize(520,420)＋雙向捲軸
16. 對比腳本固定 1100×580 超 1057 螢幕 → 依螢幕收斂＋minsize(760,420)＋欄寬收斂
17. 備份對話框無 minsize → (360,300)
18. 導入嚮導 740×690 在 762 高溢出 → 依螢幕收斂＋minsize(620,520)＋檔名欄伸展（DIALOG 192）
19. 任務管理器無 minsize → (520,300)
20. Importer 嚮導無 minsize → (520,380)

### 抓抓／錄製／小精靈（qm_tools.py）
21. 放大鏡開啟即重疊抓抓主窗左欄 → 建構 withdraw、左/右放置、兩側放不下挪主窗讓位（1280 驗證）；`audit15B_picker_color_default.png`（DIALOG 285）
22. 找圖找色測試窗壓主窗右緣 60px → 放右側並收斂螢幕內（DIALOG 376）
23. 放大鏡欄位截斷 → 321×590→335×600 對齊原圖 335 寬、欄寬收斂；`audit15B_picker_magnifier.png`
24. 句柄頁擠壓（左欄 348＋樹 420 超窗寬、刷新鈕裁切、父視窗標題列被裁）→ 左欄 318、樹 240 伸展、欄寬/padding 收斂；`audit15B_picker_handle_default.png`（DIALOG 292）
25. 圖像頁綠字說明截斷 → wraplength 330→285（DIALOG 289）
26. 圖像頁底部欄位小寬溢出 → 欄寬 12→10、padding 36→16
27. 圖像處理子頁右側空白 → 按鈕 fill x
28. 顏色頁功能描述懸空大片空白 → 釘底（對齊原圖位置，DIALOG 293）
29. 鼠標頁說明懸空 → 綠字釘底、wraplength 640（DIALOG 290）
30. 抓抓底部狀態擠按鈕 → 狀態欄伸展＋wraplength 隨寬
31. 找圖找色測試窗底部大片空白 → 356×620→356×540、程式碼區雙向伸展
32. 錄製窗無 minsize、狀態 wraplength 520 超窗寬、缺捲軸 → minsize(340,170)＋響應式 wrap＋捲軸；`audit15B_recorder_default.png`（DIALOG 167）
33. 小精靈固定 800×730 不可縮、762 高溢出 → 可縮放＋minsize(720,620)；`audit15B_elfmaker_default.png`（DIALOG 351-353）
34. 小精靈欄位不伸展 → 名稱/輸出/範本等 fill x expand
35. 小精靈腳本清單缺捲軸 → 加垂直捲軸
36. UserVar 多變量溢出 → Canvas＋捲軸＋minsize(520,320)＋欄伸展（DIALOG 266）
37. 通用文字/幫助對話框缺捲軸 → 捲軸＋minsize(420,300)

### 編輯器（qm_editor.py，未動設計器佈局）
38. 腳本頁右屬性欄 1057/1024 被裁（欄 min 總和 1226）→ `_apply_body_mins` 隨寬收斂（<1150：300/360/240；≥1150 維持 video6 量測 362/480/292）＋右欄 pack_propagate(False) 防 req302 撐爆；1024/1057/1280 右欄貼齊驗證；`audit15B_editor_1024x700min.png`
39. 附件頁名稱欄固定 620 把預覽推出 1024 → 名稱 420 伸展、預覽 minsize 260→220；`audit15B_editor_attach_1024x700.png`（原圖 attachment 1280×905）
40. 普通視圖長行截斷缺橫捲軸 → 加橫捲軸
41. 中央側 icon 欄小高度裁切 → Canvas＋滾輪捲動
42. 底部幫助面板固定高 150 → 隨窗高 19% 收斂 120–260
43. 變量查看值欄不伸展 → 值欄 stretch
44. 基本命令捲軸內容不溢出仍佔寬 → 自動隱藏/顯示
45. 編輯器對話框 minsize：學習中心(640,440)、資源庫(700,360)、編輯庫(480,360)、分享源碼(540,460)

佈局修正共 **45 項**。未改：基本命令手風琴預設收合（video6 證據）、小精靈 banner 兩側藍邊、主 banner 中段空白（伸展圖鈕會變形，保留）。

### 追加1：導入鈕直接選檔（chang 要求）
- 主工具列「導入」→ 直接 `askopenfilenames`（篩選 `*.Q *.q`、次選 `*.Qe`、所有檔案；可多選），選完複製進**當前分類**並刷新、選取第一支；非腳本略過計數、同名沿用終止/重試換名/忽略覆蓋（STRING 61927）、取消回 `[]`。
- 原 DIALOG 192 嚮導保留為文件選單「導入腳本（貼上內容）…」（`import_scripts_wizard`），不擋路；tooltip/說明已更新。
- 測試：模擬選檔多選 2 支 .Q＋1 支 .txt 進當前分類、篩選斷言、取消、同名重試換名（test_audit15B）。
- 截圖：`截圖/audit15_import.png`（對話框顯示「按鍵精靈腳本 (*.Q)」篩選；Xvfb Tk 對話框，Windows 原生外觀未實機驗證）。

### 追加2：exe 不打包腳本、QMScript 建在 exe 旁（chang 要求）
- `build.bat` 已確認只 `--add-data image;image`＋`lib;lib`，無 QMScript（測試斷言）。
- 程式：`app_base_dir()`（frozen＝`sys.executable` 目錄／原始碼＝專案目錄）、`resource_base_dir()`（frozen＝`_MEIPASS`／原始碼＝專案）、`default_script_dir()`、`ensure_script_dir()`。exe 執行 QMScript 不存在自動建立在 exe 旁（非 _MEIPASS 暫存），範例不內建、清單為空可導入/新建；原始碼維持讀專案 QMScript。設定檔/備份/小精靈輸出/Import.log 走 exe 旁，lib 走資源目錄；舊設定若指向 _MEIPASS 內 QMScript 視為失效。編輯器 `_script_dir`/CONFIG 同步 exe 旁。
- 測試：monkeypatch `sys.frozen/_MEIPASS/sys.executable` 驗兩模式路徑、自動建立、空目錄無假腳本。
- **README 註明（整合時主代理更新）**：exe 與 QMScript 資料夾放一起；首次執行自動在 exe 旁建空 QMScript；範例腳本只在專案 zip 的 QMScript 內、不進 exe，要範例把 zip 內 QMScript 整包複製到 exe 旁；或用「導入」選 .Q 進當前分類。

### 追加3：腳本分開不寫進代碼（chang 要求）
- 移除寫死 `EXAMPLE_SCRIPTS`（54 支範例清單）/`EXAMPLE_CATEGORIES`/`DEFAULT_CATEGORIES`（主視窗）/`_OPEN_CATEGORIES`（編輯器打開選單）；分類由 QMScript 資料夾結構決定（未分類＝根目錄 .Q、子資料夾＝分類、新增資料夾刷新即新分類）；列序改路徑序；新建腳本不再依寫死分類關 Enable（外部範例 .Q 自身 Enable=0 由檔案決定，61 支全 Enable=0 驗證）。
- 學習中心移除寫死演示腳本路徑（9 課），「開啟演示腳本」改從外部 QMScript 選 .Q（frozen 為 exe 旁）；教學文字保留。
- grep 斷言測試：UI 代碼（主視窗/qm_editor/qm_tools/qm_designer）無上述識別字與範例名（自動備份功能說明/選擇條件結構演示/顏色Color插件/QQ消息發送器/一鍵抓圖等）；引擎/插件檔內證據註解提及範例名屬出處說明、非清單，保留。新建空白模板（TracePrint 腳本開始）為新建才產生檔案，保留。
- 過時測試同步更新：test_audit14G（範例清單→外部資料夾驗證、首列改路徑序）、test_audit14I（放大鏡 335×600、附件預覽 220，Step15B 證據值）。

### 追加4：原版 QMScript 結構掃描（chang 截圖：子資料夾自動備份/基本命令/插件命令/腳本技巧/網頁/網絡遊戲＋winmine.bmp）
- **會讀到顯示**：exe 旁 QMScript 放同結構＋.Q，啟動自動掃描（遞迴 .q/.qe）；分類＝子資料夾名、未分類＝根目錄 .Q、非 .Q（如 winmine.bmp）忽略不報錯不入清單；新增資料夾刷新後自動成新分類；導入後自動刷新。專案現有 QMScript 即此結構（六子資料夾＋我的腳本1.Q＋61 支範例）。
- 測試模擬此結構：六分類＋winmine.bmp＋根目錄/子資料夾 .Q，斷言分類清單、bmp 忽略、未分類/子分類顯示、新增資料夾成新分類；空 QMScript 只剩未分類、清單為空、不生成檔案。
- **README 註明**：把原版/zip 的 QMScript 整包放到 exe 旁（或原始碼專案目錄）即自動顯示；子資料夾就是分類、根目錄 .Q 在「未分類」、bmp 等非腳本檔放著無妨；新分類＝在 QMScript 下新增資料夾後按刷新。

### 測試（Xvfb）
- test_audit15B **PASS 84 FAIL 0**（佈局＋導入＋frozen 路徑＋無寫死 grep＋原版結構＋空目錄）
- test_audit14H PASS 47/0（編輯器改動後必跑）、test_engine PASS 405/0
- test_audit14A–K 全過（27/43/29/36/44/48/30/47/36/43/33）、test_audit15C 28/0、test_audit15D 63/0
- py_compile：按鍵精靈9.py／qm_tools.py／qm_editor.py／test_audit15B.py OK
- 未實機驗證（Windows）：原生檔案對話框外觀/多選、PyInstaller exe 實際執行建 QMScript、DPI/視窗管理員差異。
### C 反編譯查證
## Step15-C 反編譯查證（未接線選單/STRING/DIALOG/plugin ini/qmacro.ini/Help）

證據來源：`evidence/decompile/{main,picker,recorder}_dialogs.txt`（MENU 17+2、DIALOG 46+13+4、STRING 625+76+82）、原版 `qmacro.ini`、`plugin/*.ini`+DLL 靜態字串、主 exe ASCII/UTF-16 字串、Help.exe（VB6）字串。原版 exe/DLL 僅靜態解析，未執行、未用 Wine。前四輪清單已接線項不重複；主 STRING 大量未用項多為註冊/會員/連網文案，不湊數接線。

### A. qmacro.ini 額外鍵讀寫（21 項，qm_help.QMACRO_EXTRA_KEYS + 主視窗接線）

主 exe ASCII 字串有 `區段\鍵` 形式（與樣本 `[MacroEditor] ScriptLineRecomposeTips` 一致）及裸鍵名。樣本 qmacro.ini 39 鍵前輪已全接線，本輪補字串表多出的鍵；有鍵才覆寫、型別失敗保留原值、保存時寫回 qmacro.ini。裸鍵區段為推定（依相鄰字串），逐項標明：

1. `MacroEditor\BlankLineAutoDel`→editor_strip_blank（區段\鍵原文；STRING 62325 自動縮進去除空行）
2. `MacroEditor\BlankLineAutoDelTips`→blank_line_auto_del_tips（原文）
3. `ScriptLineRecomposeOpen`→script_line_recompose_open（裸鍵，區段推定 MacroEditor）
4. `TempBackupMacroFileInterval`→auto_save_interval（裸鍵，區段推定 Backup）
5. `ExportCommentsFile`→export_annotation（裸鍵，區段推定 MacroEditor；DIALOG 238 導出批注檔）
6. `TextViewFont`→editor_font_family/size/bold（裸鍵，區段與 `family,size,bold` 值格式推定）
7. `CreateBackupMacroFile`→auto_backup_on_save（裸鍵，區段推定 Backup）
8. `MacroBackupFolder`→backup_dir（裸鍵，相鄰預設 `script_backup`，區段推定 Backup）
9. `MacroBackupTime`→auto_backup_periodic（裸鍵，區段推定 Backup）
10. `Backup\LastMacroBackupTime`→last_backup_date（原文，相鄰 `%Y%m%d`/`%Y-%m-%d.zip`）
11. `HotkeyMode`→hotkey_mode（裸鍵，相鄰 `\qmacro.ini`，區段推定 General；DIALOG 238 熱鍵模式五式）
12. `HotkeyBeep`→sound_tip（裸鍵，區段推定 General；DIALOG 238 發音提示）
13. `ProcessPriority`→run_priority（裸鍵，區段推定 General；DIALOG 238 運行優先順序六級）
14. `General\SystemLog`→system_log（原文，相鄰 `qmacro.log`）
15. `EditWndStatus\DisableMacroEditPrompt`→disable_macro_edit_prompt（原文；STRING 61892）
16. `EditWndStatus\DisableMacroSourcePrompt`→disable_macro_source_prompt（原文；STRING 61891）
17. `CurrentViewTab`→editor_current_view_tab（裸鍵，區段推定 EditWndStatus）
18. `LeftHelperTab`→editor_left_helper_tab（裸鍵，區段推定 EditWndStatus）
19. `MacroInfoAutoHide`→editor_macro_info_auto_hide（裸鍵，區段推定 EditWndStatus）
20. `CommandAutoHide`→editor_command_auto_hide（裸鍵，區段推定 EditWndStatus）
21. `Debug\LastWatchVarList`→debug_last_watch_vars（原文）

22. 代碼顏色鍵 `MacroViewSentenceColors\SentenceColorType0..11`→color_* 十二欄（區段與 `SentenceColorType%d` 原文；值格式 RRGGBB 推定，壞值不覆寫）。

### B. 未接線選單（MENU 570，3 項）

MENU 570 `查看腳本`(33064)/分隔線/`粘帖`(57637)/`全選`(57642) 前輪未接線，程式碼無「查看腳本」。歸屬小精靈製作腳本清單為推定（清單原無右鍵選單），接線於 qm_tools.PackageDialog（清單改 extended 多選、移除支援多刪）：
23. 查看腳本：唯讀文字窗顯示選取腳本內容；未選提示 STRING 61930「請先選擇一個腳本！」，檔不存在 STRING 62308。
24. 粘帖：剪貼板每行一腳本路徑加入清單（去重、不存在者略過並以 STRING 62308 提示）。
25. 全選：右鍵選單+Ctrl+A（主視窗腳本列表亦加 Ctrl+A）。

### C. DIALOG 未用項（2 項）

26. Recorder DIALOG 100/STRING 101「关于 Recorder」：錄製工具選單加「關於 Recorder(&A)...」，顯示「Recorder，1.0 版 / Copyright (C) 2011」（簡體原文轉繁體）。
27. DIALOG 1000「提醒更新..」：標籤「請選擇需要更新安裝的專案:/說明:/確 定」照模板，設定「檢查更新」改開此窗；本復刻不連線檢查新版，清單只列本機 9.51.11790 與降級說明，確定開官網（推定）。
- DIALOG 193「瀏覽按鍵精靈網」、568「索引標籤控制項設置頁面」未接線：前者現導入對話框已降級開系統瀏覽器、後者屬設計器範圍（本輪勿改 qm_designer.py），明列未做。

### D. Help.exe 字串（3 項）

Help.exe UTF-16 字串：`\qmacro.ini`、`CQMacroMainFrameLastPos`、`Left`（三 URL 與三標題前輪已入 BEGINNER_HELP）：
28. 新手幫助依 qmacro.ini `[CQMacroMainFrameLastPos] Left/Top` +40 定位（定位方式推定；無記錄用父視窗 +40）。
29. 新手幫助加 STRING 62005「點擊這裡訪問官網」連結標籤。
30. 新手幫助 Esc 關閉+確定鈕 focus。

### E. STRING 接線（主視窗/設定，10 項）

qm_help 新增 STRING_MESSAGES（約 28 條原文）、STRING_FILE_FILTERS、SIM_MODES(61952)、STARTUP_VISIBILITY(62009)、HOTKEY_FUNCTIONS(62013)、PICKER_CAPTURE_MODES(62016)、SENTENCE_COLOR_CATEGORIES(62244) 表格；實際接線：
31. 多選狀態列 STRING 62247「您選擇了%d個項目」。
32. 匯出腳本篩選 STRING 62136「腳本檔案(*.Q)」。
33. 匯出加密標籤 STRING 62337「加密腳本檔案(*.QME)」（模式保留 *.Qe 降級註明）。
34. 設定保存狀態列 STRING 62299「設置成功」+62086。
35. 備份資料夾對話框標題 STRING 62241「請選擇資料夾」。
36. 設定頁顏色分類改 STRING 62244 十二分類原文表。
37. 設定頁新增勾選：開啟腳本行重組（ScriptLineRecomposeOpen）。
38. 設定頁新增勾選：自動縮進去除空行提示（BlankLineAutoDelTips）。
39. 設定頁新增勾選：記錄系統日誌 qmacro.log（General\SystemLog）。
40. 設定頁註腳改「保存至 qmacro_py.ini 與 qmacro.ini 原版鍵」。

### F. plugin ini/DLL 未核對（10 項）

41–45. Web.dll 靜態字串別名 GoBack/GoForward/NewTab/GotoTab/CloseTab 分派至 Web.ini 的 Back/Forward/TabNew/TabGoto/TabClose（qm_plugins.PLUGIN_METHOD_ALIASES；對映推定，命令樹不新增節點）。
46. 五別名說明補入 qm_help（標明別名推定）。
47. Color.CountColor 簽名還原 Color.ini 全形逗號原文「區域搜索顏色數量(左，上，右，下，…)」。
48. Window.GetClass 簽名還原 ini 空格「(窗口句柄) [類名]」。
49. Window.IsWindow 簽名還原「(窗口句柄) [不存在0,存在1]」。
50. Window.GetExePath 簽名還原「(窗口句柄) [程序路徑]」。
- plugin ini 其餘差異（Window Close/CloseEx、BkgndColor/GetSysInfo 無說明行、File 順序散亂、Web Html* 參數序）前輪已記錄，不重複。

### 測試與截圖

- `test_audit15C.py`：28 項全過（額外鍵 apply/extract 往返含字體/顏色/壞值、STRING 表與篩選、plugin 簽名與別名分派、主視窗 qmacro.ini 額外鍵讀寫往返、多選狀態列、設定新勾選、新手幫助/提醒更新、小精靈粘帖/全選/查看、錄製關於）。
- 既有測試：test_audit14A 27、14C 29、14D 36、14K 33 全過。
- 截圖：`截圖/audit15C_main.png`、`audit15C_settings.png`、`audit15C_beginner_help.png`、`audit15C_update_reminder.png`、`audit15C_package.png`、`audit15C_recorder.png`（xvfb 實拍）。
- 改動檔案：qm_help.py、按鍵精靈9.py、qm_tools.py、qm_plugins.py、test_audit15C.py（未改 qm_designer.py）。

### 未驗證/降級

- Windows 真機未驗證（xvfb 模擬）；裸鍵區段、TextViewFont/顏色值格式、MENU 570 歸屬、Web 別名對映、新手幫助定位、提醒更新確定開官網皆為推定，已逐項標明。
- DIALOG 193/568 未接線（理由見 C）；STRING 62280 中止確認等未加，避免改變既有 UX/測試。
### D 引擎邊界
## D 引擎/格式邊界（55編號項/63斷言，test_audit15D.py 全過）

證據：`doc/command.ini`、`doc/syntax.xml`、`plugin/*.ini`、原版 66 範例 Q、
`lib/*.qml` 10 支、VBScript 語意（Q 為 VBScript 超集，見語法支援度.md）。
原版 exe/DLL 未執行；標「推定」者無原版直接證據、依 VBScript/寬容原則鎖定。
未重複清單1–4（命令樹/插件UI/範例行為主線/qmacro.ini 等已查項不重列）。
改檔：`qm_engine.py`、`qm_script.py`、新增 `test_audit15D.py`；
未改 `qm_designer.py`/`qm_editor.py` 佈局。

### A 指令邊界（11項，command.ini 格式行）
1. Delay 負數/浮點/數字字串不卡死不報錯（推定寬容）。
2. KeyPress/LeftClick 次數 0/負＝不動作（推定；清單外新邊界）。
3. KeyPress 字串鍵名 "A" 可用。
4. MoveTo 浮點座標銀行家捨入 10.5→10（推定）。
5. SetSimMode 99 明確報錯（command.ini 僅 0普通/1硬件/2超級）。
6. Beep 無參預設 800Hz/200ms（推定）。
7. GetPixelColor 越界回 "000000"（推定，backend 層）。
8. FindColorEx 相似度 >1 夾值仍找色（推定）。
9. WaitKey 賦值形式、GetLastKey() 括號形式皆可（command.ini 格式）。
10. TracePrint 無參印空行不報錯（推定寬容）。
11. IfColor 命中分支（syntax.xml IfColor 關鍵字）。

### B Q 語法邊界（27項，syntax.xml＋VBScript 語意；修 9 項）
12. For Step 0 明確報錯（防無限迴圈）。
13. For 浮點 Step 0→0.3/0.1 只跑 0、0.1、0.2（Double 語意）。
14. Dim a(-1) 報錯；Dim a() UBound=-1。
15. 陣列浮點索引 a(0.6) 捨入取 a(1)（VBScript）。
16. And/Or 不短路、右側函數照呼叫（VBScript 語意）。
17. 【修】(-8)^(1/3) 原得 complex 後誤報「物件不可轉成字串」，
    改繁中「負數不可開分數次方」。
18. 【修】10^400 原得天文整數（int 次方），改 Double 溢位報錯；
    同修 0^-1 原洩漏 Python 英文例外。
19. 0^0=1、2^10=1024 整數格式不變。
20. 【修】Split count=0 回空陣列（VBScript；原忽略當全切）。
21. Split 空分隔符回單元素原字串（VBScript）。
22. 【修】IsObject(Nothing)=True、VarType(Nothing)=9（vbObject；
    原 False/12）。
23. 【修】Set x=5 明確報錯「Set 賦值需要物件」（VBScript；原版範例
    Set 皆物件/Nothing，加嚴安全）；Set 物件/Set Nothing 正常。
24. 【修】Let x=5 陳述式支援（VBScript Let；原報未定義函數）。
25. 【修】Const A=B（B 未定義/後定義）明確報錯（原靜默 Empty）；
    引用已定義常數與內建常數 vbCrLf 正常。
26. 【修，推定】重複 Rem 標籤 Goto 取第一處（原後者覆寫跳最後一處；
    無原版證據，取先者較不意外）。
27. 重複 Dim 保留原值不重置（推定寬容，迴圈內 Dim 安全）。
28. Erase 純量變 Empty（推定寬容，VBScript 應報錯、QM 無證據）。
29. Sub 當值使用回 Empty（推定寬容，VBScript 應報錯、QM 無證據）。
30. Rnd(-1) 同種子重複、Randomize 重演（VBScript）。
31. Join 省略分隔符為空格（VBScript 預設）。
32. Replace start 越界回空字串（VBScript）。
33. Option Compare Text 明確語法錯誤（VBA 專有、syntax.xml 無證據）。
34. Val() 未定義明確報錯（VBA 專有、command.ini/範例無證據，不自創）。

### C .Q 格式邊界（8項；修 3 項）
35. 【修】UTF-8 BOM 開頭 .Q 正確解析（原 [General] 無法辨識、
    整份誤作腳本）。
36. 【修】小寫 [general]/description= 鍵正規化（原 description 與
    Description 並存、存檔重複兩行）。
37. 重複鍵後者勝、BeginHotkey=abc 回 0（推定寬容）。
38. Description 含 "=" 完整保留；Enable= 空視為停用（缺鍵預設 1）。
39. 未知區段 [Foo] 原文保留往返。
40. 【修】[Attachment] base64 損壞/非 zip 原靜默丟棄、存檔遺失；
    改原文保留於 extra_sections 並原樣寫回（不宣稱可解）。
41. Comment 尾點/空行「.」往返不增不減（原版 66 範例格式）。
42. UserVar DropList 預設值取對應選項值（範例下拉型用戶自定義變量）。

### D 插件參數預設/邊界（13項，plugin/*.ini）
43. Color.GetRGB 分量夾值 0~255（推定，同 RGB 內建夾值先例）。
44. Color.ColorToRGB 短色碼 "FF" 解為 R=255（BGR 序，Color.ini）；
    壞色碼 "ZZZZZZ" 明確報錯。
45. Encrypt.Md5String("")=d41d8cd9…（Encrypt.ini MD5 加密字符串；
    方法名 Md5String 見範例插件演示.Q）。
46. Encrypt.Md5File 缺檔明確報錯不回空。
47. Sys.GetDir(99)/Sys.ExitOS(99) 模式越界報錯（Sys.ini 列舉範圍）。
48. Window.Find("","") 回 0（推定）。
49. File.ReadINI 缺檔回空字串、File.IsFileExit("")=False（推定；
    File.ini ReadINI/IsFileExit）。
50. 未知插件/未知方法明確繁中報錯（官方 17 插件清單）。
51. Media.Play 缺檔 TracePrint 警告不中斷腳本（推定；Media.ini
    播放音頻）。

### E 範例逐支跑（4項彙總，逐支執行）
52. 專案 QMScript 61 支逐支 load_q＋check_syntax 全過。
53. 原版 QMScript 66 支逐支 load_q＋check_syntax 全過。
54. 原版 66 支逐支 load→save→load 往返：script/comment/附件集合
    無遺失（附件含 [Attachment]/[UIPackage]/[RelativeFile] 範例）。
55. 原版 lib/*.qml 10 支逐支 check_syntax 全過。

（A11+B27+C8+D13+E4 中 B/C 合併計項，測試斷言共 63 項全過。）

### 未修觀察（無證據不自創，供父代理參考）
- Err.Raise 0 目前 Err.Number=1（VBScript 行為不確定，未鎖定）。
- Dim a As Integer 型別標註被忽略、賦 1.6 不轉型（VBScript 本不支援
  As 宣告，QM syntax.xml 有 As 關鍵字供 Declare；寬容保留）。
- RunApp "" 交 backend 處理、引擎不驗空路徑（推定）。
- StopThread 無效 ID 靜默、GetThreadID 主線程回 0（推定）。

### 驗證
- `python3 test_audit15D.py`：PASS 63 / FAIL 0。
- 回歸：`test_engine.py` PASS 405/FAIL 0；test_audit14A/B/D/E/G 全過；
  14C/14K 以 xvfb-run 全過（29/33）；其餘 GUI 測試無 DISPLAY 未跑
  （未改 designer/editor 佈局）。
- 未驗證：原版 exe 實機邊界行為（Wine 跑不了，沿用既有守衛）；
  推定項待 chang Windows 真機或原版截圖證據再調整。


---

## 反編譯修正清單6（Step16，共205項）

### A 捲軸專項（43處）
根因：canvas pack 先於捲軸佔滿整欄，捲軸 parcel=0 寬1px 未 mapped，自動隱藏邏輯叫不回。修：捲軸先 pack 保留寬度 width=12、滾輪遞迴綁定含下拉框、展開捲到分類頂部、收合 scrollregion 還原；主視窗/編輯器/設計器/抓抓/小精靈全介面捲軸補齊。test_audit16A 66 PASS。截圖 audit16_scroll.png、audit16_scroll_moved.png。

### B UI/對話框/選單（96項）
# Step16 工人B 反編譯查證修正清單（UI/對話框/選單）

證據來源：`evidence/decompile/main_dialogs.txt`（MENU/DIALOG/STRING）、
`picker_dialogs.txt`、`recorder_dialogs.txt`、Importer.exe 靜態 PE
資源解析（DIALOG 100/130/132/133）、主視窗截圖。推定皆明標。
只改 UI 五檔，未碰捲軸邏輯（工人A）、未動 README。
測試：`test_audit16B.py` 94 PASS / 0 FAIL（Xvfb），截圖
`截圖/audit16B_*.png` 6 張。Windows 真機未驗證。

## qm_help.py
1. STRING 32765「查找...」/32766「查找並替換...」入 STRING_MESSAGES 並接編輯器標題。檔案：qm_help.py、qm_editor.py
2. STRING 61908「目前執行到第%d條語句」入表並接斷點狀態。qm_help.py、qm_editor.py
3. STRING 61909「腳本已經停止執行」入表並接調試結束狀態（原自創「就緒」）。qm_help.py、qm_editor.py
4. STRING 62030「#1001：沒有選擇腳本檔案！」入表並接小精靈無腳本。qm_help.py、qm_tools.py
5. STRING 62038「恭喜您，小精靈製作成功！\n%s\n是否打開生成小精靈所在的資料夾？」入表並接主視窗。qm_help.py、按鍵精靈9.py
6. STRING 62049「已暫停到第%d行的中斷點上」入表並接斷點狀態。qm_help.py、qm_editor.py
7. STRING 62142「#1024：你所保存的路徑不在按鍵精靈的QMScript目錄下，請確認路徑！」入表並接另存為。qm_help.py、按鍵精靈9.py
8. STRING 62159「您的腳本存在錯誤，無法正常運行。\n\n您需要現在就打開腳本編輯器查看錯誤嗎？」入表並接運行錯誤。qm_help.py、按鍵精靈9.py
9. STRING 62160「出現問題，加密不成功。」入表並接主視窗+編輯器加密失敗。qm_help.py、按鍵精靈9.py、qm_editor.py
10. STRING 62161「加密已成功完成。」入表並接主視窗+編輯器加密成功（降級格式註明保留）。qm_help.py、按鍵精靈9.py、qm_editor.py
11. STRING 62162「腳本 "%s" 存在錯誤，不能加入小精靈。…」入表並接小精靈缺檔逐檔確定忽略/取消（缺檔視為錯誤腳本為推定）。qm_help.py、qm_tools.py
12. STRING 62221「已有同名命令庫檔存在,是否覆蓋?」入表並接命令庫新建同名。qm_help.py、qm_editor.py
13. STRING 62222「刪除所選中命令庫,您確認嗎?」入表並接命令庫刪除（回收站註明保留）。qm_help.py、qm_editor.py
14. STRING 62302「請選擇.OCX文件！」入表並接 OCX 選擇標題。qm_help.py、qm_editor.py
15. STRING 62305「點擊確定將直接設置界面，是否繼續？…」入表並接 MENU 447 使用設計界面確認。qm_help.py、qm_editor.py
16. STRING 62314「控件命名不合法或者存在重名，請重新命名。」入表並接設計器三種命名錯誤。qm_help.py、qm_designer.py
17. STRING 62323「#1017：導出命令庫出錯！…」入表並接命令庫導出失敗。qm_help.py、qm_editor.py
18. STRING 62324「導出命令庫成功！命令庫名是%s\n點擊[確定]會打開…」入表並接導出成功問開資料夾。qm_help.py、qm_editor.py
19. STRING 61936「點擊這裡瀏覽按鍵精靈腳本網…」入表並接找腳本頁。qm_help.py、按鍵精靈9.py
20. STRING 62028「免費按鍵精靈腳本」入表並接找腳本頁。qm_help.py、按鍵精靈9.py
21. STRING 33020「按鍵精靈學習資料\n學習中心」入表，學習中心狀態 tip 改短提示原文。qm_help.py、按鍵精靈9.py
22. PROP_DESCRIPTIONS 表：61991 啟動熱鍵說明。qm_help.py（接線見 58）
23. PROP_DESCRIPTIONS：61992 暫停/繼續熱鍵說明。qm_help.py
24. PROP_DESCRIPTIONS：62007 中止熱鍵說明（原文「按下這個腳本」照錄）。qm_help.py
25. PROP_DESCRIPTIONS：61994 全部中止熱鍵說明。qm_help.py
26. PROP_DESCRIPTIONS：61997 禁止重複運行說明。qm_help.py
27. PROP_DESCRIPTIONS：62024 腳本循環/循環次數說明。qm_help.py
28. PROP_DESCRIPTIONS：62040 自動運行說明。qm_help.py
29. PROP_DESCRIPTIONS：62084 腳本設置（UserVar）說明。欄位對映依標籤同名推定。qm_help.py
30. DESIGNER_ALIGN_TIPS 表 16 項：33021 左對齊/33022 右對齊/33023 頂端對齊/33024 底部對齊。qm_help.py（接線見 44）
31. DESIGNER_ALIGN_TIPS：33025 同樣寬度/33026 同樣高度/33027 同樣寬度和高度。qm_help.py
32. DESIGNER_ALIGN_TIPS：33028 水準居中/33029 垂直居中（第二組置中對映推定）。qm_help.py
33. DESIGNER_ALIGN_TIPS：33030 水準等距放置/33031 垂直等距放置。qm_help.py
34. DESIGNER_ALIGN_TIPS：33032 預覽/33033 設置界面/33035 刪除。qm_help.py
35. DESIGNER_ALIGN_TIPS：33067 中間對齊/33068 居中對齊（第一組置中對映推定）。qm_help.py
36. 共用 dialog_keys：tab 循環（含 Shift-Tab）、Esc/Enter、初始焦點，語意同主視窗 _dialog_keys。qm_help.py
37. DIALOG 100 關於：網址藍字可點開站（可點為推定，原版無證據）、Esc/Enter=確定、焦點確定。qm_help.py
38. 新手幫助/whatsnew/WQM/提醒更新（DIALOG 1000）：tab 序、Esc/Enter、焦點、whatsnew minsize+文字捲軸、提醒更新清單雙擊=確定（雙擊推定）。qm_help.py

## qm_designer.py
39. 預覽鈕提示改 STRING 33032 原文。qm_designer.py
40. 設置界面勾選提示改 STRING 33033 原文。qm_designer.py
41. 刪除鈕提示改 STRING 33035 原文。qm_designer.py
42. 對齊鈕三組提示全改 STRING 原文（33021-33031/33067/33068）。qm_designer.py
43. _tip 保存原文、狀態列攤平換行顯示。qm_designer.py
44. 控件命名三種錯誤訊息改 STRING 62314 原文。qm_designer.py
45. 選項頁數量上限 20→100（STRING 62340「設置選項頁數量，範圍：1~100個」）。qm_designer.py
46. DIALOG 568「索引標籤控制項設置頁面」實作（Step15 明列未做項）：清單/確定/取消/「滑鼠按兩下清單可修改選項頁名」照模板，雙擊 focus 改名欄。qm_designer.py
47. DIALOG 568 新增/刪除選項頁（STRING 62333「對選項卡進行添加、刪除等操作」，按鈕名推定）。qm_designer.py
48. DIALOG 568 刪頁時頁範圍內有其他控件（中心點落入選項卡範圍，歸屬推定）問 STRING 62338「你刪除的選項頁中有控件存在，是否要刪除？」。qm_designer.py
49. 畫布雙擊選項卡開 DIALOG 568（入口推定；未加右鍵選單項，因 MENU 473 無此項）。qm_designer.py

## qm_tools.py
50. 關於 Picker 補 picker STRING 62104 副標「抓點/抓滑鼠/抓圖輔助工具」+ Esc/Enter/焦點確定。qm_tools.py
51. 抓抓設置（picker DIALOG 377）tab 序照模板（熱鍵擷取→其他勾選→預設值/確定/取消）+ Esc/Enter + 焦點首擷取。qm_tools.py
52. 放大鏡抓點熱鍵標籤改大寫 CTRL+ALT+1..0（picker DIALOG 285 id=1429-1438）。qm_tools.py
53. 選取儲存點狀態顯示 picker STRING 62133 第一點熱鍵..第十點熱鍵。qm_tools.py
54. 微調光標狀態改 picker STRING 62134 向左移動/向上移動/向右移動/向下移動。qm_tools.py
55. 句柄頁標籤改半形冒號「選擇視窗:」（picker DIALOG 292 id=1364）。qm_tools.py
56. 句柄頁綠字補引號「“生成腳本”內容」（picker DIALOG 292 id=1457）。qm_tools.py
57. 圖像頁網格顯示但未放大點擊提示 picker STRING 62145「請先放大後，再點擊網格。」（放大判定顯示比例<1 推定）。qm_tools.py
58. 圖像框選狀態補 picker STRING 62158「矩形大小：W×H」（格式推定）。qm_tools.py
59. 影像處理子頁標題補 picker STRING 62115「圖像編輯-未命名」。qm_tools.py
60. 放大鏡選單精簡/完整標籤（picker STRING 62098/62099，與 62100/62101 隱藏/顯示捕抓資訊並列）。qm_tools.py
61. UserVar 對話框（DIALOG 266）底列 tab 序保存/恢復默認/退出 + Esc=退出、Enter=保存。qm_tools.py
62. 命令大全開啟聚焦搜索框（STRING 62029「搜索 」）+ Esc 關閉。qm_tools.py
63. 小精靈無腳本訊息改 STRING 62030 原文。qm_tools.py
64. 小精靈缺檔逐檔問 STRING 62162 確定忽略續做/取消中止，忽略後清單寫回 result。qm_tools.py
65. 錄製工具選單加 disabled 群組標題「設置...」（STRING 61902，群組標題推定）。qm_tools.py

## 按鍵精靈9.py
66. 屬性面板欄位 hover 顯示 PROP_DESCRIPTIONS 到下方說明灰框（截圖右下灰框為欄位說明區）。按鍵精靈9.py
67. 保存鈕 hover 狀態 tip STRING 32827「保存當前腳本的屬性」。按鍵精靈9.py
68. 恢復鈕 hover 狀態 tip STRING 32830「恢復到預設的屬性」。按鍵精靈9.py
69. 設定 reset_defaults 補 Step15C 三勾選重置（recompose_open=False/blank_tips=True/system_log=False，預設值照 settings 預設）。按鍵精靈9.py
70. DIALOG 426 登錄窗實作：用戶名:/密 碼:/伺服器:/自動登錄/記住密碼/免費註冊/忘記密碼/登錄，控件序照模板；會員頁加入口鈕。本機降級明說：不連網、不存明文密碼，僅記用戶名/伺服器/勾選至 settings。按鍵精靈9.py
71. 登錄驗證 STRING 62282「帳號或者密碼為空，請您輸入後再登錄」。按鍵精靈9.py
72. 登錄驗證 STRING 62303「用戶名為空或包含非法字元，請重新輸入」。按鍵精靈9.py
73. 登錄驗證 STRING 62304「密碼為空或包含非法字元，請重新輸入」。按鍵精靈9.py
74. Importer 嚮導補 DIALOG 130 群組標題「添加需要導入的腳本」（IMPORTER_WIZARD add_label）。按鍵精靈9.py
75. Importer 嚮導顯示 STRING 118「按兩下檔可以查看導入前後改動」。按鍵精靈9.py
76. Importer 清單雙擊查看原始檔案（STRING 117 第2點）。按鍵精靈9.py
77. Importer DIALOG 132 正在導入步：progress bar + %d/%d + log 清單逐檔更新（取代無進度）。按鍵精靈9.py
78. Importer DIALOG 133 完成步：導入完成訊息 +「查看日誌檔」鈕（取代 messagebox 後直接 destroy）。按鍵精靈9.py
79. 小精靈成功改 STRING 62038 問是否打開生成資料夾（原只顯示 result message）。按鍵精靈9.py
80. 加密成功/失敗改 STRING 62161/62160（降級格式註明保留）。按鍵精靈9.py
81. 另存為存到腳本目錄外警告 STRING 62142（確認續存推定）。按鍵精靈9.py
82. 運行腳本引擎錯誤問 STRING 62159 是否打開編輯器查看，確定開該腳本編輯器。按鍵精靈9.py
83. 找腳本頁補 STRING 62028/61936 原文（降級說明保留）。按鍵精靈9.py
84. 學習中心 tip 改 STRING 33020 短提示「按鍵精靈學習資料」。按鍵精靈9.py

## qm_editor.py（未碰捲軸段落）
85. 斷點暫停狀態改 STRING 62049+61908 原文。qm_editor.py
86. 調試結束狀態改 STRING 61909 原文。qm_editor.py
87. 查找/查找並替換對話框標題改 STRING 32765/32766。qm_editor.py
88. 編輯器加密成功/失敗同步 STRING 62161/62160。qm_editor.py
89. MENU 447「使用按鍵精靈製作界面」先問 STRING 62305 確認再切頁。qm_editor.py
90. OCX 選擇標題改 STRING 62302、篩選改 STRING 62085「ActiveX控件(*.ocx)|*.ocx|所有檔(*.*)|*.*||」。qm_editor.py
91. 命令庫新建同名問 STRING 62221 是否覆蓋（原只警告）。qm_editor.py
92. 命令庫新建預設內容改 STRING 62219 模板原文。qm_editor.py
93. 命令庫刪除確認改 STRING 62222 原文（回收站註明保留）。qm_editor.py
94. 命令庫導出篩選改 STRING 62322「命令庫文件(*.qml)|*.qml||」。qm_editor.py
95. 命令庫導出失敗改 STRING 62323 原文。qm_editor.py
96. 命令庫導出成功問 STRING 62324 是否打開資料夾。qm_editor.py

## 驗證
- test_audit16B.py：94 PASS / 0 FAIL；截圖 audit16B_main_prop/login/importer/about/tab_pages/picker_settings.png。
- 迴歸：14F 48/0、14H 47/0、14I 36/0、14K 33/0、15B 84/0、15C 28/0。
- 15D 62/1（B26 Option Compare）、test_engine 404/1（Step12C 普通視圖翻譯矩陣）：皆引擎/翻譯區（工人C施工中檔案 qm_engine/qm_translate），與本輪 UI 修改無關，未處理。
- 未驗證：Windows 真機（Xvfb 模擬）、登錄連網（本機降級）、Importer 原版對比工具 TortoiseMerge 行為。


### C 引擎/插件/格式（66項）
# Step16 工人C 查證修正清單（引擎/插件/格式）— 共 66 項

證據根目錄：`evidence/original/QuickMacroPortable/`（下稱原版）。
測試：`test_audit16C.py` 66 項全過（C01–C50，C41 分 17 插件類別）。
只改：qm_engine.py / qm_plugins.py / qm_script.py / qm_translate.py /
qm_commands.py / qm_runner.py / qm_win32.py；未動 README、未改範例 Enable=0。

## Q語言/VBS 邊界（qm_engine.py）
1. C01 具名參數 `F(b:=2,a:=1)` 原照位置綁定得 21，現依參數名重排得 12。
   證據：原版 doc/command.xml VBS 函數章節（VBScript 具名參數語法）。
2. C02 具名參數名稱不存在原默默綁定，現報錯。證據同上（推定錯誤形式）。
3. C03 `Option Compare Text` 原不支援（只收 Explicit），現字串等號不分大小寫。
   證據：VBScript Option Compare 語句（command.xml VBS 章節）。
4. C04 InStr 省略 compare 預設改 vbUseCompareOption，跟隨 Option Compare。
5. C05 StrComp 省略 compare 同上。
6. C06 Select Case 等值/範圍/Is 比較跟隨 Option Compare Text。
7. C07 `Option Compare Binary` 可還原二進位比較。
8. C08 `Static` 區域變數跨呼叫保留（原每次重置）。
   推定：syntax.xml 未列 Static，依 VBScript 標準語意實作，明標推定。
9. C09 Erase 動態陣列後 IsArray=False（原仍為陣列）。
   證據：VBScript Erase 語句（動態陣列釋放記憶體）。
10. C10 Erase 動態陣列後 UBound 報索引超出範圍（原回舊上界）。
11. C11 Erase 固定陣列仍重置元素（回歸守衛，未改行為）。
12. C12 `1 Is 1` 原回 True，現非物件報型別不符。證據：VBScript Is 運算子。
13. C13 Err.Number 除以零原一律 1，現 11。證據：VBScript 執行期錯誤編號表。
14. C14 Err.Number 型別不符現 13。
15. C15 Err.Number 索引超出範圍現 9。
16. C16 `Err.Raise n,source,desc` 原丟棄 source，現 Err.Source 保留。
17. C17 `DateDiff("w",...)` 原同 "d" 回天數，現計完整週數。
    推定：VBScript DateDiff "w" 標準語意（command.xml 未載細節）。
18. C18 `CBool(Null)` 原回 False，現報型別不符（Err 13）。證據：VBScript Null 傳播規則。
19. C19 `ScriptEngine`/`ScriptEngineMajorVersion` 無括號原回 Empty，現 VBScript/5。
    證據：command.xml VBS 函數清單。
20. C20 `GetRef("過程名")` 原未實作，現可取得過程參照並呼叫。
    證據：command.xml VBS 函數清單含 GetRef。
21. C21 Dictionary 已有資料後改 CompareMode 原默默生效使舊鍵失效，現報錯。
    證據：Scripting.Dictionary CompareMode 規則。
22. C22 Dictionary CompareMode 只收 0/1（vbBinaryCompare/vbTextCompare），原任意值接受。
23. C23 Dictionary Remove 不存在鍵原默默，現報錯。
24. C24 RegExp `m.SubMatches(0)` 括號寫法原報「沒有方法」，現可取值。
    證據：VBScript RegExp Match.SubMatches 集合。
25. C25 FSO BuildPath 對 Windows 磁碟路徑原映射成 Linux 路徑，
    現純字串組合 `c:\x\y.txt`。證據：範例 .Q 內 Windows 路徑用法。
26. C26 FSO GetParentFolderName 同上，`c:\x\y.txt` 父層 `c:\x`。
27. C27 全形標點 `：，（）` 詞法正規化；UserVar DropList 全形冒號可解析。
    證據：原版 doc/command.ini [UserVar] DropList 舉例用全形冒號。
28. C28 qml 算法庫 `Lib.算法.提取字串符中所有數字` 行為驗證（原版 lib/算法.qml，
    專案 lib 與原版逐字相同）。
29. C29 qml 常用函數 `兩點距離` Import 後可呼叫（專案 lib/常用函數.qml）。

## UserVar 形式 / .Q 格式（qm_script.py）
30. C30 `UserVar n=1+2` 預設原只取第一字面值變 1，現求值 3。
    證據：command.ini [UserVar] 預設值為運算式。
31. C31 `UserVar s="a"&"b"` 預設原 "a"，現 "ab"。
32. C32 一行冒號分隔兩句 UserVar 原第二句遺失，現皆解析。
    證據：Q語言冒號分隔多句（範例 .Q）。
33. C33 UserVar 運算式預設經引擎播種後值正確（整合驗證）。
34. C34 `parse_key("1")` 原回 1（滑鼠碼），現 49（數字鍵虛擬碼）；
    多位數字字串仍作虛擬碼。證據：command.ini [KeyPress] 鍵名/鍵碼形式。
35. C35 .Q 未知區段、Enable=0、`=` 值往返保留（格式守衛，未改行為）。

## 插件 ini 參數（qm_plugins.py）
36. C36 `Plugin.Sys.GetPath` 別名 GetDir。證據：原版 plugin/Sys.ini「得到路徑」；
    英文名 GetDir 有範例證據，GetPath 為推定別名，明標。
37. C37 `Plugin.Window.Top(hwnd,True/False)` 布林寫法原報錯，現 True=置頂。
    推定：Window.ini Top 參數形式，布林為常見寫法，明標推定。
38. C38 Bkgnd 句柄 0 原 Mock 假裝成功回 1，現回 0（找色/找圖除外）。
    推定：PostMessage(0,...) 原版必失敗，明標推定。
39. C39 `Sys.SetSc` 色深原任意值直送後端，現驗證 8/16/24/32。
    證據：Sys.ini 設置屏幕色深參數；值域為推定，明標。
40. C40 插件整數參數原截斷（Window.Move 10.6→10），現銀行家捨入 →11，
    與引擎 MoveTo 一致。推定對齊，明標。

## 翻譯普通檢視文字（qm_translate.py）
41. C41-01~17 插件行普通檢視原一律「調用插件命令 X.Y（參數）」，
    現用原版 plugin/*.ini 繁體說明模板 `$n` 代入，逐類別驗證：
    Color / ColorEx / File / Sys / Window / Bkgnd / BkgndColor / Msg /
    Media / Encrypt / Console / Pic / Net / Memory / Office / Web /
    GetSysInfo（共 17 項）。證據：原版 plugin/*.ini 右值繁體模板含 $1..$n。
42. C42 `Option Compare Text` 原誤譯「調用副程式 Option」，現正確說明。
43. C43 `Static c` 原誤譯「調用副程式 Static」，現「定義靜態變數」。
44. C44 `Resume Next` 原誤譯「調用副程式 Resume」，現正確說明。

## win32 後端邊界（qm_win32.py）
45. C45 mouse_click/mouse_wheel/key_press 次數或滾動量 0 原強制動作 1 次，
    現不動作。證據：command.ini [LeftClick] {次數}、[MouseWheel] 滾動量。
46. C46 capture_region 超大區域原 MemoryError 崩潰，現回空圖。
    推定上限 64M 像素，明標。
47. C47 mouse_down/up 未知滑鼠鍵原 Windows 路徑 KeyError，現退回左鍵。

## runner / commands
48. C48 qm_runner 中止熱鍵非數字（.Q StopHotkey=abc）原 int() 崩潰，現退 123。
49. C49 qm_runner 倒數非數字原崩潰，現視為到期。
50. C50 qm_commands 命令庫清單補專案 lib/常用函數.qml（兩點距離/等待顏色），
    47→49 項，編輯器我的命令庫可雙擊插入。

## 已知連帶（需父代理處理，非本工人可改檔案）
- test_engine.py「Step12C 普通視圖翻譯矩陣」兩條舊期望
  （Plugin.Window.Close hwnd、BkgndColor.FindColor 預期「調用插件命令…」）
  與第 41 項 ini 模板新行為衝突：404 PASS / 1 FAIL，期望需更新為模板文字。
- test_audit15D.py B26「Option Compare Text不支援」期望與第 3 項衝突，需更新。
- test_audit15C.py 需 $DISPLAY，本環境無法跑（既有環境限制，非回歸）。
- test_audit15B.py 55 項全過。

## 推定明標彙總（無原版直接證據者）
C02 錯誤形式、C08 Static、C17 DateDiff "w"、C36 GetPath 別名、
C37 Window.Top 布林、C38 Bkgnd 句柄 0 回 0、C39 SetSc 色深值域、
C40 插件座標捨入、C46 擷取上限。其餘皆有 command.xml/command.ini/
plugin ini/lib qml/範例證據或 VBScript 標準語意。


## 反編譯修正清單7（Step16，共155項）

證據根目錄：`evidence/`（decompile/main_dialogs.txt 的 STRING、
original/QuickMacroPortable 的 doc/command.xml、doc/command.ini、
doc/syntax.xml、plugin/*.ini、QMScript 範例、qmacro.ini）。
不重複清單1–6；每項皆實際改程式碼（無「查證確認」灌水項），
推定明標。未改 qm_editor.py（左欄佈局由另一執行者處理）。
測試：`evidence/test_list7.py` 160 PASS / 0 FAIL；
迴歸 step14 test_engine 對本版程式碼 401 PASS / 3 FAIL / 1 SKIP，
3 FAIL 與修改前備份跑同一測試結果相同（既有：Step13J多腳本入包、
Step12C普通視圖翻譯矩陣（清單6已知衝突）、Step14清單4存在路徑）。

### A 引擎 qm_engine.py（41項）
1. 無括號呼叫使用者 Function 三種上下文原回 Empty，現正確呼叫：
   `TracePrint F`、`x=F`、`If F Then`（含參數傳值路徑
   _is_bare_value_name）。證據：command.xml VBS Function 語句、
   VBScript 標準語意；同名變數仍優先（守衛測試）。
2. 常數表補 27 個原缺常數（引用時靜默變 Empty，如
   `Err.Raise vbObjectError+1` 變 1）：vbObjectError(-2147221504)、
   vbFirstJan1/vbFirstFourDays/vbFirstFullWeek(1/2/3)、
   vbMsgBoxHelpButton/vbMsgBoxSetForeground/vbMsgBoxRight/
   vbMsgBoxRtlReading(16384/65536/524288/1048576)、
   vbDatabaseCompare(2)、TristateTrue/False/UseDefault(-1/0/-2)、
   DriveType 六常數 UnknownType/Removable/Fixed/Remote/CDRom/
   RamDisk(0–5)、FileAttributes 九常數 Normal/ReadOnly/Hidden/
   System/Volume/Directory/Archive/Alias/Compressed
   (0/1/2/4/8/16/32/64/2048)。
   證據：command.xml 常數分類（其他/MsgBox/日期和時間/比較/
   Tristate/DriveType/FileAttributes 常數節點），值依 VBScript
   標準常數表。
3. VBScript Byte 版字串函數 7 個原報「未定義的函數」，現實作
   （UTF-16LE 位元組計）：LenB/LeftB/RightB/MidB/InStrB/AscB/ChrB。
   證據：command.xml 字符串函數章節同族；Byte 版為 VBScript
   標準函數（推定原版 VBS 引擎支援）。
4. IfColor 判斷條件非法值（如 5）原靜默當等於，現報錯。
   證據：command.ini [IfColor] 判斷條件僅 0等於/1不等於/2近似等於
   （3=不近似為既有擴充保留）。
5. CreateObject 失敗 Err.Number 原回 1，現 429。
   證據：VBScript 執行期錯誤 429（ActiveX 元件無法建立物件）；
   command.xml CreateObject 函數節點。
6. CDate 英文月名格式 2 種原報無法辨識，現可解析：
   "29-Feb-2020"、"Feb 29, 2020"（含 %d %b %Y/%B %d, %Y）。
   證據：command.xml CDate 函數節點；格式支援為推定。

### B 腳本格式/鍵名 qm_script.py（41項）
7. vk_name 顯示表補 16 鍵（原回「鍵碼NN」）：Clear(12)、
   Select(41)、Execute(43)、Help(47)、Apps(93)、Num*(106)、
   Num+(107)、Num-(109)、Num.(110)、Num/(111)、LShift(160)、
   RShift(161)、LCtrl(162)、RCtrl(163)、LAlt(164)、RAlt(165)。
   證據：KEY_NAMES 已有對應鍵名、Win32 虛擬鍵碼表。
8. parse_key 補 19 鍵名（原報「不認識的鍵名」）：Win(91)、
   Menu(93)、NumPadMultiply/Add/Subtract/Decimal/Divide/Enter
   (106/107/109/110/111/13)、Oem1/OemPlus/OemComma/OemMinus/
   OemPeriod/Oem2–Oem7(186–192、219–222)。
   證據：command.ini [KeyPress] 鍵名/鍵碼形式、Win32 VK 表。
9. UserVar 預設值 VBS 字面值 5 種原變字串，現正確求值：
   &HFF→255、&O17→15、1e3→1000.0、.5→0.5、5.→5.0。
   證據：command.ini [UserVar] 默認值為 VBS 表達式。
10. save_q 拒絕可執行程式附件（原可存入 .Q）。
    證據：STRING 61984「#1025：為了腳本的安全性，可執行程式
    不能作為腳本附件！」；副檔名清單 exe/com/bat/cmd/scr/msi 為推定。

### C 普通檢視翻譯 qm_translate.py（13項）
11. 插件別名普通檢視 4 個原回「調用插件命令 …」，現用正名
    plugin ini 模板：Color.RGBToColor/GetColor→GetRGB
    （Color.ini「合併RGB為（$1，$2，$3）的顏色」）、
    File.IsFileExist/ExistFile→IsFileExit
    （File.ini「判斷文件$1是否存在」）。別名為 qm_plugins
    dispatch 實際接受寫法。
12. Case 形式 3 種補中文關係：Case Is>3→「情況：值大於 3」、
    Case 1 To 3→「值在 1 到 3 之間」、Case 1,2,3→「值為 … 之一」。
    證據：VBS Select Case 語法（command.xml Select Case 節點）。
13. BeginThread Foo(1) 原譯截斷「啟動線程執行 Foo(1」，
    現「啟動線程執行 Foo（參數 1）」。
    證據：command.ini [BeginThread] 格式。
14. Beep 1000,500 原丟棄參數，現「響一聲（1000,500）」。
    證據：STRING 108「響一聲」、Media.ini 蜂鳴器頻率/時間。
15. PutAttachment 原譯「展開附件 "路徑","檔案"」未分路徑/檔案，
    現「展開附件 "*.bmp" 到路徑 "."」。
    證據：STRING 108「展開附件」、command.ini [PutAttachment]。
16. LogStart 無參數原回原文未譯，現「開始記錄日誌」。
    證據：command.ini [LogStart]。
17. GetPixelColor(1,2) 裸呼叫原誤譯「調用副程式 GetPixelColor」，
    現「取得指定點（1,2）顏色」。
    證據：command.ini [GetPixelColor] 得到指定位置的點的顏色。
18. VBS Stop 語句原回原文，現「停止執行（Stop 除錯中斷）」。

### D 幫助/STRING qm_help.py（15項）
19. get_help 裸插件方法名原回空字串，現唯一方法名可查
    （如 GetScRX→Sys 說明；FindColor 等多插件同名不猜）。
    證據：plugin/*.ini 方法名全表。
20. get_help("DropList") 原回空字串，現回 UserVar 說明。
    證據：command.ini [UserVar] 下拉型 DropList{...} 形式。
21. STRING_MESSAGES 補 12 條 main_dialogs.txt 原文：
    61926 #1015沒有找到腳本檔案、61963/61964 等待按鍵、
    61965/61966 等待滑鼠鍵、61984 #1025可執行附件、
    62032 #1028沒有指定中止熱鍵、62053 檔案已改變是否保存、
    62248 檔案名命名不合法、62253 沒有找到%s、
    62254 %s不存在或無效目錄、62307 是否保存錄製的腳本資訊
    （61984 接線 save_q、62248 接線設計器新建腳本，見下）。
22. tk_filetypes 未知 STRING 篩選 id 原 KeyError 崩潰，現回空清單。

### E 設計器/工具/後端（45項）
23. qm_designer _q_literal 布林原轉 1/0、None 轉字串 "None"
    寫入腳本，現 True/False/""（勾選框值回寫後 If x=True 成立）。
    證據：command.ini [True]/[False]。
24. qm_designer 新建腳本名稱非法字元（\ / : * ? " < > |）
    原不驗證，現以 STRING 62248 原文警告。
25. qm_tools vk_display 補 8 鍵顯示：RWin(92)、Apps(93)、
    LShift/RShift/LCtrl/RCtrl/LAlt/RAlt(160–165)，原回「鍵NN」。
26. qm_tools _elf_safe_name Windows 保留裝置名 CON/COM1 等
    原原樣回傳（Windows 無法建立），現加底線後綴；
    另限制 100 字長度（推定）。
27. qm_win32 掃描碼表補 31 鍵（原 scan_code 回 0，硬體模擬
    KeyPressH 等這些鍵失效）：Pause/CapsLock/PrintScreen/
    ScrollLock、標點 11 鍵（; = , - . / ` [ \ ] '）、
    小鍵盤 Num0–Num9 與 Num*/Num+/Num-/Num./Num/。
    值依 PS/2 set1 掃描碼表。

### 未驗證/推定
- Windows 真機未驗證（Linux Mock/Xvfb 環境）。
- 推定項：Byte 版字串函數原版支援、CDate 英文月名格式、
  可執行附件副檔名清單、_elf_safe_name 長度上限、
  FileAttributes/DriveType 等常數值依 VBScript 標準表
  （command.xml 僅有分類節點，無逐值表）。
- qm_editor.py 未改（左欄佈局另一執行者施工中）；本清單改動
  檔案：qm_engine.py、qm_script.py、qm_translate.py、qm_help.py、
  qm_designer.py、qm_tools.py、qm_win32.py、README.md。

## 反編譯修正清單8（Step16，共117項）

證據來源：`evidence/original/QuickMacroPortable/doc/command.xml`
（標準VBS命令：函數/方法/對像/屬性分類）、`doc/command.ini`
（[UserVar] 等區段）、`plugin/*.ini`（Window/File 簽名）、
`lib/網絡.qml` 與範例 .Q 實際用法（Microsoft.XMLHTTP、
Adodb.Stream、CDO.Message）。原版行為以 VBScript/FSO/WSH/ADO
標準語意為準（command.xml 明列這些對像/函數）；無直接證據者
逐項標「推定/降級」。不重複清單1–7。測試：
`evidence/test_list8.py` PASS 55 / FAIL 0（117 項全覆蓋，
XMLHTTP 以本機 http.server 驗證）；回歸
`evidence/test_list7.py` PASS 160 / FAIL 0。
Windows 真機未驗證（Linux Mock 環境）。

### A VBScript 核心（qm_engine.py，38項）
1. CByte(Null) 回 Null（原報錯）。
2. CInt(Null) 回 Null。
3. CLng(Null) 回 Null。
4. CSng(Null) 回 Null。
5. CDbl(Null) 回 Null。
6. CCur(Null) 回 Null。
7. CDate(Null) 回 Null。
8. LenB(Null) 回 Null。
9. LeftB(Null,n) 回 Null。
10. RightB(Null,n) 回 Null。
11. MidB(Null,n) 回 Null。
12. InStrB(Null,n) 回 Null。
13. AscB(Null) 回 Null。
14. ChrB(Null) 回 Null。
15. IsNumeric(Date) 回 False（原 True）。
16. IsDate(數字/布林/Empty/Null) 回 False（原數字回 True；
    CDate(數字序號) 仍支援）。
17. CBool("") 型別不符錯誤 Err 13（原 False）。
18. DateSerial 兩位數年：0–29→2000–2029、30–99→1930–1999
    （原 29→1929）。
19. CDate/TimeValue 支援 AM/PM（如 "1:02 PM"→13 時）【推定】。
20. CByte 子型別保留：VarType 17、TypeName "Byte"（原 3/Long）。
21. CInt 子型別保留：VarType 2、TypeName "Integer"。
22. CLng 子型別保留：VarType 3、TypeName "Long"。
23. CSng 子型別保留：VarType 4、TypeName "Single"。
24. CDbl 子型別保留：VarType 5、TypeName "Double"。
25. CCur 自 CDbl 拆出：VarType 6、TypeName "Currency"。
26. InStr 起始位置 <1 報 Err 5（原回 1）。
27. InStrRev 起始 0 或 <-1 報 Err 5（-1 仍合法）。
28. StrComp compare=2（vbDatabaseCompare）報 Err 5【推定】，
    原默默當二進位比較。
29. LBound 維度驗證比照 UBound（原 LBound(Array(1,2),2) 回 0，
    現 Err 9）。
30. FormatDateTime 格式超出 0–4 報 Err 5（原默默用一般格式）。
31. IsMissing 分辨省略 Optional 與顯式 Empty（原皆 True；
    現省略 True、顯式 Empty False）。
32. On Error GoTo 0 不再清除 Err（原 Err.Number 歸 0）。
33. ReDim Preserve 只能改最後一維（原可改非最後一維），
    違者 Err 5。
34. RegExp.Replace "$$" 產生字面 "$"（原輸出 "$$"）。
35. Matches 索引超出範圍報 Err 9 明確訊息（原洩漏 Python 式錯誤）。
36. SubMatches 索引超出範圍報 Err 9 明確訊息。
37. Dictionary 預設呼叫 d("missing") 建鍵（同 d.Item，
    原回 Empty 不建鍵）。
38. CDate(True/False) 以日期序號 -1/0 轉換。

### B Err 物件（qm_engine.py，10項）
39. Sqr(-1) 等參數域錯誤 Err.Number=5（原一律 1）。
40. Dictionary 重複鍵 Err.Number=457。
41. Dictionary Remove 不存在鍵 Err.Number=32811【推定】。
42. RegExp 樣式錯誤 Err.Number=5017【推定】。
43. Err.Raise 第4參數 HelpFile 被保存（原遺失）。
44. Err.Raise 第5參數 HelpContext 被保存（原遺失）。
45. Err.HelpFile/HelpContext 可寫（原唯讀回空/0）。
46. Err.Clear 重置 HelpFile/HelpContext。
47. 檔案已存在類錯誤 Err.Number=58。
48. 資料夾不存在類錯誤 Err.Number=76。

### C FSO/TextStream/File/Folder/Drive（qm_engine.py，35項）
49. TextStream.Read 負數長度報 Err 5。
50. TextStream.Read 已關閉/非讀取模式報錯（Err 52【推定】）。
51. TextStream.Skip 負數報 Err 5。
52. TextStream.WriteBlankLines 負數報 Err 5。
53. TextStream.ReadAll 已關閉/非讀取模式報錯。
54. File.Attributes 唯讀位元依實際權限（原一律 0）。
55. File.Attributes 可寫 ReadOnly 位元（chmod 對映）。
56. File.Drive 屬性補齊（原無）。
57. File.ShortName 補齊【降級：非 Windows 回原檔名】。
58. File.ShortPath 補齊【降級：非 Windows 回原路徑】。
59. File 預設字串為 Path（原字串語境報錯，如
    TracePrint fso.GetFile(...)）。
60. Folder.Drive 屬性補齊。
61. Folder.ShortName 補齊【降級同上】。
62. Folder.ShortPath 補齊【降級同上】。
63. Folder.Attributes=16（Directory）。
64. Folder.Type="資料夾"。
65. 根目錄 Folder.ParentFolder 回 Nothing。
66. Folder 預設字串為 Path（原 TracePrint
    fso.GetSpecialFolder(2) 報錯）。
67. GetDrive("c:") DriveLetter="C"（原 Linux Mock 為空）。
68. Drive.Path 含磁碟代號（如 "C:\\"）。
69. Drive.DriveType=2（Fixed）【推定/降級】。
70. Drive.FileSystem 屬性補齊（非 Windows 回空，降級）。
71. Drive.SerialNumber 屬性補齊（回 0，降級）。
72. Drive.ShareName 屬性補齊（回 ""）。
73. Drive.VolumeName 可寫【降級：僅物件內保存】。
74. Drive 預設字串為 Path（串接不再報錯）。
75. FSO.OpenTextFile 模式只收 1/2/8（原非法模式當附加寫入）。
76. FSO.CreateFolder 已存在報 Err 58（原默默成功）。
77. FSO.DeleteFile 不存在報 Err 53（原默默成功）。
78. FSO.DeleteFolder 不存在報 Err 76（原默默成功）。
79. FSO.CopyFile overwrite=False 且目的存在報 Err 58。
80. FSO.MoveFile 目的存在報 Err 58（原覆寫）。
81. FSO.GetFile 不存在報 Err 53（原回假物件）。
82. FSO.GetFolder 不存在報 Err 76（原回假物件）。
83. FSO.GetSpecialFolder 只收 0/1/2（原 9 回暫存資料夾）。

### D WSH/ADO/XMLHTTP/CDO（qm_engine.py，19項）
84. WScript.Shell.Environment("Process") 回環境集合物件
    （原回空字串，Set env=... 失敗）。
85. Shell.SpecialFolders(未知名稱) 回 ""【推定】（原回家目錄）。
86. Adodb.Stream Type 只收 1/2（原任意值接受）。
87. ADO WriteText 須文字模式（原二進位模式也接受）。
88. ADO Write 須二進位模式（原文字模式也接受）。
89. ADO ReadText(-2) 只讀一行（原讀全部）。
90. ADO Flush 方法補齊（原報沒有方法）。
91. Microsoft.XMLHTTP/MSXML2.XMLHTTP CreateObject 支援
    Open/Send（證據 lib/網絡.qml；原報不支援，
    命令庫網絡函數整支不可用）。
92. XMLHTTP responseText。
93. XMLHTTP responseBody（bytes）且 LenB 可量位元組數。
94. XMLHTTP status/statusText/readyState。
95. XMLHTTP setRequestHeader 與 Send(body)（PUT 實測）。
96. XMLHTTP getResponseHeader。
97. XMLHTTP getAllResponseHeaders。
98. XMLHTTP Abort（readyState 歸 0）。非同步 async=True
    降級同步執行【降級明標】。
99. CDO.Message CreateObject 與 From/To/Subject/TextBody
    等屬性存取（證據 lib/網絡.qml 發送郵件；原報不支援）。
100. CDO Configuration.Fields(name).Value 與 Fields.Update。
101. CDO Send 明確報降級錯誤（無 SMTP 設定不假裝寄出）。
102. bytes（responseBody/ADO 二進位）轉字串以 decode_text
    解碼（原報「物件不可轉成字串」）。

### E 插件/後端/腳本格式（15項）
103. Plugin.Window.Close(0) 回 0（qm_win32.py；原回 1 假成功，
    比照 Active/Max 等）。
104. Plugin.Window.CloseEx(0) 回 0。
105. Plugin.Window.SendString(0,...) 回 0。
106. Plugin.Window.SendKeyPress(0,...) 回 0。
107. Plugin.Window.SendKeyDown(0,...) 回 0。
108. Plugin.Window.SendKeyUp(0,...) 回 0。
109. Plugin.File.DeleteFile 不存在回 0【推定】
    （qm_plugins.py；原回 1）。
110. Plugin.File.DeleteFolder 不存在回 0【推定】。
111. Backend.scan_code 未知 VK 回 0（qm_win32.py；
    原回 VK 本身冒充掃描碼，MapVirtualKey 失敗回 0）。
112. Backend.beep 頻率 37–32767Hz/時長非負驗證，
    無效回 0【推定】（原負值回 1）。
113. UserVar 尾端 ' 註釋不再吞進預設值/說明（qm_script.py；
    證據 command.ini [UserVar]）。
114. decode_text 支援 UTF-16LE BOM（原整檔 NUL 亂碼）。
115. decode_text 支援 UTF-16BE BOM。
116. qm_shield.pid_alive 負 pid 回 False（原 os.kill(-1,0)
    查程序群組回 True，看門狗誤判主程序存活）。
117. qm_runner.move_script_entry 序號越界夾回有效範圍
    （原原樣回傳，呼叫端選到不存在的列）。

### 未驗證/推定彙總
- Windows 真機未驗證：FSO/Drive 屬性、Window 句柄回傳、
  Beep、XMLHTTP 皆 Linux Mock/本機伺服器驗證。
- 推定項：19、28、41、42、50、69、85、109、110、112。
- 降級項：57、58、61、62、70、71、73、98（async 同步）、101。
- 本清單改動檔案：qm_engine.py、qm_plugins.py、qm_script.py、
  qm_win32.py、qm_runner.py、qm_shield.py、README.md；
  新增測試 evidence/test_list8.py。未改 qm_editor.py/
  qm_designer.py/qm_tools.py/按鍵精靈9.py（A/B 施工中），
  版號不動。

## 反編譯修正清單9（Step16，共112項）

證據：`evidence/decompile/main_dialogs.txt`（MENU 209 熱鍵右鍵選單、
DIALOG 148 按鍵組合、DIALOG 182 調試啟動/中止/暫停/單步/步過、
DIALOG 237 設置、DIALOG 238 熱鍵模式五式/全局熱鍵、STRING
61990–62013/62025/62032）、`evidence/original/QuickMacroPortable/
qmacro.ini`（[General] EndHotkey=123/Mod=0、[SysHokey]
StepInHotkey=145/Mod=0、StepOverHotkey=145/Mod=4；SysHokey 為
原版拼字）、66 支原版範例熱鍵值分布（BeginHotkey 121×61、122×3、
32771×1、49×1；BeginHotkeyMod 0×65、2×1；PauseHotkey 0×65、
120×1；StopHotkey 123×65、32771×1；其餘 Mod 全 0）。
不重複清單1–8（已 grep 核對）；每項皆實際改程式碼，推定明標。
未動 qm_tools.py HotkeyCapture 擷取核心與 qm_editor.py F10/F12
綁定（主代理施工中）、未動版號。
測試：`evidence/test_list9.py` PASS 88 / FAIL 0；迴歸
test_list7 PASS 160、test_list8 PASS 55；Xvfb 主視窗+設定頁
煙霧測試五功能列齊全。Windows 真機未驗證（Linux/Xvfb）。

### 修飾鍵位元證據衝突（未翻轉既有慣例）
既有慣例 1=Alt、2=Ctrl、4=Shift 與範例 BeginHotkeyMod=2
（Ctrl+1 推定）及 RegisterHotKey MOD_* 相符；但 DIALOG 182
「步過[Alt+ScrollLock]」與 qmacro.ini StepOverHotkeyMod=4
若同指預設，則 4=Alt（msctls_hotkey32 HOTKEYF_SHIFT=1/
CONTROL=2/ALT=4、MENU 209 順序 Shift/Ctrl/Alt 亦指向此）。
樣本 ini 可能為使用者自訂值，無直接證據定案，故本清單不翻轉
全域慣例（翻轉須連 HotkeyCapture 擷取核心一併改，主代理範圍），
僅在此明標衝突待 chang 真機確認原版步過熱鍵實際組合。

### A 熱鍵正規化/顯示/解析 qm_script.py（34項）
1. 新增 normalize_hotkey：非法 vk（abc/None）→(0,0) 無熱鍵
   （PauseHotkey=0 範例證據），原 hotkey_name 回「無」但各呼叫端
   int() 崩潰。
2. mod 只留 1|2|4（MENU 209 只有 Shift/Ctrl/Alt），越界位元遮罩。
3. vk=0 時 mod 歸 0，清除熱鍵不殘留修飾鍵（HotkeyCapture ✕ 語意）。
4. 滑鼠熱鍵碼只認 32769–32779（MENU 209 十一項），32780 起非法。
5. '121.0'/'2' 浮點字串寬容轉換（.Q/ini 手改值）。
6. bool 不冒充鍵碼（True 原變左鍵 VK 1）。
7. 主鍵即 Shift（16/160/161）去掉 Shift mod，免「Shift+Shift」。
8. 主鍵即 Ctrl/Alt（17/162/163、18/164/165）同上去重複。
9. hotkey_name 非法值回「無」（原 vk_name 回原文 'abc'/'None'）。
10. vk_name 補滑鼠按鈕 VK 1–6（左鍵/右鍵/Cancel/中鍵/X1/X2）。
11. vk_name 補 Browser/Media/Launch VK 166–183 顯示名。
12. vk_name 補 Kana/Kanji/Convert/NonConvert/Accept/ModeChange/
    Sleep（21/25/28/29/30/31/95）。
13. parse_key 認滑鼠熱鍵中文名十一項（MENU 209 原文，顯示可
    round-trip；原報不認識的鍵名）。
14. parse_key 認 Num*/Num+/Num-/Num./Num/ 顯示名（106/107/109/
    110/111）。
15. parse_key 底線不敏感（Page_Up=PageUp，DIALOG 148 查詢按鍵碼）。
16. parse_key 補 LBUTTON/RBUTTON/CANCEL/MBUTTON/XBUTTON1/2 別名。
17. parse_key 補 PRIOR/NEXT/SNAPSHOT 別名（33/34/44）。
18. parse_key 補 LCONTROL/RCONTROL/LMENU/RMENU/BREAK 別名。
19. parse_key 負數/越界數字明確報錯（原 -1 原樣回傳冒充鍵碼）。
20. 新增 parse_hotkey_text：'Ctrl+Alt+F10'→(121,3)（原小精靈
    文字路徑只取最後一段、修飾鍵遺失）。
21. parse_hotkey_text 認 'Shift+左鍵雙擊' 滑鼠熱鍵文字。
22. parse_hotkey_text '無'/空字串→(0,0) 清除語意。
23. parse_hotkey_text 非法修飾鍵名回 (0,0) 不猜測。
24. parse_hotkey_text 重複修飾鍵只計一次（位元或）。
25. QScript begin_hotkey/mod 成對正規化+setter 寫回正規值。
26. QScript pause_hotkey/mod 同上（範例 Pause 0/120）。
27. QScript stop_hotkey/mod 同上（範例 Stop 123/32771）。
28. qmacro_hotkeys 明寫 EndHotkey=0 保留無熱鍵（原缺鍵/0 不分、
    被 F12 預設覆蓋）。
29. qmacro_hotkeys 非法值（abc/負數）退原版預設不靜默變無熱鍵。
30. qmacro_hotkeys mod 遮罩（EndHotkeyMod=9→1）。
31. qmacro_hotkeys 認 [SysHotkey] 誤拼 fallback（僅原版
    [SysHokey] 缺鍵時，推定寬容；寫回仍原版拼字）。
32. MOUSE_HOTKEY_NAMES 公開匯出供各模組共用單一真相。
33. hotkey_name 走 normalize（字串 vk '121' 顯示 F10）。
34. vk_name 越界（255+/負數）回「無」不顯示假鍵碼。

### B 顯示/監聽 qm_tools.py（非擷取核心，18項）
35. hotkey_display 非法 vk/mod 不崩潰回「無」（原 ValueError）。
36. hotkey_display mod 遮罩與修飾鍵主鍵去重複。
37. vk_display 非法值回「無」。
38. vk_display 補 Clear(12)/PrintScreen(44)（原回「鍵12/鍵44」）。
39. vk_display 補滑鼠按鈕 VK 1–6 顯示名。
40. vk_display 91 改 LWin 與 qm_script 一致（原 Win）。
41. is_mouse_hotkey 非數字回 False（原崩潰）。
42. HotkeyModeListener.register 非法 id 不崩潰。
43. HotkeyModeListener.register 非法 vk 移除同 id 舊註冊。
44. HotkeyModeListener.register mod 遮罩/字串寬容。
45. _mod_down 主鍵即修飾鍵時不要求該鍵未按下（原 Shift 熱鍵
    精確比對永不成立、永不觸發）。
46. 輪詢滑鼠彈起熱鍵以按下當下修飾狀態為準（先放 Ctrl 再放
    滑鼠仍觸發，原漏觸發）。
47. 軟體模式 hook 長按自動重複只觸發一次（原 WM_KEYDOWN 連發
    連續觸發，與普通模式邊緣觸發不一致）。
48. 軟體模式 hook 認 KEYUP/SYSKEYUP 清除按下狀態（配合 47）。
49. 軟體模式滾輪 delta=0 不誤判滾輪向下（MENU 209 滾輪上下）。
50. hook 修飾鍵比對傳入主鍵（配合 45，Shift 本身可作熱鍵）。
51. make_package 中止熱鍵正規化寫入小精靈.ini（非法值原
    int() 崩潰打包；DIALOG 352 默認中止熱鍵）。
52. _norm_hotkey 共用 qm_script.normalize_hotkey（缺模組時
    本地 fallback 同規則）。

### C RegisterHotKey 監聽 qm_win32.py（6項）
53. 新增 _normalize_register_hotkey：滑鼠碼 32769–32779 不送
    RegisterHotKey（MENU 209 滑鼠熱鍵非鍵盤 VK）。
54. mod 只留 MOD_ALT|CONTROL|SHIFT=1|2|4。
55. 字串/浮點 vk/mod 寬容轉換、bool 不冒充。
56. HotkeyListener.register 非法 id 不崩潰。
57. HotkeyListener.register 非法 vk 移除同 id 舊註冊不殘留。
58. HotkeyListener.register 越界 vk（255+/負數）不註冊。

### D 小精靈 qm_runner.py（12項）
59. 滑鼠熱鍵改走 HotkeyModeListener 增強模式（鍵盤
    RegisterHotKey+滑鼠輪詢），原跳過並叫使用者用視窗按鈕
    （範例 BeginHotkey=32771 左鍵雙擊、StopHotkey=32771）。
60. _register_hotkeys 各熱鍵正規化，單一非法值不使整組註冊失敗。
61. 新增 dedupe_hotkey_specs：同鍵多動作保留中止>暫停>啟動
    （RegisterHotKey 只成功一個、輪詢全觸發，原行為不一致）。
62. 重複熱鍵捨棄時輸出提示哪個未註冊。
63. stop_hotkey_for 製作設定滑鼠碼保留+mod 遮罩。
64. stop_hotkey_for 腳本 StopHotkey=0/非法退 F12（STRING 62032
    沒有指定中止熱鍵、DIALOG 352 預設 F12）。
65. stop_hotkey_for '123.0' 浮點字串可解析。
66. hotkey_action 字串數字 id 可辨識。
67. hotkey_action bool 不冒充 id=1。
68. load_elf_config 中止熱鍵正規化（滑鼠碼保留）。
69. load_elf_config 整數鍵認浮點字串（'123.0' 原退預設）。
70. _register_hotkeys 缺 Begin/Stop 鍵套範例預設 121/123、
    Pause 缺鍵為 0（範例值分布證據）。

### E 主視窗/設定 按鍵精靈9.py（24項）
71. 設定熱鍵頁全局熱鍵改 STRING 62013 五功能原文列：中止全部
    腳本運行（DIALOG 238 熱鍵功能/熱鍵設定欄；原只有全部停止/
    全部中止兩列且語意重複）。
72. 新增「全部腳本有效」熱鍵列（STRING 62013）。
73. 新增「全部腳本無效」熱鍵列（STRING 62013）。
74. 新增「單步調試熱鍵」列，值存 [SysHokey] StepIn 供編輯器
    （DIALOG 182 單步[ScrollLock]、ini 145/0；原不可編輯）。
75. 新增「步過調試熱鍵」列，值存 [SysHokey] StepOver
    （DIALOG 182 步過、ini 145/4；原不可編輯）。
76. 五功能預設值重置（DIALOG 237 預設值：F12/未設定/未設定/
    ScrollLock/Mod=4）。
77. 五功能保存一併寫入 settings/qmacro.ini（單步/步過經
    _save_qmacro_ini 寫 [SysHokey]）。
78. 中止全部熱鍵可清除為 0（原強制回 F12 無法取消；推定）。
79. 全部有效熱鍵註冊接線 set_all_enable(True)。
80. 全部無效熱鍵註冊接線 set_all_enable(False)。
81. set_all_enable 後重新註冊熱鍵（原全部有效/無效後熱鍵
    不即時生效/失效）。
82. _register_hotkeys Enable 變體 ''/false/FALSE/no/off 皆無效
    （原只認 '0'/'False'，Enable=false 仍註冊）。
83. 同腳本啟動/暫停/中止同鍵只註冊優先序最高者（中止>暫停>
    啟動，免按一次又啟動又中止）。
84. 全局中止 EndHotkey=0 不註冊（原註冊 vk=0）。
85. 熱鍵模式設定夾限 0–4（DIALOG 238 五式，越界原傳入監聽器）。
86. _load_settings 逐鍵容錯（單一壞值原使後續設定全不載入）。
87. _load_settings 整數認浮點字串。
88. _load_settings 六組熱鍵設定正規化（stop/all_stop/step_in/
    step_over/enable_all/disable_all）。
89. enable_all/disable_all 設定預設 0 未設定（原版預設無證據
    不編造）。
90. 屬性面板熱鍵正規化顯示（非法值空白不崩潰、mod 遮罩；
    STRING 61991/61992/62007/61994 欄位）。
91. 屬性面板保存熱鍵正規化寫回 .Q 與 all_stop 設定。
92. 腳本列表啟動/中止熱鍵顯示正規化（BeginHotkey=abc 原崩潰
    整表刷新）。
93. 運行狀態列中止/全部中止熱鍵顯示正規化。
94. 製作小精靈優先用對話框回傳 stop_hotkey/mod（含滑鼠碼），
    原只解析文字最後一段、修飾鍵全遺失（DIALOG 352）。

### F 設計器/幫助/引擎（18項）
95. qm_designer Hotkey 控件 Esc 清除為「無」（推定同
    HotkeyCapture ✕；原寫入字串 Escape）。
96. qm_designer Backspace/Delete 無修飾鍵清除（推定同上）。
97. qm_designer Alt 認 Windows state 0x20000（原只認 0x8，
    Windows 上 Alt 組合遺失）。
98. qm_designer keysym 正規化 Return→Enter、Prior→PageUp、
    Next→PageDown、space→Space 等。
99. qm_designer 小鍵盤 KP_1→Num1、KP_Multiply→Num* 等顯示名。
100. qm_designer 標點 keysym→字元（semicolon→; 等）。
101. qm_designer 單字母大寫顯示（a→A，與 hotkey_name 一致）。
102. qm_designer Super/Meta 修飾鍵本身等待主鍵不寫入。
103. qm_designer format_captured_hotkey 純函數抽出可測
     （DIALOG 148 msctls_hotkey32 按鍵組合）。
104. qm_help HotkeyMode ini 值夾限 0–4（DIALOG 238 五式）。
105. qm_help ProcessPriority 夾限 0–5（DIALOG 238 最低..最高）。
106. qm_help HotkeyBeep 正規化 0/1（DIALOG 238 發音提示勾選）。
107. qm_help tk_filetypes 非數字 id 回空清單不崩潰。
108. qm_engine KeyPress 0/滑鼠熱鍵碼明確報錯（原原樣送
     backend 模擬未知按鍵；MENU 209 滑鼠碼非鍵盤 VK）。
109. qm_engine KeyDown/KeyUp 同上驗證（共用 _make_key_command）。
110. qm_engine WaitKey/WaitClick 等待執行緒例外傳遞為 QMError
     （原被吞掉回 Empty；STRING 61963/61965 等待按鍵）。
111. 新建腳本對話框熱鍵文字 'Ctrl+F10' 正確寫入 BeginHotkey+
     Mod（原 parse_key 失敗忽略；主視窗）。
112. 設定頁註明全部中止熱鍵（屬性面板 STRING 61993）目前值，
     與五功能中止全部區分不混淆。

### 未驗證/推定彙總
- Windows 真機未驗證：RegisterHotKey/輪詢/hook 實際觸發、
  滑鼠雙擊/滾輪熱鍵、全部有效/無效熱鍵皆 Linux/Xvfb 邏輯驗證。
- 推定項：31（SysHotkey fallback）、78（中止全部可清除）、
  89（有效/無效預設未設定）、95、96（設計器清除鍵）。
- 修飾鍵位元衝突見本章首段，待真機確認，未翻轉慣例。
- 本清單改動檔案：qm_script.py、qm_tools.py（顯示/監聽器，
  未動 HotkeyCapture 擷取核心）、qm_win32.py、qm_runner.py、
  按鍵精靈9.py、qm_designer.py、qm_help.py、qm_engine.py、
  README.md；新增測試 evidence/test_list9.py。版號不動。

## 反編譯修正清單10（Step16，共142項）

證據：`evidence/original/QuickMacroPortable/doc/command.xml`
（333 節點，標準VBS命令函數分類與 insertinfo）、
`doc/command.ini`（122 節格式/解釋）、`doc/syntax.xml`
（142 關鍵字）、`plugin/*.ini`（17 插件繁體右值簽名與
$n 說明模板，經 qm_plugins.PLUGIN_UI 核對）、66 支原版
QMScript 範例實際寫法、`evidence/decompile/main_dialogs.txt`
STRING 108（普通視圖模板全表）/61933（找色找圖參數說明）。
不重複清單1–9（已 grep 核對）；每項皆實際改程式碼，
無證據者只標推定不改執行行為。未改 qm_editor.py
（左欄插入按鈕由另一工作者負責）、版號不動。
測試：`evidence/test_list10.py` PASS 160 / FAIL 0
（含 66 範例 2643 行全翻譯無未譯/無 $ 殘留、全部插入
模板逐行翻譯無副程式誤譯）；迴歸 test_list7 PASS 160、
test_list8 PASS 55、test_list9 PASS 88。Windows 真機未驗證。

### A 標準 VBS 函數普通檢視標籤 qm_translate.py（88項）
原裸呼叫一律誤譯「調用副程式 Abs（數值）」等、賦值右側
只譯「設定變數 x = Len(s)」。證據：command.xml
「標準VBS命令>函數」六分類節點與 insertinfo 參數名；
中文標籤依 VBScript 標準語意，原版普通視圖實際用語
無直接證據（STRING 108 無此表），屬【推定】顯示用語，
不改執行行為。裸呼叫/Call/賦值右側/Set 右側皆套用，
複合運算式（如 Abs(-1)+Abs(2)）不誤套單一函數標籤。
1. 數學函數 14：Abs 求絕對值、Atn 求反正切值、Cos 求餘弦值、
   Exp 求 e 的次方值、Fix 取整數部分、Int 取不大於數值的
   最大整數、Log 求自然對數、Oct 轉八進制字串、Sgn 取正負號、
   Sin 求正弦值、Rnd 取隨機數、Round 四捨五入、Sqr 求平方根、
   Tan 求正切值。
2. 字符串函數 20：Asc 取字元代碼、Chr 依代碼取字元、
   Hex 轉十六進制字串、InStr 查找子字串位置、
   InStrRev 從尾查找子字串位置、Join 連接陣列為字串、
   LCase 轉小寫、Left 取左側字元、Len 取字串長度、
   LTrim 去除左側空白、Mid 取中間子字串、Replace 替換子字串、
   Right 取右側字元、RTrim 去除右側空白、Space 產生空白字串、
   StrComp 比較字串、StrReverse 反轉字串、
   String 產生重複字元字串、Trim 去除兩端空白、UCase 轉大寫。
3. Byte 版字符串函數 7【推定】：LenB/LeftB/RightB/MidB/
   InStrB/AscB/ChrB（command.xml 無節點，依 VBS 標準函數
   與清單7 引擎實作補標）。
4. 數組函數 5：Array 建立陣列、Filter 篩選陣列元素、
   LBound 取陣列最小下標、Split 分割字串為陣列、
   UBound 取陣列最大下標（command.ini [UBound]）。
5. 類型轉換函數 10：CBool/CByte/CCur/CDate/CDbl/CInt/CLng/
   CSng/CStr 轉型標籤、RGB 合成 RGB 顏色值。
6. 時間日期函數 16：DateAdd/DateDiff/DatePart/DateSerial/
   DateValue/Day/Hour/Minute/Month/MonthName/Second/
   TimeSerial/TimeValue/Weekday/WeekdayName/Year
   （Date/Now/Time 原已另譯，不重複計）。
7. 其他函數 16：CreateObject 建立物件、FormatCurrency/
   FormatDateTime/FormatNumber/FormatPercent 格式化、
   GetObject 取得物件、InputBox 彈出輸入框（裸呼叫原誤譯
   調用副程式）、IsArray/IsDate/IsEmpty/IsNull/IsNumeric/
   IsObject 判斷標籤、LoadPicture 載入圖片、
   TypeName 取型別名稱、VarType 取型別代碼
   （MsgBox/Eval/ScriptEngine 系列原已另譯，不重複計；
   Eval 標籤修正另計 B17）。

### B 普通檢視誤譯修正 qm_translate.py（34項）
8. _split_args 空參數保留位置（MsgBox "x",,"標題" 省略樣式
   原濾掉空字串、後續參數前移；command.ini [MsgBox] 三參數）。
9. 插件模板空參數顯示（未填）（Plugin.File.WriteINI
   ("a",,"c","d") 原 $n 代入錯位，File.ini 模板）。
10. 插件模板參數不足不再留 $3/$4 字面值，顯示（未填）
    【推定顯示用語】。
11. Web.GoBack 別名普通檢視用 Web.ini Back 模板
    （Web.dll 靜態字串別名，Step15C 證據、對映【推定】）。
12. Web.GoForward 別名同上（Forward 模板）。
13. Web.NewTab 別名同上（TabNew 模板）。
14. Web.GotoTab 別名同上（TabGoto 模板）。
15. Web.CloseTab 別名同上（TabClose 模板）。
16. Sys.GetPath 別名用 Sys.ini GetDir 模板
    （dispatch 接受別名，【推定】）。
17. 冒號多語句逐句翻譯（範例 一鍵獲得當前系統時間.Q
    Y=Year(Date):Mon=Month(Date):…、全面測試.Q
    X=Clng(...): Y=Clng(...) 原整行當單一賦值誤譯；
    字串內冒號、DropList{} 冒號、#日期# 不拆，
    If/ElseIf 單行條件不拆以免猜歸屬）。
18. 單行 If…Then…Else… 分譯（原 Else 後半吞進 Then 語句
    參數；內層 If 時 Else 歸內層不拆、字串內 Else 不拆；
    command.ini [If]/[Else]）。
19. Loop Until 語意修正：原「直到 x 時繼續」相反，
    改「直到 x 為真才結束」（command.ini [Loop]/[Until]）。
20. Do Until 語意明示「直到 x 為真才結束」（原「循環：直到 x」）。
21. Do While 語意明示「當 x 為真時繼續」（command.ini [Do]）。
22. Loop While 語意明示「當 x 為真時繼續」。
23. ExecuteGlobal 不再被 Execute 前綴誤切
    （原譯「執行程式碼 Global "x=1"」），改「執行全域程式碼」。
24. Eval 標籤改「求運算式值」（command.xml Eval 函數，
    原與 Execute 同譯「執行程式碼」）。
25. Call 物件.方法 不再誤譯「調用插件命令」
    （範例 獲取窗口信息.Q Call TiShiObj.Popup(...) 為 COM
    物件；STRING 108「調用插件命令」僅 Plugin.插件名.函數，
    command.ini [Plugin]），改「調用物件方法」。
26. Sub 參數列表顯示（原 Sub Foo(a,b) 只譯「副程式 Foo」；
    command.ini [Sub]）。
27. Function 參數列表顯示（command.ini [Function]）。
28. Property Get/Let/Set 參數列表顯示（原丟棄）。
29. On Error Resume Next 譯「發生錯誤時繼續下一句」
    （原只譯英文原文；VBS 標準語意）。
30. On Error GoTo 0 譯「關閉錯誤處理」。
31. On Error GoTo 標記 譯「發生錯誤時跳轉到標記 …」。
32. Private Dim 譯「定義私有變數」（原「定義私有變數 Dim x」，
    Dim 被當變數名；syntax.xml Private/Dim 關鍵字）。
33. Public Dim 譯「定義公開變數」。
34. Private Const 譯「定義私有常數」（原「定義私有變數 Const …」）。
35. Public Const 譯「定義公開常數」。
36. FindColorEx 普通檢視顯示查找方式/相似度（原丟棄；
    command.ini [FindColorEx]、STRING 61933 查找方式
    0左上往右下/1從中心/2右下往左上）。
37. FindPic 顯示相似度（原丟棄；command.ini [FindPic]）。
38. FindPicEx 改譯「找含透明色的圖」並顯示相似度/透明色
    （原與 FindPic 同譯且丟棄；STRING 61933 含透明色、
    空串不使用透明色）。
39. MouseWheel 顯示滾動方向（正向上/負向下；
    command.ini [MouseWheel]、STRING 108「滑鼠滾輪滾動」）。
40. SetSimMode 顯示模式名（0普通/1硬件/2超級；
    command.ini [SetSimMode]、STRING 108「設置模擬方式 」）。
41. GetCursorShape(0) 裸呼叫譯「取得滑鼠形狀（方式 0）」
    （原誤譯調用副程式；command.ini [GetCursorShape]、
    STRING 61933 保留參數目前請用0）。

### C 普通視圖雙擊參數編輯 qm_translate.py（3項）
42. 冒號多語句行 parse_editable 回 None（原 Delay 100 :
    LeftClick 1 把後半當延時欄位值，改值破壞第二語句；
    回 None 讓編輯器跳原始檔案，同其他不支援行）。
43. For Each 表單支援（變數/集合兩欄位往返；
    syntax.xml Each/In 關鍵字、VBS For Each 語法）。
44. MsgBox 表單分內容/樣式/標題三欄（原單欄塞全部參數；
    command.ini [MsgBox] {文字},{樣式},{標題}，
    空樣式保留逗號位置、尾端空白欄省略）。

### D 插入模板 qm_commands.py（17項）
45. FindPicEx 返回變數名 intX/intY 改 返回x坐標/返回y坐標
    （與 FindColor/FindPic 一致；command.ini [FindPic]
    返回x坐標、STRING 61933 輸出找到的x/y坐標）。
46. 「Function 語句」節點補插入範本（command.xml 此節點
    無 insertinfo、原 insert 為空雙擊插入不到文字；
    command.ini [Function] 格式，範本照 command.xml
    控制命令「Function 函數」insertinfo 原文）。
47. Color.FindMutiColor 區域參數名展開為屏幕左上角X坐標等
    （原縮寫左/上/右/下；Color.ini 簽名）。
48. Color.FindShape 同上（Color.ini）。
49. Color.FindMutiColorEx 同上（Color.ini）。
50. ColorEx.PrintScreen 同上（ColorEx.ini）。
51. ColorEx.FindColor 展開為左上角X坐標等（ColorEx.ini）。
52. ColorEx.FindMultiColor 展開為屏幕左上角X坐標等（ColorEx.ini）。
53. ColorEx.FindShape 同上（ColorEx.ini）。
54. ColorEx.FindPic 同上（ColorEx.ini）。
55. Bkgnd.FindColor 展開為左上角X坐標等（Bkgnd.ini）。
56. Bkgnd.FindColorEx 同上且相似度改顏色相似度（Bkgnd.ini）。
57. Bkgnd.FindCenterColor 右下展開為區域右下角X/Y坐標
    （Bkgnd.ini 簽名原文）。
58. BkgndColor.FindColor 展開為左邊界/上邊界/右邊界/下邊界
    （BkgndColor.ini）。
59. BkgndColor.FindCenterColor 同上（BkgndColor.ini）。
60. BkgndColor.FindColorEx 同上（BkgndColor.ini）。
61. Pic.PrintScreen 展開為屏幕左上角X坐標等（Pic.ini）。

（A88+B34+C3+D17=142；A 內 1–7 為分類小計，
逐函數計項與清單8 逐函數計法一致。）

### 未驗證/推定彙總
- Windows 真機未驗證：普通視圖實際顯示、插入後執行
  皆 Linux 邏輯驗證（66 範例全行翻譯 + 模板逐行翻譯）。
- 推定項：A 全部中文標籤用語（原版普通視圖無此表證據）、
  A3 Byte 版 7 函數、B10（未填）顯示用語、B11–B16 別名
  對映（Web.dll 字串/dispatch 接受為證據、ini 正名對映
  為推定）。推定項皆只改顯示文字，不改執行行為。
- 無證據未改：command.xml 方法/屬性/運算符/對像/常數分類
  與 GroupBox/Container/ProgressBar/BrowseBox 節點
  insertinfo 原為空，維持空插入不編造模板；
  插件模板預設值（Top 0、Vol 50、Beep 523,200 等
  清單4/Step14 已定）本輪核對範例/ini 無新證據，未動。
- 本清單改動檔案：qm_translate.py、qm_commands.py、
  README.md；新增測試 evidence/test_list10.py。
  未改 qm_editor.py，版號不動，未打包、未動 GitHub。

## 反編譯修正清單11（Step16，共119項）

證據：`evidence/original/QuickMacroPortable/doc/command.xml`
（標準VBS命令節點 desc/insertinfo/helpfile）、`plugin/*.ini`
（Color/File/Sys/Console/Window/Net/Media 繁體右值簽名與
$模板）、`evidence/decompile/main_dialogs.txt`（MENU 159、
DIALOG 352）。不重複清單1–10（已 grep 核對）；每項皆實際
改程式碼，推定明標。未改 qm_editor.py（UI 對齊另一組施工
中）、未改 qm_translate.py（同組施工中）、版號不動、未打包、
未動 GitHub。測試：`evidence/test_list11.py` PASS 219 /
FAIL 0；迴歸 test_list7 PASS 160、test_list8 PASS 55、
test_list9 PASS 88、test_list10 PASS 160；
Xvfb test_insert_buttons/test_picker_insert ALL PASS。
Windows 真機未驗證（Linux/Xvfb 邏輯驗證）。

### A 編輯器幫助：標準 VBS 說明 qm_help.py（100項）

原 `get_help()` 對 command.xml「標準VBS命令」函數/語句/
對像與「事件子程序」節點一律回空字串，編輯器全部命令底部
幫助只剩分類名、無格式/說明。新增 `VBS_HELP` 100 項並接線
`get_help`/`all_commands`（Replace/UBound/MsgBox 原已有
HELP，不重複計）。格式照各節點 insertinfo 參數名（如 Abs
函數 insertinfo="Abs(數值)" helpfile=vbs.vsfctAbs，測試逐項
核對格式與 COMMAND_TREE insert 一致）；中文說明依 VBScript
標準語意，原版 VBS 幫助為外部 HTML、證據包內無全文，
屬【推定】用語，不改執行行為。

1. 數學函數 14：Abs/Atn/Cos/Exp/Fix/Int/Log/Oct/Sgn/Sin/
   Rnd/Round/Sqr/Tan（command.xml 數學函數節點）。
2. 字符串函數 19：Asc/Chr/Hex/InStr/InStrRev/Join/LCase/
   Left/Len/LTrim/Mid/Right/RTrim/Space/StrComp/StrReverse/
   String/Trim/UCase（字符串函數節點；Replace 原已有）。
3. 數組函數 4：Array/Filter/LBound/Split（數組函數節點；
   UBound 原已有）。
4. 類型轉換函數 10：CBool/CByte/CCur/CDate/CDbl/CInt/CLng/
   CSng/CStr/RGB（類型轉換函數節點）。
5. 時間日期函數 19：Date/DateAdd/DateDiff/DatePart/
   DateSerial/DateValue/Day/Hour/Minute/Month/MonthName/Now/
   Second/Time/TimeSerial/TimeValue/Weekday/WeekdayName/Year
   （時間日期函數節點；Date/Now/Time insertinfo 為裸寫）。
6. 其他函數 21：CreateObject/Eval/FormatCurrency/
   FormatDateTime/FormatNumber/FormatPercent/GetObject/
   InputBox/IsArray/IsDate/IsEmpty/IsNull/IsNumeric/IsObject/
   LoadPicture/ScriptEngine/ScriptEngineBuildVersion/
   ScriptEngineMajorVersion/ScriptEngineMinorVersion/TypeName/
   VarType（其他函數節點；MsgBox 原已有，InputBox 格式照
   清單10 賦值模板）。
7. 語句 3：Const/Erase/Set（語句節點，helpfile vbs.vsstm*）。
8. 對像 7：Dictionary/Drive/Err/File/FileSystemObject/
   Folder/TextStream（對像節點，helpfile vbs.vsobj*；說明含
   建立方式與常用方法/屬性，依 VBS 標準物件語意【推定用語】）。
9. 事件子程序 3：OnScriptLoad/OnScriptExit/OnThreadExit
   （事件子程序節點，helpfile qm.OnScriptLoad 等）。

（A 逐函數計 87＋13＝100，與清單8/10 逐函數計法一致；
清單10 為普通檢視標籤，本項為幫助查詢，資料與接線不同。）

### B 插件命令面板 UI qm_plugins.py（16項）

1. Color.ColorToRGB 簽名照 Color.ini「把顏色RGB值轉化為
   紅綠藍份量(16進制顏色)[R<10進制>,…]」（原把 ,R,G,B 塞進
   括號與 ini 不符）；插入參數另行補回 16進制顏色,R,G,B，
   插入格式不變。
2. Color.ColorToHSL 同上（Color.ini，插入補回 H,S,L）。
3. File.ExistFile 簽名照 File.ini「判斷文件是否存在」
   （原自加 (目標文件)[真假]）；回傳另行明示，插入仍為
   返回值=Plugin.File.ExistFile(目標文件)。
4. Sys.GetScDep 簽名照 Sys.ini「獲得屏幕色深度(顏色質量)」
   （原改寫為 [顏色質量]）；括號內為回傳說明，插入改無參數
   返回值=Plugin.Sys.GetScDep() 並明示回傳。
5. Sys.SetSc 簽名照 Sys.ini「設置屏幕(分辨率/色深)」
   （原改寫參數名）；插入參數照 ini 模板 $1*$2 像素、$3 位
   補回寬,高,色深。
6. Sys.SetCLB 簽名照 Sys.ini「設置剪切板內容」
   （原自加 (文字)）；插入參數文字另行標明不變。
7. Sys.GetDir 簽名照 Sys.ini「得到路徑[系統System32/
   Windows/臨時Temp/當前路徑]」（原自加 (模式) 括號）；
   插入參數模式另行標明不變。
8. Console.WriteLine 簽名照 Console.ini「寫入一行字符串」
   （原自加 (字符串)）；插入參數另行標明不變。
9. Media.Beep 面板插入預設 523,200（原照 Media.ini 簽名
   參數名音頻頻率,時間插入，未定義變量；照命令樹模板
   Call Plugin.Media.Beep(523,200)，清單4/Step14 已定預設）。
10. Media.Vol 面板插入預設 50（原音量值占位；照命令樹
    模板 Call Plugin.Media.Vol(50)）。
11. Color.GetPixelColor 面板插入模式預設 0（原模式占位；
    Color.ini 模式參數、命令樹模板同為 0）。
12. Window.GetClass 回傳解析：Window.ini「得到窗口類名
    (窗口句柄) [類名]」回傳 [] 前有空格，原解析不到回傳、
    面板插入誤用 Call 丟棄類名；現 返回值= 形式。
13. Window.IsWindow 同上（Window.ini [不存在0,存在1]）。
14. Window.GetExePath 同上（Window.ini [程序路徑]）。
15. Net.IsOnline 解析：Net.ini「判斷網絡是否斷開[斷線返回
    (False),否則返回(True)]」回傳 [] 含括號，原把 False 當
    參數插入 Call Plugin.Net.IsOnline(False)；現無參數
    返回值=Plugin.Net.IsOnline()。
16. Color.CountColor 參數全形逗號正規化：Color.ini 簽名
    「區域搜索顏色數量(左，上，右，下，…)」原插入照抄全形
    逗號成非法語法；現半形逗號（測試核對全部 182 方法
    插入無全形逗號）。

### C 插入模板/UI 文字（3項）

1. qm_commands.py Array 模板去省略號：原照 command.xml
   insertinfo「Array(值1,值2,值3...)」照插，省略號非合法
   語法、雙擊插入後語法檢查報錯；改 Array(值1,值2,值3)
   （... 為可續加值之省略記號）。
2. qm_tools.py 小精靈腳本清單標籤照 DIALOG 352 原文
   「下面是需要製作為小精靈的腳本檔案」（原誤寫「製作作為」）。
3. qm_help.py WQM 錄製選項照 MENU 159 原文「記錄滑鼠移動
   軌跡」（原「記錄滑鼠軌跡」，與記錄鍵盤操作/記錄滑鼠
   點擊同組）。

### 未驗證/推定彙總

- Windows 真機未驗證：編輯器幫助窗格實際顯示、插件面板
  插入後執行皆 Linux/Xvfb 邏輯驗證。
- 推定項：A 全部中文說明用語（command.xml 僅節點/
  insertinfo/helpfile，VBS 幫助全文為外部 HTML 不在證據
  包內，說明依 VBScript 標準語意撰寫）；B9–B11 預設值
  沿用命令樹既定模板（清單4/Step14），非本輪新證據。
- 無證據未改：command.xml 方法/屬性/運算符/常數分類節點
  說明（方法名與插件/物件方法同名易混，待逐節點核對）；
  PLUGIN_UI 其餘簽名與 ini 差異（File.SetAttrib 讀/寫/顯示/
  隱藏、Web.HtmlInput 值參數等）核對後為 ini 模板 $n 或
  附加行支持的參數展開，維持不改。
- 本清單改動檔案：qm_help.py、qm_plugins.py、qm_commands.py、
  qm_tools.py、README.md；新增測試 evidence/test_list11.py。
  未改 qm_editor.py/qm_translate.py，版號不動，未打包、
  未動 GitHub。

## 反編譯修正清單12（Step16，共139項）

證據：`evidence/original/QuickMacroPortable/doc/command.xml`
（標準VBS命令方法/屬性/運算符/常數節點 desc/helpfile、
界面事件節點 insertinfo）、`doc/whatsnew.txt`（9.50 控件
新增）、`evidence/decompile/main_dialogs.txt`（核對無新增
對話框文字缺口）。不重複清單1–11（已 grep 核對：清單11
明列「command.xml 方法/屬性/運算符/常數分類節點說明待逐
節點核對」為本輪主攻；README 無既有方法/屬性幫助項）；
每項皆實際改程式碼，推定明標。本清單未改 qm_editor.py/
qm_translate.py（編輯器行號對齊另見下），版號
不動，未打包、未動 GitHub。測試：`evidence/test_list12.py`
PASS 415 / FAIL 0；迴歸 test_list7 PASS 160、test_list8
PASS 55、test_list9 PASS 88、test_list10 PASS 160、
test_list11 PASS 219（其中 InputBox/VarType/Drive 三項
斷言因本輪說明附加更新為「原說明在前+附加」，原說明完整
保留）。Windows 真機未驗證（Linux 邏輯驗證）。

### A 標準 VBS 方法說明 qm_help.py（47項）

原 `get_help()` 對 command.xml「方法」47 節點（helpfile
vbs.vsmth*，無 insertinfo）一律回空字串，編輯器命令樹點選
只剩分類名；其中 CopyFile/CreateFolder/DeleteFile/
DeleteFolder/Move/MoveFile 六名更誤回同名插件方法說明
（語境錯誤）。新增 `VBS_METHOD_HELP` 47 項並接線
`get_help`/`all_commands`：撞名六項不覆蓋插件說明，附加
於其後雙語境並列；Close/ReadLine/WriteLine 原因多插件
同名無裸名說明，現回 TextStream 說明。格式含所屬物件與
參數；中文說明依 VBScript 標準語意，原版 VBS 幫助為外部
HTML、證據包內無全文，屬【推定】用語，不改執行行為
（F 類引擎修正除外）。

1. Dictionary 6：Add/Exists/Items/Keys/Remove/RemoveAll。
2. FileSystemObject 24：BuildPath/CopyFile/CopyFolder/
   CreateFolder/CreateTextFile/DeleteFile/DeleteFolder/
   DriveExists/FileExists/FolderExists/GetAbsolutePathName/
   GetBaseName/GetDrive/GetDriveName/GetExtensionName/
   GetFile/GetFileName/GetFolder/GetParentFolderName/
   GetSpecialFolder/GetTempName/MoveFile/MoveFolder/
   OpenTextFile。
3. TextStream 9：Close/Read/ReadAll/ReadLine/Skip/
   SkipLine/Write/WriteBlankLines/WriteLine。
4. File/Folder 4：Copy/Delete/Move/OpenAsTextStream。
5. Err 2：Clear/Raise。
6. Folders 集合 1：AddFolders（引擎行為見 F1）。
7. RegExp 1：Execute。

### B 標準 VBS 屬性說明 qm_help.py（39項）

原同 A：command.xml「屬性」39 節點（helpfile vbs.vspro*）
回空字串；Size 誤回 Window.Size 插件說明、Drive 只回
Drive 對像說明。新增 `VBS_PROPERTY_HELP` 39 項接線，
撞名附加不覆蓋。說明【推定】用語同 A；ShortName/
ShortPath 明標非 Windows 降級（與引擎既有降級一致）。

1. Drive 11：AvailableSpace/DriveLetter/DriveType/
   FileSystem/FreeSpace/IsReady/RootFolder/SerialNumber/
   ShareName/TotalSize/VolumeName。
2. File/Folder 12：Attributes/DateCreated/
   DateLastAccessed/DateLastModified/Drive/Name/
   ParentFolder/Path/ShortName/ShortPath/Size/Type。
3. TextStream 4：AtEndOfLine/AtEndOfStream/Column/Line。
4. Dictionary 3：CompareMode/Count/Item。
5. Err 5：Description/HelpContext/HelpFile/Number/Source。
6. FileSystemObject 1：Drives。
7. Folder 3：Files/IsRootFolder/SubFolders。

### C 標準 VBS 運算符說明 qm_help.py（17項）

原 command.xml「運算符」17 節點（helpfile vbs.vsopr*）回
空字串。新增 `VBS_OPERATOR_HELP` 17 項（鍵照樹節點首詞：
加法運算符/連接運算符/除法運算符/求冪運算符/整數除法
運算符/乘法運算符/求負運算符/減法運算符/運算符優先級
+ And/Eqv/Imp/Is/Mod/Not/Or/Xor），含格式、邏輯/位元
雙語意、And/Or 不短路、優先級全序。說明【推定】用語
同 A；引擎運算行為探測（Eqv/Imp/Xor/Is/Mod/\\/優先級）
與說明一致，無需改引擎。

### D 標準 VBS 常數說明 qm_help.py（13項）

原 command.xml「常數」13 分類節點（helpfile vbs.vscon*；
True/False 原已有 HELP 不重複計）回空字串，MsgBox/
VarType/DriveType 誤回函數/屬性說明。新增
`VBS_CONSTANT_HELP` 13 項：顏色/比較/日期和時間/日期
格式/DriveType/FileAttributes/文件輸入/輸出/其他/
MsgBox/SpecialFolder/字符串/Tristate/VarType，逐項列
常數名=值；數值與 qm_engine.CONSTANTS 逐項核對一致
（測試以正則抽查各分類代表值），非【推定】數值。
撞名附加不覆蓋同 A。

### E 界面事件控件說明 qm_help.py（17項）

原 command.xml「界面事件」Form+基本控件16 節點回空
字串（InputBox 誤回 VBS 函數說明）。新增 `QUI_HELP`
17 項：Form/Label/InputBox/Button/OptionBox/CheckBox/
GroupBox/PictureBox/ComboBox/TabControl/Container/
Timer/Slider/ProgressBar/ListBox/Hotkey/BrowseBox。
事件格式照各節點 insertinfo 首行（測試逐項核對）；
GroupBox/Container/ProgressBar/BrowseBox 原 insertinfo
為空，明標無事件範本不編造；Slider/ProgressBar/ListBox/
Hotkey/BrowseBox 標 9.50 新增（whatsnew.txt 證據）。
控件用途說明【推定】用語。

### F 引擎 FSO 集合/Drive 行為 qm_engine.py（6項）

探測 A/B 方法屬性實際執行發現（證據：command.xml 方法/
屬性節點 + VBScript FSO 標準語意）：

1. SubFolders.AddFolders：原報「物件沒有方法：AddFolders」
   （command.xml 明列此方法）；現建立子資料夾並返回
   Folder，已存在 Err 58（與 CreateFolder 一致）。
2. SubFolders.Add：原同上報錯；FSO Folders 集合標準
   方法名【推定別名】，同 AddFolders 行為。
3. Drive.TotalSize/FreeSpace/AvailableSpace：映射磁碟
   目錄未建時原洩漏 Python Errno 2（非 QMError、
   Err.Number 無法對映）；改以最近存在上層目錄查容量
   （映射磁碟本落在該檔案系統，降級明標）。
4. FSO.Drives（非 Windows）：原回 _DriveObj("/")，
   For Each 的 DriveLetter 為空、Path 為 "/"，與
   GetDrive("C:")/DriveExists 映射不一致；改回映射
   C 磁碟（Count 仍 1，降級明標）。
5. Drive.IsReady（非 Windows 映射磁碟）：原目錄未建回
   False，與 DriveExists 對任何代號回 True 矛盾、腳本
   先查 IsReady 永遠跳過；映射磁碟視為就緒（降級，
   與 DriveExists 既定作法一致）。
6. Drives.Item(代號)：原以 Name 比對、Drive 無 Name
   屬性直接報錯；現以 DriveLetter 比對（"C"/"c:" 皆可，
   集合 Item 名稱比對一併改不分大小寫【推定】）。

### 未驗證/推定彙總

- Windows 真機未驗證：編輯器幫助窗格實際顯示、FSO
  Drive/集合行為皆 Linux 邏輯驗證；Windows 上 Drives/
  IsReady/容量走真實磁碟路徑未實機確認。
- 推定項：A/B/C/E 全部中文說明用語（command.xml 僅
  節點/helpfile/insertinfo，VBS 幫助全文為外部 HTML
  不在證據包內，說明依 VBScript 標準語意撰寫）；F2
  Add 別名、F6 Item 不分大小寫；F3/F4/F5 非 Windows
  映射磁碟降級（明標於程式註解與本清單）。
- 無證據未改：command.xml「我的命令庫」Lib 53 葉節點
  說明（lib/*.qml 註解待逐檔核對，留待後續清單）；
  File.Type 回副檔名（原版回註冊類型說明、證據包無
  對映表，不編造）；DriveExists 非 Windows 對任何代號
  回 True（既定降級）；WHATSNEW 只顯示 9.51 段（既定
  決策，whatsnew.txt 全文 442 行未全載）。
- 本清單改動檔案：qm_help.py、qm_engine.py；新增測試
  evidence/test_list12.py；evidence/test_list11.py 三項
  斷言更新（說明附加）。未改 qm_editor.py/
  qm_translate.py/README.md，版號不動，未打包、
  未動 GitHub，專案未加無關檔案。

### 編輯器行號/對齊/字級/焦點（同輪，證據截圖量測）

證據：evidence/ui_ref/editor_lineno14_chang.png 等原版截圖
逐像素量測。普通檢視行號 1-7,9-14：中間空行8計入編號
但不佔顯示列，檔尾空行14佔列灰底、黑線在其上方；原始
檔案逐物理行1..14空行佔列。普通行號左緣對齊、原始行號
右緣對齊。像素字級普通-20/行號-15/原始粗體-18/行號-17，
gutter pitch 實測補齊，點行=灰底+黑線在該行上方+左三角+
插入該行之前，Up/Down逐列移動（邊界夾住為推定）。
相似度35項量測34/35=97.1%（Linux Xvfb，容差約±10%，
非像素相似度）；唯一未過普通pitch原版23.7 vs Linux 28
（無正黑體字體限制，Windows預期約24推定未驗證）。
改檔 qm_editor.py；測試 evidence/test_lineno_align.py 全PASS。

## 反編譯修正清單13（Step16，共206項）

證據：`lib/*.qml` 11 檔（Big5，Function/Sub 宣告、參數名、
檔內例子/註解與實作）、`evidence/original/QuickMacroPortable/
doc/command.xml` 常數 13 分類節點、`doc/syntax.xml` 142
Keyword 全表、`plugin/*.ini` 方法分組（qm_plugins.PLUGIN_UI
182 方法）。不重複清單1–12（已 grep 核對：清單11/12 為
VBS 函數/方法/屬性/運算符/常數「分類」/界面控件說明，
lib 命令庫函數、個別常數、syntax 關鍵字皆未覆蓋）；每項
皆實際改程式碼，推定明標。本清單只改 qm_help.py（未改
qm_editor.py，版號不動，未打包、未動 GitHub，專案未加
無關檔案）。測試：`evidence/test_list13.py` PASS 780 /
FAIL 0；迴歸 test_list7 PASS 160、test_list8 PASS 55、
test_list9 PASS 88、test_list10 PASS 160、test_list11
PASS 219、test_list12 PASS 415。Windows 真機未驗證
（Linux 邏輯驗證）。

### A lib 命令庫函數說明 qm_help.py（49項）

原 `get_help()` 對命令樹「我的命令庫」49 葉（11 庫）一律
回空字串，點選只剩分類名。新增 `LIB_HELP` 49 項並接線：
`Lib.庫.函數`、`庫.函數`、裸函數名（49 名全唯一）三種
查法一致，`all_commands()` 含 49 項；`Lib.不存在.函數`
回空字串不猜。格式照 qm_commands.BUILTIN_LIB_FUNCTIONS
插入形式（Function 賦值、Sub Call，參數名/順序照 qml
宣告）；解釋依 qml 例子與實作（如文件庫行數=0 的逐行
行為、算法.得到字符串中字母的數量只計小寫、網游前台
喊話/橢圓漸開線無限循環、網絡.發送郵件收件放 CC），
無例子者依函數名與實作敘述，屬【推定】用語。

1. API 6：查找窗口句柄/激活窗口並置前/設置窗口透明度/
   設置窗口鼠標穿透/取消窗口設置/運行程序。
2. 圖像 2：查找屏幕圖片數量/無限屏幕截圖。
3. 文件 7：讀取/刪除/替換/插入指定行文本內容、遍歷
   指定目錄下所有文件名/文件夾名、判斷文件夾是否存在。
4. 測試 5：移動/Yidong/連接/加法/彈出窗口。
5. 窗口 2：得到鼠標在窗口上位置/彈出對話框。
6. 算法 13：結構數組排序/提取字串符中所有數字/提取
   漢字拼音首字母/中文漢字轉拼音/隨機字符串/隨機
   數字串/隨機取姓名/得到字符串中字母的數量/十六進制
   轉十進制/乘法表生成器/洗牌/判斷是否在一條直線上/
   角度計算。
7. 系統 1：結束進程。網游 4：前台喊話/方形漸開線/
   圓形漸開線/橢圓漸開線。網絡 4：獲得網頁源文件/
   獲得外網IP地址/發送郵件/獲取網絡時間。鍵盤 3：
   鍵盤組合鍵/鍵盤按鍵組/KeyList。常用函數 2：兩點
   距離/等待顏色。

### B VBS 個別常數說明 qm_help.py（131項）

清單12 只補常數 13 分類說明，`get_help("vbRed")` 等個別
常數仍回空字串。新增 `CONST_HELP` 131 項（名稱/值/分類/
解釋），與 qm_engine.CONSTANTS 逐值核對同集（引擎 pi
無原版證據不列）；撞名者（Alias/System/Volume 等）附加
於既有說明後不覆蓋。值照引擎常數表（清單7/12 已查證
分類值），中文名依 VBScript 標準語意【推定】用語。

1. 字符串 10：vbCr/vbLf/vbCrLf/vbNewLine/vbTab/vbBack/
   vbFormFeed/vbVerticalTab/vbNullChar/vbNullString。
2. 其他 3：vbTrue/vbFalse/vbObjectError。
3. MsgBox 27：按鈕 6、圖示 4、預設鈕 4、強制回應 2、
   進階 4（HelpButton/SetForeground/Right/RtlReading）、
   返回值 7（vbOK…vbNo）。
4. 顏色 8、比較 3、日期和時間 24（星期 7+週規則 5+
   月份 12）、日期格式 5、VarType 17、Tristate 6
   （vb 前綴與無前綴）、文件輸入/輸出 3（ForReading/
   ForWriting/ForAppending）、FileAttributes 16（vb*
   7+裸名 9）、SpecialFolder 3、DriveType 6。

### C syntax 關鍵字/插件名說明 qm_help.py（26項）

doc/syntax.xml 142 Keyword 逐一查 `get_help()`，原 26 個
回空字串。新增 `KEYWORD_HELP` 26 項接線：語法 10
（Private/Public/Declare/As/Alias/With/To/Step/Each/In，
格式依 VBScript 語法與 API.qml Declare 實例【推定】
用語）＋插件名 16（Color/File/Sys/Window/Bkgnd/
BkgndColor/Msg/Media/Encrypt/Console/Pic/Net/Web/
Office/Memory/GetSysInfo，中文名與方法數依 plugin/*.ini
分組計數：Web 35、Window 31、File 24、Bkgnd 17、
Memory 15、Sys 12、Color 8、GetSysInfo 7、Console 5、
Msg/Media/Office/BkgndColor 各 4、Net 3、Encrypt 2、
Pic 1）；`get_help("Plugin.Color")` 只寫插件名回插件
說明（撞名如 Plugin.File 原 File 對像說明在前、插件
說明附加）。syntax.xml 無 ColorEx 關鍵字，未列入本類
（ColorEx 方法說明清單11 前已由 ini 產生覆蓋）。

### 未驗證/推定彙總

- A/C 中文解釋與 B 常數中文名為【推定】用語（原版幫助
  為外部 HTML/論壇連結，證據包內無全文）；函數簽名、
  參數、例子、常數值、插件方法數皆有 qml/ini/engine
  證據逐項核對。
- lib 函數執行行為未改、未逐一實跑（API/網游/網絡等
  需 Windows/網路）；本輪只補說明與查詢接線。
- Windows 真機未驗證（Linux 邏輯驗證）。


## 反編譯修正清單14（Step16，共300項）

版號不動。主視窗/抓抓/錄製48＋設計器/小精靈/神盾45＋引擎/插件/腳本136＋編輯器71＝300項，逐項證據出處、推定明標，不自己創造規則。按鈕逐顆盤點：主視窗/抓抓/錄製203顆、編輯器220顆、設計器/小精靈/神盾103顆，合計526顆全有反應（死鈕已修）。Linux逐介面實測操作、原版66範例mock實跑42 OK/9 ERR/15 TIMEOUT（設計逾時/降級分類）、九類自寫Q腳本全過。以下四節為逐項清單。

# 清單14a（主視窗／抓抓／錄製／設定頁）— 反編譯查證修改

範圍：只改 `按鍵精靈9.py`、`qm_tools.py`；版號不動（Step16）；未改 README、未打包、未動 GitHub。
證據：`evidence/decompile/main_dialogs.txt`（下稱 main）、`picker_dialogs.txt`（picker）、
`recorder_dialogs.txt`（recorder）、原版範例 `.Q`、`ui_ref/` 截圖。推定明標【推定】。
已先 grep README 清單1–13 避重複（屬性恢復鈕清單6第68項只做 hover tip，本輪做行為；
hotkey_action 清單12只改文字順序，本輪接線）。

## 修正清單（48 項）

### 主視窗（按鍵精靈9.py）
1. 屬性「恢復」改為恢復預設屬性（啟動 F10/暫停無/中止 F12/自動運行否/循環到按中止鍵為止/有效），不再只是重載檔案值默默丟棄未保存編輯。出處：main STRING 32830「恢復到預設的屬性」、範例「我的腳本1.Q」BeginHotkey=121/StopHotkey=123/Repeat Type=1。描述/檔案名/快查/註解不動【推定】。
2. 屬性就地編輯 Esc 取消不再被 FocusOut commit 寫回；編輯/勾選/熱鍵標記 dirty。出處：屬性樹格就地編輯（ui_ref 截圖）；取消語意【推定】。
3. 「保存所有腳本」只在屬性 dirty 時寫屬性面板，狀態明說是否含屬性（舊版每次重寫可能覆寫註解）。出處：MENU 348 保存所有腳本。
4. 刪除分類後分類樹選回根節點、刷新屬性面板、狀態回報（舊版選取空白與目前分類不一致、無回報，Xvfb 實測）。出處：main STRING 62002/62257 刪除分類確認文。
5. 新增分類擋 Windows 保留名（CON/PRN/AUX/NUL/COM1-9/LPT1-9）與尾隨點，給 STRING 62003 警告（舊版 Linux 建得出、Windows 建不出）。
6. 快速引導「全部打開」真的把最近修改清單逐支開進編輯器分頁（舊版只切頁像沒反應）。原版行為無證據，依連結文字【推定】。
7. 新建腳本名稱打「xxx.Q」不再變 xxx.Q.Q；保留名/尾隨點擋下。出處：DIALOG 136 新建腳本。
8. 導入多檔同名選「終止」中止整批（舊版只略過該檔繼續）。出處：DIALOG 192、main STRING 61927 終止/重試/忽略。
9. 複製腳本後狀態回報並選取複本（舊版無任何回報，實測）。出處：MENU 156/157 右鍵複製。
10. 暫停未選腳本給「您未選中腳本」回饋（舊版靜默，實測）。文案沿用既有提示【推定】。
11. 停止選中腳本不再 fallback 全部停止（舊版選中未運行腳本按停止會停掉其他運行中腳本）。全部停止有獨立選單項，語意【推定】。
12. 任務管理器「刷新」先取消待執行排程，800ms 迴圈不累積（實測點3次 after 數 4→7）。出處：main STRING 62265/62267 狀態文。
13. 任務管理器運行/停止/取消定時/暫停/繼續在選錯列型別時給狀態回饋（舊版 lambda 短路靜默）。出處：main STRING 62293/62281/62283/62256 按鈕原文。
14. 抓抓單例：已開置前（舊版每按開新窗，多窗互搶 bind_all Ctrl+Alt+1..0，關一窗解除另一窗綁定，實測開出2窗）【推定】。
15. 錄製單例：已開置前（舊版多開 hook/ScrollLock 互相干擾，實測開出2窗）【推定】。
16. 添加工具擋空白名（純空白舊版存成空名）與重名。出處：工具選單添加工具（MENU 工具）。
17. 刪除工具無選取給回饋不關窗（舊版靜默關閉）。
18. 外部工具路徑展開 $WindowsPath/$SystemPath（舊版原樣 Popen，Windows 上記事本/計算器/畫圖也開不起來，實測傳入字面路徑）；Linux 明說 Windows 工具無法開啟；空路徑回饋。出處：qmacro.ini ExternalProgramToolbar 預設路徑佔位符。
19. 設定頁自動保存間隔打非數字不再 TclError 例外卡窗，改警告（IntVar.get 拋 TclError 舊版未捕捉，實測欄位存在）。出處：DIALOG 237/238 設置。
20. 設定頁全局熱鍵五功能重複擋下，文案 picker STRING 62153「此熱鍵已被設置，請換其他熱鍵設置。」（主視窗同理【推定】；抓抓設置已有此檢查、主視窗沒有）。
21. 設定頁腳本/備份目錄填檔案路徑擋下（舊版套用後 refresh makedirs 拋 FileExistsError）；腳本目錄填空保留目前目錄（舊版存空字串本次不換、重啟變預設，前後不一致）。
22. Importer 增加資料夾 listdir 失敗給錯誤對話框（舊版 OSError 未捕捉例外）。出處：Importer DIALOG 130。
23. Importer 移除無選取給提示（舊版靜默）。
24. Importer 導入防重入（導入中按鈕 disabled、重複點擊不重跑）；查看日誌檔鈕導入完成前 disabled（舊版無 command 死鈕）。出處：Importer DIALOG 132/133。
25. 關於 fallback 過期文字 Step11→Step16（版號不動，只修與現版不一致的文字；主路徑 qm_help 不受影響）。出處：DIALOG 100 關於。

### 抓抓／錄製／小工具（qm_tools.py）
26. show_text_dialog 加 Esc/Enter 關閉與預設焦點（舊版只能滑鼠點確定，實測 Esc 無反應）。出處：DIALOG 100 確定鈕。
27. UiBridge.call_in_main 在主執行緒真的執行（舊版直接回 default 不執行，實測 ran=[]）。
28. HotkeyCapture 擷取中按 ✕ 先停擷取再清除（舊版清除後仍卡擷取綁定）。出處：MENU 209 熱鍵選單。
29. UserVar「恢復默認」後提示列回饋（舊版無任何反應提示）。出處：DIALOG 266 保存/恢復默認/退出。
30. 抓抓關閉還原主界面 topmost（開啟時依 DIALOG 377 覆寫父視窗置頂，舊版關閉不還原）。
31. 放大鏡偏移量打非整數還原原值+狀態回饋（舊版靜默變 0 寫回設定）。出處：picker DIALOG 285/296 偏移抓點。
32. 「按下抓點熱鍵時」下拉接線：只獲取顏色保留槽內坐標、只獲取坐標保留槽內顏色（舊版選了無效果，實測）。出處：picker STRING 62016 三項原文；保留方式【推定】。
33. 儲存點上限 10 點：滿了狀態提示不 append（舊版存到點13，清單/ini 只存10點，實測）；append 補第一空槽保序號對應熱鍵列。出處：picker DIALOG 285 十列、STRING 62133 第一點至第十點熱鍵。
34. 刪除/清空儲存點狀態回饋、無選取/空清單提示（舊版靜默）。出處：picker DIALOG 285 清空鈕。
35. 右鍵複製坐標/複製顏色用選取儲存點（舊版用目前滑鼠點，與插入 MoveTo 不一致）。
36. 複製空值守衛：句柄頁未獲取按複製不再複製空字串顯示已複製（實測已複製類名：空）。出處：picker DIALOG 292 句柄。
37. 顏色頁勾指定句柄但空白：警告不例外（舊版 int(0,0) TypeError 直接崩，Xvfb 實測 traceback）、不靜默退回螢幕取色。出處：picker DIALOG 293 顏色。
38. 顏色十進制/RGB/RGB十六進制欄位空值 FocusOut 不跳警告（舊版 Tab 經過空欄就警告）。出處：picker STRING 62155。
39. 找圖找色「生成/插入」先驗證再刷新代碼（舊版非法顏色 ZZZZZZ 也照抄進腳本，實測）；插入無編輯器回呼退回複製（舊版靜默）。出處：picker STRING 62136/62142/62143/62148/62149/62154/62155 驗證文、62132 複製提示。
40. 返回變數 X/Y 欄位 KeyRelease 即時刷新代碼預覽（舊版改完按生成抄舊變數名）。出處：picker DIALOG 376 找圖找色測試。
41. 圖像「保存到瀏覽」無圖先警告（舊版先跳另存、改了路徑才警告）。出處：picker STRING 62146/62157。
42. 圖像清除最後一點/清除/複製代碼無點無代碼給狀態回饋（舊版靜默，實測）。出處：picker DIALOG 289 圖像。
43. 圖像截屏勾指定句柄空白給友善警告（舊版 int(0,0) TypeError 原始訊息，實測「截屏失敗：int() can't convert...」）。
44. 滑鼠形狀後端不支援/無回傳給狀態且不清空既有特徵碼（舊版清成空白像沒反應）。出處：picker DIALOG 290 滑鼠形狀。
45. 錄製中清空：清事件但狀態保持錄製中（舊版狀態打回開始錄製、hook 還在錄，實測不一致）。出處：recorder DIALOG 167、STRING 61894-61901。
46. 錄製中複製/插入提示先停止（舊版提示開始錄製，與實際狀態矛盾，實測）；插入無編輯器回呼退回複製剪下板（舊版靜默，實測）。
47. 錄製停止時未放開的滑鼠/鍵盤 down 補輸出 LeftDown/KeyDown（舊版整個動作消失，實測）；側鍵註釋保留。出處：recorder STRING 61899/61900 錄製內容標記；補輸出方式【推定】。
48. 新建腳本對話框 Esc 取消/Enter 確定/左右切圖磚（舊版只能滑鼠，實測 Esc 無反應）；命令大全搜尋無結果清右側舊說明（舊版留上一條像有結果）。出處：DIALOG 363 搜索命令、STRING 62029。

## 按鈕盤點（逐顆模擬點擊）

方法：Xvfb 實例化主視窗/抓抓/錄製/設定/抓抓設置/Importer/UserVar/命令大全，
對話框/檔案選擇/瀏覽器/顏色選擇器 stub，modal 對話框自動關閉並記錄標題；
逐顆 invoke 全部 Button/Checkbutton/Radiobutton 與主選單 command 項，
記錄例外/狀態變化/開啟視窗/呼叫。共盤點 203 顆（測試輸出 BTN 列），
無未捕捉例外（Tk callback 例外另行收集斷言）。逐顆結果見
`test_list14a.py` 輸出；分類摘要：

- 主選單 43 項（文件/編輯/查看/工具/幫助）：逐項 invoke 皆有反應
  （開窗/狀態/對話框/瀏覽器 stub 呼叫）；「退出」跳過避免關閉測試程序，標 SKIP。
  查看類切頁、工具類開錄製/抓抓/任務管理器/日誌/命令大全/腳本庫/Importer/WQM，
  記事本/計算器/畫圖原傳字面 $WindowsPath 路徑（已修，見第18項）。
- 主視窗 32 顆：橫幅設置/反饋/▾選單、左欄圖磚、工具列運行/新建/修改/刪除/錄製/
  導入/發佈▾/神盾▾/學習中心、快速引導、分類新增/刪除/刷新、屬性保存/恢復（標籤格）、
  底部官方教程/命令大全/知識庫/腳本/成為作者/官網/論壇、登錄、不再顯示勾選。
  發佈/神盾/▾ 為彈出選單（invoke 後選單開啟，無狀態文字屬正常）；
  回到寫腳本為切頁。修復前無回饋者：複製（右鍵）、暫停未選、全部打開（見清單）。
- 設定頁 37 顆：常規/熱鍵/備份/格式/更新五分頁勾選/單選/瀏覽/路徑選擇/
  選擇顏色/設置字體/檢查更新/預設值/確定/取消，逐顆無例外；
  開機自動啟動、最小化到托盤在 Linux disabled（既有降級，非死鈕）。
  顏色選擇器為 modal，測試 stub（實測曾卡住盤點，屬測試環境非程式 bug）。
- 抓抓 64 顆：左欄放大鏡/找圖找色/顏色/圖像/鼠標/句柄圖磚、放大鏡頁
  （顯示放大鏡/置頂/關於/幫助/設置/暫停跟隨/查詢定位點/增強取色/偏移抓點/清空/
  複製MoveTo座標）、顏色頁（指定句柄/獲取）、圖像頁（截圖設置/抓多點/保存到/瀏覽/
  打開目錄/截屏/上一張/下一張 disabled/螢幕範圍/載入/網格/清除/複製/生成代碼/
  影像處理/畫圖工具/保存點陣圖/開啟找圖找色測試）、句柄頁（複製×6/隱藏/顯示/
  置前/取消置前/刷新/獲取/CTRL/ALT）、滑鼠頁（獲取目前形狀/生成腳本）、
  找圖找色測試（四模式/選擇區域/瀏覽/自動連續找/開始測試/生成/附件路徑）。
  修復前異常：顏色獲取空句柄 TypeError、截屏空句柄 TypeError、
  清除/複製無回饋、句柄複製空值、儲存點超10、hotkey_action 無效果。
- 抓抓設置：熱鍵擷取×4（每組擷取鈕+✕）、其他設置勾選、預設值/確定/取消，逐顆無例外；
  重複熱鍵已有 STRING 62153 檢查。
- 錄製 4 顆（●開始/■停止/工具▼/關閉）＋工具選單：開始/停止狀態與工具列文字
  依 STRING 61894-61901 變化；修復前錄製中清空/複製/插入語意錯誤（見第45/46項）。
  工具選單首項「設置...」為 disabled 標題項（recorder STRING 61902【推定】），非功能鈕。
- Importer 7 顆（增加腳本/增加資料夾/移除/全部移除/導入/取消/查看日誌檔）逐顆無例外；
  修復前移除無選取靜默、查看日誌死鈕、導入可重入。
- UserVar 4 顆（勾選/保存/恢復默認/退出）、命令大全搜索命令 1 顆，逐顆無例外。

## Linux 執行實測（Xvfb 1600x1000）

- 主視窗啟動 0.18s，1045x718，最小 920x600 下按鈕無裁切（bounds 檢查 0 顆在外）。
- 抓抓啟動 0.17s，796x590（req 812x632，含放大鏡/測試浮動窗）；六頁切換正常；
  放大鏡 _refresh ×30 共 0.063s，無卡頓。錄製 360x190 緊湊工具列，佈局完整。
- 異常實測並已修：顏色獲取/圖像截屏空句柄 TypeError、任務管理器刷新迴圈累積
  （after 4→7）、抓抓/錄製多開、儲存點 13 點、hotkey_action 無效果、
  刪除分類選取空白、複製/暫停無回饋、錄製中清空狀態不一致、
  未配對 down 動作消失、UiBridge call_in_main 不執行、文字/新建對話框 Esc 無反應。
- 打開目錄在無瀏覽器環境 xdg-open 失敗無回饋（環境問題，程式已呼叫 xdg-open；
  未改，列未驗證）。
- 截圖：screenshots_step16/audit16_list14a_main.png、_picker.png、
  _recorder.png、_settings.png（主視窗/抓抓顏色頁+放大鏡/錄製/設定）。

## 測試

`evidence/test_list14a.py`：Xvfb 自包含（無 DISPLAY 自動 xvfb-run），
暫存腳本目錄/設定、stub 對話框，不污染專案（斷言專案無 qmacro.ini/Import.log）。
PASS 66 / FAIL 0，連跑 3 次穩定；盤點 203 顆按鈕/選單項。
回歸：test_list13 PASS 780/0、test_hotkey_capture PASS 14/0、
test_picker_insert ALL PASS。test_insert_buttons 1 項 FAIL
（variant color 查找含透明色的圖形，編輯器範圍 qm_editor，非本輪檔案，未動）。

## 未驗證／降級

- Windows 真機未驗證：全域熱鍵、後臺句柄取色/截屏、滑鼠形狀特徵碼、
  外部工具佔位符展開、保留名擋下、托盤/開機自啟（Linux disabled 降級）。
- 原版 exe 未執行（Wine 32-bit 已知被擋，未重試）；行為證據來自反編譯
  STRING/DIALOG/MENU、範例 .Q、截圖量測；推定項已明標（第1/2/6/10/11/14/15/
  20/32/47 項等）。
- 找圖找色全螢幕同步掃描卡頓未改（需執行緒化，超出本輪安全範圍）；
  圖像拖曳全圖重繪未量測大圖；打開目錄 xdg-open 失敗回饋未改。
- 錄製 ScrollLock 全域觸發在 Linux 為視窗聚焦綁定（既有降級），未改。


## 反編譯修正清單14b（Step16，共45項）

證據：`evidence/decompile/main_dialogs.txt`（STRING/DIALOG/MENU）、
`evidence/original/QuickMacroPortable/doc/command.xml` 界面事件、
`ui_ref/designer_original_chang.png`；Linux Xvfb 逐介面啟動操作實測
（設計器/運行表單/小精靈運行/製作小精靈/新建腳本/神盾註冊窗/工作
管理員）記錄異常後修。不重複清單1–13（已 grep README 核對：清單6
設計器提示/選項頁、清單7/8/9 引擎與熱鍵、清單11/12/13 說明文字，
本清單為設計器控件屬性/事件、小精靈打包選項、運行狀態/日誌、
神盾選單文字與逐顆按鈕反應）。只改 qm_designer.py、qm_runner.py、
qm_shield.py，版號不動，未打包、未動 GitHub、未改 README。
測試：`evidence/test_list14b.py` PASS 211 / FAIL 0（含逐顆按鈕
模擬點擊 103 顆）；迴歸 test_list7 PASS 160、test_list8 PASS 55、
test_list9 PASS 88、test_list10 PASS 160、test_list11 PASS 219、
test_list12 PASS 415、test_list13 PASS 780。
截圖：`evidence/screenshots_step16/audit16_list14b_*.png`（8 張：
designer/setup_form/tab_pages/runner/work_manager/elf_maker/
new_script/shield_register）。
Windows 真機未驗證（Linux Xvfb 邏輯與版面驗證）。

### A 設計器控件屬性/事件 qm_designer.py（24項）

1. 輸入框文本對齊順序改 STRING 62360「0-左對齊/1-居中/2-右對齊」
   （屬性欄、運行表單 justify、畫布繪製三處原皆 1=右/2=居中）。
2. 瀏覽框瀏覽樣式改 STRING 62364「0-文件/1-資料夾」（原誤用
   STRING 62365 容器樣式「1-框架」）。
3. 選項列表佔位文字改 STRING 62272「(下拉顯示列表項)」半形括號。
4. 幫助標題 CheckBox 拼字照 command.xml 界面事件（原 Checkbox）。
5. 顏色屬性非法值（手改 QUI）正規化退預設：運行表單/畫布/色票/
   表單背景原因 invalid color name 整窗崩潰（Linux 實測）。
6. 字體屬性「MS Sans Serif(8)」解析套用到標籤/輸入框
   （STRING 62316 Font；原屬性欄可改、運行表單忽略）。
7. 多選框傳入值優先於 checked 預設（原 or 使傳入 0 仍勾選）；
   回傳保持布林 True/False（腳本 If x=True，VBS True=-1≠1），
   單選框同改布林。
8. 選項卡運行表單依 page_index 選頁（STRING 62336 Tab 活動頁號；
   原忽略屬性一律第一頁）；建構期 TabChanged 佇列偽事件抑制，
   未操作不帶出 SelectChange（Linux 實測）。
9. Form.Load 事件（command.xml 窗體事件）表單確定時帶出執行；
   多事件（Load＋Button.Click 等）依 _events 順序逐一轉 Sub 呼叫
   （原只執行最後一個事件；即時觸發改確定帶出為【推定】近似）。
10. 多行輸入未失焦直接按確定先同步 Text 內容（原遺失編輯）。
11. 有效=否遞迴停用子控件（STRING 62316 Enabled；瀏覽框 Frame
    本身無 state，原瀏覽鈕仍可按，Linux 實測）。
12. 滑塊滑動頻率 TickFrequency（STRING 62357）接 resolution、
    min/max 反置與 pos 夾限；進度條 min 偏移與 pos 夾限
    （原 min 被忽略、pos 越界）。
13. 隱藏控件（顯示=否）值依型別推導：多選 checked、下拉 initial、
    滑塊/進度 pos、選項卡 page_name、輸入框 text、定時器 interval
    （原一律空字串）；隱藏單選框加入同組互斥。
14. 屬性分組收合時改其他欄不再重置 visible/enabled/name/bg
    （欄位不存在原用預設值覆寫，Linux 實測 visible=否被改回是）。
15. 複製控件後貼上鈕立即啟用（原仍灰階，貼上像死鈕，實測）；
    無選取按對齊鈕給狀態提示（原靜默無反應）。
16. 保存/預覽/退出前先寫回未失焦的屬性欄編輯（原直接按保存遺失）。
17. 事件範本與幫助改用實際 form_name（原寫死 Form1，改窗體名後
    範本與腳本對不上）。
18. 選項卡對話框（DIALOG 568）新增達 100 上限/刪至最後一頁的
    訊息改顯示在對話框內（STRING 62340；原寫面板狀態列被模態
    窗遮住，使用者看不到像死鈕）。
19. parse_design 容錯：options 字串以 | 拆（原逐字拆）、浮點座標/
    尺寸、value 非純量清空、大小寫重名與非法名自動改名
    （VB 名稱不分大小寫為【推定】）；apply_design 非法尺寸不崩。
20. _q_literal NaN/Inf 退 0（非 VBS 字面值，【推定】）、單獨 \r
    串接 vbCr 不遺失；表單賦值關鍵字表補 elseif/wend/do/loop 等。
21. prepare_run_code 事件名支援中文控件名（原 \w 前綴比對限制）。
22. 新增控件尺寸先夾限再夾位置（原 w>窗寬時 x 變負）。
23. 顏色選擇器非法現值正規化、欄位不存在不崩；選項列表提示
    選取索引失效不崩。
24. 新建腳本對話框：熱鍵空白警告 STRING 62032「#1028：沒有指定
    中止熱鍵！」、循環次數浮點容錯、循環時間負值擋下
    （STRING 112 #1022 既有警告保留）。

### B 小精靈打包/運行 qm_runner.py（13項）

25. 製作小精靈無腳本改 STRING 62030「#1001：沒有選擇腳本檔案！」。
26. 腳本超過 100 個依 STRING 62326 詢問是否只製作前 100 個
    （runner 製作路徑原靜默截斷；qm_tools 路徑清單 F32 已修，
    本項為 show_elf_maker 路徑不重複）。
27. 圖示檔不存在依 STRING 62225 詢問是否繼續（原直接擋下）；
    非 .ico 依 STRING 62260「檔不是圖示檔，是否製作小精靈？」詢問。
28. 默認中止熱鍵空白/無法辨識/為 0 警告 STRING 62032 #1028
    （原靜默退 F12，使用者不知道設定沒生效）。
29. 自動執行秒數驗證 0~3600（原非法變 0、超上限不擋）；
    config 數值欄（auto_run_seconds/selected_index/template/
    include_ui）非法字串不崩（Linux 實測 auto_run_seconds="abc"
    開窗即 ValueError）。
30. 腳本清單無選取按移除/上移/下移不誤刪第一個（實測異常）；
    增加腳本取消選檔不改變選中、同腳本重複加入跳過。
31. 運行結束狀態改 STRING 61909「腳本已經停止執行」（原自創
    「就緒」；清單6 為編輯器調試狀態，本項為小精靈運行端）；
    暫停鈕文字結束/切換後還原「暫停」。
32. 閒置按中止/中止熱鍵不誤報「已送出停止指令」日誌，給狀態
    反應；運行中停止顯示「正在停止…」。
33. 腳本載入失敗/找不到檔時運行鈕停用（原可按、只跳錯誤框）；
    載入成功恢復啟用。
34. 運行日誌上限 2000 行（【推定】防長跑膨脹）、視窗已毀寫日誌
    不崩（引擎執行緒收尾競態）。
35. 工作管理員（DIALOG 597）運行選中腳本等舊腳本真正停止/切換
    完成才運行（原固定 300ms，停止較久時永不運行）；暫停/停止
    非運行中選中腳本給狀態提示（原誤暫停/停止目前腳本）。
36. load_elf_config：extra_json 非 dict 退 {}、scripts_count
    上限 100（STRING 62326，防損壞 ini 巨量迴圈）、歷史版本
    去重去空白、名稱去空白。
37. countdown_next 浮點/bool 容錯；hotkey_action 非整數 float
    不冒充 id；dedupe_hotkey_specs 損壞 spec 跳過不崩；
    move_script_entry delta 非法/bool index 不動清單。

### C 神盾 qm_shield.py（8項）

38. 選單啟動標記改 STRING 32786「√」（原 ✓）；六型文字照
    MENU 264 逐項模擬點擊驗證（見按鈕盤點）。
39. 註冊窗（DIALOG 203）版面修溢出：註冊綁定/解除綁定鈕原
    width=10 字元寬右緣 406/450 超出 400 寬窗外（Linux 實測），
    依 DLU 換算放大窗體 460x262、鈕/連結/版權字不溢出不重疊。
40. 註冊窗連結文字加點擊綁定（原只有 hand2 游標像死連結）；
    不連網明說降級，不假裝綁定成功。
41. 未啟動按停止神盾不覆寫狀態檔/標題、回 False。
42. should_restart/看門狗損壞時間戳過濾不崩；看門狗重啟 spawn
    失敗回 False 下輪再試（原例外使看門狗迴圈崩潰）。
43. EngineGuard 參數夾限（max_attempts/base_delay 非法退預設）、
    重啟函數例外記錄 last_error 不冒泡炸 GUI 排程。
44. pid_alive bool 不冒充 pid=1；save_state 自動建父目錄；
    _watchdog_main 壞 pid 回 2 不崩。
45. check_restore 路徑以 abspath 比對（相對/絕對不一致原不恢復）、
    待恢復腳本去重、神盾重新啟動失敗不標 restored 保留恢復機會。

### 彙總

A 24＋B 13＋C 8＝45 項（≥40）。編號連續 1–45。

### 按鈕盤點（逐顆模擬點擊，test_list14b.py 涵蓋）

模擬點擊共 103 顆，全部有反應（invoke/event_generate＋狀態斷言；
訊息框/檔案框/選色框以 mock 記錄呼叫不卡窗）：

- 設計器工具箱 17（指針＋16 控件，STRING 62258 順序）：逐顆
  invoke 驗 pending 切換；雙擊放置以綁定存在＋_add_control
  等效路徑驗證（tk event_generate 不支援 Double 修飾）。
- 設計器頂部：預覽、設置界面勾選、刪除/剪下/複製/貼上/撤銷/
  重做 6 圖示鈕、對齊 13 canvas（左/居中/右/頂/中/底/同寬/
  同高/同寬高/水準居中/垂直居中/水準等距/垂直等距，STRING
  33021–33031/33067/33068）無選取與有選取各一輪。
- 設計器屬性：分組標籤 3（基本/位置/其他，STRING 62262）、
  物件下拉、顏色色票、事件選擇鈕＋選單項（command.xml 事件）。
- 設計器畫布右鍵選單 MENU 473 七項：剪下/複製/貼上/刪除/
  置於頂層/置於底層/鎖定（解鎖於鎖定後啟用，選單狀態驗證）。
- 設計器底部 3（保存/恢復默認/退出，DIALOG 266）、幫助 ✕ 開合。
- 選項卡對話框 DIALOG 568 四鈕：新增/刪除/確定/取消。
- 運行表單全 16 控件＋確定/取消：多選/單選/下拉/列表/滑塊/
  瀏覽（mock 選檔）/Button 控件點擊送出 Click 事件。
- 小精靈運行：運行/暫停/中止/取消自動執行（含停用狀態 invoke
  無副作用驗證）、腳本工作管理員 4（運行/暫停/停止選中的
  腳本/刷新，STRING 62293/62281/62283）。
- 製作小精靈 DIALOG 351/352：增加腳本/移除/移除所有/上移/
  下移/添加/刪除（歷史記錄）/瀏覽…/生成/退出＋自動執行勾選、
  顯示設置標籤頁、模版三型單選（STRING 62018）。
- 新建腳本：循環三型單選（DIALOG 136）/確定/取消。
- 神盾：選單六型＋註冊綁定…（MENU 264；停止神盾於啟動後出現
  驗證）、註冊窗註冊綁定/解除綁定/連結文字（DIALOG 203）。
- 附件：附件面板在 qm_editor.py（DIALOG 207，STRING 62284
  添加/刪除/刪除所有/釋放/釋放所有），不在本清單允許修改的
  三檔內，未改未冒充已測；本範圍內附件相關按鈕為設計器圖像/
  瀏覽框控件與運行表單瀏覽鈕，已逐顆點擊驗證。附件面板逐顆
  盤點待 qm_editor.py 範圍代理處理。

修復的死鈕/無反應：複製後貼上鈕灰階（15）、無選取對齊靜默
（15）、選項卡上限訊息被模態窗遮住（18）、瀏覽框有效=否仍可按
（11）、神盾連結無綁定（40）、工作管理員運行選中競態（35）、
製作小精靈無選取移除誤刪（30）。

### Linux 執行實測異常記錄（Xvfb，修前→修後）

- 設計器：收合基本區改屬性 visible=否被重置為是（14）；複製後
  貼上鈕仍 disabled、invoke 無反應（15）；無選取對齊 13 鈕全靜默
  （15）。
- 運行表單：非法顏色 #ZZZ 開窗 TclError 崩潰（5）；傳入
  CheckBox=0 仍勾選且回傳 1（7）；選項卡 page_index=1 仍選第一頁
  且未操作帶出 SelectChange 偽事件（8）；瀏覽框 enabled=否
  瀏覽鈕仍 normal（11）；多行編輯未失焦按確定遺失（10）。
- 小精靈運行：閒置 stop() 誤報「已送出停止指令」日誌（32）；
  結束狀態自創「就緒」（31）。
- 製作小精靈：config auto_run_seconds="abc" 開窗 ValueError（29）；
  無選取按移除刪掉第一個腳本（30）。
- 神盾註冊窗：兩鈕右緣 406/450 溢出 400 窗、連結/版權字寬 483
  溢出且重疊（39）；連結無點擊綁定（40）。

### 未驗證/推定彙總

- 【推定】Form.Load/多事件以表單確定帶出執行（原版即時觸發）；
  VB 控件名大小寫不分；NaN/Inf 退 0；日誌 2000 行上限；
  雙擊工具箱以等效路徑驗證（tk 模擬限制）。
- Windows 真機未驗證：熱鍵/托盤/DACL/看門狗互守/小精靈 exe
  打包、DPI 版面；神盾六型差異仍為復刻版自訂推定（原版僅
  MENU 264 標註穩定性好/功能強大），內核保護無法複刻已明說。
- 附件面板（qm_editor.py）不在本範圍三檔，未盤點未修改。


# 反編譯修正清單14C（Step16，版號不動）— 引擎/插件/腳本格式邊界，共 136 項

證據根目錄：`evidence/original/QuickMacroPortable/`（doc/command.ini、
doc/command.xml、doc/syntax.xml、plugin/*.ini、QMScript 範例、lib/*.qml）、
`evidence/decompile/`（STRING 61933/61985 等）。原版 exe/DLL 未執行。
標「推定」者無原版直接證據，依 VBScript 語意/既有慣例鎖定。
已 grep README 清單1–13（含 Step15D/16C 引擎邊界）確認不重複；
清單2「插件缺參數寬容」、15D「FindColorEx 相似度 >1 夾值」
「RunApp \"\" 交 backend」等既有決定未反轉（例外處逐項說明）。
只改：`qm_engine.py`、`qm_plugins.py`、`qm_script.py`、`qm_win32.py`；
未改 README、未打包、未動 GitHub、專案未加無關檔案。
測試：`evidence/test_list14c.py` PASS 173 / FAIL 0。

## A 內建函數必填參數下限（qm_engine.py，91 函數）

原必填參數缺失以 0/空字串默默代入（`Abs()`=0、`Len()`=0、
`Left("abc")`=""、`InStr("abc")`=1、`RGB(1,2)` 缺藍色分量、
`DateSerial(2020,1)`=2019/12/31），腳本寫錯看似正常執行。
現依 command.xml VBS 簽名列必填數 `_BUILTIN_MIN_ARGS`，
缺失或省略必填位置明確報「呼叫 X 時參數不足：至少需要 N 個」
（錯誤形式推定）；無括號陳述式（`Abs`/`Len`）同樣報錯。
可選參數不計：Round 小數位、Weekday firstdayofweek、Format*
格式參數、Split 分隔符、MsgBox 樣式/標題、KeyPress 次數等
皆驗證不誤擋。已用 `_require` 的 QM 命令（Delay/MsgBox/
FindColor 等，含 STRING 61933 提示）不重列、不重計。

- A1 必填 1 個（73 函數）：Abs Atn Cos Sin Tan Exp Log Sqr Sgn
  Int Fix Round Asc AscW AscB Chr ChrW ChrB Hex Oct Len LenB
  LCase UCase Trim LTrim RTrim Space StrReverse IsArray CBool
  CByte CInt CLng CSng CDbl CCur CStr CDate IsEmpty IsNull
  IsNumeric IsDate IsObject IsMissing TypeName VarType Year
  Month Day Hour Minute Second Weekday DateValue TimeValue
  MonthName WeekdayName FormatNumber FormatPercent
  FormatCurrency FormatDateTime InputBox CreateObject GetObject
  Eval Execute/ExecuteGlobal GetRef LoadPicture Split Join
  UBound LBound
- A2 必填 2 個（12 函數）：Left Right LeftB RightB Mid MidB
  InStr InStrRev String StrComp Filter DatePart
- A3 必填 3 個（6 函數）：Replace DateSerial TimeSerial RGB
  DateAdd DateDiff

（A1 73＋A2 12＋A3 6＝91；逐函數少給一參數實測報錯。）

## B VBS 值域邊界（qm_engine.py，16 項；證據 command.xml VBS 語意）

1. InStr compare 越界（9）原默默當二進位，現報錯（只收 -1/0/1，
   比照清單8 StrComp，推定錯誤形式）。
2. InStrRev compare 越界同上。
3. Replace start=0/負原默默當 1，現報錯（start 越界回空字串
   為既有行為不變）。
4. Replace count<-1 原默默當全部取代，現報錯（-1=全部）。
5. Replace compare 越界現報錯；compare=-1 跟隨 Option Compare。
6. Split count<-1 原默默當全切，現報錯（count=0 回空陣列為
   既有行為）。
7. Split compare 越界現報錯；-1 跟隨 Option Compare。
8. Filter compare 越界現報錯；-1 跟隨 Option Compare。
9. UBound 維度 0/負原默默回第一維上界，現報錯（維度須 >=1）。
10. LBound 維度 0/負原默默回 0，現報錯。
11. Weekday firstdayofweek 8 以上原以 %7 繞回，現報錯
    （只收 0~7，0=系統預設星期日；比照 DatePart 驗證）。
12. DateDiff firstweekofyear 越界原默默忽略，現報錯（0~3）。
13. FormatNumber 小數位 -5 原默默當預設 2 位，現報錯
    （只收 -1 系統預設或 >=0；-2 內部預設仍可）。
14. FormatPercent 小數位同上。
15. FormatCurrency 小數位同上。
16. CCur 原保留任意小數位（CCur(1.23456)=1.23456），現定點
    4 位（1.2346；Currency 語意推定，command.xml 僅列名）。

## C QM 基本命令邊界（qm_engine.py，8 項）

1. FindColorEx 查找方式越界（9）原默默當方式 0，現報錯。
   證據：STRING 61933「0-從左上往右下;1-從中心找;2-從右下往左上」。
2. FindColorEx 相似度 0 原容差 255 第一像素必中（假找到），
   現夾入 STRING 61933 值域下限 0.3（>1 夾值為既有行為；
   夾值而非報錯為推定）。
3. FindPic 相似度夾入 STRING 61933 值域 0.5~1（原 0 任何圖
   都算找到；推定同上）。
4. FindPicEx 相似度同上（共用 _find_pic）。
5. GetCursorShape 原忽略方式參數一律方式 0，現傳入 backend
   （STRING 61933「保留參數，目前請用0」＋command.ini
   {形狀特徵碼方式}；方式 1 作法為既有推定）。
6. LogStart 空檔名原洩漏 Python FileNotFoundError，現繁中
   QMError「LogStart 需要日誌文件名」（command.ini [LogStart]）。
7. LogStart 路徑為資料夾/無權限原洩漏 Python OSError，現繁中
   QMError（錯誤形式推定）。
8. SetSimMode 浮點原 int() 截斷（1.5→1），現銀行家捨入
   （1.5→2，與命令整數參數一致，推定對齊；99 仍報錯）。

## D 插件邊界（qm_plugins.py，15 項；證據 plugin/*.ini）

1. Window.Size 句柄 0 回 0 不驗寬高。Linux mock 實跑
   窗口Window插件.Q：Find 未找到句柄 0、GetWindowRect 回
   0|0|0|0，腳本算出寬高 0，Size(0,0,0) 原報錯整支停掉；
   比照清單8 Window 句柄 0 回 0 慣例（原版行為推定）。
   真句柄寬高非正仍報錯（Window.ini 改變窗口大小）。
2. Window.SetClientSize 句柄 0 同上回 0。
3. File.MoveFile 來源不存在原洩漏 Python Errno＋絕對路徑，
   現繁中報錯比照 CopyFile（File.ini 移動文件）。
4. File.RenameFile 來源不存在同上（File.ini 重命名文件）；
   目的為資料夾/尾斜線時補來源檔名（比照 CopyFile，推定）。
5. File.WriteFileEx 空路徑原洩漏 Errno 2，現繁中報錯
   （File.ini 目標文件路徑）。
6. Color.FindMutiColor 空/無效偏移特徵串原退化單點找色假
   找到起點色，現回 "-1|-1"（Color.ini 偏移點顏色組必填，
   推定；FindMutiColorEx 共用）。
7. Color.FindShape 空/無效形狀特徵串原無條件符合回左上角，
   現回 "-1|-1"（Color.ini 偏移形狀組必填，推定）。
8. Color.CountColor 相似度 0 原計入全區域像素（11×11=121），
   現夾下限 0.3 只計近似色（插件 ini 未載值域，比照 STRING
   61933 FindColorEx，推定）。
9. Color.FindColorEx 查找方式越界（9）原默默當 0，現報錯
   （方式數值對映為既有推定，錯誤形式推定）。
10. ColorEx.FindColor 查找方式越界現報錯（ColorEx.ini 查找方式）。
11. ColorEx.FindColor 相似度夾下限 0.3（推定同 D8）。
12. Bkgnd.GetPixelColor 句柄 0 原回數值 0 與 ini 回傳
    [16進制顏色值] 型別不符，現回 "000000"（比照找色類
    句柄 0 回 "-1|-1" 字串慣例，推定；清單6 動作類回 0 不變，
    BkgndColor 共用）。
13. Bkgnd.FindColorEx 查找方式越界現報錯（Bkgnd.ini 查找類型）。
14. Sys.SetCLB 缺參數原默默清空剪切板（破壞性），現明確
    報錯；顯式 SetCLB("") 清空仍可（Sys.ini 設置剪切板內容；
    清單2 插件缺參數寬容原則的破壞性例外，推定）。
15. Pic.FindPic 相似度夾下限 0.5（比照 STRING 61933 FindPic，
    推定；Color/Bkgnd 找圖、FindMutiColor/FindShape 相似度
    與方向驗證同批套用 _sim/_direction，未逐一重計）。

## E .Q/UserVar 格式邊界（qm_script.py，3 項）

1. UserVar 無效變量名（1a、a-b）原照收，引擎播種成讀不到的
   全域鍵；現忽略無效宣告（command.ini [UserVar] 變量形式；
   中文變量名仍合法；忽略形式推定）。
2. UserVar DropList{} 空選項原產出無選項下拉變量，現忽略
   （command.ini 下拉型須列選項，推定）。
3. UserVar DropList 預設索引負值原不匹配、說明被吞且索引
   默默歸 0；現夾回 0 並保留說明（command.ini 索引由 0 起，
   越界夾值為既有行為）。

## F Backend 邊界（qm_win32.py，3 項）

1. set_screen 寬/高非正或色深不在 8/16/24/32 原 Mock 照收
   並改 fake_size=(0,0) 使後續取色全錯位，現回 0 不改尺寸
   （Sys.ini 設置屏幕；色深值域推定同插件層驗證；
   Windows 路徑同先驗證）。
2. window_text 等非數值句柄原洩漏 ValueError，現視為窗口
   不存在回空字串/0（_fake 防護，推定比照句柄 0 慣例）。
3. scan_code 非數值鍵碼原洩漏 ValueError，現回 0
   （清單8 MapVirtualKey 失敗回 0 慣例）。

合計：A91＋B16＋C8＋D15＋E3＋F3＝136 項。

## G Linux mock 實跑：原版範例逐支結果

說明：任務稱 61 範例；證據樹原版 QMScript 實際有 66 支 .Q，
全數實跑（load_q＋QMEngine＋Backend mock，MsgBox 回 1、
InputBox 回預設、暫存目錄、每支子程序 4 秒上限）。
修復前：41 通過 / 10 錯誤 / 15 逾時（窗口Window插件.Q 第 63 行
Size(0,0,0) 報錯，見 D1）。修復後：42 通過 / 9 錯誤 / 15 逾時。
錯誤與逾時皆為設計迴圈/等待/延遲或明確降級（第三方插件、
Memory/ReadMemory 需 Windows、Web 需 Chrome CDP、XP 系統檔
不存在），無新增失敗；必填參數加嚴未使任何範例由通過轉失敗。

| 腳本 | 結果 | 分類/修法 |
|---|---|---|
| 基本命令/OnScriptExit子程序.Q | TIMEOUT | 逾時（設計）：While 1 無限滑鼠移動 |
| 基本命令/下拉型用戶自定義變量.Q | OK | 通過 |
| 基本命令/中文名變量演示.Q | OK | 通過 |
| 基本命令/多種循環體演示.Q | OK | 通過 |
| 基本命令/多線程暫停、繼續和停止演示.Q | TIMEOUT | 逾時（設計）：3×Delay 3000＋Do/Loop 無限迴圈 |
| 基本命令/多線程測試.Q | TIMEOUT | 逾時（設計）：主線程 Do/Loop 無限迴圈 |
| 基本命令/子程序和函數調用演示.Q | OK | 通過 |
| 基本命令/定義私有和全局變量演示.Q | OK | 通過 |
| 基本命令/日誌信息記錄演示.Q | OK | 通過 |
| 基本命令/調用API演示（測試）.Q | OK | 通過 |
| 基本命令/超級模擬鍵盤鼠標.Q | TIMEOUT | 逾時（設計）：Delay 合計約 5 秒 >4 秒上限 |
| 基本命令/退出腳本運行演示.Q | OK | 通過 |
| 基本命令/選擇條件結構演示.Q | OK | 通過 |
| 基本命令/重啟腳本運行演示.Q | TIMEOUT | 逾時（設計）：RestartScript 無限重啟 |
| 基本命令/附件直接查找圖形.Q | OK | 通過 |
| 基本命令/鼠標形狀比較功能.Q | OK | 通過 |
| 我的腳本1.Q | OK | 通過 |
| 插件命令/VB插件測試.Q | ERR | 失敗（降級）：第三方 QMVBPlugin DLL 無法載入，明確報錯列官方 17 插件 |
| 插件命令/信息提示Msg插件.Q | TIMEOUT | 逾時（設計）：10 圈×3×Delay 500 約 15 秒 |
| 插件命令/內存進程Memory插件.Q | ERR | 失敗（降級）：Memory 需 Windows 進程存取，明確報錯 |
| 插件命令/加解密Encrypt插件.Q | ERR | 失敗（環境）：Md5File 目標為 XP 系統 wav，Linux 無此檔，明確報錯 |
| 插件命令/命令庫調用演示.Q | OK | 通過 |
| 插件命令/圖像Pic插件.Q | OK | 通過 |
| 插件命令/多媒体Media插件.Q | OK | 通過 |
| 插件命令/引用其他目錄下的插件.Q | OK | 通過 |
| 插件命令/後台Bkgnd插件.Q | OK | 通過 |
| 插件命令/後台按鍵、後台喊話.Q | TIMEOUT | 逾時（設計）：Delay 1000+2000＋11×Delay 500 |
| 插件命令/控制台Console插件.Q | TIMEOUT | 逾時（等待）：Console.ReadLine/WaitKey 等使用者輸入 |
| 插件命令/文件File插件.Q | OK | 通過 |
| 插件命令/獲取窗口信息.Q | OK | 通過 |
| 插件命令/窗口Window插件.Q | OK | 通過（本輪修復）：修復前第 63 行 Size(0,0,0) 報錯，見 D1 |
| 插件命令/系統Sys插件.Q | OK | 通過 |
| 插件命令/網絡Net插件.Q | TIMEOUT | 逾時（降級迴圈）：DialUp 非 Windows 回 False，腳本 Goto 重撥 |
| 插件命令/網頁Web插件.Q | ERR | 失敗（降級）：無 Chrome CDP 9222，明確報錯附啟動方式 |
| 插件命令/調用E語言插件演示.Q | OK | 通過 |
| 插件命令/辦公文檔Office插件.Q | OK | 通過 |
| 插件命令/顏色Color插件.Q | OK | 通過 |
| 網絡遊戲/中間漸開找怪.Q | OK | 通過 |
| 網絡遊戲/區域模糊找色打怪.Q | OK | 通過 |
| 網絡遊戲/方形漸開搜怪.Q | TIMEOUT | 逾時（設計）：Goto 開始搜怪 無限搜怪迴圈 |
| 網絡遊戲/網游通用帳號輸入器v1.Q | TIMEOUT | 逾時（等待）：WaitKey 迴圈等按鍵 |
| 網絡遊戲/間隔時間自動使用輔助技能腳本.Q | TIMEOUT | 逾時（設計）：While true 無限迴圈 |
| 網絡遊戲/鼠標右鍵連點器（可調頻率）.Q | OK | 通過 |
| 網頁/1.17新功能：獲取指定元素位置坐標.Q | ERR | 失敗（降級）：無 Chrome CDP 9222，明確報錯附啟動方式 |
| 網頁/WQM-一鍵百度搜索按鍵精靈.Q | ERR | 失敗（降級）：無 Chrome CDP 9222，明確報錯附啟動方式 |
| 網頁/WQM-一鍵聽歌.Q | ERR | 失敗（降級）：無 Chrome CDP 9222，明確報錯附啟動方式 |
| 網頁/WQM-一鍵註冊QQ帳號.Q | ERR | 失敗（降級）：無 Chrome CDP 9222，明確報錯附啟動方式 |
| 網頁/WQM-天氣預報.Q | ERR | 失敗（降級）：無 Chrome CDP 9222，明確報錯附啟動方式 |
| 腳本技巧/QQ消息發送器.Q | TIMEOUT | 逾時（設計）：5 句×Delay 1000＋子程序 Delay |
| 腳本技巧/一鍵抓圖.Q | OK | 通過 |
| 腳本技巧/一鍵獲取當前鼠標的坐標和顏色.Q | OK | 通過 |
| 腳本技巧/一鍵獲得當前系統時間.Q | OK | 通過 |
| 腳本技巧/全面測試.Q | TIMEOUT | 逾時（長腳本）：864 行含大量 Delay；15 秒長跑至第 583 行 ReadMemory 非 Windows 明確報錯（降級，未改） |
| 腳本技巧/建立備忘錄到桌面上並定時提醒.Q | OK | 通過 |
| 腳本技巧/按下熱鍵，訪問腳本倉庫，上千腳本任您下載.Q | OK | 通過 |
| 腳本技巧/按順序輸出數字序列號.Q | OK | 通過 |
| 腳本技巧/數組區域查找多色.Q | OK | 通過 |
| 腳本技巧/查找當前鼠標所指點的顏色相同個數.Q | OK | 通過 |
| 腳本技巧/自動刷網頁.Q | TIMEOUT | 逾時（設計）：Delay YanShi 預設 5000ms >4 秒上限 |
| 腳本技巧/自定義設置界面.Q | OK | 通過 |
| 腳本技巧/論壇發腳本的格式自動編排.Q | OK | 通過 |
| 腳本技巧/輸出一個隨機數字.Q | OK | 通過 |
| 腳本技巧/選中腳本點右鍵，即可輸出加密腳本.Q | OK | 通過 |
| 腳本技巧/鼠標熱鍵功能.Q | OK | 通過 |
| 腳本技巧/鼠標鎖.Q | OK | 通過 |
| 自動備份/自動備份功能說明.Q | OK | 通過 |

## H 自寫 Q 腳本實跑（test_list14c.py 涵蓋，皆通過）

- 鍵鼠：MoveTo/LeftClick/KeyPress/MouseWheel/GetCursorPos/
  LockMouse/UnlockMouse/SaveMousePos/RestoreMousePos。
- 控制流程：For/While/Do-Loop Until/Select Case/Goto-Rem/
  Gosub-Return。
- 顏色圖形：GetPixelColor/FindColor/IfColor（假螢幕紅像素）、
  FindColorEx/FindPic/FindPicEx 相似度邊界。
- 插件：Color.GetRGB、File.WriteFileEx/IsFileExit、
  Encrypt.Md5String、Sys.GetScRX/GetScRY、Msg.Tips，
  及 D 節各插件邊界。
- UserVar：數值/字串/DropList 預設索引，及 E 節格式邊界。
- 附件：PutAttachment 釋放後 File.ReadFileEx 讀回；
  Attachment:\red.bmp 找圖。
- 多執行緒：BeginThread/DimEnv 共用變量/GetThreadID；
  PauseThread 凍結、ContinueThread 恢復、StopThread 停止。
- 錯誤處理：On Error Resume Next（Err.Number=11、Err.Clear、
  Err.Raise 保留 Source/Description）、On Error GoTo。
- 函數副程式：遞迴 Function、ByRef Sub、Class Property
  Let/Get、Dictionary、RegExp Execute。

## 測試與回歸

- `python3 evidence/test_list14c.py`：PASS 173 / FAIL 0
  （含 A 節 92 個必填參數斷言逐函數、九類自寫腳本、
  窗口Window插件.Q 代表支實跑）。
- 回歸：test_list7 PASS 160、test_list8 PASS 55、
  test_list9 PASS 88、test_list10 PASS 160、test_list11
  PASS 219、test_list12 PASS 415、test_list13 PASS 780、
  test_list14b PASS 211，皆 FAIL 0。
- 原版 66 範例修復後逐支重跑：42 OK / 9 ERR / 15 TIMEOUT
  （4 秒上限，分類見 G 節）。

## 未驗證/降級

- Windows 真機未驗證：必填參數錯誤形式、相似度夾值（vs 報錯）、
  插件查找方式數值、Window.Size(0,0,0) 原版回傳、CCur 定點
  位數、UserVar 無效宣告處理皆為推定，待 chang 真機或原版
  截圖證據再調整。
- ReadMemory/Memory 插件、第三方 VB 插件、Web CDP、撥號、
  Console 互動、XP 系統媒體檔在 Linux mock 為明確降級，
  未改行為（全面測試.Q 長跑止於 ReadMemory 報錯）。
- 逾時範例未逐支跑到自然結束（無限迴圈/等待設計），僅以
  腳本結構分類，未宣稱其後段邏輯已驗證。


# 清單14D：編輯器逐顆按鈕盤點 + 反編譯查證修復（Step16，版號不動）

範圍：只改 `qm_editor.py`、`qm_translate.py`（`qm_commands.py`、`qm_help.py` 本輪查證無新缺口，未改）。
未改 README、未打包、未動 GitHub、專案未加無關檔案。
證據：`evidence/decompile/main_dialogs.txt`（STRING/DIALOG/MENU）、original `command.xml/command.ini/syntax.xml`、lib/*.qml、ui_ref 截圖；先 grep README 清單1–13，不重複。
Linux 實測：Xvfb 逐介面啟動操作（工具列/rail/左欄六分類/全部命令/中央/右欄/底欄/附件 DIALOG207/選單/對話框），異常逐項修復如下。
推定一律明標；無證據數值不編造。

## 修復清單（71 項）

### 全域/標題列/工具列
1. 狀態訊息不可見：`status` Label 原未 pack，約 74 處 `status.configure` 使用者全看不到（按鈕像沒反應的主因）。改 `_StatusProxy` 轉發至底部標題列右側可見標籤。證據：ui_ref 工具列右側空白、底欄標題列。
2. 視窗選單「還原/最大化」原同綁 toggle，未最大化點還原反而最大化。改依狀態停用不適用項（Windows 系統選單慣例）。
3. 發佈「製作簡單遊腳本」原只彈訊息未接 `qm_tools.export_qmn`。接線：STRING 62128 證書提示原文確認→保存→選檔→產出 qmn→STRING 62129 成功文字；明說自有封裝未加密、與原版加密 qmn（STRING 32885）不互通。主視窗同名入口不在本範圍，未改。
4. 左右 📌 圖釘原為無反應裝飾標籤。改點擊收合/展開左命令欄、右屬性欄，收合後底部出現重開連結、rail「腳本」亦重開左欄。**推定**（原版圖釘行為無反編譯證據，video6 只有圖示）。
5. `open_script_action` 選檔只支援 `*.Q` 且用 `load_q`，加密 `.Qe` 選不到也讀不了；改 `*.Q *.Qe` 並統一走 `_open_script_path`（STRING 62136）。
6. 保存退出取消原靜默留在編輯器；補狀態列回饋。
7. `save()` 的 `on_saved` 例外原靜默吞掉（主視窗列表未刷新無從得知）；改寫入調試輸出。

### 左欄分類插入（DIALOG 148/149/151/185/205）
8. 查詢滑鼠代碼恆空白：下拉為 STRING 62060 按下/彈起/雙擊/滾輪 11 項，原對映鍵卻是「左鍵單擊」等不存在選項。改照 `qm_script.MOUSE_HOTKEY_NAMES` 32769–32779（範例「鼠標熱鍵功能.Q」BeginHotkey=32771=左鍵雙擊）。
9. 滑鼠形狀方式下拉（STRING 62095 預設方式/方式1）原被忽略恆插入 `GetCursorShape(0)`；方式1 改插入 `(1)`。**推定**（STRING 61933「保留參數，目前請用0」指預設方式）。
10. 左欄 14 條幫助/例子連結原全開學習中心第一課。改依文字分流：模擬方式開底部幫助（STRING 61933 SetSimMode 說明）、其餘開對應課程。**推定對映**（原版連結目標無證據；連結文字見 DIALOG 148/149/151/185）。
11. 按鍵組合擷取死碼：`_capture_combo` 無呼叫端，DIALOG 148 id1113 `msctls_hotkey32` 本為擷取控件。改點入欄位即擷取，Esc 取消、Backspace/Delete 清除為「無」。
12. 延時驗證：原 -5 秒插入 `Delay -5000`、abc 靜默變 1 秒；改可見提示不插入。
13. 按鍵次數驗證：原 abc 插入 `KeyPress "A",abc`；改提示不插入。
14. 滑鼠動作次數驗證：原 -2 插入 `LeftClick -2`；改提示不插入。
15. 滾輪驗證：原 0 插入 `MouseWheel 0`、abc 靜默變 1；改提示不插入。
16. 循環次數驗證：原 abc 直接插入 `For abc`；改提示不插入。
17. 如果運算式：原欄位空白卻靜默插入 `If x > 0` 佔位。改預設值直接顯示在欄位，清空則提示不插入。
18. UserVar 類型下拉原被忽略，選「下拉列表框」仍插入普通 UserVar；改插入 `DropList{"選項1":"值"|"選項2":"值"}=0`（格式照學習中心/範例，DIALOG 185 列表項；預設值作選項值為**推定**）。
19. SayString/MessageBox 內容含引號原直接插入破壞字串；改 VBS 跳脫 `""`。
20. 運行程式空白原插入 `RunApp ""`；改提示不插入。
21. 「查找含透明色的圖形」原寫死範圍/圖片/相似度/空透明色，表單欄位全被忽略；改照 STRING 61933 FindPicEx 簽名用表單找色範圍＋顏色作透明色（圖片/相似度此表單無欄位，保留預設供改）。註：`test_insert_buttons.py` 舊預期為空透明色，該測試預期需隨本項更新（本範圍不改舊測試）。
22. 插件切換分類原不刷新參數/返回值欄，殘留上一分類值套到新命令；改切換即同步 `_on_plugin_select`。
23. 插件插入無選取原靜默；補狀態提示。
24. 找色範圍壞格式原靜默補 0 插入 `FindColor abc,0,0,0`；改用全螢幕預設並提示，警告在插入後顯示（不被「已插入」覆寫）。

### 全部命令分頁（DIALOG 363）
25. 命令樹 +/- 展開符點擊未換算 `canvasx`，橫捲後點擊偏移；補換算（`_cmd_row_at` 原只有 canvasy）。
26. 鍵盤參數表單次數未驗證（abc 直接插入）；改同第 13 項驗證。
27. 未選命令/選到分類按「插入→」原靜默；補狀態提示。
28. 搜索命令無結果原只剩根節點無提示；補「沒有符合/共 N 個」狀態回饋（計數以根節點子節點判斷，單一符合不誤報）。

### 附件面板（DIALOG 207，逐顆盤點見下表）
29. 添加附件取消選檔/全部跳過原仍標記已修改，關閉誤跳保存確認；改實際加入才標記並顯示數量。
30. 刪除附件原無回饋；補狀態訊息（無選取亦提示）。
31. 刪除所有原無回饋；補刪除數量狀態。
32. 放棄（`_attach_discard`）附件未變原仍標記已修改；改有變更才標記，無快照/未變給提示。註：保存/放棄按鈕依 chang 截圖證據刻意不顯示（既有決策），未重加。

### 中央/右欄/底欄/調試
33. 已在界面頁再點 rail「界面」原 `designer.reload()` 重載，丟棄設計器未保存修改；改同頁重點不重載。
34. 已在該檢視再點同檢視鈕原重繪檢視說明，蓋掉命令幫助；改同模式保留幫助。
35. 搜索副程式無結果按 Enter 原靜默；補提示（STRING 62088）。
36. 副程式欄失焦原不還原 placeholder「搜索副程式」；補 FocusOut 還原。
37. 語句上移/下移邊界原靜默；補「已在第一行/最後一行」提示（MENU 158/139）。
38. 增加/刪除注釋無效時原靜默；補提示（STRING 32880/32881）。
39. 屬性樹雙擊分組列（基本/熱鍵/運行/其他）原靜默；改展開/收合該組（樹狀控件慣例，**推定**）；無選取編輯補提示。
40. 右欄 icon 條「刷新屬性/清除選取」原無回饋；補狀態訊息。
41. 底欄紅×收合後重開原不還原調試列，調試中關底欄再開繼續/單步列消失；改重開時還原。
42. 未運行按中止（F12）原靜默，且調試結束後引擎物件仍存在使守衛失效；改以執行緒存活判斷，未運行給提示。
43. 繼續/單步/步過按鈕雖停用，ScrollLock 等熱鍵仍可觸發並顯示「單步執行…」誤導；改未在斷點暫停（`_break_line is None`）攔截提示。
44. 貼上剪貼簿空原靜默（側欄與選單兩路徑）；補提示。
45. 復原/重做無可復原原靜默吞 TclError；補狀態回饋（MENU 214）。
46. 全部展開/折疊原恆報成功；改報實際處數/無可折疊。
47. 分頁列箭頭到邊界原靜默；補「已在最左/最右」提示。
48. 關閉其他分頁取消確認原停在該分頁（被迫切換）；改還原原分頁並提示。

### 對話框/資源庫/學習中心
49. 學習中心「開啟演示腳本」原另開新編輯器視窗，與多分頁不一致；改開本編輯器新分頁，`load_q` 缺失補錯誤提示。
50. 資源庫「插入呼叫範例」原恆插入 `func()`（無參數、Sub 無 Call、Function 無返回值承接）；改保存宣告種類/參數，Sub 插 `Call 名(參數)`、Function 插 `返回值 = 名(參數)`（證據 lib/*.qml 宣告、MENU 355）。
51. 資源庫插入 Import/呼叫範例/刪除無選取原靜默；補提示。
52. 資源庫新建填 `foo.qml` 原變 `foo.qml.qml`；改剝除既有副檔名（DIALOG 371、STRING 62346）。
53. 資源庫刷新原銷毀重開、選取與捲動全失；改記住選取文字路徑刷新後還原。
54. 查找空字串按「查找下一個」原靜默；補提示並聚焦（STRING 32765）。
55. 替換空字串原靜默；補提示。全部替換全刪重插原遺失游標；改保留游標行列並加 edit separator（STRING 32766）。
56. 批註「刪除批註」批註不存在原也關窗靜默；改提示且不關窗，成功才關；「清空內容」後聚焦內容欄（DIALOG 375）。
57. VB Script 生成器切換分類原不清填寫/結果、不選第一項，確定插入上一分類舊運算式；改切換即清填寫、選第一項、重新生成（DIALOG 202）。
58. VBS「生成! >>」無選取原靜默清空結果；補狀態提示。
59. 參數表單 `_show_param_form` 原不回傳視窗物件；補 `return win`（供呼叫端/測試）。

### qm_translate 參數表單（普通檢視雙擊編輯）
左欄插入鈕產生的下列語句原無參數表單（`parse_editable -> None`），雙擊只能跳原始檔案；依 STRING 61933 簽名與 command.ini 補齊，round-trip 逐行驗證不變：
60. `GetCursorPos x,y` 變數表單。
61. `var = GetCursorShape(模式)` 表單。
62. `var = GetPixelColor(x, y)` 表單。
63. `SetSimMode 模式` 表單。
64. `RunApp 路徑` 表單。
65. `Goto/Rem 標記` 表單。
66. `Call 子程序(參數)` 表單（須在通用剝 Call 前辨識；Call FindColor 等仍走原路徑）。
67. `IfColor x,y,"顏色",方式 Then` 表單。
68. `FindColor/FindColorEx/FindCenterColor` 表單（範圍/顏色/方式/相似度/輸出變數，含 Call 與括號形式）。
69. `FindPic/FindPicEx` 表單（範圍/圖片/相似度/透明色/輸出變數）。
70. `UserVar 名=預設 "說明"` 表單（DropList 形式不提供，避免破壞）。
71. `WaitKey/WaitClick` 與 `var = WaitKey()` 表單。

## 按鈕逐顆盤點結果

測試：`evidence/test_list14d.py`，Xvfb invoke/event_generate 逐顆模擬點擊，mock 對話框/選檔/外部開啟，lib 指向 temp 不動專案。
結果：**220/220 通過，檢查失敗 0**（含 translate round-trip 21 行、驗證類檢查）。
附件面板（DIALOG 207）逐顆：添加.../刪除/刪除所有/釋放/釋放所有/檢視模式四項（大圖示/小圖示/列表/詳細資訊）/附件使用幫助/預覽+關閉/停用態，全部涵蓋（見下表「附件面板/附件檢視模式/附件預覽」）。

| # | 介面 | 按鈕 | 結果 | 說明 |
|---|---|---|---|---|
| 1 | 標題列 | ▽視窗選單（還原停用/最大化可用） | 通過 | ['disabled', 'normal', 'normal', 'normal'] |
| 2 | 視窗選單 | 最大化 | 通過 |  |
| 3 | 視窗選單 | 還原 | 通過 |  |
| 4 | 視窗選單 | 最小化（僅查存在不 | 通過 | invoke，避免 Xvfb 圖示化）  |
| 5 | 視窗選單 | 關閉（僅查存在，結尾保存退出實測） | 通過 |  |
| 6 | 工具列 | 新建 | 通過 |  |
| 7 | 工具列 | 打開（分類選單彈出） | 通過 |  |
| 8 | 工具列 | 保存（選單彈出） | 通過 |  |
| 9 | 保存選單 | 保存腳本 | 通過 |  |
| 10 | 保存選單 | 保存所有腳本 | 通過 | 已保存所有腳本（0 支）。 |
| 11 | 標題列 | 設置 | 通過 |  |
| 12 | 標題列 | 反饋 | 通過 |  |
| 13 | 工具列 | 錄製（開錄製視窗） | 通過 |  |
| 14 | 工具列 | 抓抓（開抓抓視窗） | 通過 | ['debug', 'learn', 'library', 'member', 'new', 'open', 'picker', 'publish', 'rec |
| 15 | 工具列 | 發佈（選單彈出） | 通過 |  |
| 16 | 發佈選單 | 製作簡單遊腳本（產出 | 通過 | qmn）  |
| 17 | 發佈選單 | 分享腳本源碼（開對話框） | 通過 |  |
| 18 | 分享對話框 | 複製到剪貼板 | 通過 |  |
| 19 | 分享對話框 | 保存為檔案 | 通過 |  |
| 20 | 分享對話框 | 關閉 | 通過 |  |
| 21 | 工具列 | 神盾（選單彈出） | 通過 |  |
| 22 | 神盾選單 | 六型+註冊（僅查清單，啟用未驗證） | 通過 | ['青銅級A型神盾（穩定性好）', '青銅級B型神盾', '白銀級A型神盾', '白銀級B型神盾', '黃金級A型神盾', '黃金級B型神盾（功能強大）', ' |
| 23 | 工具列 | 會員（有回饋） | 通過 | ('info', '會員', '會員為原版線上帳號服務，本復刻版未連接，本地功能不受影響。') |
| 24 | 工具列 | 調試（斷點暫停） | 通過 | 2 |
| 25 | 底欄調試列 | 繼續/單步/步過暫停時可用 | 通過 |  |
| 26 | 底欄調試列 | 單步[ScrollLock] | 通過 | 3 |
| 27 | 底欄調試列 | 步過[Shift+ScrollLock] | 通過 | 4 |
| 28 | 底欄調試列 | 繼續 | 通過 |  |
| 29 | 底欄調試列 | 中止[F12]（未運行有提示） | 通過 | 目前沒有運行中的腳本 |
| 30 | 底欄調試列 | 語法檢查 | 通過 | 您的腳本已經順利通過語法檢查 |
| 31 | 左rail | 界面（設計器顯示） | 通過 |  |
| 32 | 左rail | 界面再點不重載設計器 | 通過 |  |
| 33 | 左rail | 附件（附件頁顯示） | 通過 |  |
| 34 | 附件面板 | 刪除/釋放無選取時停用 | 通過 |  |
| 35 | 附件面板 | 添加（取消選檔不標修改） | 通過 |  |
| 36 | 附件面板 | 添加... | 通過 |  |
| 37 | 附件面板 | 選取後刪除/釋放可用 | 通過 |  |
| 38 | 附件面板 | 附件預覽（雙擊） | 通過 |  |
| 39 | 附件預覽 | 關閉 | 通過 |  |
| 40 | 附件面板 | 釋放 | 通過 |  |
| 41 | 附件面板 | 釋放所有 | 通過 |  |
| 42 | 附件檢視模式 | 大圖示 | 通過 |  |
| 43 | 附件檢視模式 | 小圖示 | 通過 |  |
| 44 | 附件檢視模式 | 列表 | 通過 |  |
| 45 | 附件檢視模式 | 詳細資訊 | 通過 |  |
| 46 | 附件面板 | 刪除 | 通過 | 已刪除附件：附件圖.bmp |
| 47 | 附件面板 | 刪除所有 | 通過 |  |
| 48 | 附件面板 | 附件使用幫助 | 通過 |  |
| 49 | 左rail | 腳本（回編輯頁） | 通過 |  |
| 50 | 工具列 | 資源庫（開命令庫視窗） | 通過 |  |
| 51 | 資源庫 | 插入呼叫範例（無選取提示） | 通過 | 請先在資源庫選取命令庫或函數 |
| 52 | 資源庫 | 插入呼叫範例（Function | 通過 | 帶返回值/參數） Import "lib/測試庫.qml" / 返回值 = 算值(x) /  |
| 53 | 資源庫 | 插入呼叫範例（Sub | 通過 | 帶 Call/參數） Import "lib/測試庫.qml" / Call 做事(參數1,參數2) /  |
| 54 | 資源庫 | 插入 | 通過 | Import Import "lib/測試庫.qml" /  |
| 55 | 資源庫 | 刷新（保留選取） | 通過 |  |
| 56 | 資源庫 | 新建（.qml | 通過 | 不重複副檔名）  |
| 57 | 資源庫 | 導出 | 通過 |  |
| 58 | 資源庫 | 修改（開編輯器） | 通過 |  |
| 59 | 資源庫 | 刪除 | 通過 |  |
| 60 | 資源庫 | 關閉 | 通過 |  |
| 61 | 工具列 | 學習中心（開視窗） | 通過 |  |
| 62 | 學習中心 | 課程清單選取 | 通過 |  |
| 63 | 學習中心 | 開啟演示腳本（開新分頁非新視窗） | 通過 |  |
| 64 | 學習中心 | 顯示底部幫助 | 通過 |  |
| 65 | 學習中心 | 關閉 | 通過 |  |
| 66 | 左欄分類 | 鍵盤命令標題展開/收合 | 通過 |  |
| 67 | 左欄插入 | 鍵盤命令#1 | 通過 | KeyPress "Tab",1 |
| 68 | 左欄插入 | 鍵盤命令#2 | 通過 | 請按組合鍵（如 Ctrl+C）… |
| 69 | 左欄插入 | 鍵盤命令#3 | 通過 | WaitKey |
| 70 | 左欄分類 | 滑鼠命令標題展開/收合 | 通過 |  |
| 71 | 左欄插入 | 滑鼠命令#1 | 通過 | LeftClick 1 |
| 72 | 左欄插入 | 滑鼠命令#2 | 通過 | MoveTo 358,230 |
| 73 | 左欄插入 | 滑鼠命令#3 | 通過 | MoveR 0,0 |
| 74 | 左欄插入 | 滑鼠命令#4 | 通過 | MouseWheel 1 |
| 75 | 左欄插入 | 滑鼠命令#5 | 通過 | SaveMousePos |
| 76 | 左欄插入 | 滑鼠命令#6 | 通過 | LockMouse |
| 77 | 左欄插入 | 滑鼠命令#7 | 通過 | WaitClick |
| 78 | 左欄插入 | 滑鼠命令#8 | 通過 | GetCursorPos x,y |
| 79 | 左欄插入 | 滑鼠命令#9 | 通過 | var = GetCursorShape(0) |
| 80 | 左欄分類 | 控制命令標題展開/收合 | 通過 |  |
| 81 | 左欄插入 | 控制命令#1 | 通過 | IfColor 358,230,"F2F2F2",0 Then |
| 82 | 左欄插入 | 控制命令#2 | 通過 | For 1 |
| 83 | 左欄插入 | 控制命令#3 | 通過 | If x > 0 Then |
| 84 | 左欄插入 | 控制命令#4 | 通過 | Goto 標記1 |
| 85 | 左欄插入 | 控制命令#5 | 通過 | Rem 標記1 |
| 86 | 左欄插入 | 控制命令#6 | 通過 | EndScript |
| 87 | 左欄分類 | 顏色/圖形命令標題展開/收合 | 通過 |  |
| 88 | 左欄插入 | 顏色/圖形命令#1 | 通過 | GetColor = GetPixelColor(10, 5) |
| 89 | 左欄分類 | 其它命令標題展開/收合 | 通過 |  |
| 90 | 左欄插入 | 其它命令#1 | 通過 | Delay 1000 |
| 91 | 左欄插入 | 其它命令#2 | 通過 | SayString "文本" |
| 92 | 左欄插入 | 其它命令#3 | 通過 | MessageBox "視窗提示內容" |
| 93 | 左欄插入 | 其它命令#4 | 通過 | RunApp "notepad.exe" |
| 94 | 左欄插入 | 其它命令#5 | 通過 | UserVar Var1=0 "設置內容" |
| 95 | 左欄插入 | 其它命令#6 | 通過 | SetSimMode 0 |
| 96 | 左欄分類 | 插件命令標題展開/收合 | 通過 |  |
| 97 | 左欄插入 | 插件命令#1 | 通過 | Call Plugin.Color.ColorToRGB(16進制顏色,R,G,B) |
| 98 | 左欄連結 | 如何選擇模擬方式 | 通過 | 模擬方式說明已顯示在底部幫助 |
| 99 | 左欄連結 | 如何使用鍵盤命令 | 通過 | 課程0 |
| 100 | 左欄連結 | 例子 | 通過 | 課程0 |
| 101 | 左欄連結 | 如何使用滑鼠命令 | 通過 | 課程0 |
| 102 | 左欄連結 | 例子 | 通過 | 課程0 |
| 103 | 左欄連結 | 如何使用控制命令？ | 通過 | 課程1 |
| 104 | 左欄連結 | 例子 | 通過 | 課程0 |
| 105 | 左欄連結 | 如何使用圖形/顏色命令？ | 通過 | 課程3 |
| 106 | 左欄連結 | 例子 | 通過 | 課程0 |
| 107 | 左欄連結 | 如何使用其他命令？ | 通過 | 課程0 |
| 108 | 左欄連結 | 例子 | 通過 | 課程0 |
| 109 | 左欄連結 | 如何使用插件命令？ | 通過 | 課程4 |
| 110 | 左欄連結 | 例子 | 通過 | 課程0 |
| 111 | 左欄radio | #1 | 通過 | 保存當前滑鼠所在的位置  |
| 112 | 左欄radio | #2 | 通過 | 恢復上次保存的滑鼠位置  |
| 113 | 左欄radio | #3 | 通過 | 鎖定滑鼠位置  |
| 114 | 左欄radio | #4 | 通過 | 解除滑鼠鎖定  |
| 115 | 左欄radio | #5 | 通過 | 跳轉到標記  |
| 116 | 左欄radio | #6 | 通過 | 調用副程式  |
| 117 | 左欄radio | #7 | 通過 | 標 記  |
| 118 | 左欄radio | #8 | 通過 | 副程式  |
| 119 | 左欄滑鼠 | 查詢滑鼠代碼（11 | 通過 | 項全對）  |
| 120 | 左欄其它 | 運行程式瀏覽... | 通過 | "/tmp/list14d_k5eyi7va/附件圖.bmp" |
| 121 | 左欄插件 | 切換分類同步參數欄 | 通過 | 16進制顏色,R,G,B -> 16進制顏色,R,G,B |
| 122 | 左欄插件 | 插入插件命令 | 通過 | ['Call Plugin.Color.ColorToRGB(16進制顏色,R,G,B)'] |
| 123 | 全部命令 | 搜索命令（無結果提示） | 通過 | 搜索「不存在的命令xyz」：沒有符合的命令 |
| 124 | 全部命令 | 搜索命令（有結果） | 通過 | 搜索「Delay」：1 個命令 |
| 125 | 全部命令 | 插入→（未選提示） | 通過 | 請先在全部命令樹選擇一個命令再插入 |
| 126 | 全部命令 | 鍵盤參數插入（次數 | 通過 | abc 不插入）  |
| 127 | 全部命令 | 鍵盤參數插入（正常） | 通過 | KeyPress "A",2 /  |
| 128 | 中央 | 普通檢視 | 通過 |  |
| 129 | 中央 | 原始檔案檢視 | 通過 |  |
| 130 | 中央 | 搜索副程式跳轉 | 通過 | 1.0 |
| 131 | 中央 | 搜索副程式（無結果提示） | 通過 | 找不到符合「不存在」的副程式 |
| 132 | 中央側欄 | down | 通過 | 第 1 行已下移 |
| 133 | 中央側欄 | up | 通過 | 第 2 行已上移 |
| 134 | 中央側欄 | delete | 通過 | 已刪除第 1 行 |
| 135 | 中央側欄 | breakpoint | 通過 | 已設置第 1 行中斷點 |
| 136 | 中央側欄 | cut | 通過 | 已刪除第 1 行 |
| 137 | 中央側欄 | copy | 通過 | 已刪除第 1 行 |
| 138 | 中央側欄 | paste | 通過 | 已貼上到第 1 行之後 |
| 139 | 中央側欄 | comment_add | 通過 | 第 1 行已增加注釋 |
| 140 | 中央側欄 | comment_del | 通過 | 第 1 行已刪除注釋 |
| 141 | 中央側欄 | undo | 通過 | 已復原 |
| 142 | 中央側欄 | redo | 通過 | 沒有可重做的編輯 |
| 143 | 中央側欄 | align | 通過 | 自動縮進完成（已去除空行） |
| 144 | 中央側欄 | smartfix | 通過 | 智慧糾錯：無需糾錯 |
| 145 | 中央側欄 | goto（開跳轉對話框） | 通過 |  |
| 146 | 跳轉對話框 | Go（abc | 通過 | 錯誤提示）  |
| 147 | 跳轉對話框 | Go（第2行） | 通過 |  |
| 148 | 中央側欄 | find（開查找對話框） | 通過 |  |
| 149 | 查找對話框 | 查找下一個（空字提示） | 通過 |  |
| 150 | 查找對話框 | 查找下一個 | 通過 | 1.0 |
| 151 | 查找對話框 | 關閉 | 通過 |  |
| 152 | 中央側欄 | replace（開替換對話框） | 通過 |  |
| 153 | 替換對話框 | 全部替換（保留游標行） | 通過 | Wait 100 / Wait 200 / x = 1 /  |
| 154 | 替換對話框 | 關閉 | 通過 |  |
| 155 | 圖釘 | 左欄📌收合 | 通過 |  |
| 156 | 圖釘 | 左欄重開連結 | 通過 |  |
| 157 | 圖釘 | 右欄📌收合 | 通過 |  |
| 158 | 圖釘 | 右欄重開連結 | 通過 |  |
| 159 | 右欄icon條 | #1 | 通過 | 右側屬性欄已展開 |
| 160 | 右欄icon條 | #2 | 通過 | 右側屬性欄已展開 |
| 161 | 右欄icon條 | #3 | 通過 | 腳本屬性已刷新 |
| 162 | 右欄icon條 | #4 | 通過 | 請先在腳本屬性選取一項 |
| 163 | 右欄icon條 | #5 | 通過 | 目前沒有選取的屬性 |
| 164 | 右欄屬性樹 | 分組列雙擊展開/收合 | 通過 |  |
| 165 | 右欄屬性樹 | 編輯選取（無選取提示） | 通過 | 請先在腳本屬性選取一項 |
| 166 | 右欄 | 腳本說明分頁 | 通過 |  |
| 167 | 右欄 | 腳本屬性分頁 | 通過 |  |
| 168 | 底欄 | 紅×收合 | 通過 |  |
| 169 | 底欄 | 重開（調試列還原） | 通過 |  |
| 170 | 底欄分頁 | 幫助 | 通過 |  |
| 171 | 底欄分頁 | 腳本資訊 | 通過 |  |
| 172 | 底欄分頁 | 調試資訊 | 通過 |  |
| 173 | 底欄分頁 | 變數查看 | 通過 |  |
| 174 | 底欄 | [我知道了，以後不必提示] | 通過 |  |
| 175 | 底欄 | 重新顯示幫助 | 通過 |  |
| 176 | 選單 | 普通語句選單MENU158 | 通過 | ['語句下移', '語句上移', '語句刪除', '剪下', '複製', '貼上', '列印'] |
| 177 | 普通語句選單MENU158 | 語句下移 | 通過 | 第 2 行已下移 |
| 178 | 普通語句選單MENU158 | 語句上移 | 通過 | 第 2 行已上移 |
| 179 | 普通語句選單MENU158 | 複製 | 通過 | 第 2 行已上移 |
| 180 | 普通語句選單MENU158 | 貼上 | 通過 | 已貼上到第 2 行之後 |
| 181 | 普通語句選單MENU158 | 列印 | 通過 | 已貼上到第 2 行之後 |
| 182 | 選單 | 行號選單MENU139 | 通過 | ['語句下移', '語句上移', '語句刪除', '設置中斷點', '剪下', '複製', '貼上', '列印'] |
| 183 | 行號選單MENU139 | 語句下移 | 通過 | 第 2 行已下移 |
| 184 | 行號選單MENU139 | 語句上移 | 通過 | 第 2 行已上移 |
| 185 | 行號選單MENU139 | 複製 | 通過 | 第 2 行已上移 |
| 186 | 行號選單MENU139 | 貼上 | 通過 | 已貼上到第 2 行之後 |
| 187 | 行號選單MENU139 | 列印 | 通過 | 已貼上到第 2 行之後 |
| 188 | 選單 | 原始檔案選單MENU214 | 通過 | ['選擇所有', '剪下', '複製', '貼上', '復原', '重做', '全部展開', '全部折疊', '批註', '查找', '查找並替換', '列印' |
| 189 | 原始選單 | 選擇所有 | 通過 | 已貼上到第 2 行之後 |
| 190 | 原始選單 | 全部展開 | 通過 | 目前沒有折疊的區塊 |
| 191 | 原始選單 | 全部折疊 | 通過 | 沒有可折疊的區塊 |
| 192 | 選單 | 錄製選項MENU159三項 | 通過 | ['記錄鍵盤操作', '記錄滑鼠點擊', '記錄滑鼠移動軌跡'] |
| 193 | 錄製選項 | 記錄鍵盤操作 | 通過 |  |
| 194 | 選單 | 設置界面MENU447三項 | 通過 | ['使用按鍵精靈製作界面', '選擇OCX界面...', '沒有設置界面'] |
| 195 | 設置界面選單 | 沒有設置界面 | 通過 | 沒有設置界面 |
| 196 | 對話框 | 批註（DIALOG375） | 通過 |  |
| 197 | 批註對話框 | 刪除批註（不存在不關窗） | 通過 |  |
| 198 | 批註對話框 | 清空內容 | 通過 |  |
| 199 | 批註對話框 | 對所有腳本有效 | 通過 |  |
| 200 | 批註對話框 | 高亮色票 | 通過 |  |
| 201 | 批註對話框 | 確定 | 通過 |  |
| 202 | 對話框 | VB | 通過 | Script生成器（DIALOG202）  |
| 203 | VBS生成器 | 分類:定義一個變數 | 通過 |  |
| 204 | VBS生成器 | 分類:查看常用的常量 | 通過 |  |
| 205 | VBS生成器 | 分類:使用系統內置的函數 | 通過 |  |
| 206 | VBS生成器 | 分類:使用系統內置運算子 | 通過 |  |
| 207 | VBS生成器 | 生成! | 通過 | >>  |
| 208 | VBS生成器 | 放 | 通過 | 棄  |
| 209 | VBS生成器 | 確 | 通過 | 定（插入） Dim 變數名 /  |
| 210 | 對話框 | 參數表單（FindColor） | 通過 |  |
| 211 | 參數表單 | 確定 | 通過 | FindColor 0,0,1024,768,"0000FF",intX,intY /  |
| 212 | 分頁列 | ◀（邊界提示） | 通過 | 分頁列已在最左 |
| 213 | 分頁列 | ▶ | 通過 | 分頁列已在最右 |
| 214 | 分頁列 | 關閉其他分頁取消還原原分頁 | 通過 | (False, 3, 3) |
| 215 | 分頁列 | 分頁×關閉 | 通過 |  |
| 216 | 屬性表單 | 套用屬性 | 通過 | 已關閉分頁：我的腳本3 |
| 217 | 屬性表單 | 勾選#1 | 通過 |  |
| 218 | 屬性表單 | 勾選#2 | 通過 |  |
| 219 | 屬性表單 | 勾選#3 | 通過 |  |
| 220 | 工具列 | 保存退出（關閉編輯器） | 通過 |  |

## 測試與截圖

- `xvfb-run -a -s "-screen 0 1600x1200x24" python3 evidence/test_list14d.py` → exit 0，按鈕 220/220、檢查失敗 0。
- 迴歸：`test_list10.py` PASS 160/160；`test_insert_buttons.py` 僅 1 項舊預期失敗（FindPicEx 透明色由空字串改表單顏色，見第 21 項），其餘通過，插入延遲 42.3ms。
- 截圖 `evidence/screenshots_step16/audit16_list14d_01_main.png` 至 `_13_propsform.png`（主畫面/調試/附件/學習中心/左欄/全部命令/中央/批註/VBS/參數表單/分頁/屬性表單）。
- 測試後專案無殘留 qmacro.ini/qmacro_py.ini（備份還原機制）。

## 未驗證/範圍外異常

- picker（抓抓）/錄製/設計器/神盾內部按鈕屬 `qm_tools.py`/`qm_designer.py`/`qm_shield.py`，本輪只驗編輯器入口鈕開窗，內部未逐顆；設計器「預覽」探索時曾掛住，未再 invoke。
- 神盾六型啟用/註冊綁定有副作用，只驗選單清單，未實際啟用。
- 視窗選單「最小化/關閉」未 invoke（Xvfb 圖示化/關窗），只查存在；保存退出已實測關窗。
- Windows 真機未驗證：熱鍵、最大化/最小化真 WM、picker/錄製硬體、托盤、DPI、真檔案對話框。
- 圖釘收合、滑鼠形狀方式1、左欄連結對映、屬性分組雙擊為推定（已明標），待 chang 實玩/原版證據確認。
- 主視窗「製作簡單遊腳本」入口未接線（範圍外），編輯器發佈選單已接。

## 反編譯修正清單15（Step16，版號不動，共140項）

讀取方式：系統性掃描本 README 全部標題（464 個）＋精讀支援度/語法支援度/清單14 與未驗證段，各工人探測重現後才修。實質修正 140 項（驗證項另計不灌水）：A 引擎/插件/格式 28（一般26＋F10專項2）、B 主視窗/編輯器 38（一般31＋F10專項7）、C 抓抓/錄製/設計器/附件/小精靈/神盾/Win32 41（一般32＋F10專項9）、D 文件/打包 21、E 原版提示音還原 12。以下逐項附問題/證據/修法/驗證（各工人報告原文併入）。

### F10 網友回報結論（第一優先）
錄製「我的腳本1.Q」按 R＋延時2000、啟動 F10/中止 F12/循環到按中止/禁止重複=是，按 F10 沒反應。根因鏈：新建/錄製未保存腳本不在主視窗清單、全域熱鍵未註冊；範例 Enable=0 未勾「有效」不註冊；編輯器右側屬性原無「有效」列無從判斷。已補有效列、保存/調試/啟動/已運行/暫停/多支同熱鍵提示、RegisterHotKey 失敗回報、收到熱鍵與送鍵日誌。範例 Enable 維持 0 未改。Windows 真機全域熱鍵/F10 選單鍵/遊戲收鍵未驗證。

### 原版提示音結論
原版靜態反編譯（上傳 rar 沙盒解壓、PE 解析、capstone，原版未執行）：無音檔/WAVE 資源，提示音為 KERNEL32!Beep，啟動 1000Hz/暫停 300Hz/停止 500Hz/全局中止 700Hz，皆 100ms；開關 qmacro.ini [General] HotkeyBeep 缺鍵預設 1（開）。已照參數還原（Windows 同 API），按鈕/自然結束/編輯器/小精靈為明標一致性追加。真機聽感未驗證。

### 清單15 workerA 逐項
# 清單15 工人A（引擎/插件/格式）報告 — Step16 版號不動

範圍：只改 `qm_engine.py`、`qm_plugins.py`、`qm_script.py`、`qm_translate.py`
（`qm_commands.py` 本輪盤點未需改）。未改 README、未 commit/push。
證據/測試全在 `~/workspace/anjian9_evidence/workerA/`，未放 test/截圖進專案。
不宣稱腳本 100% 通用、不宣稱 Windows 真機驗證（Linux mock 實跑）。

盤點方式：grep README 全部 464 個標題（`readme_headings.txt`），精讀支援度
（README 345–814 行）、語法支援度（815–985 行）、清單14（6553 行起，含
14C 引擎/插件/格式 136 項與未驗證段 7155–7167 行）。探測腳本
`probe1.py`–`probe14.py`、`probe_priority.py` 實跑重現後才修；
回歸測試 `test_workerA.py`（修前 52 PASS/10 FAIL 起逐步，修後
**62 PASS / 0 FAIL**）、`regression.py`（61 範例語法+.Q 往返 61/61、
插件插入翻譯未譯 0、命令插入語法錯誤 0、安全範例 mock 實跑 OK）。

**實質修正：26 項（A15+B4+C3+D4）＋優先回報修正 2 項（單獨計數）＝28 項。**
驗證項不計入修正數；同一修法不拆項（A1 涵蓋五種參數情境只計 1 項，
C1 九個標籤計 1 項，A3/A4 各為不同程式路徑分別計）。

---

## 優先回報（單獨計數，2 項）：網友「我的腳本1.Q」按 F10 沒反應

腳本形式：錄製 `KeyPress "R", 1`＋`Delay 2000`、循環到按中止鍵
（Repeat Type=1，README 2132/2163 行證據）、禁止重複運行=是
（RunOnce=1，README 1208 行）、BeginHotkey=121（F10）。

逐項核查結果（`probe_priority.py` 實跑，Linux Backend mock）：

1. **引擎實跑真的送鍵**：`KeyPress "R", 1` → backend actions
   `[('key_press', 82, 1)]`（VK_R=82）；`"r"` 小寫、數字 82、
   KeyDown/KeyUp 形式皆正確。Delay 2000 實測 2.01 秒。
2. **循環模式解析**：`[Repeat] Type=1/Number=1` parse/save 往返不遺失；
   循環執行本身在 runner/主視窗層（非本工人檔案），引擎單輪執行正確。
3. **禁止重複/已運行回報**：同引擎執行中再 `run()` 原只拋
   `QMError 腳本已在執行中` 無日誌 → 修 P2（下）。
4. **KeyPress 時序**：backend（qm_win32，非本工人檔案，唯讀核查）
   普通模式已有按住 10ms＋間隔 10ms，H/S 有隨機按住延遲；
   無原版證據可再調整時序數值，不自創。改以 P1/P2 診斷面處理。
5. **.Q 保存往返**：Enable=1/BeginHotkey=121/StopHotkey=123/
   RunOnce=1/Repeat Type=1 存讀完全一致，不遺失。
   注意：專案內範例「我的腳本1.Q」現況 Enable=0、Repeat Type=0
   （本輪未改範例 Enable）；若網友是錄製進該範例檔後保存，
   Enable=0 會保留、F10 不啟動是符合 Enable 語意的——
   **轉交主視窗工人**：F10 按下但腳本 Enable=0 或 RunOnce 已運行時，
   應給狀態列提示，不要靜默沒反應（本工人檔案範圍外）。

| 編號 | 問題 | 證據 | 修法 | 驗證 |
|---|---|---|---|---|
| P1 | 鍵名寫錯時 `KeyPress "NoSuchKey",1` 洩漏 Python ValueError（UI 可能只見無反應） | 實跑重現；command.ini KeyPress 格式（README 384 行） | qm_engine `_make_key_command` 包 parse_key，改繁中 QMError 帶行號 | test P1_keypress_bad_name、P1_keydown_bad_name PASS；P0_keypress_R_actions PASS |
| P2 | 禁止重複運行再啟動無日誌、只拋例外 | 實跑：執行中二次 run 無 trace；README 1208 行 RunOnce 語意 | qm_engine `run()` 重入時先 `_trace` 診斷「腳本已在執行中，禁止重複運行…請先按中止熱鍵停止」（文案推定）再拋 QMError | test P2_reentry PASS；probe_priority 實跑 trace 出現 |

未宣稱真機驗證：F10 全域熱鍵、真實送鍵到遊戲視窗皆需 Windows 真機。

---

## A 引擎 qm_engine.py（15 項）

| 編號 | 問題 | 證據 | 修法 | 驗證（test_workerA） |
|---|---|---|---|---|
| A1 | **函數作參數被呼叫兩次**：`TracePrint F()`、Len(F())、G(F())、插件/方法參數皆副作用加倍（n=2） | 實跑重現；VBScript 語意（README 815–985 語法表） | `_is_indexable` 原 `_eval(callee)` 判斷索引會先呼叫函數；改只查變數表不求值 | A1_* 五情境＋陣列索引/ByRef 回歸 PASS |
| A2 | ByVal 陣列淺複製，巢狀陣列與呼叫端共享 | 實跑；README 859 行陣列賦值複製 | `_call_proc` ByVal 改 `copy_array` 深複製 | A2_byval_nested PASS |
| A3 | Inf/NaN 洩漏 Python 例外：CDbl("1e400")/CDbl("NaN")/1e400 字面值/1e308*10 | 實跑 OverflowError/ValueError 英文 | `to_number`/`_fmt_number`/算術結果非有限值改繁中 QMError 溢位（錯誤形式推定） | A3_* 四項 PASS |
| A4 | 日期溢位洩漏：CDate(10000000)、DateAdd("yyyy",10000,...) | 實跑 OverflowError/ValueError | `_parse_date` 數字序號與 DateAdd 包溢位改 QMError | A4_* PASS |
| A5 | TypeName(缺省 Optional) 外洩內部類名 `_Missing`、VarType 回 12 | 實跑；VBScript Error 子型別（推定標準語意） | TypeName→"Error"、VarType→10（vbError） | A5_* PASS |
| A6 | LoadPicture 回路徑字串：Set p=LoadPicture 報錯、檔案不存在不報錯 | 實跑；README 793 行 VBS 函數表含 LoadPicture | 回 `_Picture` 物件（TypeName=Picture），缺檔 QMError（推定形式） | A6_* PASS |
| A7 | FSO GetBaseName(".txt") 回 ".txt"、GetFileName("C:\") 回 "C:" | 實跑；FSO 語意（README 567 行清單8 FSO，推定） | 主檔名以最後一點切分；磁碟根目錄檔名回空字串。GetParentFolderName 探測正確未改（測試字串跳脫誤判，已更正） | A7_* PASS |
| A8 | Erase 後動態陣列 IsArray 回 False | README 856 行 Erase 動態 IsEmpty=False；VBScript 語意 | IsArray 對 _ErasedArray 回 True（UBound 仍報錯） | A8 PASS |
| A9 | String(3,True) 洩漏 chr(-1) ValueError | 實跑 | 字元碼驗證 0~65535 改 QMError | A9 PASS |
| A10 | InStr(True,"abc","b") 以 int(True)=1 當起始位置（Mid/Left 皆 -1 報錯，不一致） | 實跑；True=-1（README 920 行） | InStr/InStrB 起始位置改 `_bankers_int`（True=-1 報錯） | A10_* PASS |
| A11 | FormatNumber/Percent/Currency 三態參數 2/5 等默默接受 | 實跑；VBScript vbUseDefault=-2/vbTrue=-1/vbFalse=0（推定） | `_format_number` 驗證三態只收 -2/-1/0 | A11_* PASS |
| A12 | Dictionary 以陣列為鍵洩漏 TypeError: unhashable | 實跑 | `_Dictionary._key` 陣列/物件鍵改 QMError | A12 PASS |
| A13 | TextStream 寫入模式 Column 恆回 1（寫 abc 後應 4） | 實跑；TextStream 語意（清單8） | 追蹤寫入欄位位置 `_col` | A13 PASS |
| A14 | WshShell Environment：e.Item("X")="1" 賦值失敗、e.Remove 洩漏 IndexError | 實跑；WSH WshEnvironment（推定標準語意） | _Env 補 Item 讀寫/Remove/Count/Length＋引擎索引屬性賦值 `qm_set_indexed` | A14 PASS |
| A15 | ADODB.Stream Charset 未知編碼默默退 UTF-8 | 實跑；清單8 ADO（README 5715 行起） | Charset 設定時 codecs.lookup 驗證，未知報 QMError（推定） | A15 PASS |

## B 腳本格式 qm_script.py（4 項）

| 編號 | 問題 | 證據 | 修法 | 驗證 |
|---|---|---|---|---|
| B1 | 附件子目錄路徑遺失：sub/b.bin 存讀變 b.bin、同名互蓋 | 實跑往返；.Q [Attachment] base64 zip（qm_script 檔頭格式） | `_unzip_b64` 保留相對路徑，僅剝 ../ 防穿越 | B1 PASS |
| B2 | Description 等單行欄位含換行可注入偽造鍵（Evil=1 進 General） | 實跑往返 | save_q 單行欄位換行壓空白 | B2 PASS |
| B3 | [Relative] 往返不穩定：原檔無 Relative，存讀一輪 extra 多出 Relative | 實跑往返 | parse 時比照存檔形式補齊 Relative extra | B3 PASS；61 範例往返 regression PASS |
| B4 | vk_name 顯示名不可反解析：左鍵/右鍵/鍵碼NN，Ctrl+左鍵 解析回無熱鍵 | 實跑 1–254 全掃；清單9 熱鍵 round-trip 慣例 | parse_key 接受 _DISPLAY 顯示名與「鍵碼NN」 | B4 PASS |

## C 普通檢視翻譯 qm_translate.py（3 項）

| 編號 | 問題 | 證據 | 修法 | 驗證 |
|---|---|---|---|---|
| C1 | Now/Date/Time/Timer/Eval/ScriptEngine* 賦值右側誤譯「設定變數 x = Now()」 | 實跑；README 786–793 行 VBS 90 函數、清單10 標籤（推定用語） | 補 _VBS_FUNCTIONS 九標籤 | C1_* PASS |
| C2 | LogStart/LogStop/StopThread/PauseThread/ContinueThread/BeginThread 無雙擊參數表單 | 實跑 parse_editable=None；command.ini 格式（README 495–504 行） | 補 parse_editable/build_editable 六種（標題推定） | C2_* 往返 PASS |
| C3 | 命令庫插入模板「End/Exit 關鍵字配對」普通檢視回原文未譯 | 實跑；command.ini [End]/[Exit]（README 458/464 行） | translate_line 補譯 | C3 PASS |

## D 插件 qm_plugins.py（4 項）

| 編號 | 問題 | 證據 | 修法 | 驗證 |
|---|---|---|---|---|
| D1 | 插件字串參數傳 Null/陣列以 Python repr 默默運算（Md5String(Null) 雜湊內部字串、SetCLB(陣列) 變 "[1]"） | 實跑；插件簽名（README 507–783 行） | `_str` 對 Null/陣列/物件改 PluginError 型別不符 | D1_* PASS |
| D2 | File.WriteINI 小節含換行/] 注入偽造小節 [Evil]，寫後讀不到 | 實跑 | 小節/鍵含換行括號等號明確 PluginError 不寫入；值換行壓空白 | D2 PASS |
| D3 | File.OpenFile(資料夾) 洩漏 Errno 英文＋絕對路徑 | 實跑；File.ini（README 533–561 行） | 資料夾/OSError 改繁中 PluginError（推定形式） | D3 PASS |
| D4 | 插件數值參數 Inf 洩漏英文例外（Window.Move(0,1e308*10,0)） | 實跑 | `_num` 非有限值回預設、`_str` Inf 報 PluginError | D4 PASS |

---

## 探測正確、未改（節錄）

- VBS Null 傳播（Len/Trim/Abs/比較/三值邏輯 IsNull 皆 True，README 976 行 B3）、
  Mod/整除負數、^ 左結合、銀行家捨入、DateSerial 進位、Dictionary 缺鍵
  Item 建鍵、RegExp、FSO 基本、Class Private/Default/Terminate、
  On Error/Err.Raise、Optional/ParamArray、ReDim Preserve 限制。
- 插件：Md5、Color BGR、File INI/句柄、Sys GetDir 代碼（3=桌面為既有
  擴充已明標）、Window 句柄 0 回 0/空、Office OpenXls 缺檔建新活頁
  （既有降級設計）、插件缺參數寬容（清單2 慣例）皆未改。
- .Q：61 範例往返、未知區段/鍵、Comment 尾點、GBK/Big5/BOM 解碼、
  UserVar 各形式、附件（修 B1 後）皆正確。
- 翻譯：插件插入 182 項全有譯、命令插入語法全過、editable 既有種類往返正確。
- Win 修飾鍵熱鍵（Win+R）不支援：MENU 209 只有 Shift/Ctrl/Alt（qm_script
  註解證據），不自創。
- GetRef 引擎已實作（README 793 行稱未實作，文件與程式不一致，未移除功能；
  建議父代理更新 README 時修正敘述，本工人不改 README）。

## 未解／降級（誠實清單）

- Windows 真機未驗證：F10 全域熱鍵觸發、真實送鍵、插件 Windows 行為、
  LoadPicture 真 Picture 物件成員、FSO 路徑語意細節皆 Linux mock 驗證。
- 推定項：A3/A4/A6/D3 錯誤形式、A5 Error 子型別、A11 三態驗證、
  A14/A15 物件語意、C1/C2 顯示用語、P2 診斷文案，皆已在程式註解明標。
- 優先回報根因未定案：引擎層送鍵/循環解析/往返皆正常，F10 沒反應
  最可能在主視窗熱鍵/Enable/RunOnce 提示層（轉交，見優先段第 5 點）
  或真機送鍵被目標程式忽略（時序無證據不調整）。
- QUI 多行值、Description 換行本身為單行格式限制：B2 只防注入，
  不宣稱多行往返保留。

## 改動檔案

- `qm_engine.py`（A1–A15、P1、P2）
- `qm_script.py`（B1–B4）
- `qm_translate.py`（C1–C3）
- `qm_plugins.py`（D1–D4）
- `qm_commands.py` 未改（盤點插入模板 469 項語法全過、翻譯缺口在 C3 已於 translate 層修）

### 清單15 workerB 逐項
# 清單15 工人B（主視窗／編輯器 UI）報告

版號不動 Step16。只改 `按鍵精靈9.py`、`qm_editor.py`、`qm_help.py`、`qm_icons.py`；未改 README/其他 .py，未 commit/push，未啟用神盾/註冊/開機啟動，未執行範例操作真實鍵鼠（Xvfb＋暫存目錄＋假引擎）。專案無 `qmacro.ini`/`qmacro_py.ini`/`Import.log` 副作用（回歸結束檢查皆 False）。

## 計數（誠實分開）

- 一般實質修正：**31 項**
- F10 網友回報專項修正：**7 項**（單獨列於下節，不重複計）
- 合計 **38 項**。驗證探測不計入修正數。

## F10 網友回報專項（7 項）

情境：錄製〈鍵盤〉按 R 1 次＋延時 2000ms，右側屬性啟動 F10/中止 F12/全部中止 F12/循環到按中止鍵/禁止重複=是/自動運行=否/沒有設置界面，按 F10 沒反應。

查證（probe2，Xvfb）：
1. 新建/錄製腳本 `path=None`、`Enable=1`，但未保存不在主視窗 `scripts` 內，全域熱鍵未註冊；切到遊戲按 F10 必然沒反應，原無提示（F3/F6）。
2. 編輯器 Toplevel 已綁 `<F10>`→`debug_run` 並 return "break"；子控件聚焦經 bindtags 觸發（F4），主視窗 root 不在編輯器 bindtags（F5）。Windows 選單鍵攔截未真機驗證。
3. 保存後 `on_saved→refresh→_register_hotkeys` 即時註冊，但僅 `Enable=1`；原右側屬性樹**無「有效」列**（F2），保存狀態只說「已保存」（F8）。
4. 多支同 F10 原同時註冊無警告（F10 證明 3 支）；已暫停＋禁止重複按啟動熱鍵原不提暫停（F11）。
5. 已啟動但遊戲沒收到 R：原無前台/延時/權限提示（F6/F7）。

修正：
- F-1 編輯器右側屬性「運行」組新增「有效 是/否」列，雙擊切換（`_edit_prop` 原已支援，僅缺列）。
- F-2 保存後狀態＋調試輸出明示有效/啟動熱鍵條件與勾選位置。
- F-3 F10 調試輸出自助判斷：未保存/未有效時編輯器可調試但遊戲中不會啟動；KeyPress 送往前台、第一下可能送到編輯器、延時內切遊戲、間隔太短、管理員權限相同。
- F-4 已運行/斷點暫停再按 F10 分別提示。
- F-5 註冊後偵測多支有效共用啟動熱鍵，狀態列提醒會同時啟動（不擅自停用）。
- F-6 已暫停＋禁止重複按啟動熱鍵，提示暫停/停止/繼續方式。
- F-7 主視窗啟動狀態加「按鍵送往前台視窗」，運行日誌加前台/Delay/間隔/權限提示。

驗證：regression RF1/RF2/RF3 PASS；截圖 `shot_editor_f10.png`、`shot_main_f10.png`。未改範例 Enable。Windows 全域熱鍵/選單鍵/遊戲接收未真機驗證。

## 一般實質修正（31 項）

| # | 問題 | 證據 | 修法 | 驗證 |
|---|---|---|---|---|
|1|主視窗製作簡單遊只彈未做|README:7194、7520|比照編輯器接 export_qmn，STRING62128/62129，明說自有未加密不互通，取消/失敗提示|R1 產 qmn|
|2|VERSION/ABOUT 殘留 Step14|README:1、78|改 Step16|R2|
|3|無選取可改屬性|probe1|入口擋下＋提示|R3|
|4|刷新覆寫未保存屬性|probe1|同路徑 dirty 不覆寫|R4|
|5|說明編輯不標 dirty|probe1|綁 Modified（載入 guard）|R5|
|6|循環次數 abc 靜默變1|probe1|驗證正整數警告|R6|
|7|啟動/中止同熱鍵照存|probe1|查同鍵，STRING62153 同義（推定）|R7|
|8|全部有效保存失敗靜默|probe1|還原 Enable＋彙總錯誤|R8|
|9|保存載入失敗靜默|probe1 延伸|錯誤對話框|R9|
|10|保存所有謊報屬性已保存|probe1|回傳 bool 列入 failed|R10|
|11|開最近載入失敗靜默|probe1 延伸|錯誤對話框|R11|
|12|script_dir 為檔案 refresh 崩潰|probe1|捕捉 OSError 提示|R12|
|13|尾斜線根目錄腳本消失|probe1|normpath|R13|
|14|導入終止少報未處理數|probe1|一併計略過|R15|
|15|嚮導 xxx.Q 變 xxx.Q.Q|靜態|去尾 .Q|編譯|
|16|設置驗證前已改 settings|靜態|驗證提前、熱鍵先收集|編譯|
|17|壞顏色開設置崩潰|probe1|驗證 #RRGGBB 退黑|編譯|
|18|主題重建銷毀編輯器|probe1|跳過 Toplevel|R18|
|19|刪分類狀態不一致|probe1|顯示未分類一致|R19|
|20|編輯器存 .Qe 明文|probe2 E1|QM-PY-ENCRYPTED-1 封裝|probe2+編譯|
|21|insert_code("") 崩潰|probe2 E2|空語句提示|RE1|
|22|delete_line 超 EOF 謊報|probe2 E3|範圍檢查|RE2|
|23|附件釋放路徑穿越|probe2 E4|basename|RE3|
|24|附件空名刷新崩潰|probe2 E5|未命名顯示|RE4|
|25|屬性樹刷新丟選取|probe2 E6|還原選取|編譯|
|26|props icon 被註解|probe2 E7|interface 原廠圖|RE5|
|27|貼空剪貼簿插入空行|probe2 E8|空提示不插入|編譯|
|28|move_line 丟尾換行/斷點|probe2 E9|保留＋交換|編譯|
|29|命令庫名 .qml 隱藏檔|靜態|空名警告|編譯|
|30|qm_help frozen 寫 _MEIPASS|靜態|寫 exe 旁|編譯|
|31|23 支原廠圖 base64 文字載入失敗|檔案查證|qm_icons data= 載入原圖|RE5+截圖|

## 測試

- probe1：21/26 缺陷重現。probe2：21/21。regression：**24/24 PASS**。py_compile 四檔 OK。
- 截圖分開：`shot_editor_f10.png`、`shot_main_f10.png`。

## 未驗證

Windows 真機全域熱鍵/F10 選單鍵/遊戲接收/管理員權限未驗證；原版 qmn 不互通（UI 已明說）；壞.Q 實際可解析，載入失敗以 qs=None 驗證。

### 清單15 workerC 逐項
# 清單15 工人C 報告（抓抓/錄製/設計器/附件/小精靈/神盾/Win32 + F10回報）

版號不動 Step16。只改 `qm_tools.py`、`qm_designer.py`、`qm_runner.py`、`qm_shield.py`、`qm_win32.py`；未改 README/其他 .py，未 commit/push。未真的啟用神盾/註冊綁定/開機啟動/DACL/看門狗（只驗選單清單、註冊窗、純函式安全路徑）；未執行範例操作真實鍵鼠（合成事件/mock）；範例 Enable 未改（仍 0）。Windows 真機未驗證，不宣稱。

證據掃描：README 全部標題＋清單14（14a 抓抓/錄製、14b 設計器/小精靈/神盾、14d 未驗證段 README:7513-7520「設計器預覽曾掛住、內部按鈕未逐顆、神盾只驗選單」）。待決未拍板：捲軸拇指 3px vs 12px、設計器切界面頁縮放——本輪未改此二決策面。

實跑探測（修前）：`probe_preview.py`（預覽 Esc/Return 無效、父窗 withdrawn 時表單 viewable=0 卻 grab、None/死 parent 崩潰、重入疊 2 modal）、`probe2.py`/`probe3.py`（純函式邊界崩潰清單）、`probe4.py`（GUI：UiBridge 關閉後呼叫掛住、死 parent 入口 TclError、神盾註冊窗無 Esc、set_design 崩潰、抓抓 64 鈕盤點）。修後驗證：`test_list15c.py` Xvfb **PASS 84 / FAIL 0**；截圖 `screenshot_list15c.png`（設計器 605×246）、`screenshot_picker.png`、`screenshot_runner_f10.png`。

計數（誠實分組，不逐函式灌水）：一般修正 **32 項**＋F10 回報專項 **9 項**＝**41 項**。推定明標於各項。

## 一般修正 32 項

### 設計器 qm_designer.py
1. **預覽掛住根因修復**（README:7515）：`preview()` 為 modal `wait_window+grab_set`，原無 Esc、無重入守衛、父窗不可見時表單跟著不可見卻抓走輸入、None/死 parent 崩潰，看起來整支掛住。修：`_SetupForm` 補 Esc 取消＋置前/焦點＋grab 失敗不崩；`show_setup_form` 父窗不可見/已死改無 parent 建立並置前、wait 於表單本身；`preview()` 重入回報不疊 modal、空設計父窗不可見時只給狀態不開不可見 modal。驗證：Esc 關閉、重入只剩 1 modal、withdrawn 時 viewable=1、None/dead parent 可開可 Esc（test PASS）。
2. **損壞 QUI 不崩**：`parse_design` controls/options 非清單原 TypeError、options dict 取鍵冒充選項、props 巢狀值字串化。修：型別守衛退空清單、props 只留純量。
3. **apply_design 不靜默清空**：非法 design/controls 原清空既有界面設計。修：回 False 保留原設計，成功回 True。
4. **表單值/事件轉換守衛**：`form_values_to_code` int 鍵/非 dict 崩潰、`prepare_run_code` `_events` 字串逐字拆致事件永不命中、`format_captured_hotkey(None)` 崩潰、`_q_literal(bytes)` 寫出 `b'...'`。修：守衛＋bytes 解碼。
5. **set_design 缺鍵不崩**：`set_design(None/{title})` 原 AttributeError/KeyError。修：合併 DEFAULT_DESIGN、controls/尺寸正規化。
6. **圖像控件大 BMP 假死**：預覽 BMP 逐像素 Python 迴圈轉換。修：切片賦值 C 速度轉換＋大圖 subsample 至控件尺寸附近。
7. **新建腳本對話框入口**：死/None parent 崩潰、無 Esc、grab 失敗崩潰。修：parent 守衛＋Esc＋grab 容錯。

### 抓抓/錄製/附件/小精靈 qm_tools.py
8. **UiBridge 關閉掛住**：`close()` 只設旗標，等待中引擎執行緒 `event.wait()` 永不醒；關閉後呼叫仍排佇列永等。修：close 排空喚醒、已關閉直接回預設、輪詢等待防競態；msgbox buttons inf 崩潰、trace/show_tip 關閉後行為一併修。
9. **文字對話框/滾輪**：`show_text_dialog` 死 parent/width 字串崩潰；`bind_wheel_scroll` delta=0 誤捲向下、canvas 已死崩潰。修：`_live_parent`/`_safe_int` 守衛。
10. **HotkeyCapture/UserVar 入口**：vk=inf Overflow 崩潰、mod 未遮罩；`ask_uservars` 死 parent 崩潰。修：數值正規化＋parent 守衛＋grab 容錯。
11. **顏色/BMP 解析**：`_bgr_to_rgb("ZZZ")` ValueError、`"FF"` 錯位變紅；`_parse_bmp_simple` 截斷資料 IndexError、超大圖巨量配置。修：只接受 6 位 hex 退黑、截斷/過大明確 ValueError。
12. **抓抓置頂還原**（清單14a 第30項後續）：關閉原無條件把主窗 topmost 設 False，主窗原本置頂也被取消。修：開啟時記錄原狀態、關閉還原；死 parent 入口不崩。抓抓 64 鈕盤點（Xvfb）。
13. **錄製異常事件**：`_events_to_code` 遇 None/字串座標/壞時間/amount=inf 整段崩潰；`_on_event` 非 dict 在 hook 執行緒崩潰。修：逐事件守衛跳過異常、數值正規化（合成事件驗證，KeyPress/Wheel 正常產出）。
14. **qmn 匯出附件**：attachments 字串逐字當路徑、附件缺檔原始 FileNotFound、可執行附件可封入、輸出為目錄原始 IsADirectory。修：明確 ValueError/FileNotFound 訊息；可執行副檔名拒絕（STRING 61984，副檔名清單推定，README:5609）。
15. **qmn 匯入附件**：zip bomb 檢查在寫出腳本後才做（拒絕已留檔）、manifest script 子路徑找不到、同名附件靜默丟棄、可執行附件照解出。修：先檢查再寫、子路徑/檔名相容、同名加序號保留、exe 等不解出。
16. **小精靈命名/歷史**：`_elf_safe_name("CON.txt")` Windows 保留名未擋（原只擋無副檔名）；`package_history_*` 字串逐字拆；`_read_script_entry(123)` 原始 AttributeError。修：保留名含副檔名加底線、歷史字串視為單筆、條目型別明確報錯。
17. **打包不留壞包**：`make_package` auto 秒數 inf Overflow、history 字串逐字、extra_settings 不可序列化在 zip 寫一半才崩留壞包；`build_elf_package(out=None)` 產出 `None.zip`。修：秒數夾 0–3600（清單14b 第29項 README:6790）、開包前驗證、輸出路徑守衛。
18. **UserVar 解析**：`parse_uservars_safe(bytes/int)` 崩潰；`convert_uservar_value("inf")` Overflow。修：bytes 解碼、非字串轉字串、inf/nan 退預設。
19. **入口死 parent**：NewScriptDialog/PackageDialog/show_command_help 死 parent TclError（按鈕像沒反應）。修：`_live_parent` 守衛＋wait 於對話框本身。

### 小精靈 qm_runner.py
20. **關閉 join 守衛**：`join_threads` timeout 字串/inf/nan、threads 含不可雜湊/非執行緒崩潰或永等；`engine_child_threads` _threads 非 dict 崩潰；`shutdown_engine_threads` pairs 字串誤迭代。修：型別/逾時正規化。
21. **設定解析上限**：損壞 ini auto_run_seconds=999999 倒數像永不執行（製作端上限 3600，README:6790）；`resolve_elf_scripts` 非 dict 條目/inf selected 崩潰；`auto_run_plan` inf Overflow。修：夾 3600＋守衛。
22. **熱鍵去重/清單移動**：`dedupe_hotkey_specs` hid 字串比較崩潰、bool 冒充 id；`move_script_entry` float index 崩潰、entries 字串逐字、delta bool 當 1。修：型別守衛。
23. **製作/工作管理員入口**：死 parent 崩潰、config 非 dict、script_names 字串逐字、無 Esc、grab 失敗崩潰。修：守衛＋Esc。

### 神盾 qm_shield.py（未啟用，只驗安全路徑）
24. **純函式守衛**：`tier_of(list)` unhashable 崩潰；`watchdog_needs_respawn` 字串/負數；`should_restart` 未來時間戳永久計入上限使看門狗永不重啟；`sanitize_title(None)` 回 None。修：守衛、只計過去 window 內時間戳。
25. **狀態檔/pid**：`save_state` 序列化失敗留 .tmp 殘檔、state 非 dict；`pid_alive(10**30)` Overflow。修：失敗清 tmp、型別/範圍守衛。
26. **EngineGuard/Watchdog**：base_delay=inf 排程永不觸發；scheduler 拋例外使 _pending 卡住、次數被吃、永不再重啟；Watchdog relaunch=None 崩潰、poll 負值忙碌迴圈。修：inf 退預設、排程失敗回復次數可重試、命令/poll 正規化（下限 0.1s 推定）。
27. **控制器安全路徑**：`deactivate()` 成功回 None 與未啟動 False 無法區分；`mark_clean_exit/sync_running` 狀態檔/get_running 異常崩潰（關閉路徑）；`check_restore` running_scripts 字串逐字。修：回 True、例外容錯、型別守衛（未啟用神盾驗證，僅程式路徑）。
28. **選單/註冊窗**：`build_shield_menu` 死 parent/on_activate=None 崩潰；註冊窗死 parent 崩潰、無 Esc。修：守衛＋Esc；六型清單逐項驗證（未啟用/未綁定）。

### Win32 qm_win32.py
29. **後端數值正規化**：mouse_move/wheel/pixel/capture/window_*/beep/process 等參數為字串/inf/None 原 ValueError/Overflow 洩漏。修：`_safe_int` 統一正規化（字串數字寬容、bool/inf 退預設）。
30. **送鍵/文字/記憶體**：key_down/up/press vk 越界（Windows WORD 溢位/送錯碼）、`say_string(None)` 打出字面 "None"、clipboard_set(None) 存 "None"、run_app(None) 嘗試執行 "None"、process_write(str) TypeError、read/process_read 超大 size 巨量配置、fake_memory int 溢位。修：vk 限 1–254、None 退空、str 編碼、size 上限 16MB（推定）。
31. **熱鍵監聽器 id/stop**：`HotkeyListener.register` bool 冒充 id=1、float 截斷、inf Overflow；stop 不 join 留執行緒；`InputRecorder` callback None。修：id 型別守衛、stop join 清理、callback 守衛。
32. **HotkeyModeListener 守衛**：mode inf 崩潰、register id 型別同上、RegisterHotkey 後端未載入時 start 假裝 running。修：正規化＋last_error 明說＋running 回 False。

## F10 回報專項 9 項（單獨計數）

回報：網友「我的腳本1.Q」KeyPress R＋Delay 2000、啟動 F10/中止 F12/循環到按中止/禁止重複=是，按 F10 沒反應。核查結論（本檔案範圍）：最可能原因依序為 (a) Enable=0 未勾選「有效」（README:19 明載範例全部 Enable=0 預設未啟用熱鍵；主視窗註冊邏輯不在本範圍，需父代理轉交主視窗工人確認）、(b) RegisterHotKey 被其他腳本/程式佔用失敗但原靜默無回報、(c) 腳本已運行/暫停中禁止重複啟動原靜默、(d) 已送鍵但遊戲焦點/輪詢收不到。編輯器 Toplevel 聚焦下 F10 選單鍵綁定屬 qm_editor.py（不在本範圍，轉交）；RegisterHotKey/輪詢/hook 三模式本身不依賴焦點，F10 在 hook 模式走 WM_SYSKEYDOWN 已處理。

F1. **RegisterHotKey 失敗回報**（qm_win32）：`_sync` 原吞掉失敗。修：記錄 `registration_errors`＋`on_error(hid,vk,mod,err)` 回呼（含 GetLastError，1409=已被註冊）。
F2. **同 F10 衝突預檢**（qm_win32＋qm_tools）：同一 listener 兩 id 同 (vk,mod) 第二個必失敗，原靜默。修：註冊當下記錄 1409 衝突並回呼，保留先註冊者。
F3. **runner 註冊結果日誌**：原註冊成功/失敗皆無日誌。修：載入時輸出「全域熱鍵已註冊：啟動=F10、中止=F12…」、失敗經佇列輸出【熱鍵註冊失敗】含錯誤碼與處理方式、狀態列提示。
F4. **收到熱鍵日誌**：`_handle_hotkey` 原直接執行無痕跡。修：先輸出「收到啟動/暫停/中止熱鍵」，證明監聽有觸發；未知 id 亦留日誌。
F5. **已運行/暫停禁止重複提示**：`run()` 執行緒存活原靜默 return（正是「禁止重複=是＋已運行/暫停」情境）。修：分別輸出「已在運行中，禁止重複啟動，請先按中止熱鍵」「已暫停…請按暫停/繼續或中止」＋狀態列。
F6. **暫停閒置提示**：`toggle_pause` 無運行腳本原靜默。修：日誌＋狀態「腳本已經停止執行」。
F7. **Enable=0 提示**：runner 載入 Enable=0 腳本原無任何提示。修：運行輸出提示主視窗需勾選「有效」、小精靈仍可運行；不改 Enable 值、不改範例。
F8. **KeyPress 送鍵時序日誌**：後端原無送鍵痕跡，無法分辨熱鍵未觸發 vs 遊戲收不到。修：`Backend.on_input_log`（節流 5 秒推定）記錄「已送出按鍵 vk=82 次數=1（按下保持約10ms）」，runner 接到運行輸出。未改送鍵時序本身（無原版證據，不自創延遲規則）。
F9. **錄製保存無內容提示**：錄製後按保存若無內容原靜默關窗，使用者以為已保存腳本（Enable/保存狀態誤判來源）。修：提示「尚無錄製內容，未保存」不關窗；保存回呼例外給狀態不崩；閒置停止、啟動失敗清理一併修。

## 驗證與限制
- `test_list15c.py`：PASS 84 / FAIL 0（Xvfb 1600×1000，timeout 60 保護）；含預覽 Esc/重入/withdrawn、抓抓 64 鈕盤點、神盾六型清單、runner F10 日誌全路徑（假執行緒模擬已運行，未執行範例）。
- 修前探測重跑：probe2/probe3 剩餘 EXC 皆為明確錯誤訊息（找不到檔案/路徑不合法等），非原始崩潰。
- 截圖：`screenshot_list15c.png`、`screenshot_picker.png`、`screenshot_runner_f10.png`（runner 截圖可見 Enable=0 提示＋熱鍵註冊日誌）。
- 未驗證：Windows 真機 RegisterHotKey 衝突實況、F10 選單鍵與編輯器聚焦互動（qm_editor 範圍）、遊戲實際收鍵、神盾啟用/DACL/看門狗副作用（依鐵律未做）、托盤/真檔案對話框。
- 專案無殘留 qmacro.ini/shield_state.json/None.zip（已查）；其他檔案 diff 為並行工人，非本工人。

### 清單15 workerD 逐項
# 清單15 工人D 報告：文件/打包/範例稽核（Step16，版號不動）

範圍：只改 README.md 開頭（Step16 更新段之前，原第1–78行）、build.bat、.gitignore；未改任何 .py、未改 QMScript、未在 README 尾新增清單15、未 commit/push。README 第79行起（Step16 更新段與全部附錄）未動，改前後該段 SHA-256 相同：`b5130cd1ecbc77c8a5ad6553bfcd6b6d6083977773f41b4b78f7e54e4df9ce79`。

## 盤點證據（改前）

- README 共 7507 行；標題掃描：開頭段（下載/功能/指令支援度/執行原始碼/打包 exe/測試/已知限制/開發方式/截圖/Step16 更新/Step15 更新）＋附錄（README.txt、支援度.md、語法支援度.md、INTERFACE/STEP2–8、反編譯修正清單至清單14，尾段清單14 合計300項）。
- 專案根目錄：14 支 .py（主程式＋13 支 qm_*.py）、README.md 為唯一 .md/.txt 說明檔、build.bat、啟動按鍵精靈9.bat、app.ico、image/ 118 張、lib/ 11 支 .qml、QMScript/ 61 支 .Q、截圖/ 12 張。無 test_engine.py、無 支援度.md/語法支援度.md/反編譯修正清單*.md 獨立檔（皆已合併為 README 附錄）。
- QMScript 分類：基本命令22、插件命令20、腳本技巧17、自動備份1、根目錄1，合計61；與附錄歷次「原版66範例」不同（66 為原版查證總數）。
- lib 11 支＝原版10支（API/圖像/文件/測試/窗口/算法/系統/網游/網絡/鍵盤）＋既有 常用函數.qml（證據 README 附錄清單4 K1）；歷次「lib 10庫」指原版10支。
- 截圖/ 12 張：audit16* 6 張（開頭引用，檔案皆存在）＋audit13* 6 張（開頭未引用）。與「只留執行檔＋README一個說明檔」鐵律的張力：截圖是圖片非說明文件，但仍是額外資料夾；本輪只在 README 揭露、不刪除，待維護者裁決。
- build.bat 改前：純 ASCII、一行、`--noconsole --onefile --name QM9 --icon=app.ico --add-data image;image --add-data lib;lib`，不含 QMScript（符合鐵律）；缺陷見修正12–13。
- 啟動按鍵精靈9.bat：已檢查（chcp 65001、cd /d %~dp0、pythonw→pyw 退路、找不到 Python 提示），無證據缺陷，未改。註：pythonw 無主控台，腳本啟動即崩潰時不會顯示錯誤，屬既有取捨，未擅改。
- .gitignore 改前：__pycache__/、*.pyc、qmacro_py.ini、build/、dist/、*.spec、build.log；缺 Import.log（程式導入時產生，證據附錄清單4 K18、清單14a 斷言專案無 Import.log）與根目錄產物 QM9.exe/*.zip。

## 實質修正 21 項（誠實計數，文件/打包類）

1. **開頭過時宣稱**（原L3「全功能、腳本與原版通用」）：改為格式相容但不宣稱100%通用、降級見已知限制；標題加 Step16；補 image 118 張原版導出圖說明。
2. **下載段 exe 與範例關係**（原L9–11）：補 exe 不含 QMScript、須把完整專案 zip 的 QMScript/ 放 exe 旁自動掃描、只下載 exe 無範例屬預期；exe 標明 Windows。
3. **完整專案 zip 與說明檔**（原L11–12）：anjian9_step16.zip 無直連，改明說至 Release 頁面下載附件；補 README 為唯一說明檔、其餘文件已合併附錄、倉庫無同名獨立 .md。
4. **新增「專案內容（Step16現況）」數量段**：14支.py、image118、lib11、QMScript61、截圖12，皆盤點實數。
5. **66 vs 61 與 Enable**：明分原版查證66支 vs 隨附61支（分類逐項計數）、未含網頁/網絡遊戲分類、61支全部 Enable=0 預設未啟用（Enable=1 待決未拍板、維持全0）。
6. **lib 10 vs 11 說法**：明寫 11＝原版10＋常用函數.qml，歷次「10庫」指原版10支。
7. **指令支援度表插件列**（原L31「140+/部分/Web Html CDP」）：改回附錄 Step8 快照實數 185/140/23/22，並標明快照時點、Web 22方法其後 CDP 實作未回填、勿當 Step16 最新總數；內建27降級補明皆 H/S＋SetSimMode。
8. **Q語法列**（原L33「462項查證/全部」）：改為 Step9 查證462項、發現21項全修、無證據不自創（證據附錄語法支援度段）。
9. **支援度檔引用**（原L35 `支援度.md`、`語法支援度.md`）：改指本 README 附錄同名段落、倉庫無獨立檔；相似度推定一併標明。
10. **執行原始碼段**（原L37–43）：補啟動 bat 用法、只用標準函式庫不需 pip、QMScript 位置、非 Windows 為 mock/降級不代表真機驗證。
11. **打包段說明**（原L47）：補 build.bat 實際參數、image/lib 進 exe、QMScript/截圖/README 不進 exe、build/ 與 QM9.spec 中間檔、pip 需網路。
12. **build.bat 切目錄**：加 `cd /d %~dp0 &`，從其他工作目錄/捷徑執行時相對路徑（app.ico、image、lib、*9.py）不再失效；仍純 ASCII 一行。
13. **build.bat 失敗傳播與確定性**：pip 與打包改 `&&`（pip 失敗不再硬跑打包）、PyInstaller 子程序加 `check=True`（失敗顯示 traceback 而非假裝成功）、主程式 glob 改 sorted 取第一（結果確定）；仍一行、QM9.exe、icon app.ico、不含 QMScript。
14. **測試段**（原L49–55 `python test_engine.py`、405項、66支往返）：改明測試檔不在倉庫、無法照舊指令執行；405 為清單6時數字、清單7–14 各有 test_list*.py（清單14 300項/按鈕526顆）；66支往返為原版查證結果、隨附61支；Linux/Xvfb/mock 結果不宣稱真機驗證。
15. **已知限制補 OCR/GetProcessID**：無原版證據、簽名推定、OCR 中文辨識不了、WinRT 未實機驗證（證據附錄 README.txt 段）。
16. **已知限制補 qmn/.Qe**：皆自有格式、原版打不開（原L60只提 qmn 且未明 .Qe）。
17. **已知限制補第三方 DLL/COM**：不載入第三方插件 DLL、32位元 COM（如大漠類）支援不完整、CreateObject 未知 ProgID 相容性未保證。
18. **已知限制補 Web CDP 條件**：需以 --remote-debugging-port 啟動 Chrome、ClearHistory 明確報錯、GetHwnd/GetDialogContent 降級。
19. **開發方式段**（原L67 引用清單1–3 獨立檔、合計870+項）：改指附錄清單至清單14、倉庫無獨立檔；Step16 清單6–14 自報合計1495項（205+155+117+112+142+119+139+206+300，未去重非淨數）；並揭露下方「Step16更新」段只記清單6、清單7–14 在附錄（該段不在本工人可改範圍）。
20. **截圖段**（原L69–77）：補截圖/共12張、本段引用 Step16 6張、另6張 Step13 未引用；揭露與「只留執行檔＋README」原則的張力、待裁決不刪除。引用6張檔案逐一驗證存在；主視窗圖在開頭與截圖段重複引用一次，保留作主圖。
21. **.gitignore**：加 Import.log（程式產生檔）、/QM9.exe、/*.zip（根目錄 Release 產物，避免誤入倉庫；dist/ 原已忽略）。

未改且已查：啟動按鍵精靈9.bat（無證據缺陷）；QMScript 61支（Enable 全0，無需改）；README Step16更新段之後全部內容（尾段雜湊不變）；功能段各項與附錄一致者保留原文。

## zip 應含清單（供父代理打包核對，本輪未打包、未驗證線上 Release 實際內容）

- 完整專案 anjian9_step16.zip 應含：14支.py、README.md、build.bat、啟動按鍵精靈9.bat、app.ico、image/118、lib/11、QMScript/61（Enable全0）、截圖/12（若維護者裁決保留）；不應含 __pycache__/、qmacro_py.ini、Import.log、build/、dist/、*.spec。
- QM9_exe.zip：QM9.exe（內含 image/lib，不含 QMScript）；使用者需另備 QMScript/ 放 exe 旁——若 zip 內未附 QMScript，README 已明說需從完整專案 zip 取。線上 Release 附件實際內容本輪未下載驗證。

## QMScript 61 支 Enable 逐支（全為 0，未修改任何一支）

| # | 檔案 | Enable |
|---|---|---|
| 1 | `QMScript/基本命令/OnScriptExit子程序.Q` | 0 |
| 2 | `QMScript/基本命令/下拉型用戶自定義變量.Q` | 0 |
| 3 | `QMScript/基本命令/中文名變量演示.Q` | 0 |
| 4 | `QMScript/基本命令/多種循環體演示.Q` | 0 |
| 5 | `QMScript/基本命令/多線程暫停、繼續和停止演示.Q` | 0 |
| 6 | `QMScript/基本命令/多線程測試(升級版).Q` | 0 |
| 7 | `QMScript/基本命令/子程序和函數演示.Q` | 0 |
| 8 | `QMScript/基本命令/子程序和函數調用演示.Q` | 0 |
| 9 | `QMScript/基本命令/定義私有和全局變量演示.Q` | 0 |
| 10 | `QMScript/基本命令/循環與條件演示.Q` | 0 |
| 11 | `QMScript/基本命令/找色演示.Q` | 0 |
| 12 | `QMScript/基本命令/插件演示.Q` | 0 |
| 13 | `QMScript/基本命令/日誌信息記錄演示.Q` | 0 |
| 14 | `QMScript/基本命令/用戶變量演示.Q` | 0 |
| 15 | `QMScript/基本命令/界面設計演示.Q` | 0 |
| 16 | `QMScript/基本命令/硬件或超級模擬鍵盤鼠標.Q` | 0 |
| 17 | `QMScript/基本命令/調用API演示（測試）.Q` | 0 |
| 18 | `QMScript/基本命令/退出腳本運行演示.Q` | 0 |
| 19 | `QMScript/基本命令/選擇條件結構演示.Q` | 0 |
| 20 | `QMScript/基本命令/重啟腳本運行演示.Q` | 0 |
| 21 | `QMScript/基本命令/附件直接查找圖形.Q` | 0 |
| 22 | `QMScript/基本命令/鼠標形狀比較功能.Q` | 0 |
| 23 | `QMScript/我的腳本1.Q` | 0 |
| 24 | `QMScript/插件命令/VB插件測試.Q` | 0 |
| 25 | `QMScript/插件命令/信息提示Msg插件.Q` | 0 |
| 26 | `QMScript/插件命令/內存進程Memory插件.Q` | 0 |
| 27 | `QMScript/插件命令/加解密Encrypt插件.Q` | 0 |
| 28 | `QMScript/插件命令/命令庫調用演示.Q` | 0 |
| 29 | `QMScript/插件命令/圖像Pic插件.Q` | 0 |
| 30 | `QMScript/插件命令/多媒體Media插件.Q` | 0 |
| 31 | `QMScript/插件命令/引用其他目錄下的插件.Q` | 0 |
| 32 | `QMScript/插件命令/後台Bkgnd插件.Q` | 0 |
| 33 | `QMScript/插件命令/後台按鍵、後台喊話.Q` | 0 |
| 34 | `QMScript/插件命令/控制台Console插件.Q` | 0 |
| 35 | `QMScript/插件命令/文件File插件.Q` | 0 |
| 36 | `QMScript/插件命令/獲取窗口信息.Q` | 0 |
| 37 | `QMScript/插件命令/窗口Window插件.Q` | 0 |
| 38 | `QMScript/插件命令/系統Sys插件.Q` | 0 |
| 39 | `QMScript/插件命令/網絡Net插件.Q` | 0 |
| 40 | `QMScript/插件命令/網頁Web插件.Q` | 0 |
| 41 | `QMScript/插件命令/調用E語言插件演示.Q` | 0 |
| 42 | `QMScript/插件命令/辦公文檔Office插件.Q` | 0 |
| 43 | `QMScript/插件命令/顏色Color插件.Q` | 0 |
| 44 | `QMScript/腳本技巧/QQ消息發送器.Q` | 0 |
| 45 | `QMScript/腳本技巧/一鍵抓圖.Q` | 0 |
| 46 | `QMScript/腳本技巧/一鍵獲取當前鼠標的坐標和顏色.Q` | 0 |
| 47 | `QMScript/腳本技巧/一鍵獲得當前系統時間.Q` | 0 |
| 48 | `QMScript/腳本技巧/全面測試.Q` | 0 |
| 49 | `QMScript/腳本技巧/建立備忘錄到桌面上並定時提醒.Q` | 0 |
| 50 | `QMScript/腳本技巧/按下熱鍵，訪問腳本倉庫，上千腳本任您下載.Q` | 0 |
| 51 | `QMScript/腳本技巧/按順序輸出數字序列號.Q` | 0 |
| 52 | `QMScript/腳本技巧/數組區域查找多色.Q` | 0 |
| 53 | `QMScript/腳本技巧/查找當前鼠標所指點的顏色相同個數.Q` | 0 |
| 54 | `QMScript/腳本技巧/自動刷網頁.Q` | 0 |
| 55 | `QMScript/腳本技巧/自定義設置界面.Q` | 0 |
| 56 | `QMScript/腳本技巧/論壇發腳本的格式自動編排.Q` | 0 |
| 57 | `QMScript/腳本技巧/輸出一個隨機數字.Q` | 0 |
| 58 | `QMScript/腳本技巧/選中腳本點右鍵，即可輸出加密腳本.Q` | 0 |
| 59 | `QMScript/腳本技巧/鼠標熱鍵功能.Q` | 0 |
| 60 | `QMScript/腳本技巧/鼠標鎖.Q` | 0 |
| 61 | `QMScript/自動備份/自動備份功能說明.Q` | 0 |

## 驗證

- README 開頭圖片引用6處檔案皆存在；開頭已無「腳本與原版通用」「140+」「870+」舊宣稱。
- README Step16更新段起尾段 SHA-256 改前後相同（見首段），附錄歷史數字未改寫。
- build.bat：純 ASCII、一行、含 cd /d %~dp0、&&、check=True、--name QM9、--icon=app.ico、image/lib add-data、無 QMScript。
- 數量複核：image118、lib11、QMScript61（22+20+17+1+1）、截圖12、.py14、Enable 全0（61/61）。
- 未執行專案程式、未打包 exe、未驗證 Windows 真機與線上 Release 附件內容；不宣稱腳本100%通用或真機已驗證。

### 清單15E 原版提示音逐項
# 清單15E 原版開始/結束提示音反編譯還原報告

版號不動 Step16。原版 exe/dll/ocx 全程只靜態分析、絕不執行（含 Wine 未用）；
解壓與 PE 解析皆在 `/opt/hatch/bin/run-sandboxed` 沙盒內完成，產物在本目錄
（專案外），原版二進位未放入專案/zip。

## 結論（先講）

原版提示音不是音檔、不是系統音效，而是 **KERNEL32!Beep(freq, 100ms)**，
四種事件四個頻率，開關 `qmacro.ini [General] HotkeyBeep` **預設開（1）**：

| 事件 | 原版呼叫 | 呼叫點 VA（主 exe，image base 0x400000） |
|---|---|---|
| 啟動腳本（種類0） | Beep(1000, 100) | 0x4BF428（push 0x64; push 0x3E8; call [0x7673F0]） |
| 暫停/繼續（種類1） | Beep(300, 100) | 0x4BF519（push 0x64; push 0x12C） |
| 停止腳本（種類2） | Beep(500, 100) | 0x4BF613（push 0x64; push 0x1F4） |
| 全局中止 EndHotkey（種類3） | Beep(700, 100) | 0x4BF762（push 0x64; push 0x2BC） |

已照此還原：Windows 用同一 `kernel32.Beep` API 同參數，不再用
`root.bell()` 冒充；預設改為開；開始/暫停/繼續/停止/全部停止/自然結束
與編輯器調試、小精靈路徑皆接上（原版無證據路徑逐項標「一致性追加」）。

## 證據逐項

### 來源與解壓
- 原版檔 `~/workspace/user/files/____9_0_vap0.rar`，SHA-256
  `276e6fab384a9267520ec5a452ba8bebab9c1af24937b0854a8343eceb5a0b7f`
  （與交接一致），RAR v5。本機無 7z/bsdtar/unrar，改用系統
  libarchive.so.13 自寫解壓工具 `tools/rar_extract.c`（只解壓、拒絕
  絕對路徑/`..`/非一般檔案）在沙盒執行：202 entries、184 檔案，
  清單 `rar_list.txt`，解壓至 `extracted/QuickMacroPortable/`。
- **無任何 .wav/.mp3/.mid/.wma/.ogg 檔**（全清單查證）。
- 主程式 `按鍵精靈9.exe` 9,698,856 B，SHA-256
  `d898b2410912681643abebedd5f318badf119b67fc21d2662355652e72d0e894`。
  區段 .text/.rdata/.data/.rsrc/.vmp0(VMProtect)/.reloc；提示音相關
  程式碼在未虛擬化的 .text，可完整反組譯（capstone）。

### (1) qmacro.ini HotkeyBeep 預設與區段
- 原版樣本 `qmacro.ini`（863 B）**沒有 HotkeyBeep 鍵**，故預設由程式碼決定。
- 字串 "HotkeyBeep" 在檔案偏移 0x436DD4（VA 0x836DD4），三處引用：
  - 讀取 0x4965EB：`push 路徑(…\qmacro.ini); push 1; push "HotkeyBeep";
    push "General"(0x8338BC); call [0x7672C4]=KERNEL32!GetPrivateProfileIntA`
    → **[General] HotkeyBeep，缺鍵預設 1（開）**，結果存設定物件 +0x788。
    相鄰同法讀 ProcessPriority 預設 2（0x4965A2）、HotkeyMode 預設 1
    （0x495C9C），互相印證參數序。
  - 寫回 0x49786E 與 0x4981B0：同區段/鍵名 WritePrivateProfileString 系
    呼叫（設置對話框保存路徑）。
- 先前 README/qm_help 寫「區段推定 General」→ 本輪證實為 General，
  已更新 qm_help 證據文字。

### (2) 資源 WAVE / 音檔
- 沙盒靜態解析全部 55 個 PE（`tools/pe_scan.py` → `pe_scan.json`）：
  主 exe 資源類型有 1/2/3/4/5/6/12/14/16/23/24/240/241/GIF/JPG/EXTERNAL，
  **無 RT_WAVE(10)、無 RT_RCDATA 音效**；全包無音檔。提示音不來自資源。

### (3) 匯入表與呼叫點
- 主 exe 匯入：KERNEL32!Beep IAT 0x7673F0、USER32!MessageBeep
  0x768DA0、WINMM!PlaySoundA 0x768EEC。
- Beep IAT 在 .text 共 7 處呼叫（`xref.txt`）：
  - 4 處為提示音（上表，皆受 HotkeyBeep 旗標閘門）。
  - 3 處 Beep(700,150)（0x4FF76F、0x50210D、0x503F38）是**腳本
    `Beep` 命令實作**（switch 參數 case0 蜂鳴、case1 MessageBox，
    無旗標檢查），與提示音無關，未更動既有腳本 Beep 行為。
- PlaySoundA 用於 UI 皮膚音（0x6A3098 等 flags 0x40005=
  SND_RESOURCE|SND_ASYNC）與 MFC MenuPopup 別名（0x616881，
  字串 "MenuPopup" 0x83E678，flags 0x12002）；MessageBeep 36 處皆
  `push -1/0x40` 的一般 UI 提示。皆非腳本啟停提示音。
- 熱鍵分派函數 0x4BF360：遍歷腳本清單，以虛擬函數 [vtable+0xC]
  比對 (熱鍵, 種類0/1/2)，命中後先依旗標 Beep，再寫
  `CoreLib\Log\HotkeyMatched` 日誌（種類值 0/1/2/3）並執行對應動作
  （vtable +0x10/+0x14(-1)/+0x18）；最後比對全局 EndHotkey，
  命中呼叫全部停止 0x4C0500(0) 並 Beep(700,100)。
  唯一呼叫端 0x4668C9，呼叫前 0x4668B8 讀設定物件 +0x788
  （即 HotkeyBeep）傳入作閘門，非零才發音。
- 種類→事件對映：腳本熱鍵欄位解析序 BeginHotkey(+0x20, 預設
  0x79=F10, 0x4B39A6)/PauseHotkey(+0x24)/StopHotkey(+0x28, 預設
  0x7B=F12, 0x4B3A26)，與 DIALOG 238「啟動、暫停、停止腳本時發音
  提示」及分派種類序 0/1/2 一致 → 1000=啟動、300=暫停、500=停止。
  此對映為強推定（未逐一追虛擬函數實作），頻率與種類本身為直接證據。
- 其他程式：picker.exe（抓抓）匯入 Beep/PlaySoundA、wqm.exe（小精靈）
  匯入 MessageBeep/PlaySoundW、plugin/Media.dll 匯入 Beep/waveOut/
  mciSendString（Media.Beep/Play 插件）；**皆無 HotkeyBeep 字串**，
  編輯器調試/小精靈原版發音無證據。

### (4) 觸發時機（原版證據 vs 本次實作）
| 時機 | 原版證據 | 本次實作 |
|---|---|---|
| 啟動熱鍵命中 | Beep(1000,100)，每支命中腳本各一聲 | 主視窗 run_script 發 begin（熱鍵/按鈕皆然；按鈕為一致性追加） |
| 暫停熱鍵命中 | Beep(300,100)（切換式單一呼叫點） | 暫停與繼續皆發 pause（繼續同音為推定） |
| 停止熱鍵命中 | Beep(500,100) | stop_script 發 stop |
| 全局中止 F12 | Beep(700,100) 一聲，無運行腳本也發 | stop_all 發 end_all 一聲（逐支不重複）；熱鍵觸發無腳本也發，選單觸發有腳本才發 |
| 按鈕啟動/暫停/停止 | 無 Beep 呼叫點（推定不發音） | 一致性追加：同熱鍵音（使用者要求開始/結束有提示音） |
| 自然結束/錯誤結束 | 無 Beep 呼叫點（不發音） | 一致性追加：補 stop 音一次；已按停止者不重複 |
| 循環每輪 | 無 | 不發音（只在整體結束時） |
| 編輯器調試 | 無 HotkeyBeep 證據 | 一致性追加：調試開始 begin、停止/自然結束 stop、斷點繼續 pause |
| 小精靈 runner | wqm.exe 無 HotkeyBeep 證據 | 一致性追加：開始 begin、暫停/繼續 pause、停止/自然結束 stop |
| 關閉程式/編輯器/小精靈 | — | 不發音（_beep=False 守衛） |

## 實作（修改檔案）
- `qm_win32.py`：新增 `HOTKEY_BEEP_TONES` 頻率表（含證據註解）、
  `hotkey_beep(kind, enabled)`（Windows 同 API 同參數；Linux 只記錄
  `HOTKEY_BEEP_CALLS` 供 mock 驗證，無聲降級不冒充）、
  `read_hotkey_beep(base_dir)`（qmacro.ini [General] HotkeyBeep 優先、
  缺鍵預設開；無 qmacro.ini 退 qmacro_py.ini sound_tip）。
- `按鍵精靈9.py`：sound_tip 預設 0→1；`_sound_tip(kind)` 改呼叫
  hotkey_beep（移除 root.bell）；run/toggle_pause（雙向）/stop/
  stop_all（700 一聲、熱鍵空發）/自然與錯誤結束接線；
  設定「預設值」按鈕改勾選發音提示。
- `qm_editor.py` / `qm_runner.py`：同上一致性追加接線，開關讀
  qmacro.ini；關閉路徑不發音。
- `qm_help.py`：HotkeyBeep 證據文字更新（區段證實、預設 1）。
- 無音檔需求 → 未新增 sound/、未改 build.bat（無 add-data 需要）。
  未改 README、未 commit/push、未改範例 Enable、未啟用神盾/註冊/開機啟動。

與原版相同程度：熱鍵路徑的頻率/時長/API/開關/預設與原版相同；
按鈕、自然結束、編輯器、小精靈為明標的一致性追加（原版不發音或無證據）。
既有使用者若 qmacro_py.ini 已存 sound_tip=0 會維持關閉（尊重既有設定），
在設置勾選或按「預設值」即恢復；qmacro.ini 有 HotkeyBeep 時以其為準。

## 修正計數（誠實，驗證不算）
實質修正/新增 12 項：
1. sound_tip 預設改開（原版預設 1）。
2. 設定「預設值」按鈕改勾選發音提示。
3. 提示音改真 Beep API，移除 root.bell 冒充。
4. 四事件頻率分化 1000/300/500/700Hz×100ms（原同聲）。
5. 繼續運行補暫停音（原只暫停時響）。
6. 全部停止改單聲 700Hz（原逐支同聲），熱鍵空按也響。
7. 自然/錯誤結束補停止音且不與手動停止重複（一致性追加）。
8. 編輯器調試開始/停止/自然結束/斷點繼續接線（一致性追加）。
9. 小精靈開始/暫停/繼續/停止/自然結束接線（一致性追加）。
10. read_hotkey_beep 開關讀取（編輯器/小精靈共用原版鍵與預設）。
11. 關閉程式/編輯器/小精靈/保存退出不發音守衛。
12. qm_help HotkeyBeep 區段/預設證據更新（原標推定）。

## 測試結果
- `tools/test_sound_tip.py`：24 項 mock 檢查全 PASS（頻率表精確值、
  關閉/未知種類不呼叫、ini 六情境預設與覆蓋、qm_help 對映、
  主程式預設與三路徑接線、無 root.bell 呼叫）。
- `tools/gui_check.py`（Xvfb，CONFIG_PATH 指暫存目錄不污染專案）：
  主視窗啟動 settings sound_tip=1；_sound_tip 四種呼叫參數
  [(begin,1000,100),(pause,300,100),(stop,500,100),(end_all,700,100)]；
  關閉時不呼叫；設定畫面截圖見下，勾選框預設勾選。
- py_compile：qm_win32/qm_help/qm_editor/qm_runner/按鍵精靈9 全過。
- 截圖：`settings_sound_tip.png`（設定-常規，「啟動、暫停、停止腳本
  時發音提示」預設勾選）。

## 未證實事項
- 種類0/1/2→啟動/暫停/停止對映為強推定（欄位序+DIALOG 文字序+
  日誌種類序），未逐一反組譯虛擬函數實作確認；繼續與暫停同音亦推定。
- Windows 真機聽感未驗證（Linux/Xvfb 僅 mock 參數）；Beep 在現代
  Windows 經音效卡發聲，與原版同 API 故行為一致，音量受系統設定影響。
- .vmp0 虛擬化區段未分析；.text 內 Beep IAT 呼叫點已全列舉，
  理論上虛擬化碼另以 GetProcAddress 取 Beep 的可能性無法完全排除，
  但 HotkeyBeep 讀取/閘門/四呼叫點證據鏈完整。
- 多支腳本共用啟動熱鍵時原版逐支發音；本實作逐支 run_script 發音，
  行為相近（間隔時序未驗）。
- 按鈕/自然結束/編輯器/小精靈發音為一致性追加，非原版行為，已明標。

### 清單15 驗證彙總
- py_compile 全部 .py 通過；工人A test 62 PASS/0 FAIL、61 範例語法+.Q 往返 61/61；工人B Xvfb regression 24/24；工人C Xvfb test 84 PASS/0 FAIL（含設計器預覽 Esc/重入、抓抓 64 鈕、神盾六型清單未啟用）；工人E mock 24 項全 PASS。
- 全介面截圖（專案外 evidence）：主視窗/F10 提示/編輯器/設計器/附件/F10 情境編輯器/抓抓/錄製/小精靈/神盾選單/設定（提示音預設勾選）。
- QMScript 61 支 Enable 全 0；build.bat 純 ASCII 一行、QM9.exe、icon app.ico、不含 QMScript；image 118、lib 11。
- 未驗證/降級：Windows 真機（全域/滑鼠熱鍵、鍵鼠模擬、後台點擊截圖、錄製 hook、托盤、開機啟動、DPI、DACL/看門狗、PyInstaller、F10 選單鍵、行高、提示音聽感、遊戲收鍵）；神盾用戶態 vs 原版內核 hknm_tmp.sys；H/S 非真硬體；找圖找色公式推定；qmn/Media.OCR/Sys.GetProcessID 無原版證據；設計器 QUI JSON 與 OCX 不互通；.Qe 自有格式；線上服務本機降級；Excel 降級 CSV；SendSMS 失效。不宣稱腳本 100% 通用。
- 待決未拍板：範例 Enable=1 與否、捲軸拇指 3px vs 12px、設計器切界面頁縮放、截圖/ 12 張保留與否。

---

## 反編譯修正清單16（Step16，版號不動，放大鏡介面＋邏輯）

使用者提供復刻版（362x653）與原版（336x630）放大鏡截圖要求「把介面
做得更接近」，並追加「請反編譯查看原版的邏輯」。原版 picker.exe
靜態反編譯（絕不執行）：DIALOG 285（file_off 0x56A20，173x290 DU，
MS Sans Serif 8pt，46 控件）、STRING 61960/62016、匯入表與
capstone 反組譯呼叫點。完整證據與差異表在專案外 evidence
`magnifier_ui/DECOMPILE.md`。

### 版面修正（對照原版截圖量測）
1. 視窗 335x600→336x628，藍邊框 #4a90c2→原版灰框，內容底 #f3f3f3，
   綠字 #0a8a2a→原版 #008000（執行期設色 0x00008000）。
2. 預覽白底黑框 173x173（原版截圖約 172），紅框 1px 覆中心格＋
   白底黑邊箭頭（原版 icon153 內建圖形，非真游標，DrawIcon
   @0x40A7DE）。
3. 右側資訊/定位輸入改小字扁平 sunken 輸入框（原版 Edit
   1100/1335，ES_NUMBER＋EM_LIMITTEXT 4，輸入限 4 位數字）。
4. 增強取色/偏移抓點/偏移量列小字緊湊，偏移量輸入框窄（原版
   Edit 1106 27DU 寬）。
5. 「按下抓點熱鍵時」下拉小字、撐滿至右緣（原版 ComboBox 1184，
   STRING 62016 三選項，預設第一項）。
6. 列表改自繪列（原版非 Treeview：10 唯讀 Edit 1044–1053＋色票
   Static 1072–1081＋熱鍵 Static＋GroupBox 標題）：普通文字列
   標題、列高 24、色票 38x16 帶邊框真色填滿、熱鍵
   Ctrl+Alt+1 混合大小寫（執行期格式化 0x409C20）、無藍底選取
   （僅邊框提示）、無捲軸；列文字格式 `"%d,%d  %06X"` 兩空格。
7. 底部只留「清空」小按鈕＋綠字兩行貼底；插入 MoveTo/回填移
   右鍵選單與雙擊列（原版無此功能，屬保留追加，揭露非原版）。
8. 補原版 id1337 分隔收合鈕（細線＋箭頭，收合/展開下半部）。
9. 標題列青色為舊 Windows 主題，tkinter 不自繪假標題列，
   此項不還原，內容區對齊為準。

### 邏輯修正（反編譯證據）
10. 擷取範圍 17x17→**19x19 像素**（游標±9，StretchBlt
    @0x40A70C/0x40A7A2，目的地 152x152 恰 8 倍 @96dpi；截圖
    約 125% DPI 故每格約 9px）。
11. **增強取色不是 3x3 平均**：原版全螢幕 BitBlt
    SRCCOPY|CAPTUREBLT（0x40CC0020 @0x40A694，含 layered
    windows）後再放大；改 capture_region(capture_blt) 傳
    CAPTUREBLT，顏色取中心像素原值。
12. 更新 120ms→**100ms**（主窗 SetTimer @0x414CC2）＋x/y/color
    去重（handler 0x40A480）。
13. **定位起點顯示與儲存皆相減**（§4/§5 證據），舊版只供手動查詢。
14. 偏移同時加 x 與 y（對角同量）；**偏移>0 取色點移到偏移點**，
    負偏移儲存仍套公式（0x409DB0）；偏移量 clamp -4..3（推定，
    主窗 clamp 證據）；偏移啟用時預覽畫洋紅十字標記（icon166）。
15. 螢幕外擷取區域塗黑（0x40AAE0）。
16. HSL Windows HLS 0–240、灰階 H=160、*240+0.5 四捨五入
    （0x423350，常數 240.0 @0x443AE8；截圖 FCFCFC→H160 S0
    L237 吻合），放大鏡與顏色頁共用。
17. 放大鏡預設不置前（PickerMonitorDlgTop 預設 0），舊版固定
    topmost；改讀設定。
18. Esc/Enter 吞鍵不關窗（0x40B0C0）。
19. 抓點熱鍵補全域 RegisterHotKey（原版主窗 id0–9
    Ctrl+Alt+0..9 抓第 10/1..9 列 @0x4150D5，另 Alt+方向微調
    游標 ±1）；tk bind_all 只在聚焦時有效，Windows 走
    RegisterHotKey listener，Linux no-op。
20. 清空刪除整個 [Position] section（0x40B4C0
    WritePrivateProfileString NULL），列回 "0,0  FFFFFF"。
21. 下拉三模式行為核對：只獲取顏色/只獲取坐標保留另一項舊值
    （原版 mode1/2 經 ini 重載，行為等價）。

### 驗證（與實質修正分開計）
- Xvfb mock 後端逐顆驗證 26 項全 PASS：抓點熱鍵 10 點、回填
  callback、下拉三模式、偏移儲存/取色/clamp、增強 CAPTUREBLT
  旗標、選取/雙擊 IfColor/插入 MoveTo/回填、刪除/清空刪
  section、定位起點相減、去重、收合/展開、HLS 灰階。
- 量測：視窗 336x628、預覽 173x173、列 320x24、色票 38x16、
  定位輸入 76x24；截圖與原版圖並排比對（專案外 evidence
  `magnifier_ui/magnifier_after.png`）。
- py_compile 全部 .py 通過；範例 Enable 維持全 0；build.bat
  純 ASCII 不含 QMScript。

### 未還原/未驗證/推定
- 標題列青色主題不還原（見上 9）；字體原版 MS Sans Serif 8pt，
  復刻微軟正黑體 9pt（125% DPI 下約等效，真機行高未驗）。
- DIALOG 285 偏移量 Edit 初始停用，但原版截圖未勾偏移時仍黑字
  可用，照截圖保持可用（執行期啟用路徑未解）。
- 增強/偏移/Combo 原版不持久化，復刻增強/偏移仍持久化
  （保留追加，揭露非原版）；右鍵選單/雙擊/回填/複製原版無，
  保留追加。
- 圖像模式標題「當前圖像坐標」（STRING 61961）未做；多點抓點
  Ctrl+1 屬圖像頁既有功能；picker.dll ord3 消費者、主窗偏移
  同步路徑未解。
- Windows 真機未驗證：全域熱鍵註冊、CAPTUREBLT 擷取、DPI
  縮放、行高。不宣稱真機驗證、不宣稱腳本 100% 通用。

---

## 反編譯修正清單17（Step16，版號不動，打包 exe 還是舊版修正）

使用者回報：「我執行 py 檔有改變，但是我打包成 exe 還是之前的」。

### 根因判斷
1. 舊 build.bat 產出在 `dist\QM9.exe`，打包完沒有任何提示產出在哪、也沒複製到專案根目錄；使用者很容易執行根目錄舊 `QM9.exe` 或舊 `QM9_exe.zip` 解壓的 exe，看起來就像打包沒更新。
2. 舊 build.bat 沒清 `build`/`dist`/`QM9.spec`/`__pycache__`、沒加 `--clean --noconfirm`，快取/舊 spec 可能沿用。
3. `QM9.exe` 正在執行或被防毒鎖定時覆寫會失敗，舊 exe 留著；舊 bat 最後一律 `pause`，失敗畫面看起來跟成功一樣。
4. pip 安裝失敗或 python 指到別的環境時，錯誤訊息不明確。
5. 程式內無建置時間/版本標記，使用者無法分辨 exe 是新是舊。

### 修法
1. build.bat 維持純 ASCII、一行、雙擊可用；切到 bat 目錄後先刪除根目錄舊 `QM9.exe` 與 `build`/`dist`/`QM9.spec`/`__pycache__`，刪不掉（exe 執行中/鎖定）印英文 `FAILED: old QM9.exe cannot be deleted. Close QM9 first...` 並中止，不假裝成功。
2. PyInstaller 已安裝就不再跑 pip（避免無網路時誤失敗）；未安裝才 pip 安裝，失敗印 `FAILED: pip install pyinstaller failed...`。打包加 `--clean --noconfirm`，維持 `--noconsole --onefile --name QM9 --icon=app.ico` 與 `image`/`lib` add-data，exe 不含 QMScript。
3. 打包成功後把 `dist\QM9.exe` 複製到專案根目錄 `QM9.exe`，印出 `SUCCESS`、完整路徑、檔案大小、修改時間；任何步驟失敗都印 `FAILED` 並停下。注意：打包前會先刪舊 exe，打包失敗時根目錄不會留舊 exe 冒充新版。
4. 「幫助→關於」加建置時間標記（使用者追加的辨識功能，非原版 DIALOG 100）：exe 執行時顯示 exe 本身修改時間（frozen 的 sys.executable），py 執行時顯示主程式修改時間；主視窗版面未改。

### 使用者正確打包步驟
1. 先關閉正在執行的舊 QM9。
2. 雙擊專案根目錄 `build.bat`，等視窗印出 `SUCCESS` 與新 exe 路徑/大小/修改時間（看到 `FAILED` 就照訊息處理，不要執行舊 exe）。
3. 執行專案根目錄的 `QM9.exe`，開「幫助→關於」確認 exe 建置時間接近打包時刻。
4. GitHub Release 的 `QM9_exe.zip`/`QM9.exe` 仍是舊版；打包後把新 exe 傳回維護者換版，不要直接分享舊 zip 當新版。

### 驗證（與實質修正分開計）
- build.bat 純 ASCII、一行、CRLF 檢查通過；內嵌邏輯抽出後編譯通過。
- Linux 等效模擬（假 PyInstaller）四情境全 PASS：成功時清掉舊產物、`dist` 複製到根目錄、印 SUCCESS/大小/時間；舊 exe 鎖定時 FAILED 並叫先關閉 QM9、打包不啟動；PyInstaller 失敗時 FAILED 且根目錄不留舊 exe；pip 失敗時 FAILED 並提示檢查 Python/網路。
- py_compile 全部 .py 通過；Xvfb 截圖「關於」畫面建置時間顯示正常（專案外 evidence `build_fix/about_build_time.png`）。
- Windows 真機打包未驗證：未在 Windows 實際雙擊 build.bat 產出 exe，不宣稱已在 Windows 打包成功；防毒鎖定、PATH 指向等真機狀況待使用者實測回報。

---

## 設定檔合併清單18（Step16，版號不動）

使用者拍板：「合併成一個 qmacro.ini，沒改設定就不產生」。

### 改了什麼
1. 只剩 `qmacro.ini` 一個設定檔：復刻自創鍵合併進 `qmacro.ini` 的
   `[QM9Python]`（主題/script_dir/登入等）、`[QM9PythonPicker]`
   （抓抓設定）、`[QM9PythonAnnotation]`（批註）、
   `[QM9PythonTools]`（遷移中的外部工具）區段；原版讀到未知區段
   忽略，屬復刻追加、非原版格式。原版鍵（熱鍵/HotkeyBeep/視窗
   位置/[Position] 抓抓存點/[SysHokey]/外部工具/新手幫助等）維持
   原區段原鍵名；既有未知鍵/區段保留、不遺失。
2. 沒改設定就不產生：啟動/關閉不再無條件寫檔。寫入前先修剪與
   預設相同的值，修剪後為空則不產生檔案（既有檔案刪除，回到全
   預設狀態）；內容與既有檔案相同不重寫。視窗位置與 ActiveTab
   判定：與啟動時相同（未移動/未切換）不寫，使用者真的移動視窗
   或切換分頁才寫；編輯器視窗位置/附件檢視同理。抓抓存點/清空、
   批註、外部工具、設定對話框確定等明確修改照常寫入；外部工具
   刪光全部時保留空 `[ExternalProgramToolbar]` 區段標記，避免原版
   四工具復活。
3. 舊檔遷移：偵測到舊 `qmacro_py.ini` 時自動合併進 `qmacro.ini`
   （原版鍵優先、自創鍵補入），成功後刪除舊檔；合併後全預設則不
   產生 `qmacro.ini` 且刪除舊檔。刪除失敗不擋啟動、狀態列提示；
   合併失敗保留舊檔並提示。不刪使用者其他檔案。
4. 編碼：CP950 優先（中文路徑/值原版可讀）；含 CP950 外字元時
   整檔改 UTF-8，原版鍵名/數值完整、中文值原版可能亂碼、本復刻
   版讀回正確。
5. 設定對話框「保存至 qmacro_py.ini」等文字同步改為 qmacro.ini；
   編輯器/設計器主題預設與主視窗一致為藍色，缺檔不再誤判綠色。

### 驗證（與實質修正分開計）
- 情境測試 30 PASS（專案外 evidence `ini_merge/test_ini_merge.py`，
  Xvfb/暫存目錄）：全新啟動關閉無 ini；改主題只產生 qmacro.ini；
  改回預設檔案消失；舊雙檔遷移只剩一個且設定不丟、原版鍵優先；
  舊檔全預設遷移後兩檔皆無；原版未知鍵保留；中文 script_dir
  CP950 往返；CP950 外字元 UTF-8 往返；抓抓存點/清空；提示音
  開關；編輯器主題讀寫；刪光外部工具空區段保留。
- py_compile 全部 .py 通過；Xvfb 設定對話框截圖正常
  （evidence `ini_merge/settings_qmacro_ini.png`）。
- Windows 真機未驗證：原版程式實際讀取合併後 qmacro.ini、exe
  旁設定檔位置、檔案鎖定時刪除舊檔提示，未在真機實測，
  不宣稱真機驗證、不宣稱腳本 100% 通用。


## exe 換版紀錄（2026-12-27，版號不動 Step16）

使用者在 Windows 以最新版原始碼（清單18，commit 34d5511）打包並傳回
`QM9.exe`，已覆蓋 GitHub Release `v16-step16` 的 `QM9.exe` 與
`QM9_exe.zip`（新 exe + `QMScript/` 61 支範例，Enable 全 0），
tag 與版本號不動、不新增 Release。

- exe：14,629,656 B，SHA-256
  `9d60515147a5e08764aa1073f19eca9c8312cb1b7243709e397b045c4efd37e8`，
  PE32+ x86-64 GUI，PyInstaller onefile（Python 3.13），內含
  `image/` 118、`lib/` 11，不含 `QMScript/`。
- 靜態驗證（未執行 exe）：解開 PyInstaller 封裝確認內嵌模組含
  清單18 標記 `[QM9Python]`/`[QM9PythonPicker]`、清單17
  「exe 建置時間」、提示音 `HotkeyBeep`，為清單18 後打包的最新版。
- Windows 真機執行未由維護者驗證，不宣稱真機驗證。


## ESC 終止鍵查證清單19（Step16，版號不動）

網友回報三情境：終止鍵 ESC 設定抓不到、錄製抓不到 ESC、ESC 已設
為終止鍵但執行中按 ESC 終止失敗。原版證據（靜態分析，未執行）：
熱鍵欄為 `msctls_hotkey32` 控件（主 exe 資源 3 處），該控件對
ESC/ENTER/TAB/SPACE/DEL/BACKSPACE 交 DefWindowProc、不設為熱鍵
（Microsoft 文件），原版擷取欄推定同樣設不了純 Esc；但 .Q 格式
StopHotkey 為一般虛擬鍵碼、原版鍵名表含 `0x1b Esc`，範例
StopHotkey=123(F12)×70、32771×1，qmacro.ini EndHotkey=123；
錄製停止鍵為 ScrollLock（STRING 61896/61897），非 Esc。

### 改了什麼
1. 設定端（bug）：`HotkeyCapture` 舊版把 Escape 當取消擷取，所有
   熱鍵欄（主視窗屬性/編輯器屬性/設定全局熱鍵/全部中止）都設
   不了 Esc，Ctrl+Esc 亦同；編輯器組合鍵擷取、設計器 Hotkey
   控件同病。現 Esc 直接擷取為 vk=27（含修飾鍵），取消擷取改再
   按擷取鈕或對話框「取消」，對話框提示「Esc 可設定」。此為刻意
   追加、與 msctls_hotkey32 預設行為不同（與本版既有 Enter/
   Space 可擷取一致），已揭露取捨。
2. 錄製端（路徑正常）：hook 不過濾 Esc，轉碼只排除 ScrollLock，
   Esc 錄成 `KeyPress "Esc", 1`，引擎送 vk27；錄製中按 Esc 是
   錄入、不是停止（停止鍵 ScrollLock）。附帶修：ScrollLock 停止
   舊版只綁錄製視窗，焦點在遊戲時停不了；現由 hook 事件停止
   （350ms 去重），ScrollLock 本身不錄入。開始錄製仍需錄製
   視窗焦點或按紅鈕，未改。
3. 執行端（bug）：主視窗未接熱鍵註冊 on_error，腳本中止 Esc 與
   全部中止/另一支有效腳本/其他程式同鍵衝突（1409）時靜默
   沒反應；現狀態列明示衝突熱鍵與錯誤碼。編輯器調試執行中止
   只有 F12 硬綁定，StopHotkey=27 在編輯器內按 Esc 無反應；
   現調試中且中止熱鍵為 Esc 時編輯器內 Esc 中止（補全彈窗
   開啟時先關補全）。
4. 查證正常：註冊端 vk=27 不被過濾，普通輪詢/增強 RegisterHotKey/
   軟體 hook 三模式皆可觸發，暫停中亦中止；長 Delay 引擎每
   20ms 檢查點，中止即時生效。阻塞型呼叫（COM/插件/MessageBox）
   期間中止延遲到呼叫返回。腳本自送 Esc 在普通/增強模式會誤觸
   自身中止，軟體模式 hook 過濾注入鍵不誤觸。

### 驗證（與實質修正分開計）
- headless/mock 測試 PASS（evidence `esc_stop/test_esc_stop.py`
  非 GUI 段）：.Q StopHotkey=27 存讀往返顯示 Esc、設計器 Esc/
  Ctrl+Esc 擷取、註冊保留 vk27 與同鍵衝突 1409 回報、WM_HOTKEY
  分派、長 Delay 60s 中止 0.30s 生效、暫停中中止、錄製轉碼
  `KeyPress "Esc", 1` 且 ScrollLock 不錄入、執行送 vk27。
- py_compile 全部修改檔通過。
- GUI 截圖本輪維護環境 Xvfb 程序隔離無法產生，未附截圖，
  不宣稱 GUI 已實測；Windows 真機 RegisterHotKey(27,0) 遊戲中
  攔截、hook 錄製 Esc、編輯器 Esc 中止待真機實測。
- exe 未重打包：Release `QM9.exe`/`QM9_exe.zip` 仍清單18 版，
  需在 Windows 以新原始碼重打包後傳回換版。

## 反編譯修正清單20（Step16，版號不動，鍵盤命令按鍵欄擷取）

使用者截圖回報：編輯器「基本命令→鍵盤命令」按鍵欄抓不到 Esc；
實測補充整個欄位什麼都抓不到、變成普通輸入框按鍵直接打字。
清單19 修的是熱鍵設定欄（HotkeyCapture），本欄漏修。

根因：`_kb_key`（基本命令鍵盤命令按鍵欄）、`_cmd_kb_key`
（全部命令頁底部鍵盤表單按鍵欄）、`_kb_query`（查詢按鍵碼欄）
皆普通 Entry 且無任何擷取綁定，`_capture_key` 為無呼叫端死碼；
字母數字靠打字填入，Esc/F鍵/方向鍵等無字元欄位毫無反應。
按鍵組合欄舊版 FocusIn+bind_all 只擷取一次，解除後變普通
輸入框，且 unbind_all 會清掉其他擷取者綁定。

修正：四欄改回擷取欄行為——欄位綁 `<KeyPress>`，任意鍵填入
鍵名並 return "break" 擋掉 Entry 預設打字，不可自由輸入。
字母/數字/標點/F1-F12/方向/Space/Enter/Tab/Backspace/Delete/
Home/End/PageUp/PageDown/Insert/Esc/修飾鍵/小鍵盤全擷取，
鍵名與 qm_script KEY_NAMES 一致；插入產生 `KeyPress "Esc",1`
（按下 KeyDown、彈起 KeyUp），引擎送 vk27。組合欄改欄位持續
擷取：修飾鍵等待主鍵、Esc 為主鍵、Backspace/Delete 清除為
「無」、主鍵名完整對映（Prior→PageUp 等）。

同類欄掃描結論：設計器 Hotkey 控件（format_captured_hotkey，
Esc 可擷取）、HotkeyCapture 熱鍵設定欄（清單19 已修）、錄製
停止鍵欄（HotkeyCapture）、主視窗/設定全域熱鍵欄（HotkeyCapture）
皆擷取欄非普通輸入框；等待按鍵（模式下拉+變數欄）、滑鼠命令
（動作下拉）、其他命令模擬方式（SetSimMode 下拉）無鍵名欄，
不適用。

原版證據：DIALOG 148 按鍵組合 id1113 為 msctls_hotkey32 擷取
控件、原版鍵名表含 0x1b Esc；鍵盤命令按鍵欄控件型別無直接
證據，推定同為擷取式，Esc 可擷取與清單19 一致屬刻意追加
（原版 msctls_hotkey32 對 Esc 不設熱鍵）。

驗證：mock 逐欄測試 165 PASS（evidence
`esc_keyfield/test_esc_keyfield.py`）：三鍵名欄 24 種鍵逐一
擷取+break 擋打字+鍵名可解析 vk、連打 abc 只留 C、組合欄
Esc/Ctrl+C/Shift+PageUp/清除/不可打字、綁定存在檢查、插入
三種類型與全部命令表單產出、引擎送 vk27。py_compile 全過。
本環境無可用 X display，GUI 截圖無法產生，未附截圖、不宣稱
GUI 已實測；Windows 真機待實測。exe 未重打包，Release
`QM9.exe`/`QM9_exe.zip` 仍清單18 版，需 Windows 重打包傳回。

## 反編譯修正清單21（Step16，版號不動，自定義例子預覽對齊）

使用者截圖回報（左原版、右復刻）：編輯器其他命令「腳本用戶
自定義」下方自定義例子黃底預覽歪掉。截圖像素量測：原版框
237x68、標題列高約17、資料列高15-16、標籤縮排15、標籤欄
寬121、值欄起點距框左140、值欄寬62、下拉箭頭緊貼值右側、
展開選項列與值欄同起點同寬。復刻舊版框寬243、列高22、值
欄起點124、選項列固定 padx150 與值欄錯位26px、選項列高20
寬76，整體撐高撐寬且藍色選取/選項列脫節。

修正（qm_editor.py 自定義例子渲染）：固定幾何常數
_box237/標題17/列16/選項列15/縮排15/標籤121/間距4/值62/
箭頭16，grid 欄位對齊、列固定高 pack_propagate 關閉、下拉
列補 ▾ 箭頭欄、展開選項列與值欄同起點（140）同寬（62），
總高66 接近原版68。控件型別無原版直接證據，以截圖量測為
準，已明標。

同類掃描：UserVarPanel 實際自定義表單為 grid 欄位（標籤/
輸入或下拉/變數名），無固定 padx 錯位；主視窗屬性格自定義
區列高20 固定、欄位 pack 對齊，無同型歪掉；設計器畫布控件
為絕對座標渲染，非此樹格預覽，不適用。

驗證：mock 座標斷言 14 PASS（evidence
`designer_align/test_designer_align.py`）：框寬/列高/縮排/標籤
欄/值起點140/選項列同起點/總高66/箭頭欄。py_compile 通過。
本環境無可用 X display，GUI 截圖無法產生，未附截圖、不宣稱
GUI 已實測；Windows 真機待實測。本清單與清單20 同為未
commit 狀態，等使用者同意後一併打包上傳，exe 仍清單18 版。

清單21 追加（使用者全圖截圖指示「字體要粗一點大一點」）：
全圖量測原版標籤字高約17-18px、復刻約13-14px。編輯器命令
面板（基本命令/全部命令左欄）字體 FONT 10pt 改 11pt，標籤/
插入鈕/連結/面板標題加粗，區段標題 11->12pt 粗體，列高與
輸入/下拉/插入鈕高 25->27 防裁切；自定義例子列高16 維持
9pt 不裁切。範圍僅編輯器命令面板，不擴及主視窗/設計器
（無量測證據，明說）。全圖其他差異：插件命令分類/命令下拉
原版初始空白，舊版預選「全部插件/Color.ColorToRGB…」，已
改初始不預選（清單仍載入、未選插入有提示）；欄位寬度原版
面板較寬屬截圖縮放差異，無證據不改欄寬。驗證 mock 斷言
累計 20 PASS，py_compile 通過，GUI 截圖環境不可用未附。

## 反編譯修正清單22（Step16，版號不動，編輯器外部工具列）

證據先行（evidence/editor_toolbar/EVIDENCE.md）：STRING 62089
預設四工具記事本/計算器/畫圖/腳本對比與路徑
（$WindowsPath\notepad.exe、$SystemPath\calc.exe、
$SystemPath\mspaint.exe、$EXEPath\tools\Merge\bin\
TortoiseMerge.exe）、STRING 62090 添加工具/刪除工具、
STRING 62136 腳本檔案(*.Q)|*.Q、EXE Files (*.exe)@0x433b2c、
[ExternalProgramToolbar] Name%d/Path%d 字串位址、BITMAP 270
板手+綠加號/板手+紅叉（36x18，192 色鍵）。影片只作對照。

修正（qm_editor.py）：右欄左 icon 條原推定功能（腳本屬性/
腳本說明/刷新/編輯選取/清除選取）換成外部工具列：工具圖示
依 qmacro.ini 序（Windows 擷取目標 exe 圖示，失敗留空槽同
影片畫圖）、分隔線、板手+（添加工具，直接開 EXE Files
(*.exe) 對話框）、板手×（刪除工具，彈工具名選單點選即刪）；
點工具啟動，腳本對比先開 *.Q 對話框（Windows 原生 OFN 含
唯讀核取）；新增/移除寫回 [ExternalProgramToolbar]，刪光
保留空區段不復活預設。板手圖切自 BITMAP 270 存
image/ext_tool_add.png、ext_tool_remove.png。

未解/推定：添加後名稱取檔名去副檔名（影片未完成添加）、
TortoiseMerge 參數順序 [目前腳本, 選取腳本]、工具列控件
型別無證據。驗證 mock 23 PASS（evidence/editor_toolbar/
test_ext_tools.py），py_compile 通過；GUI 截圖環境不可用
未附，Windows 真機（圖示擷取/原生對話框）待實測。未 commit，
與清單20/21/23 一起等同意打包，exe 仍清單18 版。

## 反編譯修正清單23（Step16，版號不動，設置對話框五頁）

證據先行（evidence/settings_dialog/EVIDENCE.md）：DIALOG 237
外框（左導航 ListBox id1170 93DU、右頁 id1174 307DU、
預設值 id3/確定 id1/取消 id2/設置使用幫助 id1210）、
DIALOG 238 五頁 77 控件逐項 id/座標/文字、STRING 62009
啟動顯示、62013 熱鍵功能五項、62098 定期備份四項、62244
代碼顏色十二類；導航圖示 icon470/469/467/468/466 切存
image/set_*.png。影片勾選狀態非預設證據，不改既有預設。

修正（按鍵精靈9.py）：設置對話框 Notebook 分頁改原版左導航
（圖示+文字、選取深藍白字）+右頁面，尺寸 1040x680 改
820x560；常規補啟動顯示/隱藏下拉（未勾開機啟動停用）；
熱鍵改單一下拉切換五功能+同一擷取框；自動保存核取+間隔
移回自動備份頁、備份資料夾預設顯示 script_backup；腳本
格式顏色清單 12 列+自動下拉+示例標籤；底列設置使用幫助+
預設值/確定/取消。原版沒有的設定（主題/腳本目錄/托盤/
引導等）移第六頁「復刻追加」明標，不冒充原版。共用模式
文字照 DIALOG 238 原文。

未解：開機啟動/啟動顯示 ini 鍵名無證據（沿用自創鍵
startup_hide 明標）、顏色下拉選項清單無 STRING 證據（只
自動/自訂顏色…）。驗證 mock 62 PASS（evidence/
settings_dialog/test_settings.py），py_compile 通過；GUI
截圖環境不可用未附，Windows 真機待實測。未 commit，
清單20/21/22/23 一起等同意打包上傳，exe 仍清單18 版。

## 反編譯修正清單24（Step16，版號不動，設置對話框完全比照原版）

使用者實測清單23 設置頁面與原版明顯不同，要求完全比照原版
設計。證據：DIALOG 237 外框 416x268DU、左導航 id1170
(1,1,93,236)、右頁 id1174 (102,1,307,236)、預設值 id3
(225,245,50,18)/確定 id1 (290,245)/取消 id2 (354,245)/
設置使用幫助 id1210 (8,251,80,10)；DIALOG 238 五頁 77 控件
DU 座標（dialogs.txt）。換算 MS Sans Serif 8pt 基準
x*1.5/y*1.625（96 DPI，settings_du_rect），對話框固定
624x436 不可縮放，五頁控件逐項 place 絕對定位，不再
pack/grid 自由排版。左導航原廠 16x16 圖示+文字、列高
30px、選取鋼藍底白字；字體微軟正黑體 9pt（原版 8pt 對應）。
常規運行優先順序改自繪 trackbar（軌道+六刻度+藍拇指，
點/拖 0..5，刻度標籤照 id-1 座標）；熱鍵五單選說明完整
不截斷；自動備份控件照座標不再大片錯位；腳本格式顏色
清單 89x105DU 無捲軸、示例框單行不重疊；軟體更新照
座標。原版五頁混入的復刻控件（托盤/腳本行重組/系統
日誌/熱鍵說明）移第六頁「復刻追加」明標、同規格版面。
保存/預設值/取消邏輯不變。

附帶修使用者影片實際錯誤：外部工具「畫圖」預設
$SystemPath\mspaint.exe（STRING 62089）在 Windows 11 已
不存在、點了拋 WinError 2；展開路徑不存在時改以檔名經
PATH/App Paths 解析系統別名（mspaint/calc/notepad），
qmacro.ini 原值不改（resolve_ext_tool_launch）。

驗證：mock 49 PASS（evidence/settings_dialog/
test_settings24.py，座標換算表/五頁定位/滑桿/底列/工具
路徑解析），清單20/21/22/23 回歸 165/20/23/62 PASS，
py_compile 全過；Xvfb 實際渲染六頁截圖核對版面
（settings24_*.png，非 Windows 真機，字體度量與 DPI
縮放待真機實測）。exe 仍清單18 版，待 Windows 重打包。

## 反編譯修正清單25（Step16，版號不動，外部工具列一開始空白）

使用者原版實測影片+指示：「完全照原版設計可以添加工具，
移除工具，紀錄在 ini，一開始空白不要紀錄」；補截圖指示
空白區域按一下報錯也要拿掉。證據與更正：STRING 62089
靜態查證為播種範本（0x4345A6 載入字串、0x434600
GetPrivateProfileSectionA 讀 [ExternalProgramToolbar]、區段
為空時 0x434666 WritePrivateProfileSectionA 寫回四工具），
隨附 qmacro.ini 樣本亦含四工具；但使用者實測一開始空白，
以實測+指示為準，清單22「預設四工具」說法更正：不預填、
不寫紀錄。行為：一開始工具列只有添加/刪除兩鈕（無分隔
線），無 ini 不因工具列建檔、ini 已存在也不寫該區段；
添加工具圖示加在兩鈕上方、名稱=檔名含副檔名（影片
mac.exe tooltip/刪除選單實測）、寫入 Name0/Path0…；移除
選單點選即刪、ini 重編號；刪光移除區段紀錄（無其他內容
時檔案刪除），重開不復活；既有 ini 工具照讀照顯示。
空白區域不可點、不留隱形/空白槽按鈕；圖示擷取失敗改
名稱文字標籤明確呈現；清單24 別名解析保留，啟動失敗只
狀態列提示、不跳原始 WinError 2 對話框（編輯器與主視窗
工具選單同）。主視窗工具選單同步一開始空白。

驗證：mock 28 PASS（evidence/editor_toolbar/
test_ext_tools25.py：空白不建 ini、添加紀錄與含副檔名、
移除重編號、刪光區段消失、重啟不復活、既有照讀、空白
區無可點槽/無原始錯誤對話框），清單22 測試改新行為
25 PASS、清單20/21/23/24 回歸 165/20/62/49 PASS、ini
合併 30 PASS（Xvfb），py_compile 全過。Windows 真機待
實測空白工具列與添加/移除。exe 仍清單18 版。

## exe 換版紀錄（清單25 版，Step16 版號不動）

2026-12-27 使用者以清單25 原始碼在 Windows 打包傳回
dist 壓縮包，覆蓋 Release v16-step16 的 QM9.exe 與
QM9_exe.zip（版號/tag 不動，仍只有一個 Release）。
靜態驗證（未執行 exe）：QM9.exe 14,652,475 B、SHA-256
fe792ca048da2e9c6374d76440e3245c7c58fdefec25b66693a5ced
97011ae1a、PE32+ x86-64 GUI、PyInstaller Python 3.13
onefile；封裝內 image 125（含 ext_tool_add/remove、
set_general/hotkey/backup/format/update）、lib 11、
不含 QMScript；主程式與 qm_editor/qm_script 模組查得
清單19-25 標記（Esc 可設定、添加/刪除工具、
ExternalProgramToolbar、一開始空白、檔名含副檔名、
設置五頁與復刻追加、mspaint 別名解析、HotkeyBeep、
[QM9Python]），確認為清單25 版非舊版。QM9_exe.zip 為
新 exe 加 QMScript 61 範例（Enable 全 0、無 ini）。
exe 真機執行待使用者確認，不宣稱已驗證。
