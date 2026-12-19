# -*- coding: utf-8 -*-
"""RI1 段 1: tools/vfx/x2_meshes.py に X3 の網 3 つを足す（氷の床の円盤・氷の杭の束・クラゲの傘）。在れば足さない。"""
import io

P = r"C:\Users\佐藤　陸\prismfall\prismfall\tools\vfx\x2_meshes.py"
s = io.open(P, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in s else "\n"
s = s.replace("\r\n", "\n")
if "def ice_disc(" in s:
    print("在る")
    raise SystemExit(0)

ADD = r'''
# ════ RI1 段 1（X3 = docs/96 §6.5〜§6.7・設計 tools/look/beta/ri1/DESIGN_ri1.md §8.4・§8.5・見本の数 = ディレクターの見本のスクリプト 2 つ）════
def ice_lump(th):
    """スローフィールドの凸凹の縁（半径の倍率）= 見本 v1 の Rf(θ) / 14。材（IcePlate）と同じ式"""
    return 1.0 + 0.07 * math.sin(3.0 * th + 1.0) + 0.05 * math.sin(5.0 * th + 2.0) + 0.03 * math.sin(9.0 * th + 0.4)


def ice_disc(nseg=96, nring=4, rad=1.18):
    """氷の床の円盤（穴の無い円盤・半径 1.18 = 凸凹の縁の一番外 1.15 を覆う）。UV0 = 面の上の位置（半径 1 = 区画の半径）= 板の模様は材が描く"""
    m = Mesh()
    c = m.vert((0.0, 0.0, 0.0), (0.0, 0.0, 1.0), (0.0, 0.0))
    rows = []
    for j in range(1, nring + 1):
        r = rad * j / nring
        row = []
        for i in range(nseg):
            a = 2 * math.pi * i / nseg
            row.append(m.vert((100.0 * r * math.cos(a), 100.0 * r * math.sin(a), 0.0), (0.0, 0.0, 1.0), (r * math.cos(a), r * math.sin(a))))
        rows.append(row)
    for i in range(nseg):
        m.tri(c, rows[0][i], rows[0][(i + 1) % nseg])
    for j in range(nring - 1):
        for i in range(nseg):
            a, b = rows[j][i], rows[j][(i + 1) % nseg]
            d, e = rows[j + 1][i], rows[j + 1][(i + 1) % nseg]
            m.tri(a, d, e); m.tri(a, e, b)
    return m


ICE_R_CM = 1400.0   # 杭の束は半径 14 m の区画の大きさで焼く（C++ は 区画の半径 / 14 で広げる）


def ice_spikes(seed=7, nbig=22):
    """氷の杭の束（1 つの網・描画 1 回）= 六角の柱 + 尖った頭・外へ 10〜26° 傾く・大きい杭のまわりに小さい杭 1〜3 本（見本 v1）。
       突き出しは材の押し出し（WPO）で: 頂点ごとに「畳んだ位置から立った位置への矢」を UV に持つ（色の 8 ビットに入れない = 精度）。
       UV0 = (高さの割合 0 根元〜1 先, 杭ごとの乱数) / UV1 = 矢の x・y cm / UV2 = (矢の z cm, 突き出す時刻 秒) / UV3 = (中心からの割合 0〜1, 面ごとの乱数)
       置き方: 中心から 2.4 m より外・縁の 0.9 倍より内・大きい杭どうしは 2.2 m 離す。半径 6 m の内は疎らに小さく（中に居る機体を隠さない = 設計 §8.4）"""
    rng = random.Random(seed)
    m = Mesh()
    bigs = []
    tries = 0
    while len(bigs) < nbig and tries < 4000:
        tries += 1
        a = rng.uniform(0, 2 * math.pi)
        d = 14.0 * math.sqrt(rng.uniform(0.03, 0.81))
        rf = 14.0 * ice_lump(a)
        if d < 2.4 or d > rf * 0.9:
            continue
        u, v = d * math.cos(a), d * math.sin(a)
        if any(math.hypot(u - b[0], v - b[1]) < 2.2 for b in bigs):
            continue
        if d < 6.0 and sum(1 for b in bigs if math.hypot(b[0], b[1]) < 6.0) >= 3:
            continue
        bigs.append((u, v))
    spikes = []
    for (u, v) in bigs:
        d = math.hypot(u, v)
        sc = 0.62 if d < 6.0 else 1.0
        spikes.append((u, v, sc))
        for _ in range(rng.randint(1, 3)):
            a = rng.uniform(0, 2 * math.pi); r = rng.uniform(0.55, 1.1)
            spikes.append((u + r * math.cos(a), v + r * math.sin(a), sc * rng.uniform(0.4, 0.7)))
    n = 6
    for (u, v, sc) in spikes:
        d = math.hypot(u, v); th = math.atan2(v, u)
        frac = min(d / (14.0 * ice_lump(th)), 1.0)
        br = rng.uniform(0.45, 0.80) * sc * 100.0
        hh = rng.uniform(2.0, 3.2) * sc * 100.0
        rot = rng.uniform(0, 2 * math.pi)
        tilt = math.radians(rng.uniform(10, 26))
        tdir = th + rng.uniform(-0.5, 0.5)
        te = 0.42 + frac * 0.62 + rng.uniform(0, 0.05)
        rs = rng.random()
        tx, ty = math.tan(tilt) * math.cos(tdir), math.tan(tilt) * math.sin(tdir)

        def at(k, y, rr):
            """輪の k 番目の頂点（高さ y cm・半径 rr cm）= (位置, 矢)。矢 = 畳んだ時（高さ 0）からの差"""
            bx = u * 100.0 + rr * math.cos(rot + 2 * math.pi * k / n)
            by = v * 100.0 + rr * math.sin(rot + 2 * math.pi * k / n)
            return (bx + y * tx, by + y * ty, y), (y * tx, y * ty, y)

        ysh = hh * 0.52
        apex = ((u * 100.0 + hh * tx, v * 100.0 + hh * ty, hh), (hh * tx, hh * ty, hh))

        def face(pts):
            A, B, C = pts[0][0], pts[1][0], pts[2][0]
            nrm = _n(_cross(_sub(B, A), _sub(C, A)))
            cen = ((A[0] + B[0] + C[0]) / 3 - u * 100.0, (A[1] + B[1] + C[1]) / 3 - v * 100.0)
            if nrm[0] * cen[0] + nrm[1] * cen[1] < 0:   # 外向きにそろえる
                nrm = (-nrm[0], -nrm[1], -nrm[2]); pts = [pts[0], pts[2], pts[1]]
            fr = rng.random()
            ids = [m.vert(p, nrm, (w[2] / hh, rs), (w[0], w[1]), (w[2], te), (frac, fr)) for (p, w) in pts]
            m.tri(ids[0], ids[1], ids[2])

        for k in range(n):
            b0, b1 = at(k, 0.0, br), at(k + 1, 0.0, br)
            s0, s1 = at(k, ysh, br * 0.80), at(k + 1, ysh, br * 0.80)
            face([b0, b1, s1]); face([b0, s1, s0]); face([s0, s1, apex])
    return m


JELLY_RINGS = [(0.0, 1.0), (0.35, 0.95), (0.68, 0.72), (0.9, 0.38)]   # 見本 v1 の傘の輪（高さの割合・半径の割合）


def jelly_cap(nlon=10):
    """クラゲの傘（三角の面で割った半球・4 段 × 10 本 = 70 面・頂 = +Z）。置く形 = 縮んだ形（口が狭く背が高い）。
       開きは材の押し出しで: UV2 = 開いた形への差の x・y cm / UV3 = (差の z cm, 高さの割合 0 口〜1 頂)。UV0・UV1.x = 三角形の 3 辺までの距離 cm（面の縁の線）/ UV1.y = 面ごとの乱数"""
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
    for (ia, ib, ic) in tris:
        A, B, C = c0[ia], c0[ib], c0[ic]
        nrm = _n(_cross(_sub(B, A), _sub(C, A)))
        cen = ((A[0] + B[0] + C[0]) / 3, (A[1] + B[1] + C[1]) / 3, (A[2] + B[2] + C[2]) / 3)
        if nrm[0] * cen[0] + nrm[1] * cen[1] + nrm[2] * (cen[2] - 20.0) < 0:
            nrm = (-nrm[0], -nrm[1], -nrm[2]); ib, ic = ic, ib; B, C = C, B
        ar2 = _len(_cross(_sub(B, A), _sub(C, A)))
        hA = ar2 / max(_len(_sub(C, B)), 1e-6); hB = ar2 / max(_len(_sub(C, A)), 1e-6); hC = ar2 / max(_len(_sub(B, A)), 1e-6)
        rnd = rng.random()
        ids = []
        for (idx, P_, e0, e1x) in ((ia, A, (hA, 0.0), 0.0), (ib, B, (0.0, hB), 0.0), (ic, C, (0.0, 0.0), hC)):
            dl = _sub(c1[idx], c0[idx])
            ids.append(m.vert(P_, nrm, e0, (e1x, rnd), (dl[0], dl[1]), (dl[2], P_[2] / hmax)))
        m.tri(ids[0], ids[1], ids[2])
    return m

'''

a = "\n\ndef build_all():"
assert s.count(a) == 1
s = s.replace(a, ADD + "\n\ndef build_all():")
b = '''    out["DomeS"] = dome_smooth()   # 段 2: 防弾ドーム（目は材）
'''
assert s.count(b) == 1
s = s.replace(b, b + '''    # RI1 段 1（X3）: スローフィールドの氷の床と杭・回復の弾のクラゲの傘
    out["IceDisc"] = ice_disc()
    out["IceSpikes"] = ice_spikes()
    out["JellyCap"] = jelly_cap()
''')
io.open(P, "w", encoding="utf-8", newline="").write(s.replace("\n", nl))
print("✅ x2_meshes.py に X3 の網 3 つ")
