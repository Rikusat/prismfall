from draw import *
P = {}
def reg(p): P[p.name] = p; return p

# ---- 小さな部品 ----
def skill(name, sel=False):
    p = Part(name, 100, 98, teamed=sel)
    pts = chamfer_rect(14.9, 13.9, 85.9, 86.9, 11.5)
    p.L(pts, w=2.6 if sel else LW, closed=True, c='team' if sel else 'w')
    p.M(pts, grow=1.3 if sel else 1.1)
    p.glow = sel
    return reg(p)
skill('skill_slot'); skill('skill_slot_selected', True)

def keycap(name, sel=False):
    p = Part(name, 100, 56, teamed=sel)
    pts = para(17.3, 15, 77.0, 42, 13.4)
    p.L(pts, w=2.4 if sel else 2.0, closed=True, c='team' if sel else 'w')
    p.M(pts, grow=1.2)
    p.glow = sel
    return reg(p)
keycap('keycap'); keycap('keycap_selected', True)

def item(name, kind='plain'):
    p = Part(name, 142, 149, teamed=(kind == 'sel'))
    x0, y0, x1, y1 = 19.4, 17.0, 128.4, 130.4
    c = 'team' if kind == 'sel' else 'w'; w = 2.6 if kind == 'sel' else LW
    r = NODE_R
    # 左上と右下を 45° で切る。右上と左下は節の丸
    outline = [(x0 + 25.5, y0), (x1, y0), (x1, y1 - 21.5), (x1 - 21.5, y1), (x0, y1), (x0, y0 + 25.5)]
    p.L([(x1 - r, y0), (x0 + 25.5, y0), (x0, y0 + 25.5), (x0, y1 - r)], w=w, c=c)
    p.L([(x0 + r, y1), (x1 - 21.5, y1), (x1, y1 - 21.5), (x1, y0 + r)], w=w, c=c)
    p.N(x1, y0, c=c, w=2.2 if kind == 'sel' else NODE_W); p.N(x0, y1, c=c, w=2.2 if kind == 'sel' else NODE_W)
    if kind == 'bought':
        p.L(chamfer_rect(89.0, 95.8, 113.6, 119.8, 3.0), w=1.6, closed=True, a=0.85)
        p.L([(94.0, 107.6), (100.6, 114.2), (112.0, 100.0)], w=3.2, cap='square')
    p.M(outline, grow=1.1)
    p.glow = (kind == 'sel')
    return reg(p)
item('item_slot'); item('item_slot_selected', 'sel'); item('item_slot_bought', 'bought')

def coremark(name, c, W=78):
    p = Part(name, W, 78, kind='mark')
    cx, cy = W / 2, 39.0
    def dia(h): return [(cx, cy - h), (cx + h, cy), (cx, cy + h), (cx - h, cy)]
    p.F(dia(27.0), c=EDGE, a=0.55)
    p.F(dia(21.1), c=EDGE, a=0.6)
    p.L(dia(21.1), w=2.8, closed=True, c=c)
    p.F(dia(5.8), c=c)
    p.glow = (c != 'w')
    return reg(p)
coremark('coremark_blue', 'blue'); coremark('coremark_neutral', 'w'); coremark('coremark_red', 'red', 77)

def ult():
    p = Part('ult_ring', 145, 149)
    cx, cy = 72.0, 73.8
    p.C(cx, cy, 59.8, w=2.0)
    n = 30; circ = 2 * math.pi * 50.7; per = circ / n
    p.C(cx, cy, 50.7, w=5.6, dash=[per * 0.6, per * 0.4], a0=-math.pi / 2 - (per * 0.3) / 50.7, a1=-math.pi / 2 - (per * 0.3) / 50.7 + 2 * math.pi)
    p.C(cx, cy, 42.0, w=1.0, a=0.25)
    p.MC(cx, cy, 60.9)
    return reg(p)
ult()

