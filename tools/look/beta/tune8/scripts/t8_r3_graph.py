# -*- coding: utf-8 -*-
"""tune8 3 回目: Space を 25 秒 押し続けた時の速さの時間の流れのグラフ（1 枚・読むだけ）。

  py -3 -X utf8 tools/look/beta/tune8/scripts/t8_r3_graph.py <出力.jpg> <アサルトの ue.log> <ディフェンダー> <サポート> <オペレーター> <ジャマー>

  ランは series6.txt（組 7・6・8 × 周期 2.4・2.0 の Space 25 秒）。線は全部 測った値（0.1 秒ごとの記録の行）。
  左 = アサルト・周期 2.4 秒 × 3 つの組 ／ 中 = アサルト・周期 2.0 秒 × 3 つの組 ／ 右 = 5 ロール・組 7（既定）・周期 2.4 秒。
  印: 丸 = 上限に着いた時刻（数字 = 秒）・下の縦の短い線 = 周期の加速が入った時刻（[CC-PROTO-PULSE] の行）・右の端の名前 = 組（最高速）。
  色 = 色の見え方の違いに耐える組である事を道具で確かめた（3 色・5 色）。名前は線の端に直に書く。数は報告の表にも在る。
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import t8_series as S  # noqa: E402

SS = 2
W, H = 2100, 700
SURF, INK, INK2, GRID = (252, 252, 251), (11, 11, 11), (82, 81, 78), (228, 227, 222)
COL = [(42, 120, 214), (235, 104, 52), (27, 175, 122), (237, 161, 0), (232, 123, 164)]
ROLES = ["アサルト", "ディフェンダー", "サポート", "オペレーター", "ジャマー"]
SETN = {"6": "組 6（100%）", "7": "組 7（90% = 既定）", "8": "組 8（80%）"}


def pick(segs, st, per):
    for s in segs:
        if s["keys"] == "space" and s["set"] == st and s["per"] == per and len(s["v"]) > 100:
            return s
    return None


def main():
    out, logs = sys.argv[1], sys.argv[2:7]
    data = [S.read(p) for p in logs]
    im = Image.new("RGB", (W * SS, H * SS), SURF)
    d = ImageDraw.Draw(im)
    F = lambda n: ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", n * SS)
    f_t, f_a, f_l = F(19), F(14), F(15)

    def panel(x0, x1, title, ymax):
        px0, px1, py0, py1 = x0 + 64, x1 - 190, 74, H - 124
        d.text((x0 * SS + 10 * SS, 14 * SS), title, fill=INK, font=f_t)
        X = lambda v: (px0 + (px1 - px0) * v / 25.0) * SS
        Y = lambda v: (py1 - (py1 - py0) * v / ymax) * SS
        for g in range(0, int(ymax) + 1, 5):
            d.line([(px0 * SS, Y(g)), (px1 * SS, Y(g))], fill=GRID, width=SS)
            d.text((px0 * SS - 8 * SS, Y(g)), "%d" % g, fill=INK2, font=f_a, anchor="rm")
        for g in (0, 5, 10, 15, 20, 25):
            d.text((X(g), py1 * SS + 40 * SS), "%d" % g, fill=INK2, font=f_a, anchor="mt")
        d.line([(px0 * SS, py1 * SS), (px1 * SS, py1 * SS)], fill=INK2, width=SS)
        d.text(((px0 + px1) / 2 * SS, (py1 + 62) * SS), "Space を押してからの秒", fill=INK2, font=f_a, anchor="mt")
        d.text((px0 * SS - 46 * SS, (py0 - 24) * SS), "速さ m/s", fill=INK2, font=f_a)
        return X, Y, py1

    def draw(X, Y, py1, seg, col, name, row, lab_dy=0):
        if not seg:
            return
        r = S.summary(seg)
        pts = [(X(t), Y(v)) for (t, v, _a) in seg["v"] if 0.0 <= t <= 25.0]
        d.line(pts, fill=col, width=2 * SS, joint="curve")
        for t in seg["pulse"]:
            if 0.0 <= t <= 25.0:
                y0 = (py1 + 4 + row * 7) * SS
                d.line([(X(t), y0), (X(t), y0 + 5 * SS)], fill=col, width=2 * SS)
        if r["tcap"] is not None:
            cx, cy, rr = X(r["tcap"]), Y(r["cap"]), 5 * SS
            d.ellipse([cx - rr - 2 * SS, cy - rr - 2 * SS, cx + rr + 2 * SS, cy + rr + 2 * SS], fill=SURF)
            d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=col)
            d.text((cx + 2 * SS, cy - 10 * SS), "%.1f 秒" % r["tcap"], fill=INK, font=f_a, anchor="lb")
        d.text((X(25.0) + 8 * SS, Y(r["cap"]) + lab_dy * SS), "%s %.1f" % (name, r["cap"]), fill=INK, font=f_l, anchor="lm")

    for k, per in enumerate(("2.4", "2.0")):
        X, Y, py1 = panel(k * 700, (k + 1) * 700, "アサルト・周期 %s 秒（3 つの組）" % per, 30.0)
        d.line([(X(0), Y(18.75)), (X(25), Y(18.75))], fill=GRID, width=SS)
        d.text((X(24.8), Y(18.75) + 3 * SS), "W の最高速 18.75", fill=INK2, font=f_a, anchor="rt")
        for i, st in enumerate(("6", "7", "8")):
            draw(X, Y, py1, pick(data[0], st, per), COL[i], SETN[st], i)
    X, Y, py1 = panel(1400, 2100, "5 ロール・組 7（既定）・周期 2.4 秒", 30.0)
    order = sorted(range(5), key=lambda i: -(S.summary(pick(data[i], "7", "2.4"))["cap"] if pick(data[i], "7", "2.4") else 0))
    used = []
    for i in order:
        seg = pick(data[i], "7", "2.4")
        if not seg:
            continue
        cap = S.summary(seg)["cap"]
        dy = 0
        for u in used:
            if abs(u - cap) < 0.9:
                dy = 16
        used.append(cap)
        draw(X, Y, py1, seg, COL[i], ROLES[i], order.index(i), dy)
    d.text((20 * SS, (H - 30) * SS), "線 = 測った速さ（0.1 秒ごとの記録の行）／ 丸と数字 = 上限に着いた時刻 ／ 下の短い縦の線 = 周期の加速が入った時刻 ／ 右の端 = 名前と最高速 m/s", fill=INK2, font=f_a)
    im = im.resize((W, H), Image.LANCZOS)
    im.save(out, quality=93)
    print(out, im.size)
    return 0


if __name__ == "__main__":
    sys.exit(main())
