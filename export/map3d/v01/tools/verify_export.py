# -*- coding: utf-8 -*-
"""verify_export.py — 依頼 6 の確かめ（UE なし・Blender なし）。
- 読み手 1 = trimesh（pylib に入れた・UE と独立）/ 読み手 2 = 自前（gltf_post.Gltf・numpy）
- UE の数 = placements_<層>.json（UE の中で数えた見える部品と ISM のインスタンス）× out/j1/census_full.json の網の三角形（LOD0）
- 作りの検査: .bin と PNG の在り・長さ・accessor が bufferView に収まるか・5 MiB 以下
- 真上の図: glTF を真上から描いた画（PIL・高さの順）と、ゲームの真上の画（UE の撮る部品・topdown/top_game_500m.png）を並べる
"""
import glob
import json
import math
import os
import sys
import time

import numpy as np

sys.path.append("C:/xgear_tools/map3d/pylib")
sys.path.insert(0, "C:/xgear_tools/map3d/work")
import trimesh  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

import gltf_post as P  # noqa: E402

W = "C:/xgear_tools/map3d"
EXP = "C:/Users/佐藤　陸/prismfall/prismfall/export/map3d/v01"
OUTD = EXP + "/check"
os.makedirs(OUTD, exist_ok=True)
MESH = json.load(open(W + "/out/j1/census_full.json", encoding="utf-8"))["meshes"]
LIMIT = 5 * 1024 * 1024
LAYERS = sorted(os.path.basename(d) for d in glob.glob(EXP + "/scene/L*"))
GLOW_SPLIT = {"L03_crystals": ("GLOW_W.GLOW_W", 1086), "L90_markers": ("GLOW_W.GLOW_W", 1480)}   # 30 m で分けて捨てた三角形（UE の数から引く）


def ue_side(layer):
    p = EXP + "/data/placements_%s.json" % layer
    if not os.path.exists(p):
        return None
    d = json.load(open(p, encoding="utf-8"))
    if "actors" not in d:          # L10_lights = 点光源の表（部品ではない）= v01 と同じく「光の数」で突き合わせる
        return None
    n, tris, lo, hi, lights = 0, 0, np.full(3, 1e18), np.full(3, -1e18), 0
    for a in d["actors"]:
        if a["cls"] in ("PointLight", "SpotLight"):
            lights += 1
            continue
        for c in a["comps"]:
            if not c.get("mesh") or not c.get("visible", True) or c.get("hidden_in_game"):
                continue
            k = c.get("n_inst", 1) if "Instanced" in c["cls"] else 1
            t = MESH.get(c["mesh"], {}).get("tris_lod0", 0)
            n += k
            tris += t * k
            b = c.get("bounds_cm")
            if b:
                o, e = np.array(b["origin"]), np.array(b["extent"])
                lo = np.minimum(lo, o - e)
                hi = np.maximum(hi, o + e)
    if layer in GLOW_SPLIT:
        tris -= GLOW_SPLIT[layer][1]
    return {"parts": n, "tris": tris, "lights": lights, "min_m": (lo / 100).round(2).tolist() if n else None, "max_m": (hi / 100).round(2).tolist() if n else None}


def gl_to_ue_m(v):
    return [v[0], v[2], v[1]]       # glTF (x, y 上, z) → UE の軸の並び (X, Y, Z) の m


def tri_side(layer):
    t = time.time()
    s = trimesh.load(EXP + "/scene/%s/%s.gltf" % (layer, layer), force="scene")
    nodes = list(s.graph.nodes_geometry)
    tris = sum(len(s.geometry[s.graph[n][1]].faces) for n in nodes)
    if nodes:
        b = s.bounds
        lo, hi = gl_to_ue_m(b[0]), gl_to_ue_m(b[1])
    else:
        lo = hi = None
    return {"parts": len(nodes), "tris": int(tris), "min_m": [round(x, 2) for x in lo] if lo else None, "max_m": [round(x, 2) for x in hi] if hi else None, "sec": round(time.time() - t, 1)}


