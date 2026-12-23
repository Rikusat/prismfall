# -*- coding: utf-8 -*-
"""RI1 VFX の磨き込み: 批評役に渡す画を組む（札を伏せる・CRIT_polish.md §2 §4）
  mk_crit6.py ba <出す場所> <前の組> <後の組>            … 自分用: 効果ごとに前と後を上下に並べた画
  mk_crit6.py blind <出す場所> <役の名> <種> <組=名,…>    … 目隠し: 組（今・初稿・陰性）に札 P Q R を振って並べ、鍵は <出す場所>/_key/<役の名>.txt（役の置き場の外）へ
組 = 昼+夜+暗闇+動き の撮りの札を「:」で並べる（無い空は -・同じ空に札がいくつか在る時は「c2d+c1d」= 先に書いた札にその場面が在ればそれを使う）。例 c2d+c1d:c1n:c1k:c1m
紙の名の末尾に「-」を付けた組は、その紙を出さない: 組の頭に「!e_」= その文字で始まる紙を抜く。例 初稿!e_=i1d:i1n:i1k:-
"""
import os
import random
import shutil
import sys

from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
CAP = "C:/xgear_tools/ri1vfx/cap/"
FT = [0.10, 0.20, 0.30, 0.38, 0.45, 0.55, 0.70, 0.85, 1.00, 1.15, 1.25, 1.35, 1.42, 1.50, 1.65, 2.00, 3.00, 5.00, 7.90, 8.05, 8.20, 8.32, 8.45, 8.60]
OT = [0.03, 0.08, 0.12, 0.18, 0.25, 0.35, 0.50, 1.00, 1.70, 2.40, 3.50, 3.95, 4.05, 4.12, 4.20, 4.30, 4.45]
WT = [0.04, 0.08, 0.14, 0.22, 0.34, 0.46, 0.52, 0.58, 0.64, 0.70, 0.76, 0.82, 0.90, 1.00, 1.20, 1.60, 2.60]
W5 = [0.00, 0.03, 0.05, 0.07, 0.10, 0.13, 0.17, 0.22, 0.30, 0.40, 0.55, 0.75, 1.00, 1.60, 3.30, 3.42, 3.46, 3.50, 3.55, 3.62, 3.72, 3.86, 4.05, 4.30, 4.60]
H1 = [0.20, 0.42, 0.50, 0.55, 0.62, 0.70, 0.80, 0.90, 1.00, 1.10, 1.18, 1.25, 1.30, 1.36, 1.42, 1.50, 1.60, 1.75, 1.95, 2.20, 2.45]
H2 = [0.42, 0.55, 0.70, 0.85, 1.00, 1.10, 1.18, 1.25, 1.30, 1.36, 1.42, 1.50, 1.60, 1.75, 1.95, 2.20, 2.45]
T = dict(F1=FT, F2=FT, F3=[0.45, 1.42, 1.65, 5.00], O1=OT, O2=OT, O4=[0.25, 2.00, 3.50], W1=WT, W2=[0.10, 0.40, 0.90, 2.40, 4.00], W5=W5, W8=[2.98 + i / 30 for i in range(40)], H1=H1, H2=H2,
         F7=[2.4 + 8 / 60 * i for i in range(36)], O7=[9 / 60 * i for i in range(30)])
