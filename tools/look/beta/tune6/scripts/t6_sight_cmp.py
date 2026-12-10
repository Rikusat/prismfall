# -*- coding: utf-8 -*-
# tune6 段 1: 射線の書き出し 2 つ（前・後）を、目の並びが変わっていても比べる。
#   tools/c2n/kit/ue_sight_diff.py は「目の番号・名前・位置が全部同じ」時しか比べない。経路を引き直すと経路の上の目が動く
#   = 位置（1 cm に丸めた x, y, z）が同じ目だけを対にして、その目どうしの線で「前だけ遮られた / 後だけ遮られた」を数える。
#   使い方: py -3 -X utf8 t6_sight_cmp.py <前.txt> <後.txt>
import collections
import io
import sys

import numpy as np


def enc_of(p):
    with open(p, "rb") as fh:
        bom = fh.read(2)
    return "utf-16" if bom == bytes([0xFF, 0xFE]) else "utf-8"


def load(p):
    eyes, bi, bj, what = {}, [], [], []
    head = ""
    for ln in io.open(p, encoding=enc_of(p), errors="replace"):
        if ln.startswith("B "):
            f = ln.rstrip("\n").split(" ", 3)
            bi.append(int(f[1])); bj.append(int(f[2])); what.append(f[3] if len(f) > 3 else "")
        elif ln.startswith("E "):
            f = ln.rstrip("\n").split(" ")
            eyes[int(f[1])] = (f[2], float(f[3]), float(f[4]), float(f[5]))
        elif ln.startswith("#"):
            head = ln.rstrip("\n")
    return head, eyes, np.array(bi, dtype=np.int64), np.array(bj, dtype=np.int64), what


def main():
    pa, pb = sys.argv[1], sys.argv[2]
    ha, ea, ai, aj, aw = load(pa)
    hb, eb, bi, bj, bw = load(pb)
    print("前:", ha, "・遮られた対", len(ai))
    print("後:", hb, "・遮られた対", len(bi))
    ka = {(round(v[1], 2), round(v[2], 2), round(v[3], 2)): k for k, v in ea.items()}
    kb = {(round(v[1], 2), round(v[2], 2), round(v[3], 2)): k for k, v in eb.items()}
    common = sorted(set(ka) & set(kb))
    print("目: 前 %d・後 %d・位置が同じ目 %d（前だけ %d・後だけ %d）" % (len(ea), len(eb), len(common), len(ka) - len(common), len(kb) - len(common)))
    only_a = collections.Counter(ea[ka[k]][0].split(":")[0] for k in set(ka) - set(kb))
    only_b = collections.Counter(eb[kb[k]][0].split(":")[0] for k in set(kb) - set(ka))
    print("  前だけの目の名前（頭）:", dict(only_a.most_common(12)))
    print("  後だけの目の名前（頭）:", dict(only_b.most_common(12)))
    # 共通の目に通し番号（位置の順）
    N = len(common)
    ma = np.full(max(ea) + 1, -1, dtype=np.int64)
    mb = np.full(max(eb) + 1, -1, dtype=np.int64)
    for n, k in enumerate(common):
        ma[ka[k]] = n
        mb[kb[k]] = n

    def code(i, j, m):
        u, v = m[i], m[j]
        ok = (u >= 0) & (v >= 0)
        lo, hi = np.minimum(u, v), np.maximum(u, v)
        return ok, lo * N + hi
    oka, ca = code(ai, aj, ma)
    okb, cb = code(bi, bj, mb)
    sa, sb = np.unique(ca[oka]), np.unique(cb[okb])
    gone = np.setdiff1d(sa, sb, assume_unique=True)      # 前だけ遮られた = 新しく通る
    new = np.setdiff1d(sb, sa, assume_unique=True)       # 後だけ遮られた
    print("共通の目どうしの線: 前に遮られた %d・後に遮られた %d ｜ 新しく通る（前だけ遮られた）%d・後だけ遮られた %d" % (len(sa), len(sb), len(gone), len(new)))
    # 新しく通る線を、前に最初に当たった物で数える
    gset = set(gone.tolist())
    wa = collections.Counter()
    idx = np.nonzero(oka)[0]
    for n_, c in zip(idx.tolist(), ca[oka].tolist()):
        if c in gset:
            wa[aw[n_].split(" ")[0]] += 1
    print("  新しく通る線が、前に最初に当たっていた物:", dict(wa.most_common(10)))
    nset = set(new.tolist())
    wb = collections.Counter()
    where = collections.Counter()
    idx = np.nonzero(okb)[0]
    ex = []
    for n_, c in zip(idx.tolist(), cb[okb].tolist()):
        if c in nset:
            wb[bw[n_].split(" ")[0]] += 1
            if len(ex) < 8:
                e1, e2 = eb[int(bi[n_])], eb[int(bj[n_])]
                ex.append("%s (%.1f, %.1f) ↔ %s (%.1f, %.1f) = %s" % (e1[0], e1[1], e1[2], e2[0], e2[1], e2[2], bw[n_][:40]))
    print("  後だけ遮られた線が、後に最初に当たった物:", dict(wb.most_common(10)))
    for e in ex:
        print("    例:", e)
    # 後の遮った物の内訳（全部の目）
    allb = collections.Counter(w.split(" ")[0] for w in bw)
    print("後の遮った物（全部の目・対の数）:", dict(allb.most_common(12)))


if __name__ == "__main__":
    main()
