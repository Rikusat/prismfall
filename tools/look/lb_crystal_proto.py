# -*- coding: utf-8 -*-
"""L-B 段 0（docs/82 §5 結晶の設計）: 結晶 v2 の「見えの仕組み」をオフラインで試す（UE ではない・製品のコードではない）。

  目的 = 設計を UE に入れる前に、(a)(b) が落ちた理由の分解と、新しい仕組みが「透明感・きらめき・反射感」を数で出すかを確かめる。
  UE に入れる材の中身（docs/82 §5.3）と同じ計算を numpy で書いた: 結晶 = 凸の多面体（面の式が分かっている）→ 画素ごとに
    ① 表の面で屈折して中へ入る ② 中で裏の面に当たる（凸なので「面ごとの距離の最小」で解ける）③ 全反射なら折り返し、抜けるなら外の環境の明るさを拾う（最大 4 回）
    ④ 通った長さで色が濃くなる（吸収）⑤ 軸の近くを通る光に芯の光を足す ⑥ 根元ほど乳白（散乱）⑦ 柱の面の横筋（成長の筋）で法線を細かく揺らす
    ⑧ 表の面の反射（フレネル）と太陽の鏡の向きの照り返し。
  半透明ではない（不透明の面の上に全部を描く）= ソートの破綻は構造上 0。

  版（--variants）:
    old    = 今の形（六角柱 + 6 面の尖り・1 本 18 三角形）+ 不透明のパステル（(a) の見えを同じ光で模したもの）
    v2     = 新しい形（水晶の面の決まり: 大小 3 面ずつの先端・先細り・板状・欠けた先）+ 上の ①〜⑧
    v2_nobounce = v2 から ③ の折り返しを抜く（1 回屈折して抜けるだけ）
    v2_nostria  = v2 から ⑦ を抜く
    v2_flatenv  = v2 の外の環境を「一様な薄紫」にする（今の盤面の空 = 暗い物も明るい物も映らない）
  数（結晶の画素の中）: L* p50 / p95 / p99・きらめきの塊（L* ≥ 96・2〜60 画素）/ 10 万画素・面の中の明暗（5×5 の L* の標準偏差の平均）・彩度・
                      視点を 1° 動かしたとき、きらめきの画素が入れ替わる割合

  py -3 -X utf8 tools/look/lb_crystal_proto.py --out <dir> [--w 960] [--variants old,v2,...] [--sweep]
"""
import argparse
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import lb_gap as G  # noqa: E402

IOR = 1.55
F0 = ((IOR - 1.0) / (IOR + 1.0)) ** 2
SUN = np.array([-math.cos(math.radians(22.0)), 0.25, math.sin(math.radians(22.0))], np.float32)
SUN /= np.linalg.norm(SUN)
SUN_COL = np.array([1.0, 0.70, 0.48], np.float32)
ABSORB = np.array([0.20, 0.42, 0.03], np.float32)        # 通った長さ（結晶の太さの単位）あたりの吸収 = 菫（緑を最も吸う・青を残す）
CORE_COL = np.array([1.0, 0.92, 1.25], np.float32)
MILK_COL = np.array([0.86, 0.80, 1.0], np.float32)
ROOT_COL = np.array([0.50, 0.30, 0.95], np.float32)


# ------------------------------------------------------------------ 小道具
def norm(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def hash3(p):
    return np.modf(np.sin(p[..., 0] * 127.1 + p[..., 1] * 311.7 + p[..., 2] * 74.7) * 43758.5453)[0] % 1.0


def vnoise(p):
    i = np.floor(p)
    f = p - i
    f = f * f * (3.0 - 2.0 * f)
    out = 0.0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[..., 0] if dx else 1 - f[..., 0]) * (f[..., 1] if dy else 1 - f[..., 1]) * (f[..., 2] if dz else 1 - f[..., 2])
                out = out + w * hash3(i + np.array([dx, dy, dz], np.float32))
    return out