def bars():
    p = Part('bar_track', 276, 45)
    pts = [(24.6, 14.0), (260.5, 14.0), (243.5, 31.0), (24.6, 31.0), (16.1, 22.5)]
    p.L(pts, w=2.0, closed=True); p.M(pts, grow=1.0); reg(p)
    for name, c, W, H, pts in [('bar_fill_blue', 'team', 233, 36, para(10.4, 10.0, 222.0, 25.8, 15.8)),
                               ('bar_fill_green', 'green', 240, 37, para(11.0, 10.5, 229.0, 26.8, 16.3))]:
        q = Part(name, W, H, kind='mark', teamed=(c == 'team'))
        q.F(pts, c=c, edge='edge', ew=1.2)
        q.L([pts[0], pts[1]], w=1.0, c='w', a=0.35)
        reg(q)
    g = Part('gather_segment', 71, 33, kind='mark')
    g.F([(12.2, 2.0), (69.8, 2.0), (59.6, 30.8), (2.0, 30.8)], c='w'); reg(g)
bars()

def lines():
    for name, W, H, pts in [('corner_tl', 90, 67, [(14.9, 48.5), (14.9, 30.7), (29.7, 15.9), (70.5, 15.9)]),
                            ('corner_tr', 88, 66, [(18.0, 15.4), (58.0, 15.4), (73.0, 30.4), (73.0, 48.5)]),
                            ('corner_bl', 89, 64, [(15.4, 17.0), (15.4, 34.2), (30.0, 48.8), (70.0, 48.8)]),
                            ('corner_br', 88, 65, [(72.8, 17.5), (72.8, 35.3), (58.2, 49.9), (18.0, 49.9)])]:
        p = Part(name, W, H, kind='line'); p.L(pts, w=3.6); reg(p)
    p = Part('node_line_short', 163, 36, kind='line'); p.N(18.4, 17.9, r=4.8, w=2.2); p.L([(23.4, 17.9), (147.8, 17.9)], w=1.6); reg(p)
    p = Part('node_line_long', 209, 37, kind='line'); p.N(18.4, 18.0, r=4.8, w=2.2); p.N(190.4, 18.0, r=4.8, w=2.2); p.L([(23.4, 18.0), (185.4, 18.0)], w=1.6); reg(p)
    p = Part('accent_segment', 109, 30, kind='line'); p.F([(21.6, 13.0), (91.8, 13.0), (87.2, 17.6), (17.0, 17.6)], c='w'); reg(p)
lines()

# ---- 左下: HP とシールドの板 ----
def player_panel():
    p = Part('player_panel', 464, 180, teamed=True)
    TB = 3.4   # 角の金具の太さ
    # 左上の金具 + 節
    p.N(121.5, 17.4)
    p.L([(116.9, 17.4), (43.0, 17.4), (16.0, 44.4), (16.0, 49.0)], w=TB)
    # 左の内の線
    # 左の内の線は、左下の節まで通す(v3.1・Ric 2026-12-16)
    _k = NODE_R / math.hypot(15.3, 15.3)
    p.L([(52.5, 33.0), (15.2, 70.3), (15.2, 126.2), (30.5 - 15.3 * _k, 141.5 - 15.3 * _k)], w=2.0)
    # 上の長い線 → 右上の節
    p.L([(131.0, 30.4), (152.0, 30.4)], w=LW, fade=(14, 0))
    p.L([(152.0, 30.4), (414.0, 30.4), (441.7, 58.1)], w=LW)
    p.N(445.0, 61.4)
    # 右の辺(v2 で途切れていた所)→ 右下の節
    p.L([(445.0, 66.0), (445.0, 112.5), (428.3, 129.2)], w=LW)
    p.N(425.0, 132.5)
    p.L([(421.7, 135.8), (399.5, 158.0), (160.0, 158.0)], w=LW)
    p.L([(160.0, 158.0), (140.0, 158.0)], w=LW, fade=(0, 14))
    # 左下の金具 + 節
    p.N(30.5, 141.5)
    p.L([(33.8, 144.8), (53.2, 164.2), (122.0, 164.2)], w=TB)
    p.L([(122.0, 164.2), (134.0, 164.2)], w=TB, fade=(0, 12))
    # ロールの菱形
    p.L([(79.4, 42.5), (130.9, 94.0), (79.4, 145.5), (27.9, 94.0)], w=2.6, closed=True)
    # 棒(UE が描くなら parts_nobar を使う)
    p.F([(160.5, 77.5), (406.5, 77.5), (393.5, 92.0), (147.5, 92.0)], c='green', edge='edge', ew=1.0, bar=True)
    p.F([(159.5, 124.5), (359.0, 124.5), (346.0, 139.0), (146.5, 139.0)], c='team', edge='edge', ew=1.0, bar=True)
    p.L([(359.0, 124.5), (406.5, 124.5), (393.5, 139.0), (346.0, 139.0)], w=1.2, a=0.55, closed=True, bar=True)
    p.M([(43.0, 17.4), (126.1, 17.4), (139.1, 30.4), (414.0, 30.4), (445.0, 61.4), (445.0, 112.5),
         (399.5, 158.0), (140.0, 158.0), (133.8, 164.2), (53.2, 164.2), (15.2, 126.2), (15.2, 45.2)], grow=1.1)
    return reg(p)
