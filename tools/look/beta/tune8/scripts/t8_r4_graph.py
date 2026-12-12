# -*- coding: utf-8 -*-
"""tune8 4 回目: 5 ロールの速さの時間の流れのグラフ（1 枚・読むだけ）。

  py -3 -X utf8 tools/look/beta/tune8/scripts/t8_r4_graph.py <出力.jpg> <アサルトの ue.log> <ディフェンダー> <サポート> <オペレーター> <ジャマー>

  ランは r4_series.txt。線は全部 測った値（0.05 秒ごとの記録の行）。
  左 = (a)(d) 止まった所（牛歩）から Space だけを 12 秒 ／ 中 = (b) W で 5 秒走ってから W + Space ／ 右 = (c) W だけ。
  丸 = 上限（W だけは W の最高速）に着いた時刻。名前と数は線の端に直に書く（重なる名前は上下にずらす）。
  同じ線になるロール（左 = アサルトとサポート・右 = サポートとジャマー）は 1 つの名前にまとめ、上に描いた方の色で書く。
  色 = 3 回目のグラフと同じ 5 色（色の見え方の違いに耐える組である事を道具で確かめた）。数は報告の表にも在る。
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import t8_r4_series as R4  # noqa: E402

SS = 2
PW, LAB = 560, 360          # 1 つの図の幅・右の名前の幅
W, H = 3 * (PW + LAB) + 20, 740
SURF, INK, INK2, GRID = (252, 252, 251), (11, 11, 11), (82, 81, 78), (228, 227, 222)
COL = [(42, 120, 214), (235, 104, 52), (27, 175, 122), (237, 161, 0), (232, 123, 164)]
ROLES = ["アサルト", "ディフェンダー", "サポート", "オペレーター", "ジャマー"]
ORDER = [2, 4, 1, 3, 0]     # 描く順（後ほど上）= アサルトをサポートの上に・ジャマーをサポートの上に
YMAX = 25.0


def main():
    out, logs = sys.argv[1], sys.argv[2:7]
    rs = [R4.analyze(p) for p in logs]
    pre = [[s for s in R4.S.read(p) if s["keys"] == "w" and s["v"]][1] for p in logs]
    im = Image.new("RGB", (W * SS, H * SS), SURF)
    d = ImageDraw.Draw(im)
    F = lambda n: ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", n * SS)
    f_t, f_a, f_l = F(18), F(14), F(15)

    def panel(k, title, tmax, xlab):
        x0 = 10 + k * (PW + LAB)
        px0, px1, py0, py1 = x0 + 56, x0 + PW, 78, H - 130
        d.text((x0 * SS + 4 * SS, 16 * SS), title, fill=INK, font=f_t)
        X = lambda v: (px0 + (px1 - px0) * v / tmax) * SS
        Y = lambda v: (py1 - (py1 - py0) * v / YMAX) * SS
        for g in range(0, int(YMAX) + 1, 5):
            d.line([(px0 * SS, Y(g)), (px1 * SS, Y(g))], fill=GRID, width=SS)
            d.text((px0 * SS - 8 * SS, Y(g)), "%d" % g, fill=INK2, font=f_a, anchor="rm")
        for g in range(0, int(tmax) + 1, 2):
            d.text((X(g), py1 * SS + 12 * SS), "%d" % g, fill=INK2, font=f_a, anchor="mt")
        d.line([(px0 * SS, py1 * SS), (px1 * SS, py1 * SS)], fill=INK2, width=SS)
        d.text(((px0 + px1) / 2 * SS, (py1 + 40) * SS), xlab, fill=INK2, font=f_a, anchor="mt")
        d.text((px0 * SS - 46 * SS, (py0 - 26) * SS), "速さ m/s", fill=INK2, font=f_a)
        return X, Y, px1

    def line(X, Y, pts, col, t0, tmax):
        xy = [(X(t + t0), Y(v)) for (t, v, _a) in pts if 0.0 <= t + t0 <= tmax]
        if len(xy) >= 2:
            d.line(xy, fill=col, width=3 * SS, joint="curve")

    def dot(X, Y, t, v, col):
        if t is None:
            return
        cx, cy = X(t), Y(v)
        d.ellipse([cx - 6 * SS, cy - 6 * SS, cx + 6 * SS, cy + 6 * SS], fill=col, outline=SURF, width=2 * SS)

    def labels(Y, px1, items):
        # items = [(速さ, 色, 文)] → 速さの順に並べ、20 px より近い名前は下へずらす（線の端から引き出し線）
        items = sorted(items, key=lambda it: -it[0])
        ys, last = [], None
        for v, col, txt in items:
            y = Y(v) / SS
            if last is not None and y - last < 20:
                y = last + 20
            ys.append(y)
            last = y
        for (v, col, txt), y in zip(items, ys):
            d.line([(px1 * SS + 4 * SS, Y(v)), (px1 * SS + 18 * SS, y * SS)], fill=col, width=2 * SS)
            d.text((px1 * SS + 22 * SS, y * SS), txt, fill=col, font=f_l, anchor="lm")

    def groups(vals, nd=2):
        # 同じ値（小数 nd 桁）のロールをまとめる。色 = 描く順で後（上に描いた）のロール
        g = {}
        for i in ORDER:
            g.setdefault(round(vals[i], nd), []).append(i)
        return g

    # 左 = (a)(d)
    X, Y, px1 = panel(0, "(a) 止まった所（牛歩）から Space だけ 12 秒", 12.0, "Space を押してからの秒")
    for i in ORDER:
        line(X, Y, rs[i]["a"]["v"], COL[i], 0.0, 12.0)
    for i in ORDER:
        dot(X, Y, rs[i]["a"]["t"], rs[i]["cap"], COL[i])
    items = []
    for key, idx in groups([r["cap"] for r in rs]).items():
        top = idx[-1]
        nm = "・".join(ROLES[i] for i in sorted(idx))
        ts = "・".join("%.2f" % rs[i]["a"]["t"] for i in sorted(idx))
        items.append((rs[top]["cap"], COL[top], "%s %.2f（%s 秒）" % (nm, rs[top]["cap"], ts)))
    labels(Y, px1, items)
    # 中 = (b)
    X, Y, px1 = panel(1, "(b) W で 5 秒走ってから W + Space", 10.0, "W を押してからの秒（縦の線 = Space を押した）")
    d.line([(X(5.0), Y(0)), (X(5.0), Y(YMAX))], fill=INK2, width=1 * SS)
    for i in ORDER:
        line(X, Y, pre[i]["v"], COL[i], 0.0, 5.0)
        line(X, Y, rs[i]["b"]["v"], COL[i], 5.0, 10.0)
    for i in ORDER:
        dot(X, Y, None if rs[i]["b"]["t"] is None else 5.0 + rs[i]["b"]["t"], rs[i]["cap"], COL[i])
    items = []
    for key, idx in groups([r["cap"] for r in rs]).items():
        top = idx[-1]
        nm = "・".join("%s +%.2f" % (ROLES[i], rs[i]["b"]["t"]) for i in sorted(idx))
        items.append((rs[top]["cap"], COL[top], nm + " 秒"))
    labels(Y, px1, items)
    # 右 = (c)
    X, Y, px1 = panel(2, "(c) W だけ（3 回目のまま）", 6.0, "W を押してからの秒")
    for i in ORDER:
        line(X, Y, rs[i]["c"]["v"], COL[i], 0.0, 6.0)
    for i in ORDER:
        dot(X, Y, rs[i]["c"]["t"], rs[i]["c"]["vmax"], COL[i])
    items = []
    for key, idx in groups([r["c"]["vmax"] for r in rs], 1).items():
        top = idx[-1]
        nm = "・".join(ROLES[i] for i in sorted(idx))
        ts = "・".join("%.2f" % rs[i]["c"]["t"] for i in sorted(idx))
        items.append((rs[top]["c"]["vmax"], COL[top], "%s %.2f（%s 秒）" % (nm, rs[top]["c"]["vmax"], ts)))
    labels(Y, px1, items)
    d.text((16 * SS, (H - 44) * SS), "線 = ゲームの記録の行（0.05 秒ごと・ビルド t8_4a）。丸 = 上限（W だけは W の最高速）に着いた時刻。(d) 揺れ = 着いた後〜押して 10 秒の 最大 − 最小 = 5 ロールとも 0.00 m/s。同じ線のロールは 1 つの名前。",
           fill=INK2, font=f_a)
    im = im.resize((W, H), Image.LANCZOS)
    im.save(out, quality=92)
    print("saved", out, W, H)


if __name__ == "__main__":
    main()
