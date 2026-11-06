#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_cc_color.py — CORE CONQUEST のチーム色の候補を、同じ框の中で並べて色距離を出す（C-2 / Ric 裁定 5）。

  py -3 tools/xgear_cc_color.py --log <UE のログ> --shot <スクリーンショット.png> [--out 窓を描いた図.png]

  撮り方: ready --field cc --lookdev --exec-extra "xgear.CCColorRow 2, xgear.CCHud 0"
    出撃点の前に、拡散の台（制圧エリアの床と同じ材）と「見本の灯」（世界の紫・青の候補・赤・中立の冷白）が並ぶ。
    見本の灯はどれも同じ高さ・同じ強さ・同じ台。真下の照度 = コアの灯が制圧エリアの床の真下に落とす量。
    並べている間、台に掛かるほかの灯（自分の拠点の灯・列の外の機体の前照灯）は UE の側で消える。
    UE が各見本の「灯の真下の台の点」と「灯の掛からない台の点（地の色 A0）」が画面のどこに写るかをログに出す
    （[CC-COLOR] 窓 name=… px=…）。この道具はその点のまわりの画素の平均を読む。
  出す数:
    ① 枚から読んだ色（台に落ちた見本の灯の色 = 実際に見える色）の色距離 ΔE76（CIELAB）
    ② 灯の色そのもの（線形 RGB の設定値）の色距離（通常の色覚 + 色覚特性 3 種の模擬）
  🔴 計器の自己検査（docs/56: 在る ≠ 見える）— ① を出す前に、窓が「その灯」を読んでいるかを確かめる。1 つでも外れたら ① は出さない:
      画面の内 / 飽和していない / 地の色（A0）より明るい / 設定値で 0.25 以上 差のある色の成分の大小が枚でも同じ / 窓が灯の中心に在る（縦の走査）
    1 回目の作り（機体の艦尾のすぐ後ろの床を読んだ）は、赤の窓が B > R を読んでいた = 灯ではなく床の照り返しを読んでいた。
  色覚特性の模擬 = Machado, Oliveira, Fernandes 2009 の行列（強度 1.0）。
    🔴 27 個の数は著者のページ（https://www.inf.ufrgs.br/~oliveira/pubs_files/CVD_Simulation/CVD_Simulation.html）と照合した（2026-11-06・全部一致）。
    🔴 行列を線形 RGB に掛けるか sRGB に掛けるかは、そのページに書かれていない = 未照合。ここでは線形 RGB に掛けている。
  🔴 色距離は機械の合否にしない（docs/59 C-70: 色の見分けは人が決める）。数は Ric が部屋で見るときの材料。