N = {"d": 0, "n": 1, "k": 2, "m": 3}
SKYN = dict(d="昼", n="夜", k="終盤の暗闇", m="昼・走行中")
FU = (0, 0, 1920, 1080)
# (効果, 紙の名, 列, 升の幅, [(空, 場面, コマの番号, 切り取り)…])
G = {
    "1_field": [
        ("a_足元", 3, 800, [("d", "F1", i, FU) for i in (4, 7, 11, 12, 13, 14, 17, 19, 21)]),
        ("b_16m先", 3, 800, [("d", "F2", i, FU) for i in (7, 12, 14, 17, 20, 22)]),
        ("c_夜と暗闇", 3, 800, [("n", "F1", 12, FU), ("n", "F1", 17, FU), ("n", "F2", 17, FU), ("k", "F1", 12, FU), ("k", "F1", 17, FU), ("k", "F2", 17, FU)]),
        ("d_拡大", 2, 1200, [("d", "F1", 17, (1000, 560, 1640, 920)), ("d", "F1", 17, (60, 330, 700, 690)), ("d", "F2", 17, (330, 330, 970, 690)), ("d", "F2", 12, (640, 330, 1280, 690))]),
        ("e_走りながら", 3, 800, [("m", "F7", i, FU) for i in (2, 6, 10, 14, 18, 22, 26, 30, 34)]),
    ],
    "2_aura": [
        ("a_自機", 3, 800, [("d", "O1", i, FU) for i in (1, 3, 5, 7, 9, 11, 13, 14, 15)]),
        ("b_敵12m", 3, 800, [("d", "O2", i, (480, 270, 1440, 810)) for i in (1, 3, 5, 7, 9, 11, 13, 14, 15)]),
        ("c_夜と暗闇", 3, 800, [("n", "O1", 3, FU), ("n", "O1", 9, FU), ("n", "O2", 9, (480, 270, 1440, 810)), ("k", "O1", 3, FU), ("k", "O1", 9, FU), ("k", "O2", 9, (480, 270, 1440, 810))]),
        ("d_拡大と遠い", 2, 1200, [("d", "O1", 9, (560, 480, 1360, 930)), ("d", "O2", 9, (700, 380, 1220, 672)), ("d", "O1", 4, (560, 480, 1360, 930)), ("d", "O4", 1, (800, 360, 1120, 540))]),
        ("e_走りながら", 3, 800, [("m", "O7", i, FU) for i in (1, 4, 7, 11, 14, 17, 21, 24, 28)]),
    ],
    "3_wall": [
        ("a_立ち上がり", 3, 800, [("d", "W1", i, FU) for i in (0, 2, 4, 6, 8, 10, 12, 14, 16)]),
        ("b_撃たれる_続く姿", 3, 800, [("d", "W8", i, FU) for i in (2, 8, 16, 26, 34)] + [("d", "W2", 3, FU)]),
        ("c_割れる", 3, 800, [("d", "W5", i, (240, 135, 1680, 945)) for i in (0, 1, 3, 5, 7, 9, 10, 12, 13)]),
        ("d_寿命の終わりと夜と暗闇", 3, 800, [("d", "W5", 17, (240, 135, 1680, 945)), ("d", "W5", 20, (240, 135, 1680, 945)), ("d", "W5", 22, (240, 135, 1680, 945)), ("n", "W2", 3, FU), ("k", "W2", 3, FU)]),
        ("e_拡大", 2, 1200, [("d", "W1", 16, (560, 270, 1200, 630)), ("d", "W5", 4, (640, 290, 1280, 650)), ("d", "W5", 7, (640, 290, 1280, 650)), ("d", "W8", 20, (640, 330, 1280, 690))]),
    ],
    "4_heal": [
        ("a_撃つ側", 4, 640, [("d", "H1", i, FU) for i in (0, 1, 2, 4, 6, 9, 10, 12, 14, 15, 17, 19)]),
        ("b_撃つ側の拡大", 4, 640, [("d", "H1", 1, (600, 420, 1320, 825)), ("d", "H1", 2, (600, 360, 1320, 765)), ("d", "H1", 4, (640, 250, 1280, 610)), ("d", "H1", 6, (640, 250, 1280, 610)), ("d", "H1", 9, (640, 250, 1280, 610)), ("d", "H1", 10, (640, 250, 1280, 610)), ("d", "H1", 12, (640, 250, 1280, 610)),
                                 ("d", "H1", 13, (640, 250, 1280, 610)), ("d", "H1", 14, (640, 250, 1280, 610)), ("d", "H1", 15, (640, 250, 1280, 610)), ("d", "H1", 16, (640, 250, 1280, 610)), ("d", "H1", 18, (640, 250, 1280, 610))]),
        ("c_受ける側", 3, 800, [("d", "H2", i, FU) for i in (1, 2, 4, 5, 6, 8, 10, 12, 14)]),
        ("d_夜と暗闇", 4, 640, [("n", "H1", 5, (480, 180, 1440, 720)), ("n", "H1", 13, (480, 180, 1440, 720)), ("n", "H2", 5, FU), ("n", "H2", 9, FU), ("k", "H1", 5, (480, 180, 1440, 720)), ("k", "H1", 13, (480, 180, 1440, 720)), ("k", "H2", 5, FU), ("k", "H2", 9, FU)]),
    ],
}
RAW = {"1_field": [("d", "F1", 17), ("d", "F2", 17)], "2_aura": [("d", "O1", 9), ("d", "O2", 9)], "3_wall": [("d", "W1", 16), ("d", "W5", 6)], "4_heal": [("d", "H1", 9), ("d", "H2", 5)]}
FN = ImageFont.truetype("C:/Windows/Fonts/meiryob.ttc", 20)