def env(d, flat=False):
    """外の環境の明るさ（夕暮れの盤面 B の空の値を写した手続きの関数・線形）。d = 単位の向き（…, 3）"""
    z = d[..., 2:3]
    if flat:
        return np.broadcast_to(np.array([0.62, 0.52, 0.80], np.float32), d.shape).copy()
    zen = np.array([0.16, 0.13, 0.36], np.float32)
    hor = np.array([0.98, 0.64, 0.80], np.float32)
    t = np.clip(z, 0, 1) ** 0.45
    sky = hor * (1 - t) + zen * t
    mist = np.array([0.55, 0.46, 0.78], np.float32)
    gnd = np.array([0.045, 0.04, 0.10], np.float32)
    u = np.clip(-z / 0.30, 0, 1)
    low = mist * (1 - u) + gnd * u
    col = np.where(z >= 0, sky, low)
    # 地平の近くの暗い影絵（岩・構造物）と細い発光の線 = 映る物に明暗がある
    az = np.arctan2(d[..., 1], d[..., 0])
    n1 = 0.5 + 0.5 * np.sin(az * 9.0 + 1.3) * np.sin(az * 23.0 + 0.4)
    hgt = 0.015 + 0.085 * n1 * n1
    dark = ((z[..., 0] > -0.02) & (z[..., 0] < hgt) & (n1 > 0.30))[..., None]
    col = np.where(dark, col * 0.14, col)
    line = (np.abs(((az * 9.0) % 1.0) - 0.5) < 0.012) & (z[..., 0] > 0.0) & (z[..., 0] < 0.05) & (n1 > 0.45)
    col = col + line[..., None] * np.array([0.9, 1.6, 2.4], np.float32)
    # 太陽（芯 + 暈）
    ca = np.clip((d * SUN).sum(-1, keepdims=True), -1, 1)
    ang = np.degrees(np.arccos(ca))
    col = col + SUN_COL * (70.0 * np.exp(-(ang / 2.6) ** 2) + 2.2 * np.exp(-(ang / 13.0) ** 2))
    return col.astype(np.float32)


def genv(d, flat=False):
    """結晶に映る環境（結晶のために組んだ明暗のある環境・色は盤面の空の 3 つの主色 + 夕日）。盤面の空そのものではない = 薄紫に薄紫が映って消えるのを避ける。
       flat = True なら今の盤面の空と同じ「一様な薄紫」（何も映らない場合の対照）"""
    if flat:
        return np.broadcast_to(np.array([0.62, 0.52, 0.80], np.float32), d.shape).copy()
    z = d[..., 2:3]
    zen = np.array([0.055, 0.04, 0.17], np.float32)
    mid = np.array([0.42, 0.30, 0.70], np.float32)
    hor = np.array([1.35, 0.86, 1.02], np.float32)
    t = np.clip(z / 0.55, 0, 1)
    sky = np.where(z < 0.14, hor + (mid - hor) * np.clip(z / 0.14, 0, 1), mid + (zen - mid) * np.clip((z - 0.14) / 0.5, 0, 1) ** 0.7)
    mist = np.array([0.50, 0.42, 0.74], np.float32)
    gnd = np.array([0.028, 0.022, 0.065], np.float32)
    u = np.clip(-z / 0.10, 0, 1)
    low = mist * (1 - u) + gnd * u
    col = np.where(z >= 0, sky, low)
    _ = t

    def lobe(dirv, colv, deg, gain):
        dv = np.array(dirv, np.float32)
        dv /= np.linalg.norm(dv)
        ang = np.degrees(np.arccos(np.clip((d * dv).sum(-1, keepdims=True), -1, 1)))
        return np.array(colv, np.float32) * gain * np.exp(-(ang / deg) ** 2)
    col = col + lobe(SUN, SUN_COL, 2.6, 70.0) + lobe(SUN, SUN_COL, 15.0, 5.0)
    col = col + lobe((0.85, -0.35, 0.38), (0.45, 1.25, 1.9), 10.0, 2.4)        # シアンの明るい窓（太陽の反対側）
    col = col + lobe((0.2, 0.9, 0.75), (1.1, 0.75, 1.9), 9.0, 2.0)             # 菫
    col = col + lobe((-0.3, -0.85, 0.5), (1.9, 0.6, 1.5), 8.0, 1.8)            # マゼンタ
    return col.astype(np.float32)


# ------------------------------------------------------------------ 結晶の形（面の式）
def form_new(rng, Lr, kind):
    """水晶の面の決まりで作る凸の多面体（局所: 軸 = +z・根元 z = 0・太さ ≈ 1）。戻り = planes (m, 4) = (n, d)・n·p ≤ d が中 / 面の種類（0 柱 1 先端 2 底）"""
    P, K = [], []
    taper = math.radians({"taper": rng.uniform(3.0, 7.0), "needle": rng.uniform(1.0, 3.0)}.get(kind, rng.uniform(0.0, 2.5)))
    rot = rng.uniform(0, math.pi / 3)
    a = [rng.uniform(0.80, 1.12) for _ in range(6)]
    if kind == "tabular":
        a[0] *= 0.55
        a[3] *= 0.55
    for k in range(6):
        th = rot + k * math.pi / 3 + rng.uniform(-0.07, 0.07)
        n = np.array([math.cos(th) * math.cos(taper), math.sin(th) * math.cos(taper), math.sin(taper)])
        P.append(np.append(n, n @ np.array([a[k] * math.cos(th), a[k] * math.sin(th), 0.0])))
        K.append(0)
    apex = np.array([rng.uniform(-0.22, 0.22), rng.uniform(-0.22, 0.22), Lr])
    phi_big = math.radians(rng.uniform(47.0, 56.0))
    big = rng.choice([0, 1])
    for k in range(6):
        th = rot + k * math.pi / 3 + math.pi / 6 * 0.0
        is_big = (k % 2 == big)
        phi = phi_big if is_big else phi_big + math.radians(rng.uniform(-4.0, 6.0))
        n = np.array([math.cos(th) * math.sin(phi), math.sin(th) * math.sin(phi), math.cos(phi)])
        d = n @ apex - (0.0 if is_big else rng.uniform(0.10, 0.42))
        P.append(np.append(n, d))
        K.append(1)
    if kind == "chisel":            # 1 面が大きく落ちる（のみの刃の先）
        th = rot + rng.integers(0, 6) * math.pi / 3
        phi = math.radians(rng.uniform(58.0, 66.0))
        n = np.array([math.cos(th) * math.sin(phi), math.sin(th) * math.sin(phi), math.cos(phi)])
        P.append(np.append(n, n @ apex - rng.uniform(0.45, 0.8)))
        K.append(1)
    if kind == "broken":            # 欠けた先（斜めの平らな割れ面）
        th = rng.uniform(0, 2 * math.pi)
        phi = math.radians(rng.uniform(18.0, 34.0))
        n = np.array([math.cos(th) * math.sin(phi), math.sin(th) * math.sin(phi), math.cos(phi)])
        P.append(np.append(n, n @ np.array([0, 0, Lr * rng.uniform(0.62, 0.8)])))
        K.append(1)
    P.append(np.array([0, 0, -1.0, 0.35]))
    K.append(2)
    return np.array(P, np.float32), np.array(K)


