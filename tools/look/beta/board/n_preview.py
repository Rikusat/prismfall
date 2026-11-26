# -*- coding: utf-8 -*-
"""β 夜（Ric 2026-11-26・docs/80 §13.21）の画を並べる（assets/preview/CC/P12_*）。読むだけ（枚 = C:/xgear_tools/board・data/cc_halo_b.build.json）。
   py -3 -X utf8 tools/look/beta/board/n_preview.py [lantern|map|read|state|all]"""
import glob
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
BD = "C:/xgear_tools/board"
OUT = os.path.join(REPO, "assets", "preview", "CC")
F = ImageFont.truetype(r"C:\Windows\Fonts\meiryo.ttc", 18)
FB = ImageFont.truetype(r"C:\Windows\Fonts\meiryob.ttc", 24)


def fr(run, name, st):
    g = [p for p in glob.glob("%s/%s/frame_*_%s_%s.png" % (BD, run, name, st)) if os.path.basename(p).split("_", 2)[2] == "%s_%s.png" % (name, st)]
    return Image.open(sorted(g)[0]).convert("RGB") if g else Image.new("RGB", (1600, 900), (60, 0, 0))


def grid(out, title, cells, cols, W=640, crop=None):
    H = W * 9 // 16
    rows = (len(cells) + cols - 1) // cols
    sh = Image.new("RGB", (W * cols, 50 + (H + 4) * rows), (16, 16, 22))
    d = ImageDraw.Draw(sh)
    d.text((12, 10), title, font=FB, fill=(240, 240, 250))
    for k, (im, lab) in enumerate(cells):
        if crop:
            w, h = im.size
            im = im.crop((int(crop[0] * w), int(crop[1] * h), int(crop[2] * w), int(crop[3] * h)))
        im = im.resize((W, H), Image.LANCZOS)
        x, y = (k % cols) * W, 50 + (k // cols) * (H + 4)
        sh.paste(im, (x, y))
        tw = d.textlength(lab, font=F)
        d.rectangle((x, y, x + tw + 12, y + 26), fill=(10, 10, 16))
        d.text((x + 6, y + 2), lab, font=F, fill=(250, 250, 255))
    p = os.path.join(OUT, out)
    sh.save(p, quality=86)
    print(p, sh.size, os.path.getsize(p) // 1024, "KB")


def lantern(run="ntime3"):
    cells = []
    for name, lab in (("cbS", "南の道から東の端の柱"), ("cbS2", "南の道から西の端の柱")):
        cells += [(fr("f3_cap5", name, "B"), "%s｜前（朝の版 = 平らにした足の跡の板が見える）" % lab), (fr(run, name, "A"), "%s｜今・夕暮れ（消灯）" % lab),
                  (fr(run, name, "B2"), "%s｜今・4:10（点いた）" % lab), (fr(run, name, "B3"), "%s｜今・夜" % lab)]
    grid("P12_2_lantern_close.jpg", "β ランタン（docs/80 §13.21）: 平らにした梁の足の跡 → 覆い（体の下面の写し）+ ランタン 58 個（珠だけ発光・暗くなり始める頃に点く）", cells, 4, W=700)


def lmap():
    js = json.load(open(os.path.join(REPO, "data", "cc_halo_b.build.json"), encoding="utf-8"))
    inst = js.get("instances") or []
    S, R = 1500, 96.0

    def px(x, y):
        return (S / 2 + x / R * S / 2, S / 2 - y / R * S / 2)
    im = Image.new("RGB", (S, S + 60), (18, 18, 26))
    d = ImageDraw.Draw(im)
    d.text((12, 10), "β ランタンの置き場（上から・北が上）: 橙 = ランタン 58 / 黄の輪 = 実際の点の光 8 / 灰 = 支柱 32 / 細い線 = 梁の輪 r 74.7〜81.3 m", font=FB, fill=(240, 240, 250))
    d = ImageDraw.Draw(im)
    for r_, c_ in ((74.7, (70, 70, 96)), (81.3, (70, 70, 96)), (45.0, (40, 40, 60))):
        a, b = px(-r_, r_), px(r_, -r_)
        d.ellipse((a[0], a[1] + 60, b[0], b[1] + 60), outline=c_, width=2)
    n_l = n_p = 0
    for i in inst:
        x, y = px(i["x"], i["y"])
        y += 60
        if i["key"] == "CC_HALO_PILLAR_01_STR":
            d.rectangle((x - 9, y - 9, x + 9, y + 9), outline=(150, 150, 170), width=2)
            n_p += 1
    for i in inst:
        if i["key"] == "CC_HALO_LANTERN_01":
            # インスタンスの x・y は外接の箱の原点 = 中心に近い（倍率 1.9・ずれは数 cm）
            x, y = px(i["x"], i["y"])
            y += 60
            d.ellipse((x - 6, y - 6, x + 6, y + 6), fill=(255, 150, 50))
            n_l += 1
    for q in js.get("lantern_lights") or []:
        x, y = px(q["x"], q["y"])
        y += 60
        d.ellipse((x - 16, y - 16, x + 16, y + 16), outline=(255, 235, 120), width=3)
    for ang, lab in ((0, "東"), (90, "北"), (180, "西"), (270, "南")):
        x, y = px(90 * math.cos(math.radians(ang)), 90 * math.sin(math.radians(ang)))
        d.text((x - 10, y + 48), lab, font=F, fill=(200, 200, 220))
    p = os.path.join(OUT, "P12_3_lantern_map.jpg")
    im.save(p, quality=88)
    print(p, "ランタン %d・支柱 %d・点の光 %d" % (n_l, n_p, len(js.get("lantern_lights") or [])))


def read(run="nread2"):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import night_read as NR
    D = "%s/%s" % (BD, run)
    st = open(D + "/states.txt", encoding="utf-8").read().split(",")
    idx = {t: ("A" if k == 0 else "B%d" % k) for k, t in enumerate(st)}
    cells = []
    for f_, fl in (("ra", "コアの白い結晶の前"), ("rb", "西の外環"), ("rd", "青の拠点")):
        bg, pl = NR.load(D, f_, idx["D:bg"]), NR.load(D, f_, idx["D:pl"])
        H, W = bg.shape[:2]
        for t, tl in (("D", "夕暮れ"), ("N", "夜"), ("X", "わざと暗い版（陰性対照）")):
            for tag, sl in (("hud", "敵と味方・名札と印"), ("vo", "自機が撃つ")):
                im = Image.fromarray(NR.load(D, f_, idx["%s:%s" % (t, tag)]).astype(np.uint8)).crop((int(W * 0.30), int(H * 0.27), int(W * 0.72), int(H * 0.53)))
                cells.append((im, "%s｜%s｜%s" % (fl, tl, sl)))
    grid("P12_4_readability.jpg", "β 夜の読みやすさ（追いカメラ・前 18 m の敵〔左・赤〕と味方〔右・青〕）: 夕暮れ / 夜 / わざと暗い版", cells, 6, W=466)
    a, b = Image.open("C:/xgear_tools/ui/night_hudD/au_all_m_040.png").convert("RGB"), Image.open("C:/xgear_tools/ui/night_hudN/au_all_m_040.png").convert("RGB")
    grid("P12_5_hud_dusk_night.jpg", "β HUD（ガラスの板 濃さ 0.70）: 夕暮れに固定（左）/ 夜に固定（右）= 別のランの同じ秒（試合の中身は違う）", [(a, "夕暮れ（xgear.CCNightT 0）"), (b, "夜（xgear.CCNightT 300）")], 2, W=1200)


def state(run="nstate1"):
    cells = []
    for name, lab in (("hS", "南の道から"), ("topC", "コアの真上")):
        cells += [(fr(run, name, "B1"), "%s｜夕暮れ・赤が持つ" % lab), (fr(run, name, "B2"), "%s｜夜・赤が持つ（コアを染める灯 × 0.45 = 既定）" % lab),
                  (fr(run, name, "B3"), "%s｜夜・赤・灯を弱めない（対照）" % lab), (fr(run, name, "B4"), "%s｜夜・青が持つ" % lab)]
    grid("P12_6_state_colors.jpg", "β 夜の制圧の色（確認部屋の見本 xgear.CCMarkState）: 夜は周りが暗い = コアを染める灯を 0.45 倍に", cells, 4, W=700)


def leaf(r0="nleaf0", r1="nleaf1"):
    """段 3: 可動橋の葉の一式（葉の桁・床板・軌条）の前と後 = 同じ位置。B1 = 倒れた姿（夕暮れ）/ A = 立った姿 / B2 = 倒れた姿・夜"""
    cells = []
    for name, st, lab in (("lfA", "B1", "葉の上（倒れた姿）"), ("lfR", "B1", "付け根から（倒れた姿）"), ("lfK", "B1", "折れ目から見下ろす"), ("lfP", "B1", "採取台の手前"),
                          ("brC", "B1", "横から（倒れた姿）"), ("brE", "A", "立った姿"), ("lfA", "B2", "葉の上・夜"), ("brTop", "B1", "上から")):
        cells += [(fr(r0, name, st), "%s｜前" % lab), (fr(r1, name, st), "%s｜後" % lab)]
    grid("P12_7_leaf_before_after.jpg", "β 段 3 可動橋の葉の一式: 葉の桁 = 棚の腰壁 368 個・葉の床板 = 床の材・軌条 + 枕の板（前 = 縞の板・黒い角棒・無地の箱）", cells, 4, W=700)


def gap(r0="ntime3", r1="ntime4"):
    """追記（Ric 2026-11-26 22:05）: 途切れ目を繋ぐために足した梁の上の結晶の群れ 8 を消した = Ric が見た枚（arcS の夜・hS の夕暮れ）と同じ位置の前と後"""
    cells = [(fr(r0, "arcS", "B4"), "arcS・夜｜前"), (fr(r1, "arcS", "B4"), "arcS・夜｜後（足した梁の上の結晶 なし）"),
             (fr(r0, "hS", "A"), "hS・夕暮れ｜前"), (fr(r1, "hS", "A"), "hS・夕暮れ｜後")]
    grid("P13_2_gap_crystals_before_after.jpg", "追記: 途切れ目を繋ぐために足した梁の上の結晶（群れ 8・143 本）を消した。元の梁の上の結晶は残した。鉛筆型（道の脇の細い柱）は消していない = 射線と当たりに効く", cells, 2, W=1100)


def times(run="ntime4"):
    """最後のビルドの時刻ごとの同じ場面（xgear.CCNightT 0 / 195 / 230 / 265 / 300 = 序盤 / 3:15 / 3:50 / 4:25 / 終盤と延長）"""
    cells = []
    for name, lab in (("skW", "西の空"), ("hS", "南の道から"), ("arcS", "南の輪の外から")):
        for st, tl in (("A", "序盤（夕暮れ）"), ("B1", "3:15"), ("B2", "3:50"), ("B3", "4:25"), ("B4", "終盤・延長（夜）")):
            cells.append((fr(run, name, st), "%s｜%s" % (lab, tl)))
    grid("P12_8_night_times_final.jpg", "β 夜・最後のビルド（n3_build2）: 時刻ごとの同じ場面（足した梁の上の結晶を消した後・天の川の式を軽くした後）", cells, 5, W=560)


if __name__ == "__main__":
    w = sys.argv[1] if len(sys.argv) > 1 else "all"
    if w in ("lantern", "all"):
        lantern()
    if w in ("map", "all"):
        lmap()
    if w in ("read", "all"):
        read()
    if w in ("state", "all"):
        state()
    if w in ("leaf", "all"):
        leaf()
    if w in ("gap", "all"):
        gap()
    if w in ("times", "all"):
        times()
