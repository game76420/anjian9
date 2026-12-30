# -*- coding: utf-8 -*-
"""按鍵精靈9 Python 復刻版 — 共用 UI 工具（繁體中文、純 tkinter、套用原版 UI icon）。

包含：
- UiBridge：引擎執行緒與 tkinter 主執行緒之間的橋接（MessageBox/InputBox/TracePrint）
- HotkeyCapture：熱鍵擷取按鈕
- UserVarPanel / UserVarDialog：用戶自定義變量設置表單
- PickerWindow：按鍵抓抓輔助工具（放大鏡/顏色/找圖找色測試三頁籤）
- RecorderWindow：錄製腳本
- NewScriptDialog / PackageDialog：新建腳本、製作按鍵小精靈對話框
- TrayIcon：Windows 系統托盤（非 Windows 停用）
- make_package：製作按鍵小精靈（打包 zip）
"""
import configparser
import os
import queue
import re
import sys
import threading
import time
import zipfile

import tkinter as tk
from tkinter import ttk, messagebox, filedialog

# ---------------------------------------------------------------- 相依模組（失敗不崩潰）
IMPORT_ERRORS = []
try:
    from qm_script import hotkey_name as _hotkey_name, parse_uservars as _parse_uservars
    from qm_script import normalize_hotkey as _normalize_hotkey
    from qm_script import ANNOTATION_COLORS as _SCRIPT_ANNOTATION_COLORS
    from qm_script import load_annotation_colors as _script_load_annotation
except Exception as _e:  # pragma: no cover
    IMPORT_ERRORS.append("qm_script 載入失敗：%s" % _e)
    _hotkey_name = None
    _normalize_hotkey = None
    _parse_uservars = None
    _SCRIPT_ANNOTATION_COLORS = None
    _script_load_annotation = None
try:
    import qm_icons as _qm_icons
except Exception:  # 缺 qm_icons.py 時退回純文字
    _qm_icons = None
try:
    from qm_win32 import InputRecorder as _InputRecorder
    from qm_win32 import HotkeyListener as _RegisterHotkeyListener
except Exception as _e:  # pragma: no cover
    IMPORT_ERRORS.append("qm_win32 載入失敗：%s" % _e)
    _InputRecorder = None
    _RegisterHotkeyListener = None

FONT = ("微軟正黑體", 10)
FONT_SMALL = ("微軟正黑體", 9)
FONT_BOLD = ("微軟正黑體", 10, "bold")
FONT_TITLE = ("微軟正黑體", 16, "bold")
CODE_FONT = ("Consolas", 11)

COLOR_BG = "#f3f3f3"        # Step14I PIL量測: picker/editor主底#f3f3f3(原#ece9d8米黃)
COLOR_PANEL = "#f0f0f0"     # Step14I 量測次底#f0f0f0
COLOR_BLUE = "#61a4bb"      # Step14I 量測標題列#61a4bb
COLOR_BLUE_DARK = "#316a90" # Step14I 量測底部列#316a90
COLOR_ACCENT = "#3b7ca7"    # Step14I 量測選中分類#3b7ca7
COLOR_GREEN = "#1faa59"       # 原版綠色主題
COLOR_GREEN_DARK = "#178a47"
COLOR_GREEN_LIGHT = "#dff2e3"

_icon_refs = {}   # PhotoImage 參照保留（防 GC 消失）


def _icon(name, master=None, scale=None, subsample=None):
    """原版 icon（image/），缺檔回 None，UI 退回文字。"""
    if _qm_icons is None:
        return None
    key = (name, scale, subsample)
    if key not in _icon_refs:
        img = _qm_icons.get_icon(name, master=master, scale=scale)
        if img is not None and subsample:
            try:
                img = img.subsample(subsample, subsample)
            except Exception:
                pass
        _icon_refs[key] = img
    return _icon_refs[key]


def _set_win_icon(win, name="app"):
    if _qm_icons is not None:
        _qm_icons.set_window_icon(win, name)


try:
    # Step16B：對話框 tab/Esc/Enter 共用接線 + STRING 原文表
    from qm_help import dialog_keys as _dialog_keys, STRING_MESSAGES
except Exception:  # pragma: no cover
    _dialog_keys = None
    STRING_MESSAGES = {}


def _live_parent(parent):
    """清單15C：parent 為 None/已銷毀回 None，避免 Toplevel/transient
    對死視窗 TclError 使入口按鈕像沒反應（抓抓/錄製/小精靈/神盾）。"""
    try:
        return parent if parent is not None and parent.winfo_exists() else None
    except Exception:
        return None


def _safe_int(value, fallback=0):
    if isinstance(value, bool):
        return fallback
    try:
        return int(float(str(value).strip())) if isinstance(value, str) \
            else int(value)
    except (TypeError, ValueError, OverflowError):
        return fallback


def normalize_elf_type(value):
    """小精靈三型正規化（清單44）：英文常數/MyMacroType 索引/
    中文全稱皆可；索引 0/1/2=免費/會員/商業為推定（STRING
    62018 三行序），未知回空字串不編造。"""
    if isinstance(value, bool):
        return ""
    if isinstance(value, int):
        return {0: "free", 1: "member", 2: "commerce"}.get(value, "")
    text = str(value or "").strip()
    if text in ("free", "member", "commerce"):
        return text
    if text in ("0", "1", "2"):
        return {"0": "free", "1": "member", "2": "commerce"}[text]
    for prefix, canonical in (("免費型", "free"), ("免费型", "free"),
                              ("會員型", "member"), ("会员型", "member"),
                              ("商業型", "commerce"), ("商业型", "commerce")):
        if text.startswith(prefix):
            return canonical
    return ""


def elf_type_index(value):
    """MyMacroType 方案索引（順序對應推定）；未知回 0。"""
    return {"free": 0, "member": 1, "commerce": 2}.get(
        normalize_elf_type(value), 0)


def truthy_setting(value):
    """ini/extra 開關正規化：1/True/"1"/"true" 為真。"""
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return value != 0
    return str(value or "").strip().lower() in ("1", "true", "yes", "on")


def center_window(win, parent=None):
    win.update_idletasks()
    w, h = win.winfo_width(), win.winfo_height()
    parent = _live_parent(parent)
    if parent is not None:
        x = parent.winfo_rootx() + max(0, (parent.winfo_width() - w) // 2)
        y = parent.winfo_rooty() + max(0, (parent.winfo_height() - h) // 2)
    else:
        x = (win.winfo_screenwidth() - w) // 2
        y = (win.winfo_screenheight() - h) // 2
    win.geometry("+%d+%d" % (max(0, x), max(0, y)))


def bind_wheel_scroll(widget, canvas, recursive=True):
    """Step16：滾輪捲 canvas（Windows <MouseWheel>+Linux Button-4/5），
    遞迴綁子控件含下拉框；recursive=False 只綁本體防雙倍捲動。"""
    def handler(event):
        if getattr(event, "num", None) == 4:
            units = -3
        elif getattr(event, "num", None) == 5:
            units = 3
        else:
            delta = getattr(event, "delta", 0) or 0
            if not delta:
                return None  # delta=0 原誤捲向下 3 格
            units = -3 if delta > 0 else 3
        try:
            canvas.yview_scroll(units, "units")
        except Exception:
            return None
        return "break"
    stack = [widget]
    while stack:
        w = stack.pop()
        for seq in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            w.bind(seq, handler, add="+")
        if recursive:
            stack.extend(w.winfo_children())


def show_text_dialog(parent, title, text, width=64, height=22):
    parent = _live_parent(parent)
    width = max(20, min(200, _safe_int(width, 64)))
    height = max(5, min(100, _safe_int(height, 22)))
    win = tk.Toplevel(parent)
    win.title(str(title or ""))
    win.configure(bg=COLOR_BG)
    if parent is not None:
        win.transient(parent)
    _set_win_icon(win)
    txt = tk.Text(win, width=width, height=height, font=FONT, wrap="word",
                  bg="white", relief="sunken", borderwidth=1)
    txt.insert("1.0", "" if text is None else str(text))
    txt.configure(state="disabled")
    _txt_scroll = ttk.Scrollbar(win, orient="vertical", command=txt.yview)
    txt.configure(yscrollcommand=_txt_scroll.set)
    _txt_scroll.pack(side="right", fill="y", pady=8)
    txt.pack(fill="both", expand=True, padx=(8, 0), pady=8)  # Step15B 捲軸
    win.minsize(420, 300)
    ok_btn = ttk.Button(win, text="確定", width=12, command=win.destroy)
    ok_btn.pack(pady=(0, 8))  # DIALOG 100 確定
    # Esc/Enter 關閉＋預設焦點（舊版只能滑鼠點確定，鍵盤無反應）
    win.bind("<Escape>", lambda _e: win.destroy())
    win.bind("<Return>", lambda _e: win.destroy())
    center_window(win, parent)
    ok_btn.focus_set()
    return win


# ---------------------------------------------------------------- 熱鍵名稱（fallback）
_VK_NAMES = {0: "無", 8: "Backspace", 9: "Tab", 13: "Enter", 16: "Shift",
             17: "Ctrl", 18: "Alt", 19: "Pause", 20: "CapsLock", 27: "Esc",
             32: "Space", 33: "PageUp", 34: "PageDown", 35: "End", 36: "Home",
             37: "Left", 38: "Up", 39: "Right", 40: "Down", 45: "Insert",
             46: "Delete", 91: "LWin", 92: "RWin",
             # 清單7：vk_display 原缺 Apps/左右修飾鍵顯示（回「鍵93」等）
             93: "Apps", 160: "LShift", 161: "RShift", 162: "LCtrl",
             163: "RCtrl", 164: "LAlt", 165: "RAlt",
             # 清單9：vk_display 補 Clear/PrintScreen/滑鼠按鈕 VK
             1: "左鍵", 2: "右鍵", 3: "Cancel", 4: "中鍵",
             5: "X1鍵", 6: "X2鍵", 12: "Clear", 44: "PrintScreen",
             106: "Num*", 107: "Num+", 109: "Num-",
             110: "Num.", 111: "Num/", 144: "NumLock", 145: "ScrollLock",
             186: ";", 187: "=", 188: ",", 189: "-", 190: ".", 191: "/",
             192: "`", 219: "[", 220: "\\", 221: "]", 222: "'"}
for _i in range(1, 25):
    _VK_NAMES[111 + _i] = "F%d" % _i
for _i in range(10):
    _VK_NAMES[96 + _i] = "Num%d" % _i


# 滑鼠熱鍵編碼（MENU 209 順序）：範例「鼠標熱鍵功能.Q」BeginHotkey=32771
# 說明為「雙擊鼠標左鍵」，故 32769 起依 MENU 209 順序編碼（其餘為推定）。
MOUSE_HOTKEYS = (
    (32769, "左鍵按下"), (32770, "左鍵彈起"), (32771, "左鍵雙擊"),
    (32772, "右鍵按下"), (32773, "右鍵彈起"), (32774, "右鍵雙擊"),
    (32775, "中鍵按下"), (32776, "中鍵彈起"), (32777, "中鍵雙擊"),
    (32778, "滾輪向下滾動"), (32779, "滾輪向上滾動"),
)
_MOUSE_HOTKEY_LABELS = dict(MOUSE_HOTKEYS)
# 滑鼠熱鍵碼 -> (按鈕虛擬鍵, 動作)；滾輪動作 wheel_down/wheel_up
_MOUSE_HOTKEY_BUTTON = {
    32769: (0x01, "down"), 32770: (0x01, "up"), 32771: (0x01, "double"),
    32772: (0x02, "down"), 32773: (0x02, "up"), 32774: (0x02, "double"),
    32775: (0x04, "down"), 32776: (0x04, "up"), 32777: (0x04, "double"),
    32778: (0, "wheel_down"), 32779: (0, "wheel_up"),
}


def _norm_hotkey(vk, mod=0):
    if _normalize_hotkey is not None:
        return _normalize_hotkey(vk, mod)
    try:
        vk, mod = int(vk or 0), int(mod or 0) & 7
    except (TypeError, ValueError):
        return 0, 0
    return (vk, mod) if 1 <= vk <= 254 or vk in _MOUSE_HOTKEY_LABELS \
        else (0, 0)


def is_mouse_hotkey(vk):
    # 清單9：非數字 vk 原 ValueError 崩潰，改回 False
    vk, _mod = _norm_hotkey(vk, 0)
    return vk in _MOUSE_HOTKEY_LABELS


def vk_display(vk):
    vk, _mod = _norm_hotkey(vk, 0)
    if not vk:
        return "無"
    if vk in _MOUSE_HOTKEY_LABELS:
        return _MOUSE_HOTKEY_LABELS[vk]
    if vk in _VK_NAMES:
        return _VK_NAMES[vk]
    if 48 <= vk <= 57 or 65 <= vk <= 90:
        return chr(vk)
    return "鍵%d" % vk


def hotkey_display(vk, mod=0):
    """mod 位元：1=Alt、2=Ctrl、4=Shift（既有慣例）。
    清單9：非法 vk/mod 不崩潰回「無」、mod 遮罩、修飾鍵主鍵去重複。"""
    vk, mod = _norm_hotkey(vk, mod)
    if not vk:
        return "無"
    if _hotkey_name is not None:
        try:
            name = _hotkey_name(vk, mod)
            if name:
                return name
        except Exception:
            pass
    parts = []
    if mod & 2:
        parts.append("Ctrl")
    if mod & 1:
        parts.append("Alt")
    if mod & 4:
        parts.append("Shift")
    parts.append(vk_display(vk))
    return "+".join(parts)

def parse_uservars_safe(code):
    if isinstance(code, (bytes, bytearray)):
        code = bytes(code).decode("utf-8", "replace")
    elif code is not None and not isinstance(code, str):
        code = str(code)
    if _parse_uservars is not None:
        try:
            return _parse_uservars(code) or []
        except Exception:
            pass
    # 簡易 fallback 解析（qm_script 不可用時仍能顯示設置表單）
    result = []
    for line in (code or "").splitlines():
        m = re.match(r'\s*UserVar\s+([^\s=]+)\s*=\s*(.+?)\s*$', line, re.I)
        if not m:
            continue
        name, rest = m.group(1), m.group(2)
        desc = ""
        dm = re.search(r'"([^"]*)"\s*$', rest)
        if rest.lower().startswith("droplist"):
            options = re.findall(r'"([^"]*)"\s*:\s*("[^"]*"|[^|}]+)', rest)
            options = [(a, b.strip().strip('"')) for a, b in options]
            idx_m = re.search(r'\}\s*=\s*(\d+)', rest)
            idx = int(idx_m.group(1)) if idx_m else 0
            default = options[idx][1] if 0 <= idx < len(options) else ""
            if dm and (not options or dm.group(1) != options[-1][0]):
                desc = dm.group(1)
            result.append({"name": name, "default": default, "desc": desc or name,
                           "kind": "droplist", "options": options})
        else:
            if dm:
                desc = dm.group(1)
                rest = rest[:dm.start()].strip()
            default = rest.strip().strip('"')
            try:
                default = int(default)
            except ValueError:
                try:
                    default = float(default)
                except ValueError:
                    pass
            result.append({"name": name, "default": default, "desc": desc or name,
                           "kind": "value", "options": []})
    return result


def convert_uservar_value(value, default):
    """依預設值型別把 ini/表單字串轉回數字等型別。"""
    if isinstance(default, bool):
        if isinstance(value, str):
            return value.strip().lower() in ("1", "true", "yes", "是")
        return bool(value)
    if isinstance(default, int):
        try:
            return int(float(value))
        except (TypeError, ValueError, OverflowError):
            return default
    if isinstance(default, float):
        try:
            result = float(value)
        except (TypeError, ValueError, OverflowError):
            return default
        return result if result == result and abs(result) != float("inf") \
            else default
    return value


# ---------------------------------------------------------------- 批註高亮色
# Step14K D25：九色表唯一真相在 qm_script.ANNOTATION_COLORS
# （annotation.xml 九項原文順序）；本模組只轉出同一物件/函數，
# 不再維護副本與脆弱正規式（屬性換序/單引號原會解析失敗）。
if _SCRIPT_ANNOTATION_COLORS is not None:
    ANNOTATION_COLORS = _SCRIPT_ANNOTATION_COLORS
    load_annotation_colors = _script_load_annotation
else:  # qm_script 缺檔退路（不崩潰）
    ANNOTATION_COLORS = (
        ("變量（推薦顏色）", "#ff00ff"), ("常量（推薦顏色）", "#ffaa00"),
        ("過程（推薦顏色）", "#0066ff"), ("自定義1", "#007777"),
        ("自定義2", "#770077"), ("自定義3", "#777700"),
        ("自定義4", "#55aa55"), ("自定義5", "#aa5555"),
        ("自定義6", "#5555aa"),
    )

    def load_annotation_colors(path=None):
        return list(ANNOTATION_COLORS)


# ---------------------------------------------------------------- 引擎 <-> UI 橋接
_MSG_BUTTONS = {
    0: [("確定", 1)],                                   # vbOKOnly
    1: [("確定", 1), ("取消", 2)],                      # vbOKCancel
    2: [("終止", 3), ("重試", 4), ("忽略", 5)],        # vbAbortRetryIgnore（STRING 61927 終止/重試/忽略）
    3: [("是", 6), ("否", 7), ("取消", 2)],            # vbYesNoCancel
    4: [("是", 6), ("否", 7)],                          # vbYesNo
    5: [("重試", 4), ("取消", 2)],                      # vbRetryCancel
}


class UiBridge:
    """把引擎執行緒的 MessageBox/InputBox/TracePrint 安全送到主執行緒顯示。"""

    def __init__(self, root, trace_cb=None):
        self.root = root
        self.trace_cb = trace_cb
        self._queue = queue.Queue()
        self._alive = True
        self._main_thread = threading.get_ident()
        self._poll()

    def close(self):
        # 清單15C：原 close 只設旗標，等待中的引擎執行緒
        # event.wait() 永遠不醒（關閉後殘留/掛住）；現排空佇列喚醒。
        self._alive = False
        try:
            while True:
                kind, _payload, event, box = self._queue.get_nowait()
                box.setdefault("value", 1 if kind == "msgbox" else
                               "" if kind == "inputbox" else None)
                if event is not None:
                    event.set()
        except queue.Empty:
            pass

    def _poll(self):
        if not self._alive:
            return
        try:
            while True:
                kind, payload, event, box = self._queue.get_nowait()
                try:
                    if kind == "trace":
                        if self.trace_cb:
                            self.trace_cb(payload)
                    elif kind == "msgbox":
                        box["value"] = self._msgbox_dialog(*payload)
                    elif kind == "inputbox":
                        box["value"] = self._inputbox_dialog(*payload)
                    elif kind == "tip":
                        self._tip_dialog(payload)
                        if self.trace_cb:
                            self.trace_cb(payload)
                    elif kind == "call":
                        box["value"] = payload()
                except Exception as exc:  # 對話框失敗時回傳預設值，不讓引擎卡死
                    box.setdefault("value", 1 if kind == "msgbox" else "")
                    box["error"] = exc
                finally:
                    if event is not None:
                        event.set()
        except queue.Empty:
            pass
        try:
            self.root.after(50, self._poll)
        except tk.TclError:
            self._alive = False

    def _request(self, kind, payload, default):
        if threading.get_ident() == self._main_thread:
            if kind == "msgbox":
                return self._msgbox_dialog(*payload)
            if kind == "inputbox":
                return self._inputbox_dialog(*payload)
            if kind == "call":
                # 舊版主執行緒 call_in_main 直接回 default 不執行
                return payload()
            return default
        if not self._alive:
            return default  # 已關閉原仍排入佇列永遠等待
        event = threading.Event()
        box = {}
        self._queue.put((kind, payload, event, box))
        # 輪詢等待：close() 後即使佇列競態漏喚醒也能離開
        while not event.wait(0.1):
            if not self._alive:
                return box.get("value", default)
        return box.get("value", default)

    # 供 QMEngine 注入的 callback
    def msgbox(self, text, title="", buttons=0):
        buttons = _safe_int(buttons, 0)
        return self._request("msgbox", (str(text), str(title or "按鍵精靈"), buttons & 7), 1)

    def inputbox(self, prompt, title="", default=""):
        return self._request("inputbox",
                             (str(prompt), str(title or "按鍵精靈"), str(default or "")), "")

    def trace(self, text):
        if threading.get_ident() == self._main_thread:
            if self.trace_cb:
                try:
                    self.trace_cb(str(text))
                except Exception:
                    pass
        elif self._alive:
            self._queue.put(("trace", str(text), None, {}))

    def show_tip(self, text):
        if self._alive:
            self._queue.put(("tip", str(text), None, {}))

    def call_in_main(self, func):
        return self._request("call", func, None)

    # ---- 以下只在主執行緒執行 ----
    def _msgbox_dialog(self, text, title, buttons):
        win = tk.Toplevel(self.root)
        win.title(title)
        win.configure(bg=COLOR_BG)
        win.transient(self.root)
        win.resizable(False, False)
        _btns = _MSG_BUTTONS.get(buttons, _MSG_BUTTONS[0])
        # 無「取消」按鈕時按右上角關閉回傳第一顆按鈕（如 vbOKOnly 回 1）
        result = {"value": 2 if any(v == 2 for _l, v in _btns) else _btns[0][1]}
        ttk.Label(win, text=text, font=FONT, wraplength=420,
                  justify="left").pack(padx=16, pady=14, anchor="w")
        frame = ttk.Frame(win)
        frame.pack(pady=(0, 12))
        _first = None
        for label, value in _btns:
            btn = ttk.Button(
                frame, text=label, width=10,
                command=lambda v=value: (result.update(value=v), win.destroy()))
            btn.pack(side="left", padx=4)
            if _first is None:
                _first = btn
        if _first is not None:
            _first.focus_set()
        win.bind("<Escape>", lambda _e: win.destroy())
        win.protocol("WM_DELETE_WINDOW", win.destroy)
        center_window(win, self.root)
        try:
            win.grab_set()
        except tk.TclError:
            pass
        win.wait_window()
        return result["value"]

    def _inputbox_dialog(self, prompt, title, default):
        win = tk.Toplevel(self.root)
        win.title(title)
        win.configure(bg=COLOR_BG)
        win.transient(self.root)
        win.resizable(False, False)
        result = {"value": ""}
        ttk.Label(win, text=prompt, font=FONT, wraplength=380,
                  justify="left").pack(padx=16, pady=(14, 6), anchor="w")
        var = tk.StringVar(value=default)
        entry = ttk.Entry(win, textvariable=var, width=44, font=FONT)
        entry.pack(padx=16, pady=4)
        entry.focus_set()
        entry.select_range(0, "end")
        frame = ttk.Frame(win)
        frame.pack(pady=12)

        def ok():
            result["value"] = var.get()
            win.destroy()
        ttk.Button(frame, text="確定", width=10, command=ok).pack(side="left", padx=4)
        ttk.Button(frame, text="取消", width=10, command=win.destroy).pack(side="left", padx=4)
        win.bind("<Return>", lambda e: ok())
        win.bind("<Escape>", lambda e: win.destroy())
        center_window(win, self.root)
        try:
            win.grab_set()
        except tk.TclError:
            pass
        win.wait_window()
        return result["value"]

    def _tip_dialog(self, text):
        win = tk.Toplevel(self.root)
        win.overrideredirect(True)
        win.attributes("-topmost", True)
        label = tk.Label(win, text=text, font=FONT_BOLD, bg="#ffffe1",
                         fg="#333333", relief="solid", borderwidth=1,
                         padx=12, pady=8, wraplength=420, justify="left")
        label.pack()
        win.update_idletasks()
        x = win.winfo_screenwidth() - win.winfo_width() - 24
        y = win.winfo_screenheight() - win.winfo_height() - 64
        win.geometry("+%d+%d" % (max(0, x), max(0, y)))
        win.after(3000, lambda: win.winfo_exists() and win.destroy())


# ---------------------------------------------------------------- 熱鍵擷取元件
_KEYSYM_VK = {
    "Return": 13, "KP_Enter": 13, "Escape": 27, "space": 32, "Tab": 9,
    "BackSpace": 8, "Delete": 46, "Insert": 45, "Home": 36, "End": 35,
    "Prior": 33, "Next": 34, "Left": 37, "Up": 38, "Right": 39, "Down": 40,
    "Caps_Lock": 20, "Num_Lock": 144, "Scroll_Lock": 145, "Pause": 19,
    "Print": 44, "minus": 189, "equal": 187, "comma": 188, "period": 190,
    "slash": 191, "backslash": 220, "semicolon": 186, "apostrophe": 222,
    "bracketleft": 219, "bracketright": 221, "grave": 192,
}
for _i in range(1, 25):
    _KEYSYM_VK["F%d" % _i] = 111 + _i
for _i in range(10):
    _KEYSYM_VK["KP_%d" % _i] = 96 + _i
_MODIFIER_KEYSYMS = {"Shift_L", "Shift_R", "Control_L", "Control_R",
                     "Alt_L", "Alt_R", "Super_L", "Super_R"}


class HotkeyCapture(ttk.Frame):
    """按一下按鈕後擷取下一個按鍵（含 Ctrl/Alt/Shift 組合），✕ 清除。"""

    # 擷取期間暫停全域熱鍵的回呼（主視窗註冊）：已 RegisterHotKey 的
    # F10 等會被系統吃掉、Tk 收不到，擷取框永遠停在「請按熱鍵…」；
    # 輪詢/hook 模式則會誤觸原動作。開始擷取呼叫 suspend、結束 resume。
    suspend_hooks = []
    _active = None

    def __init__(self, parent, vk=0, mod=0, width=14, on_change=None):
        super().__init__(parent)
        self._vk = _safe_int(vk, 0)
        self._mod = _safe_int(mod, 0) & 7
        self.on_change = on_change
        self._capturing = False
        self.button = ttk.Button(self, width=width, command=self._start_capture)
        self.button.pack(side="left")
        ttk.Button(self, text="✕", width=3, command=self.clear).pack(side="left", padx=(2, 0))
        # MENU 209：右鍵選單 鍵盤熱鍵(Shift/Ctrl/Alt)/滑鼠熱鍵(左/右/中/滾輪)
        self.button.bind("<Button-3>", self._popup_menu)
        self.bind("<Destroy>", self._on_destroy)
        self._refresh()

    def _on_destroy(self, event):
        if event.widget is self and self._capturing:
            self._stop_capture()

    def _popup_menu(self, event):
        menu = tk.Menu(self, tearoff=0, font=FONT)
        kb = tk.Menu(menu, tearoff=0, font=FONT)
        self._menu_vars = []   # 保留 BooleanVar 參照，避免被 GC 後勾選失效
        for label, bit in (("Shift", 4), ("Ctrl", 2), ("Alt", 1)):
            var = tk.BooleanVar(value=bool(self._mod & bit))
            self._menu_vars.append(var)
            kb.add_checkbutton(
                label=label, variable=var,
                command=lambda b=bit: self._toggle_mod(b))
        kb.add_separator()     # MENU 209 鍵盤熱鍵子選單尾端分隔線（id=0）
        menu.add_cascade(label="鍵盤熱鍵", menu=kb)
        mouse = tk.Menu(menu, tearoff=0, font=FONT)
        for code, label in MOUSE_HOTKEYS:
            mouse.add_command(label=label,
                              command=lambda c=code: self._set_mouse(c))
            if code in (32771, 32774, 32777):
                mouse.add_separator()
        menu.add_cascade(label="滑鼠熱鍵", menu=mouse)
        menu.tk_popup(event.x_root, event.y_root)
        return "break"

    def _toggle_mod(self, bit):
        self._mod ^= bit
        self._refresh()
        if self.on_change:
            self.on_change(self._vk, self._mod)

    def _set_mouse(self, code):
        self._vk = int(code)
        self._refresh()
        if self.on_change:
            self.on_change(self._vk, self._mod)

    def _refresh(self):
        self.button.configure(text=hotkey_display(self._vk, self._mod))

    def get(self):
        return self._vk, self._mod

    def set(self, vk, mod=0):
        self._vk, self._mod = _safe_int(vk, 0), _safe_int(mod, 0) & 7
        self._refresh()

    def clear(self):
        if self._capturing:
            self._stop_capture()
        self.set(0, 0)
        if self.on_change:
            self.on_change(0, 0)

    def _start_capture(self):
        if self._capturing:
            # 清單19：Esc 已改為擷取熱鍵，取消擷取改再按一次擷取鈕
            self._stop_capture()
            return
        # 同頁另一擷取框進行中：先取消它，避免兩框同時卡「請按熱鍵…」
        active = HotkeyCapture._active
        if active is not None and active is not self:
            try:
                active._stop_capture()
            except tk.TclError:
                pass
        HotkeyCapture._active = self
        self._capturing = True
        for hook in list(HotkeyCapture.suspend_hooks):
            try:
                hook(True)
            except Exception:
                pass
        self.button.configure(text="請按熱鍵…")
        # F10 是選單啟動鍵：Tk 處理後事件不到 "all" bindtag（實測
        # widget/toplevel 看得到、bind_all 看不到），只綁 bind_all 時
        # F10 永遠擷取不到（網友反應啟動/停止熱鍵設不了 F9/F10）。
        # 改綁按鈕本身（bindtag 最先，return "break" 可攔編輯器
        # toplevel 的 F10 調試/F12 中止綁定）＋所在 toplevel；
        # 不用 unbind_all，避免清掉其他擷取者的 <KeyPress> 綁定。
        self._capture_binds = []
        for widget in (self.button, self.winfo_toplevel()):
            funcid = widget.bind("<KeyPress>", self._on_key, add="+")
            self._capture_binds.append((widget, funcid))
        self.button.focus_set()

    def _stop_capture(self):
        was_capturing = self._capturing
        self._capturing = False
        if HotkeyCapture._active is self:
            HotkeyCapture._active = None
        if was_capturing:
            for hook in list(HotkeyCapture.suspend_hooks):
                try:
                    hook(False)
                except Exception:
                    pass
        for widget, funcid in getattr(self, "_capture_binds", []):
            try:
                widget.unbind("<KeyPress>", funcid)
            except tk.TclError:
                pass
        self._capture_binds = []
        self._refresh()

    def _on_key(self, event):
        if not self._capturing:
            return None
        if event.keysym in _MODIFIER_KEYSYMS:
            return "break"
        # 清單19：Esc 直接擷取為熱鍵 vk=27（網友回報「終止鍵 ESC
        # 抓不到」根因即舊版在此把 Escape 當取消擷取，中止/啟動/
        # 全部中止都設不了 Esc）。原版證據：熱鍵欄為
        # msctls_hotkey32（主 exe 資源 3 處），該控件 WM_KEYDOWN
        # 對 ESC/ENTER/TAB/SPACE/DEL/BACKSPACE 交 DefWindowProc、
        # 不設為熱鍵（Microsoft 文件），原版擷取欄推定同樣設不了
        # 純 Esc；但 .Q 格式 StopHotkey 為一般 vk、原版鍵名表含
        # 0x1b Esc，格式與註冊端皆支援。故本版擷取 Esc 為刻意
        # 追加（與既有 Enter/Space 可擷取一致），取消擷取改按
        # 擷取鈕本身或對話框「取消」。
        vk = _KEYSYM_VK.get(event.keysym)
        if vk is None and len(event.keysym) == 1:
            vk = ord(event.keysym.upper())
        if vk is None and event.char and len(event.char) == 1:
            vk = ord(event.char.upper())
        if vk is None:
            self._stop_capture()
            return "break"
        state = event.state or 0
        mod = 0
        if state & 0x0001:
            mod |= 4    # Shift
        if state & 0x0004:
            mod |= 2    # Ctrl
        if state & 0x20000 or state & 0x0008:
            mod |= 1    # Alt
        self._vk, self._mod = vk, mod
        self._stop_capture()
        if self.on_change:
            self.on_change(vk, mod)
        return "break"


# ---------------------------------------------------------------- 熱鍵模式
# 證據：DIALOG 238 熱鍵模式五式原文；STRING 62025 切換需重啟提示。
HOTKEY_MODES = (
    "普通模式（不佔用熱鍵原有功能，相容性稍差）",
    "增強模式（相容性最好，但佔用熱鍵原有功能）",
    "硬體模式（能解除屏蔽，只適用於win2000以上）",
    "軟體模式（相容性好，但可能被誤報木馬或病毒）",
    "共用模式（相容性好，可適用大部分作業系統）",
)
_MOD_VKS = ((1, 0x12), (2, 0x11), (4, 0x10))   # Alt/Ctrl/Shift 虛擬鍵碼


class HotkeyModeListener:
    """依設置「熱鍵模式」選擇註冊方式（DIALOG 238 五式）。

    介面與 qm_win32.HotkeyListener 相同：register/unregister_all/start/stop，
    callback(hotkey_id) 在監聽執行緒呼叫，UI 端自行切回主執行緒。
    - 0 普通模式：GetAsyncKeyState 輪詢邊緣觸發，不佔用熱鍵原有功能。
    - 1 增強模式：RegisterHotKey（佔用熱鍵原有功能）。
    - 2 硬體模式：需驅動解除屏蔽，純 Python 無法等同，降級增強模式。
    - 3 軟體模式：WH_KEYBOARD_LL 低階 hook 監聽（不攔截按鍵）。
    - 4 共用模式：原版實作方式無證據，降級增強模式。
    非 Windows 為 no-op（register 仍記錄，方便測試檢查）。
    """

    def __init__(self, callback, mode=1, on_error=None):
        self.callback = callback
        # 清單15C F10回報：RegisterHotKey 衝突錯誤轉交 UI 日誌
        self.on_error = on_error
        self.registration_errors = {}
        self.last_error = ""
        mode = _safe_int(mode, 1)
        self.mode = mode if 0 <= mode <= 4 else 1
        # 實際生效方式：2/4 降級為 1（增強），degraded 供 UI 明說
        self.effective_mode = self.mode if self.mode in (0, 1, 3) else 1
        self.degraded = self.effective_mode != self.mode
        self.is_windows = sys.platform == "win32"
        self._registered = {}       # id -> (vk, mod)
        self._running = False
        self._thread = None
        self._thread_id = None
        self._inner = None          # 增強模式的 RegisterHotkey listener

    def register(self, hotkey_id, vk, mod=0):
        # 清單9：非法 id/vk 不崩潰、同 id 非法值移除舊註冊、mod 遮罩
        if isinstance(hotkey_id, bool) or (
                isinstance(hotkey_id, float)
                and not hotkey_id.is_integer()):
            return
        try:
            hotkey_id = int(hotkey_id)
        except (TypeError, ValueError, OverflowError):
            return
        vk, mod = _norm_hotkey(vk, mod)
        if not vk:
            self._registered.pop(hotkey_id, None)
            if self._inner is not None:
                self._inner.register(hotkey_id, 0, 0)
            return
        # 同 listener 同 (vk,mod) 兩 id：第二個 RegisterHotKey 必失敗，
        # 先記錄衝突（F10 多支同鍵時 UI 才能回報而非靜默沒反應）
        for _hid, _spec in list(self._registered.items()):
            if _hid != hotkey_id and _spec == (vk, mod) \
                    and not is_mouse_hotkey(vk):
                self.registration_errors[hotkey_id] = (vk, mod, 1409)
                self.last_error = "熱鍵 %s 已被其他動作註冊" % hotkey_display(vk, mod)
                if self.on_error is not None:
                    try:
                        self.on_error(hotkey_id, vk, mod, 1409)
                    except Exception:
                        pass
                return
        self._registered[hotkey_id] = (vk, mod)
        self.registration_errors.pop(hotkey_id, None)
        # 滑鼠熱鍵（MENU 209，32769~32779）RegisterHotKey 不支援，
        # 改由輪詢/滑鼠 hook 處理，不送進增強模式內層。
        if self._inner is not None and not is_mouse_hotkey(vk):
            self._inner.register(hotkey_id, vk, mod)

    def unregister_all(self):
        self._registered.clear()
        self.registration_errors.clear()
        if self._inner is not None:
            self._inner.unregister_all()

    def start(self):
        if self._running:
            return
        self._running = True
        if not self.is_windows:
            return
        if self.effective_mode == 1:
            if _RegisterHotkeyListener is None:
                self.last_error = "RegisterHotKey 後端未載入，全域熱鍵不可用"
                self._running = False
                return
            def _fwd_error(hid, vk, mod, err):
                self.registration_errors[hid] = (vk, mod, err)
                self.last_error = (
                    "熱鍵 %s 註冊失敗（錯誤碼 %s，可能已被其他腳本/"
                    "程式佔用）" % (hotkey_display(vk, mod), err))
                if self.on_error is not None:
                    try:
                        self.on_error(hid, vk, mod, err)
                    except Exception:
                        pass
            try:
                self._inner = _RegisterHotkeyListener(
                    self.callback, on_error=_fwd_error)
            except TypeError:
                self._inner = _RegisterHotkeyListener(self.callback)
            for hid, (vk, mod) in list(self._registered.items()):
                if not is_mouse_hotkey(vk):
                    self._inner.register(hid, vk, mod)
            self._inner.start()
            # 滑鼠熱鍵另起輪詢執行緒（滾輪熱鍵在此模式降級不觸發，
            # 軟體模式 hook 才支援滾輪）
            self._thread = threading.Thread(
                target=self._poll_loop, kwargs={"mouse_only": True},
                daemon=True, name="qm-hotkey-mouse")
            self._thread.start()
            return
        target = self._poll_loop if self.effective_mode == 0 else self._hook_loop
        self._thread = threading.Thread(target=target, daemon=True,
                                        name="qm-hotkey-mode")
        self._thread.start()

    def stop(self):
        self._running = False
        if self._inner is not None:
            try:
                self._inner.stop()
            except Exception:
                pass
            self._inner = None
        if self.is_windows and self._thread_id:
            try:
                import ctypes
                ctypes.windll.user32.PostThreadMessageW(
                    self._thread_id, 0x0012, 0, 0)   # WM_QUIT
            except Exception:
                pass

    def _mod_down(self, user32, mod, main_vk=0):
        # 清單9：主鍵即修飾鍵（Shift/Ctrl/Alt 本身）時不要求該
        # 修飾鍵「未按下」，否則精確比對永遠不成立、熱鍵永不觸發
        _main_bit = {16: 4, 160: 4, 161: 4, 17: 2, 162: 2, 163: 2,
                     18: 1, 164: 1, 165: 1}.get(main_vk, 0)
        for bit, vk in _MOD_VKS:
            if bit == _main_bit:
                continue
            down = bool(user32.GetAsyncKeyState(vk) & 0x8000)
            if bool(mod & bit) != down:
                return False
        return True

    def _fire(self, hid):
        try:
            self.callback(hid)
        except Exception:
            pass

    def _poll_loop(self, mouse_only=False):
        # 普通模式：輪詢按鍵狀態，按下邊緣觸發一次（不佔用原有功能）
        # 滑鼠熱鍵（MENU 209）：按下/彈起邊緣、雙擊（400ms 內兩次按下）；
        # 滾輪熱鍵輪詢無法偵測，僅軟體模式滑鼠 hook 支援（降級明說）。
        import ctypes
        user32 = ctypes.windll.user32
        was_down = {}
        last_press = {}
        while self._running:
            for hid, (vk, mod) in list(self._registered.items()):
                if is_mouse_hotkey(vk):
                    btn, action = _MOUSE_HOTKEY_BUTTON[vk]
                    if not btn:      # 滾輪：輪詢不支援
                        continue
                    down = bool(user32.GetAsyncKeyState(btn) & 0x8000)
                    mod_ok = self._mod_down(user32, mod, vk)
                    prev = was_down.get(hid, False)
                    # 清單9：彈起熱鍵以按下當下修飾狀態為準，先放開
                    # Ctrl 再放開滑鼠仍觸發（原 mod_ok 變 False 漏觸發）
                    if down and not prev:
                        last_press[(hid, "mod")] = mod_ok
                    if mod_ok or (action == "up" and prev and not down
                                  and last_press.get((hid, "mod"))):
                        if action == "down" and down and not prev:
                            self._fire(hid)
                        elif action == "up" and prev and not down:
                            self._fire(hid)
                        elif action == "double" and down and not prev:
                            now = time.monotonic()
                            if now - last_press.get(hid, 0) <= 0.4:
                                self._fire(hid)
                                last_press[hid] = 0
                            else:
                                last_press[hid] = now
                    was_down[hid] = down
                    continue
                if mouse_only:
                    continue
                down = bool(vk and (user32.GetAsyncKeyState(vk) & 0x8000)
                            and self._mod_down(user32, mod, vk))
                if down and not was_down.get(hid):
                    self._fire(hid)
                was_down[hid] = down
            time.sleep(0.03)

    def _hook_loop(self):
        # 軟體模式：WH_KEYBOARD_LL hook（與錄製同機制；不攔截，CallNextHookEx）
        import ctypes
        from ctypes import wintypes
        user32 = ctypes.windll.user32
        kernel32 = ctypes.windll.kernel32
        self._thread_id = kernel32.GetCurrentThreadId()
        HOOKPROC = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, ctypes.c_int,
                                      wintypes.WPARAM, wintypes.LPARAM)

        class KBDLLHOOKSTRUCT(ctypes.Structure):
            _fields_ = [("vkCode", wintypes.DWORD),
                        ("scanCode", wintypes.DWORD),
                        ("flags", wintypes.DWORD), ("time", wintypes.DWORD),
                        ("dwExtraInfo", ctypes.c_void_p)]

        _keys_down = set()

        def kb_proc(code, wparam, lparam):
            if code >= 0 and wparam in (0x0100, 0x0104, 0x0101, 0x0105):
                info = ctypes.cast(
                    lparam, ctypes.POINTER(KBDLLHOOKSTRUCT)).contents
                vk = int(info.vkCode)
                if wparam in (0x0101, 0x0105):  # KEYUP/SYSKEYUP
                    _keys_down.discard(vk)
                elif not (info.flags & 0x10):   # 非腳本注入按鍵
                    # 清單9：長按自動重複（WM_KEYDOWN 連發）只觸發一次，
                    # 與普通模式輪詢邊緣觸發一致
                    repeat = vk in _keys_down
                    _keys_down.add(vk)
                    if not repeat:
                        for hid, (rvk, mod) in list(
                                self._registered.items()):
                            if rvk == vk and self._mod_down(
                                    user32, mod, vk):
                                self._fire(hid)
            return user32.CallNextHookEx(None, code, wparam, lparam)

        # 滑鼠熱鍵（MENU 209）：WH_MOUSE_LL，含滾輪上下
        class MSLLHOOKSTRUCT(ctypes.Structure):
            _fields_ = [("x", wintypes.LONG), ("y", wintypes.LONG),
                        ("mouseData", wintypes.DWORD),
                        ("flags", wintypes.DWORD), ("time", wintypes.DWORD),
                        ("dwExtraInfo", ctypes.c_void_p)]

        _mouse_msgs = {0x0201: (0x01, "down"), 0x0202: (0x01, "up"),
                       0x0203: (0x01, "double"), 0x0204: (0x02, "down"),
                       0x0205: (0x02, "up"), 0x0206: (0x02, "double"),
                       0x0207: (0x04, "down"), 0x0208: (0x04, "up"),
                       0x0209: (0x04, "double")}

        def mouse_proc(code, wparam, lparam):
            if code >= 0:
                info = ctypes.cast(
                    lparam, ctypes.POINTER(MSLLHOOKSTRUCT)).contents
                if not (info.flags & 0x01):     # 非注入事件
                    if wparam == 0x020A:        # WM_MOUSEWHEEL
                        delta = ctypes.c_short(
                            (info.mouseData >> 16) & 0xFFFF).value
                        # 清單9：delta=0 不誤判滾輪向下
                        action = ("wheel_up" if delta > 0 else
                                  "wheel_down" if delta < 0 else None)
                        btn = 0
                    else:
                        btn, action = _mouse_msgs.get(wparam, (None, None))
                    if action:
                        for hid, (rvk, mod) in list(
                                self._registered.items()):
                            if _MOUSE_HOTKEY_BUTTON.get(rvk) == (btn, action) \
                                    and self._mod_down(user32, mod, rvk):
                                self._fire(hid)
            return user32.CallNextHookEx(None, code, wparam, lparam)

        self._kb_cb = HOOKPROC(kb_proc)     # 保留參照防 GC
        self._mouse_cb = HOOKPROC(mouse_proc)
        hook = user32.SetWindowsHookExW(
            13, self._kb_cb, kernel32.GetModuleHandleW(None), 0)
        mouse_hook = user32.SetWindowsHookExW(
            14, self._mouse_cb, kernel32.GetModuleHandleW(None), 0)
        msg = wintypes.MSG()
        while self._running:
            ret = user32.GetMessageW(ctypes.byref(msg), None, 0, 0)
            if ret <= 0:
                break
        if hook:
            user32.UnhookWindowsHookEx(hook)
        if mouse_hook:
            user32.UnhookWindowsHookEx(mouse_hook)
        self._thread_id = None


# ---------------------------------------------------------------- UserVar 表單
class UserVarPanel(ttk.Frame):
    """依 parse_uservars 結果產生的設置表單（下拉/輸入/勾選）。"""

    def __init__(self, parent, uservars, values=None):
        super().__init__(parent)
        self.uservars = uservars or []
        self._widgets = {}
        values = values or {}
        if not self.uservars:
            # STRING 108 使用者定義變數
            ttk.Label(self, text="（此腳本沒有使用者定義變數 UserVar）",
                      font=FONT).pack(anchor="w", padx=8, pady=8)
            return
        for row, uv in enumerate(self.uservars):
            name = uv.get("name", "")
            desc = uv.get("desc") or name
            default = uv.get("default", "")
            current = convert_uservar_value(values.get(name, default), default)
            _is_check = isinstance(default, bool) or uv.get("kind") == "checkbox"
            ttk.Label(self, text="" if _is_check else "%s：" % desc,
                      font=FONT).grid(
                row=row, column=0, sticky="e", padx=8, pady=4)
            if uv.get("kind") == "droplist" and uv.get("options"):
                labels = [str(o[0]) for o in uv["options"]]
                combo = ttk.Combobox(self, values=labels, state="readonly",
                                     width=34, font=FONT)
                idx = 0
                for i, (_label, val) in enumerate(uv["options"]):
                    if str(val) == str(current):
                        idx = i
                        break
                combo.current(idx)
                combo.grid(row=row, column=1, sticky="ew", padx=4, pady=4)  # Step15B
                self._widgets[name] = ("droplist", combo, uv)
            elif isinstance(default, bool) or uv.get("kind") == "checkbox":
                var = tk.BooleanVar(value=bool(current))
                ttk.Checkbutton(self, variable=var, text=desc).grid(
                    row=row, column=1, sticky="w", padx=4, pady=4)
                self._widgets[name] = ("checkbox", var, uv)
            else:
                var = tk.StringVar(value="" if current is None else str(current))
                ttk.Entry(self, textvariable=var, width=36, font=FONT).grid(
                    row=row, column=1, sticky="ew", padx=4, pady=4)  # Step15B
                self._widgets[name] = ("value", var, uv)
            ttk.Label(self, text="(%s)" % name, font=FONT_SMALL,
                      foreground="#666666").grid(row=row, column=2, sticky="w", pady=4)
        self.columnconfigure(1, weight=1)  # Step15B 欄位隨寬伸展

    def reset(self):
        """恢復默認（DIALOG 266「恢復默認」）：欄位回到 UserVar 預設值。"""
        for _name, (kind, widget, uv) in self._widgets.items():
            default = uv.get("default", "")
            if kind == "droplist":
                options = uv.get("options") or []
                idx = 0
                for i, (_label, val) in enumerate(options):
                    if str(val) == str(default):
                        idx = i
                        break
                widget.current(idx)
            elif kind == "checkbox":
                widget.set(bool(convert_uservar_value(default, False)))
            else:
                widget.set("" if default is None else str(default))

    def get_values(self):
        values = {}
        for name, (kind, widget, uv) in self._widgets.items():
            if kind == "droplist":
                idx = widget.current()
                options = uv.get("options") or []
                values[name] = options[idx][1] if 0 <= idx < len(options) else uv.get("default", "")
            elif kind == "checkbox":
                values[name] = 1 if widget.get() else 0
            else:
                values[name] = convert_uservar_value(widget.get(), uv.get("default", ""))
        return values


class UserVarDialog(tk.Toplevel):
    def __init__(self, parent, uservars, values=None, title="自定義界面"):  # DIALOG 266
        parent = _live_parent(parent)
        super().__init__(parent)
        self.title(str(title or "自定義界面"))
        self.configure(bg=COLOR_BG)
        if parent is not None:
            self.transient(parent)
        _set_win_icon(self)
        self.result = None
        # DIALOG 266 id=1332 自定義界面區域群組標題原文
        _group = ttk.LabelFrame(
            self, text="自定義界面區域（界面最佳尺寸支援605X246像素,"
                       "VB裡控件尺寸為9075x3690）")
        _group.pack(fill="both", expand=True, padx=8, pady=(8, 4))
        # Step15B 多 UserVar 時捲動，底部鈕不被擠出
        _uv_canvas = tk.Canvas(_group, highlightthickness=0,
                               yscrollincrement=24)
        _uv_scroll = ttk.Scrollbar(_group, orient="vertical",
                                   command=_uv_canvas.yview)
        _uv_canvas.configure(yscrollcommand=_uv_scroll.set)
        _uv_scroll.pack(side="right", fill="y")
        _uv_canvas.pack(side="left", fill="both", expand=True)
        self.panel = UserVarPanel(_uv_canvas, uservars, values)
        _uv_win = _uv_canvas.create_window((0, 0), window=self.panel,
                                           anchor="nw")
        self.panel.bind("<Configure>", lambda _e: _uv_canvas.configure(
            scrollregion=_uv_canvas.bbox("all")))
        _uv_canvas.bind("<Configure>", lambda e: _uv_canvas.itemconfigure(
            _uv_win, width=e.width))
        self._uv_canvas = _uv_canvas
        self._uv_scroll = _uv_scroll
        bind_wheel_scroll(self.panel, _uv_canvas)  # Step16 任意子控件滾輪
        bind_wheel_scroll(_uv_canvas, _uv_canvas, recursive=False)
        self.minsize(520, 320)
        # DIALOG 266 自定義界面：保存(125,190)/恢復默認(190,190)/退出(255,190)
        frame = ttk.Frame(self)
        frame.pack(pady=(10, 4))
        save_btn = ttk.Button(frame, text="保存", width=12,
                              command=self._ok)
        save_btn.pack(side="left", padx=6)
        def _reset():
            self.panel.reset()
            self._uv_hint.configure(
                text="已恢復默認值，按「保存」生效。")
        reset_btn = ttk.Button(frame, text="恢復默認", width=12,
                               command=_reset)
        reset_btn.pack(side="left", padx=6)
        exit_btn = ttk.Button(frame, text="退出", width=12,
                              command=self.destroy)
        exit_btn.pack(side="left", padx=6)
        self._uv_hint = ttk.Label(
            self, font=FONT_SMALL, foreground="#666666",
            text="如果腳本裡更新了設置界面但這裡沒有刷新，"
                 "請重啟按鍵精靈就可以刷新。")
        self._uv_hint.pack(anchor="w", padx=12, pady=(0, 10))
        center_window(self, parent)
        if _dialog_keys is not None:
            # DIALOG 266 底列序 保存/恢復默認/退出；Esc=退出、Enter=保存
            _dialog_keys(self, [save_btn, reset_btn, exit_btn],
                         focus=save_btn, on_escape=self.destroy,
                         on_return=self._ok)
        try:
            self.grab_set()
        except tk.TclError:
            pass

    def _ok(self):
        self.result = self.panel.get_values()
        self.destroy()


def ask_uservars(parent, uservars, values=None, title="自定義界面"):
    parent = _live_parent(parent)
    dlg = UserVarDialog(parent, uservars, values, title)
    dlg.wait_window(dlg)
    return dlg.result


# ---------------------------------------------------------------- 抓點抓色（抓抓）
def _bgr_to_rgb(bgr):
    # 清單15C：非法/短顏色原 ValueError 或錯位解析（"FF" 變紅）；
    # 只接受 6 位十六進位（可帶 #），其餘退黑
    text = str(bgr or "").strip().lstrip("#").upper()
    if len(text) != 6 or any(c not in "0123456789ABCDEF" for c in text):
        return (0, 0, 0)
    return int(text[4:6], 16), int(text[2:4], 16), int(text[0:2], 16)


def _rgb_to_hls240(r, g, b):
    """Windows HLS 0~240 刻度（清單16：原版截圖灰 FCFCFC 顯示
    H:160 S:0 L:237，無彩色 hue=160 為 Windows ColorRGBToHLS 慣例，
    colorsys 灰色 hue=0 與原版不符）。回傳 (H,S,L) 整數。"""
    import colorsys
    h, l, sat = colorsys.rgb_to_hls(r / 255.0, g / 255.0, b / 255.0)
    if r == g == b:
        return 160, 0, int(l * 240 + 0.5)
    return (int(h * 240 + 0.5) % 240, int(sat * 240 + 0.5),
            int(l * 240 + 0.5))


def _rgb_to_bgr(r, g, b):
    return "%02X%02X%02X" % (max(0, min(255, _safe_int(b))),
                             max(0, min(255, _safe_int(g))),
                             max(0, min(255, _safe_int(r))))


def _parse_bmp_simple(data):
    """簡易 BMP 解析（8/24/32bpp、未壓縮）→ (寬, 高, BGR bytes 由上而下)。"""
    import struct
    if len(data) < 54 or data[:2] != b"BM":
        raise ValueError("不是 BMP 圖片")
    offset = struct.unpack_from("<I", data, 10)[0]
    header = struct.unpack_from("<I", data, 14)[0]
    width = struct.unpack_from("<i", data, 18)[0]
    height = struct.unpack_from("<i", data, 22)[0]
    bpp = struct.unpack_from("<H", data, 28)[0]
    compression = struct.unpack_from("<I", data, 30)[0]
    if compression != 0 or bpp not in (8, 24, 32) or width <= 0 or height == 0:
        raise ValueError("不支援的 BMP 格式（bpp=%s 壓縮=%s）" % (bpp, compression))
    top_down = height < 0
    height = abs(height)
    palette = []
    if bpp == 8:
        colors = struct.unpack_from("<I", data, 46)[0] or 256
        base = 14 + header
        for i in range(colors):
            j = base + i * 4
            palette.append(data[j:j + 3])  # B,G,R
    if width * height > 64 * 1024 * 1024:
        raise ValueError("BMP 圖片過大")
    row_bytes = ((width * bpp + 31) // 32) * 4
    if offset + row_bytes * height > len(data):
        raise ValueError("BMP 資料截斷")  # 原 IndexError 洩漏
    out = bytearray(width * height * 3)
    for row in range(height):
        src_row = row if top_down else height - 1 - row
        base = offset + src_row * row_bytes
        for col in range(width):
            dst = (row * width + col) * 3
            if bpp == 8:
                idx = data[base + col]
                out[dst:dst + 3] = palette[idx] if idx < len(palette) else b"\0\0\0"
            else:
                src = base + col * (bpp // 8)
                out[dst:dst + 3] = data[src:src + 3]
    return width, height, bytes(out)


class PickerWindow(tk.Toplevel):
    """按鍵抓抓輔助工具：放大鏡 / 顏色 / 圖像 / 找圖找色測試 / 句柄 / 滑鼠形狀。

    頁籤與欄位證據：picker DIALOG 285 放大鏡、293 顏色、376 找圖找色
    測試、289 圖像、292 句柄、290 滑鼠形狀、377 設置、296 置頂/偏移抓點；
    MENU 378 設置/幫助/關於。
    建構：PickerWindow(parent, backend, on_insert=None, on_point=None)
    on_insert(code) 有給時「插入」按鈕把程式碼送回編輯器，否則複製到剪貼簿。
    on_point(index, x, y, bgr, points) 抓點熱鍵存點後即時回呼，
    編輯器據此回填座標/顏色欄位（原版流程：抓點存 qmacro.ini
    [Position]，編輯器基本命令下拉選 P1..P10 再按插入→）。
    """

    def __init__(self, parent, backend, on_insert=None, on_point=None):
        parent = _live_parent(parent)
        super().__init__(parent)
        self._orig_main_topmost = None  # 清單15C：關閉還原原置頂狀態
        self.title("按鍵抓抓輔助工具2.41.11036")
        # 原版截圖：藍色外框、左淺藍欄、右白色內容
        self.configure(bg="#4a90c2")
        _set_win_icon(self, "picker_app")
        self.backend = backend
        self.on_insert = on_insert
        self.on_point = on_point
        self.following = True
        self._x = self._y = 0
        self._bgr = "000000"
        self._zoom = 9  # 清單16 反編譯：擷取19x19像素，截圖每格約9px
        self._saved_points = []      # list[dict(x,y,bgr)]
        self._test_running = False
        self._overlay = None
        self._handle_hwnd = 0
        self._mag_win = None       # 放大鏡獨立懸浮視窗（影片3）
        self._test_win = None      # 找圖找色測試獨立視窗（影片3）
        self._img_subpage = "圖像截取"
        self.picker_settings = self._load_picker_settings()
        # qmacro.ini [Position] 儲存點（清單18 唯一設定檔）
        self._saved_points = self._read_saved_points(
            self._qmacro_config_path())
        # chang 截圖量測：原版抓抓視窗 810x633（picker_color_chang.png）
        self.geometry("796x590")  # Step14I 原圖810x633含標題/邊框,client約796x590
        self.minsize(760, 560)

        body = tk.Frame(self, bg="#f3f3f3")
        body.pack(fill="both", expand=True, padx=3, pady=3)
        # 左欄：放大鏡/找圖找色按鈕＋顏色/圖像/鼠標/句柄圖磚＋按鍵精靈字樣
        rail = tk.Frame(body, bg="#92bfd0", width=102)  # Step14I 量測左欄102px,漸層中段#92bfd0
        rail.pack(side="left", fill="y")
        rail.pack_propagate(False)
        self._picker_top_btns = {}
        for tab_index, text in ((0, "放大鏡"), (3, "找圖找色")):
            btn = tk.Button(rail, text=text, font=FONT_BOLD, relief="raised",
                            bd=1, cursor="hand2", bg="#e8e0c8",
                            activebackground="#f7d774",
                            command=lambda i=tab_index: self._select_picker_page(i))
            btn.pack(fill="x", padx=8, pady=(8 if tab_index == 0 else 4, 0))
            self._picker_top_btns[tab_index] = btn
        self._picker_tiles = []   # (key, tab_index, label, frame)
        for key, tab_index, text in (("picker_color", 1, "顏色"),
                                     ("picker_image", 2, "圖像"),
                                     ("picker_mouse", 5, "鼠標"),
                                     ("picker_handle", 4, "句柄")):
            frame = tk.Frame(rail, bg="#92bfd0", cursor="hand2")
            frame.pack(fill="x", pady=(10, 0))
            img = _icon(key, master=self)
            tile = tk.Label(frame, image=img,
                            text="" if img is not None else text,
                            font=FONT_BOLD, bg="#92bfd0", cursor="hand2")
            tile.pack(pady=4)
            for w in (frame, tile):
                w.bind("<Button-1>",
                       lambda _e, i=tab_index: self._select_picker_page(i))
            self._picker_tiles.append((key, tab_index, tile, frame))
        logo = _icon("logo_text", master=self, subsample=2)
        if logo is not None:
            tk.Label(rail, image=logo, bg="#92bfd0").pack(side="bottom", pady=10)
        else:
            tk.Label(rail, text="按鍵精靈", font=FONT_BOLD, fg="#1a6fb5",
                     bg="#92bfd0").pack(side="bottom", pady=10)

        right = tk.Frame(body, bg="#f3f3f3")
        right.pack(side="left", fill="both", expand=True)
        # 原版截圖：頂部灰色標題列只顯示目前頁籤（如「顏色獲取」），
        # 其餘頁面靠左欄圖磚切換，不露出六個頁籤。
        header = tk.Frame(right, bg="#cccccc", height=34)  # Step14I 量測#cccccc/34px
        header.pack(fill="x")
        header.pack_propagate(False)
        self._page_title = tk.Label(header, text="顏色獲取", font=FONT,
                                    bg="white", relief="raised", bd=1,
                                    padx=18, pady=4)
        self._page_title.pack(side="left", padx=(6, 0), pady=(5, 0))
        self._picker_header = header
        # 影片3圖像頁：標題列改「圖像截取／影像處理」子分頁
        self._img_sub_btns = {}
        for _name in ("圖像截取", "影像處理"):
            _b = tk.Button(header, text=_name, font=FONT, relief="raised",
                           bd=1, padx=18, pady=3, bg="#d4d0c8",
                           cursor="hand2",
                           command=lambda n=_name: self._img_set_subpage(n))
            self._img_sub_btns[_name] = _b
        style = ttk.Style(self)
        style.layout("Picker.TNotebook.Tab", [])   # 隱藏頁籤列
        bottom = tk.Frame(right, bg="#f3f3f3")
        bottom.pack(side="bottom", fill="x", padx=8, pady=(1, 4))
        self.notebook = ttk.Notebook(right, style="Picker.TNotebook")
        self.notebook.pack(fill="both", expand=True, padx=(4, 6), pady=(4, 0))
        self._build_magnifier_placeholder()
        self._build_color_tab()
        self._build_image_tab()
        self._build_test_placeholder()
        self._build_handle_tab()
        self._build_mouse_shape_tab()
        self._build_magnifier_window()   # 與主窗並存的懸浮小視窗
        self._build_test_window()        # 先建好隱藏，點「找圖找色」開啟
        self.notebook.bind("<<NotebookTabChanged>>",
                           lambda _e: self._sync_picker_tiles())
        # 底部：狀態＋設置/幫助/關於/置頂（MENU 378、DIALOG 296）
        # （bottom 已於 notebook 之前 pack 在底部，避免被內容擠出視窗）
        # DIALOG 375/406 底部狀態原文格式：坐標：0，0  顏色：000000  大小：0，0
        self.status = ttk.Label(
            bottom, font=("微軟正黑體", 8), foreground="#555555", wraplength=275, width=38,
            justify="left",
            text="坐標：0，0      顏色：000000       大小：0，0")
        self.status.pack(side="left", fill="x", expand=True)  # Step15B
        bottom.bind("<Configure>", lambda e: self.status.configure(
            wraplength=max(120, e.width - 440)), add="+")
        # DIALOG 296「視窗永遠在最上面」=抓抓主窗；DIALOG 377
        # 「放大鏡視窗置前」為獨立設定，舊版 OR 合併且互相覆寫
        self.topmost_var = tk.BooleanVar(
            value=bool(self.picker_settings.get("picker_topmost")))
        tk.Checkbutton(bottom, text="視窗永遠在最上面",
                       variable=self.topmost_var,
                       command=self._apply_topmost, font=FONT_SMALL,
                       bg="white", activebackground="white").pack(side="right")
        # DIALOG 296：顯示放大鏡(290,13)、抓抓使用幫助(368,6)；MENU 378 設置/幫助/關於
        self._show_mag_var = tk.BooleanVar(value=False)
        tk.Checkbutton(
            bottom, text="顯示放大鏡", variable=self._show_mag_var,
            font=FONT_SMALL, bg="white", activebackground="white",
            command=lambda: self.show_magnifier(
                bool(self._show_mag_var.get()))).pack(side="right", padx=2)
        for text, func in (("關於", self._picker_about),
                           ("抓抓使用幫助", self._picker_help),
                           ("設置", self.open_picker_settings)):
            tk.Button(bottom, text=text, command=func, font=FONT_SMALL,
                      relief="flat", bd=0, bg="white", cursor="hand2",
                      activebackground="#d6e9f5").pack(side="right", padx=2)
        # MENU 378 POPUP：設置/分隔線/幫助/關於（標題列與左欄右鍵）
        def _picker_menu(event):
            menu = tk.Menu(self, tearoff=0, font=FONT)
            menu.add_command(label="設置", command=self.open_picker_settings)
            menu.add_separator()
            menu.add_command(label="幫助", command=self._picker_help)
            menu.add_command(label="關於", command=self._picker_about)
            menu.tk_popup(event.x_root, event.y_root)
        for _w in (header, rail):
            _w.bind("<Button-3>", _picker_menu)
        self._apply_topmost(save=False)
        if backend is None:
            self.status.configure(text="無法抓點抓色。")
        # Ctrl+Alt+1~9 儲存點（視窗存活期間全域綁定，關閉時解除）
        for i in range(1, 10):
            self.bind_all("<Control-Alt-KeyPress-%d>" % i,
                          lambda _e, n=i: self._save_point(n))
        self.bind_all("<Control-Alt-KeyPress-0>",
                      lambda _e: self._save_point(10))
        # 清單16 反編譯：原版主窗 RegisterHotKey id0-9（Ctrl+Alt+0..9
        # 抓第10/1..9列）＋Alt+方向微調；tk bind_all 只在聚焦時有效，
        # 補全域 listener（Windows RegisterHotKey，Linux no-op）。
        import queue as _queue
        self._point_hotkey_queue = _queue.Queue()
        self._point_listener = HotkeyModeListener(
            self._point_hotkey_queue.put, mode=1)
        for _i in range(10):
            self._point_listener.register(_i, ord("0") + _i, 3)
        for _i, _vk in enumerate((0x25, 0x26, 0x27, 0x28)):
            self._point_listener.register(11 + _i, _vk, 1)
        self._point_listener.start()
        self._bind_picker_hotkeys()
        # DIALOG 289 抓圖說明：PrintScreen 截屏（抓抓聚焦時）
        self.bind("<Print>", lambda _e: self._img_screenshot())
        self._apply_main_topmost()
        self.protocol("WM_DELETE_WINDOW", self._close)
        self.notebook.select(1)   # 原版開啟停在顏色獲取頁
        center_window(self, parent)
        # 影片3：放大鏡開啟即與抓抓主窗並存（左側懸浮），主窗停在顏色頁
        self.show_magnifier(True)
        self._sync_picker_tiles()
        self.after(100, self._update)

    def _select_picker_page(self, tab_index):
        # 影片3：放大鏡／找圖找色是獨立視窗，不切換主窗頁面
        if tab_index == 0:
            self.show_magnifier(True)
            return
        if tab_index == 3:
            self.show_test_window(True)
            return
        self.notebook.select(tab_index)
        self._sync_picker_tiles()

    def show_magnifier(self, show=True):
        win = getattr(self, "_mag_win", None)
        if win is None or not win.winfo_exists():
            return
        if show:
            self.update_idletasks()
            if win.state() == "withdrawn":
                # Step15B 左側放不下時改放主窗右側;兩側都放不下時
                # 挪主窗讓位（1280螢幕主窗796+放大鏡345放得下），
                # 不重疊主窗左欄。
                _mw = 345
                _sw = self.winfo_screenwidth()
                x = self.winfo_rootx() - _mw
                if x < 0:
                    x = self.winfo_rootx() + self.winfo_width() + 4
                if x + _mw > _sw:
                    if _mw + self.winfo_width() <= _sw:
                        self.geometry("+%d+%d" % (
                            _mw, max(0, self.winfo_rooty())))
                        self.update_idletasks()
                        x = 0
                    else:
                        x = max(0, _sw - _mw)
                y = max(0, min(self.winfo_rooty(),
                               self.winfo_screenheight() - 620))
                win.geometry("+%d+%d" % (x, y))
            win.deiconify()
            win.lift()
            try:
                win.attributes("-topmost", bool(self.picker_settings.get("picker_magnifier_topmost")))  # DIALOG 377 獨立設定
            except tk.TclError:
                pass
        else:
            win.withdraw()
        if hasattr(self, "_show_mag_var"):
            self._show_mag_var.set(bool(show))
        self._sync_picker_tiles()

    def show_test_window(self, show=True):
        win = getattr(self, "_test_win", None)
        if win is None or not win.winfo_exists():
            return
        if show:
            self.update_idletasks()
            if win.state() == "withdrawn":
                # Step15B 舊版壓主窗右緣60px;改右側並收斂螢幕內
                x = self.winfo_rootx() + self.winfo_width() + 4
                if x + 366 > self.winfo_screenwidth():
                    x = max(0, self.winfo_screenwidth() - 366)
                y = max(0, min(self.winfo_rooty(),
                               self.winfo_screenheight() - 560))
                win.geometry("+%d+%d" % (x, y))
            win.deiconify()
            win.lift()
            try:
                win.attributes("-topmost", True)
            except tk.TclError:
                pass
        else:
            self._test_running = False
            win.withdraw()
        self._sync_picker_tiles()

    def _build_magnifier_placeholder(self):
        tab = tk.Frame(self.notebook, bg="white")
        self.notebook.add(tab, text="放大鏡")
        tk.Label(tab, text="放大鏡為獨立懸浮視窗，與抓抓主窗並存。",
                 font=FONT, bg="white").pack(pady=24)
        ttk.Button(tab, text="顯示放大鏡",
                   command=lambda: self.show_magnifier(True)).pack()

    def _build_test_placeholder(self):
        tab = tk.Frame(self.notebook, bg="white")
        self.notebook.add(tab, text="找圖找色測試")
        tk.Label(tab, text="找圖找色測試為獨立視窗。",
                 font=FONT, bg="white").pack(pady=24)
        ttk.Button(tab, text="開啟找圖找色測試",
                   command=lambda: self.show_test_window(True)).pack()

    # STRING 62110/62129/62140/62138/62139 + DIALOG 376 找圖找色測試
    _PAGE_TITLES = ("放大鏡", "顏色獲取", "圖像截取", "找圖找色測試",
                    "句柄獲取", "滑鼠獲取")

    def _sync_picker_tiles(self):
        try:
            current = self.notebook.index(self.notebook.select())
        except Exception:
            current = 1
        if hasattr(self, "_page_title") and 0 <= current < len(self._PAGE_TITLES):
            self._page_title.configure(text=self._PAGE_TITLES[current])
        _mag_on = (getattr(self, "_mag_win", None) is not None
                   and self._mag_win.winfo_exists()
                   and self._mag_win.state() != "withdrawn")
        _test_on = (getattr(self, "_test_win", None) is not None
                    and self._test_win.winfo_exists()
                    and self._test_win.state() != "withdrawn")
        if hasattr(self, "_show_mag_var"):
            self._show_mag_var.set(bool(_mag_on))
        # 圖像頁：標題列顯示圖像截取／影像處理子分頁，其餘頁顯示頁名
        if hasattr(self, "_img_sub_btns"):
            if current == 2:
                self._page_title.pack_forget()
                for _name, _b in self._img_sub_btns.items():
                    _b.pack(side="left", padx=(6, 0), pady=(5, 0))
                    _b.configure(bg="white" if _name == self._img_subpage
                                 else "#d4d0c8")
            else:
                for _b in self._img_sub_btns.values():
                    _b.pack_forget()
                if not self._page_title.winfo_ismapped():
                    self._page_title.pack(side="left", padx=(6, 0),
                                          pady=(5, 0))
        # 放大鏡/找圖找色：獨立視窗開啟時黃底（照原版截圖）
        for tab_index, btn in getattr(self, "_picker_top_btns", {}).items():
            _on = _mag_on if tab_index == 0 else _test_on
            btn.configure(bg="#f7d774" if _on else "#e8e0c8")
        # 圖磚：選中白底＋_sel 圖，其餘淺藍底
        for key, tab_index, tile, frame in getattr(self, "_picker_tiles", []):
            selected = tab_index == current
            bg = "white" if selected else "#92bfd0"
            frame.configure(bg=bg)
            img = _icon(key + "_sel" if selected else key, master=self)
            if img is not None:
                tile.configure(image=img, bg=bg)
            else:
                tile.configure(bg=bg)

    def _close(self):
        self._test_running = False
        # 還原主界面置頂（開啟抓抓時依 DIALOG 377 設定覆寫父視窗
        # topmost，關閉後舊版不還原，主視窗被永久置頂/取消置頂）
        try:
            if self.master is not None:
                # 原無條件設 False：主窗原本置頂也會被取消
                self.master.attributes(
                    "-topmost",
                    bool(getattr(self, "_orig_main_topmost", False)))
        except tk.TclError:
            pass
        for _win in (getattr(self, "_mag_win", None),
                     getattr(self, "_test_win", None)):
            try:
                if _win is not None and _win.winfo_exists():
                    _win.destroy()
            except tk.TclError:
                pass
        _listener = getattr(self, "_point_listener", None)
        if _listener is not None:
            try:
                _listener.unregister_all(); _listener.stop()
            except Exception:
                pass
        for i in list(range(1, 10)) + [0]:
            try:
                self.unbind_all("<Control-Alt-KeyPress-%d>" % i)
            except tk.TclError:
                pass
        self.destroy()

    # ---------------------------------------------------------- 抓抓設置
    # 證據：picker DIALOG 377 設置（熱鍵設置/其他設置）、296 置頂/偏移。
    _PICKER_DEFAULTS = {
        "picker_topmost": 0, "picker_offset_enabled": 0, "picker_offset": 0,
        "picker_enhance_color": 0, "picker_show_tip": 1,
        "picker_main_topmost": 0, "picker_magnifier_topmost": 0,
        "picker_capture_cursor": 0, "picker_capture_sound": 0,
        # 熱鍵預設證據：句柄 F8（DIALOG 292）、抓多點 Ctrl+1（DIALOG 289）
        "picker_hotkey_point_vk": 0, "picker_hotkey_point_mod": 0,
        "picker_hotkey_multi_vk": 49, "picker_hotkey_multi_mod": 2,
        "picker_hotkey_handle_vk": 119, "picker_hotkey_handle_mod": 0,
        "picker_hotkey_nudge_vk": 0, "picker_hotkey_nudge_mod": 0,
    }

    def _picker_config_path(self):
        return self._qmacro_config_path()

    def _qmacro_config_path(self):
        # 清單18：唯一設定檔 qmacro.ini，exe 旁（非 _MEIPASS）
        if getattr(sys, "frozen", False):
            base = os.path.dirname(os.path.abspath(sys.executable))
        else:
            base = os.path.dirname(os.path.abspath(__file__))
        return os.path.join(base, "qmacro.ini")

    def _load_picker_settings(self):
        settings = dict(self._PICKER_DEFAULTS)
        try:
            from qm_script import (load_qmacro_ini,
                                   migrate_legacy_qmacro_py,
                                   QMACRO_CUSTOM_PICKER_SECTION)
            migrate_legacy_qmacro_py(self._qmacro_config_path())
            data = load_qmacro_ini(self._qmacro_config_path())
            items = {}
            for sec, sec_items in data.items():
                if sec.lower() == QMACRO_CUSTOM_PICKER_SECTION.lower():
                    items = {k.lower(): v for k, v in sec_items.items()}
            for key in settings:
                if key.lower() in items:
                    try:
                        settings[key] = int(float(items[key.lower()]))
                    except (TypeError, ValueError, OverflowError):
                        pass
        except Exception:
            pass
        return settings

    @staticmethod
    def _read_saved_points(path):
        """讀 qmacro.ini [Position] 儲存點（Position{i}X/Y、Color{i} 十進位）。

        證據：原版 qmacro.ini Position0X=358/Position0Y=230/
        Color0=15921906（=F2F2F2），與放大鏡截圖第 1 點 358,230 F2F2F2 一致。
        Step14K：走 qm_script CP950 解析（原版檔非 UTF-8）。
        """
        points = []
        try:
            from qm_script import load_qmacro_ini, qmacro_get
            data = load_qmacro_ini(path)
        except Exception:
            data = {}
        for i in range(10):
            keys = ("Position%dX" % i, "Position%dY" % i, "Color%d" % i)
            vals = [qmacro_get(data, "Position", k, None) for k in keys] \
                if data else [None] * 3
            if any(v is None for v in vals):
                points.append(None)
                continue
            try:
                x, y = int(vals[0]), int(vals[1])
                raw = str(vals[2]).strip()
                color = int(raw, 16) if re.search(r"[A-Fa-f]", raw) \
                    else int(raw)
            except ValueError:
                points.append(None)
                continue
            points.append({"x": x, "y": y,
                           "bgr": "%06X" % (color & 0xFFFFFF)})
        while points and points[-1] is None:
            points.pop()
        return points

    @staticmethod
    def _write_saved_points(path, points):
        """寫回 [Position]（保留檔案其他原版區段，CP950 存檔）。"""
        try:
            from qm_script import load_qmacro_ini, save_qmacro_ini
            data = load_qmacro_ini(path)
            if not any(points):
                data.pop("Position", None)  # 清單16：原版清空刪整個section
                save_qmacro_ini(path, data)
                return
            section = data.setdefault("Position", {})
            for i in range(10):
                for key in ("Position%dX" % i, "Position%dY" % i,
                            "Color%d" % i):
                    section.pop(key, None)
                point = points[i] if i < len(points) else None
                if point is not None:
                    section["Position%dX" % i] = str(int(point["x"]))
                    section["Position%dY" % i] = str(int(point["y"]))
                    section["Color%d" % i] = str(
                        int(str(point["bgr"]), 16))
            save_qmacro_ini(path, data)
        except Exception:
            pass

    def _save_saved_points(self):
        self._write_saved_points(self._qmacro_config_path(),
                                 self._saved_points)

    def _save_picker_settings(self):
        # 清單18：抓抓自創設定存 qmacro.ini [QM9PythonPicker]，
        # 全預設修剪後不產生檔案。
        try:
            from qm_script import (load_qmacro_ini, save_qmacro_ini,
                                   QMACRO_CUSTOM_PICKER_SECTION)
            path = self._qmacro_config_path()
            data = load_qmacro_ini(path)
            for sec in list(data):
                if sec.lower() in ("picker",
                                   QMACRO_CUSTOM_PICKER_SECTION.lower()):
                    del data[sec]
            section = {}
            for key, value in self.picker_settings.items():
                try:
                    section[key] = str(int(value))
                except (TypeError, ValueError):
                    continue
            if section:
                data[QMACRO_CUSTOM_PICKER_SECTION] = section
            save_qmacro_ini(path, data)
        except Exception:
            pass

    def _apply_topmost(self, save=True):
        # DIALOG 296「視窗永遠在最上面」
        try:
            self.attributes("-topmost", bool(self.topmost_var.get()))
        except tk.TclError:
            pass
        self.picker_settings["picker_topmost"] = \
            1 if self.topmost_var.get() else 0
        if save:  # 開啟抓抓不寫 ini，只有使用者改設定才保存
            self._save_picker_settings()

    def _picker_help(self):
        # DIALOG 296「抓抓使用幫助」
        # 說明文字逐句照 picker DIALOG 285/293/289/292/290 原文
        return show_text_dialog(
            self, "抓抓使用幫助",
            "放大鏡\n"
            "把滑鼠移到目標點上，按下抓點熱鍵，可以獲得這一點的坐標或者顏色\n\n"
            "顏色獲取\n"
            "輸入X坐標和Y坐標來獲取顏色值\n"
            "輸入16進制或者10進制顏色值時，他們之間進制會自動互轉\n"
            "功能描述：獲取螢幕上某個點的顏色資訊\n\n"
            "圖像截取\n"
            "抓圖說明：您可以按鍵盤右上方“PrintScreen”鍵或選擇載入點陣圖像，\n"
            "下圖中按一下左鍵，可得到單點坐標，按下左鍵拖動可得到區域坐標。\n\n"
            "句柄獲取\n"
            "<-- 拖動至視窗以獲取句柄（熱鍵F8）\n"
            "用於對當前獲取到的句柄進行簡單的測試\n\n"
            "滑鼠獲取\n"
            "若無法識別滑鼠特徵碼，可更換成“方式一”\n"
            "用[基本命令]-->[滑鼠命令]裡的“GetCursorShape”命令"
            "可以在腳本運行時獲取當前滑鼠形狀特徵碼進行比較。")

    def _picker_about(self):
        # picker DIALOG 100 關於 Picker
        win = tk.Toplevel(self)
        win.title("關於 Picker")
        win.configure(bg=COLOR_BG)
        win.transient(self)
        win.resizable(False, False)
        win.geometry("370x210")   # picker DIALOG 100 195x106 DLU 換算（Linux 字體較寬）
        _set_win_icon(win, "picker_app")
        # DIALOG 100 順序：版本(81,38)/版權(4,55)/按鍵精靈網站(4,66)/兄弟軟體官網(4,77)
        tk.Label(win, text="版本：2.41.11036",  # 截圖標題/STRING 62119
                 font=FONT, bg=COLOR_BG).pack(anchor="w", padx=16, pady=(14, 4))
        tk.Label(win, text="版權所有  (C) 2001-2011  兄弟軟體  保留所有權利",
                 font=FONT, bg=COLOR_BG).pack(anchor="w", padx=16, pady=3)
        tk.Label(win, text="按鍵精靈網站：www.anjian.com", font=FONT,
                 bg=COLOR_BG).pack(anchor="w", padx=16, pady=3)
        tk.Label(win, text="兄弟軟體官網：www.vrbrothers.com", font=FONT,
                 bg=COLOR_BG).pack(anchor="w", padx=16, pady=3)
        # picker STRING 62104 副標題原文
        tk.Label(win, text="抓點/抓滑鼠/抓圖輔助工具", font=FONT_SMALL,
                 fg="#666666", bg=COLOR_BG).pack(
                     anchor="w", padx=16, pady=3)
        ok_btn = ttk.Button(win, text="確定", width=12,
                            command=win.destroy)
        ok_btn.pack(anchor="e", padx=16, pady=12)
        center_window(win, self)
        if _dialog_keys is not None:
            _dialog_keys(win, [ok_btn], focus=ok_btn,
                         on_escape=win.destroy, on_return=win.destroy)
        return win

    def open_picker_settings(self):
        """設置（picker DIALOG 377）：熱鍵設置/其他設置，確定/取消/預設值。"""
        win = tk.Toplevel(self)
        win.title("設置")
        win.configure(bg=COLOR_BG)
        win.transient(self)
        win.resizable(False, False)
        win.geometry("612x380")   # DIALOG 377 324x170 DLU 換算約 612x380px
        _set_win_icon(win, "picker_app")
        s = self.picker_settings
        body = ttk.Frame(win)
        body.pack(fill="both", expand=True, padx=10, pady=10)
        hot = ttk.LabelFrame(body, text="熱鍵設置")
        hot.pack(side="left", fill="both", expand=True, padx=(0, 8))
        captures = {}
        for row, (group, label, key) in enumerate((
                ("抓色", "抓點抓色熱鍵功能", "picker_hotkey_point"),
                ("圖像", "多點抓色熱鍵設置", "picker_hotkey_multi"),
                ("句柄", "獲取句柄熱鍵設定", "picker_hotkey_handle"),
                ("滑鼠", "微調光標位置功能", "picker_hotkey_nudge"))):
            ttk.Label(hot, text=group, font=FONT_BOLD).grid(
                row=row * 2, column=0, sticky="w", padx=8, pady=(8, 0))
            ttk.Label(hot, text=label, font=FONT).grid(
                row=row * 2 + 1, column=1, sticky="w", padx=4, pady=2)
            if row == 0:
                ttk.Label(hot, text="熱鍵設定", font=FONT).grid(
                    row=row * 2 + 1, column=2, sticky="w", padx=4, pady=2)
            cap = HotkeyCapture(hot, int(s.get(key + "_vk", 0)),
                                int(s.get(key + "_mod", 0)))
            cap.grid(row=row * 2 + 1, column=3, sticky="w", padx=4, pady=2)
            captures[key] = cap
        other = ttk.LabelFrame(body, text="其他設置")
        other.pack(side="left", fill="both", expand=True)
        checks = {}
        check_widgets = []
        for row, (group, label, key) in enumerate((
                ("腳本", "生成腳本提示框", "picker_show_tip"),
                ("窗體", "主界面視窗置頂", "picker_main_topmost"),
                ("窗體", "放大鏡視窗置前", "picker_magnifier_topmost"),
                ("截圖", "捕捉滑鼠光標", "picker_capture_cursor"),
                ("截圖", "截圖聲音", "picker_capture_sound"))):
            if row == 0 or label.startswith(("主界面", "捕捉")):
                ttk.Label(other, text=group, font=FONT_BOLD).pack(
                    anchor="w", padx=8, pady=(8, 0))
            var = tk.BooleanVar(value=bool(s.get(key)))
            check = ttk.Checkbutton(other, text=label, variable=var)
            check.pack(anchor="w", padx=16, pady=2)
            checks[key] = var
            check_widgets.append(check)
        ttk.Label(other, text="（熱鍵於抓抓視窗聚焦時生效；捕捉光標/"
                              "截圖聲音於圖像頁截屏時生效。）",
                  font=FONT_SMALL, foreground="#666666",
                  wraplength=220, justify="left").pack(
                      anchor="w", padx=8, pady=8)

        def apply_settings():
            # picker STRING 62153：熱鍵重複時提示且不關閉對話框
            seen = {}
            for key, cap in captures.items():
                vk, mod = cap.get()
                if vk and (vk, mod) in seen:
                    messagebox.showwarning(
                        "設置", "此熱鍵已被設置，請換其他熱鍵設置。",
                        parent=win)
                    return
                seen[(vk, mod)] = key
            for key, cap in captures.items():
                vk, mod = cap.get()
                s[key + "_vk"], s[key + "_mod"] = vk, mod
            for key, var in checks.items():
                s[key] = 1 if var.get() else 0
            self.topmost_var.set(bool(s.get("picker_topmost")))
            self._apply_topmost()
            if self._mag_win is not None and self._mag_win.winfo_exists():
                try:
                    self._mag_win.attributes("-topmost", bool(s.get("picker_magnifier_topmost")))
                except tk.TclError:
                    pass
            self._apply_main_topmost()
            self._save_picker_settings()
            self._bind_picker_hotkeys()
            self.status.configure(text="您的設置已保存")  # STRING 62086
            win.destroy()

        def reset_defaults():
            for key, cap in captures.items():
                cap.set(self._PICKER_DEFAULTS[key + "_vk"],
                        self._PICKER_DEFAULTS[key + "_mod"])
            for key, var in checks.items():
                var.set(bool(self._PICKER_DEFAULTS[key]))

        bar = ttk.Frame(win)
        bar.pack(fill="x", padx=10, pady=(0, 10))
        # DIALOG 377 底列視覺序：預設值(137)/確定(199)/取消(261)
        cancel_btn = ttk.Button(bar, text="取消", width=12,
                                command=win.destroy)
        cancel_btn.pack(side="right", padx=4)
        ok_btn = ttk.Button(bar, text="確定", width=12,
                            command=apply_settings)
        ok_btn.pack(side="right", padx=4)
        default_btn = ttk.Button(bar, text="預設值", width=12,
                                 command=reset_defaults)
        default_btn.pack(side="right", padx=4)
        center_window(win, self)
        if _dialog_keys is not None:
            # tab 序照 DIALOG 377 模板：熱鍵擷取→其他勾選→預設值/確定/取消
            _caps = [cap.button for cap in captures.values()]
            _dialog_keys(
                win, _caps + check_widgets
                + [default_btn, ok_btn, cancel_btn],
                focus=_caps[0],
                on_escape=win.destroy, on_return=apply_settings)
        win.grab_set()
        return win

    def _hotkey_sequence(self, key):
        """設定熱鍵 -> tk bind 序列（抓抓聚焦時生效）。"""
        vk = int(self.picker_settings.get(key + "_vk", 0))
        mod = int(self.picker_settings.get(key + "_mod", 0))
        if not vk or is_mouse_hotkey(vk):
            return None
        name = vk_display(vk)
        if not name or name.startswith("鍵"):
            return None
        parts = []
        if mod & 2:
            parts.append("Control")
        if mod & 1:
            parts.append("Alt")
        if mod & 4:
            parts.append("Shift")
        parts.append(name)
        return "<%s>" % "-".join(parts)

    def _bind_picker_hotkeys(self):
        """DIALOG 377 熱鍵設置四項（抓抓聚焦時生效）：
        抓點抓色/多點抓色（預設 Ctrl+1，DIALOG 289）/獲取句柄（F8）/
        微調光標（切換後方向鍵移鼠 1px，STRING 62134 向左/上/右/下移動）。
        """
        for seq in getattr(self, "_picker_bound_seqs", []):
            try:
                self.unbind(seq)
            except tk.TclError:
                pass
        self._picker_bound_seqs = []
        bindings = (
            ("picker_hotkey_handle", lambda _e: self._refresh_handle()),
            ("picker_hotkey_point", lambda _e: self._save_point()),
            ("picker_hotkey_multi",
             lambda _e: self._img_add_current_point()),
            ("picker_hotkey_nudge", lambda _e: self._toggle_nudge()),
        )
        for key, func in bindings:
            seq = self._hotkey_sequence(key)
            if seq:
                try:
                    self.bind(seq, func)
                    self._picker_bound_seqs.append(seq)
                except tk.TclError:
                    pass

    def _toggle_nudge(self):
        self._nudge_mode = not getattr(self, "_nudge_mode", False)
        if self._nudge_mode:
            for keysym, dx, dy in (("Left", -1, 0), ("Up", 0, -1),
                                   ("Right", 1, 0), ("Down", 0, 1)):
                self.bind("<%s>" % keysym,
                          lambda _e, a=dx, b=dy: self._nudge(a, b))
            # picker STRING 62134 向左移動/向上移動/向右移動/向下移動
            self.status.configure(
                text="微調光標：方向鍵向左移動/向上移動/向右移動/"
                     "向下移動 1 像素，再按熱鍵結束。")
        else:
            for keysym in ("Left", "Up", "Right", "Down"):
                try:
                    self.unbind("<%s>" % keysym)
                except tk.TclError:
                    pass
            self.status.configure(text="微調光標結束。")

    def _nudge(self, dx, dy):
        if self.backend is not None:
            try:
                x, y = self.backend.get_cursor_pos()
                self.backend.mouse_move(x + dx, y + dy)
                self._x, self._y = x + dx, y + dy
            except Exception:
                pass
        return "break"

    def _apply_main_topmost(self):
        # DIALOG 377 主界面視窗置頂：套用到父視窗（主視窗）
        try:
            parent = self.master
            if parent is not None:
                if getattr(self, "_orig_main_topmost", None) is None:
                    try:
                        self._orig_main_topmost = bool(
                            parent.attributes("-topmost"))
                    except tk.TclError:
                        self._orig_main_topmost = False
                parent.attributes(
                    "-topmost",
                    bool(self.picker_settings.get("picker_main_topmost")))
        except tk.TclError:
            pass

    # ---------------------------------------------------------- 放大鏡獨立視窗
    def _build_magnifier_window(self):
        # 影片3 f003-f026：放大鏡是與抓抓主窗並存的懸浮小視窗，
        # 中心紅框跟隨滑鼠、右側坐標/顏色即時更新（_update/_refresh）。
        win = tk.Toplevel(self)
        self._mag_win = win
        win.title("放大鏡")
        win.configure(bg="#c0c0c0")  # 清單16：原版灰框，非藍邊框
        _set_win_icon(win, "picker_app")
        win.geometry("336x628")  # 清單16：原版截圖336x630含標題列
        win.minsize(336, 600)
        win.withdraw()  # Step15B 建構即隱藏,show_magnifier 才定位顯示(舊版與主窗重疊)
        try:  # 清單16：原版放大鏡預設不置前（PickerMonitorDlgTop=0）
            win.attributes("-topmost", bool(
                self.picker_settings.get("picker_magnifier_topmost")))
        except tk.TclError:
            pass
        for _seq in ("<Escape>", "<Return>"):
            win.bind(_seq, lambda _e: "break")  # 原版吞 Esc/Enter
        win.protocol("WM_DELETE_WINDOW",
                     lambda: self.show_magnifier(False))
        tab = tk.Frame(win, bg="#f3f3f3")
        tab.pack(fill="both", expand=True, padx=2, pady=2)
        top = tk.Frame(tab, bg="#f3f3f3")
        top.pack(fill="x", padx=6, pady=(4, 0))
        self.magnifier = tk.Canvas(top, width=19 * self._zoom,
                                   height=19 * self._zoom, bg="white",
                                   highlightthickness=1,
                                   highlightbackground="#666666")
        self.magnifier.pack(side="left")
        # 中心紅框（無後端時也顯示）
        c = 9 * self._zoom
        self.magnifier.create_rectangle(c, c, c + self._zoom, c + self._zoom,
                                        outline="red", width=1)
        info = tk.Frame(top, bg="#f3f3f3")
        self._mag_info = info
        self._mag_info_visible = True
        info.pack(side="left", fill="both", expand=True, padx=(8, 0))

        def ilabel(text, **kw):
            return tk.Label(info, text=text, font=FONT_SMALL, bg="#f3f3f3", **kw)

        ilabel("當前螢幕坐標").pack(anchor="w")
        self.mag_x = ilabel("  x:0"); self.mag_x.pack(anchor="w")
        self.mag_y = ilabel("  y:0"); self.mag_y.pack(anchor="w")
        self.mag_color = ilabel("  顏色:000000"); self.mag_color.pack(anchor="w")
        self.mag_rh = ilabel("  R:0  H:0"); self.mag_rh.pack(anchor="w")
        self.mag_gs = ilabel("  G:0  S:0"); self.mag_gs.pack(anchor="w")
        self.mag_bl = ilabel("  B:0  L:0"); self.mag_bl.pack(anchor="w")
        ilabel("定位起點坐標").pack(anchor="w", pady=(4, 1))
        for text, attr in (("x:", "entry_x"), ("y:", "entry_y")):
            row = tk.Frame(info, bg="#f3f3f3")
            row.pack(fill="x", pady=0)
            tk.Label(row, text=text, font=FONT_SMALL, bg="#f3f3f3",
                     width=2).pack(side="left")
            entry = tk.Entry(row, width=10, font=FONT_SMALL,
                             relief="sunken", bd=1,
                             validate="key",
                             validatecommand=(self.register(
                                 lambda v: v == "" or (v.isdigit()
                                                       and len(v) <= 4)),
                                 "%P"))  # 原版 ES_NUMBER+EM_LIMITTEXT 4
            entry.insert(0, "0")
            entry.pack(side="left")
            setattr(self, attr, entry)
        # 保留功能：放大倍率/跟隨/手動查詢/偏差（DIALOG 285/截圖無此列，
        # 預設隱藏，儲存點清單右鍵選單可顯示/隱藏）
        row = tk.Frame(info, bg="white")
        self._mag_extra_row = row
        self._mag_extra_visible = False
        row.pack(fill="x", pady=(6, 0))
        tk.Label(row, text="放大倍率：", font=FONT_SMALL, bg="white").pack(
            side="left")
        self.zoom_var = tk.StringVar(value=str(self._zoom))
        zoom_box = ttk.Combobox(row, textvariable=self.zoom_var, width=5,
                                state="readonly", font=FONT_SMALL,
                                values=("6", "10", "11", "14", "20"))
        zoom_box.pack(side="left")
        zoom_box.bind("<<ComboboxSelected>>", self._on_zoom)
        self.follow_btn = ttk.Button(row, text="暫停跟隨",
                                     command=self._toggle_follow)
        self.follow_btn.pack(side="left", padx=6)
        ttk.Button(row, text="查詢定位點",
                   command=self._manual_query).pack(side="left")
        tk.Label(row, text="偏差值：", font=FONT_SMALL, bg="white").pack(
            side="left", padx=(10, 0))
        self.deviation_var = tk.StringVar(value="0")
        ttk.Entry(row, textvariable=self.deviation_var, width=6,
                  font=FONT_SMALL).pack(side="left")
        self.deviation_label = tk.Label(
            row, text="（與選取的儲存點比對）", font=FONT_SMALL,
            bg="white", foreground="#666666")
        self.deviation_label.pack(side="left", padx=6)
        row.pack_forget()   # 原版放大鏡無放大倍率/跟隨/偏差列
        # 相容舊欄位（其他邏輯引用）
        self.pos_label = ilabel("")
        self.color_label = ilabel("")
        self.rgb_label = ilabel("")
        self.swatch = tk.Canvas(info, width=1, height=1, bg="black",
                                highlightthickness=0)

        # 增強取色/偏移抓點/偏移量=
        row = tk.Frame(tab, bg="#f3f3f3")
        self._mag_enhance_row = row
        row.pack(fill="x", padx=6, pady=(3, 0))
        self.enhance_var = tk.BooleanVar(
            value=bool(self.picker_settings.get("picker_enhance_color")))
        tk.Checkbutton(row, text="增強取色", variable=self.enhance_var,
                       font=FONT_SMALL, bg="#f3f3f3",
                       activebackground="#f3f3f3", padx=1, pady=0,
                       command=self._save_offset_settings).pack(side="left")
        self.offset_var = tk.BooleanVar(
            value=bool(self.picker_settings.get("picker_offset_enabled")))
        tk.Checkbutton(row, text="偏移抓點", variable=self.offset_var,
                       font=FONT_SMALL, bg="#f3f3f3",
                       activebackground="#f3f3f3", padx=1, pady=0,
                       command=self._save_offset_settings).pack(
                           side="left", padx=(10, 4))
        tk.Label(row, text="偏移量=", font=FONT_SMALL, bg="#f3f3f3").pack(side="left")
        self.offset_value = tk.StringVar(
            value=str(self.picker_settings.get("picker_offset", 0)))
        offset_entry = tk.Entry(row, textvariable=self.offset_value,
                                width=4, font=FONT_SMALL,
                                relief="sunken", bd=1)
        self._offset_entry = offset_entry
        offset_entry.pack(side="left")
        # DIALOG 285 偏移量初始停用，但原版截圖未勾偏移時仍可見
        # 黑字 0（執行期可能啟用），照截圖保持可用。
        offset_entry.bind("<FocusOut>",
                          lambda _e: self._save_offset_settings())

        # 清單16：原版 id1337 分隔收合鈕（細橫線＋箭頭）
        self._mag_collapsed = False
        self._mag_collapse_btn = tk.Label(
            tab, text="▲", font=("微軟正黑體", 7), bg="#f3f3f3", pady=0)
        self._mag_collapse_btn.pack(fill="x", padx=6)
        self._mag_collapse_btn.bind(
            "<Button-1>", lambda _e: self._toggle_mag_collapse())
        self._mag_lower = tk.Frame(tab, bg="#f3f3f3")
        self._mag_lower.pack(fill="x")
        # 按下抓點熱鍵時：下拉
        row = tk.Frame(self._mag_lower, bg="#f3f3f3")
        row.pack(fill="x", padx=6, pady=(3, 1))
        tk.Label(row, text="按下抓點熱鍵時：", font=FONT_SMALL,
                 bg="#f3f3f3").pack(
            side="left")
        self.hotkey_action = tk.StringVar(value="獲取顏色與坐標")
        # picker STRING 62016 順序：獲取顏色與坐標/只獲取顏色/只獲取坐標
        ttk.Combobox(row, textvariable=self.hotkey_action, width=17,
                     state="readonly", font=FONT_SMALL,
                     values=("獲取顏色與坐標", "只獲取顏色", "只獲取坐標")).pack(
                         side="left", fill="x", expand=True)

        # 坐標與顏色值/顏色/抓點熱鍵 列表10列
        # 清單16：原版截圖為普通文字列標題＋寬色票＋列高約26，
        # 非 Treeview 表頭/藍底選取；改自繪列（功能/選取狀態保留）。
        self._point_sel = None
        self._point_rows = []
        _points_frame = tk.Frame(self._mag_lower, bg="#f3f3f3")
        _points_frame.pack(fill="x", padx=6, pady=(2, 0))
        _header = tk.Frame(_points_frame, bg="#f3f3f3")
        _header.pack(fill="x")
        for text, width in (("坐標與顏色值", 128), ("顏色", 52),
                            ("抓點熱鍵", 92)):
            tk.Label(_header, text=text, font=FONT_SMALL, bg="#f3f3f3",
                     width=width // 8, anchor="w").pack(side="left")
        tk.Frame(_points_frame, bg="#b8b8b8", height=1).pack(
            fill="x", pady=(1, 2))
        for i in range(10):
            row = tk.Frame(_points_frame, bg="white", height=24,
                           highlightthickness=1,
                           highlightbackground="#d8d8d8")
            row.pack(fill="x", pady=1)
            row.pack_propagate(False)
            pos = tk.Label(row, text="0,0 FFFFFF", font=FONT_SMALL,
                           bg="white", anchor="w", width=16)
            pos.pack(side="left", padx=(4, 0), fill="y")
            swatch = tk.Canvas(row, width=36, height=17, bg="white",
                               highlightthickness=1,
                               highlightbackground="#888888")
            swatch.pack(side="left", padx=(2, 12), pady=3)
            hot = tk.Label(row, text="Ctrl+Alt+%d" % ((i + 1) % 10),
                           font=FONT_SMALL, bg="white", anchor="w")
            hot.pack(side="left", fill="y")
            self._point_rows.append((row, pos, swatch, hot))
            for widget in (row, pos, swatch, hot):
                widget.bind("<Button-1>",
                            lambda _e, n=i: self._select_point(n))
                widget.bind("<Double-Button-1>",
                            lambda _e, n=i: (self._select_point(n),
                                             self._point_double_click()))
        self.points_list = _points_frame  # 相容右鍵綁定/外部引用
        self._fill_points()

        # 清空＋綠字說明
        row = tk.Frame(self._mag_lower, bg="#f3f3f3")
        row.pack(fill="x", padx=6, pady=(3, 2))
        tk.Button(row, text="清空", font=FONT_SMALL, padx=6, pady=1,
                  relief="groove",
                  command=self._clear_points).pack(side="left", anchor="n")
        tk.Label(row, font=FONT_SMALL, bg="#f3f3f3", fg="#008000",
                 justify="left", wraplength=232,
                 text="把滑鼠移到目標點上，按下抓點熱鍵，"
                      "可以獲得這一點的坐標或者顏色").pack(
                          side="left", padx=6)
        # 清單16：原版底部只有清空＋綠字；插入MoveTo/回填改右鍵
        # 選單與雙擊列（功能保留，不佔版面）。
        # 原版放大鏡底部只有「清空」＋綠字說明（DIALOG 285）；保留功能
        # （加入/刪除/複製）改放儲存點清單右鍵選單，不佔版面高度。
        def points_menu(event):
            menu = tk.Menu(self, tearoff=0, font=FONT)
            for text, func in (("加入目前點", lambda: self._save_point()),
                               ("刪除", self._delete_point),
                               ("複製坐標", self._copy_pos),
                               ("複製顏色", self._copy_color),
                               ("複製 GetPixelColor", self._copy_getpixel),
                               ("複製 FindColor", self._copy_findcolor)):
                menu.add_command(label=text, command=func)
            if self.on_insert is not None:
                menu.add_command(label="插入 MoveTo 到編輯器",
                                 command=self._insert_moveto_point)
                menu.add_command(label="回填編輯器座標欄位",
                                 command=self._refill_selected_point)
                menu.add_command(label="插入 FindColor 到編輯器",
                                 command=self._insert_findcolor)
            menu.add_separator()
            # picker STRING 62098 精簡 / 62099 完整（與 62100/62101
            # 隱藏/顯示捕抓資訊同一切換，兩組標籤並列）
            menu.add_command(
                label="精簡（隱藏捕抓資訊）" if self._mag_info_visible
                else "完整（顯示捕抓資訊）",
                command=self._toggle_mag_info)
            menu.add_command(label="顯示/隱藏保留功能（放大倍率/跟隨/偏差）",
                             command=self._toggle_mag_extra)
            menu.tk_popup(event.x_root, event.y_root)
        self.points_list.bind("<Button-3>", points_menu)
        for _row_widgets in self._point_rows:
            for _widget in _row_widgets:
                _widget.bind("<Button-3>", points_menu)

    def _toggle_mag_collapse(self):
        self._mag_collapsed = not self._mag_collapsed
        if self._mag_collapsed:
            self._mag_lower.pack_forget()
            self._mag_collapse_btn.configure(text="▼")
            self._mag_win.geometry("336x300")
        else:
            self._mag_lower.pack(fill="x")
            self._mag_collapse_btn.configure(text="▲")
            self._mag_win.geometry("336x628")

    def _origin(self):
        def _val(attr):
            try:
                return int(getattr(self, attr).get() or 0)
            except (ValueError, tk.TclError, AttributeError):
                return 0
        return _val("entry_x"), _val("entry_y")

    def _toggle_mag_info(self):
        # picker STRING 62100/62101 隱藏/顯示捕抓資訊
        self._mag_info_visible = not self._mag_info_visible
        if self._mag_info_visible:
            self._mag_info.pack(side="left", fill="both", expand=True,
                                padx=(10, 0))
        else:
            self._mag_info.pack_forget()

    def _toggle_mag_extra(self):
        self._mag_extra_visible = not self._mag_extra_visible
        if self._mag_extra_visible:
            self._mag_extra_row.pack(fill="x", pady=(6, 0))
        else:
            self._mag_extra_row.pack_forget()

    def _on_zoom(self, _event=None):
        try:
            self._zoom = int(self.zoom_var.get())
        except ValueError:
            self._zoom = 9
        self.magnifier.configure(width=19 * self._zoom, height=19 * self._zoom)
        self._refresh()

    def _toggle_follow(self):
        self.following = not self.following
        self.follow_btn.configure(text="暫停跟隨" if self.following else "繼續跟隨")

    def _manual_query(self):
        try:
            self._x = int(self.entry_x.get())
            self._y = int(self.entry_y.get())
        except ValueError:
            messagebox.showwarning("抓點抓色", "請輸入整數坐標。", parent=self)
            return
        self.following = False
        self.follow_btn.configure(text="繼續跟隨")
        self._refresh()

    def _update(self):
        if not self.winfo_exists():
            return
        # 清單16：原版主窗 100ms timer；全域抓點熱鍵在此切回 UI 執行緒
        _q = getattr(self, "_point_hotkey_queue", None)
        if _q is not None:
            while True:
                try:
                    _hid = _q.get_nowait()
                except Exception:
                    break
                if 0 <= _hid <= 9:
                    self._save_point(10 if _hid == 0 else _hid)
                elif 11 <= _hid <= 14 and self.backend is not None:
                    _dx, _dy = ((-1, 0), (0, -1), (1, 0), (0, 1))[_hid - 11]
                    try:
                        _cx, _cy = self.backend.get_cursor_pos()
                        self.backend.mouse_move(_cx + _dx, _cy + _dy)
                    except Exception:
                        pass
        if self.following and self.backend is not None:
            try:
                self._x, self._y = self.backend.get_cursor_pos()
            except Exception:
                pass
            self._refresh()
        self.after(100, self._update)

    def _save_offset_settings(self):
        self.picker_settings["picker_enhance_color"] = \
            1 if self.enhance_var.get() else 0
        self.picker_settings["picker_offset_enabled"] = \
            1 if self.offset_var.get() else 0
        try:
            self.picker_settings["picker_offset"] = max(-4, min(3, int(
                self.offset_value.get() or 0)))  # 原版範圍推定 -4..3
            self.offset_value.set(str(self.picker_settings["picker_offset"]))
        except ValueError:
            # 舊版靜默變 0 並寫回設定，使用者不知道打錯
            self.offset_value.set(
                str(self.picker_settings.get("picker_offset", 0)))
            self.status.configure(text="偏移量請輸入整數，已還原原值。")
            return
        self._save_picker_settings()
        _entry = getattr(self, "_offset_entry", None)
        if _entry is not None:
            _entry.configure(state="normal")
        self._refresh(force=True)

    def _refresh(self, force=False):
        if self.backend is None:
            return
        try:
            # 清單16 反編譯：增強取色非 3x3 平均，是 CAPTUREBLT
            # （含 layered windows）擷取；顏色取中心像素原值。
            self._bgr = str(self.backend.get_pixel_color(
                self._x, self._y)).upper()
        except Exception as exc:
            self.status.configure(text="讀取顏色失敗：%s" % exc)
            return
        _enhance = bool(getattr(self, "enhance_var", None) is not None
                        and self.enhance_var.get())
        _offset_on = bool(getattr(self, "offset_var", None) is not None
                          and self.offset_var.get())
        try:
            _offset = int(self.offset_value.get() or 0) if _offset_on else 0
        except (ValueError, AttributeError):
            _offset = 0
        _ox, _oy = self._origin() if hasattr(self, "entry_x") else (0, 0)
        # 原版 handler 去重：x/y/color 全同跳過重繪
        _key = (self._x, self._y, self._bgr, _enhance, _offset, _ox, _oy)
        if not force and getattr(self, "_mag_last_key", None) == _key:
            return
        self._mag_last_key = _key
        bgr = self._bgr.zfill(6)[-6:]
        r, g, b = _bgr_to_rgb(bgr)
        self.pos_label.configure(text="坐標：(%d, %d)" % (self._x, self._y))
        self.color_label.configure(text="BGR：%s　RGB：%02X%02X%02X" % (bgr, r, g, b))
        self.rgb_label.configure(text="R：%d　G：%d　B：%d" % (r, g, b))
        self.swatch.configure(bg="#%02x%02x%02x" % (r, g, b))
        if hasattr(self, "mag_x"):
            hue, sat, light = _rgb_to_hls240(r, g, b)
            # STRING 61960；顯示座標減定位起點（反編譯 §4）
            self.mag_x.configure(text="  x:%d" % (self._x - _ox))
            self.mag_y.configure(text="  y:%d" % (self._y - _oy))
            self.mag_color.configure(text="  顏色:%s" % bgr)
            self.mag_rh.configure(text="  R:%d  H:%d" % (r, hue))
            self.mag_gs.configure(text="  G:%d  S:%d" % (g, sat))
            self.mag_bl.configure(text="  B:%d  L:%d" % (b, light))
        self._refresh_deviation()
        # 擷取 19x19（游標±9）放大顯示；增強時 CAPTUREBLT
        self.magnifier.delete("all")
        cell, half = self._zoom, 9
        try:
            try:
                w, h, data = self.backend.capture_region(
                    self._x - half, self._y - half,
                    self._x + half, self._y + half,
                    capture_blt=_enhance)
            except TypeError:
                w, h, data = self.backend.capture_region(
                    self._x - half, self._y - half,
                    self._x + half, self._y + half)
        except Exception:
            return
        _sw = self.winfo_screenwidth(); _sh = self.winfo_screenheight()
        for row in range(min(h, 19)):
            for col in range(min(w, 19)):
                # 螢幕外區域塗黑（原版 0x40AAE0）
                if not (0 <= self._x - half + col < _sw
                        and 0 <= self._y - half + row < _sh):
                    color = "#000000"
                else:
                    i = (row * w + col) * 3
                    if i + 2 >= len(data):
                        continue
                    color = "#%02x%02x%02x" % (data[i + 2], data[i + 1],
                                               data[i])
                self.magnifier.create_rectangle(
                    col * cell, row * cell, (col + 1) * cell,
                    (row + 1) * cell, fill=color, outline="")
        cx = cy = half * cell
        # icon153：紅框覆中心像素＋白底黑邊箭頭（非真游標）
        self.magnifier.create_rectangle(cx, cy, cx + cell, cy + cell,
                                        outline="red", width=1)
        _ax, _ay = cx + cell - 2, cy + cell - 2
        self.magnifier.create_polygon(
            _ax, _ay, _ax, _ay + 13, _ax + 4, _ay + 9, _ax + 7, _ay + 14,
            _ax + 9, _ay + 13, _ax + 6, _ay + 8, _ax + 11, _ay + 8,
            fill="white", outline="black", width=1)
        if _offset_on and _offset:
            # icon166 洋紅十字標記偏移格
            _mx = cx + _offset * cell + cell // 2
            _my = cy + _offset * cell + cell // 2
            self.magnifier.create_line(_mx - 5, _my, _mx + 5, _my,
                                       fill="#ff00ff", width=2)
            self.magnifier.create_line(_mx, _my - 5, _mx, _my + 5,
                                       fill="#ff00ff", width=2)

    def _refresh_deviation(self):
        point = self._selected_point()
        if point is None:
            self.deviation_label.configure(text="（與選取的儲存點比對）")
            return
        r1, g1, b1 = _bgr_to_rgb(self._bgr)
        r2, g2, b2 = _bgr_to_rgb(point["bgr"])
        diff = max(abs(r1 - r2), abs(g1 - g2), abs(b1 - b2))
        try:
            allowed = int(self.deviation_var.get() or 0)
        except ValueError:
            allowed = 0
        self.deviation_label.configure(
            text="與儲存點偏差 %d（%s）" % (diff, "在偏差內" if diff <= allowed else "超出偏差"))

    # ---- 儲存點 ----
    def _save_point(self, slot=None):
        # 偏移抓點（DIALOG 285/296）：儲存座標加偏移量（方向推定 +X/+Y）
        offset = 0
        if getattr(self, "offset_var", None) is not None \
                and self.offset_var.get():
            try:
                offset = max(-4, min(3, int(
                    self.offset_value.get() or 0)))
            except ValueError:
                offset = 0
        _ox, _oy = self._origin() if hasattr(self, "entry_x") else (0, 0)
        _bgr = self._bgr
        if offset > 0 and self.backend is not None:
            # 原版偏移>0 取色點移到偏移點；負偏移只套儲存公式
            try:
                _bgr = str(self.backend.get_pixel_color(
                    int(self._x) + offset, int(self._y) + offset)).upper()
            except Exception:
                pass
        point = {"x": int(self._x) + offset - _ox,
                 "y": int(self._y) + offset - _oy,
                 "bgr": _bgr.zfill(6)[-6:]}
        # 放大鏡「按下抓點熱鍵時」下拉（picker STRING 62016：
        # 獲取顏色與坐標/只獲取顏色/只獲取坐標）舊版只改文字、
        # _save_point 從不讀，選了無效果。只取一項時另一項保留
        # 該槽原值（無原值用目前點，推定）
        action = ""
        if getattr(self, "hotkey_action", None) is not None:
            try:
                action = self.hotkey_action.get()
            except tk.TclError:
                action = ""
        if slot is not None and 1 <= slot <= 10:
            while len(self._saved_points) < slot:
                self._saved_points.append(None)
            old = self._saved_points[slot - 1]
            if old:
                if action == "只獲取顏色":
                    point["x"], point["y"] = old["x"], old["y"]
                elif action == "只獲取坐標":
                    point["bgr"] = old["bgr"]
            self._saved_points[slot - 1] = point
            index = slot
        else:
            # 原版固定 10 點（DIALOG 285 十列）；舊版 append 超過
            # 10 點，清單/ini 只存 10 點，狀態卻顯示點 11+
            filled = [p for p in self._saved_points if p]
            if len(filled) >= 10:
                self.status.configure(
                    text="儲存點已滿 10 點，請先刪除或清空再抓點。")
                return
            # 補進第一個空槽，保持序號與熱鍵列對應
            index = None
            for i in range(10):
                if i >= len(self._saved_points):
                    self._saved_points.append(point)
                    index = i + 1
                    break
                if not self._saved_points[i]:
                    self._saved_points[i] = point
                    index = i + 1
                    break
        self._fill_points()
        self._save_saved_points()   # qmacro.ini [Position]
        # STRING 61934 加入到“點%d”；偏移時 picker STRING 62111 偏移坐標
        if offset:
            self.status.configure(
                text="加入到“點%d” 偏移坐標 x:%d y:%d"
                     % (index, point["x"], point["y"]))
        else:
            self.status.configure(text="加入到“點%d”" % index)
        # 即時回填編輯器欄位（滑鼠移到/如果點/顏色），插入→
        # 按鈕隨即可用，不必手抄座標（原版靠 [Position] 共用，
        # 本復刻版編輯器欄位原先從未讀取抓點，插入被預設值封鎖）
        if self.on_point is not None:
            try:
                self.on_point(index, point["x"], point["y"],
                              point["bgr"], self.saved_points_list())
                self.status.configure(
                    text="加入到“點%d”，已回填編輯器欄位，可按插入→"
                         % index)
            except Exception:
                pass   # 編輯器已關閉等：點已存 ini，不擋抓點

    def saved_points_list(self):
        """已抓儲存點 [(序號1起, x, y, bgr), ...]（供編輯器下拉）。"""
        return [(i + 1, int(p["x"]), int(p["y"]),
                 str(p["bgr"]).zfill(6)[-6:])
                for i, p in enumerate(self._saved_points) if p]

    def _refill_selected_point(self):
        """把選取的儲存點（無選取用目前點）回填編輯器欄位。"""
        point = self._selected_point()
        if point is None:
            point = {"x": int(self._x), "y": int(self._y),
                     "bgr": self._bgr.zfill(6)[-6:]}
            index = 1
        else:
            index = (self._point_sel + 1
                     if getattr(self, "_point_sel", None) is not None
                     else 1)
        if self.on_point is not None:
            self.on_point(index, int(point["x"]), int(point["y"]),
                          str(point["bgr"]).zfill(6)[-6:],
                          self.saved_points_list())
            self.status.configure(
                text="已回填編輯器欄位：P%d X=%d Y=%d，可按插入→"
                     % (index, point["x"], point["y"]))

    def _insert_moveto_point(self):
        """插入 MoveTo：選取的儲存點優先，無選取用目前滑鼠點。"""
        point = self._selected_point()
        if point is None:
            x, y = int(self._x), int(self._y)
        else:
            x, y = int(point["x"]), int(point["y"])
        code = "MoveTo %d,%d\n" % (x, y)
        if self.on_insert is not None:
            self.on_insert(code)
            self.status.configure(
                text="已插入 MoveTo %d,%d 到編輯器。" % (x, y))
        else:
            self._copy(code.strip(), "坐標")

    def _select_point(self, index):
        """選取儲存點列（原版無藍底，僅邊框提示＋狀態列說明）。"""
        self._point_sel = index
        for i, (row, _pos, _sw, _hot) in enumerate(
                getattr(self, "_point_rows", [])):
            row.configure(highlightbackground=(
                "#4a90c2" if i == index else "#d8d8d8"),
                highlightthickness=1)
        self._refresh_deviation()
        names = ("第一點熱鍵", "第二點熱鍵", "第三點熱鍵", "第四點熱鍵",
                 "第五點熱鍵", "第六點熱鍵", "第七點熱鍵", "第八點熱鍵",
                 "第九點熱鍵", "第十點熱鍵")
        if 0 <= index < len(names):
            self.status.configure(
                text="%s：Ctrl+Alt+%d" % (names[index], (index + 1) % 10))

    def _fill_points(self):
        # 原版固定10列：未抓點顯示 0,0 FFFFFF，熱鍵 Ctrl+Alt+1..0
        # （清單16 截圖大小寫；DIALOG 285 id=1429-1438）
        for i in range(10):
            point = (self._saved_points[i]
                     if i < len(self._saved_points) else None)
            if not getattr(self, "_point_rows", None):
                continue
            _row, pos, swatch, _hot = self._point_rows[i]
            if point is None:
                pos.configure(text="0,0  FFFFFF", fg="#666666")
                swatch.configure(bg="white")
            else:
                pos.configure(
                    text="%d,%d  %s" % (point["x"], point["y"],
                                       point["bgr"]),
                    fg="#000000")
                r, g, b = _bgr_to_rgb(point["bgr"])
                swatch.configure(bg="#%02x%02x%02x" % (r, g, b))
        # 保留原選取，否則不自動選取（原版首列無藍底選取）
        if getattr(self, "_point_sel", None) is not None:
            self._select_point(self._point_sel)

    def _selected_point(self):
        index = getattr(self, "_point_sel", None)
        if index is None:
            return None
        try:
            return self._saved_points[index]
        except (TypeError, IndexError):
            return None

    def _delete_point(self):
        if getattr(self, "_point_sel", None) is None:
            self.status.configure(text="請先選取要刪除的儲存點。")
            return
        idx = self._point_sel
        if 0 <= idx < len(self._saved_points):
            self._saved_points[idx] = None
            while self._saved_points and self._saved_points[-1] is None:
                self._saved_points.pop()
        self._fill_points()
        self._save_saved_points()
        self.status.configure(text="已刪除點%d。" % (idx + 1))

    def _clear_points(self):
        if not any(self._saved_points):
            self.status.configure(text="目前沒有儲存點可清空。")
            return
        self._saved_points = []
        self._fill_points()
        self._save_saved_points()
        self.status.configure(text="已清空全部儲存點。")

    def _point_code(self, point):
        return ('IfColor %d, %d, "%s", 0 Then\n'
                % (point["x"], point["y"], point["bgr"]))

    def _point_double_click(self, _event=None):
        point = self._selected_point()
        if point is None:
            return
        code = self._point_code(point)
        if self.on_insert is not None:
            self.on_insert(code)
            self.status.configure(text="已插入 IfColor 程式碼到編輯器。")
        else:
            self._copy(code.strip(), "程式碼")

    # ---- 複製/插入 ----
    def _copy(self, text, what):
        if not str(text or "").strip():
            # 句柄頁未獲取就按複製：舊版複製空字串還顯示已複製
            self.status.configure(text="沒有可複製的%s，請先獲取。" % what)
            return
        self.clipboard_clear()
        self.clipboard_append(text)
        self.status.configure(text="已複製%s：%s" % (what, text))

    def _copy_pos(self):
        # 與「插入 MoveTo」一致：選取的儲存點優先（舊版右鍵複製
        # 坐標用目前滑鼠點，複製到的不是選中那一點）
        point = self._selected_point()
        x, y = (point["x"], point["y"]) if point else (self._x, self._y)
        self._copy("MoveTo %d, %d" % (x, y), "坐標")

    def _copy_color(self):
        point = self._selected_point()
        bgr = point["bgr"] if point else self._bgr
        self._copy('"%s"' % str(bgr).zfill(6)[-6:], "顏色")

    def _copy_getpixel(self):
        self._copy("顏色 = GetPixelColor(%d, %d)" % (self._x, self._y), "程式碼")

    def _findcolor_code(self, x1=None, y1=None, x2=None, y2=None, bgr=None):
        if x1 is None:
            x1, y1 = self._x - 50, self._y - 50
            x2, y2 = self._x + 50, self._y + 50
            bgr = self._bgr
        return ('FindColor %d, %d, %d, %d, "%s", intX, intY'
                % (x1, y1, x2, y2, str(bgr).zfill(6)[-6:]))

    def _copy_findcolor(self):
        self._copy(self._findcolor_code(), "程式碼")

    def _insert_findcolor(self):
        if self.on_insert:
            self.on_insert(self._findcolor_code() + "\n")
            self.status.configure(text="已插入 FindColor 程式碼到編輯器。")

    # ---------------------------------------------------------- 顏色頁
    def _build_color_tab(self):
        # 欄位與綠字照原版截圖（顏色獲取頁）
        tab = tk.Frame(self.notebook, bg="white")
        self.notebook.add(tab, text="顏色獲取")
        form = tk.Frame(tab, bg="white")
        form.pack(fill="both", expand=True, padx=26, pady=10)
        GREEN = "#0a8a2a"
        self.c_use_hwnd = tk.BooleanVar(value=False)
        self.c_hwnd = tk.StringVar(value="")
        self.c_x = tk.StringVar(value="0")
        self.c_y = tk.StringVar(value="0")
        # chang 截圖：開啟時 X/Y=0，顏色/RGB/HSL 欄位皆空白（未獲取前不預填 0）
        self.c_bgr = tk.StringVar(value="")
        self.c_rgb_hex = tk.StringVar(value="")
        self.c_hex = tk.StringVar(value="")
        self.c_dec = tk.StringVar(value="")
        self.c_r = tk.StringVar(value="")
        self.c_g = tk.StringVar(value="")
        self.c_b = tk.StringVar(value="")
        self.c_r_hex = tk.StringVar(value="")
        self.c_g_hex = tk.StringVar(value="")
        self.c_b_hex = tk.StringVar(value="")
        self.c_h = tk.StringVar(value="")
        self.c_s = tk.StringVar(value="")
        self.c_l = tk.StringVar(value="")

        def label(parent, text, **kw):
            return tk.Label(parent, text=text, font=FONT, bg="white", **kw)

        def green(parent, text):
            return tk.Label(parent, text=text, font=FONT, bg="white", fg=GREEN)

        def entry(parent, var, width=12, handler=None):
            e = ttk.Entry(parent, textvariable=var, width=width, font=FONT)
            if handler is not None:
                e.bind("<Return>", lambda _e: handler())
                e.bind("<FocusOut>", lambda _e: handler())
            return e

        # 指定視窗句柄
        row = tk.Frame(form, bg="white")
        row.pack(fill="x")
        tk.Checkbutton(row, text="指定視窗句柄", variable=self.c_use_hwnd,
                       font=FONT, bg="white",
                       activebackground="white").pack(side="left")
        entry(row, self.c_hwnd, width=16).pack(side="left", padx=(6, 14))
        green(row, "用於後臺取色功能（注：有的程式後臺無法取色）").pack(side="left")

        # 色塊＋X/Y坐標＋獲取
        row = tk.Frame(form, bg="white")
        row.pack(fill="x", pady=(16, 0))
        self.c_swatch = tk.Canvas(row, width=38, height=38, bg="black",
                                  highlightthickness=1,
                                  highlightbackground="#888888")
        self.c_swatch.pack(side="left", padx=(34, 22))
        for text, var in (("X坐標", self.c_x), ("Y坐標", self.c_y)):
            col = tk.Frame(row, bg="white")
            col.pack(side="left", padx=(0, 26))
            label(col, text).pack(anchor="w")
            entry(col, var, width=11).pack()
        # DIALOG 293 獲取 id=1246 171,53 23x21（高按鈕，約兩列高）
        tk.Button(row, text="獲取", font=FONT, width=6, height=2,
                  command=self._color_fetch).pack(side="left", pady=(10, 0))
        green(form, "輸入X坐標和Y坐標來獲取顏色值").pack(
            anchor="w", padx=(96, 0), pady=(8, 0))

        # 顏色 16進制/10進制互轉
        grid = tk.Frame(form, bg="white")
        grid.pack(anchor="w", pady=(18, 0))
        label(grid, "16進制").grid(row=0, column=1, sticky="w", padx=(0, 26))
        label(grid, "10進制").grid(row=0, column=2, sticky="w")
        label(grid, "顏色").grid(row=1, column=0, sticky="w", padx=(0, 34), pady=4)
        entry(grid, self.c_bgr, 13, self._color_from_bgr).grid(
            row=1, column=1, sticky="w", padx=(0, 26))
        entry(grid, self.c_dec, 13, self._color_from_dec).grid(
            row=1, column=2, sticky="w")
        green(form, "輸入16進制或者10進制顏色值時，他們之間進制會自動互轉").pack(
            anchor="w", padx=(96, 0), pady=(14, 0))

        # 紅/綠/藍 16+10進制＋色調/飽和度/亮度
        grid = tk.Frame(form, bg="white")
        grid.pack(anchor="w", pady=(18, 0))
        label(grid, "16進制").grid(row=0, column=1, sticky="w", padx=(0, 26))
        label(grid, "10進制").grid(row=0, column=2, sticky="w", padx=(0, 70))
        rows = (("紅(R)", self.c_r_hex, self.c_r, "色調(H)", self.c_h),
                ("綠(G)", self.c_g_hex, self.c_g, "飽和度(S)", self.c_s),
                ("藍(B)", self.c_b_hex, self.c_b, "亮度(L)", self.c_l))
        for i, (text, hex_var, dec_var, hsl_text, hsl_var) in enumerate(rows):
            r = i + 1
            label(grid, text).grid(row=r, column=0, sticky="w",
                                   padx=(0, 34), pady=5)
            entry(grid, hex_var, 13, self._color_from_rgb_hexparts).grid(
                row=r, column=1, sticky="w", padx=(0, 26))
            entry(grid, dec_var, 13, self._color_from_rgb).grid(
                row=r, column=2, sticky="w", padx=(0, 70))
            label(grid, hsl_text).grid(row=r, column=3, sticky="w", padx=(0, 14))
            entry(grid, hsl_var, 13, self._color_from_hsl).grid(
                row=r, column=4, sticky="w")
        green(form, "功能描述：獲取螢幕上某個點的顏色資訊").pack(
            side="bottom", anchor="w", padx=(34, 0), pady=(0, 10))  # Step15B 釘底
        # 保留功能：帶入放大鏡目前點（DIALOG 293/截圖無此按鈕，改右鍵選單）
        def color_menu(event):
            menu = tk.Menu(self, tearoff=0, font=FONT)
            menu.add_command(label="帶入放大鏡目前點",
                             command=self._color_from_magnifier)
            menu.tk_popup(event.x_root, event.y_root)
        for widget in (tab, form):
            widget.bind("<Button-3>", color_menu)

    def _set_color_fields(self, r, g, b):
        r, g, b = (max(0, min(255, int(round(v)))) for v in (r, g, b))
        bgr = _rgb_to_bgr(r, g, b)
        self.c_bgr.set(bgr)
        self.c_rgb_hex.set("%02X%02X%02X" % (r, g, b))
        value = (b << 16) | (g << 8) | r
        self.c_hex.set("0x%06X" % value)
        self.c_dec.set(str(value))
        self.c_r.set(str(r)); self.c_g.set(str(g)); self.c_b.set(str(b))
        self.c_r_hex.set("%02X" % r); self.c_g_hex.set("%02X" % g)
        self.c_b_hex.set("%02X" % b)
        hue, sat, light = _rgb_to_hls240(r, g, b)
        # 與放大鏡一致採 Windows HLS 0~240（清單16 灰色 H=160）
        self.c_h.set(str(hue)); self.c_s.set(str(sat))
        self.c_l.set(str(light))
        self.c_swatch.configure(bg="#%02x%02x%02x" % (r, g, b))

    def _color_fetch(self):
        if self.backend is None:
            self.status.configure(text="無法取得顏色。")
            return
        use_hwnd = getattr(self, "c_use_hwnd", None) is not None \
            and self.c_use_hwnd.get()
        if use_hwnd and not self.c_hwnd.get().strip():
            # 舊版 int(0, 0) TypeError 直接例外（實測），且語意上
            # 勾了指定句柄卻空白不該靜默改螢幕取色
            messagebox.showwarning(
                "顏色獲取", "已勾選指定視窗句柄，請先輸入句柄。",
                parent=self)
            return
        try:
            hwnd = int(self.c_hwnd.get().strip(), 0) if use_hwnd else 0
            x, y = int(self.c_x.get()), int(self.c_y.get())
        except ValueError:
            messagebox.showwarning("顏色獲取", "句柄與坐標請輸入整數。",
                                   parent=self)
            return
        if not hwnd and self.backend is not None:
            try:
                sw, sh = self.backend.screen_size()
            except Exception:
                sw = sh = 0
            if sw and not (0 <= x < sw and 0 <= y < sh):
                # picker STRING 62135
                messagebox.showwarning(
                    "顏色獲取",
                    "您輸入的值超出了您螢幕的範圍，請重新輸入。",
                    parent=self)
                return
        try:
            if hwnd and hasattr(self.backend, "bkgnd_pixel_color"):
                bgr = self.backend.bkgnd_pixel_color(hwnd, x, y)
            else:
                bgr = self.backend.get_pixel_color(x, y)
        except Exception as exc:
            messagebox.showwarning("顏色獲取", "取得顏色失敗：%s" % exc, parent=self)
            return
        _r, _g, _b = _bgr_to_rgb(bgr)
        self._set_color_fields(_r, _g, _b)
        # picker STRING 62102 顏色值: %06X  RGB: (%d, %d, %d)
        self.status.configure(
            text="顏色值: %s  RGB: (%d, %d, %d)"
                 % (str(bgr).upper().zfill(6)[-6:], _r, _g, _b))

    def _color_from_magnifier(self):
        self.c_use_hwnd.set(False)  # 放大鏡為螢幕點，非後臺句柄取色
        self.c_hwnd.set("")
        self.c_x.set(str(self._x)); self.c_y.set(str(self._y))
        self._set_color_fields(*_bgr_to_rgb(self._bgr))

    def _color_from_bgr(self):
        text = self.c_bgr.get().strip()
        if not text:
            return
        if not re.fullmatch(r"[0-9A-Fa-f]{6}", text):
            # picker STRING 62155
            messagebox.showwarning(
                "顏色獲取", "請輸入6位的十六進位的顏色值。", parent=self)
            return
        self._set_color_fields(*_bgr_to_rgb(text))

    def _color_from_rgb_hex(self):
        text = self.c_rgb_hex.get().strip().zfill(6)[-6:]
        try:
            self._set_color_fields(int(text[0:2], 16), int(text[2:4], 16),
                                   int(text[4:6], 16))
        except ValueError:
            pass

    def _color_from_hex(self):
        try:
            value = int(self.c_hex.get().strip(), 16)
        except ValueError:
            return
        self._set_color_fields(value & 0xFF, (value >> 8) & 0xFF,
                               (value >> 16) & 0xFF)

    def _color_from_dec(self):
        if not self.c_dec.get().strip():
            return
        try:
            value = int(self.c_dec.get().strip())
            if not 0 <= value <= 0xFFFFFF:
                raise ValueError
        except ValueError:
            messagebox.showwarning("顏色獲取", "請輸入6位的十六進位的顏色值。", parent=self)  # STRING 62155
            return
        self._set_color_fields(value & 0xFF, (value >> 8) & 0xFF,
                               (value >> 16) & 0xFF)

    def _color_from_rgb_hexparts(self):
        if not any(v.get().strip() for v in
                   (self.c_r_hex, self.c_g_hex, self.c_b_hex)):
            return
        try:
            vals = [int(v or "0", 16) for v in (self.c_r_hex.get(), self.c_g_hex.get(), self.c_b_hex.get())]
            if any(not 0 <= v <= 255 for v in vals):
                raise ValueError
            self._set_color_fields(*vals)
        except ValueError:
            messagebox.showwarning("顏色獲取", "請輸入6位的十六進位的顏色值。", parent=self)

    def _color_from_rgb(self):
        if not any(v.get().strip()
                   for v in (self.c_r, self.c_g, self.c_b)):
            return
        try:
            vals = [int(v) for v in (self.c_r.get(), self.c_g.get(), self.c_b.get())]
            if any(not 0 <= v <= 255 for v in vals):
                raise ValueError
            self._set_color_fields(*vals)
        except ValueError:
            messagebox.showwarning("顏色獲取", "紅(R)/綠(G)/藍(B) 請輸入 0~255。", parent=self)

    def _color_from_hsl(self):
        import colorsys
        try:
            h = float(self.c_h.get()) / 240.0   # 0~240 刻度（同放大鏡）
            s = float(self.c_s.get()) / 240.0
            l = float(self.c_l.get()) / 240.0
        except ValueError:
            return
        r, g, b = colorsys.hls_to_rgb(h % 1.0, max(0.0, min(1.0, l)),
                                      max(0.0, min(1.0, s)))
        self._set_color_fields(r * 255, g * 255, b * 255)

    # ---------------------------------------------------------- 找圖找色測試獨立視窗
    def _build_test_window(self):
        # 影片3 f023-f026：獨立小視窗、四分頁（區域找色/模糊找色/
        # 中心找色/區域找圖）、顏色值 F2F2F2、結果紅字、開始測試藍按鈕。
        win = tk.Toplevel(self)
        self._test_win = win
        win.title("找圖找色測試")
        win.configure(bg="#4a90c2")
        _set_win_icon(win, "picker_app")
        win.geometry("356x540")  # Step15B 原620下半空白
        win.minsize(340, 500)
        win.protocol("WM_DELETE_WINDOW",
                     lambda: self.show_test_window(False))
        win.withdraw()
        outer = tk.Frame(win, bg="white")
        outer.pack(fill="both", expand=True, padx=3, pady=3)
        self.t_mode = tk.StringVar(value="區域找色")
        tabbar = tk.Frame(outer, bg="#d4d0c8")
        tabbar.pack(fill="x")
        self._t_mode_btns = {}
        for _name in ("區域找色", "模糊找色", "中心找色", "區域找圖"):
            _b = tk.Button(tabbar, text=_name, font=FONT, relief="raised",
                           bd=1, padx=6, pady=3, bg="#d4d0c8", cursor="hand2",
                           command=lambda n=_name: self._set_test_mode(n))
            _b.pack(side="left", padx=(4, 0), pady=(4, 0))
            self._t_mode_btns[_name] = _b
        form = tk.Frame(outer, bg="white")
        form.pack(fill="both", expand=True, padx=12, pady=8)
        _sw, _sh = 1024, 768
        if self.backend is not None:
            try:
                _sw, _sh = self.backend.screen_size()
            except Exception:
                pass
        # 影片3：左上 0,0、右下為螢幕大小（如 1536,960）
        self.t_x1 = tk.StringVar(value="0")
        self.t_y1 = tk.StringVar(value="0")
        self.t_x2 = tk.StringVar(value=str(_sw))
        self.t_y2 = tk.StringVar(value=str(_sh))

        def _group(text):
            tk.Label(form, text=text, font=FONT, bg="white").pack(
                anchor="w", pady=(8, 2))
            tk.Frame(form, bg="#c8c4b8", height=1).pack(fill="x")

        _group("查找區域")
        grid = tk.Frame(form, bg="white")
        grid.pack(fill="x", pady=4)
        for _r, (_lx, _vx, _ly, _vy) in enumerate((
                ("左上X", self.t_x1, "右下X", self.t_x2),
                ("左上Y", self.t_y1, "右下Y", self.t_y2))):
            tk.Label(grid, text=_lx, font=FONT, bg="white").grid(
                row=_r, column=0, sticky="w", pady=3)
            _e = ttk.Entry(grid, textvariable=_vx, width=8, font=FONT)
            _e.grid(row=_r, column=1, padx=(4, 14), pady=3)
            _e.bind("<KeyRelease>", lambda _e2: self._refresh_test_code())
            tk.Label(grid, text=_ly, font=FONT, bg="white").grid(
                row=_r, column=2, sticky="w", pady=3)
            _e = ttk.Entry(grid, textvariable=_vy, width=8, font=FONT)
            _e.grid(row=_r, column=3, padx=(4, 10), pady=3)
            _e.bind("<KeyRelease>", lambda _e2: self._refresh_test_code())
        tk.Button(grid, text="選擇\n區域", font=FONT,
                  command=self._select_region).grid(
                      row=0, column=4, rowspan=2, sticky="ns", padx=2)
        # 全屏顯示保留功能：查找區域右鍵選單
        def _region_menu(event):
            menu = tk.Menu(self, tearoff=0, font=FONT)
            menu.add_command(label="全屏顯示",
                             command=self._region_fullscreen)
            menu.add_command(label="選擇區域", command=self._select_region)
            menu.tk_popup(event.x_root, event.y_root)
        grid.bind("<Button-3>", _region_menu)

        _group("查找類型")
        self._t_type_body = tk.Frame(form, bg="white")
        self._t_type_body.pack(fill="x")
        row = tk.Frame(self._t_type_body, bg="white")
        self._t_color_row = row
        tk.Label(row, text="顏色值：", font=FONT, bg="white").pack(side="left")
        self.t_color = tk.StringVar(value="F2F2F2")   # 影片3預設（第1儲存點）
        _colors = ["F2F2F2"]
        for _pt in self._saved_points:
            if _pt and _pt["bgr"] not in _colors:
                _colors.append(_pt["bgr"])
        _cb = ttk.Combobox(row, textvariable=self.t_color, width=16,
                           font=FONT, values=tuple(_colors))
        _cb.pack(side="left")
        _cb.bind("<<ComboboxSelected>>",
                 lambda _e: self._refresh_test_code())
        _cb.bind("<KeyRelease>", lambda _e: self._refresh_test_code())
        row.bind("<Button-3>", lambda e: self._test_color_menu(e))

        row = tk.Frame(self._t_type_body, bg="white")
        self._t_pic_row = row
        tk.Label(row, text="圖片路徑：", font=FONT, bg="white").pack(
            side="left")
        self.t_pic = tk.StringVar(value="")
        _e = ttk.Entry(row, textvariable=self.t_pic, width=20, font=FONT)
        _e.pack(side="left")
        _e.bind("<KeyRelease>", lambda _e2: self._refresh_test_code())
        ttk.Button(row, text="瀏覽", command=self._browse_pic).pack(
            side="left", padx=4)

        row = tk.Frame(form, bg="white")
        self._t_sim_row = row
        tk.Label(row, text="相似度：", font=FONT, bg="white").pack(side="left")
        self.t_sim = tk.StringVar(value="1.0")
        _e = ttk.Entry(row, textvariable=self.t_sim, width=7, font=FONT)
        _e.pack(side="left")
        _e.bind("<KeyRelease>", lambda _e2: self._sync_sim_scale())
        self.t_sim_scale = ttk.Scale(
            row, from_=0.0, to=1.0, orient="horizontal", length=110,
            command=lambda v: (None if getattr(self, "_sim_syncing", False) else (self.t_sim.set("%.2f" % float(v)), self._refresh_test_code())))
        self.t_sim_scale.set(1.0)
        self.t_sim_scale.pack(side="left", padx=6)
        tk.Label(row, text="0      0.5      1", font=FONT_SMALL,
                 bg="white", fg="#666666").pack(side="left")

        row = tk.Frame(form, bg="white")
        self._t_dir_row = row
        tk.Label(row, text="查找方向：", font=FONT, bg="white").pack(
            side="left")
        self.t_direction = tk.StringVar(value="0：從左上往右下")
        _db = ttk.Combobox(
            row, textvariable=self.t_direction, state="readonly", width=18,
            font=FONT,
            values=("0：從左上往右下", "1：從中心找", "2：從右下往左上"))
        _db.pack(side="left")
        _db.bind("<<ComboboxSelected>>",
                 lambda _e: self._refresh_test_code())

        _group("查找測試")
        row = tk.Frame(form, bg="white")
        row.pack(fill="x", pady=4)
        self.t_auto = tk.BooleanVar(value=False)
        tk.Checkbutton(row, text="自動連續找，間隔", variable=self.t_auto,
                       font=FONT, bg="white",
                       activebackground="white").pack(side="left")
        self.t_interval = tk.StringVar(value="500")
        ttk.Entry(row, textvariable=self.t_interval, width=7,
                  font=FONT).pack(side="left", padx=4)
        tk.Label(row, text="毫秒", font=FONT, bg="white").pack(side="left")

        row = tk.Frame(form, bg="white")
        row.pack(fill="x", pady=(10, 4))
        self.t_result = tk.Label(row, text="結果：-1，-1", font=FONT,
                                 bg="white", fg="#e00000")
        self.t_result.pack(side="left")
        self.test_btn = tk.Button(
            row, text="開始測試", font=("微軟正黑體", 13, "bold"),
            bg="#29a7e1", fg="white", activebackground="#1a8fc4",
            activeforeground="white", relief="raised", bd=1, padx=14,
            pady=6, cursor="hand2", command=self._toggle_test)
        self.test_btn.pack(side="right")

        _group("生成腳本")
        row = tk.Frame(form, bg="white")
        row.pack(fill="x", pady=4)
        tk.Label(row, text="返回變數：X", font=FONT, bg="white").pack(
            side="left")
        self.t_var_x = tk.StringVar(value="intX")
        _vx = ttk.Entry(row, textvariable=self.t_var_x, width=8,
                        font=FONT)
        _vx.pack(side="left", padx=4)
        # 舊版返回變數改完不刷新代碼預覽，按生成抄到舊變數名
        _vx.bind("<KeyRelease>",
                 lambda _e: self._refresh_test_code())
        tk.Label(row, text="Y", font=FONT, bg="white").pack(side="left")
        self.t_var_y = tk.StringVar(value="intY")
        _vy = ttk.Entry(row, textvariable=self.t_var_y, width=8,
                        font=FONT)
        _vy.pack(side="left", padx=4)
        _vy.bind("<KeyRelease>",
                 lambda _e: self._refresh_test_code())
        tk.Button(row, text="生成", font=FONT,
                  command=self._copy_test_code).pack(side="right")
        self.t_attach_path = tk.BooleanVar(value=False)
        self._t_attach = tk.Checkbutton(
            form, text="使用附件圖片路徑", variable=self.t_attach_path,
            font=FONT_SMALL, bg="white", activebackground="white",
            command=self._refresh_test_code)
        _tcode_frame = tk.Frame(form, bg="white")
        _tcode_frame.pack(fill="both", expand=True, pady=(8, 0))
        self.t_code = tk.Text(_tcode_frame, height=3, font=FONT_SMALL,
                              bg="white", relief="sunken", borderwidth=1)
        self._t_code_scroll = ttk.Scrollbar(
            _tcode_frame, orient="vertical",
            command=self.t_code.yview)  # Step16 補捲軸
        self.t_code.configure(yscrollcommand=self._t_code_scroll.set)
        self._t_code_scroll.pack(side="right", fill="y")
        self.t_code.pack(side="left", fill="both", expand=True)
        if self.on_insert is not None:
            ttk.Button(form, text="插入到編輯器",
                       command=self._insert_test_code).pack(
                           anchor="w", pady=6)
        self._set_test_mode("區域找色")

    def _test_color_menu(self, event):
        menu = tk.Menu(self, tearoff=0, font=FONT)
        menu.add_command(
            label="帶入目前顏色",
            command=lambda: (self.t_color.set(self._bgr.zfill(6)[-6:]),
                             self._refresh_test_code()))
        menu.tk_popup(event.x_root, event.y_root)

    def _set_test_mode(self, mode):
        self.t_mode.set(mode)
        for _name, _b in getattr(self, "_t_mode_btns", {}).items():
            _b.configure(bg="white" if _name == mode else "#d4d0c8")
        self._refresh_test_code()


    def _sync_sim_scale(self):
        self._sim_syncing = True  # Scale.set 觸發 command 回寫會改掉打字中途的相似度
        try:
            self.t_sim_scale.set(max(0.0, min(1.0, float(self.t_sim.get()))))
        except (ValueError, AttributeError):
            pass
        finally:
            self._sim_syncing = False
        self._refresh_test_code()

    def _region_fullscreen(self):
        w, h = 1024, 768
        if self.backend is not None:
            try:
                w, h = self.backend.screen_size()
            except Exception:
                pass
        self.t_x1.set("0"); self.t_y1.set("0")
        self.t_x2.set(str(w)); self.t_y2.set(str(h))
        self._refresh_test_code()

    def _select_region(self):
        """全螢幕半透明框選（tk 全螢幕視窗拖曳，Esc 取消）。"""
        if self._overlay is not None:
            return
        overlay = tk.Toplevel(self)
        self._overlay = overlay
        overlay.attributes("-fullscreen", True)
        try:
            overlay.attributes("-alpha", 0.35)
        except tk.TclError:
            pass
        overlay.attributes("-topmost", True)
        overlay.configure(bg="black", cursor="crosshair")
        canvas = tk.Canvas(overlay, bg="black", highlightthickness=0)
        canvas.pack(fill="both", expand=True)
        # picker STRING 62159 操作提示原文
        canvas.create_text(overlay.winfo_screenwidth() // 2, 40,
                           text="操作提示，按住滑鼠左鍵，\n"
                                "然後拖動即可框選一\n塊區域。",
                           fill="white", font=FONT_BOLD)
        state = {"start": None, "rect": None}

        def close():
            self._overlay = None
            overlay.destroy()
            self.lift()

        def press(event):
            state["start"] = (event.x_root, event.y_root)
            state["rect"] = canvas.create_rectangle(
                event.x, event.y, event.x, event.y, outline="#1faa59", width=2)

        def drag(event):
            if state["start"] and state["rect"]:
                # canvas 座標扣 overlay 原點（多螢幕/負座標舊版偏移）
                canvas.coords(state["rect"], state["start"][0] - overlay.winfo_rootx(),
                              state["start"][1] - overlay.winfo_rooty(), event.x, event.y)

        def release(event):
            if state["start"] and abs(event.x_root - state["start"][0]) <= 2 and abs(event.y_root - state["start"][1]) <= 2:
                state["start"] = None  # 單擊不框選，避免誤設 1px 區域
            if state["start"]:
                x1, y1 = state["start"]
                x2, y2 = event.x_root, event.y_root
                self.t_x1.set(str(min(x1, x2))); self.t_y1.set(str(min(y1, y2)))
                self.t_x2.set(str(max(x1, x2))); self.t_y2.set(str(max(y1, y2)))
                self._refresh_test_code()
                self.status.configure(text="已選取範圍 (%s,%s)-(%s,%s)。"
                                      % (self.t_x1.get(), self.t_y1.get(),
                                         self.t_x2.get(), self.t_y2.get()))
            close()

        canvas.bind("<ButtonPress-1>", press)
        canvas.bind("<B1-Motion>", drag)
        canvas.bind("<ButtonRelease-1>", release)
        overlay.bind("<Escape>", lambda _e: close())
        overlay.focus_force()

    def _browse_pic(self):
        path = filedialog.askopenfilename(
            title="選擇要查找的圖片", parent=self,
            # picker STRING 62160：24位點陣圖 (*.bmp)|*.bmp|All Files (*.*)|*.*
            filetypes=[("24位點陣圖 (*.bmp)", "*.bmp"),
                       ("All Files (*.*)", "*.*")])
        if path:
            self.t_pic.set(path)
            self._set_test_mode("區域找圖")

    def _test_params(self):
        x1, y1 = int(self.t_x1.get()), int(self.t_y1.get())
        x2, y2 = int(self.t_x2.get()), int(self.t_y2.get())
        if x2 < x1:
            x1, x2 = x2, x1
        if y2 < y1:
            y1, y2 = y2, y1
        sim = float(self.t_sim.get() or 1.0)
        sim = max(0.0, min(1.0, sim))
        return x1, y1, x2, y2, sim

    def _refresh_test_code(self):
        if not hasattr(self, "t_code"):
            return
        # 分頁切換：區域找圖顯示圖片路徑、其餘顯示顏色值；
        # 相似度只在模糊找色/區域找圖、方向只在模糊找色（影片3區域找色無此列）
        if hasattr(self, "_t_color_row"):
            _mode = self.t_mode.get()
            self._t_color_row.pack_forget()
            self._t_pic_row.pack_forget()
            self._t_sim_row.pack_forget()
            self._t_dir_row.pack_forget()
            self._t_attach.pack_forget()
            if _mode == "區域找圖":
                self._t_pic_row.pack(fill="x", pady=3)
                self._t_attach.pack(anchor="w", pady=2,
                                    before=self.t_code)
            else:
                self._t_color_row.pack(fill="x", pady=3)
            if _mode in ("模糊找色", "區域找圖"):
                self._t_sim_row.pack(fill="x", pady=3,
                                     after=self._t_type_body)
            if _mode == "模糊找色":
                self._t_dir_row.pack(fill="x", pady=3,
                                     after=self._t_sim_row)
        try:
            x1, y1, x2, y2, sim = self._test_params()
        except ValueError:
            return
        var_x = (getattr(self, "t_var_x", None) and self.t_var_x.get().strip()) \
            or "intX"
        var_y = (getattr(self, "t_var_y", None) and self.t_var_y.get().strip()) \
            or "intY"
        if self.t_mode.get() == "區域找圖":
            pic = self.t_pic.get().strip() or "圖片.bmp"
            if getattr(self, "t_attach_path", None) is not None \
                    and self.t_attach_path.get():
                # 使用附件圖片路徑（DIALOG 376）：只留檔名（附件展開路徑推定）
                pic = os.path.basename(pic)
            code = ('FindPic %d, %d, %d, %d, "%s", %s, %s, %s\n'
                    'If %s >= 0 Then\n    MoveTo %s, %s\nEnd If'
                    % (x1, y1, x2, y2, pic, ("%g" % sim),
                       var_x, var_y, var_x, var_x, var_y))
        else:
            color = self.t_color.get().strip().upper().zfill(6)[-6:]
            if self.t_mode.get() == "中心找色":
                # STRING 61933 FindCenterColor（區域中間開始找顏色）
                code = ('FindCenterColor %d, %d, %d, %d, "%s", %s, %s\n'
                        'If %s >= 0 Then\n    MoveTo %s, %s\nEnd If'
                        % (x1, y1, x2, y2, color, var_x, var_y,
                           var_x, var_x, var_y))
            elif self.t_mode.get() == "模糊找色":
                # picker STRING 62131 查找方向 0/1/2
                _dir = int(str(getattr(self, "t_direction", None)
                               and self.t_direction.get() or "0")[:1])
                code = ('FindColorEx %d, %d, %d, %d, "%s", %d, %s, %s, %s\n'
                        'If %s >= 0 Then\n    MoveTo %s, %s\nEnd If'
                        % (x1, y1, x2, y2, color, _dir, ("%g" % sim),
                           var_x, var_y, var_x, var_x, var_y))
            else:   # 區域找色
                code = ('FindColor %d, %d, %d, %d, "%s", %s, %s\n'
                        'If %s >= 0 Then\n    MoveTo %s, %s\nEnd If'
                        % (x1, y1, x2, y2, color, var_x, var_y,
                           var_x, var_x, var_y))
        self.t_code.delete("1.0", "end")
        self.t_code.insert("1.0", code)

    def _copy_test_code(self):
        # 舊版不驗證就複製，非法顏色/變數也照抄進腳本
        error = self._validate_test()
        if error:
            messagebox.showwarning("找圖找色測試", error, parent=self)
            return
        self._refresh_test_code()
        code = self.t_code.get("1.0", "end").strip()
        if self.picker_settings.get("picker_show_tip"):
            # DIALOG 377 生成腳本提示框 + picker STRING 62127
            if not messagebox.askokcancel(
                    "找圖找色測試",
                    "生成的代碼如下：\r\n%s\r\n"
                    "點確定後將代碼複製到剪下板。" % code, parent=self):
                return
        self._copy(code, "代碼")
        # picker STRING 62132
        self.status.configure(
            text="生成的腳本已被複製到剪下板，使用時請到腳本編輯器"
                 "Ctrl+V貼上上")

    def _insert_test_code(self):
        error = self._validate_test()
        if error:
            messagebox.showwarning("找圖找色測試", error, parent=self)
            return
        self._refresh_test_code()
        code = self.t_code.get("1.0", "end").strip()
        if self.on_insert:
            self.on_insert(code + "\n")
            self.status.configure(text="已插入找圖找色腳本到編輯器。")
        else:
            self._copy(code, "代碼")

    def _validate_test(self):
        """驗證訊息照 picker STRING 62136/62142/62143/62148/62154/62155。"""
        try:
            x1, y1 = int(self.t_x1.get()), int(self.t_y1.get())
            x2, y2 = int(self.t_x2.get()), int(self.t_y2.get())
        except ValueError:
            return "螢幕範圍不能為空，或者左上角坐標不能大於右下角坐標，\r\n請重新輸入。"
        if x1 > x2 or y1 > y2:
            return "螢幕範圍不能為空，或者左上角坐標不能大於右下角坐標，\r\n請重新輸入。"
        try:
            sim = float(self.t_sim.get())
            if not 0.0 <= sim <= 1.0:
                raise ValueError
        except ValueError:
            return "您輸入的相似度不合法，請重新輸入（相似度為0到1之間的數值）。"
        if self.t_auto.get():
            try:
                interval = int(self.t_interval.get())
                if not 1 <= interval <= 65535:
                    raise ValueError
            except ValueError:
                return "請在時間間隔框中輸入1-65535之間的數字。"
        if self.backend is not None:
            try:
                sw, sh = self.backend.screen_size()
            except Exception:
                sw = sh = 0
            if sw and (x1 < 0 or y1 < 0 or x2 > sw or y2 > sh):
                # picker STRING 62135
                return "您輸入的值超出了您螢幕的範圍，請重新輸入。"
        for var in (self.t_var_x.get().strip(), self.t_var_y.get().strip()):
            if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", var):
                # picker STRING 62149
                return "您輸入變數不合法，請重新輸入。"
        if self.t_mode.get() != "區域找圖":
            color = self.t_color.get().strip()
            if not color:
                return "顏色值為空，請輸入或選中一個顏色值。"
            if not re.fullmatch(r"[0-9A-Fa-f]{6}", color):
                return "請輸入6位的十六進位的顏色值。"
        else:
            pic = self.t_pic.get().strip()
            if not pic:
                return "圖片路徑無效。"   # picker STRING 62136
            if not os.path.isfile(pic):
                # picker STRING 62161 找不到檔
                return "%s\r\n找不到檔。\r\n請檢查所給的檔案名是否正確。" % pic
        return None

    def _toggle_test(self):
        if self._test_running:
            self._test_running = False
            self.test_btn.configure(text="開始測試")
            return
        error = self._validate_test()
        if error:
            messagebox.showwarning("找圖找色測試", error, parent=self)
            return
        self._test_running = True
        self.test_btn.configure(text="停止測試" if self.t_auto.get() else "開始測試")
        self._run_test_once()

    def _run_test_once(self):
        if not self._test_running or not self.winfo_exists():
            return
        try:
            result = self._do_test()
            # 結果格式照 picker STRING 62165「結果：%d, %d」
            # （初始值照 DIALOG 376「結果：-1，-1」）
            self.t_result.configure(text="結果：%d, %d" % result)
            self.status.configure(
                text="測試完成：%s。" % (("找到 (%d, %d)" % result)
                                         if result[0] >= 0 else "未找到 (-1, -1)"))
        except Exception as exc:
            self.t_result.configure(text="結果：-1，-1")
            self.status.configure(text="測試失敗：%s" % exc)
        if self.t_auto.get() and self._test_running:
            try:
                interval = max(1, min(65535, int(self.t_interval.get() or 500)))  # STRING 62148 值域 1-65535
            except ValueError:
                interval = 500
            self.after(interval, self._run_test_once)
        else:
            self._test_running = False
            self.test_btn.configure(text="開始測試")

    def _do_test(self):
        if self.backend is None:
            raise RuntimeError("無法進行查找測試")
        x1, y1, x2, y2, sim = self._test_params()
        try:   # 右下可等於螢幕大小（影片3），擷取時夾到最後一像素
            _sw, _sh = self.backend.screen_size()
            x2, y2 = min(x2, _sw - 1), min(y2, _sh - 1)
        except Exception:
            pass
        w, h, data = self.backend.capture_region(x1, y1, x2, y2)
        if w <= 0 or h <= 0:
            return (-1, -1)
        # 區域找色/中心找色精確匹配；模糊找色依相似度容差
        tol = int(round((1.0 - sim) * 255)) \
            if self.t_mode.get() in ("模糊找色", "區域找圖") else 0
        if self.t_mode.get() != "區域找圖":
            tr, tg, tb = _bgr_to_rgb(self.t_color.get())
            if self.t_mode.get() == "中心找色":
                # 由區域中心向外逐圈找（FindCenterColor），只掃圈邊
                cx, cy = w // 2, h // 2
                target = bytes((tb, tg, tr))
                for rad in range(max(w, h)):
                    cells = []
                    if rad == 0:
                        cells = [(cx, cy)]
                    else:
                        for col in range(cx - rad, cx + rad + 1):
                            cells.append((col, cy - rad))
                            cells.append((col, cy + rad))
                        for row in range(cy - rad + 1, cy + rad):
                            cells.append((cx - rad, row))
                            cells.append((cx + rad, row))
                    for col, row in cells:
                        if 0 <= col < w and 0 <= row < h:
                            i = (row * w + col) * 3
                            if data[i:i + 3] == target:
                                return (x1 + col, y1 + row)
                return (-1, -1)
            # picker STRING 62131 查找方向：0 左上往右下/1 從中心找/
            # 2 右下往左上（模糊找色 FindColorEx；區域找色固定 0）
            _dir = 0
            if self.t_mode.get() == "模糊找色":
                try:
                    _dir = int(str(self.t_direction.get() or "0")[:1])
                except ValueError:
                    _dir = 0
            if _dir == 1:
                cells = sorted(
                    ((col, row) for row in range(h) for col in range(w)),
                    key=lambda c: max(abs(c[0] - w // 2),
                                      abs(c[1] - h // 2)))
            elif _dir == 2:
                cells = [(col, row) for row in range(h - 1, -1, -1)
                         for col in range(w - 1, -1, -1)]
            else:
                cells = [(col, row) for row in range(h) for col in range(w)]
            for col, row in cells:
                i = (row * w + col) * 3
                if (abs(data[i] - tb) <= tol and abs(data[i + 1] - tg) <= tol
                        and abs(data[i + 2] - tr) <= tol):
                    return (x1 + col, y1 + row)
            return (-1, -1)
        # 找圖
        path = self.t_pic.get().strip()
        if not path or not os.path.isfile(path):
            raise ValueError("請先選擇圖片檔案")
        with open(path, "rb") as fh:
            raw = fh.read()
        pw, ph, pdata = self._parse_pic(raw, path)
        if pw > w or ph > h:
            return (-1, -1)
        for row in range(h - ph + 1):
            for col in range(w - pw + 1):
                if self._match_pic(data, w, col, row, pdata, pw, ph, tol):
                    return (x1 + col, y1 + row)
        return (-1, -1)

    @staticmethod
    def _parse_pic(raw, path):
        # 優先借用引擎/插件的解析（Step3 起含 PNG），失敗退回內建 BMP 解析
        for module_name in ("qm_engine", "qm_plugins"):
            try:
                module = __import__(module_name)
            except Exception:
                continue
            for func_name in ("_parse_pic", "parse_image", "_parse_image",
                              "_parse_png_or_bmp",
                              "_decode_pic"):
                func = getattr(module, func_name, None)
                if callable(func):
                    try:
                        result = func(raw)
                    except TypeError:
                        continue
                    if result and len(result) >= 3:
                        return result[0], result[1], result[2]
        if raw[:8] == b"\x89PNG\r\n\x1a\n":
            raise ValueError("PNG 找圖目前無法解析此圖")
        return _parse_bmp_simple(raw)

    @staticmethod
    def _match_pic(data, w, ox, oy, pdata, pw, ph, tol):
        for row in range(ph):
            for col in range(pw):
                pi = (row * pw + col) * 3
                pb, pg, pr = pdata[pi], pdata[pi + 1], pdata[pi + 2]
                if (pb, pg, pr) == (255, 0, 255):
                    continue  # 洋紅透明
                si = ((oy + row) * w + ox + col) * 3
                if (abs(data[si] - pb) > tol or abs(data[si + 1] - pg) > tol
                        or abs(data[si + 2] - pr) > tol):
                    return False
        return True



    # ---------------------------------------------------------- 句柄頁
    # ---------------------------------------------------------- 圖像頁
    # 證據：picker DIALOG 289（截屏/載入點陣圖像/上一張/下一張/保存到/
    # 螢幕範圍/左上角坐標/右下角坐標/抓多點/多點特徵串方式/清除/
    # 清除最後一點/複製/生成代碼/打開目錄/指定視窗句柄/截圖設置）、
    # STRING 62122 區域多點找色/區域多點找形狀、62125 序號、
    # 62126 坐標與顏色值。生成代碼格式照 Color.ini 區域多點找色。
    def _build_image_tab(self):
        # 影片3 f007-f009：圖像截取／影像處理子分頁（標題列）；
        # 指定視窗句柄＋截圖設置/抓多點、保存到路徑+瀏覽/打開目錄、
        # 螢幕範圍左上角0,0右下角800,600、截屏/上一張/下一張/載入、
        # 綠字抓圖說明（PrintScreen）、預覽區＋起點/終點/大小。
        tab = tk.Frame(self.notebook, bg="white")
        self.notebook.add(tab, text="圖像截取")
        self._img_data = None
        self._img_origin = (0, 0)
        self._img_history = []
        self._img_hist_idx = -1
        self._img_points = []
        self._img_region = None
        self._img_photo = None
        self._img_scale = 1.0
        self._img_drag_start = None
        GREEN = "#0a8a2a"

        capture = tk.Frame(tab, bg="white")
        self._img_capture_page = capture
        capture.pack(fill="both", expand=True)
        process = tk.Frame(tab, bg="white")
        self._img_process_page = process
        # 影像處理子頁：沿用既有後端（外部畫圖/網格/保存），不另造功能
        # picker STRING 62115 圖像編輯-未命名（未保存圖像標題）
        tk.Label(process, font=FONT_BOLD, bg="white", justify="left",
                 text="圖像編輯-未命名").pack(
                     anchor="w", padx=12, pady=(12, 2))
        tk.Label(process, font=FONT, bg="white", fg=GREEN, justify="left",
                 text="影像處理：對已截取／載入的圖像進行編輯與保存。").pack(
                     anchor="w", padx=12, pady=(0, 8))
        for _text, _cmd in (("用影像處理打開", self._img_edit_in_paint),
                            ("用畫圖工具編輯", self._img_edit_in_paint),
                            ("顯示/隱藏網格", self._img_toggle_grid),
                            ("保存點陣圖（瀏覽）", self._img_save_browse),
                            ("打開目錄", self._img_open_dir)):
            ttk.Button(process, text=_text, command=_cmd, width=24).pack(
                fill="x", padx=12, pady=4)  # Step15B 子頁按鈕伸展不留右半空白

        top = tk.Frame(capture, bg="white")
        top.pack(fill="x", padx=10, pady=(8, 2))
        self._img_hwnd_var = tk.BooleanVar(value=False)
        tk.Checkbutton(top, text="指定視窗句柄", variable=self._img_hwnd_var,
                       font=FONT, bg="white", activebackground="white",
                       command=self._img_hwnd_toggle).pack(side="left")
        self._img_hwnd_entry = ttk.Entry(top, width=10, font=FONT)
        self._img_mode_radio = tk.StringVar(value="截圖設置")
        self._img_multi_var = tk.BooleanVar(value=False)
        for _name in ("截圖設置", "抓多點"):
            tk.Radiobutton(top, text=_name, value=_name,
                           variable=self._img_mode_radio, font=FONT,
                           bg="white", activebackground="white",
                           command=self._img_mode_changed).pack(
                               side="left", padx=(18, 0))

        row = tk.Frame(capture, bg="white")
        row.pack(fill="x", padx=10, pady=3)
        self._img_save_to_var = tk.BooleanVar(value=False)
        tk.Checkbutton(row, text="保存到", variable=self._img_save_to_var,
                       font=FONT, bg="white",
                       activebackground="white").pack(side="left")
        self._img_save_var = tk.StringVar(
            value=os.path.dirname(os.path.abspath(__file__)))
        ttk.Entry(row, textvariable=self._img_save_var, font=FONT).pack(
            side="left", fill="x", expand=True, padx=6)
        tk.Button(row, text="瀏覽", font=FONT,
                  command=self._img_save_browse).pack(side="left", padx=2)
        tk.Button(row, text="打開目錄", font=FONT,
                  command=self._img_open_dir).pack(side="left", padx=2)

        grid = tk.Frame(capture, bg="white")
        grid.pack(fill="x", padx=10, pady=3)
        tk.Button(grid, text="截屏", font=FONT, width=6,
                  command=self._img_screenshot).grid(
                      row=0, column=0, rowspan=2, sticky="ns", padx=(0, 4))
        self._img_prev_btn = tk.Button(
            grid, text="上一張", font=FONT, width=7, state="disabled",
            command=lambda: self._img_history_go(-1))
        self._img_prev_btn.grid(row=0, column=1, padx=2, pady=1)
        self._img_next_btn = tk.Button(
            grid, text="下一張", font=FONT, width=7, state="disabled",
            command=lambda: self._img_history_go(1))
        self._img_next_btn.grid(row=1, column=1, padx=2, pady=1)
        self._img_screen_range_var = tk.BooleanVar(value=False)
        tk.Checkbutton(grid, text="螢幕範圍",
                       variable=self._img_screen_range_var, font=FONT,
                       bg="white", activebackground="white").grid(
                           row=0, column=2, padx=(8, 2))
        tk.Label(grid, text="左上角坐標", font=FONT_SMALL, bg="white").grid(
            row=0, column=3)
        self._img_lt_var = tk.StringVar(value="0,0")
        self._img_rb_var = tk.StringVar(value="800,600")
        self._img_lt_x = tk.StringVar(value="0")
        self._img_lt_y = tk.StringVar(value="0")
        self._img_rb_x = tk.StringVar(value="800")
        self._img_rb_y = tk.StringVar(value="600")
        for _col, _var in ((4, self._img_lt_x), (5, self._img_lt_y)):
            _e = ttk.Entry(grid, textvariable=_var, width=5, font=FONT)
            _e.grid(row=0, column=_col, padx=2)
            _e.bind("<KeyRelease>", lambda _e2: self._img_sync_range())
        tk.Label(grid, text="右下角坐標", font=FONT_SMALL, bg="white").grid(
            row=0, column=6, padx=(6, 0))
        for _col, _var in ((7, self._img_rb_x), (8, self._img_rb_y)):
            _e = ttk.Entry(grid, textvariable=_var, width=5, font=FONT)
            _e.grid(row=0, column=_col, padx=2)
            _e.bind("<KeyRelease>", lambda _e2: self._img_sync_range())
        tk.Button(grid, text="載入點陣圖像", font=FONT,
                  command=self._img_load).grid(
                      row=1, column=2, columnspan=2, sticky="w",
                      padx=(8, 0), pady=2)
        tk.Label(grid, font=FONT_SMALL, bg="white", fg=GREEN,
                 justify="left", wraplength=285,  # Step15B 原330超出欄寬被裁
                 text="抓圖說明：您可以按鍵盤右上方“PrintScreen”鍵或選擇載入點陣圖像，\n"
                      "下圖中按一下左鍵，可得到單點坐標，按下左鍵拖動可得到區域坐標。").grid(
                          row=1, column=4, columnspan=5, sticky="w", pady=2)

        # 預覽區底部：起點／終點／大小（影片3）
        bottom = tk.Frame(capture, bg="white")
        bottom.pack(side="bottom", fill="x", padx=10, pady=(2, 8))
        self._img_start_var = tk.StringVar(value="0,0")
        self._img_end_var = tk.StringVar(value="0,0")
        self._img_size_var = tk.StringVar(value="0,0")
        for _label, _var in (("起點", self._img_start_var),
                             ("終點", self._img_end_var),
                             ("大小", self._img_size_var)):
            tk.Label(bottom, text=_label, font=FONT, bg="white").pack(
                side="left", padx=(0, 6))
            ttk.Entry(bottom, textvariable=_var, width=10, font=FONT,
                      state="readonly").pack(side="left", padx=(0, 16))  # Step15B
        self._img_grid_var = tk.BooleanVar(value=False)
        # DIALOG 129 資訊列：坐標/顏色/大小＋隱藏網格（id=1469）；
        # 舊版 _img_info/_img_grid_btn 建了未 pack，資訊永遠看不到
        info_bar = tk.Frame(capture, bg="white")
        info_bar.pack(side="bottom", fill="x", padx=10, pady=(0, 2))
        self._img_info = tk.Label(
            info_bar, font=FONT_SMALL, bg="white", fg="#333333",
            text="坐標：0，0      顏色：000000       大小：0，0")
        self._img_info.pack(side="left")
        self._img_grid_btn = ttk.Button(
            info_bar, text="顯示網格", command=self._img_toggle_grid)
        self._img_grid_btn.pack(side="right")

        body = tk.Frame(capture, bg="white")
        body.pack(fill="both", expand=True, padx=10, pady=4)
        self._img_canvas = tk.Canvas(body, bg="#f2f2f2",
                                     highlightthickness=1,
                                     highlightbackground="#999999")
        self._img_canvas.pack(side="left", fill="both", expand=True)
        self._img_canvas.bind("<ButtonPress-1>", self._img_press)
        self._img_canvas.bind("<B1-Motion>", self._img_drag)
        self._img_canvas.bind("<ButtonRelease-1>", self._img_release)
        self._img_canvas.bind("<Motion>", self._img_motion)
        self._img_canvas.bind("<Button-3>", self._img_canvas_menu)
        # 畫布尺寸變化重繪（舊版截圖當下尺寸未定，縮圖卡在小尺寸）
        self._img_canvas.bind(
            "<Configure>",
            lambda _e: self.after_idle(self._img_draw)
            if self._img_data else None)

        # 抓多點側欄：只在「抓多點」模式顯示（截圖設置時預覽全寬）
        side = tk.Frame(body, bg="white")
        self._img_side = side
        tk.Label(side, text="多點特徵串方式：", font=FONT, bg="white").pack(
            anchor="w")
        self._img_mode_var = tk.StringVar(value="區域多點找色")
        ttk.Combobox(side, textvariable=self._img_mode_var, state="readonly",
                     width=16, font=FONT,
                     values=("區域多點找色", "區域多點找形狀")).pack(
                         anchor="w", pady=2)
        tk.Label(side, text="序號　坐標與顏色值", font=FONT_BOLD,
                 bg="white").pack(anchor="w", pady=(6, 2))
        _img_list_frame = tk.Frame(side, bg="white")
        _img_list_frame.pack(fill="x")
        self._img_list = tk.Listbox(_img_list_frame, width=26, height=5,
                                    font=FONT_SMALL)
        self._img_list_scroll = ttk.Scrollbar(
            _img_list_frame, orient="vertical",
            command=self._img_list.yview)  # Step16 補捲軸
        self._img_list.configure(yscrollcommand=self._img_list_scroll.set)
        self._img_list_scroll.pack(side="right", fill="y")
        self._img_list.pack(side="left", fill="both", expand=True)
        multi_vk = int(self.picker_settings.get("picker_hotkey_multi_vk", 49))
        multi_mod = int(self.picker_settings.get("picker_hotkey_multi_mod", 2))
        tk.Label(side, font=FONT_SMALL, bg="white", fg="#555555",
                 text="抓點熱鍵：%s" % hotkey_display(multi_vk, multi_mod)
                 ).pack(anchor="w", pady=(2, 0))
        btns = tk.Frame(side, bg="white")
        btns.pack(fill="x", pady=4)
        ttk.Button(btns, text="清除最後一點",
                   command=self._img_clear_last).pack(side="left", padx=2)
        ttk.Button(btns, text="清除",
                   command=self._img_clear_points).pack(side="left", padx=2)
        btns2 = tk.Frame(side, bg="white")
        btns2.pack(fill="x", pady=2)
        ttk.Button(btns2, text="複製",
                   command=self._img_copy_code).pack(side="left", padx=2)
        ttk.Button(btns2, text="生成代碼",
                   command=self._img_generate).pack(side="left", padx=2)
        _img_code_frame = tk.Frame(side, bg="white")
        _img_code_frame.pack(fill="x", pady=4)
        self._img_code = tk.Text(_img_code_frame, width=30, height=3,
                                 font=FONT_SMALL, bg="white",
                                 relief="sunken", borderwidth=1)
        self._img_code_scroll = ttk.Scrollbar(
            _img_code_frame, orient="vertical",
            command=self._img_code.yview)  # Step16 補捲軸
        self._img_code.configure(yscrollcommand=self._img_code_scroll.set)
        self._img_code_scroll.pack(side="right", fill="y")
        self._img_code.pack(side="left", fill="both", expand=True)

    def _img_set_subpage(self, name):
        self._img_subpage = name
        if hasattr(self, "_img_capture_page"):
            self._img_capture_page.pack_forget()
            self._img_process_page.pack_forget()
            page = (self._img_capture_page if name == "圖像截取"
                    else self._img_process_page)
            page.pack(fill="both", expand=True)
            if name == "圖像截取":
                self.after_idle(self._img_draw)
        self._sync_picker_tiles()

    def _img_hwnd_toggle(self):
        if self._img_hwnd_var.get():
            self._img_hwnd_entry.pack(side="left", padx=(4, 0),
                                      after=self._img_hwnd_entry.master
                                      .winfo_children()[0])
        else:
            self._img_hwnd_entry.pack_forget()

    def _img_mode_changed(self):
        multi = self._img_mode_radio.get() == "抓多點"
        self._img_multi_var.set(multi)
        if multi:
            self._img_side.pack(side="left", fill="y", padx=(8, 0))
        else:
            self._img_side.pack_forget()
        self.after_idle(self._img_draw)

    def _img_sync_range(self):
        self._img_lt_var.set("%s,%s" % (self._img_lt_x.get() or 0,
                                        self._img_lt_y.get() or 0))
        self._img_rb_var.set("%s,%s" % (self._img_rb_x.get() or 0,
                                        self._img_rb_y.get() or 0))

    def _img_set_range(self, x1, y1, x2, y2):
        self._img_lt_var.set("%d,%d" % (x1, y1))
        self._img_rb_var.set("%d,%d" % (x2, y2))
        if hasattr(self, "_img_lt_x"):
            self._img_lt_x.set(str(x1)); self._img_lt_y.set(str(y1))
            self._img_rb_x.set(str(x2)); self._img_rb_y.set(str(y2))


    def _img_canvas_menu(self, event):
        menu = tk.Menu(self, tearoff=0, font=FONT)
        # picker STRING 62114 用畫圖工具編輯 / 62164 用影像處理打開
        menu.add_command(label="用畫圖工具編輯",
                         command=self._img_edit_in_paint)
        menu.add_command(label="用影像處理打開",
                         command=self._img_edit_in_paint)
        menu.add_separator()
        menu.add_command(
            label="隱藏網格" if self._img_grid_var.get() else "顯示網格",
            command=self._img_toggle_grid)
        menu.tk_popup(event.x_root, event.y_root)

    def _img_edit_in_paint(self):
        if not self._img_data:
            # picker STRING 62146 請載入圖片，再進行放大
            messagebox.showwarning("圖像截取", "請載入圖片，再進行放大。",
                                   parent=self)
            return
        import tempfile
        fd, path = tempfile.mkstemp(suffix=".bmp", prefix="picker_")
        os.close(fd)
        self._img_save_bmp(path)
        try:
            if sys.platform == "win32":
                import subprocess
                subprocess.Popen(["mspaint.exe", path])
            else:
                import subprocess
                subprocess.Popen(["xdg-open", path])
        except Exception as exc:
            messagebox.showerror("圖像截取", "打開失敗：%s" % exc,
                                 parent=self)

    def _confirm_replace_image(self):
        """圖像已抓點/框選時換圖前提示（picker STRING 62156/62144）。"""
        if not self._img_data or not (self._img_points or self._img_region):
            return True
        if not messagebox.askyesno(
                "圖像截取", "圖像已經修改，要保存嗎？", parent=self):
            return True
        path = self._img_save_var.get().strip()
        if path and os.path.isdir(path):
            path = os.path.join(path, "未命名.bmp")
        if path:
            if not messagebox.askyesno(
                    "圖像截取", "將改動保存到%s？" % path, parent=self):
                return True
        else:
            path = filedialog.asksaveasfilename(
                title="點陣圖另存為", parent=self, defaultextension=".bmp",
                initialfile="未命名.bmp",
                filetypes=[("24位點陣圖 (*.bmp)", "*.bmp"),
                           ("All Files (*.*)", "*.*")])
            if not path:
                return False
            self._img_save_var.set(path)
        self._img_save_bmp(path)
        return True

    def _img_toggle_grid(self):
        # STRING 62162 隱藏網格 / 62163 顯示網格；無圖時 STRING 62146
        if not self._img_data and not self._img_grid_var.get():
            messagebox.showwarning("圖像截取", "請載入圖片，再進行放大。",
                                   parent=self)
            return
        self._img_grid_var.set(not self._img_grid_var.get())
        self._img_grid_btn.configure(
            text="隱藏網格" if self._img_grid_var.get() else "顯示網格")
        self._img_draw()

    def _img_set_image(self, w, h, data, origin=(0, 0), push=True):
        self._img_data = (w, h, bytes(data))
        self._img_origin = origin
        # 換圖清舊抓點/框選/代碼（舊版舊點留在新圖上、代碼仍舊圖）
        self._img_points = []
        self._img_region = None
        if hasattr(self, "_img_list"):
            self._img_fill_points()
        if hasattr(self, "_img_code"):
            self._img_code.delete("1.0", "end")
        if hasattr(self, "_img_start_var"):
            self._img_start_var.set("0,0"); self._img_end_var.set("0,0")
            self._img_size_var.set("0,0")
        if push:
            del self._img_history[self._img_hist_idx + 1:]
            self._img_history.append((w, h, bytes(data), origin))
            del self._img_history[:-10]  # 全螢幕截圖歷史上限 10 張防記憶體爆
            self._img_hist_idx = len(self._img_history) - 1
        self._img_sync_history_btns()
        self._img_draw()

    def _img_sync_history_btns(self):
        if hasattr(self, "_img_prev_btn"):
            self._img_prev_btn.configure(
                state="normal" if self._img_hist_idx > 0 else "disabled")
            self._img_next_btn.configure(
                state="normal" if self._img_hist_idx
                < len(self._img_history) - 1 else "disabled")

    def _img_draw(self):
        canvas = self._img_canvas
        canvas.delete("all")
        if not self._img_data:
            canvas.create_text(310, 165, fill="#888888", font=FONT,
                               text="按「截屏」或「載入點陣圖像」")
            return
        w, h, data = self._img_data
        cw = max(50, canvas.winfo_width())
        ch = max(50, canvas.winfo_height())
        scale = min(cw / w, ch / h, 1.0)
        # 抽樣步距向上取整，實際顯示比例以抽樣後尺寸為準；
        # 舊版 step=int(1/scale) 使照片尺寸與點位/框選座標錯位
        step = max(1, int(1 / scale) + (1 if scale < 1 and 1 / scale % 1 else 0)) if scale < 1 else 1
        dw, dh = (w + step - 1) // step, (h + step - 1) // step
        scale = dw / w if w else 1.0
        self._img_scale = scale
        rows = []
        for y in range(0, h, step):
            row = bytearray()
            base = y * w * 3
            for x in range(0, w, step):
                i = base + x * 3
                row += bytes((data[i + 2], data[i + 1], data[i]))
            rows.append(bytes(row))
        ppm = b"P6\n%d %d\n255\n" % (len(rows[0]) // 3, len(rows)) + b"".join(rows)
        try:
            self._img_photo = tk.PhotoImage(data=ppm)
        except tk.TclError:
            self._img_photo = None
        if self._img_photo is not None:
            canvas.create_image(0, 0, anchor="nw", image=self._img_photo)
        ox, oy = self._img_origin
        for idx, (px, py, _c) in enumerate(self._img_points, 1):
            cx, cy = (px - ox) * scale, (py - oy) * scale
            canvas.create_oval(cx - 5, cy - 5, cx + 5, cy + 5,
                               outline="#ff0000", width=2)
            canvas.create_text(cx + 9, cy - 6, anchor="w", fill="#ff0000",
                               font=FONT_SMALL, text=str(idx))
        if self._img_region:
            x1, y1, x2, y2 = self._img_region
            canvas.create_rectangle((x1 - ox) * scale, (y1 - oy) * scale,
                                    (x2 - ox) * scale, (y2 - oy) * scale,
                                    outline="#00c000", width=2)
        if getattr(self, "_img_grid_var", None) is not None \
                and self._img_grid_var.get():
            step = max(1, int(round(10 * scale))) if scale else 10  # 網格間距隨縮放
            for gx in range(0, dw, step):
                canvas.create_line(gx, 0, gx, dh, fill="#888888")
            for gy in range(0, dh, step):
                canvas.create_line(0, gy, dw, gy, fill="#888888")
        if hasattr(self, "_img_start_var"):
            if self._img_region:
                _x1, _y1, _x2, _y2 = self._img_region
                self._img_start_var.set("%d,%d" % (_x1, _y1))
                self._img_end_var.set("%d,%d" % (_x2, _y2))
                self._img_size_var.set("%d,%d"
                                       % (_x2 - _x1 + 1, _y2 - _y1 + 1))
            elif self._img_points:
                _px, _py, _pc = self._img_points[-1]
                self._img_start_var.set("%d,%d" % (_px, _py))
                self._img_end_var.set("%d,%d" % (_px, _py))
                self._img_size_var.set("0,0")
        # DIALOG 375 狀態格式：坐標/顏色/大小（全形逗號）
        self._img_info.configure(
            text="坐標：%d，%d      顏色：%s       大小：%d，%d"
                 % (ox, oy, self._img_pixel_bgr(ox, oy), w, h))

    def _img_screenshot(self):
        if not self._confirm_replace_image():
            return
        if self.backend is None:
            self.status.configure(text="無法截屏。")
            return
        try:
            if self._img_hwnd_var.get() and hasattr(
                    self.backend, "bkgnd_capture"):
                _hwnd_text = self._img_hwnd_entry.get().strip()
                if not _hwnd_text:
                    # 舊版 int(0, 0) TypeError，錯誤訊息看不懂
                    messagebox.showwarning(
                        "圖像截取",
                        "已勾選指定視窗句柄，請先輸入句柄。",
                        parent=self)
                    return
                hwnd = int(_hwnd_text, 0)  # 支援 0x 句柄，同顏色頁
                w, h, data = self.backend.bkgnd_capture(hwnd)
                origin = (0, 0)
                rect = self.backend.window_client_rect(hwnd)
                if rect:
                    origin = (rect[0], rect[1])
            elif self._img_screen_range_var.get():
                _x1, _y1 = self._img_parse_xy(self._img_lt_var.get())
                _x2, _y2 = self._img_parse_xy(self._img_rb_var.get(),
                                              (800, 600))
                w, h, data = self.backend.capture_region(_x1, _y1, _x2, _y2)
                origin = (_x1, _y1)
            else:
                sw, sh = self.backend.screen_size()
                w, h, data = self.backend.capture_region(0, 0, sw - 1, sh - 1)
                origin = (0, 0)
        except Exception as exc:
            messagebox.showerror("圖像截取", "截屏失敗：%s" % exc, parent=self)
            return
        if self.picker_settings.get("picker_capture_cursor"):
            # 捕捉滑鼠光標（DIALOG 377）：在截圖上標記光標位置（推定作法）
            try:
                cx, cy = self.backend.get_cursor_pos()
                buf = bytearray(data)
                for dy in range(-6, 7):
                    for dx in range(-6, 7):
                        if dx and dy:
                            continue
                        x, y = cx - origin[0] + dx, cy - origin[1] + dy
                        if 0 <= x < w and 0 <= y < h:
                            i = (y * w + x) * 3
                            buf[i:i + 3] = b"\x00\x00\xff"
                data = bytes(buf)
            except Exception:
                pass
        self._img_set_image(w, h, data, origin)
        # DIALOG 289 保存到：勾選且有路徑時截屏自動保存點陣圖
        if getattr(self, "_img_save_to_var", None) is not None \
                and self._img_save_to_var.get() \
                and self._img_save_var.get().strip():
            _save_path = self._img_save_var.get().strip()
            if os.path.isdir(_save_path):
                # 保存到預設為資料夾：補未命名.bmp（STRING 62157），
                # 舊版直接 open 資料夾跳保存失敗
                _save_path = os.path.join(_save_path, "未命名.bmp")
                self._img_save_var.set(_save_path)
            self._img_save_bmp(_save_path)
        if self.picker_settings.get("picker_capture_sound"):
            self.bell()     # 截圖聲音（DIALOG 377）
        self.status.configure(text="已截屏 %dx%d，點圖抓點、拖動框選區域。"
                              % (w, h))

    def _img_load(self):
        path = filedialog.askopenfilename(
            title="載入點陣圖像", parent=self,
            # picker STRING 62160：24位點陣圖 (*.bmp)|*.bmp|All Files (*.*)|*.*
            filetypes=[("24位點陣圖 (*.bmp)", "*.bmp"),
                       ("All Files (*.*)", "*.*")])
        if not path:
            return
        if not os.path.isfile(path):
            # picker STRING 62161 找不到檔
            messagebox.showerror(
                "圖像截取",
                "%s\r\n找不到檔。\r\n請檢查所給的檔案名是否正確。" % path,
                parent=self)
            return
        if not self._confirm_replace_image():
            return
        try:
            with open(path, "rb") as fh:
                raw = fh.read()
            w, h, data = self._parse_pic(raw, path)
        except Exception as exc:
            # picker STRING 62147 畫圖程式無法讀取該文件
            messagebox.showerror(
                "圖像截取", "%s\n畫圖程式無法讀取該文件。\n"
                        "無效的文圖檔或不支援檔的格式。" % path, parent=self)
            return
        self._img_set_image(w, h, data, (0, 0))
        self.status.configure(text="已載入點陣圖像：%s（%dx%d）"
                              % (os.path.basename(path), w, h))

    def _img_history_go(self, delta):
        idx = self._img_hist_idx + delta
        if 0 <= idx < len(self._img_history):
            self._img_hist_idx = idx
            w, h, data, origin = self._img_history[idx]
            self._img_set_image(w, h, data, origin, push=False)
            self.status.configure(text="圖像歷史 %d/%d" % (idx + 1, len(self._img_history)))

    def _img_save_browse(self):
        if not self._img_data:
            # 舊版先跳另存對話框、改了路徑才警告沒圖
            messagebox.showwarning(
                "圖像截取", "請先截屏或載入圖片。", parent=self)
            return
        path = filedialog.asksaveasfilename(
            title="點陣圖另存為", parent=self, defaultextension=".bmp",
            # picker STRING 62157 未命名
            initialfile=("未命名.bmp" if os.path.isdir(self._img_save_var.get().strip())
                         else os.path.basename(self._img_save_var.get().strip()) or "未命名.bmp"),
            filetypes=[("24位點陣圖 (*.bmp)", "*.bmp"),
                       ("All Files (*.*)", "*.*")])
        if path:
            self._img_save_var.set(path)
            self._img_save_bmp(path)

    def _img_save_bmp(self, path):
        if not self._img_data:
            # picker STRING 62146 請載入圖片，再進行放大（此處借用提示）
            messagebox.showwarning("圖像截取", "請先截屏或載入圖片。", parent=self)
            return
        w, h, data = self._img_data
        region = self._img_region
        ox, oy = self._img_origin
        if region:
            x1, y1, x2, y2 = region
            cx1, cy1 = max(0, x1 - ox), max(0, y1 - oy)
            cx2, cy2 = min(w - 1, x2 - ox), min(h - 1, y2 - oy)
            if cx2 >= cx1 and cy2 >= cy1:
                crop = bytearray()
                for y in range(cy1, cy2 + 1):
                    crop += data[(y * w + cx1) * 3:(y * w + cx2 + 1) * 3]
                w, h, data = cx2 - cx1 + 1, cy2 - cy1 + 1, bytes(crop)
        import struct
        row_bytes = ((w * 24 + 31) // 32) * 4
        pad = b"\0" * (row_bytes - w * 3)
        body = bytearray()
        for y in range(h - 1, -1, -1):
            body += data[y * w * 3:(y + 1) * w * 3] + pad
        header = b"BM" + struct.pack(
            "<IHHI", 54 + len(body), 0, 0, 54) + struct.pack(
            "<IiiHHIIiiII", 40, w, h, 1, 24, 0, len(body), 2835, 2835, 0, 0)
        try:
            with open(path, "wb") as fh:
                fh.write(header + bytes(body))
        except OSError as exc:
            messagebox.showerror("圖像截取", "保存失敗：%s" % exc, parent=self)
            return
        self.status.configure(text="已保存點陣圖：%s（%dx%d）" % (path, w, h))

    def _img_open_dir(self):
        path = self._img_save_var.get().strip()
        folder = (path if os.path.isdir(path) else
                  os.path.dirname(os.path.abspath(path))) if path else os.getcwd()
        try:
            if sys.platform == "win32":
                os.startfile(folder)  # noqa: S606 使用者指定目錄
            else:
                import subprocess
                subprocess.Popen(["xdg-open", folder])
        except Exception as exc:
            messagebox.showerror("圖像截取", "打開目錄失敗：%s" % exc, parent=self)

    def _img_canvas_to_screen(self, event):
        if not self._img_data:
            return None
        scale = self._img_scale or 1.0
        x = int(event.x / scale) + self._img_origin[0]
        y = int(event.y / scale) + self._img_origin[1]
        w, h, _d = self._img_data
        x = max(self._img_origin[0], min(self._img_origin[0] + w - 1, x))
        y = max(self._img_origin[1], min(self._img_origin[1] + h - 1, y))
        return x, y

    def _img_motion(self, event):
        # DIALOG 129/375 底部：坐標/顏色/大小 隨滑鼠更新
        pos = self._img_canvas_to_screen(event)
        if not pos or not self._img_data:
            return
        if self._img_region:
            x1, y1, x2, y2 = self._img_region
            size = (x2 - x1 + 1, y2 - y1 + 1)
        else:
            size = (0, 0)
        self._img_info.configure(
            text="坐標：%d，%d      顏色：%s       大小：%d，%d"
                 % (pos[0], pos[1], self._img_pixel_bgr(pos[0], pos[1]),
                    size[0], size[1]))

    def _img_press(self, event):
        # picker STRING 62145：網格顯示但圖像未放大（縮圖）時
        # 點擊網格提示先放大（放大判定推定：顯示比例 < 1）
        if getattr(self, "_img_grid_var", None) is not None \
                and self._img_grid_var.get() \
                and (getattr(self, "_img_scale", 1.0) or 1.0) < 1.0:
            self.status.configure(text="請先放大後，再點擊網格。")
            self._img_drag_start = None
            return
        pos = self._img_canvas_to_screen(event)
        self._img_drag_start = pos

    def _img_drag(self, event):
        if not self._img_drag_start:
            return
        pos = self._img_canvas_to_screen(event)
        if pos:
            x1, y1 = self._img_drag_start
            self._img_region = (min(x1, pos[0]), min(y1, pos[1]),
                                max(x1, pos[0]), max(y1, pos[1]))
            self._img_draw()

    def _img_release(self, event):
        pos = self._img_canvas_to_screen(event)
        start = self._img_drag_start
        self._img_drag_start = None
        if not pos or not start:
            return
        if abs(pos[0] - start[0]) <= 2 and abs(pos[1] - start[1]) <= 2:
            self._img_region = None
            self._img_add_point(pos[0], pos[1])
        else:
            self._img_region = (min(start[0], pos[0]), min(start[1], pos[1]),
                                max(start[0], pos[0]), max(start[1], pos[1]))
            self._img_set_range(*self._img_region)
            # picker STRING 61962 左邊/上邊/右邊/下邊/寬度/高度
            # + 62158 矩形大小（格式推定）
            _x1, _y1, _x2, _y2 = self._img_region
            self.status.configure(
                text="左邊: %d 上邊: %d 右邊: %d 下邊: %d 寬度: %d "
                     "高度: %d 矩形大小：%d×%d"
                     % (_x1, _y1, _x2, _y2, _x2 - _x1 + 1,
                        _y2 - _y1 + 1, _x2 - _x1 + 1, _y2 - _y1 + 1))
            self._img_draw()

    def _img_pixel_bgr(self, x, y):
        w, h, data = self._img_data
        cx, cy = x - self._img_origin[0], y - self._img_origin[1]
        if not (0 <= cx < w and 0 <= cy < h):
            return "000000"
        i = (cy * w + cx) * 3
        return "%02X%02X%02X" % (data[i], data[i + 1], data[i + 2])

    def _img_add_point(self, x, y):
        if not self._img_data:
            messagebox.showwarning("圖像截取", "請先截屏或載入圖片。", parent=self)
            return
        if not self._img_multi_var.get():
            self._img_points = []
        self._img_points.append((x, y, self._img_pixel_bgr(x, y)))
        self._img_fill_points()
        self._img_draw()
        # picker STRING 61961 當前圖像坐標
        self.status.configure(
            text="當前圖像坐標 x:%d y:%d 顏色:%s"
                 % (x, y, self._img_points[-1][2]))

    def _img_add_current_point(self):
        """多點抓色熱鍵（DIALOG 377）：把目前滑鼠點加入圖像頁多點清單。"""
        if not self._img_data:
            self._img_screenshot()
        if self._img_data:
            # 切到抓多點模式，否則 _img_add_point 每按一次清掉前一點
            self._img_mode_radio.set("抓多點")
            self._img_mode_changed()
            _w, _h, _d = self._img_data
            _ox, _oy = self._img_origin
            if not (_ox <= self._x < _ox + _w and _oy <= self._y < _oy + _h):
                self.status.configure(text="目前點不在圖像範圍內，未加入多點清單。")
                return
            self._img_add_point(self._x, self._y)
            self.notebook.select(2)

    def _img_fill_points(self):
        self._img_list.delete(0, "end")
        for idx, (x, y, color) in enumerate(self._img_points, 1):
            # STRING 62125 序號 / 62126 坐標與顏色值
            self._img_list.insert(
                "end", "%d：%d,%d  %s" % (idx, x, y, color))

    def _img_clear_last(self):
        if self._img_points:
            self._img_points.pop()
            self._img_fill_points()
            self._img_draw()
            self.status.configure(
                text="已清除最後一點（剩 %d 點）。" % len(self._img_points))
        else:
            self.status.configure(text="目前沒有抓點可清除。")

    def _img_clear_points(self):
        if not self._img_points and not self._img_region:
            self.status.configure(text="目前沒有抓點可清除。")
            return
        self._img_points = []
        self._img_region = None
        self._img_fill_points()
        self._img_draw()

    def _img_parse_xy(self, text, default=(0, 0)):
        try:
            a, b = text.replace("，", ",").split(",")[:2]
            return int(a), int(b)
        except (ValueError, AttributeError):
            return default

    def _img_code_text(self):
        if not self._img_points:
            return ""
        if self._img_screen_range_var.get():
            x1, y1 = self._img_parse_xy(self._img_lt_var.get())
            x2, y2 = self._img_parse_xy(self._img_rb_var.get(), (800, 600))
        else:
            x1, y1 = self._img_parse_xy(self._img_lt_var.get())
            x2, y2 = self._img_parse_xy(self._img_rb_var.get())
        fx, fy, fcolor = self._img_points[0]
        offsets = ",".join(
            "%d|%d|%s" % (x - fx, y - fy, color)
            for x, y, color in self._img_points[1:])
        if self._img_mode_var.get() == "區域多點找形狀":
            # Color.ini 區域多點找形狀 -> Plugin.Color.FindShape
            # 偏移組條件 1=與第1點同色（README支援度章節 推定）
            shape = ",".join(
                "%d|%d|%d" % (x - fx, y - fy, 1 if color == fcolor else 0)
                for x, y, color in self._img_points)
            return ('XY = Plugin.Color.FindShape(%d, %d, %d, %d, "%s", 1)\n'
                    'intX = Clng(Split(XY, "|")(0)) : intY = Clng(Split(XY, "|")(1))'
                    % (x1, y1, x2, y2, shape))
        return ('XY = Plugin.Color.FindMutiColor(%d, %d, %d, %d, "%s", "%s", 1)\n'
                'intX = Clng(Split(XY, "|")(0)) : intY = Clng(Split(XY, "|")(1))\n'
                'If intX >= 0 Then\n    MoveTo intX, intY\nEnd If'
                % (x1, y1, x2, y2, fcolor, offsets))

    def _img_generate(self):
        # picker STRING 62103 選擇的區域起始點必須落在點陣圖區域內
        if self._img_data and not self._img_screen_range_var.get():
            _lt = self._img_parse_xy(self._img_lt_var.get())
            _w, _h, _d = self._img_data
            _ox, _oy = self._img_origin
            if not (_ox <= _lt[0] < _ox + _w and _oy <= _lt[1] < _oy + _h):
                messagebox.showwarning(
                    "圖像截取", "選擇的區域起始點必須落在點陣圖區域內！",
                    parent=self)
                return
        code = self._img_code_text()
        if not code:
            messagebox.showwarning("圖像截取", "請先在圖上抓點。", parent=self)
            return
        self._img_code.delete("1.0", "end")
        self._img_code.insert("1.0", code)
        if self.picker_settings.get("picker_show_tip"):
            # STRING 62127 生成的代碼如下，點確定後複製到剪下板
            if messagebox.askokcancel(
                    "圖像截取", "生成的代碼如下：\n%s\n點確定後將代碼複製到剪下板。"
                    % code, parent=self):
                self._copy(code, "代碼")
                # picker STRING 62132
                self.status.configure(
                    text="生成的腳本已被複製到剪下板，使用時請到腳本編輯器"
                         "Ctrl+V貼上上")
        elif self.on_insert:
            self.on_insert(code + "\n")

    def _img_copy_code(self):
        code = self._img_code.get("1.0", "end").strip() or self._img_code_text()
        if code:
            self._copy(code, "代碼")
        else:
            self.status.configure(
                text="尚無代碼可複製，請先在圖上抓點。")


    def _build_handle_tab(self):
        # 影片3 f012-f020：左句柄獲取（拖動圖示+綠字熱鍵F8、當前視窗、
        # 客戶區滑鼠XY、客戶區大小、句柄測試、當前父視窗），
        # 右選擇視窗樹（句柄[類名]標題、捲軸、刷新）、綠字分支右鍵生成腳本。
        tab = tk.Frame(self.notebook, bg="white")
        self.notebook.add(tab, text="句柄獲取")
        GREEN = "#0a8a2a"
        left = tk.Frame(tab, bg="white", width=318)  # Step15B 原348擠爆右欄
        left.pack(side="left", fill="y", padx=(12, 6), pady=4)  # Step15B
        left.pack_propagate(False)
        drag_row = tk.Frame(left, bg="white")
        drag_row.pack(anchor="w", fill="x")
        _hand = _icon("hand", master=self)  # 原版手形圖（image/hand.png）
        _target = tk.Label(drag_row, image=_hand,
                           text="" if _hand is not None else "◎",
                           font=("微軟正黑體", 16), bg="white", fg="#245edb",
                           relief="ridge", bd=2, width=3 if _hand is None else 0,
                           cursor="hand2")
        _target.pack(side="left", padx=(0, 6))
        self._handle_drag_icon = _target
        # 拖動圖示到目標視窗放開即獲取（熱鍵 F8 亦可）
        _target.bind("<ButtonPress-1>",
                     lambda _e: self.status.configure(
                         text="拖動至視窗以獲取句柄…"))
        _target.bind("<ButtonRelease-1>",
                     lambda _e: self._refresh_handle())
        _hk = hotkey_display(
            int(self.picker_settings.get("picker_hotkey_handle_vk", 119)),
            int(self.picker_settings.get("picker_hotkey_handle_mod", 0)))
        tk.Label(drag_row, font=FONT, bg="white", fg=GREEN,
                 text="<-- 拖動至視窗以獲取句柄（熱鍵%s）" % _hk).pack(
                     side="left")
        self.h_vars = {}

        def build_group(group, prefix):
            tk.Label(left, text=group, font=FONT, bg="white").pack(
                anchor="w", pady=(6, 1))  # Step15B 壓縮縱距,父視窗三欄全可見
            for label, key in (("句柄", "hwnd"), ("類名", "class"),
                               ("標題", "title")):
                row = tk.Frame(left, bg="white")
                row.pack(fill="x", pady=1)  # Step15B
                tk.Label(row, text=label, font=FONT, bg="white",
                         width=5).pack(side="left")
                var = tk.StringVar(value="")
                self.h_vars[prefix + "_" + key] = var
                ttk.Entry(row, textvariable=var, width=20, font=FONT,
                          state="readonly").pack(side="left", fill="x",
                                                 expand=True)  # Step15B
                if key in ("class", "title"):
                    tk.Button(row, text="複製", font=FONT, width=6,
                              command=lambda v=var, l=label: self._copy(
                                  v.get(), l)).pack(side="left", padx=6)

        build_group("當前視窗", "cur")
        self.h_client = tk.StringVar(value="")
        self.h_pos = tk.StringVar(value="")
        self.h_mouse = tk.StringVar(value="")
        self.h_mouse_x = tk.StringVar(value="")
        self.h_mouse_y = tk.StringVar(value="")
        tk.Label(left, text="客戶區內滑鼠位置", font=FONT, bg="white").pack(
            pady=(7, 1))  # Step15B
        row = tk.Frame(left, bg="white")
        row.pack(fill="x")
        tk.Label(row, text="X", font=FONT, bg="white").pack(
            side="left", padx=(36, 4))
        ttk.Entry(row, textvariable=self.h_mouse_x, width=12, font=FONT,
                  state="readonly").pack(side="left")
        tk.Label(row, text="Y", font=FONT, bg="white").pack(
            side="left", padx=(16, 4))
        ttk.Entry(row, textvariable=self.h_mouse_y, width=12, font=FONT,
                  state="readonly").pack(side="left")
        tk.Label(left, text="客戶區大小", font=FONT, bg="white").pack(
            pady=(6, 1))  # Step15B
        row = tk.Frame(left, bg="white")
        row.pack(fill="x")
        tk.Label(row, text="左上角", font=FONT, bg="white").pack(
            side="left", padx=(0, 4))
        ttk.Entry(row, textvariable=self.h_pos, width=13, font=FONT,
                  state="readonly").pack(side="left")
        tk.Label(row, text="大小", font=FONT, bg="white").pack(
            side="left", padx=(12, 4))
        ttk.Entry(row, textvariable=self.h_client, width=13, font=FONT,
                  state="readonly").pack(side="left")
        tk.Label(left, text="句柄測試", font=FONT, bg="white").pack(
            anchor="w", pady=(7, 1))  # Step15B
        row = tk.Frame(left, bg="white")
        row.pack(fill="x", pady=2)
        for text, func in (("隱藏", lambda: self._handle_test("hide")),
                           ("顯示", lambda: self._handle_test("show")),
                           ("置前顯示", lambda: self._handle_test("top")),
                           ("取消置前", lambda: self._handle_test("untop"))):
            tk.Button(row, text=text, font=FONT, command=func).pack(
                side="left", padx=3)
        tk.Label(left, text="用於對當前獲取到的句柄進行簡單的測試",
                 font=FONT_SMALL, bg="white", fg=GREEN).pack(
                     anchor="w", pady=(4, 0))
        build_group("當前父視窗", "parent")

        right = tk.Frame(tab, bg="white")
        right.pack(side="left", fill="both", expand=True,
                   padx=(6, 12), pady=8)
        head = tk.Frame(right, bg="white")
        head.pack(fill="x")
        # DIALOG 292 id=1364 標籤原文半形冒號「選擇視窗:」
        tk.Label(head, text="選擇視窗:", font=FONT, bg="white").pack(
            side="left")
        self._window_filter = tk.StringVar(value="")
        _fb = ttk.Combobox(head, textvariable=self._window_filter,
                           width=12, font=FONT, values=("",))
        self._window_filter_combo = _fb
        _fb.pack(side="left", fill="x", expand=True, padx=4)  # Step15B 刷新不被裁
        _fb.bind("<<ComboboxSelected>>",
                 lambda _e: self._fill_window_tree())
        _fb.bind("<Return>", lambda _e: self._fill_window_tree())
        _refresh = _icon("refresh", master=self)
        tk.Button(head, text="刷新", font=FONT, image=_refresh,
                  compound="left" if _refresh is not None else "none",
                  command=self._fill_window_tree).pack(side="right")
        tree_frame = tk.Frame(right, bg="white")
        tree_frame.pack(fill="both", expand=True, pady=4)
        self.window_tree = ttk.Treeview(
            tree_frame, show="tree", height=18, selectmode="browse")
        self.window_tree.column("#0", width=240, stretch=True)  # Step15B 原420撐爆
        _vs = ttk.Scrollbar(tree_frame, orient="vertical",
                            command=self.window_tree.yview)
        _hs = ttk.Scrollbar(tree_frame, orient="horizontal",
                            command=self.window_tree.xview)
        self.window_tree.configure(yscrollcommand=_vs.set,
                                   xscrollcommand=_hs.set)
        self.window_tree.grid(row=0, column=0, sticky="nsew")
        _vs.grid(row=0, column=1, sticky="ns")
        _hs.grid(row=1, column=0, sticky="ew")
        tree_frame.rowconfigure(0, weight=1)
        tree_frame.columnconfigure(0, weight=1)
        self.window_tree.bind("<<TreeviewSelect>>", self._on_window_select)
        self.window_tree.bind("<Button-3>", self._window_tree_menu)
        # DIALOG 292 獲取 id=1101（樹下方）：以目前滑鼠位置獲取句柄
        tk.Button(right, text="獲取", font=FONT, width=10,
                  command=self._refresh_handle).pack(anchor="e", pady=(2, 0))
        tk.Label(right, font=FONT_SMALL, bg="white", fg=GREEN,
                 justify="left", wraplength=260,  # Step15B
                 # DIALOG 292 id=1457 原文含引號「生成腳本」
                 text="可以在分支滑鼠右鍵“生成腳本”內容，並會複製到剪下板").pack(
                     anchor="w", pady=2)
        self.after_idle(self._fill_window_tree)


    def _window_info(self, hwnd):
        info = {"hwnd": int(hwnd or 0), "class": "", "title": ""}
        if not hwnd or self.backend is None:
            return info
        try:
            info["class"] = str(self.backend.window_class(hwnd))
        except Exception:
            pass
        try:
            info["title"] = str(self.backend.window_text(hwnd))
        except Exception:
            pass
        return info

    def _parent_hwnd(self, hwnd):
        if not hwnd or self.backend is None:
            return 0
        if hasattr(self.backend, "window_parent"):
            try:
                return int(self.backend.window_parent(hwnd) or 0)
            except Exception:
                return 0
        fake = getattr(self.backend, "fake_windows", {}).get(int(hwnd), {})
        return int(fake.get("parent", 0) or 0)

    def _show_handle(self, hwnd):
        self._handle_hwnd = int(hwnd or 0)
        for prefix, target in (("cur", hwnd),
                               ("parent", self._parent_hwnd(hwnd))):
            info = self._window_info(target)
            self.h_vars[prefix + "_hwnd"].set(str(info["hwnd"]))
            self.h_vars[prefix + "_class"].set(info["class"])
            self.h_vars[prefix + "_title"].set(info["title"])
        if hwnd and self.backend is not None:
            try:
                x1, y1, x2, y2 = self.backend.window_rect(hwnd)
                self.h_pos.set("%d, %d" % (x1, y1))
            except Exception:
                self.h_pos.set("")
            try:
                cx1, cy1, cx2, cy2 = self.backend.window_client_rect(hwnd)
                self.h_pos.set("%d, %d" % (cx1, cy1))
                self.h_client.set("%d, %d" % (cx2 - cx1, cy2 - cy1))
                self.h_mouse.set("X %d　Y %d" % (self._x - cx1, self._y - cy1))
                if hasattr(self, "h_mouse_x"):
                    self.h_mouse_x.set(str(self._x - cx1))
                    self.h_mouse_y.set(str(self._y - cy1))
            except Exception:
                self.h_client.set("")
                self.h_mouse.set("")
        if not hwnd:
            self.h_pos.set(""); self.h_client.set("")
            self.h_mouse_x.set(""); self.h_mouse_y.set("")
            self.status.configure(text="請先獲取句柄。")
        if hwnd:
            self.status.configure(
                text="句柄:%d,類名:%s,標題:%s" % (
                    self._handle_hwnd, self.h_vars["cur_class"].get(),
                    self.h_vars["cur_title"].get()))

    def _refresh_handle(self):
        if self.backend is None:
            self.status.configure(text="無法獲取句柄。")
            return
        hwnd = 0
        try:
            hwnd = int(self.backend.window_mouse_point() or 0)
        except Exception:
            pass
        if not hwnd:
            try:
                hwnd = int(self.backend.window_foreground() or 0)
            except Exception:
                pass
        self._show_handle(hwnd)
        self._fill_window_tree()

    def _fill_window_tree(self):
        if not hasattr(self, "window_tree"):
            return
        self.window_tree.delete(*self.window_tree.get_children())
        if self.backend is None:
            return
        needle = ""
        if hasattr(self, "_window_filter"):
            needle = self._window_filter.get().strip()
        try:
            hwnds = self.backend.window_search(needle)
            if needle and not hwnds:
                # 篩選字可能是類名：全掃頂層以類名比對
                hwnds = [h for h in self.backend.window_search("")
                         if needle in str(self.backend.window_class(h))]
        except Exception:
            hwnds = []
        infos = {}
        def _add_info(hwnd):
            hwnd = int(hwnd)
            if hwnd in infos or len(infos) >= 600:
                return
            info = self._window_info(hwnd)
            if not info["title"] and not info["class"]:
                return
            infos[hwnd] = info
        for hwnd in list(hwnds)[:300]:
            _add_info(hwnd)
        # 展開子視窗（EnumWindows 只有頂層，舊版樹無子節點；
        # 影片3 f012-f020 樹含子窗分支）。有篩選字時不展開，
        # 免得篩選結果被無關子窗淹沒。
        if not needle and hasattr(self.backend, "window_children"):
            for hwnd in list(infos):
                try:
                    for child in self.backend.window_children(
                            hwnd, recursive=True):
                        _add_info(child)
                except Exception:
                    pass
        # 篩選下拉填入實際類名（舊版只有空值）
        if hasattr(self, "_window_filter"):
            _classes = sorted({i["class"] for i in infos.values()
                               if i["class"]})
            try:
                self._window_filter_combo.configure(
                    values=tuple([""] + _classes))
            except Exception:
                pass
        inserted = set()
        def _insert(hwnd, parent=""):
            # 先插入祖先鏈，深層子窗不掛錯層（舊版依 dict 順序插入）
            if hwnd in inserted or hwnd not in infos:
                return
            if not parent:
                par = self._parent_hwnd(hwnd)
                if par and par != hwnd and par in infos:
                    _insert(par)
                    parent = str(par) if par in inserted else ""
            info = infos[hwnd]
            self.window_tree.insert(
                parent, "end", iid=str(hwnd),
                text='%08d [%s] "%s"' % (hwnd, info["class"], info["title"]),
                open=True)
            inserted.add(hwnd)
        for hwnd in infos:
            _insert(hwnd)
        if self._handle_hwnd and int(self._handle_hwnd) in inserted:
            self.window_tree.selection_set(str(self._handle_hwnd))
            self.window_tree.see(str(self._handle_hwnd))

    def _on_window_select(self, _event=None):
        sel = self.window_tree.selection()
        if sel:
            try:
                self._show_handle(int(sel[0]))
            except ValueError:
                pass

    def _window_tree_menu(self, event):
        iid = self.window_tree.identify_row(event.y)
        if iid:
            self.window_tree.selection_set(iid)
            self._on_window_select()
        menu = tk.Menu(self, tearoff=0, font=FONT)
        # picker MENU 412 查看句柄資訊/跟蹤句柄視窗；DIALOG 292 生成腳本
        menu.add_command(label="查看句柄資訊", command=self._refresh_handle)
        menu.add_command(label="跟蹤句柄視窗",
                         command=lambda: self._handle_test("top"))
        menu.add_separator()
        menu.add_command(label="生成腳本", command=self._handle_generate)
        menu.tk_popup(event.x_root, event.y_root)

    def _handle_test(self, action):
        hwnd = self._handle_hwnd
        if not hwnd or self.backend is None:
            self.status.configure(text="請先獲取句柄。")
            return
        try:
            if action == "hide":
                self.backend.window_hide(hwnd)
            elif action == "show":
                self.backend.window_show(hwnd)
            elif action == "top":
                self.backend.window_top(hwnd, 1)
            elif action == "untop":
                self.backend.window_top(hwnd, 0)
            # DIALOG 292 按鈕原文：隱藏/顯示/置前顯示/取消置前
            label = {"hide": "隱藏", "show": "顯示", "top": "置前顯示",
                     "untop": "取消置前"}.get(action, action)
            self.status.configure(text="句柄測試：%s 完成。" % label)
        except Exception as exc:
            self.status.configure(text="句柄測試失敗：%s" % exc)

    def _handle_generate(self):
        hwnd = self._handle_hwnd
        if not hwnd:
            self.status.configure(text="請先獲取句柄。")
            return
        _esc = lambda t: str(t).replace('"', '""')  # 標題含引號不破壞代碼
        code = ('Hwnd = Plugin.Window.Find("%s", "%s")'
                % (_esc(self.h_vars["cur_class"].get()),
                   _esc(self.h_vars["cur_title"].get())))
        if self.picker_settings.get("picker_show_tip", 1):
            messagebox.showinfo(
                "生成腳本",
                "生成的代碼如下：\r\n%s\r\n點確定後將代碼複製到剪下板。" % code,
                parent=self)
        if self.on_insert is not None:
            self.on_insert(code + "\n")
            self.status.configure(text="已插入句柄腳本到編輯器。")
        else:
            self._copy(code, "代碼")
            self.status.configure(
                text="生成的腳本已被複製到剪下板，使用時請到腳本編輯器"
                     "Ctrl+V貼上上")

    # ---------------------------------------------------------- 滑鼠形狀頁
    def _build_mouse_shape_tab(self):
        # 版面照原版截圖：滑鼠獲取、抓滑鼠方式下拉、熱鍵 CTRL/ALT+Q/W/E、
        # 形狀預覽框＋特徵碼、綠字 GetCursorShape 說明
        tab = tk.Frame(self.notebook, bg="white")
        self.notebook.add(tab, text="滑鼠獲取")
        form = tk.Frame(tab, bg="white")
        form.pack(fill="both", expand=True, padx=28, pady=20)
        GREEN = "#0a8a2a"

        def label(parent, text, **kw):
            return tk.Label(parent, text=text, font=FONT, bg="white", **kw)

        row = tk.Frame(form, bg="white")
        row.pack(fill="x")
        label(row, "抓滑鼠方式").pack(side="left", padx=(0, 18))
        self.shape_mode = tk.StringVar(value="預設方式")
        ttk.Combobox(row, textvariable=self.shape_mode, width=18,
                     state="readonly", font=FONT,
                     values=("預設方式", "方式一")).pack(side="left")
        tk.Label(row, text="若無法識別滑鼠特徵碼，可更換成“方式一”",
                 font=FONT, bg="white", fg=GREEN).pack(side="left", padx=(70, 0))

        grid = tk.Frame(form, bg="white")
        grid.pack(anchor="w", pady=(44, 0))
        label(grid, "滑鼠形狀特徵碼").grid(row=0, column=5, sticky="w")
        self.shape_ctrl = tk.BooleanVar(value=True)
        self.shape_alt = tk.BooleanVar(value=True)
        self.shape_vars = []
        self.shape_previews = []
        rows = ((0, None, "Q", "滑鼠形狀1"),
                (1, ("CTRL", self.shape_ctrl), "W", "滑鼠形狀2"),
                (2, ("ALT", self.shape_alt), "E", "滑鼠形狀3"))
        for i, check, key, text in rows:
            r = i + 1
            if i == 0:
                label(grid, "熱鍵").grid(row=r, column=0, sticky="w",
                                         padx=(0, 16), pady=4)
            if check is not None:
                tk.Checkbutton(grid, text=check[0], variable=check[1],
                               font=FONT, bg="white",
                               activebackground="white").grid(
                                   row=r, column=1, sticky="w", pady=4)
            label(grid, ("+ " if i == 1 else "") + key).grid(
                row=r, column=2, sticky="e", padx=(36, 22), pady=4)
            label(grid, text).grid(row=r, column=3, sticky="w",
                                   padx=(0, 16), pady=4)
            preview = tk.Canvas(grid, width=34, height=30, bg="white",
                                highlightthickness=1,
                                highlightbackground="#999999")
            preview.grid(row=r, column=4, padx=(0, 44), pady=4)
            self.shape_previews.append(preview)
            var = tk.StringVar(value="")
            self.shape_vars.append(var)
            ttk.Entry(grid, textvariable=var, width=26, font=FONT).grid(
                row=r, column=5, sticky="w", pady=4)
        tk.Label(form, font=FONT, bg="white", fg=GREEN, justify="left",
                 wraplength=640,  # Step15B
                 # DIALOG 290 id=1474 原文：--> 與彎引號
                 text="用[基本命令]-->[滑鼠命令]裡的“GetCursorShape”命令"
                      "可以在腳本運行時獲取當前滑鼠形狀特徵碼進行比較。").pack(
                          side="bottom", anchor="w", pady=(0, 10))  # Step15B 釘底
        # 保留功能：獲取目前形狀/生成腳本（DIALOG 290/截圖無此列，
        # 預設隱藏，右鍵選單可顯示/隱藏）
        row = tk.Frame(form, bg="white")
        self._shape_extra_row = row
        self._shape_extra_visible = False
        row.pack(fill="x", pady=(28, 0))
        self.shape_current = tk.StringVar(value="")
        label(row, "目前特徵碼").pack(side="left")
        ttk.Entry(row, textvariable=self.shape_current, width=24, font=FONT,
                  state="readonly").pack(side="left", padx=8)
        ttk.Button(row, text="獲取目前形狀",
                   command=lambda: self._capture_shape(-1)).pack(side="left")
        ttk.Button(row, text="生成腳本",
                   command=self._shape_generate).pack(side="left", padx=6)
        row.pack_forget()
        def shape_menu(event):
            menu = tk.Menu(self, tearoff=0, font=FONT)
            menu.add_command(label="獲取目前形狀",
                             command=lambda: self._capture_shape(-1))
            menu.add_command(label="生成腳本", command=self._shape_generate)
            menu.add_separator()
            menu.add_command(label="顯示/隱藏保留功能列",
                             command=self._toggle_shape_extra)
            menu.tk_popup(event.x_root, event.y_root)
        for widget in (tab, form):
            widget.bind("<Button-3>", shape_menu)
        # DIALOG 290/截圖：CTRL、ALT 皆勾選＝Ctrl+Alt+Q/W/E 組合
        # （舊版 Ctrl 或 Alt 任一即觸發，與勾選語意不符）
        for i, key in enumerate(("q", "w", "e")):
            for seq, mods in (("<Control-Alt-KeyPress-%s>", "ctrl+alt"),
                              ("<Control-KeyPress-%s>", "ctrl"),
                              ("<Alt-KeyPress-%s>", "alt")):
                self.bind(seq % key,
                          lambda _e, n=i, m=mods: self._capture_shape_hotkey(n, m))

    def _toggle_shape_extra(self):
        self._shape_extra_visible = not self._shape_extra_visible
        if self._shape_extra_visible:
            self._shape_extra_row.pack(fill="x", pady=(28, 0))
        else:
            self._shape_extra_row.pack_forget()

    def _capture_shape_hotkey(self, index, modifier):
        # 勾選組合須與實際按下修飾鍵完全一致才觸發
        want = "+".join([m for m, var in (("ctrl", self.shape_ctrl),
                                           ("alt", self.shape_alt))
                         if var.get()])
        if modifier != want:
            return
        self._capture_shape(index)

    def _capture_shape(self, index):
        shape = ""
        if self.backend is None:
            self.status.configure(
                text="目前後端不支援獲取滑鼠形狀（需 Windows）。")
            return
        if self.backend is not None:
            try:
                _mode = 1 if self.shape_mode.get() == "方式一" else 0
                try:
                    shape = str(self.backend.get_cursor_shape(_mode))
                except TypeError:
                    shape = str(self.backend.get_cursor_shape())
            except Exception as exc:
                self.status.configure(text="獲取滑鼠形狀失敗：%s" % exc)
                return
        if not str(shape).strip():
            self.status.configure(
                text="未取得滑鼠形狀特徵碼（後端無回傳）。")
            return
        self.shape_current.set(shape)
        if 0 <= index < len(self.shape_vars):
            self.shape_vars[index].set(shape)
            self._shape_last = index
            # 形狀預覽框畫游標箭頭（舊版永遠空白框）
            cv = self.shape_previews[index]
            cv.delete("all")
            cv.create_polygon(10, 5, 10, 24, 15, 19, 18, 26, 21, 24,
                              18, 17, 24, 17, fill="white",
                              outline="#333333")
        self.status.configure(text="滑鼠形狀特徵碼：%s" % shape)

    def _shape_generate(self):
        shape = self.shape_current.get().strip()
        if not shape and getattr(self, "_shape_last", None) is not None:
            shape = self.shape_vars[self._shape_last].get().strip()
        if not re.fullmatch(r"-?\d+", shape or ""):
            self.status.configure(text="請先按熱鍵獲取滑鼠形狀特徵碼。")
            return
        code = ("Shape = GetCursorShape(0)\n"
                "If Shape = %s Then\n    // 滑鼠形狀符合\nEnd If" % shape)
        if self.picker_settings.get("picker_show_tip", 1):
            # picker STRING 62127 生成的代碼如下，點確定後複製到剪下板
            if not messagebox.askokcancel(
                    "滑鼠獲取",
                    "生成的代碼如下：\r\n%s\r\n"
                    "點確定後將代碼複製到剪下板。" % code, parent=self):
                return
        if self.on_insert is not None:
            self.on_insert(code + "\n")
            self.status.configure(text="已插入 GetCursorShape 腳本到編輯器。")
        else:
            self._copy(code, "代碼")
            # picker STRING 62132
            self.status.configure(
                text="生成的腳本已被複製到剪下板，使用時請到腳本編輯器"
                     "Ctrl+V貼上上")


# ---------------------------------------------------------------- 錄製腳本
# 清單37B：新版（2014.02）錄製暫停/繼續＋錄製熱鍵自訂。證據
# anjian9_evidence/newver/REPORT.md 第7項：STRING 190-194
# 「开始录制/暂停录制/停止录制/保存录制/继续录制」（繁中對應如下）。
# 熱鍵預設值無新版證據：開始/停止沿用舊版 ScrollLock 開關
# （STRING 61896/61897，同一鍵切換），暫停/保存/繼續預設無熱鍵，
# 皆為推定；自訂值存 qmacro.ini [QM9Python]（清單18 唯一設定檔、
# 自創鍵區段，既有機制），等於預設時修剪不寫。
RECORD_HOTKEY_ACTIONS = (
    ("start", "開始錄製", 190),
    ("pause", "暫停錄製", 191),
    ("stop", "停止錄製", 192),
    ("save", "保存錄製", 193),
    ("resume", "繼續錄製", 194),
)
RECORD_HOTKEY_DEFAULTS = {
    "start": (145, 0),    # ScrollLock（舊版 STRING 61896）
    "pause": (0, 0),
    "stop": (145, 0),     # ScrollLock（舊版 STRING 61897，同鍵切換）
    "save": (0, 0),
    "resume": (0, 0),
}
RECORD_HOTKEY_SECTION = "QM9Python"   # 同 qm_script.QMACRO_CUSTOM_SECTION


def _record_hotkey_pair(vk, mod):
    vk = _safe_int(vk, 0)
    if vk < 0:
        vk = 0
    return vk, _safe_int(mod, 0) & 7


def record_hotkeys_from_data(data):
    """qmacro.ini 資料 dict → {action: (vk, mod)}（缺鍵/壞值用預設）。"""
    items = {}
    for sec, sec_items in (data or {}).items():
        if str(sec).lower() == RECORD_HOTKEY_SECTION.lower():
            items = {str(k).lower(): v for k, v in (sec_items or {}).items()}
    hotkeys = {}
    for action, _label, _sid in RECORD_HOTKEY_ACTIONS:
        default = RECORD_HOTKEY_DEFAULTS[action]
        vk = items.get("record_hotkey_%s_vk" % action)
        mod = items.get("record_hotkey_%s_mod" % action)
        hotkeys[action] = _record_hotkey_pair(
            default[0] if vk is None else vk,
            default[1] if mod is None else mod)
    return hotkeys


def record_hotkeys_to_data(data, hotkeys):
    """把錄製熱鍵寫回 qmacro.ini 資料 dict（回傳新 dict，不改原資料）。

    等於預設的動作移除鍵（清單18 懶寫入：全預設不產生設定）；
    其他區段/鍵原樣保留。"""
    out = {sec: dict(items or {}) for sec, items in (data or {}).items()}
    section = None
    for sec in out:
        if str(sec).lower() == RECORD_HOTKEY_SECTION.lower():
            section = sec
            break
    if section is None:
        section = RECORD_HOTKEY_SECTION
        out[section] = {}
    for action, _label, _sid in RECORD_HOTKEY_ACTIONS:
        vk, mod = _record_hotkey_pair(*(hotkeys or {}).get(
            action, RECORD_HOTKEY_DEFAULTS[action]))
        for key, value, default in (
                ("record_hotkey_%s_vk" % action, vk,
                 RECORD_HOTKEY_DEFAULTS[action][0]),
                ("record_hotkey_%s_mod" % action, mod,
                 RECORD_HOTKEY_DEFAULTS[action][1])):
            for old in [k for k in out[section]
                        if str(k).lower() == key]:
                del out[section][old]
            if value != default:
                out[section][key] = str(value)
    if not out[section]:
        del out[section]
    return out


def record_hotkey_actions(hotkeys, vk, mod):
    """按下 (vk, mod) 命中的錄製動作 tuple（同鍵綁多動作時全回傳，
    由呼叫端依錄製狀態挑選，如 ScrollLock 同綁開始/停止切換）。"""
    vk, mod = _record_hotkey_pair(vk, mod)
    if not vk:
        return ()
    return tuple(action for action, _label, _sid in RECORD_HOTKEY_ACTIONS
                 if _record_hotkey_pair(*(hotkeys or {}).get(
                     action, RECORD_HOTKEY_DEFAULTS[action])) == (vk, mod))


def record_hotkey_vks(hotkeys):
    """已綁定錄製熱鍵的 vk 集合（轉碼時排除，不錄入腳本）。"""
    return {_record_hotkey_pair(*(hotkeys or {}).get(
        action, RECORD_HOTKEY_DEFAULTS[action]))[0]
        for action, _label, _sid in RECORD_HOTKEY_ACTIONS} - {0}


class RecorderWindow(tk.Toplevel):
    """錄製滑鼠/鍵盤操作，產生按鍵精靈腳本文字。"""

    def __init__(self, parent, backend=None, on_done=None):
        parent = _live_parent(parent)
        super().__init__(parent)
        self.title("錄製鍵盤滑鼠動作")  # DIALOG 167
        self.configure(bg=COLOR_BG)
        _set_win_icon(self, "record")
        self.backend = backend
        self.on_done = on_done
        self.recorder = None
        self.recording = False
        # 清單37B：暫停/繼續（STRING 191/194）；暫停期間事件丟棄，
        # 暫停時長以 _time_offset 扣除，免繼續後產生巨大 Delay。
        self.paused = False
        self._pause_started = None
        self._time_offset = 0.0
        self._held_mods = set()      # hook 事件追蹤的修飾鍵 vk
        self.record_hotkeys = self._load_record_hotkeys()
        self._events = []
        self._last_time = None
        self.geometry("360x190")  # Step14I 原圖工具列327x92,保留狀態/文字區的緊湊版
        self.minsize(340, 170)  # Step15B 小視窗工具列不被裁
        self.configure(bg="#f3f3f3")  # Step14I PIL量測工具列底#f3f3f3
        self.opt_move = tk.BooleanVar(value=False)
        self.opt_delay = tk.BooleanVar(value=True)
        self.opt_key = tk.BooleanVar(value=True)
        self.opt_mouse = tk.BooleanVar(value=True)
        # ---- 浮動工具列（chang 截圖 recorder_toolbar_chang.png +
        # DIALOG 167 164x23、文字 id=1110 x=90「紅色按鈕開始錄製」）：
        # 紅色圓形錄製鈕、藍色方形停止鈕、存檔圖示、工具圖示+下拉、
        # 分隔線、狀態文字。工具下拉=MENU 159 記錄鍵盤/滑鼠點擊/
        # 移動軌跡（+記錄延時/清空/複製/插入，保留功能）。
        bar = tk.Frame(self, bg="#f3f3f3", height=40,
                       highlightthickness=1, highlightbackground="#9db8cc")
        bar.pack(fill="x", padx=3, pady=3)
        bar.pack_propagate(False)
        self._toolbar = bar
        self.start_btn = tk.Button(
            bar, text="●", font=("微軟正黑體", 16), fg="#ff0000",
            bg="#f3f3f3", activebackground="#c8dcee", relief="flat", bd=0,
            cursor="hand2", command=self._start, disabledforeground="#e00000")
        self.start_btn.pack(side="left", padx=(8, 2))
        self.stop_btn = tk.Button(
            bar, text="■", font=("微軟正黑體", 14), fg="#000080",
            bg="#f3f3f3", activebackground="#c8dcee", relief="flat", bd=0,
            cursor="hand2", command=self._stop, state="disabled", disabledforeground="#0000c8")  # 截圖停止鈕閒置仍藍色方塊
        self.stop_btn.pack(side="left", padx=2)
        # 清單37B：暫停/繼續鈕（STRING 191/194，圖示字元為推定）
        self.pause_btn = tk.Button(
            bar, text="❚❚", font=("微軟正黑體", 12), fg="#000080",
            bg="#f3f3f3", activebackground="#c8dcee", relief="flat", bd=0,
            cursor="hand2", command=self._pause_toggle, state="disabled")
        self.pause_btn.pack(side="left", padx=2)
        _save_img = _icon("save", master=self)
        self.save_btn = tk.Button(
            bar, image=_save_img, text="" if _save_img is not None else "存",
            bg="#f3f3f3", activebackground="#c8dcee", relief="flat", bd=0,
            cursor="hand2", command=self._save_and_close)
        self.save_btn.pack(side="left", padx=4)
        _tools_img = _icon("tools", master=self, subsample=2)
        self.tools_btn = tk.Button(
            bar, image=_tools_img, text="▼", compound="left",
            font=FONT_SMALL, bg="#f3f3f3", activebackground="#c8dcee",
            relief="flat", bd=0, cursor="hand2",
            command=self._recorder_tools_menu)
        self.tools_btn.pack(side="left", padx=2)
        tk.Frame(bar, width=1, bg="#9db8cc").pack(
            side="left", fill="y", padx=8, pady=5)
        self.toolbar_status = tk.Label(
            bar, text="紅色按鈕開始錄製", font=FONT, bg="#f3f3f3")
        self.toolbar_status.pack(side="left")
        # 提示文字（STRING 61893/61894/61895）
        for _btn, _tip in ((self.start_btn, "開始錄製"),
                           (self.pause_btn, "暫停錄製"),
                           (self.stop_btn, "停止錄製"),
                           (self.save_btn, "保存已經錄製的動作，退出錄製模式")):
            _btn.bind("<Enter>", lambda _e, t=_tip: self.status.configure(text=t))

        # STRING 61896 原文（含第二句）；開始熱鍵自訂後顯示自訂鍵名
        self.status = tk.Label(
            self, font=FONT_SMALL, fg="#333333", bg="#f3f3f3", wraplength=340,  # Step15B
            justify="left",
            text=self._start_hint() + "\n"
                 "錄製過程中，您可以隨意拖動這個視窗")
        self.status.pack(anchor="w", padx=10)
        self.text = tk.Text(self, font=CODE_FONT, bg="white", relief="sunken",
                            borderwidth=1)
        _rec_scroll = ttk.Scrollbar(self, orient="vertical",
                                    command=self.text.yview)
        self.text.configure(yscrollcommand=_rec_scroll.set)
        _rec_scroll.pack(side="right", fill="y", padx=(0, 10), pady=(4, 10))
        self.text.pack(fill="both", expand=True, padx=(10, 0), pady=(4, 10))
        self.bind("<Configure>", lambda e: self.status.configure(
            wraplength=max(200, e.width - 20)) if e.widget is self else None,
            add="+")  # Step15B 狀態隨寬換行
        self.protocol("WM_DELETE_WINDOW", self._close)
        self.bind("<Scroll_Lock>", self._toggle_record)
        # 清單37B：自訂錄製熱鍵（視窗有焦點時；錄製中另由 hook
        # 事件全域攔截，見 _on_event。未錄製且焦點在其他視窗時
        # 開始熱鍵不全域生效，與舊版 ScrollLock 行為一致，降級明標）
        self.bind("<KeyPress>", self._record_hotkey_key, add="+")
        center_window(self, parent)

    # ------------------------------------------------ 清單37B 錄製熱鍵
    def _qmacro_path(self):
        if getattr(sys, "frozen", False):
            base = os.path.dirname(os.path.abspath(sys.executable))
        else:
            base = os.path.dirname(os.path.abspath(__file__))
        return os.path.join(base, "qmacro.ini")

    def _load_record_hotkeys(self):
        try:
            from qm_script import load_qmacro_ini, migrate_legacy_qmacro_py
            migrate_legacy_qmacro_py(self._qmacro_path())
            return record_hotkeys_from_data(
                load_qmacro_ini(self._qmacro_path()))
        except Exception:
            return dict(RECORD_HOTKEY_DEFAULTS)

    def _save_record_hotkeys(self, hotkeys):
        """寫 qmacro.ini [QM9Python]（既有 load/save 機制，保留其他鍵）。"""
        from qm_script import load_qmacro_ini, save_qmacro_ini
        path = self._qmacro_path()
        save_qmacro_ini(path, record_hotkeys_to_data(
            load_qmacro_ini(path), hotkeys))
        self.record_hotkeys = {action: _record_hotkey_pair(*pair)
                               for action, pair in hotkeys.items()}
        return self.record_hotkeys

    def _start_hint(self):
        vk, mod = self.record_hotkeys.get(
            "start", RECORD_HOTKEY_DEFAULTS["start"])
        if not vk:
            return "請點擊這個按鈕開始錄製"
        return "請點擊這個按鈕，或者按%s鍵開始錄製" % hotkey_display(vk, mod)

    def _record_hotkey_key(self, event):
        """錄製視窗焦點內的自訂熱鍵（hook 未啟動時靠此路徑）。"""
        if event.keysym in _MODIFIER_KEYSYMS:
            return None
        vk = _KEYSYM_VK.get(event.keysym)
        if vk is None and len(event.keysym) == 1:
            vk = ord(event.keysym.upper())
        if vk is None:
            return None
        state = event.state or 0
        mod = ((4 if state & 0x0001 else 0) | (2 if state & 0x0004 else 0)
               | (1 if state & 0x20000 or state & 0x0008 else 0))
        actions = record_hotkey_actions(self.record_hotkeys, vk, mod)
        if not actions:
            return None
        self._record_hotkey_action(actions)
        return "break"

    def _record_hotkey_action(self, actions):
        """依錄製狀態執行熱鍵動作；同鍵多綁定時：未錄製優先開始，
        錄製中優先停止，其次暫停/繼續，最後保存。350ms 防重複
        （hook 與視窗綁定可能同時觸發，同清單19）。"""
        now = time.monotonic()
        if now - getattr(self, "_last_hotkey_at", 0) < 0.35:
            return None
        self._last_hotkey_at = now
        actions = tuple(actions or ())
        if not self.recording:
            if "start" in actions:
                self._start()
                return "start"
            if "save" in actions:
                self._save_and_close()
                return "save"
            return None
        if "stop" in actions and "start" not in actions:
            self._stop()
            return "stop"
        if "stop" in actions and "start" in actions:
            self._stop()      # 同鍵開始/停止＝舊版 ScrollLock 切換
            return "stop"
        if "pause" in actions or "resume" in actions:
            if self.paused and ("resume" in actions or "pause" in actions):
                self._resume()
                return "resume"
            if not self.paused and "pause" in actions:
                self._pause()
                return "pause"
            return None
        if "save" in actions:
            self._save_and_close()
            return "save"
        if "start" in actions:
            self.status.configure(
                text="已在錄製中，請按停止錄製熱鍵或停止鈕結束。")
        return None

    def _record_hotkey_settings(self):
        """錄製熱鍵自訂窗（STRING 190-194 五動作，HotkeyCapture 擷取）。"""
        win = tk.Toplevel(self)
        win.title("錄製熱鍵設置")
        win.configure(bg=COLOR_BG)
        win.transient(self)
        win.resizable(False, False)
        tk.Label(win, text="點按鈕後按下要綁定的熱鍵，✕ 清除（無熱鍵）。\n"
                           "開始/停止可綁同一鍵切換（預設 ScrollLock）。",
                 font=FONT_SMALL, bg=COLOR_BG, justify="left").grid(
            row=0, column=0, columnspan=2, padx=12, pady=(10, 6),
            sticky="w")
        captures = {}
        for row, (action, label, sid) in enumerate(
                RECORD_HOTKEY_ACTIONS, start=1):
            tk.Label(win, text="%s：" % label, font=FONT,
                     bg=COLOR_BG).grid(row=row, column=0, padx=(12, 4),
                                        pady=3, sticky="e")
            vk, mod = self.record_hotkeys.get(
                action, RECORD_HOTKEY_DEFAULTS[action])
            cap = HotkeyCapture(win, vk, mod, width=16)
            cap.grid(row=row, column=1, padx=(0, 12), pady=3, sticky="w")
            captures[action] = cap
        btns = tk.Frame(win, bg=COLOR_BG)
        btns.grid(row=len(RECORD_HOTKEY_ACTIONS) + 1, column=0,
                  columnspan=2, pady=(8, 10))

        def _reset():
            for action, cap in captures.items():
                cap.set(*RECORD_HOTKEY_DEFAULTS[action])

        def _ok():
            hotkeys = {action: cap.get()
                       for action, cap in captures.items()}
            try:
                self._save_record_hotkeys(hotkeys)
            except Exception as exc:
                messagebox.showerror("錄製熱鍵設置",
                                     "保存失敗：%s" % exc, parent=win)
                return
            if not self.recording:
                self.status.configure(
                    text=self._start_hint() + "\n"
                         "錄製過程中，您可以隨意拖動這個視窗")
                self._set_toolbar_text("紅色按鈕開始錄製")
            else:
                self.status.configure(text="錄製熱鍵已保存。")
            win.destroy()

        ttk.Button(btns, text="恢復預設", command=_reset).pack(
            side="left", padx=4)
        ttk.Button(btns, text="確定", command=_ok).pack(side="left", padx=4)
        ttk.Button(btns, text="取消", command=win.destroy).pack(
            side="left", padx=4)
        win.bind("<Escape>", lambda _e: win.destroy())
        center_window(win, self)
        win.grab_set()
        return win

    def _recorder_tools_menu(self):
        """工具圖示下拉：MENU 159 三勾選 + 保留功能。"""
        menu = tk.Menu(self, tearoff=0, font=FONT)
        # STRING 61902 設置...（選項群組標題推定，disabled 標題項）
        menu.add_command(label="設置...", state="disabled")
        for text, var in (("記錄鍵盤操作", self.opt_key),
                          ("記錄滑鼠點擊", self.opt_mouse),
                          ("記錄滑鼠移動軌跡", self.opt_move),
                          ("記錄延時", self.opt_delay)):
            menu.add_checkbutton(label=text, variable=var)
        menu.add_separator()
        # 清單37B：暫停/繼續（STRING 191/194）＋熱鍵自訂
        menu.add_command(
            label="繼續錄製" if self.paused else "暫停錄製",
            command=self._pause_toggle,
            state="normal" if self.recording else "disabled")
        menu.add_command(label="錄製熱鍵設置...",
                         command=self._record_hotkey_settings)
        menu.add_separator()
        menu.add_command(label="清空", command=self._clear)
        menu.add_command(label="複製腳本", command=self._copy)
        if self.on_done is not None:
            menu.add_command(label="插入到編輯器", command=self._insert)
        menu.add_separator()
        # Recorder.exe STRING 101 / DIALOG 100
        menu.add_command(label="關於 Recorder(&A)...",
                         command=self._recorder_about)
        menu.add_command(label="關閉", command=self._close)
        menu.tk_popup(self.tools_btn.winfo_rootx(),
                      self.tools_btn.winfo_rooty()
                      + self.tools_btn.winfo_height())

    def _recorder_about(self):
        # Recorder DIALOG 100：Recorder，1.0 版 / Copyright (C) 2011
        messagebox.showinfo(
            "關於 Recorder",
            "Recorder，1.0 版\nCopyright (C) 2011", parent=self)

    def _set_toolbar_text(self, text):
        if hasattr(self, "toolbar_status"):
            self.toolbar_status.configure(text=text)

    def _start(self):
        if _InputRecorder is None:
            messagebox.showerror("錄製鍵盤滑鼠動作",
                                 "無法錄製。", parent=self)
            return
        self._events = []
        self._last_time = None
        self.paused = False
        self._pause_started = None
        self._time_offset = 0.0
        self._held_mods = set()
        self._inserted = False  # 重新錄製後保存須再插入（舊版旗標殘留）
        self.text.delete("1.0", "end")
        try:
            self.recorder = _InputRecorder(self._on_event)
            self.recorder.start()
            if getattr(self.recorder, "error", None):
                raise RuntimeError(self.recorder.error)
        except Exception as exc:
            # 清單15C：啟動失敗原留下 recorder 物件與錄製中假象
            try:
                if self.recorder is not None:
                    self.recorder.stop()
            except Exception:
                pass
            self.recorder = None
            self.recording = False
            self.paused = False
            self.pause_btn.configure(state="disabled", text="❚❚")
            messagebox.showerror("錄製鍵盤滑鼠動作",
                                 "啟動錄製失敗：%s" % exc, parent=self)
            return
        self.recording = True
        self.start_btn.configure(state="disabled")
        self.stop_btn.configure(state="normal")
        self.pause_btn.configure(state="normal", text="❚❚")
        _stop_vk, _stop_mod = self.record_hotkeys.get(
            "stop", RECORD_HOTKEY_DEFAULTS["stop"])
        self.status.configure(
            text="請點擊這個按鈕，或者再次按%s鍵停止錄製"
                 % hotkey_display(_stop_vk, _stop_mod) if _stop_vk
            else "錄製中，請點擊停止按鈕停止錄製")
        # 工具列文字錄製中變化無 STRING 證據，「藍色按鈕停止錄製」為推定
        # （對照 DIALOG 167 初始「紅色按鈕開始錄製」+ STRING 61894）
        self._set_toolbar_text("藍色按鈕停止錄製")

    def _stop(self):
        if not self.recording and self.recorder is None \
                and not self._events:
            self.status.configure(
                text="尚未開始錄製，請點擊紅色按鈕開始錄製。")
            return  # 閒置停止原覆寫文字區/狀態像已錄製 0 個動作
        if self.recorder is not None:
            try:
                self.recorder.stop()
            except Exception:
                pass
            self.recorder = None
        self.recording = False
        self.paused = False
        self._pause_started = None
        self.start_btn.configure(state="normal")
        self.stop_btn.configure(state="disabled")
        self.pause_btn.configure(state="disabled", text="❚❚")
        code = self._events_to_code()
        self.text.delete("1.0", "end")
        self.text.insert("1.0", code)
        # STRING 61901 動作數 + 61898 保存/關閉/重新錄製提示原文
        self.status.configure(
            text="%d個動作已錄製\n"
                 "請點擊這個按鈕保存已經錄製的動作並且退出\n"
                 "如果您不想保存，請直接按右上角的“關閉”按鈕。\n"
                 "如果您想重新錄製，請點擊左邊的“開始錄製”按鈕"
                 % len(self._events))
        self._set_toolbar_text("%d個動作已錄製" % len(self._events))  # STRING 61901

    # ------------------------------------------------ 清單37B 暫停/繼續
    def _pause(self):
        """暫停錄製（STRING 191）：hook 續跑但事件丟棄（熱鍵除外）。"""
        if not self.recording or self.paused:
            return False
        self.paused = True
        self._pause_started = time.time()
        self.pause_btn.configure(text="▶")
        self._set_toolbar_text("已暫停錄製")
        self.status.configure(
            text="已暫停錄製（%d個動作），按繼續鈕或繼續錄製熱鍵繼續，"
                 "或按停止鈕結束。" % len(self._events))
        return True

    def _resume(self):
        """繼續錄製（STRING 194）：扣除暫停時長，Delay 不含暫停。"""
        if not self.recording or not self.paused:
            return False
        if self._pause_started is not None:
            self._time_offset += max(0.0, time.time() - self._pause_started)
        self._pause_started = None
        self.paused = False
        self.pause_btn.configure(text="❚❚")
        self._set_toolbar_text("藍色按鈕停止錄製")
        self.status.configure(text="繼續錄製中，按停止鈕或停止錄製熱鍵結束。")
        return True

    def _pause_toggle(self):
        if not self.recording:
            self.status.configure(text="尚未開始錄製，無法暫停。")
            return False
        return self._resume() if self.paused else self._pause()

    def _toggle_record(self, _event=None):
        # STRING 61896/61897：按ScrollLock鍵開始/停止錄製
        # 清單37B：開始/停止熱鍵已自訂離開 ScrollLock 時，此鍵不再
        # 切換（交 _record_hotkey_key/_on_event 依自訂綁定處理）。
        actions = record_hotkey_actions(self.record_hotkeys, 145, 0)
        if not actions:
            return
        self._record_hotkey_action(actions)

    def _save_and_close(self):
        """保存已經錄製的動作，退出錄製模式（STRING 61895）。"""
        if self.recording:
            self._stop()
        code = self.text.get("1.0", "end").strip()
        if not code:
            # 清單15C F10回報：無錄製內容按保存原靜默關窗，
            # 使用者以為已保存腳本；現提示且不關窗（X 仍可關閉）
            self.status.configure(
                text="尚無錄製內容，未保存。請先錄製，或按右上角關閉。")
            return
        try:
            if self.on_done is not None \
                    and not getattr(self, "_inserted", False):
                self.on_done(code + "\n")
                self._inserted = True
            elif self.on_done is None:
                # 無編輯器回呼時保存到剪下板（picker STRING 62132 用語）
                self.clipboard_clear()
                self.clipboard_append(code)
        except Exception as exc:
            self.status.configure(text="保存錄製腳本失敗：%s" % exc)
            return
        self.destroy()

    def _close(self):
        if self.recording:
            self._stop()
        code = self.text.get("1.0", "end").strip()
        if code and not messagebox.askyesno(
                "錄製鍵盤滑鼠動作", "是否保存錄製的腳本資訊？",
                parent=self):
            self.destroy()
            return
        if code and not getattr(self, "_inserted", False):
            if self.on_done is not None:
                self.on_done(code + "\n")
            else:
                # 無編輯器回呼時「保存」改複製到剪下板，不遺失錄製
                self.clipboard_clear(); self.clipboard_append(code)
        self.destroy()

    def _clear(self):
        if self.recording:
            # 舊版錄製中清空把狀態打回「開始錄製」但 hook 還在錄，
            # 後續事件又冒出來，狀態與實際不一致
            self._events = []
            self.text.delete("1.0", "end")
            self.status.configure(
                text="已清空已錄製動作，%s，"
                     "按停止錄製熱鍵或停止鈕結束。"
                     % ("仍在暫停中" if self.paused else "仍在錄製中"))
            return
        if (self._events or self.text.get("1.0", "end").strip()) and \
                not messagebox.askyesno(
                    "錄製鍵盤滑鼠動作", "刪除選定的動作，您確認嗎？",
                    parent=self):   # main STRING 116
            return
        self.text.delete("1.0", "end")
        self._events = []
        self.status.configure(
            text=self._start_hint() + "\n"
                 "錄製過程中，您可以隨意拖動這個視窗")
        self._set_toolbar_text("紅色按鈕開始錄製")  # DIALOG 167

    def _copy(self):
        if self.recording:
            self.status.configure(
                text="錄製中，請先停止錄製再複製。")
            return
        code = self.text.get("1.0", "end").strip()
        if not code:
            self.status.configure(text=self._start_hint())
            return
        self.clipboard_clear()
        self.clipboard_append(code)
        self.status.configure(text="已複製腳本到剪下板。")

    def _insert(self):
        if self.recording:
            self.status.configure(
                text="錄製中，請先停止錄製再插入。")
            return
        code = self.text.get("1.0", "end").strip()
        if not code:
            self.status.configure(text=self._start_hint())
            return
        if self.on_done:
            self.on_done(code + "\n")
            self._inserted = True
            self.status.configure(text="已插入腳本到編輯器。")
        else:
            # 無編輯器回呼時舊版按插入完全沒反應；比照保存改複製
            self.clipboard_clear()
            self.clipboard_append(code)
            self._inserted = True
            self.status.configure(text="已複製腳本到剪下板。")

    def _on_event(self, event):
        # hook 執行緒呼叫：只收集事件，停止時在主執行緒轉換
        import time
        if not isinstance(event, dict):
            return  # 異常事件原 dict(event) 在 hook 執行緒崩潰
        event = dict(event)
        event.setdefault("time", time.time())
        # 清單19：錄製中按 ScrollLock 停止（STRING 61897），由 hook
        # 事件切回主執行緒；熱鍵本身不錄入。Esc 不攔截（照常錄成
        # KeyPress "Esc"），除非使用者把錄製熱鍵自訂為 Esc。
        # 清單37B：泛化為自訂錄製熱鍵（暫停/繼續/停止/保存）；
        # 修飾鍵狀態由 hook 事件追蹤，組合鍵亦可命中。暫停期間
        # 一般事件丟棄，只放行熱鍵。
        kind = event.get("type")
        vk = _safe_int(event.get("vk", event.get("key", 0)), 0) \
            if kind in ("key_down", "key_up") else 0
        if kind == "key_down" and vk in (16, 17, 18, 160, 161, 162,
                                         163, 164, 165):
            self._held_mods.add(vk)
        elif kind == "key_up":
            self._held_mods.discard(vk)
        if kind == "key_down" and vk:
            mod = ((4 if self._held_mods & {16, 160, 161} else 0)
                   | (2 if self._held_mods & {17, 162, 163} else 0)
                   | (1 if self._held_mods & {18, 164, 165} else 0))
            # 主鍵本身是修飾鍵時不把自己算進組合
            if vk in (16, 160, 161):
                mod &= ~4
            elif vk in (17, 162, 163):
                mod &= ~2
            elif vk in (18, 164, 165):
                mod &= ~1
            actions = record_hotkey_actions(self.record_hotkeys, vk, mod)
            if actions:
                # 組合鍵的修飾鍵按下事件已先錄入，移除尾端未放開者，
                # 免轉碼多出 KeyPress "Ctrl" 之類殘留
                while self._events and \
                        self._events[-1].get("type") == "key_down" and \
                        _safe_int(self._events[-1].get(
                            "vk", self._events[-1].get("key", 0)), 0) \
                        in self._held_mods:
                    self._events.pop()
                try:
                    self.after(0, lambda a=actions:
                               self._record_hotkey_action(a))
                except Exception:
                    pass
                return
        if self.paused:
            return        # 暫停中不錄入（熱鍵已在上方處理）
        if isinstance(event.get("time"), (int, float)):
            event["time"] = event["time"] - self._time_offset
        self._events.append(event)

    def _events_to_code(self):
        _hotkey_vks = record_hotkey_vks(
            getattr(self, "record_hotkeys", RECORD_HOTKEY_DEFAULTS))
        lines = []
        last_time = None
        pending_move = None
        mouse_down = {}
        key_down = {}
        last_click = None  # (time, button, x, y)

        def emit_delay(t):
            nonlocal last_time
            if self.opt_delay.get() and last_time is not None and t is not None:
                ms = int((t - last_time) * 1000)
                if ms >= 50:
                    lines.append("Delay %d" % ms)
            if t is not None:
                last_time = t

        def flush_move():
            nonlocal pending_move
            if pending_move is not None and self.opt_move.get():
                _line = "MoveTo %d, %d" % pending_move
                if not lines or lines[-1] != _line:
                    lines.append(_line)
            pending_move = None

        for ev in self._events:
            if not isinstance(ev, dict):
                continue  # 清單15C：異常事件原 ev.get 崩潰整段轉換
            kind = ev.get("type")
            t = ev.get("time")
            if not isinstance(t, (int, float)) or isinstance(t, bool) \
                    or t != t or abs(t) == float("inf"):
                t = None
            x, y = _safe_int(ev.get("x", 0)), _safe_int(ev.get("y", 0))
            button = str(ev.get("button", "left")).lower()
            if kind == "mouse_move":
                pending_move = (x, y)
                # MENU 159 記錄滑鼠移動軌跡：逐點輸出 MoveTo（去重）
                if self.opt_move.get():
                    _line = "MoveTo %d, %d" % (x, y)
                    if not lines or lines[-1] != _line:
                        emit_delay(t)
                        lines.append(_line)
            elif kind == "mouse_down" and self.opt_mouse.get():
                mouse_down[button] = (t, x, y)
            elif kind == "mouse_up" and self.opt_mouse.get():
                down = mouse_down.pop(button, None)
                flush_move()
                emit_delay(t)
                if button in ("x1", "x2"):
                    # 側鍵無對應基本命令，保留註釋不假裝左鍵
                    lines.append("// 滑鼠側鍵 %s (%d, %d)" % (button, x, y))
                    continue
                if down and (abs(x - down[1]) > 5 or abs(y - down[2]) > 5):
                    # 拖曳：按下點 Down、終點 MoveTo、Up（舊版當點擊）
                    _dc = {"left": "LeftDown", "right": "RightDown",
                           "middle": "MiddleDown"}.get(button, "LeftDown")
                    lines.append("MoveTo %d, %d" % (down[1], down[2]))
                    lines.append("%s 1" % _dc)
                    if t is not None and down[0] is not None and self.opt_delay.get():
                        _ms = int((t - down[0]) * 1000)
                        if _ms >= 50:
                            lines.append("Delay %d" % _ms)
                    lines.append("MoveTo %d, %d" % (x, y))
                    lines.append("%s 1" % _dc.replace("Down", "Up"))
                    last_click = None
                    continue
                lines.append("MoveTo %d, %d" % (x, y))
                cmd = {"left": "LeftClick", "right": "RightClick",
                       "middle": "MiddleClick"}.get(button, "LeftClick")
                if (button == "left" and last_click and t is not None
                        and last_click[0] is not None
                        and t - last_click[0] < 0.4
                        and abs(x - last_click[2]) < 5 and abs(y - last_click[3]) < 5):
                    if lines and lines[-1].startswith("MoveTo"):
                        lines.pop()
                    # 把上一個 LeftClick 改成雙擊
                    for i in range(len(lines) - 1, -1, -1):
                        if lines[i] == "LeftClick 1":
                            lines[i] = "LeftDoubleClick 1"
                            break
                    last_click = None
                else:
                    if down and t is not None and down[0] is not None and t - down[0] > 0.6:
                        down_cmd = {"left": "LeftDown", "right": "RightDown",
                                    "middle": "MiddleDown"}.get(button, "LeftDown")
                        up_cmd = down_cmd.replace("Down", "Up")
                        lines.append("%s 1" % down_cmd)
                        lines.append("Delay %d" % int((t - down[0]) * 1000))
                        lines.append("%s 1" % up_cmd)
                    else:
                        lines.append("%s 1" % cmd)
                    last_click = (t, button, x, y)
            elif kind in ("wheel", "hwheel") and self.opt_mouse.get():
                flush_move()
                emit_delay(t)
                amount = _safe_int(ev.get("delta", ev.get("amount", 1)), 1)
                if kind == "hwheel":
                    lines.append("// 水平滾輪 %d 格" % amount)
                elif amount:
                    lines.append("MouseWheel %d" % amount)  # 保留格數（舊版壓成 ±1）
            elif kind == "key_down" and self.opt_key.get():
                vk = _safe_int(ev.get("vk", ev.get("key", 0)), 0)
                if vk in _hotkey_vks:
                    continue  # 錄製熱鍵本身不錄入腳本（清單37B）
                if vk and vk not in key_down:
                    key_down[vk] = t
            elif kind == "key_up" and self.opt_key.get():
                vk = _safe_int(ev.get("vk", ev.get("key", 0)), 0)
                if vk in _hotkey_vks:
                    continue
                if vk:
                    flush_move()
                    emit_delay(t)
                    _name = ('"%s"' % vk_display(vk)
                             if vk_display(vk) != "鍵%d" % vk else str(vk))
                    _down_t = key_down.pop(vk, None)
                    if (_down_t is not None and t is not None
                            and t - _down_t > 0.6):
                        # 長按：KeyDown/Delay/KeyUp（舊版壓成 KeyPress）
                        lines.append("KeyDown %s, 1" % _name)
                        lines.append("Delay %d" % int((t - _down_t) * 1000))
                        lines.append("KeyUp %s, 1" % _name)
                    else:
                        lines.append("KeyPress %s, 1" % _name)
        flush_move()
        # 停止錄製時還按著的鍵/滑鼠：舊版 down 未等到 up 整個動作
        # 消失；補輸出 Down（腳本自行配對 Up，推定）
        for _btn in sorted(mouse_down):
            _t, _x, _y = mouse_down[_btn]
            if _btn in ("x1", "x2"):
                lines.append("// 滑鼠側鍵 %s 按下未放開 (%d, %d)"
                             % (_btn, _x, _y))
                continue
            _dc = {"left": "LeftDown", "right": "RightDown",
                   "middle": "MiddleDown"}.get(_btn, "LeftDown")
            lines.append("MoveTo %d, %d" % (_x, _y))
            lines.append("%s 1" % _dc)
        for _vk in sorted(key_down):
            _name = ('"%s"' % vk_display(_vk)
                     if vk_display(_vk) != "鍵%d" % _vk else str(_vk))
            lines.append("KeyDown %s, 1" % _name)
        if not lines:
            return ""
        # STRING 61899/61900 錄製內容起訖標記
        return ("'==========以下是按鍵精靈錄製的內容==========\n"
                + "\n".join(lines)
                + "\n'==========以上是按鍵精靈錄製的內容==========\n")


# ---------------------------------------------------------------- 簡單遊 qmn
# 清單33 證據（evidence33_qmn_shield.md，靜態分析未執行原版）：
# - STRING 32885「把您的腳本加密後形成qmn格式的檔。簡單游平臺作者
#   專用功能。\n簡單遊腳本」；62128 需導入作者授權證書（後臺下載）、
#   62130「請選擇簡單游作者授權檔」、62131 導入成功、62129 生成成功
#   詢問開資料夾、62160「出現問題，加密不成功。」
# - 製作鏈（未保護區）：handler 0x42d130 先保存/編譯檢查
#   0x42de90(1,1,1)，再 0x48aa70：編譯 0x4b4b70(1) 成功後把編譯
#   產物檔 CopyFileA 複製為 <腳本路徑>.qmn、SetFileAttributesA
#   0x20，STRING 62129 詢問後 ShellExecute explorer /select。
#   即 .qmn 本體是編譯器產出的加密檔，複製步驟本身不加密。
# - 全目錄 184 檔無 .qmn/證書樣本；主程式無 Crypt*/BCrypt/Cert*
#   匯入（ADVAPI32 僅註冊表/服務），.qmn 字串唯一 xref 在上述
#   複製函式，62128/62130/62131 無未保護區 push（證書導入與加密
#   本體疑在 VMProtect 區，推定）。主程式另有 Blowfish 核心
#   （P-array/S-box 常數證實）與 MIRACL ECC 字串群，但與 qmn 的
#   連結無證據，不得宣稱 qmn 用 Blowfish/ECC。
# - 免費開源定位：不繞授權證書、不解原版 qmn。Step13N 降級實作
#   「我們的 .qmn」：zip 封裝（manifest.json＋腳本.Q＋說明.txt＋
#   可選 attachments/），供本復刻版之間分享。與原版不互通、未加密。
QMN_FORMAT = "qm-qmn-clone"
QMN_VERSION = 1
QMN_ORIGINAL_EVIDENCE = {
    "tooltip_32885": "把您的腳本加密後形成qmn格式的檔。簡單游平臺"
                     "作者專用功能。",
    "cert_62128": "使用這個功能需要導入簡單游作者的授權證書，"
                  "是否立刻導入？",
    "cert_pick_62130": "請選擇簡單游作者授權檔",
    "cert_ok_62131": "成功導入授權檔！您已經可以使用加密簡單遊"
                     "腳本的功能。",
    "success_62129": "成功生成簡單遊加密腳本(qmn格式)，是否打開"
                     "腳本所在資料夾？",
    "fail_62160": "出現問題，加密不成功。",
    "make_chain_va": (0x42D130, 0x42DE90, 0x48AA70, 0x4B4B70),
    "sample": "無 .qmn/證書樣本（184 檔全掃）",
    "format": "未解（加密本體疑在 VMProtect 區，推定）",
    "compatible": False,
}


def inspect_qmn(qmn_path):
    """分類 .qmn 檔（只讀檔頭/zip 目錄，不解密、不繞授權）。

    回 dict：kind = replica（本復刻封裝）/ zip_other（zip 但非
    本格式）/ non_zip_unknown（非 zip，可能是原版加密 qmn 或
    其他檔，無法證實）/ missing。原版 qmn 無樣本、無已知檔頭，
    不得把 non_zip_unknown 宣稱為原版 qmn。"""
    if not os.path.isfile(qmn_path):
        return {"kind": "missing", "path": str(qmn_path),
                "compatible_with_original_qmn": False}
    if not zipfile.is_zipfile(qmn_path):
        return {"kind": "non_zip_unknown", "path": str(qmn_path),
                "size": os.path.getsize(qmn_path),
                "compatible_with_original_qmn": False,
                "note": "非本復刻 zip 封裝；可能是原版加密 qmn，"
                        "無樣本無法證實，本版不解密"}
    try:
        with zipfile.ZipFile(qmn_path) as zf:
            names = zf.namelist()
            if "manifest.json" in names:
                import json as _json
                manifest = _json.loads(
                    zf.read("manifest.json").decode("utf-8"))
                if isinstance(manifest, dict) and \
                        manifest.get("format") == QMN_FORMAT:
                    return {"kind": "replica", "path": str(qmn_path),
                            "manifest": manifest, "entries": names,
                            "compatible_with_original_qmn": False}
            return {"kind": "zip_other", "path": str(qmn_path),
                    "entries": names,
                    "compatible_with_original_qmn": False}
    except Exception as exc:
        return {"kind": "zip_other", "path": str(qmn_path),
                "error": str(exc),
                "compatible_with_original_qmn": False}
_QMN_README = (
    "簡單遊腳本封裝（.qmn）— 按鍵精靈9 Python 復刻版自有格式\n"
    "========================================================\n"
    "內容：manifest.json（封裝資訊）、腳本.Q（腳本本體）、\n"
    "attachments/（附件，若有）。\n"
    "匯入方式：在本復刻版以 qm_tools.import_qmn(本檔, 目標資料夾) 匯入，\n"
    "或直接解壓縮取出腳本.Q 使用。\n"
    "注意：原版簡單遊 qmn 為加密格式（STRING 32885），格式無證據；\n"
    "本封裝與原版不互通、未加密，請勿當作原版 qmn 散佈。\n")


def export_qmn(script, out_path, name=None, attachments=None,
               description_text=None):
    """匯出我們的 .qmn（zip＋腳本＋說明），回傳 out_path。

    script 可為 .Q 路徑或 QScript 物件（同 make_package 條目讀法）；
    attachments 為 {檔名: bytes 或檔案路徑} 或路徑清單（可選）。
    與原版簡單遊 qmn 不互通、未加密（見上方說明）。
    """
    import json as _json
    from datetime import datetime as _dt
    display, data = _read_script_entry(script)
    display = str(name or display or "腳本")
    manifest = {
        "format": QMN_FORMAT,
        "version": QMN_VERSION,
        "name": display,
        "script": "腳本.Q",
        "created": _dt.now().strftime("%Y-%m-%d %H:%M:%S"),
        "description": str(description_text or ""),
        "compatible_with_original_qmn": False,
        "note": "按鍵精靈9 Python 復刻版自有封裝，與原版簡單遊 qmn "
                "不互通、未加密",
        "original_qmn_evidence": "原版需作者授權證書、加密格式未解"
                                 "（清單33）；本封裝不冒充原版",
    }
    items = {}
    if attachments:
        if isinstance(attachments, (str, bytes)):
            raise ValueError("附件須為 {檔名: 內容/路徑} 或路徑清單")
        pairs = attachments.items() if isinstance(attachments, dict) \
            else [(os.path.basename(str(a)), a) for a in attachments]
        for fname, payload in pairs:
            safe = os.path.basename(str(fname))
            if not safe:
                continue
            if safe in items:
                # 同名附件不靜默覆蓋：加序號保留兩份
                _stem, _ext = os.path.splitext(safe)
                _n = 2
                while "%s_%d%s" % (_stem, _n, _ext) in items:
                    _n += 1
                safe = "%s_%d%s" % (_stem, _n, _ext)
            if os.path.splitext(safe)[1].lower() in (
                    ".exe", ".com", ".bat", ".cmd", ".scr", ".msi"):
                # STRING 61984 可執行附件不可作腳本附件（副檔名推定）
                raise ValueError("不能把可執行程式作為腳本附件：%s" % safe)
            if isinstance(payload, (bytes, bytearray)):
                items[safe] = bytes(payload)
            elif not os.path.isfile(str(payload)):
                raise FileNotFoundError("找不到附件檔案：%s" % payload)
            else:
                with open(str(payload), "rb") as fh:
                    items[safe] = fh.read()
    manifest["attachments"] = sorted(items)
    if not out_path or os.path.isdir(str(out_path)):
        raise ValueError("qmn 輸出路徑不合法：%s" % out_path)
    parent = os.path.dirname(os.path.abspath(out_path))
    os.makedirs(parent, exist_ok=True)
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("manifest.json",
                    _json.dumps(manifest, ensure_ascii=False, indent=2))
        zf.writestr("腳本.Q", data)
        zf.writestr("說明.txt", _QMN_README)
        for fname in sorted(items):
            zf.writestr("attachments/" + fname, items[fname])
    return out_path


def import_qmn(qmn_path, dest_dir):
    """匯入我們的 .qmn 到 dest_dir，回傳資訊 dict。

    回傳 {"name","script_path","attachments":[路徑...],"manifest"}。
    非本復刻格式（含原版加密 qmn）明確報 ValueError，不假裝能解；
    解壓做路徑穿越（zip-slip）防護，附件只取檔名部分。
    """
    import json as _json
    if not os.path.isfile(qmn_path):
        raise FileNotFoundError("找不到 qmn 檔案：%s" % qmn_path)
    if not zipfile.is_zipfile(qmn_path):
        raise ValueError(
            "這不是本復刻版的 .qmn 封裝（可能是原版簡單遊加密 qmn，"
            "無樣本無法證實；本版不解密、不繞授權證書，無法匯入）：%s"
            % qmn_path)
    with zipfile.ZipFile(qmn_path) as zf:
        names = zf.namelist()
        if "manifest.json" not in names:
            raise ValueError(
                "qmn 封裝缺少 manifest.json，不是本復刻版格式"
                "（與原版簡單遊 qmn 不互通）：%s" % qmn_path)
        try:
            manifest = _json.loads(zf.read("manifest.json").decode("utf-8"))
        except Exception as exc:
            raise ValueError("qmn manifest.json 解析失敗：%s" % exc)
        if not isinstance(manifest, dict) or \
                manifest.get("format") != QMN_FORMAT:
            raise ValueError(
                "qmn 格式標記不符（%s），不是本復刻版封裝，"
                "與原版簡單遊 qmn 不互通" % manifest.get("format")
                if isinstance(manifest, dict) else "qmn manifest 格式錯誤")
        # 清單15C：zip bomb 檢查原在寫出腳本後才做，拒絕時已留檔
        if sum(zf.getinfo(n).file_size for n in names) > 200 * 1024 * 1024:
            raise ValueError("qmn 封裝解壓後過大（>200MB），拒絕匯入")
        script_entry = str(manifest.get("script") or "腳本.Q")
        if script_entry not in names:
            # 相容 manifest 寫子路徑/只寫檔名兩種形式
            _base = os.path.basename(script_entry)
            _match = [n for n in names if os.path.basename(n) == _base]
            if not _match:
                raise ValueError("qmn 封裝缺少腳本檔 %s" % script_entry)
            script_entry = _match[0]
        os.makedirs(dest_dir, exist_ok=True)
        display = _elf_safe_name(manifest.get("name") or "腳本")
        script_path = os.path.join(dest_dir, display + ".Q")
        with open(script_path, "wb") as fh:
            fh.write(zf.read(script_entry))
        extracted = []
        _seen_attach = set()
        for entry in names:
            if not entry.startswith("attachments/") or entry.endswith("/"):
                continue
            safe = os.path.basename(entry)
            if not safe:
                continue
            if os.path.splitext(safe)[1].lower() in (
                    ".exe", ".com", ".bat", ".cmd", ".scr", ".msi"):
                continue  # 可執行附件不解出（STRING 61984，推定清單）
            if safe in _seen_attach:
                # 同名附件原靜默丟棄第二份；加序號保留（同匯出慣例）
                _stem, _ext = os.path.splitext(safe)
                _n = 2
                while "%s_%d%s" % (_stem, _n, _ext) in _seen_attach:
                    _n += 1
                safe = "%s_%d%s" % (_stem, _n, _ext)
            _seen_attach.add(safe)
            target = os.path.join(dest_dir, "attachments", safe)
            os.makedirs(os.path.dirname(target), exist_ok=True)
            with open(target, "wb") as fh:
                fh.write(zf.read(entry))
            extracted.append(target)
    return {"name": manifest.get("name", display),
            "script_path": script_path,
            "attachments": extracted,
            "manifest": manifest}


# ---------------------------------------------------------------- 製作小精靈
# DIALOG 351 製作按鍵小精靈 / 352 基本資訊（多腳本清單＋增加/移除/移除所有/
# 上移/下移、啟動後過 N 秒自動執行上面選中的腳本、默認中止熱鍵 F12、
# 使用說明、歷史記錄添加/刪除）/ 353 更多設置。
# Step13J：打包鏈補齊——多腳本全入包（scripts/01_*.Q…，另留舊版相容的
# 腳本.Q＝選中腳本）、選中序號/自動執行開關/歷史版本/icon/更多設置全寫入
# 小精靈.ini 供 qm_runner 讀取；產出優先 PyInstaller 單一 exe（見
# build_elf_package），無 PyInstaller 時產 zip＋build_elf.bat 一行指令。
# 誠實註記：原版是原生小 exe；我們靠 PyInstaller，體積大（數十 MB）且
# 必須在 Windows 上打包才產得出 Windows .exe，Linux 打包只會產 Linux 執行檔。
_PACKAGE_FILES = ["qm_runner.py", "qm_engine.py", "qm_win32.py", "qm_plugins.py",
                  "qm_script.py", "qm_tools.py", "qm_commands.py",
                  "qm_translate.py", "qm_designer.py", "qm_help.py",
                  "qm_icons.py"]


def _elf_safe_name(name, fallback="小精靈"):
    """檔名安全化：去掉路徑分隔/引號/%（bat 變數）等危險字元。"""
    text = str(name or "").strip()
    text = re.sub(r'[\\/:*?"<>|%\r\n]+', "_", text).strip(" .")
    # 清單7：Windows 保留裝置名（CON/PRN/AUX/NUL/COM1-9/LPT1-9）
    # 原原樣回傳，作小精靈檔名在 Windows 無法建立；加底線後綴。
    # 另限制長度避免超過 Windows 路徑檔名上限（推定 100 字）。
    # CON.txt/COM1.txt 在 Windows 同樣是保留裝置名（原只擋無副檔名）
    _stem = text.split(".", 1)[0]
    if _stem.upper() in ("CON", "PRN", "AUX", "NUL") or \
            re.fullmatch(r"(?i)(COM|LPT)[1-9]", _stem):
        text = _stem + "_" + text[len(_stem):]
    return text[:100].strip(" .") or fallback


def package_history_add(values):
    """歷史記錄「添加」：新版本號＝現有最大值＋1（DIALOG 352）。回傳 (清單, 新值)。"""
    if isinstance(values, (str, bytes)) or not isinstance(
            values, (list, tuple)):
        values = [values] if values else ["1"]
    values = [str(v) for v in values] or ["1"]
    try:
        nxt = str(max(int(float(v)) for v in values) + 1)
    except (TypeError, ValueError):
        nxt = str(len(values) + 1)
    return values + [nxt], nxt


def package_history_delete(values, current):
    """歷史記錄「刪除」：至少保留一筆。回傳 (清單, 目前值)。"""
    if isinstance(values, (str, bytes)) or not isinstance(
            values, (list, tuple)):
        values = [values] if values else ["1"]
    values = [str(v) for v in values] or ["1"]
    current = str(current)
    if current in values and len(values) > 1:
        values.remove(current)
        current = values[-1]
    return values, current


def pyinstaller_available():
    """環境是否有 PyInstaller（只檢查、不安裝）。"""
    import importlib.util
    import shutil
    return bool(shutil.which("pyinstaller")
                or importlib.util.find_spec("PyInstaller") is not None)


def elf_pyinstaller_command(name, icon="elf.ico", python="python",
                            distpath=None, workpath=None):
    """PyInstaller 單檔 exe 指令（list 形式；bat 版見 build_elf_bat_text）。"""
    cmd = [python, "-m", "PyInstaller", "--noconfirm", "--onefile",
           "--windowed", "--name", _elf_safe_name(name)]
    if icon:
        cmd += ["--icon", icon]
    for data, dest in (("scripts", "scripts"), ("小精靈.ini", "."),
                       ("腳本.Q", "."), ("image", "image"),
                       ("使用說明.txt", ".")):
        cmd += ["--add-data", "%s%s%s" % (data, os.pathsep, dest)]
    for mod in ("qm_engine", "qm_win32", "qm_plugins", "qm_script",
                "qm_tools", "qm_commands", "qm_translate", "qm_designer",
                "qm_help", "qm_icons"):
        cmd += ["--hidden-import", mod]
    if distpath:
        cmd += ["--distpath", distpath]
    if workpath:
        cmd += ["--workpath", workpath, "--specpath", workpath]
    cmd.append("qm_runner.py")
    return cmd


def build_elf_bat_text(name):
    """build_elf.bat 內容：Windows 上雙擊/一行指令產單一 exe。

    指令本體一行（python -m PyInstaller …），前後僅切目錄與提示；
    沒裝 PyInstaller 時提示 pip install，不擅自安裝。"""
    safe = _elf_safe_name(name)
    # bat 內 --add-data 分隔符固定為 Windows 的 ;
    datas = " ".join('--add-data "%s;%s"' % (d, dest) for d, dest in (
        ("scripts", "scripts"), ("小精靈.ini", "."), ("腳本.Q", "."),
        ("image", "image"), ("使用說明.txt", ".")))
    hidden = " ".join("--hidden-import %s" % m for m in (
        "qm_engine", "qm_win32", "qm_plugins", "qm_script", "qm_tools",
        "qm_commands", "qm_translate", "qm_designer", "qm_help", "qm_icons"))
    lines = [
        "@echo off",
        "chcp 65001 >nul",
        "cd /d %~dp0",
        "rem 產出單一 exe（需 Windows + Python 3；未裝 PyInstaller 先執行："
        "python -m pip install pyinstaller）",
        'python -m PyInstaller --noconfirm --onefile --windowed '
        '--name "%s" --icon elf.ico %s %s qm_runner.py' % (safe, datas, hidden),
        "echo 完成：dist\\%s.exe（PyInstaller 單檔，體積較原版原生小精靈大）"
        % safe,
        "pause",
    ]
    return "\r\n".join(lines) + "\r\n"


def _read_script_entry(entry):
    """讀一個腳本條目（.Q 路徑或 QScript 物件）→ (顯示名, bytes)。"""
    if isinstance(entry, str):
        if not os.path.isfile(entry):
            raise FileNotFoundError("#1015：沒有找到腳本檔案！%s" % entry)
        with open(entry, "rb") as fh:
            data = fh.read()
        return os.path.splitext(os.path.basename(entry))[0], data
    if entry is None or isinstance(entry, (int, float, bytes, list, dict)):
        raise ValueError("腳本條目不合法：%r" % (entry,))
    display = getattr(entry, "description", None) or "腳本"
    # QScript 物件一律以目前內容封裝（含未存編輯/附件變更）；
    # 舊版有 path 就讀磁碟舊檔，小精靈打包到舊版腳本
    if not hasattr(entry, "script"):
        path = getattr(entry, "path", None)
        if path and os.path.isfile(path):
            with open(path, "rb") as fh:
                return display, fh.read()
    import tempfile
    try:
        from qm_script import save_q
    except Exception as exc:
        raise RuntimeError("qm_script 未載入，無法封裝未存檔腳本：%s" % exc)
    fd, tmp = tempfile.mkstemp(suffix=".Q")
    os.close(fd)
    try:
        save_q(entry, tmp)
        with open(tmp, "rb") as fh:
            return display, fh.read()
    finally:
        os.unlink(tmp)


def _elf_script_general(data):
    """解析 .Q [General]（打包用）：回傳 (dict, text, encoding)。"""
    text, enc = None, "utf-8"
    for cand in ("utf-8-sig", "cp950", "gb18030"):
        try:
            text, enc = data.decode(cand), cand
            break
        except Exception:
            continue
    if text is None:
        text, enc = data.decode("utf-8", "replace"), "utf-8"
    general, section = {}, None
    for line in text.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        m = re.match(r"^\s*\[([^\]]+)\]\s*$", line)
        if m:
            section = m.group(1).strip().lower()
            continue
        if section == "general" and "=" in line:
            k, v = line.split("=", 1)
            general[k.strip()] = v.strip()
    return general, text, enc


def _elf_enable_script(data):
    """清單60：小精靈內腳本副本強制 Enable=1（不改來源檔）。

    範例/我的腳本1 出廠 Enable=0 防主視窗誤啟動；打包進小精靈是
    作者明確選中，副本仍 Enable=0 會讓部分路徑按 F10 沒反應。
    無 [General] 時補上預設啟動 F10/中止 F12。"""
    _general, text, enc = _elf_script_general(data)
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    section, gen_at, enable_at, begin_at = None, None, None, None
    for i, line in enumerate(lines):
        m = re.match(r"^\s*\[([^\]]+)\]\s*$", line)
        if m:
            section = m.group(1).strip().lower()
            if section == "general":
                gen_at = i
            continue
        if section == "general" and "=" in line:
            key = line.split("=", 1)[0].strip().lower()
            if key == "enable":
                enable_at = i
            elif key == "beginhotkey":
                begin_at = i
    if gen_at is None:
        lines = ["[General]", "BeginHotkey=121", "BeginHotkeyMod=0",
                 "StopHotkey=123", "StopHotkeyMod=0", "Enable=1", ""] + lines
    else:
        if enable_at is None:
            lines.insert(gen_at + 1, "Enable=1")
        else:
            lines[enable_at] = "Enable=1"
        if begin_at is None:
            lines.insert(gen_at + 1, "BeginHotkey=121")
    return "\n".join(lines).encode(enc if enc != "utf-8-sig" else "utf-8")


def make_package(qscript, out_zip, name=None, description_text=None,
                 include_ui=True, auto_run_seconds=0,
                 stop_hotkey=123, stop_hotkey_mod=0,
                 scripts=None, selected_index=0, auto_run_enabled=None,
                 history_version="1", history_versions=None,
                 icon_file=None, tray_icon_file=None, elf_title=None,
                 elf_type=None, build_mode="zip", extra_settings=None,
                 background_image=None):
    """把腳本（可多個）與引擎檔案打包成小精靈 zip，回傳 out_zip 路徑。

    qscript 可為單一 .Q 路徑/QScript，或 list/tuple 多腳本；亦可用
    scripts=[...] 明確給多腳本清單（順序即製作對話框列表順序，
    selected_index 為「上面選中的腳本」，自動執行跑它）。
    auto_run_enabled=None 時沿用舊語意（秒數>0 才自動執行）；明確給
    True 時 0 秒＝啟動後立即執行。zip 內含 build_elf.bat，Windows 上
    一行指令可再產單一 exe（build_elf_package 則直接產 exe）。
    """
    base_dir = os.path.dirname(os.path.abspath(__file__))
    entries = list(scripts) if scripts is not None else (
        list(qscript) if isinstance(qscript, (list, tuple)) else [qscript])
    entries = [e for e in entries if e not in (None, "")]
    if not entries:
        raise ValueError("製作小精靈至少需要一個腳本。")
    if len(entries) > 100:
        # STRING 62326；對話框已詢問截斷至前100，直接呼叫則明確報錯
        raise ValueError("製作小精靈的腳本不能超過100個")
    selected = _safe_int(selected_index, 0)
    selected = min(max(selected, 0), len(entries) - 1)
    # 自動執行秒數上限 3600（DIALOG 352 製作驗證，清單14b 第29項）
    auto_secs = min(3600, max(0, _safe_int(auto_run_seconds, 0)))
    auto_enabled = (auto_secs > 0) if auto_run_enabled is None \
        else bool(auto_run_enabled)
    if isinstance(history_versions, (str, bytes)):
        history_versions = [history_versions]
    hist_values = [str(v) for v in (history_versions or [])] or \
        [str(history_version or "1")]
    # 清單15C：extra_settings 不可序列化原在 zip 寫一半才崩潰留壞包；
    # 開包前先驗證
    import json as _json_pre
    try:
        _json_pre.dumps(extra_settings or {}, ensure_ascii=False)
    except (TypeError, ValueError) as exc:
        raise ValueError("更多設置不可序列化：%s" % exc)
    if not out_zip or os.path.isdir(str(out_zip)):
        raise ValueError("小精靈輸出路徑不合法：%s" % out_zip)
    if str(history_version or "1") not in hist_values:
        hist_values.append(str(history_version or "1"))
    # 清單44：型別/試用/留言/廣告條先正規化再開包，非法試用值
    # 不留半成品 zip。TrialTime 單位分鐘僅弱推定（evidence44）；
    # support_trial 原版為後臺試用註冊碼開關，本版另以作者填的
    # trial_time 啟用本機計時，勾選但 0 分鐘只記錄開關不計時。
    _extra = dict(extra_settings or {})
    _elf_type = normalize_elf_type(elf_type)
    _trial_raw = _extra.get("trial_time", _extra.get("TrialTime", 0))
    if isinstance(_trial_raw, bool):
        raise ValueError("設置的試用時間不正確！")  # STRING 62034
    try:
        _trial = int(float(_trial_raw))
    except (TypeError, ValueError, OverflowError):
        raise ValueError("設置的試用時間不正確！")
    if _trial < 0:
        raise ValueError("設置的試用時間不正確！")
    _support_trial = truthy_setting(_extra.get("support_trial")) or _trial > 0
    _show_message = truthy_setting(
        _extra.get("show_message_page", _extra.get("ShowMessagePage")))
    _user_banner = str(_extra.get("ad_banner") or _extra.get("UserBanner")
                       or _extra.get("user_banner") or "").strip()
    _elf_number = str(_extra.get("elf_number") or _extra.get("commerce_id")
                      or _extra.get("MMID") or "").strip()
    _extra.update({"support_trial": 1 if _support_trial else 0,
                   "trial_time": _trial,
                   "show_message_page": 1 if _show_message else 0,
                   "ad_banner": _user_banner,
                   "UserBanner": _user_banner,
                   "elf_number": _elf_number})

    read = [(disp, _elf_enable_script(data))
            for disp, data in (_read_script_entry(e) for e in entries)]
    _sel_general = _elf_script_general(read[selected][1])[0]
    description = name or read[selected][0] or "小精靈"
    elf_name = _elf_safe_name(description)
    script_arcs = []
    for i, (display, _data) in enumerate(read):
        arc = "scripts/%02d_%s.Q" % (i + 1, _elf_safe_name(display, "腳本"))
        script_arcs.append((display, arc))

    # icon：自訂優先，缺/不存在退回原版小精靈 icon 組 native/elf.ico
    # （模板【免費型】.mt9 GRPICON 128 提取，清單27；更多設置
    # 「設置軟體圖示」）
    def _icon_bytes(path, fallback_name):
        for cand in (path, os.path.join(base_dir, fallback_name),
                     os.path.join(base_dir, "app.ico")):
            if cand and os.path.isfile(cand):
                with open(cand, "rb") as fh:
                    return fh.read()
        return None

    icon_bytes = _icon_bytes(icon_file, os.path.join("native", "elf.ico"))
    tray_bytes = _icon_bytes(tray_icon_file, None) if tray_icon_file else None

    missing = []
    _parent = os.path.dirname(os.path.abspath(out_zip))
    os.makedirs(_parent, exist_ok=True)
    with zipfile.ZipFile(out_zip, "w", zipfile.ZIP_DEFLATED) as zf:
        for (_display, data), (_disp, arc) in zip(read, script_arcs):
            zf.writestr(arc, data)
        # 舊版相容：根目錄 腳本.Q＝選中腳本（舊 runner/bat 直接可跑）
        zf.writestr("腳本.Q", read[selected][1])
        for fname in _PACKAGE_FILES:
            src = os.path.join(base_dir, fname)
            if os.path.isfile(src):
                zf.write(src, fname)
            else:
                missing.append(fname)
        image_dir = os.path.join(base_dir, "image")
        if os.path.isdir(image_dir):
            for fname in sorted(os.listdir(image_dir)):
                fpath = os.path.join(image_dir, fname)
                if os.path.isfile(fpath):
                    zf.write(fpath, os.path.join("image", fname))
        else:
            missing.append("image/")
        lib_dir = os.path.join(base_dir, "lib")
        if os.path.isdir(lib_dir):
            for fname in sorted(os.listdir(lib_dir)):
                fpath = os.path.join(lib_dir, fname)
                if os.path.isfile(fpath):
                    zf.write(fpath, os.path.join("lib", fname))
        if icon_bytes:
            zf.writestr("elf.ico", icon_bytes)
        if tray_bytes:
            zf.writestr("tray.ico", tray_bytes)
        # 自定義背景圖（STRING 62168）：舊版對話框收了欄位卻不打包
        _bg_arc = ""
        if background_image and os.path.isfile(str(background_image)):
            _bg_arc = "background" + (os.path.splitext(
                str(background_image))[1].lower() or ".bmp")
            with open(str(background_image), "rb") as _fh:
                zf.writestr(_bg_arc, _fh.read())
        bat = ("@echo off\r\nchcp 65001 >nul\r\ncd /d %~dp0\r\n"
               "python qm_runner.py\r\npause\r\n")
        zf.writestr("啟動小精靈.bat", bat.encode("utf-8"))
        zf.writestr("build_elf.bat",
                    build_elf_bat_text(elf_name).encode("utf-8"))
        # 小精靈設定（qm_runner 讀取）：多腳本/選中/自動執行/中止熱鍵/
        # 使用說明/歷史版本/icon/更多設置。RawConfigParser 防 % 內插錯誤。
        import io as _io
        import json as _json
        _parser = configparser.RawConfigParser()
        _parser.optionxform = str  # 清單26：保留 BuildInfo 原版鍵名大小寫
        _elf = {"name": description,
                "elf_title": elf_title or description,
                "description": description_text or "",
                "include_ui": "1" if include_ui else "0",
                "auto_run_enabled": "1" if auto_enabled else "0",
                "auto_run_seconds": str(auto_secs),
                # 清單9：打包中止熱鍵正規化（非法值原 int() 崩潰打包）
                "stop_hotkey": str(_norm_hotkey(
                    stop_hotkey, stop_hotkey_mod)[0]),
                "stop_hotkey_mod": str(_norm_hotkey(
                    stop_hotkey, stop_hotkey_mod)[1]),
                # 清單60：選中腳本啟動/暫停熱鍵寫入 ini，native
                # fallback 介面也能註冊 F10（舊版只註冊中止 F12）
                "begin_hotkey": str(_norm_hotkey(
                    _sel_general.get("BeginHotkey", 121),
                    _sel_general.get("BeginHotkeyMod", 0))[0]),
                "begin_hotkey_mod": str(_norm_hotkey(
                    _sel_general.get("BeginHotkey", 121),
                    _sel_general.get("BeginHotkeyMod", 0))[1]),
                "pause_hotkey": str(_norm_hotkey(
                    _sel_general.get("PauseHotkey", 0),
                    _sel_general.get("PauseHotkeyMod", 0))[0]),
                "pause_hotkey_mod": str(_norm_hotkey(
                    _sel_general.get("PauseHotkey", 0),
                    _sel_general.get("PauseHotkeyMod", 0))[1]),
                "hotkey_mode": str(_extra.get("hotkey_mode", 0)),
                "selected_index": str(selected),
                "scripts_count": str(len(script_arcs)),
                "history_version": str(history_version or "1"),
                "history_versions": ",".join(hist_values),
                "icon_file": "elf.ico" if icon_bytes else "",
                "background_image": _bg_arc,
                "tray_icon_file": "tray.ico" if tray_bytes else "",
                "elf_type": _elf_type,
                "shield_ask": str(_extra.get("shield_ask", 1)),
                "shield_default": str(_extra.get("shield_default", 0)),
                "show_message_page": "1" if _show_message else "0",
                "support_trial": "1" if _support_trial else "0",
                "trial_time": str(_trial),
                "user_banner": _user_banner,
                "elf_number": _elf_number,
                "build_mode": build_mode or "zip",
                "extra_json": _json.dumps(_extra, ensure_ascii=False)}
        for i, (display, arc) in enumerate(script_arcs):
            _elf["script%d_name" % i] = display
            _elf["script%d_path" % i] = arc
        _parser["Elf"] = _elf
        # 清單26：原版 BuildInfo 鍵名段（主程式字串 @0x433d5c-0x433e48：
        # PrimaryMacro/AutoRun/AutoRunTime/ShowAD/MMID/TrialTime/
        # MainWndTitle/Maker/HideSettingPage/HideScriptPage/
        # ShowFirstMacro/EndHotkeyMod/EndHotkey/SetupFile/FileName）。
        # 本復刻 ini 並列此段供對照/相容讀取；原版實際嵌入
        # \MacroInfo.dat（@0x433e50），格式未解不冒充。
        _parser["BuildInfo"] = {
            "PrimaryMacro": script_arcs[selected][1],
            "AutoRun": "1" if auto_enabled else "0",
            "AutoRunTime": str(auto_secs),
            # 清單44：原版僅證實型別判定 0x48b610 回傳 2 時
            # ShowAD 可為 0、型名對應未解；本版 member/commerce
            # 勾會員去廣告可去廣告為復刻自訂，不得宣稱原版證實。
            # elf_type 已正規化，中文全稱主路徑不再永遠寫 1。
            "ShowAD": "0" if (truthy_setting(_extra.get("member_no_ads"))
                              and _elf_type in ("member", "commerce")) else "1",
            "MMID": _elf_number,
            "TrialTime": str(_trial),
            "MainWndTitle": elf_title or description,
            "Maker": "按鍵精靈9 Python 復刻版",
            "HideSettingPage": "1" if _extra.get("hide_setup_tab") else "0",
            # 清單28 腳本標籤頁列舉（62195 顯示所有/62172 隱藏
            # 所有/62170 只顯示第一個）
            "HideScriptPage": "1" if "隱藏所有" in str(
                _extra.get("script_tab", "")) else "0",
            "ShowFirstMacro": "1" if "只顯示第一個" in str(
                _extra.get("script_tab", "")) else "0",
            "EndHotkeyMod": _elf["stop_hotkey_mod"],
            "EndHotkey": _elf["stop_hotkey"],
            "SetupFile": "uservar.ini",
            "FileName": elf_name + ".exe",
        }
        _buf = _io.StringIO()
        # 清單61：ini 不加空格（key=value）。舊版寫 key = value，
        # native runner 以 key= 搜尋 script0_path 找不到，提取成
        # scripts/01.Q，Python 卻找 scripts/01_名稱.Q 而報找不到。
        _parser.write(_buf, space_around_delimiters=False)
        _ini_bytes = _buf.getvalue().encode("utf-8")
        zf.writestr("小精靈.ini", _ini_bytes)
        # 清單28 MacroInfo.dat：原版串流格式（DWORD count+
        # 1+N+2 項、len 明文+XOR 0xCC，evidence28_macroinfo.md）。
        # 項目：ini、N 腳本、plugin.zip、mymacro.zip（附件 zip
        # 本復刻以空 zip 佔位揭露）；與自有 ini 並存。
        try:
            import qm_runner as _qr
            import io as _bio
            def _empty_zip():
                _b = _bio.BytesIO()
                with zipfile.ZipFile(_b, "w") as _z:
                    pass
                return _b.getvalue()
            _items = [_ini_bytes] + [d for _disp, d in read] + \
                [_empty_zip(), _empty_zip()]
            zf.writestr("MacroInfo.dat", _qr.macroinfo_pack(_items))
        except Exception:
            pass
        # 方案檔 mmt/<方案名>.ini [MyMacroBuilder]（清單28 證實
        # 段名與鍵序 @0x471c70）
        _scheme = str(_extra.get("scheme_name", "")).strip()
        if _scheme:
            _sp = configparser.RawConfigParser()
            _sp.optionxform = str
            _sp["MyMacroBuilder"] = {
                "ProgramName": elf_name,
                "MyMacroWndTitle": elf_title or description,
                "BackgroundBitmapPath": _bg_arc,
                "IconPath": "elf.ico" if icon_bytes else "",
                "RunScriptIconPath": "tray.ico" if tray_bytes else "",
                "ScriptPageSetting": str(_extra.get("script_tab", "")),
                "HideSettingPage": "1" if _extra.get("hide_setup_tab") else "0",
                "ShowAD": _parser["BuildInfo"]["ShowAD"],
                # 清單44 方案鍵（證實鍵名）：MyMacroType 索引順序
                # 推定、UserBanner 自定義廣告條、ShowMessagePage
                # 顯示留言頁面（預設 0）、PrivateType 僅統計與三型分離
                "MyMacroType": str(elf_type_index(_elf_type)),
                "UserBanner": _user_banner,
                "ShowMessagePage": "1" if _show_message else "0",
                "PrivateType": str(_extra.get("elf_category", "")),
                "AutoPackPlugin": "1" if _extra.get("auto_pack_plugin") else "0",
                "SupportTrial": "1" if _support_trial else "0",
                "SupportLogin": "1" if _extra.get("support_login") else "0",
            }
            _sb = _io.StringIO(); _sp.write(_sb)
            zf.writestr("mmt/%s.ini" % _elf_safe_name(_scheme),
                        _sb.getvalue().encode("utf-8"))
        readme_lines = [
            "【%s】小精靈（按鍵精靈9 Python 復刻版製作）" % description,
            "========================================",
            "腳本清單（共 %d 個，選中第 %d 個）："
            % (len(script_arcs), selected + 1),
        ]
        for i, (display, arc) in enumerate(script_arcs):
            readme_lines.append("  %d. %s（%s）%s"
                                % (i + 1, display, arc,
                                   " ← 選中" if i == selected else ""))
        readme_lines += [
            "使用方式：解壓縮後雙擊「啟動小精靈.bat」，或執行 python qm_runner.py",
            "需要 Python 3（Windows 建議安裝時勾選加入 PATH）。",
            "默認中止熱鍵 %s（依製作設定）。"
            % hotkey_display(stop_hotkey, stop_hotkey_mod),
            "自動執行：%s" % (("啟動後 %d 秒自動執行選中腳本（可取消倒數）"
                              % auto_secs) if auto_enabled else "未啟用"),
            "歷史版本：%s（目前 %s）"
            % ("、".join(hist_values), history_version or "1"),
            "運行前%s顯示界面表單/UserVar 設置。"
            % ("會" if include_ui else "不會"),
            "",
            "本 zip 為原始碼包。要產單一 exe，請回主程式製作小精靈"
            "選輸出格式 exe（免 PyInstaller）；或在 Windows 上雙擊"
            " build_elf.bat，一行指令：",
            "    " + build_elf_bat_text(elf_name).splitlines()[4],
            "需先安裝 PyInstaller（python -m pip install pyinstaller）。"
            "註：原版為原生小 exe；PyInstaller 單檔體積大（數十 MB），"
            "且必須在 Windows 上打包。",
        ]
        if description_text:
            readme_lines += ["", "使用說明：", description_text]
        if missing:
            readme_lines += ["", "注意：打包時缺少下列檔案，小精靈可能無法執行：%s"
                             % "、".join(missing)]
        zf.writestr("使用說明.txt",
                    ("\n".join(readme_lines) + "\n").encode("utf-8"))
    return out_zip



# 清單54（客戶回報：打包 exe 卻出 zip）：舊流程 exe 需客戶另裝
# PyInstaller，QM9_exe.zip 解壓環境沒有就默默退回 zip，且成功訊息
# 不提。新流程以 native/qm_elf_runner.exe 為模板嵌入 MacroInfo
# （原版格式，清單28證實）＋引擎酬載尾段（復刻追加，格式見下），
# 免 PyInstaller、免客戶裝 Python（frozen 版酬載含 QM9.exe 本體；
# 原始碼版酬載含 qm_*.py/image/lib/native，啟動需 Python）。
# 酬載尾段：payload + footer(32B: magic QM9ELF1\0, offset u64,
# len u64, crc32 u32, reserved u32)；payload=u32 檔數，每檔
# u16 路徑長+UTF-8 路徑（/ 分隔）+u64 長度+內容（不壓縮）。
ELF_PAYLOAD_MAGIC = b"QM9ELF1\x00"


def _elf_template_candidates(explicit=None):
    """模板搜尋路徑（依序）：指定路徑→_MEIPASS/native（清單57：
    build.bat --add-data 內嵌 QM9.exe，優先提取，不依賴外部
    native 資料夾）→exe 同目錄/native→專案 native/根目錄→工作目錄。"""
    base_dir = os.path.dirname(os.path.abspath(__file__))
    exe_dir = os.path.dirname(os.path.abspath(sys.executable or ""))
    if explicit:
        # 明確指定模板時只認該路徑，缺檔/損壞直接報錯不偷換其他模板
        return [os.path.normpath(str(explicit))]
    roots = []
    for root in (getattr(sys, "_MEIPASS", "") or "",
                 exe_dir, base_dir, os.getcwd()):
        if root:
            roots.append(os.path.join(root, "native", "qm_elf_runner.exe"))
            roots.append(os.path.join(root, "qm_elf_runner.exe"))
    seen, out = set(), []
    for cand in roots:
        cand = os.path.normpath(cand)
        if cand not in seen:
            seen.add(cand)
            out.append(cand)
    return out


def find_elf_template(explicit=None):
    """找小精靈模板 qm_elf_runner.exe；回傳 (路徑或 None, 已搜尋清單)。
    只認 MZ 檔頭的真 exe，損壞/假檔跳過。"""
    searched = _elf_template_candidates(explicit)
    for cand in searched:
        try:
            with open(cand, "rb") as fh:
                if fh.read(2) == b"MZ":
                    return cand, searched
        except OSError:
            continue
    return None, searched


def _elf_payload_files():
    """引擎酬載 [(arcname, 來源路徑)]：frozen 版含 QM9.exe 本體
    （小精靈 exe 啟動時提取後以 --elf 模式運行，免裝 Python）；
    原始碼版含 qm_*.py＋image/lib。兩者皆附 native 輔助元件。"""
    base_dir = os.path.dirname(os.path.abspath(__file__))
    exe_dir = os.path.dirname(os.path.abspath(sys.executable or ""))
    files = []
    frozen = bool(getattr(sys, "frozen", False)
                  or getattr(sys, "_MEIPASS", None))
    if frozen and sys.executable and os.path.isfile(sys.executable):
        files.append(("QM9.exe", os.path.abspath(sys.executable)))
    else:
        for fname in sorted(os.listdir(base_dir)):
            if fname.startswith("qm_") and fname.endswith(".py"):
                files.append((fname, os.path.join(base_dir, fname)))
        for sub in ("image", "lib"):
            folder = os.path.join(base_dir, sub)
            if os.path.isdir(folder):
                for fname in sorted(os.listdir(folder)):
                    fpath = os.path.join(folder, fname)
                    if os.path.isfile(fpath):
                        files.append(("%s/%s" % (sub, fname), fpath))
    # 清單57：native 輔助元件外部優先、_MEIPASS 內嵌補齊，
    # 客戶只需 QM9.exe 也能打包完整小精靈
    for root in (exe_dir, base_dir,
                 getattr(sys, "_MEIPASS", "") or ""):
        if not root:
            continue
        folder = os.path.join(root, "native")
        if os.path.isdir(folder):
            for fname in sorted(os.listdir(folder)):
                if fname in ("qm_elf_runner.exe", "qm_helper.exe"):  # 清單59 helper 已移除
                    continue
                if fname.lower().endswith((".exe", ".dll", ".ico")):
                    arc = "native/" + fname
                    if arc not in [a for a, _ in files]:
                        files.append((arc, os.path.join(folder, fname)))
    return files


# 清單55（客戶回報：打包失敗 Errno 22 + Defender 誤判）：native 輔助
# 元件為可選酬載，被 Defender 隔離/鎖定讀不到時跳過降級、不讓整個
# 打包失敗；必要檔（QM9.exe 本體/引擎）讀不到才明確報錯。
_ELF_OPTIONAL_PAYLOAD = {
    "native/qm_com_bridge32.exe": "32 位元 COM 橋接",
    "native/qm_native.dll": "原生找圖找色加速（缺失時改 Python 版）",
    "native/elf.ico": "小精靈圖示",
}

_DEFENDER_HINT = (
    "若是 Windows Defender 誤判隔離：開啟「Windows 安全性 → 病毒與"
    "威脅防護 → 保護歷程記錄」，把被隔離的檔案還原；或在「病毒與"
    "威脅防護設定 → 排除項目」加入程式資料夾後再打包。")


def _elf_payload_pack(files):
    """回傳 (payload, crc, skipped)。skipped=[(arcname, 說明)]。"""
    import struct
    import zlib
    packed, skipped = [], []
    for arc, src in files:
        try:
            with open(src, "rb") as fh:
                data = fh.read()
        except OSError as exc:
            if arc in _ELF_OPTIONAL_PAYLOAD:
                skipped.append((arc, _ELF_OPTIONAL_PAYLOAD[arc]))
                continue
            raise RuntimeError(
                "打包失敗：讀不到必要檔案 %s（%s）。\n%s"
                % (src, exc, _DEFENDER_HINT)) from exc
        raw = arc.encode("utf-8")
        packed.append(struct.pack("<H", len(raw)) + raw
                      + struct.pack("<Q", len(data)) + data)
    payload = struct.pack("<I", len(packed)) + b"".join(packed)
    return payload, zlib.crc32(payload) & 0xFFFFFFFF, skipped


def elf_payload_parse(data):
    """解析酬載尾段（驗證用）：回傳 [(arcname, bytes)]，無/損壞回 []。"""
    import struct
    import zlib
    if len(data) < 32 or data[-32:-24] != ELF_PAYLOAD_MAGIC:
        return []
    offset, length, crc = struct.unpack_from("<QQI", data, len(data) - 24)
    if offset + length != len(data) - 32 or offset < 0:
        return []
    payload = data[offset:offset + length]
    if zlib.crc32(payload) & 0xFFFFFFFF != crc:
        return []
    try:
        count = struct.unpack_from("<I", payload, 0)[0]
        pos, files = 4, []
        for _ in range(count):
            plen = struct.unpack_from("<H", payload, pos)[0]
            pos += 2
            arc = payload[pos:pos + plen].decode("utf-8")
            pos += plen
            flen = struct.unpack_from("<Q", payload, pos)[0]
            pos += 8
            files.append((arc, payload[pos:pos + flen]))
            pos += flen
        return files if pos == len(payload) else []
    except Exception:
        return []


def build_elf_package(qscript, out_path, name=None, build_mode="auto",
                      runner=None, pyinstaller_check=None, force_exe=False,
                      template_path=None, **package_kwargs):
    """產出小精靈：exe＝native 模板嵌入 MacroInfo＋引擎酬載（免
    PyInstaller）；zip＝原始碼包（含 build_elf.bat）。

    build_mode="auto"|"exe"|"zip"。exe 找不到模板時 raise
    FileNotFoundError 明確報錯、不產 zip（清單54 客戶回報修正）；
    auto 找不到模板才退回 zip 並在 message 明說。runner/
    pyinstaller_check/force_exe 為舊簽名相容保留，不再使用。
    回傳 dict(mode, path, message, command, template)。
    """
    import io as _io
    import struct
    import tempfile
    if not out_path or os.path.isdir(str(out_path)):
        raise ValueError("小精靈輸出路徑不合法：%s" % out_path)
    if build_mode == "zip":
        out_zip = out_path if str(out_path).lower().endswith(".zip") \
            else os.path.splitext(str(out_path))[0] + ".zip"
        make_package(qscript, out_zip, name=name, build_mode="zip",
                     **package_kwargs)
        return {"mode": "zip", "path": out_zip, "template": None,
                "message": "已產出小精靈 zip（原始碼包，含 build_elf.bat）。",
                "command": build_elf_bat_text(name or "小精靈")
                .splitlines()[4]}
    template, searched = find_elf_template(template_path)
    if not template:
        detail = ("找不到小精靈模板 qm_elf_runner.exe，無法產出 exe"
                  "（不會改產 zip）。請確認程式資料夾完整，native"
                  " 資料夾內應有 qm_elf_runner.exe；重新下載完整版"
                  " QM9_exe.zip 解壓後再打包。\n已搜尋：\n"
                  + "\n".join(searched))
        if build_mode == "exe":
            raise FileNotFoundError(detail)
        out_zip = out_path if str(out_path).lower().endswith(".zip") \
            else os.path.splitext(str(out_path))[0] + ".zip"
        make_package(qscript, out_zip, name=name, build_mode="zip",
                     **package_kwargs)
        return {"mode": "zip", "path": out_zip, "template": None,
                "message": detail + "\n已改產出 zip 原始碼包。",
                "command": ""}
    elf_name = _elf_safe_name(name or "小精靈")
    out_exe = out_path if str(out_path).lower().endswith(".exe") \
        else os.path.splitext(str(out_path))[0] + ".exe"
    with tempfile.TemporaryDirectory() as staging:
        tmp_zip = os.path.join(staging, "elf.zip")
        make_package(qscript, tmp_zip, name=name, build_mode="exe",
                     **package_kwargs)
        with zipfile.ZipFile(tmp_zip) as zf:
            ini_bytes = zf.read("小精靈.ini")
            parser = configparser.RawConfigParser()
            parser.read_string(ini_bytes.decode("utf-8"))
            count = parser.getint("Elf", "scripts_count", fallback=0)
            script_datas = [zf.read(parser.get(
                "Elf", "script%d_path" % i)) for i in range(count)]
    import qm_runner as _qr

    def _empty_zip():
        buf = _io.BytesIO()
        with zipfile.ZipFile(buf, "w"):
            pass
        return buf.getvalue()
    items = [ini_bytes] + script_datas + [_empty_zip(), _empty_zip()]
    with open(template, "rb") as fh:
        template_bytes = fh.read()
    embedded = _qr.macroinfo_append_exe(template_bytes, items)
    if embedded is None:
        raise ValueError(
            "小精靈模板不合法（非 MZ 或已嵌入 MacroInfo）：%s\n"
            "請重新下載完整版 QM9_exe.zip，勿用已打包的小精靈 exe"
            " 當模板。" % template)
    payload, crc, skipped = _elf_payload_pack(_elf_payload_files())
    footer = ELF_PAYLOAD_MAGIC + struct.pack(
        "<QQII", len(embedded), len(payload), crc, 0)
    blob = embedded + payload + footer
    # 寫出前驗證：MZ、MacroInfo 腳本數、酬載 CRC 全過才落檔
    got_count, _got = _qr.macroinfo_extract_exe(blob)
    if blob[:2] != b"MZ" or got_count != len(script_datas) \
            or not elf_payload_parse(blob):
        raise RuntimeError("小精靈 exe 封裝驗證失敗，未產出檔案。")
    parent = os.path.dirname(os.path.abspath(out_exe))
    os.makedirs(parent, exist_ok=True)
    fd, tmp_out = tempfile.mkstemp(dir=parent, suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(blob)
        os.replace(tmp_out, out_exe)
    except OSError as exc:
        try:
            os.unlink(tmp_out)
        except OSError:
            pass
        raise RuntimeError(
            "打包失敗：寫入小精靈 exe 失敗 %s（%s）。\n%s"
            % (out_exe, exc, _DEFENDER_HINT)) from exc
    except BaseException:
        try:
            os.unlink(tmp_out)
        except OSError:
            pass
        raise
    frozen = bool(getattr(sys, "frozen", False)
                  or getattr(sys, "_MEIPASS", None))
    msg = ("已產出單一 exe 小精靈：%s（內含引擎，免安裝 Python、"
           "免 PyInstaller）。" % out_exe) if frozen else (
           "已產出單一 exe 小精靈：%s（原始碼版打包，運行需 "
           "Python 3；完整版 QM9 打包則免安裝）。" % out_exe)
    if skipped:
        msg += ("\n注意：以下輔助檔讀不到（可能被 Defender 隔離），"
                "已跳過打包："
                + "、".join("%s（%s）" % s for s in skipped)
                + "。\n" + _DEFENDER_HINT)
    return {"mode": "exe", "path": out_exe, "message": msg,
            "command": "", "template": template, "skipped": skipped}


# ---------------------------------------------------------------- 新建腳本對話框
class NewScriptDialog(tk.Toplevel):
    """照原版：綠色標題列、空白腳本/帶界面的腳本兩個圖磚、左下不再顯示。

    result：None（取消）或 dict(kind='blank'|'ui', no_show=bool)
    """

    def __init__(self, parent):
        parent = _live_parent(parent)
        super().__init__(parent)
        self.title("新建腳本")
        self.configure(bg="white")
        _set_win_icon(self)
        if parent is not None:
            self.transient(parent)
        self.resizable(False, False)
        self.result = None
        self._kind = "blank"
        banner = tk.Frame(self, bg=COLOR_GREEN)
        banner.pack(fill="x")
        tk.Label(banner, text="新建腳本", font=FONT_BOLD, bg=COLOR_GREEN,
                 fg="white").pack(side="left", padx=14, pady=8)
        tk.Label(banner, text="請選擇要建立的腳本類型", font=FONT_SMALL,
                 bg=COLOR_GREEN, fg="#dff2e3").pack(side="left", pady=8)
        tiles = tk.Frame(self, bg="white")
        tiles.pack(padx=24, pady=20)
        self._tiles = {}
        # 圖磚改原版 icon 放大（空白=rail_script、帶界面=rail_ui）
        for kind, icon, scale, text, desc in (
                ("blank", "rail_script", 3, "空白腳本", "新建空白腳本"),
                ("ui", "rail_ui", 3, "帶界面的腳本", "設置界面")):
            tile = tk.Frame(tiles, bg="white", width=200, height=210,
                            highlightthickness=2, highlightbackground="#dddddd",
                            cursor="hand2")
            tile.pack(side="left", padx=16)
            tile.pack_propagate(False)
            img = _icon(icon, master=self, scale=scale)
            img_label = tk.Label(tile, image=img,
                                 text="" if img is not None else text[:2],
                                 font=("微軟正黑體", 28, "bold"),
                                 bg="white", fg=COLOR_GREEN_DARK)
            img_label.pack(expand=True, pady=(20, 4))
            text_label = tk.Label(tile, text=text, bg="white",
                                  fg=COLOR_GREEN_DARK,
                                  font=("微軟正黑體", 13, "bold"))
            text_label.pack()
            desc_label = tk.Label(tile, text=desc, bg="white",
                                  fg="#777777", font=FONT_SMALL)
            desc_label.pack(pady=(2, 16))
            for widget in (tile, img_label, text_label, desc_label):
                widget.bind("<Button-1>", lambda _e, k=kind: self._select(k))
                widget.bind("<Double-1>",
                            lambda _e, k=kind: (self._select(k), self._ok()))
            self._tiles[kind] = (tile, img_label, text_label, desc_label)
        bottom = tk.Frame(self, bg="white")
        bottom.pack(fill="x", padx=20, pady=(0, 16))
        self.no_show_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(bottom, variable=self.no_show_var,
                        text="不再顯示此對話框").pack(side="left")
        ttk.Button(bottom, text="取消", width=12,
                   command=self.destroy).pack(side="right", padx=4)
        ttk.Button(bottom, text="確定", width=12,
                   command=self._ok).pack(side="right", padx=4)
        self._select("blank")
        # Esc 取消/Enter 確定/左右切換圖磚（舊版只能滑鼠）
        self.bind("<Escape>", lambda _e: self.destroy())
        self.bind("<Return>", lambda _e: self._ok())
        self.bind("<Left>", lambda _e: self._select("blank"))
        self.bind("<Right>", lambda _e: self._select("ui"))
        center_window(self, parent)
        self.grab_set()
        self.focus_set()

    def _select(self, kind):
        self._kind = kind
        for name, widgets in self._tiles.items():
            selected = (name == kind)
            bg = "#f4faf5" if selected else "white"
            widgets[0].configure(
                highlightbackground=COLOR_GREEN if selected else "#dddddd", bg=bg)
            for widget in widgets[1:]:
                widget.configure(bg=bg)

    def _ok(self):
        self.result = {"kind": self._kind, "no_show": bool(self.no_show_var.get())}
        self.destroy()


def ask_new_script(parent):
    """顯示新建腳本對話框；回傳 dict(kind, no_show) 或 None（取消）。"""
    dlg = NewScriptDialog(_live_parent(parent))
    dlg.wait_window(dlg)
    return dlg.result


# ---------------------------------------------------------------- 製作按鍵小精靈對話框
# DIALOG 351 橫幅圖 #458（evidence/icons_raw/按鍵精靈9_bmp458.png，634x54：
# 按鍵小精靈 / 分享腳本的快樂＋筆電人物）。image/ 尚無此圖且本輪只改
# qm_tools.py，故以 128 色量化 PNG base64 內嵌；日後補 image/banner_elf.png
# 時優先用該原圖檔。
_ELF_BANNER_B64 = (
    "iVBORw0KGgoAAAANSUhEUgAAAnoAAAA2CAMAAABnccQAAAABgFBMVEX///////3//fz8/f33+frn9f/w9Pjq6svf6/TW4+rX"
    "1r/g0X+50+nJycm2yd2pv9bSv3+Us9eCu96CsdqSpLR8qNJ1qNVznsxkqtlpn9Blms1Ul85ekshXkMlTj8lkh61TjcdTi8VS"
    "jMZSisRRi8ZRisVQisVQhMBPicVPiMROh8NNh8NMh8NNhsNMhsJLhsFMhcJLhcJLg8FJhcNJg8FKg79JgsBHgcBGgL9Hf71F"
    "f75He7FEfr5Dfb1DfLw9gMVBerpAers9ebuLXihwY1c+d7hAca86dLg5dLQ4cbU4b7A3aK01b7QzbbIza7Azaa4vabAxZaos"
    "aK4rZa0sY6kqYqgnYasqX6cpXqUmX6kkXacnW6MmWKElWaEjWqUhV6EjVZ4gVJ8iUJkaWpscUZsbT5gdTZgQTo8cS5ccSZQa"
    "SZYOS40aR5IZR5QZRZEYRZMYRJAXRJAWQ48WQpAWQY0VQI0UP40UPYoTPIoSO4gROYcROIYQN4UPNoQPNYMONIIKh8UXAAAj"
    "SElEQVR42u2di1va2Pb3MyVwkpkc0ujEWI1FaluqndrWtlYbFbEFxHAHBUXrBVO02Iu9TM9cznn/9XetvXdCwk3t5TdPz5nv"
    "PIWws7MD4cN3rbWTONz/+1t/6zP0n2dPz9CzM0bg/vO96t9//uvj8eHuzm5P7VA9r4G2tqqb1c3NdUclULFYzOfzRaYSEVu9"
    "WYX+W7DhcxwCR9vb39vfPzw8tF4cHZ+8fXcxfUB9ZPr1Uz/9Cj0+fHj37vTt65OT46OjF4d7u+Qt4N5fwM5fv/v0+7//8sP/"
    "x9Mz9Uf/Ebh/f7f688/ff/90emQd7p8B33MkbwtYaqFHMStS9lz4FT34bQJ9W1u1nRZ9+PVbAN/Lk9en7y6MHwXPVjfsmKAb"
    "bHB6+vrk1csj/IRIH9k/0Ac7f/frb3/8+Zce/LNND2zvP32H4P78vvX7b7++O3mxB7JNrkNoerUqqkKIKoNs8BC9DCifdyOI"
    "a6ET6V3BDWEAgh/uZ2//8ADN5+T12/Pr1O1+tv396iKtTdiLGR843wtwvr0d+x3A7o+O33749Psff+Fx72l6l13Ln/oOwf3x"
    "/ev33z4cH+ydTV61UmHkld2Ol804ymZdDJZIz3IbfoS+gwOk7+Tk9bnFEHQDiAx+6CPo+Pbtaxu+A/iENfIeyP5h728//f77"
    "X3bMP/UA77IbvWd9h+B+/2/Qb//69PH1ix741Vy2V3Fsr+iwh+ilUV7+qP859FUc+qj1HRxS6+utky7snXYkfx8+fuzCnKNT"
    "At8xcb59N3yHCN/HT7/9RUf8Uy/y3Og9/dRvCO63/xZ9+viOeF+tq6jtOQG3TEuMXD6LIuyl0mkXgNAKa1384ZZVD35ofUfH"
    "xyfnlZvA/oniKRVzSuJ7CB8Y3x77ePgOYPfHkPV9+muO9rPu4LWh128I7l//Rfr08S3Q56Wt2i3elsuFQi6fy1HsqOmlVldX"
    "UygXgrA+lwMCc4VCgfofuh+OuL2zzQLf8bnURuCZeeLrt27/PGHGB8a+t12jn2p7m9IH1vfJcxAcfdtj3R08L3rP+o3AfTpT"
    "Hz9++n708QPSt+2A51YF2WPggQAqxl56bS2dQvSSyVUiJHAtvZYm8BH8cjmyDaGPeR9+9/jtH52TvuOuBshIe420ve0M2i2h"
    "8VHno/Ahfbh/sL63H371fF80lH/jI93G3U9d0es3APdrP8EX+ZYepQ8ff/1O9PH96ZujA/r1VGzoCHcu1wOKMN4S8qjJAWxA"
    "ni2Gn+N/BECIv9T81h38SNoFbnR0HlEAX4FOTl69evOmRdgbFLS8coQ98PGEvX75kqBH6w2EjyWf9A0cv3n/3qmW35OA/e79"
    "u/fv2yrpr6lnTk0BTz/95JDnrTM+9BmB+9hbHz68PTk+IDp+/fbDx+9HHyDtI/BV2kTRK3hdb21tLUVMbzUZt8X4QwDXUIw+"
    "5n4s8iJ9LO6dIQ98F8gP3Z537IWPfB4n8h6dvPvAPvrpG+QaRAgEAN+/c09of6UjDOj9+I+fbF2+3BW9p/32yr3vqdPXAN52"
    "tWCaher2Adj66fvvRnj8jyDtq6x7VPaGW0IeBlZCHsAGzK2sxGIrKDeBxAGhIwLYwq/s/u77qh3Bo6OXxxeTvR0ZhbC3Xa2U"
    "Wz+BbbS+d+SDt7zzjaPTrnqPzvh5akPPA58Lvdd9huBOe+gtAa+QSBihkJEwq3sEvu9J8AGO9nAeudwmD3rE02iGR/0uFost"
    "LcHDcizmeCBdv0r6rlH3K9juZ2ddBwfnxO+c4dkrr4ke0GKXwGfXPjv4Db0+PXVF7VddIHQJIv1nH9y37ei54HOhd9JnCO5N"
    "Dx2DaVRN4E7TI1oolDC3D46OX735zgTWh+5QYDHWLYoegYmVGA55i1SEQJRtgDQCe/Ej5gffPC06uqsHgQewzYuL6GCbJJZ0"
    "oD3qfJX1StWpOvArgrSwh45ftgje23beydHLz/haTzrR+6lLpXHSZwjuVVcheDUzAeBpuiiMaFrIQOM7Om7rd+p50XzVT2+a"
    "zdNX51YT1BrY9eJigiP+4qDWhbyCy/RcrrcMWlpaXHjy5MnCwgLit7SEbctu/1uz7c/BD+ijBWenICmrbnegSNYoSrjWH1Rb"
    "bChFTdTIeos17WApz6aSIPzXnLTzcGfnkNC6s9dmlnQ7XYnU4K3hOzt48fLix7Ureh3sPTvuMwTX9fcBRTzEWiOkKbrM8wGf"
    "oqtgfAX4pRx5+jUMC5igy82aoVmen5wFKxutlqYiG1bnvhrIVaOjVQvKit27GRQEpdG2Saca3X/sOCWxV+3jeq4SwyFv7jFq"
    "fn4OESQEugB0u5+Hvm30Pq//7Zh+vxSpdYOyIvr9OqmEau201rqSXBFgg7bmbTLLuL1di8B+qg6824oCcepgz1TU6o4HYMJb"
    "TfELFRhPiuzg9NDLC+u4K3rt8D077jME1zWxwFibCGmqpgqBgD8Q4CVd1SDowq/Kk6g0AzwvN2neXPNxnNJwr7WCvKjUXjqd"
    "ec4XetW+r5c1PhAQjJdtza9CHOczWWtT4Di+2drEFLqq2SdVOtzbrtD8zi074DqZHiNvAZibnX00S/R4bh60sLBkA+jw18KP"
    "Zn4UvjZVTdkvJLwrWOUtAy2SH6Q7q3HWpJbwKxKg0zFYVfH7NU/rznZNVxQcnaJHmpB9wBrY2ttO+P1ixcEUFfFL5jas1qvb"
    "gLJc3W77Ts8pnFzpgp4DH0Ovzwhct5TiYLsCWZ6mjkh+AX5o+CAMqSzounsiE8FGaznQdK20mgEgxrLAo9CmGvAy0ATLalie"
    "vWEvTnvlbrJeNl4aOFoD/wPJHCeRhSbuDNd1kWfnXXQI1pdj88MOelkbvRZ5SwAeIe/+9PT0/fv3H4EAwMcMQDd/iB+NvdT8"
    "ykhf2xk8cEMVvm1Po4ZHlUgh0p2+wKkUCUM7ItNxOlDz++lAO9vO+Kof+IFnxS86OwESodkE0CoSjOOQiutg8EhV9wPb+GhW"
    "d/b2D19cXAe90HPB96zvpBN32Kk9EmxVbVBELyHogQZpwre97+qJuBnWoWXBckMjoLVWNjSe40SroQmiLME/GdAzjJCsNjx7"
    "I4A23S1WLRS0AC+hGZQ02E6WYTcCPgdF6AhhHoySJ28K9sAzzwvwzYZ12Ff7+2h9WY/sXC/uirdPEL1HD+/f/eU26Jdf7t5F"
    "AIkLogM+8cRfO/mj9LXDVwWTSQAWkru5qiFvKvieicA45/tMPNaAnQTdIyJSVvUOBqzgRvbZPBRYp5ioArWiX6t6uhJ0AT3F"
    "Owa8F1Um2OuSoMBGyN7FdfAM0PuxH3uAXt8ROtHbJ+Tp6ogsioQ8SUD2REGx2dtvQ69h1jDVqmFAZVkXAmQFiBcl5DZ3Epte"
    "9IhbelokjgsR9GBEvs3ZDi1NNhwFGZNMxhnsAXw7AN+aXSfYCylPkUHCLVjd/elfbk/eunVrcnKSEDh99/7dRw8BwDkA8MmC"
    "y/6Y+9HQSype5+QdGJVSAQBkTytRAhgTcbXTDN0gQgJ5uA1KTTib4UsdsYFQ1NqkCslHBE/WqITK1k4iSDsZUnM3V0xBAkcF"
    "0xMEyQ8MCpXa7mei1zXZa8H39OlBf/T228XI02UJ0IP3GG9uSmh8ojjgsGeLoAfwgAuBfAEmvgnrGoCFiI4Ga3mObyEkNzz7"
    "wzGEprvFCvGchOjBP5HnW+ZGRj7sHm6JjMP9s7W3UwH4UmsuYaHhBFwMrPNA3sy9O1OTkzfCqAnU5OTU1J07d+7dm5nBGEz6"
    "zRP+KH4k9bPpsyViUKuYope9KlYM8P2bEP6EFheKX0fnU6FVNxUN0MSt6bqwpsgkMYT8UHNvgmhVTVFIqLBarTjoyWT/EjFR"
    "ZwMwybAIwOsVGvPFSKW2s7v/GSIR98efesKH8bbvAJ3o7VRNIG8sKElAnjDSCIlacwQOkChJEHMjiUKNvlNSZiJ65LHNm2C1"
    "5sP4i84ng3sFTMPAgKshehbd0+GhBz3L4Qb684ieBE8a7kbGQdBYm40O9HgH+HOit7+7+7xayK6l7JNk7Dxa0kn2EKnZRzM2"
    "e9dQ4fD1GzcmUcAfpW/2MWXPpi/JvA/5oyd7kQwhgSVIGCFyzfGUFXwNtgZfftnVqEEErpTRjBIIBjicyVbR+CPrCbPc2qCS"
    "ELCPWlbs5FElKyrlCC6rCmuXys4eQLKOjwKgKsKbK1d3Pgu9vrZH0Os/ANdxO0O1kIhouiJJkiCodTMInhWs1uFgQMsVVTcS"
    "5Rrp2EQ/gqoW067W9w/C1G3XStDwa/GcYAFvguagJ8rGIQ5gGUCttUvR27WaWs1i76EBzCkwMhDbVHyBluvBwLuIXiAoiqoq"
    "iiI4a1CWNUODYEscePecel4pZ9ecq1TonLK7zphF15u+PTV588a18fGrY2NXr14dB127dv3GzZvI3+3p6bvIH0n/Ftz4YepH"
    "qo71AiT7WsEE4ZKgVgrkBZEgUi60VlNBoZhEyJMIFqb4Fba6UDFNaAeQne5mDjuK6I0qlg0alsw6rq+ISoRkjX6wDzPBWnEU"
    "XcHIrENgh0AtSIKE7NV2P0fU9n7sTd5e/+25523aKiciI5DoAXnSZl32XeJ9/A+81pxA25PHgD2zQjqSypSaHKBnNpshi+R5"
    "pDQ9BPI4H8n+OXRFPuA2KrlBBoBmIXRI0bO0ACc22Hs41LiAiH7GKw3Za6ewMgT9mc/ysFa0B4VdGPvPL6BKPmWfpyVyu97s"
    "bMv0xsfHWrIJDN+4iQ4I8RcMcJYYoGN/pPCAyFtW0YVoAC6TYKno9gxPWQH0dMj3tLIz6QPoKRqgB0lYRCIOpuD2tsgQkuma"
    "IypjJgedIG8j5ghYlbE9AWWyX9aUcsUE/9RZK9lFAr5GQFJWMI0XiR+WN/FoFBKFau0ih+852N5Pvdh7CpneGZu3o7dVyRlh"
    "bRzSCmmAlKhEP3DiehFcL3hFxZC7SdETSJADn0O/2W8GeKlmPd+nsyKiCxcDUjehC3qIo2JR9GqIqmGR92A1a0aTlBk109IE"
    "ya5wg4LY2H+OMPoEFmMRPR9bhBFChxc4cltbW5ulTCrZoo+cSGNTylDNPryLZcbN69fQ9cY8+CF/167fvAk1yNTtX+7ef0jm"
    "/54sQO27HKOp3xohDxMxHX1JMWmiZuaYiVUqUOeSjK/scr2ICZUENFUqsJEKaOmOyxU0PylByi6bVMEZwRqxalDKOXhJTBIR"
    "BPSQ6YhfhLcB74JulYPCmZTRioKJvKwKQGUZvaT6jOgC/G2mSMj9sRt8aHpnbc9tebVZXpvXlczogCR7DYdPrILrKboWNnLr"
    "m9DTauV66De7JmLY3No1cI6lXgOzxOoCKwOR42uQ6tkBN2gYu7A92+A5cz2FUEreQ5NncRsqF80uZIOsprV2a/iaTaggemx2"
    "hZNVlQx8EW1uAHxxtxh6849n7TrjGkNPZ2oRaAdgcL/bd+7dn8HsD/Ej3reWAExUAhcJrTKtPQr04tMIndWT0XrK9kQPmhxY"
    "GKR/2B/5EfxhezKokABgABn0PWcDDcMquFg5jDsgJgnNZdGvIHplUhNXJFpP5OgGMKqKP4iyqSTKkBSCK5e3thh5jD+zUK2e"
    "dehK0WjoKWPvxy7kbZ41ALfp1UYuHtG0YnR0YENrqx12rkgDIyuqPr9W2mC9CXq7liLLtUNgxxc63NyykI+tw1ACwQwAnqqP"
    "kyAct8oMaxe3JbBp9U2KHvVAeImjBnrXsHxzc2vXsn8UGJYdPzXq9d3Ni2tjI5uMLeKVAuRaKXheXFyYm3s8+/D+/WlwvRvX"
    "x69S19P1kZF2/KgDIn/gf3em74P/kdi7vJyTJbWsKyQTKyTwwV1TQ9KlRND14PunREIjDcoYBkUZEzXENsFmgDC4KjpAJvsh"
    "P7MbcWpYQ+CAOomiB81QvYYBPZUOh+SDImROqQABHjIAqKPDBfu3UChtbppA3M8//xzy8Fep9D5s+eiDoYGfn2LM7YAPz2Mk"
    "02cdeG7Dq1JmWVcfZaLD0cQlUZZ89vcqyUKwMTy6UoQidzVv924gevWmZVkEHclO1rY2NiCTbwjE1QKYDbpoki2yLT3XsUnG"
    "EBobdSQ9YD3HNehjHMkVfZ3obWzUaxqbYBYVnG8OBERZlgSz9nzjs1QqQdIHwC2yC1WQvSct9m5eY+zpyN6Ig18LQIYfht/b"
    "0zj7jJVvPFdYixNiRDMLppRYSzHZiZqJM3SETahAcrCiLAoKiZUSBElYAnbkAt1mjbCl+ZWcSSraHBkNxlUwQ1Rza6ai4b50"
    "HCenqlBSy1DfKjhvSBM9skGBTRdCu6TIrCTOFjc2KHlUbv+DKmS92zHLR68OgJC9y23Gh+fQnk3k0+kzDnsHehBv1XQ6OlwP"
    "Qumk2PYiw7IYyoxGEb14vuRCL6QEMCqGfGB69kyvWX9uMJszDL6NHoreFmZ3UmPDRo+gSNfVm40GbiXUrJqiGS5phgIdGiLN"
    "7kRaV/MKe2ZMfx586Ti9UKobe9evXbXhG7HVSd9Vmv1NQuzFeT8y8bKcg3wvnINHsZxK0Zvd8jo9e0Y8SaLLilrMZLIJv7gO"
    "uV5FEAANHdBLKGaeblPCQAsPCtS5GKTVSgnW5CN0vlrPZ7LwGt0O+2eLxTwUsaVSCepo2a+V7PuM87q/JbZrtZRn6P0TZfMX"
    "8gbgcnm9C3kD0j+eEfiobPCe/jwwVyhmzmCPK3mVX42MKBvp0ajBB8BybGywCOCDdUBvRAsvZ9jfJ9lEbHiO7wiLQqPeShR9"
    "AZwcCZITaSE85fAct61DvOWN3VKJogcNWNTw1hYZmZQpPC80GoJr2gbyxvom3QIVZFYaYs9KvfQFAvgW5kipsMiuXZmduYfZ"
    "3o2J8PiYneyNdMoD4fg4zj9HpiKRGaQvC9+1mlstQNpXWF2lt3rkNPbFm4BKhP3BjXyGrFBKCVLhgh1GAL18kd45kkXyEmFd"
    "IqldmJzclMPZdJamjH5YxHtIIKwnMs5O5FK6COaJpzuK7C67dEHDOZgEjcRKmew6k80DozZ6bvy8BmhiEc2OVfTBAEXPxxPW"
    "nnmuV/l5YGAtny9kM30POFf0KhsH9LYyoxn1Unuw8wWK0ejGiKovpcjN+fVmTfExLvuhJzehYAk4JqjVNnBH9NQtLFD0sAXH"
    "keu4cte2SsUKesct0i14GQpaYDmIyaOBz/BAt/1c5fP5dHLpMeRqj+fmnjyhrmejN+5G7wpTJ38MP6RvcmoqspTF02jZ7FoE"
    "AUwmWcAtYswrwe4QvUzKUUnya+WIX4CS1azkwSlJFMa4aip+mfIiSZKaj0gouZTKRBBhAC6dypZLeRW2tYO6CuhlE4Jg5iFn"
    "BPZYezafL+kCbOXX4FEr5/H+Y3DJAsD1z25qTwDJrcnJ6DBFbwD86R+XPffkIngDQ8VUslhI5/sdcC7vVYagV4wW5Us/cGJr"
    "SkQQwfYMit48foCipQYIH7yoCOho5GQq5nWQdwXrW0ZQBjcKaByUugrUuK2hjE3YD4FLqcMSRQ8WSLbHWxu0jSdTynwNEGYx"
    "V2P9yFqc14G98VgJGwH6mgz3RcoAfLMzj2ZwquTxYzK3NzU5MREOe9Bz2GsHsOV/5ORbvADZlApZGLiVP5xyzSAyIXpp5xVw"
    "JEYkciJDAU6zgF6WrEglJFErZEompHl6uZRNZchN6YU0rPFruYoglZPJsiRhAldigwFwcgEnCHOQQeL5tVyKjpXDeWcFXDSS"
    "wHJGSVTyWfyTMwm37XUB0ObPxJ8oC7cEPZ9PUtAdmfn9KGKzXohGU4V8st/B5rzXcWTTiF4R0AvynLiRsYERVosidymUTm5p"
    "mj6fzEABbzJjCjXqjTpeOlCr1y0eq1R4vb4FuZ8GZQaelEBGBBd667AfEqqtIlsSGni3P7O9bLYOG2Oup2B5Q2I1qSpYv6wd"
    "cEX2DmT7uZ79ciF89/BEGfJHp5UBPcKe3p09L38t+1vSAIXI2oxJJu8Ky/FlD3fZCta9kZTTUMBJPDxrW04hJy30kqZeJktY"
    "RqQ9g+QquWRWS2QAXJLG2VtgV9nEKoUMRM6k5MhOVTC7SA72E8mymUZFx89t9rI9lAhi/CWgb9QxvQHB5xOU4FByQ/4HCDxQ"
    "IM2PAL1oppxK9znSXMarFKCnxjcIeiPRqD3BQhZ5PZ2pE/Tw1lQSMfG86XqGBE3JytRV5In+6SagEEwzIGEfqG8l0w64Bnao"
    "Gz4sMrAnRQ+XSJDmrdIubIsn0gTLFzBkb8CFbutGQAyqqiSSs2mwoNBnUWxkvlyQEK3GF+7hiQrkD9nrYXtDQz34Y/DlJCg6"
    "lycmUnh6TF9dci6yp1oX8DLRhHP/ZVonFiVBhCavCXr2Ovpk+u2VHmXIGDlwM9G02xA9AetmWC5QxLRMPKPhWeBCCnYO0Kfw"
    "xB1eLUj+BEN/20P8hIAI7JmZZDQ6ZKMn+i4JWiSZT9JzCD5K3sBqBtCL5nLJPkeaS3sF6OmqXk8XZZ7/RQhMUEMJ3A0IE3xg"
    "Pl3cUrUwoAeCAkC2cHKllK6T+WCj0QAagxYdCKMioBfAiwAwaTMc9GrF9CZeVsCbm6wjIIVLxRq1PRyVXD7QCFmIY+vkMOlX"
    "l3vO+aW/jlJJAh85T3anp+0NMXUFEDrO5+LzGHvvgLlpazOz84vLMZeykHL5hbLzOhlRsyuxdATgIq8zql9LxzyC0KlmYj2U"
    "wnidWWGvcopfVdfpUKmCSq5HTcXSGkbeWAwhjiRj8WylkkOjxw99FnpIXwAiayIdjY7a5EGdAfkUkBeEZx4ccID44XAuheit"
    "FJKp3keZS7Up/kjXFMjXNV5YkaQVGtuEpCQtBsRMcWN5cGRiieTLz2tWnczrlVINLIYh34KQyNfW6TgUEMjAVJLChVyTK/WU"
    "JRELIx0pes4iVLV4+lYj6K0TzoymfXKY9LPR4wP2iTxy5gOcspn6akL42JVSoImuEXfIrS72Z8fe1UolNTEJJrrArjClykYE"
    "MLHW62Qmho/ZOH2Z0iE/XPYoo0qJuKcl5h6vUs44r+MJNcsoXV5eIfev42Ap1qMgCWU2Qiy2Eiczh/0iLlPgn9Bp1RVvhwG9"
    "S/xQVPrhEiR9vgAlb2C0sILoRTOZld6HmGtPfePzYU1ZrRdXRGGlGE1T9MR0tLgSgBywqKp6ZImlxekkQa+Y3GmYkl2S1jN0"
    "bZFc2wRwmCHkw3CjVw5hKhfaIh0pemRxS/MJocZWAkJ0w6CtxPXYWTPWL18D68TrSzVy5bzRQAsNGBDR68mvqfjS7IRzsV4b"
    "e1c62WsDsC3xGw9DzQvOt+RSRlezsaVeWjbV3HJbU7qQWjqn4ullN+hta1OFcsbBd4XWP+exPQFsz4jeGnYk875LAWVUvASW"
    "5+NlxuTdIiEvulJc6X1829GLr8xDsjdY39pQAiNDySidMhNWkkNXhOhGxlA0fWbJKdUIennMai1LofWuYu3QdXUFK9yQxGPZ"
    "q9VknA6BgCvL2nqy3jSDImCUznvQS1m1RjWZ3NF8ZtWFnjvXw27rVo1WGAEFfNZIBGih/ZXJgwRqJTYzESaTJT0KjaGu6p76"
    "4TCT92bnFlpKppYWemup79p2LXaTg9qifW/xYqs7WUF8ccVG71y2Z0RHW+gN8JcCovxARtPjpeHhIcwCh+JZil40k+zNHtee"
    "s8aWIhBx5zP1FVEZTY+yKb2r6VFZ2SiuDqoj4dkl+kch0juk1jSy8ew63oHBfI/XmjuQRFuNRi1Apvzwn2jVMToHGtl6fT0L"
    "uW+x3liPp2pGkySIQoP9pRN6FdNObSdr0NZ6W4ULq1MEvEAIdsjjdQX4QkP8atlU/CsrtvRocpxOFY/3DLmqOtTH/9z8jYcn"
    "Z2bJ3UXdUelk5ktFQ7KnaXFh3rnDOLbi+rDG2bZHCg0PegFeCo5EhwLAnmS3Da+lKXm3kumVnseW60hXlx6FR1TFmK+PiNGi"
    "zP1ArpmS01E5vWXoYHqRefpTiVuKgU5nNJqGJtH7MDRqQNrOuiYJZNqPR/zwtEgwBEUED0A2oNBYZXf1WwEyMQdIed/Daoyi"
    "F4shemod1GyGaEumZuC8XsgwJE4D9GQfZJJGSPAFYeCeSfjna+nx5JgzW9zd9tRBtT9+TviFqgPgw0lrnLXuLTSmJwtfQUhY"
    "O9cLT8juCX+Lrk96DvREHiJuZNilgKBo0eiIcMknOG2jBWZ6o0vJaM8D2wW9ObA9VdHV+kgwCLkaCBL54MDqlhFRwPQgWaYd"
    "60F2GstnX7dpVRsk7PpqWYMUHqJqYAlgCO4r2bmAFWf7qrLJwUCj/V1kXOjJ9Vgx5AsIrZZegp7fgL2FuTtjNn16d98bRPXF"
    "zwXf1D0yYz33f6LuRLbWtf68R2w5dHbE5SHihtzoCcEHUUTvBygxbP2Ss9FbXumDXofXL8zPhHVtUNGUYjQoMlzEweLGqg7k"
    "6ZOPnrBgkbGIrdXYnWfBWj21uLoDmRefqC02wM80q2GS6rZmBV0n26AIdnaG0RYtbL39XRSJxy0uIt9yfXGRTDeTpf7oLX4T"
    "LcxMjusudVS5gx51MOjiD+mDnG9m5uGjPprto94rH/fWnJd0PFUzy34AT+wvdPEctifg/MqICz1pCBBLjgT4FnnDyxkHvWi0"
    "50HlOn4QT57M3iHsjUQ26g8UCe+AGFqtb2UGFVXTJ2YeO4GgIfABCe8qBXvTrPoaaVy3BK0KTyGjsR5b2GlqPLxcq1ta0L4Q"
    "QKq3dlZVBEmGnh3voqwJQhA61oOCoMLqqoqn6OqrCwtrRk9pRmbhG+nJ3L0x1+VSHeypgx30qT1qDwLfFJmv7qmHMw97aKbH"
    "mln8dxEoZ2fJBtR+6XdqnF1oiFyb7Q1chUI2rfKSq22VpXoPRlaj0Z6HlOvi0bMzE2MjEHMVo761GtY0bSxeLI4oUGLo4anZ"
    "1s+nXLMa9ezcIhYL5UWntVHGp+waebVYbVZx1SLUFUywiaN4tVHfWe3yHhbL0BGGWIPN1mNzczHILBu052pPlde+YeTCo2Jf"
    "LMpqV3eR285eN/6cyEvgu3Pn3p2W7n2puhLcX3YXQiB+xtA5Cg0B+HRhNoqMpRXR3ZRbYaanA3o9DyjXzZ0f3oPM+oo6qMiD"
    "GiCo4k11YHlI3oz7BxRbpM+rj7+9Yuv/F3vpq9l7EHY910v18z2bPk/0bcE3Nn5jcurOVEt3vkzdebzfpjb2XI3E/8D2QmfZ"
    "3g8QcXVC2CghbyWeWokODriq3sd2lTEcTj6I9jycXNefw/07E3CQNYIc0aCqXQHyJu89/B/XVG/2hgZ7qav1gfHR+3q/XFOT"
    "U226zdRCc9qWl81psuqeTeA5Cg1XxB0dHWUXtIRGR/Fi2avQcvVxwU71hudXHkR7Hkrufjfdm56aCENcAc8jGkLwIDuemr7/"
    "P67pqfCY7iXPsT11sI/c7ufANx6euDHh0o3PUlccyd/r8ALaFc7WS/x455na4wG3K4y9EPufFjw1nGtUcg55o0OJBw+iPQ8l"
    "N91dt6cmw+HWBeGYnExM3r4z/bcQvjb2vPCRU0ln0EfhI5PMX66uPOJ96r1IbHNJxiWxxNCFCg0gj92PEWKVBWWOmZ6egaWe"
    "x5G73UtTeMXGOM5kkZNANyZbv5T/dU3dGBthOVtP9roDeAZ8dPnaxeVl8TqRh0OiFoftwiby0c5RaPCCg96zp5dt9KKjLlEA"
    "B404LPU8itytfrp54/r1a9fwY9y89bdcx+U6pMLua1XaYu6AR70yPxu+sattt5iTm4z6apzIfj5LFM/r3UXYxAXyySJnFxoB"
    "zi403Og9GB1tg294qHBrNPqg50Hkbv6tz9L18bGR87LXgZ/qgW/sCzV+EQA9ciN4jX6us21P9DkR14Xe1dE29kYHIpnRq9Fb"
    "PY8gd/1vfaaueeBrrzXOgk/9mvD1N81zEkk/VeQcERcLjVBoZHhYo+hd/umycbXN9EYHhsq/wPOtnsePu/a3PlvjAN9IG3tD"
    "Pdlrw++bwtf5F2LO7YpnFxoC2h6ZUtGp7SF6bZY3OjCQWx2GeHu959Hjxv/WlwjKsA72+sHnxs8Nn/4t4XNhONY/ewSdo9Dw"
    "ic+eafQeNfv/CGkMDQywqb5RnGseUM3c6DCYXu9D9/8BWwfLM1VxR/0AAAAASUVORK5CYII="
)


def _elf_banner_image(master):
    img = _icon("banner_elf", master=master)
    if img is not None:
        return img
    if "elf_banner" not in _icon_refs:
        try:
            _icon_refs["elf_banner"] = tk.PhotoImage(
                master=master, data=_ELF_BANNER_B64)
        except Exception:
            _icon_refs["elf_banner"] = None
    return _icon_refs["elf_banner"]


class PackageDialog(tk.Toplevel):
    """製作按鍵小精靈（DIALOG 351 標題、352 基本資訊欄位）。

    欄位照證據：請在這裡為您的小精靈加入使用說明、
    啟動小精靈後過 N 秒自動執行上面選中的腳本、默認中止熱鍵。
    result：None 或 dict(name, description, out_zip, include_ui,
    auto_run_seconds, auto_run_enabled, stop_hotkey, stop_hotkey_mod,
    scripts, selected_index, history_version, history_versions,
    icon_file, build_mode, …更多設置)
    """

    def __init__(self, parent, default_name="", default_out="",
                 default_script=""):
        parent = _live_parent(parent)
        super().__init__(parent)
        self.title("製作按鍵小精靈")
        self.configure(bg=COLOR_BG)
        _set_win_icon(self, "box")
        if parent is not None:
            self.transient(parent)
        self.result = None
        # Step15B 原 resizable(False) 800x730 在1057x762含標題溢出;改可縮放+最小
        # 清單57：加高並依螢幕夾限，底部按鈕列完整顯示
        _sw, _sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry("%dx%d" % (min(800, max(720, _sw - 40)),
                                  min(800, max(660, _sh - 80))))
        self.minsize(720, 640)
        # 藍色橫幅照原圖（bmp458）：按鍵小精靈 / 分享腳本的快樂＋人物
        banner = tk.Frame(self, bg="#0a4d99", height=66)  # Step14I 量測橫幅66px
        banner.pack(fill="x")
        banner.pack_propagate(False)
        _banner_img = _elf_banner_image(self)
        if _banner_img is not None:
            tk.Label(banner, image=_banner_img, bg="#0a4d99",
                     borderwidth=0).pack(anchor="center")
        else:   # 缺圖退回藍底白字，不崩潰
            tk.Label(banner, text="按鍵小精靈", font=("微軟正黑體", 20, "bold"),
                     bg="#0a4d99", fg="white").pack(side="left", padx=36, pady=8)
            tk.Label(banner, text="分享腳本的快樂", font=("微軟正黑體", 14),
                     bg="#0a4d99", fg="white").pack(side="right", padx=90, pady=14)
        # DIALOG 351/352/353：基本資訊 / 更多設置 兩頁籤
        notebook = ttk.Notebook(self)
        notebook.pack(fill="both", expand=True, padx=8, pady=(8, 6))
        form = ttk.Frame(notebook)
        notebook.add(form, text="基本資訊")
        more_outer = ttk.Frame(notebook)
        notebook.add(more_outer, text="更多設置")
        _more_canvas = tk.Canvas(more_outer, highlightthickness=0,
                                 yscrollincrement=24)
        self._more_canvas = _more_canvas
        _more_scroll = ttk.Scrollbar(more_outer, orient="vertical",
                                     command=_more_canvas.yview)
        _more_canvas.configure(yscrollcommand=_more_scroll.set)
        _more_scroll.pack(side="right", fill="y")
        _more_canvas.pack(side="left", fill="both", expand=True)
        more = ttk.Frame(_more_canvas)
        _more_win = _more_canvas.create_window((0, 0), window=more,
                                               anchor="nw")
        self._more_inner = more
        more.bind("<Configure>", lambda _e: _more_canvas.configure(
            scrollregion=(0, 0, max(_more_canvas.winfo_width(), 1),
                          max(more.winfo_reqheight(), 1))))
        _more_canvas.bind("<Configure>", lambda e: _more_canvas.itemconfigure(
            _more_win, width=e.width))
        # 小精靈名稱/輸出路徑原版基本資訊頁沒有，移至更多設置頁（功能不退步）
        self.name_var = tk.StringVar(value=default_name)
        self.out_var = tk.StringVar(value=default_out)
        self.ui_var = tk.BooleanVar(value=True)
        # DIALOG 352 腳本清單：下面是需要製作為小精靈的腳本檔案
        _scripts_frame = ttk.LabelFrame(
            form, text="下面是需要製作為小精靈的腳本檔案")
        _scripts_frame.pack(fill="x", padx=6, pady=(8, 4))
        _scripts_inner = ttk.Frame(_scripts_frame)
        _scripts_inner.pack(fill="x", padx=6, pady=6)
        # 列表欄位照原圖：序號 / 腳本檔案路徑
        _tree_style = ttk.Style(self)
        _tree_style.configure("Elf.Treeview", rowheight=22, font=FONT)
        _tree_style.configure("Elf.Treeview.Heading", font=FONT)
        self.scripts_list = ttk.Treeview(
            _scripts_inner, columns=("seq", "path"), show="headings",
            height=8, selectmode="extended", style="Elf.Treeview")
        self.scripts_list.heading("seq", text="序號")
        self.scripts_list.heading("path", text="腳本檔案路徑", anchor="w")
        self.scripts_list.column("seq", width=55, minwidth=55,
                                 stretch=False, anchor="center")
        self.scripts_list.column("path", width=500, minwidth=200,
                                 anchor="w")
        _elf_scroll = ttk.Scrollbar(_scripts_inner, orient="vertical",
                                    command=self.scripts_list.yview)
        self.scripts_list.configure(yscrollcommand=_elf_scroll.set)
        self._elf_scroll = _elf_scroll
        # Step16：按鈕欄與捲軸先以 side=right 保留寬度，expand 清單
        # 最後 pack，否則清單 req 寬佔滿把捲軸擠掉（視覺序不變）
        _default_script = default_script or (
            default_name if default_name.lower().endswith(".q") else "")
        if _default_script:
            self.scripts_list.insert("", "end", values=(1, _default_script))
            self.scripts_list.selection_set(self.scripts_list.get_children()[-1])
        # 右側圖示按鈕照原圖順序：＋ 增加 / × 移除 / 刪除所有 / 上移 / 下移
        _sbtns = ttk.Frame(_scripts_inner)
        _sbtns.pack(side="right", fill="y", padx=(8, 2))
        _elf_scroll.pack(side="right", fill="y")
        self.scripts_list.pack(side="left", fill="both", expand=True)
        self.script_count_var = tk.StringVar(value="")
        for _tip, _icon_name, _text, _fg, _cmd in (
                ("增加腳本", "plus", "＋", "#3aa655",
                 self._package_add_script),
                ("移除", "delete", "✕", "#888888",
                 lambda: self._package_move_script(0)),
                ("移除所有", "img_delete", "✕", "#d43a2f",
                 lambda: self._package_move_script(9)),
                ("上移", "up", "↑", "#888888",
                 lambda: self._package_move_script(-1)),
                ("下移", "down", "↓", "#888888",
                 lambda: self._package_move_script(1))):
            _img = _icon(_icon_name, master=self) if _icon_name else None
            _btn = tk.Button(
                _sbtns, image=_img, text="" if _img is not None else _text,
                font=("微軟正黑體", 14, "bold"), fg=_fg,
                # 有圖時 width/height 為像素，無圖退回文字時為字元數
                width=30 if _img is not None else 3,
                height=26 if _img is not None else 1,
                relief="flat", borderwidth=0, highlightthickness=0,
                cursor="hand2", command=_cmd)
            _btn.pack(pady=5)
            self._package_tooltip(_btn, _tip)
        ttk.Label(_sbtns, textvariable=self.script_count_var,
                  font=FONT_SMALL, wraplength=64,  # Step15B 原42使「腳本數:1」直排
                  justify="center").pack(pady=(6, 0))
        self._package_refresh_count()
        self.scripts_list.bind("<Delete>",
                               lambda _e: self._package_move_script(0))
        # MENU 570（歸屬推定：小精靈腳本清單）查看腳本/粘帖/全選
        self.scripts_list.bind("<Button-3>", self._package_list_menu)
        self.scripts_list.bind("<Control-a>",
                               lambda _e: self._package_select_all())
        # DIALOG 352 同一列：啟動小精靈後過 N 秒自動執行上面選中的腳本
        # ＋ 默認中止熱鍵 F12
        row = ttk.Frame(form)
        row.pack(fill="x", padx=14, pady=8)
        self.auto_run_enabled = tk.BooleanVar(value=False)
        ttk.Checkbutton(row, text="啟動小精靈後過",
                        variable=self.auto_run_enabled).pack(side="left")
        self.auto_run_var = tk.StringVar(value="0")
        ttk.Spinbox(row, from_=0, to=3600, width=6, font=FONT,
                    textvariable=self.auto_run_var).pack(side="left", padx=6)
        ttk.Label(row, text="秒自動執行上面選中的腳本",
                  font=FONT).pack(side="left")
        ttk.Label(row, text="默認中止熱鍵", font=FONT).pack(
            side="left", padx=(36, 8))
        self.stop_capture = HotkeyCapture(row, 123, 0, width=10)
        self.stop_capture.pack(side="left")
        # DIALOG 352 使用說明群組(6,154)：捲軸文字框＋右側歷史記錄
        _desc_frame = ttk.LabelFrame(
            form, text="請在這裡為您的小精靈加入使用說明")
        _desc_frame.pack(fill="both", expand=True, padx=6, pady=(2, 8))
        _desc_inner = ttk.Frame(_desc_frame)
        _desc_inner.pack(fill="both", expand=True, padx=6, pady=6)
        _desc_scroll = ttk.Scrollbar(_desc_inner, orient="vertical")
        self.desc_text = tk.Text(_desc_inner, width=62, height=7, font=FONT,
                                 bg="white", relief="sunken", borderwidth=1,
                                 yscrollcommand=_desc_scroll.set)
        _desc_scroll.configure(command=self.desc_text.yview)
        # STRING 62182 使用說明模板原文
        self.desc_text.insert(
            "1.0",
            "【功能說明】\n<說明您的腳本是做什麼用的>\n"
            "舉例：這個腳本可以模擬滑鼠左鍵的點擊動作，對於每天要用右手食指"
            "點擊滑鼠上千次的人很有用哦。\n\n"
            "【使用說明】\n<說明您的腳本應該怎麼去用>\n"
            "舉例：按熱鍵一下，即可模擬點擊滑鼠左鍵一次。")
        self._desc_scroll = _desc_scroll
        # 右側歷史記錄（DIALOG 352：歷史記錄＋添加/刪除，值由 1 起）
        _hist = ttk.Frame(_desc_inner)
        # Step16：歷史欄與捲軸先 side=right 保留寬度，說明框最後 pack
        _hist.pack(side="right", fill="y", padx=(10, 2))
        _desc_scroll.pack(side="right", fill="y")
        self.desc_text.pack(side="left", fill="both", expand=True)
        ttk.Label(_hist, text="歷史記錄", font=FONT).pack(pady=(0, 4))
        self.history_var = tk.StringVar(value="1")
        self.history_combo = ttk.Combobox(
            _hist, textvariable=self.history_var, values=("1",),
            width=4, font=FONT, state="readonly")
        self.history_combo.pack(pady=(0, 6))
        for _tip, _icon_name, _text, _fg, _cmd in (
                ("添加", "plus", "＋", "#3aa655", self._package_history_add),
                ("刪除", "delete", "✕", "#d43a2f",
                 self._package_history_delete)):
            _img = _icon(_icon_name, master=self)
            _btn = tk.Button(
                _hist, image=_img, text="" if _img is not None else _text,
                font=("微軟正黑體", 14, "bold"), fg=_fg,
                # 有圖時 width/height 為像素，無圖退回文字時為字元數
                width=30 if _img is not None else 3,
                height=26 if _img is not None else 1,
                relief="flat", borderwidth=0, highlightthickness=0,
                cursor="hand2", command=_cmd)
            _btn.pack(pady=5)
            self._package_tooltip(_btn, _tip)
        # 更多設置頁首：小精靈名稱/輸出 zip 路徑（原基本資訊頁無此二欄，
        # 為保留製作功能移至此頁）
        for _label, _var in (("小精靈名稱：", self.name_var),
                             ("輸出路徑：", self.out_var)):
            row = ttk.Frame(more)
            row.pack(fill="x", padx=8, pady=(8, 2))
            ttk.Label(row, text=_label, font=FONT, width=16).pack(side="left")
            ttk.Entry(row, textvariable=_var, width=40,
                      font=FONT).pack(side="left", fill="x", expand=True)  # Step15B
            if _var is self.out_var:
                ttk.Button(row, text="瀏覽…", command=self._browse).pack(
                    side="left", padx=6)
        # 輸出格式（清單54）：預設 exe 單檔，免 PyInstaller
        row = ttk.Frame(more)
        row.pack(fill="x", padx=8, pady=(8, 2))
        ttk.Label(row, text="輸出格式：", font=FONT, width=16).pack(side="left")
        self.build_mode_var = tk.StringVar(
            value="exe（單一執行檔，免安裝 Python）")
        ttk.Combobox(row, textvariable=self.build_mode_var, state="readonly",
                     width=46, font=FONT,
                     values=("exe（單一執行檔，免安裝 Python）",
                             "zip（原始碼包，附 build_elf.bat）")).pack(side="left")
        # 更多設置頁：DIALOG 351 請在這裡選擇按鍵小精靈模版(16,292)；
        # STRING 62018 免費型/會員型/商業型
        ttk.Label(more, text="請在這裡選擇按鍵小精靈模版",
                  font=FONT).pack(anchor="w", padx=8, pady=(10, 4))
        self.elf_type_var = tk.StringVar(
            value="免費型（免費使用；帶兄弟軟體廣告條）")
        ttk.Combobox(more, textvariable=self.elf_type_var, state="readonly",
                     width=52, font=FONT,
                     values=("免費型（免費使用；帶兄弟軟體廣告條）",
                             "會員型（會員使用；可自己定制廣告條和界面）",
                             "商業型（申請使用；增加了小精靈註冊功能）")).pack(
                                 fill="x", padx=8, pady=2)  # Step15B 伸展
        ttk.Checkbutton(more, variable=self.ui_var,
                        text="包含界面表單（腳本有界面設計/UserVar 時，"
                             "小精靈運行前顯示設置）").pack(
                                 anchor="w", padx=8, pady=(8, 2))
        # 更多設置欄位照 STRING：小精靈標題 62183（說明 62205）、
        # 方案名 62165/默認方案 62164（說明 62166）、
        # 自訂設定檔名 62196（說明 62197）
        self.elf_title_var = tk.StringVar(value=default_name)
        self.scheme_var = tk.StringVar(value="默認方案")
        self.config_name_var = tk.StringVar(value="")
        for label, var, hint in (
                ("小精靈標題", self.elf_title_var,
                 "小精靈軟體的視窗標題，如果不設置標題，將會以小精靈EXE名作為標題。"),
                ("方案名", self.scheme_var,
                 "保存設置方案的檔案名，每次製作小精靈成功後將自動保存方案。"),
                ("自訂設定檔名", self.config_name_var,
                 "用來保存用戶自定義變數的設定檔名，一般情況下不需要修改。")):
            row = ttk.Frame(more)
            row.pack(fill="x", padx=8, pady=2)
            ttk.Label(row, text=label, font=FONT, width=16).pack(side="left")
            ttk.Entry(row, textvariable=var, width=40,
                      font=FONT).pack(side="left", fill="x", expand=True)  # Step15B
            ttk.Label(more, text=hint, font=FONT_SMALL,
                      foreground="#666666").pack(anchor="w", padx=(24, 8))
        # 更多設置勾選照 STRING 原文（預設未勾選：模板無勾選狀態證據）
        self.elf_options = {}
        options = (
            ("auto_package_plugins", "自動打包插件"),      # STRING 62184
            ("enhanced_machine_code", "使用增強型機器碼"),  # STRING 62186
            ("member_no_ads", "會員去廣告"),               # STRING 62191
            ("support_trial", "支援小精靈試用"),           # STRING 62193
            ("file_self_check", "支援文件自校驗"),         # STRING 62226
            ("show_message_page", "顯示留言頁面"),         # STRING 62228
            ("hide_setup_tab", "隱藏[設置]標籤頁"),        # STRING 62171
        )
        grid = ttk.Frame(more)
        grid.pack(fill="x", padx=8, pady=(6, 2))
        for i, (key, label) in enumerate(options):
            var = tk.BooleanVar(value=False)
            self.elf_options[key] = var
            ttk.Checkbutton(grid, variable=var, text=label).grid(
                row=i // 2, column=i % 2, sticky="w", padx=(0, 24), pady=2)
        # 勾選項說明 STRING 62185/62187/62192/62194/62227/62229/62206
        ttk.Label(
            more, font=FONT_SMALL, foreground="#666666", justify="left",
            wraplength=540,
            text="自動打包插件：自動打包腳本中所使用到的插件，該插件必須放在"
                 "按鍵精靈plugin目錄下。\n"
                 "使用增強型機器碼：更加嚴格的機器碼判定方案，一旦用戶的CPU"
                 "或者主機板或者網卡發生了變化，機器碼將變化。使用者重做系統，"
                 "機器碼也會變化。\n"
                 "會員去廣告：去掉小精靈自帶的廣告資訊，註冊成為按鍵精靈會員"
                 "後可以使用此功能。\n"
                 "支援小精靈試用：開啟小精靈的試用功能，需要在小精靈後臺設置"
                 "試用註冊碼，小精靈後臺->註冊碼管理->試用註冊碼管理。\n"
                 "支援文件自校驗：該功能會檢查小精靈檔的完整性，保證小精靈檔"
                 "不被惡意修改。如果您需要對小精靈檔進行修改，請不要使用此功能。\n"
                 "顯示留言頁面：開啟小精靈的留言功能，會在小精靈中新增一個留言"
                 "標籤頁，小精靈使用者可以在標籤頁中添加留言，並發送到小精靈"
                 "後臺。\n"
                 "隱藏[設置]標籤頁：是否隱藏小精靈裡的設置標籤頁。").pack(
                     fill="x", padx=8, pady=(4, 2))  # Step15B
        # 清單44 試用接線：原版只有支援試用開關、試用註冊碼在
        # 後臺設置（STRING 62193/62194）；本版作者另填分鐘數才
        # 啟用本機計時，單位分鐘僅弱推定，0=只記錄開關不計時。
        self.trial_time_var = tk.StringVar(value="0")
        _trial_row = ttk.Frame(more)
        _trial_row.pack(fill="x", padx=8, pady=(2, 2))
        ttk.Label(_trial_row, text="試用時間（分鐘，弱推定）",
                  font=FONT, width=24).pack(side="left")
        ttk.Entry(_trial_row, textvariable=self.trial_time_var,
                  width=10, font=FONT).pack(side="left")
        ttk.Label(more, text="勾「支援小精靈試用」並填 >0 才啟用本機"
                             "試用計時；原版試用註冊碼在小精靈後臺設置，"
                             "TrialTime 單位分鐘僅弱推定、非證實。",
                  font=FONT_SMALL, foreground="#666666",
                  wraplength=540, justify="left").pack(
                      anchor="w", padx=(24, 8))
        # 設置內容顯示方式 STRING 62170/62172/62195
        ttk.Label(more, text="設置內容顯示", font=FONT_BOLD).pack(
            anchor="w", padx=8, pady=(10, 2))
        self.setup_display_var = tk.StringVar(
            value="顯示所有腳本的設置內容")
        for _text in ("只顯示第一個腳本的設置內容",
                      "隱藏所有腳本的設置內容",
                      "顯示所有腳本的設置內容"):
            ttk.Radiobutton(more, text=_text,
                            variable=self.setup_display_var,
                            value=_text).pack(anchor="w", padx=16, pady=1)
        # 自定義背景圖/軟體圖示/託盤圖示 STRING 62168/62188/62223
        self.background_var = tk.StringVar(value="")
        self.icon_var = tk.StringVar(value="")
        self.tray_icon_var = tk.StringVar(value="")
        for _label, _var, _hint, _types in (
                ("自定義背景圖", self.background_var,
                 "自定義小精靈的軟體背景圖，尺寸和規格參見按鍵精靈mmt目錄下"
                 "的mymacro.bmp檔，推薦圖片尺寸為633*443。",
                 [("BMP影像檔", "*.bmp"), ("所有檔", "*.*")]),
                ("設置軟體圖示", self.icon_var,
                 "小精靈軟體圖示，圖示要求：圖示至少包含48x48、32x32、"
                 "16x16大小的文件。",
                 [("圖示檔", "*.ico"), ("所有檔", "*.*")]),
                ("設置運行時託盤圖示", self.tray_icon_var,
                 "小精靈腳本運行時託盤圖示。圖示要求：必須包含16x16大小"
                 "的圖示檔。",
                 [("圖示檔", "*.ico"), ("所有檔", "*.*")])):
            row = ttk.Frame(more)
            row.pack(fill="x", padx=8, pady=2)
            ttk.Label(row, text=_label, font=FONT, width=16).pack(side="left")
            ttk.Entry(row, textvariable=_var, width=34,
                      font=FONT).pack(side="left")
            ttk.Button(
                row, text="瀏覽…",
                command=lambda v=_var, t=_types, l=_label:
                self._package_browse_file(v, l, t)).pack(
                    side="left", padx=6)
            ttk.Label(more, text=_hint, font=FONT_SMALL,
                      foreground="#666666", wraplength=520,
                      justify="left").pack(anchor="w", padx=(24, 8))
        # 自定義廣告條/百寶箱/小精靈類型/腳本標籤頁
        # STRING 62177/62210/62198/62200
        self.ad_banner_var = tk.StringVar(value="")
        self.elf_category_var = tk.StringVar(value="")
        self.script_tab_var = tk.StringVar(value="")
        for _label, _var, _hint in (
                ("自定義廣告條", self.ad_banner_var, ""),
                ("小精靈類型", self.elf_category_var,
                 "區分不同類型的小精靈，僅作數據統計用，一般不需要修改。"),
                ("腳本標籤頁", self.script_tab_var,
                 "設置腳本標籤頁的顯示方式。")):
            row = ttk.Frame(more)
            row.pack(fill="x", padx=8, pady=2)
            ttk.Label(row, text=_label, font=FONT, width=16).pack(side="left")
            ttk.Entry(row, textvariable=_var, width=40,
                      font=FONT).pack(side="left", fill="x", expand=True)  # Step15B
            if _hint:
                ttk.Label(more, text=_hint, font=FONT_SMALL,
                          foreground="#666666").pack(
                              anchor="w", padx=(24, 8))
        self.baibao_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(more, text="是否使用百寶箱專版",
                        variable=self.baibao_var).pack(
                            anchor="w", padx=16, pady=(4, 0))
        ttk.Label(more, text="0為不使用定制，1為使用百寶箱專版。",
                  font=FONT_SMALL, foreground="#666666").pack(
                      anchor="w", padx=(24, 8))
        # 商業型小精靈附加設置 STRING 62173/62174/62175/62178/62180
        ttk.Label(more, text="商業型小精靈附加設置", font=FONT_BOLD).pack(
            anchor="w", padx=8, pady=(10, 2))
        self.author_account_var = tk.StringVar(value="")
        self.author_password_var = tk.StringVar(value="")
        self.elf_number_var = tk.StringVar(value="")
        self.elf_version_var = tk.StringVar(value="0")
        for _label, _var, _hint, _show in (
                ("作者帳號", self.author_account_var,
                 "商業小精靈作者帳號，申請商業小精靈請訪問 www.xiaojl.com。",
                 ""),
                ("作者密碼", self.author_password_var,
                 "商業小精靈帳號的密碼，申請商業小精靈請訪問 www.xiaojl.com。",
                 "*"),
                ("小精靈編號", self.elf_number_var,
                 "商業小精靈編號，6位元字母或數位，大小寫有區別，編號可"
                 "登錄作者平臺查看。", ""),
                ("小精靈升級版本", self.elf_version_var,
                 "用來升級的小精靈版本資訊，只能是0~9999的整數，如果沒有"
                 "申請升級服務，可以填0。", "")):
            row = ttk.Frame(more)
            row.pack(fill="x", padx=8, pady=2)
            ttk.Label(row, text=_label, font=FONT, width=16).pack(side="left")
            ttk.Entry(row, textvariable=_var, width=40, font=FONT,
                      show=_show).pack(side="left")
            ttk.Label(more, text=_hint, font=FONT_SMALL,
                      foreground="#666666", wraplength=520,
                      justify="left").pack(anchor="w", padx=(24, 8))
        ttk.Label(more, text="打包內容：多腳本（scripts/）、執行引擎、啟動小精靈.bat、"
                             "build_elf.bat、使用說明、小精靈.ini、elf.ico。",
                  font=FONT_SMALL, foreground="#666666").pack(
                      anchor="w", padx=8)
        bottom = ttk.Frame(self)
        bottom.pack(side="bottom", fill="x", padx=16, pady=(4, 14))
        # 清單57：底部列先保留高度，notebook 重新 pack 填剩餘空間
        notebook.pack_forget()
        notebook.pack(fill="both", expand=True, padx=8, pady=(8, 6))
        # DIALOG 351 id=1193 申請商業小精靈，月入3000攻略！
        ttk.Label(bottom, text="申請商業小精靈，月入3000攻略！",
                  font=FONT_SMALL, foreground="#0645ad").pack(side="left")
        # DIALOG 351 退出按鈕 id=2 285,300
        ttk.Button(bottom, text="退出", width=12,
                   command=self.destroy).pack(side="right", padx=4)
        ttk.Button(bottom, text="製作", width=12,
                   command=self._ok).pack(side="right", padx=4)
        # Step16：更多設置任意子控件滾輪捲整頁
        bind_wheel_scroll(self._more_inner, self._more_canvas)
        bind_wheel_scroll(self._more_canvas, self._more_canvas,
                          recursive=False)
        center_window(self, parent)
        self.grab_set()

    def _package_tooltip(self, widget, text):
        """圖示按鈕的懸停提示（原版按鈕文字：增加腳本/移除/…）。"""
        tip = [None]

        def _show(_event):
            if tip[0] is not None:
                return
            win = tk.Toplevel(widget)
            win.overrideredirect(True)
            tk.Label(win, text=text, font=FONT_SMALL, bg="#ffffe1",
                     relief="solid", borderwidth=1, padx=4).pack()
            win.geometry("+%d+%d" % (widget.winfo_rootx() + 32,
                                     widget.winfo_rooty()))
            tip[0] = win

        def _hide(_event):
            if tip[0] is not None:
                tip[0].destroy()
                tip[0] = None

        widget.bind("<Enter>", _show)
        widget.bind("<Leave>", _hide)
        widget.bind("<ButtonPress>", _hide)

    def _package_scripts(self):
        return [self.scripts_list.set(item, "path")
                for item in self.scripts_list.get_children()]

    def _package_refresh_count(self):
        # 序號欄依目前順序重編；腳本數照 DIALOG 352
        for seq, item in enumerate(self.scripts_list.get_children(), 1):
            self.scripts_list.set(item, "seq", seq)
        self.script_count_var.set(
            "腳本數：\n%d" % len(self.scripts_list.get_children()))

    def _package_add_script(self):
        paths = filedialog.askopenfilenames(
            title="增加腳本", parent=self,
            # STRING 62136 腳本檔案(*.Q)
            filetypes=[("腳本檔案(*.Q)", "*.Q"), ("所有檔", "*.*")])
        item = None
        _existing = set(self._package_scripts())
        for path in paths or ():
            if path in _existing:
                continue  # 同一腳本不重複加入清單
            _existing.add(path)
            item = self.scripts_list.insert(
                "", "end",
                values=(len(self.scripts_list.get_children()) + 1, path))
        if item is not None:
            self.scripts_list.selection_set(item)
            self.scripts_list.see(item)
            self._package_refresh_count()

    def _package_list_menu(self, event):
        iid = self.scripts_list.identify_row(event.y)
        if iid and iid not in self.scripts_list.selection():
            self.scripts_list.selection_set(iid)
        menu = tk.Menu(self, tearoff=0, font=FONT)
        menu.add_command(label="查看腳本",
                         command=self._package_view_script)
        menu.add_separator()
        menu.add_command(label="粘帖",
                         command=self._package_paste_scripts)
        menu.add_command(label="全選",
                         command=self._package_select_all)
        menu.tk_popup(event.x_root, event.y_root)

    def _package_select_all(self):
        self.scripts_list.selection_set(
            self.scripts_list.get_children())

    def _package_view_script(self):
        sel = self.scripts_list.selection()
        if not sel:
            messagebox.showinfo("查看腳本", "請先選擇一個腳本！",
                                parent=self)  # STRING 61930
            return
        path = self.scripts_list.set(sel[0], "path")
        try:
            from qm_script import decode_text
            with open(path, "rb") as fh:
                text = decode_text(fh.read())
        except OSError as exc:
            messagebox.showerror(
                "查看腳本",
                "您選擇的檔不存在，不能添加，請重新選擇\n%s" % exc,
                parent=self)  # STRING 62308
            return
        show_text_dialog(self, "查看腳本 — %s" % os.path.basename(path),
                         text)

    def _package_paste_scripts(self):
        """粘帖：剪貼板每行一個腳本路徑加入清單（不存在者略過並提示）。"""
        try:
            raw = self.clipboard_get()
        except tk.TclError:
            raw = ""
        existing = set(self._package_scripts())
        added, missing = 0, []
        for line in str(raw or "").splitlines():
            path = line.strip().strip('"')
            if not path or path in existing:
                continue
            if not os.path.isfile(path):
                missing.append(path)
                continue
            existing.add(path)
            self.scripts_list.insert(
                "", "end",
                values=(len(self.scripts_list.get_children()) + 1, path))
            added += 1
        self._package_refresh_count()
        if missing:
            messagebox.showwarning(
                "粘帖",
                "您選擇的檔不存在，不能添加，請重新選擇\n%s"
                % "\n".join(missing), parent=self)  # STRING 62308
        elif not added:
            messagebox.showinfo(
                "粘帖", "剪貼板沒有可加入的腳本路徑（每行一個路徑）。",
                parent=self)

    def _package_move_script(self, delta):
        children = self.scripts_list.get_children()
        sel = self.scripts_list.selection()
        if delta == 9:   # 移除所有
            self.scripts_list.delete(*children)
        elif sel:
            item = sel[0]
            idx = children.index(item)
            if delta == 0:   # 移除（多選時全刪，MENU 570 全選後可用）
                self.scripts_list.delete(*sel)
                rest = self.scripts_list.get_children()
                if rest:
                    self.scripts_list.selection_set(
                        rest[min(idx, len(rest) - 1)])
            else:
                new = idx + delta
                if 0 <= new < len(children):
                    self.scripts_list.move(item, "", new)
                    self.scripts_list.selection_set(item)
        self._package_refresh_count()

    def _package_history_add(self):
        values, nxt = package_history_add(
            list(self.history_combo.cget("values")))
        self.history_combo.configure(values=tuple(values))
        self.history_var.set(nxt)

    def _package_history_delete(self):
        values, current = package_history_delete(
            list(self.history_combo.cget("values")), self.history_var.get())
        self.history_combo.configure(values=tuple(values))
        self.history_var.set(current)

    def _package_browse_file(self, var, title, filetypes):
        path = filedialog.askopenfilename(title=title, parent=self,
                                          filetypes=filetypes)
        if path:
            var.set(path)

    def _browse(self):
        _exe = self.build_mode_var.get().startswith("exe")
        _ext = ".exe" if _exe else ".zip"
        path = filedialog.asksaveasfilename(
            title="製作按鍵小精靈", defaultextension=_ext,
            filetypes=[("執行檔", "*.exe")] if _exe
            else [("壓縮檔", "*.zip")],
            initialfile=os.path.splitext(
                os.path.basename(self.out_var.get()))[0] + _ext
            if self.out_var.get() else "小精靈" + _ext,
            parent=self)
        if path:
            self.out_var.set(path)

    def _ok(self):
        name = self.name_var.get().strip()
        out = self.out_var.get().strip()
        if not name:
            messagebox.showwarning("製作按鍵小精靈", "請輸入小精靈名稱。",
                                   parent=self)
            return
        if not out:
            # STRING 62035 請選擇您要生成的小精靈的路徑
            messagebox.showwarning("製作按鍵小精靈",
                                   "請選擇您要生成的小精靈的路徑",
                                   parent=self)
            return
        _ext = ".exe" if self.build_mode_var.get().startswith("exe") \
            else ".zip"
        if not out.lower().endswith(_ext):
            out = os.path.splitext(out)[0] + _ext
        _scripts = self._package_scripts()
        if not _scripts:
            # STRING 62030 原文
            messagebox.showwarning("製作按鍵小精靈",
                                   "#1001：沒有選擇腳本檔案！",
                                   parent=self)
            return
        _missing = [p for p in _scripts if not os.path.isfile(p)]
        for _bad in _missing:
            # STRING 62162 原文（缺檔視為錯誤腳本，推定；
            # 確定=忽略續做 / 取消=中止製作）
            if not messagebox.askokcancel(
                    "製作按鍵小精靈",
                    '腳本 "%s" 存在錯誤，不能加入小精靈。\n'
                    "您 <確定> 要忽略這個腳本，繼續用其他腳本製作小精靈？\n"
                    "還是 <取消> 製作小精靈並查看錯誤情況？"
                    % os.path.basename(_bad),
                    parent=self):
                return
        if _missing:
            _scripts = [p for p in _scripts if os.path.isfile(p)]
            if not _scripts:
                messagebox.showwarning("製作按鍵小精靈",
                                       "#1001：沒有選擇腳本檔案！",
                                       parent=self)
                return
        # STRING 62326 製作小精靈的腳本不能超過100個
        if len(self._package_scripts()) > 100:
            if not messagebox.askyesno(
                    "製作按鍵小精靈",
                    "製作小精靈的腳本不能超過100個，點擊“是”則製作包含"
                    "前100個腳本的小精靈，是否繼續？", parent=self):
                return
        # 自定義背景圖須為 .bmp STRING 62301
        _bg = self.background_var.get().strip()
        if _bg and not _bg.lower().endswith(".bmp"):
            messagebox.showwarning(
                "製作按鍵小精靈",
                "#1030:您設置的背景圖不是有效的.bmp檔，不能正常顯示，"
                "請重新設置", parent=self)
            return
        # 圖示檔不存在/不是圖示檔 STRING 62225/62260
        for _icon_path in (self.icon_var.get().strip(),
                           self.tray_icon_var.get().strip()):
            if _icon_path and not os.path.isfile(_icon_path):
                if not messagebox.askyesno(
                        "製作按鍵小精靈", "圖示檔不存在，是否繼續製作小精靈？",
                        parent=self):
                    return
            elif _icon_path and not _icon_path.lower().endswith(".ico"):
                if not messagebox.askyesno(
                        "製作按鍵小精靈",
                        "檔不是圖示檔，是否製作小精靈？", parent=self):
                    return
        # 商業型驗證 STRING 62236/62096/62102
        if self.elf_type_var.get().startswith("商業型"):
            if not self.author_account_var.get().strip() or \
                    not self.author_password_var.get().strip():
                messagebox.showwarning(
                    "製作按鍵小精靈", "請填寫作者帳號和密碼", parent=self)
                return
            if not re.fullmatch(r"[A-Za-z0-9]{6}",
                                self.elf_number_var.get().strip()):
                messagebox.showwarning(
                    "製作按鍵小精靈", "#1008：小精靈編號輸入錯誤！",
                    parent=self)
                return
            try:
                _ver = int(self.elf_version_var.get() or 0)
                if not 0 <= _ver <= 9999:
                    raise ValueError
            except ValueError:
                messagebox.showwarning(
                    "製作按鍵小精靈",
                    "#1003：請填寫商業小精靈的版本號,只能是0~9999的整數，"
                    "如果沒有申請升級服務，可以填0。", parent=self)
                return
        # 免費型協議 STRING 62213
        if self.elf_type_var.get().startswith("免費型"):
            if not messagebox.askokcancel(
                    "製作按鍵小精靈",
                    "1.按鍵精靈官方授權使用者免費使用【免費型】小精靈進行"
                    "“自己使用”或“免費傳播”用途。\n"
                    "2.如需製作帶有商業銷售性質的小精靈軟體，請申請"
                    "【商業型】小精靈，網址：xjl.nishuoa.com\n"
                    "3.任何基於【免費型】小精靈的腳本銷售行為均屬違反軟體"
                    "授權協定，按鍵精靈官方有權封停小精靈的使用。\n\n"
                    "同意以上協議並製作小精靈，請點“確定”，否則請點“取消”。",
                    parent=self):
                return
        try:
            auto_secs = int(self.auto_run_var.get() or 0)
            if not 0 <= auto_secs <= 3600:
                raise ValueError
        except ValueError:
            messagebox.showwarning("製作按鍵小精靈",
                                   "自動執行秒數請輸入 0~3600 的整數。",
                                   parent=self)
            return
        # 舊消費者語意：auto_run_seconds>0 才自動；新欄位另給開關＋原始秒數
        auto_run = auto_secs if self.auto_run_enabled.get() else 0
        _sel = self.scripts_list.selection()
        _children = self.scripts_list.get_children()
        selected_index = _children.index(_sel[0]) if _sel else 0
        stop_vk, stop_mod = self.stop_capture.get()
        try:
            _trial_minutes = int(float(self.trial_time_var.get() or 0))
            if _trial_minutes < 0:
                raise ValueError
        except (TypeError, ValueError, OverflowError):
            messagebox.showwarning("製作按鍵小精靈",
                                   "設置的試用時間不正確！", parent=self)
            return
        self.result = {
            "name": name,
            "description": self.desc_text.get("1.0", "end").strip(),
            "out_zip": out, "include_ui": bool(self.ui_var.get()),
            "auto_run_seconds": auto_run,
            "auto_run_enabled": bool(self.auto_run_enabled.get()),
            "auto_run_seconds_raw": auto_secs,
            "selected_index": selected_index,
            "history_versions": list(self.history_combo.cget("values")),
            "build_mode": ("exe" if self.build_mode_var.get()
                           .startswith("exe") else "zip"),
            "elf_type": self.elf_type_var.get(),
            "elf_title": self.elf_title_var.get().strip(),
            "scheme_name": self.scheme_var.get().strip(),
            "config_filename": self.config_name_var.get().strip(),
            "scripts": _scripts[:100],  # 62162 忽略缺檔後清單
            "history_version": self.history_var.get(),
            "setup_display": self.setup_display_var.get(),
            "background_image": self.background_var.get().strip(),
            "icon_file": self.icon_var.get().strip(),
            "tray_icon_file": self.tray_icon_var.get().strip(),
            "ad_banner": self.ad_banner_var.get().strip(),
            "elf_category": self.elf_category_var.get().strip(),
            "script_tab": self.script_tab_var.get().strip(),
            "baibao": bool(self.baibao_var.get()),
            "trial_time": _trial_minutes,
            "author_account": self.author_account_var.get().strip(),
            "elf_number": self.elf_number_var.get().strip(),
            "elf_version": self.elf_version_var.get().strip(),
            **{key: bool(var.get())
               for key, var in self.elf_options.items()},
            "stop_hotkey": stop_vk, "stop_hotkey_mod": stop_mod}
        self.destroy()


def ask_package(parent, default_name="", default_out="", default_script=""):
    dlg = PackageDialog(_live_parent(parent), default_name, default_out,
                        default_script=default_script)
    dlg.wait_window(dlg)
    return dlg.result


# ---------------------------------------------------------------- 系統托盤（Windows）
class TrayIcon:
    """Windows 系統托盤圖示（ctypes Shell_NotifyIcon＋訊息迴圈執行緒）。

    用法：tray = TrayIcon(tooltip, on_show, on_exit,
                          get_scripts=..., on_run_script=...); tray.start()
    右鍵選單照原版 MENU 250：顯示主視窗/運行腳本▸/關閉按鍵精靈。
    非 Windows 或任何失敗時 start() 回傳 False，不拋例外、不崩潰。
    回呼在托盤執行緒觸發，呼叫端需自行轉回 UI 主執行緒（如 root.after）。
    """

    _WM_TRAY = 0x0400 + 20       # WM_APP + 20
    _IDM_SHOW = 1001
    _IDM_STOP_ALL = 1002         # 相容舊呼叫，MENU 250 無此項不顯示
    _IDM_EXIT = 1003
    _IDM_RUN_BASE = 2000         # 運行腳本子選單項目 id 起始

    def __init__(self, tooltip="按鍵精靈", on_show=None, on_stop_all=None,  # STRING 119
                 on_exit=None, get_scripts=None, on_run_script=None,
                 is_visible=None):
        self.tooltip = tooltip
        self.on_show = on_show
        self.on_stop_all = on_stop_all
        self.on_exit = on_exit
        self.get_scripts = get_scripts        # () -> [(顯示名, path), ...]
        self.on_run_script = on_run_script    # (path) -> None
        self.is_visible = is_visible          # () -> bool 主視窗可見（清單34）
        self._run_paths = []
        self._thread = None
        self._hwnd = None
        self._running = False
        self.available = False

    def start(self):
        import sys
        if sys.platform != "win32":
            return False
        if self._thread is not None:
            return self.available
        ready = threading.Event()
        self._thread = threading.Thread(target=self._run, args=(ready,),
                                        daemon=True, name="TrayIcon")
        self._thread.start()
        ready.wait(timeout=3)
        return self.available

    def stop(self):
        if self._hwnd:
            try:
                import ctypes
                ctypes.windll.user32.PostMessageW(self._hwnd, 0x0010, 0, 0)  # WM_CLOSE
            except Exception:
                pass
        self._running = False

    def _run(self, ready):
        try:
            self._message_loop(ready)
        except Exception:
            self.available = False
            ready.set()

    def _message_loop(self, ready):
        import ctypes
        from ctypes import wintypes
        user32 = ctypes.windll.user32
        shell32 = ctypes.windll.shell32
        kernel32 = ctypes.windll.kernel32
        hinstance = kernel32.GetModuleHandleW(None)
        class_name = "QM9TrayWindow"

        WNDPROC = ctypes.WINFUNCTYPE(ctypes.c_longlong, wintypes.HWND,
                                     wintypes.UINT, wintypes.WPARAM,
                                     wintypes.LPARAM)

        class WNDCLASS(ctypes.Structure):
            _fields_ = [("style", wintypes.UINT),
                        ("lpfnWndProc", WNDPROC),
                        ("cbClsExtra", ctypes.c_int),
                        ("cbWndExtra", ctypes.c_int),
                        ("hInstance", wintypes.HINSTANCE),
                        ("hIcon", wintypes.HICON),
                        ("hCursor", wintypes.HCURSOR),
                        ("hbrBackground", wintypes.HBRUSH),
                        ("lpszMenuName", wintypes.LPCWSTR),
                        ("lpszClassName", wintypes.LPCWSTR)]

        class NOTIFYICONDATA(ctypes.Structure):
            _fields_ = [("cbSize", wintypes.DWORD),
                        ("hWnd", wintypes.HWND),
                        ("uID", wintypes.UINT),
                        ("uFlags", wintypes.UINT),
                        ("uCallbackMessage", wintypes.UINT),
                        ("hIcon", wintypes.HICON),
                        ("szTip", wintypes.WCHAR * 128),
                        ("dwState", wintypes.DWORD),
                        ("dwStateMask", wintypes.DWORD),
                        ("szInfo", wintypes.WCHAR * 256),
                        ("uTimeoutOrVersion", wintypes.UINT),
                        ("szInfoTitle", wintypes.WCHAR * 64),
                        ("dwInfoFlags", wintypes.DWORD),
                        ("guidItem", ctypes.c_byte * 16),
                        ("hBalloonIcon", wintypes.HICON)]

        tray = self

        def show_menu(hwnd):
            # MENU 250：顯示主視窗/運行腳本▸（請選擇要運行的腳本）/關閉按鍵精靈
            menu = user32.CreatePopupMenu()
            user32.AppendMenuW(menu, 0, tray._IDM_SHOW, "顯示主視窗")
            run_menu = user32.CreatePopupMenu()
            scripts = []
            if tray.get_scripts is not None:
                try:
                    scripts = list(tray.get_scripts() or [])
                except Exception:
                    scripts = []
            tray._run_paths = [path for _label, path in scripts]
            if scripts:
                for index, (label, _path) in enumerate(scripts):
                    user32.AppendMenuW(run_menu, 0,
                                       tray._IDM_RUN_BASE + index, label)
            else:
                # MENU 250 子選單預設項（停用）
                user32.AppendMenuW(run_menu, 0x0002, 65535,
                                   "請選擇要運行的腳本")
            # MF_POPUP = 0x0010
            user32.AppendMenuW(menu, 0x0010, run_menu, "運行腳本")
            user32.AppendMenuW(menu, 0, tray._IDM_EXIT, "關閉按鍵精靈")
            point = wintypes.POINT()
            user32.GetCursorPos(ctypes.byref(point))
            user32.SetForegroundWindow(hwnd)
            cmd = user32.TrackPopupMenu(
                menu, 0x0100 | 0x0002, point.x, point.y, 0, hwnd, None)
            user32.DestroyMenu(menu)
            tray._dispatch(cmd)

        def wnd_proc(hwnd, msg, wparam, lparam):
            if msg == tray._WM_TRAY:
                # 原版 handler 0x487530（清單34D）：左鍵按下還原；
                # 右鍵按下時視窗可見→還原、不可見→彈 MENU 250。
                if lparam == 0x0201:                # WM_LBUTTONDOWN
                    tray._dispatch(tray._IDM_SHOW)
                elif lparam == 0x0204:              # WM_RBUTTONDOWN
                    visible = False
                    if tray.is_visible is not None:
                        try:
                            visible = bool(tray.is_visible())
                        except Exception:
                            visible = False
                    if visible:
                        tray._dispatch(tray._IDM_SHOW)
                    else:
                        show_menu(hwnd)
                return 0
            if msg == 0x0010:                       # WM_CLOSE
                user32.DestroyWindow(hwnd)
                return 0
            if msg == 0x0002:                       # WM_DESTROY
                user32.PostQuitMessage(0)
                return 0
            return user32.DefWindowProcW(hwnd, msg, wparam, lparam)

        proc = WNDPROC(wnd_proc)
        wc = WNDCLASS()
        wc.lpfnWndProc = proc
        wc.hInstance = hinstance
        wc.lpszClassName = class_name
        user32.RegisterClassW(ctypes.byref(wc))
        hwnd = user32.CreateWindowExW(0, class_name, class_name, 0,
                                      0, 0, 0, 0, None, None, hinstance, None)
        if not hwnd:
            ready.set()
            return
        self._hwnd = hwnd
        nid = NOTIFYICONDATA()
        nid.cbSize = ctypes.sizeof(nid)
        nid.hWnd = hwnd
        nid.uID = 1
        nid.uFlags = 0x01 | 0x02 | 0x04    # NIF_MESSAGE | NIF_ICON | NIF_TIP
        nid.uCallbackMessage = self._WM_TRAY
        nid.hIcon = user32.LoadIconW(None, ctypes.cast(32512, wintypes.LPCWSTR))
        nid.szTip = self.tooltip[:127]
        if not shell32.Shell_NotifyIconW(0, ctypes.byref(nid)):  # NIM_ADD
            ready.set()
            return
        self.available = True
        self._running = True
        ready.set()
        msg = wintypes.MSG()
        try:
            while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
                user32.TranslateMessage(ctypes.byref(msg))
                user32.DispatchMessageW(ctypes.byref(msg))
        finally:
            shell32.Shell_NotifyIconW(2, ctypes.byref(nid))      # NIM_DELETE
            self.available = False
            self._running = False
            self._hwnd = None

    def _dispatch(self, cmd):
        if cmd >= self._IDM_RUN_BASE:
            index = cmd - self._IDM_RUN_BASE
            if 0 <= index < len(self._run_paths) \
                    and self.on_run_script is not None:
                try:
                    self.on_run_script(self._run_paths[index])
                except Exception:
                    pass
            return
        callback = {self._IDM_SHOW: self.on_show,
                    self._IDM_STOP_ALL: self.on_stop_all,
                    self._IDM_EXIT: self.on_exit}.get(cmd)
        if callback is not None:
            try:
                callback()
            except Exception:
                pass


# ---------------------------------------------------------------- 命令大全
def show_command_help(parent):
    """命令大全視窗：可搜尋命令清單＋說明（資料 qm_help，原版底部連結）。"""
    try:
        import qm_help
        commands = list(qm_help.all_commands())
    except Exception:
        qm_help = None
        commands = []
    parent = _live_parent(parent)
    win = tk.Toplevel(parent)
    win.title("命令大全")
    win.configure(bg="white")
    win.geometry("960x600")
    if parent is not None:
        win.transient(parent)
    _set_win_icon(win, "help")
    banner = tk.Frame(win, bg=COLOR_GREEN)
    banner.pack(fill="x")
    img = _icon("help", master=win, subsample=2)
    tk.Label(banner, image=img, text="" if img else "？", bg=COLOR_GREEN,
             fg="white", font=FONT_BOLD).pack(side="left", padx=(10, 2), pady=6)
    tk.Label(banner, text="命令大全", font=FONT_BOLD, bg=COLOR_GREEN,
             fg="white").pack(side="left", pady=6)
    tk.Label(banner, text="共 %d 條命令說明" % len(commands),
             font=FONT_SMALL, bg=COLOR_GREEN, fg="#d9f2e2").pack(
                 side="left", padx=10, pady=8)

    search_var = tk.StringVar()
    search_row = tk.Frame(win, bg="white")
    search_row.pack(fill="x", padx=10, pady=8)
    # DIALOG 363 id=1257「搜索命令」為按鈕（38x14），非標籤
    ttk.Button(search_row, text="搜索命令",
               command=lambda: refresh_list()).pack(side="left")
    search_entry = ttk.Entry(search_row, textvariable=search_var,
                             font=FONT, width=36)
    search_entry.pack(side="left", padx=4)
    search_entry.bind("<Return>", lambda _e: refresh_list())
    count_label = tk.Label(search_row, text="", font=FONT_SMALL,
                           bg="white", fg="#666666")
    count_label.pack(side="left", padx=6)

    body = tk.Frame(win, bg="white")
    body.pack(fill="both", expand=True, padx=10, pady=(0, 10))
    list_frame = tk.Frame(body, bg="white")
    list_frame.pack(side="left", fill="y")
    listbox = tk.Listbox(list_frame, font=FONT, width=30,
                         exportselection=False)
    list_scroll = ttk.Scrollbar(list_frame, orient="vertical",
                                command=listbox.yview)
    list_scroll.pack(side="right", fill="y")  # Step16 捲軸先 pack
    listbox.pack(side="left", fill="y", expand=True)
    listbox.configure(yscrollcommand=list_scroll.set)
    text = tk.Text(body, font=FONT, wrap="word", relief="groove", bd=1,
                   state="disabled")
    text_scroll = ttk.Scrollbar(body, orient="vertical",
                                command=text.yview)  # Step16 補捲軸
    text.configure(yscrollcommand=text_scroll.set)
    text_scroll.pack(side="right", fill="y")
    text.pack(side="left", fill="both", expand=True, padx=(8, 0))

    shown = []

    def refresh_list(*_args):
        keyword = search_var.get().strip().lower()
        # DIALOG 363 搜索命令：命令名與說明文字皆可搜
        shown[:] = [c for c in commands
                    if keyword in c.lower()
                    or (qm_help and keyword
                        in qm_help.get_help(c).lower())] \
            if keyword else list(commands)
        listbox.delete(0, "end")
        for name in shown:
            listbox.insert("end", name)
        count_label.configure(text="顯示 %d 條" % len(shown))
        if shown:
            listbox.selection_set(0)
            show_selected()
        else:
            # 舊版搜不到時右側還留上一條說明，看起來像有結果
            text.configure(state="normal")
            text.delete("1.0", "end")
            text.insert("end", "沒有符合「%s」的命令。" % keyword)
            text.configure(state="disabled")

    def show_selected(_event=None):
        sel = listbox.curselection()
        if not sel or sel[0] >= len(shown):
            return
        name = shown[sel[0]]
        help_text = qm_help.get_help(name) if qm_help else ""
        text.configure(state="normal")
        text.delete("1.0", "end")
        text.insert("end", "%s\n%s\n\n%s" % (
            name, "=" * max(10, len(name)),
            help_text or "（此命令尚無說明）"))
        text.configure(state="disabled")

    search_var.trace_add("write", refresh_list)
    listbox.bind("<<ListboxSelect>>", show_selected)
    refresh_list()
    center_window(win, parent)
    # STRING 62029「搜索 」：開啟即聚焦搜索框，Esc 關閉
    search_entry.focus_set()
    win.bind("<Escape>", lambda _e: win.destroy())
    return win
