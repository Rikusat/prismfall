# -*- coding: utf-8 -*-
"""HUD4 の部品を UE に入れる形へ整える（xgear_ui_prep.py の run が呼ぶ・Ric 2026-12-14・docs/94 §2.15〜2.18）。

置き場 → 生成物（assets/ui/core_conquest/_game/・手で直さない）:
  hud4/parts|parts_red|masks|glints/XGEAR_HUD4_<名>[_red|_mask|_glint].png → T_CC_H4_<名>[_red|_mask|_glint]（大きさはそのまま・ミップなし）
     🔴 見本の棒の中身（ally_list4・ally_row・player_panel の青と緑の棒）を抜く = 中身はゲームが描く。抜いた箱と傾きを測ってヘッダへ
  hud4_logo/logo|logo_team|chip → T_CC_H4L_<役> / T_CC_H4LT_<役>_<色> / T_CC_H4C_<役>_<色>（400 → 256 四方・ミップあり）
  hud4_items/XGEAR_HUD4_item_<品>.png → T_CC_H4I_<品>（512 → 256 四方・ミップあり）
  hud4_store/text|frame|shell → T_CC_H4S_<名>（大きさはそのまま = 2 倍・ミップなし）
  hud4_respawn/plate|text|frame → T_CC_H4R_<名> / hud4_meeting/text → T_CC_H4M_<名>・hud4_meeting_cc/gen（CC が作った = 盤面の真上の絵・見出しの光・六角・矢印・ポインター）→ T_CC_H4MC_<名>・sticker/glyph → T_CC_H4MS_<名>（256 四方・ミップあり）
framed/ と ref/ は入れない（見本）。
"""
import io
import os

import numpy as np
from PIL import Image
from scipy import ndimage

HUD4_VER = "h4l"   # 🔴 HUD4i 直し ②: 節の丸の中に残る細い線を消す（clean_nodes）。前 = h4k   # 🔴 HUD4e: 部品 v3.3（味方の行の棒 2 本・尖った端の枠の内の縁）。前 = h4j   # 🔴 HUD4d: 部品 v3（棒なしの版・2 倍の版・復帰の輪の台の分け方 = v3 のひし形だけ）
ROLES = ("assault", "defender", "support", "operator", "jammer")
TEAMS = ("blue", "red")
ITEMS = ("condenser", "mega_condenser", "respawn_hourglass")
STICKERS = ("attack", "defend", "rally", "caution", "enemy", "ambush", "relic", "flank")   # 1〜8 の順（README）
BAR_PARTS = ("ally_list4", "ally_row", "player_panel")


# 🔴 HUD4i 直し ②（Ric 2026-12-17「節の丸の中は、すりガラスも線も無い」・HG_parts_audit.md #14）
#    部品 v3.3 の絵は、板の縁の 1 px の細い線（白 45 %）が節の丸の中に 24.75 %（α 63）で残っている（描く台本の消す塗りが 45 % の色のまま）。
#    ここで消す: 節の位置と大きさ = hud4/vertices の JSON（1 倍の座標）を、描く台本と同じ決まりで画素にそろえた値。
#      丸の線の内の縁より完全に内の画素 = α 0 / 内の縁にまたがる画素 = α を「丸の線だけの被り」まで下げる（丸の線そのものは触らない）。
#    丸の中に細い線の残りより濃い物（α > 0.27）が在れば止める（細い線でない物を消さない）。
_NODES = {}
NODE_STAT = {}   # id → (節の数, 消した画素, 消した α の最大 × 255)


def _wsnap(w):
    return 1.0 if w < 1.8 else (2.0 if w < 2.8 else (3.0 if w < 4.0 else float(round(w))))


def _nodes(base, core):
    if not _NODES:
        import json
        p = os.path.join(base, "hud4", "vertices", "XGEAR_HUD4_parts_v3_vertices.json")
        if os.path.exists(p):
            for e in json.load(io.open(p, encoding="utf-8")):
                _NODES[e["name"]] = [(np.floor(d["x"]) + 0.5, np.floor(d["y"]) + 0.5, float(d["r"]), _wsnap(d["w"])) for d in e["items"] if d.get("kind") == "N"]
        _NODES.setdefault("", [])
    return _NODES.get(core, [])


def _core_of(src):
    b = os.path.basename(src)[len("XGEAR_HUD4_"):-4]
    for suf in ("_nobar_red", "_nobar", "_red"):
        if b.endswith(suf):
            return b[:-len(suf)]
    return b


