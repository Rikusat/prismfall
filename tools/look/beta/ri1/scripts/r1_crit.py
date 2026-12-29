# -*- coding: utf-8 -*-
"""本作成 1 回目: 批評役に渡す紙を組む（名前を伏せる・新しい 3 つ〔6 枚の組〕と、合格した 4 つと、対照〔まだ線だけの技〕を混ぜる）
  r1_crit.py <出す場所> <役の名> <種> <新しい札の頭> <合格の札の頭> <対照の札の頭> [尾の札の頭]
    札の頭 = 昼は <頭>d・夜は <頭>n（例 r1x_ → cap/r1x_d と cap/r1x_n）。合格した 4 つは cap_vf の下。
  紙 = 1 つの効果につき 3 枚（どの効果も同じ数・同じ大きさ）: <番号>_1.jpg 続くコマ 6 つ（夜）/ _2.jpg 同じ（昼）/ _3.jpg 拡大 4 つ
  鍵 = <出す場所>/_key/<役の名>.txt（役の置き場 <出す場所>/<役の名>/ の外）
"""
import importlib.util
import os
import random
import sys

from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
_s = importlib.util.spec_from_file_location("r1_cap", os.path.join(HERE, "r1_cap.py")); R = importlib.util.module_from_spec(_s); _s.loader.exec_module(R)
_s = importlib.util.spec_from_file_location("vf_cap0", os.path.join(HERE, "vf_cap.py")); V0 = importlib.util.module_from_spec(_s); _s.loader.exec_module(V0)   # 合格した 4 つの場面は元の表から読む（r1_cap の H1〜H4 = 加速の尾 が、回復の弾の H1・H2 を上書きする）
CAP = "D:/xgear_tools/vfx_r1/cap/"
CVF = "D:/xgear_tools/vfx_r1/cap_vf/"
FN = ImageFont.truetype("C:/Windows/Fonts/meiryob.ttc", 17)
W = 560


def times(sc, kind="n"):
    """場面の撮る秒（続くコマ「n 1」は 60 コマ/秒）"""
    ts = (V0 if kind == "p" else R.V).SC[sc][2][0][2]
    if "/" in ts:
        return [float(x) for x in ts.split("/")]
    n, st = ts.split()
    return [i * int(st) / 60.0 for i in range(int(n))]


# 効果: (種類, 役に言う 1 行, 続くコマ〔場面, 番号〔ほかの場面のコマ = (場面, 番号, 効果の秒)〕, 切り取り〕, 拡大〔場面, 番号, 切り取り〕, 時刻の 0〔続くコマの時〕)
LOW = (240, 230, 1680, 1040)
E = {
    "stance": ("n", "「次の一発で相手の守りを崩せる」準備の印（機体に 6 秒 付く・自分にも敵にも出る）", ("S1", [0, 2, 5, 9, 13, 15], LOW), [("S1", 8, (300, 520, 1260, 1060)), ("S2", 8, (740, 360, 1380, 720))], 0),
    "breach": ("n", "守りを崩された機体（当たった瞬間から約 4 秒）", ("K1", [1, 2, 4, 8, 12, 13], (640, 330, 1360, 735)), [("K1", 6, (920, 400, 1400, 670)), ("K4", 7, (480, 540, 1440, 1080))], 1),
    "impact": ("n", "まわり 14 m の敵を押しのける一撃", ("V1", [4, 6, 8, 11, 17, 24], LOW), [("G3", 7, (320, 200, 1600, 920)), ("V1", 9, (320, 300, 1600, 1020))], 3),
    "double": ("n", "「拠点を取る速さが 2 倍」の印（機体に 6 秒 付く）", ("G1", [("V1", 32, 0.48), ("V1", 44, 0.68), ("V1", 56, 0.88), 16, ("V9", 30, 5.57), ("V9", 50, 5.90)], LOW), [("G1", 14, (300, 520, 1260, 1060)), ("G4", 13, (900, 300, 1540, 660))], 0),
    "panel": ("n", "踏むと前へ加速する、床の装置（敵も味方も使える）", ("P8", [1, 2, 4, 6, 9, 11], (240, 270, 1680, 1080)), [("P3", 12, (500, 330, 1460, 870)), ("P8", 12, (280, 480, 1240, 1020))], 0),
    "boost": ("t", "加速している 1.2 秒の光（床の装置を踏んだ機体に付く）", ("P2", [50, 52, 54, 58, 72, 104], (240, 270, 1680, 1080)), [("P2", 58, (400, 540, 1360, 1080)), ("V14", 32, (960, 340, 1600, 700))], 51),
    "wall": ("p", "弾を止める、置く壁", ("W1", [1, 4, 7, 10, 13, 16], (240, 135, 1680, 945)), [("W1", 16, (560, 270, 1200, 630)), ("W5", 5, (640, 290, 1280, 650))], 0),
    "slow": ("p", "中に居る敵が遅くなる場", ("F1", [4, 8, 12, 14, 17, 20], (240, 270, 1680, 1080)), [("F1", 17, (1000, 560, 1640, 920)), ("F1", 13, (60, 330, 700, 690))], 0),
    "over": ("p", "4 秒の強化が掛かっている機体", ("O1", [1, 4, 7, 9, 13, 15], LOW), [("O1", 9, (560, 480, 1360, 930)), ("O2", 9, (700, 380, 1220, 672))], 0),
    "heal": ("p", "味方を回復する弾", ("H1", [1, 4, 6, 9, 12, 15], (480, 180, 1440, 720)), [("H1", 6, (640, 250, 1280, 610)), ("H2", 6, (480, 270, 1440, 810))], 0),
    "jam": ("c", "まわりの敵の技を封じる波", ("B10", [0, 1, 2, 3, 4, 6], LOW), [("B10", 2, (320, 300, 1600, 1020)), ("B11", 3, (320, 300, 1600, 1020))], 0),
    "healf": ("c", "中に居る味方を回復する場", ("B06", [0, 1, 2, 3, 4, 5], LOW), [("B06", 2, (320, 300, 1600, 1020)), ("B08", 3, (480, 270, 1440, 810))], 0),
}


