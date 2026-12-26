# -*- coding: utf-8 -*-
"""Step14 工人D 稽核測試：qmacro.ini/annotation.xml/command.ini/
syntax.xml/whatsnew.txt 對 qm_script.py、qm_icons.py。
證據檔存在時以原版檔實測，不存在時以內嵌原文片段測（不假裝驗過原檔）。
執行：python3 test_audit14D.py
"""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import qm_icons
import qm_script as qs

PASS = FAIL = 0


def check(name, cond, detail=""):
    global PASS, FAIL
    if cond:
        PASS += 1
        print("PASS", name)
    else:
        FAIL += 1
        print("FAIL", name, detail)


EVIDENCE = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "..", "evidence", "original", "QuickMacroPortable")


def evidence_bytes(rel):
    path = os.path.join(EVIDENCE, rel)
    if os.path.isfile(path):
        with open(path, "rb") as fh:
            return fh.read()
    return None


# ---- qmacro.ini：13 區段 39 鍵全核對
check("D01 預設13區段39鍵",
      len(qs.QMACRO_DEFAULTS) == 13
      and sum(len(v) for _, v in qs.QMACRO_DEFAULTS) == 39)
raw = evidence_bytes("qmacro.ini")
if raw is not None:
    parsed = qs.parse_qmacro_ini(raw)
    check("D02 原版qmacro.ini與預設表逐鍵一致",
          parsed == qs.qmacro_defaults(), str(parsed))
else:
    print("SKIP D02 證據檔不存在")
check("D03 SysHokey原版拼字保留",
      "SysHokey" in qs.QMACRO_SECTIONS
      and "SysHotkey" not in qs.QMACRO_SECTIONS)
check("D04 往返dump/parse不變",
      qs.parse_qmacro_ini(qs.dump_qmacro_ini(qs.qmacro_defaults()))
      == qs.qmacro_defaults())
check("D05 未知區段/鍵保留且%不插值",
      qs.parse_qmacro_ini("[Custom]\nPath=C:\\100%\\a.exe\n[General]\n"
                          "EndHotkey=120\n")["Custom"]["Path"]
      == "C:\\100%\\a.exe")
check("D06 include_defaults補齊不覆寫",
      qs.parse_qmacro_ini(qs.dump_qmacro_ini(
          {"General": {"EndHotkey": "120"}}, include_defaults=True))
      ["General"] == {"EndHotkey": "120", "EndHotkeyMod": "0"})
check("D07 大小寫不敏感取鍵/型別",
      qs.qmacro_get_int({"general": {"endhotkey": "123"}},
                        "General", "EndHotkey") == 123
      and qs.qmacro_get_bool({}, "Upgrade", "AutoCheck", True) is True
      and qs.qmacro_get_bool({"Upgrade": {"AutoCheck": "0"}},
                             "Upgrade", "AutoCheck", True) is False)
check("D08 外部工具四項與變數展開",
      qs.qmacro_external_tools({}, exe_dir=r"C:\QM",
                               windows_dir=r"C:\Windows",
                               system_dir=r"C:\Windows\System32")
      == [("記事本", r"C:\Windows\notepad.exe"),
          ("計算器", r"C:\Windows\System32\calc.exe"),
          ("畫圖", r"C:\Windows\System32\mspaint.exe"),
          ("腳本對比", r"C:\QM\tools\Merge\bin\TortoiseMerge.exe")])
check("D09 未給目錄保留變數原文",
      qs.expand_qmacro_path(r"$EXEPath\tools\x.exe")
      == r"$EXEPath\tools\x.exe")
rect = qs.qmacro_window_rect(qs.qmacro_defaults(),
                             "CEditMacroMainFrameLastPos")
check("D10 編輯器視窗矩形(最大化-8邊框)",
      rect == {"maximize": True, "left": -8, "top": -8, "right": 1928,
               "bottom": 1048, "width": 1936, "height": 1056}, str(rect))
check("D11 不合理矩形回None",
      qs.qmacro_window_rect({"X": {"Maximize": "0", "Left": "10",
                                   "Top": "0", "Right": "10",
                                   "Bottom": "9"}}, "X") is None
      and qs.qmacro_window_rect({}, "CQMacroMainFrameLastPos") is None)
