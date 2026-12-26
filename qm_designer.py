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

def _theme_color():
    """Step5：選取框色跟隨主視窗主題（qmacro_py.ini theme 綠/藍）。"""
    parser = configparser.ConfigParser()
    try:
        parser.read(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 "qmacro_py.ini"), encoding="utf-8")
        raw = ""
        for section in parser.sections():
            if parser.has_option(section, "theme"):
                raw = parser.get(section, "theme").strip().lower()
        if raw in ("blue", "藍", "藍色", "1"):
            return "#2e7fb8"
    except Exception:
        pass
    return "#1faa59"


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


def _to_float(value, fallback=0.0):
    try:
        return float(value)
    except (TypeError, ValueError):
        return fallback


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
    for ctrl in data.get("controls") or []:
        if not isinstance(ctrl, dict) or ctrl.get("type") not in CONTROL_TYPES:
            continue
        item = {"type": ctrl["type"],
                "name": str(ctrl.get("name") or ""),
                "text": str(ctrl.get("text") or ""),
                "value": ctrl.get("value", ""),
                "options": [str(o) for o in (ctrl.get("options") or [])]}
        for key, default in (("x", 10), ("y", 10), ("w", 120), ("h", 26)):
            try:
                item[key] = int(ctrl.get(key, default))
            except (TypeError, ValueError):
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
        # whatsnew 9.21 重名控件問題：讀回時同名自動改名，避免表單值互蓋
        if not item["name"] or any(c["name"] == item["name"]
                                   for c in design["controls"]):
            prefix = CONTROL_TYPES[item["type"]][3]
            index = 1
            while any(c["name"] == "%s%d" % (prefix, index)
                      for c in design["controls"]):
                index += 1
            item["name"] = "%s%d" % (prefix, index)
        design["controls"].append(item)
    return design


def has_design(qscript):
    return bool(parse_design(qscript)["controls"])


def apply_design(qscript, design):
    """把設計寫回 qscript.setupui（QUI JSON）；無控件則清空。"""
    setupui = _setupui(qscript)
    controls = (design or {}).get("controls") or []
    if not controls:
        # MENU 447 三種界面模式：0=OCX界面（範例自定義設置界面.Q）、
        # 1=使用按鍵精靈製作界面、2=沒有設置界面（66範例中65支）
        setupui["Type"] = "2"
        setupui["QUI"] = ""
        return
    data = {"title": design.get("title") or "腳本設置",
            "form_name": design.get("form_name", "Form1"),
            "visible": design.get("visible", "是"),
            "enabled": design.get("enabled", "是"),
            "bg": design.get("bg", "F0F0F0"),
            "width": int(design.get("width") or DEFAULT_DESIGN["width"]),
            "height": int(design.get("height") or DEFAULT_DESIGN["height"]),
            "controls": controls}
    setupui["Type"] = "1"
    setupui["QUI"] = json.dumps(data, ensure_ascii=False)


def _q_literal(value):
    if isinstance(value, bool):
        return "1" if value else "0"
    if isinstance(value, (int, float)):
        return repr(value)
    return '"%s"' % str(value).replace('"', '""')


def form_values_to_code(values):
    """表單值 dict -> 腳本賦值句（跳過 _ 開頭的內部鍵與非法變數名）。"""
    lines = []
    for name, value in (values or {}).items():
        if name.startswith("_"):
            continue
        if not re.fullmatch(r"[^\s=<>+\-*/\\&(),.\"]+", str(name)):
            continue
        lines.append("%s = %s" % (name, _q_literal(value)))
    return "\n".join(lines)


def prepare_run_code(qscript, values):
    """組出可直接交給引擎的腳本：表單賦值 + 原腳本 + 按鈕事件呼叫。"""
    code = getattr(qscript, "script", "") or ""
    prefix = form_values_to_code(values)
    event = (values or {}).get("_event") or ""
    suffix = ""
    if event and "." in event:
        btn, _, evt = event.partition(".")
        pattern = re.compile(r"(?im)^(\s*)Event\s+%s\.%s\b"
                             % (re.escape(btn), re.escape(evt)))
        match = pattern.search(code)
        if match:
            code = pattern.sub(r"\1Sub %s_%s" % (btn, evt), code, count=1)
            # 只換該事件區塊的 End Event，不可全域替換其他 Event
            tail = re.sub(r"(?im)^(\s*)End\s+Event\b", r"\1End Sub",
                          code[match.start():], count=1)
            code = code[:match.start()] + tail
            suffix = "\nCall %s_%s()" % (btn, evt)
    parts = [p for p in (prefix, code) if p]
    return "\n".join(parts) + suffix


