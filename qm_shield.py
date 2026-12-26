# -*- coding: utf-8 -*-
"""按鍵精靈9 Step13 — 神盾（用戶態降級實作，純 Python）。

原版證據（evidence/decompile/main_dialogs.txt）：
- MENU 264 神盾六型 id 32870-32875：青銅級A型神盾（穩定性好）/
  青銅級B型神盾/白銀級A型神盾/白銀級B型神盾/黃金級A型神盾/
  黃金級B型神盾（功能強大）。六型實際差異無證據，不編造：
  本復刻版六型共用同一套用戶態保護，僅選單標註照原文。
- STRING 32819/32982 工具提示「啟動按鍵精靈保護系統，讓按鍵精靈
  不受其他程式攻擊」；32762 已啟動；61935 啟動成功；
  61980「#0002：神盾啟動錯誤，錯誤代碼=%d」；
  62351「您上次使用的神盾是：%s」；62137 試用/會員到期引擎停止
  （線上授權，本復刻版不連網、不假裝會員狀態）。
- DIALOG 203「按鍵精靈 - 神盾」400x218：請輸入註冊碼/註冊綁定/
  解除綁定（會員線上綁定，降級明說，不假裝綁定成功）。

靜態查證（主 exe 匯入/字串）：CreateServiceA/StartServiceA/
OpenServiceA/DeleteService/DeviceIoControl；\\hknm_tmp.sys、
qmacro\\shield\\、sm20k、\\\\.\\hkSymbolicLink、
DeviceIoControl(JDY_HOTKEY_CLEAN)、\\drivers\\mouclass.sys、
kbdclass.sys、\\\\.\\PhysicalDrive0。結論：原版神盾與硬件模擬
共用內核驅動（執行期釋放 hknm_tmp.sys 建服務），保護代碼在
驅動內、無原始碼可提取，純 Python 無法複刻內核級保護，也無法
對抗內核反外掛。本模組為誠實降級：視窗標題隨機化（隱藏特徵
字串）、程序看門狗子程序（主程序被外部終止時自動重啟並恢復
運行中腳本清單）、引擎執行緒異常自動重啟（次數上限+退避）。
"""
import json
import os
import random
import string
import subprocess
import sys
import threading
import time

# MENU 264（id, 原文標籤）——順序/文字照反編譯原文
SHIELD_TYPES = (
    (32870, "青銅級A型神盾（穩定性好）"),
    (32871, "青銅級B型神盾"),
    (32872, "白銀級A型神盾"),
    (32873, "白銀級B型神盾"),
    (32874, "黃金級A型神盾"),
    (32875, "黃金級B型神盾（功能強大）"),
)
SHIELD_LABELS = tuple(label for _id, label in SHIELD_TYPES)

TIP_TEXT = "啟動按鍵精靈保護系統，讓按鍵精靈不受其他程式攻擊"  # 32819/32982
ALREADY_TEXT = "您已經啟動了“神盾”保護系統\n神盾已啟動"        # STRING 32762
# STRING 61935 去除 <b>/<hr>/<ct> 標記後的原文
SUCCESS_TEXT = ("您知道嗎\n“神盾”保護系統已經啟動成功，"
                "它將保護您的按鍵精靈不受其他惡意程式的攻擊")
ERROR_TEXT = "#0002：神盾啟動錯誤，錯誤代碼=%d\n點擊[確定]後上網查看解決辦法！"  # 61980
LAST_TEXT = "您上次使用的神盾是：%s"                            # STRING 62351
HONEST_NOTE = ("【復刻版降級說明】原版神盾為會員服務＋內核驅動"
               "（hknm_tmp.sys），純 Python 無法複刻內核保護、"
               "也無法對抗內核反外掛（內核反外掛仍可關閉本程式）。"
               "本版為用戶態保護，六型層級為復刻版自訂推定、非原版"
               "證據（原版僅標註穩定性好/功能強大）：青銅＝標題/類名"
               "隨機化；白銀＝＋程序 DACL 拒絕終止/寫入記憶體"
               "（管理員與內核仍可終止）；黃金＝＋看門狗互守自動"
               "重啟恢復腳本＋隨機檔名副本執行。各型皆含引擎異常"
               "自動重啟與偵錯器偵測提示。")

# 六型層級：復刻版自訂推定（無原版證據，不冒充原版差異）
SHIELD_TIERS = {
    "青銅級A型神盾（穩定性好）": 1, "青銅級B型神盾": 1,
    "白銀級A型神盾": 2, "白銀級B型神盾": 2,
    "黃金級A型神盾": 3, "黃金級B型神盾（功能強大）": 3,
}
TIER_FEATURES = {
    1: ("title", "engine_guard", "debugger_check"),
    2: ("title", "engine_guard", "debugger_check", "dacl"),
    3: ("title", "engine_guard", "debugger_check", "dacl",
        "watchdog", "random_copy"),
}


