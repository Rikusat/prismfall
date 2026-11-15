# -*- coding: utf-8 -*-
"""ext0（設計役）: 図を描く（PIL）。数は ext0_params.json・ext0_numbers.txt（ext0_calc.py の出力）と design_ext0.P から取る。
   py -3 -X utf8 -B tools/c2n/ext0/ext0_figs.py [top] [island] [side] [frames]     （何も付けない = 全部）
   出力 = assets/preview/CC/EXT0_<番号>_<名前>.jpg（1 枚 < 2 MiB・参照の絵の画素は入れない）+ 作業 dir に同じ png"""
import contextlib
import io
import json
import math
import os
import re
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import design_ext0 as X  # noqa: E402
import ext0_calc as EC  # noqa: E402

K, C, D, P = X.K, X.C, X.D, X.P
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
OUTD = os.path.join(REPO, "assets", "preview", "CC")
FONT = r"C:\Windows\Fonts\meiryo.ttc"
PARAMS = json.load(io.open(os.path.join(HERE, "ext0_params.json"), encoding="utf-8"))
NUM = io.open(os.path.join(HERE, "ext0_numbers.txt"), encoding="utf-8").read()
BG = (17, 16, 26)
WHITE = (236, 236, 244)
DIM = (170, 170, 190)
YEL = (255, 214, 96)
CYA = (110, 220, 255)
MAG = (255, 120, 200)
ORA = (255, 160, 70)
GRN = (140, 235, 160)


def font(sz):
    try:
        return ImageFont.truetype(FONT, sz)
    except Exception:
        return ImageFont.load_default()


def save(im, name):
    os.makedirs(OUTD, exist_ok=True)
    p = os.path.join(OUTD, name)
    q = 90
    im.convert("RGB").save(p, quality=q)
    while os.path.getsize(p) > 1.9 * 1024 * 1024 and q > 60:
        q -= 6
        im.convert("RGB").save(p, quality=q)
    print("[EXT0-FIG] %s %s %.0f KB (q %d)" % (p, im.size, os.path.getsize(p) / 1024.0, q))


def plan_block(plan):
    m = re.search(r"\[EXT0-PLAN %s\](.*?)(?=\n={20,}|\Z)" % plan, NUM, re.S)
    return m.group(1) if m else ""


def grab(block, pat, default="?"):
    m = re.search(pat, block)
    return m.group(1) if m else default


# ================================================================ 1. 上から見た図
COLS = {"ROAD": (104, 102, 128), "PLAZA": (128, 124, 152), "ARENA": (88, 86, 112), "BASE_A": (60, 112, 225), "BASE_B": (225, 72, 104), "FLOOR": (104, 102, 128)}


