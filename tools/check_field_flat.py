"""
PRISMFALL F-2 — 走行面フラット検証リグ（docs/25 §8 / 読み取りのみ）

  py -3 tools/check_field_flat.py <glb> [--scale S] [--region cx,cy,r] [--stride N]

走行面領域（既定 = bbox 中心の内接円 70%）の上向き面（傾き < 60°）について:
  - 法線傾き分布（面積重み）: ≤2° / 2..5° / 5..15° / >15°
  - 表面うねり z-RMS（主プラトー ±2m 窓内・実寸 m）
docs/25 §8 閾値で PASS/FAIL 判定 → F-1.5 の再発を定量で防止する。
🔴 原本には一切書き込まない。
"""

import json
import math
import os
import struct
import sys
from array import array

sys.stdout.reconfigure(errors="replace")


def read_glb(path):
    with open(path, "rb") as fh:
        magic, _v, _t = struct.unpack("<III", fh.read(12))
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


def accessor_floats(g, blob, idx):
    acc = g["accessors"][idx]
    bv = g["bufferViews"][acc["bufferView"]]
    base = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
    n = acc["count"]
    ncomp = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[acc["type"]]
    stride = bv.get("byteStride") or ncomp * 4
    if stride == ncomp * 4:
        flat = array("f")
        flat.frombytes(blob[base:base + n * ncomp * 4])
        return flat
    flat = array("f")
    for i in range(n):
        flat.extend(struct.unpack_from("<%df" % ncomp, blob, base + i * stride))
    return flat


def accessor_indices(g, blob, idx):
    acc = g["accessors"][idx]
    bv = g["bufferViews"][acc["bufferView"]]
    base = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
    code, w = {5121: ("B", 1), 5123: ("H", 2), 5125: ("I", 4)}[acc["componentType"]]
    out = array(code)
    out.frombytes(blob[base:base + acc["count"] * w])
    return out


def mat_mul(a, b):
    return [sum(a[r * 4 + k] * b[k * 4 + c] for k in range(4)) for r in range(4) for c in range(4)]


def node_matrix(nd):
    if "matrix" in nd:
        m = nd["matrix"]
        return [m[c * 4 + r] for r in range(4) for c in range(4)]
    t = nd.get("translation", [0, 0, 0])
    q = nd.get("rotation", [0, 0, 0, 1])
    s = nd.get("scale", [1, 1, 1])
    x, y, z, w = q
    R = [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w),
         2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w),
         2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]
    return [R[0] * s[0], R[1] * s[1], R[2] * s[2], t[0],
            R[3] * s[0], R[4] * s[1], R[5] * s[2], t[1],
            R[6] * s[0], R[7] * s[1], R[8] * s[2], t[2],
            0, 0, 0, 1]


def xform(m, v):
    return (m[0] * v[0] + m[1] * v[1] + m[2] * v[2] + m[3],
            m[4] * v[0] + m[5] * v[1] + m[6] * v[2] + m[7],
            m[8] * v[0] + m[9] * v[1] + m[10] * v[2] + m[11])


IDENT = [1.0, 0, 0, 0, 0, 1.0, 0, 0, 0, 0, 1.0, 0, 0, 0, 0, 1.0]

