# -*- coding: utf-8 -*-
"""Step15B 各頁面佈局檢查測試。
證據：evidence/ui_ref 截圖/影片幀 + decompile DIALOG。
執行：xvfb-run -a python3 test_audit15B.py（無 DISPLAY 時只跑靜態檢查）"""
import io
import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
PASS = [0]
FAIL = []


def check(name, cond, extra=""):
    if cond:
        PASS[0] += 1
    else:
        FAIL.append("%s %s" % (name, extra))


def src(name):
    return io.open(os.path.join(BASE, name), encoding="utf-8").read()


main_src = src("按鍵精靈9.py")
tools_src = src("qm_tools.py")
editor_src = src("qm_editor.py")
for name, text, marks in (
        ("主視窗", main_src, ("_layout_banner", "cat_scroll", "xscroll",
                              "_prop_canvas", "rowheight=38",
                              "win.minsize(840, 600)")),
        ("工具", tools_src, ("win.withdraw()  # Step15B", "_rec_scroll",
                             "self.minsize(720, 620)", "_elf_scroll",
                             "_uv_canvas")),
        ("編輯器", editor_src, ("_apply_body_mins", "_side_canvas",
                                "_bottom_height", "stretch=True)  # Step15B"))):
    for mark in marks:
        check("%s 含 %s" % (name, mark), mark in text)
check("未改設計器標記", "Step15B" not in src("qm_designer.py"))

# Step15 chang：腳本分開不寫進代碼——grep 斷言無寫死範例清單/分類
for _ident in ("EXAMPLE_SCRIPTS", "EXAMPLE_CATEGORIES",
               "DEFAULT_CATEGORIES", "_OPEN_CATEGORIES"):
    for _f in ("按鍵精靈9.py", "qm_editor.py", "qm_tools.py",
               "qm_designer.py"):
        check("代碼無寫死 %s@%s" % (_ident, _f), _ident not in src(_f))
for _name in ("自動備份功能說明", "選擇條件結構演示", "顏色Color插件",
              "QQ消息發送器", "一鍵抓圖", "論壇發腳本的格式自動編排",
              "選中腳本點右鍵"):
    for _f in ("按鍵精靈9.py", "qm_editor.py", "qm_tools.py"):
        check("UI代碼無寫死範例名 %s@%s" % (_name, _f),
              _name not in src(_f))
check("學習中心無寫死演示路徑", "QMScript/" not in editor_src.split(
    "_LESSONS")[1].split("def open_learning")[0])
check("build.bat不打包QMScript",
      "QMScript" not in src("build.bat")
      and "image;image" in src("build.bat")
      and "lib;lib" in src("build.bat"))

