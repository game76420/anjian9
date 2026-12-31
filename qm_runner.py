# -*- coding: utf-8 -*-
"""按鍵精靈9 Python 復刻版 — 小精靈執行器（繁體中文、純 tkinter、套用原版 UI icon）。

用法：python qm_runner.py [腳本.Q]
未指定時自動尋找同目錄的「腳本.Q」，或同目錄第一個 .Q 檔案。
"""
import glob
import os
import queue
import time
import sys
import threading

import tkinter as tk
from tkinter import ttk, messagebox

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from qm_tools import (FONT, FONT_SMALL, FONT_BOLD, FONT_TITLE, CODE_FONT,
                      COLOR_BG, COLOR_BLUE, COLOR_GREEN, COLOR_GREEN_LIGHT,
                      UiBridge, UserVarPanel,
                      parse_uservars_safe, hotkey_display, center_window,
                      HotkeyModeListener,
                      package_history_add, package_history_delete,
                      normalize_elf_type, elf_type_index, truthy_setting)

IMPORT_ERRORS = []
try:
    import qm_icons
except Exception:  # 缺 qm_icons.py 時退回純文字
    qm_icons = None
try:
    from qm_script import load_q, parse_key, normalize_hotkey
except Exception as _e:
    IMPORT_ERRORS.append("qm_script 載入失敗：%s" % _e)
    load_q = parse_key = None
    normalize_hotkey = lambda vk, mod=0: (0, 0)  # noqa: E731
try:
    from qm_engine import QMEngine
except Exception as _e:
    IMPORT_ERRORS.append("qm_engine 載入失敗：%s" % _e)
    QMEngine = None
try:
    import qm_designer
except Exception as _e:
    IMPORT_ERRORS.append("qm_designer 載入失敗：%s" % _e)
    qm_designer = None
try:
    from qm_win32 import (Backend, HotkeyListener, hotkey_beep,
                           read_hotkey_beep)
except Exception as _e:
    IMPORT_ERRORS.append("qm_win32 載入失敗：%s" % _e)
    Backend = HotkeyListener = None
    hotkey_beep = read_hotkey_beep = None


# ---------------------------------------------------------------- 整個關閉停止腳本
# Step13（chang 實測）：整個關閉後應該停止腳本。舊 _close 只送 stop 就
# bridge.close()+root.destroy()，不 join 執行緒；引擎若卡在 UiBridge 的
# MessageBox/InputBox/call_in_main 等待（event.wait 無逾時），bridge 關閉
# 後佇列永遠沒人處理，執行緒殘留。以下 helper 供主視窗（按鍵精靈9.py）
# 與小精靈共用同一條關閉路徑：先停、join 限時等待（期間 pump GUI 讓
# bridge 處理收尾請求、反覆重送 stop），逾時仍殘留則由 main() 在
# mainloop 結束後強制結束程序，保證無殘留執行緒/hook。
SHUTDOWN_JOIN_TIMEOUT = 3.0


def _safe_int(value, fallback=0):
    if isinstance(value, bool):
        return fallback
    try:
        return int(float(str(value).strip())) if isinstance(value, str) \
            else int(value)
    except (TypeError, ValueError, OverflowError):
        return fallback


def engine_child_threads(engine):
    """引擎 BeginThread 子執行緒清單（engine._threads 的 ctx.thread）。"""
    threads = []
    _map = getattr(engine, "_threads", {})
    _ctxs = list(_map.values()) if isinstance(_map, dict) else \
        list(_map) if isinstance(_map, (list, tuple)) else []
    for ctx in _ctxs:
        thread = getattr(ctx, "thread", None)
        if thread is not None:
            threads.append(thread)
    return threads


def _stop_engine(engine):
    if engine is None:
        return
    try:
        engine.stop()   # 含 BeginThread 子執行緒 ctx.stop_event（qm_engine）
    except Exception:
        pass


def join_threads(threads, timeout=SHUTDOWN_JOIN_TIMEOUT, pump=None,
                 restop=None):
    """限時 join 全部執行緒；pump() 處理 GUI 事件（bridge 收尾），
    restop() 反覆重送停止（防 engine.run() 開頭清掉 stop_event 的競態、
    OnScriptExit 清 stop）。回傳逾時仍存活的執行緒清單。"""
    current = threading.current_thread()
    # 清單15C：timeout 非數字/inf/nan、threads 含不可雜湊/非執行緒
    # 原崩潰或永遠等待；只接受有 is_alive/join 的物件
    try:
        timeout = float(timeout)
    except (TypeError, ValueError):
        timeout = SHUTDOWN_JOIN_TIMEOUT
    if timeout != timeout or timeout == float("inf"):
        timeout = SHUTDOWN_JOIN_TIMEOUT
    _seen = set()
    pending = []
    for t in threads or []:
        if t is None or t is current or id(t) in _seen:
            continue
        if not (hasattr(t, "is_alive") and hasattr(t, "join")):
            continue
        _seen.add(id(t))
        pending.append(t)
    deadline = time.monotonic() + max(0.0, timeout)
    while True:
        pending = [t for t in pending if t.is_alive()]
        if not pending or time.monotonic() >= deadline:
            return pending
        if restop is not None:
            try:
                restop()
            except Exception:
                pass
        for thread in pending:
            thread.join(timeout=0.02)
        if pump is not None:
            try:
                pump()
            except Exception:
                pass


def shutdown_engine_threads(pairs, timeout=SHUTDOWN_JOIN_TIMEOUT,
                            pump=None, extra_threads=()):
    """停止並等待多組 (engine, thread[, stop_flag])。

    先設 stop_flag＋engine.stop()（含 BeginThread 子執行緒），再於總
    逾時內 join 主執行緒與子執行緒；等待期間 pump GUI 並反覆重送 stop。
    回傳逾時仍存活的執行緒清單（空清單＝全部已結束）。"""
    engines = []
    threads = list(extra_threads or ()) if isinstance(
        extra_threads, (list, tuple)) else []
    if isinstance(pairs, (str, bytes)) or not isinstance(
            pairs, (list, tuple)):
        pairs = []
    for pair in pairs:
        if isinstance(pair, (str, bytes)) or not hasattr(pair, "__len__"):
            continue
        engine = pair[0] if len(pair) > 0 else None
        thread = pair[1] if len(pair) > 1 else None
        stop_flag = pair[2] if len(pair) > 2 else None
        if stop_flag is not None:
            try:
                stop_flag.set()
            except Exception:
                pass
        if engine is not None:
            engines.append(engine)
            _stop_engine(engine)
        if thread is not None:
            threads.append(thread)

    def restop():
        for engine in engines:
            _stop_engine(engine)
            for child in engine_child_threads(engine):
                if child not in threads:
                    threads.append(child)

    restop()
    return join_threads(threads, timeout=timeout, pump=pump, restop=restop)


def listener_threads(listener):
    """熱鍵/托盤/錄製 listener 的背景執行緒（含內層 listener）。"""
    threads = []
    seen = set()
    stack = [listener]
    while stack:
        obj = stack.pop()
        if obj is None or id(obj) in seen:
            continue
        seen.add(id(obj))
        thread = getattr(obj, "_thread", None)
        if thread is not None:
            threads.append(thread)
        stack.append(getattr(obj, "_inner", None))
    return threads


def residual_threads():
    """主執行緒以外仍存活的執行緒（關閉後檢查殘留用）。"""
    main_thread = threading.main_thread()
    return [t for t in threading.enumerate()
            if t is not main_thread and t.is_alive()]


def force_exit_if_residual():
    """mainloop 已結束但仍有殘留執行緒（卡在插件/後端呼叫、OnScriptExit
    長迴圈等 stop 送不到的情況）時強制結束程序，避免關閉後腳本/hook
    繼續跑、托盤圖示殘留。正常全部停止時不動作。"""
    if residual_threads():
        os._exit(0)


def resource_base():
    """資源目錄：PyInstaller 單檔 exe 時為 sys._MEIPASS 解壓目錄，
    一般執行為 qm_runner.py 所在目錄（小精靈.ini/scripts/image 在此）。"""
    return getattr(sys, "_MEIPASS", None) or \
        os.path.dirname(os.path.abspath(__file__))


# ---------------------------------------------------------------- 清單32D
# 留言頁／廣告呈現／TrialTime（證據 evidence31_shield_elf.md §4-§6、
# evidence30_elf.md §2-§4、evidence28_ui.md §2/§4；原版僅靜態分析）。
# 免費開源版原則：廣告與留言只做本機呈現，不連原版伺服器
# （ad.vrbrothers.com／c.nishuoa.com leaveword 皆不連線），
# 無證據處明標「未解／推定」，不自創原版規則。
#
# 留言頁【證實】：主程式 STRING 62228「顯示留言頁面」／62229 說明，
# 方案鍵 ShowMessagePage 預設 0；模板 DIALOG 154「留言」
# （WebBrowser id1059）、BTabMessage 工廠未保護區無 caller。
# 清單44 補證（evidence44_ad_message §3）：OnInitDialog 0x40bab0
# 成員 +0x90 為空彈 STRING 62055「請先註冊本軟體再使用！」return 0
# 不載入；非空才 Navigate 留言頁，載入後把成員值寫入頁面元素 arg
# 的 value。成員語意推定小精靈編號/註冊身分、填入端與
# ShowMessagePage 傳入方式/加入條件/分頁順序【未解】。故本版：
# 僅作者勾選才加「留言」頁（順序置聲明頁後為復刻選擇），無編號
# 時頁內明標 62055 與原版不載入差異，但不阻擋本機留言。
MESSAGE_PAGE_TITLE = "留言"  # DIALOG 154 標題
MESSAGE_PAGE_DESC = ("開啟小精靈的留言功能，會在小精靈中新增一個留言"
                     "標籤頁，小精靈使用者可以在標籤頁中添加留言，"
                     "並發送到小精靈後臺。")  # STRING 62229 全文
MESSAGE_PAGE_REGISTER_TEXT = "請先註冊本軟體再使用！"  # STRING 62055
MESSAGE_PAGE_URL = "http://c.nishuoa.com/vrb/leaveword.aspx"  # 僅記錄，不連線
# 清單34D 補證：OnInitDialog 0x40bab0 以 strcmp(成員字串, 空字串
# 哨兵 0x529ba0) 判空——成員為空彈 STRING 62055 不載入，非空才
# Navigate 上列 URL（無 query 參數）；頁面載入後 0x40b880 把
# 成員值寫入頁面元素 arg 的 value 屬性（"arg" 0x51e458／
# UTF-16 "value" 0x51e45c）。成員由建立端（保護區）填入，
# 語意推定為小精靈編號/註冊身分，未證實。本版不連線、不送 arg。
MESSAGE_PAGE_ARG_ELEMENT = "arg"
MESSAGE_PAGE_ARG_ATTRIBUTE = "value"
MESSAGE_PAGE_NOTE = ("免費開源版：留言只保存在本機，不連原版留言伺服器、"
                     "不發送到小精靈後臺。原版留言頁加入條件與註冊"
                     "檢查語意未解（保護區），本頁僅依作者勾選"
                     "「顯示留言頁面」呈現。")
MESSAGE_LOCAL_FILENAME = "留言_本機.txt"  # 復刻本機檔名，非原版證據

# 廣告 XML【證實，evidence31 §4】：ads/ad/title/curl 為子元素
# （title/curl 取子元素文字）；desc/clickurl/url/newswndurl/title/
# downloadurl/ver/adurl/begintime/endtime 為屬性。第二階段
# ad/title 文字轉寫為 bro_ads 的 desc 屬性、ad/curl 轉寫為
# clickurl 屬性；adurl 屬性原為第二階段 XML 來源 URL——本版不抓取。
# 清單35/44 定版：六分類元素名與選筆證實（pop/banner/
# newswndad 隨機、bro_ads 依序、othersoft/staticad 第一筆）；
# 根元素名不檢查、只遍歷根子元素按分類名比對，未知/巢狀不收。
# begintime/endtime 任一空保留【證實】，兩者皆非空才比對且
# begintime<=now<=endtime 兩端皆含【證實，evidence35】；日期
# 格式/無法解析行為/編碼【未解】，本機寬容解析明標推定。
AD_XML_ELEMENTS = ("ads", "ad", "title", "curl")
# 清單35D：第一階段六分類元素名解密證實（type0-5），根元素名
# 程式不檢查、只遍歷子元素按分類名比對；分類屬性/選筆見
# qm_help.AD_SCHEMA_35D。本機降級：六分類筆皆解析呈現，
# 不連線、不抓 adurl。
AD_CATEGORY_ELEMENTS = ("pop", "banner", "bro_ads", "newswndad",
                        "othersoft", "staticad")
AD_CATEGORY_TYPES = {name: i for i, name in enumerate(AD_CATEGORY_ELEMENTS)}
AD_PICK_RULES = {"pop": "random", "banner": "random",
                 "bro_ads": "sequential", "newswndad": "random",
                 "othersoft": "first", "staticad": "first",
                 "stage2_ad": "sequential"}  # 轉寫後為 bro_ads，依序推定
AD_XML_ATTRS = ("desc", "clickurl", "url", "newswndurl", "title",
                "downloadurl", "ver", "adurl", "begintime", "endtime")
# 本機廣告 XML 檔名為復刻約定（非原版證據）：原版 ad-mymacro.xml
# 為線上檔、adcon\ 為本地廣告目錄（字串證實、內容格式未解）。
AD_LOCAL_FILENAMES = ("ad.xml", "ad-mymacro.xml")
AD_LOCAL_NOTE = ("免費開源版：廣告只讀本機 XML 呈現，點擊不連原版"
                 "廣告伺服器，僅顯示連結文字。")

# TrialTime【證實】：BuildInfo 鍵 TrialTime 存在但 xref 0、模板無
# 此字串；試用文案單位只有分鐘（STRING 61984「試用10分鐘後會自動
# 失效…」、62000「您可以試用 %d分鐘…試用時間到了以後，軟體會
# 自動退出。」、61999 同義無數字、62063「正在試用。」）。
# 【推定（弱）】TrialTime 單位＝分鐘（%d 可能來自伺服器回應，
# 與 TrialTime 無關亦有可能）；格式/來源/計時起點/離線行為未解。
# 本版僅在作者明確設定 trial_time>0 時，依弱推定以分鐘計時、
# 到期照 62000 文案提示並自動退出；未設定（預設 0）不啟用，
# 亦不套用 61984 的固定 10 分鐘（可能為另一套無註冊碼試用）。
TRIAL_TIME_UNIT = "minute (inferred, weak evidence)"
TRIAL_TEXT_10MIN = "試用10分鐘後會自動失效，請在試用滿意後購買正版註冊碼！"
TRIAL_TEXT_TEMPLATE = ("您可以試用 %d分鐘 本軟體的全部功能。"
                       "試用時間到了以後，軟體會自動退出。")  # STRING 62000
TRIAL_TEXT_GENERAL = ("您現在可以試用本軟體的全部功能。當試用時間到了以後，"
                      "軟體會自動退出。註冊軟體之後將沒有試用時間限制")  # 61999
TRIAL_TEXT_RUNNING = "正在試用。"  # STRING 62063
TRIAL_TEXT_EXPIRED = "試用時間到了以後，軟體會自動退出。"  # 62000 後半句
TRIAL_UNIT_NOTE = "TrialTime 單位＝分鐘僅為弱推定（模板文案證據），非證實。"
# 清單34D 補證（仍未證實單位）：模板 .text 無 push 試用 STRING
# 61984/61999/62000/62058/62060/62063、無 push 60000/3600000，
# 主程式無 push 62034「設置的試用時間不正確！」；試用計時與
# 文案載入皆在 VMProtect 區，單位證據維持弱推定，不升級宣稱。
# 清單35 補證：全目錄（184 檔）TrialTime 僅主程式 BuildInfo
# 鍵一處、doc/whatsnew 無試用時間說明；模板雖匯入 SetTimer/
# KillTimer/GetTickCount，未保護區無 push 600000（10 分鐘毫秒）
# /60000/3600000，計時起點與到期判斷仍在保護區。到期行為
# 文案證實：試用時間到了自動退出（62000/61999）；帳號到期
# 則提示充值（62087/62103），兩者不同路徑，不混用。
TRIAL_EVIDENCE = {
    "key": "BuildInfo TrialTime（主程式鍵簇，xref 0；模板無此字串）",
    "unit": "分鐘僅弱推定（61984 固定10分鐘/62000 %d分鐘）",
    "source": "未解（本地無輸入欄；推定商業後臺/伺服器下發，"
              "SupportTrial 開關與試用註冊碼在後臺設置）",
    "expiry": "試用時間到了自動退出（STRING 62000/61999 證實文案）",
    "account_expiry": "帳號到期提示充值（62087/62103），非試用到期",
    "timer": "模板匯入 SetTimer/KillTimer/GetTickCount；"
             "未保護區無 600000/60000/3600000 立即數（清單35）",
}
# 小精靈三型【證實/推定/未解，清單30/35】：STRING 62018 三型
# 定義（免費帶廣告/會員可定制廣告與界面/商業增加註冊功能）；
# 隨附 mmt 僅免費型模板，MinorImageVersion 僅 0（免費）/2
# 兩值合法、2 對應哪型未解；MyMacroType 方案索引 0/1/2 與
# 三行順序對應為推定。whatsnew 證實：免費型製作需登錄論壇
# 帳號、會員製作新增去廣告、會員註冊後免費型默認去廣告。
# ShowAD 僅型別判定 0x48b610 回傳 2 時可為 0（證實機制，
# 回傳值與型名對應未解），故本版不依 elf_type 改廣告/註冊
# 行為，只記錄型別供說明，避免無證據自創差異。
ELF_TYPE_EVIDENCE = {
    "free": "免費型（免費使用；帶兄弟軟體廣告條）",
    "member": "會員型（會員使用；可自己定制廣告條和界面）",
    "commerce": "商業型（申請使用；增加了小精靈註冊功能）",
    "minor_image_version": "模板僅 0/2 合法，免費型=0；2 對應未解",
    "whatsnew": "免費型需登錄論壇帳號製作；會員去廣告；"
                "會員註冊後免費型默認去廣告（doc/whatsnew.txt）",
    "inner_use_key": "/mmt/InnerUse.key 缺檔時停用小精靈類型"
                     "（PrivateType）與百寶箱專版欄位（清單35 定版）",
}


