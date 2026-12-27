# -*- coding: utf-8 -*-
"""按鍵精靈9 Python 復刻版 — .Q 腳本檔讀寫。

.Q 格式（依原版 9.51 範例腳本證據）：
    [General] SyntaxVersion/BeginHotkey/BeginHotkeyMod/PauseHotkey/PauseHotkeyMod/
              StopHotkey/StopHotkeyMod/RunOnce/EnableWindow/MacroID/Description/
              Enable/AutoRun
    [Repeat]  Type/Number
    [SetupUI] Type/QUI
    [Relative] SetupOCXFile
    [Comment] 自由文字（或 Content= 每行以「.」結尾的舊格式）
    [Attachment]/[UIPackage]/[RelativeFile] base64 zip
    [Script]  之後全部為腳本本文

編碼：讀取自動試 UTF-8 → Big5 → GBK；存檔用 Big5（無法編碼時改 UTF-8），
以利與原版按鍵精靈互通。
"""
import base64
import hashlib
import hmac
import io
import os
import re
import uuid
import zipfile
from dataclasses import dataclass, field

__all__ = [
    "QScript", "load_q", "save_q", "new_script", "decode_text",
    "parse_uservars", "hotkey_name", "vk_name", "KEY_NAMES", "parse_key",
    "normalize_hotkey", "parse_hotkey_text", "MOUSE_HOTKEY_NAMES",
    # Step14D 原版設定/說明檔
    "QMACRO_DEFAULTS", "QMACRO_SECTIONS", "ATTACH_VIEW_MODES",
    "qmacro_defaults", "parse_qmacro_ini", "dump_qmacro_ini",
    "load_qmacro_ini", "save_qmacro_ini", "prune_qmacro_data",
    "migrate_legacy_qmacro_py", "QMACRO_CUSTOM_SECTION",
    "QMACRO_CUSTOM_PICKER_SECTION", "QMACRO_CUSTOM_ANNOTATION_SECTION",
    "QMACRO_CUSTOM_TOOLS_SECTION", "qmacro_get", "qmacro_get_int",
    "qmacro_get_bool", "expand_qmacro_path", "qmacro_external_tools",
    "qmacro_window_rect", "qmacro_hotkeys", "qmacro_state",
    "ANNOTATION_COLORS", "parse_annotation_xml", "load_annotation_colors",
    "dump_annotation_xml", "annotation_spans",
    "SYNTAX_COLORS", "SYNTAX_WORD_DELIMITERS",
    "SYNTAX_SPECIAL_DELIMITERS", "SYNTAX_INTELLISENSE_CHARS",
    "SYNTAX_HYPERLINK_PREFIXES", "SYNTAX_OUTLINE_BLOCKS",
    "SYNTAX_OUTLINE_IGNORE", "COMMAND_ONLY_KEYWORDS",
    "highlight_spans", "outline_blocks",
    "parse_command_ini", "WHATSNEW_LATEST", "parse_whatsnew",
    # 清單37C 命令庫加密（自有格式）/新版設定鍵
    "QML_ENC_MAGIC", "is_encrypted_qml", "encrypt_qml_text",
    "decrypt_qml_text", "encrypt_qml_file", "decrypt_qml_file",
    "pack_sys_hotkey", "unpack_sys_hotkey",
]

# ---------------------------------------------------------------- 鍵名表
KEY_NAMES = {}
for _c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
    KEY_NAMES[_c] = ord(_c)
for _i in range(10):
    KEY_NAMES[str(_i)] = 48 + _i
for _i in range(1, 25):
    KEY_NAMES["F%d" % _i] = 111 + _i
KEY_NAMES.update({
    "BACKSPACE": 8, "BACK": 8, "TAB": 9, "CLEAR": 12, "ENTER": 13, "RETURN": 13,
    "SHIFT": 16, "CTRL": 17, "CONTROL": 17, "ALT": 18, "PAUSE": 19,
    "CAPSLOCK": 20, "CAPS": 20, "ESC": 27, "ESCAPE": 27, "SPACE": 32,
    "PAGEUP": 33, "PGUP": 33, "PAGEDOWN": 34, "PGDN": 34, "END": 35,
    "HOME": 36, "LEFT": 37, "UP": 38, "RIGHT": 39, "DOWN": 40,
    "PRINTSCREEN": 44, "INSERT": 45, "INS": 45, "DELETE": 46, "DEL": 46,
    "LWIN": 91, "RWIN": 92, "APPS": 93,
    # 清單7：KeyPress 鍵名補 Win/Menu 與小鍵盤運算鍵名
    # （原 parse_key("Win") 報不認識的鍵名；虛擬碼依 Win32 VK 表）
    "WIN": 91, "MENU": 93, "NUMPADMULTIPLY": 106, "NUMPADADD": 107,
    "NUMPADSUBTRACT": 109, "NUMPADDECIMAL": 110, "NUMPADDIVIDE": 111,
    "NUMPADENTER": 13, "OEM1": 186, "OEMPLUS": 187, "OEMCOMMA": 188,
    "OEMMINUS": 189, "OEMPERIOD": 190, "OEM2": 191, "OEM3": 192,
    "OEM4": 219, "OEM5": 220, "OEM6": 221, "OEM7": 222,
    "NUM0": 96, "NUM1": 97, "NUM2": 98, "NUM3": 99, "NUM4": 100,
    "NUM5": 101, "NUM6": 102, "NUM7": 103, "NUM8": 104, "NUM9": 105,
    "NUMPAD0": 96, "NUMPAD1": 97, "NUMPAD2": 98, "NUMPAD3": 99,
    "NUMPAD4": 100, "NUMPAD5": 101, "NUMPAD6": 102, "NUMPAD7": 103,
    "NUMPAD8": 104, "NUMPAD9": 105,
    "MULTIPLY": 106, "ADD": 107, "SUBTRACT": 109, "DECIMAL": 110,
    "DIVIDE": 111, "NUMLOCK": 144, "SCROLLLOCK": 145,
    "SELECT": 41, "EXECUTE": 43, "HELP": 47, "SCROLL": 145,
    "PRTSC": 44, "LSHIFT": 160, "RSHIFT": 161, "LCTRL": 162, "RCTRL": 163,
    # 清單9：Win32 VK 別名（DIALOG 148 按鍵組合/查詢按鍵碼）
    "LBUTTON": 1, "RBUTTON": 2, "CANCEL": 3, "MBUTTON": 4,
    "XBUTTON1": 5, "XBUTTON2": 6, "PRIOR": 33, "NEXT": 34,
    "SNAPSHOT": 44, "LCONTROL": 162, "RCONTROL": 163,
    "LMENU": 164, "RMENU": 165, "BREAK": 19, "KANA": 21,
    "KANJI": 25, "CONVERT": 28, "NONCONVERT": 29, "ACCEPT": 30,
    "MODECHANGE": 31, "SLEEP": 95,
    "LALT": 164, "RALT": 165,
    ";": 186, "=": 187, ",": 188, "-": 189, ".": 190, "/": 191,
    "`": 192, "[": 219, "\\": 220, "]": 221, "'": 222,
})
# 滑鼠熱鍵碼（MENU 209 順序，與 qm_tools.MOUSE_HOTKEYS 一致）
MOUSE_HOTKEY_NAMES = {
    32769: "左鍵按下", 32770: "左鍵彈起", 32771: "左鍵雙擊",
    32772: "右鍵按下", 32773: "右鍵彈起", 32774: "右鍵雙擊",
    32775: "中鍵按下", 32776: "中鍵彈起", 32777: "中鍵雙擊",
    32778: "滾輪向下滾動", 32779: "滾輪向上滾動",
}
# 顯示用：Title Case 鍵名
_DISPLAY = {13: "Enter", 27: "Esc", 32: "Space", 9: "Tab", 8: "Backspace",
            16: "Shift", 17: "Ctrl", 18: "Alt", 20: "CapsLock", 33: "PageUp",
            34: "PageDown", 35: "End", 36: "Home", 37: "Left", 38: "Up",
            39: "Right", 40: "Down", 45: "Insert", 46: "Delete",
            91: "LWin", 92: "RWin", 144: "NumLock", 145: "ScrollLock",
            19: "Pause", 44: "PrintScreen", 186: ";", 187: "=", 188: ",",
            189: "-", 190: ".", 191: "/", 192: "`", 219: "[", 220: "\\",
            221: "]", 222: "'",
            # 清單7：vk_name 原缺下列鍵顯示（回「鍵碼NN」），
            # KEY_NAMES 已有對應鍵名，顯示表補齊（Win32 VK 表）
            12: "Clear", 41: "Select", 43: "Execute", 47: "Help",
            93: "Apps", 106: "Num*", 107: "Num+", 109: "Num-",
            110: "Num.", 111: "Num/", 160: "LShift", 161: "RShift",
            162: "LCtrl", 163: "RCtrl", 164: "LAlt", 165: "RAlt",
            # 清單9：滑鼠按鈕 VK 與其餘 Win32 VK 顯示名
            1: "左鍵", 2: "右鍵", 3: "Cancel", 4: "中鍵",
            5: "X1鍵", 6: "X2鍵", 21: "Kana", 25: "Kanji",
            28: "Convert", 29: "NonConvert", 30: "Accept",
            31: "ModeChange", 95: "Sleep",
            166: "BrowserBack", 167: "BrowserForward",
            168: "BrowserRefresh", 169: "BrowserStop",
            170: "BrowserSearch", 171: "BrowserFavorites",
            172: "BrowserHome", 173: "VolumeMute", 174: "VolumeDown",
            175: "VolumeUp", 176: "MediaNext", 177: "MediaPrev",
            178: "MediaStop", 179: "MediaPlayPause",
            180: "LaunchMail", 181: "LaunchMedia", 182: "LaunchApp1",
            183: "LaunchApp2"}


def _hotkey_int(value):
    """熱鍵碼/mod 寬容轉 int：'121'/'121.0'/121.9 可，bool/非數字回 None。"""
    if isinstance(value, bool) or value is None:
        return None
    try:
        return int(float(str(value).strip())) if isinstance(value, str) \
            else int(value)
    except (TypeError, ValueError, OverflowError):
        return None


# 修飾鍵本身作主鍵時對應的 mod 位元（1=Alt、2=Ctrl、4=Shift，
# 既有慣例；DIALOG 182 步過標籤與 ini Mod=4 之衝突見 README 清單9）
_MODIFIER_VK_BIT = {16: 4, 160: 4, 161: 4, 17: 2, 162: 2, 163: 2,
                    18: 1, 164: 1, 165: 1}


