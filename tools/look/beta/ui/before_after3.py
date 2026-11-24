# -*- coding: utf-8 -*-
"""before_after3.py — 導線の 3 画面（ロール選択・試合・リザルト）の前と今を 1 枚に並べる（左 = 前・右 = 今・各 800×450）。UE なし・数秒。

  py -3 -X utf8 tools/look/beta/ui/before_after3.py <前の flow の dir> <今の flow の dir> <出力.jpg> --before "前の札" --after "今の札"
"""
import argparse
import os
import sys

from PIL import Image, ImageDraw, ImageFont


def font(px):
    for name in ("meiryo.ttc", "YuGothM.ttc", "msgothic.ttc"):
        p = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts", name)
        if os.path.exists(p):
            return ImageFont.truetype(p, px)
    return ImageFont.load_default()


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("before")
    ap.add_argument("after")
    ap.add_argument("out")
    ap.add_argument("--before-label", default="前")
    ap.add_argument("--after-label", default="今")
    a = ap.parse_args()
    rows = [("flow_1_role.png", "ロール選択"), ("flow_3_match.png", "試合"), ("flow_4_result.png", "リザルト")]
    Wc, Hc = 800, 450
    out = Image.new("RGB", (Wc * 2 + 6, (Hc + 6) * len(rows)), (0, 0, 0))
    dr = ImageDraw.Draw(out, "RGBA")
    f = font(20)
    for r, (fn, name) in enumerate(rows):
        for c, (d, lab) in enumerate(((a.before, a.before_label), (a.after, a.after_label))):
            p = os.path.join(d, fn)
            if not os.path.exists(p):
                print("🔴 無い: %s" % p)
                return 1
            im = Image.open(p).convert("RGB").resize((Wc, Hc), Image.LANCZOS)
            x, y = c * (Wc + 6), r * (Hc + 6)
            out.paste(im, (x, y))
            s = "%s ・ %s" % (name, lab)
            tw = dr.textlength(s, font=f)
            dr.rectangle((x, y, x + int(tw) + 16, y + 28), fill=(0, 0, 0, 190))
            dr.text((x + 6, y + 2), s, font=f, fill=(255, 255, 0, 255))
    out.save(a.out, quality=90)
    print("[BEFORE-AFTER] %s（左 = %s / 右 = %s）" % (a.out, a.before_label, a.after_label))
    return 0


if __name__ == "__main__":
    sys.exit(main())
