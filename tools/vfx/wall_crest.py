# -*- coding: utf-8 -*-
"""RI1 段 1d: ディフェンダーの壁の新しい形（頂がのこぎりの歯のように波打つ・端ほど低い）= 形の表の真実源。
   網（x2_meshes.crystal_wall3）と、当たりの箱・横の断面（C++ の XGearCCWallCrest.h = このファイルが書き出す）が、同じ表を読む = 見た目と判定が同じ形。

   形の決まり:
     壁 = 横 14 m（−7 〜 +7）・節 5 枚（1 枚 2.8 m）・1 枚に歯 2 つ。谷の高さ N[0..10]・歯の頂 P[0..9]。
     歯 = 直角の山（緩い坂と急な坂が 90 度）= 傾けた箱 1 つでちょうど同じ形になる。緩い坂は端の側。
     いちばん低い所 = 両端の 2.10 m（地上の機体でいちばん背の高い SUPPORT〜DEFENDER の上の面 1.41 m の 1.5 倍）。
   使い方: py -3 -X utf8 tools/vfx/wall_crest.py          … 表と数を出す
           py -3 -X utf8 tools/vfx/wall_crest.py --write  … C++ の見出しを書き出す
"""
import math
import os
import sys

NODES = 5
NODE_W = 2.80
THICK = 1.20
HALF = NODES * NODE_W * 0.5
# 歯 1 つ = (節, 幅 m, 緩い坂の角 度, 緩い坂の側 −1 = 左 / +1 = 右, 右隣の谷の高さ m)。左の端から順に。節ごとの幅の和 = 2.8 m
END_M = 2.10
CELLS = [
    (0, 2.80, 34.0, -1, 3.14),
    (1, 1.74, 37.0, -1, 3.86), (1, 1.06, 33.0, -1, 4.04),
    (2, 1.84, 34.5, -1, 4.32), (2, 0.96, 31.0, 1, 4.06),
    (3, 1.14, 34.0, 1, 3.84), (3, 1.66, 37.0, 1, 3.08),
    (4, 0.90, 31.0, 1, 2.96), (4, 1.90, 36.0, 1, END_M),
]
NOTCH = [(-HALF, END_M)]
for _c in CELLS:
    NOTCH.append((round(NOTCH[-1][0] + _c[1], 6), _c[4]))
TOOTH = [(c[2], c[3]) for c in CELLS]
NC = len(CELLS)


def peaks():
    """歯の頂（横・高さ）= 2 つの谷と、緩い坂の角から決まる（2 つの坂は直角）"""
    out = []
    for k, (deg, side) in enumerate(TOOTH):
        (y0, A), (y1, B) = NOTCH[k], NOTCH[k + 1]
        w = y1 - y0; t = math.tan(math.radians(deg))
        if side > 0:
            A, B = B, A
        u = (B - A + w / t) / (t + 1.0 / t)          # 緩い坂の側の谷から頂まで
        if not 0.05 < u < w - 0.05:
            raise SystemExit("🔴 歯 %d: 形にならない（幅 %.2f・u %.2f）" % (k, w, u))
        out.append((y0 + u if side < 0 else y1 - u, A + u * t))
    return out


def crest():
    """頂の折れ線（左から右へ）: 谷・山・谷・…"""
    pk = peaks(); out = []
    for k in range(NC):
        out.append(NOTCH[k]); out.append(pk[k])
    out.append(NOTCH[NC])
    return out


def height(y):
    c = crest()
    for (a, b) in zip(c, c[1:]):
        if a[0] <= y <= b[0] or (b is c[-1] and y >= b[0]):
            t = (y - a[0]) / max(b[0] - a[0], 1e-9)
            return a[1] + (b[1] - a[1]) * min(max(t, 0.0), 1.0)
    return c[0][1]


def boxes():
    """当たりの箱: (節, 横の中心 m, 高さの中心 m, 半幅 m, 半高 m, 傾き 度〔横→上の向き〕)"""
    pk = peaks(); out = []
    for nd in range(NODES):
        ks = [k for k in range(NC) if CELLS[k][0] == nd]
        ya, yb = NOTCH[ks[0]][0], NOTCH[ks[-1] + 1][0]
        lo = min(NOTCH[k][1] for k in range(ks[0], ks[-1] + 2))
        out.append((nd, (ya + yb) / 2, lo / 2, (yb - ya) / 2, lo / 2, 0.0))              # 胴（節の幅いっぱい・いちばん低い谷まで）
        # 段 = 谷の高さの違いを埋める箱（歯の坂の下に収まる所だけ）
        spans = []
        for k in ks:
            (y0, A), (y1, B) = NOTCH[k], NOTCH[k + 1]; py, P = pk[k]
            hi = max(A, B); base = min(A, B)
            if base > lo + 1e-6:
                spans.append((y0, y1, lo, base))
            if hi - base > 1e-6:
                if B > A:
                    ys = y0 + (py - y0) * (B - A) / (P - A); spans.append((ys, y1, base, B))
                else:
                    ye = y1 - (y1 - py) * (A - B) / (P - B); spans.append((y0, ye, base, A))
        # 同じ高さの帯どうしをつなぐ
        spans.sort(key=lambda s: (s[2], s[3], s[0])); mg = []
        for s in spans:
            if mg and abs(mg[-1][2] - s[2]) < 1e-6 and abs(mg[-1][3] - s[3]) < 1e-6 and abs(mg[-1][1] - s[0]) < 1e-6:
                mg[-1] = (mg[-1][0], s[1], s[2], s[3])
            else:
                mg.append(s)
        for s in mg:
            out.append((nd, (s[0] + s[1]) / 2, (s[2] + s[3]) / 2, (s[1] - s[0]) / 2, (s[3] - s[2]) / 2, 0.0))
        for k in ks:
            (y0, A), (y1, B) = NOTCH[k], NOTCH[k + 1]; py, P = pk[k]
            l1, l2 = math.hypot(py - y0, P - A), math.hypot(y1 - py, P - B)
            out.append((nd, (y0 + y1) / 2, (A + B) / 2, l1 / 2, l2 / 2, math.degrees(math.atan2(P - A, py - y0))))   # 歯 = 傾けた箱（中心 = 2 つの谷の真ん中）
    return out


