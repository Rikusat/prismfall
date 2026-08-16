"""
PRISMFALL F-2 — twisted tower GLB の走行可能性検品（読み取りのみ / docs/25 §6）

  py -3 tools/check_tower_glb.py [glb_path] [--waypoints S]

出すもの（raw 正規化座標。conform 係数 S は別途）:
  - bbox / tris / 上向き面の高さヒストグラム → 円盤・基壇の検出
  - 螺旋レーン: θ ビンごとの上向き面クラスタ → レーン幅（径方向）/ 半径 / 勾配
  - 入口段差（レーン最下 − 地面）
  - --waypoints S: 二重螺旋をストランド分離し、無人ボット登坂用のウェイポイント列を出力
    （`tools/ue/10_build_f2.py` はこのモジュールを import して同じ計算を使う = 単一実装）
🔴 原本には一切書き込まない。
"""

import json
import math
import os
import struct
import sys
from array import array
from collections import defaultdict

sys.stdout.reconfigure(errors="replace")  # cp932 コンソール対策（既知罠）

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT = os.path.join(
    REPO, "assets", "ai_models",
    "dashboard_image_Twisted_tower_with_glowing_purple_accents_Prism_31_8f04734c.glb")
NTH = 72          # θ ビン数
UP_NZ = 0.80      # 上向き面のしきい値


# ---------------------------------------------------------------- GLB 低レベル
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
        m = nd["matrix"]  # glTF column-major → row-major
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


# ---------------------------------------------------------------- 解析本体
def collect_up_faces(g, blob, stride_tri=2, up_nz=UP_NZ):
    """全ノード平坦化 → 上向き三角形 (cx, cy, h, area, n_up)。
    glTF は +Y up → 平面 = (x, z) / 高さ = y に並べ替える。"""
    faces = []
    bbox = [[1e9] * 3, [-1e9] * 3]
    tris_total = 0

    def walk(node_idx, parent_m):
        nonlocal tris_total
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
                tris_total += ntri
                for t in range(0, ntri, stride_tri):
                    i0, i1, i2 = idxs[t * 3], idxs[t * 3 + 1], idxs[t * 3 + 2]
                    a = xform(m, (pos[i0 * 3], pos[i0 * 3 + 1], pos[i0 * 3 + 2]))
                    b = xform(m, (pos[i1 * 3], pos[i1 * 3 + 1], pos[i1 * 3 + 2]))
                    c = xform(m, (pos[i2 * 3], pos[i2 * 3 + 1], pos[i2 * 3 + 2]))
                    for p in (a, b, c):
                        for k in range(3):
                            bbox[0][k] = min(bbox[0][k], p[k])
                            bbox[1][k] = max(bbox[1][k], p[k])
                    ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
                    vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
                    nx = uy * vz - uz * vy
                    ny = uz * vx - ux * vz
                    nz2 = ux * vy - uy * vx
                    ln = math.sqrt(nx * nx + ny * ny + nz2 * nz2)
                    if ln < 1e-12:
                        continue
                    if ny / ln > up_nz:
                        faces.append(((a[0] + b[0] + c[0]) / 3, (a[2] + b[2] + c[2]) / 3,
                                      (a[1] + b[1] + c[1]) / 3, ln * 0.5, ny / ln))
        for ch in nd.get("children", []):
            walk(ch, m)

    scene = g["scenes"][g.get("scene", 0)]
    for n in scene["nodes"]:
        walk(n, IDENT)
    return faces, bbox, tris_total


def _cluster_stat(b, cluster):
    zs = [c[0] for c in cluster]
    rs = [c[1] for c in cluster]
    return (b, sum(zs) / len(zs), min(rs), max(rs), max(rs) - min(rs),
            sum(c[2] for c in cluster))


