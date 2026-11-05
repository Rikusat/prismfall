# -*- coding: utf-8 -*-
"""xgear_cam_measure.py — 🔴 v200 §3: カメラの構図を数で読む（地平線の高さ / 自機の幅の比 / 自機の中心）。

  3 つの独立した読み:
    --ref <png>      理想画（concept/ref/hud_prismfall_ref.png）から比を読む。画素を複製せず、比だけ。
    --log + --shots  試合・部屋の枚ごとに、[CAM] 行（エンジンの射影）を読んで理想画の比と並べる。
    --blink          xgear.CamBodyBlinkSec の A-B で、自機の画素を射影と独立に測る（2 本目の計器）。

  🔴 エンジンの射影だけだと「計器が計器を確かめる」になる。自機の幅と中心は A-B の差分画素で、
     地平線は枚の行プロファイルで、射影と別の経路からも読む（docs/56 / memory: two-independent-measures）。

  使い方:
    py -3 tools/xgear_cam_measure.py --ref concept/ref/hud_prismfall_ref.png [--overlay out.png]
    py -3 tools/xgear_cam_measure.py --log XGear5.log --shots <dir> [--overlay-dir <dir>] [--label before]
    py -3 tools/xgear_cam_measure.py --log XGear5.log --blink <dir> [--overlay-dir <dir>]
"""
from __future__ import annotations

import argparse
import glob
import io
import math
import os
import re
import sys

from PIL import Image, ImageDraw

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

# 🔴 理想画（1672x941）を拡大して読んだ座標（v200）。IDEAL はここから計算する（比を手で書き写さない）。
REF_SIZE = (1672, 941)
REF_POINTS = dict(left=(448, 810), right=(1240, 855), top=(865, 446), rear=(843, 799), horizon_y=357)
IDEAL = dict(horizon=REF_POINTS["horizon_y"] / REF_SIZE[1] * 100.0,
             width=(REF_POINTS["right"][0] - REF_POINTS["left"][0]) / REF_SIZE[0] * 100.0,
             cx=(REF_POINTS["right"][0] + REF_POINTS["left"][0]) / 2.0 / REF_SIZE[0] * 100.0,
             cy=(REF_POINTS["top"][1] + REF_POINTS["right"][1]) / 2.0 / REF_SIZE[1] * 100.0)

# 🔴 v201: [CAM] は項目ごとに読む（1 本の正規表現だと、行に項目を足すたびに全部 0 件になる = 黙って測れなくなる）。
#   必須の項目が 1 つでも読めない行は捨てずに数える（parse_cam の bad）。任意の項目（v201 で足した分）は無ければ None。
_F = r"(-?[\d.]+)"
CAM_FIELDS = [   # (キー, 正規表現, 必須)
    ("t", r"\[CAM\] t=" + _F, True), ("chase", r" chase=(\d)", True), ("preset", r" preset=(-?\d)", True), ("stage", r" 段=(\d)", True),
    ("arm", r" arm=" + _F + "m", True), ("dist", r" 実距離=" + _F + "m", True), ("back", r" 奥=" + _F + "m", True),
    ("up", r" 上=" + _F + "m", True), ("over", r" 機体上=" + _F + "m", True), ("hit", r" 衝突=(\d)", True),
    ("armp", r" 腕=" + _F, True), ("lift", r" Lift=" + _F, True), ("view", r" 視線=" + _F, True), ("fov", r" FOV=" + _F, True),
    ("sp", r" 速=" + _F, True), ("vmax", r" vmax=" + _F, True), ("idle", r" idle=(\d)", True),
    ("hor", r" 地平線=" + _F + "%", True), ("width", r" 幅=" + _F + "%", True), ("span", r" W=" + _F + "m", True),
    ("imm", r" IMM=(\d)", True), ("campitch", r" CamPitch=(-?\d+)", True), ("rift", r" Rift=" + _F, True), ("lid", r" Lid=" + _F, True),
    ("king", r" King=" + _F, True), ("boss", r" Boss=" + _F, True), ("lean", r" Lean=" + _F, True), ("rear", r" Rear=(\d)", True),
    ("lock", r" Lock=(\d)", True), ("vuln", r" Vuln=(\d)", True),
    # v201 で足した項目（v200 のログには無い）
    ("height", r" 高さ=" + _F + "m", False), ("lag", r" lag=" + _F + "s", False), ("comp", r" comp=" + _F + r"\(", False),
    ("compcm", r" comp=[-\d.]+\(" + _F + "cm", False), ("real", r" 実速=" + _F, False),
    ("fovmin", r" 幅域=" + _F + "-", False), ("fovmax", r" 幅域=[-\d.]+-" + _F, False),
    # v201 §0 追記: エイムに付随するピッチ
    ("aimx", r" Aim=\(" + _F + "%", False), ("aimy", r" Aim=\([-\d.]+%," + _F + "%", False), ("aimsrc", r" 源=(-?\d)", False),
    ("aimp", r" 追従=" + _F, False), ("aimt", r" 目標=" + _F, False), ("topel", r" 上端=" + _F + "度", False),
    ("d25", r" 25m可視=" + _F + "m", False),
]
CAM_FIELDS = [(k, re.compile(p), req) for k, p, req in CAM_FIELDS]
RE_CAM_MAP = re.compile(r" map=(\S+)")
RE_CAM_XY = re.compile(r" 中心=\(" + _F + r"%," + _F + r"%\)")
RE_CAM_FN = re.compile(r" 上下=\(" + _F + r"%," + _F + r"%\)")
CAM_BAD = [0]   # 必須の項目が読めなかった [CAM] 行の数（0 でないなら計器と道具が食い違っている）
RE_SHOT = re.compile(r"shot_(\d+)_t([\d.]+)\.png$")
RE_BLINK = re.compile(r"\[CAM-BLINK\] t=([\d.]+) Body=(\S+)")