def clean_nodes(a, base, src, kx, uid):
    """節の丸の中の細い線の残りを消した絵を返す。a = (H, W, 4) 0〜1。板の形・照りには呼ばない"""
    nodes = _nodes(base, _core_of(src))
    if not nodes:
        return a
    a0 = a
    a = a.copy()
    H, W = a.shape[:2]
    n_px, a_max, SS = 0, 0.0, 8
    for (x, y, r, w) in nodes:
        cx, cy, ro, wi = x * kx, y * kx, r * kx, w * kx
        rin = ro - wi * 0.5
        x0, x1, y0, y1 = max(0, int(cx - ro - 2)), min(W, int(cx + ro + 3)), max(0, int(cy - ro - 2)), min(H, int(cy + ro + 3))
        yy, xx = np.mgrid[y0:y1, x0:x1]
        dc = np.hypot(xx + 0.5 - cx, yy + 0.5 - cy)
        # 丸の線の被り（8 × 8 の小さな点で数える）
        off = (np.arange(SS) + 0.5) / SS
        cov = np.zeros(dc.shape)
        for oy in off:
            for ox in off:
                d = np.hypot(xx + ox - cx, yy + oy - cy)
                cov += (np.abs(d - ro) <= wi * 0.5)
        cov /= float(SS * SS)
        al = a[y0:y1, x0:x1, 3]
        inside = (dc + 0.7072 <= rin)
        if inside.any() and float(al[inside].max()) > 0.27:
            # 丸の中に細い線の残り（24.75 %）より濃い物 = 選ばれた枠の光（描く台本が後から足すにじみ）。光は丸の中にも正しく入る = この部品は触らない
            NODE_STAT[uid] = (len(nodes), -1, int(round(float(al[inside].max()) * 255.0)))
            return a0
        edge = (cov > 0.0) & (cov < 1.0) & (dc < ro) & ~inside
        new = al.copy()
        new[inside] = 0.0
        # 内の縁にまたがる画素: 細い線の残りが乗っている所だけ下げる（残りの無い節で測った、台本の絵と被りの見積もりのずれ = −0.08〜+0.05 → +0.06 を越えた所だけ・+0.05 まで）
        edge &= (al - cov) > 0.06
        new[edge] = cov[edge] + 0.05
        ch = (al - new) > (0.5 / 255.0)
        n_px += int(ch.sum())
        if ch.any():
            a_max = max(a_max, float((al - new)[ch].max()))
        a[y0:y1, x0:x1, 3] = new
    NODE_STAT[uid] = (len(nodes), n_px, int(round(a_max * 255.0)))
    return a


def _sat(a):
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    mx = np.maximum(np.maximum(r, g), b)
    mn = np.minimum(np.minimum(r, g), b)
    return np.where(mx > 1e-3, (mx - mn) / np.maximum(mx, 1e-3), 0.0), mx


def cut_bars(a):
    """見本の棒（色の濃い横長の塊）を抜く。返り = (抜いた絵, 棒の一覧 [x0, y0, x1, y1, 傾き = 上の辺が右へずれる画素])"""
    sat, mx = _sat(a)
    col = (a[..., 3] > 0.25) & (sat > 0.40) & (mx > 0.30)
    lab, n = ndimage.label(col)
    bars = []
    cut = np.zeros(col.shape, bool)
    for i, sl in enumerate(ndimage.find_objects(lab), start=1):
        ys, xs = sl
        w, h = xs.stop - xs.start, ys.stop - ys.start
        if w >= 60 and h <= 26 and w >= 4 * h:
            m = lab[sl] == i
            # 傾き = 上の行の左の端 − 下の行の左の端（平行四辺形の上の辺が右へずれる）
            rows = [r for r in range(m.shape[0]) if m[r].any()]
            top, bot = rows[0], rows[-1]
            xl_t, xl_b = np.nonzero(m[top])[0].min(), np.nonzero(m[bot])[0].min()
            bars.append([int(xs.start), int(ys.start), int(xs.stop), int(ys.stop), int(xl_t - xl_b)])
            cut[sl] |= m
    if not bars:
        return a, []
    grow = ndimage.binary_dilation(cut, iterations=2)
    out = a.copy()
    # 抜く所 = 塊と、その 2 画素の縁の内の「色の付いた」画素（にじみ）だけ。白い枠の線（彩度の低い所）は残す
    edge = grow & ~cut & (sat > 0.25)
    out[..., 3] = np.where(cut | edge, 0.0, out[..., 3])
    bars.sort(key=lambda b: (b[1], b[0]))
    return out, bars


def diamonds(a, white=False, x_max=1.0, y_max=1.0, smin=14, smax=140):
    """ひし形の受け（線）の中心と半径の一覧 [cx, cy, r]（絵の画素）。white = 白い線（彩度の低い）から探す / でなければ色の付いた線"""
    sat, mx = _sat(a)
    al = a[..., 3]
    m = (al > 0.45) & ((sat < 0.25) if white else (sat > 0.35)) & (mx > 0.35)
    h, w = m.shape
    m[:, int(w * x_max):] = False
    m[int(h * y_max):, :] = False
    lab, n = ndimage.label(m, structure=np.ones((3, 3)))
    out = []
    for i, sl in enumerate(ndimage.find_objects(lab), start=1):
        ys, xs = sl
        bw, bh = xs.stop - xs.start, ys.stop - ys.start
        if smin <= bw <= smax and smin <= bh <= smax and abs(bw - bh) <= max(4, 0.18 * bw):
            sub = lab[sl] == i
            # ひし形 = 中心の画素が空いている（輪郭だけ）・4 つの頂点
            cy_, cx_ = sub.shape[0] // 2, sub.shape[1] // 2
            if sub[cy_ - 1:cy_ + 2, cx_ - 1:cx_ + 2].any():
                continue
            out.append([round(xs.start + bw * 0.5, 1), round(ys.start + bh * 0.5, 1), round((bw + bh) * 0.25, 1)])
    out.sort(key=lambda d: (d[1], d[0]))
    return out


