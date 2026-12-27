# -*- coding: utf-8 -*-
"""按鍵精靈9 Step13 — 神盾（用戶態降級實作，純 Python）。

原版證據（evidence/decompile/main_dialogs.txt）：
- MENU 264 神盾六型 id 32870-32875：青銅級A型神盾（穩定性好）/
  青銅級B型神盾/白銀級A型神盾/白銀級B型神盾/黃金級A型神盾/
  黃金級B型神盾（功能強大）。六型實際差異無證據，不編造：
  本復刻版六型共用同一套用戶態保護，僅選單標註照原文。
- STRING 32819/32982 工具提示「啟動按鍵精靈保護系統，讓按鍵精靈
  不受其他程式攻擊」；32762 已啟動；61935 啟動成功；
  61980「#0002：神盾啟動錯誤，錯誤代碼=%d」；
  62351「您上次使用的神盾是：%s」；62137 試用/會員到期引擎停止
  （線上授權，本復刻版不連網、不假裝會員狀態）。
- DIALOG 203「按鍵精靈 - 神盾」400x218：請輸入註冊碼/註冊綁定/
  解除綁定（會員線上綁定，降級明說，不假裝綁定成功）。

清單26/30/31/33 更正：hknm_tmp.sys 是鍵盤熱鍵過濾驅動
（HotkeyMode=2），不是神盾本體。神盾本體是內嵌 ShieldModule.dat
基礎包（SD000 用戶態按名載入、SD001 x86/SD002 x64 Loader 驅動
\\Device\\Shield_Loader、SD003/004 用途未解）＋網頁選型：
神盾按鈕開 DIALOG 471 載 anjianshieldV1-cht.php（x64 加
?sys=x64），網頁以 order.shield.<名稱>.<flags>.<SDModID> 回呼，
再由 download.aspx?SDModID=%s 下載模組包啟用 SD000；六型名稱
↔ SDModID/flags 對應在伺服器端，未解。MENU 264 六型文字存在
但未保護區無載入/handler（疑舊版殘留或 VMProtect 路徑，推定）。
免費開源定位：本版不連原版伺服器、不下載原版模組，為用戶態
降級：視窗標題隨機化、程序 DACL、看門狗子程序、引擎異常
自動重啟；無法對抗內核反外掛，六型層級為自訂推定明標。

清單34 深挖（evidence34_shield_qmn.md）：SD001/SD002 Loader
未保護 .text 有完整 IRP 分派，唯一 IOCTL 0x80022004 接收
「TC」手寫載入格式的內核載荷（x86 版 0x112/檔頭 0x34、
x64 版 0x111/檔頭 0x40）；flags 0x400=把 winio/qmhelper/
qmdispatch 自 PEB 載入鏈摘除、0x800=cfgdll 包裝物件回呼後
FreeLibrary 卸載、0x2000=同卸載後以 0x2000 模式重建；
SD003/004 仍為同族加密載荷、用途未解（不對應六型/位元數）。
qmn 編譯期間全域加密回呼由 Blowfish 包裝換成 VMProtect 區
函數，證書導入流程在保護區、格式未解。本版不複刻上述
內核/隱藏/授權機制，僅以常數與純函式記錄證據供降級說明。

清單35 深挖（evidence35_shield_qmn_elf.md）：cfgdll.dll 本體
是熱鍵 hook DLL（版本資訊自述 hotkey detection；ordinal
1/9=裝 WH_KEYBOARD/WH_MOUSE hook、2/7=卸 hook），故 flags
0x800=卸鍵盤+滑鼠 hook 後 FreeLibrary、0x2000=同卸載後經
Blowfish 衍生路徑變換重載 cfgdll（改名副本為推定）；模板
啟動初始化即釋放 cfgdll+ShieldModule 檔案（證實），但
SD000 載入/62003 詢問時機仍在 VMProtect 區未解。加密回呼
另有變體：一般加密腳本用金鑰字串變換版、小精靈打包依旗標
選變換版或 VMProtect 版、qmn 用另一 VMProtect 版。

清單36：新版 2014 神盾模組改外置隨附（結構見
evidence36_newshield.md）。復刻版不打包原版神盾檔，只支援
使用者自備 ShieldModule.dat 的偵測/結構驗證介面，舊神盾
錯誤敘述已移除，自製用戶態保護維持降級明標。

清單39-D（證據優先）：六型差異（名稱↔flags/SDModID/下載包）
在伺服器端、靜態無證據（evidence30 §2.1/2.4、evidence33
§2.1/2.2），不自創每型分級行為：六型共用同一套既有用戶態
降級組合，僅選單文字（MENU 264）、上次型號（STRING 62351）
與啟動/已啟動/錯誤提示（61935/32762/61980）照原版證據；
勾選標記、停止項、外置模組提示為復刻版 UI，明標非原版。
flags 0x400/0x800/0x2000 機制證據（0x69d080，evidence34/35）
只記錄於 shield_flag_plan，不複刻 PEB 摘除/cfgdll 卸載重載。
"""
import hashlib
import json
import os
import zipfile
import random
import string
import subprocess
import sys
import threading
import time

# MENU 264（id, 原文標籤）——順序/文字照反編譯原文
SHIELD_TYPES = (
    (32870, "青銅級A型神盾（穩定性好）"),
    (32871, "青銅級B型神盾"),
    (32872, "白銀級A型神盾"),
    (32873, "白銀級B型神盾"),
    (32874, "黃金級A型神盾"),
    (32875, "黃金級B型神盾（功能強大）"),
)
SHIELD_LABELS = tuple(label for _id, label in SHIELD_TYPES)

TIP_TEXT = "啟動按鍵精靈保護系統，讓按鍵精靈不受其他程式攻擊"  # 32819/32982
ALREADY_TEXT = "您已經啟動了“神盾”保護系統\n神盾已啟動"        # STRING 32762
# STRING 61935 去除 <b>/<hr>/<ct> 標記後的原文
SUCCESS_TEXT = ("您知道嗎\n“神盾”保護系統已經啟動成功，"
                "它將保護您的按鍵精靈不受其他惡意程式的攻擊")
ERROR_TEXT = "#0002：神盾啟動錯誤，錯誤代碼=%d\n點擊[確定]後上網查看解決辦法！"  # 61980
LAST_TEXT = "您上次使用的神盾是：%s"                            # STRING 62351
# 模板（小精靈）文案：與主程式同 id 不同文，不可混用（evidence30 §2.6）
ASK_TEXT = ("打開神盾功能可以保護本程式不被其他軟體破壞，但可能"
            "會導致死機，您是否需要立刻打開神盾功能？ ")  # 模板 STRING 62003（尾空格照原文）
ASK_DESC = "啟動神盾保護系統，讓您的按鍵小精靈不受其它軟體的檢測和攻擊！"  # 模板 61982
STARTED_TEXT = "神盾已啟動"                                     # 模板 STRING 61981
TEMPLATE_ERROR_TEXT = ("神盾啟動錯誤，錯誤代碼=%d\n請注意：\n"
                       "1、必須使用Windows的管理員帳號登陸\n"
                       "2、重新啟動本軟體，再嘗試打開神盾\n"
                       "如果依然出錯，請聯繫我們解決，郵箱 "
                       "hi@vrbrothers.com")                     # 模板 STRING 61980
OS_UNSUPPORTED_TEXT = "對不起，您的作業系統不支援這項功能！"    # 模板 STRING 61979
MAIN_OS_UNSUPPORTED_TEXT = "#0003：對不起，您的作業系統不支援這項功能！"  # 主程式 61979

# 每項證據：(項目, 資源 id, 來源, 使用點/位址, 分級)
# 位址為主程式 VA（evidence28/30/31/33/34）；「無 xref」=未保護
# .text 無 push imm，顯示邏輯可能在 VMProtect 區，不得宣稱流程。
SHIELD_EVIDENCE = (
    ("六型選單文字", "MENU 264 / 32870-32875", "主程式",
     "RVA 0x668918、162B、根 Dummy；未保護區無載入/handler", "文字證實/差異未解"),
    ("神盾按鈕提示", "STRING 32819/32982", "主程式",
     "handler 0x430870→0x48ad10 開 DIALOG 471 網頁選型", "證實"),
    ("已啟用按鈕禁用", "command 32819/32982", "主程式",
     "update handler 0x466b90/0x430960 查物件 +0xc，啟用成功 "
     "0x69d18a 寫 +0xc=1", "證實"),
    ("已啟動提示", "STRING 32762", "主程式", "未保護 .text 無 xref", "文案證實/顯示未解"),
    ("啟動成功提示", "STRING 61935", "主程式",
     "push @0x48af40，啟用 0x69d020 回 0 時顯示", "證實"),
    ("啟動錯誤提示", "STRING 61980", "主程式", "未保護 .text 無 xref", "文案證實/顯示未解"),
    ("上次使用的神盾", "STRING 62351", "主程式",
     "push @0x46d1f2；讀 qmacro.ini [shield] name @0x46d1c0", "證實"),
    ("啟用前詢問", "STRING 62003", "模板", "未保護 .text 無 xref，詢問時機未解",
     "文案證實/時機未解"),
    ("詢問說明", "STRING 61982", "模板", "未保護 .text 無 xref", "文案證實/位置推定"),
    ("已啟動狀態", "STRING 61981", "模板", "未保護 .text 無 xref", "文案證實/顯示未解"),
    ("需管理員錯誤", "STRING 61980", "模板", "未保護 .text 無 xref", "文案證實/顯示未解"),
    ("flags 分支", "0x400/0x800/0x2000", "主程式",
     "0x69d080 bitmask；語意定版 evidence34/35", "機制證實/六型對應未解"),
)

