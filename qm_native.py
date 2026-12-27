# -*- coding: utf-8 -*-
"""清單29 原生加速/橋接層（復刻追加，非原版功能）。

- 32 位元 COM 橋接：native/qm_com_bridge32.exe（i686，IDispatch）
  以管線 IPC 呼叫使用者已註冊的 32 位元 COM（授權自備）；ByRef 參數寫回。helper 不存在/COM 未註冊明確報錯。
- qm_native.dll（x64）：原生找圖找色、背景截圖（PrintWindow/
  BitBlt）、背景鍵鼠（PostMessage）、掃描碼 SendInput、視窗列舉。
  公開 API 上限：DirectX/反外掛遊戲可能無效，待真機驗證。
- 背景截圖/鍵鼠僅加速原版 Bkgnd 插件既有行為，不新增
  非原版綁定功能（使用者 2026-12-27 更正：照原版做）。
不存在原生檔時全部退回 Python 實作或明確錯誤，不假裝。
"""
import os
import subprocess
import sys
import threading

IS_WINDOWS = sys.platform.startswith("win")
_HERE = os.path.dirname(os.path.abspath(__file__))


def _native_path(name):
    for base in (_HERE, os.path.join(_HERE, "native"),
                 os.path.dirname(sys.executable or "")):
        p = os.path.join(base, name)
        if base and os.path.isfile(p):
            return p
    return None


# ---------------- qm_native.dll ----------------
_dll = None
_dll_tried = False


def native_dll():
    global _dll, _dll_tried
    if _dll_tried:
        return _dll
    _dll_tried = True
    if not IS_WINDOWS:
        return None
    path = _native_path("qm_native.dll")
    if not path:
        return None
    try:
        import ctypes
        dll = ctypes.CDLL(path)
        dll.qm_native_version.restype = ctypes.c_int
        if dll.qm_native_version() < 29:
            return None
        _dll = dll
    except Exception:
        _dll = None
    return _dll


def native_find_color(data, w, h, x1, y1, x2, y2, rgb, tol, direction):
    """rgb=(r,g,b)；成功回 (x,y)，dll 不可用回 None（退回 Python）。"""
    dll = native_dll()
    if dll is None or direction == 2:
        return None
    try:
        import ctypes
        ox, oy = ctypes.c_int(-1), ctypes.c_int(-1)
        ok = dll.qm_find_color(
            bytes(data), w, h, x1, y1, x2, y2,
            rgb[2], rgb[1], rgb[0], int(tol), direction,
            ctypes.byref(ox), ctypes.byref(oy))
        return (ox.value, oy.value) if ok else (-1, -1)
    except Exception:
        return None


def native_find_pic(screen, sw, sh, x1, y1, x2, y2, pic, tol, direction):
    dll = native_dll()
    if dll is None:
        return None
    try:
        import ctypes
        pw, ph, pdata = pic[0], pic[1], pic[2]
        alpha = pic[3] if len(pic) > 3 else None
        ox, oy = ctypes.c_int(-1), ctypes.c_int(-1)
        ok = dll.qm_find_pic(
            bytes(screen), sw, sh, x1, y1, x2, y2,
            bytes(pdata), pw, ph,
            bytes(alpha) if alpha is not None else None,
            int(tol), direction,
            ctypes.byref(ox), ctypes.byref(oy))
        return (ox.value, oy.value) if ok else (-1, -1)
    except Exception:
        return None


def native_capture_window(hwnd):
    """背景截圖：回 (w,h,BGR bytes) 或 None。"""
    dll = native_dll()
    if dll is None:
        return None
    try:
        import ctypes
        w, h = ctypes.c_int(0), ctypes.c_int(0)
        if not dll.qm_capture_window(ctypes.c_void_p(hwnd), None,
                                      ctypes.byref(w), ctypes.byref(h)):
            return None
        buf = ctypes.create_string_buffer(w.value * h.value * 3)
        if not dll.qm_capture_window(ctypes.c_void_p(hwnd), buf,
                                      ctypes.byref(w), ctypes.byref(h)):
            return None
        return w.value, h.value, buf.raw
    except Exception:
        return None


