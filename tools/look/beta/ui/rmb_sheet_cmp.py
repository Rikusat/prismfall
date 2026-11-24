# -*- coding: utf-8 -*-
"""rmb_sheet_cmp.py — 右クリックの絵を枠に入れた並べ（UE の中で描いた物）を、Ric の見本 RMB_in_U51C_A4.png と同じ並べ方で並べる（docs/94 §2.10）。UE なし・数秒。

  py -3 -X utf8 tools/look/beta/ui/rmb_sheet_cmp.py <部品の並べの枚.png（xgear.CCHudPartSheet 1・1600×900）> <出力.jpg>

見本 = 1600×540・上の段 = 枠 240 px 前後（中心 x 160 + 320 k・y 190）/ 下の段 = 48 px を 3 倍に拡げた物（中心 x 90 + 180 k・y 450）。
UE の並べ（XGearCCHUDLook.cpp の DrawPartsSheet）= 上の段は見本と同じ位置と大きさ（そのまま写す）/ 中の段 = 升 48 px（枠 38.4 px = 見本の icon scale 0.8・中心 x 90 + 180 k・y 430）
  → ここで升 48 px を切り出して最近傍で 3 倍に拡げ、見本の下の段の位置へ置く（見本と同じ「48 px を 3 倍」）。上と中は使える光を出さない（見本は止まった絵）。
出力 = 上 = 見本 / 下 = UE の中の今（同じ並び・同じ大きさ）。左上に 1 行の見出し。
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
REF = os.path.join(ROOT, "concept", "ref", "CORE_CONQUEST", "RMB_in_U51C_A4.png")


def font(px):
    for name in ("meiryo.ttc", "YuGothM.ttc", "msgothic.ttc"):
        p = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts", name)
        if os.path.exists(p):
            return ImageFont.truetype(p, px)
    return ImageFont.load_default()


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    shot = Image.open(sys.argv[1]).convert("RGB")
    if shot.size != (1600, 900):
        print("🔴 部品の並べの枚は 1600×900 のはず（実寸 %d×%d）" % shot.size)
        return 1
    ref = Image.open(REF).convert("RGB")
    W, H = ref.size   # 1600 × 540
    bg = shot.getpixel((800, 880))
    cur = Image.new("RGB", (W, H), bg)
    cur.paste(shot.crop((0, 0, 1600, 360)), (0, 0))   # 上の段 = そのまま（見本と同じ位置・大きさ）
    q = 48                                              # 升 48 px（見本と同じ = 枠 38.4 px + 余白）
    for k in range(5):
        cx, cy = 90 + 180 * k, 430
        tile = shot.crop((cx - q // 2, cy - q // 2, cx - q // 2 + q, cy - q // 2 + q)).resize((q * 3, q * 3), Image.NEAREST)
        cur.paste(tile, (cx - tile.width // 2, 450 - tile.height // 2))
    out = Image.new("RGB", (W, H * 2 + 8), (0, 0, 0))
    out.paste(ref, (0, 0))
    out.paste(cur, (0, H + 8))
    dr = ImageDraw.Draw(out, "RGBA")
    f = font(22)
    for y, s in ((0, "上 = Ric の見本 RMB_in_U51C_A4.png（組み方 A）"), (H + 8, "下 = UE の中の今（xgear.CCHudPartSheet 1・同じ並び・上 240 px / 下 48 px を 3 倍）")):
        tw = dr.textlength(s, font=f)
        dr.rectangle((0, y, int(tw) + 20, y + 32), fill=(0, 0, 0, 190))
        dr.text((8, y + 3), s, font=f, fill=(255, 255, 0, 255))
    out.save(sys.argv[2], quality=92)
    print("[RMB-CMP] %s（上 = 見本 / 下 = UE の今）" % sys.argv[2])
    return 0


if __name__ == "__main__":
    sys.exit(main())
