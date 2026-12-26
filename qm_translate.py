# -*- coding: utf-8 -*-
"""按鍵精靈9 Python 復刻版 — 普通視圖中文翻譯（繁體中文）。

把一行 Q 語言腳本翻成原版「普通視圖」式的中文說明，並回傳類別供上色：
    translate_line(line) -> (中文說明, 類別)
類別：loop（循環，紫）/ condition（條件，紫）/ keyboard（鍵盤，藍）/
      mouse（滑鼠，藍）/ delay（延時，藍）/ comment（註釋，綠）/ other（其他，黑）
無法辨識的行回傳原文（去除前後空白），類別 other。
"""
import re

__all__ = ["translate_line", "translate_script", "CATEGORIES",
           "parse_editable", "build_editable"]

CATEGORIES = ("loop", "condition", "keyboard", "mouse", "delay",
               "comment", "other")


def _split_args(text):
    """依逗號切參數，尊重字串與括號巢狀。

    清單10：空參數保留位置（如 MsgBox "x",,"標題" 省略樣式、
    Plugin.File.WriteINI("a",,"c","d")），原先濾掉空字串會使
    後續參數前移、插件模板 $n 代入錯位。字串內 "" 為 VBS
    跳脫引號，不結束字串。
    """
    args, buf, depth, in_str = [], [], 0, False
    text = text or ""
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
            i += 1
            continue
        if ch == '"':
            in_str = True
            buf.append(ch)
        elif ch in "([{":
            depth += 1
            buf.append(ch)
        elif ch in ")]}":
            depth -= 1
            buf.append(ch)
        elif ch == "," and depth == 0:
            args.append("".join(buf).strip())
            buf = []
        else:
            buf.append(ch)
        i += 1
    if buf or text:
        args.append("".join(buf).strip())
    return args


def _unquote(text):
    text = (text or "").strip()
    if len(text) >= 2 and text[0] == '"' and text[-1] == '"':
        return text[1:-1]
    return text


def _key_label(arg):
    """按鍵參數顯示：\"Tab\" 或虛擬碼 9 都盡量顯示鍵名。"""
    arg = (arg or "").strip()
    if arg.startswith('"'):
        return _unquote(arg)
    if re.fullmatch(r"\d+", arg):
        try:
            from qm_script import vk_name
            return vk_name(int(arg))
        except Exception:
            return arg
    return arg


def _strip_comment(line):
    """去掉行尾 // 或 ' 註釋（字串內不算），回傳 (主體, 註釋或None)。"""
    in_str = False
    i = 0
    while i < len(line):
        ch = line[i]
        if in_str:
            if ch == '"':
                # 清單10：VBS 字串內 "" 為跳脫引號（如 "a""//b"），
                # 原先在此結束字串，// 被誤判為行尾註釋而截斷
                if i + 1 < len(line) and line[i + 1] == '"':
                    i += 1
                else:
                    in_str = False
        elif ch == '"':
            in_str = True
        elif line.startswith("//", i):
            return line[:i].rstrip(), line[i + 2:].strip()
        elif ch == "'":
            return line[:i].rstrip(), line[i + 1:].strip()
        i += 1
    return line, None


def _mask_strings(text):
    """字串內容以空白遮罩（保留長度），供關鍵字搜尋不誤中字串。"""
    out, in_str, i = [], False, 0
    while i < len(text or ""):
        ch = text[i]
        if in_str:
            out.append(" ")
            if ch == '"':
                if i + 1 < len(text) and text[i + 1] == '"':
                    out.append(" ")
                    i += 1
                else:
                    in_str = False
        elif ch == '"':
            in_str = True
            out.append(" ")
        else:
            out.append(ch)
        i += 1
    return "".join(out)


def _split_statements(text):
    """依頂層冒號拆多語句（VBS 語句分隔符），尊重字串與括號。

    清單10：Delay 100 : LeftClick 1 原譯「延時 100 : LeftClick 1
    毫秒」，第二語句被吞進延時參數。DropList{"a":"1"} 的冒號在
    大括號內、字串內冒號（如 "12:30"）不拆。
    """
    parts, buf, depth, in_str = [], [], 0, False
    i = 0
    while i < len(text or ""):
        ch = text[i]
        if in_str:
            buf.append(ch)
            if ch == '"':
                if i + 1 < len(text) and text[i + 1] == '"':
                    buf.append('"')
                    i += 1
                else:
                    in_str = False
            i += 1
            continue
        if ch == '"':
            in_str = True
            buf.append(ch)
        elif ch in "([{":
            depth += 1
            buf.append(ch)
        elif ch in ")]}":
            depth -= 1
            buf.append(ch)
        elif ch == ":" and depth == 0:
            parts.append("".join(buf).strip())
            buf = []
        else:
            buf.append(ch)
        i += 1
    parts.append("".join(buf).strip())
    return [p for p in parts if p]


# 插件命令友善名稱（常見者；其餘用 Plugin.模組.方法 原名）
_PLUGIN_NAMES = {
    ("window", "move"): "移動視窗", ("window", "find"): "查找視窗",
    ("window", "search"): "搜尋視窗", ("window", "active"): "啟動視窗",
    ("window", "close"): "關閉視窗", ("window", "max"): "最大化視窗",
    ("window", "min"): "最小化視窗", ("window", "top"): "視窗置前/取消置前",
    ("window", "gettext"): "取得視窗標題", ("window", "getclientrect"): "取得視窗客戶區",
    ("sys", "gettime"): "取得系統時間（毫秒）", ("sys", "getclb"): "取得剪貼簿",
    ("sys", "setclb"): "設定剪貼簿", ("sys", "getscrx"): "取得螢幕寬度",
    ("sys", "getscry"): "取得螢幕高度",
    ("file", "readfile"): "讀取檔案", ("file", "writefile"): "寫入檔案",
    ("file", "isfileexit"): "判斷檔案是否存在", ("file", "readini"): "讀取 INI",
    ("file", "writeini"): "寫入 INI", ("file", "deletefile"): "刪除檔案",
    ("color", "colortorgb"): "顏色轉 RGB", ("color", "getrgb"): "RGB 轉顏色",
    ("color", "countcolor"): "統計顏色數量",
    ("encrypt", "md5string"): "計算字串 MD5", ("encrypt", "md5file"): "計算檔案 MD5",
    ("msg", "tips"): "顯示提示訊息", ("msg", "showscrtxt"): "螢幕顯示文字",
    ("media", "play"): "播放聲音", ("media", "beep"): "蜂鳴",
    ("pic", "printscreen"): "螢幕截圖",
    ("bkgnd", "leftclick"): "後台左鍵單擊", ("bkgnd", "keypress"): "後台按鍵",
    ("bkgnd", "findcolor"): "後台找色", ("bkgnd", "findpic"): "後台找圖",
    ("memory", "read32bit"): "讀取程序記憶體",
    ("web", "go"): "開啟網頁",
}

_MOUSE_ACTIONS = {
    "leftclick": "左鍵單擊", "leftdoubleclick": "左鍵雙擊",
    "leftdown": "左鍵按下", "leftup": "左鍵彈起",
    "rightclick": "右鍵單擊", "rightdoubleclick": "右鍵雙擊",
    "rightdown": "右鍵按下", "rightup": "右鍵彈起",
    "middleclick": "中鍵單擊", "middledoubleclick": "中鍵雙擊",
    "middledown": "中鍵按下",
    "middleup": "中鍵彈起",
}


# 清單10：標準 VBS 函數普通檢視標籤。證據：doc/command.xml
# 「標準VBS命令>函數」六分類節點與 insertinfo 參數名（數學14/
# 字符串20/數組5/類型轉換10/時間日期16/其他16，Date/Now/Time/
# ScriptEngine 四版號與 MsgBox/Eval 原已另譯）；原先裸呼叫與
# 賦值右側一律誤譯「調用副程式 Abs（…）」/「設定變數 x=Len(s)」。
# 中文標籤依 VBScript 標準語意，原版普通視圖實際用語無直接
# 證據（STRING 108 無此表），屬推定顯示用語，不改執行行為。
# LenB 等 Byte 版 7 個 command.xml 無節點，依 VBS 標準函數與
# 清單7 引擎實作補標，同屬推定。
_VBS_FUNCTIONS = {
    "abs": "求絕對值", "atn": "求反正切值", "cos": "求餘弦值",
    "exp": "求 e 的次方值", "fix": "取整數部分（向零截斷）",
    "int": "取不大於數值的最大整數", "log": "求自然對數",
    "oct": "轉八進制字串", "sgn": "取正負號", "sin": "求正弦值",
    "rnd": "取隨機數", "round": "四捨五入", "sqr": "求平方根",
    "tan": "求正切值",
    "asc": "取字元代碼", "chr": "依代碼取字元",
    "hex": "轉十六進制字串", "instr": "查找子字串位置",
    "instrrev": "從尾查找子字串位置", "join": "連接陣列為字串",
    "lcase": "轉小寫", "left": "取左側字元", "len": "取字串長度",
    "ltrim": "去除左側空白", "mid": "取中間子字串",
    "replace": "替換子字串", "right": "取右側字元",
    "rtrim": "去除右側空白", "space": "產生空白字串",
    "strcomp": "比較字串", "strreverse": "反轉字串",
    "string": "產生重複字元字串", "trim": "去除兩端空白",
    "ucase": "轉大寫",
    "lenb": "取位元組長度", "leftb": "取左側位元組",
    "rightb": "取右側位元組", "midb": "取中間位元組",
    "instrb": "以位元組查找子字串位置", "ascb": "取首位元組",
    "chrb": "依位元組取字元",
    "array": "建立陣列", "filter": "篩選陣列元素",
    "lbound": "取陣列最小下標", "split": "分割字串為陣列",
    "ubound": "取陣列最大下標",
    "cbool": "轉布林值", "cbyte": "轉 Byte 型", "ccur": "轉貨幣型",
    "cdate": "轉日期", "cdbl": "轉雙精度數", "cint": "轉整數",
    "clng": "轉長整數", "csng": "轉單精度數", "cstr": "轉字串",
    "rgb": "合成 RGB 顏色值",
    "dateadd": "日期加減", "datediff": "計算日期差",
    "datepart": "取日期部分", "dateserial": "組合日期",
    "datevalue": "取日期值", "day": "取日", "hour": "取時",
    "minute": "取分", "month": "取月", "monthname": "取月份名稱",
    "second": "取秒", "timeserial": "組合時間",
    "timevalue": "取時間值", "weekday": "取星期幾",
    "weekdayname": "取星期名稱", "year": "取年",
    "createobject": "建立物件", "formatcurrency": "格式化貨幣",
    "formatdatetime": "格式化日期時間", "formatnumber": "格式化數字",
    "formatpercent": "格式化百分比", "getobject": "取得物件",
    "inputbox": "彈出輸入框", "isarray": "判斷是否為陣列",
    "isdate": "判斷是否為日期", "isempty": "判斷是否為空值",
    "isnull": "判斷是否為 Null", "isnumeric": "判斷是否為數字",
    "isobject": "判斷是否為物件", "loadpicture": "載入圖片",
    "typename": "取型別名稱", "vartype": "取型別代碼",
    # 清單15A：Now/Date/Time/Timer/Eval/ScriptEngine* 賦值右側
    # 原誤譯「設定變數 x = Now()」（清單10 註稱另譯，實測未涵蓋
    # 賦值形式）；標籤同屬推定顯示用語。
    "now": "取目前日期時間", "date": "取目前日期",
    "time": "取目前時間", "timer": "取午夜起秒數",
    "eval": "求運算式值", "scriptengine": "取腳本引擎名稱",
    "scriptenginebuildversion": "取腳本引擎建置版號",
    "scriptenginemajorversion": "取腳本引擎主版號",
    "scriptengineminorversion": "取腳本引擎次版號",
}


