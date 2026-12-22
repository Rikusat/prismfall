# -*- coding: utf-8 -*-
"""素材の回（docs/78 §5z-10・C-371）: 効果の専用のメッシュを手続きで起こす。真実源はこのファイル 1 つ（バイナリは git に入れない = 毎回ここから作る）。
   読む所 = ① tools/ue/30_build_cc_vfx2.py（UE の中で StaticMesh にする = UXGearCCVfxBuild::BuildMesh）② tools/vfx/x2_mesh_preview.py（UE なしで形を下見する）。

   単位 = cm。軸 = UE（X 前・Y 右・Z 上）。面の表 = 反時計回り（UE は左手系 = 裏返って見えたら TRI の順を逆に = 材は両面なので見えは変わらない）。
   頂点 1 つ = 18 個の数:  位置 3・法線 3・UV0 2・UV1 2・UV2 2・UV3 2・色 4
   材が読む決まり:
     結晶の類（壁・欠片）: UV0.x / UV0.y / UV1.x = 三角形の 3 辺までの距離 cm（3 つのうち最小 = いちばん近い継ぎ目までの距離）・UV1.y = 面ごとの乱数・UV2 = 物の中の位置（-1〜1 / 0〜1）・UV3.x = 面の類・色 R = 乱数 2
     六角の類（盾・天蓋）: UV0.x = 目の線の重み（外周 1 → 内側 0）・UV0.y = 目ごとの乱数・UV1 = 面の上の位置（-1〜1）・UV2 = 目の中心 xy・UV3 = (目の中心 z, 中心からの順番 0〜1)
     帯・筒・輪: UV0 = (長さ / 周り 0〜1, 幅 / 高さ 0〜1)
"""
import math
import random

STRIDE = 18


def _n(v):
    l = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2]) or 1.0
    return (v[0] / l, v[1] / l, v[2] / l)


def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _len(a):
    return math.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2])


class Mesh:
    def __init__(self):
        self.v = []   # 18 個ずつ
        self.t = []

    def vert(self, p, n, uv0=(0, 0), uv1=(0, 0), uv2=(0, 0), uv3=(0, 0), col=(1, 1, 1, 1)):
        self.v.extend([p[0], p[1], p[2], n[0], n[1], n[2], uv0[0], uv0[1], uv1[0], uv1[1], uv2[0], uv2[1], uv3[0], uv3[1], col[0], col[1], col[2], col[3]])
        return len(self.v) // STRIDE - 1

    def tri(self, a, b, c):
        self.t.extend([a, b, c])

    def facet(self, A, B, C, rnd, uv2f, kind=1.0, rnd2=0.5, flip=False):
        """結晶の面 1 枚（頂点は面ごとに別 = 平らな陰・3 辺までの距離を UV に持つ）。uv2f(p) = 物の中の位置"""
        if flip:
            B, C = C, B
        nrm = _n(_cross(_sub(B, A), _sub(C, A)))
        ar2 = _len(_cross(_sub(B, A), _sub(C, A)))   # 面積 × 2
        hA = ar2 / max(_len(_sub(C, B)), 1e-6)
        hB = ar2 / max(_len(_sub(C, A)), 1e-6)
        hC = ar2 / max(_len(_sub(B, A)), 1e-6)
        ia = self.vert(A, nrm, (hA, 0.0), (0.0, rnd), uv2f(A), (kind, rnd2), (rnd2, 0, 0, 1))
        ib = self.vert(B, nrm, (0.0, hB), (0.0, rnd), uv2f(B), (kind, rnd2), (rnd2, 0, 0, 1))
        ic = self.vert(C, nrm, (0.0, 0.0), (hC, rnd), uv2f(C), (kind, rnd2), (rnd2, 0, 0, 1))
        self.tri(ia, ib, ic)

    def bounds(self):
        xs = self.v[0::STRIDE]; ys = self.v[1::STRIDE]; zs = self.v[2::STRIDE]
        return (min(xs), min(ys), min(zs)), (max(xs), max(ys), max(zs))


# ════ ディフェンダーの膜（右クリック）= 六角の蜂の巣の目が並ぶ、丸く張り出した盾 ════
#   球の面の一部（半径 SH_R・機体の中心から）。左右 = 照準の向き ±55°（当たりの角 = XGearCC::Alt::BarrierHalfDeg と同じ）。上下 = -16°〜+50°。
#   目 = 頂点が上を向く六角（縦の辺が左右）。外形 = 目の中心が角の丸い枠の内に在る物だけ = 縁が蜂の巣の形のぎざぎざ（参照の左の物）。
SH_R = 205.0             # 1 巡目 = 260 は機体（幅 約 2 m）に対して大きすぎた（弦 4.3 m）→ 弦 3.4 m = 前の板の幅と同じ
SH_YAW = 55.0
SH_E0, SH_E1 = -16.0, 50.0
SH_CELL = 9.4          # 目の中心から頂点まで（°）
SH_INSET = 0.80        # 目の内側の六角（外周との間 = 線）
SH_BULGE = 2.0         # 目の真ん中を外へ押す cm（目ごとに浅い切り子）


def _sph(a_deg, e_deg, r):
    a = math.radians(a_deg); e = math.radians(e_deg)
    return (r * math.cos(e) * math.cos(a), r * math.cos(e) * math.sin(a), r * math.sin(e))


def hex_shield(seed=11):
    rng = random.Random(seed)
    m = Mesh()
    ec = (SH_E0 + SH_E1) * 0.5
    eh = (SH_E1 - SH_E0) * 0.5
    w = SH_CELL * math.sqrt(3.0)      # 横の間隔
    hrow = SH_CELL * 1.5              # 縦の間隔
    cells = []
    nrow = int(math.ceil(eh * 2 / hrow)) + 2
    ncol = int(math.ceil(SH_YAW * 2 / w)) + 2
    for r in range(-nrow, nrow + 1):
        for c in range(-ncol, ncol + 1):
            a = (c + (0.5 if (r & 1) else 0.0)) * w
            e = ec + r * hrow
            # 角の丸い枠（超楕円）の内
            if (abs(a) / (SH_YAW + 1.0)) ** 3.4 + (abs(e - ec) / (eh + 2.0)) ** 3.4 > 1.0:
                continue
            cells.append((a, e))
    dmax = max(math.hypot(a / SH_YAW, (e - ec) / eh) for a, e in cells)
    for a, e in cells:
        C = _sph(a, e, SH_R + SH_BULGE)
        nrm = _n(C)
        rnd = rng.random(); rnd2 = rng.random()
        order = math.hypot(a / SH_YAW, (e - ec) / eh) / dmax
        cen_xy = (C[0], C[1]); cen_z = (C[2], order)
        outer, inner = [], []
        for k in range(6):
            ang = math.radians(90.0 + 60.0 * k)
            # 緯度が上がると経度の 1° が短くなる = 目の形が潰れないよう、経度の側を 1 / cos で広げる
            da = SH_CELL * math.cos(ang) / max(math.cos(math.radians(e)), 0.35)
            de = SH_CELL * math.sin(ang)
            outer.append(_sph(a + da, e + de, SH_R))
            inner.append(_sph(a + da * SH_INSET, e + de * SH_INSET, SH_R + SH_BULGE * 0.4))

        def uv1(p):
            aa = math.degrees(math.atan2(p[1], p[0])); ee = math.degrees(math.asin(max(-1.0, min(1.0, p[2] / _len(p)))))
            return (aa / SH_YAW, (ee - ec) / eh)

        ic = m.vert(C, nrm, (0.0, rnd), uv1(C), cen_xy, cen_z, (rnd2, 0, 0, 1))
        io = [m.vert(p, nrm, (1.0, rnd), uv1(p), cen_xy, cen_z, (rnd2, 0, 0, 1)) for p in outer]
        ii = [m.vert(p, nrm, (0.0, rnd), uv1(p), cen_xy, cen_z, (rnd2, 0, 0, 1)) for p in inner]
        for k in range(6):
            k2 = (k + 1) % 6
            m.tri(ic, ii[k], ii[k2])
            m.tri(ii[k], io[k], io[k2])
            m.tri(ii[k], io[k2], ii[k2])
    return m, dict(cells=len(cells))


# ════ ディフェンダーの膜・2 つ目の作り（参照を拡大して見直した）= なめらかな殻。目（六角）は材が UV から描く = 外形のなめらかな曲線で目が切れる ════
#   外形 = 角の丸い枠（超楕円）。中心から縁へ輪を重ねた格子。UV0 = 目の座標（左右の角度 ÷ 目の大きさ, 上下の角度 ÷ 目の大きさ）・UV1 = (中心 0 → 縁 1, 周りの向き 0〜1)
SHL_R = 240.0
SHL_CELL = 9.5       # 目の中心から頂点まで（°）
SHL_N = 3.2          # 枠の丸さ（2 = 楕円・大きいほど四角い）


