# -*- coding: utf-8 -*-
"""C-4H 段 4: glb を読むだけで描く（Blender・UE を使わない）。z バッファの小さなラスタライザ + 基本色のテクスチャ + Lambert。
   使い方（道具として import する）: load(path) → dict(P, UV, T, tex) / render(G, view, size) → RGB の配列（numpy）
   view = (視線の向き d, 上 up) を glTF の座標（X・Y 上・Z）で。画は scratch へだけ書く（追跡ファイルに画素を入れない）。"""
import io, json, os, struct, sys
import numpy as np
from PIL import Image

CT = {5120: (np.int8, 1), 5121: (np.uint8, 1), 5122: (np.int16, 2), 5123: (np.uint16, 2), 5125: (np.uint32, 4), 5126: (np.float32, 4)}
NC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}


def read_glb(path):
    b = open(path, "rb").read()
    magic, _v, length = struct.unpack_from("<III", b, 0)
    assert magic == 0x46546C67
    off, js, bn = 12, None, None
    while off < length:
        clen, ctype = struct.unpack_from("<II", b, off)
        d = b[off + 8: off + 8 + clen]
        if ctype == 0x4E4F534A:
            js = json.loads(d.decode("utf-8"))
        elif ctype == 0x004E4942:
            bn = d
        off += 8 + clen
    return js, bn


def acc(js, bn, i):
    a = js["accessors"][i]
    bv = js["bufferViews"][a["bufferView"]]
    dt, sz = CT[a["componentType"]]
    nc = NC[a["type"]]
    start = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
    stride = bv.get("byteStride", 0) or sz * nc
    if stride == sz * nc:
        arr = np.frombuffer(bn, dtype=dt, count=a["count"] * nc, offset=start).reshape(a["count"], nc)
    else:
        arr = np.stack([np.frombuffer(bn, dtype=dt, count=nc, offset=start + k * stride) for k in range(a["count"])])
    arr = arr.astype(np.float64)
    if a.get("normalized"):
        arr = arr / float(np.iinfo(dt).max)
    return arr