ELF_TEMPLATE_MINOR_VALID = (0, 2)
ELF_TEMPLATE_TYPE_ERROR = "#1007：您的小精靈模版類型不正確，無法使用！"


def template_minor_image_version_plan(value):
    """模板 MinorImageVersion 判定（清單44）：舊主程式僅 0/2
    合法、其他報 STRING 62152；2 啟用商業附加設置群組，但
    2 對應會員/商業哪型【未解】，不命名。新版 .mtx 同值 0，
    新主程式判型在保護區未解。"""
    try:
        minor = int(value)
    except (TypeError, ValueError, OverflowError):
        minor = None
    valid = minor in ELF_TEMPLATE_MINOR_VALID
    return {"minor_image_version": minor, "valid": valid,
            "commercial_group_enabled": minor == 2,
            "type_name": "免費型" if minor == 0 else "",
            "error_text": "" if valid else ELF_TEMPLATE_TYPE_ERROR,
            "note": "2 對應型名未解；僅證實啟用商業附加設置群組"}


def elf_type_plan(config):
    """小精靈型別計畫（純邏輯）：正規化 free/member/commerce
    （英文常數/MyMacroType 索引/中文全稱；索引順序推定明標），
    回傳證據說明；不依型別改變廣告/註冊行為（對應未解）。"""
    config = config if isinstance(config, dict) else {}
    elf_type = normalize_elf_type(config.get("elf_type", ""))
    return {"elf_type": elf_type,
            "index": elf_type_index(elf_type) if elf_type else None,
            "label": ELF_TYPE_EVIDENCE.get(elf_type, ""),
            "index_mapping": "MyMacroType 0/1/2=免費/會員/商業為推定",
            "minor_image_version": ELF_TYPE_EVIDENCE[
                "minor_image_version"],
            "behavior": "不依型別改廣告/註冊（原版對應未解）"}


def _truthy(value):
    """ini/extra 開關值正規化：1/True/\"1\"/\"true\" 為真，其餘為假。"""
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return value != 0
    return str(value or "").strip().lower() in ("1", "true", "yes", "on")


def show_message_page_enabled(config):
    """留言頁是否呈現（純邏輯）：作者勾選才顯示，預設關
    （ShowMessagePage 預設 0 證實；加入條件未解，見上方明標）。"""
    config = config if isinstance(config, dict) else {}
    if "show_message_page" in config:
        return _truthy(config.get("show_message_page"))
    extra = config.get("extra") or {}
    if isinstance(extra, dict):
        for key in ("show_message_page", "ShowMessagePage"):
            if key in extra:
                return _truthy(extra.get(key))
    return False


def message_page_plan(config):
    """留言頁呈現計畫（純邏輯，清單44）：作者勾選才顯示；
    原版成員 +0x90 空時彈 STRING 62055 不載入（證實），成員
    語意推定編號/註冊身分。本機降級不阻擋留言，但無編號時
    明標註冊閘門差異；不連原版伺服器、不送 arg。"""
    config = config if isinstance(config, dict) else {}
    extra = config.get("extra") if isinstance(config.get("extra"), dict) else {}
    identity = ""
    for source in (config, extra):
        for key in ("elf_number", "commerce_id", "MMID", "mmid"):
            if str(source.get(key) or "").strip():
                identity = str(source.get(key)).strip()
                break
        if identity:
            break
    register_required = not identity
    return {"show": show_message_page_enabled(config),
            "title": MESSAGE_PAGE_TITLE,
            "desc": MESSAGE_PAGE_DESC,
            "note": MESSAGE_PAGE_NOTE,
            "url": MESSAGE_PAGE_URL,
            "arg_element": MESSAGE_PAGE_ARG_ELEMENT,
            "arg_attribute": MESSAGE_PAGE_ARG_ATTRIBUTE,
            "register_text": MESSAGE_PAGE_REGISTER_TEXT,
            "identity": identity,
            "register_required": register_required,
            "gate_text": (MESSAGE_PAGE_REGISTER_TEXT +
                          "（原版無註冊身分時不載入留言頁；"
                          "本機版明標差異，留言只存本機）"
                          if register_required else ""),
            "connect_server": False}


def format_local_message(text, stamp=""):
    """本機留言一筆的存檔格式（復刻約定）；空白回空字串。"""
    text = str(text or "").strip()
    if not text:
        return ""
    return ("[%s] %s" % (stamp, text)) if stamp else text


def append_local_message(path, text, stamp=""):
    """留言存本機檔（append，utf-8）；成功回該行，空白/失敗回 ''。"""
    line = format_local_message(text, stamp)
    if not line or not path:
        return ""
    try:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(line + "\n")
    except OSError:
        return ""
    return line


def load_local_messages(path):
    """讀本機留言清單；無檔/讀失敗回 []。"""
    try:
        with open(path, encoding="utf-8") as fh:
            return [ln.rstrip("\n") for ln in fh if ln.strip()]
    except OSError:
        return []


def parse_ad_xml(text):
    """解析小精靈廣告 XML（清單44，evidence44_ad_message §1）。

    第一階段只認根子元素六分類（pop/banner/bro_ads/newswndad/
    othersoft/staticad），未知元素/巢狀/根元素本身不收；第二階段
    只認 ads/ad（根為 ads 或根子元素 ads），title/curl 子元素
    文字轉寫 desc/clickurl。回傳每筆含 category/type 與屬性；
    解析失敗回 []，不抓 adurl。text 可為 str 或 bytes（bytes 交
    ElementTree 依 XML 宣告編碼解析，本機寬容非原版證據）。"""
    import xml.etree.ElementTree as ET
    try:
        if isinstance(text, (bytes, bytearray)):
            root = ET.fromstring(bytes(text))
        else:
            root = ET.fromstring(str(text))
    except Exception:
        return []

    def _tag(elem):
        return elem.tag.rsplit("}", 1)[-1] if isinstance(elem.tag, str) else ""

    def _item(elem, category):
        item = {k: (elem.get(k) or "").strip() for k in AD_XML_ATTRS}
        item.update({"category": category,
                     "type": AD_CATEGORY_TYPES.get(category),
                     "curl": ""})
        return item

    ads = []
    containers = [root] if _tag(root) == "ads" else [
        child for child in root if _tag(child) == "ads"]
    for ads_elem in containers:
        for elem in ads_elem:
            if _tag(elem) != "ad":
                continue
            item = _item(elem, "stage2_ad")
            for child in elem:
                if _tag(child) in ("title", "curl"):
                    item[_tag(child)] = (child.text or "").strip()
            # 第二階段轉寫證實：title->desc、curl->clickurl
            if item["title"] and not item["desc"]:
                item["desc"] = item["title"]
            if item["curl"] and not item["clickurl"]:
                item["clickurl"] = item["curl"]
            ads.append(item)
    for elem in root:
        category = _tag(elem)
        if category in AD_CATEGORY_ELEMENTS:
            ads.append(_item(elem, category))
    return ads


_AD_TIME_FORMATS = ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M",
                    "%Y/%m/%d %H:%M:%S", "%Y/%m/%d %H:%M",
                    "%Y-%m-%d", "%Y/%m/%d",
                    "%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M",
                    "%m/%d/%Y %H:%M:%S", "%m/%d/%Y %H:%M",
                    "%m/%d/%Y")


def parse_ad_time(value):
    """begintime/endtime 解析（純邏輯）：原版 COleDateTime locale
    解析、格式未證實；本機接受常見寫法，失敗/空回 None。
    日期-only 為當日 00:00（與 COleDateTime 一致推定）。"""
    import datetime
    text = str(value or "").strip()
    if not text:
        return None
    for fmt in _AD_TIME_FORMATS:
        try:
            return datetime.datetime.strptime(text, fmt)
        except ValueError:
            continue
    return None


def ad_time_status(item, now=None):
    """廣告有效期狀態（清單44）：active/retained_empty/
    retained_unparseable/expired。任一空保留、兩端皆含證實；
    無法解析保留為推定並與空值分開記錄。"""
    import datetime
    item = item if isinstance(item, dict) else {}
    begin_raw = str(item.get("begintime") or "").strip()
    end_raw = str(item.get("endtime") or "").strip()
    if not begin_raw or not end_raw:
        return "retained_empty"
    begin, end = parse_ad_time(begin_raw), parse_ad_time(end_raw)
    if begin is None or end is None:
        return "retained_unparseable"
    if now is None:
        now = datetime.datetime.now()
    return "active" if begin <= now <= end else "expired"


def ad_time_active(item, now=None):
    """廣告是否保留呈現：expired 以外皆保留（見 ad_time_status）。"""
    return ad_time_status(item, now) != "expired"


def ad_display_item(item):
    """一筆廣告的本機呈現欄位（清單44 逐類明標降級）：
    pop/banner 不開啟/不抓圖只顯示 url；bro_ads/stage2 顯示
    desc；newswndad 顯示 title+newswndurl；othersoft 顯示
    title+ver+downloadurl 不下載；staticad 明標 adurl 不抓取。
    title+desc 拼接為復刻呈現，非原版證據。"""
    item = item if isinstance(item, dict) else {}
    category = str(item.get("category") or "")
    title = str(item.get("title") or "").strip()
    desc = str(item.get("desc") or "").strip()
    url = str(item.get("url") or "").strip()
    clickurl = str(item.get("clickurl") or item.get("curl") or "").strip()
    link, display = clickurl, ""
    if category == "pop":
        link = url or clickurl
        display = "彈出廣告（本機不開啟）" + ("：%s" % link if link else "")
    elif category == "banner":
        link = url or clickurl
        display = desc or title or (
            "橫幅廣告（本機不抓圖）" + ("：%s" % link if link else ""))
    elif category == "newswndad":
        link = str(item.get("newswndurl") or "").strip() or clickurl
        display = title or desc or "新聞視窗廣告（本機不開啟）"
        if link:
            display += "（本機不開啟：%s）" % link
    elif category == "othersoft":
        link = str(item.get("downloadurl") or "").strip() or clickurl
        display = title or desc or "其他軟體廣告（本機不下載）"
        if item.get("ver"):
            display += " 版本 %s" % str(item.get("ver")).strip()
        if link:
            display += "（本機不下載：%s）" % link
    elif category == "staticad":
        link = str(item.get("adurl") or "").strip()
        display = "（廣告來源 adurl，本機版不連伺服器抓取）"
        if link:
            display += "：%s" % link
    else:
        link = clickurl or url
        display = title or desc
        if title and desc and desc != title:
            display = "%s－%s" % (title, desc)
        if not display and item.get("adurl"):
            display = "（廣告來源 adurl，本機版不連伺服器抓取）"
    return {"category": category,
            "type": item.get("type", AD_CATEGORY_TYPES.get(category)),
            "title": title, "desc": desc, "clickurl": link,
            "display": display}


def ad_display_items(items):
    """可呈現廣告清單：濾掉無顯示文字且無連結的空筆。"""
    out = []
    for item in items or []:
        disp = ad_display_item(item)
        if disp["display"] or disp["clickurl"]:
            out.append(disp)
    return out


def select_ad_items(items, rng=None, sequence_index=0):
    """依六分類選筆規則各選一筆（清單44 證實）：pop/banner/
    newswndad 隨機、bro_ads/stage2 依序（sequence_index 輪播，
    間隔未解）、othersoft/staticad 第一筆。回傳
    {category: display_item}。"""
    if rng is None:
        import random
        rng = random
    grouped = {}
    for disp in ad_display_items(items):
        grouped.setdefault(disp["category"] or "bro_ads", []).append(disp)
    selected = {}
    for category, group in grouped.items():
        rule = AD_PICK_RULES.get(category, "random")
        if rule == "first":
            selected[category] = group[0]
        elif rule == "sequential":
            try:
                idx = int(sequence_index)
            except (TypeError, ValueError, OverflowError):
                idx = 0
            selected[category] = group[idx % len(group)]
        else:
            selected[category] = group[rng.randrange(len(group)) % len(group)]
    return selected


def pick_ad_item(items, rng=None, sequence_index=0):
    """選一筆供廣告區呈現：先依分類選筆，再以文字條 bro_ads/
    stage2 優先（廣告區為文字條的復刻呈現選擇），其次 banner/
    newswndad/othersoft/pop，staticad 僅來源明標最後。無分類
    的舊呼叫維持隨機選一筆。"""
    disp_items = ad_display_items(items)
    if not disp_items:
        return None
    if not any(d["category"] for d in disp_items):
        if rng is None:
            import random
            rng = random
        return disp_items[rng.randrange(len(disp_items)) % len(disp_items)]
    selected = select_ad_items(items, rng=rng,
                                sequence_index=sequence_index)
    for category in ("bro_ads", "stage2_ad", "banner", "newswndad",
                     "othersoft", "pop", "staticad"):
        if category in selected:
            return selected[category]
    return next(iter(selected.values()))


def ad_click_plan(item):
    """廣告點擊行為（純邏輯）：本機顯示分類/文字/連結，不開啟
    連結、不連原版伺服器（免費開源版明標）。"""
    disp = ad_display_item(item)
    lines = [disp["display"] or "（無廣告文字）"]
    if disp["category"]:
        lines.append("分類：%s（本機降級呈現）" % disp["category"])
    if disp["clickurl"]:
        lines.append("連結：%s" % disp["clickurl"])
    lines.append(AD_LOCAL_NOTE)
    return {"action": "local", "connect_server": False,
            "category": disp["category"], "text": "\n".join(lines)}


def show_ad_enabled(config):
    """ShowAD 開關正規化（字串 "0" 亦關閉，清單44 G7）。"""
    config = config if isinstance(config, dict) else {}
    return truthy_setting(config.get("show_ad", 1))


def load_ad_items(config=None, base_dirs=None):
    """讀本機廣告 XML（不連網，清單44）：ad.xml、ad-mymacro.xml、
    adcon/*.xml（復刻約定）；以 bytes 解析尊重 XML 宣告編碼，
    無宣告退 utf-8→gbk→big5（本機寬容）。全過期續找下一檔；
    UserBanner 自定義廣告條以本機文字併入。回傳 (items, 來源)。"""
    config = config if isinstance(config, dict) else {}
    if not show_ad_enabled(config):
        return [], ""
    extra = config.get("extra") if isinstance(config.get("extra"), dict) else {}
    user_banner = str(config.get("user_banner") or config.get("ad_banner")
                      or extra.get("UserBanner") or extra.get("ad_banner")
                      or "").strip()
    banner_item = ({"category": "banner", "type": 1, "desc": user_banner,
                    "title": "", "url": "", "clickurl": "", "curl": "",
                    "newswndurl": "", "downloadurl": "", "ver": "",
                    "adurl": "", "begintime": "", "endtime": ""}
                   if user_banner else None)
    folders = list(base_dirs or [])
    if config.get("ini_dir"):
        folders.append(config["ini_dir"])
    folders.append(resource_base())
    for folder in dict.fromkeys(folders):
        candidates = [os.path.join(folder, name)
                      for name in AD_LOCAL_FILENAMES]
        candidates += sorted(glob.glob(
            os.path.join(folder, "adcon", "*.xml")))
        for path in candidates:
            if not os.path.isfile(path):
                continue
            try:
                with open(path, "rb") as fh:
                    raw = fh.read()
            except OSError:
                continue
            items = parse_ad_xml(raw)
            if not items:
                for encoding in ("utf-8", "gbk", "big5"):
                    try:
                        items = parse_ad_xml(raw.decode(encoding))
                    except (UnicodeDecodeError, LookupError):
                        continue
                    if items:
                        break
            active = [it for it in items if ad_time_active(it)]
            if active:
                return ([banner_item] + active if banner_item else active), path
    if banner_item:
        return [banner_item], "UserBanner（本機自定義廣告條）"
    return [], ""


def trial_plan(config):
    """TrialTime 行為計畫（純邏輯，清單44）：作者明確 trial_time>0
    才啟用本機計時，單位分鐘弱推定明標；support_trial 勾選但
    無分鐘數只記錄開關（原版後臺試用註冊碼，本版不連線）不
    計時。config 明確 trial_time（含 0）優先於 extra，明確 0
    可停用；負值標 invalid 不啟用。"""
    config = config if isinstance(config, dict) else {}
    extra = config.get("extra") if isinstance(config.get("extra"), dict) else {}
    support = truthy_setting(config.get("support_trial")) or \
        truthy_setting(extra.get("support_trial")) or \
        truthy_setting(extra.get("SupportTrial"))
    if "trial_time" in config:
        raw = config.get("trial_time")
    elif "trial_time" in extra:
        raw = extra.get("trial_time")
    elif "TrialTime" in extra:
        raw = extra.get("TrialTime")
    else:
        raw = 0
    invalid = isinstance(raw, bool)
    try:
        minutes = int(float(raw))
    except (TypeError, ValueError, OverflowError):
        minutes, invalid = 0, True
    if minutes < 0:
        invalid = True
    if invalid or minutes <= 0:
        return {"enabled": False, "minutes": 0, "duration_seconds": 0,
                "support_trial": support, "invalid": invalid,
                "start_text": "", "running_text": "",
                "expired_text": "", "unit_note": TRIAL_UNIT_NOTE,
                "evidence": TRIAL_EVIDENCE, "expiry_action": "none",
                "note": ("試用時間不正確（STRING 62034），未啟用。"
                         if invalid else
                         "已勾支援小精靈試用，但未設定試用分鐘數；"
                         "原版由後臺試用註冊碼設置，本版不連線、"
                         "不計時。" if support else "")}
    return {"enabled": True, "minutes": minutes,
            "duration_seconds": minutes * 60,
            "support_trial": True, "invalid": False, "note": "",
            "start_text": TRIAL_TEXT_TEMPLATE % minutes,
            "running_text": TRIAL_TEXT_RUNNING,
            "expired_text": TRIAL_TEXT_EXPIRED,
            "unit_note": TRIAL_UNIT_NOTE,
            "evidence": TRIAL_EVIDENCE,
            "expiry_action": "auto_exit"}


