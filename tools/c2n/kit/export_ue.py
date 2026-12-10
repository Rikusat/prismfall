# -*- coding: utf-8 -*-
"""C-2N-B: 設計の道具の盤面を UE へ渡す（建てる版の一方向工程の入口）。

  設計（tools/c2n/designer/<design>.py の build()）= 真実源。ここから 2 つを書く:
    ① 配置ファイル data/cc_<name>.txt（XGearCCGameMode が読む = 出撃点・場所・経路・周回・框・定数）  --write-layout
    ② 建材 data/cc_<name>.build.json + 材の類ごとの glb（UE の Saved/XGearGen/cc_kit/<name>/）       --build
       → tools/ue/18_build_cc_kit.py がレベルを建てる（形は設計の道具の形そのまま = 描いた絵 = 建てた物）。
  ready --field cc は cc_layout.py を全ての data/cc_*.txt に掛ける。配置ファイルに param builder = kit が在れば、
  cc_layout.py がこのスクリプトの --build --if-needed を呼ぶ（内容ハッシュが同じなら書かない = 理由を印字）。

  py -3 -X utf8 tools/c2n/kit/export_ue.py --design tools/c2n/designer/design_c2nb.py --name halo_b --write-layout --build
  py -3 -X utf8 tools/c2n/kit/export_ue.py --layout data/cc_halo_b.txt --build --if-needed

  柵: 設計の絵には柵が無い（REPORT_C2N §8）。道は空洞（−14m）の上の土手道 = 縁の外へ出ると落ちる。
      走れる面の格子（0.5m）の境界を tools/cc_layout.py と同じ手でたどって直線化し、走れない側へ置いた見えない箱にする（高さは縁の床 −2〜+2.5m）。
"""
import argparse
import hashlib
import importlib.util
import io
import json
import math
import os
import sys

import numpy as np

KIT = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(KIT)))
sys.path.insert(0, KIT)
sys.path.insert(0, os.path.join(REPO, "tools"))
import c2n_kit as K  # noqa: E402
import cc_layout as CL  # noqa: E402
import cc_slots as CS  # noqa: E402   # 🔴 C-2N-D: 置く物 → 資産のインスタンス
import cc_proc as CP  # noqa: E402    # 🔴 C-2N-E: 手続き生成の幾何の部品（柵の見え）

UE_DIR = os.environ.get("XGEAR_UE_DIR", r"C:\UE\XGear5")
FENCE_RES = 0.5        # 柵を作る格子 m
FENCE_THICK = 1.0      # 柵の箱の厚さ（走れない側へ。塊が薄ければ cc_layout が薄くする）
WALK_EXTRA = K.WALK_EXTRA   # 走れる面の上・脇に立つ = 当たりを持つ類（🔴 C-2N-D: c2n_kit の 1 か所を読む）
NO_SHADOW = {"RIDGE1", "RIDGE2", "RIDGE3", "CLOUD", "WATER", "GLOW_W", "GLOW_A", "GLOW_B", "GLOW_V", "MARKER",
             "ZONE", "MARK", "MARK2", "MIST"}   # C-2N-B: 制圧の光（床の線・高い印）も影を落とさない / C-2N-F: 霧の面も
GROUPS = {   # xgear.CCScenery の群れ（17 と同じ印 = 1 縁 / 2 遠景 / 4 雲海）+ C-2N-B の群れ（8 結晶 / 16 水道橋と柱 / 32 コア）
    "ROCK": "CC_SCN_RIM", "RIDGE1": "CC_SCN_FAR", "RIDGE2": "CC_SCN_FAR", "RIDGE3": "CC_SCN_FAR", "CLOUD": "CC_SCN_CLOUD",
    "WATER": "CC_SCN_RIM", "CLIFF": "CC_SCN_RIM", "GRASS": "CC_SCN_RIM", "CRYSTAL": "CC_KIT_CRYSTAL", "BRIDGE": "CC_KIT_AQUEDUCT",
    "PIER": "CC_KIT_AQUEDUCT", "TRIM": "CC_KIT_AQUEDUCT", "CORE": "CC_KIT_CORE", "CRADLE": "CC_KIT_CORE", "RELIC": "CC_KIT_CORE",
    # C-2N-B: 制圧の光（床の線 ZONE・高い印 MARK / MARK2）はコアの群れ。闘技場の床 ARENA は盤面（既定）
    "ZONE": "CC_KIT_CORE", "MARK": "CC_KIT_CORE", "MARK2": "CC_KIT_CORE",
    # C-2N-E: 遺跡・柵の資産 = 縁の群れ / 遠景の巨大構造 = 遠景の群れ
    "RUIN": "CC_SCN_RIM", "FAR_STRUCT": "CC_SCN_FAR",
    "CRYS_PED": "CC_SCN_RIM",      # 🔴 β: 結晶の台の箱（前の類 CLIFF と同じ群れ）
}


def load_design(path):
    spec = importlib.util.spec_from_file_location("ccdesign_" + os.path.basename(path).replace(".", "_"), path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    import cc_stage5 as _S5      # 🔴 C-4H 段 4: 設計の台本が c2p_tools.obox で書く箱（box() の記録に入らない形）を記録する。網へ書く物は変えない
    _S5.obox_begin()
    try:
        B = mod.build()
    except BaseException:
        _S5.obox_end(None)
        raise
    _S5.obox_end(B)
    B._design_mod = mod      # L-B 段 1: 設計の地面の道具（_ground_index）を結晶 v2 の浮きの検査が使う
    # 口の向き（周回の道を作る）: 設計の SPOKES（直接か、土台の design_default を通して）
    B._spokes = getattr(mod, "SPOKES", None) or getattr(getattr(mod, "D", None), "SPOKES", None)
    # 確認部屋の HUD に出す盤面の名前（param board_label）。設計が BOARD_LABEL を持てばそれ
    if getattr(mod, "BOARD_LABEL", None):
        B.board_label = mod.BOARD_LABEL
    # 制圧の光の状態の色（C-2N-B・確認部屋の見本 xgear.CCMarkState）: 設計の STATE_COL / STATE_EK / ZONE_EK（無い設計は空）
    B.states = {}
    sc, se, ze = getattr(mod, "STATE_COL", None), getattr(mod, "STATE_EK", None), getattr(mod, "ZONE_EK", None)
    if sc and se and ze:
        for st in ("blue", "red"):
            if st in sc and st in se and st in ze:
                B.states[st] = {"emis": list(sc[st]), "mark_ek": float(se[st]), "zone_ek": float(ze[st])}
    return B


def digest(design_path, layout_path=None):
    h = hashlib.sha256()
    files = [design_path, os.path.abspath(__file__), os.path.join(KIT, "c2n_kit.py"), os.path.join(REPO, "tools", "cc_scenery_gen.py"),
             os.path.join(REPO, "tools", "cc_layout.py"),
             # 🔴 C-2N-D: 置く物の解き方・資産の寸法（conform 済みの glb）も入力 = 資産を差し替えたら必ず建て直す（docs/52 §3 省略の三条件①）
             os.path.join(KIT, "cc_slots.py"), os.path.join(KIT, "cc_proc.py"), os.path.join(REPO, "tools", "cc_kit_intake.py"),
             os.path.join(KIT, "cc_beams.py"),     # 🔴 C-2N-F: 梁の並べ方の規則も入力
             os.path.join(KIT, "crystal_gen.py"),  # 🔴 C-2N-G: 結晶の生成器も入力（C-2N-C から抜けていた = 変えても建て直されなかった穴・docs/52 §3 ①）
             os.path.join(KIT, "crystal_gen2.py"),  # 🔴 L-B 段 1: 結晶 v2 の形と面の表も入力
             os.path.join(KIT, "crystal_tree.py"),  # 🔴 C-4H 段 7: サブ拠点の結晶の樹の形も入力（変えたら必ず建て直す）
             os.path.join(KIT, "cc_stage2.py"), os.path.join(KIT, "cc_face_fit.py"),  # 🔴 L-B 段 2: 資産の置き方と物差しも入力
             os.path.join(KIT, "cc_stage5.py"),  # 🔴 C-4H 段 4: 可動橋の部品の置き方も入力（変えたら必ず建て直す）
             os.path.join(KIT, "cc_stage6.py"),  # 🔴 C-4H 段 6: 受け・葉・金具の部品の置き方も入力
             os.path.join(KIT, "cc_stage7.py"),  # 🔴 β: 渓谷の置き方も入力
             os.path.join(KIT, "cc_stage9.py"),  # 🔴 β F3: 置かれた部品の組んだ下書き（ハロー・閂・襟・台座）の置き方も入力
             os.path.join(REPO, "tools", "cc_kit_derive.py")]  # 🔴 β F3: 形を変えた写し（H1 の軸の帯）の作り方も入力
    cdir = os.path.join(REPO, "assets", "ai_processed", "cc_kit")
    if os.path.isdir(cdir):
        files += sorted(os.path.join(cdir, f) for f in os.listdir(cdir) if f.lower().endswith(".glb"))
    dd = os.path.dirname(os.path.abspath(design_path))
    files += sorted(os.path.join(dd, f) for f in os.listdir(dd) if f.endswith(".py"))
    if layout_path:
        files.append(layout_path)
    for p in files:
        with open(p, "rb") as fh:
            h.update(os.path.basename(p).encode("utf-8"))
            h.update(fh.read().replace(b"\r\n", b"\n"))
    return h.hexdigest()


class _Grid:
    """cc_layout.walls_from_grid が読む形（x0・y0・r・nx・ny・walk・ij）"""

    def __init__(self, R):
        self.r = R["res"]
        self.x0, self.y0, self.nx, self.ny = R["x0"], R["y0"], R["nx"], R["ny"]
        cnt = R["cnt"]
        self.walk = [bytearray((cnt[j] > 0).astype(np.uint8).tobytes()) for j in range(self.ny)]
        self.top = R["top"]

    def ij(self, x, y):
        return int(math.floor((x - self.x0) / self.r)), int(math.floor((y - self.y0) / self.r))


def fences(B):
    R = B.raster(res=FENCE_RES)
    G = _Grid(R)
    # 🔴 C-2P: 箱の鏡映の軸 = 盤面の陣営の鏡映（盤面 B = y）。前は必ず x（西 → 東）= 増築で東西が違う盤面では東の箱が西の写しになっていた
    walls, n_loop = CL.walls_from_grid(G, FENCE_THICK, 2.0, mirror=("y" if getattr(B, "team_mirror", "x") == "y" else "x"))
    out = []
    for w in walls:
        # 高さ = 箱の内側（走れる面の側）の床の高さの幅 −2〜+2.5m（坂の縁では斜めに長い箱になる = 見えないので形は問わない）
        a = math.radians(w["yaw"])
        ux, uy = math.cos(a), math.sin(a)
        nx_, ny_ = -uy, ux          # 左 = 走れる側
        zs = []
        for k in range(9):
            s = -w["len"] / 2 + w["len"] * k / 8
            for d in (w["thick"] / 2 + 0.4, w["thick"] / 2 + 1.2, -(w["thick"] / 2 + 0.4), -(w["thick"] / 2 + 1.2)):      # 🔴 C-2P: 写した箱は左右が逆 = 両側を見る
                x = w["cx"] + ux * s + nx_ * d
                y = w["cy"] + uy * s + ny_ * d
                i, j = G.ij(x, y)
                if 0 <= i < G.nx and 0 <= j < G.ny and G.walk[j][i]:
                    zs.append(float(G.top[j, i]))
        if not zs:
            zs = [0.0]
        out.append({"cx": w["cx"], "cy": w["cy"], "len": w["len"], "thick": w["thick"], "yaw": w["yaw"],
                    "z0": round(min(zs) - 2.0, 2), "z1": round(max(zs) + 2.5, 2)})
    out, n_cut = _cut_fences_at_bridges(B, out)
    if n_cut:
        print("[CC-KIT] 🔴 C-2P: 可動橋の葉の根元（積み替えの台の内の縁・葉の幅）で落下止めの箱を切り欠いた %d か所 = そこは閂（立っている間・倒れる間）と葉（倒れた姿）が止める" % n_cut)
    return out, n_loop


def _cut_fences_at_bridges(B, boxes):
    """葉の軸の線の上（軸の点から法線の向きに ±2.5m の内・軸の向きにほぼ平行）の柵の箱から、軸の点 ± 葉の幅の半分 の区間を切り抜く"""
    brs = getattr(B, "bridges", None) or []
    if not brs:
        return boxes, 0
    out, n_cut = [], 0
    for w in boxes:
        a = math.radians(w["yaw"])
        ux, uy = math.cos(a), math.sin(a)
        segs = [(-w["len"] / 2.0, w["len"] / 2.0)]
        for b in brs:
            px, py = float(b["pivot"][0]), float(b["pivot"][1])
            ax, ay = float(b["axis"][0]), float(b["axis"][1])
            if abs(ux * ax + uy * ay) < 0.9:
                continue                                   # 軸の線と平行でない箱
            dx, dy = w["cx"] - px, w["cy"] - py
            if abs(dx * (-ay) + dy * ax) > 2.5:
                continue                                   # 軸の線から離れている
            hw = 0.5 * float(b.get("width", 10.0)) + 0.3
            # 箱の線の上の座標 s（箱の中心 = 0）で、軸の点の位置と切る区間
            s0 = -(dx * ux + dy * uy)
            lo, hi = s0 - hw, s0 + hw
            nxt = []
            for (p, q) in segs:
                if hi <= p or lo >= q:
                    nxt.append((p, q))
                    continue
                n_cut += 1
                if lo - p > 0.3:
                    nxt.append((p, lo))
                if q - hi > 0.3:
                    nxt.append((hi, q))
            segs = nxt
        for (p, q) in segs:
            m = 0.5 * (p + q)
            out.append(dict(w, cx=w["cx"] + ux * m, cy=w["cy"] + uy * m, len=q - p))
    return out, n_cut


def _seg_dist(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    t = 0.0 if L2 < 1e-9 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L2))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def _in_poly(x, y, pts):
    inside = False
    n = len(pts)
    for i in range(n):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % n]
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
            inside = not inside
    return inside