player_panel()

# ---- 右下: 地図の枠 ----
def to_node(p0, n, r=NODE_R):
    """p0 から節の中心 n へ向かう線を、節の縁で止める点"""
    dx, dy = n[0] - p0[0], n[1] - p0[1]; ln = math.hypot(dx, dy)
    return (n[0] - dx / ln * r, n[1] - dy / ln * r)

def minimap_frame():
    p = Part('minimap_frame', 436, 430)
    T = 3.0
    xl, xr, yt, yb = 14.4, 420.6, 16.5, 414.4
    ct, cb = 84.0, 76.0
    # 内の八角
    p.L(chamfer_rect(26.4, 31.4, 408.4, 401.4, 87.0), w=LW, closed=True)
    # 外の線(左上・右上は上の真ん中で切れる = 意匠。左右対称)
    nTL = (40.0, yt + (98.4 - 40.0)); nTR = (436 - 1 - 40.0 + 0.0, nTL[1])
    nTR = (xl + xr - nTL[0], nTL[1])
    p.N(*nTL, r=6.0, w=3.0); p.N(*nTR, r=6.0, w=3.0)
    p.L([(175.0, yt), (xl + ct, yt), to_node((xl + ct, yt), nTL, 6.0)], w=T)
    p.L([(175.0, yt), (187.4, yt)], w=T, fade=(0, 12))
    p.L([(xl + xr - 175.0, yt), (xr - ct, yt), to_node((xr - ct, yt), nTR, 6.0)], w=T)
    p.L([(xl + xr - 175.0, yt), (xl + xr - 187.4, yt)], w=T, fade=(0, 12))
    # 左右の辺
    p.L([to_node((xl, yt + ct), nTL, 6.0), (xl, yt + ct), (xl, 232.0)], w=T)
    p.L([(xl, 232.0), (xl, 252.0)], w=T, fade=(0, 18))
    p.L([to_node((xr, yt + ct), nTR, 6.0), (xr, yt + ct), (xr, 312.5), (409.0, 324.1)], w=T)
    p.L([(409.0, 324.1), (402.0, 331.1)], w=T, fade=(0, 9))
    # 下の左右(下の真ん中は開く = 意匠)
    nBL = (38.4, yb - (90.4 - 38.4)); nBR = (xl + xr - 38.4, nBL[1])
    p.N(*nBL, r=6.0, w=3.0); p.N(*nBR, r=6.0, w=3.0)
    p.L([to_node((xl + cb, yb), nBL, 6.0), (xl + cb, yb), (150.0, yb)], w=T)
    p.L([(150.0, yb), (162.0, yb)], w=T, fade=(0, 12))
    p.L([to_node((xr - cb, yb), nBR, 6.0), (xr - cb, yb), (xl + xr - 150.0, yb)], w=T)
    p.L([(xl + xr - 150.0, yb), (xl + xr - 162.0, yb)], w=T, fade=(0, 12))
    p.M([(xl + ct, yt), (xr - ct, yt), (xr, yt + ct), (xr, yb - cb), (xr - cb, yb), (xl + cb, yb), (xl, yb - cb), (xl, yt + ct)], grow=1.5)
    return reg(p)