def own_side(layer):
    G = P.Gltf(EXP + "/scene/%s/%s.gltf" % (layer, layer))
    Wm = P.node_mats(G.g)
    n, tris, lo, hi = 0, 0, np.full(3, 1e18), np.full(3, -1e18)
    prim_tris = {}
    for ni, nd in enumerate(G.g.get("nodes", [])):
        if "mesh" not in nd:
            continue
        n += 1
        for pi, p in enumerate(G.g["meshes"][nd["mesh"]]["primitives"]):
            key = (nd["mesh"], pi)
            if key not in prim_tris:
                prim_tris[key] = (G.g["accessors"][p["indices"]]["count"] // 3) if "indices" in p else G.g["accessors"][p["attributes"]["POSITION"]]["count"] // 3
            tris += prim_tris[key]
            pos = G.accessor(p["attributes"]["POSITION"]).astype(np.float64)
            wp = (np.c_[pos, np.ones(len(pos))] @ Wm[ni].T)[:, :3]
            lo = np.minimum(lo, wp.min(axis=0))
            hi = np.maximum(hi, wp.max(axis=0))
    lights = len(G.g.get("extensions", {}).get("KHR_lights_punctual", {}).get("lights", []))
    return {"parts": n, "tris": int(tris), "lights": lights, "min_m": [round(x, 2) for x in gl_to_ue_m(lo)] if n else None, "max_m": [round(x, 2) for x in gl_to_ue_m(hi)] if n else None}


def structure(layer):
    d = EXP + "/scene/" + layer
    g = json.load(open(d + "/%s.gltf" % layer, encoding="utf-8"))
    errs = []
    for i, b in enumerate(g.get("buffers", [])):
        p = os.path.join(d, b["uri"])
        if not os.path.exists(p):
            errs.append("buffer 無い %s" % b["uri"])
        elif os.path.getsize(p) != b["byteLength"]:
            errs.append("buffer 長さ違い %s" % b["uri"])
    for i, bv in enumerate(g.get("bufferViews", [])):
        b = g["buffers"][bv["buffer"]]
        if bv.get("byteOffset", 0) + bv["byteLength"] > b["byteLength"]:
            errs.append("bufferView %d が buffer を越える" % i)
    for i, a in enumerate(g.get("accessors", [])):
        bv = g["bufferViews"][a["bufferView"]]
        size = {5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4}[a["componentType"]] * P.NC[a["type"]]
        stride = bv.get("byteStride", size)
        if a.get("byteOffset", 0) + stride * (a["count"] - 1) + size > bv["byteLength"]:
            errs.append("accessor %d が bufferView を越える" % i)
    for im in g.get("images", []):
        if "uri" in im and not os.path.exists(os.path.join(d, im["uri"])):
            errs.append("絵 無い %s" % im["uri"])
    big = [f for f in os.listdir(d) if os.path.getsize(os.path.join(d, f)) > LIMIT]
    return {"buffers": len(g.get("buffers", [])), "images": len(g.get("images", [])), "errors": errs, "over_5MiB": big}


# ---------------------------------------------------------------- 真上の図
def mat_colors(g, d):
    cache, out = {}, []
    for m in g.get("materials", []):
        pbr = m.get("pbrMetallicRoughness", {})
        c = np.array(pbr.get("baseColorFactor", [0.8, 0.8, 0.8, 1])[:3], dtype=float)
        if "baseColorTexture" in pbr:
            ti = pbr["baseColorTexture"]["index"]
            uri = g["images"][g["textures"][ti]["source"]]["uri"]
            if uri not in cache:
                im = Image.open(os.path.join(d, uri)).convert("RGB").resize((16, 16))
                cache[uri] = (np.asarray(im, dtype=float) / 255.0).reshape(-1, 3).mean(axis=0) ** 2.2
            c = c * cache[uri]
        em = np.array(m.get("emissiveFactor", [0, 0, 0]), dtype=float) * float(m.get("extensions", {}).get("KHR_materials_emissive_strength", {}).get("emissiveStrength", 1.0))
        if em.max() > 0.3:
            c = np.clip(em / max(1.0, em.max()), 0, 1)
        out.append((c, "KHR_materials_unlit" in m.get("extensions", {})))
    return out


def draw_top(layers, size=1600, width_m=500.0):
    tri_list = []
    for layer in layers:
        d = EXP + "/scene/" + layer
        G = P.Gltf(d + "/%s.gltf" % layer)
        Wm = P.node_mats(G.g)
        cols = mat_colors(G.g, d)
        for ni, nd in enumerate(G.g.get("nodes", [])):
            if "mesh" not in nd:
                continue
            for p in G.g["meshes"][nd["mesh"]]["primitives"]:
                pos = G.accessor(p["attributes"]["POSITION"]).astype(np.float64)
                idx = G.accessor(p["indices"]).reshape(-1, 3)
                wp = (np.c_[pos, np.ones(len(pos))] @ Wm[ni].T)[:, :3]
                bx, by, bz = wp[:, 0], -wp[:, 2], wp[:, 1]          # 盤面の m（東・北・上）
                tx, ty, tz = bx[idx], by[idx], bz[idx]
                keep = (tx.max(1) > -width_m / 2) & (tx.min(1) < width_m / 2) & (ty.max(1) > -width_m / 2) & (ty.min(1) < width_m / 2)
                if not keep.any():
                    continue
                tx, ty, tz = tx[keep], ty[keep], tz[keep]
                v1 = np.stack([tx[:, 1] - tx[:, 0], ty[:, 1] - ty[:, 0], tz[:, 1] - tz[:, 0]], 1)
                v2 = np.stack([tx[:, 2] - tx[:, 0], ty[:, 2] - ty[:, 0], tz[:, 2] - tz[:, 0]], 1)
                nrm = np.cross(v1, v2)
                nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-9)
                c, unlit = cols[p.get("material", 0)] if p.get("material") is not None and p["material"] < len(cols) else (np.array([0.8, 0.8, 0.8]), False)
                L = np.array([-0.45, 0.35, 0.82])
                sh = np.ones(len(tx)) if unlit else 0.45 + 0.55 * np.abs(nrm @ (L / np.linalg.norm(L)))
                rgb = np.clip(c[None, :] * sh[:, None], 0, 1) ** (1 / 2.2)
                sx = (tx + width_m / 2) / width_m * size
                sy = (width_m / 2 - ty) / width_m * size
                tri_list.append((tz.max(1), sx, sy, (rgb * 255).astype(np.uint8)))
    zs = np.concatenate([t[0] for t in tri_list])
    sx = np.concatenate([t[1] for t in tri_list])
    sy = np.concatenate([t[2] for t in tri_list])
    rgb = np.concatenate([t[3] for t in tri_list])
    order = np.argsort(zs, kind="stable")
    im = Image.new("RGB", (size, size), (0, 0, 0))
    dr = ImageDraw.Draw(im)
    for i in order:
        c = tuple(int(v) for v in rgb[i])
        dr.polygon([(sx[i, 0], sy[i, 0]), (sx[i, 1], sy[i, 1]), (sx[i, 2], sy[i, 2])], fill=c)
    return im, len(order)


