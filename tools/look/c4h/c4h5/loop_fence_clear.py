# -*- coding: utf-8 -*-
"""C-4H 段 5: リグの周回の道と柵（見えない当たりの箱）の距離 = 設計の道具（export_ue.load_design）と柵の作り（export_ue.fences）をそのまま使う。
  py -3 -X utf8 tools/look/c4h/c4h5/loop_fence_clear.py [--isl-orbit R] [--isl-lane W] [--need 1.9]
  地上の区間だけ（level 0 = 葉の上と落下は外す）。道の点 0.25 m ごとに、柵の箱（中心・長さ・厚み・向き）までの最短距離を測る。
  要 = 一番幅の広い機体の半幅 + 0.3 m（OPERATOR 幅 3.20 → 1.9 m）。役割の半幅（build 38 の [CC-GEAR]）: ASSAULT 1.02 / DEFENDER 1.52 / OPERATOR 1.60"""
import argparse, math, os, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "tools", "c2n", "kit"))
import export_ue as EX  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--isl-orbit", type=float, default=None)
ap.add_argument("--isl-lane", type=float, default=None)
ap.add_argument("--ring-in", type=float, default=None)
ap.add_argument("--ring-out", type=float, default=None)
ap.add_argument("--need", type=float, default=1.9)
a = ap.parse_args()
B = EX.load_design(os.path.join(REPO, "tools", "c2n", "designer", "design_c2p.py"))
mod = B._design_mod
fz, _ = EX.fences(B)
for k, v in (("loop_isl_orbit", a.isl_orbit), ("loop_isl_lane", a.isl_lane), ("loop_ring_in_r", a.ring_in), ("loop_ring_out_r", a.ring_out)):
    if v is not None:
        mod.P[k] = v
loops = mod.make_extra_loops(B)
print("柵の箱 %d・設計の値: 外環 内 %.1f / 外 %.1f m・中州の周回の半径 %.1f m・入口の車線 %.1f m ｜ 要 %.2f m" % (
    len(fz), mod.P["loop_ring_in_r"], mod.P["loop_ring_out_r"], mod.P["loop_isl_orbit"], mod.P["loop_isl_lane"], a.need))


def box_dist(px, py, f):
    c, s = math.cos(math.radians(f["yaw"])), math.sin(math.radians(f["yaw"]))
    dx, dy = px - f["cx"], py - f["cy"]
    u = dx * c + dy * s
    v = -dx * s + dy * c
    return math.hypot(max(0.0, abs(u) - f["len"] / 2), max(0.0, abs(v) - f["thick"] / 2))


bad_all = 0
for lp in loops:
    pts, lv = lp["pts"], lp.get("level") or [0] * len(lp["pts"])
    n = bad = 0
    best = (1e9, None)
    for k in range(len(pts)):
        k2 = (k + 1) % len(pts)
        if lv[k] or lv[k2]:
            continue
        if lp.get("drops") and k in lp["drops"]:
            continue
        (ax, ay), (bx, by) = pts[k], pts[k2]
        L = math.hypot(bx - ax, by - ay)
        m = max(1, int(L / 0.25))
        for j in range(m):
            x, y = ax + (bx - ax) * j / m, ay + (by - ay) * j / m
            d = min(box_dist(x, y, f) for f in fz if abs(f["cx"] - x) < 30 and abs(f["cy"] - y) < 30) if any(abs(f["cx"] - x) < 30 and abs(f["cy"] - y) < 30 for f in fz) else 99.0
            n += 1
            bad += d < a.need
            if d < best[0]:
                best = (d, (x, y, k))
    bad_all += bad
    fit = best[0] - 0.3
    print("[C4H5-LOOP] %-11s 地上の標本 %5d ｜ 柵まで最短 %.2f m（%.1f, %.1f・区間 %d）｜ %.2f m 未満 %d %s ｜ 半幅 %.2f m の機体まで（ASSAULT 1.02 %s / DEFENDER 1.52 %s / OPERATOR 1.60 %s）" % (
        lp["name"], n, best[0], best[1][0], best[1][1], best[1][2], a.need, bad, "✅" if bad == 0 else "🔴", fit,
        "✅" if fit >= 1.02 else "🔴", "✅" if fit >= 1.52 else "🔴", "✅" if fit >= 1.60 else "🔴"))
print("[C4H5-LOOP] 計 %.2f m 未満 %d 標本" % (a.need, bad_all))
