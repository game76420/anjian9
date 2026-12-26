# -*- coding: utf-8 -*-
"""Step14 工人F 稽核測試：抓抓/錄製/設計器/附件/小精靈。
執行：xvfb-run -a python3 test_audit14F.py
"""
import os
import sys
import tempfile
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
PASS = FAIL = 0


def check(name, cond):
    global PASS, FAIL
    if cond:
        PASS += 1
        print("PASS", name)
    else:
        FAIL += 1
        print("FAIL", name)


# ---- qm_win32：子視窗/父視窗/錄製時間單位（原始碼證據）----
from qm_win32 import Backend, InputRecorder
be = Backend()
parent = be.register_fake_window("父", "ClsP", (0, 0, 500, 400))
child = be.register_fake_window("子", "ClsC", (10, 10, 100, 80), parent=parent)
grand = be.register_fake_window("孫", "ClsG", (20, 20, 60, 50), parent=child)
check("window_children 直屬", be.window_children(parent) == [child])
check("window_children 遞迴", set(be.window_children(parent, True)) == {child, grand})
check("window_parent", be.window_parent(grand) == child)
check("bkgnd_click 未知鍵回0", be.bkgnd_click(parent, 1, 1, "bogus") == 0)
src = open(os.path.join(os.path.dirname(__file__), "qm_win32.py"),
           encoding="utf-8").read()
check("錄製 time 毫秒轉秒", src.count("int(info.time) / 1000.0") >= 3)
check("錄製 HWHEEL/XBUTTON", "0x020E" in src and "0x020B" in src)
check("錄製 stop join", "thread.join(1.0)" in src)
rec = InputRecorder(lambda e: None)
rec.start(); rec.stop()
check("InputRecorder 非Windows start/stop 不崩", rec.error is None)

# ---- 設計器純邏輯 ----
import qm_designer as D


class QS:
    def __init__(self, script=""):
        self.script = script
        self.setupui = {}
        self.attachments = {}


code = D.prepare_run_code(
    QS("Event Form1.Button1.Click\n    MsgBox 1\nEnd Event\n"),
    {"_event": "Button1.Click", "InputBox1": "a\nb"})
check("Event Form1.X.Click 命中並呼叫",
      "Sub Button1_Click" in code and "Call Button1_Click()" in code
      and "End Sub" in code)
check("表單值換行 vbCrLf", 'InputBox1 = "a" & vbCrLf & "b"' in code)
check("關鍵字/數字名跳過",
      D.form_values_to_code({"if": 1, "1abc": 2, "ok": 3}) == "ok = 3")

# ---- qm_tools 純邏輯：qmn/小精靈 ----
import qm_tools as T
with tempfile.TemporaryDirectory() as tmp:
    q = os.path.join(tmp, "a.Q")
    with open(q, "w", encoding="utf-8") as fh:
        fh.write("Delay 1\n")
    out = os.path.join(tmp, "x.qmn")
    T.export_qmn(q, out, attachments={"a.bmp": b"1", "sub/a.bmp": b"2"})
    with zipfile.ZipFile(out) as zf:
        names = zf.namelist()
    check("qmn 同名附件保留兩份",
          "attachments/a.bmp" in names and "attachments/a_2.bmp" in names)
    info = T.import_qmn(out, os.path.join(tmp, "imp"))
    check("qmn 匯入兩附件", len(info["attachments"]) == 2)
    # 未存編輯優先
    qs = QS("Delay 999\n")
    qs.description = "未存腳本"
    qs.path = q
    try:
        from qm_script import QScript
        real = QScript()
        real.script = "Delay 999\n"
        real.description = "未存腳本"
        real.path = q
        display, data = T._read_script_entry(real)
        check("小精靈讀未存內容非磁碟舊檔", b"999" in data)
    except Exception as exc:
        check("小精靈讀未存內容非磁碟舊檔 (%s)" % exc, False)
    try:
        T.make_package([q] * 101, os.path.join(tmp, "big.zip"))
        check(">100 腳本報錯", False)
    except ValueError:
        check(">100 腳本報錯", True)
    bg = os.path.join(tmp, "bg.bmp")
    with open(bg, "wb") as fh:
        fh.write(b"BMfake")
    pkg = os.path.join(tmp, "sub", "elf.zip")
    T.make_package(q, pkg, name="測試", background_image=bg)
    with zipfile.ZipFile(pkg) as zf:
        names = zf.namelist()
        ini = zf.read("小精靈.ini").decode("utf-8")
    check("背景圖打包+ini", "background.bmp" in names
          and "background_image = background.bmp" in ini)
    check("輸出父目錄自動建立", os.path.isfile(pkg))