def normalize_hotkey(vk, mod=0):
    """正規化 (vk, mod)：非法/越界 vk→(0,0)（無熱鍵，PauseHotkey=0
    範例證據）；mod 只留 1|2|4（MENU 209 只有 Shift/Ctrl/Alt）；
    vk=0 時 mod 歸 0（清除熱鍵不殘留修飾鍵）；主鍵即修飾鍵時
    去掉同名 mod（免 Shift+Shift、輪詢精確比對永不觸發）。
    合法 vk：1–254（Win32 VK）或滑鼠熱鍵碼 32769–32779（MENU 209）。
    """
    vk = _hotkey_int(vk)
    mod = _hotkey_int(mod)
    if vk is None or not (1 <= vk <= 254 or vk in MOUSE_HOTKEY_NAMES):
        return 0, 0
    mod = (mod or 0) & 7
    bit = _MODIFIER_VK_BIT.get(vk)
    if bit:
        mod &= ~bit
    return vk, mod


def vk_name(vk):
    """虛擬鍵碼 → 顯示名稱，如 121→'F10'、65→'A'、0/非法→'無'。"""
    vk, _mod = normalize_hotkey(vk, 0)
    if vk == 0:
        return "無"
    if vk in MOUSE_HOTKEY_NAMES:      # 範例「鼠標熱鍵功能.Q」32771=左鍵雙擊
        return MOUSE_HOTKEY_NAMES[vk]
    if 112 <= vk <= 135:
        return "F%d" % (vk - 111)
    if vk in _DISPLAY:
        return _DISPLAY[vk]
    if 48 <= vk <= 57 or 65 <= vk <= 90:
        return chr(vk)
    if 96 <= vk <= 105:
        return "Num%d" % (vk - 96)
    return "鍵碼%d" % vk


_MOUSE_NAME_TO_CODE = {name: code for code, name in
                       MOUSE_HOTKEY_NAMES.items()}
_NUMPAD_SYMBOL = {"NUM*": 106, "NUM+": 107, "NUM-": 109,
                  "NUM.": 110, "NUM/": 111}


def parse_key(value):
    """把 KeyPress 的參數（數字或 "Enter"/"A" 等字串鍵名）轉成虛擬鍵碼。

    清單9：滑鼠熱鍵中文名（MENU 209 原文）與 Num*/Num+ 等顯示名
    可反解析（hotkey_name 顯示字串可 round-trip）；底線/空白不敏感
    （Page_Up=PageUp）；負數/越界數字明確報錯不冒充鍵碼。
    """
    if isinstance(value, bool):
        raise ValueError("不認識的鍵名：%s" % value)
    if isinstance(value, (int, float)):
        vk = int(value)
        if vk == 0 or 1 <= vk <= 254 or vk in MOUSE_HOTKEY_NAMES:
            return vk
        raise ValueError("不認識的鍵名：%s" % value)
    s = str(value).strip()
    if s in _MOUSE_NAME_TO_CODE:
        return _MOUSE_NAME_TO_CODE[s]
    # 清單15A：vk_name 顯示名（左鍵/右鍵/中鍵/X1鍵/X2鍵與
    # 鍵碼NN fallback）原不可反解析，hotkey_name 顯示字串
    # round-trip 斷裂（Ctrl+左鍵 解析回無熱鍵）。
    _display_rev = {name: code for code, name in _DISPLAY.items()}
    if s in _display_rev:
        return _display_rev[s]
    _m = re.fullmatch(r"鍵碼(\d+)", s)
    if _m and 1 <= int(_m.group(1)) <= 254:
        return int(_m.group(1))
    if len(s) == 1 and s.isdigit():
        # Step16C：KeyPress "1" 指數字鍵 1（VK 49），原回傳 1
        # （滑鼠左鍵碼）；多位數字字串仍作虛擬碼（如 "65"）。
        return 48 + int(s)
    if s.lstrip("-").isdigit():
        vk = int(s)
        if vk == 0 or 1 <= vk <= 254 or vk in MOUSE_HOTKEY_NAMES:
            return vk
        raise ValueError("不認識的鍵名：%s" % value)
    key = s.upper().replace(" ", "").replace("_", "")
    if key in _NUMPAD_SYMBOL:
        return _NUMPAD_SYMBOL[key]
    if key in KEY_NAMES:
        return KEY_NAMES[key]
    if len(s) == 1:
        return KEY_NAMES.get(s.upper(), ord(s.upper()))
    raise ValueError("不認識的鍵名：%s" % value)


def hotkey_name(vk, mod=0):
    """熱鍵顯示字串。mod 位元：1=Alt、2=Ctrl、4=Shift（既有慣例，
    範例 BeginHotkeyMod=2 與 Ctrl+1 相符；其餘位元無證據，推定）。"""
    vk, mod = normalize_hotkey(vk, mod)
    if vk == 0:
        return "無"
    parts = []
    if mod & 2:
        parts.append("Ctrl")
    if mod & 1:
        parts.append("Alt")
    if mod & 4:
        parts.append("Shift")
    parts.append(vk_name(vk))
    return "+".join(parts)


def parse_hotkey_text(text):
    """'Ctrl+Alt+F10'/'Shift+左鍵雙擊'/'無'/'' → (vk, mod)。

    清單9：小精靈中止熱鍵文字原只取 '+' 後最後一段，修飾鍵遺失；
    本函數供製作/設定文字路徑共用。無法解析回 (0, 0)。
    修飾鍵名大小寫/空白不敏感，重複修飾鍵只計一次（位元或）。
    """
    s = str(text or "").strip()
    if not s or s == "無":
        return 0, 0
    parts = [p.strip() for p in s.split("+") if p.strip()]
    if not parts:
        return 0, 0
    mod = 0
    for part in parts[:-1]:
        bit = {"ctrl": 2, "control": 2, "alt": 1, "shift": 4}.get(
            part.lower())
        if bit is None:
            return 0, 0
        mod |= bit
    try:
        vk = parse_key(parts[-1])
    except ValueError:
        return 0, 0
    return normalize_hotkey(vk, mod)


# ---------------------------------------------------------------- 文字解碼
# Big5 與 GBK 位元組常互通（GBK 檔用 Big5 也解得開但變亂碼），
# 兩者皆可解時以常用字評分挑選；66 支原版範例（Big5）驗證不誤判。
_COMMON_CJK = set(
    "的一是了不在有人我他這中大來上國個到說們為子和你地出道也時年得就那要下"
    "以生會自著去之過家學對可她裡後小麼心多天而能好都然沒日於起還發成事只作"
    "當想看文無開手十用主行方又如前所本見經頭面公同三已老從動兩長知民樣現分"
    "將外但身些與高意進把法此简体中文脚本测试繁體腳本測試遊戲自動點擊滑鼠鍵盤"
    "視窗顏色圖片尋找循環條件如果那麼否則結束開始停止運行暫停熱鍵設置說明描述"
    "有效啟動中止修改時間我的分類基本命令插件函數變量游戏自动点击鼠标键盘窗口"
    "颜色图片寻找按键精灵")


def _cjk_score(text):
    score = 0
    for ch in text:
        o = ord(ch)
        if ch in _COMMON_CJK:
            score += 3
        elif 0x4E00 <= o <= 0x9FFF:
            score += 1
        elif 0x3400 <= o <= 0x4DBF or 0xE000 <= o <= 0xF8FF:
            score -= 3
        elif o < 32 and ch not in "\r\n\t":
            score -= 5
    return score


# ---------------------------------------------------------------- 命令庫加密
# 清單37C：新版（2014）「我的命令庫加密」功能對應。原版加密格式
# 無證據，本復刻版採自有格式並明標：檔首 QM9PY-QML-ENC1，內容為
# PBKDF2-HMAC-SHA256 衍生金鑰 + HMAC-SHA256 串流 XOR + MAC 驗證，
# base64 文字存放。未設密碼時用內建金鑰（僅防直接檢視/誤改，
# 不是安全加密，Import 可直接讀）；設密碼時須以 decrypt_qml_text
# 帶密碼解密，或設環境變數 QM9_QML_PASSWORD 後 Import 才讀得到。
# 與原版 2014 加密檔不互通（未解，見回報）。
QML_ENC_MAGIC = "QM9PY-QML-ENC1"
_QML_ENC_DEFAULT_KEY = "按鍵精靈9 Python復刻版命令庫自有格式金鑰 v1"


def is_encrypted_qml(data):
    """data（bytes/str）是否為本復刻版加密命令庫格式。"""
    if isinstance(data, (bytes, bytearray)):
        return bytes(data).lstrip(b"\xef\xbb\xbf \t\r\n") \
            .startswith(QML_ENC_MAGIC.encode("ascii"))
    return str(data or "").lstrip("\ufeff \t\r\n") \
        .startswith(QML_ENC_MAGIC)


def _qml_keystream(key, salt, length):
    out, counter = bytearray(), 0
    while len(out) < length:
        out += hmac.new(key, salt + counter.to_bytes(4, "big"),
                        hashlib.sha256).digest()
        counter += 1
    return bytes(out[:length])


def encrypt_qml_text(text, password=""):
    """命令庫文字 → 自有加密格式文字（明標非原版格式）。

    password 空＝內建金鑰模式（Import 直接可讀、僅防直視）；
    非空＝密碼模式（Import 需環境變數 QM9_QML_PASSWORD）。
    """
    plain = str(text or "").encode("utf-8")
    salt = os.urandom(16)
    secret = str(password or _QML_ENC_DEFAULT_KEY).encode("utf-8")
    master = hashlib.pbkdf2_hmac("sha256", secret, salt, 60000)
    enc_key = hmac.new(master, b"enc", hashlib.sha256).digest()
    mac_key = hmac.new(master, b"mac", hashlib.sha256).digest()
    stream = _qml_keystream(enc_key, salt, len(plain))
    cipher = bytes(a ^ b for a, b in zip(plain, stream))
    mode = "password" if password else "default"
    mac = hmac.new(mac_key, mode.encode() + salt + cipher,
                   hashlib.sha256).digest()
    body = base64.b64encode(cipher).decode("ascii")
    lines = [QML_ENC_MAGIC,
             "// 本復刻版自有命令庫加密格式（非原版2014格式，"
             "原版無法讀取）",
             "Mode: " + mode,
             "Salt: " + base64.b64encode(salt).decode("ascii"),
             "MAC: " + base64.b64encode(mac).decode("ascii"),
             "Data:"]
    lines += [body[i:i + 76] for i in range(0, len(body), 76)] or [""]
    return "\r\n".join(lines) + "\r\n"


