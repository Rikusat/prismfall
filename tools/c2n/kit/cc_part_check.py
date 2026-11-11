# -*- coding: utf-8 -*-
"""C-2N-F: 部品ごと（遮蔽・口の柱・ハローの橋脚・外環の門）の 3 つの数を、手続き生成の見え と 資産の見え の両方で（docs/78 §5b 2026-11-11 = 既定を資産へ・合わない部品は名指し）。

  ① 見えない当たり   = 当たりの形の中の点のうち、見えの外にある割合（cc_invisible_check と同じ偶奇の判定）。0% が目標・1% 超は名指し
  ② 当たらない見え   = 見えの形の中の点のうち、当たりの外にある割合（見えが当たりからはみ出す = 機体・カメラが見える物を通る）
  ③ カメラが機体を隠す率 = 走れる面の格子（1m）のうち当たりの足跡から ≤ 8m の点 × 8 向きで、製品のカメラ（アーム 3.0m = 1.5 × 船幅 2.0・注視点 船体の中心 + 0.45m・ピッチ −8°・
        当たりで止まる = 探りの線が当たりの類〔走れる面 + WALK_EXTRA〕に入る手前・探りの半径 0.14m）から機体（中心 床 +0.57m・上面 床 +0.99m・前後 ±1.6m）への線が
        その部品の見えの三角形と交わる割合。手続き生成（PX）と資産（インスタンス + PXA）で別に数える
  当たりの形: 遮蔽 = 設計の箱 / 柱 = 4 角柱（半径 2・z −14〜14・先細り 0.12）/ 門 = 塔 4 + 梁 2 の箱 / 橋脚 = 当たり無し（PIER は当たりでない類 = 機体は触れない・空洞の中）
  引き伸ばし = build.json のインスタンスの倍率（各軸）の最大 ÷ 最小

  py -3 -X utf8 tools/c2n/kit/cc_part_check.py [--samples 3000] [--json out.json]
"""
import argparse
import contextlib
import io
import json
import math
import os
import random
import sys

KIT = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(KIT)))
sys.path.insert(0, KIT)
sys.path.insert(0, os.path.join(REPO, "tools"))
sys.path.insert(0, os.path.join(REPO, "tools", "c2n", "designer"))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import cc_kit_intake as KI  # noqa: E402
from cc_invisible_check import Inside, mesh_tris  # noqa: E402

ARM = 1.5 * 2.0            # XGearCCTuning: CamArmK × max(船幅 2.0, 0.6 × 船長 3.2)
CAM_H = 0.45               # 注視点 = 船体の中心 + 0.45m
CAM_PITCH = -8.0
PROBE = 0.14
HOVER, HULL_H = 0.15, 0.84
NEAR = 8.0
HEADINGS = 8
Z_B, Z_T, TIP = -14.0, 14.0, 0.12 * 28.0
KINDS = ("cover", "pylon", "halo_pier", "rim_gate")
JA = {"cover": "遮蔽", "pylon": "口の柱", "halo_pier": "ハローの橋脚", "rim_gate": "外環の門"}


# ---------------------------------------------------------------- 線分と三角形
class Tris:
    """三角形の集まり（xy の格子で候補を絞る）: 線分との交差・偶奇の判定"""

    def __init__(self, tris, cell=2.0):
        self.t = tris
        self.cell = cell
        self.g = {}
        for k, (a, b, c) in enumerate(tris):
            x0, x1 = min(a[0], b[0], c[0]), max(a[0], b[0], c[0])
            y0, y1 = min(a[1], b[1], c[1]), max(a[1], b[1], c[1])
            for gx in range(int(math.floor(x0 / cell)), int(math.floor(x1 / cell)) + 1):
                for gy in range(int(math.floor(y0 / cell)), int(math.floor(y1 / cell)) + 1):
                    self.g.setdefault((gx, gy), []).append(k)

    def _cells(self, p, q):
        n = max(1, int(math.hypot(q[0] - p[0], q[1] - p[1]) / (0.5 * self.cell)) + 1)
        seen, out = set(), []
        for i in range(n + 1):
            t = i / n
            key = (int(math.floor((p[0] + (q[0] - p[0]) * t) / self.cell)), int(math.floor((p[1] + (q[1] - p[1]) * t) / self.cell)))
            if key not in seen:
                seen.add(key)
                out.extend(self.g.get(key, ()))
        return set(out)

    def hit(self, p, q):
        """線分 p→q の最初の交点の t（0〜1）か None（Möller–Trumbore）"""
        dx, dy, dz = q[0] - p[0], q[1] - p[1], q[2] - p[2]
        best = None
        for k in self._cells(p, q):
            a, b, c = self.t[k]
            e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
            e2 = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
            px_ = dy * e2[2] - dz * e2[1]
            py_ = dz * e2[0] - dx * e2[2]
            pz_ = dx * e2[1] - dy * e2[0]
            det = e1[0] * px_ + e1[1] * py_ + e1[2] * pz_
            if abs(det) < 1e-12:
                continue
            inv = 1.0 / det
            tx, ty, tz = p[0] - a[0], p[1] - a[1], p[2] - a[2]
            u = (tx * px_ + ty * py_ + tz * pz_) * inv
            if u < 0.0 or u > 1.0:
                continue
            qx = ty * e1[2] - tz * e1[1]
            qy = tz * e1[0] - tx * e1[2]
            qz = tx * e1[1] - ty * e1[0]
            v = (dx * qx + dy * qy + dz * qz) * inv
            if v < 0.0 or u + v > 1.0:
                continue
            t = (e2[0] * qx + e2[1] * qy + e2[2] * qz) * inv
            if 1e-6 < t < 1.0 and (best is None or t < best):
                best = t
        return best


