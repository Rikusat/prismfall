#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_glow_check.py — 🔴 v40 §0b 画素判定ゲート（不具合43 の恒久対策）

docs/40 §0b:「見た目の量」を検査に含める = 画面上の**大きく光る塊**が無いことを画素で判定する。
不具合42/43 の真因は「検査が幾何を測り、Ric が見るブルームを測っていなかった」こと。
本ツールはスクリーンショットの**輝度の連結領域**を見て、大きな明るい塊（= 巨大光球）を検出する。

判定:
  ・輝度 > 閾値（既定 235/255）の画素を「明るい」とする
  ・4 近傍の連結成分の**最大の面積（画素数 / 画面画素数）**で測る（= 球のような「塊」を捕まえる）
  ・面積が THRESH_AREA（既定 6%）を超え、かつ**縦横比が球状**（0.4〜2.5）なら 🔴（大きく光る球）
    → 縦長の光柱（turf 柱・執行白柱）は縦横比で除外し誤検出しない（面積でなく形で区別）
  ・HUD 帯（下 15%）は除外（ゲージ・アイコンの発光を誤検出しない）

使い方:
  py -3 tools/xgear_glow_check.py <png>            # 単発
  py -3 tools/xgear_glow_check.py --dir <shots>    # フォルダ内の最新数枚

⚠ 限界（正直に）: これは「同一環境の実写」に対する検査であり、Ric の実機の別環境の絶対保証ではない
   （docs/13 §11 の段階論）。だが「幾何 census では捕まらないブルームを CC 側で捕まえる」= 不具合43 の穴を塞ぐ。
