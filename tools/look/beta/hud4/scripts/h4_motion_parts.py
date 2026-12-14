# -*- coding: utf-8 -*-
"""HUD4b 段 G（Ric 2026-12-15・docs/94 §2.19）: 動く HUD の部品を CC が描き直す（見本 XGEAR_HUD4_motion_parts_v1 は見本の大きさ = 1080p で少しぼける）。
  見本の形（ディレクターの自社の部品）を、2 倍の大きさ・4 倍で描いて縮める（線の縁が滑らか）で描き直す。字は入れない。
  出力 = assets/ui/core_conquest/hud4_motion_cc/
    parts/XGEAR_HUD4_<名>.png（線 = 白・透過）・masks/XGEAR_HUD4_<名>_mask.png（板の形）・glints/XGEAR_HUD4_<名>_glint.png（上の縁の照り）
      = すりガラスの板の部品（H4_<名> = 段 A の部品と同じ作り = 線 + 形 + 照り）: band_plate・title_plate・badge_plate・notif_bar・number_plate
    gen/XGEAR_HUD4_<名>.png（そのまま描く絵）= light_band（光の帯）・glint_star（光の筋と星）
  線の物（帯の上下の線・斜線・縞）は絵にしない = UE が線と台形で描く（どの大きさでも縁が立つ）。
  py -3 -X utf8 tools/look/beta/hud4/scripts/h4_motion_parts.py [--compare <見本の parts の置き場> <出力の画>]
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", ".."))
OUT = os.path.join(ROOT, "assets", "ui", "core_conquest", "hud4_motion_cc")
SS = 4          # 描く倍率（4 倍で描いて縮める）
K = 2           # 出力 = 見本の 2 倍
LW = 3.2        # 線の太さ（出力の画素 = 2 倍）= 1080p で約 1.6 画素（見本の線の重さ・直し 1）


def canvas(w, h):
    return Image.new("L", (w * K * SS, h * K * SS), 0)


def P(pts):
    return [(x * K * SS, y * K * SS) for (x, y) in pts]


def down(im):
    return im.resize((im.width // SS, im.height // SS), Image.LANCZOS)


def save_rgba(alpha, path, rgb=(255, 255, 255)):
    a = np.asarray(alpha).astype(np.uint8)
    out = np.zeros((a.shape[0], a.shape[1], 4), np.uint8)
    out[..., 0], out[..., 1], out[..., 2] = rgb
    out[..., 3] = a
    os.makedirs(os.path.dirname(path), exist_ok=True)
    Image.fromarray(out, "RGBA").save(path)


def outline(d, pts, w=LW):
    d.line(P(pts + [pts[0]]), fill=255, width=int(round(w * SS)), joint="curve")


def plate(name, w, h, poly, lines_extra=(), glint_y=None, socket=None, node=None, outline_poly=True):
    """板の部品 1 つ = 線（白）・形（mask）・照り（glint = 上の縁）"""
    m = canvas(w, h)
    ImageDraw.Draw(m).polygon(P(poly), fill=255)
    ln = canvas(w, h)
    dl = ImageDraw.Draw(ln)
    if outline_poly:
        outline(dl, poly)
    for seg in lines_extra:
        dl.line(P(seg), fill=255, width=int(round(LW * SS)))
    if socket:   # 左の口（ひし形 or 四角）
        kind, cx, cy, r = socket
        if kind == "dia":
            outline(dl, [(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)])
        else:
            outline(dl, [(cx - r, cy - r), (cx + r, cy - r), (cx + r, cy + r), (cx - r, cy + r)])
    if node:     # 端の節の丸
        cx, cy, r = node
        bb = P([(cx - r, cy - r), (cx + r, cy + r)])
        dl.ellipse([bb[0], bb[1]], outline=255, width=int(round(LW * SS)))
    g = canvas(w, h)
    if glint_y is not None:   # 照り = 上の縁から下へ薄れる帯（形の内だけ）
        ga = np.zeros((g.height, g.width), np.float32)
        y0 = int(glint_y * K * SS)
        band = int(6 * K * SS)
        for i in range(band):
            if 0 <= y0 + i < g.height:
                ga[y0 + i, :] = 255.0 * (1.0 - i / band) ** 2
        ga *= np.asarray(m).astype(np.float32) / 255.0
        g = Image.fromarray(ga.clip(0, 255).astype(np.uint8), "L")
    save_rgba(down(ln), os.path.join(OUT, "parts", "XGEAR_HUD4_%s.png" % name))
    save_rgba(down(m), os.path.join(OUT, "masks", "XGEAR_HUD4_%s_mask.png" % name))
    save_rgba(down(g), os.path.join(OUT, "glints", "XGEAR_HUD4_%s_glint.png" % name))
    return (w * K, h * K)


def gen_soft(name, w, h, fn):
    a = np.zeros((h * K, w * K), np.float32)
    yy, xx = np.mgrid[0:h * K, 0:w * K].astype(np.float32)
    a = fn(xx / (w * K), yy / (h * K))
    save_rgba(Image.fromarray((a.clip(0, 1) * 255).astype(np.uint8), "L"), os.path.join(OUT, "gen", "XGEAR_HUD4_%s.png" % name))


def main():
    made = {}
    # 出来事の帯の板（見本 banner_plate 495 × 92: 行 12〜80・両端が同じ向きに斜め〔上の辺が右へ 39 画素ずれる〕・上の縁だけ明るい）
    made["band_plate"] = plate("band_plate", 495, 92, [(50, 12), (485, 12), (445, 80), (10, 80)], glint_y=12, outline_poly=False,
                               lines_extra=[[(50, 12.5), (485, 12.5)]])
    # 勝利の題字の板（見本 title_plate 603 × 144: 板 = 行 30〜112・両端を角落とし / 上の線 y 12・下の線 y 132）
    made["title_plate"] = plate("title_plate", 603, 144, [(30, 30), (573, 30), (591, 48), (591, 94), (573, 112), (30, 112), (12, 94), (12, 48)], glint_y=30,
                                lines_extra=[[(37, 12), (566, 12)], [(37, 13.2), (566, 13.2)], [(40, 132), (564, 132)], [(40, 133.2), (564, 133.2)]])
    # 勝利の後に残る札・妨害の札（見本 badge_plate 416 × 99: 左にひし形の口・左の角に二重の山形・右は角落とし + 右の端に節の丸）
    # 直し 1: 見本の形 = 左が尖る（山形）・下の辺の右の端が斜めに上がって節の丸へ・上の辺は右の端で切れる・左上に二重の線
    made["badge_plate"] = plate("badge_plate", 416, 99, [(42, 26), (346, 26), (346, 58), (322, 80), (42, 80), (16, 53)], glint_y=26, outline_poly=False,
                                socket=("dia", 64, 53, 18), node=(392, 58, 7),
                                lines_extra=[[(42, 26), (346, 26)], [(42, 26), (16, 53)], [(16, 53), (42, 80)], [(42, 80), (322, 80)], [(322, 80), (346, 58)], [(346, 58), (385, 58)],
                                             [(36, 16), (98, 16)], [(30, 22), (12, 40)]])
    # 知らせの行（見本 notif_bar 471 × 53: 左に白い斜めの印・右へ透ける）= 形は右へ薄れる（mask の不透明度を右へ落とす）
    m_w, m_h = 471, 53
    made["notif_bar"] = plate("notif_bar", m_w, m_h, [(24, 16), (412, 16), (404, 38), (12, 38)], glint_y=16, outline_poly=False)   # 直し 1: 上の長い線は無い（見本）
    nb = np.asarray(Image.open(os.path.join(OUT, "masks", "XGEAR_HUD4_notif_bar_mask.png"))).astype(np.float32)
    xr = np.linspace(0, 1, nb.shape[1])[None, :]
    fade = np.clip(1.0 - np.clip((xr - 0.35) / 0.55, 0, 1) ** 1.3, 0.0, 1.0)
    nb[..., 3] *= fade
    Image.fromarray(nb.clip(0, 255).astype(np.uint8), "RGBA").save(os.path.join(OUT, "masks", "XGEAR_HUD4_notif_bar_mask.png"))
    # 左の白い斜めの印（線の絵に足す）
    ln = Image.open(os.path.join(OUT, "parts", "XGEAR_HUD4_notif_bar.png")).convert("RGBA")
    big = canvas(m_w, m_h)
    ImageDraw.Draw(big).polygon(P([(30, 14), (39, 14), (31, 38), (22, 38)]), fill=200)   # 直し 1: 見本の印 = 細く少し淡い
    mark = np.asarray(down(big)).astype(np.float32)
    la = np.asarray(ln).astype(np.float32)
    la[..., 3] = np.maximum(la[..., 3] * fade[0], mark)
    Image.fromarray(la.clip(0, 255).astype(np.uint8), "RGBA").save(os.path.join(OUT, "parts", "XGEAR_HUD4_notif_bar.png"))
    # 与えたダメージの数の板（見本 number_plate 339 × 95: 角の丸い八角・左に小さな四角の口）
    made["number_plate"] = plate("number_plate", 339, 95, [(28, 14), (310, 14), (327, 31), (327, 61), (310, 78), (28, 78), (11, 61), (11, 31)], glint_y=14,
                                 socket=("sq", 44, 46, 13))
    # 光の帯（見本 light_band 352 × 62 = 白い淡い帯・左右へ薄れる・上下がぼける）
    gen_soft("light_band", 352, 62, lambda u, v: (np.exp(-((v - 0.5) / 0.20) ** 2)) * np.clip(np.sin(np.pi * u) * 1.2, 0, 1) * 0.85)
    # 光の筋と星（見本 glint 275 × 61 = 横の細い光の筋 + 真ん中の小さな四つ角の星）
    def star(u, v):
        x, y = (u - 0.5) * 275 / 61.0, (v - 0.5)
        streak = np.exp(-(y / 0.035) ** 2) * np.exp(-(np.abs(x) / 1.6) ** 1.5)
        st = np.exp(-(np.abs(x) / 0.05 + np.abs(y) / 0.22)) + np.exp(-(np.abs(x) / 0.20 + np.abs(y) / 0.05))
        return np.clip(streak + 0.9 * st, 0, 1)
    gen_soft("glint_star", 275, 61, star)
    # 危険の縁の六角（段 G4・見本 hud4_motion_small_v1 の 9.4〜11.8 秒）= 1920 × 1080 の縁だけの六角の線（内へ 90 画素で消える・真ん中は透明）
    edge_hex()
    # 🔴 段 F 直し 5: 得点板の下の印（ひし形）= 絵で描く（線を折れ線で描くと端の細りで角や始まりに切れ目が出た = 批評 2 回目 X6）
    marks()
    print("作った:", " ".join("%s %d×%d" % (k, v[0], v[1]) for k, v in made.items()), "+ gen light_band・glint_star・danger_hex")


def marks(N=256, Tip=200.0):
    """印の絵 5 枚（256 四方・ひし形の先から先 = 200 画素 = 光の余白つき）。色は UE が付ける（白で描く）:
       mark_fill = 中の塗り / mark_glow = 外の淡い光 / mark_line = 色の線（3.2 % の太さ）/ mark_white = 白い芯（1.3 %）/ mark_core = 中の小さなひし形（0.40 倍）"""
    S = 4
    c = N * S / 2.0
    R = Tip * S / 2.0
    yy, xx = np.mgrid[0:N * S, 0:N * S].astype(np.float32)
    l1 = (np.abs(xx + 0.5 - c) + np.abs(yy + 0.5 - c)) / R   # ひし形の距離（1 = 線の真ん中）
    def save(nm, a):
        im = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8), "L").resize((N, N), Image.LANCZOS)
        save_rgba(im, os.path.join(OUT, "gen", "XGEAR_HUD4_%s.png" % nm))
    # 線の太さ = ひし形の辺に直角の幅 = L1 の幅 ÷ √2。半径 17 画素（1080p の一辺 34）で 色の線 2.2 画素・白い芯 0.9 画素
    save("mark_fill", (l1 <= 1.0).astype(np.float32))
    save("mark_line", (np.abs(l1 - 1.0) <= 0.092).astype(np.float32))
    save("mark_white", (np.abs(l1 - 1.0) <= 0.037).astype(np.float32))
    save("mark_glow", np.exp(-((l1 - 1.0) / 0.25) ** 2) * 0.85)
    save("mark_core", (l1 <= 0.40).astype(np.float32))


def edge_hex(W=1920, H=1080, R=14.0, band=96.0):
    """縁の六角の線（横向きの六角の格子・線の幅 1.6 画素・縁から band 画素で不透明度 0 へ）"""
    S = 2
    im = Image.new("L", (W * S, H * S), 0)
    d = ImageDraw.Draw(im)
    dx, dy = 1.5 * R, np.sqrt(3.0) * R
    cols, rows = int(W / dx) + 2, int(H / dy) + 2
    for ci in range(-1, cols):
        for ri in range(-1, rows):
            cx = ci * dx
            cy = ri * dy + (dy * 0.5 if ci % 2 else 0.0)
            if band < cx < W - band and band < cy < H - band:
                continue
            pts = [((cx + R * np.cos(np.pi / 3 * k)) * S, (cy + R * np.sin(np.pi / 3 * k)) * S) for k in range(7)]
            d.line(pts, fill=255, width=int(1.6 * S))
    a = np.asarray(im.resize((W, H), Image.LANCZOS)).astype(np.float32) / 255.0
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dist = np.minimum(np.minimum(xx, W - 1 - xx), np.minimum(yy, H - 1 - yy))
    fade = np.clip(1.0 - dist / band, 0.0, 1.0) ** 1.6
    save_rgba(Image.fromarray((a * fade * 255).clip(0, 255).astype(np.uint8), "L"), os.path.join(OUT, "gen", "XGEAR_HUD4_danger_hex.png"))


def compare(src_dir, out_path):
    """見本の部品（左）と CC の描き直し（右・同じ大きさへ縮めて並べる + 1080p の大きさで拡大した所）"""
    pairs = [("banner_plate", "band_plate"), ("title_plate", "title_plate"), ("badge_plate", "badge_plate"), ("notif_bar", "notif_bar"), ("number_plate", "number_plate")]
    rows = []
    for a, b in pairs:
        o = Image.open(os.path.join(src_dir, a + ".png")).convert("RGBA")
        ln = Image.open(os.path.join(OUT, "parts", "XGEAR_HUD4_%s.png" % b)).convert("RGBA")
        mk = Image.open(os.path.join(OUT, "masks", "XGEAR_HUD4_%s_mask.png" % b)).convert("RGBA")
        # CC の板 = 形を暗い板（#0A0E16 の 70 %）+ 線（見本の見え方に近い合成）
        base = Image.new("RGBA", ln.size, (0, 0, 0, 0))
        dk = np.zeros((ln.height, ln.width, 4), np.uint8)
        dk[..., 0], dk[..., 1], dk[..., 2] = 10, 14, 22
        dk[..., 3] = (np.asarray(mk)[..., 3].astype(np.float32) * 0.70).astype(np.uint8)
        base.alpha_composite(Image.fromarray(dk, "RGBA"))
        base.alpha_composite(ln)
        cc = base.resize(o.size, Image.LANCZOS)
        W = o.width * 2 + 30
        r = Image.new("RGBA", (W * 2, o.height * 2 + 10), (24, 30, 44, 255))
        r.alpha_composite(o.resize((o.width * 2, o.height * 2), Image.NEAREST), (0, 0))
        r.alpha_composite(base.resize((o.width * 2, o.height * 2), Image.LANCZOS), (W, 0))
        rows.append(r)
    Wt = max(r.width for r in rows)
    Ht = sum(r.height + 10 for r in rows)
    img = Image.new("RGBA", (Wt, Ht), (14, 16, 22, 255))
    y = 0
    for r in rows:
        img.alpha_composite(r, (0, y))
        y += r.height + 10
    img.convert("RGB").save(out_path, quality=90)
    print("比べ:", out_path, img.size)


if __name__ == "__main__":
    if len(sys.argv) >= 4 and sys.argv[1] == "--compare":
        compare(sys.argv[2], sys.argv[3])
    else:
        main()