"""
from __future__ import annotations

import argparse
import math
import re
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

CVD = {
    "通常": [[1, 0, 0], [0, 1, 0], [0, 0, 1]],
    "1型": [[0.152286, 1.052583, -0.204868], [0.114503, 0.786281, 0.099216], [-0.003882, -0.048116, 1.051998]],
    "2型": [[0.367322, 0.860646, -0.227968], [0.280085, 0.672501, 0.047413], [-0.011820, 0.042940, 0.968881]],
    "3型": [[1.255528, -0.076749, -0.178779], [-0.078411, 0.930809, 0.147602], [0.004733, 0.691367, 0.303900]],
}
LABEL0 = {"R": "赤（相手）", "P": "世界の紫", "N": "中立の冷白", "A0": "地の色（灯なしの台）"}
CH = "RGB"
MIN_OVER_AMBIENT = 2.0     # 見本の窓の明るさ（線形の Y）÷ 地の色 がこれ未満 = 灯を読んでいない
PAIR_GAP = 0.25            # 設定値でこれ以上 差のある成分の組だけ、大小が枚でも同じかを見る
MAX_OFFSET_PX = 10         # 縦の走査でいちばん明るい窓が、ログの点からこれより離れていたら窓がずれている
SCAN_PX = 24


def s2l(c):
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def lum(rgb):
    return 0.2126729 * rgb[0] + 0.7151522 * rgb[1] + 0.0721750 * rgb[2]


def lab(rgb):
    r, g, b = [min(1.0, max(0.0, c)) for c in rgb]
    X = 0.4124564 * r + 0.3575761 * g + 0.1804375 * b
    Y = 0.2126729 * r + 0.7151522 * g + 0.0721750 * b
    Z = 0.0193339 * r + 0.1191920 * g + 0.9503041 * b

    def f(t):
        return t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116

    fx, fy, fz = f(X / 0.95047), f(Y), f(Z / 1.08883)
    return (116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz))


def sim(rgb, M):
    return [sum(M[i][j] * rgb[j] for j in range(3)) for i in range(3)]


def dE(a, b):
    return math.sqrt(sum((a[i] - b[i]) ** 2 for i in range(3)))


def read_win(px, cx, cy, win):
    acc = [0.0, 0.0, 0.0]
    raw = [0, 0, 0]
    n = 0
    for yy in range(cy - win, cy + win + 1):
        for xx in range(cx - win, cx + win + 1):
            p = px[xx, yy]
            for i in range(3):
                acc[i] += s2l(p[i])
                raw[i] += p[i]
            n += 1
    return [v / n for v in acc], [v / n for v in raw]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--log", required=True)
    ap.add_argument("--shot", default="")
    ap.add_argument("--out", default="")
    ap.add_argument("--win", type=int, default=6, help="読む窓の半幅（画素）")
    a = ap.parse_args()
    wins = {}
    labels = dict(LABEL0)
    setup = ""
    with open(a.log, encoding="utf-8", errors="replace") as fh:
        for ln in fh:
            m = re.search(r"\[CC-COLOR\] 窓 name=(\w+) px=(-?[\d.]+),(-?[\d.]+) view=(\d+)x(\d+) on=(\d) rgb=([\d.]+),([\d.]+),([\d.]+)", ln)
            if m:
                wins[m.group(1)] = dict(px=(float(m.group(2)), float(m.group(3))), view=(int(m.group(4)), int(m.group(5))),
                                        on=m.group(6) == "1", rgb=tuple(float(m.group(i)) for i in (7, 8, 9)))
                continue
            if "[CC-COLOR] 色見本を並べた:" in ln:
                setup = ln.split("[CC-COLOR] ", 1)[1].strip()
                for k, name in re.findall(r"\[(\w+)\] ([^(/]+?) \(", setup):
                    labels[k] = "%s%s" % (name.strip(), "（青の候補 %s）" % k[1:] if re.fullmatch(r"B\d+", k) else "")
    if not wins:
        print("🔴 [CC-COLOR] 窓 の行が無い（xgear.CCColorRow 2 で撮る）")
        return 2
    blues = sorted(k for k in wins if re.fullmatch(r"B\d+", k))
    order = [k for k in ["P"] + blues + ["R", "N"] if k in wins]
    L = lambda k: labels.get(k, k)  # noqa: E731
    print("=" * 112)
    print("[CC-COLOR] 標本 %d: %s" % (len(order), " / ".join("%s = %s" % (k, L(k)) for k in order)))
    if setup:
        print("   UE の側の並べ方: " + setup[:400])
    else:
        print("   🔴 「色見本を並べた」の行が無い（古いビルドのログ）")
    seen = {}
    bad = []
    marks = {}
    if a.shot:
        try:
            from PIL import Image
        except Exception as e:  # noqa: BLE001
            print("🔴 PIL が無い（%r）= 枚を読めない" % e)
            return 2
        im = Image.open(a.shot).convert("RGB")
        W, H = im.size
        px = im.load()
        m = a.win + SCAN_PX + 1
        print("-" * 112)
        print("① 枚から読んだ色: %s（%d × %d）・窓 ±%d 画素" % (a.shot.replace("\\", "/").rsplit("/", 1)[-1], W, H, a.win))

        def center(k):
            w = wins[k]
            return int(round(w["px"][0] * W / max(w["view"][0], 1))), int(round(w["px"][1] * H / max(w["view"][1], 1)))

        amb = None
        if "A0" in wins:
            ax, ay = center("A0")
            if wins["A0"]["on"] and m <= ax < W - m and m <= ay < H - m:
                amb, amb_raw = read_win(px, ax, ay, a.win)
                marks["A0"] = (ax, ay)
                print("   地の色 A0（見本の灯が掛からない台）: 画面 %d, %d ｜ 平均 sRGB %.0f, %.0f, %.0f ｜ L* %.1f" % (ax, ay, *amb_raw, lab(amb)[0]))
        if amb is None:
            bad.append("地の色の窓（A0）が無い / 画面の外 = 見本の窓が灯を読んでいるかを比べられない")
        print("   %-26s | 画面の位置 | 平均 sRGB     | 線形 RGB             | L*   | 地の色の何倍 | 灯の中心とのずれ | 灯の色（設定値）| 自己検査" % "標本")
        for k in order:
            w = wins[k]
            cx, cy = center(k)
            if not w["on"] or not (m <= cx < W - m and m <= cy < H - m):
                print("   %-26s | 🔴 画面の外（%d, %d）" % (L(k), cx, cy))
                bad.append("%s: 画面の外" % k)
                continue
            lin, raw = read_win(px, cx, cy, a.win)
            marks[k] = (cx, cy)
            why = []
            if max(raw) >= 250:
                why.append("飽和（%.0f）" % max(raw))
            ratio = (lum(lin) / lum(amb)) if amb and lum(amb) > 0 else float("nan")
            if amb and not (ratio >= MIN_OVER_AMBIENT):
                why.append("地の色の %.2f 倍しか明るくない" % ratio)
            cfg = w["rgb"]
            for i in range(3):
                for j in range(3):
                    if cfg[i] - cfg[j] >= PAIR_GAP and not (lin[i] > lin[j]):
                        why.append("設定は %s > %s なのに枚は %s ≤ %s" % (CH[i], CH[j], CH[i], CH[j]))
            # 縦の走査: いちばん明るい窓はログの点から何画素ずれているか（斜めから見た台の上の灯 = 縦に薄い）
            best, off = -1.0, 0
            for dy in range(-SCAN_PX, SCAN_PX + 1):
                v = lum(read_win(px, cx, cy + dy, a.win)[0])
                if v > best:
                    best, off = v, dy
            if abs(off) > MAX_OFFSET_PX:
                why.append("窓が灯の中心から縦に %+d 画素" % off)
            if why:
                bad.append("%s: %s" % (k, " / ".join(why)))
            else:
                seen[k] = lin
            print("   %-26s | %4d, %-4d | %3.0f, %3.0f, %3.0f | %.3f, %.3f, %.3f  | %4.1f | %6.1f 倍    | %+3d 画素        | %.2f, %.2f, %.2f | %s"
                  % (L(k), cx, cy, raw[0], raw[1], raw[2], lin[0], lin[1], lin[2], lab(lin)[0], ratio, off, *cfg,
                     "✅" if not why else "🔴 " + " / ".join(why)))
        if bad:
            seen = {}
            print("   🔴 計器が灯を読んでいない（%d 件）= 枚からの色距離は出さない:" % len(bad))
            for b in bad:
                print("      - " + b)
        else:
            print("   ✅ 自己検査: %d 標本とも 画面の内・飽和なし・地の色の %.0f 倍以上・色の成分の大小が設定と同じ・窓は灯の中心（±%d 画素の内）"
                  % (len(order), MIN_OVER_AMBIENT, MAX_OFFSET_PX))

    def table(title, cols, modes):
        print("-" * 112)
        print(title)
        pairs = [(b, "R") for b in blues if b in cols and "R" in cols]
        pairs += [(b, "P") for b in blues + ["R"] if b in cols and "P" in cols]
        pairs += [(b, "N") for b in blues if b in cols and "N" in cols]
        print("   %-46s | %s | 最小" % ("組", " | ".join("%-5s" % m for m in modes)))
        for x, y in pairs:
            ds = [dE(lab(sim(cols[x], CVD[m])), lab(sim(cols[y], CVD[m]))) for m in modes]
            print("   %-46s | %s | %5.1f" % ("%s 対 %s" % (L(x), L(y)), " | ".join("%5.1f" % d for d in ds), min(ds)))

    if seen:
        table("① 枚から読んだ色の色距離 ΔE76（色覚特性は枚の色に行列を掛けた模擬）", seen, list(CVD))
    table("② 灯の色の設定値（線形 RGB）の色距離 ΔE76", {k: wins[k]["rgb"] for k in order}, list(CVD))
    print("-" * 112)
    print("   読み方: 青の候補どうしではなく「候補 対 赤」「候補 対 世界の紫」を見る。最小 = 4 つの見え方のうちいちばん近いもの。")
    print("   🔴 合否は付けない（色の見分けは Ric が部屋で決める = RUNBOOK G6）。")
    print("=" * 112)
    if a.out and a.shot and marks:
        from PIL import Image, ImageDraw
        im = Image.open(a.shot).convert("RGB")
        d = ImageDraw.Draw(im)
        for k, (cx, cy) in marks.items():
            d.rectangle((cx - a.win, cy - a.win, cx + a.win, cy + a.win), outline=(255, 255, 255))
            d.text((cx - 8, cy - a.win - 14), k, fill=(255, 255, 255))
        im.save(a.out)
        print("   窓を描いた枚 → %s" % a.out)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
