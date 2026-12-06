# -*- coding: utf-8 -*-
"""技の抜けを埋める回: 敵役の組を作る = 各組の批評の頁のうち「今」（gap1）の頁を 1 か所へ並べる（鍵から gap1 の字を引く）
   py -3 -X utf8 tools/look/beta/vfx_m1/gap_adv.py --rounds gr3A,gr3D,gr3S,gr3O,gr3J --out C:/xgear_tools/vfx_m1/crit/gr_adv
   出力 = <out>/p1.jpg 〜 pN.jpg + CRITERIA.md（CRITERIA_gap.md の写し）+ map.json（頁 → 組・場面）。鍵は git の外の C:/xgear_tools/vfx_s1_keys"""
import argparse
import json
import os
import shutil
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rounds", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--root", default="C:/xgear_tools/vfx_m1/crit")
    ap.add_argument("--key", default="C:/xgear_tools/vfx_s1_keys")
    ap.add_argument("--look", default="gap1")
    a = ap.parse_args()
    if os.path.isdir(a.out):
        shutil.rmtree(a.out)
    os.makedirs(a.out)
    n = 0
    mp = []
    for rd in a.rounds.split(","):
        key = json.load(open(os.path.join(a.key, rd + "_key.json"), encoding="utf-8"))
        crit = sorted(key["critics"].keys())[0]
        letter = next(L for L, lk in key["critics"][crit].items() if lk == a.look)
        src = os.path.join(a.root, rd, crit, letter)
        pages = sorted([f for f in os.listdir(src) if f.endswith(".jpg")], key=lambda f: int(f[1:-4]))
        for i, f in enumerate(pages):
            n += 1
            shutil.copy(os.path.join(src, f), os.path.join(a.out, "p%d.jpg" % n))
            mp.append({"page": n, "round": rd, "scene": key["scenes"][i] if i < len(key["scenes"]) else "?"})
    shutil.copy(os.path.join(HERE, "CRITERIA_gap.md"), os.path.join(a.out, "CRITERIA.md"))
    json.dump(mp, open(os.path.join(a.key, os.path.basename(a.out.rstrip("/\\")) + "_map.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("ok", a.out, "頁", n)


if __name__ == "__main__":
    main()