def decrypt_qml_text(data, password=""):
    """自有加密格式（bytes/str）→ 命令庫原文；密碼錯/格式壞
    raise ValueError（繁體訊息）。非加密格式原樣回傳解碼文字。"""
    if not is_encrypted_qml(data):
        return data if isinstance(data, str) else _decode_plain(data)
    text = data.decode("utf-8", "replace") \
        if isinstance(data, (bytes, bytearray)) else str(data)
    fields, body, in_data = {}, [], False
    for raw in text.replace("\r\n", "\n").split("\n"):
        line = raw.strip()
        if in_data:
            if line:
                body.append(line)
        elif line == "Data:":
            in_data = True
        elif ":" in line and not line.startswith("//"):
            key, value = line.split(":", 1)
            fields[key.strip().lower()] = value.strip()
    try:
        salt = base64.b64decode(fields["salt"])
        mac = base64.b64decode(fields["mac"])
        cipher = base64.b64decode("".join(body))
    except Exception:
        raise ValueError("命令庫加密檔格式損壞，無法解密")
    mode = fields.get("mode", "default")
    secret_text = password or os.environ.get("QM9_QML_PASSWORD", "")
    if mode == "password" and not secret_text:
        raise ValueError("此命令庫以密碼加密：請先解密，或設定環境"
                         "變數 QM9_QML_PASSWORD 後再 Import")
    secret = str(secret_text or _QML_ENC_DEFAULT_KEY).encode("utf-8")
    master = hashlib.pbkdf2_hmac("sha256", secret, salt, 60000)
    mac_key = hmac.new(master, b"mac", hashlib.sha256).digest()
    expect = hmac.new(mac_key, mode.encode() + salt + cipher,
                      hashlib.sha256).digest()
    if not hmac.compare_digest(mac, expect):
        raise ValueError("命令庫解密失敗：密碼錯誤或檔案已被竄改")
    enc_key = hmac.new(master, b"enc", hashlib.sha256).digest()
    stream = _qml_keystream(enc_key, salt, len(cipher))
    return bytes(a ^ b for a, b in zip(cipher, stream)) \
        .decode("utf-8")


def encrypt_qml_file(src, dst, password=""):
    """讀命令庫檔（明文或已加密皆可）→ 加密寫到 dst，回傳 dst。"""
    with open(src, "rb") as fh:
        text = decode_text(fh.read())
    folder = os.path.dirname(os.path.abspath(dst))
    os.makedirs(folder, exist_ok=True)
    with open(dst, "w", encoding="utf-8", newline="") as fh:
        fh.write(encrypt_qml_text(text, password))
    return str(dst)


def decrypt_qml_file(src, dst, password=""):
    """讀加密命令庫檔 → 明文寫到 dst（CP950 優先），回傳 dst。"""
    with open(src, "rb") as fh:
        text = decrypt_qml_text(fh.read(), password)
    folder = os.path.dirname(os.path.abspath(dst))
    os.makedirs(folder, exist_ok=True)
    with open(dst, "wb") as fh:
        fh.write(_encode_text(text))
    return str(dst)


def pack_sys_hotkey(vk, mod=0):
    """[SysHokey] EnableAll/DisableAll 打包值（清單37C）。

    新版 qmacro.ini 預填 EnableAll=393338、DisableAll=393337；
    編碼無直接證據，推定低字=虛擬碼（122=F11/121=F10）、
    高字=修飾位元（6=Ctrl+Shift，位元義同 StepOverHotkeyMod
    4=Shift）。0＝未設定。"""
    vk, mod = normalize_hotkey(vk, mod)
    return vk + (mod << 16) if vk else 0


def unpack_sys_hotkey(value):
    """打包值 → (vk, mod)；非法/0 回 (0, 0)。編碼推定見上。"""
    raw = _hotkey_int(value)
    if not raw or raw < 0:
        return (0, 0)
    return normalize_hotkey(raw & 0xFFFF, (raw >> 16) & 0xFF)


def _decode_plain(data):
    """bytes → str：UTF-8（含 BOM）優先，CP950/GBK 以常用字評分擇一。

    Step12F：原版範例為 CP950（Big5 擴充，含 ═ F9F9 等造字區）：
    「按順序輸出數字序列號.Q」Big5 解出 275 個 �、CP950 嚴格解碼
    0 個；lib/鍵盤.qml 同理。故 Big5 改 CP950（其超集），GBK 退路保留。
    """
    if isinstance(data, str):
        return data
    if data.startswith(b"\xef\xbb\xbf"):
        return data.decode("utf-8-sig", errors="replace")
    # 清單8：UTF-16 BOM（記事本另存 Unicode 的 .Q/.qml）原未處理，
    # 整檔變 NUL 夾雜亂碼；LE/BE 皆認。
    if data.startswith(b"\xff\xfe"):
        return data.decode("utf-16-le", errors="replace").lstrip("\ufeff")
    if data.startswith(b"\xfe\xff"):
        return data.decode("utf-16-be", errors="replace").lstrip("\ufeff")
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        pass
    candidates = []
    for enc in ("cp950", "gbk"):
        try:
            candidates.append(data.decode(enc))
        except UnicodeDecodeError:
            continue
    if candidates:
        return max(candidates, key=_cjk_score)
    return data.decode("cp950", errors="replace")


def decode_text(data):
    """bytes/str → str；清單37C：自有加密命令庫格式自動解密，
    使引擎 Import 與 lib.命令庫.函數 直接可讀加密 .qml。
    密碼模式未給密碼（環境變數 QM9_QML_PASSWORD）raise ValueError。"""
    if is_encrypted_qml(data):
        return decrypt_qml_text(data)
    return _decode_plain(data)


def _encode_text(text):
    try:
        return text.encode("cp950")  # CP950 才能存回 ═ 等造字區字
    except UnicodeEncodeError:
        return text.encode("utf-8")


# ---------------------------------------------------------------- QScript
@dataclass
class QScript:
    path: object = None                     # str | None
    general: dict = field(default_factory=dict)
    repeat: dict = field(default_factory=dict)
    setupui: dict = field(default_factory=dict)
    comment: str = ""
    script: str = ""
    attachments: dict = field(default_factory=dict)      # 檔名 -> bytes
    extra_sections: dict = field(default_factory=dict)   # 未知區段原文保留

    # ---- 便利屬性
    @property
    def description(self):
        return self.general.get("Description", "") or ""

    @description.setter
    def description(self, v):
        self.general["Description"] = v

    @property
    def macro_id(self):
        return self.general.get("MacroID", "")

    @property
    def enable(self):
        return str(self.general.get("Enable", "1")).strip() not in ("0", "")

    @enable.setter
    def enable(self, v):
        self.general["Enable"] = "1" if v else "0"

    def _hotkey_pair(self, name):
        # 清單9：.Q 熱鍵值正規化（非法 vk→0、mod 遮罩/去重複修飾鍵），
        # 範例值分布 Begin 121/122/49/32771、Pause 0/120、Stop 123/32771
        return normalize_hotkey(self.general.get(name, 0),
                                self.general.get(name + "Mod", 0))

    def _set_hotkey_pair(self, name, vk, mod):
        vk, mod = normalize_hotkey(vk, mod)
        self.general[name] = str(vk)
        self.general[name + "Mod"] = str(mod)

    @property
    def begin_hotkey(self):
        return self._hotkey_pair("BeginHotkey")[0]

    @begin_hotkey.setter
    def begin_hotkey(self, vk):
        self._set_hotkey_pair("BeginHotkey", vk,
                              self.general.get("BeginHotkeyMod", 0))

    @property
    def begin_hotkey_mod(self):
        return self._hotkey_pair("BeginHotkey")[1]

    @begin_hotkey_mod.setter
    def begin_hotkey_mod(self, mod):
        self._set_hotkey_pair("BeginHotkey",
                              self.general.get("BeginHotkey", 0), mod)

    @property
    def pause_hotkey(self):
        return self._hotkey_pair("PauseHotkey")[0]

    @pause_hotkey.setter
    def pause_hotkey(self, vk):
        self._set_hotkey_pair("PauseHotkey", vk,
                              self.general.get("PauseHotkeyMod", 0))

    @property
    def pause_hotkey_mod(self):
        return self._hotkey_pair("PauseHotkey")[1]

    @pause_hotkey_mod.setter
    def pause_hotkey_mod(self, mod):
        self._set_hotkey_pair("PauseHotkey",
                              self.general.get("PauseHotkey", 0), mod)

    @property
    def stop_hotkey(self):
        return self._hotkey_pair("StopHotkey")[0]

    @stop_hotkey.setter
    def stop_hotkey(self, vk):
        self._set_hotkey_pair("StopHotkey", vk,
                              self.general.get("StopHotkeyMod", 0))

    @property
    def stop_hotkey_mod(self):
        return self._hotkey_pair("StopHotkey")[1]

    @stop_hotkey_mod.setter
    def stop_hotkey_mod(self, mod):
        self._set_hotkey_pair("StopHotkey",
                              self.general.get("StopHotkey", 0), mod)

_GENERAL_DEFAULTS = [
    ("SyntaxVersion", "2"), ("BeginHotkey", "121"), ("BeginHotkeyMod", "0"),
    ("PauseHotkey", "0"), ("PauseHotkeyMod", "0"),
    ("StopHotkey", "123"), ("StopHotkeyMod", "0"),
    ("RunOnce", "1"), ("EnableWindow", ""), ("MacroID", ""),
    ("Description", ""), ("Enable", "1"), ("AutoRun", "0"),
]
_KV_SECTIONS = {"general", "repeat", "setupui", "relative"}
_B64_SECTIONS = {"attachment", "uipackage", "relativefile"}


def _unzip_b64(text):
    """base64 zip → {檔名: bytes}；失敗回傳 {}。"""
    compact = re.sub(r"\s+", "", text or "")
    if not compact:
        return {}
    try:
        raw = base64.b64decode(compact)
        out = {}
        with zipfile.ZipFile(io.BytesIO(raw)) as zf:
            for info in zf.infolist():
                if not info.is_dir():
                    # 清單15A：附件子目錄路徑原以 basename 遺失
                    # （sub/b.bin 存讀後變 b.bin，同名附件互蓋）；
                    # 保留相對路徑，僅剝除 ../ 防路徑穿越。
                    name = info.filename.replace("\\", "/")
                    parts = [seg for seg in name.split("/")
                             if seg not in ("", ".", "..")]
                    if parts:
                        out["/".join(parts)] = zf.read(info.filename)
        return out
    except Exception:
        return {}