def tier_of(label):
    if not isinstance(label, str):
        return 0  # 清單15C：unhashable label 原 TypeError
    return SHIELD_TIERS.get(label, 0)


def tier_features(label):
    return TIER_FEATURES.get(tier_of(label), ())


# ------------------------------------------------- 程序 DACL 保護（ctypes）
PROCESS_TERMINATE = 0x0001
PROCESS_VM_WRITE = 0x0020
DACL_DENY_MASK = PROCESS_TERMINATE | PROCESS_VM_WRITE
SE_KERNEL_OBJECT = 6
DACL_SECURITY_INFORMATION = 0x00000004
ACL_REVISION = 2


def dacl_plan():
    """DACL 計畫（純函式，Mock 測試驗參數）：對 Everyone(S-1-1-0)
    拒絕 PROCESS_TERMINATE|PROCESS_VM_WRITE。管理員可取得所有權
    後改 DACL、內核不受 DACL 限制，仍可終止——明說不誇大。"""
    return {"trustee_sid": "S-1-1-0", "deny_mask": DACL_DENY_MASK,
            "rights": ("PROCESS_TERMINATE", "PROCESS_VM_WRITE"),
            "object_type": SE_KERNEL_OBJECT,
            "security_information": DACL_SECURITY_INFORMATION,
            "acl_revision": ACL_REVISION}


def _win_libs(win):
    if win is not None:
        return win.advapi32, win.kernel32
    import ctypes
    return ctypes.windll.advapi32, ctypes.windll.kernel32


def apply_process_dacl(win=None):
    """對本程序設 DACL 拒絕終止/寫入記憶體。回 (ok, 說明)。

    win 可注入假 advapi32/kernel32 供 Mock 測試；非 Windows 回
    (False, 原因) 不假裝成功。"""
    if win is None and not sys.platform.startswith("win"):
        return False, "非 Windows 平台，無程序 DACL（未套用）"
    import ctypes
    plan = dacl_plan()
    try:
        advapi32, kernel32 = _win_libs(win)
        psid = ctypes.c_void_p()
        if not advapi32.ConvertStringSidToSidW(
                plan["trustee_sid"], ctypes.byref(psid)):
            return False, "ConvertStringSidToSidW 失敗"
        sid_len = advapi32.GetLengthSid(psid)
        acl_size = 8 + 8 + sid_len   # ACL 頭 + ACE 頭 + SID
        acl = ctypes.create_string_buffer(acl_size)
        if not advapi32.InitializeAcl(acl, acl_size, ACL_REVISION):
            return False, "InitializeAcl 失敗"
        if not advapi32.AddAccessDeniedAceEx(
                acl, ACL_REVISION, 0, plan["deny_mask"], psid):
            return False, "AddAccessDeniedAceEx 失敗"
        handle = kernel32.GetCurrentProcess()
        err = advapi32.SetSecurityInfo(
            handle, SE_KERNEL_OBJECT, DACL_SECURITY_INFORMATION,
            None, None, acl, None)
        if err:
            return False, "SetSecurityInfo 錯誤碼 %s" % err
        return True, ("已套用 DACL：拒絕 PROCESS_TERMINATE|"
                      "PROCESS_VM_WRITE（管理員/內核仍可終止）")
    except Exception as exc:
        return False, "DACL 套用失敗：%s" % exc


def remove_process_dacl(win=None):
    """移除 DACL 保護（設 NULL DACL＝回復預設允許，非原 DACL 精確還原）。"""
    if win is None and not sys.platform.startswith("win"):
        return False, "非 Windows 平台（未套用）"
    try:
        advapi32, kernel32 = _win_libs(win)
        err = advapi32.SetSecurityInfo(
            kernel32.GetCurrentProcess(), SE_KERNEL_OBJECT,
            DACL_SECURITY_INFORMATION, None, None, None, None)
        return (not err), ("已移除 DACL 保護" if not err
                           else "SetSecurityInfo 錯誤碼 %s" % err)
    except Exception as exc:
        return False, "DACL 移除失敗：%s" % exc


def check_debugger(win=None):
    """IsDebuggerPresent 反偵錯偵測。回 True/False；無法偵測回 None。

    僅提示、不阻擋執行（用戶態偵測可被繞過，明說）。Linux 以
    /proc/self/status TracerPid 判斷。"""
    if win is not None or sys.platform.startswith("win"):
        try:
            _adv, kernel32 = _win_libs(win)
            return bool(kernel32.IsDebuggerPresent())
        except Exception:
            return None
    try:
        with open("/proc/self/status", encoding="utf-8") as fh:
            for line in fh:
                if line.startswith("TracerPid:"):
                    return int(line.split()[1]) != 0
    except Exception:
        pass
    return None


DEBUGGER_WARNING = ("【提示】偵測到偵錯器（IsDebuggerPresent）："
                    "原版神盾可能拒絕運行；本復刻版僅提示、不阻擋。")