hk = qs.qmacro_hotkeys({})
check("D12 三熱鍵預設F12/ScrollLock/Shift+ScrollLock",
      hk == {"end": (123, 0, "F12"), "step_in": (145, 0, "ScrollLock"),
             "step_over": (145, 4, "Shift+ScrollLock")}, str(hk))
st = qs.qmacro_state({"MacroAttach": {"MacroAttachViewMode": "99"},
                      "MacroMgr": {"ActiveTab": "-2"}})
check("D13 狀態鍵預設與夾限",
      st["help_show"] and st["new_show"] and st["auto_check_upgrade"]
      and st["script_line_recompose_tips"]
      and st["attach_view_mode"] == 3 and st["active_tab"] == 0
      and st["backup_last_revision"] == 5
      and st["position0"] == (358, 230, 15921906), str(st))
with tempfile.TemporaryDirectory() as tmp:
    path = os.path.join(tmp, "qmacro.ini")
    qs.save_qmacro_ini(path, qs.qmacro_defaults())
    check("D14 存讀檔往返(CP950)",
          qs.load_qmacro_ini(path) == qs.qmacro_defaults())
check("D15 缺檔回空dict", qs.load_qmacro_ini("/nonexistent/q.ini") == {})

# ---- annotation.xml 九色
raw = evidence_bytes("annotation.xml")
if raw is not None:
    check("D16 原版annotation.xml九色逐項一致",
          qs.parse_annotation_xml(raw) == list(qs.ANNOTATION_COLORS),
          str(qs.parse_annotation_xml(raw)))
else:
    print("SKIP D16 證據檔不存在")
check("D17 屬性順序/單引號/#色/entity寬容解析",
      qs.parse_annotation_xml(
          "<item tag='自定義&amp;1' color='#AABBCC'></item>"
          '<item color="ff00ff" tag="變量（推薦顏色）"/>')
      == [("自定義&1", "#aabbcc"), ("變量（推薦顏色）", "#ff00ff")])
check("D18 無效色略過/全無效退回九色",
      qs.parse_annotation_xml('<item color="zzz" tag="x"/>')
      == list(qs.ANNOTATION_COLORS))
check("D19 dump往返",
      qs.parse_annotation_xml(qs.dump_annotation_xml(qs.ANNOTATION_COLORS))
      == list(qs.ANNOTATION_COLORS))
code = 'Var = Variable + "Var" // Var\n變量甲 = 變量\n'
spans = qs.annotation_spans(code, {"Var": "#ff00ff", "變量": "#0066ff"})
check("D20 批註完整詞/字串註釋內不標/中文子字串",
      [code[s:e] for s, e, _ in spans] == ["Var", "變量", "變量"],
      str(spans))

# ---- syntax.xml
check("D21 syntax顏色原文",
      qs.SYNTAX_COLORS == {"keyword": "#0000ff", "string": "#a9a9a9",
                           "comment": "#006400"})
check("D22 分隔符/聯想字元/超連結前綴",
      "<>" in qs.SYNTAX_WORD_DELIMITERS
      and "&" in qs.SYNTAX_WORD_DELIMITERS
      and qs.SYNTAX_SPECIAL_DELIMITERS == ";.{}\n"
      and qs.SYNTAX_INTELLISENSE_CHARS == "."
      and len(qs.SYNTAX_HYPERLINK_PREFIXES) == 6)
code = 'If x Then /* 多行\n註釋 If */ MsgBox "a""b" // If\n'
spans = qs.highlight_spans(code, ["If", "MsgBox"])
kinds = [(code[s:e], k) for s, e, k in spans]
check("D23 多行註釋/字串跳脫引號/行註釋/關鍵字大小寫",
      ("/* 多行\n註釋 If */", "comment") in kinds
      and ('"a""b"', "string") in kinds
      and ("If", "keyword") in kinds
      and kinds.count(("If", "keyword")) == 1, str(kinds))
code2 = 'x = "http://a.tw" // http://b.tw\nhttp://c.tw'
check("D24 超連結標記(字串內不標)",
      [(code2[s:e], k) for s, e, k in qs.highlight_spans(code2)]
      == [('"http://a.tw"', "string"), ("// http://b.tw", "comment"),
          ("http://c.tw", "hyperlink")])
code = ("Sub A\n For i=1 To 3\n  If i Then\n  End If\n Next\n"
        " While x\n Wend\nEnd Sub\nDo\n Exit Do\nLoop\n")
