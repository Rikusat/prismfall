# -*- coding: utf-8 -*-
"""
cc_scenery_gen.py — CORE CONQUEST の盤面の外の仮の形（山並みの輪・縁の岩・結晶の群れ）を手続き生成して glb に書く（C-2R）

  🔴 仮の形。最終の資産は Ric が AI で生成する（REPORT_C2R の発注表）。届いたら見た目だけ差し替える。
  🔴 numpy を使わない（UE の中の Python = 17_build_cc_basin.py からそのまま呼ぶため）。乱数は種で決まる = 何度作っても同じ形。
  座標: 盤面の座標（m・x 東・y 北・z 上）で作り、glTF へは (x, z, −y) で書く（右手系どうしの回転 = 三角形の向きはそのまま）。
        UE の glTF 取り込みは glTF の (x, y, z) を UE の (X, Z, Y)·100 へ写す（docs/13 §9.1「glTF +Y = UE +Z」）。
        🔴 この写像は推測で終えない: 各メッシュに盤面の外の深い所（雲の下）へ小さな「印」の四面体を入れ、
           取り込んだ後に 17 が最も低い頂点の X・Y の符号を確かめる（合わなければ止まる）。
  材は持たない（Blender = 形だけ と同じ。材と発光は UE の 17 が付ける）。
"""
import json
import math
import struct

# ---------------------------------------------------------------- 乱数とノイズ（種で決まる）


class Rng:
    """xorshift32。Python の random と違い、版が変わっても同じ列を返す"""

    def __init__(self, seed):
        self.s = (int(seed) * 2654435761 + 0x9E3779B9) & 0xFFFFFFFF or 1

    def u(self):
        s = self.s
        s ^= (s << 13) & 0xFFFFFFFF
        s ^= s >> 17
        s ^= (s << 5) & 0xFFFFFFFF
        self.s = s & 0xFFFFFFFF
        return self.s / 4294967296.0

    def r(self, a, b):
        return a + (b - a) * self.u()


def _hash2(ix, iy, seed):
    h = (ix * 374761393 + iy * 668265263 + seed * 2246822519) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFFFF) / float(0xFFFFFF)


def vnoise(x, y, seed):
    """2D の値ノイズ（0〜1・滑らか）"""
    ix, iy = math.floor(x), math.floor(y)
    fx, fy = x - ix, y - iy
    sx, sy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a = _hash2(ix, iy, seed)
    b = _hash2(ix + 1, iy, seed)
    c = _hash2(ix, iy + 1, seed)
    d = _hash2(ix + 1, iy + 1, seed)
    return (a + (b - a) * sx) + ((c + (d - c) * sx) - (a + (b - a) * sx)) * sy


def ridged(x, y, seed, octaves=5, lac=2.0, gain=0.5):
    """尾根のノイズ（0〜1・鋭い稜線）"""
    amp, f, s, norm = 1.0, 1.0, 0.0, 0.0
    for o in range(octaves):
        n = 1.0 - abs(2.0 * vnoise(x * f, y * f, seed + o * 101) - 1.0)
        s += n * n * amp
        norm += amp
        amp *= gain
        f *= lac
    return s / norm


# ---------------------------------------------------------------- メッシュ（盤面の座標の三角形の束）


