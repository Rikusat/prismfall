# -*- coding: utf-8 -*-
"""P1 VFX: 材の式（tools/vfx/x1_shaders.py）を UE なしで下見する。式を numpy へ写して、年齢ごとのコマを並べた画にする。
   🔴 下見 = 形と動きの確かめだけ。明るさ・色の最後の合わせは UE の枚で（露出・ブルーム・トーンは近似）。
   py -3 -X utf8 tools/vfx/x1_preview.py [名前,名前…] [--out C:/xgear_tools/vfx_s1/preview] [--lin 1] [--px 160]
   出力: <out>/<名前>.png（上 = 明るい背景・下 = 暗い背景 / 横 = 年齢 0.02〜0.95 / 列ごとに種を替える）+ <out>/_all.png"""
import argparse
import os
import re
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import x1_shaders as XS  # noqa: E402


class V:
    """floatN（最後の軸が成分）"""
    def __init__(self, a):
        self.a = np.asarray(a, dtype=np.float32)

    @staticmethod
    def _o(o, like):
        if isinstance(o, V):
            return o.a
        o = np.asarray(o, dtype=np.float32)
        return o[..., None] if o.ndim >= 1 else o

    def __add__(self, o): return V(self.a + V._o(o, self))
    __radd__ = __add__
    def __sub__(self, o): return V(self.a - V._o(o, self))
    def __rsub__(self, o): return V(V._o(o, self) - self.a)
    def __mul__(self, o): return V(self.a * V._o(o, self))
    __rmul__ = __mul__
    def __truediv__(self, o): return V(self.a / V._o(o, self))
    def __rtruediv__(self, o): return V(V._o(o, self) / self.a)
    def __neg__(self): return V(-self.a)

    def __getattr__(self, n):
        idx = {"x": 0, "y": 1, "z": 2, "w": 3, "r": 0, "g": 1, "b": 2}
        if n and all(c in idx for c in n):
            if len(n) == 1:
                return self.a[..., idx[n]]
            return V(np.stack([self.a[..., idx[c]] for c in n], axis=-1))
        raise AttributeError(n)


def _b(*xs):
    shp = np.broadcast_shapes(*[np.shape(x) for x in xs])
    return [np.broadcast_to(np.asarray(x, dtype=np.float32), shp) for x in xs]


def float2(a, b): return V(np.stack(_b(a, b), axis=-1))
def float3(a, b, c): return V(np.stack(_b(a, b, c), axis=-1))


def float4(a, b, c=None, d=None):
    if isinstance(a, V):
        al = np.broadcast_to(np.asarray(b, dtype=np.float32), a.a.shape[:-1])
        return V(np.concatenate([a.a, al[..., None]], axis=-1))
    return V(np.stack(_b(a, b, c, d), axis=-1))


def _u(f):
    def g(x):
        return V(f(x.a)) if isinstance(x, V) else f(np.asarray(x, dtype=np.float32))
    return g


def _bin(f):
    def g(x, y):
        if isinstance(x, V) or isinstance(y, V):
            xa = x.a if isinstance(x, V) else V._o(x, None)
            ya = y.a if isinstance(y, V) else V._o(y, None)
            return V(f(xa, ya))
        return f(np.asarray(x, dtype=np.float32), np.asarray(y, dtype=np.float32))
    return g


saturate = _u(lambda a: np.clip(a, 0.0, 1.0))
frac = _u(lambda a: a - np.floor(a))
floor_ = _u(np.floor)
abs_ = _u(np.abs)
sin_ = _u(np.sin)
cos_ = _u(np.cos)
sqrt_ = _u(lambda a: np.sqrt(np.maximum(a, 0.0)))
min_ = _bin(np.minimum)
max_ = _bin(np.maximum)
fmod_ = _bin(np.fmod)
atan2_ = _bin(np.arctan2)
step_ = _bin(lambda e, x: (x >= e).astype(np.float32))
pow_ = _bin(lambda a, b: np.power(np.maximum(a, 0.0), b))


def lerp(a, b, t):
    if isinstance(a, V) or isinstance(b, V):
        aa = a.a if isinstance(a, V) else V._o(a, None)
        bb = b.a if isinstance(b, V) else V._o(b, None)
        tt = t.a if isinstance(t, V) else V._o(t, None)
        return V(aa + (bb - aa) * tt)
    a, b, t = _b(a, b, t)
    return a + (b - a) * t


def smoothstep(e0, e1, x):
    e0, e1, x = _b(e0, e1, x)
    d = np.where(np.abs(e1 - e0) < 1e-9, 1e-9, e1 - e0)
    u = np.clip((x - e0) / d, 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)


def length(v): return np.sqrt(np.sum(v.a * v.a, axis=-1)) if isinstance(v, V) else np.abs(v)
def dot(a, b): return np.sum(a.a * b.a, axis=-1)


class XF:
    """PRELUDE の struct XF と同じ中身"""
    def h1(self, n): return frac(sin_(n * 127.1) * 43758.5453)
    def h2(self, p): return frac(sin_(dot(p, float2(127.1, 311.7))) * 43758.5453)

    def vn(self, p):
        i = floor_(p)
        f = frac(p)
        f = f * f * (3.0 - 2.0 * f)
        a = self.h2(i)
        b = self.h2(i + float2(1.0, 0.0))
        c = self.h2(i + float2(0.0, 1.0))
        d = self.h2(i + float2(1.0, 1.0))
        return lerp(lerp(a, b, f.x), lerp(c, d, f.x), f.y)

    def eo(self, t, lin):
        s = saturate(t)
        u = 1.0 - s
        return lerp(1.0 - u * u * u, s, lin)

    def ei(self, t, lin):
        s = saturate(t)
        return lerp(s * s, s, lin)

    def eb(self, t, k, lin):
        s = saturate(t)
        u = s - 1.0
        return lerp(1.0 + (k + 1.0) * u * u * u + k * u * u, s, lin)

    def ng(self, p, n, rot):
        a = atan2_(p.y, p.x) + rot
        seg = 6.2831853 / n
        b = fmod_(a + 100.0 * seg, seg) - seg * 0.5
        return length(p) * cos_(b)

    def sat(self, t):
        t3 = t * t * t
        return t3 / max_(max_(t3.x, t3.y), max_(t3.z, 0.001))


