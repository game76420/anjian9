# -*- coding: utf-8 -*-
"""按鍵精靈9 Python 復刻版 — Q 語言 / VBScript 直譯引擎。

純標準函式庫，不 import tkinter。UI 透過 callback 注入 MessageBox/InputBox/
TracePrint。鍵盤滑鼠螢幕等動作全部經 backend（見 qm_win32.Backend 介面），
插件命令轉交 qm_plugins.call_plugin(engine, name, method, refs)。

語言要點（依原版範例腳本證據）：
- 大小寫不分、中文識別字、// 與 ' 與 /* */ 註釋、Rem 標籤、冒號分隔多句
- Sub/Function 預設 ByRef；過程內 Dim 為私有、未 Dim 賦值為全域
- For 次數循環、IfColor、FindColor/FindPic（BGR 顏色、ByRef 輸出座標）
- UserVar / DropList、Import 命令庫、BeginThread 多線程、OnScriptExit 事件
"""
import base64
import configparser
import datetime
from decimal import Decimal, ROUND_HALF_EVEN
import fnmatch
import json
import math
import os
import random
import re
import struct
import subprocess
import sys
import threading
import time

from qm_script import parse_key, parse_uservars, decode_text

__all__ = ["QMEngine", "QMError", "Ref", "check_syntax", "Empty", "Null",
           "EMPTY", "NULL", "to_string", "to_number", "truthy",
           "SYNTAX_KEYWORDS"]

# doc/syntax.xml <KEYWORDS> 原文順序（141 個；檔案中第 142 個 "while"
# 位於 OUTLINE_DATA 的 XML 註解內，非關鍵字表成員）。CaseSensitive=False、
# Color=0000ff。供編輯器高亮/補全對齊用，勿自行增刪拼字。
SYNTAX_KEYWORDS = (
    "KeyPress", "KeyDown", "KeyUp", "KeyPressH", "KeyDownH", "KeyUpH",
    "KeyPressS", "KeyDownS", "KeyUpS", "WaitKey", "GetLastKey",
    "LeftClick", "LeftClickH", "LeftClickS", "LeftDoubleClick",
    "LeftDoubleClickH", "LeftDoubleClickS", "LeftDown", "LeftDownH",
    "LeftDownS", "LeftUp", "LeftUpH", "LeftUpS", "RightClick",
    "RightClickH", "RightClickS", "RightDown", "RightDownH", "RightDownS",
    "RightUp", "RightUpH", "RightUpS", "MiddleClick", "MiddleClickH",
    "MiddleClickS", "MoveTo", "MoveToH", "MoveToS", "MoveR", "MoveRH",
    "MoveRS", "WaitClick", "GetLastClick", "MouseWheel", "SaveMousePos",
    "RestoreMousePos", "LockMouse", "UnlockMouse", "GetCursorPos",
    "GetCursorShape", "MsgBox", "Beep", "Import", "VBSBegin", "VBSEnd",
    "Dim", "ReDim", "Private", "Public", "Erase", "True", "False", "Set",
    "Const", "Declare", "As", "Alias", "With", "Sub", "Function", "Event",
    "Call", "Rem", "Goto", "Do", "Loop", "Until", "If", "IfColor", "Then",
    "ElseIf", "Else", "Or", "And", "While", "Wend", "Select", "Case",
    "Exit", "End", "For", "To", "Step", "Next", "Each", "In", "EndScript",
    "ExitScript", "RestartScript", "GetPixelColor", "FindColor",
    "FindCenterColor", "FindColorEx", "ReadMemory", "FindPic", "FindPicEx",
    "RunApp", "SetSimMode", "UserVar", "Delay", "MessageBox", "SayString",
    "PutAttachment", "TracePrint", "LogStart", "LogStop", "DimEnv",
    "Global", "BeginThread", "StopThread", "PauseThread", "ContinueThread",
    "GetThreadID", "Plugin", "Lib", "File", "Pic", "Msg", "Sys", "Net",
    "Web", "Office", "Bkgnd", "Color", "Media", "Window", "Memory",
    "Encrypt", "Console", "BkgndColor", "GetSysInfo",
)


# ================================================================ 錯誤與值
class QMError(Exception):
    """腳本錯誤，帶行號（0 表示未知）。"""

    def __init__(self, message, line=0, err_number=0, err_source=""):
        super().__init__(message)
        self.message = message
        self.line = line or 0
        self.err_number = err_number  # Err.Raise 指定編號（0=一般錯誤）
        self.err_source = err_source

    def __str__(self):
        if self.line:
            return "第 %d 行：%s" % (self.line, self.message)
        return self.message


def _err_number_for(exc):
    """Step16C：VBScript Err.Number 對映（原一律 1，腳本無法分辨）。
    11 除以零、13 型別不符、9 索引超出範圍、6 溢位、35 未定義過程、
    424 需要物件、438 物件不支援屬性/方法、53 找不到檔案、5 無效呼叫。"""
    msg = getattr(exc, "message", str(exc))
    table = (("除以零", 11), ("索引超出範圍", 9), ("溢位", 6),
             # 清單7：CreateObject 失敗 VBScript Err 429
             # （ActiveX 元件無法建立物件），原回 1。
             ("不支援的 CreateObject", 429), ("CreateObject 失敗", 429),
             ("未定義的函數或命令", 35), ("找不到檔案", 53),
             ("找不到", 53), ("需要物件", 424), ("沒有方法", 438),
             ("沒有屬性", 438), ("型別不符", 13), ("不是數字", 13),
             ("不可轉成", 13), ("無法辨識的日期", 13),
             ("參數過多", 5), ("缺少參數", 5), ("需要 %d", 5),
             # 清單8：VBScript Err.Number 細分（原一律 1）：
             # 5 無效程序呼叫（Sqr/Log/字串長度等參數域錯誤）、
             # 457 Dictionary 重複鍵、32811 Dictionary 無此鍵（推定）、
             # 5017 RegExp 樣式錯誤（推定）、58 檔案已存在、53 檔案不存在
             ("不可為負數", 5), ("必須大於 0", 5), ("起始位置須", 5),
             ("參數須為", 5), ("長度不可", 5), ("格式錯誤", 5),
             ("已有相同的鍵", 457), ("Dictionary 沒有鍵", 32811),
             ("RegExp 樣式錯誤", 5017), ("檔案已存在", 58),
             ("檔案不存在", 53), ("資料夾不存在", 76),
             ("資料夾已存在", 58), ("陣列維度不存在", 9),
             ("不可變更", 5), ("模式須為", 5), ("不認識的時間間隔", 5),
             ("須為 1 或 2", 5), ("需要文字模式", 5),
             ("需要二進位模式", 5), ("尚未 Open", 5),
             ("已關閉", 52), ("只能改變最後一維", 5))
    for needle, number in table:
        if needle in msg:
            return number
    if "需要" in msg and "參數" in msg:
        return 5
    return 1


class _Empty:
    def __bool__(self):
        return False

    def __repr__(self):
        return "Empty"


class _Null:
    def __bool__(self):
        return False

    def __repr__(self):
        return "Null"


EMPTY = _Empty()
NULL = _Null()


class _Missing:
    """清單8：Optional 參數未傳入標記。IsMissing(明確傳 Empty)=False、
    IsMissing(未傳)=True；原兩者皆存 EMPTY 無法分辨。其他語境同 Empty。"""
    def __bool__(self):
        return False

    def __repr__(self):
        return "Empty"


MISSING = _Missing()


class _TypedInt(int):
    """清單8：CByte/CInt/CLng 回傳值保留 Variant 子型別，
    VarType/TypeName 依 VBScript 標準（Byte17/Integer2/Long3）；
    原一律回 Python int，VarType(CByte(1)) 誤回 3、TypeName 誤回 Long。"""
    def __new__(cls, value, vartype, typename):
        obj = int.__new__(cls, value)
        obj.qm_vartype = vartype
        obj.qm_typename = typename
        return obj


class _TypedFloat(float):
    """清單8：CSng/CCur/CDbl 子型別（Single4/Currency6/Double5）。"""
    def __new__(cls, value, vartype, typename):
        obj = float.__new__(cls, value)
        obj.qm_vartype = vartype
        obj.qm_typename = typename
        return obj
Empty = EMPTY
Null = NULL


class Ref:
    """ByRef 傳遞用：value 屬性可讀可寫，寫回原變數/陣列元素/物件成員。"""

    __slots__ = ("_get", "_set")

    def __init__(self, getter, setter=None):
        self._get = getter
        self._set = setter

    @property
    def value(self):
        return self._get()

    @value.setter
    def value(self, v):
        if self._set is None:
            raise QMError("此參數不可寫回（不是變數）")
        self._set(v)

    @staticmethod
    def of_value(v):
        box = [v]
        return Ref(lambda: box[0], lambda x: box.__setitem__(0, x))


class _DynamicArray(list):
    """Dim a() 動態陣列標記（Erase 後釋放，VBScript 語意）。"""


class _ErasedArray(list):
    """Erase 後的動態陣列：UBound/索引應報索引超出範圍。"""


def copy_array(value):
    """VBScript 陣列賦值/ByVal 傳遞為複製（巢狀陣列一併複製）。"""
    if isinstance(value, list):
        return [copy_array(item) for item in value]
    return value


def array_get(base, args, line=0):
    """多維陣列讀取：Dim a(2,3) 以巢狀 list 儲存，逐維索引。"""
    value = base
    for arg in args:
        if not isinstance(value, list):
            raise QMError("陣列維度不符：索引參數過多", line)
        # Step14E：VBScript 陣列索引轉 Long 用銀行家捨入（a(1.6)=a(2)），
        # 原 int() 截斷與 CInt/字串函數不一致（範例 Cor(s)/MyArray(i) 皆整數，
        # 但 sin/cos 座標類浮點索引應同 VB 語意）。
        idx = _bankers_int(arg, line)
        if idx < 0 or idx >= len(value):
            raise QMError("陣列索引超出範圍：%d（大小 %d）"
                          % (idx, len(value)), line)
        value = value[idx]
    return value


def array_ref(base, args, line=0):
    """多維陣列元素 Ref（可寫回）。"""
    if not args:
        raise QMError("陣列索引需要參數", line)
    parent = array_get(base, args[:-1], line) if len(args) > 1 else base
    if not isinstance(parent, list):
        raise QMError("陣列維度不符：索引參數過多", line)
    idx = _bankers_int(args[-1], line)
    if idx < 0 or idx >= len(parent):
        raise QMError("陣列索引超出範圍：%d（大小 %d）"
                      % (idx, len(parent)), line)
    return Ref(lambda: parent[idx],
               lambda v: parent.__setitem__(idx, copy_array(v)))


def to_number(v, line=0):
    """Variant → 數字（VBScript 語意：True=-1、Empty=0）。"""
    if isinstance(v, bool):
        return -1 if v else 0
    if isinstance(v, (int, float)):
        # 清單15A：Inf/NaN（1e400 字面值、CDbl("1e400")、運算溢位）
        # 原洩漏 Python OverflowError/ValueError 英文例外；VBScript
        # Double 溢位應為繁中 QMError（推定錯誤形式）。
        if isinstance(v, float) and not math.isfinite(v):
            raise QMError("溢位：數值超出 Double 範圍", line)
        return v
    if v is EMPTY or v is MISSING:
        return 0
    if v is NULL:
        raise QMError("Null 值不可轉成數字", line)
    if isinstance(v, datetime.datetime):
        base = datetime.datetime(1899, 12, 30)
        return (v - base).total_seconds() / 86400.0
    if isinstance(v, datetime.date):
        return to_number(datetime.datetime(v.year, v.month, v.day), line)
    if isinstance(v, str):
        s = v.strip()
        if s == "":
            raise QMError("空字串不可轉成數字", line)
        low = s.lower()
        if low == "true":
            return -1
        if low == "false":
            return 0
        m = re.fullmatch(r"([+-]?)&[hH]([0-9a-fA-F]+)", s)
        if m:
            return (-1 if m.group(1) == "-" else 1) * int(m.group(2), 16)
        m = re.fullmatch(r"([+-]?)&[oO]([0-7]+)", s)
        if m:
            return (-1 if m.group(1) == "-" else 1) * int(m.group(2), 8)
        try:
            if re.fullmatch(r"[+-]?\d+", s):
                return int(s)
            value = float(s)
            if not math.isfinite(value):
                raise QMError("溢位：數值超出 Double 範圍", line)
            return value
        except ValueError:
            raise QMError("型別不符：'%s' 不是數字" % v, line)
    raise QMError("型別不符：不可轉成數字", line)


def _bankers_int(v, line=0):
    """VBScript 浮點轉整數：銀行家捨入（.5 向偶數）。"""
    n = to_number(v, line)
    if isinstance(n, bool):
        return -1 if n else 0
    return int(Decimal(str(n)).quantize(Decimal("1"),
                                          rounding=ROUND_HALF_EVEN))


def _fmt_number(v):
    if isinstance(v, float) and not math.isfinite(v):
        raise QMError("溢位：數值超出 Double 範圍")
    if isinstance(v, float):
        if v == int(v) and abs(v) < 1e15:
            return str(int(v))
        return ("%.15g" % v)
    return str(v)


def to_string(v, line=0):
    """Variant → 字串（VBScript 語意）。"""
    if isinstance(v, str):
        return v
    if isinstance(v, (bytes, bytearray)):
        # 清單8：XMLHTTP.responseBody / ADO 二進位讀取的 bytes
        # 轉字串原報「物件不可轉成字串」；以 decode_text 解碼。
        return decode_text(bytes(v))
    if v is EMPTY or v is MISSING:
        return ""
    if v is NULL:
        raise QMError("Null 值不可轉成字串", line)
    if isinstance(v, bool):
        return "True" if v else "False"
    if isinstance(v, (int, float)):
        return _fmt_number(v)
    if isinstance(v, datetime.datetime):
        if v.hour == v.minute == v.second == 0:
            return "%d/%d/%d" % (v.year, v.month, v.day)
        return "%d/%d/%d %d:%02d:%02d" % (v.year, v.month, v.day,
                                           v.hour, v.minute, v.second)
    if isinstance(v, datetime.date):
        return "%d/%d/%d" % (v.year, v.month, v.day)
    if isinstance(v, list):
        raise QMError("型別不符：陣列不可轉成字串", line)
    if hasattr(v, "qm_default_string"):
        return v.qm_default_string()
    raise QMError("型別不符：物件不可轉成字串", line)


def truthy(v, line=0):
    if isinstance(v, bool):
        return v
    if v is EMPTY or v is MISSING or v is NULL:
        return False
    if isinstance(v, (int, float)):
        return v != 0
    if isinstance(v, str):
        low = v.strip().lower()
        if low == "true":
            return True
        if low == "false" or low == "":
            return False
        return to_number(v, line) != 0
    return bool(v)


def _is_number_like(v):
    return isinstance(v, (int, float, bool)) or v is EMPTY


def _compare(a, b, line=0, text=False):
    """回傳 -1/0/1；Null 參與比較回傳 None。
    text=True 為 Option Compare Text（VBScript）：字串不分大小寫。"""
    if a is NULL or b is NULL:
        return None
    if a is EMPTY and b is EMPTY:
        return 0
    if a is EMPTY:
        a = "" if isinstance(b, str) else (False if isinstance(b, bool) else 0)
    if b is EMPTY:
        b = "" if isinstance(a, str) else (False if isinstance(a, bool) else 0)
    if isinstance(a, (datetime.datetime, datetime.date)) or \
            isinstance(b, (datetime.datetime, datetime.date)):
        try:
            na, nb = to_number(a, line), to_number(b, line)
            return (na > nb) - (na < nb)
        except QMError:
            pass
    if _is_number_like(a) and _is_number_like(b):
        na, nb = to_number(a, line), to_number(b, line)
        return (na > nb) - (na < nb)
    if isinstance(a, str) and isinstance(b, str):
        if text:
            a, b = a.casefold(), b.casefold()
        return (a > b) - (a < b)
    if _is_number_like(a) and isinstance(b, str):
        try:
            nb = to_number(b, line)
            na = to_number(a, line)
            return (na > nb) - (na < nb)
        except QMError:
            return -1          # VBScript：數字小於字串
    if isinstance(a, str) and _is_number_like(b):
        try:
            na = to_number(a, line)
            nb = to_number(b, line)
            return (na > nb) - (na < nb)
        except QMError:
            return 1
    sa, sb = to_string(a, line), to_string(b, line)
    return (sa > sb) - (sa < sb)


def _values_equal(a, b, line=0, text=False):
    if a is EMPTY and b is EMPTY:
        return True
    if a is EMPTY:
        b = 0 if _is_number_like(b) else ("" if isinstance(b, str) else b)
        a = 0 if _is_number_like(b) else ""
    if b is EMPTY:
        return _values_equal(b, a, line, text)
    c = _compare(a, b, line, text)
    return c == 0


# ================================================================ 詞法分析
class _Tok:
    __slots__ = ("type", "value", "line")

    def __init__(self, type_, value, line):
        self.type, self.value, self.line = type_, value, line

    def __repr__(self):
        return "<%s %r L%d>" % (self.type, self.value, self.line)


def _lex(code):
    toks = []
    i, n, line = 0, len(code), 1
    while i < n:
        ch = code[i]
        if ch in " \t\r\f\v":
            i += 1
            continue
        if ch == "\n":
            toks.append(_Tok("nl", "\n", line))
            line += 1
            i += 1
            continue
        if code.startswith("//", i) or ch == "'":
            while i < n and code[i] != "\n":
                i += 1
            continue
        if code.startswith("/*", i):
            end = code.find("*/", i + 2)
            if end < 0:
                raise QMError("多行注釋 /* 沒有結束的 */", line)
            line += code[i:end].count("\n")
            i = end + 2
            continue
        if ch == '"':
            j = i + 1
            buf = []
            while True:
                if j >= n or code[j] == "\n":
                    raise QMError("字串沒有結束的引號", line)
                if code[j] == '"':
                    if j + 1 < n and code[j + 1] == '"':
                        buf.append('"')
                        j += 2
                        continue
                    j += 1
                    break
                buf.append(code[j])
                j += 1
            toks.append(_Tok("str", "".join(buf), line))
            i = j
            continue
        if ch == "#":
            end = code.find("#", i + 1)
            if end > i and "\n" not in code[i:end]:
                toks.append(_Tok("date", code[i + 1:end].strip(), line))
                i = end + 1
                continue
            raise QMError("日期常值格式錯誤", line)
        if ch == "&" and i + 1 < n and code[i + 1] in "HhOo":
            kind = code[i + 1].lower()
            j = i + 2
            while j < n and (code[j].isalnum()):
                j += 1
            try:
                val = int(code[i + 2:j] or "0", 16 if kind == "h" else 8)
            except ValueError:
                raise QMError("十六/八進位數字格式錯誤", line)
            toks.append(_Tok("num", val, line))
            i = j
            continue
        if ch.isdigit() or (ch == "." and i + 1 < n and code[i + 1].isdigit()):
            m = re.match(r"\d+(?:\.\d*)?(?:[eE][+-]?\d+)?|\.\d+(?:[eE][+-]?\d+)?",
                         code[i:])
            text = m.group(0)
            val = float(text) if ("." in text or "e" in text.lower()) else int(text)
            toks.append(_Tok("num", val, line))
            i += len(text)
            continue
        if ch == "[":
            end = code.find("]", i)
            if end < 0:
                raise QMError("識別字 [ 沒有結束的 ]", line)
            toks.append(_Tok("id", code[i + 1:end], line))
            i = end + 1
            continue
        if ch == "_" and (i + 1 >= n or code[i + 1] in " \t\r\n"):
            # 行續：_ 後接換行
            j = i + 1
            while j < n and code[j] in " \t\r":
                j += 1
            if j < n and code[j] == "\n":
                line += 1
                i = j + 1
                continue
        if ch in "：，（）":
            # Step16C：全形標點（command.ini [UserVar] DropList 舉例
            # 全形冒號；中文輸入法常見全形逗號/括號）正規化為半形運算子，
            # 原被詞法當識別字（如「：0」）而語法錯誤。
            toks.append(_Tok("op", {"：": ":", "，": ",",
                                    "（": "(", "）": ")"}[ch], line))
            i += 1
            continue
        if ch.isalpha() or ch == "_" or ord(ch) >= 128:
            j = i
            while j < n and (code[j].isalnum() or code[j] == "_" or
                             ord(code[j]) >= 128):
                j += 1
            toks.append(_Tok("id", code[i:j], line))
            i = j
            continue
        two = code[i:i + 2]
        if two in ("<=", ">=", "<>", ":="):
            toks.append(_Tok("op", two, line))
            i += 2
            continue
        if ch in "=<>+-*/\\^&(),:.{}|;!":
            toks.append(_Tok("op", ch, line))
            i += 1
            continue
        raise QMError("無法辨識的字元：%r" % ch, line)
    toks.append(_Tok("eof", "", line))
    return toks


# ================================================================ 語法分析
# 節點皆為 tuple，第一個元素為種類字串，第二個為行號。
class _Parser:
    def __init__(self, code):
        self.toks = _lex(code)
        self.pos = 0
        self._in_vbs = False   # VBSBegin..VBSEnd 塊內（清單34C Stop 定版）

    # ---- 基本操作
    def peek(self, off=0):
        idx = min(self.pos + off, len(self.toks) - 1)
        return self.toks[idx]

    def next(self):
        t = self.toks[self.pos]
        if self.pos < len(self.toks) - 1:
            self.pos += 1
        return t

    def word(self, off=0):
        t = self.peek(off)
        return t.value.lower() if t.type == "id" else None

    def accept_word(self, w):
        if self.word() == w:
            self.next()
            return True
        return False

    def expect_word(self, w):
        if not self.accept_word(w):
            t = self.peek()
            raise QMError("語法錯誤：預期 %s，遇到 %r" % (w, t.value), t.line)

    def accept_op(self, op):
        t = self.peek()
        if t.type == "op" and t.value == op:
            self.next()
            return True
        return False

    def expect_op(self, op):
        if not self.accept_op(op):
            t = self.peek()
            raise QMError("語法錯誤：預期 '%s'，遇到 %r" % (op, t.value), t.line)

    def at_eol(self):
        t = self.peek()
        return t.type in ("nl", "eof") or (t.type == "op" and t.value == ":")

    def skip_sep(self):
        while self.peek().type == "nl" or \
                (self.peek().type == "op" and self.peek().value in (":", ";")):
            self.next()

    def skip_to_eol(self):
        while self.peek().type not in ("nl", "eof"):
            self.next()

    # ---- 區塊
    def parse_program(self):
        stmts = self.parse_block(set())
        self.skip_sep()
        if self.peek().type != "eof":
            t = self.peek()
            raise QMError("語法錯誤：多餘的 %r" % t.value, t.line)
        return stmts

    def _at_terminator(self, terms):
        w = self.word()
        if w is None:
            return False
        if w in terms:
            return True
        w2 = self.word(1)
        if w2 and (w + " " + w2) in terms:
            return True
        if w.startswith("end") and ("end " + w[3:]) in terms:
            return True          # EndIf / EndSub 等連寫
        return False

    def accept_end(self, word):
        """接受 End If 或 EndIf 兩種寫法。"""
        if self.word() == "end" + word:
            self.next()
            return True
        if self.word() == "end" and self.word(1) == word:
            self.next()
            self.next()
            return True
        return False

    def expect_end(self, word):
        if not self.accept_end(word):
            t = self.peek()
            raise QMError("語法錯誤：預期 End %s，遇到 %r" % (word, t.value),
                          t.line)

    def parse_block(self, terms):
        stmts = []
        while True:
            self.skip_sep()
            if self.peek().type == "eof" or self._at_terminator(terms):
                return stmts
            stmt = self.parse_statement()
            if stmt is not None:
                stmts.append(stmt)
            if not self.at_eol() and self.peek().type != "eof" and \
                    not self._at_terminator(terms):
                t = self.peek()
                raise QMError("語法錯誤：一句結束後遇到 %r" % t.value, t.line)

    def parse_inline(self):
        """單行 If 的 Then/Else 後：解析到行尾或 Else 為止的句子清單。"""
        stmts = []
        while True:
            while self.peek().type == "op" and self.peek().value in (":", ";"):
                self.next()
            if self.peek().type in ("nl", "eof") or self.word() == "else":
                return stmts
            stmt = self.parse_statement()
            if stmt is not None:
                stmts.append(stmt)
            if self.peek().type == "op" and self.peek().value in (":", ";"):
                continue
            if self.peek().type in ("nl", "eof") or self.word() == "else":
                return stmts
            t = self.peek()
            raise QMError("語法錯誤：一句結束後遇到 %r" % t.value, t.line)

    # ---- 句子
    def parse_statement(self):
        t = self.peek()
        w = self.word()
        line = t.line
        if w == "rem":
            self.next()
            label = None
            if self.peek().type == "id":
                label = self.next().value
            self.skip_to_eol()
            return ("label", line, label) if label else None
        if w in ("dim", "public", "private", "global", "dimenv", "const",
                 "static"):
            return self._parse_decl()
        if w == "redim":
            self.next()
            preserve = self.accept_word("preserve")
            items = self._parse_decl_items(allow_init=False)
            return ("redim", line, preserve, items)
        if w == "erase":
            self.next()
            names = [self._expect_ident()]
            while self.accept_op(","):
                names.append(self._expect_ident())
            return ("erase", line, names)
        if w in ("set", "let"):
            # Step15D：VBScript Let 陳述式（Let x = 值）原未支援；
            # Set 標記供執行期驗證右值須為物件/Nothing。
            self.next()
            target = self._parse_target()
            self.expect_op("=")
            return ("assign", line, target, self.parse_expr(), w == "set")
        if w == "call":
            self.next()
            return ("callstmt", line, self.parse_expr())
        if w == "if":
            return self._parse_if()
        if w == "ifcolor":
            return self._parse_ifcolor()
        if w == "select":
            return self._parse_select()
        if w == "for":
            return self._parse_for()
        if w == "do":
            return self._parse_do()
        if w == "while":
            self.next()
            cond = self.parse_expr()
            # 清單31：EndWhile 連寫形（語句名表第59項）與 Wend 並收
            body = self.parse_block({"wend", "end while"})
            if not self.accept_word("wend"):
                self.expect_end("while")
            return ("while", line, cond, body)
        if w in ("sub", "function", "event"):
            return self._parse_proc()
        if w == "class":
            return self._parse_class()
        if w == "property":
            raise QMError("語法錯誤：Property 只能寫在 Class 內", line)
        if w == "exit":
            self.next()
            what = self.word()
            if what in ("sub", "function", "for", "do", "while", "select",
                        "property", "event"):
                self.next()
                return ("exit", line, what)
            raise QMError("語法錯誤：Exit 後應接 Sub/Function/Event/For/Do", line)
        if w == "goto":
            self.next()
            label = self._expect_ident()
            return ("goto", line, label)
        if w == "gosub":
            self.next()
            label = self._expect_ident()
            return ("gosub", line, label)
        if w == "return":
            self.next()
            return ("return", line)
        if w == "vbs":
            # 清單33C證實：Syntconv.dll 轉換規則 type9
            # 「(%s)[ \t]?(.*)」->「$3」，即 VBS 後整行原樣為
            # VBScript 語句；主程式 ANTLR 無 VBS token（舊語法）。
            self.next()
            saved = self._in_vbs
            self._in_vbs = True
            try:
                return self.parse_statement()
            finally:
                self._in_vbs = saved
        if w == "vbscall":
            # 清單33C證實：Syntconv type10/11 兩形——
            # VBSCall [call] 呼叫式 -> Call 呼叫式；
            # VBSCall 變數=呼叫式 -> 變數=呼叫式（範例全面測試.Q:703
            # 註解行、數組區域查找多色.Q:50 註解行同形）。
            # 主程式 ANTLR token136='VBSCALL'。
            self.next()
            if self.word() == "call":
                self.next()
                return ("callstmt", line, self.parse_expr())
            stmt = self.parse_statement()
            if stmt is None or stmt[0] not in ("assign", "callstmt"):
                raise QMError("語法錯誤：VBSCall 後應接呼叫式或"
                              "「變數=呼叫式」", line)
            return stmt
        if w == "stop":
            # 清單34C 定版：主程式 ANTLR token 表（0x843d24 起
            # 0..144）無 STATEMENT_STOP，Syntconv.dll 全檔無
            # Stop/stop 字串，command.ini 無 Stop 節，範例無裸
            # Stop；僅保留字表（0x835364 段 *stop*，控制語句群）
            # 與 VBScript Stop 陳述式。原版塊外 Stop 無編譯路徑
            # （推定為未定義/語法錯誤），不再自創暫停語意；
            # VBSBegin 塊內與 VBS 前綴行交 VBScript 時才暫停。
            if not self._in_vbs:
                raise QMError("語法錯誤：Stop 只能寫在 VBSBegin 塊內"
                              "（原版無 Stop 命令）", line)
            self.next()
            return ("stopstmt", line)
        if w == "on":
            self.next()
            self.expect_word("error")
            if self.accept_word("resume"):
                self.expect_word("next")
                return ("onerror", line, "resume", None)
            self.expect_word("goto")
            if self.peek().type == "num":
                self.next()
                return ("onerror", line, "off", None)
            return ("onerror", line, "goto", self._expect_ident())
        if w == "with":
            self.next()
            expr = self.parse_expr()
            body = self.parse_block({"end with"})
            self.expect_end("with")
            return ("with", line, expr, body)
        if w == "option":
            # VBScript Option Explicit（VBSBegin 塊可使用任何 VBScript 語句，
            # command.ini [VBSBegin]）；原引擎報「未定義的函數或命令：Option」
            self.next()
            if self.accept_word("explicit"):
                return ("optionexplicit", line)
            # Step16C：Option Compare Text/Binary（VBScript 標準，
            # command.xml VBS 函數/運算子章節）；原只收 Explicit。
            self.expect_word("compare")
            if self.accept_word("text"):
                return ("optioncompare", line, True)
            self.expect_word("binary")
            return ("optioncompare", line, False)
        if w == "declare":
            return self._parse_declare(None)
        if w == "uservar":
            return self._parse_uservar()
        if w == "end":
            # 裸 End：結束腳本（End If 等已由區塊處理，不會走到這裡）
            self.next()
            return ("callstmt", line, ("name", line, "EndScript"))
        if w in ("vbsbegin", "vbsend"):
            self._in_vbs = (w == "vbsbegin")
            self.next()
            self.skip_to_eol()
            return None
        if w == "type" or w == "enum":
            self.next()
            name = self._expect_ident()
            members = []
            while True:
                self.skip_sep()
                if self.word() == "end":
                    self.next()
                    self.next()
                    break
                if self.peek().type == "eof":
                    raise QMError("%s 沒有 End 結束" % w, line)
                mname = self._expect_ident()
                mval = None
                if self.accept_op("="):
                    mval = self.parse_expr()
                if self.word() == "as":
                    self.next()
                    self._expect_ident()
                members.append((mname, mval))
                self.skip_to_eol()
            return ("enum" if w == "enum" else "typedef", line, name, members)
        if w == "beginthread" and self.peek(1).type == "id":
            self.next()
            return ("beginthread", line, self.next().value)
        # BeginThread(過程名) 獨立成句（command.ini 格式
        # {返回線程ID}=BeginThread(過程名)；範例另有裸寫 BeginThread 打字）
        if w == "beginthread" and self.peek(1).type == "op" and \
                self.peek(1).value == "(" and self.peek(2).type == "id" and \
                self.peek(3).type == "op" and self.peek(3).value == ")":
            self.next()
            self.next()
            name = self.next().value
            self.next()
            return ("beginthread", line, name)
        # 標籤：名稱:
        if t.type == "id" and self.peek(1).type == "op" and \
                self.peek(1).value == ":" and \
                not (self.peek(2).type == "op" and self.peek(2).value == ":"):
            self.next()
            self.next()
            return ("label", line, t.value)
        # 一般句子：賦值或無括號呼叫
        if w is not None and w in globals().get("_BUILTINS", {}):
            # 內建命令後接 .成員 是 With 參數（如 TracePrint .Count），
            # 不是命令的成員，不要貪婪吃掉後綴
            self.next()
            target = ("name", line, t.value)
            # 內建命令括號形式獨立成句：KeyPress("Tab",1)、MoveTo(10,20)、
            # FindColor(...)（範例有 Call FindPic(...) 與 MessageBox(Var1)；
            # 使用者副程式 s(5) 本就可獨立成句，內建命令不應較嚴）。
            # 但 KeyPress (65),1 的括號是第一參數分組，後接逗號時走裸寫路徑。
            if self.peek().type == "op" and self.peek().value == "(":
                depth = 0
                j = self.pos
                while j < len(self.toks):
                    tok = self.toks[j]
                    if tok.type == "op" and tok.value == "(":
                        depth += 1
                    elif tok.type == "op" and tok.value == ")":
                        depth -= 1
                        if depth == 0:
                            break
                    elif tok.type in ("nl", "eof"):
                        break
                    j += 1
                after = self.toks[min(j + 1, len(self.toks) - 1)]
                # 括號後接逗號/運算子表示括號只是第一參數分組
                # （KeyPress (65),1、TracePrint (a<b) & ","），走裸寫路徑
                grouped = (after.type == "op" and after.value in (
                    ",", "&", "+", "-", "*", "/", "\\", "^", "=",
                    "<>", "<", ">", "<=", ">=")) or (
                    after.type == "id" and after.value.lower() in (
                        "and", "or", "xor", "eqv", "imp", "mod", "is"))
                if not grouped:
                    return ("callstmt", line, self._parse_postfix(target))
        else:
            target = self._parse_target()
        # Step14E：無 Call 的陳述式呼叫，第一參數可加括號分組：
        # wshshell.run ("%comspec% /c ..."),0,True（全面測試.Q:105）。
        # 原 parser 把 (cmd) 當完整參數列、後面 ,0,True 又當新呼叫，
        # 執行時報「此值不可呼叫」。括號分組同時是 VB 的強制 ByVal。
        if target[0] == "call" and len(target[3]) == 1 and \
                self.peek().type == "op" and self.peek().value == ",":
            self.next()
            rest = self._parse_arg_list()
            first = ("paren", line, target[3][0])
            return ("callstmt", line,
                    ("call", line, target[2], [first] + rest))
        if self.accept_op("="):
            return ("assign", line, target, self.parse_expr(), False)
        if self.at_eol() or self.word() == "else":
            return ("callstmt", line, target)
        args = self._parse_arg_list()
        return ("callstmt", line, ("call", line, target, args))

    def _expect_ident(self):
        t = self.peek()
        if t.type != "id":
            raise QMError("語法錯誤：預期名稱，遇到 %r" % t.value, t.line)
        self.next()
        return t.value

    def _parse_target(self):
        """解析可賦值/可呼叫的左值：名稱、成員、索引鏈。"""
        t = self.peek()
        if t.type == "op" and t.value == ".":
            self.next()
            node = ("withmember", t.line, self._expect_ident())
        elif t.type == "id":
            self.next()
            node = ("name", t.line, t.value)
        else:
            raise QMError("語法錯誤：預期名稱，遇到 %r" % t.value, t.line)
        return self._parse_postfix(node)

    def _parse_postfix(self, node):
        while True:
            t = self.peek()
            if t.type == "op" and t.value == ".":
                self.next()
                node = ("member", t.line, node, self._expect_ident())
            elif t.type == "op" and t.value == "(":
                self.next()
                args = []
                if not self.accept_op(")"):
                    args = self._parse_arg_list()
                    self.expect_op(")")
                node = ("call", t.line, node, args)
            else:
                return node

    def _parse_arg_list(self):
        args = []
        while True:
            if self.peek().type == "op" and self.peek().value == ",":
                args.append(None)          # 省略的參數
                self.next()
                continue
            named = None
            if self.peek().type == "id" and self.peek(1).type == "op" and \
                    self.peek(1).value == ":=":
                named = self.next().value
                self.next()
            expr = self.parse_expr()
            # Step16C：具名參數 F(b:=2,a:=1) 原丟棄名稱、照位置綁定，
            # 結果與 VBScript/Q語言相反；保留名稱供 _call_proc 重排。
            args.append(("named", expr[1], named, expr)
                        if named else expr)
            if not self.accept_op(","):
                return args

    def _parse_decl_items(self, allow_init=True):
        items = []
        while True:
            name = self._expect_ident()
            dims = None
            if self.accept_op("("):
                dims = []
                if not self.accept_op(")"):
                    while True:
                        dims.append(self.parse_expr())
                        if self.accept_op(","):
                            continue
                        self.expect_op(")")
                        break
            init = None
            if allow_init and self.accept_op("="):
                init = self.parse_expr()
            if self.word() == "as":
                self.next()
                if self.word() == "new":
                    # Dim x As New 類別名：宣告即建立實例
                    new_line = self.peek().line
                    self.next()
                    if init is None:
                        init = ("new", new_line, self._expect_ident())
                    else:
                        self._expect_ident()
                else:
                    self._expect_ident()
                    if self.accept_op("("):
                        self.expect_op(")")
            items.append((name, dims, init))
            if not self.accept_op(","):
                return items

    def _parse_decl(self):
        line = self.peek().line
        scope = self.next().value.lower()
        w = self.word()
        if scope in ("public", "private") and w in ("sub", "function", "event"):
            return self._parse_proc()
        if scope in ("public", "private") and w == "class":
            return self._parse_class()
        if scope in ("public", "private") and w == "declare":
            return self._parse_declare(scope)
        if scope == "const" or w == "const":
            if w == "const":
                self.next()
            items = self._parse_decl_items()
            return ("const", line, "dim" if scope == "const" else scope, items)
        if w == "dim":
            self.next()
        items = self._parse_decl_items()
        kind = {"dim": "dim", "public": "public", "private": "private",
                "global": "global", "dimenv": "dimenv",
                "static": "static"}[scope]
        return ("decl", line, kind, items)

    def _parse_params(self):
        params = []
        if not self.accept_op("("):
            return params
        if self.accept_op(")"):
            return params
        while True:
            byval = False
            optional = False
            paramarray = False
            while True:
                if self.accept_word("byval"):
                    byval = True
                elif self.accept_word("byref"):
                    byval = False
                elif self.accept_word("optional"):
                    optional = True
                elif self.accept_word("paramarray"):
                    paramarray = True
                else:
                    break
            name = self._expect_ident()
            if self.accept_op("("):
                self.expect_op(")")
            if self.word() == "as":
                self.next()
                self._expect_ident()
            default = None
            if self.accept_op("="):
                default = self.parse_expr()
                optional = True
            params.append((name, byval, optional, default, paramarray))
            if not self.accept_op(","):
                break
        self.expect_op(")")
        return params

    def _parse_proc(self):
        line = self.peek().line
        kind = self.next().value.lower()       # sub/function/event
        name = self._expect_ident()
        while self.accept_op("."):
            name += "." + self._expect_ident()
        params = self._parse_params()
        if self.word() == "as":
            self.next()
            self._expect_ident()
        end_word = {"sub": "sub", "function": "function", "event": "event"}[kind]
        body = self.parse_block({"end " + end_word, "end sub", "end function",
                                 "end event"})
        if not (self.accept_end("sub") or self.accept_end("function")
                or self.accept_end("event")):
            t = self.peek()
            raise QMError("語法錯誤：預期 End Sub/Function/Event，遇到 %r" % t.value,
                          t.line)
        return ("proc", line, "function" if kind == "function" else "sub",
                name, params, body)

    def _parse_property(self):
        """Property Get/Let/Set 名稱(參數) … End Property（僅 Class 內）。"""
        line = self.peek().line
        self.expect_word("property")
        access = self.word()
        if access not in ("get", "let", "set"):
            raise QMError("語法錯誤：Property 後應接 Get/Let/Set", line)
        self.next()
        name = self._expect_ident()
        params = self._parse_params()
        if self.word() == "as":
            self.next()
            self._expect_ident()
        body = self.parse_block({"end property"})
        self.expect_end("property")
        return (access, name, params, body)

    def _parse_class(self):
        """Class 名稱 … End Class。

        成員：[Public|Private] [Dim] 變數、[Public|Private] [Default]
        Sub/Function、[Public|Private] [Default] Property Get/Let/Set、
        [Public|Private] Const。回傳 ("class", 行, 名稱, 欄位, 方法, 屬性,
        預設成員名)；欄位為 (名稱, 是否公開, 維度, 初始式) 清單，
        方法/屬性以小寫名為鍵。
        """
        line = self.peek().line
        self.expect_word("class")
        name = self._expect_ident()
        fields = []
        methods = {}
        props = {}
        default_member = None
        while True:
            self.skip_sep()
            if self.accept_end("class"):
                break
            if self.peek().type == "eof":
                raise QMError("Class %s 沒有 End Class 結束" % name, line)
            member_line = self.peek().line
            is_public = None            # None=未寫修飾詞
            is_default = False
            while True:
                if self.accept_word("public"):
                    is_public = True
                elif self.accept_word("private"):
                    is_public = False
                elif self.accept_word("default"):
                    is_default = True
                else:
                    break
            w = self.word()
            if w in ("sub", "function", "event"):
                _k, _l, kind, mname, params, body = self._parse_proc()
                if w == "event":
                    continue            # Class 內 Event 定義先接受、不觸發
                methods[mname.lower()] = (
                    kind, mname, params, body, is_public is not False)
                if is_default:
                    default_member = mname.lower()
            elif w == "property":
                access, pname, params, body = self._parse_property()
                entry = props.setdefault(pname.lower(), {})
                entry[access] = (params, body, is_public is not False)
                if is_default:
                    default_member = pname.lower()
            elif w == "const" or w == "dim" or is_public is not None:
                if w in ("const", "dim"):
                    self.next()
                # Dim 欄位預設 Private；Public 變數才公開（VBScript 慣例）
                for fname, dims, init in self._parse_decl_items():
                    fields.append((fname, bool(is_public), dims, init))
            else:
                t = self.peek()
                raise QMError("語法錯誤：Class 內不應出現 %r" % t.value,
                              member_line)
            if not self.at_eol() and self.peek().type != "eof" and \
                    not self._at_terminator({"end class"}):
                t = self.peek()
                raise QMError("語法錯誤：Class 成員結束後遇到 %r" % t.value,
                              t.line)
        return ("class", line, name, fields, methods, props, default_member)

    def _parse_declare(self, scope):
        line = self.peek().line
        self.expect_word("declare")
        kind = self.word()
        if kind not in ("function", "sub"):
            raise QMError("Declare 後應接 Function 或 Sub", line)
        self.next()
        name = self._expect_ident()
        self.expect_word("lib")
        lib = self.next()
        if lib.type != "str":
            raise QMError("Declare Lib 後應接 DLL 名稱字串", line)
        alias = None
        if self.accept_word("alias"):
            at = self.next()
            if at.type != "str":
                raise QMError("Alias 後應接字串", line)
            alias = at.value
        params = []
        if self.accept_op("("):
            if not self.accept_op(")"):
                while True:
                    byval = True
                    if self.accept_word("byval"):
                        byval = True
                    elif self.accept_word("byref"):
                        byval = False
                    pname = self._expect_ident()
                    if self.accept_op("("):
                        self.expect_op(")")
                    ptype = "Long"
                    if self.word() == "as":
                        self.next()
                        ptype = self._expect_ident()
                    params.append((pname, byval, ptype))
                    if not self.accept_op(","):
                        break
                self.expect_op(")")
        rettype = "Long"
        if self.word() == "as":
            self.next()
            rettype = self._expect_ident()
        return ("declare", line, name, lib.value, alias, params, rettype)

    def _parse_uservar(self):
        line = self.peek().line
        self.next()                            # UserVar
        name = self._expect_ident()
        self.expect_op("=")
        if self.word() == "droplist":
            self.next()
            self.expect_op("{")
            options = []
            while True:
                label = self.parse_expr()
                # Step16C：command.ini [UserVar] 下拉舉例用全形冒號「：」，
                # 範例 .Q 用半形；parse_uservars 兩者皆收、引擎原只收半形。
                if not (self.accept_op(":") or self.accept_op("：")):
                    self.expect_op(":")
                value = self.parse_expr()
                options.append((label, value))
                if not self.accept_op("|"):
                    break
            self.expect_op("}")
            index = 0
            if self.accept_op("="):
                index = self.parse_expr()
            if self.peek().type == "str":
                self.next()                    # 說明文字
            return ("uservar_drop", line, name, options, index)
        expr = self.parse_expr()
        if self.peek().type == "str":
            self.next()                        # 說明文字
        return ("uservar", line, name, expr)

    def _parse_if_tail(self, line, cond):
        """Then 之後：單行或區塊，含 ElseIf/Else。
        原版允許省略 Then（If 條件 換行 區塊），一併支援。"""
        if not self.accept_word("then") and self.peek().type != "nl":
            t = self.peek()
            raise QMError("語法錯誤：預期 then，遇到 %r" % t.value, t.line)
        if self.peek().type != "nl":
            then_body = self.parse_inline()
            else_body = []
            if self.accept_word("else"):
                else_body = self.parse_inline()
            return ("if", line, [(cond, then_body)], else_body)
        branches = [(cond, self.parse_block({"elseif", "else", "end if"}))]
        while self.word() == "elseif":
            self.next()
            c = self.parse_expr()
            self.accept_word("then")
            branches.append((c, self.parse_block({"elseif", "else", "end if"})))
        else_body = []
        if self.accept_word("else"):
            if self.peek().type != "nl" and self.word() != "if":
                else_body = self.parse_inline()
            else:
                else_body = self.parse_block({"end if"})
        self.expect_end("if")
        return ("if", line, branches, else_body)

    def _parse_if(self):
        line = self.peek().line
        self.next()
        cond = self.parse_expr()
        return self._parse_if_tail(line, cond)

    def _parse_ifcolor(self):
        line = self.peek().line
        self.next()
        args = []
        for idx in range(4):
            args.append(self.parse_expr())
            if idx < 3:
                self.expect_op(",")
        cond = ("call", line, ("name", line, "IfColor"), args)
        return self._parse_if_tail(line, cond)

    def _parse_select(self):
        line = self.peek().line
        self.next()
        self.accept_word("case")
        expr = self.parse_expr()
        cases = []
        self.skip_sep()
        while self.word() == "case":
            self.next()
            if self.accept_word("else"):
                conds = None
            else:
                conds = []
                while True:
                    if self.accept_word("is"):
                        op = self.next()
                        if op.type != "op":
                            raise QMError("Case Is 後應接比較運算子", line)
                        conds.append(("is", op.value, self.parse_expr()))
                    else:
                        lo = self.parse_expr()
                        if self.accept_word("to"):
                            conds.append(("range", lo, self.parse_expr()))
                        else:
                            conds.append(("eq", lo))
                    if not self.accept_op(","):
                        break
            body = self.parse_block({"case", "end select"})
            cases.append((conds, body))
            self.skip_sep()
        self.expect_end("select")
        return ("select", line, expr, cases)

    def _parse_for(self):
        line = self.peek().line
        self.next()
        if self.accept_word("each"):
            var = self._expect_ident()
            self.expect_word("in")
            expr = self.parse_expr()
            body = self.parse_block({"next", "end for"})
            if not self.accept_word("next"):
                self.expect_end("for")
            if self.peek().type == "id":
                self.next()
            return ("foreach", line, var, expr, body)
        if self.peek().type == "id" and self.peek(1).type == "op" and \
                self.peek(1).value == "=":
            var = self.next().value
            self.next()
            start = self.parse_expr()
            self.expect_word("to")
            end = self.parse_expr()
            step = None
            if self.accept_word("step"):
                step = self.parse_expr()
            body = self.parse_block({"next", "end for"})
            if not self.accept_word("next"):
                self.expect_end("for")
            if self.peek().type == "id":
                self.next()
            return ("for", line, var, start, end, step, body)
        count = self.parse_expr()
        body = self.parse_block({"next", "end for"})
        if not self.accept_word("next"):
            self.expect_end("for")
        if self.peek().type == "id":
            self.next()
        return ("forcount", line, count, body)

    def _parse_do(self):
        line = self.peek().line
        self.next()
        pre = None
        if self.word() in ("while", "until"):
            kind = self.next().value.lower()
            pre = (kind, self.parse_expr())
        body = self.parse_block({"loop"})
        self.expect_word("loop")
        post = None
        if self.word() in ("while", "until"):
            kind = self.next().value.lower()
            post = (kind, self.parse_expr())
        return ("do", line, pre, body, post)

    # ---- 表達式
    def parse_expr(self):
        return self._parse_imp()

    def _binlevel(self, sub, words=(), ops=()):
        node = sub()
        while True:
            w = self.word()
            t = self.peek()
            if w and w in words:
                self.next()
                node = ("bin", t.line, w, node, sub())
            elif t.type == "op" and t.value in ops:
                self.next()
                node = ("bin", t.line, t.value, node, sub())
            else:
                return node

    def _parse_imp(self):
        return self._binlevel(self._parse_eqv, words=("imp",))

    def _parse_eqv(self):
        # STRING 61937 邏輯等價寫作 Equ，與 VBScript Eqv 同義
        node = self._parse_xor()
        while self.word() in ("eqv", "equ"):
            t = self.next()
            node = ("bin", t.line, "eqv", node, self._parse_xor())
        return node

    def _parse_xor(self):
        return self._binlevel(self._parse_or, words=("xor",))

    def _parse_or(self):
        return self._binlevel(self._parse_and, words=("or",))

    def _parse_and(self):
        return self._binlevel(self._parse_not, words=("and",))

    def _parse_not(self):
        t = self.peek()
        if self.word() == "not":
            self.next()
            return ("un", t.line, "not", self._parse_not())
        return self._parse_compare()

    def _parse_compare(self):
        # whatsnew 9.10：If 支援「a<b<c」兩個同樣符號判斷，等同於 and。
        # 連續的大小比較（< <= > >=）串成 And；= <> Is 維持 VBScript 左結合，
        # 避免 a=b=c 之類既有寫法語意被改。中間運算式在 AST 中出現兩次，
        # 若含函數呼叫會求值兩次（原版求值次數無證據）。
        node = self._parse_concat()
        chain = None          # (中間運算式, 已串成的 And 節點)
        while True:
            t = self.peek()
            if t.type == "op" and t.value in ("=", "<>", "<", ">", "<=", ">="):
                self.next()
                rhs = self._parse_concat()
                if t.value in ("<", "<=", ">", ">=") and chain is not None:
                    mid, combined = chain
                    combined = ("bin", t.line, "and", combined,
                                ("bin", t.line, t.value, mid, rhs))
                    node = combined
                    chain = (rhs, combined)
                elif t.value in ("<", "<=", ">", ">="):
                    node = ("bin", t.line, t.value, node, rhs)
                    chain = (rhs, node)
                else:
                    node = ("bin", t.line, t.value, node, rhs)
                    chain = None
            elif self.word() == "is":
                self.next()
                node = ("bin", t.line, "is", node, self._parse_concat())
                chain = None
            else:
                return node

    def _parse_concat(self):
        return self._binlevel(self._parse_addsub, ops=("&",))

    def _parse_addsub(self):
        return self._binlevel(self._parse_mod, ops=("+", "-"))

    def _parse_mod(self):
        return self._binlevel(self._parse_intdiv, words=("mod",))

    def _parse_intdiv(self):
        return self._binlevel(self._parse_muldiv, ops=("\\",))

    def _parse_muldiv(self):
        return self._binlevel(self._parse_unary, ops=("*", "/"))

    def _parse_unary(self):
        t = self.peek()
        if t.type == "op" and t.value in ("-", "+"):
            self.next()
            return ("un", t.line, t.value, self._parse_unary())
        return self._parse_power()

    def _parse_power(self):
        # VBScript ^ 為左結合：2^3^2 = (2^3)^2 = 64
        node = self._parse_primary()
        while True:
            t = self.peek()
            if t.type == "op" and t.value == "^":
                self.next()
                # 指數可帶正負號：2^-2
                sign = None
                st = self.peek()
                if st.type == "op" and st.value in ("-", "+"):
                    self.next()
                    sign = st
                rhs = self._parse_primary()
                if sign is not None:
                    rhs = ("un", sign.line, sign.value, rhs)
                node = ("bin", t.line, "^", node, rhs)
            else:
                return node

    def _parse_primary(self):
        t = self.peek()
        if t.type == "num":
            self.next()
            return ("lit", t.line, t.value)
        if t.type == "str":
            self.next()
            return ("lit", t.line, t.value)
        if t.type == "date":
            self.next()
            return ("datelit", t.line, t.value)
        if t.type == "op" and t.value == "(":
            self.next()
            node = self.parse_expr()
            self.expect_op(")")
            # 括號包住的參數強制 ByVal（VBScript 語意）：保留 paren 節點
            return self._parse_postfix(("paren", t.line, node))
        if t.type == "op" and t.value == ".":
            self.next()
            node = ("withmember", t.line, self._expect_ident())
            return self._parse_postfix(node)
        if t.type == "id":
            w = t.value.lower()
            if w == "true":
                self.next()
                return ("lit", t.line, True)
            if w == "false":
                self.next()
                return ("lit", t.line, False)
            if w == "empty":
                self.next()
                return ("lit", t.line, EMPTY)
            if w == "null":
                self.next()
                return ("lit", t.line, NULL)
            if w == "nothing":
                self.next()
                return ("lit", t.line, None)
            if w == "new":
                self.next()
                name = self._expect_ident()
                return self._parse_postfix(("new", t.line, name))
            if w == "beginthread" and self.peek(1).type == "op" and \
                    self.peek(1).value == "(" and self.peek(2).type == "id" and \
                    self.peek(3).type == "op" and self.peek(3).value == ")":
                self.next()
                self.next()
                name = self.next().value
                self.next()
                return ("beginthread_expr", t.line, name)
            self.next()
            return self._parse_postfix(("name", t.line, t.value))
        raise QMError("語法錯誤：預期表達式，遇到 %r" % t.value, t.line)


def check_syntax(code):
    """語法檢查（編輯器用，不執行）。回傳 [(行號, 訊息), ...]，空清單表示通過。"""
    try:
        _Parser(code or "").parse_program()
        return []
    except QMError as e:
        return [(e.line, e.message)]
    except Exception as e:                     # 編輯器不應因檢查而崩潰
        return [(0, "語法檢查失敗：%s" % e)]


# ================================================================ 物件模型
class QMObject:
    """CreateObject 產生的物件基底：成員存取大小寫不分。"""

    # Step14E：TypeName 回傳的原版型別名（全面測試.Q:507 以
    # TypeName(oExcel)="Application" 判斷；原回傳 _FSO 等內部類名外洩）。
    qm_type_name = "Object"

    def get_member(self, name, line=0):
        raise QMError("物件沒有屬性：%s" % name, line)

    def set_member(self, name, value, line=0):
        raise QMError("物件屬性不可寫入：%s" % name, line)

    def call_member(self, name, refs, line=0):
        raise QMError("物件沒有方法：%s" % name, line)

    def default_call(self, refs, line=0):
        raise QMError("物件不可直接呼叫", line)


def _vals(refs):
    return [r.value if r is not None else EMPTY for r in refs]


def _arg(refs, i, default=EMPTY):
    if i < len(refs) and refs[i] is not None:
        return refs[i].value
    return default


def _parse_date(text, line=0):
    if isinstance(text, datetime.datetime):
        return text
    if isinstance(text, datetime.date):
        return datetime.datetime(text.year, text.month, text.day)
    if isinstance(text, bool):
        # 清單8：CDate(True/False) 依 Variant 數值 -1/0 轉日期序號
        # （1899/12/29、1899/12/30）；原 str(True) 報無法辨識。
        return datetime.datetime(1899, 12, 30) + \
            datetime.timedelta(days=-1 if text else 0)
    if isinstance(text, (int, float)):
        # 清單15A：CDate(大序號) 原洩漏 Python OverflowError 英文例外
        try:
            return datetime.datetime(1899, 12, 30) + \
                datetime.timedelta(days=to_number(text, line))
        except (OverflowError, ValueError):
            raise QMError("日期超出可表示範圍", line)
    s = str(text).strip()
    for fmt in ("%Y/%m/%d %H:%M:%S", "%Y/%m/%d %H:%M", "%Y/%m/%d",
                "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d",
                "%m/%d/%Y %H:%M:%S", "%m/%d/%Y", "%H:%M:%S", "%H:%M",
                # 清單7：CDate 英文月名格式（VBScript CDate 可辨識
                # "29-Feb-2020"/"Feb 29, 2020"，原報無法辨識；推定）
                "%d-%b-%Y", "%d %b %Y", "%b %d, %Y", "%B %d, %Y",
                # 清單8：AM/PM 12 小時制（VBScript CDate/TimeValue
                # 可辨識 "1:02 PM"；原報無法辨識，推定）
                "%Y/%m/%d %I:%M:%S %p", "%Y/%m/%d %I:%M %p",
                "%Y-%m-%d %I:%M:%S %p", "%Y-%m-%d %I:%M %p",
                "%I:%M:%S %p", "%I:%M %p",
                "%Y%m%d"):
        try:
            dt = datetime.datetime.strptime(s, fmt)
            if fmt.startswith(("%H", "%I")):
                today = datetime.date.today()
                dt = dt.replace(year=today.year, month=today.month, day=today.day)
            return dt
        except ValueError:
            continue
    raise QMError("無法辨識的日期：%s" % text, line)


class _Dictionary(QMObject):
    qm_type_name = "Dictionary"
    def __init__(self):
        self._data = {}          # 正規化 key -> (原 key, value)
        self.compare_mode = 0

    def _key(self, k):
        # 清單15A：Dictionary 以陣列/物件為鍵原洩漏 Python
        # TypeError: unhashable；VBScript 鍵須為 Variant 純量。
        if isinstance(k, (list, QMObject)):
            raise QMError("Dictionary 鍵不可為陣列或物件（型別不符）")
        if isinstance(k, str) and self.compare_mode == 1:
            return k.lower()
        return k

    def get_member(self, name, line=0):
        n = name.lower()
        if n == "count":
            return len(self._data)
        if n == "comparemode":
            return self.compare_mode
        if n == "keys":
            return [k for k, _ in self._data.values()]
        if n == "items":
            return [v for _, v in self._data.values()]
        if n == "item":
            raise QMError("Item 需要索引：dict.Item(key)", line)
        return super().get_member(name, line)

    def set_member(self, name, value, line=0):
        if name.lower() == "comparemode":
            mode = int(to_number(value, line))
            if mode not in (0, 1):
                raise QMError("Dictionary.CompareMode 只能是 0（二進位）"
                              "或 1（文字）", line)
            if self._data and mode != self.compare_mode:
                # Step16C：VBScript Dictionary 已有資料後不可改
                # CompareMode（原默默改、舊鍵查找失效）。
                raise QMError("Dictionary 已有資料，不可變更 CompareMode",
                              line)
            self.compare_mode = mode
            return
        super().set_member(name, value, line)

    def call_member(self, name, refs, line=0):
        n = name.lower()
        vals = _vals(refs)
        if n == "add":
            k = self._key(vals[0])
            if k in self._data:
                raise QMError("Dictionary 已有相同的鍵：%s" % to_string(vals[0]), line)
            self._data[k] = (vals[0], vals[1] if len(vals) > 1 else EMPTY)
            return EMPTY
        if n == "exists":
            return self._key(vals[0]) in self._data
        if n == "item":
            # VBScript：讀不存在的鍵會自動新增（值 Empty）
            entry = self._data.get(self._key(vals[0]))
            if entry is None:
                self._data[self._key(vals[0])] = (vals[0], EMPTY)
                return EMPTY
            return entry[1]
        if n == "key":
            raise QMError("Dictionary.Key 為唯寫屬性（改名用賦值）", line)
        if n == "keys":
            return [k for k, _ in self._data.values()]
        if n == "items":
            return [v for _, v in self._data.values()]
        if n == "remove":
            if self._key(vals[0]) not in self._data:
                raise QMError("Dictionary 沒有鍵：%s"
                              % to_string(vals[0], line), line)
            self._data.pop(self._key(vals[0]), None)
            return EMPTY
        if n == "removeall":
            self._data.clear()
            return EMPTY
        return super().call_member(name, refs, line)

    def default_call(self, refs, line=0):
        # 清單8：d(key) 預設 Item 讀不存在鍵同 Item 會自動新增
        # （值 Empty、Count+1）；原只回 Empty 不建鍵，與 d.Item(key) 不一致。
        vals = _vals(refs)
        entry = self._data.get(self._key(vals[0]))
        if entry is None:
            self._data[self._key(vals[0])] = (vals[0], EMPTY)
            return EMPTY
        return entry[1]

    def set_item(self, key, value):
        self._data[self._key(key)] = (key, value)

    def rename_key(self, old_key, new_key, line=0):
        """Dictionary.Key(old)=new：改名保留順序與值。"""
        old_norm = self._key(old_key)
        if old_norm not in self._data:
            raise QMError("Dictionary 沒有鍵：%s" % to_string(old_key, line),
                          line)
        new_norm = self._key(new_key)
        if new_norm != old_norm and new_norm in self._data:
            raise QMError("Dictionary 已有相同的鍵：%s"
                          % to_string(new_key, line), line)
        rebuilt = {}
        for norm, (orig, value) in self._data.items():
            if norm == old_norm:
                rebuilt[new_norm] = (new_key, value)
            else:
                rebuilt[norm] = (orig, value)
        self._data = rebuilt


def _resolve_win_path(path, base_dir=""):
    """Step14E：範例腳本的 Windows 路徑在非 Windows 上正規化。

    證據：建立備忘錄.Q:4-9 SpecialFolders("desktop") & "\\備忘錄.txt"、
    查找相同顏色.Q:28-35 desk & "\\測試結果.txt"、全面測試.Q:89
    "c:\\sys.txt"、日誌演示.Q:2 LogStart "C:\\a.log"、VB插件測試.Q:1
    PutAttachment ".\\plugin"。原實作在 Linux 產生字面反斜線檔名
    （如 ~/Desktop\\備忘錄.txt），檔案不在預期位置。
    規則（非 Windows）：反斜線→斜線；磁碟機路徑 C:\\x 映射到
    <base_dir>/C/x（base_dir 缺省 cwd）；相對路徑以 base_dir 為基準
    （與 qm_plugins._resolve 一致）。Windows 上維持原路徑，
    相對路徑同樣以 base_dir 為基準（腳本目錄）。
    """
    p = str(path)
    if not p:
        return p
    base = base_dir or os.getcwd()
    if os.name == "nt":
        if os.path.isabs(p):
            return p
        return os.path.normpath(os.path.join(base, p))
    p = p.replace("\\", "/")
    m = re.match(r"^([A-Za-z]):/(.*)$", p)
    if m:
        # rest 去前導斜線，否則 join 會把它當絕對路徑丟棄 base
        # （腳本寫 c:\\sys.txt 雙反斜線時 rest="/sys.txt"）
        return os.path.normpath(os.path.join(
            base, m.group(1).upper(), m.group(2).lstrip("/")))
    m = re.match(r"^([A-Za-z]):$", p)
    if m:
        return os.path.normpath(os.path.join(base, m.group(1).upper()))
    if p.startswith("/"):
        return os.path.normpath(p)
    return os.path.normpath(os.path.join(base, p))


class _TextStream(QMObject):
    qm_type_name = "TextStream"
    def __init__(self, path, mode, create=False):
        # mode: 1 讀、2 寫（覆寫）、8 附加
        # Step14E：寫入改增量 append 到已開啟的檔案控制代碼。
        # 原實作每 WriteLine 把整個 buffer 重寫一遍（O(n^2)），
        # 查找相同顏色.Q:62-65 寫 7931 行座標時明顯拖慢；
        # 且 CreateTextFile 後檔案要等第一次寫入/Close 才出現，
        # FileExists 立刻檢查會得到 False（VB 語意為立即建檔）。
        self.path = path
        self.mode = mode
        self._fh = None
        self._closed = False
        if mode == 1:
            with open(path, "rb") as f:
                self._text = decode_text(f.read())
            self._pos = 0
            self._line = 1
            self._buf = None
        else:
            folder = os.path.dirname(os.path.abspath(path))
            os.makedirs(folder, exist_ok=True)
            # mode 2 立即截斷建檔；mode 8 立即建立（不存在時）後附加
            self._fh = open(path, "wb" if mode == 2 else "ab")
            self._buf = ""
            self._text = None
            self._pos = 0
            self._line = 1
            self._col = 1

    def _write_chunk(self, text):
        try:
            data = text.encode("big5")
        except UnicodeEncodeError:
            data = text.encode("utf-8")
        self._fh.write(data)
        self._fh.flush()

    def _flush(self):
        if self._fh is not None and not self._closed:
            self._fh.flush()

    def get_member(self, name, line=0):
        n = name.lower()
        if n == "atendofstream":
            return self._text is None or self._pos >= len(self._text)
        if n == "atendofline":
            return self._text is None or self._pos >= len(self._text) or \
                self._text[self._pos] in "\r\n"
        if n == "line":
            return self._line
        if n == "column":
            if self._text is None:
                # 清單15A：寫入模式 Column 原恆回 1；TextStream
                # Column 為目前行內位置（寫 abc 後應為 4）。
                return getattr(self, "_col", 1)
            return self._pos - self._text.rfind("\n", 0, self._pos)
        return super().get_member(name, line)

    def call_member(self, name, refs, line=0):
        n = name.lower()
        vals = _vals(refs)
        if n == "readall":
            if self._closed or self._text is None:
                raise QMError("檔案已關閉或非讀取模式，不可讀取", line)
            out = self._text[self._pos:]
            self._pos = len(self._text)
            return out
        if n == "read":
            count = int(to_number(vals[0], line))
            if count < 0:
                # 清單8：TextStream.Read/Skip 負數為無效呼叫
                # （原切片默默回怪結果）。
                raise QMError("TextStream.Read 長度不可為負數", line)
            if self._closed or self._text is None:
                raise QMError("檔案已關閉或非讀取模式，不可讀取", line)
            out = self._text[self._pos:self._pos + count]
            self._pos += len(out)
            self._line += out.count("\n")
            return out
        if n == "readline":
            if self._text is None or self._pos >= len(self._text):
                # Step14E：VBScript ReadLine 讀過結尾為錯誤 62
                # （Input past end of file）；範例皆以 AtEndOfStream
                # 守衛（查找相同顏色.Q:40、論壇格式.Q:57），
                # 原回傳 "" 會讓漏守衛的迴圈無限跑下去而不自知。
                raise QMError("讀取已超過檔案結尾（Input past end of file）",
                              line, err_number=62)
            end = self._text.find("\n", self._pos)
            if end < 0:
                out = self._text[self._pos:]
                self._pos = len(self._text)
            else:
                out = self._text[self._pos:end]
                self._pos = end + 1
                self._line += 1
            return out.rstrip("\r")
        if n == "skip":
            count = int(to_number(vals[0], line))
            if count < 0:
                raise QMError("TextStream.Skip 長度不可為負數", line)
            self._line += self._text[self._pos:self._pos + count].count("\n")
            self._pos = min(len(self._text), self._pos + count)
            return EMPTY
        if n == "skipline":
            self.call_member("ReadLine", [], line)
            return EMPTY
        if n in ("write", "writeline", "writeblanklines"):
            if self._fh is None:
                raise QMError("檔案以唯讀方式開啟，不可寫入", line)
            if self._closed:
                raise QMError("檔案已關閉，不可寫入", line)
            if n == "write":
                chunk = to_string(vals[0], line)
            elif n == "writeline":
                chunk = (to_string(vals[0], line) if vals else "") + "\r\n"
            else:
                lines = _bankers_int(vals[0], line)
                if lines < 0:
                    raise QMError(
                        "TextStream.WriteBlankLines 行數不可為負數", line)
                chunk = "\r\n" * lines
            self._write_chunk(chunk)
            self._line += chunk.count("\n")
            if "\n" in chunk:
                self._col = len(chunk.rsplit("\n", 1)[1]) + 1
            else:
                self._col = getattr(self, "_col", 1) + len(chunk)
            return EMPTY
        if n == "close":
            if self._fh is not None and not self._closed:
                self._fh.flush()
                self._fh.close()
            self._closed = True
            return EMPTY
        return super().call_member(name, refs, line)


class _FileObj(QMObject):
    qm_type_name = "File"
    def __init__(self, path, engine=None):
        self.path = path
        self.engine = engine

    def _resolve(self, path):
        base = getattr(self.engine, "base_dir", "") if self.engine else ""
        return _resolve_win_path(path, base)

    def get_member(self, name, line=0):
        n = name.lower()
        st = os.stat(self.path) if os.path.exists(self.path) else None
        if n == "name":
            return os.path.basename(self.path)
        if n == "path":
            return self.path
        if n == "size":
            return st.st_size if st else 0
        if n == "datecreated":
            return datetime.datetime.fromtimestamp(st.st_ctime) if st else EMPTY
        if n == "datelastmodified":
            return datetime.datetime.fromtimestamp(st.st_mtime) if st else EMPTY
        if n == "datelastaccessed":
            return datetime.datetime.fromtimestamp(st.st_atime) if st else EMPTY
        if n == "attributes":
            # 清單8：File.Attributes 唯讀位元（1=ReadOnly）依實際
            # 檔案權限；原一律 0。其他位元非 Windows 無對應回 0（降級）。
            if st and not (st.st_mode & 0o222):
                return 1
            return 0
        if n == "type":
            return os.path.splitext(self.path)[1]
        if n == "drive":
            return _DriveObj(self.path)
        if n == "shortname":
            # 非 Windows 無 8.3 短名，推定回原檔名（降級明標）
            return os.path.basename(self.path)
        if n == "shortpath":
            return self.path
        if n == "parentfolder":
            return _FolderObj(os.path.dirname(os.path.abspath(self.path)),
                              self.engine)
        return super().get_member(name, line)

    def set_member(self, name, value, line=0):
        if name.lower() == "attributes":
            # 清單8：File.Attributes 可寫 ReadOnly 位元（chmod 對映）；
            # 原報屬性不可寫入。
            attrs = int(to_number(value, line))
            mode = os.stat(self.path).st_mode
            if attrs & 1:
                os.chmod(self.path, mode & ~0o222)
            else:
                os.chmod(self.path, mode | 0o200)
            return
        super().set_member(name, value, line)

    def qm_default_string(self):
        # 清單8：File 預設屬性為 Path，字串語境回路徑
        # （原報物件不可轉成字串，如 TracePrint fso.GetFile(...)）。
        return self.path

    def call_member(self, name, refs, line=0):
        n = name.lower()
        vals = _vals(refs)
        if n == "copy":
            import shutil
            dest = self._resolve(to_string(vals[0], line))
            if os.path.isdir(dest):
                dest = os.path.join(dest, os.path.basename(self.path))
            shutil.copyfile(self.path, dest)
            return EMPTY
        if n == "move":
            import shutil
            dest = self._resolve(to_string(vals[0], line))
            if os.path.isdir(dest):
                dest = os.path.join(dest, os.path.basename(self.path))
            shutil.move(self.path, dest)
            self.path = dest
            return EMPTY
        if n == "delete":
            os.remove(self.path)
            return EMPTY
        if n == "openastextstream":
            mode = int(to_number(_arg(refs, 0, 1), line))
            return _TextStream(self.path, mode)
        return super().call_member(name, refs, line)


class _Collection(QMObject):
    """FSO Files/SubFolders/Drives 集合：Count、Item、For Each 迭代。

    清單12：SubFolders 集合帶 owner 路徑以支援 AddFolders
    （command.xml 方法節點 vbs.vsmthAddFolders）/Add（FSO
    Folders 集合標準方法名，推定別名）建立子資料夾；
    原兩者皆報「物件沒有方法」。
    """

    def __init__(self, items, owner_path=None, engine=None):
        self.items = items
        self.owner_path = owner_path
        self.engine = engine

    def get_member(self, name, line=0):
        if name.lower() == "count":
            return len(self.items)
        return super().get_member(name, line)

    def call_member(self, name, refs, line=0):
        n = name.lower()
        if n == "item":
            key = _vals(refs)[0]
            for it in self.items:
                # 清單12：Drives 集合 Item 以磁碟代號取元素
                # （Drive 無 Name 屬性，原 Item("C") 直接報錯）
                try:
                    item_name = it.get_member("Name")
                except QMError:
                    item_name = it.get_member("DriveLetter")
                if item_name == key or \
                        str(item_name).lower() == str(key).lower().rstrip(":"):
                    return it
            raise QMError("集合中沒有：%s" % to_string(key), line)
        if n in ("addfolders", "add") and self.owner_path is not None:
            folder_name = to_string(_vals(refs)[0], line)
            path = os.path.join(
                self.owner_path,
                folder_name.replace("\\", "/").strip("/"))
            if os.path.isdir(path):
                raise QMError("資料夾已存在：%s" % folder_name, line)
            os.makedirs(path)
            folder = _FolderObj(path, self.engine)
            self.items.append(folder)
            return folder
        return super().call_member(name, refs, line)

    def qm_iterate(self):
        return list(self.items)


class _FolderObj(QMObject):
    qm_type_name = "Folder"
    def __init__(self, path, engine=None):
        self.path = path
        self.engine = engine

    def _resolve(self, path):
        base = getattr(self.engine, "base_dir", "") if self.engine else ""
        return _resolve_win_path(path, base)

    def get_member(self, name, line=0):
        n = name.lower()
        if n == "name":
            return os.path.basename(os.path.abspath(self.path))
        if n == "path":
            return self.path
        if n == "files":
            items = []
            if os.path.isdir(self.path):
                for fn in sorted(os.listdir(self.path)):
                    fp = os.path.join(self.path, fn)
                    if os.path.isfile(fp):
                        items.append(_FileObj(fp, self.engine))
            return _Collection(items)
        if n == "subfolders":
            items = []
            if os.path.isdir(self.path):
                for fn in sorted(os.listdir(self.path)):
                    fp = os.path.join(self.path, fn)
                    if os.path.isdir(fp):
                        items.append(_FolderObj(fp, self.engine))
            # 清單12：帶 owner 路徑供 AddFolders/Add 建子資料夾
            return _Collection(items, owner_path=self.path,
                               engine=self.engine)
        if n == "size":
            total = 0
            for root, _dirs, files in os.walk(self.path):
                for fn in files:
                    try:
                        total += os.path.getsize(os.path.join(root, fn))
                    except OSError:
                        pass
            return total
        if n in ("datecreated", "datelastmodified", "datelastaccessed"):
            st = os.stat(self.path)
            ts = {"datecreated": st.st_ctime, "datelastmodified": st.st_mtime,
                  "datelastaccessed": st.st_atime}[n]
            return datetime.datetime.fromtimestamp(ts)
        if n == "drive":
            return _DriveObj(self.path)
        if n == "shortname":
            return os.path.basename(os.path.abspath(self.path))
        if n == "shortpath":
            return self.path
        if n == "attributes":
            return 16        # Directory 位元（FileAttributes 常數）
        if n == "type":
            return "資料夾"
        if n == "parentfolder":
            parent = os.path.dirname(os.path.abspath(self.path))
            if parent == os.path.abspath(self.path):
                # 清單8：根目錄 ParentFolder 為 Nothing（FSO 語意）；
                # 原回根目錄本身，向上走迴圈永不結束。
                return None
            return _FolderObj(parent, self.engine)
        if n == "isrootfolder":
            return os.path.dirname(os.path.abspath(self.path)) == \
                os.path.abspath(self.path)
        return super().get_member(name, line)

    def qm_default_string(self):
        return self.path

    def call_member(self, name, refs, line=0):
        n = name.lower()
        vals = _vals(refs)
        if n == "createtextfile":
            name = to_string(vals[0], line)
            # 絕對/磁碟機路徑照 FSO 規則解析，純檔名接在資料夾下
            if re.match(r"^[A-Za-z]:", name) or name.startswith(("\\", "/")):
                path = self._resolve(name)
            else:
                path = os.path.join(self.path, name.replace("\\", "/"))
            return _TextStream(path, 2, create=True)
        if n == "delete":
            import shutil
            shutil.rmtree(self.path, ignore_errors=True)
            return EMPTY
        if n == "copy":
            import shutil
            shutil.copytree(self.path,
                            self._resolve(to_string(vals[0], line)),
                            dirs_exist_ok=True)
            return EMPTY
        if n == "move":
            import shutil
            dest = self._resolve(to_string(vals[0], line))
            shutil.move(self.path, dest)
            self.path = dest
            return EMPTY
        return super().call_member(name, refs, line)


class _DriveObj(QMObject):
    qm_type_name = "Drive"
    def __init__(self, path):
        self.path = path
        self._volume = ""

    def _letter(self):
        # 清單8：映射磁碟路徑（.../C/...）DriveLetter 回 C；
        # 原 splitdrive 在 Linux 回空字串。
        m = re.search(r"(?:^|/)([A-Za-z])(?:/|$)",
                      os.path.abspath(self.path).replace("\\", "/"))
        drive = os.path.splitdrive(os.path.abspath(self.path))[0]
        if drive:
            return drive.rstrip(":").upper()
        return m.group(1).upper() if m else ""

    def get_member(self, name, line=0):
        n = name.lower()
        if n == "driveletter":
            return self._letter()
        if n == "path":
            letter = self._letter()
            return (letter + ":\\") if letter else os.sep
        if n == "isready":
            # 清單12：非 Windows 映射磁碟（base/C 等目錄未建）
            # 原回 False，與 DriveExists 對任何代號回 True 矛盾，
            # 腳本先查 IsReady 永遠跳過磁碟操作；映射磁碟視為
            # 就緒（降級，與 DriveExists 既定作法一致）。
            if os.name != "nt" and self._letter():
                return True
            return os.path.exists(self.path)
        if n in ("totalsize", "freespace", "availablespace"):
            # 清單12：映射磁碟目錄未建時原 shutil.disk_usage
            # 直接洩漏 Python Errno 2（非 QMError、Err.Number
            # 無法對映）；改以最近存在上層目錄查容量（映射
            # 磁碟本就落在該檔案系統上，降級）。
            import shutil
            path = os.path.abspath(self.path)
            while not os.path.exists(path):
                parent = os.path.dirname(path)
                if parent == path:
                    break
                path = parent
            usage = shutil.disk_usage(path)
            return usage.total if n == "totalsize" else usage.free
        if n == "rootfolder":
            return _FolderObj(os.path.splitdrive(os.path.abspath(self.path))[0]
                              + os.sep)
        if n == "volumename":
            return self._volume
        if n == "drivetype":
            # DriveType 常數 Fixed=2（清單7 常數表）；非 Windows
            # 無法分辨 Removable/CDRom，推定 Fixed（降級明標）。
            return 2
        if n == "filesystem":
            return "NTFS" if os.name == "nt" else ""
        if n == "serialnumber":
            return 0
        if n == "sharename":
            return ""
        return super().get_member(name, line)

    def set_member(self, name, value, line=0):
        if name.lower() == "volumename":
            # 清單8：Drive.VolumeName 可寫（FSO 語意）；原不可寫。
            # 非 Windows 只存於物件（降級，不改真實磁碟標籤）。
            self._volume = to_string(value, line)
            return
        super().set_member(name, value, line)

    def qm_default_string(self):
        return self.get_member("path")


class _FSO(QMObject):
    qm_type_name = "FileSystemObject"

    def __init__(self, engine=None):
        # Step14E：帶 engine 以 base_dir 解析 Windows 路徑
        # （備忘錄.Q:9 desktop & "\\備忘錄.txt"、全面測試.Q:89 c:\\sys.txt）。
        self.engine = engine

    def _resolve(self, path):
        base = getattr(self.engine, "base_dir", "") if self.engine else ""
        return _resolve_win_path(path, base)

    def call_member(self, name, refs, line=0):
        n = name.lower()
        vals = _vals(refs)
        s = lambda i: to_string(vals[i], line) if i < len(vals) else ""
        r = lambda i: self._resolve(s(i))
        if n == "createtextfile":
            overwrite = truthy(_arg(refs, 1, True), line)
            if os.path.exists(r(0)) and not overwrite:
                raise QMError("檔案已存在：%s" % s(0), line)
            return _TextStream(r(0), 2, create=True)
        if n == "opentextfile":
            mode = _bankers_int(_arg(refs, 1, 1), line)
            if mode not in (1, 2, 8):
                # 清單8：OpenTextFile mode 只收 1讀/2寫/8附加
                # （ForReading/ForWriting/ForAppending）；原其他值
                # 被當附加模式默默開檔。
                raise QMError("OpenTextFile 模式須為 1、2 或 8", line)
            create = truthy(_arg(refs, 2, False), line)
            # Step14E：create=True 時先建檔再開（論壇格式.Q:55
            # OpenTextFile(fSourceName, ForReading, True)）；原實作
            # mode=1 不存在先 raise，create 永遠走不到。
            if create and not os.path.exists(r(0)):
                folder = os.path.dirname(os.path.abspath(r(0)))
                os.makedirs(folder, exist_ok=True)
                open(r(0), "wb").close()
            if mode == 1 and not os.path.exists(r(0)):
                raise QMError("檔案不存在：%s" % s(0), line)
            return _TextStream(r(0), mode)
        if n == "fileexists":
            return os.path.isfile(r(0))
        if n == "folderexists":
            return os.path.isdir(r(0))
        if n == "driveexists":
            if re.match(r"^[A-Za-z]:", s(0)) and os.name != "nt":
                return True      # 磁碟機映射目錄視為存在
            return os.path.exists(r(0))
        if n == "createfolder":
            if os.path.isdir(r(0)):
                # 清單8：FSO CreateFolder 已存在為錯誤 58
                # （原 exist_ok 默默成功，與 FSO 語意不符）。
                raise QMError("資料夾已存在：%s" % s(0), line)
            os.makedirs(r(0))
            return _FolderObj(r(0), self.engine)
        if n == "deletefile":
            paths = _glob_paths(r(0))
            if not paths or not os.path.exists(paths[0]):
                # 清單8：FSO DeleteFile/DeleteFolder 目標不存在
                # 為錯誤 53/76（原 ignore_errors 默默成功）。
                raise QMError("檔案不存在：%s" % s(0), line)
            for path in paths:
                os.remove(path)
            return EMPTY
        if n == "deletefolder":
            import shutil
            if not os.path.isdir(r(0)):
                raise QMError("資料夾不存在：%s" % s(0), line)
            shutil.rmtree(r(0))
            return EMPTY
        if n == "copyfile":
            import shutil
            overwrite = truthy(_arg(refs, 2, True), line)
            for path in _glob_paths(r(0)):
                dest = r(1)
                if os.path.isdir(dest):
                    dest = os.path.join(dest, os.path.basename(path))
                if not overwrite and os.path.exists(dest):
                    # 清單8：CopyFile overwrite=False 且目標存在
                    # 為錯誤 58（原忽略第三參數一律覆寫）。
                    raise QMError("檔案已存在：%s" % dest, line)
                folder = os.path.dirname(os.path.abspath(dest))
                os.makedirs(folder, exist_ok=True)
                shutil.copyfile(path, dest)
            return EMPTY
        if n == "copyfolder":
            import shutil
            shutil.copytree(r(0), r(1), dirs_exist_ok=True)
            return EMPTY
        if n == "movefile":
            import shutil
            dest = r(1)
            if os.path.isdir(dest):
                dest = os.path.join(dest, os.path.basename(r(0)))
            if os.path.exists(dest):
                # 清單8：FSO MoveFile 目標已存在為錯誤 58
                # （原 shutil.move 默默覆寫）。
                raise QMError("檔案已存在：%s" % dest, line)
            shutil.move(r(0), dest)
            return EMPTY
        if n == "movefolder":
            import shutil
            shutil.move(r(0), r(1))
            return EMPTY
        if n == "getfile":
            if not os.path.isfile(r(0)):
                # 清單8：GetFile/GetFolder 不存在為錯誤 53/76
                # （原回假物件，Size=0、日期 Empty 掩蓋錯誤）。
                raise QMError("檔案不存在：%s" % s(0), line)
            return _FileObj(r(0), self.engine)
        if n == "getfolder":
            if not os.path.isdir(r(0)):
                raise QMError("資料夾不存在：%s" % s(0), line)
            return _FolderObj(r(0), self.engine)
        if n == "getdrive":
            return _DriveObj(r(0))
        if n == "buildpath":
            # Step16C：FSO BuildPath 為純字串組合；Windows 磁碟路徑
            # 原被 _resolve 映射成 Linux 路徑，腳本字串比對全錯。
            base, name = s(0), s(1)
            if re.match(r"^[A-Za-z]:", base) or "\\" in base:
                return base.rstrip("\\/") + "\\" + name.lstrip("\\/")
            return self._resolve(base.rstrip("\\/") + "\\" + name)
        if n == "getabsolutepathname":
            return r(0)
        if n == "getbasename":
            # 清單15A：GetBaseName(".txt") 原回 ".txt"；FSO 以最後
            # 一點分主檔名/副檔名，主檔名應為空字串（推定）。
            _base = os.path.basename(s(0).replace("\\", "/"))
            return _base.rsplit(".", 1)[0] if "." in _base else _base
        if n == "getextensionname":
            return os.path.splitext(s(0).replace("\\", "/"))[1].lstrip(".")
        if n == "getfilename":
            # 清單15A：GetFileName("C:\\") 原回 "C:"；FSO 磁碟
            # 根目錄無檔名應回空字串（推定）。
            if re.fullmatch(r"[A-Za-z]:[\\\\/]*", s(0).strip()):
                return ""
            return os.path.basename(s(0).replace("\\", "/").rstrip("/"))
        if n == "getparentfoldername":
            raw = s(0)
            if re.match(r"^[A-Za-z]:", raw) or "\\" in raw:
                parent = raw.replace("/", "\\").rstrip("\\")
                return parent.rsplit("\\", 1)[0] if "\\" in parent else ""
            return os.path.dirname(r(0))
        if n == "getdrivename":
            m = re.match(r"^([A-Za-z]:)", s(0))
            if m:
                return m.group(1).upper()
            return os.path.splitdrive(r(0))[0]
        if n == "getspecialfolder":
            kind = _bankers_int(vals[0], line)
            if kind == 0:
                return _FolderObj(self._resolve(
                    os.environ.get("WINDIR", "C:\\Windows")), self.engine)
            if kind == 1:
                return _FolderObj(self._resolve(os.path.join(
                    os.environ.get("WINDIR", "C:\\Windows"), "System32")),
                    self.engine)
            if kind == 2:
                import tempfile
                return _FolderObj(tempfile.gettempdir(), self.engine)
            # 清單8：GetSpecialFolder 只收 0 Windows/1 System/
            # 2 Temporary（SpecialFolder 常數）；原其他值一律回暫存。
            raise QMError("GetSpecialFolder 模式須為 0、1 或 2", line)
        if n == "gettempname":
            import tempfile
            fd, path = tempfile.mkstemp(prefix="rad", suffix=".tmp")
            os.close(fd)
            os.remove(path)
            return os.path.basename(path)
        return super().call_member(name, refs, line)

    def get_member(self, name, line=0):
        if name.lower() == "drives":
            drives = []
            if os.name == "nt":
                import string
                for letter in string.ascii_uppercase:
                    if os.path.exists(letter + ":\\"):
                        drives.append(_DriveObj(letter + ":\\"))
            else:
                # 清單12：非 Windows 原回 _DriveObj("/")，
                # For Each Drives 的 DriveLetter 為空字串、
                # Path 為 "/"，與 GetDrive("C:")/DriveExists
                # 的映射磁碟不一致；改回映射 C 磁碟（降級，
                # 單一磁碟與原 Count=1 相同）。
                drives.append(_DriveObj(self._resolve("C:\\")))
            return _Collection(drives)
        return super().get_member(name, line)


def _glob_paths(pattern):
    import glob
    if any(c in pattern for c in "*?"):
        return glob.glob(pattern)
    return [pattern]


class _ShellExec(QMObject):
    def __init__(self, proc):
        self.proc = proc
        self._out = None

    def _read_out(self):
        if self._out is None:
            try:
                data, _ = self.proc.communicate(timeout=30)
            except Exception:
                data = b""
            self._out = decode_text(data or b"")
        return self._out

    def get_member(self, name, line=0):
        n = name.lower()
        if n == "status":
            return 0 if self.proc.poll() is None else 1
        if n == "exitcode":
            return self.proc.poll() or 0
        if n == "processid":
            return self.proc.pid
        if n == "stdout":
            outer = self

            class _Std(QMObject):
                def call_member(self, m, refs, line=0):
                    if m.lower() in ("readall", "readline"):
                        return outer._read_out()
                    if m.lower() == "close":
                        return EMPTY
                    return super().call_member(m, refs, line)

                def get_member(self, m, line=0):
                    if m.lower() == "atendofstream":
                        return True
                    return super().get_member(m, line)
            return _Std()
        return super().get_member(name, line)

    def call_member(self, name, refs, line=0):
        if name.lower() == "terminate":
            self.proc.terminate()
            return EMPTY
        return super().call_member(name, refs, line)


class _WshShell(QMObject):
    qm_type_name = "WshShell"
    def __init__(self, engine):
        self.engine = engine

    def get_member(self, name, line=0):
        n = name.lower()
        if n == "currentdirectory":
            return os.getcwd()
        if n == "specialfolders":
            shell = self

            class _SF(QMObject):
                def call_member(self, m, refs, line=0):
                    if m.lower() == "item":
                        return shell._special(to_string(_vals(refs)[0], line))
                    return super().call_member(m, refs, line)

                def default_call(self, refs, line=0):
                    return shell._special(to_string(_vals(refs)[0], line))
            return _SF()
        if n == "environment":
            class _Env(QMObject):
                # 清單15A：Environment 集合原只有讀 Item，寫
                # e.Item("X")="1" 與 e.Remove("X") 洩漏 Python
                # IndexError；WSH WshEnvironment 有 Item 讀寫/
                # Remove/Count/Length（推定標準語意）。
                def default_call(self, refs, line=0):
                    vals = _vals(refs)
                    return os.environ.get(
                        to_string(vals[0], line), "") if vals else ""

                def qm_set_indexed(self, m, args, value, line=0):
                    if m.lower() == "item" and args:
                        os.environ[to_string(args[0], line)] = \
                            to_string(value, line)
                        return
                    raise QMError("Environment 屬性不可賦值：%s" % m, line)

                def get_member(self, m, line=0):
                    if m.lower() in ("count", "length"):
                        return len(os.environ)
                    return super().get_member(m, line)

                def call_member(self, m, refs, line=0):
                    vals = _vals(refs)
                    if m.lower() == "item":
                        return os.environ.get(
                            to_string(vals[0], line), "") if vals else ""
                    if m.lower() == "remove":
                        if vals:
                            os.environ.pop(to_string(vals[0], line), None)
                        return EMPTY
                    return super().call_member(m, refs, line)
            return _Env()
        return super().get_member(name, line)

    def set_member(self, name, value, line=0):
        if name.lower() == "currentdirectory":
            os.chdir(to_string(value, line))
            return
        super().set_member(name, value, line)

    def _special(self, name):
        home = os.path.expanduser("~")
        table = {
            "desktop": os.path.join(home, "Desktop"),
            "mydocuments": os.path.join(home, "Documents"),
            "appdata": os.environ.get("APPDATA", home),
            "startup": os.path.join(home, "AppData", "Roaming", "Microsoft",
                                    "Windows", "Start Menu", "Programs",
                                    "Startup"),
            "startmenu": os.path.join(home, "AppData", "Roaming", "Microsoft",
                                      "Windows", "Start Menu"),
            "programs": os.path.join(home, "AppData", "Roaming", "Microsoft",
                                     "Windows", "Start Menu", "Programs"),
            "recent": os.path.join(home, "AppData", "Roaming", "Microsoft",
                                   "Windows", "Recent"),
            "sendto": os.path.join(home, "AppData", "Roaming", "Microsoft",
                                   "Windows", "SendTo"),
            "favorites": os.path.join(home, "Favorites"),
            "fonts": os.path.join(os.environ.get("WINDIR", "C:\\Windows"),
                                  "Fonts"),
            "allusersdesktop": os.path.join(
                os.environ.get("PUBLIC", "C:\\Users\\Public"), "Desktop"),
        }
        # 清單8：SpecialFolders 未知名稱回空字串（推定 WSH 語意）；
        # 原回 home 目錄，腳本拼路徑會寫到錯誤位置。
        return table.get(name.lower().replace(" ", ""), "")

    def _translate_cmd(self, cmd):
        """Step14E：非 Windows 上翻譯 WshShell.Run 的 cmd 指令。

        證據全面測試.Q:88 ws.run "cmd /c systeminfo >>c:\\sys.txt",0,true
        與 105-107 "%comspec% /c regsvr32 /s scrrun.dll" 等。原實作直接
        交給 sh：cmd 不存在、c:\\sys.txt 不建立，下一句 OpenTextFile
        就報檔案不存在整支停掉。翻譯：展開 %comspec%/%VAR%、剝除
        cmd /c 前綴、把磁碟機路徑改寫到 _resolve_win_path 映射位置
        （並先建父目錄讓 >> 轉向成功）。systeminfo 等 Windows 指令
        本身不存在時 sh 仍會建立轉向檔案、回傳非零碼，腳本可續行
        （降級：內容為空，非真實硬體資訊）。
        """
        if os.name == "nt":
            return cmd
        env = {k.upper(): v for k, v in os.environ.items()}
        env.setdefault("COMSPEC", "cmd")
        cmd = re.sub(r"%([^%]+)%",
                     lambda m: env.get(m.group(1).upper(), m.group(0)), cmd)
        cmd = re.sub(r"^\s*(?:cmd(?:\.exe)?)\s+/[ck]\s+", "", cmd,
                     flags=re.IGNORECASE)
        base = getattr(self.engine, "base_dir", "") if self.engine else ""

        def _map(m):
            mapped = _resolve_win_path(m.group(0), base)
            folder = os.path.dirname(os.path.abspath(mapped))
            try:
                os.makedirs(folder, exist_ok=True)
            except OSError:
                pass
            return mapped
        cmd = re.sub(r"[A-Za-z]:\\[^\s\"'<>|]*", _map, cmd)
        return cmd

    def call_member(self, name, refs, line=0):
        n = name.lower()
        vals = _vals(refs)
        eng = self.engine
        # 範例寫法 Obj.SpecialFolders("desktop")：屬性當方法直接呼叫
        if n == "specialfolders":
            return self._special(to_string(vals[0], line))
        if n == "environment":
            # 清單8：Shell.Environment("Process") 回環境變數集合
            # （再以 env("PATH") 取值，WSH 語意）；原把 "Process"
            # 當變數名回空字串，Set env=... 報需要物件。
            return self.get_member("environment", line)
        if n == "run":
            cmd = to_string(vals[0], line)
            wait = truthy(_arg(refs, 2, False), line)
            if eng is not None and eng.backend is not None and not wait:
                eng.backend.run_app(cmd)
                # Step14E：WshShell.Run 未等待時回傳 0（等待才回傳
                # 結束碼）；原回傳 backend 的 pid，範例雖未用回傳值
                # （全面測試.Q:88/105-107），語意仍應對齊 VB。
                return 0
            proc = subprocess.Popen(self._translate_cmd(cmd), shell=True)
            if wait:
                return proc.wait()
            return 0
        if n == "exec":
            proc = subprocess.Popen(to_string(vals[0], line), shell=True,
                                    stdout=subprocess.PIPE,
                                    stderr=subprocess.STDOUT)
            return _ShellExec(proc)
        if n == "popup":
            text = to_string(vals[0], line)
            title = to_string(_arg(refs, 2, "按鍵精靈"), line)
            buttons = _bankers_int(_arg(refs, 3, 0), line)
            # Step14E：Popup(text, 秒數, title, buttons) 逾時自動關閉
            # 並回傳 -1（獲取窗口信息.Q:13「3秒後窗口自動關閉」）；
            # 原實作忽略秒數、無限等使用者按鈕。降級：逾時後對話框
            # 本體由 UI bridge 決定是否還留著，引擎先回傳 -1 繼續。
            timeout = to_number(_arg(refs, 1, 0), line)
            if eng is None:
                return 1
            if timeout and timeout > 0:
                box = []
                th = threading.Thread(
                    target=lambda: box.append(
                        eng._msgbox(text, title, buttons)), daemon=True)
                th.start()
                th.join(timeout)
                return box[0] if box else -1
            return eng._msgbox(text, title, buttons)
        if n == "sendkeys":
            if eng is None or eng.backend is None:
                raise QMError("SendKeys 需要鍵盤滑鼠裝置", line)
            _send_keys(eng.backend, to_string(vals[0], line))
            return EMPTY
        if n == "appactivate":
            title = to_string(vals[0], line)
            if eng is not None and eng.backend is not None:
                hwnd = eng.backend.window_find("", title)
                if hwnd:
                    eng.backend.window_active(hwnd)
                    return True
            return False
        if n == "expandEnvironmentStrings".lower():
            # Windows %VAR% 展開（大小寫不分；未定義保留原樣）
            env = {k.upper(): v for k, v in os.environ.items()}
            return re.sub(r"%([^%]+)%",
                          lambda m: env.get(m.group(1).upper(),
                                            m.group(0)),
                          to_string(vals[0], line))
        if n in ("regread", "regwrite", "regdelete"):
            return _registry(n, vals, line)
        if n == "createshortcut":
            path = to_string(vals[0], line)

            class _Shortcut(QMObject):
                def __init__(self):
                    self.props = {}

                def set_member(self, m, v, line=0):
                    self.props[m.lower()] = v

                def get_member(self, m, line=0):
                    return self.props.get(m.lower(), "")

                def call_member(self, m, refs, line=0):
                    if m.lower() == "save":
                        with open(path, "w", encoding="utf-8") as f:
                            f.write("[InternetShortcut]\nURL=%s\n" %
                                    self.props.get("targetpath", ""))
                        return EMPTY
                    return super().call_member(m, refs, line)
            return _Shortcut()
        if n == "logevent":
            return True
        return super().call_member(name, refs, line)


def _registry(action, vals, line):
    try:
        import winreg
    except ImportError:
        raise QMError("登錄檔存取僅支援 Windows", line)
    path = to_string(vals[0], line)
    roots = {"HKCU": winreg.HKEY_CURRENT_USER, "HKLM": winreg.HKEY_LOCAL_MACHINE,
             "HKCR": winreg.HKEY_CLASSES_ROOT, "HKU": winreg.HKEY_USERS,
             "HKEY_CURRENT_USER": winreg.HKEY_CURRENT_USER,
             "HKEY_LOCAL_MACHINE": winreg.HKEY_LOCAL_MACHINE}
    parts = path.split("\\")
    root = roots.get(parts[0].upper())
    if root is None:
        raise QMError("不認識的登錄檔根鍵：%s" % parts[0], line)
    subkey = "\\".join(parts[1:-1]) if path.endswith("\\") else \
        "\\".join(parts[1:])
    value_name = None
    if not path.endswith("\\") and len(parts) > 1:
        # 最後一段可能是值名：先試整段當子鍵，失敗再拆
        try:
            with winreg.OpenKey(root, subkey) as key:
                if action == "regread":
                    return winreg.QueryValueEx(key, "")[0]
        except OSError:
            subkey = "\\".join(parts[1:-1])
            value_name = parts[-1]
    if action == "regread":
        with winreg.OpenKey(root, subkey) as key:
            return winreg.QueryValueEx(key, value_name or "")[0]
    if action == "regwrite":
        value = vals[1] if len(vals) > 1 else ""
        vtype = to_string(_arg([Ref.of_value(v) for v in vals], 2, ""), line)
        with winreg.CreateKey(root, subkey) as key:
            if vtype.upper() == "REG_DWORD":
                winreg.SetValueEx(key, value_name or "", 0, winreg.REG_DWORD,
                                  int(to_number(value, line)))
            else:
                winreg.SetValueEx(key, value_name or "", 0, winreg.REG_SZ,
                                  to_string(value, line))
        return EMPTY
    if action == "regdelete":
        with winreg.OpenKey(root, subkey, 0, winreg.KEY_SET_VALUE) as key:
            winreg.DeleteValue(key, value_name or "")
        return EMPTY
    return EMPTY


_SENDKEYS_SPECIAL = {
    "ENTER": 13, "TAB": 9, "ESC": 27, "BACKSPACE": 8, "BS": 8, "BKSP": 8,
    "DELETE": 46, "DEL": 46, "INSERT": 45, "INS": 45, "HOME": 36, "END": 35,
    "PGUP": 33, "PGDN": 34, "UP": 38, "DOWN": 40, "LEFT": 37, "RIGHT": 39,
    "SPACE": 32, "CAPSLOCK": 20, "NUMLOCK": 144, "SCROLLLOCK": 145,
    "PRTSC": 44, "BREAK": 19, "HELP": 47,
}
for _i in range(1, 17):
    _SENDKEYS_SPECIAL["F%d" % _i] = 111 + _i


def _send_keys(backend, text):
    """WScript.Shell SendKeys 語法：^Ctrl %Alt +Shift {ENTER} {A 3} 等。"""
    i = 0
    mods = []
    while i < len(text):
        ch = text[i]
        if ch in "^%+":
            mods.append({"^": 17, "%": 18, "+": 16}[ch])
            i += 1
            continue
        if ch == "{":
            end = text.find("}", i)
            if end < 0:
                raise QMError("SendKeys 格式錯誤：缺少 }")
            inner = text[i + 1:end].strip()
            i = end + 1
            parts = inner.split()
            key_name = parts[0].upper() if parts else ""
            count = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 1
            if key_name in _SENDKEYS_SPECIAL:
                vk = _SENDKEYS_SPECIAL[key_name]
                for m in mods:
                    backend.key_down(m)
                backend.key_press(vk, count)
                for m in reversed(mods):
                    backend.key_up(m)
            else:
                for _ in range(count):
                    backend.say_string(parts[0] if parts else "")
            mods = []
            continue
        if ch in "()":
            i += 1
            continue
        if mods:
            for m in mods:
                backend.key_down(m)
            backend.key_press(parse_key(ch), 1)
            for m in reversed(mods):
                backend.key_up(m)
            mods = []
        else:
            backend.say_string(ch)
        i += 1



class _AdoStream(QMObject):
    qm_type_name = "Stream"
    """ADODB.Stream 內建實作（文字模式為主，二進位模式基本支援）。

    Type 1=二進位、2=文字；Charset 指定文字編碼；Open/Close、
    WriteText/ReadText、LoadFromFile/SaveToFile、Position/Size/EOS/State。
    """

    def __init__(self, engine=None):
        self.engine = engine
        self._type = 2
        self._charset = "utf-8"
        self._data = bytearray()
        self._pos = 0
        self._open = False

    def _codec(self):
        name = (self._charset or "utf-8").strip().lower()
        return {"unicode": "utf-16-le", "utf-8": "utf-8",
                "ascii": "ascii", "big5": "big5", "gb2312": "gbk",
                "gbk": "gbk"}.get(name, name)

    def _encode(self, text):
        try:
            return text.encode(self._codec(), errors="replace")
        except LookupError:
            return text.encode("utf-8", errors="replace")

    def _decode(self, data):
        try:
            return data.decode(self._codec(), errors="replace")
        except LookupError:
            return data.decode("utf-8", errors="replace")

    def _require_open(self, line):
        if not self._open:
            raise QMError("ADODB.Stream 尚未 Open", line)

    def get_member(self, name, line=0):
        n = name.lower()
        if n == "type":
            return self._type
        if n == "charset":
            return self._charset
        if n == "position":
            return self._pos
        if n == "size":
            return len(self._data)
        if n == "eos":
            return self._pos >= len(self._data)
        if n == "state":
            return 1 if self._open else 0
        if n == "mode":
            return 3
        return super().get_member(name, line)

    def set_member(self, name, value, line=0):
        n = name.lower()
        if n == "type":
            type_ = int(to_number(value, line))
            if type_ not in (1, 2):
                # 清單8：ADODB.Stream Type 只收 1二進位/2文字
                # （adTypeBinary/adTypeText）；原任意值接受。
                raise QMError("ADODB.Stream Type 須為 1 或 2", line)
            self._type = type_
            return
        if n == "charset":
            charset = to_string(value, line)
            # 清單15A：ADODB.Stream Charset 原不驗證，未知編碼
            # 默默退 UTF-8 寫讀；未知 charset 應明確報錯（推定）。
            import codecs
            try:
                codecs.lookup({"unicode": "utf-16-le",
                               "gb2312": "gbk"}.get(
                                   charset.strip().lower(), charset))
            except (LookupError, ValueError):
                raise QMError("ADODB.Stream Charset 不認識的編碼：%s"
                              % charset, line)
            self._charset = charset
            return
        if n == "position":
            pos = int(to_number(value, line))
            if pos < 0:
                raise QMError("ADODB.Stream Position 不可為負數", line)
            self._pos = pos
            return
        if n == "mode":
            return
        super().set_member(name, value, line)

    def call_member(self, name, refs, line=0):
        n = name.lower()
        vals = _vals(refs)
        if n == "open":
            self._open = True
            return EMPTY
        if n == "close":
            self._open = False
            return EMPTY
        if n == "writetext":
            self._require_open(line)
            if self._type != 2:
                raise QMError("ADODB.Stream WriteText 需要文字模式"
                              "（Type=2）", line)
            data = self._encode(to_string(vals[0], line)
                                 if vals else "")
            if _arg(refs, 1, 0) == 1:      # adWriteLine
                data += self._encode("\r\n")
            end = self._pos + len(data)
            if end > len(self._data):
                self._data.extend(b"\x00" * (end - len(self._data)))
            self._data[self._pos:end] = data
            self._pos = end
            return EMPTY
        if n == "readtext":
            self._require_open(line)
            text = self._decode(bytes(self._data[self._pos:]))
            num = _arg(refs, 0, -1)
            num = -1 if num is EMPTY else int(to_number(num, line))
            if num == -2:
                # 清單8：ReadText(adReadLine=-2) 只讀一行；
                # 原 -2 被當讀全部。
                text = text.split("\n", 1)[0].rstrip("\r")
                self._pos += len(self._encode(text)) + \
                    (2 if self._data[self._pos + len(
                        self._encode(text)):self._pos + len(
                        self._encode(text)) + 2] == b"\r\n" else 1)
                self._pos = min(self._pos, len(self._data))
                return text
            if num >= 0:
                text = text[:num]
            self._pos += len(self._encode(text))
            return text
        if n == "write":
            self._require_open(line)
            if self._type != 1:
                # 清單8：Write/WriteText 模式不符為錯誤（ADODB 語意）；
                # 原兩者皆可混用。
                raise QMError("ADODB.Stream Write 需要二進位模式"
                              "（Type=1）", line)
            raw = vals[0] if vals else b""
            data = raw if isinstance(raw, (bytes, bytearray)) else \
                self._encode(to_string(raw, line))
            end = self._pos + len(data)
            if end > len(self._data):
                self._data.extend(b"\x00" * (end - len(self._data)))
            self._data[self._pos:end] = data
            self._pos = end
            return EMPTY
        if n == "read":
            self._require_open(line)
            num = _arg(refs, 0, -1)
            num = -1 if num is EMPTY else int(to_number(num, line))
            chunk = bytes(self._data[self._pos:
                                     None if num < 0 else self._pos + num])
            self._pos += len(chunk)
            return chunk
        if n == "loadfromfile":
            path = to_string(vals[0], line)
            if not os.path.isabs(path) and self.engine is not None:
                cand = os.path.join(self.engine.base_dir, path)
                if os.path.isfile(cand):
                    path = cand
            try:
                with open(path, "rb") as f:
                    self._data = bytearray(f.read())
            except OSError as e:
                raise QMError("ADODB.Stream LoadFromFile 失敗：%s" % e, line)
            self._pos = 0
            self._open = True
            return EMPTY
        if n == "savetofile":
            path = to_string(vals[0], line)
            if not os.path.isabs(path) and self.engine is not None:
                path = os.path.join(self.engine.base_dir, path)
            options = _arg(refs, 1, 1)
            options = 1 if options is EMPTY else int(to_number(options, line))
            if options != 2 and os.path.exists(path):
                raise QMError("ADODB.Stream SaveToFile 檔案已存在：%s" % path,
                              line)
            try:
                with open(path, "wb") as f:
                    f.write(bytes(self._data))
            except OSError as e:
                raise QMError("ADODB.Stream SaveToFile 失敗：%s" % e, line)
            return EMPTY
        if n == "flush":
            # 清單8：ADODB.Stream.Flush 方法（原報沒有方法）
            self._require_open(line)
            return EMPTY
        if n == "seteos":
            del self._data[self._pos:]
            return EMPTY
        if n == "skipline":
            self._require_open(line)
            idx = self._data.find(b"\n", self._pos)
            self._pos = len(self._data) if idx < 0 else idx + 1
            return EMPTY
        if n == "copyto":
            dest = vals[0] if vals else None
            if isinstance(dest, _AdoStream):
                dest._data = bytearray(self._data[self._pos:])
                dest._pos = 0
                self._pos = len(self._data)
            return EMPTY
        return super().call_member(name, refs, line)


class _Match(QMObject):
    qm_type_name = "Match"
    def __init__(self, match):
        self._m = match

    def get_member(self, name, line=0):
        n = name.lower()
        if n == "value":
            return self._m.group(0)
        if n == "firstindex":
            return self._m.start()
        if n == "length":
            return self._m.end() - self._m.start()
        if n == "submatches":
            subs = [g if g is not None else "" for g in self._m.groups()]

            class _Subs(QMObject):
                def get_member(self, m, line=0):
                    if m.lower() == "count":
                        return len(subs)
                    return super().get_member(m, line)

                def default_call(self, refs, line=0):
                    idx = int(to_number(_vals(refs)[0], line))
                    if not 0 <= idx < len(subs):
                        raise QMError(
                            "陣列索引超出範圍：SubMatches(%d)" % idx, line)
                    return subs[idx]

                def call_member(self, m, refs, line=0):
                    if m.lower() == "item":
                        return self.default_call(refs, line)
                    return super().call_member(m, refs, line)
            return _Subs()
        return super().get_member(name, line)

    def call_member(self, name, refs, line=0):
        # Step16C：m.SubMatches(0) 括號寫法原報「物件沒有方法」
        # （SubMatches 只實作 get_member）。
        if name.lower() == "submatches":
            subs = self.get_member("submatches", line)
            return subs.default_call(refs, line) if refs else subs
        if name.lower() == "item":
            return self
        return super().call_member(name, refs, line)

    def qm_default_string(self):
        return self._m.group(0)


class _Matches(QMObject):
    qm_type_name = "Matches"
    def __init__(self, matches):
        self._matches = matches

    def get_member(self, name, line=0):
        if name.lower() == "count":
            return len(self._matches)
        return super().get_member(name, line)

    def default_call(self, refs, line=0):
        idx = int(to_number(_vals(refs)[0], line))
        if not 0 <= idx < len(self._matches):
            # 清單8：Matches 索引超出範圍報索引錯誤（原洩漏 Python
            # IndexError 英文訊息）。
            raise QMError("陣列索引超出範圍：Matches(%d)" % idx, line)
        return self._matches[idx]

    def call_member(self, name, refs, line=0):
        if name.lower() == "item":
            return self.default_call(refs, line)
        return super().call_member(name, refs, line)

    def qm_iterate(self):
        return list(self._matches)


class _RegExp(QMObject):
    qm_type_name = "RegExp"
    def __init__(self):
        self.pattern = ""
        self.ignore_case = False
        self.global_ = False
        self.multiline = False

    def _compile(self, line=0):
        flags = 0
        if self.ignore_case:
            flags |= re.IGNORECASE
        if self.multiline:
            flags |= re.MULTILINE
        try:
            return re.compile(self.pattern, flags)
        except re.error as e:
            raise QMError("RegExp 樣式錯誤：%s" % e, line)

    def get_member(self, name, line=0):
        n = name.lower()
        if n == "pattern":
            return self.pattern
        if n == "ignorecase":
            return self.ignore_case
        if n == "global":
            return self.global_
        if n == "multiline":
            return self.multiline
        return super().get_member(name, line)

    def set_member(self, name, value, line=0):
        n = name.lower()
        if n == "pattern":
            self.pattern = to_string(value, line)
        elif n == "ignorecase":
            self.ignore_case = truthy(value, line)
        elif n == "global":
            self.global_ = truthy(value, line)
        elif n == "multiline":
            self.multiline = truthy(value, line)
        else:
            super().set_member(name, value, line)

    def call_member(self, name, refs, line=0):
        n = name.lower()
        vals = _vals(refs)
        rx = self._compile(line)
        if n == "test":
            return rx.search(to_string(vals[0], line)) is not None
        if n == "execute":
            text = to_string(vals[0], line)
            if self.global_:
                found = [_Match(m) for m in rx.finditer(text)]
            else:
                m = rx.search(text)
                found = [_Match(m)] if m else []
            return _Matches(found)
        if n == "replace":
            text = to_string(vals[0], line)
            repl = to_string(vals[1], line)
            # 清單8：VBScript RegExp.Replace 的 $$ 表示字面 $；
            # 原轉換後 Python re 仍輸出 $$。先以佔位符保護。
            repl = repl.replace("$$", "\x00")
            repl = re.sub(r"\$(\d+)", r"\\g<\1>", repl)
            repl = repl.replace("$&", r"\g<0>")
            repl = repl.replace("\x00", "$")
            return rx.sub(repl, text, count=0 if self.global_ else 1)
        return super().call_member(name, refs, line)


class _ErrObject(QMObject):
    qm_type_name = "Err"
    def __init__(self, engine):
        self.engine = engine
        self.number = 0
        self.description = ""
        self.source = ""
        self.helpfile = ""
        self.helpcontext = 0

    def get_member(self, name, line=0):
        n = name.lower()
        if n == "number":
            return self.number
        if n == "description":
            return self.description
        if n == "source":
            return self.source
        if n == "helpfile":
            return self.helpfile
        if n == "helpcontext":
            return self.helpcontext
        return super().get_member(name, line)

    def set_member(self, name, value, line=0):
        n = name.lower()
        if n == "number":
            self.number = int(to_number(value, line))
        elif n == "description":
            self.description = to_string(value, line)
        elif n == "source":
            self.source = to_string(value, line)
        elif n == "helpfile":
            # 清單8：Err.HelpFile/HelpContext 可寫（原唯讀回空/0）
            self.helpfile = to_string(value, line)
        elif n == "helpcontext":
            self.helpcontext = int(to_number(value, line))
        else:
            super().set_member(name, value, line)

    def call_member(self, name, refs, line=0):
        n = name.lower()
        vals = _vals(refs)
        if n == "clear":
            self.number = 0
            self.description = ""
            self.source = ""
            self.helpfile = ""
            self.helpcontext = 0
            return EMPTY
        if n == "raise":
            self.number = int(to_number(vals[0], line)) if vals else 0
            # Step16C：Err.Raise(number, source, description) 原丟棄
            # source，Err.Source 永遠空字串。
            self.source = to_string(_arg(refs, 1, ""), line) \
                if len(vals) > 1 and vals[1] is not EMPTY else ""
            self.description = to_string(_arg(refs, 2, ""), line) \
                if len(vals) > 2 and vals[2] is not EMPTY else ""
            # 清單8：Err.Raise 第 4/5 參數 helpfile/helpcontext
            # 原丟棄，Err.HelpFile 永遠空字串。
            self.helpfile = to_string(_arg(refs, 3, ""), line) \
                if len(vals) > 3 and vals[3] is not EMPTY else ""
            self.helpcontext = int(to_number(_arg(refs, 4, 0), line)) \
                if len(vals) > 4 and vals[4] is not EMPTY else 0
            raise QMError(self.description or ("錯誤 %d" % self.number), line,
                          err_number=self.number, err_source=self.source)
        return super().call_member(name, refs, line)

    def qm_default_string(self):
        return str(self.number)


class _ComWrapper(QMObject):
    """win32com 物件包裝（僅 Windows 且有安裝 pywin32 時）。"""

    def __init__(self, obj):
        self._obj = obj

    def _wrap(self, v):
        if v is None or isinstance(v, (str, int, float, bool)):
            return v if v is not None else EMPTY
        return _ComWrapper(v)

    def get_member(self, name, line=0):
        try:
            return self._wrap(getattr(self._obj, name))
        except Exception as e:
            raise QMError("COM 物件屬性錯誤 %s：%s" % (name, e), line)

    def set_member(self, name, value, line=0):
        try:
            setattr(self._obj, name, value)
        except Exception as e:
            raise QMError("COM 物件屬性寫入錯誤 %s：%s" % (name, e), line)

    def call_member(self, name, refs, line=0):
        try:
            fn = getattr(self._obj, name)
            return self._wrap(fn(*_vals(refs)))
        except QMError:
            raise
        except Exception as e:
            raise QMError("COM 方法錯誤 %s：%s" % (name, e), line)

    def default_call(self, refs, line=0):
        try:
            return self._wrap(self._obj(*_vals(refs)))
        except Exception as e:
            raise QMError("COM 物件呼叫錯誤：%s" % e, line)


# ================================================================ 常數
CONSTANTS = {
    "vbcr": "\r", "vblf": "\n", "vbcrlf": "\r\n", "vbnewline": "\r\n",
    "vbtab": "\t", "vbback": "\b", "vbformfeed": "\f", "vbverticaltab": "\v",
    "vbnullchar": "\0", "vbnullstring": "",
    "vbtrue": -1, "vbfalse": 0,
    "vbokonly": 0, "vbokcancel": 1, "vbabortretryignore": 2,
    "vbyesnocancel": 3, "vbyesno": 4, "vbretrycancel": 5,
    "vbcritical": 16, "vbquestion": 32, "vbexclamation": 48,
    "vbinformation": 64, "vbdefaultbutton1": 0, "vbdefaultbutton2": 256,
    "vbdefaultbutton3": 512, "vbdefaultbutton4": 768,
    "vbapplicationmodal": 0, "vbsystemmodal": 4096,
    "vbok": 1, "vbcancel": 2, "vbabort": 3, "vbretry": 4,
    "vbignore": 5, "vbyes": 6, "vbno": 7,
    "vbblack": 0x000000, "vbred": 0x0000FF, "vbgreen": 0x00FF00,
    "vbyellow": 0x00FFFF, "vbblue": 0xFF0000, "vbmagenta": 0xFF00FF,
    "vbcyan": 0xFFFF00, "vbwhite": 0xFFFFFF,
    "vbbinarycompare": 0, "vbtextcompare": 1,
    "vbsunday": 1, "vbmonday": 2, "vbtuesday": 3, "vbwednesday": 4,
    "vbthursday": 5, "vbfriday": 6, "vbsaturday": 7,
    "vbusesystem": 0, "vbusesystemdayofweek": 0,
    "vbjanuary": 1, "vbfebruary": 2, "vbmarch": 3, "vbapril": 4,
    "vbmay": 5, "vbjune": 6, "vbjuly": 7, "vbaugust": 8,
    "vbseptember": 9, "vboctober": 10, "vbnovember": 11, "vbdecember": 12,
    "vbgeneraldate": 0, "vblongdate": 1, "vbshortdate": 2,
    "vblongtime": 3, "vbshorttime": 4,
    "vbempty": 0, "vbnull": 1, "vbinteger": 2, "vblong": 3,
    "vbsingle": 4, "vbdouble": 5, "vbcurrency": 6, "vbdate": 7,
    "vbstring": 8, "vbobject": 9, "vberror": 10, "vbboolean": 11,
    "vbvariant": 12, "vbdataobject": 13, "vbdecimal": 14, "vbbyte": 17,
    "vbarray": 8192,
    "vbtristatetrue": -1, "vbtristatefalse": 0, "vbtristateusedefault": -2,
    "forreading": 1, "forwriting": 2, "forappending": 8,
    "vbreadonly": 1, "vbhidden": 2, "vbsystem": 4, "vbvolume": 8,
    "vbdirectory": 16, "vbarchive": 32, "vbalias": 64,
    "windowsfolder": 0, "systemfolder": 1, "temporaryfolder": 2,
    # 清單7：command.xml 常數分類（其他/MsgBox/日期和時間/比較/
    # Tristate/DriveType/FileAttributes）原缺下列常數，引用時
    # 靜默變 Empty（如 Err.Raise vbObjectError+1 變 1）。
    # 值依 VBScript 標準常數表。
    "vbobjecterror": -2147221504,
    "vbfirstjan1": 1, "vbfirstfourdays": 2, "vbfirstfullweek": 3,
    "vbmsgboxhelpbutton": 16384, "vbmsgboxsetforeground": 65536,
    "vbmsgboxright": 524288, "vbmsgboxrtlreading": 1048576,
    "vbdatabasecompare": 2,
    "tristatetrue": -1, "tristatefalse": 0, "tristateusedefault": -2,
    "unknowntype": 0, "removable": 1, "fixed": 2, "remote": 3,
    "cdrom": 4, "ramdisk": 5,
    "normal": 0, "readonly": 1, "hidden": 2, "system": 4, "volume": 8,
    "directory": 16, "archive": 32, "alias": 64, "compressed": 2048,
    "pi": math.pi,
}


# ================================================================ 顏色/找圖
def _make_bmp_bytes(w, h, bgr):
    """由 BGR bytes（由上而下）組出 24bpp BMP bytes（錯誤截圖用，
    與 qm_plugins._make_bmp 同格式，避免引擎反向依賴插件模組）。"""
    row_size = ((w * 3 + 3) // 4) * 4
    pad = row_size - w * 3
    img_size = row_size * h
    header = struct.pack("<2sIHHI", b"BM", 54 + img_size, 0, 0, 54)
    dib = struct.pack("<IiiHHIIiiII", 40, w, h, 1, 24, 0, img_size,
                      2835, 2835, 0, 0)
    rows = []
    for row in range(h - 1, -1, -1):
        rows.append(bgr[row * w * 3:(row + 1) * w * 3] + b"\x00" * pad)
    return header + dib + b"".join(rows)


def _color_bgr(value, line=0):
    """顏色參數（"BBGGRR" 字串或數字）→ (r, g, b)。"""
    if isinstance(value, str):
        s = value.strip().lstrip("#")
        if len(s) == 6:
            try:
                b, g, r = int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16)
                return r, g, b
            except ValueError:
                pass
        value = to_number(value, line)
    n = int(to_number(value, line)) & 0xFFFFFF
    return n & 0xFF, (n >> 8) & 0xFF, (n >> 16) & 0xFF


def _bgr_string(r, g, b):
    return "%02X%02X%02X" % (b & 0xFF, g & 0xFF, r & 0xFF)


def _parse_bmp(data, line=0):
    """自寫 BMP 解析（8/24/32bpp，未壓縮）。回傳 (寬, 高, [(r,g,b), ...])，
    像素由上而下、由左而右；洋紅 (255,0,255) 視為透明由呼叫端處理。"""
    if len(data) < 54 or data[0:2] != b"BM":
        raise QMError("不是有效的 BMP 圖片", line)
    data_off = struct.unpack_from("<I", data, 10)[0]
    header_size = struct.unpack_from("<I", data, 14)[0]
    if header_size < 40:
        raise QMError("不支援的 BMP 格式（表頭太舊）", line)
    width, height = struct.unpack_from("<ii", data, 18)
    planes, bpp = struct.unpack_from("<HH", data, 26)
    compression = struct.unpack_from("<I", data, 30)[0]
    if compression != 0:
        raise QMError("不支援壓縮的 BMP 圖片", line)
    top_down = height < 0
    height = abs(height)
    palette = []
    if bpp == 8:
        colors_used = struct.unpack_from("<I", data, 46)[0] or 256
        pal_off = 14 + header_size
        for i in range(colors_used):
            b, g, r = data[pal_off + i * 4:pal_off + i * 4 + 3]
            palette.append((r, g, b))
    elif bpp not in (24, 32):
        raise QMError("不支援 %dbpp 的 BMP 圖片（僅 8/24/32）" % bpp, line)
    row_bytes = ((width * bpp + 31) // 32) * 4
    pixels = [(0, 0, 0)] * (width * height)
    for row in range(height):
        src_row = row if top_down else height - 1 - row
        base = data_off + src_row * row_bytes
        for col in range(width):
            if bpp == 24:
                off = base + col * 3
                b, g, r = data[off], data[off + 1], data[off + 2]
            elif bpp == 32:
                off = base + col * 4
                b, g, r = data[off], data[off + 1], data[off + 2]
            else:
                idx = data[base + col]
                r, g, b = palette[idx] if idx < len(palette) else (0, 0, 0)
            pixels[row * width + col] = (r, g, b)
    return width, height, pixels


class _ClassInstance(QMObject):
    """腳本 Class 的實例（Set x = New 類別名）。

    clsdef 為 ("class", 行, 名稱, 欄位, 方法, 屬性, 預設成員) 節點。
    Private 成員僅能由本實例自己的方法存取（Me.X 或直接寫成員名）；
    外部存取 Private 成員明確報錯，不假裝不存在。
    """

    def __init__(self, engine, clsdef):
        self.engine = engine
        self.clsdef = clsdef
        self.class_name = clsdef[2]
        self.fields = {}             # 小寫名 -> 值
        self._field_public = {}
        for fname, is_public, _dims, _init in clsdef[3]:
            self.fields[fname.lower()] = EMPTY
            self._field_public[fname.lower()] = is_public
        self._terminated = False

    # -- 內部判斷
    def _inside_self(self):
        """目前執行中的方法是否屬於本實例（Me 存取 Private 合法）。"""
        try:
            return self.engine._frame().this is self
        except Exception:
            return False

    def _check_public(self, key, name, is_public, line):
        if not is_public and not self._inside_self():
            raise QMError("成員 %s 是 %s 的 Private 成員，不可由外部存取"
                          % (name, self.class_name), line)

    def _prop(self, key):
        return self.clsdef[5].get(key)

    def get_member(self, name, line=0):
        key = name.lower()
        if key in self.fields:
            self._check_public(key, name, self._field_public[key], line)
            return self.fields[key]
        prop = self._prop(key)
        if prop is not None and "get" in prop:
            params, body, is_public = prop["get"]
            self._check_public(key, name, is_public, line)
            return self.engine._call_method(
                self, ("function", name, params, body), [], line)
        if key in self.clsdef[4]:
            # 方法需以呼叫方式使用；丟 QMError 讓 _get_member 退回無括號呼叫
            raise QMError("方法 %s 需要呼叫方式" % name, line)
        raise QMError("%s 沒有屬性：%s" % (self.class_name, name), line)

    def set_member(self, name, value, line=0):
        key = name.lower()
        if key in self.fields:
            self._check_public(key, name, self._field_public[key], line)
            self.fields[key] = value
            return
        prop = self._prop(key)
        if prop is not None and ("let" in prop or "set" in prop):
            # 物件值優先 Property Set，其餘 Property Let（VBScript 慣例）
            access = "set" if isinstance(value, QMObject) and \
                "set" in prop else "let"
            if access not in prop:
                access = "set" if "set" in prop else "let"
            params, body, is_public = prop[access]
            self._check_public(key, name, is_public, line)
            self.engine._call_method(
                self, ("sub", name, params, body),
                [Ref.of_value(value)], line)
            return
        raise QMError("%s 的屬性不可寫入：%s" % (self.class_name, name), line)

    def call_member(self, name, refs, line=0):
        key = name.lower()
        method = self.clsdef[4].get(key)
        if method is not None:
            kind, mname, params, body, is_public = method
            self._check_public(key, name, is_public, line)
            return self.engine._call_method(
                self, (kind, mname, params, body), refs, line)
        prop = self._prop(key)
        if prop is not None and "get" in prop:
            params, body, is_public = prop["get"]
            self._check_public(key, name, is_public, line)
            value = self.engine._call_method(
                self, ("function", name, params, body),
                refs[:len(params)], line)
            if len(refs) > len(params):
                # obj.Prop("k")：Prop 無參數時索引作用在回傳物件/陣列上
                rest = refs[len(params):]
                if isinstance(value, QMObject):
                    return value.default_call(rest, line)
                if isinstance(value, list) and len(rest) == 1:
                    idx = int(to_number(rest[0].value, line))
                    if idx < 0 or idx >= len(value):
                        raise QMError("陣列索引超出範圍：%d（大小 %d）"
                                      % (idx, len(value)), line)
                    return value[idx]
                raise QMError("屬性 %s 的回傳值不可索引" % name, line)
            return value
        if key in self.fields:
            self._check_public(key, name, self._field_public[key], line)
            value = self.fields[key]
            args = [r.value if r is not None else EMPTY for r in refs]
            if isinstance(value, list):
                return array_get(value, args, line)
            if isinstance(value, QMObject):
                return value.default_call(refs, line)
            raise QMError("成員 %s 不是方法" % name, line)
        raise QMError("%s 沒有方法：%s" % (self.class_name, name), line)

    def default_call(self, refs, line=0):
        default = self.clsdef[6]
        if default is not None:
            return self.call_member(default, refs, line)
        raise QMError("%s 沒有預設成員，不可直接呼叫" % self.class_name, line)

    def qm_default_string(self):
        """字串連接時用預設屬性值（無預設屬性則明確報錯）。"""
        default = self.clsdef[6]
        if default is not None:
            prop = self._prop(default)
            if prop is not None and "get" in prop and not prop["get"][0]:
                return to_string(self.get_member(default))
        raise QMError("型別不符：%s 物件不可轉成字串" % self.class_name)


class _PluginModule(QMObject):
    """Plugin.X 或省略 Plugin. 的 X：方法呼叫轉交 qm_plugins。"""

    def __init__(self, engine, name):
        self.engine = engine
        self.name = name

    def call_member(self, method, refs, line=0):
        return self.engine._call_plugin(self.name, method, refs, line)

    def get_member(self, name, line=0):
        raise QMError("插件 %s 的成員 %s 需要呼叫方式 Plugin.%s.%s(...)" %
                      (self.name, name, self.name, name), line)


class _PluginNamespace(QMObject):
    def __init__(self, engine):
        self.engine = engine

    def get_member(self, name, line=0):
        return _PluginModule(self.engine, name)

    def call_member(self, name, refs, line=0):
        raise QMError("插件呼叫格式：Plugin.插件名.方法名(...)", line)


# ================================================================ 界面物件
# 清單37（新版 2014 簡體 whatsnew/command.xml 靜態證據，簡轉繁揭露）：
# 多界面 Show/ShowModal/Hide/Close、ShowPosition、SaveSetting/
# LoadSetting（2014.00）；窗體/控件 .Hwnd（2014.01）；窗體
# .TitleHwnd/.ClientHwnd/.Picture、標籤 .Alignment 更多對齊、
# 輸入框 .ScrollBars、下拉框 .Height、容器 .Picture（2014.02）。
# whatsnew 只載名稱，未載簽名/值域/儲存格式：以下簽名、枚舉值、
# ini 格式皆推定明標，不宣稱與原版逐項相同。
def _form_bool(value, default=True):
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return value != 0
    return str(value).strip().lower() not in (
        "", "0", "false", "否", "no", "off")


def _form_int(value, default=0, line=0):
    try:
        return int(to_number(value, line))
    except Exception:
        try:
            return int(float(str(value).strip()))
        except (TypeError, ValueError):
            return default


def _hwnd_of(widget):
    """Win32 HWND：僅 Windows 且 UI 已建立才回 winfo_id（tk 在
    Windows 的視窗 id 推定即 HWND）；非 Windows/無視窗回 0 明標。"""
    if widget is None or sys.platform != "win32":
        return 0
    try:
        return int(widget.winfo_id())
    except Exception:
        return 0


class QMControlObject(QMObject):
    """界面控件物件：Form1.控件名.屬性（原版範例 Form1.補血熱鍵.
    ListIndex / Form1.遊戲路徑.Text 證據）。data 為設計器控件 dict
    的運行期副本，屬性賦值即改 data 並通知 UI 回呼（若有）。"""

    qm_type_name = "Control"

    def __init__(self, engine, form, data):
        self.engine = engine
        self.form = form
        self.data = data if isinstance(data, dict) else {}
        self.data.setdefault("props", {})
        if not isinstance(self.data["props"], dict):
            self.data["props"] = {}
        self.widget = None        # UI 管理器建立後回填（hwnd 用）

    @property
    def name(self):
        return str(self.data.get("name") or "")

    @property
    def ctype(self):
        return str(self.data.get("type") or "")

    def _props(self):
        return self.data["props"]

    def _notify(self, prop):
        ui = getattr(self.engine, "form_ui", None)
        if ui is not None:
            try:
                ui(self.form, "set_prop", self, prop)
            except Exception:
                pass

    def _value(self):
        # 運行值語意照設計器 _SetupForm 回傳值推定：輸入/瀏覽/熱鍵
        # 為 value/text、多選/單選為勾選、下拉/列表為選取文字、
        # 滑塊/進度為位置、選項卡為頁名、其餘 value。
        if "value" in self.data and self.data.get("value") not in (None, ""):
            return self.data["value"]
        if self.ctype in ("check", "radio"):
            return _form_bool(self._props().get("checked"), False)
        if self.ctype in ("combo", "list"):
            idx = self._list_index()
            options = self.data.get("options") or []
            return options[idx] if 0 <= idx < len(options) else ""
        if self.ctype in ("slider", "progress"):
            return _form_int(self._props().get("pos"), 0)
        if self.ctype == "tab":
            return self._props().get("page_name") or ""
        if self.ctype == "input":
            return self.data.get("text", "")
        return self.data.get("value", "")

    def _set_value(self, value):
        self.data["value"] = value
        if self.ctype == "input":
            self.data["text"] = to_string(value)
        elif self.ctype in ("check", "radio"):
            self._props()["checked"] = "是" if _form_bool(value, False) \
                else "否"
        elif self.ctype in ("combo", "list", "tab"):
            options = [str(o) for o in (self.data.get("options") or [])]
            text = to_string(value)
            if text in options:
                idx = options.index(text)
                self._props()["initial" if self.ctype != "tab"
                              else "page_index"] = str(idx)
                if self.ctype == "tab":
                    self._props()["page_name"] = text
        elif self.ctype in ("slider", "progress"):
            self._props()["pos"] = str(_form_int(value, 0))

    def _list_index(self):
        props = self._props()
        raw = props.get("page_index" if self.ctype == "tab"
                        else "initial", -1)
        idx = _form_int(raw, -1)
        value = self.data.get("value")
        options = [str(o) for o in (self.data.get("options") or [])]
        if value not in (None, "") and str(value) in options:
            idx = options.index(str(value))
        return idx

    def get_member(self, name, line=0):
        key = name.lower()
        props = self._props()
        if key == "name":
            return self.name
        if key in ("text", "caption"):
            # 輸入框 Text 為內容（範例 Form1.等待.Text 參與數值比較）；
            # 下拉/列表/選項卡 Text 推定為選取項文字
            if self.ctype in ("input", "combo", "list", "tab"):
                return to_string(self._value())
            return str(self.data.get("text") or "")
        if key == "value":
            return self._value()
        if key == "listindex":
            return self._list_index()
        if key == "list":
            return "|".join(str(o) for o in (self.data.get("options")
                                              or []))
        if key in ("checked", "select", "selected"):
            return _form_bool(props.get("checked"), False)
        if key == "enabled":
            return _form_bool(self.data.get("enabled", "是"))
        if key == "visible":
            return _form_bool(self.data.get("visible", "是"))
        if key in ("left", "x"):
            return _form_int(self.data.get("x"), 0)
        if key in ("top", "y"):
            return _form_int(self.data.get("y"), 0)
        if key == "width":
            return _form_int(self.data.get("w"), 0)
        if key == "height":
            # 2014.02 下拉框 .Height 開放設置；其餘控件高度本為
            # 設計欄位，一併可讀寫（推定明標）
            return _form_int(self.data.get("h"), 0)
        if key == "hwnd":
            return _hwnd_of(self.widget)
        if key in ("titlehwnd", "clienthwnd"):
            # whatsnew 明載為窗體屬性；控件讀取回 0（推定明標）
            return 0
        if key == "picture":
            # 證據範圍：容器 .Picture（2014.02）；圖像控件路徑
            # 本為 value，一併回傳（推定明標）
            if self.ctype in ("container", "picture"):
                return str(props.get("picture")
                           or self.data.get("value") or "")
            raise QMError("控件 %s 沒有屬性：Picture（僅容器/圖像）"
                          % self.name, line)
        if key == "alignment":
            # 證據：標籤 .Alignment 更多對齊（2014.02）、輸入框
            # 文本對齊 STRING 62360（0左/1中/2右）；標籤擴充值
            # 3-8 九宮格推定明標
            if self.ctype in ("label", "input"):
                raw = str(props.get("align", "0"))
                return _form_int(raw[:1] if raw[:1].isdigit() else raw, 0)
            raise QMError("控件 %s 沒有屬性：Alignment（僅標籤/輸入框）"
                          % self.name, line)
        if key == "scrollbars":
            # 證據：輸入框 .ScrollBars（2014.02）；值域照 VB 推定
            # 0無/1水平/2垂直/3兩者，明標
            if self.ctype == "input":
                raw = str(props.get("scrollbars", "0"))
                return _form_int(raw[:1] if raw[:1].isdigit() else raw, 0)
            raise QMError("控件 %s 沒有屬性：ScrollBars（僅輸入框）"
                          % self.name, line)
        return super().get_member(name, line)

    def set_member(self, name, value, line=0):
        key = name.lower()
        props = self._props()
        if key in ("hwnd", "titlehwnd", "clienthwnd", "name"):
            raise QMError("控件屬性唯讀：%s" % name, line)
        if key in ("text", "caption"):
            if self.ctype == "input":
                self._set_value(to_string(value))
            else:
                self.data["text"] = to_string(value)
        elif key == "value":
            self._set_value(value)
        elif key == "listindex":
            idx = _form_int(value, -1, line)
            options = self.data.get("options") or []
            if idx < -1 or idx >= len(options):
                raise QMError("ListIndex 超出範圍：%d" % idx, line)
            props["page_index" if self.ctype == "tab"
                  else "initial"] = str(idx)
            self.data["value"] = options[idx] if idx >= 0 else ""
            if self.ctype == "tab" and idx >= 0:
                props["page_name"] = str(options[idx])
        elif key == "list":
            self.data["options"] = [o for o in
                                     to_string(value).split("|") if o]
        elif key in ("checked", "select", "selected"):
            props["checked"] = "是" if _form_bool(value, False) else "否"
            self.data["value"] = _form_bool(value, False)
        elif key == "enabled":
            self.data["enabled"] = "是" if _form_bool(value) else "否"
        elif key == "visible":
            self.data["visible"] = "是" if _form_bool(value) else "否"
        elif key in ("left", "x"):
            self.data["x"] = _form_int(value, 0, line)
        elif key in ("top", "y"):
            self.data["y"] = _form_int(value, 0, line)
        elif key == "width":
            self.data["w"] = max(1, _form_int(value, 1, line))
        elif key == "height":
            self.data["h"] = max(1, _form_int(value, 1, line))
        elif key == "picture":
            if self.ctype not in ("container", "picture"):
                raise QMError("控件 %s 沒有屬性：Picture（僅容器/圖像）"
                              % self.name, line)
            props["picture"] = to_string(value)
            if self.ctype == "picture":
                self.data["value"] = to_string(value)
        elif key == "alignment":
            if self.ctype not in ("label", "input"):
                raise QMError("控件 %s 沒有屬性：Alignment"
                              "（僅標籤/輸入框）" % self.name, line)
            align = _form_int(value, 0, line)
            if not 0 <= align <= 8:
                raise QMError("Alignment 超出範圍（推定 0-8）：%d"
                              % align, line)
            props["align"] = str(align)
            props["_alignment"] = align
        elif key == "scrollbars":
            if self.ctype != "input":
                raise QMError("控件 %s 沒有屬性：ScrollBars（僅輸入框）"
                              % self.name, line)
            bars = _form_int(value, 0, line)
            if not 0 <= bars <= 3:
                raise QMError("ScrollBars 超出範圍（推定 0-3）：%d"
                              % bars, line)
            props["scrollbars"] = str(bars)
        else:
            return super().set_member(name, value, line)
        self._notify(key)
        # 同步同名全域變數（prepare_run_code 以控件名賦值注入，
        # 腳本混用 控件名 與 Form.控件.Text 時保持一致，推定）
        if self.name:
            self.engine.globals[self.name.lower()] = self._value()

    def qm_default_string(self):
        return to_string(self._value())


class QMFormObject(QMObject):
    """多界面窗體物件（清單37）：Show/ShowModal/Hide/Close、
    ShowPosition、SaveSetting/LoadSetting、.Hwnd/.TitleHwnd/
    .ClientHwnd/.Picture/.Height 等。UI 顯示經 engine.form_ui
    回呼（設計器管理器）；無回呼時僅切換狀態（降級明標，
    ShowModal 立即回傳 True 推定）。"""

    qm_type_name = "Form"

    def __init__(self, engine, data):
        self.engine = engine
        self.data = data if isinstance(data, dict) else {}
        self.controls = {}
        for ctrl in self.data.get("controls") or []:
            if isinstance(ctrl, dict) and ctrl.get("name"):
                obj = QMControlObject(engine, self, ctrl)
                self.controls[str(ctrl["name"]).lower()] = obj
        self.visible = False
        self.closed = False
        self.widget = None
        self.result = None

    @property
    def name(self):
        return str(self.data.get("form_name") or "Form1")

    def _ui(self, action):
        ui = getattr(self.engine, "form_ui", None)
        if ui is None:
            return None
        return ui(self, action, None, None)

    def _settings_path(self, arg=None):
        if arg:
            path = to_string(arg)
            if not os.path.isabs(path):
                path = os.path.join(self.engine.base_dir or os.getcwd(),
                                    path)
            return path
        if getattr(self.engine, "form_settings_path", None):
            return self.engine.form_settings_path
        # 推定：腳本目錄下以 MacroID（無則腳本名）命名的本機 ini
        stem = self.engine.macro_id or os.path.splitext(
            os.path.basename(self.engine.filename or "script"))[0]
        stem = re.sub(r"[^0-9A-Za-z_.-]+", "_", stem) or "script"
        return os.path.join(self.engine.base_dir or os.getcwd(),
                            stem + "_form.ini")

    def save_setting(self, arg=None, line=0):
        """SaveSetting：控件值寫本機 ini（格式推定明標）。"""
        path = self._settings_path(arg)
        parser = configparser.ConfigParser(interpolation=None)
        if os.path.isfile(path):
            try:
                parser.read(path, encoding="utf-8")
            except Exception:
                pass
        section = self.name
        if not parser.has_section(section):
            parser.add_section(section)
        for ctrl in self.controls.values():
            parser.set(section, ctrl.name + ".Text",
                       str(ctrl.data.get("text") or ""))
            parser.set(section, ctrl.name + ".Value",
                       to_string(ctrl._value()))
            parser.set(section, ctrl.name + ".ListIndex",
                       str(ctrl._list_index()))
            parser.set(section, ctrl.name + ".Checked",
                       "1" if _form_bool(
                           ctrl._props().get("checked"), False) else "0")
        parser.set(section, "_ShowPosition",
                   to_string(self.data.get("show_position", 0)))
        try:
            os.makedirs(os.path.dirname(os.path.abspath(path)),
                        exist_ok=True)
            with open(path, "w", encoding="utf-8") as fh:
                parser.write(fh)
        except OSError as exc:
            raise QMError("SaveSetting 寫入失敗：%s" % exc, line)
        return True

    def load_setting(self, arg=None, line=0):
        """LoadSetting：讀本機 ini 還原控件值；無檔回 False 推定。"""
        path = self._settings_path(arg)
        if not os.path.isfile(path):
            return False
        parser = configparser.ConfigParser(interpolation=None)
        try:
            parser.read(path, encoding="utf-8")
        except Exception as exc:
            raise QMError("LoadSetting 讀取失敗：%s" % exc, line)
        if not parser.has_section(self.name):
            return False
        section = parser[self.name]
        # configparser 鍵不分大小寫，逐控件比對小寫鍵
        lowered = {k.lower(): v for k, v in section.items()}
        for ctrl in self.controls.values():
            prefix = ctrl.name.lower() + "."
            if prefix + "text" in lowered and ctrl.ctype != "input":
                ctrl.data["text"] = lowered[prefix + "text"]
            if prefix + "checked" in lowered:
                ctrl._props()["checked"] = (
                    "是" if lowered[prefix + "checked"] == "1" else "否")
            if prefix + "listindex" in lowered and \
                    ctrl.ctype in ("combo", "list", "tab"):
                idx = _form_int(lowered[prefix + "listindex"], -1)
                options = ctrl.data.get("options") or []
                if 0 <= idx < len(options):
                    ctrl.set_member("ListIndex", idx, line)
                    continue
            if prefix + "value" in lowered:
                ctrl._set_value(lowered[prefix + "value"])
                if ctrl.name:
                    self.engine.globals[ctrl.name.lower()] = \
                        ctrl._value()
            ctrl._notify("value")
        if "_showposition" in lowered:
            self.data["show_position"] = lowered["_showposition"]
        return True

    def get_member(self, name, line=0):
        key = name.lower()
        if key in self.controls:
            return self.controls[key]
        if key == "name":
            return self.name
        if key in ("text", "caption", "title"):
            return str(self.data.get("title") or "")
        if key == "width":
            return _form_int(self.data.get("width"), 0)
        if key == "height":
            return _form_int(self.data.get("height"), 0)
        if key in ("left", "x"):
            return _form_int(self.data.get("_form_x"), 0)
        if key in ("top", "y"):
            return _form_int(self.data.get("_form_y"), 0)
        if key == "visible":
            return self.visible
        if key == "enabled":
            return _form_bool(self.data.get("enabled", "是"))
        if key == "hwnd":
            return _hwnd_of(self.widget)
        if key in ("titlehwnd", "clienthwnd"):
            # whatsnew：窗體標題欄/客戶區句柄；tk 無分離子視窗，
            # Windows 推定同窗體 HWND，非 Windows 回 0 明標
            return _hwnd_of(self.widget)
        if key == "picture":
            return str(self.data.get("picture") or "")
        if key == "showposition":
            # 2014.00 顯示位置屬性；值域推定 0置中/1左上/2右上/
            # 3左下/4右下，或 "x,y" 字串，明標
            return self.data.get("show_position", 0)
        if key == "appearance":
            return _form_int(self.data.get("appearance"), 0)
        if key in ("colorscheme", "color_scheme"):
            return str(self.data.get("color_scheme") or "")
        return super().get_member(name, line)

    def set_member(self, name, value, line=0):
        key = name.lower()
        if key in self.controls:
            raise QMError("控件物件不可重新賦值：%s" % name, line)
        if key in ("hwnd", "titlehwnd", "clienthwnd", "name"):
            raise QMError("窗體屬性唯讀：%s" % name, line)
        if key in ("text", "caption", "title"):
            self.data["title"] = to_string(value)
        elif key == "width":
            self.data["width"] = max(1, _form_int(value, 1, line))
        elif key == "height":
            self.data["height"] = max(1, _form_int(value, 1, line))
        elif key in ("left", "x"):
            self.data["_form_x"] = _form_int(value, 0, line)
        elif key in ("top", "y"):
            self.data["_form_y"] = _form_int(value, 0, line)
        elif key == "visible":
            if _form_bool(value, False):
                self.call_member("Show", [], line)
            else:
                self.call_member("Hide", [], line)
            return
        elif key == "enabled":
            self.data["enabled"] = "是" if _form_bool(value) else "否"
        elif key == "picture":
            self.data["picture"] = to_string(value)
        elif key == "showposition":
            self.data["show_position"] = value
        elif key == "appearance":
            self.data["appearance"] = _form_int(value, 0, line)
        elif key in ("colorscheme", "color_scheme"):
            self.data["color_scheme"] = to_string(value)
        else:
            return super().set_member(name, value, line)
        ui = getattr(self.engine, "form_ui", None)
        if ui is not None:
            try:
                ui(self, "set_prop", None, key)
            except Exception:
                pass

    def call_member(self, name, refs, line=0):
        key = name.lower()
        arg = _arg(refs, 0) if refs else None
        if key == "show":
            self.visible, self.closed = True, False
            self._ui("show")
            return True
        if key == "showmodal":
            self.visible, self.closed = True, False
            result = self._ui("show_modal")
            self.visible = False
            # 推定：確定回 True、取消/關閉回 False；無 UI 回 True
            self.result = True if result is None else bool(result)
            return self.result
        if key == "hide":
            self.visible = False
            self._ui("hide")
            return True
        if key == "close":
            self.visible, self.closed = False, True
            self._ui("close")
            return True
        if key == "savesetting":
            return self.save_setting(
                None if arg is EMPTY else arg, line)
        if key == "loadsetting":
            return self.load_setting(
                None if arg is EMPTY else arg, line)
        return super().call_member(name, refs, line)

    def qm_default_string(self):
        return self.name


PLUGIN_NAMES = {
    "color", "colorex", "file", "sys", "window", "bkgnd", "bkgndcolor",
    "msg", "media", "encrypt", "console", "pic", "net", "getsysinfo",
    "memory", "office", "web",
}


# ================================================================ 執行期
class _Goto(Exception):
    def __init__(self, label, line=0):
        self.label = label.lower()
        self.line = line


class _Gosub(Exception):
    """Gosub 標籤/Sub 名（原版範例：Gosub 畫圓、Gosub 判斷按鍵）。"""
    def __init__(self, label, line=0):
        self.label = label.lower()
        self.line = line


class _Return(Exception):
    """Return：回到 Gosub 下一行。"""
    def __init__(self, line=0):
        self.line = line


class _ExitProc(Exception):
    pass


class _ExitLoop(Exception):
    def __init__(self, what, line=0):
        self.what = what
        self.line = line


class _EndScript(Exception):
    pass


class _ExitThread(Exception):
    pass


class _RestartScript(Exception):
    pass


class _Frame:
    __slots__ = ("locals", "func_name", "return_ref", "with_stack",
                 "on_error", "on_error_label", "is_proc", "this",
                 "gosub_stack", "consts")

    def __init__(self, is_proc=False, func_name=None, this=None):
        self.locals = {}
        self.func_name = func_name.lower() if func_name else None
        self.return_ref = Ref.of_value(EMPTY)
        self.with_stack = []
        self.on_error = "off"        # off / resume / goto
        self.on_error_label = None
        self.is_proc = is_proc
        self.this = this             # Class 方法內的 Me（_ClassInstance）
        self.gosub_stack = []        # [(id(stmts), 返回 idx)]
        self.consts = set()          # 本程序 Const 名稱（小寫）


class _ThreadCtx:
    def __init__(self, tid, name=""):
        self.tid = tid
        self.name = name
        self.frames = []
        self.stop_event = threading.Event()
        self.pause_event = threading.Event()
        self.pause_event.set()       # set = 執行中，clear = 暫停
        self.thread = None


class QMEngine:
    """Q 語言直譯引擎。run() 為阻塞執行，UI 應放在執行緒中呼叫。"""

    def __init__(self, backend, trace=None, msgbox=None, inputbox=None,
                 log=None, error_screenshot_dir=None):
        self.backend = backend
        # Step5：腳本出錯時自動截圖存到此目錄（None=不截圖）。
        # 截圖路徑記在 last_error_screenshot，供主視窗日誌引用。
        self.error_screenshot_dir = error_screenshot_dir
        self.last_error_screenshot = None
        self.trace = trace or (lambda text: print(text))
        self._msgbox_cb = msgbox
        self._inputbox_cb = inputbox
        self.log = log
        self.on_line = None          # 可選 callback(line)，調試高亮用
        self.show_tip = None         # 可選 callback(text)，Msg 插件用
        # ---- 斷點調試（Step3）----
        # breakpoints：行號集合，UI 直接增刪；只對主線程語句生效。
        # on_break(line, snapshot)：命中斷點/單步時在引擎執行緒呼叫，
        #   snapshot 為 variables_snapshot() 的 dict；回呼內可阻塞等待
        #   UI 決定，UI 執行緒呼叫 resume()/step_once()/stop() 後回呼應返回；
        #   回呼返回後引擎仍會等待，直到 resume/step/stop 被呼叫為止
        #   （回呼內已呼叫則不重複等待）。on_break 為 None 時斷點不暫停。
        self.breakpoints = set()
        self.on_break = None
        self._step_armed = False     # 單步：下一條語句前再觸發 on_break
        self._step_over_depth = None  # 步過：frame 深度 <= 此值才再停
        self._at_break = False       # 目前是否停在斷點等待決定
        self.break_line = 0          # 目前停住的行號（未停時 0）
        self._debug_action = None    # UI 決定："resume" / "step"
        self._debug_event = threading.Event()
        self._debug_event.set()      # set = 不在等待
        self._suppress_loop_line = 0  # 避免 For 入口與迴圈頭同行重複觸發
        self._main_ctx = None        # 主線程 ctx（變數快照用）
        self.is_running = False
        self.current_line = 0
        self.filename = ""
        self.base_dir = ""
        self.attachments = {}
        self._stop_event = threading.Event()
        self._pause_event = threading.Event()
        self._pause_event.set()
        self._local = threading.local()
        self._lock = threading.RLock()
        self._mouse_locked = False
        # Step14E：EndScript/主線程 ExitScript 設 True，供 runner
        # 判斷「腳本要求結束」而非依 Repeat 設定再跑一輪
        # （QQ消息發送器.Q Repeat Type=1 且 L27 EndScript）。
        self.exit_requested = False
        self._log_fh = None
        # 清單37：多界面/GetMacroID。macro_id 由呼叫端設定、或
        # prepare_run_code 指令列、或 .Q 檔 [General] MacroID
        # （run() 讀取）；form_ui 為設計器 UI 管理器回呼
        # ui(form, action, control, prop)，None 時僅狀態切換。
        self.macro_id = ""
        self._forms = {}             # 界面名小寫 -> QMFormObject
        self.form_ui = None
        self.form_settings_path = None
        self._reset_state()

    def register_forms(self, forms, values=None):
        """註冊多界面物件（設計器 forms 清單）；values 為設置
        表單回傳值，套用到同名控件運行值。回傳 {名小寫: 物件}。"""
        self._forms = {}
        values = values if isinstance(values, dict) else {}
        for data in forms or []:
            if not isinstance(data, dict):
                continue
            form = QMFormObject(self, data)
            self._forms[form.name.lower()] = form
            for ctrl in form.controls.values():
                if ctrl.name in values:
                    ctrl._set_value(values[ctrl.name])
        return self._forms

    def _apply_form_directive(self, code):
        """prepare_run_code 在腳本首行埋 //QM9PythonForms:<base64
        JSON>（本復刻自有傳遞格式，明標）：多界面設計＋表單值＋
        MacroID。主視窗/編輯器/runner 皆經 prepare_run_code，
        故引擎在此統一註冊 Form 物件，不需改各呼叫端。"""
        match = re.search(r"(?m)^//QM9PythonForms:([A-Za-z0-9+/=]+)\s*$",
                          code or "")
        if not match:
            return False
        try:
            payload = json.loads(base64.b64decode(
                match.group(1)).decode("utf-8"))
        except Exception:
            return False
        if not isinstance(payload, dict):
            return False
        if payload.get("macro_id"):
            self.macro_id = str(payload["macro_id"])
        forms = payload.get("forms")
        if isinstance(forms, list) and forms:
            self.register_forms(forms, payload.get("values"))
            return True
        return False

    def _macro_id_from_file(self):
        """GetMacroID 推定語意：回目前腳本 [General] MacroID
        字串（command.ini 格式 {腳本MacroID}=GetMacroID()，
        簡轉繁）；未設定/讀不到回空字串明標。"""
        if self.macro_id:
            return self.macro_id
        path = self.filename or ""
        if path.lower().endswith(".q") and os.path.isfile(path):
            try:
                from qm_script import load_q
                self.macro_id = str(load_q(path).macro_id or "")
            except Exception:
                pass
        return self.macro_id

    # ------------------------------------------------------------ 狀態
    def _reset_state(self):
        self.globals = {}
        self._global_consts = set()
        self.procs = {}              # 名稱小寫 -> (kind, params, body, line)
        self.classes = {}            # Class 名稱小寫 -> class 節點
        self._instances = []         # 存活的 Class 實例（結束時 Terminate）
        self.declared = {}           # Declare API
        self.imported = set()
        self.registered_plugins = set()
        self.err = _ErrObject(self)
        self._threads = {}           # tid -> _ThreadCtx
        self._next_tid = 1
        if getattr(self, "_log_fh", None) is not None:
            self._close_log()    # RestartScript 前關閉舊日誌控制代碼
        self._log_file = None
        self._sim_mode = 0
        self._saved_mouse = None
        self._rnd_state = random.Random()
        self._in_exit_handler = False
        self._option_explicit = False
        self._compare_text = False   # Option Compare Text（Step16C）
        self._statics = {}           # Static 區域變數 (proc,var)->Ref
        self._uservar_values = {}
        if not hasattr(self, "_env_keys"):
            self._env_keys = set()

    @property
    def is_paused(self):
        return not self._pause_event.is_set()

    @property
    def is_broken(self):
        """目前是否停在斷點/單步等待 UI 決定（resume/step_once/stop）。"""
        return self._at_break

    def stop(self):
        self._stop_event.set()
        self._pause_event.set()
        self._debug_event.set()      # 釋放斷點等待，引擎隨即結束
        for ctx in list(self._threads.values()):
            ctx.stop_event.set()
            ctx.pause_event.set()

    def pause(self):
        self._pause_event.clear()

    def resume(self):
        """繼續執行：解除暫停；若停在斷點，繼續到下一個斷點。"""
        self._pause_event.set()
        if self._at_break:
            self._debug_action = "resume"
            self._step_armed = False
            self._step_over_depth = None
            self._debug_event.set()

    def step_over(self):
        """步過（Step14K D26，qmacro.ini StepOverHotkey=Shift+ScrollLock）：
        執行目前語句，子程序內部不停，回到同層（或更外層）下一條
        語句前停住。未停在斷點時武裝：以主線程目前 frame 深度為準。"""
        self._pause_event.set()
        if self._at_break:
            self._debug_action = "step_over"
            self._debug_event.set()
        else:
            ctx = self._main_ctx
            self._step_over_depth = len(ctx.frames) if ctx else 1

    def step_once(self):
        """單步：執行下一條語句後再次觸發 on_break（步入子程序）。

        停在斷點時呼叫：放行目前語句，下一條語句前停住。
        未停在斷點時呼叫：武裝單步，下一條語句前停住（需已設 on_break）。
        """
        self._pause_event.set()
        if self._at_break:
            self._debug_action = "step"
            self._debug_event.set()
        else:
            self._step_armed = True

    def variables_snapshot(self):
        """變數快照 dict{名稱: 字串值}：全域＋目前程序區域變數（區域優先）。

        名稱為引擎內部小寫名；值安全轉字串（Empty/Null/陣列/物件有標記，
        長字串截斷），不會因值型別拋錯。UI 執行緒在斷點暫停時呼叫亦可
        （讀主線程目前 frame）。
        """
        result = {}
        for name, value in list(self.globals.items()):
            result[name] = self._snapshot_value(value)
        ctx = self._main_ctx
        if ctx is not None and ctx.frames:
            frame = ctx.frames[-1]
            if frame.is_proc:
                for name, value in list(frame.locals.items()):
                    if isinstance(value, _ByRefMarker):
                        try:
                            value = value.ref.value
                        except Exception:
                            value = EMPTY
                    result[name] = self._snapshot_value(value)
                if frame.func_name:
                    result[frame.func_name] = self._snapshot_value(
                        frame.return_ref.value)
        return result

    @staticmethod
    def _snapshot_value(value):
        try:
            if value is EMPTY:
                return "Empty"
            if value is NULL:
                return "Null"
            if value is None:
                return "Nothing"
            if isinstance(value, bool):
                return "True" if value else "False"
            if isinstance(value, (int, float)):
                return _fmt_number(value)
            if isinstance(value, str):
                return value if len(value) <= 200 else value[:200] + "…"
            if isinstance(value, list):
                items = [QMEngine._snapshot_value(v) for v in value[:10]]
                suffix = ", …" if len(value) > 10 else ""
                return "陣列[%d](%s%s)" % (len(value), ", ".join(items), suffix)
            if isinstance(value, _ClassInstance):
                return "<物件 %s>" % value.class_name
            if isinstance(value, QMObject):
                return "<物件 %s>" % type(value).__name__.lstrip("_")
            if isinstance(value, (datetime.datetime, datetime.date)):
                return str(value)
            return str(value)[:200]
        except Exception:
            return "<無法顯示>"

    def _ctx(self):
        ctx = getattr(self._local, "ctx", None)
        if ctx is None:
            ctx = _ThreadCtx(0, "主線程")
            self._local.ctx = ctx
        return ctx

    def _frame(self):
        ctx = self._ctx()
        if not ctx.frames:
            ctx.frames.append(_Frame())
        return ctx.frames[-1]

    def _checkpoint(self, line, breakable=False, loop_head=False):
        """語句檢查點：更新目前行、處理暫停/停止、斷點/單步。

        breakable=True 的檢查點（一般語句與迴圈頭）可觸發斷點；
        Delay 輪詢等不可觸發，避免同一行重複停住。斷點只作用於主線程。
        """
        ctx = self._ctx()
        if line:
            self.current_line = line
            if self.on_line is not None and ctx.tid == 0:
                try:
                    self.on_line(line)
                except Exception:
                    pass
        if self._in_exit_handler:
            return
        if breakable and line and ctx.tid == 0 and \
                self.on_break is not None and not self._stop_event.is_set():
            if loop_head and line == self._suppress_loop_line:
                # For/Do 入口剛停過，緊接的迴圈頭同行不重複停
                self._suppress_loop_line = 0
            else:
                if not loop_head:
                    self._suppress_loop_line = 0
                if self._step_armed or line in self.breakpoints or \
                        (self._step_over_depth is not None and
                         len(ctx.frames) <= self._step_over_depth):
                    self._step_armed = False
                    self._step_over_depth = None
                    if not loop_head:
                        self._suppress_loop_line = line
                    self._break_here(line)
        while not self._pause_event.is_set() or not ctx.pause_event.is_set():
            if self._stop_event.is_set() or ctx.stop_event.is_set():
                break
            time.sleep(0.02)
        if ctx.stop_event.is_set() and ctx.tid != 0:
            raise _ExitThread()
        if self._stop_event.is_set():
            raise _EndScript()

    def _break_here(self, line):
        """停在斷點：呼叫 on_break 並等待 UI 以 resume/step_once/stop 決定。"""
        self._at_break = True
        self.break_line = line
        self._debug_action = None
        self._debug_event.clear()
        try:
            self.on_break(line, self.variables_snapshot())
        except Exception:
            # 調試回呼錯誤不中斷腳本：視為繼續
            self._debug_action = "resume"
        # 回呼內 UI 已呼叫 resume/step/stop 時 _debug_event 已 set，不再等待
        while not self._debug_event.is_set():
            if self._stop_event.is_set():
                break
            self._debug_event.wait(0.05)
        action = self._debug_action
        self._at_break = False
        self.break_line = 0
        self._debug_action = None
        if action == "step" and not self._stop_event.is_set():
            self._step_armed = True
        if action == "step_over" and not self._stop_event.is_set():
            # 目前語句所在層深度：子程序內（更深）不停
            self._step_over_depth = max(1, len(self._ctx().frames))
        if self._stop_event.is_set():
            raise _EndScript()

    def _delay(self, ms, line=0):
        end = time.time() + max(0, ms) / 1000.0
        while True:
            self._checkpoint(line)
            remain = end - time.time()
            if remain <= 0:
                return
            time.sleep(min(remain, 0.02))

    # ------------------------------------------------------------ 對外輸出
    def _trace(self, text):
        text = to_string(text) if not isinstance(text, str) else text
        try:
            self.trace(text)
        except Exception:
            pass
        # Step14E：log 與 trace 為同一 callback 時只送一次
        # （runner 曾兩者都傳 bridge.trace，TracePrint 輸出兩遍）。
        if self.log is not None and self.log != self.trace:
            try:
                self.log(text)
            except Exception:
                pass
        if self._log_fh is not None:
            try:
                self._log_fh.write(text + "\n")
                self._log_fh.flush()
            except (OSError, ValueError):
                pass

    def _close_log(self):
        if self._log_fh is not None:
            try:
                self._log_fh.flush()
                self._log_fh.close()
            except (OSError, ValueError):
                pass
            self._log_fh = None
        self._log_file = None

    def _msgbox(self, text, title="按鍵精靈", buttons=0):
        if self._msgbox_cb is not None:
            result = self._msgbox_cb(to_string(text), to_string(title),
                                     int(buttons))
            return 1 if result is None else int(result)
        print("[%s] %s" % (title, to_string(text)))
        return 1

    def _inputbox(self, prompt, title="按鍵精靈", default=""):
        if self._inputbox_cb is not None:
            result = self._inputbox_cb(to_string(prompt), to_string(title),
                                       to_string(default))
            return "" if result is None else to_string(result)
        print("[輸入] %s" % to_string(prompt))
        return to_string(default)

    # ------------------------------------------------------------ 主入口
    def run(self, code, filename="", attachments=None, uservar_values=None,
            base_dir=""):
        if self.is_running:
            # 清單15優先：禁止重複運行（RunOnce）時再啟動原只拋
            # 例外、無日誌，使用者只見按 F10 沒反應；先送 trace
            # 診斷再報錯，供主視窗/小精靈狀態列顯示（推定文案）。
            try:
                self._trace("腳本已在執行中，禁止重複運行："
                            "本次啟動未執行（請先按中止熱鍵停止）")
            except Exception:
                pass
            raise QMError("腳本已在執行中，禁止重複運行："
                          "本次啟動未執行")
        self.is_running = True
        self.exit_requested = False
        self._stop_event.clear()
        self._pause_event.set()
        self._step_armed = False
        self._at_break = False
        self.break_line = 0
        self._debug_action = None
        self._debug_event.set()
        self._suppress_loop_line = 0
        self.filename = filename or ""
        self.attachments = dict(attachments or {})
        self.base_dir = base_dir or (
            os.path.dirname(os.path.abspath(filename)) if filename else
            os.getcwd())
        # 清單37：多界面註冊＋MacroID（指令列優先，次 .Q 檔）
        self._apply_form_directive(code)
        self._macro_id_from_file()
        try:
            self._env_keys = set()
            env_saved = {}
            while True:
                self._reset_state()
                self.globals.update(env_saved)  # DimEnv 跨 RestartScript 保留
                self._uservar_values = dict(uservar_values or {})
                try:
                    self._run_once(code)
                    break
                except _RestartScript:
                    env_saved = {k: self.globals[k] for k in self._env_keys
                                 if k in self.globals}
                    if self._stop_event.is_set():
                        break
                    continue
                except BaseException:
                    # Step5 錯誤自動截圖：存全螢幕 BMP 後照常往外拋
                    self._save_error_screenshot()
                    raise
        finally:
            # command.ini [UnlockMouse]：用了 LockMouse 而未 UnlockMouse，
            # 按鍵精靈會在腳本結束時自動解除鎖定（正常/中止/出錯皆然）
            if self._mouse_locked:
                self._mouse_locked = False
                try:
                    if self.backend is not None:
                        self.backend.unlock_mouse()
                except Exception:
                    pass
            self._close_log()
            self.is_running = False
            self.current_line = 0

    def _save_error_screenshot(self):
        """出錯時經 backend 擷取全螢幕存 BMP；任何失敗都不影響原錯誤。"""
        self.last_error_screenshot = None
        if not self.error_screenshot_dir:
            return None
        try:
            backend = self.backend
            try:
                vx, vy, vw, vh = backend.virtual_screen_size()
            except Exception:
                vw, vh = backend.screen_size()
                vx, vy = 0, 0
            w, h, data = backend.capture_region(vx, vy, vx + vw - 1,
                                                vy + vh - 1)
            if w <= 0 or h <= 0 or not data:
                return None
            os.makedirs(self.error_screenshot_dir, exist_ok=True)
            stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            base = os.path.splitext(os.path.basename(self.filename or
                                                    "script"))[0] or "script"
            path = os.path.join(self.error_screenshot_dir,
                                "錯誤截圖_%s_%s.bmp" % (base, stamp))
            n = 1
            while os.path.exists(path):
                n += 1
                path = os.path.join(
                    self.error_screenshot_dir,
                    "錯誤截圖_%s_%s_%d.bmp" % (base, stamp, n))
            with open(path, "wb") as f:
                f.write(_make_bmp_bytes(w, h, data))
            self.last_error_screenshot = path
            try:
                self.trace("【錯誤截圖】已保存：%s" % path)
            except Exception:
                pass
            return path
        except Exception:
            return None

    def _run_once(self, code):
        stmts = _Parser(code or "").parse_program()
        self._register_procs(stmts)
        # UserVar 預設值（UI 設置值覆蓋）
        for uv in parse_uservars(code or ""):
            value = uv["default"]
            for key, override in self._uservar_values.items():
                if key.lower() == uv["name"].lower():
                    value = override
                    if isinstance(uv["default"], (int, float)) and \
                            not isinstance(uv["default"], bool) and \
                            isinstance(value, str):
                        try:
                            value = to_number(value)
                        except QMError:
                            pass
                    break
            self.globals[uv["name"].lower()] = value
        ctx = _ThreadCtx(0, "主線程")
        self._local.ctx = ctx
        self._main_ctx = ctx
        ctx.frames.append(_Frame())
        restart = False
        pending = None
        try:
            if "onscriptload" in self.procs:
                self._call_proc("onscriptload", [], 0)
            self._exec_block(stmts)
        except _Goto as g:
            pending = QMError("Goto 找不到標記（不可跳入區塊內）：%s"
                              % g.label, g.line)
        except _Gosub as g:
            pending = QMError("Gosub 找不到副程式或標記：%s" % g.label, g.line)
        except _Return as r:
            pending = QMError("Return 沒有對應的 Gosub", r.line)
        except _ExitLoop as e:
            pending = QMError("Exit %s 不在對應的循環內" % e.what, e.line)
        except _RestartScript:
            restart = True
        except (_EndScript, _ExitThread):
            pass
        except BaseException as e:
            # Step14E：執行期錯誤也先跑 OnScriptExit 再往外拋
            # （OnScriptExit子程序.Q:11-14 還原滑鼠位置類收尾不應
            # 因錯誤被跳過）；原實作錯誤直接穿透、收尾子程序不執行。
            pending = e
        finally:
            # 主線程結束：通知並等待子線程收尾
            for tctx in list(self._threads.values()):
                tctx.stop_event.set()
                tctx.pause_event.set()
            for tctx in list(self._threads.values()):
                if tctx.thread is not None:
                    tctx.thread.join(timeout=2.0)
            self._threads.clear()
            # 腳本結束：仍存活的 Class 實例依建立逆序呼叫 Class_Terminate
            for instance in reversed(list(self._instances)):
                self._terminate_instance(instance)
        if restart:
            raise _RestartScript()
        if "onscriptexit" in self.procs and not self._in_exit_handler:
            self._in_exit_handler = True
            saved_stop = self._stop_event.is_set()
            self._stop_event.clear()
            try:
                self._call_proc("onscriptexit", [], 0)
            except Exception:
                pass
            finally:
                self._in_exit_handler = False
                if saved_stop:
                    self._stop_event.set()
        if pending is not None:
            raise pending

    def _register_procs(self, stmts):
        for stmt in stmts:
            if stmt[0] == "proc":
                _kind, line, proc_kind, name, params, body = stmt
                self.procs[name.lower()] = (proc_kind, params, body, line)
            elif stmt[0] == "class":
                self.classes[stmt[2].lower()] = stmt
            elif stmt[0] == "declare":
                self.declared[stmt[2].lower()] = stmt

    def _new_instance(self, class_name, line=0):
        """New 類別名：建立實例、套欄位初始值、呼叫 Class_Initialize。"""
        clsdef = self.classes.get(class_name.lower())
        if clsdef is None:
            raise QMError("未定義的類別：%s（New 只能用於腳本 Class）"
                          % class_name, line)
        instance = _ClassInstance(self, clsdef)
        for fname, _is_public, dims, init in clsdef[3]:
            key = fname.lower()
            if dims is not None:
                instance.fields[key] = self._make_array(dims, line)
            elif init is not None:
                instance.fields[key] = self._eval(init)
        self._instances.append(instance)
        init_method = clsdef[4].get("class_initialize")
        if init_method is not None:
            kind, mname, params, body, _pub = init_method
            self._call_method(instance, (kind, mname, params, body), [], line)
        return instance

    def _terminate_instance(self, instance, line=0):
        """呼叫 Class_Terminate（每實例至多一次；錯誤不往外拋）。"""
        if instance._terminated:
            return
        instance._terminated = True
        if instance in self._instances:
            self._instances.remove(instance)
        method = instance.clsdef[4].get("class_terminate")
        if method is not None:
            kind, mname, params, body, _pub = method
            try:
                self._call_method(instance, (kind, mname, params, body),
                                  [], line)
            except Exception:
                pass

    # ------------------------------------------------------------ 變數存取
    def _var_ref(self, name, line=0):
        key = name.lower()
        frame = self._frame()

        def _const_setter(store):
            def setter(v, store=store):
                raise QMError("常數 %s 不可重新賦值" % name, line)
            return setter

        if frame.is_proc and key in frame.locals:
            marker = frame.locals[key]
            if isinstance(marker, _ByRefMarker):
                return marker.ref
            setter = _const_setter(frame.locals) \
                if key in frame.consts else \
                (lambda v: frame.locals.__setitem__(key, v))
            return Ref(lambda: frame.locals.get(key, EMPTY), setter)
        if frame.is_proc and frame.func_name == key:
            return frame.return_ref
        if frame.this is not None:
            # Class 方法內直接寫成員名：欄位或 Property Let/Set
            instance = frame.this
            if key in instance.fields:
                return Ref(lambda: instance.fields.get(key, EMPTY),
                           lambda v: instance.fields.__setitem__(key, v))
            prop = instance._prop(key)
            if prop is not None and ("let" in prop or "set" in prop):
                return Ref(lambda: instance.get_member(name, line)
                           if "get" in prop else EMPTY,
                           lambda v: instance.set_member(name, v, line))
        if key in self._global_consts and not (
                frame.is_proc and key in frame.locals):
            return Ref(lambda: self.globals.get(key, EMPTY),
                       _const_setter(self.globals))
        if self._option_explicit and key not in self.globals:
            # Option Explicit：未 Dim/Global/UserVar 宣告的變數不可賦值
            raise QMError("變數未定義：%s（Option Explicit 須先 Dim）"
                          % name, line)
        return Ref(lambda: self.globals.get(key, EMPTY),
                   lambda v: self.globals.__setitem__(key, v))

    def _read_name(self, name, line=0):
        key = name.lower()
        frame = self._frame()
        if frame.is_proc and key in frame.locals:
            value = frame.locals[key]
            return value.ref.value if isinstance(value, _ByRefMarker) else value
        if frame.is_proc and frame.func_name == key:
            return frame.return_ref.value
        if frame.this is not None:
            # Class 方法內：Me、欄位、Property Get、無括號方法呼叫
            instance = frame.this
            if key == "me":
                return instance
            if key in instance.fields:
                return instance.fields[key]
            prop = instance._prop(key)
            if prop is not None and "get" in prop:
                return instance.get_member(name, line)
            if key in instance.clsdef[4]:
                return instance.call_member(name, [], line)
        if key == "me":
            raise QMError("Me 只能在 Class 方法內使用", line)
        if key in self.globals:
            return self.globals[key]
        if key in getattr(self, "_forms", {}):
            # 清單37 多界面：Form1.控件.屬性 / Form2.Show
            return self._forms[key]
        if key == "plugin":
            return _PluginNamespace(self)
        if key == "lib":
            return _LibNamespace(self)
        if key == "err":
            return self.err
        if key in PLUGIN_NAMES or key in self.registered_plugins:
            return _PluginModule(self, name)
        if key in CONSTANTS:
            return CONSTANTS[key]
        # 清單7：無括號呼叫使用者 Function（TracePrint F / x=F /
        # If F Then），原回 Empty。證據：command.xml VBS Function
        # 語句與範例無參數函數用法；VBScript 標準語意。變數同名
        # 時上方 locals/globals 已先命中，不受影響。
        if key in self.procs and self.procs[key][0] == "function":
            return self._call_proc(key, [], line)
        if key in _BARE_FUNCTIONS:
            return _BUILTINS[key](self, [], line)
        if self._option_explicit and key not in self.procs and \
                key not in self.declared and key not in self.classes:
            raise QMError("變數未定義：%s（Option Explicit 須先 Dim）"
                          % name, line)
        return EMPTY

    def _declare_var(self, name, kind, dims, init, line, is_const=False):
        frame = self._frame()
        if kind == "static" and frame.is_proc:
            # Step16C：Static 區域變數跨呼叫保留（VBScript/VB 語意；
            # syntax.xml 未列 Static，Q語言/VBS 邊界寬容支援，推定）。
            skey = (frame.func_name, name.lower())
            if skey not in self._statics:
                if dims is not None:
                    value = self._make_array(dims, line)
                elif init is not None:
                    value = self._eval(init)
                else:
                    value = EMPTY
                self._statics[skey] = Ref.of_value(value)
            frame.locals[name.lower()] = _ByRefMarker(self._statics[skey])
            return
        if kind in ("global", "dimenv", "public") or not frame.is_proc:
            store = self.globals
        elif kind == "private" and not frame.is_proc:
            store = self.globals
        else:
            store = frame.locals
        key = name.lower()
        if kind == "dimenv":
            self._env_keys.add(key)
            if key in self.globals and dims is None and init is None:
                return               # 重啟後 DimEnv 保留原值
        if dims is not None:
            value = self._make_array(dims, line)
        elif init is not None:
            if is_const:
                # Step15D：Const 運算式只能引用已定義常數/內建常數；
                # 原 Const A=B（B 未定義或後定義）靜默得 Empty
                def _check_const(node):
                    if isinstance(node, tuple):
                        if node and node[0] == "name":
                            nm = str(node[2]).lower()
                            if nm not in CONSTANTS and \
                                    nm not in self._global_consts and \
                                    nm not in frame.consts:
                                raise QMError(
                                    "Const 運算式引用未定義或非常數：%s"
                                    % node[2], line)
                            return
                        for part in node[1:]:
                            _check_const(part)
                    elif isinstance(node, list):
                        for part in node:
                            _check_const(part)
                _check_const(init)
            value = self._eval(init)
        else:
            if key in store and kind == "dim":
                return               # 重複 Dim 不清掉原值
            value = EMPTY
        store[key] = value
        if is_const:
            if store is self.globals:
                self._global_consts.add(key)
            else:
                frame.consts.add(key)

    def _make_array(self, dims, line):
        if not dims:
            return _DynamicArray()
        size = _bankers_int(self._eval(dims[0]), line)
        if size < 0:
            raise QMError("陣列大小不可為負數", line)
        if len(dims) == 1:
            return [EMPTY] * (size + 1)
        return [self._make_array(dims[1:], line) for _ in range(size + 1)]

    # ------------------------------------------------------------ 執行句子
    def _exec_block(self, stmts):
        labels = {}
        for idx, stmt in enumerate(stmts):
            if stmt[0] == "label" and stmt[2]:
                # Step15D：重複 Rem 標籤原以後者覆寫、Goto 跳到最後一處；
                # 無原版證據，推定保留第一處（與多數語言重複定義取先者）
                labels.setdefault(stmt[2].lower(), idx)
        idx = 0
        while idx < len(stmts):
            stmt = stmts[idx]
            try:
                # 宣告類語句不觸發斷點/單步（停在它們上面沒有意義）
                self._checkpoint(
                    stmt[1],
                    breakable=stmt[0] not in ("label", "proc", "class",
                                              "declare", "typedef"))
                self._exec_stmt(stmt)
            except _Goto as g:
                if g.label in labels:
                    idx = labels[g.label]
                    continue
                raise
            except _Gosub as g:
                # 原版範例 Gosub 後接 Sub 名（呼叫子程序）或 Rem 標籤
                if g.label in self.procs:
                    self._call_proc(g.label, [], stmt[1])
                    idx += 1
                    continue
                if g.label in labels:
                    self._frame().gosub_stack.append((id(stmts), idx + 1))
                    idx = labels[g.label]
                    continue
                raise QMError("Gosub 找不到副程式或標記：%s" % g.label,
                              stmt[1])
            except _Return:
                stack = self._frame().gosub_stack
                if stack and stack[-1][0] == id(stmts):
                    idx = stack.pop()[1]
                    continue
                raise
            except QMError as e:
                frame = self._frame()
                if frame.on_error == "resume":
                    self.err.number = e.err_number or _err_number_for(e)
                    self.err.description = e.message
                    self.err.source = getattr(e, "err_source", "") or self.err.source
                    if not e.line:
                        e.line = stmt[1]
                elif frame.on_error == "goto" and \
                        frame.on_error_label in labels:
                    self.err.number = e.err_number or _err_number_for(e)
                    self.err.description = e.message
                    self.err.source = getattr(e, "err_source", "") or self.err.source
                    idx = labels[frame.on_error_label]
                    continue
                else:
                    if not e.line:
                        e.line = stmt[1]
                    raise
            idx += 1

    def _exec_stmt(self, stmt):
        kind, line = stmt[0], stmt[1]
        if kind == "label" or kind == "proc" or kind == "typedef":
            return
        if kind == "class":
            self.classes[stmt[2].lower()] = stmt
            return
        if kind == "declare":
            self.declared[stmt[2].lower()] = stmt
            return
        if kind == "optionexplicit":
            self._option_explicit = True
            return
        if kind == "optioncompare":
            self._compare_text = bool(stmt[2])
            return
        if kind == "enum":
            value = 0
            for mname, mexpr in stmt[3]:
                if mexpr is not None:
                    value = int(to_number(self._eval(mexpr), line))
                self.globals[mname.lower()] = value
                value += 1
            return
        if kind == "decl":
            for name, dims, init in stmt[3]:
                self._declare_var(name, stmt[2], dims, init, line)
            return
        if kind == "const":
            for name, _dims, init in stmt[3]:
                self._declare_var(name, stmt[2], None, init, line,
                                  is_const=True)
            return
        if kind == "redim":
            preserve, items = stmt[2], stmt[3]
            for name, dims, _init in items:
                ref = self._var_ref(name, line)
                old = ref.value
                new = self._make_array(dims or [], line)
                if isinstance(old, (_DynamicArray, _ErasedArray)):
                    new = _DynamicArray(new)
                if preserve and isinstance(old, list):
                    # 清單8：ReDim Preserve 只允許改最後一維大小，
                    # 其他維度改變為 VBScript 錯誤（原寬容複製默默接受）。
                    def _shape(v):
                        dims = []
                        while isinstance(v, list):
                            dims.append(len(v))
                            v = v[0] if v else None
                        return dims
                    old_shape, new_shape = _shape(old), _shape(new)
                    if len(old_shape) != len(new_shape) or \
                            old_shape[:-1] != new_shape[:-1]:
                        raise QMError(
                            "ReDim Preserve 只能改變最後一維大小", line)
                    def _preserve_copy(o, n):
                        for i in range(min(len(o), len(n))):
                            if isinstance(o[i], list) and \
                                    isinstance(n[i], list):
                                _preserve_copy(o[i], n[i])
                            else:
                                n[i] = o[i]
                    _preserve_copy(old, new)
                ref.value = new
            return
        if kind == "erase":
            # VBScript Erase：固定陣列重置元素為 Empty（保留大小）；
            # 動態陣列原版釋放記憶體，本實作保留形狀重置（小差，見README支援度章節）
            def _reset(value):
                if isinstance(value, list):
                    return [_reset(item) for item in value]
                return EMPTY
            for name in stmt[2]:
                ref = self._var_ref(name, line)
                if isinstance(ref.value, _DynamicArray):
                    # Step16C：動態陣列 Erase 釋放（原保留形狀，UBound
                    # 仍回舊值；VBScript Erase 後 UBound 報錯）。
                    ref.value = _ErasedArray()
                else:
                    ref.value = _reset(ref.value) \
                        if isinstance(ref.value, list) else EMPTY
            return
        if kind == "assign":
            ref = self._eval_ref(stmt[2])
            value = self._eval(stmt[3])
            if len(stmt) > 4 and stmt[4] and value is not None and \
                    not isinstance(value, QMObject):
                # Step15D：VBScript Set 右值須為物件或 Nothing，
                # Set x = 5 原靜默當一般賦值（範例 Set 皆物件，安全加嚴）
                raise QMError("Set 賦值需要物件（右值不是物件或 Nothing）",
                              line)
            if value is None:
                # Set x = Nothing：釋放 Class 實例（呼叫 Class_Terminate）
                try:
                    old = ref.value
                except Exception:
                    old = None
                if isinstance(old, _ClassInstance):
                    self._terminate_instance(old, line)
            # VBScript：陣列賦值為複製，不共享
            ref.value = copy_array(value)
            return
        if kind == "callstmt":
            node = stmt[2]
            if node[0] == "name":
                key = node[2].lower()
                frame = self._frame()
                defined = (frame.is_proc and key in frame.locals) or \
                    key in self.globals
                if not defined and frame.this is not None and \
                        key in frame.this.clsdef[4]:
                    frame.this.call_member(node[2], [], line)
                    return
                if not defined and key in self.procs:
                    self._call_proc(key, [], line)
                    return
                if not defined and key in _BUILTINS:
                    # 清單14C：無括號陳述式 Abs/Len 等必填參數函數
                    # 原以預設值默默執行，同 _eval_call 參數不足報錯
                    if _BUILTIN_MIN_ARGS.get(key, 0) > 0:
                        raise QMError(
                            "呼叫 %s 時參數不足：至少需要 %d 個，傳入 0 個"
                            % (node[2], _BUILTIN_MIN_ARGS[key]), line)
                    _BUILTINS[key](self, [], line)
                    return
            if node[0] in ("member", "withmember"):
                # 無括號方法呼叫：Err.Clear、f.Close、obj.Method
                self._eval(("call", line, node, []))
                return
            self._eval(node)
            return
        if kind == "if":
            for cond, body in stmt[2]:
                if truthy(self._eval(cond), line):
                    self._exec_block(body)
                    return
            self._exec_block(stmt[3])
            return
        if kind == "select":
            value = self._eval(stmt[2])
            else_body = None
            for conds, body in stmt[3]:
                if conds is None:
                    else_body = body
                    continue
                for cond in conds:
                    if cond[0] == "eq":
                        matched = _values_equal(value, self._eval(cond[1]), line,
                                                self._compare_text)
                    elif cond[0] == "range":
                        matched = _compare(value, self._eval(cond[1]), line,
                                           self._compare_text) >= 0 \
                            and _compare(value, self._eval(cond[2]), line,
                                         self._compare_text) <= 0
                    else:            # Is 運算子
                        c = _compare(value, self._eval(cond[2]), line,
                                     self._compare_text)
                        matched = {"=": c == 0, "<>": c != 0, "<": c < 0,
                                   ">": c > 0, "<=": c <= 0, ">=": c >= 0}[cond[1]]
                    if matched:
                        try:
                            self._exec_block(body)
                        except _ExitLoop:
                            pass
                        return
            if else_body is not None:
                try:
                    self._exec_block(else_body)
                except _ExitLoop:
                    pass
            return
        if kind == "for":
            _k, _l, var, start_e, end_e, step_e, body = stmt
            ref = self._var_ref(var, line)
            start = to_number(self._eval(start_e), line)
            end = to_number(self._eval(end_e), line)
            step = to_number(self._eval(step_e), line) if step_e else 1
            if step == 0:
                raise QMError("For 循環 Step 不可為 0", line)
            ref.value = start
            while (step > 0 and to_number(ref.value, line) <= end) or \
                    (step < 0 and to_number(ref.value, line) >= end):
                self._checkpoint(line, breakable=True, loop_head=True)
                try:
                    self._exec_block(body)
                except _ExitLoop as e:
                    if e.what == "for":
                        break
                    raise
                ref.value = to_number(ref.value, line) + step
            return
        if kind == "forcount":
            count = int(to_number(self._eval(stmt[2]), line))
            for _ in range(max(0, count)):
                self._checkpoint(line, breakable=True, loop_head=True)
                try:
                    self._exec_block(stmt[3])
                except _ExitLoop as e:
                    if e.what == "for":
                        break
                    raise
            return
        if kind == "foreach":
            _k, _l, var, expr, body = stmt
            ref = self._var_ref(var, line)
            for item in self._iterate(self._eval(expr), line):
                self._checkpoint(line, breakable=True, loop_head=True)
                ref.value = item
                try:
                    self._exec_block(body)
                except _ExitLoop as e:
                    if e.what == "for":
                        break
                    raise
            return
        if kind == "do":
            _k, _l, pre, body, post = stmt
            while True:
                self._checkpoint(line, breakable=True, loop_head=True)
                if pre is not None:
                    cond = truthy(self._eval(pre[1]), line)
                    if (pre[0] == "while") != cond:
                        break
                try:
                    self._exec_block(body)
                except _ExitLoop as e:
                    if e.what in ("do", "while"):
                        break
                    raise
                if post is not None:
                    cond = truthy(self._eval(post[1]), line)
                    if (post[0] == "while") != cond:
                        break
                if pre is None and post is None:
                    # 無條件 Do..Loop 靠 Exit Do / 停止鍵離開，checkpoint 已處理
                    pass
            return
        if kind == "while":
            while truthy(self._eval(stmt[2]), line):
                self._checkpoint(line, breakable=True, loop_head=True)
                try:
                    self._exec_block(stmt[3])
                except _ExitLoop as e:
                    if e.what in ("while", "do"):
                        break
                    raise
            return
        if kind == "exit":
            what = stmt[2]
            if what in ("sub", "function", "property", "event"):
                raise _ExitProc()
            raise _ExitLoop(what, line)
        if kind == "goto":
            raise _Goto(stmt[2], line)
        if kind == "gosub":
            raise _Gosub(stmt[2], line)
        if kind == "stopstmt":
            # VBScript Stop（僅 VBSBegin 塊內，清單34C 定版）：暫停執行
            self.pause()
            return None
        if kind == "return":
            if not self._frame().gosub_stack:
                raise QMError("Return 沒有對應的 Gosub", line)
            raise _Return(line)
        if kind == "onerror":
            frame = self._frame()
            frame.on_error = stmt[2]
            frame.on_error_label = stmt[3].lower() if stmt[3] else None
            # 清單8：On Error GoTo 0 只停用錯誤處理，不清除 Err
            # （VBScript 語意）；原順手清零，後續讀 Err.Number 誤得 0。
            return
        if kind == "with":
            frame = self._frame()
            frame.with_stack.append(self._eval(stmt[2]))
            try:
                self._exec_block(stmt[3])
            finally:
                frame.with_stack.pop()
            return
        if kind == "uservar":
            name = stmt[2]
            if name.lower() not in self.globals:
                self.globals[name.lower()] = self._eval(stmt[3])
            return
        if kind == "uservar_drop":
            name = stmt[2]
            if name.lower() not in self.globals:
                options = [(self._eval(a), self._eval(b)) for a, b in stmt[3]]
                index = int(to_number(self._eval(stmt[4]), line))
                if options:
                    index = max(0, min(index, len(options) - 1))
                    self.globals[name.lower()] = options[index][1]
            return
        if kind == "beginthread":
            self._begin_thread(stmt[2], line)
            return
        raise QMError("內部錯誤：未知句子種類 %s" % kind, line)

    def _iterate(self, value, line=0):
        if isinstance(value, list):
            return list(value)
        if isinstance(value, _Dictionary):
            return [k for k, _ in value._data.values()]
        if hasattr(value, "qm_iterate"):
            return value.qm_iterate()
        raise QMError("For Each 的物件不是陣列或集合", line)

    # ------------------------------------------------------------ 表達式
    def _eval_ref(self, node):
        """把左值節點轉成 Ref（賦值與 ByRef 用）。"""
        kind, line = node[0], node[1]
        if kind == "name":
            return self._var_ref(node[2], line)
        if kind == "withmember":
            frame = self._frame()
            if not frame.with_stack:
                raise QMError("「.成員」只能用在 With 區塊內", line)
            obj = frame.with_stack[-1]
            return self._member_ref(obj, node[2], line)
        if kind == "member":
            obj = self._eval(node[2])
            return self._member_ref(obj, node[3], line)
        if kind == "call":
            # 索引屬性 obj.Prop(i)=v / 欄位陣列 obj.arr(i)=v
            if node[2][0] in ("member", "withmember"):
                if node[2][0] == "member":
                    obj = self._eval(node[2][2])
                    mname = node[2][3]
                else:
                    frame = self._frame()
                    if not frame.with_stack:
                        raise QMError("「.成員」只能用在 With 區塊內", line)
                    obj, mname = frame.with_stack[-1], node[2][2]
                if isinstance(obj, _Dictionary) and \
                        mname.lower() in ("item", "key"):
                    args = [self._eval(a) if a is not None else EMPTY
                            for a in node[3]]
                    if not args:
                        raise QMError("Dictionary.%s 需要鍵參數" % mname,
                                      line)
                    if mname.lower() == "item":
                        return Ref(
                            lambda: obj.call_member(
                                "item", [Ref.of_value(args[0])], line),
                            lambda v: obj.set_item(args[0], v))
                    return Ref(
                        lambda: (_ for _ in ()).throw(QMError(
                            "Dictionary.Key 為唯寫屬性", line)),
                        lambda v: obj.rename_key(args[0], v, line))
                if isinstance(obj, QMObject) and \
                        hasattr(obj, "qm_set_indexed"):
                    # 清單15A：WshEnvironment.Item("X")="1" 等索引
                    # 屬性賦值原報「此物件不可賦值」/洩漏 IndexError
                    args = [self._eval(a) if a is not None else EMPTY
                            for a in node[3]]
                    return Ref(
                        lambda: obj.call_member(
                            mname, [Ref.of_value(a) for a in args], line),
                        lambda v: obj.qm_set_indexed(mname, args, v, line))
                if isinstance(obj, _ClassInstance):
                    prop = obj._prop(mname.lower())
                    if prop is not None and ("let" in prop or "set" in prop):
                        index_refs = self._arg_refs(node[3])

                        def getter(obj=obj, mname=mname, refs=index_refs):
                            return obj.call_member(mname, refs, line)

                        def setter(value, obj=obj, mname=mname,
                                   refs=index_refs, prop=prop):
                            access = "set" if isinstance(value, QMObject) \
                                and "set" in prop else "let"
                            if access not in prop:
                                access = "set" if "set" in prop else "let"
                            params, body, is_public = prop[access]
                            obj._check_public(mname.lower(), mname,
                                              is_public, line)
                            self._call_method(
                                obj, ("sub", mname, params, body),
                                list(refs) + [Ref.of_value(value)], line)

                        return Ref(getter, setter)
                    if mname.lower() in obj.fields and isinstance(
                            obj.fields[mname.lower()], list):
                        arr = obj.fields[mname.lower()]
                        args = [self._eval(a) if a is not None else EMPTY
                                for a in node[3]]
                        return array_ref(arr, args, line)
            # 陣列元素 a(i) / Dictionary 項目 dict(key)
            base = self._eval(node[2])
            args = [self._eval(a) if a is not None else EMPTY
                    for a in node[3]]
            if isinstance(base, list):
                return array_ref(base, args, line)
            if isinstance(base, _Dictionary):
                return Ref(lambda: base.default_call(
                    [Ref.of_value(args[0])], line),
                    lambda v: base.set_item(args[0], v))
            raise QMError("此物件不可賦值", line)
        raise QMError("不可賦值的表達式", line)

    def _member_ref(self, obj, name, line):
        if isinstance(obj, QMObject):
            # Step14E：快取第一次讀到的值。參數 Ref 會被多次存取
            # （_NULL_PROPAGATE 檢查＋內建函數本體），getter 若是
            # 無括號方法呼叫（如 Trim(f.ReadLine)）會被重複執行、
            # 多吃一行甚至 EOF 報錯。VB 傳屬性 ByRef 本就是
            # copy-in/copy-out，快取語意一致。
            box = {}

            def getter():
                if "v" in box:
                    return box["v"]
                try:
                    box["v"] = obj.get_member(name, line)
                except QMError as e:
                    # 只在「沒有屬性/需要呼叫方式」時退回無括號方法呼叫；
                    # Import 找不到檔案等真錯誤不可被遮罩成「沒有方法」
                    if "沒有屬性" in e.message or "需要呼叫方式" in e.message:
                        box["v"] = obj.call_member(name, [], line)
                    else:
                        raise
                return box["v"]

            def setter(v):
                box["v"] = v
                obj.set_member(name, v, line)

            return Ref(getter, setter)
        if isinstance(obj, dict):
            return Ref(lambda: obj.get(name, EMPTY),
                       lambda v: obj.__setitem__(name, v))
        raise QMError("物件成員存取錯誤：%s" % name, line)

    def _eval(self, node):
        kind, line = node[0], node[1]
        if kind == "paren":
            return self._eval(node[2])
        if kind == "lit":
            return node[2]
        if kind == "datelit":
            return _parse_date(node[2], line)
        if kind == "name":
            return self._read_name(node[2], line)
        if kind == "withmember":
            frame = self._frame()
            if not frame.with_stack:
                raise QMError("「.成員」只能用在 With 區塊內", line)
            return self._get_member(frame.with_stack[-1], node[2], line)
        if kind == "member":
            obj = self._eval(node[2])
            return self._get_member(obj, node[3], line)
        if kind == "new":
            if node[2].lower() in self.classes:
                return self._new_instance(node[2], line)
            # New RegExp（VBScript 寫法，等同 CreateObject("VBScript.RegExp")）
            alias = {"regexp": "VBScript.RegExp",
                     "dictionary": "Scripting.Dictionary"}.get(
                         node[2].lower(), node[2])
            return self._create_object(alias, line)
        if kind == "beginthread_expr":
            return self._begin_thread(node[2], line)
        if kind == "un":
            op, value = node[2], self._eval(node[3])
            if op == "not":
                if value is NULL:
                    return NULL
                if isinstance(value, bool) or value is EMPTY:
                    return not truthy(value, line)
                return ~int(to_number(value, line))
            if value is NULL:
                return NULL
            if op == "-":
                return -to_number(value, line)
            return to_number(value, line)
        if kind == "bin":
            return self._eval_bin(node)
        if kind == "call":
            return self._eval_call(node)
        raise QMError("內部錯誤：未知表達式 %s" % kind, line)

    def _get_member(self, obj, name, line):
        if isinstance(obj, QMObject):
            try:
                return obj.get_member(name, line)
            except QMError as e:
                if "沒有屬性" in e.message or "需要呼叫方式" in e.message:
                    # 無括號方法呼叫：f.ReadLine、Plugin.Sys.GetTime
                    return obj.call_member(name, [], line)
                raise
        if isinstance(obj, dict):
            return obj.get(name, EMPTY)
        if obj is EMPTY or obj is None:
            raise QMError("物件未設定（Nothing/Empty）不可存取成員 %s" % name, line)
        raise QMError("此值沒有成員：%s" % name, line)

    def _eval_bin(self, node):
        _k, line, op, left_node, right_node = node
        a = self._eval(left_node)
        b = self._eval(right_node)
        if op == "&":
            if a is NULL and b is NULL:
                return NULL
            if a is NULL:
                return to_string(b, line)
            if b is NULL:
                return to_string(a, line)
            return to_string(a, line) + to_string(b, line)
        if op in ("=", "<>", "<", ">", "<=", ">="):
            c = _compare(a, b, line, getattr(self, "_compare_text", False))
            if c is None:
                return NULL
            return {"=": c == 0, "<>": c != 0, "<": c < 0, ">": c > 0,
                    "<=": c <= 0, ">=": c >= 0}[op]
        if op == "is":
            # Step16C：VBScript Is 只用於物件/Nothing；1 Is 1 原回 True。
            if not (a is None or b is None or isinstance(a, QMObject)
                    or isinstance(b, QMObject)):
                raise QMError("Is 運算子需要物件（型別不符）", line)
            return a is b
        if op in ("and", "or", "xor", "eqv", "imp"):
            # 布林三值邏輯（VBScript）：Empty 視為 False；
            # Null And False=False、Null Or True=True，其餘含 Null 回 Null
            def _tri(v):
                if v is NULL:
                    return None
                if isinstance(v, bool):
                    return v
                if v is EMPTY:
                    return False
                return _sentinel
            _sentinel = object()
            ta, tb = _tri(a), _tri(b)
            if ta is not _sentinel and tb is not _sentinel:
                if op == "and":
                    if ta is False or tb is False:
                        return False
                    if ta is None or tb is None:
                        return NULL
                    return True
                if op == "or":
                    if ta is True or tb is True:
                        return True
                    if ta is None or tb is None:
                        return NULL
                    return False
                if ta is None or tb is None:
                    if op == "imp" and ta is False:
                        return True
                    if op == "imp" and tb is True:
                        return True
                    return NULL
                if op == "xor":
                    return ta != tb
                if op == "eqv":
                    return ta == tb
                return (not ta) or tb
            if a is NULL or b is NULL:
                return NULL
            ia, ib = int(to_number(a, line)), int(to_number(b, line))
            if op == "and":
                return ia & ib
            if op == "or":
                return ia | ib
            if op == "xor":
                return ia ^ ib
            if op == "eqv":
                return ~(ia ^ ib)
            return (~ia) | ib
        if a is NULL or b is NULL:
            return NULL
        if op == "+":
            if isinstance(a, str) and isinstance(b, str):
                return a + b
            if isinstance(a, datetime.datetime) or \
                    isinstance(b, datetime.datetime):
                if isinstance(a, datetime.datetime):
                    return a + datetime.timedelta(days=to_number(b, line))
                return b + datetime.timedelta(days=to_number(a, line))
            result = to_number(a, line) + to_number(b, line)
            if isinstance(result, float) and not math.isfinite(result):
                raise QMError("溢位：運算結果超出 Double 範圍", line)
            return result
        if op == "-":
            if isinstance(a, datetime.datetime) and \
                    isinstance(b, datetime.datetime):
                return (a - b).total_seconds() / 86400.0
            if isinstance(a, datetime.datetime):
                return a - datetime.timedelta(days=to_number(b, line))
            result = to_number(a, line) - to_number(b, line)
            if isinstance(result, float) and not math.isfinite(result):
                raise QMError("溢位：運算結果超出 Double 範圍", line)
            return result
        if op == "*":
            result = to_number(a, line) * to_number(b, line)
            if isinstance(result, float) and not math.isfinite(result):
                raise QMError("溢位：運算結果超出 Double 範圍", line)
            return result
        if op == "/":
            divisor = to_number(b, line)
            if divisor == 0:
                raise QMError("除以零", line)
            result = to_number(a, line) / divisor
            if isinstance(result, float) and not math.isfinite(result):
                raise QMError("溢位：運算結果超出 Double 範圍", line)
            return result
        if op == "\\":
            # 操作數先銀行家捨入為整數（VBScript 語意）
            divisor = _bankers_int(b, line)
            if divisor == 0:
                raise QMError("除以零", line)
            dividend = _bankers_int(a, line)
            return dividend // divisor \
                if (dividend < 0) == (divisor < 0) or \
                dividend % divisor == 0 else \
                dividend // divisor + 1
        if op == "mod":
            divisor = _bankers_int(b, line)
            if divisor == 0:
                raise QMError("除以零", line)
            dividend = _bankers_int(a, line)
            result = abs(dividend) % abs(divisor)
            return -result if dividend < 0 else result
        if op == "^":
            # Step15D：VBScript ^ 為 Double 運算。原 Python int 次方
            # 10^400 得天文整數、(-8)^(1/3) 得 complex 後錯誤訊息誤導、
            # 0^-1 洩漏 Python 英文例外。改 math.pow 統一繁中報錯。
            try:
                result = math.pow(to_number(a, line), to_number(b, line))
            except OverflowError:
                raise QMError("溢位：次方結果超出 Double 範圍", line)
            except ValueError:
                raise QMError("型別不符：負數不可開分數次方或零不可為"
                              "負次方", line)
            if result == int(result) and abs(result) < 2 ** 53:
                return int(result)
            return result
        raise QMError("未知運算子：%s" % op, line)

    def _arg_refs(self, arg_nodes):
        refs = []
        for node in arg_nodes:
            if node is not None and node[0] == "named":
                node = node[3]
            if node is None:
                refs.append(None)
            elif node[0] == "paren":
                # 括號強制 ByVal：傳值不傳參照
                refs.append(Ref.of_value(copy_array(self._eval(node))))
            elif node[0] == "name" and self._is_bare_value_name(node[2]):
                # Date/Now/vbCrLf 等不帶括號的函數與常數：傳值而非變數參照
                refs.append(Ref.of_value(self._eval(node)))
            elif node[0] in ("name", "member", "withmember") or \
                    (node[0] == "call" and self._is_indexable(node)):
                try:
                    refs.append(self._eval_ref(node))
                except QMError:
                    refs.append(Ref.of_value(self._eval(node)))
            else:
                refs.append(Ref.of_value(self._eval(node)))
        return refs

    def _is_bare_value_name(self, name):
        key = name.lower()
        frame = self._frame()
        if (frame.is_proc and key in frame.locals) or key in self.globals:
            return False
        # 清單7：使用者 Function 無括號作參數（TracePrint F）亦傳值，
        # 原作變數參照讀到 Empty 全域變數
        return key in _BARE_FUNCTIONS or key in CONSTANTS or \
            (key in self.procs and self.procs[key][0] == "function")

    def _is_indexable(self, node):
        # 只對「變數名(索引)」判斷；Plugin.X.Y()/Lib.X.Y() 的 callee 是
        # member，求值它會真的呼叫插件方法（副作用），不可預先求值。
        callee = node[2]
        if callee[0] != "name":
            return False
        # 清單15A：原以 _eval(callee) 判斷，參數為函數呼叫 F() 時
        # callee 名稱 F 被當無括號函數先呼叫一次、之後參數再求值
        # 一次（TracePrint F() 執行兩次、副作用加倍）。改只查變數
        # 表（不求值）：僅變數本身持有陣列/Dictionary 才是索引。
        key = callee[2].lower()
        frame = self._frame()
        if frame.is_proc and key in frame.locals:
            value = frame.locals[key]
            if isinstance(value, _ByRefMarker):
                value = value.ref.value
            return isinstance(value, (list, _Dictionary))
        if key in self.globals:
            return isinstance(self.globals[key], (list, _Dictionary))
        if frame.this is not None and key in frame.this.fields:
            return isinstance(frame.this.fields[key],
                              (list, _Dictionary))
        return False

    def _eval_call(self, node):
        _k, line, callee, arg_nodes = node
        if callee[0] == "name":
            name = callee[2]
            key = name.lower()
            # 變數是陣列/物件時優先當索引/預設成員
            frame = self._frame()
            var_defined = (frame.is_proc and key in frame.locals) or \
                key in self.globals
            if var_defined:
                value = self._read_name(name, line)
                if isinstance(value, (list, _Dictionary, QMObject)):
                    return self._call_value(value, arg_nodes, line)
            if frame.this is not None and not var_defined:
                # Class 方法內直接呼叫同類別方法/屬性，或索引欄位陣列
                instance = frame.this
                if key in instance.clsdef[4] or \
                        (instance._prop(key) or {}).get("get") is not None:
                    return instance.call_member(
                        name, self._arg_refs(arg_nodes), line)
                if key in instance.fields and isinstance(
                        instance.fields[key], (list, QMObject)):
                    return self._call_value(instance.fields[key],
                                            arg_nodes, line)
            if key in self.procs:
                names = [a[2] if a is not None and a[0] == "named" else None
                         for a in arg_nodes]
                return self._call_proc(key, self._arg_refs(arg_nodes), line,
                                       arg_names=names)
            if key in self.declared:
                return self._call_declared(key, self._arg_refs(arg_nodes), line)
            builtin = _BUILTINS.get(key)
            if builtin is not None:
                refs = self._arg_refs(arg_nodes)
                # 清單14C：必填參數不足原以 0/空字串默默代入
                # （Abs()=0、Left("abc")=""、RGB(1,2) 缺藍色分量），
                # 腳本寫錯看似正常。依 command.xml VBS 簽名與
                # command.ini 格式列必填數，缺失/省略必填位置明確
                # 報錯；可選參數（Round 小數位、MsgBox 樣式/標題、
                # KeyPress 次數等）不在表內，不受影響。錯誤形式推定。
                min_args = _BUILTIN_MIN_ARGS.get(key)
                if min_args is not None and (len(refs) < min_args or
                        any(r is None for r in refs[:min_args])):
                    raise QMError("呼叫 %s 時參數不足：至少需要 %d 個，"
                                  "傳入 %d 個" % (name, min_args, len(refs)),
                                  line)
                max_args = _BUILTIN_MAX_ARGS.get(key)
                if max_args is not None and len(refs) > max_args:
                    raise QMError("呼叫 %s 時參數過多：最多 %d 個，"
                                  "傳入 %d 個" % (name, max_args, len(refs)),
                                  line)
                if key in _NULL_PROPAGATE and any(
                        r is not None and r.value is NULL for r in refs):
                    return NULL
                return builtin(self, refs, line)
            if var_defined:
                value = self._read_name(name, line)
                return self._call_value(value, arg_nodes, line)
            raise QMError("未定義的函數或命令：%s" % name, line)
        if callee[0] == "member":
            obj = self._eval(callee[2])
            refs = self._arg_refs(arg_nodes)
            if isinstance(obj, QMObject):
                return obj.call_member(callee[3], refs, line)
            raise QMError("此值沒有方法：%s" % callee[3], line)
        if callee[0] == "withmember":
            frame = self._frame()
            if not frame.with_stack:
                raise QMError("「.成員」只能用在 With 區塊內", line)
            obj = frame.with_stack[-1]
            refs = self._arg_refs(arg_nodes)
            if isinstance(obj, QMObject):
                return obj.call_member(callee[2], refs, line)
            raise QMError("With 物件沒有方法：%s" % callee[2], line)
        value = self._eval(callee)
        return self._call_value(value, arg_nodes, line)

    def _call_value(self, value, arg_nodes, line):
        args = [self._eval(a[3] if a is not None and a[0] == "named" else a)
                if a is not None else EMPTY for a in arg_nodes]
        if isinstance(value, list):
            return array_get(value, args, line)
        if isinstance(value, QMObject):
            return value.default_call(
                [Ref.of_value(a) for a in args], line)
        if callable(value):
            return value(*args)
        raise QMError("此值不可呼叫", line)

    # ------------------------------------------------------------ 過程呼叫
    def _call_method(self, instance, method, refs, line):
        """呼叫 Class 方法/屬性：method 為 (kind, 名稱, 參數, 本體)。"""
        kind, mname, params, body = method
        return self._call_proc(mname.lower(), refs, line,
                               proc=(kind, params, body, line),
                               this=instance)

    def _call_proc(self, key, refs, line, proc=None, this=None,
                   arg_names=None):
        proc_kind, params, body, _pline = proc if proc is not None \
            else self.procs[key]
        if arg_names and any(arg_names):
            # Step16C：具名參數依參數名重排（VBScript named argument）；
            # 未知名稱明確報錯，不照位置默默綁定。
            pindex = {p[0].lower(): i for i, p in enumerate(params)}
            reordered = [None] * max(len(params), len(refs))
            for i, (ref, nm) in enumerate(zip(refs, arg_names)):
                if nm is None:
                    reordered[i] = ref
                elif nm.lower() in pindex:
                    reordered[pindex[nm.lower()]] = ref
                else:
                    raise QMError("呼叫 %s 時具名參數不存在：%s"
                                  % (key, nm), line)
            while reordered and reordered[-1] is None and \
                    len(reordered) > len(params):
                reordered.pop()
            refs = reordered
        ctx = self._ctx()
        if len(ctx.frames) > 500:
            raise QMError("呼叫層次太深（可能無限遞迴）", line)
        frame = _Frame(is_proc=True, func_name=key, this=this)
        if not any(p[4] for p in params) and len(refs) > len(params):
            raise QMError("呼叫 %s 時參數過多：需要 %d 個，傳入 %d 個"
                          % (key, len(params), len(refs)), line)
        param_array = None
        for i, (pname, byval, optional, default, is_paramarray) in \
                enumerate(params):
            pkey = pname.lower()
            if is_paramarray:
                param_array = [r.value if r is not None else EMPTY
                               for r in refs[i:]]
                frame.locals[pkey] = param_array
                break
            if i < len(refs) and refs[i] is not None:
                if byval:
                    value = refs[i].value
                    # 清單15A：ByVal 陣列原淺複製，巢狀陣列與呼叫端
                    # 共享（改 x(0)(0) 連帶改 a(0)(0)）；VBScript
                    # ByVal 陣列為複製，同 copy_array 深複製。
                    frame.locals[pkey] = copy_array(value)
                else:
                    # ByRef：以 Ref 物件存入，讀寫經 _var_ref 轉接
                    frame.locals[pkey] = _ByRefMarker(refs[i])
            elif default is not None:
                frame.locals[pkey] = self._eval(default)
            elif optional:
                frame.locals[pkey] = MISSING
            else:
                raise QMError("呼叫 %s 時缺少參數：%s" % (key, pname), line)
        ctx.frames.append(frame)
        try:
            self._exec_block(body)
        except _ExitProc:
            pass
        except _Goto as g:
            raise QMError("Goto 找不到標記（不可跳入區塊內）：%s"
                          % g.label, g.line or line)
        except _Gosub as g:
            raise QMError("Gosub 找不到副程式或標記：%s" % g.label,
                          g.line or line)
        except _Return as r:
            raise QMError("Return 沒有對應的 Gosub", r.line or line)
        except _ExitLoop as e:
            raise QMError("Exit %s 不在對應的循環內" % e.what,
                          e.line or line)
        finally:
            ctx.frames.pop()
        return frame.return_ref.value

    # ------------------------------------------------------------ 插件
    def _call_plugin(self, name, method, refs, line):
        try:
            import qm_plugins
        except ImportError:
            raise QMError("插件模組不存在，無法呼叫 Plugin.%s.%s" %
                          (name, method), line)
        refs = [r if r is not None else Ref.of_value(EMPTY) for r in refs]
        try:
            return qm_plugins.call_plugin(self, name, method, refs)
        except QMError:
            raise
        except Exception as e:
            raise QMError(str(e) or "插件 Plugin.%s.%s 執行失敗" %
                          (name, method), line)

    # ------------------------------------------------------------ Import
    def _import(self, path, line):
        path = to_string(path, line)
        lower = path.lower()
        if lower.endswith((".dll", ".ocx")):
            stem = os.path.splitext(os.path.basename(path))[0].lower()
            self.registered_plugins.add(stem)
            return EMPTY
        candidates = [_resolve_win_path(path, self.base_dir), path,
                      os.path.join(self.base_dir, path),
                      os.path.join(os.getcwd(), path),
                      os.path.join(self.base_dir, "lib", os.path.basename(path)),
                      # 原版 lib 在程式根目錄，腳本在 QMScript/分類/ 下
                      os.path.join(self.base_dir, "..", "lib",
                                   os.path.basename(path)),
                      os.path.join(self.base_dir, "..", "..", "lib",
                                   os.path.basename(path)),
                      os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                   "lib", os.path.basename(path)),
                      os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                   os.path.basename(path))]
        resolved = None
        for cand in candidates:
            if os.path.isfile(cand):
                resolved = os.path.abspath(cand)
                break
        if resolved is None:
            raise QMError("Import 找不到檔案：%s" % path, line)
        if resolved in self.imported:
            return EMPTY
        self.imported.add(resolved)
        with open(resolved, "rb") as f:
            raw = f.read()
        text = decode_text(raw)
        if "\ufffd" in text:
            # 例：lib/鍵盤.qml 的 ═ 分隔符（CP950 F9F9）Big5 解不出，
            # decode_text 會留下 � 使 KeyList 的 Split 永遠對不上；
            # 改以 CP950/GB18030 重解，取 � 最少者。
            for enc in ("cp950", "gb18030"):
                try:
                    alt = raw.decode(enc)
                except UnicodeDecodeError:
                    continue
                if alt.count("\ufffd") < text.count("\ufffd"):
                    text = alt
        if "[Script]" in text:
            text = text.split("[Script]", 1)[1]
        stmts = _Parser(text).parse_program()
        self._register_procs(stmts)
        # Option Explicit 為逐檔語意：命令庫未宣告的頂層賦值不應被
        # 主腳本的 Option Explicit 擋下，命令庫自己的宣告也不外溢。
        saved_oe = self._option_explicit
        self._option_explicit = False
        try:
            for stmt in stmts:
                if stmt[0] not in ("proc",):
                    self._checkpoint(stmt[1])
                    self._exec_stmt(stmt)
        finally:
            self._option_explicit = saved_oe
        return EMPTY

    # ------------------------------------------------------------ Declare API
    def _call_declared(self, key, refs, line):
        _k, _l, name, lib, alias, params, rettype = self.declared[key]
        if len(refs) > len(params):
            raise QMError("呼叫 %s 時參數過多：需要 %d 個，傳入 %d 個"
                          % (name, len(params), len(refs)), line)
        try:
            import ctypes
        except ImportError:
            raise QMError("ctypes 不可用，無法呼叫 API：%s" % name, line)
        dll = None
        for cand in (lib, lib + ".dll"):
            try:
                dll = ctypes.CDLL(cand)
                break
            except OSError:
                continue
        if dll is None:
            # Step14E：DLL 不可用（非 Windows）時，常用 Win32 API
            # 以 backend 模擬，讓調用API演示.Q 能跑完（降級明標）；
            # 不認識的 API 仍明確報錯，不假裝成功。
            handled, value = self._emulate_declared(alias or name, refs,
                                                    line)
            if handled:
                return value
            raise QMError("無法載入 DLL「%s」（Declare %s）；"
                          "此功能需要 Windows 環境" % (lib, name), line)
        func_name = alias or name
        try:
            fn = getattr(dll, func_name)
        except AttributeError:
            raise QMError("DLL「%s」中沒有函數 %s" % (lib, func_name), line)
        c_args = []
        writebacks = []
        for i, (pname, byval, ptype) in enumerate(params):
            value = refs[i].value if i < len(refs) and refs[i] else EMPTY
            t = ptype.lower()
            if t == "string":
                text = "" if value is EMPTY else to_string(value, line)
                # Step14E：VB 的 ByVal String 傳的是字串緩衝區位址，
                # API 可寫入且呼叫端看得到（調用API演示.Q:10/53
                # GetWindowText hwd, 標題, 255，標題=Space(255)）。
                # 原 ByVal 傳 immutable bytes 且不寫回，Windows 真機
                # 上標題永遠是空白、遍歷窗口永遠找不到。
                encoded = text.encode("mbcs", errors="replace") \
                    if os.name == "nt" else text.encode("utf-8")
                buf = ctypes.create_string_buffer(
                    encoded, max(4096, len(encoded) + 1))
                c_args.append(buf)
                if i < len(refs) and refs[i] is not None:
                    writebacks.append((refs[i], buf))
            elif t in ("double",):
                c_args.append(ctypes.c_double(to_number(value, line)))
            elif t in ("single",):
                c_args.append(ctypes.c_float(to_number(value, line)))
            elif t in ("byte",):
                c_args.append(ctypes.c_ubyte(int(to_number(value, line))))
            elif t in ("integer", "boolean"):
                c_args.append(ctypes.c_short(int(to_number(value, line))))
            elif byval:
                c_args.append(ctypes.c_long(int(to_number(value, line))))
            else:
                holder = ctypes.c_long(int(to_number(value, line)))
                c_args.append(ctypes.byref(holder))
                if i < len(refs) and refs[i] is not None:
                    writebacks.append((refs[i], holder))
        rt = rettype.lower()
        fn.restype = {"string": ctypes.c_char_p, "double": ctypes.c_double,
                      "single": ctypes.c_float}.get(rt, ctypes.c_long)
        result = fn(*c_args)
        for ref, holder in writebacks:
            if hasattr(holder, "value") and isinstance(holder.value, bytes):
                ref.value = decode_text(holder.value)
            else:
                ref.value = holder.value
        if isinstance(result, bytes):
            return decode_text(result)
        return result if result is not None else EMPTY

    def _emulate_declared(self, func_name, refs, line):
        """DLL 不可用時以 backend 模擬常用 Win32 API（Step14E）。

        回傳 (handled, value)。證據：調用API演示（測試）.Q:7
        URLDownloadToFile、9 GetForegroundWindow、10 GetWindowTextA、
        11 GetWindow（Alias）。其餘為同類常用 API。
        """
        fn = func_name.lower()
        vals = [r.value if r is not None else EMPTY for r in refs]
        backend = self.backend

        def num(i, default=0):
            return to_number(vals[i], line) if i < len(vals) else default

        if fn == "getforegroundwindow":
            return True, backend.window_foreground() if backend else 0
        if fn in ("getwindowtexta", "getwindowtextw", "getwindowtext"):
            hwnd = int(num(0))
            cch = int(num(2, 255))
            text = ""
            if backend is not None and hwnd:
                try:
                    text = backend.window_text(hwnd) or ""
                except Exception:
                    text = ""
            if cch > 0:
                text = text[:cch - 1]
            if len(refs) > 1 and refs[1] is not None:
                refs[1].value = text
            return True, len(text)
        if fn in ("getwindow", "getnextwindow"):
            # backend 無 Z-order 遍歷：回 0 結束遍歷迴圈（降級）
            return True, 0
        if fn == "sleep":
            self._delay(num(0), line)
            return True, EMPTY
        if fn == "gettickcount":
            return True, int(time.monotonic() * 1000) & 0x7FFFFFFF
        if fn in ("messageboxa", "messageboxw", "messagebox"):
            text = to_string(vals[1], line) if len(vals) > 1 else ""
            title = to_string(vals[2], line) if len(vals) > 2 else "按鍵精靈"
            buttons = int(num(3))
            return True, self._msgbox(text, title, buttons)
        if fn in ("urldownloadtofilea", "urldownloadtofilew",
                  "urldownloadtofile"):
            # 不在降級環境真的下載：回非零失敗碼，腳本以 =0 判斷
            # 成功時自然跳過（調用API演示.Q:19-25），並明說原因。
            self._trace("Declare URLDownloadToFile：此環境無 urlmon，"
                        "未下載並回傳失敗碼（降級）")
            return True, 1
        if fn == "setcursorpos":
            if backend is not None:
                backend.mouse_move(int(num(0)), int(num(1)))
            return True, 1
        if fn == "getcursorpos" and len(refs) >= 2:
            x, y = backend.get_cursor_pos() if backend else (0, 0)
            if refs[0] is not None:
                refs[0].value = x
            if refs[1] is not None:
                refs[1].value = y
            return True, 1
        if fn == "getasynckeystate":
            vk = int(num(0))
            last = backend.get_last_key() if backend else 0
            return True, -32768 if last == vk else 0
        if fn == "keybd_event":
            if backend is not None:
                vk, flags = int(num(0)), int(num(2))
                if flags & 2:      # KEYEVENTF_KEYUP
                    backend.key_up(vk)
                else:
                    backend.key_down(vk)
            return True, EMPTY
        return False, EMPTY

    # ------------------------------------------------------------ 多線程
    def _begin_thread(self, proc_name, line):
        key = proc_name.lower()
        if key not in self.procs:
            raise QMError(
                "BeginThread 格式應為 BeginThread(過程名)，過程名為已定義"
                "的 Sub 名稱（不加引號）；找不到副程式：%s" % proc_name,
                line)
        with self._lock:
            tid = self._next_tid
            self._next_tid += 1
        ctx = _ThreadCtx(tid, proc_name)
        self._threads[tid] = ctx

        def worker():
            self._local.ctx = ctx
            ctx.frames.append(_Frame())
            try:
                self._call_proc(key, [], line)
            except (_ExitThread, _EndScript, _RestartScript):
                pass
            except QMError as e:
                self._trace("線程 %s 錯誤：%s" % (proc_name, e))
            finally:
                if "onthreadexit" in self.procs:
                    ctx.stop_event.clear()
                    try:
                        self._call_proc("onthreadexit", [], line)
                    except Exception:
                        pass
                self._threads.pop(tid, None)

        ctx.thread = threading.Thread(target=worker, daemon=True,
                                      name="QMThread-%d" % tid)
        ctx.thread.start()
        return tid

    def _thread_ctx(self, tid, line):
        ctx = self._threads.get(int(to_number(tid, line)))
        if ctx is None:
            raise QMError("找不到線程 ID：%s" % to_string(tid, line), line)
        return ctx


class _ByRefMarker:
    """區域變數槽位中的 ByRef 參數標記，讀寫轉接到呼叫端 Ref。"""

    __slots__ = ("ref",)

    def __init__(self, ref):
        self.ref = ref


# ================================================================ 內建函數
_BUILTINS = {}


def _builtin(*names):
    def deco(fn):
        for name in names:
            _BUILTINS[name.lower()] = fn
        return fn
    return deco


def _num(refs, i, line, default=0):
    value = _arg(refs, i, default)
    return to_number(value, line)


def _int(refs, i, line, default=0):
    # Step14E：命令整數參數（座標/次數）轉 Long 用銀行家捨入，
    # 與 CInt 一致；原 int() 截斷使 MoveTo sin/cos 浮點座標
    # （OnScriptExit.Q:5-6、鼠標熱鍵.Q:6-8）系統性偏小 1。
    return _bankers_int(_arg(refs, i, default), line)


def _str(refs, i, line, default=""):
    value = _arg(refs, i, default)
    return "" if value is EMPTY else to_string(value, line)


# STRING 61933：原版 VBSCall 命令的參數提示文字（逐字抄錄）；
# STRING 61985「調用參數和類型：」為其標題。參數不足時附上提示，
# 使用者看到的文字與原版一致，不再露出 command.ini 內部檔名。
_CALL_PARAM_HINTS = {
    "RunApp": "RunApp:運行一個外部程式(程式路徑：字串)",
    "GetCursorPos": "GetCursorPos:得到滑鼠當前位置"
                    "(輸出滑鼠x坐標的變數：整型變數,"
                    "輸出滑鼠y坐標的變數：整型變數)",
    "GetPixelColor": "GetPixelColor:得到指定點的顏色"
                     "(指定點的x坐標：整數,指定點的y坐標：整數)"
                     "返回值：用字串表示的顏色",
    "FindColor": "FindColor:在螢幕區域裡查找顏色"
                 "(區域左邊：整數,區域上邊：整數,區域右邊：整數,"
                 "區域下邊：整數,顏色：字串,輸出找到的x坐標：整型變數,"
                 "輸出找到的y坐標：整型變數)",
    "FindCenterColor": "FindCenterColor:在區域裡從中間開始找顏色"
                       "(區域左邊：整數,區域上邊：整數,區域右邊：整數,"
                       "區域下邊：整數,顏色：字串,"
                       "輸出找到的x坐標：整型變數,"
                       "輸出找到的y坐標：整型變數)",
    "FindColorEx": "FindColorEx:在螢幕區域裡模糊查找顏色"
                   "(區域左邊：整數,區域上邊：整數,區域右邊：整數,"
                   "區域下邊：整數,顏色：字串,"
                   "整數：0-從左上往右下;1-從中心找;2-從右下往左上,"
                   "相似度：0.3到1之間，1為精確匹配,"
                   "輸出找到的x坐標：整型變數,"
                   "輸出找到的y坐標：整型變數)",
    "ReadMemory": "ReadMemory:讀取記憶體位址"
                  "(記憶體位址：整數（16進制）,"
                  "類型：0-位元組 1-整數 2-長整數,"
                  "輸出值-所讀取的內容：長整型變數)",
    "FindPic": "FindPic:在螢幕區域裡查找圖形"
               "(區域左邊：整數,區域上邊：整數,區域右邊：整數,"
               "區域下邊：整數,圖片路徑：字串,"
               "相似度：0.5到1之間，1為最相似,"
               "輸出找到的x坐標：整型變數,輸出找到的y坐標：整型變數)",
    "FindPicEx": "FindPicEx:在螢幕區域裡查找含透明色的圖形"
                 "(區域左邊：整數,區域上邊：整數,區域右邊：整數,"
                 "區域下邊：整數,圖片路徑：字串,"
                 "相似度：0.5到1之間，1為最相似,"
                 "透明色：字串，空串表示不使用透明色,"
                 "輸出找到的x坐標：整型變數,"
                 "輸出找到的y坐標：整型變數)",
    "GetCursorShape": "GetCursorShape:得到當前滑鼠形狀"
                      "(保留參數，目前請用0：整數)"
                      "返回值：用整數表示的當前滑鼠形狀特徵",
}


def _require(refs, count, name, line):
    # command.ini 格式列出的必填參數缺失時明確報錯（原版會語法/運行錯誤），
    # 不再以 0/空字串默默代入，避免腳本寫錯卻看似正常執行。
    if len(refs) < count or any(r is None for r in refs[:count]):
        message = "%s 需要 %d 個參數" % (name, count)
        hint = _CALL_PARAM_HINTS.get(name)
        if hint:
            message += "\n\n調用參數和類型：\n" + hint
        raise QMError(message, line)


# ---- 數學
@_builtin("Abs")
def _b_abs(eng, refs, line):
    return abs(_num(refs, 0, line))


@_builtin("Atn")
def _b_atn(eng, refs, line):
    return math.atan(_num(refs, 0, line))


@_builtin("Cos")
def _b_cos(eng, refs, line):
    return math.cos(_num(refs, 0, line))


@_builtin("Sin")
def _b_sin(eng, refs, line):
    return math.sin(_num(refs, 0, line))


@_builtin("Tan")
def _b_tan(eng, refs, line):
    return math.tan(_num(refs, 0, line))


@_builtin("Exp")
def _b_exp(eng, refs, line):
    try:
        return math.exp(_num(refs, 0, line))
    except OverflowError:
        raise QMError("Exp 溢位：結果超出 Double 範圍", line)


@_builtin("Log")
def _b_log(eng, refs, line):
    value = _num(refs, 0, line)
    if value <= 0:
        raise QMError("Log 參數必須大於 0", line)
    return math.log(value)


@_builtin("Sqr")
def _b_sqr(eng, refs, line):
    value = _num(refs, 0, line)
    if value < 0:
        raise QMError("Sqr 參數不可為負數", line)
    return math.sqrt(value)


@_builtin("Sgn")
def _b_sgn(eng, refs, line):
    value = _num(refs, 0, line)
    return (value > 0) - (value < 0)


@_builtin("Int")
def _b_int(eng, refs, line):
    return math.floor(_num(refs, 0, line))


@_builtin("Fix")
def _b_fix(eng, refs, line):
    return math.trunc(_num(refs, 0, line))


@_builtin("Round")
def _b_round(eng, refs, line):
    return round(_num(refs, 0, line), _int(refs, 1, line, 0))


@_builtin("Rnd")
def _b_rnd(eng, refs, line):
    if refs and refs[0] is not None:
        n = _num(refs, 0, line)
        if n < 0:
            eng._rnd_state.seed(int(n))
        elif n == 0:
            return getattr(eng, "_last_rnd", 0.0)
    eng._last_rnd = eng._rnd_state.random()
    return eng._last_rnd


@_builtin("Randomize")
def _b_randomize(eng, refs, line):
    if refs and refs[0] is not None:
        eng._rnd_state.seed(int(_num(refs, 0, line)))
    else:
        eng._rnd_state.seed()
    return EMPTY


# ---- 字串
@_builtin("AscW")
def _b_ascw(eng, refs, line):
    s = _str(refs, 0, line)
    if not s:
        raise QMError("AscW 參數不可為空字串", line)
    return ord(s[0])


@_builtin("Asc")
def _b_asc(eng, refs, line):
    s = _str(refs, 0, line)
    if not s:
        raise QMError("Asc 參數不可為空字串", line)
    ch = s[0]
    if ord(ch) < 128:
        return ord(ch)
    # VBScript Asc 回系統 ANSI 碼：雙位元組字回有號 16 位元碼。
    # 證據 lib/算法.qml:57「漢字編碼=65536+Asc(單個漢字)」落在
    # 45217~65535、:534-541 Asc 碼在 -20319~-10247 且 Chr(漢字碼) 還原，
    # 即 GB2312/GBK 碼（推定原版簡體 ANSI 碼頁；GBK 無此字時退 Big5）。
    for enc in ("gbk", "big5"):
        try:
            raw = ch.encode(enc)
        except UnicodeEncodeError:
            continue
        if len(raw) == 2:
            return int.from_bytes(raw, "big", signed=True)
        return raw[0]
    return ord(ch)


@_builtin("Chr")
def _b_chr(eng, refs, line):
    code = _bankers_int(_arg(refs, 0), line)
    if 0 <= code <= 255:
        return chr(code)
    # 雙位元組碼：負值（Asc 回傳形式）或 0x8000~0xFFFF 無號形式，
    # 證據 lib/算法.qml:537,541 Chr(漢字碼) 還原符號/漢字。
    if -32768 <= code < 0 or 0x8000 <= code <= 0xFFFF:
        raw = (code & 0xFFFF).to_bytes(2, "big")
        for enc in ("gbk", "big5"):
            try:
                return raw.decode(enc)
            except UnicodeDecodeError:
                continue
    raise QMError("Chr 參數須為 0~255 或雙位元組碼：%d" % code, line)


@_builtin("ChrW")
def _b_chrw(eng, refs, line):
    code = _bankers_int(_arg(refs, 0), line)
    if not 0 <= code <= 65535:
        raise QMError("ChrW 參數須為 0~65535：%d" % code, line)
    return chr(code)


@_builtin("Hex")
def _b_hex(eng, refs, line):
    return "%X" % (_bankers_int(_arg(refs, 0), line) & 0xFFFFFFFF)


@_builtin("Oct")
def _b_oct(eng, refs, line):
    return "%o" % (_bankers_int(_arg(refs, 0), line) & 0xFFFFFFFF)


@_builtin("Len")
def _b_len(eng, refs, line):
    value = _arg(refs, 0)
    if value is EMPTY or value is NULL:
        return 0
    return len(to_string(value, line))


# 清單7：VBScript Byte 版字串函數（command.xml 字符串函數章節
# 同族；原未實作報「未定義的函數」）。字串以 UTF-16LE 位元組
# 計：LenB("abc")=6、LeftB("abc",2)="a"、InStrB 回位元組位置。
def _utf16_bytes(s):
    return s.encode("utf-16-le", "surrogatepass")


def _from_utf16_bytes(raw):
    if len(raw) % 2:
        raw = raw + b"\x00"
    return raw.decode("utf-16-le", "surrogatepass")


@_builtin("LenB")
def _b_lenb(eng, refs, line):
    value = _arg(refs, 0)
    if value is EMPTY or value is NULL:
        return 0
    if isinstance(value, (bytes, bytearray)):
        return len(value)  # 清單8：responseBody 等 bytes 的位元組數
    return len(_utf16_bytes(to_string(value, line)))


@_builtin("LeftB")
def _b_leftb(eng, refs, line):
    count = _bankers_int(_arg(refs, 1), line)
    if count < 0:
        raise QMError("LeftB 長度不可為負數", line)
    return _from_utf16_bytes(_utf16_bytes(_str(refs, 0, line))[:count])


@_builtin("RightB")
def _b_rightb(eng, refs, line):
    count = _bankers_int(_arg(refs, 1), line)
    if count < 0:
        raise QMError("RightB 長度不可為負數", line)
    raw = _utf16_bytes(_str(refs, 0, line))
    return _from_utf16_bytes(raw[-count:]) if count > 0 else ""


@_builtin("MidB")
def _b_midb(eng, refs, line):
    raw = _utf16_bytes(_str(refs, 0, line))
    start_num = _bankers_int(_arg(refs, 1), line)
    if start_num < 1:
        raise QMError("MidB 起始位置須大於等於 1", line)
    start = start_num - 1
    if len(refs) > 2 and refs[2] is not None:
        length = _bankers_int(_arg(refs, 2), line)
        if length < 0:
            raise QMError("MidB 長度不可為負數", line)
        return _from_utf16_bytes(raw[start:start + length])
    return _from_utf16_bytes(raw[start:])


@_builtin("InStrB")
def _b_instrb(eng, refs, line):
    vals = _vals(refs)
    if len(vals) >= 3 and isinstance(vals[0], (int, float, bool)):
        # 清單15A：InStr(True,...) 原 int(True)=1 當起始位置 1；
        # VBScript True=-1，起始位置須 >=1 應報錯（同 Mid/Left）。
        start = _bankers_int(vals[0], line) - 1
        hay, needle = to_string(vals[1], line), to_string(vals[2], line)
    else:
        start = 0
        hay, needle = _str(refs, 0, line), _str(refs, 1, line)
    raw_hay, raw_needle = _utf16_bytes(hay), _utf16_bytes(needle)
    if not raw_needle:
        return start + 1
    idx = raw_hay.find(raw_needle, max(0, start))
    return idx + 1 if idx >= 0 else 0


@_builtin("AscB")
def _b_ascb(eng, refs, line):
    s = _str(refs, 0, line)
    if not s:
        raise QMError("AscB 參數不可為空字串", line)
    return _utf16_bytes(s)[0]


@_builtin("ChrB")
def _b_chrb(eng, refs, line):
    code = _bankers_int(_arg(refs, 0), line)
    if not 0 <= code <= 255:
        raise QMError("ChrB 參數須為 0~255：%d" % code, line)
    return chr(code)


@_builtin("Left")
def _b_left(eng, refs, line):
    count = _bankers_int(_arg(refs, 1), line)
    if count < 0:
        raise QMError("Left 長度不可為負數", line)
    return _str(refs, 0, line)[:count]


@_builtin("Right")
def _b_right(eng, refs, line):
    s = _str(refs, 0, line)
    count = _bankers_int(_arg(refs, 1), line)
    if count < 0:
        raise QMError("Right 長度不可為負數", line)
    return s[-count:] if count > 0 else ""


@_builtin("Mid")
def _b_mid(eng, refs, line):
    s = _str(refs, 0, line)
    start_num = _bankers_int(_arg(refs, 1), line)
    if start_num < 1:
        raise QMError("Mid 起始位置須大於等於 1", line)
    start = start_num - 1
    if len(refs) > 2 and refs[2] is not None:
        length = _bankers_int(_arg(refs, 2), line)
        if length < 0:
            raise QMError("Mid 長度不可為負數", line)
        return s[start:start + length]
    return s[start:]


@_builtin("InStr")
def _b_instr(eng, refs, line):
    vals = _vals(refs)
    if len(vals) >= 3 and isinstance(vals[0], (int, float, bool)):
        # 清單15A：InStr(True,...) 原 int(True)=1 當起始位置 1；
        # VBScript True=-1，起始位置須 >=1 應報錯（同 Mid/Left）。
        start = _bankers_int(vals[0], line) - 1
        hay, needle = to_string(vals[1], line), to_string(vals[2], line)
        compare = int(to_number(vals[3], line)) if len(vals) > 3 else -1
    else:
        start = 0
        hay = _str(refs, 0, line)
        needle = _str(refs, 1, line)
        compare = _int(refs, 2, line, -1)
    if compare not in (-1, 0, 1):
        # 清單14C：InStr compare 只收 -1/0/1（vbUseCompareOption/
        # vbBinaryCompare/vbTextCompare），原其他值默默當二進位
        # （比照清單8 StrComp，推定 Err 5 形式）
        raise QMError("InStr 比較模式須為 -1、0 或 1", line)
    if compare == -1:
        compare = 1 if getattr(eng, "_compare_text", False) else 0
    if compare == 1:
        hay, needle = hay.lower(), needle.lower()
    if start < 0:
        # 清單8：InStr start 須 >=1（VBScript 無效呼叫 Err 5）；
        # 原 max(0,start) 默默當 1。
        raise QMError("InStr 起始位置須大於等於 1", line)
    if needle == "":
        return start + 1
    idx = hay.find(needle, start)
    return idx + 1 if idx >= 0 else 0


@_builtin("InStrRev")
def _b_instrrev(eng, refs, line):
    hay, needle = _str(refs, 0, line), _str(refs, 1, line)
    start = _int(refs, 2, line, -1)
    compare = _int(refs, 3, line, -1)
    if compare not in (-1, 0, 1):
        # 清單14C：同 InStr，compare 越界原默默當二進位
        raise QMError("InStrRev 比較模式須為 -1、0 或 1", line)
    if compare == -1:
        compare = 1 if getattr(eng, "_compare_text", False) else 0
    if compare == 1:
        hay, needle = hay.lower(), needle.lower()
    if start == 0 or start < -1:
        # 清單8：InStrRev start 為 -1（由尾端）或 >=1；0/其他負值
        # 為無效呼叫（原默默當由尾端）。
        raise QMError("InStrRev 起始位置須為 -1 或大於等於 1", line)
    if start > 0:
        hay = hay[:start + len(needle) - 1]
    idx = hay.rfind(needle)
    return idx + 1 if idx >= 0 else 0


@_builtin("LCase")
def _b_lcase(eng, refs, line):
    return _str(refs, 0, line).lower()


@_builtin("UCase")
def _b_ucase(eng, refs, line):
    return _str(refs, 0, line).upper()


@_builtin("Trim")
def _b_trim(eng, refs, line):
    return _str(refs, 0, line).strip(" ")


@_builtin("LTrim")
def _b_ltrim(eng, refs, line):
    return _str(refs, 0, line).lstrip(" ")


@_builtin("RTrim")
def _b_rtrim(eng, refs, line):
    return _str(refs, 0, line).rstrip(" ")


@_builtin("Space")
def _b_space(eng, refs, line):
    count = _int(refs, 0, line)
    if count < 0:
        raise QMError("Space 長度不可為負數", line)
    return " " * count


@_builtin("String")
def _b_string(eng, refs, line):
    count = _int(refs, 0, line)
    if count < 0:
        raise QMError("String 長度不可為負數", line)
    value = _arg(refs, 1)
    if isinstance(value, (int, float, bool)):
        code = _bankers_int(value, line)
        if not 0 <= code <= 65535:
            # 清單15A：String(3,True) 原 chr(-1) 洩漏 Python ValueError
            raise QMError("String 字元碼須為 0~65535", line)
        ch = chr(code)
    else:
        ch = to_string(value, line)[:1] or " "
    return ch * count


@_builtin("StrReverse")
def _b_strreverse(eng, refs, line):
    return _str(refs, 0, line)[::-1]


@_builtin("Replace")
def _b_replace(eng, refs, line):
    s, find, repl = _str(refs, 0, line), _str(refs, 1, line), _str(refs, 2, line)
    start = _int(refs, 3, line, 1)
    count = _int(refs, 4, line, -1)
    compare = _int(refs, 5, line, 0)
    # 清單14C：Replace start 須 >=1（0/負原默默當 1；start 越界
    # 回空字串為既有行為不變）、count 須 -1 或 >=0（其他負值原
    # 默默當全部取代）、compare 只收 -1/0/1（原越界默默二進位）
    if start < 1:
        raise QMError("Replace 起始位置須大於等於 1", line)
    if count < -1:
        raise QMError("Replace 取代次數須為 -1 或大於等於 0", line)
    if compare not in (-1, 0, 1):
        raise QMError("Replace 比較模式須為 -1、0 或 1", line)
    if compare == -1:
        compare = 1 if getattr(eng, "_compare_text", False) else 0
    if start > 1:
        s = s[start - 1:]
    if find == "":
        return s
    if compare == 1:
        pattern = re.compile(re.escape(find), re.IGNORECASE)
        return pattern.sub(lambda m: repl, s, count=0 if count < 0 else count)
    return s.replace(find, repl, -1 if count < 0 else count)


@_builtin("StrComp")
def _b_strcomp(eng, refs, line):
    a, b = _str(refs, 0, line), _str(refs, 1, line)
    compare = _int(refs, 2, line, -1)
    if compare == -1:
        compare = 1 if getattr(eng, "_compare_text", False) else 0
    if compare not in (0, 1):
        # 清單8：StrComp compare 只收 vbBinaryCompare/vbTextCompare；
        # 其他值（如 vbDatabaseCompare=2）原默默當二進位（推定 Err 5）。
        raise QMError("StrComp 比較模式須為 0 或 1", line)
    if compare == 1:
        a, b = a.lower(), b.lower()
    return (a > b) - (a < b)


@_builtin("Join")
def _b_join(eng, refs, line):
    arr = _arg(refs, 0)
    if not isinstance(arr, list):
        raise QMError("Join 第一個參數必須是陣列", line)
    delim = _str(refs, 1, line, " ")
    return delim.join("" if v is EMPTY or v is NULL
                      else to_string(v, line) for v in arr)


# ---- 陣列
@_builtin("Array")
def _b_array(eng, refs, line):
    return [r.value if r is not None else EMPTY for r in refs]


@_builtin("Split")
def _b_split(eng, refs, line):
    # VBScript Split(expression[, delimiter[, count[, compare]]])；
    # 原實作忽略第 4 參數 compare（1=vbTextCompare 不分大小寫）
    s = _str(refs, 0, line)
    delim = _str(refs, 1, line, " ")
    limit = _int(refs, 2, line, -1)
    compare = _int(refs, 3, line, 0)
    # 清單14C：Split count 須 -1 或 >=0（<-1 原默默當全切；
    # count=0 回空陣列為既有行為）、compare 只收 -1/0/1
    if limit < -1:
        raise QMError("Split 切割數量須為 -1 或大於等於 0", line)
    if compare not in (-1, 0, 1):
        raise QMError("Split 比較模式須為 -1、0 或 1", line)
    if compare == -1:
        compare = 1 if getattr(eng, "_compare_text", False) else 0
    if limit == 0:
        # Step15D：VBScript Split count=0 回空陣列（原忽略當全切）
        return []
    if s == "":
        return []
    if delim == "":
        return [s]
    if compare == 1:
        parts = re.split(re.escape(delim), s, flags=re.IGNORECASE)
        if limit > 0 and len(parts) > limit:
            # 尾段須保留原文分隔符大小寫，改以 finditer 定位切點
            cuts = [m.end() for m in
                    re.finditer(re.escape(delim), s, re.IGNORECASE)]
            parts = parts[:limit - 1] + [s[cuts[limit - 2]:]] \
                if limit > 1 else [s]
        return parts
    parts = s.split(delim)
    if limit > 0 and len(parts) > limit:
        parts = parts[:limit - 1] + [delim.join(parts[limit - 1:])]
    return parts


@_builtin("Filter")
def _b_filter(eng, refs, line):
    arr = _arg(refs, 0)
    if not isinstance(arr, list):
        raise QMError("Filter 第一個參數必須是陣列", line)
    match = _str(refs, 1, line)
    include = truthy(_arg(refs, 2, True), line)
    compare = _int(refs, 3, line, 0)
    # 清單14C：Filter compare 只收 -1/0/1，原越界默默當二進位
    if compare not in (-1, 0, 1):
        raise QMError("Filter 比較模式須為 -1、0 或 1", line)
    if compare == -1:
        compare = 1 if getattr(eng, "_compare_text", False) else 0
    out = []
    for v in arr:
        text = to_string(v, line)
        found = match.lower() in text.lower() if compare == 1 else match in text
        if found == include:
            out.append(v)
    return out


@_builtin("UBound")
def _b_ubound(eng, refs, line):
    if isinstance(_arg(refs, 0), _ErasedArray):
        raise QMError("陣列索引超出範圍：陣列已 Erase 釋放", line)
    arr = _arg(refs, 0)
    if not isinstance(arr, list):
        raise QMError("UBound 參數必須是陣列", line)
    dim = _int(refs, 1, line, 1)
    if dim < 1:
        # 清單14C：維度須 >=1，原 0/負維度默默回第一維上界
        raise QMError("UBound 維度須大於等於 1", line)
    cur = arr
    for _ in range(dim - 1):
        if not cur or not isinstance(cur[0], list):
            raise QMError("陣列維度不存在", line)
        cur = cur[0]
    return len(cur) - 1


@_builtin("LBound")
def _b_lbound(eng, refs, line):
    # 清單8：LBound 維度不存在/Erase 後應報錯同 UBound；
    # 原不驗維度一律回 0。
    if isinstance(_arg(refs, 0), _ErasedArray):
        raise QMError("陣列索引超出範圍：陣列已 Erase 釋放", line)
    arr = _arg(refs, 0)
    if not isinstance(arr, list):
        raise QMError("LBound 參數必須是陣列", line)
    dim = _int(refs, 1, line, 1)
    if dim < 1:
        # 清單14C：同 UBound，維度 0/負原默默回 0
        raise QMError("LBound 維度須大於等於 1", line)
    cur = arr
    for _ in range(dim - 1):
        if not cur or not isinstance(cur[0], list):
            raise QMError("陣列維度不存在", line)
        cur = cur[0]
    return 0


@_builtin("IsArray")
def _b_isarray(eng, refs, line):
    value = _arg(refs, 0)
    # 清單15A：Erase 後動態陣列 IsArray 原回 False；VBScript Erase
    # 釋放元素但變數仍為陣列（IsEmpty=False、UBound 報錯，語法
    # 支援度 Erase 動態列），IsArray 應為 True。
    return isinstance(value, list)


# ---- 型別轉換與判斷
@_builtin("CBool")
def _b_cbool(eng, refs, line):
    if isinstance(_arg(refs, 0), str) and _arg(refs, 0).strip() == "":
        # 清單8：CBool("") 為型別不符 Err 13；原 truthy 回 False。
        raise QMError("型別不符：空字串不可轉成布林", line)
    if _arg(refs, 0) is NULL:
        raise QMError("型別不符：Null 不可轉成布林（Invalid use of Null）",
                      line)
    return truthy(_arg(refs, 0), line)


@_builtin("CByte")
def _b_cbyte(eng, refs, line):
    value = _bankers_int(_arg(refs, 0), line)
    if not 0 <= value <= 255:
        raise QMError("CByte 超出範圍 0~255", line)
    return _TypedInt(value, 17, "Byte")


@_builtin("CInt")
def _b_cint(eng, refs, line):
    value = _bankers_int(_arg(refs, 0), line)
    if not -32768 <= value <= 32767:
        raise QMError("CInt 溢位：超出 -32768~32767", line)
    return _TypedInt(value, 2, "Integer")


@_builtin("CLng")
def _b_clng(eng, refs, line):
    value = _bankers_int(_arg(refs, 0), line)
    if not -2147483648 <= value <= 2147483647:
        raise QMError("CLng 溢位：超出 Long 範圍", line)
    return _TypedInt(value, 3, "Long")


@_builtin("CSng")
def _b_csng(eng, refs, line):
    value = float(_num(refs, 0, line))
    if abs(value) > 3.4028235e38:
        raise QMError("CSng 溢位：超出 Single 範圍", line)
    return _TypedFloat(struct.unpack("f", struct.pack("f", value))[0],
                       4, "Single")


@_builtin("CDbl")
def _b_cdbl(eng, refs, line):
    return _TypedFloat(float(_num(refs, 0, line)), 5, "Double")


@_builtin("CCur")
def _b_ccur(eng, refs, line):
    # 清單8：CCur 與 CDbl 分開，保留 Currency 子型別（VarType 6）；
    # 原共用回 Double，VarType(CCur(1)) 誤回 5。
    # 清單14C：Currency 為定點型，小數固定 4 位（VBScript 語意，
    # command.xml 僅列 CCur 名，推定）；原 CCur(1.23456) 保留
    # 5 位小數，與 Currency 子型別不符
    return _TypedFloat(round(float(_num(refs, 0, line)), 4), 6,
                       "Currency")


@_builtin("CStr")
def _b_cstr(eng, refs, line):
    value = _arg(refs, 0)
    return "" if value is EMPTY else to_string(value, line)


@_builtin("CDate")
def _b_cdate(eng, refs, line):
    return _parse_date(_arg(refs, 0), line)


@_builtin("RGB")
def _b_rgb(eng, refs, line):
    # VBScript RGB：份量大於 255 以 255 計（原實作 &0xFF 會繞回，
    # RGB(300,0,0) 誤得 44 而非 255）；小於 0 以 0 計
    r = max(0, min(255, _int(refs, 0, line)))
    g = max(0, min(255, _int(refs, 1, line)))
    b = max(0, min(255, _int(refs, 2, line)))
    return r + g * 256 + b * 65536


@_builtin("IsEmpty")
def _b_isempty(eng, refs, line):
    return _arg(refs, 0) is EMPTY or _arg(refs, 0) is MISSING


@_builtin("IsNull")
def _b_isnull(eng, refs, line):
    return _arg(refs, 0) is NULL


@_builtin("IsNumeric")
def _b_isnumeric(eng, refs, line):
    value = _arg(refs, 0)
    if isinstance(value, bool):
        return False
    if isinstance(value, (datetime.datetime, datetime.date)):
        # 清單8：IsNumeric(Date)=False（日期 Variant 非數字）；
        # 原 to_number(日期序號) 成功誤回 True。
        return False
    if isinstance(value, (int, float)):
        return True
    try:
        to_number(value, line)
        return True
    except QMError:
        return False


@_builtin("IsDate")
def _b_isdate(eng, refs, line):
    value = _arg(refs, 0)
    if isinstance(value, (datetime.datetime, datetime.date)):
        return True
    if not isinstance(value, str):
        # 清單8：IsDate(數字/布林/Empty/Null)=False；原 _parse_date
        # 把數字當日期序號誤回 True（CDate(序號) 本身仍支援）。
        return False
    try:
        _parse_date(value, line)
        return True
    except QMError:
        return False


@_builtin("IsObject")
def _b_isobject(eng, refs, line):
    # Step15D：VBScript IsObject(Nothing)=True（Nothing 為物件參照）
    value = _arg(refs, 0)
    return value is None or isinstance(value, QMObject)


@_builtin("IsMissing")
def _b_ismissing(eng, refs, line):
    return _arg(refs, 0) is MISSING


@_builtin("TypeName")
def _b_typename(eng, refs, line):
    value = _arg(refs, 0)
    if value is MISSING:
        # 清單15A：TypeName(缺省 Optional) 原外洩內部類名 _Missing；
        # VBScript 缺省參數為 Error 子型別（推定標準語意）。
        return "Error"
    if value is EMPTY:
        return "Empty"
    if value is NULL:
        return "Null"
    if value is None:
        return "Nothing"
    if isinstance(value, bool):
        return "Boolean"
    if hasattr(value, "qm_typename"):
        return value.qm_typename
    if isinstance(value, int):
        return "Long"
    if isinstance(value, float):
        return "Double"
    if isinstance(value, str):
        return "String"
    if isinstance(value, list):
        return "Variant()"
    if isinstance(value, datetime.datetime):
        return "Date"
    if isinstance(value, _ClassInstance):
        return value.class_name
    if isinstance(value, QMObject):
        # Step14E：回原版型別名（FileSystemObject/Application…），
        # 不外洩 _FSO 等內部類名（全面測試.Q:508 型別判斷）。
        return value.qm_type_name
    return type(value).__name__


@_builtin("VarType")
def _b_vartype(eng, refs, line):
    value = _arg(refs, 0)
    if value is MISSING:
        return 10       # vbError（清單15A，同 TypeName 缺省參數）
    if value is EMPTY:
        return 0
    if value is NULL:
        return 1
    if value is None:
        return 9        # Step15D：VarType(Nothing)=vbObject，原回 12
    if isinstance(value, bool):
        return 11
    if hasattr(value, "qm_vartype"):
        return value.qm_vartype
    if isinstance(value, int):
        return 3
    if isinstance(value, float):
        return 5
    if isinstance(value, str):
        return 8
    if isinstance(value, list):
        return 8192 + 12
    if isinstance(value, datetime.datetime):
        return 7
    if isinstance(value, QMObject):
        return 9
    return 12


# ---- 日期時間
@_builtin("Now")
def _b_now(eng, refs, line):
    return datetime.datetime.now().replace(microsecond=0)


@_builtin("Date")
def _b_date(eng, refs, line):
    today = datetime.date.today()
    return datetime.datetime(today.year, today.month, today.day)


@_builtin("Time")
def _b_time(eng, refs, line):
    now = datetime.datetime.now()
    return datetime.datetime(1899, 12, 30, now.hour, now.minute, now.second)


@_builtin("Timer")
def _b_timer(eng, refs, line):
    now = datetime.datetime.now()
    return now.hour * 3600 + now.minute * 60 + now.second + \
        now.microsecond / 1e6


@_builtin("Year")
def _b_year(eng, refs, line):
    return _parse_date(_arg(refs, 0), line).year


@_builtin("Month")
def _b_month(eng, refs, line):
    return _parse_date(_arg(refs, 0), line).month


@_builtin("Day")
def _b_day(eng, refs, line):
    return _parse_date(_arg(refs, 0), line).day


@_builtin("Hour")
def _b_hour(eng, refs, line):
    return _parse_date(_arg(refs, 0), line).hour


@_builtin("Minute")
def _b_minute(eng, refs, line):
    return _parse_date(_arg(refs, 0), line).minute


@_builtin("Second")
def _b_second(eng, refs, line):
    return _parse_date(_arg(refs, 0), line).second


@_builtin("Weekday")
def _b_weekday(eng, refs, line):
    dt = _parse_date(_arg(refs, 0), line)
    first = _int(refs, 1, line, 1) or 1
    if not 1 <= first <= 7:
        # 清單14C：Weekday firstdayofweek 只收 0~7（0=系統預設
        # 星期日），原 8 以上默默以 %7 繞回（比照 DatePart 驗證）
        raise QMError("Weekday firstdayofweek 須為 0~7", line)
    # Python weekday: Mon=0..Sun=6；VB: Sun=1..Sat=7
    vb = (dt.weekday() + 1) % 7 + 1
    return (vb - first) % 7 + 1


@_builtin("DateSerial")
def _b_dateserial(eng, refs, line):
    # VBScript：月/日溢位自動進位（月13=隔年1月、日0=上月最後一天）
    year = _bankers_int(_arg(refs, 0), line)
    month = _bankers_int(_arg(refs, 1), line)
    day = _bankers_int(_arg(refs, 2), line)
    if 0 <= year <= 29:
        # 清單8：VBScript DateSerial 兩位年 0-29=2000-2029、
        # 30-99=1930-1999；原一律 +1900，DateSerial(29,1,1) 誤得 1929。
        year += 2000
    elif 30 <= year <= 99:
        year += 1900
    total_months = year * 12 + (month - 1)
    y, m = divmod(total_months, 12)
    try:
        return datetime.datetime(y, m + 1, 1) + \
            datetime.timedelta(days=day - 1)
    except (ValueError, OverflowError):
        raise QMError("DateSerial 日期超出可表示範圍：%d,%d,%d"
                      % (year, month, day), line)


@_builtin("TimeSerial")
def _b_timeserial(eng, refs, line):
    # VBScript：時/分/秒溢位自動進位
    seconds = (_bankers_int(_arg(refs, 0), line) * 3600 +
               _bankers_int(_arg(refs, 1), line) * 60 +
               _bankers_int(_arg(refs, 2), line))
    try:
        return datetime.datetime(1899, 12, 30) + \
            datetime.timedelta(seconds=seconds)
    except OverflowError:
        raise QMError("TimeSerial 時間超出可表示範圍", line)


@_builtin("DateValue")
def _b_datevalue(eng, refs, line):
    dt = _parse_date(_arg(refs, 0), line)
    return datetime.datetime(dt.year, dt.month, dt.day)


@_builtin("TimeValue")
def _b_timevalue(eng, refs, line):
    dt = _parse_date(_arg(refs, 0), line)
    return datetime.datetime(1899, 12, 30, dt.hour, dt.minute, dt.second)


def _add_months(dt, months):
    month = dt.month - 1 + months
    year = dt.year + month // 12
    month = month % 12 + 1
    day = min(dt.day, [31, 29 if year % 4 == 0 and
                       (year % 100 != 0 or year % 400 == 0) else 28,
                       31, 30, 31, 30, 31, 31, 30, 31, 30, 31][month - 1])
    return dt.replace(year=year, month=month, day=day)


@_builtin("DateAdd")
def _b_dateadd(eng, refs, line):
    interval = _str(refs, 0, line).lower()
    number = _int(refs, 1, line)
    dt = _parse_date(_arg(refs, 2), line)
    try:
        return _dateadd_inner(interval, number, dt, line)
    except (OverflowError, ValueError):
        # 清單15A：DateAdd 溢位原洩漏 Python ValueError 英文例外
        raise QMError("DateAdd 日期超出可表示範圍", line)


def _dateadd_inner(interval, number, dt, line):
    if interval == "yyyy":
        return _add_months(dt, number * 12)
    if interval == "q":
        return _add_months(dt, number * 3)
    if interval == "m":
        return _add_months(dt, number)
    if interval in ("y", "d", "w"):
        return dt + datetime.timedelta(days=number)
    if interval == "ww":
        return dt + datetime.timedelta(weeks=number)
    if interval == "h":
        return dt + datetime.timedelta(hours=number)
    if interval == "n":
        return dt + datetime.timedelta(minutes=number)
    if interval == "s":
        return dt + datetime.timedelta(seconds=number)
    raise QMError("DateAdd 不認識的時間間隔：%s" % interval, line)


def _week_index(dt, firstday):
    """以 firstday（1=星期日…7=星期六）為週首的週序號（跨年連續）。"""
    start_py = (firstday + 5) % 7       # Python weekday：Mon=0..Sun=6
    ordinal = dt.toordinal()
    return (ordinal - (dt.weekday() - start_py) % 7) // 7


@_builtin("DateDiff")
def _b_datediff(eng, refs, line):
    # VBScript DateDiff(interval, date1, date2[, firstdayofweek[,
    # firstweekofyear]])；"ww" 計週界數而非滿 7 天，原實作忽略週參數
    interval = _str(refs, 0, line).lower()
    start = _parse_date(_arg(refs, 1), line)
    end = _parse_date(_arg(refs, 2), line)
    delta = end - start
    if interval == "yyyy":
        return end.year - start.year
    if interval == "q":
        return (end.year - start.year) * 4 + (end.month - 1) // 3 - \
            (start.month - 1) // 3
    if interval == "m":
        return (end.year - start.year) * 12 + end.month - start.month
    if interval in ("y", "d"):
        return delta.days
    if interval == "w":
        # Step16C：VBScript DateDiff "w"（Weekday）計完整週數，
        # "ww" 計週界數；原 "w" 同 "d" 回天數（推定 VBS 標準語意）。
        days = delta.days
        return days // 7 if days >= 0 else -((-days) // 7)
    if interval == "ww":
        first = _int(refs, 3, line, 1) or 1
        if not 1 <= first <= 7:
            raise QMError("DateDiff firstdayofweek 須為 0~7", line)
        firstweek = _int(refs, 4, line, 1)
        if not 0 <= firstweek <= 3:
            # 清單14C：DateDiff firstweekofyear 只收 0~3，原任意
            # 值默默忽略（比照 DatePart 驗證）
            raise QMError("DateDiff firstweekofyear 須為 0~3", line)
        return _week_index(end, first) - _week_index(start, first)
    if interval == "h":
        return int(delta.total_seconds() // 3600)
    if interval == "n":
        return int(delta.total_seconds() // 60)
    if interval == "s":
        return int(delta.total_seconds())
    raise QMError("DateDiff 不認識的時間間隔：%s" % interval, line)


@_builtin("DatePart")
def _b_datepart(eng, refs, line):
    # VBScript DatePart(interval, date[, firstdayofweek[,
    # firstweekofyear]])；原實作忽略週參數，"w"/"ww" 一律以星期日為週首
    interval = _str(refs, 0, line).lower()
    dt = _parse_date(_arg(refs, 1), line)
    first = _int(refs, 2, line, 1) or 1
    if not 1 <= first <= 7:
        raise QMError("DatePart firstdayofweek 須為 0~7", line)
    firstweek = _int(refs, 3, line, 1)
    if firstweek == 0:
        firstweek = 1                   # 系統預設推定同 vbFirstJan1
    if not 1 <= firstweek <= 3:
        raise QMError("DatePart firstweekofyear 須為 0~3", line)

    def week1_start(year):
        jan1 = datetime.date(year, 1, 1)
        # 該年第一個週首日（含 1/1 本身往前推的週首）
        start = jan1 - datetime.timedelta(
            days=(jan1.weekday() - (first + 5) % 7) % 7)
        if firstweek == 2 and (jan1 - start).days > 3:
            start += datetime.timedelta(days=7)   # 第一週須含至少 4 天
        elif firstweek == 3 and start < jan1:
            start += datetime.timedelta(days=7)   # 第一週須為完整一週
        return start

    def week_number():
        year = dt.year
        start = week1_start(year)
        if dt.date() < start:
            year -= 1
            start = week1_start(year)
        return (dt.date() - start).days // 7 + 1

    vb_weekday = (dt.weekday() + 1) % 7 + 1
    table = {"yyyy": dt.year, "q": (dt.month - 1) // 3 + 1, "m": dt.month,
             "d": dt.day, "y": dt.timetuple().tm_yday,
             "w": (vb_weekday - first) % 7 + 1,
             "ww": week_number(),
             "h": dt.hour, "n": dt.minute, "s": dt.second}
    if interval not in table:
        raise QMError("DatePart 不認識的時間間隔：%s" % interval, line)
    return table[interval]


@_builtin("MonthName")
def _b_monthname(eng, refs, line):
    # VBScript MonthName(month[, abbreviate])；中文縮寫即去「月」字
    names = ["一月", "二月", "三月", "四月", "五月", "六月",
             "七月", "八月", "九月", "十月", "十一月", "十二月"]
    idx = _int(refs, 0, line)
    if not 1 <= idx <= 12:
        raise QMError("MonthName 參數須為 1~12", line)
    name = names[idx - 1]
    if truthy(_arg(refs, 1, False), line):
        name = name[:-1]
    return name


@_builtin("WeekdayName")
def _b_weekdayname(eng, refs, line):
    # VBScript WeekdayName(weekday[, abbreviate[, firstdayofweek]])；
    # weekday 以 firstdayofweek（1=星期日…7=星期六，0=系統預設取星期日）
    # 為第 1 天。中文縮寫即去「星期」前綴。
    names = ["星期日", "星期一", "星期二", "星期三", "星期四", "星期五", "星期六"]
    idx = _int(refs, 0, line)
    if not 1 <= idx <= 7:
        raise QMError("WeekdayName 參數須為 1~7", line)
    first = _int(refs, 2, line, 1) or 1
    if not 1 <= first <= 7:
        raise QMError("WeekdayName firstdayofweek 須為 0~7", line)
    name = names[(first - 1 + idx - 1) % 7]
    if truthy(_arg(refs, 1, False), line):
        name = name[2:]
    return name


def _format_number(value, refs, line, percent=False, currency=False):
    """FormatNumber/Percent/Currency 共用：小數位/前導零/括號負數/分組。
    參數值 -1=True、0=False、-2=系統預設（推定：前導零開、括號關、分組開）。"""
    decimals = _int(refs, 1, line, -2)
    if decimals < -1 and decimals != -2:
        # 清單14C：FormatNumber/Percent/Currency 小數位只收
        # -1（系統預設）或 >=0，原 -5 等默默當預設 2 位
        raise QMError("小數位數須為 -1 或大於等於 0", line)
    if decimals < 0:
        decimals = 2
    leading = _int(refs, 2, line, -2)
    parens = _int(refs, 3, line, -2)
    group = _int(refs, 4, line, -2)
    # 清單15A：三態參數只收 -2 預設/-1 True/0 False（VBScript
    # vbUseDefault/vbTrue/vbFalse），原 2/5 等默默當某種開關。
    for _tri in (leading, parens, group):
        if _tri not in (-2, -1, 0):
            raise QMError("Format 前導零/括號負數/分組參數須為 "
                          "-2、-1 或 0", line)
    if percent:
        value = value * 100
    spec = "%s.%df" % ("," if group != 0 else "", decimals)
    text = format(abs(value), spec)
    if leading == 0 and text.startswith("0."):
        text = text[1:]
    if currency:
        text = "$" + text
    if percent:
        text += "%"
    if value < 0:
        text = "(%s)" % text if parens == -1 or parens == 1 \
            else "-" + text
    return text


@_builtin("FormatNumber")
def _b_formatnumber(eng, refs, line):
    return _format_number(_num(refs, 0, line), refs, line)


@_builtin("FormatPercent")
def _b_formatpercent(eng, refs, line):
    return _format_number(_num(refs, 0, line), refs, line, percent=True)


@_builtin("FormatCurrency")
def _b_formatcurrency(eng, refs, line):
    return _format_number(_num(refs, 0, line), refs, line, currency=True)


@_builtin("FormatDateTime")
def _b_formatdatetime(eng, refs, line):
    dt = _parse_date(_arg(refs, 0), line)
    fmt = _int(refs, 1, line, 0)
    if fmt == 1:
        return "%d年%d月%d日" % (dt.year, dt.month, dt.day)
    if fmt == 2:
        return "%d/%d/%d" % (dt.year, dt.month, dt.day)
    if fmt == 3:
        return "%d:%02d:%02d" % (dt.hour, dt.minute, dt.second)
    if fmt == 4:
        return "%d:%02d" % (dt.hour, dt.minute)
    if fmt == 0:
        return to_string(dt, line)
    # 清單8：FormatDateTime 格式只收 0-4（vbGeneralDate..vbShortTime）；
    # 其他值原默默當一般格式。
    raise QMError("FormatDateTime 格式參數須為 0~4", line)


# ---- 其他 VBS
@_builtin("MsgBox")
def _b_msgbox(eng, refs, line):
    _require(refs, 1, "MsgBox", line)
    text = _str(refs, 0, line)
    buttons = _int(refs, 1, line, 0)
    title = _str(refs, 2, line, "按鍵精靈")
    return eng._msgbox(text, title, buttons)


@_builtin("MessageBox")
def _b_messagebox(eng, refs, line):
    # 清單34C 定版（證實）：command.ini 格式僅 MessageBox {文字}
    # 1 參（MsgBox 才有樣式/標題）；Syntconv 關鍵字 MessageBox
    # type33 恆等規則；分派表 MessageNotify(I2 型別,LPSTR 文字)
    # 回傳 void，型別1 -> MessageBoxA(hwnd,文字,0x84b6b0,0x1040)
    # （0x503ed0；0x84b6b0 為全零空字串位址，標題為空，橋接層
    # 補預設標題；0x1040=MB_OK|MB_ICONINFORMATION|MB_SYSTEMMODAL），
    # QMRoutine 版 0x5020b0 走 AfxMessageBox(文字,0x1040,0)。
    # 範例全為 1 參（裸寫/括號/Call 三形）。多參改報參數過多
    # （_BUILTIN_MAX_ARGS=1），回傳 Empty（void，賦值形推定）。
    _require(refs, 1, "MessageBox", line)
    eng._msgbox(_str(refs, 0, line), "", 0x1040)
    return EMPTY


@_builtin("InputBox")
def _b_inputbox(eng, refs, line):
    return eng._inputbox(_str(refs, 0, line),
                         _str(refs, 1, line, "按鍵精靈"),
                         _str(refs, 2, line, ""))


@_builtin("CreateObject")
def _b_createobject(eng, refs, line):
    return eng._create_object(_str(refs, 0, line), line)


@_builtin("GetObject")
def _b_getobject(eng, refs, line):
    path = _arg(refs, 0, EMPTY)
    progid = _arg(refs, 1, EMPTY)
    if progid is not EMPTY:
        return eng._create_object(to_string(progid, line), line)
    text = "" if path is EMPTY else to_string(path, line)
    if "winmgmts" in text.lower():
        # Step14E：WMI moniker（全面測試.Q:109 GetObject("winmgmts:\\"
        # & strComputer & "\\root\\cimv2")、164 GetObject("WinMgmts:")）。
        # Windows 有 win32com 時用真 WMI；否則降級空集合服務，
        # For Each 無項目、腳本續行並在 TracePrint 明說（非真硬體資訊）。
        try:
            import win32com.client
            return _ComWrapper(win32com.client.GetObject(text))
        except Exception:
            eng._trace("GetObject WMI：此環境無 WMI，ExecQuery/InstancesOf "
                       "回傳空集合（降級）")
            return _WmiService()
    raise QMError("GetObject 僅支援指定 ProgID 或 winmgmts: 的用法", line)


@_builtin("Eval")
def _b_eval(eng, refs, line):
    parser = _Parser(_str(refs, 0, line))
    node = parser.parse_expr()
    return eng._eval(node)


@_builtin("Execute", "ExecuteGlobal")
def _b_execute(eng, refs, line):
    stmts = _Parser(_str(refs, 0, line)).parse_program()
    eng._register_procs(stmts)
    eng._exec_block(stmts)
    return EMPTY


class _ProcRef(QMObject):
    """GetRef("過程名") 回傳的可呼叫參照（VBScript 標準函數）。"""
    qm_type_name = "Object"

    def __init__(self, engine, name):
        self.engine = engine
        self.name = name

    def default_call(self, refs, line=0):
        return self.engine._call_proc(self.name.lower(), refs, line)

    def call_member(self, name, refs, line=0):
        return self.default_call(refs, line)


@_builtin("GetRef")
def _b_getref(eng, refs, line):
    # Step16C：command.xml VBS 函數章節 GetRef 原未實作。
    name = _str(refs, 0, line)
    if name.lower() not in eng.procs:
        raise QMError("GetRef 找不到過程：%s" % name, line)
    return _ProcRef(eng, name)


@_builtin("ScriptEngine")
def _b_scriptengine(eng, refs, line):
    return "VBScript"


@_builtin("ScriptEngineMajorVersion")
def _b_semajor(eng, refs, line):
    return 5


@_builtin("ScriptEngineMinorVersion")
def _b_seminor(eng, refs, line):
    return 8


@_builtin("ScriptEngineBuildVersion")
def _b_sebuild(eng, refs, line):
    return 0


class _Picture(QMObject):
    qm_type_name = "Picture"

    def __init__(self, path):
        self.path = path

    def get_member(self, name, line=0):
        if name.lower() in ("path", "filename"):
            return self.path
        return super().get_member(name, line)


@_builtin("LoadPicture")
def _b_loadpicture(eng, refs, line):
    # 清單15A：LoadPicture 原回傳路徑字串，Set p=LoadPicture(...)
    # 報「Set 需要物件」、檔案不存在也不報錯；VBScript 回傳
    # Picture 物件、檔案不存在為錯誤（推定錯誤形式）。
    path = _str(refs, 0, line)
    resolved = _resolve_win_path(path, getattr(eng, "base_dir", ""))
    if not os.path.isfile(resolved):
        raise QMError("LoadPicture 找不到圖片檔案：%s" % path, line)
    return _Picture(resolved)


class _XmlHttp(QMObject):
    """清單8：Microsoft.XMLHTTP / MSXML2.XMLHTTP 內建實作。

    證據：lib/網絡.qml 獲得網頁源文件（Open "Get"/Send/ResponseBody）、
    獲取網絡時間（Open "Put"/Send/ResponseText）。原 CreateObject
    報不支援，命令庫網絡函數整支不可用。以 urllib 同步實作
    Open/Send/Abort/setRequestHeader/getResponseHeader/
    getAllResponseHeaders 與 readyState/status/statusText/
    responseText/responseBody（非同步 async=True 降級同步，明標）。
    """
    qm_type_name = "XMLHTTPRequest"

    def __init__(self, engine=None):
        self.engine = engine
        self._method = ""
        self._url = ""
        self._headers = {}
        self._ready = 0
        self._status = 0
        self._status_text = ""
        self._body = b""
        self._resp_headers = {}

    def get_member(self, name, line=0):
        n = name.lower()
        if n == "readystate":
            return self._ready
        if n == "status":
            return self._status
        if n == "statustext":
            return self._status_text
        if n == "responsetext":
            return decode_text(self._body)
        if n == "responsebody":
            return self._body
        if n == "responsexml":
            return None
        return super().get_member(name, line)

    def call_member(self, name, refs, line=0):
        n = name.lower()
        vals = _vals(refs)
        if n == "open":
            self._method = to_string(vals[0], line).upper() \
                if vals else "GET"
            self._url = to_string(vals[1], line) if len(vals) > 1 else ""
            self._ready = 1
            self._status = 0
            self._body = b""
            self._resp_headers = {}
            return EMPTY
        if n == "setrequestheader":
            self._headers[to_string(vals[0], line)] = \
                to_string(vals[1], line)
            return EMPTY
        if n == "getresponseheader":
            key = to_string(vals[0], line).lower()
            return self._resp_headers.get(key, "")
        if n == "getallresponseheaders":
            return "\r\n".join("%s: %s" % kv
                                 for kv in self._resp_headers.items())
        if n == "abort":
            self._ready = 0
            return EMPTY
        if n == "send":
            if not self._url:
                raise QMError("XMLHTTP 尚未 Open", line)
            import urllib.request
            import urllib.error
            data = None
            if vals and vals[0] is not EMPTY:
                raw = vals[0]
                data = raw if isinstance(raw, (bytes, bytearray)) \
                    else to_string(raw, line).encode("utf-8")
            req = urllib.request.Request(
                self._url, data=data, method=self._method,
                headers=self._headers)
            try:
                with urllib.request.urlopen(req, timeout=15) as resp:
                    self._status = resp.status
                    self._status_text = resp.reason or ""
                    self._body = resp.read()
                    self._resp_headers = {
                        k.lower(): v for k, v in resp.headers.items()}
            except urllib.error.HTTPError as e:
                self._status = e.code
                self._status_text = e.reason or ""
                self._body = e.read() if hasattr(e, "read") else b""
                self._resp_headers = {
                    k.lower(): v for k, v in (e.headers or {}).items()}
            except Exception as e:
                raise QMError("XMLHTTP Send 失敗：%s" % e, line)
            self._ready = 4
            return EMPTY
        return super().call_member(name, refs, line)


class _CdoMessage(QMObject):
    """清單8：CDO.Message 降級物件（lib/網絡.qml 發送郵件）。

    屬性（From/To/Subject/TextBody/HTMLBody/Configuration）可存取，
    Send 明確報降級錯誤（無 SMTP 伺服器設定不假裝寄出）；
    原 CreateObject 直接報不支援，連屬性設定都走不到。
    """
    qm_type_name = "Message"

    def __init__(self):
        self.props = {}

    def get_member(self, name, line=0):
        n = name.lower()
        if n == "configuration":
            outer = self

            class _Cfg(QMObject):
                def call_member(self, m, refs, line=0):
                    if m.lower() == "fields":
                        outer.props.setdefault("fields", {})
                        return _CdoField(outer.props["fields"],
                                         to_string(_vals(refs)[0], line))
                    return super().call_member(m, refs, line)

                def get_member(self, m, line=0):
                    if m.lower() == "fields":
                        class _Fields(QMObject):
                            def call_member(self, mm, refs, line=0):
                                if mm.lower() == "update":
                                    return EMPTY
                                return super().call_member(mm, refs, line)

                            def default_call(self, refs, line=0):
                                outer.props.setdefault("fields", {})
                                return _CdoField(outer.props["fields"],
                                                 to_string(_vals(refs)[0],
                                                           line))
                        return _Fields()
                    return super().get_member(m, line)
            return _Cfg()
        if n in self.props:
            return self.props[n]
        return ""

    def set_member(self, name, value, line=0):
        self.props[name.lower()] = value

    def call_member(self, name, refs, line=0):
        n = name.lower()
        if n == "addattachment":
            self.props.setdefault("attachments", []).append(
                to_string(_vals(refs)[0], line))
            return EMPTY
        if n == "send":
            raise QMError("CDO.Message Send：此環境無 SMTP 伺服器"
                          "設定，無法寄出郵件（降級明說）", line)
        return super().call_member(name, refs, line)


class _CdoField(QMObject):
    def __init__(self, store, key):
        self.store = store
        self.key = key

    def get_member(self, name, line=0):
        if name.lower() == "value":
            return self.store.get(self.key, "")
        return super().get_member(name, line)

    def set_member(self, name, value, line=0):
        if name.lower() == "value":
            self.store[self.key] = value
            return
        super().set_member(name, value, line)


class _WmiService(QMObject):
    """WMI 降級服務：查詢回空集合（全面測試.Q:111-150/165）。"""
    qm_type_name = "SWbemServices"

    def call_member(self, name, refs, line=0):
        if name.lower() in ("execquery", "instancesof", "associators",
                            "references", "subclassesof"):
            coll = _Collection([])
            coll.qm_type_name = "SWbemObjectSet"
            return coll
        return super().call_member(name, refs, line)


class _ExcelWorkbook(QMObject):
    qm_type_name = "Workbook"

    def __init__(self, path=""):
        self.path = path
        self.props = {"name": os.path.basename(path) if path else "Book1"}

    def get_member(self, name, line=0):
        n = name.lower()
        if n in self.props:
            return self.props[n]
        if n == "worksheets":
            coll = _Collection([])
            coll.qm_type_name = "Sheets"
            return coll
        return EMPTY

    def set_member(self, name, value, line=0):
        self.props[name.lower()] = value

    def call_member(self, name, refs, line=0):
        if name.lower() in ("close", "save", "saveas", "activate"):
            return EMPTY
        return EMPTY


class _ExcelApp(QMObject):
    """Excel.Application 降級物件（全面測試.Q:507-508）。

    只保證 TypeName="Application" 與常見屬性/Workbooks/Quit 不報錯，
    讓腳本走進 Office 插件路徑；不做真試算表運算（明標降級）。
    """
    qm_type_name = "Application"

    def __init__(self, engine=None):
        self.engine = engine
        self.props = {"visible": False, "displayalerts": True}

    def get_member(self, name, line=0):
        n = name.lower()
        if n in self.props:
            return self.props[n]
        if n == "workbooks":
            app = self

            class _Books(QMObject):
                qm_type_name = "Workbooks"

                def call_member(self, m, refs, line=0):
                    vals = _vals(refs)
                    if m.lower() == "open":
                        return _ExcelWorkbook(
                            to_string(vals[0], line) if vals else "")
                    if m.lower() == "add":
                        return _ExcelWorkbook()
                    return EMPTY

                def get_member(self, m, line=0):
                    return 0 if m.lower() == "count" else EMPTY
            return _Books()
        if n in ("activeworkbook", "activesheet"):
            return _ExcelWorkbook()
        return super().get_member(name, line)

    def set_member(self, name, value, line=0):
        self.props[name.lower()] = value

    def call_member(self, name, refs, line=0):
        if name.lower() in ("quit", "calculate"):
            return EMPTY
        return EMPTY


class _CommonDialog(QMObject):
    """UserAccounts.CommonDialog 降級物件（論壇格式.Q:20-29）。

    無 COM 時 ShowOpen/ShowSave 回傳 0（視同取消），腳本走
    Else 結束分支而非整支報錯；Filter/InitialDir/FileName 屬性可存取。
    """
    qm_type_name = "CommonDialog"

    def __init__(self):
        self.props = {"filename": "", "filter": "", "initialdir": "",
                      "title": "", "filterindex": 1}

    def get_member(self, name, line=0):
        # 未知屬性要拋錯，引擎才會改以無參數方法呼叫
        # （論壇格式.Q:23 objDialog.ShowOpen 不加括號）
        if name.lower() in self.props:
            return self.props[name.lower()]
        return super().get_member(name, line)

    def set_member(self, name, value, line=0):
        self.props[name.lower()] = value

    def call_member(self, name, refs, line=0):
        if name.lower() in ("showopen", "showsave", "showcolor",
                            "showfont", "showprinter", "showhelp"):
            return 0
        return EMPTY


# CreateObject 實作掛在引擎上（需要 engine 參照）
def _engine_create_object(self, progid, line=0):
    key = progid.strip().lower()
    if key == "scripting.filesystemobject":
        return _FSO(self)
    if key == "scripting.dictionary":
        return _Dictionary()
    if key == "wscript.shell":
        return _WshShell(self)
    if key in ("vbscript.regexp", "regexp"):
        return _RegExp()
    if key == "adodb.stream":
        return _AdoStream(self)
    if key in ("microsoft.xmlhttp", "msxml2.xmlhttp",
               "msxml2.serverxmlhttp"):
        return _XmlHttp(self)
    if key == "cdo.message":
        return _CdoMessage()
    if key == "wscript.network":
        import socket

        class _Network(QMObject):
            def get_member(self, name, line=0):
                n = name.lower()
                if n == "computername":
                    return socket.gethostname()
                if n == "username":
                    return os.environ.get("USERNAME") or \
                        os.environ.get("USER", "")
                if n == "userdomain":
                    return os.environ.get("USERDOMAIN", "")
                return super().get_member(name, line)
        return _Network()
    if key in ("excel.application", "useraccounts.commondialog"):
        # Step14E：先試真 COM（Windows 已裝 Office/元件時），
        # 失敗才降級 stub 並明說，不讓範例整支停在 CreateObject。
        try:
            import win32com.client
            return _ComWrapper(win32com.client.Dispatch(progid))
        except Exception:
            self._trace("CreateObject %s：此環境無 COM 元件，"
                        "以相容降級物件執行" % progid)
            return _ExcelApp(self) if key.startswith("excel") \
                else _CommonDialog()
    if key in ("internetexplorer.application",):
        raise QMError("不支援 CreateObject(\"%s\")：請改用 Plugin.Web 或 "
                      "RunApp 開啟瀏覽器" % progid, line)
    # 清單29：先試同位元 win32com；失敗退 32 位元 COM 橋接
    # （native/qm_com_bridge32.exe，IDispatch+ByRef 寫回），
    # 可呼叫已註冊 32 位元 COM（使用者自備元件）。
    try:
        import win32com.client
        return _ComWrapper(win32com.client.Dispatch(progid))
    except Exception:
        pass
    try:
        import qm_native
        return qm_native.create_com_object(progid)
    except Exception as e:
        raise QMError("CreateObject 失敗 %s：%s（已內建 FSO/Dictionary/"
                      "WScript.Shell/RegExp/ADODB.Stream；32 位元 COM "
                      "經橋接程式呼叫，請確認元件已註冊）"
                      % (progid, e), line)


QMEngine._create_object = _engine_create_object


# ================================================================ 基本命令
def _backend(eng, line):
    if eng.backend is None:
        raise QMError("尚未連接鍵盤滑鼠螢幕裝置，無法執行此命令", line)
    return eng.backend


# H/S 硬件/超級模擬（Step13N 降級）：後綴 H=1、S=2，無後綴依
# SetSimMode 記錄的 eng._sim_mode；backend 支援 supports_sim 時傳
# sim 參數（掃描碼＋隨機延遲擬人化，見 qm_win32 Backend 說明），
# 不支援的舊 backend 退回普通呼叫。非真硬件（需驅動），明標降級。
def _sim_of(eng, suffix):
    # 清單33C：sim 省略/非 1/2 一律普通 0（原版 0x69f6c0 else
    # 分支）；H/S 後綴固定 1/2，不受 SetSimMode 影響。
    mode = {"h": 1, "s": 2}.get(suffix, getattr(eng, "_sim_mode", 0))
    return mode if mode in (1, 2) else 0


def _call_sim(backend, name, *args, **kwargs):
    sim = kwargs.pop("sim", 0)
    fn = getattr(backend, name)
    if sim and getattr(backend, "supports_sim", False):
        return fn(*args, sim=sim, **kwargs)
    return fn(*args, **kwargs)


def _make_key_command(action, suffix):
    def fn(eng, refs, line):
        _require(refs, 1, "Key" + action, line)
        try:
            vk = parse_key(_arg(refs, 0))
        except ValueError as exc:
            # 清單15優先：錄製腳本 KeyPress "R",1 形式本身正確；
            # 但鍵名寫錯時原洩漏 Python ValueError（UI 可能只見
            # 無反應），改繁中 QMError 帶行號明確報錯。
            raise QMError("Key%s %s" % (action, exc), line)
        # 清單9：KeyPress 0/滑鼠熱鍵碼（32769–32779，MENU 209）
        # 不是鍵盤 VK，原原樣送 backend 模擬出未知按鍵
        if not 1 <= vk <= 254:
            raise QMError("Key%s 鍵碼 %s 不是有效的鍵盤虛擬鍵碼"
                          % (action, vk), line)
        count = _int(refs, 1, line, 1)
        # 清單33C證實：原版 Key 核心 0x5036d0 次數 0 改 1
        # （cmp bp,0 / mov ebp,1）；次數省略經 VBS Empty->I2 0
        # 同歸 1（推定鏈）。負次數原版無號迴圈近乎無限（原版
        # 行為），本引擎維持不執行，明標差異不複製。
        if count == 0:
            count = 1
        backend = _backend(eng, line)
        sim = _sim_of(eng, suffix)
        if action == "Press":
            if count > 0:
                _call_sim(backend, "key_press", vk, count, sim=sim)
        else:
            # command.ini 格式含 {次數}；次數語意推定同 KeyPress 重複執行
            name = "key_down" if action == "Down" else "key_up"
            for _ in range(max(0, count)):
                _call_sim(backend, name, vk, sim=sim)
        return EMPTY
    return fn


for _action in ("Press", "Down", "Up"):
    for _suffix in ("", "H", "S"):
        _BUILTINS[("Key" + _action + _suffix).lower()] = \
            _make_key_command(_action, _suffix.lower())

def _wait_backend(eng, fn_name, line):
    """Step14E：WaitKey/WaitClick 可被 stop() 中斷。

    證據：網游帳號輸入器.Q:18 K=WaitKey() 迴圈、WQM-註冊.Q:55
    key=WaitKey()。原實作直接呼叫 backend 阻塞等待，stop 熱鍵
    設了旗標也喚不醒，腳本卡死、OnScriptExit 不執行。
    作法：backend 等待放 daemon 執行緒，主執行緒輪詢 stop/pause；
    停止時拋 _EndScript/_ExitThread（被遺棄的等待執行緒只讀鍵盤
    狀態、無副作用，降級明標）。
    """
    backend = _backend(eng, line)
    box = []

    def _run_wait():
        try:
            box.append(getattr(backend, fn_name)())
        except Exception as exc:  # 清單9：等待執行緒例外原被吞掉回 Empty
            box.append(exc)

    th = threading.Thread(target=_run_wait, daemon=True)
    th.start()
    ctx = eng._ctx()
    while th.is_alive():
        if ctx.stop_event.is_set() and ctx.tid != 0:
            raise _ExitThread()
        if eng._stop_event.is_set():
            raise _EndScript()
        th.join(0.02)
    # 暫停期間等到的按鍵：等 resume 後才回傳，避免暫停中續跑
    while not eng._pause_event.is_set() or not ctx.pause_event.is_set():
        if eng._stop_event.is_set():
            raise _EndScript()
        if ctx.stop_event.is_set() and ctx.tid != 0:
            raise _ExitThread()
        time.sleep(0.02)
    if box and isinstance(box[0], Exception):
        raise QMError("等待按鍵失敗：%s" % box[0], line)
    return box[0] if box else EMPTY


@_builtin("WaitKey")
def _b_waitkey(eng, refs, line):
    return _wait_backend(eng, "wait_key", line)


@_builtin("GetLastKey")
def _b_getlastkey(eng, refs, line):
    return _backend(eng, line).get_last_key()


def _mouse_button_command(button, action, suffix=""):
    def fn(eng, refs, line):
        backend = _backend(eng, line)
        count = _int(refs, 0, line, 1)
        # 清單33C證實：原版 MouseClick 0x503920 次數 0 改 1；
        # 負次數原版無號迴圈，本引擎維持不執行（明標差異）。
        if count == 0:
            count = 1
        if action in ("click", "double") and count <= 0:
            return EMPTY
        sim = _sim_of(eng, suffix)
        if action == "click":
            _call_sim(backend, "mouse_click", button, count, False, sim=sim)
        elif action == "double":
            _call_sim(backend, "mouse_click", button, count, True, sim=sim)
        elif action == "down":
            _call_sim(backend, "mouse_down", button, sim=sim)
        else:
            _call_sim(backend, "mouse_up", button, sim=sim)
        return EMPTY
    return fn


for _btn, _prefix in (("left", "Left"), ("right", "Right"),
                      ("middle", "Middle")):
    for _suffix in ("", "H", "S"):
        _BUILTINS[(_prefix + "Click" + _suffix).lower()] = \
            _mouse_button_command(_btn, "click", _suffix.lower())
        _BUILTINS[(_prefix + "Down" + _suffix).lower()] = \
            _mouse_button_command(_btn, "down", _suffix.lower())
        _BUILTINS[(_prefix + "Up" + _suffix).lower()] = \
            _mouse_button_command(_btn, "up", _suffix.lower())
        # syntax.xml/command.ini 僅 LeftDoubleClick；Right/Middle 雙擊為
        # 與 qm_translate 普通視圖及雙擊編輯表一致的推定擴充（非原版證據）
        _BUILTINS[(_prefix + "DoubleClick" + _suffix).lower()] = \
            _mouse_button_command(_btn, "double", _suffix.lower())


def _make_move_command(relative, suffix):
    def fn(eng, refs, line):
        _require(refs, 2, "MoveR" if relative else "MoveTo", line)
        _call_sim(_backend(eng, line),
                  "mouse_move_r" if relative else "mouse_move",
                  _int(refs, 0, line), _int(refs, 1, line),
                  sim=_sim_of(eng, suffix))
        return EMPTY
    return fn


for _suffix in ("", "H", "S"):
    _BUILTINS[("MoveTo" + _suffix).lower()] = \
        _make_move_command(False, _suffix.lower())
    _BUILTINS[("MoveR" + _suffix).lower()] = \
        _make_move_command(True, _suffix.lower())
# 清單34C：lib/網游.qml 橢圓漸開線 Call SetCursorPos(x,y)，
# 原版該檔亦無 Declare（原版命令庫缺漏）；以 Win32 API 語意
# 補內建別名同 MoveTo，使命令庫可跑（擴充明標，非原版命令）。
_BUILTINS["setcursorpos"] = _make_move_command(False, "")


@_builtin("MouseWheel")
def _b_mousewheel(eng, refs, line):
    _require(refs, 1, "MouseWheel", line)
    _backend(eng, line).mouse_wheel(_int(refs, 0, line, 1))
    return EMPTY


@_builtin("SaveMousePos")
def _b_savemousepos(eng, refs, line):
    eng._saved_mouse = _backend(eng, line).get_cursor_pos()
    return EMPTY


@_builtin("RestoreMousePos")
def _b_restoremousepos(eng, refs, line):
    if eng._saved_mouse is not None:
        _backend(eng, line).mouse_move(*eng._saved_mouse)
    return EMPTY


@_builtin("LockMouse")
def _b_lockmouse(eng, refs, line):
    _backend(eng, line).lock_mouse()
    eng._mouse_locked = True
    return EMPTY


@_builtin("UnlockMouse")
def _b_unlockmouse(eng, refs, line):
    _backend(eng, line).unlock_mouse()
    eng._mouse_locked = False
    return EMPTY


@_builtin("WaitClick")
def _b_waitclick(eng, refs, line):
    return _wait_backend(eng, "wait_click", line)


@_builtin("GetLastClick")
def _b_getlastclick(eng, refs, line):
    return _backend(eng, line).get_last_click()


@_builtin("GetCursorPos")
def _b_getcursorpos(eng, refs, line):
    _require(refs, 2, "GetCursorPos", line)
    x, y = _backend(eng, line).get_cursor_pos()
    if len(refs) > 0 and refs[0] is not None:
        refs[0].value = x
    if len(refs) > 1 and refs[1] is not None:
        refs[1].value = y
    return EMPTY


@_builtin("ReadMemory")
def _b_readmemory(eng, refs, line):
    # 證據：syntax.xml 關鍵字 ReadMemory；STRING 61933 簽名
    # ReadMemory(記憶體位址：整數（16進制）,類型：0-位元組 1-整數 2-長整數,
    # 輸出值：長整型變數)；範例「全面測試.Q」Call ReadMemory(&h400000,2,val)。
    # 類型位元組數依 VB 型別：Byte=1、Integer=2、Long=4（小端序，推定）。
    _require(refs, 3, "ReadMemory", line)
    addr = _int(refs, 0, line)
    typ = _int(refs, 1, line)
    sizes = {0: 1, 1: 2, 2: 4}
    if typ not in sizes:
        raise QMError("ReadMemory 類型只能是 0-位元組、1-整數、2-長整數", line)
    backend = _backend(eng, line)
    reader = getattr(backend, "read_memory", None)
    data = reader(addr, sizes[typ]) if callable(reader) else b""
    if isinstance(data, int):
        # 清單35：backend 回整數值時正規化（原 TypeError 穿透，
        # 全面測試.Q mock 冒煙發現）；依類型寬度截斷有號值。
        bits = sizes[typ] * 8
        value = data & ((1 << bits) - 1)
        if value >= (1 << (bits - 1)):
            value -= 1 << bits
        if len(refs) > 2 and refs[2] is not None:
            refs[2].value = value
        return value
    if not isinstance(data, (bytes, bytearray)):
        data = b""
    if len(data) < sizes[typ]:
        raise QMError(
            "ReadMemory 讀取記憶體位址 &H%X 失敗（位址無效、權限不足，"
            "或非 Windows 環境未提供假記憶體）" % addr, line)
    value = int.from_bytes(data[:sizes[typ]], "little", signed=True)
    if len(refs) > 2 and refs[2] is not None:
        refs[2].value = value
    return value


@_builtin("GetCursorShape")
def _b_getcursorshape(eng, refs, line):
    # 清單35證實（主程式 QMLibrary handler 0x504880→核心
    # 0x4c35f0）：方式=1 取游標圖 16x16 對角 16 點、其他值
    # （含 0）取 10 點，雜湊 h=(h+像素) ror i（i=1..N），
    # 回 h & 0x7fffffff。STRING 61933「保留參數，目前請用0」
    # 僅文件說法。backend 目前以 hCursor/熱點降級（與原版
    # 雜湊值不同，降級差異明標），方式值照傳。
    mode = _int(refs, 0, line, 0)
    return _backend(eng, line).get_cursor_shape(mode)


@_builtin("Delay")
def _b_delay(eng, refs, line):
    _require(refs, 1, "Delay", line)
    eng._delay(_num(refs, 0, line), line)
    return EMPTY


@_builtin("SayString")
def _b_saystring(eng, refs, line):
    _require(refs, 1, "SayString", line)
    _backend(eng, line).say_string(_str(refs, 0, line))
    return EMPTY


@_builtin("Beep")
def _b_beep(eng, refs, line):
    # 清單33C證實：基本命令 Beep 無參數（command.ini 僅解釋
    # 「主板蜂鳴器響一聲」），原版 MessageNotify 型別0 ->
    # KERNEL32 Beep(700,150)（0x503f2e push 0x96/0x2bc）。
    # 頻率/時間兩參為既有擴充推定保留（Plugin.Media.Beep
    # 才有此二參，見 evidence31 §1.3 Media 表）。
    _backend(eng, line).beep(_int(refs, 0, line, 700),
                             _int(refs, 1, line, 150))
    return EMPTY


@_builtin("RunApp")
def _b_runapp(eng, refs, line):
    _require(refs, 1, "RunApp", line)
    return _backend(eng, line).run_app(_str(refs, 0, line))


@_builtin("SetSimMode")
def _b_setsimmode(eng, refs, line):
    # 0 普通 / 1 硬件 / 2 超級：真硬件模擬需要驅動無法等同（降級）；
    # 記錄模式，後續無後綴鍵鼠命令以掃描碼＋隨機延遲擬人化執行
    # （qm_win32 Backend H/S 說明），H/S 後綴命令不受此設定影響。
    _require(refs, 1, "SetSimMode", line)
    # 清單14C：模式浮點原 int() 截斷（1.5→1），與命令整數參數
    # 銀行家捨入不一致，改 _int（1.5→2、0.5→0，推定對齊）
    mode = _int(refs, 0, line)
    # 清單33C證實：原版 SetSimMode 編譯為 VBS 變數賦值
    # g_iSimulateModeInVBSBlock = 值（0x500110），不驗證值域；
    # 模擬物件取得 0x69f6c0 僅 1->硬件、2->超級，其餘（含
    # 0/省略 Empty->0/其他值）一律普通。故不報錯、原樣記錄，
    # _sim_of 對非 1/2 回普通（見下）。
    eng._sim_mode = mode
    setter = getattr(eng.backend, "set_sim_mode", None)
    if callable(setter):
        setter(mode)
    return EMPTY


@_builtin("Import")
def _b_import(eng, refs, line):
    _require(refs, 1, "Import", line)
    return eng._import(_arg(refs, 0), line)


@_builtin("TracePrint")
def _b_traceprint(eng, refs, line):
    parts = []
    for r in refs:
        value = r.value if r is not None else EMPTY
        parts.append("" if value is EMPTY else to_string(value, line))
    eng._trace(" ".join(parts))
    return EMPTY


@_builtin("LogStart")
def _b_logstart(eng, refs, line):
    _require(refs, 1, "LogStart", line)
    # Step14E：Windows 路徑正規化（日誌演示.Q:2 LogStart "C:\\a.log"）
    # ＋立即建檔開控制代碼；原實作 Linux 產生字面 "C:\\a.log" 檔名，
    # 且父目錄不存在時每句 TracePrint 靜默失敗、日誌全遺失。
    if not _str(refs, 0, line).strip():
        # 清單14C：command.ini [LogStart] LogStart {日誌文件名}；
        # 空檔名原洩漏 Python FileNotFoundError 英文例外
        raise QMError("LogStart 需要日誌文件名", line)
    path = _resolve_win_path(_str(refs, 0, line), eng.base_dir)
    eng._close_log()
    folder = os.path.dirname(os.path.abspath(path))
    try:
        os.makedirs(folder, exist_ok=True)
        eng._log_fh = open(path, "a", encoding="utf-8")
    except OSError as exc:
        # 清單14C：路徑為資料夾/無權限等原洩漏 Python OSError，
        # 改繁中 QMError（錯誤形式推定）
        raise QMError("LogStart 無法開啟日誌文件「%s」：%s"
                      % (_str(refs, 0, line), exc.strerror or exc), line)
    eng._log_file = path
    return EMPTY


@_builtin("LogStop")
def _b_logstop(eng, refs, line):
    eng._close_log()
    return EMPTY


@_builtin("PutAttachment")
def _b_putattachment(eng, refs, line):
    folder = _str(refs, 0, line, ".")
    pattern = _str(refs, 1, line, "*")
    # Step14E：Windows 資料夾路徑正規化（VB插件測試.Q:1 ".\\plugin"、
    # 引用其他目錄插件.Q:3 "c:\\")；原 Linux 產生字面 ".\\plugin" 目錄。
    if folder in ("", "."):
        folder = eng.base_dir
    else:
        folder = _resolve_win_path(folder, eng.base_dir)
    os.makedirs(folder, exist_ok=True)
    count = 0
    for name, data in eng.attachments.items():
        if fnmatch.fnmatch(name.lower(), pattern.lower()):
            base = os.path.basename(name.replace("\\", "/"))
            with open(os.path.join(folder, base), "wb") as f:
                f.write(data)
            count += 1
            # 釋放出的 DLL 插件登記名稱，之後 Plugin.<名>.方法 或
            # <名>.方法 都能正確派送/報「第三方 DLL 無法載入」，
            # 而非誤報未定義函數（VB插件測試.Q:1-4）。
            if base.lower().endswith((".dll", ".ocx")):
                eng.registered_plugins.add(
                    os.path.splitext(base)[0].lower())
    return count


@_builtin("EndScript")
def _b_endscript(eng, refs, line):
    # Step14E：EndScript＝整支腳本結束（含子執行緒呼叫時）並設
    # exit_requested 讓 runner 不依 Repeat 再跑（QQ發送器.Q:27）。
    eng.exit_requested = True
    eng._stop_event.set()
    if eng._ctx().tid != 0:
        raise _ExitThread()
    raise _EndScript()


@_builtin("ExitScript")
def _b_exitscript(eng, refs, line):
    # 子執行緒 ExitScript 只結束該執行緒（多線程測試.Q:41 打字
    # 執行緒結束、主線程無限迴圈續跑）；主線程則整支結束。
    if eng._ctx().tid != 0:
        raise _ExitThread()
    eng.exit_requested = True
    raise _EndScript()


@_builtin("RestartScript")
def _b_restartscript(eng, refs, line):
    raise _RestartScript()


@_builtin("BeginThread")
def _b_beginthread(eng, refs, line):
    _require(refs, 1, "BeginThread", line)
    name = _str(refs, 0, line)
    return eng._begin_thread(name, line)


def _thread_ctx_or_none(eng, refs, line):
    _require(refs, 1, "StopThread/PauseThread/ContinueThread", line)
    # 線程已結束/不存在時不報錯（原版行為無證據，推定為無動作，
    # 避免腳本 StopThread 已結束線程就整支停掉）
    try:
        return eng._thread_ctx(_arg(refs, 0), line)
    except QMError:
        return None


@_builtin("StopThread")
def _b_stopthread(eng, refs, line):
    ctx = _thread_ctx_or_none(eng, refs, line)
    if ctx is not None:
        ctx.stop_event.set()
        ctx.pause_event.set()
    return EMPTY


@_builtin("PauseThread")
def _b_pausethread(eng, refs, line):
    ctx = _thread_ctx_or_none(eng, refs, line)
    if ctx is not None:
        ctx.pause_event.clear()
    return EMPTY


@_builtin("ContinueThread")
def _b_continuethread(eng, refs, line):
    ctx = _thread_ctx_or_none(eng, refs, line)
    if ctx is not None:
        ctx.pause_event.set()
    return EMPTY


@_builtin("GetThreadID")
def _b_getthreadid(eng, refs, line):
    return eng._ctx().tid


@_builtin("GetMacroID")
def _b_getmacroid(eng, refs, line):
    # 清單37：9.62 新增命令（command.xml 唯一新增、command.ini
    # [GetMacroID] 格式 {腳本MacroID}=GetMacroID()，簡轉繁）。
    # 語意推定明標：回目前腳本 [General] MacroID 字串；
    # 未設定回空字串（原版未設定時行為無證據）。
    return eng._macro_id_from_file()


# ---- 顏色 / 圖形
@_builtin("GetPixelColor")
def _b_getpixelcolor(eng, refs, line):
    _require(refs, 2, "GetPixelColor", line)
    color = _backend(eng, line).get_pixel_color(_int(refs, 0, line),
                                                _int(refs, 1, line))
    return str(color).upper()


@_builtin("IfColor")
def _b_ifcolor(eng, refs, line):
    x, y = _int(refs, 0, line), _int(refs, 1, line)
    target = _color_bgr(_arg(refs, 2), line)
    mode = _int(refs, 3, line, 0)
    actual = _color_bgr(_backend(eng, line).get_pixel_color(x, y), line)
    exact = actual == target
    # 清單33C證實：原版 CompColor 核心 0x4c3850——mode0 等於、
    # 1 不等於、2 近似（每通道差最大值 <=0x32=50，cmp esi,0x32
    # / setle）、其他 mode 一律回 False（xor eax,eax）。
    # 舊容差 16 與 mode3 擴充/其他值報錯皆無原版證據，已移除。
    approx = all(abs(a - b) <= 50 for a, b in zip(actual, target))
    return {0: exact, 1: not exact, 2: approx}.get(mode, False)


def _capture(eng, x1, y1, x2, y2, line):
    if x2 < x1:
        x1, x2 = x2, x1
    if y2 < y1:
        y1, y2 = y2, y1
    w, h, data = _backend(eng, line).capture_region(x1, y1, x2, y2)
    return x1, y1, w, h, data


def _pixel_at(data, w, x, y):
    off = (y * w + x) * 3
    return data[off + 2], data[off + 1], data[off]     # BGR → (r,g,b)


def _find_color(eng, refs, line, mode, similarity, center=False):
    # 清單33C證實（原版 FindColor 核心 0x4c2210）：相似度不夾值；
    # sim>=0.99（fcomp 0.99）走精確相等，否則三通道絕對差總和
    # < trunc((1-sim)*100)（fsubr 1.0 / fmul 100.0 / ftol）才算
    # 找到。掃描方式：0 左上->右下、1 中心、2 右下->左上
    # （線性反向）、3 左下->右上（逐列由下而上）、4 右上->左下
    # （逐列由上而下、列內由右而左）；其他方式不找、回未找到
    # （0x4c28ef 起 cmp 2/3/4，else 跳未找到）。STRING 61933
    # 文件值域 0.3-1 與方式 0/1/2 僅文件，引擎不夾不報錯。
    x1, y1 = _int(refs, 0, line), _int(refs, 1, line)
    x2, y2 = _int(refs, 2, line), _int(refs, 3, line)
    target = _color_bgr(_arg(refs, 4), line)      # (r, g, b)
    ox, oy, w, h, data = _capture(eng, x1, y1, x2, y2, line)
    if w <= 0 or h <= 0 or not data:
        return None
    if center:
        mode = 1
    if mode not in (0, 1, 2, 3, 4):
        return None
    exact = similarity >= 0.99
    tol = int((1.0 - similarity) * 100)   # trunc toward zero，同 ftol
    needle = bytes((target[2], target[1], target[0]))   # BGR

    def matches_at(x, y):
        off = (y * w + x) * 3
        if exact:
            return data[off:off + 3] == needle
        return (abs(data[off] - target[2]) +
                abs(data[off + 1] - target[1]) +
                abs(data[off + 2] - target[0])) < tol

    def candidates():
        """符合像素的 (x, y)（相對座標，左上->右下序），C 速度掃描。"""
        if exact:
            pos = data.find(needle)
            while pos != -1:
                if pos % 3 == 0:
                    idx = pos // 3
                    yield idx % w, idx // w
                pos = data.find(needle, pos + 1)
            return
        if tol <= 0:
            return
        # 總和 < tol 蘊含每通道差 <= tol-1，先以 regex 篩候選再驗證
        classes = []
        for channel in (target[2], target[1], target[0]):   # B, G, R
            lo = max(0, channel - (tol - 1))
            hi = min(255, channel + (tol - 1))
            if lo == hi:
                classes.append(re.escape(bytes([lo])))
            else:
                classes.append(b"[" + re.escape(bytes([lo])) + b"-" +
                               re.escape(bytes([hi])) + b"]")
        pattern = re.compile(b"(?=" + b"".join(classes) + b")")
        for m in pattern.finditer(data):
            pos = m.start()
            if pos % 3 == 0 and matches_at((pos // 3) % w, (pos // 3) // w):
                idx = pos // 3
                yield idx % w, idx // w

    if mode == 1:
        cx, cy = w // 2, h // 2
        # 先環掃中心附近：顏色常見時立刻找到最近點，不必掃全圖；
        # 環半徑超過目前最佳距離後不可能有更近點，可停。
        best = None
        best_d2 = None
        max_ring = min(128, max(w, h))
        for ring in range(max_ring + 1):
            if best_d2 is not None and ring * ring > best_d2:
                break
            if ring == 0:
                ring_points = [(cx, cy)]
            else:
                ring_points = []
                for dx in range(-ring, ring + 1):
                    ring_points.append((cx + dx, cy - ring))
                    ring_points.append((cx + dx, cy + ring))
                for dy in range(-ring + 1, ring):
                    ring_points.append((cx - ring, cy + dy))
                    ring_points.append((cx + ring, cy + dy))
            for x, y in ring_points:
                if 0 <= x < w and 0 <= y < h and matches_at(x, y):
                    d2 = (x - cx) ** 2 + (y - cy) ** 2
                    if best_d2 is None or d2 < best_d2:
                        best, best_d2 = (x, y), d2
        if best is not None and best_d2 <= max_ring * max_ring:
            return ox + best[0], oy + best[1]
        for x, y in candidates():
            d2 = (x - cx) ** 2 + (y - cy) ** 2
            if best_d2 is None or d2 < best_d2:
                best, best_d2 = (x, y), d2
        return (ox + best[0], oy + best[1]) if best else None
    if mode == 0:
        for x, y in candidates():
            return ox + x, oy + y
        return None
    found = list(candidates())
    if not found:
        return None
    if mode == 2:
        x, y = found[-1]
    elif mode == 3:      # 逐列由下而上、列內左->右
        x, y = min(found, key=lambda p: (-p[1], p[0]))
    else:                # mode 4：逐列由上而下、列內右->左
        x, y = min(found, key=lambda p: (p[1], -p[0]))
    return ox + x, oy + y


def _write_xy(refs, idx, found):
    if len(refs) > idx and refs[idx] is not None:
        refs[idx].value = found[0] if found else -1
    if len(refs) > idx + 1 and refs[idx + 1] is not None:
        refs[idx + 1].value = found[1] if found else -1
    return 1 if found else 0


@_builtin("FindColor")
def _b_findcolor(eng, refs, line):
    _require(refs, 7, "FindColor", line)
    return _write_xy(refs, 5, _find_color(eng, refs, line, 0, 1.0))


@_builtin("FindCenterColor")
def _b_findcentercolor(eng, refs, line):
    _require(refs, 7, "FindCenterColor", line)
    return _write_xy(refs, 5,
                     _find_color(eng, refs, line, 0, 1.0, center=True))


@_builtin("FindColorEx")
def _b_findcolorex(eng, refs, line):
    _require(refs, 9, "FindColorEx", line)
    mode = _int(refs, 5, line, 0)
    similarity = _num(refs, 6, line, 1.0)
    # 清單33C：原版方式 0-4 皆有掃描（3/4 文件未載）、其他值
    # 回未找到不報錯；相似度不夾值（見 _find_color 證據註解）。
    # 舊清單14C 夾 0.3-1 與方式報錯為推定，已依反組譯移除。
    return _write_xy(refs, 7, _find_color(eng, refs, line, mode, similarity))


def _load_pic_bytes(eng, path, line):
    if path.lower().startswith("attachment:"):
        name = path.split(":", 1)[1].lstrip("\\/")
        for key, data in eng.attachments.items():
            if os.path.basename(key).lower() == os.path.basename(name).lower():
                return data
        # Step14E：找不到圖檔回傳 None，由 _find_pic 設座標 -1,-1
        # （全面測試.Q:575-580、附件查找.Q:5-11 皆以 intX>0 判斷，
        # Else 分支就是為「沒找到」設計；原 raise 讓整支腳本停掉）。
        eng._trace("FindPic：附件中找不到圖片 %s，視為未找到" % name)
        return None
    # Step14E：".\\pic.bmp" 等 Windows 相對路徑正規化後再找
    candidates = [_resolve_win_path(path, eng.base_dir), path,
                  os.path.join(os.getcwd(), path)]
    for cand in candidates:
        if os.path.isfile(cand):
            with open(cand, "rb") as f:
                return f.read()
    # 找不到檔案時再試附件同名檔
    for key, data in eng.attachments.items():
        if os.path.basename(key.replace("\\", "/")).lower() == os.path.basename(path.replace("\\", "/")).lower():
            return data
    eng._trace("FindPic：找不到圖片檔案 %s，視為未找到" % path)
    return None


def _find_pic(eng, refs, line, xy_index, transparent=None):
    # transparent：FindPicEx 的透明色（STRING 61933，空串表示不使用）；
    # None 表示 FindPic 基本命令（四角同色自動偵測透明色，33C證實）。
    x1, y1 = _int(refs, 0, line), _int(refs, 1, line)
    x2, y2 = _int(refs, 2, line), _int(refs, 3, line)
    paths = _str(refs, 4, line)
    similarity = _num(refs, 5, line, 1.0)
    # 清單33C證實（原版 FindPic 核心 0x4c2bf0，與插件 ColorEx
    # 同制）：壞像素制——N=trunc((1-sim)*圖面積)，五階段抽樣
    # 門檻 N/16、N/8、3N/8、5N/8、7N/8（前三者最小 1），單像素
    # 三通道絕對差總和 >=24 為壞像素；等效允許壞像素約 7N/8
    # （階段抽樣等效推定，同 qm_plugins 清單30）。相似度不夾值
    # （STRING 61933 值域 0.5-1 僅文件）；sim>=1 時 N<=0、允許
    # 0 壞像素，但總和差 <24 的像素仍不算壞（原版行為）。
    # 舊每通道容差公式與夾 0.5-1 為推定，已依反組譯移除。
    ox, oy, w, h, data = _capture(eng, x1, y1, x2, y2, line)
    for path in paths.split("|"):
        path = path.strip()
        if not path:
            continue
        # BMP/PNG 共用解析（qm_plugins.parse_image）；插件模組缺檔時
        # 退回引擎內建 BMP 解析，PNG 則明確報錯
        pic_bytes = _load_pic_bytes(eng, path, line)
        if pic_bytes is None:
            continue
        try:
            import qm_plugins
            pw, ph, pdata, alpha = qm_plugins.parse_image(pic_bytes)
        except ImportError:
            if pic_bytes[:8] == b"\x89PNG\r\n\x1a\n":
                raise QMError("PNG 找圖需要圖像插件模組", line)
            pw, ph, pixels = _parse_bmp(pic_bytes, line)
            pdata = b"".join(bytes((b, g, r)) for r, g, b in pixels)
            alpha = None
        except Exception as exc:
            raise QMError(str(exc), line)
        if pw > w or ph > h:
            continue
        # 透明像素：alpha=0 跳過（PNG 擴充保留）；FindPic 基本
        # 命令原版四角同色自動偵測為透明色（0x4c2ef5 起四角比對，
        # 舊洋紅制無證據已移除）；FindPicEx 以參數指定透明色，
        # 空串 () 不使用（STRING 61933）。
        corner = None
        if transparent is None and pw and ph:
            corners = [pdata[0:3], pdata[(pw - 1) * 3:(pw - 1) * 3 + 3],
                       pdata[(ph - 1) * pw * 3:(ph - 1) * pw * 3 + 3],
                       pdata[(ph * pw - 1) * 3:(ph * pw - 1) * 3 + 3]]
            if all(c == corners[0] for c in corners):
                corner = corners[0]
        checks = []
        for i in range(pw * ph):
            if alpha is not None and alpha[i] == 0:
                continue
            pi = i * 3
            if corner is not None and pdata[pi:pi + 3] == corner:
                continue
            if transparent and (pdata[pi + 2], pdata[pi + 1], pdata[pi]) \
                    == transparent:   # pdata 為 BGR 序，transparent 為 (r,g,b)
                continue
            checks.append((i % pw, i // pw, pi))
        if not checks:
            continue
        bad_allow = int((1.0 - similarity) * pw * ph) * 7 // 8
        if similarity >= 1.0:
            bad_allow = 0

        def verify(left, top):
            bad = 0
            for dx, dy, pi in checks:
                off = ((top + dy) * w + left + dx) * 3
                if (abs(data[off] - pdata[pi]) +
                        abs(data[off + 1] - pdata[pi + 1]) +
                        abs(data[off + 2] - pdata[pi + 2])) >= 24:
                    bad += 1
                    if bad > bad_allow:
                        return False
            return True

        for top in range(h - ph + 1):
            for left in range(w - pw + 1):
                if verify(left, top):
                    return _write_xy(refs, xy_index, (ox + left, oy + top))
    return _write_xy(refs, xy_index, None)


@_builtin("FindPic")
def _b_findpic(eng, refs, line):
    _require(refs, 8, "FindPic", line)
    return _find_pic(eng, refs, line, 6)


@_builtin("FindPicEx")
def _b_findpicex(eng, refs, line):
    # STRING 61933：(…,圖片路徑,相似度,透明色：字串，空串表示不使用
    # 透明色,輸出x,輸出y) 共 9 參數；8 參數寫法（無透明色）相容保留。
    # 原實作忽略透明色參數、一律以洋紅為透明。
    if len(refs) >= 9:
        text = _str(refs, 6, line).strip()
        transparent = _color_bgr(text, line) if text else ()
        return _find_pic(eng, refs, line, 7, transparent=transparent)
    return _find_pic(eng, refs, line, 6, transparent=())



# 清單14C：內建函數必填參數下限（command.xml VBS 簽名＋
# command.ini 格式）。只列必填數；可選參數不計（Round 小數位、
# Weekday firstdayofweek、Format* 格式參數、Split 分隔符等）。
# 已用 _require 的 QM 命令（Delay/MsgBox/FindColor 等）不重列。
# 未列入者為無參/可變參數（Now/Date/Rnd/Array/TracePrint 等）。
_BUILTIN_MIN_ARGS = {}
for _n in ("abs atn cos sin tan exp log sqr sgn int fix round "
           "asc ascw ascb chr chrw chrb hex oct len lenb "
           "lcase ucase trim ltrim rtrim space strreverse "
           "isarray cbool cbyte cint clng csng cdbl ccur cstr cdate "
           "isempty isnull isnumeric isdate isobject ismissing "
           "typename vartype year month day hour minute second "
           "weekday datevalue timevalue monthname weekdayname "
           "formatnumber formatpercent formatcurrency formatdatetime "
           "inputbox createobject getobject eval execute "
           "executeglobal getref loadpicture split join ubound "
           "lbound").split():
    _BUILTIN_MIN_ARGS[_n] = 1
for _n in ("left right leftb rightb mid midb instr instrrev string "
           "strcomp filter datepart").split():
    _BUILTIN_MIN_ARGS[_n] = 2
for _n in ("replace dateserial timeserial rgb dateadd "
           "datediff").split():
    _BUILTIN_MIN_ARGS[_n] = 3

# 內建函數/命令參數上限（VBScript 簽名＋command.ini 格式）；
# 未列入者為可變參數（Array/TracePrint 等）不限制。
_BUILTIN_MAX_ARGS = {}
for _n in ("abs atn cos sin tan exp log sqr sgn int fix asc ascw chr chrw "
           "hex oct len lcase ucase trim ltrim rtrim space strreverse "
           "isarray cbool cbyte cint clng csng cdbl ccur cstr cdate "
           "isempty isnull isnumeric isdate isobject ismissing typename "
           "vartype year month day hour minute second datevalue timevalue "
           "eval execute executeglobal loadpicture "
           "delay saystring runapp setsimmode import logstart messagebox "
           "stopthread pausethread continuethread getcursorshape "
           "mousewheel").split():
    _BUILTIN_MAX_ARGS[_n] = 1
for _n in ("round left right string join ubound lbound weekday monthname "
           "formatdatetime createobject getobject moveto movetoh movetos "
           "mover moverh movers getcursorpos getpixelcolor putattachment "
           "beep setcursorpos").split():
    _BUILTIN_MAX_ARGS[_n] = 2
for _n in ("mid strcomp dateserial timeserial rgb "
           "weekdayname").split():
    _BUILTIN_MAX_ARGS[_n] = 3
for _n in ("instr instrrev filter ifcolor split").split():
    _BUILTIN_MAX_ARGS[_n] = 4
for _n in ("formatnumber formatpercent formatcurrency msgbox").split():
    _BUILTIN_MAX_ARGS[_n] = 5
_BUILTIN_MAX_ARGS.update({
    "rnd": 1, "randomize": 1, "replace": 6, "inputbox": 7, "getref": 1,
    "dateadd": 5, "datediff": 7, "datepart": 5,
    "now": 0, "date": 0, "time": 0, "timer": 0,
    "scriptengine": 0, "scriptenginemajorversion": 0,
    "scriptengineminorversion": 0, "scriptenginebuildversion": 0,
    "waitkey": 0, "getlastkey": 0, "waitclick": 0, "getlastclick": 0,
    "savemousepos": 0, "restoremousepos": 0, "lockmouse": 0,
    "unlockmouse": 0, "logstop": 0, "endscript": 0, "exitscript": 0,
    "restartscript": 0, "getthreadid": 0, "getmacroid": 0,
    "beginthread": 1,
    "findcolor": 7, "findcentercolor": 7, "findcolorex": 9,
    "findpic": 8, "findpicex": 9, "readmemory": 3,
})
for _prefix in ("keypress", "keydown", "keyup"):
    for _suffix in ("", "h", "s"):
        _BUILTIN_MAX_ARGS[_prefix + _suffix] = 2
for _prefix in ("leftclick", "rightclick", "middleclick", "leftdoubleclick",
                "rightdoubleclick", "middledoubleclick",
                "leftdown", "leftup", "rightdown", "rightup",
                "middledown", "middleup"):
    for _suffix in ("", "h", "s"):
        _BUILTIN_MAX_ARGS[_prefix + _suffix] = 1

# 遇 Null 回傳 Null 的字串/數學/日期函數（VBScript Null 傳播）
_NULL_PROPAGATE = set(
    "abs atn cos sin tan exp log sqr sgn int fix round asc ascw chr chrw "
    "hex oct len left right mid instr instrrev lcase ucase trim ltrim "
    "rtrim space string strreverse replace strcomp split rgb year month "
    "day hour minute second weekday dateserial timeserial datevalue "
    "timevalue dateadd datediff datepart monthname weekdayname "
    "formatnumber formatpercent formatcurrency formatdatetime "
    # 清單8：CByte/CInt/CLng/CSng/CDbl/CCur/CDate(Null)=Null
    # （原報 Null 不可轉數字）；Byte 版字串函數同理傳播。
    "cbyte cint clng csng cdbl ccur cdate "
    "lenb leftb rightb midb instrb ascb chrb".split())

# 不帶括號也可用的函數（x = WaitKey、x = Date 等）
_BARE_FUNCTIONS = {"waitkey", "getlastkey", "waitclick", "getlastclick",
                   "date", "time", "now", "rnd", "timer", "getthreadid",
                   "getmacroid",
                   # Step16C：ScriptEngine* 無括號寫法原回 Empty
                   "scriptengine", "scriptenginemajorversion",
                   "scriptengineminorversion",
                   "scriptenginebuildversion"}


class _LibModule(QMObject):
    """lib.命令庫名.函數名(...) 呼叫方式（原版命令庫用法）。"""

    def __init__(self, engine, name):
        self.engine = engine
        self.name = name

    def call_member(self, method, refs, line=0):
        key = method.lower()
        if key not in self.engine.procs:
            raise QMError("命令庫 %s 中沒有函數：%s" % (self.name, method), line)
        return self.engine._call_proc(key, refs, line)


class _LibNamespace(QMObject):
    def __init__(self, engine):
        self.engine = engine

    def get_member(self, name, line=0):
        self.engine._import(name + ".qml", line)
        return _LibModule(self.engine, name)


# 清單32：原版保留字表（evidence31 §2.1，主程式 .data 0x835364 起
# *word* 串接 164 詞中現版關鍵字表缺者）。供高亮/變數名判定對照，
# 不改變 SYNTAX_KEYWORDS（syntax.xml 原文 141 個）。
RESERVED_WORDS_32 = frozenset(
    "attributes boolean byref byval class integer long single double "
    "string type size count name path line item files drives drive "
    "folder err eqv imp xor not is mod new me stop return endfor "
    "endwhile onscriptload onscriptexit onthreadexit randomize rgb "
    "sqr gosub vbs vbscall".split())
