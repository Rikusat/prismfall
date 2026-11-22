# -*- coding: utf-8 -*-
"""β: サブ拠点の樹を大きくした後の確かめ（Ric 2026-11-23・docs/78 §5o-3）= 建てた glb（C:/UE/XGear5/Saved/XGearGen/cc_kit/halo_b/SUBTREE_SW_T<段>.glb）を読んで数える。
   ① 高さ（頂 z）とコア（頂 z）との比・冠の半径（中州の半径 26 m・制圧の輪 18 m との比）
   ② 飛行の通り道: OPERATOR の飛ぶ高さ（床 + 12 m）と、その追いカメラの高さ（+ 3 m）の水平の面で、結晶の断面が占める面積と、
      中州の上を真っすぐ横切る道（中心からの横のずれ −18〜+18 m）のうち結晶に当たる割合（樹は当たり無し = 機体は通り抜け、カメラが結晶の中へ入る）
   ③ 機体の高さの見通し: 床 + 0.6〜2.2 m の帯で結晶の断面が台座（r 3.0）の外へ出ていないか（帯の決まりの再確認）
   py -3 -X utf8 tools/look/beta/board/tree_checks.py [--dir <gen_dir>]"""
import json
import os
import struct
import sys

import numpy as np

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
GEN = r"C:\UE\XGear5\Saved\XGearGen\cc_kit\halo_b"
if "--dir" in sys.argv:
    GEN = sys.argv[sys.argv.index("--dir") + 1]
ISLE = (-125.9, -101.9)     # 南西の中州の中心（盤面の座標 m・design_c2p: r 162・方位 219°）
FLOOR_Z = 0.07
FLY_M = 12.0                # XGearCCTuning.h: 飛ぶ高さ


def load(p):
    b = open(p, "rb").read()
    clen = struct.unpack("<I", b[12:16])[0]
    j = json.loads(b[20:20 + clen])
    off = 20 + clen
    blen = struct.unpack("<I", b[off:off + 4])[0]
    bn = b[off + 8:off + 8 + blen]

    def acc(i):
        a = j["accessors"][i]
        bv = j["bufferViews"][a["bufferView"]]
        o = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
        ct = {5123: np.uint16, 5125: np.uint32, 5126: np.float32}[a["componentType"]]
        n = {"SCALAR": 1, "VEC3": 3, "VEC2": 2, "VEC4": 4}[a["type"]]
        st = bv.get("byteStride", 0)
        if st and st != np.dtype(ct).itemsize * n:
            raw = np.frombuffer(bn, np.uint8, a["count"] * st, o).reshape(a["count"], st)[:, :np.dtype(ct).itemsize * n]
            return np.frombuffer(raw.tobytes(), ct).reshape(a["count"], n)
        return np.frombuffer(bn, ct, a["count"] * n, o).reshape(a["count"], n)
    V, F, base = [], [], 0
    for m in j["meshes"]:
        for pr in m["primitives"]:
            v = acc(pr["attributes"]["POSITION"]).astype(np.float64)
            f = acc(pr["indices"]).reshape(-1, 3).astype(np.int64) + base
            V.append(v); F.append(f); base += len(v)
    return np.vstack(V), np.vstack(F)


def components(V, F):
    """溶接した頂点でつながる三角形の集まり = 結晶 1 本"""
    key = np.round(V, 4)
    _u, inv = np.unique(key, axis=0, return_inverse=True)
    inv = inv.reshape(-1)
    parent = np.arange(inv.max() + 1)

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for t in F:
        a, b, c = find(inv[t[0]]), find(inv[t[1]]), find(inv[t[2]])
        parent[b] = a; parent[c] = a
    root = np.array([find(x) for x in inv])
    out = {}
    for ti, t in enumerate(F):
        out.setdefault(root[t[0]], []).append(ti)
    return [np.array(v) for v in out.values()]


def hull2d(P):
    P = sorted(set(map(tuple, np.round(P, 5))))
    if len(P) < 3:
        return np.array(P)

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for p in P:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(P):
        while len(up) >= 2 and cross(up[-2], up[-1], p) <= 0:
            up.pop()
        up.append(p)
    return np.array(lo[:-1] + up[:-1])


def section(Vw, F, comps, z):
    """高さ z の水平の面で切った断面（結晶ごとの凸多角形）"""
    polys = []
    for c in comps:
        pts = []
        for t in F[c]:
            for a, b in ((0, 1), (1, 2), (2, 0)):
                p, q = Vw[t[a]], Vw[t[b]]
                if (p[2] - z) * (q[2] - z) < 0:
                    k = (z - p[2]) / (q[2] - p[2])
                    pts.append((p[0] + k * (q[0] - p[0]), p[1] + k * (q[1] - p[1])))
        if len(pts) >= 3:
            h = hull2d(np.array(pts))
            if len(h) >= 3:
                polys.append(h)
    return polys


