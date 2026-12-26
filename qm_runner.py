# -*- coding: utf-8 -*-
"""按鍵精靈9 Python 復刻版 — 小精靈執行器（繁體中文、純 tkinter、套用原版 UI icon）。

用法：python qm_runner.py [腳本.Q]
未指定時自動尋找同目錄的「腳本.Q」，或同目錄第一個 .Q 檔案。
"""
import glob
import os
import queue
import time
import sys
import threading

import tkinter as tk
from tkinter import ttk, messagebox

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from qm_tools import (FONT, FONT_SMALL, FONT_BOLD, FONT_TITLE, CODE_FONT,
                      COLOR_BG, COLOR_BLUE, COLOR_GREEN, COLOR_GREEN_LIGHT,
                      UiBridge, UserVarPanel,
                      parse_uservars_safe, hotkey_display, center_window,
                      HotkeyModeListener,
                      package_history_add, package_history_delete)

IMPORT_ERRORS = []
try:
    import qm_icons
except Exception:  # 缺 qm_icons.py 時退回純文字
    qm_icons = None
try:
    from qm_script import load_q, parse_key, normalize_hotkey
except Exception as _e:
    IMPORT_ERRORS.append("qm_script 載入失敗：%s" % _e)
    load_q = parse_key = None
    normalize_hotkey = lambda vk, mod=0: (0, 0)  # noqa: E731
try:
    from qm_engine import QMEngine
except Exception as _e:
    IMPORT_ERRORS.append("qm_engine 載入失敗：%s" % _e)
    QMEngine = None
try:
    import qm_designer
except Exception as _e:
    IMPORT_ERRORS.append("qm_designer 載入失敗：%s" % _e)
    qm_designer = None
try:
    from qm_win32 import (Backend, HotkeyListener, hotkey_beep,
                           read_hotkey_beep)
except Exception as _e:
    IMPORT_ERRORS.append("qm_win32 載入失敗：%s" % _e)
    Backend = HotkeyListener = None
    hotkey_beep = read_hotkey_beep = None


# ---------------------------------------------------------------- 整個關閉停止腳本
# Step13（chang 實測）：整個關閉後應該停止腳本。舊 _close 只送 stop 就
# bridge.close()+root.destroy()，不 join 執行緒；引擎若卡在 UiBridge 的
# MessageBox/InputBox/call_in_main 等待（event.wait 無逾時），bridge 關閉
# 後佇列永遠沒人處理，執行緒殘留。以下 helper 供主視窗（按鍵精靈9.py）
# 與小精靈共用同一條關閉路徑：先停、join 限時等待（期間 pump GUI 讓
# bridge 處理收尾請求、反覆重送 stop），逾時仍殘留則由 main() 在
# mainloop 結束後強制結束程序，保證無殘留執行緒/hook。
SHUTDOWN_JOIN_TIMEOUT = 3.0


def _safe_int(value, fallback=0):
    if isinstance(value, bool):
        return fallback
    try:
        return int(float(str(value).strip())) if isinstance(value, str) \
            else int(value)
    except (TypeError, ValueError, OverflowError):
        return fallback


def engine_child_threads(engine):
    """引擎 BeginThread 子執行緒清單（engine._threads 的 ctx.thread）。"""
    threads = []
    _map = getattr(engine, "_threads", {})
    _ctxs = list(_map.values()) if isinstance(_map, dict) else \
        list(_map) if isinstance(_map, (list, tuple)) else []
    for ctx in _ctxs:
        thread = getattr(ctx, "thread", None)
        if thread is not None:
            threads.append(thread)
    return threads


def _stop_engine(engine):
    if engine is None:
        return
    try:
        engine.stop()   # 含 BeginThread 子執行緒 ctx.stop_event（qm_engine）
    except Exception:
        pass


def join_threads(threads, timeout=SHUTDOWN_JOIN_TIMEOUT, pump=None,
                 restop=None):
    """限時 join 全部執行緒；pump() 處理 GUI 事件（bridge 收尾），
    restop() 反覆重送停止（防 engine.run() 開頭清掉 stop_event 的競態、
    OnScriptExit 清 stop）。回傳逾時仍存活的執行緒清單。"""
    current = threading.current_thread()
    # 清單15C：timeout 非數字/inf/nan、threads 含不可雜湊/非執行緒
    # 原崩潰或永遠等待；只接受有 is_alive/join 的物件
    try:
        timeout = float(timeout)
    except (TypeError, ValueError):
        timeout = SHUTDOWN_JOIN_TIMEOUT
    if timeout != timeout or timeout == float("inf"):
        timeout = SHUTDOWN_JOIN_TIMEOUT
    _seen = set()
    pending = []
    for t in threads or []:
        if t is None or t is current or id(t) in _seen:
            continue
        if not (hasattr(t, "is_alive") and hasattr(t, "join")):
            continue
        _seen.add(id(t))
        pending.append(t)
    deadline = time.monotonic() + max(0.0, timeout)
    while True:
        pending = [t for t in pending if t.is_alive()]
        if not pending or time.monotonic() >= deadline:
            return pending
        if restop is not None:
            try:
                restop()
            except Exception:
                pass
        for thread in pending:
            thread.join(timeout=0.02)
        if pump is not None:
            try:
                pump()
            except Exception:
                pass


def shutdown_engine_threads(pairs, timeout=SHUTDOWN_JOIN_TIMEOUT,
                            pump=None, extra_threads=()):
    """停止並等待多組 (engine, thread[, stop_flag])。

    先設 stop_flag＋engine.stop()（含 BeginThread 子執行緒），再於總
    逾時內 join 主執行緒與子執行緒；等待期間 pump GUI 並反覆重送 stop。
    回傳逾時仍存活的執行緒清單（空清單＝全部已結束）。"""
    engines = []
    threads = list(extra_threads or ()) if isinstance(
        extra_threads, (list, tuple)) else []
    if isinstance(pairs, (str, bytes)) or not isinstance(
            pairs, (list, tuple)):
        pairs = []
    for pair in pairs:
        if isinstance(pair, (str, bytes)) or not hasattr(pair, "__len__"):
            continue
        engine = pair[0] if len(pair) > 0 else None
        thread = pair[1] if len(pair) > 1 else None
        stop_flag = pair[2] if len(pair) > 2 else None
        if stop_flag is not None:
            try:
                stop_flag.set()
            except Exception:
                pass
        if engine is not None:
            engines.append(engine)
            _stop_engine(engine)
        if thread is not None:
            threads.append(thread)

    def restop():
        for engine in engines:
            _stop_engine(engine)
            for child in engine_child_threads(engine):
                if child not in threads:
                    threads.append(child)

    restop()
    return join_threads(threads, timeout=timeout, pump=pump, restop=restop)


def listener_threads(listener):
    """熱鍵/托盤/錄製 listener 的背景執行緒（含內層 listener）。"""
    threads = []
    seen = set()
    stack = [listener]
    while stack:
        obj = stack.pop()
        if obj is None or id(obj) in seen:
            continue
        seen.add(id(obj))
        thread = getattr(obj, "_thread", None)
        if thread is not None:
            threads.append(thread)
        stack.append(getattr(obj, "_inner", None))
    return threads


def residual_threads():
    """主執行緒以外仍存活的執行緒（關閉後檢查殘留用）。"""
    main_thread = threading.main_thread()
    return [t for t in threading.enumerate()
            if t is not main_thread and t.is_alive()]


def force_exit_if_residual():
    """mainloop 已結束但仍有殘留執行緒（卡在插件/後端呼叫、OnScriptExit
    長迴圈等 stop 送不到的情況）時強制結束程序，避免關閉後腳本/hook
    繼續跑、托盤圖示殘留。正常全部停止時不動作。"""
    if residual_threads():
        os._exit(0)


def resource_base():
    """資源目錄：PyInstaller 單檔 exe 時為 sys._MEIPASS 解壓目錄，
    一般執行為 qm_runner.py 所在目錄（小精靈.ini/scripts/image 在此）。"""
    return getattr(sys, "_MEIPASS", None) or \
        os.path.dirname(os.path.abspath(__file__))


