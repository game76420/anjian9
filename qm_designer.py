# -*- coding: utf-8 -*-
"""按鍵精靈9 Python 復刻版 Step7 — 界面設計器與運行表單

Step7：畫布右鍵照 MENU 473（剪下/複製/貼上/刪除/置於頂層/置於底層/
鎖定/解鎖）；鎖定控件不可拖曳/刪除（行為推定，選單文字照原文）。
（繁體中文、純 tkinter、原版 icon）。

Step6 照 DIALOG 266「自定義界面」核對：自定義界面區域
（界面最佳尺寸支援605X246像素,VB裡控件尺寸為9075x3690）、
保存/恢復默認/退出按鈕、底部提示原文；新設計預設尺寸 605x246。

設計資料存入腳本 [SetupUI] 的 QUI 欄位，為 JSON（本復刻格式，
與原版 OCX 界面不互通）：
    {"title": "腳本設置", "width": 420, "height": 320,
     "controls": [{"type": "label|input|button|radio|check|combo|group|picture",
                   "name": "變數名", "text": "標題", "value": "預設值",
                   "options": ["選項1", ...], "x": 10, "y": 10,
                   "w": 120, "h": 24}, ...]}

供主視窗整合的介面：
    has_design(qscript) -> bool
    show_setup_form(parent, qscript, values=None) -> dict | None
        彈出運行表單收集值；確定回傳 {控件名: 值, ...}，
        若使用者按了按鈕，另含 "_event": "按鈕名.Click"；取消回傳 None。
    prepare_run_code(qscript, values) -> str
        把表單值轉成賦值句放在腳本開頭；若 values 有 "_event" 且腳本定義了
        Event 按鈕名.Click，則改名為 Sub 並在尾端附加呼叫（引擎 Event
        僅註冊不自動觸發，故以此方式執行事件子程序）。
"""
import configparser
import copy
import json
import os
import re

import tkinter as tk
from tkinter import ttk, messagebox, filedialog

try:
    from qm_tools import FONT, FONT_SMALL, FONT_BOLD, COLOR_BG, center_window
except Exception:  # pragma: no cover
    FONT = ("微軟正黑體", 10)
    FONT_SMALL = ("微軟正黑體", 9)
    FONT_BOLD = ("微軟正黑體", 10, "bold")
    COLOR_BG = "#ece9d8"

    def center_window(win, parent=None):
        win.update_idletasks()
        x = (win.winfo_screenwidth() - win.winfo_width()) // 2
        y = (win.winfo_screenheight() - win.winfo_height()) // 2
        win.geometry("+%d+%d" % (max(0, x), max(0, y)))

try:
    from qm_icons import get_icon, set_window_icon
except Exception:
    def get_icon(name, master=None, scale=None):
        return None

    def set_window_icon(window, name="app"):
        return False

try:
    # Step16B：工具列提示原文表（STRING 33021-33035/33067/33068）
    from qm_help import DESIGNER_ALIGN_TIPS, dialog_keys as _dialog_keys
except Exception:  # pragma: no cover
    DESIGNER_ALIGN_TIPS = {}
    _dialog_keys = None

def _theme_color():
    """選取框色跟隨主視窗主題（qmacro.ini [QM9Python] theme）。"""
    try:
        from qm_script import (load_qmacro_ini,
                               migrate_legacy_qmacro_py, qmacro_get,
                               QMACRO_CUSTOM_SECTION)
        import sys as _sys
        base = os.path.dirname(os.path.abspath(_sys.executable)) \
            if getattr(_sys, "frozen", False) else \
            os.path.dirname(os.path.abspath(__file__))
        path = os.path.join(base, "qmacro.ini")
        migrate_legacy_qmacro_py(path)
        raw = str(qmacro_get(load_qmacro_ini(path),
                             QMACRO_CUSTOM_SECTION, "theme", "blue")
                  ).strip().lower()
        if raw in ("green", "綠", "綠色", "0"):
            return "#1faa59"
    except Exception:
        pass
    return "#2e7fb8"   # 主視窗預設藍

# 工具箱控件原版 icon 對映：bmp381（272x16）17 格 16px，第0格指標，
# 第1..16格依 command.xml 界面事件順序 Label/InputBox/Button/OptionBox/
# CheckBox/GroupBox/PictureBox/ComboBox/TabControl/Container/Timer/
# Slider/ProgressBar/ListBox/Hotkey/BrowseBox 切 qui_*.png
# （透明僅精確 (192,192,192) 色鍵）。舊對映 input 被註解吞掉且多格錯位。
_TOOL_ICONS = {name: ("qui_" + name, 1) for name in (
    "label", "input", "button", "radio", "check", "group", "picture",
    "combo", "tab", "container", "timer", "slider", "progress", "list",
    "hotkey", "browse")}


def _tool_icon(ctype, master=None):
    spec = _TOOL_ICONS.get(ctype)
    if not spec:
        return None
    img = get_icon(spec[0], master=master)
    if img is not None and spec[1] > 1:
        try:
            img = img.subsample(spec[1], spec[1])
        except Exception:
            pass
    return img


# 控件類型：中文名、預設大小、名稱前綴
# Step8 稽核：補齊 command.xml「界面事件」16 種控件中原缺的 8 種
# （TabControl 選項卡/Container 容器/Timer 定時器/Slider 滑塊/
#  ProgressBar 進度條/ListBox 列表框/Hotkey 熱鍵/BrowseBox 瀏覽框），
# 名稱前綴照 command.xml 事件範本（Form1.TabControl1.SelectChange 等）。
CONTROL_TYPES = {
    "label":   ("標籤", 100, 24, "Label"),
    "input":   ("輸入框", 160, 26, "InputBox"),
    "button":  ("按鈕", 100, 32, "Button"),
    "radio":   ("單選框", 120, 24, "OptionBox"),
    "check":   ("多選框", 120, 24, "CheckBox"),
    "group":   ("組合框", 220, 120, "GroupBox"),
    "picture": ("圖像", 140, 100, "PictureBox"),
    "combo":   ("下拉框", 160, 26, "ComboBox"),
    "tab":     ("選項卡", 260, 140, "TabControl"),
    "container": ("容器", 220, 120, "Container"),
    "timer":   ("計時器", 90, 24, "Timer"),
    "slider":  ("滑塊", 180, 28, "Slider"),
    "progress": ("進度條", 200, 22, "ProgressBar"),
    "list":    ("列表框", 160, 110, "ListBox"),
    "hotkey":  ("熱鍵", 140, 26, "Hotkey"),
    "browse":  ("瀏覽框", 220, 26, "BrowseBox"),
}

# DIALOG 266：界面最佳尺寸支援605X246像素
DEFAULT_DESIGN = {"title": "腳本設置", "width": 605, "height": 246,
                  "form_name": "Form1", "visible": "是", "enabled": "是",
                  "bg": "F0F0F0", "controls": []}

# Step14 工人H：video5_designer.mp4 逐控件屬性欄（f002-f063，秒數見清單4_H）
# 每型：基本區額外欄、其他區欄位 (key, 欄名, 種類, 預設)
# 種類 text/combo:選項/color/font；進度條影片未建立，預設為 VB 推定。
_FONT = "MS Sans Serif(8)"
_OTHER = {
    "label": [("fg", "文字顏色", "color", "000000"),
              ("bg", "背景顏色", "color", "F0F0F0"),
              ("font", "字體", "font", _FONT),
              ("bgstyle", "背景樣式", "combo:0-透明|1-不透明", "1-不透明"),
              ("autosize", "自動大小", "combo:是|否", "否")],
    "input": [("fg", "文字顏色", "color", "000000"),
              ("bg", "背景顏色", "color", "FFFFFF"),
              ("font", "字體", "font", _FONT),
              ("align", "文本對齊", "combo:0-左對齊|1-居中|2-右對齊", "0-左對齊"),
              ("password", "密碼", "combo:是|否", "否"),
              ("multiline", "多行輸入", "combo:是|否", "否")],
    "button": [("font", "字體", "font", _FONT)],
    "radio": [("bg", "背景顏色", "color", "F0F0F0"),
              ("font", "字體", "font", _FONT),
              ("checked", "選中", "combo:是|否", "否")],
    "check": [("bg", "背景顏色", "color", "F0F0F0"),
              ("font", "字體", "font", _FONT),
              ("checked", "選中", "combo:是|否", "否")],
    "group": [("fg", "文字顏色", "color", "000000"),
              ("bg", "背景顏色", "color", "F0F0F0"),
              ("font", "字體", "font", _FONT)],
    "picture": [],
    "combo": [("bg", "背景顏色", "color", "FFFFFF"),
              ("font", "字體", "font", _FONT),
              ("initial", "初始選項", "text", "-1")],
    "tab": [("font", "字體", "font", _FONT)],   # 選項區另列（見 _prop_layout）
    "container": [("fg", "文字顏色", "color", "000000"),
                  ("bg", "背景顏色", "color", "F0F0F0"),
                  ("font", "字體", "font", _FONT),
                  ("browse_style", "瀏覽樣式", "combo:0-文件|1-框架", "1-框架")],
    "timer": [("interval", "時間間隔", "text", "0")],
    "slider": [("max", "最大值", "text", "10"), ("min", "最小值", "text", "0"),
               ("pos", "位置", "text", "0"), ("freq", "滑動頻率", "text", "1"),
               ("direction", "方向", "combo:水準|垂直", "水準")],
    # 進度條：video5 未建立（f052 滑塊後 f053 直接選列表框），VB 預設推定
    "progress": [("max", "最大值", "text", "100"),
                 ("min", "最小值", "text", "0"),
                 ("pos", "位置", "text", "0")],
    "list": [("fg", "文字顏色", "color", "000000"),
             ("bg", "背景顏色", "color", "FFFFFF"),
             ("font", "字體", "font", _FONT)],
    "hotkey": [("fg", "文字顏色", "color", "000000"),
               ("bg", "背景顏色", "color", "FFFFFF"),
               ("font", "字體", "font", _FONT)],
    "browse": [("fg", "文字顏色", "color", "000000"),
               ("bg", "背景顏色", "color", "FFFFFF"),
               ("font", "字體", "font", _FONT),
               ("browse_style", "瀏覽樣式", "combo:0-文件|1-資料夾", "0-文件"),  # STRING 62364
               ("filter", "過濾條件", "text", "所有檔|*.*")],
}
# 基本區第三欄起（名稱/顯示/有效之後）：(key, 欄名)
_BASIC_EXTRA = {
    "label": ("text", "標題"), "button": ("text", "標題"),
    "radio": ("text", "標題"), "check": ("text", "標題"),
    "group": ("text", "標題"), "container": ("text", "標題"),
    "input": ("text", "文本"), "picture": ("value", "圖像路徑"),
    "combo": ("options", "選項列表"), "list": ("options", "選項列表"),
    "hotkey": ("value", "熱鍵"), "browse": ("value", "路徑"),
}


def default_props(ctype):
    """video5 屬性欄預設值 dict（不含名稱/位置）。"""
    return {key: default for key, _label, _kind, default
            in _OTHER.get(ctype, [])}


def prop_layout(ctype):
    """屬性樹分組：[(分組, [(key,欄名,種類),...]), ...] 照 video5 幀。"""
    if ctype == "form":
        return [("基本", [("name", "名稱", "text"),
                          ("visible", "顯示", "combo:是|否"),
                          ("enabled", "有效", "combo:是|否")]),
                ("位置", [("x", "左邊", "text"), ("y", "上邊", "text"),
                          ("w", "寬度", "text"), ("h", "高度", "text")]),
                ("其他", [("bg", "背景顏色", "color")])]
    basic = [("name", "名稱", "text"), ("visible", "顯示", "combo:是|否")]
    if ctype != "timer":      # Timer 基本只有名稱/有效（f048）
        basic.append(("enabled", "有效", "combo:是|否"))
    else:
        basic = [("name", "名稱", "text"), ("enabled", "有效", "combo:是|否")]
    if ctype in _BASIC_EXTRA:
        key, label = _BASIC_EXTRA[ctype]
        kind = "options" if key == "options" else "text"
        basic.append((key, label, kind))
    if ctype == "timer":      # 位置只有左邊/上邊/顯示順序（f048）
        pos = [("x", "左邊", "text"), ("y", "上邊", "text"),
               ("order", "顯示順序", "text")]
    else:
        pos = [("x", "左邊", "text"), ("y", "上邊", "text"),
               ("w", "寬度", "text"), ("h", "高度", "text"),
               ("order", "顯示順序", "text")]
    sections = [("基本", basic), ("位置", pos)]
    if ctype == "tab":        # 選項區在其他之前（f040）
        sections.append(("選項", [("page_name", "選項頁名", "text"),
                                  ("page_index", "選項頁號", "text"),
                                  ("page_count", "選項頁數", "text"),
                                  ("custom", "自定義", "text")]))
    other = [(k, label, kind) for k, label, kind, _d in _OTHER.get(ctype, [])]
    if other:
        sections.append(("其他", other))
    return sections


def _to_float(value, fallback=0.0):
    try:
        return float(value)
    except (TypeError, ValueError):
        return fallback


def _safe_color(value, fallback="F0F0F0"):
    """顏色正規化：非法值（手改 QUI）退回預設，不讓 tk 因
    invalid color name 整個表單崩潰（Linux 實測異常）。"""
    text = str(value or "").strip().lstrip("#").upper()
    return text if re.fullmatch(r"[0-9A-F]{6}", text) else fallback


def _parse_font(value, fallback=None):
    """字體屬性「MS Sans Serif(8)」-> (family, size)；解析失敗退回預設。"""
    match = re.match(r"^\s*(.+?)\s*\((\d+(?:\.\d+)?)\)\s*$",
                     str(value or ""))
    if not match:
        return fallback or FONT
    try:
        size = max(6, min(48, int(float(match.group(2)))))
    except ValueError:
        return fallback or FONT
    return (match.group(1), size)


def _filter_types(raw):
    """瀏覽框過濾條件「名稱|*.bmp;*.gif|所有檔|*.*」-> filetypes
    （STRING 62279 影像檔篩選格式；分號多副檔名拆 tuple）。"""
    parts = str(raw or "").split("|")
    out = []
    for i in range(0, len(parts) - 1, 2):
        patterns = tuple(p.strip() for p in parts[i + 1].split(";")
                         if p.strip())
        if parts[i].strip() and patterns:
            out.append((parts[i].strip(), patterns))
    return out or [("所有檔", "*.*")]


# ---------------------------------------------------------------- 設計資料
def _setupui(qscript):
    setupui = getattr(qscript, "setupui", None)
    if not isinstance(setupui, dict):
        try:
            qscript.setupui = {}
            setupui = qscript.setupui
        except Exception:
            setupui = {}
    return setupui


