# -*- coding: utf-8 -*-
"""批評のラウンドどうしで、音ごとの点がどこで動いたかを読む（音の第 2 段・第 4 ラウンドで 2 つの上がり幅がそろって下がった理由を調べる）。

  py -3 -X utf8 tools/audio/xgear_sfx_drift2.py r3 r4 [--md out.md]
読む物 = 各ラウンドの key.json（番号 → 名前・版）と critic_<役>.md の「音ごとの点」の表（| 番号 | 点 | …）。
出す物 = 版（第 2 段 s2 / 第 1 段 s1）ごとに、名前で突き合わせた 3 体の平均の点の差（後 − 前）・下がった順と上がった順・
         2 つのラウンドの間に音を直した物（設計の r3_fix / r2_fix の在る物）と直していない物の平均の差（直していない物 = 物差しのぶれの錨）。
"""
import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
BASE = os.path.join(ROOT, "tools", "look", "beta", "sfx2")
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

ROW = re.compile(r"^\|\s*(S\d{3})\s*\|\s*([0-9]+(?:\.[0-9]+)?)\s*\|")


def scores(rn):
    key = json.load(open(os.path.join(BASE, rn, "key.json"), encoding="utf-8"))
    per = {}
    for role in "ABC":
        p = os.path.join(BASE, rn, "critic_%s.md" % role)
        sec = open(p, encoding="utf-8").read().split("## 音ごとの点", 1)[-1].split("\n## ", 1)[0]
        for ln in sec.splitlines():
            m = ROW.match(ln.strip())
            if m and m.group(1) in key and isinstance(key[m.group(1)], dict):
                v = key[m.group(1)]
                if v.get("ver") in ("s1", "s2"):
                    per.setdefault((v["name"], v["ver"]), {})[role] = float(m.group(2))
    return {k: (sum(d.values()) / len(d), d) for k, d in per.items() if len(d) == 3}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("a")
    ap.add_argument("b")
    ap.add_argument("--md", default="")
    a = ap.parse_args()
    A, B = scores(a.a), scores(a.b)
    prev_fix = "r%d_fix" % (int(a.a[1:])) if a.a[1:].isdigit() else ""
    fixed = set()   # a のラウンドの採点の後に直した音 = b の材料で変わった音（設計の断片の r<N>_fix = まとめた表には写らない）
    import glob
    for p in glob.glob(os.path.join(ROOT, "data", "audio", "specs2_parts", "*.json")):
        fixed |= {s["name"] for s in json.load(open(p, encoding="utf-8"))["sounds"] if s.get(prev_fix)}
    L = ["# 批評の点の動き（%s → %s・3 体の平均・名前で突き合わせ）" % (a.a, a.b), ""]
    for ver, lab in (("s2", "第 2 段の音"), ("s1", "第 1 段の音（毎ラウンド同じ音 = 錨）")):
        ks = sorted(k for k in A if k[1] == ver and k in B)
        d = [(B[k][0] - A[k][0], k[0]) for k in ks]
        if not d:
            continue
        mean = sum(x for x, _ in d) / len(d)
        L += ["## %s（%d 個）= 平均の動き %+.2f" % (lab, len(d), mean), ""]
        if ver == "s2":
            df = [x for x, n in d if n in fixed]
            dn = [x for x, n in d if n not in fixed]
            L.append("- %s の採点の後に直した音（%d 個）%+.2f / 直していない音（%d 個）%+.2f（直していない音 = 音は同じ = 物差しのぶれ）" % (
                a.a, len(df), sum(df) / max(1, len(df)), len(dn), sum(dn) / max(1, len(dn))))
            L.append("")
        L += ["| 音 | %s | %s | 動き | 役ごと（%s → %s）|" % (a.a, a.b, a.a, a.b), "|---|---:|---:|---:|---|"]
        rows = sorted(d)
        show = rows[:10] + ([("…", "…")] if len(rows) > 15 else []) + rows[-5:] if len(rows) > 15 else rows
        for x, n in show:
            if x == "…":
                L.append("| … | | | | |")
                continue
            k = (n, ver)
            ra, rb = A[k][1], B[k][1]
            L.append("| `%s`%s | %.2f | %.2f | **%+.2f** | %s |" % (n, " 🔧" if (ver == "s2" and n in fixed) else "", A[k][0], B[k][0], x,
                     " / ".join("%s %.1f→%.1f" % (r, ra[r], rb[r]) for r in "ABC")))
        L.append("")
    L.append("🔧 = %s の採点の後に直した音。" % a.a)
    txt = "\n".join(L) + "\n"
    print(txt)
    if a.md:
        open(a.md, "w", encoding="utf-8", newline="\n").write(txt)
    return 0


if __name__ == "__main__":
    sys.exit(main())