def load_elf_config(script_path=None, base_dir=None):
    """讀取小精靈.ini（製作小精靈時寫入，DIALOG 352/353 設定）。

    回傳 dict：name/elf_title/description/include_ui、auto_run_enabled
    （舊 ini 無此鍵時以秒數>0 推定）、auto_run_seconds、stop_hotkey(_mod)
    （默認中止熱鍵，製作預設 F12=123）、scripts=[{name,path 絕對路徑}]
    多腳本清單、selected_index 選中序號、history_version(s)、
    icon_file、elf_type、build_mode、extra（更多設置）、has_ini。
    尋找順序：base_dir → 腳本所在目錄 → resource_base()（exe 內嵌）。
    """
    import configparser
    import json
    config = {"name": "", "elf_title": "", "description": "",
              "include_ui": 1, "auto_run_enabled": 0, "auto_run_seconds": 0,
              "stop_hotkey": 0, "stop_hotkey_mod": 0,
              "selected_index": 0, "scripts": [],
              "history_version": "1", "history_versions": ["1"],
              "icon_file": "", "tray_icon_file": "", "elf_type": "",
              "build_mode": "zip", "extra": {}, "has_ini": False,
              "ini_dir": ""}
    folders = []
    if base_dir:
        folders.append(os.path.abspath(base_dir))
    if script_path:
        folders.append(os.path.dirname(os.path.abspath(script_path)))
    folders.append(resource_base())
    path = ini_dir = None
    for folder in dict.fromkeys(folders):
        cand = os.path.join(folder, "小精靈.ini")
        if os.path.isfile(cand):
            path, ini_dir = cand, folder
            break
    if not path:
        return config
    parser = configparser.RawConfigParser()
    try:
        if not (parser.read(path, encoding="utf-8")
                and parser.has_section("Elf")):
            return config
    except Exception:
        return config
    config["has_ini"] = True
    config["ini_dir"] = ini_dir

    def _get(key, fallback=""):
        return parser.get("Elf", key, fallback=fallback)

    def _int(key, fallback=0):
        try:
            return int(float(_get(key, str(fallback)) or fallback))
        except (TypeError, ValueError, OverflowError):
            return fallback

    config["name"] = _get("name").strip()
    config["elf_title"] = _get("elf_title").strip() or config["name"]
    config["description"] = _get("description")
    config["include_ui"] = 1 if _int("include_ui", 1) else 0
    # 自動執行秒數上限 3600（製作端驗證，清單14b 第29項）；
    # 損壞 ini 原可寫 999999 秒倒數像永遠不執行
    config["auto_run_seconds"] = min(
        3600, max(0, _int("auto_run_seconds", 0)))
    if parser.has_option("Elf", "auto_run_enabled"):
        config["auto_run_enabled"] = 1 if _int("auto_run_enabled", 0) else 0
    else:   # 舊版 ini：秒數>0 即自動執行
        config["auto_run_enabled"] = 1 if config["auto_run_seconds"] > 0 else 0
    # 清單9：小精靈.ini 中止熱鍵正規化（滑鼠碼保留、mod 遮罩）
    config["stop_hotkey"], config["stop_hotkey_mod"] = normalize_hotkey(
        _int("stop_hotkey", 0), _int("stop_hotkey_mod", 0))
    config["history_version"] = _get("history_version", "1") or "1"
    config["history_versions"] = list(dict.fromkeys(
        v.strip() for v in _get("history_versions", "").split(",")
        if v.strip())) or [config["history_version"]]
    config["icon_file"] = _get("icon_file")
    config["tray_icon_file"] = _get("tray_icon_file")
    config["elf_type"] = _get("elf_type")
    config["build_mode"] = _get("build_mode", "zip") or "zip"
    try:
        _extra = json.loads(_get("extra_json", "{}") or "{}")
        config["extra"] = _extra if isinstance(_extra, dict) else {}
    except Exception:
        config["extra"] = {}
    scripts = []
    # STRING 62326 小精靈腳本不超過100個；上限防損壞 ini 巨量迴圈
    for i in range(min(100, max(0, _int("scripts_count", 0)))):
        rel = _get("script%d_path" % i)
        if not rel:
            continue
        full = rel if os.path.isabs(rel) else os.path.join(ini_dir, rel)
        scripts.append({"name": _get("script%d_name" % i) or
                        os.path.splitext(os.path.basename(rel))[0],
                        "path": full})
    config["scripts"] = scripts
    selected = _int("selected_index", 0)
    config["selected_index"] = \
        min(max(selected, 0), len(scripts) - 1) if scripts else 0
    return config


def resolve_elf_scripts(config, fallback_path=None):
    """多腳本清單解析（純邏輯）：ini scripts 優先，否則單一 fallback。
    回傳 (scripts=[{name,path}], selected_index)。fallback 若與清單
    某項同檔名，選中改指該項（命令列指定腳本時）。"""
    _cfg = config if isinstance(config, dict) else {}
    scripts = [dict(s) for s in _cfg.get("scripts") or []
               if isinstance(s, dict) and s.get("path")]
    if not scripts:
        if fallback_path and isinstance(
                fallback_path, (str, os.PathLike)):
            scripts = [{"name": os.path.splitext(
                            os.path.basename(str(fallback_path)))[0],
                        "path": str(fallback_path)}]
        return scripts, 0
    selected = min(max(_safe_int(_cfg.get("selected_index", 0), 0), 0),
                   len(scripts) - 1)
    if fallback_path and isinstance(fallback_path, (str, os.PathLike)):
        base = os.path.basename(fallback_path)
        for i, item in enumerate(scripts):
            if os.path.abspath(item["path"]) == \
                    os.path.abspath(fallback_path) or \
                    os.path.basename(item["path"]) == base and \
                    base not in ("腳本.Q",):
                selected = i
                break
    return scripts, selected


def auto_run_plan(config):
    """自動執行計畫（純邏輯）：(enabled, seconds, selected_index)。
    enabled 且 seconds=0＝啟動後立即執行選中腳本（DIALOG 352 勾選＋0 秒）。"""
    config = config if isinstance(config, dict) else {}
    seconds = min(3600, max(0, _safe_int(
        config.get("auto_run_seconds"), 0)))
    if "auto_run_enabled" in config and config.get("has_ini", True):
        enabled = bool(config.get("auto_run_enabled"))
    else:
        enabled = seconds > 0
    selected = max(0, _safe_int(config.get("selected_index"), 0))
    return enabled, seconds, selected


def countdown_next(remaining):
    """倒數一秒（純邏輯）：回傳 (新剩餘, 是否到時該執行)。"""
    if isinstance(remaining, bool):
        remaining = -1
        return 0, True
    try:
        remaining = int(float(remaining)) - 1
    except (TypeError, ValueError, OverflowError):
        remaining = -1
    return max(remaining, 0), remaining <= 0


def stop_hotkey_for(config, general):
    """默認中止熱鍵（純邏輯）：製作設定優先；有 ini 但未設→F12(123，
    DIALOG 352 預設）；無 ini→腳本自身 StopHotkey。回傳 (vk, mod)。
    清單9：值正規化（'123.0'/mod 越界/滑鼠中止碼 32771 範例保留）；
    腳本 StopHotkey=0/非法→F12（STRING 62032 沒有指定中止熱鍵）。"""
    config = config if isinstance(config, dict) else {}
    general = general if isinstance(general, dict) else {}
    vk, mod = normalize_hotkey(config.get("stop_hotkey"),
                               config.get("stop_hotkey_mod"))
    if vk:
        return vk, mod
    if config.get("has_ini"):
        return 123, 0
    vk, mod = normalize_hotkey(general.get("StopHotkey", 123),
                               general.get("StopHotkeyMod", 0))
    return (vk, mod) if vk else (123, 0)


def hotkey_action(hotkey_id):
    """熱鍵 id→動作（純邏輯）：1 啟動/2 暫停繼續/3 中止。
    清單9：字串數字 id 可辨識，bool 不冒充 id=1。"""
    if isinstance(hotkey_id, bool):
        return None
    if isinstance(hotkey_id, float) and not hotkey_id.is_integer():
        return None
    try:
        hotkey_id = int(hotkey_id)
    except (TypeError, ValueError, OverflowError):
        return None
    return {1: "run", 2: "pause", 3: "stop"}.get(hotkey_id)


