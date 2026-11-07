# -*- coding: utf-8 -*-
"""L-A: PRISMFALL（F-2）の走行の框の前後（xgear.LASeq の交互の撮影の隣どうし = 前 t → 後 t + 3s）を並べた 1 枚。
  🔴 世界は動いている（自動操縦）= 同じ瞬間ではない。比べるのは見え方の性格（数は tools/look/la_pf_ab.py の分布で）。
  使い方: py -3 -X utf8 tools/look/la_pf_pairs.py <枚の dir> --out assets/preview/F1/LA_PF_drive_before_after.jpg [--n 4]
"""
import argparse
import glob
import os
import re

from PIL import Image, ImageDraw

import la_export as E


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("--out", required=True)
    ap.add_argument("--n", type=int, default=4)
    a = ap.parse_args()
    log = open(os.path.join(a.dir, "XGear5.log"), encoding="utf-8", errors="replace").read()
    seq = [(float(m.group(1)), int(m.group(2))) for m in re.finditer(r"\[LA-SEQ\] 実秒 ([0-9.]+)（起動から）→ xgear\.LA (-?\d+)", log)]
    shots = sorted(glob.glob(os.path.join(a.dir, "shot_*_t*.png")), key=lambda p: float(re.search(r"_t([0-9.]+)\.png$", p).group(1)))

    def la_at(t):
        cur = None
        for ts, v in seq:
            if ts <= t:
                cur = v
        return cur
    rows = [(p, la_at(float(re.search(r"_t([0-9.]+)\.png$", p).group(1)))) for p in shots]
    pairs = [(rows[i][0], rows[i + 1][0]) for i in range(len(rows) - 1) if rows[i][1] == 0 and rows[i + 1][1] not in (0, None)]
    pairs = pairs[: a.n]
    tw, th_ = 640, 360
    im = Image.new("RGB", (2 * tw + 12, len(pairs) * (th_ + 8) + 46), E.NAVY)
    d = ImageDraw.Draw(im)
    d.text((14, 8), "PRISMFALL F-2 の走行の框（同じランの交互の撮影）前 = LA 0 / 後 = LA 511（3 秒後の枚）", fill=(255, 255, 255), font=E.font(22))
    for k, (pb, pa) in enumerate(pairs):
        y = 46 + k * (th_ + 8)
        im.paste(Image.open(pb).convert("RGB").resize((tw, th_), Image.LANCZOS), (0, y))
        im.paste(Image.open(pa).convert("RGB").resize((tw, th_), Image.LANCZOS), (tw + 12, y))
    im.save(a.out, quality=88)
    print("[LA-PF-PAIRS] %d 組 → %s" % (len(pairs), a.out))


if __name__ == "__main__":
    main()