def _zip_b64(files):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, data in files.items():
            zf.writestr(name, data)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def parse_q_text(text, path=None):
    """解析 .Q 全文（str）→ QScript。沒有 [Script] 區段時整份視為腳本本文。"""
    qs = QScript(path=path)
    # Step15D：UTF-8 BOM 開頭的 .Q 原使 [General] 無法辨識、整份誤作腳本
    text = (text or "").lstrip("\ufeff")
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    section = None
    script_lines = []
    comment_lines = []
    b64_buf = {}
    extra_buf = {}
    saw_section = False
    for line in lines:
        if section == "script":
            script_lines.append(line)
            continue
        m = re.match(r"^\s*\[([^\]]+)\]\s*$", line)
        if m:
            saw_section = True
            section = m.group(1).strip().lower()
            if section in _B64_SECTIONS:
                b64_buf.setdefault(section, [])
            elif section not in _KV_SECTIONS and section not in ("comment", "script"):
                # 未知區段保留原大小寫名稱，存檔原樣寫回
                extra_buf.setdefault(m.group(1).strip(), [])
                section = m.group(1).strip()
            continue
        if section is None:
            if line.strip():
                script_lines.append(line)   # 無標頭的純腳本
            continue
        if section in _KV_SECTIONS:
            if "=" in line:
                k, v = line.split("=", 1)
                target = {"general": qs.general, "repeat": qs.repeat,
                          "setupui": qs.setupui}.get(section)
                if target is None:          # [Relative] 等保留在 extra
                    qs.extra_sections.setdefault("Relative", "")
                    qs.extra_sections["Relative"] += line + "\n"
                else:
                    # Step15D：已知鍵大小寫正規化（原 description 與
                    # Description 並存、存檔重複兩行）
                    key = k.strip()
                    canon = {c.lower(): c for c in
                             ("SyntaxVersion", "BeginHotkey",
                              "BeginHotkeyMod", "PauseHotkey",
                              "PauseHotkeyMod", "StopHotkey",
                              "StopHotkeyMod", "RunOnce", "EnableWindow",
                              "MacroID", "Description", "Enable",
                              "AutoRun", "Type", "Number", "QUI")}
                    target[canon.get(key.lower(), key)] = v.strip()
        elif section == "comment":
            comment_lines.append(line)
        elif section in _B64_SECTIONS:
            b64_buf[section].append(line.strip())
        else:
            extra_buf[section].append(line)
    if not saw_section:
        qs.script = text
    else:
        qs.script = "\n".join(script_lines).strip("\n")
    # Comment：原版每行以「.」結尾（66 範例中 30 支有說明，絕大多數
    # 行尾帶點、空行寫成單獨一行「.」；1 支另帶 Content= 前綴）。
    # 原實作只剝 Content= 形式，其餘 29 支說明在編輯器顯示滿是尾點。
    comment = "\n".join(comment_lines).strip("\n")
    if comment.startswith("Content="):
        comment = comment[len("Content="):]
    comment = "\n".join(
        ln[:-1] if ln.endswith(".") else ln for ln in comment.split("\n"))
    qs.comment = comment.strip()
    for sec, chunks in b64_buf.items():
        files = _unzip_b64("".join(chunks))
        if sec == "attachment":
            if files:
                qs.attachments.update(files)
            elif "".join(chunks).strip():
                # Step15D：附件 base64 損壞/非 zip 原靜默丟棄、存檔遺失；
                # 原文保留於 extra，save_q 原樣寫回（不宣稱可解）
                qs.extra_sections["Attachment"] = "".join(chunks)
        else:
            # UIPackage / RelativeFile：原文 base64 保留，存檔時原樣寫回
            qs.extra_sections[{"uipackage": "UIPackage",
                               "relativefile": "RelativeFile"}[sec]] = "".join(chunks)
            if sec == "relativefile":
                qs.attachments.update(files)
    for sec, chunks in extra_buf.items():
        qs.extra_sections[sec] = "\n".join(chunks).strip("\n")
    # 清單15A：save_q 恆寫 [Relative] SetupOCXFile=，但原檔
    # 無 [Relative] 時 parse 不建 extra，存讀一輪後 extra_sections
    # 多出 Relative（往返不穩定）；parse 時比照存檔形式補齊。
    qs.extra_sections.setdefault("Relative", "SetupOCXFile=\n")
    for k, v in _GENERAL_DEFAULTS:
        qs.general.setdefault(k, v)
    qs.repeat.setdefault("Type", "0")
    qs.repeat.setdefault("Number", "1")
    qs.setupui.setdefault("Type", "2")
    qs.setupui.setdefault("QUI", "")
    if not qs.general.get("MacroID"):
        qs.general["MacroID"] = str(uuid.uuid4())
    if not qs.general.get("Description") and path:
        qs.general["Description"] = os.path.splitext(os.path.basename(path))[0]
    return qs


def load_q(path):
    with open(path, "rb") as f:
        text = decode_text(f.read())
    return parse_q_text(text, path=str(path))


def new_script(description, code=""):
    qs = QScript(path=None, script=code or "")
    for k, v in _GENERAL_DEFAULTS:
        qs.general[k] = v
    qs.general["Description"] = description
    qs.general["MacroID"] = str(uuid.uuid4())
    qs.repeat = {"Type": "1", "Number": "1"}  # 同原版「我的腳本1.Q」預設
    qs.setupui = {"Type": "2", "QUI": ""}
    return qs


def save_q(qs, path=None):
    """存成 .Q（Big5 優先）。回傳實際路徑。"""
    path = path or qs.path
    if not path:
        raise ValueError("save_q 需要指定路徑")
    # 清單7：STRING 61984「#1025：為了腳本的安全性，可執行程式
    # 不能作為腳本附件！」原 save_q 不驗證，exe 附件可存入 .Q。
    # 副檔名清單為推定（exe/com/bat/cmd/scr/msi）。
    for _att_name in (qs.attachments or {}):
        if str(_att_name).lower().endswith(
                (".exe", ".com", ".bat", ".cmd", ".scr", ".msi")):
            raise ValueError(
                "#1025：為了腳本的安全性，可執行程式不能作為腳本附件！"
                "（%s）" % _att_name)
    def _one_line(v):
        # 清單15A：Description 等單行欄位含換行原原樣寫入，
        # 下一行可注入偽造鍵（Enable/Evil）污染 .Q 標頭；
        # 存檔時換行壓成空白（.Q 標頭為單行 key=value 格式）。
        return re.sub(r"[\r\n]+", " ", str(v))
    out = ["[General]"]
    keys = [k for k, _ in _GENERAL_DEFAULTS]
    for k in keys:
        out.append("%s=%s" % (k, _one_line(qs.general.get(k, ""))))
    for k, v in qs.general.items():
        if k not in keys:
            out.append("%s=%s" % (_one_line(k), _one_line(v)))
    out += ["[Repeat]", "Type=%s" % _one_line(qs.repeat.get("Type", "0")),
            "Number=%s" % _one_line(qs.repeat.get("Number", "1"))]
    for k, v in qs.repeat.items():
        if k not in ("Type", "Number"):
            out.append("%s=%s" % (_one_line(k), _one_line(v)))
    out += ["[SetupUI]", "Type=%s" % _one_line(qs.setupui.get("Type", "2")),
            "QUI=%s" % _one_line(qs.setupui.get("QUI", ""))]
    for k, v in qs.setupui.items():
        if k not in ("Type", "QUI"):
            out.append("%s=%s" % (_one_line(k), _one_line(v)))
    relative = qs.extra_sections.get("Relative", "").strip("\n")
    out.append("[Relative]")
    out.append(relative if relative else "SetupOCXFile=")
    out.append("[Comment]")
    if qs.comment:
        # 原版格式：說明每行以「.」結尾、空行寫「.」（讀取時剝一層，
        # 使用者自己打的尾點因此可往返保留）
        out.extend((ln + ".") if ln else "."
                   for ln in qs.comment.split("\n"))
    out.append("")
    if qs.attachments:
        out += ["[Attachment]", _zip_b64(qs.attachments), "", ""]
    elif qs.extra_sections.get("Attachment"):
        out += ["[Attachment]", qs.extra_sections["Attachment"], "", ""]
    for sec in ("UIPackage", "RelativeFile"):
        if qs.extra_sections.get(sec):
            out += ["[%s]" % sec, qs.extra_sections[sec], "", ""]
    for sec, body in qs.extra_sections.items():
        if sec not in ("Relative", "UIPackage", "RelativeFile",
                       "Attachment"):
            out += ["[%s]" % sec, body, ""]
    out.append("[Script]")
    out.append(qs.script.rstrip("\n"))
    out.append("")
    data = _encode_text("\r\n".join(out))
    folder = os.path.dirname(os.path.abspath(path))
    os.makedirs(folder, exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)
    qs.path = str(path)
    return str(path)


# ---------------------------------------------------------------- UserVar
def _literal_value(text):
    """把 UserVar 預設值文字轉成 Python 值（數字/字串/布林）。"""
    text = text.strip()
    if len(text) >= 2 and text[0] == '"' and text[-1] == '"':
        return text[1:-1].replace('""', '"')
    if re.fullmatch(r"-?\d+", text):
        return int(text)
    # 清單7：UserVar 預設值 VBS 字面值形式原變字串
    # （&HFF 十六進、&O17 八進、1e3 科學記號、.5/5. 小數），
    # command.ini [UserVar] 默認值為 VBS 表達式。
    m = re.fullmatch(r"&[Hh]([0-9A-Fa-f]+)", text)
    if m:
        return int(m.group(1), 16)
    m = re.fullmatch(r"&[Oo]([0-7]+)", text)
    if m:
        return int(m.group(1), 8)
    if re.fullmatch(r"-?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?", text):
        return float(text)
    if text.lower() == "true":
        return True
    if text.lower() == "false":
        return False
    return text


def _split_outside_quotes(text, sep):
    """依 sep 切分，但引號內的 sep 不算（DropList 標籤可含 | 與 :）。"""
    parts, buf, in_str = [], [], False
    i = 0
    while i < len(text):
        ch = text[i]
        if in_str:
            buf.append(ch)
            if ch == '"':
                if i + 1 < len(text) and text[i + 1] == '"':
                    buf.append('"')
                    i += 1
                else:
                    in_str = False
        elif ch == '"':
            in_str = True
            buf.append(ch)
        elif ch == sep:
            parts.append("".join(buf))
            buf = []
        else:
            buf.append(ch)
        i += 1
    parts.append("".join(buf))
    return parts


def _desc_from_tail(tail):
    """UserVar 尾端說明：取第一個引號字串，忽略其後 // 註釋等雜訊。"""
    m = re.match(r'^"((?:[^"]|"")*)"', (tail or "").strip())
    return m.group(1).replace('""', '"') if m else ""


def _uservar_expr_value(text):
    """UserVar 預設運算式求值（數字/字串/布林 + - * / & 括號）。

    Step16C：原 parse_uservars 只取第一個字面值，UserVar n=1+2
    預設變 1、s="a" & "b" 變 "a"（引擎預先以此播種 globals，
    蓋掉 _parse_uservar 的完整運算式）。無法求值回傳原文。"""
    text = (text or "").strip()
    if not text:
        return ""
    tokens = []
    i = 0
    while i < len(text):
        ch = text[i]
        if ch in " \t":
            i += 1
        elif ch == '"':
            j = i + 1
            buf = []
            while j < len(text):
                if text[j] == '"':
                    if j + 1 < len(text) and text[j + 1] == '"':
                        buf.append('"')
                        j += 2
                        continue
                    break
                buf.append(text[j])
                j += 1
            if j >= len(text):
                return text
            tokens.append("".join(buf))
            i = j + 1
        elif ch.isdigit() or (ch == "." and i + 1 < len(text)
                              and text[i + 1].isdigit()):
            m = re.match(r"\d+(?:\.\d*)?|\.\d+", text[i:])
            num = m.group(0)
            tokens.append(float(num) if "." in num else int(num))
            i += len(num)
        elif ch in "+-*/&()":
            tokens.append(ch)
            i += 1
        elif text[i:i + 4].lower() == "true" and \
                not (i + 4 < len(text) and text[i + 4].isalnum()):
            tokens.append(True)
            i += 4
        elif text[i:i + 5].lower() == "false" and \
                not (i + 5 < len(text) and text[i + 5].isalnum()):
            tokens.append(False)
            i += 5
        else:
            return _literal_value(text)
    pos = [0]

    def peek():
        return tokens[pos[0]] if pos[0] < len(tokens) else None

    def take():
        tok = peek()
        pos[0] += 1
        return tok

    def parse_concat():
        value = parse_add()
        while peek() == "&":
            take()
            rhs = parse_add()
            value = _literal_str(value) + _literal_str(rhs)
        return value

    def parse_add():
        value = parse_mul()
        while peek() in ("+", "-"):
            op = take()
            rhs = parse_mul()
            if isinstance(value, str) and isinstance(rhs, str) and op == "+":
                value = value + rhs
            else:
                value = value + rhs if op == "+" else value - rhs
        return value

    def parse_mul():
        value = parse_atom()
        while peek() in ("*", "/"):
            op = take()
            rhs = parse_atom()
            value = value * rhs if op == "*" else value / rhs
        return value

    def parse_atom():
        tok = take()
        if tok == "(":
            value = parse_concat()
            if take() != ")":
                raise ValueError("paren")
            return value
        if tok == "-":
            return -parse_atom()
        if tok == "+":
            return parse_atom()
        if isinstance(tok, (int, float, str, bool)):
            return tok
        raise ValueError("atom")

    try:
        value = parse_concat()
        if pos[0] != len(tokens):
            return _literal_value(text)
        return value
    except Exception:
        return _literal_value(text)