def hex_shell(nring=12, nseg=72):
    m = Mesh()
    ec = (SH_E0 + SH_E1) * 0.5
    eh = (SH_E1 - SH_E0) * 0.5
    ah = SH_YAW + 2.0

    def bound(phi):
        c, sn = math.cos(phi), math.sin(phi)
        k = (abs(c) ** SHL_N + abs(sn) ** SHL_N) ** (-1.0 / SHL_N)
        return ah * k * c, eh * k * sn

    def vtx(rho, i):
        phi = 2 * math.pi * i / nseg
        ba, be = bound(phi)
        a = ba * rho; e = ec + be * rho
        p = _sph(a, e, SHL_R)
        return m.vert(p, _n(p), (a / SHL_CELL, (e - ec) / SHL_CELL), (rho, i / nseg), (p[0], p[1]), (p[2], rho), (0, 0, 0, 1))

    rows = []
    for j in range(nring + 1):
        rho = (j / nring) ** 0.85
        rows.append([vtx(rho, i) for i in range(nseg + 1)] if j > 0 else [vtx(0.0, 0)] * (nseg + 1))
    for j in range(nring):
        for i in range(nseg):
            a, b, c, d = rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]
            if j > 0:
                m.tri(a, b, c)
            m.tri(a, c, d)
    return m


# ════ ディフェンダーの六角の盾・板の形（Ric 2026-12-05: 外形は前の版の板のまま・その中に六角の目を敷く）════
#   外形 = 前の版の板（XGearCCCombatView.cpp の Pt[6]）: 幅 3.4 m × 高さ 2.2 m（XGearCC::Alt::BarrierWM / BarrierHM）・上下の辺は幅の 0.55。
#   原点 = 板の中心（機体の前 2.4 m・+30 cm = 置くのは UE の側）。X = 板の向き（平ら）・Y = 幅・Z = 高さ。
#   UV0 = 目の座標（殻と同じ材 M_X2_HexShell を使う）・UV1 = (rho, phi)（rho 1 = 外形 → 縁は外形に沿って閉じる・縁で切れる目は切れたまま）。
#   法線だけ外へ少し倒す = 面の照り（フレネル）が場所で変わる。形は平ら = 当たった点は板の面の上。
PL_HW, PL_HH, PL_TOPK = 170.0, 110.0, 0.55
PL_CELL = 26.0            # 目の平らな辺の間 = 約 45 cm（板の高さに 約 5 段 = 参照の密度）


def hex_plate(nring=10, nedge=12):
    m = Mesh()
    pts = [(-PL_HW, 0.0), (-PL_HW * PL_TOPK, PL_HH), (PL_HW * PL_TOPK, PL_HH), (PL_HW, 0.0), (PL_HW * PL_TOPK, -PL_HH), (-PL_HW * PL_TOPK, -PL_HH)]
    out = []
    for k in range(6):
        (y0, z0), (y1, z1) = pts[k], pts[(k + 1) % 6]
        for j in range(nedge):
            t = j / nedge
            out.append((y0 + (y1 - y0) * t, z0 + (z1 - z0) * t))
    nseg = len(out)

    def vtx(rho, i):
        y, z = out[i % nseg][0] * rho, out[i % nseg][1] * rho
        return m.vert((0.0, y, z), _n((1.0, 0.55 * y / PL_HW, 0.55 * z / PL_HH)), (y / PL_CELL, z / PL_CELL), (rho, (i % nseg) / nseg), (1.0, 0.0), (0.0, rho), (0, 0, 0, 1))

    rows = []
    for j in range(nring + 1):
        rho = (j / nring) ** 0.85
        rows.append([vtx(rho, i) for i in range(nseg + 1)] if j > 0 else [vtx(0.0, 0)] * (nseg + 1))
    for j in range(nring):
        for i in range(nseg):
            a, b, c, d = rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]
            if j > 0:
                m.tri(a, b, c)
            m.tri(a, c, d)
    return m


# ════ ディフェンダーの波状の壁（Q）= 三角の切り子の結晶の板が並ぶ壁・継ぎ目が白く光る・上の縁がぎざぎざ ════
#   壁の全体（節 5 枚 = 幅 14 m）を 1 つの三角の網で起こしてから、節の境で 5 つに切る = 隣の節と継ぎ目がつながる。
#   当たりの箱 = 節 1 枚 2.8 × 1.2 × 5.0 m（XGearCC::Skill::WallNodeWM / WallThickM / WallHeightM）。見えは箱の内に収める（上の縁の山 = 5.0 m・谷 = 4.35 m まで）。
#   節の原点 = 節の中心・床の高さ（X = 厚み・Y = 幅・Z = 高さ）。
WL_NODE_W, WL_THICK, WL_H = 280.0, 120.0, 500.0
WL_NODES = 5
WL_COLS_PER_NODE = 2      # 節 1 枚の中の縦の列の間（3 = 三角の幅 約 0.93 m = 参照の密度。「線の網」に見えた原因は面の薄さと、向こう側の面の線の重なりだった = 3 巡目）
WL_ROWS = 3               # 横の段（最後の段 = 上の縁）
WL_TOP_LO, WL_TOP_HI = 385.0, 500.0   # 形の束 1 回目: 上の縁が「ゆるい波」→ 谷を 4.35 → 3.85 m へ（山は 5.0 m = 当たりの箱の上の面）


def crystal_wall(seed=5):
    """節ごとに、段ごとに半分ずれた三角の列（偶数の段 = 列の境に点・奇数の段 = 列の真ん中に点 + 節の両端）。節の境の点は隣の節と同じ（y は動かさない・z と厚みは境の番号で決める）"""
    rng = random.Random(seed)
    half = WL_NODES * WL_NODE_W * 0.5
    dy = WL_NODE_W / WL_COLS_PER_NODE
    nb = WL_NODES + 1

    def zrow(r, jit):
        if r == 0:
            return 0.0
        if r == WL_ROWS:
            return None
        return (WL_TOP_LO - 6.0) * r / WL_ROWS + jit * (WL_TOP_LO / WL_ROWS)

    def mk(y, r, peak, on_border, rr):
        """点 1 つ（前の面・後ろの面）"""
        z = zrow(r, rr.uniform(-0.21, 0.21))
        if z is None:
            z = (WL_TOP_HI - rr.uniform(0.0, 12.0)) if peak else (WL_TOP_LO + rr.uniform(0.0, 20.0))
        yy = y if (on_border or r in (0,)) else y + rr.uniform(-0.16, 0.16) * dy
        tk = (WL_THICK * 0.5 - 6.0) * (1.0 - 0.52 * (z / WL_H) ** 1.5)
        k = 0.35 if r in (0, WL_ROWS) else 1.0
        xf = tk - rr.uniform(2.0, 20.0) * k
        xb = -(tk - rr.uniform(2.0, 20.0) * k)
        return (xf, yy, z), (xb, yy, z)

    # 節の境の点（段ごと・隣の節と共有）
    border = [[mk(-half + b * WL_NODE_W, r, (b + r) % 2 == 0, True, rng) for r in range(WL_ROWS + 1)] for b in range(nb)]
    nodes = []
    for nd in range(WL_NODES):
        y0 = -half + nd * WL_NODE_W
        yc = y0 + WL_NODE_W * 0.5
        rows = []
        for r in range(WL_ROWS + 1):
            pts = [border[nd][r]]
            if r % 2 == 0:
                for c in range(1, WL_COLS_PER_NODE):
                    pts.append(mk(y0 + c * dy, r, (c + nd) % 2 == 0, False, rng))
            else:
                for c in range(WL_COLS_PER_NODE):
                    pts.append(mk(y0 + (c + 0.5) * dy, r, (c + nd) % 2 == 1, False, rng))
            pts.append(border[nd + 1][r])
            rows.append(pts)
        m = Mesh()

        def loc(q, _yc=yc):
            return (q[0], q[1] - _yc, q[2])

        def uv2f(q, _yc=yc):
            return ((q[1] + _yc) / half, q[2] / WL_H)

        for r in range(WL_ROWS):
            lo, hi = rows[r], rows[r + 1]
            a = b = 0
            # 2 つの段を y の順に縫い合わせる
            while a < len(lo) - 1 or b < len(hi) - 1:
                take_lo = (b >= len(hi) - 1) or (a < len(lo) - 1 and lo[a + 1][0][1] <= hi[b + 1][0][1])
                for side in (1, 0):
                    if take_lo:
                        A, B, C = lo[a][1 - side], lo[a + 1][1 - side], hi[b][1 - side]
                    else:
                        A, B, C = lo[a][1 - side], hi[b + 1][1 - side], hi[b][1 - side]
                    m.facet(loc(A), loc(B), loc(C), rng.random(), uv2f, 1.0 if side else 0.0, rng.random(), flip=(side == 0))
                if take_lo:
                    a += 1
                else:
                    b += 1
        # 上の縁（前と後ろの頂をつなぐ峰の面 = 類 0.75）
        top = rows[WL_ROWS]
        for k in range(len(top) - 1):
            a, b = loc(top[k][0]), loc(top[k + 1][0])
            c, d = loc(top[k + 1][1]), loc(top[k][1])
            m.facet(a, c, b, rng.random(), uv2f, 0.75, rng.random())
            m.facet(a, d, c, rng.random(), uv2f, 0.75, rng.random())
        # 節の両端の面（1 節だけ残っても閉じて見える・類 0.25 = 継ぎ目の線を出さない）
        for bi, fl in ((nd, False), (nd + 1, True)):
            for r in range(WL_ROWS):
                a, b = loc(border[bi][r][1]), loc(border[bi][r][0])
                c, d = loc(border[bi][r + 1][0]), loc(border[bi][r + 1][1])
                m.facet(a, b, c, rng.random(), uv2f, 0.25, rng.random(), flip=fl)
                m.facet(a, c, d, rng.random(), uv2f, 0.25, rng.random(), flip=fl)
        nodes.append(m)
    return nodes


