# -*- coding: utf-8 -*-
"""β フィールドの改良（docs/80 13.20）: Ric に見せる並べ（assets/preview/CC/P10_*）を作る。入力 = C:/xgear_tools/board/f1_view/ の並べと框の枚。"""
import glob
import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
OUT = os.path.join(REPO, "assets", "preview", "CC")
V = r"C:/xgear_tools/board/f1_view"
F = ImageFont.truetype(r"C:\Windows\Fonts\meiryo.ttc", 26)


def lab(im, text, xy=(0, 0)):
    d = ImageDraw.Draw(im)
    tw = d.textlength(text, font=F)
    d.rectangle([xy[0], xy[1], xy[0] + tw + 14, xy[1] + 38], fill=(10, 10, 16))
    d.text((xy[0] + 7, xy[1] + 4), text, fill=(255, 255, 255), font=F)
    return im


def stack(ims, out, w=None, q=88):
    w = w or max(i.width for i in ims)
    ims = [i if i.width == w else i.resize((w, int(i.height * w / i.width)), Image.LANCZOS) for i in ims]
    s = Image.new("RGB", (w, sum(i.height for i in ims)), (20, 20, 24))
    y = 0
    for i in ims:
        s.paste(i, (0, y))
        y += i.height
    s.save(out, quality=q)
    print(out, s.size)


# P10_1 タイトルの画面（前 = P9_5・後 = 導線のゲートの枚 flow_0_title）
a = lab(Image.open(os.path.join(OUT, "P9_5_title_full.jpg")).convert("RGB"), "前（2026-11-25 朝の版）")
b = lab(Image.open(r"C:/xgear_tools/board/gate_flow_f1/flow_0_title.png").convert("RGB"), "後（遠景の山なし・台地 × 2.0・結晶は岩から）")
stack([a, b], os.path.join(OUT, "P10_1_title_before_after.jpg"), w=1600)
# P10_2 台地の案（タイトルの框の 4 状態）
Image.open(os.path.join(V, "ttl_mesa.jpg")).convert("RGB").save(os.path.join(OUT, "P10_2_mesa_candidates_title.jpg"), quality=88)
# P10_3 水平線の帯（原寸）+ 目の高さ 4 框 × 4 状態
stack([Image.open(os.path.join(V, "band_ttl.jpg")).convert("RGB"), Image.open(os.path.join(V, "band_baW.jpg")).convert("RGB")],
      os.path.join(OUT, "P10_3_horizon_bands.jpg"), w=1600)
Image.open(os.path.join(V, "eye_all.jpg")).convert("RGB").save(os.path.join(OUT, "P10_3b_mesa_candidates_eye.jpg"), quality=88)
# P10_4 結晶の根元（前 / 後）
stack([Image.open(os.path.join(V, "rock_pd.jpg")).convert("RGB"), Image.open(os.path.join(V, "rock_low_top.jpg")).convert("RGB")],
      os.path.join(OUT, "P10_4_crystal_roots.jpg"), w=1920)
# P10_5 Ric が赤丸を付けた辺り（タイトルの框の雲の部分・前 / 後）
Image.open(os.path.join(V, "ttl_basin_rock.jpg")).convert("RGB").save(os.path.join(OUT, "P10_5_title_basin.jpg"), quality=90)
# P10_6 4 の棚卸しの画（ハロー・可動橋・中州の台座）
Image.open(os.path.join(V, "inv_all.jpg")).convert("RGB").save(os.path.join(OUT, "P10_6_inventory_views.jpg"), quality=86)