def _single_call(text):
    """整段為單一 Name(args) 呼叫回 (name, args)，否則 None。

    清單10：Abs(-1)+Abs(2) 等複合運算式不可當單一函數標籤。
    """
    mm = re.match(r"([A-Za-z_][\w]*)\s*\(", text or "")
    if not mm:
        return None
    masked = _mask_strings(text)
    depth = 0
    for i in range(mm.end() - 1, len(masked)):
        if masked[i] == "(":
            depth += 1
        elif masked[i] == ")":
            depth -= 1
            if depth == 0:
                if masked[i + 1:].strip():
                    return None
                return mm.group(1), text[mm.end():i]
    return None


def _vbs_function_label(name, args_text):
    """VBS 函數標籤，如 Abs 求絕對值（-1）；非 VBS 函數回 None。"""
    label = _VBS_FUNCTIONS.get((name or "").lower())
    if label is None:
        return None
    if args_text:
        return "%s %s（%s）" % (name, label, args_text)
    return "%s %s" % (name, label)


# syntax.xml 插件名（File/Pic/Msg/Sys/Net/Web/Office/Bkgnd/Color/Media/
# Window/Memory/Encrypt/Console/BkgndColor/GetSysInfo）＋ ColorEx
_PLUGIN_MODULES = frozenset((
    "window", "sys", "file", "color", "colorex", "bkgnd", "bkgndcolor",
    "msg", "media", "encrypt", "console", "pic", "net", "memory",
    "office", "web", "getsysinfo"))


_PLUGIN_TEMPLATES = None


def _plugin_template(module, method):
    """plugin/*.ini 繁體說明模板（$1..$n），經 qm_plugins.PLUGIN_UI。"""
    global _PLUGIN_TEMPLATES
    if _PLUGIN_TEMPLATES is None:
        _PLUGIN_TEMPLATES = {}
        try:
            from qm_plugins import PLUGIN_UI
            for pname, _cat, _ini, methods in PLUGIN_UI:
                for mname, _sig, template in methods:
                    _PLUGIN_TEMPLATES[(pname.lower(), mname.lower())] = \
                        template
        except Exception:
            pass
    key = (module.lower(), method.lower())
    if key not in _PLUGIN_TEMPLATES:
        # 清單7：插件別名（qm_plugins dispatch 接受、ini 無此名）
        # 普通檢視原回「調用插件命令 …」，改用正名 ini 模板：
        # Color.RGBToColor/GetColor->GetRGB（Color.ini 合併RGB）、
        # File.IsFileExist/ExistFile->IsFileExit（File.ini 判斷文件是否存在）
        alias = {("color", "rgbtocolor"): ("color", "getrgb"),
                 ("color", "getcolor"): ("color", "getrgb"),
                 ("file", "isfileexist"): ("file", "isfileexit"),
                 ("file", "existfile"): ("file", "isfileexit"),
                 # 清單10：Web.dll 靜態字串別名（Step15C 證據，
                 # qm_plugins.PLUGIN_METHOD_ALIASES dispatch 接受，
                 # Web.ini 無此五名、對映為推定）普通檢視原回
                 # 「調用插件命令 Web.GoBack」等，改用 ini 正名模板
                 ("web", "goback"): ("web", "back"),
                 ("web", "goforward"): ("web", "forward"),
                 ("web", "newtab"): ("web", "tabnew"),
                 ("web", "gototab"): ("web", "tabgoto"),
                 ("web", "closetab"): ("web", "tabclose"),
                 # 清單10：Sys.GetPath 為 dispatch 接受別名
                 # （qm_plugins 註明推定別名，Sys.ini 正名 GetDir）
                 ("sys", "getpath"): ("sys", "getdir")}
        key = alias.get(key, key)
    return _PLUGIN_TEMPLATES.get(key)


def _translate_plugin(module, method, args_text):
    # Step16C：普通檢視插件行原一律「調用插件命令 X.Y（參數）」；
    # plugin/*.ini 每方法有繁體說明模板（$1..$n 代入參數），
    # 原版普通視圖即以此顯示（如 File.WriteINI「將$3寫入配置文件$4…」）。
    template = _plugin_template(module, method)
    if template:
        args = _split_args(args_text or "")

        def _sub(match):
            idx = int(match.group(1)) - 1
            if 0 <= idx < len(args):
                # 清單10：空參數（省略）顯示（未填），不留空白誤導
                return args[idx] if args[idx] else "（未填）"
            # 清單10：參數不足時原留 $3/$4 字面值在普通檢視，
            # 改顯示（未填）（顯示用語為推定，無原版證據）
            return "（未填）"

        label = re.sub(r"\$(\d+)", _sub, template)
    else:
        # STRING 108 普通視圖原文「調用插件命令 」
        label = "調用插件命令 %s.%s" % (module, method)
        if args_text:
            label = "%s（%s）" % (label, args_text)
    cat = "other"
    if method.lower() in ("leftclick", "rightclick", "leftdoubleclick",
                          "middleclick", "leftdoubleclick",
                          "rightdoubleclick"):
        cat = "mouse"
    elif method.lower() in ("keypress", "keydown", "keyup",
                            "sendkeypress", "sendkeydown", "sendkeyup"):
        cat = "keyboard"
    return label, cat


