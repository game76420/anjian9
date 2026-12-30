# -*- coding: utf-8 -*-
"""按鍵精靈9 — Python 復刻版 Step16（繁體中文介面、純 tkinter、套用原版 UI icon）。

主視窗比照原版 2014 綠色主題：綠色標題橫幅、左 icon 直欄
（我的腳本/錄製腳本/抓點抓色/快速引導/設置；原版買腳本/賣腳本為
線上服務，本復刻版不做假功能，改放本機功能）、工具列照原版順序、
腳本目錄＋腳本表格（有效/描述雙行/啟動熱鍵/中止熱鍵/修改時間）、
快速引導頁、狀態列。腳本格式與原版 .Q 通用；執行引擎見 qm_engine.py。
"""
import base64
import configparser
import difflib
import zipfile
import os
import queue
import re  # Step16B 登錄帳號驗證（STRING 62303）
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import webbrowser

import tkinter as tk
from tkinter import ttk, messagebox, filedialog, simpledialog

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from qm_tools import (FONT, FONT_SMALL, FONT_BOLD, FONT_TITLE, COLOR_BG,
                      UiBridge, HotkeyCapture, HotkeyModeListener, HOTKEY_MODES,
                      PickerWindow, RecorderWindow, ask_uservars,
                      parse_uservars_safe, hotkey_display,
                      convert_uservar_value, make_package, build_elf_package, show_text_dialog,
                      center_window, ask_new_script, ask_package, TrayIcon,
                      show_command_help)
from qm_editor import EditorWindow

# 清單24 設置對話框：DIALOG 237/238 對話框單位（DU）→ px。
# MS Sans Serif 8pt 基準（96 DPI）：x 1DU=1.5px、y 1DU=1.625px；
# Windows 125% 縮放時由系統整體放大，與原版影片量測一致。
SETTINGS_DU_X = 1.5
SETTINGS_DU_Y = 1.625
SETTINGS_DIALOG_DU = (416, 270)      # DIALOG 237 外框 416x270DU（evidence31 §2.1）
SETTINGS_NAV_DU = (1, 1, 93, 236)    # DIALOG 237 左導航 ListBox id1170
SETTINGS_PAGE_DU = (102, 1, 307, 236)  # DIALOG 237 右頁 id1174


def settings_du_rect(x, y, w=None, h=None):
    """DU 座標 → px (x, y, w, h)，w/h 為 None 時回 None。"""
    return (round(x * SETTINGS_DU_X), round(y * SETTINGS_DU_Y),
            None if w is None else round(w * SETTINGS_DU_X),
            None if h is None else round(h * SETTINGS_DU_Y))

try:
    from qm_tools import export_qmn
except Exception:
    export_qmn = None
try:
    from qm_runner import show_elf_maker
except Exception:
    show_elf_maker = None
try:
    # Step13 整個關閉停止腳本：與小精靈共用同一條停止/join 路徑
    from qm_runner import (shutdown_engine_threads, join_threads,
                           listener_threads, force_exit_if_residual)
except Exception:
    shutdown_engine_threads = join_threads = listener_threads = None
    force_exit_if_residual = None
try:
    from qm_designer import show_new_script_dialog
except Exception:
    show_new_script_dialog = None
try:
    from qm_help import show_about as _show_about_dialog
    from qm_help import build_time_text as _build_time_text
    from qm_help import (show_beginner_help as _show_beginner_help,
                         show_whatsnew as _show_whatsnew,
                         show_wqm_info as _show_wqm_info,
                         IMPORTER_WIZARD, IMPORTER_STRINGS,
                         importer_conflict_text, format_import_log,
                         upgrade_status_text)
    # Step15C：qmacro.ini 額外鍵 + STRING 未用訊息/篩選（qm_help）
    from qm_help import (qmacro_extra_apply, qmacro_extra_extract,
                         STRING_MESSAGES, tk_filetypes, show_update_reminder,
                         show_compile_progress, show_download_progress,
                         show_auto_upgrade_dialog,
                         show_software_upgrade_dialog,
                         show_browse_qmacro_dialog, show_webbrowser_dialog,
                         SENTENCE_COLOR_CATEGORIES, PROP_DESCRIPTIONS)
except Exception:
    _show_about_dialog = None
    _build_time_text = None
    _show_beginner_help = _show_whatsnew = _show_wqm_info = None
    IMPORTER_WIZARD = IMPORTER_STRINGS = {}
    importer_conflict_text = format_import_log = None
    upgrade_status_text = None
    qmacro_extra_apply = qmacro_extra_extract = None
    STRING_MESSAGES = {}
    PROP_DESCRIPTIONS = {}
    tk_filetypes = None
    show_update_reminder = None
    show_compile_progress = show_download_progress = None
    show_auto_upgrade_dialog = show_software_upgrade_dialog = None
    show_browse_qmacro_dialog = show_webbrowser_dialog = None
    SENTENCE_COLOR_CATEGORIES = ()
try:
    import qm_icons
except Exception:  # 缺 qm_icons.py 時退回純文字，不崩潰
    qm_icons = None
try:
    import qm_shield   # Step13 神盾（用戶態降級：看門狗/標題隨機化）
except Exception:
    qm_shield = None

IMPORT_ERRORS = []
try:
    from qm_script import (QScript, load_q, save_q, new_script, parse_key,
                           normalize_hotkey, parse_hotkey_text,
                           load_qmacro_ini, save_qmacro_ini,
                           migrate_legacy_qmacro_py,
                           QMACRO_CUSTOM_SECTION,
                           QMACRO_CUSTOM_TOOLS_SECTION,
                           qmacro_hotkeys, qmacro_state,
                           pack_sys_hotkey,
                           qmacro_external_tools, qmacro_window_rect)
    try:
        from qm_script import parse_q_text, decode_text
    except Exception:
        parse_q_text = decode_text = None
except Exception as _e:
    IMPORT_ERRORS.append("qm_script 載入失敗：%s" % _e)
    QScript = load_q = save_q = new_script = parse_key = None
    normalize_hotkey = lambda vk, mod=0: (0, 0)  # noqa: E731
    parse_hotkey_text = lambda text: (0, 0)  # noqa: E731
    load_qmacro_ini = save_qmacro_ini = qmacro_hotkeys = None
    migrate_legacy_qmacro_py = None
    QMACRO_CUSTOM_SECTION = "QM9Python"
    QMACRO_CUSTOM_TOOLS_SECTION = "QM9PythonTools"
    qmacro_state = qmacro_external_tools = qmacro_window_rect = None
    pack_sys_hotkey = lambda vk, mod=0: 0  # noqa: E731
    parse_q_text = decode_text = None
try:
    from qm_engine import QMEngine
except Exception as _e:
    IMPORT_ERRORS.append("qm_engine 載入失敗：%s" % _e)
    QMEngine = None
try:
    from qm_win32 import Backend, HotkeyListener, hotkey_beep
except Exception as _e:
    IMPORT_ERRORS.append("qm_win32 載入失敗：%s" % _e)
    Backend = HotkeyListener = None
    hotkey_beep = None

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def _is_frozen():
    """PyInstaller exe 執行（sys.frozen/_MEIPASS）。"""
    return bool(getattr(sys, "frozen", False)
                or getattr(sys, "_MEIPASS", None))


def app_base_dir():
    """可寫資料目錄：exe 執行時為 exe 所在目錄（sys.executable 旁，
    非 _MEIPASS 暫存解壓目錄）；原始碼執行為專案目錄。Step15 chang
    要求：腳本不打包進 exe，QMScript 建在 exe 旁邊。"""
    if _is_frozen():
        return os.path.dirname(os.path.abspath(sys.executable))
    return BASE_DIR


def resource_base_dir():
    """唯讀資源目錄（image/lib 打包進 exe）：frozen 時 _MEIPASS，
    原始碼執行為專案目錄。"""
    return getattr(sys, "_MEIPASS", None) or BASE_DIR


def default_script_dir():
    """預設腳本目錄：<app_base_dir>/QMScript（exe 旁/專案內）。"""
    return os.path.join(app_base_dir(), "QMScript")


def ensure_script_dir(path=None):
    """QMScript 不存在時自動建立（空目錄，清單為空可導入/新建，
    不生成假腳本）；回傳目錄路徑。"""
    folder = path or default_script_dir()
    os.makedirs(folder, exist_ok=True)
    return folder


CONFIG_PATH = os.path.join(app_base_dir(), "qmacro.ini")


def _qmacro_path():
    """唯一設定檔 qmacro.ini（清單18 合併舊 qmacro_py.ini）；
    測試改 CONFIG_PATH 到暫存目錄時自動跟隨，不污染專案。"""
    return os.path.join(os.path.dirname(os.path.abspath(CONFIG_PATH)),
                        "qmacro.ini")
ALL_CATEGORY = "全部腳本"
ROOT_CATEGORY = "未分類"
VERSION_TEXT = "版本號：9.51 Python復刻 Step16"
# 清單32A：照原版 handler URL（evidence30 §4.2：官網 ShellExecute
# tw.vrbrothers.com/qmacro、論壇 bbs.vrbrothers.com）；
# www.anjian.com/bbs.anjian.com 僅見內嵌廣告 HTML，非 handler。
OFFICIAL_URL = "http://tw.vrbrothers.com/qmacro"
FORUM_URL = "http://bbs.vrbrothers.com"

# Step14 工人G（影片4 video4_main.mp4 逐幀證據，見清單4_G.md）：
# 底部跑馬燈兩句輪播（0-1s/5-7s/11s 與 2-4s/8-10s 交替，約每 3 秒換句，
# 間隔為推定）；原文含全形驚嘆號。
MARQUEE_MESSAGES = ("按鍵精靈2014繁體版發佈！", "支持WIN8系統錄製腳本哦！")
# 清單34D：間隔 3000ms 由內嵌 BOTTOM_BAR_AD.HTM marqueeDelay=3000
# 證實（非推定）；兩句文字為影片/遠端底部列內容，內嵌 HTML 三則
# 廣告句（FLASH視頻教程/NT$160會員/遊戲加速工具）為另一版，保留現句。
MARQUEE_INTERVAL_MS = 3000
# 清單34D 底部列（原版無 CStatusBar/msctls_statusbar32；底部為
# WebBrowser 廣告列 BOTTOM_BAR_AD.HTM，evidence34 §3）：左五連結
# 官方教程/命令大全/知識庫/腳本/成為作者＋跑馬燈＋右 官網/論壇。
# href 為原版內嵌 HTML 原文；本版前四改本機頁（降級明標），
# 成為作者/官網/論壇照原 href 開啟。
BOTTOM_BAR_LINKS = (
    ("官方教程", "http://zy.anjian.com/videomanual/index.html"),
    ("命令大全", "http://zy.anjian.com/index.php?action-category-catid-14"),
    ("知識庫", "http://zy.anjian.com/index.php?action-study"),
    ("腳本", "http://zy.anjian.com/index.php?action-script"),
    ("成為作者", "http://www.anjian.com/sellscript/sellscript.html"),
    ("官網", "http://tw.vrbrothers.com/qmacro"),
    ("論壇", "http://bbs.vrbrothers.com"),
)
SELL_SCRIPT_URL = BOTTOM_BAR_LINKS[4][1]
# 清單34D MENU 全表（17 個，evidence34 §3 逐項）：主視窗無選單列
# （MENU 128 僅 NULL 佔位）；右鍵 156（選中）/157（空白）由
# handler 0x467e90 依選取數載入；托盤 250；幫助 436；其餘屬
# 編輯器/設計器/工具（139/158/159/209/214/256/264/348/355/447/
# 473/570），不在主程式選單重複實作。本檔 ▾ 彈出選單為復刻追加
# 入口（原版無），項目文字照原版 MENU/STRING，順序見 _build_menu。
ORIGINAL_MENU_IDS = (128, 139, 156, 157, 158, 159, 209, 214, 250,
                     256, 264, 348, 355, 436, 447, 473, 570)
TRAY_MENU_ITEMS = ("顯示主視窗", "運行腳本", "關閉按鍵精靈")  # MENU 250
HELP_MENU_ITEMS = ("幫助(&H)", "按鍵精靈官網", "按鍵精靈論壇",
                   "關於 (&A)...")  # MENU 436（論壇後分隔線）
# 清單34D DIALOG 163/1005（evidence34 §1）：163 為 CHILD 354x28DU
# 窗格（隱藏 SysTabControl32 id1102「Tab1」90x10＋可見排序下拉
# ComboBox id1215 152x125 CBS_SORT|CBS_DROPDOWN＋SS_ETCHEDVERT
# 分隔線）；1005 為 POPUP 60x42DU 空彈窗（WS_CAPTION|WS_SYSMENU|
# DS_MODALFRAME，無控件無標題）。兩者 .text 無模板建立引用、
# 無 DLGINIT、STRING 163/1005 皆空，用途未解（疑舊版殘留/保護區
# 建立），不做假 UI，僅記錄證據常數。
DIALOG_163_EVIDENCE = {"size_du": (354, 28), "implemented": False,
                       "controls": ((1102, "SysTabControl32", "Tab1"),
                                    (1215, "ComboBox", "")),
                       # 清單35D：MFC message map 全掃 id1215 無 handler、
                       # 全表無 TCN_SELCHANGE/SELCHANGING handler；
                       # id1102 兩 handler 分屬 DIALOG 597/149；
                       # push 163 四處皆非模板建立。用途仍未解。
                       "msgmap_handler_1215": None,
                       "tcn_handler": None}
DIALOG_1005_EVIDENCE = {"size_du": (60, 42), "implemented": False,
                        "controls": (),
                        # 清單35D：message map id1005 無 handler；
                        # push 1005 三處皆控件 DDX，非模板建立。
                        "msgmap_handler_1005": None}
# 清單35D MENU 全表（17 個逐項 id/文字，evidence35 §5；分隔=id0
# 空文字，子選單以巢狀 tuple 記）。主視窗無選單列（128 佔位）；
# 156 尾空項 id0 為資源原樣（程式 ModifyMenu 32882 令腳本有效/
# 無效因資源無此項而不顯示，見 evidence35）；158 無載入點疑殘留；
# 264/447 無 message map handler；209 滑鼠熱鍵多無 handler
# （動態處理推定）。現版右鍵/下拉順序與此表一致（測試驗證）。
ORIGINAL_MENU_TABLE_35D = {
    128: ((65535, "NULL"),),
    139: ((32772, "語句下移"), (32773, "語句上移"), (32774, "語句刪除"),
          (0, ""), (32862, "設置中斷點"), (0, ""), (57635, "剪下"),
          (57634, "複製"), (57637, "貼上"), (0, ""), (57607, "列印")),
    156: ((32810, "修改腳本"), (32811, "刪除腳本"),
          (33009, "複製到當前分類"),
          ("複製到分類", ((1000, "未分類"),)),
          ("移動到分類", ((0, "未分類"),)),
          (33015, "查看原始檔案"), (0, ""), (32884, "導出腳本"),
          (32817, "製作按鍵小精靈"), (32814, "分享腳本源碼"),
          (32885, "製作簡單遊腳本"), (32855, "製作加密腳本"), (0, ""),
          (32857, "運行腳本"), (0, ""), (33008, "對比腳本"), (0, ""),
          (32808, "刷新腳本列表"), (0, "")),
    157: ((32809, "新建腳本"), (32812, "錄製腳本"), (32813, "導入腳本"),
          (32883, "備份所有腳本"), (0, ""), (32815, "全部有效"),
          (32816, "全部無效"), (0, ""), (32808, "刷新腳本列表")),
    158: ((32772, "語句下移"), (32773, "語句上移"), (32774, "語句刪除"),
          (0, ""), (57635, "剪下"), (57634, "複製"), (57637, "貼上"),
          (0, ""), (57607, "列印")),
    159: ((32865, "記錄鍵盤操作"), (32864, "記錄滑鼠點擊"),
          (32769, "記錄滑鼠移動軌跡")),
    209: (("鍵盤熱鍵", ((0, "Shift"), (1, "Ctrl"), (2, "Alt"), (0, ""))),
          ("滑鼠熱鍵", ((32796, "左鍵按下"), (32797, "左鍵彈起"),
                        (32798, "左鍵雙擊"), (0, ""), (32799, "右鍵按下"),
                        (32800, "右鍵彈起"), (32801, "右鍵雙擊"), (0, ""),
                        (32802, "中鍵按下"), (32803, "中鍵彈起"),
                        (32804, "中鍵雙擊"), (0, ""),
                        (32805, "滾輪向下滾動"), (32806, "滾輪向上滾動")))),
    214: ((57642, "選擇所有"), (0, ""), (57635, "剪下"), (57634, "複製"),
          (57637, "貼上"), (0, ""), (57643, "復原"), (57644, "重做"),
          (0, ""), (33012, "全部展開"), (33013, "全部折疊"), (0, ""),
          (33014, "批註"), (57636, "查找"), (57641, "查找並替換"),
          (0, ""), (57607, "列印")),
    250: ((32858, "顯示主視窗"),
          ("運行腳本", ((65535, "請選擇要運行的腳本"),)),
          (32859, "關閉按鍵精靈")),
    256: ((32866, "大圖示"), (32867, "小圖示"), (32868, "列表"),
          (32869, "詳細資訊")),
    264: ((32870, "青銅級A型神盾（穩定性好）"), (32871, "青銅級B型神盾"),
          (32872, "白銀級A型神盾"), (32873, "白銀級B型神盾"),
          (32874, "黃金級A型神盾"),
          (32875, "黃金級B型神盾（功能強大）")),
    348: (("open", ((0, "這是open功能表的預留位置，保持這個字串儘量"
                        "複雜，以免衝突"),)),
          ("write", ((32996, "保存腳本"), (33016, "保存所有腳本"))),
          ("publish", ((32884, "導出腳本"), (32817, "製作按鍵小精靈"),
                       (32814, "分享腳本源碼"),
                       (32885, "製作簡單遊腳本"),
                       (32855, "製作加密腳本")))),
    355: ((32998, "修改"), (33010, "新建"), (33062, "導出"),
          (33011, "刪除"), (32999, "刷新")),
    436: ((32820, "幫助(&H)"), (33060, "按鍵精靈官網"),
          (33061, "按鍵精靈論壇"), (0, ""), (32784, "關於 (&A)...")),
    447: ((33051, "使用按鍵精靈製作界面"), (33052, "選擇OCX界面..."),
          (33053, "沒有設置界面")),
    473: ((57635, "剪下(&T)"), (57634, "複製(&C)"), (57637, "貼上(&P)"),
          (33035, "刪除(&D)"), (0, ""), (33065, "置於頂層"),
          (33066, "置於底層"), (0, ""), (33071, "鎖定"),
          (33072, "解鎖")),
    570: ((33064, "查看腳本"), (0, ""), (57637, "粘帖"),
          (57642, "全選")),
}
# 清單35D 主程式快捷鍵（原版無 ACCELERATOR 資源、選單文字無
# \t 標記；F10 啟動見 DIALOG 182/STRING，Delete 刪腳本見
# WM_KEYDOWN handler 0x428bf0 脈絡）。▾ 彈出選單為復刻追加。
MAIN_SHORTCUTS_35D = (("F10", "運行選中腳本"), ("Delete", "刪除腳本"),
                      ("雙擊", "修改腳本"), ("右鍵", "MENU 156/157"))
# 清單35D 底部列內嵌跑馬燈三則（BOTTOM_BAR_AD.HTM 原文，
# marqueeDelay=3000）；現版兩句為影片/遠端版，兩版並存明標，
# 何者為準未解，不擅自換句。
BOTTOM_BAR_MARQUEE_EMBEDDED = (
    ("按鍵精靈FLASH視頻教程",
     "http://zy.anjian.com/videomanual/index.html"),
    ("只需NT$160元即可成為會員",
     "http://ec.softking.com.tw/sale/index.asp?id=6274"),
    ("超好用的遊戲加速工具",
     "http://tw.vrbrothers.com/speeder/speeduptips.htm"),
)
# Step15（chang 要求）：範例腳本只以外部 .Q 存在 QMScript 資料夾
# （專案 zip 內附、exe 不打包），代碼不寫死範例內容/清單/分類；
# 分類由 QMScript 資料夾結構決定，QMScript 為空清單為空。
# 原版綠色主題（依證據圖取色）
COLOR_GREEN = "#1faa59"
COLOR_GREEN_DARK = "#178a47"
COLOR_GREEN_LIGHT = "#dff2e3"
COLOR_TILE = "#d7ecd4"
COLOR_SELECT = "#fdeec9"      # 選中列米黃底
COLOR_RAIL_BG = "#f0f0f0"
COLOR_RAIL_FG = "#555555"
COLOR_CAT_SEL = "#3b7ca7"     # 腳本目錄選中藍灰底
COLOR_ICON_GRAY = "#7a8a99"

# 主題：綠色（2014 風）/藍色（9 版風），設置中切換、即時套用
THEMES = {
    "green": {"main": COLOR_GREEN, "dark": COLOR_GREEN_DARK,
              "light": COLOR_GREEN_LIGHT, "tile": COLOR_TILE,
              "tile_hover": "#c9e4c4", "sub_fg": "#d9f2e2", "label": "綠色（2014 風）"},
    "blue": {"main": "#5495b1", "dark": "#316a90",  # Step14I 量測橫幅中段#5495b1/分頁底#d7f1f9
             "light": "#d7f1f9", "tile": "#d6e9f5",
             "tile_hover": "#bcd9ee", "sub_fg": "#d6e9f5", "label": "藍色（9 版風）"},
}

HELP_TEXT = """按鍵精靈9 — Python 復刻版 使用說明
========================================

【基本操作】
1. 左側 icon 直欄切換：我的腳本 / 錄製腳本 / 抓點抓色 / 快速引導 / 設置。
2. 腳本目錄選擇分類，右側表格勾選「有效」表示啟用其全域熱鍵
   （預設啟動 F10、中止 F12；全部中止熱鍵原版主畫面為空白，
   需自行在腳本屬性/設置中設定）。
3. 雙擊腳本開啟編輯器；選取後按工具列「運行」或啟動熱鍵執行，
   「暫停/繼續/停止」控制運行中的腳本，「全部停止」停止全部腳本。
4. 腳本目錄下方 ＋ 新增分類、× 刪除分類、↻ 刷新。
5. 工具列「導入」直接開啟檔案對話框，選 .Q 腳本（可多選）複製進目前分類；
   文件選單「導入腳本（貼上內容）…」保留原 DIALOG 192 貼上/讀取嚮導。
   「發佈▾」可製作按鍵小精靈或輸出加密腳本（.Qe，本復刻版格式，可開啟運行）。
6. 工具列右側「任務管理器」可查看與控制所有運行中的腳本。
7. 右側「腳本屬性」面板可修改描述/熱鍵/循環後按「保存」寫回；
   「快查」輸入關鍵字即時過濾列表。右鍵腳本可設定「定時運行」。
8. 底部連結：官方網站/命令大全/腳本庫/運行日誌/論壇。
9. 設置可切換綠色（2014 風）/藍色（9 版風）主題，即時套用。

【腳本相容性】
- 直接讀寫原版 .Q 腳本檔（含熱鍵、循環、附件、UserVar 設置）。
- 腳本語言為按鍵精靈 Q 語言（VBScript 超集），支援
  KeyPress/MoveTo/LeftClick/Delay/FindColor/FindPic/IfColor 等基本命令，
  以及 Plugin.Window、Plugin.File、Plugin.Color 等插件命令寫法
  （背後為本程式的 Python 實作，不載入原版插件）。
- 顏色格式與原版相同，為 BGR 十六進位字串（"0000FF" 為紅色）。
- 禁止重複運行：腳本 RunOnce=1 時，運行中再按啟動熱鍵不會重複啟動。

【循環方式】
- 按次數循環：執行指定次數後停止。
- 循環到按中止鍵：一直重複執行，直到按下中止熱鍵。
（Repeat Type 對應關係為依原版範例推定：0=次數、1=到中止鍵。）

【製作按鍵小精靈】
選取腳本後按「發佈▾ → 製作按鍵小精靈」，會把腳本與執行引擎打包成 zip，
解壓後執行「啟動小精靈.bat」即可單獨運行該腳本。

【注意事項】
- 全域熱鍵與滑鼠/鍵盤模擬在 Windows 上效果最佳；
  非 Windows 環境僅供編輯與語法檢查。
- 執行腳本前請先確認目標視窗，中止熱鍵預設 F12；全部中止熱鍵預設空白（原版主畫面證據）。
"""

ABOUT_TEXT = """按鍵精靈9 — Python 復刻版 Step16
========================================
以純 Python（tkinter/ctypes）復刻按鍵精靈9 的介面與腳本功能，
UI icon 由原版程式靜態導出套用（image/），無插件，繁體中文介面，
腳本與原版 .Q 格式通用。
主視窗比照原版綠色主題；原版買腳本/賣腳本/會員為線上服務，
本復刻版左欄改放本機功能（錄製腳本/抓點抓色/設置）。

原版版本參考：9.51.11790
本復刻版為學習與相容用途，與原作者無關。
"""


def _widget_alive(widget):
    try:
        return bool(widget.winfo_exists())
    except Exception:
        return False


def _dialog_keys(win, widgets=(), focus=None, on_escape=None,
                 on_return=None):
    """Step14 工人C：對話框 tab 順序/預設焦點/Enter/Esc 統一接線。

    Win32 DIALOG 模板控件序即 tab 序；Tk 預設依建立序，pack(side=right)
    的按鈕列會與視覺序相反，故明列 widgets 依視覺/模板序循環。
    on_return=None 時不綁 Enter（內含多行 Text 的對話框避免誤觸）。"""
    order = [w for w in widgets if w is not None]
    for index, widget in enumerate(order):
        def _tab(_event, i=index, step=1):
            order[(i + step) % len(order)].focus_set()
            return "break"
        widget.bind("<Tab>", lambda e, i=index: _tab(e, i, 1))
        widget.bind("<Shift-Tab>", lambda e, i=index: _tab(e, i, -1))
        widget.bind("<ISO_Left_Tab>", lambda e, i=index: _tab(e, i, -1))
    if on_escape is not None:
        win.bind("<Escape>", lambda _e: (on_escape(), "break")[1])
    if on_return is not None:
        win.bind("<Return>", lambda _e: (on_return(), "break")[1])
    target = focus if focus is not None else (order[0] if order else None)
    if target is not None:
        win.after_idle(target.focus_set)
    return win


def _bind_wheel_scroll(widget, canvas, recursive=True):
    """Step16：滾輪捲 canvas（Windows <MouseWheel>+Linux Button-4/5），
    遞迴綁子控件含下拉框；recursive=False 只綁本體防雙倍捲動。"""
    def handler(event):
        if getattr(event, "num", None) == 4:
            units = -3
        elif getattr(event, "num", None) == 5:
            units = 3
        else:
            units = -3 if event.delta > 0 else 3
        canvas.yview_scroll(units, "units")
        return "break"
    stack = [widget]
    while stack:
        w = stack.pop()
        for seq in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            w.bind(seq, handler, add="+")
        if recursive:
            stack.extend(w.winfo_children())