# ---- GUI（xvfb）----
import tkinter as tk
root = tk.Tk()
root.geometry("1280x860")
be2 = Backend()
be2.fake_size = (1280, 800)
be2.fake_cursor = (358, 230)
be2.fake_pixels[(358, 230)] = (242, 242, 242)
p1 = be2.register_fake_window("主窗", "MainCls", (0, 0, 600, 400))
c1 = be2.register_fake_window("按鈕", "Button", (10, 10, 80, 40), parent=p1)
picker = T.PickerWindow(root, be2)
root.update_idletasks(); root.update()
picker.notebook.select(2); root.update()
check("圖像資訊列可見", picker._img_info.winfo_ismapped())
check("網格按鈕可見", picker._img_grid_btn.winfo_ismapped())
check("上一張初始 disabled", str(picker._img_prev_btn.cget("state")) == "disabled")
# 圖像縮放對齊 + 換圖清點
picker.notebook.select(2)
picker._img_set_image(800, 600, bytes(800 * 600 * 3), (0, 0))
root.update()
check("縮圖 scale 對齊", abs(picker._img_scale
      - picker._img_photo.width() / 800) < 0.01)
picker._img_add_point(10, 10)
picker._img_set_image(100, 80, bytes(100 * 80 * 3), (0, 0))
check("換圖清舊點", picker._img_points == [] and picker._img_region is None)
# 句柄樹子窗
picker.notebook.select(4)
picker._fill_window_tree()
root.update()
check("句柄樹含子窗", picker.window_tree.exists(str(c1))
      and picker.window_tree.parent(str(c1)) == str(p1))
picker._show_handle(0)
check("句柄0清欄位", picker.h_pos.get() == "" and picker.h_mouse_x.get() == "")
# 滑鼠形狀組合熱鍵
picker.notebook.select(5)
picker.shape_ctrl.set(True); picker.shape_alt.set(True)
picker._capture_shape_hotkey(0, "ctrl")
check("Ctrl單獨不觸發形狀", picker.shape_vars[0].get() == "")
picker._capture_shape_hotkey(0, "ctrl+alt")
check("Ctrl+Alt觸發形狀", picker.shape_vars[0].get() != "")
check("形狀預覽有繪製", len(picker.shape_previews[0].find_all()) > 0)
# 顏色值域（攔 messagebox）
warned = []
T.messagebox.showwarning = lambda *a, **k: warned.append(a)
picker.c_dec.set("99999999"); picker._color_from_dec()
check("顏色10進制超範圍警告", len(warned) == 1)
picker.destroy()

# 錄製轉碼
rec_win = T.RecorderWindow(root, be2)
rec_win._events = [
    {"type": "key_down", "vk": 145, "time": 0.0},
    {"type": "key_up", "vk": 145, "time": 0.1},
    {"type": "mouse_down", "button": "left", "x": 10, "y": 10, "time": 0.2},
    {"type": "mouse_up", "button": "left", "x": 200, "y": 200, "time": 0.5},
    {"type": "wheel", "amount": -3, "x": 0, "y": 0, "time": 0.6},
    {"type": "key_down", "vk": 65, "time": 1.0},
    {"type": "key_up", "vk": 65, "time": 2.0},
    {"type": "mouse_down", "button": "x1", "x": 5, "y": 5, "time": 2.1},
    {"type": "mouse_up", "button": "x1", "x": 5, "y": 5, "time": 2.2},
]
code = rec_win._events_to_code()
check("ScrollLock 不錄入", "Scroll" not in code and "145" not in code)
check("拖曳 Down/Move/Up", "LeftDown 1" in code and "LeftUp 1" in code)
check("滾輪保留格數", "MouseWheel -3" in code)
check("長按鍵 Down/Up", "KeyDown" in code and "KeyUp" in code)
check("側鍵註釋", "滑鼠側鍵 x1" in code)
check("錄製工具列初始文字", rec_win.toolbar_status.cget("text") == "紅色按鈕開始錄製")
check("錄製紅圓/藍方", rec_win.start_btn.cget("text") == "●" and rec_win.stop_btn.cget("text") == "■")
rec_win._set_toolbar_text("藍色按鈕停止錄製")
check("錄製中工具列文字(推定)", rec_win.toolbar_status.cget("text") == "藍色按鈕停止錄製")
rec_win.destroy()

