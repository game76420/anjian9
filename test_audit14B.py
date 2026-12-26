# -*- coding: utf-8 -*-
"""Step14 工人B 稽核測試：lib/*.qml 47 函數目錄、plugin/*.ini 順序/參數/預設。
證據：evidence/original/QuickMacroPortable/{lib/*.qml,plugin/*.ini}。
執行：python3 test_audit14B.py（全過 exit 0）"""
import os
import re
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import qm_commands as qc
import qm_plugins as qp

PASS = [0]
FAIL = []


def check(name, cond, extra=""):
    if cond:
        PASS[0] += 1
    else:
        FAIL.append("%s %s" % (name, extra))


class Ref:
    def __init__(self, value=None):
        self.value = value


def refs(*vals):
    return [Ref(v) for v in vals]


class FakeBackend:
    is_windows = False

    def __init__(self):
        self.pixels = {}          # (x,y)->(r,g,b)
        self.actions = []

    def capture_region(self, x1, y1, x2, y2):
        if x2 < x1:
            x1, x2 = x2, x1
        if y2 < y1:
            y1, y2 = y2, y1
        w, h = x2 - x1 + 1, y2 - y1 + 1
        buf = bytearray(w * h * 3)
        for (px, py), (r, g, b) in self.pixels.items():
            if x1 <= px <= x2 and y1 <= py <= y2:
                i = ((py - y1) * w + (px - x1)) * 3
                buf[i], buf[i + 1], buf[i + 2] = b, g, r
        return w, h, bytes(buf)

    def get_pixel_color(self, x, y):
        r, g, b = self.pixels.get((x, y), (0, 0, 0))
        return "%02X%02X%02X" % (b, g, r)

    def beep(self, freq, ms):
        self.actions.append(("beep", freq, ms))
        return 1


class FakeEngine:
    def __init__(self, base_dir=""):
        self.backend = FakeBackend()
        self.base_dir = base_dir
        self.traces = []

    def trace(self, text):
        self.traces.append(str(text))


def find_node(nodes, desc):
    for n in nodes:
        if n["desc"] == desc:
            return n
        r = find_node(n.get("children") or [], desc)
        if r is not None:
            return r
    return None


# ---- 1. lib 目錄：10 庫 47 函數，名稱/參數/順序照 qml 宣告 ----
check("lib 庫數", len(qc.BUILTIN_LIB_FUNCTIONS) == 10)
check("lib 函數總數", sum(len(f) for _, _, f in qc.BUILTIN_LIB_FUNCTIONS) == 47)
counts = {name: len(f) for name, _, f in qc.BUILTIN_LIB_FUNCTIONS}
check("lib 各庫函數數", counts == {"API": 6, "圖像": 2, "文件": 7, "測試": 5,
      "窗口": 2, "算法": 13, "系統": 1, "網游": 4, "網絡": 4, "鍵盤": 3}, str(counts))
cmds = dict(qc.builtin_lib_commands())
check("lib Function 賦值插入",
      cmds["API.查找窗口句柄"] == "變量名=Lib.API.查找窗口句柄(窗口類名,窗口標題)")
check("lib Sub Call 插入",
      cmds["鍵盤.鍵盤組合鍵"] == "Call Lib.鍵盤.鍵盤組合鍵(鍵盤碼,模擬方式)")
check("lib 無參數 Function",
      cmds["網絡.獲得外網IP地址"] == "變量名=Lib.網絡.獲得外網IP地址()")
check("lib 參數順序 文件.替換",
      cmds["文件.替換指定行文本內容"] ==
      "Call Lib.文件.替換指定行文本內容(文本路徑,文本內容,行數)")
check("lib 算法13 首尾", cmds["算法.結構數組排序"].startswith("變量名=Lib.算法.結構數組排序(數組,返回類型)")
      and "角度計算(中心點x坐標,中心點y坐標,移動點x坐標,移動點y坐標)" in cmds["算法.角度計算"])
my_lib = find_node(qc.COMMAND_TREE, "我的命令庫")
check("我的命令庫節點補齊", my_lib is not None and len(my_lib["children"]) == 10
      and sum(len(c["children"]) for c in my_lib["children"]) == 47)

# ---- 2. 插件命令樹順序/分類名照 ini（PLUGIN_UI） ----
plug = find_node(qc.COMMAND_TREE, "插件命令")
ui_order = {p: [m[0] for m in ms] for p, c, i, ms in qp.PLUGIN_UI}
tree_order = {c["desc"].split()[0]: [x["desc"] for x in c["children"]]
              for c in plug["children"]}
