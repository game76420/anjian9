# -*- coding: utf-8 -*-
"""Step14 工人J 編輯器對齊測試（video6 12.1s + video7 18.9s）。
執行: xvfb-run -a -s "-screen 0 1600x1100x24" python3 test_audit14J.py
截圖: 截圖/audit14J_editor.png（1280x900 同 video6 尺寸）、
 audit14J_tabs.png（多分頁）、audit14J_forms.png（鍵盤+滑鼠展開）、
 audit14J_side_by_side.png（上原版 f_001、下本版）。
"""
import os, sys, tempfile
import tkinter as tk
from tkinter import ttk
BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE); os.chdir(BASE)
SHOT = os.path.join(BASE, "截圖"); os.makedirs(SHOT, exist_ok=True)
PASS, FAIL = [], []
def check(n, c, d=""):
    (PASS if c else FAIL).append(n)
    print("%s %s %s" % ("PASS" if c else "FAIL", n, d))
def shot(win, name):
    win.update_idletasks(); win.update()
    from PIL import ImageGrab
    x, y = win.winfo_rootx(), win.winfo_rooty()
    w, h = win.winfo_width(), win.winfo_height()
    img = ImageGrab.grab(bbox=(x, y, x + w, y + h))
    img.save(os.path.join(SHOT, name)); print("SHOT", name, img.size)
    return img

tmp = tempfile.mkdtemp(prefix="audit14j_")
import qm_editor as E
E.CONFIG_PATH = os.path.join(tmp, "qmacro_py.ini")
from qm_script import new_script
code = ("Delay 200\nMoveTo 282,230\nLeftClick 1\nDelay 200\n"
        "MoveTo 358,230\nLeftClick 1\nDelay 200\nKeyPress \"F5\",1\n"
        "Delay 200\nKeyPress \"Enter\",1\nDelay 1500\n")
qs = new_script("我的腳本1", code)
qs.path = os.path.join(BASE, "QMScript", "我的腳本1.Q")
qs.repeat = {"Type": "1", "Number": "1"}
root = tk.Tk(); root.withdraw()
try: ttk.Style(root).theme_use("clam")
except tk.TclError: pass
ed = E.EditorWindow(root, qs)
ed.geometry("1280x900+0+0"); root.update()

check("geometry 1280x900", (ed.winfo_width(), ed.winfo_height()) == (1280, 900),
      str((ed.winfo_width(), ed.winfo_height())))
check("header title", ed._header_title.cget("text") == "按鍵精靈 - 我的腳本1",
      ed._header_title.cget("text"))
check("toolbar 12 buttons", len(ed._toolbar_buttons) == 12,
      str(list(ed._toolbar_buttons)))
check("arrows only open/save/publish",
      [k for k, b in ed._toolbar_buttons.items()
       if hasattr(b, "arrow_label")] == ["open", "save", "publish"])
check("status hidden", not ed.status.winfo_ismapped())
check("rail selected #addfff",
      ed._rail_buttons["script"].cget("bg") == "#addfff",
      ed._rail_buttons["script"].cget("bg"))
check("accordions 6 collapsed",
      len(ed._accordions) == 6 and
      all(not a["state"]["open"] for a in ed._accordions),
      str([a["title"] for a in ed._accordions]))
check("normal view default", ed._view_mode == "normal")
normal = ed.normal.get("1.0", "end-1c")
for line in ("延時 200 毫秒", "〈滑鼠〉移動到 (282, 230)",
             "〈滑鼠〉左鍵單擊, 1次", "〈鍵盤〉按 F5 鍵, 1次",
             '〈鍵盤〉按 "Enter" 鍵, 1次', "延時 1500 毫秒"):
    check("normal line %s" % line, line in normal)
check("normal blue tag",
      ed.normal.tag_cget("mouse", "foreground") == "#2ea3e0",
      ed.normal.tag_cget("mouse", "foreground"))
props = {k: v for _g, rows in ed._prop_rows() for k, _l, v in rows}
check("props values", props.get("desc") == "我的腳本1" and
      props.get("filename") == "我的腳本1.Q" and
      props.get("begin") == "F10" and props.get("pause") == "" and
      props.get("stop") == "F12" and props.get("stopall") == "F12" and
      props.get("repeat") == "循環到按中止鍵為止" and
      props.get("runonce") == "是" and props.get("autorun") == "否" and
      props.get("setupui") == "沒有設置界面", str(props))
tabs = [ed._bottom_notebook.tab(t, "text")
        for t in ed._bottom_notebook.tabs()]
check("bottom tabs help/info only", tabs == ["幫助", "腳本資訊"], str(tabs))
check("bottom title info", ed._bottom_title.cget("text") == "腳本資訊")
check("syntax ok text",
      ed.info_text.get("1.0", "end-1c") == "您的腳本已經順利通過語法檢查")