def form_old(rng, Lr):
    """今の形（crystal_gen.crystal の写し）: 不揃いな六角柱 + 6 面の尖り（先端 = 全長の 0.16〜0.34・軸から少しずらす）"""
    P, K = [], []
    rot = rng.uniform(0, math.pi / 3)
    taper_k = rng.uniform(0.0, 0.32)
    tip = rng.uniform(0.16, 0.34)
    tip = max(tip, min(0.6, 2.6 * (1.0 - taper_k) / Lr))
    lb = Lr * (1 - tip)
    tau = math.atan2(taper_k, lb)
    rad = [1.0 + 0.22 * rng.uniform(-1, 1) for _ in range(6)]
    for k in range(6):
        th = rot + (k + 0.5) * math.pi / 3
        a = 0.5 * (rad[k] + rad[(k + 1) % 6]) * math.cos(math.pi / 6)
        n = np.array([math.cos(th) * math.cos(tau), math.sin(th) * math.cos(tau), math.sin(tau)])
        P.append(np.append(n, n @ np.array([a * math.cos(th), a * math.sin(th), 0.0])))
        K.append(0)
    apex = np.array([rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3), Lr])
    for k in range(6):
        th = rot + (k + 0.5) * math.pi / 3
        rr = (1 - taper_k) * math.cos(math.pi / 6)
        phi = math.atan2(Lr * tip, rr)             # 面の法線の軸からの角
        phi = math.pi / 2 - (math.pi / 2 - phi)
        n = np.array([math.cos(th) * math.sin(phi), math.sin(th) * math.sin(phi), math.cos(phi)])
        P.append(np.append(n, n @ apex))
        K.append(1)
    P.append(np.array([0, 0, -1.0, 0.35]))
    K.append(2)
    return np.array(P, np.float32), np.array(K)


def make_cluster(seed, new=True):
    """群れ = 地面の下の 1 点（根）から扇に開く。大 3・中 7・小 14（小は大の足元に寄る）。戻り = 結晶の表（世界の面の式つき）"""
    rng = np.random.default_rng(seed)
    root = np.array([0.0, 0.0, -1.6])
    specs = []
    for i in range(3):
        specs.append((rng.uniform(6.4, 9.2), rng.uniform(6.0, 8.4), rng.uniform(2.0, 15.0)))
    for i in range(7):
        specs.append((rng.uniform(2.6, 5.2), rng.uniform(4.6, 6.8), rng.uniform(18.0, 44.0)))
    for i in range(16):
        specs.append((rng.uniform(0.7, 2.1), rng.uniform(3.0, 4.8), rng.uniform(22.0, 60.0)))
    kinds = ["point", "point", "taper", "tabular", "chisel", "broken", "needle"]
    out = []
    for i, (L, asp, tilt) in enumerate(specs):
        az = rng.uniform(0, 2 * math.pi) if i >= 3 else (i * 2.1 + rng.uniform(-0.5, 0.5))
        tl = math.radians(tilt)
        ax = np.array([math.sin(tl) * math.cos(az), math.sin(tl) * math.sin(az), math.cos(tl)])
        # 根から軸に沿って地面（z = 0）まで進んだ点が根元
        base = root + ax * ((0.0 - root[2]) / ax[2])
        if i >= 10:                # 小 = 大・中の足元へ寄せる（根元の密集）。向きは足元から外へ
            j = rng.integers(0, 10)
            a2 = rng.uniform(0, 2 * math.pi)
            base = out[j]["O"] + np.array([math.cos(a2), math.sin(a2), 0.0]) * out[j]["s"] * rng.uniform(1.0, 2.2)
            ax = np.array([math.sin(tl) * math.cos(a2), math.sin(tl) * math.sin(a2), math.cos(tl)])
        s = L / asp
        e1 = norm(np.cross(ax, np.array([0.0, 0.0, 1.0]) if abs(ax[2]) < 0.99 else np.array([1.0, 0.0, 0.0])))
        e2 = np.cross(ax, e1)
        R = np.stack([e1, e2, ax], 1)           # 局所 → 世界
        prng = np.random.default_rng(seed * 1000 + i)
        if new:
            Pl, Kd = form_new(prng, asp, kinds[int(prng.integers(0, len(kinds)))] if i >= 1 else "point")
        else:
            Pl, Kd = form_old(prng, asp)
        nw = Pl[:, :3] @ R.T
        dw = Pl[:, 3] * s + nw @ base
        out.append({"O": base.astype(np.float32), "ax": ax.astype(np.float32), "s": float(s), "L": float(L), "n": nw.astype(np.float32), "d": dw.astype(np.float32),
                    "kind": Kd, "phase": float(prng.uniform(0, 6.28)), "seed": float(i)})
    return out


