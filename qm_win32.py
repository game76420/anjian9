# -*- coding: utf-8 -*-
"""按鍵精靈9 Python 復刻 — Windows 後端（純標準函式庫 ctypes，無圖片素材）。

Windows 上以 WinAPI 實作滑鼠/鍵盤模擬、螢幕取色截圖、窗口操作、剪貼簿、
程序記憶體讀寫、全域熱鍵與低階輸入錄製；非 Windows（Linux 測試）自動降級
為 Mock 行為：介面相同、動作記錄在 self.actions、假螢幕由 fake_pixels 提供。

顏色慣例（原版）：BGR 十六進位字串，如 "0000FF"=紅、"FF0000"=藍。
"""
import configparser
import os
import random
import sys
import time
import threading
import subprocess

IS_WINDOWS = sys.platform.startswith("win")

if IS_WINDOWS:
    import ctypes
    from ctypes import wintypes
else:
    ctypes = None
    wintypes = None


def _safe_int(value, fallback=0):
    """清單15C：後端數值參數正規化（字串數字寬容、bool/inf/非法退 fallback），
    避免腳本參數異常時 ValueError/OverflowError 洩漏或送錯碼。"""
    if isinstance(value, bool):
        return fallback
    try:
        return int(float(str(value).strip())) if isinstance(value, str) \
            else int(value)
    except (TypeError, ValueError, OverflowError):
        return fallback


def _bgr_str(r, g, b):
    """RGB 分量轉原版 BGR 十六進位字串。"""
    return "%02X%02X%02X" % (_safe_int(b) & 0xFF, _safe_int(g) & 0xFF,
                             _safe_int(r) & 0xFF)


# 清單15E 原版提示音（靜態反編譯證據，2026-12-27 上傳原版 rar）：
# 主 exe 熱鍵分派函數 0x4BF360 依腳本熱鍵種類呼叫 KERNEL32!Beep
# （IAT 0x7673F0），皆 100ms：種類0 啟動 Beep(1000,100)@0x4BF428、
# 種類1 暫停 Beep(300,100)@0x4BF519、種類2 停止 Beep(500,100)@0x4BF613、
# 全局中止（EndHotkey）Beep(700,100)@0x4BF762。種類序與腳本
# BeginHotkey/PauseHotkey/StopHotkey 欄位序、DIALOG 238「啟動、暫停、
# 停止腳本時發音提示」一致（對映為強推定）。開關為 qmacro.ini
# [General] HotkeyBeep，GetPrivateProfileIntA 預設值 1（0x4965E9
# push 1；區段字串 0x8338BC="General"），非零才發音（分派函數以
# 設定物件 +0x788 欄位為閘門，呼叫端 0x4668B8 讀入傳入）。
# 原版無 WAVE 資源、無 .wav/.mp3 檔，提示音就是 Beep API 本身。
HOTKEY_BEEP_TONES = {"begin": (1000, 100), "pause": (300, 100),
                     "stop": (500, 100), "end_all": (700, 100)}
HOTKEY_BEEP_CALLS = []   # mock 驗證記錄（Linux 無聲降級時查參數）


def hotkey_beep(kind, enabled=True):
    """原版啟動/暫停/停止/全局中止提示音：Windows 用同一 Beep API
    同參數；非 Windows 只記錄呼叫參數（無聲降級，不以 bell 冒充）。
    回傳 (freq, dur) 或 None（關閉/未知種類）。"""
    tone = HOTKEY_BEEP_TONES.get(kind)
    if tone is None or not enabled:
        return None
    freq, dur = tone
    HOTKEY_BEEP_CALLS.append((kind, freq, dur))
    del HOTKEY_BEEP_CALLS[:-100]
    if IS_WINDOWS:
        try:
            ctypes.windll.kernel32.Beep(freq, dur)
        except Exception:
            pass
    return tone


def read_hotkey_beep(base_dir):
    """讀提示音開關：qmacro.ini [General] HotkeyBeep 優先（原版
    鍵，缺鍵預設 1=開，證據見上）；無此鍵時看合併區段
    [QM9Python] sound_tip（遷移舊檔值）；皆無則預設開。
    用 qm_script CP950 相容解析，中文路徑值不影響讀取。"""
    path = os.path.join(base_dir or ".", "qmacro.ini")
    if not os.path.isfile(path):
        return True
    try:
        from qm_script import load_qmacro_ini, qmacro_get
        data = load_qmacro_ini(path)
        raw = qmacro_get(data, "General", "HotkeyBeep", None)
        if raw is None:
            raw = qmacro_get(data, "QM9Python", "sound_tip", None)
        if raw is None:
            return True
        return int(float(str(raw).strip())) != 0
    except Exception:
        return True


# 滑鼠按鍵代碼（WaitClick/GetLastClick 回傳值，依原版慣例推定）
CLICK_CODES = {"left": 32769, "right": 32770, "middle": 32771}

if IS_WINDOWS:
    # INPUT 結構（WinAPI）：union 必須含 MOUSEINPUT/KEYBDINPUT/HARDWAREINPUT
    # 三者，sizeof(INPUT) 在 64 位元為 40、32 位元為 28。只放 KEYBDINPUT
    # 時 64 位元大小為 32，SendInput 會因 cbSize 不符直接失敗（鍵盤模擬
    # 全部失效），故三種輸入共用同一個完整定義。
    class _MOUSEINPUT(ctypes.Structure):
        _fields_ = [("dx", wintypes.LONG), ("dy", wintypes.LONG),
                    ("mouseData", wintypes.DWORD), ("dwFlags", wintypes.DWORD),
                    ("time", wintypes.DWORD), ("dwExtraInfo", ctypes.c_void_p)]

    class _KEYBDINPUT(ctypes.Structure):
        _fields_ = [("wVk", wintypes.WORD), ("wScan", wintypes.WORD),
                    ("dwFlags", wintypes.DWORD), ("time", wintypes.DWORD),
                    ("dwExtraInfo", ctypes.c_void_p)]

    class _HARDWAREINPUT(ctypes.Structure):
        _fields_ = [("uMsg", wintypes.DWORD), ("wParamL", wintypes.WORD),
                    ("wParamH", wintypes.WORD)]

    class _INPUT(ctypes.Structure):
        class _U(ctypes.Union):
            _fields_ = [("mi", _MOUSEINPUT), ("ki", _KEYBDINPUT),
                        ("hi", _HARDWAREINPUT)]
        _fields_ = [("type", wintypes.DWORD), ("u", _U)]


_signatures_done = False


def _declare_signatures():
    """宣告 WinAPI 函式 argtypes/restype，避免 64 位元 handle/指標被
    ctypes 預設 int（32 位元）截斷。只宣告一次；Backend/HotkeyListener/
    InputRecorder 共用同一批 windll 函式物件，任一入口先呼叫即可。"""
    global _signatures_done
    if _signatures_done or not IS_WINDOWS:
        return
    _signatures_done = True
    u = ctypes.windll.user32
    g = ctypes.windll.gdi32
    k = ctypes.windll.kernel32
    HWND, HANDLE, DWORD, BOOL = (wintypes.HWND, wintypes.HANDLE,
                                wintypes.DWORD, wintypes.BOOL)
    UINT, INT, LONG = wintypes.UINT, ctypes.c_int, wintypes.LONG
    WPARAM, LPARAM = wintypes.WPARAM, wintypes.LPARAM
    VOIDP = ctypes.c_void_p
    # (函式, restype, argtypes)；指標參數用 c_void_p 接受 byref/None
    decls = [
        (u.SetCursorPos, BOOL, [INT, INT]),
        (u.GetCursorPos, BOOL, [VOIDP]),
        (u.ClipCursor, BOOL, [VOIDP]),
        (u.GetCursorInfo, BOOL, [VOIDP]),
        (u.MapVirtualKeyW, UINT, [UINT, UINT]),
        (u.GetAsyncKeyState, ctypes.c_short, [INT]),
        (u.SendInput, UINT, [UINT, VOIDP, INT]),
        (u.GetSystemMetrics, INT, [INT]),
        (u.GetDC, HANDLE, [HWND]),
        (u.ReleaseDC, INT, [HWND, HANDLE]),
        (u.ChangeDisplaySettingsW, LONG, [VOIDP, DWORD]),
        (u.FindWindowW, HWND, [wintypes.LPCWSTR, wintypes.LPCWSTR]),
        (u.FindWindowExW, HWND, [HWND, HWND, wintypes.LPCWSTR,
                                 wintypes.LPCWSTR]),
        (u.GetWindowTextW, INT, [HWND, wintypes.LPWSTR, INT]),
        (u.GetWindowTextLengthW, INT, [HWND]),
        (u.GetForegroundWindow, HWND, []),
        (u.WindowFromPoint, HWND, [wintypes.POINT]),
        (u.GetWindowThreadProcessId, DWORD, [HWND, VOIDP]),
        (u.GetGUIThreadInfo, BOOL, [DWORD, VOIDP]),
        (u.ShowWindow, BOOL, [HWND, INT]),
        (u.SetForegroundWindow, BOOL, [HWND]),
        (u.PostMessageW, BOOL, [HWND, UINT, WPARAM, LPARAM]),
        (u.SendMessageW, ctypes.c_ssize_t, [HWND, UINT, WPARAM, LPARAM]),
        (u.IsWindow, BOOL, [HWND]),
        (u.MoveWindow, BOOL, [HWND, INT, INT, INT, INT, BOOL]),
        (u.GetWindowRect, BOOL, [HWND, VOIDP]),
        (u.GetClientRect, BOOL, [HWND, VOIDP]),
        (u.ClientToScreen, BOOL, [HWND, VOIDP]),
        (u.SetWindowPos, BOOL, [HWND, HWND, INT, INT, INT, INT, UINT]),
        (u.SetWindowTextW, BOOL, [HWND, wintypes.LPCWSTR]),
        (u.GetClassNameW, INT, [HWND, wintypes.LPWSTR, INT]),
        (u.PrintWindow, BOOL, [HWND, HANDLE, UINT]),
        (u.OpenClipboard, BOOL, [HWND]),
        (u.CloseClipboard, BOOL, []),
        (u.EmptyClipboard, BOOL, []),
        (u.GetClipboardData, HANDLE, [UINT]),
        (u.SetClipboardData, HANDLE, [UINT, HANDLE]),
        (u.RegisterHotKey, BOOL, [HWND, INT, UINT, UINT]),
        (u.UnregisterHotKey, BOOL, [HWND, INT]),
        (u.GetMessageW, BOOL, [VOIDP, HWND, UINT, UINT]),
        (u.PostThreadMessageW, BOOL, [DWORD, UINT, WPARAM, LPARAM]),
        (u.SetWindowsHookExW, HANDLE, [INT, VOIDP, HANDLE, DWORD]),
        (u.CallNextHookEx, ctypes.c_ssize_t, [HANDLE, INT, WPARAM, LPARAM]),
        (u.UnhookWindowsHookEx, BOOL, [HANDLE]),
        (u.SetProcessDPIAware, BOOL, []),
        (g.GetDeviceCaps, INT, [HANDLE, INT]),
        (g.GetPixel, DWORD, [HANDLE, INT, INT]),  # COLORREF，無號
        (g.CreateCompatibleDC, HANDLE, [HANDLE]),
        (g.CreateCompatibleBitmap, HANDLE, [HANDLE, INT, INT]),
        (g.SelectObject, HANDLE, [HANDLE, HANDLE]),
        (g.BitBlt, BOOL, [HANDLE, INT, INT, INT, INT, HANDLE, INT, INT, DWORD]),
        (g.GetDIBits, INT, [HANDLE, HANDLE, UINT, UINT, VOIDP, VOIDP, UINT]),
        (g.DeleteObject, BOOL, [HANDLE]),
        (g.DeleteDC, BOOL, [HANDLE]),
        (k.OpenProcess, HANDLE, [DWORD, BOOL, DWORD]),
        (k.CloseHandle, BOOL, [HANDLE]),
        (k.GetModuleHandleW, HANDLE, [wintypes.LPCWSTR]),
        (k.GlobalAlloc, HANDLE, [UINT, ctypes.c_size_t]),
        (k.GlobalLock, VOIDP, [HANDLE]),
        (k.GlobalUnlock, BOOL, [HANDLE]),
        (k.GlobalFree, HANDLE, [HANDLE]),
        (k.Beep, BOOL, [DWORD, DWORD]),
        (k.CreateToolhelp32Snapshot, HANDLE, [DWORD, DWORD]),
        (k.Process32FirstW, BOOL, [HANDLE, VOIDP]),
        (k.Process32NextW, BOOL, [HANDLE, VOIDP]),
        (k.QueryFullProcessImageNameW, BOOL,
         [HANDLE, DWORD, wintypes.LPWSTR, VOIDP]),
        (k.GetExitCodeProcess, BOOL, [HANDLE, VOIDP]),
        (k.TerminateProcess, BOOL, [HANDLE, UINT]),
        (k.ReadProcessMemory, BOOL,
         [HANDLE, VOIDP, VOIDP, ctypes.c_size_t, VOIDP]),
        (k.WriteProcessMemory, BOOL,
         [HANDLE, VOIDP, VOIDP, ctypes.c_size_t, VOIDP]),
        (k.GetCurrentThreadId, DWORD, []),
    ]
    for fn, restype, argtypes in decls:
        try:
            fn.restype = restype
            fn.argtypes = argtypes
        except Exception:
            pass
    try:
        ctypes.windll.shell32.IsUserAnAdmin.restype = BOOL
        ctypes.windll.shell32.IsUserAnAdmin.argtypes = []
    except Exception:
        pass