def parse_cam_line(line):
    if "[CAM] t=" not in line:
        return None
    d = {}
    for k, rx, req in CAM_FIELDS:
        m = rx.search(line)
        if m:
            d[k] = float(m.group(1))
        elif req:
            return False
        else:
            d[k] = None
    mm, mx, mf = RE_CAM_MAP.search(line), RE_CAM_XY.search(line), RE_CAM_FN.search(line)
    if not (mm and mx and mf):
        return False
    d["map"] = mm.group(1)
    d["cx"], d["cy"] = float(mx.group(1)), float(mx.group(2))
    d["far"], d["near"] = float(mf.group(1)), float(mf.group(2))
    return d


def parse_cam(path):
    """[CAM] 行を順番どおりに読む（部屋はマップごとに t が巻き戻るので順番を保つ）。"""
    out = []
    CAM_BAD[0] = 0
    with io.open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            d = parse_cam_line(line)
            if d is None:
                continue
            if d is False:
                CAM_BAD[0] += 1
                continue
            out.append(d)
    if CAM_BAD[0]:
        print("[CAM] 🔴 読めなかった [CAM] 行 %d 本（計器の書式と道具が食い違っている）: %s" % (CAM_BAD[0], path))
    return out


def nearest(cams, t, mapname=None):
    """t に最も近い [CAM]。マップを指定すれば、そのマップの最後の連続区間だけを見る。"""
    pool = cams
    if mapname:
        last = [i for i, c in enumerate(cams) if mapname in c["map"]]
        if not last:
            return None
        end = last[-1]
        st = end
        while st > 0 and mapname in cams[st - 1]["map"] and cams[st - 1]["t"] <= cams[st]["t"]:
            st -= 1
        pool = cams[st:end + 1]
    return min(pool, key=lambda c: abs(c["t"] - t)) if pool else None


def luminance_rows(im, x0=0.25, x1=0.75):
    W, H = im.size
    g = im.convert("L").crop((int(W * x0), 0, int(W * x1), H)).resize((1, H), Image.BOX)
    return [g.getpixel((0, y)) for y in range(H)]


