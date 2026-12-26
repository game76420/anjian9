# -*- coding: utf-8 -*-
"""Step14 工人C 稽核測試：DIALOG tab/預設/標題、MENU 未接線、截圖差異。

執行：xvfb-run -a -s "-screen 0 1600x1000x24" python3 test_audit14C.py
截圖輸出 截圖/audit14C_*.png（主視窗/編輯器/循環執行/設置/資源庫）。
不改真實 QMScript：刪除多選在暫存目錄、設定檔指向暫存 ini。
"""
import importlib.util
import os
import shutil
import sys
import tempfile
import tkinter as tk

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
os.chdir(BASE)
SHOT_DIR = os.path.join(BASE, "截圖")
os.makedirs(SHOT_DIR, exist_ok=True)

PASS = []
FAIL = []


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print("%s %s %s" % ("PASS" if cond else "FAIL", name, detail))


def load_main():
    spec = importlib.util.spec_from_file_location(
        "qm_main14c", os.path.join(BASE, "按鍵精靈9.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def shot(root, win, name):
    root.update_idletasks()
    root.update()
    try:
        from PIL import ImageGrab
        x, y = win.winfo_rootx(), win.winfo_rooty()
        w, h = win.winfo_width(), win.winfo_height()
        img = ImageGrab.grab(bbox=(x, y, x + w, y + h))
        path = os.path.join(SHOT_DIR, name)
        img.save(path)
        print("SHOT", path, img.size)
        return os.path.isfile(path)
    except Exception as exc:
        print("SHOT FAIL", name, exc)
        return False


def find_buttons(win, text):
    found = []
    stack = [win]
    while stack:
        w = stack.pop()
        try:
            if str(w.cget("text")) == text:
                found.append(w)
        except Exception:
            pass
        stack.extend(w.winfo_children())
    return found


def main():
    tmp = tempfile.mkdtemp(prefix="audit14c_")
    m = load_main()
    m.CONFIG_PATH = os.path.join(tmp, "qmacro_py.ini")
    root = tk.Tk()
    root.geometry("1045x718+0+0")
    app = m.MainWindow(root)
    root.update()

    # --- 主視窗預設/選單（原圖 main_original_chang.png / MENU 436）---
    check("all_stop default blank (no invented F11)",
          app.settings.get("all_stop_hotkey") == 0)
    check("prop all_stop blank", app._prop_display("all_stop") == "")
    help_labels = [app._main_menu.nametowidget(
        app._main_menu.entrycget(i, "menu")).entrycget(j, "label")
        for i in range(app._main_menu.index("end") + 1)
        if app._main_menu.type(i) == "cascade"
        for j in range(app._main_menu.nametowidget(
            app._main_menu.entrycget(i, "menu")).index("end") + 1)
        if app._main_menu.nametowidget(
            app._main_menu.entrycget(i, "menu")).type(j) == "command"]
    check("MENU436 help labels", "幫助(&H)" in help_labels
          and "關於 (&A)..." in help_labels, str(help_labels[-4:]))
    check("view refresh label", "刷新腳本列表" in help_labels)
    src_main = open(os.path.join(BASE, "按鍵精靈9.py"),
                    encoding="utf-8").read()
    check("toolbar labels no triangle in text",
          '"發佈 ▾"' not in src_main and '"神盾 ▾"' not in src_main)
    check("DIALOG553 require-selected text",
          "您未選中腳本，請選中一個腳本再重試。" in src_main)
    check("repeat dialog no stale attrs",
          "self._prop_repeat_type" not in src_main
          and "self._prop_repeat_num" not in src_main)
    shot(root, root, "audit14C_main.png")

    # --- 循環執行 DIALOG 136（舊版 AttributeError）---
    target = [p for p in app.scripts
              if os.path.basename(p) == "我的腳本1.Q"]
    check("sample script present", bool(target))
    if target:
        for iid, path in app._row_paths.items():
            if path == target[0]:
                app.script_list.selection_set(iid)
        app._update_prop_panel()
        win = app.open_repeat_dialog()
        root.update()
        check("repeat dialog opens", win is not None
              and win.winfo_exists() and win.title() == "循環執行")
        check("repeat dialog escape bound", bool(win.bind("<Escape>")))
        shot(root, win, "audit14C_repeat.png")
        win.destroy()

    # --- 設置 DIALOG 237 預設值完整重置 ---
    win = app.open_settings()
    root.update()
    check("settings title", win.title() == "按鍵精靈 - 設置")
    btns = find_buttons(win, "預設值")
    check("settings default button", bool(btns))
    if btns:
        btns[0].invoke()
        root.update()
    shot(root, win, "audit14C_settings.png")
    win.destroy()

    # --- 刪除多選（STRING 118，暫存目錄）---
    script_dir = os.path.join(tmp, "QMScript")
    os.makedirs(script_dir)
    for name in ("甲.Q", "乙.Q"):
        shutil.copyfile(target[0], os.path.join(script_dir, name))
    app.script_dir = script_dir
    app.current_category = "全部腳本"
    app.refresh()
    root.update()
    iids = list(app.script_list.get_children())
    app.script_list.selection_set(iids)
    orig_ask = m.messagebox.askyesno
    m.messagebox.askyesno = lambda *a, **k: True
    try:
        app.delete_selected()
    finally:
        m.messagebox.askyesno = orig_ask
    check("delete multi-selected",
          not os.listdir(script_dir), str(os.listdir(script_dir)))

    # --- 編輯器 ---
    from qm_script import load_q
    qs = load_q(target[0])
    editor = app._open_editor(qs)
    root.update()
    check("editor title spacing",
          editor.title().startswith("按鍵精靈 - "), editor.title())
    rows = {}
    for group in editor.props_tree.get_children():
        for iid in editor.props_tree.get_children(group):
            rows[iid] = editor.props_tree.item(iid, "values")[0]
    check("editor pause blank", rows.get("pause") == "", str(rows))
    check("editor stopall F12 (screenshot)", rows.get("stopall") == "F12",
          str(rows.get("stopall")))
    # Step14K：video7 證據預設顯示 358,230/F2F2F2（J18/J20），
    # 但未抓取/編輯前不可插入（保留工人C 防假座標原則）
    check("mouse point default display video7",
          editor._ms_point.get() == "P1：X=358 Y=230"
          and editor._ms_point_preset is True)
    check("ctl point/color default display video7",
          editor._ctl_point.get() == "P1：X=358 Y=230"
          and editor._ctl_color_var.get() == "P1：F2F2F2"
          and editor._ctl_preset is True)
    _before = editor.get_code()
    editor._insert_moveto()
    editor._insert_ifcolor()
    check("preset point/color not insertable",
          editor.get_code() == _before)
    editor._kb_query.set("F5")
    root.update()
    check("query keycode live", editor._kb_query_result.cget("text")
          == "116", editor._kb_query_result.cget("text"))
    editor._kb_query.set("")
    root.update()
    check("query keycode blank clears",
          editor._kb_query_result.cget("text") == "")
    shot(root, editor, "audit14C_editor.png")

    # 查找預設選取詞 + Esc
    editor._switch_view("raw")
    editor.code.mark_set("insert", "1.0")
    editor.code.tag_add("sel", "1.0", "1.5")
    win = editor.find_replace(False)
    root.update()
    check("find dialog opens/focus bound",
          win is not None and bool(win.bind("<Escape>")))
    if win is not None:
        win.destroy()

    # 批註預載既有顏色
    editor.set_annotation("Delay", "#ff0000")
    editor.code.tag_remove("sel", "1.0", "end")
    # 直接驗證顏色對映邏輯存在於原始碼（對話框互動以截圖/人工為準）
    src_ed = open(os.path.join(BASE, "qm_editor.py"),
                  encoding="utf-8").read()
    check("annotation preload color", "existing_color" in src_ed)
    check("MENU355 lib menu labels",
          all(t in src_ed for t in
              ('("修改", edit_lib)', '("新建", new_lib)',
               '("導出", export_lib)', '("刷新", refresh_lib)')))
    check("MENU447 clear/ocx wired",
          "_clear_setup_ui" in src_ed and "_choose_ocx_ui" in src_ed)
    check("publish share/encrypt wired",
          "QM-PY-ENCRYPTED-1" in src_ed
          and "腳本源碼已複製到剪貼板" in src_ed)

    # MENU 447 沒有設置界面真的清設計
    qs.setupui = {"Type": "1", "QUI": '{"controls":[{"type":"label"}]}'}
    editor._clear_setup_ui()
    check("clear setup ui", qs.setupui.get("Type") == "2"
          and qs.setupui.get("QUI") == "")

    # 資源庫視窗（MENU 355 按鈕列）
    win = editor.open_library()
    root.update()
    labels = []
    stack = [win]
    while stack:
        w = stack.pop()
        try:
            labels.append(str(w.cget("text")))
        except Exception:
            pass
        stack.extend(w.winfo_children())
    check("library buttons MENU355",
          all(t in labels for t in ("修改", "新建", "導出", "刪除", "刷新")),
          str([t for t in labels if t]))
    shot(root, win, "audit14C_library.png")
    win.destroy()

    # VB 生成器預設選取
    win = editor.open_vbs_generator()
    root.update()
    check("vbs dialog title/default",
          win.title() == "VB Script生成器"
          and bool(win.bind("<Escape>")))
    win.destroy()

    root.destroy()
    shutil.rmtree(tmp, ignore_errors=True)
    print("PASS %d / FAIL %d" % (len(PASS), len(FAIL)))
    if FAIL:
        print("FAILED:", FAIL)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