def _node_mat(nd):
    if "matrix" in nd:
        return np.array(nd["matrix"], np.float64).reshape(4, 4).T
    t = nd.get("translation", [0, 0, 0])
    x, y, z, w = nd.get("rotation", [0, 0, 0, 1])
    s = nd.get("scale", [1, 1, 1])
    R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                  [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                  [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
    M = np.eye(4)
    M[:3, :3] = R * np.array(s)[None, :]
    M[:3, 3] = t
    return M


def load(path, want_tex=True):
    js, bn = read_glb(path)
    Ps, UVs, Ts = [], [], []
    texsrc = None

    def walk(i, M):
        nonlocal texsrc
        nd = js["nodes"][i]
        M2 = M @ _node_mat(nd)
        if "mesh" in nd:
            for pr in js["meshes"][nd["mesh"]]["primitives"]:
                P = acc(js, bn, pr["attributes"]["POSITION"])
                P = (np.c_[P, np.ones(len(P))] @ M2.T)[:, :3]
                uv = acc(js, bn, pr["attributes"]["TEXCOORD_0"]) if "TEXCOORD_0" in pr["attributes"] else np.zeros((len(P), 2))
                idx = acc(js, bn, pr["indices"]).astype(np.int64).reshape(-1) if "indices" in pr else np.arange(len(P))
                base = sum(len(q) for q in Ps)
                Ps.append(P)
                UVs.append(uv)
                Ts.append(idx.reshape(-1, 3) + base)
                mi = pr.get("material")
                if mi is not None and texsrc is None:
                    bt = js["materials"][mi].get("pbrMetallicRoughness", {}).get("baseColorTexture")
                    if bt is not None:
                        texsrc = js["textures"][bt["index"]]["source"]
        for c in nd.get("children", []):
            walk(c, M2)

    for r in js["scenes"][js.get("scene", 0)]["nodes"]:
        walk(r, np.eye(4))
    G = {"P": np.concatenate(Ps), "UV": np.concatenate(UVs), "T": np.concatenate(Ts), "js": js}
    if want_tex and texsrc is not None:
        im = js["images"][texsrc]
        bv = js["bufferViews"][im["bufferView"]]
        raw = bn[bv.get("byteOffset", 0): bv.get("byteOffset", 0) + bv["byteLength"]]
        G["tex"] = np.asarray(Image.open(io.BytesIO(raw)).convert("RGB"))
    return G


def basis(d, up):
    d = np.asarray(d, np.float64)
    d = d / np.linalg.norm(d)
    up = np.asarray(up, np.float64)
    r = np.cross(d, up)
    r = r / np.linalg.norm(r)
    u = np.cross(r, d)
    return d, r, u


def render(G, d, up, size=640, pad=0.06, light=(0.4, 0.8, 0.45), bg=(40, 40, 60), tex=True, center=None, half=None):
    """正射影。画面の右 = r・上 = u（d = 視線の向き = カメラから物へ）。戻り = (RGB uint8, 深さ, 画素 → 三角形の番号)"""
    d, r, u = basis(d, up)
    P = G["P"]
    c = P.mean(0) if center is None else np.asarray(center)
    X = (P - c) @ r
    Y = (P - c) @ u
    Z = (P - c) @ d
    hw = max(np.abs(X).max(), np.abs(Y).max()) * (1 + pad) if half is None else half
    sx = (X / hw * 0.5 + 0.5) * (size - 1)
    sy = (0.5 - Y / hw * 0.5) * (size - 1)
    zb = np.full((size, size), np.inf)
    tid = np.full((size, size), -1, np.int64)
    bw = np.zeros((size, size, 3))
    T = G["T"]
    for k, (a, b, cc) in enumerate(T):
        x0, y0, x1, y1, x2, y2 = sx[a], sy[a], sx[b], sy[b], sx[cc], sy[cc]
        xa, xb = int(max(0, np.floor(min(x0, x1, x2)))), int(min(size - 1, np.ceil(max(x0, x1, x2))))
        ya, yb = int(max(0, np.floor(min(y0, y1, y2)))), int(min(size - 1, np.ceil(max(y0, y1, y2))))
        if xb < xa or yb < ya:
            continue
        den = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
        if abs(den) < 1e-12:
            continue
        xs = np.arange(xa, xb + 1)
        ys = np.arange(ya, yb + 1)
        XX, YY = np.meshgrid(xs, ys)
        w0 = ((y1 - y2) * (XX - x2) + (x2 - x1) * (YY - y2)) / den
        w1 = ((y2 - y0) * (XX - x2) + (x0 - x2) * (YY - y2)) / den
        w2 = 1 - w0 - w1
        ins = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
        if not ins.any():
            continue
        zz = w0 * Z[a] + w1 * Z[b] + w2 * Z[cc]
        yy, xx = YY[ins], XX[ins]
        zi = zz[ins]
        cur = zb[yy, xx]
        m = zi < cur
        if not m.any():
            continue
        yy, xx, zi = yy[m], xx[m], zi[m]
        zb[yy, xx] = zi
        tid[yy, xx] = k
        bw[yy, xx] = np.stack([w0[ins][m], w1[ins][m], w2[ins][m]], 1)
    img = np.zeros((size, size, 3), np.float64)
    img[:] = np.array(bg) / 255.0
    hit = tid >= 0
    if hit.any():
        tt = T[tid[hit]]
        Pa, Pb, Pc = P[tt[:, 0]], P[tt[:, 1]], P[tt[:, 2]]
        n = np.cross(Pb - Pa, Pc - Pa)
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
        n[(n @ d) > 0] *= -1.0          # 両面: カメラへ向ける
        L = np.asarray(light, np.float64)
        L /= np.linalg.norm(L)
        shade = 0.35 + 0.65 * np.clip(n @ L, 0, 1)
        if tex and "tex" in G:
            uv = (G["UV"][tt[:, 0]] * bw[hit][:, :1] + G["UV"][tt[:, 1]] * bw[hit][:, 1:2] + G["UV"][tt[:, 2]] * bw[hit][:, 2:3])
            th, tw_ = G["tex"].shape[:2]
            ui = np.clip((uv[:, 0] % 1.0) * (tw_ - 1), 0, tw_ - 1).astype(int)
            vi = np.clip((uv[:, 1] % 1.0) * (th - 1), 0, th - 1).astype(int)
            col = G["tex"][vi, ui] / 255.0
        else:
            col = np.full((hit.sum(), 3), 0.8)
        img[hit] = np.clip(col * shade[:, None], 0, 1)
    return (img * 255).astype(np.uint8), zb, tid, (c, hw, r, u, d)
