"""
PRISMFALL v1.1 — ai_models/ の原本 GLB を無加工のまま実態調査（Blender 不要 / docs/13 §4 の前段）

  uv run --isolated --no-project --with pillow --python 3.12 python tools/inspect_ai_glb_raw.py

出すもの: メッシュ/tris/bbox・マテリアルの PBR 構成（どのテクスチャマップを持つか）・
画像の一覧と解像度・BaseColor の抽出（陰影焼き込みの目視判定用 / scratchpad へ）。
🔴 原本には一切書き込まない（読み取りのみ）。
"""

import io
import json
import os
import struct
import sys

from PIL import Image

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDIR = os.path.join(REPO, "assets", "ai_models")
SCRATCH = sys.argv[1] if len(sys.argv) > 1 else os.path.join(REPO, "assets", "ai_models")


def read_glb(path):
    with open(path, "rb") as fh:
        magic, version, _ = struct.unpack("<III", fh.read(12))
        assert magic == 0x46546C67
        length, ctype = struct.unpack("<II", fh.read(8))
        assert ctype == 0x4E4F534A
        g = json.loads(fh.read(length).decode("utf-8"))
        blob = b""
        head = fh.read(8)
        if len(head) == 8:
            length, ctype = struct.unpack("<II", head)
            if ctype == 0x004E4942:
                blob = fh.read(length)
        return g, version, blob


def image_bytes(g, blob, idx):
    img = g["images"][idx]
    bv = g["bufferViews"][img["bufferView"]]
    off = bv.get("byteOffset", 0)
    return blob[off:off + bv["byteLength"]], img.get("mimeType", "?")


for fn in sorted(os.listdir(INDIR)):
    if not fn.endswith(".glb"):
        continue
    path = os.path.join(INDIR, fn)
    g, version, blob = read_glb(path)
    print("=" * 100)
    print(fn, " (%.1f MB)" % (os.path.getsize(path) / 1048576))

    tris = 0
    lo = hi = None
    for mesh in g.get("meshes", []):
        for prim in mesh.get("primitives", []):
            if "indices" in prim:
                tris += g["accessors"][prim["indices"]]["count"] // 3
            acc = g["accessors"][prim["attributes"]["POSITION"]]
            lo = acc["min"] if lo is None else [min(a, b) for a, b in zip(lo, acc["min"])]
            hi = acc["max"] if hi is None else [max(a, b) for a, b in zip(hi, acc["max"])]
    size = [hi[i] - lo[i] for i in range(3)]
    print("  meshes=%d  nodes=%d  tris=%d  animations=%s  skins=%s"
          % (len(g.get("meshes", [])), len(g.get("nodes", [])), tris,
             len(g.get("animations", [])) if "animations" in g else 0,
             len(g.get("skins", [])) if "skins" in g else 0))
    print("  bbox size (gltf x,y,z) = (%.4f, %.4f, %.4f)   min=%s" %
          (size[0], size[1], size[2], [round(v, 4) for v in lo]))
    print("  extensionsUsed:", g.get("extensionsUsed", []))

    for mi, m in enumerate(g.get("materials", [])):
        pbr = m.get("pbrMetallicRoughness", {})
        maps = {
            "baseColorTexture": "baseColorTexture" in pbr,
            "metallicRoughnessTexture": "metallicRoughnessTexture" in pbr,
            "normalTexture": "normalTexture" in m,
            "occlusionTexture": "occlusionTexture" in m,
            "emissiveTexture": "emissiveTexture" in m,
        }
        print("  material[%d] %-24s maps=%s" % (mi, m.get("name", "?"),
              [k for k, v in maps.items() if v] or ["(no textures)"]))
        print("      metallicFactor=%s roughnessFactor=%s emissiveFactor=%s baseColorFactor=%s ext=%s"
              % (pbr.get("metallicFactor", 1.0), pbr.get("roughnessFactor", 1.0),
                 m.get("emissiveFactor", [0, 0, 0]), pbr.get("baseColorFactor", None),
                 list(m.get("extensions", {}).keys())))

    for ii, img in enumerate(g.get("images", [])):
        data, mime = image_bytes(g, blob, ii)
        im = Image.open(io.BytesIO(data))
        out = os.path.join(SCRATCH, "%s_img%d_%s.png" % (fn[:24], ii, (img.get("name") or "tex").replace("/", "_")[:24]))
        im.save(out)
        print("  image[%d] name=%-28s %s %s -> %s" % (ii, img.get("name"), mime, im.size, os.path.basename(out)))