_dpi_awareness_done = False


def _enable_dpi_awareness():
    """Windows DPI 感知（程序層級，只嘗試一次，失敗忽略）。

    優先 shcore.SetProcessDpiAwareness(2=Per-Monitor)，退回
    user32.SetProcessDPIAware()。須在建立視窗前呼叫才完全生效；
    Backend 建立時呼叫，UI 應盡早建立 Backend。回傳是否成功設定。
    """
    global _dpi_awareness_done
    if _dpi_awareness_done or not IS_WINDOWS:
        return _dpi_awareness_done
    _dpi_awareness_done = True
    try:
        # PROCESS_PER_MONITOR_DPI_AWARE = 2（Win8.1+）
        if ctypes.windll.shcore.SetProcessDpiAwareness(2) == 0:
            return True
    except Exception:
        pass
    try:
        return bool(ctypes.windll.user32.SetProcessDPIAware())
    except Exception:
        return False


# VK -> PS/2 掃描碼（H/S 掃描碼模式 Mock 記錄與 MapVirtualKey 失敗時退回）
_VK_SCAN = {8: 14, 9: 15, 13: 28, 16: 42, 17: 29, 18: 56, 27: 1,
            32: 57, 33: 73, 34: 81, 35: 79, 36: 71, 37: 75, 38: 72,
            39: 77, 40: 80, 45: 82, 46: 83, 91: 91, 92: 92, 93: 93,
            144: 69, 160: 42, 161: 54, 162: 29, 163: 29, 164: 56,
            165: 56}
_VK_SCAN.update({48 + i: (11 if i == 0 else 1 + i) for i in range(10)})
for _row, _scans in (("QWERTYUIOP", range(16, 26)),
                     ("ASDFGHJKL", range(30, 39)),
                     ("ZXCVBNM", range(44, 51))):
    _VK_SCAN.update({ord(c): sc for c, sc in zip(_row, _scans)})
_VK_SCAN.update({112 + i: (59 + i if i < 10 else 87 + i - 10)
                 for i in range(12)})   # F1..F12
# 清單7：掃描碼表原缺標點/小鍵盤/CapsLock 等鍵，scan_code 回 0
# 使硬體模擬（KeyPressH 等）這些鍵失效；值依 PS/2 set1 掃描碼表。
_VK_SCAN.update({
    19: 69, 20: 58, 44: 55, 145: 70,          # Pause/CapsLock/PrtSc/ScrollLock
    186: 39, 187: 13, 188: 51, 189: 12, 190: 52, 191: 53, 192: 41,
    219: 26, 220: 43, 221: 27, 222: 40,       # ; = , - . / ` [ \ ] '
    96: 82, 97: 79, 98: 80, 99: 81, 100: 75, 101: 76, 102: 77,
    103: 71, 104: 72, 105: 73,                # Num0..Num9
    106: 55, 107: 78, 109: 74, 110: 83, 111: 53})  # Num* Num+ Num- Num. Num/


