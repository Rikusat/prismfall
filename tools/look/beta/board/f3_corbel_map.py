# -*- coding: utf-8 -*-
"""β F3（Ric 2026-11-26 05:23「受けの石は必ず支柱 H1 の頂に乗る・宙に浮いた受けの石の数 = 0 を上から見た図で」）:
   建材（data/cc_halo_b.build.json）の組んだ下書き（xgear.CCKitAsset 1606381815 = 入にしたとき）を上から描く。読むだけ。
   後 = 支柱 H1 の頂の実寸（cc_stage9 が三角形で測った値 = build.json の s9 の report）・受けの石（CC_BEAM_01_FOOT の外接の箱）・梁（足を平らにした写し）
   前 = 05:23 に Ric が見た版（引数 2 = 前の build.json。git show f5b4708:data/cc_halo_b.build.json）の梁の足（= 受けの石・梁の長さの割合 = cc_kit_derive の記録）
   受けの石ごとに「外接の箱の 4 隅が全部 支柱の頂の実寸の内か」（許容なし）を数え、外の物を赤で描く（数 = 宙に浮いた受けの石）。
   py -3 -X utf8 tools/look/beta/board/f3_corbel_map.py <出力> [前の build.json]"""
import json
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(REPO, "assets", "preview", "CC", "P11_6_corbels_top.jpg")
PREV = sys.argv[2] if len(sys.argv) > 2 else None
F = ImageFont.truetype(r"C:\Windows\Fonts\meiryo.ttc", 22)
Fs = ImageFont.truetype(r"C:\Windows\Fonts\meiryo.ttc", 15)
BIT_HALO = 134217728
# 梁の足（受けの石）の長手の範囲 = 長さの割合（cc_kit_derive の記録 feet_x から FOOT_PAD 0.02 を戻した値）・奥行き = 梁の厚みの割合（足の下 10% の幅 ÷ 厚み）
FEET = {"CC_BEAM_01": ([(-0.3924, -0.2691), (0.1947, 0.3376)], 0.90), "CC_BEAM_02": ([(-0.4350, -0.2776), (0.2815, 0.4370)], 0.93)}
S = 1500
K = (S / 2 - 40) / 88.0          # 画素 / m（r 88 m まで）
C = S / 2


def rect(cx, cy, yaw, L, T, u0=None, u1=None):
    """中心・向き（度）・長さ L（向きの軸）・厚み T の長方形の 4 隅。u0〜u1 を渡すと長さの軸の一部（割合）だけ"""
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    a0, a1 = (-L / 2, L / 2) if u0 is None else (u0 * L, u1 * L)
    return [(cx + a * c - b * s, cy + a * s + b * c) for a, b in ((a0, -T / 2), (a1, -T / 2), (a1, T / 2), (a0, T / 2))]


def inside(p, q):
    sg = []
    for k in range(4):
        a, b = q[k], q[(k + 1) % 4]
        sg.append((b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]))
    return all(v >= -1e-9 for v in sg) or all(v <= 1e-9 for v in sg)