def random_class_name(rng=None):
    """隨機視窗類名（無特徵字串）。Tk 視窗類名建立後不可改，
    實際套用以 tk appname＋標題隨機化為主（見控制器說明）。"""
    rng = rng or random.SystemRandom()
    return "".join(rng.choice(string.ascii_letters)
                   for _ in range(rng.randint(6, 12)))


def make_random_copy(src, dest_dir=None, rng=None):
    """隨機檔名副本（避程序名黑名單）：複製 src 到同目錄（.py 需
    同目錄才找得到兄弟模組）或 dest_dir，隨機主檔名、保留副檔名。
    回副本路徑。"""
    import shutil
    rng = rng or random.SystemRandom()
    src = os.path.abspath(src)
    dest_dir = dest_dir or os.path.dirname(src)
    ext = os.path.splitext(src)[1]
    for _ in range(20):
        name = "".join(rng.choice(string.ascii_lowercase + string.digits)
                       for _ in range(rng.randint(6, 10))) + ext
        dest = os.path.join(dest_dir, name)
        if not os.path.exists(dest):
            shutil.copy2(src, dest)
            return dest
    raise OSError("隨機檔名副本建立失敗（檔名衝突）")


def watchdog_needs_respawn(active, proc_alive, respawns, max_respawns=20):
    """主程序監看看門狗（互守）決策純函式。"""
    try:
        respawns = int(respawns)
        max_respawns = int(max_respawns)
    except (TypeError, ValueError, OverflowError):
        return False
    return bool(active and not proc_alive
                and 0 <= respawns < max_respawns)


# 標題特徵字串（隨機標題不得包含）
FEATURE_WORDS = ("按鍵精靈", "神盾", "QMacro", "qmacro", "anjian",
                 "按鍵", "精靈", "shield", "Shield", "SHIELD")
_TITLE_WORDS = ("文件", "筆記", "工作", "資料", "清單", "紀錄",
                "備忘", "專案", "報表", "目錄", "視窗", "桌面")


def random_title(rng=None):
    """隨機視窗標題：不含任何特徵字串，每次呼叫（幾乎）不同。"""
    rng = rng or random.SystemRandom()
    word = rng.choice(_TITLE_WORDS)
    suffix = "".join(rng.choice(string.ascii_letters + string.digits)
                     for _ in range(rng.randint(4, 8)))
    title = "%s - %s" % (word, suffix)
    assert not any(w in title for w in FEATURE_WORDS)
    return title


def sanitize_title(title):
    """把既有標題中的特徵字串換成隨機標題；無特徵字串則原樣回傳。"""
    if not isinstance(title, str):
        return random_title() if title else ""
    if any(w in title for w in FEATURE_WORDS):
        return random_title()
    return title


def set_process_title(title):
    """盡力設定程序/主控台標題（隱藏特徵字串），失敗靜默回 False。"""
    try:
        if sys.platform.startswith("win"):
            import ctypes
            return bool(ctypes.windll.kernel32.SetConsoleTitleW(title))
        # Linux：prctl(PR_SET_NAME=15) 僅影響 comm（15 字元截斷）
        import ctypes
        libc = ctypes.CDLL(None, use_errno=True)
        return libc.prctl(15, title.encode("utf-8", "ignore")[:15],
                          0, 0, 0) == 0
    except Exception:
        return False


# ------------------------------------------------------------------ 狀態檔
def default_state_path(base_dir=None):
    base = base_dir or os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, "shield_state.json")


def load_state(path):
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def save_state(path, state):
    """原子寫入狀態檔（tmp+replace），看門狗與主程序共用。"""
    parent = os.path.dirname(os.path.abspath(path))
    if parent:
        os.makedirs(parent, exist_ok=True)
    if not isinstance(state, dict):
        raise ValueError("神盾狀態須為 dict")
    tmp = "%s.tmp%d" % (path, os.getpid())
    try:
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(state, fh, ensure_ascii=False)
        os.replace(tmp, path)
    except Exception:
        # 清單15C：序列化失敗原留下 .tmp 殘檔
        try:
            if os.path.exists(tmp):
                os.remove(tmp)
        except OSError:
            pass
        raise
    return state


def update_state(path, **kw):
    state = load_state(path)
    state.update(kw)
    return save_state(path, state)


# ------------------------------------------------------------------ 看門狗
def pid_alive(pid):
    if not pid or isinstance(pid, bool):
        return False
    try:
        pid = int(pid)
    except (TypeError, ValueError, OverflowError):
        return False
    if pid > 4194304:  # Linux pid_max 上限量級，超大值原 os.kill Overflow
        return False
    # 清單8：pid<=0 原 os.kill(-1,0) 查的是程序群組而回 True，
    # 看門狗會誤判主程序存活不重啟；負值/0 一律不存在。
    if pid <= 0:
        return False
    if pid == os.getpid():
        return True
    if sys.platform.startswith("win"):
        try:
            import ctypes
            handle = ctypes.windll.kernel32.OpenProcess(0x1000, False, pid)
            if not handle:
                return False
            code = ctypes.c_ulong(0)
            ok = ctypes.windll.kernel32.GetExitCodeProcess(
                handle, ctypes.byref(code))
            ctypes.windll.kernel32.CloseHandle(handle)
            return bool(ok) and code.value == 259  # STILL_ACTIVE
        except Exception:
            return False
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return False


