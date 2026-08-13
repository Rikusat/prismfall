"""
PRISMFALL A-2 — GM_*.glb をファイルから直接検証（Blender 不要）

  uv run --isolated --no-project --python 3.12 python tools/check_machine_glb.py

**軸の整合を検証するのが主目的。**
A-1 のブレードは glTF 上で「原点=根元 / 長さ方向 = −Z」に出ている。
各機体のソケットノードの回転をブレードのローカル −Z に適用したとき、
機体中心から外向き（放射方向）を向くかを計算で確かめる。

機体とブレードは**同じ Y-up 変換**を通るので、UE 側で全体がどう向くかに関わらず
**両者の相対姿勢は保たれる**。ここで確認できるのはその相対関係であり、
ワールド全体の向きは P0 の UE 疎通で別途実測する（docs/04）。

併せて **dims_status が glTF extras に刻まれているか**も確認する
（暫定寸法のファイルが「確定値」として独り歩きする事故を防ぐため）。
"""

import json
import math
import os
import struct
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDIR = os.path.join(REPO, "assets", "machines")

L3 = 0.40
S3 = math.sqrt(3.0)
TOL = 1.5e-3
MATERIALS = ["METAL_BODY", "METAL_SUB", "GLOW_CORE", "GLOW_LINE", "BLADE_CRYSTAL"]

# key: (全幅, 高さ, socket_radius, dims_status)
SPEC = {
    "GM_SPINNER":   (1.35, 0.35, 0.3794, "confirmed"),
    "GM_TRIEDGE":   (1.15, 0.30, 0.2640, "provisional"),
    "GM_RINGBLADE": (1.55, 0.40, 0.4949, "provisional"),
    "GM_CROSSGEAR":     (1.35, 0.35, 0.3794, "provisional"),
    "GM_STARBLADE": (1.45, 0.32, 0.4372, "provisional"),
    "GM_COREDRILL": (1.60, 0.45, 0.5238, "provisional"),
}


def read_glb_json(path):
    with open(path, "rb") as fh:
        magic, version, _ = struct.unpack("<III", fh.read(12))
        assert magic == 0x46546C67, "not a GLB"
        length, ctype = struct.unpack("<II", fh.read(8))
        assert ctype == 0x4E4F534A, "first chunk is not JSON"
        return json.loads(fh.read(length).decode("utf-8")), version


def quat_rotate(q, v):
    x, y, z, w = q
    tx = 2.0 * (y * v[2] - z * v[1])
    ty = 2.0 * (z * v[0] - x * v[2])
    tz = 2.0 * (x * v[1] - y * v[0])
    return (v[0] + w * tx + (y * tz - z * ty),
            v[1] + w * ty + (z * tx - x * tz),
            v[2] + w * tz + (x * ty - y * tx))


rows, failures = [], []
for key, (width, height, sr, dims) in SPEC.items():
    path = os.path.join(INDIR, key + ".glb")
    if not os.path.exists(path):
        failures.append((key, "file missing"))
        continue

    g, version = read_glb_json(path)
    nodes = g["nodes"]
    by_name = {n.get("name"): n for n in nodes}
    mats = [m.get("name") for m in g.get("materials", [])]

    lo = hi = None
    per_mat = {}
    for mesh in g.get("meshes", []):
        for prim in mesh.get("primitives", []):
            acc = g["accessors"][prim["attributes"]["POSITION"]]
            lo = acc["min"] if lo is None else [min(a, b) for a, b in zip(lo, acc["min"])]
            hi = acc["max"] if hi is None else [max(a, b) for a, b in zip(hi, acc["max"])]
            if "indices" in prim:
                t = g["accessors"][prim["indices"]]["count"] // 3
                per_mat[prim.get("material")] = per_mat.get(prim.get("material"), 0) + t
    size = [hi[i] - lo[i] for i in range(3)]          # glTF は Y-up -> Y が機体高
    total_tris = sum(per_mat.values())

    extras = by_name.get(key, {}).get("extras", {}) or {}
    r_tip = sr + L3

    axes_ok, tip_xs = True, []
    for i in range(1, 4):
        n = by_name.get("%s_SOCKET_%02d" % (key, i))
        if n is None:
            axes_ok = False
            continue
        t = n.get("translation", [0, 0, 0])
        q = n.get("rotation", [0, 0, 0, 1])
        d = quat_rotate(q, (0.0, 0.0, -1.0))
        r_sock = math.hypot(t[0], t[2])
        tip = (t[0] + d[0] * L3, t[1] + d[1] * L3, t[2] + d[2] * L3)
        tip_xs.append(tip[0])
        dot = (t[0] / r_sock) * d[0] + (t[2] / r_sock) * d[2]
        axes_ok = axes_ok and (abs(dot - 1.0) < 1e-4 and abs(d[1]) < 1e-6
                               and abs(r_sock - sr) < TOL
                               and abs(math.hypot(tip[0], tip[2]) - r_tip) < TOL)

    measured_width = (max(tip_xs) - min(tip_xs)) if len(tip_xs) == 3 else 0.0
    checks = {
        "gltf2": version == 2,
        "materials_5": mats == MATERIALS,
        # ★ 5スロットすべてに実際の面があること。スロット名だけ揃っていても
        #   面が付いていない事故がある（A-5 で id() ベースの面判定バグを踏んだ）
        "every_material_has_faces": all(per_mat.get(i, 0) > 0 for i in range(len(MATERIALS))),
        # ★ 分布まで見る。BLADE_CRYSTAL は結晶パッド3個、GLOW_CORE はコア結晶だけなので
        #   どちらも全体の 10% を超えることはない。**超えたらマテリアルの誤配**。
        #   絶対数ではなく割合で見るのは、remove_doubles による面数の揺れを許容するため。
        #   （id() ベースの面判定バグ時は BLADE_CRYSTAL が 54% を占めていた）
        "blade_crystal_share_ok": per_mat.get(4, 0) <= 0.10 * max(1, total_tris),
        "glow_core_share_ok": per_mat.get(2, 0) <= 0.10 * max(1, total_tris),
        "height": abs(size[1] - height) < 1e-4,
        "sockets_3": sum(1 for n in nodes if (n.get("name") or "").startswith(key + "_SOCKET_")) == 3,
        "axes_outward": axes_ok,
        "width": abs(measured_width - S3 * r_tip) < TOL,
        "extras_dims_status": extras.get("dims_status") == dims,
        "extras_has_source": bool(extras.get("source")),
    }
    bad = [k for k, v in checks.items() if not v]
    if bad:
        failures.append((key, bad))
    rows.append((key, dims, width, measured_width, size[1], sr, 2 * r_tip,
                 os.path.getsize(path), "OK" if not bad else ",".join(bad),
                 [per_mat.get(i, 0) for i in range(len(MATERIALS))]))

print("%-14s %-12s %7s %9s %7s %8s %9s %8s  %s" % (
    "machine", "dims", "SPEC幅", "実測全幅", "高さ", "socket", "スイープ", "bytes", "result"))
for r in rows:
    print("%-14s %-12s %7.2f %9.4f %7.4f %8.4f %9.4f %8d  %s" % r[:9])
print("\ntris/material  ※順は %s" % MATERIALS)
for r in rows:
    print("  %-14s %s" % (r[0], r[9]))

print("\ntotal bytes : %d" % sum(r[7] for r in rows))
print("checked     : %d / 6" % len(rows))
print("\nALL OK" if not failures else "\nFAILED: %s" % failures)
sys.exit(1 if failures else 0)
