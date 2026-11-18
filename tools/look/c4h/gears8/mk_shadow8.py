# -*- coding: utf-8 -*-
"""C-4H 段 8（資産の役）: 機体の受け入れの影の写しを scratch に作る（前の版 = assets3/mk_shadow3.py の作法・機体の分だけ）。
   🔴 原本の glb は**ハードリンクにしない・コピーする**（本物の原本はハードリンクで前の影の写しと同じ中身を指している。
      影の写しの中で付け替え・書き込みが起きても、本物の中身とリンクの数に触れない）。
   <影>/tools/cc_gear_intake.py・conform_static_front.py・ue/17_build_cc_basin.py  <- 写し
   <影>/assets/ai_models/core_conquest/gears/*.glb                                 <- 原本のコピー（付け替えの前の名前のまま）
   <影>/assets/ai_processed/CC_*_ai.glb                                            <- 本物の conform 済みのコピー
   <影>/UE/Content/XGear/AI/CC_*/…・Materials/MI_GearCore4_CC_*・Data/cc_gears.gen.txt <- UE の Content の**名前だけの模型**（中身は 1 行の印・gen.txt だけ本物の写し）
   py -3 -B -X utf8 mk_shadow8.py <影の dir>"""
import os
import shutil
import sys

REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
UE = r"C:\UE\XGear5"
SH = sys.argv[1]
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if os.path.exists(SH):
    raise SystemExit("影の dir がもう在る: " + SH)
os.makedirs(os.path.join(SH, "tools", "ue"))
for f in ("cc_gear_intake.py", "conform_static_front.py"):
    shutil.copy2(os.path.join(REPO, "tools", f), os.path.join(SH, "tools", f))
shutil.copy2(os.path.join(REPO, "tools", "ue", "17_build_cc_basin.py"), os.path.join(SH, "tools", "ue", "17_build_cc_basin.py"))
g_src = os.path.join(REPO, "assets", "ai_models", "core_conquest", "gears")
g_dst = os.path.join(SH, "assets", "ai_models", "core_conquest", "gears")
os.makedirs(g_dst)
n = 0
for f in sorted(os.listdir(g_src)):
    if f.lower().endswith(".glb"):
        shutil.copyfile(os.path.join(g_src, f), os.path.join(g_dst, f))       # 🔴 コピー（os.link にしない）
        n += 1
p_src = os.path.join(REPO, "assets", "ai_processed")
p_dst = os.path.join(SH, "assets", "ai_processed")
os.makedirs(p_dst)
k = 0
for f in sorted(os.listdir(p_src)):
    if f.startswith("CC_") and f.endswith("_ai.glb"):
        shutil.copyfile(os.path.join(p_src, f), os.path.join(p_dst, f))
        k += 1
# UE の Content の模型（名前だけ）
m = 0
for key in ("CC_ASSAULT_01", "CC_DEFENDER_01", "CC_OPERATOR_01"):
    src = os.path.join(UE, "Content", "XGear", "AI", key)
    for dp, _dn, fn in os.walk(src):
        rel = os.path.relpath(dp, os.path.join(UE, "Content"))
        os.makedirs(os.path.join(SH, "UE", "Content", rel), exist_ok=True)
        for f in fn:
            with open(os.path.join(SH, "UE", "Content", rel, f), "w", encoding="utf-8") as fh:
                fh.write("模型（資産の役の影の写し・中身なし）: %s\n" % os.path.join(rel, f))
            m += 1
os.makedirs(os.path.join(SH, "UE", "Content", "XGear", "Materials"))
for f in sorted(os.listdir(os.path.join(UE, "Content", "XGear", "Materials"))):
    if f.startswith("MI_GearCore4_CC_"):
        with open(os.path.join(SH, "UE", "Content", "XGear", "Materials", f), "w", encoding="utf-8") as fh:
            fh.write("模型: %s\n" % f)
        m += 1
os.makedirs(os.path.join(SH, "UE", "Content", "XGear", "Data"))
shutil.copyfile(os.path.join(UE, "Content", "XGear", "Data", "cc_gears.gen.txt"), os.path.join(SH, "UE", "Content", "XGear", "Data", "cc_gears.gen.txt"))
print("影の写し: tools 3 本・原本のコピー %d 機・conform 済みのコピー %d・UE の Content の模型 %d ファイル + gen.txt → %s" % (n, k, m, SH))
for f in sorted(os.listdir(g_dst)):
    st = os.stat(os.path.join(g_dst, f))
    print("   %s %d B・リンク %d" % (f, st.st_size, st.st_nlink))
