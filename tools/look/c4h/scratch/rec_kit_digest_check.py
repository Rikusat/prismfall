# -*- coding: utf-8 -*-
# 🔴 2026-11-17 の電源断（20:41）の後の確かめに使った読むだけの道具（C-4H 段 3）。時刻・パスはこの回の物 = 次に使うときに直す。手順 = HANDOFF の段 3 の現在地 / 台帳 C-317
"""export_ue.py --build --if-needed の判定を読むだけで再現する（書かない）。
digest() の入力の並びは tools/c2n/kit/export_ue.py:75-96 の写し。"""
import hashlib
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
KIT = os.path.join(REPO, "tools", "c2n", "kit")
lp = os.path.join(REPO, "data", "cc_halo_b.txt")
prm = {}
for ln in open(lp, encoding="utf-8"):
    f = [x.strip() for x in ln.split("|")]
    if len(f) > 2 and f[0] == "param":
        prm[f[1]] = f[2]
design = os.path.join(REPO, prm["design"])
print("design =", prm["design"], " name =", prm.get("name"))


def files_of(design_path, layout_path):
    files = [design_path, os.path.join(KIT, "export_ue.py"), os.path.join(KIT, "c2n_kit.py"),
             os.path.join(REPO, "tools", "cc_scenery_gen.py"), os.path.join(REPO, "tools", "cc_layout.py"),
             os.path.join(KIT, "cc_slots.py"), os.path.join(KIT, "cc_proc.py"), os.path.join(REPO, "tools", "cc_kit_intake.py"),
             os.path.join(KIT, "cc_beams.py"), os.path.join(KIT, "crystal_gen.py"), os.path.join(KIT, "crystal_gen2.py"),
             os.path.join(KIT, "cc_stage2.py"), os.path.join(KIT, "cc_face_fit.py")]
    cdir = os.path.join(REPO, "assets", "ai_processed", "cc_kit")
    if os.path.isdir(cdir):
        files += sorted(os.path.join(cdir, f) for f in os.listdir(cdir) if f.lower().endswith(".glb"))
    dd = os.path.dirname(os.path.abspath(design_path))
    files += sorted(os.path.join(dd, f) for f in os.listdir(dd) if f.endswith(".py"))
    files.append(layout_path)
    return files


files = files_of(design, lp)
h = hashlib.sha256()
for p in files:
    with open(p, "rb") as fh:
        h.update(os.path.basename(p).encode("utf-8"))
        h.update(fh.read().replace(b"\r\n", b"\n"))
dg = h.hexdigest()
out_json = os.path.splitext(lp)[0] + ".build.json"
old = json.load(open(out_json, encoding="utf-8"))
files_ok = all(os.path.exists(os.path.join(old["gen_dir"], v["file"])) for v in old["classes"].values())
files_ok = files_ok and bool(old.get("crystal2")) and os.path.exists(os.path.join(old["gen_dir"], old["crystal2"]["file"]))
print(f"今の digest {dg[:12]} / 記録 {str(old.get('input_digest'))[:12]} / glb 揃い {files_ok}")
print("判定:", "SKIP" if (old.get("input_digest") == dg and files_ok) else "作り直す（→ build.json が書き換わる → 17/18 の入力ハッシュが変わる）")
bj = os.path.getmtime(out_json)
import datetime as dt  # noqa: E402
print("build.json の時刻", dt.datetime.fromtimestamp(bj).strftime("%m-%d %H:%M:%S"))
print("--- 入力のうち build.json より後に書かれた物:")
for p in files:
    m = os.path.getmtime(p)
    if m > bj:
        print("   ", dt.datetime.fromtimestamp(m).strftime("%m-%d %H:%M:%S"), os.path.relpath(p, REPO))
print("END")