def make_rocks(seed):
    """母岩 = 暗い岩の塊（凸の多面体）を根元に半分埋める。結晶が「暗い石から生える」= 明暗の対比と接地"""
    rng = np.random.default_rng(seed + 99)
    out = []
    for i in range(9):
        a = rng.uniform(0, 2 * math.pi)
        d = rng.uniform(0.6, 4.6)
        ctr = np.array([d * math.cos(a), d * math.sin(a), rng.uniform(-0.5, 0.15)])
        r = rng.uniform(0.55, 1.25)
        ns, ds = [], []
        for ax_ in range(3):                    # 外接の箱（閉じた凸の塊にする）
            for sg in (-1.0, 1.0):
                v = np.zeros(3)
                v[ax_] = sg
                ns.append(v)
                ds.append(v @ ctr + r * (0.6 if (ax_ == 2 and sg > 0) else 1.0))
        for _k in range(11):
            v = rng.normal(size=3)
            v /= np.linalg.norm(v)
            ns.append(v)
            ds.append(v @ ctr + r * rng.uniform(0.55, 1.0) * (0.55 if v[2] > 0.6 else 1.0))
        out.append({"n": np.array(ns, np.float32), "d": np.array(ds, np.float32), "rock": True, "O": ctr.astype(np.float32), "s": float(r)})
    return out


# ------------------------------------------------------------------ 描く
def camera(W, H, yaw_off=0.0):
    eye = np.array([-4.5, -14.5, 2.6], np.float32)
    tgt = np.array([0.3, 0.0, 3.4], np.float32)
    f = norm(tgt - eye)
    if yaw_off:
        c, s = math.cos(math.radians(yaw_off)), math.sin(math.radians(yaw_off))
        rel = eye - tgt
        eye = tgt + np.array([rel[0] * c - rel[1] * s, rel[0] * s + rel[1] * c, rel[2]], np.float32)
        f = norm(tgt - eye)
    r = norm(np.cross(f, np.array([0, 0, 1.0], np.float32)))
    u = np.cross(r, f)
    fov = math.radians(56.0)
    xs = (np.arange(W) + 0.5) / W * 2 - 1
    ys = 1 - (np.arange(H) + 0.5) / H * 2
    X, Y = np.meshgrid(xs * math.tan(fov / 2), ys * math.tan(fov / 2) * H / W)
    D = norm(f[None, None, :] + X[..., None] * r[None, None, :] + Y[..., None] * u[None, None, :]).astype(np.float32)
    return eye, D


def trace_primary(eye, D, crys):
    Hh, Ww, _ = D.shape
    best_t = np.full((Hh, Ww), np.inf, np.float32)
    best_c = np.full((Hh, Ww), -1, np.int32)
    best_j = np.zeros((Hh, Ww), np.int32)
    for ci, c in enumerate(crys):
        den = D @ c["n"].T                      # (H, W, m)
        num = c["d"] - c["n"] @ eye             # (m,)
        with np.errstate(divide="ignore", invalid="ignore"):
            t = num / den
        t_in = np.where(den < -1e-7, t, -np.inf)
        t_out = np.where(den > 1e-7, t, np.inf)
        outside_par = ((np.abs(den) <= 1e-7) & (num < 0)).any(-1)
        te = t_in.max(-1)
        je = t_in.argmax(-1)
        tx = t_out.min(-1)
        hit = (te < tx) & (te > 0.01) & ~outside_par & (te < best_t)
        best_t = np.where(hit, te, best_t)
        best_c = np.where(hit, ci, best_c)
        best_j = np.where(hit, je, best_j)
    return best_t, best_c, best_j