# ---------------------------------------------------------------- 当たりの形（解析）
def cover_shapes(B):
    out = []
    for s in [q for q in B.slots if q["kind"] == "cover"]:
        c, sn = math.cos(math.radians(s["yaw"])), math.sin(math.radians(s["yaw"]))
        out.append({"kind": "cover", "name": s["name"], "x": s["x"], "y": s["y"], "c": c, "s": sn, "L": s["L"], "T": s["T"], "z0": s["z"], "z1": s["z"] + s["H"],
                    "foot": [(s["x"] + u * c + v * sn, s["y"] + u * sn - v * c) for u, v in ((-s["L"] / 2, -s["T"] / 2), (s["L"] / 2, -s["T"] / 2), (s["L"] / 2, s["T"] / 2), (-s["L"] / 2, s["T"] / 2))]})
    return out


def pylon_shapes(B):
    out = []
    for s in [q for q in B.slots if q["kind"] == "pylon"]:
        out.append({"kind": "pylon", "name": s["name"], "x": s["x"], "y": s["y"], "r": 2.0, "z0": Z_B, "z1": Z_T,
                    "foot": [(s["x"] + 2.0, s["y"]), (s["x"], s["y"] + 2.0), (s["x"] - 2.0, s["y"]), (s["x"], s["y"] - 2.0)]})
    return out


def gate_shapes():
    out = []
    for sx_ in (-1, 1):
        boxes = [(sx_ * 237.0, 11.5, 8.0, 7.0, -20.0, 24.0), (sx_ * 237.0, -11.5, 8.0, 7.0, -20.0, 24.0), (sx_ * 237.0, 0.0, 8.0, 30.0, 20.0, 24.0)]
        out.append({"kind": "rim_gate", "name": "rim_gate%s" % ("" if sx_ < 0 else "_x"), "x": sx_ * 237.0, "y": 0.0, "boxes": boxes,
                    "foot": [(sx_ * 237.0 - 4.0, -15.0), (sx_ * 237.0 + 4.0, -15.0), (sx_ * 237.0 + 4.0, 15.0), (sx_ * 237.0 - 4.0, 15.0)]})
    return out


def pier_shapes(B):
    out = []
    for s in [q for q in B.slots if q["kind"] == "halo_pier"]:
        c, sn = math.cos(math.radians(s["yaw"])), math.sin(math.radians(s["yaw"]))
        out.append({"kind": "halo_pier", "name": s["name"], "x": s["x"], "y": s["y"], "boxes": None,
                    "foot": [(s["x"] + u * c + v * sn, s["y"] + u * sn - v * c) for u, v in ((-1.5, -1.5), (1.5, -1.5), (1.5, 1.5), (-1.5, 1.5))]})
    return out