def draw_top(B, plan, ppm, routes=True, labels=True):
    R = B._R
    top, cls = R["top"], R["cls"]
    ny, nx = top.shape
    Xg, Yg = EC.grid_xy(B)
    img = np.zeros((ny, nx, 3), np.uint8)
    img[:] = BG
    rr = np.hypot(Xg, Yg)
    img[rr <= 232.0] = (34, 33, 50)                  # 盤面の下の霧の層（r 232）
    for k, c in COLS.items():
        img[cls == k] = c
    new = np.zeros(top.shape, bool)
    for d in B.decks:
        if d["walk"] and d["name"].startswith(("isle_", "tb_apron")):
            new |= EC.deck_mask(d, Xg, Yg)
    img[new & (top > -1e8)] = (196, 176, 112)        # 増築の走れる面
    WX, WY = 240.0, 232.0
    ci0, ci1 = int((-WX - R["x0"]) / R["res"]), int((WX - R["x0"]) / R["res"])
    cj0, cj1 = int((-WY - R["y0"]) / R["res"]), int((WY - R["y0"]) / R["res"])
    img = img[cj0:cj1, ci0:ci1]
    W, H = int((ci1 - ci0) * ppm), int((cj1 - cj0) * ppm)
    im = Image.fromarray(img[::-1]).resize((W, H), Image.NEAREST).convert("RGBA")
    ov = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    def Pt(x, y):
        return ((x + WX) * ppm, H - (y + WY) * ppm)
    # ハローの水道橋（走れない・z 10〜12）
    for a0, a1 in D.HALO_ARCS:
        for rad in (75.0, 81.0):
            pts = [Pt(*X.th(rad, a0 + (a1 - a0) * k / 24.0)) for k in range(25)]
            d.line(pts, fill=(150, 146, 176, 150), width=1)
    # 結晶の群れ
    for c in B.crys:
        for sx, sy in D._variants("xy")[:c["copies"]]:
            x, y = Pt(sx * c["x"], sy * c["y"])
            r = max(2.0, c["spread"] * ppm)
            d.ellipse((x - r, y - r, x + r, y + r), fill=(170, 120, 255, 190))
    # 立った葉の影（東へ）
    for b in B.ext0["bridges"]:
        gu = X.bridge_geom(b["ang"], 90.0)
        hx, hy = b["hinge"][0], b["hinge"][1]
        that = b["that"]
        Ls = gu["tip"][2] / EC.TAN_EL
        hw = P["tb_w"] / 2
        poly = [Pt(hx + that[0] * hw, hy + that[1] * hw), Pt(hx + that[0] * hw + Ls, hy + that[1] * hw),
                Pt(hx - that[0] * hw + Ls, hy - that[1] * hw), Pt(hx - that[0] * hw, hy - that[1] * hw)]
        d.polygon(poly, fill=(0, 0, 0, 105), outline=(20, 20, 30, 200))
    im = Image.alpha_composite(im, ov)
    ov = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    # 当たりのある物
    for s in B.solids:
        pts = [Pt(*p) for p in s["pts"]]
        isnew = s["name"].startswith(("isle_", "tb_"))
        d.polygon(pts, fill=(255, 150, 60, 255) if isnew else (160, 152, 188, 255), outline=(20, 18, 30, 255))
    # 今の標（サブ拠点・中継・衛星）
    f11, f13, f15, f18 = font(max(10, int(5.2 * ppm))), font(max(11, int(6.2 * ppm))), font(max(12, int(7.2 * ppm))), font(max(13, int(8.6 * ppm)))
    for pre, col in (("sub_mark", (190, 170, 255)), ("relay_pylon", (120, 230, 255)), ("sat_spire", (120, 255, 200))):
        for s in B.solids:
            if s["name"].startswith(pre):
                cx = sum(p[0] for p in s["pts"]) / len(s["pts"])
                cy = sum(p[1] for p in s["pts"]) / len(s["pts"])
                x, y = Pt(cx, cy)
                q = 3.2 * ppm
                d.polygon([(x, y - q), (x + q, y + q), (x - q, y + q)], fill=col + (255,), outline=(0, 0, 0, 255))
    # 倒れた橋（葉 + 採取台）と受け
    for b in B.ext0["bridges"]:
        rh_, that = b["rhat"], b["that"]
        hw = P["tb_w"] / 2
        r0, r1 = P["tb_rh"], P["tb_tip_r"] + P["tb_head"][1]
        poly = [Pt(rh_[0] * r0 + that[0] * hw, rh_[1] * r0 + that[1] * hw), Pt(rh_[0] * r1 + that[0] * hw, rh_[1] * r1 + that[1] * hw),
                Pt(rh_[0] * r1 - that[0] * hw, rh_[1] * r1 - that[1] * hw), Pt(rh_[0] * r0 - that[0] * hw, rh_[1] * r0 - that[1] * hw)]
        d.polygon(poly, fill=(255, 214, 96, 120), outline=(255, 214, 96, 255))
        hh = P["tb_head"][0] / 2
        r2 = P["tb_tip_r"]
        poly = [Pt(rh_[0] * r1 + that[0] * hh, rh_[1] * r1 + that[1] * hh), Pt(rh_[0] * r2 + that[0] * hh, rh_[1] * r2 + that[1] * hh),
                Pt(rh_[0] * r2 - that[0] * hh, rh_[1] * r2 - that[1] * hh), Pt(rh_[0] * r1 - that[0] * hh, rh_[1] * r1 - that[1] * hh)]
        d.polygon(poly, fill=(255, 214, 96, 150), outline=(255, 214, 96, 255))
        for rr_ in (P["tb_rest_r"], P["tb_saddle_r"]):
            x, y = Pt(rh_[0] * rr_, rh_[1] * rr_)
            q = 2.6 * ppm
            d.rectangle((x - q, y - q, x + q, y + q), outline=(255, 255, 255, 255), width=1)
    # 中州の制圧の環・レリック
    for i in B.ext0["islands"]:
        x, y = Pt(*i["c"])
        q = P["isl_zone_r"] * ppm
        d.ellipse((x - q, y - q, x + q, y + q), outline=(120, 230, 255, 255), width=1)
        q = P["halo_R"] * ppm
        d.ellipse((x - q, y - q, x + q, y + q), outline=(255, 235, 150, 255), width=2)
    # 経路
    if routes:
        rd = PARAMS["routes_detail"][plan]
        spec = [("A|出撃点 → 自陣側の中州（制圧の環 r %.0f）" % P["isl_zone_r"], CYA, 3), ("A|自陣側の中州 → コア", GRN, 2),
                ("A|相手側の中州 → コア（= コア → 相手側の中州）", MAG, 2), ("A|出撃点 → 自陣側の橋の根元", YEL, 3)]
        for key, col, w in spec:
            pts = [Pt(p[0], p[1]) for p in rd[key]["pts"]]
            d.line(pts, fill=col + (255,), width=w)
    im = Image.alpha_composite(im, ov).convert("RGB")
    d = ImageDraw.Draw(im)
    if labels:
        def lab(x, y, t, col=WHITE, f=None, dx=6, dy=-8):
            px, py = Pt(x, y)
            f = f or f13
            tw = d.textlength(t, font=f)
            d.rectangle((px + dx - 2, py + dy - 1, px + dx + tw + 2, py + dy + f.size + 3), fill=(10, 10, 18))
            d.text((px + dx, py + dy), t, fill=col, font=f)
        lab(0, 0, "コア", WHITE, f15, 8, -30)
        lab(0, -196, "拠点 青（南）", (140, 190, 255), f15, 20, 0)
        lab(0, 196, "拠点 赤（北）", (255, 150, 170), f15, 20, -10)
        lab(-108, 0, "今のサブ拠点の広場 西", (200, 185, 255), f11, -40, 12)
        lab(108, 0, "今のサブ拠点の広場 東", (200, 185, 255), f11, -40, 12)
        lab(-215, 0, "西の門", DIM, f11, -10, 14)
        lab(215, 0, "東の門", DIM, f11, -30, 14)
        lab(0, -108, "中継", (150, 235, 255), f11, 12, 6)
        lab(0, 108, "中継", (150, 235, 255), f11, 12, 6)
        for sx, sy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
            lab(sx * 61.95, sy * 88.47, "衛星", (150, 255, 210), f11, 10, 6)
        for i in B.ext0["islands"]:
            lab(i["c"][0], i["c"][1], "中州 %s（%s の側）" % (i["name"], {"A": "青", "B": "赤"}[i["team"]]), (255, 226, 150), f15, -40, int(-P["isl_R"] * ppm) - 22)
        for b in B.ext0["bridges"]:
            lab(b["rhat"][0] * 125, b["rhat"][1] * 125, "可動橋 %s（%s の側）" % (b["name"], {"A": "青", "B": "赤"}[b["team"]]), YEL, f15, 10, -24)
    # 太陽・北・目盛り
    d.text((10, H / 2 - 30), "太陽 →", fill=(255, 225, 140), font=f15)
    d.text((10, H / 2 - 8), "西・仰角 32°", fill=(255, 225, 140), font=f11)
    d.text((W - 50, 8), "N ↑", fill=WHITE, font=f18)
    x0, y0 = 14, H - 22
    d.line((x0, y0, x0 + 100 * ppm, y0), fill=WHITE, width=2)
    d.text((x0, y0 - f11.size - 4), "100 m", fill=WHITE, font=f11)
    return im


