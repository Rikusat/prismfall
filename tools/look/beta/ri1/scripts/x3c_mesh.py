# -*- coding: utf-8 -*-
"""RI1 段 1c: 網を足す（tools/vfx/x2_meshes.py）。段 1b の網 IceSpikes2・JellyCap は変えない（前後のハッシュで確かめる）。
  1. ice_spikes2 の「杭 1 本ずつの面を作る」所を共通の関数 _ice_spike_geo へ出す（乱数の順は同じ = 網は同じ）
  2. ice_spikes3 = 杭 v3（docs/96 §6.11）: 中心の周りの全方位に角度で均して置く（輪 3 本 = 4 + 6 + 8 束）・背を 約 1.5 倍・突き出す時刻 = 1.15 秒から（その前に予告で少し出る = 材）
  3. JellyCapB = 内の殻（6 本の経線 = 面の少ない多面）/ PolyCore = 芯の多面体（正二十面体）
2 回当てると落ちる。"""
import hashlib
import importlib
import io
import struct
import sys

P = "C:/Users/佐藤　陸/prismfall/prismfall/tools/vfx/x2_meshes.py"
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/vfx")
import x2_meshes as xm  # noqa: E402


def h(mesh):
    return hashlib.sha256(struct.pack("%df" % len(mesh.v), *mesh.v) + struct.pack("%di" % len(mesh.t), *mesh.t)).hexdigest()[:16]