class Backend:
    """自動化後端。Windows=真實 WinAPI；其他平台=Mock（記錄動作、假螢幕）。

    H/S 硬件/超級模擬（Step13N 降級）：真硬件模擬需內核驅動（原版
    字串含 \\drivers\\mouclass.sys/kbdclass.sys，推定掛類別驅動；
    hknm_tmp.sys 經清單26 查證為鍵盤熱鍵過濾驅動、非硬件模擬），
    純 Python 做不到。本後端以
    SendInput 掃描碼模式（KEYEVENTF_SCANCODE、wVk=0）＋隨機延遲擬人化
    逼近：H=掃描碼＋小隨機延遲，S=掃描碼＋較大隨機延遲＋滑鼠路徑插值
    微抖（終點精確）。非真硬件，部分遊戲/反外掛仍可分辨，明標降級。
    """

    supports_sim = True     # 引擎據此傳 sim=1(H)/2(S) 參數給輸入方法

    def __init__(self):
        self.is_windows = IS_WINDOWS
        self.actions = []            # Mock 時記錄 (動作名, 參數...)，測試用
        self.fake_pixels = {}        # {(x,y): (r,g,b)} Mock 假螢幕
        self.fake_size = (1024, 768)
        self.fake_virtual_screen = None   # Mock 虛擬桌面 (x,y,寬,高)，None=同 fake_size
        self.fake_admin = False           # Mock is_admin() 回傳值
        self.dpi_aware = False            # Windows DPI 感知是否已設定
        self.fake_cursor = (0, 0)
        self.wait_key_queue = []     # Mock WaitKey 預先排入的鍵碼
        self.wait_click_queue = []   # Mock WaitClick 預先排入的代碼
        self._last_key = 0
        self._last_click = 0
        self._saved_pos = None
        self._clipboard = ""
        self._locked = False
        # Mock 假窗口：{hwnd: {title,class,rect,client,visible,...}}
        self.fake_windows = {}
        self.fake_memory = {}       # {位址: bytes} Mock ReadMemory 假記憶體
        self._fake_foreground = 0
        self._next_fake_hwnd = 1000
        self.sim_mode = 0            # SetSimMode 記錄（0普通/1硬件H/2超級S）
        self.sim_rng = random.Random()   # H/S 擬人延遲隨機源（測試可注入種子）
        self.sim_sleep = time.sleep      # H/S 延遲函式（測試可換假函式）
        self.sim_delays = []             # H/S 實際延遲秒數記錄（測試/除錯）
        # 清單15C F10回報：可選輸入日誌回呼（runner 接到運行輸出，
        # 讓使用者分辨「熱鍵沒觸發」與「已送鍵但遊戲沒收到」）；
        # 節流避免循環腳本洗版。預設 None 不影響既有行為。
        self.on_input_log = None
        self._input_log_count = 0
        self._input_log_last = 0.0
        self._user32 = self._gdi32 = self._kernel32 = None
        self._winmm = self._shell32 = None
        if self.is_windows:
            self.dpi_aware = _enable_dpi_awareness()
            self._load_dlls()

    # ---------- 基礎 ----------
    def _load_dlls(self):
        self._user32 = ctypes.windll.user32
        self._gdi32 = ctypes.windll.gdi32
        self._kernel32 = ctypes.windll.kernel32
        try:
            self._winmm = ctypes.windll.winmm
        except Exception:
            self._winmm = None
        try:
            self._shell32 = ctypes.windll.shell32
        except Exception:
            self._shell32 = None
        # 宣告函式簽名，避免 64 位元 handle/指標截斷
        _declare_signatures()

    def _record(self, name, *args):
        if not self.is_windows:
            self.actions.append((name,) + args)

    def _input_log(self, message):
        cb = getattr(self, "on_input_log", None)
        if cb is None:
            return
        self._input_log_count += 1
        now = time.monotonic()
        if self._input_log_count > 1 and now - self._input_log_last < 5.0:
            return  # 5 秒內只報首筆，防 Delay 短循環洗版（推定節流）
        self._input_log_last = now
        try:
            cb(message)
        except Exception:
            pass

    # ---------- H/S 擬人化（降級，非真硬件，見 Backend 說明） ----------
    def set_sim_mode(self, mode):
        mode = _safe_int(mode, 0)
        self.sim_mode = mode if mode in (0, 1, 2) else 0
        self._record("set_sim_mode", self.sim_mode)
        return self.sim_mode

    def _human_delay(self, sim, lo, hi):
        """H/S 隨機延遲：sim=1 用 [lo,hi]、sim=2 放大約 3 倍（上限 0.15s）。"""
        if not sim:
            return 0.0
        if sim >= 2:
            lo, hi = lo * 3, min(0.15, hi * 3)
        delay = self.sim_rng.uniform(lo, hi)
        self.sim_delays.append(delay)
        self.sim_sleep(delay)
        return delay

    def scan_code(self, vk):
        """VK 的掃描碼：Windows MapVirtualKey，失敗/非 Windows 查表。"""
        vk = _safe_int(vk, 0)
        if not vk:
            # 清單14C：非數值鍵碼原洩漏 ValueError；查無掃描碼
            # 回 0（清單8 MapVirtualKey 失敗慣例）
            return 0
        if self.is_windows:
            scan = self._user32.MapVirtualKeyW(vk, 0)
            if scan:
                return int(scan)
        # 清單8：查無掃描碼回 0（MapVirtualKey 失敗回 0），
        # 原回傳 vk 本身冒充掃描碼，KeyDown 會送錯碼。
        return _VK_SCAN.get(vk, 0)

    # ---------- 滑鼠 ----------
    def mouse_move(self, x, y, sim=0):
        x, y = _safe_int(x), _safe_int(y)
        sim = _safe_int(sim, 0)
        if not sim:
            self._record("mouse_move", x, y)
            if self.is_windows:
                self._user32.SetCursorPos(x, y)
            else:
                self.fake_cursor = (x, y)
            return
        # H：少量插值步；S：多步插值＋中途微抖（終點精確），隨機步間延遲
        steps = self.sim_rng.randint(3, 5) if sim == 1 \
            else self.sim_rng.randint(8, 16)
        self._record("mouse_move_hs", x, y, sim, steps)
        sx, sy = self.get_cursor_pos()
        for i in range(1, steps + 1):
            px = round(sx + (x - sx) * i / steps)
            py = round(sy + (y - sy) * i / steps)
            if sim >= 2 and i < steps:
                px += self.sim_rng.randint(-2, 2)
                py += self.sim_rng.randint(-2, 2)
            if self.is_windows:
                self._user32.SetCursorPos(px, py)
            else:
                self.fake_cursor = (px, py)
            self._human_delay(1, 0.002, 0.008)
        if self.is_windows:
            self._user32.SetCursorPos(x, y)
        else:
            self.fake_cursor = (x, y)

    def mouse_move_r(self, dx, dy, sim=0):
        cx, cy = self.get_cursor_pos()
        self.mouse_move(cx + _safe_int(dx), cy + _safe_int(dy), sim=sim)

    def _mouse_event(self, flags, data=0):
        # 以 SendInput 送出滑鼠事件（普通模擬；H/S 滑鼠無掃描碼概念，
        # 差異在擬人延遲/路徑，事件本身同為 SendInput——降級註記）
        inp = _INPUT()
        inp.type = 0  # INPUT_MOUSE
        inp.u.mi.dwFlags = flags
        inp.u.mi.mouseData = data
        self._user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(inp))

    _BTN_FLAGS = {  # button: (down旗標, up旗標)
        "left": (0x0002, 0x0004), "right": (0x0008, 0x0010),
        "middle": (0x0020, 0x0040),
    }

    def mouse_down(self, button="left", sim=0):
        button = str(button).lower()
        if button not in self._BTN_FLAGS:
            button = "left"
        sim = _safe_int(sim, 0)
        if sim:
            self._record("mouse_down_hs", button, sim)
            self._human_delay(sim, 0.003, 0.012)
        else:
            self._record("mouse_down", button)
        self._last_click = CLICK_CODES.get(button, 32769)
        if self.is_windows:
            self._mouse_event(self._BTN_FLAGS[button][0])

    def mouse_up(self, button="left", sim=0):
        button = str(button).lower()
        if button not in self._BTN_FLAGS:
            button = "left"
        sim = _safe_int(sim, 0)
        if sim:
            self._record("mouse_up_hs", button, sim)
            self._human_delay(sim, 0.003, 0.012)
        else:
            self._record("mouse_up", button)
        if self.is_windows:
            self._mouse_event(self._BTN_FLAGS[button][1])

    def mouse_click(self, button="left", count=1, double=False, sim=0):
        button = str(button).lower()
        if button not in self._BTN_FLAGS:
            button = "left"
        count = _safe_int(count, 0)
        if count <= 0:
            # Step16C：LeftClick 0/負次數原被 max(1) 強制點 1 次
            # （command.ini LeftClick {次數}；引擎層已擋、後端直呼未擋）。
            return
        sim = _safe_int(sim, 0)
        if not sim:
            self._record("mouse_click", button, count, bool(double))
            self._last_click = CLICK_CODES.get(button, 32769)
            for _ in range(count):
                self.mouse_down(button)
                time.sleep(0.01)
                self.mouse_up(button)
                if double:
                    time.sleep(0.03)
                    self.mouse_down(button)
                    time.sleep(0.01)
                    self.mouse_up(button)
                time.sleep(0.01)
            return
        self._record("mouse_click_hs", button, count, bool(double), sim)
        self._last_click = CLICK_CODES.get(button, 32769)
        for _ in range(count):
            self.mouse_down(button, sim=sim)
            self._human_delay(sim, 0.01, 0.03)    # 按住時間擬人化
            self.mouse_up(button, sim=sim)
            if double:
                self._human_delay(sim, 0.03, 0.07)
                self.mouse_down(button, sim=sim)
                self._human_delay(sim, 0.01, 0.03)
                self.mouse_up(button, sim=sim)
            self._human_delay(sim, 0.01, 0.04)    # 連點間隔擬人化

    def mouse_wheel(self, amount):
        amount = _safe_int(amount, 0)
        if amount == 0:
            return
        self._record("mouse_wheel", amount)
        if self.is_windows:
            # 原版 MouseWheel 1 = 向上滾一格；WHEEL_DELTA=120
            self._mouse_event(0x0800, (amount * 120) & 0xFFFFFFFF)

    def get_cursor_pos(self):
        if self.is_windows:
            pt = wintypes.POINT()
            self._user32.GetCursorPos(ctypes.byref(pt))
            return (pt.x, pt.y)
        return self.fake_cursor

    def save_mouse_pos(self):
        self._saved_pos = self.get_cursor_pos()
        self._record("save_mouse_pos", self._saved_pos)

    def restore_mouse_pos(self):
        if self._saved_pos:
            self.mouse_move(*self._saved_pos)

    def lock_mouse(self):
        """鎖定滑鼠位置（ClipCursor 鎖在目前點；腳本 MoveTo 仍可移動後需重鎖）。"""
        self._record("lock_mouse")
        self._locked = True
        if self.is_windows:
            x, y = self.get_cursor_pos()
            rect = wintypes.RECT(x, y, x + 1, y + 1)
            self._user32.ClipCursor(ctypes.byref(rect))

    def unlock_mouse(self):
        self._record("unlock_mouse")
        self._locked = False
        if self.is_windows:
            self._user32.ClipCursor(None)

    def get_cursor_shape(self, mode=0):
        """回傳目前游標形狀特徵碼（游標 handle 數值；Mock 回 0）。
        mode 照抓抓 DIALOG 290「抓滑鼠方式」：0=預設方式（hCursor）、
        1=方式一（游標圖示熱點+尺寸雜湊，hCursor 無法識別時的替代，
        作法推定）。"""
        if self.is_windows:
            class CURSORINFO(ctypes.Structure):
                _fields_ = [("cbSize", wintypes.DWORD), ("flags", wintypes.DWORD),
                            ("hCursor", wintypes.HANDLE), ("ptScreenPos", wintypes.POINT)]
            ci = CURSORINFO()
            ci.cbSize = ctypes.sizeof(ci)
            if self._user32.GetCursorInfo(ctypes.byref(ci)):
                if _safe_int(mode, 0) == 1 and ci.hCursor:
                    class ICONINFO(ctypes.Structure):
                        _fields_ = [("fIcon", wintypes.BOOL),
                                    ("xHotspot", wintypes.DWORD),
                                    ("yHotspot", wintypes.DWORD),
                                    ("hbmMask", wintypes.HANDLE),
                                    ("hbmColor", wintypes.HANDLE)]
                    ii = ICONINFO()
                    if self._user32.GetIconInfo(ci.hCursor,
                                                ctypes.byref(ii)):
                        for bmp in (ii.hbmMask, ii.hbmColor):
                            if bmp:
                                self._gdi32.DeleteObject(bmp)
                        return int(ii.xHotspot) * 100000 + int(ii.yHotspot)
                return int(ci.hCursor or 0)
            return 0
        return 0

    # ---------- 鍵盤 ----------
    _EXTENDED_VK = (33, 34, 35, 36, 37, 38, 39, 40, 45, 46, 91, 92, 93,
                    111, 144, 163, 165)

    def _key_event(self, vk, up=False, unicode_char=None, scan_mode=False):
        inp = _INPUT()
        inp.type = 1  # INPUT_KEYBOARD
        flags = 0x0002 if up else 0  # KEYEVENTF_KEYUP
        if unicode_char is not None:
            # unicode_char 可為單字元或 UTF-16 code unit（代理對逐一送）
            inp.u.ki.wScan = (unicode_char if isinstance(unicode_char, int)
                              else ord(unicode_char)) & 0xFFFF
            flags |= 0x0004  # KEYEVENTF_UNICODE
        elif scan_mode:
            # H/S 掃描碼模式（降級，非真硬件）：wVk=0、wScan=掃描碼、
            # KEYEVENTF_SCANCODE(0x0008)，擴充鍵另加 EXTENDEDKEY
            inp.u.ki.wVk = 0
            inp.u.ki.wScan = self.scan_code(vk)
            flags |= 0x0008
            if _safe_int(vk, 0) in self._EXTENDED_VK:
                flags |= 0x0001  # KEYEVENTF_EXTENDEDKEY
        else:
            inp.u.ki.wVk = _safe_int(vk, 0)
            scan = self._user32.MapVirtualKeyW(_safe_int(vk, 0), 0)
            inp.u.ki.wScan = scan
            if _safe_int(vk, 0) in self._EXTENDED_VK:
                flags |= 0x0001  # KEYEVENTF_EXTENDEDKEY
        inp.u.ki.dwFlags = flags
        self._user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(inp))

    def key_down(self, vk, sim=0):
        vk = _safe_int(vk, 0)
        if not 1 <= vk <= 254:
            return  # 清單15C：非法鍵碼原在 Windows WORD 賦值溢位/送錯碼
        sim = _safe_int(sim, 0)
        if sim:
            self._record("key_down_hs", vk, sim, self.scan_code(vk))
            self._human_delay(sim, 0.003, 0.012)
        else:
            self._record("key_down", vk)
        self._last_key = vk
        if self.is_windows:
            # 清單29：H/S 優先原生掃描碼 SendInput（qm_native.dll），
            # 不可用退回 ctypes 版；仍用戶態，非真硬體（需驅動）
            done = None
            if sim:
                try:
                    import qm_native
                    done = qm_native.native_send_key_scan(vk, True)
                except Exception:
                    done = None
            if not done:
                self._key_event(vk, up=False, scan_mode=bool(sim))

    def key_up(self, vk, sim=0):
        vk = _safe_int(vk, 0)
        if not 1 <= vk <= 254:
            return
        sim = _safe_int(sim, 0)
        if sim:
            self._record("key_up_hs", vk, sim, self.scan_code(vk))
            self._human_delay(sim, 0.003, 0.012)
        else:
            self._record("key_up", vk)
        if self.is_windows:
            done = None
            if sim:
                try:
                    import qm_native
                    done = qm_native.native_send_key_scan(vk, False)
                except Exception:
                    done = None
            if not done:
                self._key_event(vk, up=True, scan_mode=bool(sim))

    def key_press(self, vk, count=1, sim=0):
        vk = _safe_int(vk, 0)
        count = _safe_int(count, 0)
        if count <= 0 or not 1 <= vk <= 254:
            # Step16C：KeyPress 次數 0/負或鍵碼 0 原強制按 1 次。
            return
        sim = _safe_int(sim, 0)
        self._last_key = vk
        # F10回報：送鍵時序日誌（按下保持約10ms；遊戲若收不到，
        # 日誌可證明已送出，屬遊戲輪詢/焦點問題而非熱鍵未觸發）
        self._input_log("已送出按鍵 vk=%d 次數=%d（按下保持約10ms）"
                        % (vk, count))
        if not sim:
            self._record("key_press", vk, count)
            for _ in range(count):
                if self.is_windows:
                    self._key_event(vk, up=False)
                    time.sleep(0.01)
                    self._key_event(vk, up=True)
                time.sleep(0.01)
            return
        # H/S：掃描碼送鍵＋按住/間隔隨機延遲擬人化（降級，非真硬件）
        self._record("key_press_hs", vk, count, sim, self.scan_code(vk))
        for _ in range(count):
            if self.is_windows:
                self._key_event(vk, up=False, scan_mode=True)
            self._human_delay(sim, 0.01, 0.03)     # 按住時間
            if self.is_windows:
                self._key_event(vk, up=True, scan_mode=True)
            self._human_delay(sim, 0.01, 0.04)     # 連按間隔

    def say_string(self, text):
        """輸入文字（SayString）：逐字以 Unicode 事件送出，支援中文。"""
        text = "" if text is None else str(text)  # None 原打字面 "None"
        self._record("say_string", text)
        if self.is_windows:
            for ch in text:
                if ch == "\n":
                    self.key_press(13)
                    continue
                if ch == "\r":
                    continue
                # 超出 BMP 的字元（如 emoji）需拆 UTF-16 代理對逐一送，
                # 直接 ord() 塞 wScan(WORD) 會溢位報錯
                raw = ch.encode("utf-16-le", "surrogatepass")
                for i in range(0, len(raw), 2):
                    unit = raw[i] | (raw[i + 1] << 8)
                    self._key_event(0, up=False, unicode_char=unit)
                    self._key_event(0, up=True, unicode_char=unit)
                time.sleep(0.005)

    def _scan_pressed_key(self):
        # 輪詢鍵盤狀態，回傳目前按下的第一個鍵碼（排除滑鼠鍵 1/2/4）
        for vk in range(8, 256):
            if vk in (16, 17, 18):  # 修飾鍵本身也算，但優先找一般鍵
                continue
            if self._user32.GetAsyncKeyState(vk) & 0x8000:
                return vk
        for vk in (16, 17, 18):
            if self._user32.GetAsyncKeyState(vk) & 0x8000:
                return vk
        return 0

    def wait_key(self):
        """等待使用者按任意鍵，回傳鍵碼（阻塞）。Mock 回佇列或 13(Enter)。"""
        self._record("wait_key")
        if not self.is_windows:
            vk = self.wait_key_queue.pop(0) if self.wait_key_queue else 13
            self._last_key = vk
            return vk
        # 先等所有鍵放開，避免把啟動熱鍵誤判
        while self._scan_pressed_key():
            time.sleep(0.02)
        while True:
            vk = self._scan_pressed_key()
            if vk:
                self._last_key = vk
                return vk
            time.sleep(0.01)

    def get_last_key(self):
        if self.is_windows:
            vk = self._scan_pressed_key()
            if vk:
                self._last_key = vk
        return self._last_key

    def wait_click(self):
        """等待使用者按任意滑鼠鍵，回傳代碼（左32769/右32770/中32771，推定）。"""
        self._record("wait_click")
        if not self.is_windows:
            code = self.wait_click_queue.pop(0) if self.wait_click_queue else 32769
            self._last_click = code
            return code
        btns = ((1, "left"), (2, "right"), (4, "middle"))
        while any(self._user32.GetAsyncKeyState(vk) & 0x8000 for vk, _ in btns):
            time.sleep(0.02)
        while True:
            for vk, name in btns:
                if self._user32.GetAsyncKeyState(vk) & 0x8000:
                    self._last_click = CLICK_CODES[name]
                    return self._last_click
            time.sleep(0.01)

    def get_last_click(self):
        if self.is_windows:
            for vk, name in ((1, "left"), (2, "right"), (4, "middle")):
                if self._user32.GetAsyncKeyState(vk) & 0x8000:
                    self._last_click = CLICK_CODES[name]
        return self._last_click

    # ---------- 螢幕 ----------
    def screen_size(self):
        """主螢幕尺寸 (寬, 高)（原版 Sys.GetScRX/GetScRY 語意）。"""
        if self.is_windows:
            return (self._user32.GetSystemMetrics(0),    # SM_CXSCREEN
                    self._user32.GetSystemMetrics(1))    # SM_CYSCREEN
        return self.fake_size

    def virtual_screen_size(self):
        """多螢幕虛擬桌面 (x, y, 寬, 高)：涵蓋所有螢幕的邊界矩形。

        Windows 用 SM_XVIRTUALSCREEN(76)/SM_YVIRTUALSCREEN(77)/
        SM_CXVIRTUALSCREEN(78)/SM_CYVIRTUALSCREEN(79)；x/y 可為負數
        （副螢幕在主螢幕左/上方時）。Mock 回 fake_virtual_screen，
        未設定時為 (0, 0, fake_size 寬, fake_size 高)。
        """
        if self.is_windows:
            get = self._user32.GetSystemMetrics
            x, y, w, h = get(76), get(77), get(78), get(79)
            if w > 0 and h > 0:
                return (x, y, w, h)
            w, h = self.screen_size()
            return (0, 0, w, h)
        if self.fake_virtual_screen is not None:
            return tuple(self.fake_virtual_screen)
        return (0, 0, self.fake_size[0], self.fake_size[1])

    def is_admin(self):
        """目前程序是否以系統管理員權限執行。

        Windows 用 shell32.IsUserAnAdmin()；Mock 回 fake_admin（預設 False，
        測試可自行設定）。
        """
        if self.is_windows:
            try:
                shell32 = self._shell32 or ctypes.windll.shell32
                return bool(shell32.IsUserAnAdmin())
            except Exception:
                return False
        return bool(self.fake_admin)

    def screen_depth(self):
        if self.is_windows:
            hdc = self._user32.GetDC(None)
            try:
                return self._gdi32.GetDeviceCaps(hdc, 12)  # BITSPIXEL
            finally:
                self._user32.ReleaseDC(None, hdc)
        return 32

    def get_pixel_color(self, x, y):
        """取得指定點顏色，回傳 BGR 字串。"""
        x, y = _safe_int(x), _safe_int(y)
        if self.is_windows:
            hdc = self._user32.GetDC(None)
            try:
                c = self._gdi32.GetPixel(hdc, x, y)  # COLORREF = 0x00BBGGRR
            finally:
                self._user32.ReleaseDC(None, hdc)
            if c == 0xFFFFFFFF:
                return "000000"
            return "%02X%02X%02X" % ((c >> 16) & 0xFF, (c >> 8) & 0xFF, c & 0xFF)
        try:
            r, g, b = self.fake_pixels.get((x, y), (0, 0, 0))
        except (TypeError, ValueError):
            r = g = b = 0
        return _bgr_str(r, g, b)

    def capture_region(self, x1, y1, x2, y2, capture_blt=False):
        """擷取區域像素：回傳 (寬, 高, bytes)，每像素 BGR 三位元組、由上而下。"""
        x1, y1, x2, y2 = (_safe_int(x1), _safe_int(y1),
                          _safe_int(x2), _safe_int(y2))
        if x2 < x1:
            x1, x2 = x2, x1
        if y2 < y1:
            y1, y2 = y2, y1
        w, h = x2 - x1 + 1, y2 - y1 + 1
        if w <= 0 or h <= 0:
            return (0, 0, b"")
        if w * h > 64 * 1024 * 1024:
            # Step16C：超大區域原配置巨量記憶體 MemoryError 崩潰；
            # 回空圖讓找色/找圖走找不到路徑（推定上限 64M 像素）。
            return (0, 0, b"")
        if not self.is_windows:
            buf = bytearray(w * h * 3)
            for (px, py), (r, g, b) in self.fake_pixels.items():
                if x1 <= px <= x2 and y1 <= py <= y2:
                    i = ((py - y1) * w + (px - x1)) * 3
                    buf[i], buf[i + 1], buf[i + 2] = b, g, r
            return (w, h, bytes(buf))
        # Windows：BitBlt 到記憶體 DC，再以 GetDIBits 取 32bpp BGRA 轉 BGR
        user32, gdi32 = self._user32, self._gdi32
        hdc_screen = user32.GetDC(None)
        hdc_mem = gdi32.CreateCompatibleDC(hdc_screen) if hdc_screen else None
        hbmp = (gdi32.CreateCompatibleBitmap(hdc_screen, w, h)
                if hdc_mem else None)
        if not hbmp:
            if hdc_mem:
                gdi32.DeleteDC(hdc_mem)
            if hdc_screen:
                user32.ReleaseDC(None, hdc_screen)
            return (w, h, bytes(w * h * 3))  # 擷取失敗回黑圖，不崩潰
        old = gdi32.SelectObject(hdc_mem, hbmp)
        try:
            gdi32.BitBlt(hdc_mem, 0, 0, w, h, hdc_screen, x1, y1,
                         0x40CC0020 if capture_blt else 0x00CC0020)  # SRCCOPY|CAPTUREBLT（原版增強取色）

            class BITMAPINFOHEADER(ctypes.Structure):
                _fields_ = [("biSize", wintypes.DWORD), ("biWidth", wintypes.LONG),
                            ("biHeight", wintypes.LONG), ("biPlanes", wintypes.WORD),
                            ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD),
                            ("biSizeImage", wintypes.DWORD), ("biXPelsPerMeter", wintypes.LONG),
                            ("biYPelsPerMeter", wintypes.LONG), ("biClrUsed", wintypes.DWORD),
                            ("biClrImportant", wintypes.DWORD)]
            bmi = BITMAPINFOHEADER()
            bmi.biSize = ctypes.sizeof(bmi)
            bmi.biWidth = w
            bmi.biHeight = -h  # 負值=由上而下
            bmi.biPlanes = 1
            bmi.biBitCount = 32
            buf = ctypes.create_string_buffer(w * h * 4)
            gdi32.GetDIBits(hdc_mem, hbmp, 0, h, buf, ctypes.byref(bmi), 0)
            raw = buf.raw
            out = bytearray(w * h * 3)
            out[0::3] = raw[0::4]
            out[1::3] = raw[1::4]
            out[2::3] = raw[2::4]
            return (w, h, bytes(out))
        finally:
            gdi32.SelectObject(hdc_mem, old)
            gdi32.DeleteObject(hbmp)
            gdi32.DeleteDC(hdc_mem)
            user32.ReleaseDC(None, hdc_screen)

    def set_screen(self, w, h, depth=32):
        """設定螢幕解析度/色深，成功回 1、失敗回 0（Mock 只記錄）。"""
        # 清單14C：寬/高非正或色深不在 8/16/24/32（Sys.ini 設置
        # 屏幕，色深值域推定同插件層驗證）直接失敗回 0；原 Mock
        # 照收並把 fake_size 改成 (0,0)，後續取色/截圖全錯位
        try:
            w, h, depth = _safe_int(w), _safe_int(h), int(depth)
        except (TypeError, ValueError, OverflowError):
            return 0
        if w <= 0 or h <= 0 or depth not in (8, 16, 24, 32):
            return 0
        self._record("set_screen", w, h, depth)
        if not self.is_windows:
            self.fake_size = (_safe_int(w), _safe_int(h))
            return 1

        class DEVMODE(ctypes.Structure):
            _fields_ = [("dmDeviceName", wintypes.WCHAR * 32),
                        ("dmSpecVersion", wintypes.WORD), ("dmDriverVersion", wintypes.WORD),
                        ("dmSize", wintypes.WORD), ("dmDriverExtra", wintypes.WORD),
                        ("dmFields", wintypes.DWORD), ("dmPositionX", wintypes.LONG),
                        ("dmPositionY", wintypes.LONG), ("dmDisplayOrientation", wintypes.DWORD),
                        ("dmDisplayFixedOutput", wintypes.DWORD), ("dmColor", ctypes.c_short),
                        ("dmDuplex", ctypes.c_short), ("dmYResolution", ctypes.c_short),
                        ("dmTTOption", ctypes.c_short), ("dmCollate", ctypes.c_short),
                        ("dmFormName", wintypes.WCHAR * 32), ("dmLogPixels", wintypes.WORD),
                        ("dmBitsPerPel", wintypes.DWORD), ("dmPelsWidth", wintypes.DWORD),
                        ("dmPelsHeight", wintypes.DWORD), ("dmDisplayFlags", wintypes.DWORD),
                        ("dmDisplayFrequency", wintypes.DWORD),
                        # 以下為 DEVMODEW 尾段，缺了 dmSize(220) 不符，
                        # ChangeDisplaySettingsW 可能直接失敗
                        ("dmICMMethod", wintypes.DWORD), ("dmICMIntent", wintypes.DWORD),
                        ("dmMediaType", wintypes.DWORD), ("dmDitherType", wintypes.DWORD),
                        ("dmReserved1", wintypes.DWORD), ("dmReserved2", wintypes.DWORD),
                        ("dmPanningWidth", wintypes.DWORD),
                        ("dmPanningHeight", wintypes.DWORD)]
        dm = DEVMODE()
        dm.dmSize = ctypes.sizeof(dm)
        dm.dmPelsWidth, dm.dmPelsHeight = _safe_int(w), _safe_int(h)
        dm.dmBitsPerPel = int(depth)
        dm.dmFields = 0x00080000 | 0x00100000 | 0x00040000  # 寬/高/色深
        # CDS_UPDATEREGISTRY=1；回傳 DISP_CHANGE_SUCCESSFUL=0 為成功
        ret = self._user32.ChangeDisplaySettingsW(ctypes.byref(dm), 1)
        return 1 if ret == 0 else 0

    # ---------- 窗口 ----------
    def register_fake_window(self, title="", class_name="", rect=(0, 0, 100, 100),
                             client=None, exe_path="", pid=0, parent=0):
        """Mock 測試用：登記一個假窗口，回傳 hwnd。"""
        hwnd = self._next_fake_hwnd
        self._next_fake_hwnd += 1
        self.fake_windows[hwnd] = {
            "title": title, "class": class_name, "rect": rect,
            "client": client or rect, "exe": exe_path, "visible": True,
            "parent": _safe_int(parent, 0), "top": False,
            "pid": _safe_int(pid, 0)}
        return hwnd

    def _fake(self, hwnd):
        try:
            return self.fake_windows.get(_safe_int(hwnd, 0))
        except (TypeError, ValueError):
            # 清單14C：非數值句柄原洩漏 ValueError（window_text
            # ("abc") 等）；視為窗口不存在回 None，呼叫端回
            # 空字串/0（推定，比照句柄 0 慣例）
            return None

    def window_find(self, class_name, title):
        """依類名/標題找窗口（0 或空字串=不限），回傳 hwnd，找不到 0。"""
        self._record("window_find", class_name, title)
        if self.is_windows:
            cls = str(class_name) if class_name not in (0, "0", "", None) else None
            ttl = str(title) if title not in (0, "0", "", None) else None
            return int(self._user32.FindWindowW(cls, ttl) or 0)
        for hwnd, info in self.fake_windows.items():
            if class_name not in (0, "0", "", None) and info["class"] != str(class_name):
                continue
            if title not in (0, "0", "", None) and info["title"] != str(title):
                continue
            return hwnd
        return 0

    def window_find_ex(self, parent, child, class_name, title):
        self._record("window_find_ex", parent, child, class_name, title)
        if self.is_windows:
            cls = str(class_name) if class_name not in (0, "0", "", None) else None
            ttl = str(title) if title not in (0, "0", "", None) else None
            return int(self._user32.FindWindowExW(
                _safe_int(parent, 0) or None, _safe_int(child, 0) or None, cls, ttl) or 0)
        for hwnd, info in self.fake_windows.items():
            if parent and info.get("parent") != _safe_int(parent, 0):
                continue
            if child and hwnd <= _safe_int(child, 0):
                continue
            if class_name not in (0, "0", "", None) and info["class"] != str(class_name):
                continue
            if title not in (0, "0", "", None) and info["title"] != str(title):
                continue
            return hwnd
        return 0

    def window_search(self, title_substr):
        """模糊搜尋標題含指定文字的窗口，回傳 hwnd 清單。"""
        self._record("window_search", title_substr)
        result = []
        if self.is_windows:
            needle = str(title_substr)
            CB = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

            def _cb(hwnd, _lp):
                # 標題可超過 512 字，固定緩衝會使搜尋漏窗
                n = self._user32.GetWindowTextLengthW(hwnd)
                buf = ctypes.create_unicode_buffer(max(1, n + 1))
                self._user32.GetWindowTextW(hwnd, buf, n + 1)
                if needle in buf.value:
                    result.append(_safe_int(hwnd, 0))
                return True
            self._user32.EnumWindows(CB(_cb), 0)
            return result
        for hwnd, info in self.fake_windows.items():
            if str(title_substr) in info["title"]:
                result.append(hwnd)
        return result

    def window_parent(self, hwnd):
        """父視窗句柄（抓抓句柄頁 DIALOG 292「當前父視窗」）。"""
        if self.is_windows:
            return int(self._user32.GetParent(_safe_int(hwnd, 0)) or 0)
        info = self._fake(hwnd)
        return _safe_int(info.get('parent', 0), 0) if info else 0

    def window_children(self, hwnd, recursive=False):
        """子視窗句柄清單（抓抓「選擇視窗」樹需展開子窗，DIALOG 292
        SysTreeView32；EnumWindows 只給頂層窗，舊版樹永遠無子節點）。
        recursive=True 時回傳全部後代（深度優先、去重、防環）。"""
        hwnd = _safe_int(hwnd, 0)
        if not hwnd:
            return []
        if self.is_windows:
            result = []
            CB = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND,
                                    wintypes.LPARAM)
            def _cb(child, _lp):
                result.append(_safe_int(child, 0))
                return True
            # EnumChildWindows 本身即遞迴枚舉全部後代；非遞迴時以
            # GetParent 過濾直屬子窗。
            self._user32.EnumChildWindows(hwnd, CB(_cb), 0)
            if recursive:
                return result
            return [c for c in result
                    if int(self._user32.GetParent(c) or 0) == hwnd]
        direct = [h for h, info in self.fake_windows.items()
                  if _safe_int(info.get('parent', 0), 0) == hwnd]
        if not recursive:
            return direct
        out, seen = [], set()
        stack = list(reversed(direct))
        while stack:
            cur = stack.pop()
            if cur in seen:
                continue
            seen.add(cur); out.append(cur)
            stack.extend(reversed(self.window_children(cur)))
        return out

    def window_foreground(self):
        if self.is_windows:
            return int(self._user32.GetForegroundWindow() or 0)
        return self._fake_foreground

    def window_mouse_point(self):
        if self.is_windows:
            pt = wintypes.POINT()
            self._user32.GetCursorPos(ctypes.byref(pt))
            return int(self._user32.WindowFromPoint(pt) or 0)
        x, y = self.fake_cursor
        for hwnd, info in self.fake_windows.items():
            x1, y1, x2, y2 = info["rect"]
            if x1 <= x <= x2 and y1 <= y <= y2:
                return hwnd
        return 0

    def window_key_focus(self):
        """取得目前可接收按鍵的窗口（前景窗口的焦點子窗口，無則前景窗口）。"""
        if self.is_windows:
            fg = self._user32.GetForegroundWindow()
            if not fg:
                return 0
            tid = self._user32.GetWindowThreadProcessId(fg, None)

            class GUITHREADINFO(ctypes.Structure):
                _fields_ = [("cbSize", wintypes.DWORD), ("flags", wintypes.DWORD),
                            ("hwndActive", wintypes.HWND), ("hwndFocus", wintypes.HWND),
                            ("hwndCapture", wintypes.HWND), ("hwndMenuOwner", wintypes.HWND),
                            ("hwndMoveSize", wintypes.HWND), ("hwndCaret", wintypes.HWND),
                            ("rcCaret", wintypes.RECT)]
            gti = GUITHREADINFO()
            gti.cbSize = ctypes.sizeof(gti)
            # 清單35：原版 Window.dll 0x10001d70 順序
            # hwndFocus -> hwndActive -> 前景窗口（證實）。
            if self._user32.GetGUIThreadInfo(tid, ctypes.byref(gti)):
                if gti.hwndFocus:
                    return int(gti.hwndFocus)
                if gti.hwndActive:
                    return int(gti.hwndActive)
            return int(fg)
        return self._fake_foreground

    def _show_window(self, hwnd, cmd, name):
        self._record(name, _safe_int(hwnd, 0))
        if self.is_windows:
            return 1 if self._user32.ShowWindow(_safe_int(hwnd, 0), cmd) else 0
        info = self._fake(hwnd)
        if info is not None:
            info["visible"] = cmd not in (0, 2, 6)  # SW_HIDE/SW_SHOWMINIMIZED/SW_MINIMIZE
        return 1 if info else 0

    def window_active(self, hwnd):
        self._record("window_active", _safe_int(hwnd, 0))
        if self.is_windows:
            # 清單35：原版 Active 無 ShowWindow，IsWindow 否回 0，
            # 否則回 SetForegroundWindow BOOL（證實）。
            if not self._user32.IsWindow(_safe_int(hwnd, 0)):
                return 0
            return 1 if self._user32.SetForegroundWindow(_safe_int(hwnd, 0)) else 0
        self._fake_foreground = _safe_int(hwnd, 0)
        return 1 if self._fake(hwnd) else 0

    def window_close(self, hwnd):
        self._record("window_close", _safe_int(hwnd, 0))
        if self.is_windows:
            return 1 if self._user32.PostMessageW(_safe_int(hwnd, 0), 0x0010, 0, 0) else 0
        # 清單8：句柄 0/不存在回 0（比照 Active/Max/Min 等），
        # 原無條件回 1 假裝關閉成功。
        return 1 if self.fake_windows.pop(_safe_int(hwnd, 0), None) else 0

    def window_close_ex(self, hwnd):
        """完全關閉窗口（證據：Window.ini「完全關閉窗口(窗口句柄)」、
        Window.dll 字串 CloseEx）。原版確切作法無證據，推定為強制關閉：
        先送 WM_CLOSE，窗口仍存在則結束其程序。"""
        self._record("window_close_ex", _safe_int(hwnd, 0))
        if self.is_windows:
            hwnd = _safe_int(hwnd, 0)
            self._user32.PostMessageW(hwnd, 0x0010, 0, 0)  # WM_CLOSE
            if self._user32.IsWindow(hwnd):
                pid = wintypes.DWORD()
                self._user32.GetWindowThreadProcessId(
                    hwnd, ctypes.byref(pid))
                if pid.value:
                    return self.process_terminate(pid.value)
            return 1
        return 1 if self.fake_windows.pop(_safe_int(hwnd, 0), None) else 0

    def window_max(self, hwnd):
        return self._show_window(hwnd, 3, "window_max")      # SW_MAXIMIZE

    def window_min(self, hwnd):
        return self._show_window(hwnd, 2, "window_min")      # SW_SHOWMINIMIZED（清單35 原版證實，非 SW_MINIMIZE=6）

    def window_restore(self, hwnd):
        return self._show_window(hwnd, 9, "window_restore")  # SW_RESTORE

    def window_hide(self, hwnd):
        return self._show_window(hwnd, 0, "window_hide")     # SW_HIDE

    def window_show(self, hwnd):
        return self._show_window(hwnd, 5, "window_show")     # SW_SHOW

    def window_move(self, hwnd, x, y):
        self._record("window_move", _safe_int(hwnd, 0), _safe_int(x), _safe_int(y))
        if self.is_windows:
            rect = wintypes.RECT()
            self._user32.GetWindowRect(_safe_int(hwnd, 0), ctypes.byref(rect))
            return 1 if self._user32.MoveWindow(
                _safe_int(hwnd, 0), _safe_int(x), _safe_int(y), rect.right - rect.left,
                rect.bottom - rect.top, True) else 0
        info = self._fake(hwnd)
        if info:
            x1, y1, x2, y2 = info["rect"]
            info["rect"] = (_safe_int(x), _safe_int(y), _safe_int(x) + x2 - x1, _safe_int(y) + y2 - y1)
            return 1
        return 0

    def window_size(self, hwnd, w, h):
        self._record("window_size", _safe_int(hwnd, 0), _safe_int(w), _safe_int(h))
        if self.is_windows:
            rect = wintypes.RECT()
            self._user32.GetWindowRect(_safe_int(hwnd, 0), ctypes.byref(rect))
            return 1 if self._user32.MoveWindow(
                _safe_int(hwnd, 0), rect.left, rect.top, _safe_int(w), _safe_int(h), True) else 0
        info = self._fake(hwnd)
        if info:
            x1, y1, _, _ = info["rect"]
            info["rect"] = (x1, y1, x1 + _safe_int(w), y1 + _safe_int(h))
            return 1
        return 0

    def window_set_client_size(self, hwnd, w, h):
        """改變窗口客戶區大小（證據：Window.ini「改變窗口客戶區大小
        (窗口句柄,寬,高)」、Window.dll 字串 SetClientSize）。"""
        self._record("window_set_client_size", _safe_int(hwnd, 0), _safe_int(w), _safe_int(h))
        if self.is_windows:
            hwnd = _safe_int(hwnd, 0)
            rect = wintypes.RECT()
            client = wintypes.RECT()
            self._user32.GetWindowRect(hwnd, ctypes.byref(rect))
            self._user32.GetClientRect(hwnd, ctypes.byref(client))
            frame_w = (rect.right - rect.left) - (client.right - client.left)
            frame_h = (rect.bottom - rect.top) - (client.bottom - client.top)
            return 1 if self._user32.MoveWindow(
                hwnd, rect.left, rect.top,
                _safe_int(w) + frame_w, _safe_int(h) + frame_h, True) else 0
        info = self._fake(hwnd)
        if info:
            cx1, cy1, _, _ = info["client"]
            info["client"] = (cx1, cy1, cx1 + _safe_int(w), cy1 + _safe_int(h))
            x1, y1, _, _ = info["rect"]
            info["rect"] = (x1, y1, cx1 + _safe_int(w), cy1 + _safe_int(h))
            return 1
        return 0

    def window_top(self, hwnd, on):
        """窗口置頂/取消置頂（on=1 置頂、0 取消）。"""
        self._record("window_top", _safe_int(hwnd, 0), int(bool(on)))
        if self.is_windows:
            insert_after = -1 if on else -2  # HWND_TOPMOST / HWND_NOTOPMOST
            return 1 if self._user32.SetWindowPos(
                _safe_int(hwnd, 0), insert_after, 0, 0, 0, 0, 0x0001 | 0x0002) else 0
        info = self._fake(hwnd)
        if info:
            info["top"] = bool(on)
            return 1
        return 0

    def window_text(self, hwnd):
        if self.is_windows:
            n = self._user32.GetWindowTextLengthW(_safe_int(hwnd, 0))
            buf = ctypes.create_unicode_buffer(n + 1)
            self._user32.GetWindowTextW(_safe_int(hwnd, 0), buf, n + 1)
            return buf.value
        info = self._fake(hwnd)
        return info["title"] if info else ""

    def window_set_text(self, hwnd, text):
        """改變窗口標題（證據：Window.ini「改變窗口標題(窗口句柄,字符串)」、
        Window.dll 字串 SetText）。"""
        text = str(text)
        self._record("window_set_text", _safe_int(hwnd, 0), text)
        if self.is_windows:
            return 1 if self._user32.SetWindowTextW(_safe_int(hwnd, 0), text) else 0
        info = self._fake(hwnd)
        if info:
            info["title"] = text
            return 1
        return 0

    def window_text_ex(self, hwnd, type_=0):
        """得到窗口信息（證據：Window.ini「得到窗口信息(窗口句柄,類型)
        [類型0:標題信息,類型1:文本信息]」、Window.dll 字串 GetTextEx）。
        類型1 以 WM_GETTEXT 取控件文本（推定作法）。"""
        self._record("window_text_ex", _safe_int(hwnd, 0), _safe_int(type_, 0))
        if _safe_int(type_, 0) == 0:
            return self.window_text(hwnd)
        if self.is_windows:
            hwnd = _safe_int(hwnd, 0)
            n = self._user32.SendMessageW(hwnd, 0x000E, 0, 0)  # WM_GETTEXTLENGTH
            buf = ctypes.create_unicode_buffer(int(n) + 1)
            self._user32.SendMessageW(  # WM_GETTEXT
                hwnd, 0x000D, int(n) + 1, ctypes.cast(buf, ctypes.c_void_p))
            return buf.value
        info = self._fake(hwnd)
        return info.get("text", info["title"]) if info else ""

    def window_class(self, hwnd):
        if self.is_windows:
            buf = ctypes.create_unicode_buffer(256)
            self._user32.GetClassNameW(_safe_int(hwnd, 0), buf, 256)
            return buf.value
        info = self._fake(hwnd)
        return info["class"] if info else ""

    def window_is_window(self, hwnd):
        if self.is_windows:
            return 1 if self._user32.IsWindow(_safe_int(hwnd, 0)) else 0
        return 1 if self._fake(hwnd) else 0

    def window_exe_path(self, hwnd):
        if self.is_windows:
            pid = wintypes.DWORD()
            self._user32.GetWindowThreadProcessId(_safe_int(hwnd, 0), ctypes.byref(pid))
            return self.process_exe_path(pid.value)
        info = self._fake(hwnd)
        return info["exe"] if info else ""

    def window_rect(self, hwnd):
        if self.is_windows:
            rect = wintypes.RECT()
            self._user32.GetWindowRect(_safe_int(hwnd, 0), ctypes.byref(rect))
            return (rect.left, rect.top, rect.right, rect.bottom)
        info = self._fake(hwnd)
        return info["rect"] if info else (0, 0, 0, 0)

    def window_client_rect(self, hwnd):
        """客戶區在螢幕上的矩形 (x1,y1,x2,y2)。"""
        if self.is_windows:
            rect = wintypes.RECT()
            self._user32.GetClientRect(_safe_int(hwnd, 0), ctypes.byref(rect))
            pt = wintypes.POINT(0, 0)
            self._user32.ClientToScreen(_safe_int(hwnd, 0), ctypes.byref(pt))
            return (pt.x, pt.y, pt.x + rect.right, pt.y + rect.bottom)
        info = self._fake(hwnd)
        return info["client"] if info else (0, 0, 0, 0)

    # ---------- 後台訊息 ----------
    def window_send_string(self, hwnd, text):
        """後台發送文字到窗口（WM_CHAR 逐字）。"""
        text = str(text)
        self._record("window_send_string", _safe_int(hwnd, 0), text)
        if not _safe_int(hwnd, 0):
            return 0  # 清單8：句柄 0 回 0（PostMessage(0) 必失敗）
        if self.is_windows:
            ok = 1
            for ch in text:
                if not self._user32.PostMessageW(_safe_int(hwnd, 0), 0x0102,
                                                 ord(ch), 0):
                    ok = 0
            return ok
        return 1 if self._fake(hwnd) else 0

    def window_send_key(self, hwnd, vk, action="press"):
        """後台按鍵：action='down'/'up'/'press'（WM_KEYDOWN/WM_KEYUP）。"""
        vk = _safe_int(vk, 0)
        self._record("window_send_key", _safe_int(hwnd, 0), vk, action)
        if not _safe_int(hwnd, 0):
            return 0  # 清單8：句柄 0 回 0（同上）
        if self.is_windows:
            scan = self._user32.MapVirtualKeyW(vk, 0)
            ok = 1
            if action in ("down", "press"):
                lparam = 1 | (scan << 16)
                if not self._user32.PostMessageW(_safe_int(hwnd, 0), 0x0100,
                                                 vk, lparam):
                    ok = 0
            if action in ("up", "press"):
                lparam = 1 | (scan << 16) | (1 << 30) | (1 << 31)
                if not self._user32.PostMessageW(_safe_int(hwnd, 0), 0x0101,
                                                 vk, lparam):
                    ok = 0
            return ok
        return 1 if self._fake(hwnd) else 0

    def bkgnd_click(self, hwnd, x, y, button="left", double=False):
        """後台點擊窗口客戶區座標（x,y)（WM_LBUTTONDOWN/UP 等訊息）。"""
        button = str(button).lower()
        self._record("bkgnd_click", _safe_int(hwnd, 0), _safe_int(x), _safe_int(y), button, bool(double))
        if button not in ("left", "right", "middle", "x1", "x2"):
            return 0
        if self.is_windows:
            msgs = {"left": (0x0201, 0x0202, 0x0001, 0x0203),
                    "right": (0x0204, 0x0205, 0x0002, 0x0206),
                    "middle": (0x0207, 0x0208, 0x0010, 0x0209),
                    # XBUTTON1/2：WM_XBUTTONDOWN/UP/DBLCLK，wParam 高字組
                    "x1": (0x020B, 0x020C, 0x0001 << 16, 0x020D),
                    "x2": (0x020B, 0x020C, 0x0002 << 16, 0x020D)}
            if button not in msgs:
                return 0
            down, up, mk, dbl = msgs[button]
            lparam = (_safe_int(y) << 16) | (_safe_int(x) & 0xFFFF)
            self._user32.PostMessageW(_safe_int(hwnd, 0), down, mk, lparam)
            self._user32.PostMessageW(_safe_int(hwnd, 0), up, 0, lparam)
            if double:
                self._user32.PostMessageW(_safe_int(hwnd, 0), dbl, mk, lparam)
                self._user32.PostMessageW(_safe_int(hwnd, 0), up, 0, lparam)
        return 1

    def bkgnd_pixel_color(self, hwnd, x, y):
        """後台取色：取窗口客戶區 (x,y) 顏色（PrintWindow 擷取窗口畫面）。"""
        x, y = _safe_int(x), _safe_int(y)
        self._record("bkgnd_pixel_color", _safe_int(hwnd, 0), x, y)
        if not self.is_windows:
            info = self._fake(hwnd)
            ox, oy = (info["client"][0], info["client"][1]) if info else (0, 0)
            return self.get_pixel_color(ox + x, oy + y)
        w, h, data = self.bkgnd_capture(hwnd)
        if 0 <= x < w and 0 <= y < h:
            i = (y * w + x) * 3
            return "%02X%02X%02X" % (data[i], data[i + 1], data[i + 2])
        return "000000"

    def bkgnd_capture(self, hwnd):
        """擷取窗口客戶區畫面（PrintWindow），回傳 (寬,高,BGR bytes)。
        被遮擋的窗口也能取得（部分硬體加速窗口可能為黑，屬已知限制）。"""
        if not self.is_windows:
            info = self._fake(hwnd)
            if not info:
                return (0, 0, b"")
            x1, y1, x2, y2 = info["client"]
            return self.capture_region(x1, y1, x2 - 1, y2 - 1)
        # 清單29：優先原生背景截圖（PrintWindow PW_RENDERFULLCONTENT
        # + BitBlt 退回，qm_native.dll），不可用走下方 ctypes 版
        try:
            import qm_native
            cap = qm_native.native_capture_window(_safe_int(hwnd, 0))
            if cap is not None:
                return cap
        except Exception:
            pass
        user32, gdi32 = self._user32, self._gdi32
        rect = wintypes.RECT()
        user32.GetClientRect(_safe_int(hwnd, 0), ctypes.byref(rect))
        w, h = rect.right, rect.bottom
        if w <= 0 or h <= 0:
            return (0, 0, b"")
        hdc_win = user32.GetDC(_safe_int(hwnd, 0))
        hdc_mem = gdi32.CreateCompatibleDC(hdc_win) if hdc_win else None
        hbmp = gdi32.CreateCompatibleBitmap(hdc_win, w, h) if hdc_mem else None
        if not hbmp:
            if hdc_mem:
                gdi32.DeleteDC(hdc_mem)
            if hdc_win:
                user32.ReleaseDC(_safe_int(hwnd, 0), hdc_win)
            return (w, h, bytes(w * h * 3))
        old = gdi32.SelectObject(hdc_mem, hbmp)
        try:
            # PW_CLIENTONLY=1；失敗時退回 BitBlt（只能取可見部分）
            if not user32.PrintWindow(_safe_int(hwnd, 0), hdc_mem, 1):
                gdi32.BitBlt(hdc_mem, 0, 0, w, h, hdc_win, 0, 0, 0x00CC0020)

            class BITMAPINFOHEADER(ctypes.Structure):
                _fields_ = [("biSize", wintypes.DWORD), ("biWidth", wintypes.LONG),
                            ("biHeight", wintypes.LONG), ("biPlanes", wintypes.WORD),
                            ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD),
                            ("biSizeImage", wintypes.DWORD), ("biXPelsPerMeter", wintypes.LONG),
                            ("biYPelsPerMeter", wintypes.LONG), ("biClrUsed", wintypes.DWORD),
                            ("biClrImportant", wintypes.DWORD)]
            bmi = BITMAPINFOHEADER()
            bmi.biSize = ctypes.sizeof(bmi)
            bmi.biWidth, bmi.biHeight = w, -h
            bmi.biPlanes, bmi.biBitCount = 1, 32
            buf = ctypes.create_string_buffer(w * h * 4)
            gdi32.GetDIBits(hdc_mem, hbmp, 0, h, buf, ctypes.byref(bmi), 0)
            raw = buf.raw
            out = bytearray(w * h * 3)
            out[0::3] = raw[0::4]
            out[1::3] = raw[1::4]
            out[2::3] = raw[2::4]
            return (w, h, bytes(out))
        finally:
            gdi32.SelectObject(hdc_mem, old)
            gdi32.DeleteObject(hbmp)
            gdi32.DeleteDC(hdc_mem)
            user32.ReleaseDC(_safe_int(hwnd, 0), hdc_win)

    # ---------- 剪貼簿 / 嗶聲 / 執行程式 ----------
    def clipboard_get(self):
        if not self.is_windows:
            return self._clipboard
        user32, kernel32 = self._user32, self._kernel32
        if not user32.OpenClipboard(None):
            return ""
        try:
            handle = user32.GetClipboardData(13)  # CF_UNICODETEXT
            if not handle:
                return ""
            ptr = kernel32.GlobalLock(handle)
            if not ptr:
                return ""
            try:
                return ctypes.wstring_at(ptr)
            finally:
                kernel32.GlobalUnlock(handle)
        finally:
            user32.CloseClipboard()

    def clipboard_set(self, text):
        text = "" if text is None else str(text)
        self._record("clipboard_set", text)
        if not self.is_windows:
            self._clipboard = text
            return 1
        user32, kernel32 = self._user32, self._kernel32
        if not user32.OpenClipboard(None):
            return 0
        try:
            user32.EmptyClipboard()
            data = text.encode("utf-16-le") + b"\x00\x00"
            handle = kernel32.GlobalAlloc(0x0002, len(data))  # GMEM_MOVEABLE
            if not handle:
                return 0
            ptr = kernel32.GlobalLock(handle)
            if not ptr:
                kernel32.GlobalFree(handle)
                return 0
            ctypes.memmove(ptr, data, len(data))
            kernel32.GlobalUnlock(handle)
            if not user32.SetClipboardData(13, handle):
                kernel32.GlobalFree(handle)  # 成功時所有權歸系統，不可釋放
                return 0
            return 1
        finally:
            user32.CloseClipboard()

    def beep(self, freq=700, dur=150):  # 清單33C：原版 MessageNotify 型別0 Beep(700,150)
        freq, dur = _safe_int(freq, 0), _safe_int(dur, -1)
        self._record("beep", freq, dur)
        # 清單8：Beep 頻率須 37~32767Hz、時長不可負（Win32 Beep
        # 規格），原負值/0 也回 1 假裝成功；無效回 0（推定）。
        if not (37 <= freq <= 32767) or dur < 0:
            return 0
        if self.is_windows:
            return 1 if self._kernel32.Beep(freq, dur) else 0
        return 1

    def run_app(self, path):
        """執行程式/開啟檔案，回傳 pid（失敗 0）。"""
        path = "" if path is None else str(path)
        self._record("run_app", path)
        if not self.is_windows or not path.strip():
            return 0
        try:
            # 含參數時以 shell 方式啟動；單純路徑直接 Popen
            if os.path.exists(path):
                proc = subprocess.Popen([path])
            else:
                proc = subprocess.Popen(path, shell=True)
            return proc.pid
        except Exception:
            return 0

    # ---------- 程序 / 記憶體 ----------
    def _pid_of(self, hwnd_or_pid):
        """Memory 插件參數在原版範例傳的是窗口句柄；此處自動換算：
        若是有效窗口則取其 pid，否則視為 pid 本身。"""
        val = _safe_int(hwnd_or_pid, 0)
        if self.is_windows and val and self._user32.IsWindow(val):
            pid = wintypes.DWORD()
            self._user32.GetWindowThreadProcessId(val, ctypes.byref(pid))
            return pid.value
        return val

    def window_process_id(self, hwnd):
        """窗口句柄 -> 進程 PID（Sys.GetProcessID 推定簽名用）。

        Windows：IsWindow 驗證後 GetWindowThreadProcessId；句柄無效回 0
        （不把數字本身當 PID）。Mock：假窗口登記的 pid，未登記回 0。
        """
        hwnd = _safe_int(hwnd, 0)
        self._record("window_process_id", hwnd)
        if hwnd <= 0:
            return 0
        if self.is_windows:
            if not self._user32.IsWindow(hwnd):
                return 0
            pid = wintypes.DWORD()
            self._user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            return int(pid.value)
        info = self._fake(hwnd)
        return _safe_int(info.get('pid', 0), 0) if info else 0

    def find_process_pid(self, name):
        """依程序名找 PID，找不到回 0（證據：Web.ini「獲取進程PID
        (進程名)[進程PID]」）。Windows 用 Toolhelp32 快照比對 exe 名。"""
        name = str(name or "")
        self._record("find_process_pid", name)
        if not self.is_windows or not name:
            return 0
        kernel32 = self._kernel32

        class PROCESSENTRY32W(ctypes.Structure):
            _fields_ = [("dwSize", wintypes.DWORD),
                        ("cntUsage", wintypes.DWORD),
                        ("th32ProcessID", wintypes.DWORD),
                        ("th32DefaultHeapID", ctypes.POINTER(ctypes.c_ulong)),
                        ("th32ModuleID", wintypes.DWORD),
                        ("cntThreads", wintypes.DWORD),
                        ("th32ParentProcessID", wintypes.DWORD),
                        ("pcPriClassBase", ctypes.c_long),
                        ("dwFlags", wintypes.DWORD),
                        ("szExeFile", ctypes.c_wchar * 260)]

        snap = kernel32.CreateToolhelp32Snapshot(0x00000002, 0)  # TH32CS_SNAPPROCESS
        # INVALID_HANDLE_VALUE = (HANDLE)-1；restype=HANDLE 時值為全 1 指標
        if not snap or snap == ctypes.c_void_p(-1).value:
            return 0
        try:
            entry = PROCESSENTRY32W()
            entry.dwSize = ctypes.sizeof(entry)
            ok = kernel32.Process32FirstW(snap, ctypes.byref(entry))
            while ok:
                if entry.szExeFile.lower() == name.lower():
                    return int(entry.th32ProcessID)
                ok = kernel32.Process32NextW(snap, ctypes.byref(entry))
            return 0
        finally:
            kernel32.CloseHandle(snap)

    def process_exe_path(self, pid):
        if not self.is_windows:
            return ""
        kernel32 = self._kernel32
        handle = kernel32.OpenProcess(0x1000, False, _safe_int(pid, 0))  # QUERY_LIMITED
        if not handle:
            return ""
        try:
            buf = ctypes.create_unicode_buffer(1024)
            size = wintypes.DWORD(1024)
            if kernel32.QueryFullProcessImageNameW(handle, 0, buf, ctypes.byref(size)):
                return buf.value
            return ""
        finally:
            kernel32.CloseHandle(handle)

    def process_alive(self, pid):
        pid = self._pid_of(pid)
        if not self.is_windows:
            return False
        handle = self._kernel32.OpenProcess(0x1000, False, pid)
        if not handle:
            return False
        try:
            code = wintypes.DWORD()
            self._kernel32.GetExitCodeProcess(handle, ctypes.byref(code))
            return code.value == 259  # STILL_ACTIVE
        finally:
            self._kernel32.CloseHandle(handle)

    def process_terminate(self, pid):
        pid = self._pid_of(pid)
        self._record("process_terminate", pid)
        if not self.is_windows:
            return 0
        handle = self._kernel32.OpenProcess(0x0001, False, pid)  # TERMINATE
        if not handle:
            return 0
        try:
            return 1 if self._kernel32.TerminateProcess(handle, 0) else 0
        finally:
            self._kernel32.CloseHandle(handle)

    def process_read(self, pid, addr, size):
        """讀取程序記憶體，回傳 bytes；失敗回傳空 bytes。"""
        pid = self._pid_of(pid)
        addr, size = _safe_int(addr, -1), _safe_int(size, 0)
        self._record("process_read", pid, addr, size)
        if not self.is_windows or size <= 0 or size > 16 * 1024 * 1024 or addr < 0:
            return b""  # 清單15C：超大 size 原巨量配置
        kernel32 = self._kernel32
        # PROCESS_VM_READ | PROCESS_QUERY_INFORMATION
        handle = kernel32.OpenProcess(0x0010 | 0x0400, False, pid)
        if not handle:
            return b""
        try:
            buf = ctypes.create_string_buffer(size)
            read = ctypes.c_size_t()
            ok = kernel32.ReadProcessMemory(
                handle, ctypes.c_void_p(addr), buf, size, ctypes.byref(read))
            if not ok:
                return b""
            return buf.raw[:read.value]
        finally:
            kernel32.CloseHandle(handle)

    def read_memory(self, addr, size):
        """內建 ReadMemory（syntax.xml 關鍵字、STRING 61933 簽名
        ReadMemory(記憶體位址,類型,輸出值)，範例 Call ReadMemory(&h400000,2,val)）：
        無句柄參數，Windows 讀前景視窗程序（無前景則本程序）記憶體，
        以 ReadProcessMemory 實作；Mock 讀 fake_memory，未設定回空 bytes。"""
        addr, size = _safe_int(addr, -1), _safe_int(size, 0)
        self._record("read_memory", addr, size)
        if size <= 0 or size > 16 * 1024 * 1024 or addr < 0:
            return b""
        if not self.is_windows:
            data = self.fake_memory.get(addr, b"")
            if isinstance(data, int):
                try:
                    data = data.to_bytes(size, "little", signed=False)
                except OverflowError:
                    data = (data & ((1 << (size * 8)) - 1)).to_bytes(
                        size, "little")
            try:
                return bytes(data)[:size]
            except (TypeError, ValueError):
                return b"" 
        pid = 0
        try:
            hwnd = self._user32.GetForegroundWindow()
            if hwnd:
                pid = self._pid_of(hwnd)
        except Exception:
            pid = 0
        if not pid:
            import os as _os
            pid = _os.getpid()
        return self.process_read(pid, addr, size)

    def process_write(self, pid, addr, data):
        """寫入程序記憶體，回傳實際寫入位元組數。"""
        pid = self._pid_of(pid)
        addr = _safe_int(addr, -1)
        if isinstance(data, str):
            data = data.encode("utf-8", "replace")
        try:
            data = bytes(data or b"")
        except (TypeError, ValueError):
            return 0
        self._record("process_write", pid, addr, len(data))
        if not self.is_windows or not data or addr < 0:
            return 0
        kernel32 = self._kernel32
        # PROCESS_VM_WRITE | PROCESS_VM_OPERATION | PROCESS_QUERY_INFORMATION
        handle = kernel32.OpenProcess(0x0020 | 0x0008 | 0x0400, False, pid)
        if not handle:
            return 0
        try:
            buf = ctypes.create_string_buffer(data, len(data))
            written = ctypes.c_size_t()
            ok = kernel32.WriteProcessMemory(
                handle, ctypes.c_void_p(addr), buf, len(data), ctypes.byref(written))
            return written.value if ok else 0
        finally:
            kernel32.CloseHandle(handle)

    def process_suspend(self, pid, suspend=True):
        """暫停/恢復程序（NtSuspendProcess/NtResumeProcess，非公開 API，
        失敗回 0；請謹慎使用，暫停後務必恢復）。"""
        pid = self._pid_of(pid)
        self._record("process_suspend" if suspend else "process_resume", pid)
        if not self.is_windows:
            return 0
        handle = self._kernel32.OpenProcess(0x0800, False, pid)  # SUSPEND_RESUME
        if not handle:
            return 0
        try:
            ntdll = ctypes.windll.ntdll
            fn = ntdll.NtSuspendProcess if suspend else ntdll.NtResumeProcess
            return 1 if fn(handle) == 0 else 0
        except Exception:
            return 0
        finally:
            self._kernel32.CloseHandle(handle)