def native_post_mouse(hwnd, msg, x, y, buttons=0):
    dll = native_dll()
    if dll is None:
        return None
    try:
        import ctypes
        return bool(dll.qm_post_mouse(ctypes.c_void_p(hwnd), msg,
                                       x, y, buttons))
    except Exception:
        return None


def native_post_key(hwnd, vk, down):
    dll = native_dll()
    if dll is None:
        return None
    try:
        import ctypes
        return bool(dll.qm_post_key(ctypes.c_void_p(hwnd), vk,
                                     1 if down else 0))
    except Exception:
        return None


def native_post_text(hwnd, text):
    dll = native_dll()
    if dll is None:
        return None
    try:
        import ctypes
        return dll.qm_post_text(ctypes.c_void_p(hwnd), str(text))
    except Exception:
        return None


def native_send_key_scan(vk, down):
    dll = native_dll()
    if dll is None:
        return None
    try:
        return bool(dll.qm_send_key_scan(int(vk), 1 if down else 0))
    except Exception:
        return None


def native_send_mouse_abs(x, y, flags=0):
    dll = native_dll()
    if dll is None:
        return None
    try:
        return bool(dll.qm_send_mouse_abs(int(x), int(y), int(flags)))
    except Exception:
        return None


def native_enum_windows(needle=""):
    dll = native_dll()
    if dll is None:
        return None
    try:
        import ctypes
        buf = (ctypes.c_longlong * 512)()
        n = dll.qm_enum_windows(str(needle).encode("utf-8"), buf, 512)
        return [int(buf[i]) for i in range(min(n, 512))]
    except Exception:
        return None


# ---------------- 32 位元 COM 橋接 ----------------
class ComBridgeError(Exception):
    pass


def _esc(s):
    return (str(s).replace("\\", "\\\\").replace("\t", "\\t")
            .replace("\n", "\\n").replace("\r", "\\r"))


def _unesc(s):
    out, i = [], 0
    while i < len(s):
        if s[i] == "\\" and i + 1 < len(s):
            i += 1
            out.append({"t": "\t", "n": "\n", "r": "\r"}.get(s[i], s[i]))
        else:
            out.append(s[i])
        i += 1
    return "".join(out)


def _enc_arg(v):
    if v is None:
        return "e:"
    if isinstance(v, bool):
        return "b:%d" % (1 if v else 0)
    if isinstance(v, (int, float)):
        return "n:%r" % float(v)
    if isinstance(v, ComBridgeObject):
        return "o:%d" % v._id
    return "s:" + _esc(v)


