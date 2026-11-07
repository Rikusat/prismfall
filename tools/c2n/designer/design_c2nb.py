# -*- coding: utf-8 -*-
"""C-2N-B §0: 建てる前の設計の更新 = 盤面 C2NB（依頼主の承認 2026-11-07 が前提・変えない）。
   土台 = design_default.make("N2", outer="walk")（N2 のクレーター −6m・口は坂 + N1R の走れる外環）を写して変えた（design_default.py はいじらない）。
   変えた所:
     R15  コア = v3 の山（底の幅 ≈ 高さ・中心が最も高くまわりが低い・裾が広い）。足元 = 闘技場の床（−5.9）。高さ = CORE_H（候補の比べ = c2nb_cand.py）
          制圧エリア = コアの足元（台の縁）の外の環（幅 ZONE_W）。広場の低い遮蔽 8 は制圧エリアの縁 + COVER_OFF へ（C-2N の「回り込むと最後の数 m が開ける」の型）
     型抜きの類 = ARENA（闘技場の床・材は PLAZA と同じ値）/ ZONE（制圧エリアの床の光の線）/ MARK・MARK2（高い所の制圧の印 = コアの上の光の輪・争奪で交互）
     N1R の付けたし = サブ拠点の標を門の道の両脇の 2 本へ（(±128, ±10.5)・門の道の中に立っていた）/ 外環の門 CC_RIM_GATE_01 を門の広場の外の縁へ（仮の形）
     衛星の内側の結晶 2（写しで 8）= 外側へ（射線の届く半径 = 制圧エリアの縁 + 66m が広がった = 規則 ①）
     経路 = 盤面のラスタから引き直す（c2nb_route.py = C-2N と同じ作り）・終点 = 新しい制圧エリアの縁
     框 = C-2N の d1〜d7・d2m・d3m + 外環の 4 点（gw 西の門・ge 東の門・osw 南西 r 215 / 225°・ose 南東 315°）+ 中の 3 点（m1 中環 247°・m2 中継・m3 坂の上）
     CC の連絡の直し（2026-11-07）: 胸壁 = 側面の道が空洞の上を通る区間だけ（parapet_range）/ サブ拠点の遮蔽 = 6m を x ±98（脇 5.0m）/
          東西の坂 = x ±90 → ±47（43m・7.9°）+ ±92〜±90 の平らなつなぎ（C-2N の N2 は円の下に潜り 0.27〜0.33m の段差）/
          描き分けの高さ = 道・中環 0.05・広場と拠点 0.069（坂の両端の継ぎ目 ≤ 1.9cm）/ 走れる面の上の当たり・坂の継ぎ目と勾配を build のたびに検査して印字
     コアの材 = 体を暗く・粗く・発光の赤 0.562（山の形で色相がチームの青へ寄った = c2nb_numbers.md ⑤）。空の光の輪 A は頂 + 10m（白・飾り）
   状態（制圧の印の色）= 環境変数 C2NB_STATE = neutral / blue / red / contested・C2NB_MARK = ring（光の輪 = 既定）/ core（コアの色 = 比べる案）
   検査の行: [C2N-CRYS]（結晶の規則）/ [C2NB-RAMP]（坂の継ぎ目と勾配）/ [C2NB-SOLID]（走れる面の上の当たり）"""
import contextlib
import io
import math
import os
import sys

H_ = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.join(os.path.dirname(H_), "kit")
sys.path.insert(0, KIT)
sys.path.insert(0, H_)
import c2n_kit as K  # noqa: E402
import design_default as D  # noqa: E402
import fix2_cams as FX  # noqa: E402
import c2nb_route as RT  # noqa: E402

G = K.G

# ---------------------------------------------------------------- R15 の値（c2nb_cand.py で 30 / 35 / 40 / 45m を比べて選んだ = c2nb_numbers.md ①）
CORE_H = float(os.environ.get("C2NB_CORE_H", "40"))     # 闘技場の床（−5.9）から山の頂まで
CORE_RATIO = 0.90          # 底の幅 ÷ 高さ（v3 ≈ 0.85・参照動画 ≈ 0.9〜1.1 の間）
ZONE_W = 12.0              # 制圧エリアの環の幅（C-2N = r 7〜20 の 13m に近い値）
COVER_OFF = 10.0           # 広場の低い遮蔽の中心 = 制圧エリアの外の縁 + 10m
RANGE = 66.0               # 射程（射線の届く半径 = 制圧エリアの縁 + 66m = 規則 ① の半径）
PZ, ZP = -6.0, 0.10        # 闘技場（N2）の高さ・描き分けの差
Z_ARENA = PZ + ZP          # 闘技場の床 = −5.9
DAIS_STEP = 0.8            # コアの台の段の高さ（台の縁 = 制圧エリアの内の縁 = 機体の当たり）

BOARD_LABEL = "盤面 B（ハロー・ベイスン）"   # HUD が読む盤面の名前（CC の依頼）
SUB_COV = (-98.0, 6.0)     # サブ拠点の遮蔽 = (中心の x, 長さ)。C-2N = (−95, 10)（CC の連絡 ② = 脇が 3m しか空かない）
# 🔴 走れる面の高さ（描き分けの差）: 道・中環・坂の上端 = 0.05 / 辻の広場・拠点 = 0.069（差 1.9cm = 継ぎ目の段差 ≤ 2cm）。
#    C-2N = 道 0.05・中環 0.06・広場 0.08・拠点 0.12 = 坂の上端と広場の継ぎ目 3cm・拠点の縁 7cm（CC の依頼 = 継ぎ目 ≤ 2cm）
Z_ROAD, Z_PLAZA = 0.05, 0.069
RAMP_EW = (-90.0, -47.0)   # 東西の坂 = x −90 → −47（43m・7.9°）。−92〜−90 は平らなつなぎ（C-2N の −92 → −48 は円の下に潜り 0.23〜0.30m の段差）
RING_A_DZ = float(os.environ.get("C2NB_RING_A_DZ", "10"))   # 空の光の輪 A（白）の高さ = 頂 + この値
SPOKES = D.SPOKES          # 口の向きと幅（export_ue.py の周回 make_loops が読む）

STATE = os.environ.get("C2NB_STATE", "neutral")
MARK_MODE = os.environ.get("C2NB_MARK", "ring")

