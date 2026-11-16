# -*- coding: utf-8 -*-
# C-2P 段 1（実走 slope2a で見つけた 3 つ）:
#   1. 鎖の筒の壁が落とし口の縁の内側へ 7.5cm 出ていた = 棚になり、機体が床板の厚み 1.6m ぶん落ちた所で載って止まった → 筒の内面を縁の 0.30m 外へ
#   2. 足した周回の長い区間（葉の上 = 1 区間 119m）で「区間が 8 秒進まない」が誤って立つ → 10m 以下に刻む（道は同じ）
#   3. 対角の口（55°・125°・235°・305°）から回廊（幅 11m）へ直角に入る周回 = 旋回半径 11.6m の機体が内へ膨らんで結晶の輪に触れた（壁 47 回・継ぎ目 9.4cm）
#      → 口の直線と闘技場の弧のつなぎを半径 12m の円弧で丸める（手前から曲がり始める道）。設計が B.loop_fillet_r を持つ盤面だけ
import io
R = r"C:\Users\佐藤　陸\prismfall\prismfall"


def sub(rel, old, new, count=1):
    p = R + "\\" + rel
    s = io.open(p, encoding="utf-8", newline="").read()
    assert s.count(old) == count, (rel, old[:70], s.count(old))
    io.open(p, "w", encoding="utf-8", newline="").write(s.replace(old, new))
    print("ok", rel, "|", old[:50].replace("\n", " "))


D = r"tools\c2n\designer\design_c2p.py"
sub(D,
    "        for (ua, ub, off, half_w) in (((rhat[0], rhat[1], 0.0), lat, hr / 2, ht_w / 2), ((rhat[0], rhat[1], 0.0), lat, -hr / 2, ht_w / 2)):\n"
    "            T.obox(CHUTE, (hx + ua[0] * off, hy + ua[1] * off, zc_), ua, ub, (0.0, 0.0, 1.0), 0.075, half_w, hh_)\n"
    "        for off in (ht_w / 2, -ht_w / 2):\n"
    "            T.obox(CHUTE, (hx + lat[0] * off, hy + lat[1] * off, zc_), (rhat[0], rhat[1], 0.0), lat, (0.0, 0.0, 1.0), hr / 2, 0.075, hh_)\n",
    "        # 🔴 実装役（実走 slope2a）: 筒の壁の芯を落とし口の縁に置くと、壁の頭が縁の内側へ 7.5cm 出て棚になる = 機体が床板の厚み 1.6m ぶん落ちた所で\n"
    "        #    その棚に載って止まった（高さ 18.11m = 床板の下面 + 船体の半高）。筒の内面を縁の 0.30m 外へ（床板の穴の壁は 3.8° 傾く = 下面で 0.11m ずれる分も含む）\n"
    "        cm_ = 0.30\n"
    "        for (ua, ub, off, half_w) in (((rhat[0], rhat[1], 0.0), lat, hr / 2 + cm_ + 0.075, ht_w / 2 + cm_ + 0.15),\n"
    "                                      ((rhat[0], rhat[1], 0.0), lat, -(hr / 2 + cm_ + 0.075), ht_w / 2 + cm_ + 0.15)):\n"
    "            T.obox(CHUTE, (hx + ua[0] * off, hy + ua[1] * off, zc_), ua, ub, (0.0, 0.0, 1.0), 0.075, half_w, hh_)\n"
    "        for off in (ht_w / 2 + cm_ + 0.075, -(ht_w / 2 + cm_ + 0.075)):\n"
    "            T.obox(CHUTE, (hx + lat[0] * off, hy + lat[1] * off, zc_), (rhat[0], rhat[1], 0.0), lat, (0.0, 0.0, 1.0), hr / 2 + cm_ + 0.15, 0.075, hh_)\n")
sub(D,
    "    B.loop_arena_r = (44.5, 45.0, 44.0, 45.5, 46.0)        # 坂の周回の闘技場の弧 = 輪の外の回廊（r 39〜50）の中\n",
    "    B.loop_arena_r = (44.5, 45.0, 44.0, 45.5, 46.0)        # 坂の周回の闘技場の弧 = 輪の外の回廊（r 39〜50）の中\n"
    "    # 🔴 実装役（実走 slope2a）: 口の直線 → 回廊の弧 の直角の折れを円弧で丸める半径の候補 m（今の旋回半径 11.6m の機体が手前から曲がり始める道）。\n"
    "    #    丸めないと、対角の口（輪に入口が無い向き）から入る機体が内へ膨らんで結晶の輪に触れた（壁 47 回・継ぎ目 9.4cm）\n"
    "    B.loop_fillet_r = (12.0, 10.0, 8.0)\n")

