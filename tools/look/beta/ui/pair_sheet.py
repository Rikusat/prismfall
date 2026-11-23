# -*- coding: utf-8 -*-
"""同じ瞬間の枚を並べた画（β P2 の前と後）。run_ui.sh の枚（a_ b_ p_ d_ n_ c_ + 場面の名前）を読む。

  py -3 -X utf8 tools/look/beta/ui/pair_sheet.py <枚の dir> <出力 jpg> [--looks d,n] [--scenes m_040,e_hit_1] [--w 960] [--crop x0,y0,x1,y1]
    --looks  並べる見え（左から）。d = 見え 2（前）/ n = 見え 3（部品）/ c = HUD なし / p = 段 7 の 3 つなし / a・b = 最初の見え
    --scenes 場面（無ければ見え n の在る場面を全部）
    --crop   0〜1 の比で切る（例 0,0.7,0.45,1 = 左下）= 細部を大きく見る
"""
import argparse
import os
import sys

from PIL import Image, ImageDraw, ImageFont

LABEL = {"a": "最初", "b": "直描き", "p": "前（段 7 の 3 つなし）", "d": "前 = 見え 2", "n": "後 = 見え 3（部品）", "c": "HUD なし"}


def font(sz):
    for f in ("C:/Windows/Fonts/meiryo.ttc", "C:/Windows/Fonts/YuGothM.ttc", "arial.ttf"):
        try:
            return ImageFont.truetype(f, sz)
        except Exception:
            continue
    return ImageFont.load_default()


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("out")
    ap.add_argument("--looks", default="d,n")
    ap.add_argument("--scenes", default="")
    ap.add_argument("--w", type=int, default=960)
    ap.add_argument("--crop", default="")
    a = ap.parse_args()
    looks = [x for x in a.looks.split(",") if x]
    files = sorted(os.listdir(a.dir))
    if a.scenes:
        scenes = [s for s in a.scenes.split(",") if s]
    else:
        scenes = [f[2:-4] for f in files if f.startswith(looks[-1] + "_") and f.endswith(".png")]
    crop = [float(v) for v in a.crop.split(",")] if a.crop else None
    f = font(22)
    rows = []
    for sc in scenes:
        ims = []
        for lk in looks:
            p = os.path.join(a.dir, "%s_%s.png" % (lk, sc))
            if not os.path.exists(p):
                ims.append(None)
                continue
            im = Image.open(p).convert("RGB")
            if crop:
                W, H = im.size
                im = im.crop((int(crop[0] * W), int(crop[1] * H), int(crop[2] * W), int(crop[3] * H)))
            s = a.w / im.width
            ims.append(im.resize((a.w, int(im.height * s)), Image.LANCZOS))
        hh = max((i.height for i in ims if i), default=0)
        if hh == 0:
            continue
        row = Image.new("RGB", (a.w * len(looks) + 8 * (len(looks) - 1), hh + 34), (12, 12, 16))
        d = ImageDraw.Draw(row)
        for k, im in enumerate(ims):
            x = k * (a.w + 8)
            if im:
                row.paste(im, (x, 34))
            d.text((x + 8, 4), "%s ｜ %s" % (sc, LABEL.get(looks[k], looks[k])), fill=(255, 230, 120), font=f)
        rows.append(row)
    if not rows:
        print("枚が無い:", a.dir)
        return 1
    W = max(r.width for r in rows)
    out = Image.new("RGB", (W, sum(r.height + 6 for r in rows)), (0, 0, 0))
    y = 0
    for r in rows:
        out.paste(r, (0, y))
        y += r.height + 6
    out.save(a.out, quality=90)
    print(a.out, out.size, "場面", len(rows))
    return 0


if __name__ == "__main__":
    sys.exit(main())
