# 按鍵精靈9 Python 復刻版（Step16）

免費開源、繁體中文的《按鍵精靈9》復刻版。以 Python 標準函式庫（tkinter + ctypes）為主，搭配 `native/` 的 C/C++ 元件；不使用原版 dll/ocx，插件指令以 Python 原生實作。

腳本支援 `.Q`、Q 語言、VBScript、`Plugin.X.Y`、UserVar 與附件，但不宣稱與原版 100% 通用。硬件模擬、神盾內核保護、部分線上服務等為降級實作，詳見「已知限制」。

![主視窗](截圖/audit16A_main.png)

## 下載

- 完整專案：[Release v16-step16](https://github.com/game76420/anjian9/releases/tag/v16-step16) 的 `anjian9_step16.zip`
- exe：Release 的 `QM9_exe.zip` 或 `QM9.exe`

> Release 的 `QM9.exe` / `QM9_exe.zip` 目前仍是清單25 版，尚未用清單52 原始碼重新打包。要用最後版本，請下載完整專案 zip，在 Windows 執行 `build.bat` 重新打包；或直接用 Python 執行原始碼。

exe 不含範例腳本。只下載 exe 時，請把完整專案內的 `QMScript/` 資料夾放在 `QM9.exe` 旁邊，程式會自動掃描分類。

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

## 診斷工具

雙擊 `qm_diag.exe` 開啟 GUI，按「開始測試」即可一次檢查全工具功能。完成後可：

- 查看逐項 PASS / FAIL / 警告 / 跳過結果
- 複製 `QM9_診斷報告.txt`
- 開啟 `QM9_診斷產物/` 檢查產出檔案

清單51 已在 Windows 11 真機測得 197 PASS、0 FAIL。手動項目只剩真按鍵送到遊戲、重開機自啟；神盾內核層無法自動測試。

## 專案結構

```text
按鍵精靈9.py          主程式
qm_*.py               編輯器、引擎、設計器、抓抓、錄製、小精靈等模組
QM9_診斷.py           診斷工具 Python 段
qm_diag.exe           診斷工具 GUI
啟動按鍵精靈9.bat     原始碼啟動入口
build.bat             Windows 打包 QM9.exe
app.ico               程式圖示
image/                127 張介面圖示
lib/                  11 支 .qml 命令庫
QMScript/             61 支範例腳本
native/               C/C++ 原始碼與編譯好的輔助元件
截圖/                 12 張系統 GUI 截圖
README.md             本說明（專案只保留這一份說明文件）
```

`native/` 包含小精靈執行器、神盾用戶態輔助、32 位元 COM 橋接、找圖找色加速與診斷工具的原始碼及編譯檔。

## 主要功能

- 主視窗、腳本分類、熱鍵與腳本屬性
- 腳本編輯器、命令樹、語法檢查、斷點與單步除錯
- 抓抓：取色、放大鏡、截圖、找圖找色
- 鍵盤滑鼠錄製並自動生成腳本
- 界面設計器、多界面與七種配色
- 附件管理、小精靈打包與自動執行
- 插件命令、命令庫、Excel xlsx、SQLite 與資料庫插件介面
- 神盾選單與用戶態保護

## 神盾說明

完整神盾功能需要使用者自備按鍵精靈原版 `ShieldModule.dat`，放在程式目錄、`shield\` 或 `qmacro\shield\`。本專案不提供、不打包原版神盾檔案。

- 未放檔案：使用用戶態降級保護（watchdog、DACL、隨機標題、偵錯器偵測）
- 已放檔案：目前只偵測並驗證結構，不載入原版驅動，完整運行不保證

## 打包 exe

在 Windows 先關閉正在執行的舊 QM9，再雙擊 `build.bat`。看到 `SUCCESS` 後，執行專案根目錄新產生的 `QM9.exe`。

`build.bat` 會清除舊打包產物，使用 PyInstaller 打包主程式，並把 `image/`、`lib/` 放入 exe；`QMScript/` 不進 exe，需另放在 exe 旁邊。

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
