# -*- coding: utf-8 -*-
"""L-B 段 0: 結晶の数を同じ計器で並べる（UE の今の枚 = 前 / (a) / (b) と、オフラインの試作 old / v2）+ 視点を回したときの平均 + 図。"""
import glob
import io
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, r"C:\Users\佐藤　陸\prismfall\prismfall\tools\look")
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import lb_crystal_proto as CP  # noqa: E402
import lb_gap as G  # noqa: E402

S = os.path.dirname(os.path.abspath(__file__))
F2 = r"C:\Users\佐藤　陸\AppData\Local\Temp\claude\dc90ace8c32ba409\ca162782-7bfe-49a5-9836-155c150142c8\scratchpad\c2ng\f2"
C1 = os.path.join(S, "c1")
PR = os.path.join(S, "proto")
out = {}


def fr(d, n, s):
    c = glob.glob(os.path.join(d, "frame_*_%s_%s.png" % (n, s)))
    assert len(c) == 1, (n, s, c)
    return c[0]


print("■ UE の今の枚（C-2N-G の最終のラン f2・1600 × 900）= 結晶の画素の中（型抜き = 類の色の枚 c1 の同じ框）")
idx = {c: i + 1 for i, c in enumerate(G.GEOM_ORDER)}
for frame, cls, label in (("xcr", "CRYSTAL", "外周の群れ xcr"), ("xck", "CRYSTAL", "衛星の群れ xck"), ("xcc", "CORE", "コア xcc")):
    cm = G.class_map(fr(C1, frame, "B2"), (1600, 900))
    mask = cm == idx[cls]
    for sfx, lab in (("B1", "前（look 0）"), ("A", "(a) 偽装"), ("B2", "(b) 半透明")):
        rgb = np.asarray(Image.open(fr(F2, frame, sfx)).convert("RGB"))
        m = CP.crystal_metrics(rgb, mask)
        out["ue_%s_%s" % (frame, sfx)] = m
        print("  %-14s %-10s 画素 %7d ｜ L* p5 %.1f / p50 %.1f / p95 %.1f / p99 %.1f ｜ p99 − p50 %.1f ｜ きらめきの塊 %.1f /10 万 ｜ 明るい画素 %.2f%% ｜ 暗い画素 %.1f%% ｜ 面の中の明暗 %.2f ｜ 彩度 %.2f" % (
            label, lab, m["px"], m["L_p5"], m["L_p50"], m["L_p95"], m["L_p99"], m["glint_contrast"], m["sparkle_per_100k"], 100 * m["bright_frac"], 100 * m["dark_frac"], m["mosaic_sd"], m["sat"]))

print("\n■ 試作（オフライン・960 × 540）= 視点を 45° ずつ 8 方向に回した平均（最小〜最大）")
for v in ("old", "v2", "v2_flatenv", "v2_nobounce", "v2_noglitter"):
    ms = []
    for k in range(8):
        lin, hit = CP.render(640, v, yaw=45.0 * k)
        ms.append(CP.crystal_metrics(CP.tonemap(lin), hit))
    agg = {key: (float(np.mean([m[key] for m in ms])), float(np.min([m[key] for m in ms])), float(np.max([m[key] for m in ms]))) for key in ms[0]}
    out["orbit_" + v] = agg
    print("  %-13s L* p50 %.1f ｜ p99 − p50 %.1f（%.1f〜%.1f）｜ きらめきの塊 %.1f /10 万（%.1f〜%.1f）｜ 明るい画素 %.2f%% ｜ 暗い画素 %.1f%% ｜ 面の中の明暗 %.2f（%.2f〜%.2f）｜ 彩度 %.2f" % (
        v, agg["L_p50"][0], agg["glint_contrast"][0], agg["glint_contrast"][1], agg["glint_contrast"][2], agg["sparkle_per_100k"][0], agg["sparkle_per_100k"][1],
        agg["sparkle_per_100k"][2], 100 * agg["bright_frac"][0], 100 * agg["dark_frac"][0], agg["mosaic_sd"][0], agg["mosaic_sd"][1], agg["mosaic_sd"][2], agg["sat"][0]))
json.dump(out, io.open(os.path.join(S, "crystal_eval.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# ---- 図
font = ImageFont.truetype(r"C:\Windows\Fonts\meiryo.ttc", 20)
W, H = 800, 450
cells = [("今の製品 (a) 不透明のまま偽装（UE・框 xcr の切り出し）", Image.open(fr(F2, "xcr", "A")).convert("RGB").crop((100, 60, 1380, 780))),
         ("今の製品 (b) 半透明（UE・同じ框）", Image.open(fr(F2, "xcr", "B2")).convert("RGB").crop((100, 60, 1380, 780))),
         ("試作 old = 今の形 + 不透明のパステル（(a) を同じ光で模した）", Image.open(os.path.join(PR, "proto_old.png"))),
         ("試作 v2 = 新しい形 + 中を追う材（設計 §5）", Image.open(os.path.join(PR, "proto_v2.png"))),
         ("v2 から「明暗のある環境」を抜く（一様な薄紫が映る = 今の盤面の空）", Image.open(os.path.join(PR, "proto_v2_flatenv.png"))),
         ("v2 から「微小な面のきらめき」を抜く", Image.open(os.path.join(PR, "proto_v2_noglitter.png")))]
sheet = Image.new("RGB", (W * 2, (H + 34) * 3 + 40), (10, 12, 26))
d = ImageDraw.Draw(sheet)
d.text((10, 8), "L-B 段 0 結晶の設計の試作（オフライン・UE ではない）— 上段 = 今の製品 / 中段 = 同じ光で old と v2 / 下段 = v2 から部品を抜いた対照", font=font, fill=(255, 220, 140))
for i, (cap, im) in enumerate(cells):
    x, y = (i % 2) * W, 40 + (i // 2) * (H + 34)
    sheet.paste(im.resize((W, H), Image.LANCZOS), (x, y + 30))
    d.text((x + 8, y + 3), cap, font=font, fill=(235, 235, 245))
os.makedirs(os.path.join(S, "figs"), exist_ok=True)
sheet.save(os.path.join(S, "figs", "LB0_5_crystal_proto.jpg"), quality=90)
print("fig ok")
