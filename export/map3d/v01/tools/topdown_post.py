# -*- coding: utf-8 -*-
"""topdown_post.py — J5 の真上の画（正射影・画の上 = 北・右 = 東・中心 = コア）を枝の topdown/ へ。5 MiB を越える物は升に分ける。
升ごとの盤面の四角（m）を tiles.json に書く = Blender で真上から貼る（UV = (x − x0)/幅, (y − y0)/高さ）。"""
import json
import os

from PIL import Image

W = "C:/xgear_tools/map3d"
REPO = "C:/Users/佐藤　陸/prismfall/prismfall/export/map3d/v01"
DST = REPO + "/topdown"
LIMIT = 5 * 1024 * 1024 - 64 * 1024
os.makedirs(DST, exist_ok=True)
fr = json.load(open(W + "/out/j5/top_frames.json", encoding="utf-8"))
out = {"note": "真上の正射影（UE の撮る部品・試合の中・空の時刻 = 昼 90 秒・霧と大気は切った）。画の上 = 北（盤面 +y）・右 = 東（盤面 +x）・中心 = コア（盤面 0, 0）",
       "source": fr, "images": {}}


def save_rgb(im, path):
    im.save(path, optimize=True, compress_level=9)
    return os.path.getsize(path)


for name, info in fr["frames"].items():
    im = Image.open(W + "/out/j5/" + name).convert("RGB")
    wm = info["width_m"]
    n = im.size[0]
    base = os.path.splitext(name)[0]
    for split in (1, 2, 4):
        tiles = []
        ok = True
        tsz = n // split
        for ty in range(split):
            for tx in range(split):
                t = im.crop((tx * tsz, ty * tsz, (tx + 1) * tsz, (ty + 1) * tsz))
                fn = "%s.png" % base if split == 1 else "%s_r%d_c%d.png" % (base, ty, tx)
                s = save_rgb(t, os.path.join(DST, fn))
                x0 = -wm / 2 + tx * wm / split
                y1 = wm / 2 - ty * wm / split
                tiles.append({"file": "topdown/" + fn, "px": [tsz, tsz], "board_m": {"x_min": x0, "x_max": x0 + wm / split, "y_min": y1 - wm / split, "y_max": y1},
                              "m_per_px": round(wm / n, 5), "bytes": s})
                if s > LIMIT:
                    ok = False
        if ok:
            # 前の分け方の残りを消す
            for other in (1, 2, 4):
                if other == split:
                    continue
                for ty in range(other):
                    for tx in range(other):
                        fn = "%s.png" % base if other == 1 else "%s_r%d_c%d.png" % (base, ty, tx)
                        p = os.path.join(DST, fn)
                        if os.path.exists(p) and not any(t["file"].endswith("/" + fn) for t in tiles):
                            os.remove(p)
            out["images"][name] = {"split": split, "tiles": tiles, "width_m": wm, "source_px": n}
            print(name, "split", split, [round(t["bytes"] / 1e6, 2) for t in tiles])
            break
json.dump(out, open(DST + "/tiles.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
