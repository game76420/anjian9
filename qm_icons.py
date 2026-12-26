# -*- coding: utf-8 -*-
"""原版 UI icon 載入器。

icon 圖檔在同層 image/ 資料夾，由原版 按鍵精靈9.exe / picker.exe
靜態導出（RT_BITMAP / RT_ICON / GIF 資源），未執行原版程式。
缺檔時回傳 None，UI 應退回文字/自繪，不可崩潰。

Step12 工人E 圖條查證（evidence/icons_raw，透明僅精確 (192,192,192)
色鍵，其餘顏色一律不透明，不做近似去背）：
- tb_*.png：bmp234（912x48）前 12 格，每格 48 寬、icon 列 0..32，
  格內文字列 35..45 不取；順序與 chang 編輯器截圖工具列一致
  （新建/打開/保存/保存退出/調試/錄製/抓抓/發佈/神盾/資源庫/
  學習中心/會員）。
- side_*.png：bmp217（288x19）16 格，每格 18x19；順序與截圖
  程式碼左側小工具列一致（下移/上移/刪除/中斷點/剪下/複製/粘帖/
  增加注釋/刪除注釋/撤銷/重做/跳轉到指定行/查找/查找並替換/對齊/
  智能糾錯），與 STRING 62148+62215/62216/33073 提示對映。
- refresh.png：bmp227（126x24）第 2 格循環箭頭 icon 區。
- main_*.png：bmp151（448x32）前 9 格 32x32（既有，查證無誤）。
- bmp128/bmp232 為黑白遮罩（僅黑與 192 灰），不可作彩色 icon，未用。
- script_file.png（ico32）全透明、editor_box/globe/shield/member
  為半透明縮放圖，Step12 起工具列不再使用（檔案保留相容）。
- qui_*.png：bmp381（272x16）第1..16格 16px，依 command.xml 界面
  事件順序對映 16 種控件（第0格指標不用），192 色鍵透明。
"""
import os

try:
    import tkinter as tk
except Exception:  # pragma: no cover
    tk = None

_HERE = os.path.dirname(os.path.abspath(__file__))
IMAGE_DIR = os.path.join(_HERE, "image")
_cache = {}


def icon_path(name):
    """回傳 icon 檔案路徑（不存在回 None）。name 可不含 .png。

    只取檔名本身，拒絕 ../ 等路徑穿越到 image/ 之外。
    Step14D：副檔名大小寫不敏感（"app.PNG" 舊版變 app.PNG.png
    查無此檔）、純 ".png"/空白回 None；實際檔名以 image/ 內
    大小寫為準（Linux 檔案系統區分大小寫時 "APP" 亦可命中）。
    """
    name = os.path.basename(str(name).strip())
    if name.lower().endswith(".png"):
        name = name[:-4]
    if not name.strip():
        return None
    path = os.path.join(IMAGE_DIR, name + ".png")
    if os.path.isfile(path):
        return path
    try:
        for entry in os.listdir(IMAGE_DIR):
            if entry.lower() == (name + ".png").lower():
                return os.path.join(IMAGE_DIR, entry)
    except OSError:
        pass
    return None


def available_icons():
    """image/ 內可用 icon 名稱（不含 .png，排序）；目錄不存在回 []。
    供設定/工具列 icon 選擇與缺圖稽核，不載入 Tk。"""
    try:
        return sorted(entry[:-4] for entry in os.listdir(IMAGE_DIR)
                      if entry.lower().endswith(".png"))
    except OSError:
        return []


def get_icon(name, master=None, scale=None):
    """回傳 tk.PhotoImage 或 None。scale 為整數放大倍率（zoom）。

    注意：PhotoImage 必須保留參照，呼叫端要存住回傳值；
    本模組 cache 也會保留一份。
    """
    if tk is None:
        return None
    # PhotoImage 綁定 Tk 解譯器：cache 須依 master 的 tk 實例隔離，
    # 否則多個 Tk root（測試/重開）會拿到已銷毀解譯器的圖。
    try:
        tk_obj = master.tk if master is not None else None
    except Exception:
        tk_obj = None
    # Step14D：scale 非正整數（0/負數/小數/字串）視為不放大，
    # 舊版直接 zoom(scale) 會拋錯被吞成 None，整顆 icon 消失。
    try:
        scale = int(scale) if scale else None
    except (TypeError, ValueError):
        scale = None
    if scale is not None and scale <= 1:
        scale = None
    # cache 值保留 tk_obj 參照，避免 root 銷毀後 id 被新 root 重用
    # 而拿到已銷毀解譯器的 PhotoImage；鍵名正規化（app/app.png/
    # app.PNG 同一顆，不重複載入）
    _base = os.path.basename(str(name).strip())
    if _base.lower().endswith(".png"):
        _base = _base[:-4]
    key = (_base.lower(), scale, id(tk_obj))
    if key in _cache:
        return _cache[key][1]
    path = icon_path(name)
    if path is None:
        return None        # 缺檔不 cache，日後補圖可即時載入
    try:
        img = tk.PhotoImage(master=master, file=path)
    except Exception:
        # 清單15：image/ 內 23 支原廠圖檔內容為 base64 文字
        # （非 PNG 二進位），PhotoImage(file=) 載入失敗致 icon
        # 消失；改以 data= 載入同一原廠圖，不自繪替代
        try:
            with open(path, "rb") as fh:
                raw = fh.read().strip()
            img = tk.PhotoImage(master=master, data=raw)
        except Exception:
            return None
    try:
        if scale and scale > 1:
            img = img.zoom(scale, scale)
    except Exception:
        return None
    _cache[key] = (tk_obj, img)
    return img


def set_window_icon(window, name="app"):
    """設定視窗 icon（原版 M logo），失敗忽略。"""
    img = get_icon(name, master=window)
    if img is not None:
        try:
            window.iconphoto(True, img)
            return True
        except Exception:
            pass
    return False
