# -*- coding: utf-8 -*-
"""bleed_vs_ref.py — HUD の はみ出しの監査（tools/ui/xgear_ui_bleed.py --screen）を、比べる相手のラン（新しい技の口 0 = 前の HUD）との差で読む。

  py -3 -X utf8 tools/look/beta/ri1/scripts/bleed_vs_ref.py <調べるランの置き場> <比べる相手の置き場> [--neg]

なぜ: 道具の「決めた形 = 板の和」は HUD4 より前の決まりで、HUD4 で板の外に置いた字（キーの文字・100%・距離の数）を、いつも はみ出しと数える（口 0 でも 字 481 / 369・中身 134 / 448 画素）。
      = そのままの ❌ では「新しい絵 U56〜U58 と 減速の印が はみ出したか」が読めない → 相手のランでも居座る画素（+ 周り 3 px）を引いた残りの塊だけを見る。
合否: 残りの塊（8 近傍 4 画素以上）が 0 = ✅ / 1 つでも在れば ❌ と場所（x, y, 画素の数）を出す。
陰性対照（--neg）: 調べるランの本物の枚に、読む時だけ 10 × 6 画素の赤い四角を足す（E の枠の右の外 = 絵の群 / 減速の札の上 = 字の群。その群を隠した枚には足さない = その群が はみ出した形）→ 2 つとも場所つきで見つけるはず。
      🔸 xgear.CCHudAuditBad 1 は HUD4 の前の部品（U88）だけに効く = 今の HUD では何も変わらない（2026-12-23 に 1 本撮って確かめた）。
      群ごとの証人（形の内に描いた画素）が 0 なら ❌（描かれていない物を通さない）。
"""
import io
import os
import sys
from contextlib import redirect_stdout

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..", "..", "..", "ui")))
import xgear_ui_bleed_screen as S  # noqa: E402


def grow(m, k):
    r = m.copy()
    for dy in range(-k, k + 1):
        for dx in range(-k, k + 1):
            r |= np.roll(np.roll(m, dy, 0), dx, 1)
    return r


def blobs(m, least):
    seen = np.zeros(m.shape, bool)
    out = []
    ys, xs = np.nonzero(m)
    for y0, x0 in zip(ys, xs):
        if seen[y0, x0]:
            continue
        st, pts = [(y0, x0)], []
        seen[y0, x0] = True
        while st:
            y, x = st.pop()
            pts.append((y, x))
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    a, b = y + dy, x + dx
                    if 0 <= a < m.shape[0] and 0 <= b < m.shape[1] and m[a, b] and not seen[a, b]:
                        seen[a, b] = True
                        st.append((a, b))
        if len(pts) >= least:
            p = np.array(pts)
            out.append((int(p[:, 1].mean()), int(p[:, 0].mean()), len(pts)))
    return out


BAD = [(706, 780, "au_h8_", "au_hh8_"), (724, 700, "au_h11_", "au_hh11_")]   # 陰性対照の四角（左, 上, その群を隠した枚の頭 2 つ）= 1600 x 900 の枚
RGB0 = S.rgb


def rgb_bad(p):
    a = RGB0(p).copy()
    b = os.path.basename(p)
    if not b.startswith("au_c"):
        for x, y, h1, h2 in BAD:
            if not b.startswith((h1, h2)):
                a[y:y + 6, x:x + 10] = (255, 40, 30)
    return a


def masks(d, bad=False):
    S.STAY.clear()
    S.rgb = rgb_bad if bad else RGB0
    buf = io.StringIO()
    with redirect_stdout(buf):
        S.run(d)
    return {k: (a, b, n) for k, (a, b, n) in S.STAY.items()}, buf.getvalue()


def main():
    neg = "--neg" in sys.argv
    d, ref = [a for a in sys.argv[1:] if not a.startswith("--")][:2]
    A, ta = masks(d, neg)
    B, _ = masks(ref)
    if not A or not B:
        print("❌ 測れた群が 0")
        return 1
    bad = 0
    found = []
    for (sname, label), (n, f, k) in sorted(A.items()):
        rb = B.get((sname, label))
        for nm, a, i in (("近い", n, 0), ("遠い光", f, 1)):
            need = 2 if k >= 2 else 1
            m = a >= need
            if rb is not None:
                m = m & ~grow(rb[i] >= 1, 3)
            bl = blobs(m, S.MIN_BLOB)
            bad += len(bl)
            found += [(label, x, y) for (x, y, _) in bl]
            print("  %s %s %s: 居座る %d 画素 → 相手のランに無い塊 %d%s" % ("✅" if not bl else "❌", S.LABEL.get(label, label), nm, int((a >= need).sum()), len(bl),
                  (" = " + " / ".join("(%d, %d) %d 画素" % b for b in sorted(bl, key=lambda q: -q[2])[:8])) if bl else ""))
    w = [ln for ln in ta.splitlines() if "陽性の対照" in ln]
    print("\n".join(w))
    if neg:   # 2 つの四角を、それぞれの群で、場所つきで見つけたか（ほかの塊は無い事）
        want = {("U51", 706 + 4, 780 + 2), ("TXT", 724 + 4, 700 + 2)}
        hit = {(l, x, y) for (l, x, y) in found}
        ok = all(any(l == wl and abs(x - wx) <= 3 and abs(y - wy) <= 3 for (l, x, y) in hit) for (wl, wx, wy) in want) and len(hit) == 2
    else:
        ok = bad == 0
    print("[BLEED-VS-REF] %s %s ｜ 相手のランに無い塊 %d" % ("✅" if ok else "❌", "陰性対照（足した四角 2 つを名指しで見つけ、ほかは 0）" if neg else "新しく足した はみ出し 0", bad))
    return 0 if ok else 1


sys.exit(main())