def fig_top(B0):
    panels = {}
    for plan in ("R", "MW", "ME"):
        B = X.extend(EC.light_clone(B0), plan, "down", cams=False, mist=False)
        panels[plan] = draw_top(B, plan, 2.2 if plan == "R" else 1.12, routes=(plan == "R"), labels=True)
    a, b, c = panels["R"], panels["MW"], panels["ME"]
    head, foot = 78, 196
    W = a.width + 16 + b.width
    H = head + max(a.height + 30, b.height + c.height + 80) + foot
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    d.text((12, 8), "EXT0 ① 上から見た図 — 中州 2 + 可動橋 2（倒れた姿）・左 = 既定案 R（参照どおり = 180° 回転）/ 右 = 別案（鏡映）", fill=WHITE, font=font(24))
    d.text((12, 44), "黄土 = 増築の走れる面 ｜ 黄 = 倒れた橋 ｜ 黒い帯 = 立った葉（高さ 170 m）の影 ｜ 橙 = 増築の当たり ｜ 紫の丸 = 今の結晶 ｜ △ = 今の標（紫 サブ・水 中継・緑 衛星）", fill=DIM, font=font(15))
    im.paste(a, (0, head + 26))
    d.text((6, head), "既定案 R: 中州 = 南東（青の側）+ 北西（赤の側）/ 橋 = 南西（青の側）+ 北東（赤の側）", fill=YEL, font=font(17))
    x1 = a.width + 16
    im.paste(b, (x1, head + 26))
    d.text((x1, head), "別案 MW: 中州 = 西（日の側）/ 橋 = 東", fill=YEL, font=font(17))
    y2 = head + 26 + b.height + 34
    im.paste(c, (x1, y2))
    d.text((x1, y2 - 26), "別案 ME: 中州 = 東 / 橋 = 西", fill=YEL, font=font(17))
    # 数（台本の出力から）
    y = head + 26 + a.height + 10
    f = font(15)
    rt = PARAMS["routes_detail"]["R"]

    def tline(key):
        L = rt[key]["L"]
        return "%.0f m・%.1f〜%.1f s" % (L, EC.tt(L, 12.5, 5.0), EC.tt(L, 9.0, 3.6))
    rows = [(CYA, "水色: 出撃点 → 自陣側の中州 %s（ASSAULT〜DEFENDER）" % tline("A|出撃点 → 自陣側の中州（制圧の環 r %.0f）" % P["isl_zone_r"])),
            (GRN, "緑: 自陣側の中州 → コア %s（外環 → 自陣の拠点 → 中央レーン）" % tline("A|自陣側の中州 → コア")),
            (MAG, "桃: コア → 相手側の中州 %s（相手の拠点の円を通る）" % tline("A|相手側の中州 → コア（= コア → 相手側の中州）")),
            (YEL, "黄: 出撃点 → 自陣側の橋の根元 %s + 橋の上 %.0f m + 落下 %.1f m" % (tline("A|出撃点 → 自陣側の橋の根元"), PARAMS["bridge"]["L"], PARAMS["bridge"]["drop_m"]))]
    for col, t in rows:
        d.rectangle((12, y + 5, 30, y + 13), fill=col)
        d.text((38, y), t, fill=WHITE, font=f)
        y += 22
    y += 6
    for plan in ("R", "MW", "ME"):
        blk = plan_block(plan)
        cells = grab(blk, r"\[対称\] ([^｜]+)｜")
        worst = grab(blk, r"→ 影の割合の青と赤の差の最大 = ([^【]+)【")
        br = grab(blk, r"自陣側の橋を登る[^\n]*比 赤 ÷ 青 ([0-9.]+（[^）]+）)")
        d.text((12, y), "%s: %s ｜ 影の割合の青と赤の差の最大 %s ｜ 橋を登るとき正対する面の照度 赤 ÷ 青 %s" % (plan, cells.strip(), worst.strip(), br), fill=(255, 230, 170) if plan == "R" else WHITE, font=font(14))
        y += 21
    d.text((12, y + 4), "経路の長さ（青 = 赤・差 0.00%）は 3 案とも同じ。違うのは光（太陽が西）と左右。数 = tools/c2n/ext0/ext0_numbers.txt【導】・位置の読み = ext0_refmap.py【測】", fill=DIM, font=font(14))
    save(im, "EXT0_1_top.jpg")


