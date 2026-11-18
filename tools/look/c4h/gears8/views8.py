# -*- coding: utf-8 -*-
"""C-4H 段 8: そろえた後の glb（影の写しの受け入れの出力 CC_*_ai.glb = 機首 +Z）を、前・後ろ・左・右（+ 真上）から描いて 1 枚に並べる。
   🔴 前後 180° の取り違えは機械では決まらない = 人の目で見る枚。参照の画素は入れない（描いたのは glb だけ）。
   描き方 = glbview.render（正射影・基本色のテクスチャ + Lambert・Blender も UE も使わない）。カメラは少し上（15°）から。
   札は「カメラがどこに居るか」で書く（glTF の約束: 前 = +Z・上 = +Y・機体の右 = −X / 左 = +X）。
   尺度 = 全部の枡で同じ（乗るときの実寸 m = 最長辺 3.2 m × 今の役割の倍率〔ASSAULT 0.84・ほか 1.00〕）。
   py -3 -B -X utf8 views8.py <影の dir> <出力の jpg>"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import glbview as V  # noqa: E402

SH, OUT = sys.argv[1], sys.argv[2]
COLS = [("CC_DEFENDER_01", "新しいディフェンダー", "原本 元 DEFENDER_NEW.glb", 1.00),
        ("CC_SUPPORT_01", "サポート", "原本 SUPPORT_01.glb", 1.00),
        ("CC_JAMMER_01", "ジャマー", "原本 元 DEFENDER_01.glb", 1.00),
        ("CC_ASSAULT_01", "アサルト（比べる）", "原本 ASSAULT_01.glb", 0.84),
        ("CC_OPERATOR_01", "オペレーター（比べる）", "原本 OPERATOR_01.glb", 1.00)]
EL = np.radians(15.0)
ROWS = [("前", "カメラが機体の前\n（+Z）", (0.0, -np.sin(EL), -np.cos(EL)), None),
        ("後ろ", "カメラが機体の後ろ\n（−Z）", (0.0, -np.sin(EL), np.cos(EL)), None),
        ("左", "カメラが機体の左（+X）\n画の左 = 機体の前", (-np.cos(EL), -np.sin(EL), 0.0), "L"),
        ("右", "カメラが機体の右（−X）\n画の右 = 機体の前", (np.cos(EL), -np.sin(EL), 0.0), "R"),
        ("真上", "カメラが真上\n画の上 = 機体の前", (0.0, -1.0, 0.0), "T")]
S = 250
LW = 170
HH = 70
F1 = ImageFont.truetype(r"C:\Windows\Fonts\meiryo.ttc", 17)
F2 = ImageFont.truetype(r"C:\Windows\Fonts\meiryo.ttc", 13)
F3 = ImageFont.truetype(r"C:\Windows\Fonts\meiryob.ttc", 20)

Gs = []
half = 0.0
for key, _jp, _fn, hk in COLS:
    G = V.load(os.path.join(SH, "assets", "ai_processed", key + "_ai.glb"))
    P = G["P"]
    sc = 3.2 * hk / float(np.max(P.max(0) - P.min(0)))
    G["P"] = (P - (P.min(0) + P.max(0)) / 2) * sc          # 外接の箱の中心を原点・乗るときの実寸（m）
    Gs.append(G)
    half = max(half, float(np.abs(G["P"]).max()))
half *= 1.10
W = Image.new("RGB", (LW + S * len(COLS), HH + (S + 6) * len(ROWS) + 30), (16, 16, 24))
dr = ImageDraw.Draw(W)
for j, (key, jp, fn, hk) in enumerate(COLS):
    x = LW + j * S
    dr.text((x + 6, 4), jp, fill=(240, 240, 250), font=F1)
    dr.text((x + 6, 26), "鍵 %s・倍率 ×%.2f" % (key, hk), fill=(170, 170, 190), font=F2)
    dr.text((x + 6, 44), fn, fill=(140, 140, 160), font=F2)
for i, (nm, lab, d, arrow) in enumerate(ROWS):
    y = HH + i * (S + 6)
    dr.text((8, y + 8), nm, fill=(250, 250, 255), font=F3)
    for k, ln in enumerate(lab.split("\n")):
        dr.text((8, y + 40 + 18 * k), ln, fill=(180, 180, 200), font=F2)
    up = (0, 0, 1) if arrow == "T" else (0, 1, 0)
    for j, G in enumerate(Gs):
        L = (-d[0] + 0.25, 0.9, -d[2] + 0.25)
        img, *_ = V.render(G, d, up, size=S, center=np.zeros(3), half=half, light=L)
        W.paste(Image.fromarray(img), (LW + j * S, y))
        # 前の向きの矢印（左・右・真上の枡だけ。前・後ろは画の手前 / 奥）
        cx, cy = LW + j * S + S // 2, y + S - 16
        if arrow == "L":
            dr.line((cx + 40, cy, cx - 40, cy), fill=(255, 220, 60), width=3)
            dr.polygon([(cx - 48, cy), (cx - 36, cy - 7), (cx - 36, cy + 7)], fill=(255, 220, 60))
            dr.text((cx + 46, cy - 9), "前", fill=(255, 220, 60), font=F2)
        elif arrow == "R":
            dr.line((cx - 40, cy, cx + 40, cy), fill=(255, 220, 60), width=3)
            dr.polygon([(cx + 48, cy), (cx + 36, cy - 7), (cx + 36, cy + 7)], fill=(255, 220, 60))
            dr.text((cx - 64, cy - 9), "前", fill=(255, 220, 60), font=F2)
        elif arrow == "T":
            ax, ay = LW + j * S + S - 22, y + 30
            dr.line((ax, ay + 40, ax, ay), fill=(255, 220, 60), width=3)
            dr.polygon([(ax, ay - 8), (ax - 7, ay + 4), (ax + 7, ay + 4)], fill=(255, 220, 60))
            dr.text((ax - 8, ay + 44), "前", fill=(255, 220, 60), font=F2)
    dr.line((0, y + S + 2, W.width, y + S + 2), fill=(40, 40, 56))
dr.text((8, W.height - 24), "C-4H 段 8・受け入れ（cc_gear_intake + FRONT_BY_EYE）の後の glb を描いた（UE でない・正射影・カメラは 15° 上・同じ尺度 = 乗るときの実寸）。参照画の画素は入れていない。",
        fill=(150, 150, 170), font=F2)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
W.save(OUT, quality=88)
print("書いた %s（%d × %d）" % (OUT, W.width, W.height))