def translate_line(line):
    """一行腳本 -> (中文說明, 類別)。"""
    raw = (line or "").strip()
    if not raw:
        return "", "other"
    # 純註釋（syntax.xml BLOCKS：//、'、/* */；whatsnew 9.10 多行註釋）
    if raw.startswith("//"):
        return raw[2:].strip() or "註釋", "comment"
    if raw.startswith("'"):
        return raw[1:].strip() or "註釋", "comment"
    if raw.startswith("/*"):
        text = raw[2:].strip()
        if text.endswith("*/"):
            text = text[:-2].strip()
        return text or "多行注釋", "comment"
    if raw.endswith("*/"):
        return raw[:-2].strip() or "多行注釋結束", "comment"
    body, _note = _strip_comment(raw)
    s = body.strip()
    if not s:
        return raw, "comment"
    # 清單15A：命令庫 End/Exit 插入模板「End 關鍵字配對」普通
    # 檢視原回原文未譯（command.ini [End]/[Exit] 格式行）。
    if re.fullmatch(r"(?i)end\s+關鍵字配對", s):
        return "結束配對（End＋關鍵字）", "other"
    if re.fullmatch(r"(?i)exit\s+關鍵字配對", s):
        return "退出配對（Exit＋關鍵字）", "other"
    low = s.lower()
    # 清單10：冒號多語句逐句翻譯（範例 一鍵獲得當前系統時間.Q
    # 「Y=Year(Date):Mon=Month(Date):…」、全面測試.Q
    # 「X=Clng(...): Y=Clng(...)」原整行當單一賦值誤譯）。
    # If/ElseIf 單行條件不拆（冒號語句歸屬條件語意不確定，
    # 無證據不猜）；#日期# 字面值含冒號亦不拆。
    if not re.match(r"(?i)(if|elseif)\b", s) and not re.search(
            r"#[^#]*:[^#]*#", s):
        _parts = _split_statements(s)
        if len(_parts) > 1:
            _labels = [translate_line(p) for p in _parts]
            return ("；".join(t for t, _c in _labels),
                    _labels[0][1])

    # 括號命令形式：Delay(100)、KeyPress("Tab",1)、MoveTo(10,20)、
    # LeftClick(1)、TracePrint("hi") 等（範例有 MessageBox(Var1)；
    # 引擎支援括號多參命令句）正規化為裸寫再翻譯。
    pm = re.match(r"(delay|keypress[hs]?|keydown[hs]?|keyup[hs]?|"
                  r"moveto[hs]?|mover[hs]?|leftclick[hs]?|rightclick[hs]?|"
                  r"middleclick[hs]?|leftdoubleclick[hs]?|"
                  r"rightdoubleclick[hs]?|middledoubleclick[hs]?|"
                  r"leftdown[hs]?|leftup[hs]?|rightdown[hs]?|rightup[hs]?|"
                  r"middledown[hs]?|middleup[hs]?|mousewheel|traceprint|"
                  r"saystring|runapp|messagebox|msgbox|findpic|findpicex|"
                  r"findcolor|findcolorex|findcentercolor|getcursorpos|"
                  r"readmemory|setsimmode|logstart|putattachment|beep|"
                  r"stopthread|pausethread|continuethread)"
                  r"\s*\((.*)\)\s*$", s, re.I | re.S)
    if pm:
        return translate_line("%s %s" % (pm.group(1), pm.group(2)))
    # Call 已知內建命令：Call FindPic(...)/Call GetCursorPos(x,y)/
    # Call MessageBox(...)/Call RunApp(...)/Call ReadMemory(...)
    # （66 範例實際寫法）不是副程式呼叫，去 Call 後照命令翻譯。
    cm = re.match(r"call\s+(findpic|findpicex|findcolor|findcolorex|"
                  r"findcentercolor|getcursorpos|messagebox|msgbox|runapp|"
                  r"readmemory|delay|traceprint|saystring|beep|logstart|"
                  r"logstop|putattachment|setsimmode)\b\s*(.*)$", s, re.I)
    if cm:
        rest = cm.group(2).strip()
        return translate_line("%s %s" % (cm.group(1), rest) if rest
                              else cm.group(1))

    def m(pattern, flags=re.I):
        return re.match(pattern, s, flags)

    # ---------- 循環 ----------
    mm = m(r"for\s+each\s+(.+?)\s+in\s+(.+)$")
    if mm:
        return "循環：逐一取出 %s 中的 %s" % (mm.group(2), mm.group(1)), "loop"
    mm = m(r"for\s+([^\s=]+)\s*=\s*(.+?)\s+to\s+(.+?)(?:\s+step\s+(.+))?$")
    if mm:
        text = "循環：%s 從 %s 到 %s" % (mm.group(1), mm.group(2), mm.group(3))
        if mm.group(4):
            text += "，步進 %s" % mm.group(4)
        return text, "loop"
    mm = m(r"for\s+(.+)$")
    if mm:
        return "循環 %s 遍" % mm.group(1).strip(), "loop"
    if m(r"next\b"):
        return "循環結束", "loop"
    mm = m(r"while\s+(.+)$")
    if mm:
        return "如果運算式 (%s) 為真,則循環執行" % mm.group(1), "loop"
    if m(r"wend\b"):
        return "循環結束", "loop"
    mm = m(r"do\s+(while|until)\s+(.+)$")
    if mm:
        # 清單10：Do Until 原譯「循環：直到 x」語意不明；
        # command.ini [Do]/[Until] 格式 Do While/Until {表達式}，
        # Until 為條件成立才結束、While 為條件成立才繼續
        if mm.group(1).lower() == "while":
            return "循環：當 %s 為真時繼續" % mm.group(2), "loop"
        return "循環：直到 %s 為真才結束" % mm.group(2), "loop"
    if m(r"do\s*$"):
        return "循環開始", "loop"
    mm = m(r"loop\s+(while|until)\s+(.+)$")
    if mm:
        # 清單10：Loop Until 原譯「直到 x 時繼續」語意相反
        # （Until 條件成立是結束循環，不是繼續）
        if mm.group(1).lower() == "while":
            return "循環結束（當 %s 為真時繼續）" % mm.group(2), "loop"
        return "循環結束（直到 %s 為真才結束）" % mm.group(2), "loop"
    if m(r"loop\s*$"):
        return "循環結束", "loop"
    mm = m(r"exit\s+(for|do|while|sub|function|event|property)\b")
    if mm:
        names = {"for": "跳出循環", "do": "跳出循環", "while": "跳出循環",
                 "sub": "結束副程式", "function": "結束函數",
                 "event": "結束事件處理過程", "property": "結束屬性"}
        return names[mm.group(1).lower()], "loop" if mm.group(1).lower() in (
            "for", "do", "while") else "other"

    # ---------- 條件 ----------
    mm = m(r"ifcolor\s+(.+?)\s+then\s*$") or m(r"ifcolor\s+(.+)$")
    if mm:
        args = _split_args(mm.group(1))
        if len(args) >= 3:
            mode = args[3] if len(args) > 3 else "0"
            # STRING 160：0等於/1不等於/2大約等於（無 3）
            rel = {"0": "等於", "1": "不等於", "2": "大約等於"}.get(
                mode.strip(), "等於")
            raw_color = args[2].strip()
            if raw_color.startswith('"'):
                color = "#" + _unquote(raw_color).lstrip("#")
            else:
                # 顏色為變數（如 IfColor x,y,color1,0 Then）不加 #
                color = raw_color
            # STRING 108：如果 (%s,%s) 的顏色%s #%s 則
            return ("如果 (%s,%s) 的顏色%s %s 則"
                    % (args[0], args[1], rel, color)), "condition"
        return "顏色判斷 %s" % mm.group(1), "condition"
    mm = m(r"elseif\s+(.+?)(?:\s+then)?\s*$")
    if mm:
        return "否則如果(%s)為真,則" % mm.group(1), "condition"
    mm = m(r"if\s+(.+?)\s+then\s+(.+)$")
    if mm:
        rest = mm.group(2).strip()
        # 清單10：單行 If…Then…Else… 原把 Else 後半吞進 Then
        # 語句參數（如 Delay 100 Else LeftClick 1 譯成延時參數）。
        # 內層為 If 時 Else 歸內層，不拆（無證據不猜歸屬）；
        # 字串內的 Else 不拆。
        em = None
        if not re.match(r"(?i)if\b", rest):
            em = re.search(r"(?i)\s+else\s+", _mask_strings(rest))
        if em:
            inner, _cat = translate_line(rest[:em.start()].strip())
            other, _cat2 = translate_line(rest[em.end():].strip())
            return ("如果運算式 (%s) 為真,則 %s，否則 %s"
                    % (mm.group(1), inner, other)), "condition"
        inner, _cat = translate_line(rest)
        return "如果運算式 (%s) 為真,則 %s" % (mm.group(1), inner), "condition"
    mm = m(r"if\s+(.+?)(?:\s+then)?\s*$")
    if mm:
        return "如果運算式 (%s) 為真,則" % mm.group(1), "condition"
    if m(r"else\b"):
        return "否則", "condition"
    if m(r"end\s*if\b") or m(r"endif\b"):
        return "條件結束", "condition"
    mm = m(r"select\s+case\s+(.+)$")
    if mm:
        return "依 %s 的值選擇" % mm.group(1), "condition"
    if m(r"case\s+else\b"):
        return "其他情況", "condition"
    mm = m(r"case\s+(.+)$")
    if mm:
        # 清單7：Case Is>3 / Case 1 To 3 / Case 1,2,3 原只顯示
        # 原文「情況 Is>3」，補中文關係說明（VBS Select Case 語法）
        expr = mm.group(1).strip()
        im = re.match(r"(?i)is\s*(>=|<=|<>|>|<|=)\s*(.+)$", expr)
        if im:
            rel = {">": "大於", "<": "小於", ">=": "大於等於",
                   "<=": "小於等於", "=": "等於", "<>": "不等於"}[im.group(1)]
            return "情況：值%s %s" % (rel, im.group(2)), "condition"
        tm = re.match(r"(?i)(.+?)\s+to\s+(.+)$", expr)
        if tm:
            return ("情況：值在 %s 到 %s 之間"
                    % (tm.group(1), tm.group(2))), "condition"
        if "," in expr:
            return "情況：值為 %s 之一" % expr, "condition"
        return "情況 %s" % expr, "condition"
    if m(r"end\s+select\b"):
        return "選擇結束", "condition"

    # ---------- 副程式/函數/事件/跳轉 ----------
    # Private/Public Sub/Function（VBScript；原誤譯「調用副程式 Private」）
    mm = m(r"(private|public)?\s*(sub|function|event)\s+([^\s(]+)"
           r"\s*(\(.*\))?\s*$")
    if mm:
        kind = {"sub": "副程式", "function": "函數", "event": "事件"}[
            mm.group(2).lower()]
        scope = {"private": "私有", "public": "公開"}.get(
            (mm.group(1) or "").lower(), "")
        # 清單10：參數列表原丟棄（Sub Foo(a,b) 只譯「副程式 Foo」；
        # command.ini [Sub]/[Function] 格式含過程名與參數）
        params = (mm.group(4) or "").strip()
        if params.startswith("(") and params.endswith(")"):
            params = params[1:-1].strip()
        label = "%s%s %s" % (scope, kind, mm.group(3))
        if params:
            label += "（參數 %s）" % params
        return label, "other"
    mm = m(r"end\s*(sub|function|event|class|property|select|with)\b")
    if mm:
        kind = {"sub": "副程式", "function": "函數", "event": "事件",
                "class": "類別", "property": "屬性", "select": "選擇",
                "with": "With"}[mm.group(1).lower()]
        if mm.group(1).lower() == "sub":   # STRING 108 原文
            return "副程式結束,回到調用處", "other"
        if mm.group(1).lower() == "select":
            return "選擇結束", "condition"
        if mm.group(1).lower() == "with":
            return "With 結束", "other"
        return "%s結束" % kind, "other"
    mm = m(r"class\s+([^\s(]+)\s*$")
    if mm:
        return "類別 %s" % mm.group(1), "other"
    mm = m(r"(private|public)?\s*(?:default\s+)?property\s+"
           r"(get|let|set)\s+([^\s(]+)\s*(\(.*\))?\s*$")
    if mm:
        kind = {"get": "讀取", "let": "寫入", "set": "物件寫入"}[
            mm.group(2).lower()]
        # 清單10：Property 參數原丟棄（同 Sub/Function）
        params = (mm.group(4) or "").strip()
        if params.startswith("(") and params.endswith(")"):
            params = params[1:-1].strip()
        label = "屬性%s %s" % (kind, mm.group(3))
        if params:
            label += "（參數 %s）" % params
        return label, "other"
    if m(r"option\s+explicit\b"):
        return "強制宣告變數（Option Explicit）", "other"
    # Step16C：Option Compare/Static/Resume 原誤譯「調用副程式 …」
    mm = m(r"option\s+compare\s+(text|binary)\b")
    if mm:
        return ("字串比較不分大小寫（Option Compare Text）"
                if mm.group(1).lower() == "text"
                else "字串比較分大小寫（Option Compare Binary）"), "other"
    mm = m(r"static\s+(.+)$")
    if mm:
        return "定義靜態變數 %s" % mm.group(1), "other"
    if m(r"resume\s+next\b"):
        return "錯誤後繼續下一句（Resume Next）", "other"
    if m(r"resume\b"):
        return "錯誤後重試（Resume）", "other"
    mm = m(r"call\s+(plugin\.)?([A-Za-z_][\w]*)\.([A-Za-z_][\w]*)\s*\((.*)\)\s*$")
    if mm and (mm.group(1) or mm.group(2).lower() in _PLUGIN_MODULES):
        return _translate_plugin(mm.group(2), mm.group(3), mm.group(4))
    if mm:
        # 清單10：Call 物件.方法 原誤譯「調用插件命令」
        # （範例 獲取窗口信息.Q Call TiShiObj.Popup(...) 為
        # COM 物件，非 Plugin 插件；STRING 108「調用插件命令」
        # 僅適用 Plugin.插件名.函數，command.ini [Plugin]）
        label = "調用物件方法 %s.%s" % (mm.group(2), mm.group(3))
        if mm.group(4):
            label = "%s（%s）" % (label, mm.group(4))
        return label, "other"
    # 清單10：Call VBS函數(...) 原誤譯「調用副程式 Abs(...)」
    mm = m(r"call\s+([A-Za-z_][\w]*)\s*\((.*)\)\s*$")
    if mm:
        label = _vbs_function_label(mm.group(1), mm.group(2))
        if label:
            return label, "other"
    # 命令庫：Call lib.測試.移動(100,100)（命令庫調用演示.Q）；
    # 無括號形式 Lib.測試.移動 1,2（command.ini [Lib] 格式）
    mm = m(r"(?:call\s+)?lib\.([^\s.]+)\.([^\s.(]+)"
           r"\s*(?:\((.*)\)|\s+(.+))?\s*$")
    if mm:
        label = "調用命令庫 %s.%s" % (mm.group(1), mm.group(2))
        args = mm.group(3) if mm.group(3) is not None else mm.group(4)
        if args:
            label = "%s（%s）" % (label, args)
        return label, "other"
    mm = m(r"call\s+(.+)$")
    if mm:
        return "調用副程式 %s" % mm.group(1), "other"
    mm = m(r"goto\s+(.+)$")
    if mm:
        return "跳轉到標記 %s" % mm.group(1).strip(), "other"
    mm = m(r"rem\s+(.+)$")
    if mm:
        return "標記 %s" % mm.group(1).strip(), "other"
    if m(r"rem\s*$"):
        return "標記", "other"
    mm = m(r"beginthread\s*\(?\s*([^\s(]+)(?:\((.*)\))?\s*\)?\s*$")
    if mm:
        # 清單7：BeginThread Foo(1) 原譯「啟動線程執行 Foo(1」
        # （截斷右括號且參數未標示），補參數顯示
        label = "啟動線程執行 %s" % mm.group(1)
        if mm.group(2):
            label += "（參數 %s）" % mm.group(2)
        return label, "other"
    # Step8 稽核補譯（66 範例未譯行）：線程控制/Gosub/VBS 塊/Declare
    mm = m(r"(pausethread|continuethread|stopthread)\s+(.+)$")
    if mm:
        verb = {"pausethread": "暫停線程", "continuethread": "繼續線程",
                "stopthread": "停止線程"}[mm.group(1).lower()]
        return "%s %s" % (verb, mm.group(2).strip()), "other"
    mm = m(r"gosub\s+(.+)$")
    if mm:
        return "呼叫副程式 %s（返回後繼續）" % mm.group(1).strip(), "other"
    if m(r"return\b"):
        return "從副程式返回", "other"
    if m(r"vbsbegin\b"):
        return "開始VBScript塊", "other"
    if m(r"vbsend\b"):
        return "結束VBScript塊", "other"
    mm = m(r"(private|public)?\s*declare\s+(.+)$")
    if mm:
        scope = {"private": "私有", "public": "公開"}.get(
            (mm.group(1) or "").lower(), "")
        return "%s宣告外部函數 %s" % (scope, mm.group(2)), "other"
    mm = m(r"redim\s+(preserve\s+)?(.+)$")
    if mm:
        return ("重新定義陣列 %s%s" % (mm.group(2),
                "（保留原值）" if mm.group(1) else "")), "other"
    mm = m(r"with\s+(.+)$")
    if mm:
        return "以 %s 為物件（With）" % mm.group(1), "other"
    if m(r"end\s+with\b"):
        return "With 結束", "other"
    mm = m(r"erase\s+(.+)$")
    if mm:
        return "釋放陣列 %s" % mm.group(1), "other"
    # 清單10：ExecuteGlobal 原被 execute 前綴先中，譯成
    # 「執行程式碼 Global "x=1"」；長名優先。Eval 為函數
    # （command.xml Eval 函數），Execute/ExecuteGlobal 為語句
    mm = m(r"(executeglobal|execute|eval)\s*\(?\s*(.+?)\s*\)?\s*$")
    if mm:
        verb = {"executeglobal": "執行全域程式碼",
                "execute": "執行程式碼", "eval": "求運算式值"}[
                    mm.group(1).lower()]
        return "%s %s" % (verb, mm.group(2)), "other"
    if m(r"endscript\b"):
        return "腳本停止運行", "other"
    if m(r"exitscript\b"):
        return "退出腳本", "other"
    if m(r"restartscript\b"):
        return "重新啟動腳本", "other"
    mm = m(r"on\s+error\s+(.+)$")
    if mm:
        # 清單10：On Error 三式原只譯「錯誤處理：Resume Next」
        # 等英文原文；VBS 標準語意（command.xml 標準VBS命令）
        rest = mm.group(1).strip()
        if re.match(r"(?i)resume\s+next\b", rest):
            return "錯誤處理：發生錯誤時繼續下一句", "other"
        gm = re.match(r"(?i)goto\s+(.+)$", rest)
        if gm:
            if gm.group(1).strip() == "0":
                return "錯誤處理：關閉錯誤處理", "other"
            return "錯誤處理：發生錯誤時跳轉到標記 %s" % gm.group(1), "other"
        return "錯誤處理：%s" % rest, "other"

    # ---------- 用戶變數/定義 ----------
    mm = m(r"uservar\s+([^\s=]+)\s*=\s*(.+)$")
    if mm:
        rest = mm.group(2).strip()
        desc = ""
        # 格式（command.ini）：UserVar {變量}={默認值} {註釋}，註釋可省略；
        # DropList{...}=索引 "說明"。先剝預設值，剩下引號文字才是說明，
        # 避免 UserVar txt="按鍵精靈"（無說明）把預設值誤作說明。
        tail = ""
        dm = re.match(r"(?i)droplist\s*\{.*\}\s*(?:=\s*\S+)?\s*(.*)$", rest)
        if dm:
            tail = dm.group(1).strip()
        else:
            vm = re.match(r'^("(?:[^"]|"")*"|\S+)\s*(.*)$', rest)
            if vm:
                tail = vm.group(2).strip()
        if tail.startswith('"') and tail.endswith('"') and len(tail) >= 2:
            desc = tail[1:-1]
        text = "使用者定義變數 %s" % mm.group(1)
        if desc:
            text += "（%s）" % desc
        return text, "other"
    # 清單10：Private/Public Dim/Const 原誤譯「定義私有變數
    # Dim x」/「定義公開變數 Const PI=3」（Dim/Const 被當變數名；
    # syntax.xml Private/Public/Dim/Const 關鍵字、VBS 語法）
    mm = m(r"(private|public)\s+(dim|const)\s+(.+)$")
    if mm:
        scope = "私有" if mm.group(1).lower() == "private" else "公開"
        kind = "變數" if mm.group(2).lower() == "dim" else "常數"
        return "定義%s%s %s" % (scope, kind, mm.group(3)), "other"
    mm = m(r"(dimenv|global|dim|const|public|private)\s+"
           r"(?!declare\b|sub\b|function\b|event\b|class\b)(.+)$")
    if mm:
        kind = {"dim": "定義變數", "const": "定義常數", "global": "定義全局變數",
                "dimenv": "定義環境變數", "public": "定義公開變數",
                "private": "定義私有變數"}[mm.group(1).lower()]
        return "%s %s" % (kind, mm.group(2)), "other"
    mm = m(r"import\s+(.+)$")
    if mm:
        return "導入程式檔 %s" % mm.group(1), "other"

    # ---------- 鍵盤 ----------
    mm = m(r"(keypress|keydown|keyup)([hs])?\s+(.+)$")
    if mm:
        args = _split_args(mm.group(3))
        key = _key_label(args[0]) if args else ""
        count = args[1] if len(args) > 1 else "1"
        verb = {"keypress": "按", "keydown": "按下", "keyup": "彈起"}[
            mm.group(1).lower()]
        # STRING 108：硬體模擬按鍵/超級模擬按鍵（前綴，非後綴）
        prefix = {"h": "硬體模擬", "s": "超級模擬"}.get(
            (mm.group(2) or "").lower(), "")
        shown = key
        if args and args[0].strip().startswith('"'):
            shown = '"%s"' % key
        # 普通檢視對齊（chang editor_normal_compare/editor_raw_compare
        # + editor_focus_line 量測）：原版「〈鍵盤〉按 F5 鍵, 1次」
        # 「〈鍵盤〉按 "Enter" 鍵, 1次」——次數前半形逗號+空格
        # （原「，1次」全形逗號無空格）；F5 無引號因原始碼
        # KeyPress 116, 1（虛擬碼轉鍵名），"Enter" 引號因原始碼
        # KeyPress "Enter", 1，非 F 鍵去引號規則（command.xml
        # insertinfo「KeyPress 鍵盤虛擬碼,次數」）。〈〉為全形格、
        # 字形窄置中，〉後無空格、行首無縮排（量測格線 20px）。
        # KeyDown/KeyUp/H/S 同模板為推定（無原版截圖）。
        return ('〈鍵盤〉%s%s %s 鍵, %s次' % (prefix, verb, shown, count),
                "keyboard")
    if m(r"waitkey\b"):
        return "等待按任意鍵", "keyboard"
    if m(r"getlastkey\b"):
        return "檢測上次按鍵", "keyboard"
    mm = m(r"saystring\s+(.+)$")
    if mm:
        return "輸入文本 %s" % mm.group(1), "keyboard"

    # ---------- 滑鼠 ----------
    mm = m(r"(leftclick|leftdoubleclick|leftdown|leftup|rightclick|"
           r"rightdoubleclick|rightdown|rightup|middleclick|middledoubleclick|middledown|"
           r"middleup)([hs])?\s*(.*)$")
    if mm:
        args = _split_args(mm.group(3))
        count = args[0] if args else "1"
        prefix = {"h": "硬體模擬", "s": "超級模擬"}.get(
            (mm.group(2) or "").lower(), "")
        # 普通檢視對齊（同上 chang 對照圖量測）：原版
        # 「〈滑鼠〉左鍵單擊, 1次」次數前半形逗號+空格
        # （原「，1次」）；其餘點擊/按下/彈起/雙擊/H/S
        # 同模板為推定（STRING 108 動作名表，無逐一截圖）。
        return ("〈滑鼠〉%s%s, %s次"
                % (prefix, _MOUSE_ACTIONS[mm.group(1).lower()], count)), "mouse"
    mm = m(r"moveto([hs])?\s+(.+)$")
    if mm:
        args = _split_args(mm.group(2))
        prefix = {"h": "硬體模擬", "s": "超級模擬"}.get(
            (mm.group(1) or "").lower(), "")
        if len(args) >= 2:
            # chang 截圖：〈滑鼠〉移動到 (282, 230)
            return "〈滑鼠〉%s移動到 (%s, %s)" % (prefix, args[0], args[1]), "mouse"
        return "〈滑鼠〉%s移動 %s" % (prefix, mm.group(2)), "mouse"
    mm = m(r"mover([hs])?\s+(.+)$")
    if mm:
        args = _split_args(mm.group(2))
        prefix = {"h": "硬體模擬", "s": "超級模擬"}.get(
            (mm.group(1) or "").lower(), "")
        if len(args) >= 2:
            return "〈滑鼠〉%s相對移動 (%s, %s)" % (prefix, args[0], args[1]), "mouse"
        return "〈滑鼠〉%s相對移動 %s" % (prefix, mm.group(2)), "mouse"
    mm = m(r"mousewheel\s+(.+)$")
    if mm:
        # 清單10：滾動方向原不顯示（command.ini [MouseWheel]
        # 滾動量正向上、負向下；STRING 108「滑鼠滾輪滾動」）
        amount = mm.group(1).strip()
        if re.fullmatch(r"[+-]?\d+(?:\.\d+)?", amount):
            direction = "向上" if float(amount) > 0 else \
                "向下" if float(amount) < 0 else ""
            if direction:
                return "滑鼠滾輪%s滾動 %s" % (direction, amount), "mouse"
        return "滑鼠滾輪滾動 %s" % amount, "mouse"
    if m(r"waitclick\b"):
        return "等待按滑鼠鍵", "mouse"
    if m(r"getlastclick\b"):
        return "檢測上次按滑鼠鍵", "mouse"
    mm = m(r"getcursorpos\s+(.+)$")
    if mm:
        return "取得滑鼠座標，存入 %s" % mm.group(1), "mouse"
    if m(r"savemousepos\b"):
        return "保存滑鼠位置", "mouse"
    if m(r"restoremousepos\b"):
        return "恢復滑鼠位置", "mouse"
    if m(r"lockmouse\b"):
        return "鎖定滑鼠位置", "mouse"
    if m(r"unlockmouse\b"):
        return "解除滑鼠鎖定", "mouse"

    # ---------- 延時 ----------
    mm = m(r"delay\s+(.+)$")
    if mm:
        return "延時 %s 毫秒" % mm.group(1).strip(), "delay"

    # ---------- 找色/找圖 ----------
    mm = m(r"(findcolor|findcolorex|findcentercolor)\s+(.+)$")
    if mm:
        args = _split_args(mm.group(2))
        name = {"findcolor": "找色", "findcolorex": "模糊找色",
                "findcentercolor": "中心找色"}[mm.group(1).lower()]
        if len(args) >= 7:
            label = ("%s：在區域 (%s, %s)-(%s, %s) 找顏色 %s"
                     % (name, args[0], args[1], args[2], args[3], args[4]))
            # 清單10：FindColorEx 查找方式/相似度原丟棄
            # （command.ini [FindColorEx]、STRING 61933：
            # 查找方式 0左上往右下/1從中心/2右下往左上、相似度）
            if mm.group(1).lower() == "findcolorex" and len(args) >= 9:
                label += "，查找方式 %s，相似度 %s" % (args[5], args[6])
            label += "，結果存入 %s、%s" % (args[-2], args[-1])
            return label, "other"
        return "%s %s" % (name, mm.group(2)), "other"
    mm = m(r"(findpic|findpicex)\s+(.+)$")
    if mm:
        args = _split_args(mm.group(2))
        # 清單10：FindPic 相似度、FindPicEx 相似度/透明色原丟棄
        # 且 FindPicEx 與 FindPic 同譯「找圖」
        # （command.ini [FindPic]、STRING 61933 FindPicEx
        # 含透明色、空串不使用透明色）
        name = "找含透明色的圖" if mm.group(1).lower() == "findpicex" \
            else "找圖"
        if len(args) >= 7:
            label = ("%s：在區域 (%s, %s)-(%s, %s) 找圖片 %s"
                     % (name, args[0], args[1], args[2], args[3], args[4]))
            if len(args) >= 8:
                label += "，相似度 %s" % args[5]
            if mm.group(1).lower() == "findpicex" and len(args) >= 9:
                label += "，透明色 %s" % args[6]
            label += "，結果存入 %s、%s" % (args[-2], args[-1])
            return label, "other"
        return "%s %s" % (name, mm.group(2)), "other"

    # ---------- 訊息/其他命令 ----------
    mm = m(r"(messagebox|msgbox)\s*\(\s*(.*)\s*\)\s*$") or \
        m(r"(messagebox|msgbox)\s+(.+)$")
    if mm:
        return "彈出窗口 %s" % mm.group(2), "other"
    mm = m(r"traceprint\s+(.+)$")
    if mm:
        return "在調試狀態下向調試視窗輸出 %s" % mm.group(1), "other"
    mm = m(r"readmemory\s+(.+)$")
    if mm:
        args = _split_args(mm.group(1))
        if len(args) >= 3:
            return ("讀取記憶體位址 %s（類型 %s），結果存入 %s"
                    % (args[0], args[1], args[2])), "other"
        return "讀取記憶體 %s" % mm.group(1), "other"
    mm = m(r"runapp\s+(.+)$")
    if mm:
        return "運行程式 %s" % mm.group(1), "other"
    mm = m(r"beep\b\s*(.*)$")
    if mm:
        # 清單7：Beep 1000,500 原丟棄參數只譯「響一聲」
        # （Media.ini 蜂鳴器頻率/時間；command.ini [Beep] 主板蜂鳴）
        args = mm.group(1).strip().strip("()")
        return ("響一聲（%s）" % args if args else "響一聲"), "other"
    mm = m(r"putattachment\s+(.+)$")
    if mm:
        # 清單7：command.ini [PutAttachment]「把附件展開到指定
        # 路徑…釋放文件」，原譯「展開附件」未分路徑/檔案
        args = _split_args(mm.group(1))
        if len(args) >= 2:
            return "展開附件 %s 到路徑 %s" % (args[1], args[0]), "other"
        return "展開附件 %s" % mm.group(1), "other"
    mm = m(r"setsimmode\s+(.+)$")
    if mm:
        # 清單10：模式代碼原只顯示數字（command.ini [SetSimMode]
        # 0普通/1硬件/2超級；STRING 108「設置模擬方式 」）
        mode = mm.group(1).strip()
        names = {"0": "普通模擬", "1": "硬件模擬", "2": "超級模擬"}
        if mode in names:
            return "設置模擬方式 %s（%s）" % (mode, names[mode]), "other"
        return "設置模擬方式 %s" % mode, "other"
    mm = m(r"logstart\b\s*(.*)$")
    if mm:
        # 清單7：LogStart 無參數原回原文未譯（command.ini [LogStart]）
        arg = mm.group(1).strip()
        return ("開始記錄日誌 %s" % arg if arg else "開始記錄日誌"), "other"
    mm = m(r"getpixelcolor\s*\(?\s*([^)]*)\)?\s*$")
    if mm:
        # 清單7：GetPixelColor(1,2)/GetPixelColor 1,2 裸呼叫原
        # 誤譯「調用副程式 GetPixelColor」（command.ini [GetPixelColor]
        # 得到指定位置的點的顏色）
        args = _split_args(mm.group(1))
        if len(args) >= 2:
            return "取得指定點（%s,%s）顏色" % (args[0], args[1]), "other"
        return "取得指定點顏色", "other"
    if m(r"stop\b"):
        # 清單7：VBS Stop 語句原回原文未譯
        return "停止執行（Stop 除錯中斷）", "other"
    if m(r"logstop\b"):
        return "停止記錄日誌", "other"
    mm = m(r"randomize\b\s*(.*)$")
    if mm:
        # command.xml Randomize 數值：有種子參數時顯示出來
        seed = mm.group(1).strip()
        return ("初始化隨機數種子 %s" % seed if seed
                else "初始化隨機數種子"), "other"
    if m(r"getthreadid\b"):
        return "取得目前線程 ID", "other"
    # 裸關鍵字/函數（command.ini [Then]/[End]/[Exit]/[True]/[False]、
    # command.xml Date/Now/Time/ScriptEngine 等節點插入模板即裸寫）
    _bare = {"then": "條件成立", "end": "結束配對", "exit": "退出配對",
             "true": "真值", "false": "假值", "date": "得到當前日期",
             "now": "得到當前日期和時間", "time": "得到當前時間",
             "timer": "得到從0點以來的秒數",
             "scriptengine": "腳本引擎名稱",
             "scriptenginemajorversion": "腳本引擎主版本",
             "scriptengineminorversion": "腳本引擎次版本",
             "scriptenginebuildversion": "腳本引擎編譯版本"}
    if low in _bare:
        return _bare[low], "other"
    # 清單10：GetCursorShape(0) 裸呼叫原誤譯「調用副程式
    # GetCursorShape」（command.ini [GetCursorShape]、
    # STRING 61933 保留參數目前請用0）
    mm = m(r"getcursorshape\s*\(?\s*([^)]*)\)?\s*$")
    if mm:
        arg = mm.group(1).strip()
        return ("取得滑鼠形狀（方式 %s）" % arg if arg
                else "取得滑鼠形狀"), "mouse"
    # 清單10：VBS 函數裸呼叫（command.xml 函數節點，見
    # _VBS_FUNCTIONS 註解）原誤譯「調用副程式 Abs（…）」等
    _call = _single_call(s)
    if _call:
        label = _vbs_function_label(_call[0], _call[1])
        if label:
            return label, "other"
    mm = m(r"inputbox\s+(.+)$")
    if mm:
        return "彈出輸入框 %s" % mm.group(1), "other"

    # ---------- 插件命令（無 Call 或賦值右側在下方處理） ----------
    mm = m(r"(?:plugin\.)?([A-Za-z_][\w]*)\.([A-Za-z_][\w]*)\s*\((.*)\)\s*$")
    if mm and (low.startswith("plugin.") or
               mm.group(1).lower() in _PLUGIN_MODULES):
        return _translate_plugin(mm.group(1), mm.group(2), mm.group(3))

    # 插件無括號呼叫：Plugin.Window.Close hwnd / Window.Close hwnd
    mm = m(r"(?:plugin\.)?([A-Za-z_][\w]*)\.([A-Za-z_][\w]*)\s+(.+)$")
    if mm and (low.startswith("plugin.") or
               mm.group(1).lower() in _PLUGIN_MODULES):
        return _translate_plugin(mm.group(1), mm.group(2), mm.group(3))
    # With 區塊內 .方法（lib/網絡.qml：.Open/.Write xmlBody/.Close）
    mm = m(r"\.([A-Za-z_][\w]*)\s*(?:\((.*)\)|\s+(.+))?$")
    if mm:
        args = mm.group(2) if mm.group(2) is not None else (mm.group(3) or "")
        label = "調用物件方法 .%s" % mm.group(1)
        if args:
            label = "%s（%s）" % (label, args)
        return label, "other"
    # 物件方法呼叫：myfile.writeline(...)、myfile.Close、objFile.Write x、
    # xmlHttp.Open "Get", url, False、Err.Clear（範例/qml 實際寫法）
    mm = m(r'([A-Za-z_][\w]*)\.([A-Za-z_][\w]*)\s*(?:\((.*)\)|\s+(.+)|\s*(".+))?$')
    if mm and "=" not in s.split("(")[0]:
        args = mm.group(3) if mm.group(3) is not None else \
            (mm.group(4) or mm.group(5) or "")
        label = "調用物件方法 %s.%s" % (mm.group(1), mm.group(2))
        if args:
            label = "%s（%s）" % (label, args)
        return label, "other"
    # 裸副程式/API 呼叫：SetWindowLong 句柄, GWL_EXSTYLE, rtn（lib/API.qml）、
    # GetWindowText hwd, 標題, 255、子程序名(參數)
    mm = m(r"([A-Za-z_\u4e00-\u9fff][\w\u4e00-\u9fff]*)\s*\((.*)\)\s*$") or \
        m(r"([A-Za-z_\u4e00-\u9fff][\w\u4e00-\u9fff]*)\s+(.+)$")
    if mm and "=" not in s.split("(")[0] and \
            mm.group(1).lower() not in ("if", "elseif", "while", "for",
                                        "case", "select", "exit", "end"):
        return "調用副程式 %s（%s）" % (mm.group(1), mm.group(2)), "other"

    # ---------- 賦值 ----------
    mm = m(r"(set\s+)?([^\s=<>]+(?:\([^)]*\))?)\s*=\s*(.+)$")
    if mm and not re.search(r"[<>]", s.split("=")[0]):
        var, expr = mm.group(2), mm.group(3).strip()
        if mm.group(1):
            # command.xml Set 語句：Set 變量=對像
            # 清單10：Set x=CreateObject(...) 原只譯設定物件變數，
            # 補函數標籤（command.xml CreateObject/GetObject 節點）
            vm = _single_call(expr)
            if vm:
                label = _vbs_function_label(vm[0], vm[1])
                if label:
                    return "%s，存入物件變數 %s" % (label, var), "other"
            return "設定物件變數 %s = %s" % (var, expr), "other"
        elow = expr.lower()
        if elow.startswith("waitkey"):
            return "等待按任意鍵，保存到變數%s中" % var, "keyboard"
        if elow.startswith("getlastkey"):
            return "檢測上次按鍵，保存到變數%s中" % var, "keyboard"
        if elow.startswith("waitclick"):
            return "等待按滑鼠鍵，保存到變數%s中" % var, "mouse"
        if elow.startswith("getlastclick"):
            return "檢測上次按滑鼠鍵，保存到變數%s中" % var, "mouse"
        if elow.startswith("getpixelcolor"):
            return "取得指定點顏色，存入 %s（%s）" % (var, expr), "other"
        if elow.startswith("beginthread"):
            bm = re.match(r"beginthread\s*\(?\s*([^\s)]+)", expr, re.I)
            return ("啟動線程執行 %s，線程 ID 存入 %s"
                    % (bm.group(1) if bm else expr, var)), "other"
        if elow.startswith("getthreadid"):
            return "取得目前線程 ID，存入 %s" % var, "other"
        if elow.startswith("getcursorshape"):
            return "取得滑鼠形狀，存入 %s（%s）" % (var, expr), "mouse"
        lm = re.match(r"lib\.([^\s.]+)\.([^\s.(]+)\s*(?:\((.*)\))?\s*$",
                      expr, re.I)
        if lm:
            label = "調用命令庫 %s.%s" % (lm.group(1), lm.group(2))
            if lm.group(3):
                label = "%s（%s）" % (label, lm.group(3))
            return "%s，結果存入 %s" % (label, var), "other"
        if elow.startswith("inputbox"):
            return "彈出輸入框，輸入值存入 %s（%s）" % (var, expr), "other"
        if elow.startswith("msgbox"):
            # command.ini [MsgBox] 有回傳值（按下的按鈕）
            return "彈出窗口 %s，按鈕結果存入 %s" % (expr, var), "other"
        pm = re.match(r"(?:plugin\.)?([A-Za-z_][\w]*)\.([A-Za-z_][\w]*)\s*"
                      r"\((.*)\)\s*$", expr, re.I)
        if pm and (elow.startswith("plugin.") or
                   pm.group(1).lower() in _PLUGIN_MODULES):
            label, cat = _translate_plugin(pm.group(1), pm.group(2),
                                           pm.group(3))
            return "%s，結果存入 %s" % (label, var), cat
        # 清單10：賦值右側為 VBS 函數原只譯「設定變數 x =
        # Len(s)」等（command.xml 函數節點）；僅整段為單一
        # 函數呼叫時套用，運算式（如 Len(s)+1）不猜
        vm = _single_call(expr)
        if vm:
            label = _vbs_function_label(vm[0], vm[1])
            if label:
                return "%s，結果存入 %s" % (label, var), "other"
        return "設定變數 %s = %s" % (var, expr), "other"

    # 未知行回原文
    return s, "other"


