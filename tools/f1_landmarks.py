# -*- coding: utf-8 -*-
"""f1_landmarks.py — 🔴 v198 §2: F-1（平坦化版）に**残存する尖塔**を census して `data/f1_landmarks.txt` に実数で書く。

  Ric（docs/75 §4.11）: 「F-1 に今も残っている尖塔の上に RELIC を置く」。位置は尖塔メッシュの census から（実数・鏡映ペア）。

  やり方（推測しない・メッシュから数える）:
    ① 平坦化版 glb（走行面 = y 0）を読み、頂点を 0.25m で溶接（Text-to-3D の glb は同じ位置の頂点が重複している =
       index の連結だけでは 1 本の尖塔が 2〜3 片に割れる = v198 で実測）
    ② 走行面より高い面（三角形の最低高さ > --hcut m）だけを残して連結成分を取る。
       🔴 hcut は環の天面（内環の梁の上面 ≈ 19m / 外縁 ≈ 12m）より上に置く（既定 20m）= 壁と繋がった尖塔が壁ごと 1 成分になるのを防ぐ
    ③ 頂点（最高点）の XY が --merge m 以内の成分は同じ尖塔として併合（割れた破片の救済）
    ④ 尖塔 = 頂上の高さ ≥ --min-h m かつ足元の広がり ≤ --max-foot m（壁・環は広がりで外れる）
    ⑤ 鏡映ペア（docs/76 §20.2 の型）: (−x, y) / (x, −y) に --mirror-tol m 以内の尖塔があれば id を書く。無ければ「—」

  座標 = UE の世界座標 [m]（v197 実測: glTF (x, z) → UE (X, Y)・相関 0.924 / 他の 7 写像は 0.37〜0.74）。
  出力 = data/f1_landmarks.txt（id | 種別 | X | Y | 頂上 Z | 根元 Z | 足元の広がり | 鏡映 X | 鏡映 Y | 註）。
  🔴 件数はべた書きしない。読む側（XGearF1GameMode）は行数を数える。

  使い方:
    py -3 tools/f1_landmarks.py [--glb assets/ai_processed/field/field_f1_flat.glb] [--out data/f1_landmarks.txt]
                                [--hcut 20] [--min-h 20] [--max-foot 40] [--merge 8] [--mirror-tol 6] [--drop-id N]
    --drop-id N = 陰性対照（その尖塔を 1 つ除いて書く → 配置数が 1 減ること）
"""
from __future__ import annotations

import argparse
import io
import os
import sys
import time

import numpy as np

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from f1_terrain_census import read_glb, collect, DEF_SCALE  # noqa: E402

DEF_GLB = os.path.join(ROOT, "assets", "ai_processed", "field", "field_f1_flat.glb")
DEF_OUT = os.path.join(ROOT, "data", "f1_landmarks.txt")