def trial_expired(elapsed_seconds, config):
    """試用是否到期（純邏輯）：未啟用恆 False；啟用且經過秒數
    >= 推定分鐘數*60 為到期（自動退出，STRING 62000）。"""
    plan = trial_plan(config)
    if not plan["enabled"]:
        return False
    try:
        elapsed = float(elapsed_seconds)
    except (TypeError, ValueError, OverflowError):
        return False
    return elapsed >= plan["duration_seconds"]


def load_elf_config(script_path=None, base_dir=None):
    """讀取小精靈.ini（製作小精靈時寫入，DIALOG 352/353 設定）。

    回傳 dict：name/elf_title/description/include_ui、auto_run_enabled
    （舊 ini 無此鍵時以秒數>0 推定）、auto_run_seconds、stop_hotkey(_mod)
    （默認中止熱鍵，製作預設 F12=123）、scripts=[{name,path 絕對路徑}]
    多腳本清單、selected_index 選中序號、history_version(s)、
    icon_file、elf_type、build_mode、extra（更多設置）、has_ini。
    尋找順序：base_dir → 腳本所在目錄 → resource_base()（exe 內嵌）。
    """
    import configparser
    import json
    config = {"name": "", "elf_title": "", "description": "",
              "include_ui": 1, "auto_run_enabled": 0, "auto_run_seconds": 0,
              "stop_hotkey": 0, "stop_hotkey_mod": 0,
              "begin_hotkey": 121, "begin_hotkey_mod": 0,
              "pause_hotkey": 0, "pause_hotkey_mod": 0,
              "selected_index": 0, "scripts": [],
              "history_version": "1", "history_versions": ["1"],
              "icon_file": "", "tray_icon_file": "", "elf_type": "",
              "build_mode": "zip", "extra": {}, "has_ini": False,
              "shield_ask": 1, "shield_default": 0, "show_ad": 1,
              "hide_setting_page": 0, "hide_script_page": 0,
              "trial_time": 0, "show_message_page": 0,
              "support_trial": 0, "trial_invalid": False,
              "user_banner": "", "elf_number": "", "ini_dir": "",
              "hotkey_mode": 0}
    folders = []
    if base_dir:
        folders.append(os.path.abspath(base_dir))
    if script_path:
        folders.append(os.path.dirname(os.path.abspath(script_path)))
    folders.append(resource_base())
    path = ini_dir = None
    for folder in dict.fromkeys(folders):
        cand = os.path.join(folder, "小精靈.ini")
        if os.path.isfile(cand):
            path, ini_dir = cand, folder
            break
    if not path:
        return config
    parser = configparser.RawConfigParser()
    try:
        if not parser.read(path, encoding="utf-8"):
            return config
        if not parser.has_section("Elf"):
            # 清單26：只有原版 BuildInfo 段時以其鍵 fallback
            # （AutoRun/AutoRunTime/EndHotkey/EndHotkeyMod/
            # MainWndTitle/TrialTime，主程式字串 @0x433d84-0x433e24）
            if not parser.has_section("BuildInfo"):
                return config
            config["has_ini"] = True
            config["ini_dir"] = ini_dir
            config["elf_title"] = parser.get(
                "BuildInfo", "MainWndTitle", fallback="").strip()
            config["name"] = config["elf_title"]
            def _bi_int(key, fallback=0):
                try:
                    return int(float(parser.get(
                        "BuildInfo", key, fallback=str(fallback))
                        or fallback))
                except (TypeError, ValueError, OverflowError):
                    return fallback
            config["auto_run_seconds"] = min(
                3600, max(0, _bi_int("AutoRunTime")))
            config["auto_run_enabled"] = 1 if _bi_int("AutoRun") else 0
            config["stop_hotkey"], config["stop_hotkey_mod"] = \
                normalize_hotkey(_bi_int("EndHotkey"),
                                 _bi_int("EndHotkeyMod"))
            config["show_ad"] = 1 if _bi_int("ShowAD", 1) else 0
            config["elf_number"] = parser.get(
                "BuildInfo", "MMID", fallback="").strip()
            if parser.has_option("BuildInfo", "TrialTime"):
                _raw_trial = parser.get("BuildInfo", "TrialTime")
                try:
                    _trial_val = int(float(_raw_trial))
                    if _trial_val < 0:
                        raise ValueError
                    config["trial_time"] = _trial_val
                except (TypeError, ValueError, OverflowError):
                    config["trial_time"] = 0
                    config["trial_invalid"] = True
                config["support_trial"] = 1 if config["trial_time"] else 0
            # BuildInfo 鍵簇原無 ShowMessagePage（證實）；此鍵
            # 若出現為復刻傳入方式，加入條件未解明標（清單32D）
            config["show_message_page"] = 1 if _bi_int(
                "ShowMessagePage") else 0
            return config
    except Exception:
        return config
    config["has_ini"] = True
    config["ini_dir"] = ini_dir

    def _get(key, fallback=""):
        return parser.get("Elf", key, fallback=fallback)

    def _int(key, fallback=0):
        try:
            return int(float(_get(key, str(fallback)) or fallback))
        except (TypeError, ValueError, OverflowError):
            return fallback

    config["name"] = _get("name").strip()
    config["elf_title"] = _get("elf_title").strip() or config["name"]
    config["description"] = _get("description")
    config["include_ui"] = 1 if _int("include_ui", 1) else 0
    # 自動執行秒數上限 3600（製作端驗證，清單14b 第29項）；
    # 損壞 ini 原可寫 999999 秒倒數像永遠不執行
    config["auto_run_seconds"] = min(
        3600, max(0, _int("auto_run_seconds", 0)))
    if parser.has_option("Elf", "auto_run_enabled"):
        config["auto_run_enabled"] = 1 if _int("auto_run_enabled", 0) else 0
    else:   # 舊版 ini：秒數>0 即自動執行
        config["auto_run_enabled"] = 1 if config["auto_run_seconds"] > 0 else 0
    # 清單9：小精靈.ini 中止熱鍵正規化（滑鼠碼保留、mod 遮罩）
    config["stop_hotkey"], config["stop_hotkey_mod"] = normalize_hotkey(
        _int("stop_hotkey", 0), _int("stop_hotkey_mod", 0))
    config["history_version"] = _get("history_version", "1") or "1"
    config["history_versions"] = list(dict.fromkeys(
        v.strip() for v in _get("history_versions", "").split(",")
        if v.strip())) or [config["history_version"]]
    config["icon_file"] = _get("icon_file")
    config["tray_icon_file"] = _get("tray_icon_file")
    config["elf_type"] = normalize_elf_type(_get("elf_type")) or _get("elf_type")
    # 清單28 神盾詢問（原版模板 STRING 62003 運行時詢問開啟；
    # ini 鍵為復刻追加：shield_ask 是否詢問、shield_default 預設）
    config["shield_ask"] = 1 if _int("shield_ask", 1) else 0
    config["shield_default"] = 1 if _int("shield_default", 0) else 0
    _trial_explicit = False
    _message_explicit = False
    if parser.has_section("BuildInfo"):
        def _bi_int(k, fb=0):
            try:
                return int(float(parser.get(
                    "BuildInfo", k, fallback=str(fb)) or fb))
            except (TypeError, ValueError, OverflowError):
                return fb
        config["show_ad"] = 1 if _bi_int("ShowAD", 1) else 0
        config["hide_setting_page"] = 1 if _bi_int("HideSettingPage") else 0
        config["hide_script_page"] = 1 if _bi_int("HideScriptPage") else 0
        config["elf_number"] = parser.get(
            "BuildInfo", "MMID", fallback="").strip()
        if parser.has_option("BuildInfo", "TrialTime"):
            _trial_explicit = True
            try:
                _trial_val = int(float(parser.get(
                    "BuildInfo", "TrialTime")))
                if _trial_val < 0:
                    raise ValueError
                config["trial_time"] = _trial_val
            except (TypeError, ValueError, OverflowError):
                config["trial_time"] = 0
                config["trial_invalid"] = True
        if parser.has_option("BuildInfo", "ShowMessagePage"):
            _message_explicit = True
            config["show_message_page"] = 1 if _bi_int(
                "ShowMessagePage") else 0
    if parser.has_option("Elf", "show_message_page"):
        _message_explicit = True
        config["show_message_page"] = \
            1 if _int("show_message_page", 0) else 0
    if parser.has_option("Elf", "trial_time"):
        _trial_explicit = True
        _elf_trial = _int("trial_time", 0)
        config["trial_time"] = max(0, _elf_trial)
        config["trial_invalid"] = _elf_trial < 0
    if parser.has_option("Elf", "support_trial"):
        config["support_trial"] = 1 if _int("support_trial", 0) else 0
    config["user_banner"] = _get("user_banner").strip()
    if _get("elf_number").strip():
        config["elf_number"] = _get("elf_number").strip()
    config["build_mode"] = _get("build_mode", "zip") or "zip"
    config["hotkey_mode"] = _int("hotkey_mode", 0)  # 清單60 native 設置頁寫入
    config["begin_hotkey"], config["begin_hotkey_mod"] = normalize_hotkey(
        _int("begin_hotkey", 121), _int("begin_hotkey_mod", 0))
    config["pause_hotkey"], config["pause_hotkey_mod"] = normalize_hotkey(
        _int("pause_hotkey", 0), _int("pause_hotkey_mod", 0))
    try:
        _extra = json.loads(_get("extra_json", "{}") or "{}")
        config["extra"] = _extra if isinstance(_extra, dict) else {}
    except Exception:
        config["extra"] = {}
    # 清單44：ini 明確鍵（含 0）優先於 extra，明確 0 可停用；
    # 無明確鍵才讀 extra（原傳入方式未解）
    if not _message_explicit:
        config["show_message_page"] = 1 if show_message_page_enabled(
            {"extra": config["extra"]}) else 0
    if not _trial_explicit:
        _extra_plan = trial_plan({"extra": config["extra"]})
        config["trial_time"] = _extra_plan["minutes"]
        config["trial_invalid"] = _extra_plan["invalid"]
    if not config["support_trial"]:
        config["support_trial"] = 1 if (
            truthy_setting(config["extra"].get("support_trial"))
            or truthy_setting(config["extra"].get("SupportTrial"))
            or config["trial_time"] > 0) else 0
    if not config["user_banner"]:
        config["user_banner"] = str(
            config["extra"].get("UserBanner")
            or config["extra"].get("ad_banner") or "").strip()
    if not config["elf_number"]:
        config["elf_number"] = str(
            config["extra"].get("elf_number")
            or config["extra"].get("commerce_id") or "").strip()
    scripts = []
    # STRING 62326 小精靈腳本不超過100個；上限防損壞 ini 巨量迴圈
    for i in range(min(100, max(0, _int("scripts_count", 0)))):
        rel = _get("script%d_path" % i)
        if not rel:
            continue
        full = rel if os.path.isabs(rel) else os.path.join(ini_dir, rel)
        if not os.path.isfile(full):
            # 清單61：舊版 native 提取檔名不一致（scripts/01.Q）
            # 或 ini 路徑失效時，退回提取實際檔案：根目錄
            # 腳本.Q（選中腳本）、scripts/序號.Q、同尾名 .Q。
            _cands = [os.path.join(ini_dir, "scripts",
                                   "%02d.Q" % (i + 1)),
                      os.path.join(ini_dir, "腳本.Q")]
            _sdir = os.path.join(ini_dir, "scripts")
            if os.path.isdir(_sdir):
                _base = os.path.basename(rel)
                _cands += [os.path.join(_sdir, _f)
                           for _f in sorted(os.listdir(_sdir))
                           if _f == _base or _f.endswith("_" + _base)
                           or _base.endswith("_" + _f)]
            for _cand in _cands:
                if os.path.isfile(_cand):
                    full = _cand
                    break
        scripts.append({"name": _get("script%d_name" % i) or
                        os.path.splitext(os.path.basename(rel))[0],
                        "path": full})
    config["scripts"] = scripts
    selected = _int("selected_index", 0)
    config["selected_index"] = \
        min(max(selected, 0), len(scripts) - 1) if scripts else 0
    return config


def resolve_elf_scripts(config, fallback_path=None):
    """多腳本清單解析（純邏輯）：ini scripts 優先，否則單一 fallback。
    回傳 (scripts=[{name,path}], selected_index)。fallback 若與清單
    某項同檔名，選中改指該項（命令列指定腳本時）。"""
    _cfg = config if isinstance(config, dict) else {}
    scripts = [dict(s) for s in _cfg.get("scripts") or []
               if isinstance(s, dict) and s.get("path")]
    if not scripts:
        if fallback_path and isinstance(
                fallback_path, (str, os.PathLike)):
            scripts = [{"name": os.path.splitext(
                            os.path.basename(str(fallback_path)))[0],
                        "path": str(fallback_path)}]
        return scripts, 0
    selected = min(max(_safe_int(_cfg.get("selected_index", 0), 0), 0),
                   len(scripts) - 1)
    if fallback_path and isinstance(fallback_path, (str, os.PathLike)):
        base = os.path.basename(fallback_path)
        for i, item in enumerate(scripts):
            if os.path.abspath(item["path"]) == \
                    os.path.abspath(fallback_path) or \
                    os.path.basename(item["path"]) == base and \
                    base not in ("腳本.Q",):
                selected = i
                break
    return scripts, selected


def auto_run_plan(config):
    """自動執行計畫（純邏輯）：(enabled, seconds, selected_index)。
    enabled 且 seconds=0＝啟動後立即執行選中腳本（DIALOG 352 勾選＋0 秒）。"""
    config = config if isinstance(config, dict) else {}
    seconds = min(3600, max(0, _safe_int(
        config.get("auto_run_seconds"), 0)))
    if "auto_run_enabled" in config and config.get("has_ini", True):
        enabled = bool(config.get("auto_run_enabled"))
    else:
        enabled = seconds > 0
    selected = max(0, _safe_int(config.get("selected_index"), 0))
    return enabled, seconds, selected


def countdown_next(remaining):
    """倒數一秒（純邏輯）：回傳 (新剩餘, 是否到時該執行)。"""
    if isinstance(remaining, bool):
        remaining = -1
        return 0, True
    try:
        remaining = int(float(remaining)) - 1
    except (TypeError, ValueError, OverflowError):
        remaining = -1
    return max(remaining, 0), remaining <= 0


def stop_hotkey_for(config, general):
    """默認中止熱鍵（純邏輯）：製作設定優先；有 ini 但未設→F12(123，
    DIALOG 352 預設）；無 ini→腳本自身 StopHotkey。回傳 (vk, mod)。
    清單9：值正規化（'123.0'/mod 越界/滑鼠中止碼 32771 範例保留）；
    腳本 StopHotkey=0/非法→F12（STRING 62032 沒有指定中止熱鍵）。"""
    config = config if isinstance(config, dict) else {}
    general = general if isinstance(general, dict) else {}
    vk, mod = normalize_hotkey(config.get("stop_hotkey"),
                               config.get("stop_hotkey_mod"))
    if vk:
        return vk, mod
    if config.get("has_ini"):
        return 123, 0
    vk, mod = normalize_hotkey(general.get("StopHotkey", 123),
                               general.get("StopHotkeyMod", 0))
    return (vk, mod) if vk else (123, 0)


def hotkey_action(hotkey_id):
    """熱鍵 id→動作（純邏輯）：1 啟動/2 暫停繼續/3 中止。
    清單9：字串數字 id 可辨識，bool 不冒充 id=1。"""
    if isinstance(hotkey_id, bool):
        return None
    if isinstance(hotkey_id, float) and not hotkey_id.is_integer():
        return None
    try:
        hotkey_id = int(hotkey_id)
    except (TypeError, ValueError, OverflowError):
        return None
    return {1: "run", 2: "pause", 3: "stop"}.get(hotkey_id)


def dedupe_hotkey_specs(specs):
    """[(id, vk, mod)] 去重（純邏輯，清單9）：同 (vk,mod) 多動作時
    RegisterHotKey 只會成功一個、輪詢卻全觸發，行為不一致；
    統一保留優先序 中止(3)>暫停(2)>啟動(1)，其餘捨棄。
    回傳 (保留清單, 捨棄 id 清單)。"""
    best = {}
    dropped = []
    for spec in specs or []:
        try:
            hid, vk, mod = spec
        except (TypeError, ValueError):
            continue
        if isinstance(hid, bool) or not isinstance(hid, int):
            continue  # 清單15C：hid 非整數原比較崩潰/冒充 id
        vk, mod = normalize_hotkey(vk, mod)
        if not vk:
            dropped.append(hid)
            continue
        key = (vk, mod)
        if key in best:
            old = best[key]
            if hid > old[0]:
                dropped.append(old[0])
                best[key] = (hid, vk, mod)
            else:
                dropped.append(hid)
        else:
            best[key] = (hid, vk, mod)
    return sorted(best.values()), dropped