minimap_frame()

# ---- 左上: 味方の行 ----
def diamond(cx, cy, h): return [(cx, cy - h), (cx + h, cy), (cx, cy + h), (cx - h, cy)]

def ally_row():
    """v3.2(Ric 2026-12-16): シールドの棒を足す。HP と同じ横幅・高さ半分・HP の上。
    行は 9 px 高く(91 → 100)。HP = 緑・シールド = チーム色(自分の板と同じ配色)"""
    yb = 85.0
    p = Part('ally_row', 406, 100, teamed=True)
    nL = (17.0, 56.8)
    ym = (23.8 + yb) / 2; xr = 362.6
    nR = (xr + (ym - 23.8), ym)
    p.N(*nL); p.N(*nR)
    p.L([(20.0, 40.0), (46.2, 13.9), (83.0, 13.9)], w=3.0)
    p.L([(83.0, 13.9), (93.0, 13.9)], w=3.0, fade=(0, 10))
    p.L([to_node((50.0, 23.8), nL), (50.0, 23.8), (330.0, 23.8)], w=LW)
    p.L([(330.0, 23.8), (357.0, 23.8)], w=LW, fade=(0, 27))
    p.L([to_node((xr, yb), nR), (xr, yb), (100.0, yb)], w=LW)
    p.L([(100.0, yb), (62.0, yb)], w=LW, fade=(0, 38))
    p.L(diamond(57.0, 50.2, 15.5), w=2.4, closed=True, c='team')
    # 棒(UE が描くなら parts_nobar を使う)。上 = シールド(チーム色)/ 下 = HP(緑)
    p.F([(97.0, 58.0), (343.6, 58.0), (337.3, 64.3), (90.7, 64.3)], c='team', edge='edge', ew=0.8, bar=True)
    p.F([(88.2, 66.8), (334.8, 66.8), (322.2, 79.4), (75.6, 79.4)], c='green', edge='edge', ew=1.0, bar=True)
    p.M([(46.2, 13.9), (95.0, 13.9), (104.9, 23.8), (xr, 23.8), nR, (xr, yb), (17.0 + (yb - 56.8), yb),
         (17.0, 56.8), (17.0, 43.1)], grow=1.1)
    p.glow = False
    return reg(p)
ally_row()

