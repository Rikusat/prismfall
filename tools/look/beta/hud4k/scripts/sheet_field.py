# -*- coding: utf-8 -*-
"""HUD4k 手順 2 (b): フィールドの見えの並べた画（対戦のクライアント / 1 人の起動 / 確認部屋の起動のまま / Ric の画）+ 箱ごとの色の平均。
  使い方: py -3 -X utf8 sheet_field.py <出す jpg>
"""
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

D = "C:/xgear_tools/hud4k/"
SRC = [
    ("A 対戦のクライアント（手で起こす行・bot なし）コアまで 96 m・空の時刻を 100 秒で止めた", D + "h2c_net/os_t066.0.png"),
    ("B 1 人の起動（タイトルから試合・bot を切った）コアまで 95 m・同じ空の時刻", D + "h3c_solo/os_t160.0.png"),
    ("C 確認部屋の起動の行のまま（窓 1600×900・bot あり）コアまで 92 m・同じ空の時刻", D + "h4_room/os_t160.0.png"),
    ("D Ric の画（BP194・赤チーム・残り 5:51 = 夕焼けへ向かう空・コアの中）", "C:/xgear_tools/incoming/ric_bp194_client_20261219.png"),
]
F = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 22)
W, H = 960, 540
out = Image.new("RGB", (W * 2 + 12, (H + 34) * 2 + 4), (18, 18, 22))
dr = ImageDraw.Draw(out)
for i, (lab, p) in enumerate(SRC):
    im = Image.open(p).convert("RGB").resize((W, H), Image.LANCZOS)
    x, y = (i % 2) * (W + 12), (i // 2) * (H + 34)
    dr.text((x + 6, y + 4), lab, fill=(235, 235, 235), font=F)
    out.paste(im, (x, y + 34))
out.save(sys.argv[1], quality=86)
print("画 =", sys.argv[1], out.size)
# 色の平均（A と B = 同じ解像度・ほぼ同じ場所）。HUD と自機と敵の印を避けた箱
a = np.asarray(Image.open(SRC[0][1]).convert("RGB"), dtype=np.float32)
b = np.asarray(Image.open(SRC[1][1]).convert("RGB"), dtype=np.float32)
BOX = {"空（左上）": (420, 300, 520, 380), "コアの結晶（左の柱）": (560, 250, 700, 450), "コアの結晶（右の柱）": (1200, 260, 1330, 450), "床（手前の左）": (150, 620, 650, 700),
       "床（手前の右）": (1300, 620, 1800, 700), "左の建物": (120, 330, 300, 520), "輪（電光）": (700, 215, 1200, 235)}
print("箱の色の平均（A 対戦のクライアント / B 1 人の起動）と差")
for k, (x0, y0, x1, y1) in BOX.items():
    ma, mb = a[y0:y1, x0:x1].reshape(-1, 3).mean(0), b[y0:y1, x0:x1].reshape(-1, 3).mean(0)
    print("  %-14s A %5.1f %5.1f %5.1f ｜ B %5.1f %5.1f %5.1f ｜ 差 %+5.1f %+5.1f %+5.1f" % (k, ma[0], ma[1], ma[2], mb[0], mb[1], mb[2], mb[0] - ma[0], mb[1] - ma[1], mb[2] - ma[2]))
