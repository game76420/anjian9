# -*- coding: utf-8 -*-
"""按鍵精靈9 Python 復刻 — 插件命令（Plugin.X.Y）純 Python 實作。

方法參數/回傳依原版範例 QMScript/插件命令/*.Q 與 plugin/*.ini 證據。
插件命令 UI 顯示資料（分類/中文名/說明/插入格式）見 PLUGIN_UI，
逐項依 plugin/*.ini 核對，供編輯器插件命令面板使用。
顏色一律 BGR 十六進位字串（"0000FF"=紅）。ByRef 輸出經 refs[i].value 寫回。
未知插件/方法 raise PluginError（繁體訊息），不假裝成功。
"""
import base64
import colorsys
import csv
import hashlib
import io
import json
import os
import platform
import re
import shutil
import socket
import struct
import subprocess
import sys
import time
import webbrowser
import zlib
from datetime import datetime

IS_WINDOWS = sys.platform.startswith("win")


class PluginError(Exception):
    """插件錯誤（訊息為繁體中文，供引擎轉成 QMError 顯示）。"""


# ---------- 共用小工具 ----------
def _vals(refs):
    return [r.value for r in refs]


def _num(v, default=0):
    if v is None or v == "":
        return default
    if isinstance(v, bool):
        return -1 if v else 0
    try:
        value = float(v)
    except (TypeError, ValueError):
        return default
    # 清單15A：插件數值參數 Inf/NaN 原在 _int round() 洩漏
    # Python 英文例外（Window.Move(0,1e308*10,0)）；回預設值
    # 並由各方法範圍驗證處理（推定）。
    import math
    return value if math.isfinite(value) else default


def _int(v, default=0):
    # Step16C：插件座標/次數浮點轉整數原截斷，與引擎命令銀行家捨入
    # 不一致（MoveTo 10.6→11、Plugin.Window.Move 10.6→10）；對齊推定。
    value = _num(v, default)
    return int(round(value))


def _str(v):
    if v is None:
        return ""
    if isinstance(v, bool):
        return "True" if v else "False"
    # 清單15A：插件字串參數傳 Null/陣列/物件原以 Python repr
    # 默默運算（Md5String(Null) 雜湊內部物件字串、SetCLB(陣列)
    # 剪貼簿變 "[1]"）；VBScript 型別不符應明確報錯。
    if isinstance(v, list) or type(v).__name__ in (
            "_Null", "_Missing", "_Dictionary") or \
            hasattr(v, "call_member"):
        raise PluginError("插件參數型別不符：Null/陣列/物件不可"
                          "轉成字串")
    if isinstance(v, float):
        import math
        if not math.isfinite(v):
            raise PluginError("插件參數溢位：數值超出 Double 範圍")
        if v == int(v):
            return str(int(v))
    return str(v)


def _sim(v, default=0.9, lo=0.0):
    """相似度參數（plugin/*.ini「相似度」）：範例值 0.9/1（顏色Color插件.Q、
    全面測試.Q CountColor(...,1)）；省略時預設值無 ini 證據，模糊找色類
    採 0.9（推定，比照基本命令 FindColorEx/FindPic 模板），並夾 lo~1，
    避免傳入 90（百分比）被當成容差 0 的精確比對。
    清單14C：找色類 lo=0.3、找圖類 lo=0.5，比照 STRING 61933
    FindColorEx「0.3到1之間」/FindPic「0.5到1之間」（插件 ini 未載
    值域，套用為推定）；原相似度 0 容差 255 使任何像素/圖片必中。"""
    # 清單30證實：原版不夾 sim（Color.dll 0x1000272f 直接算閾值）；
    # lo 參數保留相容呼叫端但不再夾值，省略預設 0.9 仍為推定
    return _num(v, default)


def _region(v, start=0):
    """區域座標 (x1,y1,x2,y2) 正規化：ini 簽名為左上/右下，但使用者
    傳反（右下,左上）時 backend.capture_region 會交換座標擷取，
    呼叫端若仍以原 x1/y1 加偏移會回錯座標，故先在此交換。"""
    x1, y1, x2, y2 = (_int(v[start]), _int(v[start + 1]),
                      _int(v[start + 2]), _int(v[start + 3]))
    if x2 < x1:
        x1, x2 = x2, x1
    if y2 < y1:
        y1, y2 = y2, y1
    return x1, y1, x2, y2


def _direction(v, allowed, plugin, method):
    """清單14C：查找方式/方向值域驗證。ColorEx.ini/Bkgnd.ini 僅列
    查找方式參數未載數值，0 左上往右下/1 右下往左上/2 中心向外
    為既有推定對映；原傳入 9 等默默當方式 0，腳本寫錯無從察覺，
    改明確報錯（錯誤形式推定）。"""
    direction = _int(v) if v is not None else 0
    if direction not in allowed:
        raise PluginError("%s.%s 查找方式應為 %s，收到 %s"
                          % (plugin, method,
                             "/".join(str(a) for a in allowed), direction))
    return direction


def _trace(engine, text):
    fn = getattr(engine, "trace", None)
    if callable(fn):
        try:
            fn(str(text))
        except Exception:
            pass


def _tip(engine, text):
    fn = getattr(engine, "show_tip", None)
    if callable(fn):
        try:
            fn(str(text))
            return
        except Exception:
            pass
    _trace(engine, text)


def _backend(engine):
    backend = getattr(engine, "backend", None)
    if backend is None:
        raise PluginError("尚未連接鍵盤滑鼠螢幕裝置，無法執行此插件命令")
    return backend


def _resolve(engine, path):
    """Step14K（E轉交）：與引擎 _resolve_win_path 同一映射。

    非 Windows 時反斜線→斜線、`C:\\x`→`<base_dir>/C/x`、相對路徑
    以 base_dir 為基準；原實作把 `C:\\` 當相對路徑產生字面檔名，
    File/Pic/ColorEx/Encrypt 等插件與引擎 LogStart/FSO 不一致。
    引擎函數延遲 import 避免循環（qm_engine 延遲 import 本模組）。
    """
    path = _str(path)
    if not path:
        return path
    base = getattr(engine, "base_dir", "") or ""
    try:
        from qm_engine import _resolve_win_path
        return _resolve_win_path(path, base)
    except Exception:
        if os.path.isabs(path):
            return path
        return os.path.join(base, path) if base else path


def _read_text_file(path):
    data = open(path, "rb").read()
    # Big5/GBK 互通亂碼問題：共用 qm_script 常用字評分解碼
    from qm_script import decode_text
    return decode_text(data)


def _write_text_file(path, text, append=False):
    # 存檔優先 Big5 以利與原版互通，無法編碼時用 UTF-8
    try:
        data = text.encode("big5")
    except UnicodeEncodeError:
        data = text.encode("utf-8")
    mode = "ab" if append else "wb"
    parent = os.path.dirname(os.path.abspath(path))
    os.makedirs(parent, exist_ok=True)
    with open(path, mode) as f:
        f.write(data)


def _parse_bgr(color):
    """BGR 字串 -> (r,g,b)；接受帶 &H 前綴或數字。"""
    if isinstance(color, (int, float)):
        c = int(color)
        return (c & 0xFF, (c >> 8) & 0xFF, (c >> 16) & 0xFF)
    s = _str(color).strip().upper()
    if s.startswith("&H"):
        s = s[2:]
    s = s.zfill(6)[-6:]
    try:
        b, g, r = int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16)
    except ValueError:
        raise PluginError("顏色格式錯誤：「%s」（應為 BGR 十六進位，如 0000FF）" % color)
    return (r, g, b)


def _bgr(r, g, b):
    return "%02X%02X%02X" % (int(b) & 0xFF, int(g) & 0xFF, int(r) & 0xFF)


def _f32(v):
    import struct as _st
    return _st.unpack("f", _st.pack("f", float(v)))[0]


def _thr100(sim):
    """清單30證實（Color.dll 0x1000272f）：thr=trunc((1-sim)*100)，
    sim 為 float(R4) 先轉單精度（0.9f 使 thr=10 非 9）。"""
    return int((1.0 - _f32(sim)) * 100)


def _color_match(px_bgr, target_rgb, sim):
    """Color/ColorEx 多點/CountColor（證實 0x100027b2）：
    RGB 絕對差總和 <= trunc((1-sim)*100)。"""
    return (abs(px_bgr[2] - target_rgb[0]) +
            abs(px_bgr[1] - target_rgb[1]) +
            abs(px_bgr[0] - target_rgb[2])) <= _thr100(sim)


def _shape_match(px_bgr, target_rgb, sim):
    """FindShape（證實 0x100022c0）：每通道差 <= trunc((1-sim)*100)。"""
    thr = _thr100(sim)
    return (abs(px_bgr[2] - target_rgb[0]) <= thr and
            abs(px_bgr[1] - target_rgb[1]) <= thr and
            abs(px_bgr[0] - target_rgb[2]) <= thr)


