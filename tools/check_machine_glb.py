"""
PRISMFALL A-2 — GM_SPINNER.glb をファイルから直接検証（Blender 不要）

  uv run --isolated --no-project --python 3.12 python tools/check_machine_glb.py

**軸の整合を検証するのが主目的。**
A-1 のブレードは glTF 上で「原点=根元 / 長さ方向 = −Z」に出ている。
A-2 のソケットノードの回転をブレードのローカル −Z に適用したとき、
機体中心から外向き（放射方向）を向くかを計算で確かめる。

機体とブレードは**同じ Y-up 変換**を通るので、UE 側で全体がどう向くかに関わらず
**両者の相対姿勢は保たれる**。ここで確認できるのはその相対関係であり、
ワールド全体の向きは P0 の UE 疎通で別途実測する（docs/04）。
"""

import json
import math
import os
import struct
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(REPO, "assets", "machines", "GM_SPINNER.glb")

SOCKET_RADIUS = 0.38
L3 = 0.40
R_TIP = SOCKET_RADIUS + L3
S3 = math.sqrt(3.0)
TOL = 1e-4


def read_glb_json(path):
    with open(path, "rb") as fh:
        magic, version, _ = struct.unpack("<III", fh.read(12))
        assert magic == 0x46546C67, "not a GLB"
        length, ctype = struct.unpack("<II", fh.read(8))
        assert ctype == 0x4E4F534A, "first chunk is not JSON"
        return json.loads(fh.read(length).decode("utf-8")), version


def quat_rotate(q, v):
    """glTF quaternion [x,y,z,w] でベクトル v を回す。"""
    x, y, z, w = q
    # t = 2 * (q_vec x v)
    tx = 2.0 * (y * v[2] - z * v[1])
    ty = 2.0 * (z * v[0] - x * v[2])
    tz = 2.0 * (x * v[1] - y * v[0])
    return (v[0] + w * tx + (y * tz - z * ty),
            v[1] + w * ty + (z * tx - x * tz),
            v[2] + w * tz + (x * ty - y * tx))


g, version = read_glb_json(PATH)
nodes = g["nodes"]
by_name = {n.get("name"): (i, n) for i, n in enumerate(nodes)}

print("file        : %s (%d bytes, glTF %d)" % (os.path.basename(PATH), os.path.getsize(PATH), version))
print("nodes       : %s" % [n.get("name") for n in nodes])
print("meshes      : %s" % [m.get("name") for m in g.get("meshes", [])])
print("materials   : %s" % [m.get("name") for m in g.get("materials", [])])

# --- 機体メッシュの bbox（glTF 座標: 幅=X / 高さ=Y / 奥行=Z）
pos_min = pos_max = None
for mesh in g.get("meshes", []):
    for prim in mesh.get("primitives", []):
        acc = g["accessors"][prim["attributes"]["POSITION"]]
        lo, hi = acc["min"], acc["max"]
        pos_min = lo if pos_min is None else [min(a, b) for a, b in zip(pos_min, lo)]
        pos_max = hi if pos_max is None else [max(a, b) for a, b in zip(pos_max, hi)]
size = [round(hi - lo, 5) for lo, hi in zip(pos_min, pos_max)]
print("mesh bbox   : size(X,Y,Z) = %s   ※glTF は Y-up なので Y が機体高" % size)

checks = {
    "gltf_version_2": version == 2,
    "materials_5_in_order": [m.get("name") for m in g.get("materials", [])] ==
                            ["METAL_BODY", "METAL_SUB", "GLOW_CORE", "GLOW_LINE", "BLADE_CRYSTAL"],
    "height_is_0.35": abs(size[1] - 0.35) < TOL,
    "three_socket_nodes": sum(1 for n in nodes if (n.get("name") or "").startswith("SOCKET_BLADE_")) == 3,
}

print("\n=== ソケット軸の検証 ===")
print("A-1 のブレードは glTF ローカルで 長さ方向 = -Z、原点 = 根元")
print("%-18s %-26s %-26s %8s %8s" % ("socket", "位置(x,y,z)", "ブレード-Zの向き", "半径", "先端半径"))
ok_axis = True
tips = []
for i in range(1, 4):
    name = "SOCKET_BLADE_%02d" % i
    if name not in by_name:
        ok_axis = False
        print("  %s MISSING" % name)
        continue
    n = by_name[name][1]
    t = n.get("translation", [0, 0, 0])
    q = n.get("rotation", [0, 0, 0, 1])
    # ブレードの長さ方向はローカル -Z。ソケットの回転を適用する
    d = quat_rotate(q, (0.0, 0.0, -1.0))
    # 水平面 = glTF の XZ 平面（Y が上）
    r_sock = math.hypot(t[0], t[2])
    tip = (t[0] + d[0] * L3, t[1] + d[1] * L3, t[2] + d[2] * L3)
    r_tip = math.hypot(tip[0], tip[2])
    tips.append(tip)
    # 外向き = ソケット位置の水平方向と一致するか
    radial = (t[0] / r_sock, t[2] / r_sock)
    dot = radial[0] * d[0] + radial[1] * d[2]
    horiz = abs(d[1]) < 1e-6
    good = abs(dot - 1.0) < 1e-4 and horiz and abs(r_sock - SOCKET_RADIUS) < TOL and abs(r_tip - R_TIP) < TOL
    ok_axis = ok_axis and good
    print("  %-16s (%6.3f,%6.3f,%6.3f)  (%6.3f,%6.3f,%6.3f) %8.4f %8.4f  %s"
          % (name, t[0], t[1], t[2], d[0], d[1], d[2], r_sock, r_tip, "OK" if good else "NG"))

checks["socket_axes_point_outward"] = ok_axis

if len(tips) == 3:
    width = max(t[0] for t in tips) - min(t[0] for t in tips)
    checks["overall_width_from_sockets"] = abs(width - S3 * R_TIP) < 2e-3
    print("\n先端3点から算出した全幅(先端間) = %.4f m   （期待 √3×%.2f = %.4f）"
          % (width, R_TIP, S3 * R_TIP))
    print("スイープ円 直径                = %.4f m   ← 当たり判定はこちら" % (2 * R_TIP))

print("\n=== checks ===")
for k, v in checks.items():
    print("  %-32s %s" % (k, "PASS" if v else "FAIL"))

bad = [k for k, v in checks.items() if not v]
print("\nALL OK" if not bad else "\nFAILED: %s" % bad)
sys.exit(1 if bad else 0)
