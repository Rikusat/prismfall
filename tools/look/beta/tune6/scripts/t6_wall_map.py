# -*- coding: utf-8 -*-
# tune6 段 1: 上からの画（框 top = 正射影・横 860 m・中心 = 盤面の中心・上 = 設計の +y）に、外した遮蔽（赤）と残した遮蔽（緑）の印を付ける。
#   使い方: py -3 -X utf8 t6_wall_map.py <前の build.json> <後の build.json> <上からの枚（前）> <上からの枚（後）> <出力.jpg>
import io
import json
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFont

ORTHO_M = 860.0


def font(sz):
    for p in ("C:/Windows/Fonts/meiryo.ttc", "C:/Windows/Fonts/msgothic.ttc"):
        if os.path.isfile(p):
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


def main():
    ja, jb = json.load(io.open(sys.argv[1], encoding="utf-8")), json.load(io.open(sys.argv[2], encoding="utf-8"))
    ca = [i for i in ja["instances"] if i["kind"] == "cover"]
    keep = set(i["name"] for i in jb["instances"] if i["kind"] == "cover")
    out = []
    for tag, p in (("前", sys.argv[3]), ("後", sys.argv[4])):
        im = Image.open(p).convert("RGB")
        W, H = im.size
        k = W / ORTHO_M
        # 中央の 520 m 四方を切り出して 2 倍に（印が読める大きさ）
        half = 260.0
        box = (int(W / 2 - half * k), int(H / 2 - half * k), int(W / 2 + half * k), int(H / 2 + half * k))
        cr = im.crop(box).resize((1040, 1040), Image.LANCZOS)
        s = 1040 / (2 * half)
        d = ImageDraw.Draw(cr)
        F = font(17)
        n_cut = n_keep = 0
        for c in ca:
            x, y = 520 + c["x"] * s, 520 - c["y"] * s
            L = (10.0 if c["key"].endswith("10") else 6.0) / 2
            ya = math.radians(c["yaw"])
            dx, dy = math.cos(ya) * L * s, -math.sin(ya) * L * s
            kept = c["name"] in keep
            col = (60, 230, 90) if kept else (255, 40, 40)
            d.line((x - dx, y - dy, x + dx, y + dy), fill=col, width=4)
            d.ellipse((x - 13, y - 13, x + 13, y + 13), outline=col, width=3)
            if kept:
                n_keep += 1
            else:
                n_cut += 1
        d.rectangle((0, 0, 1040, 30), fill=(18, 18, 22))
        d.text((8, 4), "%s ｜ 赤 = 外した遮蔽 %d 基・緑 = 残した遮蔽 %d 基（コアの内部）｜ 上 = 赤の拠点の側" % (tag, n_cut, n_keep), font=F, fill=(240, 240, 240))
        out.append(cr)
    sheet = Image.new("RGB", (2084, 1040), (18, 18, 22))
    sheet.paste(out[0], (0, 0)); sheet.paste(out[1], (1044, 0))
    sheet.save(sys.argv[5], quality=88)
    print(sys.argv[5], sheet.size)


if __name__ == "__main__":
    main()
