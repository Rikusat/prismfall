# -*- coding: utf-8 -*-
"""VFX の発注（tools/look/beta/vfx_m1/ORDER_vfx_3.md・docs/78 §5z-13）の受け入れ。Ric が置いた物を置き場のまま読んで測る（読むだけ・原本は変えない）。

  py -3 -X utf8 tools/vfx/vfx_order_accept.py               置き場を全部見る（assets/ai_models/cc_vfx/・assets/vfx_src/）
  py -3 -X utf8 tools/vfx/vfx_order_accept.py <ファイル> …   1 つずつ（種類はファイルの名前で決める）
  py -3 -X utf8 tools/vfx/vfx_order_accept.py --selftest    作り物（通る物・外れる物）で、通る物が通り・外れる物が外れるかを見る

  種類（名前の頭）: CC_VFX_WALL_SLAB_* = ② 結晶の壁の板 / CC_VFX_BURST_* = ① 結晶が砕けるコマ送り（mp4 か 4 × 4 の png）
                    CC_VFX_EDGE_<BLADE | LUMP | STAKE | ARROW>_* = ③ 範囲の縁の結晶
  出力: 行ごとに ✅ / 🔴 と測った数（標準出力）+ 下見の画（--out・既定 C:/xgear_tools/vfx_accept/<名前>_view.png
        = 3D は正面・横・上の影絵 / 絵はコマの並び）。戻り値 0 = 全部の行が線の内 / 1 = 🔴 が在る / 2 = 物が無い
  線は ORDER_vfx_3.md の「受け入れの基準」と同じ数（変える時は両方）。最後の線は Ric の目（並べた画）= この道具は見ない。
  🔴 3D AI Studio の glb は Y が上・大きさは決まっていない = 比だけを見る（高さ・幅で 1 つの倍率に揃えてから測る）。
"""
import glob
import io
import json
import math
import os
import shutil
import struct
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image, ImageDraw

sys.stdout.reconfigure(encoding="utf-8")
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(REPO, "tools"))
import cc_kit_intake as K   # noqa: E402  glb を読む関数（盤面の資産の受け入れと同じ物 = read_glb・geometry）

PLACES = [os.path.join(REPO, "assets", "ai_models", "cc_vfx"), os.path.join(REPO, "assets", "vfx_src")]
OUT = "C:/xgear_tools/vfx_accept"
FFMPEG = shutil.which("ffmpeg") or "C:/xgear_tools/ffmpeg.exe"

# ---- 線（ORDER_vfx_3.md の受け入れの基準）----
SLAB = dict(tris=6000, tris_paid=3000, W=2.8, D=1.4, H=5.0, k=(0.80, 1.25), bottom_area=0.50, plate=1.15, peaks=3, peak_span=0.60,
            peak_prom=0.30, side_span=0.60, facet=0.40)
EDGE_KINDS = {"BLADE": (1.5, 0.6, 1.6), "LUMP": (1.5, 0.6, 0.6), "STAKE": (1.5, 0.7, 1.2), "ARROW": (1.5, 0.9, 0.5)}   # 幅 × 奥行き × 高さ m
EDGE = dict(tris=2000, tris_paid=800, k=(0.80, 1.25), bottom_area=0.08, plate=1.15, straight=0.10)
BURST = dict(bg_lum=8, bg_frac=0.99, band=0.05, center=0.06, edge_band=0.02, edge_lum=40, edge_frac=0.0005, end_frac=0.02,
             sat=0.35, sat_val=80, sat_frac=0.01, bright=40, square=0.02, min_frames=16)


def ok(b):
    return "✅" if b else "🔴"


# ════════════════════════════════════ 3D ════════════════════════════════════
def load_mesh(path):
    js, bn, _n = K.read_glb(path)
    P, T = K.geometry(js, bn)
    P = np.asarray(P, np.float64)
    T = np.asarray(T, np.int64).reshape(-1, 3)
    if len(T) == 0:
        raise SystemExit("🔴 三角形が無い: %s" % path)
    return P, T


def frame_axes(P):
    """Y が上。水平の 2 次のモーメントの主軸 = 幅の向き（u）・それに直角 = 奥行き（v）。戻り = (u, v, y) の座標"""
    xz = P[:, [0, 2]] - P[:, [0, 2]].mean(0)
    w, vecs = np.linalg.eigh(np.cov(xz.T))
    a = vecs[:, np.argmax(w)]
    b = np.array([-a[1], a[0]])
    return np.stack([xz @ a, xz @ b, P[:, 1]], 1)