# docs/25 §8 の閾値
TH_TILT2_PCT = 3.0     # 傾き >2° の面積比 上限 %
TH_TILT5_PCT = 0.5     # 傾き >5° の面積比 上限 %
TH_ZRMS_M = 0.15       # 表面うねり RMS 上限 (m)


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    path = sys.argv[1]
    S = 1.0
    if "--scale" in sys.argv:
        S = float(sys.argv[sys.argv.index("--scale") + 1])
    stride_tri = 2
    if "--stride" in sys.argv:
        stride_tri = int(sys.argv[sys.argv.index("--stride") + 1])
    region = None
    if "--region" in sys.argv:
        region = [float(v) for v in sys.argv[sys.argv.index("--region") + 1].split(",")]

    g, blob = read_glb(path)
    print("=" * 88)
    print("[FLAT] %s  (%.1f MB)  scale=%.1f  stride=1/%d" %
          (os.path.basename(path), os.path.getsize(path) / 1048576, S, stride_tri))

    # 1パス目: bbox（region 既定値のため）
    bbox = [[1e9] * 3, [-1e9] * 3]
    faces = []   # (cx, cy, h, area, tilt_deg)  平面 = glTF x,z / 高さ = y

    def walk(node_idx, parent_m, collect):
        nd = g["nodes"][node_idx]
        m = mat_mul(parent_m, node_matrix(nd))
        if "mesh" in nd:
            for prim in g["meshes"][nd["mesh"]].get("primitives", []):
                pos = accessor_floats(g, blob, prim["attributes"]["POSITION"])
                if "indices" in prim:
                    idxs = accessor_indices(g, blob, prim["indices"])
                else:
                    idxs = array("I", range(len(pos) // 3))
                ntri = len(idxs) // 3
                for t in range(0, ntri, stride_tri):
                    i0, i1, i2 = idxs[t * 3], idxs[t * 3 + 1], idxs[t * 3 + 2]
                    a = xform(m, (pos[i0 * 3], pos[i0 * 3 + 1], pos[i0 * 3 + 2]))
                    b = xform(m, (pos[i1 * 3], pos[i1 * 3 + 1], pos[i1 * 3 + 2]))
                    c = xform(m, (pos[i2 * 3], pos[i2 * 3 + 1], pos[i2 * 3 + 2]))
                    for p in (a, b, c):
                        for k in range(3):
                            bbox[0][k] = min(bbox[0][k], p[k])
                            bbox[1][k] = max(bbox[1][k], p[k])
                    if not collect:
                        continue
                    ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
                    vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
                    nx = uy * vz - uz * vy
                    ny = uz * vx - ux * vz
                    nz2 = ux * vy - uy * vx
                    ln = math.sqrt(nx * nx + ny * ny + nz2 * nz2)
                    if ln < 1e-12:
                        continue
                    n_up = abs(ny) / ln
                    if n_up < 0.5:          # 傾き 60° 超 = 壁・柱 → 走行面ではない
                        continue
                    fx = (a[0] + b[0] + c[0]) / 3
                    fy = (a[2] + b[2] + c[2]) / 3
                    fh = (a[1] + b[1] + c[1]) / 3
                    if region and math.hypot(fx - region[0], fy - region[1]) > region[2]:
                        continue
                    faces.append((fx, fy, fh, ln * 0.5,
                                  math.degrees(math.acos(min(1.0, n_up)))))
        for ch in nd.get("children", []):
            walk(ch, m, collect)

    scene = g["scenes"][g.get("scene", 0)]
    if region is None:
        for n in scene["nodes"]:
            walk(n, IDENT, False)
        cx = (bbox[0][0] + bbox[1][0]) / 2
        cy = (bbox[0][2] + bbox[1][2]) / 2
        r = 0.35 * min(bbox[1][0] - bbox[0][0], bbox[1][2] - bbox[0][2])
        region = [cx, cy, r]
        print("  region(既定) = 中心(%.3f, %.3f) r=%.3f（内接円 70%%）" % (cx, cy, r))
    for n in scene["nodes"]:
        walk(n, IDENT, True)

    if not faces:
        print("  上向き面なし → FAIL")
        return 1
    total = sum(f[3] for f in faces)
    a2 = sum(f[3] for f in faces if f[4] > 2.0) / total * 100
    a5 = sum(f[3] for f in faces if f[4] > 5.0) / total * 100
    a15 = sum(f[3] for f in faces if f[4] > 15.0) / total * 100

    # 主プラトー: 高さの面積重みモード → ±2m(実寸) 窓で z-RMS
    hs = sorted((f[2], f[3]) for f in faces)
    NB = 200
    h0, h1 = hs[0][0], hs[-1][0]
    H = max(1e-9, h1 - h0)
    hist = [0.0] * NB
    for h, a in hs:
        hist[min(NB - 1, int((h - h0) / H * NB))] += a
    mode_h = h0 + (hist.index(max(hist)) + 0.5) / NB * H
    win = 2.0 / S
    sel = [(f[2], f[3]) for f in faces if abs(f[2] - mode_h) < win]
    wsum = sum(a for _h, a in sel)
    mean = sum(h * a for h, a in sel) / wsum
    zrms = math.sqrt(sum((h - mean) ** 2 * a for h, a in sel) / wsum) * S

    print("  上向き面 %d 枚（走行面候補・傾き<60°）  面積計(raw) %.4f" % (len(faces), total))
    print("  [傾き分布] >2°: %.2f%%   >5°: %.2f%%   >15°: %.2f%%" % (a2, a5, a15))
    print("  [うねり]   主プラトー h=%.4f(raw)  z-RMS = %.3f m（±2m 窓・実寸）" % (mode_h, zrms))
    ok2 = a2 <= TH_TILT2_PCT
    ok5 = a5 <= TH_TILT5_PCT
    okz = zrms <= TH_ZRMS_M
    print("  [判定] tilt>2%% ≤%.1f: %s   tilt>5%% ≤%.1f: %s   z-RMS ≤%.2fm: %s" %
          (TH_TILT2_PCT, "OK" if ok2 else "NG", TH_TILT5_PCT, "OK" if ok5 else "NG",
           TH_ZRMS_M, "OK" if okz else "NG"))
    print("  [FLAT] %s" % ("PASS" if (ok2 and ok5 and okz) else "FAIL（走行面として不適）"))
    return 0 if (ok2 and ok5 and okz) else 1


if __name__ == "__main__":
    sys.exit(main())
