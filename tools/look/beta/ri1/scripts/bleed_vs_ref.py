# -*- coding: utf-8 -*-
"""bleed_vs_ref.py — HUD の はみ出しの監査（tools/ui/xgear_ui_bleed.py --screen）を、比べる相手のラン（新しい技の口 0 = 前の HUD）との差で読む。

  py -3 -X utf8 tools/look/beta/ri1/scripts/bleed_vs_ref.py <調べるランの置き場> <比べる相手の置き場> [--neg]

なぜ: 道具の「決めた形 = 板の和」は HUD4 より前の決まりで、HUD4 で板の外に置いた字（キーの文字・100%・距離の数）を、いつも はみ出しと数える（口 0 でも 字 481 / 369・中身 134 / 449 画素）。
      = そのままの ❌ では「新しい絵 U56〜U58 と 減速の印が はみ出したか」が読めない → 相手のランでも居座る画素（+ 周り 3 px）を引いた残りの塊だけを見る。
      🔸 相手の側は、見る帯を 16 画素広く取り、近い・遠いを合わせて引く = 状態の縁（ULTEDGE・ODEDGE = 枠の外へ 3 %）で帯が 3 画素ずれると、前から在るキーの字の下の端が「新しい」と
         読まれた（2026-12-23 09:36・E と F の字 74・36 画素）。引くのは「前の HUD も形の外に描いている画素 + 周り 3 画素」だけ。
      🔴 そこに重なる新しい はみ出しは見えない（監査 段 2b 3 巡目 気づき 2）→ 群ごとに、引いた画素の数と、相手のランの数を出す（調べるランの数が相手と同じくらい = 隠れている物は無い・大きく増えていれば枚を見る）。
合否: 残りの塊（8 近傍 4 画素以上）が 0 = ✅ / 1 つでも在れば ❌ と場所（x, y, 画素の数）を出す。
陰性対照（--neg）: 調べるランの本物の枚に、読む時だけ 10 × 6 画素の赤い四角を 3 つ足す = 技の枠の群（U51）・字の群（TXT）・中身の群（CNT = 金の縁が入る群）に 1 つずつ。
      四角の場所は、そのランの箱の記録から、道具がその群を見る帯（決めた形から 3〜24 画素）の内を探して決める = 役で枠の並びが変わっても帯の内。
      その群を隠した枚には足さない = その群が はみ出した形になる。
      🔸 xgear.CCHudAuditBad 1 は HUD4 の前の部品（U88）だけに効く = 今の HUD では何も変わらない（2026-12-23 に 1 本撮って確かめた）。
証人: 技の枠（U51）・字（TXT）・中身（CNT）の 3 つは、形の内に描いた画素が 0 か、測っていなければ ❌（描かれていない物を通さない）。ほかの群は「測っていない」と名を出す。
状態の証人（--need ID,ID）: 箱の記録に、その名の行が 2 つ以上の瞬間で在る事 = 居座る画素の決まり（2 瞬間以上で同じ画素）が、その状態の はみ出しを拾える最小（ULTEDGE = 奥の手が満ちた F の金の縁 / ODEDGE = オーバードライブの発動中の縁）。無ければ ❌ = 点いていない枚を「点いた枚」と読まない。
      🔴 箱の行は縁を隠した枚でも書かれる（監査 段 2b 3 巡目 気づき 2）→ 画素でも見る = その箱の縁の帯（外から 9 画素）で、中身の群を隠した枚と 1 画素の差が 20 画素以上 在る瞬間が 2 つ以上。
陽性の対照（枠の外の「使える光」）が 0 画素の役は、そう書く = その役で「道具が拾える」証拠は --neg の方。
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


BAD = []   # 陰性対照の四角（左, 上, その群を隠した枚の頭 2 つ）= place_bad が決める
NEED = ("U51", "TXT", "CNT")   # 新しい技の絵・減速の札・秒が入る群 = 必ず描かれている事


def place_bad(d):
    """四角を置く所 = 全部の瞬間で、その群の帯（道具の near と同じ作り）に丸ごと入る 12 × 8 画素の所。中身の四角は技の枠（3 つ目 = F）にいちばん近い所"""
    rects = S.parse_rows(os.path.join(d, "ue.log"))
    zones = {"U51": None, "TXT": None}
    near = None
    for nm, rows in rects.items():
        if not nm.startswith("au_all_"):
            continue
        hw = S.rgb(os.path.join(d, nm + ".png")).shape[:2]
        plates = [r for r in rows if r["kind"] not in ("blur", "text")]
        union = S.shape_of(plates, hw)
        ug = S.grow(union, S.GROW_S)
        bl = np.zeros(hw, bool)
        for r in rows:
            if r["kind"] == "blur":
                bl |= S.box_mask(hw, r["x"], r["y"], r["w"], r["h"])
        sk = sorted((r for r in rows if r["id"] == "U51"), key=lambda r: r["x"])
        if sk and near is None:
            q = sk[min(2, len(sk) - 1)]
            near = (q["x"] + q["w"] / 2.0, q["y"] + q["h"] / 2.0)
        for lab, core in (("U51", S.shape_of([r for r in rows if r["id"] == "U51"], hw)), ("TXT", union)):
            z = S.grow(core, S.GROW_S + S.BAND - 2) & ~S.grow(core, S.GROW_S + 2) & ~ug & ~bl
            zones[lab] = z if zones[lab] is None else zones[lab] & z
    out = []
    for lab, h1, h2 in (("U51", "au_h8_", "au_hh8_"), ("TXT", "au_h11_", "au_hh11_"), ("CNT", "au_h12_", "au_hh12_")):
        z = zones["TXT" if lab == "CNT" else lab]
        if z is None:
            return []
        c = np.cumsum(np.cumsum(np.pad(z.astype(np.int32), ((1, 0), (1, 0))), 0), 1)
        full = (c[8:, 12:] - c[:-8, 12:] - c[8:, :-12] + c[:-8, :-12]) == 96
        far = 24 if lab == "CNT" else 60
        for (px, py, _, _) in out:   # ほかの四角から離す
            full[max(0, py - far):py + far, max(0, px - far):px + far] = False
        ys, xs = np.nonzero(full)
        if len(ys) == 0:
            return []
        k = len(ys) // 2 if lab != "CNT" or near is None else int(np.argmin((xs - near[0]) ** 2 + (ys - near[1]) ** 2))
        out.append((int(xs[k]) + 1, int(ys[k]) + 1, h1, h2))
    return out


RGB0 = S.rgb
BAND0 = S.BAND


def rgb_bad(p):
    a = RGB0(p).copy()
    b = os.path.basename(p)
    if not b.startswith("au_c"):
        for x, y, h1, h2 in BAD:
            if not b.startswith((h1, h2)):
                a[y:y + 6, x:x + 10] = (255, 40, 30)
    return a


def masks(d, bad=False, wide=0):
    S.BAND = BAND0 + wide
    S.STAY.clear()
    S.INSIDE.clear()
    S.GLOW.clear()
    S.rgb = rgb_bad if bad else RGB0
    buf = io.StringIO()
    with redirect_stdout(buf):
        S.run(d)
    return {k: (a, b, n) for k, (a, b, n) in S.STAY.items()}, dict(S.INSIDE), dict(S.GLOW)


def main():
    neg = "--neg" in sys.argv
    need_id = []
    if "--need" in sys.argv:
        need_id = sys.argv[sys.argv.index("--need") + 1].split(",")
    d, ref = [a for a in sys.argv[1:] if not a.startswith("--") and a not in (",".join(need_id),)][:2]
    if neg:
        BAD[:] = place_bad(d)
        if len(BAD) != 3:
            print("❌ 陰性対照の四角を置く所が見つからない（帯の内）")
            return 1
        print("  陰性対照の四角: " + " / ".join("(%d, %d)" % (x, y) for x, y, _, _ in BAD))
    A, ins, glow = masks(d, neg)
    B, _, _ = masks(ref, wide=16)
    S.BAND = BAND0
    if not A or not B:
        print("❌ 測れた群が 0")
        return 1
    wit = 0
    snames = sorted({k[0] for k in A})
    for sname in snames:
        un = [S.LABEL.get(g[1], g[1]) for g in S.GROUPS if (sname, g[1]) not in A]
        print("  測っていない群（箱の記録か画素の変わりが無い）: %s" % ("・".join(un) or "なし"))
        for g in NEED:
            px = ins.get((sname, g), 0)
            wit += px == 0
            print("  %s 証人 %s: 形の内に描いた画素 %d" % ("✅" if px else "❌", S.LABEL.get(g, g), px))
    if need_id:
        rects = S.parse_rows(os.path.join(d, "ue.log"))
        mom = [k for k in rects if k.startswith("au_all_")]
        for q in need_id:
            n_on = sum(any(r["id"] == q for r in rects[k]) for k in mom)
            on = n_on >= 2
            wit += not on
            edge = []   # 縁が本当に描かれているか = その箱の縁の帯で、中身の群を隠した枚との差
            for k in mom:
                bx = [r for r in rects[k] if r["id"] == q]
                ph = os.path.join(d, k.replace("au_all_", "au_h12_") + ".png")
                if not bx or not os.path.exists(ph):
                    continue
                dk = S.dmax(RGB0(os.path.join(d, k + ".png")), RGB0(ph)) > S.DIFF
                ring = np.zeros(dk.shape, bool)
                for r in bx:
                    ring |= S.box_mask(dk.shape, r["x"], r["y"], r["w"], r["h"]) & ~S.box_mask(dk.shape, r["x"] + 9, r["y"] + 9, max(r["w"] - 18, 1), max(r["h"] - 18, 1))
                edge.append(int((dk & ring).sum()))
            drawn = sum(e >= 20 for e in edge) >= 2
            wit += not drawn
            print("  %s 状態の証人 %s: 箱の行 %d / %d 瞬間 ｜ %s 縁の帯の画素の差 %s（線 20 画素以上が 2 瞬間）" % ("✅" if on else "❌", q, n_on, len(mom), "✅" if drawn else "❌", "・".join(map(str, edge)) or "測れない"))
    bad = 0
    found = []
    for (sname, label), (n, f, k) in sorted(A.items()):
        rb = B.get((sname, label))
        for nm, a in (("近い", n), ("遠い光", f)):
            need = 2 if k >= 2 else 1
            m = a >= need
            cut, ref_n = 0, -1
            if rb is not None:
                q = grow((rb[0] >= 1) | (rb[1] >= 1), 3)
                cut = int((m & q).sum())
                ref_n = int(((rb[0] if nm == "近い" else rb[1]) >= need).sum())
                m = m & ~q
            bl = blobs(m, S.MIN_BLOB)
            bad += len(bl)
            found += [(label, x, y) for (x, y, _) in bl]
            print("  %s %s %s: 居座る %d 画素（相手のラン = %d・引いた %d）→ 相手のランに無い塊 %d%s" % ("✅" if not bl else "❌", S.LABEL.get(label, label), nm, int((a >= need).sum()), ref_n, cut, len(bl),
                  (" = " + " / ".join("(%d, %d) %d 画素" % b for b in sorted(bl, key=lambda q: -q[2])[:8])) if bl else ""))
    for sname in snames:
        g = glow.get(sname, -1)
        print("  陽性の対照（枠の外の「使える光」の 有り − 無し）: %s" % ("居座る %d 画素 = 道具が拾えた" % g if g > 0 else "🔸 %d 画素 = この役の枚では対照にならない（--neg の四角で見る）" % g))
    if neg:   # 3 つの四角を、それぞれの群で、場所つきで見つけたか（ほかの塊は無い事）
        want = {("U51", BAD[0][0] + 4, BAD[0][1] + 2), ("TXT", BAD[1][0] + 4, BAD[1][1] + 2), ("CNT", BAD[2][0] + 4, BAD[2][1] + 2)}
        hit = {(l, x, y) for (l, x, y) in found}
        ok = all(any(l == wl and abs(x - wx) <= 3 and abs(y - wy) <= 3 for (l, x, y) in hit) for (wl, wx, wy) in want) and len(hit) == 3
    else:
        ok = bad == 0
    ok = ok and wit == 0
    print("[BLEED-VS-REF] %s %s ｜ 相手のランに無い塊 %d ｜ 証人の欠け %d" % ("✅" if ok else "❌", "陰性対照（足した四角 3 つを名指しで見つけ、ほかは 0）" if neg else "新しく足した はみ出し 0", bad, wit))
    return 0 if ok else 1


sys.exit(main())