# ================================================================ 2. 中州の拡大
def fig_island(B0):
    B = X.extend(EC.light_clone(B0), "R", "down", cams=False, mist=False)
    i = B.ext0["islands"][0]
    cx, cy = i["c"]
    ppm = 8.0
    half = 64.0
    x0, y0 = cx - half - 2, cy - half - 10
    S = int(2 * half * ppm)
    im = Image.new("RGB", (S + 600, S + 70), BG)
    d = ImageDraw.Draw(im)
    oy = 60

    def Pt(x, y):
        return ((x - x0) * ppm, oy + S - (y - y0) * ppm)
    # 走れる面（1/8 m の格子で塗る）
    xs = x0 + (np.arange(S) + 0.5) / ppm
    ys = y0 + (np.arange(S) + 0.5) / ppm
    Xg, Yg = np.meshgrid(xs, ys)
    lay = np.zeros((S, S, 3), np.uint8)
    lay[:] = (30, 29, 44)
    for dk in B.decks:
        if not dk["walk"]:
            continue
        m = EC.deck_mask(dk, Xg, Yg)
        if not m.any():
            continue
        col = (196, 176, 112) if dk["name"].startswith("isle_") else COLS.get(dk["mat"], (104, 102, 128))
        lay[m] = col
    im.paste(Image.fromarray(lay[::-1]), (0, oy))
    f12, f14, f16 = font(13), font(15), font(18)
    # 結晶の根元
    for s_ in B0.crys_shapes:
        for (x, y, r0) in s_["roots"]:
            if abs(x - cx) < half + 4 and abs(y - cy) < half + 12:
                px, py = Pt(x, y)
                q = max(2.0, r0 * ppm)
                d.ellipse((px - q, py - q, px + q, py + q), fill=(170, 120, 255))
    for s in B.solids:
        if all(abs(p[0] - cx) < half + 30 and abs(p[1] - cy) < half + 30 for p in s["pts"]):
            d.polygon([Pt(*p) for p in s["pts"]], fill=(255, 150, 60) if s["name"].startswith("isle_") else (160, 152, 188), outline=(20, 18, 30))
    px, py = Pt(cx, cy)
    for rad, col, w in ((P["isl_R"], WHITE, 2), (P["isl_zone_r"], CYA, 2), (P["halo_R"], (255, 235, 150), 3)):
        q = rad * ppm
        d.ellipse((px - q, py - q, px + q, py + q), outline=col, width=w)
    # 旋回の円（r 11.3）を 2 つ
    for ang in (60.0, 200.0):
        ox_, oy_ = Pt(cx + 13.0 * math.cos(math.radians(ang)), cy + 13.0 * math.sin(math.radians(ang)))
        q = 11.3 * ppm
        for k in range(0, 360, 12):
            a0, a1 = math.radians(k), math.radians(k + 6)
            d.line((ox_ + q * math.cos(a0), oy_ - q * math.sin(a0), ox_ + q * math.cos(a1), oy_ - q * math.sin(a1)), fill=(150, 150, 170), width=1)
    # 機体 5（3.2 × 2.0 m）
    for k, (ax, ay, yw) in enumerate(((7, 16, 30), (-16, 8, 100), (-8, -20, 200), (18, -8, 300), (20, 10, 60))):
        pts = EC.rect_poly(cx + ax, cy + ay, 3.2, 2.0, yw)
        d.polygon([Pt(*p) for p in pts], fill=(90, 160, 255), outline=(255, 255, 255))
    # レリック（六角）
    d.polygon([Pt(cx + P["relic_r"] * math.cos(math.radians(60 * k)), cy + P["relic_r"] * math.sin(math.radians(60 * k))) for k in range(6)], fill=(255, 210, 110), outline=(60, 40, 0))

    def lab(x, y, t, col=WHITE, f=None, dx=0, dy=0):
        qx, qy = Pt(x, y)
        f = f or f14
        tw = d.textlength(t, font=f)
        d.rectangle((qx + dx - 3, qy + dy - 2, qx + dx + tw + 3, qy + dy + f.size + 4), fill=(10, 10, 18))
        d.text((qx + dx, qy + dy), t, fill=col, font=f)
    lab(cx, cy + P["isl_R"], "床 r %.0f m（%.0f m²）" % (P["isl_R"], PARAMS["island"]["deck_area"]), WHITE, f16, -70, -30)
    lab(cx + 13, cy + 13, "制圧の環 r %.0f m（%.0f m²）" % (P["isl_zone_r"], PARAMS["island"]["zone_area"]), CYA, f14, 10, -6)
    lab(cx, cy, "台座 r %.0f・高さ %.1f m ＋ 宙に浮くレリック（高さ %.0f m・z %.0f〜%.0f）＋ 光の輪 R %.1f" % (
        P["ped_r"], P["ped_h"], P["relic_h"], P["relic_zc"] - P["relic_h"] / 2, P["relic_zc"] + P["relic_h"] / 2, P["halo_R"]), (255, 226, 150), f12, 42, -8)
    cv = i["covers"][0]
    lab(cv[0], cv[1], "遮蔽 %.0f × %.0f × %.1f m × 3（中心から %.0f m・入口の軸の上 + ±120°）" % (*P["isl_cov"], P["isl_cov_d"]), ORA, f12, 30, 6)
    ex, ey = (i["ring_pt"][0] + cx - i["u"][0] * P["isl_R"]) / 2, (i["ring_pt"][1] + cy - i["u"][1] * P["isl_R"]) / 2
    lab(ex, ey, "入口の橋 幅 %.0f m × %.1f m（向き %.1f°）" % (P["ent_w"], i["gap_len"], i["head"]), WHITE, f14, 56, -8)
    lab(*X.th(215.0, i["ent_ang"] - 6.5), "外環（r 209〜221）・根元の方位 %.0f°" % i["ent_ang"], DIM, f14, -40, 8)
    mx, my = X.th(108.0, i["ang"])
    lab(mx, my, "中環（r 101〜115）", DIM, f14, -40, -10)
    gx, gy = X.th(115.0 + 10.5, i["ang"])
    lab(gx, gy, "空洞 %.1f m" % (P["isl_r_c"] - P["isl_R"] - 115.0), DIM, f12, 8, -6)
    gx, gy = X.th(209.0 - 10.5, i["ang"])
    lab(gx, gy, "空洞 %.1f m" % (209.0 - P["isl_r_c"] - P["isl_R"]), DIM, f12, 8, -6)
    lab(x0 + 30.0, y0 + 9.0, "点線 = 旋回の円 r 11.3 m・青 = 機体 3.2 × 2.0 m", (190, 190, 205), f12, 0, 0)
    d.text((10, oy + 8), "太陽 →（西・仰角 32°）", fill=(255, 225, 140), font=f14)
    d.text((S - 60, oy + 8), "N ↑", fill=WHITE, font=f16)
    d.line((14, oy + S - 20, 14 + 20 * ppm, oy + S - 20), fill=WHITE, width=2)
    d.text((14, oy + S - 44), "20 m", fill=WHITE, font=f12)
    d.text((12, 8), "EXT0 ② 中州の拡大（既定案 R・南東 = 青の側。北西は 180° 回転）", fill=WHITE, font=font(24))
    d.text((12, 40), "黄土 = 増築の走れる面（床 z 0.069・入口の橋 z 0.05）・橙 = 当たり（遮蔽・台座）・紫 = 今の結晶の根元（床の縁 + 1 m の内 0 点）", fill=DIM, font=font(14))
    # ---- 右: 横から見た図（中心を通る断面）と数
    X0 = S + 20
    pp = 9.5
    zy = oy + 200

    def E(xr, z):
        return (X0 + 290 + xr * pp, zy - z * pp)
    d.text((X0, oy), "横から（中心を通る断面・縦横同じ縮尺）", fill=WHITE, font=f16)
    d.rectangle((E(-P["isl_R"], 0)[0], zy, E(P["isl_R"], 0)[0], zy + 26), fill=(196, 176, 112))
    d.text((E(-P["isl_R"], 0)[0] + 4, zy + 4), "床 z 0.069（r %.0f）" % P["isl_R"], fill=(20, 20, 20), font=f12)
    d.rectangle((E(-P["ped_r"], 0)[0], E(0, P["ped_h"])[1], E(P["ped_r"], 0)[0], zy), fill=(255, 150, 60))
    zc, hh = P["relic_zc"], P["relic_h"] / 2
    wr = P["relic_h"] * 0.419 / 0.987 / 2
    d.polygon([E(0, zc + hh), E(wr, zc - hh + P["relic_h"] * 0.42), E(0, zc - hh), E(-wr, zc - hh + P["relic_h"] * 0.42)], fill=(255, 210, 110), outline=(90, 60, 0))
    d.line((E(-P["halo_R"], zc)[0], E(0, zc)[1], E(P["halo_R"], zc)[0], E(0, zc)[1]), fill=(255, 245, 190), width=3)
    xcv = P["isl_cov_d"]
    d.rectangle((E(xcv - 1, 0)[0], E(0, P["isl_cov"][2])[1], E(xcv + 1, 0)[0], zy), fill=(255, 150, 60))
    for sg in (-1, 1):
        d.rectangle((E(sg * P["isl_R"] - 0.3, 0)[0], E(0, 1.2)[1], E(sg * P["isl_R"] + 0.3, 0)[0], zy), fill=(170, 165, 195))
    # 機体とカメラ（制圧の環の縁から中心を見る）
    hx = -P["isl_zone_r"]
    d.rectangle((E(hx - 1.6, 0)[0], E(0, 1.15)[1], E(hx + 1.6, 0)[0], E(0, 0.15)[1]), fill=(90, 160, 255))
    cxm, czm = hx - 3.0, 1.45
    d.ellipse((E(cxm, czm)[0] - 3, E(cxm, czm)[1] - 3, E(cxm, czm)[0] + 3, E(cxm, czm)[1] + 3), fill=WHITE)
    for el, col in ((20.5, (255, 255, 255)), (-8.0, (150, 150, 170))):
        x2 = cxm + 30.0
        d.line((E(cxm, czm), E(x2, czm + 30.0 * math.tan(math.radians(el)))), fill=col, width=1)
    d.text((X0, zy - 168), "白い線 = カメラ 1.45 m の画面の上端 +20.5°（制圧の環の縁から）", fill=DIM, font=f12)
    d.text((E(5.2, zc)[0], E(0, zc)[1] - 8), "レリック z %.0f〜%.0f・輪 z %.0f" % (zc - hh, zc + hh, zc), fill=(255, 226, 150), font=f12)
    d.text((E(xcv - 2.5, 0)[0], E(0, 3.6)[1]), "遮蔽 1.8", fill=ORA, font=f12)
    d.text((E(P["isl_R"] - 5.5, 0)[0], E(0, 3.0)[1]), "腰壁 1.2", fill=DIM, font=f12)
    # 数（台本の出力から）
    y = zy + 50
    m3 = re.search(r"\[EXT0-Q3\](.*?)\n={20,}", NUM, re.S)
    lines = [ln.strip() for ln in (m3.group(1) if m3 else "").splitlines() if ln.strip()]
    keep = [ln for ln in lines if ln.startswith(("床 =", "制圧の環", "旋回半径", "中州の縁"))]
    views = [ln for ln in lines if "レリック 高さ" in ln or ln.startswith("闘技場（")]
    f = font(13)

    def wrap(t, width):
        out, cur = [], ""
        for ch in t:
            if d.textlength(cur + ch, font=f) > width:
                out.append(cur)
                cur = ch
            else:
                cur += ch
        out.append(cur)
        return out
    for ln in keep:
        for w_ in wrap("・" + ln.replace("【導】", ""), 555):
            d.text((X0, y), w_, fill=WHITE, font=f)
            y += 18
        y += 4
    y += 6
    d.text((X0, y), "レリックの写り（走行のカメラ・1600 × 900・遮る物は見ていない）", fill=YEL, font=font(14))
    y += 22
    for ln in views:
        t = re.sub(r"（画面の上端 \+20\.5°）|【導[^】]*】|（1600 × 900）", "", ln)
        t = re.sub(r"\s+", " ", t)
        for w_ in wrap(t, 555):
            d.text((X0, y), w_, fill=(215, 215, 228), font=f)
            y += 17
        y += 2
    save(im, "EXT0_2_island.jpg")


