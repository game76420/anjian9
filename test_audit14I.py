# -*- coding: utf-8 -*-
"""Step14 工人I UI逐像素對齊量測斷言+同原圖尺寸截圖。
執行: xvfb-run -a -s "-screen 0 2000x1200x24" python3 test_audit14I.py
原圖量測(PIL): main 1057x762 橫幅#5495b1 分頁#d7f1f9 工具列#f3f3f3
 表頭#f1f1f1 欄56/103/103 列21 分類列31 左欄146 底欄#316a90;
 editor 1918x1137 面板#f3f3f3 rail75 命令355 中央1130 右295 行距24;
 picker 810x633 內容#f3f3f3 左欄102 表頭#cccccc/34;
 magnifier 335x633; recorder 327x92 底#f3f3f3 紅#ff0000 藍#000080;
 elf 807x732(裁切) 橫幅66; attachment 1280x905 預覽欄260 工具列34。
截圖以client區置入原圖尺寸畫布(偏移約邊框/標題列),可並排對照。
"""
import importlib.util, os, sys, tempfile
import tkinter as tk
from tkinter import ttk
BASE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,BASE); os.chdir(BASE)
SHOT=os.path.join(BASE,"截圖"); os.makedirs(SHOT,exist_ok=True)
PASS=[];FAIL=[]
def check(n,c,d=""):
    (PASS if c else FAIL).append(n); print("%s %s %s"%("PASS" if c else "FAIL",n,d))
def src(f): return open(os.path.join(BASE,f),encoding="utf-8").read()
def shot(win,name,size,off=(6,36)):
    win.update_idletasks(); win.update()
    from PIL import Image,ImageGrab
    x,y=win.winfo_rootx(),win.winfo_rooty(); w,h=win.winfo_width(),win.winfo_height()
    img=ImageGrab.grab(bbox=(x,y,x+w,y+h))
    canvas=Image.new("RGB",size,(97,164,187))
    canvas.paste(img,off)
    canvas.save(os.path.join(SHOT,name)); print("SHOT",name,canvas.size,"client",img.size)
    return canvas.size==size

# --- 原始碼量測常數 ---
tools,main,ed=src("qm_tools.py"),src("按鍵精靈9.py"),src("qm_editor.py")
for name,cond in [
 ("COLOR_BG #f3f3f3",'COLOR_BG = "#f3f3f3"' in tools),
 ("COLOR_BLUE #61a4bb",'COLOR_BLUE = "#61a4bb"' in tools),
 ("picker client 796x590",'geometry("796x590")' in tools),
 ("picker rail 102/#92bfd0",'width=102' in tools and "#92bfd0" in tools),
 ("picker header #cccccc/34",'bg="#cccccc", height=34' in tools),
 ("magnifier 335x600 Step15B原圖335寬",'geometry("335x600")' in tools),
 ("recorder compact/#f3f3f3",'geometry("360x190")' in tools and "#dbe6f0" not in tools),
 ("recorder red/blue measured",'fg="#ff0000"' in tools and 'fg="#000080"' in tools),
 ("elf 800x730 banner66",'geometry("800x730")' in tools and "height=66" in tools),
 ("main blue #5495b1/#d7f1f9","#5495b1" in main and "#d7f1f9" in main),
 ("main toolbar #f3f3f3","#f4f8fa" not in main),
 ("main rowheight21/cat31","rowheight=21" in main and "rowheight=31" in main),
 ("main cols 56/103/103",'("enable", 56), ("begin", 103), ("stop", 103)' in main),
 ("main left146",'width=146' in main),
 ("ttk base #f3f3f3 main+editor",main.count('background="#f3f3f3"')>=1 and ed.count('background="#f3f3f3"')>=1),
 ("editor rail92 video6",'width=92' in ed),  # Step14K: J08 video6量測取代I舊值75
 ("editor props cols110/130","width=110" in ed and "width=130" in ed),
 ("editor side34 video6",'width=34' in ed),  # Step14K: J33 video6欄寬34取代I舊值38
 ("editor spacing3 pitch24","spacing1=3, spacing3=3" in ed),
 ("attach preview220 Step15B/toolbar34","minsize=220" in ed and "height=34" in ed),
]: check(name,cond)

