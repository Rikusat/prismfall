# -*- coding: utf-8 -*-
"""xgear_ui_bleed_screen.py — 「はみ出しと要らない光」の監査の画面の段（Ric 2026-11-25）。呼ぶ口 = tools/ui/xgear_ui_bleed.py --screen <dir> [--expect-bad U88]

入力 = 時間を止めた同じランの枚（xgear.CCShotPair 7）と、同じランのログ（<dir>/ue.log の [CC-HUD-RECT]）:
  au_all_<瞬間>.png  全部を描いた / au_h<k>_<瞬間>.png  部品の群 k を隠した / au_g0・au_g1  スキルの枠の外の「使える光」無し・有り / au_c・au_c2  HUD なし 2 枚
測る物（瞬間ごと・群ごと）:
  その群が画面へ描いた画素 = |全部 − 隠した| > DIFF。決めた形 = 記録の箱に置いた部品の芯（不透明度 ≥ 0.5〔U72・U73 は 0.2〕）+ GROW_S 画素（スキルの枠 = 枠の外の輪郭の内側全部・窓の中の印 = 窓の箱）。
  はみ出し = 決めた形の外に在る差の画素の数と最大の差。証人 = 決めた形の内の差の画素（0 = 描かれていない = 通さない）。床 = HUD なし 2 枚の差の画素。
  「使える光」= |有り − 無し| の画素のうち、スキルの枠の決めた形の外に在る数（= 枠の外へ描く光の量）。
"""
import glob
import os
import re
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import xgear_ui_bleed as B

DIFF = 10        # 差と数える大きさ（0〜255・色の差の最大）
GROW_S = 3       # 画面の段の決めた形 = 芯 + この画素（描く位置の端数と補間の分）
TOL = 0          # 許すはみ出しの画素（0 = 1 画素も許さない）
BAND = 24        # はみ出しを数える帯 = 決めた形の外の、この画素までの近く。🔴 時間を止めても世界は少し揺れる（TAA・粒 = HUD なし 2 枚の差が 0 でない）
                 #   = 部品から離れた所の差は世界の揺れ（別に数えて出す）。帯の中の床 = HUD なし 2 枚の差を同じ帯で数える
GROUPS = [(0, "U81", ("U81",)), (1, "U83", ("U83",)), (2, "U84", ("U84",)), (3, "U85", ("U85",)), (4, "U86", ("U86",)), (5, "U87", ("U87",)), (6, "U88", ("U88",)),
          (7, "U89", ("U89", "DISC89")), (8, "U51", ("U51",)), (9, "U72/U73", ("U72", "U73")), (10, "窓の中の印", ("WIN85", "WIN86", "TAB86"))]
RECT_RE = re.compile(r"\[CC-HUD-RECT\] (\S+) id=(\S+) kind=(\S+) x=(-?[\d.]+) y=(-?[\d.]+) w=(-?[\d.]+) h=(-?[\d.]+)")


def rgb(p):
    return np.asarray(Image.open(p).convert("RGB")).astype(np.int16)


def dmax(a, b):
    return np.abs(a - b).max(axis=2)


def grow(m, n):
    """形を n 画素広げる（四角の広げ）。🔴 PIL の MaxFilter は窓が大きいと遅い（窓 55 で 1 回 10 秒ほど = 1 本の読みが 6 分を越えた）= 窓 3 を n 回（同じ結果）"""
    if n <= 0:
        return m
    im = Image.fromarray(np.where(m, 255, 0).astype(np.uint8), "L")
    for _ in range(n):
        im = im.filter(ImageFilter.MaxFilter(3))
    return np.asarray(im) > 0


def paste(mask, sub, x, y):
    H, W = mask.shape
    x, y = int(round(x)), int(round(y))
    h, w = sub.shape
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if x1 > x0 and y1 > y0:
        mask[y0:y1, x0:x1] |= sub[y0 - y:y1 - y, x0 - x:x1 - x]


def skill_shape(S):
    """スキルの枠の決めた形 = 枠の絵（一辺 S に置く）の外の輪郭の内側全部（枠 + 穴 = 絵と暗い板はここに描く）"""
    t = B.resize(B.load("T_CC_U51"), S, S)
    solid = t[..., 3] >= B.CORE
    h, w = solid.shape
    m = np.zeros((h + 2, w + 2), np.uint8)
    m[1:-1, 1:-1] = np.where(solid, 255, 0)
    mi = Image.fromarray(m, "L").copy()
    ImageDraw.floodfill(mi, (0, 0), 128)
    return np.asarray(mi)[1:-1, 1:-1] != 128