# ================================================================ 3. 橋の横から見た図
def fig_side(B0):
    cm = B0.c2nb["core"]
    ringA, ringB = B0.c2nb["ringA"], B0.c2nb["ringB"]
    g = X.bridge_geom(0.0)
    gu = X.bridge_geom(0.0, 90.0)
    ppm = 5.0
    r_left, r_right, z_lo, z_hi = 236.0, -44.0, -24.0, 182.0
    Wm, Hm = int((r_left - r_right) * ppm), int((z_hi - z_lo) * ppm)
    head = 74
    Hz = 520
    im = Image.new("RGB", (Wm, head + Hm + Hz + 20), BG)
    d = ImageDraw.Draw(im)
    f12, f14, f16 = font(13), font(15), font(18)

    def Pm(r, z):
        return ((r_left - r) * ppm, head + (z_hi - z) * ppm)

    def leaf_poly(geom, fn):
        """葉の断面（上面 → 下面）"""
        pts_top, pts_bot = [], []
        for (o, uu, nn, L) in ((geom["hinge"], geom["u"], geom["n"], geom["L1"]), (geom["kink"], geom["u2"], geom["n2"], geom["L2"])):
            for k in (0.0, L):
                p = tuple(o[i_] + uu[i_] * k for i_ in range(3))
                q = tuple(p[i_] - nn[i_] * P["tb_thick"] for i_ in range(3))
                pts_top.append(fn(math.copysign(math.hypot(p[0], p[1]), p[0]), p[2]))
                pts_bot.append(fn(math.copysign(math.hypot(q[0], q[1]), q[0]), q[2]))
        return pts_top + pts_bot[::-1]

    def scene(fn, dd, zoom=False):
        # 霧・床
        dd.line((fn(r_left, -14.05), fn(r_right, -14.05)), fill=(90, 88, 120), width=1)
        for (ra, rb, zt, zb, col) in ((221, 209, (0.05), -2.0, (104, 102, 128)), (209, P["tb_rh"], 0.05, -1.45, (196, 176, 112)), (115, 101, 0.05, -1.45, (104, 102, 128)),
                                     (81, 75, 12.0, 10.0, (150, 146, 176))):
            dd.rectangle((fn(ra, zt)[0], fn(ra, zt)[1], fn(rb, zb)[0], fn(rb, zb)[1]), fill=col)
        dd.rectangle((fn(80.8, 13.5)[0], fn(0, 13.5)[1], fn(80.3, 12)[0], fn(0, 12.0)[1]), fill=(150, 146, 176))
        dd.rectangle((fn(75.7, 13.5)[0], fn(0, 13.5)[1], fn(75.2, 12)[0], fn(0, 12.0)[1]), fill=(150, 146, 176))
        # 闘技場
        dd.polygon([fn(50, 0.05), fn(50, X.Z_ARENA), fn(-50, X.Z_ARENA), fn(-50, 0.05), fn(-50.6, 0.05), fn(-50.6, X.Z_ARENA - 1.2), fn(50.6, X.Z_ARENA - 1.2), fn(50.6, 0.05)], fill=(88, 86, 112))
        # コア（裾 r 20.9・頂 35.9）と輪
        dd.polygon([fn(20.9, X.Z_ARENA + 0.8), fn(20.9, X.Z_ARENA), fn(-20.9, X.Z_ARENA), fn(-20.9, X.Z_ARENA + 0.8), fn(-12, 12), fn(-6, 24), fn(0, cm["apex"]), fn(6, 24), fn(12, 12)], fill=(205, 208, 226), outline=(120, 120, 150))
        for (zr, Rr, tr) in (ringA, ringB):
            for sg in (-1, 1):
                x, y = fn(sg * Rr, zr)
                q = max(2.0, tr * (zoomk if zoom else ppm))
                dd.ellipse((x - q, y - q, x + q, y + q), fill=(255, 255, 255))
            dd.line((fn(-Rr, zr), fn(Rr, zr)), fill=(200, 205, 230), width=1)
        # 遮蔽の輪 r 44（1.8 m）
        for sg in (-1, 1):
            dd.rectangle((fn(sg * 44 + 1, 0)[0], fn(0, X.Z_ARENA + 1.8)[1], fn(sg * 44 - 1, 0)[0], fn(0, X.Z_ARENA)[1]), fill=(160, 152, 188))
        # 受けの塔・受け台・軸の塔
        rr_ = P["tb_rest_r"]
        dd.rectangle((fn(rr_ + 2, 0)[0], fn(0, X.deck_z(rr_) - P["tb_thick"])[1], fn(rr_ - 2, 0)[0], fn(0, -14)[1]), fill=(255, 150, 60))
        rs = P["tb_saddle_r"]
        dd.rectangle((fn(rs + 2, 0)[0], fn(0, X.deck_z(rs) - P["tb_thick"])[1], fn(rs - 2, 0)[0], fn(0, 12.0)[1]), fill=(255, 150, 60))
        tw = P["tb_tower"]
        dd.rectangle((fn(P["tb_rh"] + tw[0], 0)[0], fn(0, 0.05 + tw[2])[1], fn(P["tb_rh"], 0)[0], fn(0, 0.05)[1]), outline=(255, 150, 60), width=2)
        # 倒れた葉・採取台・鎖の筒
        dd.polygon(leaf_poly(g, fn), fill=(255, 214, 96), outline=(120, 90, 20))
        hz_ = X.deck_z(P["tb_tip_r"] + P["tb_head"][1] / 2)
        rc = P["tb_tip_r"] + P["tb_head"][1] / 2
        for dr in (-2.5, 2.5):
            dd.line((fn(rc + dr, hz_ - P["tb_thick"]), fn(rc + dr, X.Z_ARENA + 3.0)), fill=(60, 60, 80), width=2)
        dd.line((fn(rc - 2.5, X.Z_ARENA + 3.0), fn(rc + 2.5, X.Z_ARENA + 3.0)), fill=(60, 60, 80), width=2)
        return hz_, rc
    zoomk = 9.0
    hz_, rc = scene(Pm, d)
    # 立った葉と倒れる途中（60°・30°）・先の端の弧
    d.polygon(leaf_poly(gu, Pm), fill=(255, 235, 170), outline=(150, 120, 40))
    for a in (60.0, 30.0):
        d.polygon(leaf_poly(X.bridge_geom(0.0, a), Pm), outline=(170, 150, 90))
    arc = []
    for a in np.arange(90.0, P["tb_slope"] - 0.01, -1.5):
        t = X.bridge_geom(0.0, float(a))["tip"]
        arc.append(Pm(t[0], t[2]))
    for k in range(0, len(arc) - 1, 2):
        d.line((arc[k], arc[k + 1]), fill=(200, 180, 110), width=1)
    # 参照の読み（先）
    for bref in PARAMS["ref"]["bridges"]:
        x, y = Pm(bref["tip_r"], bref["tip_z"])
        d.line((x - 6, y - 6, x + 6, y + 6), fill=(255, 90, 90), width=2)
        d.line((x - 6, y + 6, x + 6, y - 6), fill=(255, 90, 90), width=2)
    # 走行のカメラに入る高さ（数 = 台本）
    m5 = re.search(r"\[EXT0-Q5\](.*?)\n={20,}", NUM, re.S)
    q5 = m5.group(1) if m5 else ""
    for key, lab_ in (("青の出撃点", "青の出撃点（179 m）から写るのはここまで"), ("外環の反対側（r 215）", "外環の反対側（415 m）から写るのはここまで")):
        mm = re.search(re.escape(key) + r"[^\n]*画面に入る高さ 下から ([0-9.]+) m", q5)
        if mm:
            zc_ = float(mm.group(1))
            x, y = Pm(P["tb_rh"], zc_)
            d.line((x - 40, y, x + 26, y), fill=CYA, width=1)
            d.text((x + 30, y - 9), "%s（下から %.0f m）" % (lab_, zc_), fill=CYA, font=f12)

    def lab(r, z, t, col=WHITE, f=None, dx=0, dy=0, fn=Pm, dd=d):
        x, y = fn(r, z)
        f = f or f14
        tw_ = dd.textlength(t, font=f)
        dd.rectangle((x + dx - 3, y + dy - 2, x + dx + tw_ + 3, y + dy + f.size + 4), fill=(10, 10, 18))
        dd.text((x + dx, y + dy), t, fill=col, font=f)
    lab(P["tb_rh"], gu["tip"][2], "立った姿（終盤まで）頂 z %.0f m・影 %.0f m（東へ）" % (gu["tip"][2], PARAMS["bridge"]["shadow_len_up_m"]), (255, 235, 170), f16, 16, -4)
    lab(P["tb_rh"], gu["kink"][2], "折れ点（立つと z %.0f）= 上の %.0f m は内へ %.1f°" % (gu["kink"][2], g["L2"], P["tb_slope"] - P["tb_slope2"]), (255, 235, 170), f12, 16, -8)
    lab(140, X.deck_z(140), "倒れた姿 主部 %.1f°（%.0f m）" % (P["tb_slope"], g["L1"]), YEL, f14, -40, -30)
    lab(56, X.deck_z(56), "先の部 %.1f°（%.0f m）" % (P["tb_slope2"], g["L2"]), YEL, f14, -60, -30)
    lab(P["tb_rh"] + 20, 26, "軸の塔 26 m・天秤の腕・釣り合い重り", ORA, f12, -30, -22)
    lab(215, 0, "外環", DIM, f12, -14, 8)
    lab(203, 0, "積み替えの台", (255, 226, 150), f12, -30, 26)
    lab(P["tb_rh"], 0, "軸 r %.0f" % P["tb_rh"], WHITE, f12, -6, 44)
    lab(P["tb_rest_r"], -6, "受けの塔 r %.0f" % P["tb_rest_r"], ORA, f12, -40, 30)
    lab(108, 0, "中環（上のすき間 %s m）" % grab(q5, r"中環 r 101〜115[^\n]*最小 ([0-9.]+) m"), DIM, f12, -50, 8)
    lab(78, 12, "水道橋 + 受け台（欄干の頭の上 %s m）" % grab(q5, r"水道橋の欄干の頭（z 13\.5）([0-9.]+) m"), DIM, f12, -40, 26)
    lab(0, cm["apex"], "コアの頂 z %.1f" % cm["apex"], WHITE, f12, -40, -22)
    lab(-24, ringB[0], "輪 B z %.1f" % ringB[0], WHITE, f12, -70, -8)
    lab(60, -14, "霧の上面 z −14（設計の値）", (130, 128, 160), f12, 0, 4)
    lab(30, 60, "× = 参照の線の先の読み（r %.0f・z %.0f / r %.0f・z %.0f）" % (
        PARAMS["ref"]["bridges"][0]["tip_r"], PARAMS["ref"]["bridges"][0]["tip_z"], PARAMS["ref"]["bridges"][1]["tip_r"], PARAMS["ref"]["bridges"][1]["tip_z"]), (255, 130, 130), f12, -40, 0)
    lab(120, 150, "倒れる途中（60°・30°）と先の端の道筋・所要 %.0f s【仮定】" % PARAMS["bridge"]["fall_sec_assumed"], (200, 180, 110), f12, -60, 0)
    d.text((12, 8), "EXT0 ③ 可動橋を横から（橋の方位を通る鉛直の断面・縦横同じ縮尺・左 = 外環 / 右 = コア）", fill=WHITE, font=font(24))
    d.text((12, 42), "葉 = 長さ %.1f m・幅 %.0f m・厚み %.1f m ｜ 黄 = 倒れた姿 / 淡い黄 = 立った姿 ｜ 橙 = 受け・塔 ｜ 数 = ext0_numbers.txt【導】" % (g["L"], P["tb_w"], P["tb_thick"]), fill=DIM, font=font(15))
    # ---- 下: コアの側の拡大
    zx0, zx1, zz0, zz1 = 66.0, -30.0, -9.0, 44.0
    Wz, Hzz = int((zx0 - zx1) * zoomk), int((zz1 - zz0) * zoomk)
    sub = Image.new("RGB", (Wz, Hzz), (24, 23, 36))
    ds = ImageDraw.Draw(sub)

    def Pz(r, z):
        return ((zx0 - r) * zoomk, (zz1 - z) * zoomk)
    scene(Pz, ds, zoom=True)
    # 着地・落下
    ds.line((Pz(rc, hz_ - P["tb_thick"]), Pz(rc, X.Z_ARENA + 0.2)), fill=(120, 230, 255), width=1)
    x, y = Pz(rc, X.Z_ARENA)
    ds.rectangle((x - 3 * zoomk, y - 2, x + 3 * zoomk, y + 2), fill=(255, 255, 255))
    # 目の高さ（採取台）と輪 B
    ex_, ez_ = P["tb_tip_r"] + 3.0, X.deck_z(P["tb_tip_r"] + 3.0) + 1.45
    for el in (20.5, -8.0):
        ds.line((Pz(ex_, ez_), Pz(ex_ - 40.0, ez_ + 40.0 * math.tan(math.radians(el)))), fill=(150, 150, 170), width=1)
    lab(rc, hz_, "落とし口 z %.2f → 床 z %.1f = %.1f m・%.2f s" % (hz_, X.Z_ARENA, PARAMS["bridge"]["drop_m"], PARAMS["bridge"]["t_drop_s"]), CYA, f14, 14, 60, Pz, ds)
    lab(P["tb_tip_r"], X.deck_z(P["tb_tip_r"]), "先の端 r %.1f・z %.2f（輪 B の管の下端の %.1f m 下・水平 %.1f m 外）" % (
        P["tb_tip_r"], X.deck_z(P["tb_tip_r"]), ringB[0] - ringB[2] - X.deck_z(P["tb_tip_r"]), P["tb_tip_r"] - ringB[1] - ringB[2]), YEL, f12, -250, -74, Pz, ds)
    lab(50, 0, "闘技場の縁 r 50", DIM, f12, -40, 8, Pz, ds)
    lab(44, X.Z_ARENA, "遮蔽 r 44", DIM, f12, -30, -44, Pz, ds)
    lab(0, X.Z_ARENA, "制圧エリア r 20.9〜50（床 z −5.9）", DIM, f12, -230, 10, Pz, ds)
    lab(rc, X.Z_ARENA, "着地の印", WHITE, f12, 34, -24, Pz, ds)
    lab(-14, ringA[0], "輪 A", WHITE, f12, -44, -8, Pz, ds)
    lab(-24, ringB[0], "輪 B", WHITE, f12, -44, -8, Pz, ds)
    lab(ex_, ez_, "採取台のカメラ（上端 +20.5°）", (190, 190, 205), f12, -250, -104, Pz, ds)
    y0 = head + Hm + 10
    d.text((12, y0), "コアの側の拡大（降り方の推し = 落とし口 + 鎖の筒）", fill=WHITE, font=f16)
    im.paste(sub, (0, y0 + 28))
    # 右の余白に降り方の数
    tx = Wz + 16
    ty = y0 + 30
    rows = [ln.strip() for ln in q5.splitlines() if ("案 J" in ln or "案 H" in ln or "坂で降りる" in ln or "m/s:" in ln or "闘技場から採取台" in ln)]
    f = font(12)
    for ln in rows:
        t = re.sub(r"【導】|（制圧エリア r 20\.9〜50・遮蔽の輪 r 43〜45）", "", ln)
        cur = ""
        for ch in t:
            if d.textlength(cur + ch, font=f) > Wm - tx - 10:
                d.text((tx, ty), cur, fill=(215, 215, 228), font=f)
                ty += 16
                cur = ch
            else:
                cur += ch
        d.text((tx, ty), cur, fill=(215, 215, 228), font=f)
        ty += 20
    save(im, "EXT0_3_bridge_side.jpg")


