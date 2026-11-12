# -*- coding: utf-8 -*-
"""L-B 段 0 の図（assets/preview/CC/LB0_*.jpg）。参照（aaa_ref）の画素を含む枚は _LOCAL（未追跡）。"""
import glob
import os
import shutil

from PIL import Image, ImageDraw, ImageFont

S = os.path.dirname(os.path.abspath(__file__))
REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
OUT = os.path.join(REPO, "assets", "preview", "CC")
F = ImageFont.truetype(r"C:\Windows\Fonts\meiryo.ttc", 19)
F2 = ImageFont.truetype(r"C:\Windows\Fonts\meiryo.ttc", 22)
BG = (10, 12, 26)


def fr(run, n, s):
    c = glob.glob(os.path.join(S, run, "frame_*_%s_%s.png" % (n, s)))
    assert len(c) == 1, (run, n, s)
    return Image.open(c[0]).convert("RGB")


def grid(title, cells, cols, w, h, path, cap_h=30):
    rows = (len(cells) + cols - 1) // cols
    sh = Image.new("RGB", (w * cols, (h + cap_h) * rows + 44), BG)
    d = ImageDraw.Draw(sh)
    d.text((10, 8), title, font=F2, fill=(255, 220, 140))
    for i, (cap, im) in enumerate(cells):
        x, y = (i % cols) * w, 44 + (i // cols) * (h + cap_h)
        sh.paste(im.resize((w, h), Image.LANCZOS), (x, y + cap_h))
        d.text((x + 6, y + 3), cap, font=F, fill=(235, 235, 245))
    sh.save(path, quality=88)
    print(os.path.basename(path), sh.size, os.path.getsize(path) // 1024, "KB")


# 1 今の盤面（前）
names = [("vg", "c2", "vg = aaa_ref と同じ構図の框（段ごとに同じ框で前後を撮る）"), ("v3", "c1", "v3 = 固定 F2（南南西の上空）"), ("d2m", "c1", "d2m 走行"),
         ("osw", "c1", "osw 外環の走行"), ("xcv", "c1", "xcv 遮蔽"), ("xcr", "c1", "xcr 外周の結晶"), ("xcc", "c1", "xcc コア"), ("xhp", "c1", "xhp ハロー"), ("xrc", "c1", "xrc 縁と遠景")]
grid("L-B 段 0 ① 今の盤面 B（C-2N-G の最終のビルド・既定の見え）= 設計の起点", [(c, fr(r, n, "A")) for n, r, c in names], 3, 640, 360, os.path.join(OUT, "LB0_1_now.jpg"))
# 2 光の釣り合いの掃引
cells = []
lab = [("A", "既定 太陽 10 lx・空 4.0"), ("B3", "太陽 40・空 1.6・EV −0.75 + 距離場の陰 + VSM"), ("B1", "太陽 60・空 1.0・EV −0.85 + 同"), ("B4", "太陽 60 + 太陽の色を桃へ"),
       ("B6", "既定 + 床の粗さ 0.30〜0.55")]
for n in ("vf", "xcv", "d3m"):
    for s, c in lab:
        cells.append(("%s ｜ %s" % (n, c), fr("c3", n, s)))
grid("L-B 段 0 ② 光の釣り合いを変えると何が出るか（同じランの A/B・cvar だけ・コードは変えていない）— 影と面の向きは出る / 色が橙へ寄る = 鍵の光の色を主色の内へ", cells, 5, 480, 270,
     os.path.join(OUT, "LB0_2_light_sweep.jpg"))
# 3 受け入れ
a = Image.open(os.path.join(S, "intake0_peek.jpg")).convert("RGB")
b = Image.open(os.path.join(S, "intake0_sil.jpg")).convert("RGB")
h = 1200
a2 = a.resize((int(a.width * h / a.height), h), Image.LANCZOS)
b2 = b.resize((int(b.width * h / b.height), h), Image.LANCZOS)
sh = Image.new("RGB", (a2.width + b2.width + 10, h + 44), BG)
ImageDraw.Draw(sh).text((10, 8), "L-B 段 0 ③ 受け入れ: Ric が置いた 11 体（左 = 原本の形と質感 / 右 = 3 方向の影絵が外接の長方形を埋める割合・白 = 物）", font=F2, fill=(255, 220, 140))
sh.paste(a2, (0, 44))
sh.paste(b2, (a2.width + 10, 44))
sh.save(os.path.join(OUT, "LB0_3_intake.jpg"), quality=86)
print("LB0_3_intake.jpg", sh.size)
# 4 陰の診断
cells = []
for n in ("vf", "xhp"):
    for s, c in (("A", "既定（盤面の形は距離場の陰の外・Lumen と VSM は切）"), ("B2", "距離場の陰に入れる（+0.1ms）"), ("B1", "Lumen + VSM（+2.4ms）")):
        cells.append(("%s ｜ %s" % (n, c), fr("c2", n, s)))
grid("L-B 段 0 ④ 今どの陰が効いているか（同じランの A/B）", cells, 3, 640, 360, os.path.join(OUT, "LB0_4_shadow_diag.jpg"))
# 5 結晶
shutil.copy(os.path.join(S, "figs", "LB0_5_crystal_proto.jpg"), os.path.join(OUT, "LB0_5_crystal_proto.jpg"))
# LOCAL: 参照と製品
ref = Image.open(os.path.join(REPO, "concept", "ref", "look_target", "look_target_aaa_ref.png")).convert("RGB")
grid("L-B 段 0 参照（水準）と今の製品（同じ構図の框 vg・vf）— 🔴 LOCAL・未追跡（参照の画素を追跡に入れない）",
     [("参照 look_target_aaa_ref.png（読むのは水準・配色は読まない）", ref), ("製品 vg", fr("c2", "vg", "A")), ("製品 vf", fr("c2", "vf", "A"))], 3, 800, 450,
     os.path.join(OUT, "LB0_ref_vs_product_LOCAL.jpg"))