# 設計器面板：多選對齊/等寬/拖曳保存/鎖定
qs2 = QS()
changed = []
panel = D.DesignerPanel(root, qs2, on_change=lambda: changed.append(1))
panel.pack(fill="both", expand=True)
root.update()
panel._add_control("button", 10, 10)
panel._add_control("input", 100, 60)
panel._selected = 0
panel._selected_set = {0, 1}
panel._align("left")
check("多選左對齊", panel.design["controls"][1]["x"] == 10)
panel._align("eqw")
check("多選等寬", panel.design["controls"][0]["w"]
      == panel.design["controls"][1]["w"])
panel._align("hspace")
check("水平間距不崩", True)
# 拖曳放開寫回
before = len(changed)
panel._selected = 0; panel._selected_set = {0}
c = panel.design["controls"][0]
panel._drag = (0, 0, 0); panel._drag_snap = panel._snapshot()
class Ev:
    x = panel._OX + 50; y = panel._OY + 40; state = 0
panel._canvas_drag(Ev())
panel._canvas_release()
check("拖曳放開 _changed", len(changed) > before and c["x"] == 50)
# 縮放把手
panel._drag = ("resize", 0); panel._drag_snap = panel._snapshot()
Ev.x = panel._OX + 50 + 180; Ev.y = panel._OY + 40 + 60
panel._canvas_drag(Ev()); panel._canvas_release()
check("縮放把手改寬高", c["w"] == 180 and c["h"] == 60)
# 鎖定不可對齊/編輯
panel.set_locked(True)
x_before = c["x"]
panel._align("left")
check("鎖定不對齊", c["x"] == x_before)
panel._prop_vars["x"].set("0")
panel._props_changed()
check("鎖定屬性不編輯", c["x"] == x_before)
panel.set_locked(False)
# 恢復默認可撤銷
D.messagebox.askyesno = lambda *a, **k: True
panel._restore_default()
check("恢復默認清控件", panel.design["controls"] == [])
panel._undo()
check("恢復默認可撤銷", len(panel.design["controls"]) == 2)
panel.destroy()

# 運行表單：隱藏/停用/收集
qs3 = QS()
D.apply_design(qs3, {"title": "t", "width": 400, "height": 200, "bg": "FF0000",
                     "controls": [
                         {"type": "input", "name": "InputBox1", "text": "",
                          "value": "v1", "options": [], "x": 10, "y": 10,
                          "w": 120, "h": 26},
                         {"type": "label", "name": "Label1", "text": "hi",
                          "value": "lv", "options": [], "x": 10, "y": 50,
                          "w": 120, "h": 26, "visible": "否"},
                         {"type": "check", "name": "CheckBox1", "text": "c",
                          "value": "否", "options": [], "x": 10, "y": 90,
                          "w": 120, "h": 26}]})
form = D._SetupForm(root, qs3)
root.update()
vals = form._collect()
check("表單收集隱藏控件值", vals.get("Label1") == "lv")
check("check 否=False", vals.get("CheckBox1") == 0)
check("表單背景色", form.cget("bg").lower() == "#ff0000")
form.destroy()
root.destroy()
print("TOTAL PASS %d FAIL %d" % (PASS, FAIL))
sys.exit(1 if FAIL else 0)
