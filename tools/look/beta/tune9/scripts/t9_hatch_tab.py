# -*- coding: utf-8 -*-
"""tune9 段 2（docs/78 §5z-36 の 3 (b)）: 落とし口の入り方の行列（段 17）を、ラン（ログ）ごとに 1 列で並べる（試しごとの判定・縁を越えたときの速さ・着地・縁へ戻った）。
   py -3 -X utf8 t9_hatch_tab.py <名前>=<ue.log> [...] [--codes lane,boost] [--md out.md]"""
import argparse
import io
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
TR = re.compile(r"\[CC-HATCH-RIG\] (✅|🔴|⚪)(?: 未測定)? 試し (\d+)/(\d+) (\S+) (.+?)（(\w+)） ｜ (\S+) ｜ 縁を越えたときの速さ ([\d.]+) m/s.*?着地 (\d+)・縁へ戻った (\d+).*?着地の後 ([\d.]+)m")
JD = re.compile(r"\[CC-HATCH-RIG\] 判定 (\S+) 落とし口の入り方 (\d+) / (\d+)")


def read(p):
    rows, jd = {}, None
    for ln in io.open(p, encoding="utf-8", errors="replace"):
        m = TR.search(ln)
        if m:
            g = m.groups()
            rows[int(g[1])] = {"v": g[0], "hatch": g[3], "what": g[4], "code": g[5], "lip": float(g[7]), "land": int(g[8]), "ret": int(g[9]), "moved": float(g[10])}
            continue
        m = JD.search(ln)
        if m:
            jd = "%s %s / %s" % m.groups()
    return rows, jd


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", nargs="+")
    ap.add_argument("--codes", default="lane,boost")
    ap.add_argument("--md", default="")
    a = ap.parse_args()
    cols = []
    for r in a.runs:
        nm, p = r.split("=", 1)
        cols.append((nm, read(p)))
    codes = set(a.codes.split(","))
    ids = sorted(set(k for _, (rows, _) in cols for k, v in rows.items() if v["code"] in codes))
    out = ["| 試し | " + " | ".join(nm for nm, _ in cols) + " |", "|---|" + "---|" * len(cols)]
    for i in ids:
        lab = next((rows[i]["hatch"] + " " + rows[i]["code"] for _, (rows, _) in cols if i in rows), str(i))
        cells = []
        for _, (rows, _) in cols:
            x = rows.get(i)
            cells.append("%s 入る速さ %.1f m/s・着地 %d・縁へ戻った %d・着地の後 %.1f m" % (x["v"], x["lip"], x["land"], x["ret"], x["moved"]) if x else "—")
        out.append("| %d %s | %s |" % (i, lab, " | ".join(cells)))
    out.append("| 判定（45 試しの全部）| " + " | ".join("%s・着地 %d / %d" % (jd or "—", sum(v["land"] >= 1 for v in rows.values()), len(rows)) for _, (rows, jd) in cols) + " |")
    print("\n".join(out))
    if a.md:
        io.open(a.md, "w", encoding="utf-8").write("\n".join(out) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
