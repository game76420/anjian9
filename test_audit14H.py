# -*- coding: utf-8 -*-
"""Step14 工人H：設計器逐控件預設/屬性欄（video5 f002-f063）。
執行：xvfb-run -a python3 test_audit14H.py
"""
import os
import sys
import tkinter as tk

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


import qm_designer as D


class QS:
    def __init__(self):
        self.script = ""
        self.setupui = {}


root = tk.Tk()
root.geometry("1280x900")
panel = D.DesignerPanel(root, QS())
panel.pack(fill="both", expand=True)
root.update()

# 工具箱 17 項（指針+16）順序照 STRING 62258
check("工具箱17項", len(panel._tool_buttons) == 17
      and list(panel._tool_buttons)[1:] == list(D.CONTROL_TYPES))

# 逐控件建立預設（名稱/標題遞增）
expect_text = {"label": "標籤1", "input": "輸入框1", "button": "按鈕1",
               "radio": "單選框1", "check": "多選框1", "group": "組合框1",
               "container": "容器1"}
for ctype in D.CONTROL_TYPES:
    panel._add_control(ctype, 10, 10)
root.update()
by_type = {c["type"]: c for c in panel.design["controls"]}
for ctype, text in expect_text.items():
    check("%s 標題%s" % (ctype, text), by_type[ctype]["text"] == text)
check("tab 選項頁1/2", by_type["tab"]["options"] == ["選項頁1", "選項頁2"])
check("list list1", by_type["list"]["options"] == ["list1"])
check("combo 空清單初始-1", by_type["combo"]["options"] == []
      and by_type["combo"]["props"]["initial"] == "-1")
check("hotkey 無", by_type["hotkey"]["value"] == "無")
check("slider 10/0/0/1/水準", by_type["slider"]["props"] == {
    "max": "10", "min": "0", "pos": "0", "freq": "1", "direction": "水準"})
check("timer 間隔0", by_type["timer"]["props"]["interval"] == "0")
check("browse 0-文件/所有檔", by_type["browse"]["props"]["browse_style"]
      == "0-文件" and by_type["browse"]["props"]["filter"] == "所有檔|*.*")
check("container 1-框架", by_type["container"]["props"]["browse_style"]
      == "1-框架")
check("label 其他欄", by_type["label"]["props"]["fg"] == "000000"
      and by_type["label"]["props"]["bgstyle"] == "1-不透明"
      and by_type["label"]["props"]["autosize"] == "否")
check("input 白底/對齊/密碼/多行", by_type["input"]["props"]["bg"] == "FFFFFF"
      and by_type["input"]["props"]["align"] == "0-左對齊")
check("radio/check 選中否", by_type["radio"]["props"]["checked"] == "否"
      and by_type["check"]["props"]["checked"] == "否")
check("字體 MS Sans Serif(8)",
      by_type["button"]["props"]["font"] == "MS Sans Serif(8)")

# 編號遞增第二個標籤
panel._add_control("label", 10, 60)
check("Label2 標籤2", panel.design["controls"][-1]["name"] == "Label2"
      and panel.design["controls"][-1]["text"] == "標籤2")
panel._delete_selected()

# 屬性樹分組/欄位逐型
def layout_keys(ctype):
    return [(sec, [k for k, _l, _kind in fields])
            for sec, fields in D.prop_layout(ctype)]


check("Form 屬性樹", layout_keys("form") == [
    ("基本", ["name", "visible", "enabled"]),
    ("位置", ["x", "y", "w", "h"]), ("其他", ["bg"])])
check("Timer 無顯示/寬高", layout_keys("timer")[0][1] == ["name", "enabled"]
      and layout_keys("timer")[1][1] == ["x", "y", "order"])
check("Tab 選項區", ("選項", ["page_name", "page_index", "page_count",
                              "custom"]) in layout_keys("tab"))
check("Picture 無其他區", len(layout_keys("picture")) == 2)
check("位置含顯示順序", "order" in layout_keys("label")[1][1])

# 選取控件屬性欄同步＋事件列文字
idx = [c["type"] for c in panel.design["controls"]].index("group")
panel._selected = idx
panel._selected_set = {idx}
panel._props_sig = None
panel._redraw()
root.update()
check("GroupBox 無事件列", "沒有可回應的事件" in panel._event_btn.cget("text")
      and str(panel._event_btn.cget("state")) == "disabled")
check("屬性欄 fg/bg/font", panel._prop_vars["fg"].get() == "000000"
      and panel._prop_vars["order"].get() == str(idx + 1))
idx = [c["type"] for c in panel.design["controls"]].index("button")
panel._selected = idx
panel._selected_set = {idx}
panel._props_sig = None
panel._redraw()
root.update()
check("Button 有事件列", "點擊這裡選擇控件的回應事件"
      in panel._event_btn.cget("text"))