def inside(y, z):
    """箱のどれかの中か（確かめ用）"""
    for (nd, cy, cz, hy, hz, r) in boxes():
        c, s = math.cos(math.radians(r)), math.sin(math.radians(r))
        dy, dz = y - cy, z - cz
        if abs(dy * c + dz * s) <= hy + 1e-6 and abs(-dy * s + dz * c) <= hz + 1e-6:
            return True
    return False


def check(step=0.02):
    """箱の和と、頂の折れ線の下の形の差（横 × 高さの格子）: 外へはみ出す所・中の隙の最大の深さ"""
    over = hole = n = 0; worst = 0.0
    y = -HALF + step / 2
    while y < HALF:
        h = height(y); z = step / 2
        while z < 5.2:
            i = inside(y, z); t = z <= h; n += 1
            if i and not t:
                over += 1; worst = max(worst, z - h)
            if t and not i:
                hole += 1
            z += step
        y += step
    return over, hole, n, worst


def write_header():
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ue", "cpp_src", "XGear", "XGearCCWallCrest.h")
    c = crest(); b = boxes()
    L = ["// XGearCCWallCrest — ディフェンダーの壁の新しい形の表（RI1 段 1d・xgear.CC5t のビット 128）。",
         "// 🔴 手で直さない: tools/vfx/wall_crest.py --write が書き出す（見えの網 SM_X2_WallN_0〜4 も同じ表から作る = 見た目と判定が同じ形）。",
         "#pragma once", "", "#include \"CoreMinimal.h\"", "", "namespace XGearCCWallCrest", "{",
         "\tconstexpr int32 CrestN = %d;   // 頂の折れ線（左 → 右: 谷・山・谷 …）。横・高さ cm" % len(c),
         "\tconstexpr float CrestY[CrestN] = { " + ", ".join("%.2ff" % (q[0] * 100) for q in c) + " };",
         "\tconstexpr float CrestZ[CrestN] = { " + ", ".join("%.2ff" % (q[1] * 100) for q in c) + " };",
         "\tconstexpr float MinCm = %.2ff;   // いちばん低い所（両端）" % (min(q[1] for q in c) * 100),
         "\tconstexpr float MaxCm = %.2ff;   // いちばん高い歯" % (max(q[1] for q in c) * 100),
         "\tstruct FBox { int32 Node; float Y, Z, Hy, Hz, Roll; };   // 節・横と高さの中心・半幅と半高 cm・傾き 度（横 → 上）",
         "\tconstexpr int32 BoxN = %d;" % len(b),
         "\tconstexpr FBox Box[BoxN] = {"]
    for (nd, cy, cz, hy, hz, r) in b:
        L.append("\t\t{ %d, %.2ff, %.2ff, %.2ff, %.2ff, %.3ff }," % (nd, cy * 100, cz * 100, hy * 100, hz * 100, r))
    L += ["\t};", "}", ""]
    s = "\n".join(L)
    old = open(p, encoding="utf-8").read() if os.path.exists(p) else ""
    if old != s:
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            f.write(s)
    print("書いた: %s（%d 字・%s）" % (os.path.normpath(p), len(s), "替わった" if old != s else "同じ"))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    pk = peaks()
    for k in range(NC):
        (y0, A), (y1, B) = NOTCH[k], NOTCH[k + 1]; py, P = pk[k]
        g, st = math.degrees(math.atan2(P - A, py - y0)), math.degrees(math.atan2(P - B, y1 - py))
        print("歯 %d（節 %d）: 横 %+.2f〜%+.2f・谷 %.2f / %.2f・頂 (%+.2f, %.2f)・坂 左 %.0f° / 右 %.0f°" % (k, CELLS[k][0], y0, y1, A, B, py, P, g, st))
    for i in range(NODES):
        assert abs(sum(c[1] for c in CELLS if c[0] == i) - NODE_W) < 1e-6, "節 %d の幅の和" % i
    b = boxes(); o, h, n, w = check()
    print("箱 %d 個（節ごと %s）・はみ出し %d / %d 升（最大 %.3f m）・中の隙（外へ開かない）%d 升" % (len(b), [sum(1 for q in b if q[0] == i) for i in range(5)], o, n, w, h))
    for i in range(5):
        ks = [k for k in range(NC) if CELLS[k][0] == i]
        print("節 %d: いちばん低い %.2f m・いちばん高い %.2f m" % (i, min(NOTCH[k][1] for k in range(ks[0], ks[-1] + 2)), max(pk[k][1] for k in ks)))
    low = [y / 100 for y in range(-700, 701) if height(y / 100) < 3.37]
    print("高さ 3.37 m（芯の近くを飛ぶ OPERATOR の腹）より低い所: 左 %.2f m・右 %.2f m" % (sum(1 for y in low if y < 0) / 100, sum(1 for y in low if y > 0) / 100))
    if "--write" in sys.argv:
        write_header()