E = r"tools\c2n\kit\export_ue.py"
sub(E,
    "def make_loops(B, spokes, r_mid=108.0, r_top=92.0, r_bot=48.0, clear_m=1.6, edge_m=1.3):\n",
    "def _fillet_line_circle(p0, d, ra, rho, tdir):\n"
    "    \"\"\"🔴 C-2P: 直線（点 p0 を通り向き d）と、原点中心・半径 ra の円を、半径 rho の円弧でつなぐ。円弧は ra の外・直線の tdir の側。\n"
    "       戻り = (直線の上の接点 T1, 円弧の点の列〔T1 の次 … T2 の前〕, 円の上の接点 T2)。作れなければ None\"\"\"\n"
    "    nx, ny = -d[1], d[0]\n"
    "    if nx * tdir[0] + ny * tdir[1] < 0:\n"
    "        nx, ny = -nx, -ny\n"
    "    ax, ay = p0[0] + rho * nx, p0[1] + rho * ny\n"
    "    ad = ax * d[0] + ay * d[1]\n"
    "    disc = ad * ad - (ax * ax + ay * ay) + (ra + rho) ** 2\n"
    "    if disc <= 0:\n"
    "        return None\n"
    "    cands = [-ad + math.sqrt(disc), -ad - math.sqrt(disc)]          # p0 + d·s が接点\n"
    "    best = None\n"
    "    for s in cands:\n"
    "        cx, cy = ax + d[0] * s, ay + d[1] * s\n"
    "        t1 = (p0[0] + d[0] * s, p0[1] + d[1] * s)\n"
    "        if math.hypot(*t1) < ra:                                      # 接点が円の内 = 違う方の解\n"
    "            continue\n"
    "        if best is None or abs(s) < abs(best[0]):\n"
    "            best = (s, cx, cy, t1)\n"
    "    if best is None:\n"
    "        return None\n"
    "    s, cx, cy, t1 = best\n"
    "    k = ra / (ra + rho)\n"
    "    t2 = (cx * k, cy * k)\n"
    "    a1, a2 = math.atan2(t1[1] - cy, t1[0] - cx), math.atan2(t2[1] - cy, t2[0] - cx)\n"
    "    da = (a2 - a1 + math.pi) % (2 * math.pi) - math.pi\n"
    "    n = max(2, int(abs(math.degrees(da)) / 10.0) + 1)\n"
    "    mid = [(cx + rho * math.cos(a1 + da * i / n), cy + rho * math.sin(a1 + da * i / n)) for i in range(1, n)]\n"
    "    return t1, mid, t2, s\n"
    "\n\n"
    "def make_loops(B, spokes, r_mid=108.0, r_top=92.0, r_bot=48.0, clear_m=1.6, edge_m=1.3):\n")
sub(E,
    "        for ra in getattr(B, \"loop_arena_r\", (44.0, 43.0, 45.0, 42.0, 46.0)):\n"
    "            p_in = down + arc(ra, a_in, b_in) + up\n"
    "            if not ok_path(p_in):\n"
    "                continue\n",
    "        for ra in getattr(B, \"loop_arena_r\", (44.0, 43.0, 45.0, 42.0, 46.0)):\n"
    "            p_in = None\n"
    "            # 🔴 C-2P: 口の直線 → 闘技場の弧 → 次の口の直線 の 2 つの直角の折れを円弧で丸める（設計が B.loop_fillet_r を持つ盤面だけ・大きい半径から試す）\n"
    "            for rho in tuple(getattr(B, \"loop_fillet_r\", ())) + (0.0,):\n"
    "                if rho <= 0.0:\n"
    "                    cand, fil = down + arc(ra, a_in, b_in) + up, 0.0\n"
    "                else:\n"
    "                    sgn = 1.0 if b_in >= a_in else -1.0\n"
    "                    def tang(g):\n"
    "                        return (-sgn * math.sin(math.radians(g)), sgn * math.cos(math.radians(g)))\n"
    "                    def unit(p, q):\n"
    "                        l_ = math.hypot(q[0] - p[0], q[1] - p[1])\n"
    "                        return ((q[0] - p[0]) / l_, (q[1] - p[1]) / l_)\n"
    "                    d_in = unit(down[-2], down[-1])                      # 口の直線の終わりの向き（内向き）\n"
    "                    d_out = unit(up[0], up[1])                          # 次の口の直線の始めの向き（外向き）\n"
    "                    f1 = _fillet_line_circle(down[-1], d_in, ra, rho, tang(a_in))\n"
    "                    t_end = tang(b_in)\n"
    "                    f2 = _fillet_line_circle(up[0], d_out, ra, rho, (-t_end[0], -t_end[1]))\n"
    "                    if f1 is None or f2 is None:\n"
    "                        continue\n"
    "                    (t1, m1, t2, s1), (u1, m2, u2, s2) = f1, f2\n"
    "                    g1, g2 = ang_near(t2, a_in), ang_near(u2, b_in)\n"
    "                    if (g2 - g1) * sgn < 2.0:                           # 弧が残らない（丸めどうしが重なる）\n"
    "                        continue\n"
    "                    # 直線の上の接点より先（内側）の点を落とす。接点が直線の端より内（s > 0）なら端までを残す\n"
    "                    keep_d = [p for p in down if (p[0] - t1[0]) * d_in[0] + (p[1] - t1[1]) * d_in[1] < -0.05]\n"
    "                    keep_u = [p for p in up if (p[0] - u1[0]) * d_out[0] + (p[1] - u1[1]) * d_out[1] > 0.05]\n"
    "                    if len(keep_d) < 2 or len(keep_u) < 2:\n"
    "                        continue\n"
    "                    cand = keep_d + [t1] + m1 + arc(ra, g1, g2) + m2[::-1] + [u1] + keep_u\n"
    "                    fil = rho\n"
    "                if ok_path(cand):\n"
    "                    p_in, fil_used = cand, fil\n"
    "                    break\n"
    "            if p_in is None:\n"
    "                continue\n")