# ════ RI1 段 1d: 壁の新しい形（三角に割った多面の結晶の連なり・頂がのこぎりの歯・端ほど低い）════
#   形の表 = tools/vfx/wall_crest.py（当たりの箱と同じ表）。節ごとに 1 つの網（原点 = 節の中心・床の高さ）。
#   頂点の決まり（facet と同じ）に加えて: 法線 = 見えの陰影のための仮の傾き（形の平らな面より強く折れて見える = 面ごとの明暗）・色 G = 高さ ÷ その横の頂の高さ（0 = 床・1 = 頂）
#   面の類 UV3.x = 1 前 / 0 後ろ / 0.75 頂の稜の面 / 0.25 節の端の面（色 B = 0 左・1 右）/ 0.5 床の光の帯（UV0.x = 壁の足元からの距離 cm・UV0.y = 壁に沿う位置 cm）
def _delaunay(pts):
    """2 次元のドロネーの三角割り（小さな点の集まり用・外側の大きな三角から足していく）"""
    n = len(pts)
    P = list(pts) + [(-1.0e5, -1.0e5), (1.0e5, -1.0e5), (0.0, 1.0e5)]
    T = [(n, n + 1, n + 2)]

    def circ(t):
        (ax, ay), (bx, by), (cx, cy) = P[t[0]], P[t[1]], P[t[2]]
        d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
        if abs(d) < 1e-9:
            return (0.0, 0.0, 1e30)
        ux = ((ax * ax + ay * ay) * (by - cy) + (bx * bx + by * by) * (cy - ay) + (cx * cx + cy * cy) * (ay - by)) / d
        uy = ((ax * ax + ay * ay) * (cx - bx) + (bx * bx + by * by) * (ax - cx) + (cx * cx + cy * cy) * (bx - ax)) / d
        return (ux, uy, (ax - ux) ** 2 + (ay - uy) ** 2)
    C = {T[0]: circ(T[0])}
    for i in range(n):
        x, y = P[i]
        bad = [t for t in T if (x - C[t][0]) ** 2 + (y - C[t][1]) ** 2 < C[t][2] * (1 - 1e-12)]
        ed = {}
        for t in bad:
            for e in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
                k = (min(e), max(e)); ed[k] = ed.get(k, 0) + 1
        T = [t for t in T if t not in bad]
        for (a, b), c in ed.items():
            if c == 1:
                t = (a, b, i); T.append(t); C[t] = circ(t)
    out = []
    for t in T:
        if max(t) < n:
            (ax, ay), (bx, by), (cx, cy) = P[t[0]], P[t[1]], P[t[2]]
            a2 = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
            if abs(a2) > 1.0:
                out.append(t if a2 > 0 else (t[0], t[2], t[1]))
    return out


def _in_poly(poly, x, y):
    c = False; n = len(poly)
    for i in range(n):
        (x0, y0), (x1, y1) = poly[i], poly[(i + 1) % n]
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
            c = not c
    return c


def crystal_wall3(seed=29):
    import os
    import runpy
    WC = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "wall_crest.py"))
    NOTCH, CELLS, peaks, hgt = WC["NOTCH"], WC["CELLS"], WC["peaks"](), WC["height"]
    rng = random.Random(seed)
    half = WC["HALF"] * 100.0; W = WC["NODE_W"] * 100.0; NN = WC["NODES"]
    BEV = 9.0                                              # 頂の稜: 真ん中が頂の高さ・前と後ろの縁は 9 cm 低い
    BASE = -35.0                                           # 床の下まで伸ばす（坂でも隙間が見えない）

    def H(y):
        return hgt(y / 100.0) * 100.0

    def depth(rr, par):
        """点ごとの厚みの位置（当たりの箱 ±60 cm の内へ 2〜12 cm）と、陰影のための仮の出っ張り cm"""
        return 60.0 - rr.uniform(2.0, 12.0), (1.0 if par else -1.0) * rr.uniform(30.0, 78.0)

    # 節の境の点（隣の節と同じ）: 床・途中・谷
    border = []
    for b in range(NN + 1):
        y = -half + b * W; h = H(y) - BEV
        fr = (0.50,) if h < 260 else ((0.36, 0.70) if b % 2 else (0.27, 0.60))
        zs = [0.0] + [h * (f + rng.uniform(-0.03, 0.03)) for f in fr] + [h]
        border.append([(y, z, depth(rng, (b + i) % 2 == 0), depth(rng, (b + i) % 2 == 1)) for i, z in enumerate(zs)])
    nodes = []
    for nd in range(NN):
        y0 = -half + nd * W; y1 = y0 + W; yc = (y0 + y1) / 2
        pts = []                                           # (y, z, 前の奥行き, 後ろの奥行き)
        pts += border[nd]; nb0 = len(border[nd])
        pts += border[nd + 1]; nb1 = len(border[nd + 1])
        # 頂の折れ線（左の谷 → … → 右の谷）
        ks = [k for k in range(len(CELLS)) if CELLS[k][0] == nd]
        cr = [nb0 - 1]
        for j, k in enumerate(ks):
            py, pz = peaks[k][0] * 100.0, peaks[k][1] * 100.0 - BEV
            pts.append((py, pz, depth(rng, True), depth(rng, True))); cr.append(len(pts) - 1)
            if k != ks[-1]:
                ny, nz = NOTCH[k + 1][0] * 100.0, NOTCH[k + 1][1] * 100.0 - BEV
                pts.append((ny, nz, depth(rng, False), depth(rng, False))); cr.append(len(pts) - 1)
        cr.append(nb0 + nb1 - 1)
        # 床の点
        for c in range(1, 3):
            pts.append((y0 + W * c / 3.0 + rng.uniform(-22, 22), 0.0, depth(rng, c % 2 == 0), depth(rng, c % 2 == 1)))
        poly = [(pts[i][0], pts[i][1]) for i in cr] + [(y1, 0.0), (y0, 0.0)]
        # 中の点: 段ごとに半分ずらす（段の数はその所の高さで決まる）
        for r in range(1, 5):
            for c in range(3):
                y = y0 + W * (c + (0.28 if r % 2 else 0.72) + rng.uniform(-0.13, 0.13)) / 3.0
                h = H(y) - BEV; nr = max(2, int(round(h / 128.0)))
                if r >= nr:
                    continue
                z = h * (r + rng.uniform(-0.16, 0.16)) / nr
                if min(y - y0, y1 - y) < 34.0 or not _in_poly(poly, y, z):
                    continue
                if any((y - q[0]) ** 2 + (z - q[1]) ** 2 < 62.0 ** 2 for q in pts):
                    continue
                # 頂の折れ線に近すぎる点は入れない（細い三角 = うるさい線）
                near = min(_seg_d(y, z, pts[a], pts[b]) for a, b in zip(cr, cr[1:]))
                if near < 46.0:
                    continue
                pts.append((y, z, depth(rng, (r + c + nd) % 2 == 0), depth(rng, (r + c + nd) % 2 == 1)))
        tri = []
        for t in _delaunay([(q[0], q[1]) for q in pts]):
            cy = sum(pts[i][0] for i in t) / 3.0; cz = sum(pts[i][1] for i in t) / 3.0
            if _in_poly(poly, cy, cz):
                tri.append(t)
        m = Mesh()

        def uv2f(q, _yc=yc):
            return ((q[1] + _yc) / half, q[2] / 500.0)

        def put(A, B, C, nrm, rnd, kind, rnd2, sd=0.0, d3=None):
            """1 枚（法線は渡された仮の物・3 辺までの距離 cm）"""
            ar2 = _len(_cross(_sub(B, A), _sub(C, A)))
            hA, hB, hC = ar2 / max(_len(_sub(C, B)), 1e-6), ar2 / max(_len(_sub(C, A)), 1e-6), ar2 / max(_len(_sub(B, A)), 1e-6)
            if d3:
                hA, hB, hC = d3
            ids = []
            for q, (u0, u1, u2) in ((A, (hA, 0.0, 0.0)), (B, (0.0, hB, 0.0)), (C, (0.0, 0.0, hC))):
                g = min(max(q[2] / max(H(q[1] + yc), 1.0), 0.0), 1.0)
                ids.append(m.vert(q, nrm, (u0, u1), (u2, rnd), uv2f(q), (kind, rnd2), (rnd2, g, sd, 1)))
            m.tri(*ids)
        for side in (1, 0):
            sg = 1.0 if side else -1.0
            for t in tri:
                q = [pts[i] for i in t]
                A, B, C = [(sg * (a[2] if side else a[3])[0], a[0] - yc, a[1]) for a in q]
                Av, Bv, Cv = [(sg * (60.0 + (a[2] if side else a[3])[1]), a[0] - yc, a[1]) for a in q]
                nv = _n(_cross(_sub(Bv, Av), _sub(Cv, Av)))
                if nv[0] * sg < 0:
                    nv = (-nv[0], -nv[1], -nv[2])
                if side:
                    put(A, B, C, nv, rng.random(), 1.0, rng.random())
                else:
                    put(A, C, B, nv, rng.random(), 0.0, rng.random())
            # 床の下の裾（坂で隙間が見えない）
            fl = sorted([a for a in pts if a[1] == 0.0], key=lambda a: a[0])
            for a, b in zip(fl, fl[1:]):
                xa, xb = sg * (a[2] if side else a[3])[0], sg * (b[2] if side else b[3])[0]
                A, B, C, D = (xa, a[0] - yc, 0.0), (xb, b[0] - yc, 0.0), (xb, b[0] - yc, BASE), (xa, a[0] - yc, BASE)
                nv = (sg, 0.0, 0.0); r1, r2 = rng.random(), rng.random()
                put(A, B, C, nv, r1, 1.0 if side else 0.0, r2, d3=(99.0, 99.0, 99.0)); put(A, C, D, nv, r1, 1.0 if side else 0.0, r2, d3=(99.0, 99.0, 99.0))
        # 頂の稜: 前の縁 → 真ん中（頂の高さ）→ 後ろの縁
        for a, b in zip(cr, cr[1:]):
            a, b = pts[a], pts[b]
            ca, cb = (0.0, a[0] - yc, a[1] + BEV), (0.0, b[0] - yc, b[1] + BEV)
            for side in (1, 0):
                sg = 1.0 if side else -1.0
                ea, eb = (sg * (a[2] if side else a[3])[0], a[0] - yc, a[1]), (sg * (b[2] if side else b[3])[0], b[0] - yc, b[1])
                sl = math.atan2(b[1] - a[1], b[0] - a[0]); nv = _n((sg * 0.55, -math.sin(sl), math.cos(sl)))
                r1, r2 = rng.random(), rng.random()
                put(ea, eb, cb, nv, r1, 0.75, r2); put(ea, cb, ca, nv, r1, 0.75, r2)
        # 節の端の面（隣の節が割れた・無い時だけ材が描く）
        for bi, yb, sd in ((nd, -W / 2, 0.0), (nd + 1, W / 2, 1.0)):
            col = border[bi]; nv0 = -1.0 if sd < 0.5 else 1.0
            for j, (a, b) in enumerate(zip(col, col[1:])):
                A, B, C, D = (a[2][0], yb, a[1]), (-a[3][0], yb, a[1]), (-b[3][0], yb, b[1]), (b[2][0], yb, b[1])
                t = rng.uniform(-0.55, 0.55)
                nv = _n((t, nv0, 0.35)); nw = _n((-t, nv0, -0.1))
                if j % 2:
                    put(A, B, C, nv, rng.random(), 0.25, rng.random(), sd); put(A, C, D, nw, rng.random(), 0.25, rng.random(), sd)
                else:
                    put(A, B, D, nv, rng.random(), 0.25, rng.random(), sd); put(B, C, D, nw, rng.random(), 0.25, rng.random(), sd)
            a = col[-1]
            put((a[2][0], yb, a[1]), (-a[3][0], yb, a[1]), (0.0, yb, a[1] + BEV), (0.0, nv0, 0.2), rng.random(), 0.25, rng.random(), sd)
        # 床の光の帯（前と後ろ・両端の節は端もまわる）
        z = 2.5; R = 150.0

        def band(a, b, ua, ub):
            """a・b = 足元の点 (x, y, 外の向き)。4 角 1 枚"""
            (ax, ay, adx, ady), (bx, by, bdx, bdy) = a, b
            ids = []
            for (x, y, u, w) in ((ax, ay, 0.0, ua), (bx, by, 0.0, ub), (bx + bdx * R, by + bdy * R, R, ub), (ax + adx * R, ay + ady * R, R, ua)):
                ids.append(m.vert((x, y, z), (0.0, 0.0, 1.0), (u, w), (999.0, 0.5), ((y + yc) / half, 0.0), (0.5, 0.5), (0.5, 0.0, 0.5, 1)))
            m.tri(ids[0], ids[1], ids[2]); m.tri(ids[0], ids[2], ids[3])
        for sg in (1.0, -1.0):
            for j in range(4):
                ya, yb2 = -W / 2 + W * j / 4.0, -W / 2 + W * (j + 1) / 4.0
                band((sg * 52.0, ya, sg, 0.0), (sg * 52.0, yb2, sg, 0.0), ya + yc, yb2 + yc)
        for on, yb, dr in ((nd == 0, -W / 2, -1.0), (nd == NN - 1, W / 2, 1.0)):
            if not on:
                continue
            band((-52.0, yb, 0.0, dr), (52.0, yb, 0.0, dr), yb + yc - 52.0, yb + yc + 52.0)
            for sg in (1.0, -1.0):
                for j in range(4):
                    a0, a1 = math.pi / 2 * j / 4.0, math.pi / 2 * (j + 1) / 4.0
                    band((sg * 52.0, yb, sg * math.cos(a0), dr * math.sin(a0)), (sg * 52.0, yb, sg * math.cos(a1), dr * math.sin(a1)), yb + yc + 52.0 + 20 * j, yb + yc + 72.0 + 20 * j)
        nodes.append(m)
    return nodes