def _clean_loop(P, dup_m=0.05, max_turn_deg=120.0):
    """閉じた折れ線の掃除: 同じ点の連続を落とし、120° を超える折り返し（ヘアピン）の点を落とす（無くなるまで）。"""
    Q = []
    for p in P:
        if not Q or math.hypot(p[0] - Q[-1][0], p[1] - Q[-1][1]) > dup_m:
            Q.append(p)
    if len(Q) > 1 and math.hypot(Q[0][0] - Q[-1][0], Q[0][1] - Q[-1][1]) <= dup_m:
        Q.pop()
    changed = True
    while changed and len(Q) > 3:
        changed = False
        n = len(Q)
        for i in range(n):
            p0, p1, p2 = Q[i - 1], Q[i], Q[(i + 1) % n]
            v1 = (p1[0] - p0[0], p1[1] - p0[1]); v2 = (p2[0] - p1[0], p2[1] - p1[1])
            l1, l2 = math.hypot(*v1), math.hypot(*v2)
            if l1 < 1e-6 or l2 < 1e-6:
                Q.pop(i); changed = True; break
            c = (v1[0] * v2[0] + v1[1] * v2[1]) / (l1 * l2)
            if math.degrees(math.acos(max(-1.0, min(1.0, c)))) > max_turn_deg:
                Q.pop(i); changed = True; break
    return Q


def loop_max_turn(P):
    n = len(P); worst = 0.0
    for i in range(n):
        p0, p1, p2 = P[i - 1], P[i], P[(i + 1) % n]
        v1 = (p1[0] - p0[0], p1[1] - p0[1]); v2 = (p2[0] - p1[0], p2[1] - p1[1])
        l1, l2 = math.hypot(*v1), math.hypot(*v2)
        if l1 > 1e-6 and l2 > 1e-6:
            c = (v1[0] * v2[0] + v1[1] * v2[1]) / (l1 * l2)
            worst = max(worst, math.degrees(math.acos(max(-1.0, min(1.0, c)))))
    return worst


def _fillet_line_circle(p0, d, ra, rho, tdir):
    """🔴 C-2P: 直線（点 p0 を通り向き d）と、原点中心・半径 ra の円を、半径 rho の円弧でつなぐ。円弧は ra の外・直線の tdir の側。
       戻り = (直線の上の接点 T1, 円弧の点の列〔T1 の次 … T2 の前〕, 円の上の接点 T2)。作れなければ None"""
    nx, ny = -d[1], d[0]
    if nx * tdir[0] + ny * tdir[1] < 0:
        nx, ny = -nx, -ny
    ax, ay = p0[0] + rho * nx, p0[1] + rho * ny
    ad = ax * d[0] + ay * d[1]
    disc = ad * ad - (ax * ax + ay * ay) + (ra + rho) ** 2
    if disc <= 0:
        return None
    cands = [-ad + math.sqrt(disc), -ad - math.sqrt(disc)]          # p0 + d·s が接点
    best = None
    for s in cands:
        cx, cy = ax + d[0] * s, ay + d[1] * s
        t1 = (p0[0] + d[0] * s, p0[1] + d[1] * s)
        if math.hypot(*t1) < ra:                                      # 接点が円の内 = 違う方の解
            continue
        if best is None or abs(s) < abs(best[0]):
            best = (s, cx, cy, t1)
    if best is None:
        return None
    s, cx, cy, t1 = best
    k = ra / (ra + rho)
    t2 = (cx * k, cy * k)
    a1, a2 = math.atan2(t1[1] - cy, t1[0] - cx), math.atan2(t2[1] - cy, t2[0] - cx)
    da = (a2 - a1 + math.pi) % (2 * math.pi) - math.pi
    n = max(2, int(abs(math.degrees(da)) / 10.0) + 1)
    mid = [(cx + rho * math.cos(a1 + da * i / n), cy + rho * math.sin(a1 + da * i / n)) for i in range(1, n)]
    return t1, mid, t2, s


def make_loops(B, spokes, r_mid=108.0, r_top=92.0, r_bot=48.0, clear_m=1.6, edge_m=1.3):
    """坂の周回（C-2N-B・xgear.CCRig 10）: 隣り合う 2 本の口の坂を通る閉じた周回。
       中環 → 口の坂を下る → 闘技場の外寄りの弧 → 隣の口の坂を上る → 中環の弧で戻る。
       🔴 道具で検査する: 全ての点が走れる面の上（縁から edge_m 以上）・当たりのある物（遮蔽・柱・コア）から clear_m 以上（船体の半幅 1.0m + 余白）。
       口の直線は外側・内側を別々に横へずらす（0〜±8.5m）、弧は半径を変える（闘技場 44 ± 2・中環 108 ± 2）= 最初に通る物を使う。"""
    R = B.raster(res=0.5)
    walk = R["cnt"] > 0

    def on_walk(x, y):
        for dx, dy in ((0, 0), (edge_m, 0), (-edge_m, 0), (0, edge_m), (0, -edge_m),
                       (edge_m * 0.7, edge_m * 0.7), (-edge_m * 0.7, edge_m * 0.7), (edge_m * 0.7, -edge_m * 0.7), (-edge_m * 0.7, -edge_m * 0.7)):
            i, j = int((x + dx - R["x0"]) / R["res"]), int((y + dy - R["y0"]) / R["res"])
            if not (0 <= i < R["nx"] and 0 <= j < R["ny"] and walk[j, i]):
                return False
        return True

    solids = [s["pts"] for s in B.solids]

    def clear(x, y):
        for pts in solids:
            if _in_poly(x, y, pts):
                return False
            n = len(pts)
            if min(_seg_dist(x, y, *pts[k], *pts[(k + 1) % n]) for k in range(n)) < clear_m:
                return False
        return True

    def ok_path(P, step=1.0):
        for k in range(len(P) - 1):
            (ax, ay), (bx, by) = P[k], P[k + 1]
            L = math.hypot(bx - ax, by - ay)
            for s in range(int(L / step) + 1):
                t = s * step / max(L, 1e-6)
                x, y = ax + (bx - ax) * t, ay + (by - ay) * t
                if not (on_walk(x, y) and clear(x, y)):
                    return False
        return True

    def th(r, a):
        return (r * math.cos(math.radians(a)), r * math.sin(math.radians(a)))

    def arc(r, a0, a1, step_deg=4.0):
        n = max(2, int(abs(a1 - a0) / step_deg) + 1)
        return [th(r, a0 + (a1 - a0) * k / (n - 1)) for k in range(n)]

    def best_radial(a, inward, step=1.0, rate=0.8):
        """口の直線（中環 r_mid → 坂の下 r_bot）を 1m ごとの節に分け、節ごとに通れる横のずらし（−8.5〜+8.5m・0.5m 刻み）を求め、
           隣の節との差が rate（m / m）以下でつながる列のうち、ずらしの変化と中心からの離れが最小の列を選ぶ（動的計画法）。
           サブ拠点の遮蔽（口の付け根に立つ）を外側で避け、坂へ入る所で寄せる道が自動で出る。"""
        ux, uy = math.cos(math.radians(a)), math.sin(math.radians(a))
        nx_, ny_ = -uy, ux
        rs = [r_mid - k * step for k in range(int((r_mid - r_bot) / step) + 1)]
        offs = [o * 0.5 for o in range(-17, 18)]
        feas = []
        for r in rs:
            cx, cy = th(r, a)
            feas.append([o for o in offs if on_walk(cx + nx_ * o, cy + ny_ * o) and clear(cx + nx_ * o, cy + ny_ * o)])
        if any(not f for f in feas):
            return None, None
        INF = 1e18
        cost = [{o: 0.05 * abs(o) for o in feas[0]}]
        back = [{}]
        for k in range(1, len(rs)):
            ck, bk = {}, {}
            for o in feas[k]:
                best, arg = INF, None
                for po, pc in cost[k - 1].items():
                    if abs(o - po) <= rate * step + 1e-9:
                        c = pc + abs(o - po) + 0.05 * abs(o)
                        if c < best:
                            best, arg = c, po
                if arg is not None:
                    ck[o], bk[o] = best, arg
            if not ck:
                return None, None
            cost.append(ck)
            back.append(bk)
        o = min(cost[-1], key=cost[-1].get)
        seq = [o]
        for k in range(len(rs) - 1, 0, -1):
            o = back[k][o]
            seq.append(o)
        seq.reverse()
        P = []
        for k, (r, o) in enumerate(zip(rs, seq)):
            if k % 4 == 0 or k == len(rs) - 1 or (0 < k < len(rs) - 1 and seq[k - 1] != o):
                cx, cy = th(r, a)
                P.append((cx + nx_ * o, cy + ny_ * o))
        prof = "外 %+.1f → 内 %+.1f（最大 %+.1f）" % (seq[0], seq[-1], max(seq, key=abs))
        return (P if inward else P[::-1]), prof

    angs = sorted(a for a, _ in spokes)
    down_of, up_of = {}, {}
    for a in angs:
        down_of[a] = best_radial(a, True)
        up_of[a] = best_radial(a, False)
    loops, report = [], []
    for k in range(len(angs)):
        a, b = angs[k], angs[(k + 1) % len(angs)] + (360.0 if k == len(angs) - 1 else 0.0)
        down, pa = down_of[a]
        up, pb = up_of[b % 360.0]
        if down is None or up is None:
            report.append("🔴 周回 %03d→%03d を作れない（口 %03d の直線がどのずらしでも縁か当たりに掛かる）"
                          % (a % 360, b % 360, a % 360 if down is None else b % 360))
            continue
        best = None
        # 🔴 C-2N-B: 弧は「口の直線が実際に終わった角度」から始め、「次の口の直線が始まる角度」で終える。
        #    口の角度（a・b）から始めると、ずらした直線の端（例 (−108, 7)）→ 口の中心線 (−108, 0) → 弧 (−107.7, 8.0) の
        #    折り返し（ヘアピン）ができ、機体がその点を回り続けた（坂の試験 2 回目の「区間が進まない」3 機の正体）
        def ang_near(pt, ref):
            g = math.degrees(math.atan2(pt[1], pt[0]))
            while g - ref > 180.0:
                g -= 360.0
            while g - ref < -180.0:
                g += 360.0
            return g
        a_in, b_in = ang_near(down[-1], a), ang_near(up[0], b)
        b_out, a_out = ang_near(up[-1], b), ang_near(down[0], a)
        # 闘技場の弧の半径の候補: 設計が B.loop_arena_r を持てばそれ（C-2N-C = 制圧エリアの環の中の遮蔽を避ける）
        for ra in getattr(B, "loop_arena_r", (44.0, 43.0, 45.0, 42.0, 46.0)):
            p_in = None
            # 🔴 C-2P: 口の直線 → 闘技場の弧 → 次の口の直線 の 2 つの直角の折れを円弧で丸める（設計が B.loop_fillet_r を持つ盤面だけ・大きい半径から試す）
            for rho in tuple(getattr(B, "loop_fillet_r", ())) + (0.0,):
                if rho <= 0.0:
                    cand, fil = down + arc(ra, a_in, b_in) + up, 0.0
                else:
                    sgn = 1.0 if b_in >= a_in else -1.0
                    def tang(g):
                        return (-sgn * math.sin(math.radians(g)), sgn * math.cos(math.radians(g)))
                    def unit(p, q):
                        l_ = math.hypot(q[0] - p[0], q[1] - p[1])
                        return ((q[0] - p[0]) / l_, (q[1] - p[1]) / l_)
                    d_in = unit(down[-2], down[-1])                      # 口の直線の終わりの向き（内向き）
                    d_out = unit(up[0], up[1])                          # 次の口の直線の始めの向き（外向き）
                    f1 = _fillet_line_circle(down[-1], d_in, ra, rho, tang(a_in))
                    t_end = tang(b_in)
                    f2 = _fillet_line_circle(up[0], d_out, ra, rho, (-t_end[0], -t_end[1]))
                    if f1 is None or f2 is None:
                        continue
                    (t1, m1, t2, s1), (u1, m2, u2, s2) = f1, f2
                    g1, g2 = ang_near(t2, a_in), ang_near(u2, b_in)
                    if (g2 - g1) * sgn < 2.0:                           # 弧が残らない（丸めどうしが重なる）
                        continue
                    # 直線の上の接点より先（内側）の点を落とす。接点が直線の端より内（s > 0）なら端までを残す
                    keep_d = [p for p in down if (p[0] - t1[0]) * d_in[0] + (p[1] - t1[1]) * d_in[1] < -0.05]
                    keep_u = [p for p in up if (p[0] - u1[0]) * d_out[0] + (p[1] - u1[1]) * d_out[1] > 0.05]
                    if len(keep_d) < 2 or len(keep_u) < 2:
                        continue
                    cand = keep_d + [t1] + m1 + arc(ra, g1, g2) + m2[::-1] + [u1] + keep_u
                    fil = rho
                if ok_path(cand):
                    p_in, fil_used = cand, fil
                    break
            if p_in is None:
                continue
            for rm in (r_mid, r_mid - 2.0, r_mid + 2.0, r_mid - 4.0, r_mid + 4.0, r_mid - 5.5, r_mid + 5.5):
                P = _clean_loop(p_in + arc(rm, b_out, a_out))
                if ok_path(P + [P[0]]):
                    best = (P, ra, rm, fil_used)
                    break
            if best:
                break
        if best:
            P, ra, rm, fil = best
            L = sum(math.hypot(P[i + 1][0] - P[i][0], P[i + 1][1] - P[i][1]) for i in range(len(P) - 1))
            loops.append({"name": "loop_%03d_%03d" % (a % 360, b % 360), "pts": [(round(x, 2), round(y, 2)) for x, y in P]})
            report.append("周回 %03d→%03d ✅ 長さ %.0fm（坂 2 本・口 %03d のずらし %s / 口 %03d のずらし %s・闘技場の弧 r %.1f・中環 r %.0f・当たりとの間 %.1fm・最大の曲がり %.0f°%s）"
                          % (a % 360, b % 360, L, a % 360, pa, b % 360, pb, ra, rm, clear_m, loop_max_turn(P),
                             ("・口と弧のつなぎ = 半径 %.0fm の円弧" % fil) if fil > 0 else ""))
        else:
            report.append("🔴 周回 %03d→%03d を作れない（闘技場の弧か中環の弧が縁か当たりに掛かる）" % (a % 360, b % 360))
    return loops, report