def shadow(P, crys):
    """P（n, 3）から太陽へ向かう線が結晶に当たるか"""
    sh = np.zeros(P.shape[0], bool)
    for c in crys:
        den = c["n"] @ SUN
        num = c["d"][None, :] - P @ c["n"].T
        with np.errstate(divide="ignore", invalid="ignore"):
            t = num / den[None, :]
        te = np.where(den[None, :] < -1e-7, t, -np.inf).max(-1)
        tx = np.where(den[None, :] > 1e-7, t, np.inf).min(-1)
        sh |= (te < tx) & (tx > 0.02)
    return sh


def shade_gem(P, V, c, j, opt):
    """結晶 c の表の面 j に当たった画素（n 個）の色（線形）"""
    n = c["n"][j]                                # (n, 3)
    kind = c["kind"][j]
    Nf = n.copy()
    if opt.get("stria", True):
        zl = ((P - c["O"]) @ c["ax"]) / c["s"]
        lam = 0.21
        gain = 0.35 + 0.65 * np.abs(np.sin(j * 2.399 + c["phase"]))            # 面ごとに筋の強さが違う
        w = (0.026 * np.sin(2 * math.pi * zl / lam + c["phase"]) + 0.018 * np.sin(2 * math.pi * zl / (lam * 2.3) + 1.7 * c["phase"])) * gain
        w = w * (kind == 0)                      # 柱の面だけ（横筋 = 軸の向きへ法線を揺らす）
        Nf = norm(n + w[:, None] * c["ax"][None, :])
    if opt.get("bevel", True):
        # 縁の面取り: いちばん近い隣の面までの距離が幅 b より小さければ、法線を隣の面へ寄せる（縁が光を拾う）
        dist = (c["d"][None, :] - P @ c["n"].T)                    # 各面までの距離（中が正）
        dist[np.arange(P.shape[0]), j] = np.inf
        j2 = dist.argmin(-1)
        d2 = dist[np.arange(P.shape[0]), j2]
        b = 0.045 * c["s"]
        wgt = np.clip(1 - d2 / b, 0, 1) * 0.5
        Nf = norm(Nf + wgt[:, None] * c["n"][j2])
    cosv = np.clip(-(V * Nf).sum(-1, keepdims=True), 0, 1)
    Fr = F0 + (1 - F0) * (1 - cosv) ** 5
    Rd = V + 2 * cosv * Nf
    col = Fr * genv(Rd, opt.get("flatenv", False))
    if opt.get("glitter", True) and not opt.get("flatenv", False):
        # ⑨ 微小な面のきらめき: 表の面を 5cm の升に分け、升ごとに少し違う向きの小さな面があるとして、太陽の鏡の向きに合った升だけが光る（視点で入れ替わる）
        cell = np.floor(P / 0.05)
        r1 = hash3(cell + 3.1) * 2 - 1
        r2 = hash3(cell + 17.7) * 2 - 1
        r3 = hash3(cell + 41.3)
        t1 = norm(np.cross(n, c["ax"][None, :]) + 1e-6)
        t2 = np.cross(n, t1)
        nm = norm(Nf + 0.24 * (r1[:, None] * t1 + r2[:, None] * t2))
        cm = np.clip(-(V * nm).sum(-1, keepdims=True), 0, 1)
        rm = V + 2 * cm * nm
        ang = np.degrees(np.arccos(np.clip((rm * SUN).sum(-1), -1, 1)))
        col = col + SUN_COL[None, :] * (60.0 * np.exp(-(ang / 1.7) ** 2) * (r3 > 0.2))[:, None]
        # 縁（面取り）の太陽の照り返し = 少し粗い鏡
        hv = norm(SUN[None, :] - V)
        col = col + SUN_COL[None, :] * (9.0 * np.clip((Nf * hv).sum(-1), 0, 1) ** 900 * (wgt > 0.02 if opt.get("bevel", True) else 0))[:, None]
    # 中へ
    eta = 1.0 / IOR
    k = 1 - eta * eta * (1 - cosv * cosv)
    T = norm(eta * V + (eta * cosv - np.sqrt(np.maximum(k, 0))) * Nf)
    thr = (1 - Fr) * np.ones((P.shape[0], 3), np.float32)
    acc = np.zeros((P.shape[0], 3), np.float32)
    Pc = P - 1e-3 * n
    alive = np.ones(P.shape[0], bool)
    nb = opt.get("bounces", 5)
    for b in range(nb):
        den = T @ c["n"].T
        num = c["d"][None, :] - Pc @ c["n"].T
        with np.errstate(divide="ignore", invalid="ignore"):
            t = np.where(den > 1e-6, num / den, np.inf)
        tt = np.maximum(t.min(-1), 0.0)
        jj = t.argmin(-1)
        Pn = Pc + tt[:, None] * T
        tn = tt / c["s"]
        # 吸収（通った長さ）
        thr = thr * np.exp(-ABSORB[None, :] * tn[:, None] * opt.get("absorb", 1.0))
        # 芯の光: 線分 Pc→Pn と軸の最短距離
        w0 = Pc - c["O"]
        a_ = (T * T).sum(-1)
        b_ = T @ c["ax"]
        d_ = (T * w0).sum(-1)
        e_ = w0 @ c["ax"]
        den2 = np.maximum(a_ - b_ * b_, 1e-6)
        sc = np.clip((b_ * e_ - d_) / den2, 0, tt)
        Pm = Pc + sc[:, None] * T
        ax_t = np.clip(((Pm - c["O"]) @ c["ax"]), -0.3 * c["s"], c["L"] * 0.92)
        dm = np.linalg.norm(Pm - (c["O"] + ax_t[:, None] * c["ax"]), axis=-1) / c["s"]
        hfrac = np.clip(ax_t / c["L"], 0, 1)
        core = np.exp(-(dm / 0.22) ** 2) * (0.25 + 0.75 * (1 - hfrac)) * opt.get("core", 1.0)
        acc = acc + thr * CORE_COL[None, :] * core[:, None] * 0.55 * alive[:, None]
        # 乳白（根元ほど濃い・雲のむら）
        zm = np.clip((((Pc + Pn) * 0.5 - c["O"]) @ c["ax"]) / c["L"], 0, 1)
        cloud = vnoise(((Pc + Pn) * 0.5) / c["s"] * 2.3 + c["seed"] * 7.0)
        dens = np.clip(0.9 - 3.6 * zm, 0, 1) * (0.25 + 0.75 * cloud)
        am = (1 - np.exp(-1.7 * dens * tn)) * opt.get("milk", 1.0)
        acc = acc + thr * MILK_COL[None, :] * am[:, None] * 0.55 * alive[:, None]
        thr = thr * (1 - am[:, None])
        # 内部の割れ目（ベール）: 結晶ごとに 3 枚の面。線分が面を横切り、むらの模様の中なら、面が拾う光を足す（視点でずれる）
        if opt.get("veil", True):
            for vi in range(3):
                vn = norm(np.array([math.sin(c["seed"] * 1.7 + vi * 2.1), math.cos(c["seed"] * 0.9 + vi * 1.3), 0.35 * math.sin(c["seed"] + vi)], np.float32))
                vd = (c["O"] + c["ax"] * c["L"] * (0.25 + 0.22 * vi)) @ vn
                dn = T @ vn
                with np.errstate(divide="ignore", invalid="ignore"):
                    tv = (vd - Pc @ vn) / dn
                cross = (tv > 0) & (tv < tt) & np.isfinite(tv)
                Pv = Pc + np.where(cross, tv, 0)[:, None] * T
                msk = np.clip(vnoise(Pv / c["s"] * 3.1 + vi * 11.0 + c["seed"]) * 2.4 - 1.0, 0, 1) * cross * alive
                rv = T - 2 * dn[:, None] * vn[None, :]
                acc = acc + thr * msk[:, None] * genv(norm(rv), opt.get("flatenv", False)) * 0.22
                thr = thr * (1 - 0.25 * msk[:, None])
        nrm = c["n"][jj]
        cosi = np.clip((T * nrm).sum(-1), 0, 1)
        isbase = c["kind"][jj] == 2
        acc = acc + thr * ROOT_COL[None, :] * 0.55 * (isbase & alive)[:, None]
        alive = alive & ~isbase
        sin2 = IOR * IOR * (1 - cosi * cosi)
        tir = sin2 >= 1.0
        cost = np.sqrt(np.maximum(1 - sin2, 0))
        rs = ((IOR * cosi - cost) / np.maximum(IOR * cosi + cost, 1e-6)) ** 2
        rp = ((cosi - IOR * cost) / np.maximum(cosi + IOR * cost, 1e-6)) ** 2
        Fi = np.where(tir, 1.0, 0.5 * (rs + rp))
        ex = alive & ~tir
        if ex.any():
            if opt.get("disp", True):
                o = np.zeros((int(ex.sum()), 3), np.float32)
                for ch, dn in enumerate((-0.012, 0.0, 0.014)):
                    nn = IOR + dn
                    s2 = nn * nn * (1 - cosi[ex] ** 2)
                    ct = np.sqrt(np.maximum(1 - s2, 0))
                    E = norm(nn * T[ex] + (ct - nn * cosi[ex])[:, None] * nrm[ex])
                    o[:, ch] = genv(E, opt.get("flatenv", False))[:, ch]
            else:
                E = norm(IOR * T[ex] + (cost[ex] - IOR * cosi[ex])[:, None] * nrm[ex])
                o = genv(E, opt.get("flatenv", False))
            acc[ex] += thr[ex] * (1 - Fi[ex])[:, None] * o
        thr = thr * Fi[:, None]
        T = norm(T - 2 * cosi[:, None] * nrm)
        Pc = Pn - 1e-3 * nrm
    acc = acc + thr * np.array([0.16, 0.12, 0.30], np.float32)[None, :] * alive[:, None]      # 追い切れなかった分 = 平均の明るさ
    return col + acc