def panel(js, HR, HT, title):
    A = js["assets"]
    inst = js["instances"]
    s9 = [i for i in inst if i["kind"] == "s9_halo"]
    pillars = [i for i in s9 if i["key"] == "CC_HALO_PILLAR_01_STR"]
    corbels = [i for i in s9 if i["key"] == "CC_BEAM_01_FOOT"]
    if corbels:
        beams = [i for i in s9 if i["key"] in ("CC_BEAM_01_NF", "CC_BEAM_02_NF")]
    else:      # 05:23 の版 = 入にしたときに出ている梁（前の梁のうちこのビットで隠さない物 + 並べ直した梁）
        beams = [i for i in inst if i["kind"] == "beam" and BIT_HALO not in (i.get("pxoff") or [])] + [i for i in s9 if i["key"] in FEET]
    im = Image.new("RGB", (S, S + 70), (22, 20, 30))
    d = ImageDraw.Draw(im)

    def P(x, y):
        return (C + x * K, 70 + C - y * K)
    for b in beams:
        a = A[b["key"]]
        d.polygon([P(*p) for p in rect(b["x"], b["y"], b["yaw"], a["L"] * b["sx"], a["T"] * b["sy"])], outline=(150, 140, 190), fill=(52, 48, 70))
    pq = []
    for p in pillars:
        q = rect(p["x"], p["y"], p["yaw"], 2.0 * HR, 2.0 * HT)
        pq.append(q)
        d.polygon([P(*pt) for pt in q], outline=(255, 210, 120), width=2)
    stones = []
    if corbels:
        for c_ in corbels:
            a = A[c_["key"]]
            stones.append(rect(c_["x"], c_["y"], c_["yaw"], a["L"] * c_["sx"], a["T"] * c_["sy"]))
    else:
        for b in beams:
            a = A[b["key"]]
            fx, tk = FEET[b["key"]]
            for (u0, u1) in fx:
                stones.append(rect(b["x"], b["y"], b["yaw"], a["L"] * b["sx"], a["T"] * b["sy"] * tk, u0, u1))
    # 3 つに分ける: 緑 = 外接の箱の 4 隅が全部 頂の内 / 橙 = 芯は頂の上・縁がはみ出す / 赤 = 芯が頂の上に無い（宙に浮く）
    def cls(q):
        if any(all(inside(pt, pq_) for pt in q) for pq_ in pq):
            return 0
        cx, cy = sum(p_[0] for p_ in q) / 4.0, sum(p_[1] for p_ in q) / 4.0
        return 1 if any(inside((cx, cy), pq_) for pq_ in pq) else 2
    COL = {0: (120, 230, 150), 1: (255, 170, 60), 2: (255, 60, 60)}
    oks = [cls(q) for q in stones]
    n_in, n_over, n_float = (sum(1 for o in oks if o == k) for k in (0, 1, 2))
    for q, ok in zip(stones, oks):
        d.polygon([P(*pt) for pt in q], fill=COL[ok])
    d.text((16, 8), title, fill=(255, 255, 255), font=F)
    d.text((16, 38), "受けの石 %d = 緑 頂の内 %d（外接の箱の 4 隅が全部・許容なし）/ 橙 芯は頂の上・縁がはみ出す %d / 赤 宙に浮く（芯の下に支柱が無い）%d" % (len(stones), n_in, n_over, n_float),
           fill=(120, 230, 150) if (n_float + n_over) == 0 else (255, 120, 90), font=Fs)
    for ang, nm in ((0, "東"), (90, "北（赤）"), (180, "西"), (270, "南（青）")):
        x, y = P(84 * math.cos(math.radians(ang)), 84 * math.sin(math.radians(ang)))
        d.text((x - 20, y - 10), nm, fill=(200, 200, 220), font=Fs)
    # 拡大 = 南の途切れ目（270°・30 m）と西の端の柱・橋脚（250.7°）のまわり
    zx0, zy0, zw = -34.0, -88.0, 50.0
    Z = 560 / zw
    sub = Image.new("RGB", (560, 560), (22, 20, 30))
    dz = ImageDraw.Draw(sub)

    def zp(x, y):
        return ((x - zx0) * Z, (zy0 + zw - y) * Z)
    for b in beams:
        a = A[b["key"]]
        dz.polygon([zp(*p) for p in rect(b["x"], b["y"], b["yaw"], a["L"] * b["sx"], a["T"] * b["sy"])], outline=(150, 140, 190), fill=(52, 48, 70))
    for q in pq:
        dz.polygon([zp(*pt) for pt in q], outline=(255, 210, 120), width=3)
    for q, ok in zip(stones, oks):
        dz.polygon([zp(*pt) for pt in q], fill=COL[ok])
    dz.text((10, 6), "拡大: 南（250〜290°）", fill=(255, 255, 255), font=Fs)
    im.paste(sub, (S // 2 - 280, S // 2 - 210))
    d.rectangle([S // 2 - 282, S // 2 - 212, S // 2 + 281, S // 2 + 351], outline=(255, 255, 255), width=2)
    return im, len(pillars), len(stones), n_float, len(beams), n_over, n_in


def main():
    js = json.load(open(os.path.join(REPO, "data", "cc_halo_b.build.json"), encoding="utf-8"))
    PT = js["s9"]["report"]["corbels"]["pillar_top"]          # 支柱の頂の実寸（cc_stage9 が三角形で測った = 頂から 5 cm の帯）
    HR, HT = float(PT["half_r"]), float(PT["half_t"])
    after = panel(js, HR, HT, "後: 受けの石を支柱の頂へ（黄 = 支柱 H1 の頂の実寸 %.2f × %.2f m・灰 = 梁〔足を平らにした写し〕）" % (2 * HR, 2 * HT))
    print("[F3-CORBEL-MAP] 後: 支柱 %d・受けの石 %d・梁 %d ｜ 頂の内 %d・はみ出し %d・宙に浮く %d" % (after[1], after[2], after[4], after[6], after[5], after[3]))
    ims = [after[0]]
    if PREV:
        jp = json.load(open(PREV, encoding="utf-8"))
        before = panel(jp, HR, HT, "前（05:23 に見た版）: 梁の足 = 受けの石（足の範囲 = 足の下 10% の幅）")
        print("[F3-CORBEL-MAP] 前: 支柱 %d・梁の足 %d・梁 %d ｜ 頂の内 %d・はみ出し %d・宙に浮く %d" % (before[1], before[2], before[4], before[6], before[5], before[3]))
        ims = [before[0], after[0]]
    W = sum(i.size[0] for i in ims) + 10 * (len(ims) - 1)
    sheet = Image.new("RGB", (W, ims[0].size[1]), (10, 10, 14))
    x = 0
    for i in ims:
        sheet.paste(i, (x, 0))
        x += i.size[0] + 10
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    sheet.save(OUT, quality=90)
    print("[F3-CORBEL-MAP] → %s" % OUT)


if __name__ == "__main__":
    main()