def move_script_entry(entries, index, delta):
    """腳本清單上移/下移（純邏輯，DIALOG 352）：回傳 (新清單, 新序號)，
    越界不動。delta=0 移除、delta=9 移除所有（製作對話框慣例）。"""
    if isinstance(entries, (str, bytes)) or not isinstance(
            entries, (list, tuple)):
        entries = []
    entries = list(entries)
    if isinstance(index, bool) or not isinstance(index, int) \
            or isinstance(delta, bool) or delta not in (-1, 0, 1, 9):
        return entries, (min(max(int(index), 0), len(entries) - 1)
                         if entries and isinstance(index, int) else 0)
    if delta == 9:
        return [], 0
    if not (0 <= index < len(entries)):
        # 清單8：序號越界原原樣回傳，呼叫端拿去選取會選到不存在
        # 的列；夾回有效範圍（空清單回 0）。
        return entries, (min(max(index, 0), len(entries) - 1)
                         if entries else 0)
    if delta == 0:
        entries.pop(index)
        return entries, min(index, len(entries) - 1) if entries else 0
    new = index + delta
    if not (0 <= new < len(entries)):
        return entries, index
    entries[index], entries[new] = entries[new], entries[index]
    return entries, new


def find_default_script():
    base = resource_base()
    config = load_elf_config(base_dir=base)
    scripts, selected = resolve_elf_scripts(config)
    if scripts:
        return scripts[selected]["path"]
    candidate = os.path.join(base, "腳本.Q")
    if os.path.isfile(candidate):
        return candidate
    found = sorted(glob.glob(os.path.join(base, "*.Q")) +
                   glob.glob(os.path.join(base, "*.q")))
    return found[0] if found else candidate



# ---------------------------------------------------------------- MacroInfo
# 清單28 證實（evidence28_macroinfo.md）：原版 MacroInfo 串流附加在
# 模板 exe 檔尾，DOS header dword@0x38 存串流偏移；串流=
# DWORD count N + (1+N+2) 項，每項 DWORD len 明文 LE + len byte
# 逐 byte XOR 0xCC（寫入 appendItem @0x419d60、讀取 extractOne
# @0x412810 對稱）。項目序：ini 設定、N 項腳本、plugin.zip、
# mymacro.zip。無 magic/checksum/壓縮（壓縮只在 zip 內）。
MACROINFO_XOR = 0xCC

def macroinfo_pack(items):
    """items: list[bytes]（ini、腳本…、plugin.zip、mymacro.zip）。
    count=N=腳本數=len(items)-3（下限 0）。回傳串流 bytes。"""
    import struct
    items = [bytes(i) for i in items]
    out = [struct.pack("<I", max(0, len(items) - 3))]
    for it in items:
        out.append(struct.pack("<I", len(it)))
        out.append(bytes(b ^ MACROINFO_XOR for b in it))
    return b"".join(out)

def macroinfo_unpack(data, offset=0):
    """解析串流，回傳 (count, [items])；損壞/截斷回 (0, [])。"""
    import struct
    try:
        if offset < 0 or offset + 4 > len(data):
            return 0, []
        count = struct.unpack_from("<I", data, offset)[0]
        pos = offset + 4
        items = []
        for _ in range(1 + count + 2):
            if pos + 4 > len(data):
                return 0, []
            ln = struct.unpack_from("<I", data, pos)[0]
            pos += 4
            if ln > len(data) - pos:
                return 0, []
            items.append(bytes(b ^ MACROINFO_XOR
                               for b in data[pos:pos + ln]))
            pos += ln
        return count, items
    except Exception:
        return 0, []

def macroinfo_append_exe(exe_bytes, items):
    """把串流附加 exe 檔尾並寫 DOS header 0x38 偏移（原版打包端
    @0x418a95）。0x38 已非 0（已嵌入）回 None（STRING 62150）。"""
    import struct
    if len(exe_bytes) < 0x3C or exe_bytes[:2] != b"MZ":
        return None
    if struct.unpack_from("<I", exe_bytes, 0x38)[0] != 0:
        return None
    out = bytearray(exe_bytes)
    struct.pack_into("<I", out, 0x38, len(exe_bytes))
    return bytes(out) + macroinfo_pack(items)

def macroinfo_extract_exe(data):
    """自 exe 檔尾串流提取（讀取端 @0x412126 讀 0x38，0 跳過）。"""
    import struct
    if len(data) < 0x3C or data[:2] != b"MZ":
        return 0, []
    off = struct.unpack_from("<I", data, 0x38)[0]
    return macroinfo_unpack(data, off) if off else (0, [])

# ---------------------------------------------------------------- 模板探測
# 清單39-C（evidence39_mtx.md；承 evidence37_mtx.md）：新版
# 【免费型】.mtx 與舊【免費型】.mt9 同為 PE32/i386 模板，
# MinorImageVersion=0、DOS header dword@0x38=0、overlay 僅
# Authenticode 憑證、無預置 MacroInfo 串流【證實】。舊 .mt9 的
# count+len+XOR 0xCC 串流格式已證實（清單28）；新 .mtx 讀寫碼與
# BuildInfo/布局鍵名皆在保護區、明文全無，串流是否同格式【未解】，
# 故探測只回報欄位與「候選解析」結果，不宣稱 .mtx 格式已證實，
# 亦不改既有 .mt9 打包/提取邏輯。
# 多布局款式文案【證實】：新主程式 STRING 62394「选择界面款式」、
# 62396 標準版 640×500、62397 超寬版一 730×470、62398 超寬版二
# 730×470、62399「可选择小精灵多种布局方案」、62400「隐藏[使用
# 说明]」；對應 ini/BuildInfo 鍵名【未解】，不得自創鍵名寫入。
MTX_LAYOUT_STYLES = (
    {"key": "standard", "label": "標準版（640×500）",
     "width": 640, "height": 500, "string_id": 62396},
    {"key": "wide1", "label": "超寬版一（730×470）",
     "width": 730, "height": 470, "string_id": 62397},
    {"key": "wide2", "label": "超寬版二（730×470）",
     "width": 730, "height": 470, "string_id": 62398},
)
MTX_LAYOUT_KEY_NAME = None  # 未解：布局款式 ini 鍵名無明文證據
MTX_HIDE_HELP_STRING_ID = 62400  # 「隐藏[使用说明]」，鍵名同未解
# 清單44 補錨點（evidence44_mtx §3.1）：62394 屬性名、62395
# 空槽（不得宣稱第四種款式）、62399 屬性說明；枚舉值編碼/
# 預設款式/鍵名/寫入位置皆未解，文案順序對應僅推定。
MTX_LAYOUT_PROPERTY = {"string_id": 62394, "text": "選擇界面款式",
                       "empty_slot_string_id": 62395,
                       "desc_string_id": 62399,
                       "desc": "可選擇小精靈多種布局方案",
                       "hide_help_string_id": 62400,
                       "hide_help_text": "隱藏[使用說明]",
                       "key_name": None,
                       "enum_mapping": "文案順序 0/1/2 對應僅推定，未證實"}
MTX_MAKER_DIALOG = {"id": 114, "title": "製作按鍵小精靈",
                    "width_du": 450, "height_du": 301, "controls": 21,
                    "note": "模板內無布局款式/隱藏說明控件，推定"
                            "動態屬性格承載，控件 id 未解"}

def pe_template_probe(data, filename=""):
    """靜態探測模板 PE（.mt9/.mtx 皆可），只讀欄位不執行。

    回傳 dict：is_pe、template_kind（mt9/mtx/other）、machine、
    major/minor_image_version、stream_offset（dword@0x38）、
    has_stream、stream_format（mt9=proven / mtx=unverified）、
    stream_candidate（以舊格式候選解析的 count/items 數，失敗
    None）、sections、resources（型別→ids/raw_backed/virtual
    計數）、dialog_ids、group_icon_ids、string_block_ids、
    certificate（offset/size）、overlay_size。損壞輸入回
    is_pe=False 的 dict，不丟例外。"""
    import struct
    out = {"is_pe": False, "template_kind": "other", "size": len(data),
           "machine": None, "major_image_version": None,
           "minor_image_version": None, "stream_offset": None,
           "has_stream": False, "stream_format": "unknown",
           "stream_candidate": None, "sections": [], "resources": {},
           "dialog_ids": [], "group_icon_ids": [],
           "string_block_ids": [], "certificate": None,
           "overlay_size": 0,
           "layout_styles": MTX_LAYOUT_STYLES,
           "layout_property": MTX_LAYOUT_PROPERTY,
           "layout_key_name": None,
           "minor_image_version_plan": None}
    name = os.path.basename(str(filename or "")).lower()
    if name.endswith(".mt9"):
        out["template_kind"] = "mt9"
        out["stream_format"] = "proven_count_len_xor_cc"
    elif name.endswith(".mtx"):
        out["template_kind"] = "mtx"
        out["stream_format"] = "unverified_candidate"
    try:
        if len(data) < 0x40 or data[:2] != b"MZ":
            return out
        out["stream_offset"] = struct.unpack_from("<I", data, 0x38)[0]
        out["has_stream"] = bool(out["stream_offset"])
        if out["has_stream"]:
            count, items = macroinfo_unpack(data,
                                            out["stream_offset"])
            if len(items) == count + 3:
                out["stream_candidate"] = {
                    "count": count, "items": len(items),
                    "item_sizes": [len(i) for i in items]}
        e_lfanew = struct.unpack_from("<I", data, 0x3C)[0]
        if e_lfanew + 24 > len(data) or \
                data[e_lfanew:e_lfanew + 4] != b"PE\0\0":
            return out
        coff = e_lfanew + 4
        out["machine"] = struct.unpack_from("<H", data, coff)[0]
        nsec = struct.unpack_from("<H", data, coff + 2)[0]
        opt_size = struct.unpack_from("<H", data, coff + 16)[0]
        opt = coff + 20
        if opt + opt_size > len(data) or opt_size < 96:
            return out
        magic = struct.unpack_from("<H", data, opt)[0]
        out["major_image_version"] = \
            struct.unpack_from("<H", data, opt + 44)[0]
        out["minor_image_version"] = \
            struct.unpack_from("<H", data, opt + 46)[0]
        out["minor_image_version_plan"] = \
            template_minor_image_version_plan(out["minor_image_version"])
        dirs_off = opt + (112 if magic == 0x20B else 96)
        num_dirs = struct.unpack_from("<I", data, dirs_off - 4)[0] \
            if dirs_off - 4 >= opt else 0
        def _dir(idx):
            if idx >= num_dirs or dirs_off + idx * 8 + 8 > opt + opt_size:
                return 0, 0
            return struct.unpack_from("<II", data, dirs_off + idx * 8)
        rsrc_rva, _rsrc_size = _dir(2)
        cert_off, cert_size = _dir(4)  # SECURITY 為檔案偏移非 RVA
        if cert_off or cert_size:
            out["certificate"] = {"offset": cert_off, "size": cert_size}
        sections = []
        raw_end = 0
        for i in range(min(nsec, 96)):
            so = opt + opt_size + i * 40
            if so + 40 > len(data):
                break
            sname = data[so:so + 8].split(b"\0")[0].decode(
                "latin1", "replace")
            vsize, va, raw_size, raw_ptr = struct.unpack_from(
                "<IIII", data, so + 8)
            sections.append({"name": sname, "va": va, "vsize": vsize,
                             "raw_ptr": raw_ptr, "raw_size": raw_size})
            raw_end = max(raw_end, raw_ptr + raw_size)
        out["sections"] = sections
        out["overlay_size"] = max(0, len(data) - raw_end)
        out["is_pe"] = True
        # 資源目錄：只列型別/id 與 raw 背書與否（虛擬尾段=內容
        # 不在檔案明文，如 .mtx 的 DIALOG/STRING；不嘗試還原）。
        def _rva_off(rva):
            for s in sections:
                if s["va"] <= rva < s["va"] + max(s["vsize"],
                                                  s["raw_size"]):
                    delta = rva - s["va"]
                    return s["raw_ptr"] + delta, delta < s["raw_size"]
            return None, False
        base_off, _ = _rva_off(rsrc_rva) if rsrc_rva else (None, False)
        if base_off is not None:
            seen = [0]
            def _walk(dir_off, path, depth):
                if depth > 4 or dir_off is None or \
                        dir_off + 16 > len(data) or seen[0] > 20000:
                    return
                named, ids = struct.unpack_from("<HH", data,
                                                dir_off + 12)
                for i in range(named + ids):
                    eo = dir_off + 16 + i * 8
                    if eo + 8 > len(data):
                        return
                    name_field, data_field = struct.unpack_from(
                        "<II", data, eo)
                    if name_field & 0x80000000:
                        so = base_off + (name_field & 0x7FFFFFFF)
                        if so + 2 > len(data):
                            continue
                        ln = struct.unpack_from("<H", data, so)[0]
                        nm = data[so + 2:so + 2 + ln * 2].decode(
                            "utf-16le", "replace")
                    else:
                        nm = name_field
                    if data_field & 0x80000000:
                        _walk(base_off + (data_field & 0x7FFFFFFF),
                              path + [nm], depth + 1)
                    else:
                        de = base_off + data_field
                        if de + 16 > len(data):
                            continue
                        rva, size = struct.unpack_from("<II", data, de)
                        off, raw = _rva_off(rva)
                        backed = bool(raw and off is not None
                                      and off + size <= len(data))
                        seen[0] += 1
                        key = str(path[0]) if path else "?"
                        slot = out["resources"].setdefault(
                            key, {"ids": [], "raw_backed": 0,
                                  "virtual": 0})
                        slot["ids"].append(
                            path[1] if len(path) > 1 else nm)
                        slot["raw_backed" if backed else "virtual"] += 1
            _walk(base_off, [], 0)
            out["dialog_ids"] = out["resources"].get(
                "5", {}).get("ids", [])
            out["group_icon_ids"] = out["resources"].get(
                "14", {}).get("ids", [])
            out["string_block_ids"] = out["resources"].get(
                "6", {}).get("ids", [])
        return out
    except Exception:
        return out

# 神盾詢問文字：模板 STRING 62003/61982/61981（清單28 證實文案；
# 清單35：模板啟動初始化即釋放 cfgdll+ShieldModule 檔案，
# 但 SD000 載入/詢問時機在 VMProtect 區未解——本版啟動詢問
# 為復刻追加，不得宣稱原版啟動即詢問；製作端無選項）
# 清單31：STRING 62003 全文（補前半句）
# 清單33：照模板 STRING 62003 全文（原尾有空格，顯示時去除）
SHIELD_ASK_TEXT = ("打開神盾功能可以保護本程式不被其他軟體破壞，"
                   "但可能會導致死機，您是否需要立刻打開神盾功能？")
SHIELD_ASK_DESC = "啟動神盾保護系統，讓您的按鍵小精靈不受其它軟體的檢測和攻擊！"

def shield_decision(config):
    """回傳 'ask'/'on'/'off'：shield_ask=0 時依 shield_default。"""
    if config.get("shield_ask", 1):
        return "ask"
    return "on" if config.get("shield_default", 0) else "off"

def apply_elf_shield():
    """綁神盾（清單59 降級）：已移除 DACL/watchdog/helper，
    僅回報用戶態降級，不做程序防護。回 (True, 說明)。"""
    return True, "神盾已啟動（用戶態降級：無程序防護）"

