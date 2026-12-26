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
import io
import os
import re
import uuid
import zipfile
from dataclasses import dataclass, field

__all__ = [
    "QScript", "load_q", "save_q", "new_script", "decode_text",
    "parse_uservars", "hotkey_name", "vk_name", "KEY_NAMES", "parse_key",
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
    "NUM0": 96, "NUM1": 97, "NUM2": 98, "NUM3": 99, "NUM4": 100,
    "NUM5": 101, "NUM6": 102, "NUM7": 103, "NUM8": 104, "NUM9": 105,
    "NUMPAD0": 96, "NUMPAD1": 97, "NUMPAD2": 98, "NUMPAD3": 99,
    "NUMPAD4": 100, "NUMPAD5": 101, "NUMPAD6": 102, "NUMPAD7": 103,
    "NUMPAD8": 104, "NUMPAD9": 105,
    "MULTIPLY": 106, "ADD": 107, "SUBTRACT": 109, "DECIMAL": 110,
    "DIVIDE": 111, "NUMLOCK": 144, "SCROLLLOCK": 145,
    "SELECT": 41, "EXECUTE": 43, "HELP": 47, "SCROLL": 145,
    "PRTSC": 44, "LSHIFT": 160, "RSHIFT": 161, "LCTRL": 162, "RCTRL": 163,
    "LALT": 164, "RALT": 165,
    ";": 186, "=": 187, ",": 188, "-": 189, ".": 190, "/": 191,
    "`": 192, "[": 219, "\\": 220, "]": 221, "'": 222,
})
# 滑鼠熱鍵碼（MENU 209 順序，與 qm_tools.MOUSE_HOTKEYS 一致）
_MOUSE_HOTKEY_NAMES = {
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
            221: "]", 222: "'"}


def vk_name(vk):
    """虛擬鍵碼 → 顯示名稱，如 121→'F10'、65→'A'、0→'無'。"""
    try:
        vk = int(vk)
    except (TypeError, ValueError):
        return str(vk)
    if vk == 0:
        return "無"
    if vk in _MOUSE_HOTKEY_NAMES:      # 範例「鼠標熱鍵功能.Q」32771=左鍵雙擊
        return _MOUSE_HOTKEY_NAMES[vk]
    if 112 <= vk <= 135:
        return "F%d" % (vk - 111)
    if vk in _DISPLAY:
        return _DISPLAY[vk]
    if 48 <= vk <= 57 or 65 <= vk <= 90:
        return chr(vk)
    if 96 <= vk <= 105:
        return "Num%d" % (vk - 96)
    return "鍵碼%d" % vk


def parse_key(value):
    """把 KeyPress 的參數（數字或 "Enter"/"A" 等字串鍵名）轉成虛擬鍵碼。"""
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, (int, float)):
        return int(value)
    s = str(value).strip()
    if s.lstrip("-").isdigit():
        return int(s)
    key = s.upper().replace(" ", "")
    if key in KEY_NAMES:
        return KEY_NAMES[key]
    if len(s) == 1:
        return KEY_NAMES.get(s.upper(), ord(s.upper()))
    raise ValueError("不認識的鍵名：%s" % value)


def hotkey_name(vk, mod=0):
    """熱鍵顯示字串。mod 位元：1=Alt、2=Ctrl、4=Shift（依範例推定）。"""
    try:
        vk, mod = int(vk), int(mod)
    except (TypeError, ValueError):
        return "無"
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