def translate_script(code):
    """整段腳本 -> [(中文說明, 類別), ...]，與原行數一致。

    VBSBegin/VBSEnd 之間的行依 STRING108 模板標「（VBScript語句）」。
    """
    result = []
    in_vbs = False
    in_block_comment = False
    for line in (code or "").splitlines():
        stripped = line.strip()
        # 多行註釋 /* ... */（syntax.xml BLOCKS、whatsnew 9.10）：
        # 區塊內行一律注釋類別，不逐行誤譯成命令
        if in_block_comment:
            result.append((stripped[:-2].strip() or "多行注釋結束"
                           if stripped.endswith("*/") else stripped,
                           "comment"))
            if "*/" in stripped:
                in_block_comment = False
            continue
        if stripped.startswith("/*") and "*/" not in stripped[2:]:
            in_block_comment = True
            result.append(translate_line(line))
            continue
        if re.match(r"(?i)vbsbegin\b", stripped):
            in_vbs = True
            result.append(translate_line(line))
        elif re.match(r"(?i)vbsend\b", stripped):
            in_vbs = False
            result.append(translate_line(line))
        elif in_vbs and stripped:
            result.append(("（VBScript語句）%s" % stripped, "other"))
        else:
            result.append(translate_line(line))
    return result


# ---------- 普通視圖雙擊參數編輯（Step3） ----------
# parse_editable(line) -> dict 或 None：
#   {"kind": 種類, "title": 表單標題,
#    "fields": [(鍵, 標籤, 目前值), ...], "extra": 回寫需要的原始資訊}
# build_editable(spec, values) -> 新的腳本碼（不含縮排，含原行尾註釋）
# 支援：Delay、KeyPress/KeyDown/KeyUp（含 H/S 後綴）、MoveTo/MoveR、
# 滑鼠點擊類、MouseWheel、For 次數/For 範圍、MessageBox/MsgBox、
# TracePrint、SayString。其他行回 None（編輯器改跳原始檔案）。