# ---------------------------------------------------------------- 運行表單
class _SetupForm(tk.Toplevel):
    def __init__(self, parent, qscript, values=None):
        super().__init__(parent)
        self.design = parse_design(qscript)
        self.result = None
        self._vars = {}
        self._pending_event = ""   # command.xml 界面事件（確定時帶出）
        self.title(self.design["title"])
        self.configure(bg=COLOR_BG)
        set_window_icon(self)
        self._icon_refs = []
        self.transient(parent)
        self.resizable(False, False)
        body = ttk.Frame(self, width=self.design["width"],
                         height=self.design["height"])
        body.pack(padx=8, pady=8)
        body.pack_propagate(False)
        values = values or {}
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
        self.protocol("WM_DELETE_WINDOW", self._cancel)
        center_window(self, parent)
        self.grab_set()

    def _place(self, body, ctrl, values, radio_groups):
        ctype, name = ctrl["type"], ctrl["name"]
        x, y, w, h = ctrl["x"], ctrl["y"], ctrl["w"], ctrl["h"]
        default = values.get(name, ctrl.get("value", ""))
        widget = None
        if ctype == "label":
            widget = ttk.Label(body, text=ctrl["text"], font=FONT)
            widget.bind("<Button-1>",
                        lambda _e, n=name: self._note_event(n, "Click"))
        elif ctype == "input":
            var = tk.StringVar(value=str(default))
            self._vars[name] = var
            widget = ttk.Entry(body, textvariable=var, font=FONT)
            widget.bind("<FocusOut>",
                        lambda _e, n=name: self._note_event(n, "Change"))
            widget.bind("<Return>",
                        lambda _e, n=name: self._note_event(n, "Change"))
        elif ctype == "button":
            widget = ttk.Button(body, text=ctrl["text"] or name,
                                command=lambda n=name: self._button(n))
        elif ctype == "check":
            var = tk.BooleanVar(value=str(default) not in ("", "0", "False"))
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
            if str(values.get(name, "")) in ("1", "True"):
                var.set(name)
            self._radio_vars = getattr(self, "_radio_vars", {})
            self._radio_vars[name] = var
            widget = ttk.Radiobutton(
                body, text=ctrl["text"], variable=var, value=name,
                command=lambda n=name: self._note_event(n, "Click"))
        elif ctype == "combo":
            var = tk.StringVar(value=str(default))
            self._vars[name] = var
            widget = ttk.Combobox(body, textvariable=var,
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
                    self._icon_refs.append(img)
                except Exception:
                    img = None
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
            if str(default) in (ctrl["options"] or []):
                widget.select((ctrl["options"] or []).index(str(default)))
            widget.bind("<<NotebookTabChanged>>",
                        lambda _e, nb=widget, v=var, n=name: (
                            v.set(nb.tab(nb.select(), "text")),
                            self._note_event(n, "SelectChange")))
        elif ctype == "container":
            widget = ttk.Frame(body, relief="groove", borderwidth=1)
        elif ctype == "timer":
            # 定時器在設置表單僅顯示週期（事件於腳本運行時觸發，推定）
            widget = ttk.Label(body, text="定時器 %sms" % (default or "1000"),
                               font=FONT_SMALL)
        elif ctype == "slider":
            var = tk.DoubleVar(value=_to_float(default, 50))
            self._vars[name] = var
            widget = ttk.Scale(body, from_=0, to=100, variable=var,
                               orient="horizontal")
            widget.bind("<ButtonRelease-1>",
                        lambda _e, n=name: self._note_event(n, "Slide"))
        elif ctype == "progress":
            widget = ttk.Progressbar(body, maximum=100,
                                     value=_to_float(default, 50))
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
            ttk.Button(widget, text="瀏覽...", width=8,
                       command=lambda v=var: v.set(
                           filedialog.askopenfilename() or v.get())).pack(
                side="right")
            ttk.Entry(widget, textvariable=var, font=FONT).pack(
                side="left", fill="x", expand=True)
        if widget is not None:
            widget.place(x=x, y=y, width=w, height=h)

    def _note_event(self, name, event):
        """記錄界面事件（command.xml：Click/Change/SelectChange/Slide/
        DblClick/Hotkey）；表單確定時以 _event 帶出供 prepare_run_code
        執行對應 Event 子程序（原版即時觸發為推定近似）。"""
        self._pending_event = "%s.%s" % (name, event)

    def _capture_hotkey(self, event, var, name):
        if event.keysym not in ("Shift_L", "Shift_R", "Control_L",
                                "Control_R", "Alt_L", "Alt_R"):
            var.set(event.keysym)
            self._note_event(name, "Hotkey")
        return "break"

    def _collect(self):
        result = {}
        for name, var in self._vars.items():
            value = var.get()
            if isinstance(value, bool):
                value = 1 if value else 0
            elif isinstance(value, float) and value.is_integer():
                value = int(value)
            result[name] = value
        for name, var in getattr(self, "_radio_vars", {}).items():
            result[name] = 1 if var.get() == name else 0
        return result

    def _ok(self):
        self.result = self._collect()
        if self._pending_event:
            self.result["_event"] = self._pending_event
        self.destroy()

    def _button(self, name):
        self.result = self._collect()
        self.result["_event"] = "%s.Click" % name
        self.destroy()

    def _cancel(self):
        self.result = None
        self.destroy()


def show_setup_form(parent, qscript, values=None):
    """彈出界面設計表單（模態）。回傳值 dict 或 None（取消/無設計）。"""
    if not has_design(qscript):
        return None
    form = _SetupForm(parent, qscript, values)
    parent.wait_window(form)
    return form.result


# ---------------------------------------------------------------- 設計器面板
class DesignerPanel(tk.Frame):  # Step13 tk.Frame 以照原圖底色/扁平按鈕
    """界面設計器：左工具箱、中畫布（點放/拖曳）、右屬性。

    on_change() 在設計變更時呼叫（供編輯器標記未保存）。
    """

    def __init__(self, parent, qscript, on_change=None, on_exit=None):
        super().__init__(parent)
        self.qscript = qscript
        self.on_change = on_change
        self.on_exit = on_exit
        self.design = parse_design(qscript)
        self._pending_type = None
        self._selected = None        # controls 索引
        self._drag = None            # (索引, dx, dy)
        self._clipboard = None       # MENU 473 剪下/複製/貼上
        self._history = []
        self._future = []
        self._help_type = "input"
        self._build()
        self._redraw()

    # ---------- 版面（Step13 照原版截圖 designer_original_chang.png）
    _OX, _OY = 30, 28          # 畫布內窗體左上偏移（標尺區）
    _EN = {"form": "Form", "label": "Label", "input": "InputBox",
           "button": "Button", "radio": "OptionBox", "check": "CheckBox",
           "group": "GroupBox", "picture": "PictureBox",
           "combo": "ComboBox", "tab": "TabControl",
           "container": "Container", "timer": "Timer", "slider": "Slider",
           "progress": "ProgressBar", "list": "ListBox",
           "hotkey": "Hotkey", "browse": "BrowseBox"}
    # command.xml 界面事件（GroupBox/Container/ProgressBar/BrowseBox 無事件）
    _EVENTS = {"form": ["Load"], "label": ["Click"], "input": ["Change"],
               "button": ["Click"], "radio": ["Click"], "check": ["Click"],
               "group": [], "picture": ["Click"], "combo": ["SelectChange"],
               "tab": ["SelectChange"], "container": [], "timer": ["Timer"],
               "slider": ["Slide"], "progress": [], "list": ["DblClick"],
               "hotkey": ["Hotkey"], "browse": []}
    # bmp381 第0格指針原圖（192 色鍵透明），內嵌避免新增圖檔
    _POINTER_B64 = ("iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAYAAAAf8/9hAAAA4klEQVR4nK2SMW7CQBBFH8F245YlLoMiXLigoNjSpe/mi+wJfBK3QSu5JQkNQjvGxVKkAWkd2SS/nBk9/fn68N+qqsrPuX8JDcuynAwJAvJ8i9Z6EiQKDZV6ZbcDEfFt2y5mO0iSGOccWZaRpumvTsKAOME5QUR422wARiFBgPQ9zjlEhF56lFKjkGAGl8sZkR8Hh8PH/coDD5kEAd9fJ7quw1pLEsdch2E0yOALx88j1tqF1nuuw0Bd19PLdd9EY4wH/Hq9mtXOB+Xbdw/4pmmegxhjfBQtfVEUz7sA/gwY1Q1FnVxveqqPbwAAAABJRU5ErkJggg==")

    def _header(self, parent, text):
        bar = tk.Frame(parent, bg="#e9e9e9", highlightthickness=1,
                       highlightbackground="#c6c6c6")
        tk.Label(bar, text=text, font=("微軟正黑體", 9, "bold"),
                 bg="#e9e9e9", anchor="w").pack(side="left", padx=6, pady=3)
        return bar

    def _build(self):
        self.configure(bg="#f0f0f0")
        self._icon_refs = []
        self._prop_vars = {}
        self.title_var = tk.StringVar(value=self.design["title"])
        self.columnconfigure(1, weight=1)
        self.rowconfigure(1, weight=1)
        # ---- 左：工具箱（標題列與頂部工具列同高）
        self._header(self, "工具箱").grid(row=0, column=0, sticky="ew")
        toolbox = tk.Frame(self, bg="white", width=124,
                           highlightthickness=1, highlightbackground="#c6c6c6")
        toolbox.grid(row=1, column=0, sticky="nsew")
        toolbox.pack_propagate(False)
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
            btn = tk.Button(toolbox, text=" " + label, image=img or "",
                            compound="left", anchor="w", relief="flat",
                            bg="white", activebackground="#cce8ff",
                            font=FONT_SMALL, padx=8, pady=2, cursor="hand2",
                            command=lambda t=ctype: self._pick_tool(t))
            btn.pack(fill="x")
            if ctype:
                btn.bind("<Double-Button-1>",
                         lambda _e, t=ctype: self._add_control(t, 20, 20))
                btn.bind("<Enter>", lambda _e, t=ctype: self._update_help(t))
            self._tool_buttons[ctype] = btn
        # ---- 頂部工具列：預覽/設置界面＋編輯工具（照原圖順序）
        top = tk.Frame(self, bg="#f5f5f5", highlightthickness=1,
                       highlightbackground="#c6c6c6")
        top.grid(row=0, column=1, columnspan=2, sticky="ew")
        run_img = get_icon("run", master=self)
        if run_img is not None:
            self._icon_refs.append(run_img)
        tk.Button(top, text="預覽", image=run_img or "", compound="left",
                  relief="flat", bg="#f5f5f5", font=FONT_SMALL, padx=6,
                  command=self.preview).pack(side="left", pady=2)
        self._setup_var = tk.BooleanVar(value=True)
        tk.Checkbutton(top, text="設置界面", variable=self._setup_var,
                       bg="#f5f5f5", font=FONT_SMALL, relief="flat",
                       command=self._setup_toggled).pack(side="left", padx=4)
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
        self._btn_delete = icon_btn("side_delete", "刪除選取控件",
                                    self._delete_selected)
        sep()
        icon_btn("side_cut", "剪下", self.cut_selected)
        icon_btn("side_copy", "複製", self.copy_selected)
        icon_btn("side_paste", "貼上", lambda: self.paste_control())
        sep()
        icon_btn("side_undo", "撤銷", self._undo)
        icon_btn("side_redo", "重做", self._redo)
        sep()
        # 對齊組（原圖灰色小圖示）：左/水平置中/右/上/垂直置中/下
        for kind, tip in (("left", "左對齊"), ("hcenter", "水平置中對齊"),
                          ("right", "右對齊"), ("top", "上對齊"),
                          ("vcenter", "垂直置中對齊"), ("bottom", "下對齊")):
            self._align_btn(top, kind, tip, lambda k=kind: self._align(k))
        sep()
        # 等寬/等高/等大小/水平居中/垂直居中（多選功能，單選時灰色同原圖）
        for kind, tip in (("eqw", "等寬"), ("eqh", "等高"),
                          ("eqboth", "等大小")):
            self._align_btn(top, kind, tip, None)
        sep()
        for kind, tip in (("hcenter", "水平居中"), ("vcenter", "垂直居中")):
            self._align_btn(top, kind, tip, lambda k=kind: self._align(k))
        sep()
        for kind, tip in (("hspace", "水平間距"), ("vspace", "垂直間距")):
            self._align_btn(top, kind, tip, None)
        # ---- 中：畫布（白底＋605x246 窗體＋標尺箭頭）
        center = tk.Frame(self, bg="white", highlightthickness=1,
                          highlightbackground="#c6c6c6")
        center.grid(row=1, column=1, sticky="nsew")
        self.canvas = tk.Canvas(center, bg="white", width=650, height=460,
                                highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Button-1>", self._canvas_click)
        self.canvas.bind("<B1-Motion>", self._canvas_drag)
        self.canvas.bind("<ButtonRelease-1>",
                         lambda _e: setattr(self, "_drag", None))
        self.canvas.bind("<Delete>", lambda _e: self._delete_selected())
        self.canvas.bind("<Button-3>", self._canvas_menu)
        self.canvas.bind("<Control-x>", lambda _e: self.cut_selected())
        self.canvas.bind("<Control-c>", lambda _e: self.copy_selected())
        self.canvas.bind("<Control-v>", lambda _e: self.paste_control())
        # ---- 右：屬性
        self._header(self, "屬性").grid(row=0, column=2, sticky="ew")
        props = tk.Frame(self, bg="white", width=262,
                         highlightthickness=1, highlightbackground="#c6c6c6")
        props.grid(row=1, column=2, sticky="nsew")
        props.pack_propagate(False)
        self._obj_var = tk.StringVar(value="Form1 窗體")
        self._obj_combo = ttk.Combobox(props, textvariable=self._obj_var,
                                       values=["Form1 窗體"], state="readonly",
                                       font=FONT_SMALL)
        self._obj_combo.pack(fill="x", padx=2, pady=2)
        self._obj_combo.bind("<<ComboboxSelected>>", self._obj_picked)
        grid = tk.Frame(props, bg="white")
        grid.pack(fill="x")
        grid.columnconfigure(1, weight=1)
        self._prop_row = 0
        self._prop_grid = grid
        self._section("基本")
        self._field("name", "名稱")
        self._field("visible", "顯示", combo=["是", "否"])
        self._field("enabled", "有效", combo=["是", "否"])
        self._section("位置")
        self._field("x", "左邊")
        self._field("y", "上邊")
        self._field("w", "寬度")
        self._field("h", "高度")
        self._section("其他")
        self._field("bg", "背景顏色", swatch=True)
        # 選取控件時額外編輯列（標題/預設值/選項）；Form 時隱藏＝原圖灰框
        self._extra = tk.Frame(props, bg="#f0f0f0")
        self._extra.pack(fill="x", pady=(6, 0))
        self._extra.columnconfigure(1, weight=1)
        self._extra_row = 0
        for key, label in (("text", "標題文字"), ("value", "預設值"),
                           ("options", "選項（|分隔）")):
            var = tk.StringVar()
            self._prop_vars[key] = var
            tk.Label(self._extra, text=label, font=FONT_SMALL, bg="#f0f0f0",
                     anchor="w").grid(row=self._extra_row, column=0,
                                      sticky="w", padx=(18, 2), pady=2)
            entry = tk.Entry(self._extra, textvariable=var, font=FONT_SMALL,
                             relief="flat", bg="white")
            entry.grid(row=self._extra_row, column=1, sticky="ew", padx=2)
            entry.bind("<FocusOut>", lambda _e: self._props_changed())
            entry.bind("<Return>", lambda _e: self._props_changed())
            self._extra_row += 1
        # 下方灰框
        self._grey = tk.Frame(props, bg="#f0f0f0", highlightthickness=1,
                              highlightbackground="#d8d8d8")
        self._grey.pack(fill="both", expand=True, padx=2, pady=(6, 2))
        ev = tk.Button(props, text="點擊這裡選擇控件的回應事件        ∨",
                       anchor="w", relief="flat", bg="#f5f5f5",
                       font=FONT_SMALL, padx=6, pady=4,
                       command=self._event_menu)
        ev.pack(fill="x", side="bottom")
        self._event_btn = ev
        # ---- 底部幫助
        help_head = self._header(self, "幫助")
        help_head.grid(row=2, column=0, columnspan=3, sticky="ew")
        tk.Button(help_head, text="✕", relief="flat", bg="#c0392b",
                  fg="white", font=("微軟正黑體", 8, "bold"), padx=4, pady=0,
                  command=self._toggle_help).pack(side="right", padx=2, pady=2)
        self._help_body = tk.Frame(self, bg="white", highlightthickness=1,
                                   highlightbackground="#c6c6c6")
        self._help_body.grid(row=3, column=0, columnspan=3, sticky="ew")
        tk.Label(self._help_body, text="控件名稱", font=FONT_SMALL,
                 bg="#e3e3e3", fg="#555555", width=14, anchor="n",
                 pady=8).pack(side="left", fill="y")
        self._help_text = tk.Text(self._help_body, height=7, font=FONT,
                                  relief="flat", bg="white", wrap="word",
                                  padx=10, pady=6)
        self._help_text.pack(side="left", fill="both", expand=True)
        self._help_text.tag_configure(
            "title", foreground="#0a7d4f", font=("微軟正黑體", 14, "bold"))
        self._help_text.tag_configure("body", font=FONT, spacing3=4)
        scroll = ttk.Scrollbar(self._help_body, orient="vertical",
                               command=self._help_text.yview)
        scroll.pack(side="right", fill="y")
        self._help_text.configure(yscrollcommand=scroll.set,
                                  state="disabled")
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
        for text, func in (("退出", self._exit_designer),
                           ("恢復默認", self._restore_default),
                           ("保存", self._save_design)):
            ttk.Button(bottom, text=text, width=10, command=func).pack(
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

    def _section(self, text):
        tk.Label(self._prop_grid, text="⊟ " + text,
                 font=("微軟正黑體", 9, "bold"), bg="#e9e9e9",
                 anchor="w").grid(row=self._prop_row, column=0,
                                  columnspan=2, sticky="ew", pady=(1, 0))
        self._prop_row += 1

    def _field(self, key, label, combo=None, swatch=False):
        var = tk.StringVar()
        self._prop_vars[key] = var
        tk.Label(self._prop_grid, text=label, font=FONT_SMALL, bg="white",
                 anchor="w").grid(row=self._prop_row, column=0, sticky="w",
                                  padx=(18, 2), pady=2)
        cell = tk.Frame(self._prop_grid, bg="white")
        cell.grid(row=self._prop_row, column=1, sticky="ew")
        if swatch:
            self._bg_swatch = tk.Canvas(cell, width=14, height=14,
                                        bg="#f0f0f0", highlightthickness=1,
                                        highlightbackground="#888888",
                                        cursor="hand2")
            self._bg_swatch.bind("<Button-1>",
                                 lambda _e: self._choose_bg())
            self._bg_swatch.pack(side="left", padx=(0, 4), pady=3)
        if combo:
            widget = ttk.Combobox(cell, textvariable=var, values=combo,
                                  font=FONT_SMALL, width=8)
            widget.bind("<<ComboboxSelected>>",
                        lambda _e: self._props_changed())
        else:
            widget = tk.Entry(cell, textvariable=var, font=FONT_SMALL,
                              relief="flat", bg="white",
                              highlightthickness=1,
                              highlightbackground="#e0e0e0",
                              highlightcolor="#b5d7f2")
            widget.bind("<FocusOut>", lambda _e: self._props_changed())
            widget.bind("<Return>", lambda _e: self._props_changed())
        widget.pack(side="left", fill="x", expand=True)
        self._prop_row += 1

    def _tip(self, text):
        self.status.configure(text=text)

    def _setup_toggled(self):
        if not self._setup_var.get():
            self._setup_var.set(True)
            self._exit_designer()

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
        zh = "窗體" if ctype == "form" else CONTROL_TYPES[ctype][0]
        events = self._EVENTS.get(ctype, [])
        if events:
            name = "Form1" if ctype == "form" else en + "1"
            ev_text = "\n".join(
                "Event Form1.%s.%s" % (name, e) if ctype != "form"
                else "Event Form1.%s" % e for e in events)
        else:
            ev_text = "（command.xml 未提供回應事件）"
        body = ("  " + "┄" * 46 + "\n●基本：\n"
                "屬性1，名稱（Name）\n屬性2，顯示（Visible）\n"
                "屬性3，有效（Enabled）\n●位置：\n"
                "屬性4，左邊（Left）\n屬性5，上邊（Top）\n"
                "屬性6，寬度（Width）\n屬性7，高度（Height）\n"
                "●其他：\n屬性8，背景顏色（BackColor）\n"
                "●回應事件：\n" + ev_text + "\n")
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
        if kind in ("left", "right", "hcenter", "eqw", "hspace"):
            x = {"left": 3, "right": 15, "hcenter": 10}.get(kind, 10)
            cv.create_line(x, 3, x, 19, fill=color)
            cv.create_rectangle(5, 6, 17, 10, outline=color)
            cv.create_rectangle(7, 13, 15, 17, outline=color)
        else:
            y = {"top": 3, "bottom": 15, "vcenter": 10}.get(kind, 10)
            cv.create_line(3, y, 19, y, fill=color)
            cv.create_rectangle(6, 5, 10, 17, outline=color)
            cv.create_rectangle(13, 7, 17, 15, outline=color)

    def _refresh_toolbar(self):
        has = self._selected is not None
        for cv, kind, func in self._align_btns:
            self._draw_align(cv, kind,
                             "#555555" if (func and has) else "#b5b5b5")

    def _align(self, kind):
        if self._selected is None:
            return
        self._push_history()
        c = self.design["controls"][self._selected]
        W, H = self.design["width"], self.design["height"]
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
        self._redraw()
        self._changed()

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
        if self._selected is not None:
            self._update_help(
                self.design["controls"][self._selected]["type"])
        self._redraw()

    def _choose_bg(self):
        from tkinter import colorchooser
        current = self._prop_vars["bg"].get().strip() or "F0F0F0"
        _rgb, hex_color = colorchooser.askcolor(
            color="#" + current.lstrip("#"), parent=self, title="背景顏色")
        if hex_color:
            self._prop_vars["bg"].set(hex_color.lstrip("#").upper())
            self._props_changed()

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
        for event in events:
            template = ("Event Form1.%s\n    //回應事件\nEnd Event" % event
                        if ctype == "form" else
                        "Event Form1.%s.%s\n    //回應事件\nEnd Event"
                        % (name, event))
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


    def _save_design(self):
        self._changed()
        self.status.configure(text="自定義界面已保存到腳本設置界面。")

    def _restore_default(self):
        if self.design["controls"] and not messagebox.askyesno(
                "自定義界面", "恢復默認會清除所有控件，確定嗎？",
                parent=self):
            return
        self.set_design({"title": DEFAULT_DESIGN["title"],
                         "width": DEFAULT_DESIGN["width"],
                         "height": DEFAULT_DESIGN["height"],
                         "controls": []})
        self._changed()
        self.status.configure(text="已恢復默認界面。")

    def _exit_designer(self):
        self._changed()
        if self.on_exit:
            self.on_exit()

    # ---------- 設計存取
    def get_design(self):
        self.design["title"] = self.title_var.get().strip() or "腳本設置"
        return self.design

    def set_design(self, design):
        self.design = design
        self.title_var.set(design.get("title") or "腳本設置")
        if self._selected is not None and \
                self._selected >= len(design.get("controls") or []):
            self._selected = None
        self._pending_type = None
        self._refresh_tools()
        self._redraw()

    def reload(self):
        self.set_design(parse_design(self.qscript))

    def preview(self):
        apply_design(self.qscript, self.get_design())
        if not has_design(self.qscript):
            messagebox.showinfo("界面設計", "尚未放置任何控件。", parent=self)
            return
        values = show_setup_form(self.winfo_toplevel(), self.qscript)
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
        if ctype is None:
            self.status.configure(text="指針：點選/拖曳畫布上的控件。")
        else:
            self._update_help(ctype)
            self.status.configure(
                text="已選取「%s」，在畫布上點一下放置（雙擊工具箱直接放置）。"
                % CONTROL_TYPES[ctype][0])
        self.canvas.focus_set()

    def _unique_name(self, prefix):
        names = {c["name"] for c in self.design["controls"]}
        index = 1
        while "%s%d" % (prefix, index) in names:
            index += 1
        return "%s%d" % (prefix, index)

    def _add_control(self, ctype, x, y):
        self._push_history()
        label, w, h, prefix = CONTROL_TYPES[ctype]
        name = self._unique_name(prefix)
        ctrl = {"type": ctype, "name": name, "text": label if ctype in
                ("label", "button", "radio", "check", "group",
                 "container", "timer") else "",
                "value": "", "options": ["選項1", "選項2"] if ctype in
                ("combo", "list", "tab") else [],
                "x": max(0, min(int(x), self.design["width"] - w)),
                "y": max(0, min(int(y), self.design["height"] - h)),
                "w": w, "h": h}
        if ctype in ("combo", "list", "tab"):
            ctrl["value"] = "選項1"
        elif ctype in ("slider", "progress"):
            ctrl["value"] = "50"
        elif ctype == "timer":
            ctrl["value"] = "1000"
        self.design["controls"].append(ctrl)
        self._selected = len(self.design["controls"]) - 1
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
        x, y = event.x - self._OX, event.y - self._OY
        if self._pending_type:
            self._add_control(self._pending_type, x, y)
            return
        index = self._hit(x, y)
        self._selected = index
        if index is not None:
            c = self.design["controls"][index]
            self._update_help(c["type"])
            if c.get("locked"):
                self.status.configure(
                    text="控件「%s」已鎖定（右鍵可解鎖）。" % c["name"])
            else:
                self._drag = (index, x - c["x"], y - c["y"])
                self._drag_snap = self._snapshot()
        self._redraw()

    def _canvas_drag(self, event):
        if not self._drag:
            return
        index, dx, dy = self._drag
        if getattr(self, "_drag_snap", None):
            self._push_history(self._drag_snap)
            self._drag_snap = None
        c = self.design["controls"][index]
        c["x"] = max(0, min(event.x - self._OX - dx,
                            self.design["width"] - c["w"]))
        c["y"] = max(0, min(event.y - self._OY - dy,
                            self.design["height"] - c["h"]))
        self._redraw()
        self._sync_props()

    def _delete_selected(self):
        if self._selected is None:
            return False
        c = self.design["controls"][self._selected]
        if c.get("locked"):
            self.status.configure(
                text="控件「%s」已鎖定，請先解鎖再刪除。" % c["name"])
            return False
        self._push_history()
        del self.design["controls"][self._selected]
        self._selected = None
        self._redraw()
        self._changed()
        return True

    # ---------- MENU 473 右鍵選單
    def _canvas_menu(self, event):
        self.canvas.focus_set()
        index = self._hit(event.x - self._OX, event.y - self._OY)
        if index is not None:
            self._selected = index
            self._redraw()
        self._paste_at = (event.x - self._OX, event.y - self._OY)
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
            d = self.design
            vals = {"name": form_name,
                    "visible": d.get("visible", "是"),
                    "enabled": d.get("enabled", "是"),
                    "x": "0", "y": "0", "w": str(d["width"]),
                    "h": str(d["height"]),
                    "bg": str(d.get("bg", "F0F0F0")).lstrip("#").upper(),
                    "text": "", "value": "", "options": ""}
            self._extra.pack_forget()
        else:
            c = self.design["controls"][self._selected]
            vals = {"name": c["name"], "visible": c.get("visible", "是"),
                    "enabled": c.get("enabled", "是"),
                    "x": str(c["x"]), "y": str(c["y"]),
                    "w": str(c["w"]), "h": str(c["h"]),
                    "bg": str(c.get("bg", "F0F0F0")).lstrip("#").upper(),
                    "text": c["text"], "value": str(c.get("value", "")),
                    "options": "|".join(c.get("options") or [])}
            if not self._extra.winfo_ismapped():
                self._extra.pack(fill="x", pady=(6, 0),
                                 before=self._grey)
        for key, value in vals.items():
            if key in self._prop_vars:
                self._prop_vars[key].set(value)
        try:
            self._bg_swatch.configure(bg="#" + vals["bg"])
        except Exception:
            pass
        self._refresh_toolbar()

    def _props_changed(self):
        before = self._snapshot()
        bg = self._prop_vars["bg"].get().strip().lstrip("#").upper()
        if not re.fullmatch(r"[0-9A-F]{6}", bg):
            bg = "F0F0F0"
        if self._selected is None:
            d = self.design
            name = self._prop_vars["name"].get().strip()
            if name and not any(ch in name for ch in ' \t=<>+-*/\\&(),."'):
                d["form_name"] = name
            d["visible"] = self._prop_vars["visible"].get() or "是"
            d["enabled"] = self._prop_vars["enabled"].get() or "是"
            d["bg"] = bg
            for key, cap in (("w", DEFAULT_DESIGN["width"]),
                             ("h", DEFAULT_DESIGN["height"])):
                try:
                    d["width" if key == "w" else "height"] = max(
                        16, min(cap, int(self._prop_vars[key].get())))
                except ValueError:
                    pass
            for c in d["controls"]:
                c["w"] = min(c["w"], d["width"])
                c["h"] = min(c["h"], d["height"])
                c["x"] = max(0, min(c["x"], d["width"] - c["w"]))
                c["y"] = max(0, min(c["y"], d["height"] - c["h"]))
        else:
            c = self.design["controls"][self._selected]
            name = self._prop_vars["name"].get().strip()
            # whatsnew 9.21：控件名稱不能以關鍵字命名、重名須提示
            _keywords = {"if", "then", "else", "elseif", "end", "for",
                         "next", "while", "wend", "do", "loop", "sub",
                         "function", "event", "call", "dim", "goto", "rem",
                         "select", "case", "exit", "true", "false"}
            if name != c["name"]:
                if not name or any(ch in name
                                   for ch in ' \t=<>+-*/\\&(),."'):
                    self.status.configure(
                        text="控件名稱不可空白或含運算符號：「%s」。" % name)
                elif name.lower() in _keywords:
                    self.status.configure(
                        text="控件名稱不能以關鍵字來命名：「%s」。" % name)
                elif any(o is not c and o["name"] == name
                         for o in self.design["controls"]):
                    self.status.configure(
                        text="已存在同名控件「%s」，請換一個名稱。" % name)
                else:
                    c["name"] = name
            c["visible"] = self._prop_vars["visible"].get() or "是"
            c["enabled"] = self._prop_vars["enabled"].get() or "是"
            c["bg"] = bg
            c["text"] = self._prop_vars["text"].get()
            c["value"] = self._prop_vars["value"].get()
            options = self._prop_vars["options"].get().strip()
            c["options"] = [o.strip() for o in options.split("|")
                            if o.strip()] if options else []
            for key in ("x", "y", "w", "h"):
                try:
                    c[key] = max(0 if key in ("x", "y") else 16,
                                 int(self._prop_vars[key].get()))
                except ValueError:
                    pass
            c["w"] = min(c["w"], self.design["width"])
            c["h"] = min(c["h"], self.design["height"])
            c["x"] = max(0, min(c["x"], self.design["width"] - c["w"]))
            c["y"] = max(0, min(c["y"], self.design["height"] - c["h"]))
        if self._snapshot() != before:
            self._push_history(before)
        self._redraw()
        self._changed()


    # ---------- 繪製（標尺箭頭＋最佳尺寸＋窗體＋控件）
    def _redraw(self):
        cv = self.canvas
        cv.delete("all")
        W, H = self.design["width"], self.design["height"]
        ox, oy = self._OX, self._OY
        bg = "#" + str(self.design.get("bg", "F0F0F0")).lstrip("#")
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
        cv.create_text(16, oy + H + 34, text="最\n佳\n尺\n寸",
                       font=FONT_SMALL, fill="#222222", justify="center")
        # 窗體本體
        cv.create_rectangle(ox, oy, ox + W, oy + H, fill=bg,
                            outline="#8a8a8a", width=1)
        for index, c in enumerate(self.design["controls"]):
            x, y = ox + c["x"], oy + c["y"]
            w, h = c["w"], c["h"]
            selected = index == self._selected
            outline = _theme_color() if selected else "#7a7a7a"
            width = 2 if selected else 1
            fill = {"group": "", "container": "", "picture": "white",
                    "label": ""}.get(c["type"], "white")
            if c.get("bg") and c["type"] not in ("group", "container",
                                                 "label"):
                fill = "#" + str(c["bg"]).lstrip("#")
            cv.create_rectangle(
                x, y, x + w, y + h, outline=outline, width=width,
                fill=fill,
                dash=(4, 2) if c["type"] in ("group", "container") else None)
            text = c["text"] or c["name"]
            if c["type"] in ("input", "hotkey", "browse"):
                text = str(c.get("value") or "")
                if c["type"] == "browse":
                    text = "%s  [瀏覽...]" % text
            elif c["type"] == "combo":
                text = "%s  ▾" % (c.get("value") or "")
            elif c["type"] == "check":
                text = "☑ %s" % text
            elif c["type"] == "radio":
                text = "◉ %s" % text
            elif c["type"] == "picture":
                text = text or "（圖像）"
            elif c["type"] in ("tab", "list"):
                text = "｜".join(c.get("options") or []) or text
            elif c["type"] in ("slider", "progress"):
                text = "%s：%s" % (CONTROL_TYPES[c["type"]][0],
                                   c.get("value") or "0")
            elif c["type"] == "timer":
                text = "計時器 %sms" % (c.get("value") or "1000")
            anchor = "nw" if c["type"] in ("group", "container",
                                           "tab", "list") else "w"
            tx = x + 4 if anchor == "w" else x + 6
            ty = y + h // 2 if anchor == "w" else y + 4
            cv.create_text(tx, ty, text=text, anchor=anchor,
                           font=FONT_SMALL, fill="#222222")
            if c.get("locked"):
                cv.create_text(x + w, y, text="鎖", anchor="ne",
                               font=FONT_SMALL, fill="#888888")
            if selected:
                cv.create_text(
                    x, y - 4, text="%s（%s）" % (c["name"],
                                                 CONTROL_TYPES[c["type"]][0]),
                    anchor="sw", font=FONT_SMALL, fill=_theme_color())
                for hx, hy in ((x, y), (x + w, y), (x, y + h),
                               (x + w, y + h)):
                    cv.create_rectangle(hx - 3, hy - 3, hx + 3, hy + 3,
                                        fill="white", outline=outline)
        self._sync_props()



# ---------------------------------------------------------------- 新建腳本
def show_new_script_dialog(parent, default_name="我的腳本1"):
    """新建空白腳本對話框（STRING 32963「新建空白腳本」）。

    欄位預設照 66 範例/「我的腳本1.Q」：啟動熱鍵 F10(121)、
    中止熱鍵 F12(123)、循環到按中止鍵為止（DIALOG 136 三種循環方式）。
    確定回傳 dict(name, begin_hotkey, stop_hotkey, repeat_type,
    repeat_number)，取消回傳 None。
    """
    win = tk.Toplevel(parent)
    win.title("新建空白腳本")  # STRING 32963
    win.configure(bg=COLOR_BG)
    win.resizable(False, False)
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
        try:
            number = int(number_var.get())
        except ValueError:
            number = 0
        if repeat_var.get() == 2:
            # DIALOG 136 小時/分鐘/秒換算總秒數（repeat_number 相容）
            try:
                number = (int(hour_var.get() or 0) * 3600
                          + int(minute_var.get() or 0) * 60
                          + int(second_var.get() or 0))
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
    center_window(win, parent)
    win.grab_set()
    parent.wait_window(win)
    return result or None