def _find_color_in(data, w, h, x1, y1, x2, y2, color, sim=1.0, direction=0,
                   mode="bkgnd"):
    """在 BGR bytes 圖中找色，回傳 (x,y) 或 (-1,-1)。
    direction：0 左上→右下、1 右下→左上、2 中心向外（近似以距中心排序）。

    Step5 效能：sim>=1 精確比對時以 bytes.find 找 BGR 三位元組候選
    （比照 FindPic 優化），再驗證像素對齊與範圍；全螢幕 1920x1080
    由約 1300ms 降至毫秒級。sim<1 容差比對改逐列內聯掃描，
    不再先建全部座標清單。"""
    target = _parse_bgr(color)          # (r,g,b)
    # 清單29：原生找色加速（qm_native.dll），不可用退回下方 Python；
    # 相似度容差語意與 Python 版一致（公式仍為推定，見 docstring）
    try:
        import qm_native
        if mode != "bkgnd":
            raise RuntimeError("color mode: python path")
        hit = qm_native.native_find_color(
            data, w, h, x1, y1, x2, y2, target,
            int(max(0.0, (1.0 - float(sim))) * 255), direction)
        if hit is not None:
            return hit
    except Exception:
        pass
    x1, y1 = max(0, x1), max(0, y1)
    x2, y2 = min(w - 1, x2), min(h - 1, y2)
    if x2 < x1 or y2 < y1 or w <= 0 or h <= 0:
        return (-1, -1)
    if float(sim) >= 1.0 and direction in (0, 1):
        needle = bytes((target[2], target[1], target[0]))   # BGR
        lo = (y1 * w + x1) * 3
        hi = (y2 * w + x2) * 3 + 3
        if direction == 0:
            pos = data.find(needle, lo, hi)
            while pos != -1:
                if pos % 3 == 0:
                    px = (pos // 3) % w
                    py = (pos // 3) // w
                    if x1 <= px <= x2 and y1 <= py <= y2:
                        return (px, py)
                pos = data.find(needle, pos + 1, hi)
        else:
            pos = data.rfind(needle, lo, hi)
            while pos != -1:
                if pos % 3 == 0:
                    px = (pos // 3) % w
                    py = (pos // 3) // w
                    if x1 <= px <= x2 and y1 <= py <= y2:
                        return (px, py)
                pos = data.rfind(needle, lo, pos)
        return (-1, -1)
    # 清單30：bkgnd 每通道 <= trunc((1-sim)*255)（BkgndColor 0x100019ac）；
    # color 總和 <= trunc((1-sim)*100)（Color 0x1000272f）
    tol = int((1.0 - float(sim)) * 255) if mode == "bkgnd" else _thr100(sim)
    tr, tg, tb = target

    def _hit(i):
        if mode == "bkgnd":
            return (abs(data[i + 2] - tr) <= tol and
                    abs(data[i + 1] - tg) <= tol and
                    abs(data[i] - tb) <= tol)
        return (abs(data[i + 2] - tr) + abs(data[i + 1] - tg) +
                abs(data[i] - tb)) <= tol
    if direction == 2:
        cx, cy = (x1 + x2) / 2.0, (y1 + y2) / 2.0
        points = [(x, y) for y in range(y1, y2 + 1)
                  for x in range(x1, x2 + 1)]
        points.sort(key=lambda p: (p[0] - cx) ** 2 + (p[1] - cy) ** 2)
        for x, y in points:
            i = (y * w + x) * 3
            if _hit(i):
                return (x, y)
        return (-1, -1)
    ys = range(y2, y1 - 1, -1) if direction == 1 else range(y1, y2 + 1)
    for y in ys:
        row = y * w * 3
        xs = range(x2, x1 - 1, -1) if direction == 1 else range(x1, x2 + 1)
        for x in xs:
            i = row + x * 3
            if _hit(i):
                return (x, y)
    return (-1, -1)


def _parse_bmp(data):
    """解析未壓縮 BMP（8/24/32bpp），回傳 (寬,高,BGR bytes 由上而下, alpha)。

    alpha 為 bytes 或 None（32bpp 第四位元組視為 alpha；全不透明時回 None，
    避免舊 BMP 的保留位元組 0 被誤判成全透明）。
    """
    if len(data) < 54 or data[:2] != b"BM":
        raise PluginError("圖片不是 BMP 格式（找圖支援 BMP 與 PNG）")
    offset = struct.unpack_from("<I", data, 10)[0]
    header_size = struct.unpack_from("<I", data, 14)[0]
    if header_size < 40:
        raise PluginError("不支援的 BMP 格式（表頭太舊）")
    w = struct.unpack_from("<i", data, 18)[0]
    h_raw = struct.unpack_from("<i", data, 22)[0]
    bpp = struct.unpack_from("<H", data, 28)[0]
    compression = struct.unpack_from("<I", data, 30)[0]
    if compression != 0 or bpp not in (8, 24, 32):
        raise PluginError("BMP 格式不支援（需未壓縮 8/24/32 位元，目前 %d 位元、壓縮 %d）"
                          % (bpp, compression))
    if w <= 0 or h_raw == 0:
        raise PluginError("BMP 尺寸不正確：%dx%d" % (w, h_raw))
    top_down = h_raw < 0
    h = abs(h_raw)
    palette = []
    if bpp == 8:
        colors_used = struct.unpack_from("<I", data, 46)[0] or 256
        pal_off = 14 + header_size
        for i in range(colors_used):
            chunk = data[pal_off + i * 4:pal_off + i * 4 + 3]
            if len(chunk) < 3:
                break
            palette.append(chunk)          # BGR 順序
    bytes_pp = bpp // 8
    row_size = ((w * bytes_pp + 3) // 4) * 4
    out = bytearray(w * h * 3)
    alpha = bytearray(w * h) if bpp == 32 else None
    for row in range(h):
        src_row = row if top_down else (h - 1 - row)
        base = offset + src_row * row_size
        for col in range(w):
            j = (row * w + col) * 3
            if bpp == 8:
                idx = data[base + col] if base + col < len(data) else 0
                out[j:j + 3] = palette[idx] if idx < len(palette) \
                    else b"\x00\x00\x00"
            else:
                i = base + col * bytes_pp
                out[j:j + 3] = data[i:i + 3]  # BMP 本身即 BGR 順序
                if alpha is not None:
                    alpha[row * w + col] = data[i + 3] if i + 3 < len(data) \
                        else 255
    if alpha is not None and not any(alpha):
        alpha = None        # 舊 BMP 保留位元組全 0：視為不透明
    return (w, h, bytes(out), bytes(alpha) if alpha is not None else None)


_PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
_PNG_CHANNELS = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}   # 灰階/RGB/調色盤/灰+alpha/RGBA
_PNG_DEPTHS = {0: (1, 2, 4, 8, 16), 2: (8, 16), 3: (1, 2, 4, 8),
               4: (8, 16), 6: (8, 16)}
# Adam7 七個 pass：(起始x, 起始y, x步進, y步進)
_PNG_ADAM7 = ((0, 0, 8, 8), (4, 0, 8, 8), (0, 4, 4, 8), (2, 0, 4, 4),
              (0, 2, 2, 4), (1, 0, 2, 2), (0, 1, 1, 2))


def _png_unfilter(raw, pos, pw, ph, row_bytes, filter_bpp):
    """還原一個 pass 的逐列濾波，回傳 (列 bytes 清單, 新 pos)。"""
    rows = []
    prev = bytearray(row_bytes)
    for _y in range(ph):
        if pos + 1 + row_bytes > len(raw):
            raise PluginError("PNG 資料不完整（影像資料不足）")
        ftype = raw[pos]
        line = bytearray(raw[pos + 1:pos + 1 + row_bytes])
        pos += 1 + row_bytes
        if ftype == 0:
            pass
        elif ftype == 1:                    # Sub
            for i in range(filter_bpp, row_bytes):
                line[i] = (line[i] + line[i - filter_bpp]) & 0xFF
        elif ftype == 2:                    # Up
            for i in range(row_bytes):
                line[i] = (line[i] + prev[i]) & 0xFF
        elif ftype == 3:                    # Average
            for i in range(row_bytes):
                left = line[i - filter_bpp] if i >= filter_bpp else 0
                line[i] = (line[i] + ((left + prev[i]) >> 1)) & 0xFF
        elif ftype == 4:                    # Paeth
            for i in range(row_bytes):
                a = line[i - filter_bpp] if i >= filter_bpp else 0
                b = prev[i]
                c = prev[i - filter_bpp] if i >= filter_bpp else 0
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                pred = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                line[i] = (line[i] + pred) & 0xFF
        else:
            raise PluginError("PNG 濾波型別不正確：%d" % ftype)
        rows.append(bytes(line))
        prev = line
    return rows, pos


def _parse_png(data):
    """自寫 PNG 解碼（zlib），回傳 (寬,高,BGR bytes 由上而下, alpha bytes|None)。

    支援色彩型別 0/2/3/4/6、位元深度 1/2/4/8/16（依型別）、tRNS 透明、
    Adam7 隔行。alpha=0 的像素由找圖端視為透明。
    """
    if len(data) < 8 or data[:8] != _PNG_SIGNATURE:
        raise PluginError("圖片不是 PNG 格式（找圖支援 BMP 與 PNG）")
    pos = 8
    ihdr = None
    palette = []                    # [(r,g,b)]
    trns = None
    idat = bytearray()
    while pos + 8 <= len(data):
        length = struct.unpack_from(">I", data, pos)[0]
        ctype = data[pos + 4:pos + 8]
        chunk = data[pos + 8:pos + 8 + length]
        if len(chunk) < length:
            raise PluginError("PNG 資料不完整（區塊截斷）")
        pos += 12 + length          # 長度+型別+資料+CRC（CRC 不驗證）
        if ctype == b"IHDR":
            ihdr = chunk
        elif ctype == b"PLTE":
            palette = [(chunk[i], chunk[i + 1], chunk[i + 2])
                       for i in range(0, len(chunk) - 2, 3)]
        elif ctype == b"tRNS":
            trns = chunk
        elif ctype == b"IDAT":
            idat += chunk
        elif ctype == b"IEND":
            break
    if ihdr is None or len(ihdr) < 13:
        raise PluginError("PNG 缺少 IHDR 表頭")
    if not idat:
        raise PluginError("PNG 缺少影像資料（IDAT）")
    w, h = struct.unpack_from(">II", ihdr, 0)
    depth, color_type = ihdr[8], ihdr[9]
    compression, filter_method, interlace = ihdr[10], ihdr[11], ihdr[12]
    if color_type not in _PNG_CHANNELS:
        raise PluginError("PNG 色彩型別不支援：%d" % color_type)
    if depth not in _PNG_DEPTHS[color_type]:
        raise PluginError("PNG 位元深度不支援：型別 %d、深度 %d"
                          % (color_type, depth))
    if compression != 0 or filter_method != 0 or interlace not in (0, 1):
        raise PluginError("PNG 壓縮/濾波/隔行方式不支援")
    if w <= 0 or h <= 0 or w > 20000 or h > 20000 or w * h > 64000000:
        raise PluginError("PNG 尺寸不正確或過大：%dx%d" % (w, h))
    if color_type == 3 and not palette:
        raise PluginError("PNG 調色盤圖片缺少 PLTE")
    try:
        raw = zlib.decompress(bytes(idat))
    except zlib.error as exc:
        raise PluginError("PNG 影像資料解壓失敗：%s" % exc)
    channels = _PNG_CHANNELS[color_type]
    bits_per_pixel = channels * depth
    filter_bpp = max(1, (bits_per_pixel + 7) // 8)
    has_alpha = color_type in (4, 6) or trns is not None
    out = bytearray(w * h * 3)
    alpha = bytearray(b"\xff" * (w * h)) if has_alpha else None
    # tRNS 透明值（原始樣本值）
    trns_gray = trns_rgb = None
    trns_alpha = None
    if trns is not None:
        if color_type == 3:
            trns_alpha = trns
        elif color_type == 0 and len(trns) >= 2:
            trns_gray = struct.unpack_from(">H", trns, 0)[0]
        elif color_type == 2 and len(trns) >= 6:
            trns_rgb = struct.unpack_from(">HHH", trns, 0)

    def samples(row, count):
        """一列 bytes -> 每像素的原始樣本 tuple 清單。"""
        if depth == 8:
            return [tuple(row[i * channels:(i + 1) * channels])
                    for i in range(count)]
        if depth == 16:
            return [tuple(struct.unpack_from(">H", row,
                                             (i * channels + c) * 2)[0]
                          for c in range(channels))
                    for i in range(count)]
        # depth 1/2/4：單通道，位元由高到低打包
        values = []
        mask = (1 << depth) - 1
        per_byte = 8 // depth
        for byte in row:
            for shift in range(8 - depth, -1, -depth):
                values.append(((byte >> shift) & mask,))
                if len(values) >= count:
                    return values
        return values

    def to8(value):
        if depth == 16:
            return value >> 8
        if depth == 8:
            return value
        return value * 255 // ((1 << depth) - 1)

    passes = _PNG_ADAM7 if interlace == 1 else ((0, 0, 1, 1),)
    pos = 0
    for x0, y0, xstep, ystep in passes:
        pw = (w - x0 + xstep - 1) // xstep if w > x0 else 0
        ph = (h - y0 + ystep - 1) // ystep if h > y0 else 0
        if pw <= 0 or ph <= 0:
            continue
        row_bytes = (pw * bits_per_pixel + 7) // 8
        rows, pos = _png_unfilter(raw, pos, pw, ph, row_bytes, filter_bpp)
        for py, row in enumerate(rows):
            y = y0 + py * ystep
            for px, sample in enumerate(samples(row, pw)):
                x = x0 + px * xstep
                idx = y * w + x
                j = idx * 3
                if color_type == 0:
                    g = to8(sample[0])
                    out[j] = out[j + 1] = out[j + 2] = g
                    if trns_gray is not None and sample[0] == trns_gray:
                        alpha[idx] = 0
                elif color_type == 4:
                    g = to8(sample[0])
                    out[j] = out[j + 1] = out[j + 2] = g
                    alpha[idx] = to8(sample[1])
                elif color_type == 3:
                    pi = sample[0]
                    if pi >= len(palette):
                        raise PluginError("PNG 調色盤索引超出範圍：%d" % pi)
                    r, g, b = palette[pi]
                    out[j], out[j + 1], out[j + 2] = b, g, r
                    if trns_alpha is not None:
                        alpha[idx] = trns_alpha[pi] if pi < len(trns_alpha) \
                            else 255
                elif color_type == 2:
                    r, g, b = (to8(sample[0]), to8(sample[1]), to8(sample[2]))
                    out[j], out[j + 1], out[j + 2] = b, g, r
                    if trns_rgb is not None and sample == trns_rgb:
                        alpha[idx] = 0
                else:               # 6 RGBA
                    r, g, b = (to8(sample[0]), to8(sample[1]), to8(sample[2]))
                    out[j], out[j + 1], out[j + 2] = b, g, r
                    alpha[idx] = to8(sample[3])
    return (w, h, bytes(out), bytes(alpha) if alpha is not None else None)


def parse_image(data):
    """找圖圖片共用解析（引擎與插件共用）：BMP 或 PNG。

    回傳 (寬, 高, BGR bytes 由上而下, alpha bytes|None)；
    alpha=0 或洋紅 (255,0,255) 像素在找圖時視為透明。
    """
    if data[:8] == _PNG_SIGNATURE:
        return _parse_png(data)
    if data[:2] == b"BM":
        return _parse_bmp(data)
    raise PluginError("圖片格式不支援（找圖支援 BMP 與 PNG）")


# 對外別名（引擎/測試可直接引用）
parse_png = _parse_png
parse_bmp = _parse_bmp


def _make_bmp(w, h, bgr):
    """由 BGR bytes（由上而下）組出 24bpp BMP bytes。"""
    row_size = ((w * 3 + 3) // 4) * 4
    pad = row_size - w * 3
    img_size = row_size * h
    header = struct.pack("<2sIHHI", b"BM", 54 + img_size, 0, 0, 54)
    dib = struct.pack("<IiiHHIIiiII", 40, w, h, 1, 24, 0, img_size,
                      2835, 2835, 0, 0)
    rows = []
    for row in range(h - 1, -1, -1):  # BMP 預設由下而上
        rows.append(bgr[row * w * 3:(row + 1) * w * 3] + b"\x00" * pad)
    return header + dib + b"".join(rows)


def _load_pic(engine, path):
    """載入找圖圖片（BMP/PNG），支援 Attachment:\\檔名。"""
    path = _str(path)
    if path.lower().startswith("attachment:"):
        name = path.split(":", 1)[1].lstrip("\\/")
        attachments = getattr(engine, "attachments", None) or {}
        for key, data in attachments.items():
            if os.path.basename(key).lower() == \
                    os.path.basename(name).lower():
                return parse_image(data)
        raise PluginError("附件中找不到圖片：「%s」" % name)
    full = _resolve(engine, path)
    if not os.path.isfile(full):
        # 找不到檔案時再試附件同名檔（與引擎 FindPic 一致）
        attachments = getattr(engine, "attachments", None) or {}
        for key, data in attachments.items():
            if os.path.basename(key).lower() == \
                    os.path.basename(path).lower():
                return parse_image(data)
        raise PluginError("找不到圖片檔案：「%s」" % path)
    with open(full, "rb") as f:
        return parse_image(f.read())


def _find_pic_in(screen, sw, sh, x1, y1, x2, y2, pic, sim, direction=0):
    """在 BGR bytes 圖中找圖，回傳左上角 (x,y) 或 (-1,-1)。

    direction：0 左上→右下、1 右下→左上（ColorEx/Bkgnd 查找方式）。
    相似度 >= 1 時以模板首個非透明列的連續像素段 bytes.find 找候選加速，
    結果與逐點掃描相同。alpha=0 與洋紅 (255,0,255) 像素視為透明不比對。
    pic 為 parse_image 的 (寬,高,BGR,alpha)，也接受舊式三元組。

    相似度演算法（Step13N 對齊，引擎 qm_engine._find_pic 與此處一致）：
    證據僅 STRING 61933「相似度：0.5到1之間，1為最相似」與範例 0.9，
    原版公式無證據。採推定：每通道容差 tol=int((1-sim)*255)（sim 先
    夾 0~1），模板每個非透明像素的 B/G/R 三通道差皆 <= tol 才算符合
    （與 FindColorEx 單色相似度同為容差語意）。舊插件版另加「允許
    (1-sim) 比例壞像素」與容差雙重放寬、與引擎版不一致，已移除。
    """
    pw, ph, pdata = pic[0], pic[1], pic[2]
    alpha = pic[3] if len(pic) > 3 else None
    # 清單30證實（ColorEx FindPic 0x10002460）：壞像素制
    # N=trunc((1-sim)*面積)，單像素總和差>=24 為壞，允許約 7N/8
    # （五階段抽樣門檻等效推定）；透明色=四角同色自動偵測；
    # 候選範圍嚴格 <（等大/最後列行找不到，原版行為）；永遠正向。
    sim = float(sim)
    tol = int((1.0 - sim) * 255)  # 僅精確快速路徑判斷用
    # 清單29：原生找圖加速，語意與下方 Python 版一致（推定公式不變）
    direction = 0  # 原版丟棄 iType 永遠正向（證實 wrapper 0x100013b0）
    try:
        raise RuntimeError("findpic semantics updated list30")
        import qm_native
        hit = qm_native.native_find_pic(
            screen, sw, sh, x1, y1, x2, y2, pic, tol, direction)
        if hit is not None:
            return hit
    except Exception:
        pass
    # 透明色：四角同色則該色透明（證實 0x10002745）；alpha=0 亦跳過
    # （PNG 擴充保留）；洋紅不再自動透明（原版無此規則）
    corners = [pdata[0:3], pdata[(pw - 1) * 3:(pw - 1) * 3 + 3],
               pdata[(ph - 1) * pw * 3:(ph - 1) * pw * 3 + 3],
               pdata[(ph * pw - 1) * 3:(ph * pw - 1) * 3 + 3]] if pw and ph else []
    trans = corners[0] if corners and all(c == corners[0] for c in corners) else None
    checks = []
    for i in range(pw * ph):
        if alpha is not None and alpha[i] == 0:
            continue
        pi = i * 3
        if trans is not None and pdata[pi:pi + 3] == trans:
            continue
        checks.append((i % pw, i // pw, pi))
    if not checks:
        return (-1, -1)
    # 嚴格 <：候選左上 < 區域寬-圖寬（證實 0x100027e4）
    max_ox = min(sw - pw, x2 - pw + 1) - 1
    max_oy = min(sh - ph, y2 - ph + 1) - 1
    min_ox, min_oy = max(0, x1), max(0, y1)
    if max_ox < min_ox or max_oy < min_oy:
        return (-1, -1)

    bad_allow = int((1.0 - sim) * pw * ph) * 7 // 8
    if sim >= 1.0:
        bad_allow = 0

    def verify(ox, oy):
        bad = 0
        for dx, dy, pi in checks:
            si = ((oy + dy) * sw + ox + dx) * 3
            if (abs(screen[si] - pdata[pi]) +
                    abs(screen[si + 1] - pdata[pi + 1]) +
                    abs(screen[si + 2] - pdata[pi + 2])) >= 24:
                bad += 1
                if bad > bad_allow:
                    return False
        return True

    if tol == 0:
        # 精確比對：模板首個非透明列的連續非透明像素段做 bytes.find 找候選
        anchor_y = checks[0][1]
        run_x = checks[0][0]
        check_set = {(dx, dy) for dx, dy, _pi in checks}
        run_len = 0
        while (run_x + run_len, anchor_y) in check_set:
            run_len += 1
        start = (anchor_y * pw + run_x) * 3
        pattern = pdata[start:start + run_len * 3]
        row_len = sw * 3
        rows = range(min_oy, max_oy + 1)
        if direction == 1:
            rows = range(max_oy, min_oy - 1, -1)
        for oy in rows:
            row_off = (oy + anchor_y) * row_len
            row = screen[row_off:row_off + row_len]
            candidates = []
            pos = row.find(pattern)
            while pos >= 0:
                if pos % 3 == 0:
                    ox = pos // 3 - run_x
                    if min_ox <= ox <= max_ox:
                        candidates.append(ox)
                pos = row.find(pattern, pos + 1)
            if direction == 1:
                candidates.reverse()
            for ox in candidates:
                if verify(ox, oy):
                    return (ox, oy)
        return (-1, -1)
    oy_range = range(min_oy, max_oy + 1)
    ox_range = range(min_ox, max_ox + 1)
    if direction == 1:
        oy_range = range(max_oy, min_oy - 1, -1)
        ox_range = range(max_ox, min_ox - 1, -1)
    for oy in oy_range:
        for ox in ox_range:
            if verify(ox, oy):
                return (ox, oy)
    return (-1, -1)


def _capture_region(engine, backend, x1, y1, x2, y2):
    """擷取區域；ColorEx 已 PrintScreen 截圖且本次呼叫來自 ColorEx 時，
    改從截圖快照裁切（ColorEx.ini「屏幕範圍截圖[圖片下標]」＋
    「釋放屏幕截圖信息」顯示截圖為有狀態資源，後續找色/找圖應以
    截圖為準；快照外座標補黑，語意為推定）。其餘即時擷取。"""
    snap = getattr(engine, "_colorex_snapshot", None)
    if not snap or not getattr(engine, "_colorex_use_snapshot", False):
        return backend.capture_region(x1, y1, x2, y2)
    ox, oy, sw, sh, data = snap[0], snap[1], snap[2], snap[3], snap[4]
    w, h = x2 - x1 + 1, y2 - y1 + 1
    out = bytearray(w * h * 3)
    for yy in range(h):
        sy = y1 + yy - oy
        if not (0 <= sy < sh):
            continue
        sx0 = max(0, x1 - ox)
        sx1 = min(sw - 1, x2 - ox)
        if sx1 < sx0:
            continue
        src = (sy * sw + sx0) * 3
        dst = (yy * w + (sx0 + ox - x1)) * 3
        out[dst:dst + (sx1 - sx0 + 1) * 3] = data[src:src + (sx1 - sx0 + 1) * 3]
    return w, h, bytes(out)


# ---------- Color / ColorEx 顏色插件 ----------
def _color_plugin(engine, method, refs):
    v = _vals(refs)
    m = method.lower()
    # Color.ini 純轉換（GetRGB/ColorToRGB/ColorToHSL）不需螢幕後端，
    # 其餘取色/找色才取 backend（Step12 ini 核對）
    backend = None if m in ("getrgb", "rgbtocolor", "getcolor",
                             "colortorgb", "colortohsl", "free",
                             "releasecapture", "freecapture",
                             "release") else _backend(engine)
    if m in ("getrgb", "rgbtocolor", "getcolor"):
        # GetRGB(R<10進制>,G<10進制>,B<10進制>)[返回16進制顏色]（Color.ini）；
        # 分量超出 0~255 時夾值（推定，比照 VB RGB 函數），不以 &0xFF 繞回
        # 清單30證實：GetRGB 不夾值，分量取位元組（_bgr 已 &0xFF）
        return _bgr(_int(v[0]), _int(v[1]), _int(v[2]))
    if m == "colortorgb":  # ColorToRGB(顏色,R,G,B) ByRef 輸出
        r, g, b = _parse_bgr(v[0])
        if len(refs) >= 4:
            refs[1].value, refs[2].value, refs[3].value = r, g, b
        return _bgr(r, g, b)
    if m == "colortohsl":  # 清單30證實：H/S/L 皆 0~240、+0.5 截斷，灰階 H=160
        r, g, b = _parse_bgr(v[0])
        if r == g == b:
            hv, sv = 160, 0
            lv = int(r / 255.0 * 240 + 0.5)
        else:
            h, l, s = colorsys.rgb_to_hls(r / 255.0, g / 255.0, b / 255.0)
            hv = int(h * 240 + 0.5) % 240
            sv, lv = int(s * 240 + 0.5), int(l * 240 + 0.5)
        if len(refs) >= 4:
            refs[1].value, refs[2].value, refs[3].value = hv, sv, lv
        return "%d|%d|%d" % (hv, sv, lv)
    if m == "getpixelcolor":
        # Color.ini「得到指定點顏色(屏幕X坐標,屏幕Y坐標,模式)」：模式
        # 取值 ini 未載明、範例未用此法；省略/0 為一般取色，非 0 模式
        # 無證據不編造語意，降級同 0 並提示（推定/降級明標）
        mode = v[2] if len(v) > 2 else None
        if mode not in (None, "", 0, "0"):
            _trace(engine, "Color.GetPixelColor（得到指定點顏色）模式 %s "
                   "無原版證據，降級以模式 0 取色" % _str(mode))
        return backend.get_pixel_color(_int(v[0]), _int(v[1]))
    if m == "countcolor":  # CountColor(x1,y1,x2,y2,顏色,相似度)
        x1, y1, x2, y2 = _region(v)
        sim = _sim(v[5], lo=0.3) if len(v) > 5 else 0.9
        w, h, data = _capture_region(engine, backend, x1, y1, x2, y2)
        target = _parse_bgr(v[4])
        count = 0
        for i in range(0, w * h * 3, 3):
            if _color_match(data[i:i + 3], target, sim):
                count += 1
        return count if count > 0 else -1  # 證實：找不到回 -1 非 0
    if m in ("findcolor", "findcolorex", "findcentercolor"):
        x1, y1, x2, y2 = _region(v)
        sim, direction = 1.0, 0
        if m == "findcolorex":
            direction = _direction(v[5] if len(v) > 5 else None,
                                   (0, 1, 2), "Color", method)
            sim = _sim(v[6], lo=0.3) if len(v) > 6 else 0.9
        if m == "findcentercolor":
            direction = 2
        w, h, data = _capture_region(engine, backend, x1, y1, x2, y2)
        fx, fy = _find_color_in(data, w, h, 0, 0, w - 1, h - 1, v[4], sim, direction)
        if fx < 0:
            return "-1|-1"
        return "%d|%d" % (fx + x1, fy + y1)
    if m in ("findmuticolor", "findmulticolor", "findmuticolorex",
             "findmulticolorex"):
        # FindMutiColor(x1,y1,x2,y2,起點顏色,"dx|dy|顏色,...",相似度[,方向])
        # FindMutiColorEx 同參數帶查找方式（證據：Color.ini 區域多點找色
        # 查找方向版、Color.dll 字串 FindMutiColorEx）
        x1, y1, x2, y2 = _region(v)
        sim = _sim(v[6], lo=0.3) if len(v) > 6 else 0.9
        # 清單30證實：多點 iType 1=正向 0=反向 其他不搜尋；
        # FindMutiColor 固定正向，Ex 才讀 iType（省略推定正向）
        if m.endswith("ex"):
            itype = _int(v[7]) if len(v) > 7 else 1
            if itype not in (0, 1):
                return "-1|-1"
            direction = 1 if itype == 0 else 0
        else:
            direction = 0
        offsets = []
        for part in _str(v[5]).split(","):
            bits = part.strip().split("|")
            if len(bits) == 3:
                # 負色=不等於該色（證實偏移檢查 setl 反轉）
                neg = bits[2].strip().startswith("-")
                offsets.append((_int(bits[0]), _int(bits[1]),
                                _parse_bgr(bits[2].strip().lstrip("-")), neg))
        if not offsets:
            # 清單14C：Color.ini 偏移點顏色組為必填特徵串；原空串/
            # 無效格式退化成單點找色假找到起點色，回未找到（推定）
            return "-1|-1"
        w, h, data = _capture_region(engine, backend, x1, y1, x2, y2)
        first = _parse_bgr(v[4])
        points = [(x, y) for y in range(h) for x in range(w)]
        if direction == 1:
            points.reverse()
        for x, y in points:
            i = (y * w + x) * 3
            if not _color_match(data[i:i + 3], first, sim):
                continue
            good = True
            for dx, dy, target, neg in offsets:
                px, py = x + dx, y + dy
                if not (0 <= px < w and 0 <= py < h):
                    good = False
                    break
                j = (py * w + px) * 3
                hit = _color_match(data[j:j + 3], target, sim)
                if hit == neg:
                    good = False
                    break
            if good:
                return "%d|%d" % (x + x1, y + y1)
        return "-1|-1"
    if m == "findshape":
        # FindShape(x1,y1,x2,y2,"dx|dy|1或0,...",相似度[,查找方式])：
        # 1=與起點同色、0=不同色；查找方式 1=右下往左上（ColorEx.ini）
        x1, y1, x2, y2 = _region(v)
        sim = _sim(v[5], lo=0.3) if len(v) > 5 else 0.9
        direction = 0  # 證實：FindShape iType 忽略永遠正向
        offsets = []
        for part in _str(v[4]).split(","):
            bits = part.strip().split("|")
            if len(bits) == 3:
                offsets.append((_int(bits[0]), _int(bits[1]), _int(bits[2])))
        if not offsets:
            # 清單14C：Color.ini 偏移形狀組為必填特徵串；原空串
            # 無條件符合回區域左上角假找到，回未找到（推定）
            return "-1|-1"
        w, h, data = _capture_region(engine, backend, x1, y1, x2, y2)
        points = [(x, y) for y in range(h) for x in range(w)]
        if direction == 1:
            points.reverse()
        for x, y in points:
            i = (y * w + x) * 3
            base = (data[i + 2], data[i + 1], data[i])  # 轉 RGB
            good = True
            for dx, dy, flag in offsets:
                px, py = x + dx, y + dy
                if not (0 <= px < w and 0 <= py < h):
                    good = False
                    break
                j = (py * w + px) * 3
                same = _shape_match(data[j:j + 3], base, sim)
                if same != bool(flag):
                    good = False
                    break
            if good:
                return "%d|%d" % (x + x1, y + y1)
        return "-1|-1"
    if m in ("findpic", "findpicex"):
        # ColorEx.FindPic(x1,y1,x2,y2,圖片,相似度,查找方式)：回傳 "x|y"
        # （查找方式見 ColorEx.ini：0 左上往右下、1 右下往左上，推定）
        x1, y1, x2, y2 = _region(v)
        sim = _sim(v[5], lo=0.5) if len(v) > 5 else 0.9
        direction = 0  # 證實：FindPic iType 丟棄
        pic = _load_pic(engine, v[4])
        w, h, data = _capture_region(engine, backend, x1, y1, x2, y2)
        fx, fy = _find_pic_in(data, w, h, 0, 0, w - 1, h - 1, pic, sim,
                               direction)
        if fx < 0:
            return "-1|-1"
        return "%d|%d" % (fx + x1, fy + y1)
    if m in ("capture", "printscreen", "screencapture"):
        # 截圖：ColorEx.PrintScreen 由 _colorex_plugin 攔截存快照並回
        # 圖片下標；此處為 Color/Pic 別名路徑，擷取後回傳 1，
        # 若有第 5 參數路徑則另存 BMP。
        x1, y1, x2, y2 = _region(v)
        w, h, data = _capture_region(engine, backend, x1, y1, x2, y2)
        if len(v) > 4 and _str(v[4]):
            path = _resolve(engine, v[4])
            parent = os.path.dirname(os.path.abspath(path))
            os.makedirs(parent, exist_ok=True)
            open(path, "wb").write(_make_bmp(w, h, data))
        return 1
    if m in ("releasecapture", "freecapture", "release", "free"):
        # ColorEx.Free 釋放屏幕截圖信息（證據：ColorEx.ini、ColorEx.dll 字串 Free）
        return 1
    raise _unknown_method("Color", method)


# ---------- File 文件插件 ----------
_open_files = {}      # 代碼 -> 二進位檔案物件
_next_file_id = [1]


def _file_plugin(engine, method, refs):
    v = _vals(refs)
    m = method.lower()
    if m == "openfile":  # OpenFile(路徑) -> 檔案代碼（不存在則建立）
        # 清單34C 證實（File.dll 0x10001c20）：CreateFileA(GENERIC_
        # READ|WRITE, share0, OPEN_ALWAYS, FILE_ATTRIBUTE_NORMAL)，
        # 不建父目錄，失敗（空路徑/資料夾/父目錄不存在）回 -1
        # （INVALID_HANDLE_VALUE），不報錯。
        if not _str(v[0]).strip():
            return -1
        path = _resolve(engine, v[0])
        if os.path.isdir(path):
            return -1
        try:
            f = open(path, "r+b") if os.path.exists(path) \
                else open(path, "w+b")
        except OSError:
            return -1
        fid = _next_file_id[0]
        _next_file_id[0] += 1
        _open_files[fid] = f
        return fid

    def _handle(idx=0):
        # 清單34C：原版直接把句柄交 WinAPI，無效句柄各法回
        # 失敗值（Close 0/Read ""/Write 0/Seek 恆1），不報錯。
        return _open_files.get(_int(v[idx]))

    if m == "closefile":  # CloseHandle BOOL（0x10001c40）
        f = _handle()
        if f is None:
            return 0
        f.close()
        del _open_files[_int(v[0])]
        return 1
    if m == "seekfile":  # SetFilePointer(h,pos,0,FILE_BEGIN)，恆回1
        f = _handle()    # （0x10001700）；負位置失敗不移動
        if f is not None and _int(v[1]) >= 0:
            f.seek(_int(v[1]))
        return 1
    if m == "readfile":  # ReadFile(代碼, 位元組數)（0x10001b10）
        f = _handle()
        if f is None or _int(v[1]) < 0:
            return ""
        data = f.read(_int(v[1]))
        for enc in ("big5", "gbk", "utf-8"):
            try:
                return data.decode(enc)
            except UnicodeDecodeError:
                continue
        return data.decode("utf-8", "replace")
    if m == "writefile":  # WriteFile 回 BOOL（0x10001bd0）
        f = _handle()
        if f is None:
            return 0
        try:
            data = _str(v[1]).encode("big5")
        except UnicodeEncodeError:
            data = _str(v[1]).encode("utf-8")
        f.write(data)
        f.flush()
        return 1
    if m == "readline":  # ReadLine(代碼)（0x10001720 證實）
        # 逐位元組讀到 CR 或 EOF 為止，回傳含尾端 CR（緩衝
        # NUL 寫在 CR 後數位），LF 留給下一次讀取（下行開頭
        # 帶 "\n"）——原版行為照抄；4096 緩衝溢位不複製，
        # 上限 4095 位元組（安全降級明標）。
        f = _handle()
        if f is None:
            return ""
        buf = b""
        while len(buf) < 4095:
            ch = f.read(1)
            if not ch:
                break
            buf += ch
            if ch == b"\r":
                break
        for enc in ("big5", "gbk", "utf-8"):
            try:
                return buf.decode(enc)
            except UnicodeDecodeError:
                continue
        return buf.decode("utf-8", "replace")
    if m == "writeline":  # WriteLine(句柄,內容)（0x10001800 證實）
        f = _handle()          # 內容後恆接 "\r\n" 再 WriteFile，
        if f is None:          # 回 BOOL；已帶行尾亦再補一組
            return 0
        text = _str(v[1]) + "\r\n"
        try:
            data = text.encode("big5")
        except UnicodeEncodeError:
            data = text.encode("utf-8")
        f.write(data)
        f.flush()
        return 1
    if m == "readfileex":  # ReadFileEx(路徑)（0x10001860 證實）
        # CStdioFile ReadString 逐行讀，每行後接 "|" 串接
        # （字串 0x10006894），開檔失敗回 ""。
        path = _resolve(engine, v[0])
        if not os.path.isfile(path):
            return ""
        return "".join(line + "|" for line in
                       _read_text_file(path).splitlines())
    if m == "writefileex":  # WriteFileEx(路徑, 內容) 附加寫入（不存在則建立）
        # File.ini 說明「向文件$1追加一行文本$2」：補行尾，連續呼叫逐行。
        # 範例變體：獲取窗口信息.Q WriteFileEx(fileHandle, ...) 第一參數
        # 為 OpenFile 句柄（數值）時改寫入該開啟檔案，不建立名為句柄
        # 數字的新檔。
        # 清單34C 證實（0x100019b0）：seek 檔尾後寫 內容+"\r\n"
        # （恆接），開檔失敗回 0，不建父目錄。
        text = _str(v[1]) + "\r\n"
        if isinstance(v[0], (int, float)) and not isinstance(v[0], bool) \
                and _int(v[0]) in _open_files:
            f = _open_files[_int(v[0])]
            try:
                data = text.encode("big5")
            except UnicodeEncodeError:
                data = text.encode("utf-8")
            f.write(data)
            f.flush()
            return 1
        if not _str(v[0]).strip():
            return 0
        path = _resolve(engine, v[0])
        if os.path.isdir(path) or not os.path.isdir(
                os.path.dirname(os.path.abspath(path))):
            return 0
        try:
            _write_text_file(path, text, append=True)
        except OSError:
            return 0
        return 1
    if m in ("isfileexit", "isfileexist"):
        # 清單34C 證實（0x100011c0）：GetFileAttributes 成功且
        # 非目錄才 True（目錄回 False），回 BOOL。
        return os.path.isfile(_resolve(engine, v[0]))
    if m == "existfile":
        # 清單34C 證實（0x10001c00）：不存在 0、文件 1、目錄 2。
        path = _resolve(engine, v[0])
        if os.path.isdir(path):
            return 2
        return 1 if os.path.exists(path) else 0
    if m == "getfilelength":
        # 清單34C 證實（0x10001450）：CFile 開檔成功回 GetLength，
        # 失敗回 0（非文本長度，ini 簽名文字誤導）。
        path = _resolve(engine, v[0])
        return os.path.getsize(path) if os.path.isfile(path) else 0
    if m == "copyfile":
        # 清單34C 證實（0x100011a0）：CopyFileA(src,dst,FALSE)
        # 回 BOOL，覆寫既有檔；不建目錄、不把 dst 當資料夾
        # 拼檔名，失敗回 0。
        src, dst = _resolve(engine, v[0]), _resolve(engine, v[1])
        try:
            shutil.copyfile(src, dst)
        except OSError:
            return 0
        return 1
    if m == "movefile":
        # 清單34C 證實（0x10001200）：MoveFileA 回 BOOL，dst 已
        # 存在失敗回 0；不建目錄、不拼檔名。
        src, dst = _resolve(engine, v[0]), _resolve(engine, v[1])
        if os.path.exists(dst):
            return 0
        try:
            shutil.move(src, dst)
        except OSError:
            return 0
        return 1
    if m == "renamefile":
        # 清單34C 證實（0x10001300）：CRT rename 回 0 成功/-1
        # 失敗（dst 已存在亦失敗）；不建目錄、不拼檔名。
        src, dst = _resolve(engine, v[0]), _resolve(engine, v[1])
        if os.path.exists(dst):
            return -1
        try:
            os.rename(src, dst)
        except OSError:
            return -1
        return 0
    if m == "deletefile":
        # 清單8：檔案不存在回 0（推定，比照 IsFileExit 0/1 慣例），
        # 原無條件回 1，腳本無法分辨刪到沒有。
        path = _resolve(engine, v[0])
        if os.path.isfile(path):
            os.remove(path)
            return 1
        return 0
    if m == "createfolder":
        # 清單34C 證實（0x10001220）：_mkdir 回 0 成功/-1 失敗
        # （已存在、父目錄不存在皆 -1），不遞迴建立。
        try:
            os.mkdir(_resolve(engine, v[0]))
        except OSError:
            return -1
        return 0
    if m == "deletefolder":
        # 清單8：同 DeleteFile，資料夾不存在回 0（推定）。
        path = _resolve(engine, v[0])
        if os.path.isdir(path):
            shutil.rmtree(path, ignore_errors=True)
            return 1
        return 0
    if m == "readini":  # ReadINI(小節, 鍵, 路徑)
        section, key, path = _str(v[0]), _str(v[1]), _resolve(engine, v[2])
        if not os.path.isfile(path):
            return ""
        current = ""
        for line in _read_text_file(path).splitlines():
            line = line.strip()
            if line.startswith("[") and line.endswith("]"):
                current = line[1:-1].strip()
            elif "=" in line and current.lower() == section.lower():
                k, _, val = line.partition("=")
                if k.strip().lower() == key.lower():
                    return val.strip()
        return ""
    if m == "writeini":  # WriteINI(小節, 鍵, 內容, 路徑)
        section, key, value = _str(v[0]), _str(v[1]), _str(v[2])
        # 清單15A：WriteINI 小節/鍵含換行或 ] 原注入偽造小節
        # （[Evil]），寫入後 ReadINI 讀不到；明確報錯不寫入。
        import re as _re
        # 清單34C 證實（0x100010c0）：WritePrivateProfileStringA
        # 回 BOOL；無效小節/鍵/路徑回 0，不報錯、不建父目錄。
        if _re.search(r"[\r\n\[\]]", section) or \
                _re.search(r"[\r\n=]", key):
            return 0
        value = _re.sub(r"[\r\n]+", " ", value)
        if not section.strip() or not key.strip() or not _str(v[3]).strip():
            return 0
        path = _resolve(engine, v[3])
        if not os.path.isdir(os.path.dirname(os.path.abspath(path))):
            return 0
        lines = []
        if os.path.isfile(path):
            lines = _read_text_file(path).splitlines()
        out, current, done, section_found = [], "", False, False
        for line in lines:
            stripped = line.strip()
            if stripped.startswith("[") and stripped.endswith("]"):
                if current.lower() == section.lower() and not done:
                    out.append("%s=%s" % (key, value))
                    done = True
                current = stripped[1:-1].strip()
                if current.lower() == section.lower():
                    section_found = True
                out.append(line)
            elif ("=" in line and current.lower() == section.lower()
                    and line.partition("=")[0].strip().lower() == key.lower()):
                if not done:
                    out.append("%s=%s" % (key, value))
                    done = True
                # 同小節重複鍵：只保留第一筆更新後的值，其餘刪除，
                # 避免 ReadINI 讀到舊值（讀取取第一筆）
            else:
                out.append(line)
        if not done:
            if not section_found:
                out.append("[%s]" % section)
            out.append("%s=%s" % (key, value))
        _write_text_file(path, "\r\n".join(out) + "\r\n")
        return 1
    if m in ("selectfile", "selectdirectory"):
        # 需要圖形介面選檔；有 tkinter 時用對話框，否則回傳空字串並註明
        try:
            import tkinter
            from tkinter import filedialog
            root = tkinter._default_root
            own_root = root is None
            if own_root:
                root = tkinter.Tk()
                root.withdraw()
            try:
                if m == "selectfile":
                    result = filedialog.askopenfilename(parent=root)
                else:
                    result = filedialog.askdirectory(parent=root)
            finally:
                if own_root:
                    root.destroy()
            return result or ""
        except Exception:
            _trace(engine, "File.%s（%s）：目前環境無圖形介面，回傳空字串"
                   % (method, plugin_display_name("File", method)))
            return ""
    if m == "setattrib":
        # File.ini 新版簽名「設置文件屬性(目標文件,讀/寫/顯示/隱藏)」；
        # 範例數值 1=只讀、0=取消只讀，兩種寫法皆收
        path = _resolve(engine, v[0])
        # 清單34C 證實（0x10001320 跳表）：I4 代碼 0=清唯讀、
        # 1=設唯讀、2=清隱藏（顯示）、3=設隱藏；其他值不改
        # 屬性，恆回 1（BOOL），檔案不存在亦回 1。
        raw = _str(v[1]).strip()
        if raw in ("1", "讀", "只讀", "唯讀"):
            action = "readonly"
        elif raw in ("0", "寫", "讀寫"):
            action = "writable"
        elif raw in ("2", "顯示"):
            action = "show"
        elif raw in ("3", "隱藏"):
            action = "hide"
        else:
            return 1
        if not os.path.exists(path):
            return 1
        if True:
            if action in ("readonly", "writable"):
                mode = os.stat(path).st_mode
                os.chmod(path, mode & ~0o222 if action == "readonly"
                         else mode | 0o222)
            elif IS_WINDOWS:
                import ctypes
                attrs = ctypes.windll.kernel32.GetFileAttributesW(path)
                if attrs != -1:
                    attrs = (attrs & ~0x02) if action == "show" \
                        else (attrs | 0x02)      # FILE_ATTRIBUTE_HIDDEN
                    ctypes.windll.kernel32.SetFileAttributesW(path, attrs)
            else:
                _trace(engine, "File.SetAttrib（設置文件屬性：%s）："
                       "非 Windows 環境無隱藏屬性，未變更 %s" % (raw, path))
        return 1
    if m == "setdate":  # SetDate(路徑, "2009-2-19 10:10:10")
        path = _resolve(engine, v[0])
        text = _str(v[1]).strip()
        stamp = None
        for fmt in ("%Y-%m-%d %H:%M:%S", "%Y/%m/%d %H:%M:%S", "%Y-%m-%d"):
            try:
                stamp = datetime.strptime(text, fmt).timestamp()
                break
            except ValueError:
                continue
        # 清單34C 證實（0x100013a0）：解析/開檔失敗回 0，
        # SetFileTime 三時間同值，成功回 1。
        if stamp is None or not os.path.exists(path):
            return 0
        os.utime(path, (stamp, stamp))
        return 1
    raise _unknown_method("File", method)


# ---------- Sys / GetSysInfo 系統插件 ----------
def _sys_plugin(engine, method, refs):
    v = _vals(refs)
    m = method.lower()
    # Sys.ini/GetSysInfo.ini 中時間/日期/路徑/系統類型/硬盤序號/關機
    # 不需螢幕後端；僅分辨率/色深/剪切板取 backend（Step12 ini 核對）
    backend = _backend(engine) if m in (
        "getscrx", "getscreenresolutionx", "getscry",
        "getscreenresolutiony", "getscdep", "getcolordep",
        "getclb", "setclb") else None  # setsc 值域驗證後才取 backend
    if m == "gettime":  # 清單34C 證實（Sys.dll 0x10001500）：
        # timeGetTime 32 位元毫秒（約49.7天環繞）
        if IS_WINDOWS:
            import ctypes
            return int(ctypes.windll.kernel32.GetTickCount()) & 0xFFFFFFFF
        return int(time.monotonic() * 1000) & 0xFFFFFFFF
    if m == "getdatetime":
        # 清單34C 證實（0x10001b00 GetLocalTime，格式字串
        # 0x10005510 "%04d-%02d-%02d %02d:%02d:%02d"）
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    if m in ("getscrx", "getscreenresolutionx"):   # 後者為 GetSysInfo 名
        return backend.screen_size()[0]
    if m in ("getscry", "getscreenresolutiony"):
        return backend.screen_size()[1]
    if m in ("getscdep", "getcolordep"):
        return backend.screen_depth()
    if m == "setsc":  # SetSc(寬,高,色深)
        # 清單34C 證實（0x10001450）：填 DEVMODE 直呼
        # ChangeDisplaySettings(flags=1，成功再 0x40000000)，
        # 無參數驗證、void；無效值 API 失敗無效不報錯。
        depth = _int(v[2], 32) if len(v) > 2 and v[2] is not None else 32
        try:
            return _backend(engine).set_screen(_int(v[0]), _int(v[1]), depth)
        except Exception:
            return 0
    if m == "getclb":
        return backend.clipboard_get()
    if m == "setclb":
        if isinstance(refs[0], _DummyRef):
            # 清單14C：Sys.ini SetCLB 設置剪切板內容需文字參數；
            # 原缺參數默默清空剪切板（破壞性），與顯式 SetCLB("")
            # 清空區分，缺參數明確報錯（推定；插件缺參數寬容原則
            # 見清單2，此為破壞性例外）
            raise PluginError("Sys.SetCLB（設置剪切板內容）需要"
                              "文字參數（Sys.ini）")
        return backend.clipboard_set(_str(v[0]))
    if m in ("getdir", "getpath"):
        # 清單34C 證實（Sys.dll 0x100017d0）：0=GetCurrentDirectory、
        # 1=GetSystemDirectory、2=GetWindowsDirectory、
        # 3=GetTempPath，其他代碼回 ""。GetPath 別名擴充。
        # （舊版 3=桌面/4=暫存為推定誤植，今改正。）
        code = _int(v[0]) if v else 0
        if code == 0:
            return getattr(engine, "base_dir", "") or os.getcwd()
        if code == 1:
            return os.environ.get("SystemRoot", r"C:\Windows") + r"\System32" \
                if IS_WINDOWS else "/usr/lib"
        if code == 2:
            return os.environ.get("SystemRoot", r"C:\Windows") if IS_WINDOWS else "/"
        if code == 3:
            import tempfile
            return tempfile.gettempdir()
        return ""
    if m in ("gethddsn", "gethddserialnumber"):  # 硬碟第一分區序號（後者 GetSysInfo 名）
        if IS_WINDOWS:
            import ctypes
            serial = ctypes.c_ulong(0)
            ok = ctypes.windll.kernel32.GetVolumeInformationW(
                "C:\\", None, 0, ctypes.byref(serial), None, None, None, 0)
            return int(serial.value) if ok else 0
        _trace(engine, "Sys.GetHDDSN（得到硬盤序列號）：非 Windows 環境無法取得，回傳 0")
        return 0
    if m == "getostype":
        if getattr(engine, "_qm_plugin_name", "") == "getsysinfo":
            # 清單35證實（GetSysInfo.dll 0x100010a0）：GetVersion
            # 高位元判定，0=Win9x、1=NT 家族（與 Sys 版代碼表
            # 不同）。現代 Windows 皆 NT 回 1；非 Windows 降級
            # 回 1 並明標（原版無此環境）。
            if not IS_WINDOWS:
                _trace(engine, "GetSysInfo.GetOSType：非 Windows 環境，"
                               "降級回 1（NT 家族代碼）")
            return 1
        # 清單34C 證實（Sys.dll 0x100010c0）：讀登錄 ProductName
        # 對照表 95/98=0、ME/NT/XP/2000=1、2003=2、2008=3、
        # Vista=4、7=5、CE=6；查無/表外（Win8 以後）回 -1。
        if not IS_WINDOWS:
            _trace(engine, "Sys.GetOSType（得到操作系統類型）：非 Windows "
                   "環境回傳 -1（GetSysInfo.ini 代碼僅 0:Win98、"
                   "1:WinNT/2000/XP）")
            return -1
        release = platform.release()
        return {"95": 0, "98": 0, "ME": 1, "NT": 1, "2000": 1, "XP": 1,
                "2003": 2, "2008": 3, "Vista": 4, "7": 5,
                "CE": 6}.get(release, -1)
    if m == "exitos":
        # 清單34C 證實（Sys.dll 0x100015d0）：I2 代碼
        # 0=ExitWindowsEx(0,0) 註銷、1=0x0D（關機+斷電+強制）、
        # 2=0x06（重啟+強制），其他值不動作（void）不報錯。
        code = _int(v[0]) if v and v[0] is not None else 0
        if code not in (0, 1, 2):
            return 0
        if not IS_WINDOWS:
            raise PluginError("Sys.ExitOS（系統關機：0註銷、1關機、2重啟）僅支援 Windows，目前環境無法執行")
        flags = {0: 0x00, 1: 0x0D, 2: 0x06}[code]
        import ctypes
        # 取得關機權限後再呼叫 ExitWindowsEx
        token = ctypes.c_void_p()
        advapi = ctypes.windll.advapi32
        if advapi.OpenProcessToken(ctypes.windll.kernel32.GetCurrentProcess(),
                                   0x0020 | 0x0008, ctypes.byref(token)):
            class LUID(ctypes.Structure):
                _fields_ = [("LowPart", ctypes.c_ulong), ("HighPart", ctypes.c_long)]

            class TOKEN_PRIVILEGES(ctypes.Structure):
                _fields_ = [("PrivilegeCount", ctypes.c_ulong),
                            ("Luid", LUID), ("Attributes", ctypes.c_ulong)]
            tp = TOKEN_PRIVILEGES()
            tp.PrivilegeCount = 1
            tp.Attributes = 0x00000002  # SE_PRIVILEGE_ENABLED
            advapi.LookupPrivilegeValueW(None, "SeShutdownPrivilege",
                                         ctypes.byref(tp.Luid))
            advapi.AdjustTokenPrivileges(token, False, ctypes.byref(tp),
                                         ctypes.sizeof(tp), None, None)
            ctypes.windll.kernel32.CloseHandle(token)
        return 1 if ctypes.windll.user32.ExitWindowsEx(flags, 0) else 0
    if m == "getprocessid":
        # 推定（無原版證據）：Sys.ini/Sys.dll 字串/範例均無 GetProcessID，
        # 依方法名推定 GetProcessID(窗口句柄)[進程PID]，以
        # GetWindowThreadProcessId 換算（backend.window_process_id）；
        # 句柄無效回 0。傳進程名字串為本復刻擴充（依名找 PID）。
        arg = v[0] if v else None
        if arg is None:
            raise PluginError("Sys.GetProcessID（推定簽名，無原版證據）"
                              "需要窗口句柄參數")
        b = _backend(engine)
        if isinstance(arg, str) and arg.strip() and \
                not arg.strip().lstrip("-").isdigit():
            return int(b.find_process_pid(arg.strip())) \
                if hasattr(b, "find_process_pid") else 0
        hwnd = _int(arg)
        if hwnd <= 0:
            return 0
        fn = getattr(b, "window_process_id", None)
        if callable(fn):
            return int(fn(hwnd) or 0)
        # 舊 backend 無此法：Windows 直接 WinAPI，其餘回 0 不假裝
        if IS_WINDOWS:
            import ctypes
            pid = ctypes.c_ulong(0)
            ctypes.windll.user32.GetWindowThreadProcessId(
                hwnd, ctypes.byref(pid))
            return int(pid.value)
        return 0
    raise _unknown_method("Sys", method)


# ---------- Window 窗口插件 ----------
def _window_plugin(engine, method, refs):
    v = _vals(refs)
    m = method.lower()
    # 值域驗證先於 backend（Window.ini 寬/高、GetTextEx 類型0/1）
    # 清單14C：句柄 0（窗口未找到）時 Size/SetClientSize 回 0
    # 不驗寬高——Linux mock 實跑窗口Window插件.Q，Find 未找到
    # 句柄 0、GetWindowRect 回 0|0|0|0，腳本算出寬高 0 後
    # Size(0,0,0) 原報錯整支停掉；比照清單8 Window 句柄 0 回 0
    # 慣例（原版行為推定）。真句柄寬高非正仍報錯。
    if m in ("size", "setclientsize") and _int(v[0]) == 0:
        return 0
    # 清單34C 證實：Size（0x10001890）SetWindowPos 無驗證；
    # GetTextEx（0x10001960）類型非 0/1 或無效窗口回 ""。
    if m in ("size", "setclientsize") and (_int(v[1]) <= 0 or _int(v[2]) <= 0):
        return 0
    b = _backend(engine)
    if m in ("find", "findex"):
        # 清單35證實（Window.dll Find 0x100010c0/FindEx 0x100011b0）：
        # 類名/標題首字元為 '0' 時傳 NULL 萬用（範例傳數值 0 經 COM
        # 轉 "0" 即此約定）；"0abc" 同為萬用，空字串則是精確比對
        # 空類名/空標題（非萬用）。256 位元組 sprintf 緩衝溢位不複製。
        def _wild(text):
            return "0" if text[:1] == "0" else text
        if m == "find":
            cls, ttl = _wild(_str(v[0])), _wild(_str(v[1]))
            if cls == "" or ttl == "":
                # backend 把 "" 當萬用，與原版精確空字串不同；改以
                # 全列舉 + 精確過濾（大小寫敏感，同 FindWindowA）。
                for hwnd in b.window_search(""):
                    if cls != "0" and b.window_class(hwnd) != cls:
                        continue
                    if ttl != "0" and b.window_text(hwnd) != ttl:
                        continue
                    return hwnd
                return 0
            return b.window_find(cls, ttl)
        return b.window_find_ex(_int(v[0]), _int(v[1]),
                                _wild(_str(v[2])), _wild(_str(v[3])))
    if m == "search":  # 回傳 "句柄1|句柄2|"（尾端帶 |，依範例迴圈寫法）
        return "".join("%d|" % h for h in b.window_search(_str(v[0])))
    if m in ("searchex", "searcex"):
        # whatsnew.txt 寫作 SearcEx，Window.dll 字串為 SearchEx，兩拼字皆收
        # 清單35證實（Window.dll SearchEx 0x10002340→內部 0x10002120）：
        # 查找方式 0=類名與標題皆子串包含（CString::Find）、
        # 1=兩者皆精確相等（_mbscmp）、其他值不比對回 ""；
        # 比對大小寫敏感。原版列舉自前景窗口以 GetWindow
        # GW_HWNDNEXT/GW_HWNDPREV 向兩側走（不含前景本身，且
        # GetClassName 誤讀前一窗口的 off-by-one quirk 不複製）；
        # 本版 backend 僅能全列舉，列舉範圍為降級差異明標。
        class_name = _str(v[0]) if v else ""
        title = _str(v[1]) if len(v) > 1 else ""
        mode = _int(v[2]) if len(v) > 2 else 0
        if mode not in (0, 1):
            return ""
        result = []
        for hwnd in b.window_search(""):
            cls, ttl = b.window_class(hwnd), b.window_text(hwnd)
            if mode == 0:
                if class_name not in cls or title not in ttl:
                    continue
            elif cls != class_name or ttl != title:
                continue
            result.append(hwnd)
        return "".join("%d|" % h for h in result)
    if m == "foreground":
        return b.window_foreground()
    if m == "mousepoint":
        return b.window_mouse_point()
    if m == "getkeyfocuswnd":
        return b.window_key_focus()
    if m == "active":
        return b.window_active(_int(v[0]))
    if m == "close":
        return b.window_close(_int(v[0]))
    if m == "max":
        return b.window_max(_int(v[0]))
    if m == "min":
        return b.window_min(_int(v[0]))
    if m == "restore":
        return b.window_restore(_int(v[0]))
    if m == "hide":
        return b.window_hide(_int(v[0]))
    if m == "show":
        return b.window_show(_int(v[0]))
    if m == "move":
        return b.window_move(_int(v[0]), _int(v[1]), _int(v[2]))
    if m == "size":
        return b.window_size(_int(v[0]), _int(v[1]), _int(v[2]))
    if m == "top":
        # Window.ini「把窗口總放在最前面(窗口句柄,置頂/取消)」；
        # 範例 Top(hwnd,0)=置前、Top(hwnd,1)=取消置前，文字寫法亦收
        raw = _str(v[1]).strip() if len(v) > 1 and v[1] is not None else "0"
        if isinstance(v[1], bool) if len(v) > 1 else False:
            # Step16C：Top(hwnd, True/False) 布林寫法（True=置頂，推定）
            raw = "0" if v[1] else "1"
        if raw in ("0", "置頂"):
            on_top = True
        elif raw in ("1", "取消"):
            on_top = False
        else:
            # 清單34C 證實（0x10001850）：0=HWND_TOPMOST，
            # 任何非零=HWND_NOTOPMOST。
            try:
                on_top = float(raw) == 0
            except ValueError:
                raise PluginError("Window.Top（把窗口總放在最前面）第二參數"
                                  "應為置頂/取消（0 置頂、非零取消），收到「%s」"
                                  "（Window.ini）" % raw)
        return b.window_top(_int(v[0]), on_top)
    if m == "gettext":
        # 清單35證實（0x100018b0）：IsWindow 否回 ""（4096 緩衝截斷）
        if not _int(v[0]) or not b.window_is_window(_int(v[0])):
            return ""
        return b.window_text(_int(v[0]))
    if m == "getclass":
        # 清單35證實（0x10001a30）：IsWindow 否回 ""
        if not _int(v[0]) or not b.window_is_window(_int(v[0])):
            return ""
        return b.window_class(_int(v[0]))
    if m == "iswindow":
        # Window.ini「判斷窗口是否存在(窗口句柄) [不存在0,存在1]」
        return 1 if b.window_is_window(_int(v[0])) else 0
    if m == "getexepath":
        # 清單35證實（0x10001af0）：IsWindow 否或 PID 為 0 回 ""
        if not _int(v[0]) or not b.window_is_window(_int(v[0])):
            return ""
        return b.window_exe_path(_int(v[0]))
    if m == "getclientrect":
        # 清單34C 證實（0x10001c00）：無效窗口回 "-1|-1|-1|-1"
        if not _int(v[0]) or not b.window_is_window(_int(v[0])):
            return "-1|-1|-1|-1"
        return "%d|%d|%d|%d" % b.window_client_rect(_int(v[0]))
    if m == "getwindowrect":
        # 證實（0x10001cd0）：無效窗口回 "-1|-1|-1|-1"
        if not _int(v[0]) or not b.window_is_window(_int(v[0])):
            return "-1|-1|-1|-1"
        return "%d|%d|%d|%d" % b.window_rect(_int(v[0]))
    if m == "sendstring":
        return b.window_send_string(_int(v[0]), _str(v[1]))
    if m in ("sendkeypress", "sendkeydown", "sendkeyup"):
        # 清單35證實（內部 0x100029c0）：PostMessage WM_KEYDOWN/
        # WM_KEYUP，Press 兩訊息間 Sleep(50)，三法恆回 I4 0
        # （PostMessage BOOL 被丟棄）。
        b.window_send_key(_int(v[0]), _int(v[1]),
                          {"sendkeypress": "press",
                           "sendkeydown": "down",
                           "sendkeyup": "up"}[m])
        return 0
    if m == "closeex":  # 完全關閉窗口（Window.ini / Window.dll 字串）
        return b.window_close_ex(_int(v[0]))
    if m == "settext":
        # 清單35證實（0x10001ef0）：IsWindow 否不動作（void）；
        # 有效時 SetWindowTextA。
        if not _int(v[0]) or not b.window_is_window(_int(v[0])):
            return 0
        return b.window_set_text(_int(v[0]), _str(v[1]))
    if m == "setclientsize":  # 改變窗口客戶區大小（Window.ini / DLL 字串）
        return b.window_set_client_size(_int(v[0]), _int(v[1]), _int(v[2]))
    if m == "gettextex":
        # 清單34C 證實（0x10001960）：IsWindow 否或類型非 0/1
        # 回 ""；0=標題（GetText）、1=WM_GETTEXT 文本。
        typ = _int(v[1]) if len(v) > 1 and v[1] is not None else 0
        if typ not in (0, 1) or not _int(v[0]) or \
                not b.window_is_window(_int(v[0])):
            return ""
        return b.window_text_ex(_int(v[0]), typ)
    raise _unknown_method("Window", method)


# ---------- Bkgnd / BkgndColor 後台插件 ----------
def _bkgnd_plugin(engine, method, refs):
    v = _vals(refs)
    b = _backend(engine)
    m = method.lower()
    hwnd = _int(v[0]) if v else 0
    if hwnd == 0 and m == "getpixelcolor":
        # 清單14C：Bkgnd.ini GetPixelColor 回 [16進制顏色值]；
        # 句柄 0 原回數值 0 與回傳型別不符，改回 "000000"
        # （比照找色類句柄 0 回 "-1|-1" 字串慣例，推定）。
        # 清單35證實：BkgndColor 版 dispatch 回傳 VT=I4、取色
        # 失敗回 0（0x10001a80），句柄 0 亦回 0。
        if getattr(engine, "_qm_plugin_name", "") == "bkgndcolor":
            return 0
        return "000000"
    if hwnd == 0 and m not in ("findcolor", "findcolorex",
                               "findcentercolor", "findpic", "findpicex"):
        # Step16C：Bkgnd.ini 皆以窗口句柄為首參；句柄 0 原 Mock 假裝
        # 成功回 1（PostMessage(0,...) 原版必失敗，推定回 0）。
        return 0
    if m == "leftclick":
        return b.bkgnd_click(hwnd, _int(v[1]), _int(v[2]), "left")
    if m == "leftdoubleclick":
        return b.bkgnd_click(hwnd, _int(v[1]), _int(v[2]), "left", double=True)
    if m == "rightclick":
        return b.bkgnd_click(hwnd, _int(v[1]), _int(v[2]), "right")
    if m == "rightdoubleclick":
        return b.bkgnd_click(hwnd, _int(v[1]), _int(v[2]), "right", double=True)
    if m == "middleclick":
        return b.bkgnd_click(hwnd, _int(v[1]), _int(v[2]), "middle")
    if m in ("leftdown", "leftup", "rightdown", "rightup", "moveto"):
        # Bkgnd.ini 證據：鼠標左/右鍵按下、彈起、鼠標移動到（句柄,X,Y）。
        # backend 無對應介面，此處直接 PostMessage（Windows）；
        # 非 Windows 記錄到 backend.actions 供測試，不假裝真的送出。
        x, y = _int(v[1]), _int(v[2])
        msgs = {"leftdown": (0x0201, 0x0001), "leftup": (0x0202, 0),
                "rightdown": (0x0204, 0x0002), "rightup": (0x0205, 0),
                "moveto": (0x0200, 0)}
        msg, wparam = msgs[m]
        if IS_WINDOWS:
            import ctypes
            lparam = (y << 16) | (x & 0xFFFF)
            return 1 if ctypes.windll.user32.PostMessageW(
                hwnd, msg, wparam, lparam) else 0
        actions = getattr(b, "actions", None)
        if actions is not None:
            actions.append(("bkgnd_" + m, hwnd, x, y))
        return 1
    if m in ("keypress", "keydown", "keyup"):
        # 清單34C/35：包裝傳 mode 2/0/1 至內部 0x10002260 回 I4；
        # 同 Window.SendKey 內部恆回 0（推定同構，明標）。
        b.window_send_key(hwnd, _int(v[1]),
                          {"keypress": "press", "keydown": "down",
                           "keyup": "up"}[m])
        return 0
    if m == "sendstring":
        return b.window_send_string(hwnd, _str(v[1]))
    if m == "getpixelcolor":
        color = b.bkgnd_pixel_color(hwnd, _int(v[1]), _int(v[2]))
        if getattr(engine, "_qm_plugin_name", "") == "bkgndcolor":
            # 清單35證實（BkgndColor.dll 0x10001a80）：sprintf
            # "%06X" 後把字串首 4 位元組當 I4 回傳（原版 bug，
            # 如 "0000FF" 回 0x30303030）；Bkgnd 版回 BSTR
            # "%06x" 小寫。照原版回傳，腳本比較語意與原版一致。
            raw = _str(color).upper().encode("ascii", "replace")[:4]
            raw = raw.ljust(4, b"\x00")
            return struct.unpack("<i", raw)[0]
        return color
    if m in ("findcolor", "findcolorex", "findcentercolor"):
        # FindColor(hwnd,x1,y1,x2,y2,顏色) / FindColorEx(...,方向,相似度)
        x1, y1, x2, y2 = _region(v, 1)
        sim, direction = 1.0, 0
        if m == "findcolorex":
            # 證實：Bkgnd iType 0=一般 1=中心最近，其他不搜尋回左上
            itype = _int(v[6]) if len(v) > 6 else 0
            if itype not in (0, 1):
                return "%d|%d" % (x1, y1)
            direction = 2 if itype == 1 else 0
            sim = _sim(v[7], lo=0.3) if len(v) > 7 else 0.9
        if m == "findcentercolor":
            direction = 2
        w, h, data = b.bkgnd_capture(hwnd)
        if w == 0:
            return "-1|-1"
        fx, fy = _find_color_in(data, w, h, x1, y1, x2, y2, v[5], sim, direction)
        return "%d|%d" % (fx, fy)
    if m in ("findpic", "findpicex"):
        # 後台找圖（經 backend.bkgnd_capture 擷取窗口客戶區畫面）。
        # FindPic(hwnd,x1,y1,x2,y2,圖片[,相似度[,intX,intY]])
        # FindPicEx(hwnd,x1,y1,x2,y2,圖片,相似度,查找方式[,intX,intY])
        # 回傳 "x|y"（窗口客戶區座標）；有 intX/intY 時同時 ByRef 寫回，
        # 找不到寫 -1,-1。原版 Bkgnd.ini 未列找圖，此為 Step2 補齊功能，
        # 參數順序比照 Bkgnd.FindColorEx 與基本命令 FindPic。
        x1, y1, x2, y2 = _region(v, 1)
        sim = _sim(v[6], lo=0.5) if len(v) > 6 else 0.9
        direction = 0
        xy_index = 7
        if m == "findpicex" and len(v) > 7:
            direction = _direction(v[7], (0, 1), "Bkgnd", method)
            xy_index = 8
        pic = _load_pic(engine, v[5])
        w, h, data = b.bkgnd_capture(hwnd)
        if w == 0:
            fx, fy = -1, -1
        else:
            fx, fy = _find_pic_in(data, w, h, x1, y1, x2, y2, pic, sim,
                                   direction)
        if len(refs) > xy_index:
            refs[xy_index].value = fx
        if len(refs) > xy_index + 1:
            refs[xy_index + 1].value = fy
        return "%d|%d" % (fx, fy)
    raise _unknown_method("Bkgnd", method)


# ---------- Msg 信息提示插件 ----------
def _msg_plugin(engine, method, refs):
    v = _vals(refs)
    m = method.lower()
    if m == "tips":  # Tips(文字)
        _tip(engine, _str(v[0]) if v else "")
        return 1
    if m == "showscrtxt":
        # 清單35證實（Msg.dll 0x100014b0）：GetDC(0)+SetTextColor
        # (strtoul(顏色,16)，無效為 0)+DrawTextA(flags=0)，無座標/
        # 顏色驗證，恆回 I4 0。本版經 UI 提示疊字（降級），
        # 反序座標/無效顏色不報錯。
        text = _str(v[4]) if len(v) > 4 else ""
        _tip(engine, text)
        return 0
    if m == "hidescrtxt":
        _tip(engine, "")
        return 1
    if m == "sendsms":
        raise PluginError("Msg.SendSMS（發送短信息）需要原版飛信帳號簡訊服務，本復刻版不支援，無法傳送（原版返回1:成功,0:失敗）")
    raise _unknown_method("Msg", method)


# ---------- Media.OCR（Step13N，推定/降級） ----------
# 證據狀況：Media.ini 僅 Beep/Play/Stop/Vol，Media.dll 字串與範例均無
# OCR——方法名與簽名皆無原版證據，依任務要求以推定簽名補上：
#   Plugin.Media.OCR(圖片路徑) 或 Plugin.Media.OCR(x1,y1,x2,y2[,模式])
#   回傳辨識文字字串；模式 "template" 強制模板比對，其餘值忽略（推定）。
# 實作降級順序：Windows 先嘗試 WinRT Windows.Media.Ocr（PowerShell
# 投影呼叫，本環境無 Windows 未實機驗證，失敗自動退回）；退回純 Python
# 模板比對 OCR：二值化（Otsu）→行/字分割→正規化 5x7 與內建點陣字模
# （ASCII 大寫/數字/常用符號）比對。中文/手寫/複雜字體模板法辨識不了，
# 會回 '?' 或錯字——降級限制明說，不假裝完整 OCR。
_OCR_FONT = {
    "0": "01110 10001 10011 10101 11001 10001 01110",
    "1": "00100 01100 00100 00100 00100 00100 01110",
    "2": "01110 10001 00001 00010 00100 01000 11111",
    "3": "11111 00010 00100 00010 00001 10001 01110",
    "4": "00010 00110 01010 10010 11111 00010 00010",
    "5": "11111 10000 11110 00001 00001 10001 01110",
    "6": "00110 01000 10000 11110 10001 10001 01110",
    "7": "11111 00001 00010 00100 01000 01000 01000",
    "8": "01110 10001 10001 01110 10001 10001 01110",
    "9": "01110 10001 10001 01111 00001 00010 01100",
    "A": "01110 10001 10001 11111 10001 10001 10001",
    "B": "11110 10001 10001 11110 10001 10001 11110",
    "C": "01110 10001 10000 10000 10000 10001 01110",
    "D": "11100 10010 10001 10001 10001 10010 11100",
    "E": "11111 10000 10000 11110 10000 10000 11111",
    "F": "11111 10000 10000 11110 10000 10000 10000",
    "G": "01110 10001 10000 10111 10001 10001 01111",
    "H": "10001 10001 10001 11111 10001 10001 10001",
    "I": "01110 00100 00100 00100 00100 00100 01110",
    "J": "00111 00010 00010 00010 00010 10010 01100",
    "K": "10001 10010 10100 11000 10100 10010 10001",
    "L": "10000 10000 10000 10000 10000 10000 11111",
    "M": "10001 11011 10101 10101 10001 10001 10001",
    "N": "10001 11001 10101 10011 10001 10001 10001",
    "O": "01110 10001 10001 10001 10001 10001 01110",
    "P": "11110 10001 10001 11110 10000 10000 10000",
    "Q": "01110 10001 10001 10001 10101 10010 01101",
    "R": "11110 10001 10001 11110 10100 10010 10001",
    "S": "01111 10000 10000 01110 00001 00001 11110",
    "T": "11111 00100 00100 00100 00100 00100 00100",
    "U": "10001 10001 10001 10001 10001 10001 01110",
    "V": "10001 10001 10001 10001 10001 01010 00100",
    "W": "10001 10001 10001 10101 10101 11011 10001",
    "X": "10001 01010 00100 00100 00100 01010 10001",
    "Y": "10001 10001 01010 00100 00100 00100 00100",
    "Z": "11111 00001 00010 00100 01000 10000 11111",
    ".": "00000 00000 00000 00000 00000 01100 01100",
    ",": "00000 00000 00000 00000 01100 00100 01000",
    "-": "00000 00000 00000 11111 00000 00000 00000",
    ":": "00000 01100 01100 00000 01100 01100 00000",
    "/": "00001 00010 00010 00100 01000 01000 10000",
    "%": "11001 11010 00010 00100 01000 01011 10011",
    "+": "00000 00100 00100 11111 00100 00100 00000",
    "=": "00000 00000 11111 00000 11111 00000 00000",
    "(": "00010 00100 01000 01000 01000 00100 00010",
    ")": "01000 00100 00010 00010 00010 00100 01000",
}


def _ocr_normalize(grid):
    """二值格（list of list 0/1）正規化為 5x7 tuple（最近鄰取樣）。"""
    h = len(grid)
    w = len(grid[0]) if h else 0
    if not w or not h:
        return tuple([0] * 35)
    out = []
    for y in range(7):
        row = grid[min(h - 1, int((y + 0.5) * h / 7))]
        for x in range(5):
            out.append(1 if row[min(w - 1, int((x + 0.5) * w / 5))] else 0)
    return tuple(out)


def _ocr_templates():
    templates = {}
    for char, spec in _OCR_FONT.items():
        rows = [[1 if c == "1" else 0 for c in row]
                for row in spec.split()]
        cols = [x for x in range(5) if any(r[x] for r in rows)]
        cropped = [[r[x] for x in range(min(cols), max(cols) + 1)]
                   for r in rows]
        templates[char] = _ocr_normalize(cropped)
    return templates


_OCR_TEMPLATES = _ocr_templates()


def ocr_template(w, h, bgr):
    """模板比對 OCR：(寬,高,BGR bytes) -> 文字（降級，見上方說明）。"""
    if w <= 0 or h <= 0 or len(bgr) < w * h * 3:
        return ""
    gray = [0] * (w * h)
    hist = [0] * 256
    for i in range(w * h):
        lum = (bgr[i * 3] * 29 + bgr[i * 3 + 1] * 150
               + bgr[i * 3 + 2] * 77) >> 8
        gray[i] = lum
        hist[lum] += 1
    # Otsu 門檻
    total = w * h
    sum_all = sum(i * hist[i] for i in range(256))
    sum_bg = weight_bg = 0
    best, threshold = -1.0, 127
    for t in range(256):
        weight_bg += hist[t]
        if not weight_bg:
            continue
        weight_fg = total - weight_bg
        if not weight_fg:
            break
        sum_bg += t * hist[t]
        mean_bg = sum_bg / weight_bg
        mean_fg = (sum_all - sum_bg) / weight_fg
        score = weight_bg * weight_fg * (mean_bg - mean_fg) ** 2
        if score > best:
            best, threshold = score, t
    # 背景取邊框多數側，墨跡為另一側（支援黑底白字）
    border = [gray[x] for x in range(w)] + \
        [gray[(h - 1) * w + x] for x in range(w)]
    dark_bg = sum(1 for v in border if v <= threshold) > len(border) / 2
    ink = [1 if (v > threshold if dark_bg else v <= threshold) else 0
           for v in gray]
    if not any(ink):
        return ""
    # 行分割：有墨跡的列連續段（容忍 1 列空隙，如 ':'/'%' 內部）
    row_has = [any(ink[y * w:(y + 1) * w]) for y in range(h)]
    bands = []
    y = 0
    while y < h:
        if not row_has[y]:
            y += 1
            continue
        start, gap = y, 0
        while y < h and gap <= 1:
            gap = gap + 1 if not row_has[y] else 0
            y += 1
        bands.append((start, y - gap - 1))
    lines = []
    for top, bottom in bands:
        if bottom - top + 1 < 3:
            continue
        col_has = [any(ink[yy * w + x] for yy in range(top, bottom + 1))
                   for x in range(w)]
        segments = []
        x = 0
        while x < w:
            if not col_has[x]:
                x += 1
                continue
            start = x
            while x < w and col_has[x]:
                x += 1
            segments.append((start, x - 1))
        if not segments:
            continue
        widths = sorted(b - a + 1 for a, b in segments)
        median_w = widths[len(widths) // 2]
        text = ""
        prev_end = None
        for left, right in segments:
            if prev_end is not None and \
                    left - prev_end - 1 > max(2, median_w * 0.75):
                text += " "
            grid = [[ink[yy * w + xx] for xx in range(left, right + 1)]
                    for yy in range(top, bottom + 1)]
            norm = _ocr_normalize(grid)
            char, dist = "?", 36
            for cand, tmpl in _OCR_TEMPLATES.items():
                d = sum(1 for a, b in zip(norm, tmpl) if a != b)
                if d < dist:
                    char, dist = cand, d
            text += char if dist <= 12 else "?"
            prev_end = right
        lines.append(text)
    return "\n".join(lines)


def _ocr_winrt(engine, bmp_bytes):
    """Windows WinRT OCR 嘗試（PowerShell 投影）；失敗回 "" 退模板法。

    本環境無 Windows，未實機驗證；任何錯誤都吞掉退回模板比對，
    不讓 OCR 整體失敗。路徑經環境變數傳入避免指令注入。
    """
    if not IS_WINDOWS:
        return ""
    import tempfile
    path = ""
    try:
        fd, path = tempfile.mkstemp(suffix=".bmp")
        with os.fdopen(fd, "wb") as fh:
            fh.write(bmp_bytes)
        script = (
            "Add-Type -AssemblyName System.Runtime.WindowsRuntime;"
            "[Windows.Media.Ocr.OcrEngine,Windows.Foundation,"
            "ContentType=WindowsRuntime]|Out-Null;"
            "[Windows.Storage.StorageFile,Windows.Storage,"
            "ContentType=WindowsRuntime]|Out-Null;"
            "[Windows.Graphics.Imaging.BitmapDecoder,Windows.Graphics,"
            "ContentType=WindowsRuntime]|Out-Null;"
            "function Await($t,$ty){"
            "$m=[System.WindowsRuntimeSystemExtensions].GetMethods()|"
            "Where-Object{$_.Name -eq 'AsTask' -and "
            "$_.GetParameters().Count -eq 1 -and "
            "$_.GetParameters()[0].ParameterType.Name -like 'IAsyncOperation*'}|"
            "Select-Object -First 1;"
            "$task=$m.MakeGenericMethod($ty).Invoke($null,@($t));"
            "$task.Wait();$task.Result};"
            "$f=Await([Windows.Storage.StorageFile]::"
            "GetFileFromPathAsync($env:QM_OCR_FILE)) "
            "([Windows.Storage.StorageFile]);"
            "$s=Await($f.OpenAsync([Windows.Storage.FileAccessMode]::Read)) "
            "([Windows.Storage.Streams.IRandomAccessStream]);"
            "$d=Await([Windows.Graphics.Imaging.BitmapDecoder]::"
            "CreateAsync($s)) ([Windows.Graphics.Imaging.BitmapDecoder]);"
            "$bmp=Await($d.GetSoftwareBitmapAsync()) "
            "([Windows.Graphics.Imaging.SoftwareBitmap]);"
            "$eng=[Windows.Media.Ocr.OcrEngine]::"
            "TryCreateFromUserProfileLanguages();"
            "if($eng -eq $null){exit 2};"
            "$r=Await($eng.RecognizeAsync($bmp)) "
            "([Windows.Media.Ocr.OcrResult]);"
            "[Console]::OutputEncoding=[Text.Encoding]::UTF8;"
            "Write-Output $r.Text")
        env = dict(os.environ, QM_OCR_FILE=path)
        proc = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive",
             "-Command", script],
            capture_output=True, timeout=25, env=env)
        if proc.returncode == 0:
            return proc.stdout.decode("utf-8", "replace").strip()
        _trace(engine, "Media.OCR：WinRT 辨識失敗（exit %s），退回模板比對"
               % proc.returncode)
    except Exception as exc:
        _trace(engine, "Media.OCR：WinRT 嘗試失敗（%s），退回模板比對" % exc)
    finally:
        if path:
            try:
                os.unlink(path)
            except OSError:
                pass
    return ""


# ---------- Media 多媒體插件 ----------
def _media_plugin(engine, method, refs):
    v = _vals(refs)
    m = method.lower()
    if m == "beep":  # Beep(音頻頻率,時間)（Media.ini 蜂鳴器，時間為毫秒）；
        # 省略時頻率 800/時間 200 為推定預設（ini 無預設值，範例皆給全）
        # 清單34C 證實（Media.dll 0x100010c0）：直呼 Beep 無
        # 驗證、void；非正值 API 失敗無聲回 0。
        if _int(v[0], 800) <= 0 or \
                (len(v) > 1 and v[1] is not None and _int(v[1]) <= 0):
            return 0
        return _backend(engine).beep(
            _int(v[0], 800), _int(v[1], 200) if len(v) > 1 else 200)
    if m == "play":  # Play(聲音檔路徑)
        # Media.ini「播放音頻(音樂<wav,mp3,mid>路徑)」
        if not _str(v[0]).lower().endswith((".wav", ".mp3", ".mid")):
            # 清單34C 證實（0x10001650）：先 Stop 再 MCI open/play，
            # 無副檔名白名單報錯；不支援格式失敗無聲。
            _trace(engine, "Media.Play：不支援格式（原版 MCI 失敗無聲）：%s"
                   % _str(v[0]))
            return 0
        path = _resolve(engine, v[0])
        if not os.path.isfile(path):
            _trace(engine, "Media.Play（播放音頻）：找不到音樂文件 %s" % path)
            return 0
        if IS_WINDOWS:
            import ctypes
            # SND_FILENAME | SND_ASYNC
            ok = ctypes.windll.winmm.PlaySoundW(path, None, 0x00020000 | 0x0001)
            return 1 if ok else 0
        _trace(engine, "Media.Play（播放音頻）：非 Windows 環境不播放聲音（%s）" % path)
        return 0
    if m == "stop":
        if IS_WINDOWS:
            import ctypes
            ctypes.windll.winmm.PlaySoundW(None, None, 0)
        return 1
    if m == "vol":  # Vol(音量值)（Media.ini 設置系統音量）
        # 清單34C 證實（0x100016b0）：mixer 值=level*65535/100
        # 無夾值；超出範圍 mixer 飽和/失敗，本版夾 0~100 等效。
        level = max(0, min(100, _int(v[0])))
        if IS_WINDOWS:
            import ctypes
            vol = int(level / 100.0 * 0xFFFF)
            ctypes.windll.winmm.waveOutSetVolume(0, vol | (vol << 16))
        else:
            _trace(engine, "Media.Vol（設置系統音量）：非 Windows 環境不調整音量")
        return 1
    if m == "ocr":
        # 推定簽名（無原版證據，見 ocr_template 上方說明）：
        # OCR(圖片路徑) 或 OCR(x1,y1,x2,y2[,模式])，回傳文字字串
        mode = _str(v[4]).strip().lower() if len(v) > 4 else ""
        if isinstance(v[0], str) and v[0].strip() and \
                (len(v) < 2 or v[1] is None):
            path = _resolve(engine, v[0])
            if not os.path.isfile(path):
                raise PluginError("Media.OCR（文字辨識，推定簽名）："
                                  "找不到圖片檔案 %s" % path)
            with open(path, "rb") as fh:
                raw = fh.read()
            w, h, data, _alpha = parse_image(raw)
            bmp = raw if raw[:2] == b"BM" else _make_bmp(w, h, data)
        elif len(v) >= 4 and v[3] is not None:
            x1, y1, x2, y2 = (_int(v[0]), _int(v[1]),
                              _int(v[2]), _int(v[3]))
            if x2 < x1 or y2 < y1:
                raise PluginError("Media.OCR（文字辨識，推定簽名）：區域"
                                  "右下座標應不小於左上，收到 (%d,%d)-(%d,%d)"
                                  % (x1, y1, x2, y2))
            w, h, data = _backend(engine).capture_region(x1, y1, x2, y2)
            bmp = _make_bmp(w, h, data)
        else:
            raise PluginError("Media.OCR（文字辨識，推定簽名，無原版證據）："
                              "用法 OCR(圖片路徑) 或 OCR(x1,y1,x2,y2)")
        if mode != "template":
            text = _ocr_winrt(engine, bmp)
            if text:
                return text
        _trace(engine, "Media.OCR：模板比對降級辨識（ASCII 大寫/數字/"
               "符號；中文與複雜字體辨識不了，推定簽名）")
        return ocr_template(w, h, data)
    raise _unknown_method("Media", method)


# ---------- Encrypt 加解密插件 ----------
def _encrypt_plugin(engine, method, refs):
    v = _vals(refs)
    m = method.lower()
    if m == "md5string":
        # 清單34C 證實（Encrypt.dll 0x100010c0）：輸入空字串
        # 直接回 ""（非空資料 MD5）。ANSI 位元組 Big5 優先。
        text = _str(v[0]) if v else ""
        if not text:
            return ""
        try:
            data = text.encode("big5")
        except UnicodeEncodeError:
            data = text.encode("utf-8")
        return hashlib.md5(data).hexdigest()
    if m == "md5file":
        path = _resolve(engine, v[0])
        if not os.path.isfile(path):
            # 清單34C 證實（0x100012b0）：不存在/開檔失敗回 ""
            return ""
        digest = hashlib.md5()
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(65536), b""):
                digest.update(chunk)
        return digest.hexdigest()
    raise _unknown_method("Encrypt", method)


# ---------- Console 控制台插件 ----------
_console_open = [False]


def _console_plugin(engine, method, refs):
    v = _vals(refs)
    m = method.lower()
    if m == "open":
        # Windows 圖形程式無主控台時 AllocConsole；此處以標準輸出/調試輸出呈現
        if IS_WINDOWS:
            try:
                import ctypes
                ctypes.windll.kernel32.AllocConsole()
            except Exception:
                pass
        _console_open[0] = True
        return 1
    if m == "close":
        # 清單34C 證實（Console.dll 0x10001140）：FreeConsole
        # BOOL，未開啟回 0。
        was = _console_open[0]
        if IS_WINDOWS:
            try:
                import ctypes
                ctypes.windll.kernel32.FreeConsole()
            except Exception:
                pass
        _console_open[0] = False
        return 1 if was else 0
    if m == "writeline":
        # 清單34C 證實（0x10001250）：自動 Open，WriteFile 原文
        # 不補換行，回寫入位元組數。
        _console_open[0] = True
        text = _str(v[0]) if v else ""
        sys.stdout.write(text)
        sys.stdout.flush()
        _trace(engine, text)
        try:
            return len(text.encode("big5"))
        except UnicodeEncodeError:
            return len(text.encode("utf-8"))
    if m == "readline":
        _console_open[0] = True   # 證實自動 Open（0x10001160）
        # Step14K（E轉交）：stdin 阻塞時 stop 喚不醒（控制台Console
        # 插件.Q:7 實跑 stuck）。改 daemon 執行緒讀一行＋主執行緒
        # 輪詢引擎 stop 事件；停止時回 ""，下一語句 checkpoint
        # 即拋 EndScript。降級明標：被遺棄的讀取執行緒可能吃掉
        # 之後輸入的一行（同引擎 WaitKey 作法）。
        import threading
        result = {}

        def _read():
            # 用 os.read 逐位元組讀，避免 input() 持有 stdin 緩衝鎖，
            # 被遺棄的 daemon 執行緒會卡住直譯器關閉 flush stdin
            try:
                fd = sys.stdin.fileno()
                buf = b""
                while not buf.endswith(b"\n"):
                    chunk = os.read(fd, 1)
                    if not chunk:
                        break
                    buf += chunk
                result["line"] = buf.decode(
                    "utf-8", "replace").rstrip("\r\n")
            except Exception:
                try:
                    result["line"] = input()
                except Exception:
                    result["line"] = ""

        worker = threading.Thread(target=_read, daemon=True)
        worker.start()
        stop_event = getattr(engine, "_stop_event", None)
        while worker.is_alive():
            if stop_event is not None and stop_event.is_set():
                return ""
            worker.join(0.05)
        return result.get("line", "")
    if m == "waitkey":
        _console_open[0] = True   # 證實自動 Open（0x10001290）回虛擬鍵碼
        backend = getattr(engine, "backend", None)
        if backend is not None:
            return backend.wait_key()
        try:
            return ord(input()[:1] or "\r")
        except EOFError:
            return 13
    raise _unknown_method("Console", method)


# ---------- Pic 圖像插件 ----------
def _pic_plugin(engine, method, refs):
    v = _vals(refs)
    m = method.lower()
    b = None            # Pic.ini 參數先驗證，截圖/找圖才取 backend
    if m == "printscreen":
        # PrintScreen(x1,y1,x2,y2,路徑)：存 BMP；.jpg 目前降級存 BMP 內容並提示
        x1, y1, x2, y2 = _int(v[0]), _int(v[1]), _int(v[2]), _int(v[3])
        # 清單35：原版取路徑右 4 字元比對副檔名，空路徑亦非
        # .bmp/.jpg 而加 ".bmp" 存檔，不報錯（清單30 Pic 節）。
        # 證實：非 .bmp/.jpg（全小/全大）自動加 .bmp，不報錯
        raw = _str(v[4])
        if not raw.endswith((".bmp", ".BMP", ".jpg", ".JPG")):
            raw = raw + ".bmp"
        path = _resolve(engine, raw)
        b = _backend(engine)
        w, h, data = b.capture_region(x1, y1, x2, y2)
        parent = os.path.dirname(os.path.abspath(path))
        os.makedirs(parent, exist_ok=True)
        open(path, "wb").write(_make_bmp(w, h, data))
        if path.lower().endswith((".jpg", ".jpeg")):
            _trace(engine, "Pic.PrintScreen（屏幕範圍截圖，支持jpg和bmp）：JPG 編碼尚未支援，已以 BMP 格式內容存入 %s" % path)
        return 1
    if m in ("findpic", "findpicex"):
        # Pic.ini 僅列 PrintScreen；FindPic 為別名擴充（推定簽名同
        # ColorEx.FindPic 前 6 參數），不列入 PLUGIN_UI
        x1, y1, x2, y2 = _region(v)
        sim = _sim(v[5], lo=0.5) if len(v) > 5 else 0.9
        pic = _load_pic(engine, v[4])
        b = _backend(engine)
        w, h, data = b.capture_region(x1, y1, x2, y2)
        fx, fy = _find_pic_in(data, w, h, 0, 0, w - 1, h - 1, pic, sim)
        return "-1|-1" if fx < 0 else "%d|%d" % (fx + x1, fy + y1)
    raise _unknown_method("Pic", method)


# ---------- Net 網絡插件 ----------
def _net_plugin(engine, method, refs):
    v = _vals(refs)
    m = method.lower()
    if m == "isonline":
        try:
            # Net.ini「斷線返回(False),否則返回(True)」；不改全域 timeout
            socket.create_connection(("8.8.8.8", 53), timeout=2).close()
            return True
        except OSError:
            return False
    if m == "dialup":  # DialUp(連線名稱)：Windows 以 rasdial 撥號
        name = _str(v[0]).strip() if v else ""
        if not name:
            raise PluginError("Net.DialUp（撥號遠程網絡連接）需要網絡"
                              "連接名字（Net.ini）")
        if not IS_WINDOWS:
            # Step14K（E轉交）：範例註解「失敗返回 False」且以
            # Goto 重撥（網絡Net插件.Q:3-6）；拋錯會整支停掉，
            # 改回 False＋TracePrint 明說降級。
            _trace(engine, "Net.DialUp：此環境非 Windows 無法撥號，"
                           "依原版失敗語意返回 False")
            return False
        try:
            ret = subprocess.call(["rasdial", name])
        except OSError:
            return False
        return ret == 0
    if m == "hangup":
        if not IS_WINDOWS:
            _trace(engine, "Net.HangUp：此環境非 Windows 無法斷開撥號，"
                           "返回 False")
            return False
        name = _str(v[0]) if v else ""
        ret = subprocess.call(["rasdial", name, "/disconnect"] if name
                              else ["rasdial", "/disconnect"])
        return ret == 0
    raise _unknown_method("Net", method)


# ---------- Memory 內存進程插件 ----------
# 清單34C 證實（Memory.dll 0x100010c0 跳表）：1=0x40 IDLE、
# 2=0x4000 BELOW_NORMAL、3=0x20 NORMAL、4=0x8000 ABOVE_NORMAL、
# 5=0x80 HIGH、6=0x100 REALTIME
_PRIORITY_CLASSES = {1: 0x40, 2: 0x4000, 3: 0x20, 4: 0x8000, 5: 0x80, 6: 0x100}


def _memory_plugin(engine, method, refs):
    v = _vals(refs)
    # Memory.ini 值域先驗證（等級1-6、改值>=1、長度非負），
    # 無 backend 時以 is_windows=False 讓 _require_windows 明確報錯
    b = getattr(engine, "backend", None)
    if b is None:
        class _NoBackend:
            is_windows = False
        b = _NoBackend()
    m = method.lower()

    def _require_windows(action):
        if not b.is_windows:
            raise PluginError("Memory.%s（%s）需要 Windows 進程內存存取，"
                              "目前為非 Windows（Mock）環境，無法執行"
                              % (action, plugin_display_name("Memory", action)
                                 or "內存/進程插件"))

    if m == "readmemory":
        # 相容別名：原版 ReadMemory 為內建命令（見 qm_engine），
        # Plugin.Memory.ReadMemory(位址,類型,輸出值) 同簽名轉呼叫後端。
        if len(refs) < 3:
            raise PluginError("Memory.ReadMemory 需要 3 個參數"
                              "（記憶體位址,類型,輸出值）")
        addr, typ = _int(v[0]), _int(v[1])
        sizes = {0: 1, 1: 2, 2: 4}
        if typ not in sizes:
            raise PluginError("Memory.ReadMemory 類型只能是 "
                              "0-位元組、1-整數、2-長整數")
        reader = getattr(b, "read_memory", None)
        data = reader(addr, sizes[typ]) if callable(reader) else b""
        if isinstance(data, int):   # 清單35：同引擎 ReadMemory 正規化
            bits = sizes[typ] * 8
            value = data & ((1 << bits) - 1)
            if value >= (1 << (bits - 1)):
                value -= 1 << bits
            refs[2].value = value
            return value
        if not isinstance(data, (bytes, bytearray)):
            data = b""
        if len(data) < sizes[typ]:
            raise PluginError("Memory.ReadMemory 讀取記憶體位址 &H%X 失敗"
                              "（位址無效、權限不足，或非 Windows 環境）" % addr)
        value = int.from_bytes(data[:sizes[typ]], "little", signed=True)
        refs[2].value = value
        return value
    if m in ("read8bit", "read16bit", "read32bit", "readsingle", "readdouble",
             "readstring"):
        if m == "readstring" and len(v) > 2 and _int(v[2], 255) <= 0:
            # 清單35證實（Memory.dll 0x10001800）：4096 位元組清零
            # 緩衝 + ReadProcessMemory，長度<=0 讀取失敗回 ""，
            # 不報錯（同 ReadBinary 長度<=0 回 ""）。
            return ""
        _require_windows(method)
        hwnd, addr = _int(v[0]), _int(v[1])
        sizes = {"read8bit": ("<B", 1), "read16bit": ("<H", 2),
                 "read32bit": ("<I", 4), "readsingle": ("<f", 4),
                 "readdouble": ("<d", 8)}
        if m == "readstring":
            # 長度省略預設 255（推定，Memory.ini 簽名含長度參數）
            # 長度上限 4096（原版緩衝大小；超過原版溢位不複製）
            length = min(_int(v[2], 255) if len(v) > 2 else 255, 4096)
            data = b.process_read(hwnd, addr, length)
            data = data.split(b"\x00")[0]
            for enc in ("big5", "gbk", "utf-8"):
                try:
                    return data.decode(enc)
                except UnicodeDecodeError:
                    continue
            return data.decode("utf-8", "replace")
        fmt, size = sizes[m]
        data = b.process_read(hwnd, addr, size)
        # 清單34C 證實（Read8Bit 0x100012d0 等）：回傳 BSTR，
        # 整數 "%u"、浮點 "%f"；讀取失敗緩衝為 0 回 "0"/
        # "0.000000"，不報錯。
        if len(data) < size:
            return "0.000000" if fmt in ("<f", "<d") else "0"
        value = struct.unpack(fmt, data)[0]
        return "%f" % value if fmt in ("<f", "<d") else "%u" % value
    if m in ("write8bit", "write16bit", "write32bit", "writesingle",
             "writedouble", "writestring"):
        _require_windows(method)
        hwnd, addr = _int(v[0]), _int(v[1])
        if m == "writestring":
            try:
                data = _str(v[2]).encode("big5")
            except UnicodeEncodeError:
                data = _str(v[2]).encode("utf-8")
        else:
            fmt = {"write8bit": "<B", "write16bit": "<H", "write32bit": "<I",
                   "writesingle": "<f", "writedouble": "<d"}[m]
            value = _num(v[2])
            data = struct.pack(fmt, value if fmt in ("<f", "<d") else int(value))
        return b.process_write(hwnd, addr, data)
    if m in ("find8bit", "find16bit", "find32bit", "findstring"):
        # Find*(hwnd, 值/字串, 起始位址, 結束位址, 步長) -> 第一個符合位址，找不到 0
        # 步長值域先驗證（非 Windows 也先報參數錯，同 SetProcessLive 等級驗證）
        _step = _int(v[4], 1) if len(v) > 4 and v[4] is not None else 1
        # 清單34C 證實（Find8Bit 0x10001960 等）：步長<=0 回 "0"；
        # 起始位址 <=0x590000 夾至 0x590000（Find 全系同）；
        # 回傳 BSTR "%u"，找不到 "0"，含結束位址。
        if _step < 1:
            return "0"
        _require_windows(method)
        hwnd = _int(v[0])
        start, end = max(_int(v[2]), 0x590000), _int(v[3])
        step = _step  # 省略預設 1（推定，Memory.ini「移動步長」）
        if m == "findstring":
            try:
                needle = _str(v[1]).encode("big5")
            except UnicodeEncodeError:
                needle = _str(v[1]).encode("utf-8")
        else:
            fmt = {"find8bit": "<B", "find16bit": "<H", "find32bit": "<I"}[m]
            needle = struct.pack(fmt, _int(v[1]))
        addr = start
        chunk_size = 65536
        while addr <= end:
            size = min(chunk_size, end - addr + len(needle))
            data = b.process_read(hwnd, addr, size)
            if data:
                pos = 0
                while True:
                    idx = data.find(needle, pos)
                    if idx < 0 or addr + idx > end:
                        break
                    if (addr + idx - start) % step == 0:
                        return "%u" % (addr + idx)
                    pos = idx + 1
            addr += size
        return "0"
    if m == "readbinary":
        # 清單34C 證實（0x10002080）：大寫十六進位每位元組兩字元；
        # 長度<=0 回 ""。讀取失敗原版格式化未初始化緩衝（bug）
        # 不複製，本版回實際讀到部分。
        length = _int(v[2], 0) if len(v) > 2 else 0
        if length <= 0:
            return ""
        _require_windows(method)
        hwnd, addr = _int(v[0]), _int(v[1])
        data = b.process_read(hwnd, addr, length)
        return data.hex().upper()
    if m == "findbinary":
        # FindBinary(窗口句柄,搜索二進制數據,匹配長度,起始地址,中止地址,
        # 移動步長[,改值>=1])（證據：Memory.ini、Memory.dll 字串 FindBinary）。
        # 數據格式推定：十六進位字串（可含空白）；非十六進位則以 Big5 位元組比對。
        # 回傳第一個符合位址，找不到 0（比照 Find8Bit 等，推定）。
        # Memory.ini 第 7 參數「改值要大於等於1」：有給就驗證
        # 清單30證實：原版 dispatch 僅 6 參數，第7參數不存在不驗證
        _step = _int(v[5], 1) if len(v) > 5 and v[5] is not None else 1
        if _step < 1:
            return "0"   # 同 Find 系證實（步長<=0 回 "0"）
        _require_windows(method)
        hwnd = _int(v[0])
        raw = _str(v[1]).replace(" ", "").replace("|", "")
        try:
            needle = bytes.fromhex(raw) if raw else b""
        except ValueError:
            try:
                needle = _str(v[1]).encode("big5")
            except UnicodeEncodeError:
                needle = _str(v[1]).encode("utf-8")
        match_len = _int(v[2], 0) if len(v) > 2 else 0
        if match_len > 0:
            needle = needle[:match_len]
        start, end = max(_int(v[3]), 0x590000), _int(v[4])
        step = _step
        if not needle:
            return "0"
        addr = start
        while addr <= end:
            size = min(65536, end - addr + len(needle))
            data = b.process_read(hwnd, addr, size)
            if data:
                pos = 0
                while True:
                    idx = data.find(needle, pos)
                    if idx < 0 or addr + idx > end:
                        break
                    if (addr + idx - start) % step == 0:
                        return "%u" % (addr + idx)
                    pos = idx + 1
            addr += size
        return "0"
    if m == "getprocesslive":  # 取得程序優先級代碼
        # 清單34C 證實（0x10001190）：hwnd=-1 為本進程，
        # 未知等級/失敗回 0。
        _require_windows(method)
        import ctypes
        if _int(v[0]) == -1:
            handle = ctypes.windll.kernel32.GetCurrentProcess()
            cls = ctypes.windll.kernel32.GetPriorityClass(handle)
            for code, value in _PRIORITY_CLASSES.items():
                if cls == value:
                    return code
            return 0
        pid = b._pid_of(_int(v[0]))
        handle = ctypes.windll.kernel32.OpenProcess(0x0400, False, pid)
        if not handle:
            return 0
        try:
            cls = ctypes.windll.kernel32.GetPriorityClass(handle)
            for code, value in _PRIORITY_CLASSES.items():
                if cls == value:
                    return code
            return 0
        finally:
            ctypes.windll.kernel32.CloseHandle(handle)
    if m == "setprocesslive":  # 設定程序優先級代碼
        # Memory.ini「設置進程優先級(窗口句柄,進程等級1-6)」先驗值域
        # 清單34C 證實（0x100010c0）：等級非 1-6 回 0；
        # hwnd=-1 為本進程；回 SetPriorityClass BOOL。
        cls = _PRIORITY_CLASSES.get(_int(v[1]))
        if cls is None:
            return 0
        _require_windows(method)
        import ctypes
        if _int(v[0]) == -1:
            return 1 if ctypes.windll.kernel32.SetPriorityClass(
                ctypes.windll.kernel32.GetCurrentProcess(), cls) else 0
        pid = b._pid_of(_int(v[0]))
        handle = ctypes.windll.kernel32.OpenProcess(0x0200, False, pid)
        if not handle:
            return 0
        try:
            return 1 if ctypes.windll.kernel32.SetPriorityClass(handle, cls) else 0
        finally:
            ctypes.windll.kernel32.CloseHandle(handle)
    if m == "terminateproc":
        _require_windows(method)
        return b.process_terminate(_int(v[0]))
    if m in ("suspendprocess", "resumeprocess"):
        # 額外提供（非原版範例方法）：暫停/恢復程序，請謹慎使用
        _require_windows(method)
        return b.process_suspend(_int(v[0]), suspend=(m == "suspendprocess"))
    raise _unknown_method("Memory", method)



# 清單29：xlsx 真格式（標準庫 zip+xml，取代 CSV 降級）。
# 原版 Office 插件經 Excel COM 讀寫；無 COM 時 .xlsx 以
# OOXML 直接讀寫常用格（值/字串，多工作表），公式只讀快取值、
# 寫入為值，無格式。舊 .xls 二進位格式維持 CSV 降級揭露。
def _xlsx_read(path):
    import zipfile
    import xml.etree.ElementTree as ET
    ns = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
          "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships"}
    sheets = []
    with zipfile.ZipFile(path) as z:
        names = set(z.namelist())
        shared = []
        if "xl/sharedStrings.xml" in names:
            root = ET.fromstring(z.read("xl/sharedStrings.xml"))
            for si in root.findall("m:si", ns):
                shared.append("".join(t.text or "" for t in si.iter(
                    "{%s}t" % ns["m"])))
        wb = ET.fromstring(z.read("xl/workbook.xml"))
        rels = {}
        if "xl/_rels/workbook.xml.rels" in names:
            rr = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
            for rel in rr:
                rels[rel.get("Id")] = rel.get("Target")
        for sh in wb.iter("{%s}sheet" % ns["m"]):
            target = rels.get(sh.get("{%s}id" % ns["r"]), "")
            if not target.startswith("xl/"):
                target = "xl/" + target.lstrip("/")
            rows = []
            if target in names:
                root = ET.fromstring(z.read(target))
                for row in root.iter("{%s}row" % ns["m"]):
                    ridx = int(row.get("r", len(rows) + 1)) - 1
                    while len(rows) <= ridx:
                        rows.append([])
                    for c in row.findall("m:c", ns):
                        ref = c.get("r", "")
                        col = 0
                        for ch in ref:
                            if ch.isalpha():
                                col = col * 26 + (ord(ch.upper()) - 64)
                            else:
                                break
                        col -= 1
                        if col < 0:
                            continue
                        while len(rows[ridx]) <= col:
                            rows[ridx].append("")
                        t = c.get("t")
                        v_el = c.find("m:v", ns)
                        is_el = c.find("m:is", ns)
                        if t == "s" and v_el is not None:
                            idx = int(float(v_el.text or 0))
                            val = shared[idx] if 0 <= idx < len(shared) else ""
                        elif t == "inlineStr" and is_el is not None:
                            val = "".join(x.text or "" for x in is_el.iter(
                                "{%s}t" % ns["m"]))
                        elif v_el is not None:
                            val = v_el.text or ""
                            try:
                                f = float(val)
                                val = int(f) if f == int(f) else f
                            except ValueError:
                                pass
                        else:
                            val = ""
                        rows[ridx][col] = val
            sheets.append(rows)
    return sheets or [[]]


def _xlsx_write(path, sheets):
    import zipfile
    from xml.sax.saxutils import escape

    def col_name(n):
        out = ""
        while n > 0:
            n, r = divmod(n - 1, 26)
            out = chr(65 + r) + out
        return out

    sheet_xmls = []
    for rows in sheets:
        parts = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
                 '<worksheet xmlns="http://schemas.openxmlformats.org/'
                 'spreadsheetml/2006/main"><sheetData>']
        for ri, row in enumerate(rows, 1):
            parts.append('<row r="%d">' % ri)
            for ci, val in enumerate(row, 1):
                if val == "" or val is None:
                    continue
                ref = "%s%d" % (col_name(ci), ri)
                try:
                    num = float(val)
                    if str(val).strip() not in ("",) and \
                            not (isinstance(val, str) and
                                 val.strip().lstrip("-").isdigit() is False
                                 and any(ch.isalpha() for ch in val)):
                        parts.append('<c r="%s"><v>%r</v></c>' % (ref, num))
                        continue
                except (TypeError, ValueError):
                    pass
                parts.append('<c r="%s" t="inlineStr"><is><t>%s</t></is></c>'
                             % (ref, escape(str(val))))
            parts.append("</row>")
        parts.append("</sheetData></worksheet>")
        sheet_xmls.append("".join(parts))
    wb_sheets = "".join(
        '<sheet name="Sheet%d" sheetId="%d" r:id="rId%d"/>'
        % (i + 1, i + 1, i + 1) for i in range(len(sheets)))
    wb_rels = "".join(
        '<Relationship Id="rId%d" Type="http://schemas.openxmlformats.org/'
        'officeDocument/2006/relationships/worksheet" '
        'Target="worksheets/sheet%d.xml"/>' % (i + 1, i + 1)
        for i in range(len(sheets)))
    overrides = "".join(
        '<Override PartName="/xl/worksheets/sheet%d.xml" ContentType='
        '"application/vnd.openxmlformats-officedocument.spreadsheetml.'
        'worksheet+xml"/>' % (i + 1) for i in range(len(sheets)))
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml",
                   '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                   '<Types xmlns="http://schemas.openxmlformats.org/package/'
                   '2006/content-types"><Default Extension="rels" '
                   'ContentType="application/vnd.openxmlformats-package.'
                   'relationships+xml"/><Default Extension="xml" '
                   'ContentType="application/xml"/><Override '
                   'PartName="/xl/workbook.xml" ContentType="application/'
                   'vnd.openxmlformats-officedocument.spreadsheetml.sheet.'
                   'main+xml"/>' + overrides + "</Types>")
        z.writestr("_rels/.rels",
                   '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                   '<Relationships xmlns="http://schemas.openxmlformats.org/'
                   'package/2006/relationships"><Relationship Id="rId1" '
                   'Type="http://schemas.openxmlformats.org/officeDocument/'
                   '2006/relationships/officeDocument" '
                   'Target="xl/workbook.xml"/></Relationships>')
        z.writestr("xl/workbook.xml",
                   '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                   '<workbook xmlns="http://schemas.openxmlformats.org/'
                   'spreadsheetml/2006/main" xmlns:r="http://schemas.'
                   'openxmlformats.org/officeDocument/2006/relationships">'
                   "<sheets>" + wb_sheets + "</sheets></workbook>")
        z.writestr("xl/_rels/workbook.xml.rels",
                   '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                   '<Relationships xmlns="http://schemas.openxmlformats.org/'
                   'package/2006/relationships">' + wb_rels +
                   "</Relationships>")
        for i, xml in enumerate(sheet_xmls):
            z.writestr("xl/worksheets/sheet%d.xml" % (i + 1), xml)


# ---------- Office 辦公文檔插件 ----------
_office_state = {"path": None, "rows": None, "com": None, "workbook": None, "sheets": None}


def _office_plugin(engine, method, refs):
    v = _vals(refs)
    m = method.lower()
    if m == "openxls":
        if not _str(v[0]).strip():
            raise PluginError("Office.OpenXls（打開Excel文檔）需要文件"
                              "路徑（Office.ini）")
        path = _resolve(engine, v[0])
        _office_state["path"] = path
        # Windows 且有 win32com 時用 Excel COM；否則 .csv 降級
        if IS_WINDOWS and not path.lower().endswith(".csv"):
            try:
                import win32com.client  # type: ignore
                app = win32com.client.Dispatch("Excel.Application")
                app.Visible = False
                if os.path.isfile(path):
                    wb = app.Workbooks.Open(path)
                else:
                    wb = app.Workbooks.Add()
                _office_state["com"] = app
                _office_state["workbook"] = wb
                return 1
            except Exception as exc:
                _trace(engine, "Office.OpenXls：Excel COM 不可用（%s），改以 CSV 降級模式" % exc)
        if path.lower().endswith(".xlsx"):
            # 清單29：xlsx 真格式讀寫（多工作表、值/字串）
            _office_state["sheets"] = _xlsx_read(path) \
                if os.path.isfile(path) else [[]]
            _office_state["rows"] = None
            return 1
        if path.lower().endswith(".xls"):
            _trace(engine, "Office.OpenXls（打開Excel文檔）：目前環境無 Excel COM，"
                           ".xls 以 CSV 文字降級讀寫（限制：僅第 1 工作表頁、無格式）")
        rows = []
        if os.path.isfile(path):
            text = _read_text_file(path)
            rows = list(csv.reader(io.StringIO(text)))
        _office_state["rows"] = rows
        return 1
    if m in ("readxls", "writexls"):
        # ReadXls(工作表頁,行,列) / WriteXls(工作表頁,行,列,寫入內容)
        # （Office.ini，皆 1 起算）；範例變體：全面測試.Q
        # WriteXls(1,1,1,Text,XmlPath)/ReadXls(1,1,1,XmlPath) 末參數
        # 為文件路徑——與目前開啟檔不同時先 OpenXls 該路徑再讀寫，
        # 不可忽略而寫到先前開啟的檔案。
        path_arg = v[4] if m == "writexls" and len(v) > 4 else \
            (v[3] if m == "readxls" and len(v) > 3 else None)
        if path_arg is not None and _str(path_arg).strip():
            want = _resolve(engine, path_arg)
            if _office_state.get("path") != want:
                _office_plugin(engine, "OpenXls",
                               [type("R", (), {"value": path_arg})()])
        sheet, row, col = _int(v[0], 1), _int(v[1], 1), _int(v[2], 1)
        # Office.ini「(工作表頁,行,列)」皆 1 起算；0/負數不可默認改寫末列
        if sheet < 1 or row < 1 or col < 1:
            raise PluginError("Office.%s（%sExcel文檔單元格）工作表頁、"
                              "行、列應為 1 起算，收到 (%s,%s,%s)"
                              "（Office.ini）"
                              % (method, "讀取" if m == "readxls" else "寫入",
                                 sheet, row, col))
        wb = _office_state.get("workbook")
        if wb is not None:
            ws = wb.Worksheets(sheet)
            if m == "readxls":
                value = ws.Cells(row, col).Value
                return "" if value is None else value
            ws.Cells(row, col).Value = v[3]
            return 1
        sheets = _office_state.get("sheets")
        if sheets is not None:
            while len(sheets) < sheet:
                sheets.append([])
            rows = sheets[sheet - 1]
            if m == "readxls":
                if 1 <= row <= len(rows) and 1 <= col <= len(rows[row - 1]):
                    return rows[row - 1][col - 1]
                return ""
            while len(rows) < row:
                rows.append([])
            while len(rows[row - 1]) < col:
                rows[row - 1].append("")
            rows[row - 1][col - 1] = v[3]
            return 1
        rows = _office_state.get("rows")
        if rows is None:
            raise PluginError("Office.%s：尚未 OpenXls（打開Excel文檔）打開文件" % method)
        if sheet != 1:
            _trace(engine, "Office：CSV 降級模式僅支援第 1 工作表頁，忽略工作表頁 %d" % sheet)
        if m == "readxls":
            if 1 <= row <= len(rows) and 1 <= col <= len(rows[row - 1]):
                return rows[row - 1][col - 1]
            return ""
        while len(rows) < row:
            rows.append([])
        while len(rows[row - 1]) < col:
            rows[row - 1].append("")
        rows[row - 1][col - 1] = _str(v[3])
        return 1
    if m == "closexls":
        wb = _office_state.get("workbook")
        if wb is not None:
            path = _office_state["path"]
            wb.SaveAs(path) if path and not os.path.isfile(path) else wb.Save()
            wb.Close()
            _office_state["com"].Quit()
        elif _office_state.get("sheets") is not None and _office_state.get("path"):
            _xlsx_write(_office_state["path"], _office_state["sheets"])
        elif _office_state.get("rows") is not None and _office_state.get("path"):
            buf = io.StringIO()
            csv.writer(buf).writerows(_office_state["rows"])
            _write_text_file(_office_state["path"], buf.getvalue())
        _office_state.update(path=None, rows=None, com=None, workbook=None,
                             sheets=None)
        return 1
    raise _unknown_method("Office", method)


# ---------- Web 網頁插件：Chrome DevTools Protocol（Step13N） ----------
# 證據：Web.ini 35 方法中文簽名（左值簡體/右值繁體）、Web.dll 方法字串
# 與參數名（HtmlClick lpszArg、HtmlGet lpszType、RunJS nType/lpszJquery、
# Refresh refreshType、TabGoto nTabId、ScrollTo posOfScroll 等，靜態字串
# 檢視，未執行原版）、QMScript/網頁/*.Q 範例特徵碼寫法：
#   HtmlInput(txt,"tag:input&name:wd")、HtmlClick("tag:INPUT&type:submit")、
#   HtmlClick("id:btn_summit")、HtmlClick("tag:SPAN&txt*:全部歌曲&index:0")、
#   HtmlGet("offset","tag:INPUT&type:submit") 回傳 "x|y"（範例以 InStr "|"
#   分割）。原版靠 WQM（IE 核心）；本復刻改接本機 Chrome/Edge 的
#   DevTools Protocol（CDP）：純標準函式庫 socket 自寫 WebSocket client，
#   連 127.0.0.1 除錯埠（預設 9222，環境變數 QM_WEB_CDP_PORT 可改）。
# 啟用方式（無瀏覽器時錯誤訊息亦會說明）：先關閉 Chrome，再以
#   chrome.exe --remote-debugging-port=9222 --user-data-dir=C:\qm-chrome
# 啟動（新版 Chrome 對預設使用者目錄禁用遠端除錯，必須另給 user-data-dir）。
# 推定/降級（無原版證據者明標）：TabGoto 序號 0 起算（比照 index:0）；
# HtmlClick/Input/Check/Select 找到回 1、找不到回 0；HtmlGet 非 offset
# 類型 text/value/html/href 等對映（其餘視為屬性名）；RunJS 類型 0/空=
# 執行 JS 查詢語句回傳值、1/jquery/selector=以 CSS 選擇器回傳特徵串
# （參數名 lpszJquery 暗示 jQuery 查詢，語意推定）；GetHwnd 回前景窗口
# 句柄（CDP 無 IE 句柄，降級）；GetDialogContent 回頁面 dialog 元素文字
# （降級）；ClearHistory CDP 無此 API，明確報錯不假裝（ClearTemp/
# ClearCookie 以 Network.clearBrowserCache/Cookies 實作）。

_WEB_CDP_HINT = (
    "請先以除錯埠啟動 Chrome/Edge：關閉瀏覽器後執行 "
    "chrome.exe --remote-debugging-port=%d --user-data-dir=C:\\qm-chrome"
    "（新版 Chrome 對預設使用者目錄禁用遠端除錯，必須另給 "
    "--user-data-dir；埠號可用環境變數 QM_WEB_CDP_PORT 修改）")


def _web_cdp_port():
    try:
        return int(os.environ.get("QM_WEB_CDP_PORT", "") or 9222)
    except ValueError:
        return 9222


class _CDPWebSocket:
    """最小 WebSocket client（RFC6455，僅供本機 CDP ws:// 使用）。

    純 socket：HTTP Upgrade 握手、client 遮罩送框、接收組裝分片、
    ping 自動回 pong。只支援 ws（CDP 本機除錯埠即 ws），不支援 wss。
    """

    def __init__(self, url, timeout=5.0):
        import urllib.parse
        parts = urllib.parse.urlsplit(url)
        if parts.scheme not in ("ws", ""):
            raise PluginError("Web CDP 只支援 ws:// 本機連線：%s" % url)
        host = parts.hostname or "127.0.0.1"
        port = parts.port or 80
        path = parts.path or "/"
        if parts.query:
            path += "?" + parts.query
        self._sock = socket.create_connection((host, port), timeout=timeout)
        self._sock.settimeout(timeout)
        self._buf = b""
        key = base64.b64encode(os.urandom(16)).decode("ascii")
        request = (
            "GET %s HTTP/1.1\r\nHost: %s:%d\r\nUpgrade: websocket\r\n"
            "Connection: Upgrade\r\nSec-WebSocket-Key: %s\r\n"
            "Sec-WebSocket-Version: 13\r\n\r\n" % (path, host, port, key))
        self._sock.sendall(request.encode("ascii"))
        header = b""
        while b"\r\n\r\n" not in header:
            chunk = self._sock.recv(4096)
            if not chunk:
                raise PluginError("Web CDP WebSocket 握手失敗（連線被關閉）")
            header += chunk
            if len(header) > 65536:
                raise PluginError("Web CDP WebSocket 握手回應過大")
        head, _, rest = header.partition(b"\r\n\r\n")
        if b" 101" not in head.split(b"\r\n", 1)[0]:
            raise PluginError("Web CDP WebSocket 握手失敗：%s"
                              % head.split(b"\r\n", 1)[0].decode(
                                  "ascii", "replace"))
        self._buf = rest
        self._next_id = 0

    def _read_exact(self, count):
        while len(self._buf) < count:
            chunk = self._sock.recv(65536)
            if not chunk:
                raise PluginError("Web CDP 連線已關閉（瀏覽器可能已結束）")
            self._buf += chunk
        data, self._buf = self._buf[:count], self._buf[count:]
        return data

    def _send_frame(self, opcode, payload):
        if isinstance(payload, str):
            payload = payload.encode("utf-8")
        mask = os.urandom(4)
        length = len(payload)
        if length < 126:
            header = struct.pack("!BB", 0x80 | opcode, 0x80 | length)
        elif length < 65536:
            header = struct.pack("!BBH", 0x80 | opcode, 0x80 | 126, length)
        else:
            header = struct.pack("!BBQ", 0x80 | opcode, 0x80 | 127, length)
        masked = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
        self._sock.sendall(header + mask + masked)

    def _recv_message(self):
        """收一則完整訊息（組裝分片、ping 回 pong），回傳文字。"""
        payload = b""
        while True:
            first, second = self._read_exact(2)
            fin = bool(first & 0x80)
            opcode = first & 0x0F
            length = second & 0x7F
            if length == 126:
                length = struct.unpack("!H", self._read_exact(2))[0]
            elif length == 127:
                length = struct.unpack("!Q", self._read_exact(8))[0]
            mask = self._read_exact(4) if second & 0x80 else None
            data = self._read_exact(length) if length else b""
            if mask:
                data = bytes(b ^ mask[i % 4] for i, b in enumerate(data))
            if opcode == 0x9:            # ping -> pong
                self._send_frame(0xA, data)
                continue
            if opcode == 0x8:            # close
                raise PluginError("Web CDP 連線已被瀏覽器關閉")
            payload += data
            if fin:
                return payload.decode("utf-8", "replace")

    def call(self, method, params=None):
        """送 CDP 指令並等對應 id 的回應（事件訊息略過）。"""
        self._next_id += 1
        msg_id = self._next_id
        self._send_frame(0x1, json.dumps(
            {"id": msg_id, "method": method, "params": params or {}}))
        while True:
            message = json.loads(self._recv_message())
            if message.get("id") != msg_id:
                continue                 # CDP 事件，非本次回應
            if "error" in message:
                raise PluginError("Web CDP %s 失敗：%s"
                                  % (method, message["error"].get(
                                      "message", message["error"])))
            return message.get("result") or {}

    def close(self):
        try:
            self._send_frame(0x8, b"")
        except Exception:
            pass
        try:
            self._sock.close()
        except Exception:
            pass


class _CDPSession:
    """一個 CDP 分頁 session：HTTP /json/* 管理分頁＋WebSocket 指令。

    測試可注入同介面假物件到 engine.web_cdp_session（eval_js/call/
    list_targets/new_tab/goto_tab/close_current/target_id 屬性）。
    """

    def __init__(self, port=None, timeout=5.0):
        self.port = int(port or _web_cdp_port())
        self.timeout = timeout
        self.target_id = ""
        self._ws = None
        targets = self.list_targets()
        if not targets:
            raise PluginError("Web CDP 已連上埠 %d，但沒有可操作的分頁；"
                              "請先在該 Chrome 開一個網頁分頁" % self.port)
        self._connect(targets[0])

    # ---- HTTP 分頁管理（CDP /json 端點）----
    def _http(self, path, method="GET"):
        import urllib.request
        req = urllib.request.Request(
            "http://127.0.0.1:%d%s" % (self.port, path), method=method)
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                body = resp.read().decode("utf-8", "replace")
        except Exception as exc:
            raise PluginError(
                "Web 插件無法連接本機 Chrome 除錯埠 %d（%s）。%s"
                % (self.port, exc, _WEB_CDP_HINT % self.port))
        try:
            return json.loads(body) if body.strip() else None
        except ValueError:
            return body

    def list_targets(self):
        data = self._http("/json/list")
        if not isinstance(data, list):
            return []
        return [t for t in data if isinstance(t, dict)
                and t.get("type") == "page"
                and t.get("webSocketDebuggerUrl")]

    def _connect(self, target):
        if self._ws is not None:
            self._ws.close()
        self.target_id = str(target.get("id", ""))
        self._ws = _CDPWebSocket(target["webSocketDebuggerUrl"],
                                 timeout=self.timeout)

    def _switch(self, target):
        self._http("/json/activate/" + str(target.get("id", "")))
        self._connect(target)

    def new_tab(self, url="about:blank"):
        import urllib.parse
        target = self._http("/json/new?" + urllib.parse.quote(url, safe=""),
                            method="PUT")
        if not isinstance(target, dict) or \
                not target.get("webSocketDebuggerUrl"):
            # 舊版 Chrome /json/new 回傳不完整時退回重新列分頁取最後一個
            targets = self.list_targets()
            if not targets:
                raise PluginError("Web.TabNew（創建一個新的標籤）失敗："
                                  "CDP 未回傳新分頁")
            target = targets[-1]
        self._connect(target)
        return 1

    def goto_tab(self, index):
        targets = self.list_targets()
        if index < 0 or index >= len(targets):
            raise PluginError("Web.TabGoto（跳轉到某個標籤）序號 %d 超出"
                              "目前分頁數 %d（序號 0 起算，推定）"
                              % (index, len(targets)))
        self._switch(targets[index])
        return 1

    def close_current(self):
        current = self.target_id
        if current:
            self._http("/json/close/" + current)
        targets = [t for t in self.list_targets()
                   if str(t.get("id", "")) != current]
        if targets:
            self._connect(targets[0])
        else:
            if self._ws is not None:
                self._ws.close()
            self._ws = None
            self.target_id = ""
        return 1

    # ---- CDP 指令 ----
    def call(self, method, params=None):
        if self._ws is None:
            raise PluginError("Web CDP 目前沒有分頁；請先 TabNew 或在 "
                              "Chrome 開新分頁後重試")
        try:
            return self._ws.call(method, params)
        except PluginError as exc:
            if "關閉" not in str(exc):
                raise
            # Chrome 重啟/分頁被關：重新列分頁重連一次再重試
            targets = self.list_targets()
            if not targets:
                raise
            self._connect(targets[0])
            return self._ws.call(method, params)

    def eval_js(self, expression):
        """Runtime.evaluate（returnByValue）；JS 例外轉 PluginError。"""
        result = self.call("Runtime.evaluate", {
            "expression": expression, "returnByValue": True,
            "awaitPromise": True})
        if result.get("exceptionDetails"):
            detail = result["exceptionDetails"]
            text = (detail.get("exception") or {}).get("description") \
                or detail.get("text") or "JavaScript 執行錯誤"
            raise PluginError("Web JavaScript 執行失敗：%s" % text)
        return (result.get("result") or {}).get("value")

    def close(self):
        if self._ws is not None:
            self._ws.close()
            self._ws = None


def _web_session(engine):
    """取得（或建立）engine 上的 CDP session；連不上明確報錯附啟用方式。"""
    session = getattr(engine, "web_cdp_session", None)
    if session is not None:
        return session
    session = _CDPSession()      # 連不上在此 raise PluginError（含說明）
    try:
        engine.web_cdp_session = session
    except Exception:
        pass
    return session


def _parse_feature(feature):
    """特徵碼 -> (criteria 清單, index)；格式依網頁範例（證據見上）。

    "tag:INPUT&type:submit"、"id:btn_summit"、"tag:SPAN&txt*:全部歌曲&
    index:0"：& 分隔 key:value，key 後加 * 為包含比對、無 * 為相等
    （tag/type 不分大小寫）。無 key:value 形式者視為 CSS 選擇器（擴充，
    回傳 ([("css", 選擇器, False)], 0)）。
    """
    text = _str(feature).strip()
    if not text:
        raise PluginError("Web 網頁元素特徵碼不可為空"
                          "（例：\"tag:INPUT&type:submit\"、\"id:btn_summit\"）")
    parts = re.split(r"&(?=[A-Za-z][\w-]*\*?:)", text)
    criteria = []
    index = 0
    for part in parts:
        match = re.match(r"^([A-Za-z][\w-]*)(\*?):(.*)$", part, re.S)
        if not match:
            return [("css", text, False)], 0
        key, star, value = match.group(1).lower(), match.group(2), \
            match.group(3)
        if key == "index":
            try:
                index = int(value)
            except ValueError:
                raise PluginError("Web 特徵碼 index 應為整數：%s" % text)
            continue
        criteria.append((key, value, bool(star)))
    if not criteria:
        raise PluginError("Web 網頁元素特徵碼缺少條件：%s" % text)
    return criteria, index


# DOM 比對/操作 JS：criteria 為 [[key, value, contains], ...]。
# key 對映：tag/id/name/class/type/value/txt|text/href/src/title/
# placeholder，其餘視為屬性名。index 取第 index 個符合者（0 起算）。
_WEB_JS = r"""
function __qmMatch(el, crit) {
  for (var i = 0; i < crit.length; i++) {
    var key = crit[i][0], want = crit[i][1], contains = crit[i][2], got;
    if (key === 'tag') got = el.tagName;
    else if (key === 'id') got = el.id;
    else if (key === 'name') got = el.getAttribute('name') || '';
    else if (key === 'class') got = el.className || '';
    else if (key === 'type') got = el.getAttribute('type') || '';
    else if (key === 'value') got = (el.value !== undefined ? el.value : el.getAttribute('value')) || '';
    else if (key === 'txt' || key === 'text') got = (el.innerText || el.textContent || '').trim();
    else got = el.getAttribute(key) || '';
    got = String(got);
    if (key === 'tag' || key === 'type') { got = got.toLowerCase(); want = want.toLowerCase(); }
    if (contains ? got.indexOf(want) < 0 : got !== want) return false;
  }
  return true;
}
function __qmFindAll(crit) {
  if (crit.length === 1 && crit[0][0] === 'css')
    return Array.prototype.slice.call(document.querySelectorAll(crit[0][1]));
  var all = document.querySelectorAll('*'), out = [];
  for (var i = 0; i < all.length; i++)
    if (__qmMatch(all[i], crit)) out.push(all[i]);
  return out;
}
function __qmFind(crit, index) {
  var list = __qmFindAll(crit);
  return (index >= 0 && index < list.length) ? list[index] : null;
}
function __qmFire(el, name) {
  var ev;
  try { ev = new Event(name, {bubbles: true}); }
  catch (e) { ev = document.createEvent('Event'); ev.initEvent(name, true, false); }
  el.dispatchEvent(ev);
}
function __qmSetValue(el, value) {
  var proto = el.tagName === 'TEXTAREA' ? window.HTMLTextAreaElement.prototype
            : el.tagName === 'SELECT' ? window.HTMLSelectElement.prototype
            : window.HTMLInputElement.prototype;
  var desc = Object.getOwnPropertyDescriptor(proto, 'value');
  if (desc && desc.set) desc.set.call(el, value); else el.value = value;
  __qmFire(el, 'input'); __qmFire(el, 'change');
}
"""


def _web_eval(engine, body):
    """在目前分頁執行 __qm* 輔助＋body（body 以 return 結尾給值）。"""
    session = _web_session(engine)
    return session.eval_js("(function(){%s\n%s})()" % (_WEB_JS, body))


def _web_feature_args(feature):
    criteria, index = _parse_feature(feature)
    return json.dumps(criteria), index


# ---------- Web 網頁插件（CDP 實作，見上） ----------
def _web_plugin(engine, method, refs):
    """Web 插件（證據：Web.ini 簽名、Web.dll 字串、網頁範例特徵碼）。

    Step13N：原未支援的 22 方法（HtmlClick/HtmlInput/HtmlCheck/
    HtmlSelect/HtmlGet/HtmlExists/RunJS/Back/Forward/Refresh/TabNew/
    TabGoto/TabClose/ScrollTo/GetURL/GetTitle/GetHwnd/GetDialogContent/
    SetSize/ClearCookie/ClearHistory/ClearTemp）改以 CDP 連本機 Chrome
    除錯埠實作（見上方 _CDPSession 說明與推定/降級註記）；連不上明確
    報錯並說明啟用方式。Go 優先在 CDP 分頁導覽、無 CDP 退系統瀏覽器；
    Bind 回傳進程 PID 並提示 CDP 綁定方式；滑鼠鍵盤類維持前景模擬。
    """
    v = _vals(refs)
    m = method.lower()
    if m == "bind":
        # Web.ini「獲取進程PID(進程名)[進程PID]」「綁定$1進程」
        name = _str(v[0]).strip() if v else ""
        if not name:
            raise PluginError("Web.Bind（獲取進程PID）需要進程名"
                              "（Web.ini）")
        b = _backend(engine)
        pid = b.find_process_pid(name) if hasattr(b, "find_process_pid") else 0
        _trace(engine, "Web.Bind（獲取進程PID）：PID=%s；Html* 操作改連本機 "
               "Chrome 除錯埠 %d（%s）"
               % (pid, _web_cdp_port(), _WEB_CDP_HINT % _web_cdp_port()))
        return pid
    if m == "go":  # Go(URL)：CDP 分頁導覽優先，無 CDP 退系統瀏覽器
        url = _str(v[0]) if v else ""
        if not url:
            raise PluginError("Web.Go（打開地址）需要 URL 地址（Web.ini）")
        try:
            session = _web_session(engine)
        except PluginError:
            _trace(engine, "Web.Go：未連上 Chrome 除錯埠，以系統瀏覽器開啟 "
                   "%s（後續 Html* 需先以除錯埠啟動 Chrome，見 Bind 提示）"
                   % url)
            return 1 if webbrowser.open(url) else 0
        session.call("Page.navigate", {"url": url})
        return 1
    if m == "save":
        # Web.ini「將指定網址網頁保存為文件(網址,文件名)
        # [0表示下載失敗，1表示下載成功]」；英文名 Save 見 Web.dll 字串（推定對映）
        import urllib.request
        url = _str(v[0]) if v else ""
        path = _resolve(engine, v[1]) if len(v) > 1 else ""
        try:
            with urllib.request.urlopen(url, timeout=15) as resp:
                data = resp.read()
            parent = os.path.dirname(os.path.abspath(path))
            os.makedirs(parent, exist_ok=True)
            with open(path, "wb") as f:
                f.write(data)
            return 1
        except Exception:
            return 0
    if m == "tips":
        _tip(engine, _str(v[0]) if v else "")
        return 1
    if m in ("moveto", "leftclick", "leftdoubleclick", "leftdown", "leftup",
             "keypress", "keydown", "keyup", "sendstring"):
        # 降級：對目前前景窗口做一般滑鼠/鍵盤模擬（Web.ini 滑鼠/鍵盤類）
        b = _backend(engine)
        if m == "moveto":
            b.mouse_move(_int(v[0]), _int(v[1]))
        elif m in ("leftclick", "leftdoubleclick", "leftdown", "leftup"):
            b.mouse_move(_int(v[0]), _int(v[1]))
            if m == "leftclick":
                b.mouse_click("left", 1)
            elif m == "leftdoubleclick":
                b.mouse_click("left", 1, double=True)
            elif m == "leftdown":
                b.mouse_down("left")
            else:
                b.mouse_up("left")
        elif m == "keypress":
            b.key_press(_int(v[0]))
        elif m == "keydown":
            b.key_down(_int(v[0]))
        elif m == "keyup":
            b.key_up(_int(v[0]))
        else:  # sendstring
            b.say_string(_str(v[0]) if v else "")
        return 1
    # ---- 以下 22 方法走 CDP（值域先驗證，再連瀏覽器）----
    if m == "refresh":
        # Web.ini「刷新當前頁面(正常刷新/強制刷新)[0正常，1強制]」
        mode = _int(v[0]) if v and v[0] is not None else 0
        if mode not in (0, 1):
            raise PluginError("Web.Refresh（刷新當前頁面）模式應為 "
                              "0 正常刷新、1 強制刷新，收到 %s（Web.ini）"
                              % mode)
        _web_session(engine).call("Page.reload",
                                  {"ignoreCache": bool(mode)})
        return 1
    if m == "setsize":
        # Web.ini「設置瀏覽窗口的大小(寬度,高度)」：CDP 裝置尺寸覆寫
        if _int(v[0]) <= 0 or _int(v[1]) <= 0:
            raise PluginError("Web.SetSize（設置瀏覽窗口的大小）寬度、"
                              "高度應為正數，收到 (%s,%s)（Web.ini）"
                              % (_str(v[0]), _str(v[1])))
        _web_session(engine).call("Emulation.setDeviceMetricsOverride", {
            "width": _int(v[0]), "height": _int(v[1]),
            "deviceScaleFactor": 1, "mobile": False})
        return 1
    if m == "tabgoto":
        if _int(v[0]) < 0:  # Web.ini「跳轉到某個標籤(標籤序號)」
            raise PluginError("Web.TabGoto（跳轉到某個標籤）標籤序號"
                              "不可為負數：%s（Web.ini）" % _str(v[0]))
        return _web_session(engine).goto_tab(_int(v[0]))
    if m == "tabnew":
        return _web_session(engine).new_tab(
            _str(v[0]) if v and _str(v[0]) else "about:blank")
    if m == "tabclose":
        return _web_session(engine).close_current()
    if m == "back":
        _web_eval(engine, "history.back(); return 1;")
        return 1
    if m == "forward":
        _web_eval(engine, "history.forward(); return 1;")
        return 1
    if m == "scrollto":
        _web_eval(engine, "window.scrollTo(%d,%d); return 1;"
                  % (_int(v[0]), _int(v[1])))
        return 1
    if m == "geturl":
        return _str(_web_eval(engine, "return location.href;"))
    if m == "gettitle":
        return _str(_web_eval(engine, "return document.title;"))
    if m == "gethwnd":
        # 降級：CDP 無 WQM IE 窗口句柄；先確認 CDP 連通，再回前景句柄
        _web_session(engine)
        b = _backend(engine)
        hwnd = b.window_foreground() if hasattr(b, "window_foreground") else 0
        _trace(engine, "Web.GetHwnd（獲取WQM中IE窗口句柄）：CDP 無 IE 句柄，"
               "降級回傳前景窗口句柄 %s（推定）" % hwnd)
        return int(hwnd or 0)
    if m == "getdialogcontent":
        # 降級：回頁面 <dialog>/role=dialog 元素文字，無則空字串
        return _str(_web_eval(engine,
            "var d=document.querySelector('dialog[open],dialog,"
            "[role=\"dialog\"]');"
            "return d ? (d.innerText||d.textContent||'').trim() : '';"))
    if m == "clearcookie":
        session = _web_session(engine)
        try:
            session.call("Network.clearBrowserCookies")
        except PluginError:
            session.call("Storage.clearCookies")
        return 1
    if m == "cleartemp":
        _web_session(engine).call("Network.clearBrowserCache")
        return 1
    if m == "clearhistory":
        # CDP 無清除瀏覽歷史 API（做不到，明說不假裝）
        _web_session(engine)
        raise PluginError("Web.ClearHistory（清除IE歷史記錄）：Chrome "
                          "DevTools Protocol 無清除瀏覽歷史的 API，"
                          "本復刻版無法代清；請在 Chrome 以 Ctrl+H "
                          "手動清除（不會假裝成功）")
    if m == "htmlclick":
        crit, index = _web_feature_args(v[0])
        return int(_web_eval(engine,
            "var el=__qmFind(%s,%d); if(!el) return 0;"
            "el.scrollIntoView(); el.click(); return 1;" % (crit, index)) or 0)
    if m == "htmlinput":
        # HtmlInput(值,特徵串)（Web.ini 說明 $2 特徵、$1 值；範例同）
        crit, index = _web_feature_args(v[1])
        return int(_web_eval(engine,
            "var el=__qmFind(%s,%d); if(!el) return 0; el.focus();"
            "if(el.isContentEditable){el.textContent=%s;"
            "__qmFire(el,'input');__qmFire(el,'change');}"
            "else __qmSetValue(el,%s); return 1;"
            % (crit, index, json.dumps(_str(v[0])),
               json.dumps(_str(v[0])))) or 0)
    if m == "htmlcheck":
        # HtmlCheck(值,特徵串)：值 1/True/true/勾選=勾選，0/False=取消
        crit, index = _web_feature_args(v[1])
        want = _str(v[0]).strip().lower() in ("1", "true", "-1", "勾選", "yes")
        return int(_web_eval(engine,
            "var el=__qmFind(%s,%d); if(!el) return 0;"
            "if(el.checked!==%s) el.click();"
            "if(el.checked!==%s){el.checked=%s;__qmFire(el,'change');}"
            "return 1;" % (crit, index, "true" if want else "false",
                           "true" if want else "false",
                           "true" if want else "false")) or 0)
    if m == "htmlselect":
        # HtmlSelect(值,特徵串)：依 option value 或顯示文字選取
        crit, index = _web_feature_args(v[1])
        return int(_web_eval(engine,
            "var el=__qmFind(%s,%d); if(!el||!el.options) return 0;"
            "var want=%s;"
            "for(var i=0;i<el.options.length;i++){"
            "if(el.options[i].value===want||"
            "(el.options[i].text||'').trim()===want){"
            "el.selectedIndex=i;__qmSetValue(el,el.options[i].value);"
            "return 1;}} return 0;"
            % (crit, index, json.dumps(_str(v[0])))) or 0)
    if m == "htmlget":
        # HtmlGet(類型,特徵串)：offset 回 "x|y"（範例證據，頁面座標）；
        # text/txt/value/html/outerhtml/innerhtml 與屬性名為推定對映
        kind = _str(v[0]).strip().lower() or "text"
        crit, index = _web_feature_args(v[1])
        result = _web_eval(engine,
            "var el=__qmFind(%s,%d); if(!el) return null;"
            "var kind=%s;"
            "if(kind==='offset'){var r=el.getBoundingClientRect();"
            "return Math.round(r.left+window.scrollX)+'|'+"
            "Math.round(r.top+window.scrollY);}"
            "if(kind==='text'||kind==='txt')"
            "return (el.innerText||el.textContent||'').trim();"
            "if(kind==='value') return el.value!==undefined?String(el.value):'';"
            "if(kind==='html'||kind==='outerhtml') return el.outerHTML||'';"
            "if(kind==='innerhtml') return el.innerHTML||'';"
            "if(kind==='tag') return el.tagName;"
            "var a=el.getAttribute(kind); return a===null?'':a;"
            % (crit, index, json.dumps(kind)))
        if result is None:
            return "-1|-1" if kind == "offset" else ""
        return _str(result)
    if m == "htmlexists":
        # Web.ini「查找指定Html代碼個數(特徵字符串)[個數]」：回符合個數
        crit, _index = _web_feature_args(v[0])
        return int(_web_eval(engine,
            "return __qmFindAll(%s).length;" % crit) or 0)
    if m == "runjs":
        # RunJS(類型,查詢語句)[特徵字符串]（DLL 參數 nType/lpszJquery）：
        # 類型 0/空=執行 JS 回傳值（物件 JSON 化）；1/jquery/selector=
        # CSS 選擇器查詢，回傳第一個符合元素的特徵串（語意推定）
        kind = _str(v[0]).strip().lower()
        query = _str(v[1]) if len(v) > 1 else ""
        if kind in ("1", "jquery", "selector", "css"):
            result = _web_eval(engine,
                "var el=document.querySelector(%s); if(!el) return '';"
                "var parts=['tag:'+el.tagName];"
                "if(el.id) parts.push('id:'+el.id);"
                "var nm=el.getAttribute('name'); if(nm) parts.push('name:'+nm);"
                "var tp=el.getAttribute('type'); if(tp) parts.push('type:'+tp);"
                "return parts.join('&');" % json.dumps(query))
            return _str(result)
        result = _web_eval(engine,
            "var r=eval(%s);"
            "return (r===undefined||r===null)?'':"
            "(typeof r==='object'?JSON.stringify(r):String(r));"
            % json.dumps(query))
        return _str(result)
    raise _unknown_method("Web", method)


def _colorex_plugin(engine, method, refs):
    """ColorEx 增強版（證據 ColorEx.ini）：截圖/釋放截圖、區域找色、
    多點找色、找形狀、查找圖片。FindColor 參數順序與 Color 不同：
    ColorEx.FindColor(x1,y1,x2,y2,顏色,相似度,查找方式)，
    其餘方法與 Color 共用實作。"""
    m = method.lower()
    v = _vals(refs)
    if m == "printscreen":
        # ColorEx.ini「屏幕範圍截圖(左上X,左上Y,右下X,右下Y)[圖片下標]」：
        # 存快照供後續 FindColor/FindMultiColor/FindShape/FindPic 使用，
        # 回傳遞增圖片下標（起始 1，推定）；Free 後改回即時擷取。
        backend = _backend(engine)
        x1, y1, x2, y2 = _region(v)
        w, h, data = backend.capture_region(x1, y1, x2, y2)
        index = int(getattr(engine, "_colorex_index", 0)) + 1
        engine._colorex_index = index
        engine._colorex_snapshot = (x1, y1, w, h, data, index)
        return 1 if data else 0  # 證實：回 1 有圖/0 無圖，非下標
    if m in ("free", "releasecapture", "freecapture", "release"):
        # ColorEx.ini「釋放屏幕截圖信息」無參數；範例/測試有 Free(下標)
        # 寫法，參數接受但不核對（推定），釋放目前快照。
        engine._colorex_snapshot = None
        return 1
    if m == "findcolor":
        backend = _backend(engine)
        x1, y1, x2, y2 = _region(v)
        sim = _sim(v[5], lo=0.3) if len(v) > 5 else 0.9
        itype = _int(v[6]) if len(v) > 6 else 1
        if itype not in (0, 1):
            return "-1|-1"
        direction = 1 if itype == 0 else 0
        engine._colorex_use_snapshot = True
        try:
            w, h, data = _capture_region(engine, backend, x1, y1, x2, y2)
        finally:
            engine._colorex_use_snapshot = False
        fx, fy = _find_color_in(data, w, h, 0, 0, w - 1, h - 1, v[4],
                                sim, direction, mode="color")
        if fx < 0:
            return "-1|-1"
        return "%d|%d" % (fx + x1, fy + y1)
    # 其餘方法與 Color 共用實作，但擷取來源改用 ColorEx 快照（若有）
    engine._colorex_use_snapshot = True
    try:
        return _color_plugin(engine, method, refs)
    finally:
        engine._colorex_use_snapshot = False


# ---------- 插件命令 UI 顯示資料（編輯器插件命令面板） ----------
# 逐項依原版 plugin/*.ini 繁體（右值）核對：分類名、方法中文名、參數、
# 回傳標註 [..] 與說明模板（$1..$n 為參數代入位置）；英文方法名依
# plugin/*.dll 方法字串與 QMScript/插件命令/*.Q 範例對映。
# command.xml「插件命令」節點本身無子節點（原版動態由插件 ini 載入），
# 故面板資料以 ini 為準。每項格式：(英文方法名, 中文簽名, 說明模板)。
# 中文簽名寫法同 ini：名稱(參數1,參數2)[回傳]；無參數只寫名稱。
# ---------- 資料庫插件（清單37C，新版 2014 新增） ----------
# 證據：newver extracted/plugin/{Access,Oracle,SQLServer}.ini
# （靜態讀取，未執行原版 dll/ocx）：每支七法 連接數據庫/查詢/
# 修改/增加/刪除/執行SQL語句/獲取最近發生的錯誤信息，另斷開
# 數據庫連接；Access 連接參數（資料庫檔路徑,密碼），Oracle/
# SQLServer（伺服器地址名,使用者名稱,密碼,資料庫名）；查詢
# （表名,欄位名,查詢條件）回查詢結果，其餘回 True/False。
# ini 無英文法名，英文名 Connect/Query/Modify/Add/Delete/
# ExecSQL/GetError/Disconnect 為推定，中文法名亦可呼叫。
# 驅動：Access/SQLServer 用 pyodbc、Oracle 用 oracledb/cx_Oracle
# （皆非標準庫）；缺驅動/連不上回 False 並以 GetError 明確降級
# 錯誤，不假裝成功。SQLite 為本復刻版追加的本機替代（明標，
# Plugin.SQLite.* 同介面、標準庫 sqlite3 實際 CRUD）；Access
# 連到 .db/.sqlite/.sqlite3 檔亦走 SQLite 替代並在錯誤/提示明標。
_DB_METHODS = {
    "connect": "Connect", "連接數據庫": "Connect", "連接資料庫": "Connect",
    "query": "Query", "查詢": "Query",
    "modify": "Modify", "修改": "Modify",
    "add": "Add", "增加": "Add", "insert": "Add",
    "delete": "Delete", "刪除": "Delete",
    "execsql": "ExecSQL", "執行sql語句": "ExecSQL",
    "執行sql": "ExecSQL", "executesql": "ExecSQL",
    "geterror": "GetError", "獲取最近發生的錯誤信息": "GetError",
    "獲取錯誤信息": "GetError", "獲取錯誤資訊": "GetError",
    "disconnect": "Disconnect", "斷開數據庫連接": "Disconnect",
    "斷開資料庫連接": "Disconnect", "close": "Disconnect",
}
_DB_LABELS = {"access": "ACCESS資料庫插件", "oracle": "ORACLE資料庫插件",
              "sqlserver": "SQL資料庫插件",
              "sqlite": "SQLite資料庫插件（本機替代，復刻追加）"}


def _db_state(engine, plugin):
    store = getattr(engine, "_qm_db_plugins", None)
    if store is None:
        store = {}
        try:
            engine._qm_db_plugins = store
        except Exception:
            pass
    return store.setdefault(plugin, {"conn": None, "error": "",
                                     "backend": ""})


def _db_fail(state, message):
    state["error"] = message
    return False


def _db_ident(name, plugin):
    """表名/欄位名驗證：單一識別字（或 *），防把整句 SQL 塞進
    表名欄位；條件/指令欄位照原版設計為 SQL 片段，不在此擋。"""
    text = _str(name).strip()
    if text == "*":
        return text
    if not re.fullmatch(r"[^\s;'\"]+", text) or \
            re.search(r"--|/\*|\b(select|union|drop|insert|update|"
                      r"delete)\b", text, re.I):
        raise PluginError("%s：表名/欄位名不合法「%s」"
                          % (_DB_LABELS.get(plugin, plugin), text))
    return '"%s"' % text.replace('"', '""')


def _db_fields(fields, plugin):
    text = _str(fields).strip() or "*"
    return ",".join(_db_ident(part, plugin)
                    for part in text.split(",") if part.strip())


def _db_connect(engine, plugin, state, vals):
    # 先斷舊連接，避免洩漏
    if state["conn"] is not None:
        try:
            state["conn"].close()
        except Exception:
            pass
        state["conn"] = None
    if plugin in ("access", "sqlite"):
        path = _resolve(engine, _str(vals[0]).strip())
        password = _str(vals[1]) if len(vals) > 1 else ""
        if not path:
            return _db_fail(state, "%s：未指定資料庫檔路徑"
                            % _DB_LABELS[plugin])
        if plugin == "sqlite" or path.lower().endswith(
                (".db", ".sqlite", ".sqlite3")):
            import sqlite3
            try:
                state["conn"] = sqlite3.connect(path)
            except Exception as exc:
                return _db_fail(state, "SQLite 本機替代連接失敗：%s"
                                % exc)
            state["backend"] = "sqlite"
            state["error"] = ("（明標）以 SQLite 本機替代連接 %s，"
                              "非 Access 原生格式" % path) \
                if plugin == "access" else ""
            return True
        try:
            import pyodbc
        except ImportError:
            return _db_fail(
                state, "ACCESS資料庫插件降級：缺 pyodbc 驅動，無法"
                "連接 Access 檔 %s；可改用 Plugin.SQLite 連接 "
                ".db/.sqlite 本機資料庫（復刻追加替代）" % path)
        conn_str = ("DRIVER={Microsoft Access Driver (*.mdb, "
                    "*.accdb)};DBQ=%s;" % path)
        if password:
            conn_str += "PWD=%s;" % password
        try:
            state["conn"] = pyodbc.connect(conn_str)
        except Exception as exc:
            return _db_fail(state, "ACCESS 連接失敗：%s" % exc)
        state["backend"] = "pyodbc"
        state["error"] = ""
        return True
    server, user = _str(vals[0]).strip(), _str(vals[1])
    password, database = _str(vals[2]), _str(vals[3]).strip()
    if plugin == "oracle":
        driver = None
        for module in ("oracledb", "cx_Oracle"):
            try:
                driver = __import__(module)
                break
            except ImportError:
                continue
        if driver is None:
            return _db_fail(
                state, "ORACLE資料庫插件降級：缺 oracledb/cx_Oracle "
                "驅動，無法連接 %s/%s；本機替代可用 Plugin.SQLite"
                % (server, database))
        try:
            dsn = "%s/%s" % (server, database) if database else server
            state["conn"] = driver.connect(user=user,
                                            password=password, dsn=dsn)
        except Exception as exc:
            return _db_fail(state, "ORACLE 連接失敗：%s" % exc)
    else:  # sqlserver
        try:
            import pyodbc
        except ImportError:
            return _db_fail(
                state, "SQL資料庫插件降級：缺 pyodbc 驅動，無法連接 "
                "SQL Server %s/%s；本機替代可用 Plugin.SQLite"
                % (server, database))
        try:
            state["conn"] = pyodbc.connect(
                "DRIVER={ODBC Driver 17 for SQL Server};SERVER=%s;"
                "DATABASE=%s;UID=%s;PWD=%s"
                % (server, database, user, password))
        except Exception as exc:
            return _db_fail(state, "SQL Server 連接失敗：%s" % exc)
    state["backend"] = plugin
    state["error"] = ""
    return True


def _db_plugin(engine, method, refs):
    plugin = getattr(engine, "_qm_plugin_name", "") or "access"
    if plugin not in _DB_LABELS:
        plugin = "access"
    canonical = _DB_METHODS.get(str(method).strip().lower()) or \
        _DB_METHODS.get(str(method).strip())
    if canonical is None:
        raise _unknown_method(plugin.capitalize()
                              if plugin != "sqlserver" else "SQLServer",
                              method)
    state = _db_state(engine, plugin)
    vals = _vals(refs)
    if canonical == "GetError":
        return state["error"]
    if canonical == "Connect":
        return _db_connect(engine, plugin, state, vals)
    if canonical == "Disconnect":
        if state["conn"] is None:
            return _db_fail(state, "%s：尚未連接，無法斷開"
                            % _DB_LABELS[plugin])
        try:
            state["conn"].close()
        except Exception as exc:
            return _db_fail(state, "%s 斷開失敗：%s"
                            % (_DB_LABELS[plugin], exc))
        state["conn"] = None
        state["backend"] = ""
        state["error"] = ""
        return True
    if state["conn"] is None:
        message = ("%s：尚未連接資料庫，請先 Connect；最近錯誤：%s"
                   % (_DB_LABELS[plugin], state["error"] or "無"))
        if canonical == "Query":
            state["error"] = message
            return ""
        return _db_fail(state, message)
    try:
        cursor = state["conn"].cursor()
        if canonical == "Query":
            sql = "SELECT %s FROM %s" % (_db_fields(vals[1], plugin),
                                         _db_ident(vals[0], plugin))
            condition = _str(vals[2]).strip()
            if condition:
                sql += " WHERE " + condition
            cursor.execute(sql)
            rows = cursor.fetchall()
            state["error"] = ""
            # 查詢結果格式 ini 未載，推定：欄位以 | 分隔、列以換行
            return "\n".join(
                "|".join("" if cell is None else str(cell)
                         for cell in row) for row in rows)
        if canonical == "Modify":
            sql = "UPDATE %s SET %s" % (_db_ident(vals[0], plugin),
                                        _str(vals[1]).strip())
            condition = _str(vals[2]).strip()
            if condition:
                sql += " WHERE " + condition
        elif canonical == "Add":
            sql = "INSERT INTO %s (%s) VALUES (%s)" % (
                _db_ident(vals[0], plugin),
                _db_fields(vals[1], plugin), _str(vals[2]).strip())
        elif canonical == "Delete":
            sql = "DELETE FROM %s" % _db_ident(vals[0], plugin)
            condition = _str(vals[1]).strip()
            if condition:
                sql += " WHERE " + condition
        else:  # ExecSQL
            sql = _str(vals[0]).strip()
            if not sql:
                return _db_fail(state, "%s：SQL 語句為空"
                                % _DB_LABELS[plugin])
        cursor.execute(sql)
        state["conn"].commit()
        state["error"] = ""
        return True
    except PluginError:
        raise
    except Exception as exc:
        try:
            state["conn"].rollback()
        except Exception:
            pass
        message = "%s 執行失敗：%s" % (_DB_LABELS[plugin], exc)
        if canonical == "Query":
            state["error"] = message
            return ""
        return _db_fail(state, message)



PLUGIN_UI = (
    ("Color", "顏色插件", "Color.ini", (
        ("ColorToRGB", "把顏色RGB值轉化為紅綠藍份量(16進制顏色)[R<10進制>,G<10進制>,B<10進制>]",
         "分解顏色$1的RGB值，保存到變量（$2，$3，$4）中"),
        ("GetRGB", "把紅綠藍份量轉化為顏色RGB值(R<10進制>,G<10進制>,B<10進制>)[返回16進制顏色]",
         "合併RGB為（$1，$2，$3）的顏色"),
        ("ColorToHSL", "把顏色RGB值轉化為色調、飽和度、亮度(16進制顏色)[H<10進制>,S<10進制>,L<10進制>]",
         "分解顏色$1的HSL值，保存到變量（$2，$3，$4）中"),
        ("CountColor", "區域搜索顏色數量(左，上，右，下，16進制顏色值，相似度)[顏色數量]",
         "統計顏色為$5的點的數量，指定區域（左：$1，上：$2，右：$3，下：$4），相似度$6"),
        ("FindMutiColor", "區域多點找色(屏幕左上角X坐標,屏幕左上角Y坐標,屏幕右下角X坐標,屏幕右下角Y坐標,起點16進制顏色值,符合偏移點顏色組(相對第1點位置偏移X坐標|相對第1點位置偏移Y坐標|16進制顏色),相似度)[左上角第1點顏色位置坐標]",
         "查找顏色為$5的點的坐標，從指定區域（左：$1，上：$2，右：$3，下：$4）左上往右下，多點特徵串$6，相似度$7"),
        ("FindShape", "區域多點找形狀(屏幕左上角X坐標,屏幕左上角Y坐標,屏幕右下角X坐標,屏幕右下角Y坐標,符合偏移形狀組(相對第1點位置偏移X坐標|相對第1點位置偏移Y坐標|條件),相似度)[左上角第1點位置坐標]",
         "查找形狀的坐標，指定區域（左：$1，上：$2，右：$3，下：$4），形狀特徵串$5，相似度$6"),
        ("FindMutiColorEx", "區域多點找色(屏幕左上角X坐標,屏幕左上角Y坐標,屏幕右下角X坐標,屏幕右下角Y坐標,起點16進制顏色值,符合偏移點顏色組(相對第1點位置偏移X坐標|相對第1點位置偏移Y坐標|16進制顏色),相似度,查找方向)[左上角第1點顏色位置坐標]",
         "查找顏色為$5的點的坐標，從指定區域（左：$1，上：$2，右：$3，下：$4）右下往左上，多點特徵串$6，相似度$7，查找方向$8"),
        ("GetPixelColor", "得到指定點顏色(屏幕X坐標,屏幕Y坐標,模式)",
         "得到指定點（$1，$2）的顏色，模式$3"),
    )),
    ("ColorEx", "顏色插件增強版", "ColorEx.ini", (
        ("PrintScreen", "屏幕範圍截圖(屏幕左上角X坐標,屏幕左上角Y坐標,屏幕右下角X坐標,屏幕右下角Y坐標)[圖片下標]",
         "屏幕截圖，指定截圖區域（左：$1，上：$2，右：$3，下：$4）"),
        ("Free", "釋放屏幕截圖信息", "釋放屏幕截圖信息"),
        ("FindColor", "區域找色(左上角X坐標,左上角Y坐標,右下角X坐標,右下角Y坐標,16進制顏色值,相似度,查找方式)[X坐標|Y坐標]",
         "查找顏色$5的坐標，指定區域（左：$1 上：$2 右：$3 下：$4），相似度$6，查找方式$7"),
        ("FindMultiColor", "區域多點找色(屏幕左上角X坐標,屏幕左上角Y坐標,屏幕右下角X坐標,屏幕右下角Y坐標,起點16進制顏色值,符合偏移點顏色組(相對第1點位置偏移X坐標|相對第1點位置偏移Y坐標|16進制顏色),相似度,查找方式)[左上角第1點顏色位置坐標]",
         "查找顏色為$5的點的坐標，從指定區域（左：$1，上：$2，右：$3，下：$4）左上往右下，多點特徵串$6，相似度$7，查找方式$8"),
        ("FindShape", "區域多點找形狀(屏幕左上角X坐標,屏幕左上角Y坐標,屏幕右下角X坐標,屏幕右下角Y坐標,符合偏移形狀組(相對第1點位置偏移X坐標|相對第1點位置偏移Y坐標|條件),相似度,查找方式)[左上角第1點位置坐標]",
         "查找形狀的坐標，指定區域（左：$1，上：$2，右：$3，下：$4），形狀特徵串$5，相似度$6，查找方式$7"),
        ("FindPic", "區域查找圖片(屏幕左上角X坐標,屏幕左上角Y坐標,屏幕右下角X坐標,屏幕右下角Y坐標,圖片路徑,相似度,查找方式)[左上角第1點位置坐標]",
         "查找圖片$5，指定區域（左：$1，上：$2，右：$3，下：$4），相似度$6，查找方式$7"),
    )),
    ("File", "文件插件", "File.ini", (
        ("WriteINI", "向配置文件裡寫一個鍵值(小節名,鍵名,寫入內容,INI文件路徑)",
         "將$3寫入配置文件$4，指定小節名$1，鍵名$2"),
        ("ReadINI", "從配置文件裡讀一個鍵值(小節名,鍵名,INI文件路徑)[讀出內容]",
         "從配置文件$3讀取內容，指定小節名$1，鍵名$2"),
        ("CopyFile", "拷貝文件(目標文件,存放路徑)", "複製文件$1到$2"),
        ("IsFileExit", "判斷一個文件是否存在(目標文件)[真假]", "判斷文件$1是否存在"),
        ("DeleteFile", "刪除文件(目標文件)", "刪除文件$1"),
        ("MoveFile", "移動文件(目標文件,存放路徑)", "移動文件$1到$2"),
        ("CreateFolder", "建立文件夾(創建文件夾路徑)", "新建文件夾$1"),
        ("DeleteFolder", "刪除文件夾(目標文件)", "刪除文件夾$1"),
        ("ReNameFile", "重命名文件(源文件,目標文件)", "重命名文件或文件夾$1為$2"),
        ("SetAttrib", "設置文件屬性(目標文件,讀/寫/顯示/隱藏)", "設置文件$1的屬性為$2"),
        ("SetDate", "設置文件日期和時間(目標文件,日期和時間)", "修改文件$1的時間為$2"),
        ("GetFileLength", "得到文本內容長度(文本內容)[內容長度]", "得到文件$1的大小"),
        ("SelectFile", "彈出選擇文件的對話框,並得到用戶選擇的文件", "彈出文件選擇對話框"),
        ("SelectDirectory", "彈出選擇文件夾的對話框,並得到用戶選擇的文件夾", "彈出文件夾選擇對話框"),
        ("SeekFile", "設置文件的當前讀寫位置(文件句柄,讀寫位置)", "定位到文件$1的第$2個字節處"),
        ("ReadLine", "從文件當前的讀寫位置讀一行內容(文件句柄)", "從文件$1中讀取一行內容"),
        ("WriteLine", "寫文本內容(文件句柄,寫入內容)", "向文件$1寫入一行文本$2"),
        ("ReadFileEx", "讀文本內容(目標文件路徑)[文本內容]", "讀取文件$1里的所有內容"),
        ("WriteFileEx", "寫文本內容(目標文件路徑,寫入內容)", "向文件$1追加一行文本$2"),
        ("ReadFile", "從文件當前的讀寫位置讀取一定長度的內容(文件句柄,讀取長度)",
         "從文件$1中讀取$2個字節的內容"),
        ("WriteFile", "往文件當前讀寫位置寫入一個字符串(文件句柄,寫入內容)", "向文件$1寫入文本$2"),
        ("ExistFile", "判斷文件是否存在", "判斷文件$1是否存在"),
        ("OpenFile", "打開一個文件，以備讀寫使用(文件全路徑)", "打開文件$1"),
        ("CloseFile", "關閉一個已經打開的文件(文件句柄)", "關閉（$1）文件句柄"),
    )),
    ("Sys", "系統插件", "Sys.ini", (
        ("GetScRX", "得到屏幕分辨率寬度[寬度]", "獲得屏幕分辨率寬度"),
        ("GetScRY", "得到屏幕分辨率高度[高度]", "獲得屏幕分辨率高度"),
        ("GetScDep", "獲得屏幕色深度(顏色質量)", "獲得屏幕顏色質量"),
        ("SetSc", "設置屏幕(分辨率/色深)", "設置屏幕分辨率為$1*$2像素，顏色質量為$3位"),
        ("GetTime", "精準地計算時間差[時間]", "獲得系統定時器的時間，以毫秒為單位"),
        ("GetDateTime", "得到當前系統日期和時間[日期時間]", "獲得系統定時器的時間，以日期為單位"),
        ("GetHDDSN", "得到硬盤序列號", "獲得硬盤序列號"),
        ("ExitOS", "系統關機(0註銷、1關機、2重啟)", "關閉計算機，模式$1"),
        ("SetCLB", "設置剪切板內容", "將文字$1放入剪切板上"),
        ("GetCLB", "得到剪切板內容", "從剪切板上得到文字內容"),
        ("GetDir", "得到路徑[系統System32/Windows/臨時Temp/當前路徑]", "獲得路徑，模式$1"),
        ("GetOSType", "得到操作系統類型", "獲得操作系統類型"),
    )),
    ("Window", "窗口插件", "Window.ini", (
        ("Find", "查找窗口句柄(類名,標題)[窗口句柄]", "查找標題是$2的窗口，指定窗口類名$1"),
        ("FindEx", "查找窗口句柄(父窗口,子窗口,子窗口類名,子窗口標題)[窗口句柄]",
         "在窗口$1內查找標題是$4的子窗口，指定子窗口類名$3，子窗口句柄$2"),
        ("Search", "遍歷符合窗口標題保存到數組裡(模糊搜索窗口標題)[返回字符串]", "查找標題是$1的窗口"),
        ("Foreground", "得到當前窗口句柄[窗口句柄]", "得到當前最前面的窗口"),
        ("MousePoint", "得到鼠標指向的窗口句柄[窗口句柄]", "得到鼠標指向的窗口"),
        ("Active", "激活窗口(窗口句柄)", "激活窗口$1"),
        ("Close", "退出窗口(窗口句柄)", "退出窗口$1"),
        ("Max", "最大化窗口(窗口句柄)", "最大化窗口$1"),
        ("Min", "最小化窗口(窗口句柄)", "最小化窗口$1"),
        ("Restore", "還原窗口(窗口句柄)", "還原窗口$1"),
        ("Hide", "隱藏窗口(窗口句柄)", "隱藏窗口$1"),
        ("Show", "顯示窗口(窗口句柄)", "顯示窗口$1"),
        ("Move", "移動窗口(窗口句柄,X坐標,Y坐標)", "移動窗口$1到坐標（$2，$3）"),
        ("Top", "把窗口總放在最前面(窗口句柄,置頂/取消)", "將窗口$1置頂，設置屬性為$2"),
        ("Size", "改變窗口大小(窗口句柄,寬,高)", "設置窗口$1大小為（$2，$3）"),
        ("GetText", "得到窗口標題(窗口句柄)[標題]", "得到窗口$1的標題"),
        ("GetClass", "得到窗口類名(窗口句柄) [類名]", "得到窗口$1的類名"),
        ("IsWindow", "判斷窗口是否存在(窗口句柄) [不存在0,存在1]", "判斷窗口$1是否存在"),
        ("GetExePath", "得到窗口程序路徑(窗口句柄) [程序路徑]", "得到窗口$1的路徑"),
        ("GetClientRect", "得到窗口客戶區大小(窗口句柄)[客戶區大小]", "得到窗口$1客戶區的大小"),
        ("GetWindowRect", "得到窗口邊框大小(窗口句柄)[邊框大小]",
         "得到窗口$1的邊框大小（包括標題欄高度）"),
        ("GetKeyFocusWnd", "得到當前可以發送按鍵消息的窗口[窗口句柄]",
         "得到當前可以發送按鍵消息的窗口"),
        ("SendString", "發送文本消息(窗口句柄,字符串)", "發送消息$2到窗口$1中"),
        ("SendKeyPress", "模擬按鍵(窗口句柄,按鍵碼)", "在窗口$1中，按鍵$2"),
        ("SendKeyDown", "模擬按下(窗口句柄,按鍵碼)", "在窗口$1中，按下鍵盤$2"),
        ("SendKeyUp", "模擬彈起(窗口句柄,按鍵碼)", "在窗口$1中，彈起鍵盤$2"),
        # Window.ini 順序：退出/關閉在前段、完全關閉在 SendKeyUp 之後；
        # DLL 僅 Close/CloseEx 兩方法，Close=退出、CloseEx=完全關閉
        # 為依 ini 順序對映（推定），中段「關閉窗口」與 CloseEx 同指
        ("CloseEx", "完全關閉窗口(窗口句柄)", "完全關閉窗口$1"),
        ("SetClientSize", "改變窗口客戶區大小(窗口句柄,寬,高)", "設置窗口$1客戶區大小為（$2，$3）"),
        ("SetText", "改變窗口標題(窗口句柄,字符串)", "設置窗口$1標題為$2"),
        ("SearchEx", "遍歷符合窗口標題保存到數組裡(窗口類名,窗口標題,查找方式)[返回字符串]",
         "查找類名是$1且標題是$2的窗口，查找方式$3"),
        ("GetTextEx", "得到窗口信息(窗口句柄,類型)[類型0:標題信息,類型1:文本信息]",
         "得到窗口$1的$2類型信息"),
    )),
    ("Bkgnd", "後台插件", "Bkgnd.ini", (
        ("KeyPress", "模擬按鍵(窗口句柄,按鍵碼)", "在窗口$1中，按鍵$2"),
        ("KeyDown", "模擬按下(窗口句柄,按鍵碼)", "在窗口$1中，按下鍵盤$2"),
        ("KeyUp", "模擬彈起(窗口句柄,按鍵碼)", "在窗口$1中，彈起鍵盤$2"),
        ("LeftClick", "鼠標左鍵單擊(窗口句柄,X坐標,Y坐標)",
         "在窗口$1中，單擊鼠標左鍵，鼠標坐標（$2，$3）"),
        ("RightClick", "鼠標右鍵單擊(窗口句柄,X坐標,Y坐標)",
         "在窗口$1中，單擊鼠標右鍵，鼠標坐標（$2，$3）"),
        ("MiddleClick", "鼠標中鍵單擊(窗口句柄,X坐標,Y坐標)",
         "在窗口$1中，單擊鼠標中鍵，鼠標坐標（$2，$3）"),
        ("LeftDoubleClick", "鼠標左鍵雙擊(窗口句柄,X坐標,Y坐標)",
         "在窗口$1中，雙擊鼠標左鍵，鼠標坐標（$2，$3）"),
        ("LeftDown", "鼠標左鍵按下(窗口句柄,X坐標,Y坐標)",
         "在窗口$1中，按下鼠標左鍵，鼠標坐標（$2，$3）"),
        ("LeftUp", "鼠標左鍵彈起(窗口句柄,X坐標,Y坐標)",
         "在窗口$1中，彈起鼠標左鍵，鼠標坐標（$2，$3）"),
        ("RightDown", "鼠標右鍵按下(窗口句柄,X坐標,Y坐標)",
         "在窗口$1中，按下鼠標右鍵，鼠標坐標（$2，$3）"),
        ("RightUp", "鼠標右鍵彈起(窗口句柄,X坐標,Y坐標)",
         "在窗口$1中，彈起鼠標右鍵，鼠標坐標（$2，$3）"),
        ("MoveTo", "鼠標移動到(窗口句柄,X坐標,Y坐標)", "在窗口$1中，移動鼠標到（$2，$3）"),
        ("GetPixelColor", "得到指定點顏色(窗口句柄,X坐標,Y坐標)[16進制顏色值]",
         "得到窗口$1中坐標（$2，$3）的顏色"),
        ("FindColor", "區域找色(窗口句柄,左上角X坐標,左上角Y坐標,右下角X坐標,右下角Y坐標,16進制顏色值)[X坐標|Y坐標]",
         "在窗口$1中，查找顏色$6的坐標，指定區域（左：$2 上：$3 右：$4 下：$5）"),
        ("FindColorEx", "模糊找色(窗口句柄,左上角X坐標,左上角Y坐標,右下角X坐標,右下角Y坐標,16進制顏色值,查找類型,顏色相似度)[X坐標|Y坐標]",
         "在窗口$1中，查找顏色$6的坐標，指定區域（左：$2 上：$3 右：$4 下：$5），查找類型$7，相似度$8"),
        ("FindCenterColor", "中心找色(窗口句柄,左上角X坐標,左上角Y坐標,區域右下角X坐標,區域右下角Y坐標,16進制顏色值)[X坐標|Y坐標]",
         "在窗口$1中，查找顏色$6的坐標，指定區域（左：$2 上：$3 右：$4 下：$5），從中心開始查找"),
        ("SendString", "發送文本消息(窗口句柄,字符串)", "發送字符串$2到窗口$1中"),
    )),
    ("BkgndColor", "後台取色找色(兼容老版本，不推薦使用)", "BkgndColor.ini", (
        ("GetPixelColor", "後台取色(窗口句柄,橫坐標,縱坐標)[顏色]",
         "得到窗口$1中坐標（$2，$3）的顏色"),
        ("FindColor", "後台找色(窗口句柄,左邊界,上邊界,右邊界,下邊界,顏色)[橫坐標|縱坐標]",
         "在窗口$1中，查找顏色$6的坐標，指定區域（左：$2 上：$3 右：$4 下：$5）"),
        ("FindCenterColor", "從中間開始後台找色(窗口句柄,左邊界,上邊界,右邊界,下邊界,顏色)[橫坐標|縱坐標]",
         "在窗口$1中，查找顏色$6的坐標，指定區域（左：$2 上：$3 右：$4 下：$5），從中心開始查找"),
        ("FindColorEx", "後台模糊找色(窗口句柄,左邊界,上邊界,右邊界,下邊界,顏色,查找類型,相似度)[橫坐標|縱坐標]",
         "在窗口$1中，查找顏色$6的坐標，指定區域（左：$2 上：$3 右：$4 下：$5），查找類型$7，相似度$8"),
    )),
    ("Msg", "信息提示插件", "Msg.ini", (
        ("ShowScrTXT", "顯示屏幕提示文本內容(左上角X坐標,左上角Y坐標,右下角X坐標,右下角Y坐標,填寫內容,字體<16進制>顏色)",
         "在屏幕輸出內容$5，指定區域（左：$1，上：$2，右：$3，下：$4），文字顏色$6"),
        ("HideScrTXT", "隱藏屏幕提示文本內容", "清除屏幕輸出內容"),
        ("SendSMS", "發送短信息(用戶,密碼,接收方,短信內容)[返回1:成功,0:失敗]",
         "向手機$3發送短消息$4，使用飛信帳號$1，密碼$2"),
        ("Tips", "顯示提示信息(信息內容)", "顯示提示信息$1"),
    )),
    ("Media", "多媒體插件", "Media.ini", (
        ("Beep", "蜂鳴器(音頻頻率,時間)", "蜂鳴器發音，頻率$1，持續時間$2毫秒"),
        ("Play", "播放音頻(音樂<wav,mp3,mid>路徑)", "播放音頻文件$1"),
        ("Stop", "停止播放", "停止播放"),
        ("Vol", "設置系統音量(音量值)", "設置音量大小為$1"),
    )),
    ("Encrypt", "加解密插件", "Encrypt.ini", (
        ("Md5String", "MD5加密字符串(字符串)[MD5值]", "對字符串$1採用MD5算法進行加密"),
        ("Md5File", "MD5加密文件(文件路徑)[MD5值]", "對文件$1採用MD5算法進行加密"),
    )),
    ("Console", "控制台插件", "Console.ini", (
        ("Open", "打開控制台窗口", "打開控制台"),
        ("Close", "關閉控制台窗口", "關閉控制台"),
        ("ReadLine", "讀取一行字符串", "從控制台中讀取一行內容"),
        ("WriteLine", "寫入一行字符串", "向控制台寫入一行字符串（$1）"),
        ("WaitKey", "等待用戶按鍵", "在控制台中等待用戶按任意鍵"),
    )),
    ("Pic", "圖像插件", "Pic.ini", (
        ("PrintScreen", "屏幕範圍截圖(屏幕左上角X坐標,屏幕左上角Y坐標,屏幕右下角X坐標,屏幕右下角Y坐標,保存文件路徑[支持jpg和bmp])",
         "截圖保存為$5，指定截圖區域（左：$1，上：$2，右：$3，下：$4）"),
    )),
    ("Net", "網絡插件", "Net.ini", (
        ("DialUp", "撥號遠程網絡連接(網絡連接名字)[失敗返回(False),成功返回(True)]",
         "通過 $1 撥號連接到遠程網絡"),
        ("HangUp", "斷開遠程網絡連接", "斷開撥號連接"),
        ("IsOnline", "判斷網絡是否斷開[斷線返回(False),否則返回(True)]", "判斷網絡是否斷開"),
    )),
    ("Memory", "內存/進程插件", "Memory.ini", (
        ("SetProcessLive", "設置進程優先級(窗口句柄,進程等級1-6)", "設置窗口$1的進程優先級為$2"),
        ("GetProcessLive", "獲得進程優先級(窗口句柄)[優先級1-6]", "獲得窗口$1的進程優先級"),
        ("TerminateProc", "終止進程(窗口句柄)", "結束窗口$1的進程"),
        ("Read8Bit", "根據地址讀取8位數值(窗口句柄,內存地址)", "在窗口$1中，從地址$2讀取8位數值"),
        ("Read16Bit", "根據地址讀取16位數值(窗口句柄,內存地址)", "在窗口$1中，從地址$2讀取16位數值"),
        ("Read32Bit", "根據地址讀取32位數值(窗口句柄,內存地址)", "在窗口$1中，從地址$2讀取32位數值"),
        ("ReadSingle", "根據地址讀取32位浮點數值(窗口句柄,內存地址)",
         "在窗口$1中，從地址$2讀取單精度浮點數值"),
        ("ReadDouble", "根據地址讀取64位浮點數值(窗口句柄,內存地址)",
         "在窗口$1中，從地址$2讀取雙精度浮點數值"),
        ("ReadString", "根據地址讀取指定長度的字符串(窗口句柄,內存地址,長度)",
         "在窗口$1中，從地址$2讀取字符串數據，長度為$3"),
        ("Find8Bit", "搜索8位數據並返回該數據的地址(窗口句柄,匹配值,起始地址,終止地址,移動步長)",
         "在窗口$1中，從$3到$4查找8位數據$2，步長$5"),
        ("Find16Bit", "搜索16位數據並返回該數據的地址(窗口句柄,匹配值,起始地址,終止地址,移動步長)",
         "在窗口$1中，從$3到$4查找16位數據$2，步長$5"),
        ("Find32Bit", "搜索32位數據並返回該數據的地址(窗口句柄,匹配值,起始地址,終止地址,移動步長)",
         "在窗口$1中，從$3到$4查找32位數據$2，步長$5"),
        ("FindString", "搜索字符串數據並返回該數據的地址(窗口句柄,匹配值,起始地址,終止地址,移動步長)",
         "在窗口$1中，從$3到$4查找字符串數據$2，步長$5"),
        ("ReadBinary", "根據地址讀取指定長度的二進制數據(窗口句柄,內存地址,讀取長度)",
         "在窗口$1中，從地址$2讀取二進制數據，長度為$3"),
        ("FindBinary", "搜索二進制數據並返回該數據的地址,字符串比較(窗口句柄,搜索二進制數據,匹配二進制的長度,起始地址,中止地址,移動步長,改值要大於等於1)",
         "在窗口$1中，從$4到$5查找二進制數據$2，匹配長度為$3，步長為$6"),
    )),
    ("Office", "辦公文檔插件", "Office.ini", (
        ("OpenXls", "打開Excel文檔(文件路徑)", "打開Excel文檔 $1"),
        ("ReadXls", "讀取Excel文檔單元格(工作表頁,行,列)[讀出內容]",
         "從Excel文檔單元格中讀取內容，指定工作表頁 $1,行 $2,列 $3"),
        ("WriteXls", "寫入Excel文檔單元格(工作表頁,行,列,寫入內容)",
         "將 $4 寫入Excel文檔單元格中，指定工作表頁 $1,行 $2,列 $3"),
        ("CloseXls", "關閉Excel文檔()", "關閉Excel文檔"),
    )),
    ("Web", "網頁插件", "Web.ini", (
        ("Bind", "獲取進程PID(進程名)[進程PID]", "綁定$1進程"),
        ("SetSize", "設置瀏覽窗口的大小(寬度,高度)", "設置窗口大小為（$1，$2）"),
        ("Tips", "WQM氣泡(字符串)", "彈出氣泡提示，內容為$1"),
        ("Save", "將指定網址網頁保存為文件(網址,文件名)[0表示下載失敗，1表示下載成功]",
         "將網頁文件$1保存為$2"),
        ("Go", "打開地址(URL地址)", "打開網址$1"),
        ("Back", "後退操作", "查看之前的瀏覽記錄"),
        ("Forward", "前進操作", "查看之後的瀏覽記錄"),
        ("Refresh", "刷新當前頁面(正常刷新/強制刷新)[0表示正常刷新，1表示強制刷新]",
         "刷新當前頁面，模式$1"),
        ("TabNew", "創建一個新的標籤", "新建一個標籤頁"),
        ("TabGoto", "跳轉到某個標籤(標籤序號)", "跳轉到第$1個標籤頁"),
        ("TabClose", "關閉當前標籤頁", "關閉當前標籤頁"),
        ("ScrollTo", "將頁面滾動條滾動至指定位置(X坐標,Y坐標)", "設置滾動條位置為（$1，$2）"),
        ("ClearHistory", "清除IE歷史記錄", "清除IE歷史記錄"),
        ("ClearTemp", "清除IE臨時文件", "清除IE臨時文件"),
        ("ClearCookie", "清除IE的Cookie", "清除IE的Cookie"),
        ("GetURL", "獲得當前標籤的網址[Url地址]", "得到當前標籤頁地址"),
        ("HtmlClick", "調用瀏覽器中的Click功能(網頁元素特徵碼)", "點擊網頁元素，指定特徵串為$1"),
        ("HtmlInput", "調用瀏覽器中的Enter功能(值,網頁元素特徵串)",
         "向網頁文本框輸入內容，指定特徵串為$2，值為$1"),
        ("HtmlCheck", "調用瀏覽器中的Check功能(值,網頁元素特徵串)",
         "勾選網頁元素多選框，指定特徵串為$2，值為$1"),
        ("HtmlSelect", "調用瀏覽器中的Select功能(值,網頁元素特徵串)",
         "選擇網頁元素下拉框，指定特徵串為$2，值為$1"),
        ("HtmlGet", "獲取網頁元素文本信息(類型,網頁元素特徵串)[網頁元素文本信息]",
         "獲得屬性類型為$1的內容，指定特徵串$2"),
        ("HtmlExists", "查找指定Html代碼個數(特徵字符串)[指定Html代碼個數]",
         "獲得網頁元素個數，指定特徵串$1"),
        ("RunJS", "調用瀏覽器中的腳本查詢功能(類型,查詢語句)[特徵字符串]",
         "運行一段JavaScript腳本$2，指定返回值類型為$1"),
        ("MoveTo", "鼠標移動(X坐標,Y坐標)", "移動鼠標到（$1，$2）"),
        ("LeftDown", "左鍵按下(X坐標,Y坐標)", "按下鼠標左鍵，鼠標坐標（$1，$2）"),
        ("LeftUp", "左鍵彈起(X坐標,Y坐標)", "彈起鼠標左鍵，鼠標坐標（$1，$2）"),
        ("LeftClick", "左鍵點擊(X坐標,Y坐標)", "單擊鼠標左鍵，鼠標坐標（$1，$2）"),
        ("LeftDoubleClick", "左鍵雙擊(X坐標,Y坐標)", "雙擊鼠標左鍵，鼠標坐標（$1，$2）"),
        ("KeyDown", "鍵盤按下(按鍵虛擬碼)", "按下鍵盤$1"),
        ("KeyUp", "鍵盤彈起(按鍵虛擬碼)", "彈起鍵盤$1"),
        ("KeyPress", "鍵盤點擊(按鍵虛擬碼)", "按鍵$1"),
        ("GetHwnd", "獲取WQM中IE窗口句柄[窗口句柄]", "得到當前頁面句柄"),
        ("SendString", "發送文本消息(字符串)", "發送消息$1到有焦點的文本框中"),
        ("GetDialogContent", "獲取對話框靜態文本[文本字符串]", "獲取對話框靜態文本"),
        ("GetTitle", "獲取當前標籤頁的標題[文本字符串]", "獲取當前標籤頁的標題"),
    )),
    # 清單37C 新版資料庫插件三支（ini 證據，英文法名推定；
    # SQLite 為復刻追加本機替代，明標）
    ("Access", "ACCESS資料庫插件", "Access.ini", (
        ("Connect", "連接數據庫(數據庫文件路徑,數據庫密碼)[True, False]", "指定數據庫文件路徑$1，使用密碼$2進行數據庫連接"),
        ("Query", "查詢(表名,欄位名,查詢條件)[查詢結果]",
         "根據查詢條件$3，在指定的表名$1欄位名$2中查詢數據"),
        ("Modify", "修改(表名,修改指令,修改條件)[True, False]",
         "根據修改條件$3，設置修改指令$2，在指定的表名$1中修改數據"),
        ("Add", "增加(表名,欄位名,增加指令)[True, False]",
         "設置增加指令$3，在指定的表名$1欄位名$2中增加數據"),
        ("Delete", "刪除(表名,刪除條件)[True, False]",
         "根據刪除條件$2，在指定的表名$1中刪除數據"),
        ("ExecSQL", "執行SQL語句(SQL命令)[True, False]",
         "執行SQL語句$1命令"),
        ("Disconnect", "斷開數據庫連接[True, False]", "斷開數據庫連接"),
        ("GetError", "獲取最近發生的錯誤信息()[錯誤信息]",
         "獲取最近發生的錯誤信息"),
    )),
    ("Oracle", "ORACLE資料庫插件", "Oracle.ini", (
        ("Connect", "連接數據庫(服務器地址名,用戶名,密碼,數據庫名)[True, False]", "指定服務器地址$1，使用用戶名$2密碼$3連接到數據庫名$4"),
        ("Query", "查詢(表名,欄位名,查詢條件)[查詢結果]",
         "根據查詢條件$3，在指定的表名$1欄位名$2中查詢數據"),
        ("Modify", "修改(表名,修改指令,修改條件)[True, False]",
         "根據修改條件$3，設置修改指令$2，在指定的表名$1中修改數據"),
        ("Add", "增加(表名,欄位名,增加指令)[True, False]",
         "設置增加指令$3，在指定的表名$1欄位名$2中增加數據"),
        ("Delete", "刪除(表名,刪除條件)[True, False]",
         "根據刪除條件$2，在指定的表名$1中刪除數據"),
        ("ExecSQL", "執行SQL語句(SQL命令)[True, False]",
         "執行SQL語句$1命令"),
        ("Disconnect", "斷開數據庫連接[True, False]", "斷開數據庫連接"),
        ("GetError", "獲取最近發生的錯誤信息()[錯誤信息]",
         "獲取最近發生的錯誤信息"),
    )),
    ("SQLServer", "SQL資料庫插件", "SQLServer.ini", (
        ("Connect", "連接數據庫(服務器地址名,用戶名,密碼,數據庫名)[True, False]", "指定服務器地址$1，使用用戶名$2密碼$3連接到數據庫名$4"),
        ("Query", "查詢(表名,欄位名,查詢條件)[查詢結果]",
         "根據查詢條件$3，在指定的表名$1欄位名$2中查詢數據"),
        ("Modify", "修改(表名,修改指令,修改條件)[True, False]",
         "根據修改條件$3，設置修改指令$2，在指定的表名$1中修改數據"),
        ("Add", "增加(表名,欄位名,增加指令)[True, False]",
         "設置增加指令$3，在指定的表名$1欄位名$2中增加數據"),
        ("Delete", "刪除(表名,刪除條件)[True, False]",
         "根據刪除條件$2，在指定的表名$1中刪除數據"),
        ("ExecSQL", "執行SQL語句(SQL命令)[True, False]",
         "執行SQL語句$1命令"),
        ("Disconnect", "斷開數據庫連接[True, False]", "斷開數據庫連接"),
        ("GetError", "獲取最近發生的錯誤信息()[錯誤信息]",
         "獲取最近發生的錯誤信息"),
    )),
    ("SQLite", "SQLite資料庫插件（本機替代，復刻追加）", "SQLite.ini", (
        ("Connect", "連接數據庫(數據庫文件路徑,數據庫密碼)[True, False]", "指定SQLite文件路徑$1進行連接（本機替代，密碼忽略）"),
        ("Query", "查詢(表名,欄位名,查詢條件)[查詢結果]",
         "根據查詢條件$3，在指定的表名$1欄位名$2中查詢數據"),
        ("Modify", "修改(表名,修改指令,修改條件)[True, False]",
         "根據修改條件$3，設置修改指令$2，在指定的表名$1中修改數據"),
        ("Add", "增加(表名,欄位名,增加指令)[True, False]",
         "設置增加指令$3，在指定的表名$1欄位名$2中增加數據"),
        ("Delete", "刪除(表名,刪除條件)[True, False]",
         "根據刪除條件$2，在指定的表名$1中刪除數據"),
        ("ExecSQL", "執行SQL語句(SQL命令)[True, False]",
         "執行SQL語句$1命令"),
        ("Disconnect", "斷開數據庫連接[True, False]", "斷開數據庫連接"),
        ("GetError", "獲取最近發生的錯誤信息()[錯誤信息]",
         "獲取最近發生的錯誤信息"),
    )),
    ("GetSysInfo", "獲取系統信息(兼容老版本，不推薦使用)", "GetSysInfo.ini", (
        ("GetOSType", "得到操作系統類型[返回0:Win98, 1:WinNT/2000/XP]", "得到操作系統類型"),
        ("GetScreenResolutionX", "得到當前屏幕分辨率寬度[返回寬度]", "得到當前屏幕分辨率寬度"),
        ("GetScreenResolutionY", "得到當前屏幕分辨率高度[返回高度]", "得到當前屏幕分辨率高度"),
        ("GetColorDep", "得到當前屏幕色深度[返回色深度]", "得到當前屏幕色深度"),
        ("GetTime", "得到系統啟動到目前的時間[返回毫秒級時間]", "得到系統啟動到目前的時間"),
        ("GetDateTime", "得到當前系統日期和時間[返回字符串表示的日期時間]",
         "得到當前系統日期和時間"),
        ("GetHDDSerialNumber", "得到硬盤序列號[返回序列號]", "得到硬盤序列號"),
    )),
)

# ByRef 輸出型方法：ini 雖標 [回傳]，範例以 Call 呼叫、結果寫回參數變量
_PLUGIN_UI_BYREF = {("Color", "ColorToRGB"), ("Color", "ColorToHSL")}
# ini 中文簽名無參數括號、但實際有參數/回傳者，插入格式另行標明
_PLUGIN_UI_INSERT_PARAMS = {
    ("File", "SelectFile"): "", ("File", "SelectDirectory"): "",
    ("File", "ExistFile"): "目標文件",
    ("Sys", "SetCLB"): "文字", ("Sys", "GetDir"): "模式",
    ("Console", "WriteLine"): "字符串",
    # 清單11：簽名照 ini 後插入參數補回——ColorToRGB/HSL 的
    # ByRef 寫回變量、GetScDep 無參數（括號內為回傳說明）、
    # SetSc 寬/高/色深（ini 模板 $1*$2 像素、$3 位）、
    # Beep/Vol 預設值照命令樹模板（Media.ini 頻率/時間、音量值
    # 照插為未定義變量）、Color.GetPixelColor 模式預設 0
    # （Color.ini 模式、命令樹模板同為 0）
    ("Color", "ColorToRGB"): "16進制顏色,R,G,B",
    ("Color", "ColorToHSL"): "16進制顏色,H,S,L",
    ("Sys", "GetScDep"): "", ("Sys", "SetSc"): "寬,高,色深",
    ("Media", "Beep"): "523,200", ("Media", "Vol"): "50",
    ("Color", "GetPixelColor"): "屏幕X坐標,屏幕Y坐標,0",
    ("Pic", "PrintScreen"): "屏幕左上角X坐標,屏幕左上角Y坐標,屏幕右下角X坐標,屏幕右下角Y坐標,保存文件路徑",
    ("Color", "FindMutiColor"): "屏幕左上角X坐標,屏幕左上角Y坐標,屏幕右下角X坐標,屏幕右下角Y坐標,起點16進制顏色值,多點特徵串,相似度",
    ("Color", "FindMutiColorEx"): "屏幕左上角X坐標,屏幕左上角Y坐標,屏幕右下角X坐標,屏幕右下角Y坐標,起點16進制顏色值,多點特徵串,相似度,查找方向",
    ("Color", "FindShape"): "屏幕左上角X坐標,屏幕左上角Y坐標,屏幕右下角X坐標,屏幕右下角Y坐標,形狀特徵串,相似度",
    ("ColorEx", "FindMultiColor"): "屏幕左上角X坐標,屏幕左上角Y坐標,屏幕右下角X坐標,屏幕右下角Y坐標,起點16進制顏色值,多點特徵串,相似度,查找方式",
    ("ColorEx", "FindShape"): "屏幕左上角X坐標,屏幕左上角Y坐標,屏幕右下角X坐標,屏幕右下角Y坐標,形狀特徵串,相似度,查找方式",
    # ini 簽名參數含 <10進制>、讀/寫/顯示/隱藏、0註銷、1關機、2重啟、
    # 置頂/取消、<16進制>、<wav,mp3,mid>、等級1-6、正常刷新/強制刷新
    # 等說明文字，直接插入會成非法語法（< > / 、 - 與多餘逗號）；
    # 插入改用合法占位/範例預設，簽名顯示仍照 ini 原文：
    # GetRGB(R,G,B)、SetAttrib 預設"讀"、ExitOS 模式占位（不預設
    # 0註銷以免誤執行）、Top 0=置頂（全面測試.Q）、ShowScrTXT 字體
    # 顏色"0000FF"（範例）、Play"音樂路徑"、SetProcessLive 進程等級、
    # Refresh 0=正常刷新（Web.ini）
    ("Color", "GetRGB"): "R,G,B",
    ("File", "SetAttrib"): '目標文件,"讀"',
    ("Sys", "ExitOS"): "模式",
    ("Window", "Top"): "窗口句柄,0",
    ("Msg", "ShowScrTXT"): '左上角X坐標,左上角Y坐標,右下角X坐標,右下角Y坐標,填寫內容,"0000FF"',
    ("Media", "Play"): '"音樂路徑"',
    ("Memory", "SetProcessLive"): "窗口句柄,進程等級",
    ("Web", "Refresh"): "0",
}
# ini 簽名無 [回傳] 標註、但名稱/說明明示有回傳值者（Step12 逐項核對）：
# Color.GetPixelColor 得到指定點顏色、File.OpenFile 打開以備讀寫（句柄）/
# ReadLine 讀一行/ReadFile 讀取內容、Sys.GetCLB 得到剪切板內容/
# GetHDDSN 得到硬盤序列號/GetOSType 得到操作系統類型、
# Console.ReadLine 讀取一行/WaitKey 等待按鍵、
# Memory 讀取類（根據地址讀取…）與搜索類（…並返回該數據的地址）
_PLUGIN_UI_RETURNING = {
    ("File", "SelectFile"), ("File", "SelectDirectory"),
    # 清單11：File.ini 判斷文件是否存在、Sys.ini 獲得屏幕色深度
    # 簽名無 [回傳] 標註，原靠改寫簽名才有賦值插入；簽名照 ini
    # 後在此明示回傳，插入仍為 返回值= 形式
    ("File", "ExistFile"), ("Sys", "GetScDep"),
    ("Color", "GetPixelColor"),
    ("File", "OpenFile"), ("File", "ReadLine"), ("File", "ReadFile"),
    ("Sys", "GetCLB"), ("Sys", "GetHDDSN"), ("Sys", "GetOSType"),
    ("Console", "ReadLine"), ("Console", "WaitKey"),
    ("Memory", "Read8Bit"), ("Memory", "Read16Bit"),
    ("Memory", "Read32Bit"), ("Memory", "ReadSingle"),
    ("Memory", "ReadDouble"), ("Memory", "ReadString"),
    ("Memory", "Find8Bit"), ("Memory", "Find16Bit"),
    ("Memory", "Find32Bit"), ("Memory", "FindString"),
    ("Memory", "ReadBinary"), ("Memory", "FindBinary"),
}
# ini [..] 為參數取值說明而非回傳者，插入仍用 Call
_PLUGIN_UI_NOT_RETURNING = {("Web", "Refresh")}


def _plugin_ui_parse(signature):
    """中文簽名 -> (中文名, 參數文字, 回傳文字)。"""
    name, rest = signature, ""
    # 清單11：Net.ini「判斷網絡是否斷開[斷線返回(False),否則
    # 返回(True)]」回傳 [] 內含括號，原先切 "(" 把 False 當
    # 參數、插入成 Call Plugin.Net.IsOnline(False)；[] 在
    # 參數括號之前時先拆回傳
    if "[" in signature and (signature.find("[") <
                             (signature.find("(")
                              if "(" in signature else len(signature))):
        name, bracket = signature.split("[", 1)
        ret = bracket[:-1] if bracket.endswith("]") else bracket
        return name, "", ret
    if "(" in signature:
        name, rest = signature.split("(", 1)
        rest = "(" + rest
    params, ret = "", ""
    if rest.startswith("("):
        depth = 0
        for i, ch in enumerate(rest):
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth == 0:
                    params, rest = rest[1:i], rest[i + 1:]
                    break
    # 清單11：Window.ini「得到窗口類名(窗口句柄) [類名]」等
    # 三法回傳 [] 前有空格，原解析不到回傳、插入誤用 Call
    # 丟棄回傳值（GetClass/IsWindow/GetExePath）
    rest = rest.strip()
    if rest.startswith("[") and rest.endswith("]"):
        ret = rest[1:-1]
    elif "[" in name and name.endswith("]"):      # 如 得到屏幕分辨率寬度[寬度]
        name, ret = name[:-1].split("[", 1)
    # 清單11：Color.ini CountColor 簽名參數以全形逗號分隔，
    # 原插入照抄全形逗號成非法語法；參數文字正規化半形逗號
    params = params.replace("，", ",")
    return name, params, ret


def plugin_ui_categories():
    """插件分類清單：[(插件名, 中文分類名, ini 檔名, 方法數)]，供面板分組。"""
    return [(name, category, ini, len(methods))
            for name, category, ini, methods in PLUGIN_UI]


def plugin_ui_methods(plugin=None):
    """方法顯示資料清單（dict）：plugin/method/category/name/params/
    return/desc/insert/display。plugin 指定時只回該插件（不分大小寫）。"""
    result = []
    for pname, category, ini, methods in PLUGIN_UI:
        if plugin and pname.lower() != str(plugin).strip().lower():
            continue
        for method, signature, desc in methods:
            name, params, ret = _plugin_ui_parse(signature)
            params = _PLUGIN_UI_INSERT_PARAMS.get((pname, method), params)
            call = "Plugin.%s.%s(%s)" % (pname, method, params)
            if (ret or (pname, method) in _PLUGIN_UI_RETURNING) \
                    and (pname, method) not in _PLUGIN_UI_BYREF \
                    and (pname, method) not in _PLUGIN_UI_NOT_RETURNING:
                insert = "返回值=" + call
            else:
                insert = "Call " + call
            result.append({
                "plugin": pname, "method": method, "category": category,
                "ini": ini, "name": name, "params": params, "return": ret,
                "desc": desc, "insert": insert,
                "display": "%s %s" % (method, name),
            })
    return result


def plugin_ui_commands():
    """編輯器插件命令面板用：[(顯示文字, 插入文字)]，顯示含中文名與參數，
    插入為完整 Plugin.插件.方法(參數)（有回傳者帶 返回值=）。"""
    return [("%s.%s %s" % (m["plugin"], m["method"], m["name"]), m["insert"])
            for m in plugin_ui_methods()]


def plugin_display_name(plugin, method):
    """Plugin.X.Y 的中文顯示名（如「後台插件 模擬按鍵」），查無回傳空字串。
    供錯誤/降級提示與面板說明共用，文字依 plugin/*.ini。"""
    for m in plugin_ui_methods(plugin):
        if m["method"].lower() == str(method).strip().lower():
            return "%s %s" % (m["category"], m["name"])
    return ""


def _unknown_method(plugin, method):
    """未知方法錯誤訊息：帶插件中文分類名（依 ini），不假裝成功。"""
    category = next((c for n, c, _i, _m in PLUGIN_UI
                     if n.lower() == plugin.lower()), "")
    label = "%s（%s）" % (plugin, category) if category else plugin
    return PluginError("%s 插件沒有方法「%s」" % (label, method))



# ---------- 總分派 ----------
_PLUGINS = {
    "color": _color_plugin,
    "colorex": _colorex_plugin,
    "file": _file_plugin,
    "sys": _sys_plugin,
    "getsysinfo": _sys_plugin,
    "window": _window_plugin,
    "bkgnd": _bkgnd_plugin,
    "bkgndcolor": _bkgnd_plugin,
    "msg": _msg_plugin,
    "media": _media_plugin,
    "encrypt": _encrypt_plugin,
    "console": _console_plugin,
    "pic": _pic_plugin,
    "net": _net_plugin,
    "memory": _memory_plugin,
    "office": _office_plugin,
    "web": _web_plugin,
    # 清單37C 資料庫插件（新版三支＋SQLite 本機替代）
    "access": _db_plugin,
    "oracle": _db_plugin,
    "sqlserver": _db_plugin,
    "sqlite": _db_plugin,
}


class _DummyRef:
    """參數不足時補的佔位 Ref：讀為 None（_num/_str 轉預設），寫入丟棄。"""

    def __init__(self):
        self.value = None


# 找色/找圖/截圖類方法：座標超大會嘗試配置天文數字記憶體，先擋下
_REGION_METHODS = {
    "findcolor", "findcolorex", "findcentercolor", "findmulticolor",
    "findmulticolorex", "findmuticolor", "findmuticolorex", "findpic",
    "findpicex", "findshape", "countcolor", "capture", "screencapture",
    "printscreen",
}


# Step15C plugin DLL 字串別名（Web.dll 靜態字串 GoBack/GoForward/
# NewTab/GotoTab/CloseTab；與 Web.ini 方法 Back/Forward/TabNew/
# TabGoto/TabClose 對映為推定，ini 無此五名、命令樹不新增節點）
PLUGIN_METHOD_ALIASES = {
    "web": {"goback": "Back", "goforward": "Forward",
            "newtab": "TabNew", "gototab": "TabGoto",
            "closetab": "TabClose"},
}


# 清單31：插件標準介面（證據 evidence31_plugins_engine.md）
# 原版 BSTR Get_Plugin_Description/Interpret_Template(LPSTR)：查表
# 大小寫敏感精確比對，命中回原文、未命中回 ""、"" 描述回插件名、
# "" 模板回 ""。BkgndColor/GetSysInfo 無 Interpret_Template。
# 現版文字用 PLUGIN_UI 繁體版（原版 MFC 為 GBK 簡體原文，揭露）。
_NO_TEMPLATE = {"bkgndcolor", "getsysinfo"}

def plugin_standard_interface(name, method, arg):
    """回傳標準介面結果；非標準介面回 None。"""
    m = str(method).strip().lower()
    if m not in ("get_plugin_description", "get_plugin_interpret_template"):
        return None
    pname = next((n for n, _c, _i, _m in PLUGIN_UI
                  if n.lower() == str(name).strip().lower()), None)
    if pname is None:
        return None
    if m == "get_plugin_interpret_template" and pname.lower() in _NO_TEMPLATE:
        raise _unknown_method(pname, str(method))
    arg = "" if arg is None else str(arg)
    if arg == "":
        return pname if m == "get_plugin_description" else ""
    for n, _c, _i, methods in PLUGIN_UI:
        if n != pname:
            continue
        for meth, signature, desc in methods:
            if meth == arg:  # strcmp 精確比對（證實）
                return signature if m == "get_plugin_description" else desc
    return ""

def call_plugin(engine, name, method, refs):
    """執行 Plugin.<name>.<method>(...)；refs 為 Ref 清單（.value 可讀寫）。

    未知插件/方法 raise PluginError（繁體訊息）。邊界防護（Step8 稽核）：
    參數不足補佔位不 IndexError、超大座標不配置巨量記憶體、
    檔案不存在等 OSError 統一轉 PluginError，不讓 Python 例外穿透。
    """
    method = PLUGIN_METHOD_ALIASES.get(
        str(name).strip().lower(), {}).get(
            str(method).strip().lower(), method)
    handler = _PLUGINS.get(str(name).strip().lower())
    if handler is None:
        raise PluginError(
            "未知的插件「%s」：本復刻版支援官方 20 個插件（Color 顏色/"
            "ColorEx 顏色增強/File 文件/Sys 系統/Window 窗口/Bkgnd 後台/"
            "BkgndColor 後台取色找色/Msg 信息提示/Media 多媒體/Encrypt 加解密/"
            "Console 控制台/Pic 圖像/Net 網絡/Memory 內存進程/Office 辦公文檔/"
            "Web 網頁/GetSysInfo 獲取系統信息/Access、Oracle、SQLServer "
            "資料庫，另有 SQLite 本機替代），第三方插件 DLL 無法直接載入"
            % name)
    refs = list(refs or [])
    _std = plugin_standard_interface(
        name, method, refs[0].value if refs else "")
    if _std is not None:
        return _std
    if str(method).strip().lower() in _REGION_METHODS:
        for r in refs[:8]:
            if isinstance(r.value, (int, float)) and abs(r.value) > 100000:
                raise PluginError(
                    "%s.%s 座標超出合理範圍（%s），已取消執行以免配置"
                    "巨量記憶體" % (name, method, r.value))
    while len(refs) < 12:
        refs.append(_DummyRef())
    # 清單35：共用 handler（Sys/GetSysInfo、Bkgnd/BkgndColor）需知
    # 實際插件名——兩者同名法原版行為不同（GetOSType 代碼、
    # BkgndColor.GetPixelColor 回傳型別，見 evidence35）。
    _prev_plugin = getattr(engine, "_qm_plugin_name", None)
    try:
        engine._qm_plugin_name = str(name).strip().lower()
    except Exception:
        pass
    try:
        return handler(engine, str(method), refs)
    except PluginError as e:
        # ColorEx/BkgndColor/GetSysInfo 共用 handler，錯誤訊息改標實際插件名
        if "沒有方法" in str(e) and str(name).strip().lower() in (
                "colorex", "bkgndcolor", "getsysinfo"):
            raise _unknown_method(str(name).strip(), str(method))
        raise
    except (IndexError, KeyError, ValueError, TypeError, OSError,
            MemoryError, OverflowError, ZeroDivisionError,
            struct.error) as e:
        raise PluginError("%s.%s 參數錯誤或執行失敗：%s"
                          % (name, method, e or type(e).__name__))
    finally:
        try:
            engine._qm_plugin_name = _prev_plugin
        except Exception:
            pass
