# -*- coding: utf-8 -*-
"""HUD4d 5: 部品 v2 と v3 の比べの画（同じ場面・時間を止めた同じ瞬間の pt_all）+ 所ごとの寄せ（形の外のはみ出し = 赤）+ 批評役の目隠しの枚。
  py -3 -X utf8 h4d_cmp.py <出力の img dir（img/HD）> <批評の枚の dir>
  元 = C:/xgear_tools/hud4d/shot_V2day・V3day・V2red・V3red（撮る口 16）+ bleed_shot_<札>_<部品>.npy（h4d_bleed.py）
"""
import json
import os
import random
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import h4_cmpG as g  # noqa: E402

B = "C:/xgear_tools/hud4d"
TAG = "s_1_start"
REG = [("味方の列と撃破の札", (0, 20, 470, 400), ("ally_list4", "feed_row")),
       ("自分の板（HP・SHIELD）", (0, 820, 600, 1080), ("player_panel",)),
       ("スキルの枠とキーの札", (560, 880, 1300, 1060), ("skill_slot", "keycap")),
       ("右上のストア（残高・品の欄）", (1500, 0, 1920, 300), ("currency_plate", "item_slot")),
       ("右下の地図の枠", (1540, 700, 1920, 1080), ("minimap_frame",)),
       ("上の得点の紋と制圧の棒", (590, 0, 1330, 170), ("score_emblem", "capture_bar"))]


def frame(sh):
    return g.clean(Image.open("%s/shot_%s/pt_all_%s.png" % (B, sh, TAG)).convert("RGB"))


def bleed_mask(sh, parts, W, H):
    m = np.zeros((H, W), bool)
    for p in parts:
        f = "%s/bleed_shot_%s_%s.npy" % (B, sh, p)
        if os.path.exists(f):
            m |= np.unpackbits(np.load(f))[:H * W].reshape(H, W).astype(bool)
    return m


def main():
    out, cdir = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    os.makedirs(cdir, exist_ok=True)
    f = g.font(26)
    for scene, lab in (("day", "昼の明るい空（xgear.CCSkyT 90・見本の場面 xgear.CCHudMock 1）"), ("red", "Ric の確認部屋の 3 枚目と同じ試合の画面（自分が赤・試合の空・見本の場面）")):
        a, b = frame("V2" + scene), frame("V3" + scene)
        W, H = a.size
        # 全体（並べ）
        S = Image.new("RGB", (W + 20, H * 2 + 120), (18, 18, 22))
        dr = ImageDraw.Draw(S)
        dr.text((10, 8), "上 = 部品 v2（前）/ 下 = 部品 v3（今）・同じ場面の時間を止めた同じ瞬間 ｜ " + lab, fill=(255, 230, 120), font=f)
        S.paste(a, (10, 50))
        S.paste(b, (10, H + 110))
        S.resize((S.size[0] // 2, S.size[1] // 2), Image.LANCZOS).save(os.path.join(out, "D1_%s_full.jpg" % scene), quality=88)
        # 所ごと（前・今・前のはみ出し = 赤・今のはみ出し = 赤）
        rows = []
        for name, bx, parts in REG:
            mv2, mv3 = bleed_mask("V2" + scene, parts, W, H), bleed_mask("V3" + scene, parts, W, H)
            def red(im, m):
                z = np.asarray(im).copy()
                z[m] = [255, 20, 20]
                return Image.fromarray(z)
            cells = [a.crop(bx), b.crop(bx), red(a, mv2).crop(bx), red(b, mv3).crop(bx)]
            k = min(1.6, 560 / cells[0].size[0])
            cells = [c.resize((int(c.size[0] * k), int(c.size[1] * k)), Image.LANCZOS) for c in cells]
            cw, ch = cells[0].size
            r = Image.new("RGB", (cw * 4 + 30, ch + 44), (24, 26, 32))
            d2 = ImageDraw.Draw(r)
            d2.text((6, 6), "%s ｜ 1 = v2・2 = v3・3 = v2 の形の外 赤 %d 画素・4 = v3 の形の外 赤 %d 画素" % (name, int(mv2[bx[1]:bx[3], bx[0]:bx[2]].sum()), int(mv3[bx[1]:bx[3], bx[0]:bx[2]].sum())), fill=(255, 230, 120), font=g.font(22))
            for i, c in enumerate(cells):
                r.paste(c, (i * (cw + 10), 44))
            rows.append(r)
        Wm = max(r.size[0] for r in rows)
        Hm = sum(r.size[1] + 10 for r in rows)
        T = Image.new("RGB", (Wm, Hm), (14, 14, 16))
        y = 0
        for r in rows:
            T.paste(r, (0, y))
            y += r.size[1] + 10
        T.save(os.path.join(out, "D2_%s_regions.jpg" % scene), quality=90)
    # 批評役の目隠しの枚（昼の 6 所 × v2 / v3 = 12 枚・番号は混ぜる）
    rnd = random.Random(20261216)
    items = []
    a, b = frame("V2day"), frame("V3day")
    for name, bx, parts in REG:
        for ver, im in (("v2", a), ("v3", b)):
            c = im.crop(bx)
            k = 2.0 if c.size[0] < 500 else 1.4
            items.append((name, ver, c.resize((int(c.size[0] * k), int(c.size[1] * k)), Image.LANCZOS)))
    rnd.shuffle(items)
    key = {}
    for i, (name, ver, c) in enumerate(items, start=1):
        fn = "Y%02d.png" % i
        c.save(os.path.join(cdir, fn))
        key[fn] = {"所": name, "版": ver}
    json.dump(key, open(os.path.join(out, "blindHD1_key.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("→", out, cdir, "目隠し", len(items))


if __name__ == "__main__":
    main()