def ally_list4():
    """v3.2: 行ごとにシールドの棒(上・チーム色)と HP の棒(下・緑)。行を 9 px ずつ高く(312 → 348)"""
    p = Part('ally_list4', 347, 348, teamed=True)
    D = 9.0
    sep = [93.9 + D + (65.0 + D) * i for i in range(4)]; xr, xn = 305.3, 328.5
    B = 36.0   # 下の金具のずれ(4 行 × 9)
    p.L([(90.0, 15.9), (45.5, 15.9), (15.4, 46.0), (15.4, 66.0)], w=3.0)
    p.L([(90.0, 15.9), (99.0, 15.9)], w=3.0, fade=(0, 9))
    p.L([(15.4, 66.0), (15.4, 80.0)], w=3.0, fade=(0, 14))
    p.L([(21.4, 95.0), (21.4, 240.0 + B)], w=1.6, a=0.65, fade=(18, 18))
    p.L([(15.4, 246.0 + B), (15.4, 258.0 + B)], w=3.0, fade=(12, 0))
    p.L([(15.4, 258.0 + B), (15.4, 273.6 + B), (38.2, 296.4 + B), (88.0, 296.4 + B)], w=3.0)
    p.L([(88.0, 296.4 + B), (101.0, 296.4 + B)], w=3.0, fade=(0, 13))
    p.L([(30.5, 270.5 + B), (45.5, 285.5 + B)], w=1.6, a=0.8)
    p.L([(24.0, 56.2), (53.2, 27.0), (276.0, 27.0)], w=LW)
    p.L([(276.0, 27.0), (300.0, 27.0)], w=LW, fade=(0, 24))
    poly = [(45.5, 15.9), (99.0, 15.9), (110.1, 27.0)]
    top = 27.0
    for i in range(4):
        s = sep[i]; ny = s - (xn - xr); n = (xn, ny)
        p.N(*n)
        if i < 3:
            p.L([to_node((xr, s), n), (xr, s), (53.2, s), (35.9, s + 17.3)], w=LW)
        else:
            p.L([to_node((xr, s), n), (xr, s), (125.0, s)], w=LW)
            p.L([(125.0, s), (113.0, s)], w=LW, fade=(0, 12))
        p.L(diamond(61.7, (top + s) / 2 + 1.2, 16.5), w=2.4, closed=True, c='team')
        y0 = top + 45.0
        p.F([(107.0, y0), (291.0, y0), (284.7, y0 + 6.3), (100.7, y0 + 6.3)], c='team', edge='edge', ew=0.8, bar=True)
        p.F([(98.2, y0 + 8.8), (282.2, y0 + 8.8), (269.6, y0 + 21.4), (85.6, y0 + 21.4)], c='green', edge='edge', ew=1.0, bar=True)
        poly += [(xr, top), (xn, top + (xn - xr)), (xn, ny), (xr, s)]
        top = s
    poly += [(116.0, sep[3]), (108.5, 296.4 + B), (38.2, 296.4 + B), (15.4, 273.6 + B), (15.4, 46.0)]
    p.M(poly, grow=1.1)
    return reg(p)
ally_list4()

# ---- 上の真ん中: 得点の紋(左 = 青・右 = 赤の筋は固定)----
def mir(pts, cx): return [(2 * cx - x, y) for x, y in pts]

def score_emblem():
    p = Part('score_emblem', 864, 167)
    cx = 432.0
    def both(fn):
        fn(lambda q: q, 'blue'); fn(lambda q: mir(q, cx), 'red')
    def side(m, tc):
        n = m([(20.6, 49.6)])[0]; p.N(*n)
        # 翼: 節からの線 → 左の斜め → チームの色の下の線 → 右の斜め → 上の線
        p.L(m([to_node((99.0, 49.6), (20.6, 49.6)), (99.0, 49.6), (128.2, 81.9)]), w=LW)
        p.L(m([(128.2, 81.9), (136.0, 90.5), (282.0, 90.5), (267.1, 74.1)]), w=2.4, c=tc)
        p.L(m([(267.1, 74.1), (229.0, 31.9), (96.0, 31.9)]), w=LW)
        p.L(m([(96.0, 31.9), (80.0, 31.9)]), w=LW, fade=(0, 16))
        p.L(m([(83.0, 59.6), (92.0, 59.6), (105.0, 73.9)]), w=1.8)
        # 真ん中の板の V(外と内の 2 本)
        p.L(m([(271.0, 43.4), (328.0, 106.4), (392.0, 106.4), (432.0, 150.6)]), w=LW)
        p.L(m([(270.7, 59.3), (324.0, 118.2), (402.7, 118.2), (432.0, 150.6)]), w=LW)
        # 翼の下の長い線
        p.L(m([(314.3, 107.5), (200.0, 107.5)]), w=2.4)
        p.L(m([(200.0, 107.5), (182.0, 107.5)]), w=2.4, fade=(0, 18))
    both(side)
    # 真ん中の上の線
    p.L([(265.4, 31.9), (281.7, 13.9), (582.3, 13.9), (598.6, 31.9)], w=LW)
    # 下向きの印
    p.F([(416.0, 105.4), (448.0, 105.4), (432.0, 123.4)], c='w')
    half = [(432.0, 13.9), (281.7, 13.9), (265.4, 31.9), (80.0, 31.9), (64.1, 49.6), (99.0, 49.6), (136.0, 90.5),
            (166.6, 90.5), (182.0, 107.5), (314.3, 107.5), (324.0, 118.2), (402.7, 118.2), (432.0, 150.6)]
    full = half + mir(half[::-1], cx)[1:-1]
    p.M(full, grow=1.1)
    p.glow = True
    return reg(p)
