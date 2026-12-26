# -*- coding: utf-8 -*-
"""Step14 工人A 稽核測試：Help/Importer/update/wqm 靜態字串 + STRING108。
獨立可跑：python3 test_audit14A.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import qm_help as h
import qm_translate as t

PASS = FAIL = 0


def check(name, cond, detail=""):
    global PASS, FAIL
    if cond:
        PASS += 1
        print("PASS", name)
    else:
        FAIL += 1
        print("FAIL", name, detail)


# Help.exe
check("beginner title STRING62224", h.BEGINNER_HELP["title"] == "按鍵精靈-新手幫助")
check("beginner topics", h.BEGINNER_HELP["topics"] ==
      ("什麼是小精靈？", "官方視頻教程", "按鍵會員有什麼好處？"))
check("beginner urls", h.BEGINNER_HELP["urls"]["video_manual"].endswith(
    "videomanual/index.html") and "tid=113817" in h.BEGINNER_HELP["urls"]["bbs"])
check("beginner ini defaults", h.beginner_help_defaults() ==
      {"HelpShowState": True, "NewShowState": True})
check("help version", h.BEGINNER_HELP["version"] == "1.00")

# Importer
check("importer strings 101-118", sorted(h.IMPORTER_STRINGS) == list(range(101, 119)))
check("importer filter", "*.qml" in h.IMPORTER_STRINGS[103]
      and "*.txt;*.Q" in h.IMPORTER_STRINGS[103])
check("importer wizard steps", h.IMPORTER_WIZARD["steps"][0].endswith("添加腳本")
      and h.IMPORTER_WIZARD["buttons"] == ("增加腳本", "增加資料夾", "移除", "全部移除"))
check("importer args", h.parse_importer_args(
    ["/file:C:\\a.Q", "/INSTALL", "/currentfolder"]) ==
    {"help": False, "install": True, "current_folder": True,
     "file": "C:\\a.Q", "import": None})
check("importer args help/import", h.parse_importer_args(["/?", "/import:x.qml"])["help"]
      and h.parse_importer_args(["/import:x.qml"])["import"] == "x.qml")
check("importer conflict ignore semantics",
      "放棄導入當前腳本，請選擇“忽略”" in h.importer_conflict_text("a.Q"))
log = h.format_import_log("a.Q", "QMScript\\a.Q", 12, 3, 1,
                          [(1, "skip", "x"), (2, "ok", "y", "z"),
                           (3, "fail", "w"), (4, "unknown", "v")])
check("import log format", "開始導入:a.Q" in log and "第1行:不用轉換:x" in log
      and "第2行:y ==> z" in log and "第3行:轉換失敗:w" in log
      and "第4行:不能識別:v" in log and "用時12毫秒，轉換成功3條，轉換失敗1條" in log
      and log.endswith("-" * 84))
check("importer about", h.IMPORTER_WIZARD["about_version"] == "Import 1.0 版"
      and h.IMPORTER_WIZARD["file_version"] == "1.1.0.9541")

# update
check("updater error STRING105", h.UPDATER["error"] == "發生錯誤，檔更新失敗。")
check("updater profile", h.UPDATER["profile"] == "PatchUpgradeProfile.INI"
      and h.UPDATER["backup_suffix"] == ".bak")
check("upgrade messages", "最新版本" in h.upgrade_status_text("latest")
      and h.upgrade_status_text("???") == h.UPDATER["error"]
      and "#1027" in h.upgrade_status_text("bad_package"))

# wqm
check("wqm about", h.WQM["version"] == "1.20.691"
      and "網頁按鍵精靈" in h.WQM["copyright"])
check("wqm urls", h.WQM["urls"]["help"].endswith("wqm/help.htm")
      and "baidu.com/baidu?word=" in h.WQM["urls"]["baidu"])
check("wqm modes", h.WQM["modes"] == ("瀏覽模式", "開發模式", "運行模式")
      and h.WQM["tray_modes"][1] == "調試模式")
check("wqm bind script", h.wqm_bind_script("按鍵精靈9", "失敗").startswith(
    'ProcessID=Plugin.Web.Bind("按鍵精靈9.exe")') and "EndScript" in
    h.wqm_bind_script("x", "y"))
check("wqm record modes", h.WQM["record_modes"]["options"] ==
      ("記錄鍵盤操作", "記錄滑鼠點擊", "記錄滑鼠軌跡")
      and "FLASH" in h.WQM["record_modes"]["web"][1])
check("wqm ipc", "RefreshMacroList" in h.WQM["ipc"]
      and h.WQM["messages"]["already_running"] == "WQM正在運行！")

# HELP_TOPICS / STRING108 / translate fix
check("help topics", h.HELP_TOPICS["keyboard_howto"].endswith(
    "keyboard\\howtouse9.html") and h.HELP_TOPICS["chm"] == "qmacro.chm"
      and len(h.HELP_TOPICS) == 22)
check("normal view templates 77", len(t.NORMAL_VIEW_TEMPLATES) == 77
      and t.NORMAL_VIEW_TEMPLATES[0] == "按鍵"
      and t.NORMAL_VIEW_TEMPLATES[-1] == "設置模擬方式 ")
check("middle double click translate",
      t.translate_line("MiddleDoubleClick 2") == ("〈滑鼠〉中鍵雙擊，2次", "mouse")
      and "硬體模擬中鍵雙擊" in t.translate_line("MiddleDoubleClickH 1")[0])
spec = t.parse_editable("MiddleDoubleClick 3")
check("middle double click editable", spec and spec["extra"]["cmd"] ==
      "MiddleDoubleClick" and t.build_editable(spec, {"count": "5"}) ==
      "MiddleDoubleClick 5")
check("existing help intact", "FindPic" in h.get_help("FindPic")
      and h.get_help("不存在XYZ") == "")

print("\nPASS %d / FAIL %d" % (PASS, FAIL))
sys.exit(1 if FAIL else 0)
