# -*- coding: utf-8 -*-
"""f1_terrain_census.py — 🔴 v197 §1b: F-1 の地形（field.glb）が**どう出来ているか**を直す前に数える。

  Ric（v196 実走）: 「マップの形は良い（左右上下対称）。中心に近づくにつれ傾斜があり、
  凹凸で引っかかる。完全に坂を無くし、完全に平坦に」

  🔴 推測で直さない（docs/56 §5.21）。先に:
    ① 地形の正体 = **メッシュ資産**（assets/quarantine/field_f1_bozu/field.glb・1 mesh / 1 node /
       tris 1.84M・07_build_field.py が scale 545.5 で置く）。ハイトマップでも手続き生成でもない。
    ② 高さ分布 = 盤面を格子（既定 2m）で標本し、**上向き面の最低高さ**（= 走行面）の
       min / max / 中心からの距離帯ごとの平均（傾斜の形を数で）。
    ③ 凹凸 = 近傍（5×5 セル）の中央値からの外れ（>5cm / >15cm のセル数）。
    ④ 真上マスク（輪郭）と鏡映ペアの差分（docs/76 §20.2 MirrorX/Y の型）= 直す前後で比べる基準値。

  座標: glTF は +Y up。平面 = (x, z) → ここでは (u, v) と呼ぶ。高さ h = y。
        実寸 = raw × S（S = 420 / 0.77 ≈ 545.5 = 07_build_field.py の FIELD_SCALE）。
        ⚠ UE 世界の XY との回転対応はここでは定めない（半径分布と鏡映はどの向きでも同じ量）。

  使い方:
    py -3 tools/f1_terrain_census.py <glb> [--scale 545.45] [--cell 2.0] [--rmax 215]
                                      [--png out.png] [--json out.json] [--label before]
  🔴 原本には一切書き込まない。
"""
from __future__ import annotations

import argparse
import io
import json
import os
import struct
import sys
import time

import numpy as np

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEF_GLB = os.path.join(ROOT, "assets", "quarantine", "field_f1_bozu", "field.glb")
DEF_SCALE = 420.0 / 0.77   # 07_build_field.py FIELD_SCALE と同値（複製だが値の出所を併記）


# ---------------------------------------------------------------- glb I/O（numpy）
def read_glb(path):
    with open(path, "rb") as fh:
        magic, _ver, _tot = struct.unpack("<III", fh.read(12))
        assert magic == 0x46546C67, "not a GLB"
        ln, ct = struct.unpack("<II", fh.read(8))
        assert ct == 0x4E4F534A
        g = json.loads(fh.read(ln).decode("utf-8"))
        blob = b""
        head = fh.read(8)
        if len(head) == 8:
            ln, ct = struct.unpack("<II", head)
            if ct == 0x004E4942:
                blob = fh.read(ln)
    return g, blob


def accessor_np(g, blob, idx):
    acc = g["accessors"][idx]
    bv = g["bufferViews"][acc["bufferView"]]
    base = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
    n = acc["count"]
    ncomp = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[acc["type"]]
    dt = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16,
          5125: np.uint32, 5126: np.float32}[acc["componentType"]]
    stride = bv.get("byteStride") or ncomp * np.dtype(dt).itemsize
    if stride != ncomp * np.dtype(dt).itemsize:
        raise SystemExit("interleaved accessor は未対応（stride %d）" % stride)
    a = np.frombuffer(blob, dtype=dt, count=n * ncomp, offset=base)
    return a.reshape(n, ncomp) if ncomp > 1 else a


