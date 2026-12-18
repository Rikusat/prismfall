# -*- coding: utf-8 -*-
"""HUD4i: 消さない置き場 3 つの中身の一覧（道・大きさ・sha256）を書く。前と後で比べる。
  使い方: py -3 -X utf8 keep_hash.py <出すファイル>        / 比べる: py -3 -X utf8 keep_hash.py --cmp <前> <後>"""
import hashlib
import os
import sys

KEEP = [r"C:\xgear_tools\load1\stage", r"C:\xgear_tools\pkg1\stage_loose", r"C:\xgear_tools\hud4j\stage", r"C:\xgear_tools\hud4j\stage_dist_full", r"C:\xgear_tools\hud4j\stage_dist"]


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while True:
            b = f.read(8 << 20)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def main():
    if sys.argv[1] == "--cmp":
        a = open(sys.argv[2], encoding="utf-8").read().splitlines()
        b = open(sys.argv[3], encoding="utf-8").read().splitlines()
        da, db = set(a) - set(b), set(b) - set(a)
        print("[KEEP] 前 %d 行・後 %d 行・前だけ %d・後だけ %d → %s" % (len(a), len(b), len(da), len(db), "✅ 1 行も違わない" if not da and not db else "🔴 違う"))
        for x in sorted(da)[:10]:
            print("   前だけ:", x)
        for x in sorted(db)[:10]:
            print("   後だけ:", x)
        return 1 if (da or db) else 0
    seen = {}
    out = []
    for k in KEEP:
        for r, _d, fs in os.walk(k):
            for f in sorted(fs):
                p = os.path.join(r, f)
                st = os.stat(p)
                key = (st.st_ino, st.st_dev)
                if key not in seen:
                    seen[key] = sha(p)
                out.append("%s|%d|%s" % (p, st.st_size, seen[key]))
    open(sys.argv[1], "w", encoding="utf-8").write("\n".join(out) + "\n")
    print("[KEEP] %d 個（固いリンクを除いた実体 %d 個）→ %s" % (len(out), len(seen), sys.argv[1]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
