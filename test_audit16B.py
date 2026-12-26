# -*- coding: utf-8 -*-
"""Step16-B 反編譯查證測試：UI/對話框/選單 STRING/DIALOG 接線。

執行：xvfb-run -a -s "-screen 0 1600x1000x24" python3 test_audit16B.py
截圖輸出 截圖/audit16B_*.png。設定檔指向暫存目錄，不污染專案。
證據：evidence/decompile/main_dialogs.txt、picker_dialogs.txt、
Importer.exe 靜態資源解析（DIALOG 130/132/133）。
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


def texts_of(win):
    out, stack = [], [win]
    while stack:
        w = stack.pop()
        try:
            out.append(str(w.cget("text")))
        except Exception:
            pass
        stack.extend(w.winfo_children())
    return out


def src(name):
    with open(os.path.join(BASE, name), encoding="utf-8") as fh:
        return fh.read()


def main():
    import qm_help as h

    # --- STRING 表原文（main_dialogs.txt）---
    expect = {
        32765: "查找...", 32766: "查找並替換...",
        61908: "目前執行到第%d條語句", 61909: "腳本已經停止執行",
        62030: "#1001：沒有選擇腳本檔案！",
        62049: "已暫停到第%d行的中斷點上",
        62142: "#1024：你所保存的路徑不在按鍵精靈的QMScript目錄下，請確認路徑！",
        62160: "出現問題，加密不成功。", 62161: "加密已成功完成。",
        62221: "已有同名命令庫檔存在,是否覆蓋?",
        62222: "刪除所選中命令庫,您確認嗎?",
        62302: "請選擇.OCX文件！",
        62314: "控件命名不合法或者存在重名，請重新命名。",
        62028: "免費按鍵精靈腳本",
    }
    for sid, text in sorted(expect.items()):
        check("STRING %d 原文" % sid, h.STRING_MESSAGES.get(sid) == text,
              repr(h.STRING_MESSAGES.get(sid)))
    check("STRING 62038 小精靈成功",
          h.STRING_MESSAGES[62038].startswith("恭喜您，小精靈製作成功！"))
    check("STRING 62159 腳本錯誤",
          "打開腳本編輯器查看錯誤" in h.STRING_MESSAGES[62159])
    check("STRING 62162 錯誤腳本",
          '腳本 "%s" 存在錯誤' in h.STRING_MESSAGES[62162])
    check("STRING 62305 設置界面確認",
          h.STRING_MESSAGES[62305].startswith("點擊確定將直接設置界面"))
    check("STRING 62324 導出成功",
          h.STRING_MESSAGES[62324].startswith("導出命令庫成功！命令庫名是%s"))
    check("STRING 61936 腳本網",
          "瀏覽按鍵精靈腳本網" in h.STRING_MESSAGES[61936])
    check("STRING 33020 學習資料",
          h.STRING_MESSAGES[33020].startswith("按鍵精靈學習資料"))

    # --- 屬性欄位說明表（61991/61992/61994/61997/62007/62024/62040/62084）
    check("PROP_DESCRIPTIONS 8 欄位",
          set(h.PROP_DESCRIPTIONS) == {
              "begin", "pause", "stop", "all_stop", "run_once",
              "repeat_type", "repeat_num", "auto", "uservar"})
    check("PROP begin 61991",
          h.PROP_DESCRIPTIONS["begin"].startswith("定義腳本的啟動熱鍵"))
    check("PROP stop 62007 原文照錄",
          "當按下這個腳本的時候" in h.PROP_DESCRIPTIONS["stop"])
    check("PROP uservar 62084",
          "VB製作ActiveX控件" in h.PROP_DESCRIPTIONS["uservar"])

    # --- 設計器對齊提示表（33021-33035/33067/33068）---
    check("DESIGNER_ALIGN_TIPS 16 項", len(h.DESIGNER_ALIGN_TIPS) == 16,
          str(len(h.DESIGNER_ALIGN_TIPS)))
    check("align left 33021",
          h.DESIGNER_ALIGN_TIPS["left"] == "左對齊\n所有選中的控件左對齊")
    check("align delete 33035",
          "Delete鍵" in h.DESIGNER_ALIGN_TIPS["delete"])
    check("align hcenter 33068 / hcenter2 33028",
          h.DESIGNER_ALIGN_TIPS["hcenter"].startswith("居中對齊")
          and h.DESIGNER_ALIGN_TIPS["hcenter2"].startswith("水準居中"))

    # --- 原始碼接線斷言（訊息原文出現在對應檔案）---
    main_src = src("按鍵精靈9.py")
    ed_src = src("qm_editor.py")
    de_src = src("qm_designer.py")
    to_src = src("qm_tools.py")
    for name, needle, text in (
            ("main 保存 tip 32827", "保存當前腳本的屬性", main_src),
            ("main 恢復 tip 32830", "恢復到預設的屬性", main_src),
            ("main 登錄 426 用戶名", "用戶名:", main_src),
            ("main 登錄 62282", "帳號或者密碼為空，請您輸入後再登錄", main_src),
            ("main 登錄 62303", "用戶名為空或包含非法字元", main_src),
            ("main 登錄 62304", "密碼為空或包含非法字元", main_src),
            ("main Importer 118", "按兩下檔可以查看導入前後改動", main_src),
            ("main Importer 查看日誌檔", "查看日誌檔", main_src),
            ("main 小精靈成功 62038", "恭喜您，小精靈製作成功！", main_src),
            ("main 加密 62161", "加密已成功完成。", main_src),
            ("main 加密 62160", "出現問題，加密不成功。", main_src),
            ("main 另存 62142", "#1024：你所保存的路徑不在", main_src),
            ("main 運行錯誤 62159", "您需要現在就打開腳本編輯器查看錯誤嗎？",
             main_src),
            ("main 找腳本 62028", "免費按鍵精靈腳本", main_src),
            ("main 學習 33020", "按鍵精靈學習資料", main_src),
            ("editor 斷點 62049", "已暫停到第%d行的中斷點上", ed_src),
            ("editor 停止 61909", "腳本已經停止執行", ed_src),
            ("editor 查找 32765", 'win.title("查找並替換..."', ed_src),
            ("editor OCX 62302", "請選擇.OCX文件！", ed_src),
            ("editor OCX 篩選 62085", "ActiveX控件(*.ocx)", ed_src),
            ("editor 447 確認 62305", "點擊確定將直接設置界面", ed_src),
            ("editor 命令庫覆蓋 62221", "已有同名命令庫檔存在,是否覆蓋?",
             ed_src),
            ("editor 命令庫刪除 62222", "刪除所選中命令庫,您確認嗎?", ed_src),
            ("editor 命令庫模板 62219", "//請在下面寫上您的副程式或函數",
             ed_src),
            ("editor 導出篩選 62322", "命令庫文件(*.qml)", ed_src),
            ("editor 導出失敗 62323", "#1017：導出命令庫出錯！", ed_src),
            ("editor 導出成功 62324", "導出命令庫成功！命令庫名是%s", ed_src),
            ("designer DIALOG568 標題", "索引標籤控制項設置頁面", de_src),
            ("designer 568 改名提示", "滑鼠按兩下清單可修改選項頁名", de_src),
            ("designer 62338 刪頁確認", "你刪除的選項頁中有控件存在", de_src),
            ("designer 62314 命名", "控件命名不合法或者存在重名", de_src),
            ("tools 抓抓副標 62104", "抓點/抓滑鼠/抓圖輔助工具", to_src),
            ("tools CTRL+ALT 大寫", '"CTRL+ALT+%d"', to_src),
            ("tools 點熱鍵 62133", "第十點熱鍵", to_src),
            ("tools 微調 62134", "向左移動/向上移動/向右移動", to_src),
            ("tools 選擇視窗半形", '"選擇視窗:"', to_src),
            ("tools 生成腳本引號", "“生成腳本”內容", to_src),
            ("tools 網格 62145", "請先放大後，再點擊網格。", to_src),
            ("tools 矩形大小 62158", "矩形大小：%d×%d", to_src),
            ("tools 圖像編輯 62115", "圖像編輯-未命名", to_src),
            ("tools 精簡完整 62098", "精簡（隱藏捕抓資訊）", to_src),
            ("tools 小精靈無腳本 62030", "#1001：沒有選擇腳本檔案！", to_src),
            ("tools 小精靈錯誤 62162", "存在錯誤，不能加入小精靈", to_src),
            ("tools 錄製設置 61902", '"設置..."', to_src)):
        check(name, needle in text)

    # --- GUI ---
    tmp = tempfile.mkdtemp(prefix="audit16b_")
    spec = importlib.util.spec_from_file_location(
        "qm_main16b", os.path.join(BASE, "按鍵精靈9.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    m.CONFIG_PATH = os.path.join(tmp, "qmacro_py.ini")
    root = tk.Tk()
    root.geometry("1280x800+0+0")
    app = m.MainWindow(root)
    root.update()

    # 屬性欄位說明 hover
    app._prop_value_labels["begin"].event_generate("<Enter>")
    root.update()
    check("屬性說明 begin hover",
          "啟動熱鍵" in app._prop_hint.cget("text"),
          app._prop_hint.cget("text")[:30])
    shot(root, root, "audit16B_main_prop.png")

    # 登錄對話框 DIALOG 426 + 驗證
    win = app.open_login_dialog()
    root.update()
    texts = texts_of(win)
    check("登錄標題", win.title() == "登錄")
    check("登錄控件標籤",
          all(any(t == x for t in texts) for x in
              ("用戶名:", "密 碼:", "伺服器:", "自動登錄", "記住密碼",
               "免費註冊", "忘記密碼", "登錄")), str(texts))
    check("登錄 Esc 綁定", bool(win.bind("<Escape>")))
    shot(root, win, "audit16B_login.png")
    warnings = []
    orig_warn = m.messagebox.showwarning
    orig_info = m.messagebox.showinfo
    m.messagebox.showwarning = lambda *a, **k: warnings.append(a[1])
    m.messagebox.showinfo = lambda *a, **k: warnings.append(a[1])
    try:
        # 找登錄鈕並點擊（空帳密 -> 62282）
        stack = [win]
        login_btn = None
        while stack:
            w = stack.pop()
            try:
                if str(w.cget("text")) == "登錄":
                    login_btn = w
            except Exception:
                pass
            stack.extend(w.winfo_children())
        login_btn.invoke()
        root.update()
        check("登錄空帳密 62282",
              warnings and "帳號或者密碼為空" in warnings[-1],
              str(warnings))
    finally:
        m.messagebox.showwarning = orig_warn
        m.messagebox.showinfo = orig_info
    win.destroy()

    # Importer 嚮導 DIALOG 130 標籤
    win = app.open_importer_wizard()
    root.update()
    texts = texts_of(win)
    check("Importer add_label",
          any("添加需要導入的腳本" in t for t in texts), str(texts[:8]))
    check("Importer STRING118",
          any("按兩下檔可以查看導入前後改動" in t for t in texts))
    shot(root, win, "audit16B_importer.png")
    win.destroy()

    # 關於/新手/更新提醒鍵盤接線
    for name, opener in (("about", h.show_about),
                         ("beginner", h.show_beginner_help),
                         ("whatsnew", h.show_whatsnew),
                         ("wqm", h.show_wqm_info),
                         ("update", h.show_update_reminder)):
        win = opener(root)
        root.update()
        check("help %s Esc" % name, bool(win.bind("<Escape>")))
        if name == "about":
            shot(root, win, "audit16B_about.png")
        win.destroy()

    # 設計器：對齊提示 + DIALOG 568
    import qm_designer as D
    from qm_script import QScript
    dwin = tk.Toplevel(root)
    dwin.geometry("1100x560+0+0")
    panel = D.DesignerPanel(
        dwin, QScript(general={"Description": "t"}, script="Delay 1\n"))
    panel.pack(fill="both", expand=True)
    dwin.update()
    panel._tip(h.DESIGNER_ALIGN_TIPS["left"])
    check("designer tip 狀態列攤平",
          "左對齊" in panel.status.cget("text")
          and "\n" not in panel.status.cget("text"),
          panel.status.cget("text"))
    check("designer tip 原文保留",
          panel._last_tip == h.DESIGNER_ALIGN_TIPS["left"])
    idx = panel._add_control("tab", 40, 40)
    dwin.update()
    win = panel.open_tab_pages_dialog(idx)
    root.update()
    check("DIALOG568 標題", win is not None
          and win.title() == "索引標籤控制項設置頁面")
    texts = texts_of(win)
    check("DIALOG568 改名提示/新增刪除",
          any("滑鼠按兩下清單可修改選項頁名" in t for t in texts)
          and any(t == "新增" for t in texts)
          and any(t == "刪除" for t in texts), str(texts))
    shot(root, win, "audit16B_tab_pages.png")
    win.destroy()
    dwin.destroy()

    # 抓抓設定 tab/Esc + 關於副標
    import qm_tools
    pk = qm_tools.PickerWindow(root, None)
    root.update()
    pk._fill_points()
    values = [pk.points_list.item(str(i), "values")[2] for i in range(10)]
    check("抓點熱鍵 CTRL+ALT 大寫",
          values[0] == "CTRL+ALT+1" and values[9] == "CTRL+ALT+0",
          str(values))
    pk.points_list.selection_set("2")
    pk.points_list.event_generate("<<TreeviewSelect>>")
    root.update()
    check("第三點熱鍵狀態 62133",
          "第三點熱鍵" in pk.status.cget("text"),
          pk.status.cget("text"))
    win = pk.open_picker_settings()
    root.update()
    check("抓抓設置 Esc", bool(win.bind("<Escape>")))
    shot(root, win, "audit16B_picker_settings.png")
    win.destroy()
    win = pk._picker_about()
    root.update()
    check("關於 Picker 副標 62104",
          any("抓點/抓滑鼠/抓圖輔助工具" in t for t in texts_of(win)))
    win.destroy()
    pk.destroy()

    # UserVar 對話框 Esc
    dlg = qm_tools.UserVarDialog(
        root, [{"name": "x", "type": "input", "label": "x",
                "default": "1"}])
    root.update()
    check("UserVar Esc/保存恢復退出",
          bool(dlg.bind("<Escape>"))
          and all(any(t == x for t in texts_of(dlg)) for x in
                  ("保存", "恢復默認", "退出")))
    dlg.destroy()

    root.destroy()
    print("TOTAL PASS %d FAIL %d" % (len(PASS), len(FAIL)))
    if FAIL:
        print("FAILED:", FAIL)
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