class RunnerWindow:
    """小精靈執行器：多腳本選單、自動執行倒數（可取消）、默認中止熱鍵、
    使用說明顯示；關閉＝停止目前腳本（含子執行緒）後才銷毀（Step13A，
    多腳本切換先停舊腳本，同理不殘留）。"""

    def __init__(self, root, script_path):
        self.root = root
        self.script_path = script_path
        self.qscript = None
        self.backend = None
        self.engine = None
        self._thread = None
        self._stop_flag = threading.Event()
        self._paused = False
        self.hotkeys = None
        self._hotkey_fallback = None  # 清單60 RegisterHotKey 衝突時普通輪詢降級
        self._hotkey_specs = {}
        self._script_page_index = None
        self._closed = False
        self._auto_run_after_id = None
        self._auto_remaining = 0
        self._pending_switch = None
        self._trial_after_id = None
        self._trial_started = None
        self._ad_item = None
        self._ad_note = ""
        self._hotkey_queue = queue.Queue()  # 熱鍵執行緒->主執行緒（tk 非執行緒安全）
        self.elf_config = load_elf_config(script_path)
        self.scripts, self.selected_index = resolve_elf_scripts(
            self.elf_config, script_path)
        if self.scripts:
            self.script_path = self.scripts[self.selected_index]["path"]

        # 清單27：照原版模板 DIALOG 102（421x271 DU，背景圖
        # 633x443）、預設標題與 icon（GRPICON 128 -> image/elf.png）
        root.title("按鍵小精靈 － 本軟體由按鍵精靈生成 www.anjian.com")
        root.configure(bg=COLOR_BG)
        self._icons = {}
        if qm_icons is not None:
            qm_icons.set_window_icon(root, "elf")
        root.geometry("720x700")  # 清單60 加高，輸出區不再被擠成零高度疊字
        root.minsize(680, 640)
        root.protocol("WM_DELETE_WINDOW", self._close)

        banner = tk.Frame(root, bg=COLOR_GREEN)
        banner.pack(fill="x")
        logo_img = self._icon("elf")
        if logo_img is not None:
            tk.Label(banner, image=logo_img, bg=COLOR_GREEN).pack(
                side="left", padx=(12, 2), pady=10)
        banner_text = tk.Frame(banner, bg=COLOR_GREEN)
        banner_text.pack(side="left", fill="x", expand=True)
        self.title_label = tk.Label(banner_text, text="按鍵小精靈", font=FONT_TITLE,
                                    bg=COLOR_GREEN, fg="white")
        self.title_label.pack(anchor="w", padx=8, pady=(10, 2))
        self.desc_label = tk.Label(banner_text, text="", font=FONT_SMALL,
                                   bg=COLOR_GREEN, fg=COLOR_GREEN_LIGHT)
        self.desc_label.pack(anchor="w", padx=8)
        self.hotkey_label = tk.Label(banner_text, text="", font=FONT_SMALL,
                                     bg=COLOR_GREEN, fg=COLOR_GREEN_LIGHT)
        self.hotkey_label.pack(anchor="w", padx=8, pady=(0, 10))

        self.bridge = UiBridge(root, trace_cb=self._append_output)

        # 清單28 分頁照原版證實順序（CPropertySheet AddPage
        # @0x417630）：軟體說明(61993/150) → 腳本頁(129，標題=
        # 腳本名) → 設置(61991/135) → 聲明(61992/130)；
        # HideScriptPage/HideSettingPage 依 BuildInfo 刪頁。
        self.notebook = ttk.Notebook(root)
        self.notebook.pack(fill="both", expand=True, padx=6, pady=4)
        desc_page = ttk.Frame(self.notebook)
        self.notebook.add(desc_page, text="軟體說明")
        _desc = tk.Text(desc_page, font=FONT, wrap="word",
                        state="normal")
        _desc.insert("1.0", self.elf_config.get("description", "")
                     or "（無軟體說明）")
        _desc.configure(state="disabled")
        _desc.pack(fill="both", expand=True, padx=6, pady=6)
        script_page = ttk.Frame(self.notebook)
        _sname = (self.scripts[self.selected_index]["name"]
                  if self.scripts else "腳本")
        if not self.elf_config.get("hide_script_page"):
            self.notebook.add(script_page, text=_sname)
            self._script_page_index = len(self.notebook.tabs()) - 1
        settings_page = ttk.Frame(self.notebook)
        if not self.elf_config.get("hide_setting_page"):
            self.notebook.add(settings_page, text="設置")
        about_page = ttk.Frame(self.notebook)
        self.notebook.add(about_page, text="聲明")
        tk.Label(about_page, font=FONT, justify="left", anchor="nw",
                 wraplength=620,  # 清單46：長行換行不截斷
                 text="按鍵小精靈 － 本軟體由按鍵精靈生成 www.anjian.com\n"
                      "兄弟工作組出品").pack(anchor="nw", padx=8, pady=8)
        # 清單32D 留言頁（DIALOG 154「留言」；ShowMessagePage
        # 預設 0，作者勾選才加入；加入條件/順序未解，置聲明頁後
        # 為復刻選擇。免費版只存本機、不連 leaveword 伺服器）
        _msg_plan = message_page_plan(self.elf_config)
        if _msg_plan["show"]:
            message_page = ttk.Frame(self.notebook)
            self.notebook.add(message_page, text=_msg_plan["title"])
            ttk.Label(message_page, text=_msg_plan["desc"], font=FONT,
                      wraplength=580, justify="left").pack(
                          anchor="w", padx=8, pady=(8, 2))
            ttk.Label(message_page, text=_msg_plan["note"],
                      font=FONT_SMALL, foreground="#c0392b",
                      wraplength=580, justify="left").pack(
                          anchor="w", padx=8, pady=(0, 6))
            if _msg_plan["register_required"]:
                ttk.Label(message_page, text=_msg_plan["gate_text"],
                          font=FONT_SMALL, foreground="#c0392b",
                          wraplength=580, justify="left").pack(
                              anchor="w", padx=8, pady=(0, 6))
            self._message_list = tk.Text(
                message_page, height=8, font=FONT, wrap="word",
                state="disabled")
            self._message_list.pack(fill="both", expand=True,
                                    padx=8, pady=4)
            _msg_dir = self.elf_config.get("ini_dir") or resource_base()
            self._message_path = os.path.join(
                _msg_dir, MESSAGE_LOCAL_FILENAME)
            for _line in load_local_messages(self._message_path):
                self._show_local_message(_line)
            _msg_row = ttk.Frame(message_page)
            _msg_row.pack(fill="x", padx=8, pady=(2, 8))
            self._message_var = tk.StringVar()
            ttk.Entry(_msg_row, textvariable=self._message_var,
                      font=FONT).pack(side="left", fill="x", expand=True)
            ttk.Button(_msg_row, text="添加留言（本機）",
                       command=self._add_local_message).pack(
                           side="left", padx=(6, 0))
        # 設置頁（DIALOG 135）：熱鍵模式四型/優先順序/聲音/開機
        self._set_mode = tk.IntVar(value=int(self.elf_config.get("hotkey_mode", 0) or 0))
        _mg = ttk.LabelFrame(settings_page, text="熱鍵模式")
        _mg.pack(anchor="nw", padx=8, pady=6)
        for _i, _t in enumerate(("普通模式", "增強模式",
                                 "硬鍵模式", "軟體模式")):
            ttk.Radiobutton(_mg, text=_t, variable=self._set_mode,
                            value=_i).pack(anchor="w", padx=8)
        self._set_prio = tk.IntVar(value=2)
        _pg = ttk.LabelFrame(settings_page, text="進程優先順序")
        _pg.pack(anchor="nw", padx=8, pady=6)
        ttk.Scale(_pg, from_=0, to=5, variable=self._set_prio,
                  orient="horizontal", length=220).pack(padx=8)
        ttk.Label(_pg, text="最低　低　中　較高　高　最高",
                  font=FONT_SMALL).pack()
        self._set_sound = tk.IntVar(value=1)
        ttk.Checkbutton(settings_page, text="聲音提示",
                        variable=self._set_sound).pack(anchor="w", padx=8)
        self._set_boot = tk.IntVar(value=0)
        ttk.Checkbutton(settings_page, text="開機自動運行",
                        variable=self._set_boot).pack(anchor="w", padx=8)
        ttk.Button(settings_page, text="保存當前設置",
                   command=self._save_settings).pack(anchor="w", padx=8, pady=4)
        ttk.Button(settings_page, text="恢復默認設置",
                   command=self._default_settings).pack(anchor="w", padx=8)
        # 廣告區（DIALOG 102 id1042 WebBrowser 107,1,314x40，
        # 初始隱藏；ShowAD=0 不顯示。清單32D：免費版只讀本機
        # 廣告 XML 呈現 title/desc，點擊本機顯示 clickurl、
        # 不連原版廣告伺服器；無本機 XML 維持隱藏並明標）
        if show_ad_enabled(self.elf_config):
            _ad_items, _ad_src = load_ad_items(self.elf_config)
            self._ad_item = pick_ad_item(_ad_items)
            if self._ad_item and self._ad_item["display"]:
                _ad_label = tk.Label(
                    banner, text=self._ad_item["display"][:40],
                    font=FONT_SMALL, bg=COLOR_GREEN, fg="white",
                    cursor="hand2", wraplength=300, justify="right")
                _ad_label.pack(side="right", padx=8, pady=8)
                _ad_label.bind("<Button-1>",
                               lambda _e: self._show_ad_detail())
                self._ad_note = "廣告區：本機 XML 呈現（%s），%s" % (
                    os.path.basename(_ad_src), AD_LOCAL_NOTE)
            else:
                self._ad_note = (
                    "廣告區：未找到有效本機廣告（ad.xml／"
                    "ad-mymacro.xml／adcon/*.xml／自定義廣告條），"
                    "未連原版廣告伺服器（免費開源版本機呈現）。")

        # 多腳本選單（DIALOG 352 清單的執行端）：選哪個跑哪個
        menu_row = ttk.Frame(script_page)
        menu_row.pack(fill="x", padx=10, pady=(10, 2))
        ttk.Label(menu_row, text="腳本：", font=FONT).pack(side="left")
        self.script_var = tk.StringVar()
        self.script_combo = ttk.Combobox(
            menu_row, textvariable=self.script_var, state="readonly",
            width=30, font=FONT,
            values=tuple("%d. %s" % (i + 1, item["name"])
                         for i, item in enumerate(self.scripts)))
        self.script_combo.pack(side="left", padx=4)
        self.script_combo.bind("<<ComboboxSelected>>",
                               self._on_script_selected)
        self.countdown_label = ttk.Label(menu_row, text="", font=FONT_BOLD,
                                         foreground="#c0392b")
        self.countdown_label.pack(side="left", padx=(12, 4))
        self.cancel_auto_btn = ttk.Button(
            menu_row, text="取消自動執行", command=self._cancel_auto,
            state="disabled")
        self.cancel_auto_btn.pack(side="left")
        # 腳本頁 ListView（DIALOG 129 id1005 LVS_REPORT）：欄位證實
        # 為自定義變數清單 STRING 61942/61943，擴充樣式
        # FULLROWSELECT|GRIDLINES；空清單 62002「沒有自定義的內容」
        self.var_list = ttk.Treeview(
            script_page, columns=("name", "value"), show="headings",
            height=2)
        self.var_list.heading("name", text="可以自定義的內容")
        self.var_list.heading("value", text="設置(按一下修改)")
        self.var_list.column("name", width=380, anchor="center")
        self.var_list.column("value", width=190, anchor="center")
        _vars = (self.elf_config.get("extra") or {}).get("uservars") or []
        if _vars:
            for _v in _vars:
                self.var_list.insert("", "end", values=tuple(_v)[:2])
        else:
            self.var_list.insert("", "end",
                                 values=("沒有自定義的內容", ""))
        self.var_list.pack(fill="x", padx=10, pady=4)
        # 使用說明（DIALOG 352 製作時填寫，執行端顯示）
        desc_frame = ttk.LabelFrame(script_page, text="使用說明")
        desc_frame.pack(fill="x", padx=10, pady=(4, 2))
        self.desc_text = tk.Text(desc_frame, height=2, font=FONT_SMALL,  # 清單46 加高
                                 bg="white", relief="sunken", borderwidth=1,
                                 wrap="word", state="disabled")
        self.desc_text.pack(fill="both", expand=True, padx=4, pady=4)

        frame = ttk.LabelFrame(script_page, text="設置")
        frame.pack(fill="x", padx=10, pady=(10, 4))
        self.panel_holder = ttk.Frame(frame, height=56)
        self.panel_holder.pack(fill="x", padx=4, pady=4)
        self.panel_holder.pack_propagate(False)
        self.panel = None

        bar = ttk.Frame(script_page)
        bar.pack(fill="x", padx=10, pady=6)
        self.run_btn = ttk.Button(bar, text="啟動", image=self._icon("run"), compound="left", command=self.run)
        self.run_btn.pack(side="left", padx=3)
        self.pause_btn = ttk.Button(bar, text="暫停/繼續", image=self._icon("pause"), compound="left", command=self.toggle_pause,
                                    state="disabled")
        self.pause_btn.pack(side="left", padx=3)
        self.stop_btn = ttk.Button(bar, text="中止", image=self._icon("stop"), compound="left", command=self.stop,
                                   state="disabled")
        self.stop_btn.pack(side="left", padx=3)
        # DIALOG 597「腳本工作管理員」（whatsnew 9.50 托盤腳本任務管理器）
        ttk.Button(bar, text="腳本工作管理員",
                   command=self._show_work_manager).pack(side="right", padx=3)

        # 狀態列先 pack 在底部，避免被 expand 的輸出區擠出視窗（633x443）
        ttk.Label(script_page, text="兄弟工作組出品", font=FONT_SMALL,
                  foreground="#444444").pack(fill="x", side="bottom")
        self.status = ttk.Label(script_page, text="就緒", font=FONT_SMALL,
                                foreground="#444444", relief="sunken")
        self.status.pack(fill="x", side="bottom")
        out_frame = ttk.LabelFrame(script_page, text="運行輸出")
        out_frame.pack(fill="both", expand=True, padx=10, pady=(4, 6))
        out_frame.configure(height=150)  # 清單60 輸出區最低高度
        # 清單60：輸出含中文路徑/廣告訊息，Consolas 無中文字形時
        # Windows fallback 行高不一致會疊字；改微軟正黑體＋行距。
        self.output = tk.Text(out_frame, font=FONT_SMALL, bg="white",
                              relief="sunken", borderwidth=1,
                              wrap="word", spacing1=0, spacing2=0,
                              spacing3=2, state="disabled")
        _out_scroll = ttk.Scrollbar(out_frame, orient="vertical",
                                    command=self.output.yview)
        self.output.configure(yscrollcommand=_out_scroll.set)
        _out_scroll.pack(side="right", fill="y", pady=4)
        self.output.pack(side="left", fill="both", expand=True,
                         padx=(4, 0), pady=4)

        self._load(schedule_auto=True)
        self._show_script_page()  # 清單60 開啟即見啟動鈕/輸出，不藏說明頁
        if self._ad_note:
            self._append_output(self._ad_note)
        self._start_trial()
        self.root.after(50, self._poll_hotkeys)
        # 清單28 神盾詢問（原版 STRING 62003 運行時詢問開啟；
        # 使用者規格：啟動先跳對話視窗詢問是否綁定神盾）
        _dec = shield_decision(self.elf_config)
        if _dec == "ask":
            self.root.after(200, self._ask_shield)
        elif _dec == "on":
            self.root.after(200, self._enable_shield)

    def _save_settings(self):
        # 清單60：熱鍵模式改了立即重註冊，不必重開小精靈才生效。
        if getattr(self, "_general", None):
            self.elf_config["hotkey_mode"] = self._set_mode.get()
            self._register_hotkeys(self._general)
        self._append_output("保存設置成功！")

    def _default_settings(self):
        self._set_mode.set(0); self._set_prio.set(2)
        self._set_sound.set(1); self._set_boot.set(0)
        self._append_output("已恢復默認設置")

    # ------------------------------------------------------------ 清單32D
    def _show_local_message(self, line):
        try:
            self._message_list.configure(state="normal")
            self._message_list.insert("end", str(line) + "\n")
            self._message_list.see("end")
            self._message_list.configure(state="disabled")
        except Exception:
            pass

    def _add_local_message(self):
        """添加留言：只存本機檔，不送後臺（免費版明標）。"""
        import datetime
        stamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        line = append_local_message(
            getattr(self, "_message_path", ""),
            self._message_var.get(), stamp)
        if not line:
            self._append_output("留言為空或本機存檔失敗，未添加。")
            return
        self._message_var.set("")
        self._show_local_message(line)
        self._append_output("留言已保存在本機（未發送到小精靈後臺）。")

    def _show_ad_detail(self):
        """廣告點擊：本機顯示 title/desc/clickurl，不開連結。"""
        plan = ad_click_plan(self._ad_item)
        messagebox.showinfo("廣告（本機呈現）", plan["text"],
                            parent=self.root)

    def _start_trial(self):
        """TrialTime：僅作者設定 >0 時啟用，分鐘為弱推定明標；
        啟動提示照 STRING 62000＋62063，到期自動退出（62000）。"""
        plan = trial_plan(self.elf_config)
        if not plan["enabled"]:
            return
        self._trial_started = time.monotonic()
        self._append_output(plan["start_text"])
        self._append_output("%s（%s）" % (plan["running_text"],
                                          plan["unit_note"]))
        self.status.configure(text=plan["running_text"])
        self._trial_after_id = self.root.after(1000, self._trial_tick)

    def _trial_tick(self):
        if self._closed or self._trial_started is None:
            return
        elapsed = time.monotonic() - self._trial_started
        if trial_expired(elapsed, self.elf_config):
            self._trial_after_id = None
            self._append_output(TRIAL_TEXT_EXPIRED)
            messagebox.showinfo("按鍵小精靈", TRIAL_TEXT_EXPIRED,
                                parent=self.root)
            self._close()  # 試用時間到了自動退出（STRING 62000）
            return
        remaining = trial_plan(self.elf_config)["duration_seconds"] \
            - elapsed
        self._trial_after_id = self.root.after(
            max(200, min(60000, int(remaining * 1000))), self._trial_tick)

    def _ask_shield(self):
        win = tk.Toplevel(self.root)
        win.title("按鍵小精靈 - 神盾")
        win.configure(bg=COLOR_BG)
        win.geometry("420x190")
        win.transient(self.root)
        tk.Label(win, text=SHIELD_ASK_DESC, font=FONT, bg=COLOR_BG,
                 wraplength=380, justify="left").pack(
                     anchor="w", padx=16, pady=(16, 6))
        tk.Label(win, text=SHIELD_ASK_TEXT, font=FONT_BOLD, bg=COLOR_BG,
                 wraplength=380, justify="left").pack(
                     anchor="w", padx=16, pady=6)
        bar = ttk.Frame(win)
        bar.pack(side="bottom", pady=14)
        def _yes():
            win.destroy(); self._enable_shield()
        ttk.Button(bar, text="是", width=12, command=_yes).pack(
            side="left", padx=8)
        ttk.Button(bar, text="否", width=12,
                   command=win.destroy).pack(side="left", padx=8)
        self._shield_win = win
        center_window(win, self.root)

    def _enable_shield(self):
        ok, msg = apply_elf_shield()
        self._append_output(msg)
        self.status.configure(text=msg)

    def minimize_to_tray(self):
        """托盤（清單28 證實：Shell_NotifyIcon uID=1、圖示
        GRPICON 149、tip=視窗標題、左鍵還原、無右鍵選單；
        最小化隱藏到托盤）。非 Windows 僅隱藏視窗明標。"""
        self.root.withdraw()
        if sys.platform.startswith("win"):
            try:
                import ctypes
                class NID(ctypes.Structure):
                    _fields_ = [("cbSize", ctypes.c_uint),
                                ("hWnd", ctypes.c_void_p),
                                ("uID", ctypes.c_uint),
                                ("uFlags", ctypes.c_uint),
                                ("uCallbackMessage", ctypes.c_uint),
                                ("hIcon", ctypes.c_void_p),
                                ("szTip", ctypes.c_wchar * 128)]
                nid = NID(ctypes.sizeof(NID),
                          self.root.winfo_id(), 1, 7, 0x464, None,
                          self.root.title()[:127])
                ctypes.windll.shell32.Shell_NotifyIconW(0, ctypes.byref(nid))
                self._tray_nid = nid
            except Exception:
                pass
        self._append_output("已最小化到托盤（左鍵圖示還原）")

    def _icon(self, name, scale=None, subsample=None):
        """原版 icon（qm_icons 載入，缺檔回 None 退回文字）。"""
        if qm_icons is None:
            return None
        key = (name, scale, subsample)
        if key not in self._icons:
            img = qm_icons.get_icon(name, master=self.root, scale=scale)
            if img is not None and subsample:
                try:
                    img = img.subsample(subsample, subsample)
                except Exception:
                    pass
            self._icons[key] = img
        return self._icons[key]

    # ------------------------------------------------------------ 載入
    def _set_description(self, text):
        self.desc_text.configure(state="normal")
        self.desc_text.delete("1.0", "end")
        self.desc_text.insert("1.0", text or "（未填寫使用說明）")
        self.desc_text.configure(state="disabled")
        first = (text or "").strip().splitlines()
        self.desc_label.configure(text=first[0][:60] if first else "")

    def _load_failed(self, message):
        """清單60：載入失敗不鎖死介面。啟動鈕保持可按（重試載入）、
        依 ini 啟動/中止熱鍵仍註冊，F10 會切腳本頁並顯示原因，
        不再按鈕全灰＋熱鍵沒反應無從得知。"""
        self.qscript = None
        self._append_output(message)
        self.status.configure(text=message.split("：")[0] + "，按啟動可重試。")
        self.run_btn.configure(state="normal")
        self.pause_btn.configure(state="disabled")
        self.stop_btn.configure(state="disabled")
        general = {
            "BeginHotkey": self.elf_config.get("begin_hotkey", 121),
            "BeginHotkeyMod": self.elf_config.get("begin_hotkey_mod", 0),
            "PauseHotkey": self.elf_config.get("pause_hotkey", 0),
            "PauseHotkeyMod": self.elf_config.get("pause_hotkey_mod", 0),
            "StopHotkey": self.elf_config.get("stop_hotkey", 123),
            "StopHotkeyMod": self.elf_config.get("stop_hotkey_mod", 0)}
        self._general = general
        self._register_hotkeys(general)

    def _load(self, schedule_auto=False):
        if IMPORT_ERRORS:
            self._append_output("【模組載入警告】" + "；".join(IMPORT_ERRORS))
            self.status.configure(text="模組載入失敗，請檢查檔案是否完整。")
        self._set_description(self.elf_config.get("description", ""))
        if self.scripts:
            self.script_combo.current(self.selected_index)
        if load_q is None:
            self._load_failed("腳本解析模組載入失敗：%s"
                              % "；".join(IMPORT_ERRORS))
            return
        if not os.path.isfile(self.script_path):
            self._load_failed("找不到腳本檔案：%s" % self.script_path)
            return
        try:
            self.qscript = load_q(self.script_path)
        except Exception as exc:
            self._load_failed("載入腳本失敗：%s" % exc)
            return
        self.run_btn.configure(state="normal")
        self.pause_btn.configure(state="disabled")
        self.stop_btn.configure(state="disabled")
        desc = self.elf_config.get("elf_title") or \
            self.elf_config.get("name") or \
            getattr(self.qscript, "description", "") or \
            os.path.splitext(os.path.basename(self.script_path))[0]
        self.root.title(desc)  # STRING62205：標題即小精靈名
        self.title_label.configure(text=desc)
        general = dict(getattr(self.qscript, "general", {}) or {})
        self._general = general
        # 默認中止熱鍵（製作設定，預設 F12）覆蓋每個腳本自身設定
        stop_vk, stop_mod = stop_hotkey_for(self.elf_config, general)
        general["StopHotkey"], general["StopHotkeyMod"] = stop_vk, stop_mod
        self.hotkey_label.configure(
            text="啟動熱鍵：%s　暫停/繼續熱鍵：%s　默認中止熱鍵：%s" % (
                hotkey_display(general.get("BeginHotkey", 121),
                               general.get("BeginHotkeyMod", 0)),
                hotkey_display(general.get("PauseHotkey", 0),
                               general.get("PauseHotkeyMod", 0)),
                hotkey_display(stop_vk, stop_mod)))
        for child in self.panel_holder.winfo_children():
            child.destroy()
        uservars = parse_uservars_safe(
            getattr(self.qscript, "script", "") or "")
        self.panel = UserVarPanel(self.panel_holder, uservars)
        self.panel.pack(fill="both", expand=True)
        if (qm_designer is not None and self.elf_config.get("include_ui", 1)
                and qm_designer.has_design(self.qscript)):
            ttk.Label(self.panel_holder,
                      text="此腳本有界面設計，運行前會彈出設置表單。",
                      font=FONT_SMALL, foreground="#178a47").pack(
                          anchor="w", padx=8, pady=4)
        if self.backend is None and Backend is not None:
            try:
                self.backend = Backend()
            except Exception as exc:
                self._append_output("後端初始化失敗：%s" % exc)
        if self.backend is not None:
            # F10回報：送鍵日誌接到運行輸出（節流在後端），
            # 分辨熱鍵未觸發 vs 已送鍵遊戲沒收到
            try:
                self.backend.on_input_log = self.bridge.trace
            except Exception:
                pass
        # F10回報：Enable=0（範例預設）主視窗全域熱鍵可能不觸發，
        # 明說提示；小精靈為明確選中腳本仍可手動運行，不改 Enable 值
        if str(general.get("Enable", "1")).strip() in ("0", "False", "否"):
            self._append_output(
                "提示：此腳本 Enable=0（舊版打包未轉啟用）。小精靈"
                "已明確選中，仍可按「啟動」或啟動熱鍵執行；新版打包"
                "會自動把小精靈內副本設為 Enable=1。")
        self._register_hotkeys(general)
        self._append_output("已載入腳本 %d/%d：%s" % (
            self.selected_index + 1, max(len(self.scripts), 1),
            self.script_path))
        # STRING 62250「啟動[%s] 中止[%s] 暫停[%s]」
        self.status.configure(text="啟動[%s]　中止[%s]　暫停[%s]" % (
            hotkey_display(general.get("BeginHotkey", 121),
                           general.get("BeginHotkeyMod", 0)),
            hotkey_display(stop_vk, stop_mod),
            hotkey_display(general.get("PauseHotkey", 0),
                           general.get("PauseHotkeyMod", 0))))
        if schedule_auto:
            self._schedule_auto()

    # ------------------------------------------------------------ 自動執行倒數
    def _schedule_auto(self):
        """啟動後過 N 秒自動執行選中腳本（DIALOG 352）：逐秒倒數顯示，
        可按「取消自動執行」/中止熱鍵/手動運行/關閉取消；0 秒立即執行。"""
        enabled, seconds, _selected = auto_run_plan(self.elf_config)
        if not enabled or self._closed:
            return
        self._auto_remaining = seconds
        if seconds <= 0:
            self._append_output("自動執行：立即執行選中腳本。")
            self._auto_run_after_id = self.root.after(100, self._auto_fire)
            return
        self.cancel_auto_btn.configure(state="normal")
        self._append_output("將於 %d 秒後自動執行選中腳本（可取消）。" % seconds)
        self._show_countdown()
        self._auto_run_after_id = self.root.after(1000, self._countdown_tick)

    def _show_countdown(self):
        name = self.scripts[self.selected_index]["name"] \
            if self.scripts else ""
        self.countdown_label.configure(
            text="%d 秒後自動執行「%s」" % (self._auto_remaining, name))

    def _countdown_tick(self):
        self._auto_run_after_id = None
        if self._closed:
            return
        self._auto_remaining, due = countdown_next(self._auto_remaining)
        if due:
            self._auto_fire()
            return
        self._show_countdown()
        self._auto_run_after_id = self.root.after(1000, self._countdown_tick)

    def _auto_fire(self):
        self._auto_run_after_id = None
        self.countdown_label.configure(text="")
        self.cancel_auto_btn.configure(state="disabled")
        if not self._closed:
            self.run()

    def _cancel_auto(self, quiet=False):
        if self._auto_run_after_id:
            try:
                self.root.after_cancel(self._auto_run_after_id)
            except tk.TclError:
                pass
            self._auto_run_after_id = None
            if not quiet:
                self._append_output("已取消自動執行。")
        self.countdown_label.configure(text="")
        try:
            self.cancel_auto_btn.configure(state="disabled")
        except tk.TclError:
            pass

    # ------------------------------------------------------------ 多腳本切換
    def _on_script_selected(self, _event=None):
        index = self.script_combo.current()
        if index < 0 or index == self.selected_index:
            return
        self._switch_script(index)

    def _switch_script(self, index):
        if self._closed or not (0 <= index < len(self.scripts)):
            return
        self._cancel_auto(quiet=True)
        if self._thread and self._thread.is_alive():
            # 運行中切換：先停舊腳本，等執行緒結束再載入新腳本（不殘留）
            self._pending_switch = index
            self.stop()
            self.status.configure(text="停止目前腳本後切換…")
            self.root.after(100, self._finish_switch)
            return
        self._apply_switch(index)

    def _finish_switch(self):
        if self._closed or self._pending_switch is None:
            return
        if self._thread and self._thread.is_alive():
            self.root.after(100, self._finish_switch)
            return
        index, self._pending_switch = self._pending_switch, None
        self._apply_switch(index)

    def _apply_switch(self, index):
        self.selected_index = index
        self.script_path = self.scripts[index]["path"]
        self.qscript = None
        self.engine = None
        self._paused = False
        self._stop_flag.clear()
        self._load(schedule_auto=False)
        self.pause_btn.configure(state="disabled", text="暫停",
                                 image=self._icon("pause"))
        self.stop_btn.configure(state="disabled")


    def _show_script_page(self):
        # 清單60：熱鍵觸發/註冊失敗時切到腳本頁，運行輸出與狀態
        # 不再藏在軟體說明頁後面看起來像沒反應。
        if self._script_page_index is not None:
            try:
                self.notebook.select(self._script_page_index)
            except Exception:
                pass

    def _stop_hotkey_listeners(self):
        for attr in ("hotkeys", "_hotkey_fallback"):
            listener = getattr(self, attr, None)
            if listener is not None:
                try:
                    listener.unregister_all()
                except Exception:
                    pass
                try:
                    listener.stop()
                except Exception:
                    pass
                setattr(self, attr, None)

    def _start_hotkey_fallback(self, hid, vk, mod):
        """RegisterHotKey 被主程式/另一小精靈佔用時改普通輪詢。

        清單60：增強模式衝突（1409）原本只寫日誌，F10 永遠不觸發；
        普通模式 GetAsyncKeyState 不佔用熱鍵，與主程式同時開也能收到。
        """
        if HotkeyModeListener is None or not vk:
            return False
        try:
            if self._hotkey_fallback is None:
                self._hotkey_fallback = HotkeyModeListener(
                    self._on_hotkey, 0)
                self._hotkey_fallback.register(hid, vk, mod)
                self._hotkey_fallback.start()
            else:
                self._hotkey_fallback.register(hid, vk, mod)
            return True
        except Exception:
            return False

    def _register_hotkeys(self, general):
        self._stop_hotkey_listeners()
        self._hotkey_specs = {}
        if HotkeyListener is None and HotkeyModeListener is None:
            return
        try:
            # 清單9：滑鼠熱鍵（MENU 209，範例 BeginHotkey=32771 左鍵雙擊、
            # StopHotkey=32771）改走 HotkeyModeListener 增強模式
            # （鍵盤 RegisterHotKey＋滑鼠輪詢），不再跳過叫使用者按鈕。
            def _hotkey_error(hid, vk, mod, err):
                # RegisterHotKey 衝突（多支同 F10/被佔用）回報日誌，
                # 不再靜默「按 F10 沒反應」（錯誤碼 1409=已被註冊）
                self._hotkey_queue.put(("error", hid, vk, mod, err))
            # 清單60：預設普通模式（0，輪詢不佔用），與設置頁
            # _set_mode 預設及主程式一致。舊版寫死增強模式
            # RegisterHotKey，主程式/另一小精靈先佔 F10 時小精靈
            # 註冊失敗、按 F10 完全沒反應。ini extra hotkey_mode
            # 明確指定才用其他模式；增強模式衝突另有輪詢降級。
            _extra = self.elf_config.get("extra") or {}
            try:
                _mode = int(_extra.get(
                    "hotkey_mode",
                    self.elf_config.get("hotkey_mode",
                                        self._set_mode.get())))
            except Exception:
                _mode = 0
            _mode = _mode if 0 <= _mode <= 4 else 0
            self._hotkey_mode = _mode
            if HotkeyModeListener is not None:
                try:
                    self.hotkeys = HotkeyModeListener(
                        self._on_hotkey, _mode, on_error=_hotkey_error)
                except TypeError:
                    self.hotkeys = HotkeyModeListener(self._on_hotkey, _mode)
            else:
                try:
                    self.hotkeys = HotkeyListener(
                        self._on_hotkey, on_error=_hotkey_error)
                except TypeError:
                    self.hotkeys = HotkeyListener(self._on_hotkey)
            specs = []
            for hid, key, mod_key in (
                    (1, "BeginHotkey", "BeginHotkeyMod"),
                    (2, "PauseHotkey", "PauseHotkeyMod"),
                    (3, "StopHotkey", "StopHotkeyMod")):
                vk, mod = normalize_hotkey(
                    general.get(key, 121 if hid == 1 else
                                123 if hid == 3 else 0),
                    general.get(mod_key, 0))
                if vk:
                    specs.append((hid, vk, mod))
            specs, dropped = dedupe_hotkey_specs(specs)
            for hid in dropped:
                self._append_output(
                    "熱鍵重複設定，%s 熱鍵未註冊（中止優先）。"
                    % {1: "啟動", 2: "暫停/繼續", 3: "中止"}.get(hid, hid))
            self._hotkey_specs = {hid: (vk, mod) for hid, vk, mod in specs}
            for hid, vk, mod in specs:
                self.hotkeys.register(hid, vk, mod)
            self.hotkeys.start()
            self._append_output(
                "全域熱鍵已註冊（%s）：%s（若按啟動熱鍵沒反應，請看此處"
                "是否有註冊失敗訊息）" % (
                    {0: "普通模式輪詢", 1: "增強模式", 3: "軟體模式"}.get(
                        getattr(self, "_hotkey_mode", 0), "增強模式降級"),
                    "、".join(
                    "%s=%s" % ({1: "啟動", 2: "暫停/繼續",
                                3: "中止"}.get(hid, hid),
                               hotkey_display(vk, mod))
                    for hid, vk, mod in specs)) if specs else
                "未註冊全域熱鍵（啟動/中止熱鍵未設定）。")
        except Exception as exc:
            self._append_output("全域熱鍵註冊失敗（仍可用視窗按鈕）：%s" % exc)
            self.hotkeys = None
    def _on_hotkey(self, hotkey_id):
        # 熱鍵執行緒呼叫：只丟佇列，不可直接碰 tk（after 非執行緒安全）
        self._hotkey_queue.put(hotkey_id)

    def _poll_hotkeys(self):
        if self._closed:
            return
        try:
            while True:
                item = self._hotkey_queue.get_nowait()
                if isinstance(item, tuple) and item and item[0] == "error":
                    _tag, hid, vk, mod, err = item
                    self._append_output(
                        "【熱鍵註冊失敗】%s 熱鍵 %s 無法註冊（錯誤碼 "
                        "%s）：可能已被其他腳本或程式佔用（例如多支"
                        "腳本同設 F10），請改熱鍵或停用其他腳本後再試。"
                        % ({1: "啟動", 2: "暫停/繼續",
                            3: "中止"}.get(hid, hid),
                           hotkey_display(vk, mod), err))
                    self._show_script_page()
                    if self._start_hotkey_fallback(hid, vk, mod):
                        self._append_output(
                            "已自動改用普通模式輪詢 %s，主程式同時開啟"
                            "也能觸發。" % hotkey_display(vk, mod))
                        self.status.configure(
                            text="熱鍵 %s 已改普通模式輪詢。"
                            % hotkey_display(vk, mod))
                    else:
                        self.status.configure(
                            text="熱鍵 %s 註冊失敗，請看運行輸出。"
                            % hotkey_display(vk, mod))
                else:
                    self._handle_hotkey(item)
        except queue.Empty:
            pass
        try:
            self.root.after(50, self._poll_hotkeys)
        except tk.TclError:
            self._closed = True

    def _handle_hotkey(self, hotkey_id):
        action = hotkey_action(hotkey_id)
        if action is None:
            self._append_output("收到未知熱鍵 id=%r，已忽略。" % (hotkey_id,))
            return
        # F10回報：收到熱鍵先留日誌，證明註冊/監聽有觸發
        self._show_script_page()
        self._append_output("收到%s熱鍵。" % {
            "run": "啟動", "pause": "暫停/繼續", "stop": "中止"}[action])
        if action == "run":
            self.run()
        elif action == "pause":
            self.toggle_pause()
        elif action == "stop":
            self.stop()

    # ------------------------------------------------------------ 運行控制
    def _append_output(self, text):
        # 日誌上限（推定 2000 行）防長跑記憶體膨脹；視窗已毀靜默
        try:
            self.output.configure(state="normal")
            self.output.insert("end", str(text) + "\n")
            lines = int(self.output.index("end-1c").split(".")[0])
            if lines > 2000:
                self.output.delete("1.0", "%d.0" % (lines - 2000))
            self.output.see("end-1c")
            self.output.yview_moveto(1.0)
            self.output.configure(state="disabled")
        except Exception:
            pass

    def run(self):
        if self._closed:   # 整個關閉後不可再啟動（自動運行/熱鍵競態）
            return
        self._cancel_auto(quiet=True)
        if self._thread and self._thread.is_alive():
            # F10回報：已運行/暫停中再按啟動熱鍵（禁止重複）原靜默，
            # 看起來像熱鍵沒反應；現明說狀態與中止方式
            if self._paused:
                self._append_output(
                    "腳本已暫停，啟動熱鍵不重複啟動；請按暫停/繼續"
                    "熱鍵繼續，或按中止熱鍵停止。")
                self.status.configure(text="已暫停（啟動熱鍵不重複啟動）")
            else:
                self._append_output(
                    "腳本已在運行中，禁止重複啟動；請先按中止熱鍵"
                    "停止後再啟動。")
                self.status.configure(text="正在運行…（禁止重複啟動）")
            return
        if self.qscript is None:
            self._load(schedule_auto=False)  # 清單60 按啟動/F10 重試載入
        if self.qscript is None or QMEngine is None or self.backend is None:
            self._show_script_page()
            self._append_output(
                "腳本或引擎未載入，無法運行。%s"
                % ("；".join(IMPORT_ERRORS) if IMPORT_ERRORS else
                   "請看上方載入錯誤訊息。"))
            self.status.configure(text="腳本或引擎未載入，無法運行。")
            return
        values = self.panel.get_values() if self.panel else {}
        code_override = None
        if (qm_designer is not None and self.elf_config.get("include_ui", 1)
                and qm_designer.has_design(self.qscript)):
            form_values = qm_designer.show_setup_form(self.root, self.qscript)
            if form_values is None:
                self.status.configure(text="已取消運行（界面設置取消）。")
                return
            code_override = qm_designer.prepare_run_code(self.qscript,
                                                         form_values)
            values = {}
        repeat = getattr(self.qscript, "repeat", {}) or {}
        try:
            rtype = int(repeat.get("Type", 0))
            number = int(repeat.get("Number", 1))
        except (TypeError, ValueError, OverflowError):
            rtype, number = 0, 1
        if rtype in (0, 2) and number <= 0:
            # STRING 112「#1022：循環時間/次數不能為0！」（DIALOG136）
            messagebox.showwarning("循環執行", "#1022：循環時間/次數不能為0！",
                                   parent=self.root)
            return
        self._stop_flag.clear()
        self._paused = False
        # Step14E：log 不可與 trace 同傳 bridge.trace，否則每句
        # TracePrint 在小精靈輸出區出現兩遍（引擎 _trace 兩路都送）。
        self.engine = QMEngine(self.backend, trace=self.bridge.trace,
                               msgbox=self.bridge.msgbox,
                               inputbox=self.bridge.inputbox)
        if hasattr(self.engine, "show_tip"):
            self.engine.show_tip = self.bridge.show_tip
        # 清單37：GetMacroID 回目前腳本 MacroID；多界面
        # Show/ShowModal/Hide/Close 經設計器 Live 管理器顯示
        # （Form 物件由 prepare_run_code 指令列在引擎註冊）
        try:
            self.engine.macro_id = str(
                getattr(self.qscript, "macro_id", "") or
                (getattr(self.qscript, "general", {}) or {})
                .get("MacroID", ""))
        except Exception:
            pass
        if qm_designer is not None and hasattr(
                qm_designer, "attach_engine_forms"):
            try:
                qm_designer.attach_engine_forms(
                    self.engine, self.root, self.qscript)
            except Exception:
                pass
        code = code_override or getattr(self.qscript, "script", "") or ""
        attachments = dict(getattr(self.qscript, "attachments", {}) or {})
        base_dir = os.path.dirname(os.path.abspath(self.script_path))
        self.run_btn.configure(state="disabled")
        self.pause_btn.configure(state="normal", text="暫停", image=self._icon("pause"))
        self.stop_btn.configure(state="normal")
        self.status.configure(text="正在運行…")
        self._append_output("—— 開始運行 ——")

        def work():
            count = 0
            deadline = time.time() + number if rtype == 2 else None
            try:
                while not self._stop_flag.is_set():
                    count += 1
                    self.engine.run(code, filename=self.script_path,
                                    attachments=attachments,
                                    uservar_values=values, base_dir=base_dir)
                    # Step14E：腳本以 EndScript/ExitScript 明確結束時
                    # 不依 Repeat 再跑一輪（QQ消息發送器.Q Repeat
                    # Type=1 循環到停止鍵、L27 EndScript，原會無限重發）。
                    if getattr(self.engine, "exit_requested", False):
                        break
                    if rtype == 0 and count >= number:
                        break
                    # Type=2 循環一段時間（DIALOG 136；Type 值與 Number=秒
                    # 為推定，與主視窗一致）：到時停止
                    if deadline is not None and time.time() >= deadline:
                        break
                self.bridge.trace("—— 運行結束（共 %d 次）——" % count)
            except Exception as exc:
                line = getattr(exc, "line", None)
                self.bridge.trace("【錯誤】%s%s" % (
                    ("第 %s 行：" % line) if line else "", exc))
            finally:
                self.bridge.call_in_main(self._run_finished)

        self._thread = threading.Thread(target=work, daemon=True)
        self._sound_tip("begin")   # 一致性追加：小精靈啟動音 1000Hz
        self._thread.start()

    def _sound_tip(self, kind):
        """清單15E 提示音（一致性追加：原版小精靈 wqm.exe 無
        HotkeyBeep 字串證據；沿用主視窗同一開關與 Beep 頻率表，
        開關讀程式目錄 qmacro.ini [General] HotkeyBeep，缺鍵
        預設開）。"""
        if hotkey_beep is None:
            return
        try:
            enabled = read_hotkey_beep(
                os.path.dirname(os.path.abspath(__file__))) \
                if read_hotkey_beep is not None else True
            hotkey_beep(kind, enabled=enabled)
        except Exception:
            pass

    def _run_finished(self):
        # 一致性追加：自然/錯誤結束補停止音（按停止者已發音不重複；
        # _stop_flag 在 run() 開頭清除、stop() 設定）
        if not self._stop_flag.is_set():
            self._sound_tip("stop")
        if self._closed:
            return
        self._paused = False
        self.run_btn.configure(state="normal")
        self.pause_btn.configure(state="disabled", text="暫停",
                                 image=self._icon("pause"))
        self.stop_btn.configure(state="disabled")
        # STRING 61909「腳本已經停止執行」
        self.status.configure(text="腳本已經停止執行")

    def toggle_pause(self):
        if self.engine is None or not (self._thread and self._thread.is_alive()):
            self._append_output("目前沒有運行中的腳本，無法暫停/繼續。")
            self.status.configure(text="腳本已經停止執行")
            return
        try:
            if self._paused:
                self.engine.resume()
                self._paused = False
                self.pause_btn.configure(text="暫停", image=self._icon("pause"))
                self.status.configure(text="正在運行…")
            else:
                self.engine.pause()
                self._paused = True
                self.pause_btn.configure(text="繼續", image=self._icon("run"))
                self.status.configure(text="已暫停")
            self._sound_tip("pause")   # 一致性追加：暫停/繼續音 300Hz
        except Exception as exc:
            self._append_output("暫停/繼續失敗：%s" % exc)

    def stop(self, _beep=True):
        had_auto = self._auto_run_after_id is not None
        running = bool(self._thread and self._thread.is_alive())
        self._cancel_auto()
        self._stop_flag.set()
        if self.engine is not None and running:
            try:
                if self._paused:
                    self.engine.resume()
                self.engine.stop()
            except Exception:
                pass
        if running:
            self._append_output("已送出停止指令。")
            self.status.configure(text="正在停止…")
            if _beep:   # 關閉小精靈時不發音
                self._sound_tip("stop")   # 一致性追加：停止音 500Hz
        elif had_auto:
            self.status.configure(text="已取消自動執行。")
        elif not self._closed:
            # 閒置按中止/中止熱鍵：給狀態反應，不誤報已送出停止
            self.status.configure(text="腳本已經停止執行")

    def _show_work_manager(self):
        show_work_manager(self.root, self)

    def _close(self):
        """整個關閉＝停止腳本（Step13）：取消自動運行、停熱鍵、停引擎
        （含 BeginThread 子執行緒）並 join 等待結束後才銷毀視窗；
        等待期間 pump GUI，讓 bridge 處理引擎收尾的 call_in_main，
        避免執行緒卡在 bridge 等待而殘留。"""
        if self._closed:
            return
        self._closed = True
        self._pending_switch = None
        if getattr(self, "_trial_after_id", None) is not None:
            try:
                self.root.after_cancel(self._trial_after_id)
            except Exception:
                pass
            self._trial_after_id = None
        self._cancel_auto(quiet=True)
        hotkey_threads = (listener_threads(self.hotkeys)
                          + listener_threads(self._hotkey_fallback))
        self._stop_hotkey_listeners()
        self.stop(_beep=False)
        shutdown_engine_threads(
            [(self.engine, self._thread, self._stop_flag)],
            pump=self.root.update, extra_threads=hotkey_threads)
        self.bridge.close()
        self.root.destroy()


