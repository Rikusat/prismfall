# -*- coding: utf-8 -*-
"""v126 / C-39 の再評価 — **自機の見え**を画素で測る（A3 脈動 / A4 明るさ）。

なぜ今まで測れなかったか
------------------------
v77〜v80 の 4 版が失敗した。原因は 2 つとも「**窓の中に機体が入っていなかった**」こと:
  ・v78 窓を目視で切り出した → 中身は路面のストライプ・光の軌跡・HUD 文字。機体は **0 画素**
  ・v79 エンジンに射影させたが **アクタ原点**を射影した（描画される幾何ではない）
そして v81 の C-39 で「自機は框に入らない = 自動検証で測れない」と裁定された。

🔴 本ツールの立場
-----------------
**窓を人が決めない。** 2 枚の差分がどこに出たかを**画素に語らせる**。
pt 0 と pt 15 で変わるのは機体の発光だけなので、差分が機体の射影位置に集中していれば
「窓は機体を見ている」が**データ側から**言える。v78 の失敗は、これをやらなかったこと。

使い方:
    py -3 tools/xgear_self_glow.py --a pt00_*.png --b pt15_*.png \
        [--box 0.24,0.745,0.75,1.0] [--thresh 6]
"""
import argparse
import glob
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xgear_practice_light import read_png_rgb   # PNG 読みは 1 箇所に置く（2 実装にしない）

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:  # noqa: BLE001
    pass