def _literal_str(value):
    if isinstance(value, bool):
        return "True" if value else "False"
    return str(value)


def _split_uservar_statements(line):
    """一行多句（冒號分隔）切出各 UserVar 句（引號/大括號內冒號不切）。"""
    parts, buf, in_str, depth = [], [], False, 0
    i = 0
    while i < len(line):
        ch = line[i]
        if in_str:
            buf.append(ch)
            if ch == '"':
                if i + 1 < len(line) and line[i + 1] == '"':
                    buf.append('"')
                    i += 1
                else:
                    in_str = False
        elif ch == '"':
            in_str = True
            buf.append(ch)
        elif ch == "{":
            depth += 1
            buf.append(ch)
        elif ch == "}":
            depth -= 1
            buf.append(ch)
        elif ch == ":" and depth == 0 and \
                re.match(r"(?i)\s*UserVar\s", line[i + 1:]):
            parts.append("".join(buf).strip())
            buf = []
        else:
            buf.append(ch)
        i += 1
    parts.append("".join(buf).strip())
    return [p for p in parts if p]


def parse_uservars(code):
    """掃描腳本中的 UserVar 宣告。

    回傳 list[dict{name, default, desc, kind('value'|'droplist'),
                   options[(label, value)]}]
    DropList 寫法：UserVar Var1=DropList{"標籤":"值"|"標籤2":2}=1 "說明"
    （尾端 =索引 為預設選項，default 為該選項的值）
    """
    result = []
    if not code:
        return result
    for raw in code.replace("\r\n", "\n").split("\n"):
      for line in _split_uservar_statements(raw.strip()):
        m = re.match(r"(?i)UserVar\s+([^\s=]+)\s*=\s*(.*)$", line)
        if not m:
            continue
        name, rest = m.group(1), m.group(2).strip()
        if not re.match(r"[^\W\d]\w*$", name, re.UNICODE):
            # 清單14C：UserVar 變量名須為合法識別字（command.ini
            # [UserVar] 變量形式）；原 1a/a-b 等無效名照收，引擎
            # 播種成永遠讀不到的全域鍵。無效宣告比照無 = 寫法
            # 忽略（推定）；中文變量名仍合法。
            continue
        # 清單8：尾端 ' 註釋（VBS 註釋寫法）原被吞進預設值/說明，
        # 如 UserVar x=5 "說明" ' 註釋 預設變字串；引號外 ' 起切除。
        _in_q, _cut = False, -1
        for _i, _ch in enumerate(rest):
            if _in_q:
                if _ch == '"':
                    _in_q = False
            elif _ch == '"':
                _in_q = True
            elif _ch == "'":
                _cut = _i
                break
        if _cut >= 0:
            rest = rest[:_cut].strip()
        desc = ""
        kind = "value"
        options = []
        default = ""
        # Step14D：command.ini [UserVar] 下拉型格式/舉例用全形冒號
        # DropList{"選項0"："值0"|...}=2，範例 .Q 用半形冒號，兩者皆收。
        # 大括號以引號外配對找結尾，標籤/說明含 } 不誤切（舊貪婪 .* 會
        # 把說明裡的 } 也吞進選項）。
        dm = re.match(r"(?i)DropList\s*\{", rest)
        body = tail = None
        if dm:
            depth, in_str, i = 1, False, dm.end()
            while i < len(rest) and depth:
                ch = rest[i]
                if in_str:
                    if ch == '"':
                        if i + 1 < len(rest) and rest[i + 1] == '"':
                            i += 1
                        else:
                            in_str = False
                elif ch == '"':
                    in_str = True
                elif ch == "{":
                    depth += 1
                elif ch == "}":
                    depth -= 1
                i += 1
            if depth == 0:
                body, tail = rest[dm.end():i - 1], rest[i:].strip()
        if body is not None:
            kind = "droplist"
            for part in _split_outside_quotes(body, "|"):
                part = part.strip()
                if not part:
                    continue
                # 標籤:值 分隔半形/全形冒號皆可；取引號外最後一個冒號，
                # 標籤引號內的 :/： 原樣保留
                cut, in_q, j = -1, False, 0
                while j < len(part):
                    if in_q:
                        if part[j] == '"':
                            if j + 1 < len(part) and part[j + 1] == '"':
                                j += 1
                            else:
                                in_q = False
                    elif part[j] == '"':
                        in_q = True
                    elif part[j] in ":：":
                        cut = j
                    j += 1
                if cut >= 0:
                    label, value = part[:cut], part[cut + 1:]
                else:
                    label, value = part, part
                options.append((_literal_value(label.strip()),
                                _literal_value(value.strip())))
            # 清單14C：預設索引負值原不匹配，說明文字被吞且索引
            # 默默歸 0；現收負值夾回 0（command.ini 索引由 0 起，
            # 越界夾值為既有行為）並保留說明
            im = re.match(r"=\s*(-?\d+)\s*(.*)$", tail)
            idx = int(im.group(1)) if im else 0
            if not options:
                # 清單14C：DropList{} 空選項原產出無選項下拉變量
                # （預設空字串）；command.ini 下拉型須列選項，
                # 無效宣告忽略（推定）
                continue
            idx = max(0, min(idx, len(options) - 1))
            default = options[idx][1]
            desc = _desc_from_tail(im.group(2) if im else tail)
        else:
            # 值/運算式 + 可選的 "說明"：說明為尾端最後一個字串字面值，
            # 前面全部作預設運算式（Step16C，見 _uservar_expr_value）。
            vm = re.match(r'^(.*?)\s+("(?:[^"]|"")*")\s*(?://.*)?$',
                          rest)
            if vm and vm.group(1).strip():
                default = _uservar_expr_value(vm.group(1))
                desc = _desc_from_tail(vm.group(2))
            else:
                default = _uservar_expr_value(
                    re.sub(r"\s*//.*$", "", rest))
        result.append({"name": name, "default": default, "desc": desc,
                       "kind": kind, "options": options})
    return result


# ================================================================ Step14D
# 原版設定/說明檔正規解析（證據：evidence/original/QuickMacroPortable/
# qmacro.ini、annotation.xml、doc/command.ini、doc/syntax.xml、
# doc/whatsnew.txt，皆 Big5/CP950 位元組，annotation/syntax 宣告
# gb2312 不實）。主視窗/編輯器設定目前散在 按鍵精靈9.py / qm_editor.py
# / qm_tools.py / qm_help.py 且多用自創鍵名（qmacro_py.ini [General]
# stop_hotkey、[Tools]、[Annotation]…），本節提供原版鍵名的唯一真相
# 來源與純函數，供整合時接線；未接線前不宣稱 UI 行為已改變。

# ---------------------------------------------------------------- qmacro.ini
# 原版 qmacro.ini 全部 13 區段 39 鍵（原文順序/大小寫/值）。
# 注意 [SysHokey] 是原版拼字（少 t），不可「修正」成 SysHotkey，
# 否則與原版互讀失效。視窗位置值為該台機器狀態（編輯器最大化
# Left=-8/Top=-8 為 Windows 最大化邊框），僅作格式證據，整合時
# 應以使用者上次位置覆寫、不可把 1928x1048 當預設視窗大小硬套。
QMACRO_DEFAULTS = (
    ("BeginnerHelpShow", (("HelpShowState", "1"), ("NewShowState", "1"))),
    ("Upgrade", (("AutoCheck", "1"),)),
    ("ExternalProgramToolbar", (
        ("Name0", "記事本"), ("Path0", r"$WindowsPath\notepad.exe"),
        ("Name1", "計算器"), ("Path1", r"$SystemPath\calc.exe"),
        ("Name2", "畫圖"), ("Path2", r"$SystemPath\mspaint.exe"),
        ("Name3", "腳本對比"),
        ("Path3", r"$EXEPath\tools\Merge\bin\TortoiseMerge.exe"))),
    ("Position", (("Position0X", "358"), ("Position0Y", "230"),
                  ("Color0", "15921906"))),
    ("MacroEditor", (("ScriptLineRecomposeTips", "1"),)),
    ("CEditMacroMainFrameLastPos", (
        ("Maximize", "1"), ("Left", "-8"), ("Top", "-8"),
        ("Right", "1928"), ("Bottom", "1048"))),
    ("MacroAttach", (("MacroAttachViewMode", "0"),)),
    ("Backup", (("LastRevision", "5"),)),
    ("CQMacroMainFrameLastPos", (
        ("Maximize", "0"), ("Left", "705"), ("Top", "348"),
        ("Right", "1545"), ("Bottom", "948"))),
    ("MacroMgr", (("ActiveTab", "0"),)),
    ("General", (("EndHotkey", "123"), ("EndHotkeyMod", "0"))),
    ("SysHokey", (("StepInHotkey", "145"), ("StepInHotkeyMod", "0"),
                  ("StepOverHotkey", "145"), ("StepOverHotkeyMod", "4"))),
    ("CDialogLastPos", (
        ("Maximize", "0"), ("Left", "82"), ("Top", "359"),
        ("Right", "348"), ("Bottom", "859"))),
)
QMACRO_SECTIONS = tuple(name for name, _ in QMACRO_DEFAULTS)
# 附件檢視模式（MENU 256 四種：大圖示/小圖示/列表/詳細資訊）；
# 原版 MacroAttachViewMode=0 對應哪一種無直接證據，順序照編輯器
# 現行選單（推定，整合時以截圖核對）。
ATTACH_VIEW_MODES = ("大圖示", "小圖示", "列表", "詳細資訊")


def qmacro_defaults():
    """原版 qmacro.ini 預設值 {區段: {鍵: 值}}（深拷貝，可安全修改）。"""
    return {sec: dict(items) for sec, items in QMACRO_DEFAULTS}