# 清單26 反編譯證據（靜態分析，位址為主程式 VA；詳見證據 EVIDENCE.md）
HOTKEY_DRIVER = {
    "file": "hknm_tmp.sys", "service": "jdy#hook",
    "device": r"\\.\hkSymbolicLink", "embedded_va": 0x7E054C,
    "embedded_len": 27264, "xor_key": 0x7D, "retry_max": 4,
    "role": "鍵盤熱鍵過濾（硬體熱鍵模式 HotkeyMode=2），非進程保護",
}
HOTKEY_IOCTLS = {   # 清單30驅動分派表 0x12200 定版（更正清單26猜反）
    0x80002000: (0, (4, 4), "DISABLE"),
    0x80002004: (0x6BC443, (4, 4), "ENABLE（ADD 後立即呼叫）"),
    0x8000200C: (0x6BC511, (4, 4), "CLEAN＋停 APC/ZwClose"),
    0x80002014: (0x6BC3C3, (2, 4), "ADD（回 id，表 50 槽）"),
    0x80002018: (0x6BC414, (4, 4), "DELETE（以 id）"),
    0x8000201C: (0x6BC319, (8, 4), "APC_INIT {callback,threadHandle}"),
    0x80002020: (0x6BC4B1, (4, 4), "CLEAN"),
    0x80002024: (0x6BC5DC, (4, 4), "GETLASTKEY（bool=讀後清除）"),
}
# HotkeyMode 工廠（證實 0x69aa70）：0 hook/1 RegisterHotKey(增強)/
# 2 hknm 驅動(硬體)/3 外掛/4 GetKeyState 輪詢；名稱對應推定
HOTKEY_MODE_IMPL = {0: "hook", 1: "RegisterHotKey", 2: "hknm驅動",
                    3: "外掛", 4: "GetKeyState輪詢"}
SHIELD_MODULE = {
    "dir": "qmacro\\shield\\", "package": "ShieldModule.dat（內嵌 XOR0x7d zip）",
    "ini": "shield.ini [SHIELD] Version", "module_file": "SD000.dat",
    "loader_va": (0x69C680, 0x69CED0),
    # 清單30證實：內嵌包 version=0 基礎包；SD001 x86/SD002 x64
    # Loader 驅動（\Device\Shield_Loader），SD000/003/004 加密載荷；
    # 六型選型走網頁 order.shield 回呼+download.aspx?SDModID 下載，
    # 六型↔SDModID 對應在伺服器端未解
    # 清單31：SD003/004 用途未解（用戶態只按名載 SD000，證據
    # evidence31_shield_elf.md）；MENU 264 六型文字與現版逐字一致證實
    "sd003_004": "用途未解（加密載荷，勿對應六型/位元數）",
    "files": ("SD000.dat", "SD001.dat", "SD002.dat", "SD003.dat",
              "SD004.dat", "Shield.ini"),
    "note": "內嵌基礎包+網頁選型下載；六型對應未解",
    # 清單33：order.shield.<名稱>.<flags>.<SDModID>（0x48ae10
    # 以 '.' 切分，取索引 1/2/3；索引0 為 order.shield 後的空字串）
    "web_url": "http://zy.anjian.com/soft/anjian/anjianshieldV1-cht.php",
    "web_url_x64_suffix": "?sys=x64",
    "order_format": "order.shield.<名稱>.<flags>.<SDModID>",
    "download_url": "http://hi.vrbrothers.com/xjl/download.aspx?SDModID=%s",
    "menu264_handler": "未保護區無載入/handler（證實）；舊版殘留或"
                       "VMProtect 路徑為推定",
    # 清單34：Loader 分派/TC 載荷/簽章（evidence34 §2）
    "loader_device": r"\Device\Shield_Loader",
    "loader_symlink": r"\DosDevices\Shield_Loader",
    "loader_ioctl": 0x80022004,
    "loader_signer": "福州创意嘉和软件有限公司（VeriSign Class 3 "
                     "Code Signing 2010 CA，2013-01-07–2015-01-07，"
                     "時間戳 2013-01-31）",
    "sd003_004_detail": "同族加密載荷（熵 7.476/7.298、無明文字串、"
                        "與 SD000 同秒時間戳）；用途未解，"
                        "TC 內核載荷候選為推定、不對應位元數",
}


# ------------------------------------------------- 清單36 外置神盾模組支援
# 新版 2014.0.2.15042：ShieldModule.dat 改外置隨附（91,322 B，
# zip：SD000 35,380/SD001 28,200/SD002 32,048/SD003 11,338/
# SD004 5,430/Shield.ini version=0），六型未見新增。舊版內嵌
# 92,819 B。原版模組為商業檔案，復刻版不打包、不散佈；以下
# 僅支援使用者自備檔案的偵測與結構驗證，不解壓執行、不載入
# 原版驅動/載荷，模組內部運行不保證、Windows 真機待測。
EXTERNAL_SHIELD_FILES = ("SD000.dat", "SD001.dat", "SD002.dat",
                         "SD003.dat", "SD004.dat", "Shield.ini")
EXTERNAL_SHIELD_NOTE = ("完整神盾功能需要使用者自備按鍵精靈原版 "
                        "ShieldModule.dat（放程式目錄、shield\\ 或 "
                        "qmacro\\shield\\），本專案不隨包提供原版檔案；"
                        "不放檔案時神盾為用戶態降級保護（watchdog/DACL/"
                        "隨機標題/偵錯器偵測）；放了目前僅偵測驗證結構、"
                        "不載入原版驅動，完整運行不保證。")


def external_shield_candidates(base_dir=None):
    """使用者自備 ShieldModule.dat 候選路徑（程式目錄優先，
    次 qmacro/shield/ 原版釋放目錄）。"""
    base = base_dir or os.path.dirname(os.path.abspath(__file__))
    return [os.path.join(base, "ShieldModule.dat"),
            os.path.join(base, "qmacro", "shield", "ShieldModule.dat"),
            os.path.join(base, "shield", "ShieldModule.dat")]


def inspect_external_shield_module(path):
    """驗證外置 ShieldModule.dat 結構（zip 條目+Shield.ini
    version），回 dict；不解壓到磁碟、不執行任何內容。"""
    result = {"path": path, "state": "missing", "ready": False,
              "files": {}, "version": None, "sha256": None,
              "missing_files": list(EXTERNAL_SHIELD_FILES),
              "file_count": 0,
              "expected_count": len(EXTERNAL_SHIELD_FILES),
              "message": "未找到外置神盾模組 ShieldModule.dat"
                         "（使用者自備，復刻版不隨包提供）"}
    if not path or not os.path.isfile(path):
        return result
    try:
        with open(path, "rb") as fh:
            result["sha256"] = hashlib.sha256(fh.read()).hexdigest()
        with zipfile.ZipFile(path) as zf:
            names = {}
            for info in zf.infolist():
                names[os.path.basename(info.filename)] = info
            missing = [n for n in EXTERNAL_SHIELD_FILES
                       if n not in names]
            result["files"] = {n: names[n].file_size
                               for n in EXTERNAL_SHIELD_FILES
                               if n in names}
            result["missing_files"] = missing
            result["file_count"] = len(result["files"])
            if missing:
                result["state"] = "invalid"
                result["message"] = ("外置神盾模組結構不完整，缺少："
                                     + "、".join(missing))
                return result
            ini = zf.read(names["Shield.ini"].filename)
        text = ini.decode("utf-8", "replace")
        for line in text.splitlines():
            if line.strip().lower().startswith("version"):
                result["version"] = line.split("=", 1)[-1].strip()
    except (OSError, zipfile.BadZipFile) as exc:
        result["state"] = "invalid"
        result["message"] = "外置神盾模組無法讀取：%s" % exc
        return result
    result["state"] = "ready"
    result["ready"] = True
    result["message"] = ("外置神盾模組結構驗證通過"
                         "（version=%s）；%s"
                         % (result["version"], EXTERNAL_SHIELD_NOTE))
    return result


def find_external_shield_module(base_dir=None):
    """依候選路徑找使用者自備模組，回 inspect 結果 dict；
    全缺回 missing 狀態（明確提示，不假裝已啟用真神盾）。"""
    for cand in external_shield_candidates(base_dir):
        if os.path.isfile(cand):
            return inspect_external_shield_module(cand)
    return inspect_external_shield_module(
        external_shield_candidates(base_dir)[0])