def dedupe_hotkey_specs(specs):
    """[(id, vk, mod)] 去重（純邏輯，清單9）：同 (vk,mod) 多動作時
    RegisterHotKey 只會成功一個、輪詢卻全觸發，行為不一致；
    統一保留優先序 中止(3)>暫停(2)>啟動(1)，其餘捨棄。
    回傳 (保留清單, 捨棄 id 清單)。"""
    best = {}
    dropped = []
    for spec in specs or []:
        try:
            hid, vk, mod = spec
        except (TypeError, ValueError):
            continue
        if isinstance(hid, bool) or not isinstance(hid, int):
            continue  # 清單15C：hid 非整數原比較崩潰/冒充 id
        vk, mod = normalize_hotkey(vk, mod)
        if not vk:
            dropped.append(hid)
            continue
        key = (vk, mod)
        if key in best:
            old = best[key]
            if hid > old[0]:
                dropped.append(old[0])
                best[key] = (hid, vk, mod)
            else:
                dropped.append(hid)
        else:
            best[key] = (hid, vk, mod)
    return sorted(best.values()), dropped

def move_script_entry(entries, index, delta):
    """腳本清單上移/下移（純邏輯，DIALOG 352）：回傳 (新清單, 新序號)，
    越界不動。delta=0 移除、delta=9 移除所有（製作對話框慣例）。"""
    if isinstance(entries, (str, bytes)) or not isinstance(
            entries, (list, tuple)):
        entries = []
    entries = list(entries)
    if isinstance(index, bool) or not isinstance(index, int) \
            or isinstance(delta, bool) or delta not in (-1, 0, 1, 9):
        return entries, (min(max(int(index), 0), len(entries) - 1)
                         if entries and isinstance(index, int) else 0)
    if delta == 9:
        return [], 0
    if not (0 <= index < len(entries)):
        # 清單8：序號越界原原樣回傳，呼叫端拿去選取會選到不存在
        # 的列；夾回有效範圍（空清單回 0）。
        return entries, (min(max(index, 0), len(entries) - 1)
                         if entries else 0)
    if delta == 0:
        entries.pop(index)
        return entries, min(index, len(entries) - 1) if entries else 0
    new = index + delta
    if not (0 <= new < len(entries)):
        return entries, index
    entries[index], entries[new] = entries[new], entries[index]
    return entries, new


def find_default_script():
    base = resource_base()
    config = load_elf_config(base_dir=base)
    scripts, selected = resolve_elf_scripts(config)
    if scripts:
        return scripts[selected]["path"]
    candidate = os.path.join(base, "腳本.Q")
    if os.path.isfile(candidate):
        return candidate
    found = sorted(glob.glob(os.path.join(base, "*.Q")) +
                   glob.glob(os.path.join(base, "*.q")))
    return found[0] if found else candidate



