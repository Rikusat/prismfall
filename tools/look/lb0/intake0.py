# -*- coding: utf-8 -*-
"""L-B 段 0a: Ric が置いた docs/81 #1〜#7・#13〜#16（11 体）の受け入れの数（測るだけ・書かない・コードを変えない）。

  ① tris・寸法（原本の glb・ノードの変換後）と発注（docs/81 §2 の「寸法 m」「面数の目安」）の比
  ② 設計の箱へ各軸で合わせたときの引き伸ばし（倍率の最大 ÷ 最小）
  ③ 当たりの 3 つの数（cc_part_check と同じ関数）:
       見えない当たり = 当たりの箱の中の点のうち見えの外 / 当たらない見え = 見えの中の点のうち箱の外 / カメラが機体を隠す率
     「箱に一致」の発注（遮蔽 4・胸壁 2・腰壁 2）だけ。橋脚・梁は当たり無し = 引き伸ばしと tris だけ
  置き方 = 原本の水平の長手を箱の長さ L に・短手を厚み T に・上を高さ H に（各軸で箱へ合わせる = cc_slots の既存の作法）
"""
import contextlib
import io
import json
import math
import os
import random
import re
import sys

REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
KIT = os.path.join(REPO, "tools", "c2n", "kit")
sys.path.insert(0, KIT)
sys.path.insert(0, os.path.join(REPO, "tools"))
sys.path.insert(0, os.path.join(REPO, "tools", "c2n", "designer"))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import cc_kit_intake as KI  # noqa: E402
import cc_part_check as PC  # noqa: E402
import export_ue as EU  # noqa: E402
from cc_invisible_check import mesh_tris  # noqa: E402

OUT = os.path.dirname(os.path.abspath(__file__))
NEW = ["CC_COVER_BOX_10A", "CC_COVER_BOX_10B", "CC_COVER_BOX_06A", "CC_COVER_BOX_06B", "CC_AQUEDUCT_PIER_02", "CC_AQUEDUCT_PIER_03",
       "CC_BEAM_03", "CC_PARAPET_01", "CC_PARAPET_02", "CC_WAISTWALL_01", "CC_WAISTWALL_02"]
BOXY = {"CC_COVER_BOX_10A", "CC_COVER_BOX_10B", "CC_COVER_BOX_06A", "CC_COVER_BOX_06B", "CC_PARAPET_01", "CC_PARAPET_02", "CC_WAISTWALL_01", "CC_WAISTWALL_02"}


def order_rows():
    """docs/81 §2 の節 → {鍵: {no, dims(幅, 奥, 高), tris_max, coll}}"""
    txt = io.open(os.path.join(REPO, "docs", "81_CC_Order_Sheet.md"), encoding="utf-8").read()
    rows = {}
    for m in re.finditer(r"### #(\d+) (CC_[A-Z0-9_]+)\.glb\s*\n\s*\n\|[^\n]*\n\|[-:| ]+\n\|([^\n]*)\n", txt):
        c = [x.strip() for x in m.group(3).strip().strip("|").split("|")]
        d = re.match(r"^([\d.]+)\s*×\s*([\d.]+)\s*×\s*([\d.]+)$", c[2])
        t = re.search(r"([\d,]+)", c[3])
        rows[m.group(2)] = {"no": int(m.group(1)), "use": c[0], "dims": tuple(float(v) for v in d.groups()) if d else None,
                            "tris_max": int(t.group(1).replace(",", "")) if t else None, "path": c[4], "coll": c[5]}
    return rows


def load_local(key, meas):
    """原本の glb → 局所の三角形（u = 長手・v = 短手・h = 上・底の中心が原点）と 3 辺"""
    path = None
    for r in KI.registry():
        if r["key"] == key:
            path = r["path"]
    P, T = KI.geometry(*KI.read_glb(path)[:2])
    xs, ys, zs = [p[0] for p in P], [p[1] for p in P], [p[2] for p in P]
    ex, ey, ez = max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)
    cx, cz, y0 = (max(xs) + min(xs)) / 2, (max(zs) + min(zs)) / 2, min(ys)
    long_x = ex >= ez
    L0, T0 = (ex, ez) if long_x else (ez, ex)

    def loc(p):
        u, v = (p[0] - cx, p[2] - cz) if long_x else (p[2] - cz, p[0] - cx)
        return (u, v, p[1] - y0)
    return [(loc(P[a]), loc(P[b]), loc(P[c])) for a, b, c in T], (L0, T0, ey)


def place(tris, ext, sh, uniform=False):
    """局所の三角形を箱 sh（cover の形）へ: 各軸で合わせる（uniform = 長さだけ合わせて一様）"""
    sL, sT, sH = sh["L"] / ext[0], sh["T"] / ext[1], (sh["z1"] - sh["z0"]) / ext[2]
    if uniform:
        sT = sH = sL
    c, s = sh["c"], sh["s"]

    def w(p):
        u, v, h = p[0] * sL, p[1] * sT, p[2] * sH
        return (sh["x"] + u * c + v * s, sh["y"] + u * s - v * c, sh["z0"] + h)
    return [(w(a), w(b), w(c_)) for a, b, c_ in tris], (sL, sT, sH)


def box_shape(L, T, H, x=0.0, y=0.0, z=0.0, yaw=0.0, name="box"):
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    return {"kind": "cover", "name": name, "x": x, "y": y, "c": c, "s": s, "L": L, "T": T, "z0": z, "z1": z + H,
            "foot": [(x + u * c + v * s, y + u * s - v * c) for u, v in ((-L / 2, -T / 2), (L / 2, -T / 2), (L / 2, T / 2), (-L / 2, T / 2))]}