check("debug bar hidden", not ed._debug_bar.winfo_ismapped())
check("help tips", "小技巧" in ed.help_text.get("1.0", "end-1c") and
      "智慧糾錯" in ed.help_text.get("1.0", "end-1c"))
check("help dismiss red link",
      ed._help_dismiss_label.cget("fg") == "#ff0000" and
      ed._help_dismiss_label.cget("text") == "[我知道了，以後不必提示]")
check("tab bar hidden single", not ed._tab_bar.winfo_ismapped())
# video7 表單預設顯示（抓點預設值顯示但未抓取不可插入）
check("ms point preset display", ed._ms_point.get() == "P1：X=358 Y=230",
      ed._ms_point.get())
before = ed.get_code(); ed._insert_moveto()
check("ms point preset not inserted", ed.get_code() == before)
check("ctl point/color preset",
      ed._ctl_point.get() == "P1：X=358 Y=230" and
      ed._ctl_color_var.get() == "P1：F2F2F2",
      ed._ctl_point.get() + "/" + ed._ctl_color_var.get())
ed._insert_ifcolor()
check("ctl preset not inserted", ed.get_code() == before)
check("kb defaults", ed._kb_type.get() == "按鍵" and
      ed._kb_count.get() == "1" and ed._kb_combo.get() == "無")
check("mouse defaults", ed._ms_action.get() == "左鍵單擊" and
      ed._ms_dx.get() == "0" and ed._ms_dy.get() == "0" and
      ed._ms_wheel_dir.get() == "向上" and ed._ms_wheel.get() == "1" and
      ed._ms_shape_var.get() == "var")
check("other defaults", ed._oth_delay_unit.get() == "秒" and
      ed._oth_delay.get() == "1" and ed._oth_app.get() == '"notepad.exe"' and
      ed._oth_uv_var.get() == "Var1" and ed._oth_sim.get() == "普通模擬")
img = shot(ed, "audit14J_editor.png")
check("shot editor 1280x900", img.size == (1280, 900), str(img.size))

# 多分頁：新建遞增（QMScript 有我的腳本1，下一號>=2 且不重用）
ed.new_script_action(); root.update()
check("new tab opens", len(ed._tabs) == 2 and ed._tab_index == 1)
check("tab bar shown", ed._tab_bar.winfo_height() >= 20,
      str(ed._tab_bar.winfo_height()))
check("new tab empty+help", ed.get_code().strip() == "" and
      ed._bottom_title.cget("text") == "幫助")
n1 = ed.qscript.description
ed.new_script_action(); root.update()
check("new tab increments", ed.qscript.description != n1 and
      int(ed.qscript.description.replace("我的腳本", "")) >
      int(n1.replace("我的腳本", "")), "%s->%s" % (n1, ed.qscript.description))
shot(ed, "audit14J_tabs.png")
ed.close_tab(); root.update()
check("close tab back", len(ed._tabs) == 2)
ed.close_tab(); root.update()
check("close to single hides bar", len(ed._tabs) == 1 and
      not ed._tab_bar.winfo_ismapped())
check("back to script1 info", ed._bottom_title.cget("text") == "腳本資訊")

# 手風琴展開：鍵盤+滑鼠同時展開（video7 f011），箭頭狀態
ed._accordions[0]["toggle"](); ed._accordions[1]["toggle"](); root.update()
check("accordion multi-open",
      ed._accordions[0]["state"]["open"] and ed._accordions[1]["state"]["open"]
      and not ed._accordions[2]["state"]["open"])
shot(ed, "audit14J_forms.png")
ed._accordions[0]["toggle"](); ed._accordions[1]["toggle"](); root.update()

# 底部收合/重開、幫助分頁
ed._select_bottom(ed._help_tab); root.update()
check("help tab title", ed._bottom_title.cget("text") == "幫助")
shot(ed, "audit14J_help.png")
ed._close_bottom(); root.update()
check("bottom collapsed", ed._bottom_collapsed and
      not ed._bottom_notebook.winfo_ismapped())
ed._open_bottom(); root.update()
check("bottom reopened", ed._bottom_notebook.winfo_ismapped())
ed._select_bottom(ed._info_tab); root.update()

# 並排對照：上原版 video6 f_001、下本版
from PIL import Image
orig_path = os.path.join(BASE, "..", "evidence", "ui_ref",
                         "video6_frames", "f_001.png")
if os.path.isfile(orig_path):
    orig = Image.open(orig_path).convert("RGB").resize((1280, 900))
    mine = Image.open(os.path.join(SHOT, "audit14J_editor.png"))
    both = Image.new("RGB", (1280, 1800), "white")
    both.paste(orig, (0, 0)); both.paste(mine, (0, 900))
    both.save(os.path.join(SHOT, "audit14J_side_by_side.png"))
    check("side by side", both.size == (1280, 1800))
ed.destroy(); root.destroy()
print("PASS %d FAIL %d" % (len(PASS), len(FAIL)))
sys.exit(1 if FAIL else 0)