_MOUSE_CMDS = {
    "leftclick": "LeftClick", "leftdoubleclick": "LeftDoubleClick",
    "leftdown": "LeftDown", "leftup": "LeftUp",
    "rightclick": "RightClick", "rightdoubleclick": "RightDoubleClick",
    "rightdown": "RightDown", "rightup": "RightUp",
    "middleclick": "MiddleClick", "middledoubleclick": "MiddleDoubleClick",
    "middledown": "MiddleDown",
    "middleup": "MiddleUp",
}
_KEY_CMDS = {"keypress": "KeyPress", "keydown": "KeyDown", "keyup": "KeyUp"}


def _spec(kind, title, fields, extra=None):
    return {"kind": kind, "title": title, "fields": fields,
            "extra": extra or {}}


def parse_editable(line):
    raw = (line or "").strip()
    if not raw or raw.startswith("//") or raw.startswith("'"):
        return None
    body, note = _strip_comment(raw)
    s = body.strip()
    if not s:
        return None
    # 清單10：冒號多語句行不提供單命令表單（原 Delay 100 :
    # LeftClick 1 把後半當延時欄位值，改值會破壞第二語句）；
    # 回 None 讓編輯器跳原始檔案（同其他不支援行）
    if len(_split_statements(s)) > 1:
        return None
    extra = {"note": note}
    # 清單14D：Call 子程序(參數) 參數表單（左欄插入形式）；
    # 須在通用剝 Call 前辨識，否則只剩 子程序() 無法辨識
    cm0 = re.match(r"call\s+([^\s(]+)\s*\((.*)\)\s*$", s, re.I)
    if cm0 and cm0.group(1).lower() not in (
            "findcolor", "findcolorex", "findcentercolor", "findpic",
            "findpicex", "messagebox", "msgbox", "delay"):
        return _spec("callsub", "調用副程式",
                     [("name", "副程式名稱", cm0.group(1)),
                      ("args", "參數（可空白）", cm0.group(2).strip())],
                     extra)
    # Call MessageBox("x") 等：剝 Call 辨識，回寫時保留（extra["call"]）
    cm = re.match(r"call\s+(.+)$", s, re.I)
    if cm:
        extra["call"] = True
        s = cm.group(1).strip()
    # 括號形式：Delay(100)、KeyPress("Tab",1)、LeftClick(1)、
    # MessageBox(Var1) 等正規化為裸寫辨識（回寫為裸寫，語意相同）
    pm = re.match(r"(delay|keypress[hs]?|keydown[hs]?|keyup[hs]?|"
                  r"moveto[hs]?|mover[hs]?|leftclick[hs]?|rightclick[hs]?|"
                  r"middleclick[hs]?|leftdoubleclick[hs]?|"
                  r"rightdoubleclick[hs]?|middledoubleclick[hs]?|"
                  r"leftdown[hs]?|leftup[hs]?|rightdown[hs]?|rightup[hs]?|"
                  r"middledown[hs]?|middleup[hs]?|mousewheel|messagebox|"
                  r"msgbox|traceprint|saystring|getcursorpos|setsimmode|"
                  r"runapp|findcolorex|findcentercolor|findcolor|"
                  r"findpicex|findpic)\s*\((.*)\)\s*$",
                  s, re.I | re.S)
    if pm:
        extra["paren"] = True
        s = "%s %s" % (pm.group(1), pm.group(2))

    def m(pattern):
        return re.match(pattern, s, re.I)

    # 清單15A：LogStart/LogStop/線程命令雙擊參數表單原缺
    # （parse_editable 回 None）；格式依 command.ini
    # [LogStart]/[StopThread] 等（推定表單標題用語）。
    mm = m(r"logstart\s+(.+)$")
    if mm:
        return _spec("logstart", "開始記錄日誌",
                     [("file", "日誌文件名", mm.group(1).strip())], extra)
    if m(r"logstop\s*$"):
        return _spec("logstop", "停止記錄日誌", [], extra)
    mm = m(r"(stopthread|pausethread|continuethread)\s+(.+)$")
    if mm:
        cmd = {"stopthread": "StopThread", "pausethread": "PauseThread",
               "continuethread": "ContinueThread"}[mm.group(1).lower()]
        title = {"StopThread": "停止線程", "PauseThread": "暫停線程",
                 "ContinueThread": "繼續線程"}[cmd]
        return _spec("thread", title,
                     [("tid", "線程ID", mm.group(2).strip())],
                     dict(extra, cmd=cmd))
    mm = m(r"beginthread\s+([^\s(]+)\s*$")
    if mm:
        return _spec("beginthread", "啟動線程",
                     [("name", "過程名", mm.group(1).strip())], extra)
    mm = m(r"delay\s+(.+)$")
    if mm:
        return _spec("delay", "延時", [("ms", "延時（毫秒）",
                                        mm.group(1).strip())], extra)
    mm = m(r"(keypress|keydown|keyup)([hs])?\s+(.+)$")
    if mm:
        args = _split_args(mm.group(3))
        if not args:
            return None
        cmd = _KEY_CMDS[mm.group(1).lower()] + (mm.group(2) or "").upper()
        verb = {"keypress": "按鍵", "keydown": "按下", "keyup": "彈起"}[
            mm.group(1).lower()]
        return _spec("key", "鍵盤%s" % verb,
                     [("key", "按鍵（鍵名或虛擬碼）", _unquote(args[0])),
                      ("count", "執行次數",
                       args[1] if len(args) > 1 else "1")],
                     dict(extra, cmd=cmd, quoted=args[0].startswith('"')))
    mm = m(r"(moveto|mover)([hs])?\s+(.+)$")
    if mm:
        args = _split_args(mm.group(3))
        if len(args) < 2:
            return None
        cmd = ("MoveTo" if mm.group(1).lower() == "moveto" else "MoveR") \
            + (mm.group(2) or "").upper()
        title = "滑鼠移動到座標" if cmd.startswith("MoveTo") else "滑鼠相對移動"
        return _spec("move", title,
                     [("x", "X 座標", args[0]), ("y", "Y 座標", args[1])],
                     dict(extra, cmd=cmd))
    mm = m(r"(%s)([hs])?\s*(.*)$" % "|".join(_MOUSE_CMDS))
    if mm:
        args = _split_args(mm.group(3))
        cmd = _MOUSE_CMDS[mm.group(1).lower()] + (mm.group(2) or "").upper()
        return _spec("mouse", _MOUSE_ACTIONS[mm.group(1).lower()],
                     [("count", "執行次數", args[0] if args else "1")],
                     dict(extra, cmd=cmd))
    mm = m(r"mousewheel\s+(.+)$")
    if mm:
        return _spec("wheel", "滑鼠滾輪",
                     [("delta", "滾動量（正上負下）", mm.group(1).strip())],
                     extra)
    mm = m(r"for\s+([A-Za-z_\u4e00-\u9fff][\w\u4e00-\u9fff]*)\s*=\s*"
           r"(.+?)\s+to\s+(.+?)(?:\s+step\s+(.+))?$")
    if mm:
        return _spec("for_range", "For 循環（範圍）",
                     [("var", "循環變數", mm.group(1)),
                      ("start", "起始值", mm.group(2).strip()),
                      ("end", "結束值", mm.group(3).strip()),
                      ("step", "步進（可空白）",
                       (mm.group(4) or "").strip())], extra)
    # 清單10：For Each 原不支援表單（syntax.xml Each/In 關鍵字、
    # VBS For Each 語法），補變數/集合兩欄位
    mm = m(r"for\s+each\s+([^\s]+)\s+in\s+(.+)$")
    if mm:
        return _spec("for_each", "For Each 循環",
                     [("var", "循環變數", mm.group(1)),
                      ("collection", "集合（運算式）",
                       mm.group(2).strip())], extra)
    mm = m(r"for\s+(.+)$")
    if mm and "each" not in s.lower():
        return _spec("for_count", "For 循環（次數）",
                     [("count", "循環次數", mm.group(1).strip())], extra)
    mm = m(r"(messagebox|msgbox)\s+(.+)$")
    if mm:
        cmd = "MessageBox" if mm.group(1).lower() == "messagebox" else "MsgBox"
        if cmd == "MsgBox":
            # 清單10：MsgBox 原單欄位塞全部參數（"x",0,"標題"），
            # 依 command.ini [MsgBox] {文字},{樣式},{標題} 分三欄，
            # 空樣式（"x",,"標題"）保留位置
            args = _split_args(mm.group(2))
            args += [""] * (3 - len(args))
            return _spec("msgbox", "彈出訊息框（MsgBox）",
                         [("text", "內容（運算式）", args[0]),
                          ("style", "樣式（可空白）", args[1]),
                          ("title", "標題（可空白）", args[2])],
                         dict(extra, cmd=cmd))
        return _spec("message", "彈出訊息框",
                     [("text", "內容（運算式）", mm.group(2).strip())],
                     dict(extra, cmd=cmd))
    mm = m(r"traceprint\s+(.+)$")
    if mm:
        return _spec("trace", "調試輸出",
                     [("text", "內容（運算式）", mm.group(1).strip())], extra)
    mm = m(r"saystring\s+(.+)$")
    if mm:
        return _spec("say", "輸入文字",
                     [("text", "內容（運算式）", mm.group(1).strip())], extra)
    # ---- 清單14D：左欄插入鈕產生的語句原多數無參數表單，
    # 普通檢視雙擊只能跳原始檔案；依 STRING 61933 簽名補齊
    mm = m(r"getcursorpos\s+(.+)$")
    if mm:
        args = _split_args(mm.group(1))
        if len(args) >= 2:
            return _spec("getcursorpos", "得到滑鼠位置",
                         [("xvar", "X 坐標變數", args[0]),
                          ("yvar", "Y 坐標變數", args[1])], extra)
    mm = m(r"([^=\s]+)\s*=\s*getcursorshape\s*\(\s*([^)]*)\)$")
    if mm:
        return _spec("getcursorshape", "得到滑鼠形狀",
                     [("var", "保存變數", mm.group(1)),
                      ("mode", "方式（預設 0）",
                       mm.group(2).strip() or "0")], extra)
    mm = m(r"([^=\s]+)\s*=\s*getpixelcolor\s*\(\s*([^,]+),\s*([^)]+)\)$")
    if mm:
        return _spec("getpixelcolor", "得到指定點顏色",
                     [("var", "返回值變數", mm.group(1)),
                      ("x", "X 坐標", mm.group(2).strip()),
                      ("y", "Y 坐標", mm.group(3).strip())], extra)
    mm = m(r"setsimmode\s+(.+)$")
    if mm:
        return _spec("setsimmode", "設置模擬方式",
                     [("mode", "方式（0普通/1硬體/2超級）",
                       mm.group(1).strip())], extra)
    mm = m(r"runapp\s+(.+)$")
    if mm:
        return _spec("runapp", "運行程式",
                     [("path", "程式路徑（運算式）",
                       mm.group(1).strip())], extra)
    mm = m(r"(goto|rem)\s+(\S+)$")
    if mm:
        cmd = "Goto" if mm.group(1).lower() == "goto" else "Rem"
        return _spec("label", "跳轉到標記" if cmd == "Goto" else "標記",
                     [("name", "標記名稱", mm.group(2))],
                     dict(extra, cmd=cmd))
    mm = m(r"ifcolor\s+(.+?)\s+then$")
    if mm:
        args = _split_args(mm.group(1))
        if len(args) >= 4:
            return _spec("ifcolor", "如果點顏色",
                         [("x", "X 坐標", args[0]),
                          ("y", "Y 坐標", args[1]),
                          ("color", "顏色（BGR）", _unquote(args[2])),
                          ("mode", "判斷方式（0等於/1不等於）", args[3])],
                         dict(extra, quoted=args[2].startswith('"')))
    mm = m(r"(findcolorex|findcentercolor|findcolor)\s+(.+)$")
    if mm:
        cmd = {"findcolor": "FindColor", "findcolorex": "FindColorEx",
               "findcentercolor": "FindCenterColor"}[mm.group(1).lower()]
        args = _split_args(mm.group(2))
        need = 9 if cmd == "FindColorEx" else 7
        if len(args) >= need:
            fields = [("left", "區域左邊", args[0]),
                      ("top", "區域上邊", args[1]),
                      ("right", "區域右邊", args[2]),
                      ("bottom", "區域下邊", args[3]),
                      ("color", "顏色（BGR）", _unquote(args[4]))]
            if cmd == "FindColorEx":
                fields += [("mode", "查找方式（0/1/2）", args[5]),
                           ("sim", "相似度（0.3-1）", args[6]),
                           ("outx", "輸出 X 變數", args[7]),
                           ("outy", "輸出 Y 變數", args[8])]
            else:
                fields += [("outx", "輸出 X 變數", args[5]),
                           ("outy", "輸出 Y 變數", args[6])]
            return _spec("findcolor", "找色（%s）" % cmd, fields,
                         dict(extra, cmd=cmd,
                              quoted=args[4].startswith('"')))
    mm = m(r"(findpicex|findpic)\s+(.+)$")
    if mm:
        cmd = "FindPicEx" if mm.group(1).lower() == "findpicex" \
            else "FindPic"
        args = _split_args(mm.group(2))
        need = 9 if cmd == "FindPicEx" else 8
        if len(args) >= need:
            fields = [("left", "區域左邊", args[0]),
                      ("top", "區域上邊", args[1]),
                      ("right", "區域右邊", args[2]),
                      ("bottom", "區域下邊", args[3]),
                      ("file", "圖片路徑", _unquote(args[4])),
                      ("sim", "相似度（0.5-1）", args[5])]
            if cmd == "FindPicEx":
                fields += [("transparent", "透明色（可空白）",
                            _unquote(args[6])),
                           ("outx", "輸出 X 變數", args[7]),
                           ("outy", "輸出 Y 變數", args[8])]
            else:
                fields += [("outx", "輸出 X 變數", args[6]),
                           ("outy", "輸出 Y 變數", args[7])]
            return _spec("findpic", "找圖（%s）" % cmd, fields,
                         dict(extra, cmd=cmd))
    mm = m(r"uservar\s+([^=\s]+)\s*=\s*(\S+)\s+\"([^\"]*)\"$")
    if mm and "droplist" not in s.lower():
        return _spec("uservar", "使用者定義變數",
                     [("var", "變數名稱", mm.group(1)),
                      ("default", "預設值", mm.group(2)),
                      ("desc", "說明", mm.group(3))], extra)
    mm = m(r"(?:([^=\s]+)\s*=\s*)?(waitkey|waitclick)\s*(\(\s*\))?$")
    if mm:
        cmd = "WaitKey" if mm.group(2).lower() == "waitkey" else "WaitClick"
        return _spec("waitkey", "等待按鍵" if cmd == "WaitKey"
                     else "等待滑鼠鍵",
                     [("var", "保存代碼變數（可空白）",
                       mm.group(1) or "")],
                     dict(extra, cmd=cmd))
    return None