def _fence_end_z(G, f, sg):
    """柵の箱の端（sg = ±1 = 長手の向き）の走れる面の高さ（内の面から 0.4〜2m 内側の走れる面）"""
    a = math.radians(f["yaw"])
    ux, uy = math.cos(a), math.sin(a)
    nx, ny = -uy, ux
    s = sg * (f["len"] / 2.0 - 0.3)
    for d in (0.4, 0.8, 1.2, 2.0, 3.0):
        x = f["cx"] + ux * s + nx * (f["thick"] / 2.0 + d)
        y = f["cy"] + uy * s + ny * (f["thick"] / 2.0 + d)
        i, j = G.ij(x, y)
        if 0 <= i < G.nx and 0 <= j < G.ny and G.walk[j][i]:
            return float(G.top[j, i])
    return f["z0"] + 2.0


def fence_kind(f):
    """柵の箱 1 枚の種類: 外環（r 203〜236・拠点の円の縁を除く）/ それ以外の縁（cc_invisible_check も同じ判定を使う = 1 か所）"""
    r = math.hypot(f["cx"], f["cy"])
    base = math.hypot(f["cx"], abs(f["cy"]) - 196.0) <= 32.0        # 拠点の円の縁は外環ではない（内の縁に数える）
    return "fence_outer" if (203.0 <= r <= 236.0 and not base) else "fence_inner"


WAIST_BELOW = 0.3          # 🔴 C-2N-F: 腰壁の当たりの箱 = 床 −0.3m（床板の中）〜床 +1.2m（壁の上面 = cc_proc.FENCE_H）


def add_fence_visuals(B, fz):
    """🔴 C-2N-E: 柵の見え（当たりの箱 = 変えない）。外環（既定 ON）/ それ以外の縁（既定 OFF = 見えない当たりのまま・名指し）に分ける（xgear.CCKitAsset の 512 / 1024）
       🔴 C-2N-F: 外環の柵に「腰壁の当たり」（壁の形に一致する箱 = 床 −0.3〜+1.2m）も作る = 18 が別の箱として置き、C++ がビット 512（壁の見え）と一緒に切り替える（L5 の比較）"""
    G = _Grid(B.raster(res=FENCE_RES))
    n = {"fence_outer": 0, "fence_inner": 0}
    len_ = {"fence_outer": 0.0, "fence_inner": 0.0}
    waist, dz_max = [], 0.0
    for f in fz:
        kind = fence_kind(f)
        f["outer"] = (kind == "fence_outer")
        seg = dict(f, z_a=_fence_end_z(G, f, -1), z_b=_fence_end_z(G, f, 1))
        with B.slot(kind, mode="asset_extra", record=False):
            CP.fence_wall(B, seg)
        if kind == "fence_outer":
            with B.slot("fence_rail_outer", mode="asset_extra", record=False):
                CP.fence_rail(B, seg)
            za, zb = seg["z_a"], seg["z_b"]
            dz_max = max(dz_max, abs(za - zb))
            waist.append({"cx": f["cx"], "cy": f["cy"], "len": f["len"], "thick": f["thick"], "yaw": f["yaw"],
                          "z0": round(min(za, zb) - WAIST_BELOW, 2), "z1": round(max(za, zb) + CP.FENCE_H, 2)})
        n[kind] += 1
        len_[kind] += f["len"]
    B.fence_counts = {"n": n, "len": {k: round(v, 1) for k, v in len_.items()}}
    B.fence_waist = waist
    B.fence_waist_dz_max = dz_max
    return B.fence_counts


ON_WALK_OK = ("plaza_cov", "lane_cov", "sub_cov", "flank_cov", "core", "spire",
              "isle_cov", "isle_ped", "tb_tower")   # 意図して走れる面の上に置く物（遮蔽・コア・拠点の尖塔）


def solid_overlaps(B, res=0.5):
    """🔴 走れる面の上に当たりのある物が無いか（C-2N-B で見つけた型 = 胸壁が中環を横切っていた）。
       B.solids の各多角形について、中に入る走れる面の格子のセル数を数える。意図して置く物（ON_WALK_OK で始まる名前）は別に数える。"""
    R = B.raster(res=res)
    walk = R["cnt"] > 0
    bad, ok = [], []
    for s in B.solids:
        pts = s["pts"]
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        i0, i1 = int((min(xs) - R["x0"]) / res), int((max(xs) - R["x0"]) / res) + 1
        j0, j1 = int((min(ys) - R["y0"]) / res), int((max(ys) - R["y0"]) / res) + 1
        n = 0
        for j in range(max(0, j0), min(R["ny"], j1 + 1)):
            for i in range(max(0, i0), min(R["nx"], i1 + 1)):
                if walk[j, i] and _in_poly(R["x0"] + (i + 0.5) * res, R["y0"] + (j + 0.5) * res, pts):
                    n += 1
        if n:
            (ok if s["name"].startswith(ON_WALK_OK) else bad).append((s["name"], n))
    return bad, ok


def bridge_part(cls):
    """🔴 C-2P: 可動橋の類の名前の約束 BR_<名前>_<部品>（LEAF = 葉〔走れる + 当たり〕・LEAFV = 葉と回る見えだけ・BAR = 閂〔当たり〕・CHUTE = 鎖の筒〔当たり〕）→ (名前, 部品) / None"""
    if not cls.startswith("BR_") or cls.count("_") < 2:
        return None
    nm, part = cls[3:].rsplit("_", 1)
    return (nm, part) if part in ("LEAF", "LEAFV", "BAR", "CHUTE") else None


def _rot_about(p, pivot, axis, deg):
    """点 p を、pivot を通る axis（単位ベクトル）のまわりに deg°（右ねじ）回す（ロドリゲスの式・盤面の座標）"""
    a = math.radians(deg)
    k = np.array(axis, float) / max(1e-9, float(np.linalg.norm(axis)))
    v = np.array(p, float) - np.array(pivot, float)
    r = v * math.cos(a) + np.cross(k, v) * math.sin(a) + k * float(np.dot(k, v)) * (1.0 - math.cos(a))
    return [float(x) for x in (r + np.array(pivot, float))]