def band_invisible(sh, vis, rng, n, z_lo, z_hi):
    """機体の高さの帯（床 +z_lo〜+z_hi）だけの見えない当たり"""
    ins = PC.Inside(vis, cell=0.5)
    out = 0
    for _ in range(n):
        u, v, z = rng.uniform(-sh["L"] / 2, sh["L"] / 2), rng.uniform(-sh["T"] / 2, sh["T"] / 2), rng.uniform(sh["z0"] + z_lo, sh["z0"] + z_hi)
        p = (sh["x"] + u * sh["c"] + v * sh["s"], sh["y"] + u * sh["s"] - v * sh["c"], z)
        if not ins.test(*p):
            out += 1
    return out / n


def main():
    rng = random.Random(20261111)
    meas = json.load(io.open(os.path.join(OUT, "intake_measure.json"), encoding="utf-8"))
    orders = order_rows()
    with contextlib.redirect_stdout(io.StringIO()):
        B = EU.load_design(os.path.join(REPO, "tools", "c2n", "designer", "design_c2nc.py"))
    R = B.raster(res=1.0)
    collide = sorted({d["mat"] for d in B.decks if d["walk"]} | set(EU.WALK_EXTRA))
    col_tris = []
    for c in collide:
        if B.M.get(c) and B.M[c].I:
            col_tris.extend(mesh_tris(B.M[c]))
    col = PC.Tris(col_tris, cell=4.0)
    covers = PC.cover_shapes(B)
    res = {}
    print("| # | 鍵 | tris（目安）| 原本の 3 辺 長 : 短 : 高（発注の比）| 比のずれ（短 / 高）| 各軸で箱へ = 引き伸ばし | 見えない当たり（全体 / 機体の帯 0.15〜1.0m）| 当たらない見え | カメラが機体を隠す率（標本）| 材・画像 |")
    for key in NEW:
        m, o = meas[key], orders[key]
        tris, ext = load_local(key, m)
        W, D, H = o["dims"]
        L, T = max(W, D), min(W, D)
        if key.startswith("CC_AQUEDUCT_PIER"):
            L, T = W, D
        r_meas = (1.0, ext[1] / ext[0], ext[2] / ext[0])
        r_ord = (1.0, T / L, H / L)
        dev_t, dev_h = r_meas[1] / r_ord[1] - 1.0, r_meas[2] / r_ord[2] - 1.0
        sc = (L / ext[0], T / ext[1], H / ext[2])
        stretch = max(sc) / min(sc)
        row = {"no": o["no"], "tris": m["tris"], "tris_max": o["tris_max"], "ext": ext, "order": (L, T, H), "dev_t": dev_t, "dev_h": dev_h, "stretch": stretch,
               "mats": len(m["mats"]), "imgs": len(m["imgs"]), "size_mb": m["size"] / 1e6, "emis": m["mats"][0].get("emis"), "bottom_tilt": m.get("bottom_tilt")}
        inv = inv_band = over = hide = None
        nsmp = 0
        if key in BOXY:
            sh0 = box_shape(L, T, H)
            vis0, _ = place(tris, ext, sh0)
            inv, over = PC.invisible_and_overhang(sh0, vis0, rng, 6000)
            inv_band = band_invisible(sh0, vis0, rng, 6000, 0.15, 1.0)
            # 一様の倍率（長さだけ合わせる）のときの数も（引き伸ばさない置き方）
            visu, _ = place(tris, ext, sh0, uniform=True)
            inv_u, over_u = PC.invisible_and_overhang(sh0, visu, rng, 6000)
            row.update({"inv_uniform": inv_u, "over_uniform": over_u})
            if key.startswith("CC_COVER_BOX"):
                want = 10.0 if "_10" in key else 6.0
                hs, ns = 0.0, 0
                for sh in [q for q in covers if abs(q["L"] - want) < 0.01]:
                    v, _ = place(tris, ext, sh)
                    h, n = PC.camera_hide(B, R, sh, v, col)
                    hs += h * n
                    ns += n
                hide, nsmp = (hs / max(1, ns)), ns
        row.update({"inv": inv, "inv_band": inv_band, "over": over, "hide": hide, "hide_n": nsmp})
        res[key] = row

        def pc(v, d=2):
            return "—" if v is None else "%.*f%%" % (d, 100.0 * v)
        print("| #%d | %s | %s（≤ %s）%s | %.3f : %.3f : %.3f（1 : %.3f : %.3f）| %+.0f%% / %+.0f%% | ×%.2f | %s / %s%s | %s%s | %s（%d）| 材 %d・画像 %d・%.1fMB・発光 %s |" % (
            o["no"], key, format(m["tris"], ","), format(o["tris_max"], ","), " 🔴" if m["tris"] > o["tris_max"] else "", ext[0], ext[1], ext[2], r_ord[1], r_ord[2],
            100 * dev_t, 100 * dev_h, stretch, pc(inv), pc(inv_band),
            "" if inv is None else "（一様 %s）" % pc(row["inv_uniform"]), pc(over), "" if over is None else "（一様 %s）" % pc(row["over_uniform"]),
            pc(hide), nsmp, row["mats"], row["imgs"], row["size_mb"], "あり" if row["emis"] else "なし"))
    json.dump(res, io.open(os.path.join(OUT, "intake0.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
