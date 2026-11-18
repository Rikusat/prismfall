# -*- coding: utf-8 -*-
"""C-4H 段 7（設計の役 = サブ拠点の結晶の樹・前の版 assets6/mk_shadow6.py の写し）: 実装役の `ready --field cc` が内容ハッシュで読む物に触れないため、kit の影の写しを scratch に作る（前の版 = tools/look/c4h/assets/mk_shadow.py と同じ作り）。
   <影>/tools                          <- 写し（直下の .py・c2n の全部・ue の 17 / 18 / 20）
   <影>/assets/ai_processed/cc_kit     <- conform 済みの glb の写し（hardlink にしない = conform はその場で書き直す）
   <影>/assets/ai_processed/CC_*_ai.glb <- 機体の conform 済みの写し
   <影>/assets/ai_models/core_conquest/<群>/*.glb <- 原本への hardlink（読むだけ）
   <影>/data                           <- cc_halo_b.txt・cc_halo_b.build.json の写し
   py -3 -X utf8 mk_shadow7.py <影の dir>"""
import os, shutil, sys
REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
SH = sys.argv[1]
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if os.path.exists(SH):
    raise SystemExit("shadow already exists: " + SH)
os.makedirs(SH)
os.makedirs(os.path.join(SH, "tools"))
n = 0
for f in os.listdir(os.path.join(REPO, "tools")):
    p = os.path.join(REPO, "tools", f)
    if os.path.isfile(p) and f.endswith(".py"):
        shutil.copy2(p, os.path.join(SH, "tools", f))
        n += 1
shutil.copytree(os.path.join(REPO, "tools", "c2n"), os.path.join(SH, "tools", "c2n"),
                ignore=shutil.ignore_patterns("__pycache__", "*.png", "*.jpg", "*.blend", "*.glb", "*.mp4"))
os.makedirs(os.path.join(SH, "tools", "ue"))
for f in ("17_build_cc_basin.py", "18_build_cc_kit.py", "20_import_cc_kit.py", "02_import_ai_assets.py"):
    shutil.copy2(os.path.join(REPO, "tools", "ue", f), os.path.join(SH, "tools", "ue", f))
print("tools: %d top-level py + c2n + ue/17,18,20,02" % n)
src = os.path.join(REPO, "assets", "ai_processed", "cc_kit")
dst = os.path.join(SH, "assets", "ai_processed", "cc_kit")
os.makedirs(dst)
k = 0
for f in sorted(os.listdir(src)):
    if f.lower().endswith(".glb"):
        shutil.copy2(os.path.join(src, f), os.path.join(dst, f))
        k += 1
g = 0
for f in sorted(os.listdir(os.path.join(REPO, "assets", "ai_processed"))):
    if f.startswith("CC_") and f.endswith("_ai.glb"):
        shutil.copy2(os.path.join(REPO, "assets", "ai_processed", f), os.path.join(SH, "assets", "ai_processed", f))
        g += 1
print("conformed glb copied: cc_kit %d / gears %d" % (k, g))
rsrc = os.path.join(REPO, "assets", "ai_models", "core_conquest")
rdst = os.path.join(SH, "assets", "ai_models", "core_conquest")
r = 0
for gname in sorted(os.listdir(rsrc)):
    d = os.path.join(rsrc, gname)
    if not os.path.isdir(d):
        continue
    os.makedirs(os.path.join(rdst, gname))
    for f in sorted(os.listdir(d)):
        if f.lower().endswith(".glb"):
            os.link(os.path.join(d, f), os.path.join(rdst, gname, f))
            r += 1
print("raw glb hardlinked: %d" % r)
os.makedirs(os.path.join(SH, "data"))
for f in ("cc_halo_b.txt", "cc_halo_b.build.json"):
    shutil.copy2(os.path.join(REPO, "data", f), os.path.join(SH, "data", f))
# 発注表（cc_kit_intake が読む）と台本が読む docs は写さない（読むだけ・REPO の外へ出さない物）
print("shadow ready: " + SH)
