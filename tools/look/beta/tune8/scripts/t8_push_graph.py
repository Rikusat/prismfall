# -*- coding: utf-8 -*-
"""tune8 段 B-4: 速さと押す力（前へ進む加速）の関係のグラフと、Space を押してからの速さのグラフ（読むだけ・PNG を 1 枚書く）。

  py -3 -X utf8 tools/look/beta/tune8/scripts/t8_push_graph.py <出力.jpg> <組 4 の ue.log> <組 3 の ue.log> <組 5 の ue.log>

  線 = ゲームが踏む式（XGearCCMovement.cpp の ProtoBoostFb を写した物）:
      押す力 = 役の加速 × (元 + 伸び × 速さ ÷ 役の最高速) × clamp((上限 − 速さ) ÷ (0.15 × 上限), 0, 1)
  丸 = ゲームの記録の行（[CC-PROTO] 速さ … 押す力 …）= 式を写し間違えていないかの確かめ（丸が線の上に乗る事）。
  灰の点線 = tune7 の既定（組 1）の正味の加速 = 押す力 16 − 抗力（16 ÷ 21.56）× 速さ。
  色 = 3 つの組に 青・橙・緑（色の見え方の違いに耐える組である事を道具で確かめた）。名前は線の端に直に書く（色だけに頼らない）。数は報告の表にも在る。
"""
import io
import re
import sys

from PIL import Image, ImageDraw, ImageFont

SS = 2                                   # 2 倍で描いて縮める（線のぎざぎざを消す）
W, H = 1500, 640
SURF, INK, INK2, GRID = (252, 252, 251), (11, 11, 11), (82, 81, 78), (228, 227, 222)
COL = [(42, 120, 214), (235, 104, 52), (27, 175, 122)]
ACC, VMAX = 15.0, 18.75                  # アサルト（[CC-PROTO] 入 の行の数）
SETS = [("おとなしい（組 4）", 1.0, 0.25, 1.5), ("既定（組 3）", 1.0, 0.50, 1.8), ("強い（組 5）", 1.0, 1.00, 2.2)]
RP = re.compile(r"\[(\d+)\.(\d+)\.(\d+)-(\d+)\.(\d+)\.(\d+):(\d+)\].*\[CC-PROTO\] 速さ ([\-0-9.]+) m/s.*Space (\d).*浮いている (\d).*押す力 ([\-0-9.]+) m/s²")
RS = re.compile(r"\[(\d+)\.(\d+)\.(\d+)-(\d+)\.(\d+)\.(\d+):(\d+)\].*\[CC-ROLE-SCRIPT\] t=[0-9.]+ 試合 ([0-9.]+) 打つ: (.*)")


def push(v, base, gain, capk):
    cap = VMAX * capk
    return ACC * (base + gain * v / VMAX) * max(0.0, min(1.0, (cap - v) / (0.15 * cap)))


def stamp(m):
    return int(m.group(4)) * 3600 + int(m.group(5)) * 60 + int(m.group(6)) + int(m.group(7)) / 1000.0


def read(p):
    pts, curve, t0, seg = [], [], None, None
    for l in io.open(p, encoding="utf-8", errors="replace"):
        m = RS.search(l)
        if m:
            cmd = m.group(9).strip()
            seg = "sp" if cmd.endswith("CCProtoKeys space") and t0 is None else ("x" if seg == "sp" or t0 is not None else None)
            if seg == "sp":
                t0 = stamp(m)
            continue
        m = RP.search(l)
        if not m:
            continue
        v, fl, ps = float(m.group(8)), m.group(10) == "1", float(m.group(11))
        if fl and ps > 0.05:
            pts.append((v, ps))
        if seg == "sp" and t0 is not None:
            curve.append((stamp(m) - t0, v))
    return pts, curve


