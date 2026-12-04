# -*- coding: utf-8 -*-
"""P1 VFX: コマの並び（同じ 1 回の出来事の連写 = run_s1.py --set strip --fixed 120 の出力）を、場面ごとに 1 枚の画にする。各コマに時刻 ms を書く。
   py -3 -X utf8 tools/look/beta/vfx_s1/strip.py <dir> <出力の dir> [--look new] [--pick zh,zk] [--crop x0,y0,x1,y1] [--cols 7] [--w 400] [--every 1] [--name-prefix ""] [--label 1]
   時刻 = ログの [CC-BURST]（状態の命令からの秒）。出力 = <出力の dir>/<prefix><場面>.jpg と times.txt"""
import argparse
import glob
import os
import re
import sys

from PIL import Image, ImageDraw

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
# 切り出し（画面の比 x0,y0,x1,y1）。--crops v2 = ラウンド 2 から（敵の機体を中心に、ほぼ等倍の画素で）
CROPS = {"zh": "0.14,0.12,0.64,0.60", "zp": "0.14,0.12,0.64,0.60", "zf": "0.36,0.24,0.92,0.76", "zk": "0.08,0.04,0.72,0.64", "zm": "0.15,0.15,0.85,0.95",
         "zu": "0.12,0.08,0.88,0.98", "zw": "0.22,0.08,0.78,0.62", "zb": "0.22,0.08,0.78,0.62", "zx": "0.02,0.06,0.98,0.90",
         "nh": "0.14,0.12,0.64,0.60", "nk": "0.08,0.04,0.72,0.64", "mk": "0.08,0.04,0.72,0.64", "mp": "0.14,0.12,0.64,0.60",
         "ch": "0.10,0.10,0.74,0.70", "cu": "0.12,0.08,0.88,0.98"}
CROPS2 = {"zh": "0.216,0.27,0.536,0.61", "zp": "0.216,0.27,0.536,0.61", "nh": "0.216,0.27,0.536,0.61", "mp": "0.216,0.27,0.536,0.61",
          "zk": "0.14,0.12,0.62,0.63", "nk": "0.14,0.12,0.62,0.63", "mk": "0.14,0.12,0.62,0.63", "ch": "0.14,0.22,0.54,0.645",
          "cu": "0.22,0.28,0.78,0.875", "zu": "0.22,0.28,0.78,0.875", "zm": "0.20,0.30,0.80,0.94", "zf": "0.40,0.26,0.88,0.77",
          "zw": "0.26,0.12,0.74,0.63", "zb": "0.26,0.12,0.74,0.63", "zx": "0.02,0.06,0.98,0.90"}
# 締め（夜の広場の撃ち合い）: 画面の全体
for _k in ("y0", "yx", "yk", "yh", "ys", "w0", "wx", "wk"):
    CROPS2[_k] = "0.02,0.06,0.98,0.90"
# 第 2 段（スキル）: 広い効果は画面の全体・機体に付く物は敵の周り
for _k in ("af", "ax", "dq", "dx", "de", "df", "sf", "sa", "oq", "of", "je", "aq", "oe", "oa"):
    CROPS2[_k] = "0.04,0.06,0.96,0.90"
for _k in ("ae", "da", "sq", "se", "jq", "jf", "ja"):
    CROPS2[_k] = "0.10,0.14,0.74,0.80"

# 素材の回（ディフェンダーの 2 つ）: 膜 = 機体の周り・壁 = 画面の全体
for _k in ("dh", "dr", "na"):
    CROPS2[_k] = "0.10,0.14,0.74,0.80"
for _k in ("do", "dp"):
    CROPS2[_k] = "0.10,0.20,0.90,0.98"
for _k in ("nw", "mw"):
    CROPS2[_k] = "0.26,0.12,0.74,0.63"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("out")
    ap.add_argument("--look", default="new")
    ap.add_argument("--pick", default="")
    ap.add_argument("--crop", default="")
    ap.add_argument("--cols", type=int, default=7)
    ap.add_argument("--w", type=int, default=400)
    ap.add_argument("--every", type=int, default=1)
    ap.add_argument("--frame", default="ra")
    ap.add_argument("--name-prefix", default="")
    ap.add_argument("--label", type=int, default=1)
    ap.add_argument("--crops", default="v1")
    a = ap.parse_args()
    st = open(os.path.join(a.dir, "states.txt"), encoding="utf-8").read().split(",")
    log = open(os.path.join(a.dir, "XGear5.log"), encoding="utf-8", errors="replace").read()
    times = {}
    for m in re.finditer(r"\[CC-BURST\] (\w+)_B(\d+) k=(\d+) ｜ 状態の命令から ([0-9.]+) 秒", log):
        times[(int(m.group(2)), int(m.group(3)))] = float(m.group(4))
    os.makedirs(a.out, exist_ok=True)
    rows_out = []
    for k, s in enumerate(st):
        if k == 0 or ":wait_" in s or not s.startswith(a.look + ":"):
            continue
        name = s.split(":")[1]
        if a.pick and not any(name.startswith(p) for p in a.pick.split(",")):
            continue
        fs = [(0, glob.glob(os.path.join(a.dir, "frame_*_%s_B%d.png" % (a.frame, k))))]
        for f in sorted(glob.glob(os.path.join(a.dir, "frame_*_%s_B%d_k*.png" % (a.frame, k)))):
            fs.append((int(re.search(r"_k(\d+)\.png$", f).group(1)), [f]))
        fs = [(i, g[0]) for i, g in fs if g][::a.every]
        if len(fs) < 2:
            continue
        crop = [float(v) for v in (a.crop or (CROPS2 if a.crops == "v2" else CROPS).get(name[:2], "0.1,0.1,0.9,0.9")).split(",")]
        cells = []
        for i, f in fs:
            im = Image.open(f).convert("RGB")
            W, H = im.size
            im = im.crop((int(W * crop[0]), int(H * crop[1]), int(W * crop[2]), int(H * crop[3])))
            im = im.resize((a.w, int(a.w * im.height / im.width)), Image.LANCZOS)
            cells.append((times.get((k, i)), im))
        ch = cells[0][1].height
        nr = (len(cells) + a.cols - 1) // a.cols
        out = Image.new("RGB", (a.cols * a.w, nr * ch), (10, 10, 12))
        dr = ImageDraw.Draw(out)
        t0 = cells[0][0] or 0.0
        for j, (t, im) in enumerate(cells):
            x, y = (j % a.cols) * a.w, (j // a.cols) * ch
            out.paste(im, (x, y))
            if a.label:
                lab = "%d ms" % round(((t or 0.0)) * 1000) if t is not None else "?"
                dr.rectangle((x, y, x + 8 * len(lab) + 8, y + 14), fill=(0, 0, 0))
                dr.text((x + 4, y + 1), lab, fill=(255, 255, 255))
        dst = os.path.join(a.out, "%s%s.jpg" % (a.name_prefix, name))
        out.save(dst, quality=88)
        rows_out.append("%s: %d コマ・時刻 ms = %s" % (name, len(cells), " ".join("%d" % round((t or 0) * 1000) for t, _ in cells)))
        print("ok", dst, out.size, len(cells))
    open(os.path.join(a.out, "%stimes.txt" % a.name_prefix), "w", encoding="utf-8").write("\n".join(rows_out) + "\n")
    return 0 if rows_out else 1


if __name__ == "__main__":
    sys.exit(main())
