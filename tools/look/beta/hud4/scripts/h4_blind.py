# -*- coding: utf-8 -*-
"""批評役に渡す目隠しの写し: 比べの画の上の札（段・陰性対照の字）を消して「左 = ゲーム / 右 = 見本」だけにし、名前を X1.. に並べ替える（順は乱数・鍵は別のファイル = 批評役に渡さない）。
  py -3 -X utf8 tools/look/beta/hud4/scripts/h4_blind.py <出力の置き場> <鍵の json> <種> <比べの画> ...
"""
import json
import os
import random
import sys

from PIL import Image, ImageDraw, ImageFont


def font(px):
    for p in ("C:/Windows/Fonts/meiryo.ttc", "C:/Windows/Fonts/YuGothM.ttc"):
        try:
            return ImageFont.truetype(p, px)
        except Exception:  # noqa: BLE001
            continue
    return ImageFont.load_default()


def main():
    od, keyp, seed = sys.argv[1], sys.argv[2], int(sys.argv[3])
    srcs = sys.argv[4:]
    os.makedirs(od, exist_ok=True)
    order = list(range(len(srcs)))
    random.Random(seed).shuffle(order)
    key = {}
    for i, k in enumerate(order):
        im = Image.open(srcs[k]).convert("RGB")
        d = ImageDraw.Draw(im)
        d.rectangle((0, 0, im.width, 39), fill=(12, 12, 16))
        half = (im.width - 12) // 2
        f = font(24)
        d.text((8, 6), "左 = ゲームの画面", fill=(255, 255, 255), font=f)
        d.text((half + 20, 6), "右 = 見本（デザインの目標）", fill=(255, 255, 255), font=f)
        nm = "X%d.jpg" % (i + 1)
        im.save(os.path.join(od, nm), quality=88)
        key[nm] = os.path.basename(srcs[k])
    json.dump(key, open(keyp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("written", len(key), "(鍵 = %s)" % keyp)
    return 0


if __name__ == "__main__":
    sys.exit(main())
