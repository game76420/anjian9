# -*- coding: utf-8 -*-
"""Step16-A 捲軸專項測試：編輯器基本命令捲軸根因 + 全介面捲軸/滾輪。

根因（Step16 查證）：捲軸 pack 在 expand 內容之後，內容 req 寬大於
欄寬時先佔滿整欄，捲軸 parcel=0 未 mapped；自動隱藏邏輯以
winfo_ismapped 判斷、re-pack 不改 pack 順序，展開後永遠叫不回來。
修正：捲軸先 pack 保留寬度（或 grid / before=），Canvas 表單補
<MouseWheel> 遞迴綁定（含下拉框），開合後同步 scrollregion。

執行：xvfb-run -a -s "-screen 0 1600x1000x24" python3 test_audit16A.py
產出截圖：截圖/audit16_scroll.png、截圖/audit16A_*.png
"""
import io
import os
import sys
import time

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
PASS = [0]
FAIL = []


def check(name, cond, extra=""):
    if cond:
        PASS[0] += 1
        print("PASS", name)
    else:
        FAIL.append("%s %s" % (name, extra))
        print("FAIL", name, extra)


def src(name):
    return io.open(os.path.join(BASE, name), encoding="utf-8").read()


# ---- 靜態：根因修正標記存在、舊自動隱藏邏輯已移除 ----
ed_src = src("qm_editor.py")
check("基本命令捲軸先pack", "scrollbar.pack(side=\"right\", fill=\"y\")\n"
      "        canvas.pack(side=\"left\"" in ed_src)
check("舊_basic_scroll_set自動隱藏已移除", "_basic_scroll_set" not in ed_src)
check("展開捲到分類頂部接線", "_refresh_basic_scroll" in ed_src
      and "scroll_to=holder" in ed_src)
for name, text in (("主視窗", src("按鍵精靈9.py")),
                   ("設計器", src("qm_designer.py")),
                   ("工具", src("qm_tools.py"))):
    check("%s含Step16捲軸修正" % name, "Step16" in text)

if not os.environ.get("DISPLAY"):
    print("PASS %d FAIL %d (no DISPLAY, GUI skipped)"
          % (PASS[0], len(FAIL)))
    sys.exit(1 if FAIL else 0)

import importlib.util
import tkinter as tk
from tkinter import ttk

spec = importlib.util.spec_from_file_location(
    "qm_main16a", os.path.join(BASE, "按鍵精靈9.py"))
qm_main = importlib.util.module_from_spec(spec)
spec.loader.exec_module(qm_main)
from qm_script import QScript
from qm_editor import EditorWindow
from qm_designer import DesignerPanel
from qm_tools import PickerWindow, PackageDialog

SHOT_DIR = os.path.join(BASE, "截圖")
os.makedirs(SHOT_DIR, exist_ok=True)


def shot(win, name):
    win.update_idletasks()
    win.update()
    time.sleep(0.15)
    win.update()
    try:
        from PIL import ImageGrab
        x, y = win.winfo_rootx(), win.winfo_rooty()
        img = ImageGrab.grab(bbox=(x, y, x + win.winfo_width(),
                                   y + win.winfo_height()))
        img.save(os.path.join(SHOT_DIR, name))
        check("截圖 %s" % name, os.path.getsize(
            os.path.join(SHOT_DIR, name)) > 1000)
    except Exception as exc:  # noqa: BLE001
        check("截圖 %s" % name, False, repr(exc))


def wheel(widget, delta=-120):
    widget.event_generate("<MouseWheel>", delta=delta, when="now")
    widget.update_idletasks()
    widget.update()


def mapped_sb(name, sb, min_w=10):
    check(name, sb.winfo_ismapped() and sb.winfo_width() >= min_w,
          "mapped=%s w=%s" % (sb.winfo_ismapped(), sb.winfo_width()))


root = tk.Tk()
try:
    ttk.Style(root).theme_use("clam")
except tk.TclError:
    pass
root.geometry("1280x800+0+0")

# ================= 主視窗 =================
mw = qm_main.MainWindow(root)
root.update_idletasks(); root.update()
mapped_sb("主視窗分類捲軸mapped", mw._cat_scroll)
mapped_sb("主視窗腳本表捲軸mapped", mw._script_yscroll)
check("主視窗腳本表橫捲軸mapped", mw._script_xscroll.winfo_ismapped())
for i in range(60):
    mw.script_list.insert("", "end", values=("☐", "F%d" % (i % 12 + 1),
                                             "F12", "腳本%d" % i))