def should_restart(state, parent_alive, now=None, max_restarts=3,
                   window=600):
    """看門狗決策（純函式，可 Mock 測試）。

    回 (是否重啟, 原因)。正常關閉（clean_exit）/未啟動/主程序存活
    不重啟；視窗內重啟達上限不重啟（防無限重生迴圈）。"""
    if not state or not state.get("active"):
        return False, "inactive"
    if not state.get("watchdog", True):
        return False, "no_watchdog_tier"
    if state.get("clean_exit"):
        return False, "clean_exit"
    if parent_alive:
        return False, "parent_alive"
    try:
        now = float(time.time() if now is None else now)
        window = float(window)
        max_restarts = int(max_restarts)
    except (TypeError, ValueError, OverflowError):
        return False, "bad_params"
    if window <= 0 or max_restarts <= 0:
        return False, "restart_limit"
    stamps = []
    _raw = state.get("restart_stamps", [])
    if isinstance(_raw, (list, tuple)):
        for t in _raw:
            try:
                t = float(t)
            except (TypeError, ValueError, OverflowError):
                continue  # 損壞狀態檔時間戳不使看門狗崩潰
            # 清單15C：未來時間戳（時鐘回撥/損壞檔）原永久計入
            # 上限使看門狗永不重啟；只計過去 window 內
            if 0 <= now - t < window:
                stamps.append(t)
    if len(stamps) >= max_restarts:
        return False, "restart_limit"
    return True, "parent_dead"


class Watchdog(object):
    """看門狗：監看主程序 pid，異常消失時以 relaunch_cmd 重啟主程序。

    spawn/alive/sleep 皆可注入，方便 Mock 測試不真起程序。"""

    def __init__(self, state_path, parent_pid, relaunch_cmd,
                 spawn=None, alive=None, poll_seconds=1.0,
                 max_restarts=3, window=600):
        self.state_path = state_path
        self.parent_pid = parent_pid
        if isinstance(relaunch_cmd, (str, bytes)) or not relaunch_cmd:
            raise ValueError("看門狗重啟命令不合法")
        self.relaunch_cmd = [str(c) for c in relaunch_cmd]
        self._spawn = spawn or self._default_spawn
        self._alive = alive or pid_alive
        try:
            poll_seconds = float(poll_seconds)
        except (TypeError, ValueError, OverflowError):
            poll_seconds = 1.0
        # 負值/0 原忙碌迴圈狂讀狀態檔；下限 0.1 秒（推定）
        self.poll_seconds = max(0.1, poll_seconds) \
            if poll_seconds == poll_seconds else 1.0
        try:
            self.max_restarts = max(0, int(max_restarts))
        except (TypeError, ValueError, OverflowError):
            self.max_restarts = 3
        try:
            self.window = float(window)
        except (TypeError, ValueError, OverflowError):
            self.window = 600
        self.restarts = 0

    def _default_spawn(self, cmd, env):
        kwargs = {"env": env, "close_fds": True}
        if sys.platform.startswith("win"):
            kwargs["creationflags"] = getattr(
                subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
        else:
            kwargs["start_new_session"] = True
        return subprocess.Popen(cmd, **kwargs)

    def poll_once(self, now=None):
        """檢查一次；需要重啟時執行重啟並回 True。"""
        state = load_state(self.state_path)
        # 主程序可能已被重啟換 pid：狀態檔 pid 與監看 pid 不同且存活
        # 時，改監看新 pid（看門狗交接，避免重複重啟）。
        state_pid = state.get("pid")
        if state_pid and state_pid != self.parent_pid \
                and self._alive(state_pid):
            self.parent_pid = state_pid
        ok, _reason = should_restart(
            state, self._alive(self.parent_pid), now=now,
            max_restarts=self.max_restarts, window=self.window)
        if not ok:
            return False
        now = time.time() if now is None else now
        stamps = []
        _raw = state.get("restart_stamps", [])
        for t in _raw if isinstance(_raw, (list, tuple)) else []:
            try:
                t = float(t)
            except (TypeError, ValueError, OverflowError):
                continue
            if 0 <= now - t < self.window:
                stamps.append(t)
        stamps.append(now)
        update_state(self.state_path, restart_stamps=stamps,
                     clean_exit=False, restored=False)
        env = dict(os.environ)
        env["QM_SHIELD_RESTORE"] = self.state_path
        try:
            proc = self._spawn(self.relaunch_cmd, env)
        except Exception:
            return False  # 重啟失敗不使看門狗迴圈崩潰，下輪再試
        self.restarts += 1
        new_pid = getattr(proc, "pid", None)
        if new_pid:
            self.parent_pid = new_pid
            update_state(self.state_path, pid=new_pid)
        return True

    def run(self, max_polls=None, sleep=None):
        """監看迴圈：狀態停用/正常關閉/達重啟上限即退出。"""
        sleep = sleep or time.sleep
        polls = 0
        while max_polls is None or polls < max_polls:
            polls += 1
            state = load_state(self.state_path)
            if not state.get("active") or state.get("clean_exit") \
                    or not state.get("watchdog", True):
                return self.restarts
            self.poll_once()
            state = load_state(self.state_path)
            ok, reason = should_restart(
                state, self._alive(self.parent_pid),
                max_restarts=self.max_restarts, window=self.window)
            if reason == "restart_limit" and not self._alive(
                    self.parent_pid):
                return self.restarts
            sleep(self.poll_seconds)
        return self.restarts


def build_relaunch_cmd(script_path=None):
    """重啟主程序的命令列（凍結 exe 直接跑自己）。"""
    if getattr(sys, "frozen", False):
        return [sys.executable]
    script = script_path or os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "按鍵精靈9.py")
    return [sys.executable, os.path.abspath(script)]