def union_find_components(nv, edges):
    parent = np.arange(nv)

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    for a, b in edges:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra
    roots = np.array([find(i) for i in range(nv)])
    return roots


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--glb", default=DEF_GLB)
    ap.add_argument("--out", default=DEF_OUT)
    ap.add_argument("--scale", type=float, default=DEF_SCALE)
    ap.add_argument("--weld", type=float, default=0.25)
    ap.add_argument("--hcut", type=float, default=20.0)
    ap.add_argument("--min-h", type=float, default=20.0)
    ap.add_argument("--max-foot", type=float, default=40.0)
    ap.add_argument("--merge", type=float, default=8.0)
    ap.add_argument("--mirror-tol", type=float, default=6.0)
    ap.add_argument("--rmax", type=float, default=180.0)
    ap.add_argument("--drop-id", type=int, default=0)
    # 🔴 v199 §3: 採用列（CORE CONQUEST の配置 = tools/f1_cc_layout.py の生成物）を登録簿へ写す。57 行は全部残す。
    ap.add_argument("--layout", default=os.path.join(ROOT, "data", "f1_cc_layout.txt"))
    ap.add_argument("--unadopt-id", type=int, default=0, help="陰性対照: その尖塔の採用を 0 にする（行は残す = 57 行のまま → 配置が 1 減ること）")
    a = ap.parse_args()
    layout = {}
    if a.layout and os.path.exists(a.layout):
        with io.open(a.layout, encoding="utf-8") as fh:
            for l in fh:
                l = l.strip()
                if not l or l.startswith("#"):
                    continue
                f = l.split("|")
                if len(f) >= 5 and int(f[0]) != a.unadopt_id:
                    layout[int(f[0])] = (f[1], float(f[2]), float(f[3]), float(f[4]))
    else:
        print("  🔴 配置ファイルが無い: %s → 採用列は全部 0 で書く（置く尖塔なし = 見える状態で止まる）" % a.layout)
    t0 = time.time()
    g, blob = read_glb(a.glb)
    P, F = collect(g, blob)
    S = a.scale
    X = P[:, 0] * S
    Y = P[:, 2] * S
    Z = P[:, 1] * S
    # ① 溶接（位置の量子化で同一頂点を 1 つに）
    q = np.round(np.stack([X, Y, Z], 1) / a.weld).astype(np.int64)
    _, inv = np.unique(q, axis=0, return_inverse=True)
    inv = inv.reshape(-1)
    nw = int(inv.max()) + 1
    WX = np.zeros(nw); WY = np.zeros(nw); WZ = np.zeros(nw); cnt = np.zeros(nw)
    np.add.at(WX, inv, X); np.add.at(WY, inv, Y); np.add.at(WZ, inv, Z); np.add.at(cnt, inv, 1)
    WX /= cnt; WY /= cnt; WZ /= cnt
    Fw = inv[F]
    # ② 走行面より高い面だけ（内側 r ≤ rmax）
    R = np.hypot(WX, WY)
    keep = (WZ[Fw].min(1) > a.hcut) & (R[Fw].max(1) <= a.rmax)
    Fk = Fw[keep]
    print("[F1-LANDMARKS] %s ｜ 頂点 %s → 溶接 %s ｜ 面 %s → 高さ > %.0fm の面 %s"
          % (os.path.relpath(a.glb, ROOT), format(len(P), ","), format(nw, ","), format(len(F), ","), a.hcut, format(len(Fk), ",")))
    edges = np.concatenate([Fk[:, [0, 1]], Fk[:, [1, 2]], Fk[:, [0, 2]]])
    used = np.unique(Fk)
    roots = union_find_components(nw, edges)
    comps = {}
    for v in used:
        comps.setdefault(roots[v], []).append(v)
    items = []
    for rt, vl in comps.items():
        vl = np.array(vl)
        if len(vl) < 12:
            continue
        zi = vl[np.argmax(WZ[vl])]
        items.append(dict(vs=vl, ax=float(WX[zi]), ay=float(WY[zi]), az=float(WZ[zi]),
                          fx=(float(WX[vl].min()), float(WX[vl].max())), fy=(float(WY[vl].min()), float(WY[vl].max()))))
    print("  連結成分（≥12 頂点）: %d" % len(items))
    # ③ 頂上が近い成分を併合
    items.sort(key=lambda it: -it["az"])
    clusters = []
    for it in items:
        for c in clusters:
            if np.hypot(c["ax"] - it["ax"], c["ay"] - it["ay"]) <= a.merge:
                c["vs"] = np.concatenate([c["vs"], it["vs"]])
                c["fx"] = (min(c["fx"][0], it["fx"][0]), max(c["fx"][1], it["fx"][1]))
                c["fy"] = (min(c["fy"][0], it["fy"][0]), max(c["fy"][1], it["fy"][1]))
                break
        else:
            clusters.append(dict(it))
    # ④ 尖塔の条件
    spires = []
    walls = 0
    for c in clusters:
        foot = max(c["fx"][1] - c["fx"][0], c["fy"][1] - c["fy"][0])
        if c["az"] < a.min_h:
            continue
        if foot > a.max_foot:
            walls += 1
            continue
        c["foot"] = foot
        c["base"] = float(WZ[c["vs"]].min())
        spires.append(c)
    spires.sort(key=lambda c: (np.hypot(c["ax"], c["ay"]), np.arctan2(c["ay"], c["ax"])))
    for i, c in enumerate(spires):
        c["id"] = i + 1
    # ⑤ 鏡映ペア
    def nearest(x, y, exclude):
        best = None
        bd = 1e9
        for c in spires:
            if c["id"] == exclude:
                continue
            d = np.hypot(c["ax"] - x, c["ay"] - y)
            if d < bd:
                bd = d
                best = c
        return best, bd
    n_mx = n_my = 0
    for c in spires:
        bx, dx = nearest(-c["ax"], c["ay"], c["id"])
        by, dy = nearest(c["ax"], -c["ay"], c["id"])
        c["mx"] = bx["id"] if (bx and dx <= a.mirror_tol) else 0
        c["my"] = by["id"] if (by and dy <= a.mirror_tol) else 0
        n_mx += 1 if c["mx"] else 0
        n_my += 1 if c["my"] else 0
    print("  クラスタ %d → 尖塔 %d（高さ ≥ %.0fm・足元 ≤ %.0fm）/ 壁・環（広がり > %.0fm）%d ｜ 鏡映ペア X %d / Y %d（許容 %.0fm）"
          % (len(clusters), len(spires), a.min_h, a.max_foot, a.max_foot, walls, n_mx, n_my, a.mirror_tol))
    bands = {}
    for c in spires:
        k = "≥40m" if c["az"] >= 40 else ("30–40m" if c["az"] >= 30 else "20–30m")
        bands[k] = bands.get(k, 0) + 1
    print("  高さ帯: " + " / ".join("%s %d" % kv for kv in sorted(bands.items())))
    rows = [c for c in spires if c["id"] != a.drop_id]
    with io.open(a.out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("# data/f1_landmarks.txt — 🔴 v198 §2: F-1（平坦化版）に残存する尖塔の頂上（tools/f1_landmarks.py が生成・手で書かない）\n")
        fh.write("#   座標 = UE 世界座標 [m]（glTF (x,z) → UE (X,Y) = v197 実測の写像）。走行面 = Z 0。\n")
        fh.write("#   条件: 高さ > %.0fm の面の連結成分（溶接 %.2fm・頂上 %.0fm 以内を併合）/ 頂上 ≥ %.0fm / 足元 ≤ %.0fm。鏡映 = (−X,Y)/(X,−Y) に %.0fm 以内。\n"
                 % (a.hcut, a.weld, a.merge, a.min_h, a.max_foot, a.mirror_tol))
        fh.write("#   🔴 件数はべた書きしない。読む側は行数を数える（xgear.F1Towers）。陰性対照 = --drop-id N で 1 行減らす。\n")
        if a.unadopt_id:
            fh.write("#   ⚠ 陰性対照: id %d の採用を 0 にした（行は残す・配置が 1 減ること）\n" % a.unadopt_id)
        if a.drop_id:
            fh.write("#   ⚠ 陰性対照: id %d を除いて書いた（配置数が 1 減ること）\n" % a.drop_id)
        fh.write("#   🔴 v199 §3: 採用 = CORE CONQUEST の RELIC を置く尖塔（1）/ 置かない（0）。役割 = sub_L/sub_R（サブ拠点）relay_T/B/M（中継）。\n")
        fh.write("#     配置X/Y/Z = 鏡映ペアは対称軸に対して座標差 0・同じ高さ / 単独の塔は自分の頂上（配置ファイル %s / --layout）。読む側は採用行だけを置く。\n"
                 % os.path.relpath(a.layout, ROOT))
        fh.write("# id|種別|X_m|Y_m|頂上Z_m|根元Z_m|足元m|鏡映X|鏡映Y|註|採用|役割|配置X_m|配置Y_m|配置Z_m\n")
        n_adopt = 0
        for c in rows:
            kind = "spire_L" if c["az"] >= 40 else ("spire_M" if c["az"] >= 30 else "spire_S")
            lay = layout.get(c["id"])
            if lay:
                n_adopt += 1
            fh.write("%d|%s|%.1f|%.1f|%.1f|%.1f|%.0f|%s|%s|r=%.0f|%d|%s|%s|%s|%s\n"
                     % (c["id"], kind, c["ax"], c["ay"], c["az"], c["base"], c["foot"],
                        str(c["mx"]) if c["mx"] else "—", str(c["my"]) if c["my"] else "—", np.hypot(c["ax"], c["ay"]),
                        1 if lay else 0, lay[0] if lay else "—", ("%.2f" % lay[1]) if lay else "—", ("%.2f" % lay[2]) if lay else "—",
                        ("%.2f" % lay[3]) if lay else "—"))
        print("  採用列: 配置ファイルの %d 件のうち登録簿に在る %d 件を採用=1 に（残り %d 行は 0）"
              % (len(layout), n_adopt, len(rows) - n_adopt))
    print("  書いた: %s（%d 行 / 所要 %.1fs）" % (os.path.relpath(a.out, ROOT), len(rows), time.time() - t0))
    for c in spires[:60]:
        print("   #%2d %-7s (%7.1f,%7.1f) 頂上 %5.1f 根元 %4.1f 足元 %2.0fm 鏡映 X=%s Y=%s r=%.0f"
              % (c["id"], "spire_L" if c["az"] >= 40 else ("spire_M" if c["az"] >= 30 else "spire_S"),
                 c["ax"], c["ay"], c["az"], c["base"], c["foot"], c["mx"] or "—", c["my"] or "—", np.hypot(c["ax"], c["ay"])))


if __name__ == "__main__":
    main()