def analyze(path, stride_tri=2):
    """検品の全計算。dict を返す（main が印字 / 10_build_f2 が利用）。"""
    g, blob = read_glb(path)
    faces, bbox, tris = collect_up_faces(g, blob, stride_tri=stride_tri)
    h0, h1 = bbox[0][1], bbox[1][1]
    H = h1 - h0

    # 高さヒストグラム（面積重み）→ プラトー
    NB = 80
    hist = [0.0] * NB
    for _x, _y, cz, area, _n in faces:
        hist[min(NB - 1, max(0, int((cz - h0) / H * NB)))] += area
    total_area = sum(hist) or 1.0
    plateaus = [(h0 + (b + 0.5) / NB * H, hist[b] / total_area)
                for b in range(NB) if hist[b] / total_area > 0.02]

    # 中心 = 上層円盤の面積重心
    if plateaus:
        top_z = plateaus[-1][0]
        band = [f for f in faces if abs(f[2] - top_z) < H / NB]
        ca = sum(f[3] for f in band) or 1.0
        cx = sum(f[0] * f[3] for f in band) / ca
        cy = sum(f[1] * f[3] for f in band) / ca
    else:
        cx = (bbox[0][0] + bbox[1][0]) / 2
        cy = (bbox[0][2] + bbox[1][2]) / 2

    plateau_zs = [p[0] for p in plateaus]

    def in_plateau(z):
        return any(abs(z - pz) < H * 0.018 for pz in plateau_zs)

    bins = defaultdict(list)
    for fx, fy, fz, area, _n in faces:
        if in_plateau(fz):
            continue
        r = math.hypot(fx - cx, fy - cy)
        th = math.atan2(fy - cy, fx - cx)
        bins[int((th + math.pi) / (2 * math.pi) * NTH) % NTH].append((fz, r, area))

    lane_samples = []
    for b, lst in bins.items():
        lst.sort()
        cluster = [lst[0]]
        for item in lst[1:]:
            if item[0] - cluster[-1][0] > H * 0.025:
                lane_samples.append(_cluster_stat(b, cluster))
                cluster = [item]
            else:
                cluster.append(item)
        lane_samples.append(_cluster_stat(b, cluster))

    lanes = []
    if lane_samples:
        areas = sorted(s[5] for s in lane_samples)
        a_med = areas[len(areas) // 2]
        lanes = sorted((s for s in lane_samples if s[5] > a_med * 0.5 and s[4] > 0.005),
                       key=lambda s: s[1])
    return dict(path=path, tris=tris, bbox=bbox, h0=h0, H=H, faces_n=len(faces),
                plateaus=plateaus, plateau_zs=plateau_zs, cx=cx, cy=cy, lanes=lanes)


def strand_chains(data, S):
    """二重螺旋のストランド分離。m 単位（×S・z は接地面 = bbox 底基準）の
    チェイン列 [(z, x_planar, y_planar), ...] を返す。planar = (glTF x, glTF z)。"""
    h0, H, cx, cy = data["h0"], data["H"], data["cx"], data["cy"]
    pts = []
    for s in data["lanes"]:
        th = (s[0] + 0.5) / NTH * 2 * math.pi - math.pi
        rm = (s[2] + s[3]) / 2
        pts.append([(s[1] - h0) * S, (cx + rm * math.cos(th)) * S,
                    (cy + rm * math.sin(th)) * S, False])
    pts.sort(key=lambda p: p[0])
    chains = []
    for _ in range(6):
        start = next((p for p in pts if not p[3]), None)
        if start is None:
            break
        chain = [start]
        start[3] = True
        while True:
            cur = chain[-1]
            best, bd = None, 1e9
            for p in pts:
                if p[3]:
                    continue
                dz = p[0] - cur[0]
                dxy = math.hypot(p[1] - cur[1], p[2] - cur[2])
                if dz < -1.5 * S / 100 or dz > 5.0 * S / 100 or dxy > 14.0 * S / 100:
                    continue
                d = math.sqrt(dxy * dxy + (dz * 2) ** 2)
                if d < bd:
                    best, bd = p, d
            if best is None:
                break
            best[3] = True
            chain.append(best)
        chains.append([(p[0], p[1], p[2]) for p in chain])
    return chains


def waypoints_for_build(path, S, stride_tri=2):
    """10_build_f2.py 用: (登坂ウェイポイント列, meta)。
    ウェイポイント = 舌部（最下ストランド）+ 最長ストランド（間引き 1/2）+ 頂上中心。
    座標 = glb ローカル planar (x, y) m・z = 接地面基準 m。"""
    data = analyze(path, stride_tri=stride_tri)
    chains = strand_chains(data, S)
    meta = dict(
        lo_h=data["h0"], hi_h=data["h0"] + data["H"],
        top_disc_h=(data["plateau_zs"][-1] - data["h0"]) * S if data["plateau_zs"] else 0,
        center=(data["cx"] * S, data["cy"] * S),
        footprint=((data["bbox"][1][0] - data["bbox"][0][0]) * S,
                   (data["bbox"][1][2] - data["bbox"][0][2]) * S),
        height=data["H"] * S, chains=[(len(c), c[0][0], c[-1][0]) for c in chains])
    if not chains:
        return [], meta
    tongue = min(chains, key=lambda c: c[0][0])          # 最下から始まる = 入口舌部
    main_ch = max(chains, key=lambda c: c[-1][0] - c[0][0])  # 最大上昇 = 本螺旋
    wps = []
    if tongue is not main_ch:
        wps += [(z, x, y) for z, x, y in tongue]
    # 上部（高さの 63% 超）はねじれリブが密集し直線補間がリブを貫通する（プローブ第8ラン実見）
    # → 間引きなしで実レーンの曲がりに沿わせる。下部は 1/2 間引きのまま
    z_dense = meta["height"] * 0.63
    wps += [p for i, p in enumerate(main_ch)
            if i % 2 == 0 or i == len(main_ch) - 1 or p[0] > z_dense]
    wps.append((meta["top_disc_h"] + 1.0, meta["center"][0], meta["center"][1]))
    return wps, meta


# ---------------------------------------------------------------- CLI
def main():
    args = []
    skip = False
    for a in sys.argv[1:]:
        if skip:
            skip = False
            continue
        if a == "--waypoints":
            skip = True     # 値を1つ消費するフラグ
            continue
        if not a.startswith("--"):
            args.append(a)
    path = args[0] if args else DEFAULT
    data = analyze(path)
    bbox, h0, H = data["bbox"], data["h0"], data["H"]
    W = [bbox[1][k] - bbox[0][k] for k in range(3)]
    print("=" * 88)
    print(os.path.basename(path), " (%.1f MB)" % (os.path.getsize(path) / 1048576))
    print("  tris=%d (sampled 1/2)  bbox(gltf x,y,z) = %.4f x %.4f x %.4f" % (data["tris"], W[0], W[1], W[2]))
    print("  高さ(=y) 範囲 %.4f .. %.4f   footprint(x×z) %.4f × %.4f" % (h0, h0 + H, W[0], W[2]))
    print("  上向き面(n_up>%.2f) = %d 枚" % (UP_NZ, data["faces_n"]))
    print("\n  [高さヒストグラム] 面積比 2%% 超のバンド（円盤・基壇候補）:")
    for zc, frac in data["plateaus"]:
        print("    h=%+.4f (%4.1f%% of up-area)  h_norm=%.3f" % (zc, frac * 100, (zc - h0) / H))
    print("  中心(上層円盤の面積重心) = (%.4f, %.4f)" % (data["cx"], data["cy"]))

    lanes = data["lanes"]
    if lanes:
        widths = sorted(s[4] for s in lanes)
        rmids = sorted((s[2] + s[3]) / 2 for s in lanes)
        print("\n  [螺旋レーン] クラスタ %d 個（面積・幅フィルタ後）" % len(lanes))
        print("    レーン幅(径方向): min=%.4f  p25=%.4f  中央=%.4f  p75=%.4f" %
              (widths[0], widths[len(widths) // 4], widths[len(widths) // 2],
               widths[3 * len(widths) // 4]))
        print("    レーン半径 r_mid: min=%.4f  p25=%.4f  中央=%.4f  p75=%.4f  max=%.4f" %
              (rmids[0], rmids[len(rmids) // 4], rmids[len(rmids) // 2],
               rmids[3 * len(rmids) // 4], rmids[-1]))
        zmin_lane = min(s[1] for s in lanes)
        ground_z = data["plateau_zs"][0] if data["plateau_zs"] else h0
        print("    レーン最下 z=%.4f  基壇プラトー z=%.4f  bbox 底=%.4f → 入口高さ = %.4f" %
              (zmin_lane, ground_z, h0, zmin_lane - h0))

    if "--waypoints" in sys.argv:
        S = float(sys.argv[sys.argv.index("--waypoints") + 1])
        wps, meta = waypoints_for_build(path, S)
        print("\n  [WAYPOINTS] S=%.1f  塔高 %.1fm  頂上円盤 %.1fm  ストランド %s" %
              (S, meta["height"], meta["top_disc_h"],
               ["%d点 z%.1f→%.1f" % c for c in meta["chains"]]))
        print("  登坂経路 %d 点（舌部 + 本螺旋 1/2 間引き + 頂上）:" % len(wps))
        for z, x, y in wps:
            print("    WP %.2f,%.2f,%.2f" % (x, y, z))
    print("\n  ※ raw 正規化値。conform 係数 S の裁定と閾値は docs/25 §6")


if __name__ == "__main__":
    main()
