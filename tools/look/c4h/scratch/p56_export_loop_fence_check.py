# -*- coding: utf-8 -*-
"""C-4H 段 5: 書き出し（export_ue.build）に「リグの周回の道と柵の距離」の検査を常設する（台帳 C-323 の再発止め）。
前の検査（設計の [C2P-LOOP]）は走れる面の縁と当たりの柱だけを見て、柵（見えない当たりの箱 = 書き出しが作る）を見ていなかった
= 縁から 1.5 m の道が柵の面から 1.15 m なのに ✅ だった（OPERATOR 幅 3.20 で柵に 14,801 回当たった build 38）。
要 = 一番幅の広い機体の半幅 + 0.3 m（OPERATOR 1.60 → 1.9 m）。機体の大きさを変えたらここも変える（XGearCCTuning の RoleHullK・資産）。"""
import io

P = r"C:\Users\佐藤　陸\prismfall\prismfall\tools\c2n\kit\export_ue.py"
s = io.open(P, encoding="utf-8").read()


def sub(old, new):
    global s
    assert s.count(old) == 1, old[:90]
    s = s.replace(old, new)


sub('''def build(B, name, design_path, layout_path, gen_dir, out_json, dg):
''', '''# 🔴 C-4H 段 5（台帳 C-323）: リグの周回の道（B.loops_extra = 設計が足す周回）と柵の箱の距離。地上の区間だけ（葉の上・落下の区間は外す）
LOOP_FENCE_NEED_M = 1.9      # 一番幅の広い機体の半幅 + 0.3 m（OPERATOR 幅 3.20 m = 半幅 1.60・build 38 の [CC-GEAR]）。機体の大きさを変えたらここも


def loop_fence_check(B, fz, need=LOOP_FENCE_NEED_M):
    def bd(px, py, f):
        c, s_ = math.cos(math.radians(f["yaw"])), math.sin(math.radians(f["yaw"]))
        dx, dy = px - f["cx"], py - f["cy"]
        u = dx * c + dy * s_
        v = -dx * s_ + dy * c
        return math.hypot(max(0.0, abs(u) - f["len"] / 2), max(0.0, abs(v) - f["thick"] / 2))
    lines, n_bad = [], 0
    for lp in getattr(B, "loops_extra", None) or []:
        pts, lv = lp["pts"], lp.get("level") or [0] * len(lp["pts"])
        n = bad = 0
        best = (1e9, (0.0, 0.0))
        for k in range(len(pts)):
            k2 = (k + 1) % len(pts)
            if lv[k] or lv[k2] or (lp.get("drops") and k in lp["drops"]):
                continue
            (ax, ay), (bx, by) = pts[k], pts[k2]
            m = max(1, int(math.hypot(bx - ax, by - ay) / 0.25))
            for j in range(m):
                x, y = ax + (bx - ax) * j / m, ay + (by - ay) * j / m
                near = [f for f in fz if abs(f["cx"] - x) < 30.0 and abs(f["cy"] - y) < 30.0]
                d = min(bd(x, y, f) for f in near) if near else 99.0
                n += 1
                bad += d < need
                if d < best[0]:
                    best = (d, (x, y))
        n_bad += bad
        lines.append("[CC-KIT] 周回の道と柵 %-10s 地上の標本 %d ｜ 柵まで最短 %.2f m（%.1f, %.1f）｜ %.1f m 未満 %d %s" % (
            lp["name"], n, best[0], best[1][0], best[1][1], need, bad, "✅" if bad == 0 else "🔴"))
    lines.append("[CC-KIT] 周回の道と柵: 要 = 一番幅の広い機体の半幅 + 0.3 = %.1f m（OPERATOR 1.60）｜ %s" % (need, "✅ 全部" if n_bad == 0 else "🔴 %d 標本が近い（リグの機体が柵に擦る = C-323）" % n_bad))
    return lines, n_bad


def build(B, name, design_path, layout_path, gen_dir, out_json, dg):
''')
sub('''    fz, n_loop = fences(B)
    fence_counts = add_fence_visuals(B, fz)
''', '''    fz, n_loop = fences(B)
    lf_lines, lf_bad = loop_fence_check(B, fz)      # 🔴 C-4H 段 5: 周回の道と柵の距離（C-323）
    for ln_ in lf_lines:
        print(ln_)
    assert lf_bad == 0, "🔴 リグの周回の道が柵に近い（%d 標本）= 一番幅の広い機体が擦る（C-323）。設計の loop_* の値を見直す" % lf_bad
    fence_counts = add_fence_visuals(B, fz)
''')
io.open(P, "w", encoding="utf-8", newline="\n").write(s)
print("ok")
