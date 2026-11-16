# -*- coding: utf-8 -*-
"""C-4H: shadow copy of the kit so that nothing the implementer's `ready --field cc` hashes is touched.
   shadow/tools           <- copy (py only; c2n whole)
   shadow/assets/ai_processed/cc_kit <- COPY of the real conformed glbs (never hardlink: conform rewrites in place)
   shadow/assets/ai_models/core_conquest/<group>/*.glb <- hardlinks to the raws (read only)
   shadow/data            <- copy of cc_halo_b.txt / cc_halo_b.build.json
"""
import os, shutil, sys
REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
HERE = os.path.dirname(os.path.abspath(__file__))
SH = os.path.join(HERE, "shadow")
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if os.path.exists(SH):
    raise SystemExit("shadow already exists: " + SH)
os.makedirs(SH)
# tools: top-level .py
os.makedirs(os.path.join(SH, "tools"))
n = 0
for f in os.listdir(os.path.join(REPO, "tools")):
    p = os.path.join(REPO, "tools", f)
    if os.path.isfile(p) and f.endswith(".py"):
        shutil.copy2(p, os.path.join(SH, "tools", f)); n += 1
shutil.copytree(os.path.join(REPO, "tools", "c2n"), os.path.join(SH, "tools", "c2n"), ignore=shutil.ignore_patterns("__pycache__", "*.png", "*.jpg", "*.blend", "*.glb"))
os.makedirs(os.path.join(SH, "tools", "ue"))
for f in ("18_build_cc_kit.py", "20_import_cc_kit.py"):
    shutil.copy2(os.path.join(REPO, "tools", "ue", f), os.path.join(SH, "tools", "ue", f))
print("tools: %d top-level py + c2n + ue/18,20" % n)
# conformed glbs: copy
src = os.path.join(REPO, "assets", "ai_processed", "cc_kit")
dst = os.path.join(SH, "assets", "ai_processed", "cc_kit")
os.makedirs(dst)
k = 0
for f in sorted(os.listdir(src)):
    if f.lower().endswith(".glb"):
        shutil.copy2(os.path.join(src, f), os.path.join(dst, f)); k += 1
print("conformed glb copied: %d" % k)
# raws: hardlink
rsrc = os.path.join(REPO, "assets", "ai_models", "core_conquest")
rdst = os.path.join(SH, "assets", "ai_models", "core_conquest")
r = 0
for g in sorted(os.listdir(rsrc)):
    d = os.path.join(rsrc, g)
    if not os.path.isdir(d):
        continue
    os.makedirs(os.path.join(rdst, g))
    for f in sorted(os.listdir(d)):
        if f.lower().endswith(".glb"):
            os.link(os.path.join(d, f), os.path.join(rdst, g, f)); r += 1
print("raw glb hardlinked: %d" % r)
os.makedirs(os.path.join(SH, "data"))
for f in ("cc_halo_b.txt", "cc_halo_b.build.json"):
    shutil.copy2(os.path.join(REPO, "data", f), os.path.join(SH, "data", f))
print("shadow ready: " + SH)