def spawn_watchdog(state_path, relaunch_cmd, spawn=None):
    """由主程序起看門狗子程序（本模組 --watchdog 模式）。"""
    cmd = [sys.executable, os.path.abspath(__file__), "--watchdog",
           "--state", state_path, "--parent-pid", str(os.getpid()),
           "--"] + list(relaunch_cmd)
    if spawn is not None:
        return spawn(cmd)
    kwargs = {"close_fds": True}
    if sys.platform.startswith("win"):
        kwargs["creationflags"] = getattr(
            subprocess, "CREATE_NO_WINDOW", 0)
    else:
        kwargs["start_new_session"] = True
    return subprocess.Popen(cmd, **kwargs)


# ---------------------------------------------------------- 引擎異常重啟
class EngineGuard(object):
    """引擎執行緒異常自動重啟：次數上限＋指數退避，成功運行後歸零。

    scheduler(delay, fn) 可注入（主視窗用 root.after，測試用假排程）。"""

    def __init__(self, max_attempts=3, base_delay=1.0, scheduler=None):
        try:
            self.max_attempts = max(0, int(max_attempts))
        except (TypeError, ValueError):
            self.max_attempts = 3
        try:
            self.base_delay = max(0.0, float(base_delay))
        except (TypeError, ValueError, OverflowError):
            self.base_delay = 1.0
        if self.base_delay != self.base_delay \
                or self.base_delay == float("inf"):
            self.base_delay = 1.0  # inf 原排程永不觸發
        self.last_error = ""
        self._scheduler = scheduler or self._timer
        self._attempts = {}
        self._pending = set()

    @staticmethod
    def _timer(delay, fn):
        timer = threading.Timer(delay, fn)
        timer.daemon = True
        timer.start()
        return timer

    def attempts(self, key):
        return self._attempts.get(key, 0)

    def report_success(self, key):
        self._attempts.pop(key, None)
        self._pending.discard(key)

    def report_failure(self, key, restart):
        """引擎異常結束時呼叫；排程重啟回 True，達上限回 False。"""
        if key in self._pending:
            return False
        count = self._attempts.get(key, 0) + 1
        if count > self.max_attempts:
            return False
        self._attempts[key] = count
        self._pending.add(key)
        delay = self.base_delay * (2 ** (count - 1))

        def _run():
            self._pending.discard(key)
            try:
                restart()
            except Exception as exc:  # 重啟失敗記錄，不冒泡炸 GUI 排程
                self.last_error = str(exc)

        try:
            self._scheduler(delay, _run)
        except Exception as exc:
            # 清單15C：排程器失敗原 _pending 卡住、次數被吃、
            # 之後永遠不再重啟且例外冒泡
            self._pending.discard(key)
            self._attempts[key] = count - 1
            if self._attempts[key] <= 0:
                self._attempts.pop(key, None)
            self.last_error = str(exc)
            return False
        return True