ENV = dict(float2=float2, float3=float3, float4=float4, saturate=saturate, frac=frac, floor=floor_, abs=abs_, sin=sin_, cos=cos_, sqrt=sqrt_,
           min=min_, max=max_, fmod=fmod_, atan2=atan2_, step=step_, pow=pow_, lerp=lerp, smoothstep=smoothstep, length=length, dot=dot, F=XF())


def to_py(code):
    out = []
    for st in code.split(";"):
        st = st.strip()
        if not st:
            continue
        m = re.match(r"^(float[234]?)\s+(\w+)\s*=\s*(.*)$", st, re.S)
        if m:
            out.append("%s = %s" % (m.group(2), m.group(3)))
            continue
        m = re.match(r"^return\s+(.*)$", st, re.S)
        if m:
            out.append("__ret = %s" % m.group(1))
            continue
        out.append(st)
    return "\n".join(out)


def run(code, px, t, sd, team, lin=0.0, tm=0.0):
    ys, xs = np.mgrid[0:px, 0:px].astype(np.float32)
    uv = float2((xs + 0.5) / px, (ys + 0.5) / px)
    env = dict(ENV)
    env.update(UV=uv, Rt=np.float32(t), Sd=np.float32(sd), Team=float3(*team), Lin=np.float32(lin), Tm=np.float32(tm))
    exec(to_py(code), env)   # noqa: S102（自分の式だけを走らせる）
    return env["__ret"].a   # (H, W, 4)


def tone(x):
    """露出とトーンの近似（発光 1 = 暗い・6 = 色が乗る・15 = 白）"""
    k = 0.16
    y = x * k
    return np.clip(y * (2.51 * y + 0.03) / (y * (2.43 * y + 0.59) + 0.14), 0.0, 1.0) ** (1 / 2.2)


def comp(rgba, bg, lit=False):
    a = rgba[..., 3:4]
    col = rgba[..., :3] * (np.asarray(bg) * 2.2 + 0.25 if lit else 1.0)
    hdr = np.asarray(bg, dtype=np.float32)[None, None, :] * (1 - a) + col * a
    img = Image.fromarray((tone(hdr) * 255).astype(np.uint8))
    hot = np.clip(col * a - 6.0, 0.0, None)
    if hot.max() > 0:   # ブルームの近似
        gl = Image.fromarray((np.clip(hot * 0.03, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(px_blur))
        img = Image.fromarray(np.clip(np.asarray(img).astype(np.int32) + np.asarray(gl).astype(np.int32), 0, 255).astype(np.uint8))
    return img


px_blur = 4
BG_BRIGHT = (5.2, 5.0, 5.8)    # 白い結晶の前（発光の単位）
BG_DARK = (0.10, 0.10, 0.20)   # 暗い所
TEAMS = {"A": (0.20, 0.55, 1.00), "F": (1.00, 0.16, 0.20)}
TS = [0.02, 0.08, 0.16, 0.26, 0.40, 0.55, 0.72, 0.90]


def sheet(name, px, lin):
    d = XS.MATS[name]
    rows = []
    for bg in (BG_BRIGHT, BG_DARK):
        for team, sd in (("A", 0.13), ("F", 0.71)):
            cells = [comp(run(d["code"], px, t, sd, TEAMS[team], lin, tm=t * 0.3), bg, d.get("lit", False)) for t in TS]
            row = Image.new("RGB", (px * len(TS), px))
            for i, c in enumerate(cells):
                row.paste(c, (i * px, 0))
            rows.append(row)
    im = Image.new("RGB", (px * len(TS), px * len(rows) + 16), (20, 20, 24))
    for j, r in enumerate(rows):
        im.paste(r, (0, 16 + j * px))
    dr = ImageDraw.Draw(im)
    dr.text((4, 2), "%s%s  t = %s" % (name, " (Lin)" if lin else "", " ".join("%.2f" % t for t in TS)), fill=(230, 230, 230))
    return im


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("names", nargs="?", default="")
    ap.add_argument("--out", default="C:/xgear_tools/vfx_s1/preview")
    ap.add_argument("--lin", type=float, default=0.0)
    ap.add_argument("--px", type=int, default=128)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    names = [n for n in a.names.split(",") if n] or list(XS.MATS)
    ims = []
    for n in names:
        try:
            im = sheet(n, a.px, a.lin)
        except Exception as e:  # noqa: BLE001
            print("NG %s: %r" % (n, e))
            raise
        im.save(os.path.join(a.out, n + ("_lin" if a.lin else "") + ".png"))
        ims.append(im)
        print("ok", n, im.size)
    if len(ims) > 1:
        w = max(i.width for i in ims)
        tot = Image.new("RGB", (w, sum(i.height for i in ims)), (0, 0, 0))
        y = 0
        for i in ims:
            tot.paste(i, (0, y)); y += i.height
        tot.save(os.path.join(a.out, "_all.png"))


if __name__ == "__main__":
    main()
