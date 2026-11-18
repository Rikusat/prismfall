#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""conform_static_front.py — 静的 AI アセットの向きを規約へ conform する（**Transform のみ**）。

docs/13 §4 の規律を厳守する:
  - 原本（`assets/ai_models/`）は**無加工**。読むだけ。
  - 補正は **Transform のみ**（ここでは**ルートノードの回転のみ**）。**メッシュは 1 頂点も触らない**。
  - 出力は `assets/ai_processed/<KEY>_ai.glb`。

なぜ回転だけか（docs/13 §7b 実測）:
  **Tripo 生成の前方は +X**。規約の前方は **−Y（Blender/UE 系）= glTF の +Z**。
  → **glTF の Y 軸まわりに −90°** 回すと +X → +Z に載る。
  スケールは焼かない（F-2 の景観資産と同じく**配置時に指定**する = 10_build_f2.py の S 値）。

実装は JSON チャンクの書き換えのみで、**BIN チャンク（メッシュ/テクスチャ）はバイト単位で不変**。
= 66MB の再エンコードが起きない。改変が Transform に限られることが構造的に保証される。

  py -3 tools/conform_static_front.py --src assets/ai_models/gate_of_the_king.glb --key KING_GATE_01
"""
from __future__ import annotations

import argparse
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


def split_glb(path):
    with open(path, "rb") as f:
        data = f.read()
    magic, ver, length = struct.unpack("<III", data[:12])
    if magic != 0x46546C67:
        sys.exit("🔴 GLB ではない: %s" % path)
    off, js, bin_bytes = 12, None, b""
    while off < length:
        clen, ctype = struct.unpack("<II", data[off:off + 8])
        chunk = data[off + 8:off + 8 + clen]
        if ctype == 0x4E4F534A:
            js = json.loads(chunk.decode("utf-8"))
        elif ctype == 0x004E4942:
            bin_bytes = chunk
        off += 8 + clen
        off += (4 - off % 4) % 4
    return js, bin_bytes


def write_glb(path, js, bin_bytes):
    jb = json.dumps(js, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    jb += b" " * ((4 - len(jb) % 4) % 4)
    bb = bin_bytes + b"\x00" * ((4 - len(bin_bytes) % 4) % 4)
    total = 12 + 8 + len(jb) + 8 + len(bb)
    with open(path, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, total))
        f.write(struct.pack("<II", len(jb), 0x4E4F534A))
        f.write(jb)
        f.write(struct.pack("<II", len(bb), 0x004E4942))
        f.write(bb)


def world_min_y(js, bin_bytes):
    """C-4H 段 8: ノードの階層の変換（TRS）を掛けた全頂点の最小 Y（POSITION = float の VEC3）"""
    import struct as _st

    def mat(nd):
        if "matrix" in nd:
            m = nd["matrix"]
            return [[m[0], m[4], m[8], m[12]], [m[1], m[5], m[9], m[13]], [m[2], m[6], m[10], m[14]], [0, 0, 0, 1]]
        x, y, z, w = nd.get("rotation", [0.0, 0.0, 0.0, 1.0])
        sx, sy, sz = nd.get("scale", [1.0, 1.0, 1.0])
        tx, ty, tz = nd.get("translation", [0.0, 0.0, 0.0])
        R = [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
             [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
             [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]
        return [[R[0][0] * sx, R[0][1] * sy, R[0][2] * sz, tx], [R[1][0] * sx, R[1][1] * sy, R[1][2] * sz, ty],
                [R[2][0] * sx, R[2][1] * sy, R[2][2] * sz, tz], [0, 0, 0, 1]]

    def mul(A, B):
        return [[sum(A[i][k] * B[k][j] for k in range(4)) for j in range(4)] for i in range(4)]

    lo = [None]

    def walk(i, M):
        nd = js["nodes"][i]
        M2 = mul(M, mat(nd))
        if "mesh" in nd:
            for pr in js["meshes"][nd["mesh"]]["primitives"]:
                ac = js["accessors"][pr["attributes"]["POSITION"]]
                if ac.get("componentType") != 5126:
                    sys.exit("🔴 POSITION が float でない = 底を求められない")
                bv = js["bufferViews"][ac["bufferView"]]
                start = bv.get("byteOffset", 0) + ac.get("byteOffset", 0)
                stride = bv.get("byteStride", 0) or 12
                for k in range(ac["count"]):
                    x, y, z = _st.unpack_from("<3f", bin_bytes, start + k * stride)
                    yy = M2[1][0] * x + M2[1][1] * y + M2[1][2] * z + M2[1][3]
                    lo[0] = yy if lo[0] is None else min(lo[0], yy)
        for ch in nd.get("children", []):
            walk(ch, M2)

    I4 = [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]]
    for r in js["scenes"][js.get("scene", 0)]["nodes"]:
        walk(r, I4)
    if lo[0] is None:
        sys.exit("🔴 頂点が無く底を決められない")
    return lo[0]


def quat_mul(a, b):
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return [aw * bx + ax * bw + ay * bz - az * by,
            aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw,
            aw * bw - ax * bx - ay * by - az * bz]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--key", required=True)
    ap.add_argument("--origin-bottom", action="store_true",
                    help="原点を bbox 中心から**底面中心（根元）**へ移す。"
                         "柱のように『地面から生える』ものは根元原点でないと伸長演出が成立しない。"
                         "ルートノードの translation を足すだけ = **Transform のみ**（docs/13 §4 準拠）")
    ap.add_argument("--scale-diameter", type=float, default=0.0,
                    help="v29.1: 最大差し渡しをこの値[m]へ**ルートノードの scale で**焼く"
                         "（turf ball = 1.2。0 = 焼かない = 従来どおり配置時指定）。"
                         "JSON の TRS のみ = メッシュ無改変（docs/13 §4 準拠）")
    ap.add_argument("--rot-y-deg", type=float, default=-90.0,
                    help="glTF Y 軸まわりの回転（既定 −90° = Tripo の +X 前方を規約の前方へ）")
    ap.add_argument("--rot-x-deg", type=float, default=0.0,
                    help="C-4H 段 8: ヨーでそろえた後の横の軸（glTF の X）まわりに機首（+Z）を上げる角 °（正 = 機首上げ）。"
                         "ルートの回転だけ = Transform のみ。0 = 前と同じ（ほかの機体はバイトまで同じ）")
    ap.add_argument("--out-dir", default=os.path.join(REPO, "assets", "ai_processed"))
    a = ap.parse_args()

    src = a.src if os.path.isabs(a.src) else os.path.join(REPO, a.src)
    js, bin_bytes = split_glb(src)
    sha_in = hashlib.sha256(bin_bytes).hexdigest()

    roots = [i for i in range(len(js.get("nodes", [])))]
    for nd in js.get("nodes", []):
        for c in nd.get("children", []):
            if c in roots:
                roots.remove(c)
    th = math.radians(a.rot_y_deg)
    # ---- v34.1: node "matrix" 個体への対応（BLADE_01 受け入れで実測した Tripo 出力）----
    # Tripo は一様 scale を node の matrix に焼いて出すことがある（BLADE_01 = ×4.8208 /
    # SEMTEX_01 = ×0.3443）。glTF 仕様は matrix と TRS の併記を許さないため、TRS を書き足さず
    # **matrix を合成で置換**する。⚠ accessor の min/max はメッシュローカル寸法（matrix 抜き）
    # なので、それだけ見ると「1.0m の資産」に見える罠 — 実寸 = local × matrix で決める。
    mat_roots = [r for r in roots if js["nodes"][r].get("matrix")]
    trs_roots = [r for r in roots if r not in mat_roots]
    if mat_roots and a.rot_x_deg != 0.0:
        sys.exit("🔴 matrix ノードへの --rot-x-deg は未対応（必要になったら拡張する）")
    if mat_roots:
        if a.origin_bottom:
            sys.exit("🔴 matrix ノードへの --origin-bottom は未対応（必要になったら拡張する）")
        lo3 = [1e9] * 3
        hi3 = [-1e9] * 3
        for m in js.get("meshes", []):
            for pr in m.get("primitives", []):
                ai = pr.get("attributes", {}).get("POSITION")
                if ai is not None and "min" in js["accessors"][ai]:
                    for k in range(3):
                        lo3[k] = min(lo3[k], js["accessors"][ai]["min"][k])
                        hi3[k] = max(hi3[k], js["accessors"][ai]["max"][k])
        local_ext = [hi3[k] - lo3[k] for k in range(3)]
        if max(local_ext) <= 0:
            sys.exit("🔴 バウンズが取れずスケールを決められない")
        for r in mat_roots:
            M = js["nodes"][r]["matrix"]
            diag = (M[0], M[5], M[10])
            off = [M[i] for i in (1, 2, 4, 6, 8, 9)] + list(M[12:15])
            if max(abs(v) for v in off) > 1e-6 or max(diag) - min(diag) > 1e-4:
                sys.exit("🔴 matrix が一様スケール+ゼロ並進以外 — 分解規則が未定義なので停止")
            s_m = diag[0]
            world = [e * s_m for e in local_ext]
            amp = s_m if a.scale_diameter <= 0.0 else a.scale_diameter / max(local_ext)
            c, s = math.cos(th), math.sin(th)
            js["nodes"][r]["matrix"] = [round(v, 8) for v in
                                        [amp * c, 0.0, -amp * s, 0.0,
                                         0.0, amp, 0.0, 0.0,
                                         amp * s, 0.0, amp * c, 0.0,
                                         0.0, 0.0, 0.0, 1.0]]
            print("   matrix 合成: 実寸(%.3f, %.3f, %.3f)m（local×%.4f）→ "
                  "最大差し渡し %.3fm + Y %+.0f°（matrix 置換 / メッシュ無改変）"
                  % (world[0], world[1], world[2], s_m, max(local_ext) * amp, a.rot_y_deg))
    q = [0.0, math.sin(th / 2.0), 0.0, math.cos(th / 2.0)]
    if a.rot_x_deg != 0.0:
        # 🔴 C-4H 段 8: 機首上げ = X まわりに −角（+Z の先が +Y へ上がる向き）を、ヨーの後に掛ける
        tx = math.radians(-a.rot_x_deg)
        q = quat_mul([math.sin(tx / 2.0), 0.0, 0.0, math.cos(tx / 2.0)], q)
    for r in trs_roots:
        nd = js["nodes"][r]
        cur = nd.get("rotation", [0.0, 0.0, 0.0, 1.0])
        nd["rotation"] = [round(v, 8) for v in quat_mul(q, cur)]
    # v29.1: 直径（最大差し渡し）を焼く（ルート scale のみ）
    if a.scale_diameter > 0.0 and trs_roots:
        lo3 = [1e9] * 3
        hi3 = [-1e9] * 3
        for m in js.get("meshes", []):
            for pr in m.get("primitives", []):
                ai = pr.get("attributes", {}).get("POSITION")
                if ai is not None and "min" in js["accessors"][ai]:
                    for k in range(3):
                        lo3[k] = min(lo3[k], js["accessors"][ai]["min"][k])
                        hi3[k] = max(hi3[k], js["accessors"][ai]["max"][k])
        ext = max(hi3[k] - lo3[k] for k in range(3))
        if ext <= 0:
            sys.exit("🔴 バウンズが取れずスケールを決められない")
        s = a.scale_diameter / ext
        for r in trs_roots:
            nd = js["nodes"][r]
            cur = nd.get("scale", [1.0, 1.0, 1.0])
            nd["scale"] = [round(cur[k] * s, 8) for k in range(3)]
        print("   直径を焼く: 実測 %.4fm → %.2fm（scale ×%.4f / ルートノードのみ）"
              % (ext, a.scale_diameter, s))

    # 原点を根元へ（並進のみ。メッシュは触らない）
    if a.origin_bottom and a.rot_x_deg != 0.0:
        # 🔴 C-4H 段 8: ピッチを掛けたときは、回した後の全頂点（ノードの階層の変換を掛けた）の最小 Y で底を求める
        lo = world_min_y(js, bin_bytes)
        for r in trs_roots:
            nd = js["nodes"][r]
            t = nd.get("translation", [0.0, 0.0, 0.0])
            nd["translation"] = [t[0], round(t[1] - lo, 8), t[2]]
        print("   原点を根元へ（ピッチ %+.1f° の後の全頂点の最小 Y）: Y を %+.4f 平行移動" % (a.rot_x_deg, -lo))
    elif a.origin_bottom:
        lo = None
        for m in js.get("meshes", []):
            for pr in m.get("primitives", []):
                ai = pr.get("attributes", {}).get("POSITION")
                if ai is not None and "min" in js["accessors"][ai]:
                    v = js["accessors"][ai]["min"][1]
                    lo = v if lo is None else min(lo, v)
        if lo is None:
            sys.exit("🔴 POSITION の min が無く底面を決められない")
        for r in trs_roots:
            nd = js["nodes"][r]
            t = nd.get("translation", [0.0, 0.0, 0.0])
            nd["translation"] = [t[0], round(t[1] - lo, 8), t[2]]
        print("   原点を根元へ: Y を %+.4f 平行移動（bbox 中心 → 底面中心）" % (-lo))

    js.setdefault("extras", {})["prismfall_conform"] = {
        "tool": "conform_static_front.py", "rot_y_deg": a.rot_y_deg,
        "note": "Transform のみ（ルート回転）。メッシュ・テクスチャは無改変（docs/13 §4）",
    }

    if a.rot_x_deg != 0.0:
        js["extras"]["prismfall_conform"]["rot_x_deg"] = a.rot_x_deg   # 🔴 C-4H 段 8: 起こした機体だけ記録する（0 の機体は前とバイトまで同じ）
    os.makedirs(a.out_dir, exist_ok=True)
    dst = os.path.join(a.out_dir, "%s_ai.glb" % a.key)
    write_glb(dst, js, bin_bytes)

    # 🔴 自己検証: BIN チャンクが 1 バイトも変わっていないこと = メッシュ無改変の機械証明
    js2, bin2 = split_glb(dst)
    sha_out = hashlib.sha256(bin2).hexdigest()
    ok = (sha_in == sha_out)
    print("== conform: %s → %s" % (os.path.basename(src), os.path.basename(dst)))
    print("   ルートノード %d 個に Y %+.0f° を適用%s" % (len(roots), a.rot_y_deg, ("・X まわりに機首上げ %+.1f°（C-4H 段 8）" % a.rot_x_deg) if a.rot_x_deg != 0.0 else ""))
    print("   BIN チャンク sha256 %s（メッシュ/テクスチャ無改変の証明）"
          % ("一致 ✅" if ok else "🔴 不一致 = 改変が漏れている"))
    print("   in : %s" % sha_in[:32])
    print("   out: %s" % sha_out[:32])
    if not ok:
        sys.exit(2)
    return 0


if __name__ == "__main__":
    sys.exit(main())
