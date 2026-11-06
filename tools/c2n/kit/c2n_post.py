# -*- coding: utf-8 -*-
"""C-2N 後処理: 光のにじみ（PIL）・場所の名前の重ね書き（框の投影）・走行の框の型抜きの数・2D の図。"""
import io
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import c2n_kit as K  # noqa: E402

FONT_P = None
for p in (r"C:\Windows\Fonts\meiryo.ttc", r"C:\Windows\Fonts\YuGothM.ttc", r"C:\Windows\Fonts\msgothic.ttc"):
    if os.path.exists(p):
        FONT_P = p
        break


def font(sz):
    return ImageFont.truetype(FONT_P, sz) if FONT_P else ImageFont.load_default()


def bloom(img, thr=0.72, k1=0.55, k2=0.35):
    a = np.asarray(img.convert("RGB")).astype(np.float32) / 255.0
    lum = a.max(axis=2)
    m = np.clip((lum - thr) / (1 - thr), 0, 1)[..., None] * a
    src = Image.fromarray((m * 255).astype(np.uint8))
    b1 = np.asarray(src.filter(ImageFilter.GaussianBlur(6))).astype(np.float32) / 255.0
    b2 = np.asarray(src.filter(ImageFilter.GaussianBlur(22))).astype(np.float32) / 255.0
    out = np.clip(a + k1 * b1 + k2 * b2, 0, 1)
    return Image.fromarray((out * 255).astype(np.uint8))


def annotate(img, cam, items, scale=1.0):
    """items = [(文字, (x, y, z))] を框の投影で重ねる（どこに何があるか）"""
    W, H = img.size
    d = ImageDraw.Draw(img)
    f = font(int(20 * scale))
    for txt, pt in items:
        p = K.project(cam, pt, W, H)
        if not p or not (0 <= p[0] < W and 0 <= p[1] < H):
            continue
        x, y = p
        d.line((x, y, x, y - 34 * scale), fill=(255, 255, 255), width=2)
        d.ellipse((x - 4, y - 4, x + 4, y + 4), outline=(255, 255, 255), width=2)
        tw = d.textlength(txt, font=f)
        d.rectangle((x - tw / 2 - 6, y - 34 * scale - 28 * scale, x + tw / 2 + 6, y - 34 * scale), fill=(10, 8, 20))
        d.text((x - tw / 2, y - 34 * scale - 26 * scale), txt, fill=(255, 255, 255), font=f)
    return img


def _lab(rgb):
    c = rgb.astype(np.float32) / 255.0
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    X = c[..., 0] * 0.4124 + c[..., 1] * 0.3576 + c[..., 2] * 0.1805
    Y = c[..., 0] * 0.2126 + c[..., 1] * 0.7152 + c[..., 2] * 0.0722
    Z = c[..., 0] * 0.0193 + c[..., 1] * 0.1192 + c[..., 2] * 0.9505
    def f(t):
        return np.where(t > 0.008856, np.cbrt(t), 7.787 * t + 16.0 / 116.0)
    fx, fy, fz = f(X / 0.9505), f(Y), f(Z / 1.089)
    return 116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)


def glow_stats(beauty_path, mask_path, ring_px=14):
    """発光の読め方: 型抜きの中の L*・彩度 C*・白飛び（L* > 95）の割合と、まわりの輪（ring_px）との L* の差"""
    if not (os.path.exists(beauty_path) and os.path.exists(mask_path)):
        return None
    im = Image.open(beauty_path).convert("RGB")
    mk = Image.open(mask_path).convert("L").resize(im.size, Image.NEAREST)
    m = np.asarray(mk) > 127
    if m.sum() < 20:
        return {"px": int(m.sum())}
    L, a, b = _lab(np.asarray(im))
    C = np.hypot(a, b)
    dil = np.asarray(mk.filter(ImageFilter.MaxFilter(2 * ring_px + 1))) > 127
    ring = dil & ~m
    out = {"px": int(m.sum()), "L": float(L[m].mean()), "C": float(C[m].mean()), "blown": float((L[m] > 95).mean()),
           "L_ring": float(L[ring].mean()) if ring.any() else None}
    out["dL"] = out["L"] - out["L_ring"] if out["L_ring"] is not None else None
    # C-2N 直し 2（CC）: 色相（Lab の a・b の平均の角度・度）= コアの色がチームの青と見分けられるか（批評 p18）
    out["h"] = float(np.degrees(np.arctan2(b[m].mean(), a[m].mean())) % 360.0)
    return out


def mask_stats(path):
    a = np.asarray(Image.open(path).convert("L")).astype(np.float32) / 255.0
    m = a > 0.5
    H, W = m.shape
    frac = float(m.mean())
    if not m.any():
        return {"frac": 0.0, "bbox": None}
    ys, xs = np.nonzero(m)
    return {"frac": frac, "bbox": [round(100 * xs.min() / W), round(100 * xs.max() / W), round(100 * ys.min() / H), round(100 * ys.max() / H)],
            "rows_top": round(100 * ys.min() / H), "rows_bot": round(100 * ys.max() / H)}