root.update()
before = mw.script_list.yview()[0]
wheel(mw.script_list)
check("主視窗表格滾輪可捲", mw.script_list.yview()[0] > before,
      "%s->%s" % (before, mw.script_list.yview()))
mw.script_list.yview_moveto(0.5); root.update()
check("主視窗表格捲軸同步", abs(mw._script_yscroll.get()[0] - 0.5) < 0.05,
      str(mw._script_yscroll.get()))
# 屬性格 canvas + 自定義開合 scrollregion
pc = mw._prop_canvas
mapped_sb("主視窗屬性捲軸mapped", mw._prop_scroll)
h0 = float(pc.cget("scrollregion").split()[3])
mw._toggle_prop_custom(); root.update_idletasks(); root.update()
h1 = float(pc.cget("scrollregion").split()[3])
check("主視窗屬性展開scrollregion變大", h1 > h0, "%s->%s" % (h0, h1))
pc.yview_moveto(0); root.update()
lbl = mw._prop_grid.winfo_children()[0]
wheel(lbl)
check("主視窗屬性滾輪(子控件)可捲", pc.yview()[0] > 0, str(pc.yview()))
mw._toggle_prop_custom(); root.update_idletasks(); root.update()
h2 = float(pc.cget("scrollregion").split()[3])
check("主視窗屬性收合scrollregion還原", abs(h2 - h0) < 2,
      "%s vs %s" % (h2, h0))
shot(root, "audit16A_main.png")

# ================= 編輯器：基本命令（優先項） =================
qs = QScript(general={"Description": "我的腳本1"},
             script="\n".join("Delay %d" % i for i in range(120)) + "\n")
qs.path = os.path.join(BASE, "QMScript", "我的腳本1.Q")
ed = EditorWindow(root, qs)
ed.geometry("1280x800+0+0")
ed.update_idletasks(); ed.update()
sb, canvas = ed._basic_scrollbar, ed._basic_canvas
mapped_sb("基本命令捲軸初始mapped(width12)", sb, min_w=12)
check("基本命令捲軸寬=12", sb.winfo_width() == 12, str(sb.winfo_width()))

ed._accordions[0]["toggle"]()          # 鍵盤命令
ed.update_idletasks(); ed.update()
mapped_sb("展開鍵盤後捲軸mapped", sb, min_w=12)
check("展開後內容溢出(last<1)", canvas.yview()[1] < 1.0,
      str(canvas.yview()))
# 滾輪在下拉框上（舊版 TCombobox 被排除、無反應）
canvas.yview_moveto(0); ed.update()
before = canvas.yview()[0]
wheel(ed._kb_type)
check("滾輪在下拉框上可捲左欄", canvas.yview()[0] > before,
      "%s->%s" % (before, canvas.yview()))
# 滾輪在分類按鈕(header canvas)上
canvas.yview_moveto(0); ed.update()
wheel(ed._accordions[0]["header"])
check("滾輪在分類按鈕上可捲", canvas.yview()[0] > 0, str(canvas.yview()))
# 一次滾輪只捲一份（舊版雙 handler 雙倍）：3 units * 24px
canvas.yview_moveto(0); ed.update()
total = float(canvas.cget("scrollregion").split()[3])
wheel(ed._accordions[0]["header"])
expect = 3 * 24 / total
check("滾輪不雙倍捲動", abs(canvas.yview()[0] - expect) < 0.01,
      "got=%s expect~%s" % (canvas.yview()[0], expect))
# 捲軸拖動等效：yview_moveto 後滑塊同步 + 捲軸 command 可用
canvas.yview_moveto(0.2); ed.update()
check("捲軸滑塊隨yview同步",
      abs(sb.get()[0] - canvas.yview()[0]) < 0.01
      and canvas.yview()[0] > 0.1, str(sb.get()))
sb.tk.call(str(sb), "set", "0.0", "0.5")  # 不應報錯
canvas.yview_moveto(0); ed.update()