class ComBridge:
    """單一 bridge 程序；執行緒鎖序列化管線請求。"""

    def __init__(self, exe=None):
        exe = exe or _native_path("qm_com_bridge32.exe")
        if not exe:
            raise ComBridgeError(
                "找不到 32 位元 COM 橋接程式 qm_com_bridge32.exe"
                "（應在 native 資料夾），無法呼叫 32 位元 COM")
        if not IS_WINDOWS:
            raise ComBridgeError("COM 橋接僅支援 Windows")
        self._proc = subprocess.Popen(
            [exe], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            text=True, encoding="utf-8", errors="replace",
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        self._lock = threading.Lock()

    def _request(self, fields):
        with self._lock:
            if self._proc.poll() is not None:
                raise ComBridgeError("COM 橋接程式已結束")
            self._proc.stdin.write("\t".join(fields) + "\n")
            self._proc.stdin.flush()
            line = self._proc.stdout.readline()
            if not line:
                raise ComBridgeError("COM 橋接程式無回應（可能已崩潰）")
            parts = line.rstrip("\r\n").split("\t")
            if parts[0] == "ERR":
                raise ComBridgeError(_unesc(parts[1]) if len(parts) > 1
                                     else "COM 錯誤")
            return parts[1:]

    def _dec(self, tok):
        if not tok or len(tok) < 2:
            return None
        t, val = tok[0], _unesc(tok[2:])
        if t == "n":
            f = float(val)
            return int(f) if f == int(f) and abs(f) < 2 ** 53 else f
        if t == "b":
            return val == "1"
        if t == "o":
            return ComBridgeObject(self, int(val))
        if t == "s":
            return val
        return None

    def create(self, progid):
        try:
            parts = self._request(["CREATE", _esc(progid)])
        except ComBridgeError as e:
            raise ComBridgeError(
                "建立 COM 物件 %s 失敗：%s（請確認元件已註冊、"
                "32 位元版已安裝）" % (progid, e))
        return self._dec(parts[0])

    def call(self, oid, method, values, ref_indexes=()):
        mask = ",".join(str(i) for i in ref_indexes) or "-"
        fields = ["CALL", str(oid), _esc(method), mask]
        fields += [_enc_arg(v) for v in values]
        parts = self._request(fields)
        result = self._dec(parts[0]) if parts else None
        refs = {}
        for extra in parts[1:]:
            idx, _, tok = extra.partition("=")
            refs[int(idx)] = self._dec(tok)
        return result, refs

    def get(self, oid, prop):
        return self._dec(self._request(["GET", str(oid), _esc(prop)])[0])

    def set(self, oid, prop, value):
        self._request(["SET", str(oid), _esc(prop), _enc_arg(value)])

    def release(self, oid):
        try:
            self._request(["RELEASE", str(oid)])
        except Exception:
            pass

    def close(self):
        try:
            self._proc.stdin.write("QUIT\n")
            self._proc.stdin.flush()
            self._proc.wait(timeout=3)
        except Exception:
            try:
                self._proc.kill()
            except Exception:
                pass


_bridge = None
_bridge_lock = threading.Lock()


def com_bridge():
    global _bridge
    with _bridge_lock:
        if _bridge is None:
            _bridge = ComBridge()
        return _bridge


class ComBridgeObject:
    """引擎物件介面（get/set/call_member）；ByRef 經 refs 寫回。"""

    qm_type_name = "Object"

    def __init__(self, bridge, oid):
        self._bridge = bridge
        self._id = oid

    def get_member(self, name, line=0):
        try:
            return self._bridge.get(self._id, name)
        except ComBridgeError as e:
            raise _qm_error("COM 物件屬性錯誤 %s：%s" % (name, e), line)

    def set_member(self, name, value, line=0):
        try:
            self._bridge.set(self._id, name, value)
        except ComBridgeError as e:
            raise _qm_error("COM 物件屬性寫入錯誤 %s：%s" % (name, e), line)

    def call_member(self, name, refs, line=0):
        values = [r.value if r is not None else None for r in refs]
        # 可寫回的 Ref 全部以 ByRef 傳遞（COM 語意），回來寫回
        ref_idx = [i for i, r in enumerate(refs)
                   if r is not None and getattr(r, "_set", None) is not None]
        try:
            result, updated = self._bridge.call(
                self._id, name, values, ref_idx)
        except ComBridgeError as e:
            raise _qm_error("COM 方法錯誤 %s：%s" % (name, e), line)
        for i, val in updated.items():
            try:
                refs[i].value = val
            except Exception:
                pass
        return result

    def default_call(self, refs, line=0):
        return self.call_member("", refs, line)


def _qm_error(msg, line):
    try:
        from qm_engine import QMError
        return QMError(msg, line)
    except Exception:
        return ComBridgeError(msg)


def create_com_object(progid):
    """經 32 位元橋接建立 COM 物件；失敗 raise ComBridgeError。"""
    return com_bridge().create(progid)
