# -*- coding: utf-8 -*-
"""HUD4 段 D: 作戦会議の CC が作る部品（assets/ui/core_conquest/hud4_meeting_cc/gen/ = Ric の部品の置き場とは別）。UE なし。
  py -3 -X utf8 tools/look/beta/hud4/scripts/h4_meet_assets.py <盤面の真上の枚 frame_01_top_B.png>
  1. board_halo_b = 盤面 B を真上から写した框 top（data/cc_halo_b.txt = 高さ 900 m・平行投影 860 m・1400 × 1400・夜 = xgear.CCSkyT 400）を ±250 m で切る（1024 四方）。
     画素で確かめた写し方 = 中心 (700, 700)・1 m = 1400 / 860 px・盤面の +y が上・+x が右（赤の出撃 (699.5, 379.6) ≒ 予想 (700, 380.9)・コア (700, 699.4)）。
     暗い地面 = 透かす（明るさの最大 0.04 → 0.22 で 0 → 1）+ 四角の端を丸くぼかす = 盤面のすりガラスと方眼が透ける（見本と同じ見え）
  2. title_glow = 見出し「作戦会議」の光（layout.json = 同じ色でぼかし 12 px の 70 % と 40 px の 35 %・2 倍の絵 = σ 24・80）・余白 160 px（2 倍）
  3. hex_fill / hex_line = 六角（左右が尖る・256 四方・線 = 半径の 7.2 % = ステッカー 半径 25 で 1.8 px）/ arrow = 線の先の矢印 / pointer・pointer_edge = 味方のポインター"""
import os
import sys

from PIL import Image, ImageDraw, ImageFilter
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", ".."))
OUT = os.path.join(ROOT, "assets", "ui", "core_conquest", "hud4_meeting_cc", "gen")
TITLE = os.path.join(ROOT, "assets", "ui", "core_conquest", "hud4_meeting", "text", "XGEAR_HUD4_meeting_title.png")


def save(im, name):
    p = os.path.join(OUT, "XGEAR_HUD4_%s.png" % name)
    im.save(p)
    print(name, im.size, os.path.getsize(p) // 1024, "KB")


def board(src):
    im = Image.open(src).convert("RGB")
    W = im.size[0]
    ppm = W / 860.0
    half = 250.0 * ppm
    c = W / 2.0
    crop = im.crop((round(c - half), round(c - half), round(c + half), round(c + half))).resize((1024, 1024), Image.LANCZOS)
    a = np.asarray(crop).astype(np.float32) / 255.0
    mx = a.max(axis=2)
    al = np.clip((mx - 0.04) / 0.18, 0.0, 1.0)
    al = al * al * (3.0 - 2.0 * al)
    yy, xx = np.mgrid[0:1024, 0:1024]
    rr = np.maximum(np.abs(xx - 511.5), np.abs(yy - 511.5)) / 512.0
    al *= np.clip((1.0 - rr) / 0.06, 0.0, 1.0)   # 四角の端 3 % をぼかす
    lum = (0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2]) * 1.12   # 🔴 批評役 D 2 回目: 盤面は灰（自チームの色の軌道が浮く・チーム B で 180° 回しても色の意味が逆にならない）
    rgb = np.clip(np.dstack([lum * 0.80, lum * 0.85, lum * 0.95]), 0.0, 1.0)
    out = np.dstack([rgb, al]) * 255.0
    save(Image.fromarray(out.astype(np.uint8), "RGBA"), "board_halo_b")


def title_glow():
    t = Image.open(TITLE).convert("RGBA")
    M = 160
    base = Image.new("L", (t.size[0] + M * 2, t.size[1] + M * 2), 0)
    base.paste(t.split()[3], (M, M))
    g1 = np.asarray(base.filter(ImageFilter.GaussianBlur(24))).astype(np.float32) / 255.0
    g2 = np.asarray(base.filter(ImageFilter.GaussianBlur(80))).astype(np.float32) / 255.0
    al = np.clip(g1 * 0.70 + g2 * 0.35, 0.0, 1.0)   # layout.json のまま（12 px の 70 % と 40 px の 35 %）= 批評役 D 1 回目「光が広く白っぽく膨らむ」で 2.2 倍をやめた
    out = np.zeros((al.shape[0], al.shape[1], 4), np.float32)
    out[..., 0:3] = 255.0
    out[..., 3] = al * 255.0
    save(Image.fromarray(out.astype(np.uint8), "RGBA"), "title_glow")


def hexes():
    S = 1024
    def poly(r):
        import math
        return [(S / 2 + r * math.cos(math.radians(a)), S / 2 + r * math.sin(math.radians(a))) for a in range(0, 360, 60)]
    R = S / 2 - 8
    f = Image.new("L", (S, S), 0)
    ImageDraw.Draw(f).polygon(poly(R), fill=255)
    fill = Image.merge("RGBA", (Image.new("L", (S, S), 255),) * 3 + (f,)).resize((256, 256), Image.LANCZOS)
    save(fill, "hex_fill")
    ln = Image.new("L", (S, S), 0)
    d = ImageDraw.Draw(ln)
    d.polygon(poly(R), fill=255)
    d.polygon(poly(R - R * 0.072 * 2), fill=0)
    line = Image.merge("RGBA", (Image.new("L", (S, S), 255),) * 3 + (ln,)).resize((256, 256), Image.LANCZOS)
    save(line, "hex_line")


def arrow():
    S = 256
    m = Image.new("L", (S, S), 0)
    ImageDraw.Draw(m).polygon([(40, 40), (232, 128), (40, 216), (84, 128)], fill=255)
    save(Image.merge("RGBA", (Image.new("L", (S, S), 255),) * 3 + (m,)).resize((64, 64), Image.LANCZOS), "arrow")


def pointer():
    S = 256
    P = [(24, 16), (24, 200), (72, 156), (104, 232), (136, 216), (104, 144), (168, 144)]
    f = Image.new("L", (S, S), 0)
    ImageDraw.Draw(f).polygon(P, fill=255)
    e = f.filter(ImageFilter.MaxFilter(17))   # 縁 = 外へ 8 画素（4 倍）= 64 の絵で 2 画素
    save(Image.merge("RGBA", (Image.new("L", (S, S), 255),) * 3 + (f,)).resize((64, 64), Image.LANCZOS), "pointer")
    save(Image.merge("RGBA", (Image.new("L", (S, S), 255),) * 3 + (e,)).resize((64, 64), Image.LANCZOS), "pointer_edge")


def main():
    os.makedirs(OUT, exist_ok=True)
    board(sys.argv[1])
    title_glow()
    hexes()
    arrow()
    pointer()
    return 0


if __name__ == "__main__":
    sys.exit(main())