def _seg_d(x, y, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = min(max(((x - a[0]) * dx + (y - a[1]) * dy) / max(dx * dx + dy * dy, 1e-9), 0.0), 1.0)
    return math.hypot(x - a[0] - dx * t, y - a[1] - dy * t)


# ════ 結晶の欠片（細長い両錐の結晶・長さ 100 cm・X が長い軸）= 割れた壁・撃破・着弾の破片 ════
def crystal_shard(seed, nside=5, length=100.0, rad=15.0, taper=0.42):
    rng = random.Random(seed)
    m = Mesh()
    ring_a, ring_b = [], []
    xa = -length * 0.5 + length * taper * rng.uniform(0.75, 1.1)
    xb = length * 0.5 - length * taper * rng.uniform(0.35, 0.7)
    for k in range(nside):
        ang = 2 * math.pi * (k + rng.uniform(-0.18, 0.18)) / nside
        ra = rad * rng.uniform(0.7, 1.15); rb = rad * rng.uniform(0.55, 1.0)
        ring_a.append((xa + rng.uniform(-6, 6), ra * math.cos(ang), ra * math.sin(ang) * 0.62))
        ring_b.append((xb + rng.uniform(-6, 6), rb * math.cos(ang), rb * math.sin(ang) * 0.62))
    tip_a = (-length * 0.5, rng.uniform(-3, 3), rng.uniform(-2, 2))
    tip_b = (length * 0.5, rng.uniform(-4, 4), rng.uniform(-2, 2))

    def uv2f(p):
        return (p[0] / (length * 0.5), 0.5)

    for k in range(nside):
        k2 = (k + 1) % nside
        m.facet(tip_a, ring_a[k2], ring_a[k], rng.random(), uv2f, 1.0, rng.random())
        m.facet(ring_a[k], ring_a[k2], ring_b[k2], rng.random(), uv2f, 1.0, rng.random())
        m.facet(ring_a[k], ring_b[k2], ring_b[k], rng.random(), uv2f, 1.0, rng.random())
        m.facet(tip_b, ring_b[k], ring_b[k2], rng.random(), uv2f, 1.0, rng.random())
    return m


# ════ 弾の頭 = 鋭い菱形の紡錘（+X = 進む向き・頭は短く尖る・尾は長く細る・断面は横に広い菱形 = 後ろから見ても菱形）════
def bolt_spindle():
    m = Mesh()
    ring = [(6.0, 9.0, 0.0), (6.0, 0.0, 5.0), (6.0, -9.0, 0.0), (6.0, 0.0, -5.0)]
    nose, tail = (34.0, 0.0, 0.0), (-66.0, 0.0, 0.0)

    def uv2f(pt):
        return (pt[0] / 50.0, 0.5)

    rn = [0.15, 0.85, 0.35, 0.65]
    for k in range(4):
        k2 = (k + 1) % 4
        m.facet(tail, ring[k2], ring[k], rn[k], uv2f, 1.0, rn[k2])
        m.facet(nose, ring[k], ring[k2], rn[k2], uv2f, 1.0, rn[k])
    return m


# ════ 帯（細かく割った 1 枚の帯・X = 長さ 0〜100・Y = 幅 ±50）。材がカメラへ向け、波打たせる ════
def ribbon(nseg=32, cross=False):
    m = Mesh()
    planes = [(0.0, 1.0, 0.0)] + ([(0.0, 0.0, 1.0)] if cross else [])
    for pi, ax in enumerate(planes):
        rows = []
        for i in range(nseg + 1):
            u = i / nseg
            x = 100.0 * u
            nrm = (0.0, 0.0, 1.0) if pi == 0 else (0.0, 1.0, 0.0)
            a = m.vert((x, -50.0 * ax[1], -50.0 * ax[2]), nrm, (u, 0.0), (float(pi), 0.0))
            b = m.vert((x, 50.0 * ax[1], 50.0 * ax[2]), nrm, (u, 1.0), (float(pi), 0.0))
            rows.append((a, b))
        for i in range(nseg):
            a, b = rows[i]; c, d = rows[i + 1]
            m.tri(a, c, b); m.tri(b, c, d)
    return m


# ════ 筒（半径 100・高さ 100・上下は開く）= 光の柱・区画の縁の幕。UV0 = (周り 0〜1, 高さ 0〜1) ════
def tube(nseg=48, nh=6, r_top=1.0):
    m = Mesh()
    rows = []
    for j in range(nh + 1):
        v = j / nh
        rr = 100.0 * (1.0 + (r_top - 1.0) * v)
        row = []
        for i in range(nseg + 1):
            u = i / nseg
            a = 2 * math.pi * u
            p = (rr * math.cos(a), rr * math.sin(a), 100.0 * v)
            row.append(m.vert(p, (math.cos(a), math.sin(a), 0.0), (u, v), (0.0, 0.0)))
        rows.append(row)
    for j in range(nh):
        for i in range(nseg):
            a, b, c, d = rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]
            m.tri(a, b, c); m.tri(a, c, d)
    return m


