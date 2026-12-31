# -*- coding: utf-8 -*-
"""按鍵精靈9 Python 復刻版 Step7 — 界面設計器與運行表單

Step7：畫布右鍵照 MENU 473（剪下/複製/貼上/刪除/置於頂層/置於底層/
鎖定/解鎖）；鎖定控件不可拖曳/刪除（行為推定，選單文字照原文）。
（繁體中文、純 tkinter、原版 icon）。

Step6 照 DIALOG 266「自定義界面」核對：自定義界面區域
（界面最佳尺寸支援605X246像素,VB裡控件尺寸為9075x3690）、
保存/恢復默認/退出按鈕、底部提示原文；新設計預設尺寸 605x246。

設計資料存原版格式（清單33 證據 evidence33_designer.md）：
[SetupUI] Type=1、QUI=表單名稱（如 Form1），設計本體在
[UIPackage] base64 zip 的 v3 OLE/CFB（UI0/CTL%u 具名串流）。
舊版 JSON QUI 仍可讀（相容本復刻舊檔），寫回一律原版格式。
Type=0 為 VB6 OCX 界面（不載入，已知降級）、Type=2 無設置界面。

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
import base64
import configparser
import copy
import json
import os
import re
import threading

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
                  "bg": "F0F0F0", "controls": [],
                  # 清單37 多界面/美化（預設標準外觀、無配色）
                  "appearance": 0, "color_scheme": "",
                  "show_position": 0, "picture": ""}


# ---------------------------------------------------------------- 多界面/美化
# 清單37（新版 2014 簡體 whatsnew/STRING 靜態證據，簡轉繁揭露）：
# 多界面（2014.00）、界面控件視覺美化兩種外觀+七種配色
# （2014.02，STRING 220 簡「配色 - 红/橙/黄/绿/青/蓝/紫」
# 轉繁「紅/橙/黃/綠/青/藍/紫」）、刪除界面確認 STRING 151
# 簡「界面中含有控件，是否删除这个界面？」轉繁如下。
# 外觀名稱、配色色值、ShowPosition 值域 whatsnew 未載，
# 皆推定明標，不宣稱與原版相同。
APPEARANCES = ("標準", "美化")          # 兩種外觀，名稱推定
COLOR_SCHEME_NAMES = ("紅", "橙", "黃", "綠", "青", "藍", "紫")
# 配色色值推定：accent 主色、bg 淺底、header 深色標題、border 邊框
COLOR_SCHEMES = {
    "紅": {"accent": "C0392B", "bg": "FDECEA", "header": "922B21",
           "border": "E6B0AA", "fg": "641E16"},
    "橙": {"accent": "E67E22", "bg": "FEF5E7", "header": "A04000",
           "border": "F5CBA7", "fg": "6E2C00"},
    "黃": {"accent": "B7950B", "bg": "FEF9E7", "header": "7D6608",
           "border": "F9E79F", "fg": "5D4037"},
    "綠": {"accent": "229954", "bg": "EAFAF1", "header": "145A32",
           "border": "A9DFBF", "fg": "145A32"},
    "青": {"accent": "148F77", "bg": "E8F8F5", "header": "0E6251",
           "border": "A3E4D7", "fg": "0E6251"},
    "藍": {"accent": "2471A3", "bg": "EBF5FB", "header": "1A5276",
           "border": "AED6F1", "fg": "1A5276"},
    "紫": {"accent": "7D3C98", "bg": "F4ECF7", "header": "4A235A",
           "border": "D2B4DE", "fg": "4A235A"},
}
SHOW_POSITIONS = ("置中", "左上", "右上", "左下", "右下")  # 值域推定
DELETE_FORM_CONFIRM = "界面中含有控件，是否刪除這個界面？"
_FORM_DEFAULTS = {"title": "腳本設置", "width": 605, "height": 246,
                  "form_name": "Form1", "visible": "是", "enabled": "是",
                  "bg": "F0F0F0", "controls": [],
                  "appearance": 0, "color_scheme": "",
                  "show_position": 0, "picture": ""}


def normalize_appearance(value):
    if isinstance(value, str) and value in APPEARANCES:
        return APPEARANCES.index(value)
    try:
        return 1 if int(float(value)) == 1 else 0
    except (TypeError, ValueError):
        return 0


def normalize_color_scheme(value):
    text = str(value or "").strip()
    if text in COLOR_SCHEMES:
        return text
    # 簡體字容錯（新版簡體檔）：红/黄/绿/蓝 -> 繁體
    text = {"红": "紅", "黄": "黃", "绿": "綠", "蓝": "藍"}.get(text, text)
    return text if text in COLOR_SCHEMES else ""


def normalize_show_position(value):
    """ShowPosition 正規化：int 0-4、中文名、或 "x,y" 字串（推定）。"""
    if isinstance(value, str):
        text = value.strip()
        if text in SHOW_POSITIONS:
            return SHOW_POSITIONS.index(text)
        if re.fullmatch(r"-?\d+\s*,\s*-?\d+", text):
            return text.replace(" ", "")
    try:
        return max(0, min(len(SHOW_POSITIONS) - 1, int(float(value))))
    except (TypeError, ValueError):
        return 0


def scheme_colors(form):
    """表單配色 dict 或 None（未選配色）。
    標準外觀只套 accent/border；美化外觀另套 bg/header（推定）。"""
    if not isinstance(form, dict):
        return None
    scheme = normalize_color_scheme(form.get("color_scheme"))
    if not scheme:
        return None
    colors = dict(COLOR_SCHEMES[scheme])
    if normalize_appearance(form.get("appearance")) == 0:
        colors["bg"] = None
        colors["header"] = None
    return colors


def _ensure_form(form, index=0):
    if not isinstance(form, dict):
        form = {}
    for key, default in _FORM_DEFAULTS.items():
        if key not in form or form[key] is None:
            form[key] = list(default) if isinstance(default, list) \
                else default
    if not isinstance(form.get("controls"), (list, tuple)):
        form["controls"] = []
    form["controls"] = [c for c in form["controls"]
                        if isinstance(c, dict)]
    if not str(form.get("form_name") or "").strip():
        form["form_name"] = "Form%d" % (index + 1)
    form["appearance"] = normalize_appearance(form.get("appearance"))
    form["color_scheme"] = normalize_color_scheme(
        form.get("color_scheme"))
    form["show_position"] = normalize_show_position(
        form.get("show_position"))
    form["picture"] = str(form.get("picture") or "")
    return form


def normalize_forms(design):
    """design dict -> forms 清單（至少一個）。
    design 有 forms 清單時逐一正規化（同名界面自動改名推定）；
    無 forms 時 design 本身即第一個界面（舊單界面相容）。"""
    if not isinstance(design, dict):
        design = {}
    raw = design.get("forms")
    if isinstance(raw, (list, tuple)) and raw:
        forms = [_ensure_form(dict(f) if isinstance(f, dict) else {},
                              i) for i, f in enumerate(raw)]
    else:
        base = {k: v for k, v in design.items() if k != "forms"}
        forms = [_ensure_form(base, 0)]
    seen = set()
    for form in forms:
        name = str(form["form_name"])
        if name.lower() in seen:
            index = 1
            while ("Form%d" % index).lower() in seen:
                index += 1
            form["form_name"] = "Form%d" % index
            name = form["form_name"]
        seen.add(name.lower())
    return forms


def merged_design(forms):
    """forms -> design dict：頂層欄位鏡射第一個界面（舊呼叫端
    parse_design/apply_design/畫布相容），另帶 forms 全清單。"""
    forms = normalize_forms({"forms": forms}) if forms else \
        normalize_forms({})
    design = dict(forms[0])
    design["forms"] = forms
    return design


def validate_form_name(forms, name, exclude_index=None):
    """界面名檢查：回 (ok, 訊息)。非法字元/重名（不分大小寫，
    whatsnew 2014.01 Form 名稱區分大小寫問題已修，推定不分）。"""
    name = str(name or "").strip()
    if not name or name[0].isdigit() or any(
            ch in name for ch in ' \t=<>+-*/\\&(),."'):
        return False, "界面名稱不合法，請重新命名。"
    for i, form in enumerate(forms or []):
        if i != exclude_index and str(
                form.get("form_name") or "").lower() == name.lower():
            return False, "界面名稱已存在，請重新命名。"
    return True, ""


def add_form(forms, name=None):
    """新增界面頁（預設名 FormN 不重名）；回傳新 form dict。"""
    if name:
        ok, _msg = validate_form_name(forms, name)
        if not ok:
            name = None
    if not name:
        index = 1
        while not validate_form_name(forms, "Form%d" % index)[0]:
            index += 1
        name = "Form%d" % index
    form = _ensure_form({"form_name": name, "title": "腳本設置",
                         "controls": []}, len(forms))
    forms.append(form)
    return form


def delete_form(forms, index, confirm=None):
    """刪除界面頁；含控件時先確認（STRING 151 繁中）。
    confirm(text)->bool，未給時含控件視為未確認不刪。
    至少保留一個界面（推定）。回 (ok, 訊息)。"""
    if not forms or not 0 <= index < len(forms):
        return False, "沒有可刪除的界面。"
    if len(forms) <= 1:
        return False, "至少須保留一個界面。"
    if forms[index].get("controls"):
        if confirm is None or not confirm(DELETE_FORM_CONFIRM):
            return False, "已取消刪除界面。"
    del forms[index]
    return True, "界面已刪除。"


def rename_form(forms, index, new_name):
    """界面改名；回 (ok, 訊息)。"""
    if not forms or not 0 <= index < len(forms):
        return False, "沒有可改名的界面。"
    ok, msg = validate_form_name(forms, new_name, exclude_index=index)
    if not ok:
        return False, msg
    forms[index]["form_name"] = str(new_name).strip()
    return True, "界面已改名。"

# Step14 工人H：video5_designer.mp4 逐控件屬性欄（f002-f063，秒數見清單4_H）
# 每型：基本區額外欄、其他區欄位 (key, 欄名, 種類, 預設)
# 種類 text/combo:選項/color/font；進度條影片未建立，預設為 VB 推定。
_FONT = "MS Sans Serif(8)"
_OTHER = {
    "label": [("fg", "文字顏色", "color", "000000"),
              ("bg", "背景顏色", "color", "F0F0F0"),
              ("font", "字體", "font", _FONT),
              ("bgstyle", "背景樣式", "combo:0-透明|1-不透明", "1-不透明"),
              ("autosize", "自動大小", "combo:是|否", "否"),
              # 清單37：標籤 .Alignment 更多對齊（2014.02 whatsnew）；
              # 0-2 照輸入框 STRING 62360，3-8 九宮格推定明標
              ("align", "文本對齊",
               "combo:0-左對齊|1-居中對齊|2-右對齊|3-左上|4-中上|"
               "5-右上|6-左下|7-中下|8-右下", "0-左對齊")],
    "input": [("fg", "文字顏色", "color", "000000"),
              ("bg", "背景顏色", "color", "FFFFFF"),
              ("font", "字體", "font", _FONT),
              ("align", "文本對齊", "combo:0-左對齊|1-居中對齊|2-右對齊", "0-左對齊"),  # STRING 62360
              ("password", "密碼", "combo:是|否", "否"),
              ("multiline", "多行輸入", "combo:是|否", "否"),
              # 清單37：輸入框 .ScrollBars（2014.02）；值域照 VB
              # 推定 0無/1水平/2垂直/3兩者，明標
              ("scrollbars", "捲軸",
               "combo:0-無|1-水平|2-垂直|3-兩者", "0-無")],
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
                  ("browse_style", "瀏覽樣式", "combo:0-標準|1-框架", "1-框架"),  # STRING 62365（清單35 證實，舊標籤誤）
                  # 清單37：容器 .Picture 圖像路徑（2014.02 whatsnew）
                  ("picture", "圖像路徑", "text", "")],
    "timer": [("interval", "時間間隔", "text", "0")],
    "slider": [("max", "最大值", "text", "10"), ("min", "最小值", "text", "0"),
               ("pos", "位置", "text", "0"), ("freq", "滑動頻率", "text", "1"),
               ("direction", "方向", "combo:水準|垂直", "水準")],
    # 進度條：原版屬性建構 VA0x4a2ad0 僅 Orientation（清單35 證實）；
    # 舊 VB 推定 max/min/pos 非原版設計器欄，pos 僅運行期值保留於 props。
    "progress": [("direction", "方向", "combo:水準|垂直", "水準")],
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
               # 預設值語言鍵 CoreLib\\QUI\\Control\\BrowseBox\\Filter
               # 證實「所有檔|*.*」（建構 VA0x6b2cc0，清單35）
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
                # 清單37：兩外觀/七配色/ShowPosition/.Picture
                # （2014.00/2014.02；名稱與值域推定明標見常數區）
                ("其他", [("bg", "背景顏色", "color"),
                          ("appearance", "外觀",
                           "combo:0-標準|1-美化"),
                          ("color_scheme", "配色",
                           "combo:無|紅|橙|黃|綠|青|藍|紫"),
                          ("show_position", "顯示位置",
                           "combo:0-置中|1-左上|2-右上|3-左下|4-右下"),
                          ("picture", "圖像路徑", "text")])]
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
    family = match.group(1)
    # 清單64：原版預設 MS Sans Serif(8) 無中文，tk 退回字型與
    # 設計器畫布（微軟正黑體9）不一致，runtime 文字偏小/截斷。
    if family.lower().replace(" ", "") in ("mssansserif", "microsoftsansserif"):
        return ("微軟正黑體", max(9, size))
    return (family, size)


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



# 清單30：原版 UIPackage 解析（證據 evidence30_designer_qmn_ocr.md）
# [UIPackage] base64 zip -> 條目 UIPackage -> INI 式 UI%u/CTL%u/TypeName。
# CTL 值欄位編排無樣本未解：以已知屬性名（CoreLib\\QUI\\Property 字串群）
# 通用 key=value 擷取，擷取不到的原文保留在 props['_raw']，不編造。
_QUI_PROPS = ("Font","BackColor","TextColor","ZOrder","Height","Width",
              "Top","Left","Enabled","Visible","Name","Caption","AutoSize",
              "BackStyle","Text","MultiLine","PasswordChar","Alignment",
              "Select","ListIndex","List","ListSetting","Tabs","Tab","TabName","Style",
              "Interval","Orientation","TickFrequency","Position","Min",
              "Max","Hotkey","Filter","Path","TypeName")
# 清單34：工廠 VA0x4cc000 只接受 Form+16 型 TypeName（_mbsicmp 不分
# 大小寫，evidence31 §4）；舊別名 static/textbox/trackbar 等無原版
# 證據，移除（未知 TypeName 原版回 NULL 跳過該 CTL）。
_QUI_TYPE_MAP = {"label":"label","inputbox":"input","button":"button",
                 "optionbox":"radio","checkbox":"check",
                 "combobox":"combo","listbox":"list","groupbox":"group",
                 "picturebox":"picture","tabcontrol":"tab","timer":"timer",
                 "slider":"slider","progressbar":"progress",
                 "hotkey":"hotkey","browsebox":"browse","container":"container"}
# 清單34：各型建構子預設（evidence34_designer.md §3，ctor 反組譯）：
# 尺寸 (w,h) 為 inner +0x1c/+0x20；ColorBack 預設 GetSysColor(15)
# COLOR_BTNFACE（典型 F0F0F0），Input/Combo/List/Hotkey/Browse 改
# GetSysColor(5) COLOR_WINDOW（典型 FFFFFF）；ColorText
# GetSysColor(8) COLOR_WINDOWTEXT（典型 000000）。系統色實際值隨
# 主題而異，此處以典型值寫回（推定明標）。
_QUI_CTOR_SIZE = {"label": (81, 21), "input": (81, 21), "button": (81, 27),
                  "radio": (81, 21), "check": (81, 21), "group": (120, 100),
                  "picture": (120, 100), "combo": (100, 21),
                  "tab": (120, 100), "container": (120, 100),
                  "timer": (24, 24), "slider": (120, 33),
                  "progress": (120, 21), "hotkey": (100, 21),
                  "list": (120, 100), "browse": (120, 21)}
_QUI_WINDOW_BG = {"input", "combo", "list", "hotkey", "browse"}

# 清單33：MFC CArchive 編排（證據 evidence33_designer.md）
# Items=CStringArray::Serialize（MFC42 ordinal 541/5829 證實）：
#   WriteCount（<0xFFFF:WORD；否則 WORD 0xFFFF+DWORD）+ 逐項 CString。
# CString（operator<< ordinal 882）：len<255 一 byte；<0xFFFE:0xFF+WORD；
#   否則 0xFF+0xFFFF+DWORD；後接 ANSI bytes（無 NUL）。讀取另支援
#   Unicode 標記 0xFF,0xFFFE 後再讀長度+UTF-16LE（MFC 讀取行為）。
# Pixels（原版自製 CMemFile 衍生類 Serialize VA0x4ce980）：
#   DWORD 長度 + 圖像檔原始 bytes（路徑不存）。
# ContainedItems（原版自製 CMap<CString,int> Serialize VA0x4d72f0）：
#   DWORD 計數 + 逐項（CString 鍵 + DWORD 值）；鍵=內含控件名（推定）、
#   Tab 值=選項頁號（推定）、Container 值語意未解（原樣保留）。
def _mfc_cstring_bytes(value):
    raw = value if isinstance(value, (bytes, bytearray)) else \
        str(value or "").encode("big5", "replace")
    raw = bytes(raw)
    import struct as _st
    if len(raw) < 255:
        return bytes([len(raw)]) + raw
    if len(raw) < 0xFFFE:
        return b"\xff" + _st.pack("<H", len(raw)) + raw
    return b"\xff\xff\xff" + _st.pack("<I", len(raw)) + raw

def _mfc_read_cstring(data, off):
    """回 (str, 新偏移)；格式錯誤 raise ValueError。"""
    import struct as _st
    if off >= len(data):
        raise ValueError("cstring eof")
    n = data[off]; off += 1
    if n == 0xFF:
        if off + 2 > len(data):
            raise ValueError("cstring len eof")
        w = _st.unpack_from("<H", data, off)[0]; off += 2
        if w == 0xFFFE:  # Unicode 標記，由 _mfc_read_cstring_any 處理
            raise ValueError("unicode cstring")
        if w == 0xFFFF:
            if off + 4 > len(data):
                raise ValueError("cstring len32 eof")
            n = _st.unpack_from("<I", data, off)[0]; off += 4
        else:
            n = w
    if off + n > len(data):
        raise ValueError("cstring body eof")
    return data[off:off+n].decode("big5", "replace"), off + n

def _mfc_read_cstring_any(data, off):
    """含 Unicode 標記的完整 CString 讀取。"""
    import struct as _st
    if off + 3 <= len(data) and data[off] == 0xFF and \
            _st.unpack_from("<H", data, off+1)[0] == 0xFFFE:
        off += 3
        # 長度欄同 ANSI 規則，單位為 UTF-16 code unit
        if off >= len(data):
            raise ValueError("unicode cstring eof")
        n = data[off]; off += 1
        if n == 0xFF:
            w = _st.unpack_from("<H", data, off)[0]; off += 2
            if w == 0xFFFF:
                n = _st.unpack_from("<I", data, off)[0]; off += 4
            else:
                n = w
        if off + 2*n > len(data):
            raise ValueError("unicode cstring body eof")
        return data[off:off+2*n].decode("utf-16-le", "replace"), off + 2*n
    return _mfc_read_cstring(data, off)

def _mfc_items_bytes(options):
    import struct as _st
    opts = [str(o) for o in (options or [])]
    if len(opts) < 0xFFFF:
        out = bytearray(_st.pack("<H", len(opts)))
    else:
        out = bytearray(b"\xff\xff" + _st.pack("<I", len(opts)))
    for o in opts:
        out += _mfc_cstring_bytes(o)
    return bytes(out)

def _mfc_parse_items(data, strict=True):
    """CStringArray::Serialize 解析。strict 時尾隨多餘 byte 視為
    格式錯誤（原版 Serialize 恰讀完串流；清單34），呼叫端據此
    保留原文 _mfc_Items 不假裝解析成功。"""
    import struct as _st
    if len(data) < 2:
        raise ValueError("items eof")
    n = _st.unpack_from("<H", data, 0)[0]; off = 2
    if n == 0xFFFF:
        if off + 4 > len(data):
            raise ValueError("items count eof")
        n = _st.unpack_from("<I", data, off)[0]; off += 4
    if n > 100000:
        raise ValueError("items count")
    out = []
    for _ in range(n):
        text, off = _mfc_read_cstring_any(data, off)
        out.append(text)
    if strict and off != len(data):
        raise ValueError("items trailing")
    return out

def _mfc_pixels_bytes(raw):
    import struct as _st
    raw = bytes(raw or b"")
    return _st.pack("<I", len(raw)) + raw

def _mfc_parse_pixels(data, strict=True):
    import struct as _st
    if len(data) < 4:
        raise ValueError("pixels eof")
    n = _st.unpack_from("<I", data, 0)[0]
    if 4 + n > len(data):
        raise ValueError("pixels body eof")
    if strict and 4 + n != len(data):
        raise ValueError("pixels trailing")
    return data[4:4+n]

def _mfc_contained_bytes(mapping):
    import struct as _st
    items = [(str(k), int(v)) for k, v in (mapping or {}).items()]
    out = bytearray(_st.pack("<i", len(items)))
    for k, v in items:
        out += _mfc_cstring_bytes(k)
        out += _st.pack("<i", v)
    return bytes(out)

def _mfc_parse_contained(data, strict=True):
    """回 dict；重複鍵後值覆蓋前值（原版 CMap 讀取 VA0x4d7408
    找到既有節點只改值，清單34 證實）。"""
    out, off = _mfc_parse_contained_len(data)
    if strict and off != len(data):
        raise ValueError("contained trailing")
    return out

def _mfc_parse_contained_len(data):
    """回 (dict, 實際消耗 byte 數)。v2 串流中 ContainedItems 後
    還有其他控件，消耗長度不可用重新編碼長度代替（重複鍵/
    Unicode 鍵重編碼長度不同，清單34 修正）。"""
    import struct as _st
    if len(data) < 4:
        raise ValueError("contained eof")
    n = _st.unpack_from("<i", data, 0)[0]; off = 4
    if n < 0 or n > 100000:
        raise ValueError("contained count")
    out = {}
    for _ in range(n):
        key, off = _mfc_read_cstring_any(data, off)
        if off + 4 > len(data):
            raise ValueError("contained value eof")
        out[key] = _st.unpack_from("<i", data, off)[0]; off += 4
    return out, off

def _colorref_to_rrggbb(value):
    v = int(value) & 0xFFFFFF
    return "%02X%02X%02X" % (v & 0xFF, (v >> 8) & 0xFF, (v >> 16) & 0xFF)

def _rrggbb_to_colorref(text, fallback=0):
    t = str(text or "").strip().lstrip("#")
    if not re.fullmatch(r"[0-9A-Fa-f]{6}", t):
        return fallback
    r, g, b = int(t[0:2], 16), int(t[2:4], 16), int(t[4:6], 16)
    return r | (g << 8) | (b << 16)  # COLORREF 0x00BBGGRR（推定換算）

def _logfont_bytes(font_text):
    """「MS Sans Serif(8)」-> 60B LOGFONTA（lfHeight=-10@8pt 原版預設
    VA0x6ae4d7、lfCharSet=1、其餘 0；大小換算推定）。"""
    import struct as _st
    face, size = _parse_font(font_text)
    height = -10 if size == 8 else -max(1, round(size * 96 / 72))
    buf = bytearray(60)
    _st.pack_into("<i", buf, 0, height)
    buf[23] = 1  # lfCharSet DEFAULT_CHARSET（原版預設值）
    raw = str(face).encode("big5", "replace")[:31]
    buf[28:28+len(raw)] = raw
    return bytes(buf)

def _parse_logfont(data):
    import struct as _st
    if not data or len(data) < 60:
        return None
    face = data[28:60].split(b"\x00")[0].decode("big5", "replace")
    if not face:
        return None
    height = _st.unpack_from("<i", data, 0)[0]
    size = 8 if height == -10 else max(6, round(abs(height) * 72 / 96))
    return "%s(%d)" % (face, size)

# 清單35：Hotkey word 語意證實（builder VA0x4a2eb0、顯示 VA0x46e800、
# 鍵名表 VA0x835918）。Hotkey=VK 虛擬鍵碼、HotkeyMod bit0=Shift、
# bit1=Ctrl、bit2=Alt；顯示順序 Ctrl+Alt+Shift+鍵名；VK=0 顯示
# NoHotkeyText「無」（語言鍵 CoreLib\\QUI\\Control\\Hotkey\\NoHotkeyText）。
_HOTKEY_VK_NAMES = {
    0x14: "CapsLock", 0x10: "Shift", 0x11: "Ctrl", 0x12: "Alt",
    0x5B: "Win", 0x5C: "Win", 0x26: "Up", 0x28: "Down",
    0x25: "Left", 0x27: "Right", 0x2D: "Insert", 0x24: "Home",
    0x21: "PageUp", 0x2E: "Delete", 0x23: "End", 0x22: "PageDown",
    0x08: "BackSpace", 0x0D: "Enter", 0x5D: "Right Mouse",
    0x20: "Space", 0x09: "Tab", 0x1B: "Esc", 0x91: "Scroll Lock",
    0x13: "Pause/Break", 0x90: "Num Lock", 0x6F: "Num /",
    0x6A: "Num *", 0x6D: "Num -", 0x6B: "Num +", 0xBD: "-",
    0xBB: "=", 0xDC: "\\", 0xDB: "[", 0xDD: "]", 0xBA: ";",
    0xDE: "'", 0xBC: ",", 0xBE: ".", 0xBF: "/", 0xC0: "`",
    0x6E: "Num.", 0x2C: "Print Screen", 0xA0: "LeftShift",
    0xA1: "RightShift", 0xA2: "LeftCtrl", 0xA3: "RightCtrl",
    0xA4: "LeftAlt", 0xA5: "RightAlt",
}
_HOTKEY_VK_NAMES.update({0x70 + i: "F%d" % (i + 1) for i in range(12)})
_HOTKEY_VK_NAMES.update({0x60 + i: "Num %d" % i for i in range(10)})


def _hotkey_display(vk, mod):
    """VK/mod word -> 原版顯示字串；VK=0 回「無」。
    VK>0x8000 為 menu item 特殊路徑（VA0x46e800），本復刻未還原，
    顯示空鍵名部分僅修飾鍵（明標降級）。"""
    vk = int(vk or 0) & 0xFFFF
    mod = int(mod or 0) & 0xFFFF
    if not vk:
        return "無"
    parts = []
    if mod & 2:
        parts.append("Ctrl")
    if mod & 4:
        parts.append("Alt")
    if mod & 1:
        parts.append("Shift")
    name = _HOTKEY_VK_NAMES.get(vk)
    if name is None and vk <= 0x8000 and 0x20 < vk < 0x7F \
            and not (0x61 <= vk <= 0x7A):
        name = chr(vk)  # 原版 isprint 且非小寫字母才顯示 %c
    if name:
        parts.append(name)
    return "+".join(parts)


def _parse_hotkey_display(text):
    """顯示字串 -> (vk, mod)；無法辨識回 None。
    接受原版鍵名與本復刻舊顯示名（Backspace/NumLock/Num7 等）相容。"""
    t = str(text or "").strip()
    if not t or t == "無":
        return (0, 0)
    alias = {"backspace": 0x08, "numlock": 0x90, "scrolllock": 0x91,
             "printscreen": 0x2C, "pause": 0x13, "return": 0x0D,
             "escape": 0x1B, "capslock": 0x14}
    rev = {v.lower(): k for k, v in _HOTKEY_VK_NAMES.items()}
    # Win 兩碼取左 Win 0x5B（原版表 0x5b/0x5c 同名，寫回取首個）
    rev["win"] = 0x5B
    mod = 0
    # 鍵名本身含 '+'（Num +）：先抽出尾段再切修飾鍵
    tail = None
    if t.lower().endswith("num +") or t.lower().endswith("num+"):
        tail = "Num +"
        t = t[:t.lower().rfind("num")].rstrip("+ ")
    tokens = [x.strip() for x in t.split("+") if x.strip()]
    if tail:
        tokens.append(tail)
    if not tokens:
        return None
    key = tokens[-1]
    for tok in tokens[:-1]:
        low = tok.lower()
        if low == "ctrl":
            mod |= 2
        elif low == "alt":
            mod |= 4
        elif low == "shift":
            mod |= 1
        else:
            return None
    low = key.lower()
    if low in rev:
        return (rev[low], mod)
    if low in alias:
        return (alias[low], mod)
    if low.startswith("num") and len(low) == 4 and low[3] in "0123456789*+-/.":
        return ({"*": 0x6A, "+": 0x6B, "-": 0x6D, "/": 0x6F,
                 ".": 0x6E}.get(low[3], 0x60 + int(low[3])
                                if low[3].isdigit() else 0), mod)
    if len(key) == 1:
        return (ord(key.upper()), mod)
    return None



def _blob_entry(blob):
    """[UIPackage] base64 zip -> 條目 bytes（失敗回 None）。"""
    import base64, io, zipfile
    try:
        raw = base64.b64decode("".join(str(blob).split()))
        zf = zipfile.ZipFile(io.BytesIO(raw))
        name = next((n for n in zf.namelist()
                     if n.rsplit("/", 1)[-1].lower() == "uipackage"),
                    None)
        return zf.read(name) if name is not None else None
    except Exception:
        return None


def _parse_uipackage_v2(data):
    """清單33：v2 二進位串流完整版（證據 evidence33_designer.md §4）。
    檔頭 DWORD 版本 + DWORD UI 數；每 UI: DWORD CTL 數 + 逐控件：
    CString TypeName、CString Name、BYTE Enable、BYTE Visible、
    BYTE ReadOnly、CString Text、DWORD ZOrder、Rect 16B
    （基礎 VA0x4d6b60：首 byte inner+0x11、次 byte inner+0x10；
    v3 存檔 VA0x4d5740 證實 +0x11=Enable、+0x10=Visible，
    清單34 更正 evidence33 §4 的 Visible/Enable 誤序）。
    各型額外：CheckBox/InputBox BYTE（Checked/Password，VA0x4d6d60）；
    PictureBox Pixels（DWORD 長+bytes）；ComboBox Items
    （DWORD 計數+CString 逐項）+DWORD Selected（VA0x4d6df0）；
    TabControl 同 Combo + ContainedItems（VA0x4d6f00）；
    Container ContainedItems（VA0x4d7010）；其餘無額外欄位。
    4 支原版樣本皆僅 Form 47B，逐 byte 對照見證據檔。"""
    import base64, struct
    off = [0]
    def dword():
        v = struct.unpack_from("<i", data, off[0])[0]; off[0] += 4; return v
    def cstr():
        text, off[0] = _mfc_read_cstring_any(data, off[0]); return text
    try:
        ver = dword()
        if ver > 2:
            return None
        nuis = dword()
        if nuis < 0 or nuis > 64:
            return None
        # 清單37：v2 檔頭 UI 數即多界面數，逐 UI 建 form
        _forms = []
        for _ui in range(nuis):
            design = _ensure_form({"controls": []}, _ui)
            nctl = dword()
            if nctl < 0 or nctl > 512:
                return None
            for _c in range(nctl):
                tname = cstr(); name = cstr()
                if off[0] + 3 > len(data):
                    return None
                enable, visible, readonly = data[off[0]:off[0]+3]
                off[0] += 3
                text = cstr(); zorder = dword()
                left, top, right, bottom = (dword(), dword(), dword(), dword())
                ctype = _QUI_TYPE_MAP.get(tname.lower().replace(" ", ""))
                props = dict(default_props(ctype)) if ctype else {}
                options = []
                # 額外欄位須照原版順序消耗，未知型別無法續讀
                if tname.lower() in ("checkbox", "inputbox"):
                    extra_byte = data[off[0]]; off[0] += 1
                    if ctype == "check":
                        props["_checked"] = extra_byte
                        props["checked"] = "是" if extra_byte == 1 else "否"
                    else:
                        props["_password"] = extra_byte
                        props["password"] = "是" if extra_byte == 1 else "否"
                elif tname.lower() == "picturebox":
                    raw = _mfc_parse_pixels(data[off[0]:], strict=False)
                    off[0] += 4 + len(raw)
                    props["_pixels_b64"] = base64.b64encode(raw).decode()
                elif tname.lower() in ("combobox", "tabcontrol"):
                    count = dword()
                    if count < 0 or count > 100000:
                        return None
                    for _i in range(count):
                        options.append(cstr())
                    selected = dword()
                    props["_selected"] = selected
                    if ctype == "tab":
                        props["page_index"] = str(selected)
                        contained, used = _mfc_parse_contained_len(
                            data[off[0]:])
                        off[0] += used
                        props["_contained"] = contained
                    else:
                        props["initial"] = str(selected)
                elif tname.lower() == "container":
                    contained, used = _mfc_parse_contained_len(data[off[0]:])
                    off[0] += used
                    props["_contained"] = contained
                if tname.lower() == "form":
                    # 清單34：Form 欄位原樣保留（空 Text/尺寸/byte
                    # 欄/ZOrder/Rect 左上），v2 樣本往返逐 byte。
                    design["title"] = text
                    design["form_name"] = name or "Form1"
                    design["width"] = right - left
                    design["height"] = bottom - top
                    design["enabled"] = "是" if enable == 1 else "否"
                    design["visible"] = "是" if visible == 1 else "否"
                    design.update(_form_x=left, _form_y=top,
                                  _form_enable=enable,
                                  _form_visible=visible,
                                  _form_readonly=readonly,
                                  _form_zorder=zorder)
                    continue
                if ctype is None:
                    return None  # 未知型別欄位長度未知，不假裝續讀
                props.update(_zorder=zorder, _enable=enable,
                             _visible=visible, _readonly=readonly,
                             order=str(zorder))
                design["controls"].append({
                    "type": ctype, "name": name, "text": text,
                    "value": text, "options": options, "x": left, "y": top,
                    "w": right-left, "h": bottom-top,
                    "enabled": "是" if enable == 1 else "否",
                    "visible": "是" if visible == 1 else "否",
                    "props": props})
            _apply_contained_page_index(design)
            _forms.append(design)
        return merged_design(_forms) if _forms else None
    except Exception:
        return None

def _apply_contained_page_index(design):
    """Tab ContainedItems 值=選項頁號（推定）：回填控件 page_index。"""
    by_name = {c.get("name"): c for c in design.get("controls", [])}
    for c in design.get("controls", []):
        if c.get("type") != "tab":
            continue
        for name, value in (c.get("props", {}).get("_contained") or {}).items():
            target = by_name.get(name)
            if target is not None:
                target.setdefault("props", {})["page_index"] = str(value)

def _uipackage_blob(entry):
    """entry bytes -> base64(zip 單條目 UIPackage)。
    條目 metadata 照原版樣本（清單35 實測 4 支 .Q）：deflate、
    external_attr 0x80000000、create_system 11、create_version 23、
    extract_version 20、日期為存檔時間（原版 flag_bits 2，
    Python zipfile 寫回清零，非語意；原版 minizip
    VA0x6c5790 寫入；日期非語意）。"""
    import base64, io, time, zipfile
    buf = io.BytesIO()
    info = zipfile.ZipInfo("UIPackage",
                           date_time=time.localtime()[:6])
    info.compress_type = zipfile.ZIP_DEFLATED
    info.external_attr = 0x80000000
    info.create_system = 11
    info.create_version = 23
    info.extract_version = 20
    info.flag_bits = 0x02
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(info, entry)
    return base64.b64encode(buf.getvalue()).decode()


def _ctrl_text_for_store(c):
    """清單64：UIPackage 只存 Text。輸入框預設內容在本復刻
    value 欄（設計器屬性），text 為空時以 value 寫入，否則
    存檔/打包小精靈後預設值消失、界面與設計畫面不一致。"""
    text = str(c.get("text") or "")
    if c.get("type") == "input" and not text:
        return str(c.get("value") or "")
    return text


def _ctrl_checked_for_store(c, props):
    if props.get("checked") == "是" or int(props.get("_checked", 0) or 0) == 1:
        return 1
    # 舊 JSON/範例以 value=1 表示勾選（props.checked 未同步）
    return 1 if str(c.get("value", "")).strip() in ("1", "True", "true", "是") else 0


def _ctrl_selected_for_store(c, props):
    raw = props.get("_selected", props.get("initial", props.get("page_index")))
    try:
        sel = int(float(raw))
    except (TypeError, ValueError):
        sel = -1
    if sel < 0 and c.get("type") in ("combo", "list", "tab"):
        opts = [str(o) for o in (c.get("options") or [])]
        val = str(c.get("value") or "")
        if val in opts:
            return opts.index(val)
    return sel


def _build_uipackage_v2_single(design):
    """清單33：寫回 v2（原版 ≤2 舊路徑可讀；原版現行寫 v3，
    本函式供相容/測試）。欄位序照 _parse_uipackage_v2 證據。
    注意原版 v2 Combo/Tab 存檔路徑漏寫 Items（只寫 Selected，
    VA0x4d6e8c/0x4d6f9c），但讀取路徑要求 Items 在前；本寫回
    照讀取格式寫，否則原版讀回會錯位。回傳 base64 blob。"""
    import base64, io, struct, zipfile
    controls = design.get("controls", []) or []
    out = bytearray(struct.pack("<iii", 2, 1, len(controls) + 1))
    def base(tname, name, text, x, y, w, h, props, item=None):
        item = item or {}
        # v2 byte 欄原版讀寫皆原樣 byte（VA0x4d6b60 不做 ==1
        # 正規化，清單34）；UI 編輯路徑會同步 raw 為 0/1。
        visible = int(props.get("_visible",
                        1 if item.get("visible", "是") == "是" else 0))
        enable = int(props.get("_enable",
                       1 if item.get("enabled", "是") == "是" else 0))
        buf = bytearray(_mfc_cstring_bytes(tname))
        buf += _mfc_cstring_bytes(name)
        buf += bytes([enable & 0xFF, visible & 0xFF,
                      int(props.get("_readonly", 0)) & 0xFF])
        buf += _mfc_cstring_bytes(text)
        buf += struct.pack("<i", int(props.get("_zorder",
                                               props.get("order", 0) or 0)))
        buf += struct.pack("<4i", x, y, x + w, y + h)
        return buf
    form_props = {"_enable": design.get(
                      "_form_enable",
                      1 if design.get("enabled", "是") == "是" else 0),
                  "_visible": design.get(
                      "_form_visible",
                      1 if design.get("visible", "是") == "是" else 0),
                  "_readonly": design.get("_form_readonly", 0),
                  "_zorder": design.get("_form_zorder", 0)}
    out += base("Form", design.get("form_name", "Form1"),
                design.get("title", ""),
                int(design.get("_form_x", 0)),
                int(design.get("_form_y", 0)),
                int(design.get("width", 607)),
                int(design.get("height", 248)), form_props)
    rev = {v: k for k, v in _QUI_TYPE_MAP.items()
           if k in ("label", "inputbox", "button", "optionbox", "checkbox",
                    "groupbox", "picturebox", "combobox", "tabcontrol",
                    "container", "timer", "slider", "progressbar",
                    "hotkey", "listbox", "browsebox")}
    for c in controls:
        props = c.get("props", {}) or {}
        tname = _QUI_TYPE_REV.get(c.get("type"), "Label")
        out += base(tname, c.get("name", ""), _ctrl_text_for_store(c),
                    int(c.get("x", 0)), int(c.get("y", 0)),
                    int(c.get("w", _QUI_CTOR_SIZE.get(
                        c.get("type"), (120, 26))[0])),
                    int(c.get("h", _QUI_CTOR_SIZE.get(
                        c.get("type"), (120, 26))[1])), props, c)
        if c.get("type") == "check":
            out += bytes([_ctrl_checked_for_store(c, props) & 0xFF])
        elif c.get("type") == "input":
            out += bytes([1 if props.get("password") == "是"
                          else int(props.get("_password", 0)) & 0xFF])
        elif c.get("type") == "picture":
            out += _mfc_pixels_bytes(_picture_raw_bytes(c))
        elif c.get("type") in ("combo", "tab"):
            opts = [str(o) for o in (c.get("options") or [])]
            out += struct.pack("<i", len(opts))
            for o in opts:
                out += _mfc_cstring_bytes(o)
            out += struct.pack("<i", _ctrl_selected_for_store(c, props))
            if c.get("type") == "tab":
                out += _mfc_contained_bytes(props.get("_contained") or {})
        elif c.get("type") == "container":
            out += _mfc_contained_bytes(props.get("_contained") or {})
    return _uipackage_blob(bytes(out))


def build_uipackage_v2(design):
    """清單37：多界面 v2 寫回（檔頭 UI 數=N，逐 UI 串接單 UI
    條目的 CTL 段）；單界面照舊。"""
    forms = normalize_forms(design)
    if len(forms) <= 1:
        return _build_uipackage_v2_single(design)
    import struct
    out = bytearray(struct.pack("<ii", 2, len(forms)))
    for form in forms:
        entry = _blob_entry(_build_uipackage_v2_single(
            {k: v for k, v in form.items() if k != "forms"}))
        if entry is None or len(entry) < 8:
            return _build_uipackage_v2_single(design)
        out += entry[8:]      # 去 ver+nuis，留 nctl+控件段
    return _uipackage_blob(bytes(out))


def _picture_raw_bytes(control):
    """PictureBox 圖像 bytes：優先 _pixels_b64（原版 Pixels 還原），
    次之 value 路徑檔內容（原版選圖時載入 memfile，VA0x6afb40）。"""
    import base64
    props = control.get("props", {}) or {}
    if props.get("_pixels_b64"):
        try:
            return base64.b64decode(props["_pixels_b64"])
        except Exception:
            pass
    if props.get("_mfc_Pixels"):
        try:
            return _mfc_parse_pixels(props["_mfc_Pixels"], strict=False)
        except Exception:
            pass
    path = str(control.get("value") or "")
    if path and os.path.isfile(path):
        try:
            with open(path, "rb") as fh:
                return fh.read()
        except OSError:
            pass
    return b""


def _photo_from_control(master, control):
    """清單65：圖像控件顯示用 PhotoImage。存檔/打包後 value 路徑
    不在 UIPackage 內，圖像本體在 Pixels（props._pixels_b64）；
    舊版 runtime/設計器只讀路徑，轉小精靈後圖像變（圖像）佔位、
    設計畫面空白。優先嵌入 bytes，次之路徑檔；BMP 轉 PPM。"""
    raw = _picture_raw_bytes(control)
    if not raw:
        return None
    img = None
    try:
        img = tk.PhotoImage(master=master, data=raw)
    except Exception:
        try:
            from qm_tools import _parse_bmp_simple
            _w, _h, _data = _parse_bmp_simple(raw)
            _rgb = bytearray(len(_data))
            _rgb[0::3] = _data[2::3]
            _rgb[1::3] = _data[1::3]
            _rgb[2::3] = _data[0::3]
            img = tk.PhotoImage(master=master,
                                data=b"P6\n%d %d\n255\n" % (_w, _h)
                                + bytes(_rgb))
        except Exception:
            return None
    try:
        _sx = max(1, img.width() // max(1, int(control.get("w") or 1)))
        _sy = max(1, img.height() // max(1, int(control.get("h") or 1)))
        if max(_sx, _sy) > 1:
            img = img.subsample(max(_sx, _sy), max(_sx, _sy))
    except Exception:
        pass
    return img


# 清單32：v3 UIPackage OLE/CFB 解析＋寫回（證據 evidence31_designer.md §1/§5.2/§8）
# 清單33：Items/Pixels/ContainedItems MFC 編排已逆向實作
# （evidence33_designer.md）；解析失敗才保留原文 props['_mfc_<名>']。
def _cfb_parse(data):
    """CFB -> {path_tuple: bytes} 串流表；失敗回 None。

    清單39-B 依 [MS-CFB] 規格修正（證據：規格公開文本 +
    test_list39b.py 獨立解析器逐項驗證）：
    - 標頭（2.2）：major version 僅 3/4，sector shift 與版本
      對應（v3=9、v4=12），mini sector shift=6、mini cutoff=
      4096 皆規格固定值；sector i 位於 (i+1)*sector_size
      （標頭佔第一個 sector，舊版寫死 512 偏移使 v4 讀錯）。
    - DIFAT/FAT/miniFAT/目錄/串流鏈（2.3-2.6）：鏈結指向
      檔外、循環、或鏈長不足以涵蓋串流大小（截斷檔）一律
      回 None，不拋例外、不回傳截短串流假裝成功。
    真機 COM 相容未驗證（無 v3 原版樣本，明標）。"""
    import struct
    try:
        if len(data) < 512 or data[:8] != bytes.fromhex(
                "d0cf11e0a1b11ae1"):
            return None
        u16 = lambda o: struct.unpack_from("<H", data, o)[0]
        u32 = lambda o: struct.unpack_from("<I", data, o)[0]
        major = u16(26)
        if u16(28) != 0xFFFE or (major, u16(30)) not in ((3, 9), (4, 12)) \
                or u16(32) != 6 or u32(56) != 4096:
            return None
        sec_size = 1 << u16(30); mini_size = 1 << u16(32)
        if len(data) < sec_size or (len(data) - sec_size) % sec_size:
            return None  # 截斷：非整 sector
        n_sec = (len(data) - sec_size) // sec_size
        n_fat, first_dir, mini_cut = u32(44), u32(48), u32(56)
        first_mini_fat, n_mini_fat = u32(60), u32(64)
        first_difat, n_difat = u32(68), u32(72)
        END = 0xFFFFFFFE
        def sec(i):
            return data[(i + 1) * sec_size:(i + 2) * sec_size]
        def valid_id(i):
            return i < n_sec
        # DIFAT（2.4）：標頭 109 項 + DIFAT sector 鏈；鏈本身
        # 即使 num FAT <= 109 也須合法（規格 num DIFAT 與鏈一致）
        difat = [u32(76 + 4 * i) for i in range(109)]
        nxt, seen_difat = first_difat, set()
        for _ in range(n_difat):
            if not valid_id(nxt) or nxt in seen_difat:
                return None
            seen_difat.add(nxt)
            blk = sec(nxt)
            difat += [struct.unpack_from("<I", blk, 4 * i)[0]
                      for i in range(sec_size // 4 - 1)]
            nxt = struct.unpack_from("<I", blk, sec_size - 4)[0]
        if n_difat and nxt != END:
            return None
        if not n_difat and first_difat != END:
            return None
        fat_ids = difat[:n_fat]
        if n_fat == 0 or len(fat_ids) < n_fat \
                or any(not valid_id(i) for i in fat_ids) \
                or len(set(fat_ids)) != n_fat:
            return None
        fat = []
        for fs in fat_ids:
            blk = sec(fs)
            fat += [struct.unpack_from("<I", blk, 4 * i)[0]
                    for i in range(sec_size // 4)]
        def chain(start, table):
            """鏈結表；END 結束回 id 表，壞鏈（檔外/循環/特殊值）回 None。"""
            out, seen, i = [], set(), start
            while i != END:
                if i >= 0xFFFFFFFA or i >= len(table) or i in seen:
                    return None
                seen.add(i); out.append(i); i = table[i]
            return out
        def read_chain(start, size):
            ids = chain(start, fat)
            if ids is None or any(not valid_id(i) for i in ids):
                return None
            raw = b"".join(sec(i) for i in ids)
            return raw[:size] if len(raw) >= size else None
        dir_ids = chain(first_dir, fat)
        if not dir_ids or any(not valid_id(i) for i in dir_ids):
            return None
        dir_bytes = b"".join(sec(i) for i in dir_ids)
        entries = []
        for o in range(0, len(dir_bytes) - 127, 128):
            e = dir_bytes[o:o + 128]
            nlen = struct.unpack_from("<H", e, 64)[0]
            name = e[:nlen - 2].decode("utf-16-le", "replace") \
                if 2 <= nlen <= 64 and nlen % 2 == 0 else ""
            entries.append(dict(name=name, nlen=nlen, typ=e[66],
                                left=struct.unpack_from("<I", e, 68)[0],
                                right=struct.unpack_from("<I", e, 72)[0],
                                child=struct.unpack_from("<I", e, 76)[0],
                                start=struct.unpack_from("<I", e, 116)[0],
                                size=struct.unpack_from("<Q", e, 120)[0]))
        if not entries or entries[0]["typ"] != 5:
            return None
        root = entries[0]
        if root["size"]:
            mini_stream = read_chain(root["start"], root["size"])
            if mini_stream is None:
                return None
        else:
            mini_stream = b""
        if n_mini_fat == 0:
            if first_mini_fat != END:
                return None
            mf_ids = []
        else:
            mf_ids = chain(first_mini_fat, fat)
            if mf_ids is None or len(mf_ids) < n_mini_fat \
                    or any(not valid_id(i) for i in mf_ids[:n_mini_fat]):
                return None
            mf_ids = mf_ids[:n_mini_fat]
        mini_fat = []
        for i in mf_ids:
            blk = sec(i)
            mini_fat += [struct.unpack_from("<I", blk, 4 * j)[0]
                         for j in range(sec_size // 4)]
        def read_stream(e):
            size = e["size"]
            if size == 0:
                return b""
            if size < mini_cut:  # mini stream（2.5：<4096）
                ids = chain(e["start"], mini_fat)
                if ids is None:
                    return None
                out = b"".join(
                    mini_stream[i * mini_size:(i + 1) * mini_size]
                    for i in ids)
                return out[:size] if len(out) >= size else None
            return read_chain(e["start"], size)
        streams = {}
        seen = set()
        def walk(idx, path):
            if idx == 0xFFFFFFFF:
                return True
            if idx >= len(entries) or idx in seen:
                return idx in seen  # 樹循環：止步不掛死（寬容讀）
            seen.add(idx)
            e = entries[idx]
            if e["typ"] in (1, 2) and not e["name"]:
                return False  # 使用中目錄項名稱長度不合法（2.6.1）
            if not walk(e["left"], path):
                return False
            if e["typ"] == 2:
                raw = read_stream(e)
                if raw is None:
                    return False
                streams[path + (e["name"],)] = raw
            if e["typ"] in (1, 5) and e["child"] != 0xFFFFFFFF:
                if not walk(e["child"],
                            path + ((e["name"],) if e["typ"] == 1 else ())):
                    return False
            return walk(e["right"], path)
        if not walk(root["child"], ()):
            return None
        return streams
    except Exception:
        return None

def _parse_uipackage_v3_single(entry):
    """v3：8B 標頭 + CFB；UI%u/CTL%u 具名串流（evidence31 §5.2、
    evidence33 §2/§3）。多 UI 時本復刻只顯示第一個 UI（原版支援
    多界面，本復刻單設計降級明標），其餘 UI 不解析。"""
    import base64, struct
    streams = _cfb_parse(entry[8:])
    if streams is None:
        return None
    # COM 元素名不分大小寫：串流名正規化為原版拼法（清單34）
    _canon = {n.lower(): n for n in (
        "TypeName", "Name", "Enable", "Visible", "ReadOnly", "Text",
        "ColorText", "ColorBack", "Rect", "ZOrder", "Lock", "Font",
        "Transparent", "AutoSize", "Alignment", "Password", "MultiLine",
        "Checked", "Pixels", "Items", "Selected", "ContainedItems",
        "Style", "Interval", "Max", "Min", "Value", "TickFrequency",
        "Orientation", "Progress", "Hotkey", "HotkeyMod", "Path",
        "Filter")}
    uis = {}
    for path, data in streams.items():
        if len(path) == 3 and path[0].upper().startswith("UI") \
                and path[0][2:].isdigit() \
                and path[1].upper().startswith("CTL") \
                and path[1][3:].isdigit():
            uis.setdefault(path[0].upper(), {}).setdefault(
                path[1].upper(), {})[_canon.get(path[2].lower(),
                                                 path[2])] = data
    if not uis:
        return None
    design = dict(DEFAULT_DESIGN); design["controls"] = []
    def i32(st, name, default=0):
        # 原版讀 int32 VA0x4ea3c0：串流存在即 Read 4B 到預設值
        # 所在 slot，短串流只覆寫低位 byte、高位保留預設（清單35）
        d = st.get(name)
        if d is None:
            return default
        buf = bytearray(struct.pack("<i", default))
        buf[:min(4, len(d))] = d[:4]
        return struct.unpack("<i", bytes(buf))[0]
    def ansi(st, name):
        # 原版讀 ANSI VA0x4ea3f0 以 CString 賦值，首個 NUL 截斷
        return st.get(name, b"").split(b"\x00")[0].decode(
            "big5", "replace")
    ui = sorted(uis, key=lambda x: int(x[2:] or 0))[0]
    # 清單35：原版支援多 UI（外層載入 VA0x4afe30 逐 UI 列舉）；
    # 本復刻只編輯第一個，其餘 UI 串流原文保留、寫回原樣重出，
    # 不再遺失。格式 [[CTL名, 串流名, base64], ...] 逐 UI 一組。
    _extra = []
    for _ui in sorted(uis, key=lambda x: int(x[2:] or 0))[1:]:
        _extra.append([[ctl, nm, base64.b64encode(data).decode()]
                       for ctl in sorted(uis[_ui],
                                         key=lambda x: int(x[3:] or 0))
                       for nm, data in sorted(uis[_ui][ctl].items())])
    if _extra:
        design["_extra_uis_b64"] = _extra
    # 清單37：未知串流原文保留（多界面重建時不遺失原版新欄位）
    _unknown = [[ctl, nm, base64.b64encode(data).decode()]
                for ctl in sorted(uis[ui], key=lambda x: int(x[3:] or 0))
                for nm, data in sorted(uis[ui][ctl].items())
                if nm not in _canon.values()]
    if _unknown:
        design["_unknown_streams_b64"] = _unknown
    for ctl in sorted(uis[ui], key=lambda x: int(x[3:] or 0)):
        st = uis[ui][ctl]
        tname = ansi(st, "TypeName"); name = ansi(st, "Name")
        if not tname or not name:
            continue  # 原版：空名整控件載入中止（VA0x4d5900）
        rect = st.get("Rect", b"")
        left, top, right, bottom = (struct.unpack_from("<4i", rect, 0)
                                    if len(rect) >= 16 else (0, 0, 0, 0))
        text = ansi(st, "Text")
        if tname.lower() == "form":
            # 清單34：Form 基礎欄全保留（空 Text/尺寸/Rect 左上/
            # ColorText/ReadOnly/Lock/ZOrder/Font），缺串流時照
            # 原版讀取預設（Enable/Visible=目前值1、ColorBack=
            # GetSysColor(15) 典型 F0F0F0、其餘 0）。
            design["title"] = text
            design["form_name"] = name
            design["width"] = right - left
            design["height"] = bottom - top
            design["_form_colorback"] = i32(
                st, "ColorBack", _rrggbb_to_colorref("F0F0F0"))
            design["_form_colortext"] = i32(st, "ColorText", 0)
            design["bg"] = _colorref_to_rrggbb(design["_form_colorback"])
            design["fg"] = _colorref_to_rrggbb(design["_form_colortext"])
            design["_form_enable"] = i32(st, "Enable", 1)
            design["_form_visible"] = i32(st, "Visible", 1)
            design["_form_readonly"] = i32(st, "ReadOnly", 0)
            design["_form_lock"] = i32(st, "Lock", 0)
            design["_form_zorder"] = i32(st, "ZOrder", 0)
            design["_form_x"], design["_form_y"] = left, top
            design["enabled"] = "是" if design["_form_enable"] == 1 else "否"
            design["visible"] = "是" if design["_form_visible"] == 1 else "否"
            if "Font" in st:
                _fb = bytearray(_logfont_bytes(_FONT))
                _fb[:min(60, len(st["Font"]))] = st["Font"][:60]
                design["_form_font_raw_b64"] = base64.b64encode(
                    bytes(_fb)).decode()
                font = _parse_logfont(bytes(_fb))
                if font:
                    design["font"] = font
            continue
        ctype = _QUI_TYPE_MAP.get(tname.lower().replace(" ", ""))
        if ctype is None:
            continue
        props = dict(default_props(ctype))
        # 缺串流預設照原版讀取：Enable/Visible=建構值1、
        # ColorText=GetSysColor(8)、ColorBack=GetSysColor(15) 或
        # 窗口型 GetSysColor(5)（典型值，_QUI_WINDOW_BG）、
        # ZOrder 讀取預設 0（非目前值，VA0x4d59de）、Lock=目前值0。
        props.update(_zorder=i32(st, "ZOrder"), _enable=i32(st, "Enable", 1),
                     _visible=i32(st, "Visible", 1),
                     _readonly=i32(st, "ReadOnly"), _lock=i32(st, "Lock"),
                     _colortext=i32(st, "ColorText", 0),
                     _colorback=i32(st, "ColorBack", _rrggbb_to_colorref(
                         "FFFFFF" if ctype in _QUI_WINDOW_BG else "F0F0F0")),
                     order=str(i32(st, "ZOrder")))
        if "fg" in props:
            props["fg"] = _colorref_to_rrggbb(props["_colortext"])
        if "bg" in props:
            props["bg"] = _colorref_to_rrggbb(props["_colorback"])
        # 各型額外 int32 讀取預設皆 0（push 0 後呼叫 VA0x4ea3c0，
        # 清單34 逐型核對），與建構預設不同（如 Selected 建構
        # -1、缺串流讀回 0；Slider Max 建構 10、缺串流 0）。
        _extra_by_type = {
            "label": ("Transparent", "AutoSize"),
            "input": ("Alignment", "Password", "MultiLine"),
            "radio": ("Checked",), "check": ("Checked",),
            "combo": ("Selected",), "list": ("Selected",),
            "tab": ("Selected",), "container": ("Style",),
            "timer": ("Interval",),
            "slider": ("Max", "Min", "Value", "TickFrequency",
                       "Orientation"),
            "progress": ("Progress", "Orientation"),
            "hotkey": ("Hotkey", "HotkeyMod"), "browse": ("Style",)}
        for extra in _extra_by_type.get(ctype, ()):
            props["_" + extra.lower()] = i32(st, extra, 0)
        if ctype == "hotkey":
            # 原版 word 欄位（VA0x4d6720 零擴展存、VA0x4d6760
            # 只取低 word 讀，清單34）
            props["_hotkey"] &= 0xFFFF
            props["_hotkeymod"] &= 0xFFFF
        # 原版串流 -> 本復刻屬性欄語意
        if "_checked" in props:
            props["checked"] = "是" if props["_checked"] == 1 else "否"
        if "_selected" in props:
            if ctype == "tab":
                props["page_index"] = str(props["_selected"])
            else:
                props["initial"] = str(props["_selected"])
        if "_interval" in props:
            props["interval"] = str(props["_interval"])
        if ctype == "slider":
            for src, dst in (("_max", "max"), ("_min", "min"),
                             ("_value", "pos"), ("_tickfrequency", "freq")):
                if src in props:
                    props[dst] = str(props[src])
            if "_orientation" in props:
                # Orientation 1=水準、0=垂直（清單34 證實：
                # Slider 建立 style VA0x6b19e0，byte=1 時
                # TBS_HORZ(0)、byte=0 時 TBS_VERT(2)；Progress
                # VA0x6b295c 同理 PBS_HORZ/PBS_VERT(4)。舊映射反了）
                props["direction"] = "水準" if props["_orientation"] == 1 \
                    else "垂直"
        if ctype == "progress":
            props["pos"] = str(props.get("_progress", 0))
            props["direction"] = "水準" if props.get(
                "_orientation") == 1 else "垂直"
        if "_style" in props and "browse_style" in props:
            labels = ("0-標準", "1-框架") if ctype == "container" \
                else ("0-文件", "1-資料夾")
            props["browse_style"] = labels[1] if props["_style"] else labels[0]
        if "_alignment" in props:
            props["align"] = ("0-左對齊", "1-居中對齊", "2-右對齊")[
                min(2, max(0, props["_alignment"]))]
        for src, dst in (("_password", "password"),
                         ("_multiline", "multiline"),
                         ("_autosize", "autosize")):
            if src in props and dst in props:
                props[dst] = "是" if props[src] == 1 else "否"
        if "_transparent" in props and "bgstyle" in props:
            # BackStyle 極性證實（清單35）：builder VA0x49ef62 getter
            # 0x6ae940 byte=1 取 STRING62329 首項「0-透明」、0 取「1-不透明」
            props["bgstyle"] = "0-透明" if props["_transparent"] == 1 \
                else "1-不透明"
        value = text
        if ctype == "hotkey":
            value = _hotkey_display(props.get("_hotkey", 0),
                                    props.get("_hotkeymod", 0))
        if ctype == "browse":
            value = ansi(st, "Path")
            if "Filter" in st:
                props["filter"] = ansi(st, "Filter")
        options = []
        if "Items" in st:
            try:
                options = _mfc_parse_items(st["Items"])
            except Exception:
                props["_mfc_Items"] = st["Items"]  # 解析失敗原文保留
        if "Pixels" in st:
            try:
                raw = _mfc_parse_pixels(st["Pixels"])
                props["_pixels_b64"] = base64.b64encode(raw).decode()
            except Exception:
                props["_mfc_Pixels"] = st["Pixels"]
        if "ContainedItems" in st:
            try:
                props["_contained"] = _mfc_parse_contained(
                    st["ContainedItems"])
            except Exception:
                props["_mfc_ContainedItems"] = st["ContainedItems"]
        if ctype == "tab":
            props["page_count"] = str(len(options))
            _sel = props.get("_selected", 0)
            props["page_name"] = options[_sel] if 0 <= _sel < len(
                options) else ""
            props.setdefault("custom", "更多設置")
        if "Font" in st:
            _fb = bytearray(_logfont_bytes(_FONT))
            _fb[:min(60, len(st["Font"]))] = st["Font"][:60]
            font = _parse_logfont(bytes(_fb))
            if font and "font" in props:
                props["font"] = font
            props["_font_raw_b64"] = base64.b64encode(
                bytes(_fb)).decode()
        item = {"type": ctype, "name": name, "text": text,
                "value": value, "options": options, "x": left, "y": top,
                "w": right-left, "h": bottom-top,
                "enabled": "是" if props["_enable"] == 1 else "否",
                "visible": "是" if props["_visible"] == 1 else "否",
                "props": props}
        if props["_lock"] == 1:
            item["locked"] = 1
        design["controls"].append(item)
    _apply_contained_page_index(design)
    return design

def _cfb_build(streams):
    """streams {path_tuple: bytes} -> CFB bytes（512B sector、mini<4096）。

    清單34 依 [MS-CFB] 規格修正（原版以 COM StgCreateDocfileOnILockBytes
    寫、StgOpenStorageOnILockBytes 讀，evidence31 §1）：
    - 目錄 sibling 樹為紅黑樹，鍵序 = 名稱長度、再名稱大寫
      （[MS-CFB] 2.6.4）；COM OpenStorage/OpenStream 以此鍵序
      在樹上查找，舊版右鏈串接違反 BST 不變量，名稱長度不同
      的串流（如 Name 與 ColorBack、CTL2 與 CTL10）查找會落空。
      中序遍歷 = 鍵序，CTL0..CTL9、CTL10.. 恰為編號序，與原版
      反序列化依 EnumElements 順序處理、首個 CTL 為 Form 的
      行為相容（VA0x4b0197 起不另排序）。
    - 空串流起始 sector = ENDOFCHAIN；storage 起始/大小 = 0；
      root 起始/大小 = mini stream。
    - FAT 超過 109 個 sector 時寫 DIFAT 鏈（舊版截斷損壞）。
    清單39-B 依 [MS-CFB] 規格再修正（test_list39b.py 獨立
    解析器逐項驗證抓到）：
    - 名稱（2.6.1）：1..31 個 UTF-16 code unit（舊版以 Python
      字元數計，星平面字元會溢出 64B 名稱欄寫壞目錄項）、
      不得含 / \\ : ! 或 NUL；sibling 名稱不分大小寫唯一
      （2.6.4 鍵序），重名/storage 與 stream 同名一律拒絕，
      不寫出 COM 查找會落空或歧義的樹。
    - 鍵序以 UTF-16 code unit 計長與逐 unit 大寫（2.6.4），
      不用 Python str.upper() 的展開映射（如 ß->SS）。
    - miniFAT 未用項 = FREESECT（2.5）、目錄 sector 尾端
      未用目錄項 = 名稱長度 0/型別 0/黑色/L,R,C=NOSTREAM
      （2.6.1），舊版皆填 0（miniFAT 0 指向 mini sector 0、
      目錄 L/R/C 0 指向 Root Entry，違反規格）。
    自製 writer 與原版 COM 讀取相容性未真機驗證（明標）。"""
    import struct
    SEC, MINI, CUT = 512, 64, 4096
    FREE, END, FATSEC, DIFSEC = 0xFFFFFFFF, 0xFFFFFFFE, 0xFFFFFFFD, 0xFFFFFFFC
    def name_key(name):
        units = []
        for ch in name:
            up = ch.upper()
            raw = (up if len(up) == 1 else ch).encode("utf-16-le")
            units += [struct.unpack_from("<H", raw, i)[0]
                      for i in range(0, len(raw), 2)]
        return (len(units), tuple(units))
    def check_name(part):
        if not isinstance(part, str) or not part:
            raise ValueError("cfb name empty")
        try:
            units = len(part.encode("utf-16-le")) // 2
        except UnicodeEncodeError:
            raise ValueError("cfb name not encodable: %r" % part)
        if units > 31:
            raise ValueError("cfb name too long")
        if any(c in part for c in "/\\:!\x00"):
            raise ValueError("cfb name forbidden char: %r" % part)
    nodes = [dict(name="Root Entry", typ=5, children=[], data=b"")]
    def ensure(path):
        cur = 0
        for part in path:
            found = None
            for ci in nodes[cur]["children"]:
                if name_key(nodes[ci]["name"]) == name_key(part):
                    if nodes[ci]["name"] != part or nodes[ci]["typ"] != 1:
                        raise ValueError(
                            "cfb sibling name clash: %r" % part)
                    found = ci; break
            if found is None:
                nodes.append(dict(name=part, typ=1, children=[], data=b""))
                found = len(nodes) - 1
                nodes[cur]["children"].append(found)
            cur = found
        return cur
    for path in sorted(streams):
        if not path:
            raise ValueError("cfb stream path empty")
        for part in path:
            check_name(part)
        data = streams[path]
        if not isinstance(data, (bytes, bytearray, memoryview)):
            raise ValueError("cfb stream data not bytes: %r" % (path,))
        parent = ensure(path[:-1])
        for ci in nodes[parent]["children"]:
            if name_key(nodes[ci]["name"]) == name_key(path[-1]):
                raise ValueError(
                    "cfb sibling name clash: %r" % (path[-1],))
        nodes.append(dict(name=path[-1], typ=2, children=[],
                          data=bytes(data)))
        nodes[parent]["children"].append(len(nodes) - 1)
    # 紅黑樹（CLRS 插入）：每組 sibling 以 [MS-CFB] 2.6.4 鍵序為鍵
    def key(idx):
        return name_key(nodes[idx]["name"])
    def build_tree(children):
        """回傳樹根 node index（或 None）；設定 left/right/color。"""
        for ci in children:
            nodes[ci].update(left=None, right=None, parent=None, red=True)
        root = [None]
        def rotate(x, leftward):
            y = nodes[x]["right" if leftward else "left"]
            nodes[x]["right" if leftward else "left"] = \
                nodes[y]["left" if leftward else "right"]
            if nodes[x]["right" if leftward else "left"] is not None:
                nodes[nodes[x]["right" if leftward else "left"]]["parent"] = x
            nodes[y]["parent"] = nodes[x]["parent"]
            if nodes[x]["parent"] is None:
                root[0] = y
            elif x == nodes[nodes[x]["parent"]]["left"]:
                nodes[nodes[x]["parent"]]["left"] = y
            else:
                nodes[nodes[x]["parent"]]["right"] = y
            nodes[y]["left" if leftward else "right"] = x
            nodes[x]["parent"] = y
        for z in children:
            y, x = None, root[0]
            while x is not None:
                y = x
                x = nodes[x]["left" if key(z) < key(x) else "right"]
            nodes[z]["parent"] = y
            if y is None:
                root[0] = z
            elif key(z) < key(y):
                nodes[y]["left"] = z
            else:
                nodes[y]["right"] = z
            # fixup
            while (nodes[z]["parent"] is not None
                   and nodes[nodes[z]["parent"]]["red"]):
                par = nodes[z]["parent"]; grand = nodes[par]["parent"]
                if par == nodes[grand]["left"]:
                    uncle = nodes[grand]["right"]
                    if uncle is not None and nodes[uncle]["red"]:
                        nodes[par]["red"] = nodes[uncle]["red"] = False
                        nodes[grand]["red"] = True; z = grand
                    else:
                        if z == nodes[par]["right"]:
                            z = par; rotate(z, True)
                            par = nodes[z]["parent"]; grand = nodes[par]["parent"]
                        nodes[par]["red"] = False; nodes[grand]["red"] = True
                        rotate(grand, False)
                else:
                    uncle = nodes[grand]["left"]
                    if uncle is not None and nodes[uncle]["red"]:
                        nodes[par]["red"] = nodes[uncle]["red"] = False
                        nodes[grand]["red"] = True; z = grand
                    else:
                        if z == nodes[par]["left"]:
                            z = par; rotate(z, False)
                            par = nodes[z]["parent"]; grand = nodes[par]["parent"]
                        nodes[par]["red"] = False; nodes[grand]["red"] = True
                        rotate(grand, True)
            nodes[root[0]]["red"] = False
        return root[0]
    for n in nodes:
        n["child_root"] = build_tree(n["children"]) if n["children"] else None
    # mini stream 組裝
    mini_fat, mini_data = [], bytearray()
    for n in nodes:
        if n["typ"] == 2 and 0 < len(n["data"]) < CUT:
            start = len(mini_fat)
            chunks = [n["data"][i:i+MINI] for i in range(0, len(n["data"]), MINI)]
            for j, c in enumerate(chunks):
                mini_data += c.ljust(MINI, b"\x00")
                mini_fat.append(start + j + 1 if j < len(chunks)-1 else END)
            n["start"], n["size"] = start, len(n["data"])
        elif n["typ"] == 2:
            n["size"] = len(n["data"])
            if not n["data"]:
                n["start"] = END
    sectors = []
    def alloc(data):
        if not data:
            return END, []
        ids = []
        for i in range(0, len(data), SEC):
            ids.append(len(sectors))
            sectors.append(data[i:i+SEC].ljust(SEC, b"\x00"))
        return ids[0], ids
    chains = {}
    for n in nodes:
        if n["typ"] == 2 and len(n["data"]) >= CUT:
            n["start"], ids = alloc(n["data"]); chains[id(n)] = ids
    root_start, root_ids = alloc(bytes(mini_data))
    nodes[0]["start"], nodes[0]["size"] = root_start, len(mini_data)
    # miniFAT 未用項填 FREESECT 至 sector 邊界（[MS-CFB] 2.5）
    mf_pad = (-len(mini_fat)) % (SEC // 4) if mini_fat else 0
    mf_bytes = b"".join(struct.pack("<I", v) for v in mini_fat) + \
        struct.pack("<I", FREE) * mf_pad
    mf_start, mf_ids = alloc(mf_bytes)
    def dir_entry(n):
        e = bytearray(128)
        nb = n["name"].encode("utf-16-le") + b"\x00\x00"
        e[:len(nb)] = nb
        struct.pack_into("<H", e, 64, len(nb)); e[66] = n["typ"]
        e[67] = 0 if n.get("red") else 1  # 0=紅 1=黑（[MS-CFB] 2.6.1）
        def ref(idx):
            return FREE if idx is None else idx
        struct.pack_into("<III", e, 68, ref(n.get("left")),
                         ref(n.get("right")), ref(n.get("child_root")))
        # CLSID(80..95)/state bits(96..99)/times(100..115) 皆 0
        if n["typ"] == 1:
            struct.pack_into("<I", e, 116, 0)
            struct.pack_into("<Q", e, 120, 0)
        else:
            struct.pack_into("<I", e, 116, n.get("start", END))
            struct.pack_into("<Q", e, 120, n.get("size", 0))
        return bytes(e)
    dir_bytes = b"".join(dir_entry(n) for n in nodes)
    # 目錄 sector 尾端未用目錄項（[MS-CFB] 2.6.1）：名稱長度 0、
    # 型別 0、黑色、left/right/child=NOSTREAM、其餘 0
    unused = bytearray(128)
    unused[67] = 1
    struct.pack_into("<III", unused, 68, FREE, FREE, FREE)
    dir_bytes += bytes(unused) * ((-len(nodes)) % (SEC // 128))
    dir_start, dir_ids = alloc(dir_bytes)
    # FAT / DIFAT sector 數迭代求解
    base_total = len(sectors)
    n_fat, n_difat = 1, 0
    while True:
        need_fat = (base_total + n_fat + n_difat + 127) // 128
        need_difat = max(0, (need_fat - 109 + 126) // 127)
        if need_fat == n_fat and need_difat == n_difat:
            break
        n_fat, n_difat = need_fat, need_difat
    fat_ids = []
    for _ in range(n_fat):
        fat_ids.append(len(sectors)); sectors.append(b"\x00" * SEC)
    difat_ids = []
    for _ in range(n_difat):
        difat_ids.append(len(sectors)); sectors.append(b"\x00" * SEC)
    fat = [FREE] * (n_fat * 128)
    for ids in list(chains.values()) + [root_ids, mf_ids, dir_ids]:
        for a, b in zip(ids, ids[1:]):
            fat[a] = b
        if ids:
            fat[ids[-1]] = END
    for i in fat_ids:
        fat[i] = FATSEC
    for i in difat_ids:
        fat[i] = DIFSEC
    for j, fid in enumerate(fat_ids):
        sectors[fid] = b"".join(struct.pack("<I", v)
                                for v in fat[j*128:(j+1)*128])
    for j, did in enumerate(difat_ids):
        chunk = fat_ids[109 + j*127: 109 + (j+1)*127]
        vals = chunk + [FREE] * (127 - len(chunk)) + \
            [difat_ids[j+1] if j + 1 < len(difat_ids) else END]
        sectors[did] = b"".join(struct.pack("<I", v) for v in vals)
    hdr = bytearray(512)
    hdr[:8] = bytes.fromhex("d0cf11e0a1b11ae1")
    struct.pack_into("<HHHHH", hdr, 24, 0x003E, 0x0003, 0xFFFE, 9, 6)
    struct.pack_into("<III", hdr, 40, 0, n_fat, dir_start)
    struct.pack_into("<I", hdr, 56, CUT)
    struct.pack_into("<II", hdr, 60, mf_start, len(mf_ids))
    struct.pack_into("<II", hdr, 68,
                     difat_ids[0] if difat_ids else END, n_difat)
    for i in range(109):
        struct.pack_into("<I", hdr, 76 + 4*i,
                         fat_ids[i] if i < len(fat_ids) else FREE)
    return bytes(hdr) + b"".join(sectors)

_QUI_TYPE_REV = {"label": "Label", "input": "InputBox", "button": "Button",
                 "radio": "OptionBox", "check": "CheckBox", "group": "GroupBox",
                 "picture": "PictureBox", "combo": "ComboBox", "tab": "TabControl",
                 "container": "Container", "timer": "Timer", "slider": "Slider",
                 "progress": "ProgressBar", "hotkey": "Hotkey", "list": "ListBox",
                 "browse": "BrowseBox"}

def _build_uipackage_v3_single(design):
    """清單33：寫回 v3（8B標頭+CFB，基礎12串流+各型額外串流照
    evidence31 §5.2；Items/Pixels/ContainedItems 照 evidence33
    MFC 編排產生，不再只是帶回原文）。回傳 base64 blob。
    自製 CFB writer 與原版 COM 讀取相容性未真機驗證（明標）。"""
    import base64, io, struct, zipfile
    streams = {}
    def put(ctl, name, data):
        streams[("UI0", ctl, name)] = data
    def _int(props, key, default=0):
        try:
            return int(float(props.get(key, default)))
        except (TypeError, ValueError):
            return default
    def base(ctl, tname, name, text, x, y, w, h, props, item=None,
             ctype=None):
        item = item or {}
        put(ctl, "TypeName", tname.encode("big5", "replace"))
        put(ctl, "Name", str(name or "").encode("big5", "replace"))
        # v3 bool 欄原版讀取 ==1 才真、存檔寫 byte 0/1（清單34）：
        # raw 非 0/1 時照原版往返正規化，不原樣寫回。
        def _bool(raw_key, ui_key):
            if raw_key in props:
                return 1 if _int(props, raw_key, 0) == 1 else 0
            return 1 if item.get(ui_key, "是") == "是" else 0
        for nm, val in (("Enable", _bool("_enable", "enabled")),
                        ("Visible", _bool("_visible", "visible")),
                        ("ReadOnly", 1 if _int(
                            props, "_readonly", 0) == 1 else 0)):
            put(ctl, nm, struct.pack("<i", val))
        put(ctl, "Text", str(text or "").encode("big5", "replace"))
        colortext = props.get("_colortext")
        if colortext is None:
            colortext = _rrggbb_to_colorref(props["fg"]) \
                if props.get("fg") else 0
        colorback = props.get("_colorback")
        if colorback is None:
            if props.get("bg") or item.get("bg"):
                colorback = _rrggbb_to_colorref(
                    props.get("bg") or item["bg"])
            else:
                # 建構預設系統色典型值（清單34，_QUI_WINDOW_BG）
                colorback = _rrggbb_to_colorref(
                    "FFFFFF" if ctype in _QUI_WINDOW_BG else "F0F0F0")
        put(ctl, "ColorText", struct.pack("<i", int(colortext or 0)))
        put(ctl, "ColorBack", struct.pack("<i", int(colorback or 0)))
        put(ctl, "Rect", struct.pack("<4i", x, y, x + w, y + h))
        put(ctl, "ZOrder", struct.pack(
            "<i", _int(props, "_zorder", _int(props, "order", 0))))
        if "_lock" in props:
            lock = 1 if _int(props, "_lock", 0) == 1 else 0
        else:
            lock = 1 if item.get("locked") else 0
        put(ctl, "Lock", struct.pack("<i", lock))
        # Font：原版僅 lfFaceName 非空才寫（VA0x4d586a）；建構
        # 預設 MS Sans Serif(8) 非空，故各型（含 Form/Picture/
        # Timer/Slider/Progress）預設皆寫。props 明確給空字串
        # 才不寫（清單34）。
        if props.get("_font_raw_b64"):
            try:
                put(ctl, "Font", base64.b64decode(props["_font_raw_b64"]))
            except Exception:
                pass
        elif props.get("font"):
            put(ctl, "Font", _logfont_bytes(props["font"]))
        elif "font" not in props:
            put(ctl, "Font", _logfont_bytes(_FONT))
    form_props = {
        "_colorback": design.get("_form_colorback",
                                 _rrggbb_to_colorref(
                                     design.get("bg", "F0F0F0"), 0xF0F0F0)),
        "_colortext": design.get("_form_colortext",
                                 _rrggbb_to_colorref(
                                     design.get("fg", "000000"))),
        "_enable": design.get(
            "_form_enable",
            1 if design.get("enabled", "是") == "是" else 0),
        "_visible": design.get(
            "_form_visible",
            1 if design.get("visible", "是") == "是" else 0),
        "_readonly": design.get("_form_readonly", 0),
        "_lock": design.get("_form_lock", 0),
        "_zorder": design.get("_form_zorder", 0)}
    if design.get("_form_font_raw_b64"):
        form_props["_font_raw_b64"] = design["_form_font_raw_b64"]
    elif design.get("font"):
        form_props["font"] = design["font"]
    base("CTL0", "Form", design.get("form_name", "Form1"),
         design.get("title", ""),
         int(design.get("_form_x", 0)), int(design.get("_form_y", 0)),
         int(design.get("width", 607)), int(design.get("height", 248)),
         form_props, ctype="form")
    def extra_values(c, props):
        """各型額外 int32 串流值：優先 _原版欄，次之本復刻屬性欄。"""
        t = c.get("type")
        # raw 欄（原版串流值）優先；UI 編輯路徑會同步 raw（_props_changed）
        def yes(key, raw_key):
            if raw_key in props:
                return 1 if _int(props, raw_key, 0) == 1 else 0
            return 1 if props.get(key) == "是" else 0
        def digit(key, raw_key):
            if raw_key in props:
                return _int(props, raw_key, 0)
            if key in props and str(props[key])[:1].isdigit():
                return int(str(props[key])[:1])
            return 0
        def num(key, raw_key, default=0):
            if raw_key in props:
                return _int(props, raw_key, default)
            return _int(props, key, default)
        if t == "label":
            transparent = props.get("_transparent")
            if transparent is None and "bgstyle" in props:
                transparent = 1 if str(props["bgstyle"]).startswith("0") else 0
            return {"Transparent": 1 if int(transparent or 0) == 1 else 0,
                    "AutoSize": yes("autosize", "_autosize")}
        if t == "input":
            return {"Alignment": digit("align", "_alignment"),
                    "Password": yes("password", "_password"),
                    "MultiLine": yes("multiline", "_multiline")}
        if t in ("radio", "check"):
            return {"Checked": _ctrl_checked_for_store(c, props)}
        if t in ("combo", "list"):
            return {"Selected": _ctrl_selected_for_store(c, props)}
        if t == "tab":
            return {"Selected": num("page_index", "_selected", 0)}
        if t == "container":
            # 建構預設 Style=1（框架，VA0x6b2432）；缺欄位才用 1
            if "_style" not in props and "browse_style" not in props:
                return {"Style": 1}
            return {"Style": digit("browse_style", "_style")}
        if t == "timer":
            return {"Interval": num("interval", "_interval", 0)}
        if t == "slider":
            # Orientation 1=水準、0=垂直（清單34 證實，見解析處）；
            # 建構預設 1（水準，VA0x6b18fd）、TickFrequency 1。
            if "_orientation" in props:
                orient = 1 if _int(props, "_orientation", 0) == 1 else 0
            elif "direction" in props:
                orient = 0 if props["direction"] == "垂直" else 1
            else:
                orient = 1
            return {"Max": num("max", "_max", 10),
                    "Min": num("min", "_min", 0),
                    "Value": num("pos", "_value",
                                 int(float(c.get("value") or 0))
                                 if str(c.get("value") or "").replace(
                                     ".", "", 1).lstrip("-").isdigit()
                                 else 0),
                    "TickFrequency": num("freq", "_tickfrequency", 1),
                    "Orientation": orient}
        if t == "progress":
            # 原版存檔僅 Orientation，不寫 Progress（證實）；
            # 建構預設 Orientation=1（水準，VA0x6b28cc）
            if "_orientation" in props:
                orient = 1 if _int(props, "_orientation", 0) == 1 else 0
            elif "direction" in props:
                orient = 0 if props["direction"] == "垂直" else 1
            else:
                orient = 1
            return {"Orientation": orient}
        if t == "hotkey":
            # word 欄位零擴展（VA0x4d6720，清單34）；value 顯示
            # 字串與 raw 不一致（使用者編輯）或 raw 缺失時反解
            # （清單35，鍵名表 VA0x835918）
            vk = _int(props, "_hotkey", 0) & 0xFFFF
            mod = _int(props, "_hotkeymod", 0) & 0xFFFF
            shown = str(c.get("value") or "")
            if shown and shown != _hotkey_display(vk, mod):
                parsed = _parse_hotkey_display(shown)
                if parsed is not None:
                    vk, mod = parsed
            return {"Hotkey": vk, "HotkeyMod": mod}
        if t == "browse":
            return {"Style": digit("browse_style", "_style")}
        return {}
    controls = design.get("controls", []) or []
    by_name = {c.get("name"): c for c in controls}
    for i, c in enumerate(controls, 1):
        ctl = "CTL%d" % i
        props = c.get("props", {}) or {}
        base(ctl, _QUI_TYPE_REV.get(c.get("type"), "Label"),
             c.get("name", ""), _ctrl_text_for_store(c),
             int(c.get("x", 0)), int(c.get("y", 0)),
             int(c.get("w", _QUI_CTOR_SIZE.get(c.get("type"),
                                               (120, 26))[0])),
             int(c.get("h", _QUI_CTOR_SIZE.get(c.get("type"),
                                               (120, 26))[1])),
             props, c, ctype=c.get("type"))
        for nm, val in extra_values(c, props).items():
            put(ctl, nm, struct.pack("<i", int(val)))
        if c.get("type") == "browse":
            put(ctl, "Path", str(c.get("value") or "").encode(
                "big5", "replace"))
            put(ctl, "Filter", str(props.get("filter", "所有檔|*.*")).encode(
                "big5", "replace"))
        # MFC 物件串流（清單33 編排實作）
        if c.get("type") in ("combo", "list", "tab"):
            if props.get("_mfc_Items") and not c.get("options"):
                put(ctl, "Items", props["_mfc_Items"])
            else:
                put(ctl, "Items", _mfc_items_bytes(c.get("options") or []))
        if c.get("type") == "picture":
            if props.get("_mfc_Pixels") and not props.get("_pixels_b64"):
                put(ctl, "Pixels", props["_mfc_Pixels"])
            else:
                put(ctl, "Pixels", _mfc_pixels_bytes(_picture_raw_bytes(c)))
        if c.get("type") in ("tab", "container"):
            if props.get("_mfc_ContainedItems") and not props.get("_contained"):
                put(ctl, "ContainedItems", props["_mfc_ContainedItems"])
            else:
                contained = dict(props.get("_contained") or {})
                if c.get("type") == "tab":
                    # page_index 已編輯時同步值（推定語意）
                    for name in list(contained):
                        target = by_name.get(name)
                        if target is not None and \
                                "page_index" in (target.get("props") or {}):
                            contained[name] = _int(
                                target["props"], "page_index",
                                contained[name])
                put(ctl, "ContainedItems", _mfc_contained_bytes(contained))
    # 清單37：未知串流原文重出（UI0）
    for _ctl, _nm, _b64 in design.get("_unknown_streams_b64") or []:
        try:
            streams[("UI0", str(_ctl), str(_nm))] = \
                base64.b64decode(_b64)
        except Exception:
            pass
    # 清單35：其餘 UI 原文重出（UI1..，串流逐 byte 不變）
    for _i, _group in enumerate(design.get("_extra_uis_b64") or [], 1):
        for _ctl, _nm, _b64 in _group:
            try:
                streams[("UI%d" % _i, str(_ctl), str(_nm))] = \
                    base64.b64decode(_b64)
            except Exception:
                pass
    entry = struct.pack("<ii", 3, 0) + _cfb_build(streams)
    return _uipackage_blob(entry)


def _parse_uipackage_v3(entry):
    """清單37：v3 多界面解析。CFB 內 UI0/UI1/... 逐 UI 拆串流
    重組單 UI 條目交單 UI 解析；單 UI 照舊。回傳 merged design
    （頂層=第一界面，forms=全部）。"""
    import struct
    streams = _cfb_parse(entry[8:]) if len(entry) >= 8 else None
    if streams is None:
        return None
    ui_names = sorted({path[0].upper() for path in streams
                       if len(path) == 3
                       and path[0].upper().startswith("UI")
                       and path[0][2:].isdigit()},
                      key=lambda x: int(x[2:] or 0))
    if len(ui_names) <= 1:
        design = _parse_uipackage_v3_single(entry)
        return merged_design([design]) if design else None
    forms = []
    for ui_name in ui_names:
        sub = {("UI0",) + tuple(path[1:]): data
               for path, data in streams.items()
               if len(path) == 3 and path[0].upper() == ui_name}
        form = _parse_uipackage_v3_single(
            struct.pack("<ii", 3, 0) + _cfb_build(sub))
        if form is None:
            return None
        form.pop("_extra_uis_b64", None)
        forms.append(form)
    return merged_design(forms)


def build_uipackage_v3(design):
    """清單37：v3 多界面寫回。逐界面單 UI 建置後把串流改鍵
    UI0->UIi 合併重組 CFB；單界面（含舊 _extra_uis_b64 原文
    保留路徑）照舊。"""
    forms = normalize_forms(design)
    if len(forms) <= 1:
        return _build_uipackage_v3_single(design)
    import struct
    merged = {}
    for index, form in enumerate(forms):
        single = {k: v for k, v in form.items()
                  if k not in ("forms", "_extra_uis_b64")}
        entry = _blob_entry(_build_uipackage_v3_single(single))
        streams = _cfb_parse(entry[8:]) if entry and len(entry) >= 8 \
            else None
        if streams is None:
            return _build_uipackage_v3_single(design)
        for path, data in streams.items():
            if len(path) == 3:
                merged[("UI%d" % index,) + tuple(path[1:])] = data
    return _uipackage_blob(
        struct.pack("<ii", 3, 0) + _cfb_build(merged))


def parse_uipackage(blob):
    """解析原版 [UIPackage] blob，回傳 design dict 或 None。
    清單31 更正：條目為版本 dword＋v2 二進位/v3 OLE，非 INI
    （evidence31_designer.md）；v3 清單32 已實作 CFB 解析。"""
    import base64, io, zipfile
    try:
        raw = base64.b64decode("".join(str(blob).split()))
        zf = zipfile.ZipFile(io.BytesIO(raw))
        name = next((n for n in zf.namelist()
                     if n.rsplit("/",1)[-1].lower()=="uipackage"), None)
        if name is None:
            return None
        entry = zf.read(name)
        if len(entry) >= 4:
            import struct as _st
            _ver = _st.unpack_from("<i", entry, 0)[0]
            if _ver <= 2:
                return _parse_uipackage_v2(entry)
            return _parse_uipackage_v3(entry)  # 清單32：v3 CFB 解析
        text = entry.decode("big5", "replace")
    except Exception:
        return None
    design = dict(DEFAULT_DESIGN); design["controls"] = []
    for line in text.replace("\r","").split("\n"):
        if "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip().upper()
        if not (key.startswith("CTL") or key.startswith("UI")):
            continue
        props = {}
        for prop in _QUI_PROPS:
            m = re.search(r"(?<![A-Za-z])" + re.escape(prop) + r"\s*[=:]\s*([^,;|\]]+)", val, re.I)
            if m:
                props[prop] = m.group(1).strip().strip('"')
        if key.startswith("UI") and not key.startswith("CTL"):
            if props.get("Caption"): design["title"] = props["Caption"]
            for src,dst in (("Width","width"),("Height","height")):
                try: design[dst] = max(16,int(float(props[src])))
                except Exception: pass
            continue
        tname = (props.get("TypeName") or "").strip().lower()
        ctype = _QUI_TYPE_MAP.get(tname.replace(" ",""))
        if ctype is None:
            continue
        def _n(k,d):
            try: return int(float(props.get(k,d)))
            except Exception: return d
        item = {"type": ctype, "name": props.get("Name",""),
                "text": props.get("Caption") or props.get("Text",""),
                "value": props.get("Text",""), "options": [],
                "x": _n("Left",10), "y": _n("Top",10),
                "w": _n("Width",120), "h": _n("Height",26),
                "props": dict(default_props(ctype), _raw=val[:500])}
        design["controls"].append(item)
    return design if design["controls"] else None

# 清單37：外觀/配色/ShowPosition/.Picture/ScrollBars 等新版欄位
# 在原版 UIPackage 的儲存位置未解（新版串流未逆向）；本復刻以
# 自有區段 [QM9PythonUI] JSON 保存（明標自有格式，原版讀取
# 未知區段行為未驗證），全預設時不寫入、不污染舊腳本。
_QM9UI_SECTION = "QM9PythonUI"


def _qm9ui_payload(forms):
    payload = []
    for form in forms:
        entry = {"form_name": form.get("form_name", "")}
        if normalize_appearance(form.get("appearance")):
            entry["appearance"] = 1
        if normalize_color_scheme(form.get("color_scheme")):
            entry["color_scheme"] = form["color_scheme"]
        if normalize_show_position(form.get("show_position")):
            entry["show_position"] = form["show_position"]
        if form.get("picture"):
            entry["picture"] = form["picture"]
        controls = {}
        for ctrl in form.get("controls") or []:
            props = ctrl.get("props") or {}
            extra = {}
            if str(props.get("scrollbars", "0"))[:1] not in ("", "0"):
                extra["scrollbars"] = str(props["scrollbars"])
            if ctrl.get("type") == "label" and \
                    str(props.get("align", "0"))[:1] not in ("", "0"):
                extra["align"] = str(props["align"])
            if props.get("picture"):
                extra["picture"] = str(props["picture"])
            if extra:
                controls[str(ctrl.get("name") or "")] = extra
        if controls:
            entry["controls"] = controls
        if len(entry) > 1:
            payload.append(entry)
    return payload


def _merge_qm9ui(qscript, design):
    """把 [QM9PythonUI] 自有設定併回 forms（依界面名，次序備援）。"""
    raw = getattr(qscript, "extra_sections", {}).get(
        _QM9UI_SECTION, "")
    if not raw:
        return design
    try:
        payload = json.loads(raw)
    except (ValueError, TypeError):
        return design
    if not isinstance(payload, list):
        return design
    forms = normalize_forms(design)
    by_name = {str(f.get("form_name") or "").lower(): f for f in forms}
    for index, entry in enumerate(payload):
        if not isinstance(entry, dict):
            continue
        form = by_name.get(str(entry.get("form_name") or "").lower())
        if form is None and index < len(forms):
            form = forms[index]
        if form is None:
            continue
        for key in ("appearance", "color_scheme", "show_position",
                    "picture"):
            if key in entry:
                form[key] = entry[key]
        _ensure_form(form, index)
        controls = {str(c.get("name") or "").lower(): c
                    for c in form.get("controls") or []}
        for cname, extra in (entry.get("controls") or {}).items():
            ctrl = controls.get(str(cname).lower())
            if ctrl is not None and isinstance(extra, dict):
                ctrl.setdefault("props", {}).update(
                    {str(k): str(v) for k, v in extra.items()})
    return merged_design(forms)


def _design_from_json(data):
    """舊版 JSON QUI 單界面 dict -> form dict（清單37 拆出，
    供 JSON forms 清單逐界面解析）。"""
    design = dict(DEFAULT_DESIGN)
    design["controls"] = []
    if not isinstance(data, dict):
        return design
    design["title"] = str(data.get("title") or design["title"])
    for key in ("form_name", "visible", "enabled", "bg"):
        if data.get(key):
            design[key] = str(data[key])
    for key in ("width", "height"):
        try:
            # 清單64：605x246 是預設尺寸不是上限；舊版夾限使
            # 高度300的界面存檔/打包後變246，底部控件被裁。
            design[key] = max(16, min(2000,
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
        for key in ("enabled", "visible"):
            if ctrl.get(key) in ("是", "否"):
                item[key] = ctrl[key]
        for key in ("visible", "enabled", "bg"):
            if ctrl.get(key):
                item[key] = str(ctrl[key])
        # Step14H：屬性欄 props（文字顏色/字體/選中等）往返保留，缺值補預設
        props = default_props(ctrl["type"])
        if isinstance(ctrl.get("props"), dict):
            props.update({str(k): str(v)
                          for k, v in ctrl["props"].items()
                          if not isinstance(v, (dict, list, tuple))})
            contained = ctrl["props"].get("_contained")
            if isinstance(contained, dict):
                props["_contained"] = {
                    str(k): int(v) for k, v in contained.items()
                    if isinstance(v, (int, float))}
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
    for key in ("appearance", "color_scheme", "show_position",
                "picture"):
        if key in data:
            design[key] = data[key]
    return _ensure_form(design, 0)


def parse_design(qscript):
    """從 qscript 解析設計（多界面 forms，頂層鏡射第一界面）；
    無/損壞回傳預設空設計。"""
    qui = str(_setupui(qscript).get("QUI", "") or "").strip()
    design = None
    if qui:
        try:
            data = json.loads(qui)
        except (ValueError, TypeError):
            data = None
        if isinstance(data, dict):
            raw_forms = data.get("forms")
            if isinstance(raw_forms, (list, tuple)) and raw_forms:
                design = merged_design(
                    [_design_from_json(f) for f in raw_forms])
            else:
                design = merged_design([_design_from_json(data)])
    if design is None:
        # 清單30：原版 Type=1 設計在 [UIPackage]
        blob = getattr(qscript, "extra_sections", {}).get(
            "UIPackage", "")
        design = parse_uipackage(blob) if blob else None
    if design is None:
        design = merged_design([])
    elif "forms" not in design:
        design = merged_design([design])
    return _merge_qm9ui(qscript, design)


def has_design(qscript):
    return any(form.get("controls")
               for form in normalize_forms(parse_design(qscript)))


def _safe_dim(value, fallback):
    try:
        return max(16, int(float(value)))
    except (TypeError, ValueError, OverflowError):
        return fallback


def apply_design(qscript, design):
    """把設計寫回原版格式（清單33，evidence33_designer.md §5）：
    [SetupUI] Type=1、QUI=表單名稱（原版 VA0x44338f/0x443491
    設定 Type=1 並把第一個 Form 的 Name 寫入 +0xa0，存檔寫
    SetupUI\\QUI）；設計本體寫 [UIPackage] v3 blob。
    無控件：Type=2、QUI="" 並移除舊 UIPackage（避免舊設計殘留
    被原版讀回）。舊版 JSON QUI 只讀不寫。"""
    setupui = _setupui(qscript)
    if not isinstance(design, dict):
        return False  # 清單15C：非法 design 原靜默清空既有界面設計
    controls = design.get("controls")
    if controls is None:
        controls = []
    if not isinstance(controls, (list, tuple)) or any(
            not isinstance(c, dict) for c in controls):
        return False  # 同上：controls 損壞不覆寫原設計
    extra = getattr(qscript, "extra_sections", None)
    if not isinstance(extra, dict):
        try:
            qscript.extra_sections = {}
            extra = qscript.extra_sections
        except Exception:
            extra = {}
    # 清單37：多界面 forms（頂層 controls 為第一界面鏡射）
    forms = normalize_forms(design)
    for form in forms:
        if not isinstance(form.get("controls"), (list, tuple)) or any(
                not isinstance(c, dict) for c in form["controls"]):
            return False
        # 空 title 為原版合法值（樣本 Form Text=""），不補預設（清單34）
        if form.get("title") is None:
            form["title"] = "腳本設置"
        form["width"] = _safe_dim(form.get("width"),
                                  DEFAULT_DESIGN["width"])
        form["height"] = _safe_dim(form.get("height"),
                                   DEFAULT_DESIGN["height"])
        form["controls"] = list(form["controls"])
    if not any(form["controls"] for form in forms) and len(forms) <= 1:
        # MENU 447 三種界面模式：0=OCX界面、1=使用按鍵精靈製作界面、
        # 2=沒有設置界面
        setupui["Type"] = "2"
        setupui["QUI"] = ""
        extra.pop("UIPackage", None)
        extra.pop(_QM9UI_SECTION, None)
        return True
    data = merged_design(forms)
    setupui["Type"] = "1"
    setupui["QUI"] = str(forms[0].get("form_name") or "Form1")
    extra["UIPackage"] = build_uipackage_v3(data)
    payload = _qm9ui_payload(forms)
    if payload:
        extra[_QM9UI_SECTION] = json.dumps(payload, ensure_ascii=False)
    else:
        extra.pop(_QM9UI_SECTION, None)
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
    # 清單37：首行指令列攜帶多界面設計＋表單值＋MacroID，
    # 引擎 run() 解析註冊 Form 物件（本復刻自有傳遞格式明標；
    # 主視窗/編輯器/runner 皆經此函式，不需改呼叫端）
    try:
        forms = normalize_forms(parse_design(qscript))
        payload = {
            "macro_id": str(getattr(qscript, "macro_id", "") or
                            (getattr(qscript, "general", {}) or {})
                            .get("MacroID", "")),
            "values": {k: v for k, v in values.items()
                       if not str(k).startswith("_")},
            "forms": [{
                key: form.get(key) for key in (
                    "form_name", "title", "width", "height", "visible",
                    "enabled", "bg", "appearance", "color_scheme",
                    "show_position", "picture")} | {
                "controls": [{
                    key: ctrl.get(key) for key in (
                        "type", "name", "text", "value", "options",
                        "x", "y", "w", "h", "visible", "enabled")} | {
                    "props": {k: v for k, v in
                              (ctrl.get("props") or {}).items()
                              if not str(k).startswith("_")}}
                    for ctrl in form.get("controls") or []]}
                for form in forms]}
        directive = "//QM9PythonForms:" + base64.b64encode(
            json.dumps(payload, ensure_ascii=False).encode(
                "utf-8")).decode("ascii")
        parts.insert(0, directive)
    except Exception:
        pass
    return "\n".join(parts) + suffix


# ---------------------------------------------------------------- 運行表單
# 清單9：設計器 Hotkey 控件擷取正規化（DIALOG 148 msctls_hotkey32
# 按鍵組合；顯示名與 qm_script.hotkey_name 一致可 round-trip）
_HOTKEY_KEYSYM_NAMES = {
    "Return": "Enter", "KP_Enter": "Enter", "Escape": "Esc",
    "Prior": "PageUp", "Next": "PageDown", "space": "Space",
    "BackSpace": "BackSpace", "Delete": "Delete", "Insert": "Insert",
    "Caps_Lock": "CapsLock", "Num_Lock": "Num Lock",
    "Scroll_Lock": "Scroll Lock", "Pause": "Pause/Break",
    "Print": "Print Screen", "Sys_Req": "Print Screen",
    "semicolon": ";", "equal": "=", "comma": ",", "minus": "-",
    "period": ".", "slash": "/", "grave": "`", "bracketleft": "[",
    "backslash": "\\", "bracketright": "]", "apostrophe": "'",
    "KP_Multiply": "Num *", "KP_Add": "Num +", "KP_Subtract": "Num -",
    "KP_Decimal": "Num.", "KP_Divide": "Num /",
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
        name = "Num " + keysym[3:]  # 原版鍵名表「Num 7」格式
    elif len(keysym) == 1:
        name = keysym.upper()
    else:
        name = _HOTKEY_KEYSYM_NAMES.get(keysym, keysym)
    return "+".join(mods + [name])


class _SetupForm(tk.Toplevel):
    def __init__(self, parent, qscript=None, values=None, design=None,
                 form_index=0, on_close=None, modal=True):
        super().__init__(parent)
        # 清單37：design 可為 merged design（取 form_index 頁）或
        # 單一 form dict（Live Form 管理器）；否則由 qscript 解析
        if isinstance(design, dict) and design.get("forms"):
            _forms = normalize_forms(design)
            self.design = _forms[max(0, min(form_index,
                                            len(_forms) - 1))]
        elif isinstance(design, dict) and "controls" in design:
            self.design = _ensure_form(dict(design), form_index)
        else:
            _forms = normalize_forms(parse_design(qscript))
            self.design = _forms[max(0, min(form_index,
                                            len(_forms) - 1))]
        self._on_close = on_close
        self._modal = modal
        self._widgets = {}
        self.result = None
        self._vars = {}
        # command.xml Form.Load：窗體加載事件，確定時一併帶出執行
        # （原版即時觸發，表單確定帶出為推定近似，與其他事件一致）
        self._pending_event = "%s.Load" % self.design.get("form_name",
                                                          "Form1")
        self._pending_events = [self._pending_event]
        self._text_widgets = {}    # 多行輸入框（確定時同步，未失焦不遺失）
        self._initializing = True  # 建構期選取不觸發 SelectChange
        self.title(self.design.get("title") or "腳本設置")
        # 清單37 配色套用運行界面：美化外觀套淺底，標準僅主色
        self._scheme = scheme_colors(self.design)
        _bg = "#" + _safe_color(
            (self._scheme or {}).get("bg") or self.design.get("bg"))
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
        self._body = body
        # 清單37 窗體 .Picture：圖像路徑存在時作背景（推定鋪底）
        _pic = str(self.design.get("picture") or "")
        if _pic and os.path.isfile(_pic):
            try:
                _img = tk.PhotoImage(master=self, file=_pic)
                self._icon_refs.append(_img)
                tk.Label(body, image=_img, bg=self._form_bg).place(
                    x=0, y=0)
            except Exception:
                pass
        values = values if isinstance(values, dict) else {}
        radio_groups = {}
        for ctrl in self.design["controls"]:
            self._place(body, ctrl, values, radio_groups)
        bar = tk.Frame(self, bg=self._form_bg)
        bar.pack(pady=(0, 10))
        for text, icon_name, func in (("確定", "run", self._ok),
                                      ("取消", "stop", self._cancel)):
            img = get_icon(icon_name, master=self)
            if self._scheme:
                # 配色主色按鈕（推定樣式）
                tk.Button(bar, text=text, width=12, command=func,
                          bg="#" + self._scheme["accent"], fg="white",
                          activebackground="#" + self._scheme["accent"],
                          relief="flat", font=FONT_SMALL).pack(
                              side="left", padx=6)
            elif img is not None:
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
        self._apply_show_position()
        try:
            self.deiconify()
            self.lift()
            self.focus_set()
        except tk.TclError:
            pass
        if modal:
            try:
                self.grab_set()
            except tk.TclError:
                pass  # 視窗尚不可見時 grab 失敗不應使表單建立崩潰

    def _apply_show_position(self):
        """ShowPosition 顯示位置（值域推定：0置中/1左上/2右上/
        3左下/4右下/"x,y"）；置中沿用 center_window 結果。"""
        pos = normalize_show_position(self.design.get("show_position"))
        if pos == 0:
            return
        try:
            self.update_idletasks()
            w, h = self.winfo_width(), self.winfo_height()
            sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
            if isinstance(pos, str):
                x, y = (int(v) for v in pos.split(","))
            else:
                x = 0 if pos in (1, 3) else max(0, sw - w)
                y = 0 if pos in (1, 2) else max(0, sh - h)
            self.geometry("+%d+%d" % (x, y))
        except Exception:
            pass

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
            # 清單37 標籤 .Alignment：0左/1中/2右、3-8 九宮格推定
            _align = str(props.get("align", "0"))[:1]
            _anchor = {"0": "w", "1": "center", "2": "e", "3": "nw",
                       "4": "n", "5": "ne", "6": "sw", "7": "s",
                       "8": "se"}.get(_align, "w")
            widget = tk.Label(body, text=ctrl["text"], font=_font, fg=_fg,
                              bg=self._form_bg if str(props.get(
                                  "bgstyle", "")).startswith("0") else _cbg,
                              anchor=_anchor, wraplength=max(10, w - 4),
                              justify={"1": "center", "2": "right",
                                       "4": "center", "5": "right",
                                       "7": "center", "8": "right"}.get(
                                           _align, "left"))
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
                # 清單37 輸入框 .ScrollBars（推定 0無/1水平/2垂直/3兩者）
                _bars = str(props.get("scrollbars", "0"))[:1]
                if _bars in ("1", "2", "3"):
                    widget = tk.Frame(body, bg=_cbg)
                    _text = tk.Text(widget, font=_font, fg=_fg, bg=_cbg,
                                    wrap="none" if _bars in ("1", "3")
                                    else "word")
                    _text.insert("1.0", str(default))
                    self._text_widgets[name] = _text
                    if _bars in ("2", "3"):
                        _vs = ttk.Scrollbar(widget, orient="vertical",
                                            command=_text.yview)
                        _text.configure(yscrollcommand=_vs.set)
                        _vs.pack(side="right", fill="y")
                    if _bars in ("1", "3"):
                        _hs = ttk.Scrollbar(widget, orient="horizontal",
                                            command=_text.xview)
                        _text.configure(xscrollcommand=_hs.set)
                        _hs.pack(side="bottom", fill="x")
                    _text.pack(side="left", fill="both", expand=True)
                    _text.bind("<FocusOut>",
                               lambda _e, t=_text, v=var:
                               v.set(t.get("1.0", "end-1c")))
                else:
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
            widget = tk.Button(body, text=ctrl["text"] or name, font=_font,
                               fg=_fg, bg=_cbg,
                               command=lambda n=name: self._button(n))
        elif ctype == "check":
            # 已傳入值優先於 checked 預設（舊版 or 使傳入 0 仍被勾選）
            var = tk.BooleanVar(value=(
                str(default) not in ("", "0", "False", "false", "否", "No")
                if name in values else str(props.get("checked")) == "是"))
            self._vars[name] = var
            widget = tk.Checkbutton(
                body, text=ctrl["text"], variable=var, font=_font,
                fg=_fg, bg=self._form_bg, activebackground=self._form_bg, anchor="w",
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
            widget = tk.Radiobutton(
                body, text=ctrl["text"], variable=var, value=name,
                font=_font, fg=_fg, bg=self._form_bg, anchor="w",
                activebackground=self._form_bg,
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
                                  values=ctrl["options"], font=_font)
            widget.bind("<<ComboboxSelected>>",
                        lambda _e, n=name: self._note_event(
                            n, "SelectChange"))
        elif ctype == "group":
            widget = ttk.LabelFrame(body, text=ctrl["text"])
        elif ctype == "picture":
            # 清單65：嵌入 Pixels 優先（打包後路徑不存在）
            img = _photo_from_control(self, ctrl)
            if img is not None:
                self._icon_refs.append(img)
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
            for opt in ctrl["options"] or ["選項頁1"]:
                page = ttk.Frame(widget)
                widget.add(page, text=opt)
            _pages = ctrl["options"] or ["選項頁1"]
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
            # 清單65：設計畫面有容器標題，runtime Frame 無標題不一致
            widget = ttk.LabelFrame(body, text=ctrl["text"])
            # 清單37 容器 .Picture 圖像路徑（推定鋪底顯示）
            _cpic = str(props.get("picture") or "")
            if _cpic and os.path.isfile(_cpic):
                try:
                    _cimg = tk.PhotoImage(master=self, file=_cpic)
                    self._icon_refs.append(_cimg)
                    tk.Label(widget, image=_cimg).place(x=0, y=0)
                except Exception:
                    pass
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
            if name not in values and str(default) not in (ctrl["options"] or []):
                # 清單65：Selected 存 props.initial（同下拉框），
                # 舊版只看 value，轉小精靈後預設選取消失
                try:
                    _init = int(props.get("initial", -1))
                except (TypeError, ValueError):
                    _init = -1
                if 0 <= _init < len(ctrl["options"] or []):
                    default = ctrl["options"][_init]
            var = tk.StringVar(value=str(default))
            self._vars[name] = var
            widget = tk.Listbox(body, font=_font, exportselection=False)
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
            widget = tk.Entry(body, textvariable=var, font=_font, fg=_fg, bg=_cbg)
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
            tk.Entry(widget, textvariable=var, font=_font, fg=_fg, bg=_cbg).pack(
                side="left", fill="x", expand=True)
        if widget is not None:
            widget.place(x=x, y=y, width=w, height=h)
            self._widgets[name] = widget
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
        if self._on_close is not None:
            self._on_close(self.result)
        self.destroy()

    def _button(self, name):
        self._note_event(name, "Click")
        self._ok()

    def _cancel(self):
        self.result = None
        if self._on_close is not None:
            self._on_close(None)
        self.destroy()


def show_setup_form(parent, qscript, values=None, form_index=0):
    """彈出界面設計表單（模態，預設第一界面）。回傳值 dict 或
    None（取消/無設計）。"""
    if not has_design(qscript) and not form_index:
        return None
    # 清單15C：parent 為 None/已銷毀原 AttributeError/TclError；
    # parent 不可見（withdrawn）時 transient 表單跟著不可見，
    # modal grab 使整個程式像掛住——改以無 parent 建立並置前。
    try:
        _ok_parent = parent is not None and parent.winfo_exists() \
            and parent.winfo_viewable()
    except Exception:
        _ok_parent = False
    form = _SetupForm(parent if _ok_parent else None, qscript, values,
                      form_index=form_index)
    form.wait_window(form)
    return form.result


# ---------------------------------------------------------------- Live 界面
class FormWindowManager:
    """清單37：引擎 Form.Show/ShowModal/Hide/Close 的 UI 管理器。
    引擎在工作執行緒呼叫 handle()，本管理器 marshal 到 tk 主
    執行緒（parent.after）；ShowModal 阻塞引擎執行緒等視窗關閉
    （確定回 True、取消/關閉回 False，推定）。視窗值同步回
    引擎控件物件。"""

    def __init__(self, parent):
        self.parent = parent
        self.windows = {}          # 界面名小寫 -> _SetupForm

    def handle(self, form, action, control=None, prop=None):
        if threading.current_thread() is threading.main_thread():
            return self._handle_main(form, action, control, prop)
        done = threading.Event()
        box = {}

        def run():
            try:
                box["result"] = self._handle_main(
                    form, action, control, prop)
            except Exception as exc:      # UI 錯誤不掛引擎執行緒
                box["result"] = False
                box["error"] = exc
            finally:
                done.set()

        try:
            self.parent.after(0, run)
        except Exception:
            return False
        # ShowModal 須等使用者操作；其餘等建立完成（hwnd 可用）
        done.wait(timeout=None if action == "show_modal" else 10)
        return box.get("result", False)

    def _sync_back(self, form, values):
        if isinstance(values, dict):
            for ctrl in form.controls.values():
                if ctrl.name in values:
                    ctrl._set_value(values[ctrl.name])
        form.visible = False
        self.windows.pop(form.name.lower(), None)
        form.widget = None
        for ctrl in form.controls.values():
            ctrl.widget = None

    def _handle_main(self, form, action, control, prop):
        key = form.name.lower()
        window = self.windows.get(key)
        if action in ("show", "show_modal"):
            if window is not None and window.winfo_exists():
                window.deiconify()
                window.lift()
                if action == "show_modal":
                    window.grab_set()
                    window.wait_window(window)
                    return bool(form.result)
                return True
            values = {ctrl.name: ctrl._value()
                      for ctrl in form.controls.values()}
            result_box = {}

            def on_close(result, form=form, box=result_box):
                box["result"] = result is not None
                form.result = box["result"]
                self._sync_back(form, result)

            window = _SetupForm(self.parent, values=values,
                                design=form.data, on_close=on_close,
                                modal=(action == "show_modal"))
            self.windows[key] = window
            form.widget = window
            for ctrl in form.controls.values():
                ctrl.widget = window._widgets.get(ctrl.name)
            if action == "show_modal":
                window.wait_window(window)
                return bool(result_box.get("result"))
            return True
        if window is None or not window.winfo_exists():
            self.windows.pop(key, None)
            return True
        if action == "hide":
            window.withdraw()
            form.visible = False
            return True
        if action == "close":
            try:
                values = window._collect()
            except Exception:
                values = None
            self._sync_back(form, values)
            window.destroy()
            return True
        if action == "set_prop":
            self._apply_prop(form, window, control, prop)
            return True
        return True

    def _apply_prop(self, form, window, control, prop):
        """運行期屬性賦值反映到已開視窗（基本欄位，推定）。"""
        try:
            if control is None:
                if prop in ("text", "caption", "title"):
                    window.title(form.data.get("title") or "")
                elif prop == "picture":
                    pass    # 背景圖重載未實作（明標未解）
                return
            widget = window._widgets.get(control.name)
            if widget is None:
                return
            if prop in ("text", "caption", "value", "checked",
                        "listindex"):
                var = window._vars.get(control.name)
                if var is not None:
                    var.set(control._value())
                if control.ctype == "label":
                    widget.configure(text=control.data.get("text") or "")
                elif control.ctype == "button":
                    widget.configure(
                        text=control.data.get("text") or control.name)
            elif prop in ("left", "top", "width", "height", "x", "y"):
                widget.place(x=control.data.get("x", 0),
                             y=control.data.get("y", 0),
                             width=control.data.get("w", 100),
                             height=control.data.get("h", 26))
            elif prop == "visible":
                if control.data.get("visible") == "否":
                    widget.place_forget()
                else:
                    widget.place(x=control.data.get("x", 0),
                                 y=control.data.get("y", 0),
                                 width=control.data.get("w", 100),
                                 height=control.data.get("h", 26))
            elif prop == "enabled":
                state = "disabled" if control.data.get(
                    "enabled") == "否" else "normal"
                try:
                    widget.configure(state=state)
                except tk.TclError:
                    pass
        except Exception:
            pass


def attach_engine_forms(engine, parent, qscript=None):
    """把 Live 界面管理器＋MacroID 接到引擎（runner 用）。
    Form 物件本身由 prepare_run_code 指令列在 run() 註冊，
    管理器以界面名對應，不依賴物件同一性。回傳管理器。"""
    manager = FormWindowManager(parent)
    engine.form_ui = manager.handle
    engine._form_manager = manager
    if qscript is not None:
        macro_id = str(getattr(qscript, "macro_id", "") or
                       (getattr(qscript, "general", {}) or {})
                       .get("MacroID", ""))
        if macro_id:
            engine.macro_id = macro_id
    return manager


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
        # 清單37 多界面：forms 全清單＋目前頁，design 為目前頁
        self.forms = normalize_forms(parse_design(qscript))
        self._form_index = 0
        self.design = self.forms[0]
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
        self.rowconfigure(2, weight=1)
        # ---- 左：工具箱（標題列與頂部工具列同高）
        self._header(self, "工具箱").grid(row=0, column=0, sticky="ew")
        toolbox = tk.Frame(self, bg="white", width=self._TOOLBOX_W,
                           highlightthickness=1, highlightbackground="#c6c6c6")
        toolbox.grid(row=2, column=0, sticky="nsew")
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
        # ---- 清單37 多界面頁列：切換/新增/刪除/改名＋外觀/配色
        form_bar = tk.Frame(self, bg="#f5f5f5", height=30,
                            highlightthickness=1,
                            highlightbackground="#c6c6c6")
        form_bar.pack_propagate(False)
        form_bar.grid(row=1, column=0, columnspan=3, sticky="ew")
        tk.Label(form_bar, text="界面頁：", bg="#f5f5f5",
                 font=FONT_SMALL).pack(side="left", padx=(6, 2))
        self._form_var = tk.StringVar(value=self.design["form_name"])
        self._form_combo = ttk.Combobox(
            form_bar, textvariable=self._form_var, state="readonly",
            width=16, font=FONT_SMALL,
            values=[f["form_name"] for f in self.forms])
        self._form_combo.pack(side="left", padx=2)
        self._form_combo.bind("<<ComboboxSelected>>",
                              lambda _e: self._switch_form(
                                  self._form_combo.current()))
        for _text, _func in (("新增界面", self._add_form_page),
                             ("刪除界面", self._delete_form_page),
                             ("改名", self._rename_form_page)):
            ttk.Button(form_bar, text=_text, width=9,
                       command=_func).pack(side="left", padx=2)
        tk.Label(form_bar, text="外觀：", bg="#f5f5f5",
                 font=FONT_SMALL).pack(side="left", padx=(10, 2))
        self._appearance_var = tk.StringVar(
            value=APPEARANCES[normalize_appearance(
                self.design.get("appearance"))])
        _app_combo = ttk.Combobox(
            form_bar, textvariable=self._appearance_var,
            state="readonly", width=8, font=FONT_SMALL,
            values=list(APPEARANCES))
        _app_combo.pack(side="left", padx=2)
        _app_combo.bind("<<ComboboxSelected>>",
                        lambda _e: self._appearance_changed())
        tk.Label(form_bar, text="配色：", bg="#f5f5f5",
                 font=FONT_SMALL).pack(side="left", padx=(8, 2))
        self._scheme_var = tk.StringVar(
            value=normalize_color_scheme(
                self.design.get("color_scheme")) or "無")
        _scheme_combo = ttk.Combobox(
            form_bar, textvariable=self._scheme_var, state="readonly",
            width=8, font=FONT_SMALL,
            values=["無"] + list(COLOR_SCHEME_NAMES))
        _scheme_combo.pack(side="left", padx=2)
        _scheme_combo.bind("<<ComboboxSelected>>",
                           lambda _e: self._appearance_changed())
        tk.Label(form_bar, text="顯示位置：", bg="#f5f5f5",
                 font=FONT_SMALL).pack(side="left", padx=(8, 2))
        self._showpos_var = tk.StringVar(value=SHOW_POSITIONS[
            normalize_show_position(self.design.get("show_position"))
            if isinstance(normalize_show_position(
                self.design.get("show_position")), int) else 0])
        _pos_combo = ttk.Combobox(
            form_bar, textvariable=self._showpos_var, state="readonly",
            width=8, font=FONT_SMALL, values=list(SHOW_POSITIONS))
        _pos_combo.pack(side="left", padx=2)
        _pos_combo.bind("<<ComboboxSelected>>",
                        lambda _e: self._appearance_changed())
        # ---- 中：畫布（白底＋605x246 窗體＋標尺箭頭）
        center = tk.Frame(self, bg="white", highlightthickness=1,
                          highlightbackground="#c6c6c6")
        center.grid(row=2, column=1, sticky="nsew")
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
        props.grid(row=2, column=2, sticky="nsew")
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
        help_head.grid(row=3, column=0, columnspan=3, sticky="ew")
        tk.Button(help_head, text="✕", relief="flat", bg="#c0392b",
                  fg="white", font=("微軟正黑體", 8, "bold"), padx=4, pady=0,
                  command=self._toggle_help).pack(side="right", padx=2, pady=2)
        self._help_body = tk.Frame(self, bg="white", highlightthickness=1,
                                   highlightbackground="#c6c6c6")
        self._help_body.grid(row=4, column=0, columnspan=3, sticky="ew")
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
        bottom.grid(row=5, column=0, columnspan=3, sticky="ew")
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
        return json.dumps(self.get_design(), ensure_ascii=False,
                          default=str)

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
        return merged_design(self.forms)

    def set_design(self, design):
        # 清單37：多界面正規化，保留目前頁索引（夾限範圍）
        self.forms = normalize_forms(design)
        self._form_index = max(0, min(getattr(self, "_form_index", 0),
                                      len(self.forms) - 1))
        design = self.forms[self._form_index]
        # 清單15C：缺鍵 design 原 KeyError（_redraw 取 width/controls）
        for _k in ("width", "height"):
            design[_k] = _safe_dim(design.get(_k), DEFAULT_DESIGN[_k])
        self.design = design
        self.title_var.set(design.get("title") or "腳本設置")
        if self._selected is not None and \
                self._selected >= len(design.get("controls") or []):
            self._selected = None
        self._selected_set = {i for i in self._selected_set
                              if i < len(design.get("controls") or [])}
        self._pending_type = None
        self._refresh_tools()
        self._refresh_form_bar()
        try:
            self.canvas.configure(cursor="")
        except Exception:
            pass
        self._redraw()

    # ---------- 清單37 多界面頁操作
    def _refresh_form_bar(self):
        if not hasattr(self, "_form_combo"):
            return
        self._form_combo.configure(
            values=[f["form_name"] for f in self.forms])
        self._form_var.set(self.design["form_name"])
        self._appearance_var.set(APPEARANCES[normalize_appearance(
            self.design.get("appearance"))])
        self._scheme_var.set(normalize_color_scheme(
            self.design.get("color_scheme")) or "無")
        _pos = normalize_show_position(self.design.get("show_position"))
        self._showpos_var.set(SHOW_POSITIONS[_pos]
                              if isinstance(_pos, int) else "置中")

    def _switch_form(self, index):
        if not 0 <= index < len(self.forms) or \
                index == self._form_index:
            self._refresh_form_bar()
            return
        self._flush_props()
        self.design["title"] = self.title_var.get().strip() or "腳本設置"
        self._form_index = index
        self.design = self.forms[index]
        self._selected = None
        self._selected_set = set()
        self._props_sig = None
        self.title_var.set(self.design.get("title") or "腳本設置")
        self._refresh_form_bar()
        self._redraw()
        self.status.configure(
            text="已切換到界面「%s」。" % self.design["form_name"])

    def _add_form_page(self):
        self._flush_props()
        self._push_history()
        form = add_form(self.forms)
        self._form_index = len(self.forms) - 1
        self.design = form
        self._selected = None
        self._selected_set = set()
        self._props_sig = None
        self.title_var.set(form.get("title") or "腳本設置")
        self._refresh_form_bar()
        self._redraw()
        self._changed()
        self.status.configure(text="已新增界面「%s」。" % form["form_name"])

    def _delete_form_page(self):
        # 含控件確認提示照 STRING 151 繁中（簡轉繁揭露）
        def confirm(text):
            return messagebox.askyesno("刪除界面", text, parent=self)
        self._push_history()
        ok, msg = delete_form(self.forms, self._form_index,
                              confirm=confirm)
        if not ok:
            self._history.pop()      # 未刪不留撤銷點
            self.status.configure(text=msg)
            return
        self._form_index = max(0, min(self._form_index,
                                      len(self.forms) - 1))
        self.design = self.forms[self._form_index]
        self._selected = None
        self._selected_set = set()
        self._props_sig = None
        self.title_var.set(self.design.get("title") or "腳本設置")
        self._refresh_form_bar()
        self._redraw()
        self._changed()
        self.status.configure(text=msg)

    def _rename_form_page(self):
        from tkinter import simpledialog
        new_name = simpledialog.askstring(
            "界面改名", "請輸入新的界面名稱：",
            initialvalue=self.design["form_name"], parent=self)
        if not new_name:
            return
        self._push_history()
        ok, msg = rename_form(self.forms, self._form_index, new_name)
        if not ok:
            self._history.pop()
            self.status.configure(text=msg)
            return
        self._refresh_form_bar()
        self._props_sig = None
        self._redraw()
        self._changed()
        self.status.configure(text=msg)

    def _appearance_changed(self):
        self._push_history()
        self.design["appearance"] = normalize_appearance(
            self._appearance_var.get())
        self.design["color_scheme"] = normalize_color_scheme(
            self._scheme_var.get())
        self.design["show_position"] = normalize_show_position(
            self._showpos_var.get())
        self._props_sig = None
        self._redraw()
        self._changed()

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
        if not self.design.get("controls"):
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
            values = show_setup_form(self.winfo_toplevel(), self.qscript,
                                     form_index=self._form_index)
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
        # 清單37：控件名跨界面唯一（表單值 dict 平坦，推定）
        names = {c["name"] for form in getattr(self, "forms",
                                               [self.design])
                 for c in form.get("controls") or []}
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
        if ctype == "tab":            # 選項頁1/選項頁2：語言鍵 TabName
            # 「選項頁」+%d、建構迴圈 1..2 證實（VA0x6b1f60，清單35）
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
                    "bg": str(d.get("bg", "F0F0F0")).lstrip("#").upper(),
                    "appearance": "%d-%s" % (
                        normalize_appearance(d.get("appearance")),
                        APPEARANCES[normalize_appearance(
                            d.get("appearance"))]),
                    "color_scheme": normalize_color_scheme(
                        d.get("color_scheme")) or "無",
                    "show_position": "%s-%s" % (
                        d.get("show_position", 0),
                        SHOW_POSITIONS[normalize_show_position(
                            d.get("show_position"))]
                        if isinstance(normalize_show_position(
                            d.get("show_position")), int)
                        else d.get("show_position", 0)),
                    "picture": str(d.get("picture") or "")}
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
        sig = (ctype, self._selected, tuple(sorted(self._collapsed)),
               getattr(self, "_form_index", 0))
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
            if name and name != d.get("form_name"):
                # 清單37：多界面改名檢查（與其他界面重名/非法拒絕）
                _ok, _msg = validate_form_name(
                    getattr(self, "forms", [d]), name,
                    exclude_index=getattr(self, "_form_index", 0))
                if _ok:
                    d["form_name"] = name
                    self._refresh_form_bar()
                else:
                    self.status.configure(text=_msg)
            if "appearance" in self._prop_vars:
                d["appearance"] = normalize_appearance(
                    var("appearance")[:1])
            if "color_scheme" in self._prop_vars:
                d["color_scheme"] = normalize_color_scheme(
                    var("color_scheme"))
            if "show_position" in self._prop_vars:
                d["show_position"] = normalize_show_position(
                    var("show_position")[:1])
            if "picture" in self._prop_vars:
                d["picture"] = var("picture").strip()
            # 分組收合時欄位不存在：不可用預設值覆寫（舊版 visible=否
            # 收合基本區後改其他欄即被重置為是，Linux 實測異常）
            if "visible" in self._prop_vars:
                d["visible"] = var("visible") or "是"
                d["_form_visible"] = 1 if d["visible"] == "是" else 0
            if "enabled" in self._prop_vars:
                d["enabled"] = var("enabled") or "是"
                d["_form_enable"] = 1 if d["enabled"] == "是" else 0
            if "bg" in self._prop_vars:
                d["bg"] = _safe_color(var("bg"))
                d.pop("_form_colorback", None)  # 編輯後以 bg 為準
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
                if not name or name.startswith("_") or len(name) >= 0xFF \
                        or any(ch in name
                               for ch in ' \t=<>+-*/\\&(),."'):
                    # 首字 '_' 與長度 >=255 原版 setter 拒絕
                    # （VA0x49e4c4/0x49e4cd，清單35）
                    # STRING 62314 原文（舊版自創訊息）
                    self.status.configure(
                        text="控件命名不合法或者存在重名，請重新命名。")
                elif name.lower() in _keywords:
                    self.status.configure(
                        text="控件命名不合法或者存在重名，請重新命名。")
                elif any(o is not c and o["name"] == name
                         for form in getattr(self, "forms",
                                             [self.design])
                         for o in form.get("controls") or []):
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
            # 清單33：UI 欄編輯後同步原版 raw 欄，避免寫回被舊值蓋掉
            for _ui, _raw in (("checked", "_checked"),
                              ("password", "_password"),
                              ("multiline", "_multiline"),
                              ("autosize", "_autosize")):
                if _ui in self._prop_vars:
                    props[_raw] = 1 if props.get(_ui) == "是" else 0
            for _ui, _raw in (("align", "_alignment"),
                              ("browse_style", "_style"),
                              ("interval", "_interval"),
                              ("max", "_max"), ("min", "_min"),
                              ("pos", "_value"), ("freq", "_tickfrequency"),
                              ("initial", "_selected"),
                              ("page_index", "_selected")):
                if _ui in self._prop_vars:
                    try:
                        props[_raw] = int(str(props.get(_ui, "0"))[:1]
                                          if _ui in ("align", "browse_style")
                                          else props.get(_ui, 0))
                    except (TypeError, ValueError):
                        pass
            if c["type"] == "hotkey" and "value" in self._prop_vars:
                _hk = _parse_hotkey_display(c.get("value"))
                if _hk is not None:
                    props["_hotkey"], props["_hotkeymod"] = _hk
            if "direction" in self._prop_vars:
                # Orientation 1=水準、0=垂直（清單34 證實）
                props["_orientation"] = 0 if props.get(
                    "direction") == "垂直" else 1
            if "bgstyle" in self._prop_vars:
                props["_transparent"] = 1 if str(
                    props.get("bgstyle", "")).startswith("0") else 0
            if "font" in self._prop_vars:
                props.pop("_font_raw_b64", None)
            if "fg" in self._prop_vars:
                props.pop("_colortext", None)
            if "bg" in self._prop_vars:
                props.pop("_colorback", None)
            if "visible" in self._prop_vars:
                props["_visible"] = 1 if c.get("visible") == "是" else 0
            if "enabled" in self._prop_vars:
                props["_enable"] = 1 if c.get("enabled") == "是" else 0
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
            if isinstance(c.get("props"), dict):
                c["props"]["_zorder"] = self._selected
                c["props"]["order"] = str(self._selected)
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
        props["_selected"] = index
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
        _scheme = scheme_colors(self.design)
        _accent = "#" + _scheme["accent"] if _scheme else "#2e7fd9"
        font = FONT_SMALL
        text = c.get("text") or ""
        if ctype == "label":
            if not str(props.get("bgstyle", "")).startswith("0"):
                cv.create_rectangle(x, y, x + w, y + h, fill=cbg, outline="")
            _lalign = str(props.get("align", "0"))[:1]
            _lpos = {"0": (x + 2, y + h // 2, "w"),
                     "1": (x + w // 2, y + h // 2, "center"),
                     "2": (x + w - 2, y + h // 2, "e"),
                     "3": (x + 2, y + 2, "nw"), "4": (x + w // 2, y + 2, "n"),
                     "5": (x + w - 2, y + 2, "ne"),
                     "6": (x + 2, y + h - 2, "sw"),
                     "7": (x + w // 2, y + h - 2, "s"),
                     "8": (x + w - 2, y + h - 2, "se")}.get(
                         _lalign, (x + 2, y + 2, "nw"))
            cv.create_text(_lpos[0], _lpos[1], text=text,
                           anchor=_lpos[2], font=font, fill=fg,
                           width=max(10, w - 4))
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
            cv.create_rectangle(x, y, x + w, y + h,
                                fill=_accent if _scheme else "#f5f5f5",
                                outline=_accent if _scheme else "#a0a0a0")
            cv.create_text(x + w // 2, y + h // 2, text=text, font=font,
                           fill="white" if _scheme else "#222222")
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
            _img = _photo_from_control(self, c)
            if _img is not None:
                self._icon_refs.append(_img)
                cv.create_image(x + w // 2, y + h // 2, image=_img)
            elif c.get("value"):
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
                                    fill=_accent if (_scheme and i == 0)
                                    else "white" if i == 0 else "#ececec",
                                    outline=_accent if _scheme
                                    else "#a0a0a0")
                cv.create_text(tx + pw // 2, y + 9, text=page, font=font,
                               fill="white" if (_scheme and i == 0)
                               else "#222222")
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
                                  fill=_accent, outline=_accent)
            else:
                cy = y + h // 2
                cv.create_line(x + 4, cy, x + w - 4, cy, fill="#c0c0c0",
                               width=3)
                for i in range(11):   # 刻度（f051）
                    tx = x + 4 + (w - 8) * i / 10
                    cv.create_line(tx, cy + 5, tx, cy + 9, fill="#b0b0b0")
                tx = x + 4 + (w - 8) * ratio
                cv.create_polygon(tx - 6, cy - 8, tx + 6, cy - 8, tx, cy + 6,
                                  fill=_accent, outline=_accent)
        elif ctype == "progress":
            cv.create_rectangle(x, y, x + w, y + h, fill="white",
                                outline="#a0a0a0")
            lo = _to_float(props.get("min"), 0)
            hi = _to_float(props.get("max"), 100)
            pos = _to_float(props.get("pos"), 0)
            ratio = 0 if hi <= lo else max(0.0, min(1.0, (pos - lo) / (hi - lo)))
            if ratio > 0:
                cv.create_rectangle(x + 1, y + 1, x + 1 + (w - 2) * ratio,
                                    y + h - 1, fill=_accent, outline="")
        elif ctype == "list":
            cv.create_rectangle(x, y, x + w, y + h, fill=cbg,
                                outline="#a0a0a0")
            try:
                _sel = int(props.get("initial", -1))
            except (TypeError, ValueError):
                _sel = -1
            if _sel < 0 and str(c.get("value") or "") in (c.get("options") or []):
                _sel = (c.get("options") or []).index(str(c["value"]))
            for i, opt in enumerate(c.get("options") or []):
                if y + 4 + i * 16 > y + h - 12:
                    break
                if i == _sel:
                    cv.create_rectangle(x + 1, y + 3 + i * 16,
                                        x + w - 1, y + 19 + i * 16,
                                        fill="#cce8ff", outline="")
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
        # 清單37 配色套設計器預覽：美化外觀窗體淺底
        _scheme = scheme_colors(self.design)
        bg = "#" + _safe_color((_scheme or {}).get("bg")
                               or self.design.get("bg"))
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
                            outline="#" + _scheme["border"]
                            if _scheme else "#8a8a8a",
                            width=2 if _scheme else 1)
        if _scheme and _scheme.get("header"):
            cv.create_rectangle(ox, oy, ox + W, oy + 18,
                                fill="#" + _scheme["header"], outline="")
            cv.create_text(ox + 6, oy + 9,
                           text=self.design.get("title") or "",
                           anchor="w", font=FONT_SMALL, fill="white")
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