def horizon_from_pixels(im, predicted=None, band=10.0, x0=0.25, x1=0.75):
    """🔴 射影と独立な地平線の読み: 列平均の行プロファイルで、上下の差が最大の行。

    predicted があれば ±band[%] の帯の中だけを見る（遠景の山の稜線を拾わないため）。
    """
    H = im.size[1]
    rows = luminance_rows(im, x0, x1)
    win = max(4, H // 90)
    lo, hi = win, H - win
    if predicted is not None:
        lo = max(win, int((predicted - band) / 100.0 * H))
        hi = min(H - win, int((predicted + band) / 100.0 * H))
    best, by = -1.0, None
    for y in range(lo, hi):
        up = sum(rows[y - win:y]) / win
        dn = sum(rows[y:y + win]) / win
        d = abs(dn - up)
        if d > best:
            best, by = d, y
    return (by / H * 100.0 if by is not None else None), best


def components(mask, W, H):
    """4 近傍の連結成分（面積の大きい順）。mask = bytearray（W*H）。"""
    seen = bytearray(W * H)
    comps = []
    for i in range(W * H):
        if not mask[i] or seen[i]:
            continue
        stack = [i]
        seen[i] = 1
        n, x0, x1, y0, y1, sx, sy = 0, W, -1, H, -1, 0, 0
        while stack:
            p = stack.pop()
            y, x = divmod(p, W)
            n += 1
            sx += x
            sy += y
            x0, x1, y0, y1 = min(x0, x), max(x1, x), min(y0, y), max(y1, y)
            for q, ok in ((p - 1, x > 0), (p + 1, x < W - 1), (p - W, y > 0), (p + W, y < H - 1)):
                if ok and mask[q] and not seen[q]:
                    seen[q] = 1
                    stack.append(q)
        comps.append(dict(n=n, x0=x0, x1=x1, y0=y0, y1=y1, mx=sx / n, my=sy / n))
    comps.sort(key=lambda c: -c["n"])
    return comps


def measure_ref(path, overlay=None):
    """理想画の比。🔴 閾値の連結成分では自機を分離できない（v200 実測: 暗い胴で翼が割れて幅 27.2% と出る /
    閾値を下げると敵機・PE・路面の反射と繋がる = 外接が帯いっぱい）。絵なので計器にしない。
    **拡大して読んだ座標**（REF_POINTS）から比を出し、重ね描きで読みを確かめられるようにする。"""
    im = Image.open(path).convert("RGB")
    W, H = im.size
    p = REF_POINTS
    width = (p["right"][0] - p["left"][0]) / W * 100.0
    cx = (p["right"][0] + p["left"][0]) / 2.0 / W * 100.0
    top, bot = p["top"][1] / H * 100.0, p["right"][1] / H * 100.0
    hor = p["horizon_y"] / H * 100.0
    print("[CAM-REF] 理想画 %s (%dx%d) ｜ 🔴 目読の座標（拡大して読んだ）: 左翼 %s / 右翼 %s / 機首 %s / 後端 %s / 地平線 y=%d"
          % (os.path.basename(path), W, H, p["left"], p["right"], p["top"], p["rear"], p["horizon_y"]))
    print("[CAM-REF]   地平線 %.1f%% ｜ 自機の幅 %.1f%% ｜ 自機の中心 x %.1f%% ｜ 上下 %.1f〜%.1f%%（外接箱の中心 %.1f%%）｜ 後端 %.1f%%"
          % (hor, width, cx, top, bot, (top + bot) / 2.0, p["rear"][1] / H * 100.0))
    if overlay:
        d = ImageDraw.Draw(im)
        d.line([(0, p["horizon_y"]), (W, p["horizon_y"])], fill=(255, 255, 0), width=2)
        d.rectangle([p["left"][0], p["top"][1], p["right"][0], p["right"][1]], outline=(0, 255, 0), width=2)
        im.save(overlay)
    return dict(horizon=hor, width=width, cx=cx, cy=(top + bot) / 2.0, top=top, bot=bot)


def machine_px(im, c, thresh=70):
    """🔴 枚の中の自機を画素で読む（暗い地面の上の発光部の外接）。射影の差し渡しと独立な読み。

    自機は見た目スピンで回るので、差し渡し（射影）と枚の中の外接は向きで食い違う。理想画の幅は
    枚の中の外接（左右の翼端）なので、比べるならこの値。射影の箱の周りだけを見る（他機の光を拾わない）。
    """
    W, H = im.size
    g = im.convert("L").resize((W // 2, H // 2), Image.BOX)
    w, h = g.size
    px = g.load()
    halfw = max(c["width"], 10.0) * 0.85
    x0 = max(0, int((c["cx"] - halfw) / 100.0 * w))
    x1 = min(w, int((c["cx"] + halfw) / 100.0 * w))
    y0 = max(0, int((min(c["far"], c["cy"]) - 6.0) / 100.0 * h))
    y1 = h
    y0 = max(y0, int((c["hor"] + 4.0) / 100.0 * h))
    mask = bytearray(w * h)
    for y in range(y0, y1):
        for x in range(x0, x1):
            if x < w * 0.13 and y > h * 0.91:     # HUD 左下
                continue
            if px[x, y] >= thresh:
                mask[y * w + x] = 1
    comps = [o for o in components(mask, w, h) if o["n"] >= 12]
    if not comps:
        return None
    xa = min(o["x0"] for o in comps)
    xb = max(o["x1"] for o in comps)
    ya = min(o["y0"] for o in comps)
    yb = max(o["y1"] for o in comps)
    return dict(width=(xb - xa + 1) / w * 100.0, cx=(xa + xb + 1) / 2.0 / w * 100.0,
                top=ya / h * 100.0, bot=(yb + 1) / h * 100.0, clipped=(yb + 1 >= h))


def row(label, c, pxh=None, mp=None):
    return ("%-22s t=%6.1f 段%d %s 速 %5.2f(%s) FOV %5.1f 視線 %6.1f° ｜ 地平線 %5.1f%%%s ｜ 幅 %5.1f%% W=%.2fm%s ｜ 中心 (%5.1f%%,%5.1f%%) ｜ 上下 %5.1f〜%5.1f%% ｜ 距離 %.2fm 上 %.2fm 衝突%d%s"
            % (label, c["t"], c["stage"], c["map"].replace("XGear_", ""), c["sp"], "idle" if c["idle"] else "入力", c["fov"], c["view"],
               c["hor"], (" (画素 %.1f%%)" % pxh) if pxh is not None else "", c["width"], c["span"],
               (" 画素 幅 %.1f%% 上下 %.1f〜%.1f%%%s" % (mp["width"], mp["top"], mp["bot"], " 下端で切れる" if mp["clipped"] else "")) if mp else " 画素 なし",
               c["cx"], c["cy"], c["far"], c["near"],
               c["dist"], c["up"], c["hit"], " 🔴IMM" if c["imm"] else ""))


def overlay_frame(src, dst, c, ideal=True):
    im = Image.open(src).convert("RGB")
    W, H = im.size
    d = ImageDraw.Draw(im)
    y = c["hor"] / 100 * H
    d.line([(0, y), (W, y)], fill=(255, 255, 0), width=1)
    x0 = (c["cx"] - c["width"] / 2) / 100 * W
    x1 = (c["cx"] + c["width"] / 2) / 100 * W
    y0 = c["far"] / 100 * H
    y1 = c["near"] / 100 * H
    d.rectangle([x0, y0, x1, y1], outline=(0, 255, 0), width=1)
    r = 5
    d.ellipse([c["cx"] / 100 * W - r, c["cy"] / 100 * H - r, c["cx"] / 100 * W + r, c["cy"] / 100 * H + r], outline=(0, 255, 0))
    if ideal:
        yi = IDEAL["horizon"] / 100 * H
        d.line([(0, yi), (W, yi)], fill=(255, 0, 255), width=1)
        xi0 = (IDEAL["cx"] - IDEAL["width"] / 2) / 100 * W
        xi1 = (IDEAL["cx"] + IDEAL["width"] / 2) / 100 * W
        yc = IDEAL["cy"] / 100 * H
        d.line([(xi0, yc), (xi1, yc)], fill=(255, 0, 255), width=1)
    os.makedirs(os.path.dirname(dst) or ".", exist_ok=True)
    im.save(dst)


def measure_shots(log, shots, overlay_dir=None, label="", mapname=None):
    cams = parse_cam(log)
    print("[CAM-SHOTS] %s ｜ [CAM] %d 行 ｜ 枚 %s" % (label, len(cams), shots))
    if not cams:
        print("[CAM-SHOTS] 🔴 [CAM] 行が 0 件（計器が走っていない）")
        return []
    print("  理想画の比: 地平線 %.1f%% / 幅 %.1f%% / 中心 (%.1f%%, %.1f%%)" % (IDEAL["horizon"], IDEAL["width"], IDEAL["cx"], IDEAL["cy"]))
    res = []
    for p in sorted(glob.glob(os.path.join(shots, "shot_*.png"))):
        m = RE_SHOT.search(os.path.basename(p))
        if not m:
            continue
        t = float(m.group(2))
        c = nearest(cams, t, mapname)
        if not c:
            print("  🔴 %s に対応する [CAM] なし" % os.path.basename(p))
            continue
        im = Image.open(p).convert("RGB")
        pxh, _ = horizon_from_pixels(im, predicted=c["hor"], band=8.0)
        mp = machine_px(im, c)
        print("  " + row(os.path.basename(p)[:-4], c, pxh, mp))
        res.append(dict(c, shot=os.path.basename(p), pxh=pxh, px=mp))
        if overlay_dir:
            overlay_frame(p, os.path.join(overlay_dir, "%s_%s" % (label or "x", os.path.basename(p))), c)
    return res


def measure_blink(log, shots, overlay_dir=None, label="", thresh=24, mapname=None):
    """🔴 同じランの A-B: Body あり / なし の差分から、自機の幅と中心を画素で測る。"""
    cams = parse_cam(log)
    toggles = []
    with io.open(log, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            m = RE_BLINK.search(line)
            if m:
                toggles.append((float(m.group(1)), m.group(2)))
    if not toggles:
        print("[CAM-BLINK] 🔴 [CAM-BLINK] 行が 0 件（計器が走っていない）")
        return []
    # マップの再読込で t が巻き戻るので、最後の増加区間だけを使う
    st = 0
    for i in range(1, len(toggles)):
        if toggles[i][0] < toggles[i - 1][0]:
            st = i
    toggles = toggles[st:]

    def state(t):
        s = None
        for tt, v in toggles:
            if tt <= t:
                s = v
            else:
                break
        return s

    frames = []
    for p in sorted(glob.glob(os.path.join(shots, "shot_*.png"))):
        m = RE_SHOT.search(os.path.basename(p))
        if m:
            t = float(m.group(2))
            frames.append((t, p, state(t)))
    frames.sort()
    out = []
    print("[CAM-BLINK] %s ｜ 枚 %d ｜ 切替 %d 回" % (label, len(frames), len(toggles)))
    for a, b in zip(frames, frames[1:]):
        if a[2] is None or b[2] is None or a[2] == b[2]:
            continue
        show, hide = (a, b) if a[2] == "出す" else (b, a)
        ia = Image.open(show[1]).convert("RGB")
        ib = Image.open(hide[1]).convert("RGB")
        W, H = ia.size
        pa, pb = ia.load(), ib.load()
        mask = bytearray(W * H)
        # 🔴 動いている bot や弾の差分を拾わない: 射影の周りの窓だけを見る（窓の外に出た差分は「混入」として数を出す）
        cam0 = nearest(cams, show[0], mapname)
        wx0, wx1, wy0 = 0, W, 0
        if cam0:
            hw = cam0["width"] * 0.75 + 4.0
            wx0 = max(0, int((cam0["cx"] - hw) / 100.0 * W))
            wx1 = min(W, int((cam0["cx"] + hw) / 100.0 * W))
            wy0 = max(0, int((min(cam0["far"], cam0["cy"]) - 8.0) / 100.0 * H))
        for y in range(wy0, H):
            for x in range(wx0, wx1):
                ra, ga, ba = pa[x, y]
                rb, gb, bb = pb[x, y]
                if abs(ra - rb) + abs(ga - gb) + abs(ba - bb) >= thresh:
                    mask[y * W + x] = 1
        # 🔴 差分の最大成分 = 自機。成分の総数は「他に動いた物がどれだけ混ざったか」の指標。
        comps = components(mask, W, H)
        total = sum(c["n"] for c in comps)
        c = comps[0] if comps else None
        cam = nearest(cams, show[0], mapname)
        if not c or not cam:
            print("  🔴 差分なし t=%.1f / %.1f" % (show[0], hide[0]))
            continue
        # 同じ箱に入る小さな成分も合わせて外接箱を取る（機体の翼は発光部で分断されることがある）
        xa, xb, ya, yb = c["x0"], c["x1"], c["y0"], c["y1"]
        for o in comps[1:]:
            if o["n"] >= 40 and o["x1"] >= xa - 60 and o["x0"] <= xb + 60 and o["y1"] >= ya - 60 and o["y0"] <= yb + 60:
                xa, xb, ya, yb = min(xa, o["x0"]), max(xb, o["x1"]), min(ya, o["y0"]), max(yb, o["y1"])
        wid = (xb - xa + 1) / W * 100.0
        cx = (xa + xb + 1) / 2.0 / W * 100.0
        top, bot = ya / H * 100.0, (yb + 1) / H * 100.0
        print("  あり t=%6.1f / なし t=%6.1f ｜ 差分 %6d 画素（最大成分 %6d = %.0f%%）｜ 🟦 画素: 幅 %5.1f%% 中心 x %5.1f%% 上下 %5.1f〜%5.1f%%（外接箱の中心 %5.1f%%）｜ 🟩 射影: 幅 %5.1f%% 中心 (%5.1f%%,%5.1f%%) 上下 %5.1f〜%5.1f%%"
              % (show[0], hide[0], total, c["n"], 100.0 * c["n"] / max(1, total), wid, cx, top, bot, (top + bot) / 2.0,
                 cam["width"], cam["cx"], cam["cy"], cam["far"], cam["near"]))
        out.append(dict(width_px=wid, cx_px=cx, top=top, bot=bot, width=cam["width"], cx=cam["cx"], cy=cam["cy"], far=cam["far"], near=cam["near"], t=show[0]))
        if overlay_dir:
            os.makedirs(overlay_dir, exist_ok=True)
            d = ImageDraw.Draw(ia)
            d.rectangle([xa, ya, xb, yb], outline=(0, 160, 255), width=1)
            x0 = (cam["cx"] - cam["width"] / 2) / 100 * W
            x1 = (cam["cx"] + cam["width"] / 2) / 100 * W
            d.rectangle([x0, cam["far"] / 100 * H, x1, cam["near"] / 100 * H], outline=(0, 255, 0), width=1)
            ia.save(os.path.join(overlay_dir, "%s_blink_t%.1f.png" % (label or "x", show[0])))
    return out


def pct(v, p):
    v = sorted(v)
    return v[min(len(v) - 1, int(len(v) * p))]


def measure_stats(log, label="", t0=3.0, mapname=None, stage=None):
    """試合全体の分布（[CAM] は毎秒 1 行）。枚 3 枚だけだと、その瞬間の状態（壁際・被弾）に引かれる。"""
    cams = [c for c in parse_cam(log) if c["t"] >= t0 and not c["imm"]]
    if mapname:
        cams = [c for c in cams if mapname in c["map"]]
    if stage:
        cams = [c for c in cams if int(c["stage"]) == stage]
    if not cams:
        print("[CAM-STATS] %s 🔴 [CAM] 行が 0 件" % label)
        return None
    def trio(k):
        v = [c[k] for c in cams]
        return "%.1f（p10 %.1f / p90 %.1f）" % (pct(v, 0.5), pct(v, 0.1), pct(v, 0.9))
    n = len(cams)
    print("[CAM-STATS] %-14s n=%3d ｜ 地平線 %s ｜ 幅 %s ｜ 中心 y %s ｜ 距離 %s ｜ 速 %s ｜ FOV %s ｜ |x-50| p90 %.1f ｜ 中心が画面外 %d%% ｜ 下端が画面外 %d%% ｜ 衝突 %d%%"
          % (label, n, trio("hor"), trio("width"), trio("cy"), trio("dist"), trio("sp"), trio("fov"),
             pct([abs(c["cx"] - 50.0) for c in cams], 0.9),
             100 * sum(1 for c in cams if c["cy"] > 100.0) // n,
             100 * sum(1 for c in cams if c["near"] > 100.0) // n,
             100 * sum(1 for c in cams if c["hit"]) // n))
    return cams


RE_AIMP = re.compile(r"\[AIM-PITCH\] 位相 (\d) t=([\d.]+) カーソル y=([\d.]+)% 源=(-?\d) ｜ 追従 \+?(-?[\d.]+)度（目標 \+?(-?[\d.]+)）｜ 視線 (-?[\d.]+)度 FOV ([\d.]+)"
                     r" ｜ 画面上端の仰角 (-?[\d.]+)度 ｜ 25m の点が画面に入る距離 (-?[\d.]+)m.*カメラ高 (-?[\d.]+)m 速 ([\d.]+)")


def measure_aim(log, label=""):
    """🔴 v201 §0 追記: エイム追従のリグ（[AIM-PITCH] 位相）を読み、25m が画面に入る距離を 2 通りで並べる。

    ① エンジンの射影の走査（ログの値）② 式: (25 − カメラ高) / tan(画面上端の仰角)。上端の仰角 = 視線 + 垂直画角/2 でも検算する。
    """
    rows = []
    with io.open(log, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            m = RE_AIMP.search(line)
            if m:
                rows.append([float(v) for v in m.groups()])
    print("[CAM-AIM] %s ｜ [AIM-PITCH] 位相 %d 行" % (label, len(rows)))
    if not rows:
        print("[CAM-AIM] 🔴 位相の行が 0 件（リグが走っていない / AutoPilot 1 だと人間の経路を通らない）")
        return []
    out = []
    for ph, t, y, src, follow, tgt, view, fov, topel, d25, camh, sp in rows:
        vhalf = math.degrees(math.atan(math.tan(math.radians(fov / 2.0)) * 9.0 / 16.0))
        top2 = view + vhalf
        d_formula = (25.0 - camh) / math.tan(math.radians(topel)) if topel > 0.5 else float("inf")
        print("  位相 %d カーソル y=%4.1f%% 源=%d ｜ 追従 +%4.1f°（目標 +%4.1f）｜ 視線 %5.1f° FOV %5.1f ｜ 上端 %5.1f°（視線+画角/2 = %5.1f°）"
              "｜ 25m が入る距離: 射影 %5.1fm / 式 %5.1fm ｜ 速 %.2f"
              % (ph, y, src, follow, tgt, view, fov, topel, top2, d25, d_formula, sp))
        out.append(dict(phase=int(ph), y=y, src=int(src), follow=follow, tgt=tgt, view=view, fov=fov, topel=topel, top2=top2,
                        d25=d25, d_formula=d_formula, sp=sp))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--aim", action="store_true", help="v201: [AIM-PITCH] の位相を読む（--log と一緒に）")
    ap.add_argument("--stats", action="store_true", help="試合全体の分布（t>=3・IMM を除く）")
    ap.add_argument("--stage", type=int, default=0, help="--stats をこの段に絞る")
    ap.add_argument("--ref")
    ap.add_argument("--overlay")
    ap.add_argument("--log")
    ap.add_argument("--shots")
    ap.add_argument("--blink")
    ap.add_argument("--map", default=None, help="このマップの最後の区間の [CAM] だけを見る（部屋は t が巻き戻る）")
    ap.add_argument("--overlay-dir")
    ap.add_argument("--label", default="")
    ap.add_argument("--thresh", type=int, default=24)
    a = ap.parse_args()
    if a.ref:
        measure_ref(a.ref, a.overlay)
    if a.log and a.aim:
        measure_aim(a.log, a.label)
    if a.log and a.stats:
        measure_stats(a.log, a.label, mapname=a.map, stage=a.stage)
    if a.log and a.shots:
        measure_shots(a.log, a.shots, a.overlay_dir, a.label, a.map)
    if a.log and a.blink:
        measure_blink(a.log, a.blink, a.overlay_dir, a.label, a.thresh, a.map)
    return 0


if __name__ == "__main__":
    sys.exit(main())