def build_editable(spec, values):
    """依表單值組回腳本碼；values 為 {欄位鍵: 字串}。"""
    kind = spec["kind"]
    extra = spec.get("extra") or {}

    def v(key, default=""):
        return str(values.get(key, default)).strip() or default

    if kind == "delay":
        code = "Delay %s" % v("ms", "100")
    elif kind == "key":
        key = v("key", "Tab")
        # 原行引號鍵名（"F11"）回寫加引號；原行運算式/變數鍵
        # （KeyPress key(0),1、KeyPress Clng(輔助(1)),1、KeyPress jn1,1）
        # 不可加引號，否則變成字串字面值、行為全變。
        if extra.get("quoted"):
            key = '"%s"' % key.strip('"')
        code = "%s %s,%s" % (extra.get("cmd", "KeyPress"), key,
                             v("count", "1"))
    elif kind == "move":
        code = "%s %s,%s" % (extra.get("cmd", "MoveTo"),
                             v("x", "0"), v("y", "0"))
    elif kind == "mouse":
        code = "%s %s" % (extra.get("cmd", "LeftClick"), v("count", "1"))
    elif kind == "wheel":
        code = "MouseWheel %s" % v("delta", "1")
    elif kind == "for_count":
        code = "For %s" % v("count", "1")
    elif kind == "for_range":
        code = "For %s = %s To %s" % (v("var", "i"), v("start", "1"),
                                       v("end", "10"))
        if v("step"):
            code += " Step %s" % v("step")
    elif kind == "for_each":
        code = "For Each %s In %s" % (v("var", "item"),
                                       v("collection", "集合"))
    elif kind == "msgbox":
        # 尾端空白欄位省略，中間空樣式保留逗號位置
        parts = [v("text", '"訊息"'), v("style"), v("title")]
        while len(parts) > 1 and not parts[-1]:
            parts.pop()
        code = "MsgBox %s" % ",".join(parts)
    elif kind == "message":
        code = "%s %s" % (extra.get("cmd", "MessageBox"),
                          v("text", '"訊息"'))
    elif kind == "trace":
        code = "TracePrint %s" % v("text", '"訊息"')
    elif kind == "say":
        code = "SayString %s" % v("text", '"文字"')
    # ---- 清單14D 新增表單回寫
    elif kind == "callsub":
        code = "Call %s(%s)" % (v("name", "子程序"), v("args"))
    elif kind == "getcursorpos":
        code = "GetCursorPos %s,%s" % (v("xvar", "x"), v("yvar", "y"))
    elif kind == "getcursorshape":
        code = "%s = GetCursorShape(%s)" % (v("var", "var"),
                                            v("mode", "0"))
    elif kind == "getpixelcolor":
        code = "%s = GetPixelColor(%s, %s)" % (v("var", "GetColor"),
                                               v("x", "0"), v("y", "0"))
    elif kind == "setsimmode":
        code = "SetSimMode %s" % v("mode", "0")
    elif kind == "runapp":
        code = "RunApp %s" % v("path", '"notepad.exe"')
    elif kind == "label":
        code = "%s %s" % (extra.get("cmd", "Goto"), v("name", "標記1"))
    elif kind == "ifcolor":
        color = v("color", "0000FF")
        if extra.get("quoted", True):
            color = '"%s"' % color.strip('"')
        code = "IfColor %s,%s,%s,%s Then" % (
            v("x", "0"), v("y", "0"), color, v("mode", "0"))
    elif kind == "findcolor":
        color = v("color", "0000FF")
        if extra.get("quoted", True):
            color = '"%s"' % color.strip('"')
        parts = [v("left", "0"), v("top", "0"), v("right", "1024"),
                 v("bottom", "768"), color]
        if extra.get("cmd") == "FindColorEx":
            parts += [v("mode", "0"), v("sim", "0.9")]
        parts += [v("outx", "intX"), v("outy", "intY")]
        code = "%s %s" % (extra.get("cmd", "FindColor"),
                          ",".join(parts))
    elif kind == "findpic":
        parts = [v("left", "0"), v("top", "0"), v("right", "1024"),
                 v("bottom", "768"),
                 '"%s"' % v("file", "圖片.bmp").strip('"'),
                 v("sim", "0.9")]
        if extra.get("cmd") == "FindPicEx":
            parts.append('"%s"' % v("transparent").strip('"'))
        parts += [v("outx", "intX"), v("outy", "intY")]
        code = "%s %s" % (extra.get("cmd", "FindPic"), ",".join(parts))
    elif kind == "uservar":
        code = 'UserVar %s=%s "%s"' % (
            v("var", "Var1"), v("default", "0"),
            v("desc").replace('"', '""'))
    elif kind == "logstart":
        code = "LogStart %s" % v("file", '"log.txt"')
    elif kind == "logstop":
        code = "LogStop"
    elif kind == "thread":
        code = "%s %s" % (extra.get("cmd", "StopThread"), v("tid", "1"))
    elif kind == "beginthread":
        code = "BeginThread %s" % v("name", "子程序")
    elif kind == "waitkey":
        cmd = extra.get("cmd", "WaitKey")
        code = ("%s = %s()" % (v("var"), cmd)) if v("var") else cmd
    else:
        raise ValueError("不支援的編輯種類：%s" % kind)
    if extra.get("paren") and " " in code:
        cmd, args = code.split(" ", 1)
        code = "%s(%s)" % (cmd, args)
    if extra.get("call"):
        code = "Call " + code
    if extra.get("note"):
        code += "  // " + extra["note"]
    return code


