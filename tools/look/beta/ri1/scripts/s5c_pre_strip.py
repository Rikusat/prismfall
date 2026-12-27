#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""RI1 段 5c A: 出撃の瞬間の前後 4 枚（ストアの枠 + 技の枠）を、直す前と後で並べる = 出撃で画面が入れ替わらない事を見る。UE は走らせない。

  使い方: py -3 -X utf8 tools/look/beta/ri1/scripts/s5c_pre_strip.py <前の札> <後の札> <出す jpg>
     札 = D:/xgear_tools/ri1s5c/shot_<札>/（ue.log の [SHOT] の時刻と出撃の行の時刻から、−1.2・−0.3・+0.7・+1.7 秒にいちばん近い枚を選ぶ）
"""
import datetime as dt
import io
import os
import re
import sys

from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding="utf-8")
ROOT = "D:/xgear_tools/ri1s5c/"


def main():
    f = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 20)
    t = lambda l: dt.datetime.strptime(l[1:24] + "000", "%Y.%m.%d-%H.%M.%S:%f")  # noqa: E731
    rows = []
    for tag, nm in ((sys.argv[1], "直す前"), (sys.argv[2], "直した後")):
        d, dep, got = ROOT + "shot_%s/" % tag, None, []
        for l in io.open(d + "ue.log", encoding="utf-8", errors="replace"):
            if "[CC-RULE] t=0.00 相 = 試合（出撃）" in l:
                dep = t(l)
            m = re.search(r"\[SHOT\] t=[\d.]+s → .*/(shot_\d+_t[\d.]+\.png)", l)
            if m and os.path.exists(d + m.group(1)):
                got.append((t(l), m.group(1)))
        if dep is None or not got:
            raise SystemExit("🔴 %s: 出撃の行か枚が無い" % tag)
        cells = []
        for want in (-1.2, -0.3, 0.7, 1.7):
            x, n = min(got, key=lambda g: abs((g[0] - dep).total_seconds() - want))
            s = (x - dep).total_seconds()
            im = Image.open(d + n).convert("RGB")
            w, h = im.size
            a = im.crop((int(w * .80), int(h * .02), w, int(h * .29))).resize((384, 292), Image.LANCZOS)
            b = im.crop((int(w * .295), int(h * .815), int(w * .675), int(h * .985))).resize((384, 97), Image.LANCZOS)
            c = Image.new("RGB", (384, 419), (18, 20, 26))
            c.paste(a, (0, 30))
            c.paste(b, (0, 322))
            ImageDraw.Draw(c).text((6, 2), "%s  出撃の %s %.2f 秒" % (nm, "前" if s < 0 else "後", abs(s)), font=f, fill=(255, 214, 120) if nm == "直す前" else (140, 230, 170))
            cells.append(c)
            print("%s %+.2f 秒 = %s" % (nm, s, n))
        r = Image.new("RGB", (384 * 4 + 24, 419), (60, 60, 60))
        for i, c in enumerate(cells):
            r.paste(c, (i * 392, 0))
        rows.append(r)
    o = Image.new("RGB", (rows[0].width, sum(r.height + 8 for r in rows)), (60, 60, 60))
    y = 0
    for r in rows:
        o.paste(r, (0, y))
        y += r.height + 8
    o.save(sys.argv[3], quality=90)
    print("書いた %s（%d × %d・%.2f MB）" % (sys.argv[3], o.width, o.height, os.path.getsize(sys.argv[3]) / 1e6))


main()
