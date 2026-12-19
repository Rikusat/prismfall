# -*- coding: utf-8 -*-
"""DIST1 手順 2: C:\\xgear_tools\\board を消す前の確かめ（読むだけ・何も消さない）。
  ① 守る物が中に無いか: 消さない置き場の守り（tools/ue/pkg_guard.py の PROTECTED）の中・下に board が在るか / board の中に
     画素の基準（XGearCCHudBaseline・XGearPkgBaseline・cc_hud_freeze.json・cc_pkg_shot.json・mask_*）・基準の控え（baseline_prev）・
     製品の版の exe（XGear5*.exe）・梱包（*.pak・*.ucas・*.utoc）・陰性対照（load1）の名前の物が在るか / 守りの置き場と固いリンクで同じ実体の物が在るか
  ② 古い REPORT・docs が指している board の中の枚（道の字で探す）= 在る物・無い物
  使い方: py -3 -X utf8 board_check.py <出す txt>"""
import io
import os
import re
import sys

sys.path.insert(0, r"C:\Users\佐藤　陸\prismfall\prismfall\tools\ue")
import pkg_guard  # noqa: E402

B = r"C:\xgear_tools\board"
REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
out = sys.argv[1]
L = []
# ① 守りの置き場との位置
nb = os.path.normcase(B)
for q, why in pkg_guard.PROTECTED:
    nq = os.path.normcase(q)
    if nq == nb or nq.startswith(nb + "\\") or nb.startswith(nq + "\\"):
        L.append("🔴 守りの置き場と重なる: %s（%s）" % (q, why))
# 守りの置き場の実体（固いリンクの番号）
keep_ino = {}
for q, _w in pkg_guard.PROTECTED:
    for r, _d, fs in os.walk(q):
        for f in fs:
            try:
                st = os.stat(os.path.join(r, f))
                keep_ino[(st.st_ino, st.st_dev)] = os.path.join(r, f)
            except OSError:
                pass
pat_name = re.compile(r"(XGearCCHudBaseline|XGearPkgBaseline|cc_hud_freeze\.json|cc_pkg_shot\.json|baseline_prev|^mask_|load1|XGear5.*\.exe$|\.pak$|\.ucas$|\.utoc$)", re.I)
hits, shared, n, tot = [], [], 0, 0
for r, _d, fs in os.walk(B):
    for f in fs:
        p = os.path.join(r, f)
        n += 1
        try:
            st = os.stat(p)
        except OSError:
            continue
        tot += st.st_size
        if pat_name.search(f) or pat_name.search(os.path.basename(r)):
            hits.append(p)
        if (st.st_ino, st.st_dev) in keep_ino:
            shared.append((p, keep_ino[(st.st_ino, st.st_dev)]))
L.append("board の中: %d 個・%.2f GB" % (n, tot / 2 ** 30))
L.append("名前で守る物の型に当たった物: %d 個" % len(hits))
for p in hits[:40]:
    L.append("   " + p)
L.append("守りの置き場と固いリンクで同じ実体の物: %d 個" % len(shared))
for p, q in shared[:20]:
    L.append("   %s = %s" % (p, q))
# ② 古い REPORT・docs が指している board の中の物
refs = {}
rx = re.compile(r"(?i)(?:C:[\\/]+xgear_tools[\\/]+board|/c/xgear_tools/board)[\\/]([^\s`'\"）)|｜,、。]+)")
for top in ("docs", "tools", "RUNBOOK_Ric.md", "HANDOFF.md"):
    tp = os.path.join(REPO, top)
    files = [tp] if os.path.isfile(tp) else [os.path.join(r, f) for r, _d, fs in os.walk(tp) for f in fs if f.endswith((".md", ".txt"))]
    for fp in files:
        try:
            t = io.open(fp, encoding="utf-8", errors="replace").read()
        except OSError:
            continue
        for m in rx.finditer(t):
            rel = m.group(1).replace("/", "\\").rstrip(".")
            refs.setdefault(rel, set()).add(os.path.relpath(fp, REPO))
img_ext = (".png", ".jpg", ".jpeg", ".gif", ".mp4", ".webp", ".bmp")
L.append("古い REPORT・docs の字が指す board の中の道: %d 種" % len(refs))
exist_img, exist_dir, exist_other, missing = [], [], [], []
for rel, srcs in sorted(refs.items()):
    p = os.path.join(B, rel)
    if os.path.isfile(p):
        (exist_img if rel.lower().endswith(img_ext) else exist_other).append((rel, srcs))
    elif os.path.isdir(p):
        exist_dir.append((rel, srcs))
    else:
        missing.append((rel, srcs))
L.append("  在る枚 %d / 在る置き場（中の枚を含む）%d / 在る枚でない物 %d / 無い %d" % (len(exist_img), len(exist_dir), len(exist_other), len(missing)))
for k, lst in (("枚", exist_img), ("置き場", exist_dir), ("枚でない", exist_other)):
    for rel, srcs in lst:
        L.append("  %s|%s|%s" % (k, rel, " ".join(sorted(srcs))[:200]))
io.open(out, "w", encoding="utf-8").write("\n".join(L) + "\n")
print("\n".join(L[:12]))
print("→", out)
