#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""measure_active_stride.py — 活性 PE 歩行アニメの**歩幅速度を資産から導出**（v61 §3）。

見積（refSpeed=6.0）を廃し、**在庫の数値**で足の接地同期率を決めるための計測。

原則:
  walk クリップが in-place（root 前進 0）なら、歩幅は**脚の FK**にある。
  完全 FK で足（鉛直振幅最大のノード = paw）の世界位置を毎フレーム求め、
  前進軸の peak-to-peak = 世界歩幅 L。四足 walk は 1 周期で ~L 前進 →
  **歩幅速度 = L / 周期時間**（= rate1.0 の接地速度）。
  ゲームの rate = 実速 / 歩幅速度 で足が接地速度に一致（フットスライド解消）。

  🔴 実測で HELLHOUND walk_re.glb は歩幅速度 ≈ 0.11 m/s（高足踏みの遅い walk）。
     走行 ~11 m/s では ~100× 遅く、rate では滑りを根絶できない → [F] quadruped:run。

    py -3 tools/measure_active_stride.py <glb> [--span 3.0]
"""
import argparse
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conform_motion_inplace import load_glb, read_acc, model_height  # noqa: E402


def qmul(a, b):
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return [aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz]


def qrot(q, v):
    x, y, z, w = q
    vx, vy, vz = v
    tx = 2 * (y * vz - z * vy)
    ty = 2 * (z * vx - x * vz)
    tz = 2 * (x * vy - y * vx)
    return [vx + w * tx + (y * tz - z * ty), vy + w * ty + (z * tx - x * tz),
            vz + w * tz + (x * ty - y * tx)]


def measure(path, span_m):
    data, js, bin_off, bin_len = load_glb(path)
    nodes = js["nodes"]
    N = len(nodes)
    parent = {}
    for i in range(N):
        for c in nodes[i].get("children", []):
            parent[c] = i
    anim = js["animations"][0]
    rot_ch, tr_ch, alltimes = {}, {}, set()
    for ch in anim["channels"]:
        smp = anim["samplers"][ch["sampler"]]
        t = [x[0] for x in read_acc(data, bin_off, js, smp["input"])]
        v = read_acc(data, bin_off, js, smp["output"])
        (rot_ch if ch["target"]["path"] == "rotation"
         else tr_ch if ch["target"]["path"] == "translation" else {})[ch["target"]["node"]] = (t, v)
        alltimes.update(t)
    times = sorted(alltimes)
    dur = times[-1] - times[0]

    def samp(chan, node, tm, default):
        if node not in chan:
            return list(default)
        t, v = chan[node]
        if tm <= t[0]:
            return list(v[0])
        if tm >= t[-1]:
            return list(v[-1])
        for k in range(len(t) - 1):
            if t[k] <= tm <= t[k + 1]:
                a = (tm - t[k]) / max(1e-6, t[k + 1] - t[k])
                return [v[k][j] * (1 - a) + v[k + 1][j] * a for j in range(len(v[0]))]
        return list(v[-1])

    def wpos(i, tm, cache):
        if i in cache:
            return cache[i]
        nd = nodes[i]
        t0 = nd.get("translation", [0, 0, 0])
        r0 = nd.get("rotation", [0, 0, 0, 1])
        s0 = nd.get("scale", [1, 1, 1])
        t = samp(tr_ch, i, tm, t0)
        r = samp(rot_ch, i, tm, r0)
        n = math.sqrt(sum(c * c for c in r)) or 1.0
        r = [c / n for c in r]
        if i in parent:
            pp, pr = wpos(parent[i], tm, cache)
            wp = [pp[k] + qrot(pr, [t[0] * s0[0], t[1] * s0[1], t[2] * s0[2]])[k] for k in range(3)]
            wr = qmul(pr, r)
        else:
            wp, wr = list(t), list(r)
        cache[i] = (wp, wr)
        return cache[i]

    posns = {i: [] for i in range(N)}
    for tm in times:
        cache = {}
        for i in range(N):
            posns[i].append(wpos(i, tm, cache)[0])
    axamp = [max(posns[i][f][k] for i in range(N) for f in range(len(times)))
             - min(posns[i][f][k] for i in range(N) for f in range(len(times))) for k in range(3)]
    up = max(range(3), key=lambda k: axamp[k])
    horiz = [k for k in range(3) if k != up]
    paw = max(range(N), key=lambda i: max(p[up] for p in posns[i]) - min(p[up] for p in posns[i]))
    hamp = max((max(p[k] for p in posns[paw]) - min(p[k] for p in posns[paw]), k) for k in horiz)
    h = model_height(js, data, bin_off)
    scale = span_m / h if h > 0.01 else 1.0
    L_world = hamp[0] * scale
    return dict(node=nodes[paw].get("name"), dur=dur, L_world=L_world,
                stride_speed=(L_world / dur if dur > 0 else 0.0), scale=scale, h=h)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("glb")
    ap.add_argument("--span", type=float, default=3.0, help="conform 後の世界寸法[m]")
    a = ap.parse_args()
    r = measure(a.glb, a.span)
    print(f"[STRIDE] {os.path.basename(a.glb)} paw={r['node']} 素体={r['h']:.3f} scale={r['scale']:.3f}")
    print(f"[STRIDE] 周期={r['dur']:.3f}s 世界歩幅={r['L_world']:.3f}m → **歩幅速度={r['stride_speed']:.3f} m/s**")
    print(f"[STRIDE] → ActiveAnimRefMps に据える（rate = 実速 / 歩幅速度・clamp 0.35〜3.0）")
    if r['stride_speed'] < 1.0:
        print(f"[STRIDE] 🔴 歩幅速度 < 1 m/s = walk は遅い。走行速度では滑る → [F] quadruped:run 推奨")
    return 0


if __name__ == "__main__":
    sys.exit(main())