def main():
    out, logs = sys.argv[1], sys.argv[2:5]
    data = [read(p) for p in logs]
    im = Image.new("RGB", (W * SS, H * SS), SURF)
    d = ImageDraw.Draw(im)
    F = lambda s: ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", s * SS)
    f_t, f_a, f_l = F(19), F(14), F(15)

    def panel(x0, x1, title, xl, yl, xmax, ymax, xt, yt):
        px0, px1, py0, py1 = x0 + 70, x1 - 150, 70, H - 96
        d.text((x0 * SS + 10 * SS, 14 * SS), title, fill=INK, font=f_t)
        X = lambda v: (px0 + (px1 - px0) * v / xmax) * SS
        Y = lambda v: (py1 - (py1 - py0) * v / ymax) * SS
        for g in yt:
            d.line([(px0 * SS, Y(g)), (px1 * SS, Y(g))], fill=GRID, width=SS)
            d.text((px0 * SS - 8 * SS, Y(g)), "%g" % g, fill=INK2, font=f_a, anchor="rm")
        for g in xt:
            d.text((X(g), py1 * SS + 8 * SS), "%g" % g, fill=INK2, font=f_a, anchor="mt")
        d.line([(px0 * SS, py1 * SS), (px1 * SS, py1 * SS)], fill=INK2, width=SS)
        d.text(((px0 + px1) / 2 * SS, (py1 + 34) * SS), xl, fill=INK2, font=f_a, anchor="mt")
        d.text((px0 * SS - 52 * SS, (py0 - 26) * SS), yl, fill=INK2, font=f_a)
        return X, Y

    # ---- 左: 速さ → 押す力 ----
    X, Y = panel(0, 760, "速さと、ブーストの押す力（アサルト）", "その時の速さ m/s", "前へ進む加速 m/s²", 45.0, 47.0, (0, 10, 20, 30, 40), (0, 10, 20, 30, 40))
    ref = [(v / 4.0, 16.0 - (16.0 / 21.56) * v / 4.0) for v in range(0, 87)]
    for i in range(0, len(ref) - 1, 2):
        d.line([(X(ref[i][0]), Y(max(0, ref[i][1]))), (X(ref[i + 1][0]), Y(max(0, ref[i + 1][1])))], fill=INK2, width=2 * SS)
    d.text((X(1.0), Y(2.2)), "点線 = tune7 の既定", fill=INK2, font=f_l, anchor="lb")
    d.line([(X(18.75), Y(0)), (X(18.75), Y(45))], fill=GRID, width=SS)
    d.text((X(18.75) - 4 * SS, Y(45.5)), "W の最高速 18.75", fill=INK2, font=f_a, anchor="rm")
    for k, (nm, base, gain, capk) in enumerate(SETS):
        pts = [(v / 20.0, push(v / 20.0, base, gain, capk)) for v in range(0, int(VMAX * capk * 20) + 1)]
        d.line([(X(a), Y(b)) for a, b in pts], fill=COL[k], width=2 * SS, joint="curve")
        for (v, ps) in data[k][0][::2]:
            r = 5 * SS
            d.ellipse([X(v) - r - 2 * SS, Y(ps) - r - 2 * SS, X(v) + r + 2 * SS, Y(ps) + r + 2 * SS], fill=SURF)
            d.ellipse([X(v) - r, Y(ps) - r, X(v) + r, Y(ps) + r], fill=COL[k])
        pk = max(pts, key=lambda q: q[1])
        d.text((X(pk[0]) + 8 * SS, Y(pk[1]) - 6 * SS), nm, fill=INK, font=f_l, anchor="lb")
        d.text((X(VMAX * capk) + 6 * SS, Y(3.0 + 5.0 * k)), "上限 %.1f" % (VMAX * capk), fill=INK2, font=f_a, anchor="lm")
    # ---- 右: Space を押してからの速さ ----
    X, Y = panel(760, 1500, "Space を押してからの速さ（止まった所から）", "押してからの秒", "速さ m/s", 4.0, 45.0, (0, 1, 2, 3, 4), (0, 10, 20, 30, 40))
    d.line([(X(0), Y(27.19)), (X(4), Y(27.19))], fill=GRID, width=SS)
    d.text((X(0.04), Y(27.19) - 4 * SS), "今の操作のブースト 27.19", fill=INK2, font=f_a, anchor="lb")
    for k, (nm, base, gain, capk) in enumerate(SETS):
        v, t, line = 2.0, 0.0, []
        while t <= 4.0:
            line.append((t, v))
            v += push(v, base, gain, capk) / 120.0
            t += 1.0 / 120.0
        d.line([(X(a), Y(b)) for a, b in line], fill=COL[k], width=2 * SS, joint="curve")
        for (tt, vv) in data[k][1]:
            if 0.0 <= tt <= 4.0:
                r = 5 * SS
                d.ellipse([X(tt) - r - 2 * SS, Y(vv) - r - 2 * SS, X(tt) + r + 2 * SS, Y(vv) + r + 2 * SS], fill=SURF)
                d.ellipse([X(tt) - r, Y(vv) - r, X(tt) + r, Y(vv) + r], fill=COL[k])
        d.text((X(4.0) + 8 * SS, Y(VMAX * capk)), nm, fill=INK, font=f_l, anchor="lm")
    d.text((20 * SS, (H - 26) * SS), "線 = ゲームが踏む式 ／ 丸 = ゲームの記録の行（0.5 秒ごと）／ 今の操作のブーストは 2.4 秒で切れる", fill=INK2, font=f_a)
    im = im.resize((W, H), Image.LANCZOS)
    im.save(out, quality=93)
    print(out, im.size, "丸の数（押す力）", [len(x[0]) for x in data], "（速さ）", [len(x[1]) for x in data])
    return 0


if __name__ == "__main__":
    sys.exit(main())
