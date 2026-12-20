# -*- coding: utf-8 -*-
"""RI1 段 1c（2 回目）: 回復の弾の殻の網を「緯線の印つき」に替える（tools/vfx/x2_meshes.py）。
  最初の画 = 面の線が全部同じ太さで、籠の玉に見えた。→ 入れ子の多角形の輪郭（緯線 = 同じ輪の上の辺）だけを強く光らせ、経線と斜めの辺は薄くする。
  jelly_cap3(nlon) = jelly_cap と同じ形 + 頂点の色 (r, g, b) = 3 つの辺（UV0.x・UV0.y・UV1.x の距離の相手）が緯線か（1 / 0）。面ごとに同じ値。
  登録: JellyCap3A（10 本）・JellyCap3B（6 本）。1 回目に足した JellyCapB の登録は外す（資産は残る・使わない）。段 1b の網 JellyCap は変えない。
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


before = (h(xm.ice_spikes2()), h(xm.jelly_cap()), h(xm.ice_spikes3()))
raw = io.open(P, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in raw else "\n"
s = raw.replace("\r\n", "\n")
assert "def jelly_cap3" not in s
a = "def poly_core():"
assert s.count(a) == 1
fn = '''def jelly_cap3(nlon=10):
    """クラゲの殻 v3（RI1 段 1c）= jelly_cap と同じ形（4 段 × nlon 本・頂 = +Z）+ 緯線の印。
       頂点の色 (r, g, b) = その面の 3 つの辺（UV0.x・UV0.y・UV1.x が測る辺）が緯線（同じ輪の上の辺）なら 1・経線や斜めなら 0 = 材が「入れ子の多角形の輪郭」だけを強く光らせる"""
    rng = random.Random(11)
    m = Mesh()

    def shape(open_k):
        rim_r = 0.78 + 0.32 * open_k; hk = 1.12 - 0.3 * open_k
        vs = []
        for li, (yy, rr) in enumerate(JELLY_RINGS):
            r = rr * (rim_r if li == 0 else (0.9 + 0.1 * open_k))
            off = (li % 2) * 0.5
            for j in range(nlon):
                a = 2 * math.pi * (j + off) / nlon
                vs.append((100.0 * r * math.cos(a), 100.0 * r * math.sin(a), 100.0 * yy * hk))
        vs.append((0.0, 0.0, 100.0 * hk))
        return vs

    c0, c1 = shape(0.0), shape(1.0)
    tris = []
    nr = len(JELLY_RINGS)
    for li in range(nr - 1):
        for j in range(nlon):
            a = li * nlon + j; b = li * nlon + (j + 1) % nlon
            c = (li + 1) * nlon + j; d = (li + 1) * nlon + (j + 1) % nlon
            tris += [(a, b, c), (b, d, c)] if li % 2 == 0 else [(a, b, d), (a, d, c)]
    top = len(c0) - 1
    for j in range(nlon):
        tris.append(((nr - 1) * nlon + j, (nr - 1) * nlon + (j + 1) % nlon, top))
    hmax = c0[top][2]

    def ring(i):
        return nr if i == top else i // nlon

    for (ia, ib, ic) in tris:
        A, B, C = c0[ia], c0[ib], c0[ic]
        nrm = _n(_cross(_sub(B, A), _sub(C, A)))
        cen = ((A[0] + B[0] + C[0]) / 3, (A[1] + B[1] + C[1]) / 3, (A[2] + B[2] + C[2]) / 3)
        if nrm[0] * cen[0] + nrm[1] * cen[1] + nrm[2] * (cen[2] - 20.0) < 0:
            nrm = (-nrm[0], -nrm[1], -nrm[2]); ib, ic = ic, ib; B, C = C, B
        ar2 = _len(_cross(_sub(B, A), _sub(C, A)))
        hA = ar2 / max(_len(_sub(C, B)), 1e-6); hB = ar2 / max(_len(_sub(C, A)), 1e-6); hC = ar2 / max(_len(_sub(B, A)), 1e-6)
        rnd = rng.random()
        # UV0.x = 辺 BC までの距離 / UV0.y = 辺 CA までの距離 / UV1.x = 辺 AB までの距離
        lat = (1.0 if ring(ib) == ring(ic) else 0.0, 1.0 if ring(ic) == ring(ia) else 0.0, 1.0 if ring(ia) == ring(ib) else 0.0, 1.0)
        ids = []
        for (idx, P_, e0, e1x) in ((ia, A, (hA, 0.0), 0.0), (ib, B, (0.0, hB), 0.0), (ic, C, (0.0, 0.0), hC)):
            dl = _sub(c1[idx], c0[idx])
            ids.append(m.vert(P_, nrm, e0, (e1x, rnd), (dl[0], dl[1]), (dl[2], P_[2] / hmax), lat))
        m.tri(ids[0], ids[1], ids[2])
    return m


'''
s = s.replace(a, fn + a)
a = '    out["JellyCapB"] = jelly_cap(6)     # RI1 段 1c: 回復の弾の内の殻（面の少ない多面）\n'
assert s.count(a) == 1
s = s.replace(a, '    out["JellyCap3A"] = jelly_cap3(10)  # RI1 段 1c: 回復の弾の外の殻（三角に割った半球・緯線の印つき）\n    out["JellyCap3B"] = jelly_cap3(6)   # RI1 段 1c: 内の殻（面の少ない多面・緯線の印つき）\n')
io.open(P, "w", encoding="utf-8", newline="").write(s.replace("\n", nl))
importlib.reload(xm)
after = (h(xm.ice_spikes2()), h(xm.jelly_cap()), h(xm.ice_spikes3()))
print("前からの網（杭 v2・傘・杭 v3）のハッシュ:", "✅ 同じ" if before == after else "🔴 違う")
for n in (10, 6):
    mm = xm.jelly_cap3(n)
    nv = len(mm.v) // xm.STRIDE
    lat = sum(mm.v[i * xm.STRIDE + 14] + mm.v[i * xm.STRIDE + 15] + mm.v[i * xm.STRIDE + 16] for i in range(0, nv, 3))
    pos_same = all(abs(mm.v[i * xm.STRIDE + k] - xm.jelly_cap(n).v[i * xm.STRIDE + k]) < 1e-6 for i in range(nv) for k in range(14))
    print("jelly_cap3(%d): 面 %d・緯線の辺の印 %d 個・形は jelly_cap(%d) と同じ = %s" % (n, len(mm.t) // 3, int(lat), n, pos_same))
