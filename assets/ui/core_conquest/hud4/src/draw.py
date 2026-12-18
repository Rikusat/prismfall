"""HUD4 部品 v3 — 直線と円だけで描く(定規の線)。
座標は 1x の px。S 倍で描く。
"""
import math, json, os
import numpy as np
import cairocffi as cairo
from PIL import Image
from shapely.geometry import Polygon, Point, LineString
from shapely.ops import unary_union

WHITE = (247, 251, 255)
BLUE = (75, 185, 248)
RED = (255, 74, 106)
GREEN = (115, 227, 145)
EDGE = (8, 26, 35)          # 棒の暗い縁
LW = 2.4                    # 主の線の太さ(v2 の見えに合わせる)
LW2 = 1.6                   # 細い線
NODE_R = 5.0                # 節の丸の半径(線の中心)
NODE_W = 2.4


SNAP = True       # v3.3: True で線と板の縁を画素の格子にそろえる
HAIR = True       # v3.3: True で板の縁に 1 px の細い線


def wsnap(w):
    if not SNAP: return w
    if w < 1.8: return 1.0
    if w < 2.8: return 2.0
    if w < 4.0: return 3.0
    return float(round(w))


def csnap(v, w):
    """太さ w の線の中心を、縁が画素の境に乗る所へ"""
    if not SNAP: return v
    if int(w) % 2 == 0: return float(round(v))
    return math.floor(v) + 0.5


def psnap(pts, w):
    return [(csnap(x, w), csnap(y, w)) for x, y in pts]


def col(c, team):
    if c == 'w': return WHITE
    if c == 'team': return RED if team == 'red' else BLUE
    if c == 'blue': return BLUE
    if c == 'red': return RED
    if c == 'green': return GREEN
    if c == 'edge': return EDGE
    return c