# 主程式 STRING 108 普通視圖模板全表（Step14A 核對：此前僅散用於
# 各 translate 分支，無全表可稽核）。順序照原文；%s 為參數插入點。
NORMAL_VIEW_TEMPLATES = (
    "按鍵", "按住", "彈起",
    "硬體模擬按鍵", "硬體模擬按住", "硬體模擬彈起",
    "超級模擬按鍵", "超級模擬按住", "超級模擬彈起",
    "左鍵單擊", "右鍵單擊", "中鍵單擊", "左鍵雙擊",
    "左鍵按下", "左鍵彈起", "右鍵按下", "右鍵彈起",
    "硬體模擬左鍵單擊", "硬體模擬右鍵單擊", "硬體模擬中鍵單擊",
    "硬體模擬左鍵雙擊", "硬體模擬左鍵按下", "硬體模擬左鍵彈起",
    "硬體模擬右鍵按下", "硬體模擬右鍵彈起",
    "超級模擬左鍵單擊", "超級模擬右鍵單擊", "超級模擬中鍵單擊",
    "超級模擬左鍵雙擊", "超級模擬左鍵按下", "超級模擬左鍵彈起",
    "超級模擬右鍵按下", "超級模擬右鍵彈起",
    "滑鼠移到", "滑鼠相對移動", "滑鼠滾輪滾動",
    "硬體模擬滑鼠移動", "硬體模擬滑鼠相對移動",
    "超級模擬滑鼠移動", "超級模擬滑鼠相對移動",
    "保存滑鼠位置", "恢復滑鼠位置", "鎖定滑鼠位置", "解除滑鼠鎖定",
    "等待按任意鍵", "檢測上次按鍵", "等待按滑鼠鍵", "檢測上次按滑鼠鍵",
    "延時", "彈出窗口 ", "響一聲", "輸入文本 ",
    "副程式 ", "標記 ",
    "如果運算式 (%s) 為真,則", "如果 (%s,%s) 的顏色%s #%s 則",
    "否則", "否則如果(%s)為真,則", "條件結束",
    "如果運算式 (%s) 為真,則循環執行", "循環 %s 遍",
    "循環結束", "循環結束", "跳轉到標記 ", "調用副程式 ",
    "副程式結束,回到調用處", "腳本停止運行", "導入程式檔 ",
    "開始VBScript塊", "結束VBScript塊", "（VBScript語句）",
    "調用外部VBScript副程式 ", "調用插件命令 ",
    "使用者定義變數 ", "展開附件 ",
    "在調試狀態下向調試視窗輸出 ", "設置模擬方式 ",
)