def in_shape(sh, x, y, z):
    k = sh["kind"]
    if k == "cover":
        dx, dy = x - sh["x"], y - sh["y"]
        u = dx * sh["c"] + dy * sh["s"]
        v = dx * sh["s"] - dy * sh["c"]
        return abs(u) <= sh["L"] / 2 and abs(v) <= sh["T"] / 2 and sh["z0"] <= z <= sh["z1"]
    if k == "pylon":
        if not (sh["z0"] <= z <= sh["z1"]):
            return False
        rk = 1.0 if z <= sh["z1"] - TIP else (sh["z1"] - z) / TIP
        return abs(x - sh["x"]) + abs(y - sh["y"]) <= sh["r"] * rk
    if k == "rim_gate":
        for (cx, cy, L, T, z0, z1) in sh["boxes"]:
            if abs(x - cx) <= L / 2 and abs(y - cy) <= T / 2 and z0 <= z <= z1:
                return True
        return False
    return False


def sample_shape(sh, rng, n):
    """当たりの形の中の点 n 個（一様）"""
    k = sh["kind"]
    pts = []
    if k == "cover":
        while len(pts) < n:
            u, v, z = rng.uniform(-sh["L"] / 2, sh["L"] / 2), rng.uniform(-sh["T"] / 2, sh["T"] / 2), rng.uniform(sh["z0"], sh["z1"])
            pts.append((sh["x"] + u * sh["c"] + v * sh["s"], sh["y"] + u * sh["s"] - v * sh["c"], z))
    elif k == "pylon":
        while len(pts) < n:
            x, y, z = rng.uniform(-2, 2), rng.uniform(-2, 2), rng.uniform(sh["z0"], sh["z1"])
            if in_shape(sh, sh["x"] + x, sh["y"] + y, z):
                pts.append((sh["x"] + x, sh["y"] + y, z))
    elif k == "rim_gate":
        vols = [L * T * (z1 - z0) for (_cx, _cy, L, T, z0, z1) in sh["boxes"]]
        tot = sum(vols)
        for (cx, cy, L, T, z0, z1), vol in zip(sh["boxes"], vols):
            for _ in range(max(1, int(round(n * vol / tot)))):
                pts.append((cx + rng.uniform(-L / 2, L / 2), cy + rng.uniform(-T / 2, T / 2), rng.uniform(z0, z1)))
    return pts


def shape_volume(sh):
    if sh["kind"] == "cover":
        return sh["L"] * sh["T"] * (sh["z1"] - sh["z0"])
    if sh["kind"] == "pylon":
        return 2.0 * sh["r"] ** 2 * (sh["z1"] - sh["z0"] - TIP) + 2.0 * sh["r"] ** 2 * TIP / 3.0
    if sh["kind"] == "rim_gate":
        return sum(L * T * (z1 - z0) for (_cx, _cy, L, T, z0, z1) in sh["boxes"])
    return 0.0


# ---------------------------------------------------------------- 見えの三角形
def asset_tris(js, kind):
    A = js["assets"]
    cache, out = {}, []
    for i in js["instances"]:
        if i["kind"] != kind:
            continue
        key = i["key"]
        if key not in cache:
            P, T_ = KI.geometry(*KI.read_glb(os.path.join(KI.OUT_SUB, key + "_ai.glb"))[:2])
            cache[key] = (P, T_)
        P, T_ = cache[key]
        c, sn = math.cos(math.radians(i["yaw"])), math.sin(math.radians(i["yaw"]))
        sx, sy, sz = float(i["sx"]), float(i["sy"]), float(i["sz"])

        def to_w(p):
            u, h, v = p[0] * sx, p[1] * sz, p[2] * sy
            return (i["x"] + u * c + v * sn, i["y"] + u * sn - v * c, i["z"] + h)
        for a, b, c_ in T_:
            out.append((to_w(P[a]), to_w(P[b]), to_w(P[c_])))
    _ = A
    return out


def px_tris(B, kind, prefix="PX"):
    out = []
    for cls, m in B.M.items():
        if cls.startswith("%s_%s_" % (prefix, kind.upper())) and m.I:
            out.extend(mesh_tris(m))
    return out


def near_shape(tris, sh, margin):
    xs = [p[0] for p in sh["foot"]]
    ys = [p[1] for p in sh["foot"]]
    x0, x1, y0, y1 = min(xs) - margin, max(xs) + margin, min(ys) - margin, max(ys) + margin
    return [t for t in tris if not (max(p[0] for p in t) < x0 or min(p[0] for p in t) > x1 or max(p[1] for p in t) < y0 or min(p[1] for p in t) > y1)]