def parse_qmacro_ini(data):
    """解析 qmacro.ini（bytes 或 str）→ {區段: {鍵: 值}}。

    保留區段/鍵原大小寫與出現順序、未知區段/鍵原樣保留；
    值不做 % 插值（路徑含 % 不炸）、不展開 $WindowsPath 等變數；
    無區段的鍵歸入 "" 區段；重複鍵後者勝（Windows INI 行為）。
    """
    text = decode_text(data) if isinstance(data, (bytes, bytearray)) \
        else (data or "")
    out, section = {}, ""
    for raw in text.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        line = raw.strip()
        if not line or line[0] in ";#":
            continue
        m = re.match(r"^\[([^\]]+)\]$", line)
        if m:
            section = m.group(1).strip()
            out.setdefault(section, {})
            continue
        if "=" in line:
            key, value = line.split("=", 1)
            out.setdefault(section, {})[key.strip()] = value.strip()
    return out


def dump_qmacro_ini(data, include_defaults=False):
    """{區段:{鍵:值}} → qmacro.ini 文字（CRLF，鍵名原大小寫）。

    include_defaults=True 時補齊原版 13 區段缺漏鍵（既有值不覆寫），
    區段順序照原版、未知區段殿後。
    """
    merged = {sec: dict(items) for sec, items in (data or {}).items()}
    if include_defaults:
        for sec, items in QMACRO_DEFAULTS:
            target = merged.setdefault(sec, {})
            for key, value in items:
                target.setdefault(key, value)
    order = [s for s in QMACRO_SECTIONS if s in merged]
    order += [s for s in merged if s not in QMACRO_SECTIONS and s]
    lines = []
    for sec in ([""] if "" in merged else []) + order:
        if sec:
            lines.append("[%s]" % sec)
        for key, value in merged.get(sec, {}).items():
            lines.append("%s=%s" % (key, value))
    return "\r\n".join(lines) + "\r\n"


def load_qmacro_ini(path):
    """讀 qmacro.ini 檔；不存在/讀不到回 {}（呼叫端自行套預設）。"""
    try:
        with open(path, "rb") as fh:
            return parse_qmacro_ini(fh.read())
    except OSError:
        return {}


# 清單18：設定只剩 qmacro.ini。復刻自創鍵放 QM9Python* 區段
# （原版讀到未知區段/鍵忽略，屬復刻追加）；與預設相同的值不寫入，
# 修剪後無任何非預設/未知內容時不產生檔案、既有檔案則刪除。
QMACRO_CUSTOM_SECTION = "QM9Python"
QMACRO_CUSTOM_PICKER_SECTION = "QM9PythonPicker"
QMACRO_CUSTOM_ANNOTATION_SECTION = "QM9PythonAnnotation"
QMACRO_CUSTOM_TOOLS_SECTION = "QM9PythonTools"
_QMACRO_PRUNE_DEFAULTS = {
    # 原版鍵（Position 存點與 ExternalProgramToolbar 工具清單是使用者
    # 資料、視窗位置是機器狀態，皆不以樣本值修剪）
    "BeginnerHelpShow": {"HelpShowState": "1", "NewShowState": "1"},
    "Upgrade": {"AutoCheck": "1"},
    "MacroEditor": {"ScriptLineRecomposeTips": "1",
                    "BlankLineAutoDel": "0",
                    "BlankLineAutoDelTips": "1",
                    "ScriptLineRecomposeOpen": "0",
                    "TempBackupMacroFileInterval": "0",
                    "ExportCommentsFile": "0",
                    "TextViewFont": "Consolas,11,0"},
    "MacroAttach": {"MacroAttachViewMode": "0"},
    "Backup": {"LastRevision": "5", "CreateBackupMacroFile": "0",
               "MacroBackupFolder": "", "MacroBackupTime": "0",
               "LastMacroBackupTime": ""},
    "MacroMgr": {"ActiveTab": "0"},
    "General": {"EndHotkey": "123", "EndHotkeyMod": "0",
                "HotkeyMode": "0", "HotkeyBeep": "1",
                "ProcessPriority": "2", "SystemLog": "0"},
    "SysHokey": {"StepInHotkey": "145", "StepInHotkeyMod": "0",
                 "StepOverHotkey": "145", "StepOverHotkeyMod": "4",
                 # 清單37C 新版 qmacro.ini 預填值（沒改不寫入）
                 "EnableAll": "393338", "DisableAll": "393337"},
    # 清單37C 新版 qmacro.ini 新增區段（值照新版隨附 ini）
    "MacroGuide": {"IsHideGuide": "0"},
    "PatchUpdate": {"PatchCheck": "0"},
    "ToolBarPublishActionID": {"PublishActionID": "1"},
    "EditScriptViewCodeColors": {
        "EditScriptViewCodeColorType0": "000000",
        "EditScriptViewCodeColorType1": "0000FF",
        "EditScriptViewCodeColorType2": "008000",
        "EditScriptViewCodeColorType3": "808080",
        "EditScriptViewCodeColorType4": "316AC5",
        "EditScriptViewCodeColorType5": "FFFFFF"},
    "EditWndStatus": {"DisableMacroEditPrompt": "0",
                      "DisableMacroSourcePrompt": "0",
                      "CurrentViewTab": "0", "LeftHelperTab": "0",
                      "MacroInfoAutoHide": "0",
                      "CommandAutoHide": "0"},
    "Debug": {"LastWatchVarList": ""},
    "MacroViewSentenceColors": {
        "SentenceColorType0": "FF0000", "SentenceColorType1": "008000",
        "SentenceColorType2": "FF00FF", "SentenceColorType3": "0000FF",
        "SentenceColorType4": "000000", "SentenceColorType5": "FF0000",
        "SentenceColorType6": "A000A0", "SentenceColorType7": "0000FF",
        "SentenceColorType8": "0000FF", "SentenceColorType9": "A000A0",
        "SentenceColorType10": "A000A0",
        "SentenceColorType11": "0066FF",
        "SentenceColorType12": "FFFFFF"},
    QMACRO_CUSTOM_SECTION: {
        "minimize_on_run": "0", "show_guide": "1", "script_dir": "",
        "new_script_no_dialog": "0", "minimize_to_tray": "1",
        "autostart": "0", "startup_hide": "0", "default_run_once": "0", "theme": "blue",
        "editor_autocomplete": "1", "all_stop_hotkey": "0",
        "all_stop_hotkey_mod": "0", "enable_all_hotkey": "0",
        "enable_all_hotkey_mod": "0", "disable_all_hotkey": "0",
        "disable_all_hotkey_mod": "0", "editor_help_dismissed": "0",
        "login_user": "", "login_server": "", "login_auto": "0",
        "login_remember": "0", "sound_tip": "1",
        "editor_strip_blank": "0"},
    QMACRO_CUSTOM_PICKER_SECTION: {
        "picker_topmost": "0", "picker_offset_enabled": "0",
        "picker_offset": "0", "picker_enhance_color": "0",
        "picker_show_tip": "1", "picker_main_topmost": "0",
        "picker_magnifier_topmost": "0", "picker_capture_cursor": "0",
        "picker_capture_sound": "0", "picker_hotkey_point_vk": "0",
        "picker_hotkey_point_mod": "0",
        "picker_hotkey_multi_vk": "49", "picker_hotkey_multi_mod": "2",
        "picker_hotkey_handle_vk": "119",
        "picker_hotkey_handle_mod": "0",
        "picker_hotkey_nudge_vk": "0",
        "picker_hotkey_nudge_mod": "0"},
}


def _qmacro_value_is_default(value, default):
    text, want = str(value).strip(), str(default).strip()
    if text.lower() == want.lower():
        return True
    try:
        return float(text) == float(want)
    except (TypeError, ValueError):
        return False


def prune_qmacro_data(data):
    """移除與預設相同的已知鍵與空區段；未知鍵/區段原樣保留。

    清單25：[ExternalProgramToolbar] 空區段不保留——工具刪光即
    移除區段紀錄，回到一開始空白、不紀錄狀態（使用者原版實測
    指示；不再預填 STRING 62089 四工具，故無復活問題）。
    """
    defaults = {sec.lower(): {k.lower(): v for k, v in items.items()}
                for sec, items in _QMACRO_PRUNE_DEFAULTS.items()}
    out = {}
    for sec, items in (data or {}).items():
        kept = {}
        sec_defaults = defaults.get(str(sec).lower(), {})
        for key, value in (items or {}).items():
            default = sec_defaults.get(str(key).lower())
            if default is not None and \
                    _qmacro_value_is_default(value, default):
                continue
            kept[key] = value
        if kept:
            out[sec] = kept
    return out