check("插件樹方法順序=ini", tree_order == ui_order,
      str({k: (tree_order.get(k), v) for k, v in ui_order.items()
           if tree_order.get(k) != v}))
check("插件樹無 RGBToColor", "RGBToColor" not in tree_order["Color"])
cat_descs = [c["desc"] for c in plug["children"]]
check("分類名 Memory", "Memory 內存/進程插件" in cat_descs)
check("分類名 GetSysInfo",
      "GetSysInfo 獲取系統信息(兼容老版本，不推薦使用)" in cat_descs)
check("分類名 BkgndColor",
      "BkgndColor 後台取色找色(兼容老版本，不推薦使用)" in cat_descs)
inserts = {}
for c in plug["children"]:
    for x in c["children"]:
        inserts[(c["desc"].split()[0], x["desc"])] = x["insert"]
check("樹插入 DeleteFolder 目標文件",
      inserts[("File", "DeleteFolder")] == 'Call Plugin.File.DeleteFolder("目標文件")')
check("樹插入 GetFileLength 文本內容",
      inserts[("File", "GetFileLength")] == '變量名=Plugin.File.GetFileLength("文本內容")')
check("樹插入 SetAttrib 合法預設",
      inserts[("File", "SetAttrib")] == 'Call Plugin.File.SetAttrib("目標文件","讀")')
check("樹插入 Top 0置頂", inserts[("Window", "Top")] == "Call Plugin.Window.Top(窗口句柄,0)")
check("樹插入 Refresh 0正常", inserts[("Web", "Refresh")] == "Call Plugin.Web.Refresh(0)")

# ---- 3. PLUGIN_UI 插入格式合法（無 < > / 、說明字元） ----
bad = []
for m in qp.plugin_ui_methods():
    params = m["insert"][m["insert"].find("(") + 1:m["insert"].rfind(")")]
    params = re.sub(r'"[^"]*"', '""', params)
    if re.search(r"[<>/、]", params):
        bad.append(m["insert"])
check("PLUGIN_UI 插入無非法字元", not bad, str(bad))
ui = {(m["plugin"], m["method"]): m for m in qp.plugin_ui_methods()}
check("PLUGIN_UI GetRGB 插入", ui[("Color", "GetRGB")]["insert"] ==
      "返回值=Plugin.Color.GetRGB(R,G,B)")
check("PLUGIN_UI ExitOS 不預設註銷",
      ui[("Sys", "ExitOS")]["insert"] == "Call Plugin.Sys.ExitOS(模式)")
check("PLUGIN_UI Window CloseEx 完全關閉/順序",
      ui[("Window", "CloseEx")]["name"] == "完全關閉窗口"
      and [m["method"] for m in qp.plugin_ui_methods("Window")].index("CloseEx")
      > [m["method"] for m in qp.plugin_ui_methods("Window")].index("SendKeyUp"))
check("PLUGIN_UI FindMutiColor 說明左上往右下",
      "左上往右下" in ui[("Color", "FindMutiColor")]["desc"])

# ---- 4. 實作：區域反向座標、相似度夾值/預設 ----
eng = FakeEngine()
eng.backend.pixels[(5, 5)] = (255, 0, 0)
check("Color.FindColor 反向區域座標",
      qp.call_plugin(eng, "Color", "FindColor", refs(10, 10, 0, 0, "0000FF")) == "5|5")
check("ColorEx.FindColor 反向區域座標",
      qp.call_plugin(eng, "ColorEx", "FindColor",
                     refs(10, 10, 0, 0, "0000FF", 1, 0)) == "5|5")
check("相似度 90 夾為 1 精確",
      qp.call_plugin(eng, "Color", "CountColor",
                     refs(0, 0, 10, 10, "0000FF", 90)) == 1)
eng.backend.pixels[(6, 5)] = (240, 10, 10)
check("CountColor 省略相似度預設0.9推定",
      qp.call_plugin(eng, "Color", "CountColor",
                     refs(0, 0, 10, 10, "0000FF")) == 2)
check("GetRGB 分量夾值",
      qp.call_plugin(eng, "Color", "GetRGB", refs(300, -5, 0)) == "0000FF")
check("GetPixelColor 模式0",
      qp.call_plugin(eng, "Color", "GetPixelColor", refs(5, 5, 0)) == "0000FF")
qp.call_plugin(eng, "Color", "GetPixelColor", refs(5, 5, 9))
check("GetPixelColor 未知模式降級提示",
      any("模式 9" in t for t in eng.traces), str(eng.traces))