# ---------------------------------------------------------------- 数
def invisible_and_overhang(sh, vis, rng, n):
    """① 当たりの中の点の見えの外 / ② 見えの中の点の当たりの外（見えの外形の箱に点を打ち、偶奇で中を選ぶ）"""
    ins = Inside(vis, cell=0.5) if vis else None
    if sh["kind"] == "halo_pier" or shape_volume(sh) <= 0:
        return None, None
    pts = sample_shape(sh, rng, n)
    out = sum(1 for p in pts if not (ins and ins.test(*p)))
    inv = out / max(1, len(pts))
    if not vis:
        return inv, None
    xs = [p[0] for t in vis for p in t]
    ys = [p[1] for t in vis for p in t]
    zs = [p[2] for t in vis for p in t]
    x0, x1, y0, y1, z0, z1 = min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)
    n_in = n_out = 0
    tries = 0
    while n_in < n and tries < 40 * n:
        tries += 1
        p = (rng.uniform(x0, x1), rng.uniform(y0, y1), rng.uniform(z0, z1))
        if not ins.test(*p):
            continue
        n_in += 1
        if not in_shape(sh, *p):
            n_out += 1
    return inv, (n_out / max(1, n_in))


def camera_hide(B, R, sh, vis, col):
    """③ カメラが機体を隠す率（走れる格子 1m・当たりの足跡から ≤ NEAR・8 向き）"""
    if not vis:
        return 0.0, 0
    T = Tris(vis, cell=2.0)
    xs = [p[0] for p in sh["foot"]]
    ys = [p[1] for p in sh["foot"]]
    cx, cy = sum(xs) / 4.0, sum(ys) / 4.0
    rad = max(math.hypot(x - cx, y - cy) for x, y in zip(xs, ys)) + NEAR
    i0, i1 = int((cx - rad - R["x0"]) / R["res"]), int((cx + rad - R["x0"]) / R["res"]) + 1
    j0, j1 = int((cy - rad - R["y0"]) / R["res"]), int((cy + rad - R["y0"]) / R["res"]) + 1
    n = hid = 0
    for j in range(max(0, j0), min(R["ny"], j1 + 1)):
        for i in range(max(0, i0), min(R["nx"], i1 + 1)):
            if R["cnt"][j, i] <= 0:
                continue
            x, y = R["x0"] + (i + 0.5) * R["res"], R["y0"] + (j + 0.5) * R["res"]
            # 足跡（凸の 4 角）からの距離 ≤ NEAR（辺までの距離）
            d = min(_seg_dist(x, y, sh["foot"][k][0], sh["foot"][k][1], sh["foot"][(k + 1) % 4][0], sh["foot"][(k + 1) % 4][1]) for k in range(4))
            # 機体の船幅の半分（1.0m）より近い位置は当たりに阻まれて立てない = 標本にしない（足跡の中も同じ）
            if d > NEAR or d < 1.0 or in_shape(sh, x, y, float(R["top"][j, i]) + 0.5):
                continue
            fz = float(R["top"][j, i])
            zc = fz + HOVER + HULL_H / 2.0
            pivot = (x, y, zc + CAM_H)
            for h in range(HEADINGS):
                ang = 2.0 * math.pi * h / HEADINGS
                dx, dy = math.cos(ang), math.sin(ang)
                targets = [(x, y, zc), (x + dx * 1.6, y + dy * 1.6, fz + HOVER + HULL_H), (x - dx * 1.6, y - dy * 1.6, fz + HOVER + HULL_H), (x, y, fz + HOVER + HULL_H)]
                if any(in_shape(sh, *tg) for tg in targets):
                    continue            # 船体の点が当たりの中 = その向きでは立てない（偽の「隠す」を数えない）
                cp = math.cos(math.radians(CAM_PITCH))
                cam = (x - dx * ARM * cp, y - dy * ARM * cp, pivot[2] + ARM * math.sin(math.radians(-CAM_PITCH)))
                t = col.hit(pivot, cam)
                if t is not None:
                    t = max(0.0, t - PROBE / ARM)
                    cam = (pivot[0] + (cam[0] - pivot[0]) * t, pivot[1] + (cam[1] - pivot[1]) * t, pivot[2] + (cam[2] - pivot[2]) * t)
                n += 1
                if any(T.hit(cam, tg) is not None for tg in targets):
                    hid += 1
    return (hid / max(1, n)), n