# ════ 輪（床に寝る帯・外の半径 100・内の半径 r_in × 100）。UV0 = (周り 0〜1, 内 0 → 外 1) ════
def ring(nseg=64, r_in=0.72, nr=3):
    m = Mesh()
    rows = []
    for j in range(nr + 1):
        v = j / nr
        rr = 100.0 * (r_in + (1.0 - r_in) * v)
        row = []
        for i in range(nseg + 1):
            u = i / nseg
            a = 2 * math.pi * u
            row.append(m.vert((rr * math.cos(a), rr * math.sin(a), 0.0), (0.0, 0.0, 1.0), (u, v), (0.0, 0.0)))
        rows.append(row)
    for j in range(nr):
        for i in range(nseg):
            a, b, c, d = rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]
            m.tri(a, b, c); m.tri(a, c, d)
    return m


# ════ 六角の天蓋（半球・半径 100）= 測地の球の双対（六角の目 + 少しの五角）。ディフェンダーの E ════
def _icosphere(level):
    t = (1.0 + math.sqrt(5.0)) / 2.0
    vs = [_n(p) for p in [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]]
    fs = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8),
          (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    for _ in range(level):
        cache = {}

        def mid(a, b):
            k = (min(a, b), max(a, b))
            if k not in cache:
                cache[k] = len(vs)
                vs.append(_n(((vs[a][0] + vs[b][0]) / 2, (vs[a][1] + vs[b][1]) / 2, (vs[a][2] + vs[b][2]) / 2)))
            return cache[k]

        nf = []
        for a, b, c in fs:
            ab, bc, ca = mid(a, b), mid(b, c), mid(c, a)
            nf += [(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)]
        fs = nf
    return vs, fs


def hex_dome(level=3, z_min=0.04, seed=3, inset=0.86):
    rng = random.Random(seed)
    vs, fs = _icosphere(level)
    # 傾ける（真上に五角の目を置かない）
    ca, sa = math.cos(0.5536), math.sin(0.5536)
    vs = [(v[0], v[1] * ca - v[2] * sa, v[1] * sa + v[2] * ca) for v in vs]
    cen = [_n(((vs[a][0] + vs[b][0] + vs[c][0]) / 3, (vs[a][1] + vs[b][1] + vs[c][1]) / 3, (vs[a][2] + vs[b][2] + vs[c][2]) / 3)) for a, b, c in fs]
    around = {}
    for fi, f in enumerate(fs):
        for v in f:
            around.setdefault(v, []).append(fi)
    m = Mesh()
    ncell = 0
    for vi, flist in around.items():
        C = vs[vi]
        if C[2] < z_min:
            continue
        # 目の頂点（周りの面の中心）を C の周りの角度の順に並べる
        ref = _n(_cross(C, (0.0, 0.0, 1.0) if abs(C[2]) < 0.95 else (1.0, 0.0, 0.0)))
        ref2 = _cross(C, ref)
        pts = sorted([cen[fi] for fi in flist], key=lambda p: math.atan2(p[0] * ref2[0] + p[1] * ref2[1] + p[2] * ref2[2], p[0] * ref[0] + p[1] * ref[1] + p[2] * ref[2]))
        rnd = rng.random(); rnd2 = rng.random()
        Cp = (C[0] * 100.0, C[1] * 100.0, C[2] * 100.0)
        order = 1.0 - C[2]    # 天辺から裾へ
        cen_xy = (Cp[0], Cp[1]); cen_z = (Cp[2], order)
        uv1 = (math.atan2(C[1], C[0]) / math.pi, C[2])
        ic = m.vert(Cp, C, (0.0, rnd), uv1, cen_xy, cen_z, (rnd2, 0, 0, 1))
        io, ii = [], []
        for p in pts:
            po = (p[0] * 100.0, p[1] * 100.0, max(p[2], 0.0) * 100.0)
            pi_ = tuple(Cp[k] + (po[k] - Cp[k]) * inset for k in range(3))
            io.append(m.vert(po, C, (1.0, rnd), uv1, cen_xy, cen_z, (rnd2, 0, 0, 1)))
            ii.append(m.vert(pi_, C, (0.0, rnd), uv1, cen_xy, cen_z, (rnd2, 0, 0, 1)))
        n = len(pts)
        for k in range(n):
            k2 = (k + 1) % n
            m.tri(ic, ii[k], ii[k2]); m.tri(ii[k], io[k], io[k2]); m.tri(ii[k], io[k2], ii[k2])
        ncell += 1
    return m, dict(cells=ncell)


# ════ なめらかな半球（半径 100・床 z = 0 〜 頂 z = 100）。UV0 = (周り 0〜1, 高さ 0 → 1)・UV1 = 立体射影（角を保つ = 目の形が歪まない・縁で半径 1）════
#   段 2（docs/78 §5z-15）: 防弾ドームの目は材が描く（メッシュの目で描かない）
def dome_smooth(nring=20, nseg=72):
    m = Mesh()
    rows = []
    for j in range(nring + 1):
        e = (math.pi / 2) * j / nring
        cz = math.sin(e); cr = math.cos(e)
        row = []
        for i in range(nseg + 1):
            a = 2 * math.pi * i / nseg
            d = (cr * math.cos(a), cr * math.sin(a), cz)
            row.append(m.vert((100.0 * d[0], 100.0 * d[1], 100.0 * d[2]), d, (i / nseg, cz), (d[0] / (1.0 + cz), d[1] / (1.0 + cz))))
        rows.append(row)
    for j in range(nring):
        for i in range(nseg):
            a, b, c, d = rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]
            m.tri(a, b, c); m.tri(a, c, d)
    return m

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
       頂点の色 RGB = 三角形の重心の座標（頂点で 1・向かいの辺で 0）= 材が面の縁の白い線を描く。四角を割った対角線は、向かいの頂点の成分を 3 頂点とも 1 にして出さない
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

        def face(pts, hide=None):
            A, B, C = pts[0][0], pts[1][0], pts[2][0]
            nrm = _n(_cross(_sub(B, A), _sub(C, A)))
            cen = ((A[0] + B[0] + C[0]) / 3 - u * 100.0, (A[1] + B[1] + C[1]) / 3 - v * 100.0)
            if nrm[0] * cen[0] + nrm[1] * cen[1] < 0:   # 外向きにそろえる
                nrm = (-nrm[0], -nrm[1], -nrm[2]); pts = [pts[0], pts[2], pts[1]]
            fr = rng.random()
            hi = pts.index(hide) if hide is not None else -1   # 対角線の向かいの頂点
            ids = []
            for i, (p, w) in enumerate(pts):
                col = [1.0 if (j == i or j == hi) else 0.0 for j in range(3)] + [1.0]
                ids.append(m.vert(p, nrm, (w[2] / hh, rs), (w[0], w[1]), (w[2], te), (frac, fr), tuple(col)))
            m.tri(ids[0], ids[1], ids[2])

        for k in range(n):
            b0, b1 = at(k, 0.0, br), at(k + 1, 0.0, br)
            s0, s1 = at(k, ysh, br * 0.80), at(k + 1, ysh, br * 0.80)
            face([b0, b1, s1], hide=b1); face([b0, s1, s0], hide=s0); face([s0, s1, apex])
    return m