def external_shield_menu_label(info):
    """外置模組選單狀態行（清單39-D）。原版無此選單行（新版
    ShieldModule.dat 外置隨附見 evidence36），文案為復刻版
    繁中提示、明標使用者自備，不冒充原版 STRING。"""
    if not isinstance(info, dict):
        return "外置神盾模組：狀態未知（復刻版提示）"
    state = info.get("state")
    if state == "ready":
        return ("外置神盾模組：version=%s，結構驗證通過（%d/%d 檔，"
                "使用者自備原版檔，僅偵測驗證結構、不載入原版驅動，"
                "完整運行不保證）"
                % (info.get("version"), info.get("file_count", 0),
                   info.get("expected_count",
                            len(EXTERNAL_SHIELD_FILES))))
    if state == "invalid":
        missing = info.get("missing_files") or []
        detail = ("缺少：" + "、".join(missing)) if missing else \
            (info.get("message") or "結構不完整")
        return "外置神盾模組：結構不完整（%s）" % detail
    return ("外置神盾模組：未偵測到 ShieldModule.dat（完整神盾功能"
            "需自備原版檔放程式目錄/shield/qmacro\\shield，"
            "本專案不隨包提供；目前為用戶態降級保護）")


def parse_order_shield(remainder):
    """解析 order.shield 回呼剩餘字串（證據 0x46d260/0x48ae10）。

    原版流程：取 URL 最後 '/' 後尾段，刪去 'order.shield' 前綴，
    剩餘字串以 '.' 切分，索引1=名稱（寫 qmacro.ini [shield] name）、
    索引2=啟用 flags（atoi 後 bitmask）、索引3=SDModID（組
    download.aspx?SDModID=%s 並作下載 id/本地 <id>.zip 檔名）。
    故完整形如 order.shield.<名稱>.<flags>.<SDModID>。
    本函式只做離線解析供降級說明/測試，不連網、不下載模組。
    格式不符回 None（原版對欄位不足未做檢查、可能越界，本版
    不複刻該風險，明標差異）。"""
    if not isinstance(remainder, str):
        return None
    text = remainder
    if text.startswith("order.shield"):
        text = text[len("order.shield"):]
    parts = text.split(".")
    if len(parts) < 4 or parts[0] != "":
        return None
    name, flags_text, sdmodid = parts[1], parts[2], parts[3]
    if not name or not sdmodid:
        return None
    try:
        flags = int(flags_text, 10)
    except ValueError:
        flags = 0  # 原版 atoi 非數字回 0
    return {"name": name, "flags": flags, "flags_text": flags_text,
            "sdmodid": sdmodid,
            "download_url": SHIELD_MODULE["download_url"] % sdmodid,
            "zip_name": "%s.zip" % sdmodid,
            "extra": parts[4:]}


def shield_flag_plan(flags):
    """啟用 flags bitmask 分支（證據 0x69d080，語意分級）。

    證實：0x800 與 0x2000 為 else-if（0x800 優先，扣除後跳過
    0x2000 分支）；0x400 依序處理 winio.dll/qmhelper.dll/
    qmdispatch.dll 並扣除；0x800 扣除、0x2000 不扣除，剩餘
    flags 傳給 SD000 初始化（0x719570）。
    清單34 語意定版（evidence34 §3）：0x800/0x2000 分支的物件
    是 cfgdll.dll 包裝 singleton（0x69f410，+0x34=cfgdll
    ordinal 7 回呼，0x69f670=FreeLibrary 後清全域）；0x800=
    回呼後卸載不重建，0x2000=回呼卸載後以 arg 0x2000 重建
    （ctor 0x69f1f0 以 test ah,0x20 分流載入路徑）；0x400 的
    0x6a1170→0x6a1030 是把該 DLL 自 PEB Ldr 鏈（依序試
    InLoadOrder/InMemoryOrder/InInitializationOrder，首次成功
    即停）摘除。剩餘 bit 與六型對應仍未解，不自創語意。
    本版不複刻 PEB 摘除/cfgdll 卸載，actions 僅供降級說明。"""
    try:
        value = int(flags)
    except (TypeError, ValueError):
        value = 0
    remaining = value
    branch = None
    actions = []
    if value & 0x800:
        branch = 0x800
        remaining -= 0x800
        actions.append("cfgdll ordinal7 卸鍵盤+滑鼠 hook 後 FreeLibrary 卸載（不重建）")
    elif value & 0x2000:
        branch = 0x2000  # 不扣除，留在 remaining 傳給 SD000
        actions.append("cfgdll ordinal7 卸 hook 卸載後以 0x2000 模式重建（Blowfish 衍生路徑重載）")
    dlls = ()
    if value & 0x400:
        dlls = ("winio.dll", "qmhelper.dll", "qmdispatch.dll")
        remaining -= 0x400
        actions.append("winio/qmhelper/qmdispatch 自 PEB Ldr 鏈摘除")
    actions.append("載入 SD000.dat 並以剩餘 flags 初始化")
    return {"flags": value, "branch": branch, "dlls": dlls,
            "remaining": remaining, "module_file": "SD000.dat",
            "actions": tuple(actions),
            "bit_meaning": "0x400/0x800/0x2000 機制證實（見 actions）；"
                           "其餘 bit 與六型對應未解（不自創語意）"}


# 清單34 證據常數（靜態分析定版；詳見 evidence34_shield_qmn.md）
SHIELD_LOADER = {
    "x86": {"file": "SD001.dat", "size": 28200, "machine": 0x14C,
            "entry_rva": 0x1120, "pdb": "Loader_un.pdb",
            "imports": 14, "output_len": 4},
    "x64": {"file": "SD002.dat", "size": 31784, "machine": 0x8664,
            "entry_rva": 0x11B0, "pdb": "LoaderX64_un.pdb",
            "imports": 12, "output_len": 8},
    "device": r"\Device\Shield_Loader",
    "symlink": r"\DosDevices\Shield_Loader",
    "ioctl": 0x80022004,  # 唯一接受碼；其他回 0xC00000BB
    "ioctl_method": "METHOD_BUFFERED（method 位 0，access 0）",
    "bad_length_status": 0xC0000206,
    "payload_magic": 0x4354,  # 'TC\0\0'
    "signer": SHIELD_MODULE["loader_signer"],
    "note": "DriverEntry/MajorFunction 指派在 VMProtect 區；"
            "分派函數本體在未保護 .text（證實）",
}
# TC 手寫載入格式（Loader 未保護載入器反組譯定版）
TC_PAYLOAD = {
    "x86": {"version": 0x112, "header_size": 0x34,
            "fields": {"+0x00": "magic 0x4354", "+0x04": "version 0x112",
                       "+0x08": "entry 偏移", "+0x0c": "preferred base",
                       "+0x10": "image size", "+0x14": "reloc 表偏移",
                       "+0x18": "import 表偏移", "+0x24": "section 表偏移",
                       "+0x28": "check 值（須等於輸入首 dword）"}},
    "x64": {"version": 0x111, "header_size": 0x40,
            "fields": {"+0x00": "magic 0x4354", "+0x04": "version 0x111",
                       "+0x08": "entry 偏移", "+0x10": "preferred base(qword)",
                       "+0x18": "image size(qword)", "+0x20": "reloc 表偏移",
                       "+0x24": "import 表偏移", "+0x30": "section 表偏移",
                       "+0x34": "check 值（須等於輸入首 dword）"}},
    "reloc_type": 3,  # HIGHLOW；x64 亦只處理 type 3（證實）
    "import_resolver": "MmGetSystemRoutineAddress（僅 ntoskrnl 常規）",
    "entry_call": "entry(base, 1, 0)；失敗再 entry(base, 0, 0) 後釋放",
}
SD_PAYLOADS = {
    "SD000.dat": {"size": 37478, "entropy": 7.613,
                  "role": "用戶態按名載入（證實）；內部未解"},
    "SD003.dat": {"size": 11338, "entropy": 7.476,
                  "role": "用途未解（同族加密載荷；TC 候選為推定）"},
    "SD004.dat": {"size": 5431, "entropy": 7.298,
                  "role": "用途未解（同族加密載荷；TC 候選為推定）"},
}
TEMPLATE_SHIELD = {
    "strings": {61979: "對不起，您的作業系統不支援這項功能！",
                61981: "神盾已啟動",
                61982: "啟動神盾保護系統，讓您的按鍵小精靈不受其它"
                       "軟體的檢測和攻擊！"},
    "ask_text": "打開神盾功能可以保護本程式不被其他軟體破壞，但可能"
                "會導致死機，您是否需要立刻打開神盾功能？ ",  # 62003
    "trigger": "未解（61979–61982/62003 未保護區無 push xref；"
               "SD000 載入鏈未保護區可見、入口在 VMProtect 區）",
    "release_at_startup": "證實：模板初始化 0x4164bd 依序呼叫"
                          "0x416aa0/0x416c00/0x45a970（釋放 cfgdll+"
                          "ShieldModule）/0x4169e0 後進 VMProtect 區；"
                          "釋放檔案不等於已啟動神盾",
    "menu": "僅 MENU 209，無 MENU 264/六型選單（證實）",
}
QMN_EVIDENCE = {
    "make_chain": "handler 0x42d130 → 0x48aa70 編譯 0x4b4b70(1) "
                  "→ CopyFileA 產物為 <腳本>.qmn（證實）",
    "crypto_callback": "編譯期間全域 0x837c08 由 Blowfish 包裝 "
                       "0x41bd30 換成 VMProtect 區 0x41bfa0，"
                       "編譯後還原（證實換置；保護區內部未解）",
    "certificate": "STRING 62128/62130/62131 文案證實；導入流程/"
                   "證書格式未解（未保護區無 push、無 *.qmn/*.cer "
                   "filter、無樣本）",
    "compatible_with_original_qmn": False,
    "note": "本版自有封裝不互通；不解密原版 qmn、不繞作者授權證書",
}

