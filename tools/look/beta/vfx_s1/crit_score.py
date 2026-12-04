# -*- coding: utf-8 -*-
"""P1 VFX: 批評役の返事（out.md）を鍵で開いて、版ごとの点の表にする。
   py -3 -X utf8 tools/look/beta/vfx_s1/crit_score.py --round r1 [--show new] [--md 出力.md]
   読む物 = C:/xgear_tools/vfx_s1/crit/<round>/<批評役>/out.md と鍵 C:/xgear_tools/vfx_s1_keys/<round>_key.json"""
import argparse
import json
import os
import re
import statistics
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
AX = ["F1", "F2", "F3", "F4", "F5", "F6", "F7", "F8"]


def parse(txt):
    out, cur = {}, None
    for line in txt.split("\n"):
        m = re.match(r"\s*組\s*[:：]\s*([A-Z])", line)
        if m:
            cur = m.group(1); out[cur] = {"s": {}, "fix": [], "chk": ""}
            continue
        if cur is None:
            continue
        m = re.match(r"\s*([FG][1-8])\s*[:：]\s*([0-9.]+|見えない)", line)   # 第 3 段の基準は G1〜G8
        if m:
            out[cur]["s"]["F" + m.group(1)[1]] = None if m.group(2) == "見えない" else float(m.group(2))
            out[cur].setdefault("why", {})["F" + m.group(1)[1]] = line.strip()
            continue
        if re.match(r"\s*点検\s*[:：]", line):
            out[cur]["chk"] = line.strip()
            continue
        if re.match(r"\s*\d\.\s", line) or (out[cur]["fix"] and line.startswith("   ")):
            out[cur]["fix"].append(line.rstrip())
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", required=True)
    ap.add_argument("--root", default="C:/xgear_tools/vfx_s1/crit")
    ap.add_argument("--key", default="C:/xgear_tools/vfx_s1_keys")
    ap.add_argument("--show", default="")
    ap.add_argument("--md", default="")
    a = ap.parse_args()
    key = json.load(open(os.path.join(a.key, a.round + "_key.json"), encoding="utf-8"))
    rows, by_ver, raw = [], {}, {}
    for c, m in sorted(key["critics"].items()):
        f = os.path.join(a.root, a.round, c, "out.md")
        if not os.path.exists(f):
            print("🔴 返事が無い", c); continue
        ps = parse(open(f, encoding="utf-8").read())
        for lab, ver in m.items():
            v = "ref" if ver.startswith("ref:") else ver
            if lab not in ps:
                print("🔴 組が読めない", c, lab); continue
            sc = ps[lab]["s"]
            if len(sc) != 8:
                print("🔴 軸の数", c, lab, len(sc))
            rows.append((c, lab, v, sc))
            by_ver.setdefault(v, []).append(sc)
            raw[(c, v)] = ps[lab]
    L = ["| 批評役 | 組 | 版 | " + " | ".join(AX) + " | 平均 |", "|---|---|---|" + "---|" * 9]
    for c, lab, v, sc in rows:
        vals = [sc.get(x) for x in AX]
        ok = [x for x in vals if x is not None]
        L.append("| %s | %s | %s | %s | %.2f |" % (c, lab, v, " | ".join("–" if x is None else "%.1f" % x for x in vals), sum(ok) / max(len(ok), 1)))
    L += ["", "| 版（中央値）| " + " | ".join(AX) + " | 軸の中央値の平均 | 一番低い軸 | 人数 |", "|---|" + "---|" * 11]
    med = {}
    for v, lst in by_ver.items():
        ms = []
        for x in AX:
            vs = [s[x] for s in lst if s.get(x) is not None]
            ms.append(statistics.median(vs) if vs else None)
        med[v] = ms
        ok = [x for x in ms if x is not None]
        L.append("| %s | %s | %.2f | %.1f | %d |" % (v, " | ".join("–" if x is None else "%.1f" % x for x in ms), sum(ok) / max(len(ok), 1), min(ok) if ok else 0, len(lst)))
    # 物差しの確かめ: 役ごとに 今 − 陰性・今 − 前・上 − 今（軸の平均）
    L += ["", "| 批評役 | 今 − 陰性 | 今 − 前 | 上 − 今 | ぶれ（今 と 今2 の軸ごとの差の絶対値の平均）|", "|---|---|---|---|---|"]
    for c in sorted(key["critics"]):
        def avg(v):
            r = raw.get((c, v))
            if not r:
                return None
            ok = [x for x in r["s"].values() if x is not None]
            return sum(ok) / len(ok) if ok else None
        n, o, g, ov = avg("new"), avg("old"), avg("neg"), avg("over")
        nz = ""
        if (c, "new2") in raw and (c, "new") in raw:
            d = [abs(raw[(c, "new")]["s"][x] - raw[(c, "new2")]["s"][x]) for x in AX if raw[(c, "new")]["s"].get(x) is not None and raw[(c, "new2")]["s"].get(x) is not None]
            nz = "%.2f（最大 %.1f）" % (sum(d) / len(d), max(d))
        f = lambda x, y: "–" if x is None or y is None else "%+.2f" % (x - y)
        L.append("| %s | %s | %s | %s | %s |" % (c, f(n, g), f(n, o), f(ov, n), nz or "–"))
    txt = "\n".join(L)
    print(txt)
    if a.md:
        open(a.md, "w", encoding="utf-8", newline="\n").write(txt + "\n")
    for v in [x for x in a.show.split(",") if x]:
        for c in sorted(key["critics"]):
            r = raw.get((c, v))
            if r:
                print("\n==== %s の %s ====" % (c, v))
                for x in AX:
                    print(r.get("why", {}).get(x, ""))
                print(r["chk"])
                print("\n".join(r["fix"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