sub(E,
    "            report.append(\"周回 %03d→%03d ✅ 長さ %.0fm（坂 2 本・口 %03d のずらし %s / 口 %03d のずらし %s・闘技場の弧 r %.0f・中環 r %.0f・当たりとの間 %.1fm・最大の曲がり %.0f°）\"\n"
    "                          % (a % 360, b % 360, L, a % 360, pa, b % 360, pb, ra, rm, clear_m, loop_max_turn(P)))\n",
    "            report.append(\"周回 %03d→%03d ✅ 長さ %.0fm（坂 2 本・口 %03d のずらし %s / 口 %03d のずらし %s・闘技場の弧 r %.1f・中環 r %.0f・当たりとの間 %.1fm・最大の曲がり %.0f°%s）\"\n"
    "                          % (a % 360, b % 360, L, a % 360, pa, b % 360, pb, ra, rm, clear_m, loop_max_turn(P),\n"
    "                             (\"・口と弧のつなぎ = 半径 %.0fm の円弧\" % fil) if fil > 0 else \"\"))\n")
sub(E,
    "        if best:\n            P, ra, rm = best\n",
    "        if best:\n            P, ra, rm, fil = best\n")
sub(E,
    "                if ok_path(P + [P[0]]):\n                    best = (P, ra, rm)\n                    break\n",
    "                if ok_path(P + [P[0]]):\n                    best = (P, ra, rm, fil_used)\n                    break\n")
sub(E,
    "    for lp in getattr(B, \"loops_extra\", None) or []:\n"
    "        lv_, dr_ = lp.get(\"level\") or [], set(lp.get(\"drops\") or [])\n"
    "        L.append(\"loop | %s | %s\" % (lp[\"name\"], \";\".join(\n"
    "            \"%.2f,%.2f%s%s\" % (p[0], p[1], \"^1\" if (k < len(lv_) and lv_[k]) else \"\", \"!drop\" if k in dr_ else \"\") for k, p in enumerate(lp[\"pts\"]))))\n",
    "    #   🔴 長い区間は 10m 以下に刻む（道は同じ）: 坂の周回の「区間が 8 秒進まない」は区間が短い前提 = 葉の上の 1 区間 119m は 11 m/s で 10.8 秒かかり、誤って立った（実走 slope2a）\n"
    "    for lp in getattr(B, \"loops_extra\", None) or []:\n"
    "        lv_, dr_ = lp.get(\"level\") or [], set(lp.get(\"drops\") or [])\n"
    "        pts_, cells = lp[\"pts\"], []\n"
    "        for k, p in enumerate(pts_):\n"
    "            q = pts_[(k + 1) % len(pts_)]\n"
    "            lvk = 1 if (k < len(lv_) and lv_[k]) else 0\n"
    "            cells.append(\"%.2f,%.2f%s%s\" % (p[0], p[1], \"^1\" if lvk else \"\", \"!drop\" if k in dr_ else \"\"))\n"
    "            seg = math.hypot(q[0] - p[0], q[1] - p[1])\n"
    "            lvq = 1 if (((k + 1) % len(pts_)) < len(lv_) and lv_[(k + 1) % len(pts_)]) else 0\n"
    "            if seg > 10.0 and k not in dr_:                        # 落ちる点の次の区間（落とし口 → 内部）は刻まない\n"
    "                nseg = int(math.ceil(seg / 10.0))\n"
    "                for i in range(1, nseg):\n"
    "                    cells.append(\"%.2f,%.2f%s\" % (p[0] + (q[0] - p[0]) * i / nseg, p[1] + (q[1] - p[1]) * i / nseg, \"^1\" if (lvk and lvq) else \"\"))\n"
    "        L.append(\"loop | %s | %s\" % (lp[\"name\"], \";\".join(cells)))\n")
print("all ok")
