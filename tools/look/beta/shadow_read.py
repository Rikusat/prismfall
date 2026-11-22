# -*- coding: utf-8 -*-
"""docs/93 P0-1: 機体が床に落としている物の名指し（run_shadow.sh の枚を読む）。
   py -3 -X utf8 tools/look/beta/shadow_read.py <dir> [--sheet]
   各框・各ロールで: 出した枚 v − 隠した枚 h。機体そのものの画素（差が大きい所を膨らませた域）を除き、
   残りの床で「v が h より暗い」画素の数と暗さの平均を数える（L* の差 ≥ 1.5）。明るくなった画素（映り込み・足元の灯）も別に数える。
   状態 = base / nocontact / noao / norefl。base の暗い画素がどの状態で消えるか = 描いている物。bodyshadow = 陽性対照（本体が影を落とす）。"""
import os
import sys

import numpy as np
from PIL import Image, ImageFilter

sys.stdout.reconfigure(encoding="utf-8")
d = sys.argv[1]
states = open(os.path.join(d, "states.txt"), encoding="utf-8").read().strip().split(",")
# states[0] = A・states[k] = B<k>
idx = {s: k for k, s in enumerate(states)}
frames = sorted({f.split("_")[1] + "_" + f.split("_")[2] for f in os.listdir(d) if f.startswith("frame_") and f.endswith("_A.png")})


def load(fr, k):
    p = os.path.join(d, "frame_%s_%s.png" % (fr, "A" if k == 0 else "B%d" % k))
    return np.asarray(Image.open(p).convert("RGB")).astype(np.float32) / 255.0


def lstar(rgb):
    lin = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    y = 0.2126 * lin[..., 0] + 0.7152 * lin[..., 1] + 0.0722 * lin[..., 2]
    return np.where(y > 0.008856, 116 * np.cbrt(y) - 16, 903.3 * y)


def body_mask(v, h):
    big = (np.abs(v - h).max(axis=2) > 0.16)
    im = Image.fromarray((big * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(9))
    return np.asarray(im) > 0


rows = []
sheet = "--sheet" in sys.argv
for fr in frames:
    for role in ("OP", "DF", "AS"):
        bv, bh = load(fr, idx[role + "-base:v"]), load(fr, idx[role + "-base:h"])
        mask = body_mask(bv, bh)
        H, W = mask.shape
        ys, xs = np.where(mask)
        if len(ys) == 0:
            print("🔴 %s %s: 機体の画素が無い（隠す・出すが効いていない）" % (fr, role)); continue
        # 機体の周り（外接の箱を上下左右へ広げた窓）の床だけを見る
        x0, x1 = max(0, xs.min() - 120), min(W, xs.max() + 120)
        y0, y1 = max(0, ys.min() - 20), min(H, ys.max() + 200)
        win = np.zeros_like(mask); win[y0:y1, x0:x1] = True
        floor = win & ~mask
        line = "%s %s ｜ 機体 %d 画素・見る床 %d 画素" % (fr, role, mask.sum(), floor.sum())
        for st in ("base", "nocontact", "noao", "norefl"):
            v, h = load(fr, idx["%s-%s:v" % (role, st)]), load(fr, idx["%s-%s:h" % (role, st)])
            dl = lstar(v) - lstar(h)
            dark = floor & (dl <= -1.5)
            bright = floor & (dl >= 1.5)
            line += " ｜ %s 暗 %d（平均 %.1f・最大 %.1f）明 %d" % (st, dark.sum(), -dl[dark].mean() if dark.any() else 0, -dl[floor].min(), bright.sum())
            if sheet and st == "base":
                amp = np.clip(0.5 + dl / 20.0, 0, 1)
                rgb = np.stack([amp, amp, amp], axis=2); rgb[mask] = (0.2, 0.2, 0.5)
                Image.fromarray((rgb[y0:y1, x0:x1] * 255).astype(np.uint8)).save(os.path.join(d, "diff_%s_%s.png" % (fr, role)))
                Image.fromarray((v[y0:y1, x0:x1] * 255).astype(np.uint8)).save(os.path.join(d, "crop_%s_%s.png" % (fr, role)))
        # 陽性対照: 本体が影を落とす（xgear.GearShadow 1）− base の出した枚
        ps = load(fr, idx[role + "-bodyshadow:v"])
        dl = lstar(ps) - lstar(bv)
        dark = floor & (dl <= -1.5)
        line += " ｜ 陽性（本体の影）暗 %d（平均 %.1f）" % (dark.sum(), -dl[dark].mean() if dark.any() else 0)
        print(line)
    # 陰性対照: A と A2（同じ状態）の差
    a, a2 = load(fr, 0), None
    p2 = os.path.join(d, "frame_%s_A2.png" % fr)
    if os.path.exists(p2):
        a2 = np.asarray(Image.open(p2).convert("RGB")).astype(np.float32) / 255.0
        dl = lstar(a) - lstar(a2)
        print("%s 陰性対照（A 対 A2 = 同じ状態）｜ |ΔL*| ≥ 1.5 の画素 %d / %d" % (fr, (np.abs(dl) >= 1.5).sum(), dl.size))