# -------------------------------------------------------------- 控制器
class ShieldController(object):
    """綁定一個視窗（主視窗/編輯器）的神盾控制器。

    window 需有 title()/after()/after_cancel()（tk 視窗）；
    get_running() 回運行中腳本路徑清單（寫入狀態檔供恢復）；
    restart_script(path) 引擎異常重啟時呼叫。"""

    def __init__(self, window, state_path=None, get_running=None,
                 restart_script=None, relaunch_cmd=None,
                 spawn_watchdog_fn=None, rotate_seconds=300,
                 guard=None, dacl_apply=None, dacl_remove=None,
                 debugger_check=None, copy_fn=None):
        self.window = window
        self.state_path = state_path or default_state_path()
        self.get_running = get_running or (lambda: [])
        self.restart_script = restart_script
        self.relaunch_cmd = relaunch_cmd or build_relaunch_cmd()
        self._spawn_watchdog = spawn_watchdog_fn or spawn_watchdog
        self.rotate_seconds = rotate_seconds
        self.guard = guard or EngineGuard(
            scheduler=self._after_seconds)
        self.active_type = None
        self._orig_title = None
        self._rotate_job = None
        self._sync_job = None
        self._watchdog_proc = None
        self._watchdog_respawns = 0
        self._dacl_applied = False
        self._random_copy = None
        self._dacl_apply = dacl_apply or apply_process_dacl
        self._dacl_remove = dacl_remove or remove_process_dacl
        self._debugger_check = debugger_check or check_debugger
        self._copy_fn = copy_fn or make_random_copy
        self.last_detail = ""   # 最近啟動細節（DACL/看門狗/副本）

    # -- tk after 包裝（秒→毫秒）；視窗已毀時靜默
    def _after_seconds(self, delay, fn):
        try:
            return self.window.after(int(delay * 1000), fn)
        except Exception:
            return None

    @property
    def active(self):
        return self.active_type is not None

    def last_type(self):
        return load_state(self.state_path).get("last_type")

    def last_text(self):
        last = self.last_type()
        return LAST_TEXT % last if last else ""

    def activate(self, label, spawn_watchdog=True):
        """啟動指定型號（層級自訂推定，見 TIER_FEATURES）。

        回 (ok, 訊息)；訊息照 STRING 61935 原文＋層級/降級說明。"""
        if label not in SHIELD_LABELS:
            return False, ERROR_TEXT % 2
        if self.active and self.active_type == label:
            return True, ALREADY_TEXT
        feats = tier_features(label)
        first = not self.active
        prev_feats = tier_features(self.active_type) if self.active else ()
        details = []
        try:
            if first:
                self._orig_title = self.window.title()
            self._apply_random_title()
            # 白銀以上：程序 DACL（失敗不假裝，記入細節）
            if "dacl" in feats and not self._dacl_applied:
                ok, detail = self._dacl_apply()
                self._dacl_applied = ok
                details.append(detail)
            elif "dacl" not in feats and self._dacl_applied:
                self._dacl_remove()
                self._dacl_applied = False
                details.append("已移除 DACL（降至青銅級）")
            # 黃金：隨機檔名副本供看門狗重啟執行（避程序名黑名單）
            relaunch = self.relaunch_cmd
            if "random_copy" in feats:
                if self._random_copy is None:
                    src = relaunch[-1]
                    self._random_copy = self._copy_fn(src)
                relaunch = relaunch[:-1] + [self._random_copy]
                details.append("隨機檔名副本：%s"
                               % os.path.basename(self._random_copy))
            self.active_type = label
            update_state(self.state_path, active=True, clean_exit=False,
                         pid=os.getpid(), shield_type=label,
                         last_type=label, tier=tier_of(label),
                         watchdog="watchdog" in feats,
                         running_scripts=list(self.get_running()),
                         restored=False)
            if "watchdog" in feats:
                if spawn_watchdog and not self._watchdog_alive():
                    self._watchdog_proc = self._spawn_watchdog(
                        self.state_path, relaunch)
                    details.append("看門狗互守已啟動（主程序被外部"
                                   "終止時自動重啟並恢復腳本）")
            elif "watchdog" in prev_feats:
                details.append("看門狗將自行退出（降至非黃金級）")
                self._watchdog_proc = None
            if first:
                self._schedule_rotate()
                self._schedule_sync()
        except Exception as exc:
            self.active_type = None
            code = getattr(exc, "errno", None) or 2
            return False, (ERROR_TEXT % code) + "\n（%s）" % exc
        if self._debugger_check():
            details.append(DEBUGGER_WARNING)
        self.last_detail = "；".join(details)
        msg = SUCCESS_TEXT + "\n\n" + HONEST_NOTE
        if details:
            msg += "\n\n【本機套用】" + "；".join(details)
        return True, msg

    def _watchdog_alive(self):
        proc = self._watchdog_proc
        if proc is None:
            return False
        poll = getattr(proc, "poll", None)
        return poll is None or poll() is None

    def _guard_watchdog(self):
        """互守：看門狗被殺時主程序重起它（次數上限防迴圈）。"""
        if not self.active or "watchdog" not in tier_features(
                self.active_type):
            return False
        if not watchdog_needs_respawn(True, self._watchdog_alive(),
                                      self._watchdog_respawns):
            return False
        relaunch = self.relaunch_cmd
        if self._random_copy:
            relaunch = relaunch[:-1] + [self._random_copy]
        try:
            self._watchdog_proc = self._spawn_watchdog(
                self.state_path, relaunch)
            self._watchdog_respawns += 1
            return True
        except Exception:
            return False

    def deactivate(self, restore_title=True):
        """停止神盾（復刻版提供；原版選單無此項）。"""
        if not self.active:
            return False  # 未啟動按停止不覆寫狀態檔/標題
        self.active_type = None
        for job in (self._rotate_job, self._sync_job):
            if job is not None:
                try:
                    self.window.after_cancel(job)
                except Exception:
                    pass
        self._rotate_job = self._sync_job = None
        if self._dacl_applied:
            self._dacl_remove()
            self._dacl_applied = False
        self._watchdog_proc = None
        if self._random_copy and os.path.abspath(
                self._random_copy) != os.path.abspath(sys.argv[0]):
            try:
                os.remove(self._random_copy)
            except OSError:
                pass
            self._random_copy = None
        try:
            update_state(self.state_path, active=False, clean_exit=True,
                         watchdog=False, running_scripts=[])
        except Exception:
            pass
        if restore_title and self._orig_title:
            try:
                self.window.title(self._orig_title)
            except Exception:
                pass
            self._orig_title = None
        return True  # 原成功停止回 None，與未啟動 False 無法區分

    def mark_clean_exit(self):
        """主程序正常關閉前呼叫：看門狗見 clean_exit 不重啟。"""
        if self.active:
            try:
                update_state(self.state_path, active=False,
                             clean_exit=True, watchdog=False,
                             running_scripts=[])
            except Exception:
                pass  # 關閉路徑不可因狀態檔寫入失敗崩潰

    def _apply_random_title(self):
        title = random_title()
        try:
            self.window.title(title)
        except Exception:
            pass
        # 類名隨機化：Tk 視窗類名建立後不可改，改 tk appname 為
        # 隨機名（X11 WM_CLASS/Windows app 名盡力而為，明說限制）
        try:
            self.window.tk.call("tk", "appname", random_class_name())
        except Exception:
            pass
        set_process_title(title)
        return title

    def _schedule_rotate(self):
        if not self.active or not self.rotate_seconds:
            return

        def _tick():
            if not self.active:
                return
            self._apply_random_title()
            self._schedule_rotate()
        self._rotate_job = self._after_seconds(self.rotate_seconds, _tick)

    def _schedule_sync(self):
        """定期把運行中腳本清單寫入狀態檔（被外部終止時供恢復）。"""
        if not self.active:
            return

        def _tick():
            if not self.active:
                return
            try:
                update_state(self.state_path, pid=os.getpid(),
                             running_scripts=list(self.get_running()))
            except Exception:
                pass
            self._guard_watchdog()   # 互守：看門狗被殺自動重起
            self._schedule_sync()
        self._sync_job = self._after_seconds(2.0, _tick)

    def sync_running(self):
        if self.active:
            try:
                _running = self.get_running()
                update_state(
                    self.state_path,
                    running_scripts=list(_running)
                    if isinstance(_running, (list, tuple)) else [])
            except Exception:
                pass

    def engine_failed(self, path):
        """引擎異常結束：神盾啟動中才自動重啟（上限+退避）。"""
        if not self.active or self.restart_script is None:
            return False
        return self.guard.report_failure(
            path, lambda: self.restart_script(path))

    def engine_succeeded(self, path):
        self.guard.report_success(path)

    def check_restore(self):
        """看門狗重啟後（QM_SHIELD_RESTORE）回待恢復腳本清單，否則 []。

        同時自動重新啟動上次神盾型號（不彈成功訊息，僅狀態提示
        由呼叫端顯示）。"""
        restore = os.environ.get("QM_SHIELD_RESTORE") or ""
        if not restore or os.path.abspath(restore) != os.path.abspath(
                self.state_path):
            return []
        state = load_state(self.state_path)
        if not state.get("active") or state.get("restored"):
            return []
        _raw_scripts = state.get("running_scripts", [])
        scripts = list(dict.fromkeys(
            p for p in _raw_scripts
            if isinstance(p, str) and p and os.path.isfile(p))) \
            if isinstance(_raw_scripts, (list, tuple)) else []
        label = state.get("shield_type") or state.get("last_type")
        if label in SHIELD_LABELS:
            # 舊看門狗仍在監看（狀態檔 pid 已更新交接），不重複起；
            # 重新啟動失敗不標 restored，保留下次恢復機會
            ok, _msg = self.activate(label, spawn_watchdog=False)
            if not ok:
                return scripts
        update_state(self.state_path, restored=True)
        return scripts