# 清單35 證據常數（evidence35_shield_qmn_elf.md）
CFG_HOOK_DLL = {
    "file": "cfgdll.dll", "size": 60968,
    "sha256": "767b2e735693a9455a23b19e7a94643fd6095fa1158cbe22f612d657ebbb670d",
    "identity": "熱鍵 hook DLL（版本資訊 FileDescription="
                "QMacro's macro hotkey module；主程式內嵌副本與"
                "根目錄 cfgdll.dll 逐位元組相同，證實）",
    "ordinals": {
        1: "SetWindowsHookExA(WH_KEYBOARD=2, proc 0x1140)",
        2: "UnhookWindowsHookEx（鍵盤 hook）",
        4: "helper 0x1450(1)（語意未解）",
        5: "helper 0x1450(0)（語意未解）",
        6: "helper 0x14a0(arg)（語意未解）",
        7: "UnhookWindowsHookEx（鍵盤+滑鼠 hook 兩者）",
        8: "RVA 0x1000 非一般函數入口（用途未解，主程式未取用）",
        9: "helper 0x11c0(arg) 後視 arg 裝 WH_MOUSE=7 hook（proc 0x1180）",
        10: "計數<=1 時卸滑鼠 hook 後跳 0x13e0（細節未解）",
        11: "回傳共享結構指標（0x1000ba38 內容）",
    },
    "shared": "CreateFileMappingA/OpenFileMappingA/CreateEventA/"
              "OpenEventA 共享記憶體+事件（名稱未解，.data 無明文）",
    "note": "神盾 flags 卸載 cfgdll 即先卸熱鍵 hook；本版不複刻"
            "hook 注入/PEB 摘除/改名載入",
}
QMN_CALLBACKS = {
    "global": "0x837c08（加密）/0x837c0c（解密 0x41bda0）",
    "default": "0x41bd30 Blowfish 包裝（key 字串長度初始化）",
    "encrypt_script": "0x41be10：金鑰字串經 0x507516(0x30) 變換後"
                      "呼叫預設 Blowfish（0x48a82b 換置、後還原）",
    "elf_packing": "0x417fd1：[esi+0x894]==0 用 0x41be90（金鑰字串"
                   "經 0x507618 變換），非 0 用 VMProtect 版 "
                   "0x41bf10；打包後還原預設（旗標語意未解）",
    "qmn": "0x41bfa0 VMProtect 版（0x48aa8f 換置、編譯後還原預設）",
    "compiler_call": "0x4b6f55 call [0x837c08]（緩衝區長度先對齊"
                     "8 的倍數；金鑰參數來源在編譯器脈絡，未解）",
    "certificate": "證書格式/導入仍未解：全目錄無證書樣本、無 "
                   "*.qmn/*.cer filter、.key 僅 /mmt/InnerUse.key",
}


def cfg_hook_plan(flags):
    """flags 對 cfgdll 熱鍵 hook 的動作計畫（純函式，清單35）。

    只描述原版證據供降級說明；本版不裝/卸全域 hook、不載 cfgdll。"""
    plan = shield_flag_plan(flags)
    if plan["branch"] == 0x800:
        hook = "卸鍵盤+滑鼠 hook 後卸載 cfgdll（不重建）"
    elif plan["branch"] == 0x2000:
        hook = "卸 hook 卸載後以衍生路徑重載 cfgdll（重建）"
    else:
        hook = "不動 cfgdll hook（無 0x800/0x2000 分支）"
    return {"branch": plan["branch"], "hook_action": hook,
            "remaining": plan["remaining"],
            "identity": CFG_HOOK_DLL["identity"]}


def loader_ioctl_plan(arch="x86"):
    """Loader IOCTL 計畫（純函式，證據 evidence34 §2）。

    只描述原版協定供降級說明/測試；本版不載入驅動、不送 IOCTL。
    arch 非 x86/x64 回 None。"""
    info = SHIELD_LOADER.get(arch)
    if not isinstance(info, dict) or "output_len" not in info:
        return None
    return {"arch": arch, "file": info["file"],
            "device": SHIELD_LOADER["device"],
            "ioctl": SHIELD_LOADER["ioctl"],
            "input": "首 dword=check 值，其後 TC 載荷",
            "output_len": info["output_len"],
            "output": "載入後 base 位址（x86 dword/x64 qword）",
            "errors": {"wrong_ioctl": 0xC00000BB,
                       "bad_length": SHIELD_LOADER["bad_length_status"],
                       "bad_payload": 0xC0000001}}


def tc_payload_spec(arch="x86"):
    """TC 載荷檔頭規格（純函式）；arch 非 x86/x64 回 None。"""
    spec = TC_PAYLOAD.get(arch)
    if not isinstance(spec, dict):
        return None
    return {"arch": arch, "magic": SHIELD_LOADER["payload_magic"],
            "version": spec["version"],
            "header_size": spec["header_size"],
            "fields": dict(spec["fields"]),
            "reloc_type": TC_PAYLOAD["reloc_type"],
            "import_resolver": TC_PAYLOAD["import_resolver"]}
HONEST_NOTE = ("【復刻版降級說明】原版神盾為內嵌模組包＋網頁選型下載"
               "（ShieldModule.dat 基礎包、六型對應在伺服器端未解），"
               "本版無法複刻其保護、"
               "也無法對抗內核反外掛（內核反外掛仍可關閉本程式）。"
               "本版為用戶態保護：六型實際差異無靜態證據（原版僅"
               "標註穩定性好/功能強大，名稱↔flags/SDModID 對應在"
               "伺服器端未解），故六型共用同一套降級組合，不自創"
               "每型分級（非自訂推定）——標題/類名隨機化＋程序 DACL 拒絕終止/"
               "寫入記憶體（管理員與內核仍可終止）＋看門狗互守"
               "自動重啟恢復腳本＋隨機檔名副本執行＋引擎異常自動"
               "重啟＋偵錯器偵測提示。完整神盾功能需要使用者自備"
               "按鍵精靈原版 ShieldModule.dat（放程式目錄、shield\\ "
               "或 qmacro\\shield\\），本專案不隨包提供原版檔案；"
               "不放檔案時神盾為用戶態降級保護（watchdog/DACL/"
               "隨機標題/偵錯器偵測）；放了目前僅偵測驗證結構、"
               "不載入原版驅動，完整運行不保證。")

# 六型金屬分組僅供狀態檔相容/標籤分組，非行為分級：六型差異
# 無證據（MENU 264 僅文字，evidence30 §2.1），清單39-D 起
# 六型共用同一套用戶態降級組合（UNIFIED_FEATURES），不自創
# 每型 watchdog/DACL/標題頻率等差異。
SHIELD_TIERS = {
    "青銅級A型神盾（穩定性好）": 1, "青銅級B型神盾": 1,
    "白銀級A型神盾": 2, "白銀級B型神盾": 2,
    "黃金級A型神盾": 3, "黃金級B型神盾（功能強大）": 3,
}
UNIFIED_FEATURES = ("title", "engine_guard", "debugger_check",
                    "dacl", "watchdog", "random_copy")
TIER_FEATURES = {1: UNIFIED_FEATURES, 2: UNIFIED_FEATURES,
                 3: UNIFIED_FEATURES}


def tier_of(label):
    if not isinstance(label, str):
        return 0  # 清單15C：unhashable label 原 TypeError
    return SHIELD_TIERS.get(label, 0)


def tier_features(label):
    """六型共用組合（見 UNIFIED_FEATURES）；未知型號回 ()。"""
    return TIER_FEATURES.get(tier_of(label), ())


def activation_flow(label, active_type=None):
    """啟用流程決策（純函式）：invalid/already/activate。

    already 文案 STRING 32762、invalid 錯誤 STRING 61980、
    activate 成功後文案 STRING 61935（push @0x48af40）；
    原版實際流程為網頁選型→order.shield→下載→0x69d020 啟用
    （evidence33 §2.2），本版離線選單為降級、明標。"""
    if label not in SHIELD_LABELS:
        return {"action": "invalid", "ok": False,
                "message": ERROR_TEXT % 2, "evidence": "STRING 61980"}
    if active_type == label:
        return {"action": "already", "ok": True,
                "message": ALREADY_TEXT, "evidence": "STRING 32762"}
    return {"action": "activate", "ok": True,
            "message": SUCCESS_TEXT, "evidence": "STRING 61935"}


def shield_status_text(active_type=None, last_type=None):
    """狀態列文字：啟動中照模板 61981「神盾已啟動」＋型號；
    未啟動照主程式 32819 提示首行；有上次型號附 62351。
    型號/降級後綴為復刻版附加，明標非原版原文。"""
    if active_type in SHIELD_LABELS:
        return "%s：%s（用戶態降級）" % (STARTED_TEXT, active_type)
    text = TIP_TEXT
    if last_type in SHIELD_LABELS:
        text += "（%s）" % (LAST_TEXT % last_type)
    return text