# 修飾鍵位元（原版 BeginHotkeyMod）：1=Alt、2=Ctrl、4=Shift
# 對應 WinAPI RegisterHotKey 的 MOD_ALT=1、MOD_CONTROL=2、MOD_SHIFT=4，恰好相同。


def _normalize_register_hotkey(vk, mod):
    """RegisterHotKey 參數正規化（清單9）：滑鼠熱鍵碼 32769–32779
    （MENU 209）與非法/越界 vk 回 (0,0) 不送 RegisterHotKey；
    mod 只留 MOD_ALT|CONTROL|SHIFT=1|2|4；字串/浮點寬容轉換，
    bool 不冒充鍵碼。"""
    if isinstance(vk, bool) or isinstance(mod, bool):
        return 0, 0
    try:
        vk = int(float(str(vk).strip())) if isinstance(vk, str) else _safe_int(vk, 0)
        mod = int(float(str(mod).strip())) if isinstance(mod, str) else int(mod or 0)
    except (TypeError, ValueError, OverflowError):
        return 0, 0
    if not 1 <= vk <= 254:
        return 0, 0
    return vk, mod & 7


class HotkeyListener:
    """全域熱鍵監聽：Windows 用 RegisterHotKey + 訊息迴圈執行緒；
    非 Windows 為 no-op（register 仍記錄，方便測試檢查）。

    callback(hotkey_id) 在訊息執行緒被呼叫，UI 端需自行切回主執行緒。
    """

    def __init__(self, callback, on_error=None):
        self.callback = callback
        # 清單15C F10回報：RegisterHotKey 失敗（多支腳本同 F10、
        # 被其他程式佔用，ERROR_HOTKEY_ALREADY_REGISTERED=1409）
        # 原靜默吞掉，使用者只看到「按 F10 沒反應」無從得知。
        # on_error(hotkey_id, vk, mod, error_code) 與
        # registration_errors 供 UI 日誌回報。
        self.on_error = on_error
        self.registration_errors = {}
        self.is_windows = IS_WINDOWS
        self._registered = {}   # id -> (vk, mod)
        self._thread = None
        self._thread_id = None
        self._running = False
        self._ready = threading.Event()

    def register(self, hotkey_id, vk, mod=0):
        # 清單9：非法 id/vk 不崩潰、不殘留舊註冊（同 id 覆寫/移除）
        # 清單15C：bool/float/inf id 原冒充 id=1/截斷/Overflow 崩潰
        if isinstance(hotkey_id, bool) or (
                isinstance(hotkey_id, float)
                and not hotkey_id.is_integer()):
            return
        try:
            hotkey_id = int(hotkey_id)
        except (TypeError, ValueError, OverflowError):
            return
        vk, mod = _normalize_register_hotkey(vk, mod)
        if not vk:
            self._registered.pop(hotkey_id, None)
            self.registration_errors.pop(hotkey_id, None)
        else:
            # 同一 listener 內同 (vk,mod) 兩個 id：RegisterHotKey
            # 第二個必然失敗，先記錄衝突供 UI 回報（保留先註冊者）
            for _hid, _spec in list(self._registered.items()):
                if _hid != hotkey_id and _spec == (vk, mod):
                    self.registration_errors[hotkey_id] = (vk, mod, 1409)
                    self._report_error(hotkey_id, vk, mod, 1409)
                    return
            self._registered[hotkey_id] = (vk, mod)
            self.registration_errors.pop(hotkey_id, None)
        if self.is_windows and self._running and self._thread_id:
            # 訊息執行緒中註冊才有效；以自訂訊息請該執行緒代為註冊
            ctypes.windll.user32.PostThreadMessageW(
                self._thread_id, 0x8001, int(hotkey_id), 0)  # WM_APP+1

    def _report_error(self, hotkey_id, vk, mod, error_code):
        if self.on_error is not None:
            try:
                self.on_error(hotkey_id, vk, mod, error_code)
            except Exception:
                pass

    def unregister_all(self):
        self._registered.clear()
        self.registration_errors.clear()
        if self.is_windows and self._running and self._thread_id:
            ctypes.windll.user32.PostThreadMessageW(
                self._thread_id, 0x8002, 0, 0)  # WM_APP+2

    def start(self):
        if self._running:
            return
        self._running = True
        if not self.is_windows:
            return
        _declare_signatures()
        self._ready.clear()
        self._thread = threading.Thread(target=self._loop, daemon=True,
                                        name="qm-hotkey")
        self._thread.start()
        # 等訊息執行緒登記 thread id，否則緊接著的 stop() 送不到 WM_QUIT
        self._ready.wait(2.0)

    def stop(self):
        self._running = False
        if self.is_windows and self._thread_id:
            ctypes.windll.user32.PostThreadMessageW(
                self._thread_id, 0x0012, 0, 0)  # WM_QUIT
        thread = self._thread
        if thread is not None and thread.is_alive() \
                and thread is not threading.current_thread():
            thread.join(1.0)
        self._thread = None

    def _loop(self):
        user32 = ctypes.windll.user32
        kernel32 = ctypes.windll.kernel32
        self._thread_id = kernel32.GetCurrentThreadId()
        self._ready.set()
        active = set()

        def _sync():
            for hid in list(active):
                user32.UnregisterHotKey(None, hid)
            active.clear()
            for hid, (vk, mod) in list(self._registered.items()):
                if not vk:
                    continue
                if user32.RegisterHotKey(None, hid, mod, vk):
                    active.add(hid)
                    self.registration_errors.pop(hid, None)
                else:
                    # F10回報：失敗原因記錄＋回呼，不再靜默沒反應
                    try:
                        err = ctypes.windll.kernel32.GetLastError()
                    except Exception:
                        err = 0
                    self.registration_errors[hid] = (vk, mod, err)
                    self._report_error(hid, vk, mod, err)
        _sync()
        msg = wintypes.MSG()
        while self._running:
            ret = user32.GetMessageW(ctypes.byref(msg), None, 0, 0)
            if ret <= 0:
                break
            if msg.message == 0x0312:  # WM_HOTKEY
                try:
                    self.callback(int(msg.wParam))
                except Exception:
                    pass
            elif msg.message in (0x8001, 0x8002):
                _sync()
        for hid in active:
            user32.UnregisterHotKey(None, hid)
        self._thread_id = None


