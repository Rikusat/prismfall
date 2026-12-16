# -*- coding: utf-8 -*-
"""HUD4f: 撃破の知らせの比べの画
  ① 見本の画（ref/XGEAR_HUD4_kill_notice_ingame.jpg = 1080p の照準 (960, 540) が画の (503, 208)）と UE の同じ所（時間を止めた 1.0 秒 = 留まる間）
  ② 見本の動画（30 fps）と UE（xgear.CCH4KillAt = コマの時刻）の同じ瞬間のコマを並べる（入る・入れ替え・出る）
  使い方: py -3 -X utf8 kn_cmp.py <撮影の dir>"""
import sys
from PIL import Image, ImageDraw, ImageFont

D = sys.argv[1] if len(sys.argv) > 1 else "C:/xgear_tools/hud4f/shot_F2mo"
O = "C:/xgear_tools/hud4f/cmp/"
import os
os.makedirs(O, exist_ok=True)
F = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 16)
REF = "C:/xgear_tools/hud4f/kn_v1/XGEAR_HUD4_kill_notice_v1/ref/"


def ue(n):
    return Image.open("%s/%s_s_1_start.png" % (D, n)).convert("RGB")


# ① 見本の画と UE（照準の位置をそろえる = 見本の画の左上 = 1080p の (457, 332)）
ref = Image.open(REF + "XGEAR_HUD4_kill_notice_ingame.jpg").convert("RGB")
u = ue("kn_stay").crop((457, 332, 1457, 832))
c = Image.new("RGB", (1000, 1044), (14, 18, 26))
d = ImageDraw.Draw(c)
c.paste(ref, (0, 22))
c.paste(u, (0, 544))
d.text((6, 2), "見本（zip の ref = Ric の確認部屋の画に重ねた物・1080p）", fill=(240, 240, 240), font=F)
d.text((6, 524), "UE（見本の場面・夜・時間を止めた 1.0 秒 = 留まる間・1080p 等倍）", fill=(240, 240, 240), font=F)
c.save(O + "kn_ingame_ref_ue.png")
r3 = ref.crop((340, 255, 660, 310)).resize((960, 165), Image.NEAREST)
u3 = u.crop((340, 255, 660, 310)).resize((960, 165), Image.NEAREST)
c = Image.new("RGB", (960, 384), (14, 18, 26))
d = ImageDraw.Draw(c)
c.paste(r3, (0, 22))
c.paste(u3, (0, 214))
d.text((6, 2), "見本 3 倍", fill=(240, 240, 240), font=F)
d.text((6, 194), "UE 3 倍", fill=(240, 240, 240), font=F)
c.save(O + "kn_ingame_x3.png")

# ② 見本の動画と同じ瞬間のコマ（左 = 見本・右 = UE）
box = (700, 575, 1220, 650)   # 動画は 1920 × 1072（上の 8 画素が無い = 1080p の y − 4 程度）→ 同じ箱で比べる（UE は y + 4）
idx = list(range(0, 9)) + list(range(36, 45)) + list(range(90, 99))
w, h = box[2] - box[0], box[3] - box[1]
rows = len(idx)
c = Image.new("RGB", (w * 2 + 20, rows * (h + 18) + 30), (14, 18, 26))
d = ImageDraw.Draw(c)
d.text((6, 4), "見本の動画（左）と UE（右）の同じ瞬間（30 fps のコマ）", fill=(240, 240, 240), font=F)
for i, k in enumerate(idx):
    y = 30 + i * (h + 18)
    d.text((6, y), "コマ %d = %.3f 秒" % (k, k / 30.0), fill=(255, 220, 120), font=F)
    a = Image.open("C:/xgear_tools/hud4f/mp4f/f_%03d.png" % (k + 1)).convert("RGB").crop(box)
    b = ue("kn_f%03d" % k).crop((box[0], box[1] + 4, box[2], box[3] + 4))
    c.paste(a, (0, y + 17))
    c.paste(b, (w + 20, y + 17))
c.save(O + "kn_motion_frames.png")
print("ok", c.size)