score_emblem()

# ---- 棒の形の板 ----
def node_bar(name, W, H, y0, y1, ax0, ax1, n0, n1, segs=None):
    p = Part(name, W, H)
    ym = (y0 + y1) / 2; ch = ym - y0
    pts = hexbar(ax0, y0, ax1, y1, ch)
    p.L(pts, w=LW, closed=True)
    p.N(n0, ym); p.N(n1, ym)
    p.L([(n0 + NODE_R, ym), (ax0, ym)], w=1.8)
    p.L([(n1 - NODE_R, ym), (ax1, ym)], w=1.8)
    p.M(pts, grow=1.1)
    return p
reg(node_bar('capture_bar', 773, 65, 14.4, 50.4, 50.7, 722.5, 19.8, 753.4))
reg(node_bar('boost_gauge', 616, 59, 13.9, 43.4, 53.0, 562.4, 20.0, 595.4))

def gather_strip():
    p = node_bar('gather_strip', 583, 74, 14.4, 58.4, 42.5, 540.1, 20.4, 562.2)
    for i in range(5):
        x = 130.3 + 63.75 * i
        p.L(para(x, 22.2, x + 67.0, 49.9, 10.0), w=2.0, closed=True)
    return reg(p)
gather_strip()

def relic_tag():
    p = Part('relic_tag', 262, 74)
    y0, y1 = 15.0, 57.6; ym = (y0 + y1) / 2; ch = ym - y0
    pts = hexbar(12.0, y0, 246.0, y1, ch)
    p.L([(13.4, ym - 1.4), (12.0 + ch, y0), (66.0, y0)], w=3.4)
    p.L([(84.0, y0), (210.0, y0)], w=LW, fade=(16, 14))
    p.L([(246.0 - ch + 11.4 - 0.0, y0 + 11.4), (246.0 - 5.7, ym - 5.7)], w=2.6, fade=(8, 0))
    p.L([(246.0 - 5.7, ym - 5.7), (246.0, ym), (246.0 - ch, y1), (190.0, y1)], w=2.6)
    p.L([(190.0, y1), (60.0, y1)], w=1.6, a=0.9)
    p.L([(60.0, y1), (40.0, y1)], w=1.6, a=0.9, fade=(0, 20))
    p.M(pts, grow=1.1)
    return reg(p)
relic_tag()

def hexagon(cx, cy, R):
    return [(cx + R * math.cos(math.radians(a)), cy + R * math.sin(math.radians(a))) for a in (-90, -30, 30, 90, 150, 210)]

def currency_plate():
    p = Part('currency_plate', 372, 90)
    yt, yb = 15.2, 72.9
    p.L([(27.0, 38.9), (50.7, yt), (80.0, yt)], w=3.4)
    p.L([(80.0, yt), (318.0, yt)], w=2.0)
    p.L([(318.0, yt), (332.0, yt)], w=2.0, fade=(0, 14))
    p.L([(23.0 + 0.0, yb), (220.0, yb)], w=1.6, a=0.9)
    p.L([(220.0, yb), (330.2, yb), (350.0, 53.1)], w=3.0)
    p.L([(350.0, 53.1), (358.0, 45.1)], w=3.0, fade=(0, 8))
    p.N(18.4, yb)
    p.N(353.8, 66.9); p.L([(336.2, 66.9), (349.2, 66.9)], w=1.6)
    p.L(hexagon(67.4, 44.2, 17.1), w=2.4, closed=True)
    p.M([(50.7, yt), (332.0, yt), (360.0, 43.2), (330.3, yb), (27.0, yb), (27.0, 38.9)], grow=1.1)
    return reg(p)
currency_plate()