# ---------------------------------------------------------------- 🔴 材の表（単一の表 = design_default.MATS に C2NB の類を足した物）
TEAM_BLUE, TEAM_RED = list(D.MATS["GLOW_A"]["emis"]), list(D.MATS["GLOW_B"]["emis"])
STATE_COL = {"neutral": list(D.MATS["CORE"]["emis"]), "blue": TEAM_BLUE, "red": TEAM_RED}
STATE_EK = {"neutral": 2.2, "blue": 2.0, "red": 2.6}      # 高い印（光の輪 = 筋）の発光の強さ（道具の単位）。青 2.4 → 2.0 = 2.4 は順光の osw で彩度 24.8・逆光で白飛び 35%（c2nb_numbers.md ④）
ZONE_EK = {"neutral": 2.2, "blue": 2.0, "red": 2.6}       # 床の光の線
MATS = dict(D.MATS)
# 🔴 コア（R15 の山で測り直して直した = c2nb_numbers.md ⑤）: 体を暗く・粗く（空の映り込みを減らす = 框ごとの色相の幅 8° → 6°）、
#    発光の赤を足した（色相をチームの青 268.7° + 40 〜 チームの赤 356.1° − 40 の窓 = 7.4° の真ん中へ）。発光の強さは直し 2 の 1.72 のまま
#    （強めると明るい框ほど色相が赤へ流れ、窓と彩度 25 を割る = 試し t3e）。
#    発光の赤 0.562 = 最後の解像度（1600 × 900・32）で窓の真ん中（960 × 540・16 の試しでは 0.59 が真ん中 = 解像度で色相が約 +1.5° ずれる）
MATS["CORE"] = dict(D.MATS["CORE"], base=[0.02, 0.0, 0.12], rough=0.40, emis=[0.562, 0.19, 1.0])
STATE_COL["neutral"] = list(MATS["CORE"]["emis"])         # 中立の印 = コアの菫（色相の窓の規則が中立に掛かる）
MATS["ARENA"] = dict(D.MATS["PLAZA"])                     # 闘技場の床 = 材の値は PLAZA と同じ（型抜きだけ別の類）
MATS["ZONE"] = {"base": [0.0, 0.0, 0.0], "emis": STATE_COL["neutral"], "ek": ZONE_EK["neutral"], "glow": "strip",
                "words": "capture-zone emissive inlay line (procedural; neutral = core violet, tinted to the capturing team color in engine)"}
MATS["MARK"] = {"base": [0.0, 0.0, 0.0], "emis": STATE_COL["neutral"], "ek": STATE_EK["neutral"], "glow": "strip",
                "words": "capture-state light ring above the core (procedural torus; neutral = core violet, team color when captured, alternating segments when contested)"}
MATS["MARK2"] = dict(MATS["MARK"])
# 試しの描画だけの上書き（環境変数）。決めた値は上の表に書く（表は 1 つ）
for _k, _env in (("CORE", "C2NB_CORE"),):
    for _f in ("base", "emis"):
        if os.environ.get("%s_%s" % (_env, _f.upper())):
            MATS[_k] = dict(MATS[_k], **{_f: [float(v) for v in os.environ["%s_%s" % (_env, _f.upper())].split(",")]})
    if os.environ.get("%s_EK" % _env):
        MATS[_k] = dict(MATS[_k], ek=float(os.environ["%s_EK" % _env]))
    if os.environ.get("%s_ROUGH" % _env):
        MATS[_k] = dict(MATS[_k], rough=float(os.environ["%s_ROUGH" % _env]))


def look_for(state, mark_mode):
    """状態ごとの描く値（材の表の中立の値を状態の色で上書きするだけ = 表は 1 つ）"""
    mats = {k: dict(v) for k, v in MATS.items()}
    if state in ("blue", "red"):
        for c in ("ZONE", "MARK", "MARK2"):
            mats[c]["emis"] = STATE_COL[state]
        mats["ZONE"]["ek"], mats["MARK"]["ek"], mats["MARK2"]["ek"] = ZONE_EK[state], STATE_EK[state], STATE_EK[state]
        if mark_mode == "core":                           # 比べる案: 印をコアの色にする（光の輪は中立のまま）
            for c in ("MARK", "MARK2"):
                mats[c]["emis"], mats[c]["ek"] = STATE_COL["neutral"], STATE_EK["neutral"]
            mats["CORE"]["emis"] = STATE_COL[state]
    elif state == "contested":                             # 争奪 = 光の輪の 8 区画を青 / 赤で交互（床の線は中立）
        mats["MARK"]["emis"], mats["MARK"]["ek"] = STATE_COL["blue"], STATE_EK["blue"]
        mats["MARK2"]["emis"], mats["MARK2"]["ek"] = STATE_COL["red"], STATE_EK["red"]
    look = dict(D.LOOK)
    look["mats"] = {k: {kk: vv for kk, vv in v.items() if kk in ("base", "rough", "metal", "emis", "ek", "cloud")} for k, v in mats.items()}
    return look


LOOK = look_for("neutral", "ring")


