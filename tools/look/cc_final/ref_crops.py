# -*- coding: utf-8 -*-
"""参照動画の一部を全コマ（か n コマおき）で切り出し、画面の一部だけを時刻つきで並べる（出来事の長さをコマ数で数える）。
   py -3 crops.py <動画> <名前> <開始 秒> <長さ 秒> <コマおき> <x0> <y0> <x1> <y1>（0〜1 の比）[列] [1 枚の幅]"""
import os, subprocess, sys, glob
from PIL import Image, ImageDraw, ImageFont
FF = r"C:\xgear_tools\ffmpeg.exe"
src, name = sys.argv[1], sys.argv[2]
t0, dur, every = float(sys.argv[3]), float(sys.argv[4]), int(sys.argv[5])
x0, y0, x1, y1 = (float(v) for v in sys.argv[6:10])
cols = int(sys.argv[10]) if len(sys.argv) > 10 else 6
tw = int(sys.argv[11]) if len(sys.argv) > 11 else 320
out = os.path.join(r"C:\xgear_tools\ref_frames", name)
os.makedirs(out, exist_ok=True)
for f in glob.glob(os.path.join(out, "c_*.jpg")):
    os.remove(f)
subprocess.run([FF, "-hide_banner", "-loglevel", "error", "-ss", "%g" % t0, "-t", "%g" % dur, "-i", src,
                "-vf", "select='not(mod(n\,%d))',crop=iw*%g:ih*%g:iw*%g:ih*%g" % (every, x1 - x0, y1 - y0, x0, y0), "-vsync", "vfr", "-q:v", "3",
                os.path.join(out, "c_%05d.jpg")], check=True)
fr = sorted(glob.glob(os.path.join(out, "c_*.jpg")))
fps = float(os.environ.get("SRC_FPS", "30"))
font = ImageFont.truetype("C:/Windows/Fonts/consola.ttf", 18)
im0 = Image.open(fr[0]); th = int(tw * im0.size[1] / im0.size[0])
rows = (len(fr) + cols - 1) // cols
W = Image.new("RGB", (cols * tw, rows * th), (0, 0, 0))
for k, f in enumerate(fr):
    im = Image.open(f).convert("RGB").resize((tw, th))
    d = ImageDraw.Draw(im)
    t = t0 + k * every / fps
    d.rectangle([0, 0, 92, 20], fill=(0, 0, 0)); d.text((3, 1), "%d:%05.2f" % (int(t // 60), t % 60), fill=(255, 255, 0), font=font)
    W.paste(im, ((k % cols) * tw, (k // cols) * th))
p = os.path.join(out, "crops.jpg"); W.save(p, quality=85)
print(name, len(fr), "frames ->", p, W.size)