def area(h):
    x, y = h[:, 0], h[:, 1]
    return 0.5 * abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))


def main():
    core = os.path.join(GEN, "CORE2.glb")
    core_top = None
    if os.path.exists(core):
        Vc, _ = load(core)
        up = int(np.argmax(Vc.max(0) - np.abs(Vc.min(0)) * 0 if False else [0, 0, 0])) if False else None
        # 上の軸 = 範囲の下端が床（−5.9 付近）で、中心が 0 から外れている軸
        rng = Vc.max(0) - Vc.min(0)
        up = int(np.argmin(np.abs(Vc.min(0) + 5.9)))
        core_top = float(Vc[:, up].max())
    print("コア（結晶 v2）の頂 z = %s m" % ("%.1f" % core_top if core_top is not None else "読めない"))
    print("段 ｜ 頂 z ｜ コアとの比 ｜ 冠の半径 ｜ 中州 26 m との比 ｜ 飛ぶ高さ（z %.0f）の断面の面積・横切る道のうち当たる割合 ｜ 追いカメラの高さ（z %.0f）の同じ ｜ 機体の帯（z 0.7〜2.3）で台座 r 3.0 の外の断面" % (FLOOR_Z + FLY_M, FLOOR_Z + FLY_M + 3.0))
    for tier in (3, 4, 5, 6):
        p = os.path.join(GEN, "SUBTREE_SW_T%d.glb" % tier)
        if not os.path.exists(p):
            print("段 %d: glb が無い（%s）" % (tier, p)); continue
        V, F = load(p)
        # glTF（Y 上）→ 盤面（x 東・y 北・z 上）: 18 の印の検査 = UE (x, −y, z)。書き出しは (x, z, −y)
        Vw = np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1)
        comps = components(Vw, F)
        cx, cy = Vw[:, 0].mean(), Vw[:, 1].mean()
        # 中州の中心 = 樹の軸（柱 = いちばん高い頂点の真下）
        import math
        ax, ay = 162.0 * math.cos(math.radians(219.0)), 162.0 * math.sin(math.radians(219.0))      # 中州の中心 = 台座の中心（design_c2p: isl_r_c 162・isl_ang 219°）。頂点の真下で取ると軸が 0.1 m ずれて帯の検査が外れた
        r = np.hypot(Vw[:, 0] - ax, Vw[:, 1] - ay)
        apex = Vw[:, 2].max()
        row = "T%d ｜ %.1f ｜ %s ｜ %.1f m ｜ %.2f" % (tier, apex, ("%.0f%%" % (100 * apex / core_top)) if core_top else "—", r.max(), r.max() / 26.0)
        for z in (FLOOR_Z + FLY_M, FLOOR_Z + FLY_M + 3.0):
            polys = section(Vw, F, comps, z)
            a = sum(area(h) for h in polys)
            # 横切る道: 軸を通る向き 12 通り × 横のずれ −18〜+18 m（0.25 m 刻み）= 断面の多角形を道の法線へ写した区間の和集合
            hit = []
            for th in np.linspace(0, np.pi, 12, endpoint=False):
                n = np.array([-np.sin(th), np.cos(th)])
                segs = sorted(((h - [ax, ay]) @ n).min() for h in polys)
                segs = [(((h - [ax, ay]) @ n).min(), ((h - [ax, ay]) @ n).max()) for h in polys]
                offs = np.arange(-18.0, 18.0001, 0.25)
                blocked = np.zeros(len(offs), bool)
                for lo, hi in segs:
                    blocked |= (offs >= lo) & (offs <= hi)
                hit.append(blocked.mean())
            row += " ｜ %.1f m²（%d 本）・%.0f%%（向きで %.0f〜%.0f%%）" % (a, len(polys), 100 * np.mean(hit), 100 * min(hit), 100 * max(hit))
        out_r = 0.0
        for z in np.arange(0.7, 2.31, 0.2):
            for h in section(Vw, F, comps, z):
                out_r = max(out_r, float(np.hypot(h[:, 0] - ax, h[:, 1] - ay).max()))
        row += " ｜ 断面の軸からの最大 %.2f m %s" % (out_r, "✅" if out_r <= 3.0 + 0.01 else "🔴 台座の外")
        print(row + "（結晶 %d 本）" % len(comps))


if __name__ == "__main__":
    main()