def fold(head, sky):
    """札の頭 → 置き場（「@」が在ればそこへ昼夜の字を入れる・無ければ末尾に足す）"""
    return head.replace("@", sky) if "@" in head else head + sky


def cell(p, crop, w, tx):
    h = round(w * (crop[3] - crop[1]) / (crop[2] - crop[0]))
    im = Image.open(p).convert("RGB")
    if im.size[0] != 1920:
        k = im.size[0] / 1920; crop = tuple(round(v * k) for v in crop)
    im = im.crop(crop).resize((w, h), Image.LANCZOS); d = ImageDraw.Draw(im)
    tw = d.textlength(tx, font=FN); d.rectangle((0, h - 24, tw + 12, h), fill=(0, 0, 0)); d.text((6, h - 24), tx, font=FN, fill=(255, 255, 255))
    return im


def page(cells, cols):
    w, h = cells[0].size; rows = (len(cells) + cols - 1) // cols
    o = Image.new("RGB", (cols * w + (cols - 1) * 4, rows * h + (rows - 1) * 4))
    for i, c in enumerate(cells):
        o.paste(c, ((i % cols) * (w + 4), (i // cols) * (h + 4)))
    return o


def main():
    out, who, seed, new, pas, ctl = sys.argv[1:7]
    tail = sys.argv[7] if len(sys.argv) > 7 else new
    root = {"n": CAP + new, "t": CAP + new, "p": CVF + pas, "c": CAP + ctl}
    keys = list(E); random.Random(int(seed)).shuffle(keys)
    dst = "%s/%s" % (out, who); os.makedirs(dst); os.makedirs(out + "/_key", exist_ok=True)
    K, T = [], []
    for no, k in enumerate(keys, 1):
        kind, desc, (sc, idx, crop), zoom, z0 = E[k]
        for pg, sky, nm in ((1, "n", "夜"), (2, "d", "昼")):
            t = times(sc, kind); cs = []
            for i in idx:
                s1, i1, t1 = i if isinstance(i, tuple) else (sc, i, t[i] - (t[z0] if z0 else 0.0))
                p = "%s/%s_%04d.jpg" % (fold(CAP + tail if s1.startswith("V") and kind in "nt" else root[kind], sky), s1, i1)
                cs.append(cell(p, crop, W, "%s %+.2f 秒" % (nm, t1)))
            page(cs, 3).save("%s/%02d_%d.jpg" % (dst, no, pg), quality=90)
        cs = []
        for zs, zi, zc in zoom:
            for sky, nm in (("n", "夜"), ("d", "昼")):
                r = CAP + tail if zs.startswith("V") else root[kind]
                cs.append(cell("%s/%s_%04d.jpg" % (fold(r, sky), zs, zi), zc, W * 3 // 2, "拡大・" + nm))
        page(cs, 2).save("%s/%02d_3.jpg" % (dst, no), quality=90)
        K.append("%02d = %s（%s）" % (no, k, {"n": "新しい", "t": "新しい", "p": "合格した物", "c": "対照"}[kind])); T.append("%02d … %s" % (no, desc))
    open("%s/_key/%s.txt" % (out, who), "w", encoding="utf-8").write("\n".join(K) + "\n")
    open("%s/list.txt" % dst, "w", encoding="utf-8").write("\n".join(T) + "\n")
    print(who, "紙", len(keys) * 3, "枚"); print("\n".join(T))


main()