def shield_menu_state(active_type=None, last_type=None, external=None):
    """選單狀態模型（純函式，供 build_shield_menu 與 mock 測試）。

    六型文字/id 照 MENU 264；checked 勾選與停止項為復刻版 UI
    （原版 MENU 264 無載入/handler 證據、無勾選證據）；
    button_enabled 對應原版 update handler 依 +0xc 禁用按鈕
    （0x466b90/0x430960），僅供狀態顯示、不鎖離線選單切換。"""
    items = []
    for cmd_id, label in SHIELD_TYPES:
        items.append({"kind": "type", "id": cmd_id, "label": label,
                      "checked": label == active_type,
                      "enabled": True, "evidence": "MENU 264"})
    return {"items": items,
            "active_type": active_type if active_type in SHIELD_LABELS
            else None,
            "button_enabled": active_type not in SHIELD_LABELS,
            "status_text": shield_status_text(active_type, last_type),
            "last_text": (LAST_TEXT % last_type)
            if last_type in SHIELD_LABELS else "",
            "external_label": external_shield_menu_label(external)
            if external is not None else ""}


# ------------------------------------------------- 程序 DACL 保護（ctypes）
PROCESS_TERMINATE = 0x0001
PROCESS_VM_WRITE = 0x0020
DACL_DENY_MASK = PROCESS_TERMINATE | PROCESS_VM_WRITE
SE_KERNEL_OBJECT = 6
DACL_SECURITY_INFORMATION = 0x00000004
ACL_REVISION = 2


def dacl_plan():
    """DACL 計畫（純函式，Mock 測試驗參數）：對 Everyone(S-1-1-0)
    拒絕 PROCESS_TERMINATE|PROCESS_VM_WRITE。管理員可取得所有權
    後改 DACL、內核不受 DACL 限制，仍可終止——明說不誇大。"""
    return {"trustee_sid": "S-1-1-0", "deny_mask": DACL_DENY_MASK,
            "rights": ("PROCESS_TERMINATE", "PROCESS_VM_WRITE"),
            "object_type": SE_KERNEL_OBJECT,
            "security_information": DACL_SECURITY_INFORMATION,
            "acl_revision": ACL_REVISION}


def _win_libs(win):
    if win is not None:
        return win.advapi32, win.kernel32
    import ctypes
    return ctypes.windll.advapi32, ctypes.windll.kernel32


def apply_process_dacl(win=None):
    """對本程序設 DACL 拒絕終止/寫入記憶體。回 (ok, 說明)。

    win 可注入假 advapi32/kernel32 供 Mock 測試；非 Windows 回
    (False, 原因) 不假裝成功。"""
    if win is None and not sys.platform.startswith("win"):
        return False, "非 Windows 平台，無程序 DACL（未套用）"
    import ctypes
    plan = dacl_plan()
    try:
        advapi32, kernel32 = _win_libs(win)
        psid = ctypes.c_void_p()
        if not advapi32.ConvertStringSidToSidW(
                plan["trustee_sid"], ctypes.byref(psid)):
            return False, "ConvertStringSidToSidW 失敗"
        sid_len = advapi32.GetLengthSid(psid)
        acl_size = 8 + 8 + sid_len   # ACL 頭 + ACE 頭 + SID
        acl = ctypes.create_string_buffer(acl_size)
        if not advapi32.InitializeAcl(acl, acl_size, ACL_REVISION):
            return False, "InitializeAcl 失敗"
        if not advapi32.AddAccessDeniedAceEx(
                acl, ACL_REVISION, 0, plan["deny_mask"], psid):
            return False, "AddAccessDeniedAceEx 失敗"
        handle = kernel32.GetCurrentProcess()
        err = advapi32.SetSecurityInfo(
            handle, SE_KERNEL_OBJECT, DACL_SECURITY_INFORMATION,
            None, None, acl, None)
        if err:
            return False, "SetSecurityInfo 錯誤碼 %s" % err
        return True, ("已套用 DACL：拒絕 PROCESS_TERMINATE|"
                      "PROCESS_VM_WRITE（管理員/內核仍可終止）")
    except Exception as exc:
        return False, "DACL 套用失敗：%s" % exc


def remove_process_dacl(win=None):
    """移除 DACL 保護（設 NULL DACL＝回復預設允許，非原 DACL 精確還原）。"""
    if win is None and not sys.platform.startswith("win"):
        return False, "非 Windows 平台（未套用）"
    try:
        advapi32, kernel32 = _win_libs(win)
        err = advapi32.SetSecurityInfo(
            kernel32.GetCurrentProcess(), SE_KERNEL_OBJECT,
            DACL_SECURITY_INFORMATION, None, None, None, None)
        return (not err), ("已移除 DACL 保護" if not err
                           else "SetSecurityInfo 錯誤碼 %s" % err)
    except Exception as exc:
        return False, "DACL 移除失敗：%s" % exc


def check_debugger(win=None):
    """IsDebuggerPresent 反偵錯偵測。回 True/False；無法偵測回 None。

    僅提示、不阻擋執行（用戶態偵測可被繞過，明說）。Linux 以
    /proc/self/status TracerPid 判斷。"""
    if win is not None or sys.platform.startswith("win"):
        try:
            _adv, kernel32 = _win_libs(win)
            return bool(kernel32.IsDebuggerPresent())
        except Exception:
            return None
    try:
        with open("/proc/self/status", encoding="utf-8") as fh:
            for line in fh:
                if line.startswith("TracerPid:"):
                    return int(line.split()[1]) != 0
    except Exception:
        pass
    return None


DEBUGGER_WARNING = ("【提示】偵測到偵錯器（IsDebuggerPresent）："
                    "原版神盾可能拒絕運行；本復刻版僅提示、不阻擋。")


def random_class_name(rng=None):
    """隨機視窗類名（無特徵字串）。Tk 視窗類名建立後不可改，
    實際套用以 tk appname＋標題隨機化為主（見控制器說明）。"""
    rng = rng or random.SystemRandom()
    return "".join(rng.choice(string.ascii_letters)
                   for _ in range(rng.randint(6, 12)))


def make_random_copy(src, dest_dir=None, rng=None):
    """隨機檔名副本（避程序名黑名單）：複製 src 到同目錄（.py 需
    同目錄才找得到兄弟模組）或 dest_dir，隨機主檔名、保留副檔名。
    回副本路徑。"""
    import shutil
    rng = rng or random.SystemRandom()
    src = os.path.abspath(src)
    dest_dir = dest_dir or os.path.dirname(src)
    ext = os.path.splitext(src)[1]
    for _ in range(20):
        name = "".join(rng.choice(string.ascii_lowercase + string.digits)
                       for _ in range(rng.randint(6, 10))) + ext
        dest = os.path.join(dest_dir, name)
        if not os.path.exists(dest):
            shutil.copy2(src, dest)
            return dest
    raise OSError("隨機檔名副本建立失敗（檔名衝突）")


def watchdog_needs_respawn(active, proc_alive, respawns, max_respawns=20):
    """主程序監看看門狗（互守）決策純函式。"""
    try:
        respawns = int(respawns)
        max_respawns = int(max_respawns)
    except (TypeError, ValueError, OverflowError):
        return False
    return bool(active and not proc_alive
                and 0 <= respawns < max_respawns)


# 標題特徵字串（隨機標題不得包含）
FEATURE_WORDS = ("按鍵精靈", "神盾", "QMacro", "qmacro", "anjian",
                 "按鍵", "精靈", "shield", "Shield", "SHIELD")
_TITLE_WORDS = ("文件", "筆記", "工作", "資料", "清單", "紀錄",
                "備忘", "專案", "報表", "目錄", "視窗", "桌面")


def random_title(rng=None):
    """隨機視窗標題：不含任何特徵字串，每次呼叫（幾乎）不同。"""
    rng = rng or random.SystemRandom()
    word = rng.choice(_TITLE_WORDS)
    suffix = "".join(rng.choice(string.ascii_letters + string.digits)
                     for _ in range(rng.randint(4, 8)))
    title = "%s - %s" % (word, suffix)
    assert not any(w in title for w in FEATURE_WORDS)
    return title


def sanitize_title(title):
    """把既有標題中的特徵字串換成隨機標題；無特徵字串則原樣回傳。"""
    if not isinstance(title, str):
        return random_title() if title else ""
    if any(w in title for w in FEATURE_WORDS):
        return random_title()
    return title


def set_process_title(title):
    """盡力設定程序/主控台標題（隱藏特徵字串），失敗靜默回 False。"""
    try:
        if sys.platform.startswith("win"):
            import ctypes
            return bool(ctypes.windll.kernel32.SetConsoleTitleW(title))
        # Linux：prctl(PR_SET_NAME=15) 僅影響 comm（15 字元截斷）
        import ctypes
        libc = ctypes.CDLL(None, use_errno=True)
        return libc.prctl(15, title.encode("utf-8", "ignore")[:15],
                          0, 0, 0) == 0
    except Exception:
        return False


# ------------------------------------------------------------------ 狀態檔
def default_state_path(base_dir=None):
    base = base_dir or os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, "shield_state.json")


