# -*- coding: utf-8 -*-
"""参照動画 → 一定間隔の静止画 + 時刻を焼いた並べ枚（git の外・商用の画面）。
   py -3 sheets.py <動画> <名前> <間隔 秒> [開始 秒] [終了 秒] [列] [行] [1 枚の幅]"""
import os, subprocess, sys, glob
from PIL import Image, ImageDraw, ImageFont
FF = r"C:\xgear_tools\ffmpeg.exe"
src, name, step = sys.argv[1], sys.argv[2], float(sys.argv[3])
t0 = float(sys.argv[4]) if len(sys.argv) > 4 else 0.0
t1 = float(sys.argv[5]) if len(sys.argv) > 5 else 1e9
cols = int(sys.argv[6]) if len(sys.argv) > 6 else 4
rows = int(sys.argv[7]) if len(sys.argv) > 7 else 5
tw = int(sys.argv[8]) if len(sys.argv) > 8 else 480
out = os.path.join(os.environ.get("REF_OUT", r"C:\xgear_tools\ref_frames"), name)   # 🔴 商用の画面 = git に入れない場所へ
os.makedirs(out, exist_ok=True)
for f in glob.glob(os.path.join(out, "f_*.jpg")):
    os.remove(f)
args = [FF, "-hide_banner", "-loglevel", "error", "-ss", "%g" % t0]
if t1 < 1e8:
    args += ["-t", "%g" % (t1 - t0)]
args += ["-i", src, "-vf", "fps=%g" % (1.0 / step), "-q:v", "3", os.path.join(out, "f_%05d.jpg")]
subprocess.run(args, check=True)
fr = sorted(glob.glob(os.path.join(out, "f_*.jpg")))
font = ImageFont.truetype("C:/Windows/Fonts/consola.ttf", 22)
per = cols * rows
n = 0
for s in range(0, len(fr), per):
    ims = fr[s:s + per]
    im0 = Image.open(ims[0])
    th = int(tw * im0.size[1] / im0.size[0])
    W = Image.new("RGB", (cols * tw, rows * th), (0, 0, 0))
    for k, f in enumerate(ims):
        im = Image.open(f).convert("RGB").resize((tw, th))
        d = ImageDraw.Draw(im)
        t = t0 + (s + k) * step
        lab = "%d:%05.2f" % (int(t // 60), t % 60)
        d.rectangle([0, 0, 118, 26], fill=(0, 0, 0))
        d.text((4, 2), lab, fill=(255, 255, 0), font=font)
        W.paste(im, ((k % cols) * tw, (k // cols) * th))
    p = os.path.join(out, "sheet_%02d.jpg" % n)
    W.save(p, quality=85)
    n += 1
print(name, "frames", len(fr), "sheets", n, "->", out)
