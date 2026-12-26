# -*- coding: utf-8 -*-
"""Step14 工人G 稽核測試：影片4 主視窗分類/表頭全選/排序/跑馬燈/範例。
獨立可跑：xvfb-run -a python3 test_audit14G.py（無 DISPLAY 時跳過 GUI 段）
證據：evidence/ui_ref/video4_main.mp4 抽幀 video4_frames/f_*.png
"""
import glob
import importlib.util
import os
import shutil
import sys
import tempfile

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
from qm_script import load_q  # noqa: E402
from qm_tools import hotkey_display  # noqa: E402

spec = importlib.util.spec_from_file_location(
    "main14", os.path.join(BASE, "按鍵精靈9.py"))
main = importlib.util.module_from_spec(spec)
spec.loader.exec_module(main)

PASS = FAIL = 0


def check(name, cond, detail=""):
    global PASS, FAIL
    if cond:
        PASS += 1
        print("PASS", name)
    else:
        FAIL += 1
        print("FAIL", name, detail)


# --- 跑馬燈（影片4 0-1s/5-7s/11s 與 2-4s/8-10s 交替）
check("marquee messages exact",
      main.MARQUEE_MESSAGES == ("按鍵精靈2014繁體版發佈！",
                                "支持WIN8系統錄製腳本哦！"))
check("marquee interval 3000 (推定)", main.MARQUEE_INTERVAL_MS == 3000)

# --- 分類順序（影片4 左列）與範例目錄
check("example categories order",
      main.EXAMPLE_CATEGORIES == ("自動備份", "基本命令", "插件命令",
                                  "腳本技巧", "網頁", "網絡遊戲"))
check("catalog counts 自動備份1/基本16/插件20/技巧17",
      [len(main.EXAMPLE_SCRIPTS[c]) for c in
       ("自動備份", "基本命令", "插件命令", "腳本技巧")] == [1, 16, 20, 17])
check("網頁/網絡遊戲無證據不編造範例",
      "網頁" not in main.EXAMPLE_SCRIPTS
      and "網絡遊戲" not in main.EXAMPLE_SCRIPTS)

# --- QMScript 全部範例 Enable=0（chang 優先要求：Enable=1 計數為 0）
all_q = sorted(glob.glob(os.path.join(BASE, "QMScript", "**", "*.Q"),
                         recursive=True))
loaded = {p: load_q(p) for p in all_q}
enable1 = [p for p, qs in loaded.items()
           if str(qs.general.get("Enable", 1)) not in ("0", "False")]
check("QMScript Enable=1 count == 0", len(enable1) == 0,
      "%d files, enable1=%s" % (len(all_q), enable1))
check("QMScript total >= 61 (原7+影片範例54)", len(all_q) >= 61,
      str(len(all_q)))

# --- 每支影片範例：檔案存在、描述/啟動熱鍵/中止F12/Enable=0
for cat, items in main.EXAMPLE_SCRIPTS.items():
    ok, bad = True, []
    for desc, vk, mod in items:
        path = os.path.join(BASE, "QMScript", cat, desc + ".Q")
        qs = loaded.get(path)
        if qs is None or qs.description != desc \
                or int(qs.general.get("BeginHotkey", 0)) != vk \
                or int(qs.general.get("BeginHotkeyMod", 0)) != mod \
                or int(qs.general.get("StopHotkey", 0)) != 123 \
                or str(qs.general.get("Enable")) != "0":
            ok = False
            bad.append(desc)
    check("examples %s desc/hotkey/Enable0" % cat, ok, str(bad))

# 熱鍵顯示（影片4：F10/F12、F11、Ctrl+1、左鍵雙擊）
check("hotkey display F10/F12", hotkey_display(121, 0) == "F10"
      and hotkey_display(123, 0) == "F12")
check("hotkey display F11", hotkey_display(122, 0) == "F11")
check("hotkey display Ctrl+1", hotkey_display(49, 2) == "Ctrl+1")
check("hotkey display 左鍵雙擊", hotkey_display(32771, 0) == "左鍵雙擊")

# 未分類我的腳本1（影片4 0s；chang 要求改 Enable=0，熱鍵保留）
mine = loaded.get(os.path.join(BASE, "QMScript", "我的腳本1.Q"))
check("我的腳本1 F10/F12 Enable=0", mine is not None
      and mine.description == "我的腳本1"
      and int(mine.general.get("BeginHotkey", 0)) == 121
      and int(mine.general.get("StopHotkey", 0)) == 123
      and str(mine.general.get("Enable")) == "0")

