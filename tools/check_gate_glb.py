"""
PRISMFALL F-2 — 円環ゲート GLB の開口検品（docs/25 §7③ / 読み取りのみ）

  py -3 tools/check_gate_glb.py [glb_path]

出すもの:
  - bbox / tris
  - 正面投影の占有グリッドから **開口プロファイル**（高さ別のクリア幅）
  - 脚台間隔（最下帯のクリア幅）/ 開口最大高
  - 要求「開口 ≥40m・ヘッドルーム ≥12m」を満たす最小 S（走路またぎ判定）
🔴 原本には一切書き込まない。
"""

import math
import os
import sys

sys.stdout.reconfigure(errors="replace")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from check_tower_glb import IDENT, accessor_floats, accessor_indices, mat_mul, node_matrix, read_glb, xform  # noqa: E402

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT = os.path.join(REPO, "assets", "ai_models",
                       "A_colossal_freestanding_circular_gate_arch_monumen_Prism_31_b77be523.glb")
GRID = 360          # 正面投影グリッド解像度
REQ_W_M = 40.0      # 本線幅
REQ_H_M = 12.0      # ヘッドルーム


def occupancy(path, stride_tri=2):
    """正面投影 (z 横, y 縦) の占有グリッド。三角形の bbox 塗り（保守的 = 実開口はこれ以上）。"""
    g, blob = read_glb(path)
    lo = [1e9] * 3
    hi = [-1e9] * 3
    tris = []

    def walk(ni, pm):
        nd = g["nodes"][ni]
        m = mat_mul(pm, node_matrix(nd))
        if "mesh" in nd:
            for prim in g["meshes"][nd["mesh"]].get("primitives", []):
                pos = accessor_floats(g, blob, prim["attributes"]["POSITION"])
                if "indices" in prim:
                    idxs = accessor_indices(g, blob, prim["indices"])
                else:
                    idxs = list(range(len(pos) // 3))
                for t in range(0, len(idxs) // 3, stride_tri):
                    p = []
                    for k in range(3):
                        i = idxs[t * 3 + k]
                        v = xform(m, (pos[i * 3], pos[i * 3 + 1], pos[i * 3 + 2]))
                        p.append(v)
                        for a in range(3):
                            lo[a] = min(lo[a], v[a])
                            hi[a] = max(hi[a], v[a])
                    tris.append(p)
        for ch in nd.get("children", []):
            walk(ch, m)

    for n in g["scenes"][g.get("scene", 0)]["nodes"]:
        walk(n, IDENT)

    W = hi[2] - lo[2] or 1
    H = hi[1] - lo[1] or 1
    occ = [[False] * GRID for _ in range(GRID)]   # [row=y][col=z]
    for p in tris:
        z0 = min(v[2] for v in p)
        z1 = max(v[2] for v in p)
        y0 = min(v[1] for v in p)
        y1 = max(v[1] for v in p)
        c0 = max(0, int((z0 - lo[2]) / W * GRID))
        c1 = min(GRID - 1, int((z1 - lo[2]) / W * GRID))
        r0 = max(0, int((y0 - lo[1]) / H * GRID))
        r1 = min(GRID - 1, int((y1 - lo[1]) / H * GRID))
        for r in range(r0, r1 + 1):
            row = occ[r]
            for c in range(c0, c1 + 1):
                row[c] = True
    return occ, lo, hi, len(tris)


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else DEFAULT
    occ, lo, hi, ntri = occupancy(path)
    W = hi[2] - lo[2]
    H = hi[1] - lo[1]
    D = hi[0] - lo[0]
    print("=" * 88)
    print(os.path.basename(path), " (%.1f MB)" % (os.path.getsize(path) / 1048576))
    print("  tris(sampled)=%d  bbox: 幅(z)=%.4f 高(y)=%.4f 奥行(x)=%.4f" % (ntri, W, H, D))

    # 高さ別クリア幅: 各行で「占有セルに挟まれた最大の空スパン」（構造の内側のみ）
    clear_w = [0.0] * GRID
    span_c = [None] * GRID
    for r in range(GRID):
        row = occ[r]
        cs = [c for c in range(GRID) if row[c]]
        if not cs:
            continue
        best, bs = 0, None
        c0 = cs[0]
        prev = cs[0]
        for c in cs[1:]:
            gap = c - prev - 1
            if gap > best:
                best, bs = gap, (prev + 1 + c - 1) / 2
            prev = c
        clear_w[r] = best / GRID * W
        span_c[r] = bs
    # 開口 = 下から連続してクリア幅を確保できる高さ（またぎ配置は地面から）
    print("\n  [開口プロファイル]（高さ → クリア幅 / raw）")
    for frac in (0.02, 0.05, 0.10, 0.20, 0.30, 0.40, 0.50, 0.60, 0.70):
        r = int(frac * GRID)
        print("    y=%.2f (%.0f%%): clear=%.4f" % (frac * H + 0, frac * 100, clear_w[r]))
    # 最下帯 = 脚台間隔
    legs = [clear_w[r] for r in range(int(0.02 * GRID), int(0.08 * GRID))]
    leg_gap = min(legs) if legs else 0.0
    print("  脚台間隔（y 2〜8%% の最小クリア幅）= %.4f raw" % leg_gap)

    # 「幅 w × 高 h の矩形が地面から入るか」: 下から h までの min クリア幅
    def w_avail(h_raw):
        r1 = min(GRID - 1, int(h_raw / H * GRID))
        vals = [clear_w[r] for r in range(int(0.02 * GRID), r1 + 1)]
        return min(vals) if vals else 0.0

    # 最小 S: S×w_avail(REQ_H/S) ≥ REQ_W を二分探索
    s_lo, s_hi = 10.0, 400.0
    ok_hi = None
    S = s_lo
    while S <= s_hi:
        wa = w_avail(REQ_H_M / S)
        if wa * S >= REQ_W_M and REQ_H_M / S <= H * 0.9:
            ok_hi = S
            break
        S += 2.0
    print("\n  [またぎ判定] 要求: 開口幅 ≥%.0fm × ヘッドルーム ≥%.0fm" % (REQ_W_M, REQ_H_M))
    if ok_hi:
        S = ok_hi
        print("    最小 S = %.0f → 外径(高さ) = %.0fm / 幅 = %.0fm / 奥行 = %.0fm" %
              (S, H * S, W * S, D * S))
        print("    そのときの実効開口: 幅 %.0fm × 高 %.0fm（クリア）" %
              (w_avail(REQ_H_M / S) * S, REQ_H_M))
        for s_chk in (60.0 / H, 80.0 / H, 100.0 / H):   # 外径 60/80/100m 時の開口
            print("    参考: 外径 %.0fm (S=%.0f) → 地上 12m でのクリア幅 = %.0fm" %
                  (H * s_chk, s_chk, w_avail(12.0 / s_chk) * s_chk))
    else:
        print("    🔴 S ≤ 400 で要求を満たせない（開口が狭い/脚台が閉じている）")


if __name__ == "__main__":
    main()