def analytic_core(board, cam):
    """走行の框からコアの頂へ引いた線の上で、遮る物（箱・柱）の頂の仰角とコアの頂の仰角を比べる（描いた絵の証人）"""
    core = getattr(board, "core", None)
    if not core:
        return None
    cx, cy, cz = cam["loc"]
    tx, ty, tz = core["x"], core["y"], core["z"] + core["h"]
    dist = math.hypot(tx - cx, ty - cy)
    el_core = math.degrees(math.atan2(tz - cz, dist))
    worst = (-90.0, None)
    for s in board.solids:
        if s.get("core"):
            continue
        # 線分と多角形の交わり（2D）
        hit = _seg_poly_hit((cx, cy), (tx, ty), s["pts"])
        if hit is None:
            continue
        dd = math.hypot(hit[0] - cx, hit[1] - cy)
        if dd < 0.5:
            continue
        el = math.degrees(math.atan2(s["z1"] - cz, dd))
        if el > worst[0]:
            worst = (el, s["name"], dd, s["z1"])
    # 床（台地・橋）の高まりも遮る: ラスタの上を歩く
    R = board._R
    n = int(dist / 1.0)
    for k in range(1, n):
        t = k / n
        x, y = cx + (tx - cx) * t, cy + (ty - cy) * t
        i, j = int((x - R["x0"]) / R["res"]), int((y - R["y0"]) / R["res"])
        if 0 <= i < R["nx"] and 0 <= j < R["ny"] and R["top"][j, i] > -1e8:
            z = R["top"][j, i]
            el = math.degrees(math.atan2(z - cz, dist * t))
            if el > worst[0] and dist * t > 2.0:
                worst = (el, "床 %s" % R["cls"][j, i], dist * t, float(z))
    top_edge = cam["pitch"] + math.degrees(math.atan(math.tan(math.radians(cam["hfov"]) / 2) * 9 / 16))
    return {"dist": dist, "el_core_top": el_core, "el_block": worst[0], "block": worst[1:], "visible": el_core > worst[0],
            "in_frame": el_core <= top_edge, "screen_top_el": top_edge}


def _seg_poly_hit(a, b, pts):
    best = None
    n = len(pts)
    for i in range(n):
        p, q = pts[i], pts[(i + 1) % n]
        h = _seg_seg(a, b, p, q)
        if h is not None:
            d = math.hypot(h[0] - a[0], h[1] - a[1])
            if best is None or d < best[0]:
                best = (d, h)
    return best[1] if best else None


def _seg_seg(a, b, c, d):
    r = (b[0] - a[0], b[1] - a[1])
    s = (d[0] - c[0], d[1] - c[1])
    den = r[0] * s[1] - r[1] * s[0]
    if abs(den) < 1e-12:
        return None
    t = ((c[0] - a[0]) * s[1] - (c[1] - a[1]) * s[0]) / den
    u = ((c[0] - a[0]) * r[1] - (c[1] - a[1]) * r[0]) / den
    if 0 <= t <= 1 and 0 <= u <= 1:
        return (a[0] + t * r[0], a[1] + t * r[1])
    return None


COL = {"FLOOR": (40, 40, 62), "ROAD": (92, 92, 128), "PLAZA": (78, 76, 112), "GRASS": (50, 70, 44), "BRIDGE": (120, 118, 150),
       "CLIFF": (60, 54, 70), "BASE_A": (40, 80, 170), "BASE_B": (170, 40, 70), "SUB": (110, 90, 150), "RELAY": (80, 130, 160),
       "RES": (60, 140, 120), "ARENA": (66, 62, 98)}     # C-2N-B: 闘技場の床（クレーターの床・z −5.9）


