# -*- coding: utf-8 -*-
"""β P2（Ric 2026-11-24・追記「お手本の配置に寄せる」の 3）: ガラスの判定の並べ = 同じ瞬間の 平らなガラス（before_）・材のガラス（after_）・お手本 を 2 倍で切り抜いて縦に並べる。

  py -3 -X utf8 tools/look/beta/ui/glass_compare.py <枚の dir（撮る口 5・LookA 5 / LookB 6）> <場面.png> <出す .jpg>
  切り抜く所（画面の割合）= 上の帯とコアの棒 / 自機の板 / 名簿 / 地図
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
FONT = os.path.join(ROOT, "assets", "fonts", "cand", "mplus1p", "MPLUS1p-Medium.ttf")
REF = os.path.join(ROOT, "concept", "ref", "CORE_CONQUEST", "hud_goal_ref.png")
BOXES = [("上の帯とコアの棒", (0.32, 0.0, 0.68, 0.15)), ("自機の板", (0.0, 0.79, 0.29, 0.99)), ("名簿", (0.0, 0.05, 0.13, 0.25)), ("地図", (0.82, 0.66, 1.0, 0.995))]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    d, sc, out = sys.argv[1], sys.argv[2], sys.argv[3]
    fnt = ImageFont.truetype(FONT, 20)
    srcs = [("平らなガラス（見え 5 = 今の既定）", Image.open(os.path.join(d, "before_" + sc)).convert("RGB")),
            ("材のガラス（試し = 切り子の板の材を重ねた）", Image.open(os.path.join(d, "after_" + sc)).convert("RGB")),
            ("お手本", Image.open(REF).convert("RGB").resize((1600, 900), Image.LANCZOS))]
    cols = []
    for lab, im in srcs:
        W, H = im.size
        parts = []
        for nm, (x0, y0, x1, y1) in BOXES:
            c = im.crop((int(x0 * W), int(y0 * H), int(x1 * W), int(y1 * H)))
            parts.append(c.resize((c.size[0] * 2, c.size[1] * 2), Image.LANCZOS))
        w = max(p.size[0] for p in parts)
        h = sum(p.size[1] for p in parts) + 6 * (len(parts) - 1) + 36
        col = Image.new("RGB", (w, h), (12, 14, 22))
        ImageDraw.Draw(col).text((8, 6), lab, fill=(255, 255, 255), font=fnt)
        y = 36
        for p in parts:
            col.paste(p, (0, y))
            y += p.size[1] + 6
        cols.append(col)
    Wt = sum(c.size[0] for c in cols) + 10 * (len(cols) - 1)
    Ht = max(c.size[1] for c in cols)
    sheet = Image.new("RGB", (Wt, Ht), (0, 0, 0))
    x = 0
    for c in cols:
        sheet.paste(c, (x, 0))
        x += c.size[0] + 10
    k = min(1.0, 2600.0 / sheet.size[0])
    if k < 1.0:
        sheet = sheet.resize((int(sheet.size[0] * k), int(sheet.size[1] * k)), Image.LANCZOS)
    sheet.save(out, quality=88)
    print("[GLASS-COMPARE] →", out, sheet.size)
    return 0


if __name__ == "__main__":
    sys.exit(main())