def shade_old(P, V, c, j, lit):
    """(a) を模した不透明のパステル: 拡散 + 艶（クリアコート相当）+ 段の濃淡"""
    n = c["n"][j]
    alb = np.array([0.66, 0.52, 0.86], np.float32)
    hfrac = np.clip(((P - c["O"]) @ c["ax"]) / c["L"], 0, 1)
    nl = np.clip(n @ SUN, 0, 1) * lit
    amb = np.array([0.62, 0.52, 0.80], np.float32) * (0.5 + 0.5 * n[:, 2:3]) * 1.0
    col = alb[None, :] * (SUN_COL[None, :] * nl[:, None] * 0.55 + amb) * (0.75 + 0.35 * hfrac[:, None])
    cosv = np.clip(-(V * n).sum(-1, keepdims=True), 0, 1)
    Fr = 0.04 + 0.96 * (1 - cosv) ** 5
    Rd = V + 2 * cosv * n
    hv = norm(SUN[None, :] - V)
    spec = np.clip((n * hv).sum(-1), 0, 1) ** 220 * 6.0 * lit
    col = col + Fr * np.array([0.62, 0.52, 0.80], np.float32) + SUN_COL[None, :] * spec[:, None]
    return col + np.array([0.20, 0.16, 0.30], np.float32) * (0.4 + 0.6 * hfrac[:, None])     # 発光（下が暗く上が明るい）


