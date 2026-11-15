# -*- coding: utf-8 -*-
"""ext0（設計役）: 増築の数を全部ここで出す（設計案の下書きの数はこの出力から写す）。
   py -3 -X utf8 -B tools/c2n/ext0/ext0_calc.py            → 印字 + tools/c2n/ext0/ext0_numbers.txt・ext0_params.json
   🔴 UE を走らせない。既存のファイルへ書かない（経路の覚え書きは作業 dir）。
   ラベル: 【事実】= コード・データから読んだ /【測】= 絵の画素から測った /【導】= 計算で導いた（UE で走らせていない）/【仮定】"""
import copy
import hashlib
import io
import json
import math
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import design_ext0 as X  # noqa: E402   （RT.CACHE を作業 dir へ向ける）
import ext0_refmap as RM  # noqa: E402

K, C, D, RT, G, P = X.K, X.C, X.D, X.RT, X.G, X.P
import n1_light as NL  # noqa: E402

REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
WORK = X.WORK
ROLES = K.ROLES                    # (名前, 最高速 m/s, 加速 m/s²)【事実】c2n_kit.ROLES = XGearCCTuning（VMax100 10・Acc100 4・MobCompress 0.5 × 機動 150/120/100/80%）
RESPAWN = K.RESPAWN_S              # 8 s【事実】c2n_kit（docs/78 では未裁定の暫定）
SUN_EL, SUN_AZ = 32.0, 180.0       # 【事実】design_default.LOOK
TAN_EL = math.tan(math.radians(SUN_EL))
OUT = []


def say(s=""):
    OUT.append(s)
    print(s)


def tt(L, v, a):
    return L / v + v / (2 * a)


# ================================================================ 盤面の写し（形は要らない = 走れる面・遮る物・場所だけ）
def light_clone(B0):
    B = copy.copy(B0)
    B.M = {k: G.Mesh(k) for k in B0.M}
    for a in ("decks", "solids", "sites", "labels", "cams", "slots", "routes", "lights", "spawns"):
        setattr(B, a, list(getattr(B0, a)))
    B._ctx = None
    return B


def deck_mask(d, Xg, Yg):
    g = d["geom"]
    if d["kind"] == "disc":
        return (Xg - g[0]) ** 2 + (Yg - g[1]) ** 2 <= g[2] ** 2
    if d["kind"] == "ring":
        R = np.hypot(Xg - g[0], Yg - g[1])
        A = (np.degrees(np.arctan2(Yg - g[1], Xg - g[0])) - g[4]) % 360.0
        return (R >= g[2]) & (R <= g[3]) & (A <= (g[5] - g[4]) + 1e-6)
    if d["kind"] == "line":
        ax, ay, bx, by, w = g
        dx, dy = bx - ax, by - ay
        t = ((Xg - ax) * dx + (Yg - ay) * dy) / (dx * dx + dy * dy)
        return (t >= 0) & (t <= 1) & (np.hypot(Xg - (ax + t * dx), Yg - (ay + t * dy)) <= w / 2)
    return K._poly_mask(Xg, Yg, g)


def grid_xy(B):
    R = B._R
    return np.meshgrid(R["x0"] + (np.arange(R["nx"]) + 0.5) * R["res"], R["y0"] + (np.arange(R["ny"]) + 0.5) * R["res"])


# ================================================================ 経路（点 → 点）
def grid_ctx(B):
    Pm, Xg, Yg = RT.free_grid(B)
    R = B._R
    return {"P": Pm, "X": Xg, "Y": Yg, "flat": bytearray(Pm.astype(np.uint8).tobytes()), "W": R["nx"], "R": R,
            "h": hashlib.sha1(Pm.astype(np.uint8).tobytes()).hexdigest()}


