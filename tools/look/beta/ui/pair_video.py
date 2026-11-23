# -*- coding: utf-8 -*-
"""β P2: 前（見え 2）と後（見え 3）を並べた短い動画。撮るリグ xgear.CCShotPair 2 + 短い間隔の xgear.CCShotEvery の枚（d_m_NNNNN / n_m_NNNNN）を読む。

  py -3 -X utf8 tools/look/beta/ui/pair_video.py <枚の dir> <出力 mp4> [--fps 6] [--w 960] [--from N] [--to N]
  CLAUDE.md §8 動画の決まり 1 = 置き場 assets/preview/CC/（5 MB を越えたら C:/xgear_tools に置いて場所を書く）
"""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw, ImageFont


def font(sz):
    for f in ("C:/Windows/Fonts/meiryo.ttc", "C:/Windows/Fonts/YuGothM.ttc", "arial.ttf"):
        try:
            return ImageFont.truetype(f, sz)
        except Exception:
            continue
    return ImageFont.load_default()


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("out")
    ap.add_argument("--fps", type=float, default=6.0)
    ap.add_argument("--w", type=int, default=960)
    ap.add_argument("--from", dest="lo", type=int, default=0)
    ap.add_argument("--to", dest="hi", type=int, default=10 ** 9)
    a = ap.parse_args()
    idx = sorted(int(f[4:9]) for f in os.listdir(a.dir) if f.startswith("n_m_") and f.endswith(".png") and f[4:9].isdigit())
    idx = [i for i in idx if a.lo <= i <= a.hi and os.path.exists(os.path.join(a.dir, "d_m_%05d.png" % i))]
    if not idx:
        print("組が無い:", a.dir)
        return 1
    tmp = tempfile.mkdtemp(prefix="pairvid_")
    f = font(20)
    for k, i in enumerate(idx):
        L = Image.open(os.path.join(a.dir, "d_m_%05d.png" % i)).convert("RGB")
        R = Image.open(os.path.join(a.dir, "n_m_%05d.png" % i)).convert("RGB")
        s = a.w / L.width
        L, R = L.resize((a.w, int(L.height * s)), Image.LANCZOS), R.resize((a.w, int(R.height * s)), Image.LANCZOS)
        fr = Image.new("RGB", (a.w * 2 + 6, L.height + 30), (10, 10, 14))
        fr.paste(L, (0, 30))
        fr.paste(R, (a.w + 6, 30))
        d = ImageDraw.Draw(fr)
        d.text((8, 4), "前 = 見え 2（xgear.CCHudLook 2）", fill=(255, 230, 120), font=f)
        d.text((a.w + 14, 4), "後 = 見え 3（Ric の UI の部品）", fill=(255, 230, 120), font=f)
        d.text((a.w * 2 - 120, 4), "枚 %05d" % i, fill=(180, 180, 190), font=f)
        w, h = fr.size
        fr = fr.resize((w - w % 2, h - h % 2))
        fr.save(os.path.join(tmp, "f%05d.png" % k))
    try:
        import imageio_ffmpeg
        exe = imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        exe = "C:/xgear_tools/ffmpeg.exe"
    cmd = [exe, "-y", "-loglevel", "error", "-framerate", str(a.fps), "-i", os.path.join(tmp, "f%05d.png"),
           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "26", "-preset", "medium", a.out]
    r = subprocess.run(cmd, capture_output=True, text=True)
    shutil.rmtree(tmp, ignore_errors=True)
    if r.returncode != 0:
        print("ffmpeg の失敗:", r.stderr[-500:])
        return 1
    print(a.out, "枚 %d・%.1f 秒・%.1f MB" % (len(idx), len(idx) / a.fps, os.path.getsize(a.out) / 1048576.0))
    return 0


if __name__ == "__main__":
    sys.exit(main())
