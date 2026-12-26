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