blocks = qs.outline_blocks(code)
check("D25 折疊區塊巢狀/Exit忽略/While-For-Do",
      (1, 8) in [(s, e) for s, e, _ in blocks]
      and (2, 5) in [(s, e) for s, e, _ in blocks]
      and (6, 7) in [(s, e) for s, e, _ in blocks]
      and (9, 11) in [(s, e) for s, e, _ in blocks]
      and len(blocks) == 4, str(blocks))
check("D26 字串內關鍵字不開折疊區塊",
      qs.outline_blocks('x = "Sub A"\nMsgBox 1\n') == [])
check("D27 command.ini獨有四關鍵字",
      qs.COMMAND_ONLY_KEYWORDS
      == ("Preserve", "UBound", "Randomize", "Replace"))

# ---- command.ini
raw = evidence_bytes(os.path.join("doc", "command.ini"))
if raw is not None:
    cmds = qs.parse_command_ini(raw)
    check("D28 原版command.ini 122節/104有格式(UserVar兩段)",
          len(cmds) == 122
          and sum(1 for v in cmds.values() if v["format"]) == 104
          and cmds["UserVar"]["format"].count("UserVar") == 2,
          "%d/%d" % (len(cmds),
                     sum(1 for v in cmds.values() if v["format"])))
    check("D29 無格式節與多行格式",
          cmds["UBound"]["format"] == ""
          and "返回指定數組維數" in cmds["UBound"]["explain"]
          and cmds["IfColor"]["format"].startswith("IfColor")
          and "End If" in cmds["IfColor"]["format"]
          and "全形" not in cmds["UserVar"]["body"]
          and "：" in cmds["UserVar"]["body"])
else:
    print("SKIP D28/D29 證據檔不存在")
uv = qs.parse_uservars(
    'UserVar Var1=DropList{"低於10%時補血"：0.1|'
    '"低於20%時補血"：0.2}=1 "自動補血設置"')
check("D30 UserVar全形冒號DropList(command.ini舉例)",
      uv[0]["options"] == [("低於10%時補血", 0.1), ("低於20%時補血", 0.2)]
      and uv[0]["default"] == 0.2 and uv[0]["desc"] == "自動補血設置",
      str(uv))
uv = qs.parse_uservars('UserVar x=DropList{"a:b":1|"c：d":2}=0 "說明}"')
check("D31 DropList標籤含冒號/說明含大括號",
      uv[0]["options"] == [("a:b", 1), ("c：d", 2)]
      and uv[0]["desc"] == "說明}", str(uv))

# ---- whatsnew.txt
raw = evidence_bytes(os.path.join("doc", "whatsnew.txt"))
if raw is not None:
    versions = qs.parse_whatsnew(raw)
    total = sum(len(items) for v in versions
                for items in v["sections"].values())
    check("D32 原版whatsnew 10版306條/首尾版本",
          len(versions) == 10 and total == 306
          and (versions[0]["version"], versions[0]["date"])
          == qs.WHATSNEW_LATEST
          and versions[-1]["version"] == "8.00.6874",
          "%d版%d條" % (len(versions), total))
    check("D33 whatsnew關鍵條目可查",
          any("多行註釋" in i for v in versions if v["version"] == "9.10.10330"
              for items in v["sections"].values() for i in items)
          and any("步過調試" in i for v in versions
                  if v["version"] == "8.20.7866"
                  for items in v["sections"].values() for i in items))
else:
    print("SKIP D32/D33 證據檔不存在")

# ---- qm_icons
check("D34 icon副檔名大小寫/穿越防護",
      qm_icons.icon_path("app.PNG") == qm_icons.icon_path("app")
      and qm_icons.icon_path("APP") == qm_icons.icon_path("app.png")
      and qm_icons.icon_path("../app") == qm_icons.icon_path("app")
      and qm_icons.icon_path(".png") is None
      and qm_icons.icon_path("") is None)
icons = qm_icons.available_icons()
check("D35 available_icons含原版圖且排序",
      "app" in icons and "tb_new" in icons and icons == sorted(icons)
      and len(icons) >= 100, str(len(icons)))
check("D36 get_icon壞scale不消失圖(無Tk時回None亦可)",
      qm_icons.get_icon("不存在的圖xyz", scale="bad") is None)

print("\nPASS %d / FAIL %d" % (PASS, FAIL))
sys.exit(1 if FAIL else 0)