class RunnerWindow:
    """小精靈執行器：多腳本選單、自動執行倒數（可取消）、默認中止熱鍵、
    使用說明顯示；關閉＝停止目前腳本（含子執行緒）後才銷毀（Step13A，
    多腳本切換先停舊腳本，同理不殘留）。"""

    def __init__(self, root, script_path):
        self.root = root
        self.script_path = script_path
        self.qscript = None
        self.backend = None
        self.engine = None
        self._thread = None
        self._stop_flag = threading.Event()
        self._paused = False
        self.hotkeys = None
        self._closed = False
        self._auto_run_after_id = None
        self._auto_remaining = 0
        self._pending_switch = None
        self._hotkey_queue = queue.Queue()  # 熱鍵執行緒->主執行緒（tk 非執行緒安全）
        self.elf_config = load_elf_config(script_path)
        self.scripts, self.selected_index = resolve_elf_scripts(
            self.elf_config, script_path)
        if self.scripts:
            self.script_path = self.scripts[self.selected_index]["path"]

        root.title("小精靈")
        root.configure(bg=COLOR_BG)
        self._icons = {}
        if qm_icons is not None:
            qm_icons.set_window_icon(root, "app")
        root.geometry("680x600")
        root.minsize(560, 480)
        root.protocol("WM_DELETE_WINDOW", self._close)

        banner = tk.Frame(root, bg=COLOR_GREEN)
        banner.pack(fill="x")
        logo_img = self._icon("app_small")
        if logo_img is not None:
            tk.Label(banner, image=logo_img, bg=COLOR_GREEN).pack(
                side="left", padx=(12, 2), pady=10)
        banner_text = tk.Frame(banner, bg=COLOR_GREEN)
        banner_text.pack(side="left", fill="x", expand=True)
        self.title_label = tk.Label(banner_text, text="小精靈", font=FONT_TITLE,
                                    bg=COLOR_GREEN, fg="white")
        self.title_label.pack(anchor="w", padx=8, pady=(10, 2))
        self.desc_label = tk.Label(banner_text, text="", font=FONT_SMALL,
                                   bg=COLOR_GREEN, fg=COLOR_GREEN_LIGHT)
        self.desc_label.pack(anchor="w", padx=8)
        self.hotkey_label = tk.Label(banner_text, text="", font=FONT_SMALL,
                                     bg=COLOR_GREEN, fg=COLOR_GREEN_LIGHT)
        self.hotkey_label.pack(anchor="w", padx=8, pady=(0, 10))

        self.bridge = UiBridge(root, trace_cb=self._append_output)

        # 多腳本選單（DIALOG 352 清單的執行端）：選哪個跑哪個
        menu_row = ttk.Frame(root)
        menu_row.pack(fill="x", padx=10, pady=(10, 2))
        ttk.Label(menu_row, text="腳本：", font=FONT).pack(side="left")
        self.script_var = tk.StringVar()
        self.script_combo = ttk.Combobox(
            menu_row, textvariable=self.script_var, state="readonly",
            width=30, font=FONT,
            values=tuple("%d. %s" % (i + 1, item["name"])
                         for i, item in enumerate(self.scripts)))
        self.script_combo.pack(side="left", padx=4)
        self.script_combo.bind("<<ComboboxSelected>>",
                               self._on_script_selected)
        self.countdown_label = ttk.Label(menu_row, text="", font=FONT_BOLD,
                                         foreground="#c0392b")
        self.countdown_label.pack(side="left", padx=(12, 4))
        self.cancel_auto_btn = ttk.Button(
            menu_row, text="取消自動執行", command=self._cancel_auto,
            state="disabled")
        self.cancel_auto_btn.pack(side="left")
        # 使用說明（DIALOG 352 製作時填寫，執行端顯示）
        desc_frame = ttk.LabelFrame(root, text="使用說明")
        desc_frame.pack(fill="x", padx=10, pady=(4, 2))
        self.desc_text = tk.Text(desc_frame, height=4, font=FONT_SMALL,
                                 bg="white", relief="sunken", borderwidth=1,
                                 wrap="word", state="disabled")
        self.desc_text.pack(fill="both", expand=True, padx=4, pady=4)

        frame = ttk.LabelFrame(root, text="設置")
        frame.pack(fill="x", padx=10, pady=(10, 4))
        self.panel_holder = ttk.Frame(frame)
        self.panel_holder.pack(fill="both", expand=True, padx=4, pady=4)
        self.panel = None

        bar = ttk.Frame(root)
        bar.pack(fill="x", padx=10, pady=6)
        self.run_btn = ttk.Button(bar, text="運行", image=self._icon("run"), compound="left", command=self.run)
        self.run_btn.pack(side="left", padx=3)
        self.pause_btn = ttk.Button(bar, text="暫停", image=self._icon("pause"), compound="left", command=self.toggle_pause,
                                    state="disabled")
        self.pause_btn.pack(side="left", padx=3)
        self.stop_btn = ttk.Button(bar, text="中止", image=self._icon("stop"), compound="left", command=self.stop,
                                   state="disabled")
        self.stop_btn.pack(side="left", padx=3)
        # DIALOG 597「腳本工作管理員」（whatsnew 9.50 托盤腳本任務管理器）
        ttk.Button(bar, text="腳本工作管理員",
                   command=self._show_work_manager).pack(side="right", padx=3)

        # 狀態列先 pack 在底部，避免被 expand 的輸出區擠出視窗（633x443）
        self.status = ttk.Label(root, text="就緒", font=FONT_SMALL,
                                foreground="#444444", relief="sunken")
        self.status.pack(fill="x", side="bottom")
        out_frame = ttk.LabelFrame(root, text="運行輸出")
        out_frame.pack(fill="both", expand=True, padx=10, pady=(4, 6))
        self.output = tk.Text(out_frame, font=CODE_FONT, bg="white",
                              relief="sunken", borderwidth=1, state="disabled")
        self.output.pack(fill="both", expand=True, padx=4, pady=4)

        self._load(schedule_auto=True)
        self.root.after(50, self._poll_hotkeys)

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

    # ------------------------------------------------------------ 載入
    def _set_description(self, text):
        self.desc_text.configure(state="normal")
        self.desc_text.delete("1.0", "end")
        self.desc_text.insert("1.0", text or "（未填寫使用說明）")
        self.desc_text.configure(state="disabled")
        first = (text or "").strip().splitlines()
        self.desc_label.configure(text=first[0][:60] if first else "")

    def _load(self, schedule_auto=False):
        if IMPORT_ERRORS:
            self._append_output("【模組載入警告】" + "；".join(IMPORT_ERRORS))
            self.status.configure(text="模組載入失敗，請檢查檔案是否完整。")
        self._set_description(self.elf_config.get("description", ""))
        if self.scripts:
            self.script_combo.current(self.selected_index)
        if load_q is None:
            return
        if not os.path.isfile(self.script_path):
            self._append_output("找不到腳本檔案：%s" % self.script_path)
            self.status.configure(text="找不到腳本檔案。")
            self.run_btn.configure(state="disabled")
            return
        try:
            self.qscript = load_q(self.script_path)
        except Exception as exc:
            self._append_output("載入腳本失敗：%s" % exc)
            self.status.configure(text="載入腳本失敗。")
            self.run_btn.configure(state="disabled")
            return
        self.run_btn.configure(state="normal")
        desc = self.elf_config.get("elf_title") or \
            self.elf_config.get("name") or \
            getattr(self.qscript, "description", "") or \
            os.path.splitext(os.path.basename(self.script_path))[0]
        self.root.title(desc)  # STRING62205：標題即小精靈名
        self.title_label.configure(text=desc)
        general = dict(getattr(self.qscript, "general", {}) or {})
        # 默認中止熱鍵（製作設定，預設 F12）覆蓋每個腳本自身設定
        stop_vk, stop_mod = stop_hotkey_for(self.elf_config, general)
        general["StopHotkey"], general["StopHotkeyMod"] = stop_vk, stop_mod
        self.hotkey_label.configure(
            text="啟動熱鍵：%s　暫停/繼續熱鍵：%s　默認中止熱鍵：%s" % (
                hotkey_display(general.get("BeginHotkey", 121),
                               general.get("BeginHotkeyMod", 0)),
                hotkey_display(general.get("PauseHotkey", 0),
                               general.get("PauseHotkeyMod", 0)),
                hotkey_display(stop_vk, stop_mod)))
        for child in self.panel_holder.winfo_children():
            child.destroy()
        uservars = parse_uservars_safe(
            getattr(self.qscript, "script", "") or "")
        self.panel = UserVarPanel(self.panel_holder, uservars)
        self.panel.pack(fill="both", expand=True)
        if (qm_designer is not None and self.elf_config.get("include_ui", 1)
                and qm_designer.has_design(self.qscript)):
            ttk.Label(self.panel_holder,
                      text="此腳本有界面設計，運行前會彈出設置表單。",
                      font=FONT_SMALL, foreground="#178a47").pack(
                          anchor="w", padx=8, pady=4)
        if self.backend is None and Backend is not None:
            try:
                self.backend = Backend()
            except Exception as exc:
                self._append_output("後端初始化失敗：%s" % exc)
        if self.backend is not None:
            # F10回報：送鍵日誌接到運行輸出（節流在後端），
            # 分辨熱鍵未觸發 vs 已送鍵遊戲沒收到
            try:
                self.backend.on_input_log = self.bridge.trace
            except Exception:
                pass
        # F10回報：Enable=0（範例預設）主視窗全域熱鍵可能不觸發，
        # 明說提示；小精靈為明確選中腳本仍可手動運行，不改 Enable 值
        if str(general.get("Enable", "1")).strip() in ("0", "False", "否"):
            self._append_output(
                "提示：此腳本 Enable=0（未啟用）。主視窗中按啟動熱鍵"
                "可能沒反應，請先在主視窗勾選「有效」；小精靈仍可按"
                "「運行」或啟動熱鍵執行。")
        self._register_hotkeys(general)
        self._append_output("已載入腳本 %d/%d：%s" % (
            self.selected_index + 1, max(len(self.scripts), 1),
            self.script_path))
        # STRING 62250「啟動[%s] 中止[%s] 暫停[%s]」
        self.status.configure(text="啟動[%s]　中止[%s]　暫停[%s]" % (
            hotkey_display(general.get("BeginHotkey", 121),
                           general.get("BeginHotkeyMod", 0)),
            hotkey_display(stop_vk, stop_mod),
            hotkey_display(general.get("PauseHotkey", 0),
                           general.get("PauseHotkeyMod", 0))))
        if schedule_auto:
            self._schedule_auto()

    # ------------------------------------------------------------ 自動執行倒數
    def _schedule_auto(self):
        """啟動後過 N 秒自動執行選中腳本（DIALOG 352）：逐秒倒數顯示，
        可按「取消自動執行」/中止熱鍵/手動運行/關閉取消；0 秒立即執行。"""
        enabled, seconds, _selected = auto_run_plan(self.elf_config)
        if not enabled or self._closed:
            return
        self._auto_remaining = seconds
        if seconds <= 0:
            self._append_output("自動執行：立即執行選中腳本。")
            self._auto_run_after_id = self.root.after(100, self._auto_fire)
            return
        self.cancel_auto_btn.configure(state="normal")
        self._append_output("將於 %d 秒後自動執行選中腳本（可取消）。" % seconds)
        self._show_countdown()
        self._auto_run_after_id = self.root.after(1000, self._countdown_tick)

    def _show_countdown(self):
        name = self.scripts[self.selected_index]["name"] \
            if self.scripts else ""
        self.countdown_label.configure(
            text="%d 秒後自動執行「%s」" % (self._auto_remaining, name))

    def _countdown_tick(self):
        self._auto_run_after_id = None
        if self._closed:
            return
        self._auto_remaining, due = countdown_next(self._auto_remaining)
        if due:
            self._auto_fire()
            return
        self._show_countdown()
        self._auto_run_after_id = self.root.after(1000, self._countdown_tick)

    def _auto_fire(self):
        self._auto_run_after_id = None
        self.countdown_label.configure(text="")
        self.cancel_auto_btn.configure(state="disabled")
        if not self._closed:
            self.run()

    def _cancel_auto(self, quiet=False):
        if self._auto_run_after_id:
            try:
                self.root.after_cancel(self._auto_run_after_id)
            except tk.TclError:
                pass
            self._auto_run_after_id = None
            if not quiet:
                self._append_output("已取消自動執行。")
        self.countdown_label.configure(text="")
        try:
            self.cancel_auto_btn.configure(state="disabled")
        except tk.TclError:
            pass

    # ------------------------------------------------------------ 多腳本切換
    def _on_script_selected(self, _event=None):
        index = self.script_combo.current()
        if index < 0 or index == self.selected_index:
            return
        self._switch_script(index)

    def _switch_script(self, index):
        if self._closed or not (0 <= index < len(self.scripts)):
            return
        self._cancel_auto(quiet=True)
        if self._thread and self._thread.is_alive():
            # 運行中切換：先停舊腳本，等執行緒結束再載入新腳本（不殘留）
            self._pending_switch = index
            self.stop()
            self.status.configure(text="停止目前腳本後切換…")
            self.root.after(100, self._finish_switch)
            return
        self._apply_switch(index)

    def _finish_switch(self):
        if self._closed or self._pending_switch is None:
            return
        if self._thread and self._thread.is_alive():
            self.root.after(100, self._finish_switch)
            return
        index, self._pending_switch = self._pending_switch, None
        self._apply_switch(index)

    def _apply_switch(self, index):
        self.selected_index = index
        self.script_path = self.scripts[index]["path"]
        self.qscript = None
        self.engine = None
        self._paused = False
        self._stop_flag.clear()
        self._load(schedule_auto=False)
        self.pause_btn.configure(state="disabled", text="暫停",
                                 image=self._icon("pause"))
        self.stop_btn.configure(state="disabled")


    def _register_hotkeys(self, general):
        if self.hotkeys is not None:
            try:
                self.hotkeys.unregister_all()
                self.hotkeys.stop()
            except Exception:
                pass
            self.hotkeys = None
        if HotkeyListener is None and HotkeyModeListener is None:
            return
        try:
            # 清單9：滑鼠熱鍵（MENU 209，範例 BeginHotkey=32771 左鍵雙擊、
            # StopHotkey=32771）改走 HotkeyModeListener 增強模式
            # （鍵盤 RegisterHotKey＋滑鼠輪詢），不再跳過叫使用者按鈕。
            def _hotkey_error(hid, vk, mod, err):
                # RegisterHotKey 衝突（多支同 F10/被佔用）回報日誌，
                # 不再靜默「按 F10 沒反應」（錯誤碼 1409=已被註冊）
                self._hotkey_queue.put(("error", hid, vk, mod, err))
            if HotkeyModeListener is not None:
                try:
                    self.hotkeys = HotkeyModeListener(
                        self._on_hotkey, 1, on_error=_hotkey_error)
                except TypeError:
                    self.hotkeys = HotkeyModeListener(self._on_hotkey, 1)
            else:
                try:
                    self.hotkeys = HotkeyListener(
                        self._on_hotkey, on_error=_hotkey_error)
                except TypeError:
                    self.hotkeys = HotkeyListener(self._on_hotkey)
            specs = []
            for hid, key, mod_key in (
                    (1, "BeginHotkey", "BeginHotkeyMod"),
                    (2, "PauseHotkey", "PauseHotkeyMod"),
                    (3, "StopHotkey", "StopHotkeyMod")):
                vk, mod = normalize_hotkey(
                    general.get(key, 121 if hid == 1 else
                                123 if hid == 3 else 0),
                    general.get(mod_key, 0))
                if vk:
                    specs.append((hid, vk, mod))
            specs, dropped = dedupe_hotkey_specs(specs)
            for hid in dropped:
                self._append_output(
                    "熱鍵重複設定，%s 熱鍵未註冊（中止優先）。"
                    % {1: "啟動", 2: "暫停/繼續", 3: "中止"}.get(hid, hid))
            for hid, vk, mod in specs:
                self.hotkeys.register(hid, vk, mod)
            self.hotkeys.start()
            self._append_output(
                "全域熱鍵已註冊：%s（若按啟動熱鍵沒反應，請看此處"
                "是否有註冊失敗訊息）" % "、".join(
                    "%s=%s" % ({1: "啟動", 2: "暫停/繼續",
                                3: "中止"}.get(hid, hid),
                               hotkey_display(vk, mod))
                    for hid, vk, mod in specs) if specs else
                "未註冊全域熱鍵（啟動/中止熱鍵未設定）。")
        except Exception as exc:
            self._append_output("全域熱鍵註冊失敗（仍可用視窗按鈕）：%s" % exc)
            self.hotkeys = None
    def _on_hotkey(self, hotkey_id):
        # 熱鍵執行緒呼叫：只丟佇列，不可直接碰 tk（after 非執行緒安全）
        self._hotkey_queue.put(hotkey_id)

    def _poll_hotkeys(self):
        if self._closed:
            return
        try:
            while True:
                item = self._hotkey_queue.get_nowait()
                if isinstance(item, tuple) and item and item[0] == "error":
                    _tag, hid, vk, mod, err = item
                    self._append_output(
                        "【熱鍵註冊失敗】%s 熱鍵 %s 無法註冊（錯誤碼 "
                        "%s）：可能已被其他腳本或程式佔用（例如多支"
                        "腳本同設 F10），請改熱鍵或停用其他腳本後再試。"
                        % ({1: "啟動", 2: "暫停/繼續",
                            3: "中止"}.get(hid, hid),
                           hotkey_display(vk, mod), err))
                    self.status.configure(
                        text="熱鍵 %s 註冊失敗，請看運行輸出。"
                        % hotkey_display(vk, mod))
                else:
                    self._handle_hotkey(item)
        except queue.Empty:
            pass
        try:
            self.root.after(50, self._poll_hotkeys)
        except tk.TclError:
            self._closed = True

    def _handle_hotkey(self, hotkey_id):
        action = hotkey_action(hotkey_id)
        if action is None:
            self._append_output("收到未知熱鍵 id=%r，已忽略。" % (hotkey_id,))
            return
        # F10回報：收到熱鍵先留日誌，證明註冊/監聽有觸發
        self._append_output("收到%s熱鍵。" % {
            "run": "啟動", "pause": "暫停/繼續", "stop": "中止"}[action])
        if action == "run":
            self.run()
        elif action == "pause":
            self.toggle_pause()
        elif action == "stop":
            self.stop()

    # ------------------------------------------------------------ 運行控制
    def _append_output(self, text):
        # 日誌上限（推定 2000 行）防長跑記憶體膨脹；視窗已毀靜默
        try:
            self.output.configure(state="normal")
            self.output.insert("end", str(text) + "\n")
            lines = int(self.output.index("end-1c").split(".")[0])
            if lines > 2000:
                self.output.delete("1.0", "%d.0" % (lines - 2000))
            self.output.see("end")
            self.output.configure(state="disabled")
        except Exception:
            pass

    def run(self):
        if self._closed:   # 整個關閉後不可再啟動（自動運行/熱鍵競態）
            return
        self._cancel_auto(quiet=True)
        if self._thread and self._thread.is_alive():
            # F10回報：已運行/暫停中再按啟動熱鍵（禁止重複）原靜默，
            # 看起來像熱鍵沒反應；現明說狀態與中止方式
            if self._paused:
                self._append_output(
                    "腳本已暫停，啟動熱鍵不重複啟動；請按暫停/繼續"
                    "熱鍵繼續，或按中止熱鍵停止。")
                self.status.configure(text="已暫停（啟動熱鍵不重複啟動）")
            else:
                self._append_output(
                    "腳本已在運行中，禁止重複啟動；請先按中止熱鍵"
                    "停止後再啟動。")
                self.status.configure(text="正在運行…（禁止重複啟動）")
            return
        if self.qscript is None or QMEngine is None or self.backend is None:
            messagebox.showerror("小精靈", "腳本或引擎未載入，無法運行。\n"
                                 + "\n".join(IMPORT_ERRORS), parent=self.root)
            return
        values = self.panel.get_values() if self.panel else {}
        code_override = None
        if (qm_designer is not None and self.elf_config.get("include_ui", 1)
                and qm_designer.has_design(self.qscript)):
            form_values = qm_designer.show_setup_form(self.root, self.qscript)
            if form_values is None:
                self.status.configure(text="已取消運行（界面設置取消）。")
                return
            code_override = qm_designer.prepare_run_code(self.qscript,
                                                         form_values)
            values = {}
        repeat = getattr(self.qscript, "repeat", {}) or {}
        try:
            rtype = int(repeat.get("Type", 0))
            number = int(repeat.get("Number", 1))
        except (TypeError, ValueError, OverflowError):
            rtype, number = 0, 1
        if rtype in (0, 2) and number <= 0:
            # STRING 112「#1022：循環時間/次數不能為0！」（DIALOG136）
            messagebox.showwarning("循環執行", "#1022：循環時間/次數不能為0！",
                                   parent=self.root)
            return
        self._stop_flag.clear()
        self._paused = False
        # Step14E：log 不可與 trace 同傳 bridge.trace，否則每句
        # TracePrint 在小精靈輸出區出現兩遍（引擎 _trace 兩路都送）。
        self.engine = QMEngine(self.backend, trace=self.bridge.trace,
                               msgbox=self.bridge.msgbox,
                               inputbox=self.bridge.inputbox)
        if hasattr(self.engine, "show_tip"):
            self.engine.show_tip = self.bridge.show_tip
        code = code_override or getattr(self.qscript, "script", "") or ""
        attachments = dict(getattr(self.qscript, "attachments", {}) or {})
        base_dir = os.path.dirname(os.path.abspath(self.script_path))
        self.run_btn.configure(state="disabled")
        self.pause_btn.configure(state="normal", text="暫停", image=self._icon("pause"))
        self.stop_btn.configure(state="normal")
        self.status.configure(text="正在運行…")
        self._append_output("—— 開始運行 ——")

        def work():
            count = 0
            deadline = time.time() + number if rtype == 2 else None
            try:
                while not self._stop_flag.is_set():
                    count += 1
                    self.engine.run(code, filename=self.script_path,
                                    attachments=attachments,
                                    uservar_values=values, base_dir=base_dir)
                    # Step14E：腳本以 EndScript/ExitScript 明確結束時
                    # 不依 Repeat 再跑一輪（QQ消息發送器.Q Repeat
                    # Type=1 循環到停止鍵、L27 EndScript，原會無限重發）。
                    if getattr(self.engine, "exit_requested", False):
                        break
                    if rtype == 0 and count >= number:
                        break
                    # Type=2 循環一段時間（DIALOG 136；Type 值與 Number=秒
                    # 為推定，與主視窗一致）：到時停止
                    if deadline is not None and time.time() >= deadline:
                        break
                self.bridge.trace("—— 運行結束（共 %d 次）——" % count)
            except Exception as exc:
                line = getattr(exc, "line", None)
                self.bridge.trace("【錯誤】%s%s" % (
                    ("第 %s 行：" % line) if line else "", exc))
            finally:
                self.bridge.call_in_main(self._run_finished)

        self._thread = threading.Thread(target=work, daemon=True)
        self._sound_tip("begin")   # 一致性追加：小精靈啟動音 1000Hz
        self._thread.start()

    def _sound_tip(self, kind):
        """清單15E 提示音（一致性追加：原版小精靈 wqm.exe 無
        HotkeyBeep 字串證據；沿用主視窗同一開關與 Beep 頻率表，
        開關讀程式目錄 qmacro.ini [General] HotkeyBeep，缺鍵
        預設開）。"""
        if hotkey_beep is None:
            return
        try:
            enabled = read_hotkey_beep(
                os.path.dirname(os.path.abspath(__file__))) \
                if read_hotkey_beep is not None else True
            hotkey_beep(kind, enabled=enabled)
        except Exception:
            pass

    def _run_finished(self):
        # 一致性追加：自然/錯誤結束補停止音（按停止者已發音不重複；
        # _stop_flag 在 run() 開頭清除、stop() 設定）
        if not self._stop_flag.is_set():
            self._sound_tip("stop")
        if self._closed:
            return
        self._paused = False
        self.run_btn.configure(state="normal")
        self.pause_btn.configure(state="disabled", text="暫停",
                                 image=self._icon("pause"))
        self.stop_btn.configure(state="disabled")
        # STRING 61909「腳本已經停止執行」
        self.status.configure(text="腳本已經停止執行")

    def toggle_pause(self):
        if self.engine is None or not (self._thread and self._thread.is_alive()):
            self._append_output("目前沒有運行中的腳本，無法暫停/繼續。")
            self.status.configure(text="腳本已經停止執行")
            return
        try:
            if self._paused:
                self.engine.resume()
                self._paused = False
                self.pause_btn.configure(text="暫停", image=self._icon("pause"))
                self.status.configure(text="正在運行…")
            else:
                self.engine.pause()
                self._paused = True
                self.pause_btn.configure(text="繼續", image=self._icon("run"))
                self.status.configure(text="已暫停")
            self._sound_tip("pause")   # 一致性追加：暫停/繼續音 300Hz
        except Exception as exc:
            self._append_output("暫停/繼續失敗：%s" % exc)

    def stop(self, _beep=True):
        had_auto = self._auto_run_after_id is not None
        running = bool(self._thread and self._thread.is_alive())
        self._cancel_auto()
        self._stop_flag.set()
        if self.engine is not None and running:
            try:
                if self._paused:
                    self.engine.resume()
                self.engine.stop()
            except Exception:
                pass
        if running:
            self._append_output("已送出停止指令。")
            self.status.configure(text="正在停止…")
            if _beep:   # 關閉小精靈時不發音
                self._sound_tip("stop")   # 一致性追加：停止音 500Hz
        elif had_auto:
            self.status.configure(text="已取消自動執行。")
        elif not self._closed:
            # 閒置按中止/中止熱鍵：給狀態反應，不誤報已送出停止
            self.status.configure(text="腳本已經停止執行")

    def _show_work_manager(self):
        show_work_manager(self.root, self)

    def _close(self):
        """整個關閉＝停止腳本（Step13）：取消自動運行、停熱鍵、停引擎
        （含 BeginThread 子執行緒）並 join 等待結束後才銷毀視窗；
        等待期間 pump GUI，讓 bridge 處理引擎收尾的 call_in_main，
        避免執行緒卡在 bridge 等待而殘留。"""
        if self._closed:
            return
        self._closed = True
        self._pending_switch = None
        self._cancel_auto(quiet=True)
        hotkey_threads = listener_threads(self.hotkeys)
        if self.hotkeys is not None:
            try:
                self.hotkeys.unregister_all()
            except Exception:
                pass
            try:
                self.hotkeys.stop()
            except Exception:
                pass
            self.hotkeys = None
        self.stop(_beep=False)
        shutdown_engine_threads(
            [(self.engine, self._thread, self._stop_flag)],
            pump=self.root.update, extra_threads=hotkey_threads)
        self.bridge.close()
        self.root.destroy()