# ------------------------------------------------------------------ UI
def build_shield_menu(parent, controller, on_activate, on_register=None,
                      font=None):
    """神盾下拉選單：六型照 MENU 264 原文＋上次型號（62351）＋
    註冊綁定（DIALOG 203）＋停止神盾（復刻版）。"""
    import tkinter as tk
    try:
        _ok = parent is not None and parent.winfo_exists()
    except Exception:
        _ok = False
    menu = tk.Menu(parent if _ok else None, tearoff=0, font=font) \
        if font else tk.Menu(parent if _ok else None, tearoff=0)
    try:
        last = controller.last_text() if controller is not None else ""
    except Exception:
        last = ""
    if on_activate is None:
        on_activate = lambda _label: None
    if last:
        menu.add_command(label=last, state="disabled")
        menu.add_separator()
    for _id, label in SHIELD_TYPES:
        mark = "√ " if controller is not None \
            and controller.active_type == label else ""
        menu.add_command(label=mark + label,
                         command=lambda l=label: on_activate(l))
    menu.add_separator()
    if on_register is not None:
        menu.add_command(label="註冊綁定…", command=on_register)
    if controller is not None and controller.active:
        menu.add_command(label="停止神盾（復刻版）",
                         command=lambda: on_activate(None))
    return menu