# ---------------------------------------------------------------- 形の道具
def core_mountain(B, z0, Hc, ratio, seed=7):
    """R15: v3 の山 = 中心の 1 本が最も高く、外の輪ほど低い（包絡 = 円錐）・外へわずかに傾く（冠のように開かない）。
       1/4 を作って xy で頂点ごと写し、最後に水平だけ縮めて「底の幅 ÷ 高さ = ratio」に合わせる。戻り = 寸法"""
    tmp = G.Mesh("tmp")
    rng = G.Rng(seed)
    apex = Z_ARENA + Hc
    h0 = apex - (z0 - 0.5)
    G.crystal(tmp, 0.0, 0.0, z0 - 0.5, h0, h0 * 0.085, 0.0, 0.0, sides=6, tip=0.30)
    w = ratio * Hc / 2.0
    rings = ((0.18, 6), (0.36, 9), (0.54, 12), (0.72, 16), (0.90, 20))      # (半径の割合, 1 周の本数)
    for k, (f, n) in enumerate(rings):
        nq = max(1, int(round(n / 4.0)))
        for j in range(nq):
            a = math.radians(90.0 * (j + 0.5 + rng.r(-0.3, 0.3)) / nq)
            d = w * f * rng.r(0.92, 1.06)
            hh = h0 * (1.0 - f) * rng.r(0.85, 1.08)
            rad = hh * rng.r(0.10, 0.14)
            tl, yj = rng.r(3.0, 8.0) + 2.0 * k, rng.r(-15.0, 15.0)
            for sx, sy, _ in K._variants("xy"):
                G.crystal(tmp, sx * d * math.cos(a), sy * d * math.sin(a), z0 - 0.5, hh, rad, tl,
                          K._map_ang(math.degrees(a) + yj, sx, sy), sides=6, tip=0.30)
    xs, ys, zs = [p[0] for p in tmp.P], [p[1] for p in tmp.P], [p[2] for p in tmp.P]
    height = max(zs) - Z_ARENA
    width0 = max(max(xs) - min(xs), max(ys) - min(ys))
    s = ratio * height / width0
    dst = B.M["CORE"]
    for t in range(0, len(tmp.I), 3):
        a, b, c = (tmp.P[tmp.I[t + kk]] for kk in range(3))
        dst.tri_flat(*[(p[0] * s, p[1] * s, p[2]) for p in (a, b, c)])
    wx, wy = (max(xs) - min(xs)) * s, (max(ys) - min(ys)) * s
    return {"apex": max(zs), "height": height, "width_x": wx, "width_y": wy, "ratio": max(wx, wy) / height, "half": max(wx, wy) / 2.0,
            "tris": len(tmp.I) // 3, "xy_scale": s}


def torus_seg(B, mat, z, R, r_tube, a0, a1, seg=None, sides=8):
    """円環の一部（管）= 光の輪の区画。a0 → a1 度"""
    m = B.M[mat]
    n = seg or max(4, int(abs(a1 - a0) / 3.0))
    P = []
    for i in range(n + 1):
        u = math.radians(a0 + (a1 - a0) * i / n)
        cu, su = math.cos(u), math.sin(u)
        P.append([((R + r_tube * math.cos(2 * math.pi * j / sides)) * cu, (R + r_tube * math.cos(2 * math.pi * j / sides)) * su,
                   z + r_tube * math.sin(2 * math.pi * j / sides)) for j in range(sides)])
    for i in range(n):
        for j in range(sides):
            j2 = (j + 1) % sides
            m.quad_flat(P[i][j], P[i + 1][j], P[i + 1][j2], P[i][j2])


def parapet_range(B, step=0.02, margin=0.75):
    """🔴 胸壁 = 側面の道の内の縁（R + 7.0〜8.5）の「空洞の上」の区間だけ（CC の検査 2026-11-07: C-2N の 11 区画のうち
       拠点寄りの 00〜02 は中央レーン・拠点の円に、衛星寄りの 08〜10 は中環に掛かっていた = 走れる面の上に 1.8m の壁）。
       角ごとに、胸壁の足元を margin だけ広げた線の上の点が「側面の道のほかの走れる面」に入らないかを見て、入らない最も長い区間を返す。
       戻り = (角 0, 角 1, 区画の数, 区画の長さ, 区間の弧の割合 0〜1 の始まりと終わり)"""
    R0, R1, Rp = D.FR + 7.0, D.FR + 8.5, D.FR + 7.75
    a_lo, a_hi = D.FA0 + (D.FA1 - D.FA0) * 0.08, D.FA0 + (D.FA1 - D.FA0) * 0.92
    n = int(round((a_hi - a_lo) / step))
    good = []
    for k in range(n + 1):
        a = math.radians(a_lo + (a_hi - a_lo) * k / n)
        ok = True
        for t in range(9):
            rr = (R0 - margin) + (R1 - R0 + 2 * margin) * t / 8.0
            if RT.z_at(B, D.FC[0] + rr * math.cos(a), D.FC[1] + rr * math.sin(a), skip=("flank",)) is not None:
                ok = False
                break
        good.append(ok)
    best, cur, st = (0, 0, 0), 0, 0
    for k, g in enumerate(good):
        if g:
            st = k if cur == 0 else st
            cur += 1
            if cur > best[0]:
                best = (cur, st, k)
        else:
            cur = 0
    dm = math.degrees(margin / Rp)
    a0 = a_lo + (a_hi - a_lo) * best[1] / n + dm
    a1 = a_lo + (a_hi - a_lo) * best[2] / n - dm
    L = Rp * math.radians(a1 - a0)
    nseg = max(1, int(round(L / 8.27)))                  # C-2N と同じ区画の間隔（7.8m の箱 + 0.47m の隙間）
    return a0, a1, nseg, L / nseg - 0.47, ((a0 - D.FA0) / (D.FA1 - D.FA0), (a1 - D.FA0) / (D.FA1 - D.FA0))


def ramp_seams(B, step=0.1, fine=0.002):
    """🔴 8 本の口の坂の継ぎ目と勾配（CC の依頼 = 坂の両端は隣の面の高さとぴったり・継ぎ目 ≤ 2cm・勾配 ≤ 8°）。
       口ごとに、坂の幅の中の 5 本の線（中心・± 幅/4・± 幅/2 − 1m）の上で、走れる面の高さ（z_at = 重なりは高い方）を読む:
         継ぎ目 = 坂の上端 / 下端の ±0.3m を 2mm おきに読んだ隣どうしの差の最大（2mm の坂の分 = 0.03cm を含む。境の線の上をちょうど踏まないよう 0.7mm ずらす）
         勾配 = 坂の内側（両端から 0.3m 内）を 0.1m おきに読み、進む向き（坂の軸 = 半径の向き）に 1m 離れた 2 点の差の最大
       戻り = [{ang, w, r_top, r_bot, top, bot, slope, z_top, z_bot, gaps}]（gaps = 走れる面が無かった標本の数）"""
    out = []
    for ang, w in D.SPOKES:
        ew = ang in (0, 180)
        r_top, r_bot = (-RAMP_EW[0], -RAMP_EW[1]) if ew else (92.0, 48.0)
        ux, uy = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        nx_, ny_ = -uy, ux
        offs = (0.0, w / 4.0, -w / 4.0, w / 2.0 - 1.0, -(w / 2.0 - 1.0))
        gaps = [0]

        def z(r, o):
            v = RT.z_at(B, ux * r + nx_ * o, uy * r + ny_ * o)
            if v is None:
                gaps[0] += 1
            return v

        def max_jump(rc, o):
            n = int(round(0.6 / fine))
            zs = [z(rc + 0.3 + 0.0007 - k * fine, o) for k in range(n + 1)]
            return max(abs(zs[k + 1] - zs[k]) for k in range(n) if zs[k] is not None and zs[k + 1] is not None)
        top = max(max_jump(r_top, o) for o in offs)
        bot = max(max_jump(r_bot, o) for o in offs)
        sl = 0.0
        for o in offs:
            n = int(round((r_top - r_bot - 0.6) / step))
            zs = [z(r_top - 0.3 - k * step, o) for k in range(n + 1)]
            k1 = int(round(1.0 / step))
            for k in range(len(zs) - k1):
                if zs[k] is not None and zs[k + k1] is not None:
                    sl = max(sl, math.degrees(math.atan2(abs(zs[k] - zs[k + k1]), 1.0)))
        out.append({"ang": ang, "w": w, "r_top": r_top, "r_bot": r_bot, "top": top, "bot": bot, "slope": sl,
                    "z_top": z(r_top + 0.3, 0.0), "z_bot": z(r_bot - 0.3, 0.0), "gaps": gaps[0]})
    return out


def checks(B, reach):
    """design_default.build_checks の写し（射線の届く半径だけ引数 = 制圧エリアの縁 + 66m）。規則 ①〜③ は同じ"""
    R = B._R
    res = R["res"]
    out = []
    bad = 0

    def walk_at(x, y):
        i, j = int((x - R["x0"]) / res), int((y - R["y0"]) / res)
        return 0 <= i < R["nx"] and 0 <= j < R["ny"] and R["top"][j, i] > -1e8

    for c in B.crys:
        for sx, sy in D._variants("xy")[:c["copies"]]:
            x, y = sx * c["x"], sy * c["y"]
            r = math.hypot(x, y)
            on_struct = c["z"] >= 2.0
            if c["top"] > B.walk_low and r < reach and not on_struct:
                bad += 1
                out.append("🔴 ① %s (%.1f, %.1f) r %.1f・頂 z %.1f = 射線の届く半径 %.1f で走れる面（最も低い所 z %.1f）より上" % (c["kind"], x, y, r, c["top"], reach, B.walk_low))
            if c["z"] < 2.0:
                rr = c["spread"] + 1.0
                hit = any(walk_at(x + rr * math.cos(2 * math.pi * k / 12), y + rr * math.sin(2 * math.pi * k / 12)) for k in range(12)) or walk_at(x, y)
                if hit and c["kind"] == "shade":
                    out.append("  ② 参考: %s (%.1f, %.1f) の足元 + 広がり + 1m の円が走れる面に触れる（直し 1 から受け継いだ位置・動かしていない）" % (c["kind"], x, y))
                elif hit:
                    bad += 1
                    out.append("🔴 ② %s (%.1f, %.1f) の足元が走れる面に重なる" % (c["kind"], x, y))

    def flank_side(x, y):
        for sy in (1, -1):
            for sx, side in ((1, "W"), (-1, "E")):
                rx, ry = sx * x - D.FC[0], sy * y - D.FC[1]
                rr, aa = math.hypot(rx, ry), math.degrees(math.atan2(ry, rx))
                if D.FR - 7 <= rr <= D.FR + 7 and D.FA0 <= aa <= D.FA1:
                    return side
        return None
    hits = {"W": [], "E": []}
    for c in B.crys:
        if c["top"] <= 0.0 or c["kind"] == "shade":
            continue
        for sx, sy in D._variants("xy")[:c["copies"]]:
            x, y = sx * c["x"], sy * c["y"]
            Ls = 1.6 * c["top"]
            n = int(Ls) + 1
            found = None
            for k in range(n + 1):
                px = x + Ls * k / max(n, 1)
                for dy in (-c["spread"], 0.0, c["spread"]):
                    f = flank_side(px, y + dy)
                    if f:
                        found = f
                        break
                if found:
                    break
            if found:
                hits[found].append("%s(%.0f,%.0f)" % (c["kind"], x, y))
    if hits["W"]:
        bad += len(hits["W"])
        out.append("🔴 ③ 西の側面の道（明るい道）に影が落ちる新しい結晶: %s" % ", ".join(hits["W"]))
    out.append("[C2N-CRYS] 結晶の群生 %d 個（写しを含む）・種類別 %s ｜ 射線の届く半径 %.1fm ｜ 規則の違反 %d ｜ 影が側面の道に落ちる 西 %d / 東 %d（東 = 暗い道の仕組みの側）" % (
        sum(c["copies"] for c in B.crys),
        {k: sum(c["copies"] for c in B.crys if c["kind"] == k) for k in sorted(set(c["kind"] for c in B.crys))},
        reach, bad, len(hits["W"]), len(hits["E"])))
    B.check_lines = out
    B.check_bad = bad
    return out


# ---------------------------------------------------------------- 盤面
def make(core_h=None, state=None, mark_mode=None, routes=True, quiet=False):
    core_h = CORE_H if core_h is None else float(core_h)
    state = STATE if state is None else state
    mark_mode = MARK_MODE if mark_mode is None else mark_mode
    th, Z_TER, Z_CLOUD, TH = D.th, D.Z_TER, D.Z_CLOUD, D.TH
    B = K.Board("design_c2nb", "C2NB（N2 のクレーター + N1R の外環・コア = v3 の山 %.0fm）" % core_h)
    B.team_mirror = "y"
    B.crys = []
    B.far_items = []
    zr, zl, zj, zp, zb = Z_ROAD, Z_ROAD, Z_PLAZA, ZP, Z_PLAZA
    B.walk_low = min(Z_ARENA, zr) - 0.05

    # ---------------- R15 コアの寸法（先に決める = 制圧エリアと遮蔽の半径がここから決まる）
    z0 = Z_ARENA + DAIS_STEP
    cm = core_mountain(B, z0, core_h, CORE_RATIO)
    r_in = round(cm["half"] + 0.5, 2)                     # 台の縁 = コアの足元 = 制圧エリアの内の縁（結晶は台の内に収まる）
    r_out = r_in + ZONE_W
    r_cov = r_out + COVER_OFF
    reach = r_out + RANGE
    B.facts = ("青の拠点 = 南（手前・6 時）・赤の拠点 = 北（奥・0 時）・太陽 = 西（9 時・仰角 32°）・コア広場は 6m 沈んだ闘技場（8 本の口が坂）・"
               "コア = 裾の広い結晶の山（高さ %.0fm・底の幅 %.0fm）・制圧エリア = 山の足元の外の環 r %.1f〜%.1f・外環（r 209〜221）も走れる・"
               "道は空洞の上の土手道・高さ 8m の壁は無い（縁は低い柵）" % (cm["height"], 2 * cm["half"], r_in, r_out))

    # ---------------- 台地・段丘・雲海（見えだけ）
    B.deck_disc("plateau", 0, 0, 226, z=Z_TER - 0.5, depth=-Z_CLOUD + Z_TER + 0.5 + 2, mat="CLIFF", walk=False)
    B.deck_disc("terrace", 0, 0, 223, z=Z_TER, depth=0.4, mat="GRASS", walk=False)
    B.cloud(Z_CLOUD, 14000.0)

    # ---------------- 走れる面（N2 + N1R）。🔴 闘技場の床 = ARENA（上面）+ 崖の側面（CLIFF）= 型抜きは床だけ。コアの足元（台）は走れない = 環
    B.deck_ring("plaza", 0, 0, r_in, 50, 0, 360, z=Z_ARENA, thick=0.4, mat="ARENA")
    B.deck_disc("arena_skirt", 0, 0, 49.9, z=Z_ARENA - 0.4, depth=(Z_ARENA - 0.4) - Z_TER, mat="CLIFF", walk=False)
    B.deck_line("lane_c", 0, -176, 0, -92, 24, z0=zr, thick=TH, mat="ROAD", sym="y")
    B.piers(0, -176, 0, -92, -TH, Z_TER, 16, 22, 2.5, mat="PIER", sym="y")
    B.deck_line("ramp_c", 0, -92, 0, -48, 24, z0=zr, z1=Z_ARENA, thick=TH, mat="ROAD", sym="y")
    B.deck_ring("ring_mid", 0, 0, 101, 115, 0, 360, z=zl, thick=TH, mat="ROAD")
    D.arc_piers(B, "ring_pier", 0, 0, 108, 0, 360, 18, 12, 2.5, -TH, Z_TER)
    B.deck_disc("relay", 0, -108, 16, z=zj, depth=zj - Z_TER, mat="PLAZA", sym="y")
    B.deck_disc("sub", -108, 0, 18, z=zj, depth=zj - Z_TER, mat="PLAZA", sym="x")
    sx_, sy_ = th(108, 235)
    B.deck_disc("sat", sx_, sy_, 16, z=zj, depth=zj - Z_TER, mat="PLAZA", sym="xy")
    a, b, c = th(48, 235), th(92, 235), th(110, 235)
    B.deck_line("spoke_d_flat", b[0], b[1], c[0], c[1], 14, z0=zr, thick=TH, mat="ROAD", sym="xy")
    B.deck_line("ramp_d", b[0], b[1], a[0], a[1], 14, z0=zr, z1=Z_ARENA, thick=TH, mat="ROAD", sym="xy")
    # 🔴 東西の口: C-2N の N2 は坂を x −92 から下ろし、サブ拠点の円（x −90 まで）の下に 2m 潜らせていた = 円の縁に 0.23〜0.30m の段差
    #    （経路を 1m おきに読むと勾配 13.1° の 1 区間）。→ −92〜−90 は平らなつなぎ（隙間を埋める役は残す）・坂は −90 から −48（42m・8.06°）
    B.deck_line("ramp_ew_top", -92, 0, RAMP_EW[0], 0, 16, z0=zr, thick=TH, mat="ROAD", sym="x")
    B.deck_line("ramp_ew", RAMP_EW[0], 0, RAMP_EW[1], 0, 16, z0=zr, z1=Z_ARENA, thick=TH, mat="ROAD", sym="x")
    B.deck_disc("baseA", 0, -196, 26, z=zb, depth=zb - Z_TER, mat="BASE_A")
    B.deck_disc("baseB", 0, 196, 26, z=zb, depth=zb - Z_TER, mat="BASE_B")
    B.deck_ring("flank", D.FC[0], D.FC[1], D.FR - 7, D.FR + 7, D.FA0, D.FA1, z=zr, thick=TH, mat="ROAD", sym="xy")
    D.arc_piers(B, "flank_pier", D.FC[0], D.FC[1], D.FR, D.FA0 + 2, D.FA1 - 2, 16, 12, 2.5, -TH, Z_TER, sym="xy")
    # N1R: 外環（r 209〜221）+ 東西の門の広場 r 18 + サブ拠点 → 門の道（幅 12）= design_default.make(outer="walk") と同じ値
    B.deck_ring("outer_ring", 0, 0, 209, 221, 0, 360, z=zr, thick=2.0, mat="ROAD")
    n_outer_arch = max(1, int((215.0 * 2 * math.pi) // 16))
    D.arc_piers(B, "outer_pier", 0, 0, 215, 0, 360, 16, 10, 3, zr - 2.0, Z_TER - 0.5)
    B.deck_disc("gate", -215, 0, 18, z=zj, depth=zj - Z_TER, mat="PLAZA", sym="x")
    B.deck_line("gate_road", -200, 0, -120, 0, 12, z0=zr, thick=TH, mat="ROAD", sym="x")
    B.piers(-200, 0, -120, 0, -TH, Z_TER, 16, 10, 2.5, mat="PIER", sym="x")
    B.glow_arc(0, 0, 209.6, 0, 360, zr, w=0.25, mat="GLOW_W")
    B.glow_arc(0, 0, 220.4, 0, 360, zr, w=0.25, mat="GLOW_W")

    # ---------------- 遮蔽（高さ 1.8m）と胸壁。広場の遮蔽 8 = 制圧エリアの縁 + 10m（口の軸の上 = 坂から制圧エリアへの直線の見通しを切る）
    for ang, sym in ((270, "y"), (180, "x"), (235, "xy")):
        x, y = th(r_cov, ang)
        B.box("plaza_cov", x, y, 10, 2, 1.8, ang + 90, Z_ARENA, "COVER", sym=sym)
    B.box("lane_cov1", 0, -146, 10, 2, 1.8, 0, zr, "COVER", sym="y")
    z_cov2 = zr + (Z_ARENA - zr) * (92 - 78) / 44.0
    B.box("lane_cov2", 0, -78, 10, 2, 1.8, 0, z_cov2, "COVER", sym="y")
    # 🔴 サブ拠点の遮蔽（CC の連絡 ②）: C-2N = 長さ 10m を x −95（東西の口の坂の付け根の 3m 手前）= 遮蔽の端（|y| 5）と坂の口の縁（|y| 8）の間 3.0m（船幅 2m）。
    #    → 長さ 6m（CC_COVER_LOW_06）を x −98 へ = 横の隙間 5.0m・遮蔽の東の面から坂の口まで 5m（c2nb_numbers.md ②b）
    B.box("sub_cov", SUB_COV[0], 0, SUB_COV[1], 2, 1.8, 90, zj, "COVER", sym="x")
    fa = D.FA_SAT + (D.FA_BASE - D.FA_SAT) * 0.35
    fx, fy = D.arcpt(D.FR - 3.5, fa)
    B.box("flank_cov", fx, fy, 6, 2, 1.8, fa, zr, "COVER", sym="xy")
    # 🔴 胸壁（CC の連絡 ①）= 空洞の上の区間だけ（parapet_range）
    pa0, pa1, n_par, L_par, par_frac = parapet_range(B)
    B.arc_boxes("parapet", D.FC[0], D.FC[1], D.FR + 7.75, pa0, pa1, n_par, L_par, 1.5, 1.8, z=zr, mat="WALL", sym="xy")

    # ---------------- R15 コアの台（段 2 つ）と、コアの当たり（台の縁 = 機体と弾を止める）
    B.deck_disc("core_dais", 0, 0, r_in, z=Z_ARENA + DAIS_STEP, depth=DAIS_STEP + 0.4, mat="CRADLE", walk=False)
    B.deck_disc("core_dais2", 0, 0, round(0.72 * r_in, 2), z=Z_ARENA + 2 * DAIS_STEP, depth=DAIS_STEP, mat="CRADLE", walk=False)
    B.solids.append({"name": "core", "pts": [(r_in * math.cos(2 * math.pi * k / 24), r_in * math.sin(2 * math.pi * k / 24)) for k in range(24)],
                     "z0": Z_ARENA, "z1": cm["apex"], "core": True})
    B.core = {"x": 0.0, "y": 0.0, "z": Z_ARENA, "h": cm["apex"] - Z_ARENA}
    # 🔴 RELIC_01 は描かない: 山の形には冠の空洞が無い（R5 = Ric の裁定。c2nb_numbers.md / order_c2nb.md に書いた）

    # ---------------- 空の光の輪 2: A = 頂のすぐ上（白 = GLOW_W）/ B = 高い所の制圧の印（MARK・MARK2 = 8 区画を交互・状態で色が変わる）
    # 輪 A は頂 + 10m（試し 1 = 頂 + 5m では遠い框で輪 A の白いにじみがコアの頂に重なり、コアの色相を青へ・まわりとの差を小さくした）
    ringA = (cm["apex"] + RING_A_DZ, 24.0, 0.7)
    ringB = (cm["apex"] + 16.0, 38.0, 1.2)
    B.torus(0, 0, ringA[0], ringA[1], ringA[2], mat="GLOW_W")
    for k in range(8):
        torus_seg(B, "MARK" if k % 2 == 0 else "MARK2", ringB[0], ringB[1], ringB[2], 45.0 * k, 45.0 * (k + 1))

    # ---------------- ハローの水道橋（8 弧）と口の柱 16（C-2N のまま）
    for k, (a0, a1) in enumerate(D.HALO_ARCS):
        B.deck_ring("halo_%d" % k, 0, 0, 75, 81, a0, a1, z=12.0, thick=2.0, mat="BRIDGE", walk=False)
        B.glow_arc(0, 0, 78, a0, a1, 12.0, w=1.2, mat="GLOW_W")
        D.arc_piers(B, "halo_pier", 0, 0, 78, a0, a1, 14, 3, 3, 10.0, Z_TER)
    pylons_sw = []
    for ang, w in D.SPOKES:
        half = math.degrees((w / 2 + 3) / 78.0)
        for sg in (-1, 1):
            x, y = th(78, ang + sg * (half + 1.2))
            B.pillar("pylon", x, y, 2.0, 14 - Z_TER, z=Z_TER, sides=4, tip=0.12, mat="TRIM", mirror=False)
            if x < -0.01 and y < -0.01:
                pylons_sw.append((x, y))
    for k, a_ in enumerate((194.0, 207.9, 221.5, 250.7)):
        x, y = th(78.0, a_)
        D.crystals(B, "halo_top", x, y, 12.0, 6, 3.5, 8.0 if k != 1 else 10.0, 2.2, 300 + k)
    for k, (x, y) in enumerate(sorted(set((round(x, 3), round(y, 3)) for x, y in pylons_sw))):
        D.crystals(B, "pylon_crown", x, y, 10.8, 5, 3.0, 6.5, 1.5, 320 + k, tilt=30.0)

    # ---------------- 標（サブ拠点・中継・衛星）と拠点の尖塔。🔴 サブ拠点の標 = 門の道の両脇の 2 本（(±128, ±10.5)・道の縁から 3m）
    B.pillar("sub_mark", -128, 10.5, 1.5, 16 - Z_TER, z=Z_TER, sides=6, tip=0.35, mat="SUB", sym="xy")
    B.pillar("relay_pylon", 16, -98, 1.0, 8 - Z_TER, z=Z_TER, sides=4, tip=0.25, mat="RELAY", sym="xy")
    px, py = th(127, 235)
    B.pillar("sat_spire", px, py, 1.5, 12 - Z_TER, z=Z_TER, sides=6, tip=0.35, mat="RES", sym="xy")
    tmp = G.Mesh("tmp")
    G.crystal_cluster(tmp, 0.0, -210.0, zb, 7, 6.0, 16.0, 3.2, G.Rng(41), 18.0)
    for t in range(0, len(tmp.I), 3):
        p1, p2, p3 = (tmp.P[tmp.I[t + k]] for k in range(3))
        B.M["GLOW_A"].tri_flat(p1, p2, p3)
        B.M["GLOW_B"].tri_flat((p3[0], -p3[1], p3[2]), (p2[0], -p2[1], p2[2]), (p1[0], -p1[1], p1[2]))
    for nm, cy in (("spireA", -210.0), ("spireB", 210.0)):
        B.solids.append({"name": nm, "pts": [(4 * math.cos(2 * math.pi * k / 8), cy + 4 * math.sin(2 * math.pi * k / 8)) for k in range(8)],
                         "z0": zb, "z1": 16.0})

    # ---------------- 外環の門 CC_RIM_GATE_01（仮の形）= 門の広場の外の縁の先（x ±237）。塔 2 + 頂の梁 + 塔の頭の結晶。走れる面の外（道を塞がない）
    B.box("rim_gate_tower", -237.0, 11.5, 8.0, 7.0, 44.0, 0.0, -20.0, "TRIM", mirror=False, solid=False, sym="xy")
    B.box("rim_gate_arch", -237.0, 0.0, 8.0, 30.0, 4.0, 0.0, 20.0, "TRIM", mirror=False, solid=False, sym="x")
    D.crystals(B, "rim_gate", -237.0, 11.5, 24.0, 7, 4.0, 10.0, 3.0, 380, tilt=20.0)

    # ---------------- 陰の結晶列（C-2N のまま）
    for k, (cx, cy, yaw) in enumerate(D.SHADE):
        D.crystals(B, "shade", cx, cy, -2.0, 7, 7.0, 11.0, 3.4, 60 + k, tilt=22.0, rock=(8, 4, yaw, Z_TER, True))

    # ---------------- 結晶: 衛星のまわり。🔴 内側の 2 つ（C-2N の (100°, 25m)・(15°, 25m) = r 92 / 90）は射線の届く半径（r_out + 66）の内 → 外側へ
    for k, (da, dd, zb_, hh, rk) in enumerate(((222.0, 33.0, -3.0, 9.0, True), (262.0, 31.0, -3.0, 8.5, True),
                                                (200.0, 26.0, Z_TER, 19.0, False), (250.0, 26.0, Z_TER, 18.0, False))):
        x, y = sx_ + dd * math.cos(math.radians(da)), sy_ + dd * math.sin(math.radians(da))
        D.crystals(B, "satellite", x, y, zb_, 7, hh * 0.45, hh, 3.0, 340 + k, tilt=24.0, rock=(7, 5, da, Z_TER) if rk else None)
    for k, a_ in enumerate((208.0, 249.0)):
        x, y = th(66.0, a_)
        D.crystals(B, "cavity_low", x, y, Z_TER, 9, 5.0, 13.2 + PZ, 3.4, 360 + k, tilt=22.0)
    for k, (x, y, hh) in enumerate(((-52.0, -178.0, 18.0), (-72.0, -150.0, 21.0), (-98.0, -122.0, 20.0))):
        D.crystals(B, "outer_cavity", x, y, Z_TER, 8, hh * 0.45, hh, 4.0, 370 + k, tilt=24.0)

    # ---------------- 床の光の線: 制圧エリアの縁 2 本 = ZONE（制圧の光・状態で色が変わる）/ 遮蔽の輪・闘技場の縁 = 白（GLOW_W）
    B.glow_arc(0, 0, r_out, 0, 360, Z_ARENA, w=0.6, mat="ZONE")
    B.glow_arc(0, 0, r_in + 0.6, 0, 360, Z_ARENA, w=0.4, mat="ZONE")
    B.glow_arc(0, 0, r_cov, 0, 360, Z_ARENA, w=0.3, mat="GLOW_W")
    B.glow_arc(0, 0, 49.4, 0, 360, Z_ARENA, w=0.3, mat="GLOW_W")
    B.glow_arc(0, 0, 101.6, 0, 360, zl, w=0.25, mat="GLOW_W")
    B.glow_arc(0, 0, 114.4, 0, 360, zl, w=0.25, mat="GLOW_W")
    B.glow_arc(D.FC[0], D.FC[1], D.FR - 6.4, D.FA0, D.FA1, zr, w=0.25, mat="GLOW_W", sym="xy")
    B.glow_arc(D.FC[0], D.FC[1], D.FR + 6.4, D.FA0, D.FA1, zr, w=0.25, mat="GLOW_W", sym="xy")
    for sgn in (-1, 1):
        x = sgn * 11.4
        B.glow_line(x, -176, x, -108, zr, w=0.3, mat="GLOW_A", mirror=False)
        B.glow_line(x, 176, x, 108, zr, w=0.3, mat="GLOW_B", mirror=False)
        B.glow_line(x, -108, x, -92, zr, w=0.25, mat="GLOW_W", sym="y")
    for r in (14.0, 22.0):
        B.glow_arc(0, -196, r, 0, 360, zb, w=0.5, mat="GLOW_A")
        B.glow_arc(0, 196, r, 0, 360, zb, w=0.5, mat="GLOW_B")

    # ---------------- 滝・縁・遠景（C-2N のまま）
    for ang in (15.0, 45.0, 75.0):
        x, y = th(227, ang)
        B.waterfall(x, y, -2.0, Z_CLOUD, 10.0, ang + 90.0, sym="xy")
    B.rim_ring(226, 32, (14, 45), (-2, 18), (16, 30), (12, 22), Z_CLOUD, seed=21, tiers=2, mat="ROCK", sym="xy")
    B.rim_ring(226, 20, (45, 105), (-8, 14), (20, 36), (16, 28), Z_CLOUD, seed=22, tiers=2, mat="ROCK", sym="xy")
    B.rim_ring(226, 16, (200, 700), (-10, 30), (10, 20), (8, 16), Z_CLOUD, seed=24, tiers=1, mat="ROCK", sym="xy")
    B.rim_out = B.rim_crystals(226, 32, (20, 70), (14, 26), (5, 8), seed=23, z=4.0, mat="CRYSTAL", skip_axes=(0, 90, 180, 270), sym="xy")
    B.far_info = {
        "R1": D.far_massifs(B, "R1", 1600, 2200, -120, 70, 190, 720, 14, 31, "RIDGE1", D.R1_NOTCH, D.R1_SCALE, 4.0, 9.0),
        "R2": D.far_massifs(B, "R2", 2800, 3600, -150, 200, 380, 540, 10, 32, "RIDGE2", D.R2_NOTCH, D.R2_SCALE, 3.0, 8.0),
        "R3": D.far_massifs(B, "R3", 5000, 6500, -200, 520, 900, 360, 8, 33, "RIDGE3", D.R3_NOTCH, D.R3_SCALE, 1.5, 5.0),
    }
    for k, (az, dist, ztop, rad, ns, nf) in enumerate(D.MESAS):
        D.mesa(B, "RIDGE1", az, dist, ztop, rad, ns, 500 + k, nf)

    # ---------------- 場所・出撃点
    B.site("core", "core", 0, 0, label="コア")
    B.site("baseA", "base", 0, -196, "A", label="拠点 青", mirror=True, label_b="拠点 赤")
    B.site("subW", "sub", -108, 0, label="サブ拠点 西")
    B.site("subE", "sub", 108, 0, label="サブ拠点 東")
    B.site("relayS", "relay", 0, -108, label="中継", sym="y")
    B.site("resSW", "res", sx_, sy_, label="衛星（資源）", sym="xy")
    B.site("gateW", "gate", -215, 0, label="西の門")
    B.site("gateE", "gate", 215, 0, label="東の門")
    for x in (0, -7, 7, -14, 14):
        B.spawn("A", x, -184, 90.0)
    B.plaza = (0.0, 0.0, 50.0)
    B.look = look_for(state, mark_mode)
    B.raster()

    # ---------------- 経路（盤面のラスタから引く = 終点は新しい制圧エリアの縁 r_out）
    B.route_info = {}
    if routes:
        P, _, _ = RT.free_grid(B)
        cache = RT.load_cache()
        specs = [("center", (0.0, -184.0), [], "main", "base"),
                 ("flank_W", (-7.0, -184.0), [(sx_, sy_)], "flank", "base"),
                 ("flank_E", (7.0, -184.0), [(-sx_, sy_)], "flank", "base"),
                 ("fwd_sub", (-108.0, 0.0), [], "fwd", "fwd"),
                 ("outer_W", (-7.0, -184.0), [th(215, 225), (-215.0, 0.0)], "outer", "base")]
        for nm, st, vias, kind, sp in specs:
            pts, L2, hit = RT.route(B, P, st, vias, r_out, cache=cache, name=nm)
            B.route(nm, pts, kind=kind, spawn=sp)
            B.route_info[nm] = {"L2d": L2, "cached": hit, "start": st, "vias": vias}
        RT.save_cache(cache)

    # ---------------- 規則の検査（結晶）+ 🔴 走れる面の上の当たり（CC の連絡 = 意図しない物 0 であること）
    lines = checks(B, reach)
    bad_s, rows_s = RT.solids_on_walk(B)
    B.solid_bad, B.solid_rows = bad_s, rows_s
    B.ramps = ramp_seams(B)
    lines.append("[C2NB-RAMP] 8 本の口の坂（継ぎ目 = 端の ±0.3m を 2mm おきに読んだ隣どうしの差の最大・勾配 = 坂の内側の進む向きの 1m の窓）: %s ｜ 継ぎ目の最大 %.1fcm %s・勾配の最大 %.2f° %s" % (
        " / ".join("%03d° 上 %.1f 下 %.1fcm %.2f°" % (r["ang"], 100 * r["top"], 100 * r["bot"], r["slope"]) for r in B.ramps),
        100 * max(max(r["top"], r["bot"]) for r in B.ramps), "✅" if max(max(r["top"], r["bot"]) for r in B.ramps) <= 0.02 else "🔴",
        max(r["slope"] for r in B.ramps), "✅" if max(r["slope"] for r in B.ramps) <= 8.0 else "🔴"))
    lines.append("[C2NB-SOLID] 走れる面の上の当たり（1m 格子のセルの中心が多角形に入る数）: 意図しない物 %d セル%s ｜ 意図した物（遮蔽・尖塔）%d 個 %d セル" % (
        bad_s, (" 🔴 " + "・".join("%s %d" % (n_, c_) for n_, c_, al in rows_s if c_ and not al)) if bad_s else " ✅",
        sum(1 for _, c_, al in rows_s if c_ and al), sum(c_ for _, c_, al in rows_s if al)))
    if not quiet:
        for ln in lines:
            print(ln)

    # ---------------- 框
    B.free_cam("v3", (-180, -390, 150), -15.0, 65.2, 75.0, kind="v3")
    B.free_cam("top", (0, 0, 900), -90.0, 90.0, 60.0, kind="aerial", ortho=860.0)
    B.drive_cam("d1", 0.0, -184.0, 90.0, label="青の出撃点 → 北")
    B.drive_cam("d2", -15.5, -165.3, 113.8, label="西の側面（明るい道）・拠点から 15%", side="W")
    B.drive_cam("d3", 15.5, -165.3, 66.2, label="東の側面（暗い道）・拠点から 15%", side="E")
    B.drive_cam("d4", -7.5, -82.0, 90.0, label="中央レーン・コアから 82m（坂の上）")
    sx5, sy5 = th(100, 235)
    B.drive_cam("d5", sx5, sy5, 55.0, label="南西の衛星で向き直った所 → コア")
    FX.add(B)
    # (4) 外環の 4 点（コアを向く）+ 中の 3 点（床が見え始める所を挟む）
    ox, oy = th(215, 225)
    B.drive_cam("gw", -215.0, 0.0, 0.0, label="外環・西の門 → コア")
    B.drive_cam("ge", 215.0, 0.0, 180.0, label="外環・東の門 → コア")
    B.drive_cam("osw", ox, oy, 45.0, label="外環の南西（r 215・225°）→ コア")
    B.drive_cam("ose", -ox, oy, 135.0, label="外環の南東（r 215・315°）→ コア")
    mx1, my1 = th(108, 247)                     # 247° = ハローの橋脚（250.7°）と口の柱（243.6°）の隙間 = コアへの線を橋脚が割らない
    B.drive_cam("m1", mx1, my1, 67.0, label="中環（r 108・247° = 口と口の間）→ コア")
    B.drive_cam("m2", 0.0, -108.0, 90.0, label="中継（中環と中央レーンの辻）→ コア")
    B.drive_cam("m3", -7.5, -92.0, 90.0, label="中央の坂の上（r 92）→ コア")
    B.labels = [("コア", (0, 0, cm["apex"] + 2)), ("拠点 青", (0, -196, 4)), ("拠点 赤", (0, 196, 4)), ("サブ拠点 西", (-108, 0, 3)),
                ("サブ拠点 東", (108, 0, 3)), ("中継", (0, -108, 3)), ("衛星（資源）", (sx_, sy_, 3)),
                ("外環（走れる）", (0.0, -215.0, 3.0)), ("西の門", (-215.0, 0.0, 3.0)), ("東の門", (215.0, 0.0, 3.0)),
                ("制圧エリア", (0.0, -(r_in + r_out) / 2.0, Z_ARENA + 2.0)), ("水道橋の環", (-78.0, 0.0, 13))]
    B.c2nb = {"core_h": core_h, "core": cm, "r_in": r_in, "r_out": r_out, "r_cov": r_cov, "reach": reach, "zone_w": ZONE_W,
              "z_arena": Z_ARENA, "ringA": ringA, "ringB": ringB, "state": state, "mark_mode": mark_mode,
              "n_outer_arch": n_outer_arch, "zone_area_formula": math.pi * (r_out ** 2 - r_in ** 2),
              "parapet": {"a0": pa0, "a1": pa1, "n": n_par, "L": L_par, "frac": par_frac, "len_total": n_par * L_par},
              "sub_cov": SUB_COV}
    B.outer_info = {"piers": 0, "beams": 0, "beam_len": 0.0, "spans": 0, "arc_deg": 0.0, "top_area": 0.0}   # 外の廃墟の弧は無い（外環 = 走れる土手道）
    # export_ue.py（CC の建てる道具）が読む値: 制圧エリアの外 / 内の縁・コアの台の半径・落下の高さ
    B.zone_r, B.zone_r_in, B.core_base_r, B.fall_z = r_out, r_in, r_in, -10.0
    return B


def build():
    return make()
