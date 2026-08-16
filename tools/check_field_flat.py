"""
PRISMFALL F-2 — 走行面フラット検証リグ v2（docs/25 §8 / 読み取りのみ）

  py -3 tools/check_field_flat.py <glb> [--scale S] [--region cx,cy,r] [--stride N] [--no-level]

v2: **自動水平化** — Text-to-3D の板物は傾いた姿勢で出力されることがある（実測: F-2 候補は
最大 ~40° 傾き）。支配平面を面積重みでフィットし、水平化した座標系で採点する。
水平化は「回転 = Transform のみ」なので docs/13 検品規律内。conform 用の法線も出力する。

走行面領域（既定 = 水平化後 bbox 中心の内接円 70%）の上向き面（傾き < 60°）について:
  - 法線傾き分布（面積重み）: ≤2° / 2..5° / 5..15° / >15°
  - 表面うねり z-RMS（主プラトー ±2m 窓内・実寸 m）
docs/25 §8 閾値で PASS/FAIL 判定。
🔴 原本には一切書き込まない。
"""

import math
import os
import sys

sys.stdout.reconfigure(errors="replace")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from check_tower_glb import IDENT, accessor_floats, accessor_indices, mat_mul, node_matrix, read_glb, xform  # noqa: E402

# docs/25 §8 の閾値
TH_TILT2_PCT = 3.0     # 傾き >2° の面積比 上限 %
TH_TILT5_PCT = 0.5     # 傾き >5° の面積比 上限 %
TH_ZRMS_M = 0.15       # 表面うねり RMS 上限 (m)


def collect_faces(path, stride_tri=2):
    """全三角形 → (centroid(x,y,z gltf), area, unit normal)。フィルタなし（傾き板対応）。"""
    g, blob = read_glb(path)
    faces = []
    bbox = [[1e9] * 3, [-1e9] * 3]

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
                        for a2 in range(3):
                            bbox[0][a2] = min(bbox[0][a2], v[a2])
                            bbox[1][a2] = max(bbox[1][a2], v[a2])
                    a, b, c = p
                    ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
                    vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
                    nx = uy * vz - uz * vy
                    ny = uz * vx - ux * vz
                    nz = ux * vy - uy * vx
                    ln = math.sqrt(nx * nx + ny * ny + nz * nz)
                    if ln < 1e-14:
                        continue
                    faces.append((((a[0] + b[0] + c[0]) / 3, (a[1] + b[1] + c[1]) / 3,
                                   (a[2] + b[2] + c[2]) / 3), ln * 0.5,
                                  (nx / ln, ny / ln, nz / ln)))
        for ch in nd.get("children", []):
            walk(ch, m)

    for n in g["scenes"][g.get("scene", 0)]["nodes"]:
        walk(n, IDENT)
    return faces, bbox


def fit_dominant_normal(faces):
    """面積重みの支配法線（両面を +Y 半球へ折り返し → 5° バケツ → 近傍 12° の面積平均）。"""
    folded = []
    for _c, area, n in faces:
        nn = n if n[1] >= 0 else (-n[0], -n[1], -n[2])
        folded.append((nn, area))
    NB = 36
    buckets = {}
    for nn, area in folded:
        key = (int((math.atan2(nn[2], nn[0]) + math.pi) / (2 * math.pi) * NB) % NB,
               int(math.acos(max(-1.0, min(1.0, nn[1]))) / math.pi * NB))
        buckets[key] = buckets.get(key, 0.0) + area
    bk = max(buckets, key=buckets.get)
    # バケツ中心方向
    az = bk[0] / NB * 2 * math.pi - math.pi
    el = bk[1] / NB * math.pi
    ref = (math.sin(el) * math.cos(az), math.cos(el), math.sin(el) * math.sin(az))
    sx = sy = sz = 0.0
    for nn, area in folded:
        if nn[0] * ref[0] + nn[1] * ref[1] + nn[2] * ref[2] > math.cos(math.radians(12)):
            sx += nn[0] * area
            sy += nn[1] * area
            sz += nn[2] * area
    ln = math.sqrt(sx * sx + sy * sy + sz * sz) or 1.0
    return (sx / ln, sy / ln, sz / ln)


def level_basis(n_dom):
    """n_dom を「上」とする正規直交基底 (e1, e2, n)。e1/e2 = 水平面内。"""
    ref = (1.0, 0.0, 0.0) if abs(n_dom[0]) < 0.9 else (0.0, 0.0, 1.0)
    e1 = (n_dom[1] * ref[2] - n_dom[2] * ref[1],
          n_dom[2] * ref[0] - n_dom[0] * ref[2],
          n_dom[0] * ref[1] - n_dom[1] * ref[0])
    ln = math.sqrt(sum(v * v for v in e1)) or 1.0
    e1 = tuple(v / ln for v in e1)
    e2 = (n_dom[1] * e1[2] - n_dom[2] * e1[1],
          n_dom[2] * e1[0] - n_dom[0] * e1[2],
          n_dom[0] * e1[1] - n_dom[1] * e1[0])
    return e1, e2, n_dom


