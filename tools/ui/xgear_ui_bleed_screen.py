# -*- coding: utf-8 -*-
"""xgear_ui_bleed_screen.py — 「はみ出しと要らない光」の監査の画面の段（Ric 2026-11-25）。呼ぶ口 = tools/ui/xgear_ui_bleed.py --screen <dir> [--expect-bad U88:near,U81:far,TXT:near]

入力 = 時間を止めた同じランの枚（xgear.CCShotPair 7 / 9）と、同じランのログ（<dir>/ue.log の [CC-HUD-RECT]）:
  au_all_<瞬間>.png 全部 / au_all2_<瞬間>.png 全部の 2 枚目 / au_h<k>_<瞬間>.png 群 k を隠した / au_g0・au_g1 スキルの枠の外の「使える光」無し・有り / au_c・au_c2 HUD なし 2 枚
  瞬間 = 試合の中（m_*・s_*・e_*）と導線の画面（r_title・r_setup・r_settings・r_role・r_result = xgear.CCShotMenus）。導線の画面は 1 枚ずつ判定する（世界は止めた絵か暗い幕の下 = 揺れが小さい）
群 = 0〜10 部品（U81 … U72/U73・窓の中の印）/ 11 字（板の中）/ 12 中身（板の中の棒・線・弧・印）。11・12 の決めた形 = 板の和（部品・ガラスの板・入れ物の箱）
測る物（瞬間ごと・群ごと）:
  その群が描いた画素 = min(|全部 − 隠した|, |全部 2 − 隠した|) > DIFF（全部を描いた 2 枚のどちらとも違う画素 = 世界の揺れを落とす）
    隠した枚の 2 枚目（au_hh<k>）が在れば、1 枚目と 2 枚目の両方で違う画素だけ（世界の 1 フレームのちらつきを落とす）
    不安定な画素（HUD の状態が同じ枚 = 待ちの最後・全部・全部 2 どうしで値が揺れる = 世界が動いている所）は数えない（数は出す）。
    1 枚だけの画面は、その群を描いている全部の枚（ほかの群を隠した枚）も不安定の参照にする
  近い はみ出し = 決めた形（芯 + GROW_S）の外・形から BAND 画素までの帯（ほかの板のぼかしの箱と、部品の群 0〜9 ではほかの板の決めた形を除く = 隠した板の光を拾って変わる所）
  遠い光 = 帯の外・形から FAR 画素まで・その群を描くと明るくなる画素（光 = 足される明るさ）
  判定 = 居座る画素（2 つ以上の瞬間で同じ画素 = 世界の揺れは瞬間ごとに別の画素）のうち、4 画素以上の塊か 3 瞬間以上の点 / 導線の画面 = 1 枚で判定（塊の決まりは同じ）。
  証人 = 決めた形の内の差の画素（0 = 描かれていない = 通さない）
入れ物の箱の確かめ（ログの記録だけ）: 字の行（cont = C<n>）の幅 = 測った幅が入れ物の箱の左右の内か（❌）・字の墨の高さの見積もりが上下の内か（⚠ = 見積もり）
"""
import glob
import os
import re
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import xgear_ui_bleed as B

DIFF = 10        # 差と数える大きさ（0〜255・色の差の最大）
GROW_S = 3       # 決めた形 = 芯 + この画素（描く位置の端数と補間の分）
TOL = 0          # 許すはみ出しの画素（0 = 1 画素も許さない）
BAND = 24        # 近い はみ出しを数える帯（決めた形の外のこの画素まで）
FAR = 120        # 遠い光を数える帯（帯の外・決めた形からこの画素まで）
MIN_BLOB = 4     # 🔴 居座る画素の塊の下限（8 近傍）。はみ出しは縁に沿って塊になる / 世界のちらつき（粒・弾・TAA）が別の瞬間に偶然同じ画素に出た物は 1〜2 画素の孤立した点
                 #   = 塊が MIN_BLOB 未満で 3 瞬間に満たない点は数えない（孤立した点の数は別に出す）。g7_match2（2026-11-25）: 試合の中の床（HUD なし 2 枚の差）が 2211 画素の瞬間で、
                 #   板から 19 px 離れた世界の中に 1〜2 画素の点が 2 瞬間で重なった（U85・U89）