def show_register_dialog(parent):
    """DIALOG 203「按鍵精靈 - 神盾」400x218：註冊綁定/解除綁定。

    原版為會員線上綁定；本復刻版不連網，按鈕明說降級、
    不假裝綁定成功。"""
    import tkinter as tk
    from tkinter import messagebox
    try:
        _ok = parent is not None and parent.winfo_exists()
    except Exception:
        _ok = False
    win = tk.Toplevel(parent if _ok else None)
    win.title("按鍵精靈 - 神盾")
    win.geometry("460x262")  # DIALOG 203 400x218 DLU 換算
    win.resizable(False, False)
    if _ok:
        win.transient(parent)
    win.bind("<Escape>", lambda _e: win.destroy())
    # DIALOG 203：請輸入註冊碼 20,160；註冊綁定 296,154 39x19、
    # 解除綁定 340,154 39x19（DLU 換算約 58x28px，舊版 width=10
    # 字元寬使兩鈕溢出 400 寬窗外，Linux 實測右緣 406/450）
    tk.Label(win, text="請輸入註冊碼").place(x=20, y=132)
    entry = tk.Entry(win, width=34)
    entry.place(x=20, y=154, width=310, height=26)
    note = tk.Label(
        win, justify="left", wraplength=420, fg="#555555",
        text="神盾為原版會員線上授權＋內核驅動保護；本復刻版不連網、"
             "無會員系統，註冊綁定/解除綁定為降級明說，不會假裝"
             "綁定成功。用戶態神盾（標題隨機化/看門狗/引擎重啟）"
             "不需註冊碼即可由工具列「神盾」選單啟動。")
    note.place(x=20, y=12)

    def _downgrade(action):
        messagebox.showinfo(
            "按鍵精靈 - 神盾",
            "%s為原版線上會員服務，本復刻版未連接，未執行%s。"
            % (action, action), parent=win)
    tk.Button(win, text="註冊綁定",
              command=lambda: _downgrade("註冊綁定")).place(
                  x=340, y=154, width=56, height=26)
    tk.Button(win, text="解除綁定",
              command=lambda: _downgrade("解除綁定")).place(
                  x=400, y=154, width=56, height=26)
    link = tk.Label(win, fg="#3366cc", cursor="hand2", wraplength=402,
                    justify="left", font=("", 9),
                    text="點擊這裡獲得註冊碼    忘記解綁註冊碼請點擊這裡"
                         "聯繫我們手動幫您解綁")
    link.place(x=29, y=186, width=402)
    # 連結文字可點（舊版只有 hand2 游標、無綁定像死連結）：
    # 不連網，明說降級
    link.bind("<Button-1>", lambda _e: _downgrade("獲得註冊碼"))
    tk.Label(win, fg="#888888", wraplength=402, justify="left",
             text="本軟體受智慧財產權法保護，軟著登字24507號，"
                  "所有智慧財產權歸兄弟軟體所有，侵權必究",
             font=("", 8)).place(x=29, y=228, width=402)
    entry.focus_set()
    return win


def _watchdog_main(argv):
    state_path = None
    parent_pid = None
    relaunch = []
    i = 0
    while i < len(argv):
        arg = argv[i]
        if arg == "--state" and i + 1 < len(argv):
            state_path = argv[i + 1]
            i += 2
        elif arg == "--parent-pid" and i + 1 < len(argv):
            try:
                parent_pid = int(argv[i + 1])
            except (ValueError, OverflowError):
                return 2
            if parent_pid <= 0:
                return 2
            i += 2
        elif arg == "--":
            relaunch = argv[i + 1:]
            break
        else:
            i += 1
    if not state_path or not parent_pid or not relaunch:
        return 2
    Watchdog(state_path, parent_pid, relaunch).run()
    return 0


if __name__ == "__main__":
    if "--watchdog" in sys.argv:
        raise SystemExit(_watchdog_main(sys.argv[1:]))
    print("qm_shield：神盾用戶態降級模組（六型選單/看門狗/標題隨機化）")
