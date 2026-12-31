# -*- coding: utf-8 -*-
"""按鍵精靈9 Python 復刻版 Step7 — 腳本編輯器（繁體中文、純 tkinter、原版 icon）。

Step7 編輯器功能補齊（證據 evidence/decompile/main_dialogs.txt）：
- 讀 qmacro.ini 腳本格式設定（DIALOG 238 腳本格式分區）：編輯器字體、
  普通視圖代碼顏色（類別照 STRING 62244）、自動保存間隔（分鐘）、
  打開自動補全、自動縮進時去除空行、導出批注檔。ini 鍵名為本復刻版
  約定（原版鍵名無證據，推定）：auto_save_interval/editor_autocomplete/
  editor_strip_blank/export_annotation（主視窗 Step6 已寫入）、
  editor_font_family/editor_font_size、normal_color_<類別>。
- 循環一段時間（DIALOG 136）：屬性表單/屬性樹/調試運行支援 Type=2，
  Number=秒（與主視窗一致，推定對映）。
- 自動縮進（STRING 61892/62215，熱鍵 F4）、智慧糾錯（STRING
  61892/62216/62217/62218，糾錯規則為推定）、Ctrl+滑鼠左鍵跳轉
  GOTO/CALL 目標（STRING 61892）、調試熱鍵 F5（STRING 32997）。
- 界面設計器右鍵照 MENU 473（剪下/複製/粘帖/刪除/置於頂層/置於底層/
  鎖定/解鎖，見 qm_designer.py）。


Step6 照反編譯證據對齊（evidence/decompile/main_dialogs.txt）：
- 普通視圖右鍵 MENU 158（語句下移/上移/刪除/剪下/複製/貼上/列印）、
  普通行號區右鍵 MENU 139（同上＋設置中斷點）、原始檔案右鍵 MENU 214
  （選擇所有/剪下/複製/貼上/復原/重做/全部展開/全部折疊/批註/查找/
  查找並替換/列印）
- 跳轉到行 DIALOG 573（Ctrl+G）、批註 DIALOG 375＋annotation.xml 高亮色、
  附件面板 DIALOG 207、VB Script生成器 DIALOG 202＋STRING 61937 清單、
  錄製選項 MENU 159（錄製按鈕右鍵勾選）

Step3 新增：普通視圖雙擊參數表單編輯回寫、程式碼補全下拉
（Ctrl+Space＋輸入自動提示）、斷點調試（行號區紅點、繼續/單步/停止、
變數監視面板；引擎 API 以 getattr 容錯呼叫）、書籤（Ctrl+F2/F2）、
Sub/Function/Event 區塊折疊。

版面照原版 9 版編輯器（證據圖 editor2/editor1）：
- 頂部大 icon 工具列（原版 icon 圖＋文字在下，image/）：
  新建/打開/保存/保存退出/調試/錄製/抓抓/發佈/資源庫/學習中心
- 左 icon 直欄：腳本/界面/附件/腳本屬性，切換左側面板
  （界面切換為 qm_designer 界面設計器全寬顯示）
- 腳本面板：基本命令（六區連續捲動表單，右側細捲軸，標題可收合）/全部命令（搜索+命令庫樹+底部插入）
- 中央：普通/原始檔案 分頁＋搜索副程式；普通視圖以 qm_translate 逐行中文渲染
  （循環/條件紫、鍵盤/滑鼠/延時藍、註釋綠、其他黑），雙擊跳原始檔案對應行
- 右：腳本屬性 屬性樹（基本/熱鍵/運行/其他，雙擊編輯）＋腳本說明分頁
- 底部：幫助（目前命令說明，資料來自 qm_help 若存在）/調試輸出
- 保存時自動備份到 QMScript/自動備份/自動備份NN.bak 輪替 5 份
- 資源庫視窗：列 lib/*.qml 與函數，插入 Import 與呼叫範例
"""
import configparser
import os
import re
import shutil
import subprocess  # Step16B 導出命令庫開資料夾（STRING 62324）
import sys
import tempfile
import threading
import time

import tkinter as tk
import tkinter.font as tkfont
from tkinter import ttk, messagebox, filedialog, simpledialog

from qm_tools import (FONT, FONT_SMALL, FONT_BOLD, CODE_FONT, COLOR_BG,
                      COLOR_PANEL, COLOR_BLUE, UiBridge, HotkeyCapture,
                      UserVarPanel, PickerWindow, RecorderWindow,
                      parse_uservars_safe, center_window, show_text_dialog,
                      hotkey_display)

try:
    from qm_tools import make_package, build_elf_package, export_qmn
except Exception:
    make_package = build_elf_package = None
    export_qmn = None
try:
    import qm_shield   # Step13 神盾（用戶態降級，見 qm_shield.py）
except Exception:
    qm_shield = None
try:
    # 清單15E 原版提示音（Beep 頻率表/開關讀取，證據見 qm_win32）
    from qm_win32 import hotkey_beep, read_hotkey_beep
except Exception:
    hotkey_beep = read_hotkey_beep = None

IMPORT_ERRORS = []
try:
    from qm_commands import COMMAND_TREE
except Exception as _e:
    IMPORT_ERRORS.append("qm_commands 載入失敗：%s" % _e)
    COMMAND_TREE = []
try:
    from qm_engine import QMEngine, QMError, check_syntax, SYNTAX_KEYWORDS
except Exception as _e:
    IMPORT_ERRORS.append("qm_engine 載入失敗：%s" % _e)
    QMEngine = QMError = check_syntax = None
    SYNTAX_KEYWORDS = ()
try:
    from qm_script import (save_q, load_q, new_script, parse_key, vk_name,
                           highlight_spans, outline_blocks,
                           annotation_spans, SYNTAX_COLORS,
                           COMMAND_ONLY_KEYWORDS, load_annotation_colors,
                           load_qmacro_ini, qmacro_hotkeys, qmacro_state,
                           save_qmacro_ini, qmacro_window_rect,
                           migrate_legacy_qmacro_py,
                           qmacro_external_tools, expand_qmacro_path,
                           QMACRO_CUSTOM_SECTION,
                           QMACRO_CUSTOM_ANNOTATION_SECTION,
                           QMACRO_CUSTOM_TOOLS_SECTION,
                           ATTACH_VIEW_MODES)
except Exception as _e:
    IMPORT_ERRORS.append("qm_script 載入失敗：%s" % _e)
    save_q = load_q = new_script = parse_key = vk_name = None
    highlight_spans = outline_blocks = annotation_spans = None
    SYNTAX_COLORS = {"keyword": "#0000ff", "string": "#a9a9a9",
                     "comment": "#006400"}
    COMMAND_ONLY_KEYWORDS = ("Preserve", "UBound", "Randomize", "Replace")
    load_qmacro_ini = qmacro_hotkeys = qmacro_state = None
    save_qmacro_ini = qmacro_window_rect = None
    migrate_legacy_qmacro_py = None
    qmacro_external_tools = expand_qmacro_path = None
    QMACRO_CUSTOM_SECTION = "QM9Python"
    QMACRO_CUSTOM_ANNOTATION_SECTION = "QM9PythonAnnotation"
    QMACRO_CUSTOM_TOOLS_SECTION = "QM9PythonTools"
    ATTACH_VIEW_MODES = ("大圖示", "小圖示", "列表", "詳細資訊")

    def load_annotation_colors(path=None):
        return [("變量（推薦顏色）", "#ff00ff")]
try:
    from qm_translate import translate_line, parse_editable, build_editable
except Exception as _e:
    IMPORT_ERRORS.append("qm_translate 載入失敗：%s" % _e)

    def translate_line(line):
        return (line or "").strip(), "other"

    def parse_editable(line):
        return None

    def build_editable(spec, values):
        raise ValueError("qm_translate 未載入")
try:
    from qm_designer import (DesignerPanel, has_design, show_setup_form,
                             prepare_run_code, apply_design)
except Exception as _e:
    IMPORT_ERRORS.append("qm_designer 載入失敗：%s" % _e)
    DesignerPanel = None
    has_design = lambda qs: False
    show_setup_form = prepare_run_code = apply_design = None
try:
    from qm_plugins import (plugin_ui_categories, plugin_ui_methods,
                            plugin_ui_commands)
except Exception as _e:
    IMPORT_ERRORS.append("qm_plugins 載入失敗：%s" % _e)
    plugin_ui_categories = plugin_ui_methods = plugin_ui_commands = None
try:
    import qm_help
except Exception:
    qm_help = None        # 另一代理產生中，缺檔時用內建通用說明
try:
    from qm_icons import get_icon, set_window_icon
except Exception:
    def get_icon(name, master=None, scale=None):
        return None

    def set_window_icon(window, name="app"):
        return False

GREEN = "#1faa59"


def _dialog_keys(win, widgets=(), focus=None, on_escape=None,
                 on_return=None):
    """Step14 工人C：對話框 tab 順序/預設焦點/Enter/Esc 統一接線
    （同主視窗；Win32 DIALOG 模板控件序即 tab 序）。"""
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
GREEN_DARK = "#14804a"
GREEN_LIGHT = "#dff3e6"
HEADER_BG = "#cfe8d8"

# Step5：編輯器主題跟隨主視窗設定（qmacro.ini [General] theme）
# Step15：exe 執行時設定在 exe 旁（非 _MEIPASS 暫存），同主視窗。
def _app_base_dir():
    if getattr(sys, "frozen", False) or getattr(sys, "_MEIPASS", None):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


CONFIG_PATH = os.path.join(_app_base_dir(), "qmacro.ini")  # 清單18 唯一設定檔
_THEMES = {
    "green": {"main": "#1faa59", "dark": "#14804a",
              "light": "#dff3e6", "header": "#cfe8d8"},
    "blue": {"main": "#2e7fb8", "dark": "#1d5f8a",
             "light": "#d9ecf7", "header": "#c4dff0"},
}
THEME_NAME = "green"

# Step6 批註高亮色；Step14K D25 改 qm_script.load_annotation_colors
# （九色唯一真相、屬性換序可解析）；有 annotation.xml 照其九色。
ANNOTATION_COLORS = load_annotation_colors(os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "annotation.xml"))

# Step6 VB Script生成器（DIALOG 202）第二步清單：原版 STRING 61937 原文
# 分段：定義變數/定義陣列變數、常量、字串/時間/數學函數、算術/邏輯/比較運算子
VBS_GENERATOR_ITEMS = {
    "定義一個變數": ["定義變數", "定義陣列變數"],
    "查看常用的常量": ["回車符(vbCr)", "回車分行符號(VbCrLf)",
                       "真值(vbTrue)", "假值(vbFalse)"],
    "使用系統內置的函數": [
        "=====字串函數類======", "得到ASCII碼Asc(x)", "從ASCII碼得到字元Chr(x)",
        "查找字串InStr(串,子串)", "轉換為小寫LCase(x)", "取左子串Left(串,長度)",
        "取字串長度Len(x)", "替換子串Replace(串,子串,替換串)",
        "取右子串Right(串,長度)", "串比較StrComp(串1,串2)",
        "轉換為大寫UCase(x)", "=====時間函數類=====", "得到當前時間Date",
        "得到兩個時間之差(秒)DateDiff(時間1,時間2)", "得到時間中的日期Day(x)",
        "得到時間中的小時Hour(x)", "得到時間中的分鐘Minute(x)",
        "得到時間中的秒Second(x)", "得到從0點以來的秒數Timer",
        "=====數學函數類=====", "絕對值Abs(x)", "余弦函數Cos(x)",
        "指數函數Exp(x)", "十六進位字串Hex(x)", "取整函數Int(x)",
        "對數函數Log(x)", "0到1之間的亂數Rnd(種子)", "取符號函數Sgn(x)",
        "正弦函數Sin(x)", "平方根函數Sqr(x)", "正切函數Tan(x)"],
    "使用系統內置運算子": [
        "=====算術運算子=====", "加法(x+y)", "減法(x-y)", "乘法(x*y)",
        "除法(x/y)", "整數除法(x\\y)", "取餘數(x Mod y)", "開方(x ^ y)",
        "字元串連接(x&y)", "=====邏輯運算子=====", "邏輯或(x Or y)",
        "邏輯與(x And y)", "邏輯非(Not x)", "邏輯異或(x Xor y)",
        "邏輯等價(x Equ y)", "======比較運算子=====", "大於(x>y)",
        "小於(x<y)", "大於等於(x>=y)", "小於等於(x<=y)", "等於(x=y)",
        "不等於(x<>y)"],
}
VBS_GENERATOR_HELP = (
    "按照步驟標示，依次選擇和填寫有關內容，然後點擊“生成”\n\n"
    "生成結果是一條VB Script語句或者一個運算式\n\n"
    "如果要用運算式進行條件判斷或循環，請在“控制命令”中找相應功能\n\n"
    "如果要用變數控制滑鼠或顏色查找等，請用“調用標準庫函數”功能")


def _config_data():
    """讀唯一設定檔 qmacro.ini（先遷移舊 qmacro_py.ini）。"""
    if migrate_legacy_qmacro_py is not None:
        try:
            migrate_legacy_qmacro_py(CONFIG_PATH)
        except Exception:
            pass
    if load_qmacro_ini is not None:
        return load_qmacro_ini(CONFIG_PATH)
    return {}


def _read_config():
    # 相容舊呼叫：回傳 configparser 形式（批註鍵大小寫保留）
    parser = configparser.RawConfigParser(strict=False)
    parser.optionxform = str
    for sec, items in _config_data().items():
        if sec and not parser.has_section(sec):
            parser.add_section(sec)
        for key, value in (items or {}).items():
            if sec:
                parser.set(sec, key, str(value))
    return parser


def _annotation_key(content):
    """批註內容→ini 鍵（Step14K D24）：base64url 編碼，內容含
    =/:/% 或大小寫皆不壞；舊版明文鍵讀取相容。"""
    import base64
    return "ann_" + base64.urlsafe_b64encode(
        str(content).encode("utf-8")).decode("ascii").rstrip("=")


def _annotation_content(key):
    if key.startswith("ann_"):
        import base64
        raw = key[4:]
        try:
            return base64.urlsafe_b64decode(
                raw + "=" * (-len(raw) % 4)).decode("utf-8")
        except Exception:
            return key
    return key


def _config_get(key, default=""):
    data = _config_data()
    # 自創鍵優先 [QM9Python]，其餘區段次之
    ordered = sorted(data.items(),
                     key=lambda kv: kv[0].lower()
                     != QMACRO_CUSTOM_SECTION.lower())
    for _sec, items in ordered:
        for k, v in (items or {}).items():
            if k.lower() == key.lower():
                return v
    return default


def _config_set(key, value):
    """寫自創鍵到 qmacro.ini [QM9Python]；等於預設時修剪，
    全預設不產生檔案（清單18）。"""
    if save_qmacro_ini is None:
        return False
    try:
        data = _config_data()
        data.setdefault(QMACRO_CUSTOM_SECTION, {})[key] = str(value)
        save_qmacro_ini(CONFIG_PATH, data)
        return True
    except OSError:
        return False


def _apply_editor_theme():
    """讀 qmacro.ini theme（green/blue/綠/藍/0/1 皆可），套用到模組色票。"""
    global GREEN, GREEN_DARK, GREEN_LIGHT, HEADER_BG, THEME_NAME
    raw = str(_config_get("theme", "blue")).strip().lower()  # 主視窗預設藍
    THEME_NAME = "blue" if raw in ("blue", "藍", "藍色", "1") else "green"
    theme = _THEMES[THEME_NAME]
    GREEN, GREEN_DARK = theme["main"], theme["dark"]
    GREEN_LIGHT, HEADER_BG = theme["light"], theme["header"]
    return THEME_NAME


# Step7 腳本格式設定（DIALOG 238）：普通視圖顏色類別照 STRING 62244 原文
# 「語句錯誤,注釋,自定義變數,調用/滑鼠/鍵盤,標準文本,腳本停止/VBS執行塊,
#   判斷,跳轉,標記,循環,其它控制,副程式/函數」
NORMAL_COLOR_CATEGORIES = (
    ("error", "語句錯誤"), ("comment", "注釋"), ("variable", "自定義變數"),
    ("call", "調用/滑鼠/鍵盤"), ("text", "標準文本"),
    ("stop", "腳本停止/VBS執行塊"), ("condition", "判斷"),
    ("jump", "跳轉"), ("label", "標記"), ("loop", "循環"),
    ("control", "其它控制"), ("sub", "副程式/函數"),
)
# 普通視圖既有 tag 對映到 STRING 62244 類別（延時歸調用類為推定）
_NORMAL_TAG_CATEGORY = {"loop": "loop", "condition": "condition",
                        "keyboard": "call", "mouse": "call",
                        "delay": "call", "comment": "comment",
                        "other": "text"}
_NORMAL_COLOR_DEFAULTS = {"loop": "#c000c0", "condition": "#c000c0",
                          "keyboard": "#0099ff", "mouse": "#0099ff",
                          "delay": "#0099ff", "comment": "#008000",
                          "other": "#0099ff"}  # editor_mouse PIL blue core (0,153,255)


def _config_bool(key, default):
    raw = str(_config_get(key, "")).strip().lower()
    if raw in ("1", "true", "yes", "on"):
        return True
    if raw in ("0", "false", "no", "off"):
        return False
    return default


def _valid_color(value):
    value = str(value or "").strip()
    if re.match(r"^#[0-9a-fA-F]{6}$", value):
        return value.lower()
    if re.match(r"^[0-9a-fA-F]{6}$", value):
        return "#" + value.lower()
    return None


def load_editor_settings():
    """讀 qmacro.ini 腳本格式設定（DIALOG 238）。

    回傳 dict：font_family/font_size、normal_colors{tag:color}、
    auto_save_interval（分鐘，0=關）、autocomplete、strip_blank、
    export_annotation。鍵名為本復刻版約定（推定），容錯多種寫法。
    """
    family = str(_config_get("editor_font_family", "")).strip()
    size_raw = str(_config_get("editor_font_size", "")).strip()
    if not family:      # 原版鍵 TextViewFont / 舊 editor_font
        combined = str(_config_get("TextViewFont", "")
                       or _config_get("editor_font", "")).strip()
        if combined:
            parts = [s.strip() for s in combined.replace(";", ",").split(",")]
            family = parts[0]
            if len(parts) > 1 and not size_raw:
                size_raw = parts[1]
    try:
        size = int(float(size_raw)) if size_raw else CODE_FONT[1]
    except ValueError:
        size = CODE_FONT[1]
    size = max(6, min(48, size))
    colors = dict(_NORMAL_COLOR_DEFAULTS)
    # 原版 [MacroViewSentenceColors] SentenceColorType0..11
    _sentence = {}
    for _i, _cat in enumerate(("error", "comment", "uservar", "call",
                               "text", "stop", "condition", "jump",
                               "label", "loop", "control", "sub")):
        _c = _valid_color(_config_get("SentenceColorType%d" % _i, ""))
        if _c:
            _sentence[_cat] = _c
    for tag, category in _NORMAL_TAG_CATEGORY.items():
        if category in _sentence:
            colors[tag] = _sentence[category]
        for key in ("normal_color_" + tag, "normal_color_" + category,
                    "color_" + tag, "editor_color_" + category):
            color = _valid_color(_config_get(key, ""))
            if color:
                colors[tag] = color
                break
    try:
        interval = max(0, int(float(
            _config_get("TempBackupMacroFileInterval", "")
            or _config_get("auto_save_interval", "0") or 0)))
    except ValueError:
        interval = 0
    return {
        "font_family": family or CODE_FONT[0],
        "font_size": size,
        "normal_colors": colors,
        "auto_save_interval": interval,
        "autocomplete": _config_bool("editor_autocomplete", True),
        "strip_blank": _config_bool(
            "BlankLineAutoDel",
            _config_bool("editor_strip_blank", False)),
        "export_annotation": _config_bool(
            "ExportCommentsFile",
            _config_bool("export_annotation", False)),
    }


# ------------------------------------------------------------ 清單37B
# 新版（2014.02）編輯器功能，證據 anjian9_evidence/newver/REPORT.md
# 第6項：快速引導（STRING 32822）、新建腳本嚮導、同字高亮、
# 標準/精簡兩種布局模式、拖放多腳本匯入、附件縮略圖。
# 引導文字/嚮導範本內容無原版證據，屬本復刻版追加（推定明標），
# 範本只用既有命令語法（範例腳本/QMScript 與插入命令格式證實）。

EDITOR_LAYOUTS = ("standard", "compact")
EDITOR_LAYOUT_LABELS = {"standard": "標準布局", "compact": "精簡布局"}


def layout_from_config(value):
    """qmacro.ini editor_layout 值 → standard/compact（壞值回標準）。"""
    raw = str(value or "").strip().lower()
    if raw in ("compact", "精簡", "精簡布局", "1"):
        return "compact"
    return "standard"


# 新建腳本嚮導類型：(key, 名稱, 說明, 範本碼；{name} 代入腳本名)
WIZARD_SCRIPT_TYPES = (
    ("blank", "空白腳本", "不預置任何命令，從零開始寫。", ""),
    ("basic", "基本操作範本",
     "移動滑鼠、點擊、按鍵與延時的起手式。",
     "// {name}\n"
     "MoveTo 100, 100\n"
     "LeftClick 1\n"
     "Delay 500\n"
     "KeyPress \"F1\", 1\n"),
    ("loop", "循環範本",
     "For 循環重複執行一段動作（次數與延時可改）。",
     "// {name}\n"
     "For i = 1 To 10\n"
     "    TracePrint \"第\" & i & \"次\"\n"
     "    Delay 1000\n"
     "Next\n"),
    ("findcolor", "找圖找色範本",
     "FindColor 找色，找到後點擊該座標（顏色/範圍可改）。",
     "// {name}\n"
     "FindColor 0, 0, 1024, 768, \"0000FF\", intX, intY\n"
     "If intX > -1 Then\n"
     "    MoveTo intX, intY\n"
     "    LeftClick 1\n"
     "End If\n"),
    ("sub", "子程序範本",
     "Sub 子程序＋Call 呼叫，把重複動作包起來。",
     "// {name}\n"
     "Call 主流程()\n"
     "Sub 主流程()\n"
     "    TracePrint \"開始執行\"\n"
     "    Delay 500\n"
     "End Sub\n"),
)


def wizard_template(type_key, name=""):
    """嚮導類型 → 範本碼（未知類型回空白）。"""
    for key, _label, _desc, code in WIZARD_SCRIPT_TYPES:
        if key == type_key:
            return code.replace("{name}", str(name or "我的腳本"))
    return ""


def same_word_spans(code, word, limit=500):
    """同字高亮：word 在 code 中的所有出現位置 [(start, end), ...]。

    識別字（英數底線）以全詞比對（不含前後識別字元，大小寫不敏感，
    VB 慣例）；其餘（中文/符號）以子字串比對。含換行或過長回 []。"""
    code = str(code or "")
    word = str(word or "")
    if not word or "\n" in word or len(word) > 64 or not code:
        return []
    spans = []
    if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", word):
        pattern = re.compile(r"(?<![A-Za-z0-9_])%s(?![A-Za-z0-9_])"
                             % re.escape(word), re.I)
        for match in pattern.finditer(code):
            spans.append((match.start(), match.end()))
            if len(spans) >= limit:
                break
    else:
        start = 0
        while len(spans) < limit:
            index = code.find(word, start)
            if index < 0:
                break
            spans.append((index, index + len(word)))
            start = index + max(1, len(word))
    return spans


def parse_drop_paths(data):
    """拖放資料 → 路徑清單。支援 tkdnd %D（大括號包住含空白路徑）、
    換行分隔、file:// URI（百分號解碼）。純解析，不檢查檔案存在。"""
    if isinstance(data, (list, tuple)):
        raw = [str(item) for item in data]
    else:
        text = str(data or "")
        raw = []
        index = 0
        while index < len(text):
            char = text[index]
            if char in " \t\r\n":
                index += 1
            elif char == "{":
                end = text.find("}", index + 1)
                if end < 0:
                    raw.append(text[index + 1:])
                    break
                raw.append(text[index + 1:end])
                index = end + 1
            else:
                end = index
                while end < len(text) and text[end] not in " \t\r\n":
                    end += 1
                raw.append(text[index:end])
                index = end
    paths = []
    for item in raw:
        item = item.strip().strip('"')
        if not item:
            continue
        if item.lower().startswith("file://"):
            from urllib.parse import unquote, urlparse
            parsed = urlparse(item)
            item = unquote(parsed.path or "")
            if parsed.netloc and parsed.netloc not in ("", "localhost"):
                item = "//" + parsed.netloc + item
            if re.match(r"^/[A-Za-z]:/", item):
                item = item[1:]
        if item:
            paths.append(item)
    return paths


def filter_script_paths(paths):
    """只留 .Q/.Qe 腳本路徑、去重複（大小寫不敏感）保序。"""
    seen = set()
    out = []
    for path in paths or []:
        path = str(path or "").strip()
        if not path.lower().endswith((".q", ".qe")):
            continue
        key = os.path.normcase(os.path.abspath(path))
        if key in seen:
            continue
        seen.add(key)
        out.append(path)
    return out


# 快速引導步驟：(標題, 說明, EditorWindow 方法名或 None)
QUICK_GUIDE_STEPS = (
    ("1. 新建腳本", "用新建腳本嚮導選類型、名稱與啟動熱鍵，"
     "或按工具列「新建」開空白腳本。", "open_new_script_wizard"),
    ("2. 插入命令", "左側「基本命令」表單選好參數按「插入」，"
     "或「全部命令」搜尋命令；中央普通視圖逐行中文顯示。",
     None),
    ("3. 錄製動作", "按工具列「錄製」錄滑鼠鍵盤動作，"
     "可暫停/繼續，保存後插入目前游標位置。", "open_recorder"),
    ("4. 抓點抓圖", "按工具列「抓抓」取座標與顏色，"
     "供找圖找色命令使用。", "open_picker"),
    ("5. 調試運行", "按工具列「調試」或 F5 試跑，"
     "底部看調試輸出，右側改啟動熱鍵等腳本屬性。", "debug_run"),
    ("6. 保存腳本", "Ctrl+S 保存；保存後回主視窗勾選「有效」，"
     "按啟動熱鍵即可運行。", "save"),
)


def _config_set_or_clear(key, value, default):
    """寫自創鍵到 qmacro.ini [QM9Python]；等於預設時移除鍵
    （清單18 懶寫入：全預設不產生檔案）。"""
    if save_qmacro_ini is None:
        return False
    try:
        data = _config_data()
        section = None
        for sec in data:
            if sec.lower() == QMACRO_CUSTOM_SECTION.lower():
                section = sec
                break
        if section is None:
            section = QMACRO_CUSTOM_SECTION
            data[section] = {}
        for old in [k for k in data[section] if k.lower() == key.lower()]:
            del data[section][old]
        if str(value) != str(default):
            data[section][key] = str(value)
        if not data[section]:
            del data[section]
        save_qmacro_ini(CONFIG_PATH, data)
        return True
    except OSError:
        return False


def _send_to_trash(path):
    """把檔案放入回收站（whatsnew 9.50）。成功回 True，不直接永久刪除。

    Windows 用 SHFileOperationW FOF_ALLOWUNDO；Linux 移到
    ~/.local/share/Trash/files（同名加序號）；macOS 移到 ~/.Trash。
    """
    try:
        import sys as _sys
        if _sys.platform == "win32":
            import ctypes
            from ctypes import wintypes

            class _SHFILEOPSTRUCTW(ctypes.Structure):
                _fields_ = [("hwnd", wintypes.HWND),
                            ("wFunc", wintypes.UINT),
                            ("pFrom", wintypes.LPCWSTR),
                            ("pTo", wintypes.LPCWSTR),
                            ("fFlags", wintypes.WORD),
                            ("fAnyOperationsAborted", wintypes.BOOL),
                            ("hNameMappings", ctypes.c_void_p),
                            ("lpszProgressTitle", wintypes.LPCWSTR)]
            op = _SHFILEOPSTRUCTW()
            op.wFunc = 0x0003            # FO_DELETE
            op.pFrom = os.path.abspath(path) + "\0\0"
            op.fFlags = 0x0040 | 0x0010  # FOF_ALLOWUNDO|FOF_NOCONFIRMATION
            return ctypes.windll.shell32.SHFileOperationW(
                ctypes.byref(op)) == 0
        trash = os.path.expanduser(
            "~/.Trash" if _sys.platform == "darwin"
            else "~/.local/share/Trash/files")
        os.makedirs(trash, exist_ok=True)
        target = os.path.join(trash, os.path.basename(path))
        stem, ext = os.path.splitext(target)
        n = 2
        while os.path.exists(target):
            target = "%s（%d）%s" % (stem, n, ext)
            n += 1
        shutil.move(path, target)
        return True
    except Exception:
        return False


def _bmp_to_ppm(data):
    """未壓縮 BMP（24/32bpp）轉 PPM bytes 供 PhotoImage 預覽；失敗回 None。"""
    try:
        if len(data) < 54 or data[:2] != b"BM":
            return None
        offset = int.from_bytes(data[10:14], "little")
        width = int.from_bytes(data[18:22], "little", signed=True)
        height = int.from_bytes(data[22:26], "little", signed=True)
        bpp = int.from_bytes(data[28:30], "little")
        compression = int.from_bytes(data[30:34], "little")
        if compression or bpp not in (24, 32) or width <= 0 or height == 0:
            return None
        top_down = height < 0
        height = abs(height)
        if width > 4096 or height > 4096:
            return None
        bytes_pp = bpp // 8
        row_size = ((width * bytes_pp + 3) // 4) * 4
        rows = []
        for y in range(height):
            src_y = y if top_down else height - 1 - y
            start = offset + src_y * row_size
            row = bytearray()
            for x in range(width):
                pos = start + x * bytes_pp
                b, g, r = data[pos], data[pos + 1], data[pos + 2]
                row += bytes((r, g, b))
            rows.append(bytes(row))
        return (b"P6\n%d %d\n255\n" % (width, height)) + b"".join(rows)
    except Exception:
        return None


class _Tooltip:
    """簡易 hover 提示（原版小 icon 工具列用）。"""

    def __init__(self, widget, text):
        self.widget = widget
        self.text = text
        self.tip = None
        widget.bind("<Enter>", self._show, add="+")
        widget.bind("<Leave>", self._hide, add="+")

    def _show(self, _event=None):
        if self.tip is not None:
            return
        x = self.widget.winfo_rootx() + self.widget.winfo_width() + 4
        y = self.widget.winfo_rooty()
        self.tip = tk.Toplevel(self.widget)
        self.tip.wm_overrideredirect(True)
        self.tip.wm_geometry("+%d+%d" % (x, y))
        tk.Label(self.tip, text=self.text, font=FONT_SMALL, bg="#ffffe1",
                 relief="solid", borderwidth=1, padx=6, pady=2).pack()

    def _hide(self, _event=None):
        if self.tip is not None:
            self.tip.destroy()
            self.tip = None

# Step12F：高亮/補全關鍵字改用 qm_engine.SYNTAX_KEYWORDS（syntax.xml
# <KEYWORDS> 141 個原文拼字，含原缺 37 個 H/S 版與插件名）；另保留
# syntax 表外既有 VBS/命令字（While 在 syntax 註解內、Randomize/
# Preserve/ByVal 等見 command.ini），拼字照原版，不再 capitalize 改壞。
_EXTRA_KEYWORDS = {
    "while": "While", "randomize": "Randomize", "preserve": "Preserve",
    "byval": "ByVal", "byref": "ByRef", "optional": "Optional",
    "on": "On", "error": "Error", "resume": "Resume",
    "nothing": "Nothing", "empty": "Empty", "null": "Null",
    "mod": "Mod", "eqv": "Eqv", "imp": "Imp", "is": "Is",
}
for _w in COMMAND_ONLY_KEYWORDS:  # D23：UBound/Replace 補高亮+補全
    _EXTRA_KEYWORDS.setdefault(_w.lower(), _w)
KEYWORD_SPELLING = {**_EXTRA_KEYWORDS,
                    **{w.lower(): w for w in SYNTAX_KEYWORDS}}
KEYWORDS = set(KEYWORD_SPELLING)
_DISPLAY_FIX = [("鼠標", "滑鼠"), ("變量", "變數"), ("默認", "預設"),
                ("對像", "物件"), ("對象", "物件"), ("窗口", "視窗"),
                ("文件", "檔案"), ("信息", "訊息"), ("網絡", "網路")]

# qm_help 缺檔時的內建通用說明（常用命令）
_BUILTIN_HELP = {
    "keypress": "KeyPress 按鍵：KeyPress \"鍵名\",次數，如 KeyPress \"Tab\",1。",
    "keydown": "KeyDown 按下：KeyDown \"鍵名\",次數，配合 KeyUp 彈起。",
    "keyup": "KeyUp 彈起：KeyUp \"鍵名\",次數。",
    "moveto": "MoveTo 滑鼠移動：MoveTo X,Y 移動到屏幕坐標。",
    "leftclick": "LeftClick 左鍵單擊：LeftClick 次數。",
    "delay": "Delay 延時：Delay 毫秒數，如 Delay 100。",
    "for": "For 循環：For 次數 … Next，或 For i=1 To 10 … Next。",
    "if": "If 條件判斷：If 條件 Then … Else … End If。",
    "ifcolor": "IfColor 顏色判斷：IfColor X,Y,\"顏色(BGR)\",0 Then … End If。",
    "findcolor": "FindColor 找色：FindColor X1,Y1,X2,Y2,\"顏色\",intX,intY，"
                 "找到時 intX/intY 為坐標，找不到為 -1。",
    "findpic": "FindPic 找圖：FindPic X1,Y1,X2,Y2,\"圖片.bmp\",相似度,intX,intY。",
    "messagebox": "MessageBox 彈出窗口：MessageBox \"文字\"。",
    "uservar": "UserVar 使用者定義變數：UserVar 名稱=預設值 \"說明\"，"
               "運行前會彈出設置介面。",
    "waitkey": "WaitKey 等待按任意鍵：變數=WaitKey() 把按鍵碼存入變數。",
}


def _display(text):
    for a, b in _DISPLAY_FIX:
        text = (text or "").replace(a, b)
    return text


# 原版 icon 對映：kind -> (image 名稱, zoom 倍率, subsample 除數)
# Step12 工人E：工具列改 bmp234 圖條原圖 tb_*（48x33，192 色鍵），
# 舊 folder_new/open/save/run/record/picker_app/editor_* 為錯位或
# 半透明縮放圖，與 chang 截圖逐格比對後換掉（見 qm_icons 說明）。
_ICON_MAP = {
    "new": ("tb_new", 1, 1), "open": ("tb_open", 1, 1),
    "save": ("tb_save", 1, 1), "save_exit": ("tb_save_exit", 1, 1),
    "debug": ("tb_debug", 1, 1), "record": ("tb_record", 1, 1),
    "picker": ("tb_picker", 1, 1), "publish": ("tb_publish", 1, 1),
    "shield": ("tb_shield", 1, 1), "member": ("tb_member", 1, 1),
    "library": ("tb_library", 1, 1), "learn": ("tb_learn", 1, 1),
    "script": ("rail_script", 1, 1), "ui": ("rail_ui", 1, 1),
    "attach": ("rail_attach", 1, 1),  # rail_*_full 含文字會與標籤重複
    "props": ("interface", 2, 1),
}
_ICON_FALLBACK = {"new": "＋", "open": "▤", "save": "▣", "save_exit": "▣",
                  "debug": "▸", "record": "●", "picker": "◎",
                  "publish": "★", "shield": "⛨", "member": "☺",
                  "library": "☰", "learn": "？",
                  "script": "▤", "ui": "▦", "attach": "⚓", "props": "ⓘ"}


def _orig_icon(kind, master=None):
    """依 kind 載入原版 icon（PhotoImage 或 None，缺檔退回文字）。

    compare2 量測：原版工具列 icon 內容寬約34、高約36，圖檔內容
    僅約29x30（48x33 含透明邊），故放大 6/5=1.2 倍對齊。"""
    spec = _ICON_MAP.get(kind)
    if not spec:
        return None
    name, zoom, sub = spec
    img = get_icon(name, master=master, scale=zoom if zoom > 1 else None)
    if img is not None and sub > 1:
        try:
            img = img.subsample(sub, sub)
        except Exception:
            pass
    if img is not None and name.startswith(("tb_", "rail_")):
        try:
            img = img.zoom(6, 6).subsample(5, 5)
        except Exception:
            pass
    return img


def _small_icon(name, master=None, zoom=1, sub=1):
    img = get_icon(name, master=master, scale=zoom if zoom > 1 else None)
    if img is not None and sub > 1:
        try:
            img = img.subsample(sub, sub)
        except Exception:
            pass
    return img


# 清單22 外部工具列（證據 evidence/editor_toolbar/EVIDENCE.md）：
# STRING 62090 添加工具/刪除工具、62136 腳本檔案
# (*.Q) 篩選、EXE Files (*.exe)@0x433b2c、BITMAP 270 板手+/板手×、
# qmacro.ini [ExternalProgramToolbar] Name%d/Path%d。
EXT_TOOL_ADD_TIP = "添加工具"      # STRING 62090 第一行
EXT_TOOL_REMOVE_TIP = "刪除工具"   # STRING 62090 第二行
EXT_TOOL_EXE_FILTER = "EXE Files (*.exe)"
EXT_TOOL_Q_FILTER = "腳本檔案(*.Q)"   # STRING 62136

# 清單35D 編輯器選單/快捷鍵全表（evidence35 §5-§7；原版無
# ACCELERATOR 資源）。右鍵 139（行號區，含設置中斷點）/158
# （普通視圖，無載入點疑殘留，現版沿用其順序）/214（原始檔
# 案）；348 工具列下拉 open/write/publish；159 錄製選項；
# 256 附件檢視；355 命令庫右鍵；447 界面選擇（三項無 handler，
# 未解）。調試列 DIALOG 182：啟動[F10]1101/暫停[Pause]1121/
# 中止[F12]1105/單步[ScrollLock]1123/步過[Alt+ScrollLock]1124
# （ini 預設步過 Shift+ScrollLock 與模板標籤矛盾，現版依 ini）。
EDITOR_MENUS_35D = {
    139: ("語句下移", "語句上移", "語句刪除", "", "設置中斷點", "",
          "剪下", "複製", "貼上", "", "列印"),
    158: ("語句下移", "語句上移", "語句刪除", "", "剪下", "複製",
          "貼上", "", "列印"),
    159: ("記錄鍵盤操作", "記錄滑鼠點擊", "記錄滑鼠移動軌跡"),
    214: ("選擇所有", "", "剪下", "複製", "貼上", "", "復原", "重做",
          "", "全部展開", "全部折疊", "", "批註", "查找",
          "查找並替換", "", "列印"),
    256: ("大圖示", "小圖示", "列表", "詳細資訊"),
    348: ("保存腳本", "保存所有腳本", "導出腳本", "製作按鍵小精靈",
          "分享腳本源碼", "製作簡單遊腳本", "製作加密腳本"),
    355: ("修改", "新建", "導出", "刪除", "刷新"),
    447: ("使用按鍵精靈製作界面", "選擇OCX界面...", "沒有設置界面"),
}
# 快捷鍵來源分級：證實=STRING/DIALOG 標籤明載；推定=MFC 標準
# id（57636 查找/57641 查找並替換）慣例；追加=復刻既有功能，
# 不宣稱原版（Ctrl+Space/F2/Ctrl+F2/Ctrl+G）。
EDITOR_SHORTCUTS_35D = (
    ("F5", "調試", "證實 STRING 32997"),
    ("F10", "調試啟動", "證實 DIALOG 182 id1101"),
    ("Pause", "暫停/繼續調試", "證實 DIALOG 182 id1121"),
    ("F12", "中止", "證實 DIALOG 182 id1105"),
    ("ScrollLock", "單步", "證實 DIALOG 182 id1123/ini"),
    ("Shift+ScrollLock", "步過", "證實 ini（模板標 Alt，矛盾明標）"),
    ("F4", "自動縮進", "證實 STRING 61892"),
    ("Ctrl+S", "保存", "證實 STRING 32996"),
    ("Ctrl+滑鼠左鍵", "跳轉", "證實 STRING 61892"),
    ("Ctrl+A", "全選", "證實 WM_KEYDOWN handler 0x44cc60"),
    ("Delete", "刪除語句/控件", "證實 STRING 33035/handler"),
    ("Ctrl+F", "查找", "推定 MFC 標準 id57636"),
    ("Ctrl+H", "查找並替換", "推定 MFC 標準 id57641"),
    ("Ctrl+Space", "補全", "追加（不宣稱原版）"),
    ("F2/Ctrl+F2", "書籤", "追加（不宣稱原版）"),
    ("Ctrl+G", "跳轉到行", "追加（不宣稱原版）"),
)


def ext_tools_from_data(data, exe_dir="", windows_dir="", system_dir=""):
    """qmacro.ini dict → [(名稱, 展開路徑)]；清單25：一開始空白，
    有區段照其序、無區段回空（不預填 STRING 62089 四工具），
    舊自訂遷移段有紀錄才接上。"""
    data = data or {}
    has_section = any(str(s).lower() == "externalprogramtoolbar"
                      for s in data)
    if has_section:
        tools = []
        items = {}
        for sec, sec_items in data.items():
            if str(sec).lower() == "externalprogramtoolbar":
                items = {str(k).lower(): v for k, v in sec_items.items()}
        index = 0
        while "name%d" % index in items:
            raw = items.get("path%d" % index, "")
            tools.append((items["name%d" % index],
                          expand_qmacro_path(raw, exe_dir, windows_dir,
                                             system_dir)
                          if expand_qmacro_path else raw))
            index += 1
        return tools
    tools = []   # 清單25：一開始空白，不預填、不紀錄
    legacy = {}
    for sec, sec_items in data.items():
        if str(sec).lower() == QMACRO_CUSTOM_TOOLS_SECTION.lower():
            legacy = {str(k).lower(): v for k, v in sec_items.items()}
    index = 0
    while "name%d" % index in legacy:
        tools.append((legacy["name%d" % index],
                      legacy.get("path%d" % index, "")))
        index += 1
    return tools


def resolve_ext_tool_launch(path, exists=None, which=None):
    """清單24：原版預設 $SystemPath\\mspaint.exe（STRING 62089）在
    Windows 11 已不存在（畫圖改 WindowsApps 別名），直接 Popen 拋
    WinError 2。展開路徑不存在時，改以檔名經 PATH/App Paths 解析
    （mspaint/calc/notepad 別名），ini 原值不改；解析不到回原路徑
    讓錯誤訊息照舊顯示。"""
    path = str(path or "").strip()
    if not path:
        return path
    exists = exists or os.path.isfile
    if exists(path):
        return path
    base = os.path.basename(path.replace("\\", "/"))
    if base and base.lower().endswith(".exe"):
        found = (which or shutil.which)(base)
        if found:
            return found
        # Windows 執行別名（WindowsApps 在 PATH 時 which 找得到；
        # 找不到也交給系統以檔名解析 App Paths）
        if sys.platform == "win32" and base.lower() in (
                "mspaint.exe", "calc.exe", "notepad.exe"):
            return base
    return path


def ext_tool_name_from_path(path):
    """添加工具名稱＝檔名含副檔名（清單25 影片實測：添加
    mac.exe 後 tooltip 與刪除選單皆顯示「mac.exe」）。"""
    return os.path.basename(str(path or "").replace("\\", "/"))


def ext_tool_fallback_label(name):
    """清單25：圖示擷取失敗的工具不得變成空白可點槽（使用者實測
    原版空白區域按一下報錯、指示拿掉）。改顯示名稱文字標籤
    （去副檔名取前 4 字），明確呈現、非隱形按鈕。"""
    base = os.path.splitext(str(name or "").strip())[0] or "工具"
    return base[:4]


def _win_exe_icon(path, master=None, size=32):
    """Windows 擷取目標 exe 圖示 → PhotoImage；失敗回 None（留空槽，
    同影片畫圖圖示空白）。shell32 ExtractIconExW + GetIconInfo +
    GetDIBits 轉 PPM，不執行目標程式。"""
    if sys.platform != "win32" or not path or not os.path.isfile(path):
        return None
    try:
        import ctypes
        from ctypes import wintypes
        shell32 = ctypes.windll.shell32
        user32 = ctypes.windll.user32
        gdi32 = ctypes.windll.gdi32
        large = wintypes.HICON()
        small = wintypes.HICON()
        count = shell32.ExtractIconExW(str(path), 0,
                                       ctypes.byref(large),
                                       ctypes.byref(small), 1)
        hicon = large.value or small.value
        if not count or not hicon:
            return None
        try:
            class ICONINFO(ctypes.Structure):
                _fields_ = [("fIcon", wintypes.BOOL),
                            ("xHotspot", wintypes.DWORD),
                            ("yHotspot", wintypes.DWORD),
                            ("hbmMask", wintypes.HBITMAP),
                            ("hbmColor", wintypes.HBITMAP)]
            info = ICONINFO()
            if not user32.GetIconInfo(hicon, ctypes.byref(info)):
                return None
            try:
                class BITMAPINFOHEADER(ctypes.Structure):
                    _fields_ = [("biSize", wintypes.DWORD),
                                ("biWidth", wintypes.LONG),
                                ("biHeight", wintypes.LONG),
                                ("biPlanes", wintypes.WORD),
                                ("biBitCount", wintypes.WORD),
                                ("biCompression", wintypes.DWORD),
                                ("biSizeImage", wintypes.DWORD),
                                ("biXPelsPerMeter", wintypes.LONG),
                                ("biYPelsPerMeter", wintypes.LONG),
                                ("biClrUsed", wintypes.DWORD),
                                ("biClrImportant", wintypes.DWORD)]
                bmi = BITMAPINFOHEADER()
                bmi.biSize = ctypes.sizeof(bmi)
                hdc = user32.GetDC(None)
                try:
                    if not gdi32.GetDIBits(hdc, info.hbmColor, 0, 0,
                                           None, ctypes.byref(bmi), 0):
                        return None
                    width, height = bmi.biWidth, abs(bmi.biHeight)
                    if width <= 0 or height <= 0 or width > 256:
                        return None
                    bmi.biBitCount = 32
                    bmi.biCompression = 0
                    bmi.biHeight = -height
                    buf = ctypes.create_string_buffer(width * height * 4)
                    if not gdi32.GetDIBits(hdc, info.hbmColor, 0, height,
                                           buf, ctypes.byref(bmi), 0):
                        return None
                finally:
                    user32.ReleaseDC(None, hdc)
                raw = buf.raw
                ppm = [b"P6\n%d %d\n255\n" % (width, height)]
                body = bytearray()
                for i in range(0, len(raw), 4):
                    b, g, r, a = raw[i:i + 4]
                    if a == 0:      # 透明以工具列底色填（近似）
                        r, g, b = 0xF0, 0xF0, 0xF0
                    body += bytes((r, g, b))
                img = tk.PhotoImage(master=master,
                                    data=b"".join(ppm) + bytes(body))
                if width > size:
                    img = img.subsample(max(1, width // size),
                                        max(1, height // size))
                return img
            finally:
                if info.hbmMask:
                    gdi32.DeleteObject(info.hbmMask)
                if info.hbmColor:
                    gdi32.DeleteObject(info.hbmColor)
        finally:
            user32.DestroyIcon(hicon)
            if small.value and small.value != hicon:
                user32.DestroyIcon(small.value)
    except Exception:
        return None


def _win_open_dialog(title, filter_label, pattern, initial_dir=""):
    """Windows 原生 GetOpenFileNameW（保留唯讀核取，影片證據）；
    非 Windows/失敗回 None 由呼叫端退回 tk filedialog。"""
    if sys.platform != "win32":
        return None
    try:
        import ctypes
        from ctypes import wintypes

        class OPENFILENAMEW(ctypes.Structure):
            _fields_ = [("lStructSize", wintypes.DWORD),
                        ("hwndOwner", wintypes.HWND),
                        ("hInstance", wintypes.HINSTANCE),
                        ("lpstrFilter", wintypes.LPCWSTR),
                        ("lpstrCustomFilter", wintypes.LPWSTR),
                        ("nMaxCustFilter", wintypes.DWORD),
                        ("nFilterIndex", wintypes.DWORD),
                        ("lpstrFile", wintypes.LPWSTR),
                        ("nMaxFile", wintypes.DWORD),
                        ("lpstrFileTitle", wintypes.LPWSTR),
                        ("nMaxFileTitle", wintypes.DWORD),
                        ("lpstrInitialDir", wintypes.LPCWSTR),
                        ("lpstrTitle", wintypes.LPCWSTR),
                        ("Flags", wintypes.DWORD),
                        ("nFileOffset", wintypes.WORD),
                        ("nFileExtension", wintypes.WORD),
                        ("lpstrDefExt", wintypes.LPCWSTR),
                        ("lCustData", wintypes.LPARAM),
                        ("lpfnHook", ctypes.c_void_p),
                        ("lpTemplateName", wintypes.LPCWSTR),
                        ("pvReserved", ctypes.c_void_p),
                        ("dwReserved", wintypes.DWORD),
                        ("FlagsEx", wintypes.DWORD)]
        buf = ctypes.create_unicode_buffer(4096)
        ofn = OPENFILENAMEW()
        ofn.lStructSize = ctypes.sizeof(ofn)
        ofn.lpstrFilter = "%s\0%s\0\0" % (filter_label, pattern)
        ofn.nFilterIndex = 1
        ofn.lpstrFile = ctypes.cast(buf, wintypes.LPWSTR)
        ofn.nMaxFile = 4096
        ofn.lpstrInitialDir = initial_dir or None
        ofn.lpstrTitle = title
        # OFN_FILEMUSTEXIST|OFN_PATHMUSTEXIST|OFN_EXPLORER，
        # 不加 OFN_HIDEREADONLY → 顯示「以唯讀方式開啟(R)」
        ofn.Flags = 0x00001000 | 0x00000800 | 0x00080000
        if ctypes.windll.comdlg32.GetOpenFileNameW(ctypes.byref(ofn)):
            return buf.value
        return ""
    except Exception:
        return None


class _StatusProxy:
    """狀態訊息代理：工具列建立時底部標題列尚未建，先存文字，
    _build_bottom 建好可見標籤後轉發（清單14D：原 status Label
    未 pack，74 處 status.configure 訊息使用者全看不到，按鈕
    像沒反應）。"""
    def __init__(self):
        self._text = "就緒"
        self._label = None

    def attach(self, label):
        self._label = label
        label.configure(text=self._text)

    def configure(self, text=None, **_kw):
        if text is not None:
            self._text = str(text)
            if self._label is not None:
                try:
                    self._label.configure(text=self._text)
                except Exception:
                    pass

    config = configure

    def cget(self, key):
        if key == "text":
            return self._text
        raise KeyError(key)


class _BigButton(tk.Frame):
    """大 icon 按鈕：原版 icon 在上、文字在下（照原版工具列）。"""

    def __init__(self, parent, icon, text, command, width=72, bg=None,  # video6 鈕 pitch 約72-80
                 arrow=False, tip=None):
        self._bg = bg or COLOR_BG
        super().__init__(parent, bg=self._bg, width=width, height=74)  # video6 工具列高約76
        self.pack_propagate(False)
        self._command = command
        self._icon_img = _orig_icon(icon, master=self)
        if self._icon_img is not None:
            self.icon_label = tk.Label(self, image=self._icon_img,
                                       bg=self._bg, height=44)
        else:
            self.icon_label = tk.Label(
                self, text=_ICON_FALLBACK.get(icon, "▣"),
                font=("微軟正黑體", 20), bg=self._bg, height=2)
        self.icon_label.pack(pady=(4, 0))
        self.canvas = self.icon_label      # 相容舊屬性名
        self.label = tk.Label(self, text=text, font=FONT, bg=self._bg)  # video6 標籤字高約15px
        self.label.pack()
        if arrow:   # 原版打開/發佈右側小下拉箭頭（chang 截圖 x≈128/575）
            self.arrow_label = tk.Label(self, text="▾", font=FONT_SMALL,
                                        bg=self._bg)
            self.arrow_label.place(relx=1.0, y=30, anchor="ne", x=-2)  # video6 箭頭在 icon 右下
            self.arrow_label.bind("<Button-1>", self._click)
        for widget in (self, self.icon_label, self.label):
            widget.bind("<Button-1>", self._click)
            widget.bind("<Enter>", lambda _e: self._hover(True))
            widget.bind("<Leave>", lambda _e: self._hover(False))
        if tip:      # STRING 工具提示原文（見 _build_toolbar）
            self._tooltip = _Tooltip(self, tip)

    def _hover(self, on):
        bg = "#cce8ff" if on else self._bg   # 截圖選中/hover 淺藍
        self.configure(bg=bg)
        self.icon_label.configure(bg=bg)
        self.label.configure(bg=bg)

    def _click(self, _event=None):
        if self._command:
            self._command()


class _RailButton(tk.Frame):
    """左 icon 直欄按鈕（原版 rail 圖，選中綠底白字）。"""

    def __init__(self, parent, icon, text, command):
        super().__init__(parent, bg="#d9d9d9", width=66, height=66,  # editor_mouse rail btn 66x65  # video6 rail鈕76x86
                         highlightthickness=1, highlightbackground="#d9d9d9")
        self.pack_propagate(False)
        self._command = command
        self._selected = False
        self._icon_img = _orig_icon(icon, master=self)
        if self._icon_img is not None:
            self.icon_label = tk.Label(self, image=self._icon_img,
                                       bg="#d9d9d9", height=40)
        else:
            self.icon_label = tk.Label(
                self, text=_ICON_FALLBACK.get(icon, "▣"),
                font=("微軟正黑體", 20), bg="#d9d9d9", height=2)
        self.icon_label.pack(pady=(4, 0))
        self.canvas = self.icon_label      # 相容舊屬性名
        self.label = tk.Label(self, text=text, font=FONT, bg="#d9d9d9")
        self.label.pack()
        for widget in (self, self.icon_label, self.label):
            widget.bind("<Button-1>", lambda _e: self._command())

    def set_selected(self, selected):
        # video6 量測：選中底 #addfff（淺藍，非黃底；黃為腳本 icon 本身）、黑字
        self._selected = selected
        bg = "#cce8ff" if selected else "#d9d9d9"  # PIL selected #cce8ff
        self.configure(highlightbackground="#7fb8e8" if selected else "#d9d9d9")
        self.configure(bg=bg)
        self.icon_label.configure(bg=bg)
        self.label.configure(bg=bg, fg="black")


class _BottomNotebook(tk.Frame):
    """底部面板分頁容器：ttk Notebook 分頁列無法移到下方（clam
    tabposition 無效），改 frame 堆疊+自繪底部標籤；API 相容既有
    add/insert/forget/select/tab/tabs/bind 呼叫。"""

    def __init__(self, parent, height=150):
        super().__init__(parent, height=height, bg="white")
        self.pack_propagate(False)
        self.grid_propagate(False)
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)
        self._tabs = []          # [(frame, text)]
        self._current = None
        self._changed_cb = None

    def add(self, frame, text=""):
        self._tabs.append((frame, text))
        frame.grid(row=0, column=0, sticky="nsew", in_=self)
        if self._current is None:
            self.select(frame)
        else:
            frame.lower()

    def insert(self, index, frame, text=""):
        self._tabs = [(f, t) for f, t in self._tabs if f is not frame]
        self._tabs.insert(index, (frame, text))
        frame.grid(row=0, column=0, sticky="nsew", in_=self)
        self.select(frame)

    def forget(self, frame):
        self._tabs = [(f, t) for f, t in self._tabs if f is not frame]
        frame.grid_remove()
        if self._current is frame and self._tabs:
            self.select(self._tabs[0][0])

    def tabs(self):
        return [str(f) for f, _t in self._tabs]

    def tab(self, tab_id, option=None):
        for frame, text in self._tabs:
            if str(frame) == str(tab_id):
                return text if option == "text" else {"text": text}
        return "" if option == "text" else {}

    def select(self, tab_id=None):
        if tab_id is None:
            return str(self._current) if self._current is not None else ""
        for frame, _text in self._tabs:
            if str(frame) == str(tab_id) or frame is tab_id:
                self._current = frame
                frame.grid(row=0, column=0, sticky="nsew", in_=self)
                frame.tkraise()
                if self._changed_cb:
                    self._changed_cb(None)
                return str(frame)
        return ""

    def bind(self, sequence, func=None, add=None):
        if sequence == "<<NotebookTabChanged>>":
            self._changed_cb = func
            return ""
        return super().bind(sequence, func, add)


class EditorWindow(tk.Toplevel):
    """腳本編輯器視窗。qscript 為 QScript 物件；on_saved(qscript) 存檔後回呼。"""

    def __init__(self, parent, qscript, backend=None, on_saved=None):
        super().__init__(parent)
        self.qscript = qscript
        self.backend = backend
        self.on_saved = on_saved
        self.engine = None
        self._run_thread = None
        self._modified = False
        self._highlight_job = None
        self._normal_job = None
        self._left_mode = "script"
        self._view_mode = "raw"
        self._left_collapsed = False    # 清單14D 圖釘收合
        self._right_collapsed = False
        # 清單37B：標準/精簡布局（qmacro.ini editor_layout）、
        # 同字高亮排程、拖放匯入模式（tkdnd/tkinterdnd2/fallback）
        self._layout_mode = layout_from_config(
            _config_get("editor_layout", "standard"))
        self._same_word_job = None
        self._same_word = ""
        self._drag_drop_mode = "fallback"
        self._guide_win = None
        self._wizard_win = None
        # Step13 工人L 多腳本分頁（影片 video2_frames f005-f010）：
        # 每分頁獨立 qscript/修改旗標/普通-原始視圖/左欄模式/斷點書籤
        # 折疊/游標捲動/附件快照/批註/底部腳本資訊；self.qscript 等
        # 既有屬性維持為「當前分頁」鏡像，保存/調試自然作用於當前分頁。
        self._tabs = [self._new_tab_state(qscript)]
        self._tab_index = 0
        self._tab_scroll = 0
        self._tab_max_scroll = 0
        self._tab_widgets = []
        self._new_script_counter = 0
        self._syntax_ok = False
        # Step3：斷點/書籤/折疊/補全/調試暫停狀態
        self.breakpoints = set()
        self.bookmarks = set()
        self._folded = {}            # 起始行 -> 結束行（已折疊）
        self._break_line = None      # 目前斷點暫停行
        self._normal_rows = []       # 普通檢視顯示列 -> 物理行號
        self._focus_after_eof = False  # 焦點在檔尾之後（末行無換行時游標夾不住，另記）
        self._break_release = threading.Event()
        self._completion_win = None
        self._completion_items = []  # [(插入文字, 顯示文字)]
        self._completion_prefix = ""
        self._candidates_cache = None
        # Step6：錄製選項（MENU 159，預設同錄製視窗）、批註高亮
        # （DIALOG 375＋annotation.xml）、附件保存/放棄快照（DIALOG 207）
        self._record_options = {"keyboard": True, "mouse_click": True,
                                "mouse_move": False}
        self._annotations = {}       # 內容文字 -> 高亮色 #rrggbb
        self._attach_snapshot = None
        self._attach_display = "詳細資訊"
        self.theme_name = _apply_editor_theme()
        # Step14I 量測: 編輯器面板底#f3f3f3, clam預設#d9d9d9過暗(截圖主差異)
        _st = ttk.Style(self)
        _st.configure(".", background="#f3f3f3", foreground="#222222",
                      font=FONT_SMALL)
        _st.configure("TButton", background="#f0f0f0", padding=(8, 3))
        _st.map("TButton", background=[("active", "#e5f1fb")])
        _st.configure("TNotebook.Tab", background="#e9e9e9", padding=(10, 3))
        _st.map("TNotebook.Tab", background=[("selected", "white")])
        _st.configure("Treeview", background="white",
                      fieldbackground="white", rowheight=20)
        _st.map("Treeview", background=[("selected", "#cce8ff")],
                foreground=[("selected", "black")])
        # Step7 腳本格式設定（DIALOG 238，讀 qmacro.ini）
        self.editor_settings = load_editor_settings()
        self._code_font = (self.editor_settings["font_family"],
                           self.editor_settings["font_size"])
        self._autosave_job = None
        self._stop_requested = False
        self.title("按鍵精靈 - %s" % (getattr(qscript, "description", "")
                                      or "未命名腳本"))
        self.configure(bg=COLOR_BG)
        set_window_icon(self)
        self._icon_refs = []          # 保留 PhotoImage 參照
        self.geometry("1280x900")  # video6 1284x906 含框
        self.minsize(1024, 700)
        self.protocol("WM_DELETE_WINDOW", self._close)

        # Step14K D19/D26：先讀 qmacro.ini（[SysHokey] 調試熱鍵、
        # [MacroAttach] 附件檢視、[CEditMacroMainFrameLastPos] 位置）
        self._qmacro_path = CONFIG_PATH
        self._qmacro_data = load_qmacro_ini(self._qmacro_path) \
            if load_qmacro_ini else {}
        self._debug_hotkeys = {}
        self._debug_hotkey_labels = {}
        if qmacro_hotkeys is not None:
            self._debug_hotkeys = qmacro_hotkeys(self._qmacro_data)
            self._debug_hotkey_labels = {
                k: v[2] for k, v in self._debug_hotkeys.items()}
        if self._qmacro_data and qmacro_state is not None:
            self._attach_display = qmacro_state(
                self._qmacro_data)["attach_view_name"]
        if self._qmacro_data and qmacro_window_rect is not None:
            _rect = qmacro_window_rect(
                self._qmacro_data, "CEditMacroMainFrameLastPos")
            if _rect and 800 <= _rect["width"] <= self.winfo_screenwidth() \
                    and 500 <= _rect["height"] <= \
                    self.winfo_screenheight():
                self.geometry("%dx%d+%d+%d" % (
                    _rect["width"], _rect["height"],
                    max(0, _rect["left"]), max(0, _rect["top"])))
                self._restored_qmacro_rect = True
        self.bridge = UiBridge(self, trace_cb=self._append_output)
        self._build_toolbar()
        self._build_tab_bar()
        self._build_body()
        self._build_bottom()
        self._load_all()
        self._apply_editor_settings()
        self._schedule_autosave()
        self.bind("<Destroy>", self._on_destroy)
        # 調試熱鍵 F5（STRING 32997「調試當前腳本（熱鍵：F5）」）
        self.bind("<F5>", lambda _e: self.debug_run())
        # DIALOG 182 調試列「啟動[F10]」「中止[F12]」：原未綁定，
        # 編輯器聚焦按 F10 只觸發 Windows 選單鍵、沒反應；return
        # "break" 攔截選單啟動。F12 同列標籤一併綁定。
        self.bind("<F10>", lambda _e: (self.debug_run(), "break")[1])
        self.bind("<F12>", lambda _e: (self.stop_run(), "break")[1])
        # 清單19：中止熱鍵設為 Esc 時，編輯器調試執行中按 Esc
        # 中止（舊版只有 F12 硬綁定，腳本 StopHotkey=27 在編輯器
        # 內按 Esc 完全沒反應；主視窗全域熱鍵不涵蓋編輯器調試
        # 執行）。補全彈窗開啟時先關補全（code 綁定優先 break）。
        self.bind("<Escape>", self._on_escape_stop)
        # Step14K D26：單步/步過熱鍵讀 qmacro.ini [SysHokey]
        # （StepIn=ScrollLock、StepOver=Shift+ScrollLock 預設）；
        # 非 ScrollLock 的自訂 vk 本版視窗內綁定不支援，鈕標籤照顯示。
        for _name, _func in (("step_in", self.debug_step),
                             ("step_over", self.debug_step_over)):
            _vk, _mod, _label = self._debug_hotkeys.get(
                _name, (145, 0, "ScrollLock"))
            if _vk == 145:
                _seq = "<%sScroll_Lock>" % (
                    ("Shift-" if _mod & 4 else "") +
                    ("Control-" if _mod & 2 else "") +
                    ("Alt-" if _mod & 1 else ""))
                self.bind(_seq, lambda _e, f=_func: (f(), "break")[1])
        # 自動縮進熱鍵 F4（STRING 61892）
        self.bind("<F4>", lambda _e: self.auto_indent_action())
        # 保存熱鍵 Ctrl+S（STRING 32996 工具提示明載，原無綁定）
        self.bind("<Control-s>", lambda _e: (self.save(), "break")[1])
        self.bind("<Control-S>", lambda _e: (self.save(), "break")[1])
        # 清單35D：暫停[Pause]（DIALOG 182 id1121，handler
        # 0x423f00 狀態切換）；查找/查找並替換 Ctrl+F/H 為 MFC
        # 標準 id 57636/57641 慣例（推定明標，MENU 214 項目證實）。
        self.bind("<Pause>",
                  lambda _e: (self.debug_pause_toggle(), "break")[1])
        self.bind("<Control-f>",
                  lambda _e: (self.find_replace(False), "break")[1])
        self.bind("<Control-F>",
                  lambda _e: (self.find_replace(False), "break")[1])
        self.bind("<Control-h>",
                  lambda _e: (self.find_replace(True), "break")[1])
        self.bind("<Control-H>",
                  lambda _e: (self.find_replace(True), "break")[1])
        if IMPORT_ERRORS:
            self._append_output("【模組載入警告】" + "；".join(IMPORT_ERRORS))
        if not getattr(self, "_restored_qmacro_rect", False):
            center_window(self, parent)
        try:
            self.update_idletasks()
        except Exception:
            pass
        # 清單18：未移動/未改附件檢視時關閉不寫 qmacro.ini
        self._initial_attach_display = self._attach_display
        self._initial_editor_rect = self._editor_rect()
        # 清單37B：拖放匯入（無 tkdnd 時降級多選匯入，明標）；
        # 快速引導自動顯示為使用者勾選項（預設關，editor_quick_guide_show）
        self._setup_drag_drop()
        self.bind("<Control-Shift-n>",
                  lambda _e: (self.open_new_script_wizard(), "break")[1])
        self.bind("<Control-Shift-N>",
                  lambda _e: (self.open_new_script_wizard(), "break")[1])
        if _config_bool("editor_quick_guide_show", False):
            self.after(300, self.open_quick_guide)

    # ------------------------------------------------ Step7 腳本格式設定
    def _apply_editor_settings(self):
        """套用字體/普通視圖顏色到編輯控件（DIALOG 238）。"""
        settings = self.editor_settings
        font = self._code_font
        # 字級量測（chang 證據圖 PIL，2026-12-26）：
        # 普通檢視全形格 20px/半形 10px（延時 200 毫秒寬 130、
        # 〈滑鼠〉移動到 (282, 230) 寬 240）、字高 18-19、pitch
        # 23.7；行號字高 11、單字寬 8、雙字寬 17-19、左緣對齊。
        # 原始檔案等寬字元 10px（Delay 200 寬 90、MoveTo 282, 230
        # 寬 150）、字高 13-17、pitch 21.25；行號字高 11-12、
        # 單字寬 10、雙字寬 20、右緣對齊。
        # Tk 正字級=pt，隨 tk scaling/DPI 變（chang Windows 截圖
        # 舊版普通字寬僅 98、原始字寬 67，明顯偏小）；負字級=px，
        # 跨平台固定像素。故預設用像素字級：普通 -20、普通行號
        # -15、原始粗體 -18（Windows Consolas 字元寬約 9.9）、
        # 原始行號 -17。ini 自訂字級 >11 時等比放大（推定）。
        # Linux 無正黑體/Consolas，fallback Noto/DejaVu 度量不同：
        # Noto -20 linespace 28（pitch 偏大）、DejaVu -18 字元
        # 11px（寬 +10%），屬字體限制，Windows 待 chang 實機確認。
        scale = max(1.0, settings["font_size"] / 11.0)
        def px(base):
            return -max(8, int(round(base * scale)))
        family = settings["font_family"]
        normal_family = FONT[0] if family == CODE_FONT[0] else family
        code_font = (family, px(18), "bold")
        raw_gutter_font = (family, px(17))
        normal_font = (normal_family, px(20))
        normal_gutter_font = (normal_family, px(15))
        self._editor_fonts = {
            "code": code_font, "raw_gutter": raw_gutter_font,
            "normal": normal_font, "normal_gutter": normal_gutter_font}
        try:
            self.code.configure(font=code_font, spacing1=0, spacing3=0)
            self.gutter.configure(font=raw_gutter_font)
            self._align_gutter_pitch(self.code, self.gutter,
                                     baseline_drop=1)
            self.normal.configure(font=normal_font,
                                  spacing1=0, spacing3=0)
            self.normal_gutter.configure(font=normal_gutter_font)
            self._align_gutter_pitch(self.normal, self.normal_gutter,
                                     baseline_drop=5)
            # 普通行號欄寬 63px 由 holder 固定（見 _build_normal_tab）
        except Exception:
            pass
        try:
            self.output.configure(font=(font[0], max(font[1], 12)))
        except Exception:
            pass
        for tag, color in settings["normal_colors"].items():
            try:
                self.normal.tag_configure(tag, foreground=color)
            except Exception:
                pass
        for gutter, gfont in (
                (self.gutter, raw_gutter_font),
                (self.normal_gutter, normal_gutter_font)):
            for tag in ("bp", "bm", "foldmark"):
                try:
                    gutter.tag_configure(
                        tag, font=(gfont[0], gfont[1], "bold"))
                except Exception:
                    pass
        self._apply_annotations()

    def _align_gutter_pitch(self, text_widget, gutter, baseline_drop):
        """行號欄 pitch/基線對齊文字欄。

        原版行號字較小但每列 pitch 與文字完全一致（普通 23.7、
        原始 21.25，逐列量測無漂移）；Tk Text 行高=字體
        linespace+spacing1+spacing3，舊版行號與文字 spacing/
        字級不同造成逐列漂移（chang 截圖行號 pitch 18 vs 文字
        24、原始欄 spacing 差 2/列）。以 spacing 補足行號欄
        行高差，並讓行號基線比文字基線高 baseline_drop px
        （普通量測行號底比文字底高 5、原始高約 1）。
        行高以 dlineinfo 實測為準（tkfont metrics 與 Text 實際
        行高可差 1px，實測 Noto -20 metrics 27 vs pitch 28）；
        控件未顯示時先以 metrics 估，顯示後由 refresh 再校正。
        """
        try:
            text_line = text_widget.dlineinfo("1.0")
            gutter_line = gutter.dlineinfo("1.0")
        except tk.TclError:
            text_line = gutter_line = None
        if text_line and gutter_line:
            pitch = text_line[3]
            gutter_base = gutter_line[3] - int(gutter.cget("spacing1")) \
                - int(gutter.cget("spacing3"))
            gutter_baseline = gutter_line[4] \
                - int(gutter.cget("spacing1"))
            text_baseline = text_line[4]
        else:
            text_font = tkfont.Font(font=text_widget.cget("font"))
            gutter_font = tkfont.Font(font=gutter.cget("font"))
            pitch = text_font.metrics("linespace")
            gutter_base = gutter_font.metrics("linespace")
            gutter_baseline = gutter_font.metrics("ascent")
            text_baseline = text_font.metrics("ascent")
        extra = max(0, pitch - gutter_base)
        spacing1 = text_baseline - baseline_drop - gutter_baseline
        spacing1 = max(0, min(extra, spacing1))
        if int(gutter.cget("spacing1")) != spacing1 or \
                int(gutter.cget("spacing3")) != extra - spacing1:
            gutter.configure(spacing1=spacing1,
                             spacing3=extra - spacing1)
        return pitch

    def reload_editor_settings(self):
        """重讀 qmacro.ini 並套用（主視窗改設置後可呼叫）。"""
        self.editor_settings = load_editor_settings()
        self._code_font = (self.editor_settings["font_family"],
                           self.editor_settings["font_size"])
        self._apply_editor_settings()
        self._schedule_autosave()
        return self.editor_settings

    def _schedule_autosave(self):
        if self._autosave_job:
            try:
                self.after_cancel(self._autosave_job)
            except Exception:
                pass
            self._autosave_job = None
        minutes = self.editor_settings.get("auto_save_interval", 0)
        if minutes and minutes > 0:
            self._autosave_job = self.after(
                int(minutes) * 60 * 1000, self._autosave_tick)

    def _autosave_tick(self):
        """自動保存（DIALOG 238「使用自動保存功能，時間間隔：分鐘」）。

        已有檔案路徑且已修改才靜默保存；未命名腳本不自動跳存檔對話框
        （原版異常退出自動保存檔格式無證據，不自創，見 STRING 62230）。
        """
        self._autosave_job = None
        try:
            # 多分頁：凡已修改且有路徑的分頁都靜默保存（未命名不跳對話框）
            self._stash_current_tab()
            saved = []
            for index, tab in enumerate(self._tabs):
                qs = tab["qscript"]
                path = getattr(qs, "path", None)
                if not tab["modified"] or not path:
                    continue
                if index == self._tab_index:
                    if self.save():
                        saved.append(path)
                elif save_q is not None:
                    self._auto_backup(path)
                    save_q(qs, path)
                    tab["modified"] = False
                    saved.append(path)
                    if self.on_saved:
                        try:
                            self.on_saved(qs)
                        except Exception:
                            pass
            if saved:
                self.status.configure(text="已自動保存：%s" % "、".join(saved))
                self._refresh_tab_bar()
        except Exception:
            pass
        self._schedule_autosave()

    def _on_destroy(self, event):
        if event.widget is self and self._autosave_job:
            try:
                self.after_cancel(self._autosave_job)
            except Exception:
                pass
            self._autosave_job = None

    def _icon_button(self, parent, icon_name, text, command, sub=1,
                     **kwargs):
        """帶原版小 icon 的 ttk 按鈕（缺圖退回純文字）。"""
        img = _small_icon(icon_name, master=self, sub=sub)
        if img is not None:
            self._icon_refs.append(img)
            return ttk.Button(parent, text=text, image=img,
                              compound="left", command=command, **kwargs)
        return ttk.Button(parent, text=text, command=command, **kwargs)

    # ------------------------------------------------------------ 工具列
    def _build_toolbar(self):
        # video6 0s：標題列高約42、藍漸層 #6fb0c2->#5d9db2（tk Frame 無
        # 漸層，改 Canvas 逐列畫漸層；OS 標題列仍在上方，Windows 真機
        # 會多一列系統標題，tk 無法隱藏又保留工作列/縮放，明說差異）。
        # 左小 icon+「按鍵精靈 - 我的腳本1」白粗字，右設置/反饋+視窗鈕
        # （▽/—/□/×，各約42x26，皆可點：選單/最小化/最大化切換/關閉）。
        header = tk.Canvas(self, height=40, highlightthickness=0,
                           bg="#65a6ba")
        header.pack(fill="x")
        self._header_canvas = header

        def draw_header(_event=None):
            w = max(header.winfo_width(), 400)
            header.delete("grad")
            for y in range(40):
                t = y / 39.0
                r = int(0x72 + (0x5d - 0x72) * t)
                g = int(0xb2 + (0x9d - 0xb2) * t)
                b = int(0xc4 + (0xb2 - 0xc4) * t)
                header.create_line(0, y, w, y, fill="#%02x%02x%02x" % (r, g, b),
                                   tags="grad")
            header.tag_lower("grad")
            # 右側視窗鈕位置隨寬度
            for i, tag in enumerate(("win_menu", "win_min", "win_max",
                                     "win_close")):
                x1 = w - 8 - (4 - i) * 44
                header.coords(tag + "_bg", x1, 7, x1 + 42, 33)
                header.coords(tag + "_tx", x1 + 21, 20)
            header.coords("hdr_feedback", w - 216, 20)
            header.coords("hdr_settings", w - 262, 20)
            # 清單37B：快速引導（STRING 32822）＋標準/精簡布局切換
            header.coords("hdr_guide", w - 336, 20)
            header.coords("hdr_layout", w - 424, 20)
        self._draw_header = draw_header
        icon = _small_icon("app_small", master=self, sub=2)
        if icon is not None:
            self._icon_refs.append(icon)
            header.create_image(20, 20, image=icon)
        self._header_title_id = header.create_text(
            38, 20, anchor="w", fill="white",
            font=("微軟正黑體", 12, "bold"),
            text="按鍵精靈 - %s" % (getattr(self.qscript, "description", "")
                                    or "未命名腳本"))

        class _HeaderTitle:
            """相容 _header_title.configure(text=...) 既有呼叫。"""
            def __init__(self, canvas, item):
                self._canvas, self._item = canvas, item

            def configure(self, text=None, **_kw):
                if text is not None:
                    self._canvas.itemconfigure(self._item, text=text)

            def cget(self, key):
                return self._canvas.itemcget(self._item, key)
        self._header_title = _HeaderTitle(header, self._header_title_id)
        for tag, text, func in (("hdr_settings", "設置",
                                 self._settings_action),
                                ("hdr_feedback", "反饋",
                                 self._feedback_action),
                                ("hdr_guide", "快速引導",
                                 self.open_quick_guide),
                                ("hdr_layout",
                                 EDITOR_LAYOUT_LABELS[self._layout_mode],
                                 self.toggle_layout_mode)):
            header.create_text(0, 20, text=text, fill="white", font=FONT,
                               tags=tag)
            header.tag_bind(tag, "<Button-1>", lambda _e, f=func: f())
            header.tag_bind(tag, "<Enter>",
                            lambda _e: header.configure(cursor="hand2"))
        for tag, glyph, func in (
                ("win_menu", "▽", self._window_menu),
                ("win_min", "—", lambda: self.iconify()),
                ("win_max", "□", self._toggle_maximize),
                ("win_close", "×", self._close)):
            header.create_rectangle(0, 7, 42, 33, fill="#6da9bd",
                                    outline="#4f8296", tags=(tag, tag + "_bg"))
            header.create_text(21, 20, text=glyph, fill="white",
                               font=("微軟正黑體", 11, "bold"),
                               tags=(tag, tag + "_tx"))
            header.tag_bind(tag, "<Button-1>", lambda _e, f=func: f())
            header.tag_bind(tag, "<Enter>", lambda _e, t=tag:
                            (header.itemconfigure(t + "_bg",
                                                  fill="#8fc3d4"),
                             header.configure(cursor="hand2")))
            header.tag_bind(tag, "<Leave>", lambda _e, t=tag:
                            header.itemconfigure(t + "_bg", fill="#6da9bd"))
        header.bind("<Configure>", draw_header)
        self._maximized = False
        self._restore_geometry = None
        # video6 工具列：高約76、白->#e8e8e8 漸層（平色取 #f4f4f4，
        # 按鈕底同色）、大 icon 48x33+文字在下、分隔線在保存退出後與
        # 發佈後、打開/保存/發佈右下小箭頭（神盾無箭頭，舊版誤加）。
        bar = tk.Frame(self, bg="#f4f4f4", height=76)
        bar.pack(fill="x", padx=0, pady=0)
        bar.pack_propagate(False)
        buttons = [
            ("new", "新建", self.new_script_action, "新建一個腳本檔案"),
            ("open", "打開", self._open_menu, "打開一個腳本檔案"),
            ("save", "保存", self._save_menu,
             "保存當前腳本檔案（熱鍵Ctrl+S）"),
            ("save_exit", "保存退出", self.save_and_close, "保存退出"),
            ("debug", "調試", self.debug_run, "調試當前腳本（熱鍵：F5）"),
            ("record", "錄製", self.open_recorder,
             "從腳本編輯器的當前插入位置開始錄製滑鼠鍵盤動作"),
            ("picker", "抓抓", self.open_picker,
             "啟動“按鍵抓抓”抓點抓圖工具"),
            ("publish", "發佈", self._publish_menu, "對腳本發佈"),
            ("shield", "神盾", self._shield_action,
             "啟動按鍵精靈保護系統，讓按鍵精靈不受其他程式攻擊"),
            ("library", "資源庫", self.open_library,
             "會員增值服務功能，提供精品插件、命令庫等資源下載"),
            ("learn", "學習中心", self.open_learning, "按鍵精靈學習資料"),
            ("member", "會員", self._member_action, "按鍵精靈會員"),
        ]
        self._toolbar_buttons = {}
        for icon, text, func, tip in buttons:
            if icon in ("debug", "shield"):   # video6 分組直線分隔
                tk.Frame(bar, bg="#c9c9c9", width=1).pack(
                    side="left", fill="y", pady=8, padx=1)  # group gap ~8
            btn = _BigButton(bar, icon, text, func, bg="#f4f4f4",
                             width=80 if icon in ("save_exit", "library",
                                                 "learn") else 72,
                             arrow=icon in ("open", "save", "publish"),
                             tip=tip)
            btn.pack(side="left", padx=1)
            self._toolbar_buttons[icon] = btn
        record_btn = self._toolbar_buttons["record"]
        for widget in (record_btn, record_btn.icon_label, record_btn.label):
            widget.bind("<Button-3>", self._record_options_menu)
        # 清單37B：新建右鍵選單（左鍵維持原版直接新建空白腳本）
        new_btn = self._toolbar_buttons["new"]
        for widget in (new_btn, new_btn.icon_label, new_btn.label):
            widget.bind("<Button-3>", self._new_script_menu)
        # video6 工具列右側空白（無狀態字）；狀態訊息改顯示在
        # 底部標題列右側（_build_bottom attach），不佔工具列。
        self.status = _StatusProxy()
        tk.Frame(self, bg="#c9c9c9", height=1).pack(fill="x")

    def _window_menu(self):
        # 清單14D：還原/最大化原同綁 toggle，未最大化點「還原」
        # 反而最大化；依目前狀態停用不適用項（Windows 系統選單慣例）
        menu = tk.Menu(self, tearoff=0, font=FONT)
        menu.add_command(
            label="還原", command=self._toggle_maximize,
            state="normal" if self._maximized else "disabled")
        menu.add_command(label="最小化", command=self.iconify)
        menu.add_command(
            label="最大化", command=self._toggle_maximize,
            state="disabled" if self._maximized else "normal")
        menu.add_separator()
        # 清單37B：快速引導/新建嚮導/布局/匯入多腳本
        menu.add_command(label="快速引導", command=self.open_quick_guide)
        menu.add_command(label="新建腳本嚮導...",
                         command=self.open_new_script_wizard)
        menu.add_command(
            label="切換為精簡布局" if self._layout_mode == "standard"
            else "切換為標準布局",
            command=self.toggle_layout_mode)
        menu.add_command(label="匯入多個腳本...",
                         command=self.import_scripts_action)
        menu.add_separator()
        menu.add_command(label="關閉", command=self._close)
        menu.tk_popup(self.winfo_pointerx(), self.winfo_pointery())
        return menu

    def _toggle_maximize(self):
        if self._maximized:
            if self._restore_geometry:
                self.geometry(self._restore_geometry)
            self._maximized = False
        else:
            self._restore_geometry = self.geometry()
            try:
                self.state("zoomed")     # Windows
            except tk.TclError:
                self.geometry("%dx%d+0+0" % (self.winfo_screenwidth(),
                                             self.winfo_screenheight()))
            self._maximized = True
        return self._maximized

    # ------------------------------------------ Step13 多腳本分頁
    @staticmethod
    def _new_tab_state(qscript):
        return {"qscript": qscript, "modified": False,
                "view_mode": "normal", "left_mode": "script",
                "breakpoints": set(), "bookmarks": set(), "folded": {},
                "cursor": "1.0", "code_yview": 0.0, "normal_yview": 0.0,
                "attach_snapshot": None, "annotations": {},
                "info_text": None, "bottom_tab": None}

    def _build_tab_bar(self):
        """工具列下方分頁列（video2 f005-f010）：單一腳本時不顯示
        （f001-f004 無分頁列），多分頁才出現；左/右捲動箭頭在兩端，
        當前分頁右端紅底白×關閉鈕（非當前分頁無×，照影片）。"""
        bar = tk.Frame(self, bg="#f0f0f0", height=0)  # video6 分頁列淺灰
        bar.pack(fill="x")
        bar.pack_propagate(False)
        self._tab_bar = bar
        self._tab_left_arrow = tk.Label(
            bar, text="◀", font=FONT_SMALL, bg="#f0f0f0", fg="#444444",
            cursor="hand2", width=2)
        self._tab_left_arrow.pack(side="left", padx=(4, 0))
        self._tab_left_arrow.bind("<Button-1>",
                                  lambda _e: self.scroll_tabs(-1))
        _Tooltip(self._tab_left_arrow, "向左捲動分頁")
        self._tab_right_arrow = tk.Label(
            bar, text="▶", font=FONT_SMALL, bg="#f0f0f0", fg="#444444",
            cursor="hand2", width=2)
        self._tab_right_arrow.pack(side="right", padx=(0, 4))
        self._tab_right_arrow.bind("<Button-1>",
                                   lambda _e: self.scroll_tabs(1))
        _Tooltip(self._tab_right_arrow, "向右捲動分頁")
        self._tab_holder = tk.Frame(bar, bg="#f0f0f0")
        self._tab_holder.pack(side="left", fill="both", expand=True,
                              padx=(18, 0))
        self._tab_icon = _small_icon("rail_script", master=self, sub=3)
        if self._tab_icon is not None:
            self._icon_refs.append(self._tab_icon)

    def _tab_title(self, index):
        tab = self._tabs[index]
        qs = tab["qscript"]
        title = (getattr(qs, "description", "") or "").strip()
        if not title:
            path = getattr(qs, "path", "") or ""
            title = os.path.splitext(os.path.basename(path))[0] \
                if path else "未命名腳本"
        modified = self._modified if index == self._tab_index \
            else tab["modified"]
        return title + (" *" if modified else "")

    def _tab_visible_count(self):
        width = self._tab_bar.winfo_width() \
            if hasattr(self, "_tab_bar") else 0
        if width < 200:
            width = 1440
        return max(1, (width - 90) // 140)

    def _refresh_tab_bar(self, ensure_visible=False):
        if not hasattr(self, "_tab_bar"):
            return
        multi = len(self._tabs) > 1
        self._tab_bar.configure(height=25 if multi else 0)  # video6 分頁列高約25
        if not multi:
            self._tab_bar.pack_forget()  # 單一腳本整列消失（video6 0s）
            for w in (self._tab_left_arrow, self._tab_right_arrow,
                      self._tab_holder):
                w.pack_forget()
        elif not self._tab_bar.winfo_ismapped():
            body = getattr(self, "_body", None)
            if body is not None:
                self._tab_bar.pack(fill="x", before=body)
            else:
                self._tab_bar.pack(fill="x")
            self._tab_left_arrow.pack(side="left", padx=(4, 0))
            self._tab_right_arrow.pack(side="right", padx=(0, 4))
            self._tab_holder.pack(side="left", fill="both", expand=True,
                                  padx=(18, 0))
        for widget in self._tab_holder.winfo_children():
            widget.destroy()
        self._tab_widgets = []
        visible = self._tab_visible_count()
        self._tab_max_scroll = max(0, len(self._tabs) - visible)
        if ensure_visible:
            if self._tab_index < self._tab_scroll:
                self._tab_scroll = self._tab_index
            elif self._tab_index >= self._tab_scroll + visible:
                self._tab_scroll = self._tab_index - visible + 1
        self._tab_scroll = min(max(0, self._tab_scroll),
                               self._tab_max_scroll)
        # video2 箭頭恆為深色（分頁少時點擊無捲動）
        self._tab_left_arrow.configure(fg="black" if multi else "#888888")
        self._tab_right_arrow.configure(fg="black" if multi else "#888888")
        if not multi:
            return
        end = min(len(self._tabs), self._tab_scroll + visible)
        for index in range(self._tab_scroll, end):
            active = index == self._tab_index
            bg = "white" if active else "#e8e8e8"  # video6 當前白/非當前淺灰
            frame = tk.Frame(self._tab_holder, bg=bg, relief="ridge",
                             borderwidth=1, cursor="hand2", height=24)
            frame.pack(side="left", padx=(2, 0), pady=1)
            frame.pack_propagate(False)
            if self._tab_icon is not None:
                icon = tk.Label(frame, image=self._tab_icon, bg=bg)
            else:
                icon = tk.Label(frame, text="▤", font=FONT_SMALL, bg=bg)
            icon.pack(side="left", padx=(5, 2))
            label = tk.Label(
                frame, text=self._tab_title(index), bg=bg,
                font=(FONT_SMALL[0], FONT_SMALL[1],
                      "bold" if active else "normal"))
            label.pack(side="left", padx=(0, 4))
            close = None
            if active:   # 紅×只在當前分頁（video2 f007/f010）
                close = tk.Label(frame, text="×", bg="#d42a2a", fg="white",  # video6 紅×
                                 font=(FONT_SMALL[0], FONT_SMALL[1], "bold"),
                                 cursor="hand2", width=2)
                close.pack(side="left", padx=(2, 3), pady=2)
                close.bind("<Button-1>",
                           lambda _e, i=index: self.close_tab(i))
                _Tooltip(close, "關閉分頁")
            frame.configure(width=max(
                150 if active else 132,
                label.winfo_reqwidth() + (58 if active else 38)))
            for widget in (frame, icon, label):
                widget.bind("<Button-1>",
                            lambda _e, i=index: self.switch_tab(i))
                widget.bind("<Button-2>",
                            lambda _e, i=index: self.close_tab(i))
            self._tab_widgets.append(
                {"index": index, "frame": frame, "label": label,
                 "close": close})

    def scroll_tabs(self, delta):
        """左右箭頭捲動分頁列（不切換當前分頁）。"""
        target = min(max(0, self._tab_scroll + delta),
                     self._tab_max_scroll)
        if target != self._tab_scroll:
            self._tab_scroll = target
            self._refresh_tab_bar()
        else:
            # 清單14D：分頁列已到邊界按箭頭原靜默
            self.status.configure(
                text="分頁列已在%s" % ("最左" if delta < 0 else "最右"))
        return self._tab_scroll

    def _stash_current_tab(self):
        """把當前分頁的內容/屬性/視圖狀態存回分頁表（切換前呼叫）。"""
        if not getattr(self, "_tabs", None) or not hasattr(self, "code"):
            return
        self._sync_to_qscript()
        tab = self._tabs[self._tab_index]
        bottom = None
        if hasattr(self, "_bottom_notebook"):
            try:
                bottom = self._bottom_notebook.tab(
                    self._bottom_notebook.select(), "text")
            except Exception:
                bottom = None
        tab.update(
            qscript=self.qscript, modified=self._modified,
            view_mode=self._view_mode, left_mode=self._left_mode,
            breakpoints=set(self.breakpoints),
            bookmarks=set(self.bookmarks), folded=dict(self._folded),
            cursor=self.code.index("insert"),
            code_yview=self.code.yview()[0],
            normal_yview=self.normal.yview()[0],
            attach_snapshot=(dict(self._attach_snapshot)
                             if self._attach_snapshot is not None else None),
            annotations=dict(self._annotations),
            info_text=(self.info_text.get("1.0", "end-1c")
                       if hasattr(self, "info_text") else None),
            bottom_tab=bottom)

    def _restore_tab(self, index):
        """載入指定分頁到編輯控件（不 stash 目前內容，呼叫端負責）。"""
        self._tab_index = index
        tab = self._tabs[index]
        self.qscript = tab["qscript"]
        self._load_all(_syntax=False)
        self._modified = tab["modified"]
        self.breakpoints = set(tab["breakpoints"])
        self.bookmarks = set(tab["bookmarks"])
        self._folded = dict(tab["folded"])
        if tab["attach_snapshot"] is not None:
            self._attach_snapshot = dict(tab["attach_snapshot"])
        self._annotations = dict(tab["annotations"])
        self._load_annotations()
        self._refresh_gutter()
        self._refresh_normal()
        if tab["info_text"] is not None:
            self._set_info_text(tab["info_text"])
            self._syntax_ok = tab["info_text"].strip() == \
                "您的腳本已經順利通過語法檢查"
            if tab["bottom_tab"]:
                for child in self._bottom_notebook.tabs():
                    if self._bottom_notebook.tab(child, "text") == \
                            tab["bottom_tab"]:
                        self._bottom_notebook.select(child)
                        break
        else:
            self._refresh_syntax_info()
        self._switch_left(tab["left_mode"] or "script")
        self._switch_view(tab["view_mode"] or "normal")
        try:
            self.code.mark_set("insert", tab["cursor"])
            self.code.yview_moveto(tab["code_yview"])
            self.gutter.yview_moveto(tab["code_yview"])
            self.normal.yview_moveto(tab["normal_yview"])
            self.normal_gutter.yview_moveto(tab["normal_yview"])
        except Exception:
            pass
        self._refresh_tab_bar(ensure_visible=True)

    def switch_tab(self, index):
        if index == self._tab_index or \
                not (0 <= index < len(self._tabs)):
            self._refresh_tab_bar(ensure_visible=True)
            return True
        if self._is_debugging():
            self.status.configure(
                text="調試運行中，不能切換分頁，請先中止調試。")
            return False
        self._hide_completion()
        self._stash_current_tab()
        self._restore_tab(index)
        self.status.configure(text="已切換到：%s" % self._tab_title(index))
        return True

    def _find_tab_by_path(self, path):
        if not path:
            return -1
        target = os.path.normcase(os.path.abspath(path))
        for index, tab in enumerate(self._tabs):
            other = getattr(tab["qscript"], "path", None)
            if other and os.path.normcase(os.path.abspath(other)) == target:
                return index
        return -1

    def open_tab(self, qscript):
        """在新分頁開啟腳本（已開啟同路徑則切換過去）；回傳分頁索引，
        調試中被擋回傳 -1。主視窗開啟編輯器接線用此入口。"""
        existing = self._find_tab_by_path(getattr(qscript, "path", None))
        if existing >= 0:
            return existing if self.switch_tab(existing) else -1
        if self._is_debugging():
            self.status.configure(
                text="調試運行中，不能開啟新分頁，請先中止調試。")
            return -1
        self._hide_completion()
        self._stash_current_tab()
        self._tabs.append(self._new_tab_state(qscript))
        self._restore_tab(len(self._tabs) - 1)
        return self._tab_index

    def close_tab(self, index=None):
        """關閉分頁：未保存先確認（保存/不保存/取消）；只剩一分頁時
        等同關閉編輯器視窗。"""
        if index is None:
            index = self._tab_index
        if not (0 <= index < len(self._tabs)):
            return False
        if self._is_debugging():
            self.status.configure(
                text="調試運行中，不能關閉分頁，請先中止調試。")
            return False
        if len(self._tabs) == 1:
            self._close()
            return True
        original = self._tab_index
        if index != self._tab_index and not self.switch_tab(index):
            return False
        title = self._tab_title(index)
        if not self._confirm_discard():
            # 清單14D：關其他分頁取消確認原停在該分頁，
            # 使用者被迫切換；還原原分頁
            if original != index:
                self.switch_tab(original)
            self._refresh_tab_bar(ensure_visible=True)
            self.status.configure(text="已取消關閉分頁：%s" % title)
            return False
        self._tabs.pop(index)
        self._restore_tab(min(index, len(self._tabs) - 1))
        self.status.configure(text="已關閉分頁：%s" % title)
        return True

    def has_modified_tabs(self):
        if self._modified:
            return True
        return any(tab["modified"] for index, tab in enumerate(self._tabs)
                   if index != self._tab_index)

    def save_all_tabs(self):
        """保存所有分頁（STRING 33016）：逐分頁保存已修改者（未命名
        且有內容者跳保存對話框）；任一取消即中止並回到原分頁。"""
        if self._is_debugging():
            self.status.configure(
                text="調試運行中，不能保存所有腳本，請先中止調試。")
            return False
        original = self._tab_index
        saved = 0
        for index in range(len(self._tabs)):
            if not self.switch_tab(index):
                return False
            if self._modified or (not getattr(self.qscript, "path", None)
                                  and self.get_code().strip()):
                if not self.save():
                    self.switch_tab(original)
                    self.status.configure(text="保存所有腳本已取消。")
                    return False
                saved += 1
        self.switch_tab(original)
        self._refresh_tab_bar(ensure_visible=True)
        self.status.configure(text="已保存所有腳本（%d 支）。" % saved)
        return True

    def _next_new_script_name(self):
        """新建自動命名「我的腳本N」遞增（video2：1→5→6→7 式）：
        不與開啟中分頁及 QMScript 既有檔案重號，關閉後不重用。"""
        used = set()
        for tab in self._tabs:
            match = re.match(r"我的腳本(\d+)$",
                             (getattr(tab["qscript"], "description", "")
                              or "").strip())
            if match:
                used.add(int(match.group(1)))
        script_dir = self._script_dir()
        for dirpath, _dirs, files in os.walk(script_dir):
            for name in files:
                match = re.match(r"我的腳本(\d+)\.qe?$", name, re.I)
                if match:
                    used.add(int(match.group(1)))
        number = max([self._new_script_counter] + list(used)) + 1
        self._new_script_counter = number
        return "我的腳本%d" % number

    # Step13 打開/保存/發佈下拉（chang 原圖 editor_open_menu_chang.png／
    # editor_save_menu_chang.png／editor_publish_menu_chang.png）：
    # 白底大圖示選單，圖示欄約 48px、列高約 36px，hover 淺藍。
    # MENU 348 open 為動態建置預留位置（decompile 原文）。
    # Step15：分類由外部 QMScript 資料夾結構決定，代碼不寫死分類清單。

    def _dropdown_menu(self):
        return tk.Menu(self, tearoff=0, font=FONT, bg="white", fg="black",
                       activebackground="#cce8ff", activeforeground="black",
                       bd=1)

    def _menu_icon(self, name, zoom=1):
        img = _small_icon(name, master=self, zoom=zoom)
        if img is not None:
            self._icon_refs.append(img)
        return img

    def _popup_menu(self, key, items):
        # items: (label, func[, icon 名[, zoom]])；無 icon 時同舊行為
        btn = self._toolbar_buttons.get(key)
        menu = self._dropdown_menu()
        for item in items:
            label, func = item[0], item[1]
            img = self._menu_icon(item[2], item[3] if len(item) > 3 else 1) \
                if len(item) > 2 else None
            if img is not None:
                menu.add_command(label=label, command=func, image=img,
                                 compound="left")
            else:
                menu.add_command(label=label, command=func)
        self._dropdown_menus = [menu]
        x = btn.winfo_rootx() if btn else self.winfo_rootx()
        y = (btn.winfo_rooty() + btn.winfo_height()) if btn else 0
        menu.tk_popup(x, y)
        return menu

    def _script_dir(self):
        # 與主視窗一致：qmacro.ini [QM9Python] script_dir，空則 QMScript/
        custom = str(_config_get("script_dir", "")).strip()
        if custom:
            return custom
        # Step15：exe 執行 QMScript 在 exe 旁，原始碼在專案內
        return os.path.join(_app_base_dir(), "QMScript")

    def _open_category_names(self):
        # Step15：未分類（根目錄）＋ QMScript 下實際資料夾（分類由
        # 資料夾結構決定，與主視窗左分類一致）；空 QMScript 只剩未分類。
        script_dir = self._script_dir()
        try:
            folders = sorted(
                name for name in os.listdir(script_dir)
                if not name.startswith(".")
                and os.path.isdir(os.path.join(script_dir, name)))
        except OSError:
            folders = []
        return ["未分類"] + folders

    def _category_scripts(self, category):
        """該分類腳本 [(顯示名, 路徑)]，讀 QMScript 分類資料夾。

        未分類＝QMScript 根目錄（同主視窗）；其餘分類遞迴子資料夾
        （同主視窗 _visible_paths 前綴判定），顯示名含子夾相對路徑。
        自動備份另列 .bak（保存備份副本）與 *自動備份.Q，其餘分類
        排除 *自動備份.Q（同主視窗 refresh）。
        """
        script_dir = self._script_dir()
        folder = script_dir if category == "未分類" else os.path.join(
            script_dir, category)
        if not os.path.isdir(folder):
            return []
        paths = []
        if category == "未分類":
            try:
                paths = [os.path.join(folder, name)
                         for name in os.listdir(folder)
                         if os.path.isfile(os.path.join(folder, name))]
            except OSError:
                return []
        else:
            for dirpath, dirs, files in os.walk(folder):
                dirs.sort()
                paths.extend(os.path.join(dirpath, name)
                             for name in sorted(files))
        result = []
        for path in paths:
            name = os.path.basename(path)
            lower = name.lower()
            if lower.endswith((".q", ".qe")):
                if name.endswith("自動備份.Q") and category != "自動備份":
                    continue
            elif not (category == "自動備份" and lower.endswith(".bak")):
                continue
            rel = os.path.relpath(path, folder)
            label = os.path.splitext(rel)[0].replace(os.sep, "/")
            result.append((label, path))
        result.sort(key=lambda item: item[0].casefold())
        return result

    def _open_script_path(self, path):
        """點分類子選單腳本：在本編輯器開啟編輯（同 open_script_action
        的確認/載入流程，另支援主視窗列出的 .Qe 與自動備份 .bak）。"""
        existing = self._find_tab_by_path(path)
        if existing >= 0:   # 已在分頁開啟：切換過去，不重讀覆蓋編輯
            self.switch_tab(existing)
            self.status.configure(text="已切換到：%s" % path)
            return
        if load_q is None:
            messagebox.showerror("打開", "腳本模組未載入。", parent=self)
            return
        try:
            if path.lower().endswith(".qe"):
                import base64
                from qm_script import parse_q_text, decode_text
                with open(path, "rb") as fh:
                    raw = fh.read()
                header = b"QM-PY-ENCRYPTED-1\n"
                if not raw.startswith(header):
                    raise ValueError("不是本復刻版的加密腳本格式")
                qs = parse_q_text(
                    decode_text(base64.b64decode(raw[len(header):])), path)
                qs.path = path
            else:
                qs = load_q(path)
        except Exception as exc:
            messagebox.showerror("打開", "讀取失敗：%s" % exc, parent=self)
            return
        if self.open_tab(qs) >= 0:
            self.status.configure(text="已打開：%s" % path)

    def _open_menu(self):
        # 原圖：打開▾展開七分類（資料夾圖示＋右箭頭），子選單列該
        # 分類腳本，點腳本開啟編輯。資料夾圖示用原版 tb_open
        # （藍資料夾＋黃箭頭，48x33，同工具列打開圖示）。
        btn = self._toolbar_buttons.get("open")
        menu = self._dropdown_menu()
        folder_img = self._menu_icon("tb_open")
        submenus = []
        for category in self._open_category_names():
            sub = self._dropdown_menu()
            scripts = self._category_scripts(category)
            if scripts:
                for label, path in scripts:
                    sub.add_command(
                        label=label,
                        command=lambda p=path: self._open_script_path(p))
            else:
                sub.add_command(label="（無腳本）", state="disabled")
            if folder_img is not None:
                menu.add_cascade(label=category, menu=sub,
                                 image=folder_img, compound="left")
            else:
                menu.add_cascade(label=category, menu=sub)
            submenus.append(sub)
        # 清單37B：匯入多個腳本（拖放降級入口亦在此）
        menu.add_separator()
        menu.add_command(label="匯入多個腳本...",
                         command=self.import_scripts_action)
        self._dropdown_menus = [menu] + submenus
        x = btn.winfo_rootx() if btn else self.winfo_rootx()
        y = (btn.winfo_rooty() + btn.winfo_height()) if btn else 0
        menu.tk_popup(x, y)
        return menu

    def _save_menu(self):
        # MENU 348 write 子選單：保存腳本/保存所有腳本；原圖各列左側
        # 藍色磁碟圖示（原版 tb_save，48x33，同工具列保存圖示）
        return self._popup_menu("save", [
            ("保存腳本", self.save, "tb_save"),
            ("保存所有腳本", self.save_all_tabs, "tb_save")])

    def _save_all_hint(self):
        # 相容舊名：保存所有分頁（STRING 33016）
        return self.save_all_tabs()

    def _publish_menu(self):
        # MENU 348 publish 子選單原文順序；原圖各列圖示（文件/房子/
        # 手/剪刀/鎖）以 image/ 既有原版圖對映：rail_script 米色文件、
        # home 房子、hand 手（16px 放大2倍）、side_cut 剪刀（放大2倍）、
        # lock 鎖。原圖專用圖未在 image/ 內，不自繪冒充，見回報。
        return self._popup_menu("publish", [
            ("導出腳本", self._export_script_action, "rail_script"),
            ("製作按鍵小精靈", self.publish_action, "home"),
            ("分享腳本源碼", self._share_action, "hand", 2),
            ("製作簡單遊腳本", self._simpleyou_action, "side_cut", 2),
            ("製作加密腳本", self._encrypt_action, "lock")])

    def _export_script_action(self):
        # MENU 348 導出腳本；STRING 62081/62080 導出結果文字。
        # Step14 接線：舊版只保存+訊息，未真的導出檔案。
        if not self.save():
            return
        path = getattr(self.qscript, "path", "") or ""
        target = filedialog.asksaveasfilename(
            title="導出腳本", defaultextension=".Q",
            filetypes=[("按鍵精靈腳本", "*.Q"), ("所有檔案", "*.*")],
            initialfile=os.path.basename(path), parent=self)
        if not target:
            return
        try:
            shutil.copyfile(path, target)
        except OSError as exc:
            messagebox.showerror("導出腳本", "導出失敗：%s" % exc,
                                 parent=self)
            return
        self.status.configure(text="已導出腳本：%s" % target)
        messagebox.showinfo(
            "導出腳本",
            "導出腳本成功！腳本的腳本檔案名是%s" % target, parent=self)

    def _simpleyou_action(self):
        # 清單14D：原只彈訊息未接 qm_tools.export_qmn（Step14N 已
        # 實作自有 qmn 封裝）；STRING 62128 證書提示原文＋62129
        # 成功文字。原版 qmn 為加密格式（STRING 32885），本封裝
        # 與原版不互通，明說降級。
        if export_qmn is None:
            messagebox.showerror("製作簡單遊腳本",
                                 "qm_tools.export_qmn 未載入。",
                                 parent=self)
            return
        if not messagebox.askokcancel(
                "製作簡單遊腳本",
                "使用這個功能需要導入簡單游作者的授權證書，是否立刻導入？\n"
                "溫馨提示：證書可在簡單游作者後臺下載。\n\n"
                "本復刻版無證書驗證，將直接產生自有封裝 .qmn"
                "（與原版簡單遊加密 qmn 不互通）。", parent=self):
            return
        if not self.save():
            return
        target = filedialog.asksaveasfilename(
            title="製作簡單遊腳本", defaultextension=".qmn",
            filetypes=[("簡單遊腳本", "*.qmn"), ("所有檔案", "*.*")],
            initialfile=os.path.splitext(os.path.basename(
                getattr(self.qscript, "path", "") or "腳本.Q"))[0] + ".qmn",
            parent=self)
        if not target:
            return
        try:
            export_qmn(self.qscript, target,
                       attachments=self._attachments())
        except Exception as exc:
            # STRING 62160 原文＋細節（清單33）
            messagebox.showerror(
                "製作簡單遊腳本",
                "出現問題，加密不成功。\n產生 qmn 失敗：%s" % exc,
                parent=self)
            return
        self.status.configure(text="已製作簡單遊腳本：%s" % target)
        # STRING 62129：原版成功後詢問開資料夾並 /select 選取
        # （0x48aa70）；本版封裝未加密，降級說明一併顯示
        if messagebox.askyesno(
                "製作簡單遊腳本",
                "成功生成簡單遊加密腳本(qmn格式)，是否打開腳本所在"
                "資料夾？\n已輸出：%s\n（本復刻版自有封裝，未加密、"
                "與原版不互通）" % target, parent=self):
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

    def _encrypt_action(self):
        # MENU 348 製作加密腳本。Step14 接線：與主視窗同一 .Qe 簡單
        # 封裝（base64，非原版 qme 加密格式，明說降級）。
        if not self.save():
            return
        path = getattr(self.qscript, "path", "") or ""
        target = filedialog.asksaveasfilename(
            title="製作加密腳本", defaultextension=".Qe",
            filetypes=[("加密腳本", "*.Qe"), ("所有檔案", "*.*")],
            initialfile=os.path.splitext(os.path.basename(path))[0]
            + ".Qe", parent=self)
        if not target:
            return
        try:
            import base64 as _b64
            with open(path, "rb") as fh:
                data = _b64.b64encode(fh.read())
            with open(target, "wb") as fh:
                fh.write(b"QM-PY-ENCRYPTED-1\n" + data)
        except OSError as exc:
            # STRING 62160 出現問題，加密不成功。
            messagebox.showerror(
                "製作加密腳本", "出現問題，加密不成功。\n%s" % exc,
                parent=self)
            return
        self.status.configure(text="已製作加密腳本：%s" % target)
        # STRING 62161 加密已成功完成。（降級格式註明保留）
        messagebox.showinfo(
            "製作加密腳本",
            "加密已成功完成。\n已輸出：%s\n"
            "（本復刻版簡單封裝格式，非原版加密格式，"
            "原版按鍵精靈無法直接開啟；本程式可開啟運行。）" % target,
            parent=self)

    def _share_action(self):
        # DIALOG 184 分享腳本源碼：原版連網頁面（僅「請稍侯...」），
        # 本復刻版不連網，本地顯示源碼供複製/存檔（降級）。
        # Step14 接線：舊版只彈訊息。
        self._sync_to_qscript()
        win = tk.Toplevel(self)
        win.title("分享腳本源碼")
        win.configure(bg=COLOR_BG)
        win.geometry("690x610")
        win.minsize(540, 460)  # Step15B
        win.transient(self)
        set_window_icon(win)
        tk.Label(win, text=getattr(self.qscript, "description", "")
                 or "未命名腳本", font=FONT_BOLD, bg=COLOR_BG).pack(
                     anchor="w", padx=10, pady=(8, 4))
        text = tk.Text(win, font=FONT, wrap="none", bg="white",
                       relief="sunken", borderwidth=1)
        text.insert("1.0", self.get_code())
        _ys = self._thin_scrollbar(win, command=text.yview)  # Step16 補捲軸
        _xs = self._thin_scrollbar(win, orient="horizontal",
                                   command=text.xview)
        text.configure(yscrollcommand=_ys.set, xscrollcommand=_xs.set)
        _xs.pack(side="bottom", fill="x", padx=10)
        _ys.pack(side="right", fill="y", pady=4)
        text.pack(fill="both", expand=True, padx=(10, 0), pady=4)
        bar = tk.Frame(win, bg=COLOR_BG)
        bar.pack(fill="x", padx=10, pady=8)

        def copy_all():
            self.clipboard_clear()
            self.clipboard_append(text.get("1.0", "end-1c"))
            self.status.configure(text="腳本源碼已複製到剪貼板。")

        def save_file():
            target = filedialog.asksaveasfilename(
                title="分享腳本源碼", defaultextension=".Q",
                filetypes=[("按鍵精靈腳本", "*.Q"), ("文字檔", "*.txt")],
                parent=win)
            if target:
                try:
                    with open(target, "w", encoding="utf-8") as fh:
                        fh.write(text.get("1.0", "end-1c"))
                    self.status.configure(
                        text="已保存腳本源碼：%s" % target)
                except OSError as exc:
                    messagebox.showerror("分享腳本源碼",
                                         "失敗：%s" % exc, parent=win)
        copy_btn = ttk.Button(bar, text="複製到剪貼板", command=copy_all)
        copy_btn.pack(side="left", padx=4)
        save_btn = ttk.Button(bar, text="保存為檔案", command=save_file)
        save_btn.pack(side="left", padx=4)
        close_btn = ttk.Button(bar, text="關閉", command=win.destroy)
        close_btn.pack(side="right", padx=4)
        center_window(win, self)
        _dialog_keys(win, [text, copy_btn, save_btn, close_btn],
                     focus=text, on_escape=win.destroy)
        return win

    # ------------------------------------------------ Step13 神盾
    def _shield_controller(self):
        ctl = getattr(self, "_shield", None)
        if ctl is None and qm_shield is not None:
            def _running():
                # 與主視窗共用狀態檔：合併既有清單＋本編輯器調試中腳本
                scripts = list(qm_shield.load_state(
                    qm_shield.default_state_path()).get(
                        "running_scripts", []))
                path = getattr(self.qscript, "path", None)
                if path and self._is_debugging() and path not in scripts:
                    scripts.append(path)
                return scripts
            ctl = qm_shield.ShieldController(
                self, get_running=_running,
                restart_script=lambda _p: (not self._is_debugging())
                and self.debug_run())
            self._shield = ctl
        return ctl

    def _shield_action(self):
        """神盾按鈕：離線降級六型選單（MENU 264 原文 id 32870-32875；
        原版為 DIALOG 471 網頁選型，清單33）。"""
        ctl = self._shield_controller()
        if ctl is None:
            messagebox.showerror("神盾", "神盾模組 qm_shield.py 載入失敗。",
                                 parent=self)
            return
        menu = qm_shield.build_shield_menu(
            self, ctl, self._shield_activate,
            on_register=lambda: qm_shield.show_register_dialog(self),
            font=FONT)
        btn = self._toolbar_buttons.get("shield")
        menu.tk_popup(btn.winfo_rootx(),
                      btn.winfo_rooty() + btn.winfo_height())

    def _shield_activate(self, label):
        ctl = self._shield_controller()
        if label is None:   # 停止神盾（復刻版，原版選單無此項）
            ctl.deactivate()
            self.status.configure(text="神盾已停止（復刻版用戶態保護）")
            return
        ok, msg = ctl.activate(label)
        if ok and ctl.active:
            self.status.configure(
                text="神盾已啟動：%s（用戶態降級保護）" % label)
        (messagebox.showinfo if ok else messagebox.showerror)(
            "神盾", msg, parent=self)

    def _member_action(self):
        messagebox.showinfo(
            "會員",
            "會員為原版線上帳號服務，本復刻版未連接，"
            "本地功能不受影響。", parent=self)

    def _settings_action(self):
        messagebox.showinfo(
            "設置", "軟體設置在主視窗右上「設置」中調整"
            "（主題/熱鍵/腳本格式等）。", parent=self)

    def _feedback_action(self):
        messagebox.showinfo(
            "反饋", "原版反饋為線上服務；本復刻版不連網。", parent=self)

    # ------------------------------------------------------------ 主體版面
    def _build_body(self):
        body = ttk.Frame(self)
        body.pack(fill="both", expand=True, padx=0, pady=0)  # video6 貼邊
        # 清單33-E：body 尺寸由 pack expand 決定（視窗 geometry/
        # minsize 已固定），不可讓 grid req 反向決定。界面/附件頁
        # 清欄 minsize 並 grid_remove 左右/底部後，body req 塌成
        # 77x1（中央 holder grid_propagate(False) req=1），Tk grid
        # 在 master 實際尺寸未變時不重排 slave，設計器卡在舊中央
        # 欄（x=438 寬550）直到手動 resize。propagate(False) 後
        # grid 恆依 body 實際尺寸排版，切頁即撐滿。
        body.grid_propagate(False)
        body.rowconfigure(0, weight=1)
        body.rowconfigure(1, weight=0)
        # chang 截圖量測(1918px)：左欄75/命令面板370/中央1175/右298
        body.columnconfigure(0, weight=0)
        body.columnconfigure(1, weight=0, minsize=362)  # video6 左面板約362@1284
        body.columnconfigure(2, weight=100, minsize=480)
        body.columnconfigure(3, weight=0, minsize=292)  # video6 右欄含icon條約292
        self._body = body

        rail = tk.Frame(body, bg="#d9d9d9", width=76)  # PIL rail w~72-76  # video6 rail寬92底#d8d8d8
        rail.grid(row=0, column=0, rowspan=2, sticky="ns")
        rail.pack_propagate(False)
        self._rail_buttons = {}
        # Step10：左欄照原版截圖只有 腳本/界面/附件（屬性在右側）
        for mode, icon, text in (("script", "script", "腳本"),
                                 ("ui", "ui", "界面"),
                                 ("attach", "attach", "附件")):
            btn = _RailButton(rail, icon, text,
                              lambda m=mode: self._switch_left(m))
            btn.pack(pady=(3, 3), padx=5)  # pitch ~72
            self._rail_buttons[mode] = btn

        # 左側面板（堆疊切換）
        self._left_holder = ttk.Frame(body)
        self._left_holder.grid(row=0, column=1, rowspan=2, sticky="nsew", padx=(0, 2))  # 原版左欄通高
        self._left_holder.grid_propagate(False)  # Step14I 左欄固定355,表單req417不撐大
        self._left_holder.rowconfigure(0, weight=1)
        self._left_holder.columnconfigure(0, weight=1)
        self._left_panels = {}
        self._build_commands_panel()
        self._build_attach_panel()
        self._build_props_form_panel()
        for panel in self._left_panels.values():
            panel.grid(row=0, column=0, sticky="nsew")

        # 中央（腳本編輯 / 界面設計器 堆疊切換）
        self._center_holder = ttk.Frame(body)
        self._center_holder.grid(row=0, column=2, sticky="nsew")
        self._center_holder.grid_propagate(False)  # Step15B 欄寬由body mins決定,req不撐爆
        self._center_holder.rowconfigure(0, weight=1)
        self._center_holder.columnconfigure(0, weight=1)
        self._build_center()
        self._center.grid(row=0, column=0, sticky="nsew")
        if DesignerPanel is not None:
            self.designer = DesignerPanel(
                self._center_holder, self.qscript,
                on_change=self._designer_changed,
                on_exit=lambda: self._switch_left("script"),
                fit_scale=True)
            self.designer.grid(row=0, column=0, sticky="nsew")
        else:
            self.designer = None
        self._center.tkraise()

        # 右側腳本屬性
        self._right_holder = ttk.Frame(body)
        self._right_holder.grid(row=0, column=3, sticky="nsew", padx=(2, 0))
        self._right_holder.grid_propagate(False)  # Step15B 同上,1024右欄不被裁
        self._right_holder.pack_propagate(False)  # Step15B 右欄pack子控件req302不撐爆欄寬
        self._build_right(self._right_holder)
        # 底部幫助/調試區只在中央+右側下方（截圖 x≈490 起，左欄通高）
        self._bottom_holder = ttk.Frame(body)
        self._bottom_holder.grid(row=1, column=2, columnspan=2,
                                 sticky="ew", padx=(0, 0), pady=(2, 0))
        self.bind("<Configure>", lambda e: self._apply_body_mins()
                  if e.widget is self else None, add="+")  # Step15B
        self._switch_left("script")

    def _apply_body_mins(self):
        body = getattr(self, "_body", None)
        if body is None:
            return
        if getattr(self, "_left_mode", "script") in ("ui", "attach") \
                or getattr(self, "_layout_mode", "standard") == "compact":
            mins = (0, 0, 0)   # 清單37B 精簡布局：中央獨佔
        elif self.winfo_width() < 1150:
            mins = (300, 360, 240)  # Step15B 總和+rail92=992<1024minsize
        else:
            mins = (362, 480, 292)
        mins = list(mins)
        if getattr(self, "_left_collapsed", False):
            mins[0] = 0
        if getattr(self, "_right_collapsed", False):
            mins[2] = 0
        for col, size in zip((1, 2, 3), mins):
            body.columnconfigure(col, minsize=size)

    def _switch_left(self, mode):
        # 清單14D：已在界面頁再點 rail「界面」原 designer.reload()
        # 重載，會丟棄設計器未保存修改；同頁重點只確保顯示
        same_ui = (mode == "ui"
                   and getattr(self, "_left_mode", None) == "ui"
                   and getattr(self, "designer", None) is not None)
        self._left_mode = mode
        for name, btn in self._rail_buttons.items():
            btn.set_selected(name == mode)
        attach_page = getattr(self, "_attach_page", None)
        # Step15-A：全寬頁（界面/附件）清 body 欄 minsize，
        # 否則欄寬總和1226在1057視窗溢出、右欄被裁；回腳本頁還原
        # Step15B：腳本頁 mins 亦隨視窗寬收斂（1024/1057 右欄不被裁），
        # >=1150 維持 video6 量測 362/480/292。
        self._apply_body_mins()
        if mode == "attach" and attach_page is not None:
            # Step13 附件頁照原版截圖全頁：rail 以右整片（工具列+列表+預覽）
            self._left_holder.grid_remove()
            self._right_holder.grid_remove()
            self._center_holder.grid_remove()
            self._bottom_holder.grid_remove()
            attach_page.grid(row=0, column=1, columnspan=3, rowspan=2,
                             sticky="nsew")
            attach_page.tkraise()
            self._refresh_attach_list()
            return
        if attach_page is not None:
            attach_page.grid_remove()
        if mode == "ui" and self.designer is not None:
            # Step15-A：設計器照原版 designer_original_chang.png 佔
            # rail 以右整片（工具箱+畫布+屬性+自帶幫助一層）。
            # 舊版只 grid_remove 左右欄，body 欄 minsize 362/292
            # 仍佔位，中央被擠成窄條、左/右下大片空白，且編輯器
            # 底部幫助與設計器幫助重複兩層。改中央跨欄1-3、跨
            # 兩列並隱藏編輯器底部區，最大化時隨 weight 伸展。
            self.designer.qscript = self.qscript
            if not same_ui:
                self.designer.reload()
            self._left_holder.grid_remove()
            self._right_holder.grid_remove()
            self._bottom_holder.grid_remove()
            self._center_holder.grid(row=0, column=1, columnspan=3,
                                     rowspan=2, sticky="nsew")
            self.designer.tkraise()
            return
        # 清單37B 精簡布局：中央跨欄獨佔，命令/屬性/底部全隱藏
        # （界面/附件全寬頁不受影響，上面已 return）
        if getattr(self, "_layout_mode", "standard") == "compact":
            self._left_holder.grid_remove()
            self._right_holder.grid_remove()
            self._bottom_holder.grid_remove()
            self._center_holder.grid(row=0, column=1, columnspan=3,
                                     rowspan=2, sticky="nsew")
            self._center.tkraise()
            return
        self._center_holder.grid(row=0, column=2, columnspan=1,
                                 rowspan=1, sticky="nsew")
        # 清單14D：點 rail 回腳本頁即重開圖釘收合的左欄
        if getattr(self, "_left_collapsed", False):
            self._left_collapsed = False
            self._apply_body_mins()
            self._refresh_pin_reopen()
        self._left_holder.grid()
        if not getattr(self, "_right_collapsed", False):
            self._right_holder.grid()
        self._bottom_holder.grid(row=1, column=2, columnspan=2,
                                 sticky="ew", padx=(0, 0), pady=(2, 0))
        self._center.tkraise()
        panel = self._left_panels.get(
            {"script": "commands", "props": "props",
             "ui": "commands"}[mode])
        if panel is not None:
            panel.tkraise()
        if mode == "props":
            self._load_props_form()

    def _toggle_pin(self, side):
        """圖釘收合/展開左命令欄或右屬性欄（清單14D）。

        原版圖釘行為無反編譯證據（video6 只有圖示），收合為
        推定；原兩顆 📌 為無反應裝飾標籤。收合後底部標題列
        出現重開連結，左欄亦可點 rail「腳本」重開。"""
        if side == "left":
            self._left_collapsed = not self._left_collapsed
            if self._left_collapsed:
                self._left_holder.grid_remove()
            else:
                self._left_holder.grid()
            collapsed = self._left_collapsed
            name = "左側命令欄"
        else:
            self._right_collapsed = not self._right_collapsed
            if self._right_collapsed:
                self._right_holder.grid_remove()
            else:
                self._right_holder.grid()
            collapsed = self._right_collapsed
            name = "右側屬性欄"
        self._apply_body_mins()
        self._refresh_pin_reopen()
        self.status.configure(
            text="%s已%s" % (name, "收合（點底部連結重開）"
                             if collapsed else "展開"))
        return collapsed

    def _refresh_pin_reopen(self):
        bar = getattr(self, "_pin_reopen_bar", None)
        if bar is None:
            return
        for w in bar.winfo_children():
            w.destroy()
        for side, text, collapsed in (
                ("left", "命令欄", getattr(self, "_left_collapsed", False)),
                ("right", "屬性欄",
                 getattr(self, "_right_collapsed", False))):
            if collapsed:
                lb = tk.Label(bar, text="📌" + text, font=FONT_SMALL,
                              bg="#e7e7e7", fg="#0000ee", cursor="hand2",
                              underline=True)
                lb.pack(side="left", padx=4)
                lb.bind("<Button-1>",
                        lambda _e, sd=side: self._toggle_pin(sd))

    def _designer_changed(self):
        self._modified = True
        self._refresh_props_tree()

    # ------------------------------------------------------------ 左：命令面板
    def _thin_scrollbar(self, parent, orient="vertical", command=None):
        """細捲軸（影片幀 f001-f019：約11px、淺灰軌、灰色滑塊、上下小箭頭）。"""
        # 取色：軌 #f0f0f0、thumb 細線 #858585（editor 截圖 430,700）；
        # tk 捲軸 thumb 為整寬，無法呈現原版約 3px 細線，寬度維持 12
        return tk.Scrollbar(parent, orient=orient, command=command, width=12,
                            troughcolor="#f0f0f0", bg="#858585",
                            activebackground="#6e6e6e", relief="flat",
                            borderwidth=0, elementborderwidth=0,
                            highlightthickness=0)

    def _bind_wheel(self, widget, scroll, recursive=True,
                    include_all=False):
        """滑鼠滾輪捲動：Windows <MouseWheel> + Linux <Button-4/5>。
        scroll(units) 由呼叫端提供；遞迴綁子控件（自有捲動的列表除外；
        include_all=True 時連下拉框等子控件也捲外層面板，Step16）。
        recursive=False 只綁本體，避免 canvas+inner 重複綁造成雙倍捲動。"""
        def handler(event):
            if getattr(event, "num", None) == 4:
                units = -3
            elif getattr(event, "num", None) == 5:
                units = 3
            else:
                units = -3 if event.delta > 0 else 3
            scroll(units)
            return "break"
        stack = [widget]
        while stack:
            w = stack.pop()
            if (not include_all and w is not widget
                    and w.winfo_class() in (
                        "Listbox", "Text", "Treeview", "TCombobox")):
                continue
            for seq in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
                w.bind(seq, handler, add="+")
            if recursive:
                stack.extend(w.winfo_children())

    def _build_commands_panel(self):
        panel = ttk.Frame(self._left_holder)
        self._left_panels["commands"] = panel
        # video6 左欄標題列：高約26、淺灰漸層（平色 #e7e7e7）、右端圖釘
        head = tk.Frame(panel, bg="#e9e9e9", height=26)
        head.pack(fill="x")
        head.pack_propagate(False)
        self._left_title_label = tk.Label(head, text="基本命令", font=self._LEFT_FONT_BOLD,
                                          bg="#e9e9e9", fg="#191919")
        self._left_title_label.pack(side="left", padx=8)
        _pin = tk.Label(head, text="📌", font=FONT_SMALL, bg="#e9e9e9",
                        cursor="hand2")
        _pin.pack(side="right", padx=8)
        _pin.bind("<Button-1>", lambda _e: self._toggle_pin("left"))
        _Tooltip(_pin, "收合/展開命令欄")
        self._left_pin = _pin
        notebook = ttk.Notebook(panel)
        self._cmd_notebook = notebook
        notebook.pack(fill="both", expand=True)
        basic = ttk.Frame(notebook)
        notebook.add(basic, text="基本命令")
        self._build_basic_commands(basic)
        # 原版流程：抓抓存點在 qmacro.ini [Position]，編輯器
        # 「滑鼠移到/如果點」下拉即 P1..P10 儲存點，選了按插入→。
        # 先前欄位寫死預設 P1 且封鎖插入、從未讀取抓點，抓到
        # 座標也插不進去；開啟編輯器先載入既有儲存點回填。
        self._picker_points = []
        try:
            _ini = CONFIG_PATH
            _saved = PickerWindow._read_saved_points(_ini)
            self._apply_picker_points(
                [(i + 1, int(p["x"]), int(p["y"]),
                  str(p["bgr"]).zfill(6)[-6:])
                 for i, p in enumerate(_saved) if p])
        except Exception:
            pass
        for _combo in (self._ms_point, self._ctl_point):
            _combo.bind("<<ComboboxSelected>>",
                        self._point_combo_selected, add="+")
        all_tab = ttk.Frame(notebook)
        notebook.add(all_tab, text="全部命令")
        notebook.bind("<<NotebookTabChanged>>", lambda _e:
                      self._left_title_label.configure(
                          text=notebook.tab(notebook.select(), "text")))
        # 全部命令（影片 f017-f019 / DIALOG 363）：搜索框+「搜索命令」鈕
        search_row = ttk.Frame(all_tab)
        search_row.pack(fill="x", padx=4, pady=4)
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *a: self._build_command_tree())
        search_entry = ttk.Entry(search_row, textvariable=self.search_var,
                                 font=FONT)
        search_entry.pack(side="left", fill="x", expand=True)
        search_entry.bind("<Return>", lambda _e: self._build_command_tree())
        ttk.Button(search_row, text="搜索命令", width=9,
                   command=self._search_commands).pack(side="right", padx=(4, 0))
        # 底部區：未選命令=插入框+插入→（f017）；選鍵盤命令=參數表單（原圖）
        self._cmd_bottom = ttk.Frame(all_tab)
        self._cmd_bottom.pack(side="bottom", fill="x", padx=4, pady=4)
        insert_row = ttk.Frame(self._cmd_bottom)
        self._cmd_insert_row = insert_row
        insert_row.pack(fill="x")
        self._cmd_insert_var = tk.StringVar()
        ttk.Entry(insert_row, textvariable=self._cmd_insert_var,
                  font=FONT).pack(side="left", fill="x", expand=True)
        ttk.Button(insert_row, text="插入→", width=8,
                   command=self._insert_command).pack(side="right", padx=(4, 0))
        # 鍵盤命令參數表單（原圖底部：按鍵/類型彈起/執行次數1/插入→/模擬提示）
        kb_form = ttk.Frame(self._cmd_bottom)
        self._cmd_kb_form = kb_form
        head = ttk.Frame(kb_form)
        head.pack(fill="x", padx=4, pady=(2, 0))
        for text, w in (("按鍵", 12), ("類型", 9), ("執行次數", 8)):
            ttk.Label(head, text=text, font=FONT_SMALL, width=w).pack(side="left")
        row = ttk.Frame(kb_form)
        row.pack(fill="x", padx=4)
        self._cmd_kb_key = tk.StringVar()
        _cmd_kb_entry = ttk.Entry(row, textvariable=self._cmd_kb_key,
                                  width=11, font=FONT)
        _cmd_kb_entry.pack(side="left", padx=2)
        # 清單20：全部命令底部鍵盤表單按鍵欄同樣擷取特殊鍵
        self._bind_key_name_entry(_cmd_kb_entry, self._cmd_kb_key)
        self._cmd_kb_type = ttk.Combobox(
            row, values=["按鍵", "按下", "彈起"], state="readonly",
            width=7, font=FONT)
        self._cmd_kb_type.current(2)
        self._cmd_kb_type.pack(side="left", padx=2)
        self._cmd_kb_count = tk.StringVar(value="1")
        ttk.Entry(row, textvariable=self._cmd_kb_count, width=5,
                  font=FONT).pack(side="left", padx=2)
        ttk.Button(row, text="插入→", width=8,
                   command=self._insert_cmd_keyboard).pack(side="right", padx=2)
        ttk.Label(kb_form, text="在[其他命令]中可以設定模擬方式",
                  font=FONT_SMALL).pack(anchor="w", padx=4, pady=2)
        # 命令樹：Canvas 自繪虛線/+-展開符/圖示（ttk Treeview 無虛線）
        tree_frame = ttk.Frame(all_tab)
        tree_frame.pack(fill="both", expand=True, padx=4)
        self.cmd_tree = tk.Canvas(tree_frame, bg="white",
                                  highlightthickness=0,
                                  yscrollincrement=21,
                                  xscrollincrement=24)
        tree_scroll = self._thin_scrollbar(tree_frame,
                                           command=self.cmd_tree.yview)
        tree_xscroll = self._thin_scrollbar(
            tree_frame, orient="horizontal", command=self.cmd_tree.xview)
        self.cmd_tree.configure(yscrollcommand=tree_scroll.set,
                                xscrollcommand=tree_xscroll.set)
        # Step16：捲軸先 pack 保留寬度，否則 expand 的 canvas 先佔滿
        # 整欄、捲軸被擠成 0 寬未 mapped（基本命令捲軸消失同根因）。
        tree_xscroll.pack(side="bottom", fill="x")
        tree_scroll.pack(side="right", fill="y")
        self.cmd_tree.pack(side="left", fill="both", expand=True)
        self._cmd_tree_scroll = tree_scroll
        self._cmd_tree_xscroll = tree_xscroll
        self.cmd_tree.bind("<Button-1>", self._cmd_tree_click)
        self.cmd_tree.bind("<Double-1>", self._cmd_tree_double)
        self._bind_wheel(self.cmd_tree,
                         lambda u: self.cmd_tree.yview_scroll(u, "units"))
        self._cmd_rows = []       # 可見列 [{text,node,depth,open,children,insert}]
        self._cmd_selected = None
        self._build_command_tree()

    # 左欄取色（PIL 眾數，editor_original_chang.png 無損截圖優先；
    # video7 影格經壓縮，同一底色量到 #b5bcd3，差異見回報）：
    # 面板底 #f3f3f3 (110,700)-(390,900)；分類標題/插入鈕底
    # #b5bed6 (110,170)-(220,188)/(350,230)-(400,248)；標題邊框
    # #363940 (343,239)；標籤字 #191919；標題/插入字 #121316；
    # 連結字核心像素 #1919ef；分隔線 #a8a8a8 (y325/465)；輸入框
    # 底 #ffffff、邊近無（邊緣 #f4f4f4）；捲軸軌 #f0f0f0、thumb
    # 細線 #858585 (430,700)；radio 選取 #0961b3 (f_003)；圖示框
    # 底 #dfdfdf、框 #9098b8 (f_006)；綠字 #398336；黃底例子
    # #fafacd、其標題 #d8dbc7、選取列 #2960bd (f_008)。
    _LEFT_BG = "#f3f3f3"
    _LEFT_BLUE = "#b5bed6"
    _LEFT_BORDER = "#363940"
    _LEFT_FG = "#191919"
    _LEFT_FG_DARK = "#121316"
    _LEFT_LINK = "#1919ef"
    _LEFT_SEP = "#a8a8a8"
    # 清單21 使用者指示字體粗一點大一點：全圖截圖量測原版
    # 標籤字高約17-18px、復刻約13-14px（FONT 10pt），左欄
    # 命令面板改 11pt、標籤/連結加粗，列高25->27 防裁切。
    # 範圍僅編輯器命令面板，不擴及主視窗/設計器（無量測證據）。
    _LEFT_FONT = ("微軟正黑體", 11)
    _LEFT_FONT_BOLD = ("微軟正黑體", 11, "bold")
    _LEFT_ROW_H = 27

    _ACCORDION_ICONS = {"鍵盤命令": ("main_new", 2),
                        "滑鼠命令": ("hand", 1),
                        "控制命令": ("run", 1),
                        "顏色/圖形命令": ("picker_app", 2),
                        "其它命令": ("tools", 3),
                        "插件命令": ("box", 3)}

    def _accordion(self, parent, title, expanded=False):
        """區段標題：原版量測（video7 f_001/f_002、editor 截圖）
        標題列 x122-421 w300 h24-25、列距 32（間隙 8）、底
        #b5bed6、標題置中、右雙圈箭頭；hover 時標題轉白、箭頭
        圈轉藍（f_001）。內容區底 #f3f3f3 與面板同色（不透明），
        展開後表單在標題下方。回傳內容 frame。"""
        holder = tk.Frame(parent, bg=self._LEFT_BG)
        holder.pack(fill="x", padx=20, pady=4)
        body = tk.Frame(holder, bg=self._LEFT_BG)
        state = {"open": expanded, "hover": False}
        if not hasattr(self, "_accordions"):
            self._accordions = []
        entry = {"title": title, "state": state, "body": body,
                 "header": None, "arrow": None, "holder": holder}
        self._accordions.append(entry)
        header = tk.Canvas(holder, width=306, height=27, bg=self._LEFT_BG,
                           highlightthickness=0, cursor="hand2")
        header.pack(fill="x")

        def draw(_event=None):
            w = max(header.winfo_width(), 120)
            header.delete("all")
            r, h = 6, 27
            for x0, y0 in ((0, 0), (w - 2 * r, 0), (0, h - 2 * r),
                           (w - 2 * r, h - 2 * r)):
                header.create_oval(x0, y0, x0 + 2 * r, y0 + 2 * r,
                                   fill=self._LEFT_BLUE,
                                   outline=self._LEFT_BORDER)
            header.create_rectangle(r, 0, w - r, h, fill=self._LEFT_BLUE,
                                    outline="")
            header.create_rectangle(0, r, w, h - r, fill=self._LEFT_BLUE,
                                    outline="")
            header.create_line(r, 0, w - r, 0, fill=self._LEFT_BORDER)
            header.create_line(r, h - 1, w - r, h - 1,
                               fill=self._LEFT_BORDER)
            header.create_text(
                w / 2, h / 2 + 1, text=title, font=(FONT_BOLD[0], 12, "bold"),
                fill="#ffffff" if state["hover"] else self._LEFT_FG_DARK)
            cx, cy = w - 24, h / 2
            ring = "#4241a8" if state["hover"] else "#838794"
            header.create_oval(cx - 9, cy - 9, cx + 9, cy + 9,
                               outline=ring)
            header.create_oval(cx - 6, cy - 6, cx + 6, cy + 6,
                               outline=ring)
            header.create_text(cx, cy, text="⌃" if state["open"] else "⌄",
                               font=(FONT_SMALL[0], 10, "bold"),
                               fill="#4241a8" if state["hover"]
                               else "#3c3f51")

        def toggle():
            state["open"] = not state["open"]
            draw()
            if state["open"]:
                body.pack(fill="x", pady=(4, 2))
            else:
                body.pack_forget()
            refresh = getattr(self, "_refresh_basic_scroll", None)
            if refresh is not None:
                self.after_idle(
                    lambda: refresh(scroll_to=holder if state["open"]
                                    else None))
        entry["toggle"] = toggle
        entry["header"] = header
        entry["arrow"] = header
        header.bind("<Configure>", draw)
        header.bind("<Button-1>", lambda _e: toggle())
        header.bind("<Enter>", lambda _e: (state.update(hover=True),
                                           draw()))
        header.bind("<Leave>", lambda _e: (state.update(hover=False),
                                           draw()))
        if expanded:
            body.pack(fill="x", pady=(4, 2))
        return body

    # ---- 左欄表單小工具：固定像素欄寬（原版內容寬 306：
    # x122-428，插入鈕 x366 w63 h25，欄位右緣約 x354）----
    def _left_row(self, parent, widths, pady=0, row_h=27):
        row = tk.Frame(parent, bg=self._LEFT_BG)
        row.pack(fill="x", pady=pady)
        for i, w in enumerate(widths):
            row.columnconfigure(i, minsize=w)
        row.rowconfigure(0, minsize=row_h)
        return row

    def _left_label(self, parent, text, **kw):
        return tk.Label(parent, text=text, font=self._LEFT_FONT_BOLD,
                        bg=self._LEFT_BG, fg=self._LEFT_FG,
                        anchor="w", **kw)

    def _left_note(self, parent, text, pady=(4, 0)):
        self._left_label(parent, text, wraplength=306,
                         justify="left").pack(anchor="w", pady=pady)

    def _left_sep(self, parent):
        tk.Frame(parent, bg=self._LEFT_SEP, height=1).pack(
            fill="x", pady=(7, 7))

    def _left_entry(self, parent, width, default="", justify="left"):
        """固定像素寬輸入框（白底、近無邊框，照原版）；回傳 StringVar。"""
        var = tk.StringVar(value=default)
        holder = tk.Frame(parent, bg=self._LEFT_BG, width=width, height=self._LEFT_ROW_H)
        holder.pack_propagate(False)
        tk.Entry(holder, textvariable=var, font=self._LEFT_FONT, bg="#ffffff",
                 fg=self._LEFT_FG, relief="flat", borderwidth=0,
                 highlightthickness=1, highlightbackground="#f0f0f0",
                 highlightcolor=self._LEFT_SEP, justify=justify,
                 insertbackground=self._LEFT_FG).pack(fill="both",
                                                      expand=True)
        return var, holder

    def _left_combo(self, parent, values, width, readonly=True):
        holder = tk.Frame(parent, bg=self._LEFT_BG, width=width, height=self._LEFT_ROW_H)
        holder.pack_propagate(False)
        combo = ttk.Combobox(holder, values=values, font=self._LEFT_FONT,
                             style="Left.TCombobox",
                             state="readonly" if readonly else "normal")
        combo.pack(fill="both", expand=True)
        return combo, holder

    def _insert_button(self, parent, func):
        """插入→鈕：原版 63x25、底 #b5bed6、邊 #363940、字 #121316。"""
        holder = tk.Frame(parent, bg=self._LEFT_BG, width=63, height=self._LEFT_ROW_H)
        holder.pack_propagate(False)
        tk.Button(holder, text="插入→", font=self._LEFT_FONT_BOLD,
                  bg=self._LEFT_BLUE, fg=self._LEFT_FG_DARK,
                  activebackground=self._LEFT_BLUE,
                  activeforeground=self._LEFT_FG_DARK,
                  relief="solid", borderwidth=1, highlightthickness=0,
                  command=func).pack(fill="both", expand=True)
        return holder

    def _left_link_action(self, text):
        """左欄連結分流（清單14D：原 14 條連結全開學習中心
        第一課，點哪條都一樣）。依連結文字開對應課程或底部
        幫助；對映為推定（原版連結目標無反編譯證據）。"""
        lesson = {"如何使用鍵盤命令": 0, "如何使用滑鼠命令": 0,
                  "如何使用控制命令？": 1, "如何使用圖形/顏色命令？": 3,
                  "如何使用其他命令？": 0, "如何使用插件命令？": 4,
                  "例子": 0}.get(text)
        if text == "如何選擇模擬方式":
            self._open_bottom()
            self._select_bottom(self._help_tab)
            self._set_help(
                "模擬方式（STRING 61933 SetSimMode）：\n"
                "0 普通模擬、1 硬體模擬、2 超級模擬。\n"
                "在「其它命令」分類的「設置模擬方式」插入 SetSimMode，"
                "硬體模擬僅支援 PS2(圓口)鍵盤和滑鼠。")
            self.status.configure(text="模擬方式說明已顯示在底部幫助")
            return
        win = self.open_learning()
        if lesson is not None and hasattr(self, "_lesson_list"):
            self._lesson_list.selection_clear(0, "end")
            self._lesson_list.selection_set(lesson)
            self._show_lesson()
        return win

    def _left_links(self, parent, texts, align="left"):
        row = tk.Frame(parent, bg=self._LEFT_BG)
        row.pack(fill="x", pady=(6, 8))
        labels = []
        for txt in texts:
            lb = tk.Label(row, text=txt, font=self._LEFT_FONT_BOLD,
                          bg=self._LEFT_BG, fg=self._LEFT_LINK,
                          cursor="hand2", underline=True)
            lb.bind("<Button-1>",
                    lambda _e, t=txt: self._left_link_action(t))
            labels.append(lb)
        if align == "right":
            for lb in reversed(labels):
                lb.pack(side="right", padx=(14, 0))
        elif align == "spread":
            labels[0].pack(side="left")
            if len(labels) > 2:
                labels[1].pack(side="left", padx=(18, 0))
            labels[-1].pack(side="right")
        else:
            for lb in labels:
                lb.pack(side="left", padx=(0, 14))
        return row

    def _left_radios(self, parent, variable, options):
        col = tk.Frame(parent, bg=self._LEFT_BG)
        for text, value in options:
            # ttk radio：Windows 原生藍點（原版選取 #0961b3）；
            # tk.Radiobutton 在 Linux 兩選項都畫藍點、無法分辨
            ttk.Radiobutton(
                col, text=text, variable=variable, value=value,
                style="Left.TRadiobutton").pack(anchor="w", pady=1)
        return col

    def _form_row(self, parent, label=None):
        # 相容舊呼叫（全部命令等）：左欄基本命令已改用 _left_row
        row = ttk.Frame(parent)
        row.pack(fill="x", padx=6, pady=3)
        if label:
            ttk.Label(row, text=label, font=self._LEFT_FONT_BOLD,
                      width=max(9, len(label) * 2 + 1)).pack(side="left")
        return row

    def _entry(self, parent, width=10, default=""):
        var = tk.StringVar(value=default)
        ttk.Entry(parent, textvariable=var, width=width, font=self._LEFT_FONT).pack(
            side="left", padx=2)
        return var

    def _basic_redraw(self):
        """捲動後強制整欄重繪，清除殘影。

        根因：canvas 以 BitBlt 捲動內嵌子視窗，只失效新露出條帶；
        子控件背景若與 canvas/inner 不一致（舊版 canvas/inner 白底、
        ttk 列 #f3f3f3、tk 連結標籤預設 #d9d9d9），未被失效的舊
        文字像素留在原地與新內容重疊。修法：全欄不透明同底
        #f3f3f3（見 _build_basic_commands）＋每次捲動後對 inner
        與所有子控件送 Expose 強制重畫，不靠遮掩。"""
        inner = getattr(self, "_basic_inner", None)
        if inner is None or not inner.winfo_exists():
            return
        self.update_idletasks()
        stack = [inner]
        while stack:
            w = stack.pop()
            try:
                w.event_generate("<Expose>")
            except tk.TclError:
                pass
            stack.extend(w.winfo_children())
        self.update_idletasks()

    def _basic_scroll_units(self, units):
        canvas = getattr(self, "_basic_canvas", None)
        if canvas is not None:
            canvas.yview_scroll(units, "units")
            self.after_idle(self._basic_redraw)

    def _basic_yview(self, *args):
        canvas = getattr(self, "_basic_canvas", None)
        if canvas is not None:
            canvas.yview(*args)
            self.after_idle(self._basic_redraw)

    def _refresh_basic_scroll(self, scroll_to=None):
        """同步基本命令 scrollregion 並夾住 yview。

        inner 高度以 reqheight 明確設定；寬度固定為 canvas 寬
        （舊版 scrollregion 寬用 reqwidth 447 > canvas 346，欄位
        被擠壓/裁切）；開合/捲動後強制重繪防殘影。"""
        canvas = getattr(self, "_basic_canvas", None)
        inner = getattr(self, "_basic_inner", None)
        if canvas is None or inner is None or not canvas.winfo_exists():
            return
        if getattr(self, "_basic_refreshing", False):
            return
        self._basic_refreshing = True
        try:
            inner.update_idletasks()
            total = max(inner.winfo_reqheight(), 1)
            width = max(canvas.winfo_width(), 1)
            canvas.itemconfigure(self._basic_window_id,
                                 width=width, height=total)
            canvas.configure(scrollregion=(0, 0, width, total))
            view_h = max(canvas.winfo_height(), 1)
            max_first = max(0.0, (total - view_h) / float(total))
            if scroll_to is not None:
                inner.update_idletasks()
                top = scroll_to.winfo_y()
                canvas.yview_moveto(min(top / float(total), max_first))
            elif canvas.yview()[0] > max_first:
                canvas.yview_moveto(max_first)
        finally:
            self._basic_refreshing = False
        self.after_idle(self._basic_redraw)

    def _build_basic_commands(self, parent):
        # 下拉框樣式：原版白底欄位、箭頭區近白 #fcfcfc
        style = ttk.Style(self)
        style.configure("Left.TCombobox", fieldbackground="#ffffff",
                        background="#fcfcfc", foreground=self._LEFT_FG,
                        arrowcolor="#666666", bordercolor="#f0f0f0",
                        lightcolor="#ffffff", darkcolor="#ffffff",
                        padding=(4, 2))
        style.configure("Left.TRadiobutton", background=self._LEFT_BG,
                        foreground=self._LEFT_FG, font=FONT)
        style.map("Left.TRadiobutton",
                  background=[("active", self._LEFT_BG)])
        style.map("Left.TCombobox",
                  fieldbackground=[("readonly", "#ffffff")],
                  foreground=[("readonly", self._LEFT_FG)])
        canvas = tk.Canvas(parent, bg=self._LEFT_BG,
                           highlightthickness=0, yscrollincrement=24)
        scrollbar = self._thin_scrollbar(parent, command=self._basic_yview)
        self._basic_canvas = canvas
        inner = tk.Frame(canvas, bg=self._LEFT_BG)
        self._basic_inner = inner
        window_id = canvas.create_window((0, 0), window=inner, anchor="nw")
        self._basic_window_id = window_id
        inner.bind("<Configure>",
                   lambda _e: self._refresh_basic_scroll())
        canvas.bind("<Configure>",
                    lambda e: canvas.itemconfigure(window_id, width=e.width))
        canvas.configure(yscrollcommand=scrollbar.set)
        # 捲軸先 pack 保留寬度，否則 expand 的 canvas 先佔滿整欄
        scrollbar.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)
        self._basic_scrollbar = scrollbar

        # ---- 鍵盤命令（f_002 量測：key x126 w89、類型 x224 w61、
        # 次數 x295 w60、插入 x366 w63；內容左緣 x122 為原點）
        sec = self._accordion(inner, "鍵盤命令")
        row = self._left_row(sec, [93, 71, 74, 5, 63], row_h=18)
        for i, text in enumerate(("按 鍵", "類 型", "執行次數")):
            self._left_label(row, text).grid(row=0, column=i, sticky="w")
        row = self._left_row(sec, [93, 71, 74, 5, 63])
        self._kb_key, _h = self._left_entry(row, 89)
        # 清單20：按鍵欄特殊鍵擷取（Esc/F鍵/方向鍵等填鍵名）
        self._bind_key_name_entry(_h.winfo_children()[0], self._kb_key)
        _h.grid(row=0, column=0, sticky="w")
        self._kb_type, _h = self._left_combo(row, ["按鍵", "按下", "彈起"], 61)
        self._kb_type.current(0)
        _h.grid(row=0, column=1, sticky="w")
        self._kb_count, _h = self._left_entry(row, 60, "1")
        _h.grid(row=0, column=2, sticky="w")
        self._insert_button(row, self._insert_keyboard).grid(
            row=0, column=4, sticky="e")
        self._left_note(sec, "在[其他命令]中可以設定模擬方式")
        self._left_sep(sec)
        row = self._left_row(sec, [84, 149, 10, 63])
        self._left_label(row, "按鍵組合").grid(row=0, column=0, sticky="w")
        # DIALOG 148 id1113 msctls_hotkey32：未設組合鍵顯示「無」
        self._kb_combo, _h = self._left_entry(row, 149, "無")
        self._kb_combo_entry = _h.winfo_children()[0]
        # 清單14D：DIALOG 148 id1113 msctls_hotkey32 為擷取控件。
        # 清單20：改欄位本身綁 <KeyPress> 持續擷取（舊 FocusIn+
        # bind_all 擷取一次後解除，之後變普通輸入框可自由打字；
        # 且 unbind_all 會清掉其他擷取者綁定）。修飾鍵等待主鍵、
        # Esc 擷取（清單19）、Backspace/Delete 清除為「無」。
        self._kb_combo_entry.bind(
            "<KeyPress>",
            lambda e: self._captured_combo(e, self._kb_combo))
        _h.grid(row=0, column=1, sticky="w")
        self._insert_button(row, self._insert_combo).grid(
            row=0, column=3, sticky="e")
        self._left_sep(sec)
        # 等待按鍵：下拉+變數兩列，插入鈕跨兩列置中（f_002）
        block = tk.Frame(sec, bg=self._LEFT_BG)
        block.pack(fill="x")
        for i, w in enumerate([133, 97, 13, 63]):
            block.columnconfigure(i, minsize=w)
        block.rowconfigure(0, minsize=25)
        block.rowconfigure(1, minsize=25)
        self._kb_wait_mode, _h = self._left_combo(
            block, ["腳本暫停，按任意鍵繼續", "腳本暫停，把按鍵碼存入變數"],
            222)
        self._kb_wait_mode.current(0)
        _h.grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 4))
        self._left_label(block, "把按鍵碼存入變數").grid(
            row=1, column=0, sticky="w")
        self._kb_wait_var, _h = self._left_entry(block, 97)
        _h.grid(row=1, column=1, sticky="w")
        self._insert_button(block, self._insert_waitkey).grid(
            row=0, column=3, rowspan=2, sticky="e")
        self._left_sep(sec)
        self._left_label(sec, "查詢按鍵碼").pack(pady=(0, 4))
        row = self._left_row(sec, [46, 106, 79, 75])
        self._left_label(row, "按鍵").grid(row=0, column=0, sticky="w")
        self._kb_query, _h = self._left_entry(row, 106)
        # 清單20：查詢按鍵碼欄同樣擷取特殊鍵（按 Esc 顯示 27）
        self._bind_key_name_entry(_h.winfo_children()[0], self._kb_query)
        _h.grid(row=0, column=1, sticky="w")
        self._left_label(row, "= 按鍵碼").grid(row=0, column=2, sticky="w",
                                             padx=(8, 0))
        self._kb_query_result = self._left_label(row, "")
        self._kb_query_result.configure(bg="#ffffff", anchor="w")
        self._kb_query_result.grid(row=0, column=3, sticky="nsew")
        self._kb_query.trace_add(
            "write", lambda *_a: self._query_keycode())
        self._left_sep(sec)
        self._left_links(sec, ("如何選擇模擬方式", "如何使用鍵盤命令",
                               "例子"), align="spread")

        # ---- 滑鼠命令（f_003/f_004 量測）
        sec = self._accordion(inner, "滑鼠命令")
        row = self._left_row(sec, [15, 131, 82, 15, 63], row_h=18)
        self._left_label(row, "滑鼠動作").grid(row=0, column=1, sticky="w")
        self._left_label(row, "執行次數").grid(row=0, column=2, sticky="w")
        row = self._left_row(sec, [15, 131, 82, 15, 63])
        self._ms_action, _h = self._left_combo(
            row, ["左鍵單擊", "右鍵單擊", "中鍵單擊", "左鍵雙擊",
                  "左鍵按下", "左鍵彈起", "右鍵按下", "右鍵彈起",
                  "中鍵按下", "中鍵彈起"], 122)
        self._ms_action.current(0)
        _h.grid(row=0, column=1, sticky="w")
        self._ms_count, _h = self._left_entry(row, 72, "1")
        _h.grid(row=0, column=2, sticky="w")
        self._insert_button(row, self._insert_mouse_action).grid(
            row=0, column=4, sticky="e")
        self._left_note(sec, "在[其他命令]中可以設定模擬方式")
        self._left_sep(sec)
        self._left_label(sec, "滑鼠移到  坐 標（在上方工具列中抓點）").pack(
            anchor="w", padx=(15, 0), pady=(0, 4))
        row = self._left_row(sec, [22, 206, 15, 63])
        self._ms_point, _h = self._left_combo(row, [], 206, readonly=False)
        # 證據：原版 qmacro.ini [Position] Position0X=358/Position0Y=230
        # （qm_script.QMACRO_DEFAULTS、放大鏡截圖第 1 點一致），顯示的
        # P1 是原版儲存點而非假佔位；按插入→即插入顯示值 MoveTo 358,230。
        # _ms_point_preset 僅標記「仍為預設顯示、可被 ini 儲存點回填
        # 覆寫」，不再封鎖插入（chang 2026-12-26 回報沒反應）。
        self._ms_point.set("P1：X=358 Y=230")
        self._ms_point_preset = True
        _h.grid(row=0, column=1, sticky="w")
        self._ms_point.bind("<KeyRelease>", lambda _e:
                            setattr(self, "_ms_point_preset", False))
        self._ms_point.bind("<<ComboboxSelected>>", lambda _e:
                            setattr(self, "_ms_point_preset", False))
        self._insert_button(row, self._insert_moveto).grid(
            row=0, column=3, sticky="e")
        self._left_note(sec, "在[其他命令]中可以設定模擬方式")
        self._left_sep(sec)
        self._left_label(sec, "滑鼠相對移動  坐 標").pack(
            anchor="w", padx=(15, 0), pady=(0, 4))
        row = self._left_row(sec, [45, 59, 37, 59, 43, 63])
        self._left_label(row, "DX=").grid(row=0, column=0, sticky="w",
                                         padx=(8, 0))
        self._ms_dx, _h = self._left_entry(row, 59, "0")
        _h.grid(row=0, column=1, sticky="w")
        self._left_label(row, "DY=").grid(row=0, column=2, sticky="w",
                                         padx=(8, 0))
        self._ms_dy, _h = self._left_entry(row, 59, "0")
        _h.grid(row=0, column=3, sticky="w")
        self._insert_button(row, lambda: self.insert_code(
            "MoveR %s,%s\n" % (self._ms_dx.get().strip() or "0",
                                self._ms_dy.get().strip() or "0"))).grid(
            row=0, column=5, sticky="e")
        self._left_note(sec, "在[其他命令]中可以設定模擬方式")
        self._left_sep(sec)
        row = self._left_row(sec, [82, 53, 43, 51, 14, 63])
        self._left_label(row, "滑鼠滾輪").grid(row=0, column=0, sticky="w",
                                             padx=(8, 0))
        self._ms_wheel_dir, _h = self._left_combo(row, ["向上", "向下"], 53)
        self._ms_wheel_dir.current(0)
        _h.grid(row=0, column=1, sticky="w")
        self._left_label(row, "滾動").grid(row=0, column=2, sticky="w",
                                         padx=(8, 0))
        self._ms_wheel, _h = self._left_entry(row, 51, "1")
        _h.grid(row=0, column=3, sticky="w")
        self._insert_button(row, self._insert_wheel).grid(
            row=0, column=5, sticky="e")
        self._left_sep(sec)
        self._ms_save_mode = tk.StringVar(value="SaveMousePos")
        row = self._left_row(sec, [221, 22, 63], row_h=44)
        self._left_radios(row, self._ms_save_mode,
                          [("保存當前滑鼠所在的位置", "SaveMousePos"),
                           ("恢復上次保存的滑鼠位置", "RestoreMousePos")]
                          ).grid(row=0, column=0, sticky="w", padx=(8, 0))
        self._insert_button(row, lambda: self.insert_code(
            self._ms_save_mode.get() + "\n")).grid(
            row=0, column=2, sticky="e")
        self._left_sep(sec)
        self._ms_lock_mode = tk.StringVar(value="LockMouse")
        row = self._left_row(sec, [221, 22, 63], row_h=44)
        self._left_radios(row, self._ms_lock_mode,
                          [("鎖定滑鼠位置", "LockMouse"),
                           ("解除滑鼠鎖定", "UnlockMouse")]
                          ).grid(row=0, column=0, sticky="w", padx=(8, 0))
        self._insert_button(row, lambda: self.insert_code(
            self._ms_lock_mode.get() + "\n")).grid(
            row=0, column=2, sticky="e")
        self._left_sep(sec)
        block = tk.Frame(sec, bg=self._LEFT_BG)
        block.pack(fill="x")
        for i, w in enumerate([149, 72, 22, 63]):
            block.columnconfigure(i, minsize=w)
        block.rowconfigure(0, minsize=25)
        block.rowconfigure(1, minsize=25)
        self._ms_wait_mode, _h = self._left_combo(
            block, ["腳本暫停，按任意滑鼠鍵繼續",
                    "腳本暫停，把滑鼠代碼存入變數"], 221)
        self._ms_wait_mode.current(0)
        _h.grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 4))
        self._left_label(block, "把滑鼠代碼存入變數").grid(
            row=1, column=0, sticky="w")
        self._ms_wait_var, _h = self._left_entry(block, 72)
        _h.grid(row=1, column=1, sticky="w")
        self._insert_button(block, self._insert_waitclick).grid(
            row=0, column=3, rowspan=2, sticky="e")
        self._left_sep(sec)
        self._left_label(sec, "查詢滑鼠代碼").pack(pady=(0, 4))
        row = self._left_row(sec, [44, 124, 63, 75])
        self._left_label(row, "滑鼠").grid(row=0, column=0, sticky="w",
                                         padx=(8, 0))
        self._ms_query, _h = self._left_combo(
            row, ["選擇滑鼠動作", "左鍵按下", "左鍵彈起", "左鍵雙擊",
                  "右鍵按下", "右鍵彈起", "右鍵雙擊", "中鍵按下",
                  "中鍵彈起", "中鍵雙擊", "滾輪向下滾動",
                  "滾輪向上滾動"], 124)
        self._ms_query.current(0)
        _h.grid(row=0, column=1, sticky="w")
        self._ms_query.bind("<<ComboboxSelected>>", self._query_mousecode)
        self._left_label(row, "= 代碼").grid(row=0, column=2, sticky="w",
                                           padx=(8, 0))
        self._ms_query_result = self._left_label(row, "")
        self._ms_query_result.configure(bg="#ffffff")
        self._ms_query_result.grid(row=0, column=3, sticky="nsew")
        self._left_sep(sec)
        block = tk.Frame(sec, bg=self._LEFT_BG)
        block.pack(fill="x")
        for i, w in enumerate([54, 56, 58, 55, 20, 63]):
            block.columnconfigure(i, minsize=w)
        block.rowconfigure(0, minsize=20)
        block.rowconfigure(1, minsize=25)
        self._left_label(block, "把當前滑鼠坐標存放到變數中").grid(
            row=0, column=0, columnspan=4, sticky="w")
        self._left_label(block, "X坐標").grid(row=1, column=0, sticky="w")
        self._ms_pos_x, _h = self._left_entry(block, 56, "x")
        _h.grid(row=1, column=1, sticky="w")
        self._left_label(block, "Y坐標").grid(row=1, column=2, sticky="w",
                                            padx=(8, 0))
        self._ms_pos_y, _h = self._left_entry(block, 55, "y")
        _h.grid(row=1, column=3, sticky="w")
        self._insert_button(block, lambda: self.insert_code(
            "GetCursorPos %s,%s\n" % (self._ms_pos_x.get().strip() or "x",
                                       self._ms_pos_y.get().strip() or "y"))
                            ).grid(row=0, column=5, rowspan=2, sticky="e")
        self._left_sep(sec)
        block = tk.Frame(sec, bg=self._LEFT_BG)
        block.pack(fill="x")
        for i, w in enumerate([89, 57, 82, 15, 63]):
            block.columnconfigure(i, minsize=w)
        block.rowconfigure(0, minsize=25)
        block.rowconfigure(1, minsize=25)
        self._left_label(block, "將滑鼠形狀特徵碼以").grid(
            row=0, column=0, columnspan=2, sticky="w")
        self._ms_shape_mode, _h = self._left_combo(
            block, ["預設方式", "方式1"], 82)
        self._ms_shape_mode.current(0)
        _h.grid(row=0, column=2, sticky="w", pady=(0, 4))
        self._left_label(block, "保存到變數").grid(row=1, column=0,
                                                 sticky="w")
        self._ms_shape_var, _h = self._left_entry(block, 138, "var")
        _h.grid(row=1, column=1, columnspan=2, sticky="w")
        # 清單14D：方式下拉（STRING 62095 預設方式/方式1）原被
        # 忽略恆插入 (0)；方式1→(1) 為推定（STRING 61933
        # 「保留參數，目前請用0」指預設方式）
        self._insert_button(block, lambda: self.insert_code(
            "%s = GetCursorShape(%d)\n"
            % (self._ms_shape_var.get().strip() or "var",
               1 if self._ms_shape_mode.current() == 1 else 0))).grid(
            row=0, column=4, rowspan=2, sticky="e")
        self._left_sep(sec)
        self._left_links(sec, ("如何選擇模擬方式", "如何使用滑鼠命令",
                               "例子"), align="spread")

        # ---- 控制命令（f_005 量測）
        sec = self._accordion(inner, "控制命令")
        row = self._left_row(sec, [55, 140, 48, 63], pady=(0, 4))
        self._left_label(row, "如果點").grid(row=0, column=0, sticky="w")
        self._ctl_point, _h = self._left_combo(row, [], 140, readonly=False)
        # 同滑鼠移到：P1 為原版 ini 儲存點（Color0=15921906=F2F2F2），
        # 顯示什麼插入什麼，_ctl_preset 只供 ini 回填覆寫判斷、不封鎖
        self._ctl_point.set("P1：X=358 Y=230")
        self._ctl_preset = True
        _h.grid(row=0, column=1, sticky="w")
        self._ctl_point.bind("<KeyRelease>", lambda _e:
                             setattr(self, "_ctl_preset", False))
        self._ctl_point.bind("<<ComboboxSelected>>", lambda _e:
                             setattr(self, "_ctl_preset", False))
        self._left_label(row, "的顏色").grid(row=0, column=2, sticky="w",
                                           padx=(8, 0))
        row = self._left_row(sec, [46, 32, 100, 43, 18, 63])
        self._ctl_color_mode, _h = self._left_combo(
            row, ["=", "<>", "≈"], 46)
        self._ctl_color_mode.current(0)
        _h.grid(row=0, column=0, sticky="w")
        self._ctl_swatch = tk.Label(row, text="", bg="#000000",
                                    relief="solid", borderwidth=1)
        self._ctl_swatch.grid(row=0, column=1, sticky="nsew",
                              padx=(2, 2), pady=2)
        self._ctl_color_var = tk.StringVar(value="P1：F2F2F2")
        self._ctl_color, _h = self._left_combo(row, [], 100,
                                               readonly=False)
        self._ctl_color.configure(textvariable=self._ctl_color_var)
        _h.grid(row=0, column=2, sticky="w")
        self._ctl_color_var.trace_add("write",
                                      lambda *a: self._ctl_swatch_bg())
        self._ctl_color.bind("<KeyRelease>", lambda _e:
                             setattr(self, "_ctl_preset", False))
        self._left_label(row, "則執行").grid(row=0, column=3, sticky="w",
                                           padx=(4, 0))
        self._insert_button(row, self._insert_ifcolor).grid(
            row=0, column=5, sticky="e")
        self._left_note(sec, "注意：上方工具列中可以抓點的坐標和顏色")
        self._left_sep(sec)
        row = self._left_row(sec, [99, 71, 73, 63])
        self._left_label(row, "準備循環執行").grid(row=0, column=0,
                                                 sticky="w")
        self._ctl_loop, _h = self._left_entry(row, 71, "1")
        _h.grid(row=0, column=1, sticky="w")
        self._left_label(row, "遍").grid(row=0, column=2, sticky="w",
                                       padx=(8, 0))
        self._insert_button(row, self._insert_loop).grid(
            row=0, column=3, sticky="e")
        self._left_sep(sec)
        block = tk.Frame(sec, bg=self._LEFT_BG)
        block.pack(fill="x")
        for i, w in enumerate([101, 135, 7, 63]):
            block.columnconfigure(i, minsize=w)
        block.rowconfigure(0, minsize=25)
        block.rowconfigure(1, minsize=25)
        self._left_label(block, "如果運算式").grid(row=0, column=0,
                                                 sticky="w")
        # 清單14D：預設運算式直接顯示在欄位（原空白卻插入 x > 0）
        self._ctl_if, _h = self._left_entry(block, 135, "x > 0")
        _h.grid(row=0, column=1, sticky="w", pady=(0, 4))
        self._left_label(block, "取值為真，則").grid(row=1, column=0,
                                                   sticky="w")
        self._ctl_if_action, _h = self._left_combo(
            block, ["執行後面的語句"], 128)
        self._ctl_if_action.current(0)
        _h.grid(row=1, column=1, sticky="w")
        self._insert_button(block, self._insert_if_expr).grid(
            row=0, column=3, rowspan=2, sticky="e")
        self._left_sep(sec)
        self._ctl_jump_mode = tk.StringVar(value="Goto")
        row = self._left_row(sec, [108, 124, 11, 63], row_h=44)
        self._left_radios(row, self._ctl_jump_mode,
                          [("跳轉到標記", "Goto"),
                           ("調用副程式", "Call")]
                          ).grid(row=0, column=0, sticky="w", padx=(8, 0))
        self._ctl_label, _h = self._left_combo(row, [], 124,
                                               readonly=False)
        _h.grid(row=0, column=1, sticky="w")
        self._insert_button(row, lambda: self._insert_control_jump("jump")
                            ).grid(row=0, column=3, sticky="e")
        self._left_sep(sec)
        self._ctl_def_mode = tk.StringVar(value="Rem")
        row = self._left_row(sec, [108, 120, 15, 63], row_h=44)
        self._left_radios(row, self._ctl_def_mode,
                          [("標 記", "Rem"), ("副程式", "Sub")]
                          ).grid(row=0, column=0, sticky="w", padx=(8, 0))
        # f_005 標記列為純輸入框（無下拉箭頭）
        self._ctl_def_label, _h = self._left_entry(row, 120)
        _h.grid(row=0, column=1, sticky="w")
        self._insert_button(row, lambda: self._insert_control_jump("def")
                            ).grid(row=0, column=3, sticky="e")
        self._left_sep(sec)
        row = self._left_row(sec, [243, 63])
        self._left_label(row, "腳本停止運行").grid(row=0, column=0,
                                                 sticky="w")
        self._insert_button(row, lambda: self.insert_code("EndScript\n")
                            ).grid(row=0, column=1, sticky="e")
        self._left_sep(sec)
        self._left_links(sec, ("如何使用控制命令？", "例子"),
                         align="right")

        # ---- 顏色/圖形命令（f_006 量測：下拉 x132 w217、圖示框
        # x145-405 底 #dfdfdf、返回值框 x191 w228 置中）
        sec = self._accordion(inner, "顏色/圖形命令")
        row = self._left_row(sec, [10, 217, 16, 63])
        self._color_action, _h = self._left_combo(
            row, ["得到指定點顏色", "找色", "模糊找色", "中心找色",
                  "找圖", "查找含透明色的圖形"], 217)
        self._color_action.current(0)
        _h.grid(row=0, column=1, sticky="w")
        self._color_action.bind("<<ComboboxSelected>>",
                                lambda _e: self._show_color_form())
        self._insert_button(row, self._insert_color_action).grid(
            row=0, column=3, sticky="e")
        self._color_forms = {}
        form = tk.Frame(sec, bg=self._LEFT_BG)
        self._color_forms["得到指定點顏色"] = form
        self._left_label(form, "得到屏幕指定點的顏色：").pack(
            anchor="w", padx=(15, 0), pady=(6, 4))
        diagram = tk.Canvas(form, width=260, height=140, bg="#dfdfdf",
                            highlightbackground="#9098b8",
                            highlightthickness=1)
        diagram.pack(fill="x", padx=21, pady=2)
        self._gp_x = tk.StringVar(value="10")
        self._gp_y = tk.StringVar(value="5")
        self._color_return = tk.StringVar(value="GetColor")
        # 輸入框只建一次、重繪只移位（舊版每次 Configure 新建
        # Entry 疊在 canvas 上，是殘影/疊影來源之一）
        _y_entry = tk.Entry(diagram, textvariable=self._gp_y, font=FONT,
                            bg="#ffffff", fg=self._LEFT_FG, relief="flat",
                            borderwidth=0, highlightthickness=1,
                            highlightbackground="#f0f0f0",
                            justify="center", width=12)
        _x_entry = tk.Entry(diagram, textvariable=self._gp_x, font=FONT,
                            bg="#ffffff", fg=self._LEFT_FG, relief="flat",
                            borderwidth=0, highlightthickness=1,
                            highlightbackground="#f0f0f0",
                            justify="center", width=12)
        _y_win = diagram.create_window(0, 0, window=_y_entry,
                                       width=128, height=25)
        _x_win = diagram.create_window(0, 0, window=_x_entry,
                                       width=128, height=25)

        def draw_diagram(_e=None):
            diagram.delete("draw")
            w = max(diagram.winfo_width(), 260)
            cx, cy = int(w * 0.72), 102
            diagram.create_rectangle(10, 10, 20, 20, fill="#999999",
                                     outline="#555555", tags="draw")
            diagram.create_line(20, 15, 48, 15, arrow="last", tags="draw")
            diagram.create_line(15, 20, 15, 46, arrow="last", tags="draw")
            diagram.create_text(28, 28, text="0,0", font=FONT_SMALL,
                                anchor="w", tags="draw")
            diagram.create_text(cx, 24, text="屏幕指定點的Y坐標",
                                font=FONT_SMALL, tags="draw")
            diagram.create_text(82, 92, text="屏幕指定點的X坐標",
                                font=FONT_SMALL, tags="draw")
            diagram.create_line(0, cy, w, cy, tags="draw")
            diagram.create_line(cx, 0, cx, 140, tags="draw")
            for dx, dy in ((-12, -12), (12, -12), (-12, 12), (12, 12)):
                diagram.create_line(cx + dx, cy + dy,
                                    cx + dx - (6 if dx > 0 else -6),
                                    cy + dy, tags="draw")
                diagram.create_line(cx + dx, cy + dy, cx + dx,
                                    cy + dy - (6 if dy > 0 else -6),
                                    tags="draw")
            diagram.create_rectangle(cx - 4, cy - 4, cx + 4, cy + 4,
                                     fill="#00c000", outline="#006000",
                                     tags="draw")
            diagram.coords(_y_win, cx, 48)
            diagram.coords(_x_win, 82, 116)
            diagram.tag_raise(_y_win)
            diagram.tag_raise(_x_win)
        diagram.bind("<Configure>", draw_diagram)
        tk.Frame(form, bg=self._LEFT_FG_DARK, height=2).pack(
            fill="x", pady=(10, 8))
        self._left_label(form, "返回值(變量名)：用字符串表示的顏色").pack(
            anchor="w", padx=(15, 0))
        _ret_var, _h = self._left_entry(form, 228, justify="center")
        self._color_return = _ret_var
        _ret_var.set("GetColor")
        _h.pack(padx=(39, 0), pady=(6, 6), anchor="w")
        tk.Label(form, text="⚠ 返回值顏色為十六進制字符串值",
                 font=self._LEFT_FONT, bg=self._LEFT_BG, fg="#398336").pack(
            anchor="w", padx=(15, 0), pady=(2, 4))
        # -- 找色/找圖表單（原版未在影片展開，排版推定同左欄欄寬）
        form = tk.Frame(sec, bg=self._LEFT_BG)
        self._color_forms["找色"] = form
        row = self._left_row(form, [84, 149, 73], pady=(6, 4))
        self._left_label(row, "找色範圍").grid(row=0, column=0, sticky="w")
        self._fc_rect, _h = self._left_entry(row, 149, "0,0,1024,768")
        _h.grid(row=0, column=1, sticky="w")
        row = self._left_row(form, [84, 149, 73])
        self._left_label(row, "顏色(BGR)").grid(row=0, column=0,
                                               sticky="w")
        self._fc_color, _h = self._left_entry(row, 149, "0000FF")
        _h.grid(row=0, column=1, sticky="w")
        for _name in ("模糊找色", "中心找色", "查找含透明色的圖形"):
            self._color_forms[_name] = form
        form = tk.Frame(sec, bg=self._LEFT_BG)
        self._color_forms["找圖"] = form
        row = self._left_row(form, [84, 149, 73], pady=(6, 4))
        self._left_label(row, "找圖範圍").grid(row=0, column=0, sticky="w")
        self._fp_rect, _h = self._left_entry(row, 149, "0,0,1024,768")
        _h.grid(row=0, column=1, sticky="w")
        row = self._left_row(form, [84, 149, 73], pady=(0, 4))
        self._left_label(row, "找圖檔案").grid(row=0, column=0, sticky="w")
        self._fp_file, _h = self._left_entry(row, 149, "圖片.bmp")
        _h.grid(row=0, column=1, sticky="w")
        row = self._left_row(form, [84, 149, 73])
        self._left_label(row, "相似度").grid(row=0, column=0, sticky="w")
        self._fp_sim, _h = self._left_entry(row, 149, "0.9")
        _h.grid(row=0, column=1, sticky="w")
        self._show_color_form()
        self._left_sep(sec)
        self._left_links(sec, ("如何使用圖形/顏色命令？", "例子"),
                         align="right")

        # ---- 其它命令（f_008/f_009 量測）
        sec = self._accordion(inner, "其它命令")
        row = self._left_row(sec, [38, 87, 19, 60, 39, 63], row_h=18)
        self._left_label(row, "延 時").grid(row=0, column=1, sticky="w",
                                          padx=(25, 0))
        self._left_label(row, "時 間").grid(row=0, column=3, sticky="w")
        row = self._left_row(sec, [38, 87, 19, 60, 39, 63])
        self._oth_delay_unit, _h = self._left_combo(row, ["秒", "毫秒"], 87)
        self._oth_delay_unit.current(0)
        _h.grid(row=0, column=1, sticky="w")
        self._oth_delay, _h = self._left_entry(row, 60, "1")
        _h.grid(row=0, column=3, sticky="w")
        self._insert_button(row, self._insert_delay).grid(
            row=0, column=5, sticky="e")
        self._left_sep(sec)
        # 鍵入內容：標籤在上、下拉「文本」+輸入框（f_008）
        self._left_label(sec, "鍵入內容").pack(anchor="w", padx=(15, 0),
                                             pady=(0, 4))
        row = self._left_row(sec, [19, 75, 8, 133, 8, 63])
        self._oth_say_type, _h = self._left_combo(row, ["文本"], 75)
        self._oth_say_type.current(0)
        _h.grid(row=0, column=1, sticky="w")
        self._oth_say, _h = self._left_entry(row, 133)
        _h.grid(row=0, column=3, sticky="w")
        self._insert_button(row, lambda: self.insert_code(
            # 清單14D：內容含引號原直接插入破壞字串，VBS 跳脫為 ""
            'SayString "%s"\n'
            % (self._oth_say.get() or "文本").replace('"', '""'))).grid(
            row=0, column=5, sticky="e")
        self._left_sep(sec)
        # 彈出窗口：左兩行標籤、右「視窗提示內容」在輸入框上方
        block = tk.Frame(sec, bg=self._LEFT_BG)
        block.pack(fill="x")
        for i, w in enumerate([99, 135, 9, 63]):
            block.columnconfigure(i, minsize=w)
        block.rowconfigure(0, minsize=20)
        block.rowconfigure(1, minsize=25)
        self._left_label(block, "彈出窗口\n（腳本暫停）",
                         justify="center").grid(
            row=0, column=0, rowspan=2, sticky="w", padx=(8, 0))
        self._left_label(block, "視窗提示內容").grid(
            row=0, column=1, sticky="w", padx=(45, 0))
        self._oth_msg, _h = self._left_entry(block, 135)
        _h.grid(row=1, column=1, sticky="w")
        self._insert_button(block, lambda: self.insert_code(
            'MessageBox "%s"\n'
            % (self._oth_msg.get() or "視窗提示內容")
            .replace('"', '""'))).grid(
            row=0, column=3, rowspan=2, sticky="e")
        self._left_sep(sec)
        row = self._left_row(sec, [98, 106, 8, 25, 6, 63])
        self._left_label(row, "運行程式").grid(row=0, column=0, sticky="w",
                                             padx=(15, 0))
        self._oth_app, _h = self._left_entry(row, 106, '"notepad.exe"')
        _h.grid(row=0, column=1, sticky="w")
        tk.Button(row, text="...", font=self._LEFT_FONT, width=2, padx=0,
                  bg="#fcfcfc",
                  fg=self._LEFT_FG, relief="solid", borderwidth=1,
                  highlightthickness=0,
                  command=self._browse_run_app).grid(
            row=0, column=3, sticky="nsew")
        self._insert_button(row, self._insert_run_app).grid(
            row=0, column=5, sticky="e")
        self._left_sep(sec)
        row = self._left_row(sec, [138, 109, 59], pady=(0, 4))
        self._left_label(row, "腳本用戶自定義").grid(row=0, column=0,
                                                   sticky="w")
        self._oth_uv_type, _h = self._left_combo(
            row, ["普通輸入框", "下拉列表框"], 109)
        self._oth_uv_type.current(0)
        _h.grid(row=0, column=1, sticky="w")
        row = self._left_row(sec, [80, 154, 72], pady=(0, 4))
        self._left_label(row, "存入變數").grid(row=0, column=0, sticky="w")
        self._oth_uv_var, _h = self._left_entry(row, 154, "Var1")
        _h.grid(row=0, column=1, sticky="w")
        row = self._left_row(sec, [80, 154, 72], pady=(0, 4))
        self._left_label(row, "描述").grid(row=0, column=0, sticky="w")
        self._oth_uv_desc, _h = self._left_entry(row, 154, "設置內容")
        _h.grid(row=0, column=1, sticky="w")
        row = self._left_row(sec, [117, 118, 8, 63])
        self._left_label(row, "預設值（可選）").grid(row=0, column=0,
                                                   sticky="w")
        self._oth_uv_default, _h = self._left_entry(row, 118, "0")
        _h.grid(row=0, column=1, sticky="w")
        self._insert_button(row, self._insert_uservar).grid(
            row=0, column=3, sticky="e")
        # 自定義例子：黃底屬性格（f_008：底 #fafacd、標題列
        # #d8dbc7、選取列 #2960bd 白字）
        # 清單21 截圖量測對齊（左原版/右復刻同圖量像素）：
        # 原版框 237x68、標題列高約17、資料列高15-16、標籤
        # 縮排15、標籤欄寬121、值欄起點距框左140、值欄寬62、
        # 下拉箭頭欄寬16 緊貼值右側、展開選項列與值欄同起點
        # 同寬。舊版列高22、值欄起點124、選項列 padx150 與
        # 值欄錯位26px，整體撐高撐寬。控件型別無原版直接
        # 證據，以截圖量測為準（明標）。
        _ex = {"box_w": 237, "title_h": 17, "row_h": 16,
               "list_h": 15, "indent": 15, "label_w": 121,
               "gap": 4, "value_w": 62, "arrow_w": 16}
        self._uv_example_geom = _ex
        example = tk.Frame(sec, bg="#fafacd", width=_ex["box_w"],
                           height=_ex["title_h"] + _ex["row_h"] * 2
                           + _ex["list_h"] + 2)
        example.pack(anchor="w", pady=(6, 2))
        example.pack_propagate(False)
        _title = tk.Frame(example, bg="#d8dbc7", height=_ex["title_h"])
        _title.pack(fill="x")
        _title.pack_propagate(False)
        tk.Label(_title, text="⊟ 自定義", font=FONT_SMALL,
                 bg="#d8dbc7", fg="#555555", anchor="w",
                 padx=2, pady=0, borderwidth=0).pack(
                     side="left", fill="y")
        for label, value, selected, is_drop in (
                ("普通輸入框的例子", "默認值", False, False),
                ("下拉列表框的例子", "選項1", True, True)):
            erow = tk.Frame(example, bg="#fafacd", height=_ex["row_h"])
            erow.pack(fill="x")
            erow.pack_propagate(False)
            for _i, _w in enumerate((_ex["indent"], _ex["label_w"],
                                     _ex["gap"], _ex["value_w"],
                                     _ex["arrow_w"])):
                erow.columnconfigure(_i, minsize=_w)
            erow.rowconfigure(0, minsize=_ex["row_h"])
            tk.Label(erow, text=label, font=FONT_SMALL,
                     bg="#2960bd" if selected else "#fafacd",
                     fg="#ffffff" if selected else self._LEFT_FG,
                     anchor="w", padx=1, pady=0,
                     borderwidth=0).grid(row=0, column=1, sticky="nsew")
            tk.Label(erow, text=value, font=FONT_SMALL, bg="#ffffff",
                     fg=self._LEFT_FG, anchor="w", padx=1, pady=0,
                     borderwidth=0).grid(row=0, column=3, sticky="nsew")
            if is_drop:
                tk.Label(erow, text="▾", font=FONT_SMALL,
                         bg="#d8dbc7", fg=self._LEFT_FG, anchor="center",
                         padx=0, pady=0, borderwidth=0).grid(
                             row=0, column=4, sticky="nsew")
        # 展開的下拉選項列：與值欄同起點（indent+label+gap）
        # 同寬同高級距，不再固定 padx150 錯位
        _lrow = tk.Frame(example, bg="#fafacd", height=_ex["list_h"])
        _lrow.pack(fill="x")
        _lrow.pack_propagate(False)
        for _i, _w in enumerate((_ex["indent"], _ex["label_w"],
                                 _ex["gap"], _ex["value_w"],
                                 _ex["arrow_w"])):
            _lrow.columnconfigure(_i, minsize=_w)
        _lrow.rowconfigure(0, minsize=_ex["list_h"])
        tk.Label(_lrow, text="選項1", font=FONT_SMALL, bg="#2960bd",
                 fg="#ffffff", anchor="w", padx=1, pady=0,
                 borderwidth=0).grid(row=0, column=3, sticky="nsew")
        self._left_sep(sec)
        row = self._left_row(sec, [119, 99, 25, 63])
        self._left_label(row, "設置模擬方式").grid(row=0, column=0,
                                                 sticky="w")
        self._oth_sim, _h = self._left_combo(
            row, ["普通模擬", "硬體模擬", "超級模擬"], 99)
        self._oth_sim.current(0)
        _h.grid(row=0, column=1, sticky="w")
        self._insert_button(row, lambda: self.insert_code(
            "SetSimMode %d\n" % self._oth_sim.current())).grid(
            row=0, column=3, sticky="e")
        self._left_note(sec, "提醒：硬體模擬僅支援PS2(圓口)鍵盤和滑鼠")
        self._left_sep(sec)
        self._left_links(sec, ("如何使用其他命令？", "例子"),
                         align="right")

        # ---- 插件命令（f_009 量測：下拉 x129 w228、參數框 w154）
        sec = self._accordion(inner, "插件命令")
        self._left_label(
            sec, "第一步．選擇插件\n（提醒：在命令大全裡可以通過界面操作）",
            justify="left").pack(anchor="w", padx=(15, 0), pady=(2, 6))
        self._plugin_cats = []
        cat_labels = ["全部插件"]
        if plugin_ui_categories is not None:
            for _pname, _cat, _ini, _n in plugin_ui_categories():
                self._plugin_cats.append(_pname)
                cat_labels.append("%s %s（%d）" % (_pname, _cat, _n))
        row = self._left_row(sec, [7, 228, 71])
        self._plugin_cat, _h = self._left_combo(row, cat_labels, 228)
        # 清單21 全圖截圖：原版插件分類/命令下拉初始皆空白，
        # 舊版預選「全部插件」與第一命令；改不預選（current=-1），
        # 清單仍載入供下拉選擇，插入前未選已有提示。
        _h.grid(row=0, column=1, sticky="w")
        self._plugin_cat.bind("<<ComboboxSelected>>",
                              lambda _e: self._refresh_plugin_list())
        self._left_label(sec, "第二步．選擇插件命令，滑鼠停留看完整資訊").pack(
            anchor="w", pady=(8, 6))
        row = self._left_row(sec, [7, 228, 8, 63])
        self._plugin_list, _h = self._left_combo(row, [], 228)
        _h.grid(row=0, column=1, sticky="w")
        self._insert_button(row, self._insert_plugin).grid(
            row=0, column=3, sticky="e")
        self._plugin_inserts = []
        self._plugin_meta = []
        self._refresh_plugin_list()
        self._plugin_list.bind("<<ComboboxSelected>>",
                               self._on_plugin_select)
        self._left_label(
            sec, "第三步．如需調用參數和返回值，\n請填寫，否則請留空\n"
                 "如果有多個參數，請用逗號分隔",
            justify="left").pack(anchor="w", pady=(8, 6))
        row = self._left_row(sec, [83, 154, 69], pady=(0, 4))
        self._left_label(row, "調用參數").grid(row=0, column=0, sticky="w")
        self._plugin_params, _h = self._left_entry(row, 154)
        _h.grid(row=0, column=1, sticky="w")
        row = self._left_row(sec, [83, 154, 69])
        self._left_label(row, "返回值").grid(row=0, column=0, sticky="w")
        self._plugin_return, _h = self._left_entry(row, 154)
        _h.grid(row=0, column=1, sticky="w")
        self._left_sep(sec)
        self._left_links(sec, ("如何使用插件命令？", "例子"),
                         align="right")

        # 連續捲動：滾輪在左欄任意子控件（含下拉框）上捲動整表；
        # canvas 只綁本體，避免重複綁造成雙倍捲動。捲動一律經
        # _basic_scroll_units，捲後強制重繪防殘影。
        self._bind_wheel(inner, self._basic_scroll_units,
                         include_all=True)
        self._bind_wheel(canvas, self._basic_scroll_units,
                         recursive=False)
        self._bind_wheel(scrollbar, self._basic_scroll_units,
                         recursive=False)
        self.after_idle(self._refresh_basic_scroll)

    def _insert_uservar(self):
        # 清單14D：類型下拉（普通輸入框/下拉列表框）原被忽略，
        # 選下拉仍插入普通 UserVar。下拉格式照學習中心/範例
        # DropList{"選項1":"值1"|"選項2":"值2"}=0（DIALOG 185
        # 列表項）；預設值欄位作選項1的值（推定）
        var = self._oth_uv_var.get().strip() or "Var1"
        desc = self._oth_uv_desc.get().replace('"', '""')
        default = self._oth_uv_default.get().strip() or "0"
        if self._oth_uv_type.current() == 1:
            self.insert_code(
                'UserVar %s=DropList{"選項1":"%s"|"選項2":"%s"}=0 "%s"\n'
                % (var, default, default, desc))
        else:
            self.insert_code('UserVar %s=%s "%s"\n'
                             % (var, default, desc))

    def _insert_run_app(self):
        path = self._oth_app.get().strip().strip('"')
        if not path:
            # 清單14D：原空白插入 RunApp ""（運行必失敗）
            self._insert_prompt(
                "運行程式", "請先輸入或瀏覽選擇程式路徑，"
                "再按「插入→」。")
            return
        self.insert_code('RunApp "%s"\n' % path.replace('"', '""'))

    def _browse_run_app(self):
        path = filedialog.askopenfilename(title="運行程式", parent=self)
        if path:
            self._oth_app.set('"%s"' % path)

    def _valid_count(self, text, title, focus_widget=None):
        """次數欄位驗證（清單14D：原 abc/-2 直接插入
        KeyPress "A",abc、LeftClick -2 等壞碼）。回傳 int 或
        None（已彈可見提示）。"""
        raw = (text or "").strip() or "1"
        try:
            value = int(raw)
        except ValueError:
            value = 0
        if value < 1:
            self._insert_prompt(
                title, "執行次數請輸入正整數（目前：%s），"
                "再按「插入→」。" % raw, focus_widget)
            return None
        return value

    def _insert_delay(self):
        raw = self._oth_delay.get().strip() or "1"
        try:
            value = float(raw)
        except ValueError:
            value = -1
        if value < 0:
            # 清單14D：原 -5 秒插入 Delay -5000、abc 靜默變 1 秒
            self._insert_prompt(
                "延時", "延時時間請輸入不小於 0 的數字（目前：%s），"
                "再按「插入→」。" % raw)
            return
        ms = int(value * 1000) if self._oth_delay_unit.get() == "秒" else int(value)
        self.insert_code("Delay %d\n" % ms)

    def _plugin_commands(self, plugin=None):
        """插件命令清單 [(顯示,插入)]：優先 qm_plugins.plugin_ui_commands()
        （17 分類 182 方法，中文名/參數/插入格式依 plugin/*.ini）；
        qm_plugins 缺檔時退回命令庫樹的插件節點。"""
        if plugin_ui_commands is not None:
            if plugin:
                return [("%s.%s %s" % (m["plugin"], m["method"], m["name"]),
                         m["insert"])
                        for m in plugin_ui_methods(plugin)]
            return plugin_ui_commands()
        result = []

        def walk(nodes, in_plugin):
            for node in nodes or []:
                desc = node.get("desc", "")
                here = in_plugin or "插件命令" in desc
                if here and node.get("insert"):
                    result.append((desc, node["insert"]))
                walk(node.get("children"), here)

        walk(COMMAND_TREE, False)
        return result

    def _refresh_plugin_list(self):
        idx = self._plugin_cat.current() if hasattr(self, "_plugin_cat") else 0
        plugin = self._plugin_cats[idx - 1] if idx > 0 else None
        self._plugin_inserts = []
        self._plugin_meta = (plugin_ui_methods(plugin)
                             if plugin_ui_methods is not None else [])
        labels = []
        for desc, insert in self._plugin_commands(plugin):
            labels.append(_display(desc))
            self._plugin_inserts.append(insert)
        self._plugin_list.configure(values=labels)
        if labels and idx >= 0:
            self._plugin_list.current(0)
            # 清單14D：切換分類原不刷新參數/返回值欄，殘留上一
            # 分類的值，按插入會把舊參數套到新命令
            self._on_plugin_select()

    def _on_plugin_select(self, _event=None):
        sel = self._plugin_list.current()
        if sel < 0 or sel >= len(getattr(self, "_plugin_meta", [])):
            return
        meta = self._plugin_meta[sel]
        params = getattr(self, "_plugin_params", None)
        if params is not None:
            params.set(meta.get("params", ""))
        ret = getattr(self, "_plugin_return", None)
        if ret is not None:
            ret.set("返回值" if meta.get("insert", "").startswith("返回值=")
                    else "")
        self.status.configure(
            text="%s %s：%s" % (meta.get("category", ""), meta.get("name", ""),
                                meta.get("desc", "")))

    def _insert_loop(self):
        count = self._valid_count(self._ctl_loop.get(), "循環")
        if count is None:
            return
        self.insert_code("For %d\n    \nNext\n" % count)

    def _insert_if_expr(self):
        expr = self._ctl_if.get().strip()
        if not expr:
            # 清單14D：原空白靜默插入 If x > 0 佔位，使用者
            # 以為插入的是自己填的條件
            self._insert_prompt(
                "如果運算式", "請先輸入運算式（例如 x > 0），"
                "再按「插入→」。")
            return
        self.insert_code("If %s Then\n    \nEnd If\n" % expr)

    def _insert_control_jump(self, group="jump"):
        if group == "def":
            mode = self._ctl_def_mode.get()
            name = self._ctl_def_label.get().strip() or "標記1"
            code = {"Rem": "Rem %s\n" % name,
                    "Sub": "Sub %s()\n    \nEnd Sub\n" % name}[mode]
        else:
            mode = self._ctl_jump_mode.get()
            name = self._ctl_label.get().strip() or "標記1"
            code = {"Goto": "Goto %s\n" % name,
                    "Call": "Call %s()\n" % name}[mode]
        self.insert_code(code)

    def _insert_plugin(self, _event=None):
        sel = self._plugin_list.current()
        if sel < 0 or sel >= len(self._plugin_inserts):
            self.status.configure(text="請先選擇插件命令再插入")
            return
        code = self._plugin_inserts[sel].strip()  # 插入原文參數名不轉字
        params = getattr(self, "_plugin_params", None)
        if params is not None and params.get().strip() and "(" in code:
            code = (code[:code.index("(") + 1] + params.get().strip()
                    + ")" + code[code.rindex(")") + 1:])
        ret = getattr(self, "_plugin_return", None)
        if ret is not None and ret.get().strip():
            # 模板已含「返回值=」時先剝除，避免「返回值 = 返回值=Plugin…」
            bare = re.sub(r"^[^=()]+=", "", code)
            bare = re.sub(r"^Call\s+", "", bare, flags=re.I)
            code = "%s = %s" % (ret.get().strip(), bare)
        self.insert_code(code + "\n")

    # ---- 基本命令插入產生器
    # 清單20：鍵名欄特殊鍵擷取。根因：_kb_key（基本命令鍵盤命令
    # 按鍵欄）/_cmd_kb_key（全部命令底部表單）/_kb_query（查詢
    # 按鍵碼）皆普通 Entry，_capture_key 無呼叫端為死碼；Esc/F鍵/
    # 方向鍵等無字元可填，使用者按了欄位毫無反應（截圖回報）。
    # 修法（使用者實測補充：整個欄位變成普通輸入框、什麼都抓
    # 不到）：欄位改回擷取欄行為——綁 <KeyPress> 後任意鍵填入
    # 鍵名並 return "break" 擋掉 Entry 預設打字，不可自由輸入
    # （字母/數字/標點/F鍵/方向/特殊鍵/Esc/Backspace/Delete 全
    # 擷取，鍵名與 qm_script KEY_NAMES 一致，插入
    # KeyPress "Esc",1 送 vk27）。原版證據：
    # DIALOG 148 按鍵組合為 msctls_hotkey32 擷取控件、原版鍵名表
    # 含 0x1b Esc；鍵盤命令按鍵欄控件型別無直接證據（推定同為
    # 擷取式），Esc 可擷取屬與清單19 一致的刻意追加。
    _KEY_NAME_KEYSYMS = {
        "Escape": "Esc", "Return": "Enter", "KP_Enter": "Enter",
        "space": "Space", "Tab": "Tab", "ISO_Left_Tab": "Tab",
        "Left": "Left", "Right": "Right", "Up": "Up", "Down": "Down",
        "Home": "Home", "End": "End", "Prior": "PageUp",
        "Next": "PageDown", "Insert": "Insert",
        "Caps_Lock": "CapsLock", "Num_Lock": "NumLock",
        "Scroll_Lock": "ScrollLock", "Pause": "Pause",
        "Print": "PrintScreen", "Sys_Req": "PrintScreen",
        "Control_L": "Ctrl", "Control_R": "Ctrl",
        "Shift_L": "Shift", "Shift_R": "Shift",
        "Alt_L": "Alt", "Alt_R": "Alt",
        "Super_L": "LWin", "Super_R": "RWin", "Menu": "Apps",
        "KP_Multiply": "Num*", "KP_Add": "Num+", "KP_Subtract": "Num-",
        "KP_Decimal": "Num.", "KP_Divide": "Num/",
    }

    @classmethod
    def _key_name_for_keysym(cls, keysym):
        if not isinstance(keysym, str) or not keysym:
            return None
        if keysym in cls._KEY_NAME_KEYSYMS:
            return cls._KEY_NAME_KEYSYMS[keysym]
        if re.fullmatch(r"F\d{1,2}", keysym):
            return keysym
        if keysym.startswith("KP_") and keysym[3:].isdigit():
            return "Num" + keysym[3:]
        return None

    def _bind_key_name_entry(self, entry, var):
        entry.bind("<KeyPress>",
                   lambda e, v=var: self._key_name_entry_key(e, v),
                   add="+")

    _KEY_NAME_PUNCT = {
        "semicolon": ";", "equal": "=", "comma": ",", "minus": "-",
        "period": ".", "slash": "/", "grave": "`", "bracketleft": "[",
        "backslash": "\\", "bracketright": "]", "apostrophe": "'",
    }

    def _key_name_entry_key(self, event, var):
        """擷取欄：任意鍵填鍵名、擋自由打字（清單20）。"""
        keysym = getattr(event, "keysym", "")
        if keysym in ("BackSpace", "Delete"):
            name = "Backspace" if keysym == "BackSpace" else "Delete"
        else:
            name = self._key_name_for_keysym(keysym)
        if name is None:
            name = self._KEY_NAME_PUNCT.get(keysym)
        if name is None and len(keysym) == 1:
            name = keysym.upper()
        if name is None:
            char = getattr(event, "char", "") or ""
            if len(char) == 1 and char.isprintable():
                name = char.upper()
        if name is not None:
            var.set(name)
            self.status.configure(text="已擷取按鍵：%s" % name)
        return "break"  # 一律擋 Entry 預設打字/刪除/焦點移動

    def _capture_key(self, var):
        self.status.configure(text="請按一個鍵…")
        self.bind_all("<KeyPress>", lambda e: self._captured_key(e, var))

    def _captured_key(self, event, var):
        self.unbind_all("<KeyPress>")
        name = event.keysym
        fixes = {"Return": "Enter", "Escape": "Esc", "space": "Space",
                 "BackSpace": "Backspace", "Prior": "PageUp",
                 "Next": "PageDown", "Control_L": "Ctrl",
                 "Control_R": "Ctrl", "Shift_L": "Shift", "Shift_R": "Shift",
                 "Alt_L": "Alt", "Alt_R": "Alt"}
        name = fixes.get(name, name)
        if len(name) == 1:
            name = name.upper()
        var.set(name)
        self.status.configure(text="已擷取按鍵：%s" % name)
        return "break"

    def _capture_combo(self, var):
        self.status.configure(text="請按組合鍵（如 Ctrl+C）…")
        self.bind_all("<KeyPress>", lambda e: self._captured_combo(e, var))

    def _captured_combo(self, event, var):
        if event.keysym in ("Control_L", "Control_R", "Shift_L", "Shift_R",
                            "Alt_L", "Alt_R"):
            return "break"
        # 清單19：Esc 擷取為組合鍵主鍵（舊版當取消，KeyPress "Esc"
        # 組合插入不了；同 HotkeyCapture 修法，取消改 Backspace/
        # Delete 清除或不按插入）
        if event.keysym in ("BackSpace", "Delete"):
            var.set("無")
            self.status.configure(text="組合鍵已清除")
            return "break"
        parts = []
        state = event.state or 0
        if state & 0x0004:
            parts.append("Ctrl")
        if state & 0x20000 or state & 0x0008:
            parts.append("Alt")
        if state & 0x0001:
            parts.append("Shift")
        # 清單20：主鍵名用完整對映（方向/Home/PageUp 等舊版填
        # keysym 原名 Prior/Next，插入後 parse_key 雖可解但顯示
        # 與原版鍵名不一致）
        name = self._key_name_for_keysym(event.keysym)
        if name is None:
            name = self._KEY_NAME_PUNCT.get(event.keysym, event.keysym)
        if len(name) == 1:
            name = name.upper()
        parts.append(name)
        var.set("+".join(parts))
        self.status.configure(text="已擷取組合鍵：%s" % var.get())
        return "break"

    def _query_keycode(self):
        name = self._kb_query.get().strip()
        if not name:
            self._kb_query_result.configure(text="")
            return
        try:
            code = parse_key(name) if parse_key else "?"
        except Exception:
            code = "查無此鍵"
        self._kb_query_result.configure(text=str(code))

    def _insert_keyboard(self):
        key = self._kb_key.get().strip() or "Tab"
        cmd = {"按鍵": "KeyPress", "按下": "KeyDown",
               "彈起": "KeyUp"}[self._kb_type.get()]
        count = self._valid_count(self._kb_count.get(), "按鍵")
        if count is None:
            return
        self.insert_code('%s "%s",%d\n' % (cmd, key, count))

    def _insert_prompt(self, title, message, focus_widget=None):
        """插入參數不足時的明確可見提示（chang 要求；原版是否彈窗
        無證據、屬推定，舊版只寫狀態列使用者看不到以為沒反應）。"""
        self.status.configure(text=message)
        messagebox.showinfo(title, message, parent=self)
        if focus_widget is not None:
            focus_widget.focus_set()
            try:
                focus_widget.select_range(0, "end")
            except tk.TclError:
                pass

    def _insert_combo(self):
        parts = [p.strip() for p in self._kb_combo.get().split("+") if p.strip()]
        if not parts or parts == ["無"]:
            # DIALOG 148 熱鍵控件未設組合鍵顯示「無」：無證據顯示
            # 原版會自動插入預設組合鍵，不創造規則，只給可見提示
            self._insert_prompt(
                "按鍵組合",
                "請先輸入按鍵組合（例如 Ctrl+C），再按「插入→」。",
                getattr(self, "_kb_combo_entry", None))
            return
        if len(parts) == 1:
            self.insert_code('KeyPress "%s",1\n' % parts[0])
            return
        mods, key = parts[:-1], parts[-1]
        lines = ['KeyDown "%s",1' % m for m in mods]
        lines.append('KeyPress "%s",1' % key)
        lines += ['KeyUp "%s",1' % m for m in reversed(mods)]
        self.insert_code("\n".join(lines) + "\n")

    def _insert_waitkey(self):
        if self._kb_wait_mode.current() == 1:
            var = self._kb_wait_var.get().strip() or "按鍵碼"
            self.insert_code("%s = WaitKey()\n" % var)
        else:
            self.insert_code("WaitKey\n")

    _MOUSE_ACTION_CMDS = {
        "左鍵單擊": "LeftClick", "左鍵雙擊": "LeftDoubleClick",
        "右鍵單擊": "RightClick", "中鍵單擊": "MiddleClick",
        "左鍵按下": "LeftDown", "左鍵彈起": "LeftUp",
        "右鍵按下": "RightDown", "右鍵彈起": "RightUp",
        "中鍵按下": "MiddleDown", "中鍵彈起": "MiddleUp"}

    def _insert_mouse_action(self):
        cmd = self._MOUSE_ACTION_CMDS.get(self._ms_action.get(), "LeftClick")
        count = self._valid_count(self._ms_count.get(), "滑鼠動作")
        if count is None:
            return
        self.insert_code("%s %d\n" % (cmd, count))

    def _insert_moveto(self):
        # DIALOG 149 id1039 插入→（滑鼠移到坐標）：顯示值即原版
        # ini 儲存點 P1（358,230），直接插入、不再以預設值封鎖
        text = self._ms_point.get()
        match = re.search(r"X\s*=\s*(-?\d+)\s*Y\s*=\s*(-?\d+)", text)
        if not match:
            match = re.search(r"(-?\d+)\s*[,，]\s*(-?\d+)", text)
        if not match:
            self._insert_prompt(
                "滑鼠移到",
                "請先抓點或輸入坐標（格式：P1：X=0 Y=0），"
                "再按「插入→」。", self._ms_point)
            return
        self.insert_code("MoveTo %s,%s\n" % (match.group(1), match.group(2)))

    def _insert_wheel(self):
        # 向上為正（command.xml MouseWheel 1 預設向上，推定）
        # 清單14D：原 0 插入 MouseWheel 0（無作用）、abc 靜默變 1
        amount = self._valid_count(self._ms_wheel.get(), "滑鼠滾輪")
        if amount is None:
            return
        if self._ms_wheel_dir.get() == "向下":
            amount = -amount
        self.insert_code("MouseWheel %d\n" % amount)

    def _insert_waitclick(self):
        if self._ms_wait_mode.current() == 1:
            var = self._ms_wait_var.get().strip() or "滑鼠代碼"
            self.insert_code("%s = WaitClick()\n" % var)
        else:
            self.insert_code("WaitClick\n")

    def _query_mousecode(self, _event=None):
        # 清單14D：原 codes 鍵為「左鍵單擊」等，下拉（STRING
        # 62060）卻是按下/彈起/雙擊/滾輪，選任何項結果恆空白。
        # 代碼照 qm_script.MOUSE_HOTKEY_NAMES 32769-32779
        # （範例「鼠標熱鍵功能.Q」BeginHotkey=32771=左鍵雙擊）。
        codes = {"左鍵按下": "32769", "左鍵彈起": "32770",
                 "左鍵雙擊": "32771", "右鍵按下": "32772",
                 "右鍵彈起": "32773", "右鍵雙擊": "32774",
                 "中鍵按下": "32775", "中鍵彈起": "32776",
                 "中鍵雙擊": "32777", "滾輪向下滾動": "32778",
                 "滾輪向上滾動": "32779"}
        self._ms_query_result.configure(
            text=codes.get(self._ms_query.get(), ""))

    def _insert_mouse(self):
        action = self._ms_action.get()
        count = self._ms_count.get().strip() or "1"
        x, y = self._ms_x.get().strip(), self._ms_y.get().strip()
        lines = []
        if action == "移動到座標":
            lines.append("MoveTo %s,%s" % (x or "0", y or "0"))
        elif action == "相對移動":
            lines.append("MoveR %s,%s" % (x or "0", y or "0"))
        elif action == "滾輪滾動":
            lines.append("MouseWheel %s" % count)
        elif action in ("保存滑鼠位置", "恢復滑鼠位置", "鎖定滑鼠位置",
                        "解除滑鼠鎖定", "等待按滑鼠鍵", "得到滑鼠位置"):
            lines.append({"保存滑鼠位置": "SaveMousePos",
                          "恢復滑鼠位置": "RestoreMousePos",
                          "鎖定滑鼠位置": "LockMouse",
                          "解除滑鼠鎖定": "UnlockMouse",
                          "等待按滑鼠鍵": "按鍵=WaitClick()",
                          "得到滑鼠位置": "GetCursorPos intX,intY"}[action])
        else:
            cmd = {"左鍵單擊": "LeftClick", "左鍵雙擊": "LeftDoubleClick",
                   "右鍵單擊": "RightClick", "中鍵單擊": "MiddleClick",
                   "左鍵按下": "LeftDown", "左鍵彈起": "LeftUp",
                   "右鍵按下": "RightDown", "右鍵彈起": "RightUp",
                   "中鍵按下": "MiddleDown", "中鍵彈起": "MiddleUp"}[action]
            if x and y:
                lines.append("MoveTo %s,%s" % (x, y))
            lines.append("%s %s" % (cmd, count))
        self.insert_code("\n".join(lines) + "\n")

    def _ctl_swatch_bg(self):
        color = re.sub(r"^[^:：]*[:：]", "", self._ctl_color_var.get()).strip()
        if re.fullmatch(r"[0-9A-Fa-f]{6}", color):
            self._ctl_swatch.configure(bg="#" + color)  # 影片色塊照所選顏色

    def _insert_ifcolor(self):
        # DIALOG 151 id1085 插入→（如果點…的顏色則執行）：顯示值
        # 即原版 ini 儲存點 P1（358,230 / F2F2F2），直接插入
        point = re.search(r"X\s*=\s*(-?\d+)\s*Y\s*=\s*(-?\d+)",
                          self._ctl_point.get())
        if not point:
            point = re.search(r"(-?\d+)\s*[,，]\s*(-?\d+)",
                              self._ctl_point.get())
        if not point:
            self._insert_prompt(
                "如果點",
                "請先抓點或輸入坐標（格式：P1：X=0 Y=0），"
                "再按「插入→」。", self._ctl_point)
            return
        x, y = point.group(1), point.group(2)
        color = re.sub(r"^[^:：]*[:：]", "",
                       self._ctl_color_var.get()).strip()
        if not color:
            self._insert_prompt(
                "如果點",
                "請先抓色或輸入顏色（BGR 十六進位），"
                "再按「插入→」。", self._ctl_color)
            return
        self.insert_code(
            'IfColor %s,%s,"%s",%d Then\n    \nEnd If\n'
            % (x, y, color, self._ctl_color_mode.current()))

    def _show_color_form(self):
        current = self._color_forms.get(self._color_action.get())
        for form in set(self._color_forms.values()):
            if form is current:
                form.pack(fill="x")
            else:
                form.pack_forget()

    def _insert_color_action(self):
        action = self._color_action.get()
        if action == "得到指定點顏色":
            # command.xml：GetColor=GetPixelColor(x,y)
            self.insert_code("%s = GetPixelColor(%s, %s)\n" % (
                self._color_return.get().strip() or "GetColor",
                self._gp_x.get().strip() or "0",
                self._gp_y.get().strip() or "0"))
        elif action == "找圖":
            self._insert_findpic()
        elif action == "查找含透明色的圖形":
            # 清單14D：原寫死範圍/圖片/相似度/空透明色，表單
            # 找色範圍與顏色欄位全被忽略；照 STRING 61933
            # FindPicEx 簽名用表單範圍＋顏色作透明色（圖片/相似度
            # 此表單無欄位，保留預設供改）
            self.insert_code(
                'FindPicEx %s,"圖片.bmp",0.9,"%s",intX,intY\n'
                % (self._rect_args(), self._fc_color.get().strip()))
            self._show_rect_warn()
        else:
            cmd = {"找色": "FindColor", "模糊找色": "FindColorEx",
                   "中心找色": "FindCenterColor"}[action]
            extra = ",0,0.9" if cmd == "FindColorEx" else ""
            self.insert_code('%s %s,"%s"%s,intX,intY\n' % (
                cmd, self._rect_args(),
                self._fc_color.get().strip() or "0000FF", extra))
            self._show_rect_warn()

    def _show_rect_warn(self):
        warn = getattr(self, "_rect_warn", None)
        if warn:
            self._rect_warn = None
            self.status.configure(text=warn)

    def _rect_args(self):
        # 清單14D：原範圍欄填 abc/少欄位靜默補 0 插入
        # FindColor abc,0,0,0 壞碼；非整數欄位改用全螢幕預設
        # 並在狀態列提示（不中斷插入流程）
        parts = [p.strip() for p in self._fc_rect.get().split(",")]
        ok = len(parts) >= 4 and all(
            re.fullmatch(r"-?\d+", x or "") for x in parts[:4])
        if not ok:
            # 先存警告，insert_code 會覆寫狀態列，插入後再顯示
            self._rect_warn = ("找色範圍格式應為 左,上,右,下（整數），"
                               "已改用 0,0,1024,768")
            return "0,0,1024,768"
        return ",".join(parts[:4])

    def _insert_findcolor(self):
        self.insert_code(
            'FindColor %s,"%s",intX,intY\n'
            % (self._rect_args(), self._fc_color.get().strip() or "0000FF"))

    def _insert_findpic(self):
        rect = self._fp_rect.get().strip() or "0,0,1024,768"
        self.insert_code(
            'FindPic %s,"%s",%s,intX,intY\n'
            % (rect, self._fp_file.get().strip() or "圖片.bmp",
               self._fp_sim.get().strip() or "0.9"))

    # ------------------------------------------------------------ 全部命令樹
    # chang 原圖：根「按鍵精靈-全部命令」/基本命令(鍵盤/鼠標/控制/顏色圖形/
    # 其他/多線程/{}事件子程序)/界面事件/標準VBS命令/插件命令/我的命令庫，
    # 虛線連接、方框 +/- 展開符、分類/子分類/葉節點圖示、選中藍底白字。
    def _search_commands(self):
        self._build_command_tree()
        keyword = self.search_var.get().strip()
        rows = getattr(self, "_cmd_rows", [])
        leaves = [r for r in rows if not r["children"]]
        # 清單14D：搜尋無結果原只剩根節點、無任何提示；
        # 無結果時根節點無子節點（leaves 只剩根），有結果
        # leaves 為符合命令數
        root = getattr(self, "_cmd_root", {})
        if keyword and not root.get("children"):
            self.status.configure(
                text="搜索「%s」：沒有符合的命令" % keyword)
        elif keyword:
            self.status.configure(
                text="搜索「%s」：%d 個命令" % (keyword, len(leaves)))

    def _build_command_tree(self):
        keyword = self.search_var.get().strip().lower()

        def build(nodes, depth):
            rows = []
            for node in nodes or []:
                desc = node.get("desc", "")
                insert = node.get("insert", "") or ""
                children = build(node.get("children") or [], depth + 1)
                match = (not keyword or keyword in desc.lower()
                         or keyword in insert.lower())
                if keyword and not match and not children:
                    continue
                text = _display(desc)
                if text == "事件子程序":
                    text = "{} 事件子程序"  # 原圖前綴
                rows.append({"text": text, "node": node, "depth": depth,
                             "children": children, "insert": insert,
                             "open": bool(keyword)})
            return rows

        self._cmd_root = {"text": "按鍵精靈 - 全部命令", "node": {},
                          "depth": 0, "children": build(COMMAND_TREE, 1),
                          "insert": "", "open": True}
        self._cmd_selected = None
        self._draw_command_tree()

    def _cmd_visible_rows(self):
        rows = []

        def walk(row, ancestors):
            rows.append((row, ancestors))
            if row["open"]:
                kids = row["children"]
                for i, kid in enumerate(kids):
                    walk(kid, ancestors + [i < len(kids) - 1])
        walk(self._cmd_root, [])
        return rows

    def _draw_command_tree(self):
        canvas = self.cmd_tree
        canvas.delete("all")
        visible = self._cmd_visible_rows()
        self._cmd_rows = [row for row, _a in visible]
        row_h, indent, x0 = 21, 19, 10
        for index, (row, ancestors) in enumerate(visible):
            y = index * row_h + row_h // 2
            depth = row["depth"]
            icon_x = x0 + depth * indent
            # 虛線：祖先層垂直線 + 本列水平線（原圖點線）
            for level, has_next in enumerate(ancestors):
                lx = x0 + level * indent - 9
                if has_next:
                    canvas.create_line(lx, index * row_h, lx,
                                       (index + 1) * row_h,
                                       fill="#9a9a9a", dash=(1, 2))
            if depth:
                lx = icon_x - 9
                canvas.create_line(lx, y, icon_x - 2, y,
                                   fill="#9a9a9a", dash=(1, 2))
                if index + 1 < len(visible) and ancestors and ancestors[-1]:
                    canvas.create_line(lx, y, lx, (index + 1) * row_h,
                                       fill="#9a9a9a", dash=(1, 2))
            if row["children"]:
                bx = icon_x - 9
                canvas.create_rectangle(bx - 4, y - 4, bx + 4, y + 4,
                                        outline="#808080", fill="white")
                canvas.create_line(bx - 2, y, bx + 2, y, fill="#404040")
                if not row["open"]:
                    canvas.create_line(bx, y - 2, bx, y + 2, fill="#404040")
            self._draw_cmd_icon(icon_x + 7, y, row)
            selected = row is self._cmd_selected
            text_id = canvas.create_text(
                icon_x + 17, y, text=row["text"], anchor="w", font=FONT,
                fill="white" if selected else "black")
            if selected:
                bbox = canvas.bbox(text_id)
                rect = canvas.create_rectangle(
                    bbox[0] - 2, bbox[1] - 1, bbox[2] + 2, bbox[3] + 1,
                    fill="#316ac5", outline="")
                canvas.tag_lower(rect, text_id)
        canvas.configure(scrollregion=(0, 0, 600,
                                       max(len(visible) * row_h, 1)))

    def _draw_cmd_icon(self, cx, cy, row):
        canvas = self.cmd_tree
        if row["depth"] == 0 or row["text"] == "我的命令庫":
            canvas.create_rectangle(cx - 6, cy - 5, cx + 1, cy + 4,
                                    fill="#c000c0", outline="#800080")
            canvas.create_rectangle(cx - 1, cy - 7, cx + 6, cy,
                                    fill="#ffc000", outline="#a08000")
        elif row["depth"] == 1:
            canvas.create_rectangle(cx - 6, cy - 5, cx, cy + 3,
                                    fill="#e000e0", outline="#900090")
            canvas.create_rectangle(cx - 1, cy - 2, cx + 6, cy + 6,
                                    fill="#3060ff", outline="#2040a0")
        elif row["children"]:
            for dx in (-4, 4):  # 子分類 ∞ 形圖示（原圖）
                canvas.create_oval(cx + dx - 4, cy - 4, cx + dx + 4, cy + 4,
                                   outline="#707070")
        else:
            canvas.create_polygon(cx, cy - 6, cx + 5, cy, cx, cy + 6,
                                  cx - 5, cy, fill="#00a0a0",
                                  outline="#006060")

    def _cmd_row_at(self, event):
        y = self.cmd_tree.canvasy(event.y)
        index = int(y // 21)
        if 0 <= index < len(self._cmd_rows):
            return self._cmd_rows[index], index
        return None, -1

    def _cmd_tree_click(self, event):
        row, _index = self._cmd_row_at(event)
        if row is None:
            return
        icon_x = 10 + row["depth"] * 19
        # 清單14D：橫捲後 event.x 未換算 canvas 座標，+/- 展開
        # 符點擊位置偏移（_cmd_row_at 已用 canvasy，x 漏了）
        click_x = self.cmd_tree.canvasx(event.x)
        if row["children"] and abs(click_x - (icon_x - 9)) <= 6:
            row["open"] = not row["open"]
            self._draw_command_tree()
            return
        self._select_command(row)

    def _cmd_tree_double(self, event):
        row, _index = self._cmd_row_at(event)
        if row is None:
            return
        if row["children"]:
            row["open"] = not row["open"]
            self._draw_command_tree()
        else:
            self._select_command(row)
            self._insert_command()

    def _select_command(self, row):
        self._cmd_selected = row
        self._draw_command_tree()
        self._on_command_select(row)

    def select_command_path(self, *texts):
        """展開路徑並選取末項（截圖/測試用，如 基本命令>鍵盤命令>KeyUp 彈起）。"""
        row = self._cmd_root
        row["open"] = True
        for text in texts:
            found = None
            for kid in row["children"]:
                if kid["text"].startswith(text):
                    found = kid
                    break
            if found is None:
                return False
            row = found
            if row["children"]:
                row["open"] = True
        self._select_command(row)
        return True

    _CMD_KB_TYPES = {"KeyPress": "按鍵", "KeyDown": "按下", "KeyUp": "彈起",
                     "KeyPressH": "按鍵", "KeyDownH": "按下",
                     "KeyUpH": "彈起", "KeyPressS": "按鍵",
                     "KeyDownS": "按下", "KeyUpS": "彈起"}

    def _on_command_select(self, row):
        text = row["text"]
        word = text.split()[0] if text.split() else ""
        node = row.get("node") or {}
        insert = row.get("insert") or ""
        if hasattr(self, "_cmd_insert_var"):
            self._cmd_insert_var.set(insert)
        # 底部參數表單：鍵盤命令照原圖，其餘插入框
        if word in self._CMD_KB_TYPES:
            self._cmd_insert_row.pack_forget()
            self._cmd_kb_form.pack(fill="x")
            self._cmd_kb_type.set(self._CMD_KB_TYPES[word])
            self._cmd_kb_count.set("1")
            self._cmd_kb_suffix = ("H" if word.endswith("H") else
                                   "S" if word.endswith("S")
                                   and word != "KeyPress" else "")
        else:
            self._cmd_kb_form.pack_forget()
            self._cmd_insert_row.pack(fill="x")
        self._show_command_help(row, word, node)

    def _insert_cmd_keyboard(self):
        key = self._cmd_kb_key.get().strip()
        if not key:
            self.status.configure(text="請先輸入按鍵")
            self._cmd_kb_key.set("")
            return
        cmd = {"按鍵": "KeyPress", "按下": "KeyDown",
               "彈起": "KeyUp"}[self._cmd_kb_type.get()]
        cmd += getattr(self, "_cmd_kb_suffix", "")
        count = self._valid_count(self._cmd_kb_count.get(), "鍵盤命令")
        if count is None:
            return
        arg = key if key.isdigit() else '"%s"' % key
        self.insert_code("%s %s,%d\n" % (cmd, arg, count))

    def _show_command_help(self, row, word, node):
        """底部幫助結構化表格（原圖）：命令名稱綠字/命令功能/命令參數+捲軸。"""
        if not hasattr(self, "help_text"):
            return
        desc = _display(node.get("desc", row["text"]))
        chinese = desc[len(word):].strip() if desc.startswith(word) else desc
        if word in self._CMD_KB_TYPES:
            function = "鍵盤" + self._CMD_KB_TYPES[word]
            params = ("參數1 整數型，鍵盤虛擬碼（8.X支援 按鍵字元）\n"
                      "參數2 整數型，次數")
        elif node.get("help"):
            function = _display(str(node["help"]).strip())
            params = ""
        else:
            function = chinese or desc
            template = row.get("insert") or ""
            args = template[len(word):].strip() if template.startswith(word) else ""
            params = "\n".join(
                "參數%d %s" % (i + 1, _display(a.strip()))
                for i, a in enumerate(args.split(",")) if a.strip())
        extra = ""
        if qm_help is not None and word:
            try:
                extra = qm_help.get_help(word) or ""
            except Exception:
                extra = ""
        text = self.help_text
        text.configure(state="normal")
        text.delete("1.0", "end")
        text.tag_configure("cmd_label", background="#e6e6e6",
                           foreground="#555555")
        text.tag_configure("cmd_name", foreground="#008000",
                           font=(FONT[0], 14, "bold"))
        text.tag_configure("cmd_body", foreground="#222222")
        text.insert("end", " 命令名稱 ", "cmd_label")
        text.insert("end", "  %s\n" % desc, "cmd_name")
        text.insert("end", " 命令功能 ", "cmd_label")
        text.insert("end", "  %s\n" % function, "cmd_body")
        if params:
            text.insert("end", " 命令參數 ", "cmd_label")
            lines = params.split("\n")
            text.insert("end", "  %s\n" % lines[0], "cmd_body")
            for line in lines[1:]:
                text.insert("end", "          %s\n" % line, "cmd_body")
        if extra:
            text.insert("end", "\n%s\n" % _display(str(extra)), "cmd_body")
        text.configure(state="disabled")
        text.yview_moveto(0)
        if hasattr(self, "_bottom_notebook") and hasattr(self, "_help_tab"):
            try:
                self._select_bottom(self._help_tab)
            except Exception:
                pass

    def _insert_command(self, _event=None):
        row = getattr(self, "_cmd_selected", None)
        if row is not None and (row["text"].split() or [""])[0] in \
                self._CMD_KB_TYPES and self._cmd_kb_key.get().strip():
            self._insert_cmd_keyboard()
            return
        text = ""
        if hasattr(self, "_cmd_insert_var"):
            text = self._cmd_insert_var.get().strip()
        if not text and row is not None:
            text = row.get("insert") or ""
        if text:
            self.insert_code(text + "\n")  # command.xml 模板原文不轉字
        else:
            # 清單14D：未選命令/選到分類按插入原靜默無反應
            self.status.configure(
                text="請先在全部命令樹選擇一個命令再插入")

    def insert_code(self, text):
        if not str(text or "").strip():
            self.status.configure(text="沒有可插入的語句")
            return
        # 焦點在檔尾且末行無換行時先補換行，插入語句自成一行、
        # 不黏在末行後（行間焦點在最後一行之後的語意，推定）
        if self.code.index("insert") == self.code.index("end-1c") \
                and self.get_code() and not self.get_code().endswith("\n"):
            text = "\n" + text
        self.code.insert("insert", text)
        self._focus_after_eof = False
        self._modified = True
        self._refresh_gutter()
        self._schedule_highlight()
        # 插入是離散點擊、非打字：立即刷新普通檢視。舊版走
        # _schedule_normal 400ms debounce，實測點擊到出現約
        # 415-425ms（chang 回報插入有點延遲）；打字路徑
        # _on_modified 的 debounce 保留不變。
        self._refresh_normal()
        # 焦點已隨游標下移到插入內容之後；捲到焦點行確保可見
        total = len(self._physical_lines())
        if total:
            row = min(self._display_row_for(self._insert_focus_line()),
                      len(self._normal_rows or [1]))
            self.normal.see("%d.0" % row)
            self.after_idle(self._draw_insert_focus)
        self.status.configure(text="已插入：%s" % text.strip().splitlines()[0])

    # ------------------------------------------------------------ 附件頁
    # Step13 照 chang 原版截圖 attachment_original_chang.png 全頁對齊：
    # 頂部工具列 添加/刪除/刪除所有/釋放/釋放所有（無附件/未選取時灰階
    # 停用，照截圖）+檢視模式下拉；中大空白列表（捲軸+滾輪）；右預覽框
    # +無預覽、附件使用須知兩條（照截圖逐字）、附件使用幫助連結。
    # DIALOG 207 的「您的腳本包含下列附件/保 存/放 棄」截圖頁面未出現，
    # 故不顯示（保存走工具列，_attach_save/_attach_discard 方法保留）。
    _ATTACH_NOTES = (
        "附件使用須知：\n\n"
        "1.附件中的bmp圖片可以直接在找圖命令中調用"
        "調用方法請查看幫助裡FindPic命令的說明。\n\n"
        "2.可以展開指定擴展名的附件，"
        "請看PutAttachment命令的說明。")

    def _attach_gray_icon(self, img):
        """原版 icon 轉灰階（停用態，照截圖）；純 Tk 逐像素，不依賴 PIL。"""
        if img is None:
            return None
        gray = tk.PhotoImage(master=self, width=img.width(),
                             height=img.height())
        for y in range(img.height()):
            for x in range(img.width()):
                if img.transparency_get(x, y):
                    gray.transparency_set(x, y, True)
                else:
                    red, green, blue = img.get(x, y)
                    value = int(0.299 * red + 0.587 * green + 0.114 * blue)
                    gray.put("#%02x%02x%02x" % (value, value, value), (x, y))
        return gray

    def _build_attach_panel(self):
        # 截圖列表為空白無欄位標題；檢視模式讀 qmacro.ini
        # [MacroAttach]（缺檔預設大圖示，Mode=0 對應為推定）
        if getattr(self, "_attach_display", None) not in ATTACH_VIEW_MODES:
            self._attach_display = "大圖示"
        panel = tk.Frame(self._body, bg="#f3f3f3")  # Step14I 量測附件底#f3f3f3
        self._left_panels["attach"] = panel
        self._attach_page = panel
        panel.rowconfigure(1, weight=1)
        panel.columnconfigure(0, weight=76, uniform="attach_cols")
        panel.columnconfigure(1, weight=24, minsize=220,  # Step15B 小視窗預覽欄收斂(原260)
                              uniform="attach_cols")

        # 頂部工具列（截圖：淺灰底、icon+文字橫排、檢視模式在分隔線後）
        toolbar = tk.Frame(panel, bg="#f7f7f7", height=34)  # Step14I 量測附件工具列34px
        toolbar.grid(row=0, column=0, columnspan=2, sticky="ew")
        toolbar.pack_propagate(False)
        self._attach_tools = {}
        self._attach_tool_enabled = {}
        for key, icon, text, func in (
                ("add", "folder_new", "添加", self._attach_add),
                ("remove", "img_delete", "刪除", self._attach_remove),
                ("remove_all", "img_delete", "刪除所有",
                 self._attach_remove_all),
                ("release", "window_copy", "釋放", self._attach_release),
                ("release_all", "window_copy", "釋放所有",
                 self._attach_release_all)):
            item = tk.Frame(toolbar, bg="#f7f7f7")
            item.pack(side="left", padx=(10, 2), pady=4)
            img = _small_icon(icon, master=self)
            gray = self._attach_gray_icon(img)
            if img is not None:
                self._icon_refs.extend([img, gray])
            icon_label = tk.Label(item, image=img, bg="#f7f7f7")
            icon_label.pack(side="left")
            text_label = tk.Label(item, text=text, bg="#f7f7f7",
                              font=(FONT[0], 11))
            text_label.pack(side="left", padx=(3, 2))
            self._attach_tools[key] = (item, icon_label, text_label,
                                       img, gray, func)
            self._attach_tool_enabled[key] = True
            for widget in (item, icon_label, text_label):
                widget.bind("<Button-1>",
                            lambda _e, k=key: self._attach_tool_click(k))
                widget.bind("<Enter>",
                            lambda _e, k=key: self._attach_tool_hover(k, True))
                widget.bind("<Leave>",
                            lambda _e, k=key: self._attach_tool_hover(k, False))
        # 分隔線 + 檢視模式下拉（截圖 icon+▾，MENU 256 四種顯示方式）
        tk.Frame(toolbar, bg="#c8c8c8", width=1).pack(
            side="left", fill="y", padx=8, pady=5)
        self._attach_display_var = tk.StringVar(value=self._attach_display)
        view_item = tk.Frame(toolbar, bg="#f7f7f7", cursor="hand2")
        view_item.pack(side="left", pady=4)
        view_img = _small_icon("qui_list", master=self)
        if view_img is not None:
            self._icon_refs.append(view_img)
        view_icon = tk.Label(view_item, image=view_img, bg="#f7f7f7",
                             cursor="hand2")
        view_icon.pack(side="left")
        view_arrow = tk.Label(view_item, text="▾", font=FONT_SMALL,
                              bg="#f7f7f7", cursor="hand2")
        view_arrow.pack(side="left", padx=(2, 2))
        self._attach_view_menu = tk.Menu(self, tearoff=0, font=FONT_SMALL)
        for mode_name in ("大圖示", "小圖示", "列表", "詳細資訊"):
            self._attach_view_menu.add_radiobutton(
                label=mode_name, value=mode_name,
                variable=self._attach_display_var,
                command=self._attach_display_changed)
        for widget in (view_item, view_icon, view_arrow):
            widget.bind("<Button-1>", self._attach_view_popup)
            widget.bind("<Enter>", lambda _e: self._attach_view_hover(True))
            widget.bind("<Leave>", lambda _e: self._attach_view_hover(False))
        self._attach_view_widgets = (view_item, view_icon, view_arrow)
        tk.Frame(toolbar, bg="#d4d4d4", height=1).pack(
            side="bottom", fill="x")

        # 中：大空白列表區（白底細框、細捲軸、滾輪）
        list_frame = tk.Frame(panel, bg="white", highlightthickness=1,
                              highlightbackground="#9a9a9a",
                              highlightcolor="#9a9a9a")
        list_frame.grid(row=1, column=0, sticky="nsew", padx=(6, 0), pady=6)
        list_frame.rowconfigure(0, weight=1)
        list_frame.columnconfigure(0, weight=1)
        style = ttk.Style(self)
        style.configure("Attach.Treeview", background="white",
                        fieldbackground="white", rowheight=36,
                        font=FONT_SMALL, relief="flat", borderwidth=0)
        style.map("Attach.Treeview",
                  background=[("selected", "#cce8ff")],
                  foreground=[("selected", "black")])
        self.attach_list = ttk.Treeview(
            list_frame, columns=("size",), show="tree",
            style="Attach.Treeview")
        self.attach_list.heading("#0", text="名稱")
        self.attach_list.heading("size", text="大小")
        self.attach_list.column("#0", width=420, minwidth=120,
                                stretch=True)  # Step15B 原620撐爆1024
        self.attach_list.column("size", width=110, minwidth=60, anchor="e",
                                stretch=False)
        self.attach_list.grid(row=0, column=0, sticky="nsew")
        scroll = self._thin_scrollbar(list_frame, orient="vertical",
                                      command=self.attach_list.yview)
        scroll.grid(row=0, column=1, sticky="ns")
        self._attach_scroll = scroll
        self.attach_list.configure(yscrollcommand=scroll.set)
        self.attach_list.bind("<<TreeviewSelect>>",
                              lambda _e: self._attach_selection_changed())
        self.attach_list.bind(
            "<Double-Button-1>",
            lambda _e: self._attach_preview() if self._attach_selected()
            else None)
        for seq, units in (("<Button-4>", -3), ("<Button-5>", 3)):
            self.attach_list.bind(
                seq, lambda _e, u=units: (
                    self.attach_list.yview_scroll(u, "units"), "break")[1])
        self.attach_list.bind(
            "<MouseWheel>",
            lambda e: (self.attach_list.yview_scroll(
                -3 if e.delta > 0 else 3, "units"), "break")[1])

        # 右：預覽框 + 無預覽 + 使用須知 + 幫助連結（照截圖位置）
        right = tk.Frame(panel, bg="#f3f3f3")
        right.grid(row=1, column=1, sticky="nsew", padx=8, pady=6)
        self._attach_preview_box = tk.Frame(
            right, bg="white", highlightthickness=1,
            highlightbackground="#8a8a8a", highlightcolor="#8a8a8a",
            height=260)
        self._attach_preview_box.pack(fill="x", pady=(2, 2))
        self._attach_preview_box.pack_propagate(False)
        self._attach_preview_img_label = tk.Label(
            self._attach_preview_box, bg="white")
        self._attach_preview_img_label.pack(expand=True)
        self._attach_preview_img = None
        self._attach_preview_label = tk.Label(
            right, text="無預覽", font=FONT, bg="#f3f3f3", anchor="w")
        self._attach_preview_label.pack(fill="x")
        tk.Frame(right, bg="#f3f3f3").pack(fill="both", expand=True)
        self._attach_notes_label = tk.Label(
            right, text=self._ATTACH_NOTES, font=FONT, bg="#f3f3f3",
            fg="black", justify="left", anchor="w", wraplength=210)
        self._attach_notes_label.pack(fill="x", pady=(0, 10))
        help_link = tk.Label(
            right, text="附件使用幫助", bg="#f3f3f3", fg="#0000ee",
            cursor="hand2", anchor="w",
            font=(FONT[0], FONT[1], "underline"))
        help_link.pack(fill="x", pady=(0, 2))
        help_link.bind("<Button-1>", lambda _e: self._attach_help())
        right.bind("<Configure>", self._attach_right_resized)

    def _attach_right_resized(self, event):
        # 預覽框近正方形（截圖約245x235）；須知文字隨右欄寬換行
        width = event.width
        if width > 60:
            height = max(180, width - 4)
            if abs(self._attach_preview_box.winfo_height() - height) > 2:
                self._attach_preview_box.configure(height=height)
            self._attach_notes_label.configure(wraplength=width - 4)

    def _attach_tool_click(self, key):
        if self._attach_tool_enabled.get(key):
            self._attach_tools[key][5]()

    def _attach_tool_hover(self, key, on):
        if not self._attach_tool_enabled.get(key):
            return
        bg = "#cce8ff" if on else "#f7f7f7"
        item, icon_label, text_label = self._attach_tools[key][:3]
        for widget in (item, icon_label, text_label):
            widget.configure(bg=bg)

    def _attach_view_hover(self, on):
        bg = "#cce8ff" if on else "#f7f7f7"
        for widget in self._attach_view_widgets:
            widget.configure(bg=bg)

    def _attach_view_popup(self, _event=None):
        item = self._attach_view_widgets[0]
        self._attach_view_menu.tk_popup(
            item.winfo_rootx(), item.winfo_rooty() + item.winfo_height())

    def _attach_update_state(self):
        """工具列停用態照截圖：添加恆可用；刪除/釋放需選取；
        刪除所有/釋放所有需有附件。停用時 icon 灰階、文字灰。"""
        if not hasattr(self, "_attach_tools"):
            return
        has = bool(self._attachments())
        selected = bool(self._attach_selected())
        enabled = {"add": True, "remove": selected,
                   "remove_all": has, "release": selected,
                   "release_all": has}
        for key, on in enabled.items():
            self._attach_tool_enabled[key] = on
            item, icon_label, text_label, img, gray, _func = \
                self._attach_tools[key]
            icon_label.configure(image=img if on else gray)
            text_label.configure(fg="black" if on else "#9a9a9a")
            cursor = "hand2" if on else ""
            for widget in (item, icon_label, text_label):
                widget.configure(bg="#f7f7f7", cursor=cursor)

    def _attach_selection_changed(self):
        self._attach_update_state()
        self._attach_update_preview()

    def _attach_image(self, data):
        """附件 bytes → PhotoImage（PNG/GIF/PPM 直解、BMP 走 _bmp_to_ppm）；
        非圖片或解碼失敗回 None。清單37B 預覽與列表縮略圖共用。"""
        if not data:
            return None
        try:
            import base64 as _b64
            return tk.PhotoImage(master=self, data=_b64.b64encode(data))
        except Exception:
            pass
        if data[:2] == b"BM":
            ppm = _bmp_to_ppm(data)
            if ppm:
                try:
                    return tk.PhotoImage(master=self, data=ppm)
                except Exception:
                    return None
        return None

    def _attach_thumbnail(self, name, data, size=32):
        """圖片附件縮略圖（清單37B）：等比縮到 size 內，非圖片回 None。

        PhotoImage 只能整數 subsample/zoom，小圖放大到接近 size，
        大圖縮小；參照由呼叫端保留防 GC。"""
        img = self._attach_image(data)
        if img is None:
            return None
        width, height = max(1, img.width()), max(1, img.height())
        if width > size or height > size:
            factor = max((width + size - 1) // size,
                         (height + size - 1) // size)
            img = img.subsample(factor, factor)
        elif width < size and height < size:
            zoom = min(size // width, size // height)
            if zoom > 1:
                img = img.zoom(zoom, zoom)
        return img

    def _attach_update_preview(self):
        """右預覽框：選取圖片附件顯示縮圖，否則「無預覽」（照截圖）。"""
        if not hasattr(self, "_attach_preview_label"):
            return
        name = self._attach_selected()
        data = self._attachments().get(name) if name else None
        img = self._attach_image(data)
        if img is not None:
            box_w = max(80, self._attach_preview_box.winfo_width() - 12)
            box_h = max(80, self._attach_preview_box.winfo_height() - 12)
            factor = max(1, (img.width() + box_w - 1) // box_w,
                         (img.height() + box_h - 1) // box_h)
            if factor > 1:
                img = img.subsample(factor, factor)
            elif img.width() * 2 <= box_w and img.height() * 2 <= box_h:
                zoom = min(3, box_w // max(1, img.width()),
                           box_h // max(1, img.height()))
                if zoom > 1:
                    img = img.zoom(zoom, zoom)
            self._attach_preview_img = img
            self._attach_preview_img_label.configure(image=img)
            self._attach_preview_label.configure(text=name)
        else:
            self._attach_preview_img = None
            self._attach_preview_img_label.configure(image="")
            self._attach_preview_label.configure(text="無預覽")

    def _attachments(self):
        if not hasattr(self.qscript, "attachments") or self.qscript.attachments is None:
            self.qscript.attachments = {}
        return self.qscript.attachments

    def _refresh_attach_list(self):
        for item in self.attach_list.get_children():
            self.attach_list.delete(item)
        detail = self._attach_display == "詳細資訊"
        self.attach_list.configure(
            show="tree headings" if detail else "tree")
        ttk.Style(self).configure(
            "Attach.Treeview",
            rowheight={"大圖示": 36, "小圖示": 22, "列表": 20,
                       "詳細資訊": 22}.get(self._attach_display, 22))
        # 清單37B：圖片附件在列表列顯示縮略圖（大圖示32px、其餘16px；
        # 非圖片無圖）。參照存 _attach_thumb_refs 防 GC，刷新時重建。
        thumb_size = 32 if self._attach_display == "大圖示" else 16
        self._attach_thumb_refs = []
        for name, data in sorted(self._attachments().items()):
            thumb = self._attach_thumbnail(name, data, thumb_size)
            if thumb is not None:
                self._attach_thumb_refs.append(thumb)
            self.attach_list.insert(
                "", "end", iid=name or "（未命名附件）",
                text=name or "（未命名附件）",
                image=thumb if thumb is not None else "",
                values=(len(data or b""),) if detail else ("",))
        self._attach_update_state()
        self._attach_update_preview()

    def _editor_rect(self):
        try:
            x, y = self.winfo_rootx(), self.winfo_rooty()
            w, h = self.winfo_width(), self.winfo_height()
            if w >= 800 and h >= 500:
                return (x, y, w, h)
        except Exception:
            pass
        return None

    def _save_qmacro_state(self):
        """寫回 qmacro.ini（保留未知鍵）；清單18：附件檢視與
        視窗位置僅在本次真的改過才寫，全預設不產生檔案。"""
        if save_qmacro_ini is None:
            return
        data = _config_data()
        if self._attach_display != getattr(
                self, "_initial_attach_display", self._attach_display):
            mode = ATTACH_VIEW_MODES.index(self._attach_display) \
                if self._attach_display in ATTACH_VIEW_MODES else 0
            data.setdefault("MacroAttach", {})[
                "MacroAttachViewMode"] = str(mode)
            self._initial_attach_display = self._attach_display
        rect = self._editor_rect()
        if rect is not None and rect != getattr(
                self, "_initial_editor_rect", None):
            x, y, w, h = rect
            data["CEditMacroMainFrameLastPos"] = {
                "Maximize": "0", "Left": str(x), "Top": str(y),
                "Right": str(x + w), "Bottom": str(y + h)}
            self._initial_editor_rect = rect
        try:
            save_qmacro_ini(self._qmacro_path, data)
            self._qmacro_data = data
        except Exception:
            pass

    def _attach_display_changed(self, _event=None):
        self._attach_display = self._attach_display_var.get()
        self._save_qmacro_state()
        self._refresh_attach_list()

    def _attach_selected(self):
        sel = self.attach_list.selection()
        return sel[0] if sel else None

    def _attach_help(self):
        show_text_dialog(self, "附件使用幫助", self._ATTACH_NOTES)

    def _attach_add(self):
        # whatsnew 9.10：添加同名附件時提示是否覆蓋（原靜默覆蓋）
        paths = filedialog.askopenfilenames(title="選擇要加入的附件", parent=self)
        added = 0
        for path in paths or []:
            name = os.path.basename(path)
            if name in self._attachments() and not messagebox.askyesno(
                    "附件", "已存在同名附件「%s」，是否覆蓋？" % name,
                    parent=self):
                continue
            try:
                with open(path, "rb") as fh:
                    self._attachments()[name] = fh.read()
                added += 1
            except OSError as exc:
                messagebox.showerror("附件", "讀取失敗：%s" % exc, parent=self)
        # 清單14D：取消選檔/全部跳過原仍標記已修改，關閉時
        # 誤跳保存確認
        if added:
            self._modified = True
            self.status.configure(text="已添加 %d 個附件" % added)
        self._refresh_attach_list()

    def _attach_preview(self):
        """附件圖片預覽（whatsnew 8.11 附件 BMP 預覽、9.21 修正顯示）。

        PNG/GIF 用 Tk PhotoImage；BMP（未壓縮 24/32bpp）純 Python
        轉 PPM 後顯示，不依賴 PIL。非圖片顯示大小資訊。
        """
        name = self._attach_selected()
        if not name:
            messagebox.showinfo("附件預覽", "請先選取要預覽的附件。",
                                parent=self)
            return
        data = self._attachments().get(name) or b""
        img = None
        try:
            import base64 as _b64
            img = tk.PhotoImage(master=self, data=_b64.b64encode(data))
        except Exception:
            img = None
        if img is None and data[:2] == b"BM":
            ppm = _bmp_to_ppm(data)
            if ppm:
                try:
                    # PPM 須傳原始 bytes（base64 Tk 無法辨識，實測）
                    img = tk.PhotoImage(master=self, data=ppm)
                except Exception:
                    img = None
        win = tk.Toplevel(self)
        win.title("附件預覽 — %s" % name)
        win.transient(self)
        if img is not None:
            # 過大圖縮小到視窗內（subsample 整數倍）
            factor = max(1, (max(img.width(), img.height()) + 639) // 640)
            if factor > 1:
                img = img.subsample(factor, factor)
            self._icon_refs.append(img)
            tk.Label(win, image=img, bg="white").pack(padx=8, pady=8)
            tk.Label(win, text="%s（%d 位元組）" % (name, len(data)),
                     font=FONT_SMALL).pack(pady=(0, 8))
        else:
            tk.Label(win, font=FONT, padx=16, pady=16,
                     text="%s\n%d 位元組\n（非圖片或不支援的圖片格式，"
                          "無法預覽）" % (name, len(data))).pack()
        close_btn = ttk.Button(win, text="關閉", command=win.destroy)
        close_btn.pack(pady=(0, 10))
        center_window(win, self)
        _dialog_keys(win, [close_btn], focus=close_btn,
                     on_escape=win.destroy, on_return=win.destroy)
        return win

    def _attach_remove(self):
        name = self._attach_selected()
        if not name:
            self.status.configure(text="請先選取要刪除的附件")
            return
        del self._attachments()[name]
        self._modified = True
        self._refresh_attach_list()
        self.status.configure(text="已刪除附件：%s" % name)

    def _attach_remove_all(self):
        if not self._attachments():
            return
        if not messagebox.askyesno("附件", "刪除所有附件，確定嗎？",
                                   parent=self):
            return
        count = len(self._attachments())
        self._attachments().clear()
        self._modified = True
        self._refresh_attach_list()
        self.status.configure(text="已刪除所有附件（%d 個）" % count)

    def _attach_release(self):
        name = self._attach_selected()
        if not name:
            messagebox.showinfo("附件", "請先選取要釋放的附件。", parent=self)
            return
        folder = filedialog.askdirectory(title="選擇釋放資料夾", parent=self)
        if not folder:
            return
        # whatsnew 9.31：釋放附件時可取消覆蓋（原靜默覆蓋同名檔）
        # 清單15：附件名含 ../ 不可寫出所選資料夾
        target = os.path.join(folder, os.path.basename(name))
        if not os.path.basename(name):
            messagebox.showerror("附件", "附件名稱不合法，無法釋放。",
                                 parent=self)
            return
        if os.path.exists(target) and not messagebox.askyesno(
                "附件", "「%s」已存在，是否覆蓋？\n（選「否」取消釋放）"
                % target, parent=self):
            return
        try:
            with open(target, "wb") as fh:
                fh.write(self._attachments()[name])
            messagebox.showinfo("附件", "已釋放 %s 到 %s" % (name, folder), parent=self)
        except OSError as exc:
            messagebox.showerror("附件", "釋放失敗：%s" % exc, parent=self)

    def _attach_release_all(self):
        if not self._attachments():
            messagebox.showinfo("附件", "沒有附件可釋放。", parent=self)
            return
        folder = filedialog.askdirectory(title="選擇釋放資料夾", parent=self)
        if not folder:
            return
        existing = [name for name in self._attachments()
                    if os.path.exists(os.path.join(
                        folder, os.path.basename(name)))]
        if existing and not messagebox.askyesno(
                "附件", "下列檔案已存在，是否覆蓋？\n%s\n"
                "（選「否」取消釋放所有）" % "\n".join(sorted(existing)),
                parent=self):
            return
        try:
            for name, data in sorted(self._attachments().items()):
                with open(os.path.join(folder, os.path.basename(name)),
                          "wb") as fh:
                    fh.write(data or b"")
            messagebox.showinfo(
                "附件", "已釋放所有附件（%d 個）到 %s"
                % (len(self._attachments()), folder), parent=self)
        except OSError as exc:
            messagebox.showerror("附件", "釋放失敗：%s" % exc, parent=self)

    def _attach_save(self):
        """DIALOG 207「保 存」：保存腳本（含附件），更新放棄快照。"""
        if self.save():
            self._attach_snapshot = dict(self._attachments())
            self.status.configure(text="附件已保存")

    def _attach_discard(self):
        """DIALOG 207「放 棄」：附件還原到載入/上次保存時狀態。"""
        if self._attach_snapshot is None:
            self.status.configure(text="沒有可放棄的附件修改")
            return
        changed = dict(self._attachments()) != dict(self._attach_snapshot)
        self.qscript.attachments = dict(self._attach_snapshot)
        # 清單14D：附件未變原仍標記已修改
        if changed:
            self._modified = True
        self._refresh_attach_list()
        self.status.configure(
            text="附件已還原（放棄本次附件修改）" if changed
            else "附件未修改，無需放棄")

    # ------------------------------------------------------------ 左：腳本屬性表單
    def _build_props_form_panel(self):
        panel = ttk.Frame(self._left_holder)
        self._left_panels["props"] = panel
        # Step16：屬性表單改 Canvas 捲動（小視窗高不足時不裁切），
        # 捲軸先 pack 保留寬度（見基本命令根因註解）。
        _pf_canvas = tk.Canvas(panel, highlightthickness=0,
                               yscrollincrement=24)
        _pf_scroll = self._thin_scrollbar(panel, command=_pf_canvas.yview)
        _pf_canvas.configure(yscrollcommand=_pf_scroll.set)
        _pf_scroll.pack(side="right", fill="y")
        _pf_canvas.pack(side="left", fill="both", expand=True)
        _pf_inner = ttk.Frame(_pf_canvas)
        _pf_win = _pf_canvas.create_window((0, 0), window=_pf_inner,
                                           anchor="nw")
        _pf_inner.bind("<Configure>", lambda _e: _pf_canvas.configure(
            scrollregion=(0, 0, _pf_inner.winfo_reqwidth(),
                          _pf_inner.winfo_reqheight())))
        _pf_canvas.bind("<Configure>", lambda e: _pf_canvas.itemconfigure(
            _pf_win, width=e.width))
        self._props_form_canvas = _pf_canvas
        self._props_form_scroll = _pf_scroll
        self._props_form_inner = _pf_inner
        ttk.Label(_pf_inner, text="腳本屬性", font=FONT_BOLD).pack(
            anchor="w", padx=8, pady=6)
        form = ttk.Frame(_pf_inner)
        form.pack(fill="x", padx=8)
        form.columnconfigure(1, weight=1)
        row = 0

        def label(text):
            nonlocal row
            ttk.Label(form, text=text, font=FONT).grid(
                row=row, column=0, sticky="e", padx=4, pady=4)
            row += 1
            return row - 1

        r = label("腳本描述：")
        self.prop_desc = tk.StringVar()
        desc_entry = ttk.Entry(form, textvariable=self.prop_desc, font=FONT)
        desc_entry.grid(row=r, column=1, sticky="ew", padx=4, pady=4)
        desc_entry.bind("<FocusOut>", lambda _e: self._apply_props())
        self._hotkey_widgets = {}
        for key, text in (("begin", "啟動熱鍵："), ("pause", "暫停/繼續熱鍵："),
                          ("stop", "中止熱鍵："), ("stopall", "全部中止熱鍵：")):
            r = label(text)
            widget = HotkeyCapture(form, 0, 0,
                                   on_change=lambda *_a: self._apply_props())
            widget.grid(row=r, column=1, sticky="w", padx=4, pady=4)
            self._hotkey_widgets[key] = widget
        self.prop_begin = self._hotkey_widgets["begin"]
        self.prop_pause = self._hotkey_widgets["pause"]
        self.prop_stop = self._hotkey_widgets["stop"]
        r = label("循環方式：")
        # DIALOG 136「我想讓這些動作」：循環/循環到按中止鍵為止/循環一段時間
        self.prop_repeat_type = ttk.Combobox(
            form, values=["循環", "循環到按中止鍵為止", "循環一段時間"],
            state="readonly", font=FONT, width=16)
        self.prop_repeat_type.grid(row=r, column=1, sticky="w", padx=4, pady=4)
        self.prop_repeat_type.bind("<<ComboboxSelected>>",
                                   lambda _e: self._on_repeat_type())
        r = label("循環次數/秒數：")
        self.prop_repeat_num = tk.StringVar(value="1")
        spin = ttk.Spinbox(form, from_=1, to=999999,
                           textvariable=self.prop_repeat_num, font=FONT, width=10)
        self.prop_repeat_spin = spin
        spin.grid(row=r, column=1, sticky="w", padx=4, pady=4)
        spin.bind("<FocusOut>", lambda _e: self._apply_props())
        self.prop_enable = tk.BooleanVar(value=True)
        self.prop_runonce = tk.BooleanVar(value=True)
        self.prop_autorun = tk.BooleanVar(value=False)
        for text, var in (("啟用腳本（主視窗列表啟用熱鍵）", self.prop_enable),
                          ("禁止重複運行", self.prop_runonce),
                          ("自動運行（程式啟動時）", self.prop_autorun)):
            ttk.Checkbutton(form, variable=var, text=text,
                            command=self._apply_props).grid(
                                row=row, column=1, sticky="w", padx=4, pady=3)
            row += 1
        ttk.Button(form, text="套用屬性", command=self._apply_props).grid(
            row=row, column=1, sticky="w", padx=4, pady=10)
        ttk.Label(_pf_inner, text="右側「腳本屬性」樹也可雙擊編輯；\n"
                              "全部中止熱鍵存入腳本 StopAllHotkey 欄位。",
                  font=FONT_SMALL, foreground="#555555").pack(
                      anchor="w", padx=8, pady=6)
        self._bind_wheel(_pf_inner,
                         lambda u: _pf_canvas.yview_scroll(u, "units"),
                         include_all=True)
        self._bind_wheel(_pf_canvas,
                         lambda u: _pf_canvas.yview_scroll(u, "units"),
                         recursive=False)

    def _general(self):
        if not isinstance(getattr(self.qscript, "general", None), dict):
            self.qscript.general = {}
        return self.qscript.general

    def _repeat(self):
        if not isinstance(getattr(self.qscript, "repeat", None), dict):
            self.qscript.repeat = {}
        return self.qscript.repeat

    def _gi(self, key, default=0):
        try:
            return int(float(self._general().get(key, default) or 0))
        except (TypeError, ValueError):
            return default

    def _load_props_form(self):
        general = self._general()
        self.prop_desc.set(str(general.get("Description", "") or ""))
        self._hotkey_widgets["begin"].set(self._gi("BeginHotkey", 121),
                                          self._gi("BeginHotkeyMod"))
        self._hotkey_widgets["pause"].set(self._gi("PauseHotkey"),
                                          self._gi("PauseHotkeyMod"))
        self._hotkey_widgets["stop"].set(self._gi("StopHotkey", 123),
                                         self._gi("StopHotkeyMod"))
        # 原圖全部中止=F12（同中止熱鍵）；.Q 無 StopAllHotkey 時以中止
        # 熱鍵為預設（推定），非舊版自創 F11
        self._hotkey_widgets["stopall"].set(
            self._gi("StopAllHotkey", self._gi("StopHotkey", 123)),
            self._gi("StopAllHotkeyMod"))
        try:
            rtype = int(self._repeat().get("Type", 0))
        except (TypeError, ValueError):
            rtype = 0
        # Type=2 循環一段時間（DIALOG 136，Number=秒，推定對映）
        self.prop_repeat_type.current(rtype if rtype in (0, 1, 2) else 0)
        # Type=1（循環到按中止鍵為止）Number 無意義：原版範例為未初始化
        # 垃圾值（3954080/1943232333），不照顯示，欄位清空停用。
        if rtype == 1:
            self.prop_repeat_num.set("")
            self.prop_repeat_spin.configure(state="disabled")
        else:
            self.prop_repeat_num.set(str(self._repeat().get("Number", 1)))
            self.prop_repeat_spin.configure(state="normal")
        self.prop_enable.set(str(general.get("Enable", 1)) not in ("0", "False"))
        self.prop_runonce.set(str(general.get("RunOnce", 1)) not in ("0", "False"))
        self.prop_autorun.set(str(general.get("AutoRun", 0)) not in ("0", "False"))

    def _on_repeat_type(self):
        if self.prop_repeat_type.current() == 1:
            self.prop_repeat_num.set("")
            self.prop_repeat_spin.configure(state="disabled")
        else:
            self.prop_repeat_spin.configure(state="normal")
            if not self.prop_repeat_num.get().strip().isdigit():
                self.prop_repeat_num.set("1")
        self._apply_props()

    def _apply_props(self):
        general, repeat = self._general(), self._repeat()
        old_general, old_repeat = dict(general), dict(repeat)
        general["Description"] = self.prop_desc.get().strip()
        for key, fields in (("begin", ("BeginHotkey", "BeginHotkeyMod")),
                            ("pause", ("PauseHotkey", "PauseHotkeyMod")),
                            ("stop", ("StopHotkey", "StopHotkeyMod")),
                            ("stopall", ("StopAllHotkey", "StopAllHotkeyMod"))):
            vk, mod = self._hotkey_widgets[key].get()
            general[fields[0]], general[fields[1]] = vk, mod
        general["Enable"] = 1 if self.prop_enable.get() else 0
        general["RunOnce"] = 1 if self.prop_runonce.get() else 0
        general["AutoRun"] = 1 if self.prop_autorun.get() else 0
        repeat["Type"] = self.prop_repeat_type.current()
        if repeat["Type"] != 1:   # Type=1 不寫 Number（保留原檔值）
            try:
                repeat["Number"] = max(1, int(self.prop_repeat_num.get()))
            except ValueError:
                repeat["Number"] = 1
        # 只在屬性真的改變時標記未保存（分頁切換 stash 會呼叫本函數，
        # 無條件標記會讓每分頁切換後都變未保存）
        def _changed(old, new, defaults):
            # 缺鍵視為預設值（原檔常無 StopAllHotkey 等鍵，補預設不算修改）
            return any(str(old.get(key, defaults.get(key, "")))
                       != str(new.get(key, defaults.get(key, "")))
                       for key in set(old) | set(new))
        if _changed(old_general, general,
                    {"Description": "", "BeginHotkey": 121,
                     "BeginHotkeyMod": 0, "PauseHotkey": 0,
                     "PauseHotkeyMod": 0, "StopHotkey": 123,
                     "StopHotkeyMod": 0, "StopAllHotkey": 123,
                     "StopAllHotkeyMod": 0, "Enable": 1, "RunOnce": 1,
                     "AutoRun": 0}) or \
                _changed(old_repeat, repeat, {"Type": 0, "Number": 1}):
            self._modified = True
        self.title("按鍵精靈 - %s" % (general["Description"] or "未命名腳本"))
        if hasattr(self, "_header_title"):
            self._header_title.configure(text=self.title())
        self._refresh_props_tree()
        self._refresh_tab_bar()

    # ------------------------------------------------------------ 中央編輯區
    def _build_center(self):
        center = ttk.Frame(self._center_holder)
        self._center = center
        top = tk.Frame(center, bg="#f0f0f0", height=28)
        top.pack(fill="x", pady=(0, 2))
        top.pack_propagate(False)
        self._view_buttons = {}
        for mode, text, icon in (("normal", "普通", "tb_debug"),
                                 ("raw", "原始檔案", "script_file")):
            # video6 分頁高約24：普通約72px、原始檔案約92px，左小 icon
            btn = tk.Button(top, text=text, font=FONT, relief="ridge",
                            borderwidth=1, bg="#e9e9e9",
                            activebackground="white", compound="left",
                            command=lambda m=mode: self._switch_view(m))
            img = _small_icon(icon, master=self, sub=2 if icon == "script_file" else 3)
            if img is not None:
                self._icon_refs.append(img)
                btn.configure(image=img)
            btn.pack(side="left", padx=(2, 0), pady=2, ipadx=6)
            self._view_buttons[mode] = btn
        self._sub_var = tk.StringVar(value="搜索副程式")  # STRING 62088
        self._sub_combo = ttk.Combobox(top, textvariable=self._sub_var,
                                       font=FONT)
        # video6 搜索副程式下拉撐滿中欄右側（約285px@1284）
        self._sub_combo.pack(side="left", fill="x", expand=True,
                             padx=(8, 4), pady=3)
        self._sub_combo.bind("<<ComboboxSelected>>", self._goto_sub)
        self._sub_combo.bind("<Button-1>", lambda _e: self._refresh_subs())
        self._sub_combo.bind("<KeyRelease>", self._filter_subs)
        self._sub_combo.bind("<Return>", self._goto_sub_filtered)
        self._sub_combo.bind("<FocusIn>", lambda _e: self._sub_var.set("")
                             if self._sub_var.get() == "搜索副程式" else None)
        # 清單14D：失焦原不還原 placeholder，欄位留空白不知用途
        self._sub_combo.bind(
            "<FocusOut>", lambda _e: self._sub_var.set("搜索副程式")
            if not self._sub_var.get().strip() else None)
        self._all_subs = []

        # 程式碼左側小 icon 工具列（照原版 editor1/editor2 左列小圖示）
        work = ttk.Frame(center)
        work.pack(fill="both", expand=True)
        work.rowconfigure(0, weight=1)
        work.columnconfigure(1, weight=1)
        side = tk.Frame(work, bg="#f0f0f0", width=42)  # PIL mid strip w~43  # video6 小icon欄約34px淺灰
        side.grid(row=0, column=0, sticky="ns", padx=(0, 2))
        side.pack_propagate(False)
        # Step15B：16鈕總高>小視窗工作區，改 Canvas 捲動不裁切
        _side_canvas = tk.Canvas(side, bg="#f0f0f0", width=42,
                                 highlightthickness=0)
        _side_canvas.pack(fill="both", expand=True)
        _side_inner = tk.Frame(_side_canvas, bg="#f0f0f0")
        _side_win = _side_canvas.create_window((0, 0), window=_side_inner,
                                               anchor="nw", width=42)
        _side_inner.bind("<Configure>", lambda _e: _side_canvas.configure(
            scrollregion=_side_canvas.bbox("all")))
        _side_canvas.configure(yscrollincrement=18)
        self._side_canvas = _side_canvas
        self._bind_wheel(_side_canvas,
                         lambda u: _side_canvas.yview_scroll(u, "units"),
                         recursive=False)
        side = _side_inner
        self._side_buttons = {}
        # Step12 工人E：icon 改 bmp217 圖條原圖 side_*（18x19，192 色鍵），
        # 順序照 chang 截圖（跳轉到指定行 Go 在查找之前；STRING 62148
        # 僅定前 14 項，62215/62216/33073 三項順序以截圖為準），
        # 分組分隔線照截圖（刪除/中斷點/粘帖/刪除注釋/重做/查找並替換後）。
        for key, icon, tip, func in (
                ("down", "side_down", "當前選中的語句向下移動一行",
                 lambda: self.move_line(1)),
                ("up", "side_up", "當前選中的語句上移一行",
                 lambda: self.move_line(-1)),
                ("delete", "side_delete", "刪除當前語句", self.delete_line),
                ("breakpoint", "side_breakpoint",
                 "在當前選中的語句上設置調試中斷點",
                 lambda: self.toggle_breakpoint(self._current_line_no())),
                ("cut", "side_cut", "剪下",
                 lambda: self._cut_line(self._current_line_no())),
                ("copy", "side_copy", "複製",
                 lambda: self._copy_line(self._current_line_no())),
                ("paste", "side_paste", "粘帖",
                 lambda: self._paste_line(self._current_line_no())),
                ("comment_add", "side_comment_add", "增加注釋",
                 lambda: self.set_comment(True)),
                ("comment_del", "side_comment_del", "刪除注釋",
                 lambda: self.set_comment(False)),
                ("undo", "side_undo", "撤銷", self._undo),
                ("redo", "side_redo", "重做", self._redo),
                ("goto", "side_goto", "跳轉到指定行", self.open_goto_line),
                ("find", "side_find", "查找",
                 lambda: self.find_replace(False)),
                ("replace", "side_replace", "查找並替換",
                 lambda: self.find_replace(True)),
                ("align", "side_align", "對齊", self.auto_indent_action),
                ("smartfix", "side_smartfix", "智能糾錯", self.smart_fix)):
            btn = tk.Button(side, relief="flat", bg="#f0f0f0",  # video6 無灰框
                            activebackground="#cce8ff", command=func,
                            borderwidth=0, highlightthickness=0,
                            padx=1, pady=1, width=36, height=30)  # pitch ~34
            img = _small_icon(icon, master=self)
            if img is not None:
                self._icon_refs.append(img)
                btn.configure(image=img)
            else:
                btn.configure(text=tip[:1], font=FONT_SMALL)
            btn.pack(pady=2)
            _Tooltip(btn, tip)
            self._side_buttons[key] = btn
            btn.bind("<Button-4>", lambda _e: _side_canvas.yview_scroll(-2, "units"), add="+")
            btn.bind("<Button-5>", lambda _e: _side_canvas.yview_scroll(2, "units"), add="+")
            # Step16：Windows 滾輪是 <MouseWheel>，舊版只有 Linux 鍵
            btn.bind("<MouseWheel>",
                     lambda e: _side_canvas.yview_scroll(
                         -2 if e.delta > 0 else 2, "units"), add="+")
            if key in ("delete", "breakpoint", "paste", "comment_del",
                       "redo", "replace"):   # 截圖分組分隔線
                tk.Frame(side, bg="#c8c8c8", height=1).pack(
                    fill="x", padx=3, pady=2)

        stack = ttk.Frame(work)
        stack.grid(row=0, column=1, sticky="nsew")
        stack.rowconfigure(0, weight=1)
        stack.columnconfigure(0, weight=1)
        self._raw_frame = ttk.Frame(stack)
        self._raw_frame.grid(row=0, column=0, sticky="nsew")
        self._build_code_tab(self._raw_frame)
        self._normal_frame = ttk.Frame(stack)
        self._normal_frame.grid(row=0, column=0, sticky="nsew")
        self._build_normal_tab(self._normal_frame)
        self._switch_view("normal")  # Step10：照原版截圖預設普通視圖

    def _switch_view(self, mode):
        # 清單14D：已在該檢視再點同鈕原重繪檢視說明，蓋掉
        # 使用者正在看的命令幫助；同模式只確保框架在前
        same = getattr(self, "_view_mode", None) == mode
        self._view_mode = mode
        for name, btn in self._view_buttons.items():
            btn.configure(bg="white" if name == mode else "#e9e9e9",
                          fg="black",
                          font=(FONT_SMALL[0], FONT_SMALL[1],
                                "bold" if name == mode else "normal"))
        if mode == "normal":
            self._refresh_normal()
            self._normal_frame.tkraise()
        else:
            self._raw_frame.tkraise()
            self.code.focus_set()
        if not same:
            self._show_view_help(mode)

    def _build_code_tab(self, parent):
        frame = ttk.Frame(parent)
        frame.pack(fill="both", expand=True)
        # 原始行號：右緣對齊、teal #008284、字高 11-12（量測
        # editor_raw_compare_chang.png）；欄寬含折疊/斷點記號欄
        gutter_holder = tk.Frame(frame, width=64, bg="white")
        gutter_holder.pack(side="left", fill="y")
        gutter_holder.pack_propagate(False)
        self.gutter = tk.Text(gutter_holder, width=6,
                              font=(CODE_FONT[0], -17),
                              bg="#ffffff", fg="#008284", relief="flat",
                              borderwidth=0, padx=1, pady=1,
                              state="disabled", wrap="none",
                              cursor="hand2")
        self.gutter.pack(fill="both", expand=True)
        # 原版行號右側點線分隔（量測約在行號右緣外 2px）；Tk 無
        # 點線欄框，以 1px 淺灰實線近似（推定/限制）
        tk.Frame(frame, bg="#b8d8d8", width=1).pack(
            side="left", fill="y")
        yscroll = self._thin_scrollbar(frame, orient="vertical")
        yscroll.pack(side="right", fill="y")
        xscroll = self._thin_scrollbar(parent, orient="horizontal")
        # Step16：before=frame 先保留高度，否則 expand frame 佔滿擠掉橫捲軸
        xscroll.pack(side="bottom", fill="x", before=frame)
        self.code = tk.Text(frame, font=(CODE_FONT[0], -18, "bold"),
                            bg="white", wrap="none", padx=10, pady=1,  # 行號右緣->文字約23px(量測)
                            spacing1=0, spacing3=0,  # pitch=linespace,行號欄spacing補齊
                            relief="flat", borderwidth=0, undo=True,
                            yscrollcommand=self._on_code_scroll,
                            xscrollcommand=xscroll.set)
        self.code.pack(side="left", fill="both", expand=True)
        yscroll.configure(command=self._scroll_both)
        xscroll.configure(command=self.code.xview)
        self._yscroll = yscroll
        # Step14K D21：色票照 syntax.xml COLOR_DATA（SYNTAX_COLORS）
        self.code.tag_configure("keyword",
                                foreground=SYNTAX_COLORS["keyword"])
        self.code.tag_configure("string", foreground="#000000")  # raw_compare string black
        self.code.tag_configure("comment",
                                foreground=SYNTAX_COLORS["comment"])
        self.code.tag_configure("hyperlink", foreground="#0000cc",
                                underline=True)
        self.code.tag_configure("number", foreground="#000000")  # raw_compare number black
        self.code.tag_configure("current_line", background="#fff8d6")
        self.code.tag_configure("break_line", background="#ffd6d6")
        # 清單37B 同字高亮：選取詞全文件同字底色（色值推定）
        self.code.tag_configure("same_word", background="#ffe08a")
        self.gutter.tag_configure("bp", foreground="#d40000",
                                  font=(CODE_FONT[0], -17, "bold"))
        self.gutter.tag_configure("bm", foreground="#1450c8",
                                  font=(CODE_FONT[0], -17, "bold"))
        self.gutter.tag_configure("foldmark", foreground="#14804a")
        self.gutter.bind("<Button-1>", self._on_gutter_click)
        self.gutter.bind("<Button-3>", self._on_gutter_menu)
        self.code.bind("<<Modified>>", self._on_modified)
        self.code.bind("<KeyRelease>", self._on_code_key_release)
        self.code.bind("<ButtonRelease-1>", self._on_cursor_move)
        # 清單37B：選取變化觸發同字高亮（去抖 120ms）
        self.code.bind("<<Selection>>",
                       lambda _e: self._schedule_same_word(), add="+")
        self.code.bind("<Tab>", self._on_tab)
        self.code.bind("<Control-space>", self._show_completion)
        self.code.bind("<Control-F2>", self._toggle_bookmark_event)
        self.code.bind("<F2>", self._goto_next_bookmark)
        self.code.bind("<Up>", self._completion_nav)
        self.code.bind("<Down>", self._completion_nav)
        self.code.bind("<Return>", self._completion_accept_event)
        self.code.bind("<Escape>", self._completion_hide_event)
        self.code.bind("<FocusOut>", lambda _e: self.after(
            150, self._hide_completion))
        # Step6：原始檔案右鍵 MENU 214、跳轉到行 Ctrl+G（DIALOG 573）
        self.code.bind("<Button-3>", self._raw_context_menu)
        self.code.bind("<Control-a>", lambda _e: (self._select_all(),
                                                  "break")[1])
        self.code.bind("<Control-A>", lambda _e: (self._select_all(),
                                                  "break")[1])
        self.code.bind("<Control-g>", self._goto_line_event)
        self.code.bind("<Control-G>", self._goto_line_event)
        # Ctrl+滑鼠左鍵跳轉 GOTO/CALL 目標（STRING 61892 小技巧）
        self.code.bind("<Control-Button-1>", self._ctrl_click_jump)
        self._bind_wheel(self.code, lambda u: self._scroll_both(
            "scroll", u, "units"))
        # Step16：滾輪在行號欄上也要捲（舊版無反應）
        self._bind_wheel(self.gutter, lambda u: self._scroll_both(
            "scroll", u, "units"))
        self._code_xscroll = xscroll

    def _build_normal_tab(self, parent):
        frame = ttk.Frame(parent)
        frame.pack(fill="both", expand=True)
        # 普通行號：左緣對齊（量測單/雙字左緣同 x、右緣不齊）、
        # 灰字、字高 11、欄寬 63、行號左內縮 15（editor_lineno14
        # /focus_line 量測）；pitch 由 _align_gutter_pitch 補齊
        gutter_holder = tk.Frame(frame, width=63, bg="white")
        gutter_holder.pack(side="left", fill="y")
        gutter_holder.pack_propagate(False)
        self.normal_gutter = tk.Text(gutter_holder, width=4,
                                     font=("微軟正黑體", -15),
                                     bg="white", fg="#b0b0b0",  # 量測行號核心灰約200,抗鋸齒後接近
                                     relief="flat", borderwidth=0,
                                     padx=14, pady=1,
                                     state="disabled", wrap="none",
                                     spacing1=0, spacing3=0,
                                     cursor="hand2")
        self.normal_gutter.pack(fill="both", expand=True)
        tk.Frame(frame, bg="#404040", width=1).pack(
            side="left", fill="y")  # 原版行號欄右緣直線
        yscroll = self._thin_scrollbar(frame, orient="vertical")
        yscroll.pack(side="right", fill="y")
        self.normal = tk.Text(frame, font=("微軟正黑體", -20),
                              bg="white", padx=20, pady=1,
                              spacing1=0, spacing3=0,  # 全形20px/文字距分隔線22
                              wrap="none", relief="flat", borderwidth=0,
                              state="disabled",
                              yscrollcommand=lambda f, l: (
                                  yscroll.set(f, l),
                                  self.normal_gutter.yview_moveto(f),
                                  self.after_idle(
                                      self._draw_insert_focus)))
        _nx = self._thin_scrollbar(parent, orient="horizontal",
                                   command=self.normal.xview)
        self.normal.configure(xscrollcommand=_nx.set)  # Step15B 橫捲軸
        _nx.pack(side="bottom", fill="x", before=frame)  # Step16 先保留高度
        self.normal.pack(side="left", fill="both", expand=True)
        yscroll.configure(command=lambda *a: (self.normal.yview(*a),
                                              self.normal_gutter.yview(*a)))
        # 普通視圖顏色（照證據圖）：循環/條件紫、鍵盤/滑鼠/延時藍、註釋綠
        self.normal.tag_configure("loop", foreground="#c000c0")
        self.normal.tag_configure("condition", foreground="#c000c0")
        # normal_compare PIL blue core (0,153,255) #0099ff
        for _tag in ("keyboard", "mouse", "delay", "other"):
            self.normal.tag_configure(_tag, foreground="#0099ff")
        self.normal.tag_configure("comment", foreground="#008000")
        self.normal.tag_configure("break_line", background="#ffd6d6")
        # 插入焦點（證據 ui_ref/editor_focus_line_chang.png 量測：
        # 行間 1px 深灰線 #4d4d4d 橫貫、左側小三角「>」置中於
        # 線、焦點下一行淺灰底 #e6e6e6；STRING 32965「當前插入
        # 位置」）。舊版點選行只設游標、普通檢視無任何指示，
        # 使用者看不到插入會落在哪。
        self.normal.tag_configure("insert_focus", background="#e6e6e6")
        self._focus_rule = tk.Frame(self.normal, bg="#262626", height=1)  # 量測黑線核心26
        # 三角量測（editor_focus_line_chang.png）：分隔線 x124、
        # 三角 x134-139（線右 10-15px）、文字左緣 x146，三角
        # 全在文字左邊距內、距字 7px。舊版 Label「>」寬逾邊距
        # 壓到字（chang 回報），改 7x11 小三角畫布置於邊距內。
        # 三角掛外層 frame（非 Text 子控件）：Text 內 place 座標
        # 被 padx/內部偏移，實測落點與 winfo_x 不一致會壓字或
        # 落入行號欄；frame 座標=行號欄63+分隔線1+邊距9。
        self._focus_chevron = tk.Canvas(
            frame, width=7, height=11, bg="white",
            highlightthickness=0, borderwidth=0)
        self._focus_chevron.create_polygon(
            1, 1, 1, 10, 6, 5, outline="#404040", fill="white")
        self.normal.bind("<Configure>",
                         lambda _e: self.after_idle(
                             self._draw_insert_focus), add="+")
        self.normal_gutter.tag_configure(
            "bp", foreground="#d40000",
            font=("微軟正黑體", -15, "bold"))
        self.normal_gutter.tag_configure(
            "bm", foreground="#1450c8",
            font=("微軟正黑體", -15, "bold"))
        self.normal_gutter.tag_configure("foldmark", foreground="#14804a")
        self.normal_gutter.bind("<Button-1>", self._on_gutter_click)
        self.normal_gutter.bind("<Button-3>", self._on_gutter_menu)
        self.normal.bind("<Double-1>", self._normal_double_click)
        self.normal.bind("<ButtonRelease-1>", self._normal_click)
        # Step6：普通視圖右鍵 MENU 158、行號區右鍵 MENU 139（含中斷點）
        self.normal.bind("<Button-3>", self._normal_context_menu)
        self.normal_gutter.bind("<Button-3>", self._normal_gutter_menu)
        self.normal.bind("<Control-g>", self._goto_line_event)
        self.normal.bind("<Control-G>", self._goto_line_event)
        self.normal.bind("<Control-Button-1>", self._ctrl_click_jump)
        # 原版普通檢視無全選/框選、只有單行焦點（MENU 158 無
        # 「選擇所有」，對照原始檔案 MENU 214 有；焦點截圖只有
        # 單行灰底）。Tk Text 預設拖曳/Ctrl+A/Shift+方向會框選，
        # 全部攔下；點選行間設焦點（ButtonRelease-1）與雙擊編輯
        # 不受影響。Del 刪焦點行。
        for _seq in ("<Button-1>", "<B1-Motion>", "<Shift-Button-1>",
                     "<Control-a>", "<Control-A>",
                     "<Shift-Left>", "<Shift-Right>", "<Shift-Up>",
                     "<Shift-Down>", "<Shift-Home>", "<Shift-End>",
                     "<Shift-Prior>", "<Shift-Next>"):
            self.normal.bind(_seq, lambda _e: "break")
            self.normal_gutter.bind(_seq, lambda _e: "break", add="+")
        self.normal.bind("<Delete>", self._normal_delete_key)
        # 上下鍵逐行移動焦點（chang 影片：灰底+黑線+三角跟隨；
        # 邊界夾在首/末顯示列為推定，無影片證據不做捲繞/越界）
        self.normal.bind("<Up>", lambda _e: self._normal_move_focus(-1))
        self.normal.bind("<Down>",
                         lambda _e: self._normal_move_focus(1))
        self.normal_gutter.bind(
            "<Up>", lambda _e: self._normal_move_focus(-1), add="+")
        self.normal_gutter.bind(
            "<Down>", lambda _e: self._normal_move_focus(1), add="+")
        self._bind_wheel(self.normal, lambda u: (
            self.normal.yview_scroll(u, "units"),
            self.normal_gutter.yview_scroll(u, "units")))
        self._bind_wheel(self.normal_gutter, lambda u: (
            self.normal.yview_scroll(u, "units"),
            self.normal_gutter.yview_scroll(u, "units")))
        self._normal_scroll = yscroll
        self._normal_xscroll = _nx

    def _schedule_normal(self):
        if self._normal_job:
            self.after_cancel(self._normal_job)
        self._normal_job = self.after(400, self._refresh_normal)

    # 普通視圖行類別小 icon（原版圖）
    _CATEGORY_ICONS = {
        "keyboard": ("main_new", 2), "mouse": ("picker_mouse", 4),
        "loop": ("run", 1), "condition": ("question", 1),
        "delay": ("pause", 1), "comment": ("attach_link", 1),
    }

    def _category_icon(self, category):
        if not hasattr(self, "_category_icon_cache"):
            self._category_icon_cache = {}
        if category not in self._category_icon_cache:
            spec = self._CATEGORY_ICONS.get(category)
            img = _small_icon(spec[0], master=self, sub=spec[1]) if spec \
                else None
            if img is None:      # 對齊用空白圖
                try:
                    img = tk.PhotoImage(master=self, width=16, height=16)
                except Exception:
                    img = None
            self._category_icon_cache[category] = img
            if img is not None:
                self._icon_refs.append(img)
        return self._category_icon_cache[category]

    def _physical_lines(self):
        """原始碼物理行（含檔尾換行後的空行）。

        splitlines() 會丟掉檔尾空行：13 行內容+中間空行+檔尾
        換行時只剩 13 行，普通檢視標不到原版的 14（chang
        editor_lineno14_chang.png）。故以 split("\n") 為準；
        空腳本為 1 個空行。
        """
        return self.get_code().replace("\r\n", "\n").split("\n")

    def _normal_display_rows(self, lines=None):
        """普通檢視顯示列的物理行號清單。

        證據（editor_lineno14/normal_compare2/focus_line）：
        中間空行計入編號但不佔顯示列（行號 7 下一列直接 9、
        pitch 連續無空列）；檔尾空行佔一列並編號（14 灰底）。
        多個檔尾空行只顯示最後一列、純空白行同空行（推定）。
        原始檔案則逐物理行顯示（含中間空行 8，raw_compare）。
        """
        if lines is None:
            lines = self._physical_lines()
        rows = [i for i, line in enumerate(lines, 1)
                if line.strip() or i == len(lines)]
        return rows or [1]

    def _display_row_for(self, physical):
        """物理行 -> 普通顯示列（空行對到下一顯示列）。"""
        rows = getattr(self, "_normal_rows", None) or \
            self._normal_display_rows()
        for row, line in enumerate(rows, 1):
            if line >= physical:
                return row
        return len(rows) + 1

    def _physical_for_display(self, row):
        rows = getattr(self, "_normal_rows", None) or \
            self._normal_display_rows()
        row = max(1, min(row, len(rows)))
        return rows[row - 1]

    def _refresh_normal(self):
        if self._normal_job:
            try:
                self.after_cancel(self._normal_job)
            except tk.TclError:
                pass
            self._normal_job = None
        lines = self._physical_lines()
        rows = self._normal_display_rows(lines)
        # 焦點在檔尾之後且末行有內容：加一列虛擬空列承載灰底
        # （黑線在最後一行下方、灰底空列、三角；chang 明確
        # 規則：每一行的焦點都是那行的底下，點最後一行焦點在
        # 最後一行底下）。末行已是空行時該空列即檔尾列。
        eof_row = bool(getattr(self, "_focus_after_eof", False)
                       and lines and lines[-1].strip())
        if not eof_row:
            self._focus_after_eof = False
        if eof_row:
            rows = rows + [len(lines) + 1]
        self._normal_rows = rows
        self.normal.configure(state="normal")
        self.normal.delete("1.0", "end")
        for row, index in enumerate(rows, 1):
            line = lines[index - 1] if index <= len(lines) else ""
            indent = line[:len(line) - len(line.lstrip())].replace(
                "\t", "    ")
            text, category = translate_line(line)
            self.normal.insert("end", indent + text, category)
            if row < len(rows):
                self.normal.insert("end", "\n")
        self.normal.configure(state="disabled")
        self._fill_gutter(self.normal_gutter, len(lines),
                          labels=rows[:-1] + [""] if eof_row else rows)
        self.normal.tag_remove("break_line", "1.0", "end")
        if self._break_line in rows:
            row = rows.index(self._break_line) + 1
            self.normal.tag_add("break_line", "%d.0" % row,
                                "%d.end" % row)
        # 焦點灰底：灰底列=黑線下方列=插入焦點列（chang 明確
        # 規則 2026-12-26：每一行的焦點都是那行的底下，點第
        # N 行黑線在第 N 行下方、插入在第 N 行之後；點最後
        # 一行焦點在檔尾之後的空列）
        self.normal.tag_remove("insert_focus", "1.0", "end")
        focus = self._insert_focus_line()
        row = self._display_row_for(focus)
        if row <= len(rows):
            # 含換行字元使灰底延伸整行寬（原版截圖灰底橫貫）
            self.normal.tag_add(
                "insert_focus", "%d.0" % row,
                "%d.0" % (row + 1) if row < len(rows) else "end")
            self.normal.tag_raise("sel")
            self.normal.tag_raise("break_line")
        self.after_idle(lambda: (
            self._align_gutter_pitch(self.normal, self.normal_gutter, 5),
            self._draw_insert_focus()))

    def _insert_focus_line(self):
        """插入焦點物理行號：插入出現在此行之前（1..行數+1）。

        以原始碼 insert 游標行號為準；插入後游標自然下移到
        插入內容之後，焦點隨之下移、連續插入依序排列。
        檔尾之後（末行無換行）游標被 Tk 夾在末行，以
        _focus_after_eof 另記，回傳行數+1。"""
        if getattr(self, "_focus_after_eof", False):
            return len(self._physical_lines()) + 1
        return int(self.code.index("insert").split(".")[0])

    def set_insert_focus(self, line):
        """設定插入焦點到第 line 物理行之前（line=行數+1 檔尾後）。"""
        lines = self._physical_lines()
        total = len(lines)
        line = max(1, min(line, total + 1))
        if line > total and not lines[-1].strip():
            line = total  # 檔尾空列即焦點列，不再往下
        self._focus_after_eof = line > total
        if self._focus_after_eof:
            self.code.mark_set("insert", "end-1c")
        else:
            self.code.mark_set("insert", "%d.0" % line)
        self._refresh_normal()
        if line <= total:
            self.status.configure(text="插入位置：第 %d 行之前" % line)
        else:
            self.status.configure(text="插入位置：最後一行之後")
        return line

    def _normal_move_focus(self, delta):
        """上下鍵逐顯示列移動焦點（跳過折疊空行，邊界夾住）。

        chang 影片證據：Up/Down 灰底+黑線+三角逐行跟隨。
        第 1 列上/末列下不動為推定（無證據，不捲繞、不越界
        到檔尾之後）。回傳 "break" 攔截 Text 預設游標移動。
        """
        rows = getattr(self, "_normal_rows", None) or \
            self._normal_display_rows()
        row = self._display_row_for(self._insert_focus_line())
        if delta > 0 and row >= len(rows) \
                and not getattr(self, "_focus_after_eof", False):
            # 末列再下：焦點到最後一行底下（檔尾之後空列）
            focus = self.set_insert_focus(
                len(self._physical_lines()) + 1)
            self.normal.see("end")
            self.after_idle(self._draw_insert_focus)
            return "break"
        row = max(1, min(len(rows), row + delta))
        focus = self.set_insert_focus(rows[row - 1])
        self.normal.see("%d.0" % row)
        self.after_idle(self._draw_insert_focus)
        total = len(self._physical_lines())
        if total:
            self._show_help_for_line(min(focus, total))
        return "break"

    def _draw_insert_focus(self):
        """畫焦點標記：選取列上方黑線＋左側小三角（原版樣式）。"""
        rule = getattr(self, "_focus_rule", None)
        chevron = getattr(self, "_focus_chevron", None)
        if rule is None or not rule.winfo_exists():
            return
        if self._view_mode != "normal" or not self.normal.winfo_ismapped():
            rule.place_forget()
            chevron.place_forget()
            return
        rows = getattr(self, "_normal_rows", None) or \
            self._normal_display_rows()
        focus = self._insert_focus_line()
        row = self._display_row_for(focus)
        if row <= len(rows):
            bbox = self.normal.bbox("%d.0" % row)
            y_top = bbox[1] - 2 if bbox else 3
        elif rows:
            bbox = self.normal.bbox("%d.0" % len(rows))
            y_top = bbox[1] + bbox[3] + 1 if bbox else None
        else:
            y_top = 3
        if y_top is None or y_top < 0 or \
                y_top > self.normal.winfo_height():
            rule.place_forget()
            chevron.place_forget()
            return
        rule.place(x=0, y=y_top, relwidth=1.0, height=1)  # 原版黑線自分隔線橫貫
        # 三角置邊距內：frame 座標行號欄63+分隔線1+9=73 起、
        # 尖端 79，文字左緣約 64+21=85，距字約 6px 不壓字
        # （原版量測：分隔線右10-15、距字7）。
        chevron.place(x=self.normal.winfo_x() + 9,
                      y=self.normal.winfo_y() + max(0, y_top - 5))
        tk.Misc.lift(rule)
        tk.Misc.lift(chevron)  # Canvas.lift 是 tag_raise，勿用

    def _normal_line(self, event):
        """點擊位置的物理行號（顯示列映射回物理行）。

        點最後一列下方空白（更下方亦同）回傳行數+1（檔尾
        之後）：Tk index @x,y 會夾回末列，須以末列 bbox
        底緣判定，否則點不到檔尾焦點（chang 回報）。"""
        rows = getattr(self, "_normal_rows", None) or \
            self._normal_display_rows()
        if rows:
            bbox = self.normal.bbox("%d.0" % len(rows))
            if bbox and event.y > bbox[1] + bbox[3]:
                return len(self._physical_lines()) + 1
        index = self.normal.index("@%d,%d" % (event.x, event.y))
        return self._physical_for_display(int(index.split(".")[0]))

    def _normal_click(self, event):
        # chang 明確規則（2026-12-26）：每一行的焦點都是那行
        # 的底下——點第 N 行黑線在第 N 行下方、灰底為其下
        # 一列、插入在第 N 行之後；點最後一行焦點在檔尾
        # 之後空列。點檔尾下方空白同樣到檔尾之後。
        line = self._normal_line(event)
        total = len(self._physical_lines())
        focus = self.set_insert_focus(
            line + 1 if line <= total else total + 1)
        try:
            self.normal.focus_set()  # 之後 Up/Down 逐行移動
        except tk.TclError:
            pass
        if total:
            self._show_help_for_line(min(focus, total))

    def _normal_double_click(self, event):
        line = self._normal_line(event)
        if line > len(self._physical_lines()):
            self.set_insert_focus(line)
            return
        if self._edit_normal_line(line):
            return
        self._switch_view("raw")
        self.code.mark_set("insert", "%d.0" % line)
        self.code.see("%d.0" % line)
        self.code.focus_set()

    def _edit_normal_line(self, line, values=None):
        """普通視圖編輯一行：可解析參數時彈表單（values 給定則直接回寫，
        供表單確定與自動驗證用）。回傳是否已處理（True=不跳原始檔案）。"""
        lines = self.get_code().splitlines()
        if not 1 <= line <= len(lines):
            return False
        spec = parse_editable(lines[line - 1])
        if spec is None:
            return False
        if values is not None:
            self._apply_line_edit(line, spec, values)
            return True
        self._show_param_form(line, spec)
        return True

    def _apply_line_edit(self, line, spec, values):
        lines = self.get_code().splitlines()
        old = lines[line - 1]
        indent = old[:len(old) - len(old.lstrip())]
        new = indent + build_editable(spec, values)
        self.code.delete("%d.0" % line, "%d.end" % line)
        self.code.insert("%d.0" % line, new)
        self._modified = True
        self._refresh_gutter()
        self._highlight()
        self._refresh_normal()
        self.status.configure(text="第 %d 行已更新：%s" % (line, new.strip()))
        self._append_output("普通視圖編輯第 %d 行：%s" % (line, new.strip()))

    def _show_param_form(self, line, spec):
        win = tk.Toplevel(self)
        win.title("編輯參數 — %s（第 %d 行）" % (spec["title"], line))
        win.configure(bg=COLOR_BG)
        win.transient(self)
        win.resizable(False, False)
        ttk.Label(win, text=translate_line(
            self.get_code().splitlines()[line - 1])[0],
            font=FONT_BOLD).grid(row=0, column=0, columnspan=2,
                                 padx=12, pady=(10, 4), sticky="w")
        vars_ = {}
        for row, (key, label, value) in enumerate(spec["fields"], 1):
            ttk.Label(win, text=label + "：", font=FONT).grid(
                row=row, column=0, padx=(12, 4), pady=4, sticky="e")
            var = tk.StringVar(value=value)
            vars_[key] = var
            entry = ttk.Entry(win, textvariable=var, width=34, font=FONT)
            entry.grid(row=row, column=1, padx=(0, 12), pady=4, sticky="w")
            if row == 1:
                entry.focus_set()
                entry.select_range(0, "end")

        def confirm(_event=None):
            values = {k: v.get() for k, v in vars_.items()}
            win.destroy()
            self._apply_line_edit(line, spec, values)

        frame = ttk.Frame(win)
        frame.grid(row=len(spec["fields"]) + 1, column=0, columnspan=2,
                   pady=(6, 12))
        ttk.Button(frame, text="確定", width=12, command=confirm).pack(
            side="left", padx=6)
        ttk.Button(frame, text="取消", width=12, command=win.destroy).pack(
            side="left", padx=6)
        win.bind("<Return>", confirm)
        win.bind("<Escape>", lambda _e: win.destroy())
        center_window(win, self)
        win.grab_set()
        return win

    def _refresh_subs(self):
        subs = []
        for index, line in enumerate(self.get_code().splitlines(), 1):
            match = re.match(r"\s*(Sub|Function|Event)\s+([^\s(]+)", line, re.I)
            if match:
                subs.append("%s %s（第 %d 行）" % (match.group(1),
                                                   match.group(2), index))
        self._all_subs = subs
        self._sub_combo.configure(values=subs)

    def _filter_subs(self, _event=None):
        """搜索副程式：輸入即時過濾下拉清單（不分大小寫）。"""
        if not self._all_subs:
            self._refresh_subs()
        text = self._sub_var.get().strip().lower()
        if not text or text == "搜索副程式" or re.search(r"第 \d+ 行", text):
            self._sub_combo.configure(values=self._all_subs)
            return
        self._sub_combo.configure(
            values=[s for s in self._all_subs if text in s.lower()])

    def _goto_sub_filtered(self, _event=None):
        if re.search(r"第 (\d+) 行", self._sub_var.get()):
            self._goto_sub()
            return
        values = list(self._sub_combo.cget("values") or [])
        if values:
            self._sub_var.set(values[0])
            self._goto_sub()
        else:
            # 清單14D：搜尋無副程式按 Enter 原靜默無反應
            self.status.configure(
                text="找不到符合「%s」的副程式"
                     % self._sub_var.get().strip())

    def _goto_sub(self, _event=None):
        match = re.search(r"第 (\d+) 行", self._sub_var.get())
        if not match:
            self.status.configure(
                text="請從下拉選擇副程式（Sub/Function/Event）")
            return
        line = int(match.group(1))
        self._switch_view("raw")
        self.code.mark_set("insert", "%d.0" % line)
        self.code.see("%d.0" % line)
        self.code.focus_set()

    # ------------------------------------------------- 左側小工具列行操作
    def _current_line_no(self):
        return int(self.code.index("insert").split(".")[0])

    def _after_line_edit(self, line, message):
        self._modified = True
        self.code.mark_set("insert", "%d.0" % max(1, line))
        self.code.see("%d.0" % max(1, line))
        self._refresh_gutter()
        self._highlight()
        # 行操作（刪除/移動/註釋等離散點擊）立即同步普通檢視，
        # 不走打字用的 400ms debounce（同 insert_code）
        self._refresh_normal()
        self.status.configure(text=message)

    def move_line(self, delta):
        lines = self.get_code().splitlines()
        line = self._current_line_no()
        target = line + delta
        if not (1 <= line <= len(lines) and 1 <= target <= len(lines)):
            # 清單14D：第一行上移/最後一行下移原靜默
            self.status.configure(
                text="第 %d 行已在%s，無法再%s移"
                     % (line, "第一行" if delta < 0 else "最後一行",
                        "上" if delta < 0 else "下"))
            return False
        _trailing = self.get_code().endswith("\n")
        lines[line - 1], lines[target - 1] = lines[target - 1], lines[line - 1]
        self.code.delete("1.0", "end")
        self.code.insert("1.0", "\n".join(lines)
                         + ("\n" if _trailing else ""))
        if line in self.breakpoints or target in self.breakpoints:
            self.breakpoints.discard(line); self.breakpoints.discard(target)
            self.breakpoints.add(target)
        self._after_line_edit(target, "第 %d 行已%s移" %
                              (line, "上" if delta < 0 else "下"))
        return True

    def delete_line(self, line=None):
        """刪除焦點行（單行）。

        證據：MENU 158/139 id32774 語句刪除、STRING 32774
        「刪除當前選中的語句」、STRING 62148 工具列「刪除當前
        語句」；普通檢視右鍵 MENU 158 無「選擇所有」（原始檔案
        MENU 214 id57642 才有），原版普通檢視無全選/框選、只有
        單行焦點（editor_focus_line_chang.png），刪除只刪焦點行。
        line 給定（右鍵選單點擊行）時刪該行，否則刪焦點行。
        """
        line = line or self._current_line_no()
        if not (1 <= line <= len(self.get_code().splitlines())):
            self.status.configure(text="第 %d 行不存在，無語句可刪除" % line)
            return False
        self.code.delete("%d.0" % line, "%d.0" % (line + 1))
        self.normal.tag_remove("sel", "1.0", "end")
        self._after_line_edit(line, "已刪除第 %d 行" % line)
        return True

    def _normal_delete_key(self, _event=None):
        # Del 刪焦點行（原版 Del 行為無直接證據，推定同語句刪除）
        # 焦點在檔尾之後空列時無行可刪，不誤刪最後一行
        if getattr(self, "_focus_after_eof", False):
            self.status.configure(text="焦點在最後一行之後，無語句可刪除")
            return "break"
        self.delete_line()
        return "break"

    def duplicate_line(self):
        line = self._current_line_no()
        text = self.code.get("%d.0" % line, "%d.end" % line)
        self.code.insert("%d.end" % line, "\n" + text)
        self._after_line_edit(line + 1, "已複製第 %d 行" % line)
        return True

    def toggle_comment(self):
        line = self._current_line_no()
        text = self.code.get("%d.0" % line, "%d.end" % line)
        stripped = text.lstrip()
        indent = text[:len(text) - len(stripped)]
        if stripped.startswith("//"):
            new = indent + stripped[2:].lstrip()
            message = "第 %d 行已取消註釋" % line
        elif stripped.startswith("'"):
            new = indent + stripped[1:].lstrip()
            message = "第 %d 行已取消註釋" % line
        else:
            new = indent + "//" + stripped
            message = "第 %d 行已註釋" % line
        self.code.delete("%d.0" % line, "%d.end" % line)
        self.code.insert("%d.0" % line, new)
        self._after_line_edit(line, message)
        return True

    def set_comment(self, add):
        """STRING 32880/32881 增加注釋/刪除注釋（分開兩鈕）。"""
        line = self._current_line_no()
        text = self.code.get("%d.0" % line, "%d.end" % line)
        stripped = text.lstrip()
        indent = text[:len(text) - len(stripped)]
        if add and not stripped.startswith(("//", "'")):
            new = indent + "//" + stripped
        elif not add and stripped.startswith("//"):
            new = indent + stripped[2:].lstrip()
        elif not add and stripped.startswith("'"):
            new = indent + stripped[1:].lstrip()
        else:
            # 清單14D：已註釋再增加/未註釋刪註釋原靜默
            self.status.configure(
                text="第 %d 行%s注釋" % (
                    line, "已是" if add else "沒有"))
            return False
        self.code.delete("%d.0" % line, "%d.end" % line)
        self.code.insert("%d.0" % line, new)
        self._after_line_edit(line, "第 %d 行已%s注釋" % (
            line, "增加" if add else "刪除"))
        return True

    def insert_label(self, name=None):
        if name is None:
            name = simpledialog.askstring(
                "插入標籤", "標籤名稱（Rem 名稱，Goto 可跳轉）：",
                parent=self)
        if not name:
            return False
        line = self._current_line_no()
        self.code.insert("%d.0" % line, "Rem %s\n" % name.strip())
        self._after_line_edit(line, "已插入標籤 Rem %s" % name.strip())
        return True

    def goto_definition(self, word=None):
        if not word:
            index = self.code.index("insert")
            line_no = int(index.split(".")[0])
            text = self.code.get("%d.0" % line_no, "%d.end" % line_no)
            col = int(index.split(".")[1])
            match = None
            for found in re.finditer(r"[A-Za-z_][\w.]*|[^\s\W]+", text):
                if found.start() <= col <= found.end():
                    match = found
                    break
            word = match.group(0).split(".")[-1] if match else ""
        if not word:
            self.status.configure(text="請先把游標放在副程式/標籤名稱上")
            return False
        pattern = re.compile(
            r"^\s*(?:Sub|Function|Event|Rem)\s+%s\b" % re.escape(word), re.I)
        for index, line in enumerate(self.get_code().splitlines(), 1):
            if pattern.match(line):
                self._switch_view("raw")
                self.code.mark_set("insert", "%d.0" % index)
                self.code.see("%d.0" % index)
                self.code.focus_set()
                self.status.configure(
                    text="已跳到 %s 定義（第 %d 行）" % (word, index))
                return True
        self.status.configure(text="找不到 %s 的定義" % word)
        return False

    # ------------------------------------------------ Step7 自動縮進/智慧糾錯
    # 證據：STRING 61892「腳本編輯工具列新增【自動縮進】按鈕，可對腳本
    # 源碼進行縮進排版（功能熱鍵F4）…【智慧糾錯】按鈕，可自動糾正腳本
    # 中的錯誤」、STRING 62215/62216 工具提示、STRING 62325 去空行提示。
    _INDENT_OPEN = re.compile(
        r"^(if\b.*\bthen|for\b|do\b|while\b|select\s+case\b|sub\b|"
        r"function\b|event\b|class\b|with\b|vbsbegin\b)", re.I)
    _INDENT_MID = re.compile(r"^(elseif\b|else\b|case\b)", re.I)
    _INDENT_CLOSE = re.compile(
        r"^(end\s+(if|sub|function|select|class|with)\b|next\b|loop\b|"
        r"wend\b|vbsend\b)", re.I)

    @classmethod
    def indent_code(cls, code, strip_blank=False):
        """依區塊結構重新縮進（4 空格）；strip_blank 時去除空行。"""
        out = []
        depth = 0
        for raw in (code or "").splitlines():
            line = raw.strip()
            if not line:
                if not strip_blank:
                    out.append("")
                continue
            if cls._INDENT_CLOSE.match(line) or cls._INDENT_MID.match(line):
                depth = max(0, depth - 1)
            out.append("    " * depth + line)
            if cls._INDENT_OPEN.match(line) or cls._INDENT_MID.match(line):
                # 單行 If ... Then <語句> 不開區塊（Then 後有內容）
                if re.match(r"if\b.*\bthen\s+\S", line, re.I) and \
                        not re.search(r"\bthen\s*(//.*)?$", line, re.I):
                    pass
                else:
                    depth += 1
        return "\n".join(out) + ("\n" if out else "")

    def auto_indent(self, strip_blank=None):
        """自動縮進目前腳本；strip_blank=None 用設定值。回傳是否變更。"""
        if strip_blank is None:
            strip_blank = self.editor_settings.get("strip_blank", False)
        before = self.get_code()
        after = self.indent_code(before, strip_blank=strip_blank)
        if after == before:
            self.status.configure(text="自動縮進：已是標準縮進")
            return False
        line = self._current_line_no()
        self.code.delete("1.0", "end")
        self.code.insert("1.0", after)
        self.code.mark_set("insert", "%d.0" % min(
            line, max(1, len(after.splitlines()))))
        self._modified = True
        self._refresh_gutter()
        self._highlight()
        self._refresh_normal()
        self.status.configure(text="自動縮進完成%s"
                              % ("（已去除空行）" if strip_blank else ""))
        return True

    def auto_indent_action(self):
        """F4/工具列入口：首次詢問去空行（STRING 62325，只顯示一次）。"""
        if self._debug_blocked("自動縮進"):
            return False
        if not _config_get("strip_blank_prompted", ""):
            answer = messagebox.askyesno(
                "自動縮進",
                "自動縮進支援縮進時去除空行的功能，你是否需要在縮進時"
                "去除空行？\n注意：本提示只顯示一次，亦可在【設置】->"
                "【腳本格式】中設置。", parent=self)
            _config_set("strip_blank_prompted", 1)
            _config_set("editor_strip_blank", 1 if answer else 0)
            self.editor_settings["strip_blank"] = bool(answer)
        return self.auto_indent()

    @staticmethod
    def _fix_line(line):
        """智慧糾錯單行修正（規則推定，僅無歧義修正；不動字串/註釋內容）。"""
        # 切出字串與註釋，只修程式碼段
        parts = re.split(r'("[^"]*")', line)
        fixed = []
        for part in parts:
            if part.startswith('"'):
                fixed.append(part)
                continue
            comment = ""
            for marker in ("//", "'"):
                pos = part.find(marker)
                if pos >= 0:
                    comment = part[pos:]
                    part = part[:pos]
                    break
            # 全形符號轉半形
            part = part.translate(str.maketrans(
                "（）｛｝，；：＝＋－＊／＜＞＂＇",
                "(){} ,;:=+-*/<>\"\'".replace(" ", "")))
            # 關鍵字黏連：EndIf/EndSub/EndFunction/EndSelect/ElseIf 寫法
            part = re.sub(r"\bEnd(If|Sub|Function|Select|Class|With)\b",
                          r"End \1", part, flags=re.I)
            part = re.sub(r"\bElse\s+If\b", "ElseIf", part, flags=re.I)
            fixed.append(part + comment)
        return "".join(fixed)

    def smart_fix(self):
        """智慧糾錯（STRING 62216）；訊息照 STRING 62217/62218。"""
        if self._debug_blocked("智能糾錯"):
            return 0
        before = self.get_code()
        lines = before.splitlines()
        fixed_lines = [self._fix_line(line) for line in lines]
        changed = [i + 1 for i, (a, b) in enumerate(
            zip(lines, fixed_lines)) if a != b]
        if not changed:
            messagebox.showinfo(
                "智慧糾錯", "您的腳本沒有語法錯誤，不需要進行糾錯。",
                parent=self)
            self.status.configure(text="智慧糾錯：無需糾錯")
            return 0
        after = "\n".join(fixed_lines) + ("\n" if before.endswith("\n")
                                           else "")
        self.code.delete("1.0", "end")
        self.code.insert("1.0", after)
        self._modified = True
        self._refresh_gutter()
        self._highlight()
        self._refresh_normal()
        self._append_output("智慧糾錯完成，已糾錯 %d 行（行：%s）"
                            % (len(changed),
                               ", ".join(str(n) for n in changed[:20])))
        if messagebox.askyesno(
                "智慧糾錯",
                "智慧糾錯完成，已糾錯%u行腳本。\n"
                "您希望查看糾錯前後對比嗎？" % len(changed), parent=self):
            show_text_dialog(
                self, "糾錯前後對比",
                "\n".join("第 %d 行\n  前：%s\n  後：%s"
                          % (n, lines[n - 1], fixed_lines[n - 1])
                          for n in changed))
        return len(changed)

    def _ctrl_click_jump(self, event):
        """Ctrl+滑鼠左鍵：在 GOTO/CALL 上跳轉到目標或副程式（STRING 61892）。"""
        widget = event.widget
        try:
            index = widget.index("@%d,%d" % (event.x, event.y))
        except Exception:
            return None
        line_no = int(index.split(".")[0])
        lines = self.get_code().splitlines()
        if not (1 <= line_no <= len(lines)):
            return None
        text = lines[line_no - 1]
        match = re.search(
            r"\b(?:goto|gosub|call)\s+([^\s(]+)", text, re.I)
        if match:
            self.goto_definition(match.group(1))
            return "break"
        # 非 GOTO/CALL 行：以點選詞跳定義
        self.code.mark_set("insert", "%d.0" % line_no)
        self.goto_definition()
        return "break"

    def get_code(self):
        return self.code.get("1.0", "end-1c")

    def _scroll_both(self, *args):
        self.code.yview(*args)
        self.gutter.yview(*args)

    def _on_code_scroll(self, first, last):
        self._yscroll.set(first, last)
        self.gutter.yview_moveto(first)

    def _fold_starts(self):
        """回傳 {起始行: 結束行}（Step14K D22：syntax.xml OUTLINE_DATA
        八區塊 While/For/With/Sub/Function/Event/Do/VBSBegin，
        outline_blocks 巢狀配對、Exit X 忽略、字串/註釋內不算）。"""
        if outline_blocks is None:
            return {}
        return {start: end for start, end, _label
                in outline_blocks(self.get_code()) if end > start}

    def _gutter_line_text(self, index, fold_starts, normal=False):
        fold = "▸" if index in self._folded else (
            "▾" if index in fold_starts else " ")
        mark = "●" if index in self.breakpoints else (
            "⚑" if index in self.bookmarks else " ")
        if normal:
            if index == "":
                return ""  # 檔尾之後虛擬空列不編號（推定）
            # 普通行號左緣對齊（量測）：數字在最左，記號在數字後，
            # 不因位數/記號改變數字左緣
            return "%d%s%s" % (index, fold, mark)
        # 原始行號右緣對齊（量測）：記號欄固定寬＋3 位數字欄，
        # 單/雙字右緣同 x、數字等寬（等寬字體）
        return "%s%s%3d" % (fold, mark, index)

    def _fill_gutter(self, gutter, total, labels=None):
        """填行號欄。labels 給定時逐顯示列標物理行號（普通檢視
        折疊空行：標籤可跳號如 7,9,...,14）；否則 1..total
        逐物理行（原始檔案含空行）。"""
        normal = gutter is getattr(self, "normal_gutter", None)
        if labels is None:
            labels = list(range(1, total + 1))
        fold_starts = self._fold_starts()
        gutter.configure(state="normal")
        gutter.delete("1.0", "end")
        gutter.insert("1.0", "\n".join(
            self._gutter_line_text(i, fold_starts, normal=normal)
            for i in labels))
        for row, index in enumerate(labels, 1):
            if index == "":
                continue
            if normal:
                fold_at = len(str(index))
                mark_at = fold_at + 1
            else:
                fold_at, mark_at = 0, 1
            if index in fold_starts or index in self._folded:
                gutter.tag_add("foldmark", "%d.%d" % (row, fold_at),
                               "%d.%d" % (row, fold_at + 1))
            if index in self.breakpoints:
                gutter.tag_add("bp", "%d.%d" % (row, mark_at),
                               "%d.%d" % (row, mark_at + 1))
            elif index in self.bookmarks:
                gutter.tag_add("bm", "%d.%d" % (row, mark_at),
                               "%d.%d" % (row, mark_at + 1))
        gutter.configure(state="disabled")

    def _refresh_gutter(self):
        lines = int(self.code.index("end-1c").split(".")[0])
        self._fill_gutter(self.gutter, lines)
        self.after_idle(lambda: self._align_gutter_pitch(
            self.code, self.gutter, 1))
        # 折疊的 elide 在 gutter 同步，避免行號錯位
        for start, end in list(self._folded.items()):
            for widget in (self.code, self.gutter):
                widget.tag_configure("fold_%d" % start, elide=True)
                widget.tag_add("fold_%d" % start,
                               "%d.end" % start, "%d.end" % end)

    def _on_modified(self, _event=None):
        if self.code.edit_modified():
            self._focus_after_eof = False
            self._modified = True
            self.code.edit_modified(False)
            if getattr(self, "_syntax_ok", False):
                # 已修改，舊的通過訊息失效（重新檢查後才再顯示）
                self._syntax_ok = False
                if hasattr(self, "info_text") and \
                        self.info_text.get("1.0", "end-1c").strip() == \
                        "您的腳本已經順利通過語法檢查":
                    self._set_info_text("")
            self._refresh_tab_bar()
            self._refresh_gutter()
            self._schedule_highlight()
            self._schedule_normal()

    def _on_tab(self, _event):
        if self._completion_visible():
            return self._accept_completion()
        self.code.insert("insert", "    ")
        return "break"

    # ------------------------------------------------ Step3 斷點/書籤/折疊
    def _gutter_event_line(self, event):
        widget = event.widget
        index = widget.index("@%d,%d" % (event.x, event.y))
        row = int(index.split(".")[0])
        if widget is getattr(self, "normal_gutter", None):
            return self._physical_for_display(row)
        return row

    def _on_gutter_click(self, event):
        line = self._gutter_event_line(event)
        if event.widget is not getattr(self, "normal_gutter", None) \
                and event.x < 14 and (line in self._fold_starts()
                             or line in self._folded):
            self.toggle_fold(line)
        elif event.state & 0x0004:      # Ctrl+點擊：書籤
            self.toggle_bookmark(line)
        else:
            self.toggle_breakpoint(line)
        return "break"

    def _on_gutter_menu(self, event):
        line = self._gutter_event_line(event)
        menu = tk.Menu(self, tearoff=0)
        menu.add_command(
            label=("移除中斷點" if line in self.breakpoints else "設置中斷點")
            + "（第 %d 行）" % line,
            command=lambda: self.toggle_breakpoint(line))
        menu.add_command(
            label=("移除書籤" if line in self.bookmarks else "設定書籤")
            + "（Ctrl+F2）",
            command=lambda: self.toggle_bookmark(line))
        if line in self._fold_starts() or line in self._folded:
            menu.add_command(
                label="展開區塊" if line in self._folded else "折疊區塊",
                command=lambda: self.toggle_fold(line))
        menu.tk_popup(event.x_root, event.y_root)
        return "break"

    def toggle_breakpoint(self, line):
        if line in self.breakpoints:
            self.breakpoints.discard(line)
            self.status.configure(text="已移除第 %d 行中斷點" % line)
        else:
            self.breakpoints.add(line)
            self.status.configure(text="已設置第 %d 行中斷點" % line)
        if self.engine is not None:
            try:
                self.engine.breakpoints = set(self.breakpoints)
            except Exception:
                pass
        self._refresh_gutter()
        self._refresh_normal()
        return line in self.breakpoints

    def toggle_bookmark(self, line):
        if line in self.bookmarks:
            self.bookmarks.discard(line)
            self.status.configure(text="已移除第 %d 行書籤" % line)
        else:
            self.bookmarks.add(line)
            self.status.configure(text="已設定第 %d 行書籤（F2 跳下一個）" % line)
        self._refresh_gutter()
        self._refresh_normal()
        return line in self.bookmarks

    def _toggle_bookmark_event(self, _event=None):
        line = int(self.code.index("insert").split(".")[0])
        self.toggle_bookmark(line)
        return "break"

    def _goto_next_bookmark(self, _event=None):
        if not self.bookmarks:
            self.status.configure(text="尚無書籤（Ctrl+F2 設定）")
            return "break"
        current = int(self.code.index("insert").split(".")[0])
        later = [b for b in sorted(self.bookmarks) if b > current]
        target = later[0] if later else min(self.bookmarks)
        self._switch_view("raw")
        self.code.mark_set("insert", "%d.0" % target)
        self.code.see("%d.0" % target)
        self.code.focus_set()
        self.status.configure(text="書籤：第 %d 行" % target)
        return "break"

    def toggle_fold(self, line):
        if line in self._folded:
            end = self._folded.pop(line)
            for widget in (self.code, self.gutter):
                widget.tag_remove("fold_%d" % line, "1.0", "end")
            self.status.configure(text="已展開第 %d 行區塊" % line)
        else:
            end = self._fold_starts().get(line)
            if not end:
                return False
            self._folded[line] = end
            self.status.configure(
                text="已折疊第 %d–%d 行（點 ▸ 展開）" % (line, end))
        self._refresh_gutter()
        return line in self._folded

    # ------------------------------------------------ Step3 程式碼補全
    def _completion_candidates(self):
        """[(插入文字, 說明)]：命令庫＋qm_help＋關鍵字＋本檔識別字。"""
        if self._candidates_cache is None:
            seen = {}
            def add(name, desc=""):
                if name and name.lower() not in seen:
                    seen[name.lower()] = (name, desc)
            if qm_help is not None:
                try:
                    for name in qm_help.all_commands():
                        add(name, "")
                        if name.startswith("Plugin."):
                            add(name[len("Plugin."):], name)
                except Exception:
                    pass
            def walk(node):
                insert = (node.get("insert") or "").strip()
                if insert:
                    add(insert.split()[0].split("(")[0],
                        _display(node.get("desc", "")))
                for child in node.get("children") or []:
                    walk(child)
            for node in COMMAND_TREE:
                walk(node)
            for word in ("End If", "End Sub", "End Function", "End Select",
                         "Select Case", "ElseIf", "Exit For", "Exit Sub",
                         "Exit Function", "On Error Resume Next",
                         "VBSBegin", "VBSEnd", "UserVar", "DimEnv"):
                add(word, "關鍵字")
            for word in SYNTAX_KEYWORDS:
                add(word, "關鍵字")
            for word in _EXTRA_KEYWORDS.values():
                add(word, "關鍵字")
            self._candidates_cache = list(seen.values())
        items = list(self._candidates_cache)
        known = {name.lower() for name, _d in items}
        for match in re.finditer(
                r"(?im)^\s*(sub|function|event)\s+([^\s(]+)",
                self.get_code()):
            if match.group(2).lower() not in known:
                kind = {"sub": "本腳本副程式", "function": "本腳本函數",
                        "event": "本腳本事件"}[match.group(1).lower()]
                items.append((match.group(2), kind))
                known.add(match.group(2).lower())
        for match in re.finditer(
                r"(?im)^\s*(?:dim|global|dimenv|const|uservar)\s+"
                r"([A-Za-z_\u4e00-\u9fff][\w\u4e00-\u9fff]*)",
                self.get_code()):
            if match.group(1).lower() not in known:
                items.append((match.group(1), "本腳本變數"))
        return items

    def completion_matches(self, prefix):
        """依前綴產生補全清單 [(插入文字, 顯示文字)]（供 UI 與驗證）。"""
        prefix = (prefix or "").strip()
        if not prefix:
            return []
        low = prefix.lower()
        out = []
        for name, desc in self._completion_candidates():
            if name.lower().startswith(low) and name.lower() != low:
                label = name + ("　— " + desc if desc else "")
                out.append((name, label))
        out.sort(key=lambda item: (len(item[0]), item[0].lower()))
        return out[:60]

    def _current_word_prefix(self):
        line_start = self.code.index("insert linestart")
        before = self.code.get(line_start, "insert")
        if before.count('"') % 2 == 1 or "//" in before:
            return ""            # 字串/註釋內不補全
        # 中文副程式/函數名亦可聯想（原僅英文前綴，中文名打不出提示）
        match = re.search(r"[A-Za-z_\u4e00-\u9fff][\w.\u4e00-\u9fff]*$",
                          before)
        return match.group(0) if match else ""

    def _completion_visible(self):
        return bool(self._completion_win is not None
                    and self._completion_win.winfo_exists())

    def _show_completion(self, _event=None):
        prefix = self._current_word_prefix()
        matches = self.completion_matches(prefix)
        if not matches:
            self._hide_completion()
            return "break"
        self._completion_prefix = prefix
        self._completion_items = matches
        if not self._completion_visible():
            win = tk.Toplevel(self)
            win.overrideredirect(True)
            win.attributes("-topmost", True)
            self._completion_list = tk.Listbox(
                win, font=CODE_FONT, height=min(10, len(matches)),
                activestyle="dotbox", exportselection=False)
            self._completion_list.pack(fill="both", expand=True)
            self._completion_list.bind(
                "<Double-Button-1>",
                lambda _e: self._accept_completion())
            self._completion_win = win
        box = self._completion_list
        box.delete(0, "end")
        for _name, label in matches:
            box.insert("end", label)
        box.configure(height=min(10, len(matches)),
                      width=max(28, max(len(l) for _n, l in matches) + 2))
        box.selection_clear(0, "end")
        box.selection_set(0)
        box.activate(0)
        bbox = self.code.bbox("insert")
        if bbox:
            x = self.code.winfo_rootx() + bbox[0]
            y = self.code.winfo_rooty() + bbox[1] + bbox[3] + 2
        else:
            x, y = self.winfo_rootx() + 200, self.winfo_rooty() + 200
        self._completion_win.geometry("+%d+%d" % (x, y))
        self._completion_win.deiconify()
        self._completion_win.lift()
        return "break"

    def _hide_completion(self):
        if self._completion_visible():
            self._completion_win.destroy()
        self._completion_win = None
        self._completion_items = []

    def _completion_hide_event(self, _event=None):
        if self._completion_visible():
            self._hide_completion()
            return "break"
        return None

    def _completion_nav(self, event):
        if not self._completion_visible():
            return None
        box = self._completion_list
        current = box.curselection()
        index = current[0] if current else 0
        index += 1 if event.keysym == "Down" else -1
        index = max(0, min(box.size() - 1, index))
        box.selection_clear(0, "end")
        box.selection_set(index)
        box.activate(index)
        box.see(index)
        return "break"

    def _completion_accept_event(self, _event=None):
        if self._completion_visible():
            return self._accept_completion()
        return None

    def _accept_completion(self):
        if not self._completion_visible() or not self._completion_items:
            return "break"
        current = self._completion_list.curselection()
        index = current[0] if current else 0
        name = self._completion_items[index][0]
        prefix = self._completion_prefix
        if prefix:
            self.code.delete("insert-%dc" % len(prefix), "insert")
        self.code.insert("insert", name)
        self._hide_completion()
        self.code.focus_set()
        self._modified = True
        self._refresh_gutter()
        self._schedule_highlight()
        self._schedule_normal()
        return "break"

    def _on_code_key_release(self, event):
        self._on_cursor_move(event)
        if not self.editor_settings.get("autocomplete", True):
            # DIALOG 238「打開自動補全」未勾選：不自動提示
            self._hide_completion()
            return
        if event.keysym in ("Up", "Down", "Return", "Tab", "Escape",
                            "Left", "Right", "Home", "End",
                            "Prior", "Next"):
            if event.keysym in ("Left", "Right", "Home", "End"):
                self._hide_completion()
            return
        prefix = self._current_word_prefix()
        if len(prefix) >= 2 and (event.char.isalnum()
                                 or event.char in "_."):
            self._show_completion()
        elif self._completion_visible():
            if len(prefix) >= 1:
                self._show_completion()
            else:
                self._hide_completion()

    def _on_cursor_move(self, _event=None):
        self.code.tag_remove("current_line", "1.0", "end")
        line = int(self.code.index("insert").split(".")[0])
        self.code.tag_add("current_line", "%d.0" % line, "%d.end" % line)
        self.status.configure(text="第 %d 行" % line)
        self._show_help_for_line(line)
        self._schedule_same_word()

    # ------------------------------------------------ 清單37B 同字高亮
    def _schedule_same_word(self):
        if getattr(self, "_same_word_job", None):
            try:
                self.after_cancel(self._same_word_job)
            except Exception:
                pass
        self._same_word_job = self.after(120, self._update_same_word)

    def _update_same_word(self):
        """選取詞（原始檔案視圖）全文件同字高亮；無選取/多行選取清除。

        識別字全詞、大小寫不敏感；上限 500 處。回傳高亮處數。"""
        self._same_word_job = None
        code_widget = getattr(self, "code", None)
        if code_widget is None:
            return 0
        try:
            selected = code_widget.get("sel.first", "sel.last")
        except tk.TclError:
            selected = ""
        word = selected.strip() if selected == selected.strip() else ""
        self._same_word = word
        code_widget.tag_remove("same_word", "1.0", "end")
        if not word or "\n" in word:
            return 0
        spans = same_word_spans(self.get_code(), word)
        for start, end in spans:
            code_widget.tag_add("same_word", "1.0+%dc" % start,
                                "1.0+%dc" % end)
        if spans:
            code_widget.tag_raise("same_word")
            try:
                code_widget.tag_raise("sel")
            except tk.TclError:
                pass
        return len(spans)

    def _schedule_highlight(self):
        if self._highlight_job:
            self.after_cancel(self._highlight_job)
        self._highlight_job = self.after(300, self._highlight)

    def _highlight(self):
        self._highlight_job = None
        for tag in ("keyword", "string", "comment", "number", "hyperlink"):
            self.code.tag_remove(tag, "1.0", "end")
        code = self.get_code()
        # Step14K D21：highlight_spans 認 /* */ 多行註釋、"" 跳脫、
        # // 與 ' 行註釋、超連結六前綴（syntax.xml BLOCKS/HYPERLINKS）
        spans = highlight_spans(
            code, list(SYNTAX_KEYWORDS) + list(_EXTRA_KEYWORDS.values())
        ) if highlight_spans else []
        blocked = []
        for start, end, kind in spans:
            self.code.tag_add(kind, "1.0+%dc" % start, "1.0+%dc" % end)
            if kind in ("string", "comment"):
                blocked.append((start, end))
        for match in re.finditer(r"\b\d+(\.\d+)?\b", code):
            if any(match.start() < e and match.end() > b
                   for b, e in blocked):
                continue
            self.code.tag_add("number", "1.0+%dc" % match.start(),
                              "1.0+%dc" % match.end())
        self._apply_annotations()

    # ------------------------------------------------------------ 右：屬性樹/說明
    def _build_right(self, parent):
        # 清單22 右欄左 icon 條＝外部工具列（證據 EVIDENCE.md）：
        # 工具圖示依 [ExternalProgramToolbar] 序、分隔線、板手+
        # 添加工具、板手×刪除工具（STRING 62089/62090、BITMAP 270）
        strip = tk.Frame(parent, bg="#f0f0f0", width=43)  # editor_mouse PIL x1619-1662 w43
        strip.pack(side="left", fill="y")
        strip.pack_propagate(False)
        self._props_strip = strip
        main = ttk.Frame(parent)
        main.pack(side="left", fill="both", expand=True)
        head = tk.Frame(main, bg="#e7e7e7", height=26)
        head.pack(fill="x")
        head.pack_propagate(False)
        tk.Label(head, text="腳本屬性", font=FONT, bg="#e7e7e7").pack(
            side="left", padx=8)
        _pin = tk.Label(head, text="📌", font=FONT_SMALL, bg="#e9e9e9",
                        cursor="hand2")
        _pin.pack(side="right", padx=8)
        _pin.bind("<Button-1>", lambda _e: self._toggle_pin("right"))
        _Tooltip(_pin, "收合/展開屬性欄")
        self._right_pin = _pin
        notebook = ttk.Notebook(main)
        notebook.pack(fill="both", expand=True)
        self._props_notebook = notebook
        props_tab = ttk.Frame(notebook)
        notebook.add(props_tab, text="腳本屬性")
        style = ttk.Style(self)
        style.configure("Props.Treeview", rowheight=24, indent=16, font=FONT)  # 屬性列高24/字高約14
        self.props_tree = ttk.Treeview(props_tab, columns=("value",),
                                       show="tree", selectmode="browse",
                                       style="Props.Treeview")
        self.props_tree.column("#0", width=118, stretch=False)  # video6 標籤欄約118
        self.props_tree.column("value", width=130, stretch=True)
        props_scroll = self._thin_scrollbar(props_tab,
                                            command=self.props_tree.yview)
        self.props_tree.configure(yscrollcommand=props_scroll.set)
        # video6 屬性樹下方灰色空白框（高約64，先 pack bottom 才不被擠）
        tk.Frame(props_tab, bg="#e3e3e3", height=64, relief="sunken",
                 borderwidth=1).pack(side="bottom", fill="x",
                                     padx=4, pady=(0, 4))
        # Step16：捲軸先 pack（expand 樹先佔滿會擠掉捲軸）
        props_scroll.pack(side="right", fill="y", padx=(0, 4), pady=4)
        self.props_tree.pack(side="left", fill="both", expand=True,
                             padx=(4, 0), pady=4)
        self._props_scroll = props_scroll
        self._ext_tool_strip = strip
        self._rebuild_ext_tools()
        self._bind_wheel(self.props_tree,
                         lambda u: self.props_tree.yview_scroll(u, "units"))
        self.props_tree.bind("<Double-1>", self._edit_prop)
        self.props_tree.tag_configure("group", background="#e8e8e8",  # video6 組列灰底
                                      font=FONT_BOLD)
        comment_tab = ttk.Frame(notebook)
        notebook.add(comment_tab, text="腳本說明")
        self.comment_text = tk.Text(comment_tab, font=FONT, bg="white", width=28,  # Step14I 預設80字寬撐大右欄617px,原圖右欄295
                                    wrap="word", relief="sunken", borderwidth=1)
        comment_scroll = self._thin_scrollbar(comment_tab,
                                              command=self.comment_text.yview)
        self.comment_text.configure(yscrollcommand=comment_scroll.set)
        comment_scroll.pack(side="right", fill="y", padx=(0, 4), pady=4)
        self.comment_text.pack(side="left", fill="both", expand=True,
                               padx=(4, 0), pady=4)
        self._comment_scroll = comment_scroll
        self.comment_text.bind("<<Modified>>", self._comment_modified)

    def _refresh_props_feedback(self):
        self._refresh_props_tree()
        self.status.configure(text="腳本屬性已刷新")

    def _clear_prop_selection(self):
        had = bool(self.props_tree.selection())
        self.props_tree.selection_remove(self.props_tree.selection())
        self.status.configure(
            text="已清除屬性選取" if had else "目前沒有選取的屬性")

    # ------------------------------------------------ 清單22 外部工具列
    def _ext_tools(self):
        windir = os.environ.get("WINDIR") or os.environ.get("SystemRoot", "")
        data = load_qmacro_ini(CONFIG_PATH) \
            if load_qmacro_ini and os.path.isfile(CONFIG_PATH) else {}
        return ext_tools_from_data(
            data, exe_dir=_app_base_dir(), windows_dir=windir,
            system_dir=os.path.join(windir, "System32") if windir else "")

    def _save_ext_tools(self, tools):
        if save_qmacro_ini is None:
            return
        data = load_qmacro_ini(CONFIG_PATH) \
            if load_qmacro_ini and os.path.isfile(CONFIG_PATH) else {}
        for sec in list(data):
            if str(sec).lower() == QMACRO_CUSTOM_TOOLS_SECTION.lower():
                del data[sec]
        for sec in list(data):
            if str(sec).lower() == "externalprogramtoolbar":
                del data[sec]
        if tools:   # 清單25：空白不紀錄，刪光即移除區段
            data["ExternalProgramToolbar"] = {}
            for index, (name, path) in enumerate(tools):
                data["ExternalProgramToolbar"]["Name%d" % index] = name
                data["ExternalProgramToolbar"]["Path%d" % index] = path
        save_qmacro_ini(CONFIG_PATH, data, include_defaults=False)

    def _rebuild_ext_tools(self):
        strip = getattr(self, "_ext_tool_strip", None)
        if strip is None:
            return
        for child in strip.winfo_children():
            child.destroy()
        self._ext_tool_buttons = []
        tools = self._ext_tools()
        for name, path in tools:
            btn = tk.Button(
                strip, relief="flat", bg="#f0f0f0",
                activebackground="#cce8ff", borderwidth=0,
                highlightthickness=0, width=32, height=32,
                command=lambda n=name, p=path: self._open_ext_tool(n, p))
            img = _win_exe_icon(path, master=self)
            if img is not None:
                self._icon_refs.append(img)
                btn.configure(image=img)
            else:
                # 清單25：不留空白可點槽，改文字標籤明確呈現
                btn.configure(text=ext_tool_fallback_label(name),
                              font=FONT_SMALL, fg="#333333")
            btn.pack(pady=2)
            _Tooltip(btn, name)
            self._ext_tool_buttons.append(btn)
        if tools:   # 清單25：空白時只有添加/刪除兩鈕，無分隔線
            tk.Frame(strip, bg="#c9c9c9", height=1).pack(
                fill="x", padx=4, pady=6)
        for icon, tip, func in (
                ("ext_tool_add", EXT_TOOL_ADD_TIP, self._add_ext_tool),
                ("ext_tool_remove", EXT_TOOL_REMOVE_TIP,
                 self._remove_ext_tool_menu)):
            btn = tk.Button(strip, relief="flat", bg="#f0f0f0",
                            activebackground="#cce8ff", command=func,
                            borderwidth=0, highlightthickness=0,
                            width=32, height=28)
            img = _small_icon(icon, master=self)
            if img is not None:
                self._icon_refs.append(img)
                btn.configure(image=img)
            else:
                btn.configure(text=tip[:1], font=FONT_SMALL)
            btn.pack(pady=3)
            _Tooltip(btn, tip)
            self._ext_tool_buttons.append(btn)

    def _open_ext_tool(self, name, path):
        path = str(path or "").strip()
        if "tortoisemerge" in os.path.basename(path).lower():
            # 影片：點腳本對比先開 QMScript *.Q 對話框（STRING 62136）
            script_dir = os.path.join(_app_base_dir(), "QMScript")
            chosen = _win_open_dialog(
                name, EXT_TOOL_Q_FILTER, "*.Q",
                initial_dir=script_dir if os.path.isdir(script_dir) else "")
            if chosen is None:
                chosen = filedialog.askopenfilename(
                    title=name,
                    filetypes=[(EXT_TOOL_Q_FILTER, "*.Q")],
                    initialdir=script_dir if os.path.isdir(script_dir)
                    else None, parent=self)
            if not chosen:
                return
            if not os.path.isfile(path):
                self.status.configure(
                    text="TortoiseMerge 不存在：%s" % path)
                return
            current = getattr(self.qscript, "path", "") or ""
            args = [path] + ([current] if current
                             and os.path.isfile(current) else []) + [chosen]
            try:
                subprocess.Popen(args)
            except Exception:
                self.status.configure(
                    text="無法開啟工具「%s」：路徑不存在或啟動失敗"
                         "（%s）。" % (name, path))
            return
        if not path:
            self.status.configure(text="工具路徑是空的，無法開啟。")
            return
        if "$" in path and sys.platform != "win32":
            self.status.configure(
                text="「%s」是 Windows 系統工具，目前環境無法開啟。" % name)
            return
        try:
            subprocess.Popen([resolve_ext_tool_launch(path)])
            self.status.configure(text="已開啟工具：%s" % name)
        except Exception:
            # 清單25：不跳原始 WinError 錯誤對話框，狀態列提示即可
            self.status.configure(
                text="無法開啟工具「%s」：路徑不存在或系統別名解析失敗"
                     "（%s），可刪除後重新添加。" % (name, path))

    def _add_ext_tool(self):
        # 影片：點板手+直接開 EXE Files (*.exe) 對話框
        path = _win_open_dialog(EXT_TOOL_ADD_TIP, EXT_TOOL_EXE_FILTER,
                                "*.exe")
        if path is None:
            path = filedialog.askopenfilename(
                title=EXT_TOOL_ADD_TIP,
                filetypes=[(EXT_TOOL_EXE_FILTER, "*.exe")], parent=self)
        if not path:
            return
        tools = self._ext_tools()
        name = ext_tool_name_from_path(path)   # 含副檔名，影片實測
        if any(t[0] == name for t in tools):
            messagebox.showwarning(
                EXT_TOOL_ADD_TIP, "已有同名工具「%s」。" % name,
                parent=self)
            return
        tools.append((name, path))
        self._save_ext_tools(tools)
        self._rebuild_ext_tools()
        self.status.configure(text="已添加工具：%s" % name)

    def _remove_ext_tool_menu(self):
        # 影片：點板手×彈出工具名選單，點選即移除
        tools = self._ext_tools()
        if not tools:
            return
        menu = tk.Menu(self, tearoff=0)
        for index, (name, _path) in enumerate(tools):
            menu.add_command(
                label=name,
                command=lambda i=index: self._remove_ext_tool(i))
        btn = self._ext_tool_buttons[-1]
        menu.tk_popup(btn.winfo_rootx() + btn.winfo_width(),
                      btn.winfo_rooty())

    def _remove_ext_tool(self, index):
        tools = self._ext_tools()
        if not 0 <= index < len(tools):
            return
        removed = tools.pop(index)
        self._save_ext_tools(tools)
        self._rebuild_ext_tools()
        self.status.configure(text="已刪除工具：%s" % removed[0])

    def _comment_modified(self, _event=None):
        if self.comment_text.edit_modified():
            self.comment_text.edit_modified(False)
            self._modified = True

    def _prop_rows(self):
        general, repeat = self._general(), self._repeat()
        # video2 新建分頁檔案名空白（未保存不顯示佔位字）
        filename = os.path.basename(getattr(self.qscript, "path", "") or "")
        try:
            rtype = int(repeat.get("Type", 0))
        except (TypeError, ValueError):
            rtype = 0
        if rtype == 1:
            repeat_text = "循環到按中止鍵為止"
        elif rtype == 2:      # DIALOG 136 循環一段時間（Number=秒，推定）
            repeat_text = "循環一段時間（%s秒）" % repeat.get("Number", 1)
        else:
            repeat_text = "循環%s次" % repeat.get("Number", 1)
        yes_no = lambda v: "是" if str(v) not in ("0", "False") else "否"
        return [
            ("基本", [("desc", "描述", str(general.get("Description", "") or "")),
                      ("filename", "檔案名", filename)]),
            ("熱鍵", [("begin", "啟動熱鍵",
                       hotkey_display(self._gi("BeginHotkey", 121),
                                      self._gi("BeginHotkeyMod"))),
                      ("pause", "暫停/繼續熱鍵",
                       # 原圖未設定時空白（非「無」）
                       hotkey_display(self._gi("PauseHotkey"),
                                      self._gi("PauseHotkeyMod"))
                       if self._gi("PauseHotkey") else ""),
                      ("stop", "中止熱鍵",
                       hotkey_display(self._gi("StopHotkey", 123),
                                      self._gi("StopHotkeyMod"))),
                      ("stopall", "全部中止熱鍵",
                       hotkey_display(
                           self._gi("StopAllHotkey",
                                    self._gi("StopHotkey", 123)),
                           self._gi("StopAllHotkeyMod")))]),
            ("運行", [("enable", "有效",
                       yes_no(general.get("Enable", 1))),
                      ("repeat", "腳本循環", repeat_text),
                      ("runonce", "禁止重複運行", yes_no(general.get("RunOnce", 1))),
                      ("autorun", "自動運行", yes_no(general.get("AutoRun", 0)))]),
            ("其他", [("setupui", "設置界面",
                       "已設置界面" if has_design(self.qscript)
                       else "OCX界面" if str(
                           (getattr(self.qscript, "setupui", {})
                            or {}).get("Type")) == "0"
                       else "沒有設置界面")]),
        ]

    def _refresh_props_tree(self):
        if not hasattr(self, "props_tree"):
            return
        _sel = self.props_tree.selection()
        self.props_tree.delete(*self.props_tree.get_children())
        # video6 組列無 icon：⊟+粗體組名、灰底 #e8e8e8（舊版自加 icon）
        for group, rows in self._prop_rows():
            parent = self.props_tree.insert("", "end", text=group,
                                            open=True, tags=("group",))
            for key, label, value in rows:
                self.props_tree.insert(parent, "end", iid=key, text=label,
                                       values=(value,))
        if _sel and self.props_tree.exists(_sel[0]):
            self.props_tree.selection_set(_sel[0])

    def _edit_prop(self, _event=None):
        sel = self.props_tree.selection()
        if not sel:
            self.status.configure(text="請先在腳本屬性選取一項")
            return
        key = sel[0]
        # 清單14D：雙擊分組列（基本/熱鍵/運行/其他）原靜默，
        # 改為展開/收合該組（樹狀控件慣例，推定）
        if self.props_tree.get_children(key):
            self.props_tree.item(
                key, open=not self.props_tree.item(key, "open"))
            return
        general, repeat = self._general(), self._repeat()
        if key == "filename":
            self.status.configure(text="檔案名不可在此修改，請用「保存」另存。")
            return
        if key == "setupui":
            self._setupui_menu()   # MENU 447
            return
        if key == "desc":
            value = simpledialog.askstring(
                "腳本描述", "描述：", parent=self,
                initialvalue=str(general.get("Description", "") or ""))
            if value is not None:
                self.prop_desc.set(value)
                self._apply_props()
            return
        if key in ("begin", "pause", "stop", "stopall"):
            self._edit_hotkey_prop(key)
            return
        if key == "repeat":
            self._edit_repeat_prop()
            return
        if key in ("runonce", "autorun", "enable"):
            var = {"runonce": self.prop_runonce,
                   "autorun": self.prop_autorun,
                   "enable": self.prop_enable}[key]
            var.set(not var.get())
            self._apply_props()

    def _setupui_menu(self):
        # MENU 447 三模式：使用按鍵精靈製作界面/選擇OCX界面.../沒有設置界面
        menu = tk.Menu(self, tearoff=0, font=FONT)
        menu.add_command(label="使用按鍵精靈製作界面",
                         command=self._use_designer_ui)
        menu.add_command(label="選擇OCX界面...",
                         command=self._choose_ocx_ui)
        menu.add_command(label="沒有設置界面",
                         command=self._clear_setup_ui)
        menu.tk_popup(self.winfo_pointerx(), self.winfo_pointery())
        return menu

    def _use_designer_ui(self):
        # STRING 62305 原文確認後才切到設計界面
        if messagebox.askokcancel(
                "設置界面",
                "點擊確定將直接設置界面，是否繼續？ \n"
                "或者您可以通過腳本屬性->其他->設置界面來進行設置。",
                parent=self):
            self._switch_left("ui")

    def _clear_setup_ui(self):
        """MENU 447「沒有設置界面」：清 QUI、Type=2（Step14 接線，
        舊版只改狀態列文字，設計仍在）。"""
        setupui = getattr(self.qscript, "setupui", None)
        if not isinstance(setupui, dict):
            setupui = self.qscript.setupui = {}
        setupui["Type"] = "2"
        setupui["QUI"] = ""
        extra = getattr(self.qscript, "extra_sections", None)
        if isinstance(extra, dict):
            extra.pop("UIPackage", None)  # 清單33：避免舊設計殘留被讀回
        if self.designer is not None:
            self.designer.qscript = self.qscript
            self.designer.reload()
        self._modified = True
        self._refresh_props_tree()
        self.status.configure(text="沒有設置界面")

    def _choose_ocx_ui(self):
        """MENU 447「選擇OCX界面...」：存 SetupOCXFile、Type=0。
        本復刻版不載入 OCX 執行（與原版界面不互通，明說降級）。"""
        path = filedialog.askopenfilename(
            # STRING 62302 標題 + 62085 篩選原文
            title="請選擇.OCX文件！",
            filetypes=[("ActiveX控件(*.ocx)", "*.ocx"),
                       ("所有檔(*.*)", "*.*")],
            parent=self)
        if not path:
            return
        setupui = getattr(self.qscript, "setupui", None)
        if not isinstance(setupui, dict):
            setupui = self.qscript.setupui = {}
        setupui["Type"] = "0"
        setupui["QUI"] = ""
        extra = getattr(self.qscript, "extra_sections", None)
        if isinstance(extra, dict):
            extra["Relative"] = "SetupOCXFile=%s" % os.path.basename(path)
        if self.designer is not None:
            self.designer.qscript = self.qscript
            self.designer.reload()
        self._modified = True
        self._refresh_props_tree()
        self.status.configure(
            text="已選擇OCX界面：%s（本復刻版不載入 OCX 執行）"
            % os.path.basename(path))

    def _edit_hotkey_prop(self, key):
        fields = {"begin": ("BeginHotkey", "BeginHotkeyMod", "啟動熱鍵", 121),
                  "pause": ("PauseHotkey", "PauseHotkeyMod", "暫停/繼續熱鍵", 0),
                  "stop": ("StopHotkey", "StopHotkeyMod", "中止熱鍵", 123),
                  "stopall": ("StopAllHotkey", "StopAllHotkeyMod",
                              "全部中止熱鍵",
                              self._gi("StopHotkey", 123))}[key]
        win = tk.Toplevel(self)
        win.title(fields[2])
        win.configure(bg=COLOR_BG)
        win.transient(self)
        ttk.Label(win, text="點按鈕後按熱鍵（Esc 可設定，✕ 清除）：",
                  font=FONT).pack(padx=12, pady=(12, 6))
        # 預設值同屬性樹顯示（舊版缺鍵時擷取框顯示「無」，與樹 F10/F12 不一致）
        capture = HotkeyCapture(win, self._gi(fields[0], fields[3]),
                                self._gi(fields[1]))
        capture.pack(padx=12, pady=4)

        def ok():
            vk, mod = capture.get()
            self._hotkey_widgets[key].set(vk, mod)
            self._apply_props()
            win.destroy()

        bar = ttk.Frame(win)
        bar.pack(pady=10)
        ok_btn = ttk.Button(bar, text="確定", width=10, command=ok)
        ok_btn.pack(side="left", padx=4)
        cancel_btn = ttk.Button(bar, text="取消", width=10,
                                command=win.destroy)
        cancel_btn.pack(side="left", padx=4)
        center_window(win, self)
        _dialog_keys(win, [capture, ok_btn, cancel_btn], focus=ok_btn,
                     on_escape=win.destroy, on_return=ok)
        win.grab_set()
        return win

    def _edit_repeat_prop(self):
        win = tk.Toplevel(self)
        win.title("循環執行")  # DIALOG 136 標題（舊版「腳本循環」）
        win.configure(bg=COLOR_BG)
        win.transient(self)
        mode = ttk.Combobox(
            win, values=["循環", "循環到按中止鍵為止", "循環一段時間"],
            state="readonly", font=FONT, width=18)
        mode.current(self.prop_repeat_type.current())
        mode.pack(padx=12, pady=(12, 6))
        row = ttk.Frame(win)
        row.pack(padx=12, pady=4)
        ttk.Label(row, text="循環次數/秒數：", font=FONT).pack(side="left")
        num = tk.StringVar(value=self.prop_repeat_num.get())
        spin = ttk.Spinbox(row, from_=1, to=999999, textvariable=num,
                           width=10, font=FONT)
        spin.pack(side="left")

        def _toggle(_e=None):
            if mode.current() == 1:      # Type=1 次數無意義，不顯示垃圾值
                num.set("")
                spin.configure(state="disabled")
            else:
                spin.configure(state="normal")
                if not num.get().strip().isdigit():
                    num.set("1")
        mode.bind("<<ComboboxSelected>>", _toggle)
        _toggle()

        def ok():
            self.prop_repeat_type.current(mode.current())
            self.prop_repeat_num.set(num.get())
            self._on_repeat_type()
            win.destroy()

        bar = ttk.Frame(win)
        bar.pack(pady=10)
        ok_btn = ttk.Button(bar, text="確定", width=10, command=ok)
        ok_btn.pack(side="left", padx=4)
        cancel_btn = ttk.Button(bar, text="取消", width=10,
                                command=win.destroy)
        cancel_btn.pack(side="left", padx=4)
        center_window(win, self)
        _dialog_keys(win, [mode, spin, ok_btn, cancel_btn], focus=mode,
                     on_escape=win.destroy, on_return=ok)
        win.grab_set()
        return win

    # ------------------------------------------------------------ 底部幫助/調試輸出
    def _build_bottom(self):
        holder = getattr(self, "_bottom_holder", self)
        # video6 底部：標題列（眼睛 icon+目前分頁名+右上紅×）高約28
        # 淺灰漸層平色 #e7e7e7；內容白底；分頁 幫助|腳本資訊 在最下
        # （tabposition sw）；調試資訊/變數查看平時不顯示，調試時才加。
        head = tk.Frame(holder, bg="#e7e7e7", height=28)
        head.pack(fill="x")
        head.pack_propagate(False)
        self._bottom_head = head
        eye = _small_icon("side_smartfix", master=self)
        if eye is not None:
            self._icon_refs.append(eye)
            tk.Label(head, image=eye, bg="#e7e7e7").pack(side="left",
                                                         padx=(6, 2))
        self._bottom_title = tk.Label(head, text="腳本資訊", font=FONT,
                                      bg="#e7e7e7")
        self._bottom_title.pack(side="left", padx=4)
        self._pin_reopen_bar = tk.Frame(head, bg="#e7e7e7")
        self._pin_reopen_bar.pack(side="left", padx=4)
        close = tk.Label(head, text="×", font=FONT_BOLD, bg="#c00000",
                         fg="white", cursor="hand2", width=2)
        close.pack(side="right", padx=4, pady=3)
        close.bind("<Button-1>", lambda _e: self._close_bottom())
        # 清單14D：狀態訊息可見處（底部標題列右側，紅×左邊）
        self._status_label = tk.Label(
            head, text="就緒", font=FONT_SMALL, bg="#e7e7e7",
            fg="#555555", anchor="e")
        self._status_label.pack(side="right", padx=(8, 4))
        if isinstance(getattr(self, "status", None), _StatusProxy):
            self.status.attach(self._status_label)
        _Tooltip(close, "關閉底部面板")
        self._bottom_close = close
        # 調試控制列平時隱藏（video6 無此列），調試開始才顯示
        dbg = tk.Frame(holder, bg="#e9e9e9")
        self._debug_bar = dbg
        tk.Label(dbg, text="調試資訊", font=FONT_SMALL, bg="#e9e9e9").pack(
            side="left", padx=6)
        self._btn_continue = self._icon_button(
            dbg, "run", "繼續", self.debug_continue, state="disabled")
        self._btn_continue.pack(side="left", padx=2)
        # 清單35D：DIALOG 182 暫停[Pause] id1121（原調試列有此鈕，
        # 現版原缺）；接引擎 pause/resume。
        self._btn_pause = self._icon_button(
            dbg, "pause", "暫停[Pause]", self.debug_pause_toggle)
        self._btn_pause.pack(side="left", padx=2)
        _labels = getattr(self, "_debug_hotkey_labels", {})
        self._btn_step = self._icon_button(
            dbg, "down", "單步[%s]" % _labels.get("step_in", "ScrollLock"),
            self.debug_step, state="disabled")
        self._btn_step.pack(side="left", padx=2)
        self._btn_step_over = self._icon_button(
            dbg, "down",
            "步過[%s]" % _labels.get("step_over", "Shift+ScrollLock"),
            self.debug_step_over, state="disabled")
        self._btn_step_over.pack(side="left", padx=2)
        self._icon_button(dbg, "stop", "中止[F12]", self.stop_run).pack(
            side="left", padx=2)
        self._icon_button(dbg, "question", "語法檢查",
                          self.syntax_check).pack(side="right", padx=2)
        # clam tabposition=sw 無效，改 _BottomNotebook 堆疊+自繪底部標籤
        notebook = _BottomNotebook(holder, height=150)
        notebook.pack(fill="x", padx=0, pady=(0, 0))
        # Step15B：底部高隨視窗高伸展（120~260），最大化不留死空白
        def _bottom_height(event):
            if event.widget is self:
                notebook.configure(height=max(
                    120, min(260, int(event.height * 0.19))))
        self.bind("<Configure>", _bottom_height, add="+")
        self._bottom_tabbar = tk.Frame(holder, bg="#e7e7e7", height=26)
        self._bottom_tabbar.pack(fill="x")
        self._bottom_tabbar.pack_propagate(False)
        self._bottom_tab_buttons = {}
        self._help_dismissed = str(
            _config_get("editor_help_dismissed", "0")) in ("1", "True", "true")
        help_tab = ttk.Frame(notebook)
        self._help_tab = help_tab
        notebook.add(help_tab, text="幫助")
        # 紅字連結先 pack bottom，確保在小技巧文字下方可見
        self._help_dismiss_label = tk.Label(
            help_tab, text="[我知道了，以後不必提示]", font=FONT,
            fg="#ff0000", cursor="hand2", anchor="w", bg="white")
        self._help_dismiss_label.pack(side="bottom", anchor="w",
                                      padx=14, pady=(2, 8))  # align help text left
        self._help_dismiss_label.bind(
            "<Button-1>", lambda _e: self.dismiss_help())
        self.help_text = tk.Text(help_tab, height=5, font=FONT, bg="white",
                                 fg="#000000", padx=14, pady=8, spacing1=2,
                                 wrap="word", relief="flat", borderwidth=0,
                                 state="disabled")
        _scroll = self._thin_scrollbar(help_tab, command=self.help_text.yview)
        self.help_text.configure(yscrollcommand=_scroll.set)
        _scroll.pack(side="right", fill="y")  # Step16 捲軸先 pack
        self.help_text.pack(side="left", fill="both", expand=True)
        self._help_scroll = _scroll
        info_tab = ttk.Frame(notebook)
        self._info_tab = info_tab
        notebook.add(info_tab, text="腳本資訊")
        self.info_text = tk.Text(info_tab, height=6, font=FONT, bg="white",
                                 padx=14, pady=10, wrap="word",
                                 relief="flat", borderwidth=0,
                                 state="disabled")
        _scroll = self._thin_scrollbar(info_tab, command=self.info_text.yview)
        self.info_text.configure(yscrollcommand=_scroll.set)
        _scroll.pack(side="right", fill="y")  # Step16 捲軸先 pack
        self.info_text.pack(side="left", fill="both", expand=True)
        self._info_scroll = _scroll
        out_tab = ttk.Frame(notebook)
        self._out_tab = out_tab
        self.output = tk.Text(out_tab, height=6, font=CODE_FONT, bg="white",
                              relief="flat", borderwidth=0, state="disabled")
        _scroll = self._thin_scrollbar(out_tab, command=self.output.yview)
        self.output.configure(yscrollcommand=_scroll.set)
        _scroll.pack(side="right", fill="y")  # Step16 捲軸先 pack
        self.output.pack(side="left", fill="both", expand=True)
        self._output_scroll = _scroll
        var_tab = ttk.Frame(notebook)
        self._var_tab = var_tab
        self.var_tree = ttk.Treeview(var_tab, columns=("value",),
                                     show="tree headings", selectmode="browse")
        self.var_tree.heading("#0", text="變數名")
        self.var_tree.heading("value", text="變數取值")
        self.var_tree.column("#0", width=220, stretch=False)
        self.var_tree.column("value", width=520, stretch=True)  # Step15B
        var_scroll = self._thin_scrollbar(var_tab, orient="vertical",
                                   command=self.var_tree.yview)
        var_xscroll = self._thin_scrollbar(var_tab, orient="horizontal",
                                           command=self.var_tree.xview)
        self.var_tree.configure(yscrollcommand=var_scroll.set,
                                xscrollcommand=var_xscroll.set)
        var_xscroll.pack(side="bottom", fill="x")  # Step16 捲軸先 pack
        var_scroll.pack(side="right", fill="y")
        self.var_tree.pack(side="left", fill="both", expand=True)
        self._var_scroll = var_scroll
        self._var_xscroll = var_xscroll
        self._bottom_notebook = notebook
        self._debug_tabs_added = False
        self._bottom_collapsed = False
        # 收合後重開列（平時隱藏）
        reopen = tk.Frame(holder, bg="#e7e7e7", height=24)
        self._bottom_reopen = reopen
        lb = tk.Label(reopen, text="幫助 | 腳本資訊", font=FONT_SMALL,
                      bg="#e7e7e7", cursor="hand2")
        lb.pack(side="left", padx=8)
        lb.bind("<Button-1>", lambda _e: self._open_bottom())
        notebook.bind("<<NotebookTabChanged>>", self._sync_bottom_title)
        self._show_view_help(getattr(self, "_view_mode", "normal"))
        if self._help_dismissed:
            self._hide_help_tab()
        self._sync_bottom_title()

    def _sync_bottom_title(self, _event=None):
        try:
            text = self._bottom_notebook.tab(
                self._bottom_notebook.select(), "text")
            self._bottom_title.configure(text=text)
        except Exception:
            pass
        self._refresh_bottom_tabbar()

    def _refresh_bottom_tabbar(self):
        bar = getattr(self, "_bottom_tabbar", None)
        nb = getattr(self, "_bottom_notebook", None)
        if bar is None or nb is None:
            return
        for w in bar.winfo_children():
            w.destroy()
        self._bottom_tab_buttons = {}
        try:
            current = nb.select()
        except Exception:
            current = None
        for tab in nb.tabs():
            text = nb.tab(tab, "text")
            active = str(tab) == str(current)
            btn = tk.Label(bar, text=text, font=FONT_SMALL, cursor="hand2",
                           bg="white" if active else "#e7e7e7",
                           relief="ridge", borderwidth=1, padx=12, pady=3)
            btn.pack(side="left", padx=(2, 0), pady=1)
            btn.bind("<Button-1>",
                     lambda _e, t=tab: self._select_bottom(t))
            self._bottom_tab_buttons[text] = btn

    def _ensure_debug_tabs(self):
        if not getattr(self, "_debug_tabs_added", False):
            self._bottom_notebook.add(self._out_tab, text="調試資訊")
            self._bottom_notebook.add(self._var_tab, text="變數查看")
            self._debug_tabs_added = True
        self._open_bottom()
        if not self._debug_bar.winfo_ismapped():
            self._debug_bar.pack(fill="x", before=self._bottom_notebook)

    def _select_bottom(self, tab):
        if tab in (getattr(self, "_out_tab", None),
                   getattr(self, "_var_tab", None)):
            self._ensure_debug_tabs()
        self._open_bottom()
        self._bottom_notebook.select(tab)
        self._sync_bottom_title()

    def _close_bottom(self):
        """紅×收合底部面板（留重開列；原版點×行為影片未示，推定）。"""
        self._bottom_collapsed = True
        self._bottom_head.pack_forget()
        self._debug_bar.pack_forget()
        self._bottom_notebook.pack_forget()
        self._bottom_tabbar.pack_forget()
        self._bottom_reopen.pack(fill="x")

    def _open_bottom(self):
        if not getattr(self, "_bottom_collapsed", False):
            return
        self._bottom_collapsed = False
        self._bottom_reopen.pack_forget()
        self._bottom_head.pack(fill="x")
        # 清單14D：收合時 pack_forget 調試列，重開原不還原，
        # 調試中關底欄再開，繼續/單步列消失
        if getattr(self, "_debug_tabs_added", False):
            self._debug_bar.pack(fill="x")
        self._bottom_notebook.pack(fill="x")
        self._bottom_tabbar.pack(fill="x")

    def _hide_help_tab(self):
        try:
            self._bottom_notebook.forget(self._help_tab)
            self._select_bottom(self._info_tab)
            self._sync_bottom_title()
        except Exception:
            pass

    def dismiss_help(self):
        """點紅字連結：關閉底部幫助並記住（qmacro.ini）。"""
        self._help_dismissed = True
        _config_set("editor_help_dismissed", 1)
        self._hide_help_tab()
        self.status.configure(text="底部幫助已關閉（學習中心可重新開啟）")

    def show_help_tab(self):
        self._help_dismissed = False
        _config_set("editor_help_dismissed", 0)
        self._open_bottom()
        try:
            self._bottom_notebook.insert(0, self._help_tab, text="幫助")
            self._select_bottom(self._help_tab)
            self._sync_bottom_title()
        except Exception:
            pass

    def _set_help(self, text, color="#0000ff"):
        self.help_text.configure(state="normal")
        self.help_text.delete("1.0", "end")
        self.help_text.insert("1.0", text)
        self.help_text.tag_configure("help_fg", foreground=color)
        self.help_text.tag_add("help_fg", "1.0", "end")
        self.help_text.configure(state="disabled")

    def _show_view_help(self, mode):
        """底欄幫助依檢視切換（editor_normal/raw_compare 截圖原文）：
        普通=藍字小技巧；原始檔案=黑字說明，紅字提示在下方。"""
        if not hasattr(self, "help_text"):
            return
        if mode == "raw":
            self._set_help(
                "這是按鍵精靈的腳本原始檔案\n"
                "在理解各條命令的基礎上，您可以修改這個檔的內容\n"
                "您修改的結果將會在普通視圖上有所反映。",
                color="#000000")
        else:
            self._set_help(
                "小技巧：\n"
                "1、在GOTO、CALL命令上按住【Ctrl+滑鼠左鍵】可跳轉到目標或副程式。\n"
                "2、腳本編輯工具列新增【自動縮進】按鈕，可對腳本源碼進行縮進排版（功能熱鍵F4）。\n"
                "3、腳本編輯工具列新增【智慧糾錯】按鈕，可自動糾正腳本中的錯誤。",
                color="#0000ff")

    def _show_help(self, word, extra="", fallback=""):
        word = (word or "").strip()
        if not word and not extra:
            return
        text = None
        if qm_help is not None and word:
            try:
                text = qm_help.get_help(word)
            except Exception:
                text = None
        if not text:
            text = _BUILTIN_HELP.get(word.lower())
        if not text:
            text = fallback
        if extra:
            text = (str(text).rstrip() + "\n" + extra) if text else extra
        if text:
            self._set_help(_display(str(text)))

    def _show_help_for_line(self, line):
        lines = self.get_code().splitlines()
        if 1 <= line <= len(lines):
            match = re.match(r"\s*(?:call\s+)?([A-Za-z_][\w.]*)",
                             lines[line - 1], re.I)
            if match:
                self._show_help(match.group(1).split(".")[-1])

    # ------------------------------------------------------------ 載入/保存
    def _load_all(self, _syntax=True):
        self.breakpoints = set()
        self.bookmarks = set()
        self._folded = {}
        self._break_line = None
        self._hide_completion()
        self.code.delete("1.0", "end")
        self.code.insert("1.0", getattr(self.qscript, "script", "") or "")
        self.code.mark_set("insert", "1.0")
        self.code.edit_modified(False)
        self.comment_text.delete("1.0", "end")
        self.comment_text.insert("1.0", getattr(self.qscript, "comment", "") or "")
        self.comment_text.edit_modified(False)
        self._modified = False
        self._load_props_form()
        self._refresh_props_tree()
        self._refresh_gutter()
        self._highlight()
        self._refresh_normal()
        self._attach_snapshot = dict(self._attachments())
        self._refresh_attach_list()
        self._load_annotations()
        self._refresh_subs()
        if self.designer is not None:
            self.designer.qscript = self.qscript
            self.designer.reload()
        self.title("按鍵精靈 - %s" % (getattr(self.qscript, "description", "")
                                      or "未命名腳本"))
        if hasattr(self, "_header_title"):
            self._header_title.configure(text=self.title())
        if _syntax and hasattr(self, "info_text"):
            self._refresh_syntax_info()
        self._refresh_tab_bar(ensure_visible=True)

    def _set_info_text(self, text):
        if not hasattr(self, "info_text"):
            return
        self.info_text.configure(state="normal")
        self.info_text.delete("1.0", "end")
        self.info_text.insert("1.0", text)
        self.info_text.configure(state="disabled")

    def _refresh_syntax_info(self, select=True):
        """底部腳本資訊（video2 f001/f011）：非空腳本語法檢查通過顯示
        「您的腳本已經順利通過語法檢查」並切到腳本資訊分頁；空腳本
        （新建分頁 f007）顯示幫助小技巧；有錯誤列出錯誤行。"""
        if not hasattr(self, "info_text"):
            return
        code = self.get_code()
        if code.strip() and check_syntax is not None:
            try:
                errors = check_syntax(code) or []
            except Exception:
                errors = None
            if errors is not None:
                self._syntax_ok = not errors
                if not errors:
                    self._set_info_text("您的腳本已經順利通過語法檢查")
                else:
                    self._set_info_text("\n".join(
                        "第 %s 行：%s" % (line, msg)
                        for line, msg in errors))
                if select:
                    self._select_bottom(self._info_tab)
                return
        self._syntax_ok = False
        general = self._general()
        self._set_info_text("\n".join([
            "描述：%s" % (general.get("Description", "") or ""),
            "檔案：%s" % (getattr(self.qscript, "path", "") or "（未保存）"),
            "啟動熱鍵：%s" % hotkey_display(
                self._gi("BeginHotkey", 121), self._gi("BeginHotkeyMod")),
            "中止熱鍵：%s" % hotkey_display(
                self._gi("StopHotkey", 123), self._gi("StopHotkeyMod"))]))
        if select and not self._help_dismissed:
            try:
                self._select_bottom(self._help_tab)
            except Exception:
                pass

    def _sync_to_qscript(self):
        self._apply_props()
        self.qscript.script = self.get_code()
        self.qscript.comment = self.comment_text.get("1.0", "end-1c")
        if self.designer is not None and apply_design is not None:
            setupui = getattr(self.qscript, "setupui", {}) or {}
            design = self.designer.get_design()
            # MENU 447 OCX 模式（Type=0）且設計器無控件時不覆寫回 Type=2
            if not (str(setupui.get("Type")) == "0"
                    and not (design or {}).get("controls")):
                apply_design(self.qscript, design)

    def _auto_backup(self, path):
        """保存前把舊檔複製到 QMScript/自動備份/自動備份NN.bak，輪替 5 份。"""
        if not path or not os.path.isfile(path):
            return
        folder = os.path.dirname(os.path.abspath(path))
        probe = folder
        while True:
            if os.path.basename(probe).lower() == "qmscript":
                folder = probe
                break
            parent = os.path.dirname(probe)
            if parent == probe:
                break
            probe = parent
        backup_dir = os.path.join(folder, "自動備份")
        try:
            os.makedirs(backup_dir, exist_ok=True)
            for index in range(5, 1, -1):
                src = os.path.join(backup_dir, "自動備份%02d.bak" % (index - 1))
                dst = os.path.join(backup_dir, "自動備份%02d.bak" % index)
                if os.path.isfile(src):
                    shutil.copyfile(src, dst)
            shutil.copyfile(path, os.path.join(backup_dir, "自動備份01.bak"))
        except OSError as exc:
            self._append_output("自動備份失敗：%s" % exc)

    def save(self):
        self._sync_to_qscript()
        if save_q is None:
            messagebox.showerror("保存", "腳本模組未載入，無法保存。\n"
                                 + "\n".join(IMPORT_ERRORS), parent=self)
            return False
        path = getattr(self.qscript, "path", None)
        if not path:
            path = filedialog.asksaveasfilename(
                title="保存腳本", defaultextension=".Q",
                filetypes=[("腳本檔案(*.Q)", "*.Q")],  # STRING 62136
                parent=self)
            if not path:
                return False
        self._auto_backup(path)
        try:
            if path.lower().endswith(".qe"):
                # 清單15：.Qe 不可寫入明文 .Q（比照主視窗封裝）
                import base64 as _b64
                import tempfile as _tf
                _fd, _tmp = _tf.mkstemp(suffix=".Q")
                os.close(_fd)
                try:
                    save_q(self.qscript, _tmp)
                    with open(_tmp, "rb") as _fh:
                        _data = _b64.b64encode(_fh.read())
                finally:
                    try:
                        os.remove(_tmp)
                    except OSError:
                        pass
                with open(path, "wb") as _fh:
                    _fh.write(b"QM-PY-ENCRYPTED-1\n" + _data)
            else:
                save_q(self.qscript, path)
        except Exception as exc:
            messagebox.showerror("保存", "保存失敗：%s" % exc, parent=self)
            return False
        self.qscript.path = path
        self._modified = False
        if getattr(self, "_tabs", None):
            self._tabs[self._tab_index]["modified"] = False
        self._export_annotation_file(path)
        self._refresh_props_tree()
        self._refresh_tab_bar()
        # 清單15 F10：保存後明示有效/熱鍵註冊條件
        _gen = self._general()
        _begin = hotkey_display(self._gi("BeginHotkey", 121),
                                self._gi("BeginHotkeyMod"))
        _enabled = str(_gen.get("Enable", 1)) not in ("0", "False")
        _hint = ("已勾選「有效」，主視窗刷新後按 %s 可啟動"
                 "（切到目標視窗再按）。" % _begin if _enabled else
                 "尚未勾選「有效」，按 %s 不會啟動；"
                 "請在右側屬性「有效」或主視窗勾選後再保存。" % _begin)
        self.status.configure(text="已保存：%s；%s" % (path, _hint))
        self._append_output("已保存腳本：%s\n【啟動熱鍵】%s" % (path, _hint))
        if self.on_saved:
            try:
                self.on_saved(self.qscript)
            except Exception as exc:
                # 清單14D：原靜默吞掉，主視窗列表未刷新無從得知
                self._append_output("保存後通知主視窗失敗：%s" % exc)
        return True

    def _export_annotation_file(self, script_path):
        """導出批注檔（DIALOG 238「導出批注檔」勾選時，保存腳本一併導出）。

        格式照原版 annotation.xml（<Annotation><Colors><item color tag/>）；
        檔名與位置原版無證據，推定為腳本同目錄「<腳本名>.annotation.xml」，
        item tag 存批註內容、color 存高亮色（不含 #）。
        """
        if not self.editor_settings.get("export_annotation"):
            return None
        if not self._annotations:
            return None
        base = os.path.splitext(os.path.basename(script_path))[0]
        out = os.path.join(os.path.dirname(os.path.abspath(script_path)),
                           base + ".annotation.xml")

        def esc(text):
            return (str(text).replace("&", "&amp;").replace("<", "&lt;")
                    .replace(">", "&gt;").replace('"', "&quot;"))

        lines = ['<?xml version="1.0" encoding="utf-8"?>', "<Annotation>",
                 "\t<Colors>"]
        for content, color in sorted(self._annotations.items()):
            lines.append('\t\t<item color="%s" tag="%s"/>'
                         % (str(color).lstrip("#"), esc(content)))
        lines += ["\t</Colors>", "</Annotation>", ""]
        try:
            with open(out, "w", encoding="utf-8") as fh:
                fh.write("\n".join(lines))
        except OSError as exc:
            self._append_output("導出批注檔失敗：%s" % exc)
            return None
        self._append_output("已導出批注檔：%s" % out)
        return out

    def save_and_close(self):
        if self._debug_blocked("保存退出"):
            return
        # 多分頁保存退出：全部保存才關閉，避免其他分頁未保存遺失
        if self.save_all_tabs():
            self.stop_run(_beep=False)   # 保存退出不發音
            self.bridge.close()
            self.destroy()
        else:
            # 清單14D：保存取消時給可見回饋（原靜默留在編輯器）
            self.status.configure(
                text="保存退出已取消（有分頁未保存）。")

    def _confirm_discard(self):
        if not self._modified:
            return True
        answer = messagebox.askyesnocancel(
            "腳本編輯器",
            "腳本 %s 已經修改，要保存嗎？" % (
                getattr(self.qscript, "description", "") or "未命名腳本"),
            parent=self)  # STRING 32780
        if answer is None:
            return False
        if answer:
            return self.save()
        return True

    # ------------------------------------------------ 清單37B 布局/引導
    def set_layout_mode(self, mode, save=True):
        """標準/精簡布局切換（新版編輯器兩種布局模式）。

        精簡：只留 rail＋中央編輯區，命令欄/屬性欄/底部隱藏；
        標準：還原三欄（圖釘收合狀態保留）。選擇存 qmacro.ini
        [QM9Python] editor_layout，標準為預設不寫鍵。"""
        mode = layout_from_config(mode)
        self._layout_mode = mode
        header = getattr(self, "_header_canvas", None)
        if header is not None:
            try:
                header.itemconfigure(
                    "hdr_layout", text=EDITOR_LAYOUT_LABELS[mode])
            except tk.TclError:
                pass
        if save:
            _config_set_or_clear("editor_layout", mode, "standard")
        if getattr(self, "_left_mode", "script") == "script":
            self._switch_left("script")
        self._apply_body_mins()
        self.status.configure(text="已切換為%s" % EDITOR_LAYOUT_LABELS[mode])
        return mode

    def toggle_layout_mode(self):
        return self.set_layout_mode(
            "compact" if self._layout_mode == "standard" else "standard")

    def open_quick_guide(self):
        """快速引導窗（STRING 32822）：步驟說明＋直達按鈕。

        引導文字為本復刻版追加（原版引導內容無證據，推定明標）；
        「開啟編輯器時顯示」勾選存 qmacro.ini，預設關。"""
        win = getattr(self, "_guide_win", None)
        if win is not None:
            try:
                if win.winfo_exists():
                    win.lift()
                    win.focus_set()
                    return win
            except tk.TclError:
                pass
        win = tk.Toplevel(self)
        self._guide_win = win
        win.title("快速引導")
        win.configure(bg=COLOR_BG)
        win.transient(self)
        set_window_icon(win)
        tk.Label(win, text="快速引導", font=(FONT[0], 16, "bold"),
                 bg=COLOR_BG).pack(anchor="w", padx=16, pady=(12, 2))
        tk.Label(win, text="照下面步驟即可完成第一支腳本；"
                           "每步右側按鈕可直接開啟對應功能。",
                 font=FONT_SMALL, bg=COLOR_BG).pack(
            anchor="w", padx=16, pady=(0, 8))
        body = tk.Frame(win, bg=COLOR_BG)
        body.pack(fill="both", expand=True, padx=16)
        for row, (title, desc, method) in enumerate(QUICK_GUIDE_STEPS):
            tk.Label(body, text=title, font=FONT_BOLD, bg=COLOR_BG,
                     anchor="w").grid(row=row * 2, column=0, sticky="w",
                                       pady=(6, 0))
            tk.Label(body, text=desc, font=FONT, bg=COLOR_BG, anchor="w",
                     justify="left", wraplength=420).grid(
                row=row * 2 + 1, column=0, sticky="w")
            if method:
                ttk.Button(
                    body, text="開啟",
                    command=lambda m=method: getattr(self, m)()).grid(
                    row=row * 2, column=1, rowspan=2, padx=(12, 0),
                    sticky="e")
        body.columnconfigure(0, weight=1)
        foot = tk.Frame(win, bg=COLOR_BG)
        foot.pack(fill="x", padx=16, pady=12)
        show_var = tk.BooleanVar(
            value=_config_bool("editor_quick_guide_show", False))

        def _toggle_show():
            _config_set_or_clear(
                "editor_quick_guide_show",
                "1" if show_var.get() else "0", "0")

        ttk.Checkbutton(foot, text="開啟編輯器時顯示快速引導",
                        variable=show_var,
                        command=_toggle_show).pack(side="left")
        ttk.Button(foot, text="關閉",
                   command=win.destroy).pack(side="right")
        win.bind("<Escape>", lambda _e: win.destroy())
        center_window(win, self)
        return win

    def _new_script_menu(self, event=None):
        menu = self._dropdown_menu()
        menu.add_command(label="空白腳本", command=self.new_script_action)
        menu.add_command(label="新建腳本嚮導...",
                         command=self.open_new_script_wizard)
        menu.add_separator()
        menu.add_command(label="匯入多個腳本...",
                         command=self.import_scripts_action)
        x = event.x_root if event is not None else self.winfo_pointerx()
        y = event.y_root if event is not None else self.winfo_pointery()
        menu.tk_popup(x, y)
        return menu

    def new_script_action(self):
        # video2：點新建在工具列下方新增分頁（不取代目前腳本、不問
        # 保存），自動命名我的腳本N遞增，內容空白、檔案名空白、
        # 腳本循環=循環1次（f007 屬性面板）
        if new_script is None:
            messagebox.showerror("新建", "腳本模組未載入。", parent=self)
            return
        name = self._next_new_script_name()
        qs = new_script(name, "")
        qs.repeat = {"Type": "0", "Number": "1"}
        if self.open_tab(qs) >= 0:
            self._switch_left("script")
            self.status.configure(text="已新建腳本：%s" % name)

    def open_new_script_wizard(self):
        """新建腳本嚮導：步驟選類型 → 名稱 → 啟動熱鍵，產範本新分頁。

        範本內容為本復刻版追加（原版嚮導範本無證據，推定明標）；
        熱鍵寫入 .Q [General] BeginHotkey/BeginHotkeyMod（既有格式）。"""
        if new_script is None:
            messagebox.showerror("新建腳本嚮導", "腳本模組未載入。",
                                 parent=self)
            return None
        win = getattr(self, "_wizard_win", None)
        if win is not None:
            try:
                if win.winfo_exists():
                    win.lift()
                    win.focus_set()
                    return win
            except tk.TclError:
                pass
        win = tk.Toplevel(self)
        self._wizard_win = win
        win.title("新建腳本嚮導")
        win.configure(bg=COLOR_BG)
        win.transient(self)
        win.resizable(False, False)
        set_window_icon(win)
        state = {"step": 0}
        type_var = tk.StringVar(value=WIZARD_SCRIPT_TYPES[0][0])
        name_var = tk.StringVar(value="")
        title_label = tk.Label(win, font=FONT_BOLD, bg=COLOR_BG, anchor="w")
        title_label.pack(fill="x", padx=16, pady=(12, 6))
        pages = []
        # 步驟1：類型
        page1 = tk.Frame(win, bg=COLOR_BG)
        for key, label, desc, _code in WIZARD_SCRIPT_TYPES:
            row = tk.Frame(page1, bg=COLOR_BG)
            row.pack(fill="x", pady=2)
            ttk.Radiobutton(row, text=label, value=key,
                            variable=type_var).pack(side="left")
            tk.Label(row, text=desc, font=FONT_SMALL, fg="#555555",
                     bg=COLOR_BG).pack(side="left", padx=(8, 0))
        pages.append(page1)
        # 步驟2：名稱
        page2 = tk.Frame(win, bg=COLOR_BG)
        tk.Label(page2, text="腳本名稱（留空自動命名「我的腳本N」）：",
                 font=FONT, bg=COLOR_BG).pack(anchor="w")
        name_entry = ttk.Entry(page2, textvariable=name_var, width=36)
        name_entry.pack(anchor="w", pady=(6, 0))
        pages.append(page2)
        # 步驟3：熱鍵
        page3 = tk.Frame(win, bg=COLOR_BG)
        tk.Label(page3, text="啟動熱鍵（保存後回主視窗勾選「有效」生效）：",
                 font=FONT, bg=COLOR_BG).pack(anchor="w")
        hotkey_cap = HotkeyCapture(page3, 121, 0, width=16)  # 預設 F10
        hotkey_cap.pack(anchor="w", pady=(6, 0))
        summary = tk.Label(page3, font=FONT_SMALL, fg="#555555",
                           bg=COLOR_BG, justify="left")
        summary.pack(anchor="w", pady=(10, 0))
        pages.append(page3)
        titles = ("步驟 1/3：選擇腳本類型", "步驟 2/3：腳本名稱",
                  "步驟 3/3：啟動熱鍵")
        nav = tk.Frame(win, bg=COLOR_BG)
        nav.pack(fill="x", padx=16, pady=12)
        back_btn = ttk.Button(nav, text="上一步")
        next_btn = ttk.Button(nav, text="下一步")
        cancel_btn = ttk.Button(nav, text="取消", command=win.destroy)
        cancel_btn.pack(side="right", padx=(6, 0))
        next_btn.pack(side="right")
        back_btn.pack(side="right", padx=(0, 6))

        def _show(step):
            state["step"] = step
            title_label.configure(text=titles[step])
            for index, page in enumerate(pages):
                if index == step:
                    page.pack(fill="both", expand=True, padx=16)
                else:
                    page.pack_forget()
            back_btn.configure(state="normal" if step else "disabled")
            next_btn.configure(text="完成" if step == 2 else "下一步")
            if step == 1:
                name_entry.focus_set()
            if step == 2:
                label = dict((k, l) for k, l, _d, _c
                             in WIZARD_SCRIPT_TYPES)[type_var.get()]
                summary.configure(
                    text="類型：%s\n名稱：%s" % (
                        label, name_var.get().strip() or "（自動命名）"))

        def _finish():
            name = re.sub(r"[\r\n]+", " ", name_var.get()).strip()
            if not name:
                name = self._next_new_script_name()
            qs = new_script(name, wizard_template(type_var.get(), name))
            qs.repeat = {"Type": "0", "Number": "1"}
            vk, mod = hotkey_cap.get()
            qs.general["BeginHotkey"] = str(int(vk))
            qs.general["BeginHotkeyMod"] = str(int(mod) & 7)
            win.destroy()
            self._wizard_win = None
            if self.open_tab(qs) >= 0:
                self._switch_left("script")
                self.status.configure(
                    text="已用嚮導新建腳本：%s（啟動熱鍵 %s）"
                         % (name, hotkey_display(vk, mod)))
            return qs

        def _next():
            if state["step"] < 2:
                _show(state["step"] + 1)
            else:
                _finish()

        back_btn.configure(command=lambda: _show(state["step"] - 1))
        next_btn.configure(command=_next)
        win.bind("<Escape>", lambda _e: win.destroy())
        _show(0)
        center_window(win, self)
        win.grab_set()
        # 供測試/外部檢視嚮導狀態（非原版介面）
        win._wizard_state = state
        win._wizard_type_var = type_var
        win._wizard_name_var = name_var
        win._wizard_hotkey = hotkey_cap
        win._wizard_next = _next
        win._wizard_finish = _finish
        return win

    # ------------------------------------------------ 清單37B 拖放匯入
    def _setup_drag_drop(self):
        """拖放多腳本匯入：優先 tkdnd Tcl 套件，其次 tkinterdnd2；
        皆無（純標準庫打包常態）降級為「匯入多個腳本」多選對話框，
        模式記在 _drag_drop_mode 並於匯入入口明標，不假裝可拖放。"""
        targets = [self]
        for widget in (getattr(self, "code", None),
                       getattr(self, "_tab_bar", None),
                       getattr(self, "_center", None)):
            if widget is not None:
                targets.append(widget)
        # 1) tkdnd Tcl 套件
        try:
            self.tk.call("package", "require", "tkdnd")
            for widget in targets:
                self.tk.call("tkdnd::drop_target", "register",
                             widget._w, "DND_Files")
                widget.bind("<<Drop>>", self._on_drop_files, add="+")
            self._drag_drop_mode = "tkdnd"
            return self._drag_drop_mode
        except Exception:
            pass
        # 2) tkinterdnd2（若使用者環境有裝）
        try:
            from tkinterdnd2 import DND_FILES
            for widget in targets:
                widget.drop_target_register(DND_FILES)
                widget.dnd_bind("<<Drop>>", self._on_drop_files)
            self._drag_drop_mode = "tkinterdnd2"
            return self._drag_drop_mode
        except Exception:
            pass
        self._drag_drop_mode = "fallback"
        return self._drag_drop_mode

    def _on_drop_files(self, event):
        data = getattr(event, "data", "") or ""
        paths = parse_drop_paths(data)
        if paths:
            self.import_script_paths(paths)
        return "break"

    def import_script_paths(self, paths):
        """匯入多個腳本到分頁（拖放/多選共用）：只收 .Q/.Qe，
        已開啟者切換不重讀；回傳 (開啟數, 略過路徑清單)。"""
        scripts = filter_script_paths(paths)
        skipped = [str(p) for p in (paths or [])
                   if str(p) not in scripts]
        opened = 0
        for path in scripts:
            before = self._find_tab_by_path(path)
            self._open_script_path(path)
            if before >= 0 or self._find_tab_by_path(path) >= 0:
                opened += 1
            else:
                skipped.append(path)
        if opened:
            self._switch_left("script")
        self.status.configure(
            text="已匯入 %d 支腳本%s" % (
                opened,
                "，略過 %d 個（非腳本或讀取失敗）" % len(skipped)
                if skipped else ""))
        return opened, skipped

    def import_scripts_action(self):
        """匯入多個腳本（多選）。無拖放支援時的降級入口，明標。"""
        paths = filedialog.askopenfilenames(
            title="匯入多個腳本（可多選 .Q/.Qe）" if
            self._drag_drop_mode != "fallback" else
            "匯入多個腳本（本環境無拖放支援，降級多選匯入）",
            filetypes=[("腳本檔案(*.Q;*.Qe)", "*.Q *.Qe"),
                       ("所有檔案", "*.*")],
            parent=self)
        if not paths:
            return None
        return self.import_script_paths(list(paths))

    def open_script_action(self):
        if load_q is None:
            messagebox.showerror("打開", "腳本模組未載入。", parent=self)
            return
        path = filedialog.askopenfilename(
            title="打開腳本",
            # STRING 62136；清單14D 補 .Qe（_open_script_path
            # 已支援解密開啟，原此入口選不到也讀不了）
            filetypes=[("腳本檔案(*.Q;*.Qe)", "*.Q *.Qe")],
            parent=self)
        if not path:
            return
        self._open_script_path(path)
        if self._find_tab_by_path(path) == self._tab_index:
            self._switch_left("script")

    def publish_action(self):
        """發佈＝製作小精靈（清單63：與主程式共用綠橫幅製作視窗）。"""
        if build_elf_package is None:
            messagebox.showerror("發佈", "qm_tools.build_elf_package 未載入。",
                                 parent=self)
            return
        if not self.save():
            return
        path = getattr(self.qscript, "path", "") or ""
        stem = os.path.splitext(os.path.basename(path))[0] if path else "小精靈"
        try:
            from qm_runner import show_elf_maker
        except Exception:
            show_elf_maker = None
        elf = {}
        if show_elf_maker is not None and path:
            elf = show_elf_maker(self, script_names=[path],
                                 config={"name": stem})
            if elf is None:
                return
        _exe = elf.get("build_mode", "exe") != "zip"
        _ext = ".exe" if _exe else ".zip"
        out = filedialog.asksaveasfilename(
            title="請選擇您要生成的小精靈的路徑", defaultextension=_ext,
            initialfile=stem + "_小精靈" + _ext,
            filetypes=[("執行檔", "*.exe")] if _exe else [("zip 壓縮檔", "*.zip")],
            parent=self)
        if not out:
            return
        try:
            result = build_elf_package(
                elf.get("scripts") or [self.qscript], out,
                name=elf.get("name") or stem,
                build_mode=elf.get("build_mode", "exe"),
                description_text=elf.get("description", ""),
                include_ui=elf.get("include_ui", 1),
                auto_run_seconds=elf.get("auto_run_seconds_raw",
                                         elf.get("auto_run_seconds", 0)),
                auto_run_enabled=elf.get("auto_run_enabled", True),
                selected_index=elf.get("selected_index", 0),
                history_version=elf.get("history_version"),
                history_versions=elf.get("history_versions"),
                icon_file=elf.get("icon_file"),
                tray_icon_file=elf.get("tray_icon_file"),
                background_image=elf.get("background_image"),
                elf_type=elf.get("elf_type"),
                extra_settings=dict(elf.get("extra_settings") or {},
                                    shield_ask=elf.get("shield_ask", 1),
                                    shield_default=elf.get("shield_default", 0)),
                stop_hotkey=elf.get("stop_hotkey", 123),
                stop_hotkey_mod=elf.get("stop_hotkey_mod", 0))
        except Exception as exc:
            messagebox.showerror("發佈", "打包失敗：%s" % exc, parent=self)
            return
        self._append_output("已發佈小精靈：%s" % result["path"])
        messagebox.showinfo("發佈", "小精靈已打包：\n%s\n%s"
                            % (result["path"], result.get("message", "")),
                            parent=self)

    # 學習中心教學清單：(標題, icon, 說明)。Step15：演示腳本不寫死
    # 路徑/內容，改由使用者從外部 QMScript 資料夾選 .Q 開啟。
    _LESSONS = [
        ("第一次寫腳本", "help",
         "歡迎使用按鍵精靈！\n\n"
         "1. 在主視窗按「新建」，選空白腳本。\n"
         "2. 編輯器左側「基本命令」表單選好按鍵/動作，按「插入→」產生腳本碼；\n"
         "   中央「普通」視圖會把每一行翻成中文，雙擊可改參數。\n"
         "3. 按工具列「調試」試跑，右側腳本屬性可改啟動熱鍵（預設 F10）。\n"
         "4. 保存後回到主視窗勾選「有效」，按啟動熱鍵即可運行，"
         "中止熱鍵預設 F12、全部中止熱鍵編輯器原圖顯示 F12（同中止，推定）。"),
        ("循環與條件", "run",
         "For 循環：For 次數 … Next，或 For i=1 To 10 … Next。\n"
         "If 條件：If 條件 Then … Else … End If。\n"
         "Select Case 依值分支；While/Do 依條件重複。\n"
         "普通視圖中循環與條件顯示紫色，方便閱讀結構。"),
        ("子程序和函數", "list_add",
         "Sub 子程序用 Call 名稱() 呼叫；Function 函數可回傳值。\n"
         "參數預設 ByRef（可回寫），ByVal 為傳值。\n"
         "編輯器上方「搜索副程式」可輸入關鍵字過濾，點選跳到定義行；\n"
         "程式碼左側小工具列「Go」按鈕可跳轉到指定行（Ctrl+G）。"),
        ("找色找圖", "picker_app",
         "先用「抓抓」放大鏡取得座標與顏色（BGR 格式，\"0000FF\" 為紅色），\n"
         "儲存點可用 Ctrl+Alt+1~9 記錄。\n"
         "FindColor X1,Y1,X2,Y2,\"顏色\",intX,intY 找色；\n"
         "FindPic 找圖支援 BMP/PNG 與附件圖 Attachment:\\檔名。\n"
         "抓抓「找圖找色測試」頁可框選範圍實測並產生腳本碼。"),
        ("後台點擊", "window",
         "後台命令不需把目標視窗放前景：\n"
         "Plugin.Window.Find 取得視窗句柄，\n"
         "Plugin.Bkgnd.LeftClick 句柄,X,Y 後台點擊，\n"
         "Plugin.Bkgnd.FindColor/FindPic 後台找色找圖。\n"
         "舊腳本的 Plugin.X.Y 寫法可直接運行（本程式 Python 實作，無插件）。"),
        ("用戶變量設置", "interface",
         "UserVar 名稱=預設值 \"說明\"，運行前會彈出設置介面讓使用者改參數。\n"
         "下拉型：UserVar 名稱=DropList{\"選項1\":\"值1\"|\"選項2\":\"值2\"}=0 \"說明\"。"),
        ("界面設計", "rail_ui",
         "左側直欄「界面」可設計運行前設置表單：工具箱點選控件後在畫布放置、"
         "拖曳移動、右側改屬性。設計存入腳本 [SetupUI]（本復刻 JSON 格式，"
         "與原版 OCX 界面不互通）。按鈕點擊觸發 Event 按鈕名.Click 子程序，"
         "輸入值以控件名寫入同名變數。"),
        ("熱鍵設置", "lock",
         "右側腳本屬性樹雙擊熱鍵值可重新擷取：啟動熱鍵（預設 F10）、"
         "暫停/繼續、中止熱鍵（F12）、全部中止熱鍵（原圖 F12，同中止，推定）。\n"
         "主視窗勾選腳本「有效」後熱鍵才生效；禁止重複運行開啟時，"
         "運行中再按啟動熱鍵不會重複啟動。"),
        ("斷點調試", "question",
         "原始檔案行號區點一下設斷點（紅點），按「調試」運行到斷點會暫停，"
         "底部「變數查看」顯示當時變數值；底部調試列「繼續/單步/中止」控制流程。\n"
         "Ctrl+F2 書籤、F2 跳下一個書籤；Sub/Function 可折疊。"),
    ]

    def open_learning(self):
        """學習中心視窗：教學清單＋圖文說明＋一鍵開演示腳本。"""
        win = tk.Toplevel(self)
        self._learning_win = win
        win.title("學習中心")
        win.configure(bg=COLOR_BG)
        win.geometry("860x560")
        win.minsize(640, 440)  # Step15B
        win.transient(self)
        set_window_icon(win)
        banner = tk.Frame(win, bg=GREEN)
        banner.pack(fill="x")
        robot = _small_icon("robot", master=win, sub=3)
        if robot is not None:
            self._icon_refs.append(robot)
            tk.Label(banner, image=robot, bg="white").pack(
                side="left", padx=(10, 4), pady=4)
        tk.Label(banner, text="按鍵學院《新手教程》", font=("微軟正黑體", 16, "bold"),
                 bg=GREEN, fg="white").pack(side="left", pady=10)
        body = ttk.Frame(win)
        body.pack(fill="both", expand=True, padx=8, pady=8)
        body.rowconfigure(0, weight=1)
        self._lesson_list = tk.Listbox(body, width=24, font=FONT,
                                       activestyle="none",
                                       selectbackground=GREEN_LIGHT)
        self._lesson_list.grid(row=0, column=0, sticky="ns", padx=(0, 0))
        _lesson_scroll = self._thin_scrollbar(
            body, command=self._lesson_list.yview)  # Step16 補捲軸
        self._lesson_list.configure(yscrollcommand=_lesson_scroll.set)
        _lesson_scroll.grid(row=0, column=1, sticky="ns", padx=(0, 8))
        body.columnconfigure(2, weight=1)
        for title, _icon, _text in self._LESSONS:
            self._lesson_list.insert("end", "  " + title)
        right = ttk.Frame(body)
        right.grid(row=0, column=2, sticky="nsew")
        head = ttk.Frame(right)
        head.pack(fill="x")
        self._lesson_icon = tk.Label(head, bg=COLOR_BG)
        self._lesson_icon.pack(side="left", padx=(0, 8))
        self._lesson_title = ttk.Label(head, text="", font=FONT_BOLD)
        self._lesson_title.pack(side="left", pady=6)
        self._lesson_text = tk.Text(right, font=FONT, bg="white",
                                    wrap="word", relief="sunken",
                                    borderwidth=1, state="disabled")
        _lt_scroll = self._thin_scrollbar(
            right, command=self._lesson_text.yview)  # Step16 補捲軸
        self._lesson_text.configure(yscrollcommand=_lt_scroll.set)
        _lt_scroll.pack(side="right", fill="y", pady=4)
        self._lesson_text.pack(side="left", fill="both", expand=True,
                               pady=4)
        bar = ttk.Frame(right)
        bar.pack(fill="x", pady=(4, 0))
        self._lesson_open_btn = self._icon_button(
            bar, "open", "開啟演示腳本", self._open_lesson_demo)
        self._lesson_open_btn.pack(side="left", padx=2)
        help_btn = self._icon_button(bar, "help", "顯示底部幫助",
                                     self.show_help_tab)
        help_btn.pack(side="left", padx=2)
        close_btn = ttk.Button(bar, text="關閉", width=10,
                               command=win.destroy)
        close_btn.pack(side="right", padx=2)
        self._lesson_list.bind("<<ListboxSelect>>", self._show_lesson)
        self._lesson_list.bind("<Double-1>",
                               lambda _e: self._open_lesson_demo())
        self._lesson_list.selection_set(0)
        self._show_lesson()
        center_window(win, self)
        _dialog_keys(win, [self._lesson_list, self._lesson_open_btn,
                           help_btn, close_btn],
                     focus=self._lesson_list, on_escape=win.destroy)
        return win

    def _show_lesson(self, _event=None):
        sel = self._lesson_list.curselection()
        index = sel[0] if sel else 0
        title, icon, text = self._LESSONS[index]
        self._lesson_index = index
        self._lesson_title.configure(text=title)
        img = _small_icon(icon, master=self,
                          sub=2 if icon == "picker_app" else 1)
        if img is not None:
            self._icon_refs.append(img)
            self._lesson_icon.configure(image=img, text="")
        else:
            self._lesson_icon.configure(image="", text="？")
        self._lesson_text.configure(state="normal")
        self._lesson_text.delete("1.0", "end")
        self._lesson_text.insert("1.0", text)
        self._lesson_text.configure(state="disabled")
        self._lesson_open_btn.configure(state="normal")

    def _external_script_dir(self):
        """外部 QMScript 目錄：exe 執行在 exe 旁，原始碼在專案內。"""
        if getattr(sys, "frozen", False) or getattr(sys, "_MEIPASS", None):
            base = os.path.dirname(os.path.abspath(sys.executable))
        else:
            base = os.path.dirname(os.path.abspath(__file__))
        return os.path.join(base, "QMScript")

    def _open_lesson_demo(self):
        """開啟演示腳本：從外部 QMScript 資料夾選 .Q（代碼不寫死
        範例路徑/內容，Step15 chang 要求）。"""
        if load_q is None:
            messagebox.showerror("學習中心", "腳本載入模組未載入。",
                                 parent=self)
            return None
        folder = self._external_script_dir()
        path = filedialog.askopenfilename(
            title="開啟演示腳本",
            initialdir=folder if os.path.isdir(folder) else None,
            filetypes=[("按鍵精靈腳本 (*.Q)", "*.Q *.q"),
                       ("所有檔案", "*.*")],
            parent=self)
        if not path:
            return None
        try:
            qscript = load_q(path)
        except Exception as exc:
            messagebox.showerror("學習中心", "讀取演示腳本失敗：%s" % exc,
                                 parent=self)
            return None
        # 清單14D：原另開一個編輯器視窗，與多分頁不一致；
        # 改開在本編輯器新分頁（open_tab 已處理同檔切換）
        if self.open_tab(qscript) >= 0:
            self._switch_left("script")
            self._switch_view("normal")
            self.status.configure(text="已開啟演示腳本：%s" % path)
            return self
        return None

    # ------------------------------------------------------------ 資源庫
    def _lib_dirs(self):
        dirs = []
        here = os.path.dirname(os.path.abspath(__file__))
        dirs.append(os.path.join(here, "lib"))
        path = getattr(self.qscript, "path", "") or ""
        if path:
            folder = os.path.dirname(os.path.abspath(path))
            dirs.append(os.path.join(folder, "lib"))
            dirs.append(os.path.join(os.path.dirname(folder), "lib"))
        seen, result = set(), []
        for folder in dirs:
            if folder not in seen and os.path.isdir(folder):
                seen.add(folder)
                result.append(folder)
        return result

    def open_library(self):
        win = tk.Toplevel(self)
        win.title("資源庫 — 命令庫")
        win.configure(bg=COLOR_BG)
        win.transient(self)
        win.geometry("920x420")  # MENU355 八鈕列+清單37 HTML幫助/加密鈕不截斷
        win.minsize(700, 360)  # Step15B 八鈕列小視窗不截斷
        ttk.Label(win, text="lib 命令庫（.qml）與其中函數，雙擊插入呼叫範例：",
                  font=FONT).pack(anchor="w", padx=10, pady=8)
        tree = ttk.Treeview(win, show="tree", selectmode="browse")
        _lib_scroll = self._thin_scrollbar(win, command=tree.yview)
        tree.configure(yscrollcommand=_lib_scroll.set)  # Step16 補捲軸
        _lib_scroll.pack(side="right", fill="y", pady=4)
        tree.pack(fill="both", expand=True, padx=(10, 0), pady=4)
        entries = {}

        def read_text(path):
            for encoding in ("utf-8", "big5", "gbk"):
                try:
                    with open(path, "r", encoding=encoding) as fh:
                        return fh.read()
                except (OSError, UnicodeDecodeError):
                    continue
            return ""

        for folder in self._lib_dirs():
            for name in sorted(os.listdir(folder)):
                if not name.lower().endswith((".qml", ".vbs", ".q")):
                    continue
                path = os.path.join(folder, name)
                parent = tree.insert("", "end", text=name, open=True)
                entries[parent] = ("lib", name, path)
                funcs = []
                for line in read_text(path).splitlines():
                    match = re.match(r"\s*(Sub|Function)\s+([^\s(]+)(\([^)]*\))?",
                                     line, re.I)
                    if match:
                        funcs.append(match)
                # whatsnew 9.10：我的命令庫對命令按 A~Z 排序
                for match in sorted(funcs,
                                    key=lambda m: m.group(2).lower()):
                    item = tree.insert(
                        parent, "end",
                        text="%s %s%s" % (match.group(1), match.group(2),
                                          match.group(3) or "()"))
                    # 清單14D：保存 Sub/Function 與參數列，插入
                    # 呼叫範例才組得出 Call/返回值= 形式
                    entries[item] = ("func", name, match.group(2),
                                     match.group(1),
                                     (match.group(3) or "()")[1:-1])
        if not entries:
            tree.insert("", "end", text="（找不到 lib 命令庫）")

        def insert_import():
            sel = tree.selection()
            if sel and sel[0] in entries:
                name = entries[sel[0]][1]
                self.insert_code('Import "lib/%s"\n' % name)
            else:
                self.status.configure(
                    text="請先在資源庫選取命令庫或函數")

        def insert_call(_event=None):
            sel = tree.selection()
            if not sel or sel[0] not in entries:
                self.status.configure(
                    text="請先在資源庫選取命令庫或函數")
                return
            entry = entries[sel[0]]
            if entry[0] == "func":
                _kind, name, func = entry[:3]
                decl = entry[3] if len(entry) > 3 else "Sub"
                params = entry[4] if len(entry) > 4 else ""
                # 清單14D：原恆插入 func()（無參數、Sub 無 Call、
                # Function 無返回值承接）；照 lib/*.qml 宣告組範例
                if decl.lower() == "function":
                    call = "返回值 = %s(%s)" % (func, params)
                else:
                    call = "Call %s(%s)" % (func, params)
                self.insert_code('Import "lib/%s"\n%s\n' % (name, call))
            else:
                insert_import()

        tree.bind("<Double-1>", insert_call)

        def delete_lib():
            # MENU 355 libcommand「刪除」；whatsnew 9.50 刪除我的命令庫
            # 文件放入回收站（原無刪除入口）
            sel = tree.selection()
            if not sel or sel[0] not in entries:
                messagebox.showinfo("命令庫", "請先選取一個命令庫。",
                                    parent=win)
                return
            kind, name, extra = entries[sel[0]][:3]
            path = extra if kind == "lib" else None
            if not path:
                # 選中函數時刪其所屬命令庫檔
                parent = tree.parent(sel[0])
                if parent in entries:
                    path = entries[parent][2]
            if not path or not os.path.isfile(path):
                return
            # STRING 62222 原文（whatsnew 9.50：刪除放入回收站）
            if not messagebox.askyesno(
                    "刪除命令庫",
                    "刪除所選中命令庫,您確認嗎?\n"
                    "「%s」將放入回收站。" % os.path.basename(path),
                    parent=win):
                return
            if _send_to_trash(path):
                self.status.configure(
                    text="已把命令庫 %s 放入回收站。" % os.path.basename(path))
                win.destroy()
                self.open_library()
            else:
                messagebox.showerror(
                    "刪除命令庫", "放入回收站失敗，未刪除檔案。", parent=win)

        # MENU 355 libcommand：修改/新建/導出/刪除/刷新（Step14 接線，
        # 舊版僅刪除；右鍵選單同序）
        def selected_lib_path():
            sel = tree.selection()
            if not sel or sel[0] not in entries:
                return None
            kind, _name, extra = entries[sel[0]][:3]
            if kind == "lib":
                return extra
            parent = tree.parent(sel[0])
            return entries[parent][2] if parent in entries else None

        def edit_lib():
            path = selected_lib_path()
            if not path:
                messagebox.showinfo("命令庫", "請先選取一個命令庫。",
                                    parent=win)
                return
            self._open_lib_editor(path, win)

        def new_lib():
            # DIALOG 371 新建：命令庫名稱:
            name = simpledialog.askstring(
                "新建", "命令庫名稱:", parent=win)
            if not name or not name.strip():
                return
            name = name.strip()
            # 清單14D：使用者填 foo.qml 原變成 foo.qml.qml
            if name.lower().endswith(".qml"):
                name = name[:-4].strip()
            if not name:
                messagebox.showwarning(
                    "新建", "命令庫名稱命名不合法，請重新命名。",
                    parent=win)
                return
            if any(ch in name for ch in '\\/:*?"<>|'):
                messagebox.showwarning(
                    "新建", "命令庫名稱命名不合法，請重新命名。",
                    parent=win)  # STRING 62346
                return
            folder = (self._lib_dirs() or [os.path.join(
                os.path.dirname(os.path.abspath(__file__)), "lib")])[0]
            os.makedirs(folder, exist_ok=True)
            path = os.path.join(folder, name + ".qml")
            if os.path.exists(path):
                # STRING 62221 已有同名命令庫檔存在,是否覆蓋?
                if not messagebox.askyesno(
                        "新建", "已有同名命令庫檔存在,是否覆蓋?",
                        parent=win):
                    return
            try:
                with open(path, "w", encoding="utf-8") as fh:
                    # STRING 62219 新建命令庫模板原文
                    fh.write("//請在下面寫上您的副程式或函數\n"
                             "//寫完保存後，在任一命令庫上點擊右鍵並"
                             "選擇“刷新”即可\n")
            except OSError as exc:
                messagebox.showerror("新建", "建立失敗：%s" % exc,
                                     parent=win)
                return
            win.destroy()
            self.open_library()

        def export_lib():
            path = selected_lib_path()
            if not path:
                messagebox.showinfo("命令庫", "請先選取一個命令庫。",
                                    parent=win)
                return
            target = filedialog.asksaveasfilename(
                title="導出命令庫", defaultextension=".qml",
                # STRING 62322 命令庫文件(*.qml)|*.qml||
                filetypes=[("命令庫文件(*.qml)", "*.qml")],
                initialfile=os.path.basename(path), parent=win)
            if not target:
                return
            try:
                shutil.copyfile(path, target)
            except OSError:
                # STRING 62323 原文
                messagebox.showerror(
                    "導出",
                    "#1017：導出命令庫出錯！您可以在按鍵精靈QMScript"
                    "目錄下的Lib目錄中直接複製.qml檔進行導出。",
                    parent=win)
                return
            self.status.configure(text="已導出命令庫：%s" % target)
            # STRING 62324 導出成功問開資料夾
            if messagebox.askokcancel(
                    "導出命令庫",
                    "導出命令庫成功！命令庫名是%s\n"
                    "點擊[確定]會打開導出命令庫所在的資料夾。"
                    % os.path.basename(target), parent=win):
                folder = os.path.dirname(os.path.abspath(target))
                try:
                    if sys.platform == "win32":
                        subprocess.Popen(
                            ["explorer", "/select,",
                             os.path.abspath(target)])
                    elif sys.platform == "darwin":
                        subprocess.Popen(["open", folder])
                    else:
                        subprocess.Popen(["xdg-open", folder])
                except Exception:
                    pass

        def refresh_lib():
            # 清單14D：刷新原銷毀重開、選取與捲動全失；記住
            # 選取文字路徑，刷新後還原選取
            sel = tree.selection()
            keep = None
            if sel:
                keep = tree.item(sel[0], "text")
                parent = tree.parent(sel[0])
                if parent:
                    keep = (tree.item(parent, "text"), keep)
            win.destroy()
            new_win = self.open_library()
            if keep:
                for w in new_win.winfo_children():
                    if isinstance(w, ttk.Treeview):
                        for item in w.get_children():
                            if isinstance(keep, tuple):
                                if w.item(item, "text") != keep[0]:
                                    continue
                                for kid in w.get_children(item):
                                    if w.item(kid, "text") == keep[1]:
                                        w.selection_set(kid)
                                        w.see(kid)
                            elif w.item(item, "text") == keep:
                                w.selection_set(item)
                                w.see(item)
            self.status.configure(text="資源庫已刷新")

        def lib_html_help():
            # 清單37：2014 命令庫 html 幫助（本機產生繁中頁，非原版 html）
            try:
                import qm_help
                path = qm_help.open_lib_html_help()
                self.status.configure(text="已開啟命令庫 HTML 幫助：%s" % path)
            except Exception as exc:
                messagebox.showerror("命令庫 HTML 幫助", str(exc), parent=win)

        def encrypt_lib():
            # 清單37：2014 我的命令庫加密（自有格式明標，非原版格式）
            path = selected_lib_path()
            if not path:
                messagebox.showinfo("命令庫", "請先選取一個命令庫。", parent=win)
                return
            if not messagebox.askyesno(
                    "加密命令庫",
                    "以復刻自有格式加密「%s」？\n原版按鍵精靈無法讀取此格式，"
                    "加密前請自行備份明文。" % os.path.basename(path),
                    parent=win):
                return
            try:
                import qm_script
                qm_script.encrypt_qml_file(path)
            except Exception as exc:
                messagebox.showerror("加密命令庫", str(exc), parent=win)
                return
            self.status.configure(text="已加密命令庫：%s" % os.path.basename(path))
            refresh_lib()

        def lib_menu(event):
            iid = tree.identify_row(event.y)
            if iid:
                tree.selection_set(iid)
            menu = tk.Menu(win, tearoff=0, font=FONT)
            for label, func in (("修改", edit_lib), ("新建", new_lib),
                                ("導出", export_lib),
                                ("刪除", delete_lib),
                                ("刷新", refresh_lib),
                                ("HTML幫助", lib_html_help),
                                ("加密命令庫", encrypt_lib)):
                menu.add_command(label=label, command=func)
            menu.tk_popup(event.x_root, event.y_root)
            return "break"
        tree.bind("<Button-3>", lib_menu)
        bar = ttk.Frame(win)
        bar.pack(pady=8)
        buttons = []
        for label, func in (("修改", edit_lib), ("新建", new_lib),
                            ("導出", export_lib), ("刪除", delete_lib),
                            ("刷新", refresh_lib),
                            ("插入 Import", insert_import),
                            ("插入呼叫範例", insert_call),
                            ("HTML幫助", lib_html_help),
                            ("加密命令庫", encrypt_lib),
                            ("關閉", win.destroy)):
            btn = ttk.Button(bar, text=label, command=func)
            btn.pack(side="left", padx=3)
            buttons.append(btn)
        center_window(win, self)
        _dialog_keys(win, [tree] + buttons, focus=tree,
                     on_escape=win.destroy)
        return win

    def _open_lib_editor(self, path, parent=None):
        """MENU 355「修改」命令庫：編輯 .qml 內容並保存。"""
        win = tk.Toplevel(parent or self)
        win.title("修改命令庫 — %s" % os.path.basename(path))
        win.configure(bg=COLOR_BG)
        win.geometry("640x480")
        win.minsize(480, 360)  # Step15B
        win.transient(parent or self)
        text = tk.Text(win, font=CODE_FONT, wrap="none", bg="white",
                       relief="sunken", borderwidth=1)
        try:
            with open(path, "rb") as fh:
                raw = fh.read()
            for encoding in ("utf-8", "big5", "gbk"):
                try:
                    content = raw.decode(encoding)
                    break
                except UnicodeDecodeError:
                    content = raw.decode("utf-8", "replace")
        except OSError as exc:
            messagebox.showerror("修改命令庫", "讀取失敗：%s" % exc,
                                 parent=win)
            win.destroy()
            return None
        text.insert("1.0", content)
        _ys = self._thin_scrollbar(win, command=text.yview)  # Step16 補捲軸
        _xs = self._thin_scrollbar(win, orient="horizontal",
                                   command=text.xview)
        text.configure(yscrollcommand=_ys.set, xscrollcommand=_xs.set)
        _xs.pack(side="bottom", fill="x", padx=10)
        _ys.pack(side="right", fill="y", pady=8)
        text.pack(fill="both", expand=True, padx=(10, 0), pady=8)
        bar = ttk.Frame(win)
        bar.pack(fill="x", padx=10, pady=(0, 10))

        def save_lib():
            try:
                with open(path, "w", encoding="utf-8") as fh:
                    fh.write(text.get("1.0", "end-1c"))
            except OSError as exc:
                messagebox.showerror("修改命令庫", "保存失敗：%s" % exc,
                                     parent=win)
                return
            self.status.configure(
                text="已保存命令庫：%s" % os.path.basename(path))
            win.destroy()
            if parent is not None and parent.winfo_exists():
                parent.destroy()
                self.open_library()
        save_btn = ttk.Button(bar, text="保存", width=12,
                              command=save_lib)
        save_btn.pack(side="left", padx=4)
        cancel_btn = ttk.Button(bar, text="取消", width=12,
                                command=win.destroy)
        cancel_btn.pack(side="left", padx=4)
        center_window(win, parent or self)
        _dialog_keys(win, [text, save_btn, cancel_btn], focus=text,
                     on_escape=win.destroy)
        return win

    # ------------------------------------------------------------ 調試運行
    def _append_output(self, text):
        self.output.configure(state="normal")
        self.output.insert("end", str(text) + "\n")
        self.output.see("end")
        self.output.configure(state="disabled")

    def debug_run(self):
        if self._run_thread and self._run_thread.is_alive():
            _paused = getattr(self, "_break_line", None) is not None
            messagebox.showinfo(
                "調試運行",
                "腳本已暫停在斷點，請按「繼續」或先停止後再按 F10。"
                if _paused else
                "腳本正在運行中（禁止重複運行），請先按 F12 停止後再按 F10。",
                parent=self)
            return
        if QMEngine is None or self.backend is None:
            messagebox.showerror("調試運行",
                                 "腳本引擎或裝置未載入，無法運行。\n"
                                 + "\n".join(IMPORT_ERRORS), parent=self)
            return
        self._sync_to_qscript()
        code = self.get_code()
        values = {}
        if has_design(self.qscript) and show_setup_form is not None:
            values = show_setup_form(self, self.qscript)
            if values is None:
                self.status.configure(text="已取消運行")
                return
            if prepare_run_code is not None:
                code = prepare_run_code(self.qscript, values)
                values = {}
        # Step14K E轉交：log 不與 trace 同傳（TracePrint 兩遍）
        self.engine = QMEngine(self.backend, trace=self.bridge.trace,
                               msgbox=self.bridge.msgbox,
                               inputbox=self.bridge.inputbox)
        if hasattr(self.engine, "show_tip"):
            self.engine.show_tip = self.bridge.show_tip
        # Step3 斷點調試：引擎 API 由 C 節提供，全部容錯呼叫
        try:
            self.engine.breakpoints = set(self.breakpoints)
        except Exception:
            pass
        try:
            self.engine.on_break = self._on_engine_break
        except Exception:
            pass
        self._set_break_ui(None)
        self._stop_requested = False
        # 循環設定（DIALOG 136）：Type 0=循環N次 1=循環到按中止鍵為止
        # 2=循環一段時間（Number=秒，推定對映，與主視窗一致）
        repeat = self._repeat()
        try:
            rtype = int(repeat.get("Type", 0))
            number = max(1, int(repeat.get("Number", 1)))
        except (TypeError, ValueError):
            rtype, number = 0, 1
        attachments = dict(self._attachments())
        base_dir = os.path.dirname(getattr(self.qscript, "path", "") or "")
        self._select_bottom(self._out_tab)  # 調試資訊（非腳本資訊）
        self._append_output("—— 開始調試運行 ——")
        # 清單15 F10 自助判斷：編輯器 F10=調試運行，不需保存/有效；
        # 主視窗全域熱鍵才需保存到 QMScript＋勾選有效
        if not getattr(self.qscript, "path", None):
            self._append_output(
                "【提示】此腳本尚未保存：編輯器內按 F10 可調試，"
                "但切到遊戲按 F10 不會啟動；請先保存到 QMScript、"
                "勾選右側屬性「有效」，再切到遊戲按啟動熱鍵。")
        elif str(self._general().get("Enable", 1)) in ("0", "False"):
            self._append_output(
                "【提示】此腳本未勾選「有效」：編輯器 F10 調試可跑，"
                "主視窗/遊戲中按啟動熱鍵不會啟動；"
                "請勾選右側屬性「有效」後保存。")
        self._append_output(
            "【提示】KeyPress 送往目前前台視窗：第一下可能送到編輯器，"
            "請在延時內切到遊戲；遊戲沒收到時檢查前台焦點、"
            "KeyPress 間隔太短、遊戲管理員權限需相同權限。")
        self.status.configure(text="調試運行中…")

        def work():
            count = 0
            started_at = time.time()
            try:
                while not self._stop_requested:
                    count += 1
                    self.engine.run(
                        code,
                        filename=getattr(self.qscript, "path", "") or "",
                        attachments=attachments,
                        uservar_values=values, base_dir=base_dir)
                    if getattr(self.engine, "exit_requested", False):
                        break  # EndScript 不依 Repeat 再跑（E轉交）
                    if rtype == 0 and count >= number:
                        break
                    if rtype == 2 and time.time() - started_at >= number:
                        break
                    # rtype == 1：循環到按中止鍵為止（停止鈕）
                ctl = getattr(self, "_shield", None)
                if ctl is not None:
                    ctl.engine_succeeded(
                        getattr(self.qscript, "path", "") or "editor")
                self.bridge.trace("—— 腳本運行結束（共 %d 次）——" % count)
            except Exception as exc:
                if self._stop_requested:
                    self.bridge.trace("—— 已停止運行 ——")
                else:
                    line = getattr(exc, "line", None)
                    self.bridge.trace("【錯誤】%s%s" % (
                        ("第 %s 行：" % line) if line else "", exc))
                    # Step13 神盾：調試引擎異常自動重啟
                    ctl = getattr(self, "_shield", None)
                    if ctl is not None:
                        self.bridge.call_in_main(lambda: ctl.engine_failed(
                            getattr(self.qscript, "path", "")
                            or "editor"))
            finally:
                self._break_release.set()
                self.bridge.call_in_main(self._debug_finished)

        self._run_thread = threading.Thread(target=work, daemon=True)
        self._sound_tip("begin")   # 一致性追加：調試啟動音 1000Hz
        self._run_thread.start()
        self._set_debug_title(True)

    def _sound_tip(self, kind):
        """清單15E 提示音（一致性追加：原版證據僅主視窗熱鍵分派，
        編輯器調試無 HotkeyBeep 證據；沿用同一開關與 Beep 頻率表，
        開關讀 qmacro.ini [General] HotkeyBeep，缺鍵預設開）。"""
        if hotkey_beep is None:
            return
        try:
            enabled = read_hotkey_beep(
                os.path.dirname(os.path.abspath(CONFIG_PATH))) \
                if read_hotkey_beep is not None else True
            hotkey_beep(kind, enabled=enabled)
        except Exception:
            pass

    def _on_escape_stop(self, _event=None):
        """清單19：調試執行中且中止熱鍵為 Esc（StopHotkey=27、
        Mod=0）時，編輯器內按 Esc 中止；其餘情況不攔截。"""
        if self._is_debugging() and self._gi("StopHotkey", 123) == 27 \
                and self._gi("StopHotkeyMod", 0) == 0:
            self.stop_run()
            return "break"
        return None

    def stop_run(self, _beep=True):
        # 引擎物件在調試結束後仍存在，以執行緒存活判斷是否運行中
        if not self._is_debugging():
            # 清單14D：未運行按中止（F12/選單）原靜默
            self.status.configure(text="目前沒有運行中的腳本")
            return
        self._stop_requested = True
        if self.engine is not None:
            try:
                self.engine.stop()
            except Exception:
                pass
            self._break_release.set()   # 若卡在斷點，先放行讓引擎停止
            self._append_output("已送出停止指令。")
        if _beep:   # 關閉編輯器/程式時不發音
            self._sound_tip("stop")   # 一致性追加：調試停止音 500Hz

    # ------------------------------------------------ Step3 斷點調試
    def _is_debugging(self):
        return bool(self._run_thread and self._run_thread.is_alive())

    def _debug_blocked(self, what):
        """調試中屏蔽（whatsnew 9.10）：自動縮進/智能糾錯/查找並替換/
        保存退出。回傳 True 表示已攔截。"""
        if self._is_debugging():
            self.status.configure(
                text="調試狀態下不能使用%s，請先中止調試。" % what)
            return True
        return False

    def _set_debug_title(self, on):
        ctl = getattr(self, "_shield", None)
        if ctl is not None and ctl.active and qm_shield is not None:
            self.title(qm_shield.random_title())   # Step13 神盾隱藏特徵
            return
        desc = getattr(self.qscript, "description", "") or "未命名腳本"
        # STRING 62330 '%s [調試]'；標題列與視窗標題同步
        text = ("按鍵精靈 - %s [調試]" % desc) if on else ("按鍵精靈 - %s" % desc)
        self.title(text)
        try:
            self._header_title.configure(text=text)
        except Exception:
            pass

    def _debug_finished(self):
        # 一致性追加：自然/錯誤結束補停止音（按停止者已發音不重複）
        if not getattr(self, "_stop_requested", False):
            self._sound_tip("stop")
        self._set_break_ui(None)
        self._set_debug_title(False)
        # STRING 61909 腳本已經停止執行
        self.status.configure(text="腳本已經停止執行")

    def _set_break_ui(self, line):
        """主執行緒：更新斷點暫停 UI（line=None 表示未暫停）。"""
        self._break_line = line
        state = "normal" if line else "disabled"
        self._btn_continue.configure(state=state)
        self._btn_step.configure(state=state)
        if getattr(self, "_btn_step_over", None) is not None:
            self._btn_step_over.configure(state=state)
        self.code.tag_remove("break_line", "1.0", "end")
        if line:
            self._switch_view("raw")
            self.code.tag_add("break_line", "%d.0" % line, "%d.end" % line)
            self.code.mark_set("insert", "%d.0" % line)
            self.code.see("%d.0" % line)
            # STRING 62049 已暫停到第%d行的中斷點上 + 61908 目前執行到
            self.status.configure(
                text="已暫停到第%d行的中斷點上，目前執行到第%d條語句"
                     % (line, line))
            self._select_bottom(self._var_tab)  # 變數查看
        self._refresh_normal()

    def _update_variables(self, snapshot):
        for item in self.var_tree.get_children():
            self.var_tree.delete(item)
        if isinstance(snapshot, dict):
            for name in sorted(snapshot, key=lambda s: str(s).lower()):
                self.var_tree.insert("", "end", text=str(name),
                                     values=(str(snapshot[name]),))
        if not self.var_tree.get_children():
            self.var_tree.insert("", "end", text="（無變數）", values=("",))

    def _on_engine_break(self, line, snapshot=None):
        """引擎執行緒呼叫：更新 UI 後阻塞等待使用者決定（繼續/單步/停止）。"""
        if snapshot is None and self.engine is not None:
            getter = getattr(self.engine, "variables_snapshot", None)
            if callable(getter):
                try:
                    snapshot = getter()
                except Exception:
                    snapshot = None
        self._break_release.clear()
        self.bridge.call_in_main(lambda: (
            self._update_variables(snapshot), self._set_break_ui(line)))
        self._break_release.wait()

    def _debug_paused_guard(self, label):
        """未在斷點暫停時攔截繼續/單步/步過（清單14D：按鈕雖
        停用，ScrollLock 等熱鍵仍可觸發，原顯示「單步執行…」
        誤導）。回傳 True 表示已攔截。"""
        if getattr(self, "_break_line", None) is None:
            self.status.configure(
                text="目前未在斷點暫停，%s無作用" % label)
            return True
        return False

    def debug_pause_toggle(self):
        """暫停/繼續（DIALOG 182 id1121「暫停[Pause]」，handler
        0x423f00 依狀態切換引擎暫停）。斷點暫停中按 Pause 視為
        繼續；未運行時無作用並明示，不做假暫停。"""
        if getattr(self, "_break_line", None) is not None:
            return self.debug_continue()
        engine = getattr(self, "engine", None)
        thread = getattr(self, "_run_thread", None)
        if engine is None or thread is None or not thread.is_alive():
            self.status.configure(text="目前未在調試運行，暫停無作用")
            return
        is_paused = getattr(engine, "is_paused", None)
        if callable(is_paused) and is_paused():
            resume = getattr(engine, "resume", None)
            if callable(resume):
                resume()
            self.status.configure(text="調試運行中…")
        else:
            pause = getattr(engine, "pause", None)
            if callable(pause):
                pause()
            self.status.configure(text="調試已暫停（再按 Pause 繼續）")

    def debug_continue(self):
        if self._debug_paused_guard("繼續"):
            return
        if self.engine is not None:
            resume = getattr(self.engine, "resume", None)
            if callable(resume):
                try:
                    resume()
                except Exception:
                    pass
        self._set_break_ui(None)
        self.status.configure(text="調試運行中…")
        self._sound_tip("pause")   # 一致性追加：斷點繼續音 300Hz
        self._break_release.set()

    def debug_step(self):
        if self._debug_paused_guard("單步"):
            return
        if self.engine is not None:
            step = getattr(self.engine, "step_once", None)
            if callable(step):
                try:
                    step()
                except Exception:
                    pass
            else:
                self._append_output("【提示】引擎未提供單步 API，改為繼續運行。")
                resume = getattr(self.engine, "resume", None)
                if callable(resume):
                    try:
                        resume()
                    except Exception:
                        pass
        self._set_break_ui(None)
        self.status.configure(text="單步執行…")
        self._break_release.set()

    def debug_step_over(self):
        """步過（Step14K D26）：子程序內部不停，回到同層下一句停。"""
        if self._debug_paused_guard("步過"):
            return
        if self.engine is not None:
            step = getattr(self.engine, "step_over", None)
            if callable(step):
                try:
                    step()
                except Exception:
                    pass
            else:
                self._append_output("【提示】引擎未提供步過 API，改為單步。")
                return self.debug_step()
        self._set_break_ui(None)
        self.status.configure(text="步過執行…")
        self._break_release.set()

    def syntax_check(self):
        if check_syntax is None:
            messagebox.showerror("語法檢查", "腳本引擎未載入。\n"
                                 + "\n".join(IMPORT_ERRORS), parent=self)
            return
        try:
            errors = check_syntax(self.get_code()) or []
        except Exception as exc:
            messagebox.showerror("語法檢查", "檢查失敗：%s" % exc, parent=self)
            return
        if not errors:
            # video2 底部腳本資訊原文（不跳對話框）
            self._syntax_ok = True
            self._set_info_text("您的腳本已經順利通過語法檢查")
            self._select_bottom(self._info_tab)
            self._append_output("您的腳本已經順利通過語法檢查")
            self.status.configure(text="您的腳本已經順利通過語法檢查")
            return
        self._syntax_ok = False
        self._set_info_text("\n".join(
            "第 %s 行：%s" % (line, msg) for line, msg in errors))
        for line, msg in errors:
            self._append_output("第 %s 行：%s" % (line, msg))
        self._select_bottom(self._out_tab)  # 調試資訊
        first = errors[0][0]
        self._switch_view("raw")
        self.code.mark_set("insert", "%s.0" % first)
        self.code.see("%s.0" % first)
        self.code.focus_set()
        messagebox.showwarning("語法檢查", "發現 %d 個問題，詳見調試資訊。"
                               % len(errors), parent=self)

    def find_replace(self, replace=True):
        if replace and self._debug_blocked("查找並替換"):
            return None
        win = tk.Toplevel(self)
        # STRING 32765 查找... / 32766 查找並替換...（MENU 214）
        win.title("查找並替換..." if replace else "查找...")
        win.configure(bg=COLOR_BG)
        win.transient(self)
        ttk.Label(win, text="查找：", font=FONT).grid(row=0, column=0, padx=8, pady=6, sticky="e")
        # 預設帶入目前選取文字/游標所在詞（舊版恆空白）
        find_var = tk.StringVar(value=self._selected_or_word())
        find_entry = ttk.Entry(win, textvariable=find_var, width=32,
                               font=FONT)
        find_entry.grid(row=0, column=1, padx=4, pady=6)
        ttk.Label(win, text="替換為：", font=FONT).grid(row=1, column=0, padx=8, pady=6, sticky="e")
        repl_var = tk.StringVar()
        repl_entry = ttk.Entry(win, textvariable=repl_var, width=32,
                               font=FONT)
        repl_entry.grid(row=1, column=1, padx=4, pady=6)

        def find_next():
            needle = find_var.get()
            if not needle:
                messagebox.showinfo("查找", "請先輸入要查找的內容。",
                                    parent=win)
                find_entry.focus_set()
                return
            self._switch_view("raw")
            idx = self.code.search(needle, "insert+1c", stopindex="end")
            if not idx:
                idx = self.code.search(needle, "1.0", stopindex="end")
            if idx:
                self.code.mark_set("insert", idx)
                self.code.tag_remove("sel", "1.0", "end")
                self.code.tag_add("sel", idx, "%s+%dc" % (idx, len(needle)))
                self.code.see(idx)
                self.code.focus_set()
            else:
                messagebox.showinfo("查找", "找不到「%s」。" % needle, parent=win)

        def replace_all():
            needle, repl = find_var.get(), repl_var.get()
            if not needle:
                messagebox.showinfo("替換", "請先輸入要查找的內容。",
                                    parent=win)
                find_entry.focus_set()
                return
            text = self.get_code()
            count = text.count(needle)
            if count:
                # 清單14D：全刪重插原遺失游標位置且復原粒度怪；
                # 保留游標行列並加 edit separator
                cursor = self.code.index("insert")
                self.code.edit_separator()
                self.code.delete("1.0", "end")
                self.code.insert("1.0", text.replace(needle, repl))
                self.code.edit_separator()
                try:
                    self.code.mark_set("insert", cursor)
                    self.code.see(cursor)
                except tk.TclError:
                    pass
                self._modified = True
                self._refresh_gutter()
                self._highlight()
                self._refresh_normal()
            messagebox.showinfo("替換", "共替換 %d 處。" % count, parent=win)

        if not replace:
            for widget in win.grid_slaves(row=1):
                widget.grid_remove()
        frame = ttk.Frame(win)
        frame.grid(row=2, column=0, columnspan=2, pady=8)
        find_btn = ttk.Button(frame, text="查找下一個", command=find_next)
        find_btn.pack(side="left", padx=4)
        buttons = [find_btn]
        if replace:
            repl_btn = ttk.Button(frame, text="全部替換",
                                  command=replace_all)
            repl_btn.pack(side="left", padx=4)
            buttons.append(repl_btn)
        close_btn = ttk.Button(frame, text="關閉", command=win.destroy)
        close_btn.pack(side="left", padx=4)
        buttons.append(close_btn)
        center_window(win, self)
        order = [find_entry] + ([repl_entry] if replace else []) + buttons
        _dialog_keys(win, order, focus=find_entry,
                     on_escape=win.destroy, on_return=find_next)
        find_entry.select_range(0, "end")
        return win

    # ------------------------------------------------ Step6 證據對齊功能
    # 普通視圖右鍵 MENU 158 / 行號區 MENU 139 / 原始檔案右鍵 MENU 214
    def _statement_menu(self, event, line, with_breakpoint):
        self.code.mark_set("insert", "%d.0" % line)
        menu = tk.Menu(self, tearoff=0)
        menu.add_command(label="語句下移", command=lambda: self.move_line(1))
        menu.add_command(label="語句上移", command=lambda: self.move_line(-1))
        # 語句刪除只刪點擊/焦點單行（原版無框選多刪）
        menu.add_command(label="語句刪除",
                         command=lambda: self.delete_line(line))
        menu.add_separator()
        if with_breakpoint:      # MENU 139
            menu.add_command(label="設置中斷點",
                             command=lambda: self.toggle_breakpoint(line))
            menu.add_separator()
        menu.add_command(label="剪下", command=lambda: self._cut_line(line))
        menu.add_command(label="複製", command=lambda: self._copy_line(line))
        menu.add_command(label="貼上", command=lambda: self._paste_line(line))
        menu.add_separator()
        menu.add_command(label="列印", command=self.print_script)
        menu.tk_popup(event.x_root, event.y_root)
        return "break"

    def _normal_context_menu(self, event):
        line = self._normal_line(event)
        if line > len(self._physical_lines()):
            self.set_insert_focus(line)  # 檔尾空列無語句選單
            return "break"
        return self._statement_menu(event, line, False)

    def _normal_gutter_menu(self, event):
        return self._statement_menu(
            event, self._gutter_event_line(event), True)

    def _raw_context_menu(self, event):
        """原始檔案右鍵照 MENU 214 順序與分隔線。"""
        menu = tk.Menu(self, tearoff=0)
        menu.add_command(label="選擇所有", command=self._select_all)
        menu.add_separator()
        menu.add_command(label="剪下", command=self._clip_cut)
        menu.add_command(label="複製", command=self._clip_copy)
        menu.add_command(label="貼上", command=self._clip_paste)
        menu.add_separator()
        menu.add_command(label="復原", command=self._undo)
        menu.add_command(label="重做", command=self._redo)
        menu.add_separator()
        menu.add_command(label="全部展開", command=self._expand_all)
        menu.add_command(label="全部折疊", command=self._fold_all)
        menu.add_separator()
        menu.add_command(label="批註", command=self.open_annotation)
        menu.add_command(label="查找", command=lambda: self.find_replace(False))
        menu.add_command(label="查找並替換",
                         command=lambda: self.find_replace(True))
        menu.add_separator()
        menu.add_command(label="列印", command=self.print_script)
        menu.tk_popup(event.x_root, event.y_root)
        return "break"

    def _select_all(self):
        self.code.tag_add("sel", "1.0", "end-1c")
        self.code.mark_set("insert", "1.0")
        self.code.focus_set()

    def _clip_copy(self):
        try:
            text = self.code.get("sel.first", "sel.last")
        except tk.TclError:
            text = self.code.get("%d.0" % self._current_line_no(),
                                 "%d.end" % self._current_line_no())
        self.clipboard_clear()
        self.clipboard_append(text)

    def _clip_cut(self):
        try:
            text = self.code.get("sel.first", "sel.last")
            self.code.delete("sel.first", "sel.last")
        except tk.TclError:
            line = self._current_line_no()
            text = self.code.get("%d.0" % line, "%d.end" % line)
            self.code.delete("%d.0" % line, "%d.0" % (line + 1))
        self.clipboard_clear()
        self.clipboard_append(text)
        self._after_line_edit(self._current_line_no(), "已剪下")

    def _clip_paste(self):
        try:
            text = self.clipboard_get()
        except tk.TclError:
            self.status.configure(text="剪貼簿是空的，無內容可貼上")
            return
        try:
            self.code.delete("sel.first", "sel.last")
        except tk.TclError:
            pass
        self.code.insert("insert", text)
        self._after_line_edit(self._current_line_no(), "已貼上")

    def _copy_line(self, line):
        self.clipboard_clear()
        self.clipboard_append(
            self.code.get("%d.0" % line, "%d.end" % line))

    def _cut_line(self, line):
        self._copy_line(line)
        self.code.mark_set("insert", "%d.0" % line)
        self.delete_line(line)

    def _paste_line(self, line):
        try:
            text = self.clipboard_get()
        except tk.TclError:
            self.status.configure(text="剪貼簿是空的，無內容可貼上")
            return
        if not text.strip():
            self.status.configure(text="剪貼簿是空的，無內容可貼上")
            return
        self.code.insert("%d.end" % line, "\n" + text.rstrip("\n"))
        self._after_line_edit(line + 1, "已貼上到第 %d 行之後" % line)

    def _undo(self):
        try:
            self.code.edit_undo()
            self.status.configure(text="已復原")
        except tk.TclError:
            self.status.configure(text="沒有可復原的編輯")
        self._refresh_gutter()
        self._schedule_highlight()
        self._schedule_normal()

    def _redo(self):
        try:
            self.code.edit_redo()
            self.status.configure(text="已重做")
        except tk.TclError:
            self.status.configure(text="沒有可重做的編輯")
        self._refresh_gutter()
        self._schedule_highlight()
        self._schedule_normal()

    def _expand_all(self):
        count = len(self._folded)
        for start in list(self._folded):
            self.toggle_fold(start)
        self.status.configure(
            text="已全部展開（%d 處）" % count if count
            else "目前沒有折疊的區塊")

    def _fold_all(self):
        count = 0
        for start in sorted(self._fold_starts()):
            if start not in self._folded:
                self.toggle_fold(start)
                count += 1
        self.status.configure(
            text="已全部折疊（%d 處）" % count if count
            else "沒有可折疊的區塊")

    def print_script(self, path=None):
        """列印（MENU 139/158/214）：Windows 用系統列印，降級存 txt。

        path 給定時直接寫該檔（供驗證）；回傳產生的檔案路徑或 None。
        """
        title = getattr(self.qscript, "description", "") or "未命名腳本"
        text = "%s\n%s\n\n%s\n" % (title, "=" * 40, self.get_code())
        if path is None:
            fd, path = tempfile.mkstemp(prefix="按鍵精靈列印_",
                                        suffix=".txt")
            os.close(fd)
        try:
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(text)
        except OSError as exc:
            messagebox.showerror("列印", "產生列印檔失敗：%s" % exc,
                                 parent=self)
            return None
        printed = False
        if os.name == "nt" and hasattr(os, "startfile"):
            try:
                os.startfile(path, "print")
                printed = True
            except OSError:
                printed = False
        self.status.configure(
            text="已送出列印：%s" % path if printed
            else "列印檔已存：%s（此系統無列印對話框）" % path)
        self._append_output("列印：%s" % path)
        return path

    # 跳轉到行 DIALOG 573：標籤「跳轉到行：」＋輸入框＋「Go」
    def goto_line(self, line):
        total = int(self.code.index("end-1c").split(".")[0])
        line = max(1, min(int(line), total))
        self.code.mark_set("insert", "%d.0" % line)
        self.code.see("%d.0" % line)
        if self._view_mode == "normal":
            self._refresh_normal()
            row = min(self._display_row_for(line),
                      len(self._normal_rows or [1]))
            self.normal.see("%d.0" % row)
        else:
            self.code.focus_set()
        self.status.configure(text="第 %d 行" % line)
        return line

    def _goto_line_event(self, _event=None):
        self.open_goto_line()
        return "break"

    def open_goto_line(self):
        win = tk.Toplevel(self)
        win.title("跳轉到行")
        win.configure(bg=COLOR_BG)
        win.transient(self)
        win.resizable(False, False)
        win.geometry("300x56")   # DIALOG 573 約187x48單位放大
        ttk.Label(win, text="跳轉到行：", font=FONT).pack(
            side="left", padx=(16, 4), pady=12)
        var = tk.StringVar(value=str(self._current_line_no()))
        entry = ttk.Entry(win, textvariable=var, width=12, font=FONT)
        entry.pack(side="left", pady=12)
        entry.focus_set()
        entry.select_range(0, "end")

        def go(_event=None):
            try:
                line = int(var.get().strip())
            except ValueError:
                messagebox.showerror("跳轉到行", "請輸入行號數字。",
                                     parent=win)
                return
            win.destroy()
            self.goto_line(line)

        ttk.Button(win, text="Go", width=4, command=go).pack(
            side="left", padx=(8, 16), pady=12)
        win.bind("<Return>", go)
        win.bind("<Escape>", lambda _e: win.destroy())
        center_window(win, self)
        win.grab_set()
        return win

    # 批註 DIALOG 375：內容/高亮/對所有腳本有效/清空內容/刪除批註/確定
    # 高亮色照 annotation.xml；對所有腳本有效存 qmacro.ini [QM9PythonAnnotation]
    # （原版儲存格式無證據，此為推定），未勾選僅本編輯器有效。
    def _load_annotations(self):
        parser = _read_config()
        _sec = QMACRO_CUSTOM_ANNOTATION_SECTION
        if parser.has_section(_sec):
            for key, color in parser.items(_sec):
                content = _annotation_content(key)
                if content and re.match(r"#[0-9a-fA-F]{6}$", color or ""):
                    self._annotations[content] = color
        self._apply_annotations()

    def _save_annotations_global(self):
        data = _config_data()
        for _sec in list(data):
            if _sec.lower() in ("annotation",
                                QMACRO_CUSTOM_ANNOTATION_SECTION.lower()):
                del data[_sec]
        if self._annotations:
            data[QMACRO_CUSTOM_ANNOTATION_SECTION] = {
                _annotation_key(c): color
                for c, color in self._annotations.items()}
        try:
            save_qmacro_ini(CONFIG_PATH, data)
        except OSError as exc:
            self._append_output("批註保存失敗：%s" % exc)

    def _apply_annotations(self):
        for tag in self.code.tag_names():
            if tag.startswith("annotation_"):
                self.code.tag_remove(tag, "1.0", "end")
        text = self.get_code()
        # Step14K D24/D10：annotation_spans 完整詞比對、字串/註釋內
        # 不標、長內容優先（原純子字串會半截上色）
        if annotation_spans is not None:
            spans = annotation_spans(text, self._annotations)
        else:
            spans = []
        tags = {}
        for start, end, color in spans:
            if color not in tags:
                tag = "annotation_%d" % len(tags)
                font = getattr(self, "_code_font", CODE_FONT)
                self.code.tag_configure(
                    tag, foreground=color,
                    font=(font[0], font[1], "bold"))
                tags[color] = tag
            self.code.tag_add(tags[color], "1.0+%dc" % start,
                              "1.0+%dc" % end)

    def set_annotation(self, content, color, global_=False):
        content = (content or "").strip()
        if not content:
            return False
        self._annotations[content] = color
        if global_:
            self._save_annotations_global()
        self._apply_annotations()
        self.status.configure(text="已批註「%s」高亮 %s" % (content, color))
        return True

    def delete_annotation(self, content):
        content = (content or "").strip()
        if content not in self._annotations:
            return False
        del self._annotations[content]
        data = _config_data()
        for _sec in list(data):
            if _sec.lower() in ("annotation",
                                QMACRO_CUSTOM_ANNOTATION_SECTION.lower()):
                for key in (_annotation_key(content), content):
                    data[_sec].pop(key, None)
                if not data[_sec]:
                    del data[_sec]
        try:
            save_qmacro_ini(CONFIG_PATH, data)
        except OSError:
            pass
        self._apply_annotations()
        self.status.configure(text="已刪除批註「%s」" % content)
        return True

    def _selected_or_word(self):
        try:
            text = self.code.get("sel.first", "sel.last").strip()
            if text:
                return text.splitlines()[0]
        except tk.TclError:
            pass
        line = self._current_line_no()
        text = self.code.get("%d.0" % line, "%d.end" % line)
        col = int(self.code.index("insert").split(".")[1])
        for found in re.finditer(r"[A-Za-z_][\w]*|[^\s\W]+", text):
            if found.start() <= col <= found.end():
                return found.group(0)
        return ""

    def open_annotation(self):
        # DIALOG 375（313x142）：內容大欄+右上高亮+底部三鈕
        win = tk.Toplevel(self)
        win.title("批註")
        win.configure(bg=COLOR_BG)
        win.transient(self)
        win.resizable(False, False)
        win.geometry("500x250")
        ttk.Label(win, text="內容：", font=FONT).grid(
            row=0, column=0, padx=(10, 4), pady=8, sticky="ne")
        content_text = tk.Text(win, width=34, height=6, font=FONT,
                               bg="white", relief="sunken", borderwidth=1)
        initial_content = self._selected_or_word()
        content_text.insert("1.0", initial_content)
        content_text.grid(row=0, column=1, rowspan=2, padx=(0, 0),
                          pady=8, sticky="nw")
        _ann_scroll = self._thin_scrollbar(
            win, command=content_text.yview)  # Step16 補捲軸
        content_text.configure(yscrollcommand=_ann_scroll.set)
        _ann_scroll.grid(row=0, column=2, rowspan=2, padx=(0, 6),
                         pady=8, sticky="ns")
        content_text.focus_set()
        ttk.Label(win, text="高亮：", font=FONT).grid(
            row=0, column=3, padx=4, pady=8, sticky="ne")
        # 已批註內容預載原高亮色（舊版恆第一色，確定會改色）
        existing_color = self._annotations.get(initial_content)
        color_name = next((name for name, color in ANNOTATION_COLORS
                           if color.lower()
                           == str(existing_color).lower()),
                          ANNOTATION_COLORS[0][0])
        color_var = tk.StringVar(value=color_name)
        swatch = tk.Label(win, text="    ",
                          bg=dict(ANNOTATION_COLORS)[color_name],
                          relief="ridge")
        swatch.grid(row=0, column=4, padx=(0, 10), pady=8, sticky="nw")
        combo = ttk.Combobox(
            win, textvariable=color_var, state="readonly", width=16,
            font=FONT, values=[name for name, _c in ANNOTATION_COLORS])
        combo.grid(row=1, column=3, columnspan=2, padx=4, pady=2, sticky="nw")

        def color_changed(_event=None):
            swatch.configure(bg=dict(ANNOTATION_COLORS)[color_var.get()])

        combo.bind("<<ComboboxSelected>>", color_changed)
        # annotation.xml 九色色票列（點選即選高亮）
        palette = ttk.Frame(win)
        palette.grid(row=2, column=1, columnspan=4, sticky="w", pady=2)
        for name, color in ANNOTATION_COLORS:
            cell = tk.Label(palette, text="  ", bg=color, relief="ridge",
                            cursor="hand2")
            cell.pack(side="left", padx=1)
            cell.bind("<Button-1>", lambda _e, n=name: (
                color_var.set(n), color_changed()))
            _Tooltip(cell, name)
        global_var = tk.BooleanVar(value=False)
        global_check = ttk.Checkbutton(win, text="對所有腳本有效",
                                       variable=global_var)
        global_check.grid(row=3, column=0, columnspan=2, padx=10,
                          pady=6, sticky="w")
        bar = ttk.Frame(win)
        bar.grid(row=4, column=0, columnspan=5, padx=10, pady=(2, 12),
                 sticky="ew")

        def content():
            return content_text.get("1.0", "end").strip()

        def confirm():
            if self.set_annotation(content(),
                                   dict(ANNOTATION_COLORS)[color_var.get()],
                                   global_var.get()):
                win.destroy()
            else:
                messagebox.showerror("批註", "內容不能為空。", parent=win)

        def clear_content():
            content_text.delete("1.0", "end")
            content_text.focus_set()

        def delete_ann():
            # 清單14D：批註不存在原也關窗靜默，使用者以為刪了
            if self.delete_annotation(content()):
                win.destroy()
            else:
                messagebox.showinfo(
                    "批註", "找不到內容「%s」的批註，未刪除。"
                    % content(), parent=win)

        clear_btn = ttk.Button(bar, text="清空內容", width=10,
                               command=clear_content)
        clear_btn.pack(side="left", padx=3)
        delete_btn = ttk.Button(bar, text="刪除批註", width=10,
                                command=delete_ann)
        delete_btn.pack(side="left", padx=3)
        ok_btn = ttk.Button(bar, text="確定", width=10, command=confirm)
        ok_btn.pack(side="right", padx=3)
        center_window(win, self)
        # DIALOG 375 底列序：對所有腳本有效/清空內容/刪除批註/確定
        _dialog_keys(win, [content_text, combo, global_check, clear_btn,
                           delete_btn, ok_btn],
                     focus=content_text, on_escape=win.destroy)
        content_text.tag_add("sel", "1.0", "end-1c")
        win.grab_set()
        return win

    # VB Script生成器 DIALOG 202：第一步四選項/第二步清單/第三步填寫/
    # 生成! >>/幫 助/確 定/放 棄，清單照 STRING 61937
    @staticmethod
    def vbs_generate(category, item, fill=""):
        """依生成器選擇產生插入文字；fill 為第三步填寫內容（可空）。"""
        item = (item or "").strip()
        if not item or item.startswith("="):
            return ""
        if item == "定義變數":
            return "Dim %s" % (fill.strip() or "變數名")
        if item == "定義陣列變數":
            return "Dim %s(%s)" % (fill.strip() or "陣列名", "10")
        # 清單格式「中文說明運算式」：取尾端括號內容；若括號前緊貼
        # 英文函數名（Len(x)）連函數名一起取；無括號取尾端英文名
        match = re.search(r"([A-Za-z]+)?\(([^()]*)\)\s*$", item)
        if match:
            expr = (match.group(1) or "") + "(" + match.group(2) + ")" \
                if match.group(1) else match.group(2)
        else:
            tail = re.search(r"([A-Za-z][A-Za-z0-9]*)\s*$", item)
            expr = tail.group(1) if tail else item
        if fill.strip():
            expr = fill.strip()
        return expr

    def open_vbs_generator(self):
        win = tk.Toplevel(self)
        win.title("VB Script生成器")
        win.configure(bg=COLOR_BG)
        win.transient(self)
        win.resizable(False, False)
        win.geometry("680x540")   # DIALOG 202 約278x229單位放大
        left = ttk.LabelFrame(win, text="第一步．您想做什麼？")
        left.grid(row=0, column=0, padx=(10, 4), pady=10, sticky="nsew")
        category_var = tk.StringVar(value="定義一個變數")
        for category in VBS_GENERATOR_ITEMS:
            ttk.Radiobutton(left, text=category, value=category,
                            variable=category_var,
                            command=lambda: refresh_items()).pack(
                                anchor="w", padx=8, pady=5)
        right = ttk.Frame(win)
        right.grid(row=0, column=1, padx=(4, 10), pady=10, sticky="nsew")
        ttk.Label(right, text="第二步．選擇具體的類型", font=FONT_BOLD).pack(
            anchor="w")
        _item_frame = ttk.Frame(right)
        _item_frame.pack(fill="x", pady=(2, 6))
        item_list = tk.Listbox(_item_frame, font=FONT, height=11, width=44,
                               bg="white")
        _item_scroll = self._thin_scrollbar(
            _item_frame, command=item_list.yview)  # Step16 補捲軸
        item_list.configure(yscrollcommand=_item_scroll.set)
        _item_scroll.pack(side="right", fill="y")
        item_list.pack(side="left", fill="both", expand=True)
        ttk.Label(right, text="第三步．如果下面有提示，請按兩下並填寫",
                  font=FONT_BOLD).pack(anchor="w")
        fill_var = tk.StringVar()
        ttk.Entry(right, textvariable=fill_var, width=42, font=FONT).pack(
            fill="x", pady=(2, 6))
        result_var = tk.StringVar()
        ttk.Entry(right, textvariable=result_var, width=42,
                  font=CODE_FONT).pack(fill="x")

        def refresh_items():
            item_list.delete(0, "end")
            for item in VBS_GENERATOR_ITEMS[category_var.get()]:
                item_list.insert("end", item)
            # 清單14D：切換分類原不清填寫/結果、不選第一項，
            # 確定會插入上一分類的舊運算式
            fill_var.set("")
            if item_list.size():
                item_list.selection_set(0)
                generate()
            else:
                result_var.set("")

        def selected_item():
            sel = item_list.curselection()
            return item_list.get(sel[0]) if sel else ""

        def generate(_event=None):
            if not selected_item():
                self.status.configure(
                    text="VB Script生成器：請先在第二步選擇類型")
            result = self.vbs_generate(category_var.get(), selected_item(),
                                       fill_var.get())
            result_var.set(result)
            return result

        def fill_from_item(_event=None):
            # 第三步：按兩下把範例運算式帶入填寫框供修改
            expr = self.vbs_generate(category_var.get(), selected_item())
            if expr:
                fill_var.set(expr)

        item_list.bind("<Double-1>", fill_from_item)
        item_list.bind("<<ListboxSelect>>", lambda _e: generate())
        ttk.Button(win, text="生成! >>", width=12, command=generate).grid(
            row=1, column=0, padx=10, pady=(0, 4), sticky="w")
        help_frame = ttk.LabelFrame(win, text="幫 助")
        help_frame.grid(row=2, column=0, columnspan=2, padx=10,
                        pady=4, sticky="ew")
        ttk.Label(help_frame, text=VBS_GENERATOR_HELP, font=FONT_SMALL,
                  justify="left", wraplength=560).pack(
                      anchor="w", padx=8, pady=6)
        bar = ttk.Frame(win)
        bar.grid(row=3, column=0, columnspan=2, pady=(4, 10))

        def confirm():
            text = result_var.get().strip() or generate()
            if not text:
                messagebox.showerror("VB Script生成器",
                                     "請先在第二步選擇具體的類型。",
                                     parent=win)
                return
            win.destroy()
            self._switch_view("raw")
            self.insert_code(text + "\n")

        ok_btn = ttk.Button(bar, text="確 定", width=12, command=confirm)
        ok_btn.pack(side="left", padx=6)
        cancel_btn = ttk.Button(bar, text="放 棄", width=12,
                                command=win.destroy)
        cancel_btn.pack(side="left", padx=6)
        refresh_items()
        if item_list.size():
            item_list.selection_set(0)
            generate()
        center_window(win, self)
        _dialog_keys(win, [item_list, ok_btn, cancel_btn],
                     focus=item_list, on_escape=win.destroy,
                     on_return=confirm)
        win.grab_set()
        return win

    # 錄製選項 MENU 159：記錄鍵盤操作/記錄滑鼠點擊/記錄滑鼠移動軌跡
    def _record_options_menu(self, event):
        menu = tk.Menu(self, tearoff=0)
        for key, label in (("keyboard", "記錄鍵盤操作"),
                           ("mouse_click", "記錄滑鼠點擊"),
                           ("mouse_move", "記錄滑鼠移動軌跡")):
            var = tk.BooleanVar(value=self._record_options[key])
            menu.add_checkbutton(
                label=label, variable=var,
                command=lambda k=key, v=var: self._record_options.__setitem__(
                    k, bool(v.get())))
        menu.tk_popup(event.x_root, event.y_root)
        return "break"

    def _apply_picker_points(self, points, current=None):
        """抓抓儲存點回填基本命令欄位（顯示值可直接插入）。

        points=[(序號,x,y,bgr)] 填入滑鼠移到/如果點/顏色下拉；
        current=(序號,x,y,bgr) 為剛抓到的點，直接設為欄位值，
        「插入→」隨即可插入 MoveTo / IfColor。
        """
        points = list(points or [])
        if current is not None and all(
                p[0] != current[0] for p in points):
            points.append(current)
            points.sort(key=lambda p: p[0])
        self._picker_points = points
        if not points:
            return
        self._ms_point.configure(values=[
            "P%d：X=%d Y=%d" % (i, x, y) for i, x, y, _b in points])
        self._ctl_point.configure(values=[
            "P%d：X=%d Y=%d" % (i, x, y) for i, x, y, _b in points])
        self._ctl_color.configure(values=[
            "P%d：%s" % (i, b) for i, _x, _y, b in points])
        chosen = current
        if chosen is None and getattr(self, "_ms_point_preset", False):
            chosen = points[0]   # ini 既有儲存點：選 P1 回填顯示
        if chosen is None:
            return
        index, x, y, bgr = chosen
        self._ms_point.set("P%d：X=%d Y=%d" % (index, x, y))
        self._ms_point_preset = False
        self._ctl_point.set("P%d：X=%d Y=%d" % (index, x, y))
        self._ctl_preset = False
        self._ctl_color_var.set("P%d：%s" % (index, bgr))
        if hasattr(self, "_gp_x"):
            self._gp_x.set(str(x))
            self._gp_y.set(str(y))
        if hasattr(self, "_fc_color"):
            self._fc_color.set(bgr)   # _left_entry 回傳 StringVar

    def _picker_point_captured(self, index, x, y, bgr, points=None):
        """抓抓抓點熱鍵存點後即時回呼：回填欄位並提示可插入。"""
        self._apply_picker_points(
            points, current=(int(index), int(x), int(y),
                             str(bgr).zfill(6)[-6:]))
        self.status.configure(
            text="抓抓已回填 P%d：X=%d Y=%d，滑鼠命令按「插入→」"
                 "即可插入 MoveTo %d,%d" % (index, x, y, x, y))

    def _point_combo_selected(self, event=None):
        """下拉選 P_n 時同步滑鼠/控制/顏色欄位到同一儲存點。"""
        widget = getattr(event, "widget", None)
        match = re.match(r"P(\d+)：", widget.get() if widget else "")
        if not match:
            return
        for point in getattr(self, "_picker_points", []):
            if point[0] == int(match.group(1)):
                self._apply_picker_points(self._picker_points,
                                          current=point)
                return

    def open_picker(self):
        win = PickerWindow(self, self.backend,
                           on_insert=self.insert_code,
                           on_point=self._picker_point_captured)
        # 開啟即把既有儲存點填入下拉（抓新點再即時回填）
        self._apply_picker_points(win.saved_points_list())
        return win

    def open_recorder(self):
        win = RecorderWindow(self, self.backend, on_done=self.insert_code)
        # 套用 MENU 159 勾選到錄製視窗選項（屬性存在才設定）
        for attr, key in (("opt_key", "keyboard"),
                          ("opt_mouse", "mouse_click"),
                          ("opt_move", "mouse_move")):
            var = getattr(win, attr, None)
            if var is not None:
                try:
                    var.set(self._record_options[key])
                except Exception:
                    pass
        return win

    def _close(self):
        if self._is_debugging() and not messagebox.askyesno(
                "腳本編輯器", "調試運行中，要停止調試並關閉編輯器嗎？",
                parent=self):
            return
        if self._is_debugging():
            self.stop_run(_beep=False)
        # 多分頁：每個未保存分頁逐一確認，取消則停在該分頁不關閉
        self._stash_current_tab()
        for index, tab in enumerate(list(self._tabs)):
            if not tab["modified"]:
                continue
            self._restore_tab(index)
            if not self._confirm_discard():
                return
            self._stash_current_tab()
        self._hide_completion()
        self.stop_run(_beep=False)
        self._save_qmacro_state()
        self.bridge.close()
        self.destroy()