class Part:
    def __init__(self, name, W, H, kind='plate', teamed=False):
        self.name, self.W, self.H, self.kind, self.teamed = name, W, H, kind, teamed
        self.items = []          # 描く物(順に)
        self.mask_polys = []     # shapely の形
        self.glint_skip = []     # 照りを付けない辺(x の範囲など)
        self.notes = []
        self.nobar = []          # 「棒なし」の版で外す物の番号

    # --- 線 ---
    def L(self, pts, w=LW, closed=False, c='w', a=1.0, cap='butt', bar=False, fade=None):
        self.items.append(('L', dict(pts=pts, w=w, closed=closed, c=c, a=a, cap=cap, fade=fade)))
        if bar: self.nobar.append(len(self.items) - 1)
        return self

    def N(self, x, y, r=NODE_R, w=NODE_W, c='w'):
        self.items.append(('N', dict(x=x, y=y, r=r, w=w, c=c)))
        return self

    def F(self, pts, c='w', a=1.0, edge=None, ew=1.0, bar=False):
        self.items.append(('F', dict(pts=pts, c=c, a=a, edge=edge, ew=ew)))
        if bar: self.nobar.append(len(self.items) - 1)
        return self

    def C(self, x, y, r, w=LW, c='w', a=1.0, dash=None, a0=None, a1=None, cap='butt'):
        self.items.append(('C', dict(x=x, y=y, r=r, w=w, c=c, a=a, dash=dash, a0=a0, a1=a1, cap=cap)))
        return self

    def FC(self, x, y, r, c='w', a=1.0):
        self.items.append(('FC', dict(x=x, y=y, r=r, c=c, a=a)))
        return self

    # --- 板の形 ---
    def M(self, pts, grow=0.0, lw=None):
        self.mask_raw = getattr(self, 'mask_raw', []) + [(pts, grow, lw)]
        p = Polygon(pts)
        if grow: p = p.buffer(grow, join_style=2, mitre_limit=4.0)
        self.mask_polys.append(p)
        return self

    def snapped_masks(self):
        out = []
        for pts, grow, lw in getattr(self, 'mask_raw', []):
            w = wsnap(lw if lw else (3.0 if grow >= 1.4 else LW))
            p = Polygon(psnap(pts, w)).buffer(w / 2, join_style=2, mitre_limit=4.0)
            out.append(p)
        # 円の板はそのまま(円の縁は画素に乗らない)
        out += [q for q in self.mask_polys if getattr(q, '_circle', False)]
        return out

    def MC(self, x, y, r):
        q = Point(x, y).buffer(r, resolution=64)
        self.mask_polys.append(q)
        self.mask_circles = getattr(self, 'mask_circles', []) + [q]
        return self

    def mask_shape(self, holes_on=True):
        if not self.mask_polys: return None
        if SNAP and getattr(self, 'mask_raw', None):
            shp = unary_union(self.snapped_masks() + getattr(self, 'mask_circles', []))
        else:
            shp = unary_union(self.mask_polys)
        if not holes_on: return shp
        holes = [Point(d['x'], d['y']).buffer(max(d['r'] - 0.3, 0.5), resolution=32) for k, d in self.items if k == 'N']
        if holes: shp = shp.difference(unary_union(holes))
        return shp

    # --- 描く ---
    def _ctx(self, S):
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, int(round(self.W * S)), int(round(self.H * S)))
        c = cairo.Context(surf)
        c.scale(S, S)
        c.set_antialias(cairo.ANTIALIAS_BEST)
        return surf, c

    @staticmethod
    def _to_img(surf):
        w, h = surf.get_width(), surf.get_height()
        a = np.frombuffer(surf.get_data(), np.uint8).reshape(h, w, 4).astype(np.float32)
        al = a[..., 3:4] / 255.0
        rgb = np.where(al > 0, a[..., [2, 1, 0]] / np.maximum(al, 1e-6), 0)
        out = np.concatenate([np.clip(rgb, 0, 255), a[..., 3:4]], -1).astype(np.uint8)
        return Image.fromarray(out, 'RGBA')

    def render_parts(self, S=1, team='blue', nobar=False):
        surf, c = self._ctx(S)
        if HAIR and self.mask_polys:
            # 板の縁の 1 px の細い線(板の一番外の 1 列)。線の無い縁も「定規の線」で閉じる
            shp = self.mask_shape(holes_on=False).buffer(-0.5, join_style=2, mitre_limit=5.0)
            c.set_line_width(1.0); c.set_line_join(cairo.LINE_JOIN_MITER)
            self._path_shape(c, shp)
            c.set_source_rgba(1, 1, 1, 0.45); c.stroke()
            c.set_operator(cairo.OPERATOR_DEST_OUT)
            c.set_source_rgba(0, 0, 0, 1)   # v3.3.1: 消す塗りは 100 %(前は 45 % のまま = 節の中に線が残った)
            for k, d in self.items:
                if k == 'N':
                    x, y = (csnap(d['x'], 1), csnap(d['y'], 1)) if SNAP else (d['x'], d['y'])
                    c.new_sub_path(); c.arc(x, y, d['r'] - wsnap(d['w']) / 2 + 0.2, 0, 2 * math.pi); c.fill()
            c.set_operator(cairo.OPERATOR_OVER)
        for i, (k, d) in enumerate(self.items):
            if nobar and i in self.nobar: continue
            if k == 'L':
                d = dict(d, w=wsnap(d['w'])); d['pts'] = psnap(d['pts'], d['w'])
                r, g, b = col(d['c'], team)
                if d.get('fade'):
                    (x0, y0), (x1, y1) = d['pts'][0], d['pts'][-1]
                    ln = max(math.hypot(x1 - x0, y1 - y0), 1)
                    f0, f1 = d['fade']
                    gr = cairo.LinearGradient(x0, y0, x1, y1)
                    gr.add_color_stop_rgba(0, r / 255, g / 255, b / 255, 0 if f0 else d['a'])
                    gr.add_color_stop_rgba(min(f0 / ln, 0.5), r / 255, g / 255, b / 255, d['a'])
                    gr.add_color_stop_rgba(max(1 - f1 / ln, 0.5), r / 255, g / 255, b / 255, d['a'])
                    gr.add_color_stop_rgba(1, r / 255, g / 255, b / 255, 0 if f1 else d['a'])
                    c.set_source(gr)
                else:
                    c.set_source_rgba(r / 255, g / 255, b / 255, d['a'])
                c.set_line_width(d['w'])
                c.set_line_join(cairo.LINE_JOIN_MITER); c.set_miter_limit(6)
                c.set_line_cap({'butt': cairo.LINE_CAP_BUTT, 'square': cairo.LINE_CAP_SQUARE, 'round': cairo.LINE_CAP_ROUND}[d['cap']])
                p = d['pts']; c.move_to(*p[0])
                for q in p[1:]: c.line_to(*q)
                if d['closed']: c.close_path()
                c.stroke()
            elif k == 'N':
                d = dict(d, w=wsnap(d['w']));
                if SNAP: d['x'], d['y'] = csnap(d['x'], 1), csnap(d['y'], 1)
                r, g, b = col(d['c'], team)
                c.set_source_rgba(r / 255, g / 255, b / 255, 1)
                c.set_line_width(d['w']); c.new_sub_path(); c.arc(d['x'], d['y'], d['r'], 0, 2 * math.pi); c.stroke()
            elif k == 'F':
                p = [(round(x), round(y)) for x, y in d['pts']] if SNAP else d['pts']
                c.move_to(*p[0])
                for q in p[1:]: c.line_to(*q)
                c.close_path()
                r, g, b = col(d['c'], team)
                c.set_source_rgba(r / 255, g / 255, b / 255, d['a'])
                if d['edge']:
                    c.fill_preserve()
                    er, eg, eb = col(d['edge'], team)
                    c.set_source_rgba(er / 255, eg / 255, eb / 255, 1); c.set_line_width(d['ew'])
                    c.set_line_join(cairo.LINE_JOIN_MITER); c.stroke()
                else:
                    c.fill()
            elif k == 'C':
                d = dict(d, w=wsnap(d['w']))
                r, g, b = col(d['c'], team)
                c.set_source_rgba(r / 255, g / 255, b / 255, d['a'])
                c.set_line_width(d['w'])
                c.set_line_cap({'butt': cairo.LINE_CAP_BUTT, 'round': cairo.LINE_CAP_ROUND}[d['cap']])
                if d['dash']: c.set_dash(d['dash'])
                else: c.set_dash([])
                c.new_sub_path()
                if d['a0'] is None: c.arc(d['x'], d['y'], d['r'], 0, 2 * math.pi)
                else: c.arc(d['x'], d['y'], d['r'], d['a0'], d['a1'])
                c.stroke(); c.set_dash([])
            elif k == 'FC':
                r, g, b = col(d['c'], team)
                c.set_source_rgba(r / 255, g / 255, b / 255, d['a'])
                c.new_sub_path(); c.arc(d['x'], d['y'], d['r'], 0, 2 * math.pi); c.fill()
        return self._to_img(surf)

    def _path_shape(self, c, shp):
        geoms = getattr(shp, 'geoms', [shp])
        for g in geoms:
            for ring in [g.exterior] + list(g.interiors):
                pts = list(ring.coords)
                c.move_to(*pts[0])
                for q in pts[1:]: c.line_to(*q)
                c.close_path()

    def render_mask(self, S=1):
        shp = self.mask_shape()
        if shp is None: return None
        surf, c = self._ctx(S)
        c.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
        self._path_shape(c, shp)
        c.set_source_rgba(1, 1, 1, 1); c.fill()
        return self._to_img(surf)

    def glint_runs(self):
        """板の形の上を向いた辺を、続いている所ごとにまとめて返す(内へ 1.2 px 寄せる)"""
        shp = self.mask_shape(holes_on=False)
        if shp is None: return []
        runs = []
        for g in getattr(shp, 'geoms', [shp]):
            ring = g.exterior
            pts = list(ring.coords)[:-1]
            if not ring.is_ccw: pts = pts[::-1]
            n = len(pts); ups = []
            for i in range(n):
                (x1, y1), (x2, y2) = pts[i], pts[(i + 1) % n]
                dx, dy = x2 - x1, y2 - y1; ln = math.hypot(dx, dy)
                if ln < 1e-6: ups.append(None); continue
                nx, ny = dy / ln, -dx / ln
                ups.append((nx, ny) if ny < -0.35 else None)
            # 上を向かない辺から始めて、続く辺をまとめる
            if all(u is not None for u in ups): start = 0
            else: start = next(i for i in range(n) if ups[i] is None)
            cur = []
            for k in range(1, n + 1):
                i = (start + k) % n
                if ups[i] is None:
                    if cur: runs.append(cur); cur = []
                    continue
                nx, ny = ups[i]; kk = 1.5 if SNAP else 1.2
                a = (pts[i][0] - nx * kk, pts[i][1] - ny * kk); b = (pts[(i + 1) % n][0] - nx * kk, pts[(i + 1) % n][1] - ny * kk)
                cur.append((a, b, -ny))
            if cur: runs.append(cur)
        return runs

    def render_glint(self, S=1):
        runs = self.glint_runs()
        if not runs: return None
        surf, c = self._ctx(S)
        c.set_line_cap(cairo.LINE_CAP_BUTT)
        for run in runs:
            L = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b, _ in run)
            if L < 6: continue
            fade = min(14.0, L * 0.3)
            def al(t, up):
                f = min(1.0, t / fade, (L - t) / fade)
                return 0.9 * min(1.0, up * 1.15) * max(f, 0.0)
            t = 0.0
            for a, b, up in run:
                ln = math.hypot(b[0] - a[0], b[1] - a[1])
                gr = cairo.LinearGradient(a[0], a[1], b[0], b[1])
                gr.add_color_stop_rgba(0, 1, 1, 1, al(t, up))
                gr.add_color_stop_rgba(1, 1, 1, 1, al(t + ln, up))
                c.set_source(gr); c.set_line_width(1.0 if SNAP else 1.3)
                c.move_to(*a); c.line_to(*b); c.stroke()
                t += ln
        return self._to_img(surf)

    def vertices(self):
        d = {'name': self.name, 'size': [self.W, self.H], 'items': [], 'mask': []}
        for k, it in self.items:
            e = {'kind': k}
            e.update({kk: vv for kk, vv in it.items()})
            d['items'].append(e)
        shp = self.mask_shape()
        if shp is not None:
            for g in getattr(shp, 'geoms', [shp]):
                d['mask'].append([[round(x, 2), round(y, 2)] for x, y in list(g.exterior.coords)[:-1]])
        return d


