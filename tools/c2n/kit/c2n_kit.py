# -*- coding: utf-8 -*-
"""C-2N 設計の道具（建てない・設計案を絵と数に写すだけ）。
   設計 = この Board の関数を呼ぶ Python（盤面の座標 m・原点 = コア・x 東・y 北・z 上）。
   🔴 追記 3（Ric 2026-11-06 22:22）: 陣営の軸 = 南北。青（A）= 南 6 時・赤（B）= 北 0 時・太陽 = 西 9 時。
      B.team_mirror = "y"（陣営の写し = y → −y）。形の対称は sym = "x"（左右）/ "y"（上下）/ "xy"（両方）。
      旧い呼び方 mirror=True は sym="x"（盤面 A = 陣営の軸が東西のときの写し）。
   出す物: 材の類ごとの glb（仮の形）+ manifest.json（灯・框・空・場所）+ 数（numbers.txt / .json）+ 2D の図（map.png）。
   描画は bl_render.py（Blender の画面の外）・後処理は c2n_post.py。"""
import contextlib
import io
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, r"C:\Users\佐藤　陸\prismfall\prismfall\tools")
import cc_scenery_gen as G  # noqa: E402

# ---- 機体と帯（REPORT_C1 §3.1・C-2 の既定 = 機動 % を半分に圧縮）----
ROLES = [("ASSAULT", 12.5, 5.0), ("OPERATOR", 11.0, 4.4), ("SUPPORT", 10.0, 4.0), ("DEFENDER", 9.0, 3.6)]
RESPAWN_S = 8.0
BAND = (21.4, 34.4)
OVERHEAD = 18.29 / (195.0 / 12.5 + 1.25)     # 盤面 A・ASSAULT・中央の実測 ÷ 式 = 1.085（曲がりと減速）
SLOPE_MAX_DEG = 4.0                          # 船体の箱が傾かない今の移動で、斜めに登っても当たらない上限（導いた値）
CAM_BACK, CAM_H, CAM_PITCH, CAM_HFOV = 3.0, 1.45, -8.0, 88.0
CAM_TOP_EL = CAM_PITCH + math.degrees(math.atan(math.tan(math.radians(CAM_HFOV) / 2) * 9 / 16))   # 画面の上端の仰角 +20.5°
CAM_HFOV_BOOST = 108.0                                                                              # 加速時の画角（設計役の数）
CAM_TOP_EL_BOOST = CAM_PITCH + math.degrees(math.atan(math.tan(math.radians(CAM_HFOV_BOOST) / 2) * 9 / 16))   # +29.7°

# 材の類（描画の見えは bl_render.py の LOOK で決める）
CLASSES = ["FLOOR", "ROAD", "PLAZA", "GRASS", "CLIFF", "BRIDGE", "PIER", "WALL", "COVER", "TRIM",
           "GLOW_W", "GLOW_A", "GLOW_B", "GLOW_V", "CRYSTAL", "CORE", "CRADLE", "RELIC", "BASE_A", "BASE_B", "SUB", "RELAY", "RES",
           "ROCK", "RIDGE1", "RIDGE2", "RIDGE3", "CLOUD", "WATER",
           # C-2N-E: 手続き生成の幾何の部品の暗い金属の縁（遮蔽の面取り・柱と橋脚と門の帯・柵の天面）= 発注の言葉 "thin dark gunmetal edge trims / bands"
           "GUNMETAL",
           # C-2N-F: 盤面の下の霧の層（雲の海）= 半透明・無灯火の雲の面（18 が雲の材を作る・置く物 "mist" の PXA）
           "MIST",
           # C-2N-B（設計役）: 型抜きの類を足した = 闘技場の床（材は PLAZA と同じ値）/ 制圧の光（床の光の線 ZONE・高い印 MARK・争奪の交互の片側 MARK2）
           "ARENA", "ZONE", "MARK", "MARK2",
           "MARKER"]
# 🔴 C-2N-D: 当たりを持つ類 = 走れる面の類（decks の walk = export_ue が決める）+ 走れる面の上・脇に立つ類（ここ = 1 か所。export_ue はここを読む）
WALK_EXTRA = {"COVER", "WALL", "CORE", "CRADLE", "SUB", "RELAY", "RES", "TRIM"}
DECK_CLASSES = {"FLOOR", "ROAD", "PLAZA", "ARENA", "BASE_A", "BASE_B"}


class _Tee:
    """C-2N-D: 同じ形を 2 つのメッシュへ書く（当たりの類 = 元の類 + 見えの仮の形）。
       口は tri_flat / quad_flat だけ（形の道具はこの 2 つしか呼ばない）= ほかの属性に触れたら落ちる（黙って片方だけに書かない）"""

    def __init__(self, a, b):
        self._a, self._b = a, b

    def tri_flat(self, *args, **kw):
        self._a.tri_flat(*args, **kw)
        self._b.tri_flat(*args, **kw)

    def quad_flat(self, *args, **kw):
        self._a.quad_flat(*args, **kw)
        self._b.quad_flat(*args, **kw)


class _Count:
    """C-2N-D: 書いた三角形の数だけ数えて元のメッシュへ渡す（当たりの類のうち、置く物の文脈で書いた分 = 見えを仮の形 / 資産へ渡した分）"""

    def __init__(self, m, board, cls):
        self._m, self._b, self._c = m, board, cls

    def tri_flat(self, *args, **kw):
        n0 = len(self._m.I)
        self._m.tri_flat(*args, **kw)
        self._b.slot_owned[self._c] = self._b.slot_owned.get(self._c, 0) + (len(self._m.I) - n0) // 3

    def quad_flat(self, *args, **kw):
        n0 = len(self._m.I)
        self._m.quad_flat(*args, **kw)
        self._b.slot_owned[self._c] = self._b.slot_owned.get(self._c, 0) + (len(self._m.I) - n0) // 3


def _sym(sym, mirror):
    if sym:
        return sym
    return "x" if mirror else None


def _variants(sym):
    """形の写し: [(sx, sy, 名前の末尾)]"""
    out = [(1, 1, "")]
    if sym in ("x", "xy"):
        out.append((-1, 1, "_mx"))
    if sym in ("y", "xy"):
        out.append((1, -1, "_my"))
    if sym == "xy":
        out.append((-1, -1, "_mxy"))
    return out


def _map_ang(a, sx, sy):
    return math.degrees(math.atan2(sy * math.sin(math.radians(a)), sx * math.cos(math.radians(a))))


def _map_arc(a0, a1, sx, sy):
    if sx * sy > 0 and sx > 0:
        return a0, a1
    b0, b1 = (_map_ang(a0, sx, sy), _map_ang(a1, sx, sy))
    if sx * sy < 0:
        b0, b1 = b1, b0
    while b1 <= b0:
        b1 += 360.0
    if (a1 - a0) >= 359.999:
        b1 = b0 + 360.0
    return b0, b1