def decode_text(data):
    """bytes → str：UTF-8（含 BOM）優先，CP950/GBK 以常用字評分擇一。

    Step12F：原版範例為 CP950（Big5 擴充，含 ═ F9F9 等造字區）：
    「按順序輸出數字序列號.Q」Big5 解出 275 個 �、CP950 嚴格解碼
    0 個；lib/鍵盤.qml 同理。故 Big5 改 CP950（其超集），GBK 退路保留。
    """
    if isinstance(data, str):
        return data
    if data.startswith(b"\xef\xbb\xbf"):
        return data.decode("utf-8-sig", errors="replace")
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

    def _hotkey(self, name):
        try:
            return int(float(self.general.get(name, 0) or 0))
        except (TypeError, ValueError):
            return 0

    @property
    def begin_hotkey(self):
        return self._hotkey("BeginHotkey")

    @property
    def begin_hotkey_mod(self):
        return self._hotkey("BeginHotkeyMod")

    @property
    def pause_hotkey(self):
        return self._hotkey("PauseHotkey")

    @property
    def pause_hotkey_mod(self):
        return self._hotkey("PauseHotkeyMod")

    @property
    def stop_hotkey(self):
        return self._hotkey("StopHotkey")

    @property
    def stop_hotkey_mod(self):
        return self._hotkey("StopHotkeyMod")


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
                    out[os.path.basename(info.filename)] = zf.read(info.filename)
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
                    target[k.strip()] = v.strip()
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
            qs.attachments.update(files)
        else:
            # UIPackage / RelativeFile：原文 base64 保留，存檔時原樣寫回
            qs.extra_sections[{"uipackage": "UIPackage",
                               "relativefile": "RelativeFile"}[sec]] = "".join(chunks)
            if sec == "relativefile":
                qs.attachments.update(files)
    for sec, chunks in extra_buf.items():
        qs.extra_sections[sec] = "\n".join(chunks).strip("\n")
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
    out = ["[General]"]
    keys = [k for k, _ in _GENERAL_DEFAULTS]
    for k in keys:
        out.append("%s=%s" % (k, qs.general.get(k, "")))
    for k, v in qs.general.items():
        if k not in keys:
            out.append("%s=%s" % (k, v))
    out += ["[Repeat]", "Type=%s" % qs.repeat.get("Type", "0"),
            "Number=%s" % qs.repeat.get("Number", "1")]
    for k, v in qs.repeat.items():
        if k not in ("Type", "Number"):
            out.append("%s=%s" % (k, v))
    out += ["[SetupUI]", "Type=%s" % qs.setupui.get("Type", "2"),
            "QUI=%s" % qs.setupui.get("QUI", "")]
    for k, v in qs.setupui.items():
        if k not in ("Type", "QUI"):
            out.append("%s=%s" % (k, v))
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
    for sec in ("UIPackage", "RelativeFile"):
        if qs.extra_sections.get(sec):
            out += ["[%s]" % sec, qs.extra_sections[sec], "", ""]
    for sec, body in qs.extra_sections.items():
        if sec not in ("Relative", "UIPackage", "RelativeFile"):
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
    if re.fullmatch(r"-?\d*\.\d+", text):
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
        line = raw.strip()
        m = re.match(r"(?i)UserVar\s+([^\s=]+)\s*=\s*(.*)$", line)
        if not m:
            continue
        name, rest = m.group(1), m.group(2).strip()
        desc = ""
        kind = "value"
        options = []
        default = ""
        dm = re.match(r"(?i)DropList\s*\{(.*)\}\s*(?:=\s*(\d+))?\s*(.*)$", rest)
        if dm:
            kind = "droplist"
            # command.ini 下拉型：DropList{"選項0":"值0"|...}，標籤/值皆
            # 引號字串，內含 | 或 : 不可誤切（原實作直接 split）
            for part in _split_outside_quotes(dm.group(1), "|"):
                part = part.strip()
                if not part:
                    continue
                pair = _split_outside_quotes(part, ":")
                if len(pair) >= 2:
                    label, value = ":".join(pair[:-1]), pair[-1]
                else:
                    label, value = part, part
                options.append((_literal_value(label.strip()),
                                _literal_value(value.strip())))
            idx = int(dm.group(2) or 0)
            if options:
                idx = max(0, min(idx, len(options) - 1))
                default = options[idx][1]
            desc = _desc_from_tail(dm.group(3))
        else:
            # 值（字串或數字）+ 可選的 "說明"
            vm = re.match(r'^("(?:[^"]|"")*"|-?[\d.]+|True|False)\s*(.*)$',
                          rest, re.I)
            if vm:
                default = _literal_value(vm.group(1))
                desc = _desc_from_tail(vm.group(2))
            else:
                default = _literal_value(rest)
        result.append({"name": name, "default": default, "desc": desc,
                       "kind": kind, "options": options})
    return result