# ================================================================ 4. 框の絵（Blender の仮の形）
def grid(cells, cw, title, sub_title, name):
    head = 70
    lab_h = 30
    rows = []
    for row in cells:
        r = []
        for (path, lab_) in row:
            imc = Image.open(path).convert("RGB")
            r.append((imc.resize((cw, round(imc.height * cw / imc.width)), Image.LANCZOS), lab_))
        rows.append(r)
    ncol = max(len(r) for r in rows)
    W = ncol * cw + (ncol - 1) * 6
    H = head + sum(r[0][0].height + lab_h + 6 for r in rows)
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    d.text((12, 6), title, fill=WHITE, font=font(24))
    d.text((12, 40), sub_title, fill=DIM, font=font(15))
    y = head
    for r in rows:
        x = 0
        for imc, lab_ in r:
            d.text((x + 8, y + 4), lab_, fill=WHITE, font=font(16))
            im.paste(imc, (x, y + lab_h))
            x += cw + 6
        y += r[0][0].height + lab_h + 6
    save(im, name)


def fig_frames():
    dn = os.path.join(X.WORK, "run_R_down", "render")
    up = os.path.join(X.WORK, "run_R_up", "render")

    def p(dir_, nm):
        q = os.path.join(dir_, nm + "_bloom.png")
        return q if os.path.exists(q) else os.path.join(dir_, nm + ".png")
    note = "仮の形（箱と板・設計の道具の光）= 形と配置を読むための絵。質感・発光の強さは製品の見えではない。盤面の下の地面は外し、霧は雲の類の円盤で代えた"
    grid([[(p(dn, "v3"), "(a) 参照と同じ上空の框 v3 — 中州 2 + 倒れた橋 2"), (p(up, "v3"), "(a) 同じ框 — 立った橋 2（終盤まで）")],
          [(p(dn, "x_ent_SE"), "(b) 外環の入口（橋の根元）から中州 南東 を見る（カメラ 1.45 m）"), (p(dn, "x_ent_NW"), "(b) 同じ位置を 180° 回した赤の側 = 中州 北西")]],
         800, "EXT0 ④ 框の絵 1 — 上空と中州（既定案 R）", note, "EXT0_4_frames_aerial_island.jpg")
    grid([[(p(up, "x_root_SW"), "(c) 積み替えの台から立った橋を見る = 床板が壁（軌条が登る）+ 閂"), (p(up, "x_base_SW"), "青の出撃点から立った橋（南西・179 m）")],
          [(p(dn, "x_root_SW"), "(c) 積み替えの台から倒れた橋を見る"), (p(dn, "x_deck_SW"), "(c) 倒れた橋の上（軸から 60%）からコアを見る・青 = 順光")],
          [(p(dn, "x_head_SW"), "(c) 採取台の 14 m 手前 — 輪 B の下へ入る"), (p(dn, "x_deck_NE"), "同じ位置の赤の側（北東の橋）= 太陽の側を向く")],
          [(p(dn, "x_arena_SW"), "(d) 闘技場の縁の近く（r 46）から見上げる = 頭上の橋（北東）の鎖の筒 2 本と着地の印（採取台は画面の上端の外）"), (p(up, "x_ring_SW"), "外環を走りながら（橋の 40 m 手前）= 塔と立った葉")]],
         800, "EXT0 ⑤ 框の絵 2 — 可動橋（既定案 R・南西の橋 = 青の側）", note, "EXT0_5_frames_bridge.jpg")


def main():
    want = [a for a in sys.argv[1:] if not a.startswith("-")] or ["top", "island", "side", "frames"]
    B0 = None
    if set(want) & {"top", "island", "side"}:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            B0 = C.make(routes=False, quiet=True)
    if "top" in want:
        fig_top(B0)
    if "island" in want:
        fig_island(B0)
    if "side" in want:
        fig_side(B0)
    if "frames" in want:
        fig_frames()


if __name__ == "__main__":
    main()