def parse_design(qscript):
    """從 qscript.setupui['QUI'] 解析設計；無/損壞回傳預設空設計。"""
    design = dict(DEFAULT_DESIGN)
    design["controls"] = []
    qui = str(_setupui(qscript).get("QUI", "") or "").strip()
    if not qui:
        return design
    try:
        data = json.loads(qui)
    except (ValueError, TypeError):
        return design
    if not isinstance(data, dict):
        return design
    design["title"] = str(data.get("title") or design["title"])
    for key in ("form_name", "visible", "enabled", "bg"):
        if data.get(key):
            design[key] = str(data[key])
    for key in ("width", "height"):
        try:
            # DIALOG 266 最佳尺寸 605X246 為上限（VB 9075x3690 twips）
            design[key] = max(16, min(DEFAULT_DESIGN[key],
                                      int(data.get(key) or design[key])))
        except (TypeError, ValueError):
            pass
    _controls = data.get("controls")
    if not isinstance(_controls, (list, tuple)):
        _controls = []  # 清單15C：手改 QUI controls 非清單原 TypeError 崩潰
    for ctrl in _controls:
        if not isinstance(ctrl, dict) or ctrl.get("type") not in CONTROL_TYPES:
            continue
        _opts = ctrl.get("options") or []
        if isinstance(_opts, str):   # 手改 QUI：字串以 | 分隔，不逐字拆
            _opts = [o for o in _opts.split("|") if o]
        elif not isinstance(_opts, (list, tuple)):
            _opts = []  # 清單15C：options 為數字/物件原崩潰或取鍵名冒充選項
        _val = ctrl.get("value", "")
        if isinstance(_val, (dict, list)):
            _val = ""
        item = {"type": ctrl["type"],
                "name": str(ctrl.get("name") or ""),
                "text": str(ctrl.get("text") or ""),
                "value": _val,
                "options": [str(o) for o in _opts]}
        for key, default in (("x", 10), ("y", 10), ("w", 120), ("h", 26)):
            try:
                item[key] = int(float(ctrl.get(key, default)))
            except (TypeError, ValueError, OverflowError):
                item[key] = default
        item["w"] = max(16, min(item["w"], design["width"]))
        item["h"] = max(16, min(item["h"], design["height"]))
        item["x"] = max(0, min(item["x"], design["width"] - item["w"]))
        item["y"] = max(0, min(item["y"], design["height"] - item["h"]))
        if ctrl.get("locked"):       # MENU 473 鎖定狀態須往返保留
            item["locked"] = 1
        for key in ("visible", "enabled", "bg"):
            if ctrl.get(key):
                item[key] = str(ctrl[key])
        # Step14H：屬性欄 props（文字顏色/字體/選中等）往返保留，缺值補預設
        props = default_props(ctrl["type"])
        if isinstance(ctrl.get("props"), dict):
            props.update({str(k): str(v)
                          for k, v in ctrl["props"].items()
                          if not isinstance(v, (dict, list, tuple))})
        if item.get("bg") and "bg" in props:
            props["bg"] = item["bg"]
        item["props"] = props
        if props.get("bg"):
            item["bg"] = props["bg"]
        # whatsnew 9.21 重名控件問題：讀回時同名自動改名，避免表單值互蓋
        # 名稱含非法字元/大小寫重名（VB 名稱不分大小寫，推定）同樣改名
        if not item["name"] or any(
                ch in item["name"] for ch in ' \t=<>+-*/\\&(),."') or any(
                c["name"].lower() == item["name"].lower()
                for c in design["controls"]):
            prefix = CONTROL_TYPES[item["type"]][3]
            index = 1
            while any(c["name"].lower() == ("%s%d" % (prefix, index)).lower()
                      for c in design["controls"]):
                index += 1
            item["name"] = "%s%d" % (prefix, index)
        design["controls"].append(item)
    return design


def has_design(qscript):
    return bool(parse_design(qscript)["controls"])


def _safe_dim(value, fallback):
    try:
        return max(16, int(float(value)))
    except (TypeError, ValueError, OverflowError):
        return fallback


def apply_design(qscript, design):
    """把設計寫回 qscript.setupui（QUI JSON）；無控件則清空。"""
    setupui = _setupui(qscript)
    if not isinstance(design, dict):
        return False  # 清單15C：非法 design 原靜默清空既有界面設計
    controls = design.get("controls")
    if controls is None:
        controls = []
    if not isinstance(controls, (list, tuple)) or any(
            not isinstance(c, dict) for c in controls):
        return False  # 同上：controls 損壞不覆寫原設計
    if not controls:
        # MENU 447 三種界面模式：0=OCX界面（範例自定義設置界面.Q）、
        # 1=使用按鍵精靈製作界面、2=沒有設置界面（66範例中65支）
        setupui["Type"] = "2"
        setupui["QUI"] = ""
        return True
    data = {"title": design.get("title") or "腳本設置",
            "form_name": design.get("form_name", "Form1"),
            "visible": design.get("visible", "是"),
            "enabled": design.get("enabled", "是"),
            "bg": design.get("bg", "F0F0F0"),
            "width": _safe_dim(design.get("width"), DEFAULT_DESIGN["width"]),
            "height": _safe_dim(design.get("height"),
                                DEFAULT_DESIGN["height"]),
            "controls": controls}
    setupui["Type"] = "1"
    setupui["QUI"] = json.dumps(data, ensure_ascii=False)
    return True


def _q_literal(value):
    # 清單7：表單布林值原轉 1/0、None 轉字串 "None" 寫入腳本；
    # Q語言/VBS 布林字面值為 True/False（command.ini [True]/[False]），
    # None 應為空字串。勾選框值回寫後腳本判斷 If x=True 才成立。
    if isinstance(value, bool):
        return "True" if value else "False"
    if value is None:
        return '""' 
    if isinstance(value, (int, float)):
        # NaN/Inf 不是 VBS 字面值，寫入會使整段腳本語法錯誤（推定退 0）
        if isinstance(value, float) and value != value or \
                isinstance(value, float) and value in (float("inf"),
                                                       float("-inf")):
            return "0"
        return repr(value)
    # 換行以 & vbCrLf & 串接，舊版原樣嵌入使賦值句斷行失效；
    # 單獨 \r 同樣串接 vbCr，不遺失
    if isinstance(value, (bytes, bytearray)):
        value = bytes(value).decode("utf-8", "replace")
    text = str(value).replace('"', '""')
    parts = re.split(r"(\r\n|\n|\r)", text)
    out = []
    for part in parts:
        if part in ("\r\n", "\n"):
            out.append("vbCrLf")
        elif part == "\r":
            out.append("vbCr")
        else:
            out.append('"%s"' % part)
    return " & ".join(out) if out else '""'


def form_values_to_code(values):
    """表單值 dict -> 腳本賦值句（跳過 _ 開頭的內部鍵與非法變數名）。"""
    lines = []
    if not isinstance(values, dict):
        return ""  # 清單15C：values 非 dict 原 AttributeError
    for name, value in values.items():
        if not isinstance(name, str):
            continue  # 非字串鍵原 startswith 崩潰
        if name.startswith("_"):
            continue
        if not re.fullmatch(r"[^\s=<>+\-*/\\&(),.\"]+", str(name)):
            continue
        if str(name)[0].isdigit() or str(name).lower() in (
                "if", "then", "else", "elseif", "end", "for", "next",
                "while", "wend", "do", "loop", "sub", "function", "event",
                "dim", "call", "goto", "rem", "select", "case", "exit",
                "true", "false", "and", "or", "not", "mod", "set", "let"):
            continue  # 關鍵字/數字開頭不可作變數名
        lines.append("%s = %s" % (name, _q_literal(value)))
    return "\n".join(lines)


def prepare_run_code(qscript, values):
    """組出可直接交給引擎的腳本：表單賦值 + 原腳本 + 按鈕事件呼叫。"""
    code = getattr(qscript, "script", "") or ""
    prefix = form_values_to_code(values)
    # 多事件（Form.Load＋Button.Click 等，command.xml 界面事件）依序執行；
    # _events 為清單，舊 _event 單值相容
    if not isinstance(values, dict):
        values = {}
    _ev = values.get("_events")
    events = list(_ev) if isinstance(_ev, (list, tuple)) else (
        [_ev] if _ev else [])  # 清單15C：_events 字串原逐字拆、事件永不命中
    if not events and values.get("_event"):
        events = [values["_event"]]
    suffix = ""
    for event in events:
      if event and "." in str(event):
        event = str(event)
        # _event 為「控件名.事件」；腳本範本為 Event Form1.控件名.事件
        # （設計器 _event_menu），舊版只比對 Event 控件名.事件永不命中
        btn, _, evt = event.rpartition(".")
        btn = btn.rpartition(".")[2] or btn
        pattern = re.compile(
            r"(?im)^(\s*)Event\s+(?:[^\s.]+\.)?%s\.%s(?=\s|$)"
            % (re.escape(btn), re.escape(evt)))
        match = pattern.search(code)
        if match:
            code = pattern.sub(r"\1Sub %s_%s" % (btn, evt), code, count=1)
            # 只換該事件區塊的 End Event，不可全域替換其他 Event
            tail = re.sub(r"(?im)^(\s*)End\s+Event\b", r"\1End Sub",
                          code[match.start():], count=1)
            code = code[:match.start()] + tail
            suffix += "\nCall %s_%s()" % (btn, evt)
    parts = [p for p in (prefix, code) if p]
    return "\n".join(parts) + suffix


# ---------------------------------------------------------------- 運行表單
# 清單9：設計器 Hotkey 控件擷取正規化（DIALOG 148 msctls_hotkey32
# 按鍵組合；顯示名與 qm_script.hotkey_name 一致可 round-trip）
_HOTKEY_KEYSYM_NAMES = {
    "Return": "Enter", "KP_Enter": "Enter", "Escape": "Esc",
    "Prior": "PageUp", "Next": "PageDown", "space": "Space",
    "BackSpace": "Backspace", "Delete": "Delete", "Insert": "Insert",
    "Caps_Lock": "CapsLock", "Num_Lock": "NumLock",
    "Scroll_Lock": "ScrollLock", "Pause": "Pause",
    "Print": "PrintScreen", "Sys_Req": "PrintScreen",
    "semicolon": ";", "equal": "=", "comma": ",", "minus": "-",
    "period": ".", "slash": "/", "grave": "`", "bracketleft": "[",
    "backslash": "\\", "bracketright": "]", "apostrophe": "'",
    "KP_Multiply": "Num*", "KP_Add": "Num+", "KP_Subtract": "Num-",
    "KP_Decimal": "Num.", "KP_Divide": "Num/",
}
_HOTKEY_MODIFIER_KEYSYMS = {"Shift_L", "Shift_R", "Control_L",
                            "Control_R", "Alt_L", "Alt_R",
                            "Super_L", "Super_R", "Meta_L", "Meta_R"}


def format_captured_hotkey(keysym, state=0):
    """tk keysym+state → 熱鍵顯示字串；修飾鍵本身回 None（等待主鍵），
    Backspace/Delete 無修飾鍵時回「無」（清除，推定：同
    HotkeyCapture ✕ 清除語意）；Esc 擷取為主鍵（清單19，舊版
    當清除）；Alt 認 0x8 與 Windows 0x20000。"""
    if not isinstance(keysym, str) or not keysym:
        return None  # 清單15C：keysym 非字串原 startswith 崩潰
    if keysym in _HOTKEY_MODIFIER_KEYSYMS:
        return None
    state = state or 0
    mods = []
    if state & 0x4:
        mods.append("Ctrl")
    if state & 0x8 or state & 0x20000:
        mods.append("Alt")
    if state & 0x1:
        mods.append("Shift")
    if keysym in ("BackSpace", "Delete") and not mods:
        return "無"
    if keysym.startswith("KP_") and keysym[3:].isdigit():
        name = "Num" + keysym[3:]
    elif len(keysym) == 1:
        name = keysym.upper()
    else:
        name = _HOTKEY_KEYSYM_NAMES.get(keysym, keysym)
    return "+".join(mods + [name])