def draw_map(board, path, title, px_per_m=2.0, extra_lines=()):
    R = board._R
    top, cls = R["top"], R["cls"]
    ny, nx = top.shape
    W, H = int(nx * R["res"] * px_per_m), int(ny * R["res"] * px_per_m)
    img = np.zeros((ny, nx, 3), np.uint8)
    img[:] = (14, 12, 22)
    for k, c in COL.items():
        img[cls == k] = c
    # 高さの陰影（高い所を明るく）
    walk = top > -1e8
    if walk.any():
        zmin, zmax = float(top[walk].min()), float(top[walk].max())
        if zmax - zmin > 0.5:
            sh = ((top - zmin) / (zmax - zmin) * 50).clip(0, 50)
            img = np.where(walk[..., None], np.clip(img.astype(np.int32) + sh[..., None].astype(np.int32), 0, 255), img).astype(np.uint8)
    im = Image.fromarray(img[::-1]).resize((W, H), Image.NEAREST)
    d = ImageDraw.Draw(im)

    def P(x, y):
        return ((x - R["x0"]) * px_per_m, H - (y - R["y0"]) * px_per_m)
    for s in board.solids:
        pts = [P(*p) for p in s["pts"]]
        d.polygon(pts, fill=(170, 160, 200) if s.get("core") else (150, 140, 175), outline=(20, 18, 30))
    cols = {"main": (255, 230, 120), "flank": (120, 220, 255), "fwd": (140, 255, 160)}
    f = font(15)
    for rt in board.routes:
        if rt["team"] != "A":
            continue
        pts = [P(p[0], p[1]) for p in rt["pts"]]
        d.line(pts, fill=cols.get(rt["kind"], (255, 255, 255)), width=3)
    for s in board.sites:
        x, y = P(s["x"], s["y"])
        c = {"A": (80, 150, 255), "B": (255, 80, 110)}.get(s["team"], (230, 230, 240))
        d.ellipse((x - 7, y - 7, x + 7, y + 7), fill=c, outline=(0, 0, 0))
        d.text((x + 9, y - 9), s["label"], fill=(255, 255, 255), font=f)
    for c in board.cams:
        if c["kind"] != "drive":
            continue
        x, y = P(c["machine"][0], c["machine"][1])
        a = math.radians(c["yaw"])
        for da in (-44, 44):
            b = a + math.radians(da)
            d.line((x, y, x + 60 * math.cos(b), y - 60 * math.sin(b)), fill=(255, 255, 255), width=1)
        d.ellipse((x - 5, y - 5, x + 5, y + 5), fill=(255, 255, 255))
        d.text((x + 8, y + 4), "視点 " + c["name"], fill=(255, 255, 255), font=f)
    # 目盛り・北
    x0, y0 = 30, H - 40
    d.line((x0, y0, x0 + 100 * px_per_m, y0), fill=(255, 255, 255), width=3)
    d.text((x0, y0 - 24), "100 m", fill=(255, 255, 255), font=f)
    d.text((W - 60, 20), "N ↑", fill=(255, 255, 255), font=font(22))
    d.text((20, 14), title, fill=(255, 255, 255), font=font(22))
    for k, t in enumerate(extra_lines):
        d.text((20, 44 + 22 * k), t, fill=(220, 220, 235), font=f)
    im.save(path)
    return path


def frame_L(img_path, sky_mask_path=None, excl=()):
    """框の平均の明るさ L*（空と excl の型抜き〔チームの色など〕を除く）と、暗く潰れた画素（L* < 12）の割合"""
    im = Image.open(img_path).convert("RGB")
    L, a, b = _lab(np.asarray(im))
    m = np.ones(L.shape, bool)
    for mp in ((sky_mask_path,) + tuple(excl)):
        if mp and os.path.exists(mp):
            mk = np.asarray(Image.open(mp).convert("L").resize(im.size, Image.NEAREST).filter(ImageFilter.MaxFilter(5))) > 127
            m &= ~mk
    if not m.any():
        return None
    return {"L": float(L[m].mean()), "dark": float((L[m] < 12).mean()), "L_p10": float(np.percentile(L[m], 10))}


def pair_stats(pa, pb, ska, skb, ta=None, tb=None):
    """青の框と赤の対応する框: 平均の明るさの差（%・空とチームの色を除く）と、赤の框を左右反転して重ねたときの差（L* の平均の絶対値）"""
    fa, fb = frame_L(pa, ska, (ta,) if ta else ()), frame_L(pb, skb, (tb,) if tb else ())
    if not fa or not fb:
        return None
    A = _lab(np.asarray(Image.open(pa).convert("RGB")))[0]
    B = _lab(np.asarray(Image.open(pb).convert("RGB").transpose(Image.FLIP_LEFT_RIGHT)))[0]
    return {"LA": fa["L"], "LB": fb["L"], "diff_pct": 100.0 * (fb["L"] - fa["L"]) / max(fa["L"], 1e-6),
            "flip_mad": float(np.abs(A - B).mean()), "darkA": fa["dark"], "darkB": fb["dark"]}


def struct_L(img_path, mask_path):
    """構造物の面（型抜き struct）の画素の L*: 中央値・p10・p25 と、L* 20 未満の画素の割合（日の当たらない面が読めるか = 敵対的レビュー n1）"""
    if not (os.path.exists(img_path) and os.path.exists(mask_path)):
        return None
    im = Image.open(img_path).convert("RGB")
    mk = np.asarray(Image.open(mask_path).convert("L").resize(im.size, Image.NEAREST).filter(ImageFilter.MinFilter(3))) > 127
    if mk.sum() < 50:
        return None
    L = _lab(np.asarray(im))[0][mk]
    return {"med": float(np.median(L)), "p10": float(np.percentile(L, 10)), "p25": float(np.percentile(L, 25)),
            "dark20": float((L < 20).mean()), "px": int(mk.sum()), "frac": float(mk.mean())}


def road_L(img_path, road_mask_path):
    """道（ROAD・PLAZA・FLOOR）の画素の L*: 中央値と 75 パーセンタイル（日向の道 ≒ 上側）"""
    if not (os.path.exists(img_path) and os.path.exists(road_mask_path)):
        return None
    im = Image.open(img_path).convert("RGB")
    mk = np.asarray(Image.open(road_mask_path).convert("L").resize(im.size, Image.NEAREST).filter(ImageFilter.MinFilter(3))) > 127
    if mk.sum() < 50:
        return None
    L = _lab(np.asarray(im))[0][mk]
    return {"med": float(np.median(L)), "p75": float(np.percentile(L, 75)), "p25": float(np.percentile(L, 25)), "px": int(mk.sum())}
