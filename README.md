# 按鍵精靈9 Python 復刻版（Step16）

免費開源、繁體中文的《按鍵精靈9》復刻版。以 Python 標準函式庫（tkinter + ctypes）為主，搭配 `native/` 的 C/C++ 元件；不使用原版 dll/ocx，插件指令以 Python 原生實作。

腳本支援 `.Q`、Q 語言、VBScript、`Plugin.X.Y`、UserVar 與附件，但不宣稱與原版 100% 通用。硬件模擬、神盾內核保護、部分線上服務等為降級實作，詳見「已知限制」。

![主視窗](截圖/audit16A_main.png)

## 下載

- 原始碼包：[Release v16-step16](https://github.com/game76420/anjian9/releases/tag/v16-step16) 的 `anjian9_step16.zip`。此包**不含任何編譯好的 exe/dll**，只有 Python 與 C/C++ 原始碼、建置腳本、`image/`、`lib/`、`QMScript/` 與 GUI 截圖，降低下載時被防毒啟發式誤判的機會。
- 客戶執行包：Release 的 `QM9_exe.zip`，內含 `QM9.exe`、已編譯的 `native/` C/C++ 元件、`image/`、`lib/` 與 `QMScript/` 61 支範例，解壓後直接執行。

原始碼包不含 native 編譯檔。清單58 起 `build.bat` 發現 `native/` 缺編譯檔時會自動取得：先找放在 `build.bat` 旁邊的 `QM9_native.zip`，沒有就從 GitHub Release 下載 `QM9_exe.zip` 取出 `native/` 元件，失敗才明確報錯並列手動取得方式。注意自動下載的是已發布 Release 的 native 版本；用未發布原始碼打包時，優先放同版 `QM9_native.zip` 在 `build.bat` 旁邊。也可以自行編譯：在 Windows 安裝 Visual Studio C++ 工具、MinGW-w64 或 zig 後執行 `native\build_native.bat`。

清單57 起 `build.bat` 會把 `native/` 元件（含小精靈模板 `qm_elf_runner.exe`）以 `--add-data` 內嵌進 `QM9.exe`，重打包後客戶只需單一 `QM9.exe` 即可打包小精靈，不依賴外部 `native/` 資料夾（外部存在時仍可使用）；範例腳本 `QMScript/` 仍建議放在 `QM9.exe` 旁邊。舊版 `QM9.exe` 未內嵌模板，需重新打包才有效。自行打包需 `native/qm_elf_runner.exe` 等編譯檔，清單58 起缺檔時 `build.bat` 會自動取得（見上），取得失敗才報錯。

## 使用

需要 Python 3.10 以上（Windows 建議 3.13），執行期只用標準函式庫，不需另外安裝套件。

Windows 雙擊：

```text
啟動按鍵精靈9.bat
```

或執行：

```text
python 按鍵精靈9.py
```

範例腳本共 61 支，全部預設 `Enable=0`，需自行勾選啟用，避免誤啟動。

## 專案結構

```text
按鍵精靈9.py          主程式
qm_*.py               編輯器、引擎、設計器、抓抓、錄製、小精靈等模組
啟動按鍵精靈9.bat     原始碼啟動入口
build.bat             Windows 打包 QM9.exe
app.ico               程式圖示
image/                127 張介面圖示
lib/                  11 支 .qml 命令庫
QMScript/             61 支範例腳本
native/               C/C++ 原始碼與建置腳本（原始碼包不含編譯好的 exe/dll）
截圖/                 12 張系統 GUI 截圖
README.md             本說明（專案只保留這一份說明文件）
```

`native/` 包含小精靈執行器、神盾用戶態輔助、32 位元 COM 橋接、找圖找色加速的原始碼。原始碼包不附編譯檔；執行 `native\build_native.bat` 自行編譯，或改下載含編譯檔的 `QM9_exe.zip`。

## 主要功能

- 主視窗、腳本分類、熱鍵與腳本屬性
- 腳本編輯器、命令樹、語法檢查、斷點與單步除錯
- 抓抓：取色、放大鏡、截圖、找圖找色
- 鍵盤滑鼠錄製並自動生成腳本
- 界面設計器、多界面與七種配色
- 附件管理、小精靈打包成單一 exe（免安裝 Python、免 PyInstaller）與自動執行
- 插件命令、命令庫、Excel xlsx、SQLite 與資料庫插件介面
- 神盾選單與用戶態保護

## 小精靈打包

製作小精靈預設輸出單一 `.exe`：以 `qm_elf_runner.exe` 為模板嵌入腳本與引擎，客戶端免安裝 Python、免 PyInstaller，雙擊即可運行。清單57 起模板與 native 輔助元件內嵌於 `QM9.exe`（打包時優先從內嵌位置提取），客戶只需 `QM9.exe`，不依賴外部 `native/` 資料夾；外部 `native/` 存在時仍可補齊輔助元件。原始碼包不含編譯二進位，直接以原始碼打包小精靈前須先編譯 native（`native\build_native.bat`）或改用 `QM9_exe.zip`；模板缺失時程式會明確報錯並列已搜尋路徑，不會改產 zip。輸出格式選 zip 則產原始碼包。

清單61：修正小精靈找不到腳本檔案——ini 改 key=value 無空格寫入、native 提取解析容忍空格、載入缺檔退回根目錄腳本.Q，範例腳本打包後可直接 F10 運行。舊小精靈 exe 需以新版重新打包才有效。

清單60：小精靈熱鍵預設普通模式輪詢（不佔用 F10），與主程式同時開啟也能按 F10 啟動、F12 中止；增強模式被佔用時自動降級輪詢。打包進小精靈的腳本副本自動設為 Enable=1（來源檔不變）。腳本載入失敗時啟動鈕保持可按重試、熱鍵仍註冊並顯示原因，不再按鈕全灰無反應。

### 防毒誤判（Defender）說明

清單59 神盾降級：已移除原生 helper（watchdog/DACL/偵錯器偵測），神盾僅保留隨機標題與引擎異常重啟的用戶態降級，不再提供程序防護，以降低 Windows Defender 誤判。未經商業數位簽章的自動化工具仍可能被誤判，本專案不做免殺或繞過防毒。

被隔離時打包不會再整包失敗：缺少的輔助元件會跳過並在完成訊息明說降級項目（例如神盾改用戶態降級），小精靈仍可運行。想補回完整功能：開「Windows 安全性 → 病毒與威脅防護 → 保護歷程記錄」，確認來源為本程式資料夾後還原檔案，或到「管理設定 → 排除項目」把程式資料夾加入排除，再重新打包。模板 `qm_elf_runner.exe` 等必要檔案被隔離時，程式會明確報錯並提示上述步驟。

原始碼包 `anjian9_step16.zip` 已移除全部編譯二進位（exe/dll），下載誤判機會較低；但內含自動化原始碼與 `.bat` 建置腳本，仍不保證所有防毒都不攔截。客戶包 `QM9_exe.zip` 必須包含 `QM9.exe` 與 native exe/dll 才能直接執行，未簽章原生程式被 Defender 誤判無法完全避免，本專案不做免殺、混淆或繞過防毒。

若確認檔案來自本專案 Release，可向 Microsoft 提交誤判回報：到 <https://www.microsoft.com/en-us/wdsi/filesubmission>，選擇提交檔案、標示為誤判（false positive / not malware），上傳被攔截的 zip 或 exe，填寫偵測名稱與說明「open-source Traditional Chinese automation tool, unsigned open-source automation tool」，送出後保留追蹤編號。Microsoft 更新定義後，重新下載或還原檔案再掃描一次。

## 神盾說明

完整神盾功能需要使用者自備按鍵精靈原版 `ShieldModule.dat`，放在程式目錄、`shield\` 或 `qmacro\shield\`。本專案不提供、不打包原版神盾檔案。

- 未放檔案：使用用戶態降級（僅隨機標題、引擎異常重啟；清單59 已移除 watchdog/DACL/偵錯器偵測/helper）
- 已放檔案：目前只偵測並驗證結構，不載入原版驅動，完整運行不保證

## 打包 exe

在 Windows 先關閉正在執行的舊 QM9，再雙擊 `build.bat`。看到 `SUCCESS` 後，執行專案根目錄新產生的 `QM9.exe`。

`build.bat` 會清除舊打包產物，使用 PyInstaller 打包主程式，並把 `image/`、`lib/`、`native/` 放入 exe；`QMScript/` 不進 exe，需另放在 exe 旁邊。`native/` 缺編譯檔時自動從旁邊的 `QM9_native.zip` 或 GitHub Release `QM9_exe.zip` 取得。

## 已知限制

- 硬件/超級模擬（H/S）不是真硬件，需驅動的部分以普通模擬降級
- 神盾不是原版內核保護，六型目前共用用戶態降級組合
- `.Qe` 加密與簡單遊 `qmn` 為本專案自有格式，不保證與原版互通
- 設計器 v3 寫回已做結構驗證，但未驗證原版 COM 完整相容
- 買賣腳本、會員、雲端腳本、廣告與留言等線上服務為本地降級，不連原版伺服器
- Access / Oracle / SQLServer 需使用者自備對應驅動
- `Media.OCR`、`Sys.GetProcessID` 無原版證據，屬復刻追加並已標示

## 開發原則

版號維持 Step16。修改以原版靜態反編譯證據為準；無證據不自創規則，推定項目明標。原版 exe/dll 只做靜態分析，不執行。

## 清單62 製作視窗小螢幕修正

製作按鍵小精靈視窗依螢幕可用高度自動夾限，使用說明框縮小，底部模板區與生成/退出按鈕在小螢幕與高 DPI（125%/150%）下完整露出，不需手動拉大視窗。

## 清單63 製作視窗外觀統一

主程式「發佈」與編輯器「製作按鍵小精靈」共用同一綠橫幅原版外觀製作視窗，備用製作對話框橫幅同步改綠色；腳本清單、模板、更多設置與生成/退出功能不減，清單62 小螢幕按鈕可見保留。

## 清單64 界面設計與小精靈產出一致

表單高度不再被夾限（605x246 僅預設）、輸入框/下拉/勾選預設值存檔同步、字型映射與標籤換行修正，設計畫面與轉出小精靈界面一致。

## 清單65 多組界面對照測試

六組界面（全控件種類、圖片/背景、多界面、長文字換行、大表單、預設值）逐組設計畫面與小精靈產出對照；修正圖像控件嵌入圖顯示（設計器與 runtime）、單選框左對齊、列表框預設選取、容器標題顯示。