def samples(Q, T, n=40000, seed=1):
    """面の上に面積に比例して点を撒く（頂点だけだと、面の少ない形では胴の高さに点が無い = 陰性対照で見つけた）+ 頂点"""
    ar, _nn = tri_geom(Q, T)
    rs = np.random.RandomState(seed)
    ti = rs.choice(len(T), size=n, p=ar / ar.sum())
    r1, r2 = rs.rand(n), rs.rand(n)
    sq = np.sqrt(r1)
    a, b, c = Q[T[ti, 0]], Q[T[ti, 1]], Q[T[ti, 2]]
    return np.vstack([Q, a * (1 - sq)[:, None] + b * (sq * (1 - r2))[:, None] + c * (sq * r2)[:, None]])


def tri_geom(Q, T):
    a, b, c = Q[T[:, 0]], Q[T[:, 1]], Q[T[:, 2]]
    n = np.cross(b - a, c - a)
    ar = 0.5 * np.linalg.norm(n, axis=1)
    nn = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    return ar, nn


def facets(Q, T, deg=12.0):
    """平らな面のまとまり（隣り合う三角形で、向きの差 < deg 度）。頂点は位置で溶接してから辺でつなぐ"""
    diag = float(np.linalg.norm(Q.max(0) - Q.min(0)))
    key = np.round(Q / max(diag * 1e-4, 1e-9)).astype(np.int64)
    _u, inv = np.unique(key, axis=0, return_inverse=True)
    Tw = inv.reshape(-1)[T]
    ar, nn = tri_geom(Q, T)
    E = np.sort(np.stack([Tw[:, [0, 1]], Tw[:, [1, 2]], Tw[:, [2, 0]]], 1).reshape(-1, 2), axis=1)
    tid = np.repeat(np.arange(len(T)), 3)
    o = np.lexsort((E[:, 1], E[:, 0]))
    E, tid = E[o], tid[o]
    same = np.all(E[1:] == E[:-1], axis=1)
    par = np.arange(len(T))

    def find(x):
        while par[x] != x:
            par[x] = par[par[x]]
            x = par[x]
        return x
    cosl = math.cos(math.radians(deg))
    for i in np.nonzero(same)[0]:
        a, b = tid[i], tid[i + 1]
        if float(nn[a] @ nn[b]) >= cosl:
            ra, rb = find(a), find(b)
            if ra != rb:
                par[ra] = rb
    roots = np.array([find(i) for i in range(len(T))])
    areas = {}
    for r, A in zip(roots, ar):
        areas[r] = areas.get(r, 0.0) + float(A)
    return np.array(list(areas.values()))


def weighted_median(vals, w):
    o = np.argsort(vals)
    c = np.cumsum(w[o])
    return float(vals[o][np.searchsorted(c, c[-1] * 0.5)])


def profile_peaks(u, y, nb, prom):
    """上の縁の高さの並び（幅を nb に分けた各区の最も高い頂点）→ 峰（両側に prom 以上落ちる山）"""
    edges = np.linspace(u.min(), u.max() + 1e-9, nb + 1)
    idx = np.clip(np.searchsorted(edges, u, side="right") - 1, 0, nb - 1)
    prof = np.full(nb, np.nan)
    for i in range(nb):
        s = y[idx == i]
        if len(s):
            prof[i] = s.max()
    p = prof[~np.isnan(prof)]
    peaks = []
    for i in range(len(p)):
        if (i > 0 and p[i - 1] > p[i]) or (i < len(p) - 1 and p[i + 1] > p[i]):
            continue
        drops = []
        for step in (-1, 1):
            j, lo, end = i + step, p[i], True
            while 0 <= j < len(p):
                if p[j] > p[i]:
                    end = False
                    break
                lo = min(lo, p[j])
                j += step
            drops.append(np.inf if (end and lo == p[i]) else p[i] - lo)
        if min(drops) >= prom:
            peaks.append(float(p[i]))
    # 同じ高さで並ぶ区（平らな頂）は 1 つの峰に数える
    out = []
    for v in peaks:
        if not out or abs(out[-1] - v) > 1e-6:
            out.append(v)
    return out, p


def bottom_checks(Q, T, s, ymin, foot_area, need):
    ar, nn = tri_geom(Q, T)
    low = np.all((Q[T][:, :, 2] - ymin) * s <= 0.03, axis=1) & (np.abs(nn[:, 2]) >= 0.9)   # 底から 3 cm の内の平らな面（向きの符号は見ない = 並べ替えと網の表裏で変わる）
    frac = float(ar[low].sum()) * s * s / max(foot_area, 1e-9)
    return frac, frac >= need