def shape_of(rows, shape_hw):
    """記録の箱の行（id, kind, x, y, w, h）の並び → 決めた形（芯のまま・広げる前）"""
    m = np.zeros(shape_hw, bool)
    for uid, kind, x, y, w, h in rows:
        if kind == "blur":
            continue
        if kind == "win":
            if uid == "DISC89":      # 円
                yy, xx = np.mgrid[0:int(np.ceil(h)) + 1, 0:int(np.ceil(w)) + 1]
                paste(m, np.hypot(xx - w / 2.0, yy - h / 2.0) <= w / 2.0, x, y)
            else:
                paste(m, np.ones((int(np.ceil(h)) + 1, int(np.ceil(w)) + 1), bool), x, y)
        elif kind == "skill":
            paste(m, skill_shape(w), x, y)
        else:
            img, ox, oy = B.render_part(uid, w, h)
            core, _ = B.core_mask(img, 0, B.core_thr(uid))
            paste(m, core, x - ox, y - oy)
    return m


def run(d, selftest=False, expect_bad=None):
    logp = os.path.join(d, "ue.log")
    rects = {}
    for ln in open(logp, encoding="utf-8", errors="replace"):
        mm = RECT_RE.search(ln)
        if mm:
            rects.setdefault(mm.group(1), []).append((mm.group(2), mm.group(3)) + tuple(float(mm.group(i)) for i in range(4, 8)))
    # 🔴 陰性対照の枚は名前の頭に NEG_ を付ける（監査役 2026-11-25 = 置き場から出すと陽性の枚と見分けられない）= 撮るリグ（run_glass.sh）が xgear.CCHudAuditBad の入ったランの枚を付け替える
    pre = "NEG_" if glob.glob(os.path.join(d, "NEG_au_all_*.png")) else ""
    P = lambda nm: os.path.join(d, pre + nm)   # noqa: E731
    alls = sorted(g for g in glob.glob(P("au_all_*.png")) if not os.path.basename(g).startswith(pre + "au_all2_"))
    if not alls:
        print("[UI-BLEED] ❌ 枚が無い（au_all_*.png）: %s" % d)
        return 1
    tot = {g[1]: [0, 0, 0, 0, 0, 0] for g in GROUPS}   # 群 → [瞬間の数, 内の画素, 帯の中の外の画素, その最大の差, 帯より遠い差の画素（世界の揺れ）, 帯の中の床]
    glow = [0, 0, 0]                                 # 使える光: [瞬間の数, 枠の外の差の画素, 最大の差]
    # 🔴 判定 = 居座る画素: 本物のはみ出しは、部品が同じ所に在る限り毎回同じ画素に出る。世界の揺れ（粒・弾・TAA）は瞬間ごとに別の画素に出る
    #    = 群ごとに「外の差の画素」を瞬間をまたいで重ね、2 つ以上の瞬間で同じ画素に出た物だけを はみ出し と数える。合計（揺れ込み）も並べて出す
    stay = {g[1]: None for g in GROUPS}
    floor_px = 0
    nbad_rows = 0
    for pa in alls:
        name = os.path.basename(pa)[len(pre + "au_all_"):-4]
        A = rgb(pa)
        rows = rects.get("au_all_" + name, [])
        pc, pc2 = P("au_c_%s.png" % name), P("au_c2_%s.png" % name)
        FL = (dmax(rgb(pc), rgb(pc2)) > DIFF) if os.path.exists(pc) and os.path.exists(pc2) else None
        fl = int(FL.sum()) if FL is not None else -1
        floor_px = max(floor_px, fl)
        line = []
        # 🔴 全部の部品の決めた形の和 = 隣の板のぼかしが、この板の光を拾って変わる所（隣の板の内）は「はみ出し」に数えない（どの形の外でもない）
        union = grow(shape_of([r for r in rows if r[1] != "blur"], A.shape[:2]), GROW_S)
        pa2 = P("au_all2_%s.png" % name)
        A2 = rgb(pa2) if os.path.exists(pa2) else None
        for bit, label, ids in GROUPS:
            ph = P("au_h%d_%s.png" % (bit, name))
            mine = [r for r in rows if r[0] in ids]
            if not os.path.exists(ph) or not mine:
                continue
            Hk = rgb(ph)
            dk = dmax(A, Hk)
            if A2 is not None:
                dk = np.minimum(dk, dmax(A2, Hk))   # 全部を描いた 2 枚（前と後）のどちらとも違う画素だけ = 世界の揺れを落とす
            foot = dk > DIFF
            core = shape_of(mine, foot.shape)
            shp = grow(core, GROW_S)
            # 🔴 窓の中の印（群 10）= 窓から出て板の上に乗る形も はみ出し = ほかの部品の形の内を除かない（監査役 2026-11-25: 除くと板の内は数えられない）
            band = grow(core, GROW_S + BAND) & ~shp & (~union if bit != 10 else True)
            inside, outside, far = int((foot & shp).sum()), int((foot & band).sum()), int((foot & ~shp & ~band).sum())
            omax = int(dk[foot & band].max()) if outside else 0
            flb = int((FL & band).sum()) if FL is not None else -1
            t = tot[label]
            t[0] += 1; t[1] += inside; t[2] += outside; t[3] = max(t[3], omax); t[4] += far; t[5] += max(0, flb)
            om = (foot & band).astype(np.uint8)
            stay[label] = om if stay[label] is None else stay[label] + om
            if outside > TOL or inside == 0:
                line.append("%s 外 %d（最大 %d）" % (label, outside, omax))
        # 使える光（スキルの枠の外へ描く層）
        g0, g1 = P("au_g0_%s.png" % name), P("au_g1_%s.png" % name)
        sk = [r for r in rows if r[0] == "U51"]
        if os.path.exists(g0) and os.path.exists(g1) and sk:
            dd = dmax(rgb(g1), rgb(g0))
            cs = shape_of(sk, dd.shape)
            out = (dd > DIFF) & grow(cs, GROW_S + BAND) & ~grow(cs, GROW_S) & ~union
            glow[0] += 1; glow[1] += int(out.sum()); glow[2] = max(glow[2], int(dd[out].max()) if out.any() else 0)
        print("  %s: 部品の箱 %d 行・床（HUD なし 2 枚の差）%d 画素%s" % (name, len(rows), fl, (" ｜ この瞬間の外の差 = " + " / ".join(line)) if line else ""))
    print("群ごと（%d 瞬間の合計・差 > %d / 255・決めた形 = 芯 + %d 画素）:" % (len(alls), DIFF, GROW_S))
    bad = []
    for bit, label, ids in GROUPS:
        n, ins, out, omax, far, flb = tot[label]
        if n == 0:
            print("  — %s: この枚の中に描かれていない（箱の記録 0 行）= 測っていない" % label)
            continue
        # 🔴 下限 = 2 瞬間（監査役 2026-11-25: 「半分以上」だと、状態で出る はみ出し〔使える枠だけの光 = 直す前の U51 は 6 瞬間のうち 3 つ〕が 2 瞬間のとき通っていた）
        need = 2 if n >= 2 else 1
        st = int((stay[label] >= need).sum()) if stay[label] is not None else 0
        ok = st <= TOL and ins > 0
        if not ok:
            bad.append(label)
        print("  %s %s: 描いた瞬間 %d ｜ 決めた形の内 %d 画素（証人）｜ 🔴 居座る はみ出し（%d 瞬間以上で同じ画素）%d 画素 ｜ 外の差の合計（揺れ込み・帯 %d 画素）%d 画素（最大の差 %d / 255）・同じ帯の床 %d・帯より遠い差 %d"
              % ("✅" if ok else "❌", label, n, ins, need, st, BAND, out, omax, flb, far))
    if glow[0]:
        print("  スキルの枠の外の「使える光」（xgear.CCHudSkillGlow 1 − 0・%d 瞬間）: 枠の決めた形の外に %d 画素（最大の差 %d / 255）= %s"
              % (glow[0], glow[1], glow[2], "枠の外へ描く層が在る" if glow[1] > 0 else "枠の外へ描く物は無い"))
    measured = sum(1 for g in GROUPS if tot[g[1]][0] > 0)
    if measured == 0:
        print("[UI-BLEED] ❌ 測れた群が 0（0 件を通さない）")
        return 1
    if expect_bad:
        hit = expect_bad in bad
        print("[UI-BLEED] 陰性対照（NEG）: %s を名指しで落とすはず → %s ｜ 落ちた群 = %s" % (expect_bad, "✅ 落とした" if hit else "❌ 落とさなかった", " ".join(bad) or "なし"))
        return 0 if hit else 1
    print("[UI-BLEED] 画面の段: 測った群 %d ｜ ❌ %d %s ｜ 床 %d 画素" % (measured, len(bad), " ".join(bad), floor_px))
    return 1 if bad else 0