class InputRecorder:
    """低階輸入錄製：Windows WH_KEYBOARD_LL / WH_MOUSE_LL hook；
    非 Windows 為 no-op。on_event(dict) 在 hook 執行緒被呼叫。

    事件格式：
      {'type':'key_down'|'key_up', 'vk':鍵碼, 'time':秒(float)}
      {'type':'mouse_move', 'x':, 'y':, 'time':}
      {'type':'mouse_down'|'mouse_up', 'button':'left'|'right'|'middle'|'x1'|'x2', 'x':,'y':,'time':}
      {'type':'wheel'|'hwheel', 'amount':格數(可負), 'x':,'y':,'time':秒}
    Step14F：hook time 為毫秒 tick，舊版原樣送出而 RecorderWindow
    以秒計算，Delay 放大 1000 倍/雙擊永不成立；現統一轉秒。
    """

    def __init__(self, on_event):
        self.on_event = on_event
        self.is_windows = IS_WINDOWS
        self._thread = None
        self._thread_id = None
        self._running = False
        self._hooks = []
        self._ready = threading.Event()
        self.error = None  # hook 安裝失敗原因

    def start(self):
        if self._running:
            return
        self._running = True
        self.error = None
        if not self.is_windows:
            return
        _declare_signatures()
        self._ready.clear()
        self._thread = threading.Thread(target=self._loop, daemon=True,
                                        name="qm-recorder")
        self._thread.start()
        self._ready.wait(2.0)

    def stop(self):
        self._running = False
        if self.is_windows and self._thread_id:
            ctypes.windll.user32.PostThreadMessageW(
                self._thread_id, 0x0012, 0, 0)  # WM_QUIT
        thread = self._thread
        if thread is not None and thread.is_alive() and thread is not threading.current_thread():
            thread.join(1.0)  # hook 卸除後才回傳，防殘留錄製
        self._thread = None

    def _emit(self, event):
        if self.on_event is None:
            return
        try:
            self.on_event(event)
        except Exception:
            pass

    def _loop(self):
        user32 = ctypes.windll.user32
        kernel32 = ctypes.windll.kernel32
        self._thread_id = kernel32.GetCurrentThreadId()
        HOOKPROC = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, ctypes.c_int,
                                      wintypes.WPARAM, wintypes.LPARAM)

        class KBDLLHOOKSTRUCT(ctypes.Structure):
            _fields_ = [("vkCode", wintypes.DWORD), ("scanCode", wintypes.DWORD),
                        ("flags", wintypes.DWORD), ("time", wintypes.DWORD),
                        ("dwExtraInfo", ctypes.c_void_p)]

        class MSLLHOOKSTRUCT(ctypes.Structure):
            _fields_ = [("pt", wintypes.POINT), ("mouseData", wintypes.DWORD),
                        ("flags", wintypes.DWORD), ("time", wintypes.DWORD),
                        ("dwExtraInfo", ctypes.c_void_p)]

        def kb_proc(code, wparam, lparam):
            if code >= 0:
                info = ctypes.cast(lparam, ctypes.POINTER(KBDLLHOOKSTRUCT)).contents
                injected = bool(info.flags & 0x10)  # LLKHF_INJECTED：腳本模擬的按鍵不錄
                if not injected:
                    if wparam in (0x0100, 0x0104):      # WM_KEYDOWN / SYSKEYDOWN
                        self._emit({"type": "key_down", "vk": int(info.vkCode),
                                    "time": int(info.time) / 1000.0})
                    elif wparam in (0x0101, 0x0105):    # WM_KEYUP / SYSKEYUP
                        self._emit({"type": "key_up", "vk": int(info.vkCode),
                                    "time": int(info.time) / 1000.0})
            return user32.CallNextHookEx(None, code, wparam, lparam)

        def mouse_proc(code, wparam, lparam):
            if code >= 0:
                info = ctypes.cast(lparam, ctypes.POINTER(MSLLHOOKSTRUCT)).contents
                injected = bool(info.flags & 0x01)  # LLMHF_INJECTED
                if not injected:
                    x, y, t = int(info.pt.x), int(info.pt.y), int(info.time) / 1000.0
                    mapping = {0x0201: ("mouse_down", "left"),
                               0x0202: ("mouse_up", "left"),
                               0x0204: ("mouse_down", "right"),
                               0x0205: ("mouse_up", "right"),
                               0x0207: ("mouse_down", "middle"),
                               0x0208: ("mouse_up", "middle")}
                    if wparam == 0x0200:  # WM_MOUSEMOVE
                        self._emit({"type": "mouse_move", "x": x, "y": y, "time": t})
                    elif wparam in mapping:
                        kind, button = mapping[wparam]
                        self._emit({"type": kind, "button": button,
                                    "x": x, "y": y, "time": t})
                    elif wparam in (0x020A, 0x020E):  # WM_MOUSEWHEEL/HWHEEL
                        delta = ctypes.c_short(info.mouseData >> 16).value
                        # 高解析滾輪 delta 非 120 倍數：四捨五入且非零
                        # 至少 1 格（舊 delta//120 使 +60 變 0）
                        amount = int(round(delta / 120.0))
                        if delta and not amount:
                            amount = 1 if delta > 0 else -1
                        self._emit({"type": "wheel" if wparam == 0x020A else "hwheel",
                                    "amount": amount, "x": x, "y": y, "time": t})
                    elif wparam in (0x020B, 0x020C):  # WM_XBUTTONDOWN/UP
                        xbtn = (info.mouseData >> 16) & 0xFFFF
                        self._emit({"type": "mouse_down" if wparam == 0x020B else "mouse_up",
                                    "button": "x1" if xbtn == 1 else "x2",
                                    "x": x, "y": y, "time": t})
            return user32.CallNextHookEx(None, code, wparam, lparam)

        # 保持 callback 參考，避免被 GC 回收
        self._kb_cb = HOOKPROC(kb_proc)
        self._mouse_cb = HOOKPROC(mouse_proc)
        hmod = kernel32.GetModuleHandleW(None)
        kb_hook = user32.SetWindowsHookExW(13, self._kb_cb, hmod, 0)     # WH_KEYBOARD_LL
        mouse_hook = user32.SetWindowsHookExW(14, self._mouse_cb, hmod, 0)  # WH_MOUSE_LL
        self._hooks = [h for h in (kb_hook, mouse_hook) if h]
        if len(self._hooks) < 2:
            self.error = 'SetWindowsHookEx 失敗（鍵盤=%s 滑鼠=%s）' % (bool(kb_hook), bool(mouse_hook))
        self._ready.set()  # hook 裝好才通知 start 回傳
        msg = wintypes.MSG()
        while self._running:
            ret = user32.GetMessageW(ctypes.byref(msg), None, 0, 0)
            if ret <= 0:
                break
        for hook in self._hooks:
            user32.UnhookWindowsHookEx(hook)
        self._hooks = []
        self._thread_id = None