GROUPS = [(0, "U81", ("U81",)), (1, "U83", ("U83",)), (2, "U84", ("U84",)), (3, "U85", ("U85",)), (4, "U86", ("U86",)), (5, "U87", ("U87",)), (6, "U88", ("U88",)),
          (7, "U89", ("U89", "DISC89")), (8, "U51", ("U51",)), (9, "U72/U73", ("U72", "U73")), (10, "窓の中の印", ("WIN85", "WIN86", "TAB86")),
          (11, "TXT", None), (12, "CNT", None)]
LABEL = {"TXT": "字（板の中）", "CNT": "中身（板の中の棒・線・弧・印）"}
ROW_RE = re.compile(r"\[CC-HUD-RECT\] (\S+) id=(\S+) kind=(\S+) x=(-?[\d.]+) y=(-?[\d.]+) w=(-?[\d.]+) h=(-?[\d.]+)(.*)$")


def rgb(p):
    return np.asarray(Image.open(p).convert("RGB")).astype(np.int16)


def dmax(a, b):
    return np.abs(a - b).max(axis=2)


def lum(a):
    return a[..., 0] * 0.30 + a[..., 1] * 0.55 + a[..., 2] * 0.15


def grow(m, n):
    """形を n 画素広げる（四角の広げ）。🔴 PIL の MaxFilter は窓が大きいと遅い = 窓 3 を n 回（同じ結果）"""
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


def box_mask(shape_hw, x, y, w, h):
    m = np.zeros(shape_hw, bool)
    paste(m, np.ones((max(1, int(np.ceil(h)) + 1), max(1, int(np.ceil(w)) + 1)), bool), x, y)
    return m


_SKILL = {}


def skill_shape(S):
    """スキルの枠の決めた形 = 枠の絵（一辺 S に置く）の外の輪郭の内側全部（枠 + 穴 = 絵と暗い板はここに描く）"""
    k = round(S, 2)
    if k not in _SKILL:
        t = B.resize(B.load("T_CC_U51"), S, S)
        solid = t[..., 3] >= B.CORE
        h, w = solid.shape
        m = np.zeros((h + 2, w + 2), np.uint8)
        m[1:-1, 1:-1] = np.where(solid, 255, 0)
        mi = Image.fromarray(m, "L").copy()
        ImageDraw.floodfill(mi, (0, 0), 128)
        _SKILL[k] = np.asarray(mi)[1:-1, 1:-1] != 128
    return _SKILL[k]


_PART = {}


def shape_of(rows, shape_hw):
    """記録の箱の行 → 決めた形（芯のまま・広げる前）。blur・text の行は形にしない"""
    m = np.zeros(shape_hw, bool)
    for r in rows:
        uid, kind, x, y, w, h = r["id"], r["kind"], r["x"], r["y"], r["w"], r["h"]
        if kind in ("blur", "text") or w <= 0 or h <= 0:
            continue
        if kind == "win" and uid == "DISC89":      # 円
            yy, xx = np.mgrid[0:int(np.ceil(h)) + 1, 0:int(np.ceil(w)) + 1]
            paste(m, np.hypot(xx - w / 2.0, yy - h / 2.0) <= w / 2.0, x, y)
        elif kind in ("win", "glass", "cont"):
            paste(m, np.ones((int(np.ceil(h)) + 1, int(np.ceil(w)) + 1), bool), x, y)
        elif kind == "skill":
            paste(m, skill_shape(w), x, y)
        elif kind not in ("img", "five"):
            continue   # 形でない記録（mark = 診断の印 など）
        else:
            key = (uid, round(w, 2), round(h, 2))
            if key not in _PART:
                img, ox, oy = B.render_part(uid, w, h)
                core, _ = B.core_mask(img, 0, B.core_thr(uid))
                _PART[key] = (core, ox, oy)
            core, ox, oy = _PART[key]
            paste(m, core, x - ox, y - oy)
    return m


def blob_sizes(mask):
    """8 近傍の塊の大きさ（画素 → その塊の画素の数）。居座る画素は少ない = 点の集合で数える"""
    pts = set(zip(*[a.tolist() for a in np.where(mask)]))
    size = {}
    for p in pts:
        if p in size:
            continue
        stack, mem = [p], [p]
        size[p] = 0
        while stack:
            y, x = stack.pop()
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    q = (y + dy, x + dx)
                    if q in pts and q not in size:
                        size[q] = 0
                        stack.append(q)
                        mem.append(q)
        for q in mem:
            size[q] = len(mem)
    return size


