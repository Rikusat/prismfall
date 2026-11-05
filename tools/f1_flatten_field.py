# -*- coding: utf-8 -*-
"""f1_flatten_field.py — 🔴 v197 §1b: F-1 の走行面を**1 つの Z**に揃えた glb を別名で作る（一方向工程・原本無加工）。

  Ric 裁定（v196 実走）: 「マップの形は良い（左右上下対称）。中心に近づくにつれ傾斜があり、凹凸で引っかかる。
  完全に坂を無くし、完全に平坦に。外形（上から見た輪郭・壁・対称性）は変えない。高さだけを 1 つの Z に揃える」

  census（tools/f1_terrain_census.py / v197）= 走行面は中心へ向かって 0 → 12m の盛り上がり（r 130m で 0 / r 22m で 11m）
  + 内環（r≈95m・上面 19m。🔴 壁に見えるが橋 = 床は下を通る / docs/59 C-80）+ 外縁の壁（r≈160m）+ 尖塔。走行面の凹凸 >5cm が 16,499 セル / 24,311。

  やり方（高さだけを触る・XY は 1 頂点も動かさない）:
    ① 1m 格子の「上から落とした光線が最初に当たる面」の高さ地図を作る（= 接地トレースと同じ読み）
    ② **走行面**を領域成長で決める: 既知の床（外周デッキ r 125〜135m / 内周の床 r 40〜60m）から、
       隣のセルとの段差が ≤ 0.6m（≈31°）の間だけ広がる。壁の天面・尖塔の頂は崖で切れるので入らない。
       ⚪ 走行面でないセルの床高さは、近傍（≤ 6m）の走行面から取る（壁の根元が床と一緒に動くため）
    ③ r ≤ 212m で、頂点の高さが「その場所の床高さ − 2.0m 〜 + 1.5m」にある頂点だけ y := Y0。
       Y0 = 走行面の高さの中央値（最も面積の広い外周デッキの高さ）。
       → 走行面・緩い坂・細かい凹凸・壁と尖塔の**根元**が Y0 へ。壁の天面・尖塔・デッキ下の下層（−60m）は動かない。
    ④ 動いた頂点の法線だけ再計算（隣接面の面積重み）。XY・UV・接線・索引・テクスチャは**バイト同一**。
    ⑤ 検算: 真上マスクの差分 0 / 鏡映差が前後で同値 / tris・verts 同数 / 走行面の max−min。

  使い方:
    py -3 tools/f1_flatten_field.py [--src <glb>] [--out <glb>] [--dry-run] [--y0 <m>] [--png mask.png]
  既定 = assets/quarantine/field_f1_bozu/field.glb → assets/ai_processed/field/field_f1_flat.glb
  🔴 原本には一切書き込まない。出力は 5 MiB 超 = git に入れない（.gitignore 済み）→ 台帳へ（tools/asset_ledger.py --update）。
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import struct
import sys
import time
from collections import deque

import numpy as np

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from f1_terrain_census import DEF_GLB, DEF_SCALE, read_glb, accessor_np, node_matrix  # noqa: E402

DEF_OUT = os.path.join(ROOT, "assets", "ai_processed", "field", "field_f1_flat.glb")
DEF_RECIPE = os.path.join(ROOT, "data", "field_f1_flat.json")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=DEF_GLB)
    ap.add_argument("--out", default=DEF_OUT)
    ap.add_argument("--recipe", default=DEF_RECIPE)
    ap.add_argument("--scale", type=float, default=DEF_SCALE)
    ap.add_argument("--cell", type=float, default=1.0)
    ap.add_argument("--rmax", type=float, default=212.0)
    ap.add_argument("--step", type=float, default=0.6, help="領域成長の段差上限 [m]")
    ap.add_argument("--band-lo", type=float, default=2.0, help="床より下へ何 m まで動かすか")
    ap.add_argument("--band-hi", type=float, default=1.5, help="床より上へ何 m まで動かすか")
    ap.add_argument("--y0", type=float, default=None, help="揃える高さ [m]（既定 = 走行面の中央値）")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--if-needed", action="store_true",
                    help="レシピの src/out の sha256 が今と一致すれば書かない（理由を印字して SKIP）")
    ap.add_argument("--png", default="")
    a = ap.parse_args()
    t0 = time.time()
    S = a.scale
    if a.if_needed and os.path.exists(a.out) and os.path.exists(a.recipe):
        try:
            with io.open(a.recipe, encoding="utf-8") as fh:
                rc = json.load(fh)
            same = (rc.get("src_sha256") == sha256(a.src) and rc.get("out_sha256") == sha256(a.out)
                    and abs(float(rc.get("y0_m", 1e9)) - (a.y0 if a.y0 is not None else 1e9)) < 1e-6
                    and rc.get("version") == "v197")
        except Exception as e:  # noqa: BLE001
            same = False
            print("  ⚠ レシピが読めない（%r）→ 作り直す" % (e,))
        if same:
            print("[F1-FLAT] SKIP — 入力 %s と成果物 %s の sha256 がレシピ %s と一致（y0=%.2f）"
                  % (os.path.relpath(a.src, ROOT), os.path.relpath(a.out, ROOT),
                     os.path.relpath(a.recipe, ROOT), float(rc["y0_m"])))
            return
        print("[F1-FLAT] 実行 — レシピと不一致（入力が変わった / 成果物が無い・壊れた / y0 が違う）")
    print("[F1-FLAT] src=%s" % a.src)
    g, blob = read_glb(a.src)
    # 🔴 1 mesh / 1 node / 1 primitive を前提にする（census で実測。違えば止まる = 黙って別物を作らない）
    nodes = g["scenes"][g.get("scene", 0)]["nodes"]
    assert len(nodes) == 1 and len(g["meshes"]) == 1, "想定外の構造（node %d / mesh %d）" % (len(nodes), len(g["meshes"]))
    nd = g["nodes"][nodes[0]]
    prims = g["meshes"][nd["mesh"]]["primitives"]
    assert len(prims) == 1, "primitive が %d 個" % len(prims)
    prim = prims[0]
    M = node_matrix(nd)
    assert np.allclose(M, np.eye(4)), "node に変換行列がある（未対応）"
    pos_acc = prim["attributes"]["POSITION"]
    nrm_acc = prim["attributes"].get("NORMAL")
    P32 = accessor_np(g, blob, pos_acc)            # 原本のバイト（float32・読み取り専用ビュー）
    assert P32.dtype == np.float32
    P = P32.astype(np.float64)
    F = accessor_np(g, blob, prim["indices"]).astype(np.int64).reshape(-1, 3)
    NV, NF = len(P), len(F)
    print("  verts %s / tris %s / NORMAL=%s" % (format(NV, ","), format(NF, ","), "有" if nrm_acc is not None else "無"))

    # ---- 実寸（u = x, v = z, h = y）----
    u = P[:, 0] * S; v = P[:, 2] * S; h = P[:, 1] * S
    A, B, C = F[:, 0], F[:, 1], F[:, 2]
    e1 = np.stack([u[B] - u[A], h[B] - h[A], v[B] - v[A]], 1)
    e2 = np.stack([u[C] - u[A], h[C] - h[A], v[C] - v[A]], 1)
    n = np.cross(e1, e2)
    ln = np.linalg.norm(n, axis=1)
    ok = ln > 1e-12
    nup = np.zeros(NF); nup[ok] = n[ok, 1] / ln[ok]
    cu = (u[A] + u[B] + u[C]) / 3; cv = (v[A] + v[B] + v[C]) / 3; chh = (h[A] + h[B] + h[C]) / 3
    cr = np.hypot(cu, cv)

    # ---- ① 高さ地図（セル内の上向き面の最高高さ = 上から落とした光線）----
    half = a.rmax + 4.0
    nc = int(np.ceil(2 * half / a.cell))
    iu = np.floor((cu + half) / a.cell).astype(np.int64)
    iv = np.floor((cv + half) / a.cell).astype(np.int64)
    inside = (iu >= 0) & (iu < nc) & (iv >= 0) & (iv < nc)
    up = inside & (nup > 0.2)
    top = np.full(nc * nc, -np.inf)
    np.maximum.at(top, (iu * nc + iv)[up], chh[up])
    top = top.reshape(nc, nc)
    has = np.isfinite(top)
    # 穴埋め（頂点が疎な大きい三角形の内側）: 近傍の最大で 4 回まで膨張（床の連続性のため）
    filled = top.copy()
    for _ in range(4):
        hole = ~np.isfinite(filled)
        if not hole.any():
            break
        pad = np.pad(filled, 1, constant_values=-np.inf)
        nb = np.stack([pad[1 + du:1 + du + nc, 1 + dv:1 + dv + nc]
                       for du in (-1, 0, 1) for dv in (-1, 0, 1)])
        nbmax = np.max(nb, axis=0)
        filled = np.where(hole & np.isfinite(nbmax), nbmax, filled)
    hmap = np.where(np.isfinite(filled), filled, np.nan)
    cc = (np.arange(nc) + 0.5) * a.cell - half
    CU, CV = np.meshgrid(cc, cc, indexing="ij")
    CR = np.hypot(CU, CV)
    print("  高さ地図: %dx%d セル（%.1fm）/ 実測 %d / 穴埋め後 %d" % (nc, nc, a.cell, has.sum(), np.isfinite(hmap).sum()))

    # ---- ② 走行面の領域成長 ----
    region = np.zeros((nc, nc), dtype=bool)
    seedmask = np.isfinite(hmap) & (((CR >= 125) & (CR <= 135)) | ((CR >= 40) & (CR <= 60)))
    # 種は帯の中でも「帯の中央値に近い」セルだけ（帯の中の構造物の天面を種にしない）
    seeds = []
    for lo, hi in ((125, 135), (40, 60)):
        m = np.isfinite(hmap) & (CR >= lo) & (CR <= hi)
        med = np.nanmedian(hmap[m])
        sm = m & (np.abs(hmap - med) < 0.5)
        seeds.append((lo, hi, float(med), int(sm.sum())))
        region |= sm
    q = deque(zip(*np.nonzero(region)))
    valid = np.isfinite(hmap) & (CR <= a.rmax)
    while q:
        i, j = q.popleft()
        hij = hmap[i, j]
        for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ii, jj = i + di, j + dj
            if 0 <= ii < nc and 0 <= jj < nc and valid[ii, jj] and not region[ii, jj]:
                if abs(hmap[ii, jj] - hij) <= a.step:
                    region[ii, jj] = True
                    q.append((ii, jj))
    rg = hmap[region]
    y0 = float(np.median(rg)) if a.y0 is None else a.y0
    print("  種: " + " / ".join("r %d-%d 中央値 %.2fm（%d セル）" % s for s in seeds))
    print("  走行面（領域成長・段差 ≤ %.1fm）: **%d セル**（r ≤ %.0fm の有効 %d のうち %.1f%%）"
          % (a.step, region.sum(), a.rmax, valid.sum(), 100.0 * region.sum() / max(1, valid.sum())))
    print("    高さ: min %.2f / p05 %.2f / p50 %.2f / p95 %.2f / max %.2f m → **Y0 = %.2f m**"
          % (rg.min(), np.percentile(rg, 5), np.median(rg), np.percentile(rg, 95), rg.max(), y0))
    for r0 in range(0, int(a.rmax), 15):
        m = region & (CR >= r0) & (CR < r0 + 15)
        tot = valid & (CR >= r0) & (CR < r0 + 15)
        if tot.sum():
            print("    r %3d-%3d: 走行面 %5d / %5d セル（%3.0f%%）平均 %6.2f m"
                  % (r0, r0 + 15, m.sum(), tot.sum(), 100.0 * m.sum() / tot.sum(),
                     float(np.mean(hmap[m])) if m.sum() else float("nan")))

    # ---- 床高さ場（走行面でないセルは近傍 ≤ 6m の走行面から）----
    floor = np.where(region, hmap, np.nan)
    reach = int(np.ceil(6.0 / a.cell))
    ff = floor.copy()
    for _ in range(reach):
        hole = ~np.isfinite(ff)
        if not hole.any():
            break
        pad = np.pad(ff, 1, constant_values=np.nan)
        nb = np.stack([pad[1 + du:1 + du + nc, 1 + dv:1 + dv + nc]
                       for du in (-1, 0, 1) for dv in (-1, 0, 1)])
        with np.errstate(all="ignore"):
            nbmean = np.nanmean(nb, axis=0)
        ff = np.where(hole & np.isfinite(nbmean), nbmean, ff)
    floorfield = ff

    # ---- ③ 頂点の選択 ----
    vr = np.hypot(u, v)
    viu = np.floor((u + half) / a.cell).astype(np.int64)
    viv = np.floor((v + half) / a.cell).astype(np.int64)
    vin = (viu >= 0) & (viu < nc) & (viv >= 0) & (viv < nc) & (vr <= a.rmax)
    vf = np.full(NV, np.nan)
    vf[vin] = floorfield[viu[vin], viv[vin]]
    move = vin & np.isfinite(vf) & (h >= vf - a.band_lo) & (h <= vf + a.band_hi)
    nmove = int(move.sum())
    dz = y0 - h[move]
    print("  動かす頂点: **%s / %s**（%.1f%%）｜ Δh: min %.2f / p50 %.2f / max %.2f m（+ = 上げる）"
          % (format(nmove, ","), format(NV, ","), 100.0 * nmove / NV, dz.min(), np.median(dz), dz.max()))
    # 動く頂点を含む面の数（= 変形する面）
    fmove = move[A] | move[B] | move[C]
    print("  変形する面: %s / %s" % (format(int(fmove.sum()), ","), format(NF, ",")))

    if a.png:
        try:
            from PIL import Image
            img = np.zeros((nc, nc, 3), dtype=np.uint8)
            t = np.nan_to_num(np.clip((hmap - np.nanpercentile(hmap, 1)) /
                                      max(1e-6, np.nanpercentile(hmap, 99) - np.nanpercentile(hmap, 1)), 0, 1))
            img[..., 0] = (40 + 215 * t).astype(np.uint8); img[..., 1] = (10 + 235 * t ** 2).astype(np.uint8)
            img[..., 2] = (80 + 175 * t).astype(np.uint8)
            img[~np.isfinite(hmap)] = 0
            img[region] = (img[region] * 0.35 + np.array([0, 180, 90])).clip(0, 255).astype(np.uint8)
            im = Image.fromarray(np.transpose(img, (1, 0, 2)), "RGB")
            sc = max(1, 900 // nc)
            im.resize((nc * sc, nc * sc), Image.NEAREST).save(a.png)
            print("  PNG（緑 = 走行面として揃える領域）: %s" % a.png)
        except Exception as e:  # noqa: BLE001
            print("  ⚠ PNG 失敗: %r" % (e,))

    if a.dry_run:
        print("  --dry-run: 書かない（所要 %.1fs）" % (time.time() - t0))
        return

    # ---- ④ 書き換え（y だけ）+ 法線の再計算 ----
    Pn = P.copy()
    Pn[move, 1] = y0 / S
    un = Pn[:, 0] * S; hn = Pn[:, 1] * S; vn = Pn[:, 2] * S
    e1n = np.stack([un[B] - un[A], hn[B] - hn[A], vn[B] - vn[A]], 1)
    e2n = np.stack([un[C] - un[A], hn[C] - hn[A], vn[C] - vn[A]], 1)
    fn = np.cross(e1n, e2n)                      # 面積重みつき面法線（(u,h,v) 空間）
    degenerate = int((np.linalg.norm(fn, axis=1) < 1e-12).sum())
    vnrm = np.zeros((NV, 3))
    for k in range(3):
        np.add.at(vnrm, F[:, k], fn)
    # (u,h,v) → glTF (x,y,z) = (u, h, v)
    vl = np.linalg.norm(vnrm, axis=1)
    good = vl > 1e-12
    vnrm[good] /= vl[good][:, None]
    # 法線を書き換えるのは「動いた頂点」と「動いた頂点と面を共有する頂点」
    touched = np.zeros(NV, dtype=bool)
    touched[F[fmove].ravel()] = True
    print("  法線を更新する頂点: %s（退化した面 %s）" % (format(int(touched.sum()), ","), format(degenerate, ",")))

    # バイト列を組み直す
    new_blob = bytearray(blob)
    acc = g["accessors"][pos_acc]; bv = g["bufferViews"][acc["bufferView"]]
    base = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
    new_pos = Pn.astype(np.float32)
    assert new_pos.shape == P32.shape
    new_blob[base:base + new_pos.nbytes] = new_pos.tobytes()
    acc["min"] = [float(x) for x in new_pos.min(0)]
    acc["max"] = [float(x) for x in new_pos.max(0)]
    if nrm_acc is not None:
        nacc = g["accessors"][nrm_acc]
        assert nacc["componentType"] == 5126 and nacc["type"] == "VEC3", "NORMAL が float32 VEC3 でない"
        nbv = g["bufferViews"][nacc["bufferView"]]
        nbase = nbv.get("byteOffset", 0) + nacc.get("byteOffset", 0)
        N32 = accessor_np(g, blob, nrm_acc).astype(np.float32).copy()
        N32[touched & good] = vnrm[touched & good].astype(np.float32)
        new_blob[nbase:nbase + N32.nbytes] = N32.tobytes()
        if "min" in nacc: nacc["min"] = [float(x) for x in N32.min(0)]
        if "max" in nacc: nacc["max"] = [float(x) for x in N32.max(0)]
    g.setdefault("asset", {})["generator"] = (g.get("asset", {}).get("generator", "") +
                                               " | PRISMFALL f1_flatten_field.py v197 (y0=%.3fm)" % y0)
    js = json.dumps(g, separators=(",", ":")).encode("utf-8")
    js += b" " * ((4 - len(js) % 4) % 4)
    bin_len = len(new_blob) + ((4 - len(new_blob) % 4) % 4)
    new_blob += b"\0" * (bin_len - len(new_blob))
    total = 12 + 8 + len(js) + 8 + bin_len
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, "wb") as fh:
        fh.write(struct.pack("<III", 0x46546C67, 2, total))
        fh.write(struct.pack("<II", len(js), 0x4E4F534A)); fh.write(js)
        fh.write(struct.pack("<II", bin_len, 0x004E4942)); fh.write(bytes(new_blob))
    print("  書いた: %s（%.1f MB）" % (a.out, os.path.getsize(a.out) / 1e6))

    # ---- ⑤ 検算（読み戻して XY 不変・索引不変を言う）----
    g2, blob2 = read_glb(a.out)
    P2 = accessor_np(g2, blob2, g2["meshes"][0]["primitives"][0]["attributes"]["POSITION"])
    F2 = accessor_np(g2, blob2, g2["meshes"][0]["primitives"][0]["indices"])
    assert P2.shape == P32.shape and len(F2) == NF * 3
    xy_same = bool(np.array_equal(P2[:, 0], P32[:, 0]) and np.array_equal(P2[:, 2], P32[:, 2]))
    idx_same = bool(np.array_equal(F2, accessor_np(g, blob, prim["indices"])))
    moved_ok = bool(np.allclose(P2[move, 1] * S, y0, atol=1e-3))
    unmoved_ok = bool(np.array_equal(P2[~move, 1], P32[~move, 1]))
    print("  検算: XY バイト同一=%s / 索引同一=%s / 動かした頂点は Y0=%s / 動かさない頂点は原本と同一=%s"
          % (xy_same, idx_same, moved_ok, unmoved_ok))
    recipe = {
        "version": "v197", "src": os.path.relpath(a.src, ROOT), "src_sha256": sha256(a.src),
        "out": os.path.relpath(a.out, ROOT), "out_sha256": sha256(a.out),
        "scale": S, "cell_m": a.cell, "rmax_m": a.rmax, "step_m": a.step,
        "band_lo_m": a.band_lo, "band_hi_m": a.band_hi, "y0_m": y0,
        "region_cells": int(region.sum()), "valid_cells": int(valid.sum()),
        "moved_verts": nmove, "verts": NV, "tris": NF, "deformed_faces": int(fmove.sum()),
        "degenerate_faces": degenerate,
        "check": {"xy_same": xy_same, "idx_same": idx_same, "moved_ok": moved_ok, "unmoved_ok": unmoved_ok},
        "seeds": seeds, "sec": round(time.time() - t0, 1),
    }
    with io.open(a.recipe, "w", encoding="utf-8") as fh:
        json.dump(recipe, fh, ensure_ascii=False, indent=1)
    print("  レシピ: %s（所要 %.1fs）" % (a.recipe, recipe["sec"]))
    if not (xy_same and idx_same and moved_ok and unmoved_ok):
        print("  🔴 検算 FAIL")
        sys.exit(2)


if __name__ == "__main__":
    main()