# --- GUI 段（xvfb）：分類切換即時換清單、表頭全選只作用當前分類、
#     表頭排序+箭頭、跑馬燈輪播。用暫存副本，不動真 QMScript。
if os.environ.get("DISPLAY"):
    import tkinter as tk
    tmp = tempfile.mkdtemp(prefix="qm14g_")
    try:
        shutil.copytree(os.path.join(BASE, "QMScript"),
                        os.path.join(tmp, "QMScript"))
        root = tk.Tk()
        win = main.MainWindow(root)
        win.script_dir = os.path.join(tmp, "QMScript")
        win.current_category = main.ROOT_CATEGORY
        win.refresh()
        root.update_idletasks()

        def rows():
            return [win.script_list.item(i, "values")
                    for i in win.script_list.get_children()]

        def select_cat(iid):
            win.category_tree.selection_set(iid)
            win._on_category_select()
            root.update_idletasks()

        check("GUI 未分類只有我的腳本1且未勾",
              [r[3] for r in rows()] == ["我的腳本1"]
              and rows()[0][0] == "☐" and rows()[0][1] == "F10",
              str(rows()))
        select_cat("cat:自動備份")
        check("GUI 自動備份分類即時換清單",
              [r[3] for r in rows()] == ["自動備份功能說明"]
              and rows()[0][0] == "☐", str(rows()))
        select_cat("cat:基本命令")
        basic = rows()
        check("GUI 基本命令首列影片序+全未勾",
              basic[0][3] == "選擇條件結構演示"
              and all(r[0] == "☐" for r in basic)
              and win._header_labels["enable"].cget("text") == "☐ 有效",
              str(basic[:2]))
        check("GUI 基本命令 Ctrl+1/F11 列",
              any(r[1] == "Ctrl+1" and r[3] == "多種循環體演示"
                  for r in basic)
              and any(r[1] == "F11" and r[3] == "附件直接查找圖形"
                      for r in basic))
        # 表頭全選：只作用基本命令，插件命令不受影響
        win._on_header_click("enable")
        root.update_idletasks()
        check("GUI 表頭全選當前分類",
              all(r[0] == "✓" for r in rows())
              and win._header_labels["enable"].cget("text") == "✓ 有效")
        select_cat("cat:插件命令")
        check("GUI 全選不影響其他分類（插件仍全未勾）",
              len(rows()) == 20 and all(r[0] == "☐" for r in rows()),
              str(len(rows())))
        # 描述排序（影片4 9.2s：VB插件測試首、Big5 升序）+ 箭頭
        win._on_header_click("desc")
        root.update_idletasks()
        check("GUI 描述排序 Big5升序+△箭頭",
              rows()[0][3] == "VB插件測試"
              and "△" in win._header_labels["desc"].cget("text"),
              str(rows()[:2]))
        win._on_header_click("desc")
        check("GUI 描述再點反序+▽箭頭",
              rows()[0][3] == "顏色Color插件"
              and "▽" in win._header_labels["desc"].cget("text"),
              str(rows()[:2]))
        # 啟動熱鍵排序箭頭移動（影片4 10.4s中止→11.2s啟動）
        win._on_header_click("stop")
        check("GUI 中止熱鍵排序箭頭",
              "△" in win._header_labels["stop"].cget("text")
              and "△" not in win._header_labels["desc"].cget("text"))
        win._on_header_click("begin")
        check("GUI 啟動熱鍵排序箭頭移動",
              "△" in win._header_labels["begin"].cget("text")
              and "△" not in win._header_labels["stop"].cget("text"))
        # 腳本技巧：左鍵雙擊列 + 表頭全選/全取消（影片4 14.0/14.4s）
        select_cat("cat:腳本技巧")
        check("GUI 腳本技巧17列+左鍵雙擊+排序箭頭保留",
              len(rows()) == 17
              and any(r[1] == "左鍵雙擊" and r[3] == "鼠標熱鍵功能"
                      for r in rows())
              and "△" in win._header_labels["begin"].cget("text"),
              str(len(rows())))
        win._on_header_click("enable")
        check("GUI 腳本技巧全選", all(r[0] == "✓" for r in rows()))
        win._on_header_click("enable")
        check("GUI 腳本技巧全取消",
              all(r[0] == "☐" for r in rows())
              and win._header_labels["enable"].cget("text") == "☐ 有效")
        # 網頁/網絡遊戲分類存在且為空（影片未點開）
        select_cat("cat:網頁")
        check("GUI 網頁分類空清單", rows() == [])
        select_cat("cat:網絡遊戲")
        check("GUI 網絡遊戲分類空清單", rows() == [])
        # 跑馬燈輪播（手動 tick，不等 3 秒）
        win._marquee_index = 0
        win.status.configure(text=main.MARQUEE_MESSAGES[0])
        win._marquee_tick()
        check("GUI 跑馬燈換第二句",
              win.status.cget("text") == main.MARQUEE_MESSAGES[1])
        win._marquee_tick()
        check("GUI 跑馬燈換回第一句",
              win.status.cget("text") == main.MARQUEE_MESSAGES[0])
        # Enable=0 範例不註冊熱鍵（先把剛全選的基本命令全取消）
        select_cat("cat:基本命令")
        win._on_header_click("enable")
        win.current_category = main.ROOT_CATEGORY
        win.refresh()
        check("GUI 首次載入範例熱鍵未註冊",
              not any(a == "begin" for a, _p in
                      win._hotkey_actions.values()),
              str(win._hotkey_actions))
        root.destroy()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
else:
    print("SKIP GUI (no DISPLAY)")

print("PASS %d / FAIL %d" % (PASS, FAIL))
sys.exit(1 if FAIL else 0)