def save_qmacro_ini(path, data, include_defaults=False):
    """寫 qmacro.ini（CP950 優先，無法編碼時整檔 UTF-8）。

    清單18 懶寫入：先修剪預設值；修剪後為空則不產生檔案（既有
    檔案刪除，回到全預設狀態）；內容與既有檔案相同則不重寫。
    中文路徑 CP950 可編碼者以 CP950 存（原版可讀）；含 CP950 外
    字元時整檔改 UTF-8，原版鍵名/數值仍完整，中文值原版可能
    亂碼、本復刻版讀回正確。
    """
    if include_defaults:
        merged = {sec: dict(items)
                  for sec, items in (data or {}).items()}
        for sec, items in QMACRO_DEFAULTS:
            merged.setdefault(sec, {})
            for key, value in items:
                merged[sec].setdefault(key, value)
        data = merged
    pruned = prune_qmacro_data(data)
    if not pruned:
        try:
            os.remove(path)
        except FileNotFoundError:
            pass
        return str(path)
    if os.path.isfile(path) and load_qmacro_ini(path) == pruned:
        return str(path)
    folder = os.path.dirname(os.path.abspath(path))
    os.makedirs(folder, exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(_encode_text(dump_qmacro_ini(pruned)))
    return str(path)


def migrate_legacy_qmacro_py(qmacro_path):
    """舊 qmacro_py.ini 合併進 qmacro.ini 後刪除舊檔。

    qmacro.ini 既有鍵優先；舊 [General]/[Picker]/[Annotation]/[Tools]
    分別改放 QM9Python* 區段，其他區段原名補入。合併後全預設則
    不產生 qmacro.ini。回傳 (有無舊檔, 錯誤訊息或 "")；失敗不刪
    舊檔、不擋啟動，由呼叫端提示。
    """
    folder = os.path.dirname(os.path.abspath(qmacro_path))
    legacy_path = os.path.join(folder, "qmacro_py.ini")
    if not os.path.isfile(legacy_path):
        return False, ""
    try:
        legacy = load_qmacro_ini(legacy_path)
        data = load_qmacro_ini(qmacro_path) \
            if os.path.isfile(qmacro_path) else {}
        section_map = {"general": QMACRO_CUSTOM_SECTION,
                       "picker": QMACRO_CUSTOM_PICKER_SECTION,
                       "annotation": QMACRO_CUSTOM_ANNOTATION_SECTION,
                       "tools": QMACRO_CUSTOM_TOOLS_SECTION}
        existing = {(str(sec).lower(), str(key).lower())
                    for sec, items in data.items()
                    for key in (items or {})}
        for sec, items in legacy.items():
            target = section_map.get(str(sec).lower(), sec)
            for key, value in (items or {}).items():
                if (str(target).lower(), str(key).lower()) in existing:
                    continue
                data.setdefault(target, {})[key] = value
                existing.add((str(target).lower(), str(key).lower()))
        save_qmacro_ini(qmacro_path, data)
    except Exception as exc:
        return True, "舊設定檔 qmacro_py.ini 合併失敗：%s" % exc
    try:
        os.remove(legacy_path)
    except OSError as exc:
        return True, ("舊設定已合併至 qmacro.ini，但刪除 "
                      "qmacro_py.ini 失敗：%s" % exc)
    return True, ""


def qmacro_get(data, section, key, default=""):
    """大小寫不敏感取鍵（原版鍵名大小寫仍以 QMACRO_DEFAULTS 為準）。"""
    for sec, items in (data or {}).items():
        if sec.lower() == section.lower():
            for k, v in items.items():
                if k.lower() == key.lower():
                    return v
    return default


def qmacro_get_int(data, section, key, default=0):
    try:
        return int(float(qmacro_get(data, section, key, "")))
    except (TypeError, ValueError):
        return default


def qmacro_get_bool(data, section, key, default=False):
    raw = str(qmacro_get(data, section, key, "")).strip().lower()
    if raw in ("1", "true", "yes", "on"):
        return True
    if raw in ("0", "false", "no", "off"):
        return False
    return default


def expand_qmacro_path(path, exe_dir="", windows_dir="", system_dir=""):
    """展開 ExternalProgramToolbar 路徑變數 $EXEPath/$WindowsPath/
    $SystemPath（原版 Path0..3 用法）。未給目錄時保留變數原文，
    不編造路徑；大小寫不敏感。"""
    out = str(path or "")
    for var, folder in (("EXEPath", exe_dir), ("WindowsPath", windows_dir),
                        ("SystemPath", system_dir)):
        if folder:
            out = re.sub(r"\$" + var + r"\b",
                         lambda _m, f=folder.rstrip("\\/"): f, out,
                         flags=re.I)
    return out


def qmacro_external_tools(data, exe_dir="", windows_dir="", system_dir=""):
    """[ExternalProgramToolbar] Name{i}/Path{i} → [(名稱, 路徑)]，
    依序號連續讀取（缺號即停，同主視窗自訂工具讀法）；清單25：
    無區段/無工具回空清單（一開始空白、不預填 STRING 62089
    四工具、不寫 ini 紀錄；既有 ini 工具照讀）。"""
    tools, index = [], 0
    while True:
        name = qmacro_get(data, "ExternalProgramToolbar",
                          "Name%d" % index, None)
        if name is None:
            break
        tools.append((name, expand_qmacro_path(
            qmacro_get(data, "ExternalProgramToolbar",
                       "Path%d" % index, ""),
            exe_dir, windows_dir, system_dir)))
        index += 1
    return tools


def qmacro_window_rect(data, section):
    """視窗位置區段 → dict(maximize,left,top,right,bottom,width,
    height)；缺鍵/尺寸不合理（Right<=Left 等）回 None。
    適用 CEditMacroMainFrameLastPos/CQMacroMainFrameLastPos/
    CDialogLastPos 三區段（格式相同）。"""
    vals = {}
    for key in ("Maximize", "Left", "Top", "Right", "Bottom"):
        raw = qmacro_get(data, section, key, None)
        if raw is None:
            return None
        try:
            vals[key.lower()] = int(float(raw))
        except (TypeError, ValueError):
            return None
    if vals["right"] <= vals["left"] or vals["bottom"] <= vals["top"]:
        return None
    vals["maximize"] = bool(vals["maximize"])
    vals["width"] = vals["right"] - vals["left"]
    vals["height"] = vals["bottom"] - vals["top"]
    return vals


def qmacro_hotkeys(data):
    """原版三組系統熱鍵 → {end/step_in/step_over: (vk, mod, 顯示名)}。
    證據：[General] EndHotkey=123(F12)/Mod=0；
    [SysHokey] StepIn=145(ScrollLock)/Mod=0、
    StepOver=145/Mod=4。缺鍵套原版預設；明寫 0＝無熱鍵保留
    （不被預設覆蓋）；非法值退預設、mod 遮罩（清單9）。
    [SysHotkey] 為常見誤拼，僅在原版 [SysHokey] 缺鍵時作 fallback
    讀取（推定寬容，寫回仍用原版拼字）。"""
    defaults = qmacro_defaults()
    spec = (("end", "General", "EndHotkey"),
            ("step_in", "SysHokey", "StepInHotkey"),
            ("step_over", "SysHokey", "StepOverHotkey"))
    out = {}
    for name, section, key in spec:
        raw_vk = qmacro_get(data, section, key, None)
        raw_mod = qmacro_get(data, section, key + "Mod", None)
        if raw_vk is None and section == "SysHokey":
            raw_vk = qmacro_get(data, "SysHotkey", key, None)
            raw_mod = qmacro_get(data, "SysHotkey", key + "Mod", raw_mod)
        if raw_vk is None:
            raw_vk = defaults[section][key]
        if raw_mod is None:
            raw_mod = defaults[section][key + "Mod"]
        vk, mod = normalize_hotkey(raw_vk, raw_mod)
        if vk == 0 and str(raw_vk).strip() not in ("0", "0.0", ""):
            # 非法值（abc/負數/越界）退原版預設，不靜默變無熱鍵
            vk, mod = normalize_hotkey(defaults[section][key], raw_mod)
        out[name] = (vk, mod, hotkey_name(vk, mod))
    # 清單37C 新版 [SysHokey] EnableAll/DisableAll（打包值，
    # 預填 393338/393337，編碼推定見 pack_sys_hotkey）；
    # 缺鍵套新版預填、明寫 0＝無熱鍵。
    for name, key, packed in (("enable_all", "EnableAll", 393338),
                              ("disable_all", "DisableAll", 393337)):
        raw = qmacro_get(data, "SysHokey", key, None)
        if raw is None:
            raw = qmacro_get(data, "SysHotkey", key, None)
        vk, mod = unpack_sys_hotkey(packed if raw is None else raw)
        out[name] = (vk, mod, hotkey_name(vk, mod))
    return out

def qmacro_state(data):
    """qmacro.ini 其餘狀態鍵一次取齊（缺鍵套原版值、越界夾限）：
    新手幫助/新功能顯示、自動檢查升級、腳本行重組提示、
    附件檢視模式(0-3)、備份 LastRevision、主視窗 ActiveTab、
    抓抓儲存點 Position0。"""
    d = qmacro_defaults()
    def _int(sec, key):
        return qmacro_get_int(data, sec, key, int(d[sec][key]))
    def _bool(sec, key):
        return qmacro_get_bool(data, sec, key, d[sec][key] == "1")
    view = max(0, min(_int("MacroAttach", "MacroAttachViewMode"),
                      len(ATTACH_VIEW_MODES) - 1))
    return {
        "help_show": _bool("BeginnerHelpShow", "HelpShowState"),
        "new_show": _bool("BeginnerHelpShow", "NewShowState"),
        "auto_check_upgrade": _bool("Upgrade", "AutoCheck"),
        "script_line_recompose_tips":
            _bool("MacroEditor", "ScriptLineRecomposeTips"),
        "attach_view_mode": view,
        "attach_view_name": ATTACH_VIEW_MODES[view],
        "backup_last_revision": _int("Backup", "LastRevision"),
        "active_tab": max(0, _int("MacroMgr", "ActiveTab")),
        "position0": (_int("Position", "Position0X"),
                      _int("Position", "Position0Y"),
                      _int("Position", "Color0")),
    }


# ---------------------------------------------------------------- annotation.xml
# 原版九色（color/tag 原文順序）；前三為推薦色（變量/常量/過程），
# 後六自定義。編輯器批註高亮色票照此；qm_tools.ANNOTATION_COLORS
# 為同表副本，整合時應改 import 本表避免雙份漂移。
ANNOTATION_COLORS = (
    ("變量（推薦顏色）", "#ff00ff"), ("常量（推薦顏色）", "#ffaa00"),
    ("過程（推薦顏色）", "#0066ff"), ("自定義1", "#007777"),
    ("自定義2", "#770077"), ("自定義3", "#777700"),
    ("自定義4", "#55aa55"), ("自定義5", "#aa5555"),
    ("自定義6", "#5555aa"),
)


def parse_annotation_xml(data):
    """解析 annotation.xml（bytes/str）→ [(tag, #rrggbb)]。

    比 qm_tools.load_annotation_colors 的正規式寬容：屬性順序可換、
    單/雙引號、color 可帶 #、非自閉合標籤、XML entity 還原；
    無效 color 的 item 略過；同 tag 重複保留第一個。
    解析不到任何 item 回原版九色（同既有退路行為）。
    """
    text = decode_text(data) if isinstance(data, (bytes, bytearray)) \
        else (data or "")
    items, seen = [], set()
    for tag_match in re.finditer(r"<item\b([^>]*)>", text, re.I):
        attrs = {}
        for am in re.finditer(r"""(\w+)\s*=\s*(?:"([^"]*)"|'([^']*)')""",
                              tag_match.group(1)):
            attrs[am.group(1).lower()] = \
                am.group(2) if am.group(2) is not None else am.group(3)
        color = (attrs.get("color") or "").strip().lstrip("#").lower()
        tag = (attrs.get("tag") or "").strip()
        tag = (tag.replace("&quot;", '"').replace("&apos;", "'")
               .replace("&lt;", "<").replace("&gt;", ">")
               .replace("&amp;", "&"))
        if not re.fullmatch(r"[0-9a-f]{6}", color) or not tag \
                or tag in seen:
            continue
        seen.add(tag)
        items.append((tag, "#" + color))
    return items or list(ANNOTATION_COLORS)


def load_annotation_colors(path=None):
    """讀 annotation.xml 檔；無檔/失敗回原版九色（介面同 qm_tools 版，
    供編輯器改 import 時無痛替換）。"""
    if path and os.path.isfile(path):
        try:
            with open(path, "rb") as fh:
                return parse_annotation_xml(fh.read())
        except OSError:
            pass
    return list(ANNOTATION_COLORS)


def dump_annotation_xml(colors):
    """[(tag,#rrggbb)] → annotation.xml 文字（照原版結構/縮排，
    color 不帶 #；tag 做 XML 跳脫）。"""
    lines = ['<?xml version="1.0" encoding="gb2312"?>', "<Annotation>",
             "\t<Colors>"]
    for tag, color in colors:
        safe = (str(tag).replace("&", "&amp;").replace("<", "&lt;")
                .replace(">", "&gt;").replace('"', "&quot;"))
        lines.append('\t\t<item color="%s" tag="%s"/>'
                     % (str(color).lstrip("#").lower(), safe))
    lines += ["\t</Colors>", "</Annotation>"]
    return "\r\n".join(lines) + "\r\n"


def annotation_spans(code, annotations):
    """批註高亮區間 [(start, end, color)]：annotations 為
    {內容: #rrggbb}。與編輯器現行 _apply_annotations 差異：
    英文/數字內容只比對完整詞（前後非 [A-Za-z0-9_]），避免批註
    「Var」把「Variable」半截上色；中文內容照子字串（whatsnew
    8.11 批注中文名）；字串/註釋內的出現不算（syntax.xml BLOCKS
    優先）。長內容優先、區間不重疊。"""
    if not code or not annotations:
        return []
    blocked = [(s, e) for s, e, kind in highlight_spans(code)
               if kind in ("string", "comment")]
    spans = []
    for content, color in sorted(annotations.items(),
                                 key=lambda kv: -len(kv[0])):
        if not content:
            continue
        start = 0
        while True:
            pos = code.find(content, start)
            if pos < 0:
                break
            end = pos + len(content)
            start = end
            if re.fullmatch(r"[A-Za-z0-9_]+", content):
                before = code[pos - 1] if pos else ""
                after = code[end] if end < len(code) else ""
                if re.match(r"[A-Za-z0-9_]", before or " ") or \
                        re.match(r"[A-Za-z0-9_]", after or " "):
                    continue
            if any(pos < be and end > bs for bs, be in
                   blocked + [(s, e) for s, e, _c in spans]):
                continue
            spans.append((pos, end, color))
    return sorted(spans)


# ---------------------------------------------------------------- syntax.xml
# doc/syntax.xml 原文設定（OPTIONS/COLOR_DATA/OUTLINE_DATA/HYPERLINKS）。
# WordDelimeters 原文以 LT/GT/AMP 佔位 <>&（XML 跳脫替代寫法）；
# 編輯器現行字串色 #c00000、註釋色 #008000 與原文 darkgray/
# darkgreen 不符，整合時照 SYNTAX_COLORS 改（見清單4_D）。
SYNTAX_COLORS = {"keyword": "#0000ff",      # <KEYWORDS><Color>0000ff
                 "string": "#a9a9a9",       # darkgray
                 "comment": "#006400"}      # darkgreen
SYNTAX_WORD_DELIMITERS = " \t\n,/?<>;.:\"'{[}]~`%^&*()-+=!"
SYNTAX_SPECIAL_DELIMITERS = ";.{}\n"
SYNTAX_INTELLISENSE_CHARS = "."
SYNTAX_HYPERLINK_PREFIXES = ("http://", "ftp://", "mailto:", "file://",
                             "telnet://", "gopher://")
# OUTLINE_DATA 折疊區塊（Start, End, ReplaceString)；Exit X 五項
# Ignore=True 不成區塊。IgnoreOneLineBlocks=False、WholeWords=True、
# CaseSensitive=False、IncludeSpaceLines=True。
SYNTAX_OUTLINE_BLOCKS = (
    ("While", "Wend", "While..."), ("For", "Next", "For..."),
    ("With", "End With", "With..."), ("Sub", "End Sub", None),
    ("Function", "End Function", None), ("Event", "End Event", None),
    ("Do", "Loop", "Do...Loop"), ("VBSBegin", "VBSEnd", "VBSBegin...VBSEnd"),
)
SYNTAX_OUTLINE_IGNORE = ("Exit For", "Exit Do", "Exit Sub",
                         "Exit Function", "Exit Event")
# command.ini 有節、syntax.xml <KEYWORDS> 無的四字（編輯器額外關鍵字
# 現只補 Randomize/Preserve，缺 UBound/Replace 高亮與補全）。
COMMAND_ONLY_KEYWORDS = ("Preserve", "UBound", "Randomize", "Replace")


def highlight_spans(code, keywords=()):
    """依 syntax.xml COLOR_DATA 切高亮區間 [(start,end,kind)]，
    kind=keyword/string/comment/hyperlink，區間不重疊、依位置排序。

    BLOCKS 優先序照原文：字串 "..."（"" 為跳脫引號）、多行註釋
    /*...*/（WholeText=true，可跨行；whatsnew 9.10 新增）、
    // 與 ' 行註釋。關鍵字 CaseSensitive=False、完整詞比對
    （中文識別字不誤切）。hyperlink 照 HYPERLINKS 六前綴，
    字串/註釋內不另標。keywords 由呼叫端傳入（qm_engine.
    SYNTAX_KEYWORDS，避免 qm_script 反向 import 引擎造成循環）。
    """
    if not code:
        return []
    kw = {str(w).lower() for w in keywords}
    spans, i, n = [], 0, len(code)
    while i < n:
        if code.startswith("/*", i):
            end = code.find("*/", i + 2)
            end = n if end < 0 else end + 2
            spans.append((i, end, "comment"))
            i = end
        elif code.startswith("//", i) or code[i] == "'":
            end = code.find("\n", i)
            end = n if end < 0 else end
            spans.append((i, end, "comment"))
            i = end
        elif code[i] == '"':
            j = i + 1
            while j < n and code[j] != "\n":
                if code[j] == '"':
                    if j + 1 < n and code[j + 1] == '"':
                        j += 2
                        continue
                    j += 1
                    break
                j += 1
            spans.append((i, j, "string"))
            i = j
        else:
            link = None
            for prefix in SYNTAX_HYPERLINK_PREFIXES:
                if code[i:i + len(prefix)].lower() == prefix:
                    m = re.match(r"[^\s\"'<>]+", code[i:])
                    link = i + len(m.group(0)) if m else i
                    break
            if link:
                spans.append((i, link, "hyperlink"))
                i = link
                continue
            m = re.match(r"[A-Za-z_][A-Za-z0-9_]*", code[i:])
            if m:
                word = m.group(0)
                if word.lower() in kw:
                    spans.append((i, i + len(word), "keyword"))
                i += len(word)
            else:
                i += 1
    return spans


def outline_blocks(code):
    """依 syntax.xml OUTLINE_DATA 找折疊區塊
    [(start_line, end_line, label)]（1-based，含起訖行）。

    支援巢狀（堆疊配對）；Exit X 為 Ignore 不開/關區塊；
    字串/註釋內的關鍵字不算；While/For/With/Do/VBSBegin 為
    編輯器現行 _fold_starts 缺漏（只折 Sub/Function/Event）。
    未配對的起始不回傳。"""
    if not code:
        return []
    lines = code.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    # 遮罩字串/註釋內容（保留長度與換行）避免誤判區塊邊界
    masked = list(code.replace("\r\n", "\n").replace("\r", "\n"))
    for s, e, kind in highlight_spans(code):
        if kind in ("string", "comment"):
            for pos in range(s, min(e, len(masked))):
                if masked[pos] != "\n":
                    masked[pos] = " "
    masked_lines = "".join(masked).split("\n")
    starts = {s.lower(): (s, e, label)
              for s, e, label in SYNTAX_OUTLINE_BLOCKS}
    ends = {e.lower(): s for s, e, _label in SYNTAX_OUTLINE_BLOCKS}
    stack, out = [], []
    for lineno, line in enumerate(masked_lines, 1):
        text = re.sub(r"\s+", " ", line.strip().lower())
        if any(text == ig.lower() or text.startswith(ig.lower() + " ")
               for ig in SYNTAX_OUTLINE_IGNORE):
            continue
        first = text.split(" ")[0] if text else ""
        # 結束詞優先（End Sub/Next/Wend/Loop/VBSEnd…）
        end_key = None
        for key in sorted(ends, key=len, reverse=True):
            if text == key or text.startswith(key + " "):
                end_key = key
                break
        if end_key and stack and \
                stack[-1][1].lower() == ends[end_key].lower():
            start_line, _name, label = stack.pop()
            if lineno > start_line:
                out.append((start_line, lineno,
                            label or lines[start_line - 1].strip()))
            continue
        if first in starts:
            name, _end, label = starts[first]
            # Do While/Do Until、For Each 皆以首詞開區塊（command.ini
            # [Do]/[For] 格式）；單行 If…Then 不在 OUTLINE 表內不折。
            stack.append((lineno, name, label))
    return sorted(out)


# ---------------------------------------------------------------- command.ini
def parse_command_ini(data):
    """解析 doc/command.ini（122 節）→ {節名: {format, explain,
    example, remark, body}}。104 節有「格式：」行（共 105 行，
    [UserVar] 標準型/下拉型各一）、18 節無
    （End If/Exit Do/Preserve/UBound/True/False/Randomize/Replace/
    Beep/DimEnv 等，format 回 ""）；多行格式（如 IfColor/Select）
    收至「解釋：」前。節名保留原文（含 "End If" 空格）。"""
    text = decode_text(data) if isinstance(data, (bytes, bytearray)) \
        else (data or "")
    out, name, buf = {}, None, []
    def flush():
        if name is None:
            return
        body = "\n".join(buf).strip("\n")
        fields = {"format": "", "explain": "", "example": "",
                  "remark": "", "body": body.strip()}
        current = None
        for line in body.split("\n"):
            m = re.match(r"^(格式|解釋|舉例|備註)：(.*)$", line.strip())
            if m:
                current = {"格式": "format", "解釋": "explain",
                           "舉例": "example", "備註": "remark"}[m.group(1)]
                # [UserVar] 有標準型/下拉型兩段「格式：+解釋：+舉例：」，
                # 後段串接保留，不可覆寫前段
                if fields[current] and m.group(2).strip():
                    fields[current] += "\n" + m.group(2).strip()
                elif m.group(2).strip():
                    fields[current] = m.group(2).strip()
            elif current and line.strip():
                fields[current] = (fields[current] + "\n"
                                   + line.strip()).strip()
        out[name] = fields
    for raw in text.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        m = re.match(r"^\[(.+)\]\s*$", raw.strip())
        if m:
            flush()
            name, buf = m.group(1).strip(), []
        elif name is not None:
            buf.append(raw.rstrip())
    flush()
    return out


# ---------------------------------------------------------------- whatsnew.txt
WHATSNEW_LATEST = ("9.51.11790", "2013.02.26")  # 首條版本/日期


def parse_whatsnew(data):
    """解析 doc/whatsnew.txt → [{version, date, sections:
    {分類: [條目…]}}]（10 版，9.51.11790→8.00.6874）。
    條目去除「|-- 」前綴原文保留；「特別提示」尾段不屬任何版本。"""
    text = decode_text(data) if isinstance(data, (bytes, bytearray)) \
        else (data or "")
    versions, current, section = [], None, ""
    for raw in text.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        line = raw.strip()
        m = re.match(r"^(\d+\.\d+\.\d+)版\s+(\d{4}\.\d{2}\.\d{2})$", line)
        if m:
            current = {"version": m.group(1), "date": m.group(2),
                       "sections": {}}
            versions.append(current)
            section = ""
            continue
        if current is None:
            continue
        if line.startswith("\\"):
            section = line.lstrip("\\").strip()
            current["sections"].setdefault(section, [])
        elif line.startswith("|--"):
            current["sections"].setdefault(section, []).append(
                line[3:].strip())
        elif line.startswith("特別提示"):
            current = None
    return versions