class MainWindow:
    """主視窗。建立方式：root = tk.Tk(); MainWindow(root); root.mainloop()"""

    def __init__(self, root):
        self.root = root
        root.title("按鍵精靈 9.51.11790版")
        root.configure(bg="white")
        root.geometry("1045x718")  # 原圖1057x762含標題列
        root.minsize(920, 600)
        self._icons = {}           # PhotoImage 參照保留（防 GC 消失）
        if qm_icons is not None:
            qm_icons.set_window_icon(root, "app")
        root.protocol("WM_DELETE_WINDOW", self._close)

        self.settings = self._load_settings()
        # Step14K D19：主視窗位置讀 qmacro.ini
        # [CQMacroMainFrameLastPos]（尺寸合理且在螢幕內才套用，
        # 原版該機狀態不硬套）
        if self._qmacro_data and qmacro_window_rect is not None:
            _rect = qmacro_window_rect(self._qmacro_data,
                                       "CQMacroMainFrameLastPos")
            if _rect and 920 <= _rect["width"] <= root.winfo_screenwidth() \
                    and 600 <= _rect["height"] <= \
                    root.winfo_screenheight():
                root.geometry("%dx%d+%d+%d" % (
                    _rect["width"], _rect["height"],
                    max(0, _rect["left"]), max(0, _rect["top"])))
        self._apply_theme_colors(self.settings.get("theme", "blue"))
        _saved_dir = self.settings.get("script_dir") or ""
        _meipass = getattr(sys, "_MEIPASS", None)
        if _meipass and os.path.abspath(_saved_dir).startswith(
                os.path.abspath(_meipass) + os.sep):
            _saved_dir = ""  # 暫存解壓目錄內的舊路徑失效
        self.script_dir = _saved_dir or default_script_dir()
        try:
            ensure_script_dir(self.script_dir)
        except OSError:
            pass
        self.scripts = {}          # path -> QScript（載入失敗為 None）
        self.running = {}          # path -> dict(engine, thread, stop_flag, paused, started)
        self.current_category = ROOT_CATEGORY
        self.current_page = "scripts"
        # Step14G：表頭排序（None=影片4原始列序）與跑馬燈狀態
        self._sort_column = None      # enable/begin/stop/desc
        self._sort_reverse = False
        self._header_labels = {}
        self._marquee_index = 0
        self._marquee_after = None
        self._status_at = 0.0
        self.backend = None
        if Backend is not None:
            try:
                self.backend = Backend()
            except Exception as exc:
                IMPORT_ERRORS.append("後端初始化失敗：%s" % exc)
        self.bridge = UiBridge(root, trace_cb=self._trace)
        self.hotkeys = None
        # 熱鍵擷取期間暫停全域熱鍵：已註冊的 F10 等被系統吃掉會擷取
        # 不到（Oliver Luo 反應），擷取結束再重新註冊。
        if HotkeyCapture is not None:
            HotkeyCapture.suspend_hooks.append(self._suspend_hotkeys)
        self._hotkey_actions = {}  # id -> (action, path)
        # 熱鍵監聽執行緒 -> 主執行緒（tk 非執行緒安全，同 qm_runner 作法；
        # 原直接在監聽執行緒呼叫 root.after，Windows 上可能靜默不觸發）
        self._hotkey_queue = queue.Queue()
        # 清單19：熱鍵註冊衝突（1409）提示佇列（監聽執行緒入列、
        # 主執行緒顯示；舊版未接 on_error，衝突靜默沒反應，
        # 使用者只覺得「熱鍵抓不到」）
        self._hotkey_error_queue = queue.Queue()
        self._hotkey_poll_id = self.root.after(50, self._poll_hotkeys)
        # F10 是 Windows 選單啟動鍵：主視窗聚焦時攔截，避免只啟動選單
        # 卻無任何回饋（見 _on_f10_key）
        self.root.bind("<F10>", self._on_f10_key)
        self._rail_items = {}      # key -> (frame, canvas, label)
        self._task_win = None
        self._recent_paths = []
        self._search_text = ""       # 快查過濾文字
        self._prop_panel_visible = True
        self._prop_path = None       # 屬性面板目前編輯的腳本
        self.schedules = []          # 定時運行 [{path, when, desc, daily, after_id}]
        self.run_log = []            # 運行日誌 [(時間, 腳本, 結果)]
        self._log_win = None
        self._editors = []           # 開啟中的編輯器（自動保存用）
        self._autosave_after_id = None
        self._closing = False        # Step13：整個關閉中，禁止再啟動腳本
        self._tool_windows = []      # 抓抓/錄製視窗（關閉時停跟隨/錄製）
        self._bg_threads = []        # 背景執行緒 [(thread, state)]（備份）
        # Step13 神盾控制器（MENU264 六型；原版內核驅動降級明說，
        # 見 qm_shield.py 說明）
        self._shield_btn = None
        self._shield = qm_shield.ShieldController(
            root, get_running=lambda: list(self.running),
            restart_script=lambda p: (not self._closing)
            and self.run_script(p)) if qm_shield else None

        self._setup_styles()
        self._build_menu()
        self._build_banner()
        self._build_statusbar()
        self._build_body()
        self.refresh()
        # 啟動顯示快速引導或我的腳本，依設定（快速引導頁「不再顯示」）
        # [MacroMgr] ActiveTab 還原（0寫腳本/1買腳本/2賣腳本/3會員，
        # 對應為推定；缺 qmacro.ini 時照舊寫腳本頁）
        _tab_pages = ("scripts", "find", "sell", "member")
        _active = int(self.settings.get("active_tab", 0) or 0)
        self.show_page(_tab_pages[_active]
                       if self._qmacro_data and 0 < _active < 4
                       else "scripts")
        self._apply_run_priority()
        try:
            root.update_idletasks()
        except Exception:
            pass
        # 清單18：記錄啟動位置，關閉時未移動不寫視窗位置
        self._initial_window_rect = self._current_window_rect()
        self._periodic_backup()
        self._schedule_autosave()
        self._check_autosave_recovery()
        self._init_tray()
        # Step13 神盾：看門狗重啟後恢復運行中腳本清單（狀態檔記錄）
        if self._shield is not None:
            _restore = self._shield.check_restore()
            for _path in _restore:
                self.run_script(_path)
            if _restore:
                self._set_status(
                    "神盾看門狗已重啟程式並恢復 %d 個腳本（%s）。"
                    % (len(_restore), self._shield.last_text()))
        if getattr(self, "_config_migration_error", ""):
            self._set_status(self._config_migration_error)
        elif IMPORT_ERRORS:
            self._set_status("模組載入警告：" + "；".join(IMPORT_ERRORS))
        elif not self.scripts:
            self._set_status("就緒 — QMScript 資料夾尚無腳本，按「新建」建立第一個腳本。")

    # STRING 62098 定期自動備份選項（0 不備份/1 每天/2 每星期/3 每月第一次啟動）
    BACKUP_PERIODS = ("不自動備份腳本",
                      "每天第一次啟動按鍵精靈時自動備份腳本",
                      "每星期第一次啟動按鍵精靈時自動備份腳本",
                      "每月第一次啟動按鍵精靈時自動備份腳本")

    def _backup_period_key(self, mode):
        now = time.localtime()
        if mode == 1:
            return time.strftime("%Y-%m-%d", now)
        if mode == 2:
            return "%04d-W%02d" % (now.tm_year,
                                   int(time.strftime("%U", now)))
        if mode == 3:
            return time.strftime("%Y-%m", now)
        return ""

    def _periodic_backup(self):
        """定期自動備份腳本（DIALOG 238＋STRING 62098 四選項）：
        本期（日/週/月）第一次啟動時把全部腳本打包 zip 到備份資料夾。"""
        try:
            mode = int(self.settings.get("auto_backup_periodic", 0) or 0)
        except (TypeError, ValueError):
            mode = 0
        if mode not in (1, 2, 3):
            return
        period = self._backup_period_key(mode)
        if self.settings.get("last_backup_date") == period:
            return
        paths = sorted(self.scripts)
        if not paths:
            return
        folder = self.settings.get("backup_dir") or os.path.join(
            app_base_dir(), "備份")
        try:
            os.makedirs(folder, exist_ok=True)
            target = os.path.join(
                folder, "備份腳本_%s.zip" % time.strftime("%Y%m%d"))
            with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as zf:
                for path in paths:
                    zf.write(path, os.path.relpath(path, self.script_dir))
            self.settings["last_backup_date"] = period
            self._save_settings()
            self._set_status("定期自動備份完成：%s" % target)
        except Exception:
            pass

    # ------------------------------------------------------------ 自動保存
    def _schedule_autosave(self):
        """使用自動保存功能，時間間隔（DIALOG 238，分鐘；0=關閉）。"""
        if self._autosave_after_id:
            try:
                self.root.after_cancel(self._autosave_after_id)
            except tk.TclError:
                pass
            self._autosave_after_id = None
        try:
            minutes = int(self.settings.get("auto_save_interval", 0) or 0)
        except (TypeError, ValueError):
            minutes = 0
        if minutes > 0:
            self._autosave_after_id = self.root.after(
                minutes * 60 * 1000, self._autosave_tick)

    def _autosave_tick(self):
        self._autosave_after_id = None
        saved = self.autosave_editors()
        if saved:
            self._set_status("自動保存完成：%s" % "、".join(saved))
        self._schedule_autosave()

    def autosave_editors(self):
        """自動保存開啟中且已修改的編輯器；另存「%s自動備份」副本
        （STRING 62231），供異常退出恢復（STRING 62230）。回傳名稱清單。"""
        saved = []
        self._editors = [e for e in self._editors
                         if _widget_alive(e)]
        for editor in list(self._editors):
            if not getattr(editor, "_modified", False):
                continue
            qs = getattr(editor, "qscript", None)
            path = getattr(qs, "path", None) if qs is not None else None
            try:
                if hasattr(editor, "get_code") and qs is not None:
                    qs.script = editor.get_code()
                if path and save_q is not None:
                    folder = self.settings.get("backup_dir") or os.path.dirname(path)
                    os.makedirs(folder, exist_ok=True)
                    stem = os.path.splitext(os.path.basename(path))[0]
                    backup = os.path.join(folder, "%s自動備份.Q" % stem)
                    save_q(qs, backup)
                if hasattr(editor, "save"):
                    editor.save()
                saved.append(os.path.basename(path) if path else "未命名腳本")
            except Exception:
                continue
        if saved:
            self.refresh()
        return saved

    def _check_autosave_recovery(self):
        """STRING 62230：檢測到上次異常退出自動保存檔時詢問是否立刻編輯。
        判定（推定）：自動備份檔比原腳本新。"""
        folder = self.settings.get("backup_dir") or ""
        candidates = []
        search_dirs = [folder] if folder else []
        search_dirs.append(self.script_dir)
        for base in search_dirs:
            if not base or not os.path.isdir(base):
                continue
            for root_dir, _dirs, files in os.walk(base):
                for name in files:
                    if name.endswith("自動備份.Q"):
                        candidates.append(os.path.join(root_dir, name))
        for backup in sorted(candidates):
            stem = os.path.basename(backup)[:-len("自動備份.Q")]
            original = None
            for path in self.scripts:
                if os.path.splitext(os.path.basename(path))[0] == stem:
                    original = path
                    break
            try:
                if original and os.path.getmtime(backup) <= \
                        os.path.getmtime(original):
                    continue
            except OSError:
                continue
            if messagebox.askyesno(
                    "按鍵精靈",
                    "檢測到您上次編輯腳本時異常退出，腳本已經被自動保存為"
                    "“%s”，是否要立刻編輯這個腳本？"
                    % os.path.basename(backup), parent=self.root):
                try:
                    qs = load_q(backup)
                    qs.path = original or backup
                    self._open_editor(qs)
                except Exception as exc:
                    messagebox.showerror("自動保存恢復",
                                         "載入失敗：%s" % exc,
                                         parent=self.root)
            break

    # ------------------------------------------------------------ 系統托盤
    def _init_tray(self):
        """Windows 系統托盤；非 Windows/失敗時停用，不影響主視窗。

        原版行為（清單34D，handler 0x487530）：uID=1、tip=STRING
        119「按鍵精靈」、callback 0x467；左鍵按下還原＋SW_RESTORE，
        右鍵按下時視窗可見→還原、不可見→彈 MENU 250（顯示主
        視窗/運行腳本▸分類▸腳本/關閉按鍵精靈）；最小化（lParam
        非零）無條件 SW_MINIMIZE 後 SW_HIDE 到托盤。TrayIcon 已照
        原版改為按下觸發＋右鍵分可見狀態（清單34 彙整修）；
        minimize_to_tray 設定開關為復刻追加（原版無此 ini 鍵）。
        """
        self.tray = None
        try:
            tray = TrayIcon(
                tooltip="按鍵精靈",  # STRING 119
                on_show=lambda: self.root.after(0, self._restore_from_tray),
                on_exit=lambda: self.root.after(0, self._close),
                # MENU 250「運行腳本」子選單：列出腳本供點選運行
                get_scripts=lambda: [(os.path.basename(path), path)
                                     for path in sorted(self.scripts)],
                on_run_script=lambda path: self.root.after(
                    0, lambda: self.run_script(path)),
                is_visible=lambda: self.root.state()
                not in ("withdrawn", "iconic"))
            if tray.start():
                self.tray = tray
                self.root.bind("<Unmap>", self._on_unmap)
        except Exception:
            self.tray = None

    def _on_unmap(self, event):
        # 最小化到托盤（僅 Windows 且托盤可用、設定開啟時）
        if event.widget is not self.root:
            return
        if (self.tray is not None and self.settings.get("minimize_to_tray", 1)
                and self.root.state() == "iconic"):
            self.root.withdraw()
            self._set_status("已最小化到系統托盤（托盤選單：顯示主視窗/運行腳本/關閉按鍵精靈）。")

    def _restore_from_tray(self):
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()

    def _icon(self, name, scale=None, subsample=None):
        """原版 icon（qm_icons 載入，缺檔回 None 退回文字）。"""
        if qm_icons is None:
            return None
        key = (name, scale, subsample)
        if key not in self._icons:
            img = qm_icons.get_icon(name, master=self.root, scale=scale)
            if img is not None and subsample:
                try:
                    img = img.subsample(subsample, subsample)
                except Exception:
                    pass
            self._icons[key] = img
        return self._icons[key]

    def _setup_styles(self):
        style = ttk.Style(self.root)
        # Step14I PIL量測: 原版對話框/面板底#f3f3f3, clam預設#d9d9d9過暗
        style.configure(".", background="#f3f3f3", foreground="#222222",
                        font=FONT_SMALL)
        style.configure("TButton", background="#f0f0f0", padding=(8, 3))
        style.map("TButton", background=[("active", "#e5f1fb"),
                                         ("disabled", "#f0f0f0")])
        style.configure("TNotebook.Tab", background="#e9e9e9",
                        padding=(10, 3))
        style.map("TNotebook.Tab",
                  background=[("selected", "white")])
        style.configure("Treeview", background="white",
                        fieldbackground="white", rowheight=20)
        style.configure("Vertical.TScrollbar", width=13,  # Step14I 量測捲軸13px
                        troughcolor="#f0f0f0", background="#cdcdcd")
        style.configure("Horizontal.TScrollbar", width=13,
                        troughcolor="#f0f0f0", background="#cdcdcd")
        style.map("Treeview", background=[("selected", "#cce8ff")],
                  foreground=[("selected", "black")])
        style.configure("Scripts.Treeview", rowheight=21,  # Step14I 量測列高21
                        font=("微軟正黑體", 9),
                        background="white", fieldbackground="white")
        style.configure("Scripts.Treeview.Heading",
                        font=("微軟正黑體", 9, "bold"),
                        background="#f1f1f1")  # Step14I 量測表頭#f1f1f1
        style.map("Scripts.Treeview",
                  background=[("selected", COLOR_SELECT)],
                  foreground=[("selected", "black")])
        style.configure("Cats.Treeview", rowheight=31,  # Step14I 量測分類列31
                        font=("微軟正黑體", 9), indent=8,
                        background="white", fieldbackground="white")
        style.configure("Recent.Treeview", rowheight=38,  # Step15B 兩行文字需38
                        font=("微軟正黑體", 9),
                        background="white", fieldbackground="white",
                        borderwidth=0)
        style.map("Recent.Treeview",
                  background=[("selected", COLOR_SELECT)],
                  foreground=[("selected", "black")])
        style.map("Cats.Treeview",
                  background=[("selected", COLOR_CAT_SEL)],
                  foreground=[("selected", "white")])

    # ------------------------------------------------------------ 設定
    def _load_settings(self):
        settings = {"stop_hotkey": 123, "stop_hotkey_mod": 0,
                    "all_stop_hotkey": 0, "all_stop_hotkey_mod": 0,
                    "minimize_on_run": 0, "show_guide": 1, "script_dir": "",
                    "new_script_no_dialog": 0, "minimize_to_tray": 1,
                    "autostart": 0, "startup_hide": 0, "default_run_once": 0, "theme": "blue",
                    # 以下欄位出處：DIALOG 237/238 設置（常規/熱鍵/自動備份/
                    # 腳本格式/軟體更新）
                    # 清單15E：sound_tip 預設 1（原版 qmacro.ini
                    # [General] HotkeyBeep 缺鍵預設 1，靜態證據見
                    # qm_win32.HOTKEY_BEEP_TONES 註解）
                    "sound_tip": 1, "run_priority": 2, "hotkey_mode": 0,
                    "auto_backup_periodic": 0, "backup_dir": "",
                    "auto_backup_on_save": 0, "auto_save_interval": 0,
                    "editor_autocomplete": 1, "editor_strip_blank": 0,
                    "export_annotation": 0, "auto_check_upgrade": 1,
                    "last_backup_date": "",
                    # 腳本格式接線（DIALOG 238 設置編輯器字體/普通視圖代碼顏色；
                    # 顏色分類照 STRING 62244，預設色為推定）
                    "editor_font_family": "Consolas", "editor_font_size": 11,
                    "editor_font_bold": 0,
                    "color_error": "#ff0000", "color_comment": "#008000",
                    "color_uservar": "#ff00ff", "color_call": "#0000ff",
                    "color_text": "#000000", "color_stop": "#ff0000",
                    "color_condition": "#a000a0", "color_jump": "#0000ff",
                    "color_label": "#0000ff", "color_loop": "#a000a0",
                    "color_control": "#a000a0", "color_sub": "#0066ff",
                    # Step14K D19 原版 qmacro.ini 鍵對映
                    "help_show": 1, "new_show": 1, "active_tab": 0,
                    "backup_last_revision": 5,
                    "script_line_recompose_tips": 1,
                    "attach_view_mode": 0,
                    "step_in_hotkey": 145, "step_in_hotkey_mod": 0,
                    "step_over_hotkey": 145, "step_over_hotkey_mod": 4,
                    # 清單37C 新版 qmacro.ini [SysHokey] EnableAll=
                    # 393338/DisableAll=393337 預填（打包編碼推定
                    # F11/F10+Ctrl+Shift，見 qm_script.pack_sys_hotkey；
                    # 沒改修剪不寫 ini）
                    "enable_all_hotkey": 122, "enable_all_hotkey_mod": 6,
                    "disable_all_hotkey": 121, "disable_all_hotkey_mod": 6,
                    # 清單37C 新版新增區段（MacroGuide/PatchUpdate/
                    # ToolBarPublishActionID/EditScriptViewCodeColors
                    # 6色/MacroViewSentenceColors 第13色，預設照新版
                    # 隨附 ini，沒改不產生 ini）
                    "macro_guide_hide": 0, "patch_check": 0,
                    "publish_action_id": 1, "color_sentence_12": "#ffffff",
                    "edit_color_0": "#000000", "edit_color_1": "#0000ff",
                    "edit_color_2": "#008000", "edit_color_3": "#808080",
                    "edit_color_4": "#316ac5", "edit_color_5": "#ffffff",
                    # Step15C qmacro.ini 額外鍵（主 exe ASCII 字串證據，
                    # 見 qm_help.QMACRO_EXTRA_KEYS；預設值無證據者取
                    # 關閉/空，不編造原版預設）
                    "blank_line_auto_del_tips": 1,
                    "script_line_recompose_open": 0, "system_log": 0,
                    "disable_macro_edit_prompt": 0,
                    "disable_macro_source_prompt": 0,
                    "editor_current_view_tab": 0,
                    "editor_left_helper_tab": 0,
                    "editor_macro_info_auto_hide": 0,
                    "editor_command_auto_hide": 0,
                    "debug_last_watch_vars": ""}
        # 清單18：舊 qmacro_py.ini 先合併進 qmacro.ini 並刪除；
        # 失敗不擋啟動，錯誤留待主視窗狀態列提示。
        self._config_migration_error = ""
        if migrate_legacy_qmacro_py is not None:
            try:
                _had_legacy, self._config_migration_error = \
                    migrate_legacy_qmacro_py(_qmacro_path())
            except Exception as exc:
                self._config_migration_error = \
                    "舊設定檔 qmacro_py.ini 合併失敗：%s" % exc
        self._qmacro_data = {}
        if load_qmacro_ini is not None and os.path.isfile(_qmacro_path()):
            self._qmacro_data = load_qmacro_ini(_qmacro_path())
        # 復刻自創鍵在 [QM9Python]（含遷移來的舊 [General] 鍵）；
        # 原版/額外鍵在下方覆蓋，優先序以 qmacro.ini 原版鍵為準。
        _custom = {}
        for _sec, _items in self._qmacro_data.items():
            if _sec.lower() == QMACRO_CUSTOM_SECTION.lower():
                _custom = {k.lower(): v for k, v in _items.items()}
        for key in list(settings):
            if key.lower() in _custom:
                value = _custom[key.lower()]
                if key in ("script_dir", "theme", "backup_dir",
                           "last_backup_date", "editor_font_family",
                           "debug_last_watch_vars") \
                        or key.startswith(("color_", "edit_color_")):
                    settings[key] = value
                else:
                    try:
                        settings[key] = int(float(value))
                    except (TypeError, ValueError, OverflowError):
                        pass
        for key in ("login_user", "login_server"):
            if key in _custom:
                settings[key] = _custom[key]
        for key in ("login_auto", "login_remember"):
            if key in _custom:
                try:
                    settings[key] = int(float(_custom[key]))
                except (TypeError, ValueError, OverflowError):
                    pass
        if self._qmacro_data and qmacro_hotkeys is not None:
            # 原版鍵有寫才覆蓋；缺鍵時保留遷移的自創鍵值，不被
            # qmacro_hotkeys/qmacro_state 的預設值洗掉。
            _present = {(sec.lower(), k.lower())
                        for sec, items in self._qmacro_data.items()
                        for k in items}
            def _has(sec, key):
                return (sec.lower(), key.lower()) in _present
            hotkeys = qmacro_hotkeys(self._qmacro_data)
            if _has("General", "EndHotkey"):
                settings["stop_hotkey"], settings["stop_hotkey_mod"] = \
                    hotkeys["end"][:2]
            if _has("SysHokey", "StepInHotkey") or \
                    _has("SysHotkey", "StepInHotkey"):
                settings["step_in_hotkey"], \
                    settings["step_in_hotkey_mod"] = hotkeys["step_in"][:2]
            if _has("SysHokey", "StepOverHotkey") or \
                    _has("SysHotkey", "StepOverHotkey"):
                settings["step_over_hotkey"], \
                    settings["step_over_hotkey_mod"] = \
                    hotkeys["step_over"][:2]
            # 清單37C [SysHokey] EnableAll/DisableAll 打包值優先
            # 於舊 [QM9Python] 自創鍵（遷移：存檔後自創鍵清除）
            for _name in ("enable_all", "disable_all"):
                _key = "EnableAll" if _name == "enable_all" \
                    else "DisableAll"
                if _has("SysHokey", _key) or _has("SysHotkey", _key):
                    settings[_name + "_hotkey"], \
                        settings[_name + "_hotkey_mod"] = \
                        hotkeys[_name][:2]
            state = qmacro_state(self._qmacro_data)
            if _has("BeginnerHelpShow", "HelpShowState"):
                settings["help_show"] = 1 if state["help_show"] else 0
            if _has("BeginnerHelpShow", "NewShowState"):
                settings["new_show"] = 1 if state["new_show"] else 0
            if _has("Upgrade", "AutoCheck"):
                settings["auto_check_upgrade"] = \
                    1 if state["auto_check_upgrade"] else 0
            if _has("MacroMgr", "ActiveTab"):
                settings["active_tab"] = state["active_tab"]
            if _has("Backup", "LastRevision"):
                settings["backup_last_revision"] = \
                    state["backup_last_revision"]
            if _has("MacroEditor", "ScriptLineRecomposeTips"):
                settings["script_line_recompose_tips"] = \
                    1 if state["script_line_recompose_tips"] else 0
            if _has("MacroAttach", "MacroAttachViewMode"):
                settings["attach_view_mode"] = state["attach_view_mode"]
            # Step15C：qmacro.ini 額外鍵覆蓋（BlankLineAutoDel/
            # HotkeyMode/HotkeyBeep/ProcessPriority/備份/顏色等）
            if qmacro_extra_apply is not None:
                qmacro_extra_apply(self._qmacro_data, settings)
        # 清單9：熱鍵設定正規化（非法 vk→0、mod 遮罩；stop 明寫 0
        # 保留無全局中止，不被 F12 預設覆蓋）+ 熱鍵模式夾限 0–4
        for _k in ("stop", "all_stop", "step_in", "step_over",
                   "enable_all", "disable_all"):
            settings[_k + "_hotkey"], settings[_k + "_hotkey_mod"] = \
                normalize_hotkey(settings.get(_k + "_hotkey"),
                                 settings.get(_k + "_hotkey_mod"))
        try:
            settings["hotkey_mode"] = max(
                0, min(4, int(settings.get("hotkey_mode", 0) or 0)))
        except (TypeError, ValueError):
            settings["hotkey_mode"] = 0
        return settings

    # 清單18：無原版/額外鍵對映的自創設定欄位，存 [QM9Python]
    _CUSTOM_SETTING_KEYS = (
        "minimize_on_run", "show_guide", "script_dir",
        "new_script_no_dialog", "minimize_to_tray", "autostart",
        "startup_hide",
        "default_run_once", "theme", "editor_autocomplete",
        "all_stop_hotkey", "all_stop_hotkey_mod",
        "login_user", "login_server", "login_auto", "login_remember")

    def _current_window_rect(self):
        try:
            x, y = self.root.winfo_rootx(), self.root.winfo_rooty()
            w, h = self.root.winfo_width(), self.root.winfo_height()
            if w >= 920 and h >= 600:
                return (x, y, w, h)
        except Exception:
            pass
        return None

    def _save_qmacro_ini(self):
        """清單18：全部設定只寫 qmacro.ini 一個檔。

        原版/額外鍵照原區段，自創鍵放 [QM9Python]；未知鍵/區段
        保留。save_qmacro_ini 修剪預設值：全預設不產生檔案、
        改回全預設刪除檔案。視窗位置僅在本次真的移動/縮放過
        （與啟動時位置不同）才寫；ActiveTab=0 為預設不寫。
        """
        if save_qmacro_ini is None:
            return
        data = {}
        if load_qmacro_ini is not None and os.path.isfile(_qmacro_path()):
            data = load_qmacro_ini(_qmacro_path())
        elif getattr(self, "_qmacro_data", None):
            data = {sec: dict(items)
                    for sec, items in self._qmacro_data.items()}
        s = self.settings
        def put(sec, key, value):
            data.setdefault(sec, {})[key] = str(value)
        put("General", "EndHotkey", s.get("stop_hotkey", 123))
        put("General", "EndHotkeyMod", s.get("stop_hotkey_mod", 0))
        put("BeginnerHelpShow", "HelpShowState", s.get("help_show", 1))
        put("BeginnerHelpShow", "NewShowState", s.get("new_show", 1))
        put("Upgrade", "AutoCheck", s.get("auto_check_upgrade", 1))
        put("MacroMgr", "ActiveTab", s.get("active_tab", 0))
        put("Backup", "LastRevision", s.get("backup_last_revision", 5))
        put("MacroEditor", "ScriptLineRecomposeTips",
            s.get("script_line_recompose_tips", 1))
        put("MacroAttach", "MacroAttachViewMode",
            s.get("attach_view_mode", 0))
        put("SysHokey", "StepInHotkey", s.get("step_in_hotkey", 145))
        put("SysHokey", "StepInHotkeyMod", s.get("step_in_hotkey_mod", 0))
        put("SysHokey", "StepOverHotkey", s.get("step_over_hotkey", 145))
        put("SysHokey", "StepOverHotkeyMod",
            s.get("step_over_hotkey_mod", 4))
        # 清單37C 新版鍵名 [SysHokey] EnableAll/DisableAll 打包值
        # （預設 393338/393337 經修剪不寫，沒改不產生 ini）
        put("SysHokey", "EnableAll", pack_sys_hotkey(
            s.get("enable_all_hotkey", 122),
            s.get("enable_all_hotkey_mod", 6)))
        put("SysHokey", "DisableAll", pack_sys_hotkey(
            s.get("disable_all_hotkey", 121),
            s.get("disable_all_hotkey_mod", 6)))
        if qmacro_extra_extract is not None:
            for _sec, _items in qmacro_extra_extract(s).items():
                data.setdefault(_sec, {}).update(_items)
        # 自創鍵：保留其他模組寫的未知自創鍵（如
        # editor_help_dismissed），清掉遷移留下的重複管理鍵。
        custom = {}
        for _sec, _items in list(data.items()):
            if _sec.lower() == QMACRO_CUSTOM_SECTION.lower():
                custom = dict(_items)
                del data[_sec]
        managed_elsewhere = {k.lower() for k in s} - {
            k.lower() for k in self._CUSTOM_SETTING_KEYS}
        for _key in list(custom):
            if _key.lower() in managed_elsewhere:
                del custom[_key]
        for key in self._CUSTOM_SETTING_KEYS:
            if key in s:
                value = s[key]
                if key == "script_dir" and value and \
                        os.path.abspath(str(value)) == \
                        os.path.abspath(default_script_dir()):
                    value = ""   # 等於預設目錄視同未改
                if key == "theme" and not value:
                    value = "blue"
                custom[key] = str(value)
        if custom:
            data[QMACRO_CUSTOM_SECTION] = custom
        rect = self._current_window_rect()
        initial = getattr(self, "_initial_window_rect", None)
        if rect is not None and initial is not None and rect != initial:
            x, y, w, h = rect
            data["CQMacroMainFrameLastPos"] = {
                "Maximize": "0", "Left": str(x), "Top": str(y),
                "Right": str(x + w), "Bottom": str(y + h)}
        save_qmacro_ini(_qmacro_path(), data)
        self._qmacro_data = load_qmacro_ini(_qmacro_path()) \
            if load_qmacro_ini and os.path.isfile(_qmacro_path()) else {}

    def _save_settings(self):
        try:
            self._save_qmacro_ini()
        except OSError as exc:
            messagebox.showerror("設置", "保存設置失敗：%s" % exc,
                                 parent=self.root)

    # ------------------------------------------------------------ 主題
    def _apply_theme_colors(self, theme_name):
        theme = THEMES.get(theme_name) or THEMES["green"]
        self.theme_name = theme_name if theme_name in THEMES else "green"
        self.c_main = theme["main"]
        self.c_dark = theme["dark"]
        self.c_light = theme["light"]
        self.c_tile = theme["tile"]
        self.c_tile_hover = theme["tile_hover"]
        self.c_sub_fg = theme["sub_fg"]

    def _rebuild_ui(self):
        """主題切換後即時重建版面（選單/橋接/運行狀態保留）。"""
        page = self.current_page
        for widget in list(self.root.winfo_children()):
            # 清單15：Toplevel（編輯器/工具視窗）不是主版面，
            # 主題重建不可銷毀未保存編輯器
            if isinstance(widget, tk.Toplevel):
                continue
            widget.destroy()
        self._rail_items = {}
        self._task_win = None
        self._log_win = None
        self._setup_styles()
        self._build_menu()
        self._build_banner()
        self._build_statusbar()
        self._build_body()
        self._build_categories()
        self._fill_script_list()
        self._fill_recent()
        self.show_page(page)
        self._update_prop_panel()

    # ------------------------------------------------------------ 版面
    def _build_menu(self):
        menubar = tk.Menu(self.root, font=FONT)
        file_menu = tk.Menu(menubar, tearoff=0, font=FONT)
        file_menu.add_command(label="新建腳本", command=self.new_script_action)
        file_menu.add_command(label="導入腳本", command=self.import_scripts)  # MENU 157 原文
        # Step15 chang 要求：導入鈕直接選檔；DIALOG 192 嚮導保留為次要入口不擋路
        file_menu.add_command(label="導入腳本（貼上內容）…",
                              command=self.import_scripts_wizard)
        file_menu.add_command(label="打開腳本…", command=self.open_script_action)
        file_menu.add_command(label="保存腳本", command=self.save_selected)
        file_menu.add_command(label="保存所有腳本", command=self.save_all_scripts)
        file_menu.add_command(label="另存為…", command=self.save_as_selected)
        file_menu.add_separator()
        file_menu.add_command(label="刪除腳本", command=self.delete_selected)
        file_menu.add_command(label="備份所有腳本", command=self.backup_all_scripts)
        file_menu.add_separator()
        file_menu.add_command(label="全部有效",
                              command=lambda: self.set_all_enable(True))
        file_menu.add_command(label="全部無效",
                              command=lambda: self.set_all_enable(False))
        file_menu.add_separator()
        file_menu.add_command(label="退出", command=self._close)
        menubar.add_cascade(label="文件", menu=file_menu)

        edit_menu = tk.Menu(menubar, tearoff=0, font=FONT)
        edit_menu.add_command(label="修改腳本", command=self.edit_selected)
        edit_menu.add_command(label="腳本屬性", command=self.edit_selected)
        edit_menu.add_command(label="腳本設置", command=self.setup_selected)
        menubar.add_cascade(label="編輯", menu=edit_menu)

        view_menu = tk.Menu(menubar, tearoff=0, font=FONT)
        view_menu.add_command(label="我的腳本", command=lambda: self.show_page("scripts"))
        view_menu.add_command(label="快速引導", command=lambda: self.show_page("guide"))
        view_menu.add_command(label="刷新腳本列表", command=self.refresh)  # MENU 156/157
        view_menu.add_command(label="全部腳本", command=self.show_all)
        view_menu.add_command(label="腳本屬性面板", command=self.toggle_prop_panel)
        menubar.add_cascade(label="查看", menu=view_menu)

        tool_menu = tk.Menu(menubar, tearoff=0, font=FONT)
        tool_menu.add_command(label="錄製腳本", command=self.open_recorder)
        tool_menu.add_command(label="抓點抓色", command=self.open_picker)
        tool_menu.add_command(label="腳本工作管理員", command=self.open_task_manager)
        tool_menu.add_command(label="定時運行…", command=self.schedule_selected)
        tool_menu.add_command(label="運行日誌", command=self.open_run_log)
        tool_menu.add_command(label="命令大全", command=self.open_command_help)
        tool_menu.add_command(label="腳本庫", command=self.open_script_library)
        tool_menu.add_command(label="全部停止", command=self.stop_all)
        tool_menu.add_command(label="製作按鍵小精靈", command=self.make_package_action)
        tool_menu.add_command(label="導入工具嚮導",
                              command=self.open_importer_wizard)
        tool_menu.add_command(label="網頁按鍵精靈(WQM)",
                              command=self.show_wqm_info)
        tool_menu.add_separator()
        # Step14K D20：外部工具讀 qmacro.ini [ExternalProgramToolbar]
        # Name/Path（$WindowsPath/$SystemPath/$EXEPath 展開）；
        # STRING 62090 添加/刪除工具寫回同區段。腳本對比的
        # TortoiseMerge 不存在時走內建對比（降級）。
        self._tool_menu = tool_menu
        self._custom_tools_start = None
        self._rebuild_custom_tools_menu()
        menubar.add_cascade(label="工具", menu=tool_menu)

        # MENU 436 原文順序/分隔線（清單34D 逐項證實）：
        # 幫助(&H)32820/按鍵精靈官網33060/按鍵精靈論壇33061/
        # 分隔/關於 (&A)...32784；新手幫助/升級說明為復刻追加，
        # 置原版四項之後，不插隊。
        help_menu = tk.Menu(menubar, tearoff=0, font=FONT)
        help_menu.add_command(label="幫助(&H)", underline=4,  # 清單35D：&H 的 H 在索引4
                              command=self.show_help)
        help_menu.add_command(label="按鍵精靈官網",
                              command=lambda: webbrowser.open(OFFICIAL_URL))
        help_menu.add_command(label="按鍵精靈論壇",
                              command=lambda: webbrowser.open(FORUM_URL))
        help_menu.add_separator()
        help_menu.add_command(label="關於 (&A)...", underline=5,
                              command=self.show_about)
        help_menu.add_separator()
        help_menu.add_command(label="新手幫助",
                              command=self.show_beginner_help)
        help_menu.add_command(label="升級說明",
                              command=self.show_whatsnew)
        menubar.add_cascade(label="幫助", menu=help_menu)
        self._main_menu = menubar  # 原版無選單列，移入設置▾彈出
        self.root.configure(menu="")

    def _build_banner(self):
        # 頂部藍色橫幅（照原版截圖）：右上設置/反饋、右側按鍵精靈9字樣
        banner = tk.Frame(self.root, bg=self.c_main)
        banner.pack(fill="x")
        logo_img = self._icon("app_small", subsample=2)  # Step14I 標題icon16px
        if logo_img is not None:
            tk.Label(banner, image=logo_img, bg=self.c_main).pack(
                side="left", padx=(8, 4), pady=4)
        tk.Label(banner, text="按鍵精靈 9.51.11790版",
                 font=("微軟正黑體", 10, "bold"), bg=self.c_main,
                 fg="white").pack(side="left", pady=4)
        tk.Button(banner, text="▾", font=FONT_SMALL, bg=self.c_main,
                  fg="white", relief="flat", bd=0, highlightthickness=0, cursor="hand2",
                  activebackground=self.c_dark,
                  command=lambda: self._main_menu.tk_popup(
                      self.root.winfo_pointerx(),
                      self.root.winfo_pointery())).pack(side="right", padx=2)
        for text, func in (("反饋", lambda: webbrowser.open(FORUM_URL)),
                           ("設置", self.open_settings)):
            tk.Button(banner, text=text, command=func, font=FONT_SMALL,
                      bg=self.c_main, fg="white", relief="flat", bd=0,
                      highlightthickness=0,
                      activebackground=self.c_dark,
                      activeforeground="white", cursor="hand2").pack(
                          side="right", padx=8, pady=4)
        # 四分頁圖磚（原版 tab_* 圖）＋右側字樣
        tabbar = tk.Frame(self.root, bg=self.c_main)
        tabbar.pack(fill="x")
        self._tab_items = {}
        for key, text, icon in (("scripts", "寫腳本", "tab_write"),
                                ("find", "買腳本", "tab_find"),
                                ("sell", "賣腳本", "tab_sell"),
                                ("member", "會員", "tab_member")):
            img = self._icon(icon)
            btn = tk.Button(tabbar, text="" if img is not None else text,
                            image=img, font=FONT_BOLD, relief="flat", bd=0,
                            bg="white", cursor="hand2",
                            activebackground="white",
                            command=lambda k=key: self.show_page(k))
            btn.pack(side="left", padx=(6 if key == "scripts" else 2, 0),
                     pady=(4, 0))
            # 清單32A tooltip 原文（STRING 32841/32974/32818 首行）
            _tab_tip = {"find": "到網上購買你需要的腳本",
                        "sell": "賣腳本",
                        "member": "註冊用戶可以查看會員專區，"
                                  "大量豐富的內容等著您！"}.get(key)
            if _tab_tip:
                btn.bind("<Enter>",
                         lambda _e, t=_tab_tip: self._set_status(t))
            self._tab_items[key] = btn
        logo = tk.Frame(tabbar, bg=self.c_main)
        logo.pack(side="right", padx=16)
        tk.Label(logo, text="按鍵精靈9", font=("微軟正黑體", 26, "bold"),
                 bg=self.c_main, fg="white").pack(anchor="e")
        tk.Label(logo, text="tw.vrbrothers.com", font=FONT_SMALL,
                 bg=self.c_main, fg="white").pack(anchor="e")
        # 第二列：新手入門＋大 icon 工具列
        bar = tk.Frame(self.root, bg="#f3f3f3")
        bar.pack(fill="x")
        novice = tk.Frame(bar, bg="#f3f3f3", cursor="hand2")
        self._novice_block = novice
        novice.pack(side="left", padx=(28, 36), pady=16)
        robot = self._icon("robot", subsample=2)
        if robot is not None:
            tk.Label(novice, image=robot, bg="#f3f3f3").pack(side="left")
        tk.Label(novice, text="新手入門", font=("微軟正黑體", 28, "bold"),  # Step14I 量測字高約42px
                 bg="#f3f3f3", fg="#4093c4").pack(side="left", padx=6)  # Step14I 量測藍#4093c4
        tk.Label(novice, text="視頻", font=FONT_SMALL, bg="#5b9eb7",
                 fg="white", padx=3).pack(side="left", anchor="n", pady=2)
        for w in novice.winfo_children() + [novice]:
            # Step14K A接線：新手入門接 Help.exe 新手幫助窗
            # （快速引導頁仍可由查看選單/狀態列進入）
            w.bind("<Button-1>", lambda _e: self.show_beginner_help())
        # 原版主工具列圖條 bmp151 切片（32px，192色鍵透明，照原版截圖順序）
        tools = [("運行", "main_run", 1, self.run_selected,
                  "運行當前選中的腳本"),
                 ("新建", "main_new", 1, self.new_script_action,
                  "建立一個新的腳本"),
                 ("修改", "main_edit", 1, self.edit_selected,
                  "修改當前選中的腳本"),
                 ("刪除", "main_delete", 1, self.delete_selected,
                  "刪除當前選中的腳本"),
                 ("錄製", "main_record", 1, self.open_recorder,
                  "建立一個新的腳本並開始錄製滑鼠鍵盤操作"),
                 ("導入", "main_import", 1, self.import_scripts,
                  "從本機導入一個腳本檔案"),  # STRING 32813（清單35D）
                 ("發佈", "main_publish", 1, None, "對腳本發佈"),
                 ("神盾", "main_shield", 1, self._shendun,
                  "啟動按鍵精靈保護系統，讓按鍵精靈不受其他程式攻擊"),
                 # STRING 33020 按鍵精靈學習資料（狀態列短提示）
                 ("學習中心", "main_study", 1, self.show_study_center,
                  "按鍵精靈學習資料")]
        self._banner_tools = []
        for text, icon, scale, func, tip in tools:
            img = self._icon(icon, scale=scale) if scale > 0 else \
                self._icon(icon, subsample=-scale)
            btn = tk.Button(bar, text=text, image=img, compound="top",
                            font=FONT_SMALL, bg="#f3f3f3", relief="flat",
                            bd=0, highlightthickness=0, cursor="hand2", padx=6,
                            activebackground=self.c_light)
            btn.pack(side="left", padx=10, pady=14)  # Step14I 量測工具列高118/間距
            self._banner_tools.append(btn)
            if icon == "main_shield":
                self._shield_btn = btn   # Step13 神盾下拉選單錨點
            btn.bind("<Enter>",
                     lambda _e, t=tip: self._set_status(t))
            if func is None:
                btn.configure(command=lambda b=btn: self._popup_menu(b, [
                    ("導出腳本", self.export_script),
                    ("製作按鍵小精靈", self.make_package_action),
                    ("分享腳本源碼", self.share_script_source),
                    ("製作簡單遊腳本", self.make_jdyou_script),
                    ("製作加密腳本", self.export_encrypted)]))
            else:
                btn.configure(command=func)
        tk.Frame(self.root, bg="#ededed", height=1).pack(fill="x")  # Step14I 量測下緣#ededed
        # Step15B：小視窗（minsize 920）工具列總寬溢出、學習中心被裁；
        # 依視窗寬收緊新手入門與工具鈕間距，寬視窗維持原版量測間距。
        self._banner_narrow = None
        self.root.bind("<Configure>", self._layout_banner, add="+")

    def _layout_banner(self, event=None):
        if event is not None and event.widget is not self.root:
            return
        width = self.root.winfo_width()
        narrow = width < 1020
        if narrow == getattr(self, "_banner_narrow", None):
            return
        self._banner_narrow = narrow
        try:
            self._novice_block.pack_configure(
                padx=(10, 8) if narrow else (28, 36))
            for btn in self._banner_tools:
                btn.pack_configure(padx=3 if narrow else 10)
        except (tk.TclError, AttributeError):
            pass

    # ------------------------------------------------ Step13 神盾
    def _shendun(self):
        """神盾按鈕：離線降級六型選單（MENU 264 原文 id 32870-32875；
        原版為 DIALOG 471 網頁選型，清單33）。"""
        if qm_shield is None or self._shield is None:
            messagebox.showerror(
                "神盾", qm_shield.ERROR_TEXT % 2 if qm_shield else
                "神盾模組 qm_shield.py 載入失敗。", parent=self.root)
            return
        menu = qm_shield.build_shield_menu(
            self.root, self._shield, self._shield_activate,
            on_register=lambda: qm_shield.show_register_dialog(self.root),
            font=FONT)
        btn = self._shield_btn
        menu.tk_popup(btn.winfo_rootx(),
                      btn.winfo_rooty() + btn.winfo_height())

    def _shield_activate(self, label):
        if label is None:   # 停止神盾（復刻版，原版選單無此項）
            self._shield.deactivate()
            self._set_status("神盾已停止（復刻版用戶態保護）。")
            return
        ok, msg = self._shield.activate(label)
        if ok and self._shield.active:
            # 編輯器視窗標題一併隨機化（隱藏特徵字串）
            for editor in list(getattr(self, "_editors", [])):
                if _widget_alive(editor):
                    try:
                        editor.title(qm_shield.random_title())
                    except Exception:
                        pass
            self._set_status("神盾已啟動：%s（用戶態降級保護）" % label)
        (messagebox.showinfo if ok else messagebox.showerror)(
            "神盾", msg, parent=self.root)

    def _build_body(self):
        body = tk.Frame(self.root, bg="white")
        body.pack(fill="both", expand=True)
        body.rowconfigure(0, weight=1)
        body.columnconfigure(0, weight=1)
        self.page_scripts = tk.Frame(body, bg="white")
        self.page_guide = tk.Frame(body, bg="white")
        self.page_find = self._build_online_page(
            body, "買腳本",
            # STRING 32841 tooltip/62028/61936 原文（61936 兩行照原文）
            "到網上購買你需要的腳本\n"
            "免費按鍵精靈腳本\n"
            "點擊這裡瀏覽按鍵精靈腳本網\n"
            "可以直接從網站下載腳本\n"
            "原版「買腳本」為線上腳本庫服務。本復刻版本地降級："
            "不連網、不假裝搜尋；可改用本機「腳本庫」查看 lib 命令庫，"
            "或用右側屬性面板「快查」搜尋本機腳本。",
            extra=(("瀏覽按鍵精靈網", self.show_browse_qmacro),))
        self.page_sell = self._build_online_page(
            body, "賣腳本",
            # STRING 32974 賣腳本原文
            "賣腳本\n"
            "原版「賣腳本」為線上交易服務。本復刻版本地降級："
            "不連網、不假裝上架；可透過「發佈」導出腳本或製作按鍵小精靈分享。")
        self.page_member = self._build_online_page(
            body, "會員",
            # STRING 32818/61945 原文
            "註冊用戶可以查看會員專區，大量豐富的內容等著您！\n"
            "會員專區\n"
            "原版「會員」為線上帳號服務。本復刻版免費開源、本地降級："
            "無需登錄，所有本機功能直接可用。",
            extra=(("登錄", self.open_login_dialog),  # DIALOG 426
                   ("會員功能", lambda: self.show_webbrowser(2))))
        for page in (self.page_scripts, self.page_guide, self.page_find,
                     self.page_sell, self.page_member):
            page.grid(row=0, column=0, sticky="nsew")
        self._build_scripts_page(self.page_scripts)
        self._build_guide_page(self.page_guide)

    def _build_online_page(self, parent, title, text, extra=None):
        page = tk.Frame(parent, bg="white")
        tk.Label(page, text=title, font=("微軟正黑體", 20, "bold"),
                 bg="white", fg=self.c_dark).pack(anchor="w", padx=36,
                                                  pady=(28, 10))
        desc = tk.Label(page, text=text, font=FONT, bg="white", fg="#555555",
                        wraplength=640, justify="left")
        desc.pack(anchor="w", padx=36)
        # Step15B：說明寬隨視窗伸展（上限 920，避免最大化整頁空白）
        page.bind("<Configure>", lambda e: desc.configure(
            wraplength=max(320, min(920, e.width - 72))), add="+")
        row = tk.Frame(page, bg="white")
        row.pack(anchor="w", padx=36, pady=18)
        tk.Button(row, text="回到寫腳本", font=FONT, bg="white",
                  relief="groove", bd=1, cursor="hand2",
                  command=lambda: self.show_page("scripts")).pack(
                      side="left")
        if extra is not None:
            # extra 為單一 (文字,函數) 或其 tuple（清單32A 多入口）
            _extras = (extra,) if (len(extra) == 2
                                   and isinstance(extra[0], str)
                                   and callable(extra[1])) else extra
            for _label, _func in _extras:
                tk.Button(row, text=_label, font=FONT, bg="white",
                          relief="groove", bd=1, cursor="hand2",
                          command=_func).pack(side="left", padx=(10, 0))
        return page

    def open_login_dialog(self):
        """登錄（DIALOG 426）：用戶名:/密 碼:/伺服器:/自動登錄/
        記住密碼/免費註冊/忘記密碼/登錄，控件序照模板。

        本機降級：不連網、不存明文密碼；驗證照 STRING
        62282/62303/62304 原文；通過後僅記用戶名與勾選至 settings。"""
        win = tk.Toplevel(self.root)
        win.title("登錄")  # DIALOG 426
        win.configure(bg=COLOR_BG)
        win.transient(self.root)
        win.resizable(False, False)
        win.geometry("340x300")
        user_var = tk.StringVar(
            value=str(self.settings.get("login_user", "") or ""))
        pass_var = tk.StringVar()
        server_var = tk.StringVar(
            value=str(self.settings.get("login_server", "") or ""))
        auto_var = tk.BooleanVar(
            value=bool(self.settings.get("login_auto")))
        remember_var = tk.BooleanVar(
            value=bool(self.settings.get("login_remember")))
        widgets = []
        for label, var, show in (("用戶名:", user_var, ""),
                                 ("密 碼:", pass_var, "*"),
                                 ("伺服器:", server_var, "")):
            row = ttk.Frame(win)
            row.pack(fill="x", padx=18, pady=(12, 0))
            ttk.Label(row, text=label, font=FONT, width=9).pack(
                side="left")
            entry = ttk.Entry(row, textvariable=var, font=FONT,
                              show=show)
            entry.pack(side="left", fill="x", expand=True)
            widgets.append(entry)
        checks = ttk.Frame(win)
        checks.pack(fill="x", padx=18, pady=(12, 0))
        auto_check = ttk.Checkbutton(checks, text="自動登錄",
                                     variable=auto_var)
        auto_check.pack(side="left")
        remember_check = ttk.Checkbutton(checks, text="記住密碼",
                                         variable=remember_var)
        remember_check.pack(side="left", padx=(18, 0))
        widgets += [auto_check, remember_check]
        links = ttk.Frame(win)
        links.pack(fill="x", padx=18, pady=(10, 0))

        def _offline(what):
            messagebox.showinfo(
                "登錄", "%s為原版線上服務，本復刻版不連網（本機降級）。"
                % what, parent=win)

        for text in ("免費註冊", "忘記密碼"):
            link = tk.Label(links, text=text, font=FONT, fg="#0645ad",
                            bg=COLOR_BG, cursor="hand2")
            link.pack(side="left", padx=(0, 18))
            link.bind("<Button-1>",
                      lambda _e, t=text: _offline(t))

        def do_login():
            user = user_var.get().strip()
            password = pass_var.get()
            if not user or not password:
                messagebox.showwarning(
                    "登錄", "帳號或者密碼為空，請您輸入後再登錄",  # 62282
                    parent=win)
                return
            if not re.fullmatch(r"[A-Za-z0-9_@.\-]{3,32}", user):
                messagebox.showwarning(
                    "登錄", "用戶名為空或包含非法字元，請重新輸入",  # 62303
                    parent=win)
                return
            if len(password) < 6 or not re.fullmatch(
                    r"[!-~]+", password):
                messagebox.showwarning(
                    "登錄", "密碼為空或包含非法字元，請重新輸入",  # 62304
                    parent=win)
                return
            self.settings["login_user"] = user
            self.settings["login_server"] = server_var.get().strip()
            self.settings["login_auto"] = 1 if auto_var.get() else 0
            self.settings["login_remember"] = \
                1 if remember_var.get() else 0
            self._save_settings()
            messagebox.showinfo(
                "登錄",
                "已記錄本機登錄資訊（用戶名：%s）。\n"
                "本復刻版不連網驗證、不保存明文密碼（本機降級），"
                "所有本機功能直接可用。" % user, parent=win)
            win.destroy()

        login_btn = ttk.Button(win, text="登錄", width=14,
                               command=do_login)
        login_btn.pack(pady=(16, 4))
        widgets.append(login_btn)
        center_window(win, self.root)
        _dialog_keys(win, widgets, focus=widgets[0],
                     on_escape=win.destroy, on_return=do_login)
        win.grab_set()
        return win

    def show_page(self, page):
        self.current_page = page
        # [MacroMgr] ActiveTab 對映（推定，見 __init__）
        if page in ("scripts", "find", "sell", "member"):
            self.settings["active_tab"] = (
                "scripts", "find", "sell", "member").index(page)
        pages = {"scripts": self.page_scripts, "guide": self.page_guide,
                 "find": self.page_find, "sell": self.page_sell,
                 "member": self.page_member}
        if page == "guide":
            self._fill_recent()
        pages.get(page, self.page_scripts).tkraise()
        tab_key = page if page in ("find", "sell", "member") else "scripts"
        for key, btn in getattr(self, "_tab_items", {}).items():
            btn.configure(bg="white" if key == tab_key else "#d7f1f9",
                          relief="raised" if key == tab_key else "flat")
        self._update_prop_button()

    # ------------------------------------------------------------ 我的腳本頁
    # ------------------------------------------------------------ 我的腳本頁
    def _toolbar_button(self, parent, text, func, green=False, icon=None,
                        icon_subsample=None):
        img = self._icon(icon, subsample=icon_subsample) if icon else None
        btn = tk.Button(parent, text=text, image=img,
                        compound="left" if img is not None else "none",
                        command=func, font=FONT,
                        bg="white", fg=self.c_dark if green else "#333333",
                        relief="flat", bd=0, padx=8, pady=6,
                        activebackground=self.c_light, cursor="hand2")
        btn.pack(side="left")
        return btn

    def _build_scripts_page(self, page):
        paned = ttk.PanedWindow(page, orient="horizontal")
        paned.pack(fill="both", expand=True)
        self._scripts_paned = paned
        left = tk.Frame(paned, bg="white", width=146)  # Step14I 量測146
        left.pack_propagate(False)
        paned.add(left, weight=0)
        cat_bar_holder = tk.Frame(left, bg="white")
        cat_bar_holder.pack(fill="x", side="bottom")
        self._cat_bar_holder = cat_bar_holder
        self.category_tree = ttk.Treeview(left, show="tree", selectmode="browse",
                                          style="Cats.Treeview")
        cat_scroll = ttk.Scrollbar(left, orient="vertical",
                                   command=self.category_tree.yview)
        self.category_tree.configure(yscrollcommand=cat_scroll.set)
        # Step16：捲軸先 pack 保留寬度，expand 樹先佔滿會把捲軸
        # 擠成 0 寬未 mapped（編輯器基本命令捲軸消失同根因）
        cat_scroll.pack(side="right", fill="y")
        self.category_tree.pack(side="left", fill="both", expand=True)
        self._cat_scroll = cat_scroll
        self.category_tree.bind("<<TreeviewSelect>>", self._on_category_select)
        self.category_tree.bind("<Button-3>", self._on_category_right_click)
        cat_bar = tk.Frame(self._cat_bar_holder, bg="white")
        cat_bar.pack(fill="x", pady=4)
        for text, icon, func, tip in (("＋", "plus", self.add_category, "新增分類"),
                                      ("×", "delete", self.delete_category, "刪除分類"),
                                      ("↻", "refresh", self.refresh,
                                       "刷新腳本列表")):  # bmp227 循環箭頭
            img = self._icon(icon)
            btn = tk.Button(cat_bar, text="" if img is not None else text,
                            image=img, command=func,
                            font=("微軟正黑體", 13, "bold"), bg="white",
                            fg=self.c_dark, relief="flat", bd=0,
                            width=28 if img is not None else 3, cursor="hand2",
                            activebackground=self.c_light)
            btn.pack(side="left", padx=6)
            btn.bind("<Enter>", lambda _e, tip=tip: self._set_status(tip))

        right = tk.Frame(paned, bg="white", width=596)
        paned.add(right, weight=1)
        # 表頭照原版：有效/啟動熱鍵(藍)/中止熱鍵(紅)/描述。
        # Step14G（影片4）：「有效」表頭勾選框點擊=全選/全取消當前分類
        # （約4.8s全選、5.6s全取消；插件約8.0/8.8s；腳本技巧約14.0/14.4s）；
        # 其餘表頭點擊排序、排序欄右側顯示 △/▽（約9.2s描述、10.4s中止
        # 熱鍵、11.2s啟動熱鍵，箭頭隨點擊欄移動、切分類保留）。
        header = tk.Frame(right, bg="#f7f7f7")
        header.pack(fill="x")
        self._header_labels = {}
        for i, (col, text, width, fg) in enumerate((
                ("enable", "☐ 有效", 56, "black"),  # Step14I 量測欄寬56/103/103
                ("begin", "啟動熱鍵", 103, "#0000ff"),
                ("stop", "中止熱鍵", 103, "#ff0000"),
                ("desc", "描述", 326, "black"))):
            header.columnconfigure(i, minsize=width,
                                   weight=1 if i == 3 else 0)
            label = tk.Label(header, text=text, font=FONT_SMALL,
                             bg="#f1f1f1", fg=fg, anchor="w", relief="flat",
                             bd=0, cursor="hand2")
            label.grid(row=0, column=i, sticky="ew", ipady=4)
            label.bind("<Button-1>",
                       lambda _e, c=col: self._on_header_click(c))
            self._header_labels[col] = label
        columns = ("enable", "begin", "stop", "desc")
        self.script_list = ttk.Treeview(right, columns=columns, show="tree",
                                        selectmode="extended",  # 可選2支對比
                                        style="Scripts.Treeview")
        self.script_list.column("#0", width=1, stretch=False)
        for col, width in (("enable", 56), ("begin", 103), ("stop", 103),
                           ("desc", 326)):
            self.script_list.column(col, width=width,
                                    stretch=(col == "desc"), anchor="w")
        yscroll = ttk.Scrollbar(right, orient="vertical",
                                command=self.script_list.yview)
        xscroll = ttk.Scrollbar(right, orient="horizontal",
                                command=self.script_list.xview)
        self.script_list.configure(yscrollcommand=lambda a, b: (
            yscroll.set(a, b), self._update_prop_button()),
            xscrollcommand=xscroll.set)
        xscroll.pack(side="bottom", fill="x")
        yscroll.pack(side="right", fill="y")  # Step16 捲軸先於 expand 表格
        self.script_list.pack(side="left", fill="both", expand=True)
        self._script_yscroll = yscroll
        self._script_xscroll = xscroll
        self.script_list.bind("<Double-1>", lambda e: self.edit_selected())
        self.script_list.bind("<Button-1>", self._on_list_click)
        self.script_list.bind("<Button-3>", self._on_list_right_click)
        self.script_list.bind("<Delete>", lambda e: self.delete_selected())
        self.script_list.bind("<<TreeviewSelect>>",
                              lambda e: self._on_script_select())
        # MENU 570「全選」（歸屬推定：腳本清單）Ctrl+A 全選當前分類
        self.script_list.bind(
            "<Control-a>",
            lambda e: self.script_list.selection_set(
                self.script_list.get_children()))
        self.script_list.bind("<Configure>",
                              lambda e: self._update_prop_button())
        self._row_paths = {}
        self.prop_button = tk.Button(right, text="屬性",
                                     image=self._icon("question"),
                                     compound="top", font=FONT_SMALL,
                                     bg=COLOR_SELECT, fg="#b8860b",
                                     relief="flat", bd=0, cursor="hand2",
                                     activebackground="#f7dfae",
                                     command=self.edit_selected)
        self._table_frame = right
        self._build_prop_panel(paned)

    def _on_category_right_click(self, event):
        # 原版 MENU 157 為腳本列表空白處右鍵（handler 0x467e90
        # 選取數 0 時載入）；分類樹右鍵原版選單未證實，本版沿用
        # 157 項目/順序為推定，不自創分類專用選單。
        iid = self.category_tree.identify_row(event.y)
        if iid:
            self.category_tree.selection_set(iid)
            self._on_category_select()
        menu = tk.Menu(self.root, tearoff=0, font=FONT)
        menu.add_command(label="新建腳本", command=self.new_script_action)
        menu.add_command(label="錄製腳本", command=self.open_recorder)
        menu.add_command(label="導入腳本", command=self.import_scripts)
        menu.add_command(label="備份所有腳本", command=self.backup_all_scripts)
        menu.add_separator()
        menu.add_command(label="全部有效",
                         command=lambda: self.set_all_enable(True))
        menu.add_command(label="全部無效",
                         command=lambda: self.set_all_enable(False))
        menu.add_separator()
        menu.add_command(label="刷新腳本列表", command=self.refresh)
        menu.tk_popup(event.x_root, event.y_root)

    # ------------------------------------------------------------ 腳本屬性面板（原版右側）
    # 量測證據 main_original_chang.png：面板寬265、標題列高27底#e9e9e9、
    # 分頁高27、保存列高49白底、樹格列高20、標籤欄136(左灰槽27+109)、
    # 值欄128、組列底#e9e9e9、格線#f0f0f0、說明灰框高71底#e9e9e9框#c4c4c4。
    def _build_prop_panel(self, paned):
        panel = tk.Frame(paned, bg="white", width=265)
        panel.pack_propagate(False)
        self._prop_panel = panel
        paned.add(panel, weight=0)
        # 標題列（高27，#e9e9e9）
        head = tk.Frame(panel, bg="#e9e9e9", height=27)
        head.pack(fill="x")
        head.pack_propagate(False)
        tk.Label(head, text="腳本屬性", font=FONT_SMALL, bg="#e9e9e9",
                 fg="#333333").pack(side="left", padx=8)
        pin = tk.Label(head, text="⌖", font=("微軟正黑體", 10),
                       bg="#e9e9e9", fg="#666666", cursor="hand2")
        pin.pack(side="right", padx=6)
        pin.bind("<Button-1>", lambda _e: self.toggle_prop_panel())
        # 小分頁（高27）
        tab_bar = tk.Frame(panel, bg="#e9e9e9", height=27)
        tab_bar.pack(fill="x")
        tab_bar.pack_propagate(False)
        self._prop_tab_btns = {}
        for key, text in (("prop", "腳本屬性"), ("desc", "腳本說明")):
            btn = tk.Label(tab_bar, text=text, font=FONT_SMALL, bg="#e9e9e9",
                           fg="#333333", padx=10, pady=4, cursor="hand2",
                           relief="flat", bd=0)
            btn.pack(side="left", padx=(4, 0), pady=(3, 0))
            btn.bind("<Button-1>",
                     lambda _e, k=key: self._show_prop_tab(k))
            self._prop_tab_btns[key] = btn
        body = tk.Frame(panel, bg="white")
        body.pack(fill="both", expand=True)
        self._prop_body = body
        tab_prop = tk.Frame(body, bg="white")
        tab_desc = tk.Frame(body, bg="white")
        self._prop_tabs = {"prop": tab_prop, "desc": tab_desc}
        self._prop_comment = tk.Text(tab_desc, font=FONT_SMALL, wrap="word",
                                     relief="flat", bd=0)
        _comment_scroll = ttk.Scrollbar(
            tab_desc, orient="vertical",
            command=self._prop_comment.yview)  # Step16 補捲軸
        self._prop_comment.configure(yscrollcommand=_comment_scroll.set)
        _comment_scroll.pack(side="right", fill="y", padx=(0, 6), pady=6)
        self._prop_comment.bind(
            "<<Modified>>",
            lambda _e: (self._prop_comment.edit_modified(False),
                        setattr(self, "_prop_dirty", True))
            if self._prop_comment.edit_modified()
            and not getattr(self, "_prop_loading", False) else None)
        self._prop_comment.pack(side="left", fill="both", expand=True,
                                padx=(6, 0), pady=6)
        self._prop_comment_scroll = _comment_scroll
        # 保存/恢復列（高49，白底，灰階圖+灰字，無按鈕框）
        btn_row = tk.Frame(tab_prop, bg="white", height=49)
        btn_row.pack(fill="x")
        btn_row.pack_propagate(False)
        # Step12F：bmp236 原圖兩格（63x24，含圖+保存/恢復文字，192 色鍵
        # 透明）換掉執行期灰階 save/up；列高49與右側樹格版面不動。
        # STRING 32827 保存當前腳本的屬性 / 32830 恢復到預設的屬性
        for text, icon, cmd, padx, tip in (
                ("保存", "prop_save", self._save_prop_panel, (26, 0),
                 "保存當前腳本的屬性"),
                ("恢復", "prop_restore", self._restore_prop_defaults, (52, 0),
                 "恢復到預設的屬性")):
            img = self._icon(icon)
            btn = tk.Label(btn_row, text="" if img else text, image=img or "",
                           font=FONT_SMALL, bg="white",
                           fg="#666666", cursor="hand2")
            btn.pack(side="left", padx=padx)
            btn.bind("<Button-1>", lambda _e, c=cmd: c())
            btn.bind("<Enter>",
                     lambda _e, t=tip: self._set_status(t))
        # 屬性樹格（自繪格線，列高20）
        self._prop_state = {
            "desc": "", "file": "", "begin": (121, 0), "pause": (0, 0),
            "stop": (123, 0),
            "all_stop": normalize_hotkey(
                self.settings.get("all_stop_hotkey", 0),
                self.settings.get("all_stop_hotkey_mod", 0)),
            "auto": False, "search": self._search_text,
            "repeat_type": "循環", "repeat_num": "1",
            "enable": True, "run_once": False}
        self._prop_value_labels = {}
        self._prop_custom_open = False
        self._prop_dirty = False
        # Step15B：格區改 Canvas 捲動，保存列與說明框釘住不被擠出
        _prop_canvas = tk.Canvas(tab_prop, bg="white", highlightthickness=0,
                                 yscrollincrement=20)
        _prop_scroll = ttk.Scrollbar(tab_prop, orient="vertical",
                                     command=_prop_canvas.yview)
        _prop_canvas.configure(yscrollcommand=_prop_scroll.set)
        _prop_scroll.pack(side="right", fill="y")  # Step16 捲軸先 pack
        _prop_canvas.pack(side="left", fill="both", expand=True)
        grid = tk.Frame(_prop_canvas, bg="white")
        _prop_win = _prop_canvas.create_window((0, 0), window=grid,
                                               anchor="nw")
        self._prop_canvas = _prop_canvas
        self._prop_scroll = _prop_scroll
        self._prop_win = _prop_win
        grid.bind("<Configure>", lambda _e: self._refresh_prop_scroll())
        _prop_canvas.bind("<Configure>", lambda e: _prop_canvas.itemconfigure(
            _prop_win, width=e.width))
        self._prop_grid = grid
        self._prop_group(grid, "基本", True)
        self._prop_field(grid, "desc", "描述", "entry")
        self._prop_field(grid, "file", "檔案名", None)
        self._prop_group(grid, "熱鍵", True)
        self._prop_field(grid, "begin", "啟動熱鍵", "hotkey")
        self._prop_field(grid, "pause", "暫停/繼續熱鍵", "hotkey")
        self._prop_field(grid, "stop", "中止熱鍵", "hotkey")
        self._prop_field(grid, "all_stop", "全部中止熱鍵", "hotkey")
        self._prop_group(grid, "運行", True)
        self._prop_field(grid, "auto", "自動運行", "bool")
        self._prop_custom_head = self._prop_group(
            grid, "自定義", False, toggle=True)
        custom = tk.Frame(grid, bg="white")
        self._prop_custom = custom
        self._prop_field(custom, "search", "快查", "entry")
        self._prop_field(custom, "repeat_type", "腳本循環", "combo",
                         values=("循環", "循環到按中止鍵為止", "循環一段時間"))
        self._prop_field(custom, "repeat_num", "循環次數", "entry")
        self._prop_field(custom, "repeat_dlg", "循環執行", "action",
                         action=self.open_repeat_dialog)
        self._prop_field(custom, "enable", "有效（啟用熱鍵）", "bool")
        self._prop_field(custom, "run_once", "禁止重複運行", "bool")
        self._prop_field(custom, "schedule", "定時運行", "action",
                         action=self.schedule_selected)
        self._prop_field(custom, "uservar", "腳本設置（UserVar）", "action",
                         action=self.setup_selected)
        # 下方說明灰框（高71，#e9e9e9，框#c4c4c4）
        desc_box = tk.Frame(tab_prop, bg="#e9e9e9", height=71,
                            highlightbackground="#c4c4c4",
                            highlightthickness=1)
        desc_box.pack(side="bottom", fill="x", padx=6, pady=6,
                      before=_prop_scroll)
        desc_box.pack_propagate(False)
        self._prop_hint = tk.Label(desc_box, text="", font=FONT_SMALL,
                                   bg="#e9e9e9", fg="#888888",
                                   wraplength=240, justify="left")
        self._prop_hint.pack(anchor="nw", padx=6, pady=4)
        _bind_wheel_scroll(grid, _prop_canvas)  # Step16 任意子控件滾輪
        _bind_wheel_scroll(_prop_canvas, _prop_canvas, recursive=False)
        self._show_prop_tab("prop")
        self._refresh_prop_labels()
        if not self._prop_panel_visible:
            paned.forget(panel)

    def _show_prop_tab(self, key):
        for name, frame in self._prop_tabs.items():
            if name == key:
                frame.pack(fill="both", expand=True)
            else:
                frame.pack_forget()
            self._prop_tab_btns[name].configure(
                bg="white" if name == key else "#e9e9e9")

    def _prop_group(self, parent, text, expanded, toggle=False):
        row = tk.Frame(parent, bg="#e9e9e9", height=20)
        row.pack(fill="x")
        row.pack_propagate(False)
        mark = "⊟" if expanded else "⊞"
        label = tk.Label(row, text="%s %s" % (mark, text),
                         font=("微軟正黑體", 9, "bold"), bg="#e9e9e9",
                         fg="#333333", anchor="w")
        label.pack(side="left", padx=(8, 0))
        if toggle:
            for widget in (row, label):
                widget.configure(cursor="hand2")
                widget.bind("<Button-1>", self._toggle_prop_custom)
            row._mark_label = label
            row._group_text = text
        return row

    def _refresh_prop_scroll(self):
        """Step16：屬性格 scrollregion 同步（收合自定義後舊高度殘留
        會讓 scrollregion 不縮），並夾住 yview。"""
        canvas = getattr(self, "_prop_canvas", None)
        grid = getattr(self, "_prop_grid", None)
        if canvas is None or grid is None or not canvas.winfo_exists():
            return
        total = max(grid.winfo_reqheight(), 1)
        try:
            canvas.itemconfigure(self._prop_win, height=total)
        except Exception:
            pass
        canvas.configure(scrollregion=(
            0, 0, max(canvas.winfo_width(), grid.winfo_reqwidth(), 1),
            total))
        max_first = max(0.0, (total - max(canvas.winfo_height(), 1))
                        / float(total))
        if canvas.yview()[0] > max_first:
            canvas.yview_moveto(max_first)

    def _toggle_prop_custom(self, _event=None):
        self._prop_custom_open = not self._prop_custom_open
        head = self._prop_custom_head
        head._mark_label.configure(
            text="%s %s" % ("⊟" if self._prop_custom_open else "⊞",
                            head._group_text))
        if self._prop_custom_open:
            self._prop_custom.pack(fill="x", after=head)
        else:
            self._prop_custom.pack_forget()
        self.root.after_idle(self._refresh_prop_scroll)  # Step16

    def _prop_field(self, parent, key, label_text, kind, values=None,
                    action=None):
        row = tk.Frame(parent, bg="white", height=20)
        row.pack(fill="x")
        row.pack_propagate(False)
        tk.Frame(row, bg="#e9e9e9", width=27).pack(side="left", fill="y")
        tk.Label(row, text=label_text, font=FONT_SMALL, bg="white",
                 fg="#333333", anchor="w", width=12).pack(
                     side="left", fill="y")
        tk.Frame(row, bg="#f0f0f0", width=1).pack(side="left", fill="y")
        value = tk.Label(row, text="", font=FONT_SMALL, bg="white",
                         fg="#333333", anchor="w")
        value.pack(side="left", fill="both", expand=True, padx=(4, 0))
        tk.Frame(row, bg="#f0f0f0", height=1).place(
            relx=0, rely=1.0, relwidth=1.0, anchor="sw")
        self._prop_value_labels[key] = value
        # 欄位說明灰框：STRING 61991/61992/61994/61997/62007/
        # 62024/62040/62084 原文（對映見 qm_help.PROP_DESCRIPTIONS）
        _desc = PROP_DESCRIPTIONS.get(key)
        if _desc:
            def _show_desc(_e=None, t=_desc):
                if hasattr(self, "_prop_hint"):
                    self._prop_hint.configure(text=t)
            row.bind("<Enter>", _show_desc)
            value.bind("<Enter>", _show_desc)
        if kind:
            value.configure(cursor="hand2")
            value.bind("<Button-1>", lambda _e, k=key, kd=kind, v=values,
                       a=action, cell=value:
                       self._edit_prop_value(k, kd, v, a, cell))
        return row

    def _prop_display(self, key):
        state = self._prop_state
        if key in ("begin", "pause", "stop", "all_stop"):
            vk, mod = state[key]
            return hotkey_display(vk, mod) if vk else ""
        if key in ("auto", "enable", "run_once"):
            return "是" if state[key] else "否"
        if key in ("repeat_dlg", "schedule", "uservar"):
            return "…"
        return str(state.get(key, "") or "")

    def _refresh_prop_labels(self):
        for key, label in self._prop_value_labels.items():
            label.configure(text=self._prop_display(key))

    def _edit_prop_value(self, key, kind, values, action, cell):
        if key != "search" and not self.selected_path():
            self._set_status("請先選取一個腳本，再修改腳本屬性。")
            return
        if kind == "action":
            if action:
                action()
            return
        if kind == "bool":
            self._prop_state[key] = not self._prop_state[key]
            self._prop_dirty = True
            self._refresh_prop_labels()
            return
        if kind == "hotkey":
            self._edit_prop_hotkey(key)
            return
        # entry/combo：小輸入框覆蓋值欄（原版樹格就地編輯）
        if kind == "combo":
            editor = ttk.Combobox(cell, values=values, state="readonly",
                                  font=FONT_SMALL)
            editor.set(self._prop_state[key])
        else:
            editor = ttk.Entry(cell, font=FONT_SMALL)
            editor.insert(0, str(self._prop_state.get(key, "") or ""))
        editor.place(relx=0, rely=0, relwidth=1.0, relheight=1.0)
        editor.focus_set()
        if kind == "entry":
            editor.select_range(0, "end")
        done = []

        def commit(_event=None):
            if done:
                return
            done.append(True)
            self._prop_state[key] = editor.get().strip()
            self._prop_dirty = True
            editor.destroy()
            if key == "repeat_type":   # Type=1 清空次數顯示，反之補 1
                if self._prop_state[key] == "循環到按中止鍵為止":
                    self._prop_state["repeat_num"] = ""
                elif not str(self._prop_state.get("repeat_num", "")).isdigit():
                    self._prop_state["repeat_num"] = "1"
            self._refresh_prop_labels()
            if key == "search":
                self._search_text = self._prop_state["search"]
                self._fill_script_list()
                if self._search_text and not self._visible_paths():
                    self._set_status("沒有找到 %s" % self._search_text)
        editor.bind("<Return>", commit)
        editor.bind("<FocusOut>", commit)
        if kind == "combo":
            editor.bind("<<ComboboxSelected>>", commit)
        def cancel(_event=None):
            # Esc 取消：先標記 done，destroy 觸發的 FocusOut 不再
            # commit（舊版取消後值仍被寫回 _prop_state）
            if done:
                return
            done.append(True)
            editor.destroy()
            self._refresh_prop_labels()
        editor.bind("<Escape>", cancel)

    def _edit_prop_hotkey(self, key):
        win = tk.Toplevel(self.root)
        win.title("設定熱鍵")
        win.configure(bg="white")
        win.transient(self.root)
        win.resizable(False, False)
        vk, mod = self._prop_state[key]
        # 清單19：提示 Esc 可直接設定（舊版擷取把 Esc 當取消）
        ttk.Label(win, text="點按鈕後按熱鍵（Esc 可設定，✕ 清除）：",
                  font=FONT_SMALL).pack(padx=14, pady=(12, 2))
        capture = HotkeyCapture(win, vk, mod, width=16)
        capture.pack(padx=14, pady=(2, 8))

        def ok():
            self._prop_state[key] = capture.get()
            self._prop_dirty = True
            self._refresh_prop_labels()
            win.destroy()
        row = tk.Frame(win, bg="white")
        row.pack(pady=(0, 12))
        ok_btn = ttk.Button(row, text="確定", command=ok)
        ok_btn.pack(side="left", padx=4)
        cancel_btn = ttk.Button(row, text="取消", command=win.destroy)
        cancel_btn.pack(side="left", padx=4)
        center_window(win, self.root)
        _dialog_keys(win, [capture, ok_btn, cancel_btn], focus=ok_btn,
                     on_escape=win.destroy, on_return=ok)
        win.grab_set()

    def toggle_prop_panel(self):
        if not hasattr(self, "_prop_panel"):
            return
        self._prop_panel_visible = not self._prop_panel_visible
        if self._prop_panel_visible:
            self._scripts_paned.add(self._prop_panel, weight=0)
            self._update_prop_panel()
        else:
            self._scripts_paned.forget(self._prop_panel)

    def _on_search_changed(self, *_args):
        self._search_text = self._prop_state["search"].strip()
        self._fill_script_list()

    def _restore_prop_defaults(self):
        """恢復到預設的屬性（STRING 32830）：熱鍵/運行/循環回新腳本
        預設（範例「我的腳本1.Q」BeginHotkey=121/StopHotkey=123、
        Repeat Type=1 Number=1）；描述/檔案名/快查/註解非預設屬性，
        不動（推定）。舊版只重載檔案值，未保存編輯被默默丟棄且
        已保存的非預設屬性永遠恢復不了。"""
        if not hasattr(self, "_prop_state"):
            return
        if not self.selected_path():
            self._set_status("請先選取一個腳本，再恢復預設屬性。")
            return
        state = self._prop_state
        state["begin"] = (121, 0)
        state["pause"] = (0, 0)
        state["stop"] = (123, 0)
        state["auto"] = False
        state["repeat_type"] = "循環到按中止鍵為止"
        state["repeat_num"] = ""
        state["enable"] = True
        state["run_once"] = bool(
            self.settings.get("default_run_once"))
        self._prop_dirty = True
        self._refresh_prop_labels()
        self._set_status("已恢復到預設的屬性，按「保存」寫回腳本檔。")

    def _update_prop_panel(self):
        if not hasattr(self, "_prop_state"):
            return
        path = self.selected_path()
        # 清單15：同腳本未保存屬性不可被刷新/排序覆寫丟棄
        if getattr(self, "_prop_dirty", False) and path and \
                path == getattr(self, "_prop_path", None):
            return
        self._prop_path = path
        qs = self.scripts.get(path) if path else None
        if qs is None:
            self._prop_dirty = False
            if hasattr(self, "_prop_comment"):
                self._prop_comment.delete("1.0", "end")
            self._prop_hint.configure(
                text="選取左側腳本後可在此修改屬性，按「保存」寫回 .Q。")
            return
        general = getattr(qs, "general", {}) or {}
        repeat = getattr(qs, "repeat", {}) or {}

        def _int(k, default=0):
            try:
                return int(float(general.get(k, default) or 0))
            except (TypeError, ValueError):
                return default
        state = self._prop_state
        state["desc"] = getattr(qs, "description", "") or ""
        state["file"] = os.path.basename(path)
        # 清單9：屬性熱鍵正規化（非法值顯示空白不崩潰、mod 遮罩）
        state["begin"] = normalize_hotkey(
            general.get("BeginHotkey", 121), general.get("BeginHotkeyMod", 0))
        state["pause"] = normalize_hotkey(
            general.get("PauseHotkey", 0), general.get("PauseHotkeyMod", 0))
        state["stop"] = normalize_hotkey(
            general.get("StopHotkey", 123), general.get("StopHotkeyMod", 0))
        state["all_stop"] = normalize_hotkey(
            self.settings.get("all_stop_hotkey", 0),
            self.settings.get("all_stop_hotkey_mod", 0))
        rtype = str(repeat.get("Type", "0"))
        state["repeat_type"] = (
            "循環到按中止鍵為止" if rtype == "1"
            else "循環一段時間" if rtype == "2" else "循環")
        # Type=1 Number 為原版未初始化垃圾值（範例 3954080/1943232333），
        # 屬性面板不照顯示（清空）；保存時亦不覆寫原值。
        state["repeat_num"] = ("" if rtype == "1"
                               else str(repeat.get("Number", "1")))
        state["enable"] = str(general.get("Enable", 1)) not in ("0", "False")
        state["run_once"] = str(general.get("RunOnce", 0)) not in (
            "0", "False", "")
        state["auto"] = str(general.get("AutoRun", 0)) not in (
            "0", "False", "")
        self._prop_loading = True
        self._prop_comment.delete("1.0", "end")
        self._prop_comment.insert("1.0", getattr(qs, "comment", "") or "")
        self._prop_comment.edit_modified(False)
        self._prop_loading = False
        self._prop_dirty = False
        self._refresh_prop_labels()
        self._prop_hint.configure(text="修改後按「保存」寫回腳本檔。")

    def _save_prop_panel(self):
        path = self._prop_path or self.selected_path()
        qs = self.scripts.get(path) if path else None
        if qs is None:
            messagebox.showinfo("腳本屬性", "請先選取一個腳本。",
                                parent=self.root)
            return False
        state = self._prop_state
        # 清單15：循環次數非法不可靜默變 1；啟動/暫停/中止同鍵
        # 提示（STRING 62153「此熱鍵已被設置」同義，推定套用）
        if state.get("repeat_type") != "循環到按中止鍵為止":
            try:
                _num = int(str(state.get("repeat_num", "")).strip())
                if _num < 1:
                    raise ValueError
            except (TypeError, ValueError):
                messagebox.showwarning(
                    "腳本屬性", "循環次數須為正整數，請重新輸入。",
                    parent=self.root)
                return False
        _seen = {}
        for _k, _label in (("begin", "啟動熱鍵"), ("pause", "暫停熱鍵"),
                           ("stop", "中止熱鍵")):
            _hk = normalize_hotkey(*state[_k])
            if _hk[0] and _hk in _seen:
                messagebox.showwarning(
                    "腳本屬性",
                    "此熱鍵已被設置：%s與%s相同，請改用其他熱鍵。"
                    % (_seen[_hk], _label), parent=self.root)
                return False
            _seen[_hk] = _label
        general = qs.general if isinstance(
            getattr(qs, "general", None), dict) else {}
        qs.general = general
        general["Description"] = state["desc"].strip()
        for key, gkey, mod_key in (
                ("begin", "BeginHotkey", "BeginHotkeyMod"),
                ("pause", "PauseHotkey", "PauseHotkeyMod"),
                ("stop", "StopHotkey", "StopHotkeyMod")):
            vk, mod = normalize_hotkey(*state[key])
            general[gkey] = vk
            general[mod_key] = mod
        general["Enable"] = 1 if state["enable"] else 0
        general["RunOnce"] = 1 if state["run_once"] else 0
        general["AutoRun"] = 1 if state["auto"] else 0
        qs.comment = self._prop_comment.get("1.0", "end").strip()
        vk, mod = normalize_hotkey(*state["all_stop"])
        self.settings["all_stop_hotkey"] = vk
        self.settings["all_stop_hotkey_mod"] = mod
        self._save_settings()
        repeat = qs.repeat if isinstance(
            getattr(qs, "repeat", None), dict) else {}
        qs.repeat = repeat
        repeat["Type"] = {"循環到按中止鍵為止": "1",
                          "循環一段時間": "2"}.get(state["repeat_type"], "0")
        if repeat["Type"] != "1":
            try:
                repeat["Number"] = str(max(1, int(state["repeat_num"])))
            except (TypeError, ValueError):
                repeat["Number"] = "1"
        try:
            self._save_script(qs, path)
        except Exception as exc:
            messagebox.showerror("腳本屬性", "保存失敗：%s" % exc,
                                 parent=self.root)
            return False
        self._fill_script_list()
        self._register_hotkeys()
        self._update_prop_panel()
        self._prop_dirty = False
        self._set_status("已保存腳本屬性：%s" % os.path.basename(path))
        return True

    # ------------------------------------------------------------ 定時運行
    def schedule_selected(self):
        path = self._require_selected()
        if not path:
            return
        win = tk.Toplevel(self.root)
        win.title("定時運行")
        win.configure(bg="white")
        win.transient(self.root)
        tk.Label(win, text="腳本：%s" % os.path.basename(path), font=FONT_BOLD,
                 bg="white").pack(anchor="w", padx=14, pady=(12, 6))
        mode = tk.StringVar(value="delay")
        delay_row = tk.Frame(win, bg="white")
        delay_row.pack(anchor="w", padx=14, pady=4)
        ttk.Radiobutton(delay_row, variable=mode, value="delay",
                        text="延遲").pack(side="left")
        delay_min = ttk.Spinbox(delay_row, from_=1, to=10080, width=8,
                                font=FONT)
        delay_min.insert(0, "10")
        delay_min.pack(side="left", padx=4)
        tk.Label(delay_row, text="分鐘後運行", font=FONT, bg="white").pack(side="left")
        daily_row = tk.Frame(win, bg="white")
        daily_row.pack(anchor="w", padx=14, pady=4)
        ttk.Radiobutton(daily_row, variable=mode, value="daily",
                        text="每日").pack(side="left")
        hour = ttk.Spinbox(daily_row, from_=0, to=23, width=5, font=FONT)
        hour.insert(0, "9")
        hour.pack(side="left", padx=4)
        tk.Label(daily_row, text="時", font=FONT, bg="white").pack(side="left")
        minute = ttk.Spinbox(daily_row, from_=0, to=59, width=5, font=FONT)
        minute.insert(0, "0")
        minute.pack(side="left", padx=4)
        tk.Label(daily_row, text="分運行（每天重複）", font=FONT,
                 bg="white").pack(side="left")

        def confirm():
            try:
                if mode.get() == "delay":
                    minutes = max(1, int(delay_min.get()))
                    when = time.time() + minutes * 60
                    desc = "%d 分鐘後" % minutes
                    daily = False
                else:
                    when = self._next_daily_time(int(hour.get()),
                                                 int(minute.get()))
                    desc = "每日 %02d:%02d" % (int(hour.get()),
                                               int(minute.get()))
                    daily = True
            except (TypeError, ValueError):
                messagebox.showwarning("定時運行", "時間格式不正確。",
                                       parent=win)
                return
            if mode.get() == "daily" and not (
                    0 <= int(hour.get()) <= 23
                    and 0 <= int(minute.get()) <= 59):
                messagebox.showwarning(
                    "定時運行", "每日時間須為 0-23 時、0-59 分。",
                    parent=win)
                return
            self._add_schedule(path, when, desc, daily)
            win.destroy()

        bar = tk.Frame(win, bg="white")
        bar.pack(pady=12)
        ok_btn = ttk.Button(bar, text="確定", width=12, command=confirm)
        ok_btn.pack(side="left", padx=6)
        cancel_btn = ttk.Button(bar, text="取消", width=12,
                                command=win.destroy)
        cancel_btn.pack(side="left", padx=6)
        center_window(win, self.root)
        _dialog_keys(win, [delay_min, hour, minute, ok_btn, cancel_btn],
                     focus=delay_min, on_escape=win.destroy,
                     on_return=confirm)
        delay_min.select_range(0, "end")
        win.grab_set()

    @staticmethod
    def _next_daily_time(hour, minute):
        now = time.localtime()
        target = time.mktime((now.tm_year, now.tm_mon, now.tm_mday,
                              hour, minute, 0, 0, 0, -1))
        if target <= time.time():
            target += 86400
        return target

    def _add_schedule(self, path, when, desc, daily):
        entry = {"path": path, "when": when, "desc": desc, "daily": daily,
                 "after_id": None}
        delay_ms = max(1000, int((when - time.time()) * 1000))
        entry["after_id"] = self.root.after(
            delay_ms, lambda e=entry: self._fire_schedule(e))
        self.schedules.append(entry)
        self._log_run(os.path.basename(path), "已定時（%s）" % desc)
        self._set_status("已定時運行：%s（%s，%s）" % (
            os.path.basename(path), desc,
            time.strftime("%m-%d %H:%M", time.localtime(when))))

    def _fire_schedule(self, entry):
        if getattr(self, "_closing", False):
            return
        if entry in self.schedules:
            self.schedules.remove(entry)
        self._log_run(os.path.basename(entry["path"]), "定時觸發")
        self.run_script(entry["path"])
        if entry["daily"]:
            hh_mm = time.localtime(entry["when"])
            self._add_schedule(entry["path"],
                               self._next_daily_time(hh_mm.tm_hour,
                                                     hh_mm.tm_min),
                               entry["desc"], True)

    def cancel_schedule(self, entry):
        if entry.get("after_id"):
            try:
                self.root.after_cancel(entry["after_id"])
            except tk.TclError:
                pass
        if entry in self.schedules:
            self.schedules.remove(entry)
        self._log_run(os.path.basename(entry["path"]), "取消定時")
        self._set_status("已取消定時：%s" % os.path.basename(entry["path"]))

    # ------------------------------------------------------------ 運行日誌
    def _log_run(self, script_name, result):
        self.run_log.append((time.strftime("%Y-%m-%d %H:%M:%S"),
                             script_name, result))
        del self.run_log[:-500]
        if self._log_win is not None and self._log_win.winfo_exists():
            self._fill_run_log()

    def open_run_log(self):
        if self._log_win is not None and self._log_win.winfo_exists():
            self._log_win.lift()
            return
        win = tk.Toplevel(self.root)
        self._log_win = win
        win.title("運行日誌")
        win.configure(bg="white")
        win.geometry("660x450")
        win.minsize(480, 320)  # Step15B
        win.transient(self.root)
        columns = ("time", "script", "result")
        tree = ttk.Treeview(win, columns=columns, show="headings",
                            style="Scripts.Treeview", selectmode="browse")
        for col, text, width in (("time", "時間", 150), ("script", "腳本", 220),
                                 ("result", "結果", 240)):
            tree.heading(col, text=text)
            tree.column(col, width=width,
                        anchor="w" if col != "time" else "center")
        _log_scroll = ttk.Scrollbar(win, orient="vertical",
                                    command=tree.yview)
        tree.configure(yscrollcommand=_log_scroll.set)
        _log_scroll.pack(side="right", fill="y", pady=8)
        tree.pack(fill="both", expand=True, padx=(8, 0), pady=8)
        self._log_tree = tree

        def export():
            target = filedialog.asksaveasfilename(
                title="匯出運行日誌", defaultextension=".txt",
                filetypes=[("文字檔", "*.txt")], parent=win)
            if not target:
                return
            try:
                with open(target, "w", encoding="utf-8") as fh:
                    for when, name, result in self.run_log:
                        fh.write("%s\t%s\t%s\n" % (when, name, result))
                self._set_status("已匯出運行日誌：%s" % target)
            except OSError as exc:
                messagebox.showerror("運行日誌", "匯出失敗：%s" % exc,
                                     parent=win)

        bar = tk.Frame(win, bg="white")
        bar.pack(fill="x", padx=8, pady=(0, 8))
        buttons = []
        for text, func in (("清空", lambda: (self.run_log.clear(),
                                             self._fill_run_log())),
                           ("匯出 txt", export),
                           ("關閉", win.destroy)):
            btn = tk.Button(bar, text=text, command=func, font=FONT,
                            bg="white", relief="groove", bd=1,
                            cursor="hand2")
            btn.pack(side="left", padx=3)
            buttons.append(btn)
        center_window(win, self.root)
        _dialog_keys(win, [tree] + buttons, focus=tree,
                     on_escape=win.destroy)
        self._fill_run_log()

    def _fill_run_log(self):
        tree = getattr(self, "_log_tree", None)
        if tree is None or not tree.winfo_exists():
            return
        tree.delete(*tree.get_children())
        for when, name, result in reversed(self.run_log):
            tree.insert("", "end", values=(when, name, result))
        if not self.run_log:
            tree.insert("", "end", values=("", "（尚無運行紀錄）", ""))

    # ------------------------------------------------------------ 命令大全/腳本庫
    def open_command_help(self):
        show_command_help(self.root)

    def open_script_library(self):
        """腳本庫：列 lib 命令庫與函數（原版底部連結）。
        清單32A：原版「資源庫」（STRING 33047/33050 會員增值服務
        下載）為線上服務，本窗改顯示本機 lib 命令庫，明標本機降級。"""
        import re as _re
        win = tk.Toplevel(self.root)
        win.title("腳本庫 — 命令庫")
        win.configure(bg="white")
        win.geometry("640x450")
        win.minsize(480, 320)  # Step15B
        win.transient(self.root)
        lib_dir = os.path.join(resource_base_dir(), "lib")
        tree = ttk.Treeview(win, columns=("func",), show="tree headings",
                            style="Scripts.Treeview", selectmode="browse")
        tree.heading("#0", text="命令庫")
        tree.heading("func", text="函數")
        tree.column("#0", width=220)
        tree.column("func", width=360, stretch=True)
        _lib_scroll = ttk.Scrollbar(win, orient="vertical",
                                    command=tree.yview)
        tree.configure(yscrollcommand=_lib_scroll.set)
        _lib_scroll.pack(side="right", fill="y", pady=8)
        tree.pack(fill="both", expand=True, padx=(8, 0), pady=8)
        if os.path.isdir(lib_dir):
            for name in sorted(os.listdir(lib_dir)):
                if not name.lower().endswith(".qml"):
                    continue
                parent = tree.insert("", "end", text=name, open=True,
                                     image=self._icon("rail_script", subsample=2) or "",
                                     values=("",))
                try:
                    with open(os.path.join(lib_dir, name), "rb") as fh:
                        raw = fh.read()
                    text = decode_text(raw) if decode_text else \
                        raw.decode("utf-8", "replace")
                except OSError:
                    text = ""
                for func in _re.findall(
                        r"(?im)^\s*(?:Sub|Function)\s+([^\s(]+)", text):
                    tree.insert(parent, "end", text="",
                                values=(func,))
        tk.Label(win, font=FONT_SMALL, bg="white", fg="#666666",
                 justify="left", wraplength=620, text=(
                     "資源庫：會員增值服務功能，提供精品插件、命令庫等"
                     "資源下載（STRING 33050）為原版線上服務；"
                     "本復刻版改顯示本機 lib 命令庫（本機降級，"
                     "不連線下載）。")).pack(anchor="w", padx=8, pady=(0, 4))
        bar = tk.Frame(win, bg="white")
        bar.pack(fill="x", padx=8, pady=(0, 8))
        tk.Label(bar, text="在腳本中以 Import \"lib/命令庫.qml\" 載入後呼叫函數。",
                 font=FONT_SMALL, bg="white", fg="#666666").pack(side="left")
        close_btn = tk.Button(bar, text="關閉", command=win.destroy,
                              font=FONT, bg="white", relief="groove",
                              bd=1, cursor="hand2")
        close_btn.pack(side="right")
        center_window(win, self.root)
        _dialog_keys(win, [tree, close_btn], focus=tree,
                     on_escape=win.destroy)

    def _popup_menu(self, button, items):
        menu = tk.Menu(self.root, tearoff=0, font=FONT)
        for label, func in items:
            menu.add_command(label=label, command=func)
        menu.tk_popup(button.winfo_rootx(),
                      button.winfo_rooty() + button.winfo_height())

    def _update_prop_button(self):
        try:
            sel = self.script_list.selection()
            if not sel or self.current_page != "scripts":
                self.prop_button.place_forget()
                return
            bbox = self.script_list.bbox(sel[0])
            if not bbox:
                self.prop_button.place_forget()
                return
            width = self._table_frame.winfo_width()
            self.prop_button.place(x=max(0, width - 72), y=bbox[1],
                                   width=52, height=bbox[3])
            self.prop_button.lift()
        except tk.TclError:
            pass

    # ------------------------------------------------------------ 快速引導頁
    def _build_guide_page(self, page):
        tk.Label(page, text="歡迎使用按鍵精靈",
                 font=("微軟正黑體", 26), fg="#666666", bg="white").pack(
                     anchor="w", padx=36, pady=(22, 8))
        tiles = tk.Frame(page, bg="white")
        tiles.pack(fill="x", padx=30)
        # 三圖磚改原版 icon 放大（缺檔退回文字）
        for icon, scale, text, func in (
                ("main_new", 3, "新建腳本", self.new_script_action),
                ("main_record", 3, "錄製腳本", self.open_recorder),
                ("help", 3, "第一次寫腳本", self.show_help)):
            tile = tk.Frame(tiles, bg=self.c_tile, width=190, height=196,
                            cursor="hand2")
            tile.pack(side="left", padx=28, expand=True, fill="x")  # Step15B 最大化伸展
            tile.pack_propagate(False)
            img = self._icon(icon, scale=scale)
            img_label = tk.Label(tile, image=img,
                                 text="" if img is not None else text[:2],
                                 font=("微軟正黑體", 28, "bold"),
                                 bg=self.c_tile, fg=self.c_dark)
            img_label.pack(expand=True, pady=(24, 4))
            text_label = tk.Label(tile, text=text, bg=self.c_tile,
                                  fg=self.c_dark,
                                  font=("微軟正黑體", 13, "bold"))
            text_label.pack(pady=(0, 20))
            for widget in (tile, img_label, text_label):
                widget.bind("<Button-1>", lambda _e, f=func: f())
                widget.bind("<Enter>", lambda _e, w=(tile, img_label, text_label):
                            [x.configure(bg=self.c_tile_hover) for x in w])
                widget.bind("<Leave>", lambda _e, w=(tile, img_label, text_label):
                            [x.configure(bg=self.c_tile) for x in w])
        tk.Frame(page, bg="#e5e5e5", height=1).pack(fill="x", padx=30, pady=(10, 8))

        bottom = tk.Frame(page, bg="white")
        bottom.pack(fill="both", expand=True, padx=30)
        left = tk.Frame(bottom, bg="white")
        left.pack(side="left", fill="both", expand=True)
        head = tk.Frame(left, bg="white")
        head.pack(fill="x")
        tk.Label(head, text="最近修改的腳本：", font=FONT_BOLD,
                 bg="white").pack(side="left")
        link = tk.Label(head, text="全部打開", font=FONT, fg=self.c_dark,
                        bg="white", cursor="hand2")
        link.pack(side="left", padx=24)
        link.bind("<Button-1>", lambda _e: self._open_all_recent())
        self.recent_list = ttk.Treeview(left, columns=("desc",), show="tree",
                                        selectmode="browse", height=6,
                                        style="Recent.Treeview")
        self.recent_list.column("#0", width=30, stretch=False, anchor="center")
        self.recent_list.column("desc", width=420, stretch=True, anchor="w")
        _recent_scroll = ttk.Scrollbar(left, orient="vertical",
                                       command=self.recent_list.yview)
        self.recent_list.configure(yscrollcommand=_recent_scroll.set)
        # Step15B：不再顯示先 pack bottom，否則被清單+捲軸擠到右下角
        self.no_guide_var = tk.BooleanVar(
            value=not self.settings.get("show_guide", 1))
        ttk.Checkbutton(left, variable=self.no_guide_var, text="不再顯示",
                        command=self._on_no_guide).pack(
                            side="bottom", anchor="w", pady=4)
        _recent_scroll.pack(side="right", fill="y", pady=4)  # Step16 先 pack
        self.recent_list.pack(side="left", fill="both", expand=True, pady=4)
        self._recent_scroll = _recent_scroll
        self.recent_list.bind("<Double-1>", self._open_recent)
        # 右側吉祥物：原版藍機器人圖（缺檔退回文字）
        mascot = tk.Frame(bottom, bg="white")
        mascot.pack(side="right", anchor="se", padx=10)
        tk.Label(mascot, text="按鍵學院《新手教程》", bg="white",
                 fg=self.c_dark, font=FONT_BOLD).pack()
        robot_img = self._icon("robot")
        tk.Label(mascot, image=robot_img,
                 text="" if robot_img is not None else "按鍵精靈",
                 font=FONT_TITLE, bg="white", fg=self.c_dark).pack()

    def _open_all_recent(self):
        """快速引導「全部打開」：把最近修改清單逐支開進編輯器分頁
        （舊版只切到全部腳本頁，點了像沒反應；原版行為無證據，
        依連結文字字面實作，推定）。"""
        paths = [p for p in getattr(self, "_recent_paths", [])
                 if os.path.isfile(p)]
        if not paths:
            self._set_status("最近修改清單是空的，沒有可打開的腳本。")
            return
        opened = 0
        for path in paths:
            if path.lower().endswith(".qe"):
                continue
            qs = self.scripts.get(path)
            if qs is not None:
                self._open_editor(qs)
                opened += 1
        self._set_status("已打開最近修改的 %d 個腳本。" % opened)

    def _fill_recent(self):
        if not hasattr(self, "recent_list"):
            return
        paths = [p for p in self.scripts if os.path.isfile(p)]
        paths.sort(key=lambda p: os.path.getmtime(p), reverse=True)
        self._recent_paths = paths[:6]
        self.recent_list.delete(*self.recent_list.get_children())
        for path in self._recent_paths:
            qs = self.scripts.get(path)
            name = (getattr(qs, "description", "") if qs else "") or \
                os.path.splitext(os.path.basename(path))[0]
            rel = os.path.relpath(path, self.script_dir)
            self.recent_list.insert(
                "", "end", image=self._icon("main_new", subsample=2) or "",  # script_file 全透明已換
                values=("%s\n    %s" % (name, rel),))

    def _open_recent(self, _event=None):
        sel = self.recent_list.selection()
        if not sel:
            return
        index = self.recent_list.index(sel[0])
        if index >= len(self._recent_paths):
            return
        path = self._recent_paths[index]
        if path.lower().endswith(".qe"):
            self._open_qe(path)
            return
        qs = self.scripts.get(path)
        if qs is not None:
            self._open_editor(qs)
        else:
            messagebox.showerror(
                "最近腳本", "此腳本載入失敗，無法開啟。\n%s" % path,
                parent=self.root)

    def _on_no_guide(self):
        self.settings["show_guide"] = 0 if self.no_guide_var.get() else 1
        self._save_settings()
        self._set_status("已保存：啟動時%s快速引導。" %
                         ("不再顯示" if self.no_guide_var.get() else "顯示"))

    # ------------------------------------------------------------ 狀態列
    def _build_statusbar(self):
        bar = tk.Frame(self.root, bg=self.c_dark)
        bar.pack(fill="x", side="bottom")
        links = [("官方教程", "monitor", 3, lambda: self.show_page("guide")),
                 ("命令大全", "list_add", 1, self.open_command_help),
                 ("知識庫", "interface", 1, self.open_script_library),
                 ("腳本", "rail_script", 3, lambda: self.show_page("scripts")),
                 # 成為作者照 BOTTOM_BAR_AD.HTM href（清單34D）
                 ("成為作者", "home", 2,
                  lambda: webbrowser.open(SELL_SCRIPT_URL))]
        for text, icon, sub, func in links:
            img = self._icon(icon, subsample=sub)
            btn = tk.Button(bar, text=text, image=img,
                            compound="left" if img is not None else "none",
                            command=func, font=FONT_SMALL, bg=self.c_dark,
                            fg="white", relief="flat", bd=0, highlightthickness=0, cursor="hand2",
                            activebackground=self.c_main,
                            activeforeground="white")
            btn.pack(side="left", padx=8, pady=9)  # Step14I 量測底欄44px
        # 底部中央跑馬燈（BOTTOM_BAR_AD.HTM marquee，間隔
        # marqueeDelay=3000 證實）；句前燈泡圖示 icon_06，本版
        # 無對應原圖，只顯示文字。左五連結/右官網論壇照該 HTML
        # 順序，前四改本機頁降級（見 BOTTOM_BAR_LINKS）。
        self.status = tk.Label(bar, text=MARQUEE_MESSAGES[self._marquee_index],
                               font=FONT_SMALL, bg=self.c_dark, fg="white",
                               anchor="center")
        self.status.pack(side="left", fill="x", expand=True, padx=8)
        if self._marquee_after is not None:
            try:
                self.root.after_cancel(self._marquee_after)
            except Exception:
                pass
        self._marquee_after = self.root.after(MARQUEE_INTERVAL_MS,
                                              self._marquee_tick)
        for text, func in (("論壇", lambda: webbrowser.open(FORUM_URL)),
                           ("官網", lambda: webbrowser.open(OFFICIAL_URL))):
            tk.Button(bar, text=text, command=func, font=FONT_SMALL,
                      bg=self.c_dark, fg="white", relief="flat", bd=0,
                      highlightthickness=0,
                      cursor="hand2", activebackground=self.c_main,
                      activeforeground="white").pack(side="right", padx=8,
                                                      pady=5)

    def _set_status(self, text):
        self._status_at = time.time()
        if hasattr(self, "status"):
            self.status.configure(text=text)

    def _marquee_tick(self):
        """跑馬燈輪播：閒置（顯示跑馬燈句）時換下一句；一般狀態訊息
        至少顯示 6 秒後才恢復輪播（推定，避免訊息被立刻蓋掉）。"""
        self._marquee_after = None
        try:
            if not hasattr(self, "status") or not self.status.winfo_exists():
                return
            current = self.status.cget("text")
            if current in MARQUEE_MESSAGES or \
                    time.time() - self._status_at >= 6:
                self._marquee_index = (self._marquee_index + 1) % \
                    len(MARQUEE_MESSAGES)
                self.status.configure(
                    text=MARQUEE_MESSAGES[self._marquee_index])
                self._status_at = time.time()
            self._marquee_after = self.root.after(MARQUEE_INTERVAL_MS,
                                                  self._marquee_tick)
        except Exception:
            pass

    def _trace(self, text):
        self._set_status(str(text))

    # ------------------------------------------------------------ 腳本掃描
    def refresh(self):
        self.scripts = {}
        if load_q is not None:
            try:
                os.makedirs(self.script_dir, exist_ok=True)
            except OSError as exc:
                self._build_categories()
                self._fill_script_list()
                self._fill_recent()
                self._set_status(
                    "腳本目錄無法使用（%s）：%s" % (self.script_dir, exc))
                return
            for dirpath, _dirs, files in os.walk(self.script_dir):
                for name in sorted(files):
                    lower = name.lower()
                    # 自動備份檔（STRING 62231）不列入腳本列表
                    if name.endswith("自動備份.Q"):
                        continue
                    if lower.endswith(".q") or lower.endswith(".qe"):
                        path = os.path.join(dirpath, name)
                        try:
                            self.scripts[path] = self._load_qe(path) \
                                if lower.endswith(".qe") else load_q(path)
                        except Exception:
                            self.scripts[path] = None
        self._build_categories()
        self._fill_script_list()
        self._fill_recent()
        self._register_hotkeys()

    def _load_qe(self, path):
        """讀取本復刻版加密腳本 .Qe（base64 封裝）回傳 QScript。"""
        with open(path, "rb") as fh:
            raw = fh.read()
        header = b"QM-PY-ENCRYPTED-1\n"
        if not raw.startswith(header):
            raise ValueError("不是本復刻版的加密腳本格式")
        data = base64.b64decode(raw[len(header):])
        if parse_q_text is None:
            raise ValueError("qm_script 缺少 parse_q_text，無法開啟 .Qe")
        text = decode_text(data) if decode_text else data.decode("big5", "replace")
        qs = parse_q_text(text, path)
        qs.path = path
        return qs

    def _categories(self):
        cats = []
        if os.path.isdir(self.script_dir):
            for dirpath, dirs, _files in os.walk(self.script_dir):
                dirs.sort()
                rel = os.path.relpath(dirpath, self.script_dir)
                if rel != ".":
                    cats.append(rel)
        return cats

    def _build_categories(self):
        # Step15：分類由 QMScript 資料夾結構決定（未分類=根目錄），
        # 代碼不寫死分類清單；空 QMScript 只剩未分類。
        self.category_tree.delete(*self.category_tree.get_children())
        self.category_tree.insert("", "end", iid="cat:root",
                                  text=ROOT_CATEGORY)
        for rel in self._categories():
            parent = ""
            parts = rel.split(os.sep)
            for i, part in enumerate(parts):
                iid = "cat:" + os.sep.join(parts[:i + 1])
                if not self.category_tree.exists(iid):
                    self.category_tree.insert(
                        parent, "end", iid=iid, text=part, open=True,
                        image=self._icon("folder_new") or "")
                parent = iid
        if self.current_category == ALL_CATEGORY:
            current = "cat:all"
        elif self.current_category == ROOT_CATEGORY:
            current = "cat:root"
        else:
            current = "cat:" + self.current_category
        if self.category_tree.exists(current):
            self.category_tree.selection_set(current)

    def _on_category_select(self, _event=None):
        sel = self.category_tree.selection()
        if not sel:
            return
        iid = sel[0]
        if iid == "cat:all":
            self.current_category = ALL_CATEGORY
        elif iid == "cat:root":
            self.current_category = ROOT_CATEGORY
        else:
            self.current_category = iid[4:]
        self._fill_script_list()

    def show_all(self):
        self.current_category = ALL_CATEGORY
        self._build_categories()
        self._fill_script_list()
        self.show_page("scripts")

    def _category_folder(self):
        if self.current_category in (ALL_CATEGORY, ROOT_CATEGORY):
            return self.script_dir
        return os.path.join(self.script_dir, self.current_category)

    def add_category(self):
        # STRING 62001 新建資料夾
        name = simpledialog.askstring("新建資料夾", "請輸入分類名稱：",
                                      parent=self.root)
        if not name:
            return
        name = name.strip()
        # Windows 保留裝置名與尾隨點在原版 Windows 上建不出資料夾
        # （CON/PRN/AUX/NUL/COM1-9/LPT1-9），先擋下給 STRING 62003
        _reserved = {"CON", "PRN", "AUX", "NUL"} | {
            "%s%d" % (p, i) for p in ("COM", "LPT") for i in range(1, 10)}
        if (not name or name in (ALL_CATEGORY, ROOT_CATEGORY)
                or name.endswith(".")
                or name.split(".")[0].upper() in _reserved
                or any(ch in name for ch in '\\/:*?"<>|')):
            # STRING 62003
            messagebox.showwarning(
                "新建資料夾", "資料夾命名不合法或資料夾命名衝突，請重新命名。",
                parent=self.root)
            return
        folder = os.path.join(self._category_folder(), name)
        try:
            os.makedirs(folder, exist_ok=False)
        except OSError as exc:
            messagebox.showerror("新增分類", "建立失敗：%s" % exc, parent=self.root)
            return
        self.current_category = os.path.relpath(folder, self.script_dir)
        self.refresh()
        self._set_status("已新增分類：%s" % self.current_category)

    def delete_category(self):
        if self.current_category in (ALL_CATEGORY, ROOT_CATEGORY):
            messagebox.showinfo("刪除分類", "請先選取要刪除的分類。",
                                parent=self.root)
            return
        folder = self._category_folder()
        has_content = os.path.isdir(folder) and bool(os.listdir(folder))
        if has_content:
            # STRING 62002
            if not messagebox.askyesno(
                    "刪除分類",
                    "這個資料夾裡面還有腳本，您確定要刪除整個資料夾和"
                    "裡面的腳本嗎？", parent=self.root):
                return
        elif not messagebox.askyesno(
                "刪除分類", "刪除選定的腳本分類，您確定嗎？",
                parent=self.root):
            # STRING 62257
            return
        # 運行中的腳本不刪
        for path in list(self.running):
            if os.path.abspath(path).startswith(
                    os.path.abspath(folder) + os.sep):
                messagebox.showwarning(
                    "刪除分類", "分類內有腳本正在運行，請先停止。",
                    parent=self.root)
                return
        try:
            shutil.rmtree(folder)
        except OSError as exc:
            messagebox.showerror("刪除分類", "失敗：%s" % exc, parent=self.root)
            return
        self.current_category = ROOT_CATEGORY
        self.refresh()
        # 刪除後分類樹無選取（全部腳本無節點）與目前分類不一致：
        # 選回根節點並回報，避免使用者以為刪除沒反應
        try:
            if self.category_tree.exists("cat:root"):
                self.category_tree.selection_set("cat:root")
                self.category_tree.focus("cat:root")
        except tk.TclError:
            pass
        self._update_prop_panel()
        self._set_status("已刪除分類，目前顯示未分類腳本。")

    def _visible_paths(self):
        paths = sorted(self.scripts.keys())
        _base = os.path.normpath(self.script_dir)
        if self.current_category == ROOT_CATEGORY:
            paths = [p for p in paths
                     if os.path.normpath(os.path.dirname(p)) == _base]
        elif self.current_category != ALL_CATEGORY:
            prefix = os.path.join(_base,
                                  self.current_category) + os.sep
            paths = [p for p in paths if p.startswith(prefix)]
        keyword = getattr(self, "_search_text", "").lower()
        if keyword:
            def _match(path):
                qs = self.scripts.get(path)
                desc = (getattr(qs, "description", "") if qs else "") or ""
                return keyword in desc.lower() or \
                    keyword in os.path.basename(path).lower()
            paths = [p for p in paths if _match(p)]
        # Step15：未排序時依路徑序（代碼不寫死範例列序）；
        # 表頭排序後依該欄排序。
        paths.sort()
        if self._sort_column:
            paths.sort(key=lambda p: self._sort_key(p),
                       reverse=self._sort_reverse)
        return paths

    def _sort_key(self, path):
        """表頭排序鍵（影片4約9.2s點「描述」：VB插件測試在首、辦公/獲取/
        顏色在尾，符合 Big5 位元組升序，故描述以 Big5 編碼排序）。"""
        qs = self.scripts.get(path)
        general = (getattr(qs, "general", {}) or {}) if qs else {}
        desc = (getattr(qs, "description", "") if qs else "") or \
            os.path.splitext(os.path.basename(path))[0]

        def _int(key, default=0):
            try:
                return int(float(general.get(key, default) or default))
            except (TypeError, ValueError):
                return default

        if self._sort_column == "enable":
            return (0 if str(general.get("Enable", 1)) in ("0", "False")
                    else 1,)
        if self._sort_column == "begin":
            return (_int("BeginHotkey", 121), _int("BeginHotkeyMod"))
        if self._sort_column == "stop":
            return (_int("StopHotkey", 123), _int("StopHotkeyMod"))
        return (desc.encode("big5", "replace"),)

    def _on_header_click(self, column):
        """表頭點擊（影片4）：有效=全選/全取消當前分類；其餘=排序切換。"""
        if column == "enable":
            self.toggle_category_enable()
            return
        if self._sort_column == column:
            self._sort_reverse = not self._sort_reverse
        else:
            self._sort_column = column
            self._sort_reverse = False
        self._fill_script_list()

    def _update_header_state(self):
        """表頭勾選框反映當前分類是否全勾；排序欄顯示 △/▽（影片4）。"""
        if not getattr(self, "_header_labels", None):
            return
        paths = [p for p in self._visible_paths()
                 if self.scripts.get(p) is not None]
        all_on = bool(paths) and all(
            str((getattr(self.scripts[p], "general", {}) or {})
                .get("Enable", 1)) not in ("0", "False") for p in paths)
        texts = {"enable": "%s 有效" % ("✓" if all_on else "☐"),
                 "begin": "啟動熱鍵", "stop": "中止熱鍵", "desc": "描述"}
        for col, label in self._header_labels.items():
            text = texts[col]
            if col == self._sort_column:
                text += "  %s" % ("▽" if self._sort_reverse else "△")
            label.configure(text=text)

    def toggle_category_enable(self):
        """表頭「有效」全選/全取消（影片4）：只作用當前分類可見腳本，
        不影響其他分類；全勾時再點=全取消，否則全勾。逐支存檔並
        重新註冊熱鍵（取消者熱鍵即失效）。"""
        paths = [p for p in self._visible_paths()
                 if self.scripts.get(p) is not None]
        if not paths:
            return
        all_on = all(
            str((getattr(self.scripts[p], "general", {}) or {})
                .get("Enable", 1)) not in ("0", "False") for p in paths)
        target = 0 if all_on else 1
        count = 0
        for path in paths:
            qs = self.scripts[path]
            general = qs.general if isinstance(
                getattr(qs, "general", None), dict) else {}
            qs.general = general
            is_off = str(general.get("Enable", 1)) in ("0", "False")
            if is_off == (target == 0):
                count += 1
                continue
            general["Enable"] = target
            try:
                self._save_script(qs, path)
                count += 1
            except Exception as exc:
                messagebox.showerror("有效", "保存失敗：%s" % exc,
                                     parent=self.root)
        self._fill_script_list()
        self._register_hotkeys()
        self._set_status("%s分類「%s」全部腳本（%d 個）" % (
            "已取消有效" if target == 0 else "已設為有效",
            self.current_category, count))

    def _fill_script_list(self):
        if not hasattr(self, "script_list"):
            return
        selected = self.selected_path()
        self.script_list.delete(*self.script_list.get_children())
        self._row_paths = {}
        for path in self._visible_paths():
            qs = self.scripts.get(path)
            filename = os.path.basename(path)
            name = os.path.splitext(filename)[0]
            if qs is None:
                values = ("☐", "-", "-", "%s（載入失敗）" % name)
            else:
                general = getattr(qs, "general", {}) or {}
                enable = str(general.get("Enable", 1)) not in ("0", "False")
                desc = getattr(qs, "description", "") or name
                values = (
                    "✓" if enable else "☐",  # 原圖藍勾；☑ 在替代字體下近空白框
                    hotkey_display(*normalize_hotkey(
                        general.get("BeginHotkey", 121),
                        general.get("BeginHotkeyMod", 0))),
                    hotkey_display(*normalize_hotkey(
                        general.get("StopHotkey", 123),
                        general.get("StopHotkeyMod", 0))),
                    desc,
                )
            row_img = self._icon("run") if (qs is not None and path in self.running) else None
            iid = self.script_list.insert("", "end", values=values,
                                          image=row_img or "")
            self._row_paths[iid] = path
            if path == selected:
                self.script_list.selection_set(iid)
        # Step14G：不再強制覆寫狀態列（舊版使跑馬燈恆停在 WIN8 句）
        self._update_header_state()
        self._update_prop_button()
        self._update_prop_panel()

    def _on_script_select(self):
        self._update_prop_button()
        self._update_prop_panel()
        count = len(self.script_list.selection())
        if count > 1 and STRING_MESSAGES.get(62247):
            # STRING 62247 您選擇了%d個項目
            self._set_status(STRING_MESSAGES[62247] % count)

    def selected_path(self):
        if not hasattr(self, "script_list"):
            return None
        sel = self.script_list.selection()
        return self._row_paths.get(sel[0]) if sel else None

    def _require_selected(self):
        path = self.selected_path()
        if not path:
            # DIALOG 553 原文
            messagebox.showinfo(
                "按鍵精靈", "您未選中腳本，請選中一個腳本再重試。",
                parent=self.root)
            return None
        return path

    # ------------------------------------------------------------ 列表操作
    def _on_list_click(self, event):
        iid = self.script_list.identify_row(event.y)
        column = self.script_list.identify_column(event.x)
        if iid and column == "#1":
            path = self._row_paths.get(iid)
            qs = self.scripts.get(path) if path else None
            if qs is not None:
                general = qs.general if isinstance(getattr(qs, "general", None), dict) else {}
                qs.general = general
                enable = str(general.get("Enable", 1)) not in ("0", "False")
                general["Enable"] = 0 if enable else 1
                try:
                    self._save_script(qs, path)
                except Exception as exc:
                    messagebox.showerror("有效", "保存失敗：%s" % exc,
                                         parent=self.root)
                self._fill_script_list()
                self._register_hotkeys()
                if self.script_list.exists(iid):
                    self.script_list.selection_set(iid)

    def _save_script(self, qs, path):
        """保存腳本；.Qe 重新加密封裝，其餘直接 save_q。
        保存前依設置自動備份（DIALOG 238）。"""
        self._auto_backup_file(path)
        if path.lower().endswith(".qe"):
            fd, tmp = tempfile.mkstemp(suffix=".Q")
            os.close(fd)
            try:
                save_q(qs, tmp)
                with open(tmp, "rb") as fh:
                    data = base64.b64encode(fh.read())
                with open(path, "wb") as fh:
                    fh.write(b"QM-PY-ENCRYPTED-1\n" + data)
            finally:
                if os.path.isfile(tmp):
                    os.remove(tmp)
        else:
            save_q(qs, path)

    def _category_choices(self):
        """分類清單（MENU 156 子選單）：未分類＋各分類資料夾。"""
        choices = [(ROOT_CATEGORY, self.script_dir)]
        for rel in self._categories():
            choices.append((rel, os.path.join(self.script_dir, rel)))
        return choices

    @staticmethod
    def _script_menu_states(paths):
        """清單35D MENU 156 啟用狀態（handler 0x467e90
        EnableMenuItem 證據）：選中加密腳本（原版物件 +0x14；
        本版以 .Qe/.qme 副檔名判）停用修改32810/分享32814/
        小精靈32817/簡單遊32885/加密32855；選取數>1 停用分享；
        對比33008 僅恰選2支且皆非加密才啟用。回傳 label->state。"""
        def _enc(p):
            return str(p).lower().endswith((".qe", ".qme"))
        paths = list(paths or [])
        encrypted = bool(paths) and _enc(paths[0])
        states = {}
        if encrypted:
            for label in ("修改腳本", "分享腳本源碼", "製作按鍵小精靈",
                          "製作簡單遊腳本", "製作加密腳本"):
                states[label] = "disabled"
        if len(paths) > 1:
            states["分享腳本源碼"] = "disabled"
        states["對比腳本"] = ("normal" if len(paths) == 2
                              and not any(_enc(p) for p in paths)
                              else "disabled")
        return states

    def _on_list_right_click(self, event):
        # 證據：MENU 156（選中腳本）/ MENU 157（空白處），順序與文字照原版
        iid = self.script_list.identify_row(event.y)
        menu = tk.Menu(self.root, tearoff=0, font=FONT)
        if iid:
            # 已多選（含此列）時保留選取，供「對比腳本」選 2 支右鍵對比
            if iid not in self.script_list.selection():
                self.script_list.selection_set(iid)
            _states = self._script_menu_states(
                [self._row_paths.get(i) for i in
                 self.script_list.selection()])
            def _st(label):
                return _states.get(label, "normal")
            menu.add_command(label="修改腳本", command=self.edit_selected,
                             state=_st("修改腳本"))
            menu.add_command(label="刪除腳本", command=self.delete_selected)
            menu.add_command(label="複製到當前分類",
                             command=self.copy_to_current_category)
            copy_menu = tk.Menu(menu, tearoff=0, font=FONT)
            for label, folder in self._category_choices():
                copy_menu.add_command(
                    label=label,
                    command=lambda f=folder: self.copy_to_category(f))
            menu.add_cascade(label="複製到分類", menu=copy_menu)
            move_menu = tk.Menu(menu, tearoff=0, font=FONT)
            for label, folder in self._category_choices():
                move_menu.add_command(
                    label=label,
                    command=lambda f=folder: self.move_to_category(f))
            menu.add_cascade(label="移動到分類", menu=move_menu)
            menu.add_command(label="查看原始檔案", command=self.view_original_file)
            menu.add_separator()
            menu.add_command(label="導出腳本", command=self.export_script)
            menu.add_command(label="製作按鍵小精靈",
                             command=self.make_package_action,
                             state=_st("製作按鍵小精靈"))
            menu.add_command(label="分享腳本源碼",
                             command=self.share_script_source,
                             state=_st("分享腳本源碼"))
            menu.add_command(label="製作簡單遊腳本",
                             command=self.make_jdyou_script,
                             state=_st("製作簡單遊腳本"))
            menu.add_command(label="製作加密腳本",
                             command=self.export_encrypted,
                             state=_st("製作加密腳本"))
            menu.add_separator()
            menu.add_command(label="運行腳本", command=self.run_selected)
            menu.add_separator()
            menu.add_command(label="對比腳本", command=self.compare_scripts,
                             state=_st("對比腳本"))
            menu.add_separator()
            menu.add_command(label="刷新腳本列表", command=self.refresh)
        else:
            menu.add_command(label="新建腳本", command=self.new_script_action)
            menu.add_command(label="錄製腳本", command=self.open_recorder)
            menu.add_command(label="導入腳本", command=self.import_scripts)
            menu.add_command(label="備份所有腳本",
                             command=self.backup_all_scripts)
            menu.add_separator()
            menu.add_command(label="全部有效",
                             command=lambda: self.set_all_enable(True))
            menu.add_command(label="全部無效",
                             command=lambda: self.set_all_enable(False))
            menu.add_separator()
            menu.add_command(label="刷新腳本列表", command=self.refresh)
        menu.tk_popup(event.x_root, event.y_root)

    # ------------------------------------------------ MENU 156/157 功能
    def copy_to_current_category(self):
        # STRING 33009 複製當前選中的腳本到當前分類
        self.copy_to_category(self._category_folder())

    def copy_to_category(self, folder):
        path = self._require_selected()
        if not path:
            return
        os.makedirs(folder, exist_ok=True)
        stem, ext = os.path.splitext(os.path.basename(path))
        target = self._unique_path(folder, stem, ext)
        try:
            shutil.copyfile(path, target)
        except OSError as exc:
            messagebox.showerror("複製到分類", "失敗：%s" % exc,
                                 parent=self.root)
            return
        self.refresh()
        self._set_status("已複製腳本到：%s" % target)

    def move_to_category(self, folder):
        path = self._require_selected()
        if not path:
            return
        if os.path.abspath(os.path.dirname(path)) == os.path.abspath(folder):
            self._set_status("腳本已在此分類。")
            return
        if path in self.running:
            messagebox.showwarning("移動到分類",
                                   "腳本正在運行，請先停止再移動。",
                                   parent=self.root)
            return
        os.makedirs(folder, exist_ok=True)
        stem, ext = os.path.splitext(os.path.basename(path))
        target = self._unique_path(folder, stem, ext)
        try:
            shutil.move(path, target)
            ini = os.path.splitext(path)[0] + ".ini"
            if os.path.isfile(ini):
                shutil.move(ini, os.path.splitext(target)[0] + ".ini")
        except OSError as exc:
            messagebox.showerror("移動到分類", "失敗：%s" % exc,
                                 parent=self.root)
            return
        self.refresh()
        self._set_status("已移動腳本到：%s" % target)

    def view_original_file(self):
        # STRING 33015：查看原始檔案＝打開腳本所在目錄
        path = self._require_selected()
        if not path:
            return
        folder = os.path.dirname(os.path.abspath(path))
        try:
            if sys.platform == "win32":
                subprocess.Popen(["explorer", "/select,", os.path.abspath(path)])
            elif sys.platform == "darwin":
                subprocess.Popen(["open", folder])
            else:
                subprocess.Popen(["xdg-open", folder])
        except Exception:
            messagebox.showinfo("查看原始檔案", "腳本所在目錄：\n%s" % folder,
                                parent=self.root)

    def export_script(self):
        # STRING 32883：把腳本源碼導出為文件
        path = self._require_selected()
        if not path:
            return
        target = filedialog.asksaveasfilename(
            title="導出腳本", defaultextension=".Q",
            # STRING 62136 腳本檔案(*.Q)|*.Q||
            filetypes=(tk_filetypes(62136) if tk_filetypes else
                       [("腳本檔案(*.Q)", "*.Q")]) +
                      [("所有檔案", "*.*")],
            initialfile=os.path.basename(path), parent=self.root)
        if not target:
            return
        try:
            shutil.copyfile(path, target)
        except OSError:
            messagebox.showerror(
                "導出腳本",
                "#1017：導出腳本出錯！您可以在按鍵精靈目錄下的QMScript"
                "目錄下直接複製Q腳本進行導出。", parent=self.root)
            return
        self._set_status("已導出腳本：%s" % target)
        if messagebox.askyesno(
                "導出腳本",
                "導出腳本成功！腳本的腳本檔案名是%s\n"
                "點擊[確定]會打開導出腳本所在的資料夾。"
                % os.path.basename(target), parent=self.root):
            folder = os.path.dirname(os.path.abspath(target))
            try:
                if sys.platform == "win32":
                    subprocess.Popen(["explorer", "/select,",
                                      os.path.abspath(target)])
                elif sys.platform == "darwin":
                    subprocess.Popen(["open", folder])
                else:
                    subprocess.Popen(["xdg-open", folder])
            except Exception:
                pass

    def _script_source_text(self, path):
        with open(path, "rb") as fh:
            raw = fh.read()
        return decode_text(raw) if decode_text else raw.decode("utf-8", "replace")

    def share_script_source(self):
        # DIALOG 184 分享腳本源碼：原版僅「請稍侯...」（連網頁面），
        # 本復刻版不連網，本地顯示源碼供複製/存檔（降級，見報告）。
        path = self._require_selected()
        if not path:
            return
        try:
            source = self._script_source_text(path)
        except OSError as exc:
            messagebox.showerror("分享腳本源碼", "讀取失敗：%s" % exc,
                                 parent=self.root)
            return
        win = tk.Toplevel(self.root)
        win.title("分享腳本源碼")
        win.configure(bg=COLOR_BG)
        win.geometry("690x610")
        win.minsize(520, 420)  # Step15B
        win.transient(self.root)
        if qm_icons is not None:
            qm_icons.set_window_icon(win, "app")
        # DIALOG 184 id1127「請稍侯...」原文（原版連網頁面提示）；
        # 本機降級明標不連網、以下為本機源碼
        tk.Label(win, font=FONT, bg=COLOR_BG, text=(
            "請稍侯...（原版連網頁面提示；本復刻版不連網，"
            "以下為本機源碼）")).pack(anchor="w", padx=10, pady=(8, 0))
        tk.Label(win, text=os.path.basename(path), font=FONT_BOLD,
                 bg=COLOR_BG).pack(anchor="w", padx=10, pady=(4, 4))
        text = tk.Text(win, font=FONT, wrap="none",
                       bg="white", relief="sunken", borderwidth=1)
        text.insert("1.0", source)
        _share_ys = ttk.Scrollbar(win, orient="vertical", command=text.yview)
        _share_xs = ttk.Scrollbar(win, orient="horizontal", command=text.xview)
        text.configure(yscrollcommand=_share_ys.set,
                       xscrollcommand=_share_xs.set)
        _share_xs.pack(side="bottom", fill="x", padx=10)
        _share_ys.pack(side="right", fill="y", pady=4)
        text.pack(fill="both", expand=True, padx=(10, 0), pady=4)
        bar = tk.Frame(win, bg=COLOR_BG)
        bar.pack(fill="x", padx=10, pady=8)

        def copy_all():
            self.root.clipboard_clear()
            # 文字框可編輯：複製目前內容而非開啟時原文
            self.root.clipboard_append(text.get("1.0", "end-1c"))
            self._set_status("腳本源碼已複製到剪貼板。")

        def save_file():
            target = filedialog.asksaveasfilename(
                title="分享腳本源碼", defaultextension=".Q",
                filetypes=[("按鍵精靈腳本", "*.Q"), ("文字檔", "*.txt")],
                initialfile=os.path.basename(path), parent=win)
            if target:
                try:
                    with open(target, "w", encoding="utf-8") as fh:
                        fh.write(text.get("1.0", "end-1c"))
                    self._set_status("已保存腳本源碼：%s" % target)
                except OSError as exc:
                    messagebox.showerror("分享腳本源碼", "失敗：%s" % exc,
                                         parent=win)

        copy_btn = ttk.Button(bar, text="複製到剪貼板", command=copy_all)
        copy_btn.pack(side="left", padx=4)
        save_btn = ttk.Button(bar, text="保存為檔案", command=save_file)
        save_btn.pack(side="left", padx=4)
        close_btn = ttk.Button(bar, text="關閉", command=win.destroy)
        close_btn.pack(side="right", padx=4)
        center_window(win, self.root)
        _dialog_keys(win, [text, copy_btn, save_btn, close_btn],
                     focus=text, on_escape=win.destroy)
        return win

    def make_jdyou_script(self):
        # 清單15：比照編輯器清單14D第3項接 qm_tools.export_qmn。
        # STRING 62128 證書提示＋62129 成功文字；原版 qmn 為加密
        # 格式（STRING 32885），本封裝自有未加密、與原版不互通。
        path = self._require_selected()
        if not path:
            return
        qs = self.scripts.get(path)
        if qs is None:
            messagebox.showerror(
                "製作簡單遊腳本", "此腳本載入失敗，無法製作。\n%s" % path,
                parent=self.root)
            return
        if export_qmn is None:
            messagebox.showerror("製作簡單遊腳本",
                                 "qm_tools.export_qmn 未載入。",
                                 parent=self.root)
            return
        if not messagebox.askokcancel(
                "製作簡單遊腳本",
                "使用這個功能需要導入簡單游作者的授權證書，是否立刻導入？\n"
                "溫馨提示：證書可在簡單游作者後臺下載。\n\n"
                "本復刻版無證書驗證，將直接產生自有封裝 .qmn"
                "（未加密，與原版簡單遊加密 qmn 不互通）。",
                parent=self.root):
            self._set_status("已取消製作簡單遊腳本。")
            return
        target = filedialog.asksaveasfilename(
            title="製作簡單遊腳本", defaultextension=".qmn",
            filetypes=[("簡單遊腳本", "*.qmn"), ("所有檔案", "*.*")],
            initialdir=os.path.dirname(path),
            initialfile=os.path.splitext(os.path.basename(path))[0]
            + ".qmn", parent=self.root)
        if not target:
            self._set_status("已取消製作簡單遊腳本。")
            return
        try:
            export_qmn(qs, target,
                       attachments=dict(getattr(qs, "attachments", {})
                                        or {}))
        except Exception as exc:
            # STRING 62160 原文＋細節（清單33）
            messagebox.showerror(
                "製作簡單遊腳本",
                "出現問題，加密不成功。\n產生 qmn 失敗：%s" % exc,
                parent=self.root)
            return
        self._set_status("已製作簡單遊腳本：%s" % target)
        # STRING 62129：原版成功後詢問開資料夾並 /select 選取
        # （0x48aa70）；本版封裝未加密，降級說明一併顯示
        if messagebox.askyesno(
                "製作簡單遊腳本",
                "成功生成簡單遊加密腳本(qmn格式)，是否打開腳本所在"
                "資料夾？\n已輸出：%s\n（本復刻版自有封裝，未加密、"
                "與原版不互通）" % target, parent=self.root):
            folder = os.path.dirname(os.path.abspath(target))
            try:
                if sys.platform == "win32":
                    subprocess.Popen(["explorer", "/select,",
                                      os.path.abspath(target)])
                elif sys.platform == "darwin":
                    subprocess.Popen(["open", folder])
                else:
                    subprocess.Popen(["xdg-open", folder])
            except Exception:
                pass

    def compare_scripts(self):
        # STRING 33008 對比當前選中的腳本；whatsnew 8.0 選中 2 個腳本
        # 點滑鼠右鍵即可對比區別（原只能選 1 支再下拉挑另一支）
        path = self._require_selected()
        if not path:
            return
        selected = [self._row_paths[i] for i in self.script_list.selection()
                    if self._row_paths.get(i)]
        others = [p for p in sorted(self.scripts) if p != path]
        if len(selected) >= 2 and selected[1] in others:
            others.remove(selected[1])
            others.insert(0, selected[1])
        if not others:
            messagebox.showinfo("對比腳本", "沒有其他腳本可對比。",
                                parent=self.root)
            return
        win = tk.Toplevel(self.root)
        win.title("對比腳本")
        win.configure(bg="white")
        # Step15B 1100 寬超出 1057 視窗/小螢幕，收斂至螢幕內
        win.geometry("%dx%d" % (min(1100, self.root.winfo_screenwidth() - 40),
                                min(580, self.root.winfo_screenheight() - 60)))
        win.minsize(760, 420)
        win.transient(self.root)
        if qm_icons is not None:
            qm_icons.set_window_icon(win, "app")
        top = tk.Frame(win, bg="white")
        top.pack(fill="x", padx=10, pady=8)
        tk.Label(top, text=os.path.basename(path), font=FONT_BOLD,
                 bg="white").pack(side="left")
        tk.Label(top, text="  對比  ", font=FONT, bg="white").pack(side="left")
        combo = ttk.Combobox(top, state="readonly", font=FONT, width=32,
                             values=[os.path.relpath(p, self.script_dir)
                                     for p in others])
        combo.current(0)
        combo.pack(side="left", padx=4)
        body = tk.Frame(win, bg="white")
        body.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        panes = []
        for side in ("left", "right"):
            frame = tk.Frame(body, bg="white")
            frame.pack(side=side, fill="both", expand=True,
                       padx=(0, 4) if side == "left" else (4, 0))
            txt = tk.Text(frame, font=FONT, wrap="none", bg="white", width=40,
                          relief="sunken", borderwidth=1)
            scroll = ttk.Scrollbar(frame, orient="vertical",
                                   command=txt.yview)
            scroll.pack(side="right", fill="y")  # Step16 捲軸先 pack
            txt.pack(side="left", fill="both", expand=True)
            txt.configure(yscrollcommand=scroll.set)
            txt.tag_configure("diff", background="#ffe1e1")
            txt.tag_configure("same", background="white")
            panes.append(txt)

        def render(*_args):
            other = others[combo.current()]
            try:
                left_lines = self._script_source_text(path).splitlines()
                right_lines = self._script_source_text(other).splitlines()
            except OSError as exc:
                messagebox.showerror("對比腳本", "讀取失敗：%s" % exc,
                                     parent=win)
                return
            matcher = difflib.SequenceMatcher(None, left_lines, right_lines)
            for txt in panes:
                txt.configure(state="normal")
                txt.delete("1.0", "end")
            for tag, i1, i2, j1, j2 in matcher.get_opcodes():
                style = "same" if tag == "equal" else "diff"
                for line in left_lines[i1:i2]:
                    panes[0].insert("end", line + "\n", style)
                for line in right_lines[j1:j2]:
                    panes[1].insert("end", line + "\n", style)
                # 補空行對齊兩側行數
                pad = abs((i2 - i1) - (j2 - j1))
                if pad:
                    panes[0 if (i2 - i1) < (j2 - j1) else 1].insert(
                        "end", "\n" * pad, "diff")
            for txt in panes:
                txt.configure(state="disabled")

        combo.bind("<<ComboboxSelected>>", render)
        render()
        bar = tk.Frame(win, bg="white")
        bar.pack(fill="x", padx=10, pady=(0, 10))
        close_btn = ttk.Button(bar, text="關閉", width=12,
                               command=win.destroy)
        close_btn.pack(side="right")
        center_window(win, self.root)
        _dialog_keys(win, [combo, close_btn], focus=combo,
                     on_escape=win.destroy)
        return win

    def set_all_enable(self, enable):
        # MENU 157 全部有效/全部無效；STRING 32816 無效即按熱鍵也不運行
        count = 0
        failed = []
        for path, qs in list(self.scripts.items()):
            if qs is None:
                continue
            general = qs.general if isinstance(
                getattr(qs, "general", None), dict) else {}
            qs.general = general
            _old = general.get("Enable", 1)
            general["Enable"] = 1 if enable else 0
            try:
                self._save_script(qs, path)
                count += 1
            except Exception as exc:
                general["Enable"] = _old
                failed.append("%s：%s" % (os.path.basename(path), exc))
        self.refresh()
        self._register_hotkeys()  # 清單9：全部有效/無效後熱鍵即時生效/失效
        if failed:
            messagebox.showerror(
                "全部有效" if enable else "全部無效",
                "部分腳本保存失敗（%d 支）：%s"
                % (len(failed), "；".join(failed)), parent=self.root)
        # STRING 61973/61974 原文說明
        self._set_status(
            "把全部腳本設為有效狀態，只有設為有效的腳本才能運行（%d 個）"
            % count if enable else
            "把全部腳本設為無效狀態，被設為無效的腳本即使按下熱鍵也不會"
            "運行（%d 個）" % count)

    def backup_all_scripts(self):
        # MENU 157 備份所有腳本；DIALOG 272 備份腳本
        # （正在備份下面的腳本：/取消本次備份腳本/OK）
        paths = sorted(self.scripts)
        if not paths:
            messagebox.showinfo("備份所有腳本", "目前沒有腳本可備份。",
                                parent=self.root)
            return
        backup_dir = self.settings.get("backup_dir") or app_base_dir()
        target = filedialog.asksaveasfilename(
            title="備份所有腳本", defaultextension=".zip",
            filetypes=[("壓縮檔", "*.zip"), ("所有檔案", "*.*")],
            initialdir=backup_dir,
            initialfile="備份腳本_%s.zip" % time.strftime("%Y%m%d_%H%M%S"),
            parent=self.root)
        if not target:
            return
        win = tk.Toplevel(self.root)
        win.title("備份腳本")
        win.configure(bg=COLOR_BG)
        win.geometry("420x360")
        win.minsize(360, 300)  # Step15B
        win.transient(self.root)
        if qm_icons is not None:
            qm_icons.set_window_icon(win, "app")
        tk.Label(win, text="正在備份下面的腳本：", font=FONT,
                 bg=COLOR_BG).pack(anchor="w", padx=10, pady=(10, 4))
        listbox = tk.Listbox(win, font=FONT_SMALL)
        _bk_scroll = ttk.Scrollbar(win, orient="vertical",
                                   command=listbox.yview)  # Step16 補捲軸
        listbox.configure(yscrollcommand=_bk_scroll.set)
        _bk_scroll.pack(side="right", fill="y", pady=4)
        listbox.pack(fill="both", expand=True, padx=(10, 0), pady=4)
        for path in paths:
            listbox.insert("end", os.path.relpath(path, self.script_dir))
        state = {"cancelled": False, "done": False}
        bar = tk.Frame(win, bg=COLOR_BG)
        bar.pack(fill="x", padx=10, pady=10)
        cancel_btn = ttk.Button(
            bar, text="取消本次備份腳本",
            command=lambda: state.update(cancelled=True))
        cancel_btn.pack(side="left", padx=4)
        ok_btn = ttk.Button(bar, text="OK", state="disabled",
                            command=win.destroy)
        ok_btn.pack(side="right", padx=4)
        center_window(win, self.root)
        # DIALOG 272：備份中 Esc=取消本次備份，完成後 Esc/Enter=OK 關閉
        _dialog_keys(
            win, [listbox, cancel_btn, ok_btn], focus=cancel_btn,
            on_escape=lambda: (win.destroy() if state["done"]
                               else state.update(cancelled=True)),
            on_return=lambda: win.destroy() if state["done"] else None)

        def work():
            done = 0
            try:
                with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as zf:
                    for index, path in enumerate(paths):
                        if state["cancelled"]:
                            break
                        zf.write(path, os.path.relpath(path, self.script_dir))
                        done += 1
                        self.bridge.call_in_main(lambda i=index: (
                            listbox.selection_clear(0, "end"),
                            listbox.selection_set(i), listbox.see(i)))
                if state["cancelled"]:
                    try:
                        os.remove(target)
                    except OSError:
                        pass
                    message = "已取消本次備份腳本。"
                else:
                    message = "備份完成：%d 個腳本 → %s" % (done, target)
            except Exception as exc:
                message = "備份失敗：%s" % exc
            state["done"] = True

            def finish():
                if win.winfo_exists():
                    cancel_btn.configure(state="disabled")
                    ok_btn.configure(state="normal")
                    ok_btn.focus_set()
                self._set_status(message)
            self.bridge.call_in_main(finish)

        thread = threading.Thread(target=work, daemon=True)
        self._bg_threads.append((thread, state))
        thread.start()
        return win

    def open_repeat_dialog(self):
        # DIALOG 136 循環執行：我想讓這些動作/循環N次/循環到按中止鍵為止/
        # 循環一段時間（小時/分鐘/秒直列）/右側直列 確 定、取 消。
        # Step14 修：舊版引用不存在的 _prop_repeat_type/_prop_repeat_num
        # （屬性面板已改 _prop_state dict），點「循環執行」即 AttributeError。
        path = self._prop_path or self.selected_path()
        if not path:
            # DIALOG 553 原文
            messagebox.showinfo(
                "按鍵精靈", "您未選中腳本，請選中一個腳本再重試。",
                parent=self.root)
            return
        state = self._prop_state
        win = tk.Toplevel(self.root)
        win.title("循環執行")
        win.configure(bg=COLOR_BG)
        win.transient(self.root)
        win.resizable(False, False)
        if qm_icons is not None:
            qm_icons.set_window_icon(win, "app")
        body = tk.Frame(win, bg=COLOR_BG)
        body.pack(padx=12, pady=12)
        group = ttk.LabelFrame(body, text="我想讓這些動作")
        group.pack(side="left", fill="both", expand=True)
        mode = tk.StringVar(value=state.get("repeat_type") or "循環")
        row1 = tk.Frame(group, bg=COLOR_BG)
        row1.pack(anchor="w", padx=10, pady=6)
        radio_count = ttk.Radiobutton(row1, variable=mode, value="循環",
                                      text="循環")
        radio_count.pack(side="left")
        num = ttk.Spinbox(row1, from_=1, to=999999, width=8, font=FONT)
        num.insert(0, state.get("repeat_num") or "1"
                   if mode.get() == "循環" else "1")
        num.pack(side="left", padx=4)
        tk.Label(row1, text="次", font=FONT, bg=COLOR_BG).pack(side="left")
        radio_stop = ttk.Radiobutton(
            group, variable=mode, value="循環到按中止鍵為止",
            text="循環到按中止鍵為止")
        radio_stop.pack(anchor="w", padx=10, pady=6)
        radio_time = ttk.Radiobutton(
            group, variable=mode, value="循環一段時間",
            text="循環一段時間")
        radio_time.pack(anchor="w", padx=10, pady=(6, 2))
        total_seconds = 60
        if mode.get() == "循環一段時間":
            try:
                total_seconds = max(1, int(state.get("repeat_num") or 60))
            except (TypeError, ValueError):
                pass
        spins = []
        for value, unit in ((total_seconds // 3600, "小時"),
                            ((total_seconds % 3600) // 60, "分鐘"),
                            (total_seconds % 60, "秒")):
            row = tk.Frame(group, bg=COLOR_BG)
            row.pack(anchor="w", padx=(34, 10), pady=2)
            spin = ttk.Spinbox(row, from_=0, to=9999, width=8, font=FONT)
            spin.insert(0, str(value))
            spin.pack(side="left", padx=(0, 4))
            tk.Label(row, text=unit, font=FONT, bg=COLOR_BG).pack(
                side="left")
            spins.append(spin)

        def confirm():
            if mode.get() == "循環一段時間":
                try:
                    seconds = (int(spins[0].get()) * 3600
                               + int(spins[1].get()) * 60
                               + int(spins[2].get()))
                except (TypeError, ValueError):
                    seconds = 0
                if seconds <= 0:
                    # STRING 112 #1022：循環時間/次數不能為0！
                    messagebox.showwarning(
                        "循環執行", "#1022：循環時間/次數不能為0！",
                        parent=win)
                    return
                state["repeat_num"] = str(seconds)
            elif mode.get() == "循環":
                try:
                    count = int(num.get())
                except (TypeError, ValueError):
                    count = 0
                if count <= 0:
                    messagebox.showwarning(
                        "循環執行", "#1022：循環時間/次數不能為0！",
                        parent=win)
                    return
                state["repeat_num"] = str(count)
            else:
                state["repeat_num"] = ""
            state["repeat_type"] = mode.get()
            self._refresh_prop_labels()
            self._save_prop_panel()
            win.destroy()

        # DIALOG 136 確 定(137,11)/取 消(137,33) 在右側直列
        side = tk.Frame(body, bg=COLOR_BG)
        side.pack(side="left", fill="y", padx=(12, 0))
        ok_btn = ttk.Button(side, text="確 定", width=10, command=confirm)
        ok_btn.pack(pady=(0, 8))
        cancel_btn = ttk.Button(side, text="取 消", width=10,
                                command=win.destroy)
        cancel_btn.pack()
        center_window(win, self.root)
        focus = {"循環": num, "循環一段時間": spins[1]}.get(
            mode.get(), radio_stop)
        _dialog_keys(win, [radio_count, num, radio_stop, radio_time]
                     + spins + [ok_btn, cancel_btn],
                     focus=focus, on_escape=win.destroy,
                     on_return=confirm)
        if focus is num:
            num.select_range(0, "end")
        win.grab_set()
        return win

    def new_script_action(self):
        if new_script is None or save_q is None:
            messagebox.showerror("新建腳本", "qm_script 模組未載入。\n"
                                 + "\n".join(IMPORT_ERRORS), parent=self.root)
            return
        kind = "blank"
        if not self.settings.get("new_script_no_dialog"):
            choice = ask_new_script(self.root)
            if choice is None:
                return
            kind = choice.get("kind", "blank")
            if choice.get("no_show"):
                self.settings["new_script_no_dialog"] = 1
                self._save_settings()
        folder = self._category_folder()
        os.makedirs(folder, exist_ok=True)
        number = 1
        while os.path.exists(os.path.join(folder, "我的腳本%d.Q" % number)):
            number += 1
        # Step11 E 接線：新建對話框（名稱/啟動中止熱鍵/循環方式，DIALOG 136）
        dlg = None
        if kind == "blank" and show_new_script_dialog is not None:
            dlg = show_new_script_dialog(
                self.root, default_name="我的腳本%d" % number)
            if dlg is None:
                return
            name = dlg.get("name", "")
        else:
            name = simpledialog.askstring(
                "新建腳本", "請輸入腳本名稱：",
                initialvalue="我的腳本%d" % number, parent=self.root)
        if not name:
            return
        name = name.strip()
        # 使用者打「xxx.Q」不要變成 xxx.Q.Q；保留裝置名同分類規則
        if name.lower().endswith(".q"):
            name = name[:-2].strip()
        _reserved = {"CON", "PRN", "AUX", "NUL"} | {
            "%s%d" % (p, i) for p in ("COM", "LPT") for i in range(1, 10)}
        if (not name or name.endswith(".")
                or name.split(".")[0].upper() in _reserved
                or any(ch in name for ch in '\\/:*?"<>|')):
            messagebox.showwarning(
                "新建腳本",
                "腳本檔案名已存在或者命名不合法，請重新命名。\r\n"
                "命名不能包含下列任何字元之一：\r\n\\ / : * ? \" < > |",
                parent=self.root)
            return
        path = os.path.join(folder, name + ".Q")
        if os.path.exists(path) and not messagebox.askyesno(
                "新建腳本", "已有同名腳本檔案，是否覆蓋？", parent=self.root):
            return
        code = ("// 在這裡編寫腳本\nDelay 500\nMessageBox \"你好，世界！\"\n"
                if kind == "blank" else
                "// 帶界面的腳本：在編輯器「界面」頁設計設置表單\n"
                "TracePrint \"腳本開始\"\n")
        qs = new_script(name, code)
        if dlg:
            # 對話框熱鍵/循環寫入 .Q（F10=121、F12=123，parse_key 換算）
            for key, field in (("begin_hotkey", "BeginHotkey"),
                               ("stop_hotkey", "StopHotkey")):
                text = str(dlg.get(key, "")).strip()
                if text:
                    # 清單9：'Ctrl+F10' 原 parse_key 失敗被忽略、mod 遺失
                    vk, mod = parse_hotkey_text(text)
                    if vk:
                        qs.general[field] = str(vk)
                        qs.general[field + "Mod"] = str(mod)
            qs.repeat["Type"] = str(dlg.get("repeat_type", 1))
            qs.repeat["Number"] = str(dlg.get("repeat_number", 1))
        if self.settings.get("default_run_once"):
            try:
                qs.general["RunOnce"] = 1
            except Exception:
                pass
        # Step15：新建腳本 Enable 依 new_script 預設；外部範例 .Q
        # 預設不勾選由檔案內 Enable=0 決定，不寫死分類名。
        try:
            save_q(qs, path)
            qs.path = path
        except Exception as exc:
            messagebox.showerror("新建腳本", "建立失敗：%s" % exc, parent=self.root)
            return
        self.show_page("scripts")
        self.refresh()
        editor = self._open_editor(qs)
        if kind == "ui" and editor is not None:
            # 帶界面：開編輯器並切到界面頁（編輯器介面容錯）
            switch = getattr(editor, "_switch_left", None)
            if callable(switch):
                try:
                    switch("ui")
                except Exception:
                    pass

    def import_scripts(self):
        """導入腳本（Step15 chang 要求）：直接跳檔案開啟對話框，
        篩選 *.Q 腳本檔、可多選，選完複製到當前分類並刷新清單。
        原 DIALOG 192 嚮導改名 import_scripts_wizard 保留（文件選單
        「導入腳本（貼上內容）…」），不擋直接選檔路徑。
        回傳實際導入的目標路徑清單（取消選檔回傳 []）。"""
        paths = filedialog.askopenfilenames(
            title="導入腳本",
            filetypes=[("按鍵精靈腳本 (*.Q)", "*.Q *.q"),
                       ("加密腳本 (*.Qe)", "*.Qe *.qe"),
                       ("所有檔案", "*.*")],
            parent=self.root)
        if not paths:
            return []
        return self._import_script_files(list(paths))

    def _import_script_files(self, paths):
        """把選定的 .Q/.Qe 檔複製到當前分類資料夾，刷新並回報。
        同名衝突沿用 DIALOG 192 的終止/重試（換名）/忽略（覆蓋）；
        已在當前分類內的同一檔案略過；非腳本檔略過並計數。"""
        folder = self._category_folder()
        os.makedirs(folder, exist_ok=True)
        imported, skipped, failed = [], [], []
        for _idx, path in enumerate(paths):
            name = os.path.basename(path)
            if not name.lower().endswith((".q", ".qe")):
                skipped.append(name)
                continue
            target = os.path.join(folder, name)
            try:
                if os.path.abspath(path) == os.path.abspath(target):
                    skipped.append(name)
                    continue
            except OSError:
                pass
            if os.path.exists(target):
                choice = self._ask_import_exists(self.root)
                if choice == "abort":
                    # 「終止」=中止整批導入（DIALOG 192/STRING 61927
                    # 語意；舊版只略過該檔繼續下一檔，與按鈕文字不符）
                    # 清單15：終止後未處理檔案一併計入略過，不少報
                    skipped.extend(os.path.basename(p)
                                   for p in paths[_idx:])
                    break
                if choice == "retry":
                    stem, ext = os.path.splitext(name)
                    target = self._unique_path(folder, stem, ext)
            try:
                shutil.copyfile(path, target)
                imported.append(target)
            except OSError as exc:
                failed.append("%s（%s）" % (name, exc))
        if imported:
            self.show_page("scripts")
            self.refresh()
            # 選取第一支導入腳本，讓使用者立刻看到落點
            for iid, row_path in getattr(self, "_row_paths", {}).items():
                if row_path == imported[0]:
                    self.script_list.selection_set(iid)
                    self.script_list.see(iid)
                    break
        category = self.current_category
        message = "已導入 %d 個腳本到「%s」" % (len(imported), category)
        if skipped:
            message += "；略過 %d 個（%s）" % (
                len(skipped), "、".join(skipped[:3]))
        if failed:
            message += "；失敗 %d 個（%s）" % (
                len(failed), "、".join(failed[:3]))
        self._set_status(message + "。")
        if failed:
            messagebox.showerror("導入腳本", message + "。", parent=self.root)
        return imported

    def import_scripts_wizard(self):
        """導入腳本嚮導（DIALOG 192，保留整合）：讀取剪貼板/讀取腳本檔案/
        瀏覽按鍵網/腳本內容/導入檔案名/導入腳本/取消。
        Step15 起主「導入」鈕直接選檔（import_scripts），本嚮導由
        文件選單「導入腳本（貼上內容）…」開啟，不擋路。"""
        win = tk.Toplevel(self.root)
        win.title("導入腳本")
        win.configure(bg=COLOR_BG)
        # Step15B 690 高在 762 螢幕含標題列溢出，收斂並設最小
        win.geometry("%dx%d" % (min(740, self.root.winfo_screenwidth() - 40),
                                min(690, self.root.winfo_screenheight() - 60)))
        win.minsize(620, 520)
        win.transient(self.root)
        if qm_icons is not None:
            qm_icons.set_window_icon(win, "app")
        head = tk.Frame(win, bg=COLOR_BG)
        head.pack(fill="x", padx=10, pady=(10, 4))
        tk.Label(head, text="讀取的腳本內容將顯示在下面，"
                            "您也可以在下面直接貼上腳本內容。",
                 font=FONT, bg=COLOR_BG).pack(side="left")
        help_link = tk.Label(head, text="導入腳本使用說明", font=FONT,
                             bg=COLOR_BG, fg="#0645ad", cursor="hand2")
        help_link.pack(side="right")
        help_link.bind("<Button-1>", lambda _e: self.show_help())
        group = ttk.LabelFrame(win, text="腳 本 內 容")
        group.pack(fill="both", expand=True, padx=10, pady=6)
        text = tk.Text(group, font=FONT, wrap="none", bg="white",
                       relief="sunken", borderwidth=1)
        scroll = ttk.Scrollbar(group, orient="vertical", command=text.yview)
        scroll.pack(side="right", fill="y", padx=(0, 6), pady=6)
        text.pack(side="left", fill="both", expand=True, padx=(6, 0),
                  pady=6)  # Step16 捲軸先 pack
        text.configure(yscrollcommand=scroll.set)
        name_row = tk.Frame(win, bg=COLOR_BG)
        name_row.pack(fill="x", padx=10, pady=4)
        tk.Label(name_row, text="導入檔案名", font=FONT,
                 bg=COLOR_BG).pack(side="left")
        name_var = tk.StringVar(value="導入的腳本")
        name_entry = ttk.Entry(name_row, textvariable=name_var, font=FONT,
                               width=36)
        name_entry.pack(side="left", fill="x", expand=True, padx=6)  # Step15B 伸展
        tk.Label(name_row, text=".Q", font=FONT, bg=COLOR_BG).pack(side="left")
        bar = tk.Frame(win, bg=COLOR_BG)
        bar.pack(fill="x", padx=10, pady=10)

        def read_clipboard():
            try:
                content = self.root.clipboard_get()
            except tk.TclError:
                messagebox.showinfo("導入腳本", "剪貼板沒有文字內容。",
                                    parent=win)
                return
            text.delete("1.0", "end")
            text.insert("1.0", content)

        def read_file():
            path = filedialog.askopenfilename(
                title="讀取腳本檔案",
                filetypes=[("按鍵精靈腳本", "*.Q *.q *.txt"),
                           ("所有檔案", "*.*")],
                parent=win)
            if not path:
                return
            try:
                content = self._script_source_text(path)
            except OSError as exc:
                messagebox.showerror("導入腳本", "讀取失敗：%s" % exc,
                                     parent=win)
                return
            text.delete("1.0", "end")
            text.insert("1.0", content)
            name_var.set(os.path.splitext(os.path.basename(path))[0])

        def do_import():
            content = text.get("1.0", "end").strip("\n")
            if not content.strip():
                messagebox.showinfo("導入腳本", "腳本內容是空的。",
                                    parent=win)
                return
            stem = name_var.get().strip().replace("/", "_").replace("\\", "_")
            if stem.lower().endswith(".q"):   # 清單15：免 xxx.Q.Q
                stem = stem[:-2].strip()
            if not stem:
                messagebox.showinfo("導入腳本", "請輸入導入檔案名。",
                                    parent=win)
                return
            folder = self._category_folder()
            os.makedirs(folder, exist_ok=True)
            target = os.path.join(folder, stem + ".Q")
            if os.path.exists(target):
                # STRING 61927 終止/重試（換名）/忽略（覆蓋）
                choice = self._ask_import_exists(win)
                if choice == "abort":
                    return
                if choice == "retry":
                    target = self._unique_path(folder, stem, ".Q")
            looks_q = "[General]" in content and "[Script]" in content
            if not looks_q:
                # STRING 61929
                if not messagebox.askyesno(
                        "導入腳本",
                        "這裡的內容可能不是合法的按鍵精靈腳本\n"
                        "導入可能會出現問題\n\n您確定要導入嗎？",
                        parent=win):
                    return
            try:
                if looks_q and parse_q_text is not None:
                    qs = parse_q_text(content, target)
                    save_q(qs, target)
                elif new_script is not None and save_q is not None:
                    save_q(new_script(stem, content), target)
                else:
                    raise ValueError("qm_script 模組未載入")
            except Exception as exc:
                messagebox.showerror("導入腳本", "導入失敗：%s" % exc,
                                     parent=win)
                return
            win.destroy()
            self.show_page("scripts")
            self.refresh()
            # STRING 61928
            messagebox.showinfo("導入腳本", "導入腳本檔案成功！",
                                parent=self.root)
            self._set_status("已導入腳本：%s" % target)

        # DIALOG 192 底列視覺序：讀取剪貼板/讀取腳本檔案/瀏覽按鍵網/
        # 導 入 腳 本/取 消（tab 序同視覺序）
        clip_btn = ttk.Button(bar, text="讀取剪貼板",
                              command=read_clipboard)
        clip_btn.pack(side="left", padx=4)
        file_btn = ttk.Button(bar, text="讀取腳本檔案", command=read_file)
        file_btn.pack(side="left", padx=4)
        # 瀏覽按鍵網：DIALOG 193 本機降級對話框（不連線，見 qm_help）
        web_btn = ttk.Button(
            bar, text="瀏覽按鍵網", command=self.show_browse_qmacro)
        web_btn.pack(side="left", padx=4)
        import_btn = ttk.Button(bar, text="導 入 腳 本", command=do_import)
        import_btn.pack(side="right", padx=(4, 92))
        cancel_btn = ttk.Button(bar, text="取 消", command=win.destroy)
        cancel_btn.place(relx=1.0, x=-4, anchor="ne")
        center_window(win, self.root)
        _dialog_keys(win, [text, name_entry, clip_btn, file_btn, web_btn,
                           import_btn, cancel_btn],
                     focus=text, on_escape=win.destroy)
        return win

    def _ask_import_exists(self, parent):
        """STRING 61927：終止/重試（換個檔案名）/忽略（覆蓋）。"""
        win = tk.Toplevel(parent)
        win.title("導入腳本")
        win.configure(bg=COLOR_BG)
        win.transient(parent)
        tk.Label(win, font=FONT, bg=COLOR_BG, justify="left", text=(
            "這個腳本檔案已經存在\n\n"
            "如果您想暫時放棄導入腳本，請選擇“終止”\n\n"
            "如果您想換個檔案名導入，請選擇“重試”\n\n"
            "如果您想覆蓋當前的腳本檔案，請選擇“忽略”")).pack(
                padx=16, pady=14)
        result = {"choice": "abort"}
        bar = tk.Frame(win, bg=COLOR_BG)
        bar.pack(pady=(0, 12))
        buttons = []
        for label, value in (("終止", "abort"), ("重試", "retry"),
                             ("忽略", "overwrite")):
            btn = ttk.Button(
                bar, text=label, width=10,
                command=lambda v=value: (result.update(choice=v),
                                         win.destroy()))
            btn.pack(side="left", padx=6)
            buttons.append(btn)
        center_window(win, parent)
        # 預設焦點「終止」（安全選項）；Esc 同終止
        _dialog_keys(win, buttons, focus=buttons[0],
                     on_escape=win.destroy,
                     on_return=lambda: (result.update(choice="abort"),
                                        win.destroy()))
        win.grab_set()
        parent.wait_window(win)
        return result["choice"]

    @staticmethod
    def _unique_path(folder, stem, ext):
        target = os.path.join(folder, stem + ext)
        n = 2
        while os.path.exists(target):
            target = os.path.join(folder, "%s（%d）%s" % (stem, n, ext))
            n += 1
        return target

    def open_script_action(self):
        path = filedialog.askopenfilename(
            title="打開腳本",
            filetypes=[("按鍵精靈腳本", "*.Q *.q *.Qe *.txt"),
                       ("所有檔案", "*.*")],
            initialdir=self.script_dir, parent=self.root)
        if not path:
            return
        lower = path.lower()
        if lower.endswith(".qe"):
            self._open_qe(path)
            return
        if lower.endswith(".txt"):
            if new_script is None:
                messagebox.showerror("打開腳本", "qm_script 模組未載入。",
                                     parent=self.root)
                return
            try:
                with open(path, "rb") as fh:
                    raw = fh.read()
                code = decode_text(raw) if decode_text else \
                    raw.decode("utf-8", "replace")
            except OSError as exc:
                messagebox.showerror("打開腳本", "讀取失敗：%s" % exc,
                                     parent=self.root)
                return
            stem = os.path.splitext(os.path.basename(path))[0]
            self._open_editor(new_script(stem, code))
            return
        if load_q is None:
            return
        try:
            qs = load_q(path)
        except Exception as exc:
            messagebox.showerror("打開腳本", "載入失敗：%s" % exc, parent=self.root)
            return
        self._open_editor(qs)

    def _open_qe(self, path):
        """開啟加密腳本 .Qe：載入後詢問是否立即運行。"""
        try:
            qs = self._load_qe(path)
        except Exception as exc:
            messagebox.showerror("打開加密腳本", "載入失敗：%s" % exc,
                                 parent=self.root)
            return
        self.scripts[path] = qs
        if messagebox.askyesno(
                "加密腳本",
                "已載入加密腳本「%s」。\n要立即運行嗎？\n"
                "（選「否」只載入不運行；加密腳本不可直接編輯。）"
                % os.path.basename(path), parent=self.root):
            self.run_script(path)
        else:
            self._set_status("已載入加密腳本：%s" % os.path.basename(path))

    def _open_editor(self, qs):
        # 使用自動備份功能（打開、保存腳本時備份）（DIALOG 238）
        path = getattr(qs, "path", None)
        if path:
            self._auto_backup_file(path)
        # Step13 工人L：編輯器多腳本分頁——已有編輯器時在其中開新分頁
        # （同路徑已開啟則切換過去），不另開視窗
        self._editors = [e for e in self._editors if _widget_alive(e)]
        for editor in list(self._editors):
            if hasattr(editor, "open_tab"):
                editor.open_tab(qs)
                try:
                    editor.deiconify()
                    editor.lift()
                    editor.focus_set()
                except Exception:
                    pass
                return editor
        editor = EditorWindow(self.root, qs, self.backend,
                              on_saved=lambda _qs: self.refresh())
        self._editors.append(editor)
        return editor

    def _auto_backup_file(self, path):
        """打開/保存時備份（DIALOG 238）：複製為「%s自動備份.Q」
        （STRING 62231）到備份資料夾或腳本同層。"""
        if not self.settings.get("auto_backup_on_save"):
            return None
        if not path or not os.path.isfile(path) \
                or path.endswith("自動備份.Q"):
            return None
        try:
            folder = self.settings.get("backup_dir") or os.path.dirname(path)
            os.makedirs(folder, exist_ok=True)
            stem = os.path.splitext(os.path.basename(path))[0]
            target = os.path.join(folder, "%s自動備份.Q" % stem)
            if os.path.abspath(target) != os.path.abspath(path):
                shutil.copyfile(path, target)
            return target
        except OSError:
            return None

    def edit_selected(self):
        path = self._require_selected()
        if not path:
            return
        if path.lower().endswith(".qe"):
            if messagebox.askyesno(
                    "加密腳本",
                    "加密腳本不可直接編輯。\n要運行「%s」嗎？"
                    % os.path.basename(path), parent=self.root):
                self.run_script(path)
            return
        qs = self.scripts.get(path)
        if qs is None:
            messagebox.showerror("修改腳本", "此腳本載入失敗，無法編輯。",
                                 parent=self.root)
            return
        self._open_editor(qs)

    def save_selected(self):
        path = self._require_selected()
        if not path or save_q is None:
            return
        qs = self.scripts.get(path)
        if qs is None:
            messagebox.showerror("保存腳本", "此腳本載入失敗，無法保存。",
                                 parent=self.root)
            return
        try:
            self._save_script(qs, path)
            self._set_status("已保存：%s" % path)
            self.refresh()
        except Exception as exc:
            messagebox.showerror("保存腳本", "保存失敗：%s" % exc, parent=self.root)

    def save_all_scripts(self):
        # MENU 348 write：保存腳本/保存所有腳本
        saved = 0
        failed = []
        self._editors = [e for e in self._editors if _widget_alive(e)]
        for editor in list(self._editors):
            # Step13 工人L：任一分頁未保存都要保存所有分頁
            if not getattr(editor, "_modified", False) and not (
                    hasattr(editor, "has_modified_tabs")
                    and editor.has_modified_tabs()):
                continue
            try:
                if hasattr(editor, "save_all_tabs"):
                    if not editor.save_all_tabs():
                        failed.append("保存所有腳本已取消")
                        continue
                elif hasattr(editor, "save"):
                    editor.save()
                saved += 1
            except Exception as exc:
                failed.append(str(exc))
        # 屬性面板有未保存修改時才一併保存（舊版每次保存全部都
        # 重寫屬性，可能覆寫註解且狀態不提）
        prop_saved = False
        if self.selected_path() and getattr(self, "_prop_dirty", False):
            try:
                if self._save_prop_panel():
                    prop_saved = True
                else:
                    failed.append("屬性面板保存失敗")
            except Exception as exc:
                failed.append(str(exc))
        self.refresh()
        if failed:
            messagebox.showerror(
                "保存所有腳本", "部分腳本保存失敗：%s" % "；".join(failed),
                parent=self.root)
        else:
            self._set_status(
                "已保存所有腳本（編輯器 %d 支%s）。"
                % (saved, "＋屬性面板" if prop_saved else ""))

    def save_as_selected(self):
        path = self._require_selected()
        if not path:
            return
        target = filedialog.asksaveasfilename(
            title="另存為", defaultextension=".Q",
            filetypes=[("按鍵精靈腳本", "*.Q"), ("所有檔案", "*.*")],
            initialdir=os.path.dirname(path), parent=self.root)
        if target:
            # STRING 62142：存到腳本目錄外警告（確認續存推定）
            _dir = os.path.abspath(os.path.dirname(target))
            _base = os.path.abspath(self.script_dir)
            if os.path.commonpath([_dir, _base]) != _base:
                if not messagebox.askokcancel(
                        "另存為",
                        "#1024：你所保存的路徑不在按鍵精靈的QMScript"
                        "目錄下，請確認路徑！",
                        parent=self.root):
                    return
            try:
                shutil.copyfile(path, target)
                self.refresh()
                self._set_status("已另存為：%s" % target)
            except OSError as exc:
                messagebox.showerror("另存為", "失敗：%s" % exc, parent=self.root)

    def copy_selected(self):
        path = self._require_selected()
        if not path:
            return
        folder, name = os.path.split(path)
        stem, ext = os.path.splitext(name)
        target = self._unique_path(folder, stem + "（複製）", ext)
        try:
            shutil.copyfile(path, target)
            self.refresh()
            for iid, row_path in getattr(self, "_row_paths", {}).items():
                if row_path == target:
                    self.script_list.selection_set(iid)
                    self.script_list.see(iid)
                    self._on_script_select()
                    break
            self._set_status("已複製腳本：%s" % os.path.basename(target))
        except OSError as exc:
            messagebox.showerror("複製腳本", "失敗：%s" % exc, parent=self.root)

    def delete_selected(self):
        # STRING 118「刪除所有選定的腳本」：列表可多選，舊版只刪第一支
        paths = [self._row_paths[i] for i in self.script_list.selection()
                 if self._row_paths.get(i)]
        if not paths:
            self._require_selected()
            return
        names = "、".join(os.path.basename(p) for p in paths)
        if not messagebox.askyesno(
                "刪除腳本",
                "刪除所有選定的腳本，您確認嗎？\n「%s」" % names,
                parent=self.root):
            return
        failed = []
        for path in paths:
            self.stop_script(path)
            try:
                os.remove(path)
                ini = os.path.splitext(path)[0] + ".ini"
                if os.path.isfile(ini):
                    os.remove(ini)
            except OSError as exc:
                failed.append("%s：%s" % (os.path.basename(path), exc))
        if failed:
            messagebox.showerror("刪除腳本", "失敗：%s" % "；".join(failed),
                                 parent=self.root)
        self.refresh()

    def export_encrypted(self):
        """簡單 base64 封裝輸出 .Qe（非原版加密格式，僅防直接查看）。"""
        path = self._require_selected()
        if not path:
            return
        target = filedialog.asksaveasfilename(
            title="製作加密腳本", defaultextension=".Qe",
            # STRING 62337 加密腳本檔案(*.QME)；本復刻副檔名 .Qe 降級
            filetypes=[("加密腳本檔案(*.QME)", "*.Qe"),
                       ("所有檔案", "*.*")],
            initialfile=os.path.splitext(os.path.basename(path))[0] + ".Qe",
            parent=self.root)
        if not target:
            return
        try:
            if path.lower().endswith(".qe"):
                shutil.copyfile(path, target)
            else:
                with open(path, "rb") as fh:
                    data = base64.b64encode(fh.read())
                with open(target, "wb") as fh:
                    fh.write(b"QM-PY-ENCRYPTED-1\n" + data)
            # STRING 62161 加密已成功完成。（降級格式註明保留）
            messagebox.showinfo(
                "製作加密腳本",
                "加密已成功完成。\n已輸出：%s\n"
                "（此為本復刻版的簡單封裝格式，非原版加密格式，"
                "原版按鍵精靈無法直接開啟；本程式可開啟運行。）" % target,
                parent=self.root)
        except OSError as exc:
            # STRING 62160 出現問題，加密不成功。
            messagebox.showerror(
                "製作加密腳本", "出現問題，加密不成功。\n%s" % exc,
                parent=self.root)

    # ------------------------------------------------------------ UserVar 設置
    def _uservar_ini_path(self, path):
        return os.path.splitext(path)[0] + ".ini"

    def _load_uservar_values(self, path, uservars):
        parser = configparser.ConfigParser()
        values = {}
        ini = self._uservar_ini_path(path)
        if os.path.isfile(ini):
            try:
                parser.read(ini, encoding="utf-8")
                if parser.has_section("UserVar"):
                    for uv in uservars:
                        name = uv.get("name", "")
                        if parser.has_option("UserVar", name):
                            values[name] = convert_uservar_value(
                                parser.get("UserVar", name), uv.get("default", ""))
            except Exception:
                pass
        return values

    def _save_uservar_values(self, path, values):
        parser = configparser.ConfigParser()
        parser["UserVar"] = {k: str(v) for k, v in values.items()}
        try:
            with open(self._uservar_ini_path(path), "w", encoding="utf-8") as fh:
                parser.write(fh)
        except OSError:
            pass

    def setup_selected(self):
        path = self._require_selected()
        if not path:
            return
        qs = self.scripts.get(path)
        if qs is None:
            return
        uservars = parse_uservars_safe(getattr(qs, "script", "") or "")
        if not uservars:
            messagebox.showinfo("腳本設置", "此腳本沒有用戶自定義變量（UserVar）。",
                                parent=self.root)
            return
        values = self._load_uservar_values(path, uservars)
        result = ask_uservars(self.root, uservars, values,
                              title="腳本設置 — %s" % os.path.basename(path))
        if result is not None:
            self._save_uservar_values(path, result)
            self._set_status("已保存腳本設置。")

    # ------------------------------------------------------------ 運行控制
    def run_selected(self):
        path = self._require_selected()
        if path:
            self.run_script(path)

    def _run_once(self, qs):
        general = getattr(qs, "general", {}) or {}
        return str(general.get("RunOnce", 0)) not in ("0", "False", "")

    def run_script(self, path):
        if getattr(self, "_closing", False):
            return   # 整個關閉後不可再啟動（熱鍵/定時/托盤競態）
        if path in self.running:
            qs = self.scripts.get(path)
            if qs is not None and self._run_once(qs):
                self._set_status("禁止重複運行：%s 已在運行中，不重複啟動。"
                                 % os.path.basename(path))
            else:
                self._set_status("腳本已在運行中：%s" % os.path.basename(path))
            return
        qs = self.scripts.get(path)
        if qs is None:
            # 熱鍵觸發時可能尚未掃描到，嘗試即時載入
            if os.path.isfile(path):
                try:
                    qs = self._load_qe(path) if path.lower().endswith(".qe") \
                        else load_q(path)
                    self.scripts[path] = qs
                except Exception:
                    qs = None
            if qs is None:
                messagebox.showerror("運行腳本", "腳本載入失敗，無法運行。",
                                     parent=self.root)
                return
        if QMEngine is None or self.backend is None:
            messagebox.showerror("運行腳本", "引擎或後端模組未載入，無法運行。\n"
                                 + "\n".join(IMPORT_ERRORS), parent=self.root)
            return
        code = getattr(qs, "script", "") or ""
        uservars = parse_uservars_safe(code)
        values = self._load_uservar_values(path, uservars) if uservars else {}
        # 界面設計器表單（step2）：有設計先彈表單，值轉賦值句放腳本開頭
        try:
            import qm_designer
            if qm_designer.has_design(qs):
                form_values = qm_designer.show_setup_form(self.root, qs)
                if form_values is None:
                    self._set_status("已取消運行（界面設置取消）。")
                    return
                code = qm_designer.prepare_run_code(qs, form_values)
                values = {}
                uservars = []
        except Exception:
            pass
        if uservars and not values:
            result = ask_uservars(self.root, uservars, values,
                                  title="腳本設置 — %s" % os.path.basename(path))
            if result is None:
                return
            values = result
            self._save_uservar_values(path, values)
        repeat = getattr(qs, "repeat", {}) or {}
        try:
            rtype = int(repeat.get("Type", 0))
            number = max(1, int(repeat.get("Number", 1)))
        except (TypeError, ValueError):
            rtype, number = 0, 1
        # Step14K E轉交：log 不可與 trace 同傳（TracePrint 兩遍，
        # 同 qm_runner Step14E 修法）
        engine = QMEngine(self.backend, trace=self.bridge.trace,
                          msgbox=self.bridge.msgbox,
                          inputbox=self.bridge.inputbox)
        if hasattr(engine, "show_tip"):
            engine.show_tip = self.bridge.show_tip
        stop_flag = threading.Event()
        info = {"engine": engine, "stop_flag": stop_flag, "paused": False,
                "started": time.time()}
        self.running[path] = info
        attachments = dict(getattr(qs, "attachments", {}) or {})
        base_dir = os.path.dirname(path)
        name = os.path.basename(path)
        self._fill_script_list()
        # 清單15 F10：已啟動但目標沒收到鍵時給自助判斷線索
        self._log_run(name, "提示：KeyPress 送往目前前台視窗；"
                            "若遊戲沒收到，請確認遊戲在前台、腳本開頭"
                            "加 Delay 切換、KeyPress 間隔勿太短，"
                            "遊戲以管理員運行時本程式也需相同權限。")
        self._set_status("正在運行：%s（按鍵送往前台視窗；中止熱鍵 %s，全部中止 %s）" % (
            name,
            hotkey_display(*normalize_hotkey(
                (getattr(qs, "general", {}) or {}).get("StopHotkey", 123),
                (getattr(qs, "general", {}) or {}).get("StopHotkeyMod", 0))),
            hotkey_display(*normalize_hotkey(
                self.settings.get("all_stop_hotkey", 0),
                self.settings.get("all_stop_hotkey_mod", 0)))))
        if self.settings.get("minimize_on_run"):
            self.root.iconify()

        def work():
            count = 0
            started_at = time.time()
            try:
                while not stop_flag.is_set():
                    count += 1
                    engine.run(code, filename=path, attachments=attachments,
                               uservar_values=values, base_dir=base_dir)
                    # Step14K E轉交：EndScript/ExitScript 明確結束
                    # 不依 Repeat 再跑（同 runner；Type=1 無限重發 bug）
                    if getattr(engine, "exit_requested", False):
                        break
                    if rtype == 0 and count >= number:
                        break
                    # 循環一段時間（DIALOG 136；Type=2/Number=秒為推定對映）
                    if rtype == 2 and time.time() - started_at >= number:
                        break
                if self._shield is not None:
                    self._shield.engine_succeeded(path)
                self.bridge.trace("腳本結束：%s（共 %d 次）" % (name, count))
                self.bridge.call_in_main(
                    lambda: self._log_run(name, "結束（共 %d 次）" % count))
            except Exception as exc:
                line = getattr(exc, "line", None)
                self.bridge.trace("【錯誤】%s %s%s" % (
                    name, ("第 %s 行：" % line) if line else "", exc))
                self.bridge.call_in_main(lambda: self._log_run(
                    name, "錯誤%s：%s" % (("第 %s 行" % line) if line else "",
                                          exc)))
                # STRING 62159：腳本錯誤問是否打開編輯器查看
                def _ask_open_editor():
                    if messagebox.askyesno(
                            "運行腳本",
                            "您的腳本存在錯誤，無法正常運行。\n\n"
                            "您需要現在就打開腳本編輯器查看錯誤嗎？",
                            parent=self.root):
                        self._open_editor(qs)
                self.bridge.call_in_main(_ask_open_editor)
                # Step13 神盾：引擎異常自動重啟（用戶主動停止不重啟）
                if self._shield is not None and not stop_flag.is_set():
                    self.bridge.call_in_main(
                        lambda: self._shield.engine_failed(path))
            finally:
                # 清單15E 一致性追加（原版無證據：原版 Beep 只在熱鍵
                # 分派，自然/錯誤結束不發音）：未按停止而自行結束時
                # 補停止音 500Hz，讓使用者聽得到腳本結束；已按停止
                # 者 stop_script 已發音，不重複。循環每輪不發音。
                if not stop_flag.is_set() and not info.get("stop_beeped"):
                    info["stop_beeped"] = True
                    self.bridge.call_in_main(
                        lambda: self._sound_tip("stop"))
                self.running.pop(path, None)
                self.bridge.call_in_main(self._fill_script_list)

        thread = threading.Thread(target=work, daemon=True)
        info["thread"] = thread
        self._log_run(name, "開始運行")
        self._sound_tip("begin")   # 原版啟動音 Beep(1000,100)
        thread.start()

    def pause_selected(self):
        path = self.selected_path()
        if not path:
            self._set_status("您未選中腳本，請選中一個腳本再重試。")
            return
        self.toggle_pause(path)

    def continue_selected(self):
        path = self.selected_path()
        info = self.running.get(path) if path else None
        if info and info["paused"]:
            self.toggle_pause(path)
        elif info:
            self._set_status("腳本正在運行中，無需繼續。")
        else:
            self._set_status("腳本未在運行。")

    def toggle_pause(self, path):
        info = self.running.get(path)
        if not info:
            self._set_status("腳本未在運行。")
            return
        try:
            if info["paused"]:
                info["engine"].resume()
                info["paused"] = False
                # 原版暫停熱鍵為切換式，暫停/繼續同音 Beep(300,100)
                # （推定：分派種類1 單一呼叫點）
                self._sound_tip("pause")
                self._set_status("繼續運行：%s" % os.path.basename(path))
            else:
                info["engine"].pause()
                info["paused"] = True
                self._sound_tip("pause")   # 原版暫停音 Beep(300,100)
                self._set_status("已暫停：%s" % os.path.basename(path))
        except Exception as exc:
            self._set_status("暫停/繼續失敗：%s" % exc)

    def stop_selected(self):
        # 只停選中腳本；全部停止有獨立選單/熱鍵（舊版選中未運行
        # 腳本按停止會把其他運行中腳本全停，語意過寬，推定修正）
        path = self.selected_path()
        if not path:
            self._set_status("您未選中腳本，請選中一個腳本再重試。")
        elif path in self.running:
            self.stop_script(path)
        else:
            self._set_status("選中的腳本未在運行：%s"
                             % os.path.basename(path))

    def stop_script(self, path, _beep=True):
        info = self.running.get(path)
        if not info:
            return
        info["stop_flag"].set()
        info["stop_beeped"] = True
        try:
            if info["paused"]:
                info["engine"].resume()
                info["paused"] = False
            info["engine"].stop()
        except Exception:
            pass
        self._log_run(os.path.basename(path), "停止")
        if _beep:
            self._sound_tip("stop")   # 原版停止音 Beep(500,100)
        self._set_status("已送出停止指令：%s" % os.path.basename(path))

    def stop_all(self, from_hotkey=False):
        paths = list(self.running.keys())
        for path in paths:
            self.stop_script(path, _beep=False)
        # 原版全局中止（EndHotkey）只發一聲 Beep(700,100)，不逐支
        # 發停止音；熱鍵觸發時即使無運行中腳本也發音（原版分派
        # 行為），選單觸發則有腳本才發（一致性追加）。
        if paths or from_hotkey:
            self._sound_tip("end_all")
        if paths:
            self._set_status("已送出全部停止指令（%d 個腳本）。" % len(paths))
        else:
            self._set_status("目前沒有運行中的腳本。")

    # ------------------------------------------------------------ 任務管理器
    def open_task_manager(self):
        if self._task_win is not None and self._task_win.winfo_exists():
            self._task_win.lift()
            return
        win = tk.Toplevel(self.root)
        self._task_win = win
        win.title("腳本工作管理員")
        win.configure(bg="white")
        win.geometry("640x340")
        win.minsize(520, 300)  # Step15B
        win.transient(self.root)
        columns = ("name", "state", "started", "elapsed")
        tree = ttk.Treeview(win, columns=columns, show="headings", height=6,
                            selectmode="browse", style="Scripts.Treeview")
        for col, text, width in (("name", "腳本", 240), ("state", "狀態", 90),
                                 ("started", "啟動時間", 130),
                                 ("elapsed", "已運行", 90)):
            tree.heading(col, text=text)
            tree.column(col, width=width, anchor="center" if col != "name" else "w")
        _task_scroll = ttk.Scrollbar(win, orient="vertical",
                                     command=tree.yview)  # Step16 補捲軸
        tree.configure(yscrollcommand=_task_scroll.set)
        _task_scroll.pack(side="right", fill="y", pady=8)
        tree.pack(fill="both", expand=True, padx=(8, 0), pady=8)
        row_paths = {}

        def selected():
            sel = tree.selection()
            return row_paths.get(sel[0]) if sel else None

        refresh_after = [None]

        def refresh_tasks():
            if not win.winfo_exists():
                return
            # 手動按「刷新」先取消待執行排程，避免每次點擊多一條
            # 800ms 迴圈累積（實測點 3 次 after 數 4→7）
            if refresh_after[0] is not None:
                try:
                    win.after_cancel(refresh_after[0])
                except tk.TclError:
                    pass
                refresh_after[0] = None
            keep = selected()
            tree.delete(*tree.get_children())
            row_paths.clear()
            for path, info in list(self.running.items()):
                started = info.get("started", time.time())
                elapsed = int(time.time() - started)
                iid = tree.insert("", "end", values=(
                    os.path.basename(path),
                    "暫停" if info["paused"] else "運行中",  # STRING 62267/62265
                    time.strftime("%H:%M:%S", time.localtime(started)),
                    "%d:%02d" % (elapsed // 60, elapsed % 60)))
                row_paths[iid] = path
                if path == keep:
                    tree.selection_set(iid)
            for entry in list(self.schedules):
                iid = tree.insert("", "end", values=(
                    os.path.basename(entry["path"]), "待定時",
                    time.strftime("%m-%d %H:%M",
                                  time.localtime(entry["when"])),
                    entry["desc"]))
                row_paths[iid] = entry
                if entry is keep:
                    tree.selection_set(iid)
            if not self.running and not self.schedules:
                tree.insert("", "end", values=("（目前沒有運行中的腳本）",
                                               "", "", ""))
            refresh_after[0] = win.after(800, refresh_tasks)

        bar = tk.Frame(win, bg="white")
        bar.pack(fill="x", padx=8, pady=(0, 8))
        # STRING 62293/62281/62283/62256 原文；運行選中的腳本舊版未接線
        buttons = []
        def _run_selected():
            sel = selected()
            if not isinstance(sel, str):
                self._set_status("請先選取運行中/待定時以外的腳本列。")
            elif sel in self.running:
                self._set_status("腳本已在運行：%s" % os.path.basename(sel))
            else:
                self.run_script(sel)

        def _stop_selected():
            sel = selected()
            if isinstance(sel, str):
                self.stop_script(sel)
            else:
                self._set_status("請先選取運行中的腳本列再停止。")

        def _cancel_selected():
            sel = selected()
            if isinstance(sel, dict):
                self.cancel_schedule(sel)
            else:
                self._set_status("請先選取待定時的列再取消定時。")

        for text, func in (
                ("運行選中的腳本", _run_selected),
                ("暫停選中的腳本",
                 lambda: self._task_pause(selected(), True)),
                ("繼續", lambda: self._task_pause(selected(), False)),
                ("停止選中的腳本", _stop_selected),
                ("取消定時", _cancel_selected),
                ("全部停止", self.stop_all),
                ("刷新", refresh_tasks),
                ("關閉", win.destroy)):
            btn = tk.Button(bar, text=text, command=func, font=FONT,
                            bg="white", relief="groove", bd=1,
                            cursor="hand2")
            btn.pack(side="left", padx=3)
            buttons.append(btn)
        center_window(win, self.root)
        _dialog_keys(win, [tree] + buttons, focus=tree,
                     on_escape=win.destroy)
        refresh_tasks()

    def _task_pause(self, path, pause):
        info = self.running.get(path) if isinstance(path, str) else None
        if info and info["paused"] != pause:
            self.toggle_pause(path)
        elif info:
            self._set_status("腳本已%s：%s"
                             % ("暫停" if pause else "在運行中",
                                os.path.basename(path)))
        else:
            self._set_status("請先選取運行中的腳本列。")

    # ------------------------------------------------------------ 全域熱鍵
    def _suspend_hotkeys(self, suspend):
        """熱鍵擷取期間暫停/恢復全域熱鍵（HotkeyCapture 回呼）。"""
        if suspend:
            if self.hotkeys is not None:
                try:
                    self.hotkeys.unregister_all()
                    self.hotkeys.stop()
                except Exception:
                    pass
                self.hotkeys = None
            self._hotkey_actions = {}
        elif not getattr(self, "_closing", False):
            self._register_hotkeys()

    def _register_hotkeys(self):
        if self.hotkeys is not None:
            try:
                self.hotkeys.unregister_all()
                self.hotkeys.stop()
            except Exception:
                pass
            self.hotkeys = None
        self._hotkey_actions = {}
        if HotkeyModeListener is None and HotkeyListener is None:
            return
        try:
            # 熱鍵模式（DIALOG 238 五式）：普通=輪詢不佔用、增強=RegisterHotKey
            # 佔用、軟體=低階 hook；硬體/共用無等同實作降級增強（見 qm_tools）
            try:
                mode = max(0, min(4, int(
                    self.settings.get("hotkey_mode", 0) or 0)))
            except (TypeError, ValueError):
                mode = 0
            if HotkeyModeListener is not None:
                listener = HotkeyModeListener(
                    self._on_hotkey, mode,
                    on_error=self._on_hotkey_error)
            else:
                listener = HotkeyListener(
                    self._on_hotkey, on_error=self._on_hotkey_error)
            next_id = 1

            def _add(action, path, vk, mod):
                nonlocal next_id
                vk, mod = normalize_hotkey(vk, mod)
                if not vk:
                    return
                listener.register(next_id, vk, mod)
                self._hotkey_actions[next_id] = (action, path)
                next_id += 1

            for path, qs in self.scripts.items():
                if qs is None:
                    continue
                general = getattr(qs, "general", {}) or {}
                # 清單9：Enable 變體（''/false/FALSE/0/False）皆無效，
                # 原只認 '0'/'False'，Enable=false 仍註冊熱鍵
                if str(general.get("Enable", 1)).strip().lower() in (
                        "0", "", "false", "no", "off"):
                    continue
                # 同腳本啟動/暫停/中止同鍵：只註冊優先序最高者
                # （中止>暫停>啟動，清單9；免按一次又啟動又中止）
                seen = {}
                for action, key, mod_key in (
                        ("begin", "BeginHotkey", "BeginHotkeyMod"),
                        ("pause", "PauseHotkey", "PauseHotkeyMod"),
                        ("stop", "StopHotkey", "StopHotkeyMod")):
                    vk, mod = normalize_hotkey(general.get(key, 0),
                                               general.get(mod_key, 0))
                    if vk:
                        seen[(vk, mod)] = action  # 後者（優先序高）勝
                for (vk, mod), action in seen.items():
                    _add(action, path, vk, mod)
            # 全局熱鍵五功能（STRING 62013）：中止全部（EndHotkey，
            # qmacro.ini [General]）/全部有效/全部無效；單步/步過
            # 為編輯器調試熱鍵（DIALOG 182），不在主視窗註冊，
            # 設定值存 [SysHokey] 供編輯器讀取。
            _add("stop_all", None, self.settings.get("stop_hotkey", 123),
                 self.settings.get("stop_hotkey_mod", 0))
            _add("enable_all", None,
                 self.settings.get("enable_all_hotkey", 0),
                 self.settings.get("enable_all_hotkey_mod", 0))
            _add("disable_all", None,
                 self.settings.get("disable_all_hotkey", 0),
                 self.settings.get("disable_all_hotkey_mod", 0))
            # 全部中止熱鍵（屬性面板 STRING 61993；未設定不註冊）
            _add("stop_all", None,
                 self.settings.get("all_stop_hotkey", 0),
                 self.settings.get("all_stop_hotkey_mod", 0))
            listener.start()
            self.hotkeys = listener
            # 清單15 F10：多支有效腳本同啟動熱鍵會同時啟動，
            # 註冊後明示提醒（不擅自停用任何一支）
            _begin_seen = {}
            for _aid, (_act, _p) in self._hotkey_actions.items():
                if _act != "begin" or not _p:
                    continue
                _g = getattr(self.scripts.get(_p), "general", {}) or {}
                _hk = normalize_hotkey(_g.get("BeginHotkey", 121),
                                       _g.get("BeginHotkeyMod", 0))
                _begin_seen.setdefault(_hk, []).append(
                    os.path.basename(_p))
            _dups = ["%s：%s" % (hotkey_display(*hk), "、".join(names))
                     for hk, names in _begin_seen.items()
                     if len(names) > 1]
            if _dups:
                self._set_status(
                    "提醒：多支有效腳本共用啟動熱鍵，按下會同時啟動（%s）；"
                    "如只要一支，請取消其他腳本的「有效」。"
                    % "；".join(_dups))
            if getattr(listener, "degraded", False):
                self._set_status(
                    "熱鍵模式「%s」需驅動/原版實作方式無證據，"
                    "已降級為增強模式。" % HOTKEY_MODES[mode])
        except Exception as exc:
            self._set_status("全域熱鍵註冊失敗（仍可用視窗按鈕）：%s" % exc)
            self.hotkeys = None
    def _on_hotkey(self, hotkey_id):
        # 在監聽執行緒被呼叫，只入列；實際處理在主執行緒 _poll_hotkeys
        self._hotkey_queue.put(hotkey_id)

    def _on_hotkey_error(self, hotkey_id, vk, mod, err):
        # 清單19：註冊衝突入列（可能在監聽執行緒），主執行緒提示
        self._hotkey_error_queue.put((vk, mod, err))

    def _poll_hotkeys(self):
        try:
            while True:
                self._handle_hotkey(self._hotkey_queue.get_nowait())
        except queue.Empty:
            pass
        except Exception:
            pass
        try:
            while True:
                vk, mod, err = self._hotkey_error_queue.get_nowait()
                self._set_status(
                    "提醒：熱鍵 %s 註冊失敗（錯誤碼 %s，可能已被其他"
                    "腳本或程式佔用，該熱鍵不會觸發；請改用其他鍵或"
                    "取消其他腳本的「有效」）。"
                    % (hotkey_display(vk, mod), err))
        except queue.Empty:
            pass
        except Exception:
            pass
        if not getattr(self, "_closing", False):
            try:
                self._hotkey_poll_id = self.root.after(
                    50, self._poll_hotkeys)
            except tk.TclError:
                pass

    def _on_f10_key(self, event=None):
        """主視窗聚焦時按 F10（原版預設啟動熱鍵 BeginHotkey=121）。

        證據：範例 .Q BeginHotkey=121、DIALOG 182「啟動[F10]」；
        Enable=0（未勾選「有效」）者 _register_hotkeys 不註冊、熱鍵
        失效。出廠範例全 Enable=0（chang 要求防誤啟動），故無有效
        腳本時 F10 原本完全沒反應、使用者無從得知原因。此處攔截
        Windows 選單鍵並給狀態提示（不擅自啟動未勾選腳本）；
        有有效 F10 腳本時由全域監聽啟動，非 Windows/監聽不可用時
        改由本處理直接啟動，避免聚焦時仍沒反應。
        """
        state = getattr(event, "state", 0) or 0
        if state & 0x0001 or state & 0x0004 or state & 0x0008 \
                or state & 0x20000:      # Shift/Ctrl/Alt 組合不處理
            return None
        try:
            if self.root.grab_current() is not None:
                return None              # 模態對話框/熱鍵擷取中
        except tk.TclError:
            pass
        enabled, disabled = [], []
        for path, qs in self.scripts.items():
            if qs is None:
                continue
            general = getattr(qs, "general", {}) or {}
            try:
                vk = int(general.get("BeginHotkey", 121) or 0)
                mod = int(general.get("BeginHotkeyMod", 0) or 0)
            except (TypeError, ValueError):
                continue
            if vk != 121 or mod != 0:
                continue
            if str(general.get("Enable", 1)) in ("0", "False"):
                disabled.append(path)
            else:
                enabled.append(path)
        if enabled:
            listener = self.hotkeys
            if listener is None or not getattr(listener, "is_windows",
                                               False):
                for path in enabled:
                    if path in self.running:
                        qs = self.scripts.get(path)
                        if qs is not None and self._run_once(qs):
                            self._set_status(
                                "禁止重複運行：%s 已在運行中，不重複啟動。"
                                % os.path.basename(path))
                        else:
                            self.stop_script(path)
                    else:
                        self.run_script(path)
            return "break"
        selected = self.selected_path()
        if selected in disabled:
            self._set_status(
                "「%s」尚未勾選「有效」，按 F10 不會啟動；"
                "請先勾選有效欄再按 F10。"
                % os.path.splitext(os.path.basename(selected))[0])
        elif disabled:
            self._set_status(
                "目前沒有勾選「有效」的腳本，按 F10 不會啟動；"
                "請先勾選要啟動腳本的有效欄再按 F10。")
        else:
            self._set_status(
                "目前沒有啟動熱鍵為 F10 的有效腳本；"
                "可在腳本屬性設定啟動熱鍵並勾選「有效」。")
        return "break"

    def _handle_hotkey(self, hotkey_id):
        if HotkeyCapture is not None and HotkeyCapture._active is not None:
            return      # 熱鍵擷取中：不觸發原動作（避免設定時誤啟動）
        action, path = self._hotkey_actions.get(hotkey_id, (None, None))
        if action == "begin" and path:
            if path in self.running:
                qs = self.scripts.get(path)
                if qs is not None and self._run_once(qs):
                    # 禁止重複運行：運行中再按啟動熱鍵不重複啟動、也不停止
                    _paused = bool((self.running.get(path) or {})
                                   .get("paused"))
                    self._set_status(
                        "禁止重複運行：%s 已在%s，不重複啟動；"
                        "請先按中止熱鍵停止%s。"
                        % (os.path.basename(path),
                           "暫停中" if _paused else "運行中",
                           "，或按暫停/繼續熱鍵繼續" if _paused else ""))
                else:
                    self.stop_script(path)
            else:
                self.run_script(path)
        elif action == "pause" and path:
            self.toggle_pause(path)
        elif action == "stop" and path:
            self.stop_script(path)
        elif action == "stop_all":
            self.stop_all(from_hotkey=True)
        elif action == "enable_all":
            self.set_all_enable(True)   # STRING 62013 全部腳本有效
        elif action == "disable_all":
            self.set_all_enable(False)  # STRING 62013 全部腳本無效

    # ------------------------------------------------------------ 工具/設置/幫助
    def open_picker(self):
        # 追蹤視窗參照，整個關閉時才能停抓抓跟隨（Step13；原先丟棄參照）
        # 單例（推定）：多開抓抓會互搶 bind_all Ctrl+Alt+1..0，
        # 關一個解除另一個綁定；已開就置前
        self._tool_windows = [w for w in self._tool_windows
                              if _widget_alive(w)]
        for win in self._tool_windows:
            if isinstance(win, PickerWindow):
                win.deiconify(); win.lift(); win.focus_set()
                return win
        win = PickerWindow(self.root, self.backend)
        self._tool_windows.append(win)
        return win

    def open_recorder(self):
        def on_done(code):
            if new_script is None:
                messagebox.showerror("錄製腳本", "qm_script 模組未載入。",
                                     parent=self.root)
                return
            qs = new_script("錄製的腳本", code)
            self._open_editor(qs)
        # 追蹤視窗參照，整個關閉時才能停錄製 hook（Step13）
        # 單例（推定）：多開錄製視窗 hook/ScrollLock 互相干擾
        self._tool_windows = [w for w in self._tool_windows
                              if _widget_alive(w)]
        for win in self._tool_windows:
            if isinstance(win, RecorderWindow):
                win.deiconify(); win.lift(); win.focus_set()
                return win
        win = RecorderWindow(self.root, self.backend, on_done=on_done)
        self._tool_windows.append(win)
        return win

    def make_package_action(self):
        path = self._require_selected()
        if not path:
            return
        stem = os.path.splitext(os.path.basename(path))[0]
        choice = None
        if show_elf_maker is not None:
            # Step11 E 接線：製作小精靈對話框（DIALOG 351/352/353）
            elf = show_elf_maker(
                self.root, script_names=[path],  # 清單57：存完整路徑，勿只傳檔名
                config={"name": stem})
            if elf is None:
                return
            # 清單9：製作對話框已回 stop_hotkey/mod（含滑鼠熱鍵），
            # 原只解析文字最後一段，Ctrl/Alt/Shift 與滑鼠碼全遺失
            stop_vk, stop_mod = normalize_hotkey(
                elf.get("stop_hotkey"), elf.get("stop_hotkey_mod"))
            if not stop_vk:
                stop_vk, stop_mod = parse_hotkey_text(
                    elf.get("stop_hotkey_text", "F12"))
            if not stop_vk:
                stop_vk, stop_mod = 123, 0
            _exe = elf.get("build_mode", "exe") != "zip"
            _ext = ".exe" if _exe else ".zip"
            out_zip = filedialog.asksaveasfilename(
                parent=self.root, title="請選擇您要生成的小精靈的路徑",
                initialdir=app_base_dir(),
                initialfile=stem + "_小精靈" + _ext,
                defaultextension=_ext,
                filetypes=[("執行檔", "*.exe")] if _exe
                else [("zip 壓縮檔", "*.zip")])
            if not out_zip:
                return
            choice = {"out_zip": out_zip,
                      "name": elf.get("name") or stem,
                      "description": elf.get("description", ""),
                      "include_ui": elf.get("include_ui", 1),
                      "auto_run_seconds": elf.get("auto_run_seconds", 0),
                      "stop_hotkey": stop_vk, "stop_hotkey_mod": stop_mod,
                      "elf": elf}
        else:
            choice = ask_package(
                self.root, default_name=stem,
                default_out=os.path.join(app_base_dir(), stem + "_小精靈.exe"))
        if choice is None:
            return
        try:
            elf = choice.get("elf") or {}
            result = build_elf_package(
                elf.get("scripts") or [path], choice["out_zip"],
                name=choice["name"],
                build_mode=elf.get("build_mode", "exe"),
                description_text=choice["description"],
                include_ui=choice["include_ui"],
                auto_run_seconds=elf.get("auto_run_seconds_raw",
                                         choice.get("auto_run_seconds", 0)),
                auto_run_enabled=elf.get("auto_run_enabled", True),
                selected_index=elf.get("selected_index", 0),
                history_version=elf.get("history_version"),
                history_versions=elf.get("history_versions"),
                icon_file=elf.get("icon_file"),
                tray_icon_file=elf.get("tray_icon_file"),
                background_image=elf.get("background_image"),
                elf_type=elf.get("elf_type"),
                # 清單44：ask_package 扁平欄位（support_trial/
                # trial_time/show_message_page/ad_banner 等）原被
                # 丟棄；與 show_elf_maker 的 extra_settings 合併傳入
                extra_settings=dict(
                    elf.get("extra_settings") or {},
                    **{k: choice[k] for k in (
                        "support_trial", "trial_time", "member_no_ads",
                        "show_message_page", "ad_banner", "elf_category",
                        "scheme_name", "elf_number", "script_tab")
                       if k in choice},
                    shield_ask=elf.get("shield_ask", 1),
                    shield_default=elf.get("shield_default", 0)),
                stop_hotkey=choice.get("stop_hotkey", 123),
                stop_hotkey_mod=choice.get("stop_hotkey_mod", 0))
            # STRING 62038 恭喜您，小精靈製作成功！…是否打開資料夾
            _out = result.get("path") or choice["out_zip"]
            if messagebox.askyesno(
                    "製作按鍵小精靈",
                    "恭喜您，小精靈製作成功！\n%s\n%s\n"
                    "是否打開生成小精靈所在的資料夾？"
                    % (_out, result.get("message", "")),
                    parent=self.root):
                folder = os.path.dirname(os.path.abspath(_out))
                try:
                    if sys.platform == "win32":
                        subprocess.Popen(
                            ["explorer", "/select,",
                             os.path.abspath(_out)])
                    elif sys.platform == "darwin":
                        subprocess.Popen(["open", folder])
                    else:
                        subprocess.Popen(["xdg-open", folder])
                except Exception:
                    pass
        except Exception as exc:
            messagebox.showerror("製作按鍵小精靈", "打包失敗：%s" % exc,
                                 parent=self.root)

    # ------------------------------------------------------------ 自訂工具
    # 證據：STRING 62089 工具清單格式 Name/Path、62090 添加工具/刪除工具；
    # Step14K D20 改讀寫 qmacro.ini [ExternalProgramToolbar]
    # （舊 qmacro_py.ini [Tools] 已遷移至 [QM9PythonTools]；
    # 清單25：一開始空白、不預填四工具、不寫紀錄）
    def _legacy_custom_tools(self):
        tools = []
        try:
            data = load_qmacro_ini(_qmacro_path()) \
                if load_qmacro_ini else {}
            items = {}
            for sec, sec_items in data.items():
                if sec.lower() == QMACRO_CUSTOM_TOOLS_SECTION.lower():
                    items = {k.lower(): v for k, v in sec_items.items()}
            index = 0
            while "name%d" % index in items:
                tools.append((items["name%d" % index],
                              items.get("path%d" % index, "")))
                index += 1
        except Exception:
            pass
        return tools

    def _load_custom_tools(self):
        """全部外部工具 [(名稱, 已展開路徑)]：qmacro.ini 有
        [ExternalProgramToolbar] 照其序；清單25 無檔/無區段回空
        （一開始空白）＋舊自訂遷移紀錄。"""
        windir = os.environ.get("WINDIR") or os.environ.get("SystemRoot", "")
        system_dir = os.path.join(windir, "System32") if windir else ""
        data = {}
        if load_qmacro_ini is not None and os.path.isfile(_qmacro_path()):
            data = load_qmacro_ini(_qmacro_path())
        if qmacro_external_tools is not None:
            tools = qmacro_external_tools(
                data, exe_dir=app_base_dir(), windows_dir=windir,
                system_dir=system_dir)
        else:
            tools = []   # 清單25：一開始空白，不預填
        if not any(sec.lower() == "externalprogramtoolbar"
                   for sec in data):
            tools = tools + self._legacy_custom_tools()
        return tools

    def _save_custom_tools(self, tools):
        """寫回 qmacro.ini [ExternalProgramToolbar] Name{i}/Path{i}
        （清掉多餘舊序號、保留其他原版區段）。"""
        if save_qmacro_ini is None:
            return
        data = {}
        if load_qmacro_ini is not None and os.path.isfile(_qmacro_path()):
            data = load_qmacro_ini(_qmacro_path())
        for _sec in list(data):
            if _sec.lower() == QMACRO_CUSTOM_TOOLS_SECTION.lower():
                del data[_sec]   # 已併入 ExternalProgramToolbar
        for _sec in list(data):
            if _sec.lower() == "externalprogramtoolbar":
                del data[_sec]
        if tools:   # 清單25：空白不紀錄，刪光即移除區段
            data["ExternalProgramToolbar"] = {}
            for index, (name, path) in enumerate(tools):
                data["ExternalProgramToolbar"]["Name%d" % index] = name
                data["ExternalProgramToolbar"]["Path%d" % index] = path
        try:
            save_qmacro_ini(_qmacro_path(), data, include_defaults=False)
            self._qmacro_data = data
        except Exception:
            pass

    def _open_external_tool(self, name, path):
        # 腳本對比：TortoiseMerge 不存在走內建對比（降級明說）
        if "tortoisemerge" in os.path.basename(path or "").lower() \
                and not os.path.isfile(path):
            self._set_status("TortoiseMerge 不存在，改用內建腳本對比。")
            return self.compare_scripts()
        return self._open_external(path)

    def _rebuild_custom_tools_menu(self):
        menu = getattr(self, "_tool_menu", None)
        if menu is None:
            return
        start = getattr(self, "_custom_tools_start", None)
        if start is not None:
            try:
                menu.delete(start, "end")
            except tk.TclError:
                pass
        self._custom_tools_start = menu.index("end") + 1
        for name, path in self._load_custom_tools():
            menu.add_command(
                label=name,
                command=lambda n=name, p=path:
                self._open_external_tool(n, p))
        menu.add_separator()
        menu.add_command(label="添加工具", command=self.add_custom_tool)
        menu.add_command(label="刪除工具", command=self.delete_custom_tool)

    def add_custom_tool(self):
        name = simpledialog.askstring("添加工具", "工具名稱：",
                                      parent=self.root)
        if not name or not name.strip():
            return
        tools = self._load_custom_tools()
        if any(t[0] == name.strip() for t in tools):
            messagebox.showwarning(
                "添加工具", "已有同名工具「%s」，請換一個名稱。"
                % name.strip(), parent=self.root)
            return
        path = filedialog.askopenfilename(
            title="添加工具", filetypes=[("程式", "*.exe"),
                                         ("所有檔案", "*.*")],
            parent=self.root)
        if not path:
            return
        tools.append((name.strip(), path))
        self._save_custom_tools(tools)
        self._rebuild_custom_tools_menu()
        self._set_status("已添加工具：%s" % name.strip())

    def delete_custom_tool(self):
        tools = self._load_custom_tools()
        if not tools:
            messagebox.showinfo("刪除工具", "尚無工具。", parent=self.root)
            return
        win = tk.Toplevel(self.root)
        win.title("刪除工具")
        win.configure(bg=COLOR_BG)
        win.transient(self.root)
        _lb_frame = tk.Frame(win, bg=COLOR_BG)
        _lb_frame.pack(padx=10, pady=10)
        listbox = tk.Listbox(_lb_frame, width=36,
                             height=min(10, len(tools)), font=FONT)
        _lb_scroll = ttk.Scrollbar(_lb_frame, orient="vertical",
                                   command=listbox.yview)  # Step16 補捲軸
        listbox.configure(yscrollcommand=_lb_scroll.set)
        _lb_scroll.pack(side="right", fill="y")
        listbox.pack(side="left", fill="both", expand=True)
        for name, path in tools:
            listbox.insert("end", "%s（%s）" % (name, path))
        listbox.selection_set(0)

        def confirm():
            sel = listbox.curselection()
            if not sel:
                self._set_status("請先選取要刪除的工具。")
                return
            removed = tools.pop(sel[0])
            self._save_custom_tools(tools)
            self._rebuild_custom_tools_menu()
            self._set_status("已刪除工具：%s" % removed[0])
            win.destroy()
        bar = ttk.Frame(win)
        bar.pack(pady=(0, 10))
        delete_btn = ttk.Button(bar, text="刪除", width=12,
                                command=confirm)
        delete_btn.pack(side="left", padx=4)
        cancel_btn = ttk.Button(bar, text="取消", width=12,
                                command=win.destroy)
        cancel_btn.pack(side="left", padx=4)
        listbox.bind("<Double-1>", lambda _e: confirm())
        center_window(win, self.root)
        _dialog_keys(win, [listbox, delete_btn, cancel_btn],
                     focus=listbox, on_escape=win.destroy,
                     on_return=confirm)
        win.grab_set()

    def _open_external(self, program):
        program = str(program or "").strip()
        if not program:
            self._set_status("工具路徑是空的，無法開啟。")
            return
        # 原版 qmacro.ini 外部工具路徑含 $WindowsPath/$SystemPath
        # 佔位符，舊版原樣 Popen 在 Windows 上也開不起來
        expanded = program
        if sys.platform == "win32":
            windir = os.environ.get("WINDIR", r"C:\Windows")
            expanded = (program
                        .replace("$WindowsPath", windir)
                        .replace("$SystemPath",
                                 os.path.join(windir, "System32")))
        elif "$" in program:
            self._set_status(
                "「%s」是 Windows 系統工具，Linux 上無法開啟。"
                % os.path.basename(program.replace("\\", "/")))
            return
        # 清單25：路徑不存在時走系統別名解析（mspaint/calc/
        # notepad，Win11 System32 已無 mspaint.exe），失敗只提示
        # 狀態列，不跳原始 WinError 錯誤對話框
        if sys.platform == "win32" and not os.path.isfile(expanded):
            _base = os.path.basename(expanded.replace("\\", "/"))
            if _base.lower() in ("mspaint.exe", "calc.exe",
                                 "notepad.exe"):
                expanded = _base
        try:
            subprocess.Popen([expanded])
            self._set_status("已開啟工具：%s" % expanded)
        except Exception:
            self._set_status(
                "無法開啟工具：路徑不存在或系統別名解析失敗（%s），"
                "可刪除後重新添加。" % expanded)

    def _apply_autostart(self, enabled):
        """開機自啟：Windows 寫 HKCU Run 註冊表；非 Windows 回傳 False。"""
        if sys.platform != "win32":
            return False
        try:
            import winreg
            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Run",
                0, winreg.KEY_SET_VALUE)
            try:
                if enabled:
                    pythonw = os.path.join(os.path.dirname(sys.executable),
                                           "pythonw.exe")
                    exe = pythonw if os.path.isfile(pythonw) else sys.executable
                    command = '"%s" "%s"' % (
                        exe, os.path.join(resource_base_dir(), "按鍵精靈9.py"))
                    winreg.SetValueEx(key, "按鍵精靈9Python復刻", 0,
                                      winreg.REG_SZ, command)
                else:
                    try:
                        winreg.DeleteValue(key, "按鍵精靈9Python復刻")
                    except FileNotFoundError:
                        pass
            finally:
                winreg.CloseKey(key)
            return True
        except Exception as exc:
            messagebox.showwarning("設置", "開機自啟設定失敗：%s" % exc,
                                   parent=self.root)
            return False

    def open_settings(self):
        # 清單24：完全比照原版。DIALOG 237 外框 416x270DU、左導航
        # id1170 (1,1,93,236)、右頁 id1174 (102,1,307,236)、預設值
        # id3 (225,245,50,18)/確定 id1 (290,245)/取消 id2 (354,245)/
        # 設置使用幫助 id1210 (8,251,80,10)；DIALOG 238 五頁 77 控件
        # DU 座標逐項 place 絕對定位（換算見 settings_du_rect）。
        # 第六頁「復刻追加」原版沒有，保留明標、同規格版面。
        # 證據 evidence/settings_dialog/EVIDENCE.md + dialogs.txt。
        SFONT = ("微軟正黑體", 9)   # 原版 MS Sans Serif 8pt 對應字級
        win = tk.Toplevel(self.root)
        win.title("按鍵精靈 - 設置")
        win.configure(bg=COLOR_BG)
        _dw, _dh = settings_du_rect(*SETTINGS_DIALOG_DU)[:2]
        win.geometry("%dx%d" % (_dw, _dh))
        win.resizable(False, False)
        win.transient(self.root)
        if qm_icons is not None:
            qm_icons.set_window_icon(win, "tools")

        def _p(widget, x, y, w=None, h=None):
            px, py, pw, ph = settings_du_rect(x, y, w, h)
            kw = {"x": px, "y": py}
            if pw is not None:
                kw["width"] = pw
            if ph is not None:
                kw["height"] = ph
            widget.place(**kw)
            return widget

        def _label(parent, text, x, y, w, h=9, **kw):
            kw.setdefault("anchor", "w")
            return _p(tk.Label(parent, text=text, font=SFONT, bg=COLOR_BG,
                               **kw), x, y, w, h)

        def _section(parent, text, x, y, line_x, line_w):
            # DIALOG 238 區段標題 + 右側分隔線（Static 高 1DU）
            _label(parent, text, x, y, line_x - x)
            _p(tk.Frame(parent, bg="#b8b8b8"), line_x, y + 4, line_w, 1)

        def _check(parent, var, text, x, y, w, h=12):
            return _p(tk.Checkbutton(
                parent, variable=var, text=text, font=SFONT, bg=COLOR_BG,
                activebackground=COLOR_BG, anchor="w", bd=0,
                highlightthickness=0), x, y, w, h)

        # 左導航（id1170）：原廠 16x16 圖示 + 文字，列高 30px，
        # 選取深藍底白字（原版影片量測），底色淺藍灰。
        nav = tk.Frame(win, bg="#dbe5ee", relief="sunken", bd=1)
        _p(nav, *SETTINGS_NAV_DU)
        page_box = tk.Frame(win, bg=COLOR_BG)
        _p(page_box, *SETTINGS_PAGE_DU)
        _pages = {}
        _nav_buttons = []
        _nav_icons = []

        def _make_page(key, label, icon_name=None):
            page = tk.Frame(page_box, bg=COLOR_BG)
            page.place(x=0, y=0, relwidth=1, relheight=1)
            _pages[key] = page
            img = None
            if qm_icons is not None and icon_name:
                img = qm_icons.get_icon(icon_name, master=win)
                if img is not None:
                    _nav_icons.append(img)
            btn = tk.Button(
                nav, text=" " + label, image=img,
                compound="left" if img is not None else "none",
                anchor="w", font=SFONT, relief="flat", bd=0,
                highlightthickness=0, bg="#dbe5ee",
                activebackground="#cce8ff",
                command=lambda k=key: _show_page(k))
            btn.place(x=1, y=1 + 30 * len(_nav_buttons),
                      width=settings_du_rect(0, 0, 93)[2] - 3, height=30)
            _nav_buttons.append((key, btn))
            return page

        def _show_page(key):
            _pages[key].tkraise()
            for nav_key, btn in _nav_buttons:
                if nav_key == key:
                    btn.configure(bg="#3d7ca8", fg="white",
                                  activebackground="#3d7ca8",
                                  activeforeground="white")
                else:
                    btn.configure(bg="#dbe5ee", fg="black",
                                  activebackground="#cce8ff",
                                  activeforeground="black")
        s = self.settings

        # ---- 常規（group y3：系統啟動 y24/腳本運行 y80）
        basic = _make_page("basic", "常規", "set_general")
        _section(basic, "系統啟動", 14, 21, 59, 231)
        autostart_var = tk.BooleanVar(value=bool(s.get("autostart")))
        autostart_check = _check(basic, autostart_var,
                                 "開機時自動啟動按鍵精靈", 31, 33, 190, 14)
        _p(tk.Frame(basic, bg="#b8b8b8"), 40, 47, 1, 11)
        _p(tk.Frame(basic, bg="#b8b8b8"), 40, 56, 6, 1)
        # id1175 (48,55,155) + STRING 62009；未勾開機啟動時停用
        startup_vis_var = tk.StringVar(value=(
            "啟動時隱藏按鍵精靈視窗" if s.get("startup_hide")
            else "啟動時顯示按鍵精靈視窗"))
        startup_vis_combo = ttk.Combobox(
            basic, textvariable=startup_vis_var, state="readonly",
            values=("啟動時顯示按鍵精靈視窗", "啟動時隱藏按鍵精靈視窗"),
            font=SFONT)
        _p(startup_vis_combo, 48, 52, 155)

        def _sync_startup_vis(*_args):
            startup_vis_combo.configure(
                state="readonly" if autostart_var.get() else "disabled")
        autostart_var.trace_add("write", _sync_startup_vis)
        _sync_startup_vis()
        _section(basic, "腳本運行", 14, 77, 59, 231)
        # 刻度標籤 id-1 y97（相對94）+ trackbar id1052 (77,105,126,21)
        for _txt, _lx, _lw in (("最低", 79, 19), ("低", 103, 19),
                               ("中", 126, 19), ("較高", 144, 19),
                               ("高", 168, 16), ("最高", 186, 19)):
            _label(basic, _txt, _lx, 94, _lw, 8)
        _label(basic, "運行優先順序", 31, 111, 50, 10)
        priority_var = tk.IntVar(value=int(s.get("run_priority", 2)))
        priority_labels = ("最低", "低", "中", "較高", "高", "最高")
        priority_text = tk.StringVar(
            value=priority_labels[max(0, min(5, priority_var.get()))])
        # 自繪 trackbar：軌道+六刻度+拇指，點/拖設定 0..5
        _slider = tk.Canvas(basic, bg=COLOR_BG, highlightthickness=0,
                            cursor="hand2")
        _p(_slider, 77, 102, 126, 21)
        _sw = settings_du_rect(0, 0, 126, 21)[2]

        def _draw_slider():
            _slider.delete("all")
            x0, x1, cy = 8, _sw - 8, 12
            _slider.create_line(x0, cy, x1, cy, fill="#a0a0a0", width=2)
            for i in range(6):
                tx = x0 + (x1 - x0) * i / 5
                _slider.create_line(tx, cy + 3, tx, cy + 8, fill="#a0a0a0")
            level = max(0, min(5, priority_var.get()))
            tx = x0 + (x1 - x0) * level / 5
            _slider.create_polygon(tx - 6, 22, tx - 6, 6, tx, 1, tx + 6, 6,
                                   tx + 6, 22, fill="#2e9be6",
                                   outline="#1b6fa8")

        def _slider_set(event):
            x0, x1 = 8, _sw - 8
            level = max(0, min(5, round((event.x - x0) * 5 / (x1 - x0))))
            priority_var.set(level)
            priority_text.set(priority_labels[level])
            _draw_slider()
        _slider.bind("<Button-1>", _slider_set)
        _slider.bind("<B1-Motion>", _slider_set)
        _draw_slider()
        sound_var = tk.BooleanVar(value=bool(s.get("sound_tip")))
        _check(basic, sound_var, "啟動、暫停、停止腳本時發音提示",
               31, 136, 200, 13)

        # ---- 熱鍵（group y216：熱鍵模式 y237/全局熱鍵 y349）
        hotkeys = _make_page("hotkeys", "熱鍵", "set_hotkey")
        _section(hotkeys, "熱鍵模式（*）", 14, 21, 76, 214)
        mode_var = tk.IntVar(value=int(s.get("hotkey_mode", 0)))
        for i, label in enumerate(HOTKEY_MODES):
            _p(tk.Radiobutton(
                hotkeys, variable=mode_var, value=i, text=label,
                font=SFONT, bg=COLOR_BG, activebackground=COLOR_BG,
                anchor="w", bd=0, highlightthickness=0),
                31, 40 + 15 * i, 262, 14)
        _label(hotkeys, "友情提示：（*）需要重啟按鍵精靈", 53, 117, 190, 9)
        _section(hotkeys, "全局熱鍵", 14, 133, 77, 230)
        _label(hotkeys, "熱鍵功能", 38, 147, 56, 12)
        _label(hotkeys, "熱鍵設定", 120, 147, 56, 12)
        # id1177 下拉 (31,376,85) + id1178 hotkey (118,376,93)
        _global_defs = (("中止全部腳本運行", "stop", (123, 0)),
                        ("全部腳本有效", "enable_all", (122, 6)),
                        ("全部腳本無效", "disable_all", (121, 6)),
                        ("單步調試熱鍵", "step_in", (145, 0)),
                        ("步過調試熱鍵", "step_over", (145, 4)))
        _global_values = {
            key: normalize_hotkey(s.get(key + "_hotkey", default[0]),
                                  s.get(key + "_hotkey_mod", default[1]))
            for _label2, key, default in _global_defs}
        _global_current = ["stop"]
        global_func_var = tk.StringVar(value=_global_defs[0][0])
        global_func_combo = ttk.Combobox(
            hotkeys, textvariable=global_func_var, state="readonly",
            values=tuple(d[0] for d in _global_defs), font=SFONT)
        _p(global_func_combo, 31, 160, 85)
        global_capture = HotkeyCapture(hotkeys, *_global_values["stop"],
                                       width=10)
        _p(global_capture, 118, 160, 93)

        def _sync_global_capture():
            _global_values[_global_current[0]] = normalize_hotkey(
                *global_capture.get())

        def _global_func_changed(_event=None):
            _sync_global_capture()
            for label, key, _default in _global_defs:
                if label == global_func_var.get():
                    _global_current[0] = key
                    global_capture.set(*_global_values[key])
                    break
        global_func_combo.bind("<<ComboboxSelected>>",
                               _global_func_changed)

        class _GlobalCaptureRef:
            def __init__(self, key):
                self.key = key

            def get(self):
                if self.key == _global_current[0]:
                    _sync_global_capture()
                return _global_values[self.key]

            def set(self, vk, mod=0):
                _global_values[self.key] = normalize_hotkey(vk, mod)
                if self.key == _global_current[0]:
                    global_capture.set(*_global_values[self.key])
        _global_captures = {key: _GlobalCaptureRef(key)
                            for _label2, key, _d in _global_defs}
        stop_capture = _global_captures["stop"]

        # ---- 自動備份（group y434：定期備份 y455/自動備份 y551）
        backup = _make_page("backup", "自動備份", "set_backup")
        _section(backup, "定期備份", 14, 21, 59, 231)
        _label(backup, "定期自動備份腳本", 31, 39, 120, 11)
        # id1180 (31,485,178) STRING 62098 四選項
        periodic_var = tk.StringVar(value=self.BACKUP_PERIODS[max(
            0, min(3, int(s.get("auto_backup_periodic", 0) or 0)))])
        _p(ttk.Combobox(backup, textvariable=periodic_var, state="readonly",
                        values=self.BACKUP_PERIODS, font=SFONT), 31, 51, 178)
        _p(tk.Frame(backup, bg="#b8b8b8"), 37, 64, 1, 10)
        _p(tk.Frame(backup, bg="#b8b8b8"), 38, 73, 5, 1)
        _label(backup, "備份到資料夾：", 46, 69, 57, 11)
        backup_dir_var = tk.StringVar(
            value=s.get("backup_dir") or "script_backup")
        _p(ttk.Entry(backup, textvariable=backup_dir_var, font=SFONT),
           104, 67, 105)
        _p(tk.Button(backup, text="路徑選擇...", font=SFONT,
                      command=lambda: backup_dir_var.set(
                          filedialog.askdirectory(
                              title=STRING_MESSAGES.get(62241, "請選擇資料夾"),
                              parent=win) or backup_dir_var.get())),
           210, 67, 43, 13)
        _label(backup, "友情提示：在主界面腳本列表空白處點擊右鍵，"
                       "選擇“備份所有腳本”功能，即可立刻備份您的腳本",
               46, 84, 220, 23, wraplength=330, justify="left",
               anchor="nw")
        _section(backup, "自動備份", 14, 117, 59, 231)
        on_save_var = tk.BooleanVar(value=bool(s.get("auto_backup_on_save")))
        _check(backup, on_save_var,
               "使用自動備份功能（打開、保存腳本時備份）", 31, 139, 262, 13)
        autosave_enabled_var = tk.BooleanVar(
            value=int(s.get("auto_save_interval", 0) or 0) > 0)
        _check(backup, autosave_enabled_var, "使用自動保存功能，時間間隔：",
               31, 159, 128, 12)
        autosave_var = tk.IntVar(value=int(
            s.get("auto_save_interval", 0) or 0) or 10)
        _p(ttk.Spinbox(backup, from_=1, to=120, textvariable=autosave_var,
                       font=SFONT), 159, 158, 41)
        _label(backup, "分鐘", 206, 159, 27, 10)

        # ---- 腳本格式（group y650：代碼顏色 y671/腳本設置 y834）
        fmt = _make_page("fmt", "腳本格式", "set_format")
        _section(fmt, "代碼顏色", 14, 21, 59, 231)
        _p(tk.LabelFrame(fmt, text="普通視圖代碼顏色", font=SFONT,
                         bg=COLOR_BG), 31, 36, 97, 137)
        _color_keys = ("color_error", "color_comment", "color_uservar",
                       "color_call", "color_text", "color_stop",
                       "color_condition", "color_jump", "color_label",
                       "color_loop", "color_control", "color_sub")
        color_categories = tuple(zip(
            SENTENCE_COLOR_CATEGORIES or
            ("語句錯誤", "注釋", "自定義變數", "調用/滑鼠/鍵盤",
             "標準文本", "腳本停止/VBS執行塊", "判斷", "跳轉", "標記",
             "循環", "其它控制", "副程式/函數"), _color_keys))
        color_vars = {key: tk.StringVar(value=str(s.get(key, "#000000")))
                      for _label2, key in color_categories}
        # id1288 ListBox (35,696,89,105)，12 列無捲軸（原版）
        color_box = tk.Listbox(fmt, font=(SFONT[0], 8), exportselection=False,
                               activestyle="none", bd=1, relief="sunken")
        _p(color_box, 35, 46, 89, 105)
        for label, _key in color_categories:
            color_box.insert("end", label)
        color_box.selection_set(0)
        # id1286 顏色下拉 (35,806,89)；選項清單無 STRING 證據
        color_mode_var = tk.StringVar(value="自動")
        color_mode_combo = ttk.Combobox(
            fmt, textvariable=color_mode_var, state="readonly",
            values=("自動", "自訂顏色..."), font=SFONT)
        _p(color_mode_combo, 35, 156, 89)
        # 示例 group id1287 (139,783,86,40) + Static id1289 (142,793,80,26)
        _p(tk.LabelFrame(fmt, text="示例", font=SFONT, bg=COLOR_BG),
           139, 133, 86, 40)
        sample = tk.Label(fmt, text="循環 10 次", font=SFONT, bg="white",
                          relief="sunken", bd=1, anchor="w")
        _p(sample, 142, 143, 80, 26)

        def _refresh_sample(_event=None):
            sel = color_box.curselection()
            if sel:
                key = color_categories[sel[0]][1]
                _c = color_vars[key].get()
                if not re.fullmatch(r"#[0-9a-fA-F]{6}", str(_c or "")):
                    _c = "#000000"
                sample.configure(fg=_c)
        color_box.bind("<<ListboxSelect>>", _refresh_sample)
        _refresh_sample()

        def _pick_color():
            from tkinter import colorchooser
            sel = color_box.curselection()
            if not sel:
                return
            label, key = color_categories[sel[0]]
            _rgb, hex_color = colorchooser.askcolor(
                color=color_vars[key].get(), title="普通視圖代碼顏色：" + label,
                parent=win)
            if hex_color:
                color_vars[key].set(hex_color)
                _refresh_sample()
        color_mode_combo.bind(
            "<<ComboboxSelected>>",
            lambda _e: _pick_color()
            if color_mode_var.get() == "自訂顏色..." else None)
        font_vars = {}

        def _open_font_dialog():
            # DIALOG 238「設置編輯器字體」：字型/大小/粗體存 ini 供編輯器讀取
            from tkinter import font as tkfont
            dlg = tk.Toplevel(win)
            dlg.title("設置編輯器字體")
            dlg.configure(bg=COLOR_BG)
            dlg.transient(win)
            family_var = tk.StringVar(
                value=str(s.get("editor_font_family", "Consolas")))
            size_var = tk.IntVar(value=int(s.get("editor_font_size", 11)))
            bold_var = tk.BooleanVar(value=bool(s.get("editor_font_bold")))
            ttk.Label(dlg, text="字型：", font=FONT).grid(
                row=0, column=0, sticky="e", padx=8, pady=6)
            families = sorted(set(tkfont.families(dlg)))
            ttk.Combobox(dlg, textvariable=family_var, values=families,
                         font=FONT, width=28).grid(row=0, column=1, pady=6)
            ttk.Label(dlg, text="大小：", font=FONT).grid(
                row=1, column=0, sticky="e", padx=8, pady=6)
            ttk.Spinbox(dlg, from_=8, to=24, width=8,
                        textvariable=size_var, font=FONT).grid(
                            row=1, column=1, sticky="w", pady=6)
            ttk.Checkbutton(dlg, text="粗體", variable=bold_var).grid(
                row=2, column=1, sticky="w", pady=6)
            preview = tk.Label(dlg, text="示例 Delay 500 循環結束",
                               bg="white", relief="sunken", bd=1, padx=8, pady=6)
            preview.grid(row=3, column=0, columnspan=2, padx=8, pady=6)

            def _preview(*_args):
                try:
                    preview.configure(font=(family_var.get(),
                                            int(size_var.get()),
                                            "bold" if bold_var.get()
                                            else "normal"))
                except Exception:
                    pass
            family_var.trace_add("write", _preview)
            size_var.trace_add("write", _preview)
            bold_var.trace_add("write", _preview)
            _preview()

            def _font_ok():
                font_vars["family"] = family_var.get().strip() or "Consolas"
                try:
                    font_vars["size"] = max(8, min(24, int(size_var.get())))
                except (TypeError, ValueError):
                    font_vars["size"] = 11
                font_vars["bold"] = 1 if bold_var.get() else 0
                dlg.destroy()
            bar = ttk.Frame(dlg)
            bar.grid(row=4, column=0, columnspan=2, pady=10)
            font_ok_btn = ttk.Button(bar, text="確定", width=12,
                                     command=_font_ok)
            font_ok_btn.pack(side="left", padx=4)
            font_cancel_btn = ttk.Button(bar, text="取消", width=12,
                                         command=dlg.destroy)
            font_cancel_btn.pack(side="left", padx=4)
            center_window(dlg, win)
            _dialog_keys(dlg, [font_ok_btn, font_cancel_btn],
                         focus=font_ok_btn, on_escape=dlg.destroy,
                         on_return=_font_ok)
            dlg.grab_set()
        # id1245 設置編輯器字體 (142,697,80,23)
        _p(tk.Button(fmt, text="設置編輯器字體", font=SFONT,
                      command=_open_font_dialog), 142, 47, 80, 23)
        _section(fmt, "腳本設置", 14, 184, 59, 231)
        annotation_var = tk.BooleanVar(value=bool(s.get("export_annotation")))
        _check(fmt, annotation_var, "導出批注檔", 31, 199, 90, 11)
        autocomplete_var = tk.BooleanVar(
            value=bool(s.get("editor_autocomplete", 1)))
        _check(fmt, autocomplete_var, "打開自動補全", 31, 212, 90, 11)
        strip_blank_var = tk.BooleanVar(value=bool(s.get("editor_strip_blank")))
        _check(fmt, strip_blank_var, "自動縮進時去除空行", 31, 225, 120, 11)

        # ---- 軟體更新（group y905：檢查升級 y927/手動升級 y1018）
        update = _make_page("update", "軟體更新", "set_update")
        _section(update, "檢查升級", 14, 22, 59, 231)
        _label(update, "請選擇升級按鍵精靈的方式", 31, 37, 170, 11)
        upgrade_var = tk.BooleanVar(value=bool(s.get("auto_check_upgrade", 1)))
        _check(update, upgrade_var, "啟動自動檢查升級（推薦）",
               49, 54, 170, 12)
        _section(update, "手動升級", 14, 113, 59, 231)
        _label(update, "您可以立即檢查更新，升級到最新版本。", 31, 130, 230, 11)
        _label(update, "查看更多資訊請訪問", 31, 143, 73, 10)
        link = tk.Label(update, text="tw.vrbrothers.com", font=SFONT,
                        bg=COLOR_BG, fg="#0645ad", cursor="hand2",
                        anchor="w")
        _p(link, 105, 143, 80, 10)
        link.bind("<Button-1>", lambda _e: webbrowser.open(OFFICIAL_URL))
        # 清單32A：檢查更新開 DIALOG 1003 軟體升級本機降級窗
        # （不連線檢測；勾選回寫本頁 upgrade_var，確定時存 ini）
        _p(tk.Button(update, text="檢查更新", font=SFONT,
                      command=lambda: (
                          show_software_upgrade_dialog(
                              win, auto_check=upgrade_var.get(),
                              on_auto_check=upgrade_var.set,
                              on_official=lambda: webbrowser.open(
                                  OFFICIAL_URL))
                          if show_software_upgrade_dialog is not None
                          else webbrowser.open(OFFICIAL_URL))),
           201, 141, 52, 13)

        # ---- 復刻追加（原版五頁沒有，保留功能不冒充原版；同規格）
        extra = _make_page("extra", "復刻追加")
        _section(extra, "復刻追加設定（原版設置沒有此頁）", 14, 21, 190, 100)
        _label(extra, "腳本目錄：", 14, 40, 60, 11)
        dir_var = tk.StringVar(value=self.script_dir)
        _p(ttk.Entry(extra, textvariable=dir_var, font=SFONT), 76, 39, 150)
        _p(tk.Button(extra, text="瀏覽…", font=SFONT,
                      command=lambda: dir_var.set(
                          filedialog.askdirectory(
                              title="選擇腳本目錄",
                              initialdir=dir_var.get(), parent=win)
                          or dir_var.get())), 230, 39, 43, 13)
        _label(extra, "介面主題：", 14, 58, 60, 11)
        theme_var = tk.StringVar(value=THEMES[self.theme_name]["label"])
        _p(ttk.Combobox(extra, textvariable=theme_var, state="readonly",
                        values=tuple(v["label"] for v in THEMES.values()),
                        font=SFONT), 76, 57, 120)
        minimize_var = tk.BooleanVar(value=bool(s.get("minimize_on_run")))
        _check(extra, minimize_var, "運行腳本時最小化主視窗", 31, 76, 200, 12)
        run_once_var = tk.BooleanVar(value=bool(s.get("default_run_once")))
        _check(extra, run_once_var, "新建腳本預設禁止重複運行（RunOnce）",
               31, 91, 262, 12)
        guide_var = tk.BooleanVar(value=bool(s.get("show_guide", 1)))
        _check(extra, guide_var, "啟動時顯示快速引導", 31, 106, 200, 12)
        new_dialog_var = tk.BooleanVar(
            value=bool(s.get("new_script_no_dialog")))
        _check(extra, new_dialog_var,
               "新建腳本不再顯示類型對話框（直接建空白腳本）",
               31, 121, 262, 12)
        tray_var = tk.BooleanVar(value=bool(s.get("minimize_to_tray", 1)))
        tray_check = _check(
            extra, tray_var,
            "最小化到系統托盤（托盤選單：顯示主視窗/運行腳本/關閉按鍵精靈）",
            31, 136, 262, 12)
        recompose_open_var = tk.BooleanVar(
            value=bool(s.get("script_line_recompose_open")))
        _check(extra, recompose_open_var,
               "開啟腳本行重組（ScriptLineRecomposeOpen）", 31, 151, 262, 12)
        blank_tips_var = tk.BooleanVar(
            value=bool(s.get("blank_line_auto_del_tips", 1)))
        _check(extra, blank_tips_var,
               "自動縮進去除空行時顯示提示（只顯示一次）", 31, 166, 262, 12)
        system_log_var = tk.BooleanVar(value=bool(s.get("system_log")))
        _check(extra, system_log_var,
               "記錄系統日誌 qmacro.log（General\\SystemLog）",
               31, 181, 262, 12)
        _label(extra, "熱鍵模式說明：普通=輪詢不佔用、增強=RegisterHotKey"
                      "佔用、軟體=低階hook；硬體需驅動、共用方式無證據，"
                      "兩者降級增強模式。各腳本啟動/暫停/中止熱鍵在腳本"
                      "屬性中設定；全域熱鍵在 Windows 上生效。",
               31, 196, 262, 36, wraplength=390, justify="left",
               anchor="nw", fg="#666666")
        if sys.platform != "win32":
            tray_check.configure(state="disabled")
            autostart_check.configure(state="disabled")

        def apply_settings():
            # STRING 62233：關閉自動保存/備份時警告確認
            try:
                new_interval = max(0, int(autosave_var.get())) \
                    if autosave_enabled_var.get() else 0
            except (TypeError, ValueError, tk.TclError):
                # IntVar 欄位打非數字時 .get() 拋 TclError，舊版
                # 未捕捉，點「確定」直接例外、設定視窗卡住
                messagebox.showwarning(
                    "設置", "自動保存間隔請輸入整數分鐘（0=關閉）。",
                    parent=win)
                return
            closing_autosave = (
                (int(s.get("auto_save_interval", 0) or 0) > 0
                 and new_interval == 0)
                or (s.get("auto_backup_on_save") and not on_save_var.get())
                or (int(s.get("auto_backup_periodic", 0) or 0) > 0
                    and periodic_var.get() == self.BACKUP_PERIODS[0]))
            if closing_autosave and not messagebox.askyesno(
                    "設置",
                    "自動保存和備份功能非常重要，不少人因為關閉這個功能導致"
                    "腳本丟失後無法找回，追悔莫及，您確認一定要關閉這個"
                    "功能嗎？", parent=win):
                return
            # 清單15：目錄驗證須在任何 settings 變更之前，失敗
            # 不可留下已改的記憶體設定被日後無關保存寫入
            _new_dir_early = dir_var.get().strip()
            if _new_dir_early and os.path.isfile(_new_dir_early):
                messagebox.showwarning(
                    "設置", "腳本目錄不能是檔案路徑：%s" % _new_dir_early,
                    parent=win)
                return
            _backup_early = backup_dir_var.get().strip()
            if _backup_early and os.path.isfile(_backup_early):
                messagebox.showwarning(
                    "設置", "備份目錄不能是檔案路徑：%s" % _backup_early,
                    parent=win)
                return
            old_hotkey_mode = int(s.get("hotkey_mode", 0) or 0)
            # 清單9：五功能一併保存（清除=0 保留，不強制回 F12；
            # 單步/步過經 _save_qmacro_ini 寫 [SysHokey] 供編輯器）
            _seen_hotkeys = {}
            _pending_hotkeys = {}
            for _key, _cap in _global_captures.items():
                vk, mod = normalize_hotkey(*_cap.get())
                if vk and (vk, mod) in _seen_hotkeys:
                    # picker STRING 62153 原文（主視窗五功能同理，推定）
                    messagebox.showwarning(
                        "設置", "此熱鍵已被設置，請換其他熱鍵設置。",
                        parent=win)
                    return
                if vk:
                    _seen_hotkeys[(vk, mod)] = _key
                _pending_hotkeys[_key] = (vk, mod)
            for _key, (vk, mod) in _pending_hotkeys.items():
                s[_key + "_hotkey"] = vk
                s[_key + "_hotkey_mod"] = mod
            s["minimize_on_run"] = 1 if minimize_var.get() else 0
            s["show_guide"] = 1 if guide_var.get() else 0
            s["new_script_no_dialog"] = 1 if new_dialog_var.get() else 0
            s["minimize_to_tray"] = 1 if tray_var.get() else 0
            s["default_run_once"] = 1 if run_once_var.get() else 0
            s["sound_tip"] = 1 if sound_var.get() else 0
            try:
                s["run_priority"] = max(
                    0, min(5, int(round(priority_var.get()))))
                s["hotkey_mode"] = int(mode_var.get())
            except (TypeError, ValueError, tk.TclError):
                s["run_priority"] = 2
                s["hotkey_mode"] = old_hotkey_mode
            s["auto_backup_periodic"] = self.BACKUP_PERIODS.index(
                periodic_var.get()) if periodic_var.get() in \
                self.BACKUP_PERIODS else 0
            s["backup_dir"] = backup_dir_var.get().strip()
            s["auto_backup_on_save"] = 1 if on_save_var.get() else 0
            s["auto_save_interval"] = new_interval
            for key, var in color_vars.items():
                s[key] = var.get()
            if font_vars:
                s["editor_font_family"] = font_vars["family"]
                s["editor_font_size"] = font_vars["size"]
                s["editor_font_bold"] = font_vars["bold"]
            s["export_annotation"] = 1 if annotation_var.get() else 0
            s["editor_autocomplete"] = 1 if autocomplete_var.get() else 0
            s["editor_strip_blank"] = 1 if strip_blank_var.get() else 0
            s["script_line_recompose_open"] = \
                1 if recompose_open_var.get() else 0
            s["blank_line_auto_del_tips"] = \
                1 if blank_tips_var.get() else 0
            s["system_log"] = 1 if system_log_var.get() else 0
            s["auto_check_upgrade"] = 1 if upgrade_var.get() else 0
            s["startup_hide"] = 1 if startup_vis_var.get() == \
                "啟動時隱藏按鍵精靈視窗" else 0
            autostart = 1 if autostart_var.get() else 0
            if autostart != int(s.get("autostart", 0) or 0):
                if self._apply_autostart(bool(autostart)):
                    s["autostart"] = autostart
            if hasattr(self, "no_guide_var"):
                self.no_guide_var.set(not guide_var.get())
            new_theme = next((k for k, v in THEMES.items()
                              if v["label"] == theme_var.get()), "green")
            theme_changed = new_theme != self.theme_name
            s["theme"] = new_theme
            new_dir = dir_var.get().strip()
            # 腳本/備份目錄驗證：填到檔案路徑舊版套用後 refresh
            # makedirs 拋 FileExistsError；填空舊版存空字串但
            # 本次不換目錄，重啟卻變預設目錄，前後不一致
            if new_dir and os.path.isfile(new_dir):
                messagebox.showwarning(
                    "設置", "腳本目錄不能是檔案路徑：%s" % new_dir,
                    parent=win)
                return
            _backup_dir = backup_dir_var.get().strip()
            if _backup_dir and os.path.isfile(_backup_dir):
                messagebox.showwarning(
                    "設置", "備份目錄不能是檔案路徑：%s" % _backup_dir,
                    parent=win)
                return
            if not new_dir:
                new_dir = self.script_dir
            s["script_dir"] = new_dir
            self._save_settings()
            self._apply_run_priority()
            self._schedule_autosave()
            self._periodic_backup()
            self._register_hotkeys()
            if new_dir and new_dir != self.script_dir:
                self.script_dir = new_dir
                self.current_category = ALL_CATEGORY
            self.refresh()
            win.destroy()
            if theme_changed:
                self._apply_theme_colors(new_theme)
                self._rebuild_ui()
            # STRING 62299 設置成功 + 62086 您的設置已保存
            self._set_status("設置成功：您的設置已保存（中止全部熱鍵 %s）。"
                             % hotkey_display(s["stop_hotkey"],
                                              s["stop_hotkey_mod"]))
            if s["hotkey_mode"] != old_hotkey_mode:
                # STRING 62025 熱鍵模式需重啟生效（本復刻版已即時重註冊，
                # 仍照原文提示是否現在關閉）
                if messagebox.askyesno(
                        "設置",
                        "為使熱鍵模式設置生效，您需要重新開機按鍵精靈。"
                        "現在關閉按鍵精靈嗎？", parent=self.root):
                    self._close()

        def reset_defaults():
            # DIALOG 237 預設值：恢復全部控件預設（按確定後保存）。
            # Step14 補齊舊版漏重置：腳本目錄/主題/熱鍵擷取/顏色/字體。
            dir_var.set(default_script_dir())
            theme_var.set(THEMES["blue"]["label"])
            # 清單9：五功能預設（EndHotkey F12、有效/無效未設定、
            # StepIn ScrollLock、StepOver Mod=4，qmacro.ini 證據）
            for _key, _default in (("stop", (123, 0)),
                                   ("enable_all", (122, 6)),
                                   ("disable_all", (121, 6)),
                                   ("step_in", (145, 0)),
                                   ("step_over", (145, 4))):
                _global_captures[_key].set(*_default)
            for _label, key in color_categories:
                color_vars[key].set({
                    "color_error": "#ff0000", "color_comment": "#008000",
                    "color_uservar": "#ff00ff", "color_call": "#0000ff",
                    "color_text": "#000000", "color_stop": "#ff0000",
                    "color_condition": "#a000a0", "color_jump": "#0000ff",
                    "color_label": "#0000ff", "color_loop": "#a000a0",
                    "color_control": "#a000a0",
                    "color_sub": "#0066ff"}[key])
            _refresh_sample()
            font_vars.update(family="Consolas", size=11, bold=0)
            autostart_var.set(False)
            sound_var.set(True)   # 清單15E：原版 HotkeyBeep 預設 1
            minimize_var.set(False)
            run_once_var.set(False)
            priority_var.set(2)
            priority_text.set(priority_labels[2])
            _draw_slider()
            guide_var.set(True)
            new_dialog_var.set(False)
            tray_var.set(True)
            mode_var.set(0)
            periodic_var.set(self.BACKUP_PERIODS[0])
            backup_dir_var.set("script_backup")
            on_save_var.set(False)
            autosave_enabled_var.set(False)
            autosave_var.set(10)
            startup_vis_var.set("啟動時顯示按鍵精靈視窗")
            annotation_var.set(False)
            autocomplete_var.set(True)
            strip_blank_var.set(False)
            upgrade_var.set(True)
            # Step16B：Step15C 新增三勾選漏重置（預設值照 settings
            # 預設：recompose 0 / blank_tips 1 / system_log 0）
            recompose_open_var.set(False)
            blank_tips_var.set(True)
            system_log_var.set(False)

        _show_page("basic")
        # 底列 DIALOG 237：幫助 id1210 左、預設值/確定/取消右
        help_link = tk.Label(win, text="設置使用幫助",
                             font=(SFONT[0], SFONT[1], "underline"),
                             bg=COLOR_BG, fg="#0000ee", cursor="hand2",
                             anchor="w")
        _p(help_link, 8, 251, 80, 10)
        help_link.bind("<Button-1>", lambda _e: self.show_help())
        default_btn = ttk.Button(win, text="預設值",
                                 command=reset_defaults)
        _p(default_btn, 225, 245, 50, 18)
        ok_btn = ttk.Button(win, text="確定", command=apply_settings)
        _p(ok_btn, 290, 245, 50, 18)
        cancel_btn = ttk.Button(win, text="取消", command=win.destroy)
        _p(cancel_btn, 354, 245, 50, 18)
        center_window(win, self.root)
        _dialog_keys(win, [default_btn, ok_btn, cancel_btn],
                     focus=ok_btn, on_escape=win.destroy)
        win.grab_set()
        return win

    def _apply_run_priority(self):
        """運行優先順序（DIALOG 238 最低..最高）：Windows 設定本程序
        優先序類別；非 Windows 僅保存設定。對映為推定。"""
        if sys.platform != "win32":
            return False
        classes = (0x40, 0x4000, 0x20, 0x8000, 0x80, 0x80)
        try:
            import ctypes
            kernel32 = ctypes.windll.kernel32
            level = max(0, min(5, int(self.settings.get("run_priority", 2))))
            return bool(kernel32.SetPriorityClass(
                kernel32.GetCurrentProcess(), classes[level]))
        except Exception:
            return False

    def _sound_tip(self, kind="begin"):
        """啟動、暫停、停止腳本時發音提示（DIALOG 238；清單15E
        原版 Beep 頻率表：begin 1000Hz/pause 300Hz/stop 500Hz/
        end_all 700Hz，皆 100ms，證據見 qm_win32）。原版只在熱鍵
        分派發音；按鈕啟動/停止與自然結束為一致性追加（同開關）。
        不再用 root.bell() 冒充。"""
        if hotkey_beep is not None:
            try:
                hotkey_beep(kind, enabled=bool(
                    self.settings.get("sound_tip")))
            except Exception:
                pass

    def show_help(self):
        show_text_dialog(self.root, "使用說明", HELP_TEXT)

    def show_study_center(self):
        """學習中心（STRING 32815/33020 按鍵精靈學習資料）：原版
        線上學習服務，本復刻版改開本機使用說明，明標本機降級。"""
        self._set_status("學習中心：原版為線上學習資料，本復刻版改開"
                         "本機使用說明（本機降級，不連線）。")
        show_text_dialog(
            self.root, "學習中心",
            "按鍵精靈學習資料\n學習中心\n\n"
            "本機降級：原版學習中心為線上服務，本復刻版不連線，"
            "以下為本機使用說明。\n\n" + HELP_TEXT)

    # ---- 清單32A DIALOG 本機降級對話框（qm_help 實作）----
    def show_browse_qmacro(self):
        """DIALOG 193 瀏覽按鍵精靈網本機降級（不連線）。"""
        if show_browse_qmacro_dialog is None:
            return None
        win = show_browse_qmacro_dialog(
            self.root, on_official=lambda: webbrowser.open(OFFICIAL_URL))
        center_window(win, self.root)
        return win

    def show_webbrowser(self, mode):
        """DIALOG 471 通用 WebBrowser 四模式本機降級（不連線）：
        0神盾/1購買/2會員功能/3退出。"""
        if show_webbrowser_dialog is None:
            return None
        win = show_webbrowser_dialog(self.root, mode)
        center_window(win, self.root)
        return win

    def show_compile_progress(self):
        """DIALOG 376 編譯進度把手；進度由呼叫端真實回報。"""
        if show_compile_progress is None:
            return None
        handle = show_compile_progress(self.root)
        center_window(handle.win, self.root)
        return handle

    def show_download_progress(self):
        """DIALOG 572 下載進度把手（本機降級，不連網下載）。"""
        if show_download_progress is None:
            return None
        handle = show_download_progress(self.root)
        center_window(handle.win, self.root)
        return handle

    def show_auto_upgrade(self):
        """DIALOG 594 自動升級本機降級（不檢測不下載）。"""
        if show_auto_upgrade_dialog is None:
            return None
        handle = show_auto_upgrade_dialog(self.root)
        center_window(handle.win, self.root)
        return handle

    def show_beginner_help(self):
        """新手幫助（Step14K A接線：qm_help.show_beginner_help，
        Help.exe 三主題＋[BeginnerHelpShow] 勾選存 qmacro.ini）。"""
        if _show_beginner_help is None:
            return self.show_help()
        win = _show_beginner_help(self.root)
        try:
            center_window(win, self.root)
        except Exception:
            pass
        return win

    def show_whatsnew(self):
        """升級說明（Step14K A接線）：whatsnew＋[Upgrade] AutoCheck；
        本復刻不連線檢查新版，不宣稱已是最新（upgrade_status_text
        原文供狀態列顯示離線語意）。"""
        if _show_whatsnew is None:
            return self.show_help()
        win = _show_whatsnew(self.root)
        try:
            center_window(win, self.root)
        except Exception:
            pass
        if upgrade_status_text is not None:
            self._set_status("升級說明：本復刻版不連線檢查升級"
                             "（自動檢查設定存 qmacro.ini [Upgrade]）。")
        return win

    def show_wqm_info(self):
        """網頁按鍵精靈 WQM 資訊（Step14K A接線，qm_help.WQM）。"""
        if _show_wqm_info is None:
            return self.show_help()
        win = _show_wqm_info(self.root)
        try:
            center_window(win, self.root)
        except Exception:
            pass
        return win

    def open_importer_wizard(self):
        """導入工具嚮導（Step14K A接線：Importer.exe DIALOG
        130/132/133 三步、STRING 103-118）。增加腳本/資料夾/
        移除/全部移除→導入：.Q/.txt 複製到腳本目錄、.qml 到
        lib/；同名照 STRING 114（中止/重試換名/忽略放棄當前，
        注意與主程式導入的「忽略=覆蓋」不同）；寫 Import.log
        （format_import_log）。舊版 .txt 轉換引擎 Syntconv.dll
        無法復刻，.txt 以新腳本封裝（降級明說）。"""
        wizard = IMPORTER_WIZARD or {}
        win = tk.Toplevel(self.root)
        win.title(wizard.get("steps", ("導入工具嚮導",))[0])
        win.configure(bg=COLOR_BG)
        win.geometry("640x460")
        win.minsize(520, 380)  # Step15B
        win.transient(self.root)
        if qm_icons is not None:
            qm_icons.set_window_icon(win, "app")
        tk.Label(win, text=wizard.get("welcome", ""), font=FONT,
                 bg=COLOR_BG, wraplength=600, justify="left").pack(
            anchor="w", padx=12, pady=(10, 2))
        tk.Label(win, text=IMPORTER_STRINGS.get(117, ""), font=FONT_SMALL,
                 bg=COLOR_BG, justify="left").pack(
            anchor="w", padx=12, pady=2)
        # Importer DIALOG 130 群組標題 + STRING 118
        tk.Label(win, text=wizard.get("add_label", "添加需要導入的腳本"),
                 font=FONT_BOLD, bg=COLOR_BG).pack(
                     anchor="w", padx=12, pady=(6, 0))
        tk.Label(win, text=IMPORTER_STRINGS.get(
            118, "按兩下檔可以查看導入前後改動"),
            font=FONT_SMALL, bg=COLOR_BG, fg="#666666").pack(
                anchor="w", padx=12, pady=2)
        listbox = tk.Listbox(win, font=FONT, height=12)
        _imp_scroll = ttk.Scrollbar(win, orient="vertical",
                                    command=listbox.yview)  # Step16 補捲軸
        listbox.configure(yscrollcommand=_imp_scroll.set)
        _imp_scroll.pack(side="right", fill="y", pady=6)
        listbox.pack(fill="both", expand=True, padx=(12, 0), pady=6)
        files = []

        def refresh_list():
            listbox.delete(0, "end")
            for path in files:
                listbox.insert("end", path)

        def view_original(_event=None):
            # STRING 117.2 按兩下檔列表可以直接查看原始檔案
            sel = listbox.curselection()
            if not sel or sel[0] >= len(files):
                return
            path = files[sel[0]]
            try:
                with open(path, "rb") as fh:
                    raw = fh.read(200000)
                text = decode_text(raw) if decode_text else \
                    raw.decode("utf-8", "replace")
            except OSError as exc:
                messagebox.showerror(win.title(), str(exc), parent=win)
                return
            show_text_dialog(win, os.path.basename(path), text)

        listbox.bind("<Double-1>", view_original)

        def add_paths(paths):
            for path in paths:
                if os.path.splitext(path)[1].lower() in \
                        (".txt", ".q", ".qml") and path not in files:
                    files.append(path)
            refresh_list()

        def add_script():
            add_paths(filedialog.askopenfilenames(
                title=wizard.get("buttons", ("增加腳本",))[0],
                filetypes=[("指令檔", "*.txt *.Q"),
                           ("命令庫文件", "*.qml"),
                           ("所有檔案", "*.*")], parent=win) or ())

        def add_folder():
            folder = filedialog.askdirectory(
                title="增加資料夾", parent=win)
            if folder:
                try:
                    names = sorted(os.listdir(folder))
                except OSError as exc:
                    messagebox.showerror(
                        "增加資料夾", "無法讀取資料夾：%s" % exc,
                        parent=win)
                    return
                add_paths([os.path.join(folder, name) for name in names
                           if os.path.isfile(os.path.join(folder, name))])

        def remove_selected():
            if not listbox.curselection():
                messagebox.showinfo(
                    win.title(), "請先選取要移除的檔案。", parent=win)
                return
            for index in reversed(listbox.curselection()):
                files.pop(index)
            refresh_list()

        importing = [False]

        def do_import():
            if importing[0]:
                return
            if not files:
                messagebox.showinfo(
                    win.title(), IMPORTER_STRINGS.get(104, "沒有選擇導入的檔！"),
                    parent=win)
                return
            importing[0] = True
            import_btn.configure(state="disabled")
            win.title(wizard.get("steps", ("", "正在導入"))[1]
                      if len(wizard.get("steps", ())) > 1 else win.title())
            # Importer DIALOG 132 正在導入：progress + %d/%d + log 清單
            progress_frame.pack(fill="x", padx=12, pady=(0, 6),
                                before=bar)
            progress_bar.configure(maximum=max(1, len(files)), value=0)
            progress_label.configure(
                text="%s 0/%d" % (wizard.get("importing", "正在導入"),
                                   len(files)))
            win.update_idletasks()
            started = time.time()
            ok = fail = 0
            log_lines = []
            done_count = [0]

            def _progress(path, note):
                done_count[0] += 1
                progress_bar.configure(value=done_count[0])
                progress_label.configure(
                    text="%s %d/%d" % (
                        wizard.get("importing", "正在導入"),
                        done_count[0], len(files)))
                log_list.insert("end", "%s：%s" % (note, path))
                log_list.see("end")
                win.update_idletasks()
            lib_dir = os.path.join(resource_base_dir(), "lib")
            for path in list(files):
                if not os.path.isfile(path):
                    fail += 1
                    _progress(path, "失敗")
                    messagebox.showerror(
                        win.title(),
                        IMPORTER_STRINGS.get(115, "檔%s不存在！")
                        % os.path.basename(path), parent=win)
                    continue
                ext = os.path.splitext(path)[1].lower()
                folder = lib_dir if ext == ".qml" else self.script_dir
                os.makedirs(folder, exist_ok=True)
                stem = os.path.splitext(os.path.basename(path))[0]
                target = os.path.join(
                    folder, stem + (".qml" if ext == ".qml" else ".Q"))
                if os.path.exists(target):
                    choice = self._ask_importer_exists(win, target)
                    if choice == "abort":
                        break
                    if choice == "ignore":  # Importer 忽略=放棄當前
                        fail += 1
                        _progress(path, "忽略")
                        continue
                    if choice == "retry":
                        target = self._unique_path(
                            folder, stem,
                            ".qml" if ext == ".qml" else ".Q")
                try:
                    if ext == ".txt" and new_script is not None \
                            and save_q is not None:
                        with open(path, "rb") as fh:
                            code = decode_text(fh.read()) \
                                if decode_text else fh.read().decode(
                                    "utf-8", "replace")
                        save_q(new_script(stem, code), target)
                        log_lines.append((1, "ok", path, target))
                    else:
                        shutil.copyfile(path, target)
                        log_lines.append((1, "skip", path))
                    ok += 1
                    _progress(path, "成功")
                except Exception as exc:
                    fail += 1
                    log_lines.append((1, "fail", "%s（%s）" % (path, exc)))
                    _progress(path, "失敗")
            elapsed = int((time.time() - started) * 1000)
            log_path = os.path.join(
                app_base_dir(), wizard.get("log_file", "Import.log"))
            if format_import_log is not None:
                try:
                    with open(log_path, "ab") as fh:
                        fh.write((format_import_log(
                            ";".join(files), self.script_dir, elapsed,
                            ok, fail, log_lines) + "\r\n").encode(
                                "big5", "replace"))
                except OSError:
                    pass
            self.refresh()
            win.title(wizard.get("steps", ("", "", "完成"))[2]
                      if len(wizard.get("steps", ())) > 2 else win.title())
            # Importer DIALOG 133 完成：導入完成 + 查看日誌檔鈕
            done_label.configure(
                text="%s\n成功 %d 條，失敗 %d 條，用時 %d 毫秒\n日誌：%s"
                % (IMPORTER_STRINGS.get(113, "檔導入成功！")
                   if fail == 0 else wizard.get("done", "導入完成"),
                   ok, fail, elapsed, log_path))
            done_frame.pack(fill="x", padx=12, pady=(0, 6), before=bar)
            view_log_btn.configure(
                command=lambda: show_text_dialog(
                    win, wizard.get("view_log", "查看日誌檔"),
                    _read_log(log_path)))
            view_log_btn.configure(state="normal")
            view_log_btn.focus_set()
            importing[0] = False
            import_btn.configure(state="normal")

        def _read_log(path):
            try:
                with open(path, "rb") as fh:
                    return fh.read().decode("big5", "replace")
            except OSError as exc:
                return str(exc)

        # DIALOG 132/133 進度/完成區（導入前隱藏）
        progress_frame = ttk.Frame(win)
        progress_label = tk.Label(progress_frame, font=FONT,
                                  bg=COLOR_BG, text="")
        progress_label.pack(anchor="w")
        progress_bar = ttk.Progressbar(progress_frame, orient="horizontal",
                                       mode="determinate")
        progress_bar.pack(fill="x", pady=2)
        log_list = tk.Listbox(progress_frame, font=FONT_SMALL, height=5)
        log_list.pack(fill="x")
        done_frame = ttk.Frame(win)
        done_label = tk.Label(done_frame, font=FONT, bg=COLOR_BG,
                              justify="left", text="")
        done_label.pack(anchor="w")
        view_log_btn = ttk.Button(
            done_frame, text=wizard.get("view_log", "查看日誌檔"),
            state="disabled")  # 導入完成前無日誌可看（舊版死鈕）
        view_log_btn.pack(anchor="w", pady=4)
        bar = ttk.Frame(win)
        bar.pack(pady=(0, 10))
        buttons = []
        for label, func in zip(
                wizard.get("buttons",
                           ("增加腳本", "增加資料夾", "移除", "全部移除")),
                (add_script, add_folder, remove_selected,
                 lambda: (files.clear(), refresh_list()))):
            btn = ttk.Button(bar, text=label, command=func)
            btn.pack(side="left", padx=4)
            buttons.append(btn)
        import_btn = ttk.Button(bar, text="導入", command=do_import)
        import_btn.pack(side="left", padx=(16, 4))
        cancel_btn = ttk.Button(bar, text="取消", command=win.destroy)
        cancel_btn.pack(side="left", padx=4)
        center_window(win, self.root)
        _dialog_keys(win, [listbox] + buttons + [import_btn, cancel_btn],
                     focus=listbox, on_escape=win.destroy)
        return win

    def _ask_importer_exists(self, parent, target):
        """Importer STRING 114：中止/重試（換名）/忽略（放棄當前）。"""
        win = tk.Toplevel(parent)
        win.title("導入工具嚮導")
        win.configure(bg=COLOR_BG)
        win.transient(parent)
        text = importer_conflict_text(os.path.basename(target)) \
            if importer_conflict_text else "檔案已存在：%s" % target
        tk.Label(win, font=FONT, bg=COLOR_BG, justify="left",
                 text=text).pack(padx=16, pady=14)
        result = {"choice": "abort"}
        bar = ttk.Frame(win, bg=COLOR_BG)
        bar.pack(pady=(0, 12))
        buttons = []
        for label, value in (("中止", "abort"), ("重試", "retry"),
                             ("忽略", "ignore")):
            btn = ttk.Button(
                bar, text=label, width=10,
                command=lambda v=value: (result.update(choice=v),
                                         win.destroy()))
            btn.pack(side="left", padx=6)
            buttons.append(btn)
        center_window(win, parent)
        _dialog_keys(win, buttons, focus=buttons[0],
                     on_escape=win.destroy)
        win.grab_set()
        parent.wait_window(win)
        return result["choice"]

    def show_about(self):
        # Step11 E 接線：關於對話框（DIALOG 100，qm_help.show_about）
        if _show_about_dialog is not None:
            win = _show_about_dialog(self.root)
            try:
                center_window(win, self.root)
            except Exception:
                pass
            return win
        return self._show_about_fallback()

    def _show_about_fallback(self):
        # DIALOG 100 關於：版本/版權所有/按鍵精靈網站/兄弟軟體官網/確定
        win = tk.Toplevel(self.root)
        win.title("關於")
        win.configure(bg=COLOR_BG)
        win.transient(self.root)
        win.resizable(False, False)
        if qm_icons is not None:
            qm_icons.set_window_icon(win, "app")
        head = tk.Frame(win, bg=COLOR_BG)
        head.pack(fill="x", padx=16, pady=(14, 6))
        img = self._icon("app")
        if img is not None:
            tk.Label(head, image=img, bg=COLOR_BG).pack(side="left", padx=(0, 10))
        tk.Label(head, text="按鍵精靈9 — Python 復刻版 Step16",
                 font=FONT_BOLD, bg=COLOR_BG).pack(side="left")
        tk.Label(win, text="版本：9.51.11790（原版參考）/ Python 復刻 Step16",
                 font=FONT, bg=COLOR_BG).pack(anchor="w", padx=16, pady=3)
        if _build_time_text is not None:
            # 清單17：建置時間標記（使用者追加辨識功能，非原版）
            tk.Label(win, text=_build_time_text(), font=FONT,
                     bg=COLOR_BG).pack(anchor="w", padx=16, pady=3)
        tk.Label(win, text="版權所有  (C) 2001-2012  兄弟軟體  保留所有權利",
                 font=FONT, bg=COLOR_BG).pack(anchor="w", padx=16, pady=3)
        for label, text, url in (
                ("按鍵精靈網站：", "tw.vrbrothers.com/qmacro", OFFICIAL_URL),
                ("兄弟軟體官網：", "www.vrbrothers.com",
                 "http://www.vrbrothers.com")):
            row = tk.Frame(win, bg=COLOR_BG)
            row.pack(anchor="w", padx=16, pady=3)
            tk.Label(row, text=label, font=FONT, bg=COLOR_BG).pack(side="left")
            link = tk.Label(row, text=text, font=FONT, bg=COLOR_BG,
                            fg="#0645ad", cursor="hand2")
            link.pack(side="left")
            link.bind("<Button-1>",
                      lambda _e, u=url: webbrowser.open(u))
        tk.Label(win, text="本復刻版為學習與相容用途，與原作者無關；"
                           "UI icon 由原版靜態導出，腳本與原版 .Q 通用。",
                 font=FONT_SMALL, bg=COLOR_BG, fg="#555555",
                 wraplength=380, justify="left").pack(
                     anchor="w", padx=16, pady=(8, 4))
        ok_btn = ttk.Button(win, text="確定", width=12,
                            command=win.destroy)
        ok_btn.pack(anchor="e", padx=16, pady=12)
        center_window(win, self.root)
        _dialog_keys(win, [ok_btn], focus=ok_btn,
                     on_escape=win.destroy, on_return=win.destroy)
        return win

    def _stop_tool_windows(self):
        """停抓抓跟隨/找圖測試與錄製 hook（含編輯器內開啟者）。

        掃主視窗全部子視窗：有 following 的是抓抓、有 recording 的是
        錄製。錄製直接停 hook，不走其 _close 的保存詢問（整個關閉不
        應再彈窗/開編輯器）；抓抓走其 _close 解除全域綁定並銷毀。"""
        windows = list(getattr(self, "_tool_windows", []))
        stack = []
        try:
            stack = list(self.root.winfo_children())
        except Exception:
            pass
        while stack:
            win = stack.pop()
            if win not in windows:
                windows.append(win)
            try:
                stack.extend(win.winfo_children())
            except Exception:
                pass
        for win in windows:
            if not _widget_alive(win):
                continue
            if getattr(win, "recording", False) or \
                    getattr(win, "recorder", None) is not None:
                try:
                    win._stop()   # RecorderWindow：停 hook 執行緒
                except Exception:
                    recorder = getattr(win, "recorder", None)
                    if recorder is not None:
                        try:
                            recorder.stop()
                        except Exception:
                            pass
                try:
                    win.recording = False
                except Exception:
                    pass
            if hasattr(win, "following"):
                try:
                    win.following = False
                    win._test_running = False
                except Exception:
                    pass
                try:
                    win._close()   # PickerWindow：解綁＋銷毀，停跟隨
                except Exception:
                    pass
        self._tool_windows = []

    def _close(self):
        """整個關閉＝停止全部腳本（Step13，chang 實測）。

        WM_DELETE_WINDOW、檔案選單「退出」、托盤 MENU 250 id=32859
        「關閉按鍵精靈」（evidence/decompile/main_dialogs.txt）皆走
        此路徑。順序：先封鎖再啟動＋取消定時/自動保存、停熱鍵監聽
        與托盤（join 等圖示移除）、停抓抓/錄製、停全部運行中腳本與
        編輯器調試中腳本（engine.stop 含 BeginThread 子執行緒）並
        join 限時等待（期間 pump GUI 讓 bridge 處理收尾請求、反覆
        重送 stop），最後才 bridge.close()+destroy。舊版不 join 且
        不停編輯器/錄製/抓抓，卡在 MessageBox 等待的引擎執行緒在
        bridge 關閉後永遠殘留。"""
        if getattr(self, "_closing", False):
            return
        self._closing = True
        try:
            self._save_settings()  # 視窗位置/ActiveTab 寫回 qmacro.ini
        except Exception:
            pass
        if getattr(self, "_shield", None) is not None:
            self._shield.mark_clean_exit()   # Step13 神盾看門狗不重啟
        for entry in list(self.schedules):
            if entry.get("after_id"):
                try:
                    self.root.after_cancel(entry["after_id"])
                except tk.TclError:
                    pass
        self.schedules.clear()
        if getattr(self, "_autosave_after_id", None):
            try:
                self.root.after_cancel(self._autosave_after_id)
            except tk.TclError:
                pass
            self._autosave_after_id = None
        # 熱鍵先停，避免關閉過程中又被熱鍵啟動腳本
        if getattr(self, "_hotkey_poll_id", None):
            try:
                self.root.after_cancel(self._hotkey_poll_id)
            except tk.TclError:
                pass
            self._hotkey_poll_id = None
        extra_threads = []
        if self.hotkeys is not None:
            if listener_threads is not None:
                extra_threads.extend(listener_threads(self.hotkeys))
            try:
                self.hotkeys.unregister_all()
            except Exception:
                pass
            try:
                self.hotkeys.stop()
            except Exception:
                pass
            self.hotkeys = None
        self._hotkey_actions = {}
        # 托盤圖示移除：stop 送 WM_CLOSE，訊息迴圈 finally NIM_DELETE，
        # join 等它完成再往下，避免圖示殘留
        if getattr(self, "tray", None) is not None:
            tray_threads = (listener_threads(self.tray)
                            if listener_threads is not None else [])
            try:
                self.tray.stop()
            except Exception:
                pass
            self.tray = None
            if join_threads is not None:
                join_threads(tray_threads, timeout=1.0)
        self._stop_tool_windows()
        # 全部運行中腳本＋編輯器調試中腳本，一併停止並等待
        pairs = []
        for info in list(self.running.values()):
            pairs.append((info.get("engine"), info.get("thread"),
                          info.get("stop_flag")))
        for editor in list(getattr(self, "_editors", [])):
            if not _widget_alive(editor):
                continue
            try:
                editor.stop_run(_beep=False)   # 關閉程式不發音
            except Exception:
                pass
            pairs.append((getattr(editor, "engine", None),
                          getattr(editor, "_run_thread", None), None))
        for thread, state in list(getattr(self, "_bg_threads", [])):
            if isinstance(state, dict):
                state["cancelled"] = True
            extra_threads.append(thread)
        self._bg_threads = []
        if shutdown_engine_threads is not None:
            shutdown_engine_threads(pairs, pump=self.root.update,
                                    extra_threads=extra_threads)
        else:   # qm_runner 載入失敗的退路：至少送停止並限時 join
            self.stop_all()
            deadline = time.monotonic() + 3.0
            for _engine, thread, _flag in pairs:
                if thread is not None:
                    thread.join(timeout=max(0.0, deadline - time.monotonic()))
        self.running.clear()
        for editor in list(getattr(self, "_editors", [])):
            bridge = getattr(editor, "bridge", None)
            if bridge is not None:
                try:
                    bridge.close()
                except Exception:
                    pass
        self.bridge.close()
        self.root.destroy()


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    root = tk.Tk()
    try:
        ttk.Style(root).theme_use("clam")
    except tk.TclError:
        pass
    # 清單54 小精靈 exe 模式：native 模板提取酬載後以
    # QM9.exe --elf <提取目錄> 啟動，直接開小精靈視窗不開主視窗。
    if argv[:1] == ["--elf"] and len(argv) > 1:
        from qm_runner import RunnerWindow
        elf_dir = os.path.abspath(argv[1])
        RunnerWindow(root, os.path.join(elf_dir, "腳本.Q"))
    else:
        MainWindow(root)
    center_window(root)
    root.mainloop()
    if force_exit_if_residual is not None:
        force_exit_if_residual()   # 關閉後無殘留執行緒（Step13）
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