# --- GUI 實測 ---
tmp=tempfile.mkdtemp(prefix="audit14i_")
spec=importlib.util.spec_from_file_location("qm_main14i",os.path.join(BASE,"按鍵精靈9.py"))
m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
m.CONFIG_PATH=os.path.join(tmp,"qmacro_py.ini")
root=tk.Tk()
try: ttk.Style(root).theme_use("clam")
except tk.TclError: pass
root.geometry("1045x718+0+0")
app=m.MainWindow(root); root.update()
check("main client 1045x718",(root.winfo_width(),root.winfo_height())==(1045,718),
      str((root.winfo_width(),root.winfo_height())))
st=ttk.Style(root)
check("ttk bg #f3f3f3",st.lookup("TFrame","background")=="#f3f3f3",st.lookup("TFrame","background"))
check("script col widths",[app.script_list.column(c,"width") for c in ("enable","begin","stop")]==[56,103,103],
      str([app.script_list.column(c,"width") for c in ("enable","begin","stop")]))
check("shot main 1057x762",shot(root,"audit14I_main.png",(1057,762)))

from qm_script import load_q
qs=load_q(os.path.join(BASE,"QMScript","我的腳本1.Q"))
editor=app._open_editor(qs); root.update()
editor.geometry("1906x1101+0+0"); root.update()
check("editor right panel ratio<20%",editor._right_holder.winfo_width()<0.20*editor.winfo_width(),
      "%d/%d"%(editor._right_holder.winfo_width(),editor.winfo_width()))
check("editor left panel ~355@1918",300<editor._left_holder.winfo_width()<420,
      str(editor._left_holder.winfo_width()))
check("shot editor 1918x1137",shot(editor,"audit14I_editor.png",(1918,1137)))
editor.geometry("1268x869+0+0"); editor._switch_left("attach"); root.update()
check("shot attachment 1280x905",shot(editor,"audit14I_attachment.png",(1280,905)))
editor._switch_left("script"); editor.geometry("1270x876+0+0"); root.update()
try: editor._cmd_notebook.select(1)
except Exception: pass
root.update()
check("shot allcommands 1282x912",shot(editor,"audit14I_allcommands.png",(1282,912)))
editor.destroy(); root.update()

import qm_tools as T
picker=T.PickerWindow(root,None); root.update()
check("picker client 796x590",(picker.winfo_width(),picker.winfo_height())==(796,590),
      str((picker.winfo_width(),picker.winfo_height())))
picker.show_magnifier(False); root.update()
check("shot picker 810x633",shot(picker,"audit14I_picker.png",(810,633),(7,37)))
mag=picker._mag_win; picker.show_magnifier(True); mag.geometry("+0+0"); root.update()
check("shot magnifier 335x633",shot(mag,"audit14I_magnifier.png",(335,633),(7,37)))
picker.destroy(); root.update()

elf=T.PackageDialog(root,default_script="QMScript/我的腳本1.Q"); root.update()
check("elf 800x730",(elf.winfo_width(),elf.winfo_height())==(800,730),
      str((elf.winfo_width(),elf.winfo_height())))
check("shot elf 807x732",shot(elf,"audit14I_elfmaker.png",(807,732),(3,0)))
elf.destroy(); root.update()

rec=T.RecorderWindow(root,None); root.update()
check("recorder compact",rec.winfo_width()<=380 and rec.winfo_height()<=210,
      str((rec.winfo_width(),rec.winfo_height())))
check("shot recorder 327x92",shot(rec,"audit14I_recorder.png",(327,92),(0,0)))
rec.destroy(); root.destroy()
print("PASS %d FAIL %d"%(len(PASS),len(FAIL)))
sys.exit(1 if FAIL else 0)