def ext_layout_rows(B):
    """🔴 C-2P（docs/83）: 設計の B.bridges・B.relics・B.placeholders → 配置ファイルの行（読む者 = XGearCCExt.cpp）"""
    br, rl, ph = getattr(B, "bridges", None) or [], getattr(B, "relics", None) or [], getattr(B, "placeholders", None) or []
    if not (br or rl or ph):
        return []
    L = ["", "# ---- 増築（C-2P・docs/83）= XGearCCExt が読む ----",
         "# bridge | 名前 | 陣営 | 軸の点 x | y | z | 軸の向き x | y | 立つ角° | 倒れる秒 | 倒れた姿の先 x | y | z | 立った姿の先 x | y | z",
         "#   葉の類（BR_<名前>_LEAF ほか）の頂点は倒れた姿の座標。立った姿 = 軸のまわりに 立つ角（右ねじ）。🔴 倒れる時刻は持たない（C-3）= 既定の姿は param bridge_default",
         "param | bridge_default | %s" % getattr(B, "bridge_default", "up")]
    if br:
        # 🔴 完成フェーズ 段 4 波 4: 橋が倒れてくる先（足跡）の数（XGearCCExt::InBridgeFall が読む = 壁を置けない・下の機体を外へ押す）
        hd = br[0].get("head") or {}
        L += ["# 橋が倒れてくる先（足跡）= 葉の幅・先の頭の幅と長さ・葉の厚み（m）",
              "param | bridge_w | %.1f" % float(br[0].get("width", 10.0)),
              "param | bridge_head_w | %.1f" % float(hd.get("tangent", 18.0)),
              "param | bridge_head_len | %.1f" % (float(hd.get("r1", 29.0)) - float(hd.get("r0", 20.0))),
              "param | bridge_thick | %.1f" % float(br[0].get("thick", 1.6))]
    for b in br:
        pv, ax = [float(v) for v in b["pivot"]], [float(v) for v in b["axis"]]
        tip = b.get("tip")
        if tip is None:
            # 葉の類の頂点のうち軸の点からいちばん遠い点（回す向きの検算に使う目印）
            far, tip = -1.0, pv
            for c in b.get("leaf", []):
                for p in getattr(B.M.get(c), "P", []) or []:
                    d = (p[0] - pv[0]) ** 2 + (p[1] - pv[1]) ** 2 + (p[2] - pv[2]) ** 2
                    if d > far:
                        far, tip = d, [float(p[0]), float(p[1]), float(p[2])]
        up = _rot_about(tip, pv, ax + [0.0] if len(ax) == 2 else ax, float(b["up_deg"]))
        L.append("bridge | %s | %s | %.3f | %.3f | %.3f | %.5f | %.5f | %.3f | %.1f | %.3f | %.3f | %.3f | %.3f | %.3f | %.3f" % (
            b["name"], b.get("team", "-"), pv[0], pv[1], pv[2], ax[0], ax[1], float(b["up_deg"]), float(b.get("fall_sec", 20.0)),
            tip[0], tip[1], tip[2], up[0], up[1], up[2]))
        for d in b.get("drops", []) or []:
            L.append("drop | %s | %.3f | %.3f | %.3f | %.3f | %.2f" % (b["name"], d["x"], d["y"], d["z_top"], d["z_floor"], float((d.get("size") or [5.0])[0] if isinstance(d.get("size"), (list, tuple)) else d.get("size", 5.0))))
    if rl:
        L.append("# relic | 名前 | x | y | z（中心）| 高さ m = 宙に浮くレリック（RELIC_01 の形だけ・当たり無し）")
    for r in rl:
        L.append("relic | %s | %.3f | %.3f | %.3f | %.2f" % (r["name"], r["x"], r["y"], r["z"], r.get("h", 6.0)))
    if ph:
        L.append("# ph | 鍵（類か名前）| 何 | 発注の番号（docs/81 §2-E）| x | y | z = 仮の形（確認部屋の札・xgear.CCPlaceholder）")
    for h in ph:
        at = h.get("at") or [0.0, 0.0, 0.0]
        L.append("ph | %s | %s | %s | %.2f | %.2f | %.2f" % (h.get("cls") or h.get("name") or "?", str(h.get("what", "?")).replace("|", "/"),
                                                    str(h.get("order", "-")).replace("|", "/"), at[0], at[1], at[2]))
    return L


def write_layout(B, name, design_rel, path, spokes=None):
    lv = "XGear_CCK_" + "".join(p.capitalize() for p in name.split("_"))   # CCK = 設計の道具の盤面（17 の XGear_CC_* と重ならない）
    R = B.raster(res=1.0)
    walk = R["cnt"] > 0
    ys, xs = np.nonzero(walk)
    x0 = R["x0"] + xs.min() * R["res"]; x1 = R["x0"] + (xs.max() + 1) * R["res"]
    y0 = R["y0"] + ys.min() * R["res"]; y1 = R["y0"] + (ys.max() + 1) * R["res"]
    zr = getattr(B, "zone_r", 20.0)
    zin = getattr(B, "zone_r_in", None)
    L = ["# data/cc_%s.txt — 🔴 生成物（手で直さない）。真実源 = %s（設計の道具の盤面）。" % (name, design_rel),
         "#   書く者: tools/c2n/kit/export_ue.py --write-layout（出撃点・場所・経路・周回・框・定数）/ 読む者: XGearCCGameMode（Content/XGear/Data へ ready が写す）",
         "#   形（走れる面・柵・構造物・景色）は export_ue.py --build → data/cc_%s.build.json → tools/ue/18_build_cc_kit.py。" % name,
         "#   座標: m。原点 = コア。x = 東・y = 北。陣営の写し = y → −y（team_mirror = y）。route 行は青（A）だけ = 赤は GameMode が写す。",
         "param | name | %s" % name,
         "param | level | /Game/XGear/Maps/%s" % lv,
         "param | builder | kit",
         "param | board_label | %s" % getattr(B, "board_label", "盤面 B（%s）" % name),
         "param | design | %s" % design_rel,
         "param | team_mirror | %s" % B.team_mirror,
         "param | zone_r | %g" % zr]
    if zin is not None:
        L.append("param | zone_r_in | %g" % zin)
    core = getattr(B, "core", None) or {}
    L += ["param | spire_r | %g" % getattr(B, "core_base_r", 5.0),
          "param | spire_h | %g" % float(core.get("h", 18.0)),
          "param | plaza_r | %g" % (B.plaza[2] if B.plaza else 50.0),
          "param | bounds | %.1f,%.1f,%.1f,%.1f" % (x0, y0, x1, y1),
          "param | fall_z | %g" % getattr(B, "fall_z", -10.0),
          "param | site_lights | 0",
          "param | raster_m | 0.5",
          "param | players_per_team | 5",
          "param | session_sec | 600",
          "param | target_score | 4000",
          "",
          "# site | 名前 | 種別 | x | y | チーム"]
    for s in B.sites:
        L.append("site | %s | %s | %.2f | %.2f | %s" % (s["name"], s["kind"], s["x"], s["y"], s["team"]))
    L += ["", "# spawn | チーム | x | y | 向き°（東 = 0・反時計回り）"]
    for s in B.spawns:
        L.append("spawn | %s | %.2f | %.2f | %.1f" % (s["team"], s["x"], s["y"], s["yaw"]))
    L += ["", "# route | 名前 | x,y;x,y;…（青の出撃点 → 制圧エリアの縁）"]
    for r in B.routes:
        if r["team"] != "A":
            continue
        L.append("route | %s | %s" % (r["name"], ";".join("%.2f,%.2f" % (p[0], p[1]) for p in r["pts"])))
    # 🔴 C-2P: 橋の経路 = 根元までの経路（bridge_root）+ 葉の上（周回 bridge_<A の橋> の落ちる点まで）。葉の上は経路の道具で書けない（走れる面の格子の外）
    ex_ = {lp["name"]: lp for lp in (getattr(B, "loops_extra", None) or [])}
    br_root = next((r for r in B.routes if r["team"] == "A" and r["name"] == "bridge_root"), None)
    for b in getattr(B, "bridges", None) or []:
        lp = ex_.get("bridge_%s" % b["name"])
        if b.get("team") != "A" or br_root is None or lp is None or not lp.get("drops"):
            continue
        kd = lp["drops"][0]
        pts_ = list(br_root["pts"]) + [tuple(p) for p in lp["pts"][:kd + 1]]
        L.append("route | bridge_core | %s" % ";".join("%.2f,%.2f" % (p[0], p[1]) for p in pts_))
    if getattr(B, "route_arrive", None):
        L.append("param | route_arrive | %s" % B.route_arrive)
    if getattr(B, "canyon", None):
        import cc_stage7 as S7
        L.append("# 渓谷の水と滝（PV・予告編用だけ = xgear.CCPv 1 のとき C++ が置く・試合では読み込まない）: 軸の向き°, 口の距離, 壁の長さ, 谷の幅 口, 奥, 水面 z, 雲海 z（m）")
        L.append("param | pv_canyon | %s" % S7.build(B, CS.assets(with_tex=False))["pv_param"])
    loops = getattr(B, "loops", None)
    if not loops and spokes:
        # 当たり（遮蔽・柱）との間は広い方から試す（2.4 → 2.0 → 1.6m）。周回ごとに通った最も広い値を使う
        #   🔴 C-2N-B: 1.6m（船体の半幅 1.0 + 0.6）だと、追従の先読みが角を切ってサブ拠点の遮蔽の角を擦り続けた（壁 592 回・stall 2）
        got, lines = {}, {}
        # 🔴 β P2（C-354・2026-11-23）: いちばん広い機体 = オペレーター（船体の半幅 1.6 m）。2.4 m だと遮蔽の端まで余白 0.8 m しか無く、
        #    坂の周回 loop_270_305 の (−6.4, −80.4)（低い遮蔽 lane_cov2 の西の端）で挟まった（盤面 B のゲートの stall・約半分のランで）。
        #    周回は bot の道の網にも入る（XGearCCBotNav の AddPoly）= 試合の bot も同じ所を通る。経路の余白の決まり 3.2 m（半幅 1.6 + 1.6）から試す
        for cm in (3.2, 2.8, 2.4, 2.0, 1.6):
            lps, rep = make_loops(B, spokes, clear_m=cm)
            for lp in lps:
                got.setdefault(lp["name"], lp)
            for ln in rep:
                key = ln.split("周回 ", 1)[1].split(" ", 1)[0] if "周回 " in ln else ln
                if key not in lines or ("✅" in ln and "✅" not in lines[key]):
                    lines[key] = ln
        loops = [got[k] for k in sorted(got)]
        for k in sorted(lines):
            print("[CC-KIT] " + lines[k])
    B.loops = loops or []
    L += ["", "# loop | 名前 | x,y;…（坂の周回 = xgear.CCRig 10。閉じた折れ線・書いた物のまま。設計に無ければ make_loops が口の坂から作る）"]
    for lp in B.loops:
        L.append("loop | %s | %s" % (lp["name"], ";".join("%.2f,%.2f" % (p[0], p[1]) for p in lp["pts"])))
    # 🔴 C-2P: 設計が足す周回（外環の縁をなぞる・中州・橋 → 落とし口 → 内部）。印 = ^1（葉の上 = 2 層目）・!drop（この点で落とし口へ落ちる）
    #   🔴 長い区間は 10m 以下に刻む（道は同じ）: 坂の周回の「区間が 8 秒進まない」は区間が短い前提 = 葉の上の 1 区間 119m は 11 m/s で 10.8 秒かかり、誤って立った（実走 slope2a）
    for lp in getattr(B, "loops_extra", None) or []:
        lv_, dr_ = lp.get("level") or [], set(lp.get("drops") or [])
        pts_, cells = lp["pts"], []
        for k, p in enumerate(pts_):
            q = pts_[(k + 1) % len(pts_)]
            lvk = 1 if (k < len(lv_) and lv_[k]) else 0
            cells.append("%.2f,%.2f%s%s" % (p[0], p[1], "^1" if lvk else "", "!drop" if k in dr_ else ""))
            seg = math.hypot(q[0] - p[0], q[1] - p[1])
            lvq = 1 if (((k + 1) % len(pts_)) < len(lv_) and lv_[(k + 1) % len(pts_)]) else 0
            if seg > 10.0 and k not in dr_:                        # 落ちる点の次の区間（落とし口 → 内部）は刻まない
                nseg = int(math.ceil(seg / 10.0))
                for i in range(1, nseg):
                    cells.append("%.2f,%.2f%s" % (p[0] + (q[0] - p[0]) * i / nseg, p[1] + (q[1] - p[1]) * i / nseg, "^1" if (lvk and lvq) else ""))
        L.append("loop | %s | %s" % (lp["name"], ";".join(cells)))
    L += ["", "# frame | 名前 | 種別（aerial = 置いたカメラ / chase = 製品のカメラ）| x | y | z | 向き° | 俯角° | 水平画角° [| 平行投影の幅 m]",
          "#   平行投影の幅 = 設計の描画が平行投影（ortho）の框（top）。UE も同じ投影で撮る（C-2N-B: 透視で撮ると描いた絵と重ならない = 形の一致 35%）"]
    for c in B.cams:
        if c["kind"] == "drive":
            L.append("frame | %s | chase | %.2f | %.2f | %.2f | %.1f | %.1f | %.1f" % (c["name"], c["machine"][0], c["machine"][1], c["machine"][2],
                                                                                     c["yaw"], c["pitch"], c["hfov"]))
        else:
            L.append("frame | %s | aerial | %.2f | %.2f | %.2f | %.1f | %.1f | %.1f" % (c["name"], c["loc"][0], c["loc"][1], c["loc"][2],
                                                                                      c["yaw"], c["pitch"], c["hfov"])
                     + (" | %.1f" % float(c["ortho"]) if c.get("ortho") else ""))
    L += ext_layout_rows(B)      # 🔴 C-2P: 増築（可動橋・落とし口・宙に浮くレリック・仮の形）= XGearCCExt が読む行。無い設計は 0 行
    io.open(path, "w", encoding="utf-8", newline="\n").write("\n".join(L) + "\n")
    return lv