# --- 形の道具 ---
def chamfer_rect(x0, y0, x1, y1, ch, which='all'):
    """角を 45° で切った四角。which = 'all' か 'tl,br' のような角の組"""
    cs = {'tl', 'tr', 'br', 'bl'} if which == 'all' else set(which.split(','))
    def c_(k): return ch if k in cs else 0
    pts = []
    pts += [(x0 + c_('tl'), y0), (x1 - c_('tr'), y0)]
    if c_('tr'): pts.append((x1, y0 + c_('tr')))
    pts += [(x1, y1 - c_('br'))]
    if c_('br'): pts.append((x1 - c_('br'), y1))
    pts += [(x0 + c_('bl'), y1)]
    if c_('bl'): pts.append((x0, y1 - c_('bl')))
    pts += [(x0, y0 + c_('tl'))]
    out = []
    for p in pts:
        if not out or (abs(out[-1][0] - p[0]) > 1e-6 or abs(out[-1][1] - p[1]) > 1e-6): out.append(p)
    if abs(out[0][0] - out[-1][0]) < 1e-6 and abs(out[0][1] - out[-1][1]) < 1e-6: out.pop()
    return out


def hexbar(x0, y0, x1, y1, ch):
    """左右の端が尖った細長い六角(棒の形)"""
    ym = (y0 + y1) / 2
    return [(x0 + ch, y0), (x1 - ch, y0), (x1, ym), (x1 - ch, y1), (x0 + ch, y1), (x0, ym)]