def node_matrix(nd):
    if "matrix" in nd:
        m = np.array(nd["matrix"], dtype=np.float64).reshape(4, 4).T
        return m
    t = np.array(nd.get("translation", [0, 0, 0]), dtype=np.float64)
    x, y, z, w = nd.get("rotation", [0, 0, 0, 1])
    s = np.array(nd.get("scale", [1, 1, 1]), dtype=np.float64)
    R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                  [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                  [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
    m = np.eye(4)
    m[:3, :3] = R * s[None, :]
    m[:3, 3] = t
    return m


def collect(g, blob):
    """全ノードを平坦化して (positions N×3, faces M×3) を返す（ワールド = scene 空間）。"""
    P, F = [], []
    off = 0

    def walk(ni, pm):
        nonlocal off
        nd = g["nodes"][ni]
        m = pm @ node_matrix(nd)
        if "mesh" in nd:
            for prim in g["meshes"][nd["mesh"]].get("primitives", []):
                pos = accessor_np(g, blob, prim["attributes"]["POSITION"]).astype(np.float64)
                if "indices" in prim:
                    idx = accessor_np(g, blob, prim["indices"]).astype(np.int64)
                else:
                    idx = np.arange(len(pos), dtype=np.int64)
                posw = pos @ m[:3, :3].T + m[:3, 3]
                P.append(posw)
                F.append(idx.reshape(-1, 3) + off)
                off += len(pos)
        for ch in nd.get("children", []):
            walk(ch, m)

    for n in g["scenes"][g.get("scene", 0)]["nodes"]:
        walk(n, np.eye(4))
    return np.concatenate(P), np.concatenate(F)


# ---------------------------------------------------------------- 解析
def census(P, F, S, cell_m, rmax_m, up_min=0.5):
    """戻り = dict（数値だけ。印字は呼ぶ側）。"""
    t0 = time.time()
    # 実寸 m（glTF +Y up → u=x, v=z, h=y）
    u = P[:, 0] * S
    v = P[:, 2] * S
    h = P[:, 1] * S
    A, B, C = F[:, 0], F[:, 1], F[:, 2]
    e1 = np.stack([u[B] - u[A], h[B] - h[A], v[B] - v[A]], 1)
    e2 = np.stack([u[C] - u[A], h[C] - h[A], v[C] - v[A]], 1)
    n = np.cross(e1, e2)                       # (u, h, v) 空間 → n[:,1] = 上向き成分
    ln = np.linalg.norm(n, axis=1)
    ok = ln > 1e-12
    nup = np.zeros(len(n))
    nup[ok] = n[ok, 1] / ln[ok]
    area = ln * 0.5
    cu = (u[A] + u[B] + u[C]) / 3.0
    cv = (v[A] + v[B] + v[C]) / 3.0
    ch = (h[A] + h[B] + h[C]) / 3.0
    r = np.hypot(cu, cv)

    out = {"tris": int(len(F)), "verts": int(len(P)), "scale": S, "cell_m": cell_m,
           "rmax_m": rmax_m,
           "bbox_m": {"u": [float(u.min()), float(u.max())], "v": [float(v.min()), float(v.max())],
                      "h": [float(h.min()), float(h.max())]}}
    # 支配法線（面積重み・上半球へ折り返し）= 板が傾いて出力されていないか
    nn = n[ok] / ln[ok][:, None]
    flip = nn[:, 1] < 0
    nn[flip] *= -1
    dom = (nn * area[ok][:, None]).sum(0)
    dom /= np.linalg.norm(dom) or 1.0
    out["dominant_normal_tilt_deg"] = float(np.degrees(np.arccos(min(1.0, abs(dom[1])))))

    # ---- 格子（走行面 = 上向き面の最低高さ / 構造物 = 最高高さ）----
    half = rmax_m
    nc = int(np.ceil(2 * half / cell_m))
    iu = np.floor((cu + half) / cell_m).astype(np.int64)
    iv = np.floor((cv + half) / cell_m).astype(np.int64)
    inside = (iu >= 0) & (iu < nc) & (iv >= 0) & (iv < nc) & (r <= rmax_m)
    up = inside & (nup > up_min)
    anyf = inside
    gmin = np.full(nc * nc, np.inf)
    gmax = np.full(nc * nc, -np.inf)
    cnt = np.zeros(nc * nc, dtype=np.int64)
    key = iu * nc + iv
    np.minimum.at(gmin, key[up], ch[up])
    np.maximum.at(gmax, key[up], ch[up])
    np.add.at(cnt, key[anyf], 1)
    gmin = gmin.reshape(nc, nc)
    gmax = gmax.reshape(nc, nc)
    cnt = cnt.reshape(nc, nc)
    has = np.isfinite(gmin)
    out["cells_total"] = int(nc * nc)
    out["cells_with_up_face"] = int(has.sum())
    out["cells_with_any_face"] = int((cnt > 0).sum())
    # 中心からの距離（セル中心）
    cc = (np.arange(nc) + 0.5) * cell_m - half
    CU, CV = np.meshgrid(cc, cc, indexing="ij")
    CR = np.hypot(CU, CV)
    # 🔴 走行面 = **上から落とした光線が最初に当たる上向き面** = セル内の最高高さ
    #   （SnapToGroundTop / 接地トレースと同じ読み）。最低高さを採ると、デッキの下に広がる
    #   下層の構造（bbox h −60m まで）を「地面」と誤認する（初版の実測 = min が −59m）。
    ground = np.where(has, gmax, np.nan)
    ground_lo = np.where(has, gmin, np.nan)

    # ---- 高さ分布（全体 / 距離帯）----
    gv = ground[has]
    pct = lambda a, q: float(np.percentile(a, q)) if len(a) else float("nan")
    glo = ground_lo[has]
    out["lower_layer_h_m"] = {"min": float(glo.min()), "p05": pct(glo, 5), "p50": pct(glo, 50)}
    out["ground_h_m"] = {"n": int(len(gv)), "min": float(gv.min()), "p05": pct(gv, 5),
                         "p50": pct(gv, 50), "p95": pct(gv, 95), "max": float(gv.max()),
                         "mean": float(gv.mean())}
    bands = []
    for r0 in range(0, int(rmax_m), 15):
        m = has & (CR >= r0) & (CR < r0 + 15)
        if m.sum() == 0:
            continue
        gb = ground[m]
        bands.append({"r0": r0, "r1": r0 + 15, "n": int(m.sum()), "mean": float(gb.mean()),
                      "p50": pct(gb, 50), "min": float(gb.min()), "max": float(gb.max()),
                      "p05": pct(gb, 5), "p95": pct(gb, 95)})
    out["bands"] = bands
    # 構造物（セル内の最高 − 最低 > 3m = 壁・塔・祭壇が立つセル）
    tall = has & ((gmax - gmin) > 3.0)
    out["cells_with_structure_gt3m"] = int(tall.sum())
    # ヒストグラム（0.25m 刻み）
    hist, edges = np.histogram(gv, bins=np.arange(np.floor(gv.min() * 4) / 4,
                                                   np.ceil(gv.max() * 4) / 4 + 0.25, 0.25))
    out["hist_025m"] = [[float(edges[i]), int(hist[i])] for i in range(len(hist)) if hist[i] > 0]

    # ---- 凹凸（5×5 近傍中央値からの外れ）----
    pad = 2
    gp = np.pad(ground, pad, constant_values=np.nan)
    stack = []
    for du in range(-pad, pad + 1):
        for dv in range(-pad, pad + 1):
            stack.append(gp[pad + du:pad + du + nc, pad + dv:pad + dv + nc])
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", category=RuntimeWarning)
        med = np.nanmedian(np.stack(stack), axis=0)
    dev = np.abs(ground - med)
    inner = has & (CR <= rmax_m - 10)
    out["bump_cells"] = {"n": int(inner.sum()),
                         "gt_5cm": int((inner & (dev > 0.05)).sum()),
                         "gt_15cm": int((inner & (dev > 0.15)).sum()),
                         "gt_50cm": int((inner & (dev > 0.50)).sum()),
                         "dev_p95_cm": float(np.nanpercentile(dev[inner], 95) * 100) if inner.sum() else float("nan"),
                         "dev_max_cm": float(np.nanmax(dev[inner]) * 100) if inner.sum() else float("nan")}

    # ---- 真上マスク（輪郭）と鏡映（docs/76 §20.2 の型: u ↔ W-1-u / v ↔ H-1-v）----
    mask = (cnt > 0)
    mx = mask[::-1, :]
    my = mask[:, ::-1]
    out["mask"] = {"cells": int(mask.sum()),
                   "mirror_u_diff": int((mask ^ mx).sum()),
                   "mirror_v_diff": int((mask ^ my).sum())}
    # 高さの鏡映差（走行面の高さが左右上下で同じか）
    gmu = ground[::-1, :]
    gmv = ground[:, ::-1]
    both_u = has & np.isfinite(gmu)
    both_v = has & np.isfinite(gmv)
    out["ground_mirror"] = {
        "u_pairs": int(both_u.sum()),
        "u_absdiff_p95_cm": float(np.nanpercentile(np.abs(ground - gmu)[both_u], 95) * 100) if both_u.sum() else float("nan"),
        "v_pairs": int(both_v.sum()),
        "v_absdiff_p95_cm": float(np.nanpercentile(np.abs(ground - gmv)[both_v], 95) * 100) if both_v.sum() else float("nan"),
    }
    out["sec"] = round(time.time() - t0, 1)
    return out, ground, mask, CR


def save_png(path, ground, mask, CR, rmax_m, title):
    try:
        from PIL import Image, ImageDraw
    except Exception:  # noqa: BLE001
        print("  ⚠ PIL なし: PNG は出さない")
        return
    nc = ground.shape[0]
    has = np.isfinite(ground)
    gv = ground[has]
    lo, hi = np.percentile(gv, 1), np.percentile(gv, 99)
    if hi - lo < 1e-6:
        hi = lo + 1e-6
    t = np.nan_to_num(np.clip((ground - lo) / (hi - lo), 0, 1), nan=0.0)
    img = np.zeros((nc, nc, 3), dtype=np.uint8)
    # 低 = 暗紫 → 高 = 白（render_glb_topview と同じ読み）
    img[..., 0] = (40 + 215 * t).astype(np.uint8)
    img[..., 1] = (10 + 235 * t ** 2).astype(np.uint8)
    img[..., 2] = (80 + 175 * t).astype(np.uint8)
    img[~has & mask] = (25, 25, 25)         # 面はあるが上向き面が無い（側面だけ）
    img[~mask] = (0, 0, 0)
    im = Image.fromarray(np.transpose(img, (1, 0, 2)), "RGB")   # 行 = v / 列 = u
    scale = max(1, 900 // nc)
    im = im.resize((nc * scale, nc * scale), Image.NEAREST)
    d = ImageDraw.Draw(im)
    d.text((8, 8), "%s  ground h: %.2f..%.2f m (p1..p99)  cell %.1fm" % (title, lo, hi, 2 * rmax_m / nc),
           fill=(255, 255, 255))
    im.save(path)
    print("  PNG: %s" % path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("glb", nargs="?", default=DEF_GLB)
    ap.add_argument("--scale", type=float, default=DEF_SCALE)
    ap.add_argument("--cell", type=float, default=2.0)
    ap.add_argument("--rmax", type=float, default=215.0)
    ap.add_argument("--png", default="")
    ap.add_argument("--json", default="")
    ap.add_argument("--label", default="")
    a = ap.parse_args()
    print("[F1-TERRAIN] census: %s" % a.glb)
    g, blob = read_glb(a.glb)
    P, F = collect(g, blob)
    out, ground, mask, CR = census(P, F, a.scale, a.cell, a.rmax)
    out["glb"] = os.path.relpath(a.glb, ROOT) if a.glb.startswith(ROOT) else a.glb
    out["label"] = a.label
    out["meshes"] = len(g.get("meshes", [])); out["nodes"] = len(g.get("nodes", []))
    print("  正体: メッシュ資産（mesh %d / node %d / tris %s / verts %s）= ハイトマップ・手続き生成ではない"
          % (out["meshes"], out["nodes"], format(out["tris"], ","), format(out["verts"], ",")))
    bb = out["bbox_m"]
    print("  実寸 bbox: u %.1f..%.1f m / v %.1f..%.1f m / h %.1f..%.1f m（scale %.2f）"
          % (bb["u"][0], bb["u"][1], bb["v"][0], bb["v"][1], bb["h"][0], bb["h"][1], a.scale))
    print("  支配法線の傾き: %.2f°（0 = 板は水平に出力されている）" % out["dominant_normal_tilt_deg"])
    gh = out["ground_h_m"]
    print("  走行面の高さ（格子 %.1fm・r ≤ %.0fm・上から光線が最初に当たる上向き面 / セル %d）:" % (a.cell, a.rmax, gh["n"]))
    ll = out["lower_layer_h_m"]
    print("    参考: セル内の**最低**の上向き面（下層構造）min %.1f / p05 %.1f / p50 %.1f m" % (ll["min"], ll["p05"], ll["p50"]))
    print("    min %.2f / p05 %.2f / p50 %.2f / p95 %.2f / max %.2f m（mean %.2f）  🔴 max−min = %.2f m"
          % (gh["min"], gh["p05"], gh["p50"], gh["p95"], gh["max"], gh["mean"], gh["max"] - gh["min"]))
    print("  中心からの距離帯ごとの走行面高さ（傾斜の形）:")
    print("    %7s %6s %7s %7s %7s %7s %7s" % ("r[m]", "n", "mean", "p50", "p05", "p95", "max"))
    for b in out["bands"]:
        print("    %3d-%3d %6d %7.2f %7.2f %7.2f %7.2f %7.2f"
              % (b["r0"], b["r1"], b["n"], b["mean"], b["p50"], b["p05"], b["p95"], b["max"]))
    print("  高さヒストグラム（0.25m 刻み・セル数）: " + " ".join("%.2f:%d" % (e, c) for e, c in out["hist_025m"][:40])
          + (" …" if len(out["hist_025m"]) > 40 else ""))
    bc = out["bump_cells"]
    print("  凹凸（5×5 近傍中央値からの外れ・r ≤ %.0fm・セル %d）: >5cm **%d** / >15cm **%d** / >50cm %d"
          " ｜ 外れの p95 %.1fcm / 最大 %.1fcm"
          % (a.rmax - 10, bc["n"], bc["gt_5cm"], bc["gt_15cm"], bc["gt_50cm"], bc["dev_p95_cm"], bc["dev_max_cm"]))
    print("  構造物（セル内 最高−最低 > 3m）: %d セル" % out["cells_with_structure_gt3m"])
    mk = out["mask"]
    print("  真上マスク: %d セル ｜ 鏡映差 u↔−u **%d** / v↔−v **%d** セル（直す前後で同じ値であること）"
          % (mk["cells"], mk["mirror_u_diff"], mk["mirror_v_diff"]))
    gm = out["ground_mirror"]
    print("  走行面高さの鏡映差（|h(u)−h(−u)| p95）: u %.1fcm（%d 組）/ v %.1fcm（%d 組）"
          % (gm["u_absdiff_p95_cm"], gm["u_pairs"], gm["v_absdiff_p95_cm"], gm["v_pairs"]))
    print("  所要 %.1fs" % out["sec"])
    if a.png:
        save_png(a.png, ground, mask, CR, a.rmax, a.label or os.path.basename(a.glb))
    if a.json:
        with io.open(a.json, "w", encoding="utf-8") as fh:
            json.dump(out, fh, ensure_ascii=False, indent=1)
        print("  JSON: %s" % a.json)


if __name__ == "__main__":
    main()