def inner_hex(a, thr=0.16):
    """🔴 HUD4e: 尖った端の棒の枠（capture_bar・boost_gauge）の線の内の縁 = [左の先 x, 右の先 x, 上 y, 下 y, 上の行で先から入る画素 d]（画素の境の座標）。
    真ん中の列で上の線の下の端・下の線の上の端、行ごとに真ん中から左右へ最初の線の画素。斜めが 45°（1 行に 1 画素）でなければ止める"""
    al = a[..., 3]
    H, W = al.shape
    cx = W // 2
    ys = np.flatnonzero(al[:, cx] > thr)
    runs = np.split(ys, np.flatnonzero(np.diff(ys) > 1) + 1)
    if len(runs) < 2:
        raise ValueError("🔴 尖った端の枠: 真ん中の列に上と下の線が無い = %s" % [list(r) for r in runs])
    top, bot = int(runs[0][-1]) + 1, int(runs[-1][0])
    Ls, Rs = [], []
    for y in range(top, bot):
        r = al[y] > thr
        l, rr = cx, cx
        while l > 0 and not r[l]:
            l -= 1
        while rr < W - 1 and not r[rr]:
            rr += 1
        Ls.append(l + 1)
        Rs.append(rr)
    xL, xR = min(Ls), max(Rs)
    for i in range(1, len(Ls) // 2 - 1):
        if not (0 <= Ls[i - 1] - Ls[i] <= 1 and 0 <= Rs[i] - Rs[i - 1] <= 1):
            raise ValueError("🔴 尖った端の枠: 斜めが 45° でない（行 %d: 左 %d → %d・右 %d → %d）" % (top + i, Ls[i - 1], Ls[i], Rs[i - 1], Rs[i]))
    return [int(xL), int(xR), int(top), int(bot), int(Ls[0] - xL)]


def mask_box(a, thr=0.5):
    ys, xs = np.nonzero(a[..., 3] > thr)
    if len(xs) == 0:
        return [0, 0, 0, 0]
    return [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]


def chamfer(a, box, thr=0.5):
    """板の形の角の落とし（画素）= 4 隅で、箱の角から斜めに見て最初に不透明になるまでの距離の最大"""
    x0, y0, x1, y1 = box
    m = a[..., 3] > thr
    best = 0.0
    for (sx, sy, dx, dy) in ((x0, y0, 1, 1), (x1 - 1, y0, -1, 1), (x1 - 1, y1 - 1, -1, -1), (x0, y1 - 1, 1, -1)):
        k = 0
        while k < min(x1 - x0, y1 - y0) // 2 and not m[sy + dy * k, sx + dx * k]:
            k += 1
        best = max(best, k * 1.4142)
    return round(best, 1)


def mask_bands(a, K=3, margin=1, thr=0.5):
    """🔴 HUD4b 段 F4: 板の形の内に収まる横の帯（最大 K 本・[x0, y0, x1, y1] の画素）= 口 1 の板ごとのぼかしを形の外へ出さない。
    行ごとの最長の連なり [lo, hi) の共通（max lo・min hi）を、行を K 個までの塊に分けて面積が最大になるように選ぶ（飛ばす行も可）"""
    S = a[..., 3] > thr
    N = S.shape[0]
    lo = np.zeros(N, int)
    hi = np.zeros(N, int)
    for y in range(N):
        row = S[y]
        if not row.any():
            continue
        d = np.diff(np.concatenate([[0], row.astype(int), [0]]))
        st, en = np.flatnonzero(d == 1), np.flatnonzero(d == -1)
        j = int(np.argmax(en - st))
        lo[y], hi[y] = st[j], en[j]
    best = np.full((K + 1, N + 1), -1.0)
    best[0, :] = 0.0
    arg = {}
    for k in range(1, K + 1):
        for j in range(N + 1):
            b, bi = (best[k, j - 1], ('skip',)) if j > 0 else (-1.0, None)
            if best[k - 1, j] > b:
                b, bi = best[k - 1, j], ('fewer',)
            mx, mn = -10 ** 9, 10 ** 9
            for i in range(j - 1, -1, -1):
                mx, mn = max(mx, lo[i]), min(mn, hi[i])
                w = mn - mx
                if w <= 0:
                    break
                v = best[k - 1, i] + (j - i) * w
                if v > b:
                    b, bi = v, ('seg', i, mx, mn)
            best[k, j] = b
            arg[(k, j)] = bi
    out, k, j = [], K, N
    while k > 0 and j > 0:
        t = arg.get((k, j))
        if t is None:
            break
        if t[0] == 'skip':
            j -= 1
        elif t[0] == 'fewer':
            k -= 1
        else:
            i, x0, x1 = t[1], int(t[2]), int(t[3])
            if (j - i) > 2 * margin and (x1 - x0) > 2 * margin:
                out.append([x0 + margin, int(i) + margin, x1 - margin, int(j) - margin])
            j = i
            k -= 1
    return out[::-1]


def rr_sock(a, thr=0.5):
    """復帰の輪の上のひし形の台（角だけのひし形 = 線がつながらない）: 真ん中の列の上の頂点 → その下 60 画素の内で左右の線がいちばん離れる行 = 中心の高さ"""
    al = a[..., 3]
    h, w = al.shape
    cx = w // 2
    col = np.nonzero(al[:, cx] > thr)[0]
    if len(col) == 0:
        return []
    top = int(col[0])
    best = (0.0, top, 0.0)
    for y in range(top, min(h, top + 42)):   # 台の半径は 30 画素より小さい = 42 画素より下は輪の上の端
        xs = np.nonzero(al[y] > thr)[0]
        l, r = xs[xs < cx], xs[xs > cx]
        if len(l) and len(r):
            span = float(r.max() - l.min())
            if span > best[0]:
                best = (span, y, (l.min() + r.max()) * 0.5)
    if best[0] <= 0.0:
        return []
    return [[round(float(best[2]), 1), float(best[1]), round(best[0] * 0.5, 1)]]


def ring(a, thr=0.4):
    """輪の中心と半径（線の外接の箱から）"""
    b = mask_box(a, thr)
    return [round((b[0] + b[2]) * 0.5, 1), round((b[1] + b[3]) * 0.5, 1), round(min(b[2] - b[0], b[3] - b[1]) * 0.5, 1)]


def _src_rows(M, base):
    """（id, 置き場, 作り方）の一覧"""
    want = []
    d4 = os.path.join(base, "hud4")
    if os.path.isdir(os.path.join(d4, "parts")):
        for sub, suf in (("parts", ""), ("parts_red", ""), ("masks", ""), ("glints", "")):
            d = os.path.join(d4, sub)
            for fn in sorted(os.listdir(d)):
                if fn.startswith("XGEAR_HUD4_") and fn.endswith(".png"):
                    nm = fn[len("XGEAR_HUD4_"):-4]
                    want.append(("H4_" + nm, os.path.join(d, fn), "part"))
        for suf, sub, fn in (("", "parts", "XGEAR_HUD4_ally_row.png"), ("_red", "parts_red", "XGEAR_HUD4_ally_row_red.png"),
                             ("_mask", "masks", "XGEAR_HUD4_ally_row_mask.png"), ("_glint", "glints", "XGEAR_HUD4_ally_row_glint.png")):
            want.append(("H4_feed_row" + suf, os.path.join(d4, sub, fn), "feed"))   # 🔴 撃破の札の行の板（CC が味方の行から作る）
    dm = os.path.join(base, "hud4_motion_cc")   # 🔴 HUD4b 段 G: 動く HUD の CC の部品（すりガラスの板 = H4_<名>）
    if os.path.isdir(os.path.join(dm, "parts")):
        for sub in ("parts", "masks", "glints"):
            d = os.path.join(dm, sub)
            for fn in sorted(os.listdir(d)):
                if fn.startswith("XGEAR_HUD4_") and fn.endswith(".png"):
                    want.append(("H4_" + fn[len("XGEAR_HUD4_"):-4], os.path.join(d, fn), "part"))
    dl = os.path.join(base, "hud4_logo")
    if os.path.isdir(dl):
        for r in ROLES:
            want.append(("H4L_" + r, os.path.join(dl, "logo", "XGEAR_HUD4_role_logo_%s.png" % r), "sq256"))
            for t in TEAMS:
                want.append(("H4LT_%s_%s" % (r, t), os.path.join(dl, "logo_team", "XGEAR_HUD4_role_logo_%s_%s.png" % (r, t)), "sq256"))
                want.append(("H4C_%s_%s" % (r, t), os.path.join(dl, "chip", "XGEAR_HUD4_role_chip_%s_%s.png" % (r, t)), "sq256"))
    if os.path.isdir(os.path.join(d4, "parts")):
        # 🔴 得点の紋を左右の半分に割る（翼の真ん中だけを伸ばして HUD3 の得点の板の幅にそろえる = 5 つ割り）。M = 鏡（自チームが赤 = 左が赤の筋）
        for half in ("L", "R", "ML", "MR"):
            for suf, sub, fn in (("", "parts", "XGEAR_HUD4_score_emblem.png"), ("_mask", "masks", "XGEAR_HUD4_score_emblem_mask.png"), ("_glint", "glints", "XGEAR_HUD4_score_emblem_glint.png")):
                want.append(("H4_score_emblem_%s%s" % (half, suf), os.path.join(d4, sub, fn), "half" + half))
        # 🔴 復帰の輪を「輪」と「台（角だけのひし形）」に分ける = 台の線だけ倒した敵のチームの色で描く（docs/94 §2.16 の表「輪の上のひし形の台の線も同じ色」）
        for part in ("ring", "sock"):
            want.append(("H4_respawn_ring_%s" % part, os.path.join(d4, "parts", "XGEAR_HUD4_respawn_ring.png"), "rr" + part))
    di = os.path.join(base, "hud4_items")
    if os.path.isdir(di):
        for it in ITEMS:
            want.append(("H4I_" + it, os.path.join(di, "XGEAR_HUD4_item_%s.png" % it), "sq256"))
    dsf = os.path.join(base, "hud4_store", "frame")
    if os.path.isdir(dsf):
        # 🔴 段 B: 説明の欄の枠 = すりガラスの部品（線・板の形・照り）= HUD4 の番号へ（H4Part で描く・2 倍の絵）。H4S_ の写し（asis）は残す
        for suf, fn in (("", "XGEAR_HUD4_store_info_panel.png"), ("_mask", "XGEAR_HUD4_store_info_panel_mask.png"), ("_glint", "XGEAR_HUD4_store_info_panel_glint.png")):
            want.append(("H4_store_info_panel" + suf, os.path.join(dsf, fn), "part"))
    for grp, pre, subs in (("hud4_store", "H4S_", ("text", "frame", "shell")), ("hud4_respawn", "H4R_", ("plate", "text", "frame")), ("hud4_meeting", "H4M_", ("text",)), ("hud4_meeting_cc", "H4MC_", ("gen",)), ("hud4_motion_cc", "H4MO_", ("gen",)), ("hud4_map_cc", "H4MP_", ("gen",))):
        dg = os.path.join(base, grp)
        if not os.path.isdir(dg):
            continue
        for sub in subs:
            d = os.path.join(dg, sub)
            if not os.path.isdir(d):
                continue
            for fn in sorted(os.listdir(d)):
                if fn.startswith("XGEAR_HUD4_") and fn.endswith(".png"):
                    want.append((pre + fn[len("XGEAR_HUD4_"):-4], os.path.join(d, fn), "asis"))
    dm = os.path.join(base, "hud4_meeting", "sticker", "glyph")
    if os.path.isdir(dm):
        for s in STICKERS:
            want.append(("H4MS_" + s, os.path.join(dm, "XGEAR_HUD4_sticker_%s.png" % s), "sq256"))
    # 🔴 HUD4d（部品 v3・Ric 2026-12-16・docs/94 §2.22）: 2 倍の版（hud4/x2/ = 同じ物を 2 倍で描いた絵）= 同じ id + "_x2"。
    #    作り方は 1 倍と同じ（道具に書いた座標は 2 倍）・測り（棒・受け・穴・輪・板の形）は 1 倍だけ（ヘッダは 1 倍の数）。
    #    使い分け = ウィジェットが板ごとに「描く倍率（画面の画素 ÷ 1 倍の絵の画素）> xgear.CCHud4X2Above（既定 1）」なら _x2 を引く
    x2 = os.path.join(d4, "x2")
    if os.path.isdir(x2):
        add = []
        d4n = os.path.normpath(d4) + os.sep
        for (uid, src, how) in want:
            if uid.startswith("H4_") and os.path.normpath(src).startswith(d4n):
                s2 = os.path.join(x2, os.path.relpath(src, d4))
                if os.path.exists(s2):
                    add.append((uid + "_x2", s2, how + "@2"))
            elif uid.startswith("H4S_") and os.path.basename(os.path.dirname(src)) == "shell":
                s2 = os.path.join(x2, "store", os.path.basename(src))
                if os.path.exists(s2):
                    add.append((uid + "_x2", s2, "asis@2"))
        want += add
    return want


def _nobar(src):
    """🔴 HUD4d: 棒を描き込まない版（parts_nobar/XGEAR_HUD4_<名>_nobar[_red].png）。無い = None"""
    d, fn = os.path.split(src)
    base = fn[len("XGEAR_HUD4_"):-4]
    red = base.endswith("_red")
    core = base[:-4] if red else base
    if core not in BAR_PARTS:
        return None
    p = os.path.join(os.path.dirname(d), "parts_nobar", "XGEAR_HUD4_%s_nobar%s.png" % (core, "_red" if red else ""))
    return p if os.path.exists(p) else None


def hud4(olds, force, M):
    """M = xgear_ui_prep（道具の関数: to_f・bleed・save_png・sha・premul_resize・hole_box・OUT・ROOT・BASE）。返り = parts.json の行・印字する行"""
    want = _src_rows(M, M.BASE)
    if not want:
        return [], ["無い（assets/ui/core_conquest/hud4*/）= HUD3 のまま"]
    lack = [p for (_u, p, _k) in want if not os.path.exists(p)]
    if lack:
        raise ValueError("🔴 HUD4 の部品が欠けている（%d 枚）: %s" % (len(lack), " ".join(os.path.relpath(p, M.ROOT) for p in lack)))
    rows, n_new, n_keep, notes = [], 0, 0, []
    for (uid, src, how) in want:
        kx = 2 if how.endswith("@2") else 1   # 🔴 HUD4d: 2 倍の版 = 道具に書いた座標を 2 倍・測りはしない
        how = how[:-2] if kx == 2 else how
        nbp = _nobar(src) if how in ("part", "feed") and not uid.endswith(("_mask", "_glint", "_mask_x2", "_glint_x2")) else None
        hs = M.sha(src)[:16] if not nbp else (M.sha(src)[:8] + M.sha(nbp)[:8])   # 🔴 HUD4d: 棒なしの版も中身の印に入れる（どちらが変わっても作り直す）
        name = "T_CC_" + uid
        outp = os.path.join(M.OUT, name + ".png")
        o = olds.get(uid)
        if o and not force and o.get("src_sha") == hs and o.get("hver") == HUD4_VER and os.path.exists(outp) and M.sha(outp)[:16] == o["files"][0]["sha"]:
            if uid.endswith("_mask") and "mband" not in o:   # 🔴 HUD4b 段 F4: 前の行 = 書いた絵（同じ）から帯を測って足す（絵は書き直さない）
                o = dict(o)
                o["mband"] = mask_bands(M.to_f(Image.open(outp)))
            rows.append(o)
            n_keep += 1
            continue
        im = Image.open(src)
        if im.mode != "RGBA":
            raise ValueError("🔴 %s = 透過の PNG でない（%s）" % (os.path.basename(src), im.mode))
        a = M.to_f(im)
        b0 = uid[:-3] if uid.endswith("_x2") else uid
        do_nodes = uid.startswith("H4_") and not b0.endswith(("_mask", "_glint")) and how in ("part", "feed", "halfL", "halfR", "halfML", "halfMR")
        if do_nodes:
            a = clean_nodes(a, M.BASE, src, kx, uid)   # 🔴 HUD4i 直し ②
        meta = {"id": uid, "kind": "h4", "pot": how == "sq256", "hver": HUD4_VER, "src": os.path.relpath(src, M.ROOT).replace(os.sep, "/"), "src_sha": hs,
                "src_px": [int(a.shape[1]), int(a.shape[0])]}
        if nbp:
            meta["nobar"] = os.path.relpath(nbp, M.ROOT).replace(os.sep, "/")
        if kx == 2:
            meta["x2"] = True
        if how == "part" and kx == 2:
            # 🔴 HUD4d: 2 倍の版 = 絵だけ（棒なしの版が在れば棒なし）。測りは 1 倍の行が持つ
            if nbp:
                a = clean_nodes(M.to_f(Image.open(nbp)), M.BASE, nbp, kx, uid)   # 🔴 HUD4i 直し ②
            meta["box"] = M._alpha_box(a)
            img = a
        elif how == "part":
            base = uid[3:]
            is_red = base.endswith("_red")
            is_mask, is_glint = base.endswith("_mask"), base.endswith("_glint")
            core = base[:-4] if is_red else (base[:-5] if is_mask else (base[:-6] if is_glint else base))
            if core in BAR_PARTS and not is_mask and not is_glint:
                if nbp:
                    # 🔴 HUD4d（部品 v3）: 棒の箱 = 棒ありの絵で測る（UE が棒を描く所）・絵 = 棒なしの版（描き残しが無い = 前は棒を色で抜いた）
                    _cut, bars = cut_bars(a)
                    a = clean_nodes(M.to_f(Image.open(nbp)), M.BASE, nbp, kx, uid)   # 🔴 HUD4i 直し ②
                    notes.append("%s: 棒なしの版を使った（%s）・棒の箱は棒ありの絵で測った %d 本 = %s" % (uid, os.path.basename(nbp), len(bars), " ".join("[%d,%d,%d,%d 傾き %d]" % tuple(b) for b in bars)))
                else:
                    a, bars = cut_bars(a)
                    notes.append("%s: 見本の棒の中身を抜いた %d 本 = %s" % (uid, len(bars), " ".join("[%d,%d,%d,%d 傾き %d]" % tuple(b) for b in bars)))
                meta["bars"] = bars
            if is_mask:
                mb = mask_box(a)
                meta["mbox"] = mb
                meta["mch"] = chamfer(a, mb)
                meta["mband"] = mask_bands(a)   # 🔴 HUD4b 段 F4
            if not is_red and not is_mask and not is_glint:
                if core in ("ally_list4", "ally_row"):
                    meta["sock"] = diamonds(a, white=False, x_max=0.40)
                elif core == "player_panel":
                    meta["sock"] = diamonds(a, white=True, x_max=0.45, smin=40, smax=160)
                elif core == "respawn_ring":
                    meta["sock"] = diamonds(a, white=True, y_max=0.45, smin=20, smax=120) or rr_sock(a)
                    meta["ring"] = ring(a[int(a.shape[0] * 0.22):, :])
                    meta["ring"][1] += int(a.shape[0] * 0.22)
                elif core in ("ult_ring",):
                    meta["ring"] = ring(a)
                elif core in ("item_slot", "skill_slot", "capture_bar", "bar_track", "boost_gauge", "minimap_frame", "gather_strip", "keycap"):
                    hb = M.hole_box(a)
                    if hb:
                        meta["hole"] = hb
                    if core in ("capture_bar", "boost_gauge"):
                        meta["hex"] = inner_hex(a)   # 🔴 HUD4e: 中身を枠の内の形で切る元（穴の箱は節の丸の内まで含む = 中身の横の幅には使わない）
                        notes.append("%s: 尖った端の枠の線の内の縁 = 左の先 x %d・右の先 x %d・上 y %d・下 y %d・上の行の入り %d" % ((uid,) + tuple(meta["hex"])))
                if core == "currency_plate":
                    meta["sock"] = diamonds(a, white=True, x_max=0.25, smin=10, smax=60) or []
            meta["box"] = M._alpha_box(a)
            img = a
        elif how in ("rrring", "rrsock"):
            # 復帰の輪（164 × 216）: 台 = 中心 (82, 41)・頂点まで 28（測り）+ 線 3 のひし形の内で、輪の上の端（y 62）より上。輪 = その外
            #   🔴 HUD4d: v3 の台 = 中心 (82, 42)・頂点まで 28・輪の上の端 y 55.5（測り = scripts/h4d_inventory.py）= この座標の内に収まる / 2 倍の版 = 座標を 2 倍
            yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]
            k = float(kx)
            # 🔴 HUD4d（部品 v3）: v3 の輪の上の切れ目には小さな三角が無い（v2 には在った）・台のひし形の下の頂点は y 70 = 前の「y < 62 で切る + 切れ目の箱 66〜98 × 58〜78」は
            #    ひし形の下の先を箱で拾い、輪の端（67.9, 67.1）のかけらも台へ入れた → 台 = 中心 (82, 42) のひし形 |dx| + |dy| ≤ 31 だけ（輪の端までは 39 = 入らない）
            if kx == 1:
                sk = diamonds(a, white=True, y_max=0.45, smin=20, smax=120)
                if not sk or abs(sk[0][0] - 82.0) > 1.5 or abs(sk[0][1] - 42.0) > 1.5 or sk[0][2] + 1.5 > 31.0:
                    raise ValueError("🔴 復帰の輪の台が (82, 42)・頂点まで 27 に無い = %s（分ける座標を測り直す）" % sk)
            sock = (np.abs(xx - 82.0 * k) + np.abs(yy - 42.0 * k)) <= 31.0 * k   # 頂点まで 28（測り）+ 45° の線の太さ（L1 で 約 1.7）+ 縁
            a = a.copy()
            a[..., 3] = np.where(sock, a[..., 3], 0.0) if how == "rrsock" else np.where(sock, 0.0, a[..., 3])
            meta["box"] = M._alpha_box(a)
            img = a
        elif how.startswith("half"):
            # 得点の紋の半分（864 → 432 + 432）。ML / MR = 鏡にした絵の左右の半分
            hw = a.shape[1] // 2
            b = a[:, ::-1] if how in ("halfML", "halfMR") else a
            a = (b[:, :hw] if how in ("halfL", "halfML") else b[:, hw:]).copy()
            if uid.endswith("_mask") and kx == 1:
                mb = mask_box(a)
                meta["mbox"] = mb
                meta["mch"] = chamfer(a, mb)
                meta["mband"] = mask_bands(a)   # 🔴 HUD4b 段 F4
            meta["box"] = M._alpha_box(a)
            img = a
        elif how == "feed":
            # 🔴 撃破の札の行の板（CC が作った = HUD4 の部品に撃破の行の板が無い）= 味方の行（ally_row）の枠から、ひし形の受けと棒の溝を消した物。板の形と照りは味方の行のまま
            is_line = not uid.endswith(("_mask", "_glint", "_mask_x2", "_glint_x2"))
            if is_line:
                if nbp:
                    a = clean_nodes(M.to_f(Image.open(nbp)), M.BASE, nbp, kx, uid)   # 🔴 HUD4d: 棒なしの版（v3 = 描き残しが無い）/ 🔴 HUD4i 直し ②
                else:
                    a, _bars = cut_bars(a)      # 棒の中身（見本）= 抜く（溝の線は元から無い）
                a = a.copy()
                yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]
                k = float(kx)
                if kx == 1:
                    sk = diamonds(a, white=False, x_max=0.40)
                    if not sk or abs(sk[0][0] - 57.0) > 1.5 or abs(sk[0][1] - 50.0) > 1.5:
                        raise ValueError("🔴 撃破の札の行: 味方の行の受けのひし形が (57, 50) に無い = %s（消す座標を測り直す）" % sk)
                a[..., 3] = np.where(np.abs(xx - 57.0 * k) + np.abs(yy - 50.0 * k) <= 23.0 * k, 0.0, a[..., 3])   # ひし形の受け（中心 57, 50・頂点まで 18 + 線）だけをひし形の形で消す（🔴 HUD4d: 2 倍の版 = 座標を 2 倍）
            elif uid.endswith("_mask") and kx == 1:
                mb = mask_box(a)
                meta["mbox"] = mb
                meta["mch"] = chamfer(a, mb)
                meta["mband"] = mask_bands(a)   # 🔴 HUD4b 段 F4
            meta["box"] = M._alpha_box(a)
            img = a
        elif how == "sq256":
            # 正方形の絵（ロゴ・品・ステッカー）= 256 四方へ（乗算済みで縮める・箱は絵の外枠のまま = ひし形の外接の箱の決まりを保つ）
            if a.shape[0] != a.shape[1]:
                raise ValueError("🔴 %s = 正方形でない（%d × %d）" % (os.path.basename(src), a.shape[1], a.shape[0]))
            img = M.premul_resize(a, (256, 256))
            meta["box"] = M._alpha_box(img)
        else:
            img = a
            meta["box"] = M._alpha_box(a)
        img = M.bleed(img)
        M.save_png(img, outp)
        meta["files"] = [{"name": name, "w": int(img.shape[1]), "h": int(img.shape[0]), "kb": os.path.getsize(outp) // 1024, "sha": M.sha(outp)[:16]}]
        rows.append(meta)
        n_new += 1
    kinds = {}
    for r in rows:
        k = r["id"].split("_")[0]
        kinds[k] = kinds.get(k, 0) + 1
    # 🔴 HUD4i 直し ②: 節の丸の中の細い線を消した数（作った部品だけ）
    if NODE_STAT:
        done = {k: v for k, v in NODE_STAT.items() if v[1] > 0}
        zero = [k for k, v in NODE_STAT.items() if v[1] == 0]
        skip = {k: v for k, v in NODE_STAT.items() if v[1] < 0}
        notes.append("節の丸の中の細い線を消した: 部品 %d 個・節 %d 個・画素 %d 個（消した α の最大 %d / 255）= %s" % (len(done), sum(v[0] for v in done.values()), sum(v[1] for v in done.values()), max([v[2] for v in done.values()] or [0]),
                     " ".join("%s:%d" % (k[3:], v[1]) for k, v in sorted(done.items()))))
        notes.append("節の丸の中に何も残っていなかった部品 %d 個: %s" % (len(zero), " ".join(k[3:] for k in sorted(zero))))
        notes.append("触らなかった部品（丸の中に光が入る = 選ばれた枠・α の最大）%d 個: %s" % (len(skip), " ".join("%s:%d" % (k[3:], v[2]) for k, v in sorted(skip.items()))))
    lines = ["%s 部品 %d（作った %d・前と同じで書かなかった %d）= %s" % (HUD4_VER, len(rows), n_new, n_keep, "・".join("%s %d" % kv for kv in sorted(kinds.items())))] + notes
    return rows, lines


def gen_lines(parts):
    """C++ のヘッダ（XGearCCHudPartsGen.h）に足す行（HUD4 の数）"""
    h4 = {p["id"]: p for p in parts if p.get("hver") == HUD4_VER and p["id"].startswith("H4_") and not p["id"].endswith("_x2")}   # 🔴 HUD4d: 2 倍の版は番号を持たない（1 倍の数を使う）
    L = ["\t// 🔴 HUD4（Ric 2026-12-14・docs/94 §2.15）: 部品の数（絵の画素）。名前の番号 = H4I_<名>・大きさ H4W / H4H・板の形の箱 H4MB（x0, y0, x1, y1）と角の落とし H4MC"]
    # 🔴 末尾 _red = 赤の版（元の名前の部品が在る時だけ）。coremark_red は元の名前 coremark が無い = 1 つの部品（build_h4a で番号が抜けた）
    names = sorted({pid[3:] for pid in h4 if not pid.endswith(("_mask", "_glint")) and not (pid.endswith("_red") and pid[:-4] in h4)})
    L.append("\tinline constexpr int Hud4_N = %d;" % len(names))
    for i, n in enumerate(names):
        L.append("\tinline constexpr int H4I_%s = %d;" % (n, i))
    def get(n, key, dflt):
        p = h4.get("H4_" + n, {})
        return p.get(key, dflt)
    W = [h4.get("H4_" + n, {}).get("files", [{"w": 0}])[0]["w"] for n in names]
    H = [h4.get("H4_" + n, {}).get("files", [{"h": 0}])[0]["h"] for n in names]
    L.append("\tinline constexpr float H4W[%d] = { %s };" % (max(1, len(names)), ", ".join("%d.f" % v for v in W) or "0.f"))
    L.append("\tinline constexpr float H4H[%d] = { %s };" % (max(1, len(names)), ", ".join("%d.f" % v for v in H) or "0.f"))
    MB = [h4.get("H4_" + n + "_mask", {}).get("mbox", [0, 0, 0, 0]) for n in names]
    MC = [h4.get("H4_" + n + "_mask", {}).get("mch", 0.0) for n in names]
    L.append("\tinline constexpr float H4MB[%d][4] = { %s };" % (max(1, len(names)), ", ".join("{ %d.f, %d.f, %d.f, %d.f }" % tuple(b) for b in MB) or "{ 0.f, 0.f, 0.f, 0.f }"))
    L.append("\tinline constexpr float H4MC[%d] = { %s };" % (max(1, len(names)), ", ".join("%.1ff" % v for v in MC) or "0.f"))
    # 🔴 HUD4b 段 F4: 板の形の内の横の帯 3 本（口 1 の板ごとのぼかし = 形の外へ出さない）。無い帯 = 0
    BD = []
    for n in names:
        bl = (h4.get("H4_" + n + "_mask", {}).get("mband") or [])[:3]
        bl = bl + [[0, 0, 0, 0]] * (3 - len(bl))
        BD.append("{ " + ", ".join("{ %d.f, %d.f, %d.f, %d.f }" % tuple(b) for b in bl) + " }")
    L.append("\tinline constexpr float H4MBand[%d][3][4] = { %s };" % (max(1, len(names)), ", ".join(BD) or "{ { 0.f, 0.f, 0.f, 0.f }, { 0.f, 0.f, 0.f, 0.f }, { 0.f, 0.f, 0.f, 0.f } }"))
    HM = [1 if ("H4_" + n + "_mask") in h4 else 0 for n in names]
    HG = [1 if ("H4_" + n + "_glint") in h4 else 0 for n in names]
    HR = [1 if ("H4_" + n + "_red") in h4 else 0 for n in names]
    L.append("\tinline constexpr int H4HasMask[%d] = { %s };" % (max(1, len(names)), ", ".join(str(v) for v in HM) or "0"))
    L.append("\tinline constexpr int H4HasGlint[%d] = { %s };" % (max(1, len(names)), ", ".join(str(v) for v in HG) or "0"))
    L.append("\tinline constexpr int H4HasRed[%d] = { %s };" % (max(1, len(names)), ", ".join(str(v) for v in HR) or "0"))
    # 棒（抜いた見本の箱 = 中身をゲームが描く所）・受け・穴・輪
    def bars(n, k):
        b = get(n, "bars", [])
        b = (b + [[0, 0, 0, 0, 0]] * k)[:k]
        return ", ".join("{ %d.f, %d.f, %d.f, %d.f, %d.f }" % tuple(x) for x in b)
    L.append("\tinline constexpr float H4_AL4_Bars[8][5] = { %s };   // 味方の束の棒 x0, y0, x1, y1, 傾き（上の辺が右へ）= 🔴 HUD4e: 行ごとに 2 本 = [2k] シールド・[2k + 1] HP" % bars("ally_list4", 8))
    L.append("\tinline constexpr float H4_AR_Bars[2][5] = { %s };   // 🔴 HUD4e: [0] シールド・[1] HP" % bars("ally_row", 2))
    L.append("\tinline constexpr float H4_PP_Bars[2][5] = { %s };   // 自分のパネルの棒 = 上 HP・下 SHIELD" % bars("player_panel", 2))
    def socks(n, k):
        s = get(n, "sock", [])
        s = (s + [[0, 0, 0]] * k)[:k]
        return ", ".join("{ %.1ff, %.1ff, %.1ff }" % tuple(x) for x in s)
    L.append("\tinline constexpr float H4_AL4_Sock[4][3] = { %s };   // ひし形の受けの中心 x, y・半径（頂点まで）" % socks("ally_list4", 4))
    L.append("\tinline constexpr float H4_AR_Sock[1][3] = { %s };" % socks("ally_row", 1))
    L.append("\tinline constexpr float H4_PP_Sock[1][3] = { %s };" % socks("player_panel", 1))
    L.append("\tinline constexpr float H4_RR_Sock[1][3] = { %s };" % socks("respawn_ring", 1))
    L.append("\tinline constexpr float H4_CUR_Sock[1][3] = { %s };   // 残高の板の六角" % socks("currency_plate", 1))
    def hole(n):
        h = get(n, "hole", None)
        if not h:
            return "{ 0.f, 0.f, 1.f, 1.f }", "{ 0.f, 0.f, 0.f, 0.f }"
        return "{ %.4ff, %.4ff, %.4ff, %.4ff }" % tuple(h["box"]), "{ %.4ff, %.4ff, %.4ff, %.4ff }" % tuple(h["chamfer"])
    for n, c in (("item_slot", "ITEM"), ("skill_slot", "SKILL"), ("capture_bar", "CAP"), ("bar_track", "TRACK"), ("boost_gauge", "BOOST"), ("minimap_frame", "MAP"), ("gather_strip", "GATHER"), ("keycap", "KEY")):
        b, ch = hole(n)
        L.append("\tinline constexpr float H4_%s_Hole[4] = %s;   // 線に囲まれた穴（UV）" % (c, b))
        L.append("\tinline constexpr float H4_%s_HoleCh[4] = %s;" % (c, ch))
    for n, c in (("capture_bar", "CAP"), ("boost_gauge", "BOOST")):
        hx = get(n, "hex", None) or [0, 0, 0, 0, 0]
        L.append("\tinline constexpr float H4_%s_Hex[5] = { %s };   // 🔴 HUD4e: 尖った端の枠の線の内の縁（絵の画素の境）= 左の先 x・右の先 x・上 y・下 y・上の行で先から入る画素" % (c, ", ".join("%d.f" % v for v in hx)))
    for n, c in (("ult_ring", "ULT"), ("respawn_ring", "RR")):
        r = get(n, "ring", [0, 0, 0])
        L.append("\tinline constexpr float H4_%s_Ring[3] = { %.1ff, %.1ff, %.1ff };   // 輪の中心 x, y・半径（絵の画素）" % ((c,) + tuple(r)))
    return L
