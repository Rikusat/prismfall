# -*- coding: utf-8 -*-
"""C-2N の図（assets/preview/CC/C2N_*.jpg）を作る。枚を格子に並べ、各枚の上に見出しを書く。
   py -3 -X utf8 c2n_figs.py <spec.json>
   spec = {"out": "...jpg", "title": "...", "cell_w": 800, "rows": [[{"img": path, "label": "..."} | null, ...], ...], "crop": {path: [l,t,r,b]}}"""
import io
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

FONT = r"C:\Windows\Fonts\meiryo.ttc"


def font(sz):
    try:
        return ImageFont.truetype(FONT, sz)
    except Exception:
        return ImageFont.load_default()


def main():
    spec = json.load(io.open(sys.argv[1], encoding="utf-8"))
    cw = spec.get("cell_w", 800)
    head = 40
    rows = spec["rows"]
    cells = []
    for row in rows:
        r = []
        for c in row:
            if c is None:
                r.append(None)
                continue
            im = Image.open(c["img"]).convert("RGB")
            if c.get("crop"):
                im = im.crop(tuple(c["crop"]))
            h = round(im.height * cw / im.width)
            r.append((im.resize((cw, h), Image.LANCZOS), c.get("label", "")))
        cells.append(r)
    ncol = max(len(r) for r in cells)
    rh = [max((c[0].height for c in r if c), default=0) + head for r in cells]
    W = ncol * cw + (ncol - 1) * 6
    # 題は幅で折り返す（絵文字は Meiryo に無いので書かない）
    title = spec.get("title", "").replace("🔴", "").strip()
    lines = []
    if title:
        tf = font(26)
        dd = ImageDraw.Draw(Image.new("RGB", (8, 8)))
        cur = ""
        for ch in title:
            if dd.textlength(cur + ch, font=tf) > W - 24:
                lines.append(cur)
                cur = ch
            else:
                cur += ch
        lines.append(cur)
    th = (14 + 36 * len(lines)) if lines else 0
    H = sum(rh) + (len(rh) - 1) * 6 + th
    out = Image.new("RGB", (W, H), (17, 17, 22))
    d = ImageDraw.Draw(out)
    for k, ln in enumerate(lines):
        d.text((12, 8 + 36 * k), ln, fill=(235, 235, 240), font=font(26))
    y = th
    for r, h in zip(cells, rh):
        x = 0
        for c in r:
            if c:
                im, lab = c
                d.text((x + 10, y + 6), lab, fill=(235, 235, 240), font=font(22))
                out.paste(im, (x, y + head))
            x += cw + 6
        y += h + 6
    os.makedirs(os.path.dirname(spec["out"]), exist_ok=True)
    out.save(spec["out"], quality=88)
    print(spec["out"], out.size, os.path.getsize(spec["out"]))


if __name__ == "__main__":
    main()