if os.environ.get("DISPLAY"):
    import importlib.util
    import tkinter as tk
    from tkinter import ttk
    spec = importlib.util.spec_from_file_location(
        "qm_main15b", os.path.join(BASE, "按鍵精靈9.py"))
    qm_main = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(qm_main)
    from qm_script import QScript
    from qm_editor import EditorWindow
    from qm_tools import PickerWindow, PackageDialog
    root = tk.Tk()
    try:
        ttk.Style(root).theme_use("clam")
    except tk.TclError:
        pass
    mw = qm_main.MainWindow(root)
    root.geometry("920x600+0+0")
    root.update_idletasks(); root.update()
    last = mw._banner_tools[-1]
    check("主視窗920工具列不溢出",
          last.winfo_rootx() + last.winfo_width() <= root.winfo_rootx() + 920,
          str(last.winfo_rootx() + last.winfo_width()))
    check("主視窗分類捲軸存在", mw.category_tree.cget("yscrollcommand") != "")
    check("主視窗列表橫捲軸存在", mw.script_list.cget("xscrollcommand") != "")
    root.geometry("1280x800+0+0"); root.update()
    qs = QScript(general={"Description": "我的腳本1"},
                 script="Delay 200\nMoveTo 1, 2\n")
    qs.path = os.path.join(BASE, "QMScript", "我的腳本1.Q")
    ed = EditorWindow(root, qs)
    ed.geometry("1024x700+0+0"); ed.update_idletasks(); ed.update()
    check("編輯器1024右欄不被裁",
          ed._right_holder.winfo_rootx() + ed._right_holder.winfo_width()
          <= ed.winfo_rootx() + 1024 + 2,
          str(ed._right_holder.winfo_rootx()
              + ed._right_holder.winfo_width()))
    ed._switch_left("attach")
    ed.update_idletasks(); ed.update()
    check("附件1024預覽欄不被推出",
          ed._attach_preview_box.winfo_rootx()
          + ed._attach_preview_box.winfo_width()
          <= ed.winfo_rootx() + 1024 + 2,
          str(ed._attach_preview_box.winfo_rootx()
              + ed._attach_preview_box.winfo_width()))
    ed.withdraw()
    pk = PickerWindow(root, None)
    pk.update_idletasks(); pk.update()
    mag = pk._mag_win
    check("放大鏡不重疊抓抓主窗",
          mag.winfo_rootx() + mag.winfo_width() <= pk.winfo_rootx() + 2
          or mag.winfo_rootx() >= pk.winfo_rootx() + pk.winfo_width() - 2,
          "mag=%d+%d picker=%d+%d" % (mag.winfo_rootx(), mag.winfo_width(),
                                      pk.winfo_rootx(), pk.winfo_width()))
    pk._select_picker_page(4)
    pk.update_idletasks(); pk.update()
    check("句柄頁樹不溢出",
          pk.window_tree.winfo_rootx() + pk.window_tree.winfo_width()
          <= pk.winfo_rootx() + pk.winfo_width() + 2)
    pk.withdraw(); mag.withdraw()
    pkg = PackageDialog(root, default_name="我的腳本1",
                        default_script=qs.path)
    pkg.update_idletasks(); pkg.update()
    check("小精靈可縮放", pkg.resizable() == (1, 1), str(pkg.resizable()))
    pkg.withdraw()

    # ---- Step15：frozen/原始碼 QMScript 路徑邏輯 ----
    import shutil as _sh
    import tempfile
    _old_exe, _old_frozen = sys.executable, getattr(sys, "frozen", None)
    _old_mei = getattr(sys, "_MEIPASS", None)
    try:
        if hasattr(sys, "frozen"):
            del sys.frozen
        if hasattr(sys, "_MEIPASS"):
            del sys._MEIPASS
        check("原始碼QMScript在專案內",
              qm_main.default_script_dir()
              == os.path.join(BASE, "QMScript"))
        check("原始碼資源目錄=專案",
              qm_main.resource_base_dir() == BASE)
        with tempfile.TemporaryDirectory() as _tmp:
            _exe_dir = os.path.join(_tmp, "exe")
            _mei = os.path.join(_tmp, "mei")
            os.makedirs(_exe_dir); os.makedirs(_mei)
            sys.frozen = True
            sys._MEIPASS = _mei
            sys.executable = os.path.join(_exe_dir, "QM9.exe")
            check("frozen QMScript在exe旁",
                  qm_main.default_script_dir()
                  == os.path.join(_exe_dir, "QMScript"))
            check("frozen資源目錄=_MEIPASS",
                  qm_main.resource_base_dir() == _mei)
            _made = qm_main.ensure_script_dir()
            check("frozen自動建立exe旁QMScript",
                  os.path.isdir(_made)
                  and not _made.startswith(_mei))
            check("frozen空QMScript無假腳本",
                  os.listdir(_made) == [])
    finally:
        sys.executable = _old_exe
        if _old_frozen is None:
            if hasattr(sys, "frozen"):
                del sys.frozen
        else:
            sys.frozen = _old_frozen
        if _old_mei is None:
            if hasattr(sys, "_MEIPASS"):
                del sys._MEIPASS
        else:
            sys._MEIPASS = _old_mei

    # ---- Step15：原版 QMScript 結構掃描（子資料夾+winmine.bmp）----
    _Q = ("[General]\nSyntaxVersion=2\nBeginHotkey=121\n"
          "StopHotkey=123\nDescription=%s\nEnable=0\n"
          "[Repeat]\nType=0\nNumber=1\n[Script]\nDelay 1\n")
    with tempfile.TemporaryDirectory() as _tmp:
        _sd = os.path.join(_tmp, "QMScript")
        for _cat in ("自動備份", "基本命令", "插件命令", "腳本技巧",
                     "網頁", "網絡遊戲"):
            os.makedirs(os.path.join(_sd, _cat))
        io.open(os.path.join(_sd, "winmine.bmp"), "wb").write(b"BMxx")
        io.open(os.path.join(_sd, "根目錄腳本.Q"), "w",
                encoding="utf-8").write(_Q % "根目錄腳本")
        io.open(os.path.join(_sd, "基本命令", "演示甲.Q"), "w",
                encoding="utf-8").write(_Q % "演示甲")
        io.open(os.path.join(_sd, "網頁", "演示乙.Q"), "w",
                encoding="utf-8").write(_Q % "演示乙")
        mw.script_dir = _sd
        mw.current_category = qm_main.ROOT_CATEGORY
        mw.refresh(); root.update()
        _cats = [mw.category_tree.item(i, "text")
                 for i in mw.category_tree.get_children()]
        check("分類=子資料夾名+未分類",
              _cats == ["未分類", "基本命令", "插件命令", "腳本技巧",
                        "網頁", "網絡遊戲", "自動備份"]
              or set(_cats) == {"未分類", "自動備份", "基本命令",
                                "插件命令", "腳本技巧", "網頁",
                                "網絡遊戲"}, str(_cats))
        check("bmp忽略不報錯不入清單",
              len(mw.scripts) == 3
              and not any(p.endswith(".bmp") for p in mw.scripts))
        check("未分類=根目錄.Q",
              [os.path.basename(p) for p in mw._visible_paths()]
              == ["根目錄腳本.Q"])
        mw.current_category = "基本命令"; mw._fill_script_list()
        check("子資料夾分類顯示其.Q",
              [os.path.basename(p) for p in mw._visible_paths()]
              == ["演示甲.Q"])
        # 新增資料夾自動成新分類（刷新後）
        os.makedirs(os.path.join(_sd, "我的新分類"))
        io.open(os.path.join(_sd, "我的新分類", "新腳本.Q"), "w",
                encoding="utf-8").write(_Q % "新腳本")
        mw.refresh(); root.update()
        _cats = [mw.category_tree.item(i, "text")
                 for i in mw.category_tree.get_children()]
        check("新增資料夾自動成新分類", "我的新分類" in _cats, str(_cats))

        # ---- Step15：導入鈕直接選檔（模擬 askopenfilenames 多選）----
        _src_dir = os.path.join(_tmp, "incoming")
        os.makedirs(_src_dir)
        _f1 = os.path.join(_src_dir, "導入甲.Q")
        _f2 = os.path.join(_src_dir, "導入乙.Q")
        _f3 = os.path.join(_src_dir, "說明.txt")
        for _f, _d in ((_f1, "導入甲"), (_f2, "導入乙")):
            io.open(_f, "w", encoding="utf-8").write(_Q % _d)
        io.open(_f3, "w", encoding="utf-8").write("not a script")
        _calls = []
        _orig_ask = qm_main.filedialog.askopenfilenames
        qm_main.filedialog.askopenfilenames = (
            lambda **kw: (_calls.append(kw), (_f1, _f2, _f3))[1])
        try:
            mw.current_category = "基本命令"
            _got = mw.import_scripts()
        finally:
            qm_main.filedialog.askopenfilenames = _orig_ask
        check("導入直接跳檔案對話框一次", len(_calls) == 1)
        check("導入篩選*.Q",
              "*.Q" in str(_calls[0].get("filetypes"))
              and _calls[0].get("title") == "導入腳本",
              str(_calls[0]))
        check("導入多選進當前分類",
              len(_got) == 2 and all(
                  os.path.dirname(p)
                  == os.path.join(_sd, "基本命令") for p in _got),
              str(_got))
        check("導入後刷新清單可見",
              {"導入甲.Q", "導入乙.Q"} <= {
                  os.path.basename(p) for p in mw._visible_paths()})
        check("導入略過非腳本檔",
              not os.path.exists(os.path.join(
                  _sd, "基本命令", "說明.txt")))
        # 取消選檔不導入
        qm_main.filedialog.askopenfilenames = lambda **kw: ()
        try:
            check("導入取消回傳空", mw.import_scripts() == [])
        finally:
            qm_main.filedialog.askopenfilenames = _orig_ask
        # 同名衝突：重試=換名保留兩支
        _orig_exists = mw._ask_import_exists
        mw._ask_import_exists = lambda parent: "retry"
        try:
            _again = mw._import_script_files([_f1])
        finally:
            mw._ask_import_exists = _orig_exists
        check("導入同名重試換名",
              len(_again) == 1
              and os.path.basename(_again[0]) != "導入甲.Q"
              and os.path.isfile(_again[0]), str(_again))

    # ---- Step15：QMScript 為空清單為空、不生成假腳本/假分類 ----
    with tempfile.TemporaryDirectory() as _tmp:
        _sd = os.path.join(_tmp, "QMScript")
        os.makedirs(_sd)
        mw.script_dir = _sd
        mw.current_category = qm_main.ROOT_CATEGORY
        mw.refresh(); root.update()
        _cats = [mw.category_tree.item(i, "text")
                 for i in mw.category_tree.get_children()]
        check("空QMScript只剩未分類", _cats == ["未分類"], str(_cats))
        check("空QMScript清單為空",
              mw.scripts == {} and mw._visible_paths() == [])
        check("空QMScript不生成檔案", os.listdir(_sd) == [])
    root.destroy()

print("PASS %d FAIL %d" % (PASS[0], len(FAIL)))
for item in FAIL:
    print("FAIL", item)
sys.exit(1 if FAIL else 0)