def plate_check(Q, ymin, H, lim):
    y = Q[:, 2] - ymin
    bot = Q[y <= 0.05 * H]
    mid = Q[(y >= 0.30 * H) & (y <= 0.70 * H)]
    if len(bot) == 0 or len(mid) == 0:
        return 9.9, False
    r = max((np.ptp(bot[:, 0]) / max(np.ptp(mid[:, 0]), 1e-9)), (np.ptp(bot[:, 1]) / max(np.ptp(mid[:, 1]), 1e-9)))
    return float(r), r <= lim


def view3(Q, T, path, title=""):
    """正面（u-y）・横（v-y）・上（u-v）の影絵"""
    sz = 300
    img = Image.new("RGB", (sz * 3 + 40, sz + 30), (24, 24, 28))
    d = ImageDraw.Draw(img)
    lo, hi = Q.min(0), Q.max(0)
    span = float((hi - lo).max()) or 1.0
    ar, nn = tri_geom(Q, T)
    for vi, (ax, ay) in enumerate(((0, 2), (1, 2), (0, 1))):
        ox = 10 + vi * (sz + 10)
        order = np.argsort(Q[T][:, :, 3 - ax - ay if ax + ay == 2 else (1 if (ax, ay) == (0, 2) else 0)].mean(1)) if False else np.arange(len(T))
        for t in order:
            pts = [(ox + (Q[k, ax] - lo[ax]) / span * (sz - 10) + 5, 25 + sz - 5 - (Q[k, ay] - lo[ay]) / span * (sz - 10)) for k in T[t]]
            shade = int(90 + 120 * abs(nn[t, 3 - ax - ay]))
            d.polygon(pts, fill=(shade, shade, min(255, shade + 20)))
        d.text((ox, 4), ("正面", "横", "上")[vi] if False else ("front", "side", "top")[vi], fill=(230, 230, 230))
    d.text((sz * 3 - 200, 4), title[:40], fill=(255, 220, 120))
    img.save(path)


def check_slab(path, out):
    P, T = load_mesh(path)
    Q = frame_axes(P)
    H0 = float(np.ptp(Q[:, 2]))
    s = SLAB["H"] / H0                                   # 高さを 5.0 m に揃える倍率
    ymin = float(Q[:, 2].min())
    W, D = float(np.ptp(Q[:, 0])) * s, float(np.ptp(Q[:, 1])) * s
    lines = []
    nt = len(T)
    lines.append((nt <= SLAB["tris"], "面数 %d（線 ≤ %d・有料の設定の線 ≤ %d = %s）" % (nt, SLAB["tris"], SLAB["tris_paid"], "内" if nt <= SLAB["tris_paid"] else "外")))
    kw, kd = W / SLAB["W"], D / SLAB["D"]
    lines.append((SLAB["k"][0] <= kw <= SLAB["k"][1] and SLAB["k"][0] <= kd <= SLAB["k"][1],
                  "比（高さ 5.0 m に揃えた時）: 幅 %.2f m（2.8 の × %.2f）・厚み %.2f m（1.4 の × %.2f）・線 × 0.80〜1.25" % (W, kw, D, kd)))
    fa, okb = bottom_checks(Q, T, s, ymin, W * D, SLAB["bottom_area"])
    lines.append((okb, "底が平ら: 下を向いた底の面（底から 3 cm 以内）が足元の %.0f%%（線 ≥ %.0f%%）" % (100 * fa, 100 * SLAB["bottom_area"])))
    Sm = samples(Q, T)
    pr, okp = plate_check(Sm, ymin, H0, SLAB["plate"])
    lines.append((okp, "足元の板が無い: 足元（下 5%%）の広がり ÷ 胴（30〜70%%）の広がり = %.2f（線 ≤ %.2f）" % (pr, SLAB["plate"])))
    top = (Sm[:, 2] - ymin) * s >= SLAB["H"] * 0.55
    pk, _p = profile_peaks(Sm[top, 0] * s, (Sm[top, 2] - ymin) * s, 40, SLAB["peak_prom"])
    spread = (max(pk) - min(pk)) if pk else 0.0
    lines.append((len(pk) >= SLAB["peaks"] and spread >= SLAB["peak_span"],
                  "頂がぎざぎざ: 峰 %d（線 ≥ %d・両側に %.1f m 以上落ちる山）・峰の高さの差 %.2f m（線 ≥ %.2f）・峰 = %s" % (
                      len(pk), SLAB["peaks"], SLAB["peak_prom"], spread, SLAB["peak_span"], ", ".join("%.2f" % v for v in pk))))
    us = (Sm[:, 0] - Sm[:, 0].min()) * s
    sides = []
    for nm, m in (("左", us <= 0.10), ("右", us >= W - 0.10)):
        sides.append((nm, float(np.ptp(Sm[m, 2])) * s / SLAB["H"] if m.sum() > 1 else 0.0))
    lines.append((all(v >= SLAB["side_span"] for _n, v in sides),
                  "左右が縦の切り口: 端から 10 cm の内の頂点の高さの幅 = " + "・".join("%s %.0f%%" % (n, 100 * v) for n, v in sides) + "（線 ≥ %.0f%%）" % (100 * SLAB["side_span"])))
    fac = facets(Q * s, T)
    med = weighted_median(np.sqrt(fac), fac)
    lines.append((med >= SLAB["facet"], "面が大きい: 平らな面のまとまり %d・差し渡し（√面積）の面積で重みを付けた中央値 %.2f m（線 ≥ %.2f）" % (len(fac), med, SLAB["facet"])))
    view3(Q * s, T, os.path.join(out, os.path.splitext(os.path.basename(path))[0] + "_view.png"), os.path.basename(path))
    return lines


