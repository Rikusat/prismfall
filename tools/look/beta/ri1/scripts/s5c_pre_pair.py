#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""RI1 段 5c A: 出撃の前の秒読みの間の HUD を、直す前と後の同じ瞬間の画で並べる（3 ロール）。UE は走らせない。

  使い方: py -3 -X utf8 tools/look/beta/ri1/scripts/s5c_pre_pair.py <前の札の頭> <後の札の頭> <出す jpg> [残りの秒の狙い = 4.0]
     札 = D:/xgear_tools/ri1s5c/shot_<頭><役>/（役 = 0・1・2）。残りの秒 = 出撃の行の時刻 − [SHOT] の行の時刻（ログから）。前と後で、狙いにいちばん近い枚を 1 枚ずつ選ぶ
     1 段 = 1 ロール: 左 = 直す前・右 = 直した後。上 = 画面の全体・下 = 技の枠と右上のストアの拡大
"""
import datetime as dt
import io
import os
import re
import sys

from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding="utf-8")
ROOT = "D:/xgear_tools/ri1s5c/"
NAMES = {0: "アサルト（E = オーバードライブ）", 1: "ディフェンダー（F = スローフィールド）", 2: "サポート（Q = リペアショット）"}


def shots(tag):
    d = ROOT + "shot_%s/" % tag
    t = lambda l: dt.datetime.strptime(l[1:24] + "000", "%Y.%m.%d-%H.%M.%S:%f")  # noqa: E731
    dep, got = None, []
    for l in io.open(d + "ue.log", encoding="utf-8", errors="replace"):
        if "[CC-RULE] t=0.00 相 = 試合（出撃）" in l:
            dep = t(l)
        m = re.search(r"\[SHOT\] t=[\d.]+s → .*/(shot_\d+_t[\d.]+\.png)", l)
        if m:
            got.append((t(l), m.group(1)))
    if dep is None:
        raise SystemExit("🔴 %s: 出撃の行が無い" % tag)
    return [((dep - x).total_seconds(), d + n) for x, n in got if os.path.exists(d + n)]


def main():
    a, b, out = sys.argv[1], sys.argv[2], sys.argv[3]
    want = float(sys.argv[4]) if len(sys.argv) > 4 else 4.0
    f = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 26)
    fb = ImageFont.truetype("C:/Windows/Fonts/meiryob.ttc", 32)
    W = 960
    rows_ = []
    for r in (0, 1, 2):
        cells = []
        for tag, nm in ((a + str(r), "直す前"), (b + str(r), "直した後")):
            sec, fn = min(shots(tag), key=lambda x: abs(x[0] - want))
            im = Image.open(fn).convert("RGB")
            w, h = im.size
            full = im.resize((W, round(W * h / w)), Image.LANCZOS)
            # 技の枠 = 画面の下の真ん中 / ストア = 右上（画面の比で切る）
            sk = im.crop((int(w * 0.295), int(h * 0.815), int(w * 0.675), int(h * 0.985)))
            st = im.crop((int(w * 0.755), int(h * 0.02), int(w * 1.0), int(h * 0.255)))   # 残高・3 枠・値段・理由の字（出撃の前は買えない）まで
            hh = 236
            sk = sk.resize((round(sk.width * hh / sk.height), hh), Image.LANCZOS)
            st = st.resize((round(st.width * hh / st.height), hh), Image.LANCZOS)
            k = min(1.0, (W - 8) / (sk.width + st.width))
            sk = sk.resize((int(sk.width * k), int(sk.height * k)), Image.LANCZOS)
            st = st.resize((int(st.width * k), int(st.height * k)), Image.LANCZOS)
            c = Image.new("RGB", (W, 40 + full.height + 8 + max(sk.height, st.height)), (18, 20, 26))
            dr = ImageDraw.Draw(c)
            dr.text((8, 3), "%s ・ 出撃まで %.2f 秒" % (nm, sec), font=f, fill=(255, 214, 120) if nm == "直す前" else (140, 230, 170))
            c.paste(full, (0, 40))
            c.paste(sk, (0, 48 + full.height))
            c.paste(st, (W - st.width, 48 + full.height))
            cells.append(c)
            print("役 %d %s: 残り %.3f 秒 = %s" % (r, nm, sec, fn))
        H = max(c.height for c in cells)
        row = Image.new("RGB", (W * 2 + 16, H + 52), (18, 20, 26))
        ImageDraw.Draw(row).text((8, 4), NAMES[r], font=fb, fill=(255, 255, 255))
        row.paste(cells[0], (0, 52))
        row.paste(cells[1], (W + 16, 52))
        rows_.append(row)
    im = Image.new("RGB", (rows_[0].width, sum(x.height + 14 for x in rows_)), (18, 20, 26))
    y = 0
    for x in rows_:
        im.paste(x, (0, y))
        y += x.height + 14
    im.save(out, quality=88)
    print("書いた %s（%d × %d・%.2f MB）" % (out, im.width, im.height, os.path.getsize(out) / 1e6))


main()
