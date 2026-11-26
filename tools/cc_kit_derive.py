#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cc_kit_derive.py — 🔴 β F3（Ric 2026-11-26）: conform 済みの資産から「形を変えた写し」を別の鍵で作る（原本も conform 済みも 1 バイトも書かない）。

  なぜ別の道具か: cc_kit_intake の conform は「ルートの回転と平行移動だけ・メッシュは 1 頂点も触らない」（docs/13 §4）= その約束を崩さない。
    Ric の明示の指示（2026-11-26「H1 = 柱頭と台は今の形のまま、真ん中の柱の部分だけ縦に伸ばして 6 × 6 × 22 m に合わせる」）だけを、
    写し（assets/ai_processed/cc_kit/<新しい鍵>_ai.glb = 20 が取り込む・cc_slots.assets が測る）として作る。写しの元 = conform 済みの glb。
  写しの表 DERIVED（鍵 → 元の鍵・やり方）。今は 1 つ:
    CC_HALO_PILLAR_01_STR = CC_HALO_PILLAR_01 の軸の帯（高さの 18〜64% = 幅が最も細い一定の帯・f3_parts の高さの帯ごとの幅から）だけを縦に k 倍 →
      高さ ÷ 幅 = 22 / 6。帯の外（台・柱頭）は形のまま上下へずらすだけ。法線は帯の中だけ (1, 1/k, 1) を掛けて長さ 1 へ（帯の外は不変）。UV は不変
      （= 帯の中のテクスチャは縦に k 倍に伸びる = 見えの磨きは明日 Fable）。
  省略（--if-needed）: 写しの extras に「元の BIN の sha・帯・k・道具の版」を焼く → 同じなら書かない（写しを読んで確かめる・理由を印字 = docs/52 §3）。
  py -3 -X utf8 tools/cc_kit_derive.py [--if-needed]"""
from __future__ import annotations

import hashlib
import json
import math
import os
import struct
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "tools"))
import cc_kit_intake as KI  # noqa: E402

VER = "N2-3"       # 🔴 β 夜 段 2（2026-11-26）: 平らにした足の跡の板を覆う（体の下面の写し）+ ランタンを吊るす点
DERIVED = {
    "CC_HALO_PILLAR_01_STR": {"src": "CC_HALO_PILLAR_01", "group": "halo", "op": "stretch_band",
                              "band": (0.18, 0.64),          # 高さの割合（conform 後の底 0 → 頂 1）= 軸の帯（f3_parts: 50 等分の 9〜31 番 = 幅 0.61〜0.64 = 最も細い一定の帯）
                              "h_over_w": 22.0 / 6.0},       # 伸ばした後の 高さ ÷ 幅（発注 docs/81 §000 H1 = 6 × 6 × 22 m）
    # 🔴 β F3（Ric 2026-11-26 05:23「受けの石は必ず支柱 H1 の頂に乗る・支柱の無い所には出さない・切り落とすなら写しで」）:
    #    梁の足（受けの石 = 梁の体の下に下がる 2 つの台形の塊）を平らにした写し（体の下面へ押し上げる = 穴を開けない）と、01 の左の足だけを切り出した写し（支柱の頂の中心へ置く）
    "CC_BEAM_01_NF": {"src": "CC_BEAM_01", "group": "beam", "op": "flatten_feet"},
    "CC_BEAM_02_NF": {"src": "CC_BEAM_02", "group": "beam", "op": "flatten_feet"},
    "CC_BEAM_01_FOOT": {"src": "CC_BEAM_01", "group": "beam", "op": "extract_foot", "foot": 0},
}
FOOT_BAND = (0.02, 0.40)      # 足を探す高さの帯（底 0 → 頂 1・体の下面 ≒ 0.45〜0.46 = f3 の梁の画と帯ごとの占有）
FOOT_GAP = 0.05               # 長手の占有の切れ目（長さの割合）= 足と足の間
FOOT_PAD = 0.02               # 足の長手の範囲を広げる（長さの割合）
FLAT_EPS = 0.004              # 平らにする高さ = 体の下面 − 高さ × これ（体の下面と同じ面に重ねない = ちらつかない）
# 🔴 β 夜 段 2（Ric 2026-11-26「足の跡の板が隠れるか、見えなくなること」）: 跡の板（足の底のテクスチャが残る明るい板 = P11_8）のすぐ下に、体の下面（足と足の間）の三角形の写しを重ねる。
#    写す範囲 = 跡と同じ長さ（左の足 = 真ん中の区間の左端から・右の足 = 右端から）。UV と法線は写した三角形のまま（原本のテクスチャの同じ所を読む = 下面の石の彫りが続く）。
#    幅（短手）は跡の板の幅へ広げる（体の下面は跡より狭い）。彫りの凹凸は COVER_RELIEF 倍に薄めて、いちばん高い所を跡の板の COVER_EPS × 高さ だけ下へ置く（板より上へ出ない = 板が透けない）
COVER_EPS = 0.004
COVER_RELIEF = 0.0            # 0 = 平らな 1 枚（彫りの凹凸は法線に残る = 光の当たり方は下面のまま・跡の板との段を作らない）
COVER_MARGIN = 0.012          # 跡の範囲を長手に広げる（長さの割合）= 板の縁の枠まで覆う


def _glb_write(path, js, bn):
    jb = json.dumps(js, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    jb += b" " * ((4 - len(jb) % 4) % 4)
    bb = bn + b"\x00" * ((4 - len(bn) % 4) % 4)
    total = 12 + 8 + len(jb) + 8 + len(bb)
    with open(path, "wb") as fh:
        fh.write(struct.pack("<III", 0x46546C67, 2, total))
        fh.write(struct.pack("<II", len(jb), 0x4E4F534A))
        fh.write(jb)
        fh.write(struct.pack("<II", len(bb), 0x004E4942))
        fh.write(bb)


def _stretch_band(js, bn, band, h_over_w):
    """元（conform 済み）の glb の JSON・BIN → (新しい BIN, 記録)。ノードは平行移動だけ（回転 0・倍率 1）を前提に確かめる"""
    nodes = js["nodes"]
    assert len(nodes) == 1 and "mesh" in nodes[0], "🔴 ノードが 1 つ（メッシュ付き）でない = この写しの前提の外"
    nd = nodes[0]
    rot = nd.get("rotation", [0, 0, 0, 1])
    assert all(abs(a - b) < 1e-6 for a, b in zip(rot, [0, 0, 0, 1])) and "matrix" not in nd and all(abs(s - 1.0) < 1e-9 for s in nd.get("scale", [1, 1, 1])), \
        "🔴 ルートに回転か倍率がある = 局所の Y = 上 が成り立たない（この写しの前提の外）"
    ty = float(nd.get("translation", [0, 0, 0])[1])
    prims = [p for m in js["meshes"] for p in m["primitives"]]
    bn2 = bytearray(bn)
    rec = {}
    for p in prims:
        pa = js["accessors"][p["attributes"]["POSITION"]]
        na = js["accessors"][p["attributes"]["NORMAL"]] if "NORMAL" in p["attributes"] else None
        assert pa["componentType"] == 5126 and pa["type"] == "VEC3", "🔴 POSITION が float32 VEC3 でない"
        pv = js["bufferViews"][pa["bufferView"]]
        assert not pv.get("byteStride") or pv["byteStride"] == 12, "🔴 POSITION が詰めて並んでいない"
        n = pa["count"]
        po = pv.get("byteOffset", 0) + pa.get("byteOffset", 0)
        P = list(struct.unpack_from("<%df" % (3 * n), bn, po))
        ys = P[1::3]
        y0, y1 = min(ys), max(ys)
        H = (y1 - y0)
        xs, zs = P[0::3], P[2::3]
        W = max(max(xs) - min(xs), max(zs) - min(zs))
        ya, yb = y0 + band[0] * H, y0 + band[1] * H
        # 伸ばした後の高さ = H + (k − 1)(yb − ya) = h_over_w × W
        k = 1.0 + (h_over_w * W - H) / (yb - ya)
        assert k >= 1.0, "🔴 伸ばす倍率が 1 未満（元が既に細長い）"
        nb = 0
        for i in range(n):
            y = P[3 * i + 1]
            if y > yb:
                P[3 * i + 1] = y + (k - 1.0) * (yb - ya)
            elif y >= ya:
                P[3 * i + 1] = ya + k * (y - ya)
                nb += 1
        struct.pack_into("<%df" % (3 * n), bn2, po, *P)
        ys2 = P[1::3]
        pa["min"] = [min(P[0::3]), min(ys2), min(P[2::3])]
        pa["max"] = [max(P[0::3]), max(ys2), max(P[2::3])]
        nn_b = 0
        if na is not None:
            assert na["componentType"] == 5126 and na["type"] == "VEC3", "🔴 NORMAL が float32 VEC3 でない"
            nv = js["bufferViews"][na["bufferView"]]
            no = nv.get("byteOffset", 0) + na.get("byteOffset", 0)
            Nn = list(struct.unpack_from("<%df" % (3 * n), bn, no))
            Y0 = list(struct.unpack_from("<%df" % (3 * n), bn, po))   # 元の Y で帯を決める
            for i in range(n):
                y = Y0[3 * i + 1]
                if ya <= y <= yb:
                    a, b, c = Nn[3 * i], Nn[3 * i + 1] / k, Nn[3 * i + 2]
                    L = math.sqrt(a * a + b * b + c * c) or 1.0
                    Nn[3 * i], Nn[3 * i + 1], Nn[3 * i + 2] = a / L, b / L, c / L
                    nn_b += 1
            struct.pack_into("<%df" % (3 * n), bn2, no, *Nn)
        rec = {"k": k, "band_local_y": [ya, yb], "band_frac": list(band), "H_before": H, "H_after": H + (k - 1.0) * (yb - ya), "W": W,
               "verts": n, "verts_in_band": nb, "normals_in_band": nn_b, "root_ty": ty}
    # 根の平行移動 = 底を 0 に保つ（帯より下は動かしていない = 底は前のまま）
    return bytes(bn2), rec


def _final_arrays(js, bn):
    """1 つのメッシュ・1 つの区画の glb → 根の変換を掛けた最終の座標（P・N）・UV・三角形の番号（numpy）"""
    import numpy as np
    assert len(js["meshes"]) == 1 and len(js["meshes"][0]["primitives"]) == 1, "🔴 メッシュ・区画が 1 つでない = この写しの前提の外"
    pr = js["meshes"][0]["primitives"][0]
    nd = [n for n in js["nodes"] if "mesh" in n]
    assert len(nd) == 1, "🔴 メッシュ付きのノードが 1 つでない"
    M = np.array(KI._mat(nd[0]), np.float64)

    def acc(i, comps, fmt="f"):
        a = js["accessors"][i]
        bv = js["bufferViews"][a["bufferView"]]
        st = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
        ct = {5126: "f", 5125: "I", 5123: "H", 5121: "B"}[a["componentType"]]
        sz = {"f": 4, "I": 4, "H": 2, "B": 1}[ct]
        stride = bv.get("byteStride") or sz * comps
        assert stride == sz * comps, "🔴 詰めて並んでいない属性"
        return np.frombuffer(bn, dtype={"f": "<f4", "I": "<u4", "H": "<u2", "B": "u1"}[ct], count=a["count"] * comps, offset=st).reshape(a["count"], comps).astype(np.float64 if ct == "f" else np.int64)
    P = acc(pr["attributes"]["POSITION"], 3)
    N = acc(pr["attributes"]["NORMAL"], 3)
    UV = acc(pr["attributes"]["TEXCOORD_0"], 2)
    I = acc(pr["indices"], 1).reshape(-1, 3)
    Pf = P @ M[:3, :3].T + M[:3, 3]
    R = M[:3, :3] / np.maximum(np.linalg.norm(M[:3, :3], axis=0, keepdims=True), 1e-12)
    Nf = N @ R.T
    Nf /= np.maximum(np.linalg.norm(Nf, axis=1, keepdims=True), 1e-12)
    return Pf, Nf, UV, I, pr.get("material", 0)


def _write_compact(path, js_src, bn_src, P, N, UV, I, mat, extras):
    """最終の座標の配列から glb を書く（ノードは回転なし・平行移動なし = 頂点に焼いた）。材・テクスチャ・画像は元のまま写す"""
    import numpy as np
    used = np.unique(I.reshape(-1))
    remap = -np.ones(len(P), np.int64)
    remap[used] = np.arange(len(used))
    P2, N2, UV2 = P[used].astype("<f4"), N[used].astype("<f4"), UV[used].astype("<f4")
    I2 = remap[I].astype("<u4")
    blobs = [P2.tobytes(), N2.tobytes(), UV2.tobytes(), I2.tobytes()]
    js = {"asset": js_src.get("asset", {"version": "2.0"}), "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0}],
          "materials": js_src.get("materials", []), "textures": js_src.get("textures", []), "samplers": js_src.get("samplers", []), "extras": extras}
    bvs, off = [], 0
    out = bytearray()
    for k, b in enumerate(blobs):
        while len(out) % 4:
            out += b"\x00"
        bvs.append({"buffer": 0, "byteOffset": len(out), "byteLength": len(b), **({"target": 34963} if k == 3 else {"target": 34962})})
        out += b
    imgs = []
    for im in js_src.get("images", []):
        sv = js_src["bufferViews"][im["bufferView"]]
        data = bn_src[sv.get("byteOffset", 0): sv.get("byteOffset", 0) + sv["byteLength"]]
        while len(out) % 4:
            out += b"\x00"
        bvs.append({"buffer": 0, "byteOffset": len(out), "byteLength": len(data)})
        imgs.append(dict(im, bufferView=len(bvs) - 1))
        out += data
    js["images"] = imgs
    js["bufferViews"] = bvs
    js["buffers"] = [{"byteLength": len(out)}]
    js["accessors"] = [
        {"bufferView": 0, "componentType": 5126, "count": len(P2), "type": "VEC3", "min": P2.min(0).tolist(), "max": P2.max(0).tolist()},
        {"bufferView": 1, "componentType": 5126, "count": len(N2), "type": "VEC3"},
        {"bufferView": 2, "componentType": 5126, "count": len(UV2), "type": "VEC2"},
        {"bufferView": 3, "componentType": 5125, "count": int(I2.size), "type": "SCALAR"}]
    js["meshes"] = [{"primitives": [{"attributes": {"POSITION": 0, "NORMAL": 1, "TEXCOORD_0": 2}, "indices": 3, "material": mat}]}]
    _glb_write(path, js, bytes(out))
    return len(used), int(I2.size // 3)


def _feet(Pf):
    """足（受けの石）の長手の範囲（最終の座標の x・長さ = x の差し渡し）と体の下面の高さ（y）"""
    import numpy as np
    x, y = Pf[:, 0], Pf[:, 1]
    x0, x1, y0, y1 = x.min(), x.max(), y.min(), y.max()
    L, H = x1 - x0, y1 - y0
    cx = (x0 + x1) / 2.0
    mid = np.abs(x - cx) <= 0.10 * L
    y_body = float(y[mid].min())
    band = (y >= y0 + FOOT_BAND[0] * H) & (y <= y0 + FOOT_BAND[1] * H)
    xs = np.sort(x[band])
    runs = []
    s = xs[0]
    for a, b in zip(xs[:-1], xs[1:]):
        if b - a > FOOT_GAP * L:
            runs.append((s, a))
            s = b
    runs.append((s, xs[-1]))
    runs = [(a - FOOT_PAD * L, b + FOOT_PAD * L) for a, b in runs if b - a > 0.02 * L]
    return runs, y_body, L, H, cx, y0


def _clip_x(poly, x0, x1):
    """多角形（頂点 = 位置 3 + 法線 3 + UV 2 の 8 成分の配列）を x0 ≤ x ≤ x1 へ切る（Sutherland–Hodgman・切り口の属性は線形に補う）"""
    import numpy as np
    for sgn, lim in ((1.0, x0), (-1.0, -x1)):
        out = []
        n = len(poly)
        for k in range(n):
            a, b = poly[k], poly[(k + 1) % n]
            da, db = sgn * a[0] - lim, sgn * b[0] - lim
            if da >= 0:
                out.append(a)
            if (da >= 0) != (db >= 0):
                t = da / (da - db)
                out.append(a + (b - a) * t)
        poly = out
        if len(poly) < 3:
            return []
    return [np.asarray(p) for p in poly]


def _cover_patches(Pf, Nf, UV, I, runs, y_body, y_cut, L, H, sel):
    """跡の板の覆い = 体の下面（足と足の間・下を向く面）の三角形を、跡の範囲へ写した三角形。戻り = (足す頂点の P・N・UV, 足す三角形の番号〔0 始まり〕, 記録)"""
    import numpy as np
    T = Pf[I]
    nrm = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    nn = nrm / np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-12)
    cy = T[:, :, 1].mean(1)
    runs = sorted(runs)
    mid0, mid1 = runs[0][1] + 0.012 * L, runs[1][0] - 0.012 * L          # 足と足の間（体の下面だけの区間）
    und = (nn[:, 1] < -0.5) & (cy > y_body - 0.03 * H) & (cy < y_body + 0.14 * H) & (T[:, :, 0].max(1) > mid0) & (T[:, :, 0].min(1) < mid1)
    addP, addN, addUV, addI, recs = [], [], [], [], []
    for k, (a, b) in enumerate(runs):
        a2, b2 = a - COVER_MARGIN * L, b + COVER_MARGIN * L
        w = b2 - a2
        assert w <= (mid1 - mid0) + 1e-9, "🔴 跡の長さ %.3f が、足と足の間の体の下面 %.3f より長い = 写す元が足りない" % (w, mid1 - mid0)
        s0 = mid0 if k == 0 else mid1 - w
        s1 = s0 + w
        vin = sel & (Pf[:, 0] >= a) & (Pf[:, 0] <= b)
        zp0, zp1 = float(Pf[vin, 2].min()), float(Pf[vin, 2].max())       # 跡の板の幅（短手）
        polys = []
        for ti in np.where(und)[0]:
            tri = I[ti]
            poly = [np.concatenate([Pf[v], Nf[v], UV[v]]) for v in tri]
            poly = _clip_x(poly, s0, s1)
            if len(poly) >= 3:
                polys.append(poly)
        assert polys, "🔴 写す元の三角形が無い（足 %d）" % k
        allp = np.array([p for poly in polys for p in poly])
        zs0, zs1 = float(allp[:, 2].min()), float(allp[:, 2].max())
        ymax = float(allp[:, 1].max())
        # 🔴 2026-11-26（下から描いて見た = n2_under_cover.png）: 跡の板（足の幅 ±0.128）は体の下面（±0.093）より広い = 覆いを板の幅へ広げると、梁の輪郭の外へ板が張り出して見える
        #    → 覆いは体の下面の幅のまま（広げない）・跡の板の方を体の下面の幅の内へ寄せる（_flatten_feet が sel の z を切る）
        zp0, zp1 = zs0, zs1
        kz = 1.0
        base = sum(len(q) for q in addP)
        cnt = 0
        vp, vn, vu, vi = [], [], [], []
        for poly in polys:
            i0 = base + cnt
            for p in poly:
                x = p[0] - s0 + a2
                z = zp0 + (p[2] - zs0) * kz
                y = y_cut - COVER_EPS * H - (ymax - p[1]) * COVER_RELIEF
                vp.append((x, y, z))
                nv = p[3:6] / max(float(np.linalg.norm(p[3:6])), 1e-12)
                vn.append(nv)
                vu.append(p[6:8])
                cnt += 1
            for j in range(1, len(poly) - 1):
                vi.append((i0, i0 + j, i0 + j + 1))
        addP.append(np.array(vp)); addN.append(np.array(vn)); addUV.append(np.array(vu)); addI.append(np.array(vi, np.int64))
        ylow = float(np.array(vp)[:, 1].min())
        recs.append({"foot": k, "x": [float(a2), float(b2)], "src_x": [float(s0), float(s1)], "z": [zp0, zp1], "src_z": [zs0, zs1], "z_scale": float(kz), "tris": int(len(vi)),
                     "y_top": float(y_cut - COVER_EPS * H), "y_low": ylow, "hook": [float((a + b) / 2.0), ylow, float((zp0 + zp1) / 2.0)]})
    return np.concatenate(addP), np.concatenate(addN), np.concatenate(addUV), np.concatenate(addI), recs


def _flatten_feet(js, bn):
    import numpy as np
    Pf, Nf, UV, I, mat = _final_arrays(js, bn)
    runs, y_body, L, H, cx, y0 = _feet(Pf)
    assert len(runs) == 2, "🔴 足が 2 つに分かれない（%d）= 形の前提の外" % len(runs)
    y_cut = y_body - FLAT_EPS * H
    inx = np.zeros(len(Pf), bool)
    for a, b in runs:
        inx |= (Pf[:, 0] >= a) & (Pf[:, 0] <= b)
    sel = inx & (Pf[:, 1] < y_cut)
    P2, N2 = Pf.copy(), Nf.copy()
    P2[sel, 1] = y_cut
    N2[sel] = (0.0, -1.0, 0.0)
    # 🔴 β 夜 段 2: 跡の板の覆い（体の下面の写し）を足す。写す元は平らにする前の配列（足と足の間 = 平らにしても変わらない）
    cP, cN, cUV, cI, crec = _cover_patches(Pf, Nf, UV, I, runs, y_body, y_cut, L, H, sel)
    for r_ in crec:
        vin = sel & (Pf[:, 0] >= r_["x"][0] - 1e-9) & (Pf[:, 0] <= r_["x"][1] + 1e-9)
        inset = 0.01 * (r_["src_z"][1] - r_["src_z"][0])
        P2[vin, 2] = np.clip(P2[vin, 2], r_["src_z"][0] + inset, r_["src_z"][1] - inset)      # 跡の板を覆いの内へ（輪郭の外へ張り出さない）
    nb = len(P2)
    P2 = np.concatenate([P2, cP])
    N2 = np.concatenate([N2, cN])
    UV = np.concatenate([UV, cUV])
    I = np.concatenate([I, cI + nb])
    ymin = float(P2[:, 1].min())
    P2[:, 1] -= ymin                         # 底を 0 へ（conform の約束 = 底の中心が原点）= 覆いの底が 0
    hooks = [[float(r["hook"][0]), float(r["hook"][1] - ymin), float(r["hook"][2])] for r in crec]      # glb の座標（x 長手・y 上 = 底 0・z 短手）= ランタンを吊るす点（跡の中心・覆いの底）
    rec = {"feet_x": [[float(a - cx) / L, float(b - cx) / L] for a, b in runs], "y_body_frac": float((y_body - y0) / H), "y_cut_frac": float((y_cut - y0) / H),
           "flattened_verts": int(sel.sum()), "verts": int(len(Pf)), "body_from_new_bottom": float(y_cut - ymin), "src_bottom_to_cut": float(y_cut - y0), "L": float(L), "H_src": float(H),
           "cover": crec, "cover_tris": int(len(cI)), "cover_drop": float(y_cut - ymin), "hooks": hooks}
    return P2, N2, UV, I, mat, rec


def _extract_foot(js, bn, which=0):
    import numpy as np
    Pf, Nf, UV, I, mat = _final_arrays(js, bn)
    runs, y_body, L, H, cx, y0 = _feet(Pf)
    assert len(runs) == 2, "🔴 足が 2 つに分かれない（%d）" % len(runs)
    a, b = sorted(runs)[which]
    vin = (Pf[:, 0] >= a) & (Pf[:, 0] <= b) & (Pf[:, 1] <= y_body + 0.01 * H)
    tri = I[vin[I].all(1)]
    assert len(tri) > 20, "🔴 足の三角形が少なすぎる（%d）" % len(tri)
    P2 = Pf.copy()
    sub = P2[np.unique(tri.reshape(-1))]
    c = np.array([(sub[:, 0].min() + sub[:, 0].max()) / 2.0, sub[:, 1].min(), (sub[:, 2].min() + sub[:, 2].max()) / 2.0])
    P2 -= c                                  # 足の外接の箱の底の中心を原点へ
    rec = {"foot": which, "x_range_frac": [float(a - cx) / L, float(b - cx) / L], "src_center_x_frac": float((c[0] - cx) / L), "tris": int(len(tri)),
           "foot_height": float(sub[:, 1].max() - sub[:, 1].min()), "src_bottom_to_body": float(y_body - y0), "L_src": float(L), "H_src": float(H)}
    return P2, Nf, UV, tri, mat, rec


def run(if_needed=False, quiet=False):
    rc = 0
    for key, d in DERIVED.items():
        src = os.path.join(KI.OUT_SUB, d["src"] + "_ai.glb")
        out = os.path.join(KI.OUT_SUB, key + "_ai.glb")
        if not os.path.exists(src):
            print("[CCKIT-DERIVE] 🔴 %s: 元 %s が無い（cc_kit_intake の conform を先に）" % (key, os.path.relpath(src, REPO)))
            rc = 1
            continue
        js, bn, _ = KI.read_glb(src)
        sha_src = hashlib.sha256(bn).hexdigest()
        if d["op"] == "stretch_band":
            want = {"tool": "cc_kit_derive.py", "ver": "F3-1", "src": d["src"], "src_bin_sha": sha_src, "op": d["op"], "band": list(d["band"]), "h_over_w": d["h_over_w"]}
        else:
            want = {"tool": "cc_kit_derive.py", "ver": VER, "src": d["src"], "src_bin_sha": sha_src, "op": d["op"], "foot": d.get("foot"),
                    "params": [list(FOOT_BAND), FOOT_GAP, FOOT_PAD, FLAT_EPS, COVER_EPS, COVER_RELIEF, COVER_MARGIN]}
            if if_needed and os.path.exists(out):
                try:
                    js_o, _bn_o, _ = KI.read_glb(out)
                    got = (js_o.get("extras") or {}).get("prismfall_derive") or {}
                    m_o = KI.measure(out, d["group"])
                    if all(got.get(k_) == v_ for k_, v_ in want.items()) and abs(m_o["lo"][1]) < 1e-4:
                        print("  SKIP %s — 写しの記録（元の BIN の sha・やり方・版）が一致・写しを読んで底 Y 0 を確かめた" % key)
                        continue
                    print("  作り直す %s — %s" % (key, "記録が違う" if not all(got.get(k_) == v_ for k_, v_ in want.items()) else "写しの底が 0 でない"))
                except Exception as e:  # noqa: BLE001
                    print("  作り直す %s — 写しを読めない（%r）" % (key, e))
            if d["op"] == "flatten_feet":
                P2, N2, UV, I, mat, rec = _flatten_feet(js, bn)
                note = "Ric 2026-11-26 05:23 = 受けの石（足）を体の下面へ押し上げて平らにした（穴を開けない・原本は書かない）"
            else:
                P2, N2, UV, I, mat, rec = _extract_foot(js, bn, int(d.get("foot", 0)))
                note = "Ric 2026-11-26 05:23 = 受けの石（足）だけを切り出した（支柱の頂の中心へ置く）"
            nv, nt = _write_compact(out, js, bn, P2, N2, UV, I, mat, {"prismfall_derive": dict(want, record=rec, note=note)})
            m2 = KI.measure(out, d["group"])
            ok = abs(m2["lo"][1]) < 1e-4 and m2["tris"] == nt
            print("  写し %s ← %s（%s）｜ 頂点 %d・三角形 %d → 寸法 X %.3f × Y %.3f × Z %.3f・底 Y %.5f %s ｜ %s"
                  % (key, d["src"], d["op"], nv, nt, m2["ext"][0], m2["ext"][1], m2["ext"][2], m2["lo"][1], "✅" if ok else "🔴",
                     " ".join("%s=%s" % (k_, (round(v_, 4) if isinstance(v_, float) else v_)) for k_, v_ in rec.items() if k_ in ("feet_x", "y_body_frac", "flattened_verts", "body_from_new_bottom", "x_range_frac", "foot_height", "tris", "cover_tris", "cover_drop", "hooks"))))
            if not ok:
                rc = 1
            continue
        if if_needed and os.path.exists(out):
            try:
                js_o, bn_o, _ = KI.read_glb(out)
                got = (js_o.get("extras") or {}).get("prismfall_derive") or {}
                m_o = KI.measure(out, d["group"])
                hw = m_o["ext"][1] / max(m_o["ext"][0], m_o["ext"][2])
                if all(got.get(k_) == v_ for k_, v_ in want.items()) and abs(hw - d["h_over_w"]) < 0.01 and abs(m_o["lo"][1]) < 1e-4:
                    print("  SKIP %s — 写しの記録（元の BIN の sha・帯・比・版）が一致・写しを読んで 高さ ÷ 幅 %.3f・底 Y 0 を確かめた" % (key, hw))
                    continue
                print("  作り直す %s — %s" % (key, "記録が違う" if not all(got.get(k_) == v_ for k_, v_ in want.items()) else "写しの寸法が違う"))
            except Exception as e:  # noqa: BLE001
                print("  作り直す %s — 写しを読めない（%r）" % (key, e))
        bn2, rec = _stretch_band(js, bn, d["band"], d["h_over_w"])
        js2 = json.loads(json.dumps(js))
        js2.setdefault("extras", {})["prismfall_derive"] = dict(want, record=rec,
                                                                note="Ric 2026-11-26 の指示 = 柱頭と台はそのまま・軸の帯だけ縦に伸ばす（UV 不変 = 帯のテクスチャは縦に伸びる）")
        # 位置の bufferView の中身は書き換えたが長さは同じ = JSON の accessor の min / max だけ直した写しを使う
        for p in [p for m in js2["meshes"] for p in m["primitives"]]:
            pa2 = js2["accessors"][p["attributes"]["POSITION"]]
            n = pa2["count"]
            pv = js2["bufferViews"][pa2["bufferView"]]
            P = struct.unpack_from("<%df" % (3 * n), bn2, pv.get("byteOffset", 0) + pa2.get("byteOffset", 0))
            pa2["min"] = [min(P[0::3]), min(P[1::3]), min(P[2::3])]
            pa2["max"] = [max(P[0::3]), max(P[1::3]), max(P[2::3])]
        _glb_write(out, js2, bn2)
        m2 = KI.measure(out, d["group"])
        hw = m2["ext"][1] / max(m2["ext"][0], m2["ext"][2])
        ok = abs(hw - d["h_over_w"]) < 0.01 and abs(m2["lo"][1]) < 1e-4 and m2["tris"] == KI.measure(src, d["group"])["tris"]
        print("  写し %s ← %s ｜ 帯 %.0f〜%.0f%% を ×%.3f（頂点 %d / %d）→ 寸法 X %.3f × Y %.3f × Z %.3f・高さ ÷ 幅 %.3f（目標 %.3f）・底 Y %.5f・tris %s %s"
              % (key, d["src"], 100 * d["band"][0], 100 * d["band"][1], rec["k"], rec["verts_in_band"], rec["verts"], m2["ext"][0], m2["ext"][1], m2["ext"][2],
                 hw, d["h_over_w"], m2["lo"][1], format(m2["tris"], ","), "✅" if ok else "🔴"))
        if not ok:
            rc = 1
    return rc


def main():
    a = sys.argv[1:]
    rc = run(if_needed="--if-needed" in a, quiet="--quiet" in a)
    print("[CCKIT-DERIVE] %s（写し %d）" % ("✅" if rc == 0 else "🔴", len(DERIVED)))
    return rc


if __name__ == "__main__":
    sys.exit(main())