# ---------------------------------------------------------------- 工作管理員
def show_work_manager(parent, runner=None):
    """腳本工作管理員（DIALOG 597：133x161，清單 0,17 133x137 滿版）。

    清單欄位照 STRING 62265「運行中」/62267「暫停」狀態文字；
    按鈕照 STRING 62293/62281/62283 運行/暫停/停止選中的腳本。
    """
    try:
        _ok = parent is not None and parent.winfo_exists()
    except Exception:
        _ok = False
    win = tk.Toplevel(parent if _ok else None)
    win.title("腳本工作管理員")
    win.configure(bg=COLOR_BG)
    win.geometry("300x300")          # 133x161 DLU 放大以容納按鈕列
    if _ok:
        win.transient(parent)
    win.bind("<Escape>", lambda _e: win.destroy())
    tree = ttk.Treeview(win, columns=("state",), show="tree headings",
                        height=8)
    tree.heading("#0", text="腳本")
    tree.heading("state", text="狀態")
    tree.column("#0", width=170)
    tree.column("state", width=90)
    tree.pack(fill="both", expand=True, padx=4, pady=(17, 4))

    def _refresh():
        tree.delete(*tree.get_children())
        if runner is not None:
            running = bool(runner._thread and runner._thread.is_alive())
            # 多腳本全列；同時只跑選中一個，其餘未運行
            items = getattr(runner, "scripts", None) or (
                [{"name": os.path.basename(runner.script_path),
                  "path": runner.script_path}]
                if runner.qscript is not None else [])
            for i, item in enumerate(items):
                current = (i == getattr(runner, "selected_index", 0))
                state = (("暫停" if runner._paused else "運行中")
                         if running else "未運行") if current else "未運行"
                tree.insert("", "end", iid=str(i),
                            text=("%d. %s%s" % (i + 1, item["name"],
                                                "（選中）" if current else "")),
                            values=(state,))

    bar = ttk.Frame(win)
    bar.pack(fill="x", padx=4, pady=(0, 6))
    wm_status = ttk.Label(win, text="", font=FONT_SMALL,
                          foreground="#444444")
    wm_status.pack(fill="x", padx=4, pady=(0, 6))

    def _selected_index():
        sel = tree.selection()
        return int(sel[0]) if sel else getattr(runner, "selected_index", 0)

    def _run_selected():
        if runner is None:
            return
        index = _selected_index()
        if index != runner.selected_index:
            runner._switch_script(index)
            # 等舊腳本真正停止/切換完成才運行（舊版固定 300ms，
            # 停止較久時 run() 因執行緒存活直接返回、永不運行）
            def _wait(tries=0):
                if not win.winfo_exists():
                    return
                if runner._pending_switch is not None or (
                        runner._thread and runner._thread.is_alive()):
                    if tries < 100:
                        win.after(100, lambda: _wait(tries + 1))
                    else:
                        wm_status.configure(text="等待目前腳本停止逾時。")
                    return
                runner.run()
                _refresh()
            win.after(100, _wait)
        else:
            runner.run()
            win.after(200, _refresh)

    def _pause_selected():
        if runner is None:
            return
        if _selected_index() != runner.selected_index:
            wm_status.configure(text="選中的腳本未在運行，無法暫停。")
            return
        runner.toggle_pause()
        win.after(200, _refresh)

    def _stop_selected():
        if runner is None:
            return
        if _selected_index() != runner.selected_index:
            wm_status.configure(text="選中的腳本未在運行，無法停止。")
            return
        runner.stop()
        win.after(200, _refresh)

    if runner is not None:
        ttk.Button(bar, text="運行選中的腳本",
                   command=_run_selected).pack(side="left", padx=2)
        ttk.Button(bar, text="暫停選中的腳本",
                   command=_pause_selected).pack(side="left", padx=2)
        ttk.Button(bar, text="停止選中的腳本",
                   command=_stop_selected).pack(side="left", padx=2)
    ttk.Button(bar, text="刷新", command=_refresh).pack(side="right", padx=2)
    _refresh()
    return win