# ---------------------------------------------------------------- 工作管理員
def show_work_manager(parent, runner=None):
    """腳本工作管理員（DIALOG 597：133x161，清單 0,17 133x137 滿版）。

    清單欄位照 STRING 62265「運行中」/62267「暫停」狀態文字；
    按鈕照 STRING 62293/62281/62283 運行/暫停/停止選中的腳本。
    """
    try:
        _ok = parent is not None and parent.winfo_exists()
    except Exception:
        _ok = False
    win = tk.Toplevel(parent if _ok else None)
    win.title("腳本工作管理員")
    win.configure(bg=COLOR_BG)
    win.geometry("300x300")          # 133x161 DLU 放大以容納按鈕列
    if _ok:
        win.transient(parent)
    win.bind("<Escape>", lambda _e: win.destroy())
    tree = ttk.Treeview(win, columns=("state",), show="tree headings",
                        height=8)
    tree.heading("#0", text="腳本")
    tree.heading("state", text="狀態")
    tree.column("#0", width=170)
    tree.column("state", width=90)
    tree.pack(fill="both", expand=True, padx=4, pady=(17, 4))

    def _refresh():
        tree.delete(*tree.get_children())
        if runner is not None:
            running = bool(runner._thread and runner._thread.is_alive())
            # 多腳本全列；同時只跑選中一個，其餘未運行
            items = getattr(runner, "scripts", None) or (
                [{"name": os.path.basename(runner.script_path),
                  "path": runner.script_path}]
                if runner.qscript is not None else [])
            for i, item in enumerate(items):
                current = (i == getattr(runner, "selected_index", 0))
                state = (("暫停" if runner._paused else "運行中")
                         if running else "未運行") if current else "未運行"
                tree.insert("", "end", iid=str(i),
                            text=("%d. %s%s" % (i + 1, item["name"],
                                                "（選中）" if current else "")),
                            values=(state,))

    bar = ttk.Frame(win)
    bar.pack(fill="x", padx=4, pady=(0, 6))
    wm_status = ttk.Label(win, text="", font=FONT_SMALL,
                          foreground="#444444")
    wm_status.pack(fill="x", padx=4, pady=(0, 6))

    def _selected_index():
        sel = tree.selection()
        return int(sel[0]) if sel else getattr(runner, "selected_index", 0)

    def _run_selected():
        if runner is None:
            return
        index = _selected_index()
        if index != runner.selected_index:
            runner._switch_script(index)
            # 等舊腳本真正停止/切換完成才運行（舊版固定 300ms，
            # 停止較久時 run() 因執行緒存活直接返回、永不運行）
            def _wait(tries=0):
                if not win.winfo_exists():
                    return
                if runner._pending_switch is not None or (
                        runner._thread and runner._thread.is_alive()):
                    if tries < 100:
                        win.after(100, lambda: _wait(tries + 1))
                    else:
                        wm_status.configure(text="等待目前腳本停止逾時。")
                    return
                runner.run()
                _refresh()
            win.after(100, _wait)
        else:
            runner.run()
            win.after(200, _refresh)

    def _pause_selected():
        if runner is None:
            return
        if _selected_index() != runner.selected_index:
            wm_status.configure(text="選中的腳本未在運行，無法暫停。")
            return
        runner.toggle_pause()
        win.after(200, _refresh)

    def _stop_selected():
        if runner is None:
            return
        if _selected_index() != runner.selected_index:
            wm_status.configure(text="選中的腳本未在運行，無法停止。")
            return
        runner.stop()
        win.after(200, _refresh)

    if runner is not None:
        ttk.Button(bar, text="運行選中的腳本",
                   command=_run_selected).pack(side="left", padx=2)
        ttk.Button(bar, text="暫停選中的腳本",
                   command=_pause_selected).pack(side="left", padx=2)
        ttk.Button(bar, text="停止選中的腳本",
                   command=_stop_selected).pack(side="left", padx=2)
    ttk.Button(bar, text="刷新", command=_refresh).pack(side="right", padx=2)
    _refresh()
    return win


