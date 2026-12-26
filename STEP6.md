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
