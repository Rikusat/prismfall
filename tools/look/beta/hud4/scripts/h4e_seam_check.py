# -*- coding: utf-8 -*-
"""HUD4e: 割った板のつなぎ目（3 つ割りの継ぎ目）で 1 px の細い線が切れたり 2 重にならないか。
  部品の画素 = 全部の枚 − その部品を隠した枚（同じ瞬間・時間を止めた口 16）。継ぎ目の左右 3 列の HUD の画素を行ごとに比べる:
    切れ = 継ぎ目の列だけ暗い（左右より 25 以上低い）/ 2 重 = 継ぎ目の列だけ明るい（左右より 25 以上高い）/ 段 = 左 3 列と右 3 列の平均が 25 以上違う
  使い方: py -3 -X utf8 seam_check.py <shot の置き場>（RECT の記録 ue.log と pt_all・pt_off を読む）"""
import re
import sys
import numpy as np
from PIL import Image

D = sys.argv[1]
A = np.asarray(Image.open(D + "/pt_all_s_1_start.png").convert("RGB")).astype(float)
Z = np.asarray(Image.open(D + "/pt_off_s_1_start.png").convert("RGB")).astype(float)
Lm = lambda x: 0.2126 * x[..., 0] + 0.7152 * x[..., 1] + 0.0722 * x[..., 2]   # noqa: E731
HUD0 = Lm(A) - Lm(Z)
HID = {}
def part_px(nm):
    core = nm[3:].replace("_L", "").replace("_R", "") if nm.startswith("H4_score_emblem") else nm[3:]
    if core not in HID:
        HID[core] = Lm(A) - Lm(np.asarray(Image.open(D + "/pt_h_%s_s_1_start.png" % core).convert("RGB")).astype(float))
    return HID[core]
RE = re.compile(r"形 3 絵 (H4_[a-z_0-9A-Z]+) 絵2 None 位置 ([\d.\-]+) ([\d.\-]+) 大きさ ([\d.]+) ([\d.]+) 割り ([\d.]+) [\d.]+ ([\d.]+)")
TEX = {"H4_capture_bar": (773, 65), "H4_feed_row": (406, 100), "H4_player_panel": (464, 180), "H4_score_emblem_L": (432, 167), "H4_score_emblem_R": (432, 167),
       "H4_boost_gauge": (616, 59)}
seen = set()
rows = []
for l in open(D + "/ue.log", encoding="utf-8", errors="replace"):
    m = RE.search(l)
    if not m:
        continue
    nm = m.group(1)
    x, y, w, h, ml, mr = (float(v) for v in m.groups()[1:])
    key = (nm, round(x), round(y))
    if key in seen or nm not in TEX:
        continue
    seen.add(key)
    tw, th = TEX[nm]
    k = h / th
    for side, xs in (("左", x + ml * tw * k), ("右", x + w - mr * tw * k)):
        c = int(round(xs))
        HUD = part_px(nm)   # 部品だけの画素 = 全部 − その部品を隠した枚（字・棒・印は両方に在る = 消える）
        y0, y1 = max(0, int(y)), min(HUD.shape[0], int(y + h) + 1)
        cut = dbl = step = n = 0
        worst = 0.0
        for yy in range(y0, y1):
            seg = HUD[yy, c - 3:c + 4]
            if len(seg) < 7 or np.max(np.abs(seg)) < 20:
                continue
            n += 1
            mid, lft, rgt = seg[3], seg[:3].mean(), seg[4:].mean()
            if mid < min(lft, rgt) - 25:
                cut += 1
            if mid > max(lft, rgt) + 25:
                dbl += 1
            if abs(lft - rgt) > 25:
                step += 1
            worst = max(worst, abs(lft - rgt))
        rows.append((nm, side, xs, y, n, cut, dbl, step, worst))
print("部品 | 継ぎ目 | x | 線の行 | 切れ | 2 重 | 段 | 左右の差の最大")
for r in rows:
    print("%s | %s | %.1f（y %.0f）| %d | %d | %d | %d | %.0f" % r)
