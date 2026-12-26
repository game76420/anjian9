# -*- coding: utf-8 -*-
"""Step15-C 反編譯查證測試：未接線選單/STRING/DIALOG/plugin ini/
qmacro.ini 額外鍵/Help 字串。

執行：xvfb-run -a -s "-screen 0 1600x1000x24" python3 test_audit15C.py
截圖輸出 截圖/audit15C_*.png。設定檔指向暫存目錄，不污染專案。
"""
import importlib.util
import os
import sys
import tempfile
import tkinter as tk

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
os.chdir(BASE)
SHOT_DIR = os.path.join(BASE, "截圖")
os.makedirs(SHOT_DIR, exist_ok=True)
PASS, FAIL = [], []


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print("%s %s %s" % ("PASS" if cond else "FAIL", name, detail))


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
        return os.path.isfile(path) and img.size[0] > 50
    except Exception as exc:
        print("SHOT FAIL", name, exc)
        return False


def main():
    import qm_help as h
    import qm_plugins as P
    import qm_script as qs

    # --- qmacro.ini 額外鍵表（主 exe ASCII 字串證據）---
    check("extra keys >=21", len(h.QMACRO_EXTRA_KEYS) >= 21,
          str(len(h.QMACRO_EXTRA_KEYS)))
    fields = {row[2] for row in h.QMACRO_EXTRA_KEYS}
    check("extra key fields", {"editor_strip_blank", "hotkey_mode",
          "sound_tip", "run_priority", "system_log"} <= fields)
    settings = {"editor_strip_blank": 0, "hotkey_mode": 0,
                "color_error": "#ff0000"}
    data = {"MacroEditor": {"BlankLineAutoDel": "1",
                            "TextViewFont": "Arial,14,1"},
            "General": {"HotkeyMode": "3", "HotkeyBeep": "1",
                        "ProcessPriority": "5", "SystemLog": "1"},
            "Backup": {"MacroBackupFolder": "D:\\bk",
                       "LastMacroBackupTime": "20261226"},
            "MacroViewSentenceColors": {"SentenceColorType0": "00FF00",
                                        "SentenceColorType1": "bad"}}
    applied = h.qmacro_extra_apply(data, settings)
    check("extra apply values",
          settings["editor_strip_blank"] == 1
          and settings["hotkey_mode"] == 3
          and settings["sound_tip"] == 1
          and settings["run_priority"] == 5
          and settings["backup_dir"] == "D:\\bk"
          and settings["editor_font_family"] == "Arial"
          and settings["editor_font_size"] == 14
          and settings["color_error"] == "#00ff00", str(applied))
    check("extra apply bad color ignored",
          "color_comment" not in settings)
    out = h.qmacro_extra_extract(settings)
    check("extra extract roundtrip",
          out["MacroEditor"]["BlankLineAutoDel"] == "1"
          and out["General"]["HotkeyMode"] == "3"
          and out["MacroViewSentenceColors"]["SentenceColorType0"]
          == "00FF00", str(out.get("General")))
    check("sentence categories 12",
          len(h.SENTENCE_COLOR_CATEGORIES) == 12
          and h.SENTENCE_COLOR_CATEGORIES[0] == "語句錯誤")

    # --- STRING 訊息/篩選/模式表 ---
    check("string messages", h.STRING_MESSAGES[62247] == "您選擇了%d個項目"
          and h.STRING_MESSAGES[62299] == "設置成功"
          and "中止腳本" in h.STRING_MESSAGES[62280])
    check("tk filetypes Q", h.tk_filetypes(62136)
          == [("腳本檔案(*.Q)", "*.Q")])
    check("tk filetypes bmp", h.tk_filetypes(62279)[2]
          == ("JPG影像檔", "*.jpg *.jpeg"))
    check("sim modes", h.SIM_MODES[2] == "硬體模擬方式(不支援USB介面)")
    check("hotkey functions", h.HOTKEY_FUNCTIONS[0] == "中止全部腳本運行"
          and len(h.HOTKEY_FUNCTIONS) == 5)
    check("picker capture modes", h.PICKER_CAPTURE_MODES
          == ("抓坐標和顏色", "只抓坐標", "只抓顏色"))
    check("package menu labels", h.PACKAGE_LIST_MENU
          == ("查看腳本", "粘帖", "全選"))
    check("recorder about", h.RECORDER_ABOUT["version"]
          == "Recorder，1.0 版")

    # --- plugin ini 簽名原文 + Web DLL 別名 ---
    ui = {(name, m[0]): m for name, _label, _ini, methods in P.PLUGIN_UI
          for m in methods}
    check("CountColor sig fullwidth commas",
          "左，上，右，下" in ui[("Color", "CountColor")][1])
    check("Window sig spaces",
          ui[("Window", "GetClass")][1].endswith(") [類名]")
          and ui[("Window", "IsWindow")][1].endswith(") [不存在0,存在1]")
          and ui[("Window", "GetExePath")][1].endswith(") [程序路徑]"))
    check("web aliases table",
          P.PLUGIN_METHOD_ALIASES["web"]["goback"] == "Back"
          and P.PLUGIN_METHOD_ALIASES["web"]["closetab"] == "TabClose")
    # 別名真的分派到 Back（無 CDP 時應報 CDP 錯而非沒有方法）
    class Ref:
        value = None
    try:
        P.call_plugin(object(), "Web", "GoBack", [Ref()])
        alias_err = ""
    except Exception as exc:  # PluginError
        alias_err = str(exc)
    check("web alias dispatch", "沒有方法" not in alias_err, alias_err[:60])
    check("web alias help", "別名" in h.get_help("Plugin.Web.GoBack")
          and "別名" in h.get_help("Plugin.Web.CloseTab"))

    # --- GUI：主視窗讀 qmacro.ini 額外鍵 + 寫回 ---
    tmp = tempfile.mkdtemp(prefix="audit15c_")
    qs.save_qmacro_ini(os.path.join(tmp, "qmacro.ini"), {
        "General": {"EndHotkey": "123", "EndHotkeyMod": "0",
                    "HotkeyMode": "2", "HotkeyBeep": "1",
                    "ProcessPriority": "4", "SystemLog": "1"},
        "MacroEditor": {"BlankLineAutoDel": "1",
                        "ScriptLineRecomposeOpen": "1"},
        "MacroViewSentenceColors": {"SentenceColorType3": "123456"}})
    spec = importlib.util.spec_from_file_location(
        "qm_main15c", os.path.join(BASE, "按鍵精靈9.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    m.CONFIG_PATH = os.path.join(tmp, "qmacro_py.ini")
    root = tk.Tk()
    root.geometry("1045x718+0+0")
    app = m.MainWindow(root)
    root.update()
    check("main reads extra keys",
          app.settings["hotkey_mode"] == 2
          and app.settings["sound_tip"] == 1
          and app.settings["run_priority"] == 4
          and app.settings["editor_strip_blank"] == 1
          and app.settings["script_line_recompose_open"] == 1
          and app.settings["color_call"] == "#123456",
          str({k: app.settings.get(k) for k in
               ("hotkey_mode", "sound_tip", "color_call")}))
    app.settings["hotkey_mode"] = 1
    app._save_settings()
    saved = qs.load_qmacro_ini(os.path.join(tmp, "qmacro.ini"))
    check("main writes extra keys",
          saved["General"]["HotkeyMode"] == "1"
          and saved["MacroEditor"]["BlankLineAutoDel"] == "1"
          and saved["MacroViewSentenceColors"]["SentenceColorType3"]
          == "123456", str(saved.get("General")))
    # 多選狀態列 STRING 62247
    iids = list(app.script_list.get_children())
    if len(iids) >= 2:
        app.script_list.selection_set(iids[:2])
        app._on_script_select()
        root.update()
        check("selection count status",
              "您選擇了2個項目" in app.status.cget("text"),
              app.status.cget("text"))
    shot(root, root, "audit15C_main.png")

    # 設定對話框（新勾選）截圖
    win = app.open_settings()
    root.update()
    texts = []
    stack = [win]
    while stack:
        w = stack.pop()
        try:
            texts.append(str(w.cget("text")))
        except Exception:
            pass
        stack.extend(w.winfo_children())
    check("settings extra checkboxes",
          any("ScriptLineRecomposeOpen" in t for t in texts)
          and any("SystemLog" in t for t in texts), str(texts[-6:]))
    shot(root, win, "audit15C_settings.png")
    win.destroy()

    # 新手幫助（Help.exe）+ 提醒更新（DIALOG 1000）
    win = h.show_beginner_help(root)
    root.update()
    check("beginner help escape", bool(win.bind("<Escape>")))
    shot(root, win, "audit15C_beginner_help.png")
    win.destroy()
    win = h.show_update_reminder(root)
    root.update()
    check("update reminder title", win.title() == "提醒更新..")
    shot(root, win, "audit15C_update_reminder.png")
    win.destroy()

    # 小精靈清單 MENU 570：粘帖/全選/查看
    import qm_tools
    script_path = os.path.join(tmp, "甲.Q")
    with open(script_path, "wb") as fh:
        fh.write("[General]\nBeginHotkey=121\n[Script]\nDelay 1\n"
                 .encode("cp950"))
    dlg = qm_tools.PackageDialog(root, default_name="測試",
                                 default_out=os.path.join(tmp, "x.zip"),
                                 default_script=script_path)
    root.update()
    root.clipboard_clear()
    root.clipboard_append(script_path + "\n" + os.path.join(tmp, "不存在.Q"))
    orig_warn = qm_tools.messagebox.showwarning
    qm_tools.messagebox.showwarning = lambda *a, **k: None
    try:
        dlg._package_paste_scripts()  # 已存在不重複、不存在略過
    finally:
        qm_tools.messagebox.showwarning = orig_warn
    check("package paste dedupe",
          dlg._package_scripts() == [script_path],
          str(dlg._package_scripts()))
    dlg._package_select_all()
    check("package select all",
          len(dlg.scripts_list.selection()) == 1)
    dlg._package_view_script()
    root.update()
    viewers = [w for w in dlg.winfo_children()
               if isinstance(w, tk.Toplevel)]
    check("package view script opens", bool(viewers),
          str([w.title() for w in viewers]))
    for w in viewers:
        w.destroy()
    shot(root, dlg, "audit15C_package.png")
    dlg.destroy()

    # 錄製關於選單方法存在
    rec = qm_tools.RecorderWindow(root)
    root.update()
    check("recorder about method", hasattr(rec, "_recorder_about"))
    shot(root, rec, "audit15C_recorder.png")
    rec.destroy()
    root.destroy()
    print("PASS %d / FAIL %d" % (len(PASS), len(FAIL)))
    if FAIL:
        print("FAILURES:", FAIL)
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