def stay_count(acc, n):
    """居座る画素 = n 瞬間のうち 2 瞬間以上（1 枚だけなら 1）で同じ画素 → (数える画素, 孤立した点の画素)。
    数える = 塊が MIN_BLOB 以上 か 3 瞬間以上で同じ画素（3 つ重なる偶然は無い物として扱う）"""
    if acc is None:
        return 0, 0
    need = 2 if n >= 2 else 1
    m = acc >= need
    if not m.any():
        return 0, 0
    keep = iso = 0
    for (y, x), sz in blob_sizes(m).items():
        if sz >= MIN_BLOB or (n >= 3 and acc[y, x] >= 3):
            keep += 1
        else:
            iso += 1
    return keep, iso


def parse_rows(logp):
    rects = {}
    for ln in open(logp, encoding="utf-8", errors="replace"):
        mm = ROW_RE.search(ln)
        if not mm:
            continue
        r = {"id": mm.group(2), "kind": mm.group(3), "x": float(mm.group(4)), "y": float(mm.group(5)), "w": float(mm.group(6)), "h": float(mm.group(7))}
        rest = mm.group(8)
        for k in ("cont", "face", "s"):
            m2 = re.search(r"\b%s=(\S+)" % k, rest)
            if m2:
                r[k] = m2.group(1)
        rects.setdefault(mm.group(1), []).append(r)
    return rects


def text_fit(rows):
    """入れ物の箱の確かめ: 字の行（cont = C<n>）が入れ物の箱の内か。返り = (確かめた字の数, 左右の ❌ の並び, 上下の ⚠ の並び)"""
    conts = {r["id"]: r for r in rows if r["kind"] == "cont"}
    n, bad_h, warn_v = 0, [], []
    for r in rows:
        if r["kind"] != "text" or r.get("cont", "-") in ("-", None) or r.get("cont") not in conts:
            continue
        c = conts[r["cont"]]
        n += 1
        x0, x1 = r["x"], r["x"] + r["w"]
        over_l, over_r = (c["x"] - 1.0) - x0, x1 - (c["x"] + c["w"] + 1.0)   # 🔴 余裕 1 画素は外へ（前 = 内へ = 箱の縁ちょうどから始まる字を ❌ にしていた・g7_lose）
        if over_l > 0 or over_r > 0:
            bad_h.append("%s（入れ物 %s・左 %+.1f / 右 %+.1f px）" % (r.get("s", "?").replace("_", " "), r["cont"], max(0.0, over_l), max(0.0, over_r)))
        jp = any(ord(ch) > 0x2FFF for ch in r.get("s", ""))
        top, bot = r["y"] + r["h"] * (0.17 if jp else 0.26), r["y"] + r["h"] * (1.10 if jp else 1.00)   # 字の墨の上下の見積もり（書体 A にそろえた後・日本語は広く）
        ov_t, ov_b = (c["y"] - 1.0) - top, bot - (c["y"] + c["h"] + 1.0)
        if ov_t > 0 or ov_b > 0:
            warn_v.append("%s（入れ物 %s・上 %+.1f / 下 %+.1f px）" % (r.get("s", "?").replace("_", " "), r["cont"], max(0.0, ov_t), max(0.0, ov_b)))
    return n, bad_h, warn_v


INSIDE = {}   # RI1 段 2b: 直前の run の証人（集め方, 群）→ 形の内に描いた画素の数（測っていない群 = 入れない）
GLOW = {}     # RI1 段 2b: 直前の run の陽性の対照（集め方）→ 居座る画素の数
STAY = {}   # 🔴 RI1 段 2b: 直前の run の 居座る画素の元（集め方, 群）→（近い の数の絵, 遠い の数の絵, 瞬間の数）= 比べる相手のランとの差を取る台本（tools/look/beta/ri1/scripts/bleed_vs_ref.py）が読む