def score(path, S=1.0, stride_tri=2, region=None, auto_level=True, quiet=False):
    """dict を返す: verdict / a2 / a5 / a15 / zrms / n_dom / tilt_deg / footprint(m) / mode_h(raw)"""
    faces, bbox = collect_faces(path, stride_tri)
    if auto_level:
        n_dom = fit_dominant_normal(faces)
    else:
        n_dom = (0.0, 1.0, 0.0)
    tilt_deg = math.degrees(math.acos(max(-1.0, min(1.0, n_dom[1]))))
    e1, e2, up = level_basis(n_dom)

    # 水平化座標へ（u, v = 平面内 / h = 高さ）
    lv = []
    for c, area, n in faces:
        cos_t = abs(n[0] * up[0] + n[1] * up[1] + n[2] * up[2])
        if cos_t < 0.5:
            continue    # 壁・縁は走行面でない
        u = c[0] * e1[0] + c[1] * e1[1] + c[2] * e1[2]
        v = c[0] * e2[0] + c[1] * e2[1] + c[2] * e2[2]
        h = c[0] * up[0] + c[1] * up[1] + c[2] * up[2]
        lv.append((u, v, h, area, math.degrees(math.acos(min(1.0, cos_t)))))
    if not lv:
        return dict(verdict="FAIL", reason="上向き面なし")

    us = sorted(p[0] for p in lv)
    vs = sorted(p[1] for p in lv)
    cu, cv = (us[0] + us[-1]) / 2, (vs[0] + vs[-1]) / 2
    if region is None:
        rr = 0.35 * min(us[-1] - us[0], vs[-1] - vs[0])
    else:
        cu, cv, rr = region
    sel = [p for p in lv if math.hypot(p[0] - cu, p[1] - cv) <= rr]
    if not sel:
        return dict(verdict="FAIL", reason="領域内に面なし")

    total = sum(p[3] for p in sel)
    a2 = sum(p[3] for p in sel if p[4] > 2.0) / total * 100
    a5 = sum(p[3] for p in sel if p[4] > 5.0) / total * 100
    a15 = sum(p[3] for p in sel if p[4] > 15.0) / total * 100

    hs = [(p[2], p[3]) for p in sel]
    h0 = min(h for h, _ in hs)
    h1 = max(h for h, _ in hs)
    H = max(1e-9, h1 - h0)
    NB = 200
    hist = [0.0] * NB
    for h, a in hs:
        hist[min(NB - 1, int((h - h0) / H * NB))] += a
    mode_h = h0 + (hist.index(max(hist)) + 0.5) / NB * H
    win = 2.0 / S
    plate = [(h, a) for h, a in hs if abs(h - mode_h) < win]
    wsum = sum(a for _h, a in plate) or 1.0
    mean = sum(h * a for h, a in plate) / wsum
    zrms = math.sqrt(sum((h - mean) ** 2 * a for h, a in plate) / wsum) * S

    ok = a2 <= TH_TILT2_PCT and a5 <= TH_TILT5_PCT and zrms <= TH_ZRMS_M
    out = dict(verdict="PASS" if ok else "FAIL", a2=a2, a5=a5, a15=a15, zrms=zrms,
               n_dom=n_dom, tilt_deg=tilt_deg, mode_h=mode_h,
               region=(cu, cv, rr), faces=len(sel),
               footprint_m=((us[-1] - us[0]) * S, (vs[-1] - vs[0]) * S))
    if not quiet:
        print("  [傾き姿勢] 支配法線 = (%.3f, %.3f, %.3f)  glTF+Y から %.1f°%s" %
              (*n_dom, tilt_deg, "（自動水平化して採点）" if auto_level else ""))
        print("  水平化 footprint = %.0f x %.0f m（S=%.1f）  採点面 %d 枚  region r=%.3f" %
              (out["footprint_m"][0], out["footprint_m"][1], S, len(sel), rr))
        print("  [傾き分布] >2°: %.2f%%   >5°: %.2f%%   >15°: %.2f%%" % (a2, a5, a15))
        print("  [うねり]   主プラトー h=%.4f(raw)  z-RMS = %.3f m（±2m 窓・実寸）" % (mode_h, zrms))
        print("  [判定] tilt>2%% ≤%.1f: %s   tilt>5%% ≤%.1f: %s   z-RMS ≤%.2fm: %s" %
              (TH_TILT2_PCT, "OK" if a2 <= TH_TILT2_PCT else "NG",
               TH_TILT5_PCT, "OK" if a5 <= TH_TILT5_PCT else "NG",
               TH_ZRMS_M, "OK" if zrms <= TH_ZRMS_M else "NG"))
        print("  [FLAT] %s" % ("PASS" if ok else "FAIL（走行面として不適）"))
    return out


def main():
    args = []
    skip = False
    kw = {}
    for a in sys.argv[1:]:
        if skip:
            skip = False
            continue
        if a in ("--scale", "--region", "--stride"):
            kw[a] = sys.argv[sys.argv.index(a) + 1]
            skip = True
            continue
        if a == "--no-level":
            kw[a] = True
            continue
        if not a.startswith("--"):
            args.append(a)
    if not args:
        print(__doc__)
        return 2
    path = args[0]
    S = float(kw.get("--scale", 1.0))
    stride = int(kw.get("--stride", 2))
    region = None
    if "--region" in kw:
        region = [float(v) for v in kw["--region"].split(",")]
    print("=" * 88)
    print("[FLAT] %s  (%.1f MB)  scale=%.1f  stride=1/%d" %
          (os.path.basename(path), os.path.getsize(path) / 1048576, S, stride))
    out = score(path, S=S, stride_tri=stride, region=region,
                auto_level="--no-level" not in kw)
    return 0 if out.get("verdict") == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
