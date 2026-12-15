# -*- coding: utf-8 -*-
"""HUD4b 段 H: ミニマップと全体の地図の比べの画（左 = ゲーム / 右 = 見本の画）。
  py -3 -X utf8 h4_cmpH.py <出力 dir> <新しいミニマップの撮影 dir> <前のミニマップの撮影 dir> <全体の地図の撮影 dir> <枚 3 つ（カンマ）> <全体の地図の枚>
  見本 = C:/xgear_tools/incoming/hud4_minimap_new_ingame・scale_compare・fullmap_M（2026-12-15）"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import h4_cmpG as g  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

INC = "C:/xgear_tools/incoming"
BOX = (1440, 640, 1920, 1080)   # ミニマップの所（1080p）


def comp(rows, out, wcell):
    hd = 26
    hs = [max(a.size[1], b.size[1]) for _, a, b in rows]
    o = Image.new("RGB", (wcell * 2 + 12, sum(h + hd for h in hs) + 30), (12, 12, 16))
    d = ImageDraw.Draw(o)
    f = g.font(17)
    d.text((6, 4), "左 = ゲーム（UE）", fill=(240, 240, 120), font=f)
    d.text((wcell + 18, 4), "右 = 見本の画", fill=(240, 240, 120), font=f)
    y = 30
    for (lab, a, b), h in zip(rows, hs):
        d.text((6, y + 3), lab, fill=(235, 235, 240), font=f)
        o.paste(a, (0, y + hd))
        o.paste(b, (wcell + 12, y + hd))
        y += h + hd
    o.save(out, quality=90)
    print("written", out, o.size)


def main():
    out, dn, do, df, picks, fm = sys.argv[1:7]
    os.makedirs(out, exist_ok=True)
    picks = picks.split(",")
    mk = Image.open(INC + "/hud4_minimap_new_ingame_20261215.jpg").convert("RGB").crop(BOX)
    for name, d0, lab in (("Gh1_minimap", dn, "ミニマップ（試合中）"), ("Gh9_minimap_neg", do, "ミニマップ（試合中）")):
        rows = []
        for p in picks:
            a = g.clean(Image.open("%s/%s.png" % (d0, p)).convert("RGB")).crop(BOX)
            rows.append(("%s・%s" % (lab, p), a, mk))
        comp(rows, "%s/%s.jpg" % (out, name), BOX[2] - BOX[0])
    # 全体の地図（M を押している間）= 画面全体を 0.5 倍
    a = g.clean(Image.open("%s/%s.png" % (df, fm)).convert("RGB")).resize((960, 540), Image.LANCZOS)
    b = Image.open(INC + "/hud4_minimap_fullmap_M_20261215.jpg").convert("RGB").resize((960, 540), Image.LANCZOS)
    comp([("全体の地図（M を押している間・%s）" % fm, a, b)], out + "/Gh2_fullmap.jpg", 960)
    # 縮尺の比べ = 前の地図 → 新しい地図（見本の左右の 2 枚）
    sc = Image.open(INC + "/hud4_minimap_scale_compare_20261215.jpg").convert("RGB")
    L, R = sc.crop((40, 70, 620, 690)), sc.crop((700, 70, 1280, 690))
    a0 = g.clean(Image.open("%s/%s.png" % (do, picks[0])).convert("RGB")).crop(BOX).resize((580, 532), Image.LANCZOS)
    a1 = g.clean(Image.open("%s/%s.png" % (dn, picks[0])).convert("RGB")).crop(BOX).resize((580, 532), Image.LANCZOS)
    comp([("前（全体が入る・北が上）", a0, L.resize((580, 620))), ("新（寄せる・自機の向きが上・自機を 3 割下・縁に留める）", a1, R.resize((580, 620)))], out + "/Gh3_scale.jpg", 580)


if __name__ == "__main__":
    main()