def purchase_strip():
    p = Part('purchase_strip', 648, 123)
    yt, yb = 14.9, 106.9
    nL, nR = (21.5, 48.4), (627.3, 48.4)
    p.N(*nL); p.N(*nR)
    p.L([to_node((55.0, yt), nL), (55.0, yt), (593.8, yt), to_node((593.8, yt), nR)], w=LW)
    for sgn, (n, xb) in ((1, (nL, 66.4)), (-1, (nR, 582.4))):
        x_top = n[0] + sgn * 11.5
        p.L([(x_top, 62.0 + 11.5), (xb, yb)], w=2.6, fade=(10, 0))
        p.L([(xb, yb), (xb + sgn * 36.0, yb)], w=3.0)
        p.L([(xb + sgn * 36.0, yb), (324.4, yb)], w=1.6, a=0.9)
    for i in range(3):
        x = 115.9 + 106.25 * i
        p.L(chamfer_rect(x, 27.4, x + 68.4, 94.4, 11.5), w=LW, closed=True)
    p.L([(445.5, 30.5), (445.5, 91.5)], w=2.0)
    n = 28; r = 34.1; per = 2 * math.pi * r / n
    p.C(516.7, 61.6, r, w=3.0, dash=[per * 0.62, per * 0.38], a0=-math.pi / 2 - per * 0.31 / r, a1=-math.pi / 2 - per * 0.31 / r + 2 * math.pi)
    p.C(516.7, 61.6, 29.5, w=1.0, a=0.3)
    p.M([(55.0, yt), (593.8, yt), (627.3, 48.4), (627.3, 62.0), (582.4, yb), (66.4, yb), (21.5, 62.0), (21.5, 48.4)], grow=1.1)
    return reg(p)
purchase_strip()

# ---- 復帰の輪 ----
def respawn_ring():
    p = Part('respawn_ring', 164, 216)
    cx, cy = 82.0, 132.6
    for r, w in ((67.0, 1.6), (62.5, 3.0)):
        g = math.asin(16.0 / r)
        p.C(cx, cy, r, w=w, a0=-math.pi / 2 + g, a1=-math.pi / 2 - g + 2 * math.pi)
    d = diamond(cx, 42.0, 27.0)
    p.L(d, w=2.4, closed=True)
    p.MC(cx, cy, 68.0)
    p.M(d, grow=1.2)
    return reg(p)
respawn_ring()

def respawn_ring_fill():
    p = Part('respawn_ring_fill', 164, 166, teamed=True)
    cx, cy, r = 81.0, 83.3, 60.3
    p.C(cx, cy, r, w=10.0, c=(20, 30, 40), a=0.35)
    p.C(cx, cy, r, w=10.0, c='team', a0=-math.pi / 2, a1=math.radians(111))
    p.MC(cx, cy, 72.5)
    p.glow = True
    return reg(p)
respawn_ring_fill()

# ---- ストアの殻(store_v1 の 3 つ。item_slot の v3 の形から作る)----
STORE = {}
def store_parts():
    base = P['item_slot']
    # 選んだ品の白い枠
    p = Part('item_slot_select_white', 142, 149)
    p.items = [(k, dict(d, w=2.8) if k == 'L' else dict(d, w=2.4) if k == 'N' else d) for k, d in base.items]
    p.glow_white = True
    STORE[p.name] = p
    # 予約中の品の濃いすりガラス = item_slot の板の形を #0A0E16 72 %
    q = Part('item_slot_reserved_glass', 142, 149)
    q.mask_polys = list(base.mask_polys)
    q.items = []
    q.fill_mask = ((10, 14, 22), 0.72)
    STORE[q.name] = q
    # 左下の予約の口 = item_slot の 0.62 倍(88 × 92)
    r = Part('store_reserve_slot', 142, 149)
    r.items = [(k, dict(d, w=d['w'] / 0.62 * 0.75) if k == 'L' else dict(d, w=d['w'] / 0.62 * 0.75, r=d['r'] * 1.3) if k == 'N' else d) for k, d in base.items]
    r.scale_to = 0.62
    STORE[r.name] = r
store_parts()