def landmarks():
    """ゲームの真上の床の色（base color）の赤と青の拠点の重心 → 盤面の m。正 = (0, +196) が赤（B・北）・(0, −196) が青（A・南）。"""
    tiles = json.load(open(EXP + "/topdown/tiles.json", encoding="utf-8"))["images"]["top_basecolor_500m.png"]["tiles"]
    res = {}
    for name, sel in (("red_base_B", lambda a: (a[..., 0] > 0.45) & (a[..., 0] > 2.0 * a[..., 1]) & (a[..., 0] > 1.6 * a[..., 2])),
                      ("blue_base_A", lambda a: (a[..., 2] > 0.40) & (a[..., 2] > 2.0 * a[..., 0]) & (a[..., 2] > 1.4 * a[..., 1]))):
        xs, ys, n = 0.0, 0.0, 0
        for t in tiles:
            a = np.asarray(Image.open(EXP + "/" + t["file"]).convert("RGB"), dtype=float) / 255.0
            m = sel(a)
            jj, ii = np.nonzero(m)
            if len(ii):
                bm = t["board_m"]
                px_m = (bm["x_max"] - bm["x_min"]) / a.shape[1]
                xs += float(np.sum(bm["x_min"] + (ii + 0.5) * px_m))
                ys += float(np.sum(bm["y_max"] - (jj + 0.5) * px_m))
                n += len(ii)
        res[name] = {"pixels": n, "centroid_board_m": [round(xs / n, 2), round(ys / n, 2)] if n else None}
    return res


def main():
    rows = []
    for layer in LAYERS:
        u, tr, ow, st = ue_side(layer), tri_side(layer), own_side(layer), structure(layer)
        rows.append({"layer": layer, "ue": u, "trimesh": tr, "own": ow, "structure": st})
        print(layer, "UE", u and (u["parts"], u["tris"]), "trimesh", (tr["parts"], tr["tris"]), "own", (ow["parts"], ow["tris"], ow["lights"]), "err", st["errors"][:2], st["over_5MiB"])
    lm = landmarks()
    print("landmarks", lm)
    t = time.time()
    im, ntri = draw_top(["L09_cloudsea", "L01_ground", "L02_halo", "L03_crystals", "L04_bridges_static", "L05_bridges_standing", "L07_rim", "L90_markers"])
    print("top render tris", ntri, "%.0f s" % (time.time() - t))
    ue = Image.open(EXP + "/topdown/top_game_500m.png").convert("RGB").resize(im.size)
    S = 1000
    comp = Image.new("RGB", (S * 2 + 30, S + 70), (24, 24, 28))
    comp.paste(im.resize((S, S)), (10, 60))
    comp.paste(ue.resize((S, S)), (S + 20, 60))
    dr = ImageDraw.Draw(comp)
    dr.text((14, 8), "glTF (export/map3d/v01/scene: L09+L01+L02+L03+L04+L05+L07+L90) rendered top-down by verify_export.py (PIL, no Blender)", fill=(255, 255, 255))
    dr.text((14, 28), "500 m x 500 m, north up, east right, center = core", fill=(200, 200, 200))
    dr.text((S + 24, 8), "UE game (scene capture in the running match, sky t=90 s, fog/atmosphere off)", fill=(255, 255, 255))
    dr.text((S + 24, 28), "topdown/top_game_500m.png", fill=(200, 200, 200))
    comp.save(OUTD + "/compare_topdown.png", optimize=True)
    json.dump({"layers": rows, "landmarks_topdown_basecolor": lm, "top_render_tris": ntri}, open(OUTD + "/check.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("compare_topdown.png", os.path.getsize(OUTD + "/compare_topdown.png"))


if __name__ == "__main__":
    main()