def render(W, variant, yaw=0.0, seed=7):
    H = W * 9 // 16
    new = variant != "old"
    crys = make_cluster(seed, new)
    rocks = make_rocks(seed) if new else []
    eye, D = camera(W, H, yaw)
    t, cid, jid = trace_primary(eye, D, crys + rocks)
    img = env(D, variant == "v2_flatenv")
    # 地面（濡れた暗い床）
    with np.errstate(divide="ignore"):
        tg = np.where(D[..., 2] < -1e-5, -eye[2] / D[..., 2], np.inf)
    gnd = (tg < t) & np.isfinite(tg)
    Pg = eye[None, :] + tg[gnd][:, None] * D[gnd]
    sh = shadow(Pg + np.array([0, 0, 0.01], np.float32), crys + rocks)
    rho = np.linalg.norm(Pg[:, :2], axis=-1)
    alb = np.array([0.060, 0.055, 0.115], np.float32) * (0.8 + 0.4 * vnoise(Pg * 0.9)[:, None])
    Rg = D[gnd] * np.array([1, 1, -1], np.float32)
    fr = 0.03 + 0.97 * (1 - np.clip(-D[gnd][:, 2:3], 0, 1)) ** 5
    gcol = alb * (SUN_COL * SUN[2] * 2.6 * (~sh)[:, None] + np.array([0.62, 0.52, 0.80], np.float32) * 0.9) + fr * env(Rg, variant == "v2_flatenv") * 0.55
    if new:
        gcol = gcol + ROOT_COL[None, :] * 0.10 * np.exp(-(rho / 6.5) ** 2)[:, None]      # 根元の光が床に落ちる
    gcol = gcol * (0.45 + 0.55 * np.clip(rho / 3.2, 0, 1))[:, None]                       # 接地の陰（根元のまわり）
    img[gnd] = gcol
    hit = np.isfinite(t) & (cid >= 0) & ~((tg < t) & np.isfinite(tg))
    opt = {"glitter": variant != "v2_noglitter", "bevel": variant != "v2_nobevel", "veil": variant != "v2_noveil", "stria": variant != "v2_nostria", "bounces": 1 if variant == "v2_nobounce" else 5, "flatenv": variant == "v2_flatenv"}
    for ri, rk in enumerate(rocks):
        m = hit & (cid == len(crys) + ri)
        if not m.any():
            continue
        P = eye[None, :] + t[m][:, None] * D[m]
        n = rk["n"][jid[m]]
        lit = ~shadow(P + 2e-2 * n, crys + [q for k, q in enumerate(rocks) if k != ri])
        tex = 0.7 + 0.6 * vnoise(P * 2.2) * vnoise(P * 7.0 + 3.0)
        alb = np.array([0.075, 0.062, 0.115], np.float32)[None, :] * tex[:, None]
        nl = np.clip(n @ SUN, 0, 1) * lit
        up = 0.5 + 0.5 * n[:, 2:3]
        frost = np.clip((n[:, 2:3] - 0.55) / 0.3, 0, 1) * np.array([0.30, 0.26, 0.42], np.float32)[None, :] * (0.5 + 0.5 * vnoise(P * 3.3))[:, None]   # 上を向く面の薄い霜（情報）
        img[m] = (alb + frost) * (SUN_COL[None, :] * nl[:, None] * 2.6 + np.array([0.62, 0.52, 0.80], np.float32)[None, :] * up * 0.9)             + ROOT_COL[None, :] * 0.06 * np.exp(-(np.linalg.norm(P[:, :2], axis=-1) / 3.5) ** 2)[:, None]
    hit = hit & (cid < len(crys))
    for ci, c in enumerate(crys):
        m = hit & (cid == ci)
        if not m.any():
            continue
        P = eye[None, :] + t[m][:, None] * D[m]
        if new:
            img[m] = shade_gem(P, D[m], c, jid[m], opt)
        else:
            lit = ~shadow(P + 2e-2 * c["n"][jid[m]], [q for k, q in enumerate(crys) if k != ci])
            img[m] = shade_old(P, D[m], c, jid[m], lit)
    return img, hit


