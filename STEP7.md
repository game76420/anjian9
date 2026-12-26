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
