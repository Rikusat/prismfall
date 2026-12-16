# -*- coding: utf-8 -*-
"""HUD4e: 撮る口 17（時間を止めた同じ瞬間）の枚から、比べの画を作る（出力 = C:/xgear_tools/hud4e/cmp/）"""
from PIL import Image, ImageDraw, ImageFont

D = "C:/xgear_tools/hud4e/shot_P17c/"
O = "C:/xgear_tools/hud4e/cmp/"
F = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 18)


def ld(n):
    return Image.open(D + n + "_s_1_start.png").convert("RGB")


def grid(cells, cols, title, out, pad=14):
    """cells = [(ラベル, 画)]"""
    w = max(im.width for _, im in cells)
    h = max(im.height for _, im in cells)
    rows = (len(cells) + cols - 1) // cols
    c = Image.new("RGB", (cols * (w + pad), rows * (h + 30) + 36), (14, 18, 26))
    d = ImageDraw.Draw(c)
    d.text((8, 6), title, fill=(240, 240, 240), font=F)
    for i, (lab, im) in enumerate(cells):
        x, y = (i % cols) * (w + pad), 36 + (i // cols) * (h + 30)
        d.text((x + 4, y), lab, fill=(255, 220, 120), font=F)
        c.paste(im, (x, y + 26))
    c.save(O + out)
    print(out, c.size)


def cz(im, box, k=1):
    im = im.crop(box)
    return im.resize((im.width * k, im.height * k), Image.NEAREST) if k != 1 else im


# 1 制圧の棒（0 / 50 / 100 / 争奪中 / 3 / 97 %）= 前（xgear.CCH4CapClip 0・サブ印 1 倍）と後
box = (690, 75, 1230, 165)
cells = []
for k, lab in (("k0", "0 %"), ("k50", "50 %"), ("k100", "100 %"), ("c50", "争奪中 50 %"), ("k03", "3 %"), ("k97", "97 %")):
    cells.append(("%s 前" % lab, cz(ld("cb_b_" + k), box, 2)))
    cells.append(("%s 後" % lab, cz(ld("cb_a_" + k), box, 2)))
grid(cells, 2, "制圧の棒と拠点の印: 前（左 = xgear.CCH4CapClip 0・サブ拠点 1 倍）/ 後（右 = 既定 = 枠の内で切る・サブ拠点 0.8 倍・上へ 6 px）時間を止めた同じ瞬間", "P17_capbar_states_x2.png")
# 2 ブーストの計器・基金の帯（50 % の枚 = 計器 100 %・帯 5 / 5）
cells = [("ブーストの計器 前", cz(ld("cb_b_k50"), (580, 862, 990, 900), 3)), ("ブーストの計器 後", cz(ld("cb_a_k50"), (580, 862, 990, 900), 3)),
         ("基金の帯 前", cz(ld("cb_b_k50"), (640, 165, 1280, 245), 2)), ("基金の帯 後", cz(ld("cb_a_k50"), (640, 165, 1280, 245), 2))]
grid(cells, 1, "同じ作りの棒（ブーストの計器・基金の帯）: 前（xgear.CCH4CapClip 0）/ 後（既定）", "P17_boost_gather.png")
# 3 味方の行のシールド（満タン・半分・0）= 等倍と 3 倍
cells = []
for n, lab in (("al_s1", "シールド 1.0・HP 1.0"), ("al_s05", "シールド 0.5・HP 0.5"), ("al_s0", "シールド 0・HP 0"), ("sn_3", "見本の値（1.0 / 0.5 / 0 / 0.7・HP 1.0）")):
    cells.append((lab, cz(ld(n), (0, 20, 380, 400))))
grid(cells, 4, "味方の行: 上 = シールド（チームの色）・下 = HP（緑）・空の所 = 暗い溝（等倍・1080p）", "P17_ally_shield_x1.png")
cells = []
for n, lab in (("al_s1", "満タン"), ("al_s05", "半分"), ("al_s0", "0")):
    cells.append((lab, cz(ld(n), (60, 70, 330, 140), 3)))
grid(cells, 1, "味方の行（1 行目・3 倍）", "P17_ally_shield_x3.png")
# 4 1 行ずつの形（味方 3 人・1 人）と撃破の札の位置
cells = [("味方 4 人（束）", cz(ld("sn_3"), (0, 0, 420, 560))), ("味方 3 人（1 行ずつ）", cz(ld("al_n3"), (0, 0, 420, 560))), ("味方 1 人", cz(ld("al_n1"), (0, 0, 420, 560)))]
grid(cells, 3, "味方の列の刻み（束 74・1 行ずつ 78 画素）と下の撃破の札の位置（等倍）", "P17_ally_rows.png")
# 5 1080p で等倍（xgear.CCHud4Snap）: 0 = 前の倍率 / 3 = 等倍（既定）
cells = [("前の倍率（味方 0.918・自分の板 1.092）", cz(ld("sn_0"), (0, 0, 420, 420))), ("等倍（既定）", cz(ld("sn_3"), (0, 0, 420, 420))),
         ("前の倍率", cz(ld("sn_0"), (0, 820, 600, 1080))), ("等倍（既定）", cz(ld("sn_3"), (0, 820, 600, 1080)))]
grid(cells, 2, "1080p で等倍（xgear.CCHud4Snap 0 / 3）= 部品 v3.3 の線が画素の境に乗る", "P17_snap_x1.png")
cells = [("前の倍率 3 倍", cz(ld("sn_0"), (10, 30, 190, 130), 3)), ("等倍 3 倍", cz(ld("sn_3"), (10, 30, 190, 130), 3))]
grid(cells, 2, "味方の列の左上（3 倍）", "P17_snap_x3.png")
