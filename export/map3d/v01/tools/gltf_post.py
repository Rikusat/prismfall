# -*- coding: utf-8 -*-
"""gltf_post.py — UE が書いた層の glTF を、枝 map3d-export の形へ直す（UE なし・Python + numpy + PIL）。

- 網のデータ（.bin）を bufferView ごとに 4 MiB 以下の塊へ分ける（Ric 2026-11-29: 全部のファイルを 5 MiB 以下・LFS なし）
- 指定の網（GLOW_W）の三角形を、世界の高さで残す / 捨てる（コアの上の輪 = 世界 / 床の線 = 試合の印）
- 5 MiB を越える PNG は、まず RGB へ（透明が無ければ）・最大の圧縮で書き直し、なお越えれば半分ずつ縮める（縮めた物は記録する）
- 使われなくなった accessor・bufferView を取り除いて番号を詰める
使い方: py -3 -X utf8 gltf_post.py <UE の層のフォルダ> <出す先のフォルダ> [--keep-above-y 20 | --drop-above-y 20] [--mesh GLOW_W]
"""
import argparse
import json
import os
import shutil
import struct
import sys

import numpy as np
from PIL import Image

LIMIT = 5 * 1024 * 1024          # リポジトリの pre-commit の線（5 MiB を越えたら拒む）
CHUNK = 4 * 1024 * 1024          # .bin の塊の目安（線との余白 1 MiB）
PNG_LIMIT = 5 * 1024 * 1024 - 64 * 1024
CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def node_mats(g):
    """各節の世界の行列（4x4・列ベクトル）。"""
    n = len(g.get("nodes", []))
    par = [-1] * n
    for i, nd in enumerate(g.get("nodes", [])):
        for c in nd.get("children", []):
            par[c] = i
    local = []
    for nd in g.get("nodes", []):
        if "matrix" in nd:
            m = np.array(nd["matrix"], dtype=np.float64).reshape(4, 4).T
        else:
            t = np.array(nd.get("translation", [0, 0, 0]), dtype=np.float64)
            q = nd.get("rotation", [0, 0, 0, 1])
            s = np.array(nd.get("scale", [1, 1, 1]), dtype=np.float64)
            x, y, z, w = q
            r = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                          [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                          [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
            m = np.eye(4)
            m[:3, :3] = r * s[None, :]
            m[:3, 3] = t
        local.append(m)
    world = [None] * n

    def get(i):
        if world[i] is None:
            world[i] = local[i] if par[i] < 0 else get(par[i]) @ local[i]
        return world[i]
    for i in range(n):
        get(i)
    return world


class Gltf:
    def __init__(self, path):
        self.dir = os.path.dirname(path)
        self.path = path
        with open(path, encoding="utf-8") as f:
            self.g = json.load(f)
        self.bufs = []
        for b in self.g.get("buffers", []):
            with open(os.path.join(self.dir, b["uri"]), "rb") as f:
                self.bufs.append(bytearray(f.read()))
        self.extra = []   # 足した bufferView の中身（後で塊へ）

    def view_bytes(self, vi):
        bv = self.g["bufferViews"][vi]
        if "_extra" in bv:
            return self.extra[bv["_extra"]]
        b = self.bufs[bv.get("buffer", 0)]
        o = bv.get("byteOffset", 0)
        return bytes(b[o:o + bv["byteLength"]])

    def accessor(self, ai):
        a = self.g["accessors"][ai]
        dt = CT[a["componentType"]]
        nc = NC[a["type"]]
        raw = self.view_bytes(a["bufferView"])
        bv = self.g["bufferViews"][a["bufferView"]]
        stride = bv.get("byteStride", 0)
        off = a.get("byteOffset", 0)
        itemsize = np.dtype(dt).itemsize * nc
        if stride and stride != itemsize:
            arr = np.frombuffer(raw, dtype=np.uint8)
            out = np.empty((a["count"], nc), dtype=dt)
            for i in range(a["count"]):
                out[i] = np.frombuffer(raw[off + i * stride: off + i * stride + itemsize], dtype=dt)
            return out
        return np.frombuffer(raw[off: off + itemsize * a["count"]], dtype=dt).reshape(a["count"], nc)

    def add_view(self, data, target=None):
        self.extra.append(bytes(data))
        bv = {"buffer": 0, "byteLength": len(data), "_extra": len(self.extra) - 1}
        if target:
            bv["target"] = target
        self.g["bufferViews"].append(bv)
        return len(self.g["bufferViews"]) - 1

    def filter_mesh_tris(self, mesh_name_suffix, keep):
        """mesh の名前が suffix で終わる網の三角形を、世界の高さ（glTF の y = m）で選ぶ。keep(y_centroid) → bool"""
        W = node_mats(self.g)
        hits = [(ni, nd["mesh"]) for ni, nd in enumerate(self.g["nodes"]) if "mesh" in nd and self.g["meshes"][nd["mesh"]].get("name", "").endswith(mesh_name_suffix)]
        rep = []
        for ni, mi in hits:
            users = [i for i, nd in enumerate(self.g["nodes"]) if nd.get("mesh") == mi]
            assert len(users) == 1, "網 %s が複数の節で使われている = 節ごとに分ける処理が要る" % mi
            M = W[ni]
            mesh = self.g["meshes"][mi]
            newp = []
            for p in mesh["primitives"]:
                pos = self.accessor(p["attributes"]["POSITION"]).astype(np.float64)
                idx = self.accessor(p["indices"]).reshape(-1).astype(np.int64) if "indices" in p else np.arange(len(pos))
                tri = idx.reshape(-1, 3)
                wp = (np.c_[pos, np.ones(len(pos))] @ M.T)[:, :3]
                cy = wp[tri].mean(axis=1)[:, 1]
                sel = np.array([keep(y) for y in cy], dtype=bool)
                n0, n1 = len(tri), int(sel.sum())
                rep.append({"node": self.g["nodes"][ni].get("name"), "mesh": mesh.get("name"), "tris_before": n0, "tris_after": n1,
                            "y_min": float(cy.min()), "y_max": float(cy.max())})
                if n1 == 0:
                    continue
                t2 = tri[sel].reshape(-1).astype(np.uint32)
                vi = self.add_view(t2.tobytes(), 34963)
                self.g["accessors"].append({"bufferView": vi, "componentType": 5125, "count": int(len(t2)), "type": "SCALAR",
                                            "min": [int(t2.min())], "max": [int(t2.max())]})
                p = dict(p)
                p["indices"] = len(self.g["accessors"]) - 1
                newp.append(p)
            if newp:
                mesh["primitives"] = newp
            else:
                del self.g["nodes"][ni]["mesh"]
        return rep

    def gc(self):
        """使われていない accessor・bufferView を取り除いて番号を詰める。"""
        g = self.g
        used_acc = set()
        for m in g.get("meshes", []):
            for p in m["primitives"]:
                used_acc.update(p.get("attributes", {}).values())
                if "indices" in p:
                    used_acc.add(p["indices"])
                for t in p.get("targets", []):
                    used_acc.update(t.values())
        for s in g.get("skins", []):
            if "inverseBindMatrices" in s:
                used_acc.add(s["inverseBindMatrices"])
        for an in g.get("animations", []):
            for sm in an.get("samplers", []):
                used_acc.add(sm["input"])
                used_acc.add(sm["output"])
        amap = {o: n for n, o in enumerate(sorted(used_acc))}
        used_bv = set(g["accessors"][a]["bufferView"] for a in used_acc if "bufferView" in g["accessors"][a])
        for im in g.get("images", []):
            if "bufferView" in im:
                used_bv.add(im["bufferView"])
        bmap = {o: n for n, o in enumerate(sorted(used_bv))}
        g["accessors"] = [g["accessors"][o] for o in sorted(used_acc)]
        for a in g["accessors"]:
            if "bufferView" in a:
                a["bufferView"] = bmap[a["bufferView"]]
        g["bufferViews"] = [g["bufferViews"][o] for o in sorted(used_bv)]
        for im in g.get("images", []):
            if "bufferView" in im:
                im["bufferView"] = bmap[im["bufferView"]]
        for m in g.get("meshes", []):
            for p in m["primitives"]:
                p["attributes"] = {k: amap[v] for k, v in p["attributes"].items()}
                if "indices" in p:
                    p["indices"] = amap[p["indices"]]
                if "targets" in p:
                    p["targets"] = [{k: amap[v] for k, v in t.items()} for t in p["targets"]]
        for s in g.get("skins", []):
            if "inverseBindMatrices" in s:
                s["inverseBindMatrices"] = amap[s["inverseBindMatrices"]]
        for an in g.get("animations", []):
            for sm in an.get("samplers", []):
                sm["input"] = amap[sm["input"]]
                sm["output"] = amap[sm["output"]]

    def write_split(self, dest_dir, base):
        """bufferView を 4 MiB 以下の .bin の塊へ詰めて書く。"""
        os.makedirs(dest_dir, exist_ok=True)
        chunks, cur, cur_len = [], [], 0
        for vi, bv in enumerate(self.g["bufferViews"]):
            data = self.view_bytes(vi)
            pad = (-cur_len) % 16
            if cur and cur_len + pad + len(data) > CHUNK:
                chunks.append(cur)
                cur, cur_len, pad = [], 0, 0
            if len(data) > LIMIT:
                raise SystemExit("🔴 1 つの bufferView が 5 MiB を越える（%s %d bytes）= accessor を分ける処理が要る" % (base, len(data)))
            cur.append((vi, cur_len + pad, data))
            cur_len += pad + len(data)
        if cur:
            chunks.append(cur)
        bufs = []
        for ci, ch in enumerate(chunks):
            fn = "%s_%03d.bin" % (base, ci)
            out = bytearray()
            for vi, off, data in ch:
                if len(out) < off:
                    out.extend(b"\0" * (off - len(out)))
                out.extend(data)
                bv = self.g["bufferViews"][vi]
                bv["buffer"] = ci
                bv["byteOffset"] = off
                bv.pop("_extra", None)
            with open(os.path.join(dest_dir, fn), "wb") as f:
                f.write(out)
            bufs.append({"uri": fn, "byteLength": len(out)})
        self.g["buffers"] = bufs
        return bufs


def fix_png(path):
    """5 MiB を越える PNG を直す。戻り = None（そのまま）/ 記録の dict。"""
    sz = os.path.getsize(path)
    if sz <= PNG_LIMIT:
        return None
    im = Image.open(path)
    im.load()
    w0, h0 = im.size
    rec = {"file": os.path.basename(path), "bytes_before": sz, "size_before": [w0, h0], "mode_before": im.mode}
    if im.mode == "RGBA" and im.getchannel("A").getextrema() == (255, 255):
        im = im.convert("RGB")
    im.save(path, optimize=True, compress_level=9)
    while os.path.getsize(path) > PNG_LIMIT:
        w, h = im.size
        im = im.resize((max(1, w // 2), max(1, h // 2)), Image.LANCZOS)
        im.save(path, optimize=True, compress_level=9)
    rec.update({"bytes_after": os.path.getsize(path), "size_after": list(im.size), "mode_after": im.mode,
                "downscaled": list(im.size) != [w0, h0]})
    return rec


def process(src_dir, dest_dir, layer, filt=None, mesh="GLOW_W"):
    src = os.path.join(src_dir, layer + ".gltf")
    G = Gltf(src)
    rep = {"layer": layer, "filter": None, "png": []}
    if filt:
        kind, y = filt
        keep = (lambda v: v > y) if kind == "keep_above" else (lambda v: v <= y)
        rep["filter"] = {"mesh": mesh, "rule": "%s y=%.2f m" % (kind, y), "result": G.filter_mesh_tris(mesh, keep)}
    G.gc()
    if os.path.isdir(dest_dir):
        shutil.rmtree(dest_dir)
    bufs = G.write_split(dest_dir, layer)
    for im in G.g.get("images", []):
        if "uri" in im:
            shutil.copy2(os.path.join(src_dir, im["uri"]), os.path.join(dest_dir, im["uri"]))
            r = fix_png(os.path.join(dest_dir, im["uri"]))
            if r:
                rep["png"].append(r)
    G.g.setdefault("asset", {})["extras"] = {"map3d": "X-GEAR ハローベイスン v01・層 %s・.bin は 4 MiB ごとに分けた（%d 個）" % (layer, len(bufs))}
    with open(os.path.join(dest_dir, layer + ".gltf"), "w", encoding="utf-8") as f:
        json.dump(G.g, f, ensure_ascii=False, separators=(",", ":"))
    sizes = {fn: os.path.getsize(os.path.join(dest_dir, fn)) for fn in os.listdir(dest_dir)}
    over = {k: v for k, v in sizes.items() if v > LIMIT}
    rep.update({"files": len(sizes), "bytes": sum(sizes.values()), "bins": len(bufs), "over_limit": over})
    return rep


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("src_dir")
    ap.add_argument("dest_dir")
    ap.add_argument("--layer", required=True)
    ap.add_argument("--keep-above-y", type=float)
    ap.add_argument("--drop-above-y", type=float)
    ap.add_argument("--mesh", default="GLOW_W")
    a = ap.parse_args()
    filt = ("keep_above", a.keep_above_y) if a.keep_above_y is not None else (("drop_above", a.drop_above_y) if a.drop_above_y is not None else None)
    r = process(a.src_dir, a.dest_dir, a.layer, filt, a.mesh)
    print(json.dumps(r, ensure_ascii=False, indent=1))
    if r["over_limit"]:
        sys.exit(2)