class Board:
    def __init__(self, name, title=""):
        self.name, self.title = name, title or name
        self.M = {c: G.Mesh(c) for c in CLASSES}
        self.decks = []        # 走れる面（ラスタ・面積・高さ）
        self.solids = []       # 遮るもの（箱）= 走行の視点の検算
        self.lights, self.sites, self.spawns, self.routes, self.cams, self.labels = [], [], [], [], [], []
        self.notes = []
        self.look = {}
        self.plaza = None      # (cx, cy, r) 主戦場
        self.zone_r = 20.0
        self.team_mirror = "x"     # 陣営の写し（盤面 A = "x"。新盤面 = "y"）
        self.facts = ""            # 批評役に渡す盤面の事実（1 行）
        # 🔴 C-2N-D（ディレクター裁定 2026-11-08）: 置く物の一覧（資産のインスタンスの置き場）= 設計が真実源。
        #   置く物の仮の形は類のメッシュから取り出して、見えだけの類 PX_<種類>_<類>（手続き生成の見え）/ PXA_<種類>_<類>（資産のときだけ見える手続きの形）へ書く。
        #   当たりの類は元の類にも書く（当たりを変えない）= cc_slot_check が前後の頂点で確かめる
        self.slots = []            # 置く物 1 つ = {kind, key, name, x, y, z（底）, yaw（L の向き・東から反時計回り°）, L, T, H, mx, my, …}
        self.px_from = {}          # 見えの類 → 元の類（cc_slot_check が足し戻して前後を比べる・export_ue が材と群れを元の類から取る）
        self.slot_owned = {}       # 当たりの類のうち、置く物の文脈で書いた三角形の数（全部なら類の見えは隠す = 当たりだけ）
        self._ctx = None
        # 🔴 C-4H: 箱の記録（形は変えない = 網へ書く物は前と同じ）。box() 1 つごとに、名前・呼び出しの番号・写しの印・類の網の三角形の範囲を残す。
        #    cc_stage2.causeway_boxes が「類 PIER の道の橋脚の箱」を資産へ替えるのに読み、export_ue.make_pier_rest が同じ範囲の三角形を写しから除く
        self.boxes = []
        self._box_calls = {}

    # ------------------------------------------------ C-2N-D: 置く物（資産のインスタンス）
    @contextlib.contextmanager
    def slot(self, kind, key=None, mode="tee", record=True, **extra):
        """この中で作った形 = 置く物（資産）の仮の形。
           mode = "tee"         : 当たりの類は元の類にも書く（当たりを変えない）+ 見えの仮の形 PX。当たりでない類は PX だけ（元の類から取り出す）
                  "collide_only": 元の類だけに書く（当たりの箱 = 前と同じ形・見えは別に描く）
                  "render"      : 見えの仮の形 PX だけ（xgear.CCKitAsset のビットを切ったときの見え）
                  "asset_extra" : 資産のときだけ見える手続きの形 PXA（柱の石の台・門の足）
                  "dup"         : 🔴 C-2N-G: 資産にすでにある意匠と重なる手続きの飾り PXD（門の塔の頭の結晶・柱の冠）= 既定では出さない
                                  （xgear.CCCrystalDup 1 で前後を比べる。資産のビットを切ったとき〔手続きの見え〕にも出さない = 当たりと検査は前のまま）
           record = True なら box・pillar・縁の岩 1 つごとに置く物の一覧へ記録する"""
        prev = self._ctx
        self._ctx = {"kind": kind, "key": key, "mode": mode, "record": record, "extra": extra}
        try:
            yield
        finally:
            self._ctx = prev

    def _mesh(self, cls):
        """形を書く先（置く物の文脈の外 = 類のメッシュそのまま）"""
        c = self._ctx
        if not c:
            return self.M[cls]
        collide = cls in WALK_EXTRA or cls in DECK_CLASSES
        if c["mode"] == "collide_only":
            if not collide:
                raise ValueError("🔴 collide_only は当たりの類だけ（%s・%s）" % (c["kind"], cls))
            return _Count(self.M[cls], self, cls)
        px = "%s_%s_%s" % ({"asset_extra": "PXA", "dup": "PXD"}.get(c["mode"], "PX"), c["kind"].upper(), cls)
        if px not in self.M:
            self.M[px] = G.Mesh(px)
            self.px_from[px] = cls
        if c["mode"] == "tee" and collide:
            return _Tee(_Count(self.M[cls], self, cls), self.M[px])
        return self.M[px]

    def _record(self, **kw):
        c = self._ctx
        if not c or not c["record"]:
            return
        rec = {"kind": c["kind"], "key": c["key"]}
        rec.update(c["extra"])
        rec.update(kw)
        self.slots.append(rec)

    def add_slot(self, kind, key, x, y, z, yaw, L, T, H, sym=None, **extra):
        """置く物を形と別に 1 つ記録する（仮の形が複数の箱でできている物・資産の箱が仮の形と違う物）。
           sym で写す: 位置と向きだけ（鏡映しない = 資産は回転で置く）"""
        seen = set()
        for sx, sy, suf in _variants(_sym(sym, False)):
            x0, y0 = sx * x, sy * y
            if (round(x0, 2), round(y0, 2)) in seen:
                continue
            seen.add((round(x0, 2), round(y0, 2)))
            rec = {"kind": kind, "key": key, "name": kind + suf, "x": x0, "y": y0, "z": z, "yaw": _map_ang(yaw, sx, sy) % 360.0,
                   "L": L, "T": T, "H": H, "mx": sx, "my": sy, "src": "add_slot"}
            rec.update(extra)
            self.slots.append(rec)

    # ------------------------------------------------ 内部: 形
    def _top_side_poly(self, cls, pts, ztop, zbot, sides=True):
        """多角形（反時計回り）の上面と側面。ztop / zbot は (x, y) → z の関数か数"""
        m = self._mesh(cls)
        pts = _ccw(pts)
        zt = ztop if callable(ztop) else (lambda x, y, v=ztop: v)
        zb = zbot if callable(zbot) else (lambda x, y, v=zbot: v)
        for tri in _ear_clip(pts):
            a, b, c = (pts[i] for i in tri)
            m.tri_flat((a[0], a[1], zt(*a)), (b[0], b[1], zt(*b)), (c[0], c[1], zt(*c)))
        if sides:
            n = len(pts)
            for i in range(n):
                p, q = pts[i], pts[(i + 1) % n]
                m.quad_flat((p[0], p[1], zb(*p)), (q[0], q[1], zb(*q)), (q[0], q[1], zt(*q)), (p[0], p[1], zt(*p)))

    def _deck(self, kind, name, geom, z_fn, mat, walk, level):
        self.decks.append({"kind": kind, "name": name, "geom": geom, "z": z_fn, "mat": mat, "walk": walk, "level": level})

    # ------------------------------------------------ 走れる面
    def deck_disc(self, name, cx, cy, r, z=0.0, depth=60.0, mat="FLOOR", mirror=False, seg=96, walk=True, level=0, thick=None, sym=None):
        seen = set()
        for sx, sy, suf in _variants(_sym(sym, mirror)):
            x0, y0 = sx * cx, sy * cy
            if (round(x0, 3), round(y0, 3)) in seen:
                continue
            seen.add((round(x0, 3), round(y0, 3)))
            pts = [(x0 + r * math.cos(2 * math.pi * k / seg), y0 + r * math.sin(2 * math.pi * k / seg)) for k in range(seg)]
            self._top_side_poly(mat, pts, z, (z - thick) if thick else (z - depth))
            self._deck("disc", name + suf, (x0, y0, r), (lambda x, y, v=z: v), mat, walk, level)

    def deck_ring(self, name, cx, cy, r_in, r_out, a0, a1, z=0.0, depth=60.0, mat="ROAD", mirror=False, step_deg=2.0,
                  walk=True, level=0, thick=None, sym=None):
        """環の弧（度・反時計回り・x 東が 0°）"""
        seen = set()
        for sx, sy, suf in _variants(_sym(sym, mirror)):
            x0, y0 = sx * cx, sy * cy
            b0, b1 = _map_arc(a0, a1, sx, sy)
            key = (round(x0, 2), round(y0, 2), round(b0 % 360, 2), round(b1 - b0, 2))
            if key in seen:
                continue
            seen.add(key)
            n = max(2, int(math.ceil((b1 - b0) / step_deg)))
            full = (b1 - b0) >= 359.999
            angs = [math.radians(b0 + (b1 - b0) * k / n) for k in range(n + 1)]
            inner = [(x0 + r_in * math.cos(a), y0 + r_in * math.sin(a)) for a in angs]
            outer = [(x0 + r_out * math.cos(a), y0 + r_out * math.sin(a)) for a in angs]
            m = self._mesh(mat)      # 🔴 C-2N-F: 置く物の文脈（B.slot）の中なら仮の形 PX へ（ハローの床板 = 梁の資産に置き換える）
            zb = (z - thick) if thick else (z - depth)
            for k in range(n):
                i0, i1, o0, o1 = inner[k], inner[k + 1], outer[k], outer[k + 1]
                m.quad_flat((i0[0], i0[1], z), (o0[0], o0[1], z), (o1[0], o1[1], z), (i1[0], i1[1], z))
                m.quad_flat((o0[0], o0[1], zb), (o1[0], o1[1], zb), (o1[0], o1[1], z), (o0[0], o0[1], z))
                if r_in > 0.01:
                    m.quad_flat((i1[0], i1[1], zb), (i0[0], i0[1], zb), (i0[0], i0[1], z), (i1[0], i1[1], z))
            if not full:
                for (p, q) in ((outer[0], inner[0]), (inner[-1], outer[-1])):
                    m.quad_flat((p[0], p[1], zb), (q[0], q[1], zb), (q[0], q[1], z), (p[0], p[1], z))
            self._deck("ring", name + suf, (x0, y0, r_in, r_out, b0, b1), (lambda x, y, v=z: v), mat, walk, level)

    def deck_line(self, name, x0, y0, x1, y1, w, z0=0.0, z1=None, depth=60.0, mat="ROAD", mirror=True, walk=True,
                  level=0, thick=None, sym=None):
        """太い線分（道・斜路・橋の床）。z0 → z1 で坂。thick を与えると床の厚み（橋）。
           🔴 既定の mirror=True は左右（x）の写し（旧い呼び方）。新盤面では sym を明示する"""
        z1 = z0 if z1 is None else z1
        seen = set()
        for sx, sy, suf in _variants(_sym(sym, mirror)):
            ax, ay, bx, by = sx * x0, sy * y0, sx * x1, sy * y1
            key = tuple(sorted([(round(ax, 2), round(ay, 2)), (round(bx, 2), round(by, 2))]))
            if key in seen:
                continue
            seen.add(key)
            dx, dy = bx - ax, by - ay
            L = math.hypot(dx, dy)
            nx, ny = -dy / L * w / 2, dx / L * w / 2
            pts = [(ax - nx, ay - ny), (bx - nx, by - ny), (bx + nx, by + ny), (ax + nx, ay + ny)]

            def zf(x, y, ax=ax, ay=ay, dx=dx, dy=dy, L=L):
                t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / (L * L)))
                return z0 + (z1 - z0) * t
            zb = (lambda x, y, zf=zf: zf(x, y) - thick) if thick else (min(z0, z1) - depth)
            self._top_side_poly(mat, pts, zf, zb)
            self._deck("line", name + suf, (ax, ay, bx, by, w), zf, mat, walk, level)

    def deck_poly(self, name, pts, z=0.0, depth=60.0, mat="FLOOR", mirror=False, walk=True, level=0, thick=None, sym=None):
        seen = set()
        for sx, sy, suf in _variants(_sym(sym, mirror)):
            pp = _ccw([(sx * x, sy * y) for x, y in pts])
            key = tuple(sorted((round(x, 2), round(y, 2)) for x, y in pp))
            if key in seen:
                continue
            seen.add(key)
            self._top_side_poly(mat, pp, z, (z - thick) if thick else (z - depth))
            self._deck("poly", name + suf, pp, (lambda x, y, v=z: v), mat, walk, level)

    # ------------------------------------------------ 立つ物
    def box(self, name, cx, cy, L, T, h, yaw=0.0, z=0.0, mat="WALL", mirror=True, solid=True, sym=None):
        seen = set()
        call = self._box_calls.get(name, 0)          # 🔴 C-4H: 同じ名前の box() の何回目か（写しどうしは同じ番号）
        self._box_calls[name] = call + 1
        for sx, sy, suf in _variants(_sym(sym, mirror)):
            x0, y0 = sx * cx, sy * cy
            yw = _map_ang(yaw, sx, sy)
            key = (round(x0, 2), round(y0, 2), round(yw % 180.0, 1))
            if key in seen:
                continue
            seen.add(key)
            c, s = math.cos(math.radians(yw)), math.sin(math.radians(yw))
            loc = [(-L / 2, -T / 2), (L / 2, -T / 2), (L / 2, T / 2), (-L / 2, T / 2)]
            pts = _ccw([(x0 + u * c - v * s, y0 + u * s + v * c) for u, v in loc])
            _m0 = self.M.get(mat)
            _i0 = (len(_m0.I) // 3) if _m0 is not None else 0
            self._top_side_poly(mat, pts, z + h, z)
            self.boxes.append({"name": name + suf, "base": name, "call": call, "var": suf, "x": x0, "y": y0, "z": z, "yaw": yw % 360.0, "L": L, "T": T, "H": h,
                               "cls": mat, "ctx": (self._ctx or {}).get("kind"), "i0": _i0, "i1": (len(_m0.I) // 3) if _m0 is not None else 0})
            if solid:
                self.solids.append({"name": name + suf, "pts": pts, "z0": z, "z1": z + h})
            self._record(name=name + suf, x=x0, y=y0, z=z, yaw=yw % 360.0, L=L, T=T, H=h, mx=sx, my=sy, src="box", cls=mat)

    def arc_boxes(self, name, cx, cy, r, a0, a1, n, L, T, h, z=0.0, mat="WALL", mirror=False, sym=None):
        for k in range(n):
            a = math.radians(a0 + (a1 - a0) * (k + 0.5) / n)
            self.box("%s_%02d" % (name, k), cx + r * math.cos(a), cy + r * math.sin(a), L, T, h,
                     math.degrees(a) + 90.0, z, mat, mirror=mirror, sym=sym)

    def pillar(self, name, cx, cy, r, h, z=0.0, sides=6, tip=0.0, mat="TRIM", mirror=True, solid=True, sym=None):
        """柱（多角柱。tip > 0 で先を尖らせる）"""
        seen = set()
        for sx, sy, suf in _variants(_sym(sym, mirror)):
            x0, y0 = sx * cx, sy * cy
            if (round(x0, 2), round(y0, 2)) in seen:
                continue
            seen.add((round(x0, 2), round(y0, 2)))
            G.crystal(self._mesh(mat), x0, y0, z, h, r, 0.0, 0.0, sides=sides, tip=tip if tip > 0 else 0.0001)
            self._record(name=name + suf, x=x0, y=y0, z=z, yaw=0.0, L=2 * r, T=2 * r, H=h, mx=sx, my=sy, src="pillar", cls=mat, r=r, sides=sides)
            if solid:
                pts = [(x0 + r * math.cos(2 * math.pi * k / sides), y0 + r * math.sin(2 * math.pi * k / sides)) for k in range(sides)]
                self.solids.append({"name": name + suf, "pts": pts, "z0": z, "z1": z + h})

    def crystal_cluster(self, name, cx, cy, z, n, h_lo, h_hi, spread, seed, mat="CRYSTAL", mirror=True, tilt_max=28.0, sym=None):
        top = z
        seen = set()
        for k, (sx, sy, suf) in enumerate(_variants(_sym(sym, mirror))):
            x0, y0 = sx * cx, sy * cy
            if (round(x0, 2), round(y0, 2)) in seen:
                continue
            seen.add((round(x0, 2), round(y0, 2)))
            top = G.crystal_cluster(self.M[mat], x0, y0, z, n, h_lo, h_hi, spread, G.Rng(seed), tilt_max)
        return top

    def core_spire(self, cx, cy, z, h, r_base, n_ring, seed, mat="CORE", sym=None):
        """コアの結晶の山（中心の 1 本が最も高く、周りの輪が外へ傾いて低くなる）。sym="xy" で 1/4 を作って写す（形の対称）"""
        rng = G.Rng(seed)
        m = self.M[mat]
        G.crystal(m, cx, cy, z - 1.0, h, h * 0.075, 0.0, 0.0, sides=6, tip=0.32)
        span = 90.0 if sym == "xy" else 360.0
        for ring, (rr, hk, nk) in enumerate(((r_base * 0.35, 0.78, n_ring), (r_base * 0.62, 0.56, int(n_ring * 1.5)), (r_base * 0.9, 0.34, n_ring * 2))):
            nq = max(1, int(round(nk * span / 360.0)))
            for k in range(nq):
                a = math.radians(span * (k + 0.5 + rng.r(-0.3, 0.3)) / nq)
                d = rr * rng.r(0.85, 1.1)
                hh = h * hk * rng.r(0.8, 1.15)
                rad, tl, yj = hh * rng.r(0.07, 0.1), rng.r(6, 14) + ring * 6, rng.r(-15, 15)
                for sx, sy, _ in (_variants("xy") if sym == "xy" else [(1, 1, "")]):
                    x, y = sx * d * math.cos(a), sy * d * math.sin(a)
                    G.crystal(m, cx + x, cy + y, z - 1.0, hh, rad, tl, _map_ang(math.degrees(a) + yj, sx, sy), sides=6, tip=0.3)
        self.solids.append({"name": "core", "pts": [(cx + r_base * 0.5 * math.cos(2 * math.pi * k / 8), cy + r_base * 0.5 * math.sin(2 * math.pi * k / 8)) for k in range(8)],
                            "z0": z, "z1": z + h, "core": True})
        self.core = {"x": cx, "y": cy, "z": z, "h": h}

    def glow_line(self, x0, y0, x1, y1, z, w=0.35, mat="GLOW_W", mirror=True, lift=0.06, sym=None):
        seen = set()
        for sx, sy, suf in _variants(_sym(sym, mirror)):
            ax, ay, bx, by = sx * x0, sy * y0, sx * x1, sy * y1
            key = tuple(sorted([(round(ax, 2), round(ay, 2)), (round(bx, 2), round(by, 2))]))
            if key in seen:
                continue
            seen.add(key)
            dx, dy = bx - ax, by - ay
            L = math.hypot(dx, dy)
            nx, ny = -dy / L * w / 2, dx / L * w / 2
            pts = _ccw([(ax - nx, ay - ny), (bx - nx, by - ny), (bx + nx, by + ny), (ax + nx, ay + ny)])
            zz = z + lift
            for tri in _ear_clip(pts):
                a, b, c = (pts[i] for i in tri)
                self.M[mat].tri_flat((a[0], a[1], zz), (b[0], b[1], zz), (c[0], c[1], zz))

    def glow_arc(self, cx, cy, r, a0, a1, z, w=0.35, mat="GLOW_W", mirror=False, step_deg=2.0, lift=0.06, sym=None):
        seen = set()
        for sx, sy, suf in _variants(_sym(sym, mirror)):
            x0, y0 = sx * cx, sy * cy
            b0, b1 = _map_arc(a0, a1, sx, sy)
            key = (round(x0, 2), round(y0, 2), round(b0 % 360, 2), round(b1 - b0, 2))
            if key in seen:
                continue
            seen.add(key)
            n = max(2, int(math.ceil((b1 - b0) / step_deg)))
            for k in range(n):
                t0, t1 = math.radians(b0 + (b1 - b0) * k / n), math.radians(b0 + (b1 - b0) * (k + 1) / n)
                i0 = (x0 + (r - w / 2) * math.cos(t0), y0 + (r - w / 2) * math.sin(t0), z + lift)
                o0 = (x0 + (r + w / 2) * math.cos(t0), y0 + (r + w / 2) * math.sin(t0), z + lift)
                o1 = (x0 + (r + w / 2) * math.cos(t1), y0 + (r + w / 2) * math.sin(t1), z + lift)
                i1 = (x0 + (r - w / 2) * math.cos(t1), y0 + (r - w / 2) * math.sin(t1), z + lift)
                self.M[mat].quad_flat(i0, o0, o1, i1)

    def torus(self, cx, cy, z, R, r_tube, mat="GLOW_V", seg=120, sides=8):
        """円環（管）= 空の光の輪。横から見ても消えない（glow_arc は平らな輪で、低い視点では縁しか見えない）"""
        m = self.M[mat]
        P = []
        for i in range(seg):
            u = 2 * math.pi * i / seg
            cu, su = math.cos(u), math.sin(u)
            row = []
            for j in range(sides):
                v = 2 * math.pi * j / sides
                row.append((cx + (R + r_tube * math.cos(v)) * cu, cy + (R + r_tube * math.cos(v)) * su, z + r_tube * math.sin(v)))
            P.append(row)
        for i in range(seg):
            i2 = (i + 1) % seg
            for j in range(sides):
                j2 = (j + 1) % sides
                m.quad_flat(P[i][j], P[i2][j], P[i2][j2], P[i][j2])

    def waterfall(self, x, y, z_top, z_bot, w, yaw, mirror=True, sym=None):
        seen = set()
        for sx, sy, suf in _variants(_sym(sym, mirror)):
            x0, y0 = sx * x, sy * y
            if (round(x0, 2), round(y0, 2)) in seen:
                continue
            seen.add((round(x0, 2), round(y0, 2)))
            yw = _map_ang(yaw, sx, sy)
            c, s = math.cos(math.radians(yw)), math.sin(math.radians(yw))
            p, q = (x0 - w / 2 * c, y0 - w / 2 * s), (x0 + w / 2 * c, y0 + w / 2 * s)
            self._mesh("WATER").quad_flat((p[0], p[1], z_bot), (q[0], q[1], z_bot), (q[0], q[1], z_top), (p[0], p[1], z_top))   # C-2N-F: 置く物の文脈なら PX へ（滝 = 地面と一緒に取り除く）

    def piers(self, x0, y0, x1, y1, z_top, z_bot, spacing, w, T=None, mirror=True, mat="PIER", sym=None):
        L = math.hypot(x1 - x0, y1 - y0)
        n = max(1, int(L // spacing))
        yaw = math.degrees(math.atan2(y1 - y0, x1 - x0)) + 90.0
        for k in range(1, n + 1):
            t = k * spacing / L
            if t >= 1.0:
                break
            self.box("pier", x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, w, T or w * 0.6, z_top - z_bot, yaw, z_bot, mat,
                     mirror=mirror, solid=False, sym=sym)

    def cloud(self, z=-45.0, size=14000.0):
        h = size / 2
        self.M["CLOUD"].quad_flat((-h, -h, z), (h, -h, z), (h, h, z), (-h, h, z))

    def rim_ring(self, R, n, offset, top, w, d, z_bot, seed, tiers=2, mat="ROCK", sym=None, slot=None):
        """円い台地の縁の岩（R = 台地の縁の半径・offset = 縁から外が正）。sym = "y" / "x" / "xy" で鏡映に置く（光の公平の計器を濁さない）
           🔴 C-2N-D: slot = 置く物の種類（"rim_rock"）なら、岩 1 つごとに置く物の一覧へ記録し、仮の形は PX へ（乱数の列は変えない = 位置は前と同じ）"""
        rng = G.Rng(seed)
        span = {None: 360.0, "x": 180.0, "y": 180.0, "xy": 90.0}[sym]
        a0 = {None: 0.0, "x": -90.0, "y": 0.0, "xy": 0.0}[sym]
        nn = max(1, int(round(n * span / 360.0)))
        for k in range(nn):
            a = math.radians(a0 + span * (k + 0.5 + rng.r(-0.35, 0.35)) / nn)
            rr = R + rng.r(*offset)
            tp, ww, dd, yj = rng.r(*top), rng.r(*w), rng.r(*d), rng.r(-20, 20)
            st = rng.state if hasattr(rng, "state") else None
            for sx, sy, suf in _variants(sym):
                x, y = sx * rr * math.cos(a), sy * rr * math.sin(a)
                yaw = math.degrees(math.atan2(y, x)) + yj
                if slot:
                    with self.slot(slot):
                        G.rock_tiered(self._mesh(mat), x, y, z_bot, tp, ww, dd, yaw, G.Rng(seed * 131 + k), tiers)
                        # 資産の箱 = 岩の足跡（ww × dd）・頂 tp・底 z_bot（雲海）。資産の種類・向き・大きさは export が決める（設計は置き場だけ）
                        self._record(name="rim_rock_%d_%02d%s" % (seed, k, suf), x=x, y=y, z=z_bot, yaw=yaw % 360.0, L=ww, T=dd, H=tp - z_bot,
                                     mx=sx, my=sy, src="rim_ring", cls=mat, ring=seed, k=k, z_top=tp, tiers=tiers)
                else:
                    G.rock_tiered(self.M[mat], x, y, z_bot, tp, ww, dd, yaw, G.Rng(seed * 131 + k), tiers)

    def rim_crystals(self, R, n, offset, h, n_per, seed, z=0.0, mat="CRYSTAL", skip_axes=(), sym=None):
        rng = G.Rng(seed)
        out = []
        span = {None: 360.0, "x": 180.0, "y": 180.0, "xy": 90.0}[sym]
        a0 = {None: 0.0, "x": -90.0, "y": 0.0, "xy": 0.0}[sym]
        nn = max(1, int(round(n * span / 360.0)))
        for k in range(nn):
            a = math.radians(a0 + span * (k + 0.5 + rng.r(-0.3, 0.3)) / nn)
            rr = R + rng.r(*offset)
            npk = int(rng.r(*n_per))
            for sx, sy, _ in _variants(sym):
                x, y = sx * rr * math.cos(a), sy * rr * math.sin(a)
                ad = math.degrees(math.atan2(y, x))
                if any(abs(((ad - s_ + 180) % 360) - 180) < 14 for s_ in skip_axes):
                    continue
                G.crystal_fan(self.M[mat], x, y, z, npk, h[0], h[1], ad, G.Rng(seed * 97 + k))
                out.append((x, y))
        return out

    def far_ring(self, name, r_in, r_out, base_z, peak_lo, peak_hi, n_theta, n_r, seed, mat="RIDGE1", notch=False, sym=None):
        """遠景の山並みの輪。sym="y" で北半分を作って南へ鏡映（陣営の光の公平の計器を濁さない）"""
        m, info = G.ridge_ring2(name, r_in, r_out, base_z, peak_lo, peak_hi, n_theta, n_r, seed,
                                notch_axes=(0.0, 180.0), notch_in=22.0, notch_out=45.0, notch_min=(0.1 if notch else 1.0))
        dst = self.M[mat]
        if sym == "y":
            for t in range(0, len(m.I), 3):
                a, b, c = (m.P[m.I[t + k]] for k in range(3))
                if (a[1] + b[1] + c[1]) / 3.0 >= 0.0:
                    dst.tri_flat(a, b, c)
                    dst.tri_flat((c[0], -c[1], c[2]), (b[0], -b[1], b[2]), (a[0], -a[1], a[2]))
            return info
        k0 = len(dst.P)
        dst.P += m.P
        dst.N += m.N
        dst.I += [i + k0 for i in m.I]
        return info

    # ------------------------------------------------ 陣営の写し
    def _team_xy(self, x, y):
        return (-x, y) if self.team_mirror == "x" else (x, -y)

    def _team_yaw(self, yaw):
        return (180.0 - yaw) if self.team_mirror == "x" else (-yaw)

    # ------------------------------------------------ 場所・灯・框
    def light(self, name, x, y, z, rgb, watts, radius=0.0, mirror=False, rgb_b=None, sym=None):
        """点光。mirror=True は陣営の写し（rgb_b = 相手の色）。sym は形の写し（同じ色）"""
        self.lights.append({"name": name, "x": x, "y": y, "z": z, "rgb": rgb, "w": watts, "r": radius})
        if mirror:
            tx, ty = self._team_xy(x, y)
            if (abs(tx - x) > 1e-6 or abs(ty - y) > 1e-6):
                self.lights.append({"name": name + "_B", "x": tx, "y": ty, "z": z, "rgb": rgb_b or rgb, "w": watts, "r": radius})
        if sym:
            for sx, sy, suf in _variants(sym)[1:]:
                self.lights.append({"name": name + suf, "x": sx * x, "y": sy * y, "z": z, "rgb": rgb, "w": watts, "r": radius})

    def site(self, name, kind, x, y, team="N", label=None, mirror=False, label_b=None, sym=None):
        self.sites.append({"name": name, "kind": kind, "x": x, "y": y, "team": team, "label": label or name})
        if mirror:
            tx, ty = self._team_xy(x, y)
            if abs(tx - x) > 1e-6 or abs(ty - y) > 1e-6:
                tb = {"A": "B", "B": "A"}.get(team, team)
                self.sites.append({"name": name + "_B", "kind": kind, "x": tx, "y": ty, "team": tb, "label": label_b or (label or name)})
        if sym:
            for sx, sy, suf in _variants(sym)[1:]:
                self.sites.append({"name": name + suf, "kind": kind, "x": sx * x, "y": sy * y, "team": team, "label": label or name})

    def spawn(self, team, x, y, yaw):
        self.spawns.append({"team": team, "x": x, "y": y, "yaw": yaw})
        tx, ty = self._team_xy(x, y)
        self.spawns.append({"team": {"A": "B", "B": "A"}[team], "x": tx, "y": ty, "yaw": self._team_yaw(yaw)})

    def route(self, name, pts, kind="main", spawn="base"):
        """A 側（青）の道のり（出撃点 → 制圧エリアの縁）。pts = [(x, y, z)]。B 側（赤）は陣営の写しで自動"""
        self.routes.append({"name": name, "team": "A", "pts": [tuple(p) for p in pts], "kind": kind, "spawn": spawn})
        self.routes.append({"name": name, "team": "B", "pts": [(*self._team_xy(p[0], p[1]), p[2]) for p in pts], "kind": kind, "spawn": spawn})

    def drive_cam(self, name, x, y, yaw, z_floor=None, label="", pair=True, side=None):
        """走行の框: 機体の位置 (x, y)・向き yaw（度・x 東が 0°・反時計回り）。カメラ = 3m 後ろ・床 + 1.45m・俯角 −8°・水平画角 88°。
           pair=True で、相手の陣営の対応する位置（陣営の写し）の框 name + "R" も作る（光の公平の計器）。side = "W" / "E" など（左右のレーンの明るさの比べ）"""
        def one(nm, x, y, yaw, lab, team):
            zf = self.floor_z(x, y) if z_floor is None else z_floor
            a = math.radians(yaw)
            cx, cy = x - CAM_BACK * math.cos(a), y - CAM_BACK * math.sin(a)
            self.cams.append({"name": nm, "kind": "drive", "loc": [cx, cy, zf + CAM_H], "pitch": CAM_PITCH, "yaw": yaw,
                              "hfov": CAM_HFOV, "machine": [x, y, zf], "label": lab, "team": team, "side": side})
        one(name, x, y, yaw, label, "A")
        if pair:
            tx, ty = self._team_xy(x, y)
            one(name + "R", tx, ty, self._team_yaw(yaw), (label + "（相手の陣営の対応する位置）") if label else "", "B")

    def free_cam(self, name, loc, pitch, yaw, hfov, kind="aerial", ortho=None):
        self.cams.append({"name": name, "kind": kind, "loc": list(loc), "pitch": pitch, "yaw": yaw, "hfov": hfov, "ortho": ortho})

    # ------------------------------------------------ ラスタ（面積・高さ）
    def raster(self, res=1.0):
        xs, ys = [], []
        for d in self.decks:
            g = d["geom"]
            if d["kind"] == "disc":
                xs += [g[0] - g[2], g[0] + g[2]]; ys += [g[1] - g[2], g[1] + g[2]]
            elif d["kind"] == "ring":
                xs += [g[0] - g[3], g[0] + g[3]]; ys += [g[1] - g[3], g[1] + g[3]]
            elif d["kind"] == "line":
                xs += [g[0] - g[4], g[2] + g[4], g[0] + g[4], g[2] - g[4]]; ys += [g[1] - g[4], g[3] + g[4], g[1] + g[4], g[3] - g[4]]
            else:
                xs += [p[0] for p in g]; ys += [p[1] for p in g]
        x0, x1, y0, y1 = math.floor(min(xs)) - 2, math.ceil(max(xs)) + 2, math.floor(min(ys)) - 2, math.ceil(max(ys)) + 2
        nx, ny = int((x1 - x0) / res), int((y1 - y0) / res)
        X, Y = np.meshgrid(x0 + (np.arange(nx) + 0.5) * res, y0 + (np.arange(ny) + 0.5) * res)
        top = np.full((ny, nx), -1e9)
        bot = np.full((ny, nx), 1e9)
        cnt = np.zeros((ny, nx), np.int16)
        cls = np.full((ny, nx), "", dtype=object)
        for d in self.decks:
            if not d["walk"]:
                continue
            g = d["geom"]
            if d["kind"] == "disc":
                msk = (X - g[0]) ** 2 + (Y - g[1]) ** 2 <= g[2] ** 2
                Z = np.full(X.shape, d["z"](g[0], g[1]))
            elif d["kind"] == "ring":
                R = np.hypot(X - g[0], Y - g[1])
                A = (np.degrees(np.arctan2(Y - g[1], X - g[0])) - g[4]) % 360.0
                msk = (R >= g[2]) & (R <= g[3]) & (A <= (g[5] - g[4]) + 1e-6)
                Z = np.full(X.shape, d["z"](g[0], g[1]))
            elif d["kind"] == "line":
                ax, ay, bx, by, w = g
                dx, dy = bx - ax, by - ay
                L2 = dx * dx + dy * dy
                t = ((X - ax) * dx + (Y - ay) * dy) / L2
                px, py = ax + t * dx, ay + t * dy
                msk = (t >= 0) & (t <= 1) & (np.hypot(X - px, Y - py) <= w / 2)
                tt = np.clip(t, 0, 1)
                z0, z1 = d["z"](ax, ay), d["z"](bx, by)
                Z = z0 + (z1 - z0) * tt
            else:
                msk = _poly_mask(X, Y, g)
                Z = np.full(X.shape, d["z"](g[0][0], g[0][1]))
            cnt += msk.astype(np.int16)
            bot = np.where(msk & (Z < bot), Z, bot)
            upd = msk & (Z > top)
            top = np.where(upd, Z, top)
            cls = np.where(upd, d["mat"], cls)
        self._R = {"x0": x0, "y0": y0, "res": res, "top": top, "bot": bot, "cnt": cnt, "cls": cls, "nx": nx, "ny": ny}
        return self._R

    def floor_z(self, x, y):
        R = getattr(self, "_R", None) or self.raster()
        i, j = int((x - R["x0"]) / R["res"]), int((y - R["y0"]) / R["res"])
        z = R["top"][j, i] if 0 <= i < R["nx"] and 0 <= j < R["ny"] else -1e9
        return float(z) if z > -1e8 else 0.0

    # ------------------------------------------------ 出す
    def export(self, out_dir):
        os.makedirs(out_dir, exist_ok=True)
        glbs = []
        mk = G.Mesh("MARKER")
        mk.add_marker(100.0, 200.0, 30.0, s=3.0)
        mk.write_glb(os.path.join(out_dir, "MARKER.glb"))
        glbs.append({"cls": "MARKER", "path": os.path.join(out_dir, "MARKER.glb"), "tris": 4})
        for c, m in self.M.items():
            if c == "MARKER" or not m.I:
                continue
            p = os.path.join(out_dir, c + ".glb")
            info = m.write_glb(p)
            glbs.append({"cls": c, "path": p, "tris": info["tris"], "uvs": int(info.get("uvs") or 0)})   # 🔴 C-2N-G: 結晶の芯の軸（TEXCOORD）を書いた頂点の数
        man = {"name": self.name, "title": self.title, "glbs": glbs, "lights": self.lights, "cams": self.cams,
               "look": self.look, "sites": self.sites, "spawns": self.spawns, "labels": self.labels, "facts": self.facts,
               "team_mirror": self.team_mirror, "core": getattr(self, "core", None), "marker": [100.0, 200.0, 30.0]}
        io.open(os.path.join(out_dir, "manifest.json"), "w", encoding="utf-8").write(json.dumps(man, ensure_ascii=False, indent=1))
        return man

    def numbers(self, compare=None):
        """ゲーム性の数 + 逆光（経路の向きに太陽が画面に入る道のりの割合）"""
        R = getattr(self, "_R", None) or self.raster()
        res = R["res"]
        walk = R["top"] > -1e8
        area = float(walk.sum()) * res * res
        multi = float(((R["cnt"] >= 2) & ((R["top"] - R["bot"]) > 2.0)).sum()) * res * res   # 立体の重なり（高さが 2m 以上違う走れる面が上下に重なる）
        ys, xs = np.nonzero(walk)
        bbox = (R["x0"] + xs.min() * res, R["x0"] + (xs.max() + 1) * res, R["y0"] + ys.min() * res, R["y0"] + (ys.max() + 1) * res)
        ov = getattr(self, "num_override", None) or {}
        if "area" in ov:
            area = float(ov["area"])
        out = {"name": self.name, "area": area, "area_overlap": multi, "bbox": bbox, "routes": [], "per_machine": area / 10.0,
               "override": ov.get("note", "")}
        if self.plaza:
            cx, cy, r = self.plaza
            pm = walk & ((np.hypot(*np.meshgrid(R["x0"] + (np.arange(R["nx"]) + 0.5) * res - cx,
                                                 R["y0"] + (np.arange(R["ny"]) + 0.5) * res - cy)) <= r))
            out["plaza_area"] = float(ov.get("plaza_area", float(pm.sum()) * res * res))
            out["plaza_per_machine"] = out["plaza_area"] / 10.0
        sun_az, sun_el = float(self.look.get("sun_az", 180.0)), float(self.look.get("sun_el", 20.0))
        sun_in_frame_el = sun_el < CAM_TOP_EL and sun_el > CAM_PITCH - (CAM_TOP_EL - CAM_PITCH)
        sun_in_frame_el_b = sun_el < CAM_TOP_EL_BOOST

        def on_walk(x, y):
            i, j = int((x - R["x0"]) / res), int((y - R["y0"]) / res)
            return 0 <= i < R["nx"] and 0 <= j < R["ny"] and R["top"][j, i] > -1e8
        center = None
        for rt in self.routes:
            P = rt["pts"]
            L, smax, Lsun, Lsun_b = 0.0, 0.0, 0.0, 0.0
            n_s, n_off, first_off = 0, 0, None
            for a, b in zip(P, P[1:]):
                h = math.hypot(b[0] - a[0], b[1] - a[1])
                v = abs(b[2] - a[2])
                seg = math.hypot(h, v)
                L += seg
                for k in range(int(h // 1.0) + 1):
                    t = min(1.0, k / max(h, 1e-6))
                    px, py = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
                    n_s += 1
                    if not on_walk(px, py):
                        n_off += 1
                        if first_off is None:
                            first_off = (round(px, 1), round(py, 1))
                if h > 0:
                    smax = max(smax, math.degrees(math.atan2(v, h)))
                    hd = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
                    off = abs(((hd - sun_az + 180.0) % 360.0) - 180.0)
                    if sun_in_frame_el and off < CAM_HFOV / 2 + 2.0:
                        Lsun += seg
                    if sun_in_frame_el_b and off < CAM_HFOV_BOOST / 2 + 2.0:
                        Lsun_b += seg
            rows = []
            for nm, v, acc in ROLES:
                t = L / v + v / (2 * acc)
                D = RESPAWN_S + t
                rows.append({"role": nm, "travel": t, "travel_meas": t * OVERHEAD, "D": D, "D_meas": RESPAWN_S + t * OVERHEAD})
            r = {"name": rt["name"], "team": rt["team"], "kind": rt["kind"], "spawn": rt["spawn"], "L": L, "slope_max": smax, "roles": rows,
                 "sun_in_frame_frac": Lsun / L if L > 0 else 0.0, "sun_in_frame_frac_boost": Lsun_b / L if L > 0 else 0.0,
                 "off_walk_frac": n_off / max(n_s, 1), "first_off": first_off}
            out["routes"].append(r)
            if rt["kind"] == "main" and rt["team"] == "A" and center is None:
                center = L
        for r in out["routes"]:
            r["vs_center"] = (r["L"] / center - 1.0) if center else None
        sym = []
        names = sorted(set(r["name"] for r in out["routes"]))
        for nm in names:
            a = [r for r in out["routes"] if r["name"] == nm and r["team"] == "A"]
            b = [r for r in out["routes"] if r["name"] == nm and r["team"] == "B"]
            if a and b:
                sym.append({"name": nm, "A": a[0]["L"], "B": b[0]["L"], "diff": b[0]["L"] / a[0]["L"] - 1.0,
                            "sunA": a[0]["sun_in_frame_frac"], "sunB": b[0]["sun_in_frame_frac"],
                            "sunA_b": a[0]["sun_in_frame_frac_boost"], "sunB_b": b[0]["sun_in_frame_frac_boost"]})
        out["symmetry"] = sym
        out["sun"] = {"az": sun_az, "el": sun_el, "can_enter_frame": sun_in_frame_el, "frame_top_el": CAM_TOP_EL,
                      "can_enter_frame_boost": sun_in_frame_el_b, "frame_top_el_boost": CAM_TOP_EL_BOOST}
        return out


def numbers_text(N, compare=None):
    L = []
    L.append("[C2N-N] %s ｜ 外形 x %.0f〜%.0f・y %.0f〜%.0f（%.0f × %.0f m）｜ 走れる面 %.0f m²（うち上下に重なる面 %.0f m²）｜ 1 機 %.0f m²（10 機）" % (
        N["name"], *N["bbox"], N["bbox"][1] - N["bbox"][0], N["bbox"][3] - N["bbox"][2], N["area"], N["area_overlap"], N["per_machine"]))
    if N.get("override"):
        L.append("  （%s）" % N["override"])
    if "plaza_area" in N:
        L.append("  主戦場（コアの広場）%.0f m² ｜ 10 機で 1 機 %.0f m²" % (N["plaza_area"], N["plaza_per_machine"]))
    L.append("  経路（出撃点 → 制圧エリアの縁）・到達 = L/v + v/(2a)（括弧 = 盤面 A の実測の倍率 ×%.3f）・復帰 D = %.0fs + 到達・帯 %.1f〜%.1fs" % (OVERHEAD, RESPAWN_S, *BAND))
    for r in N["routes"]:
        if r["team"] != "A":
            continue
        ds = " / ".join("%.1f(%.1f)" % (x["D"], x["D_meas"]) for x in r["roles"])
        lo_ok = r["roles"][0]["D"] >= BAND[0]
        hi_ok = r["roles"][-1]["D"] <= BAND[1]
        band = ("✅" if lo_ok and hi_ok else ("🔴 下限" if not lo_ok else "🔴 上限")) if r["spawn"] == "base" else "対象外（前進した出撃 = 取った側の利・拠点の帯は当てない）"
        L.append("    %-14s [%s・%s] %6.1f m（中央比 %s）・最大勾配 %.1f° ｜ D（A/O/S/D）%s ｜ 帯 %s%s" % (
            r["name"], r["kind"], r["spawn"], r["L"], ("%+.0f%%" % (100 * r["vs_center"])) if r["vs_center"] is not None else "—",
            r["slope_max"], ds, band,
            ("" if r["off_walk_frac"] == 0 else " ｜ 🔴 走れる面の外を通る %.1f%%（最初 %s）" % (100 * r["off_walk_frac"], r["first_off"]))))
    for s in N["symmetry"]:
        L.append("    対称 %-14s 青 %.1f / 赤 %.1f m（%+.2f%%）｜ 太陽が画面に入る道のり 青 %.0f%% / 赤 %.0f%%（加速時の画角 108°: %.0f%% / %.0f%%）" % (
            s["name"], s["A"], s["B"], 100 * s["diff"], 100 * s["sunA"], 100 * s["sunB"], 100 * s["sunA_b"], 100 * s["sunB_b"]))
    sn = N.get("sun")
    if sn:
        L.append("  太陽 方位 %.1f°（x 東が 0°・反時計回り = 180° が西）・仰角 %.1f° ｜ 走行の画面の上端 +%.1f°（加速時 +%.1f°）= 太陽が画面に入りうる: %s / 加速時 %s" % (
            sn["az"], sn["el"], sn["frame_top_el"], sn["frame_top_el_boost"],
            "はい（向き次第）" if sn["can_enter_frame"] else "いいえ（どの向きでも画面の上端より上）",
            "はい（向き次第）" if sn["can_enter_frame_boost"] else "いいえ"))
    return "\n".join(L)


# ---------------------------------------------------------------- 幾何の道具
def _ccw(pts):
    s = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))
    return list(pts) if s > 0 else list(pts)[::-1]


def _ear_clip(pts):
    """単純な多角形（反時計回り）の三角形分割。戻り = 頂点の番号の 3 つ組"""
    idx = list(range(len(pts)))
    tris = []

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    def inside(p, a, b, c):
        return cross(a, b, p) >= 0 and cross(b, c, p) >= 0 and cross(c, a, p) >= 0
    guard = 0
    while len(idx) > 3 and guard < 10000:
        guard += 1
        n = len(idx)
        for k in range(n):
            i0, i1, i2 = idx[(k - 1) % n], idx[k], idx[(k + 1) % n]
            a, b, c = pts[i0], pts[i1], pts[i2]
            if cross(a, b, c) <= 1e-9:
                continue
            if any(inside(pts[j], a, b, c) for j in idx if j not in (i0, i1, i2)):
                continue
            tris.append((i0, i1, i2))
            idx.pop(k)
            break
        else:
            break
    if len(idx) == 3:
        tris.append(tuple(idx))
    return tris


def _poly_mask(X, Y, pts):
    inside = np.zeros(X.shape, bool)
    n = len(pts)
    for i in range(n):
        (x1, y1), (x2, y2) = pts[i], pts[(i + 1) % n]
        cond = ((y1 > Y) != (y2 > Y)) & (X < (x2 - x1) * (Y - y1) / ((y2 - y1) if y2 != y1 else 1e-12) + x1)
        inside ^= cond
    return inside


# ---------------------------------------------------------------- 框の投影（Blender のカメラと同じ式）
def cam_basis(c):
    p, y = math.radians(c["pitch"]), math.radians(c["yaw"])
    fwd = (math.cos(p) * math.cos(y), math.cos(p) * math.sin(y), math.sin(p))
    right = (math.sin(y), -math.cos(y), 0.0)
    up = (right[1] * fwd[2] - right[2] * fwd[1], right[2] * fwd[0] - right[0] * fwd[2], right[0] * fwd[1] - right[1] * fwd[0])
    return fwd, right, up


def project(c, pt, W, H):
    fwd, right, up = cam_basis(c)
    d = [pt[i] - c["loc"][i] for i in range(3)]
    zf = sum(d[i] * fwd[i] for i in range(3))
    if zf <= 0.01:
        return None
    if c.get("ortho"):
        s = c["ortho"]
        xn = sum(d[i] * right[i] for i in range(3)) / (s / 2)
        yn = sum(d[i] * up[i] for i in range(3)) / (s / 2 * H / W)
    else:
        th = math.tan(math.radians(c["hfov"]) / 2)
        xn = sum(d[i] * right[i] for i in range(3)) / zf / th
        yn = sum(d[i] * up[i] for i in range(3)) / zf / (th * H / W)
    return ((xn + 1) / 2 * W, (1 - yn) / 2 * H)


def fit_oblique(R_board, hfov=60.0, W=1600, H=900, yaw=90.0, cx=0.0, cy=0.0, want=(0.80, 0.28, 0.12), wfrac=0.92, ry=None):
    """v3 と同じ構図の斜めの框を探す: 盤面の手前の縁が画面の want[0]・奥の縁が want[1]・地平が want[2] の高さ（上から）・
       盤面の幅（±R_board）が画面の wfrac。南から北を見る（yaw 90°）。ry = 盤面の南北の半分（既定 = R_board）"""
    RY = ry if ry else R_board
    best = None
    for pitch in np.arange(-10.0, -40.0, -0.5):
        th = math.tan(math.radians(hfov) / 2)
        tv = th * H / W
        hz = 0.5 - math.tan(math.radians(-pitch)) / tv / 2
        if abs(hz - want[2]) > 0.06:
            continue
        for dist in np.arange(0.8, 4.0, 0.02) * RY:
            for hgt in np.arange(0.2, 1.6, 0.02) * RY:
                c = {"loc": [cx, cy - dist, hgt], "pitch": float(pitch), "yaw": yaw, "hfov": hfov}
                pn = project(c, (cx, cy - RY, 0.0), W, H)
                pf = project(c, (cx, cy + RY, 0.0), W, H)
                pl = project(c, (cx - R_board, cy, 0.0), W, H)
                pr = project(c, (cx + R_board, cy, 0.0), W, H)
                if not (pn and pf and pl and pr):
                    continue
                e = (pn[1] / H - want[0]) ** 2 + (pf[1] / H - want[1]) ** 2 + ((pr[0] - pl[0]) / W - wfrac) ** 2 + (hz - want[2]) ** 2
                if best is None or e < best[0]:
                    best = (e, c)
    return best[1]