def make_ridge1f(B):
    """🔴 L-C 段 C: 類 RIDGE1（遠い山塊 R1 + 設計の台地 20 か所）から台地の三角形だけを除いた写しを、新しい類 RIDGE1F として足す（見えだけ・当たり無し）。
       前の類 RIDGE1 は触らない（glb はバイト一致のまま）。C++ は xgear.LB のビット 8192（近い台地の資産）が入のとき RIDGE1 を隠して RIDGE1F を出す。
       台地の三角形 = 3 頂点とも「台地の中心から 半径 × 1.30 の内」。数の検算 = 1 か所あたり 辺の数 × 5（側面 2 段 × 2 + 頂 1）と一致しなければ止まる"""
    import design_default as _DD
    src = B.M.get("RIDGE1")
    if src is None:
        return None
    cs = [(sx_ * _DD.th(dist_, az_)[0], sy_ * _DD.th(dist_, az_)[1], rad_ * 1.30) for (az_, dist_, _zt, rad_, _ns, _nf) in _DD.MESAS for sx_ in (1, -1) for sy_ in (1, -1)]
    want = sum(int(ns_) * 5 for (_az, _d, _zt, _r, ns_, _nf) in _DD.MESAS) * 4
    m = K.G.Mesh("RIDGE1F")
    n_drop = 0
    for t in range(0, len(src.I), 3):
        a, b, c = (src.P[src.I[t + k]] for k in range(3))
        if any(all(math.hypot(p[0] - cx_, p[1] - cy_) <= rr_ for p in (a, b, c)) for cx_, cy_, rr_ in cs):
            n_drop += 1
            continue
        m.tri_flat(a, b, c)
    if n_drop != want:
        raise SystemExit("🔴 L-C 段 C: RIDGE1 から除いた台地の三角形 %d ≠ 設計の数 %d（山塊の三角形を巻き込んだか、取りこぼした）= 建てない" % (n_drop, want))
    B.M["RIDGE1F"] = m
    print("[CC-KIT] 類 RIDGE1F（遠い山塊 R1 だけ）: RIDGE1 の三角形 %d − 台地 %d = %d（台地 20 か所の数と一致 ✅）" % (len(src.I) // 3, n_drop, len(m.I) // 3))
    return {"src": "RIDGE1", "tris": len(m.I) // 3, "dropped": n_drop}


PIER_REST = "PXA_S4_CPIER_PIER"      # 🔴 C-4H: 類 PIER の残りの写し（名前の形 = PXA_<種類>_<元の類> = 資産のときだけ見える手続きの形）


def make_pier_rest(B):
    """🔴 C-4H: 類 PIER（道の橋脚の箱 + 可動橋の台の下の塊・軸の塔の足）から、資産へ替える箱（cc_stage2.causeway_boxes）の三角形だけを除いた写しを、
       新しい類 PXA_S4_CPIER_PIER として足す（見えだけ・当たり無し）。前の類 PIER は触らない（glb はバイト一致のまま）。
       xgear.CCKitAsset のビット（種類 s4_cpier）が入 = PIER を隠し、資産 + この写しを出す / 切 = PIER だけ（前の見え）。C++ は変えない（18 が PIER へ CCK_PX のタグを焼く）。
       検算 = 箱の記録の三角形の範囲が類 PIER の網を重なり無く全部覆う・箱 1 つ = 三角形 10（頂 2 + 側面 4 × 2）・除く三角形の頂点が全部その箱の中。外れたら建てない"""
    import cc_stage2 as S2
    src = B.M.get("PIER")
    if src is None or not getattr(B, "boxes", None):
        return None
    reps, keep = S2.causeway_boxes(B)
    if not reps:
        return None
    n_tri = len(src.I) // 3
    pos = 0
    for b in sorted(reps + keep, key=lambda q: q["i0"]):
        if b["i0"] != pos or b["i1"] - b["i0"] != 10:
            raise SystemExit("🔴 C-4H: 類 PIER の箱 %s の三角形の範囲 %d〜%d が続いていない / 10 枚でない（箱でない形が類 PIER に書かれた）= 建てない" % (b["name"], b["i0"], b["i1"]))
        pos = b["i1"]
    if pos != n_tri:
        raise SystemExit("🔴 C-4H: 類 PIER の三角形 %d ≠ 箱の記録 %d 個 × 10 = %d = 建てない" % (n_tri, len(reps) + len(keep), pos))
    drop = set()
    for b in reps:
        cs, sn = math.cos(math.radians(b["yaw"])), math.sin(math.radians(b["yaw"]))
        for t in range(b["i0"], b["i1"]):
            for k in range(3):
                p = src.P[src.I[3 * t + k]]
                du, dv = (p[0] - b["x"]) * cs + (p[1] - b["y"]) * sn, -(p[0] - b["x"]) * sn + (p[1] - b["y"]) * cs
                if abs(du) > b["L"] / 2 + 1e-3 or abs(dv) > b["T"] / 2 + 1e-3 or not (b["z"] - 1e-3 <= p[2] <= b["z"] + b["H"] + 1e-3):
                    raise SystemExit("🔴 C-4H: 類 PIER の三角形 %d の頂点が箱 %s の外（記録と網がずれた）= 建てない" % (t, b["name"]))
            drop.add(t)
    m = K.G.Mesh(PIER_REST)
    for t in range(n_tri):
        if t not in drop:
            m.tri_flat(*(src.P[src.I[3 * t + k]] for k in range(3)))
    B.M[PIER_REST] = m
    print("[CC-KIT] 類 %s（類 PIER の残り = 手続きのまま残す箱 %d）: PIER の三角形 %d − 資産へ替える箱 %d × 10 = %d（箱の記録と一致 ✅・除いた頂点は全部その箱の中 ✅）" % (
        PIER_REST, len(keep), n_tri, len(reps), len(m.I) // 3))
    return {"src": "PIER", "tris": len(m.I) // 3, "dropped": len(drop), "boxes": len(reps), "kept_boxes": len(keep)}


# 🔴 C-4H 段 5（台帳 C-323）: リグの周回の道（B.loops_extra = 設計が足す周回）と柵の箱の距離。地上の区間だけ（葉の上・落下の区間は外す）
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
    os.makedirs(gen_dir, exist_ok=True)
    for f in os.listdir(gen_dir):
        if f.endswith(".glb"):
            os.remove(os.path.join(gen_dir, f))
    # 🔴 C-2N-E: 柵の箱（当たり）を先に作り（走れる面のラスタから = 前と同じ箱）、見えの形を類へ足してから書き出す
    fz, n_loop = fences(B)
    lf_lines, lf_bad = loop_fence_check(B, fz)      # 🔴 C-4H 段 5: 周回の道と柵の距離（C-323）
    for ln_ in lf_lines:
        print(ln_)
    assert lf_bad == 0, "🔴 リグの周回の道が柵に近い（%d 標本）= 一番幅の広い機体が擦る（C-323）。設計の loop_* の値を見直す" % lf_bad
    fence_counts = add_fence_visuals(B, fz)
    # 🔴 β F3（Ric 2026-11-26 03:09）: ハローの途切れ目の上の光の線（PXA_S9_HALO_GLOW_W）と結晶の群れの記録（B.s9_crys_recc）= ビット 2^27 のときだけ出る類（書き出しと結晶 v2 の前に足す）
    import cc_stage9 as _S9
    _S9.design_extra(B)
    # 🔴 L-B 段 1（結晶 v2）: 前の類（CRYSTAL・CORE = そのまま・当たりも前のまま）の記録から v2 の見えの類（CRYSTAL2・CORE2）と面の式の表（CRYSTAB.png）を作る
    import crystal_gen2 as C2
    crys2 = C2.build_all(B, gen_dir)
    ridge1f = make_ridge1f(B)      # 🔴 L-C 段 C: 近い台地を資産へ替えるとき（xgear.LB 8192）に出す「遠い山塊 R1 だけ」の類
    pier_rest = make_pier_rest(B)  # 🔴 C-4H: 道の橋脚を資産へ替えるとき（xgear.CCKitAsset の s4_cpier）に出す「類 PIER の残り」の類
    # 🔴 C-4H 段 4: 可動橋の部品（仮の形 → 資産 = cc_stage5）。置き方と残りの写し（PXA_S5_*）を書き出しの前に作る。可動橋の無い設計 = 何もしない
    import cc_stage5 as S5
    s5res = S5.build(B) if any(b_["base"].startswith("tb_") for b_ in (getattr(B, "boxes", None) or [])) else None
    s5rest = S5.make_rest(B, s5res, K) if s5res else {}
    for c_, v_ in s5rest.items():
        print("[CC-KIT] 類 %s（資産のときだけ出す手続きの形・元 = 類 %s）: 三角形 %d%s" % (c_, v_["src"], v_["tris"], ("（%s の %d − 資産へ替えた形 %d）" % (v_["src"], v_["src_tris"], v_["dropped"])) if "src_tris" in v_ else "（巻き上げ機の小屋の足 %d = 段丘から床まで）" % v_.get("feet", 0)))
    # 🔴 C-4H 段 6: 受け・葉・金具の部品（cc_stage6）。段 5 の置き方（塔・腕）を読む = 段 5 が無い設計は何もしない。残りの写し（PXA_S6_*）を書き出しの前に作る
    import cc_stage6 as S6
    s6res = S6.build(B, s5res) if s5res else None
    s6rest = S6.make_rest(B, s6res, K) if s6res else {}
    for c_, v_ in s6rest.items():
        print("[CC-KIT] 類 %s（資産のときだけ出す手続きの形・元 = 類 %s%s）: 三角形 %d（%s の %d − 資産へ替えた形 %d）" % (
            c_, v_["src"], "・葉と動く" if v_.get("move") else "", v_["tris"], v_["src"], v_["src_tris"], v_["dropped"]))
    # 🔴 β 夜 段 3（Ric 2026-11-26）: 可動橋の葉の一式（桁 = 棚の腰壁・軌条 = 手続きの形・桁を除いた葉の写し）= 書き出しの前に類を作る（ビット 2^26）
    import cc_stage9 as _S9L
    s9leaf = _S9L.leaf_pre(B, s6res, K) if s6res else {"instances": [], "classes": {}, "pxoff": {}, "lines": [], "report": {}}
    for ln_ in s9leaf["lines"]:
        print(ln_)
    man = B.export(gen_dir)
    walk_cls = sorted({d["mat"] for d in B.decks if d["walk"]})
    mats = (B.look or {}).get("mats", {})
    ph_cls = {h["cls"] for h in (getattr(B, "placeholders", None) or []) if h.get("cls")}
    cinfo = getattr(B, "class_info", None) or {}
    px_from = getattr(B, "px_from", {}) or {}
    owned = getattr(B, "slot_owned", {}) or {}
    classes = {}
    for g in man["glbs"]:
        c = g["cls"]
        src = px_from.get(c)
        mc = src or c                                              # 🔴 C-2N-D: 見えの仮の形は元の類の材・群れ・影（材の表は 1 つ）
        m = mats.get(mc, {})
        collide = (c in walk_cls or c in WALK_EXTRA) and not src
        bp_ = bridge_part(c)                                       # 🔴 C-2P: 可動橋の類（走れる面の格子には入れない 2 層目）
        if bp_:
            collide = bp_[1] in ("LEAF", "BAR", "CHUTE")
        ci_ = cinfo.get(c)                                         # 🔴 C-2P: 設計の類の表（増築の類の当たり・走れる・仮の形）
        if ci_ is not None:
            if ci_.get("hide_in_engine"):
                continue                                           # 置き場の印（PH_RELIC）= UE では出さない（RELIC_01 を C++ が置く）
            collide = bool(ci_.get("collide"))
        slot_k = (c.split("_", 1)[1][:-(len(src) + 1)].lower() if src else None)      # PX_<種類>_<類> の <種類>（小文字）
        tag_cls = CS.KINDS[slot_k][1] if (slot_k and slot_k in CS.KINDS) else mc     # 群れ = 種類の元の類（柱の帯も水道橋と柱の群れ）
        classes[c] = {"base": m.get("base"), "rough": m.get("rough"), "metal": m.get("metal"), "emis": m.get("emis"), "ek": m.get("ek"),
                      "collide": collide, "walk": c in walk_cls and not src,
                      # 🔴 C-2N-F: 霧の面は半透明 = Nanite にしない（Nanite は半透明の材を描かない）
                      # 🔴 C-2N-G: 結晶（群生・コア・仮の形の結晶）も Nanite にしない = 半透明の案 (b) と不透明の案 (a) を同じ描画の道で比べる（三角形 3.4 万 = 軽い）
                      "nanite": not (collide or c == "MARKER" or mc in ("MIST", "CRYSTAL", "CORE", "CRYSTAL2", "CORE2") or c in (crys2.get("classes") or {})),
                      "shadow": mc not in NO_SHADOW, "tag": GROUPS.get(tag_cls, "CC_KIT_BOARD"), "tris": g["tris"],
                      "file": os.path.basename(g["path"]), "uvs": int(g.get("uvs") or 0)}
        if bp_:
            # 葉 = 走れる（床の読み = XG_DECK）+ 当たり・動かせる / 閂・鎖の筒 = 当たり / 葉と回る見え = 動かせる
            classes[c].update({"walk": bp_[1] == "LEAF", "bridge": bp_[0], "bridge_part": bp_[1], "movable": bp_[1] in ("LEAF", "LEAFV"),
                               "nanite": False})
        if ci_ is not None:
            classes[c]["walk"] = bool(ci_.get("walk"))
            if ci_.get("moves"):
                classes[c]["movable"] = True
            if ci_.get("collide") or ci_.get("moves"):
                classes[c]["nanite"] = False
            if ci_.get("no_shadow"):
                classes[c]["shadow"] = False               # 🔴 tune6 段 2: 光の輪の類（RINGA・NEON_*）= 影を落とさない（前の輪 A = GLOW_W と同じ）
            if ci_.get("neon_ring"):
                # 🔴 tune6 段 2: 電光の殻 = 半透明（加算）= Nanite にしない。寸法（輪の高さ・半径・殻と芯の半径）を 18 の材へ渡す
                classes[c].update({"nanite": False, "neon_ring": dict(ci_["neon_ring"])})
        if c in ph_cls or (ci_ or {}).get("placeholder"):
            classes[c]["placeholder"] = True       # 🔴 C-2P: 仮の形 = 18 が縞の材とタグ CCK_PH を付ける
        if src:
            pre = "PXA" if c.startswith("PXA_") else ("PXD" if c.startswith("PXD_") else "PX")
            classes[c].update({"mat_cls": src, "px": pre, "slot_kind": c[len(pre) + 1: -(len(src) + 1)].lower()})
        elif collide and owned.get(c, 0) == g["tris"]:
            # 当たりの類の三角形が全部 置く物の文脈で書かれた（遮蔽・柱と門）= 見えは仮の形 / 資産が持つ → この類は当たりだけ（見えを隠す）
            classes[c]["render"] = False
        elif collide and owned.get(c, 0):
            print("[CC-KIT] 🔴 当たりの類 %s の三角形 %d のうち %d だけが置く物 = 仮の形と類の見えが重なる（設計を直す）" % (c, g["tris"], owned[c]))
    # 🔴 L-B 段 1: 結晶 v2 の類 = 見えだけ（当たり無し）・群れと影は元の類と同じ・材の表の値も元の類（色の元）
    for c2_, v2_ in (crys2.get("classes") or {}).items():
        if c2_ in classes:
            src2 = v2_["src"]
            m2_ = mats.get(src2, {})
            classes[c2_].update({"base": m2_.get("base"), "rough": m2_.get("rough"), "metal": m2_.get("metal"), "emis": m2_.get("emis"), "ek": m2_.get("ek"),
                                 "collide": False, "walk": False, "nanite": False, "shadow": True, "tag": GROUPS.get(src2, "CC_KIT_BOARD"), "crystal2_of": src2,
                                 "crystal2_cid": int(v2_.get("cid", 0)), "render": True})
            if src2 in classes and v2_.get("cid", 0) >= 2:
                classes[src2]["crystal2_src"] = True      # 標の元の類 = 結晶 v2 を出す間は見えを隠す（当たりは残る）
    if "S9_CRYS2" in classes:
        # 🔴 β F3: 途切れ目の上の結晶 = 群生の v2 と同じ見え（色の番号 0）・影は群生と同じ規則（CCK_CRYS2_CLUSTER）・ビット 2^27 のときだけ（18 が CCK_PXA + CCK_SLOTBIT を焼く・C++ ShowKitActor）
        classes["S9_CRYS2"].update({"slot_on": "s9_halo", "crys2_cluster": True, "crystal2_cid": 0})
    # 🔴 C-4H 段 7: サブ拠点の結晶の樹（SUBTREE_<中州>_T<段>）= 結晶 v2 の材（色の番号 5 = コアの状態の色の作り）・見えだけ（当たり無し）・影を落とす・
    #    群れ = CC_KIT_BOARD（前の光の環と同じ = xgear.CCKitParts のコア 4 / 結晶 1 の切り分けの計測〔lc0 の perf〕に混ぜない。樹の出し入れは xgear.CCSubTree）/
    #    襟（ISL_<中州>_MARK_T<段>）= 前の光の環（ISL_<中州>_MARK）と同じ材の値・見えだけ・影なし。どちらも subtree_tier = 段（18 が CCK_SUBTREE_<段> を焼く）。
    #    前の光の環は類の表を変えない（18 が subtree.tier0 を読んで CCK_SUBTREE_0 を焼く = 樹を出さないときだけ出す）
    subtree_js = None
    st_ = crys2.get("subtree") or {}
    if st_.get("classes"):
        m_core = mats.get("CORE", {})
        for c_, v_ in st_["classes"].items():
            if c_ not in classes:
                continue
            if c_.startswith("SUBTREE_"):
                classes[c_].update({"base": m_core.get("base"), "rough": m_core.get("rough"), "metal": m_core.get("metal"), "emis": m_core.get("emis"), "ek": m_core.get("ek"),
                                    "collide": False, "walk": False, "nanite": False, "shadow": True, "tag": "CC_KIT_BOARD",
                                    "crystal2_of": "SUBTREE", "crystal2_cid": int(st_.get("cid", 5)), "render": True, "subtree_tier": int(v_["tier"]), "subtree_isle": v_["isle"]})
            else:
                old_ = classes.get("ISL_%s_MARK" % v_["isle"]) or {}
                classes[c_].update({k_: old_.get(k_) for k_ in ("base", "rough", "metal", "emis", "ek", "tag")})
                classes[c_].update({"collide": False, "walk": False, "shadow": False, "subtree_tier": int(v_["tier"]), "subtree_isle": v_["isle"]})
        subtree_js = {k_: st_.get(k_) for k_ in ("tiers", "default", "clear_m", "cid", "seed", "phase_deg", "isles", "tier0", "rows", "mirror_dev_m")}
        subtree_js["classes"] = {c_: {k_: v_.get(k_) for k_ in ("isle", "tier", "H", "crystals", "tris", "apex_z", "crown_r", "band", "z_top") if k_ in v_}
                                 for c_, v_ in st_["classes"].items()}
        print("[CC-KIT] 🔴 C-4H 段 7: サブ拠点の結晶の樹 %d 類・襟 %d 類（段 %s・既定の推し T%d）・前の光の環 %s = CCK_SUBTREE_0" % (
            sum(1 for c_ in st_["classes"] if c_.startswith("SUBTREE_")), sum(1 for c_ in st_["classes"] if not c_.startswith("SUBTREE_")),
            "/".join("T%s %sm" % kv for kv in sorted(st_["tiers"].items())), int(st_.get("default", 0)), ",".join(st_.get("tier0") or [])))
    if ridge1f and "RIDGE1F" in classes and "RIDGE1" in classes:
        classes["RIDGE1F"].update({k_: classes["RIDGE1"][k_] for k_ in ("base", "rough", "metal", "emis", "ek", "collide", "walk", "nanite", "shadow", "tag")})
        classes["RIDGE1F"]["ridge_far_of"] = "RIDGE1"
    if pier_rest and "PIER" in classes:
        # 🔴 C-4H: 類 PIER = 種類 s4_cpier のビットが切のときだけ出す（18 が CCK_PX + CCK_SLOTBIT のタグを焼く・網と材は前のまま）。
        #    残りの写し = 資産のときだけ出す手続きの形（PXA）= 材・群れ・影は元の類 PIER と同じ
        classes["PIER"]["px_swap"] = "s4_cpier"
        if PIER_REST in classes:
            classes[PIER_REST].update({k_: classes["PIER"][k_] for k_ in ("base", "rough", "metal", "emis", "ek", "collide", "walk", "nanite", "shadow", "tag")})
            classes[PIER_REST].update({"mat_cls": "PIER", "px": "PXA", "slot_kind": "s4_cpier", "pier_rest_of": "PIER"})
    if s5rest:
        # 🔴 C-4H 段 4: 仮の形の類 PH_SOLID（軸の塔 + レリックの台座）・PH_STONE（腕・重り・吊りの鎖・小屋・受けの塔・受け台）= 種類 s5_* のビットが切のときだけ出す
        #    （18 が CCK_PX + CCK_SLOTBIT のタグを焼く・網と材と当たりは前のまま = 隠れても当たる）。残りの写し = 資産のときだけ出す手続きの形（PXA・当たり無し）
        for c_, (src_, kind_) in (("PXA_S5_TOWER_PH_SOLID", ("PH_SOLID", "s5_tower")), ("PXA_S5_STONE_PH_STONE", ("PH_STONE", "s5_stone")), ("PXA_S5_STONE_PIER", ("PIER", "s5_stone"))):
            if c_ in classes and src_ in classes:
                classes[c_].update({k_: classes[src_][k_] for k_ in ("base", "rough", "metal", "emis", "ek", "nanite", "shadow", "tag")})
                classes[c_].update({"collide": False, "walk": False, "mat_cls": src_, "px": "PXA", "slot_kind": kind_, "s5_rest_of": src_})
        for src_, kind_ in (("PH_SOLID", "s5_tower"), ("PH_STONE", "s5_stone")):
            if src_ in classes:
                classes[src_]["px_swap"] = kind_
    if s6res:
        # 🔴 C-4H 段 6: 類 BR_*_LEAF(V) = s6_leaf のビットが切のときだけ出す（当たりは前のまま）/ PH_STONE・PXA_S5_STONE_PH_STONE = s6_support が入なら隠す（CCK_PXOFF）/
        #    残りの写し PXA_S6_* = 元の類の材・群れ・影（葉の写しは葉と動く = move・pxof）
        S6.class_flags(classes, s6res, s6rest)
        _S9L.leaf_flags(classes, s9leaf)      # 🔴 段 3: S6 の写しの印を継いでから（PXA_S9_* = 2^26・前の写しは 2^26 が入なら隠す）
    # 🔴 C-2N-E: 見えの仮の形の元の類に本体が無い類（GUNMETAL・縁の岩を全部 PX へ出した ROCK）= 材だけ作る
    mat_only = {}
    for c_, v_ in classes.items():
        if v_.get("px"):
            s_ = v_["mat_cls"]
            if s_ not in classes and s_ not in mat_only:
                m_ = mats.get(s_, {})
                mat_only[s_] = {"base": m_.get("base"), "rough": m_.get("rough"), "metal": m_.get("metal"), "emis": m_.get("emis"), "ek": m_.get("ek"),
                                "mist": bool(m_.get("mist"))}     # 🔴 C-2N-F: 霧の面（MIST）= 18 が雲の材（半透明・無灯火）を作る印
    # ---- 🔴 C-2N-D: 置く物 → 資産のインスタンス（cc_slots）
    A = CS.assets(moss=mats.get("MOSS"))
    inst, srep = CS.resolve(getattr(B, "slots", []) or [], A, meta=getattr(B, "rim_meta", None))
    for ln in CS.report_lines(srep):
        print(ln)
    # 🔴 不具合の直し（C-207・CFG なし）
    #   ① 縁の外の岩（rim_rock の遠い段 = 半径 430〜930m）が台地（MESAS = 半径 520〜1420m）の中に立ち、台地の斜面から四角く突き出ていた（框 xrc）→ 台地の足跡 × 1.15 + 岩の差し渡しの半分の内の岩を置かない
    #   ② ハローの梁の区画の間に縦のすき間（框 xhp）→ 梁を長さ方向に 3.5% 長くして突き合わせを重ねる
    import sys as _sys
    _sys.path.insert(0, os.path.join(REPO, "tools", "c2n", "designer"))
    import design_default as _DD
    mesas_ = [(sx_ * _DD.th(dist_, az_)[0], sy_ * _DD.th(dist_, az_)[1], rad_) for (az_, dist_, _zt, rad_, _ns, _nf) in _DD.MESAS for sx_ in (1, -1) for sy_ in (1, -1)]
    n_in_mesa = 0
    n_rail_cut = 0
    keep_ = []
    for i_ in inst:
        if i_["kind"] == "rim_rock" and any(math.hypot(i_["x"] - mx_, i_["y"] - my_) < 1.15 * mr_ + 0.5 * max(float(i_["sx"]) * A[i_["key"]]["L"], float(i_["sy"]) * A[i_["key"]]["T"]) for mx_, my_, mr_ in mesas_):
            n_in_mesa += 1
            continue
        if i_["kind"] == "beam":
            i_ = dict(i_, sx=float(i_["sx"]) * 1.035)
        if i_["kind"] == "rail" and any(abs(((math.degrees(math.atan2(i_["y"], i_["x"])) - float(b_.get("ang", 999.0)) + 180.0) % 360.0) - 180.0) <= 4.0
                                         for b_ in (getattr(B, "bridges", None) or [])):
            n_rail_cut += 1                                # 🔴 C-2P: 葉の下の欄干の飾り（方位 ± 4°）= 置かない
            continue
        keep_.append(i_)
    inst = keep_
    if n_rail_cut:
        print("[CC-FIX] 🔴 C-2P: 可動橋の葉の下の水道橋の欄干の飾り %d 個を置かない（葉の下面とのすき間 0.24 → 1.7m）" % n_rail_cut)
    print("[CC-FIX] 台地の中に立つ縁の岩 %d 個を置かない（台地 %d）・ハローの梁 %d 本を長さ × 1.035（区画の間のすき間）" % (n_in_mesa, len(mesas_), sum(1 for i_ in inst if i_["kind"] == "beam")))
    # 🔴 L-B 段 2: 置かれた資産を当たりの箱へ組む（腰壁・胸壁・遮蔽・ハローの橋脚・結晶の母岩）。置いた後の盤面の座標で物差し（±10cm）を測り直し、外れたら建てない
    import cc_stage2 as S2
    assert getattr(B, "fence_waist", None), "🔴 腰壁の箱の一覧が無い（add_fence_visuals の後で呼ぶ）"
    for k_, v_ in S2.KINDS.items():
        assert CS.KINDS[k_][0] == v_[0] and CS.KINDS[k_][1] == v_[1], "🔴 cc_slots.KINDS と cc_stage2.KINDS の %s が食い違う" % k_
    s2 = S2.build(B, getattr(B.M.get("CRYSTAL"), "RECC", None))
    s2_missing = sorted({i["key"] for i in s2["instances"] if A.get(i["key"], {}).get("missing") or i["key"] not in A})
    if s2_missing:
        raise SystemExit("🔴 L-B 段 2: 置く資産が無い（%s）" % ", ".join(s2_missing))
    s2_ruler, s2_rows = S2.verify(s2)
    s2["lines"] += s2_ruler
    for ln in s2["lines"]:
        print(ln)
    if s2["report"].get("cpier_bad"):
        raise SystemExit("🔴 C-4H: 道の橋脚の資産が決まりの外（浮き・刺さり・床の縁の外・長さの倍率 = 上の [S4-CPIER] の行）= 建てない")
    if s2["report"].get("stretch_bad") or any(not r_[6] for r_ in s2_rows):
        raise SystemExit("🔴 L-B 段 2: 触れる部品が物差し（ずれ ±10cm・引き伸ばしの幅）の外（上の行）= 建てない")
    inst = inst + s2["instances"]
    if s5res:
        # 🔴 C-4H 段 4: 可動橋の部品（cc_stage5）。◎ 軸の塔は置いた後の頂点で物差しを測り直す（機体の帯 ±10cm）= 外れたら建てない
        s5_lines, _r5a, _r5b, s5_bad = S5.verify(s5res)
        for ln in s5res["lines"] + s5_lines:
            print(ln)
        if s5_bad:
            raise SystemExit("🔴 C-4H 段 4: 軸の塔の資産が物差し（機体の帯 ±10cm）の外（上の [S5-RULER] の行）= 建てない")
        s5_missing = sorted({i["key"] for i in s5res["instances"] if A.get(i["key"], {}).get("missing") or i["key"] not in A})
        if s5_missing:
            raise SystemExit("🔴 C-4H 段 4: 置く資産の conform が無い（%s）= tools/cc_kit_intake.py を先に" % ", ".join(s5_missing))
        inst = inst + s5res["instances"]
    if s6res:
        # 🔴 C-4H 段 6: ◎ E11 は置いた後の頂点で物差しを測り直す（葉の傾いた枠）・E16 は結晶の当たりとコアの網に触れない = 外れたら建てない
        s6_lines, s6_bad = S6.verify(B, s6res)
        for ln in s6res["lines"] + s6_lines:
            print(ln)
        if s6_bad:
            raise SystemExit("🔴 C-4H 段 6: 受け・葉の部品が検算の外（上の [S6-RULER]・[S6-E16] の行）= 建てない")
        s6_missing = sorted({i["key"] for i in s6res["instances"] if A.get(i["key"], {}).get("missing") or i["key"] not in A})
        if s6_missing:
            raise SystemExit("🔴 C-4H 段 6: 置く資産の conform が無い（%s）= tools/cc_kit_intake.py を先に" % ", ".join(s6_missing))
        inst = inst + s6res["instances"]
    # 🔴 β（Ric 2026-11-22〜23・docs/78 §5o-6）: 渓谷（cc_stage7）= 設計の B.canyon が在るときだけ
    import cc_stage7 as S7
    s7res = S7.build(B, A)
    if s7res:
        for ln in s7res["lines"]:
            print(ln)
        inst = inst + s7res["instances"]
    # 🔴 β F3（Ric 2026-11-26）: 置かれた部品の組んだ下書き（cc_stage9 = ハローの支柱と繋ぎ・梁と繋ぎの当たりの箱・閂 E13・襟 E14・台座 E2）= 🔴 既定は切。
    #    前の柱と台座の見えには「新しいビットが入なら隠す」印（CCK_PXOFF）を足す（当たりは前のまま）
    import cc_stage9 as S9
    s9res = S9.build(B, A, inst)
    for ln in s9res["lines"]:
        print(ln)
    n9i, n9c = S9.mark_hide(inst, classes)
    print("[S9] 前の柱・台座の見えに「新しいビットが入なら隠す」印: インスタンス %d（%s）・類 %d" % (n9i, "・".join(S9.HIDE_KINDS), n9c))
    inst = inst + s9res["instances"] + s9leaf["instances"]
    if srep.get("missing"):
        raise SystemExit("🔴 C-2N-D: 置く物の資産が無い（%s）= 黙って仮の形のまま建てない（docs/13 §16.5）" % ", ".join(sorted(set(srep["missing"]))))
    kinds_used = sorted({i["kind"] for i in inst} | {v["slot_kind"] for v in classes.values() if v.get("slot_kind")})
    amats = {}
    for key in sorted({i["key"] for i in inst}):
        kind = next(i["kind"] for i in inst if i["key"] == key)
        src = CS.KINDS[kind][1]
        t = mats.get(src, {})
        amats[key] = {"cls": src, "base": t.get("base"), "rough": t.get("rough"), "metal": t.get("metal"), "tex_mean": A[key].get("tex_mean")}
        if s5res and key in S5.TB_TEX_AS_IS and A[key].get("tex_mean"):
            amats[key]["base"] = list(A[key]["tex_mean"])      # 🔴 C-4H 段 4: 資産のテクスチャの色のまま（cc_stage5.TB_TEX_AS_IS・既定 = 無し）
        elif kind in ("s4_cpier", "s5_tower", "s5_stone", "s6_support", "s6_leaf", "s6_fit", "s9_halo", "s9_bridge", "s9_plinth") and A[key].get("tex_mean") and t.get("base"):
            # 🔴 C-4H: 材の色は「テクスチャの平均 → 表の色」の軸ごとの倍率で合わせる。色の偏った暗いテクスチャ（M01 の平均 0.14, 0.08, 0.28 = 倍率の最大 ÷ 最小 2.90・M02 2.18）は、
            #    その倍率が無彩色の所（目地）を緑へ振る = L-C 段 C の CC_MESA_04（2.22）で「濃い青の帯」が出たのと同じ型。倍率の最大 ÷ 最小が CPIER_HUE_RATIO を越える橋脚だけ、
            #    近い台地と同じ枝（表の色相 × テクスチャの輝度・輝度の振れはそのまま = contrast 1.0）にする。N01（1.20）・N02（1.12）はほかの構造物と同じ軸ごとの倍率のまま
            mul_ = [float(t["base"][q_]) / max(1e-4, float(A[key]["tex_mean"][q_])) for q_ in range(3)]
            if max(mul_) / min(mul_) > S2.CPIER_HUE_RATIO:
                amats[key]["far"] = {"contrast": 1.0}
        if key == S9.KEY_LANTERN:
            # 🔴 段 2（docs/80 §13.21）: ランタン = テクスチャの色のまま（類の色へ寄せない）+ 珠だけを光らせる切り出し（18 の make_asset_mat の lamp）
            amats[key].pop("far", None)
            if A[key].get("tex_mean"):
                amats[key]["base"] = list(A[key]["tex_mean"])
            amats[key]["lamp"] = dict(S9.LAMP)
        if kind == "s7_canyon":
            amats[key]["far"] = {"contrast": 0.85, "root": True}      # 🔴 β: 渓谷 = 近い台地と同じ枝（表の色相 × テクスチャの輝度）・地層の明暗は残す（谷と読ませる）・根元は雲へ溶かす
        if kind in ("s3_mesa", "s4_mesa"):
            amats[key]["far"] = {"contrast": S2.MESA_TEX_CONTRAST, "root": True}      # 🔴 L-C 段 C: 近い台地の資産 = 表の色相 × テクスチャの輝度・輝度の振れを縮める（18 の make_asset_mat）
        if kind == "rim_rock":
            mo = mats.get("MOSS", {})
            amats[key]["moss"] = {k_: mo.get(k_) for k_ in ("base", "sat", "val", "t0", "t1")}
            amats[key]["stone_mean"] = A[key].get("stone_mean")
            amats[key]["moss_cov"] = A[key].get("moss_cov")
    n_by = {}
    for i in inst:
        n_by[i["kind"]] = n_by.get(i["kind"], 0) + 1
    print("[CC-SLOT] 置く物 %d（%s）→ 資産のインスタンス %d ｜ 見えの仮の形 %d 類（PX %d・PXA %d）｜ 見えを隠す当たりの類 %s"
          % (len(getattr(B, "slots", []) or []), "・".join("%s %d" % kv for kv in sorted(n_by.items())), len(inst),
             sum(1 for v in classes.values() if v.get("px")), sum(1 for v in classes.values() if v.get("px") == "PX"),
             sum(1 for v in classes.values() if v.get("px") == "PXA"), ",".join(sorted(c for c, v in classes.items() if v.get("render") is False)) or "なし"))
    bad, okk = solid_overlaps(B)
    print("[CC-KIT] 走れる面の上の当たり: 意図した物 %d 個（遮蔽・コア・尖塔）・🔴 意図しない物 %d 個%s"
          % (len(okk), len(bad), ("（" + "・".join("%s %d セル" % b_ for b_ in bad[:12]) + "）") if bad else " ✅"))
    lay = {}
    for ln in io.open(layout_path, encoding="utf-8"):
        f = [x.strip() for x in ln.split("|")]
        if f and f[0] == "param" and len(f) > 2:
            lay[f[1]] = f[2]
    spawn_a = [s for s in B.spawns if s["team"] == "A"][0]
    js = {"_note": "生成物。手で直さない。真実源 = %s（tools/c2n/kit/export_ue.py --build）" % os.path.relpath(design_path, REPO).replace(os.sep, "/"),
          "input_digest": dg, "name": name, "level": lay["level"], "builder": "kit", "gen_dir": gen_dir, "marker": man["marker"],
          "classes": classes, "walk_classes": walk_cls, "fences": fz, "fence_loops": n_loop,
          "spawn_a": {"x": spawn_a["x"], "y": spawn_a["y"], "yaw": spawn_a["yaw"], "z": B.floor_z(spawn_a["x"], spawn_a["y"])},
          "look": {k: v for k, v in (B.look or {}).items() if k != "mats"}, "core": getattr(B, "core", None),
          "states": getattr(B, "states", {}),
          "zone_r": getattr(B, "zone_r", 20.0), "zone_r_in": getattr(B, "zone_r_in", None),
          "solids_on_walk_bad": [{"name": n_, "cells": c_} for n_, c_ in bad],
          # 🔴 C-2N-D: 置く物（資産のインスタンス）= 盤面の座標 m・向き = 東から反時計回り°（UE の yaw = −向き）・各軸の倍率（資産の L → UE X・T → Y・H → Z）
          "slot_kinds": {k: {"bit": CS.KINDS[k][0], "cls": CS.KINDS[k][1], "default": bool(CS.KINDS[k][2]), "tag": GROUPS.get(CS.KINDS[k][1], "CC_KIT_BOARD")} for k in kinds_used},
          "default_mask": CS.default_mask(),
          "mat_only": mat_only,
          "fence_counts": fence_counts,
          # 🔴 C-2N-F: 腰壁の当たり（外環の柵・壁の形に一致する箱）= 18 が別の箱として置く（既定は当たり無効・C++ がビット 512 で切り替える）/ 霧の面の値（18 の雲の材）
          "fence_waist": getattr(B, "fence_waist", []), "fence_waist_dz_max": round(getattr(B, "fence_waist_dz_max", 0.0), 3),
          # 🔴 β F3: ハローの梁と繋ぎの当たりの箱（18 が置く・既定は当たり無効 = C++ が xgear.CCKitAsset の 2^27 で有効にする）/ 組んだ下書きの記録
          "halo_col": [{k_: (round(v_, 5) if isinstance(v_, float) else v_) for k_, v_ in c_.items()} for c_ in s9res["halo_col"]],
          "halo_col_bit": S9.BIT_HALO,
          "lantern_lights": [{k_: (round(v_, 4) if isinstance(v_, float) else v_) for k_, v_ in c_.items()} for c_ in s9res.get("lantern_lights") or []],
          "s9": {"lines": s9res["lines"], "report": s9res["report"]},
          "mist": getattr(B, "mist", None),
          "instances": [{k_: (round(v_, 5) if isinstance(v_, float) else v_) for k_, v_ in i.items()} for i in inst],
          "assets": {k: {kk: vv for kk, vv in a.items() if kk in ("group", "file", "L", "T", "H", "tris", "sha")} for k, a in A.items()},
          "asset_mats": amats, "slot_report": srep,
          "lb2": dict(s2["lb2"], lines=s2["lines"], counts={k_: sum(1 for i in s2["instances"] if i["kind"] == k_) for k_ in S2.KINDS}),
          # 🔴 L-B 段 1: 結晶 v2（類・面の表・根の灯の候補・検査の行）
          "crystal2": crys2,
          # 🔴 C-4H 段 7: サブ拠点の結晶の樹（段・帯・鏡映・類）= 記録（18 が tier0 を読む・C++ は類のタグを読む）
          "subtree": subtree_js,
          # 🔴 β: 渓谷（記録・18 がタグ CCK_CANYON を焼く種類）
          "canyon": (s7res or {}).get("report"),
          # 🔴 C-4H 段 4: 可動橋の部品（行・数・残りの写し）= 記録（読む者 = 報告と前後の比べ）
          "tb5": ({"lines": s5res["lines"], "report": s5res["report"], "rest": s5rest, "shelf": S5.TB_SHELF} if s5res else None),
          # 🔴 C-4H 段 6: 受け・葉・金具の部品（行・数・残りの写し・棚）= 記録（読む者 = 報告と前後の比べ）
          "tb6": ({"lines": s6res["lines"], "report": s6res["report"], "rest": s6rest, "shelf": S6.TB6_SHELF} if s6res else None),
          # 🔴 C-2P: 増築（可動橋・レリック・仮の形）= 記録（C++ は配置ファイルの行を読む）
          "ext": {"bridges": getattr(B, "bridges", None) or [], "relics": getattr(B, "relics", None) or [],
                  "placeholders": getattr(B, "placeholders", None) or []}}
    io.open(out_json, "w", encoding="utf-8", newline="\n").write(json.dumps(js, ensure_ascii=False, indent=1) + "\n")
    print("[CC-KIT] 柵の見え（箱は前のまま）: 外環 %d 枚 %.0fm（既定 ON）・ほかの縁 %d 枚 %.0fm（既定 OFF = 見えない当たりのまま）"
          % (fence_counts["n"]["fence_outer"], fence_counts["len"]["fence_outer"], fence_counts["n"]["fence_inner"], fence_counts["len"]["fence_inner"]))
    print("[CC-KIT] 腰壁の当たり（C-2N-F・L5 の比較・外環だけ）: 箱 %d 枚 = 床 −%.1f〜床 +%.1fm ｜ 箱の両端の床の差の最大 %.3fm（箱は水平 = 差の分だけ壁の形からずれる）"
          % (len(getattr(B, "fence_waist", [])), WAIST_BELOW, CP.FENCE_H, getattr(B, "fence_waist_dz_max", 0.0)))
    tris = sum(v["tris"] for v in classes.values())
    print("[CC-KIT] %s: glb %d 類（計 %d 三角形・当たり %d 類・走れる %s）・柵 %d 枚（境界 %d 本）→ %s / %s"
          % (name, len(classes), tris, sum(1 for v in classes.values() if v["collide"]), ",".join(walk_cls), len(fz), n_loop,
             os.path.relpath(out_json, REPO).replace(os.sep, "/"), gen_dir))
    return js


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--design", default="")
    ap.add_argument("--name", default="")
    ap.add_argument("--layout", default="")
    ap.add_argument("--write-layout", action="store_true")
    ap.add_argument("--build", action="store_true")
    ap.add_argument("--if-needed", action="store_true")
    a = ap.parse_args()
    lp_arg = (a.layout if os.path.isabs(a.layout) else os.path.join(REPO, a.layout)) if a.layout else ""
    if a.layout and not a.design:
        lp = lp_arg
        prm = {}
        for ln in io.open(lp, encoding="utf-8"):
            f = [x.strip() for x in ln.split("|")]
            if f and f[0] == "param" and len(f) > 2:
                prm[f[1]] = f[2]
        name = prm["name"]
        design = os.path.join(REPO, prm["design"])
    else:
        name = a.name
        design = a.design if os.path.isabs(a.design) else os.path.join(REPO, a.design)
        lp = lp_arg or os.path.join(REPO, "data", "cc_%s.txt" % name)   # 試しは --layout で data/ の外へ（ready が拾わない）
    design_rel = os.path.relpath(design, REPO).replace(os.sep, "/")
    B = load_design(design)
    if a.write_layout:
        lv = write_layout(B, name, design_rel, lp, spokes=B._spokes)
        print("[CC-KIT] 配置ファイル %s（レベル %s・出撃 %d・場所 %d・経路 %d・周回 %d・框 %d）"
              % (os.path.relpath(lp, REPO).replace(os.sep, "/"), lv, len(B.spawns), len(B.sites),
                 sum(1 for r in B.routes if r["team"] == "A"), len(getattr(B, "loops", [])), len(B.cams)))
    if a.build:
        out_json = os.path.splitext(lp)[0] + ".build.json"
        gen_dir = os.path.join(UE_DIR, "Saved", "XGearGen", "cc_kit", name)
        dg = digest(design, lp)
        if a.if_needed and os.path.exists(out_json):
            try:
                old = json.load(open(out_json, encoding="utf-8"))
                files_ok = all(os.path.exists(os.path.join(old["gen_dir"], v["file"])) for v in old["classes"].values())
                files_ok = files_ok and bool(old.get("crystal2")) and os.path.exists(os.path.join(old["gen_dir"], old["crystal2"]["file"]))   # L-B 段 1: 面の表
                if old.get("input_digest") == dg and files_ok:
                    print("[CC-KIT] SKIP — 設計・道具・配置ファイルの内容ハッシュが生成物の記録と一致し、glb %d 個が揃っている（%s…）"
                          % (len(old["classes"]), dg[:12]))
                    return 0
                print("[CC-KIT] 作り直す — %s" % ("内容ハッシュが違う" if old.get("input_digest") != dg else "glb が欠けている"))
            except Exception as e:  # noqa: BLE001
                print("[CC-KIT] 作り直す — 記録を読めない（%r）" % (e,))
        build(B, name, design, lp, gen_dir, out_json, dg)
    return 0


if __name__ == "__main__":
    sys.exit(main())