def check_edge(path, out):
    nm = os.path.basename(path).upper()
    kind = next((k for k in EDGE_KINDS if "_" + k + "_" in nm or nm.startswith("CC_VFX_EDGE_" + k)), None)
    if not kind:
        return [(False, "種類が名前から分からない（CC_VFX_EDGE_<BLADE | LUMP | STAKE | ARROW>_01.glb）")]
    tw, td, th = EDGE_KINDS[kind]
    P, T = load_mesh(path)
    Q = frame_axes(P)
    s = tw / float(np.ptp(Q[:, 0]))                       # 幅（列の長さ）を表の幅に揃える倍率
    ymin = float(Q[:, 2].min())
    D, H = float(np.ptp(Q[:, 1])) * s, float(np.ptp(Q[:, 2])) * s
    lines = []
    nt = len(T)
    lines.append((nt <= EDGE["tris"], "面数 %d（線 ≤ %d・有料の設定の線 ≤ %d = %s）" % (nt, EDGE["tris"], EDGE["tris_paid"], "内" if nt <= EDGE["tris_paid"] else "外")))
    kd, kh = D / td, H / th
    lines.append((EDGE["k"][0] <= kd <= EDGE["k"][1] and EDGE["k"][0] <= kh <= EDGE["k"][1],
                  "比（%s・幅 %.1f m に揃えた時）: 奥行き %.2f m（%.1f の × %.2f）・高さ %.2f m（%.1f の × %.2f）・線 × 0.80〜1.25" % (kind, tw, D, td, kd, H, th, kh)))
    fa, okb = bottom_checks(Q, T, s, ymin, tw * D, EDGE["bottom_area"])
    lines.append((okb, "底が平ら: 下を向いた底の面（底から 3 cm 以内）が足元の %.0f%%（線 ≥ %.0f%%）" % (100 * fa, 100 * EDGE["bottom_area"])))
    Sm = samples(Q, T)
    pr, okp = plate_check(Sm, ymin, float(np.ptp(Q[:, 2])), EDGE["plate"])
    lines.append((okp, "足元の板が無い: 足元（下 5%%）の広がり ÷ 胴（30〜70%%）の広がり = %.2f（線 ≤ %.2f）" % (pr, EDGE["plate"])))
    u = Sm[:, 0]
    edges = np.linspace(u.min(), u.max() + 1e-9, 13)
    idx = np.clip(np.searchsorted(edges, u, side="right") - 1, 0, 11)
    cv = [float(Sm[idx == i, 1].mean()) for i in range(12) if (idx == i).any()]
    dev = (max(cv) - min(cv)) * 0.5 * s / tw if cv else 9.9
    lines.append((dev <= EDGE["straight"], "列がまっすぐ: 上から見た列の真ん中の線の振れ = 幅の %.1f%%（線 ≤ %.0f%%）" % (100 * dev, 100 * EDGE["straight"])))
    if kind in ("STAKE", "ARROW"):
        lo = Sm[(Sm[:, 2] - ymin) * s <= 0.2 * H]
        hi = Sm[(Sm[:, 2] - ymin) * s >= 0.8 * H]
        lean = (float(hi[:, 1].mean()) - float(lo[:, 1].mean())) * s if len(lo) and len(hi) else 0.0
        lines.append((True, "（見るだけ）傾き・向き: 上 20%% の真ん中は下 20%% より奥行きの向きへ %+.2f m（向きは CC が直す）" % lean))
    view3(Q * s, T, os.path.join(out, os.path.splitext(os.path.basename(path))[0] + "_view.png"), os.path.basename(path))
    return lines