before = (h(xm.ice_spikes2()), h(xm.jelly_cap()))
raw = io.open(P, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in raw else "\n"
s = raw.replace("\r\n", "\n")
assert "def ice_spikes3" not in s

a = "    n = 6\n    for (u, v, hh, br, tilt, tdir, tier, dte) in spikes:\n"
b = ("    _ice_spike_geo(m, spikes, rng, lambda frac, dte, r: 0.34 + frac * 0.70 + dte + r.uniform(0, 0.03))\n"
     "    return m\n\n\n"
     "def _ice_spike_geo(m, spikes, rng, te_fn):\n"
     "    \"\"\"杭 1 本ずつの面を作る（ice_spikes2・ice_spikes3 の共通 = 六角の柱・斜めの切り口・蓋・先端）。te_fn(縁までの割合, 段のずれ, rng) = 突き出す時刻 秒\"\"\"\n"
     "    n = 6\n    for (u, v, hh, br, tilt, tdir, tier, dte) in spikes:\n")
assert s.count(a) == 1
s = s.replace(a, b)
a = "        te = 0.34 + frac * 0.70 + dte + rng.uniform(0, 0.03)\n"
assert s.count(a) == 1
s = s.replace(a, "        te = te_fn(frac, dte, rng)\n")

a = "JELLY_RINGS = [(0.0, 1.0), (0.35, 0.95), (0.68, 0.72), (0.9, 0.38)]"
assert s.count(a) == 1
new_fn = '''def ice_spikes3(seed=23):
    """氷の杭の束 v3（RI1 段 1c・docs/96 §6.11 = Ric の実走の判定）: 中心（ディフェンダー）の周りの全方位に、角度で均して置く（輪 3 本 = 内 4・中 6・外 8 束）+ 小 18 本。
       背 = 大 3.0〜4.2 m・中 1.65〜2.55 m・小 0.6〜1.25 m（段 1b の 約 1.5 倍）。中心から 3 m は空ける（自機の居る所）。
       突き出す時刻（UV1.y）= 1.15 秒 + 縁までの割合 × 0.30 + 段のずれ（中 0.04・小 0.08）。その前の予告（少しだけ出て止まる）は材 IceSpike3 が同じ時刻から決める。
       頂点の形は ice_spikes2 と同じ（_ice_spike_geo）"""
    rng = random.Random(seed)
    m = Mesh()
    cl = []
    for (nb, r0, r1, a_off, jit) in ((4, 4.2, 5.6, 0.60, 0.32), (6, 7.2, 8.8, 0.25, 0.24), (8, 10.4, 11.9, 0.0, 0.18)):
        for k in range(nb):
            a = a_off + 2 * math.pi * k / nb + rng.uniform(-jit, jit)
            d = min(rng.uniform(r0, r1), 14.0 * ice_lump(a) * 0.87)
            cl.append((d * math.cos(a), d * math.sin(a)))
    spikes = []
    for (u, v) in cl:
        d = math.hypot(u, v); th = math.atan2(v, u)
        sc = 0.72 if d < 6.0 else 1.0
        rb = rng.uniform(40, 56) * sc
        spikes.append((u, v, rng.uniform(300, 420) * sc, rb, math.radians(rng.uniform(4, 12)), th + rng.uniform(-0.6, 0.6), 0, 0.0))
        a0 = rng.uniform(0, 2 * math.pi)
        for k in range(2):
            a = a0 + math.pi * k + rng.uniform(-0.5, 0.5); rm = rng.uniform(24, 34) * sc
            r = (rb * 0.75 + rm * 0.6) / 100.0
            spikes.append((u + r * math.cos(a), v + r * math.sin(a), rng.uniform(165, 255) * sc, rm, math.radians(rng.uniform(16, 30)), a + rng.uniform(-0.3, 0.3), 1, 0.04))
        for k in range(3):
            a = a0 + 2.09 * k + rng.uniform(-0.6, 0.6); rm = rng.uniform(13, 21) * sc
            r = (rb * 1.05 + rm) / 100.0 + rng.uniform(0.0, 0.18)
            spikes.append((u + r * math.cos(a), v + r * math.sin(a), rng.uniform(60, 125) * sc, rm, math.radians(rng.uniform(28, 46)), a + rng.uniform(-0.3, 0.3), 2, 0.08))
    for k in range(18):
        for _try in range(40):
            a = 2 * math.pi * (k + rng.uniform(0.1, 0.9)) / 18
            d = 14.0 * math.sqrt(rng.uniform(0.05, 0.84))
            if d < 3.0 or d > 14.0 * ice_lump(a) * 0.92:
                continue
            u, v = d * math.cos(a), d * math.sin(a)
            if any(math.hypot(u - b[0], v - b[1]) < 1.7 for b in cl):
                continue
            spikes.append((u, v, rng.uniform(60, 120), rng.uniform(13, 21), math.radians(rng.uniform(8, 36)), rng.uniform(0, 2 * math.pi), 2, 0.05))
            break
    _ice_spike_geo(m, spikes, rng, lambda frac, dte, r: 1.15 + frac * 0.30 + dte + r.uniform(0, 0.03))
    return m


def poly_core():
    """芯の多面体（正二十面体・半径 100 cm）。頂点の形は jelly_cap と同じ（UV0・UV1.x = 三角形の 3 辺までの距離 cm / UV1.y = 面ごとの乱数 / UV2・UV3.x = 0〔開きの差なし〕/ UV3.y = 高さの割合）"""
    rng = random.Random(5)
    m = Mesh()
    t = (1.0 + math.sqrt(5.0)) / 2.0
    vs = [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]
    vs = [tuple(100.0 * c for c in _n(p)) for p in vs]
    fs = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8),
          (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    for (ia, ib, ic) in fs:
        A, B, C = vs[ia], vs[ib], vs[ic]
        nrm = _n(_cross(_sub(B, A), _sub(C, A)))
        cen = ((A[0] + B[0] + C[0]) / 3, (A[1] + B[1] + C[1]) / 3, (A[2] + B[2] + C[2]) / 3)
        if nrm[0] * cen[0] + nrm[1] * cen[1] + nrm[2] * cen[2] < 0:
            nrm = (-nrm[0], -nrm[1], -nrm[2]); B, C = C, B
        ar2 = _len(_cross(_sub(B, A), _sub(C, A)))
        hA = ar2 / max(_len(_sub(C, B)), 1e-6); hB = ar2 / max(_len(_sub(C, A)), 1e-6); hC = ar2 / max(_len(_sub(B, A)), 1e-6)
        rnd = rng.random()
        ids = [m.vert(P_, nrm, e0, (e1x, rnd), (0.0, 0.0), (0.0, (P_[2] + 100.0) / 200.0)) for (P_, e0, e1x) in ((A, (hA, 0.0), 0.0), (B, (0.0, hB), 0.0), (C, (0.0, 0.0), hC))]
        m.tri(ids[0], ids[1], ids[2])
    return m


'''
s = s.replace(a, new_fn + a)
a = '    out["JellyCap"] = jelly_cap()'
assert s.count(a) == 1
s = s.replace(a, a + '\n    out["IceSpikes3"] = ice_spikes3()   # RI1 段 1c: 杭 v3（全方位・背を高く・予告 → 飛び出し）\n    out["JellyCapB"] = jelly_cap(6)     # RI1 段 1c: 回復の弾の内の殻（面の少ない多面）\n    out["PolyCore"] = poly_core()       # RI1 段 1c: 回復の弾の芯の多面体')
io.open(P, "w", encoding="utf-8", newline="").write(s.replace("\n", nl))

importlib.reload(xm)
after = (h(xm.ice_spikes2()), h(xm.jelly_cap()))
print("段 1b の網のハッシュ（前 → 後）:", before, "→", after, "✅ 同じ" if before == after else "🔴 違う")
m3 = xm.ice_spikes3()
nv, nt = len(m3.v) // xm.STRIDE, len(m3.t) // 3
zs = [m3.v[i * xm.STRIDE + 2] for i in range(nv)]
tes = [m3.v[i * xm.STRIDE + 9] for i in range(nv)]
import math  # noqa: E402
angs = sorted(set(round(math.degrees(math.atan2(m3.v[i * xm.STRIDE + 1] - m3.v[i * xm.STRIDE + 7], m3.v[i * xm.STRIDE] - m3.v[i * xm.STRIDE + 6])) / 30.0) for i in range(nv)))
rad = [math.hypot(m3.v[i * xm.STRIDE] - m3.v[i * xm.STRIDE + 6], m3.v[i * xm.STRIDE + 1] - m3.v[i * xm.STRIDE + 7]) / 100.0 for i in range(nv)]
print("IceSpikes3: 頂点 %d・三角形 %d ｜ 高さの最大 %.0f cm ｜ 突き出す時刻 %.2f〜%.2f 秒 ｜ 根元の半径 %.1f〜%.1f m ｜ 30° の区分で杭の在る数 %d / 12" % (nv, nt, max(zs), min(tes), max(tes), min(rad), max(rad), len(angs)))
m2 = xm.ice_spikes2()
print("IceSpikes2（段 1b）: 三角形 %d ｜ 高さの最大 %.0f cm" % (len(m2.t) // 3, max(m2.v[i * xm.STRIDE + 2] for i in range(len(m2.v) // xm.STRIDE))))
for nm, mm in (("JellyCapB", xm.jelly_cap(6)), ("PolyCore", xm.poly_core())):
    print("%s: 三角形 %d" % (nm, len(mm.t) // 3))
