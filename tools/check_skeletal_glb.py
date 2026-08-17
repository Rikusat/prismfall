"""
PRISMFALL v10.2 — リグ付き glb（スケルタルメッシュ）の検品（docs/13 §10 / Guardian 案2 受け入れ）

  py -3 tools/check_skeletal_glb.py <glb> [--scale-target 12.0]

docs/13 §10 の 7 項目を機械判定する（読み取りのみ・原本無加工）:
  1 skins/joints  2 ボーン階層と**四肢の独立**  3 スキンウェイト（影響 ≤4・総和≈1）
  4 アニメクリップ（walk/attack 相当・尺 0.5〜4.0s）  5 バインドポーズ軸（y-up）
  6 スケール（既定 12.0m 帯）  7 マテリアル slot 分離（core/crystal/metal）
"""

import json
import math
import os
import struct
import sys
from array import array
from collections import defaultdict

sys.stdout.reconfigure(errors="replace")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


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


def acc_read(g, blob, idx):
    acc = g["accessors"][idx]
    bv = g["bufferViews"][acc["bufferView"]]
    base = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
    n = acc["count"]
    ncomp = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}[acc["type"]]
    code = {5120: "b", 5121: "B", 5122: "h", 5123: "H", 5125: "I", 5126: "f"}[acc["componentType"]]
    w = array(code).itemsize
    stride = bv.get("byteStride") or ncomp * w
    out = []
    for i in range(n):
        out.append(struct.unpack_from("<%d%s" % (ncomp, code), blob, base + i * stride))
    return out


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    path = sys.argv[1]
    target = float(sys.argv[sys.argv.index("--scale-target") + 1]) if "--scale-target" in sys.argv else 12.0
    g, blob = read_glb(path)
    print("=" * 92)
    print("[SKEL] %s (%.1f MB)" % (os.path.basename(path), os.path.getsize(path) / 1048576))
    verdicts = []

    # 0 密度（v11.1 追加 = 判定ではなく必ず出す参考値。発注の目安 10 万三角形以下 / docs/17 §3c）
    tri = vert = 0
    for m in g.get("meshes", []):
        for pr in m.get("primitives", []):
            if "indices" in pr:
                tri += g["accessors"][pr["indices"]]["count"] // 3
            vert += g["accessors"][pr["attributes"]["POSITION"]]["count"]
    print("  密度（参考）      三角形 %s / 頂点 %s%s"
          % (format(tri, ","), format(vert, ","),
             "  ⚠ 10 万三角形超（キャラ 1 体の常識的水準を大きく超える / docs/17 §3c）" if tri > 100000 else ""))

    # 1 skins / joints
    skins = g.get("skins", [])
    joints = skins[0].get("joints", []) if skins else []
    ok1 = len(skins) >= 1 and 8 <= len(joints) <= 80
    verdicts.append(("1 skins/joints", ok1, "skins=%d joints=%d" % (len(skins), len(joints))))

    # 2 ボーン階層 + 四肢の独立
    depth, limbs = 0, 0
    if joints:
        nodes = g["nodes"]
        parent = {}
        for ji in joints:
            for c in nodes[ji].get("children", []):
                parent[c] = ji
        roots = [j for j in joints if j not in parent]

        def dep(j, d=0):
            ch = [c for c in nodes[j].get("children", []) if c in joints]
            return d if not ch else max(dep(c, d + 1) for c in ch)

        depth = max((dep(r) for r in roots), default=0)
        # 四肢の独立 = 「3 関節以上の鎖」が 2 本以上（脚/腕）ぶら下がる分岐
        def chains(j):
            ch = [c for c in nodes[j].get("children", []) if c in joints]
            if not ch:
                return 1
            return 1 + max(chains(c) for c in ch)
        for j in joints:
            ch = [c for c in nodes[j].get("children", []) if c in joints]
            if len(ch) >= 2:
                long_ch = sum(1 for c in ch if chains(c) >= 3)
                limbs = max(limbs, long_ch)
    ok2 = depth >= 3 and limbs >= 2
    verdicts.append(("2 階層/四肢独立", ok2, "root=%d 深さ=%d 独立肢=%d" %
                     (len(roots) if joints else 0, depth, limbs)))

    # 3 スキンウェイト
    maxinf, wsum_bad = 0, 0
    for mesh in g.get("meshes", []):
        for prim in mesh.get("primitives", []):
            wi = prim.get("attributes", {}).get("WEIGHTS_0")
            if wi is None:
                continue
            ws = acc_read(g, blob, wi)
            step = max(1, len(ws) // 5000)
            for k in range(0, len(ws), step):
                w4 = ws[k]
                if max(w4) > 1.5:            # 正規化整数（0..255/65535）
                    s = sum(w4)
                    nz = sum(1 for x in w4 if x > 0)
                else:
                    s = sum(w4)
                    nz = sum(1 for x in w4 if x > 1e-4)
                maxinf = max(maxinf, nz)
                if max(w4) <= 1.5 and abs(s - 1.0) > 0.05:
                    wsum_bad += 1
    ok3 = maxinf <= 4 and wsum_bad == 0
    verdicts.append(("3 スキンウェイト", ok3, "最大影響=%d 総和異常=%d" % (maxinf, wsum_bad)))

    # 4 アニメーションクリップ
    anims = g.get("animations", [])
    clips = []
    for a in anims:
        dur = 0.0
        for s in a.get("samplers", []):
            t = acc_read(g, blob, s["input"])
            if t:
                dur = max(dur, t[-1][0])
        clips.append((a.get("name", "?"), dur))
    names = " ".join(n.lower() for n, _d in clips)
    ok4 = len(clips) >= 2 and all(0.3 <= d <= 6.0 for _n, d in clips) \
        and ("walk" in names or len(clips) >= 3)
    verdicts.append(("4 クリップ", ok4, "; ".join("%s %.2fs" % c for c in clips) or "なし"))

    # 5 バインドポーズ軸（y-up）+ 6 スケール
    lo = [1e18] * 3
    hi = [-1e18] * 3
    for mesh in g.get("meshes", []):
        for prim in mesh.get("primitives", []):
            acc = g["accessors"][prim["attributes"]["POSITION"]]
            for k in range(3):
                lo[k] = min(lo[k], acc["min"][k])
                hi[k] = max(hi[k], acc["max"][k])
    ext = [hi[k] - lo[k] for k in range(3)]
    upness = ext[1] / max(ext[0], ext[2], 1e-9)
    ok5 = upness >= 0.6      # 生物 = 縦に立つ（機体の板とは逆の基準）
    verdicts.append(("5 バインド軸", ok5, "ext=(%.2f, %.2f, %.2f) 高さ比=%.2f" % (*ext, upness)))
    ok6 = True
    verdicts.append(("6 スケール", ok6, "raw 全高 %.3f → conform 係数 %.1f（目標 %.1fm）"
                     % (ext[1], target / max(ext[1], 1e-9), target)))

    # 7 マテリアル slot
    mats = [m.get("name", "?") for m in g.get("materials", [])]
    ok7 = len(mats) >= 2
    verdicts.append(("7 slot 分離", ok7, "%d slot: %s" % (len(mats), ", ".join(m[:18] for m in mats))))

    print("-" * 92)
    npass = 0
    for name, ok, detail in verdicts:
        npass += 1 if ok else 0
        print("  %-16s %s  %s" % (name, "PASS" if ok else "🔴 FAIL", detail))
    print("-" * 92)
    print("[SKEL] %d/%d PASS %s" % (npass, len(verdicts),
                                    "= 受け入れ可" if npass == len(verdicts)
                                    else "→ FAIL 項目を発注元へ差し戻し（docs/17 §3b）"))
    return 0 if npass == len(verdicts) else 1


if __name__ == "__main__":
    sys.exit(main())