# 屬性編輯寫回：選中/顯示順序/選項頁數
idx = [c["type"] for c in panel.design["controls"]].index("check")
panel._selected = idx
panel._selected_set = {idx}
panel._props_sig = None
panel._redraw()
panel._prop_vars["checked"].set("是")
panel._props_changed()
check("check 選中寫回 props",
      panel.design["controls"][idx]["props"]["checked"] == "是")
panel._prop_vars["order"].set("1")
panel._props_changed()
check("顯示順序重排", panel.design["controls"][0]["type"] == "check"
      and panel._selected == 0)
idx = [c["type"] for c in panel.design["controls"]].index("tab")
panel._selected = idx
panel._selected_set = {idx}
panel._props_sig = None
panel._redraw()
panel._prop_vars["page_count"].set("3")
panel._prop_vars["page_name"].set("首頁")
panel._props_changed()
check("tab 頁數3/頁名", panel.design["controls"][idx]["options"]
      == ["首頁", "選項頁2", "選項頁3"])

# 拖拉建立：選工具十字游標、拖放定大小
panel.set_design({"title": "腳本設置", "width": 605, "height": 246,
                  "controls": []})
panel._pick_tool("button")
check("十字游標", str(panel.canvas.cget("cursor")) == "crosshair")


class Ev:
    def __init__(self, x, y):
        self.x, self.y, self.state = x, y, 0


panel._canvas_click(Ev(panel._OX + 30, panel._OY + 20))
panel._canvas_drag(Ev(panel._OX + 130, panel._OY + 60))
panel._canvas_release()
c = panel.design["controls"][0]
check("拖拉建立 100x40", (c["x"], c["y"], c["w"], c["h"]) == (30, 20, 100, 40))
check("建立後游標還原", str(panel.canvas.cget("cursor")) == "")
# 8 控點：西北角縮放
check("8控點", len(panel._handle_points(c)) == 8
      and panel._handle_at(c, 30, 20) == "nw"
      and panel._handle_at(c, 80, 20) == "n")
panel._canvas_click(Ev(panel._OX + 30, panel._OY + 20))
panel._canvas_drag(Ev(panel._OX + 10, panel._OY + 10))
panel._canvas_release()
check("西北控點縮放", (c["x"], c["y"], c["w"], c["h"]) == (10, 10, 120, 50))
# 點放（不拖）預設大小
panel._pick_tool("label")
panel._canvas_click(Ev(panel._OX + 200, panel._OY + 100))
panel._canvas_release()
check("點放預設大小", panel.design["controls"][-1]["w"]
      == D.CONTROL_TYPES["label"][1])

# 幫助標題逐型
for ctype, zh in (("group", "下拉式列表方塊"), ("combo", "下拉清單"),
                  ("list", "清單方塊"), ("check", "多選框")):
    panel._update_help(ctype)
    body = panel._help_text.get("1.0", "end")
    check("幫助 %s %s" % (ctype, zh), zh in body
          and "屬性1，名稱（Name）" in body)
panel._update_help("check")
check("幫助 Checkbox 拼法", "Checkbox" in panel._help_text.get("1.0", "end"))

# props 往返保存
qs = QS()
D.apply_design(qs, panel.get_design())
back = D.parse_design(qs)
check("props 往返", back["controls"][0]["props"].get("font")
      == "MS Sans Serif(8)")

# 運行表單套用 slider 範圍/check 選中/combo 初始
qs2 = QS()
D.apply_design(qs2, {"title": "t", "width": 400, "height": 200, "controls": [
    {"type": "slider", "name": "Slider1", "text": "", "value": "0",
     "options": [], "x": 10, "y": 10, "w": 160, "h": 24,
     "props": D.default_props("slider")},
    {"type": "check", "name": "CheckBox1", "text": "多選框1", "value": "",
     "options": [], "x": 10, "y": 50, "w": 120, "h": 24,
     "props": dict(D.default_props("check"), checked="是")},
    {"type": "combo", "name": "ComboBox1", "text": "", "value": "",
     "options": ["甲", "乙"], "x": 10, "y": 90, "w": 140, "h": 24,
     "props": dict(D.default_props("combo"), initial="1")}]})
form = D._SetupForm(root, qs2)
root.update()
vals = form._collect()
check("運行 slider 預設0", vals["Slider1"] == 0)
check("運行 check 選中", vals["CheckBox1"] == 1)
check("運行 combo 初始選項", vals["ComboBox1"] == "乙")
form.destroy()
panel.destroy()
root.destroy()
print("PASS %d / FAIL %d" % (PASS, FAIL))
sys.exit(1 if FAIL else 0)
