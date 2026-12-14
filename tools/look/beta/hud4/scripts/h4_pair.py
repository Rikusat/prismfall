# -*- coding: utf-8 -*-
"""比べの画（左 = ゲーム・右 = 見本）を作る。同じ大きさにそろえ、上に札を書く。--crop x0,y0,x1,y1（両方の同じ所を切り抜いて拡大）
  py -3 -X utf8 tools/look/beta/hud4/scripts/h4_pair.py <ゲームの画> <見本の画> <出力.jpg> [--crop x0,y0,x1,y1] [--scale 2] [--label "ゲーム,見本"]
"""
import argparse
import sys

from PIL import Image, ImageDraw, ImageFont

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass


def font(px):
    for p in ("C:/Windows/Fonts/meiryo.ttc", "C:/Windows/Fonts/YuGothM.ttc", "C:/Windows/Fonts/msgothic.ttc"):
        try:
            return ImageFont.truetype(p, px)
        except Exception:  # noqa: BLE001
            continue
    return ImageFont.load_default()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("game")
    ap.add_argument("mock")
    ap.add_argument("out")
    ap.add_argument("--crop", default="")
    ap.add_argument("--scale", type=float, default=1.0)
    ap.add_argument("--label", default="ゲーム（左）,見本（右）")
    a = ap.parse_args()
    g = Image.open(a.game).convert("RGB")
    m = Image.open(a.mock).convert("RGB")
    if m.size != g.size:
        m = m.resize(g.size, Image.LANCZOS)
    if a.crop:
        box = tuple(int(v) for v in a.crop.split(","))
        g, m = g.crop(box), m.crop(box)
    if a.scale != 1.0:
        sz = (int(g.width * a.scale), int(g.height * a.scale))
        g, m = g.resize(sz, Image.LANCZOS), m.resize(sz, Image.LANCZOS)
    lab = a.label.split(",")
    th = 34
    out = Image.new("RGB", (g.width * 2 + 12, g.height + th), (12, 12, 16))
    out.paste(g, (0, th))
    out.paste(m, (g.width + 12, th))
    d = ImageDraw.Draw(out)
    f = font(22)
    d.text((8, 4), lab[0], fill=(255, 255, 255), font=f)
    d.text((g.width + 20, 4), lab[1] if len(lab) > 1 else "", fill=(255, 255, 255), font=f)
    out.save(a.out, quality=90)
    print(a.out, out.size)
    return 0


if __name__ == "__main__":
    sys.exit(main())