"""
from __future__ import annotations

import argparse
import glob
import os
import sys
from collections import deque

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

BRIGHT = 235          # 明るい画素の輝度閾値
THRESH_AREA = 0.06    # 最大連結成分の面積（画面比）がこれを超え、かつ球状なら 🔴
ASPECT_LO = 0.4       # 縦横比がこの範囲なら「球状」（外は柱・帯 = 除外）
ASPECT_HI = 2.5
HUD_BOTTOM = 0.15     # 下 15% は HUD（除外）
DOWNSCALE = 4         # 連結成分探索は縮小して高速化（塊の大きさ判定には十分）


def largest_bright_blob(path):
    from PIL import Image
    im = Image.open(path).convert("L")
    W, H = im.size
    sw, sh = W // DOWNSCALE, H // DOWNSCALE
    im = im.resize((sw, sh))
    px = im.load()
    cut_y = int(sh * (1.0 - HUD_BOTTOM))   # これより下は HUD
    seen = [[False] * sw for _ in range(sh)]
    best_area = 0
    best_box = None
    scr = sw * cut_y
    for y0 in range(cut_y):
        for x0 in range(sw):
            if seen[y0][x0] or px[x0, y0] < BRIGHT:
                continue
            q = deque([(x0, y0)])
            seen[y0][x0] = True
            minx = maxx = x0
            miny = maxy = y0
            area = 0
            while q:
                x, y = q.popleft()
                area += 1
                if x < minx: minx = x
                if x > maxx: maxx = x
                if y < miny: miny = y
                if y > maxy: maxy = y
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < sw and 0 <= ny < cut_y and not seen[ny][nx] and px[nx, ny] >= BRIGHT:
                        seen[ny][nx] = True
                        q.append((nx, ny))
            if area > best_area:
                best_area = area
                best_box = (minx * DOWNSCALE, miny * DOWNSCALE,
                            maxx * DOWNSCALE, maxy * DOWNSCALE)
    frac = best_area / scr if scr > 0 else 0.0
    aspect = 1.0
    if best_box:
        bw = max(1, best_box[2] - best_box[0])
        bh = max(1, best_box[3] - best_box[1])
        aspect = bw / bh
    return frac, aspect, best_box, (W, H)


def check(path):
    frac, aspect, box, wh = largest_bright_blob(path)
    bBlobLike = ASPECT_LO <= aspect <= ASPECT_HI
    ok = not (frac > THRESH_AREA and bBlobLike)
    print("[GLOW] %s  最大発光塊 面積 %.1f%%・縦横比 %.2f（閾値 面積 %.0f%%×球状）%s%s"
          % (os.path.basename(path), frac * 100.0, aspect, THRESH_AREA * 100.0,
             "✅ 大きく光る球なし" if ok else "🔴 大きく光る球あり（巨大光球の疑い = 不具合43）",
             ("" if box is None else "  box=%s" % (box,))))
    return ok


# 🔴 v46.1 --spheres モード（docs/13 §20「地上の発光体は球として読めてはならない」の機械判定）
#   任意距離帯の「球として読める輝点」を検出: 塊が ①面積 ≥ SPH_MIN_AREA（ノイズ除外）
#   ②縦横比 0.6〜1.6 ③充填率（塊画素 / bbox 面積）≥ 0.55（円板 ≈ π/4 = 0.785・線/柱は低い）
#   の全てを満たせば「球」🔴。空（画面上部 SKY_TOP 帯）は対象外（バルーンは Ric 設計 = 適法）。
SPH_MIN_AREA = 0.0004   # 画面の 0.04%（≈ 中距離の小玉）から拾う
SPH_ASPECT = (0.6, 1.6)
SPH_FILL = 0.55
SKY_TOP = 0.40          # 上 40% は空域（バルーン・遠景の月/太陽は法の対象外）


def sphere_blobs(path):
    from PIL import Image
    im = Image.open(path).convert("L")
    W, H = im.size
    sw, sh = W // DOWNSCALE, H // DOWNSCALE
    im2 = im.resize((sw, sh))
    px = im2.load()
    top_y = int(sh * SKY_TOP)
    cut_y = int(sh * (1.0 - HUD_BOTTOM))
    seen = [[False] * sw for _ in range(sh)]
    bad = []
    scr = sw * sh
    for y0 in range(top_y, cut_y):
        for x0 in range(sw):
            if seen[y0][x0] or px[x0, y0] < BRIGHT:
                continue
            q = deque([(x0, y0)])
            seen[y0][x0] = True
            area = 0
            minx = maxx = x0
            miny = maxy = y0
            while q:
                x, y = q.popleft()
                area += 1
                if x < minx: minx = x
                if x > maxx: maxx = x
                if y < miny: miny = y
                if y > maxy: maxy = y
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < sw and top_y <= ny < cut_y and not seen[ny][nx] \
                            and px[nx, ny] >= BRIGHT:
                        seen[ny][nx] = True
                        q.append((nx, ny))
            frac = area / scr
            bw = max(1, maxx - minx + 1)
            bh = max(1, maxy - miny + 1)
            aspect = bw / bh
            fill = area / float(bw * bh)
            if (frac >= SPH_MIN_AREA and SPH_ASPECT[0] <= aspect <= SPH_ASPECT[1]
                    and fill >= SPH_FILL):
                bad.append({"area": frac, "aspect": aspect, "fill": fill,
                            "box": (minx * DOWNSCALE, miny * DOWNSCALE,
                                    maxx * DOWNSCALE, maxy * DOWNSCALE)})
    return bad


def check_spheres(path):
    bad = sphere_blobs(path)
    if not bad:
        print("[GLOW-SPH] %s ✅ 球として読める地上輝点 0（docs/13 §20）" % os.path.basename(path))
        return True
    for b in bad:
        print("[GLOW-SPH] %s 🔴 球輝点 面積 %.2f%% 縦横比 %.2f 充填 %.2f box=%s"
              % (os.path.basename(path), b["area"] * 100.0, b["aspect"], b["fill"], b["box"]))
    return False


# 🔴 v46 §1c --near モード（docs/13 §19「至近ブルームは形を呑む」の機械判定）
#   至近（3〜5m）ギャラリー構図（xgear.GlowGallery）の 1 枚に対し、上位 K 個の発光塊を列挙し
#   各塊について ①面積 ≤ NEAR_AREA（至近の 0.5m 級中身 + 容器でも 8% 相当が上限）
#   ②白飛び率（塊のうち 輝度 ≥250 の芯の割合）≤ NEAR_WHITE — 芯が支配する塊 = 形が呑まれている。
NEAR_AREA = 0.08
NEAR_WHITE = 0.55
NEAR_TOPK = 6


def near_blobs(path):
    from PIL import Image
    im = Image.open(path).convert("L")
    W, H = im.size
    sw, sh = W // DOWNSCALE, H // DOWNSCALE
    im2 = im.resize((sw, sh))
    px = im2.load()
    cut_y = int(sh * (1.0 - HUD_BOTTOM))
    seen = [[False] * sw for _ in range(sh)]
    blobs = []
    scr = sw * cut_y
    for y0 in range(cut_y):
        for x0 in range(sw):
            if seen[y0][x0] or px[x0, y0] < BRIGHT:
                continue
            q = deque([(x0, y0)])
            seen[y0][x0] = True
            area = 0
            white = 0
            minx = maxx = x0
            miny = maxy = y0
            while q:
                x, y = q.popleft()
                area += 1
                if px[x, y] >= 250:
                    white += 1
                if x < minx: minx = x
                if x > maxx: maxx = x
                if y < miny: miny = y
                if y > maxy: maxy = y
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < sw and 0 <= ny < cut_y and not seen[ny][nx] \
                            and px[nx, ny] >= BRIGHT:
                        seen[ny][nx] = True
                        q.append((nx, ny))
            blobs.append({"area": area / scr, "white": (white / area) if area else 0.0,
                          "box": (minx * DOWNSCALE, miny * DOWNSCALE,
                                  maxx * DOWNSCALE, maxy * DOWNSCALE)})
    blobs.sort(key=lambda b: -b["area"])
    return blobs[:NEAR_TOPK]


def check_near(path):
    blobs = near_blobs(path)
    if not blobs:
        print("[GLOW-NEAR] %s 発光塊 0 — 対象が写っていない（構図を確認 = 判定不能を ✅ にしない）"
              % os.path.basename(path))
        return False
    all_ok = True
    for i, b in enumerate(blobs):
        ok = b["area"] <= NEAR_AREA and b["white"] <= NEAR_WHITE
        all_ok &= ok
        print("[GLOW-NEAR] %s 塊%d 面積 %.1f%%（≤%.0f%%）白飛び率 %.0f%%（≤%.0f%%）%s box=%s"
              % (os.path.basename(path), i + 1, b["area"] * 100.0, NEAR_AREA * 100.0,
                 b["white"] * 100.0, NEAR_WHITE * 100.0,
                 "✅" if ok else "🔴 形を呑む白飛び（docs/13 §19）", b["box"]))
    return all_ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="*")
    ap.add_argument("--dir", default="")
    ap.add_argument("--last", type=int, default=4)
    ap.add_argument("--near", action="store_true",
                    help="v46 §1c: 至近ギャラリー構図の判定（塊列挙 + 白飛び率 = docs/13 §19）")
    ap.add_argument("--spheres", action="store_true",
                    help="v46.1: 地上の発光球ゼロ判定（面積×縦横比×充填率・空域除外 = docs/13 §20）")
    a = ap.parse_args()
    files = list(a.paths)
    if a.dir:
        files += sorted(glob.glob(os.path.join(a.dir, "*.png")),
                        key=os.path.getmtime)[-a.last:]
    if not files:
        print("[GLOW] 対象 PNG なし")
        return 2
    all_ok = True
    for f in files:
        all_ok &= check_spheres(f) if a.spheres else (check_near(f) if a.near else check(f))
    if a.spheres:
        print("[GLOW-SPH] %s" % ("✅ 全構図で地上の発光球 0（球体禁止法）" if all_ok
                                 else "🔴 球として読める地上輝点あり — box を同定して消去"))
        return 0 if all_ok else 1
    if a.near:
        print("[GLOW-NEAR] %s" % ("✅ 至近でも形が読める（白飛びが形を呑んでいない）" if all_ok
                                  else "🔴 至近ブルームが形を呑んでいる — 発光を絞る（docs/13 §19）"))
    else:
        print("[GLOW] %s" % ("✅ すべて大きく光る塊なし" if all_ok
                             else "🔴 大きく光る塊を検出 — 上の box で位置を特定"))
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