# 展開滑鼠命令：自動捲到該分類頂部，分類按鈕隨內容捲動
ed._accordions[1]["toggle"]()
ed.update_idletasks(); ed.update()
holder = ed._accordions[1]["holder"]
dy = holder.winfo_rooty() - canvas.winfo_rooty()
check("展開自動捲到分類頂部", -5 <= dy <= 40, "dy=%s" % dy)
mapped_sb("展開滑鼠後捲軸mapped", sb, min_w=12)
shot(ed, "audit16_scroll.png")
# 捲動後狀態：滾輪數格，內容位移 + thumb 位置改變
_top = canvas.yview()[0]
for _ in range(6):
    wheel(ed._accordions[1]["header"])
check("滾輪捲動後內容位移", canvas.yview()[0] > _top + 0.05,
      "%s->%s" % (_top, canvas.yview()))
check("捲動後thumb位置改變", sb.get()[0] > _top + 0.05, str(sb.get()))
shot(ed, "audit16_scroll_moved.png")

# 收合全部：scrollregion 還原、yview 夾回、捲軸仍 mapped
ed._accordions[0]["toggle"]()
ed._accordions[1]["toggle"]()
ed.update_idletasks(); ed.update()
region_h = float(canvas.cget("scrollregion").split()[3])
check("收合後scrollregion=內容高",
      abs(region_h - ed._basic_inner.winfo_reqheight()) < 2,
      "region=%s req=%s" % (region_h, ed._basic_inner.winfo_reqheight()))
check("收合後yview夾回頂部", canvas.yview()[0] == 0.0, str(canvas.yview()))
mapped_sb("收合後捲軸仍mapped", sb, min_w=12)

# ================= 編輯器：其他區 =================
ed._cmd_notebook.select(1)
ed.update_idletasks(); ed.update()
mapped_sb("全部命令樹捲軸mapped", ed._cmd_tree_scroll)
check("全部命令樹橫捲軸mapped", ed._cmd_tree_xscroll.winfo_ismapped())
for row in ed._cmd_rows:
    row["open"] = True
ed._draw_command_tree(); ed.update()
before = ed.cmd_tree.yview()[0]
wheel(ed.cmd_tree)
check("全部命令樹滾輪可捲", ed.cmd_tree.yview()[0] > before)
shot(ed, "audit16A_allcommands.png")
ed._cmd_notebook.select(0); ed.update()

mapped_sb("右欄屬性捲軸mapped", ed._props_scroll)
mapped_sb("底部幫助捲軸mapped", ed._help_scroll)
mapped_sb("底部資訊捲軸mapped", ed._info_scroll)
# 變數樹（底部第4頁）
ed._select_bottom(ed._var_tab)
for i in range(40):
    ed.var_tree.insert("", "end", text="Var%d" % i, values=(i,))
ed.update_idletasks(); ed.update()
mapped_sb("變數樹捲軸mapped", ed._var_scroll)
before = ed.var_tree.yview()[0]
wheel(ed.var_tree)
check("變數樹滾輪可捲", ed.var_tree.yview()[0] > before)
ed._select_bottom(ed._help_tab); ed.update()
check("普通視圖橫捲軸mapped", ed._normal_xscroll.winfo_ismapped())

# 普通/原始視圖 + 行號欄滾輪
ed._switch_view("normal"); ed.update_idletasks(); ed.update()
mapped_sb("普通視圖捲軸mapped", ed._normal_scroll)
ed.normal.yview_moveto(0); ed.update()
wheel(ed.normal_gutter)
check("普通視圖行號欄滾輪可捲", ed.normal.yview()[0] > 0,
      str(ed.normal.yview()))
ed._switch_view("raw"); ed.update_idletasks(); ed.update()
mapped_sb("原始視圖捲軸mapped", ed._yscroll)
check("原始視圖橫捲軸mapped", ed._code_xscroll.winfo_ismapped())
ed.code.yview_moveto(0); ed.update()
wheel(ed.gutter)
check("原始視圖行號欄滾輪可捲", ed.code.yview()[0] > 0,
      str(ed.code.yview()))
# 側邊 icon 欄 Windows 滾輪
ed._side_canvas.yview_moveto(0); ed.update()
btn = list(ed._side_buttons.values())[0]
wheel(btn)
check("側邊icon欄MouseWheel可捲", ed._side_canvas.yview()[0] > 0,
      str(ed._side_canvas.yview()))