# ════════════════════════════════════ 絵 ════════════════════════════════════
def load_frames(path, grid=4):
    ext = os.path.splitext(path)[1].lower()
    if ext in (".mp4", ".mov", ".webm"):
        tmp = tempfile.mkdtemp(prefix="vfxacc_")
        try:
            subprocess.run([FFMPEG, "-v", "error", "-i", path, "-vf", "scale=512:-2", os.path.join(tmp, "f_%04d.png")], check=True)
            fs = sorted(glob.glob(os.path.join(tmp, "f_*.png")))
            return [np.asarray(Image.open(f).convert("RGB")).astype(np.float64) for f in fs]
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    im = np.asarray(Image.open(path).convert("RGB")).astype(np.float64)
    h, w = im.shape[:2]
    ch, cw = h // grid, w // grid
    return [im[r * ch:(r + 1) * ch, c * cw:(c + 1) * cw] for r in range(grid) for c in range(grid)]


def lum(a):
    return 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]


def check_burst(path, out, grid=4):
    F = load_frames(path, grid)
    lines = []
    h, w = F[0].shape[:2]
    lines.append((len(F) >= BURST["min_frames"] and abs(w - h) <= BURST["square"] * max(w, h),
                  "コマ %d（線 ≥ %d）・1 コマ %d × %d（正方形 = 差 ≤ 2%%）" % (len(F), BURST["min_frames"], w, h)))
    yy, xx = np.mgrid[0:h, 0:w]
    dist = np.minimum(np.minimum(xx, w - 1 - xx) / w, np.minimum(yy, h - 1 - yy) / h)
    band, eband = dist < BURST["band"], dist < BURST["edge_band"]
    bg_n = bg_dark = e_n = e_hot = 0
    cdev = 0.0
    sat_n = val_n = 0
    for a in F:
        L = lum(a)
        bg_n += int(band.sum()); bg_dark += int((L[band] <= BURST["bg_lum"]).sum())
        e_n += int(eband.sum()); e_hot += int((L[eband] >= BURST["edge_lum"]).sum())
        m = L >= BURST["bright"]
        if m.mean() >= 0.002:
            ys, xs = np.nonzero(m)
            cdev = max(cdev, abs(xs.mean() / w - 0.5), abs(ys.mean() / h - 0.5))
        mx, mn = a.max(2), a.min(2)
        v = mx >= BURST["sat_val"]
        sat = (mx - mn) / np.maximum(mx, 1e-9)
        val_n += int(v.sum()); sat_n += int((v & (sat >= BURST["sat"])).sum())
    bgf = bg_dark / max(bg_n, 1)
    lines.append((bgf >= BURST["bg_frac"], "背景が黒: 外周 5%% の帯の %.2f%% が明るさ ≤ %d（線 ≥ %.0f%%）" % (100 * bgf, BURST["bg_lum"], 100 * BURST["bg_frac"])))
    lines.append((cdev <= BURST["center"], "真ん中に在る: 明るい画素の重心の、枠の中心からの最大のずれ = 枠の %.1f%%（線 ≤ %.0f%%）" % (100 * cdev, 100 * BURST["center"])))
    ef = e_hot / max(e_n, 1)
    lines.append((ef <= BURST["edge_frac"], "縁に触れない: 外周 2%% の帯で明るさ ≥ %d の画素 = %.3f%%（線 ≤ %.2f%%）" % (BURST["edge_lum"], 100 * ef, 100 * BURST["edge_frac"])))
    endf = float((lum(F[-1]) >= BURST["bright"]).mean())
    lines.append((endf <= BURST["end_frac"], "終わりが空: 最後のコマの明るい画素 = %.2f%%（線 ≤ %.0f%%）" % (100 * endf, 100 * BURST["end_frac"])))
    sf = sat_n / max(val_n, 1)
    lines.append((sf <= BURST["sat_frac"], "色が無い: 明るい画素（≥ %d）のうち彩度 ≥ %.2f = %.2f%%（線 ≤ %.0f%%）" % (BURST["sat_val"], BURST["sat"], 100 * sf, 100 * BURST["sat_frac"])))
    # 下見 = 最大 16 コマを 4 × 4 に
    pick = [F[int(round(i * (len(F) - 1) / 15.0))] for i in range(16)] if len(F) >= 16 else F
    cs = 192
    sheet = Image.new("RGB", (cs * 4, cs * ((len(pick) + 3) // 4)), (0, 0, 0))
    for i, a in enumerate(pick):
        sheet.paste(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).resize((cs, cs)), ((i % 4) * cs, (i // 4) * cs))
    sheet.save(os.path.join(out, os.path.splitext(os.path.basename(path))[0] + "_view.png"))
    return lines


def kind_of(path):
    n = os.path.basename(path).upper()
    if n.startswith("CC_VFX_WALL_SLAB") and n.endswith(".GLB"):
        return "slab"
    if n.startswith("CC_VFX_EDGE_") and n.endswith(".GLB"):
        return "edge"
    if n.startswith("CC_VFX_BURST") and os.path.splitext(n)[1] in (".MP4", ".MOV", ".WEBM", ".PNG"):
        return "burst"
    return None


def run(paths, out, quiet=False):
    os.makedirs(out, exist_ok=True)
    res = {}
    for p in paths:
        k = kind_of(p)
        if not k:
            if not quiet:
                print("— 見ない（名前が発注の名前でない）: %s" % p)
            continue
        lines = {"slab": check_slab, "edge": check_edge, "burst": check_burst}[k](p, out)
        res[p] = lines
        if not quiet:
            bad = sum(1 for b, _t in lines if not b)
            print("%s %s（%s）" % (ok(bad == 0), os.path.basename(p), {"slab": "② 壁の板", "edge": "③ 縁の結晶", "burst": "① 破裂のコマ送り"}[k]))
            for b, t in lines:
                print("   %s %s" % (ok(b), t))
            print("   下見 = %s" % os.path.join(out, os.path.splitext(os.path.basename(p))[0] + "_view.png"))
    return res


# ════════════════════════════════ 陰性対照 ════════════════════════════════
def write_glb(path, P, T):
    P = np.asarray(P, np.float32)
    T = np.asarray(T, np.uint32).reshape(-1)
    def pad(b, c=b"\x00"):
        return b + c * ((4 - len(b) % 4) % 4)
    pos, idx = P.tobytes(), T.tobytes()
    binb = pad(pos) + pad(idx)
    js = {"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0, "scale": [0.37, 0.37, 0.37]}],
          "meshes": [{"primitives": [{"attributes": {"POSITION": 0}, "indices": 1}]}], "buffers": [{"byteLength": len(binb)}],
          "bufferViews": [{"buffer": 0, "byteOffset": 0, "byteLength": len(pos)}, {"buffer": 0, "byteOffset": len(pad(pos)), "byteLength": len(idx)}],
          "accessors": [{"bufferView": 0, "componentType": 5126, "count": len(P), "type": "VEC3", "min": P.min(0).tolist(), "max": P.max(0).tolist()},
                        {"bufferView": 1, "componentType": 5125, "count": int(T.size), "type": "SCALAR"}]}
    jb = pad(json.dumps(js).encode("utf-8"), b" ")
    body = struct.pack("<II", len(jb), 0x4E4F534A) + jb + struct.pack("<II", len(binb), 0x004E4942) + binb
    with open(path, "wb") as fh:
        fh.write(struct.pack("<III", 0x46546C67, 2, 12 + len(body)) + body)


def prism(xs, ys, z0, z1, x_off=0.0, z_off=0.0):
    """x で単調な上の縁（xs・ys）と底（y = 0）で囲んだ形を、z0〜z1 に押し出した立体（Y が上）。戻り = 頂点・三角形"""
    P, T = [], []
    def q(a, b, c, d):
        n = len(P)
        P.extend([a, b, c, d]); T.extend([(n, n + 1, n + 2), (n, n + 2, n + 3)])
    for i in range(len(xs) - 1):
        x0, x1, y0, y1 = xs[i] + x_off, xs[i + 1] + x_off, ys[i], ys[i + 1]
        q((x0, 0, z1 + z_off), (x1, 0, z1 + z_off), (x1, y1, z1 + z_off), (x0, y0, z1 + z_off))   # 表
        q((x1, 0, z0 + z_off), (x0, 0, z0 + z_off), (x0, y0, z0 + z_off), (x1, y1, z0 + z_off))   # 裏
        q((x0, y0, z1 + z_off), (x1, y1, z1 + z_off), (x1, y1, z0 + z_off), (x0, y0, z0 + z_off))   # 上
        q((x0, 0, z0 + z_off), (x1, 0, z0 + z_off), (x1, 0, z1 + z_off), (x0, 0, z1 + z_off))     # 底
    xa, xb = xs[0] + x_off, xs[-1] + x_off
    q((xa, 0, z0 + z_off), (xa, 0, z1 + z_off), (xa, ys[0], z1 + z_off), (xa, ys[0], z0 + z_off))
    q((xb, 0, z1 + z_off), (xb, 0, z0 + z_off), (xb, ys[-1], z0 + z_off), (xb, ys[-1], z1 + z_off))
    return P, T


def merge(*parts):
    P, T = [], []
    for p, t in parts:
        n = len(P)
        P.extend(p); T.extend([(a + n, b + n, c + n) for a, b, c in t])
    return P, T


def subdivide(xs, ys, k):
    X, Y = [], []
    for i in range(len(xs) - 1):
        for j in range(k):
            f = j / k
            X.append(xs[i] + (xs[i + 1] - xs[i]) * f); Y.append(ys[i] + (ys[i + 1] - ys[i]) * f)
    X.append(xs[-1]); Y.append(ys[-1])
    return X, Y


def burst_frames(color=(255, 255, 255), off=(0.0, 0.0), bg=0, n=16, size=512, reach=0.40):
    rs = np.random.RandomState(3)
    ang = rs.uniform(0, 2 * np.pi, 14)
    ln = rs.uniform(0.5, 1.0, 14)
    out = []
    for f in range(n):
        t = f / (n - 1)
        im = Image.new("RGB", (size, size), (bg, bg, bg))
        d = ImageDraw.Draw(im)
        cx, cy = size * (0.5 + off[0]), size * (0.5 + off[1])
        k = max(0.0, 1.0 - t * 1.15)
        if k > 0:
            col = tuple(int(c * k) for c in color)
            for a, l in zip(ang, ln):
                r0, r1 = size * reach * (0.15 + 0.55 * t) * l, size * reach * (0.35 + 0.65 * t) * l
                p0 = (cx + r0 * math.cos(a), cy + r0 * math.sin(a)); p1 = (cx + r1 * math.cos(a), cy + r1 * math.sin(a))
                d.line([p0, p1], fill=col, width=max(2, int(size * 0.012)))
            rr = size * 0.06 * (1.0 - t)
            if rr > 1:
                d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=col)
        out.append(im)
    return out


def sheet_png(frames, path, grid=4):
    s = frames[0].size[0]
    im = Image.new("RGB", (s * grid, s * grid))
    for i, f in enumerate(frames[:grid * grid]):
        im.paste(f, ((i % grid) * s, (i // grid) * s))
    im.save(path)


def selftest():
    tmp = tempfile.mkdtemp(prefix="vfxacc_self_")
    out = os.path.join(tmp, "out")
    cases = []   # (ファイル, 通るはず = True / 外れるはず = 外れる行の頭の言葉)
    try:
        # ② 壁の板: 幅 2.8・厚み 1.4・高さ 5.0（× 0.37 の倍率で置く = 大きさに依らない事も見る）
        xs = [-1.4, -0.9, -0.5, 0.0, 0.45, 0.95, 1.4]
        ys = [4.0, 5.0, 3.6, 4.3, 3.5, 4.7, 3.9]          # 峰 5.0・4.3・4.7 = 差 0.7 m（線 0.6）
        write_glb(os.path.join(tmp, "CC_VFX_WALL_SLAB_01.glb"), *prism(xs, ys, -0.7, 0.7)); cases.append(("CC_VFX_WALL_SLAB_01.glb", True))
        write_glb(os.path.join(tmp, "CC_VFX_WALL_SLAB_91.glb"), *prism(xs, ys, -0.03, 0.03)); cases.append(("CC_VFX_WALL_SLAB_91.glb", "比"))
        write_glb(os.path.join(tmp, "CC_VFX_WALL_SLAB_92.glb"), *prism(xs, [4.5] * len(xs), -0.7, 0.7)); cases.append(("CC_VFX_WALL_SLAB_92.glb", "頂"))
        slab = prism(xs, ys, -0.7, 0.7)
        plate = prism([-2.4, 2.4], [0.08, 0.08], -1.6, 1.6)
        write_glb(os.path.join(tmp, "CC_VFX_WALL_SLAB_93.glb"), *merge(slab, plate)); cases.append(("CC_VFX_WALL_SLAB_93.glb", "足元"))
        X, Y = subdivide(xs, ys, 200)
        write_glb(os.path.join(tmp, "CC_VFX_WALL_SLAB_94.glb"), *prism(X, Y, -0.7, 0.7)); cases.append(("CC_VFX_WALL_SLAB_94.glb", "面数"))
        # ③ 縁の結晶（刃）: 6 枚の刃を 1 列に / 弧に並べた物
        def blade(x, h, zo=0.0):
            return prism([x - 0.1, x, x + 0.1], [0.0, h, 0.0], -0.28, 0.28, z_off=zo)
        hs = [1.0, 1.6, 1.2, 1.5, 0.9, 1.3]
        bx = [-0.65, -0.39, -0.13, 0.13, 0.39, 0.65]
        write_glb(os.path.join(tmp, "CC_VFX_EDGE_BLADE_01.glb"), *merge(*[blade(x, h) for x, h in zip(bx, hs)])); cases.append(("CC_VFX_EDGE_BLADE_01.glb", True))
        # 弓なりの列（比は内 = 薄い刃 0.2 m + 弓 0.4 m = 奥行き 0.6 m・列だけが曲がる）。🔴 弓を深くすると奥行き ≒ 幅になり主軸が入れ替わる（比で外れる）= 列の確かめにならない
        def thin(x, h, zo):
            return prism([x - 0.1, x, x + 0.1], [0.0, h, 0.0], -0.1, 0.1, z_off=zo)
        write_glb(os.path.join(tmp, "CC_VFX_EDGE_BLADE_91.glb"), *merge(*[thin(x, h, 0.4 * (1 - (x / 0.65) ** 2)) for x, h in zip(bx, hs)])); cases.append(("CC_VFX_EDGE_BLADE_91.glb", "列"))
        # ① 破裂: 4 × 4 の png（通る・色つき・真ん中から外れた・背景が灰色）+ 動画（通る）
        sheet_png(burst_frames(), os.path.join(tmp, "CC_VFX_BURST_A.png")); cases.append(("CC_VFX_BURST_A.png", True))
        sheet_png(burst_frames(color=(255, 140, 40)), os.path.join(tmp, "CC_VFX_BURST_91.png")); cases.append(("CC_VFX_BURST_91.png", "色"))
        sheet_png(burst_frames(off=(0.16, 0.10)), os.path.join(tmp, "CC_VFX_BURST_92.png")); cases.append(("CC_VFX_BURST_92.png", "真ん中"))
        sheet_png(burst_frames(bg=30), os.path.join(tmp, "CC_VFX_BURST_93.png")); cases.append(("CC_VFX_BURST_93.png", "背景"))
        fr = os.path.join(tmp, "fr"); os.makedirs(fr)
        for i, f in enumerate(burst_frames(n=36)):
            f.save(os.path.join(fr, "f_%04d.png" % i))
        subprocess.run([FFMPEG, "-v", "error", "-framerate", "24", "-i", os.path.join(fr, "f_%04d.png"), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "16",
                        os.path.join(tmp, "CC_VFX_BURST_H.mp4")], check=True)
        cases.append(("CC_VFX_BURST_H.mp4", True))
        res = run([os.path.join(tmp, c) for c, _e in cases], out, quiet=True)
        good = bad = 0
        for c, exp in cases:
            lines = res[os.path.join(tmp, c)]
            fails = [t for b, t in lines if not b]
            if exp is True:
                hit = not fails
                print("  %s 通るはず: %s ｜ %s" % (ok(hit), c, "全部の行が線の内" if hit else "🔴 外れた行 = " + " / ".join(f[:40] for f in fails)))
            else:
                hit = any(f.startswith(exp) for f in fails)
                print("  %s 外れるはず（%s）: %s ｜ 外れた行 = %s" % (ok(hit), exp, c, " / ".join(f[:28] for f in fails) or "無し"))
            good += hit
            bad += not hit
        print("\n%s 陽性と陰性の作り物 %d / %d が見込みどおり" % (ok(bad == 0), good, good + bad))
        return 0 if bad == 0 else 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="*")
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    paths = a.files
    if not paths:
        for d in PLACES:
            if os.path.isdir(d):
                paths += sorted(os.path.join(d, f) for f in os.listdir(d) if os.path.isfile(os.path.join(d, f)))
        print("置き場 = " + " ・ ".join(PLACES))
    if not any(kind_of(p) for p in paths):
        print("— 発注の物はまだ置かれていない（%d 個のファイルのうち、発注の名前の物 0）" % len(paths))
        return 2
    res = run(paths, a.out)
    nbad = sum(1 for v in res.values() for b, _t in v if not b)
    print("\n%s %d 個を見た・🔴 の行 %d" % (ok(nbad == 0), len(res), nbad))
    return 0 if nbad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
