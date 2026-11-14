# -*- coding: utf-8 -*-
"""L-B 段 1: 結晶の数を UE の枚で測る（段 0 と同じ計器 = lb_crystal_proto.crystal_metrics・結晶の画素の中 = 類の色の枚の型抜き）。
   使い方: py -3 crys_eval.py <枚の dir> <類の色の状態> <状態,状態,…> [--frames a,b] [--dbg 状態:状態]
   --dbg = 検査の状態（GemDebug 1 / 2）: 結晶の画素のうち R（面の表の残差 ÷ 2cm）が立った割合"""
import glob
import io
import json
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, r"C:\Users\佐藤　陸\prismfall\prismfall\tools\look")
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import lb_crystal_proto as CP  # noqa: E402
import lb_gap as G  # noqa: E402

d, id_sfx, states = sys.argv[1], sys.argv[2], sys.argv[3].split(",")
frames = "xcr,xck,vf,xrc,xcc,m2".split(",")
dbg = []
for i, a in enumerate(sys.argv):
    if a == "--frames":
        frames = sys.argv[i + 1].split(",")
    if a == "--dbg":
        dbg = sys.argv[i + 1].split(":")
idx = {c: i + 1 for i, c in enumerate(G.GEOM_ORDER)}


def fr(n, s):
    c = glob.glob(os.path.join(d, "frame_*_%s_%s.png" % (n, s)))
    c = [q for q in c if os.path.basename(q).split("_", 2)[2] == "%s_%s.png" % (n, s)]      # 🔴 Windows の glob は大文字小文字を分けない（va と vA）
    return c[0] if len(c) == 1 else None


out = {}
KEYS = ("L_p50", "glint_contrast", "sparkle_per_100k", "dark_frac", "mosaic_sd", "sat", "bright_frac")
print("| 框 | 類 | 状態 | 画素 | L* p5 / p50 / p95 / p99 | p99 − p50 | きらめきの塊 /10 万 | 明るい画素 | 暗い画素 | 面の中の明暗 | 彩度 |")
agg = {}
for f in frames:
    idp = fr(f, id_sfx)
    if not idp:
        continue
    cm = G.class_map(idp, Image.open(idp).size)
    for cls in ("CRYSTAL", "CORE"):
        mask = cm == idx[cls]
        if mask.sum() < 1500:
            continue
        for s in states:
            p = fr(f, s)
            if not p:
                continue
            rgb = np.asarray(Image.open(p).convert("RGB"))
            m = CP.crystal_metrics(rgb, mask)
            out["%s_%s_%s" % (f, cls, s)] = m
            agg.setdefault((cls, s), []).append(m)
            print("| %s | %s | %s | %d | %.1f / %.1f / %.1f / %.1f | %.1f | %.1f | %.2f%% | %.1f%% | %.2f | %.2f |" % (
                f, cls, s, m["px"], m["L_p5"], m["L_p50"], m["L_p95"], m["L_p99"], m["glint_contrast"], m["sparkle_per_100k"], 100 * m["bright_frac"], 100 * m["dark_frac"],
                m["mosaic_sd"], m["sat"]))
        for s in dbg:
            p = fr(f, s)
            if not p:
                continue
            a = np.asarray(Image.open(p).convert("RGB")).astype(np.float32)
            r, g, b = a[..., 0][mask], a[..., 1][mask], a[..., 2][mask]
            print("| %s | %s | 検査 %s | %d | R の平均 %.1f・G の平均 %.1f・B の平均 %.1f ｜ R > B の画素 %.2f%%・G > B の画素 %.2f%% |" % (
                f, cls, s, int(mask.sum()), r.mean(), g.mean(), b.mean(), 100.0 * float((r > b + 8).mean()), 100.0 * float((g > b + 8).mean())))
print("\n平均（框の平均）:")
for (cls, s), ms in sorted(agg.items()):
    print("  %-8s %-4s n=%d ｜ L* p50 %.1f ｜ p99 − p50 %.1f ｜ きらめきの塊 %.1f /10 万 ｜ 暗い画素 %.1f%% ｜ 面の中の明暗 %.2f ｜ 彩度 %.2f ｜ 明るい画素 %.2f%%" % (
        cls, s, len(ms), np.mean([m["L_p50"] for m in ms]), np.mean([m["glint_contrast"] for m in ms]), np.mean([m["sparkle_per_100k"] for m in ms]),
        100 * np.mean([m["dark_frac"] for m in ms]), np.mean([m["mosaic_sd"] for m in ms]), np.mean([m["sat"] for m in ms]), 100 * np.mean([m["bright_frac"] for m in ms])))
json.dump(out, io.open(os.path.join(d, "crys_eval.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