def luma_grid(path, gx=16, gy=16):
    """画面を gx×gy の格子に割り、各マスの平均輝度を返す（窓を決めずに全面を見る）。"""
    w, h, nch, px = read_png_rgb(path)
    cells = [[0.0] * gx for _ in range(gy)]
    cnt = [[0] * gx for _ in range(gy)]
    step = 2
    for y in range(0, h, step):
        gyi = min(gy - 1, y * gy // h)
        base = y * w * nch
        for x in range(0, w, step):
            i = base + x * nch
            v = 0.2126 * px[i] + 0.7152 * px[i + 1] + 0.0722 * px[i + 2]
            gxi = min(gx - 1, x * gx // w)
            cells[gyi][gxi] += v
            cnt[gyi][gxi] += 1
    for r in range(gy):
        for c in range(gx):
            if cnt[r][c]:
                cells[r][c] /= cnt[r][c]
    return w, h, cells


def mean_of(files, gx=16, gy=16):
    acc, n, dim = None, 0, (0, 0)
    for f in files:
        w, h, g = luma_grid(f, gx, gy)
        dim = (w, h)
        if acc is None:
            acc = [[0.0] * gx for _ in range(gy)]
        for r in range(gy):
            for c in range(gx):
                acc[r][c] += g[r][c]
        n += 1
    if not n:
        return dim, None, 0
    for r in range(gy):
        for c in range(gx):
            acc[r][c] /= n
    return dim, acc, n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--a", required=True, help="条件 A の実写（glob 可）")
    ap.add_argument("--b", required=True, help="条件 B の実写（glob 可）")
    ap.add_argument("--box", default="", help="機体の射影位置 l,t,r,b（正規化・engine の実測値）")
    ap.add_argument("--thresh", type=float, default=4.0, help="差があったとみなす輝度差")
    ap.add_argument("--hidden", default="",
                    help="🔴 自機のメッシュを消した実写（xgear.SelfMeshHide 1）。"
                         "**機体の画素を定義として求める**ために使う（v78 の型を閉じる）")
    ap.add_argument("--sat", type=float, default=250.0, help="飽和とみなす輝度（0-255）")
    ap.add_argument("--temporal", action="store_true",
                    help="🔴 ラン内の**時間方向のばらつき**で比べる（脈動 = A3 用）。"
                         "ラン間比較はシーンの揺らぎに埋もれるため")
    a = ap.parse_args()

    GX = GY = 16
    fa, fb = sorted(glob.glob(a.a)), sorted(glob.glob(a.b))
    if not fa or not fb:
        print("🔴 実写が見つからない（A %d 枚 / B %d 枚）" % (len(fa), len(fb)))
        return 2
    # ---- 🔴 飽和モード（v127 §1）: 機体の画素を**引き算で定義**する ----
    #   v78 は窓の中の明るい画素を機体だと思い込み、実際は路面のストライプを測っていた。
    #   同じ景色で機体だけを消して引けば、機体の画素は**人の判断なしに**求まる。
    if a.hidden:
        fh = sorted(glob.glob(a.hidden))
        if not fh:
            print("🔴 非表示の実写が見つからない: %s" % a.hidden)
            return 2
        GXS = GYS = 32   # 飽和は細かく見る
        def pix_stats(files):
            """全画素の輝度ヒストグラムと格子平均を返す。"""
            acc = None; hist = [0] * 256; n = 0
            for f in files:
                w, h, nch, px = read_png_rgb(f)
                g = [[0.0] * GXS for _ in range(GYS)]
                cnt = [[0] * GXS for _ in range(GYS)]
                for y in range(0, h, 2):
                    gy = min(GYS - 1, y * GYS // h); base = y * w * nch
                    for x in range(0, w, 2):
                        i = base + x * nch
                        v = 0.2126 * px[i] + 0.7152 * px[i+1] + 0.0722 * px[i+2]
                        hist[min(255, int(v))] += 1
                        gx = min(GXS - 1, x * GXS // w)
                        g[gy][gx] += v; cnt[gy][gx] += 1
                for r in range(GYS):
                    for c in range(GXS):
                        if cnt[r][c]: g[r][c] /= cnt[r][c]
                if acc is None: acc = [[0.0]*GXS for _ in range(GYS)]
                for r in range(GYS):
                    for c in range(GXS): acc[r][c] += g[r][c]
                n += 1
            for r in range(GYS):
                for c in range(GXS): acc[r][c] /= max(1, n)
            return acc, hist, n
        GV, HV, nv = pix_stats(fa)      # 機体あり
        GH, HH, nh = pix_stats(fh)      # 機体なし
        print("[SELFGLOW-SAT] 機体あり **%d 枚** / 機体なし **%d 枚**（%dx%d 格子）"
              % (nv, nh, GXS, GYS))
        # 機体の画素 = 「あり」と「なし」で明るさが増えたマス
        cells = []
        for r in range(GYS):
            for c in range(GXS):
                d = GV[r][c] - GH[r][c]
                if d >= a.thresh:
                    cells.append((d, GV[r][c], (c + 0.5) / GXS, (r + 0.5) / GYS))
        cells.sort(reverse=True)
        print("[SELFGLOW-SAT] 🔴 **機体が明るくしたマス = %d / %d**（引き算で定義）"
              % (len(cells), GXS * GYS))
        if not cells:
            print("🔴 機体を消しても明るさが変わらない = **機体が写っていない**")
            return 2
        ys = [c[3] for c in cells]
        print("[SELFGLOW-SAT]   そのマスの位置: y %.3f〜%.3f（中央 %.3f）"
              % (min(ys), max(ys), sorted(ys)[len(ys)//2]))
        top = cells[:max(1, len(cells)//10)]
        print("[SELFGLOW-SAT]   機体マスの明るさ: 最大 **%.1f** / 上位10%%平均 **%.1f** / 中央 %.1f"
              % (max(c[1] for c in cells), sum(c[1] for c in top)/len(top),
                 sorted(c[1] for c in cells)[len(cells)//2]))
        # 🔴 飽和の判定は**画素の分布**で（格子平均は飽和を薄める）
        satv = sum(HV[int(a.sat):]); sath = sum(HH[int(a.sat):])
        totv = max(1, sum(HV))
        print("[SELFGLOW-SAT] 🔴 **飽和画素（輝度 ≥ %.0f）**: 機体あり **%d**（全体の %.3f%%）"
              " / 機体なし **%d** → **機体による増分 %+d**"
              % (a.sat, satv, 100.0*satv/totv, sath, satv - sath))
        return 0

    # ---- 🔴 時間方向モード（A3 脈動）----
    #   ラン**間**の比較は、PE の移動や光の揺らぎで 1 枚ごとに景色が変わるため
    #   信号が埋もれる（実測: 同条件 pt0↔pt0 でも差 90 マス = pt0↔pt15 の 80 マスと同等）。
    #   脈動は**時間方向の信号**なので、**同じランの中で**コマ間のばらつきを測る。
    if a.temporal:
        def spread(files):
            gs = [luma_grid(f, GX, GY)[2] for f in files]
            out = [[0.0] * GX for _ in range(GY)]
            for r in range(GY):
                for c in range(GX):
                    vals = [g[r][c] for g in gs]
                    out[r][c] = max(vals) - min(vals)
            return out
        SA, SB = spread(fa), spread(fb)
        box = None
        if a.box:
            l, tt, rr, bb = [float(x) for x in a.box.split(",")]
            box = (l, tt, rr, bb)
        ina, inb2 = [], []
        for r in range(GY):
            for c in range(GX):
                ny, nx = (r + 0.5) / GY, (c + 0.5) / GX
                if box and not (box[0] <= nx <= box[2] and box[1] <= ny <= box[3]):
                    continue
                ina.append(SA[r][c]); inb2.append(SB[r][c])
        ina.sort(); inb2.sort()
        med = lambda v: v[len(v) // 2] if v else 0.0
        print("[SELFGLOW] 🔴 **時間方向**（同じラン内のコマ間のばらつき）｜ 機体の射影内 %d マス"
              % len(ina))
        print("   A（%d 枚）ばらつき 中央 **%.2f** ｜ 最大 %.2f" % (len(fa), med(ina), max(ina or [0])))
        print("   B（%d 枚）ばらつき 中央 **%.2f** ｜ 最大 %.2f" % (len(fb), med(inb2), max(inb2 or [0])))
        rat = med(inb2) / max(0.01, med(ina))
        print("   B / A = **%.2fx**" % rat)
        return 0 if rat > 1.0 else 1

    (w, h), GA, na = mean_of(fa, GX, GY)
    _, GB, nb = mean_of(fb, GX, GY)
    print("[SELFGLOW] A **%d 枚** / B **%d 枚** ｜ %dx%d を %dx%d の格子で全面比較"
          % (na, nb, w, h, GX, GY))
    print("[SELFGLOW] 🔴 窓は人が決めない。差がどこに出たかを画素に語らせる")

    # ---- 差分の分布 ----
    diffs = []
    for r in range(GY):
        for c in range(GX):
            d = GB[r][c] - GA[r][c]
            if abs(d) >= a.thresh:
                diffs.append((abs(d), d, r, c))
    diffs.sort(reverse=True)
    print("[SELFGLOW] 輝度差 ≥ %.1f のマス = **%d / %d**" % (a.thresh, len(diffs), GX * GY))
    if not diffs:
        print("🔴 **差が 1 マスも出ていない** = この A/B では見えが変わっていない")
        return 1

    box = None
    if a.box:
        try:
            l, t, rr, bb = [float(x) for x in a.box.split(",")]
            box = (l, t, rr, bb)
        except ValueError:
            box = None

    inb = outb = 0
    print("[SELFGLOW] 差の大きいマス（上位 8）:")
    for i, (ad, d, r, c) in enumerate(diffs[:8]):
        ny, nx = (r + 0.5) / GY, (c + 0.5) / GX
        tag = ""
        if box:
            ins = (box[0] <= nx <= box[2]) and (box[1] <= ny <= box[3])
            tag = " ← **機体の射影内**" if ins else " （機体の外）"
        print("   (x %.2f, y %.2f) 差 **%+.1f**%s" % (nx, ny, d, tag))
    if box:
        for ad, d, r, c in diffs:
            ny, nx = (r + 0.5) / GY, (c + 0.5) / GX
            if (box[0] <= nx <= box[2]) and (box[1] <= ny <= box[3]):
                inb += 1
            else:
                outb += 1
        print("[SELFGLOW] 🔴 差のうち **機体の射影内 %d / 外 %d**（%.0f%% が機体の位置）"
              % (inb, outb, 100.0 * inb / max(1, inb + outb)))
        if inb == 0:
            print("🔴 **機体の位置に差が 1 件も無い** = 窓が機体を見ていない")
            print("   （v78 がこれを見落として「飽和が真因」と結論した）")
            return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