def load_state(path):
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def save_state(path, state):
    """原子寫入狀態檔（tmp+replace），看門狗與主程序共用。"""
    parent = os.path.dirname(os.path.abspath(path))
    if parent:
        os.makedirs(parent, exist_ok=True)
    if not isinstance(state, dict):
        raise ValueError("神盾狀態須為 dict")
    tmp = "%s.tmp%d" % (path, os.getpid())
    try:
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(state, fh, ensure_ascii=False)
        os.replace(tmp, path)
    except Exception:
        # 清單15C：序列化失敗原留下 .tmp 殘檔
        try:
            if os.path.exists(tmp):
                os.remove(tmp)
        except OSError:
            pass
        raise
    return state


def update_state(path, **kw):
    state = load_state(path)
    state.update(kw)
    return save_state(path, state)


# ------------------------------------------------------------------ 看門狗
def pid_alive(pid):
    if not pid or isinstance(pid, bool):
        return False
    try:
        pid = int(pid)
    except (TypeError, ValueError, OverflowError):
        return False
    if pid > 4194304:  # Linux pid_max 上限量級，超大值原 os.kill Overflow
        return False
    # 清單8：pid<=0 原 os.kill(-1,0) 查的是程序群組而回 True，
    # 看門狗會誤判主程序存活不重啟；負值/0 一律不存在。
    if pid <= 0:
        return False
    if pid == os.getpid():
        return True
    if sys.platform.startswith("win"):
        try:
            import ctypes
            handle = ctypes.windll.kernel32.OpenProcess(0x1000, False, pid)
            if not handle:
                return False
            code = ctypes.c_ulong(0)
            ok = ctypes.windll.kernel32.GetExitCodeProcess(
                handle, ctypes.byref(code))
            ctypes.windll.kernel32.CloseHandle(handle)
            return bool(ok) and code.value == 259  # STILL_ACTIVE
        except Exception:
            return False
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return False


def should_restart(state, parent_alive, now=None, max_restarts=3,
                   window=600):
    """看門狗決策（純函式，可 Mock 測試）。

    回 (是否重啟, 原因)。正常關閉（clean_exit）/未啟動/主程序存活
    不重啟；視窗內重啟達上限不重啟（防無限重生迴圈）。"""
    if not state or not state.get("active"):
        return False, "inactive"
    if not state.get("watchdog", True):
        return False, "no_watchdog_tier"
    if state.get("clean_exit"):
        return False, "clean_exit"
    if parent_alive:
        return False, "parent_alive"
    try:
        now = float(time.time() if now is None else now)
        window = float(window)
        max_restarts = int(max_restarts)
    except (TypeError, ValueError, OverflowError):
        return False, "bad_params"
    if window <= 0 or max_restarts <= 0:
        return False, "restart_limit"
    stamps = []
    _raw = state.get("restart_stamps", [])
    if isinstance(_raw, (list, tuple)):
        for t in _raw:
            try:
                t = float(t)
            except (TypeError, ValueError, OverflowError):
                continue  # 損壞狀態檔時間戳不使看門狗崩潰
            # 清單15C：未來時間戳（時鐘回撥/損壞檔）原永久計入
            # 上限使看門狗永不重啟；只計過去 window 內
            if 0 <= now - t < window:
                stamps.append(t)
    if len(stamps) >= max_restarts:
        return False, "restart_limit"
    return True, "parent_dead"


class Watchdog(object):
    """看門狗：監看主程序 pid，異常消失時以 relaunch_cmd 重啟主程序。

    spawn/alive/sleep 皆可注入，方便 Mock 測試不真起程序。"""

    def __init__(self, state_path, parent_pid, relaunch_cmd,
                 spawn=None, alive=None, poll_seconds=1.0,
                 max_restarts=3, window=600):
        self.state_path = state_path
        self.parent_pid = parent_pid
        if isinstance(relaunch_cmd, (str, bytes)) or not relaunch_cmd:
            raise ValueError("看門狗重啟命令不合法")
        self.relaunch_cmd = [str(c) for c in relaunch_cmd]
        self._spawn = spawn or self._default_spawn
        self._alive = alive or pid_alive
        try:
            poll_seconds = float(poll_seconds)
        except (TypeError, ValueError, OverflowError):
            poll_seconds = 1.0
        # 負值/0 原忙碌迴圈狂讀狀態檔；下限 0.1 秒（推定）
        self.poll_seconds = max(0.1, poll_seconds) \
            if poll_seconds == poll_seconds else 1.0
        try:
            self.max_restarts = max(0, int(max_restarts))
        except (TypeError, ValueError, OverflowError):
            self.max_restarts = 3
        try:
            self.window = float(window)
        except (TypeError, ValueError, OverflowError):
            self.window = 600
        self.restarts = 0

    def _default_spawn(self, cmd, env):
        kwargs = {"env": env, "close_fds": True}
        if sys.platform.startswith("win"):
            kwargs["creationflags"] = getattr(
                subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
        else:
            kwargs["start_new_session"] = True
        return subprocess.Popen(cmd, **kwargs)

    def poll_once(self, now=None):
        """檢查一次；需要重啟時執行重啟並回 True。"""
        state = load_state(self.state_path)
        # 主程序可能已被重啟換 pid：狀態檔 pid 與監看 pid 不同且存活
        # 時，改監看新 pid（看門狗交接，避免重複重啟）。
        state_pid = state.get("pid")
        if state_pid and state_pid != self.parent_pid \
                and self._alive(state_pid):
            self.parent_pid = state_pid
        ok, _reason = should_restart(
            state, self._alive(self.parent_pid), now=now,
            max_restarts=self.max_restarts, window=self.window)
        if not ok:
            return False
        now = time.time() if now is None else now
        stamps = []
        _raw = state.get("restart_stamps", [])
        for t in _raw if isinstance(_raw, (list, tuple)) else []:
            try:
                t = float(t)
            except (TypeError, ValueError, OverflowError):
                continue
            if 0 <= now - t < self.window:
                stamps.append(t)
        stamps.append(now)
        update_state(self.state_path, restart_stamps=stamps,
                     clean_exit=False, restored=False)
        env = dict(os.environ)
        env["QM_SHIELD_RESTORE"] = self.state_path
        try:
            proc = self._spawn(self.relaunch_cmd, env)
        except Exception:
            return False  # 重啟失敗不使看門狗迴圈崩潰，下輪再試
        self.restarts += 1
        new_pid = getattr(proc, "pid", None)
        if new_pid:
            self.parent_pid = new_pid
            update_state(self.state_path, pid=new_pid)
        return True

    def run(self, max_polls=None, sleep=None):
        """監看迴圈：狀態停用/正常關閉/達重啟上限即退出。"""
        sleep = sleep or time.sleep
        polls = 0
        while max_polls is None or polls < max_polls:
            polls += 1
            state = load_state(self.state_path)
            if not state.get("active") or state.get("clean_exit") \
                    or not state.get("watchdog", True):
                return self.restarts
            self.poll_once()
            state = load_state(self.state_path)
            ok, reason = should_restart(
                state, self._alive(self.parent_pid),
                max_restarts=self.max_restarts, window=self.window)
            if reason == "restart_limit" and not self._alive(
                    self.parent_pid):
                return self.restarts
            sleep(self.poll_seconds)
        return self.restarts


def build_relaunch_cmd(script_path=None):
    """重啟主程序的命令列（凍結 exe 直接跑自己）。"""
    if getattr(sys, "frozen", False):
        return [sys.executable]
    script = script_path or os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "按鍵精靈9.py")
    return [sys.executable, os.path.abspath(script)]


def native_helper_path():
    """清單26 原生 helper（native/qm_helper.exe，C 語言交叉編譯）。
    存在且 Windows 時看門狗優先用它（免 Python 直譯器常駐）；
    不存在退回 Python 看門狗，行為一致。"""
    cand = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "native", "qm_helper.exe")
    return cand if os.path.isfile(cand) else None