def run(d, selftest=False, expect_bad=None, per_moment=False):
    logp = os.path.join(d, "ue.log")
    rects = parse_rows(logp)
    # 🔴 陰性対照の枚は名前の頭に NEG_（撮るリグ run_glass.sh が xgear.CCHudAuditBad の入ったランの枚を付け替える）
    pre = "NEG_" if glob.glob(os.path.join(d, "NEG_au_all_*.png")) else ""
    P = lambda nm: os.path.join(d, pre + nm)   # noqa: E731
    alls = sorted(g for g in glob.glob(P("au_all_*.png")) if not os.path.basename(g).startswith(pre + "au_all2_"))
    if not alls:
        print("[UI-BLEED] ❌ 枚が無い（au_all_*.png）: %s" % d)
        return 1
    # 集め方: 試合の中の瞬間は 1 つに集める（居座る画素 = 2 瞬間以上）/ 導線の画面は 1 枚ずつ
    sets = {}
    for pa in alls:
        name = os.path.basename(pa)[len(pre + "au_all_"):-4]
        # --per-moment = 試合の中の瞬間も 1 枚ずつ判定（1 枚の画面の決まりの陰性対照に使う）
        sets.setdefault(name if (name.startswith("r_") or per_moment) else "試合の中", []).append(name)
    verdict_bad = []   # (集め方, 群, 近い / 遠い)
    n_hh = [0]         # 隠した枚の 2 枚目を使った数
    unst_n = [0, 0]    # 不安定な画素で数えなかった 近い / 遠い の差の画素（全部の群 × 瞬間の合計）
    glow_tot = [0, 0]
    fit_tot = [0, 0, 0]
    floor_px = 0
    measured_any = 0
    for sname, names in sets.items():
        tot = {g[1]: [0, 0, 0, 0, 0, 0, 0] for g in GROUPS}   # 瞬間の数・内・近い外・近い最大の差・遠い光・帯の床・帯より遠い差
        stay_n = {g[1]: None for g in GROUPS}
        stay_f = {g[1]: None for g in GROUPS}
        glow_stay = None
        print("== %s（%d 枚）" % (sname, len(names)))
        for name in names:
            A = rgb(P("au_all_%s.png" % name))
            rows = rects.get("au_all_" + name, [])
            pc, pc2 = P("au_c_%s.png" % name), P("au_c2_%s.png" % name)
            FL = (dmax(rgb(pc), rgb(pc2)) > DIFF) if os.path.exists(pc) and os.path.exists(pc2) else None
            fl = int(FL.sum()) if FL is not None else -1
            floor_px = max(floor_px, fl)
            pa2 = P("au_all2_%s.png" % name)
            A2 = rgb(pa2) if os.path.exists(pa2) else None
            LA, LA2 = lum(A), (lum(A2) if A2 is not None else None)
            # 🔴 不安定な画素 = HUD の状態が同じ枚（待ちの最後 au_w2・全部・全部 2）どうしで値が揺れる画素 = 世界がその瞬間に動いている所（g7_match3 の m_020・s_2_endgame:
            #    地図の上 10 px の画素が 全部 / 全部 2 / 待ち で G 188 / 161 / 198 = 隠した枚の 2 枚目でも落とせない）= どの群のせいにもできない = 数えない（数は出す）
            pw2 = P("au_w2_%s.png" % name)
            refs = [A] + ([A2] if A2 is not None else []) + ([rgb(pw2)] if os.path.exists(pw2) else [])
            unstable = np.zeros(A.shape[:2], bool)
            for i in range(len(refs)):
                for j in range(i + 1, len(refs)):
                    unstable |= dmax(refs[i], refs[j]) > DIFF
            # 🔴 1 枚だけの画面（瞬間をまたげない）= その群を描いている全部の枚（ほかの群を隠した枚）も参照にする
            #    （g11_flow_d の引き分けのリザルト: 背景の世界のちらつきが、待ち・全部・全部 2 では偶然そろい、中身を隠した 2 枚とだけ違った = ほかの群を隠した枚では 16〜23 違っていた）
            other = {}
            if len(names) == 1:
                for gb, _, _ in GROUPS:
                    for pfx in ("au_h", "au_hh"):
                        px = P("%s%d_%s.png" % (pfx, gb, name))
                        if os.path.exists(px):
                            other[(pfx, gb)] = dmax(A, rgb(px)) > DIFF
            plates = [r for r in rows if r["kind"] not in ("blur", "text")]
            union = shape_of(plates, A.shape[:2])
            union_g = grow(union, GROW_S)
            blurs = [r for r in rows if r["kind"] == "blur"]
            line = []
            for bit, label, ids in GROUPS:
                ph = P("au_h%d_%s.png" % (bit, name))
                if not os.path.exists(ph):
                    continue
                if ids is None:
                    if label == "TXT" and not any(r["kind"] == "text" for r in rows):
                        continue
                    core = union
                else:
                    mine = [r for r in rows if r["id"] in ids]
                    if not mine:
                        continue
                    core = shape_of(mine, A.shape[:2])
                Hk = rgb(ph)
                dk = dmax(A, Hk)
                inc = LA - lum(Hk)
                if A2 is not None:
                    dk = np.minimum(dk, dmax(A2, Hk))
                    inc = np.minimum(inc, LA2 - lum(Hk))
                # 🔴 隠した枚の 2 枚目（au_hh<k>）が在れば、1 枚目と 2 枚目の両方で違う画素だけ（世界の 1 フレームのちらつきは 2 枚で同じ画素に出ない）
                phh = P("au_hh%d_%s.png" % (bit, name))
                if os.path.exists(phh):
                    Hh = rgb(phh)
                    dk2 = dmax(A, Hh)
                    inc2 = LA - lum(Hh)
                    if A2 is not None:
                        dk2 = np.minimum(dk2, dmax(A2, Hh))
                        inc2 = np.minimum(inc2, LA2 - lum(Hh))
                    dk = np.minimum(dk, dk2)
                    inc = np.minimum(inc, inc2)
                    n_hh[0] += 1
                foot = dk > DIFF
                shp = grow(core, GROW_S)
                # ほかの板のぼかしの箱（この群の形に触れない物）= 隠した板の光を拾って変わる所 = 数えない
                bex = np.zeros(A.shape[:2], bool)
                for r in blurs:
                    bm = box_mask(A.shape[:2], r["x"], r["y"], r["w"], r["h"])
                    if not (bm & shp).any():
                        bex |= bm
                # 🔴 部品の群（0〜9）= ほかの板の決めた形の内も数えない（前の版と同じ）: 隣の板のぼかしは箱の外の画素も読む（ぼかしの幅）= 板の縁が
                #    この板の光を拾って変わる（見え 6 の U83 の上の縁 = 隠した U81 の光）。窓の中の印（10）は板の上へ出る形も はみ出し = 除かない（監査役 2026-11-25）
                #    字と中身（11・12）は決めた形が板の和 = 除く物が無い
                if ids is not None and bit != 10:
                    bex = bex | union_g
                g_band = grow(core, GROW_S + BAND)
                band = g_band & ~shp & ~bex
                farz = grow(core, GROW_S + FAR) & ~g_band & ~bex
                unst = unstable
                if other:
                    unst = unstable.copy()
                    for (pfx, gb), m in other.items():
                        if gb != bit:
                            unst |= m
                unst_n[0] += int((foot & band & unst).sum()); unst_n[1] += int(((inc > DIFF) & farz & unst).sum())
                near = foot & band & ~unst
                farl = (inc > DIFF) & farz & ~unst
                inside = int((foot & shp).sum())
                if label == "CNT" and inside == 0 and not near.any() and not farl.any():
                    line.append("中身 = この画面では描かれていない（隠しても画素が変わらない = 測らない）")
                    continue
                t = tot[label]
                t[0] += 1; t[1] += inside; t[2] += int(near.sum()); t[3] = max(t[3], int(dk[near].max()) if near.any() else 0)
                t[4] += int(farl.sum()); t[5] += int((FL & band).sum()) if FL is not None else 0; t[6] += int((foot & ~g_band).sum())
                stay_n[label] = near.astype(np.uint8) if stay_n[label] is None else stay_n[label] + near
                stay_f[label] = farl.astype(np.uint8) if stay_f[label] is None else stay_f[label] + farl
                if near.any() or farl.any() or inside == 0:
                    line.append("%s 近い %d・遠い光 %d・内 %d" % (label, int(near.sum()), int(farl.sum()), inside))
            # 陽性の対照（毎回）: スキルの枠の外の「使える光」= 状態で出る光を道具が拾えるか（xgear.CCHudSkillGlow 1 − 0）
            g0, g1 = P("au_g0_%s.png" % name), P("au_g1_%s.png" % name)
            sk = [r for r in rows if r["id"] == "U51"]
            if os.path.exists(g0) and os.path.exists(g1) and sk:
                dd = dmax(rgb(g1), rgb(g0))
                cs = shape_of(sk, dd.shape)
                out = (dd > DIFF) & grow(cs, GROW_S + BAND) & ~grow(cs, GROW_S)
                glow_stay = out.astype(np.uint8) if glow_stay is None else glow_stay + out
            nf, bh, wv = text_fit(rows)
            fit_tot[0] += nf; fit_tot[1] += len(bh); fit_tot[2] += len(wv)
            print("  %s: 箱 %d 行・床（HUD なし 2 枚の差）%d 画素 ｜ 入れ物の字 %d・左右 ❌ %d・上下 ⚠ %d%s" % (
                name, len(rows), fl, nf, len(bh), len(wv), (" ｜ 差 = " + " / ".join(line)) if line else ""))
            for x in bh:
                print("     ❌ 左右: " + x)
            for x in wv:
                print("     ⚠ 上下（見積もり）: " + x)
        for bit, label, ids in GROUPS:
            n, ins, out, omax, farl, flb, far_any = tot[label]
            nm = LABEL.get(label, label)
            if n == 0:
                print("  — %s: 描かれていない（箱の記録 0 行）= 測っていない" % nm)
                continue
            measured_any += 1
            need = 2 if n >= 2 else 1
            STAY[(sname, label)] = (stay_n[label], stay_f[label], n)
            INSIDE[(sname, label)] = ins
            st, st_iso = stay_count(stay_n[label], n)
            sf, sf_iso = stay_count(stay_f[label], n)
            okn, okf = st <= TOL, sf <= TOL
            ok = okn and okf and ins > 0
            if not okn:
                verdict_bad.append((sname, label, "near"))
            if not okf:
                verdict_bad.append((sname, label, "far"))
            if ins == 0:
                verdict_bad.append((sname, label, "witness"))
            print("  %s %s: 瞬間 %d ｜ 内 %d 画素（証人）｜ 🔴 居座る 近い はみ出し（%d 瞬間以上・塊 %d 画素以上）%d 画素・遠い光（形から %d〜%d px）%d 画素 ｜ 孤立した点（数えない）近い %d・遠い %d ｜ 近い外の差の合計 %d（最大の差 %d）・帯の床 %d・帯より遠い差 %d"
                  % ("✅" if ok else "❌", nm, n, ins, need, MIN_BLOB, st, GROW_S + BAND, GROW_S + FAR, sf, st_iso, sf_iso, out, omax, flb, far_any))
        if glow_stay is not None:
            ng, _ = stay_count(glow_stay, len(names))
            glow_tot[0] += 1; glow_tot[1] += ng
            GLOW[sname] = ng
            print("  陽性の対照（状態で出る光 = スキルの枠の外の「使える光」・xgear.CCHudSkillGlow 1 − 0）: 居座る %d 画素 = %s" % (ng, "道具が拾えた" if ng > 0 else "⚠ 拾えていない（使える枠が無かった瞬間か = 対照にならない）"))
    print("入れ物の箱の確かめ（ログ）: 字 %d ｜ 左右 ❌ %d ｜ 上下 ⚠ %d（見積もり）" % tuple(fit_tot))
    print("隠した枚の 2 枚目（au_hh）を使った 群 × 瞬間: %d ｜ 不安定な画素（HUD の状態が同じ枚どうしで揺れる = 世界が動いている所）で数えなかった差: 近い %d・遠い %d 画素" % (n_hh[0], unst_n[0], unst_n[1]))
    if measured_any == 0:
        print("[UI-BLEED] ❌ 測れた群が 0（0 件を通さない）")
        return 1
    bad_txt = " ".join("%s/%s/%s" % (s, LABEL.get(g, g), k) for s, g, k in verdict_bad) or "なし"
    if expect_bad:
        want = [tuple(x.split(":")) if ":" in x else (x, "near") for x in expect_bad.split(",")]
        got = {(g, k) for s, g, k in verdict_bad}
        hits = [(g, k) in got for g, k in want]
        extra = [(s, g, k) for s, g, k in verdict_bad if (g, k) not in set(want)]
        ok = all(hits) and not extra
        print("[UI-BLEED] 陰性対照（NEG）: 落とすはず %s → %s ｜ 落ちた = %s ｜ 巻き込み = %s" % (
            ", ".join("%s:%s" % w for w in want), "✅ 全部を名指しで落とした" if all(hits) else "❌ 落とさなかった物がある",
            bad_txt, " ".join("%s/%s/%s" % e for e in extra) or "0"))
        return 0 if ok else 1
    print("[UI-BLEED] 画面の段: 集め方 %d（試合の中 + 導線の画面）・測った群の数 %d ｜ ❌ %d = %s ｜ 入れ物の字の左右 ❌ %d ｜ 床 %d 画素" % (
        len(sets), measured_any, len(verdict_bad), bad_txt, fit_tot[1], floor_px))
    return 1 if (verdict_bad or fit_tot[1]) else 0