class _SetupForm(tk.Toplevel):
    def __init__(self, parent, qscript, values=None):
        super().__init__(parent)
        self.design = parse_design(qscript)
        self.result = None
        self._vars = {}
        # command.xml Form.Load：窗體加載事件，確定時一併帶出執行
        # （原版即時觸發，表單確定帶出為推定近似，與其他事件一致）
        self._pending_event = "%s.Load" % self.design.get("form_name",
                                                          "Form1")
        self._pending_events = [self._pending_event]
        self._text_widgets = {}    # 多行輸入框（確定時同步，未失焦不遺失）
        self._initializing = True  # 建構期選取不觸發 SelectChange
        self.title(self.design["title"])
        _bg = "#" + _safe_color(self.design.get("bg"))
        try:
            self.configure(bg=_bg)  # 屬性面板背景顏色（舊版忽略）
        except tk.TclError:
            _bg = COLOR_BG
            self.configure(bg=COLOR_BG)
        self._form_bg = _bg
        set_window_icon(self)
        self._icon_refs = []
        self.transient(parent)
        self.resizable(False, False)
        body = tk.Frame(self, width=self.design["width"], bg=self._form_bg,
                        height=self.design["height"])
        body.pack(padx=8, pady=8)
        body.pack_propagate(False)
        values = values if isinstance(values, dict) else {}
        radio_groups = {}
        for ctrl in self.design["controls"]:
            self._place(body, ctrl, values, radio_groups)
        bar = ttk.Frame(self)
        bar.pack(pady=(0, 10))
        for text, icon_name, func in (("確定", "run", self._ok),
                                      ("取消", "stop", self._cancel)):
            img = get_icon(icon_name, master=self)
            if img is not None:
                self._icon_refs.append(img)
                ttk.Button(bar, text=text, width=12, image=img,
                           compound="left", command=func).pack(
                               side="left", padx=6)
            else:
                ttk.Button(bar, text=text, width=12, command=func).pack(
                    side="left", padx=6)
        self._initializing = False
        self.protocol("WM_DELETE_WINDOW", self._cancel)
        # 清單15C（預覽掛住根因）：原表單無 Esc、無預設焦點，modal
        # grab 後鍵盤完全無法離開；補 Esc 取消（同其他對話框慣例）。
        self.bind("<Escape>", lambda _e: self._cancel())
        center_window(self, parent)
        try:
            self.deiconify()
            self.lift()
            self.focus_set()
        except tk.TclError:
            pass
        try:
            self.grab_set()
        except tk.TclError:
            pass  # 視窗尚不可見時 grab 失敗不應使表單建立崩潰

    def _place(self, body, ctrl, values, radio_groups):
        ctype, name = ctrl["type"], ctrl["name"]
        if str(ctrl.get("visible", "是")) in ("否", "0", "False", "false"):
            # 隱藏控件不顯示，但值仍回傳供腳本使用（依控件型別推導預設：
            # 多選 checked、下拉 initial、滑塊 pos、選項卡 page_name、
            # 輸入框 text；舊版一律空字串使腳本判斷失效）
            _props = dict(default_props(ctype))
            if isinstance(ctrl.get("props"), dict):
                _props.update(ctrl["props"])
            if ctype == "radio":
                self._radio_vars = getattr(self, "_radio_vars", {})
                _rv = radio_groups.setdefault(
                    str(ctrl.get("value") or "default"),
                    tk.StringVar(value=""))
                if str(values.get(name, "")) in ("1", "True", "是") or (
                        name not in values
                        and str(_props.get("checked")) == "是"):
                    _rv.set(name)
                self._radio_vars[name] = _rv
            elif ctype == "check":
                _checked = (str(values[name]) not in
                            ("", "0", "False", "false", "否", "No")
                            if name in values
                            else str(_props.get("checked")) == "是")
                self._vars[name] = tk.BooleanVar(value=_checked)
            else:
                if name in values:
                    _default = values[name]
                elif ctype == "combo":
                    try:
                        _init = int(_props.get("initial", -1))
                    except (TypeError, ValueError):
                        _init = -1
                    _default = (ctrl["options"][_init]
                                if 0 <= _init < len(ctrl["options"]) else "")
                elif ctype in ("slider", "progress"):
                    _default = _props.get("pos", "0")
                elif ctype == "tab":
                    _default = _props.get("page_name") or (
                        ctrl["options"][0] if ctrl["options"] else "")
                elif ctype == "input":
                    _default = ctrl.get("value") or ctrl.get("text", "")
                elif ctype == "timer":
                    _default = _props.get("interval", "0")
                else:
                    _default = ctrl.get("value", "")
                self._vars[name] = tk.StringVar(value=str(_default))
            return
        x, y, w, h = ctrl["x"], ctrl["y"], ctrl["w"], ctrl["h"]
        default = values.get(name, ctrl.get("value", ""))
        props = dict(default_props(ctype))
        if isinstance(ctrl.get("props"), dict):
            props.update(ctrl["props"])
        _fg = "#" + _safe_color(props.get("fg"), "000000")
        _cbg = "#" + _safe_color(props.get("bg"))
        _font = _parse_font(props.get("font"))  # 字體屬性（STRING 62316）
        widget = None
        if ctype == "label":
            widget = tk.Label(body, text=ctrl["text"], font=_font, fg=_fg,
                              bg=self._form_bg if str(props.get(
                                  "bgstyle", "")).startswith("0") else _cbg,
                              anchor="w")
            widget.bind("<Button-1>",
                        lambda _e, n=name: self._note_event(n, "Click"))
        elif ctype == "input":
            if name not in values and not default:
                default = ctrl.get("text", "")   # 文本欄即預設內容（f010）
            var = tk.StringVar(value=str(default))
            self._vars[name] = var
            _justify = {"1": "center", "2": "right"}.get(  # STRING 62360
                str(props.get("align", "0"))[:1], "left")
            if str(props.get("multiline")) == "是":
                widget = tk.Text(body, font=_font, fg=_fg, bg=_cbg)
                widget.insert("1.0", str(default))
                self._text_widgets[name] = widget
                widget.bind("<FocusOut>", lambda _e, t=widget, v=var:
                            v.set(t.get("1.0", "end-1c")))
            else:
                widget = tk.Entry(body, textvariable=var, font=_font, fg=_fg,
                                  bg=_cbg, justify=_justify,
                                  show="*" if str(props.get(
                                      "password")) == "是" else "")
            widget.bind("<FocusOut>",
                        lambda _e, n=name: self._note_event(n, "Change"))
            widget.bind("<Return>",
                        lambda _e, n=name: self._note_event(n, "Change"))
        elif ctype == "button":
            widget = ttk.Button(body, text=ctrl["text"] or name,
                                command=lambda n=name: self._button(n))
        elif ctype == "check":
            # 已傳入值優先於 checked 預設（舊版 or 使傳入 0 仍被勾選）
            var = tk.BooleanVar(value=(
                str(default) not in ("", "0", "False", "false", "否", "No")
                if name in values else str(props.get("checked")) == "是"))
            self._vars[name] = var
            widget = ttk.Checkbutton(
                body, text=ctrl["text"], variable=var,
                command=lambda n=name: self._note_event(n, "Click"))
        elif ctype == "radio":
            # 同一 value 群組互斥；每個單選框以自身 name 回傳 1/0
            group_key = str(ctrl.get("value") or "default")
            if group_key not in radio_groups:
                radio_groups[group_key] = tk.StringVar(value="")
            var = radio_groups[group_key]
            if str(values.get(name, "")) in ("1", "True") or \
                    (name not in values and str(props.get("checked")) == "是"):
                var.set(name)
            self._radio_vars = getattr(self, "_radio_vars", {})
            self._radio_vars[name] = var
            widget = ttk.Radiobutton(
                body, text=ctrl["text"], variable=var, value=name,
                command=lambda n=name: self._note_event(n, "Click"))
        elif ctype == "combo":
            if name not in values:
                try:
                    _init = int(props.get("initial", -1))
                except (TypeError, ValueError):
                    _init = -1
                default = (ctrl["options"][_init] if 0 <= _init
                           < len(ctrl["options"]) else "")
            var = tk.StringVar(value=str(default))
            self._vars[name] = var
            widget = ttk.Combobox(body, textvariable=var, state="readonly",
                                  values=ctrl["options"], font=FONT)
            widget.bind("<<ComboboxSelected>>",
                        lambda _e, n=name: self._note_event(
                            n, "SelectChange"))
        elif ctype == "group":
            widget = ttk.LabelFrame(body, text=ctrl["text"])
        elif ctype == "picture":
            # PictureBox 圖像：預設值為圖片路徑時顯示原圖（PNG/GIF）
            img = None
            pic_path = str(default or "")
            if pic_path and os.path.isfile(pic_path):
                try:
                    img = tk.PhotoImage(master=self, file=pic_path)
                except Exception:
                    img = None
                    try:  # BMP（附件圖主格式）tk 不直接吃：轉 PPM
                        from qm_tools import _parse_bmp_simple
                        with open(pic_path, "rb") as _fh:
                            _w, _h, _data = _parse_bmp_simple(_fh.read())
                        # 清單15C：原逐像素 Python 迴圈，大 BMP 預覽
                        # 假死數秒至數十秒；切片賦值為 C 速度轉換。
                        _rgb = bytearray(len(_data))
                        _rgb[0::3] = _data[2::3]
                        _rgb[1::3] = _data[1::3]
                        _rgb[2::3] = _data[0::3]
                        img = tk.PhotoImage(
                            master=self,
                            data=b"P6\n%d %d\n255\n" % (_w, _h)
                            + bytes(_rgb))
                    except Exception:
                        img = None
                if img is not None:
                    # 大圖縮至控件尺寸附近，避免原圖撐爆表單/記憶體
                    _sx = max(1, img.width() // max(1, ctrl["w"]))
                    _sy = max(1, img.height() // max(1, ctrl["h"]))
                    if max(_sx, _sy) > 1:
                        img = img.subsample(max(_sx, _sy), max(_sx, _sy))
                    self._icon_refs.append(img)
            if img is not None:
                widget = tk.Label(body, image=img, bg="white",
                                  relief="sunken", borderwidth=1)
            else:
                widget = tk.Label(body, text=ctrl["text"] or "（圖像）",
                                  font=FONT_SMALL, bg="white",
                                  relief="sunken", borderwidth=1)
            widget.bind("<Button-1>",
                        lambda _e, n=name: self._note_event(n, "Click"))
        elif ctype == "tab":
            var = tk.StringVar(value=str(default))
            self._vars[name] = var
            widget = ttk.Notebook(body)
            for opt in ctrl["options"] or ["選項1"]:
                page = ttk.Frame(widget)
                widget.add(page, text=opt)
            _pages = ctrl["options"] or ["選項1"]
            if str(default) in _pages:
                widget.select(_pages.index(str(default)))
                var.set(str(default))
            else:
                # 選項頁號屬性（STRING 62336 Tab 活動頁號）
                try:
                    _pi = int(props.get("page_index", 0))
                except (TypeError, ValueError):
                    _pi = 0
                _pi = max(0, min(_pi, len(_pages) - 1))
                widget.select(_pi)
                var.set(_pages[_pi])
            # 建構選取的 TabChanged 為佇列延遲事件，首次忽略，
            # 否則未操作就帶出 SelectChange 偽事件（Linux 實測）
            _tab_seen = [False]
            def _tab_changed(_e, nb=widget, v=var, n=name,
                             seen=_tab_seen):
                v.set(nb.tab(nb.select(), "text"))
                if seen[0]:
                    self._note_event(n, "SelectChange")
            widget.bind("<<NotebookTabChanged>>", _tab_changed)
            widget.after(50, lambda seen=_tab_seen:
                         seen.__setitem__(0, True))
        elif ctype == "container":
            widget = ttk.Frame(body, relief="groove", borderwidth=1)
        elif ctype == "timer":
            # 定時器在設置表單僅顯示週期（事件於腳本運行時觸發，推定）
            widget = ttk.Label(body, text="定時器 %sms" % (
                props.get("interval") or default or "0"),
                               font=FONT_SMALL)
        elif ctype == "slider":
            _min = _to_float(props.get("min"), 0)
            _max = _to_float(props.get("max"), 10)
            if _max < _min:
                _min, _max = _max, _min
            _pos = _to_float(default if str(default) != ""
                             else props.get("pos"), _min)
            var = tk.DoubleVar(value=max(_min, min(_max, _pos)))
            self._vars[name] = var
            # 滑動頻率 TickFrequency（STRING 62357）-> resolution
            _freq = abs(_to_float(props.get("freq"), 1)) or 1
            widget = tk.Scale(body, from_=_min, to=_max, variable=var, showvalue=False,
                               resolution=_freq,
                               orient="vertical" if str(props.get(
                                   "direction")) == "垂直" else "horizontal")
            widget.bind("<ButtonRelease-1>",
                        lambda _e, n=name: self._note_event(n, "Slide"))
        elif ctype == "progress":
            _lo = _to_float(props.get("min"), 0)
            _hi = _to_float(props.get("max"), 100)
            _pos = _to_float(default if str(default) != ""
                             else props.get("pos"), _lo)
            widget = ttk.Progressbar(
                body, maximum=max(1.0, _hi - _lo),
                value=max(0.0, min(max(1.0, _hi - _lo), _pos - _lo)))
            self._vars[name] = tk.StringVar(value=str(
                int(_pos) if float(_pos).is_integer() else _pos))
        elif ctype == "list":
            var = tk.StringVar(value=str(default))
            self._vars[name] = var
            widget = tk.Listbox(body, font=FONT, exportselection=False)
            for opt in ctrl["options"] or []:
                widget.insert("end", opt)
            if str(default) in (ctrl["options"] or []):
                widget.selection_set(
                    (ctrl["options"] or []).index(str(default)))
            widget.bind("<<ListboxSelect>>",
                        lambda _e, lb=widget, v=var: v.set(
                            lb.get(lb.curselection()[0])
                            if lb.curselection() else ""))
            widget.bind("<Double-Button-1>",
                        lambda _e, n=name: self._note_event(n, "DblClick"))
        elif ctype == "hotkey":
            var = tk.StringVar(value=str(default))
            self._vars[name] = var
            widget = ttk.Entry(body, textvariable=var, font=FONT)
            # Hotkey 熱鍵控件：點入後按鍵直接擷取鍵名（同 DIALOG 148 HotKey）
            widget.bind("<KeyPress>",
                        lambda e, v=var, n=name: self._capture_hotkey(
                            e, v, n))
        elif ctype == "browse":
            var = tk.StringVar(value=str(default))
            self._vars[name] = var
            widget = ttk.Frame(body)
            def _browse(v=var, props=props):
                if str(props.get("browse_style", "")).startswith("1"):
                    picked = filedialog.askdirectory(
                        parent=self, title="瀏覽框")
                else:
                    picked = filedialog.askopenfilename(
                        parent=self, title="瀏覽框",
                        filetypes=_filter_types(props.get("filter")))
                if picked:
                    v.set(picked)
            ttk.Button(widget, text="瀏覽...", width=8,
                       command=_browse).pack(
                side="right")
            ttk.Entry(widget, textvariable=var, font=FONT).pack(
                side="left", fill="x", expand=True)
        if widget is not None:
            widget.place(x=x, y=y, width=w, height=h)
            if str(ctrl.get("enabled", "是")) in ("否", "0", "False", "false"):
                # 有效=否（STRING 62316 Enabled）：容器型控件（瀏覽框
                # Frame）本身無 state，須遞迴停用子控件，否則瀏覽鈕
                # 仍可按（Linux 實測異常）
                _stack = [widget]
                while _stack:
                    _w = _stack.pop()
                    try:
                        _w.configure(state="disabled")
                    except tk.TclError:
                        pass
                    _stack.extend(_w.winfo_children())
            # 無 var 的控件（標籤/按鈕/組合框/容器/定時器/進度條/圖像）
            # 也回傳預設值，腳本引用控件名不落空
            if name not in self._vars and ctype != "radio":
                self._vars[name] = tk.StringVar(
                    value=str(values.get(name, ctrl.get("value", ""))))

    def _note_event(self, name, event):
        """記錄界面事件（command.xml：Click/Change/SelectChange/Slide/
        DblClick/Hotkey）；表單確定時以 _event 帶出供 prepare_run_code
        執行對應 Event 子程序（原版即時觸發為推定近似）。"""
        if getattr(self, "_initializing", False):
            return  # 建構期程式選取不算使用者事件
        self._pending_event = "%s.%s" % (name, event)
        if self._pending_event not in self._pending_events:
            self._pending_events.append(self._pending_event)

    def _capture_hotkey(self, event, var, name):
        text = format_captured_hotkey(event.keysym, event.state)
        if text is not None:
            var.set(text)
            self._note_event(name, "Hotkey")
        return "break"
    def _collect(self):
        # 多行輸入未失焦直接按確定：先同步 Text 內容（舊版遺失編輯）
        for _name, _text in getattr(self, "_text_widgets", {}).items():
            try:
                self._vars[_name].set(_text.get("1.0", "end-1c"))
            except Exception:
                pass
        result = {}
        for name, var in self._vars.items():
            value = var.get()
            # 布林保持 True/False（_q_literal 寫 True，腳本 If x=True
            # 才成立；舊版轉 1/0 與 VBS True=-1 不等）
            if isinstance(value, float) and value.is_integer():
                value = int(value)
            result[name] = value
        for name, var in getattr(self, "_radio_vars", {}).items():
            result[name] = var.get() == name
        return result

    def _ok(self):
        self.result = self._collect()
        if self._pending_event:
            self.result["_event"] = self._pending_event
        if getattr(self, "_pending_events", None):
            self.result["_events"] = list(self._pending_events)
        self.destroy()

    def _button(self, name):
        self._note_event(name, "Click")
        self._ok()

    def _cancel(self):
        self.result = None
        self.destroy()


def show_setup_form(parent, qscript, values=None):
    """彈出界面設計表單（模態）。回傳值 dict 或 None（取消/無設計）。"""
    if not has_design(qscript):
        return None
    # 清單15C：parent 為 None/已銷毀原 AttributeError/TclError；
    # parent 不可見（withdrawn）時 transient 表單跟著不可見，
    # modal grab 使整個程式像掛住——改以無 parent 建立並置前。
    try:
        _ok_parent = parent is not None and parent.winfo_exists() \
            and parent.winfo_viewable()
    except Exception:
        _ok_parent = False
    form = _SetupForm(parent if _ok_parent else None, qscript, values)
    form.wait_window(form)
    return form.result


# ---------------------------------------------------------------- 設計器面板
class DesignerPanel(tk.Frame):  # Step13 tk.Frame 以照原圖底色/扁平按鈕
    """界面設計器：左工具箱、中畫布（點放/拖曳）、右屬性。

    on_change() 在設計變更時呼叫（供編輯器標記未保存）。
    """

    def __init__(self, parent, qscript, on_change=None, on_exit=None,
                 fit_scale=False):
        super().__init__(parent)
        self.qscript = qscript
        self.on_change = on_change
        self.on_exit = on_exit
        self.design = parse_design(qscript)
        self._pending_type = None
        self._previewing = False     # 清單15C：預覽 modal 重入守衛
        self._selected = None        # controls 索引（主選取）
        self._selected_set = set()   # Shift 多選（對齊/等寬/間距用）
        self._drag = None            # (索引, dx, dy)
        self._clipboard = None       # MENU 473 剪下/複製/貼上
        self._history = []
        self._future = []
        self._help_type = "input"
        self._fit_scale = fit_scale  # 編輯器內啟用；單獨面板維持1:1
        self._scale = 1.0
        self._build()
        self._redraw()

    # ---------- 版面（Step13 照原版截圖 designer_original_chang.png）
    _OX, _OY = 30, 28          # 畫布內窗體左上偏移（標尺區）
    _EN = {"form": "Form", "label": "Label", "input": "InputBox",
           "button": "Button", "radio": "OptionBox", "check": "CheckBox",  # command.xml 界面事件
           "group": "GroupBox", "picture": "PictureBox",
           "combo": "ComboBox", "tab": "TabControl",
           "container": "Container", "timer": "Timer", "slider": "Slider",
           "progress": "ProgressBar", "list": "ListBox",
           "hotkey": "Hotkey", "browse": "BrowseBox"}
    # video5 底部幫助標題中文（f005-f063；與工具箱名不同者照原版）
    _HELP_ZH = {"form": "窗體", "label": "標籤", "input": "輸入框",
                "button": "按鈕", "radio": "單選框", "check": "多選框",
                "group": "下拉式列表方塊", "picture": "圖像",
                "combo": "下拉清單", "tab": "選項卡", "container": "容器",
                "timer": "計時器", "slider": "滑塊", "progress": "進度條",
                "list": "清單方塊", "hotkey": "熱鍵", "browse": "瀏覽框"}
    # command.xml 界面事件（GroupBox/Container/ProgressBar/BrowseBox 無事件）
    _EVENTS = {"form": ["Load"], "label": ["Click"], "input": ["Change"],
               "button": ["Click"], "radio": ["Click"], "check": ["Click"],
               "group": [], "picture": ["Click"], "combo": ["SelectChange"],
               "tab": ["SelectChange"], "container": [], "timer": ["Timer"],
               "slider": ["Slide"], "progress": [], "list": ["DblClick"],
               "hotkey": ["Hotkey"], "browse": []}
    # bmp381 第0格指針原圖（192 色鍵透明），內嵌避免新增圖檔
    _POINTER_B64 = ("iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAYAAAAf8/9hAAAA4klEQVR4nK2SMW7CQBBFH8F245YlLoMiXLigoNjSpe/mi+wJfBK3QSu5JQkNQjvGxVKkAWkd2SS/nBk9/fn68N+qqsrPuX8JDcuynAwJAvJ8i9Z6EiQKDZV6ZbcDEfFt2y5mO0iSGOccWZaRpumvTsKAOME5QUR422wARiFBgPQ9zjlEhF56lFKjkGAGl8sZkR8Hh8PH/coDD5kEAd9fJ7quw1pLEsdch2E0yOALx88j1tqF1nuuw0Bd19PLdd9EY4wH/Hq9mtXOB+Xbdw/4pmmegxhjfBQtfVEUz7sA/gwY1Q1FnVxveqqPbwAAAABJRU5ErkJggg==")

    # Step15-A 量測 designer_original_chang.png（1280x908，125% DPI）
    # 與 video5 f002（1290x918，整體右移10px，欄寬一致）：
    # rail 85、工具箱 132（x89-221）、畫布窗格 779（221-1000）、
    # 屬性 271（1000-1271，名稱欄約145/值欄約126）、預覽列高40、
    # 工具箱列高約25、表單顯示766x315（605x246 的125%）、
    # 幫助標題高31、幫助內容高177、灰框高約93、事件列高26。
    # 以下欄寬照量測像素；列高/幫助高除以1.25取邏輯值，
    # 使 1057x762 與 1280x800 工具箱17項皆完整不截斷。
    _TOOLBOX_W = 132
    _PROPS_W = 271

    def _header(self, parent, text, height=32, padx=6):
        bar = tk.Frame(parent, bg="#e9e9e9", height=height,
                       highlightthickness=1, highlightbackground="#c6c6c6")
        bar.pack_propagate(False)
        tk.Label(bar, text=text, font=("微軟正黑體", 9, "bold"),
                 bg="#e9e9e9", anchor="w").pack(side="left", padx=padx,
                                                pady=2)
        return bar

    def _bind_wheel(self, widget, canvas, recursive=True):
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

    def _build(self):
        self.configure(bg="#f0f0f0")
        self._icon_refs = []
        self._prop_vars = {}
        self._scale = 1.0        # 畫布顯示縮放（邏輯605x246不變）
        self.title_var = tk.StringVar(value=self.design["title"])
        self.columnconfigure(0, weight=0, minsize=self._TOOLBOX_W)
        self.columnconfigure(1, weight=1, minsize=320)
        self.columnconfigure(2, weight=0, minsize=self._PROPS_W)
        self.rowconfigure(1, weight=1)
        # ---- 左：工具箱（標題列與頂部工具列同高）
        self._header(self, "工具箱").grid(row=0, column=0, sticky="ew")
        toolbox = tk.Frame(self, bg="white", width=self._TOOLBOX_W,
                           highlightthickness=1, highlightbackground="#c6c6c6")
        toolbox.grid(row=1, column=0, sticky="nsew")
        toolbox.pack_propagate(False)
        # Step16：工具箱改 Canvas 捲動（小視窗高不足時 18 項不裁切），
        # 捲軸先 pack 保留寬度，否則 expand canvas 佔滿擠掉捲軸。
        self._tool_canvas = tk.Canvas(toolbox, bg="white",
                                      highlightthickness=0,
                                      yscrollincrement=25)
        self._tool_scroll = ttk.Scrollbar(
            toolbox, orient="vertical", command=self._tool_canvas.yview)
        self._tool_canvas.configure(yscrollcommand=self._tool_scroll.set)
        self._tool_scroll.pack(side="right", fill="y")
        self._tool_canvas.pack(side="left", fill="both", expand=True)
        _tool_inner = tk.Frame(self._tool_canvas, bg="white")
        self._tool_inner = _tool_inner
        _tool_win = self._tool_canvas.create_window(
            (0, 0), window=_tool_inner, anchor="nw")
        def _tool_configured(_e=None):
            # Step16：內容溢出才顯示捲軸（正常高度不佔工具箱寬）；
            # re-pack 用 before=canvas 保持先保留寬度，不被擠掉。
            total = max(_tool_inner.winfo_reqheight(), 1)
            self._tool_canvas.configure(
                scrollregion=(0, 0,
                              max(self._tool_canvas.winfo_width(), 1),
                              total))
            overflow = total > self._tool_canvas.winfo_height() + 2
            if overflow and not self._tool_scroll.winfo_manager():
                self._tool_scroll.pack(side="right", fill="y",
                                       before=self._tool_canvas)
            elif not overflow and self._tool_scroll.winfo_manager():
                self._tool_scroll.pack_forget()
                self._tool_canvas.yview_moveto(0)
        self._tool_configured = _tool_configured
        _tool_inner.bind("<Configure>", _tool_configured)
        self._tool_canvas.bind(
            "<Configure>",
            lambda e: (self._tool_canvas.itemconfigure(_tool_win,
                                                       width=e.width),
                       _tool_configured()))
        self._toolbox = toolbox
        self._tool_buttons = {}
        try:
            pointer = tk.PhotoImage(master=self, data=self._POINTER_B64)
        except Exception:
            pointer = None
        tools = [(None, "指針", pointer)] + [
            (t, CONTROL_TYPES[t][0], _tool_icon(t, master=self))
            for t in CONTROL_TYPES]
        for ctype, label, img in tools:
            if img is not None:
                self._icon_refs.append(img)
            btn = tk.Button(_tool_inner, text=" " + label, image=img or "",
                            compound="left", anchor="w", relief="flat",
                            borderwidth=0, highlightthickness=0,
                            bg="white", activebackground="#cce8ff",
                            font=FONT_SMALL, padx=8, pady=0, cursor="hand2",
                            command=lambda t=ctype: self._pick_tool(t))
            btn.pack(fill="x")
            if ctype:
                btn.bind("<Double-Button-1>",
                         lambda _e, t=ctype: self._add_control(t, 20, 20))
                btn.bind("<Enter>", lambda _e, t=ctype: self._update_help(t))
            self._tool_buttons[ctype] = btn
        self._bind_wheel(_tool_inner, self._tool_canvas)
        self._bind_wheel(self._tool_canvas, self._tool_canvas,
                         recursive=False)
        # ---- 頂部工具列：預覽/設置界面＋編輯工具（照原圖順序）
        top = tk.Frame(self, bg="#f5f5f5", height=32,
                       highlightthickness=1, highlightbackground="#c6c6c6")
        top.pack_propagate(False)
        top.grid(row=0, column=1, columnspan=2, sticky="ew")
        run_img = get_icon("run", master=self)
        if run_img is not None:
            self._icon_refs.append(run_img)
        _preview_btn = tk.Button(
            top, text="預覽", image=run_img or "", compound="left",
            relief="flat", bg="#f5f5f5", font=FONT_SMALL, padx=6,
            command=self.preview)
        _preview_btn.pack(side="left", pady=1)
        # Step16B：STRING 33032 預覽 / 33033 設置界面提示
        _preview_btn.bind(
            "<Enter>", lambda _e: self._tip(
                DESIGNER_ALIGN_TIPS.get("preview", "預覽")))
        self._setup_var = tk.BooleanVar(value=True)
        _setup_check = tk.Checkbutton(
            top, text="設置界面", variable=self._setup_var,
            bg="#f5f5f5", font=FONT_SMALL, relief="flat",
            command=self._setup_toggled)
        _setup_check.pack(side="left", padx=4)
        _setup_check.bind(
            "<Enter>", lambda _e: self._tip(
                DESIGNER_ALIGN_TIPS.get("setup", "設置界面")))
        self._align_btns = []

        def sep():
            tk.Frame(top, width=1, bg="#c6c6c6").pack(
                side="left", fill="y", padx=5, pady=3)

        def icon_btn(name, tip, func):
            img = get_icon(name, master=self)
            if img is not None:
                self._icon_refs.append(img)
            btn = tk.Button(top, image=img or "", text="" if img else tip[:1],
                            relief="flat", bg="#f5f5f5", padx=3, pady=1,
                            command=func)
            btn.pack(side="left")
            btn.bind("<Enter>", lambda _e, t=tip: self._tip(t))
            return btn
        sep()
        # Step16B：STRING 33035 刪除提示原文
        self._btn_delete = icon_btn(
            "side_delete",
            DESIGNER_ALIGN_TIPS.get("delete", "刪除選取控件"),
            self._delete_selected)
        sep()
        self._btn_cut = icon_btn("side_cut", "剪下", self.cut_selected)
        self._btn_copy = icon_btn("side_copy", "複製", self.copy_selected)
        self._btn_paste = icon_btn("side_paste", "貼上",
                                   lambda: self.paste_control())
        sep()
        self._btn_undo = icon_btn("side_undo", "撤銷", self._undo)
        self._btn_redo = icon_btn("side_redo", "重做", self._redo)
        sep()
        # 對齊組（原圖灰色小圖示）：左/居中/右/頂端/中間/底部。
        # Step16B 提示照 STRING 33021/33068/33022/33023/33067/33024
        # 原文（短提示+狀態說明），舊版自創「水平置中對齊/上對齊」。
        for kind in ("left", "hcenter", "right", "top", "vcenter",
                     "bottom"):
            self._align_btn(top, kind,
                            DESIGNER_ALIGN_TIPS.get(kind, kind),
                            lambda k=kind: self._align(k))
        sep()
        # 同樣寬度/高度/寬度和高度（STRING 33025/33026/33027）
        for kind in ("eqw", "eqh", "eqboth"):
            self._align_btn(top, kind,
                            DESIGNER_ALIGN_TIPS.get(kind, kind),
                            lambda k=kind: self._align(k))
        sep()
        # 水準居中/垂直居中（STRING 33028/33029；與第一組置中鈕
        # 同功能、提示原文不同，依 STRING 群組推定對映）
        for kind, tip_key in (("hcenter", "hcenter2"),
                              ("vcenter", "vcenter2")):
            self._align_btn(top, kind,
                            DESIGNER_ALIGN_TIPS.get(tip_key, kind),
                            lambda k=kind: self._align(k))
        sep()
        # 水準/垂直等距放置（STRING 33030/33031）
        for kind in ("hspace", "vspace"):
            self._align_btn(top, kind,
                            DESIGNER_ALIGN_TIPS.get(kind, kind),
                            lambda k=kind: self._align(k))
        # ---- 中：畫布（白底＋605x246 窗體＋標尺箭頭）
        center = tk.Frame(self, bg="white", highlightthickness=1,
                          highlightbackground="#c6c6c6")
        center.grid(row=1, column=1, sticky="nsew")
        self.canvas = tk.Canvas(center, bg="white", width=650, height=460,
                                highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Configure>", self._canvas_configured)
        self.canvas.bind("<Button-1>", self._canvas_click)
        self.canvas.bind("<B1-Motion>", self._canvas_drag)
        self.canvas.bind("<ButtonRelease-1>", self._canvas_release)
        self.canvas.bind("<Delete>", lambda _e: self._delete_selected())
        self.canvas.bind("<Control-z>", lambda _e: self._undo())
        self.canvas.bind("<Control-y>", lambda _e: self._redo())
        for _keysym, _dx, _dy in (("Left", -1, 0), ("Right", 1, 0),
                                  ("Up", 0, -1), ("Down", 0, 1)):
            self.canvas.bind("<%s>" % _keysym,
                             lambda _e, a=_dx, b=_dy: self._nudge_selected(a, b))
        self.canvas.bind("<Button-3>", self._canvas_menu)
        # Step16B：雙擊選項卡開 DIALOG 568 索引標籤設置頁面（推定入口，
        # 原版入口無直接證據；屬性「自定義/更多設置」欄同義）
        self.canvas.bind("<Double-Button-1>", self._canvas_double_click)
        self.canvas.bind("<Control-x>", lambda _e: self.cut_selected())
        self.canvas.bind("<Control-c>", lambda _e: self.copy_selected())
        self.canvas.bind("<Control-v>", lambda _e: self.paste_control())
        # ---- 右：屬性（原版「屬性」標題在預覽列下方、與畫布同高，
        # 預覽工具列跨畫布+屬性欄；舊版標題與預覽列同列重疊）
        props = tk.Frame(self, bg="white", width=self._PROPS_W,
                         highlightthickness=1, highlightbackground="#c6c6c6")
        props.grid(row=1, column=2, sticky="nsew")
        props.pack_propagate(False)
        self._header(props, "屬性", height=26).pack(fill="x")
        self._obj_var = tk.StringVar(value="Form1 窗體")
        self._obj_combo = ttk.Combobox(props, textvariable=self._obj_var,
                                       values=["Form1 窗體"], state="readonly",
                                       font=FONT_SMALL)
        self._obj_combo.pack(fill="x", padx=2, pady=2)
        self._obj_combo.bind("<<ComboboxSelected>>", self._obj_picked)
        # 屬性樹（逐型分組，video5 f002-f063）：可捲動（選項卡/瀏覽框
        # 欄位多時原版出現右側捲軸 f040/f063）
        self._props_sig = None
        self._collapsed = set()
        holder = tk.Frame(props, bg="white")
        holder.pack(fill="both", expand=True)
        self._prop_canvas = tk.Canvas(holder, bg="white",
                                      highlightthickness=0, width=253,
                                      yscrollincrement=24)
        self._prop_scroll = ttk.Scrollbar(
            holder, orient="vertical", command=self._prop_canvas.yview)
        self._prop_canvas.configure(yscrollcommand=self._prop_scroll.set)
        # Step16：捲軸先 pack 保留寬度（舊順序 canvas expand 先佔滿、
        # 捲軸被擠成 0 寬；自動顯示 re-pack 又不改順序，永遠不出現）
        self._prop_scroll.pack(side="right", fill="y")
        self._prop_canvas.pack(side="left", fill="both", expand=True)
        self._bind_wheel(self._prop_canvas, self._prop_canvas,
                         recursive=False)
        self._prop_grid = tk.Frame(self._prop_canvas, bg="white")
        self._prop_grid.columnconfigure(0, minsize=118)
        self._prop_grid.columnconfigure(1, weight=1)
        self._prop_win = self._prop_canvas.create_window(
            0, 0, window=self._prop_grid, anchor="nw", width=253)
        self._prop_grid.bind("<Configure>", self._prop_grid_configured)
        self._prop_canvas.bind("<Configure>", lambda e: self._prop_canvas
                               .itemconfigure(self._prop_win,
                                              width=max(200, e.width)))
        # 下方灰框（原圖屬性樹下方約90px 灰區）
        self._grey = tk.Frame(props, bg="#f0f0f0", height=76,
                              highlightthickness=1,
                              highlightbackground="#d8d8d8")
        self._grey.pack(fill="x", padx=2, pady=(2, 2))
        self._grey.pack_propagate(False)
        ev = tk.Button(props, text="點擊這裡選擇控件的回應事件        ∨",
                       anchor="w", relief="flat", bg="#f5f5f5",
                       font=FONT_SMALL, padx=6, pady=2,
                       command=self._event_menu)
        ev.pack(fill="x", side="bottom")
        self._event_btn = ev
        # ---- 底部幫助（只一層；編輯器底部幫助在界面頁由
        # qm_editor._switch_left 隱藏。原版「幫助」字與內容
        # 對齊畫布左緣，工具箱下方為白底）
        help_head = self._header(self, "幫助", height=25,
                                 padx=self._TOOLBOX_W + 6)
        help_head.grid(row=2, column=0, columnspan=3, sticky="ew")
        tk.Button(help_head, text="✕", relief="flat", bg="#c0392b",
                  fg="white", font=("微軟正黑體", 8, "bold"), padx=4, pady=0,
                  command=self._toggle_help).pack(side="right", padx=2, pady=2)
        self._help_body = tk.Frame(self, bg="white", highlightthickness=1,
                                   highlightbackground="#c6c6c6")
        self._help_body.grid(row=3, column=0, columnspan=3, sticky="ew")
        tk.Frame(self._help_body, bg="white",
                 width=self._TOOLBOX_W).pack(side="left", fill="y")
        tk.Label(self._help_body, text="控件名稱", font=FONT_SMALL,
                 bg="#e3e3e3", fg="#555555", width=11, anchor="n",
                 pady=8).pack(side="left", fill="y")
        self._help_text = tk.Text(self._help_body, height=5, font=FONT,
                                  relief="flat", bg="white", wrap="word",
                                  padx=10, pady=6)
        self._help_text.tag_configure(
            "title", foreground="#0a7d4f", font=("微軟正黑體", 14, "bold"))
        self._help_text.tag_configure("body", font=FONT, spacing3=4)
        scroll = ttk.Scrollbar(self._help_body, orient="vertical",
                               command=self._help_text.yview)
        scroll.pack(side="right", fill="y")  # Step16 捲軸先 pack
        self._help_text.pack(side="left", fill="both", expand=True)
        self._help_text.configure(yscrollcommand=scroll.set,
                                  state="disabled")
        self._help_scroll = scroll
        for widget in (self._help_text, self._help_body):
            widget.bind("<MouseWheel>", self._help_wheel)
            widget.bind("<Button-4>", self._help_wheel)
            widget.bind("<Button-5>", self._help_wheel)
        # ---- 最底狀態列：DIALOG 266 保存/恢復默認/退出＋提示＋表單標題
        bottom = tk.Frame(self, bg="#f0f0f0")
        bottom.grid(row=4, column=0, columnspan=3, sticky="ew")
        self.status = tk.Label(
            bottom, text="如果腳本裡更新了設置界面但這裡沒有刷新，"
                         "請重啟按鍵精靈就可以刷新。",
            font=FONT_SMALL, fg="#555555", bg="#f0f0f0", anchor="w")
        self.status.pack(side="left", padx=6, pady=3)
        for text, func, _icon_name in (
                ("退出", self._exit_designer, None),
                ("恢復默認", self._restore_default, "prop_restore"),
                ("保存", self._save_design, "prop_save")):
            _img = get_icon(_icon_name, master=self) if _icon_name else None
            if _img is not None:
                self._icon_refs.append(_img)
            # prop_save/prop_restore 圖內含文字，避免「保存 保存」重複
            ttk.Button(bottom, text="" if _img is not None else text,
                       width=7, command=func,
                       image=_img or "", compound="left").pack(
                side="right", padx=4, pady=3)
        title_entry = ttk.Entry(bottom, textvariable=self.title_var,
                                width=16, font=FONT_SMALL)
        title_entry.pack(side="right", padx=2)
        title_entry.bind("<FocusOut>", lambda _e: self._title_changed())
        title_entry.bind("<Return>", lambda _e: self._title_changed())
        tk.Label(bottom, text="表單標題：", font=FONT_SMALL,
                 bg="#f0f0f0").pack(side="right")
        self._refresh_tools()
        self._update_help("input")   # 原圖預設顯示 InputBox 輸入框

    # ---------- 畫布顯示縮放（Step15-A）
    # 邏輯尺寸恆 605x246（屬性/保存不變），顯示依畫布窗格寬
    # 等比縮放：1280 視窗窗格約785px -> 約1.22倍，表單顯示
    # 約736px 寬，貼近原版125% DPI 的766px；1057 視窗窗格
    # 約562px -> 約0.87倍，605 完整可見不被屬性欄截斷。
    # 窗格 639-660px 維持1:1（既有拖曳測試座標不變）。
    def _canvas_configured(self, event):
        if not self._fit_scale or event.width < 50:
            return
        fit = (event.width - 6) / float(self._OX + self.design["width"] + 4)
        scale = fit if (fit < 1.0 or event.width > 660) else 1.0
        scale = max(0.55, min(1.30, scale))
        if abs(scale - self._scale) > 0.005:
            self._scale = scale
            self._redraw()

    def _to_logical(self, event):
        s = self._scale or 1.0
        return event.x / s - self._OX, event.y / s - self._OY

    def _section(self, text):
        mark = "⊞" if text in self._collapsed else "⊟"
        lbl = tk.Label(self._prop_grid, text="%s %s" % (mark, text),
                       font=("微軟正黑體", 9, "bold"), bg="#e9e9e9",
                       anchor="w", cursor="hand2")
        lbl.grid(row=self._prop_row, column=0, columnspan=2, sticky="ew")
        lbl.bind("<Button-1>", lambda _e, t=text: self._toggle_section(t))
        self._prop_row += 1

    def _prop_grid_configured(self, _event=None):
        # Step16：以 reqheight 同步 window 高度（收合分組後舊高度殘留
        # 會讓 scrollregion 不縮、底部留白可捲），並夾住 yview。
        total = max(self._prop_grid.winfo_reqheight(), 1)
        try:
            self._prop_canvas.itemconfigure(self._prop_win, height=total)
        except Exception:
            pass
        self._prop_canvas.configure(
            scrollregion=(0, 0, max(self._prop_canvas.winfo_width(), 1),
                          total))
        try:
            overflow = total > self._prop_canvas.winfo_height() + 2
            if overflow and not self._prop_scroll.winfo_manager():
                # before=canvas 保持捲軸在 pack 順序最前、先保留寬度
                self._prop_scroll.pack(side="right", fill="y",
                                       before=self._prop_canvas)
            elif not overflow and self._prop_scroll.winfo_manager():
                self._prop_scroll.pack_forget()
                self._prop_canvas.yview_moveto(0)
        except Exception:
            pass

    def _toggle_section(self, text):
        if text in self._collapsed:
            self._collapsed.discard(text)
        else:
            self._collapsed.add(text)
        self._props_sig = None
        self._sync_props()

    def _field(self, key, label, kind="text"):
        var = tk.StringVar()
        self._prop_vars[key] = var
        tk.Label(self._prop_grid, text=label, font=FONT_SMALL, bg="white",
                 anchor="w", highlightthickness=1,
                 highlightbackground="#eeeeee").grid(
                     row=self._prop_row, column=0, sticky="ew",
                     padx=(18, 0), ipady=0)
        cell = tk.Frame(self._prop_grid, bg="white", highlightthickness=1,
                        highlightbackground="#eeeeee")
        cell.grid(row=self._prop_row, column=1, sticky="ew")
        if kind == "color":
            swatch = tk.Canvas(cell, width=14, height=14, bg="#f0f0f0",
                               highlightthickness=1,
                               highlightbackground="#888888", cursor="hand2")
            swatch.bind("<Button-1>",
                        lambda _e, k=key: self._choose_color(k))
            swatch.pack(side="left", padx=(2, 4), pady=3)
            self._swatches[key] = swatch
            if key == "bg":
                self._bg_swatch = swatch
        if kind.startswith("combo:"):
            try:
                ttk.Style(self).configure(
                    "Prop.TCombobox", padding=(2, 0), fieldbackground="white",
                    background="white", bordercolor="#eeeeee",
                    lightcolor="white", darkcolor="white")
            except Exception:
                pass
            widget = ttk.Combobox(cell, textvariable=var, state="readonly",
                                  style="Prop.TCombobox",
                                  values=kind[6:].split("|"),
                                  font=FONT_SMALL, width=8)
            widget.bind("<<ComboboxSelected>>",
                        lambda _e: self._props_changed())
        else:
            widget = tk.Entry(cell, textvariable=var, font=FONT_SMALL,
                              relief="flat", bg="white",
                              highlightthickness=0)
            widget.bind("<FocusOut>", lambda _e: self._props_changed())
            widget.bind("<Return>", lambda _e: self._props_changed())
            if kind == "options":
                widget.bind("<FocusIn>", lambda _e: self._tip(
                    "選項列表以 | 分隔，例：選項1|選項2（目前：%s）"
                    % ("|".join(self.design["controls"][self._selected]
                                .get("options") or [])
                       if self._selected is not None and
                       self._selected < len(self.design["controls"])
                       else "")))
        widget.pack(side="left", fill="x", expand=True, ipady=0)
        self._prop_row += 1

    def _tip(self, text):
        # STRING 提示格式「短提示\n狀態說明」；狀態列單行，攤平顯示
        self._last_tip = text
        self.status.configure(text=str(text).replace("\n", "："))

    def _setup_toggled(self):
        if not self._setup_var.get():
            self._setup_var.set(True)
            if self.on_exit:
                self._exit_designer()
            else:
                self.status.configure(
                    text="設置界面：將當前界面設為腳本的設置界面。")

    def _toggle_help(self):
        if self._help_body.winfo_ismapped():
            self._help_body.grid_remove()
        else:
            self._help_body.grid()

    def _help_wheel(self, event):
        delta = getattr(event, "delta", 0)
        step = -1 if (delta > 0 or getattr(event, "num", 0) == 4) else 1
        self._help_text.yview_scroll(step * 3, "units")
        return "break"

    def _update_help(self, ctype):
        self._help_type = ctype
        en = self._EN.get(ctype, ctype)
        zh = self._HELP_ZH.get(ctype, CONTROL_TYPES[ctype][0])
        events = self._EVENTS.get(ctype, [])
        if events:
            name = "Form1" if ctype == "form" else en + "1"
            _form = self.design.get("form_name", "Form1")
            ev_text = "\n".join(
                "Event %s.%s.%s" % (_form, name, e) if ctype != "form"
                else "Event %s.%s" % (_form, e) for e in events)
        else:
            ev_text = "（command.xml 未提供回應事件）"
        _n = [0]

        def _line(label):
            _n[0] += 1
            return "屬性%d，%s\n" % (_n[0], label)
        _en_name = {"name": "Name", "visible": "Visible",
                    "enabled": "Enabled", "x": "Left", "y": "Top",
                    "w": "Width", "h": "Height", "order": "TabIndex",
                    "bg": "BackColor", "fg": "ForeColor", "font": "Font",
                    "text": "Caption", "value": "Text"}
        parts = ["  " + "┄" * 46 + "\n"]
        for section, fields in prop_layout(ctype):
            parts.append("●%s：\n" % section)
            for key, label, _kind in fields:
                en_name = _en_name.get(key, key)
                parts.append(_line("%s（%s）" % (label, en_name)))
        parts.append("●回應事件：\n" + ev_text + "\n")
        body = "".join(parts)
        text = self._help_text
        text.configure(state="normal")
        text.delete("1.0", "end")
        text.insert("end", "%s %s" % (en, zh), "title")
        text.insert("end", body, "body")
        text.configure(state="disabled")
        text.yview_moveto(0)

    def _refresh_tools(self):
        for ctype, btn in self._tool_buttons.items():
            active = (ctype == self._pending_type)
            btn.configure(bg="#cce8ff" if active else "white")

    def _align_btn(self, parent, kind, tip, func):
        cv = tk.Canvas(parent, width=22, height=22, bg="#f5f5f5",
                       highlightthickness=0, cursor="hand2")
        cv.pack(side="left", padx=1)
        cv.bind("<Enter>", lambda _e, t=tip: self._tip(t))
        if func:
            cv.bind("<Button-1>", lambda _e, f=func: f())
        self._align_btns.append((cv, kind, func))
        self._draw_align(cv, kind, "#9a9a9a")

    def _draw_align(self, cv, kind, color):
        cv.delete("all")
        if kind in ("left", "right", "hcenter"):
            x = {"left": 3, "right": 19, "hcenter": 11}.get(kind, 11)
            cv.create_line(x, 3, x, 19, fill=color)
            cv.create_rectangle(5, 6, 17, 10, outline=color)
            cv.create_rectangle(7, 13, 15, 17, outline=color)
        elif kind in ("top", "bottom", "vcenter"):
            y = {"top": 3, "bottom": 19, "vcenter": 11}.get(kind, 11)
            cv.create_line(3, y, 19, y, fill=color)
            cv.create_rectangle(6, 5, 10, 17, outline=color)
            cv.create_rectangle(13, 7, 17, 15, outline=color)
        elif kind in ("eqw", "eqboth"):
            cv.create_rectangle(3, 5, 19, 9, outline=color)
            cv.create_rectangle(3, 13, 19, 17, outline=color)
            cv.create_line(3, 3, 3, 19, fill=color)
            cv.create_line(19, 3, 19, 19, fill=color)
        elif kind == "eqh":
            cv.create_rectangle(5, 3, 9, 19, outline=color)
            cv.create_rectangle(13, 3, 17, 19, outline=color)
            cv.create_line(3, 3, 19, 3, fill=color)
            cv.create_line(3, 19, 19, 19, fill=color)
        elif kind == "hspace":
            for x in (3, 10, 17):
                cv.create_rectangle(x, 7, x + 3, 15, outline=color)
            cv.create_line(4, 4, 18, 4, fill=color, arrow="both",
                           arrowshape=(4, 5, 2))
        else:  # vspace
            for y in (3, 10, 17):
                cv.create_rectangle(7, y, 15, y + 3, outline=color)
            cv.create_line(4, 4, 4, 18, fill=color, arrow="both",
                           arrowshape=(4, 5, 2))

    def _refresh_toolbar(self):
        has = self._selected is not None
        for cv, kind, func in self._align_btns:
            self._draw_align(cv, kind,
                             "#555555" if (func and has) else "#b5b5b5")
        for btn, enabled in (
                (getattr(self, "_btn_delete", None), has),
                (getattr(self, "_btn_cut", None), has),
                (getattr(self, "_btn_copy", None), has),
                (getattr(self, "_btn_paste", None), bool(self._clipboard)),
                (getattr(self, "_btn_undo", None), bool(self._history)),
                (getattr(self, "_btn_redo", None), bool(self._future))):
            if btn is not None:
                try:
                    btn.configure(state="normal" if enabled else "disabled")
                except Exception:
                    pass

    def _align(self, kind):
        # 單選：對齊窗體；Shift 多選：對齊群組邊界/等寬高/等間距
        # （原圖等寬/等高/間距按鈕舊版無功能）。鎖定控件不移動。
        idxs = [i for i in sorted(self._selected_set)
                if i < len(self.design["controls"])
                and not self.design["controls"][i].get("locked")]
        if self._selected is not None and self._selected not in idxs \
                and not self.design["controls"][self._selected].get("locked"):
            idxs = [self._selected]
        if not idxs:
            # 無選取按對齊鈕須有反應（舊版靜默，實測像死鈕）
            self.status.configure(
                text="控件已鎖定，請先解鎖。" if self._selected is not None
                else "請先選取控件再對齊。")
            return
        if kind in ("eqw", "eqh", "eqboth", "hspace", "vspace") \
                and len(idxs) < 2:
            self.status.configure(text="請先 Shift 點選多個控件。")
            return
        self._push_history()
        ctrls = [self.design["controls"][i] for i in idxs]
        W, H = self.design["width"], self.design["height"]
        if len(ctrls) == 1:
            c = ctrls[0]
            if kind == "left":
                c["x"] = 0
            elif kind == "right":
                c["x"] = W - c["w"]
            elif kind == "hcenter":
                c["x"] = (W - c["w"]) // 2
            elif kind == "top":
                c["y"] = 0
            elif kind == "bottom":
                c["y"] = H - c["h"]
            elif kind == "vcenter":
                c["y"] = (H - c["h"]) // 2
        else:
            min_x = min(c["x"] for c in ctrls)
            max_x = max(c["x"] + c["w"] for c in ctrls)
            min_y = min(c["y"] for c in ctrls)
            max_y = max(c["y"] + c["h"] for c in ctrls)
            ref = self.design["controls"][self._selected] \
                if self._selected in idxs else ctrls[0]
            for c in ctrls:
                if kind == "left":
                    c["x"] = min_x
                elif kind == "right":
                    c["x"] = max_x - c["w"]
                elif kind == "hcenter":
                    c["x"] = (min_x + max_x - c["w"]) // 2
                elif kind == "top":
                    c["y"] = min_y
                elif kind == "bottom":
                    c["y"] = max_y - c["h"]
                elif kind == "vcenter":
                    c["y"] = (min_y + max_y - c["h"]) // 2
                elif kind in ("eqw", "eqboth"):
                    c["w"] = ref["w"]
                if kind in ("eqh", "eqboth"):
                    c["h"] = ref["h"]
            if kind in ("hspace", "vspace"):
                axis = "x" if kind == "hspace" else "y"
                size = "w" if kind == "hspace" else "h"
                ordered = sorted(ctrls, key=lambda c: c[axis])
                span_start = ordered[0][axis]
                span_end = max(c[axis] + c[size] for c in ordered)
                total = sum(c[size] for c in ordered)
                gap = (span_end - span_start - total) / max(1, len(ordered) - 1)
                pos = span_start
                for c in ordered:
                    c[axis] = int(round(pos))
                    pos += c[size] + gap
        for c in ctrls:
            c["x"] = max(0, min(c["x"], W - c["w"]))
            c["y"] = max(0, min(c["y"], H - c["h"]))
        self._redraw()
        self._changed()

    def _nudge_selected(self, dx, dy):
        idxs = [i for i in sorted(self._selected_set)
                if i < len(self.design["controls"])]
        if self._selected is not None and self._selected not in idxs:
            idxs = [self._selected]
        moved = False
        for i in idxs:
            c = self.design["controls"][i]
            if c.get("locked"):
                continue
            if not moved:
                self._push_history()
                moved = True
            c["x"] = max(0, min(c["x"] + dx, self.design["width"] - c["w"]))
            c["y"] = max(0, min(c["y"] + dy, self.design["height"] - c["h"]))
        if moved:
            self._redraw(); self._changed()
        return "break"

    # ---------- 撤銷/重做（頂部工具列）
    def _snapshot(self):
        return json.dumps(self.design, ensure_ascii=False)

    def _push_history(self, snap=None):
        self._history.append(snap if snap is not None else self._snapshot())
        del self._history[:-50]
        self._future = []

    def _undo(self):
        if not self._history:
            self._tip("沒有可撤銷的操作。")
            return
        self._future.append(self._snapshot())
        self.set_design(json.loads(self._history.pop()))
        self._changed()

    def _redo(self):
        if not self._future:
            self._tip("沒有可重做的操作。")
            return
        self._history.append(self._snapshot())
        self.set_design(json.loads(self._future.pop()))
        self._changed()

    def _obj_picked(self, _event=None):
        index = self._obj_combo.current() - 1
        self._selected = index if index >= 0 else None
        self._selected_set = {index} if index >= 0 else set()
        if self._selected is not None:
            self._update_help(
                self.design["controls"][self._selected]["type"])
        self._redraw()

    def _choose_color(self, key):
        from tkinter import colorchooser
        if key not in self._prop_vars:
            return
        current = _safe_color(self._prop_vars[key].get())
        _rgb, hex_color = colorchooser.askcolor(
            color="#" + current, parent=self,
            title="文字顏色" if key == "fg" else "背景顏色")
        if hex_color:
            self._prop_vars[key].set(hex_color.lstrip("#").upper())
            self._props_changed()

    def _choose_bg(self):
        self._choose_color("bg")

    def _event_menu(self):
        if self._selected is None:
            ctype, name = "form", self.design.get("form_name", "Form1")
        else:
            c = self.design["controls"][self._selected]
            ctype, name = c["type"], c["name"]
        events = self._EVENTS.get(ctype, [])
        menu = tk.Menu(self, tearoff=0, font=FONT_SMALL)
        if not events:
            menu.add_command(label="（此控件無回應事件）", state="disabled")
        _form = self.design.get("form_name", "Form1")
        for event in events:
            template = ("Event %s.%s\n    //回應事件\nEnd Event"
                        % (_form, event) if ctype == "form" else
                        "Event %s.%s.%s\n    //回應事件\nEnd Event"
                        % (_form, name, event))
            menu.add_command(
                label=template.split("\n")[0],
                command=lambda t=template: self._pick_event(t))
        menu.tk_popup(self._event_btn.winfo_rootx(),
                      self._event_btn.winfo_rooty())

    def _pick_event(self, template):
        self.clipboard_clear()
        self.clipboard_append(template)
        self.status.configure(
            text="已複製事件範本：%s（貼到腳本中使用）"
                 % template.split("\n")[0])


    def _flush_props(self):
        """屬性欄未失焦直接按保存/預覽/退出：先寫回編輯中欄位。"""
        if getattr(self, "_flushing", False) or not self._prop_vars:
            return
        self._flushing = True
        try:
            self._props_changed()
        finally:
            self._flushing = False

    def _save_design(self):
        self._flush_props()
        self._changed()
        self.status.configure(text="自定義界面已保存到腳本設置界面。")

    def _restore_default(self):
        if self.design["controls"] and not messagebox.askyesno(
                "自定義界面", "恢復默認會清除所有控件，確定嗎？",
                parent=self):
            return
        self._push_history()  # 恢復默認可撤銷（舊版不可逆）
        self.set_design({"title": DEFAULT_DESIGN["title"],
                         "width": DEFAULT_DESIGN["width"],
                         "height": DEFAULT_DESIGN["height"],
                         "controls": []})
        self._changed()
        self.status.configure(text="已恢復默認界面。")

    def _exit_designer(self):
        self._flush_props()
        self._changed()
        if self.on_exit:
            self.on_exit()

    # ---------- 設計存取
    def get_design(self):
        self.design["title"] = self.title_var.get().strip() or "腳本設置"
        return self.design

    def set_design(self, design):
        if not isinstance(design, dict):
            design = {}
        # 清單15C：缺鍵 design 原 KeyError（_redraw 取 width/controls）
        _merged = dict(DEFAULT_DESIGN)
        _merged.update(design)
        if not isinstance(_merged.get("controls"), (list, tuple)):
            _merged["controls"] = []
        _merged["controls"] = [c for c in _merged["controls"]
                               if isinstance(c, dict)]
        for _k in ("width", "height"):
            _merged[_k] = _safe_dim(_merged.get(_k), DEFAULT_DESIGN[_k])
        design = _merged
        self.design = design
        self.title_var.set(design.get("title") or "腳本設置")
        if self._selected is not None and \
                self._selected >= len(design.get("controls") or []):
            self._selected = None
        self._selected_set = {i for i in self._selected_set
                              if i < len(design.get("controls") or [])}
        self._pending_type = None
        self._refresh_tools()
        try:
            self.canvas.configure(cursor="")
        except Exception:
            pass
        self._redraw()

    def reload(self):
        self.set_design(parse_design(self.qscript))

    def preview(self):
        # 清單15C（清單14D「預覽曾掛住」根因）：預覽為 modal
        # wait_window+grab，原無重入守衛（連點/程式呼叫疊出多個
        # modal）、表單無 Esc、父窗不可見時表單不可見卻抓走輸入，
        # 看起來整支掛住。現：重入直接回報、Esc 可取消（_SetupForm）、
        # 父窗不可見不開不可見 modal。
        if getattr(self, "_previewing", False):
            self.status.configure(text="預覽視窗已開啟，請先關閉預覽。")
            return
        self._flush_props()
        apply_design(self.qscript, self.get_design())
        if not has_design(self.qscript):
            self.status.configure(text="尚未放置任何控件。")
            try:
                _top = self.winfo_toplevel()
                if _top.winfo_viewable():
                    messagebox.showinfo("界面設計", "尚未放置任何控件。",
                                        parent=self)
            except tk.TclError:
                pass
            return
        self._previewing = True
        try:
            values = show_setup_form(self.winfo_toplevel(), self.qscript)
        finally:
            self._previewing = False
        self.status.configure(text="預覽結果：%s" % (values,))

    def _changed(self):
        apply_design(self.qscript, self.get_design())
        if self.on_change:
            self.on_change()

    def _title_changed(self):
        self.design["title"] = self.title_var.get().strip() or "腳本設置"
        self._changed()

    # ---------- 工具箱/畫布操作
    def _pick_tool(self, ctype):
        self._pending_type = ctype
        self._refresh_tools()
        # video5：選工具後畫布十字游標拖拉建立（f004/f012/f035…）
        try:
            self.canvas.configure(cursor="crosshair" if ctype else "")
        except Exception:
            pass
        if ctype is None:
            self.status.configure(text="指針：點選/拖曳畫布上的控件。")
        else:
            self._update_help(ctype)
            self.status.configure(
                text="已選取「%s」，在畫布上拖拉建立控件（雙擊工具箱直接放置）。"
                % CONTROL_TYPES[ctype][0])
        self.canvas.focus_set()

    def _unique_name(self, prefix):
        names = {c["name"] for c in self.design["controls"]}
        index = 1
        while "%s%d" % (prefix, index) in names:
            index += 1
        return "%s%d" % (prefix, index)

    def _add_control(self, ctype, x, y, w=None, h=None):
        self._push_history()
        label, def_w, def_h, prefix = CONTROL_TYPES[ctype]
        w = min(max(8, int(w)) if w else def_w, self.design["width"])
        h = min(max(8, int(h)) if h else def_h, self.design["height"])
        name = self._unique_name(prefix)
        num = name[len(prefix):]
        # video5：標題/文本隨編號遞增（標籤1/輸入框1/按鈕1…f005-f063）
        text = "%s%s" % (label, num) if ctype in (
            "label", "input", "button", "radio", "check", "group",
            "container") else ""
        ctrl = {"type": ctype, "name": name, "text": text,
                "value": "", "options": [],
                "x": max(0, min(int(x), self.design["width"] - w)),
                "y": max(0, min(int(y), self.design["height"] - h)),
                "w": min(w, self.design["width"]),
                "h": min(h, self.design["height"]),
                "props": default_props(ctype)}
        if ctype == "tab":            # 選項頁1/選項頁2、頁數2（f040）
            ctrl["options"] = ["選項頁1", "選項頁2"]
            ctrl["props"].update({"page_name": "選項頁1", "page_index": "0",
                                  "page_count": "2", "custom": "更多設置"})
        elif ctype == "list":         # 畫布顯示 list1（f055）
            ctrl["options"] = ["list1"]
        elif ctype == "hotkey":       # 畫布顯示「無」＋紅▼（f059）
            ctrl["value"] = "無"
        elif ctype in ("slider", "progress"):
            ctrl["value"] = ctrl["props"].get("pos", "0")
        elif ctype == "timer":        # 時間間隔 0（f048）
            ctrl["value"] = "0"
        if ctrl["props"].get("bg"):
            ctrl["bg"] = ctrl["props"]["bg"]
        self.design["controls"].append(ctrl)
        self._selected = len(self.design["controls"]) - 1
        self._selected_set = {self._selected}
        self._pending_type = None
        self._refresh_tools()
        self._update_help(ctype)
        self._redraw()
        self._changed()

    def _hit(self, x, y):
        for index in range(len(self.design["controls"]) - 1, -1, -1):
            c = self.design["controls"][index]
            if c["x"] <= x <= c["x"] + c["w"] and c["y"] <= y <= c["y"] + c["h"]:
                return index
        return None

    def _canvas_click(self, event):
        self.canvas.focus_set()
        x, y = self._to_logical(event)
        if self._pending_type:
            # video5：選工具後在 605x246 窗體內拖拉建立（放開定大小）；
            # 只在窗體範圍內（舊版點標尺/白底也夾限放置）
            if 0 <= x < self.design["width"] and 0 <= y < self.design["height"]:
                self._drag = ("create", self._pending_type, x, y)
                self._create_rect = (x, y, x, y)
            return
        index = self._hit(x, y)
        shift = bool(getattr(event, "state", 0) & 0x1)
        if index is not None and shift:
            if index in self._selected_set:
                self._selected_set.discard(index)
                self._selected = (sorted(self._selected_set)[-1]
                                  if self._selected_set else None)
            else:
                self._selected_set.add(index)
                self._selected = index
            self._redraw()
            return
        self._selected = index
        self._selected_set = {index} if index is not None else set()
        if index is not None:
            c = self.design["controls"][index]
            self._update_help(c["type"])
            if c.get("locked"):
                self.status.configure(
                    text="控件「%s」已鎖定（右鍵可解鎖）。" % c["name"])
            elif self._handle_at(c, x, y):
                # video5：選取黑方塊 8 控點皆可縮放（f013/f020/f063）
                self._drag = ("resize", index, self._handle_at(c, x, y))
                self._drag_snap = self._snapshot()
            else:
                self._drag = (index, x - c["x"], y - c["y"])
                self._drag_snap = self._snapshot()
        self._redraw()

    @staticmethod
    def _handle_points(c):
        x, y, w, h = c["x"], c["y"], c["w"], c["h"]
        return {"nw": (x, y), "n": (x + w // 2, y), "ne": (x + w, y),
                "w": (x, y + h // 2), "e": (x + w, y + h // 2),
                "sw": (x, y + h), "s": (x + w // 2, y + h),
                "se": (x + w, y + h)}

    def _handle_at(self, c, x, y):
        for direction, (hx, hy) in self._handle_points(c).items():
            tol = max(4.0, 5.0 / (self._scale or 1.0))
            if abs(x - hx) <= tol and abs(y - hy) <= tol:
                return direction
        return None

    def _canvas_drag(self, event):
        if not self._drag:
            return
        if getattr(self, "_drag_snap", None):
            self._push_history(self._drag_snap)
            self._drag_snap = None
            self._drag_moved = True
        x, y = self._to_logical(event)
        if self._drag[0] == "create":
            _t, _ctype, x0, y0 = self._drag
            x = max(0, min(x, self.design["width"]))
            y = max(0, min(y, self.design["height"]))
            self._create_rect = (min(x0, x), min(y0, y),
                                 max(x0, x), max(y0, y))
            self._redraw()
            return
        if self._drag[0] == "resize":
            c = self.design["controls"][self._drag[1]]
            direction = self._drag[2] if len(self._drag) > 2 else "se"
            x1, y1 = c["x"] + c["w"], c["y"] + c["h"]
            if "e" in direction:
                x1 = max(c["x"] + 8, min(x, self.design["width"]))
            if "w" in direction:
                c["x"] = max(0, min(x, x1 - 8))
            if "s" in direction:
                y1 = max(c["y"] + 8, min(y, self.design["height"]))
            if "n" in direction:
                c["y"] = max(0, min(y, y1 - 8))
            c["w"], c["h"] = x1 - c["x"], y1 - c["y"]
        else:
            index, dx, dy = self._drag
            c = self.design["controls"][index]
            new_x = max(0, min(round(x - dx),
                               self.design["width"] - c["w"]))
            new_y = max(0, min(round(y - dy),
                               self.design["height"] - c["h"]))
            delta_x, delta_y = new_x - c["x"], new_y - c["y"]
            for i in sorted(self._selected_set or {index}):
                if i >= len(self.design["controls"]):
                    continue
                o = self.design["controls"][i]
                if o.get("locked"):
                    continue
                o["x"] = max(0, min(o["x"] + delta_x,
                                    self.design["width"] - o["w"]))
                o["y"] = max(0, min(o["y"] + delta_y,
                                    self.design["height"] - o["h"]))
        self._redraw()
        self._sync_props()

    def _canvas_release(self, _event=None):
        # 拖拉建立：放開定大小；幾乎沒拖（<8px）用預設大小放置
        if self._drag and self._drag[0] == "create":
            _t, ctype, x0, y0 = self._drag
            rect = getattr(self, "_create_rect", (x0, y0, x0, y0))
            self._drag = None
            self._create_rect = None
            self._pending_type = None
            try:
                self.canvas.configure(cursor="")
            except Exception:
                pass
            if rect[2] - rect[0] >= 8 and rect[3] - rect[1] >= 8:
                self._add_control(ctype, rect[0], rect[1],
                                  rect[2] - rect[0], rect[3] - rect[1])
            else:
                self._add_control(ctype, x0, y0)
            return
        # 拖曳/縮放結束才寫回設計（舊版放開不 _changed，
        # 移動位置未保存到腳本）
        if self._drag and getattr(self, "_drag_moved", False):
            self._changed()
        self._drag = None
        self._drag_moved = False
        self._drag_snap = None

    def _delete_selected(self):
        idxs = sorted(self._selected_set) if self._selected_set else (
            [self._selected] if self._selected is not None else [])
        idxs = [i for i in idxs if i < len(self.design["controls"])]
        if not idxs:
            return False
        deletable = [i for i in idxs
                     if not self.design["controls"][i].get("locked")]
        if not deletable:
            self.status.configure(text="控件已鎖定，請先解鎖再刪除。")
            return False
        self._push_history()
        for i in sorted(deletable, reverse=True):
            del self.design["controls"][i]
        self._selected = None
        self._selected_set = set()
        self._redraw()
        self._changed()
        return True

    # ---------- MENU 473 右鍵選單
    def _canvas_menu(self, event):
        self.canvas.focus_set()
        index = self._hit(*self._to_logical(event))
        if index is not None:
            self._selected = index
            self._selected_set = {index}
            self._redraw()
        self._paste_at = self._to_logical(event)
        has = self._selected is not None
        locked = bool(has and
                      self.design["controls"][self._selected].get("locked"))
        menu = tk.Menu(self, tearoff=0)
        menu.add_command(label="剪下(&T)", state="normal" if has else "disabled",
                         command=self.cut_selected)
        menu.add_command(label="複製(&C)", state="normal" if has else "disabled",
                         command=self.copy_selected)
        menu.add_command(label="貼上(&P)",
                         state="normal" if self._clipboard else "disabled",
                         command=lambda: self.paste_control(*self._paste_at))
        menu.add_command(label="刪除(&D)", state="normal" if has else "disabled",
                         command=self._delete_selected)
        menu.add_separator()
        menu.add_command(label="置於頂層",
                         state="normal" if has else "disabled",
                         command=lambda: self.move_layer(top=True))
        menu.add_command(label="置於底層",
                         state="normal" if has else "disabled",
                         command=lambda: self.move_layer(top=False))
        menu.add_separator()
        menu.add_command(label="鎖定",
                         state="normal" if has and not locked else "disabled",
                         command=lambda: self.set_locked(True))
        menu.add_command(label="解鎖",
                         state="normal" if locked else "disabled",
                         command=lambda: self.set_locked(False))
        menu.tk_popup(event.x_root, event.y_root)
        return "break"

    def copy_selected(self):
        if self._selected is None:
            return False
        self._clipboard = copy.deepcopy(
            self.design["controls"][self._selected])
        self.status.configure(text="已複製控件「%s」。"
                              % self._clipboard["name"])
        self._refresh_toolbar()  # 貼上鈕立即啟用（舊版仍灰階像死鈕）
        return True

    def cut_selected(self):
        if self._selected is None:
            return False
        if self.design["controls"][self._selected].get("locked"):
            self.status.configure(text="控件已鎖定，請先解鎖再剪下。")
            return False
        self.copy_selected()
        return self._delete_selected()

    def paste_control(self, x=None, y=None):
        if not self._clipboard:
            return False
        ctrl = copy.deepcopy(self._clipboard)
        ctrl.pop("locked", None)
        prefix = CONTROL_TYPES.get(ctrl["type"], ("", 0, 0, "ctrl"))[3]
        ctrl["name"] = self._unique_name(prefix)
        if x is None:
            x = ctrl["x"] + 16
        if y is None:
            y = ctrl["y"] + 16
        ctrl["x"] = max(0, min(int(x), self.design["width"] - ctrl["w"]))
        ctrl["y"] = max(0, min(int(y), self.design["height"] - ctrl["h"]))
        self._push_history()
        self.design["controls"].append(ctrl)
        self._selected = len(self.design["controls"]) - 1
        self._selected_set = {self._selected}
        self._redraw()
        self._changed()
        self.status.configure(text="已貼上控件「%s」。" % ctrl["name"])
        return True

    def move_layer(self, top=True):
        """置於頂層/置於底層（MENU 473）：調整 controls 順序即繪製順序。"""
        if self._selected is None:
            return False
        self._push_history()
        ctrl = self.design["controls"].pop(self._selected)
        if top:
            self.design["controls"].append(ctrl)
            self._selected = len(self.design["controls"]) - 1
        else:
            self.design["controls"].insert(0, ctrl)
            self._selected = 0
        self._redraw()
        self._changed()
        self.status.configure(text="控件「%s」已%s。"
                              % (ctrl["name"],
                                 "置於頂層" if top else "置於底層"))
        return True

    def set_locked(self, locked):
        if self._selected is None:
            return False
        self._push_history()
        c = self.design["controls"][self._selected]
        if locked:
            c["locked"] = 1
        else:
            c.pop("locked", None)
        self._redraw()
        self._changed()
        self.status.configure(text="控件「%s」已%s。"
                              % (c["name"], "鎖定" if locked else "解鎖"))
        return True

    # ---------- 屬性面板（右側照原圖：Form1 窗體/基本/位置/其他）
    def _sync_props(self):
        form_name = self.design.get("form_name", "Form1")
        values = ["%s 窗體" % form_name] + [
            "%s %s" % (c["name"], CONTROL_TYPES[c["type"]][0])
            for c in self.design["controls"]]
        self._obj_combo.configure(values=values)
        self._obj_var.set(values[(self._selected or -1) + 1])
        if self._selected is None:
            ctype = "form"
            d = self.design
            vals = {"name": form_name, "visible": d.get("visible", "是"),
                    "enabled": d.get("enabled", "是"), "x": "0", "y": "0",
                    "w": str(d["width"]), "h": str(d["height"]),
                    "bg": str(d.get("bg", "F0F0F0")).lstrip("#").upper()}
        else:
            c = self.design["controls"][self._selected]
            ctype = c["type"]
            props = dict(default_props(ctype))
            if isinstance(c.get("props"), dict):
                props.update(c["props"])
            c["props"] = props
            vals = {"name": c["name"], "visible": c.get("visible", "是"),
                    "enabled": c.get("enabled", "是"),
                    "x": str(c["x"]), "y": str(c["y"]),
                    "w": str(c["w"]), "h": str(c["h"]),
                    "order": str(self._selected + 1),
                    "text": c.get("text", ""), "value": str(c.get("value", "")),
                    # 原版選項列表欄顯示「（下拉顯示列表項）」（f032/f055）
                    "options": "(下拉顯示列表項)"}  # STRING 62272
            vals.update({k: str(v) for k, v in props.items()})
            if "bg" in vals:
                vals["bg"] = vals["bg"].lstrip("#").upper()
            if "fg" in vals:
                vals["fg"] = vals["fg"].lstrip("#").upper()
        # 同型同選取只更新值（拖曳中不重建整棵屬性樹）
        sig = (ctype, self._selected, tuple(sorted(self._collapsed)))
        if sig != self._props_sig:
            self._props_sig = sig
            for child in self._prop_grid.winfo_children():
                child.destroy()
            self._prop_vars = {}
            self._swatches = {}
            self._prop_row = 0
            for section, fields in prop_layout(ctype):
                self._section(section)
                if section in self._collapsed:
                    continue
                for key, label, kind in fields:
                    self._field(key, label, kind)
            self._prop_canvas.yview_moveto(0)
            # Step16：屬性欄重建後新子控件補滾輪（任意子控件可捲）
            self._bind_wheel(self._prop_grid, self._prop_canvas)
            self.after_idle(self._prop_grid_configured)
        for key, value in vals.items():
            if key in self._prop_vars:
                self._prop_vars[key].set(value)
        for key, swatch in getattr(self, "_swatches", {}).items():
            try:
                swatch.configure(bg="#" + _safe_color(vals.get(key)))
            except Exception:
                pass
        # 右下事件列：無事件控件顯示「這個控件沒有可回應的事件」灰字
        # （GroupBox f024/Container f046/BrowseBox f063）
        if self._EVENTS.get(ctype):
            self._event_btn.configure(
                text="點擊這裡選擇控件的回應事件        ∨", fg="black",
                state="normal")
        else:
            self._event_btn.configure(
                text="這個控件沒有可回應的事件        ∨", fg="#888888",
                state="disabled")
        self._refresh_toolbar()

    def _props_changed(self):
        before = self._snapshot()
        var = lambda k, d="": (self._prop_vars[k].get()
                               if k in self._prop_vars else d)
        if self._selected is None:
            d = self.design
            name = var("name").strip() if "name" in self._prop_vars else ""
            if name and not any(ch in name for ch in ' \t=<>+-*/\\&(),."'):
                d["form_name"] = name
            # 分組收合時欄位不存在：不可用預設值覆寫（舊版 visible=否
            # 收合基本區後改其他欄即被重置為是，Linux 實測異常）
            if "visible" in self._prop_vars:
                d["visible"] = var("visible") or "是"
            if "enabled" in self._prop_vars:
                d["enabled"] = var("enabled") or "是"
            if "bg" in self._prop_vars:
                d["bg"] = _safe_color(var("bg"))
            for key, cap in (("w", DEFAULT_DESIGN["width"]),
                             ("h", DEFAULT_DESIGN["height"])):
                try:
                    d["width" if key == "w" else "height"] = max(
                        16, min(cap, int(var(key))))
                except ValueError:
                    pass
            for c in d["controls"]:
                c["w"] = min(c["w"], d["width"])
                c["h"] = min(c["h"], d["height"])
                c["x"] = max(0, min(c["x"], d["width"] - c["w"]))
                c["y"] = max(0, min(c["y"], d["height"] - c["h"]))
        else:
            c = self.design["controls"][self._selected]
            if c.get("locked"):
                self.status.configure(
                    text="控件「%s」已鎖定，屬性不可編輯（右鍵解鎖）。" % c["name"])
                self._props_sig = None
                self._sync_props()
                return
            name = var("name", c["name"]).strip() \
                if "name" in self._prop_vars else c["name"]
            _keywords = {"if", "then", "else", "elseif", "end", "for",
                         "next", "while", "wend", "do", "loop", "sub",
                         "function", "event", "call", "dim", "goto", "rem",
                         "select", "case", "exit", "true", "false"}
            if name != c["name"]:
                if not name or any(ch in name
                                   for ch in ' \t=<>+-*/\\&(),."'):
                    # STRING 62314 原文（舊版自創訊息）
                    self.status.configure(
                        text="控件命名不合法或者存在重名，請重新命名。")
                elif name.lower() in _keywords:
                    self.status.configure(
                        text="控件命名不合法或者存在重名，請重新命名。")
                elif any(o is not c and o["name"] == name
                         for o in self.design["controls"]):
                    self.status.configure(
                        text="控件命名不合法或者存在重名，請重新命名。")
                else:
                    c["name"] = name
            if "visible" in self._prop_vars:
                c["visible"] = var("visible") or "是"
            if "enabled" in self._prop_vars:
                c["enabled"] = var("enabled") or "是"
            if "text" in self._prop_vars:
                c["text"] = var("text")
            if "value" in self._prop_vars:
                c["value"] = var("value")
            if "options" in self._prop_vars:
                raw = var("options").strip()
                if raw and not raw.startswith("(") and not raw.startswith("（"):
                    c["options"] = [o.strip() for o in raw.split("|")
                                    if o.strip()]
            # 其他區 props 全欄寫回（顏色正規化）
            props = dict(default_props(c["type"]))
            if isinstance(c.get("props"), dict):
                props.update(c["props"])
            for key in list(props):
                if key in self._prop_vars:
                    value = var(key).strip()
                    if key in ("bg", "fg"):
                        value = value.lstrip("#").upper()
                        if not re.fullmatch(r"[0-9A-F]{6}",
                                                          value):
                            value = props[key]
                    props[key] = value
            c["props"] = props
            if props.get("bg"):
                c["bg"] = props["bg"]
            if c["type"] == "slider":
                c["value"] = props.get("pos", "0")
            elif c["type"] == "timer":
                c["value"] = props.get("interval", "0")
            elif c["type"] == "tab":
                self._sync_tab_pages(c, props)
            for key in ("x", "y", "w", "h"):
                if key in self._prop_vars:
                    try:
                        c[key] = max(0 if key in ("x", "y") else 8,
                                     int(var(key)))
                    except ValueError:
                        pass
            c["w"] = min(c["w"], self.design["width"])
            c["h"] = min(c["h"], self.design["height"])
            c["x"] = max(0, min(c["x"], self.design["width"] - c["w"]))
            c["y"] = max(0, min(c["y"], self.design["height"] - c["h"]))
            # 顯示順序：改值即重排 controls（繪製/Tab 順序）
            try:
                order = int(var("order", str(self._selected + 1)))
            except ValueError:
                order = self._selected + 1
            order = max(1, min(order, len(self.design["controls"])))
            if order - 1 != self._selected:
                ctrl = self.design["controls"].pop(self._selected)
                self.design["controls"].insert(order - 1, ctrl)
                self._selected = order - 1
                self._selected_set = {self._selected}
                self._props_sig = None
        if self._snapshot() != before:
            self._push_history(before)
        self._redraw()
        self._changed()

    @staticmethod
    def _sync_tab_pages(c, props):
        """選項卡：頁數增減選項頁、頁名改目前頁（f040 預設頁1/2）。

        Step16B：頁數上限照 STRING 62340「Tabs 設置選項頁數量，
        範圍：1~100個」（舊版自創上限 20）。"""
        try:
            count = max(1, min(100, int(props.get("page_count", 2))))
        except (TypeError, ValueError):
            count = 2
        props["page_count"] = str(count)
        options = list(c.get("options") or [])
        while len(options) < count:
            options.append("選項頁%d" % (len(options) + 1))
        del options[count:]
        try:
            index = max(0, min(count - 1, int(props.get("page_index", 0))))
        except (TypeError, ValueError):
            index = 0
        props["page_index"] = str(index)
        if props.get("page_name"):
            options[index] = props["page_name"]
        else:
            props["page_name"] = options[index]
        c["options"] = options

    def _canvas_double_click(self, event):
        index = self._hit(*self._to_logical(event))
        if index is not None and \
                self.design["controls"][index]["type"] == "tab":
            self._selected = index
            self._selected_set = {index}
            self._redraw()
            return self.open_tab_pages_dialog(index)
        return None

    def open_tab_pages_dialog(self, index=None):
        """索引標籤控制項設置頁面（DIALOG 568，224x150）。

        標題/確定/取消/「滑鼠按兩下清單可修改選項頁名」照模板；
        新增/刪除選項頁照 STRING 62333「對選項卡進行添加、刪除
        等操作」（按鈕名推定）；頁數上限 100 照 STRING 62340；
        刪除時頁面範圍內有其他控件（中心點落入選項卡範圍，
        推定歸屬）照 STRING 62338 確認。確定才寫回，取消不改。"""
        if index is None:
            index = self._selected
        if index is None or index >= len(self.design["controls"]):
            return None
        ctrl = self.design["controls"][index]
        if ctrl["type"] != "tab":
            return None
        pages = list(ctrl.get("options") or ["選項頁1"])
        win = tk.Toplevel(self)
        win.title("索引標籤控制項設置頁面")  # DIALOG 568
        win.configure(bg=COLOR_BG)
        win.transient(self)
        win.resizable(False, False)
        win.geometry("360x300")  # 224x150 DLU 換算（Linux 字體較寬）
        lst = tk.Listbox(win, font=FONT, height=8, exportselection=False)
        lst.pack(fill="both", expand=True, padx=10, pady=(10, 4))
        name_var = tk.StringVar()
        entry = ttk.Entry(win, textvariable=name_var, font=FONT)
        entry.pack(fill="x", padx=10, pady=2)

        def refresh(select=0):
            lst.delete(0, "end")
            for page in pages:
                lst.insert("end", page)
            if pages:
                select = max(0, min(select, len(pages) - 1))
                lst.selection_set(select)
                lst.activate(select)
                name_var.set(pages[select])

        def current():
            sel = lst.curselection()
            return sel[0] if sel else None

        def rename(_event=None):
            i = current()
            if i is not None:
                name = name_var.get().strip()
                if name:
                    pages[i] = name
                    refresh(i)
            return "break" if _event is not None else None

        def add_page():
            if len(pages) >= 100:  # STRING 62340 範圍 1~100
                # 訊息顯示在對話框內（面板狀態列被模態窗遮住看不到）
                messagebox.showwarning(
                    "索引標籤控制項設置頁面",
                    "Tabs\n設置選項頁數量，範圍：1~100個。", parent=win)
                return
            pages.append("選項頁%d" % (len(pages) + 1))
            refresh(len(pages) - 1)

        def delete_page():
            i = current()
            if i is None or len(pages) <= 1:
                messagebox.showwarning(
                    "索引標籤控制項設置頁面",
                    "設置選項頁數量，範圍：1~100個。", parent=win)
                return
            inside = [o for o in self.design["controls"]
                      if o is not ctrl
                      and ctrl["x"] <= o["x"] + o["w"] // 2
                      <= ctrl["x"] + ctrl["w"]
                      and ctrl["y"] <= o["y"] + o["h"] // 2
                      <= ctrl["y"] + ctrl["h"]]
            if inside and not messagebox.askyesno(
                    "索引標籤控制項設置頁面",
                    "你刪除的選項頁中有控件存在，是否要刪除？",  # 62338
                    parent=win):
                return
            pages.pop(i)
            refresh(min(i, len(pages) - 1))

        def ok():
            rename()
            self._push_history()
            ctrl["options"] = list(pages)
            props = dict(ctrl.get("props") or {})
            props["page_count"] = str(len(pages))
            props["page_index"] = str(current() or 0)
            props["page_name"] = pages[current() or 0]
            ctrl["props"] = props
            self._props_sig = None
            self._redraw()
            self._changed()
            self._sync_props()
            win.destroy()

        lst.bind("<<ListboxSelect>>",
                 lambda _e: name_var.set(
                     pages[current()] if current() is not None else ""))
        # DIALOG 568 提示：滑鼠按兩下清單可修改選項頁名
        lst.bind("<Double-1>",
                 lambda _e: (entry.focus_set(),
                             entry.select_range(0, "end")))
        entry.bind("<Return>", rename)
        bar = ttk.Frame(win)
        bar.pack(fill="x", padx=10, pady=(4, 10))
        ttk.Label(bar, text="滑鼠按兩下清單可修改選項頁名",
                  font=FONT_SMALL).pack(side="left")
        add_btn = ttk.Button(bar, text="新增", width=8,
                             command=add_page)
        add_btn.pack(side="right", padx=2)
        del_btn = ttk.Button(bar, text="刪除", width=8,
                             command=delete_page)
        del_btn.pack(side="right", padx=2)
        ok_btn = ttk.Button(bar, text="確定", width=10, command=ok)
        ok_btn.pack(side="right", padx=2)
        cancel_btn = ttk.Button(bar, text="取消", width=10,
                                command=win.destroy)
        cancel_btn.pack(side="right", padx=2)
        refresh()
        center_window(win, self)
        if _dialog_keys is not None:
            _dialog_keys(win, [lst, entry, add_btn, del_btn, ok_btn,
                               cancel_btn],
                         focus=lst, on_escape=win.destroy,
                         on_return=ok)
        win.grab_set()
        return win

    def _draw_control(self, cv, c, x, y, selected):
        """畫布控件外觀照 video5：標籤純文字、單選○、多選☐、熱鍵
        「無」紅▼、瀏覽框右側資料夾條、滑塊藍鈕刻度、選項頁籤、
        組合/容器圓角框、計時器時鐘圖示；選取 8 黑方塊控點。"""
        w, h, ctype = c["w"], c["h"], c["type"]
        props = dict(default_props(ctype))
        if isinstance(c.get("props"), dict):
            props.update(c["props"])
        fg = "#" + _safe_color(props.get("fg"), "000000")
        cbg = "#" + _safe_color(props.get("bg"))
        font = FONT_SMALL
        text = c.get("text") or ""
        if ctype == "label":
            if not str(props.get("bgstyle", "")).startswith("0"):
                cv.create_rectangle(x, y, x + w, y + h, fill=cbg, outline="")
            cv.create_text(x + 2, y + 2, text=text, anchor="nw",
                           font=font, fill=fg, width=max(10, w - 4))
        elif ctype == "input":
            cv.create_rectangle(x, y, x + w, y + h, fill=cbg,
                                outline="#a0a0a0")
            shown = "*" * len(text) if str(props.get("password")) == "是" \
                else text
            anchor_x = {"1": (x + w // 2, "n"), "2": (x + w - 4, "ne")}.get(  # STRING 62360
                str(props.get("align", "0"))[:1], (x + 4, "nw"))
            cv.create_text(anchor_x[0], y + 3, text=shown,
                           anchor=anchor_x[1], font=font, fill=fg,
                           width=max(10, w - 8))
        elif ctype == "button":
            cv.create_rectangle(x, y, x + w, y + h, fill="#f5f5f5",
                                outline="#a0a0a0")
            cv.create_text(x + w // 2, y + h // 2, text=text, font=font,
                           fill="#222222")
        elif ctype in ("radio", "check"):
            cy = y + min(h, 18) // 2
            if ctype == "radio":
                cv.create_oval(x + 1, cy - 6, x + 13, cy + 6, fill="white",
                               outline="#888888")
                if str(props.get("checked")) == "是":
                    cv.create_oval(x + 4, cy - 3, x + 10, cy + 3,
                                   fill="#333333", outline="")
            else:
                cv.create_rectangle(x + 1, cy - 6, x + 13, cy + 6,
                                    fill="white", outline="#888888")
                if str(props.get("checked")) == "是":
                    cv.create_line(x + 3, cy, x + 6, cy + 4, fill="#1a7d3c",
                                   width=2)
                    cv.create_line(x + 6, cy + 4, x + 11, cy - 4,
                                   fill="#1a7d3c", width=2)
            cv.create_text(x + 16, cy, text=text, anchor="w", font=font,
                           fill="#222222")
        elif ctype in ("group", "container"):
            cv.create_rectangle(x, y + 7, x + w, y + h, fill=cbg,
                                outline="#b0b0b0")
            tw = 8 + 12 * len(text)
            cv.create_rectangle(x + 6, y, x + 6 + tw, y + 14, fill=cbg,
                                outline="")
            cv.create_text(x + 10, y + 7, text=text, anchor="w",
                           font=font, fill=fg)
        elif ctype == "picture":
            cv.create_rectangle(x, y, x + w, y + h, fill="white",
                                outline="#a0a0a0")
            if c.get("value"):
                cv.create_text(x + 4, y + 3, text=str(c["value"]),
                               anchor="nw", font=font, fill="#666666",
                               width=max(10, w - 8))
        elif ctype == "combo":
            cv.create_rectangle(x, y, x + w, y + h, fill=cbg,
                                outline="#a0a0a0")
            try:
                init = int(props.get("initial", -1))
            except (TypeError, ValueError):
                init = -1
            shown = (c["options"][init] if 0 <= init < len(c.get("options")
                     or []) else "")
            cv.create_text(x + 4, y + h // 2, text=shown, anchor="w",
                           font=font, fill="#222222")
            cv.create_line(x + w - 18, y + 2, x + w - 18, y + h - 2,
                           fill="#d0d0d0")
            cv.create_text(x + w - 9, y + h // 2, text="∨", font=font,
                           fill="#666666")
        elif ctype == "tab":
            cv.create_rectangle(x, y + 18, x + w, y + h, fill="white",
                                outline="#a0a0a0")
            tx = x
            for i, page in enumerate(c.get("options") or ["選項頁1"]):
                pw = 14 + 12 * len(page)
                cv.create_rectangle(tx, y, tx + pw, y + 18,
                                    fill="white" if i == 0 else "#ececec",
                                    outline="#a0a0a0")
                cv.create_text(tx + pw // 2, y + 9, text=page, font=font,
                               fill="#222222")
                tx += pw + 2
                if tx > x + w:
                    break
        elif ctype == "timer":
            img = _tool_icon("timer", master=self)
            if img is not None:
                self._icon_refs.append(img)
                cv.create_image(x + 10, y + 10, image=img)
            else:
                cv.create_oval(x + 2, y + 2, x + 18, y + 18, fill="white",
                               outline="#888888")
                cv.create_line(x + 10, y + 10, x + 10, y + 5, fill="#333333")
                cv.create_line(x + 10, y + 10, x + 14, y + 12, fill="#333333")
        elif ctype == "slider":
            lo = _to_float(props.get("min"), 0)
            hi = _to_float(props.get("max"), 10)
            pos = _to_float(props.get("pos"), 0)
            ratio = 0 if hi <= lo else max(0.0, min(1.0, (pos - lo) / (hi - lo)))
            if str(props.get("direction")) == "垂直":
                cx = x + w // 2
                cv.create_line(cx, y + 4, cx, y + h - 4, fill="#c0c0c0",
                               width=3)
                ty = y + 4 + (h - 8) * (1 - ratio)
                cv.create_polygon(cx - 6, ty - 5, cx + 6, ty - 5, cx, ty + 7,
                                  fill="#2e7fd9", outline="#1c5fa8")
            else:
                cy = y + h // 2
                cv.create_line(x + 4, cy, x + w - 4, cy, fill="#c0c0c0",
                               width=3)
                for i in range(11):   # 刻度（f051）
                    tx = x + 4 + (w - 8) * i / 10
                    cv.create_line(tx, cy + 5, tx, cy + 9, fill="#b0b0b0")
                tx = x + 4 + (w - 8) * ratio
                cv.create_polygon(tx - 6, cy - 8, tx + 6, cy - 8, tx, cy + 6,
                                  fill="#2e7fd9", outline="#1c5fa8")
        elif ctype == "progress":
            cv.create_rectangle(x, y, x + w, y + h, fill="white",
                                outline="#a0a0a0")
            lo = _to_float(props.get("min"), 0)
            hi = _to_float(props.get("max"), 100)
            pos = _to_float(props.get("pos"), 0)
            ratio = 0 if hi <= lo else max(0.0, min(1.0, (pos - lo) / (hi - lo)))
            if ratio > 0:
                cv.create_rectangle(x + 1, y + 1, x + 1 + (w - 2) * ratio,
                                    y + h - 1, fill="#2e7fd9", outline="")
        elif ctype == "list":
            cv.create_rectangle(x, y, x + w, y + h, fill=cbg,
                                outline="#a0a0a0")
            for i, opt in enumerate(c.get("options") or []):
                if y + 4 + i * 16 > y + h - 12:
                    break
                cv.create_text(x + 4, y + 4 + i * 16, text=opt, anchor="nw",
                               font=font, fill=fg)
        elif ctype == "hotkey":
            cv.create_rectangle(x, y, x + w, y + h, fill=cbg,
                                outline="#a0a0a0")
            cv.create_text(x + 4, y + h // 2,
                           text=str(c.get("value") or "無"), anchor="w",
                           font=font, fill=fg)
            cv.create_rectangle(x + w - 18, y + 1, x + w - 1, y + h - 1,
                                fill="#f0f0f0", outline="#d0d0d0")
            cv.create_polygon(x + w - 14, y + h // 2 - 3, x + w - 5,
                              y + h // 2 - 3, x + w - 9, y + h // 2 + 4,
                              fill="#d43a2e", outline="")
        elif ctype == "browse":
            cv.create_rectangle(x, y, x + w, y + h, fill=cbg,
                                outline="#a0a0a0")
            cv.create_text(x + 4, y + 3, text=str(c.get("value") or ""),
                           anchor="nw", font=font, fill=fg,
                           width=max(10, w - 34))
            cv.create_rectangle(x + w - 26, y + 1, x + w - 1, y + h - 1,
                                fill="#f7f7f7", outline="#d8d8d8")
            fy = y + h // 2
            cv.create_rectangle(x + w - 21, fy - 5, x + w - 6, fy + 7,
                                fill="#f5c542", outline="#c79a1e")
            cv.create_rectangle(x + w - 21, fy - 8, x + w - 14, fy - 5,
                                fill="#f5c542", outline="#c79a1e")
        if c.get("locked"):
            cv.create_text(x + w, y, text="鎖", anchor="ne", font=font,
                           fill="#888888")
        if selected:
            # video5：黑邊框＋8 黑方塊控點（無名稱標籤、非主題綠）
            cv.create_rectangle(x, y, x + w, y + h, outline="#000000",
                                width=1)
            for hx, hy in self._handle_points(c).values():
                cv.create_rectangle(x - c["x"] + hx - 3, y - c["y"] + hy - 3,
                                    x - c["x"] + hx + 3, y - c["y"] + hy + 3,
                                    fill="#000000", outline="#000000")

    # ---------- 繪製（標尺箭頭＋最佳尺寸＋窗體＋控件）
    def _redraw(self):
        cv = self.canvas
        cv.delete("all")
        W, H = self.design["width"], self.design["height"]
        ox, oy = self._OX, self._OY
        bg = "#" + _safe_color(self.design.get("bg"))
        # 上標尺：←── 605 像素 ──→
        cv.create_line(ox, 14, ox + W, 14, fill="#333333",
                       arrow="both", arrowshape=(8, 10, 4))
        label = "%d 像素" % W
        tw = cv.create_text(ox + W // 2, 14, text=label, font=FONT_SMALL,
                            fill="#222222")
        bbox = cv.bbox(tw)
        cv.create_rectangle(bbox[0] - 6, 4, bbox[2] + 6, 24,
                            fill="white", outline="")
        cv.tag_raise(tw)
        # 左標尺：246 像素（直書）＋下方最佳尺寸
        cv.create_line(16, oy, 16, oy + H, fill="#333333",
                       arrow="both", arrowshape=(8, 10, 4))
        cv.create_rectangle(6, oy + H // 2 - 34, 26, oy + H // 2 + 34,
                            fill="white", outline="")
        cv.create_text(16, oy + H // 2, text="%d 像素" % H, angle=90,
                       font=FONT_SMALL, fill="#222222")
        cv.create_text(16, oy + H + 42, text="最\n佳\n尺\n寸",
                       font=FONT_SMALL, fill="#222222", justify="center")
        # 窗體本體
        cv.create_rectangle(ox, oy, ox + W, oy + H, fill=bg,
                            outline="#8a8a8a", width=1)
        for index, c in enumerate(self.design["controls"]):
            self._draw_control(cv, c, ox + c["x"], oy + c["y"],
                               index == self._selected
                               or index in self._selected_set)
        # 拖拉建立中的橡皮框（video5 f012/f035）
        rect = getattr(self, "_create_rect", None)
        if rect and self._drag and self._drag[0] == "create":
            cv.create_rectangle(ox + rect[0], oy + rect[1],
                                ox + rect[2], oy + rect[3],
                                outline="#333333", dash=(3, 2))
        if self._scale and abs(self._scale - 1.0) > 0.005:
            cv.scale("all", 0, 0, self._scale, self._scale)
        self._sync_props()



# ---------------------------------------------------------------- 新建腳本
def show_new_script_dialog(parent, default_name="我的腳本1"):
    """新建空白腳本對話框（STRING 32963「新建空白腳本」）。

    欄位預設照 66 範例/「我的腳本1.Q」：啟動熱鍵 F10(121)、
    中止熱鍵 F12(123)、循環到按中止鍵為止（DIALOG 136 三種循環方式）。
    確定回傳 dict(name, begin_hotkey, stop_hotkey, repeat_type,
    repeat_number)，取消回傳 None。
    """
    try:
        _ok_parent = parent is not None and parent.winfo_exists()
    except Exception:
        _ok_parent = False
    win = tk.Toplevel(parent if _ok_parent else None)
    win.title("新建空白腳本")  # STRING 32963
    win.configure(bg=COLOR_BG)
    win.resizable(False, False)
    if _ok_parent:
        win.transient(parent)
    result = {}
    name_var = tk.StringVar(value=default_name)
    begin_var = tk.StringVar(value="F10")
    stop_var = tk.StringVar(value="F12")
    repeat_var = tk.IntVar(value=1)
    number_var = tk.StringVar(value="1")
    hour_var = tk.StringVar(value="0")    # DIALOG 136 小時/分鐘/秒
    minute_var = tk.StringVar(value="0")
    second_var = tk.StringVar(value="0")
    rows = [("腳本名稱：", name_var), ("啟動熱鍵：", begin_var),
            ("中止熱鍵：", stop_var)]
    for i, (label, var) in enumerate(rows):
        ttk.Label(win, text=label, font=FONT).grid(
            row=i, column=0, sticky="e", padx=(12, 4), pady=4)
        ttk.Entry(win, textvariable=var, width=24, font=FONT).grid(
            row=i, column=1, sticky="w", pady=4)
    # DIALOG 136「循環執行」：我想讓這些動作 循環__次/循環到按中止鍵為止/循環一段時間
    group = ttk.LabelFrame(win, text="我想讓這些動作")
    group.grid(row=3, column=0, columnspan=2, sticky="ew", padx=12, pady=6)
    ttk.Radiobutton(group, text="循環", variable=repeat_var,
                    value=0).grid(row=0, column=0, sticky="w", padx=8, pady=2)
    ttk.Entry(group, textvariable=number_var, width=8,
              font=FONT).grid(row=0, column=1, pady=2)
    ttk.Label(group, text="次", font=FONT).grid(row=0, column=2, sticky="w")
    ttk.Radiobutton(group, text="循環到按中止鍵為止", variable=repeat_var,
                    value=1).grid(row=1, column=0, columnspan=3,
                                  sticky="w", padx=8, pady=2)
    ttk.Radiobutton(group, text="循環一段時間", variable=repeat_var,
                    value=2).grid(row=2, column=0, sticky="w",
                                  padx=8, pady=2)
    time_row = ttk.Frame(group)
    time_row.grid(row=3, column=0, columnspan=3, sticky="w",
                  padx=(28, 8), pady=2)
    for var, label in ((hour_var, "小時"), (minute_var, "分鐘"),
                       (second_var, "秒")):
        ttk.Entry(time_row, textvariable=var, width=5,
                  font=FONT).pack(side="left")
        ttk.Label(time_row, text=label, font=FONT).pack(
            side="left", padx=(2, 8))

    def _ok():
        name = name_var.get().strip()
        if not name:
            messagebox.showwarning("新建", "請輸入腳本名稱。", parent=win)
            return
        if any(ch in name for ch in '\\/:*?"<>|'):
            # 清單7：STRING 62248 腳本檔案名命名不合法原文
            # （原不驗證，非法字元名稱存檔時才失敗）
            messagebox.showwarning(
                "新建",
                "腳本檔案名已存在或者命名不合法，請重新命名。\r\n"
                "命名不能包含下列任何字元之一：\r\n\\ / : * ? \" < > |",
                parent=win)
            return
        if not begin_var.get().strip() or not stop_var.get().strip():
            # STRING 62032「#1028：沒有指定中止熱鍵！」
            messagebox.showwarning("新建", "#1028：沒有指定中止熱鍵！",
                                   parent=win)
            return
        try:
            number = int(float(number_var.get()))
        except (ValueError, OverflowError):
            number = 0
        if repeat_var.get() == 2:
            # DIALOG 136 小時/分鐘/秒換算總秒數（repeat_number 相容）
            try:
                _h, _m, _sec = (int(hour_var.get() or 0),
                                int(minute_var.get() or 0),
                                int(second_var.get() or 0))
                if min(_h, _m, _sec) < 0:
                    raise ValueError
                number = _h * 3600 + _m * 60 + _sec
            except ValueError:
                number = 0
        if repeat_var.get() in (0, 2) and number <= 0:
            # STRING 112「#1022：循環時間/次數不能為0！」
            messagebox.showwarning("循環執行", "#1022：循環時間/次數不能為0！",
                                   parent=win)
            return
        result.update(name=name, begin_hotkey=begin_var.get().strip(),
                      stop_hotkey=stop_var.get().strip(),
                      repeat_type=repeat_var.get(), repeat_number=number)
        win.destroy()

    bar = ttk.Frame(win)
    bar.grid(row=4, column=0, columnspan=2, pady=(4, 10))
    ttk.Button(bar, text="確 定", width=12, command=_ok).pack(
        side="left", padx=6)
    ttk.Button(bar, text="取 消", width=12,
               command=win.destroy).pack(side="left", padx=6)
    win.bind("<Escape>", lambda _e: win.destroy())
    center_window(win, parent if _ok_parent else None)
    try:
        win.grab_set()
    except tk.TclError:
        pass
    win.wait_window(win)
    return result or None