# 屬性表單面板
ed._switch_left("props"); ed.update_idletasks(); ed.update()
mapped_sb("屬性表單捲軸mapped", ed._props_form_scroll)
ed._switch_left("script"); ed.update()
# 附件
ed._switch_left("attach"); ed.update_idletasks(); ed.update()
mapped_sb("附件清單捲軸mapped", ed._attach_scroll)
shot(ed, "audit16A_attach.png")
ed._switch_left("script"); ed.update()
ed.withdraw()

# ================= 設計器 =================
win = tk.Toplevel(root)
win.geometry("1100x520+0+0")
panel = DesignerPanel(win, QScript(general={"Description": "t"},
                                   script="Delay 1\n"))
panel.pack(fill="both", expand=True)
win.update_idletasks(); win.update()
# 工具箱：小高度溢出 -> 捲軸出現、滾輪可捲
check("設計器工具箱捲軸溢出時mapped",
      panel._tool_scroll.winfo_ismapped(),
      "canvas h=%s inner req=%s" % (panel._tool_canvas.winfo_height(),
                                    panel._tool_inner.winfo_reqheight()))
panel._tool_canvas.yview_moveto(0); win.update()
wheel(list(panel._tool_buttons.values())[1])
check("設計器工具箱滾輪可捲", panel._tool_canvas.yview()[0] > 0,
      str(panel._tool_canvas.yview()))
# 屬性：加控件使欄位溢出
panel._add_control("combo", 20, 20)
win.update_idletasks(); win.update()
check("設計器屬性捲軸mapped", panel._prop_scroll.winfo_ismapped(),
      "canvas h=%s grid req=%s" % (panel._prop_canvas.winfo_height(),
                                   panel._prop_grid.winfo_reqheight()))
panel._prop_canvas.yview_moveto(0); win.update()
child = panel._prop_grid.winfo_children()[1]
wheel(child)
check("設計器屬性滾輪(子控件)可捲", panel._prop_canvas.yview()[0] > 0,
      str(panel._prop_canvas.yview()))
mapped_sb("設計器幫助捲軸mapped", panel._help_scroll)
shot(win, "audit16A_designer.png")
win.withdraw()

# ================= 抓抓 / 小精靈 =================
pk = PickerWindow(root, None)
pk.update_idletasks(); pk.update()
mapped_sb("抓抓坐標清單捲軸mapped", pk._points_scroll)
for i in range(25):
    pk.points_list.insert("", "end", values=("(%d,%d)" % (i, i),
                                             "000000", "F%d" % i))
pk.update()
before = pk.points_list.yview()[0]
wheel(pk.points_list)
check("抓抓坐標清單滾輪可捲", pk.points_list.yview()[0] > before)
shot(pk, "audit16A_picker.png")
pk.withdraw()
if getattr(pk, "_mag_win", None) is not None:
    pk._mag_win.withdraw()

pkg = PackageDialog(root, default_name="我的腳本1",
                    default_script=qs.path)
pkg.update_idletasks(); pkg.update()
mapped_sb("小精靈腳本清單捲軸mapped", pkg._elf_scroll)
mapped_sb("小精靈說明捲軸mapped", pkg._desc_scroll)
for i in range(20):
    pkg.scripts_list.insert("", "end", values=(i, "C:/s%d.Q" % i))
pkg.update()
before = pkg.scripts_list.yview()[0]
wheel(pkg.scripts_list)
check("小精靈腳本清單滾輪可捲", pkg.scripts_list.yview()[0] > before)
# 更多設置頁滾輪
for w in pkg.winfo_children():
    if w.winfo_class() == "TNotebook":
        w.select(1)
pkg.update_idletasks(); pkg.update()
pkg._more_canvas.yview_moveto(0); pkg.update()
entry = None
stack = [pkg._more_inner]
while stack:
    w = stack.pop()
    if w.winfo_class() == "TEntry":
        entry = w
        break
    stack.extend(w.winfo_children())
wheel(entry)
check("小精靈更多設置滾輪(子控件)可捲", pkg._more_canvas.yview()[0] > 0,
      str(pkg._more_canvas.yview()))
shot(pkg, "audit16A_elf.png")
pkg.grab_release()
pkg.withdraw()

root.destroy()
print("PASS %d FAIL %d" % (PASS[0], len(FAIL)))
for item in FAIL:
    print("FAIL", item)
sys.exit(1 if FAIL else 0)