# ---------------------------------------------------------------- 製作小精靈
def _script_search_dirs():
    """腳本搜尋目錄（清單57）：程式目錄（frozen 時 exe 旁，非
    _MEIPASS 暫存）、模組目錄、工作目錄，及各目錄下 QMScript。"""
    bases = []
    if getattr(sys, "frozen", False):
        bases.append(os.path.dirname(os.path.abspath(sys.executable)))
    bases.append(os.path.dirname(os.path.abspath(__file__)))
    bases.append(os.getcwd())
    dirs = []
    for base in bases:
        for folder in (base, os.path.join(base, "QMScript")):
            if folder not in dirs:
                dirs.append(folder)
    return dirs


def _resolve_script_name(name):
    """製作清單條目解析：完整路徑直接用；只有檔名時在程式目錄/
    QMScript/工作目錄下找（清單57，含 frozen exe 旁 QMScript 遞迴）。"""
    if not name or os.path.isfile(name):
        return name
    name = os.path.basename(name)
    for folder in _script_search_dirs():
        cand = os.path.join(folder, name)
        if os.path.isfile(cand):
            return cand
    for folder in _script_search_dirs():
        if os.path.basename(folder) != "QMScript":
            continue
        for root, _dirs, files in os.walk(folder):
            if name in files:
                return os.path.join(root, name)
    return name


def _script_missing_message(missing):
    return ("找不到腳本檔案：\n%s\n\n已搜尋位置：\n%s\n\n"
            "請確認腳本已儲存，或按「增加腳本」重新選擇腳本檔案。"
            % ("\n".join(missing),
               "\n".join(_script_search_dirs())))