def where(caps, sky, sc, i):
    """その空・場面・コマの枚が在る札の道（無ければ None）"""
    for tag in (caps[N[sky]] if N[sky] < len(caps) else "-").split("+"):
        p = "%s%s/%s_%04d.jpg" % (CAP, tag, sc, i)
        if tag != "-" and os.path.exists(p):
            return p
    return None


def cell(caps, sky, sc, i, crop, w):
    p = where(caps, sky, sc, i)
    h = round(w * (crop[3] - crop[1]) / (crop[2] - crop[0]))
    if not p:
        return None, h
    im = Image.open(p).convert("RGB")
    if im.size[0] != 1920:
        k = im.size[0] / 1920; crop = tuple(round(v * k) for v in crop)
    im = im.crop(crop).resize((w, h), Image.LANCZOS)
    d = ImageDraw.Draw(im); s = "%s %.2f 秒" % (SKYN[sky], T[sc][i]); d.rectangle((0, 0, 12 + d.textlength(s, FN), 28), fill=(0, 0, 0)); d.text((6, 1), s, font=FN, fill=(255, 235, 90))
    return im, h


def sheet(caps, spec):
    _, cols, w, cells = spec
    im = [q for q in (cell(caps, *c, w) for c in cells) if q[0]]
    if not im:
        return None
    h = max(q[1] for q in im); S = Image.new("RGB", (cols * w, h * ((len(im) + cols - 1) // cols)), (12, 12, 12))
    for k, (q, _) in enumerate(im):
        S.paste(q, ((k % cols) * w, (k // cols) * h))
    return S


def main():
    if sys.argv[1] == "ba":
        out, a, b = sys.argv[2:5]; os.makedirs(out, exist_ok=True)
        for g, sp in G.items():
            for s in sp:
                A, B = sheet(a.split(":"), s), sheet(b.split(":"), s)
                if A and B:
                    S = Image.new("RGB", (A.size[0], A.size[1] + B.size[1] + 10), (255, 255, 255)); S.paste(A, (0, 0)); S.paste(B, (0, A.size[1] + 10)); S.save("%s/%s_%s.jpg" % (out, g, s[0]), quality=92); print(g, s[0], S.size)
        return
    out, who, seed, sets = sys.argv[2], sys.argv[3], int(sys.argv[4]), sys.argv[5].split(",")
    only = sys.argv[6].split(",") if len(sys.argv) > 6 else list(G)
    kd = "C:/xgear_tools/ri1vfx/dev/key_" + os.path.basename(out)            # 鍵 = 批評役の置き場の外
    d = "%s/%s" % (out, who); os.makedirs(d, exist_ok=False); os.makedirs(kd, exist_ok=True)
    rng = random.Random(seed); key = []
    for g, sp in G.items():
        if g not in only:
            continue
        lab = list("PQR")[:len(sets)]; rng.shuffle(lab)
        for q, l in zip(sets, lab):
            nm, caps = q.split("=")[0], q.split("=")[1].split(":"); key.append("%s %s = %s (%s)" % (g, l, nm, ":".join(caps)))
            skip = tuple(nm.split("!")[1:])
            for s in sp:
                if skip and s[0].startswith(skip):
                    continue
                S = sheet(caps, s)
                if S:
                    S.save("%s/%s_%s_%s.jpg" % (d, g, l, s[0]), quality=93)
            for sky, sc, i in RAW[g]:
                p = where(caps, sky, sc, i)
                if p:
                    shutil.copyfile(p, "%s/%s_%s_全画面_%s_%.2f秒.jpg" % (d, g, l, sc, T[sc][i]))
    open("%s/%s.txt" % (kd, who), "w", encoding="utf-8").write("\n".join(sorted(key)) + "\n"); print(who, len(os.listdir(d)), "枚")


main()