def spawn_watchdog(state_path, relaunch_cmd, spawn=None):
    """由主程序起看門狗子程序（優先原生 helper，否則本模組
    --watchdog 模式）。"""
    helper = native_helper_path() if sys.platform.startswith("win") \
        else None
    if helper:
        cmd = [helper, "watchdog", str(os.getpid()), state_path,
               "--"] + list(relaunch_cmd)
        if spawn is not None:
            return spawn(cmd)
        return subprocess.Popen(
            cmd, close_fds=True,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    cmd = [sys.executable, os.path.abspath(__file__), "--watchdog",
           "--state", state_path, "--parent-pid", str(os.getpid()),
           "--"] + list(relaunch_cmd)
    if spawn is not None:
        return spawn(cmd)
    kwargs = {"close_fds": True}
    if sys.platform.startswith("win"):
        kwargs["creationflags"] = getattr(
            subprocess, "CREATE_NO_WINDOW", 0)
    else:
        kwargs["start_new_session"] = True
    return subprocess.Popen(cmd, **kwargs)


# ---------------------------------------------------------- 引擎異常重啟
class EngineGuard(object):
    """引擎執行緒異常自動重啟：次數上限＋指數退避，成功運行後歸零。

    scheduler(delay, fn) 可注入（主視窗用 root.after，測試用假排程）。"""

    def __init__(self, max_attempts=3, base_delay=1.0, scheduler=None):
        try:
            self.max_attempts = max(0, int(max_attempts))
        except (TypeError, ValueError):
            self.max_attempts = 3
        try:
            self.base_delay = max(0.0, float(base_delay))
        except (TypeError, ValueError, OverflowError):
            self.base_delay = 1.0
        if self.base_delay != self.base_delay \
                or self.base_delay == float("inf"):
            self.base_delay = 1.0  # inf 原排程永不觸發
        self.last_error = ""
        self._scheduler = scheduler or self._timer
        self._attempts = {}
        self._pending = set()

    @staticmethod
    def _timer(delay, fn):
        timer = threading.Timer(delay, fn)
        timer.daemon = True
        timer.start()
        return timer

    def attempts(self, key):
        return self._attempts.get(key, 0)

    def report_success(self, key):
        self._attempts.pop(key, None)
        self._pending.discard(key)

    def report_failure(self, key, restart):
        """引擎異常結束時呼叫；排程重啟回 True，達上限回 False。"""
        if key in self._pending:
            return False
        count = self._attempts.get(key, 0) + 1
        if count > self.max_attempts:
            return False
        self._attempts[key] = count
        self._pending.add(key)
        delay = self.base_delay * (2 ** (count - 1))

        def _run():
            self._pending.discard(key)
            try:
                restart()
            except Exception as exc:  # 重啟失敗記錄，不冒泡炸 GUI 排程
                self.last_error = str(exc)

        try:
            self._scheduler(delay, _run)
        except Exception as exc:
            # 清單15C：排程器失敗原 _pending 卡住、次數被吃、
            # 之後永遠不再重啟且例外冒泡
            self._pending.discard(key)
            self._attempts[key] = count - 1
            if self._attempts[key] <= 0:
                self._attempts.pop(key, None)
            self.last_error = str(exc)
            return False
        return True


# -------------------------------------------------------------- 控制器
class ShieldController(object):
    """綁定一個視窗（主視窗/編輯器）的神盾控制器。

    window 需有 title()/after()/after_cancel()（tk 視窗）；
    get_running() 回運行中腳本路徑清單（寫入狀態檔供恢復）；
    restart_script(path) 引擎異常重啟時呼叫。"""

    def __init__(self, window, state_path=None, get_running=None,
                 restart_script=None, relaunch_cmd=None,
                 spawn_watchdog_fn=None, rotate_seconds=300,
                 guard=None, dacl_apply=None, dacl_remove=None,
                 debugger_check=None, copy_fn=None):
        self.window = window
        self.state_path = state_path or default_state_path()
        self.get_running = get_running or (lambda: [])
        self.restart_script = restart_script
        self.relaunch_cmd = relaunch_cmd or build_relaunch_cmd()
        self._spawn_watchdog = spawn_watchdog_fn or spawn_watchdog
        self.rotate_seconds = rotate_seconds
        self.guard = guard or EngineGuard(
            scheduler=self._after_seconds)
        self.active_type = None
        self._orig_title = None
        self._rotate_job = None
        self._sync_job = None
        self._watchdog_proc = None
        self._watchdog_respawns = 0
        self._dacl_applied = False
        self._random_copy = None
        self._dacl_apply = dacl_apply or apply_process_dacl
        self._dacl_remove = dacl_remove or remove_process_dacl
        self._debugger_check = debugger_check or check_debugger
        self._copy_fn = copy_fn or make_random_copy
        self.last_detail = ""   # 最近啟動細節（DACL/看門狗/副本）

    # -- tk after 包裝（秒→毫秒）；視窗已毀時靜默
    def _after_seconds(self, delay, fn):
        try:
            return self.window.after(int(delay * 1000), fn)
        except Exception:
            return None

    @property
    def active(self):
        return self.active_type is not None

    def last_type(self):
        return load_state(self.state_path).get("last_type")

    def last_text(self):
        last = self.last_type()
        return LAST_TEXT % last if last else ""

    def status_text(self):
        """狀態列文字（見 shield_status_text 證據說明）。"""
        return shield_status_text(self.active_type, self.last_type())

    def activate(self, label, spawn_watchdog=True):
        """啟動指定型號（六型共用用戶態組合，見 UNIFIED_FEATURES）。

        回 (ok, 訊息)；成功照 STRING 61935、已啟動照 32762、
        型號不合法照 61980（見 activation_flow）。"""
        flow = activation_flow(label, self.active_type)
        if flow["action"] != "activate":
            return flow["ok"], flow["message"]
        feats = tier_features(label)
        first = not self.active
        prev_feats = tier_features(self.active_type) if self.active else ()
        details = []
        try:
            if first:
                self._orig_title = self.window.title()
            self._apply_random_title()
            # 程序 DACL（六型共用；失敗不假裝，記入細節）
            if "dacl" in feats and not self._dacl_applied:
                ok, detail = self._dacl_apply()
                self._dacl_applied = ok
                details.append(detail)
            elif "dacl" not in feats and self._dacl_applied:
                self._dacl_remove()
                self._dacl_applied = False
                details.append("已移除 DACL")
            # 隨機檔名副本供看門狗重啟執行（六型共用；避程序名黑名單）
            relaunch = self.relaunch_cmd
            if "random_copy" in feats:
                if self._random_copy is None:
                    src = relaunch[-1]
                    self._random_copy = self._copy_fn(src)
                relaunch = relaunch[:-1] + [self._random_copy]
                details.append("隨機檔名副本：%s"
                               % os.path.basename(self._random_copy))
            self.active_type = label
            update_state(self.state_path, active=True, clean_exit=False,
                         pid=os.getpid(), shield_type=label,
                         last_type=label, tier=tier_of(label),
                         watchdog="watchdog" in feats,
                         running_scripts=list(self.get_running()),
                         restored=False)
            if "watchdog" in feats:
                if spawn_watchdog and not self._watchdog_alive():
                    self._watchdog_proc = self._spawn_watchdog(
                        self.state_path, relaunch)
                    details.append("看門狗互守已啟動（主程序被外部"
                                   "終止時自動重啟並恢復腳本）")
            elif "watchdog" in prev_feats:
                details.append("看門狗將自行退出")
                self._watchdog_proc = None
            if first:
                self._schedule_rotate()
                self._schedule_sync()
        except Exception as exc:
            self.active_type = None
            code = getattr(exc, "errno", None) or 2
            return False, (ERROR_TEXT % code) + "\n（%s）" % exc
        if self._debugger_check():
            details.append(DEBUGGER_WARNING)
        self.last_detail = "；".join(details)
        msg = SUCCESS_TEXT + "\n\n" + HONEST_NOTE
        if details:
            msg += "\n\n【本機套用】" + "；".join(details)
        return True, msg

    def _watchdog_alive(self):
        proc = self._watchdog_proc
        if proc is None:
            return False
        poll = getattr(proc, "poll", None)
        return poll is None or poll() is None

    def _guard_watchdog(self):
        """互守：看門狗被殺時主程序重起它（次數上限防迴圈）。"""
        if not self.active or "watchdog" not in tier_features(
                self.active_type):
            return False
        if not watchdog_needs_respawn(True, self._watchdog_alive(),
                                      self._watchdog_respawns):
            return False
        relaunch = self.relaunch_cmd
        if self._random_copy:
            relaunch = relaunch[:-1] + [self._random_copy]
        try:
            self._watchdog_proc = self._spawn_watchdog(
                self.state_path, relaunch)
            self._watchdog_respawns += 1
            return True
        except Exception:
            return False

    def deactivate(self, restore_title=True):
        """停止神盾（復刻版提供；原版選單無此項）。"""
        if not self.active:
            return False  # 未啟動按停止不覆寫狀態檔/標題
        self.active_type = None
        for job in (self._rotate_job, self._sync_job):
            if job is not None:
                try:
                    self.window.after_cancel(job)
                except Exception:
                    pass
        self._rotate_job = self._sync_job = None
        if self._dacl_applied:
            self._dacl_remove()
            self._dacl_applied = False
        self._watchdog_proc = None
        # 清單46 防誤刪：隨機副本若等於原主程式/重啟命令目標/
        # 目前執行檔，絕不刪除（診斷 mock copy_fn 曾回傳原路徑，
        # deactivate 誤刪按鍵精靈9.py）。
        _protected = {os.path.abspath(sys.argv[0])}
        for _part in (self.relaunch_cmd or []):
            _protected.add(os.path.abspath(str(_part)))
        _protected.add(os.path.join(
            os.path.dirname(os.path.abspath(__file__)), "按鍵精靈9.py"))
        if self._random_copy and os.path.abspath(
                self._random_copy) not in _protected:
            try:
                os.remove(self._random_copy)
            except OSError:
                pass
            self._random_copy = None
        try:
            update_state(self.state_path, active=False, clean_exit=True,
                         watchdog=False, running_scripts=[])
        except Exception:
            pass
        if restore_title and self._orig_title:
            try:
                self.window.title(self._orig_title)
            except Exception:
                pass
            self._orig_title = None
        return True  # 原成功停止回 None，與未啟動 False 無法區分

    def mark_clean_exit(self):
        """主程序正常關閉前呼叫：看門狗見 clean_exit 不重啟。"""
        if self.active:
            try:
                update_state(self.state_path, active=False,
                             clean_exit=True, watchdog=False,
                             running_scripts=[])
            except Exception:
                pass  # 關閉路徑不可因狀態檔寫入失敗崩潰

    def _apply_random_title(self):
        title = random_title()
        try:
            self.window.title(title)
        except Exception:
            pass
        # 類名隨機化：Tk 視窗類名建立後不可改，改 tk appname 為
        # 隨機名（X11 WM_CLASS/Windows app 名盡力而為，明說限制）
        try:
            self.window.tk.call("tk", "appname", random_class_name())
        except Exception:
            pass
        set_process_title(title)
        return title

    def _schedule_rotate(self):
        if not self.active or not self.rotate_seconds:
            return

        def _tick():
            if not self.active:
                return
            self._apply_random_title()
            self._schedule_rotate()
        self._rotate_job = self._after_seconds(self.rotate_seconds, _tick)

    def _schedule_sync(self):
        """定期把運行中腳本清單寫入狀態檔（被外部終止時供恢復）。"""
        if not self.active:
            return

        def _tick():
            if not self.active:
                return
            try:
                update_state(self.state_path, pid=os.getpid(),
                             running_scripts=list(self.get_running()))
            except Exception:
                pass
            self._guard_watchdog()   # 互守：看門狗被殺自動重起
            self._schedule_sync()
        self._sync_job = self._after_seconds(2.0, _tick)

    def sync_running(self):
        if self.active:
            try:
                _running = self.get_running()
                update_state(
                    self.state_path,
                    running_scripts=list(_running)
                    if isinstance(_running, (list, tuple)) else [])
            except Exception:
                pass

    def engine_failed(self, path):
        """引擎異常結束：神盾啟動中才自動重啟（上限+退避）。"""
        if not self.active or self.restart_script is None:
            return False
        return self.guard.report_failure(
            path, lambda: self.restart_script(path))

    def engine_succeeded(self, path):
        self.guard.report_success(path)

    def check_restore(self):
        """看門狗重啟後（QM_SHIELD_RESTORE）回待恢復腳本清單，否則 []。

        同時自動重新啟動上次神盾型號（不彈成功訊息，僅狀態提示
        由呼叫端顯示）。"""
        restore = os.environ.get("QM_SHIELD_RESTORE") or ""
        if not restore or os.path.abspath(restore) != os.path.abspath(
                self.state_path):
            return []
        state = load_state(self.state_path)
        if not state.get("active") or state.get("restored"):
            return []
        _raw_scripts = state.get("running_scripts", [])
        scripts = list(dict.fromkeys(
            p for p in _raw_scripts
            if isinstance(p, str) and p and os.path.isfile(p))) \
            if isinstance(_raw_scripts, (list, tuple)) else []
        label = state.get("shield_type") or state.get("last_type")
        if label in SHIELD_LABELS:
            # 舊看門狗仍在監看（狀態檔 pid 已更新交接），不重複起；
            # 重新啟動失敗不標 restored，保留下次恢復機會
            ok, _msg = self.activate(label, spawn_watchdog=False)
            if not ok:
                return scripts
        update_state(self.state_path, restored=True)
        return scripts


# ------------------------------------------------------------------ UI
def build_shield_menu(parent, controller, on_activate, on_register=None,
                      font=None, external_info=None):
    """神盾下拉選單（離線降級）：六型照 MENU 264 原文＋上次型號
    （62351）＋註冊綁定（DIALOG 203）＋停止神盾（復刻版）。

    清單33 證據：原版神盾按鈕不是開此選單，而是開 DIALOG 471
    網頁選型（order.shield 回呼下載模組）；MENU 264 未保護區無
    載入/handler。本選單為免費開源版離線降級，選單頂部明標，
    不冒充原版流程。"""
    import tkinter as tk
    try:
        _ok = parent is not None and parent.winfo_exists()
    except Exception:
        _ok = False
    menu = tk.Menu(parent if _ok else None, tearoff=0, font=font) \
        if font else tk.Menu(parent if _ok else None, tearoff=0)
    try:
        last = controller.last_text() if controller is not None else ""
    except Exception:
        last = ""
    if on_activate is None:
        on_activate = lambda _label: None
    menu.add_command(label="原版：網頁選型下載模組（本版不連網）",
                     state="disabled")
    menu.add_command(label="本版：離線用戶態降級，六型共用同一套保護"
                           "（差異無證據，不自創分級）",
                     state="disabled")
    menu.add_command(label="完整神盾需自備原版 ShieldModule.dat"
                           "（程式目錄/shield/qmacro\\shield），"
                           "本專案不隨包提供；放了僅偵測驗證、"
                           "不載入原版驅動",
                     state="disabled")
    _active = controller.active_type if controller is not None else None
    try:
        _last_type = controller.last_type() \
            if controller is not None else None
    except Exception:
        _last_type = None
    try:
        _ext = external_info if external_info is not None \
            else find_external_shield_module()
    except Exception:
        _ext = None
    _state = shield_menu_state(_active, _last_type, _ext)
    menu.add_command(label=_state["status_text"], state="disabled")
    menu.add_command(label=_state["external_label"], state="disabled")
    if last:
        menu.add_command(label=last, state="disabled")
    menu.add_separator()
    for _item in _state["items"]:
        mark = "√ " if _item["checked"] else ""
        menu.add_command(label=mark + _item["label"],
                         command=lambda l=_item["label"]: on_activate(l))
    menu.add_separator()
    if on_register is not None:
        menu.add_command(label="註冊綁定…", command=on_register)
    if controller is not None and controller.active:
        menu.add_command(label="停止神盾（復刻版）",
                         command=lambda: on_activate(None))
    return menu


def show_register_dialog(parent):
    """DIALOG 203「按鍵精靈 - 神盾」400x218：註冊綁定/解除綁定。

    原版為會員線上綁定；本復刻版不連網，按鈕明說降級、
    不假裝綁定成功。"""
    import tkinter as tk
    from tkinter import messagebox
    try:
        _ok = parent is not None and parent.winfo_exists()
    except Exception:
        _ok = False
    win = tk.Toplevel(parent if _ok else None)
    win.title("按鍵精靈 - 神盾")
    win.geometry("460x262")  # DIALOG 203 400x218 DLU 換算
    win.resizable(False, False)
    if _ok:
        win.transient(parent)
    win.bind("<Escape>", lambda _e: win.destroy())
    # DIALOG 203：請輸入註冊碼 20,160；註冊綁定 296,154 39x19、
    # 解除綁定 340,154 39x19（DLU 換算約 58x28px，舊版 width=10
    # 字元寬使兩鈕溢出 400 寬窗外，Linux 實測右緣 406/450）
    tk.Label(win, text="請輸入註冊碼").place(x=20, y=132)
    entry = tk.Entry(win, width=34)
    entry.place(x=20, y=154, width=310, height=26)
    note = tk.Label(
        win, justify="left", wraplength=420, fg="#555555",
        text="神盾為原版會員線上授權＋下載模組保護；本復刻版不連網、"
             "無會員系統，註冊綁定/解除綁定為降級明說，不會假裝"
             "綁定成功。用戶態神盾（標題隨機化/看門狗/引擎重啟）"
             "不需註冊碼即可由工具列「神盾」選單啟動。")
    note.place(x=20, y=12)

    def _downgrade(action):
        messagebox.showinfo(
            "按鍵精靈 - 神盾",
            "%s為原版線上會員服務，本復刻版未連接，未執行%s。"
            % (action, action), parent=win)
    tk.Button(win, text="註冊綁定",
              command=lambda: _downgrade("註冊綁定")).place(
                  x=340, y=154, width=56, height=26)
    tk.Button(win, text="解除綁定",
              command=lambda: _downgrade("解除綁定")).place(
                  x=400, y=154, width=56, height=26)
    link = tk.Label(win, fg="#3366cc", cursor="hand2", wraplength=402,
                    justify="left", font=("", 9),
                    text="點擊這裡獲得註冊碼    忘記解綁註冊碼請點擊這裡"
                         "聯繫我們手動幫您解綁")
    link.place(x=29, y=186, width=402)
    # 連結文字可點（舊版只有 hand2 游標、無綁定像死連結）：
    # 不連網，明說降級
    link.bind("<Button-1>", lambda _e: _downgrade("獲得註冊碼"))
    tk.Label(win, fg="#888888", wraplength=402, justify="left",
             text="本軟體受智慧財產權法保護，軟著登字24507號，"
                  "所有智慧財產權歸兄弟軟體所有，侵權必究",
             font=("", 8)).place(x=29, y=228, width=402)
    entry.focus_set()
    return win


def _watchdog_main(argv):
    state_path = None
    parent_pid = None
    relaunch = []
    i = 0
    while i < len(argv):
        arg = argv[i]
        if arg == "--state" and i + 1 < len(argv):
            state_path = argv[i + 1]
            i += 2
        elif arg == "--parent-pid" and i + 1 < len(argv):
            try:
                parent_pid = int(argv[i + 1])
            except (ValueError, OverflowError):
                return 2
            if parent_pid <= 0:
                return 2
            i += 2
        elif arg == "--":
            relaunch = argv[i + 1:]
            break
        else:
            i += 1
    if not state_path or not parent_pid or not relaunch:
        return 2
    Watchdog(state_path, parent_pid, relaunch).run()
    return 0


if __name__ == "__main__":
    if "--watchdog" in sys.argv:
        raise SystemExit(_watchdog_main(sys.argv[1:]))
    print("qm_shield：神盾用戶態降級模組（六型選單/看門狗/標題隨機化）")
