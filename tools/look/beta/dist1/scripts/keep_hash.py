# -*- coding: utf-8 -*-
"""HUD4l（HUD4i の keep_hash.py の写し）: 消さない置き場（tools/ue/pkg_guard.py の PROTECTED = 全部）の中身の一覧（道・大きさ・sha256）を書く。前と後で比べる。
  🔴 ref_private（Ric の参照画・docs/96 §6.7）は中身を読まない = 道・大きさ・更新の時刻だけ（この版では中の画を開かない）。
  使い方: py -3 -X utf8 keep_hash.py <出すファイル>        / 比べる: py -3 -X utf8 keep_hash.py --cmp <前> <後>"""
import hashlib
import os
import sys

sys.path.insert(0, r"C:\Users\佐藤　陸\prismfall\prismfall\tools\ue")
import pkg_guard  # noqa: E402

KEEP = [q for q, _w in pkg_guard.PROTECTED]
NO_READ = [r"C:\xgear_tools\ref_private"]   # 中身を読まない置き場


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while True:
            b = f.read(8 << 20)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def no_read(p):
    n = os.path.normcase(os.path.abspath(p))
    return any(n.startswith(os.path.normcase(os.path.abspath(q)) + os.sep) for q in NO_READ)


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
    per = {}
    for k in KEEP:
        n0 = len(out)
        for r, _d, fs in os.walk(k):
            for f in sorted(fs):
                p = os.path.join(r, f)
                st = os.stat(p)
                key = (st.st_ino, st.st_dev)
                if no_read(p):
                    seen.setdefault(key, "読まない・時刻 %d" % int(st.st_mtime))
                elif key not in seen:
                    seen[key] = sha(p)
                out.append("%s|%d|%s" % (p, st.st_size, seen[key]))
        per[k] = len(out) - n0
    open(sys.argv[1], "w", encoding="utf-8").write("\n".join(out) + "\n")
    print("[KEEP] %d 個（固いリンクを除いた実体 %d 個）→ %s" % (len(out), len(seen), sys.argv[1]))
    for k, v in per.items():
        print("   %-40s %d 個%s" % (k, v, "（🔴 置き場が無い）" if not os.path.isdir(k) else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