def para(x0, y0, x1, y1, sl):
    """平行四辺形(上の辺が右へ sl ずれる)"""
    return [(x0 + sl, y0), (x1, y0), (x1 - sl, y1), (x0, y1)]


def offset_poly(pts, d):
    """直線のまま外へ d 広げた形(角は尖らせる)"""
    p = Polygon(pts).buffer(d, join_style=2, mitre_limit=5.0)
    return list(p.exterior.coords)[:-1]


def add_glow(img, radius=3.0, alpha=0.55, only_color=True):
    """色の付いた線の外に淡い光(線の下に敷く)"""
    from PIL import ImageFilter
    a = np.asarray(img).astype(np.float32)
    rgb = a[..., :3]; al = a[..., 3]
    if only_color:
        sat = rgb.max(-1) - rgb.min(-1)
        al = np.where(sat > 60, al, 0)
    src = np.concatenate([rgb, al[..., None]], -1).astype(np.uint8)
    g = Image.fromarray(src, 'RGBA').filter(ImageFilter.GaussianBlur(radius))
    ga = np.asarray(g).astype(np.float32); ga[..., 3] *= alpha
    out = Image.fromarray(ga.clip(0, 255).astype(np.uint8), 'RGBA')
    out.alpha_composite(img)
    return out


def clear_nodes(part, img, S=1):
    """v3.3.1: 光のにじみも含めて、節の丸の中を全部透明にする(最後に掛ける)"""
    nodes = [d for k, d in part.items if k == 'N']
    if not nodes: return img
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, img.width, img.height)
    c = cairo.Context(surf); c.scale(S, S); c.set_antialias(cairo.ANTIALIAS_BEST)
    for d in nodes:
        x, y = (csnap(d['x'], 1), csnap(d['y'], 1)) if SNAP else (d['x'], d['y'])
        c.new_sub_path(); c.arc(x, y, max(d['r'] - wsnap(d['w']) / 2 - 0.3, 0.5), 0, 2 * math.pi)
    c.set_source_rgba(1, 1, 1, 1); c.fill()
    w, h = img.size
    m = np.frombuffer(surf.get_data(), np.uint8).reshape(h, w, 4)[..., 3].astype(np.float32) / 255
    a = np.asarray(img).copy(); a[..., 3] = (a[..., 3] * (1 - m)).astype(np.uint8)
    return Image.fromarray(a, 'RGBA')