# ---- 5. ColorEx 快照：PrintScreen 下標/Free/找色用快照 ----
eng2 = FakeEngine()
eng2.backend.pixels[(3, 3)] = (255, 0, 0)
idx1 = qp.call_plugin(eng2, "ColorEx", "PrintScreen", refs(0, 0, 10, 10))
eng2.backend.pixels.clear()
eng2.backend.pixels[(8, 8)] = (255, 0, 0)
check("ColorEx 快照找色不受即時畫面影響",
      qp.call_plugin(eng2, "ColorEx", "FindColor",
                     refs(0, 0, 10, 10, "0000FF", 1, 0)) == "3|3")
idx2 = qp.call_plugin(eng2, "ColorEx", "PrintScreen", refs(0, 0, 10, 10))
check("ColorEx 圖片下標遞增", (idx1, idx2) == (1, 2), "%s %s" % (idx1, idx2))
qp.call_plugin(eng2, "ColorEx", "Free", refs(idx2))
check("ColorEx Free 後即時找色",
      qp.call_plugin(eng2, "ColorEx", "FindColor",
                     refs(0, 0, 10, 10, "0000FF", 1, 0)) == "8|8")

# ---- 6. File：WriteFileEx 句柄變體、WriteLine 行尾、WriteINI 去重 ----
with tempfile.TemporaryDirectory() as td:
    eng3 = FakeEngine(td)
    path = os.path.join(td, "a.txt")
    fid = qp.call_plugin(eng3, "File", "OpenFile", refs(path))
    qp.call_plugin(eng3, "File", "WriteFileEx", refs(fid, "句柄寫入"))
    qp.call_plugin(eng3, "File", "CloseFile", refs(fid))
    check("WriteFileEx 句柄變體不建數字檔",
          open(path, "rb").read().decode("big5").strip() == "句柄寫入"
          and not os.path.exists(os.path.join(td, str(fid))))
    path = os.path.join(td, "b.txt")
    fid = qp.call_plugin(eng3, "File", "OpenFile", refs(path))
    qp.call_plugin(eng3, "File", "WriteLine", refs(fid, "一行\r\n"))
    qp.call_plugin(eng3, "File", "CloseFile", refs(fid))
    check("WriteLine 已帶行尾不重複",
          open(path, "rb").read() == "一行\r\n".encode("big5"))
    ini = os.path.join(td, "c.ini")
    open(ini, "wb").write("[S]\r\nK=old1\r\nK=old2\r\n".encode("big5"))
    qp.call_plugin(eng3, "File", "WriteINI", refs("S", "K", "new", ini))
    text = open(ini, "rb").read().decode("big5")
    check("WriteINI 重複鍵去重", text.count("K=") == 1 and "K=new" in text, text)
    check("ReadINI 讀新值",
          qp.call_plugin(eng3, "File", "ReadINI", refs("S", "K", ini)) == "new")

# ---- 7. Office 路徑參數變體（全面測試.Q） ----
with tempfile.TemporaryDirectory() as td:
    eng4 = FakeEngine(td)
    csv_path = os.path.join(td, "book.csv")
    qp.call_plugin(eng4, "Office", "WriteXls", refs(1, 1, 1, "內容", csv_path))
    check("Office WriteXls 路徑參數",
          qp.call_plugin(eng4, "Office", "ReadXls",
                         refs(1, 1, 1, csv_path)) == "內容")
    qp.call_plugin(eng4, "Office", "CloseXls", refs())
    check("Office CloseXls 存檔", os.path.isfile(csv_path))

# ---- 8. Memory 步長/Media 值域 ----
try:
    qp.call_plugin(FakeEngine(), "Memory", "Find8Bit", refs(0, 1, 0, 100, 0))
    check("Memory 步長0報錯", False)
except qp.PluginError as e:
    check("Memory 步長0報錯", "移動步長" in str(e), str(e))
try:
    qp.call_plugin(FakeEngine(), "Media", "Vol", refs(101))
    check("Media.Vol 超值域報錯", False)
except qp.PluginError as e:
    check("Media.Vol 超值域報錯", "0~100" in str(e), str(e))
eng5 = FakeEngine()
qp.call_plugin(eng5, "Media", "Beep", refs())
check("Media.Beep 推定預設", eng5.backend.actions == [("beep", 800, 200)],
      str(eng5.backend.actions))

print("PASS %d FAIL %d" % (PASS[0], len(FAIL)))
for f in FAIL:
    print("FAIL:", f)
sys.exit(1 if FAIL else 0)