def route_pp(B, ctx, start, goal, goal_r, cache, name=""):
    """start → goal の goal_r 以内（goal = "CORE" なら制圧エリアの縁 r 50）。戻り = (3D の長さ, 2D の長さ, 折れ線)"""
    R, W, flat, Pm = ctx["R"], ctx["W"], ctx["flat"], ctx["P"]
    res = R["res"]
    key = hashlib.sha1((ctx["h"] + json.dumps([start, goal, goal_r])).encode()).hexdigest()
    if key in cache:
        pts = [tuple(p) for p in cache[key]["corners"]]
    else:
        xs = R["x0"] + (np.arange(R["nx"]) + 0.5) * res
        ys = R["y0"] + (np.arange(R["ny"]) + 0.5) * res

        def idx(x, y):
            i, j = int((x - R["x0"]) / res), int((y - R["y0"]) / res)
            if 0 <= i < R["nx"] and 0 <= j < R["ny"] and flat[j * W + i]:
                return j * W + i
            jj, ii = np.nonzero(Pm)
            m = int(np.argmin((ii - i) ** 2 + (jj - j) ** 2))
            return int(jj[m]) * W + int(ii[m])
        gx, gy = (0.0, 0.0) if goal == "CORE" else goal
        m = ((ctx["X"] - gx) ** 2 + (ctx["Y"] - gy) ** 2 <= goal_r ** 2) & Pm
        jj, ii = np.nonzero(m)
        T = set((jj * W + ii).tolist())
        if not T:
            raise SystemExit("🔴 経路の終点に通れる格子が無い: %s" % name)
        d, path = RT._dijkstra(flat, W, idx(*start), T)
        if path is None:
            raise SystemExit("🔴 経路なし: %s" % name)
        pp = RT._pull(flat, W, path)
        pts = [(float(xs[k % W]), float(ys[k // W])) for k in pp]
        pts[0] = (float(start[0]), float(start[1]))
        # 終点 = 最後の区間を終点の円で切る
        (px, py), (qx, qy) = pts[-2], pts[-1]
        a_ = (qx - px) ** 2 + (qy - py) ** 2
        b_ = 2 * ((px - gx) * (qx - px) + (py - gy) * (qy - py))
        c_ = (px - gx) ** 2 + (py - gy) ** 2 - goal_r ** 2
        disc = b_ * b_ - 4 * a_ * c_
        if a_ > 0 and disc >= 0:
            t = (-b_ - math.sqrt(disc)) / (2 * a_)
            if 0.0 <= t <= 1.0:
                pts[-1] = (px + t * (qx - px), py + t * (qy - py))
        cache[key] = {"name": name, "corners": pts}
    p3 = RT._densify_z(B, pts)
    L3 = sum(math.sqrt(sum((p3[k + 1][i] - p3[k][i]) ** 2 for i in range(3))) for k in range(len(p3) - 1))
    L2 = sum(math.hypot(pts[k + 1][0] - pts[k][0], pts[k + 1][1] - pts[k][1]) for k in range(len(pts) - 1))
    smax = 0.0
    for a, b in zip(p3, p3[1:]):
        h = math.hypot(b[0] - a[0], b[1] - a[1])
        if h > 0:
            smax = max(smax, math.degrees(math.atan2(abs(b[2] - a[2]), h)))
    return L3, L2, pts, smax


# ================================================================ 影（太陽 = 方位 180°・仰角 32°）
def rect_poly(cx, cy, L, T, yaw):
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    return [(cx + u * c - v * s, cy + u * s + v * c) for u, v in ((-L / 2, -T / 2), (L / 2, -T / 2), (L / 2, T / 2), (-L / 2, T / 2))]


def ngon(cx, cy, r, n=8):
    return [(cx + r * math.cos(2 * math.pi * k / n), cy + r * math.sin(2 * math.pi * k / n)) for k in range(n)]


def scan_x(poly, y):
    xs = []
    n = len(poly)
    for i in range(n):
        (x1, y1), (x2, y2) = poly[i], poly[(i + 1) % n]
        if (y1 > y) != (y2 > y):
            xs.append(x1 + (x2 - x1) * (y - y1) / (y2 - y1))
    return (min(xs), max(xs)) if len(xs) >= 2 else None


def shade(B, occ):
    """走れる面の格子ごとに、太陽（西・仰角 32°）への線が occ = [(多角形, z0, z1)] のどれかに当たるか"""
    R = B._R
    res = R["res"]
    top = R["top"]
    walk = top > -1e8
    S = np.zeros(top.shape, bool)
    xs = R["x0"] + (np.arange(R["nx"]) + 0.5) * res
    for poly, z0, z1 in occ:
        ys_ = [p[1] for p in poly]
        j0 = max(0, int((min(ys_) - R["y0"]) / res) - 1)
        j1 = min(R["ny"], int((max(ys_) - R["y0"]) / res) + 2)
        for j in range(j0, j1):
            y = R["y0"] + (j + 0.5) * res
            iv = scan_x(poly, y)
            if iv is None:
                continue
            w = walk[j]
            if not w.any():
                continue
            zr = np.where(w, top[j], 0.0)
            smin = np.maximum(0.0, (z0 - zr) / TAN_EL)
            smax = (z1 - zr) / TAN_EL
            # 太陽は西 = 影は東へ: 格子 (x, y) から西へ s 進んだ点 (x − s, y) が多角形の中
            hit = w & (smax > smin) & (xs - smax <= iv[1]) & (xs - smin >= iv[0])
            S[j] |= hit
    return S


def occ_existing(B):
    occ = []
    for s in B.solids:
        if s["z1"] > 0.3 and not s["name"].startswith(("isle_", "tb_")):
            occ.append((s["pts"], s["z0"], s["z1"]))
    for c in B.crys:
        for sx, sy in D._variants("xy")[:c["copies"]]:
            occ.append((ngon(sx * c["x"], sy * c["y"], max(1.0, c["spread"])), c["z"], c["top"]))
    return occ


def occ_new(B, state):
    occ = []
    e = B.ext0
    L_, T_, h_ = P["isl_cov"]
    for i in e["islands"]:
        cx, cy = i["c"]
        for (x, y, yaw) in i["covers"]:
            occ.append((rect_poly(x, y, L_, T_, yaw), X.Z_PLAZA, X.Z_PLAZA + h_))
        occ.append((ngon(cx, cy, P["ped_r"]), X.Z_PLAZA, X.Z_PLAZA + P["ped_h"]))
        occ.append((ngon(cx, cy, P["relic_r"], 6), P["relic_zc"] - P["relic_h"] / 2, P["relic_zc"] + P["relic_h"] / 2))
    tw, tt_, th_, toff = P["tb_tower"]
    for b in e["bridges"]:
        ang, rhat, that = b["ang"], b["rhat"], b["that"]
        for (x, y) in b["towers"]:
            occ.append((rect_poly(x, y, tw, tt_, ang), X.Z_ROAD, X.Z_ROAD + th_))
        rr = P["tb_rest_r"]
        occ.append((rect_poly(rhat[0] * rr, rhat[1] * rr, 4.0, 4.0, ang), X.Z_TER, X.deck_z(rr) - P["tb_thick"]))
        g = X.bridge_geom(ang)
        if state == "up":
            gu = X.bridge_geom(ang, 90.0)
            rh = P["tb_rh"]
            lean = rh - math.hypot(gu["tip"][0], gu["tip"][1])
            occ.append((rect_poly(rhat[0] * (rh - P["tb_thick"] / 2), rhat[1] * (rh - P["tb_thick"] / 2), P["tb_thick"], P["tb_w"], ang), X.Z_ROAD, gu["kink"][2]))
            rm = rh - (P["tb_thick"] + lean) / 2
            occ.append((rect_poly(rhat[0] * rm, rhat[1] * rm, P["tb_thick"] + lean, P["tb_w"], ang), gu["kink"][2], gu["tip"][2]))
            occ.append((rect_poly(rhat[0] * rm, rhat[1] * rm, P["tb_thick"] + lean, P["tb_head"][0], ang), gu["tip"][2] - P["tb_head"][1], gu["tip"][2]))
        else:
            r = P["tb_rh"]
            r_end = P["tb_tip_r"] + P["tb_head"][1]
            while r > r_end + 1e-6:
                r2 = max(r_end, r - 5.0)
                rm = (r + r2) / 2
                occ.append((rect_poly(rhat[0] * rm, rhat[1] * rm, r - r2, P["tb_w"], ang), X.deck_z(r) - P["tb_thick"], X.deck_z(r2) + P["tb_parapet"]))
                r = r2
            rm = P["tb_tip_r"] + P["tb_head"][1] / 2
            occ.append((rect_poly(rhat[0] * rm, rhat[1] * rm, P["tb_head"][1], P["tb_head"][0], ang), X.deck_z(r_end) - P["tb_thick"], X.deck_z(P["tb_tip_r"]) + 1.6))
    return occ


def regions(B):
    Xg, Yg = grid_xy(B)
    walk = B._R["top"] > -1e8
    R = np.hypot(Xg, Yg)
    by = {}
    for d in B.decks:
        if d["walk"]:
            by.setdefault(d["name"], np.zeros(walk.shape, bool))
            by[d["name"]] |= deck_mask(d, Xg, Yg)

    def U(*names):
        m = np.zeros(walk.shape, bool)
        for n_ in names:
            for k, v in by.items():
                if k == n_ or k.startswith(n_ + "_m"):
                    m |= v
        return m & walk
    S, N = Yg < 0, Yg > 0
    lane = U("lane_c") | U("ramp_c")
    flank = U("flank")
    out = {
        "青 中央レーン（+ 坂）": lane & S, "赤 中央レーン（+ 坂）": lane & N,
        "青 西の側面の道": flank & S & (Xg < 0), "赤 西の側面の道": flank & N & (Xg < 0),
        "青 東の側面の道": flank & S & (Xg > 0), "赤 東の側面の道": flank & N & (Xg > 0),
        "中環 南半分": U("ring_mid") & S, "中環 北半分": U("ring_mid") & N,
        "闘技場（r ≤ 50）南半分": walk & (R <= 50) & S, "闘技場（r ≤ 50）北半分": walk & (R <= 50) & N,
        "外環 南半分": U("outer_ring") & S, "外環 北半分": U("outer_ring") & N,
        "青 拠点": U("baseA"), "赤 拠点": U("baseB"),
        "中継 南": U("relay") & S, "中継 北": U("relay") & N,
        "今のサブ拠点の広場 西": U("sub") & (Xg < 0), "今のサブ拠点の広場 東": U("sub") & (Xg > 0),
    }
    for i in B.ext0["islands"]:
        out["中州 %s（%s の側）" % (i["name"], {"A": "青", "B": "赤"}[i["team"]])] = by["isle_%s" % i["name"]] & walk
        out["中州 %s の入口の橋" % i["name"]] = by["isle_ent_%s" % i["name"]] & walk & ~by["isle_%s" % i["name"]] & ~U("outer_ring")
    return out, walk


# ================================================================ 框の中の大きさ（走行のカメラ）
def drive_cam(x, y, yaw, zf=0.05):
    a = math.radians(yaw)
    return {"loc": [x - K.CAM_BACK * math.cos(a), y - K.CAM_BACK * math.sin(a), zf + K.CAM_H], "pitch": K.CAM_PITCH, "yaw": yaw, "hfov": K.CAM_HFOV}


def view_of(frm, zf, pts, toward=None):
    """frm = 機体の位置・toward = 向ける点（既定 = pts の重心）→ 各点の画面の位置・仰角"""
    tx = toward[0] if toward else sum(p[0] for p in pts) / len(pts)
    ty = toward[1] if toward else sum(p[1] for p in pts) / len(pts)
    yaw = math.degrees(math.atan2(ty - frm[1], tx - frm[0]))
    c = drive_cam(frm[0], frm[1], yaw, zf)
    out = []
    for p in pts:
        q = K.project(c, p, 1600, 900)
        d = math.hypot(p[0] - c["loc"][0], p[1] - c["loc"][1])
        out.append({"px": q, "el": math.degrees(math.atan2(p[2] - c["loc"][2], d)), "d": d})
    return out, c


# ================================================================ 本体
def main():
    t0 = time.time()
    say("# ext0_numbers.txt — tools/c2n/ext0/ext0_calc.py の出力そのまま（%s）" % time.strftime("%Y-%m-%d %H:%M"))
    say("# ラベル: 【事実】コード・データ /【測】絵の画素 /【導】計算（UE で走らせていない）/【仮定】。UE の ms・fps は測っていない。")
    say("")
    # ---------------------------------------------------------------- 土台の盤面
    import contextlib
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        B0 = C.make(routes=True, quiet=True)
    say("[EXT0-BASE] 土台 = design_c2nc.make()（盤面 B・1 文字も変えていない）｜ 走れる面 %.0f m²（1m 格子）｜ 経路の覚え書き = 作業 dir（%s）" % (
        float((B0._R["top"] > -1e8).sum()), os.path.basename(RT.CACHE)))
    N0 = B0.numbers()
    for r in N0["routes"]:
        if r["team"] == "A":
            say("  今の経路 %-8s %.1f m ｜ 到達 A/O/S/D %s s ｜ 復帰 D %s s【導】" % (
                r["name"], r["L"], " / ".join("%.1f" % x["travel"] for x in r["roles"]), " / ".join("%.1f" % x["D"] for x in r["roles"])))

    # ================================================================ 問い 1: 棚卸し
    say("")
    say("[EXT0-Q1] 今ある物の棚卸し（design_c2nc.make の Board から数えた【事実】）")
    Xg, Yg = grid_xy(B0)
    walk0 = B0._R["top"] > -1e8
    kinds = {}
    for s in B0.sites:
        kinds.setdefault(s["kind"], []).append(s)
    for k, v in kinds.items():
        say("  場所の行 kind=%-5s %d: %s" % (k, len(v), "・".join("%s (%.1f, %.1f)" % (s["name"], s["x"], s["y"]) for s in v)))
    for pre, lab in (("sub", "サブ拠点の広場"), ("relay", "中継の広場"), ("sat", "衛星（資源）の広場"), ("gate", "門の広場"), ("gate_road", "門の道")):
        ds = [d for d in B0.decks if d["walk"] and (d["name"] == pre or d["name"].startswith(pre + "_m"))]
        ar = [float((deck_mask(d, Xg, Yg) & walk0).sum()) for d in ds]
        g0 = ds[0]["geom"]
        say("  走れる面 %-10s %d 面 ｜ %s ｜ 1 面 %.0f m²・計 %.0f m²" % (
            lab, len(ds), ("円 r %.0f・中心 %s" % (g0[2], "・".join("(%.0f, %.0f)" % (d["geom"][0], d["geom"][1]) for d in ds))) if ds[0]["kind"] == "disc"
            else ("線 幅 %.0f・%s" % (g0[4], "・".join("(%.0f,%.0f)→(%.0f,%.0f)" % tuple(d["geom"][:4]) for d in ds))), ar[0], sum(ar)))
    for pre, lab, cls in (("sub_mark", "サブ拠点の標", "SUB"), ("relay_pylon", "中継の標", "RELAY"), ("sat_spire", "衛星の標", "RES")):
        ss = [s for s in B0.solids if s["name"].startswith(pre)]
        say("  標 %-8s %d 本（類 %s・三角形 %d）｜ 位置 %s ｜ 高さ z %.1f → %.1f（床の上 %.1f m）・当たりあり・走れる面の上のセル %d" % (
            lab, len(ss), cls, len(B0.M[cls].I) // 3,
            "・".join("(%.1f, %.1f)" % (sum(p[0] for p in s["pts"]) / len(s["pts"]), sum(p[1] for p in s["pts"]) / len(s["pts"])) for s in ss),
            ss[0]["z0"], ss[0]["z1"], ss[0]["z1"], sum(c_ for n_, c_, _ in B0.solid_rows if n_.startswith(pre))))
    cov = {}
    for s in B0.solids:
        for pre in ("plaza_cov", "lane_cov1", "lane_cov2", "sub_cov", "flank_cov", "parapet"):
            if s["name"].startswith(pre):
                cov[pre] = cov.get(pre, 0) + 1
    say("  遮蔽（高さ 1.8m・当たりあり）: %s ｜ 計 %d 基（胸壁を除く）" % ("・".join("%s %d" % kv for kv in cov.items()), sum(v for k, v in cov.items() if k != "parapet")))
    bj = os.path.join(REPO, "data", "cc_halo_b.build.json")
    PIECE = [2.11]
    try:
        bd = json.load(io.open(bj, encoding="utf-8"))
        cnt = {}
        for i_ in bd["instances"]:
            cnt[i_["kind"]] = cnt.get(i_["kind"], 0) + 1
        say("  建った結果 data/cc_halo_b.build.json（読んだ時刻のファイルの更新 %s・🔴 実装役が同時に書き換えている = 数は読んだ時点）: 置いた資産 %d 個・種類 %s" % (
            time.strftime("%m-%d %H:%M", time.localtime(os.path.getmtime(bj))), len(bd["instances"]), json.dumps(cnt, ensure_ascii=False)))
        say("  建った結果の柵（当たりの箱）: 外環 %d 枚 %.0f m・それ以外の縁 %d 枚 %.0f m ｜ 外環の腰壁（見える）%d 個 = 1 個 %.2f m【事実】" % (
            bd["fence_counts"]["n"]["fence_outer"], bd["fence_counts"]["len"]["fence_outer"], bd["fence_counts"]["n"]["fence_inner"], bd["fence_counts"]["len"]["fence_inner"],
            cnt.get("s2_waist", 0), bd["fence_counts"]["len"]["fence_outer"] / max(1, cnt.get("s2_waist", 1))))
        PIECE[0] = bd["fence_counts"]["len"]["fence_outer"] / max(1, cnt.get("s2_waist", 1))
    except Exception as ex:
        say("  建った結果の読み取りに失敗: %s" % ex)
    lay = io.open(os.path.join(REPO, "data", "cc_halo_b.txt"), encoding="utf-8").read().splitlines()
    say("  配置ファイル data/cc_halo_b.txt: site 行 %d（%s）・param site_lights = %s【事実】" % (
        sum(1 for ln in lay if ln.startswith("site |")),
        "・".join("%s %d" % (k, sum(1 for ln in lay if ln.startswith("site |") and ln.split("|")[2].strip() == k)) for k in ("core", "base", "sub", "relay", "res", "gate")),
        next((ln.split("|")[2].strip() for ln in lay if ln.startswith("param | site_lights")), "?")))

    # ================================================================ 問い 2: 参照 → 盤面
    say("")
    say("[EXT0-Q2] 参照の印 → 盤面の座標（ext0_refmap.py）")
    import contextlib as _cl
    b2 = io.StringIO()
    with _cl.redirect_stdout(b2):
        ref, ref_lines = RM.main()
    for ln in ref_lines:
        say("  " + ln)
    # 4 つの読み（丸 1・丸 2 を 180° 回した物 × z 0 / −14）の平均
    reads = []
    for k, isl in enumerate(ref["islands"]):
        for z in ("z0", "z-14"):
            c = isl[z]["center"]
            reads.append((c[0], c[1]) if k == 1 else (-c[0], -c[1]))
    mx, my = sum(p[0] for p in reads) / 4, sum(p[1] for p in reads) / 4
    sd = math.sqrt(sum((p[0] - mx) ** 2 + (p[1] - my) ** 2 for p in reads) / 4)
    say("  中州の読み 4 つ（赤丸 2 と、赤丸 1 を 180° 回した物 × z 0 / z −14）を南東にそろえた平均: (%.1f, %.1f) = r %.1f・方位 %.1f° ｜ 読みのばらつき（平均からの距離の rms）%.1f m【導】" % (
        mx, my, math.hypot(mx, my), math.degrees(math.atan2(my, mx)) % 360, sd))
    dc = X.th(P["isl_r_c"], P["isl_ang"])
    say("  既定案の中州の中心（南東）(%.1f, %.1f) = r %.0f・方位 %.0f° ｜ 平均との差 %.1f m ｜ 4 つの読みとの差 %s m【導】" % (
        dc[0], dc[1], P["isl_r_c"], P["isl_ang"], math.hypot(dc[0] - mx, dc[1] - my), " / ".join("%.1f" % math.hypot(dc[0] - p[0], dc[1] - p[1]) for p in reads)))
    ents = [ref["islands"][1]["entry"]["outer_ang"], (ref["islands"][0]["entry"]["outer_ang"] + 180.0) % 360.0]
    heads = [ref["islands"][1]["entry"]["dir_deg"], (ref["islands"][0]["entry"]["dir_deg"] + 180.0) % 360.0]
    lens = [ref["islands"][1]["entry"]["len_m"], ref["islands"][0]["entry"]["len_m"]]
    gi = X.island_geom(P["isl_ang"], P["ent_ang"])
    say("  入口の読み（南東にそろえた）: 外環の根元の方位 %.1f° / %.1f°・向き %.1f° / %.1f°・長さ %.1f / %.1f m ｜ 既定案 = 根元 %.0f°・向き %.1f°・長さ（外環の内の縁 → 中州の縁）%.1f m【導】" % (
        ents[0], ents[1], heads[0], heads[1], lens[0], lens[1], P["ent_ang"], gi["head"], gi["gap_len"]))
    bro = [ref["bridges"][0]["root_ang"], (ref["bridges"][1]["root_ang"] + 180.0) % 360.0]
    say("  橋の読み: 根元の方位 %.1f°（北東）/ %.1f°（南西）= 北東にそろえると %.1f° / %.1f°・平均 %.1f° ｜ 先 r %.1f / %.1f m・z %.1f / %.1f m ｜ 既定案 = 方位 %.0f°（南西）/ %.0f°（北東）・先 r %.1f m・z %.2f m【導】" % (
        ref["bridges"][0]["root_ang"], ref["bridges"][1]["root_ang"], bro[0], bro[1], sum(bro) / 2, ref["bridges"][0]["tip_r"], ref["bridges"][1]["tip_r"],
        ref["bridges"][0]["tip_z"], ref["bridges"][1]["tip_z"], P["tb_ang"], (P["tb_ang"] + 180) % 360, P["tb_tip_r"], X.deck_z(P["tb_tip_r"])))
    # 赤丸の中に写る今の物（結晶の群れ）
    for k, isl in enumerate(ref["islands"]):
        cx, cy = isl["px_center"]
        ax, ay = isl["px_semi"]
        inside = []
        for c in B0.crys:
            for sx, sy in D._variants("xy")[:c["copies"]]:
                x, y = sx * c["x"], sy * c["y"]
                q = RM.pr((x, y, (c["z"] + c["top"]) / 2))
                if q and ((q[0] - cx) / ax) ** 2 + ((q[1] - cy) / ay) ** 2 <= 1.0:
                    inside.append("%s (%.0f, %.0f) 頂 z %.1f" % (c["kind"], x, y, c["top"]))
        say("  赤丸 %d の中に写る今の結晶の群れ（群れの中ほどの高さを射影）: %s【導】" % (k + 1, "・".join(inside) or "なし"))

    CV = np.array(B0.M["CRYSTAL"].P)
    CV = CV[CV[:, 2] > -1.5]                        # 床の高さ（z 0）のあたりより上に出ている結晶の頂点
    # 位置の別案 = 読みの平均そのもの（対角線の上 r 160・315°）に置いたときに掛かる今の結晶
    ax_, ay_ = X.th(160.0, 315.0)
    hits = []
    for c in B0.crys:
        for sx, sy in D._variants("xy")[:c["copies"]]:
            x, y = sx * c["x"], sy * c["y"]
            if math.hypot(x - ax_, y - ay_) < P["isl_R"] + c["spread"] + 1.0:
                hits.append("%s (%.0f, %.0f) 頂 z %.1f" % (c["kind"], x, y, c["top"]))
    dv = np.hypot(CV[:, 0] - ax_, CV[:, 1] - ay_)
    say("  位置の別案（読みの平均 = 対角線の上 r 160・方位 315° = (%.1f, %.1f)）: 床に掛かる今の結晶の群れ = %s・床の縁 + 1 m の内の結晶の頂点 %d 点 → 既定案は読みのばらつきの内で 18 m ずらして 0 点にした【導】" % (
        ax_, ay_, "・".join(hits) or "なし", int((dv < P["isl_R"] + 1.0).sum())))

    # ================================================================ 置き方の案ごと
    cache_p = os.path.join(WORK, "ext0_routes.json")
    cache = json.load(io.open(cache_p, encoding="utf-8")) if os.path.exists(cache_p) else {}
    PLANS = [("R", "既定 = 参照どおり（180° 回転）"), ("MW", "別案 = 鏡映・中州は西 / 橋は東"), ("ME", "別案 = 鏡映・中州は東 / 橋は西")]
    params = {"P": {k: (list(v) if isinstance(v, tuple) else v) for k, v in P.items()}, "plans": {}}
    res_all = {}
    for plan, plab in PLANS:
        say("")
        say("=" * 100)
        say("[EXT0-PLAN %s] %s" % (plan, plab))
        B = X.extend(light_clone(B0), plan, "down", cams=False, mist=False)
        e = B.ext0
        R_ = B._R
        walk = R_["top"] > -1e8
        # ---- 対称（走れる面の格子）
        sym_y = int((walk != walk[::-1, :]).sum())
        sym_x = int((walk != walk[:, ::-1]).sum())
        sym_r = int((walk != walk[::-1, ::-1]).sum())
        say("  [対称] 走れる面の格子（1m）の不一致: 鏡映 y→−y %d セル / 鏡映 x→−x %d セル / 180° 回転 %d セル ｜ 走れる面 %.0f m²（土台 %.0f + 増築 %.0f）【導】" % (
            sym_y, sym_x, sym_r, float(walk.sum()), float(walk0.sum()), float(walk.sum()) - float(walk0.sum())))
        bad_s, rows_s = RT.solids_on_walk(B, allow=("plaza_cov", "lane_cov", "sub_cov", "flank_cov", "spireA", "spireB", "isle_cov", "isle_ped", "tb_tower", "tb_gate"))
        say("  [当たり] 走れる面の上の当たり: 意図しない物 %d セル ｜ 増築で足した意図した物: %s【導】" % (
            bad_s, "・".join("%s %d" % (n_, c_) for n_, c_, al in rows_s if c_ and n_.startswith(("isle_", "tb_")))))
        for i in e["islands"]:
            cx, cy = i["c"]
            hits = []
            for c in B0.crys:
                for sx, sy in D._variants("xy")[:c["copies"]]:
                    x, y = sx * c["x"], sy * c["y"]
                    dd = math.hypot(x - cx, y - cy)
                    if dd < P["isl_R"] + c["spread"] + 1.0:
                        hits.append("%s (%.0f, %.0f) 頂 z %.1f・中州の中心から %.1f m" % (c["kind"], x, y, c["top"], dd))
            # 入口の橋の上
            (sx_, sy_), (ex_, ey_) = i["s"], i["e"]
            for c in B0.crys:
                for sx, sy in D._variants("xy")[:c["copies"]]:
                    x, y = sx * c["x"], sy * c["y"]
                    t = max(0.0, min(1.0, ((x - sx_) * (ex_ - sx_) + (y - sy_) * (ey_ - sy_)) / ((ex_ - sx_) ** 2 + (ey_ - sy_) ** 2)))
                    dd = math.hypot(x - (sx_ + t * (ex_ - sx_)), y - (sy_ + t * (ey_ - sy_)))
                    if dd < P["ent_w"] / 2 + c["spread"] + 1.0:
                        hits.append("%s (%.0f, %.0f) = 入口の橋に掛かる（中心線から %.1f m）" % (c["kind"], x, y, dd))
            dv = np.hypot(CV[:, 0] - cx, CV[:, 1] - cy)
            tv = (CV[:, 0] - sx_) * i["u"][0] + (CV[:, 1] - sy_) * i["u"][1]
            lv = np.abs(-(CV[:, 0] - sx_) * i["u"][1] + (CV[:, 1] - sy_) * i["u"][0])
            on_ent = (tv > 0) & (tv < math.hypot(ex_ - sx_, ey_ - sy_)) & (lv < P["ent_w"] / 2 + 1.0)
            say("  [重なり] 中州 %s 中心 (%.1f, %.1f)・入口の根元の方位 %.0f°・向き %.1f°: 床に掛かる今の結晶の群れ（群れの中心 + 広がりで見た）= %s ｜ 結晶の形の頂点（z > −1.5）: 床の縁 + 1 m の内 %d 点・入口の橋 + 1 m の内 %d 点・いちばん近い頂点 = 中心から %.1f m（床の縁の %.1f m 外）【導】" % (
                i["name"], cx, cy, i["ent_ang"], i["head"], "・".join(hits) or "なし", int((dv < P["isl_R"] + 1.0).sum()), int(on_ent.sum()), float(dv.min()), float(dv.min()) - P["isl_R"]))
        # ---- 経路
        ctx = grid_ctx(B)
        rt = {}
        for T, sp in (("A", (0.0, -184.0)), ("B", (0.0, 184.0))):
            own = next(i for i in e["islands"] if i["team"] == T)
            enm = next(i for i in e["islands"] if i["team"] != T)
            obr = next(b for b in e["bridges"] if b["team"] == T)
            ebr = next(b for b in e["bridges"] if b["team"] != T)

            def zpt(i):      # 中州の制圧の環の縁・入口の軸の上
                return (i["c"][0] - i["u"][0] * P["isl_zone_r"], i["c"][1] - i["u"][1] * P["isl_zone_r"])

            def root(b):
                return (b["rhat"][0] * (P["tb_rh"] + 6.0), b["rhat"][1] * (P["tb_rh"] + 6.0))
            specs = [("出撃点 → コア（制圧エリアの縁 r 50）", sp, "CORE", 50.0),
                     ("出撃点 → 自陣側の中州（制圧の環 r %.0f）" % P["isl_zone_r"], sp, own["c"], P["isl_zone_r"]),
                     ("自陣側の中州 → コア", zpt(own), "CORE", 50.0),
                     ("出撃点 → 相手側の中州", sp, enm["c"], P["isl_zone_r"]),
                     ("相手側の中州 → コア（= コア → 相手側の中州）", zpt(enm), "CORE", 50.0),
                     ("出撃点 → 自陣側の橋の根元", sp, root(obr), 3.0),
                     ("自陣側の中州 → 自陣側の橋の根元", zpt(own), root(obr), 3.0),
                     ("出撃点 → 相手側の橋の根元", sp, root(ebr), 3.0)]
            for nm, st, gl, gr in specs:
                L3, L2, pts, sm = route_pp(B, ctx, st, gl, gr, cache, "%s/%s/%s" % (plan, T, nm))
                rt[(T, nm)] = {"L": L3, "L2": L2, "pts": pts, "slope": sm}
        json.dump(cache, io.open(cache_p, "w", encoding="utf-8"), ensure_ascii=False)
        say("  [経路] 走れる面 − 遮る物を 2m 縮めた格子の最短（c2nb_route と同じ作り）・到達 = L/v + v/(2a)・A/O/S/D = %s【導】" % " / ".join("%s %.1f m/s" % (n_[:3], v) for n_, v, a in ROLES))
        names = [n_ for (T, n_) in rt if T == "A"]
        for nm in names:
            a, b = rt[("A", nm)], rt[("B", nm)]
            say("    %-36s 青 %6.1f m / 赤 %6.1f m（差 %+.2f%%）・最大勾配 %.1f° ｜ 青の到達 %s s" % (
                nm, a["L"], b["L"], 100 * (b["L"] / a["L"] - 1), max(a["slope"], b["slope"]), " / ".join("%.1f" % tt(a["L"], v, ac) for _, v, ac in ROLES)))
        g = X.bridge_geom(P["tb_ang"])
        drop = X.deck_z(P["tb_tip_r"] + P["tb_head"][1] / 2) - X.Z_ARENA
        t_drop = math.sqrt(2 * drop / 9.8)
        Lr = rt[("A", "出撃点 → 自陣側の橋の根元")]["L"] + 6.0          # 根元の点（r 203）→ 軸（r 197）
        Lb = g["L"] - P["tb_head"][1] / 2 / math.cos(math.radians(P["tb_slope2"]))
        say("    橋の道のり: 出撃点 → 根元 %.1f m + 軸まで 6 m + 橋の上（軸 → 落とし口）%.1f m = %.1f m ｜ 青の到達（落とし口まで・坂の上の速さ = 平地と同じ【仮定】）%s s + 落下 %.2f s（%.1f m・重力 9.8）【導】" % (
            Lr - 6.0, Lb, Lr + Lb, " / ".join("%.1f" % tt(Lr + Lb, v, ac) for _, v, ac in ROLES), t_drop, drop))
        res_all[plan] = {"rt": {"%s|%s" % k: {"L": v["L"], "pts": v["pts"]} for k, v in rt.items()}, "bridge_path_L": Lr + Lb, "t_drop": t_drop, "drop": drop}
        if plan == "R":
            # 入口の別案 = 中環への 2 本目の入口（中州の方位に沿って中環 r 113 → 中州）を足したときの経路
            B2 = X.extend(light_clone(B0), plan, "down", cams=False, mist=False)
            for i in B2.ext0["islands"]:
                x0_, y0_ = X.th(113.0, i["ang"])
                x1_, y1_ = X.th(P["isl_r_c"] - P["isl_R"] + 3.0, i["ang"])
                B2.deck_line("isle_ent2_%s" % i["name"], x0_, y0_, x1_, y1_, P["ent_w"], z0=X.Z_ROAD, thick=X.TH, mat="ROAD", mirror=False)
            B2.raster()
            ctx2 = grid_ctx(B2)
            own = next(i for i in B2.ext0["islands"] if i["team"] == "A")
            enm = next(i for i in B2.ext0["islands"] if i["team"] == "B")
            r2 = {}
            for nm, st, gl, gr in (("出撃点 → 自陣側の中州", (0.0, -184.0), own["c"], P["isl_zone_r"]),
                                   ("自陣側の中州 → コア", (own["c"][0] - 18.0 * math.cos(math.radians(own["ang"])), own["c"][1] - 18.0 * math.sin(math.radians(own["ang"]))), "CORE", 50.0),
                                   ("相手側の中州 → コア（= コア → 相手側の中州）", (enm["c"][0] - 18.0 * math.cos(math.radians(enm["ang"])), enm["c"][1] - 18.0 * math.sin(math.radians(enm["ang"]))), "CORE", 50.0),
                                   ("出撃点 → 相手側の中州", (0.0, -184.0), enm["c"], P["isl_zone_r"])):
                L3, L2, pts, sm = route_pp(B2, ctx2, st, gl, gr, cache, "R2/A/%s" % nm)
                r2[nm] = {"L": L3, "pts": pts}
                say("    入口の別案（+ 中環への 2 本目・長さ %.0f m）%-30s 青 %6.1f m ｜ 到達 %s s" % (
                    P["isl_r_c"] - P["isl_R"] - 115.0, nm, L3, " / ".join("%.1f" % tt(L3, v, ac) for _, v, ac in ROLES)))
            res_all["R2"] = {"rt": r2}
            # コア → 相手側の中州 の道が相手の拠点のそばを通るか・拠点の円を避けたときの長さ
            enm = next(i for i in e["islands"] if i["team"] == "B")
            pts_e = rt[("A", "相手側の中州 → コア（= コア → 相手側の中州）")]["pts"]
            dmin = 1e9
            for (ax0, ay0), (bx0, by0) in zip(pts_e, pts_e[1:]):
                for k_ in range(21):
                    px0, py0 = ax0 + (bx0 - ax0) * k_ / 20.0, ay0 + (by0 - ay0) * k_ / 20.0
                    for sx0 in (0.0, -7.0, 7.0, -14.0, 14.0):
                        dmin = min(dmin, math.hypot(px0 - sx0, py0 - 184.0))
            ctx3 = dict(ctx)
            Pm3 = ctx["P"] & ~((ctx["X"] - 0.0) ** 2 + (ctx["Y"] - 196.0) ** 2 <= 30.0 ** 2)
            ctx3.update(P=Pm3, flat=bytearray(Pm3.astype(np.uint8).tobytes()), h=hashlib.sha1(Pm3.astype(np.uint8).tobytes()).hexdigest())
            zp = (enm["c"][0] - enm["u"][0] * P["isl_zone_r"], enm["c"][1] - enm["u"][1] * P["isl_zone_r"])
            L3, L2, pts3, sm = route_pp(B, ctx3, zp, "CORE", 50.0, cache, "R/A/enemy isle -> core avoiding base B")
            say("    コア → 相手側の中州 の最短の道は相手の拠点の円（出撃点 5 つ）のそばを通る: 出撃点までの最小の距離 %.1f m ｜ 相手の拠点の円（中心から 30 m）を避けた道 = %.1f m・到達 %s s【導】" % (
                dmin, L3, " / ".join("%.1f" % tt(L3, v, ac) for _, v, ac in ROLES)))
            res_all["R"]["enemy_avoid_base"] = {"L": L3, "pts": pts3, "dmin_spawn": dmin}
            json.dump(cache, io.open(cache_p, "w", encoding="utf-8"), ensure_ascii=False)

        # ---- 影
        reg, walk = regions(B)
        Se = shade(B, occ_existing(B))
        Su = shade(B, occ_existing(B) + occ_new(B, "up"))
        Sd = shade(B, occ_existing(B) + occ_new(B, "down"))
        say("  [影] 太陽 = 西（方位 180°）・仰角 32°【事実】。影を落とす物 = 当たりのある物（B.solids）+ 結晶の群れ（八角柱で近似）+ 増築（遮蔽・台座・レリック・塔・受けの塔・葉）【導・近似】")
        say("       列 = 今ある物だけ → 橋が立った姿（終盤まで）→ 橋が倒れた姿。数 = その面の影の割合 %")
        for nm, m in reg.items():
            n = float(m.sum())
            if n < 1:
                continue
            say("    %-28s %7.0f m² ｜ 影 %5.1f%% → %5.1f%% → %5.1f%%" % (nm, n, 100 * (Se & m).sum() / n, 100 * (Su & m).sum() / n, 100 * (Sd & m).sum() / n))
        pairs = [("中央レーン", "青 中央レーン（+ 坂）", "赤 中央レーン（+ 坂）"), ("西の側面の道", "青 西の側面の道", "赤 西の側面の道"), ("東の側面の道", "青 東の側面の道", "赤 東の側面の道"),
                 ("中環", "中環 南半分", "中環 北半分"), ("闘技場", "闘技場（r ≤ 50）南半分", "闘技場（r ≤ 50）北半分"), ("外環", "外環 南半分", "外環 北半分"), ("拠点", "青 拠点", "赤 拠点")]
        ik = [k for k in reg if k.startswith("中州") and "入口" not in k]
        ka = next(k for k in ik if "青" in k)
        kb = next(k for k in ik if "赤" in k)
        pairs.append(("自陣側の中州", ka, kb))
        worst = (0.0, "")
        for lab, a, b in pairs:
            row = []
            for S in (Se, Su, Sd):
                pa, pb = 100 * (S & reg[a]).sum() / max(1, reg[a].sum()), 100 * (S & reg[b]).sum() / max(1, reg[b].sum())
                row.append(pb - pa)
            say("    青と赤の差（赤 − 青・ポイント）%-10s 今 %+5.1f / 立った姿 %+5.1f / 倒れた姿 %+5.1f" % (lab, *row))
            for v_ in row[1:]:
                if abs(v_) > abs(worst[0]):
                    worst = (v_, lab)
        say("    → 影の割合の青と赤の差の最大 = %+.1f ポイント（%s）【導】" % worst)
        res_all[plan]["shade_worst"] = worst

        # ---- 見る面の光（入口から中州を見る・橋を登る）
        say("  [見る面の光] 走る向きに正対する鉛直の面の照度（n1_light.E_vert・西面 = 1 とした比）と、太陽の水平の角（0° = 太陽へ向かう・逆光 / 180° = 太陽を背にする・順光）【導】")
        e_w = NL.E_vert(180.0)
        for lab, items in (("自陣側の中州へ入る", [(i["team"], i["head"]) for i in e["islands"]]),
                           ("自陣側の橋を登る", [(b["team"], (b["ang"] + 180.0) % 360.0) for b in e["bridges"]])):
            row = []
            for T, hd in sorted(items):
                off = abs(((hd - SUN_AZ + 180.0) % 360.0) - 180.0)
                ev = NL.E_vert((hd + 180.0) % 360.0)
                row.append((T, hd, off, ev / e_w))
            say("    %-12s 青: 向き %5.1f°・太陽の水平の角 %5.1f°・正対する面の照度 %.2f ｜ 赤: 向き %5.1f°・太陽 %5.1f°・照度 %.2f ｜ 比 赤 ÷ 青 %.2f（%.2f EV）" % (
                lab, row[0][1], row[0][2], row[0][3], row[1][1], row[1][2], row[1][3], row[1][3] / row[0][3], math.log2(row[1][3] / row[0][3])))
        params["plans"][plan] = {
            "label": plab,
            "islands": [{"name": i["name"], "team": i["team"], "center": i["c"], "ang": i["ang"], "r": P["isl_r_c"], "R": P["isl_R"], "zone_r": P["isl_zone_r"],
                         "entry_root_ang": i["ent_ang"], "entry_ring_pt": i["ring_pt"], "entry_heading": i["head"], "entry_len": i["gap_len"],
                         "covers": i["covers"]} for i in e["islands"]],
            "bridges": [{"name": b["name"], "team": b["team"], "ang": b["ang"], "hinge": b["hinge"], "tip_down": b["tip"], "L": b["L"],
                         "towers": b["towers"], "pads": b.get("pads"), "hatch_z": b.get("hatch_z")} for b in e["bridges"]],
            "sym_cells": {"mirror_y": sym_y, "mirror_x": sym_x, "rot180": sym_r},
            "routes": {"%s|%s" % k: round(v["L"], 2) for k, v in rt.items()},
            "walk_area": float(walk.sum())}

    # ================================================================ 問い 3: 中州の寸法
    say("")
    say("=" * 100)
    say("[EXT0-Q3] 中州の形・大きさ（既定案 R）")
    B = X.extend(light_clone(B0), "R", "down", cams=False, mist=False)
    Xg, Yg = grid_xy(B)
    i0 = B.ext0["islands"][0]
    cx, cy = i0["c"]
    Rm = np.hypot(Xg - cx, Yg - cy)
    blk = np.zeros(Xg.shape, bool)
    for s in B.solids:
        if s["name"].startswith(("isle_cov_%s" % i0["name"], "isle_ped_%s" % i0["name"])):
            blk |= K._poly_mask(Xg, Yg, s["pts"])
    a_deck = float((Rm <= P["isl_R"]).sum())
    a_free = float(((Rm <= P["isl_R"]) & ~blk).sum())
    a_zone = float(((Rm <= P["isl_zone_r"]) & ~blk).sum())
    say("  床 = 円 r %.0f m・高さ z %.3f（広場と同じ）｜ 床 %.0f m²（式 %.0f）・遮蔽と台座を除く %.0f m² ｜ 5 機で 1 機 %.0f m²・10 機で %.0f m² ｜ 物差し = コア広場 1 機 754 m²（10 機）・今のサブ拠点の広場 r 18 = %.0f m²・拠点の円 r 26【導】" % (
        P["isl_R"], X.Z_PLAZA, a_deck, math.pi * P["isl_R"] ** 2, a_free, a_free / 5, a_free / 10, math.pi * 18 ** 2))
    say("  制圧の環 = 中心から r %.0f m（遮蔽と台座を除く %.0f m²・5 機で 1 機 %.0f m²）｜ 物差し = コアの制圧エリア r 20.9〜50 = %.0f m²（5 機で 1 機 %.0f m²）【導】" % (
        P["isl_zone_r"], a_zone, a_zone / 5, math.pi * (50 ** 2 - 20.9 ** 2), math.pi * (50 ** 2 - 20.9 ** 2) / 5))
    say("  旋回半径 10.9〜11.3 m【事実・design_n1 §2.3】: 床の半径 26 − 柵の余白 1 − 旋回半径 11.3 = 中心から %.1f m の円で回れる（台座 r %.0f の外）" % (P["isl_R"] - 1 - 11.3, P["ped_r"]))
    say("  入口の橋 = 1 本・幅 %.0f m・外環の内の縁 → 中州の縁 %.1f m（中心線）・向き %.1f°・根元の方位 %.0f°（中州の方位 %.0f° から自陣の拠点の側へ %.0f°）【導】" % (
        P["ent_w"], i0["gap_len"], i0["head"], i0["ent_ang"], i0["ang"], abs(i0["ang"] - i0["ent_ang"])))
    say("  中州の縁 → 中環の外の縁（r 115）%.1f m・→ 外環の内の縁（r 209）%.1f m ｜ 射程 66 m【事実】の内 = 中環と外環から中州の中が撃てる距離" % (
        P["isl_r_c"] - P["isl_R"] - 115.0, 209.0 - P["isl_r_c"] - P["isl_R"]))
    say("  遮蔽 3 基（%.0f × %.0f × %.1f m・今の CC_COVER_LOW_06 と同じ箱）= 中心から %.0f m・入口の軸の上 + ±120° ｜ 台座 r %.0f・高さ %.1f m（当たり = 中心の遮蔽）" % (*P["isl_cov"], P["isl_cov_d"], P["ped_r"], P["ped_h"]))
    for k, (x, y, yaw) in enumerate(i0["covers"]):
        say("    遮蔽 %d (%.1f, %.1f) 向き %.1f° ｜ 床の縁まで %.1f m（機体の幅 2 m）" % (k, x, y, yaw, P["isl_R"] - math.hypot(x - cx, y - cy) - P["isl_cov"][1] / 2))
    # レリックの写り
    say("  宙に浮くレリック = 高さ %.0f m（RELIC_01 の箱 0.373 × 0.987 × 0.419【事実】= 幅 %.2f m）・下端 z %.1f・上端 z %.1f・光の輪 R %.1f（z %.1f）" % (
        P["relic_h"], P["relic_h"] * 0.419 / 0.987, P["relic_zc"] - P["relic_h"] / 2, P["relic_zc"] + P["relic_h"] / 2, P["halo_R"], P["relic_zc"]))
    rel = [(cx, cy, P["relic_zc"] - P["relic_h"] / 2), (cx, cy, P["relic_zc"] + P["relic_h"] / 2)]
    views = [("外環の入口（橋の根元）", (i0["ring_pt"][0] - i0["u"][0] * 3, i0["ring_pt"][1] - i0["u"][1] * 3), 0.05),
             ("中州の制圧の環の縁（r 18）", (cx - i0["u"][0] * 18, cy - i0["u"][1] * 18), 0.07),
             ("中環（r 108・同じ方位）", X.th(108, i0["ang"]), 0.05),
             ("青の出撃点 (0, −184)", (0.0, -184.0), 0.07),
             ("外環の反対側（r 215・方位 +180°）", X.th(215, i0["ang"] + 180), 0.05),
             ("外環 90° 離れた所（r 215）", X.th(215, i0["ang"] + 90), 0.05),
             ("闘技場の中（r 35・同じ方位）", X.th(35, i0["ang"]), X.Z_ARENA),
             ("闘技場の中（r 35・反対側）", X.th(35, i0["ang"] + 180), X.Z_ARENA)]
    for lab, frm, zf in views:
        v, c = view_of(frm, zf, rel)
        if v[0]["px"] and v[1]["px"]:
            hpx = abs(v[0]["px"][1] - v[1]["px"][1])
            say("    %-28s 距離 %5.0f m ｜ レリック 高さ %5.1f px・幅 %4.1f px（1600 × 900）｜ 仰角 %.1f〜%.1f°（画面の上端 +20.5°）%s【導・遮る物は見ていない】" % (
                lab, v[0]["d"], hpx, hpx * 0.419 / 0.987, v[0]["el"], v[1]["el"], "" if v[1]["el"] <= 20.5 else " 🔴 上端の外"))
    # 闘技場から見えるか（闘技場の縁が遮る）
    for lab, rr in (("同じ方位の側 r 35", 35.0), ("反対側 r 35", -35.0), ("反対側 r 48", -48.0)):
        px_, py_ = X.th(rr, i0["ang"])
        eye = X.Z_ARENA + K.CAM_H
        d_rim = 50.0 - rr
        d_rel = P["isl_r_c"] - rr
        el_rim = math.degrees(math.atan2(0.0 - eye, d_rim))
        el_top = math.degrees(math.atan2(P["relic_zc"] + P["relic_h"] / 2 - eye, d_rel))
        el_bot = math.degrees(math.atan2(P["relic_zc"] - P["relic_h"] / 2 - eye, d_rel))
        say("    闘技場（%s）から: 闘技場の縁（z 0・%.0f m 先）の仰角 %.1f° ｜ レリックの下端〜上端 %.1f〜%.1f° → %s【導】" % (
            lab, d_rim, el_rim, el_bot, el_top, "縁に隠れる" if el_top < el_rim else ("一部が縁の上" if el_bot < el_rim else "縁の上に全部出る")))

    # ================================================================ 問い 5: 橋
    say("")
    say("=" * 100)
    say("[EXT0-Q5] 可動橋（既定案 R・南西の橋で書く。北東は 180° 回転）")
    g = X.bridge_geom(P["tb_ang"])
    gu = X.bridge_geom(P["tb_ang"], 90.0)
    cm = B0.c2nb["core"]
    ringA, ringB = B0.c2nb["ringA"], B0.c2nb["ringB"]
    say("  軸（心棒）= r %.0f・z %.2f・方位 %.0f° = (%.1f, %.1f) ｜ 葉の長さ %.1f m（主部 %.1f + 先の部 %.1f・折れ点 = 水道橋の上の受け台 r %.0f）・幅 %.0f m・厚み %.1f m ｜ 倒れた姿の勾配 主部 %.1f° / 先の部 %.1f°（今の坂 7.9°【事実・実機で走れている】の内）・平面の長さ %.1f m【導】" % (
        P["tb_rh"], X.Z_ROAD, P["tb_ang"], g["hinge"][0], g["hinge"][1], g["L"], g["L1"], g["L2"], P["tb_kink_r"], P["tb_w"], P["tb_thick"], P["tb_slope"], P["tb_slope2"], g["span"]))
    # 折らずにまっすぐな葉にした場合（比べる数）
    for lab, sl in (("まっすぐ 7.5°", 7.5), ("まっすぐ 7.9°（今の坂の上限）", 7.9), ("まっすぐ 6.4°", 6.4), ("まっすぐ 8.7°（輪 B の上・今の坂の事実の外）", 8.7)):
        zt = X.Z_ROAD + (P["tb_rh"] - P["tb_tip_r"]) * math.tan(math.radians(sl))
        z81 = X.Z_ROAD + (P["tb_rh"] - 81.0) * math.tan(math.radians(sl)) - P["tb_thick"]
        say("    比べ: %-34s 先の床板 z %.2f m（目 +1.45 = %.2f）・輪 B の管 z %.1f〜%.1f との上下 = %s ｜ 水道橋の外の縁 r 81 での下面 z %.2f（上面 12.0・欄干の頭 13.5）%s" % (
            lab, zt, zt + 1.45, ringB[0] - ringB[2], ringB[0] + ringB[2],
            "目が管の高さの中 🔴" if ringB[0] - ringB[2] - 1.0 <= zt + 1.45 <= ringB[0] + ringB[2] + 1.0 else ("管の下 %.1f m" % (ringB[0] - ringB[2] - zt - 1.45) if zt + 1.45 < ringB[0] else "管の上 %.1f m" % (zt + 1.45 - ringB[0] - ringB[2])),
            z81, "🔴 水道橋に当たる" if z81 < 12.0 else ("🔴 欄干に当たる" if z81 < 13.5 else "✅")))
    say("  倒れた姿: 先の端 r %.1f m・床板の上面 z %.2f m（闘技場の床 z %.1f の上 %.1f m）｜ 採取台 = 接線 %.0f × 半径 %.0f m（r %.1f〜%.1f）・落とし口 2（%.0f × %.0f m・接線 ±%.0f m）= z %.2f m・床まで %.1f m【導】" % (
        P["tb_tip_r"], X.deck_z(P["tb_tip_r"]), X.Z_ARENA, X.deck_z(P["tb_tip_r"]) - X.Z_ARENA, P["tb_head"][0], P["tb_head"][1], P["tb_tip_r"], P["tb_tip_r"] + P["tb_head"][1],
        P["tb_hatch"][0], P["tb_hatch"][1], P["tb_hatch"][2], X.deck_z(P["tb_tip_r"] + P["tb_head"][1] / 2), X.deck_z(P["tb_tip_r"] + P["tb_head"][1] / 2) - X.Z_ARENA))
    say("  コアと輪【事実】: 結晶の頂 z %.1f・足元 r 20.9 ｜ 光の輪 A z %.1f・R %.0f・管 %.1f ｜ 光の輪 B z %.1f・R %.0f・管 %.1f（r %.1f〜%.1f・z %.1f〜%.1f）" % (
        cm["apex"], ringA[0], ringA[1], ringA[2], ringB[0], ringB[1], ringB[2], ringB[1] - ringB[2], ringB[1] + ringB[2], ringB[0] - ringB[2], ringB[0] + ringB[2]))
    say("  先の端と輪 B: 水平のすき間 %.1f m（先の端 r %.1f − 輪 B の外の縁 r %.1f）｜ 先の床板 z %.2f は輪 B の管の下端 z %.1f より %.2f m 下 ｜ 結晶の足元 r 20.9 まで %.1f m【導】" % (
        P["tb_tip_r"] - (ringB[1] + ringB[2]), P["tb_tip_r"], ringB[1] + ringB[2], X.deck_z(P["tb_tip_r"]), ringB[0] - ringB[2], ringB[0] - ringB[2] - X.deck_z(P["tb_tip_r"]), P["tb_tip_r"] - 20.9))
    say("  参照の読みとの差: 先の高さ 参照 %.1f / %.1f m → 既定案 %.2f m（勾配 7.9° の上限と、輪 B の管に目の高さが重ならない事の両方から低い。参照の先 = 輪 B の高さ %.1f のあたり）【導】" % (
        ref["bridges"][0]["tip_z"], ref["bridges"][1]["tip_z"], X.deck_z(P["tb_tip_r"]), ringB[0]))
    # 下をくぐる所のすき間
    say("  倒れた葉の下のすき間（床板の下面 = 上面 − %.1f m）:" % P["tb_thick"])
    for lab, r0, r1, zref in (("外の空洞（軸 → 中環）", 197.0, 115.0, None), ("中環 r 101〜115（走れる面 z 0.05）", 115.0, 101.0, 0.05),
                              ("ハローの水道橋 r 75〜81（上面 z 12・欄干の頭 z 13.5）", 81.0, 75.0, 12.0), ("闘技場の縁 r 50（z 0）", 50.0, 50.0, 0.0),
                              ("闘技場の床 r 50〜28.5（z −5.9）", 50.0, P["tb_tip_r"], X.Z_ARENA)):
        zu = [X.deck_z(r0) - P["tb_thick"], X.deck_z(r1) - P["tb_thick"]]
        say("    %-44s 下面 z %.2f〜%.2f m%s" % (lab, min(zu), max(zu), "" if zref is None else " ｜ 面からのすき間 最小 %.2f m" % (min(zu) - zref)))
    # 水道橋の上の結晶との横のすき間
    for bb in B.ext0["bridges"]:
        best = None
        for s_ in B0.crys_shapes:
            if s_["kind"] != "halo_top":
                continue
            for (x, y, r0) in s_["roots"]:
                lat = abs(x * bb["that"][0] + y * bb["that"][1])
                along = x * bb["rhat"][0] + y * bb["rhat"][1]
                if along > 0 and (best is None or lat - r0 < best[0]):
                    best = (lat - r0, lat, r0, s_["x"], s_["y"])
        say("    橋 %s（方位 %.0f°）: 水道橋の上の結晶の根元のうち橋の中心線にいちばん近い物 = 群れ (%.1f, %.1f)・中心線から %.2f m − 根元の半径 %.2f = %.2f m ｜ 葉の半幅 %.1f m → 横のすき間 %.2f m【導】" % (
            bb["name"], bb["ang"], best[3], best[4], best[1], best[2], best[0], P["tb_w"] / 2, best[0] - P["tb_w"] / 2))
    say("  受け = 受けの塔 1（外の空洞 r %.0f・4 × 4 m・頭 z %.2f = 段丘 z −14 から %.1f m）+ 水道橋の上の受け台（r %.0f・高さ %.2f m）｜ 張り出し: 軸 → 塔 %.0f m / 塔 → 受け台 %.0f m / 受け台 → 先 %.1f m【導】" % (
        P["tb_rest_r"], X.deck_z(P["tb_rest_r"]) - P["tb_thick"], X.deck_z(P["tb_rest_r"]) - P["tb_thick"] - X.Z_TER, P["tb_saddle_r"], X.deck_z(P["tb_saddle_r"]) - P["tb_thick"] - 12.0,
        P["tb_rh"] - P["tb_rest_r"], P["tb_rest_r"] - P["tb_saddle_r"], P["tb_saddle_r"] - P["tb_tip_r"]))
    say("  立った姿（主部 90°）: 頂 z %.1f m・折れ点 z %.1f m から上の %.1f m は内へ %.1f° 傾く（頂は軸から内へ %.1f m）・採取台 = 頂の %.0f m 幅 ｜ 影の長さ = 高さ ÷ tan 32° = %.0f m（東へ）【導】" % (
        gu["tip"][2], gu["kink"][2], g["L2"], P["tb_slope"] - P["tb_slope2"], P["tb_rh"] - math.hypot(gu["tip"][0], gu["tip"][1]), P["tb_head"][0], gu["tip"][2] / TAN_EL))
    top_pt = (gu["tip"][0], gu["tip"][1], gu["tip"][2])
    say("  立った葉の写り（走行のカメラ・葉の方を向く）: 頂の仰角（画面の上端 +20.5°）・画面に入る高さ・葉の幅の px（1600 × 900）【導・遮る物は見ていない】")
    vlist = [("青の出撃点 (0, −184)", (0.0, -184.0), 0.07), ("赤の出撃点 (0, 184)", (0.0, 184.0), 0.07), ("中継 南 (0, −108)", (0.0, -108.0), 0.07),
             ("闘技場の中心寄り（r 30・反対側）", X.th(-30.0, P["tb_ang"]), X.Z_ARENA), ("今のサブ拠点の広場 西 (−108, 0)", (-108.0, 0.0), 0.07),
             ("外環の反対側（r 215）", X.th(-215.0, P["tb_ang"]), 0.05), ("外環・橋の 40 m 手前", X.th(215.0, P["tb_ang"] + math.degrees(40.0 / 215.0)), 0.05),
             ("積み替えの台（r 207）", X.th(207.0, P["tb_ang"]), 0.05)]
    for lab, frm, zf in vlist:
        v, c = view_of(frm, zf, [top_pt, (g["hinge"][0], g["hinge"][1], X.Z_ROAD)])
        d = v[0]["d"]
        h_in = min(gu["tip"][2], math.tan(math.radians(20.5)) * d + (c["loc"][2] - X.Z_ROAD))
        wpx = 2 * math.degrees(math.atan2(P["tb_w"] / 2, d)) / K.CAM_HFOV * 1600.0
        say("    %-30s 距離 %5.0f m ｜ 頂の仰角 %5.1f° %s・画面に入る高さ 下から %.0f m（%.0f%%）｜ 葉の幅 ≈ %.0f px" % (
            lab, d, v[0]["el"], "（上端の外）" if v[0]["el"] > 20.5 else "（画面の中）", h_in, 100 * h_in / gu["tip"][2], wpx))
    # 倒れる時間の形
    Tf = 20.0
    say("  倒れ方（【仮定】所要 %.0f s・角度 = 90° → %.1f°。形 = ゆっくり動き出す → 鎖で抑えた一定の速さ → 受けの手前で制動）:" % (Tf, P["tb_slope"]))

    def ang_t(t):
        # 0〜4 s 加速・4〜15 s 一定・15〜20 s 制動（角速度の台形。面積 = 82.5°）
        w = (90.0 - P["tb_slope"]) / (Tf - 4.0 / 2 - 5.0 / 2)
        if t <= 4.0:
            return 90.0 - 0.5 * w * t * t / 4.0, w * t / 4.0
        if t <= Tf - 5.0:
            return 90.0 - (2.0 * w + w * (t - 4.0)), w
        tr = Tf - t
        return P["tb_slope"] + 0.5 * w * tr * tr / 5.0, w * tr / 5.0
    for t in (0, 2, 4, 8, 12, 15, 17, 19, 20):
        a, w = ang_t(float(t))
        gg = X.bridge_geom(P["tb_ang"], a)
        tip_r = math.hypot(gg["tip"][0], gg["tip"][1])
        say("    t %4.0f s: 葉の角 %5.1f°・角速度 %.2f°/s・先の端 r %6.1f m・z %6.1f m・先の速さ %.1f m/s" % (t, a, w, tip_r, gg["tip"][2], math.radians(w) * g["L"]))
    # 倒れる間、走れる面の上を通る最低の高さ
    low = {"mid": 1e9, "arena": 1e9, "halo": 1e9, "rail": 1e9}
    for t in np.arange(0, Tf + 0.01, 0.25):
        a, w = ang_t(float(t))
        for (r, z) in X.leaf_profile(a):
            for key, (ra, rb, zs) in (("mid", (101.0, 115.0, 0.05)), ("arena", (28.5, 50.0, X.Z_ARENA)), ("halo", (75.0, 81.0, 12.0)), ("rail", (75.0, 81.0, 13.5))):
                if ra <= r <= rb:
                    low[key] = min(low[key], z - zs)
    say("  倒れる間ずっと、葉の下面と下の物のすき間の最小（0.25 s おき・葉の上を 0.5 m おき）: 中環の床 %.2f m・闘技場の床 %.2f m・水道橋の上面（z 12）%.2f m・水道橋の欄干の頭（z 13.5）%.2f m = どれも倒れ切った姿が最小 ｜ 軸のすぐ内側（r < 197）は空洞 = 葉の低い所の下に走れる面は無い【導】" % (
        low["mid"], low["arena"], low["halo"], low["rail"]))
    # 降り方
    hz = X.deck_z(P["tb_tip_r"] + P["tb_head"][1] / 2)
    drop = hz - X.Z_ARENA
    td = math.sqrt(2 * drop / 9.8)
    say("  降り方: 落とし口の床 z %.2f → 闘技場の床 z %.1f = %.1f m ｜ 自由落下 %.2f s・着地の速さ %.1f m/s（重力 9.8【事実・XGearCCMovement の落下の式】）【導】" % (hz, X.Z_ARENA, drop, td, 9.8 * td))
    say("    【事実】今の移動（XGearCCMovement::StepOnce）: 足元 9 点の下 50 m に床が在れば、その床 + 浮き 0.15 m へ 1 刻み（≤ 0.02 s）で置き直す = 縁から出ると 1 フレームで下の床へ移る。床が 50 m の内に無いときだけ重力で落ちる。着地の扱い・損傷は無い。")
    say("    案 J（開いた縁から飛び降り・水平の速さはそのまま）: 採取台の横の縁（r %.1f〜%.1f）から接線の向きへ出たときの着地の半径【導】" % (P["tb_tip_r"] + 1, P["tb_tip_r"] + P["tb_head"][1] - 1))
    for lab, v in [(n_, v_) for n_, v_, a_ in ROLES] + [("加速 ×1.3【仮定】", 12.5 * 1.3)]:
        d = v * td
        r_lo = math.hypot(P["tb_tip_r"] + 1, P["tb_head"][0] / 2 + d)
        r_hi = math.hypot(P["tb_tip_r"] + P["tb_head"][1] - 1, P["tb_head"][0] / 2 + d)
        # 闘技場の縁 r 50 に着く前に z 0 を下回るか
        need = math.sqrt(max(0.0, 50.0 ** 2 - (P["tb_tip_r"] + P["tb_head"][1] - 1) ** 2)) - P["tb_head"][0] / 2
        t50 = need / v
        z50 = hz - 0.5 * 9.8 * t50 * t50
        say("      %-16s %.1f m/s: 水平に %.1f m 進む → 着地 r %.1f〜%.1f m（制圧エリア r 20.9〜50・遮蔽の輪 r 43〜45）｜ r 50 の縁に届く時の高さ z %+.1f m %s" % (
            lab, v, d, r_lo, r_hi, z50, "（縁より下 = 闘技場の中に落ちる）" if z50 < 0 else "🔴 縁を越えて外へ出る"))
    say("    案 H（落とし口 + 鎖の筒）: 筒の中 %.0f × %.0f m を真下へ %.1f m・%.2f s・着地 = 落とし口の真下（r %.1f・方位 %.0f° ± %.1f°）【導】" % (
        P["tb_hatch"][0], P["tb_hatch"][1], drop, td, P["tb_tip_r"] + P["tb_head"][1] / 2, P["tb_ang"],
        math.degrees(math.atan2(P["tb_hatch"][2], P["tb_tip_r"] + P["tb_head"][1] / 2))))
    say("    坂で降りる場合の長さ: %.1f m ÷ tan 7.9° = %.0f m（闘技場の半径 50 m に入らない）・コアを巻くらせん（r 35）なら %.2f 周【導】" % (
        drop, drop / math.tan(math.radians(7.9)), drop / math.tan(math.radians(7.9)) / (2 * math.pi * 35.0)))
    # 上から撃てるか
    for ph_, lab in ((1.2, "腰壁 1.2 m"), (1.8, "壁 1.8 m")):
        for back in (0.3, 1.0, 3.0):
            dep = math.degrees(math.atan2(1.5 - ph_, back)) if ph_ < 1.5 else None
            if dep is None or dep <= 0:
                say("    採取台から下を撃つ（目 1.5 m【仮定】・%s・壁から %.1f m 下がる）: 壁の頭が目より高い = 下は見えない" % (lab, back))
            else:
                dmin = (hz + 1.5 - X.Z_ARENA) / math.tan(math.radians(dep))
                say("    採取台から下を撃つ（目 1.5 m【仮定】・%s・壁から %.1f m 下がる）: 見下ろせる角 %.1f° まで → 床の上で %.0f m より遠くだけ見える（闘技場の直径 100 m・射程 66 m【事実】）" % (lab, back, dep, dmin))
    # 闘技場から採取台が見えるか
    eye = X.Z_ARENA + K.CAM_H
    say("  闘技場から採取台（z %.1f）を見上げる: 画面の上端 +20.5° の内に入るのは水平に %.1f m 以上離れたとき（闘技場の直径 100 m）｜ 鎖の筒の下端（床 +3 m）は %.1f m 以上で入る【導】" % (
        hz, (hz - eye) / math.tan(math.radians(20.5)), max(0.0, (X.Z_ARENA + 3.0 - eye) / math.tan(math.radians(20.5)))))

    # ================================================================ 問い 4: 定石の数
    say("")
    say("=" * 100)
    say("[EXT0-Q4] 定石の数（得点 = コア保持中 1 + 持っているサブの数 P/s・コア無し 0【Ric】・制圧に要る秒は未裁定 = 幅で置く【仮定】）")
    CAP = [("中立を 1 機で 8 s（docs/78 §4.8 暫定）", 8.0), ("2 機で 4.8 s", 4.8), ("3 機以上 3.2 s", 3.2), ("S5 の図の値 10 s", 10.0)]
    say("  制圧に要る秒【仮定】: %s ｜ 相手が持っている物は 中立化 → 制圧 の 2 段 = 2 倍（docs/78 §4.8 暫定）" % "・".join("%s" % c[0] for c in CAP))
    for plan, plab in PLANS:
        rt = res_all[plan]["rt"]
        say("  -- 置き方 %s（%s）" % (plan, plab))
        Lc = rt["A|出撃点 → コア（制圧エリアの縁 r 50）"]["L"]
        Ls = rt["A|出撃点 → 自陣側の中州（制圧の環 r %.0f）" % P["isl_zone_r"]]["L"]
        Lsc = rt["A|自陣側の中州 → コア"]["L"]
        Le = rt["A|出撃点 → 相手側の中州"]["L"]
        Lec = rt["A|相手側の中州 → コア（= コア → 相手側の中州）"]["L"]
        say("     %-10s %s" % ("ロール", "  ".join("%-9s" % n_ for n_, _, _ in ROLES)))
        rows = [("出撃点 → コア", [tt(Lc, v, a) for _, v, a in ROLES]),
                ("出撃点 → 自陣サブ", [tt(Ls, v, a) for _, v, a in ROLES]),
                ("自陣サブ → コア", [tt(Lsc, v, a) for _, v, a in ROLES]),
                ("自陣サブ経由の遅れ（8 s で制圧）", [tt(Ls, v, a) + 8.0 + tt(Lsc, v, a) - tt(Lc, v, a) for _, v, a in ROLES]),
                ("コア → 相手サブ", [tt(Lec, v, a) for _, v, a in ROLES]),
                ("相手サブの往復 + 奪取 16 s", [2 * tt(Lec, v, a) + 16.0 for _, v, a in ROLES]),
                ("復帰 → 自陣サブ（8 s + 走る）", [RESPAWN + tt(Ls, v, a) for _, v, a in ROLES]),
                ("復帰 → 相手サブ", [RESPAWN + tt(Le, v, a) for _, v, a in ROLES]),
                ("復帰 → コア", [RESPAWN + tt(Lc, v, a) for _, v, a in ROLES])]
        for lab, vals in rows:
            say("     %-28s %s s" % (lab, "  ".join("%7.1f  " % x for x in vals)))
        # 守る側と攻める側の比
        say("     相手サブへ: 攻める側（コアから）%.1f s ÷ 守る側（復帰してから）%.1f s = %.2f（ASSAULT）｜ 自陣サブ ÷ コアの道のり = %.2f・相手サブ（出撃点から）÷ 自陣サブ = %.2f【導】" % (
            tt(Lec, 12.5, 5.0), RESPAWN + tt(Ls, 12.5, 5.0), tt(Lec, 12.5, 5.0) / (RESPAWN + tt(Ls, 12.5, 5.0)), Ls / Lc, Le / Ls))
        res_all[plan]["theory"] = {"Lc": Lc, "Ls": Ls, "Lsc": Lsc, "Le": Le, "Lec": Lec}
        if plan == "R":
            La = res_all["R"]["enemy_avoid_base"]["L"]
            say("     %-28s %s s（相手の拠点の円を避ける道 %.0f m）" % ("コア → 相手サブ（拠点を避ける）", "  ".join("%7.1f  " % tt(La, v, a) for _, v, a in ROLES), La))
            r2 = res_all["R2"]["rt"]
            L2s, L2sc, L2ec, L2e = r2["出撃点 → 自陣側の中州"]["L"], r2["自陣側の中州 → コア"]["L"], r2["相手側の中州 → コア（= コア → 相手側の中州）"]["L"], r2["出撃点 → 相手側の中州"]["L"]
            say("     入口の別案（+ 中環への 2 本目）:")
            for lab, vals in (("自陣サブ → コア", [tt(L2sc, v, a) for _, v, a in ROLES]),
                              ("自陣サブ経由の遅れ（8 s で制圧）", [tt(L2s, v, a) + 8.0 + tt(L2sc, v, a) - tt(Lc, v, a) for _, v, a in ROLES]),
                              ("コア → 相手サブ", [tt(L2ec, v, a) for _, v, a in ROLES]),
                              ("相手サブの往復 + 奪取 16 s", [2 * tt(L2ec, v, a) + 16.0 for _, v, a in ROLES]),
                              ("復帰 → 相手サブ", [RESPAWN + tt(L2e, v, a) for _, v, a in ROLES])):
                say("     %-28s %s s" % (lab, "  ".join("%7.1f  " % x for x in vals)))
            say("     相手サブへ（2 本目あり）: 攻める側（コアから）%.1f s ÷ 守る側（復帰してから）%.1f s = %.2f（ASSAULT）【導】" % (
                tt(L2ec, 12.5, 5.0), RESPAWN + tt(L2s, 12.5, 5.0), tt(L2ec, 12.5, 5.0) / (RESPAWN + tt(L2s, 12.5, 5.0))))
            res_all["R2"]["theory"] = {"Ls": L2s, "Lsc": L2sc, "Lec": L2ec, "Le": L2e}
    say("  損得の式【導】: サブを 1 つ取ると、コアを持っている間 +1 P/s。1 機が自陣サブを先に取ると、その機体はコアへ Δ 秒遅れて着く（上の「自陣サブ経由の遅れ」）。")
    say("    サブ先取りが得 ⇔ （取った後にコアを持っている秒）× 1 P/s ＞ （Δ の間 4 対 5 になった事で失うコアの保持の秒）× そのときの P/s。失う秒の上限 = Δ。")
    say("    相手サブ: 往復 + 奪取（上の行）の間 1 機がコアから抜ける。得 = 自分 +1 P/s と、相手がコアを取り返したときの相手の P/s −1（差で 2 P/s 分）。")
    # ================================================================ 問い 6・7: 変わる計器・費用の見積もり
    say("")
    say("=" * 100)
    say("[EXT0-Q6] 変わる計器（既定案 R の数）")
    pr_ = params["plans"]["R"]
    say("  走れる面: %.0f → %.0f m²（+%.0f m² = 中州 2 + 入口の橋 2 + 積み替えの台 2）｜ 橋の葉（倒れた姿）= 中環と闘技場の上を通る 2 層目 = 今の格子（1 枚・重なりは高い方）には入れていない【導】" % (
        float(walk0.sum()), pr_["walk_area"], pr_["walk_area"] - float(walk0.sum())))
    leaf_area = 2 * ((g["span"] - P["tb_head"][1]) * (P["tb_w"] - 1.0) + P["tb_head"][0] * P["tb_head"][1] - 2 * P["tb_hatch"][0] * P["tb_hatch"][1])
    say("  橋の葉の走れる面（腰壁の内側の幅 %.0f m・2 本・採取台 − 落とし口）≈ %.0f m²（平面）【導】" % (P["tb_w"] - 1.0, leaf_area))
    per_isl = 2 * math.pi * P["isl_R"] - P["ent_w"] + 2 * i0["gap_len"]
    per_apr = 2 * (209.6 - P["tb_rh"]) + (P["tb_apron_w"] - P["tb_w"] - 4.0)
    per_leaf = 2 * (g["L"] - P["tb_head"][1]) + P["tb_head"][0] + 2 * P["tb_head"][1] + (P["tb_head"][0] - P["tb_w"])
    say("  縁の長さ（柵 / 腰壁が要る長さ）: 中州 1 つ %.0f m（円周 − 入口 + 入口の橋の両縁）・積み替えの台 1 つ %.0f m・葉 1 本 %.0f m ｜ 計 %.0f m（今 = 外環 2,520 + それ以外 3,550 m【事実】）【導】" % (
        per_isl, per_apr, per_leaf, 2 * (per_isl + per_apr + per_leaf)))
    say("")
    say("[EXT0-Q7] 費用の見積もり（🔴 見積もり = 測っていない。測った数 = REPORT_LC_0 §7: 資産 1,768 個で GPU 0.25〜0.40 ms【事実】）")
    piece = PIECE[0]
    n_w_isl = int(math.ceil(per_isl / piece))
    n_w_apr = int(math.ceil(per_apr / piece))
    n_w_leaf = int(math.ceil(per_leaf / piece))
    inv = [("腰壁（今の CC_WAISTWALL / CC_PARAPET を回す・1 個 %.2f m）" % piece, 2 * (n_w_isl + n_w_apr + n_w_leaf), 3006),
           ("中州の岩の台（CC_ISLAND_ROOT_01 / 02 = 発注済みの #27・#28）", 2, 14000),
           ("中州の遮蔽（今の棚 CC_COVER_BOX / CC_WALL_FLUSH）", 6, 5532),
           ("レリック RELIC_01（今ある資産）", 2, 23544),
           ("レリックの台座 CC_RELIC_PLINTH_01", 2, 6000),
           ("入口の橋の橋脚（#9〜#12 を回す）", 2 * 2, 6000),
           ("入口の門柱 CC_ISLE_GATEPOST_01", 4, 5000),
           ("橋: 桁の節 CC_TB_RIB_01（5 m ごと・床板の下）", 2 * int(math.ceil(g["L"] / 5.0)), 6000),
           ("橋: 軸の塔 CC_TB_TOWER_01（2 段積み × 2 本 × 2 橋）", 8, 9000),
           ("橋: 天秤の腕 CC_TB_LIFTBEAM_01（3 節 × 2 × 2）", 12, 5000),
           ("橋: 釣り合い重り CC_TB_COUNTERWEIGHT_01", 4, 6000),
           ("橋: 鎖の節 CC_TB_CHAIN_01（吊り 4 本 × 6 節 + 筒 16 本 × 5 節・2 橋）", 2 * (24 + 80), 1500),
           ("橋: 巻き上げ機の小屋 CC_TB_WINCH_01", 2, 9000),
           ("橋: 受けの塔（#40〜#43 の橋脚の組を回す）+ 受け台 CC_TB_SADDLE_01", 2 * 4 + 2, 6000),
           ("橋: 車止め CC_TB_BUFFER_01・運搬カート CC_TB_CART_01（飾り）", 2 + 8, 5000)]
    tot_n = sum(n for _, n, _ in inv)
    tot_t = sum(n * t for _, n, t in inv)
    for lab, n, t in inv:
        say("    %-64s %4d 個 × %6d 枚 = %8d 枚" % (lab, n, t, n * t))
    say("  計 %d 個・元の三角形 %.0f 万枚（1 種 ≤ 30,000 枚の内・Nanite）｜ 今の資産 1,768 個で 0.25〜0.40 ms を個数で按分すると +%.2f〜%.2f ms（合計 %.2f〜%.2f ms・予算 1.0 ms）【導・按分は仮定 = 個数に比例するとは測っていない】" % (
        tot_n, tot_t / 1e4, 0.25 * tot_n / 1768, 0.40 * tot_n / 1768, 0.25 * (1 + tot_n / 1768), 0.40 * (1 + tot_n / 1768)))
    say("  灯: 足さない（レリック・光の輪・床の線は発光の面）= 影を落とす灯 +0・影を落とさない灯 +0 ｜ 動く物 = 葉 2 本（約 20 s・1 試合に 1 回）= 動いている間の影（VSM）の描き直しの費用は未測定")
    say("  手続き生成の類の三角形（仮の形の数え）: 中州の床 96 角 × 2・入口の橋 × 2・積み替えの台 × 2・葉の床板（箱）= 計 1,000 枚未満（今 189,204 枚【事実】）")

    params["ref"] = {"islands": ref["islands"], "bridges": ref["bridges"], "cam_check_worst_px": ref["cam_check_worst_px"]}
    params["bridge"] = {"L": g["L"], "span": g["span"], "tip_z_down": X.deck_z(P["tb_tip_r"]), "top_z_up": gu["tip"][2], "L1": g["L1"], "L2": g["L2"], "kink_r": P["tb_kink_r"], "slope": P["tb_slope"], "slope2": P["tb_slope2"], "hatch_z": hz, "drop_m": drop, "t_drop_s": td,
                        "fall_sec_assumed": Tf, "shadow_len_up_m": gu["tip"][2] / TAN_EL}
    params["island"] = {"deck_area": a_deck, "free_area": a_free, "zone_area": a_zone, "entry_len": i0["gap_len"]}
    params["routes_detail"] = {pl: res_all[pl]["rt"] for pl in res_all}
    params["theory"] = {pl: res_all[pl].get("theory") for pl in res_all}
    io.open(os.path.join(HERE, "ext0_params.json"), "w", encoding="utf-8", newline="\n").write(json.dumps(params, ensure_ascii=False, indent=1, default=float))
    say("")
    say("[EXT0-DONE] %.0f s ｜ 書いた物 = tools/c2n/ext0/ext0_numbers.txt・ext0_params.json" % (time.time() - t0))
    io.open(os.path.join(HERE, "ext0_numbers.txt"), "w", encoding="utf-8", newline="\n").write("\n".join(OUT) + "\n")


if __name__ == "__main__":
    main()
