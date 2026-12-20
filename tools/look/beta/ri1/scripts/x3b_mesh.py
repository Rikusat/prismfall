# -*- coding: utf-8 -*-
"""RI1 段 1b: 氷の杭の網の作り直し（IceSpikes2）を tools/vfx/x2_meshes.py に足す。段 1 の IceSpikes は残す（口 xgear.CCRiDemoOld 1 で並べる）。"""
import io

P = r"C:\Users\佐藤　陸\prismfall\prismfall\tools\vfx\x2_meshes.py"
raw = io.open(P, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in raw else "\n"
s = raw.replace("\r\n", "\n")

NEW = r'''

def ice_spikes2(seed=11):
    """氷の杭の束 v2（RI1 段 1b・1 つの網・描画 1 回）= コアの結晶の作りを移した物（tools/look/beta/ri1/RESEARCH_core_crystal.md）:
       六角の柱 + 尖った先・半径は辺ごとに不揃い・先端は軸からずらす / 群れ = 大 1 + 中 2 + 小 3（外へ開く・外ほど大きく傾く）+ 小の単独。
       数 = 群れ 13（大 13・中 26）+ 小 59 = 98 本（設計 §8.7 の上限 = 大 40 + 小 80）。機体を隠さない高さ = 大 1.7〜2.5 m・中 0.9〜1.5 m・小 0.35〜0.75 m・細い（半径 8〜32 cm）。
       終わりに砕ける = 1 本を高さで 2〜3 片に分け（切り口に蓋）、材の押し出しが片ごとに外へ飛ばして回す。
       頂点の数（18 個の枠）: UV0 = 根元の中心からの矢 x・y cm / UV1 = (矢 z cm, 突き出す時刻 秒) / UV2 = 軸の向き x・y（単位の矢）/ UV3 = (高さの段 0 根元〜1 肩〜2 先, 片の中心の高さ cm = 軸に沿って)
       頂点の色 = (杭ごとの乱数, 根元の半径 cm ÷ 64, 片ごとの乱数, 面の幅の座標 0〜1〔縁 = 0 と 1〕)。面ごとの乱数は材が法線から作る"""
    rng = random.Random(seed)
    m = Mesh()
    cl = []
    tries = 0
    while len(cl) < 13 and tries < 6000:
        tries += 1
        a = rng.uniform(0, 2 * math.pi)
        d = 14.0 * math.sqrt(rng.uniform(0.04, 0.80))
        rf = 14.0 * ice_lump(a)
        if d < 2.8 or d > rf * 0.88:
            continue
        u, v = d * math.cos(a), d * math.sin(a)
        if any(math.hypot(u - b[0], v - b[1]) < 3.0 for b in cl):
            continue
        if d < 6.0 and sum(1 for b in cl if math.hypot(b[0], b[1]) < 6.0) >= 2:
            continue
        cl.append((u, v))
    spikes = []   # (u, v, 長さ cm, 半径 cm, 傾き rad, 傾く向き rad, 段 0 大 1 中 2 小, 時刻のずれ)
    for (u, v) in cl:
        d = math.hypot(u, v); th = math.atan2(v, u)
        sc = 0.72 if d < 6.0 else 1.0
        spikes.append((u, v, rng.uniform(170, 250) * sc, rng.uniform(22, 32) * sc, math.radians(rng.uniform(4, 12)), th + rng.uniform(-0.6, 0.6), 0, 0.0))
        a0 = rng.uniform(0, 2 * math.pi)
        for k in range(2):
            a = a0 + math.pi * k + rng.uniform(-0.5, 0.5); r = rng.uniform(0.34, 0.52)
            spikes.append((u + r * math.cos(a), v + r * math.sin(a), rng.uniform(90, 150) * sc, rng.uniform(14, 21) * sc, math.radians(rng.uniform(14, 28)), a + rng.uniform(-0.3, 0.3), 1, 0.04))
        for k in range(3):
            a = a0 + 2.09 * k + rng.uniform(-0.6, 0.6); r = rng.uniform(0.50, 0.85)
            spikes.append((u + r * math.cos(a), v + r * math.sin(a), rng.uniform(35, 75) * sc, rng.uniform(8, 13) * sc, math.radians(rng.uniform(26, 44)), a + rng.uniform(-0.3, 0.3), 2, 0.08))
    lone = 0
    while lone < 20 and tries < 12000:
        tries += 1
        a = rng.uniform(0, 2 * math.pi)
        d = 14.0 * math.sqrt(rng.uniform(0.03, 0.84))
        if d < 2.2 or d > 14.0 * ice_lump(a) * 0.92:
            continue
        u, v = d * math.cos(a), d * math.sin(a)
        if any(math.hypot(u - b[0], v - b[1]) < 1.3 for b in cl):
            continue
        spikes.append((u, v, rng.uniform(35, 70), rng.uniform(8, 13), math.radians(rng.uniform(8, 36)), rng.uniform(0, 2 * math.pi), 2, 0.05))
        lone += 1
    n = 6
    for (u, v, hh, br, tilt, tdir, tier, dte) in spikes:
        d = math.hypot(u, v); th = math.atan2(v, u)
        frac = min(d / (14.0 * ice_lump(th)), 1.0)
        te = 0.34 + frac * 0.56 + dte + rng.uniform(0, 0.03)
        rs = rng.random()
        ax = _n((math.sin(tilt) * math.cos(tdir), math.sin(tilt) * math.sin(tdir), math.cos(tilt)))
        ref = (0.0, 0.0, 1.0) if abs(ax[2]) < 0.9 else (1.0, 0.0, 0.0)
        e1 = _n(_cross(ax, ref)); e2 = _cross(ax, e1)
        rot = rng.uniform(0, 2 * math.pi / n)
        rad = [1.0 + 0.22 * rng.uniform(-1.0, 1.0) for _ in range(n)]
        ang = [rot + 2 * math.pi * (k + rng.uniform(-0.12, 0.12)) / n for k in range(n)]
        taper = rng.uniform(0.05, 0.30)
        tip = max(rng.uniform(0.20, 0.34), min(0.6, 2.6 * br * (1.0 - taper) / hh))
        ysh = hh * (1.0 - tip)                                   # 肩（先細りの始まり）までの長さ（軸に沿って）
        cuts = [0.0, ysh * rng.uniform(0.40, 0.52), ysh] if tier < 2 else [0.0, ysh]
        off1, off2 = rng.uniform(-0.30, 0.30) * br, rng.uniform(-0.30, 0.30) * br
        B = (u * 100.0, v * 100.0, 0.0)

        def ring_pt(k, y):
            """輪の k 番目の頂点（軸に沿った長さ y cm）= 根元の中心からの矢"""
            rr = br * rad[k % n] * (1.0 - taper * (y / max(ysh, 1e-6)))
            c, sn = math.cos(ang[k % n]), math.sin(ang[k % n])
            return tuple(ax[i] * y + rr * (c * e1[i] + sn * e2[i]) for i in range(3))

        apex = tuple(ax[i] * hh + off1 * e1[i] + off2 * e2[i] for i in range(3))

        def vtx(w, nrm, he, hs, sr, uu):
            p = (B[0] + w[0], B[1] + w[1], B[2] + w[2])
            return m.vert(p, nrm, (w[0], w[1]), (w[2], te), (ax[0], ax[1]), (he, hs), (rs, min(br / 64.0, 1.0), sr, uu))

        def tri(ws, hes, hs, sr, uus, cen):
            A, Bq, C = ws
            nrm = _n(_cross(_sub(Bq, A), _sub(C, A)))
            mid = tuple((A[i] + Bq[i] + C[i]) / 3.0 - cen[i] for i in range(3))
            order = (0, 1, 2)
            if nrm[0] * mid[0] + nrm[1] * mid[1] + nrm[2] * mid[2] < 0:
                nrm = (-nrm[0], -nrm[1], -nrm[2]); order = (0, 2, 1)
            ids = [vtx(ws[i], nrm, hes[i], hs, sr, uus[i]) for i in order]
            m.tri(ids[0], ids[1], ids[2])

        nseg = len(cuts) - 1
        for sgi in range(nseg):
            y0, y1 = cuts[sgi], cuts[sgi + 1]
            hs = (y0 + y1) * 0.5; sr = rng.random()
            cen = tuple(ax[i] * hs for i in range(3))
            h0, h1 = y0 / ysh, y1 / ysh
            for k in range(n):
                a0_, a1_, b0_, b1_ = ring_pt(k, y0), ring_pt(k + 1, y0), ring_pt(k, y1), ring_pt(k + 1, y1)
                tri((a0_, a1_, b1_), (h0, h0, h1), hs, sr, (0.0, 1.0, 1.0), cen)
                tri((a0_, b1_, b0_), (h0, h1, h1), hs, sr, (0.0, 1.0, 0.0), cen)
            # 切り口の蓋（砕けた時に中が空に見えない）: 上の面（最後の片は先端が塞ぐ）と下の面（根元は床の下 = 要らない）
            c0, c1 = tuple(ax[i] * y0 for i in range(3)), tuple(ax[i] * y1 for i in range(3))
            for k in range(n):
                if sgi > 0:
                    tri((c0, ring_pt(k + 1, y0), ring_pt(k, y0)), (h0, h0, h0), hs, sr, (0.5, 0.5, 0.5), cen)
                if sgi < nseg - 1:
                    tri((c1, ring_pt(k, y1), ring_pt(k + 1, y1)), (h1, h1, h1), hs, sr, (0.5, 0.5, 0.5), cen)
        # 先端の片（肩 → 先）: 高さの段 = 1（肩）→ 2（先）。面の幅の座標 = 肩で 0 と 1・先で 0.5
        hs = ysh + (hh - ysh) * 0.4; sr = rng.random()
        cen = tuple(ax[i] * hs for i in range(3))
        csh = tuple(ax[i] * ysh for i in range(3))
        for k in range(n):
            tri((ring_pt(k, ysh), ring_pt(k + 1, ysh), apex), (1.0, 1.0, 2.0), hs, sr, (0.0, 1.0, 0.5), cen)
            tri((csh, ring_pt(k + 1, ysh), ring_pt(k, ysh)), (1.0, 1.0, 1.0), hs, sr, (0.5, 0.5, 0.5), cen)
    return m
'''
a = "\n\nJELLY_RINGS = ["
assert s.count(a) == 1 and "def ice_spikes2" not in s
s = s.replace(a, NEW + a)
a = '''    out["IceSpikes"] = ice_spikes()'''
if s.count(a) != 1:
    import re
    hits = [ln for ln in s.split("\n") if 'out["IceSpikes"]' in ln]
    raise SystemExit("登録の行が違う: %r" % hits)
s = s.replace(a, a + '''\n    out["IceSpikes2"] = ice_spikes2()   # RI1 段 1b: 杭の作り直し（コアの結晶の作り・大小の群れ・砕ける片）。段 1 の IceSpikes は口 xgear.CCRiDemoOld で並べるために残す''')
io.open(P, "w", encoding="utf-8", newline="").write(s.replace("\n", nl))
print("ok")