def tonemap(lin, exposure=0.82):
    x = np.maximum(lin * exposure, 0)
    # ブルーム（明るい所だけ・色を保つ）
    br = np.maximum(x - 1.0, 0)
    bl = np.stack([G.gauss(br[..., k], 5.0) for k in range(3)], -1) * 0.9 + np.stack([G.gauss(br[..., k], 14.0) for k in range(3)], -1) * 0.5
    x = x + bl
    y = (x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14)
    y = np.clip(y, 0, 1)
    s = np.where(y <= 0.0031308, y * 12.92, 1.055 * y ** (1 / 2.4) - 0.055)
    return (np.clip(s, 0, 1) * 255 + 0.5).astype(np.uint8)


def crystal_metrics(rgb, mask):
    L, _ = G.lstar(rgb)
    V = rgb.max(-1).astype(np.float32) / 255.0
    mn = rgb.min(-1).astype(np.float32) / 255.0
    S = np.where(V > 1e-6, (V - mn) / np.maximum(V, 1e-6), 0)
    n = int(mask.sum())
    sd = np.sqrt(np.maximum(G.box(L * L, 2) - G.box(L, 2) ** 2, 0))
    white = (L >= 96.0) & mask            # 白く飛んだ画素（薄紫の明るい面は数えない = V でなく L* で）
    comps = [c for c in G.components(white, 2) if len(c) <= 60]
    return {"px": n, "L_p5": float(np.percentile(L[mask], 5)), "L_p50": float(np.percentile(L[mask], 50)), "L_p95": float(np.percentile(L[mask], 95)),
            "L_p99": float(np.percentile(L[mask], 99)), "glint_contrast": float(np.percentile(L[mask], 99) - np.percentile(L[mask], 50)),
            "sparkle_per_100k": float(len(comps) / (n / 1e5)), "bright_frac": float(white.sum() / n),
            "dark_frac": float(((L < 30) & mask).sum() / n), "mosaic_sd": float(sd[mask].mean()), "sat": float(S[mask].mean())}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--w", type=int, default=960)
    ap.add_argument("--variants", default="old,v2,v2_nobounce,v2_nostria,v2_flatenv")
    ap.add_argument("--sweep", action="store_true")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    res = {}
    for v in a.variants.split(","):
        lin, hit = render(a.w, v)
        rgb = tonemap(lin)
        Image.fromarray(rgb).save(os.path.join(a.out, "proto_%s.png" % v))
        Image.fromarray((hit * 255).astype(np.uint8)).save(os.path.join(a.out, "proto_%s_mask.png" % v))
        res[v] = crystal_metrics(rgb, hit)
        if a.sweep and v in ("old", "v2"):
            lin2, hit2 = render(a.w, v, yaw=1.0)
            rgb2 = tonemap(lin2)
            Image.fromarray(rgb2).save(os.path.join(a.out, "proto_%s_yaw1.png" % v))
            b1 = (G.lstar(rgb)[0] >= 96.0) & hit
            b2 = (G.lstar(rgb2)[0] >= 96.0) & hit2
            # きらめきの入れ替わり = 1° 動かした後、同じ画素がきらめきのままである割合の逆（位置のずれを 3px まで許す）
            near = G.box(b2.astype(np.float32), 3) > 0
            res[v]["scint_change"] = float(1.0 - (b1 & near).sum() / max(1, b1.sum()))
            res[v]["sparkle_px_yaw0"], res[v]["sparkle_px_yaw1"] = int(b1.sum()), int(b2.sum())
        m = res[v]
        print("%-12s 結晶の画素 %7d ｜ L* p5 %.1f / p50 %.1f / p95 %.1f / p99 %.1f ｜ きらめきの差（p99 − p50）%.1f ｜ きらめきの塊 %.1f /10 万画素 ｜ 明るい画素 %.2f%% ｜ 暗い画素（L* < 30）%.1f%% ｜ 面の中の明暗 %.2f ｜ 彩度 %.2f%s" % (
            v, m["px"], m["L_p5"], m["L_p50"], m["L_p95"], m["L_p99"], m["glint_contrast"], m["sparkle_per_100k"], 100 * m["bright_frac"], 100 * m["dark_frac"], m["mosaic_sd"], m["sat"],
            (" ｜ 視点 1° で入れ替わるきらめき %.0f%%（%d → %d 画素）" % (100 * m["scint_change"], m["sparkle_px_yaw0"], m["sparkle_px_yaw1"])) if "scint_change" in m else ""))
    json.dump(res, open(os.path.join(a.out, "proto_metrics.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