def _seg_dist(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    t = 0.0 if L2 < 1e-9 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L2))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--design", default=os.path.join(REPO, "tools", "c2n", "designer", "design_c2nc.py"))
    ap.add_argument("--build-json", default=os.path.join(REPO, "data", "cc_halo_b.build.json"))
    ap.add_argument("--samples", type=int, default=3000)
    ap.add_argument("--json", default="")
    a = ap.parse_args()
    rng = random.Random(20261111)
    import export_ue as EU
    with contextlib.redirect_stdout(io.StringIO()):
        B = EU.load_design(a.design)
    js = json.load(io.open(a.build_json, encoding="utf-8"))
    R = B.raster(res=1.0)
    collide = sorted({d["mat"] for d in B.decks if d["walk"]} | set(EU.WALK_EXTRA))
    col_tris = []
    for c in collide:
        if B.M.get(c) and B.M[c].I:
            col_tris.extend(mesh_tris(B.M[c]))
    col = Tris(col_tris, cell=4.0)
    shapes = cover_shapes(B) + pylon_shapes(B) + pier_shapes(B) + gate_shapes()
    res = {"samples": a.samples, "kinds": {}}
    # 引き伸ばし
    aniso = {}
    for i in js["instances"]:
        if i["kind"] in KINDS:
            s = (float(i["sx"]), float(i["sy"]), float(i["sz"]))
            aniso[i["kind"]] = max(aniso.get(i["kind"], 0.0), max(s) / min(s))
    print("[PART] 当たりの類 = %s ｜ 走れる格子 %d × %d（1m）｜ 部品 %d（遮蔽 %d・柱 %d・橋脚 %d・門 %d）" % (
        ",".join(collide), R["nx"], R["ny"], len(shapes), *[sum(1 for s in shapes if s["kind"] == k) for k in KINDS]))
    for kind in KINDS:
        vis_px = px_tris(B, kind, "PX")
        vis_as = asset_tris(js, kind) + px_tris(B, kind, "PXA")
        rows = {"proc": {"inv": [], "over": [], "hide": [], "n": 0}, "asset": {"inv": [], "over": [], "hide": [], "n": 0}}
        for sh in [q for q in shapes if q["kind"] == kind]:
            vol = shape_volume(sh)
            for mode, vis in (("proc", vis_px), ("asset", vis_as)):
                v = near_shape(vis, sh, 6.0)
                inv, over = invisible_and_overhang(sh, v, rng, a.samples // (4 if kind != "cover" else 1))
                hide, n = camera_hide(B, R, sh, v, col)
                rw = rows[mode]
                if inv is not None:
                    rw["inv"].append((inv, vol))
                if over is not None:
                    rw["over"].append(over)
                rw["hide"].append((hide, n))
                rw["n"] += n
        out = {}
        for mode, rw in rows.items():
            inv = (sum(v * w for v, w in rw["inv"]) / max(1e-9, sum(w for _v, w in rw["inv"]))) if rw["inv"] else None
            inv_max = max((v for v, _w in rw["inv"]), default=None)
            over = (sum(rw["over"]) / len(rw["over"])) if rw["over"] else None
            hide = (sum(h * n for h, n in rw["hide"]) / max(1, rw["n"])) if rw["n"] else None
            out[mode] = {"invisible_pct": None if inv is None else 100.0 * inv, "invisible_max_pct": None if inv_max is None else 100.0 * inv_max,
                         "overhang_pct": None if over is None else 100.0 * over, "hide_pct": None if hide is None else 100.0 * hide, "cam_samples": rw["n"]}
        out["stretch"] = aniso.get(kind)
        out["n"] = sum(1 for s in shapes if s["kind"] == kind)
        res["kinds"][kind] = out

        def f(v, d=2):
            return "—" if v is None else ("%.*f%%" % (d, v))
        print("[PART] %s %d: 引き伸ばし（資産）×%.2f ｜ 見えない当たり 手続き %s（最大 %s）/ 資産 %s（最大 %s）｜ 当たらない見え 手続き %s / 資産 %s ｜ カメラが機体を隠す率 手続き %s / 資産 %s（標本 %d）%s"
              % (JA[kind], out["n"], out["stretch"] or 0.0, f(out["proc"]["invisible_pct"], 3), f(out["proc"]["invisible_max_pct"], 2), f(out["asset"]["invisible_pct"], 2),
                 f(out["asset"]["invisible_max_pct"], 2), f(out["proc"]["overhang_pct"], 1), f(out["asset"]["overhang_pct"], 1), f(out["proc"]["hide_pct"], 2), f(out["asset"]["hide_pct"], 2),
                 out["asset"]["cam_samples"], "（当たり無し = 機体は触れない・空洞の中）" if kind == "halo_pier" else ""))
    if a.json:
        json.dump(res, io.open(a.json, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