def ice_spikes2(seed=11):
    """氷の杭の束 v2（RI1 段 1b・1 つの網・描画 1 回）= コアの結晶の作りを移した物（tools/look/beta/ri1/RESEARCH_core_crystal.md）:
       六角の柱 + 尖った先・半径は辺ごとに不揃い・先端は軸からずらす / 束 = 大 1 + 中 2 + 小 3 を根元で寄せる（外へ開く・外ほど大きく傾く）+ 小の単独。
       数 = 束 13（大 13・中 26）+ 小 59 = 98 本（設計 §8.7 の上限 = 大 40 + 小 80）。🔴 第 2 ラウンド（批評 r1 = 細い鉛筆に見えた）: 太さ 約 2 倍（大 36〜52 cm・中 22〜32・小 12〜20）・
       高さ = 大 2.0〜2.8 m・中 1.1〜1.7 m・小 0.45〜0.95 m（段 1 の 3.2 m より低い）・出る時刻 = 中心 0.44 秒 → 縁 1.15 秒。
       終わりに砕ける = 1 本を高さで 2〜4 片に分け（切り口は斜め = 欠片が尖る・蓋つき）、材の押し出しが片ごとに外へ飛ばして回す。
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
        if d < 3.0 or d > rf * 0.87:
            continue
        u, v = d * math.cos(a), d * math.sin(a)
        if any(math.hypot(u - b[0], v - b[1]) < 3.2 for b in cl):
            continue
        if d < 6.0 and sum(1 for b in cl if math.hypot(b[0], b[1]) < 6.0) >= 2:
            continue
        cl.append((u, v))
    spikes = []   # (u, v, 長さ cm, 半径 cm, 傾き rad, 傾く向き rad, 段 0 大 1 中 2 小, 時刻のずれ)
    for (u, v) in cl:
        d = math.hypot(u, v); th = math.atan2(v, u)
        sc = 0.72 if d < 6.0 else 1.0
        rb = rng.uniform(36, 52) * sc
        spikes.append((u, v, rng.uniform(200, 280) * sc, rb, math.radians(rng.uniform(4, 12)), th + rng.uniform(-0.6, 0.6), 0, 0.0))
        a0 = rng.uniform(0, 2 * math.pi)
        for k in range(2):
            a = a0 + math.pi * k + rng.uniform(-0.5, 0.5); rm = rng.uniform(22, 32) * sc
            r = (rb * 0.75 + rm * 0.6) / 100.0   # 大の根元に食い込む（束）
            spikes.append((u + r * math.cos(a), v + r * math.sin(a), rng.uniform(110, 170) * sc, rm, math.radians(rng.uniform(16, 30)), a + rng.uniform(-0.3, 0.3), 1, 0.05))
        for k in range(3):
            a = a0 + 2.09 * k + rng.uniform(-0.6, 0.6); rm = rng.uniform(12, 20) * sc
            r = (rb * 1.05 + rm) / 100.0 + rng.uniform(0.0, 0.18)
            spikes.append((u + r * math.cos(a), v + r * math.sin(a), rng.uniform(45, 95) * sc, rm, math.radians(rng.uniform(28, 46)), a + rng.uniform(-0.3, 0.3), 2, 0.10))
    lone = 0
    while lone < 20 and tries < 12000:
        tries += 1
        a = rng.uniform(0, 2 * math.pi)
        d = 14.0 * math.sqrt(rng.uniform(0.03, 0.84))
        if d < 2.2 or d > 14.0 * ice_lump(a) * 0.92:
            continue
        u, v = d * math.cos(a), d * math.sin(a)
        if any(math.hypot(u - b[0], v - b[1]) < 1.6 for b in cl):
            continue
        spikes.append((u, v, rng.uniform(45, 90), rng.uniform(12, 20), math.radians(rng.uniform(8, 36)), rng.uniform(0, 2 * math.pi), 2, 0.06))
        lone += 1
    _ice_spike_geo(m, spikes, rng, lambda frac, dte, r: 0.34 + frac * 0.70 + dte + r.uniform(0, 0.03))
    return m


def _ice_spike_geo(m, spikes, rng, te_fn, rec=None):
    """杭 1 本ずつの面を作る（ice_spikes2・ice_spikes3 の共通 = 六角の柱・斜めの切り口・蓋・先端）。te_fn(縁までの割合, 段のずれ, rng) = 突き出す時刻 秒
       rec = 控えの口（RI1 段 2）: list を渡すと杭 1 本ずつの数（根元・軸・背・肩・太さ・先細り・te・頂点の範囲）を足す。乱数は引かない = 網は変わらない（x2_stake_table.py が確かめる）"""
    n = 6
    for (u, v, hh, br, tilt, tdir, tier, dte) in spikes:
        d = math.hypot(u, v); th = math.atan2(v, u)
        frac = min(d / (14.0 * ice_lump(th)), 1.0)
        te = te_fn(frac, dte, rng)
        rs = rng.random()
        ax = _n((math.sin(tilt) * math.cos(tdir), math.sin(tilt) * math.sin(tdir), math.cos(tilt)))
        ref = (0.0, 0.0, 1.0) if abs(ax[2]) < 0.9 else (1.0, 0.0, 0.0)
        e1 = _n(_cross(ax, ref)); e2 = _cross(ax, e1)
        rot = rng.uniform(0, 2 * math.pi / n)
        rad = [1.0 + 0.24 * rng.uniform(-1.0, 1.0) for _ in range(n)]
        ang = [rot + 2 * math.pi * (k + rng.uniform(-0.12, 0.12)) / n for k in range(n)]
        taper = rng.uniform(0.08, 0.32)
        tip = max(rng.uniform(0.24, 0.42), min(0.6, 2.2 * br * (1.0 - taper) / hh))
        ysh = hh * (1.0 - tip)                                   # 肩（先細りの始まり）までの長さ（軸に沿って）
        v_start = len(m.v) // STRIDE
        if tier == 0:
            cuts = [0.0, ysh * rng.uniform(0.28, 0.36), ysh * rng.uniform(0.60, 0.70), ysh]
        elif tier == 1:
            cuts = [0.0, ysh * rng.uniform(0.42, 0.55), ysh]
        else:
            cuts = [0.0, ysh]
        # 切り口の傾き（根元と肩は平ら・間の切り口は斜め = 砕けた片の端が尖る）
        slope = [0.0] + [rng.uniform(0.45, 0.95) * rng.choice((-1.0, 1.0)) for _ in range(len(cuts) - 2)] + [0.0]
        sph = [rng.uniform(0, 2 * math.pi) for _ in cuts]
        off1, off2 = rng.uniform(-0.30, 0.30) * br, rng.uniform(-0.30, 0.30) * br
        B = (u * 100.0, v * 100.0, 0.0)

        def cut_y(k, j):
            return cuts[j] + slope[j] * br * rad[k % n] * math.cos(ang[k % n] - sph[j])

        def cut_pt(k, j):
            """切り口 j の輪の k 番目の頂点 = (根元の中心からの矢, 軸に沿った長さ cm)"""
            y = cut_y(k, j)
            rr = br * rad[k % n] * (1.0 - taper * (min(max(y, 0.0), ysh) / max(ysh, 1e-6)))
            c, sn = math.cos(ang[k % n]), math.sin(ang[k % n])
            return tuple(ax[i] * y + rr * (c * e1[i] + sn * e2[i]) for i in range(3)), y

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
            hs = (cuts[sgi] + cuts[sgi + 1]) * 0.5; sr = rng.random()
            cen = tuple(ax[i] * hs for i in range(3))
            for k in range(n):
                (a0_, ya0), (a1_, ya1) = cut_pt(k, sgi), cut_pt(k + 1, sgi)
                (b0_, yb0), (b1_, yb1) = cut_pt(k, sgi + 1), cut_pt(k + 1, sgi + 1)
                tri((a0_, a1_, b1_), (ya0 / ysh, ya1 / ysh, yb1 / ysh), hs, sr, (0.0, 1.0, 1.0), cen)
                tri((a0_, b1_, b0_), (ya0 / ysh, yb1 / ysh, yb0 / ysh), hs, sr, (0.0, 1.0, 0.0), cen)
            # 切り口の蓋（砕けた時に中が空に見えない）: 上の面（最後の片は先端が塞ぐ）と下の面（根元は床の下 = 要らない）
            c0, c1 = tuple(ax[i] * cuts[sgi] for i in range(3)), tuple(ax[i] * cuts[sgi + 1] for i in range(3))
            h0, h1 = cuts[sgi] / ysh, cuts[sgi + 1] / ysh
            for k in range(n):
                if sgi > 0:
                    tri((c0, cut_pt(k + 1, sgi)[0], cut_pt(k, sgi)[0]), (h0, h0, h0), hs, sr, (0.5, 0.5, 0.5), cen)
                if sgi < nseg - 1:
                    tri((c1, cut_pt(k, sgi + 1)[0], cut_pt(k + 1, sgi + 1)[0]), (h1, h1, h1), hs, sr, (0.5, 0.5, 0.5), cen)
        # 先端の片（肩 → 先）: 高さの段 = 1（肩）→ 2（先）。面の幅の座標 = 肩で 0 と 1・先で 0.5
        hs = ysh + (hh - ysh) * 0.4; sr = rng.random()
        cen = tuple(ax[i] * hs for i in range(3))
        csh = tuple(ax[i] * ysh for i in range(3))
        for k in range(n):
            tri((cut_pt(k, nseg)[0], cut_pt(k + 1, nseg)[0], apex), (1.0, 1.0, 2.0), hs, sr, (0.0, 1.0, 0.5), cen)
            tri((csh, cut_pt(k + 1, nseg)[0], cut_pt(k, nseg)[0]), (1.0, 1.0, 1.0), hs, sr, (0.5, 0.5, 0.5), cen)
        if rec is not None:
            rec.append(dict(u=u, v=v, ax=ax, hh=hh, ysh=ysh, br=br, rm=sum(rad) / n, rmx=max(rad), taper=taper, te=te, tier=tier,
                            apex=apex, v0=v_start, v1=len(m.v) // STRIDE))
    return m

def ice_spike_clusters(rng):
    """杭の束の中心（m）= ice_spikes3 の置き方。床のシャーベットの寄り（IceDisc2・IceGrains）も同じ所を読む"""
    cl = []
    for (nb, r0, r1, a_off, jit) in ((4, 4.2, 5.6, 0.60, 0.32), (6, 7.2, 8.8, 0.25, 0.24), (8, 10.4, 11.9, 0.0, 0.18)):
        for k in range(nb):
            a = a_off + 2 * math.pi * k / nb + rng.uniform(-jit, jit)
            d = min(rng.uniform(r0, r1), 14.0 * ice_lump(a) * 0.87)
            cl.append((d * math.cos(a), d * math.sin(a)))
    return cl


def ice_disc2(nseg=120, nring=16, rad=1.18, seed=23):
    """シャーベットの床の円盤: ice_disc と同じ UV（半径 1 = 区画の半径）+ 頂点の色 R = 砕けた粒の寄り（杭の束のまわり 0.5〜1.9 m・半径 14 m で焼く）"""
    cl = ice_spike_clusters(random.Random(seed))
    m = Mesh()

    def dens(x, y):
        k = 0.0
        for (cx, cy) in cl:
            d = math.hypot(x * 14.0 - cx, y * 14.0 - cy)
            k = max(k, 1.0 - min(max((d - 0.5) / 1.5, 0.0), 1.0))
        return k

    def vt(x, y):
        return m.vert((100.0 * x, 100.0 * y, 0.0), (0.0, 0.0, 1.0), (x, y), col=(dens(x, y), 0.0, 0.0, 1.0))
    c = vt(0.0, 0.0)
    rows = []
    for j in range(1, nring + 1):
        r = rad * j / nring
        rows.append([vt(r * math.cos(2 * math.pi * i / nseg), r * math.sin(2 * math.pi * i / nseg)) for i in range(nseg)])
    for i in range(nseg):
        m.tri(c, rows[0][i], rows[0][(i + 1) % nseg])
    for j in range(nring - 1):
        for i in range(nseg):
            a, b = rows[j][i], rows[j][(i + 1) % nseg]
            d, e = rows[j + 1][i], rows[j + 1][(i + 1) % nseg]
            m.tri(a, d, e); m.tri(a, e, b)
    return m


def ice_spikes3(seed=23, rec=None):
    """氷の杭の束 v3（RI1 段 1c・docs/96 §6.11 = Ric の実走の判定）: 中心（ディフェンダー）の周りの全方位に、角度で均して置く（輪 3 本 = 内 4・中 6・外 8 束）+ 小 18 本。
       背 = 大 3.0〜4.2 m・中 1.65〜2.55 m・小 0.6〜1.25 m（段 1b の 約 1.5 倍）。中心から 3 m は空ける（自機の居る所）。
       突き出す時刻（UV1.y）= 1.15 秒 + 縁までの割合 × 0.30 + 段のずれ（中 0.04・小 0.08）。その前の予告（少しだけ出て止まる）は材 IceSpike3 が同じ時刻から決める。
       頂点の形は ice_spikes2 と同じ（_ice_spike_geo）"""
    rng = random.Random(seed)
    m = Mesh()
    cl = ice_spike_clusters(rng)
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
    _ice_spike_geo(m, spikes, rng, lambda frac, dte, r: 1.15 + frac * 0.30 + dte + r.uniform(0, 0.03), rec)
    return m


# ════ RI1 段 1d（docs/96 §6.13）: 砕けた氷のかけら = シャーベットの粒（1 つの網・描画 1 回・半径 14 m で焼く）════
def ice_grains(seed=61, heaps=30, loose=700, floaters=60, edge=190):
    """床から少し盛り上がる小さな氷のかけら。山（こんもり寄った所）+ 散らばり + 宙に浮く小さなかけら。
       UV0 = かけらの根元の中心 x・y cm / UV1 = (かけらごとの乱数, 面ごとの乱数) / UV2 = (高さの割合 0 根元〜1 頂, 浮く高さ cm〔0 = 床の物〕) / UV3 = (根元の中心の z cm, 大きさ cm)
       頂点の色 RGB = 三角形の重心の座標（頂点 1・向かいの辺 0）= 材が面の縁の細い線を描く / A = 1"""
    rng = random.Random(seed)
    m = Mesh()

    def tri(A, B, C, cen, rs, cz, size, zlo, zhi, flo):
        nrm = _n(_cross(_sub(C, A), _sub(B, A)))
        rf = rng.random()
        for k, P in enumerate((A, B, C)):
            hf = (P[2] - zlo) / max(zhi - zlo, 1e-3)
            i = m.vert(P, nrm, (cen[0], cen[1]), (rs, rf), (hf, flo), (cz, size), (1.0 if k == 0 else 0.0, 1.0 if k == 1 else 0.0, 1.0 if k == 2 else 0.0, 1.0))
        m.tri(i - 2, i, i - 1)

    def face(poly, inside, cen, rs, cz, size, zlo, zhi, flo):
        """凸の面を扇に割る（inside = 体の中の点 = 面を外向きにそろえる）"""
        nrm = _cross(_sub(poly[2], poly[0]), _sub(poly[1], poly[0]))
        d = _sub(poly[0], inside)
        if nrm[0] * d[0] + nrm[1] * d[1] + nrm[2] * d[2] < 0:
            poly = poly[::-1]
        for k in range(1, len(poly) - 1):
            tri(poly[0], poly[k], poly[k + 1], cen, rs, cz, size, zlo, zhi, flo)

    def crumb(x, y, z0, r, h, flo=0.0):
        """とがった塊: 3〜4 角の根元 + ずれた頂"""
        n = 3 if rng.random() < 0.45 else 4
        a0 = rng.uniform(0, 2 * math.pi); sq = rng.uniform(0.55, 1.0); ro = rng.uniform(0, math.pi)
        ring = []
        for k in range(n):
            a = a0 + 2 * math.pi * (k + rng.uniform(-0.25, 0.25)) / n; rr = r * rng.uniform(0.7, 1.1)
            u, v = rr * math.cos(a), rr * sq * math.sin(a)
            ring.append((x + u * math.cos(ro) - v * math.sin(ro), y + u * math.sin(ro) + v * math.cos(ro), z0))
        la = rng.uniform(0, 2 * math.pi); lo = r * rng.uniform(0.1, 0.75)
        top = (x + lo * math.cos(la), y + lo * math.sin(la), z0 + h)
        ins = (x, y, z0 + h * 0.3); rs = rng.random()
        for k in range(n):
            face([ring[k], ring[(k + 1) % n], top], ins, (x, y), rs, z0, r, z0, z0 + h, flo)
        if flo > 0:                                   # 浮く物 = 下も閉じる
            low = (x - lo * 0.5, y + lo * 0.3, z0 - h * 0.55)
            for k in range(n):
                face([ring[k], ring[(k + 1) % n], low], ins, (x, y), rs, z0, r, z0 - h * 0.55, z0 + h, flo)

    def chunk(x, y, z0, r, h):
        """つぶて（角ばった塊）: 4 角の根元 + 背の稜（2 点）= 両側の四角 2 枚 + 両端の三角 2 枚"""
        ro = rng.uniform(0, math.pi); co, so = math.cos(ro), math.sin(ro); w = r * rng.uniform(0.55, 0.85)

        def q(u, v, z):
            return (x + u * co - v * so, y + u * so + v * co, z)
        j = lambda: rng.uniform(0.78, 1.15)
        a, b, c, d = q(-r * j(), -w * j(), z0), q(r * j(), -w * j(), z0), q(r * j(), w * j(), z0), q(-r * j(), w * j(), z0)
        o = w * rng.uniform(-0.45, 0.45)
        e, f = q(-r * rng.uniform(0.25, 0.75), o + w * rng.uniform(-0.2, 0.2), z0 + h * rng.uniform(0.75, 1.0)), q(r * rng.uniform(0.25, 0.75), o + w * rng.uniform(-0.2, 0.2), z0 + h)
        ins = (x, y, z0 + h * 0.25); rs = rng.random(); cen = (x, y)
        for poly in ([a, b, f, e], [c, d, e, f], [b, c, f], [d, a, e]):
            face(poly, ins, cen, rs, z0, r, z0, z0 + h, 0.0)

    def slab(x, y, z0, r, tilt, th):
        """割れた薄い板のかけら: 傾いた多角形の上の面 + 起き上がった側の縁"""
        n = rng.choice((3, 4, 4, 5)); a0 = rng.uniform(0, 2 * math.pi); ro = rng.uniform(0, 2 * math.pi); sq = rng.uniform(0.5, 0.9)
        st, ct = math.sin(tilt), math.cos(tilt)
        top, bot = [], []
        for k in range(n):
            a = a0 + 2 * math.pi * (k + rng.uniform(-0.22, 0.22)) / n; rr = r * rng.uniform(0.75, 1.1)
            u, v = rr * math.cos(a), rr * sq * math.sin(a)
            up = u * st; uu = u * ct
            px = x + uu * math.cos(ro) - v * math.sin(ro); py = y + uu * math.sin(ro) + v * math.cos(ro)
            zt = z0 + r * st * 0.55 + up + th
            top.append((px, py, max(zt, z0 + th * 0.6))); bot.append((px + st * th * math.cos(ro), py + st * th * math.sin(ro), max(zt - th, z0 - 2.0)))
        zhi = max(q[2] for q in top); ins = (x, y, z0 + r * st * 0.5); rs = rng.random()
        face(top, (x, y, z0 - 60.0), (x, y), rs, z0, r, z0, zhi, 0.0)
        for k in range(n):
            a, b = top[k], top[(k + 1) % n]; c, d = bot[(k + 1) % n], bot[k]
            if max(a[2], b[2]) > z0 + th * 1.3:          # 床に寝た側の縁は描かない
                face([a, b, c, d], ins, (x, y), rs, z0, r, z0, zhi, 0.0)

    def put(x, y, z0, r):
        q = rng.random()
        if q < 0.52:
            chunk(x, y, z0, r, r * rng.uniform(0.55, 1.15))
        elif q < 0.70:
            crumb(x, y, z0, r, r * rng.uniform(0.45, 1.0))
        else:
            slab(x, y, z0, r * 1.25, math.radians(rng.uniform(8, 40)), rng.uniform(2.0, 4.5))

    # 山 = 杭の束のまわり（杭が床の氷を割って出た所 = 砕けて寄る）+ 所々
    cl = []
    for (cx, cy) in ice_spike_clusters(random.Random(23)):
        for k in range(2):
            a = rng.uniform(0, 2 * math.pi); d = rng.uniform(0.55, 1.35)
            x, y = cx + d * math.cos(a), cy + d * math.sin(a)
            if math.hypot(x, y) < 14.0 * ice_lump(math.atan2(y, x)) * 0.94:
                cl.append((x, y, rng.uniform(0.45, 0.85)))
    heaps += len(cl)
    tries = 0
    while len(cl) < heaps and tries < 5000:
        tries += 1
        a = rng.uniform(0, 2 * math.pi); d = 14.0 * math.sqrt(rng.uniform(0.04, 0.94))
        if d > 14.0 * ice_lump(a) * 0.93 or d < 2.6:
            continue
        x, y = d * math.cos(a), d * math.sin(a)
        if any(math.hypot(x - c[0], y - c[1]) < 1.05 for c in cl):
            continue
        cl.append((x, y, rng.uniform(0.45, 1.15)))
    for (x, y, R) in cl:
        n = int(5 + 11 * R)
        hh = 24.0 * R                                  # 山の高さ cm
        for k in range(n):
            a = rng.uniform(0, 2 * math.pi); q = rng.uniform(0, 1) ** 0.75; d = R * q
            z = hh * max(0.0, 1.0 - q) ** 1.2 * rng.uniform(0.3, 1.0)
            r = (9.5 + 17.0 * (1.0 - q) * rng.uniform(0.3, 1.0)) * rng.uniform(0.7, 1.2)
            put((x + d * math.cos(a)) * 100.0, (y + d * math.sin(a)) * 100.0, z, r)
    k = 0; tries = 0
    while k < loose and tries < 9000:
        tries += 1
        a = rng.uniform(0, 2 * math.pi); d = 14.0 * math.sqrt(rng.uniform(0.01, 1.0))
        if d > 14.0 * ice_lump(a) * 0.985:
            continue
        r = rng.uniform(4.0, 7.5) if d < 2.4 else 4.5 + 9.5 * rng.uniform(0, 1) ** 2.0
        put(d * math.cos(a) * 100.0, d * math.sin(a) * 100.0, 0.0, r)
        k += 1
    # 端 = かけらがまばらに寄って、床の端からこぼれる（🔴 Ric 2026-12-21 05:10: 縁の輪の線は無し = 端は粒とかけらの広がりで見せる。寄りは乱れ = 輪に並べない）
    k = 0
    while k < edge:
        a0 = rng.uniform(0, 2 * math.pi); nb = rng.randint(3, 9)
        for _ in range(nb):
            a = a0 + rng.gauss(0.0, 0.055); d = 14.0 * ice_lump(a) * (0.965 + rng.gauss(0.0, 0.028))
            if d > 14.0 * ice_lump(a) * 1.035:
                continue
            put(d * math.cos(a) * 100.0, d * math.sin(a) * 100.0, 0.0, 4.5 + 10.5 * rng.uniform(0, 1) ** 1.8)
            k += 1
    k = 0
    while k < floaters:
        a = rng.uniform(0, 2 * math.pi); d = 14.0 * math.sqrt(rng.uniform(0.05, 0.90))
        if d > 14.0 * ice_lump(a) * 0.94 or d < 2.8:
            continue
        r = rng.uniform(3.0, 7.0)
        crumb(d * math.cos(a) * 100.0, d * math.sin(a) * 100.0, 0.0, r, r * rng.uniform(1.0, 2.0), flo=rng.uniform(28.0, 150.0))
        k += 1
    return m


def jelly_cap3(nlon=10):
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



def od_bands(nband=9, nseg=44, nv=6, nlayer=3, nember=54):
    """オーバードライブの金のオーラ（RI1 段 2b・docs/96 §6.15 = 機体のまわりを帯がうねって回る厚みのある光の塊・尖った先が外へ伸びる）。
       形は材 OdAura の押し出しが毎フレーム決める（この網は升目だけ）= 1 つの描く命令で全部。
       帯: UV0 = (帯の長さ 0 尾〜1 先, 幅 0〜1) / UV1 = (帯の番号 ÷ 本数, 乱数) / UV2 = (0, 層 -1〜1 = 厚みの向き) / UV3 = (0, 0)
       火の粉: UV0 = (長さ 0〜1, 幅 0〜1) / UV1 = (番号 ÷ 数, 乱数) / UV2 = (1, 乱数 2) / UV3 = (乱数 3, 乱数 4)
       位置 = 外形の箱（見え隠れの判定）のための仮の姿 = 半径 260 cm・高さ -70〜+260 cm の円柱の上"""
    rng = random.Random(97)
    m = Mesh()
    for b in range(nband):
        rnd = rng.random()
        a0 = 2 * math.pi * b / nband
        for k in range(nlayer):
            lay = 0.0 if nlayer == 1 else -1.0 + 2.0 * k / (nlayer - 1)
            rows = []
            for i in range(nseg + 1):
                s = i / nseg
                a = a0 + 3.4 * s
                row = []
                for j in range(nv + 1):
                    v = j / nv
                    pos = (260.0 * math.cos(a), 260.0 * math.sin(a), -70.0 + 330.0 * (0.8 * s + 0.2 * v))
                    row.append(m.vert(pos, (math.cos(a), math.sin(a), 0.0), (s, v), (b / nband, rnd), (0.0, lay), (0.0, 0.0)))
                rows.append(row)
            for i in range(nseg):
                for j in range(nv):
                    a, b2, c, d = rows[i][j], rows[i + 1][j], rows[i + 1][j + 1], rows[i][j + 1]
                    m.tri(a, b2, c); m.tri(a, c, d)
    for e in range(nember):
        r1, r2, r3, r4 = rng.random(), rng.random(), rng.random(), rng.random()
        a = 2 * math.pi * r1
        ids = []
        for (s, v) in ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)):
            ids.append(m.vert((200.0 * math.cos(a), 200.0 * math.sin(a), 200.0 * r2), (0.0, 0.0, 1.0), (s, v), (e / nember, r1), (1.0, r2), (r3, r4)))
        m.tri(ids[0], ids[1], ids[2]); m.tri(ids[0], ids[2], ids[3])
    return m


def build_all():
    """名前 → Mesh。名前は資産の名前（SM_X2_<名前>）"""
    out = {}
    sh, info = hex_shield()
    out["HexShield"] = sh
    out["HexShell"] = hex_shell()
    out["HexPlate"] = hex_plate()
    for i, nd in enumerate(crystal_wall()):
        out["Wall_%d" % i] = nd
    for i, nd in enumerate(crystal_wall3()):
        out["WallN_%d" % i] = nd        # RI1 段 1d: 壁の新しい形（xgear.CC5t のビット 128）
    for i in range(4):
        out["Crystal_%d" % i] = crystal_shard(101 + i * 7, nside=(5 if i % 2 == 0 else 4), rad=(15.0 if i < 2 else 22.0), taper=(0.42 if i < 2 else 0.30))
    # 弾の矢じり（X = 進む向き・先が尖り、後ろが短く切れた結晶）: 細い（パルス砲・ニードル・ダート）と太い（重砲）
    out["Bolt_0"] = crystal_shard(301, nside=4, length=100.0, rad=9.0, taper=0.46)
    out["Bolt_2"] = bolt_spindle()
    out["Bolt_1"] = crystal_shard(307, nside=6, length=100.0, rad=17.0, taper=0.40)
    out["Ribbon"] = ribbon(32, False)
    out["RibbonX"] = ribbon(24, True)
    out["Tube"] = tube(48, 6, 1.0)
    out["Cone"] = tube(48, 6, 0.55)
    out["Ring"] = ring(64, 0.72, 3)
    out["RingThin"] = ring(64, 0.93, 2)
    out["Disc"] = ring(64, 0.10, 8)
    out["RingMid"] = ring(64, 0.88, 2)   # 区画の縁の帯（半径の 12%）: 0.72 の帯は足元で床を 1 色に覆った
    dm, info2 = hex_dome()
    out["HexDome"] = dm
    out["DomeS"] = dome_smooth()   # 段 2: 防弾ドーム（目は材）
    # RI1 段 1（X3）: スローフィールドの氷の床と杭・回復の弾のクラゲの傘
    out["IceDisc"] = ice_disc()
    out["IceSpikes"] = ice_spikes()
    out["IceSpikes2"] = ice_spikes2()   # RI1 段 1b: 杭の作り直し（コアの結晶の作り・大小の群れ・砕ける片）。段 1 の IceSpikes は口 xgear.CCRiDemoOld で並べるために残す
    out["JellyCap"] = jelly_cap()
    out["IceSpikes3"] = ice_spikes3()   # RI1 段 1c: 杭 v3（全方位・背を高く・予告 → 飛び出し）
    out["IceDisc2"] = ice_disc2()       # RI1 段 1d: シャーベットの床の円盤（杭のまわりの寄りの地図つき）
    out["IceGrains"] = ice_grains()     # RI1 段 1d: シャーベットの粒（小さな氷のかけらの山・散らばり・浮くかけら）
    out["JellyCap3A"] = jelly_cap3(10)  # RI1 段 1c: 回復の弾の外の殻（三角に割った半球・緯線の印つき）
    out["JellyCap3B"] = jelly_cap3(6)   # RI1 段 1c: 内の殻（面の少ない多面・緯線の印つき）
    out["PolyCore"] = poly_core()       # RI1 段 1c: 回復の弾の芯の多面体
    out["OdBands"] = od_bands()         # RI1 段 2b: オーバードライブの金のオーラの帯と火の粉（形は材の押し出し）
    return out


if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding="utf-8")
    for k, m in build_all().items():
        lo, hi = m.bounds()
        print("%-12s 頂点 %5d・三角 %5d・境界 (%.0f, %.0f, %.0f)〜(%.0f, %.0f, %.0f)" % (k, len(m.v) // STRIDE, len(m.t) // 3, lo[0], lo[1], lo[2], hi[0], hi[1], hi[2]))
