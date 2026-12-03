# -*- coding: utf-8 -*-
"""P1 VFX: 撮った枚（run_s1.py の出力）を、場面ごとに切り出して並べた画にする。
   py -3 -X utf8 tools/look/beta/vfx_s1/sheet.py <dir> <出力.jpg> [--pick new:pq,new:pc …（前方一致）] [--crop x0,y0,x1,y1（0〜1）] [--cols 4] [--w 640] [--frame ra] [--label 1]
   行 = 場面・列 = 版（--by look）か、ただ順に並べる。名前に版を出さない時は --label 0（批評役に渡す画）。"""
import argparse
import glob
import os
import sys

from PIL import Image, ImageDraw

sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def load_states(d):
    st = open(os.path.join(d, "states.txt"), encoding="utf-8").read().split(",")
    return st   # st[0] = A:x・st[k] = B<k>


def frame_path(d, frame, k):
    g = glob.glob(os.path.join(d, "frame_*_%s_B%d.png" % (frame, k)))
    return g[0] if g else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("out")
    ap.add_argument("--pick", default="")
    ap.add_argument("--crop", default="0.18,0.12,0.82,0.80")
    ap.add_argument("--cols", type=int, default=4)
    ap.add_argument("--w", type=int, default=560)
    ap.add_argument("--frame", default="ra")
    ap.add_argument("--label", type=int, default=1)
    ap.add_argument("--by", default="")   # look = 行が場面・列が版
    a = ap.parse_args()
    st = load_states(a.dir)
    picks = [p for p in a.pick.split(",") if p]
    items = []
    for k, s in enumerate(st):
        if k == 0 or ":wait_" in s:
            continue
        if picks and not any(s.startswith(p) or s.split(":")[1].startswith(p) for p in picks):
            continue
        p = frame_path(a.dir, a.frame, k)
        if p:
            items.append((s, p))
    if a.by == "look":
        looks = []
        for s, _ in items:
            if s.split(":")[0] not in looks:
                looks.append(s.split(":")[0])
        scenes = []
        for s, _ in items:
            if s.split(":")[1] not in scenes:
                scenes.append(s.split(":")[1])
        dm = dict(items)
        items = [("%s:%s" % (lk, sc), dm.get("%s:%s" % (lk, sc))) for sc in scenes for lk in looks]
        a.cols = len(looks)
    x0, y0, x1, y1 = [float(v) for v in a.crop.split(",")]
    cells = []
    for s, p in items:
        if not p:
            cells.append((s, None)); continue
        im = Image.open(p).convert("RGB")
        W, H = im.size
        im = im.crop((int(W * x0), int(H * y0), int(W * x1), int(H * y1)))
        im = im.resize((a.w, int(a.w * im.height / im.width)), Image.LANCZOS)
        cells.append((s, im))
    if not cells:
        print("枚が無い"); return 1
    ch = max(c[1].height for c in cells if c[1] is not None)
    rows = (len(cells) + a.cols - 1) // a.cols
    out = Image.new("RGB", (a.cols * a.w, rows * ch), (12, 12, 14))
    dr = ImageDraw.Draw(out)
    for i, (s, im) in enumerate(cells):
        x, y = (i % a.cols) * a.w, (i // a.cols) * ch
        if im is not None:
            out.paste(im, (x, y))
        if a.label:
            dr.rectangle((x, y, x + 8 * len(s) + 8, y + 14), fill=(0, 0, 0))
            dr.text((x + 4, y + 1), s, fill=(255, 255, 255))
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    out.save(a.out, quality=90)
    print("ok", a.out, out.size, len(cells))
    return 0


if __name__ == "__main__":
    sys.exit(main())