class Mesh:
    def __init__(self, name):
        self.name = name
        self.P = []      # 頂点（盤面の座標 m）
        self.N = []      # 法線
        self.I = []      # 三角形（反時計回り = 外向き）
        self.C = []      # 🔴 C-2N-C: 頂点の色（任意 = 使ったメッシュだけ COLOR_0 を書く・使わないメッシュの glb は変わらない）
        self.UV = []     # 🔴 C-2N-G: 頂点の座標の組（任意 = 結晶の「芯」の軸: (o.x, o.y) → TEXCOORD_0 / (o.z, 軸の長さ) → TEXCOORD_1・盤面の座標 m）

    def tri_flat(self, a, b, c, cols=None, uvs=None):
        """面ごとの法線（角張った見え = 岩・結晶）。cols = 3 頂点の色 (r, g, b, a)（任意。結晶の根元 → 先端の段 = docs/80 §7.3）
           uvs = 3 頂点の座標の組 (u0, v0, u1, v1)（任意・C-2N-G = 結晶の芯の軸。色と同じ作法 = 使ったメッシュだけ書く）"""
        ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
        vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
        nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
        L = math.sqrt(nx * nx + ny * ny + nz * nz)
        if L < 1e-12:
            return
        n = (nx / L, ny / L, nz / L)
        k = len(self.P)
        self.P += [a, b, c]
        self.N += [n, n, n]
        self.I += [k, k + 1, k + 2]
        if cols is not None:
            if not self.C and k > 0:
                self.C += [(1.0, 1.0, 1.0, 1.0)] * k      # 先に色なしで足した頂点を白で埋める
            self.C += [tuple(cc) for cc in cols]
        elif self.C:
            self.C += [(1.0, 1.0, 1.0, 1.0)] * 3
        if uvs is not None:
            if not self.UV and k > 0:
                self.UV += [(0.0, 0.0, 0.0, 0.0)] * k     # 先に座標なしで足した頂点は 0（軸の長さ 0 = 材が芯を描かない）
            self.UV += [tuple(uu) for uu in uvs]
        elif self.UV:
            self.UV += [(0.0, 0.0, 0.0, 0.0)] * 3

    def quad_flat(self, a, b, c, d):
        self.tri_flat(a, b, c)
        self.tri_flat(a, c, d)

    def add_marker(self, x, y, z, s=3.0):
        """取り込みの軸の検査用の印（四面体・雲の下の深い所）"""
        p0, p1, p2, p3 = (x, y, z), (x + s, y, z + s), (x, y + s, z + s), (x - s, y - s, z + s)
        for a, b, c in ((p0, p2, p1), (p0, p1, p3), (p0, p3, p2), (p1, p2, p3)):
            self.tri_flat(a, b, c)

    def bounds(self):
        xs = [p[0] for p in self.P]
        ys = [p[1] for p in self.P]
        zs = [p[2] for p in self.P]
        return (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs))

    def write_glb(self, path):
        """glTF 2.0 バイナリ。POSITION・NORMAL・indices（uint32）だけ。座標 = (x, z, −y)。
           頂点の色を使ったメッシュだけ COLOR_0（VEC4 float）を足す（使わないメッシュは従来と同じバイト列）"""
        if self.C:
            if len(self.C) != len(self.P):
                raise ValueError("🔴 %s: 頂点の色 %d と頂点 %d の数が合わない（tri_flat を通さずに頂点を足した所がある）" % (self.name, len(self.C), len(self.P)))
            if self.UV and len(self.UV) != len(self.P):
                raise ValueError("🔴 %s: 頂点の座標の組 %d と頂点 %d の数が合わない" % (self.name, len(self.UV), len(self.P)))
            return self._write_glb_color(path)
        if self.UV:
            raise ValueError("🔴 %s: 頂点の座標の組（結晶の芯）は頂点の色と一緒にしか書かない" % self.name)
        pos = [(p[0], p[2], -p[1]) for p in self.P]
        nrm = [(n[0], n[2], -n[1]) for n in self.N]
        nv = len(pos)
        bp = b"".join(struct.pack("<3f", *v) for v in pos)
        bn = b"".join(struct.pack("<3f", *v) for v in nrm)
        bi = struct.pack("<%dI" % len(self.I), *self.I)
        mn = [min(v[i] for v in pos) for i in range(3)]
        mx = [max(v[i] for v in pos) for i in range(3)]
        buf = bp + bn + bi
        js = {
            "asset": {"version": "2.0", "generator": "tools/cc_scenery_gen.py（C-2R・仮の形）"},
            "scene": 0, "scenes": [{"nodes": [0]}],
            "nodes": [{"mesh": 0, "name": self.name}],
            "meshes": [{"name": self.name, "primitives": [{"attributes": {"POSITION": 0, "NORMAL": 1}, "indices": 2}]}],
            "buffers": [{"byteLength": len(buf)}],
            "bufferViews": [{"buffer": 0, "byteOffset": 0, "byteLength": len(bp), "target": 34962},
                            {"buffer": 0, "byteOffset": len(bp), "byteLength": len(bn), "target": 34962},
                            {"buffer": 0, "byteOffset": len(bp) + len(bn), "byteLength": len(bi), "target": 34963}],
            "accessors": [{"bufferView": 0, "componentType": 5126, "count": nv, "type": "VEC3", "min": mn, "max": mx},
                          {"bufferView": 1, "componentType": 5126, "count": nv, "type": "VEC3"},
                          {"bufferView": 2, "componentType": 5125, "count": len(self.I), "type": "SCALAR"}],
        }
        jb = json.dumps(js, ensure_ascii=False).encode("utf-8")
        jb += b" " * ((4 - len(jb) % 4) % 4)
        buf += b"\0" * ((4 - len(buf) % 4) % 4)
        total = 12 + 8 + len(jb) + 8 + len(buf)
        with open(path, "wb") as fh:
            fh.write(struct.pack("<4sII", b"glTF", 2, total))
            fh.write(struct.pack("<I4s", len(jb), b"JSON") + jb)
            fh.write(struct.pack("<I4s", len(buf), b"BIN\0") + buf)
        return {"path": path, "verts": nv, "tris": len(self.I) // 3, "bounds_map": [round(v, 2) for v in self.bounds()]}

    def _write_glb_color(self, path):
        """write_glb + COLOR_0（C-2N-C）+ 🔴 C-2N-G: 頂点の座標の組があれば TEXCOORD_0 / TEXCOORD_1（結晶の芯の軸・盤面の座標 m のまま = 材が UE の軸へ直す）"""
        pos = [(p[0], p[2], -p[1]) for p in self.P]
        nrm = [(n[0], n[2], -n[1]) for n in self.N]
        nv = len(pos)
        bp = b"".join(struct.pack("<3f", *v) for v in pos)
        bn = b"".join(struct.pack("<3f", *v) for v in nrm)
        bc = b"".join(struct.pack("<4f", *v) for v in self.C)
        bi = struct.pack("<%dI" % len(self.I), *self.I)
        mn = [min(v[i] for v in pos) for i in range(3)]
        mx = [max(v[i] for v in pos) for i in range(3)]
        attrs = {"POSITION": 0, "NORMAL": 1, "COLOR_0": 2}
        views = [bp, bn, bc]
        accs = [{"componentType": 5126, "count": nv, "type": "VEC3", "min": mn, "max": mx},
                {"componentType": 5126, "count": nv, "type": "VEC3"},
                {"componentType": 5126, "count": nv, "type": "VEC4"}]
        if self.UV:
            bu0 = b"".join(struct.pack("<2f", v[0], v[1]) for v in self.UV)
            bu1 = b"".join(struct.pack("<2f", v[2], v[3]) for v in self.UV)
            attrs["TEXCOORD_0"] = len(views)
            views.append(bu0)
            accs.append({"componentType": 5126, "count": nv, "type": "VEC2"})
            attrs["TEXCOORD_1"] = len(views)
            views.append(bu1)
            accs.append({"componentType": 5126, "count": nv, "type": "VEC2"})
        idx_view = len(views)
        views.append(bi)
        accs.append({"componentType": 5125, "count": len(self.I), "type": "SCALAR"})
        buf = b"".join(views)
        bvs, off = [], 0
        for k_, b_ in enumerate(views):
            bvs.append({"buffer": 0, "byteOffset": off, "byteLength": len(b_), "target": 34963 if k_ == idx_view else 34962})
            off += len(b_)
        for k_, a_ in enumerate(accs):
            a_["bufferView"] = k_
        js = {
            "asset": {"version": "2.0", "generator": "tools/cc_scenery_gen.py（C-2N-C・頂点の色つき%s）" % ("・C-2N-G 芯の軸" if self.UV else "")},
            "scene": 0, "scenes": [{"nodes": [0]}],
            "nodes": [{"mesh": 0, "name": self.name}],
            "meshes": [{"name": self.name, "primitives": [{"attributes": attrs, "indices": idx_view}]}],
            "buffers": [{"byteLength": len(buf)}],
            "bufferViews": bvs,
            "accessors": accs,
        }
        jb = json.dumps(js, ensure_ascii=False).encode("utf-8")
        jb += b" " * ((4 - len(jb) % 4) % 4)
        buf += b"\0" * ((4 - len(buf) % 4) % 4)
        total = 12 + 8 + len(jb) + 8 + len(buf)
        with open(path, "wb") as fh:
            fh.write(struct.pack("<4sII", b"glTF", 2, total))
            fh.write(struct.pack("<I4s", len(jb), b"JSON") + jb)
            fh.write(struct.pack("<I4s", len(buf), b"BIN\0") + buf)
        return {"path": path, "verts": nv, "tris": len(self.I) // 3, "bounds_map": [round(v, 2) for v in self.bounds()], "colors": len(self.C),
                "uvs": len(self.UV)}


# ---------------------------------------------------------------- 形


def ridge_ring(name, cx, cy, r_in, r_out, base_z, peak_lo, peak_hi, n_theta, n_r, seed, freq=6.0, octaves=5,
               marker=True):
    """山並みの輪（高さ場の環帯）。内縁と外縁は base_z（雲の下）、間に尾根。峰の高さは方位でも揺らす。
       面ごとの法線（角張った稜線 = 結晶とガラスの世界の岩肌）"""
    m = Mesh(name)
    R = (r_in + r_out) / 2
    grid = []
    for j in range(n_r + 1):
        t = j / n_r
        r = r_in + (r_out - r_in) * t
        env = math.sin(math.pi * t) ** 0.8          # 内縁と外縁で 0・中ほどで 1
        row = []
        for i in range(n_theta):
            th = 2 * math.pi * i / n_theta
            # 円周に沿って周期的なノイズ = 方位の座標を円に写して読む
            u, v = math.cos(th) * freq + 37.0, math.sin(th) * freq + 11.0
            peak = peak_lo + (peak_hi - peak_lo) * vnoise(u * 0.35, v * 0.35, seed + 7)
            h = ridged(u + t * 1.7, v - t * 1.3, seed, octaves)
            z = base_z + (peak - base_z) * env * (0.25 + 0.75 * h)
            row.append((cx + r * math.cos(th), cy + r * math.sin(th), z))
        grid.append(row)
    for j in range(n_r):
        for i in range(n_theta):
            i2 = (i + 1) % n_theta
            a, b, c, d = grid[j][i], grid[j][i2], grid[j + 1][i2], grid[j + 1][i]
            # 内（j）→ 外（j+1）・反時計回り（上から見て）= 上向きの面
            m.quad_flat(a, b, c, d)
    if marker:
        m.add_marker(cx + R * 0.70, cy + R * 0.30, base_z - 60.0)
    return m


def rock_mass(m, x, y, z0, z1, w, d, yaw_deg, rng, jitter=0.18, top_facets=True):
    """角張った岩の塊 1 つ（頂点を揺らした箱。上面は 4 つの面に割って傾ける = 平らな板にしない）"""
    ca, sa = math.cos(math.radians(yaw_deg)), math.sin(math.radians(yaw_deg))

    def P(lx, ly, z):
        jx = lx * (1 + rng.r(-jitter, jitter))
        jy = ly * (1 + rng.r(-jitter, jitter))
        return (x + jx * ca - jy * sa, y + jx * sa + jy * ca, z)
    hw, hd = w / 2, d / 2
    H = z1 - z0
    b = [P(-hw, -hd, z0), P(hw, -hd, z0), P(hw, hd, z0), P(-hw, hd, z0)]
    # 上の縁は低く、内側は高い（崩れた肩）。頂点の高さを揺らす
    t = [P(-hw * 0.85, -hd * 0.85, z1 - H * rng.r(0.05, 0.25)), P(hw * 0.85, -hd * 0.85, z1 - H * rng.r(0.05, 0.25)),
         P(hw * 0.85, hd * 0.85, z1 - H * rng.r(0.05, 0.25)), P(-hw * 0.85, hd * 0.85, z1 - H * rng.r(0.05, 0.25))]
    for k in range(4):
        k2 = (k + 1) % 4
        m.quad_flat(b[k], b[k2], t[k2], t[k])
    if top_facets:
        apex = P(rng.r(-hw, hw) * 0.3, rng.r(-hd, hd) * 0.3, z1)
        for k in range(4):
            m.tri_flat(t[k], t[(k + 1) % 4], apex)
    else:
        m.quad_flat(t[0], t[1], t[2], t[3])


def crystal(m, x, y, z, h, r, tilt_deg, yaw_deg, sides=6, tip=0.28):
    """先の尖った六角柱 1 本（傾けて立てる）"""
    tl, yw = math.radians(tilt_deg), math.radians(yaw_deg)
    ax = (math.sin(tl) * math.cos(yw), math.sin(tl) * math.sin(yw), math.cos(tl))   # 柱の軸
    # 軸に直交する 2 本
    up = (0.0, 0.0, 1.0) if abs(ax[2]) < 0.99 else (1.0, 0.0, 0.0)
    e1 = (ax[1] * up[2] - ax[2] * up[1], ax[2] * up[0] - ax[0] * up[2], ax[0] * up[1] - ax[1] * up[0])
    L = math.sqrt(sum(c * c for c in e1))
    e1 = tuple(c / L for c in e1)
    e2 = (ax[1] * e1[2] - ax[2] * e1[1], ax[2] * e1[0] - ax[0] * e1[2], ax[0] * e1[1] - ax[1] * e1[0])
    hb = h * (1 - tip)

    def ring(t_):
        out = []
        for k in range(sides):
            a = 2 * math.pi * k / sides
            out.append(tuple((x, y, z)[c] + ax[c] * t_ + r * (math.cos(a) * e1[c] + math.sin(a) * e2[c]) for c in range(3)))
        return out
    lo, hi = ring(-r * 0.5), ring(hb)
    apex = tuple((x, y, z)[c] + ax[c] * h for c in range(3))
    for k in range(sides):
        k2 = (k + 1) % sides
        m.quad_flat(lo[k], lo[k2], hi[k2], hi[k])
        m.tri_flat(hi[k], hi[k2], apex)


def crystal_cluster(m, x, y, z, n, h_lo, h_hi, spread, rng, tilt_max=28.0):
    """結晶の群れ（中心の 1 本が最も高く、周りが外へ傾く）。戻り = 群れの最も高い点の高さ"""
    top = z
    for k in range(n):
        if k == 0:
            px, py, h, tl = x, y, h_hi, rng.r(0, 8)
            yw = rng.r(0, 360)
        else:
            a = rng.r(0, 2 * math.pi)
            d = spread * math.sqrt(rng.u())
            px, py = x + d * math.cos(a), y + d * math.sin(a)
            h = rng.r(h_lo, h_hi * 0.8)
            tl = rng.r(8, tilt_max)
            yw = math.degrees(a) + rng.r(-25, 25)      # 外へ傾く
        r = h * rng.r(0.07, 0.11)
        crystal(m, px, py, z - 0.6, h, r, tl, yw)
        top = max(top, z + h)
    return top


def write_manifest(path, rows):
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(rows, fh, ensure_ascii=False, indent=1)


# ---------------------------------------------------------------- 盤面の板の縁に沿って置く（縁の岩・結晶）


def perimeter_points(rect, spacing, offset, corner_r, rng, jitter=0.35):
    """板の外形（x0, x1, y0, y1）から外へ offset m の、角を丸めた周回の上に spacing m ごとの点。
       戻り = [(x, y, 外向きの法線の角度°)]。点の間隔は ±jitter で揺らす（等間隔の並びに見せない）"""
    x0, x1, y0, y1 = rect
    r = max(corner_r, 1.0)
    ax0, ax1, ay0, ay1 = x0 + r, x1 - r, y0 + r, y1 - r     # 角の円の中心の箱
    R = r + offset
    segs = []   # (長さ, 関数 t → (x, y, 法線°))
    segs.append((ax1 - ax0, lambda t: (ax0 + t, ay0 - R, -90.0)))                       # 南
    segs.append((math.pi / 2 * R, lambda t: (ax1 + R * math.cos(-math.pi / 2 + t / R), ay0 + R * math.sin(-math.pi / 2 + t / R),
                                             math.degrees(-math.pi / 2 + t / R))))
    segs.append((ay1 - ay0, lambda t: (ax1 + R, ay0 + t, 0.0)))                          # 東
    segs.append((math.pi / 2 * R, lambda t: (ax1 + R * math.cos(t / R), ay1 + R * math.sin(t / R), math.degrees(t / R))))
    segs.append((ax1 - ax0, lambda t: (ax1 - t, ay1 + R, 90.0)))                         # 北
    segs.append((math.pi / 2 * R, lambda t: (ax0 + R * math.cos(math.pi / 2 + t / R), ay1 + R * math.sin(math.pi / 2 + t / R),
                                             math.degrees(math.pi / 2 + t / R))))
    segs.append((ay1 - ay0, lambda t: (ax0 - R, ay1 - t, 180.0)))                        # 西
    segs.append((math.pi / 2 * R, lambda t: (ax0 + R * math.cos(math.pi + t / R), ay0 + R * math.sin(math.pi + t / R),
                                             math.degrees(math.pi + t / R))))
    total = sum(s[0] for s in segs)
    out = []
    s = rng.r(0, spacing)
    while s < total:
        acc = 0.0
        for L, f in segs:
            if s <= acc + L:
                out.append(f(s - acc))
                break
            acc += L
        s += spacing * (1 + rng.r(-jitter, jitter))
    return out


def rim_rocks(name, rect, rows, z_bot, corner_r, seed, marker_xy=None):
    """縁の岩場。rows = [{offset: (lo, hi), top: (lo, hi), w: (lo, hi), d: (lo, hi), spacing}]（offset = 板の縁から外へ m・負 = 板の上へ食い込む）"""
    rng = Rng(seed)
    m = Mesh(name)
    n = 0
    for row in rows:
        mid = (row["offset"][0] + row["offset"][1]) / 2
        for (x, y, nd) in perimeter_points(rect, row["spacing"], mid, corner_r, rng):
            off = rng.r(row["offset"][0], row["offset"][1]) - mid
            nx, ny = math.cos(math.radians(nd)), math.sin(math.radians(nd))
            w, d = rng.r(*row["w"]), rng.r(*row["d"])
            top = rng.r(*row["top"])
            rock_mass(m, x + nx * off, y + ny * off, z_bot, top, w, d, nd + 90.0 + rng.r(-12, 12), rng)
            n += 1
    if marker_xy:
        m.add_marker(marker_xy[0], marker_xy[1], z_bot - 60.0)
    return m, n


def rim_crystals(name, rect, spacing, offset, corner_r, n_per, h, spread, z, seed, skip=0.0, marker_xy=None):
    """縁の結晶の群れ。戻り = (メッシュ, [(x, y, 最も高い点の高さ)] = 群れごとの灯を置く場所)"""
    rng = Rng(seed)
    m = Mesh(name)
    spots = []
    for (x, y, nd) in perimeter_points(rect, spacing, rng.r(offset[0], offset[1]), corner_r, rng, jitter=0.5):
        if rng.u() < skip:
            continue
        o = rng.r(offset[0], offset[1])
        nx, ny = math.cos(math.radians(nd)), math.sin(math.radians(nd))
        cx, cy = x + nx * (o - (offset[0] + offset[1]) / 2), y + ny * (o - (offset[0] + offset[1]) / 2)
        top = crystal_cluster(m, cx, cy, z, n_per, h[0], rng.r(h[0] + (h[1] - h[0]) * 0.4, h[1]), spread, rng)
        spots.append((round(cx, 2), round(cy, 2), round(top, 2)))
    if marker_xy:
        m.add_marker(marker_xy[0], marker_xy[1], z - 120.0)
    return m, spots


# ================================================================ C-2R 改訂ラウンド 1 の設計（REPORT_C2R §5・設計 = design_r1）
#   提案 2（3e）: 崖の裾・雲から立つ岩柱・四隅の尖岩（群れ SKIRT = 足が雲に沈む）/ 棚の上の岩・結晶の群れ・灯（群れ RIM）
#   提案 3（3d）: 山並みの 3 つの輪（東西の軸で切り欠く = コアの背を空ける）


def smooth01(a, b, x):
    if b == a:
        return 1.0 if x >= b else 0.0
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def ridge_ring2(name, r_in, r_out, base_z, peak_lo, peak_hi, n_theta, n_r, seed, freq=5.0, octaves=5,
                notch_axes=(0.0, 180.0), notch_in=22.0, notch_out=45.0, notch_min=0.1):
    """山並みの輪。稜線の高さ（輪の中ほどの高さ）を peak_lo〜peak_hi に置く:
       z = base_z + w(θ) × (top(θ) − base_z) × env(t) × (0.75 + 0.25 × 尾根のノイズ)
       top(θ) = 方位の滑らかなノイズと尾根のノイズで peak_lo〜peak_hi / env = 内縁と外縁で 0 / w = 切り欠き（軸 ±notch_in で notch_min → notch_out で 1）"""
    m = Mesh(name)
    grid = []
    tops = []
    for i in range(n_theta):
        th = 2 * math.pi * i / n_theta
        u, v = math.cos(th) * freq + 37.0, math.sin(th) * freq + 11.0
        hi_ = ridged(u * 1.8, v * 1.8, seed + 3, 3)
        lo_ = vnoise(u * 0.45, v * 0.45, seed + 7)
        top = peak_lo + (peak_hi - peak_lo) * max(0.0, min(1.0, 0.4 * lo_ + 0.8 * hi_))
        dmin = min(abs(((math.degrees(th) - a + 180.0) % 360.0) - 180.0) for a in notch_axes)
        w = notch_min + (1.0 - notch_min) * smooth01(notch_in, notch_out, dmin)
        tops.append((top, w, u, v))
    for j in range(n_r + 1):
        t = j / n_r
        r = r_in + (r_out - r_in) * t
        env = math.sin(math.pi * t) ** 0.6
        row = []
        for i in range(n_theta):
            th = 2 * math.pi * i / n_theta
            top, w, u, v = tops[i]
            h = ridged(u * 2.4 + t * 2.1, v * 2.4 - t * 1.7, seed, octaves)
            z = base_z + w * (top - base_z) * env * (0.88 + 0.12 * h)
            row.append((r * math.cos(th), r * math.sin(th), z))
        grid.append(row)
    for j in range(n_r):
        for i in range(n_theta):
            i2 = (i + 1) % n_theta
            m.quad_flat(grid[j][i], grid[j][i2], grid[j + 1][i2], grid[j + 1][i])
    ridge = [max(grid[j][i][2] for j in range(n_r + 1)) for i in range(n_theta)]
    return m, {"ridge_min": round(min(ridge), 1), "ridge_max": round(max(ridge), 1),
               "ridge_med": round(sorted(ridge)[len(ridge) // 2], 1), "base_z": base_z}


def rock_tiered(m, x, y, z0, z1, w, d, yaw_deg, rng, tiers=1, step=(1.0, 3.0), jitter=0.18):
    """段に積んだ岩（崖の面に横の地層）。段ごとに 1〜3m 引っ込める。最上段だけ上面を傾けた面に割る"""
    H = z1 - z0
    if tiers <= 1 or H < 6.0:
        rock_mass(m, x, y, z0, z1, w, d, yaw_deg, rng, jitter)
        return
    cuts = sorted(rng.r(0.25, 0.8) for _ in range(tiers - 1))
    zs = [z0] + [z0 + H * c for c in cuts] + [z1]
    ww, dd = w, d
    for k in range(tiers):
        rock_mass(m, x, y, zs[k], zs[k + 1] + (0.6 if k < tiers - 1 else 0.0), ww, dd, yaw_deg + rng.r(-4, 4), rng, jitter,
                  top_facets=(k == tiers - 1))
        s = rng.r(*step)
        ww, dd = max(2.0, ww - 2 * s), max(2.0, dd - 2 * s)


def spire(m, x, y, z0, z1, w, d, yaw_deg, rng, sides=5):
    """崩れた岩の尖塔（下が太い・先は細る。細い角柱にしない）"""
    ca, sa = math.cos(math.radians(yaw_deg)), math.sin(math.radians(yaw_deg))
    levels = [(0.0, 1.0), (0.45, 0.62), (0.8, 0.33)]
    rings = []
    for (fz, sc) in levels:
        z = z0 + (z1 - z0) * fz
        ring = []
        for k in range(sides):
            a = 2 * math.pi * k / sides + rng.r(-0.15, 0.15)
            lx, ly = math.cos(a) * w / 2 * sc * rng.r(0.85, 1.1), math.sin(a) * d / 2 * sc * rng.r(0.85, 1.1)
            ring.append((x + lx * ca - ly * sa, y + lx * sa + ly * ca, z + rng.r(-0.8, 0.8) * (1 if fz > 0 else 0)))
        rings.append(ring)
    for a_, b_ in zip(rings[:-1], rings[1:]):
        for k in range(sides):
            k2 = (k + 1) % sides
            m.quad_flat(a_[k], a_[k2], b_[k2], b_[k])
    apex = (x + rng.r(-0.8, 0.8), y + rng.r(-0.8, 0.8), z1)
    for k in range(sides):
        m.tri_flat(rings[-1][k], rings[-1][(k + 1) % sides], apex)


def perimeter_points2(rect, spacing, offset, corner_r, rng, jitter=0.35):
    """perimeter_points と同じ周回。戻り = [(x, y, 法線°, 辺)]（辺 = S / E / N / W / C = 角の円弧）"""
    pts = perimeter_points(rect, spacing, offset, corner_r, rng, jitter)
    out = []
    for (x, y, nd) in pts:
        a = nd % 360.0
        edge = {270.0: "S", 0.0: "E", 90.0: "N", 180.0: "W"}.get(round(a, 6), "C")
        out.append((x, y, nd, edge))
    return out


def section_top(x, y, edge, top, rules):
    """区画の規則: 拠点の背（東・西の辺の |y| ≤ base_back_y）は top の上限を base_back_top に /
       四隅（|x| > corner_x かつ |y| > corner_y）は corner_top / 東・西の辺のほか（ew_top があれば）"""
    lo, hi = top
    if edge in ("E", "W") and abs(y) <= rules.get("base_back_y", 60.0):
        cap = rules.get("base_back_top", 6.0)
        return (min(lo, cap), min(hi, cap)), "base_back"
    if abs(x) > rules.get("corner_x", 190.0) and abs(y) > rules.get("corner_y", 90.0) and "corner_top" in rules:
        return tuple(rules["corner_top"]), "corner"
    if edge in ("E", "W") and "ew_top" in rules:
        return tuple(rules["ew_top"]), "ew"
    return (lo, hi), "ns" if edge in ("N", "S") else "other"


def rim_build(name, rect, rows, corner_r, seed, rules):
    """縁の岩の 1 群れ（rows = 同じ群れの行）。戻り = (メッシュ, 区画ごとの数, 上面の記録 [(x, y, top)])"""
    rng = Rng(seed)
    m = Mesh(name)
    count = {}
    capped = [0]
    tops = []
    for row in rows:
        mid = (row["offset"][0] + row["offset"][1]) / 2
        for (x, y, nd, edge) in perimeter_points2(rect, row["spacing"], mid, corner_r, rng):
            off = rng.r(row["offset"][0], row["offset"][1]) - mid
            nx, ny = math.cos(math.radians(nd)), math.sin(math.radians(nd))
            corner = abs(x) > rules.get("corner_x", 190.0) and abs(y) > rules.get("corner_y", 90.0)
            # 辺の選択（"EWC" = 東・西の辺と四隅だけ）
            if "edges" in rules and not (edge in rules["edges"] or (corner and "C" in rules["edges"])):
                continue
            w, d = rng.r(*row["w"]), rng.r(*row["d"])
            # 内側の端（板の縁からの offset − d/2）を inner_min より外に詰める（= 走れる面の箱 + 6m より外）
            if "inner_min" in rules:
                o_c = mid + off
                if o_c - d / 2 < float(rules["inner_min"]):
                    off += float(rules["inner_min"]) - (o_c - d / 2)
            px, py = x + nx * off, y + ny * off
            (tlo, thi), sec = section_top(px, py, edge, row["top"], rules)
            top = rng.r(tlo, thi)
            # 高さの上限（壁 8m の高さ以下 = 走行の視点から幾何として写らない）。四隅は目印として別の上限
            if corner and "corner_cap" in rules:
                top = min(top, float(rules["corner_cap"]))
                sec = "corner"
            elif "top_cap" in rules:
                if top > float(rules["top_cap"]):
                    capped[0] += 1
                top = min(top, float(rules["top_cap"]))
            rock_tiered(m, px, py, row["z_bot"], top, w, d, nd + 90.0 + rng.r(-12, 12), rng, int(row.get("tiers", 1)))
            count[sec] = count.get(sec, 0) + 1
            tops.append((round(px, 2), round(py, 2), round(top, 2)))
    if capped[0]:
        count["（うち上限 %sm で切った）" % rules.get("top_cap")] = -capped[0]   # 合計から引く印（数は区画の和に入れない）
    return m, count, tops


def corner_spires(m, rect, corner_r, offset, top, w, d, z_bot, seed):
    """四隅の尖岩 1 基ずつ（角の円弧の中ほど = 対角の外へ）"""
    rng = Rng(seed)
    x0, x1, y0, y1 = rect
    r = corner_r
    out = []
    for (cxs, cys, ang) in ((x1 - r, y1 - r, 45.0), (x0 + r, y1 - r, 135.0), (x0 + r, y0 + r, 225.0), (x1 - r, y0 + r, 315.0)):
        R = r + rng.r(*offset)
        px, py = cxs + R * math.cos(math.radians(ang)), cys + R * math.sin(math.radians(ang))
        h = rng.r(*top)
        spire(m, px, py, z_bot, h, rng.r(*w), rng.r(*d), ang + rng.r(-20, 20), rng)
        out.append((round(px, 1), round(py, 1), round(h, 1)))
    return out


def crystal_fan(m, x, y, z, n, h_lo, h_hi, normal_deg, rng, fan=55.0, tilt=(8.0, 35.0), spread_t=3.6, spread_n=0.8):
    """片側の扇の結晶の群れ（ウニにしない）: 方位 = 外向きの法線 ±fan°・外へ tilt°・根元は接線方向に並ぶ。
       1 本目（最も高い・ほぼ垂直）が灯を抱く。戻り = (最も高い結晶の根元の (x, y), 最も高い点, 上から見た外形の縦横比, 各結晶の軸)"""
    nr = math.radians(normal_deg)
    tx, ty = -math.sin(nr), math.cos(nr)          # 接線
    nx, ny = math.cos(nr), math.sin(nr)           # 外向き
    top = z
    pts2 = []
    axes = []
    for k in range(n):
        if k == 0:
            px, py, h, tl, yw = x, y, h_hi, rng.r(0, 6), normal_deg
        else:
            # 横の結晶: 中心（灯を抱く 1 本目）から接線方向に 2.2m 以上離し、離れる向き（接線の同じ側）へ傾ける = 灯に寄らない
            sg = 1.0 if rng.u() < 0.5 else -1.0
            st = sg * rng.r(2.2, spread_t)
            sn = rng.r(-spread_n, spread_n)
            px, py = x + tx * st + nx * sn, y + ty * st + ny * sn
            h = rng.r(h_lo, h_hi * 0.85)
            tl = rng.r(*tilt)
            yw = normal_deg + sg * rng.r(15.0, fan)
        r = h * rng.r(0.07, 0.11)
        crystal(m, px, py, z - rng.r(0.6, 1.2), h, r, tl, yw)
        a = math.radians(yw)
        ex, ey = px + math.sin(math.radians(tl)) * math.cos(a) * h, py + math.sin(math.radians(tl)) * math.sin(a) * h
        pts2 += [(px, py), (ex, ey)]
        axes.append(((px, py, z), (ex, ey, z + math.cos(math.radians(tl)) * h)))
        top = max(top, z + h)
    mx = sum(p[0] for p in pts2) / len(pts2)
    my = sum(p[1] for p in pts2) / len(pts2)
    sxx = sum((p[0] - mx) ** 2 for p in pts2)
    syy = sum((p[1] - my) ** 2 for p in pts2)
    sxy = sum((p[0] - mx) * (p[1] - my) for p in pts2)
    tr, det = sxx + syy, sxx * syy - sxy * sxy
    l1 = tr / 2 + math.sqrt(max(0.0, tr * tr / 4 - det))
    l2 = tr / 2 - math.sqrt(max(0.0, tr * tr / 4 - det))
    aspect = math.sqrt(l1 / max(l2, 1e-9))
    return (x, y), top, aspect, axes


def seg_dist(p, a, b):
    ax, ay, az = a
    bx, by, bz = b
    dx, dy, dz = bx - ax, by - ay, bz - az
    L2 = dx * dx + dy * dy + dz * dz
    t = 0.0 if L2 <= 0 else max(0.0, min(1.0, ((p[0] - ax) * dx + (p[1] - ay) * dy + (p[2] - az) * dz) / L2))
    qx, qy, qz = ax + t * dx, ay + t * dy, az + t * dz
    return math.sqrt((p[0] - qx) ** 2 + (p[1] - qy) ** 2 + (p[2] - qz) ** 2)


def box_dist(x, y, box):
    """走れる面の箱（x0, x1, y0, y1）までの水平の距離（中なら 0）"""
    x0, x1, y0, y1 = box
    dx = max(x0 - x, 0.0, x - x1)
    dy = max(y0 - y, 0.0, y - y1)
    return math.sqrt(dx * dx + dy * dy)


def crystals_build(name, rect, walk_box, spacing, offset, corner_r, n_per, h, h_corner, seed, rules,
                   ped_w=(7.0, 10.0), ped_d=(5.0, 8.0), ped_top=(1.0, 4.0), ped_bot=-8.0, light_dz=(2.5, 3.5), light_min_m=14.0):
    """結晶の群生 + 台座の岩（根元を岩の上面に埋める）+ 灯の場所。拠点の背には置かない。
       戻り = (結晶のメッシュ, 台座のメッシュ, 灯 [(x, y, z)], 記録, 灯が走れる面に近すぎる群れ)"""
    rng = Rng(seed)
    mc = Mesh(name)
    mp = Mesh(name + "_PED")
    lights, rec, bad = [], [], []
    for (x, y, nd, edge) in perimeter_points2(rect, spacing, (offset[0] + offset[1]) / 2, corner_r, rng, jitter=0.25):
        if edge in ("E", "W") and abs(y) <= rules.get("exclude_ew_y", rules.get("base_back_y", 60.0)):
            continue
        if edge in ("N", "S") and abs(x) <= rules.get("exclude_ns_x", -1.0):
            continue
        o = rng.r(offset[0], offset[1]) - (offset[0] + offset[1]) / 2
        nx, ny = math.cos(math.radians(nd)), math.sin(math.radians(nd))
        px, py = x + nx * o, y + ny * o
        corner = abs(px) > rules.get("corner_x", 190.0) and abs(py) > rules.get("corner_y", 90.0)
        hl, hh = (h_corner if corner else h)
        ptop = rng.r(float(rules.get("ped_top_lo", ped_top[0])), float(rules.get("ped_top_hi", ped_top[1])))
        rock_mass(mp, px, py, float(rules.get("ped_bot", ped_bot)), ptop, rng.r(*ped_w), rng.r(*ped_d), nd + 90.0 + rng.r(-10, 10), rng)
        root = ptop - 0.4
        # 先端の上限（壁 8m 以下 = 走行の視点に写らない / 四隅は目印として別）: 高さを縮める
        cap = float(rules.get("corner_tip_cap" if corner else "tip_cap", 999.0))
        if root + hh > cap:
            sc = max(0.3, (cap - root) / hh)
            hl, hh = hl * sc, hh * sc
        # 🔴 設計の規則を満たすまで作り直す（上から見た外形の縦横比 ≥ 1.8 = ウニにしない / 灯からほかの結晶の軸まで ≥ 2m）
        nn = int(rng.r(n_per[0], n_per[1] + 0.999))
        lz = root + rng.r(*light_dz)
        for tries in range(40):
            tmp = Mesh("tmp")
            (bx, by), top, aspect, axes = crystal_fan(tmp, px, py, root, nn, hl, hh, nd, rng, spread_t=4.8)
            L = (bx, by, lz)
            dmin = min((seg_dist(L, a_, b_) for a_, b_ in axes[1:]), default=99.0)
            if aspect >= 1.8 and dmin >= float(rules.get("axis_min", 2.0)):
                break
        k0 = len(mc.P)
        mc.P += tmp.P
        mc.N += tmp.N
        mc.I += [i + k0 for i in tmp.I]
        if aspect < 1.8 or dmin < float(rules.get("axis_min", 2.0)):
            bad.append(("規則", round(px, 1), round(py, 1), round(aspect, 2), round(dmin, 2)))
        dbox = box_dist(bx, by, walk_box)
        if dbox < float(rules.get("light_min", light_min_m)):
            bad.append((round(bx, 1), round(by, 1), round(dbox, 1)))
        lights.append((round(bx, 2), round(by, 2), round(lz, 2)))
        rec.append({"x": round(px, 1), "y": round(py, 1), "edge": edge, "corner": corner, "top": round(top, 1),
                    "aspect": round(aspect, 2), "light_axis_min_m": round(dmin, 2), "light_box_m": round(dbox, 1)})
    return mc, mp, lights, rec, bad