# ---------------------------------------------------------------- 製作小精靈
def _resolve_script_name(name):
    """製作清單條目解析：完整路徑直接用；只有檔名時在專案/QMScript 下找。"""
    if not name or os.path.isfile(name):
        return name
    base = os.path.dirname(os.path.abspath(__file__))
    for folder in (base, os.path.join(base, "QMScript"), os.getcwd()):
        cand = os.path.join(folder, name)
        if os.path.isfile(cand):
            return cand
    for root, _dirs, files in os.walk(os.path.join(base, "QMScript")):
        if name in files:
            return os.path.join(root, name)
    return name


def show_elf_maker(parent, script_names=None, config=None):
    """製作按鍵小精靈（DIALOG 351 423x340 + 352「基本資訊」409x255 +
    353「更多設置」）。Step13J 補齊真流程：增加腳本（多選 .Q）/移除/
    移除所有/上移/下移、選中序號、啟動後過 N 秒自動執行選中（勾選才
    生效，0 秒立即）、默認中止熱鍵 F12、使用說明、歷史記錄添加/刪除、
    更多設置（名稱/icon/輸出 zip 或 exe/顯示設置頁）、模版選擇。
    生成回傳 dict（scripts 為路徑清單、selected_index、auto_run_*、
    stop_hotkey(_mod/_text)、history_*、icon_file、build_mode…，
    可直接餵 qm_tools.make_package/build_elf_package），退出回傳 None。
    版面完整版另見 qm_tools.PackageDialog（工人H）。"""
    from tkinter import filedialog, messagebox
    config = dict(config) if isinstance(config, dict) else {}
    if isinstance(script_names, (str, bytes)):
        script_names = [script_names]

    def _cfg_int(key, fallback=0):
        try:
            return int(float(config.get(key, fallback) or fallback))
        except (TypeError, ValueError, OverflowError):
            return fallback
    try:
        _ok = parent is not None and parent.winfo_exists()
    except Exception:
        _ok = False
    win = tk.Toplevel(parent if _ok else None)
    win.title("製作按鍵小精靈")
    win.configure(bg=COLOR_BG)
    win.geometry("680x680")
    if _ok:
        win.transient(parent)
    result = {}
    banner = tk.Frame(win, bg=COLOR_GREEN, height=54)   # 351 橫幅 423x33
    banner.pack(fill="x")
    tk.Label(banner, text="按鍵小精靈　分享腳本的快樂", font=FONT_TITLE,
             bg=COLOR_GREEN, fg="white").pack(anchor="w", padx=12, pady=12)
    notebook = ttk.Notebook(win)
    notebook.pack(fill="both", expand=True, padx=8, pady=8)
    page = ttk.Frame(notebook)
    notebook.add(page, text="基本資訊")
    more = ttk.Frame(notebook)
    notebook.add(more, text="更多設置")                 # DIALOG 353
    name_var = tk.StringVar(value=config.get("name", ""))
    icon_var = tk.StringVar(value=config.get("icon_file", ""))
    build_var = tk.StringVar(value=config.get("build_mode", "zip"))
    include_ui = tk.IntVar(value=1 if _cfg_int("include_ui", 1) else 0)
    for row, (label, widget) in enumerate((
            ("小精靈名稱：", ttk.Entry(more, textvariable=name_var,
                                      width=32, font=FONT)),
            ("軟體圖示 (.ico)：", ttk.Entry(more, textvariable=icon_var,
                                           width=32, font=FONT)),
            ("輸出格式：", ttk.Combobox(
                more, textvariable=build_var, state="readonly", width=30,
                font=FONT, values=("zip", "exe"))))):
        ttk.Label(more, text=label, font=FONT).grid(
            row=row, column=0, sticky="e", padx=8, pady=6)
        widget.grid(row=row, column=1, sticky="w", pady=6)
    ttk.Button(more, text="瀏覽…", command=lambda: icon_var.set(
        filedialog.askopenfilename(
            parent=win, title="設置軟體圖示",
            filetypes=[("圖示檔", "*.ico"), ("所有檔", "*.*")])
        or icon_var.get())).grid(row=1, column=2, padx=6)
    ttk.Label(more, text="exe＝PyInstaller 單檔（需 Windows＋PyInstaller，"
                         "體積較原版原生小精靈大）；zip 附 build_elf.bat，"
                         "Windows 一行指令產 exe。",
              font=FONT_SMALL, foreground="#555555", wraplength=420,
              justify="left").grid(row=3, column=1, sticky="w")
    ttk.Label(more, text="（不設置標題，將以小精靈EXE名作為標題）",
              font=FONT_SMALL, foreground="#555555").grid(
        row=4, column=1, sticky="w")                    # STRING 62205
    ttk.Checkbutton(more, text="顯示設置標籤頁",
                    variable=include_ui).grid(row=5, column=1, sticky="w",
                                              pady=6)   # STRING 62206

    group = ttk.LabelFrame(page, text="下面是需要製作為小精靈的腳本檔案")
    group.pack(fill="x", padx=6, pady=6)
    body = ttk.Frame(group)
    body.pack(fill="x", padx=6, pady=6)
    lst = tk.Listbox(body, height=7, font=FONT)
    lst.pack(side="left", fill="both", expand=True)
    for name in (script_names or config.get("scripts") or []):
        lst.insert("end", _resolve_script_name(str(name)))
    if lst.size():
        lst.selection_set(min(max(_cfg_int("selected_index", 0), 0),
                              lst.size() - 1))
    count_var = tk.StringVar()

    def _count():
        count_var.set("腳本數：%d" % lst.size())        # 352 腳本數：

    def _entries():
        return list(lst.get(0, "end"))

    def _apply(entries, index):
        lst.delete(0, "end")
        for entry in entries:
            lst.insert("end", entry)
        if entries:
            lst.selection_set(min(max(index, 0), len(entries) - 1))
            lst.see(lst.curselection()[0])
        _count()

    def _move(delta):
        sel = lst.curselection()
        if not sel and delta != 9:
            return  # 無選取按移除/上移/下移不可誤刪第一個（實測異常）
        entries, index = move_script_entry(
            _entries(), sel[0] if sel else 0, delta)
        _apply(entries, index)

    def _add():
        paths = filedialog.askopenfilenames(
            parent=win, title="增加腳本",
            filetypes=[("腳本檔案(*.Q)", "*.Q"), ("所有檔", "*.*")])
        if not paths:
            return  # 取消選檔不改變選中腳本
        entries = _entries()
        for path in paths:  # 同腳本重複加入跳過（清單 F36 先例）
            if path not in entries:
                entries.append(path)
        _apply(entries, len(entries) - 1 if entries else 0)

    side = ttk.Frame(body)
    side.pack(side="left", padx=(6, 0))
    for text, func in (("增加腳本", _add), ("移除", lambda: _move(0)),
                       ("移除所有", lambda: _move(9)),
                       ("上移", lambda: _move(-1)),
                       ("下移", lambda: _move(1))):
        ttk.Button(side, text=text, width=12, command=func).pack(pady=2)
    ttk.Label(side, textvariable=count_var, font=FONT_SMALL).pack(pady=4)
    _count()

    auto_row = ttk.Frame(page)
    auto_row.pack(fill="x", padx=12, pady=4)
    auto_enabled = tk.BooleanVar(
        value=bool(config.get("auto_run_enabled",
                              _cfg_int("auto_run_seconds", 0) > 0)))
    ttk.Checkbutton(auto_row, text="啟動小精靈後過",
                    variable=auto_enabled).pack(side="left")
    auto_var = tk.StringVar(value=str(max(0, _cfg_int("auto_run_seconds", 0))))
    ttk.Spinbox(auto_row, from_=0, to=3600, width=6,
                textvariable=auto_var, font=FONT).pack(side="left", padx=4)
    ttk.Label(auto_row, text="秒自動執行上面選中的腳本",
              font=FONT).pack(side="left")
    ttk.Label(auto_row, text="默認中止熱鍵", font=FONT).pack(
        side="left", padx=(24, 4))
    stop_var = tk.StringVar(
        value=config.get("stop_hotkey_text", "F12"))    # 352 預設 F12
    ttk.Entry(auto_row, textvariable=stop_var, width=10,
              font=FONT).pack(side="left")

    desc_group = ttk.LabelFrame(page, text="請在這裡為您的小精靈加入使用說明")
    desc_group.pack(fill="both", expand=True, padx=6, pady=6)
    desc = tk.Text(desc_group, height=4, font=FONT, wrap="word")
    desc.insert("1.0", config.get("description", ""))
    desc.pack(side="left", fill="both", expand=True, padx=6, pady=6)
    hist = ttk.Frame(desc_group)
    hist.pack(side="left", padx=(0, 6))
    ttk.Label(hist, text="歷史記錄", font=FONT_SMALL).pack()
    hist_values = [str(v) for v in config.get("history_versions") or ["1"]]
    history_var = tk.StringVar(
        value=str(config.get("history_version", hist_values[-1])))
    history_combo = ttk.Combobox(hist, textvariable=history_var, width=6,
                                 state="readonly", font=FONT,
                                 values=tuple(hist_values))
    history_combo.pack(pady=2)

    def _hist_add():
        values, nxt = package_history_add(
            list(history_combo.cget("values")))
        history_combo.configure(values=tuple(values))
        history_var.set(nxt)

    def _hist_del():
        values, current = package_history_delete(
            list(history_combo.cget("values")), history_var.get())
        history_combo.configure(values=tuple(values))
        history_var.set(current)

    ttk.Button(hist, text="添加", width=12, command=_hist_add).pack(pady=2)
    ttk.Button(hist, text="刪除", width=12, command=_hist_del).pack(pady=2)

    tpl = ttk.LabelFrame(win, text="請在這裡選擇按鍵小精靈模版")
    tpl.pack(fill="x", padx=8, pady=(0, 4))
    tpl_var = tk.IntVar(value=min(2, max(0, _cfg_int("template", 0))))
    for i, text in enumerate((
            "免費型（免費使用；帶兄弟軟體廣告條）",
            "會員型（會員使用；可自己定制廣告條和界面）",
            "商業型（申請使用；增加了小精靈註冊功能）")):  # STRING 62018
        ttk.Radiobutton(tpl, text=text, variable=tpl_var,
                        value=i).pack(anchor="w", padx=10, pady=1)
    bar = ttk.Frame(win)
    bar.pack(fill="x", padx=8, pady=(2, 8))
    ttk.Label(bar, text="申請商業小精靈，月入3000攻略！",
              font=FONT_SMALL, foreground="#0645ad").pack(side="left")

    def _generate():
        scripts = _entries()
        if not scripts:
            # STRING 62030「#1001：沒有選擇腳本檔案！」
            messagebox.showwarning("製作按鍵小精靈",
                                   "#1001：沒有選擇腳本檔案！",
                                   parent=win)
            return
        if len(scripts) > 100:
            # STRING 62326 超過100個詢問是否只製作前100個
            if not messagebox.askyesno(
                    "製作按鍵小精靈",
                    "製作小精靈的腳本不能超過100個，點擊“是”則製作"
                    "包含前100個腳本的小精靈，是否繼續？", parent=win):
                return
            scripts = scripts[:100]
        missing = [p for p in scripts if not os.path.isfile(p)]
        if missing:
            messagebox.showwarning(
                "製作按鍵小精靈",
                "找不到腳本檔案：\n%s" % "\n".join(missing), parent=win)
            return
        if icon_var.get().strip() and \
                not os.path.isfile(icon_var.get().strip()):
            # STRING 62225「圖示檔不存在，是否繼續製作小精靈？」
            if not messagebox.askyesno(
                    "製作按鍵小精靈", "圖示檔不存在，是否繼續製作小精靈？",
                    parent=win):
                return
            icon_var.set("")
        elif icon_var.get().strip() and not icon_var.get().strip(
                ).lower().endswith(".ico"):
            # STRING 62260「檔不是圖示檔，是否製作小精靈？」
            if not messagebox.askyesno(
                    "製作按鍵小精靈", "檔不是圖示檔，是否製作小精靈？",
                    parent=win):
                return
        try:
            auto = int(float(auto_var.get() or 0))
        except (ValueError, OverflowError):
            auto = -1
        if auto_enabled.get() and not (0 <= auto <= 3600):
            messagebox.showwarning(
                "製作按鍵小精靈", "自動執行秒數須為 0~3600 的整數。",
                parent=win)
            return
        auto = max(0, min(3600, auto))
        stop_text = stop_var.get().strip()
        if not stop_text:
            # STRING 62032「#1028：沒有指定中止熱鍵！」
            messagebox.showwarning("製作按鍵小精靈",
                                   "#1028：沒有指定中止熱鍵！",
                                   parent=win)
            return
        stop_vk, stop_mod = 123, 0
        if parse_key is not None:
            try:
                parts = [p.strip() for p in stop_text.split("+") if p.strip()]
                stop_vk = parse_key(parts[-1]) if parts else 123
                mods = {"alt": 1, "ctrl": 2, "control": 2, "shift": 4,
                        "win": 8}
                stop_mod = sum(mods.get(p.lower(), 0) for p in parts[:-1])
            except Exception:
                messagebox.showwarning(
                    "製作按鍵小精靈",
                    "#1028：沒有指定中止熱鍵！（無法辨識：%s）" % stop_text,
                    parent=win)
                return
        if not stop_vk:
            messagebox.showwarning("製作按鍵小精靈",
                                   "#1028：沒有指定中止熱鍵！",
                                   parent=win)
            return
        sel = lst.curselection()
        result.update(
            name=name_var.get().strip(),
            description=desc.get("1.0", "end").strip(),
            include_ui=int(include_ui.get()),
            auto_run_enabled=bool(auto_enabled.get()),
            auto_run_seconds=auto if auto_enabled.get() else 0,
            auto_run_seconds_raw=auto,
            stop_hotkey=stop_vk, stop_hotkey_mod=stop_mod,
            stop_hotkey_text=stop_text,
            template=tpl_var.get(),
            scripts=scripts,
            selected_index=sel[0] if sel else 0,
            history_version=history_var.get(),
            history_versions=list(history_combo.cget("values")),
            icon_file=icon_var.get().strip(),
            build_mode=build_var.get())
        win.destroy()

    ttk.Button(bar, text="退出", width=12,
               command=win.destroy).pack(side="right", padx=4)  # 351 退出
    ttk.Button(bar, text="生成", width=12,
               command=_generate).pack(side="right", padx=4)
    win.bind("<Escape>", lambda _e: win.destroy())
    center_window(win, parent if _ok else None)
    try:
        win.grab_set()
    except tk.TclError:
        pass
    win.wait_window(win)
    return result or None


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    script_path = argv[0] if argv else find_default_script()
    root = tk.Tk()
    try:
        ttk.Style(root).theme_use("clam")
    except tk.TclError:
        pass
    RunnerWindow(root, script_path)
    center_window(root)
    root.mainloop()
    force_exit_if_residual()   # 關閉後無殘留執行緒（Step13）
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