def show_elf_maker(parent, script_names=None, config=None):
    """製作按鍵小精靈（DIALOG 351 423x340 + 352「基本資訊」409x255 +
    353「更多設置」）。Step13J 補齊真流程：增加腳本（多選 .Q）/移除/
    移除所有/上移/下移、選中序號、啟動後過 N 秒自動執行選中（勾選才
    生效，0 秒立即）、默認中止熱鍵 F12、使用說明、歷史記錄添加/刪除、
    更多設置（名稱/icon/輸出 zip 或 exe/顯示設置頁）、模版選擇。
    生成回傳 dict（scripts 為路徑清單、selected_index、auto_run_*、
    stop_hotkey(_mod/_text)、history_*、icon_file、build_mode…，
    可直接餵 qm_tools.make_package/build_elf_package），退出回傳 None。
    版面完整版另見 qm_tools.PackageDialog（工人H）。"""
    from tkinter import filedialog, messagebox
    config = dict(config) if isinstance(config, dict) else {}
    if isinstance(script_names, (str, bytes)):
        script_names = [script_names]

    def _cfg_int(key, fallback=0):
        try:
            return int(float(config.get(key, fallback) or fallback))
        except (TypeError, ValueError, OverflowError):
            return fallback
    try:
        _ok = parent is not None and parent.winfo_exists()
    except Exception:
        _ok = False
    win = tk.Toplevel(parent if _ok else None)
    win.title("製作按鍵小精靈")
    win.configure(bg=COLOR_BG)
    # 清單62：小螢幕/高DPI 邏輯高度不足時不再寫死最小高，
    # 視窗夾限在螢幕可用範圍內，底部模板/生成列永遠可見
    _sw, _sh = win.winfo_screenwidth(), win.winfo_screenheight()
    win.geometry("%dx%d" % (min(800, max(560, _sw - 24)),
                             min(820, max(480, _sh - 70))))
    win.minsize(min(640, max(480, _sw - 24)),
                min(500, max(420, _sh - 70)))
    if _ok:
        win.transient(parent)
    result = {}
    banner = tk.Frame(win, bg=COLOR_GREEN, height=54)   # 351 橫幅 423x33
    banner.pack(fill="x")
    tk.Label(banner, text="按鍵小精靈　分享腳本的快樂", font=FONT_TITLE,
             bg=COLOR_GREEN, fg="white").pack(anchor="w", padx=12, pady=12)
    notebook = ttk.Notebook(win)
    # 清單57：notebook 最後 pack，底部模板/按鈕列先保留高度不被裁
    page = ttk.Frame(notebook)
    notebook.add(page, text="基本資訊")
    # 清單57：更多設置欄位多，改捲動頁，下半欄位不被擠掉
    _more_outer = ttk.Frame(notebook)
    notebook.add(_more_outer, text="更多設置")          # DIALOG 353
    _more_canvas = tk.Canvas(_more_outer, highlightthickness=0,
                             yscrollincrement=24)
    _more_scroll = ttk.Scrollbar(_more_outer, orient="vertical",
                                 command=_more_canvas.yview)
    _more_canvas.configure(yscrollcommand=_more_scroll.set)
    _more_scroll.pack(side="right", fill="y")
    _more_canvas.pack(side="left", fill="both", expand=True)
    more = ttk.Frame(_more_canvas)
    _more_win = _more_canvas.create_window((0, 0), window=more,
                                           anchor="nw")
    more.bind("<Configure>", lambda _e: _more_canvas.configure(
        scrollregion=(0, 0, max(_more_canvas.winfo_width(), 1),
                      max(more.winfo_reqheight(), 1))))
    _more_canvas.bind("<Configure>", lambda e: _more_canvas.itemconfigure(
        _more_win, width=e.width))
    name_var = tk.StringVar(value=config.get("name", ""))
    icon_var = tk.StringVar(value=config.get("icon_file", ""))
    build_var = tk.StringVar(value=config.get("build_mode", "exe"))
    include_ui = tk.IntVar(value=1 if _cfg_int("include_ui", 1) else 0)
    for row, (label, widget) in enumerate((
            ("小精靈名稱：", ttk.Entry(more, textvariable=name_var,
                                      width=32, font=FONT)),
            ("軟體圖示 (.ico)：", ttk.Entry(more, textvariable=icon_var,
                                           width=32, font=FONT)),
            ("輸出格式：", ttk.Combobox(
                more, textvariable=build_var, state="readonly", width=30,
                font=FONT, values=("zip", "exe"))))):
        ttk.Label(more, text=label, font=FONT).grid(
            row=row, column=0, sticky="e", padx=8, pady=6)
        widget.grid(row=row, column=1, sticky="w", pady=6)
    ttk.Button(more, text="瀏覽…", command=lambda: icon_var.set(
        filedialog.askopenfilename(
            parent=win, title="設置軟體圖示",
            filetypes=[("圖示檔", "*.ico"), ("所有檔", "*.*")])
        or icon_var.get())).grid(row=1, column=2, padx=6)
    ttk.Label(more, text="exe＝單一執行檔（免安裝 Python、免 PyInstaller）；"
                         "zip＝原始碼包（附 build_elf.bat）。",
              font=FONT_SMALL, foreground="#555555", wraplength=420,
              justify="left").grid(row=3, column=1, sticky="w")
    ttk.Label(more, text="（不設置標題，將以小精靈EXE名作為標題）",
              font=FONT_SMALL, foreground="#555555").grid(
        row=4, column=1, sticky="w")                    # STRING 62205
    ttk.Checkbutton(more, text="顯示設置標籤頁",
                    variable=include_ui).grid(row=5, column=1, sticky="w",
                                              pady=6)   # STRING 62206
    # 清單28 DIALOG 353 欄位補齊（evidence28_maker.md 欄位序）：
    # 方案名/自定義背景圖/腳本標籤頁列舉/自動打包插件/會員去廣告/
    # 是否支援登錄模式(62290)/託盤圖示；神盾詢問為使用者規格追加
    _extra_cfg = config.get("extra") or {}
    scheme_var = tk.StringVar(value=_extra_cfg.get("scheme_name", ""))
    bg_var = tk.StringVar(value=config.get("background_image", ""))
    tab_var = tk.StringVar(value=_extra_cfg.get(
        "script_tab", "顯示所有腳本標籤頁"))
    tray_var = tk.StringVar(value=config.get("tray_icon_file", ""))
    autopack_var = tk.IntVar(value=1 if _extra_cfg.get("auto_pack_plugin") else 0)
    noads_var = tk.IntVar(value=1 if _extra_cfg.get("member_no_ads") else 0)
    login_var = tk.IntVar(value=1 if _extra_cfg.get("support_login") else 0)
    # 清單44：支援試用/顯示留言/自定義廣告條接線（原主路徑缺欄位）
    trial_support_var = tk.IntVar(
        value=1 if _extra_cfg.get("support_trial") else 0)
    trial_minutes_var = tk.StringVar(
        value=str(_extra_cfg.get("trial_time", 0) or 0))
    message_var = tk.IntVar(
        value=1 if _extra_cfg.get("show_message_page") else 0)
    banner_var = tk.StringVar(value=str(
        _extra_cfg.get("ad_banner") or _extra_cfg.get("UserBanner") or ""))
    shield_ask_var = tk.IntVar(value=1 if config.get("shield_ask", 1) else 0)
    shield_def_var = tk.IntVar(value=1 if config.get("shield_default", 0) else 0)
    _rows = (("方案名：", ttk.Entry(more, textvariable=scheme_var,
                                    width=32, font=FONT)),
             ("自定義背景圖：", ttk.Entry(more, textvariable=bg_var,
                                          width=32, font=FONT)),
             ("腳本標籤頁：", ttk.Combobox(
                 more, textvariable=tab_var, state="readonly", width=30,
                 font=FONT, values=("顯示所有腳本標籤頁",
                                    "隱藏所有腳本標籤頁",
                                    "只顯示第一個腳本標籤頁"))),
             ("託盤圖示 (.ico)：", ttk.Entry(more, textvariable=tray_var,
                                              width=32, font=FONT)))
    for _r, (_lab, _w) in enumerate(_rows, start=6):
        ttk.Label(more, text=_lab, font=FONT).grid(
            row=_r, column=0, sticky="e", padx=8, pady=4)
        _w.grid(row=_r, column=1, sticky="w", pady=4)
    for _r, (_lab, _var) in enumerate((
            ("自動打包插件", autopack_var), ("會員去廣告", noads_var),
            ("是否支援登錄模式", login_var),
            ("支援小精靈試用", trial_support_var),
            ("顯示留言頁面", message_var),
            ("啟動時詢問是否綁定神盾（追加）", shield_ask_var),
            ("預設綁定神盾（不詢問時）", shield_def_var)), start=10):
        ttk.Checkbutton(more, text=_lab, variable=_var).grid(
            row=_r, column=1, sticky="w", pady=2)
    ttk.Label(more, text="試用時間（分鐘，弱推定）：", font=FONT).grid(
        row=17, column=0, sticky="e", padx=8, pady=4)
    ttk.Entry(more, textvariable=trial_minutes_var, width=10,
              font=FONT).grid(row=17, column=1, sticky="w", pady=4)
    ttk.Label(more, text="自定義廣告條：", font=FONT).grid(
        row=18, column=0, sticky="e", padx=8, pady=4)
    ttk.Entry(more, textvariable=banner_var, width=32,
              font=FONT).grid(row=18, column=1, sticky="w", pady=4)
    ttk.Label(more, text="勾支援試用並填 >0 才啟用本機計時；原版"
                         "試用註冊碼在後臺設置，單位分鐘僅弱推定。",
              font=FONT_SMALL, foreground="#555555", wraplength=420,
              justify="left").grid(row=19, column=1, sticky="w")

    group = ttk.LabelFrame(page, text="下面是需要製作為小精靈的腳本檔案")
    group.pack(fill="x", padx=6, pady=6)
    body = ttk.Frame(group)
    body.pack(fill="x", padx=6, pady=6)
    lst = tk.Listbox(body, height=3, font=FONT)  # 清單62 縮小讓底部按鈕露出
    lst.pack(side="left", fill="both", expand=True)
    for name in (script_names or config.get("scripts") or []):
        lst.insert("end", _resolve_script_name(str(name)))
    if lst.size():
        lst.selection_set(min(max(_cfg_int("selected_index", 0), 0),
                              lst.size() - 1))
    count_var = tk.StringVar()

    def _count():
        count_var.set("腳本數：%d" % lst.size())        # 352 腳本數：

    def _entries():
        return list(lst.get(0, "end"))

    def _apply(entries, index):
        lst.delete(0, "end")
        for entry in entries:
            lst.insert("end", entry)
        if entries:
            lst.selection_set(min(max(index, 0), len(entries) - 1))
            lst.see(lst.curselection()[0])
        _count()

    def _move(delta):
        sel = lst.curselection()
        if not sel and delta != 9:
            return  # 無選取按移除/上移/下移不可誤刪第一個（實測異常）
        entries, index = move_script_entry(
            _entries(), sel[0] if sel else 0, delta)
        _apply(entries, index)

    def _add():
        paths = filedialog.askopenfilenames(
            parent=win, title="增加腳本",
            filetypes=[("腳本檔案(*.Q)", "*.Q"), ("所有檔", "*.*")])
        if not paths:
            return  # 取消選檔不改變選中腳本
        entries = _entries()
        for path in paths:  # 同腳本重複加入跳過（清單 F36 先例）
            if path not in entries:
                entries.append(path)
        _apply(entries, len(entries) - 1 if entries else 0)

    side = ttk.Frame(body)
    side.pack(side="left", padx=(6, 0))
    for text, func in (("增加腳本", _add), ("移除", lambda: _move(0)),
                       ("移除所有", lambda: _move(9)),
                       ("上移", lambda: _move(-1)),
                       ("下移", lambda: _move(1))):
        ttk.Button(side, text=text, width=12, command=func).pack(pady=1)  # 清單62
    ttk.Label(side, textvariable=count_var, font=FONT_SMALL).pack(pady=4)
    _count()

    auto_row = ttk.Frame(page)
    auto_row.pack(fill="x", padx=12, pady=4)
    auto_enabled = tk.BooleanVar(
        value=bool(config.get("auto_run_enabled",
                              _cfg_int("auto_run_seconds", 0) > 0)))
    ttk.Checkbutton(auto_row, text="啟動小精靈後過",
                    variable=auto_enabled).pack(side="left")
    auto_var = tk.StringVar(value=str(max(0, _cfg_int("auto_run_seconds", 0))))
    ttk.Spinbox(auto_row, from_=0, to=3600, width=6,
                textvariable=auto_var, font=FONT).pack(side="left", padx=4)
    ttk.Label(auto_row, text="秒自動執行上面選中的腳本",
              font=FONT).pack(side="left")
    ttk.Label(auto_row, text="默認中止熱鍵", font=FONT).pack(
        side="left", padx=(24, 4))
    stop_var = tk.StringVar(
        value=config.get("stop_hotkey_text", "F12"))    # 352 預設 F12
    ttk.Entry(auto_row, textvariable=stop_var, width=10,
              font=FONT).pack(side="left")

    desc_group = ttk.LabelFrame(page, text="請在這裡為您的小精靈加入使用說明")
    desc_group.pack(fill="both", expand=True, padx=6, pady=6)
    desc = tk.Text(desc_group, height=2, width=36, font=FONT, wrap="word")  # 清單62 使用說明框縮小
    desc.insert("1.0", config.get("description", ""))
    desc.pack(side="left", fill="both", expand=True, padx=6, pady=6)
    hist = ttk.Frame(desc_group)
    hist.pack(side="left", padx=(0, 6))
    ttk.Label(hist, text="歷史記錄", font=FONT_SMALL).pack()
    hist_values = [str(v) for v in config.get("history_versions") or ["1"]]
    history_var = tk.StringVar(
        value=str(config.get("history_version", hist_values[-1])))
    history_combo = ttk.Combobox(hist, textvariable=history_var, width=6,
                                 state="readonly", font=FONT,
                                 values=tuple(hist_values))
    history_combo.pack(pady=2)

    def _hist_add():
        values, nxt = package_history_add(
            list(history_combo.cget("values")))
        history_combo.configure(values=tuple(values))
        history_var.set(nxt)

    def _hist_del():
        values, current = package_history_delete(
            list(history_combo.cget("values")), history_var.get())
        history_combo.configure(values=tuple(values))
        history_var.set(current)

    ttk.Button(hist, text="添加", width=8, command=_hist_add).pack(pady=2)
    ttk.Button(hist, text="刪除", width=8, command=_hist_del).pack(pady=2)

    tpl = ttk.LabelFrame(win, text="請在這裡選擇按鍵小精靈模版")
    tpl_var = tk.IntVar(value=min(2, max(0, _cfg_int("template", 0))))
    for i, text in enumerate((
            "免費型（免費使用；帶兄弟軟體廣告條）",
            "會員型（會員使用；可自己定制廣告條和界面）",
            "商業型（申請使用；增加了小精靈註冊功能）")):  # STRING 62018
        ttk.Radiobutton(tpl, text=text, variable=tpl_var,
                        value=i).pack(anchor="w", padx=10, pady=1)
    bar = ttk.Frame(win)
    bar.pack(side="bottom", fill="x", padx=8, pady=(2, 10))
    tpl.pack(side="bottom", fill="x", padx=8, pady=(4, 2))
    notebook.pack(fill="both", expand=True, padx=8, pady=8)
    ttk.Label(bar, text="申請商業小精靈，月入3000攻略！",
              font=FONT_SMALL, foreground="#0645ad").pack(side="left")

    def _generate():
        scripts = [_resolve_script_name(p) for p in _entries()]
        if scripts != _entries():
            _apply(scripts, lst.curselection()[0]
                   if lst.curselection() else 0)
        if not scripts:
            # STRING 62030「#1001：沒有選擇腳本檔案！」
            messagebox.showwarning("製作按鍵小精靈",
                                   "#1001：沒有選擇腳本檔案！",
                                   parent=win)
            return
        if len(scripts) > 100:
            # STRING 62326 超過100個詢問是否只製作前100個
            if not messagebox.askyesno(
                    "製作按鍵小精靈",
                    "製作小精靈的腳本不能超過100個，點擊“是”則製作"
                    "包含前100個腳本的小精靈，是否繼續？", parent=win):
                return
            scripts = scripts[:100]
        missing = [p for p in scripts if not os.path.isfile(p)]
        if missing:
            messagebox.showwarning(
                "製作按鍵小精靈", _script_missing_message(missing),
                parent=win)
            return
        if icon_var.get().strip() and \
                not os.path.isfile(icon_var.get().strip()):
            # STRING 62225「圖示檔不存在，是否繼續製作小精靈？」
            if not messagebox.askyesno(
                    "製作按鍵小精靈", "圖示檔不存在，是否繼續製作小精靈？",
                    parent=win):
                return
            icon_var.set("")
        elif icon_var.get().strip() and not icon_var.get().strip(
                ).lower().endswith(".ico"):
            # STRING 62260「檔不是圖示檔，是否製作小精靈？」
            if not messagebox.askyesno(
                    "製作按鍵小精靈", "檔不是圖示檔，是否製作小精靈？",
                    parent=win):
                return
        try:
            auto = int(float(auto_var.get() or 0))
        except (ValueError, OverflowError):
            auto = -1
        if auto_enabled.get() and not (0 <= auto <= 3600):
            messagebox.showwarning(
                "製作按鍵小精靈", "自動執行秒數須為 0~3600 的整數。",
                parent=win)
            return
        auto = max(0, min(3600, auto))
        stop_text = stop_var.get().strip()
        if not stop_text:
            # STRING 62032「#1028：沒有指定中止熱鍵！」
            messagebox.showwarning("製作按鍵小精靈",
                                   "#1028：沒有指定中止熱鍵！",
                                   parent=win)
            return
        stop_vk, stop_mod = 123, 0
        if parse_key is not None:
            try:
                parts = [p.strip() for p in stop_text.split("+") if p.strip()]
                stop_vk = parse_key(parts[-1]) if parts else 123
                mods = {"alt": 1, "ctrl": 2, "control": 2, "shift": 4,
                        "win": 8}
                stop_mod = sum(mods.get(p.lower(), 0) for p in parts[:-1])
            except Exception:
                messagebox.showwarning(
                    "製作按鍵小精靈",
                    "#1028：沒有指定中止熱鍵！（無法辨識：%s）" % stop_text,
                    parent=win)
                return
        if not stop_vk:
            messagebox.showwarning("製作按鍵小精靈",
                                   "#1028：沒有指定中止熱鍵！",
                                   parent=win)
            return
        try:
            trial_minutes = int(float(trial_minutes_var.get() or 0))
            if trial_minutes < 0:
                raise ValueError
        except (TypeError, ValueError, OverflowError):
            messagebox.showwarning("製作按鍵小精靈",
                                   "設置的試用時間不正確！", parent=win)
            return
        sel = lst.curselection()
        result.update(
            name=name_var.get().strip(),
            description=desc.get("1.0", "end").strip(),
            include_ui=int(include_ui.get()),
            auto_run_enabled=bool(auto_enabled.get()),
            auto_run_seconds=auto if auto_enabled.get() else 0,
            auto_run_seconds_raw=auto,
            stop_hotkey=stop_vk, stop_hotkey_mod=stop_mod,
            stop_hotkey_text=stop_text,
            template=tpl_var.get(),
            scripts=scripts,
            selected_index=sel[0] if sel else 0,
            history_version=history_var.get(),
            history_versions=list(history_combo.cget("values")),
            icon_file=icon_var.get().strip(),
            tray_icon_file=tray_var.get().strip(),
            background_image=bg_var.get().strip(),
            elf_type=("free", "member", "commerce")[tpl_var.get()],
            shield_ask=int(shield_ask_var.get()),
            shield_default=int(shield_def_var.get()),
            extra_settings={
                "scheme_name": scheme_var.get().strip(),
                "script_tab": tab_var.get(),
                "auto_pack_plugin": int(autopack_var.get()),
                "member_no_ads": int(noads_var.get()),
                "support_login": int(login_var.get()),
                "support_trial": int(trial_support_var.get()),
                "trial_time": trial_minutes,
                "show_message_page": int(message_var.get()),
                "ad_banner": banner_var.get().strip(),
                "hide_setup_tab": 0 if include_ui.get() else 1},
            build_mode=build_var.get())
        win.destroy()

    ttk.Button(bar, text="退出", width=12,
               command=win.destroy).pack(side="right", padx=4)  # 351 退出
    ttk.Button(bar, text="生成", width=12,
               command=_generate).pack(side="right", padx=4)
    win.bind("<Escape>", lambda _e: win.destroy())
    center_window(win, parent if _ok else None)
    try:
        win.grab_set()
    except tk.TclError:
        pass
    win.wait_window(win)
    return result or None


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    script_path = argv[0] if argv else find_default_script()
    root = tk.Tk()
    try:
        ttk.Style(root).theme_use("clam")
    except tk.TclError:
        pass
    RunnerWindow(root, script_path)
    center_window(root)
    root.mainloop()
    force_exit_if_residual()   # 關閉後無殘留執行緒（Step13）
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

