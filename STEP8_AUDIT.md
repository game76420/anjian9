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
