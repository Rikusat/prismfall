# -*- coding: utf-8 -*-
"""C-2N-C: 盤面 B のクリスタルを CC の手続き生成で磨く（Ric 裁定 2026-11-07）。土台 = design_c2nb.py（C-2N-B の盤面・そのまま残す）。
   変えた所（ほかは C-2N-B のまま）:
     コア = 同じ生成器の山（tools/c2n/kit/crystal_gen.mountain）・🔴 Ric の裁定 = 足元の径 ÷ 外環の外縁 ≈ 17%（r 38・底 76m・高さ 76m・底の幅 ≈ 高さ）。
          足元 = 闘技場の床の上の台 2 段。y の鏡映で作る（青と赤から同じ形）。床から 1.2m より下は r 38 の内（制圧エリアの環に結晶が出ない）。
          中立の色 = 無色の澄んだ光（STATE_COL neutral）= 光の輪 B・床の光の線も同じ（状態の色は UE の材で変える = xgear.CCMarkState）。
     制圧エリア = コアの足元の外の環 r 38〜50（幅 12m = 闘技場の床の残り）。広場の低い遮蔽 8 = 環の中 r 44・口と口の間（口の軸の上に置くと坂の出口を塞ぐ）。
          遮蔽の輪の白い線（r 40.5）と闘技場の縁の白い線（r 49.4 = 制圧エリアの外の縁の線 r 50 と重なる）は外した。
     空の光の輪 = 山の上部を巻く（A = 頂 − 4m・R 14・白 / B = 頂 − 12m・R 24・制圧の印）= 外環の 4 点（218m）から仰角 ≤ 20.5°（画面の上端）の内。
     結晶の群生 = crystal_gen.cluster（大・中・小の 3 段・根元に小さな結晶の密集・外へ開く）。🔴 群れごとに種が違う = 同じ形の繰り返しを出さない:
          x の写し（東西）は種を変える / y の写し（青と赤）は射線の届く半径の内の 3 種（halo_top・pylon_crown・shade = 遊びに関わる）だけ鏡像、それ以外（飾り）は種を変える。
          縁の結晶（rim_crystals）も同じ生成器・点ごとに種。
     経路 = 新しい制圧エリアの縁 r 50 まで引き直す（c2nb_route）。坂の周回の闘技場の弧 = 遮蔽の内側 r 40.5 など（export_ue.make_loops が B.loop_arena_r を読む）。
   検査の行: [C2N-CRYS]（結晶の規則）/ [C2NB-RAMP]（坂）/ [C2NB-SOLID]（走れる面の上の当たり）/ [C2NC-CORE]（コアの足元）/ [C2NC-REP]（同じ形の繰り返し）"""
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
import crystal_gen as CG  # noqa: E402
import cc_proc as CP  # noqa: E402

G = K.G

# ---------------------------------------------------------------- R15 の値（c2nb_cand.py で 30 / 35 / 40 / 45m を比べて選んだ = c2nb_numbers.md ①）
CORE_H = float(os.environ.get("C2NC_CORE_H", "41.8"))   # 🔴 L-A §0（Ric 2026-11-07「コアが大きすぎる」）: 76m × 0.55 = 41.8m（形は同じ = 一様に縮める）。C-2N-C = 76m
CORE_RATIO = 1.0          # 底の幅 ÷ 高さ（Ric の指示「底の幅 ≈ 高さ」）
R_FOOT = 20.9             # 🔴 L-A §0: 38m × 0.55（足元の径 ÷ 外環の外縁 440.8m = 9.5%）。決め方 = 外環の 4 点から状態が読める（最寄りの正答 ≥ 90%）
                          #    かつ写る大きさ ≥ C-2N-B の最小 0.43% を満たす一番小さい縮尺（tools/look/la_core_sweep.py・REPORT_LA §0）。C-2N-C = 38m（17.2%）
COVER_R = 44.0            # 広場の低い遮蔽の中心の半径（環の中ほど・口と口の間）
ZONE_W = 12.0              # 制圧エリアの環の幅（C-2N = r 7〜20 の 13m に近い値）= C-2N-C まで。🔴 L-A §0 から外の縁は ZONE_R_OUT で固定（幅 = 50 − R_FOOT）
ZONE_R_OUT = 50.0          # 🔴 L-A §0: 制圧エリアの外の縁 = 闘技場の半径 50m（Ric「闘技場の半径 50m・坂・中環・外環は変えない」= 経路の終点も不変）
COVER_OFF = 10.0           # 広場の低い遮蔽の中心 = 制圧エリアの外の縁 + 10m
RANGE = 66.0               # 射程（射線の届く半径 = 制圧エリアの縁 + 66m = 規則 ① の半径）
PZ, ZP = -6.0, 0.10        # 闘技場（N2）の高さ・描き分けの差
Z_ARENA = PZ + ZP          # 闘技場の床 = −5.9
DAIS_STEP = 0.8            # コアの台の段の高さ（台の縁 = 制圧エリアの内の縁 = 機体の当たり）

BOARD_LABEL = "盤面 B（ハロー・ベイスン・結晶 C-2N-C）"   # HUD が読む盤面の名前（CC の依頼）
SUB_COV = (-98.0, 6.0)     # サブ拠点の遮蔽 = (中心の x, 長さ)。C-2N = (−95, 10)（CC の連絡 ② = 脇が 3m しか空かない）
# 🔴 走れる面の高さ（描き分けの差）: 道・中環・坂の上端 = 0.05 / 辻の広場・拠点 = 0.069（差 1.9cm = 継ぎ目の段差 ≤ 2cm）。
#    C-2N = 道 0.05・中環 0.06・広場 0.08・拠点 0.12 = 坂の上端と広場の継ぎ目 3cm・拠点の縁 7cm（CC の依頼 = 継ぎ目 ≤ 2cm）
Z_ROAD, Z_PLAZA = 0.05, 0.069
MIST_R = 232.0             # 🔴 C-2N-F: 盤面の下の霧の層（雲の海）の半径 = 縁の崖の内の縁（cc_slots.PLATEAU_CLEAR 234）に掛けない
RAMP_EW = (-90.0, -47.0)   # 東西の坂 = x −90 → −47（43m・7.9°）。−92〜−90 は平らなつなぎ（C-2N の −92 → −48 は円の下に潜り 0.23〜0.30m の段差）
RING_A_DZ = -4.0          # 🔴 C-2N-C: 空の光の輪 A（白）= 頂 − 4m（山の上部を巻く。頂の上だと外環から画面の外 = 仰角 > 20.5°）
RING_B_DZ = -12.0         # 光の輪 B（制圧の印）= 頂 − 12m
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
# 🔴 C-2N-C: コア = 無色の澄んだ結晶（UE の材 = 不透明 + 縁の光 + 内側の光 / 本物の半透明 を比べる = REPORT_C2NC）。表の値 = 体の色と中立の光
#    中立の光 = (0.88, 0.90, 0.94)（Lab の彩度 2.5）。最初の案 (0.80, 0.88, 1.0) は彩度 7.9・色相 265° = チームの青（277.5°）から 12° しか離れず、
#    中立と青の判別が最も弱い対だった（色相でなく彩度で離す = 青は彩度 54）。
#    🔴 体の色 = 暗い無彩色（0.08）・粗さ 0.10（UE で床 0.35 を掛けて 0.415）: 1 回目の框で明るい拡散（0.72）が日向で白く飛び「白い漆喰の山」に見えた
#       = 澄んだ結晶は拡散で光らない（明るさは発光の面の差・縁・芯の光の柱と、空の映り込みで出す = 18 の材）
#    🔴 粗さ 0.10 → 0.20（UE で 0.48）: 2 回目の框で暗い光沢の面に画素の粒（映り込みのノイズ）が出た
MATS["CORE"] = dict(D.MATS["CORE"], base=[0.08, 0.08, 0.09], rough=0.20, emis=[0.88, 0.90, 0.94], ek=1.2,
                    words="clear colorless crystal (procedural; transparent look in engine, inner light tinted by capture state)")
STATE_COL["neutral"] = list(MATS["CORE"]["emis"])         # 🔴 中立の印 = 無色の澄んだ光（コアと同じ）
MATS["ARENA"] = dict(D.MATS["PLAZA"])                     # 闘技場の床 = 材の値は PLAZA と同じ（型抜きだけ別の類）
MATS["ZONE"] = {"base": [0.0, 0.0, 0.0], "emis": STATE_COL["neutral"], "ek": ZONE_EK["neutral"], "glow": "strip",
                "words": "capture-zone emissive inlay line (procedural; neutral = colorless like the core, tinted to the capturing team color in engine)"}
MATS["MARK"] = {"base": [0.0, 0.0, 0.0], "emis": STATE_COL["neutral"], "ek": STATE_EK["neutral"], "glow": "strip",
                "words": "capture-state light ring above the core (procedural torus; neutral = colorless like the core, team color when captured, alternating segments when contested)"}
MATS["MARK2"] = dict(MATS["MARK"])
# 🔴 C-2N-D: 縁の岩の資産（CC_RimRock_01〜04）の苔 = 表の ROCK の言葉「low-saturation olive and ochre moss」へ寄せる（Ric 指摘: 苔の橙が鮮やかすぎる）。
#   UE の材の式（tools/ue/18 = tools/cc_kit_texstats.py と同じ式）: 苔の重み w = saturate((R − B − t0) / (t1 − t0))（線形）→
#   目標 = 色相を base（低彩度の黄土・オリーブ）へ・輝度はテクスチャのまま → 灰へ sat 倍寄せ → 明るさ × val → lerp(元, 目標, w)。
#   資産は出し直さない（材で落とす）。値は確認部屋の框で決める（xgear.CCKitMoss で同じランの A/B）
# 🔴 C-2N-E（C-176・Ric 既定「苔 = 黄土〜茶に寄せる」）: 目標の色 0.22, 0.20, 0.10 → 0.18, 0.24, 0.05（同じランの A/B = 框の中の苔の色相 42° → 63°・彩度 13.9 → 13.1 = 低いまま・
#   赤に見える画素 0.02% = 合格した水準 0.25% の内。候補 4 つ = 0.20,0.22,0.06 / 0.18,0.24,0.05 / 0.22,0.26,0.05 / 0.24,0.20,0.06 = REPORT_C2NE §3）
MATS["MOSS"] = {"base": [0.18, 0.24, 0.05], "sat": 0.6, "val": 0.8, "t0": 0.03, "t1": 0.12, "glow": None,
                "words": "low-saturation olive and ochre moss (rim rock assets; toned in engine, not re-ordered)"}
# 🔴 C-2N-E: 手続き生成の幾何の部品の暗い金属の縁（発注の言葉 "thin dark gunmetal edge trims / bands"）/ 遺跡の資産 / 遠景の巨大構造の資産 = 材の表の行を足した（表は 1 つ）
MATS["GUNMETAL"] = {"base": [0.052, 0.058, 0.078], "rough": 0.42, "metal": 0.85, "glow": None,
                    "words": "thin dark gunmetal edge trims / bands (procedural cover edges, pylon and pier bands, gate bands, fence coping)"}
MATS["RUIN"] = {"base": [0.42, 0.40, 0.47], "rough": 0.75, "metal": 0.0, "glow": None,
                "words": "weathered pale grey-violet stone ruins (rim ruins, rails, debris assets; toned by the table)"}
MATS["FAR_STRUCT"] = {"base": [0.40, 0.38, 0.44], "rough": 0.70, "metal": 0.15, "glow": None,
                      "words": "colossal far megastructure (distant, hazy; asset tinted by the table)"}
# 🔴 C-2N-F: 盤面の下の霧の層（雲の海）= 半透明・無灯火の雲の面（base = 雲の明るい側・emis = 雲の暗い側の色 = 18 の雲の材が 2 色の間を流れるノイズで混ぜる）
#   🔴 f1 / f2 の枚: 2 色の差が小さく不透明度 0.55〜0.95 では、下の雲海（−60m・影が落ちる面）が透けて「影のある平らな床」に見えた → 2 色の差を広げ・18 の材で不透明度 0.88〜1.0・ノイズの対比を上げた
MATS["MIST"] = {"base": [0.92, 0.90, 0.97], "emis": [0.56, 0.51, 0.74], "ek": 1.0, "rough": 1.0, "metal": 0.0, "glow": None, "mist": True,
                "words": "sea of clouds under the floating board (translucent unlit mist layer; scrolling noise, depth-faded where piers sink in)"}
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
    look["mats"] = {k: {kk: vv for kk, vv in v.items() if kk in ("base", "rough", "metal", "emis", "ek", "cloud", "sat", "val", "t0", "t1", "mist")}
                    for k, v in mats.items()}
    return look


LOOK = look_for("neutral", "ring")


# ---------------------------------------------------------------- 形の道具
def core_mountain(B, z0, Hc, ratio, seed=7):
    """🔴 C-2N-C: コアの山 = crystal_gen.mountain（群生と同じ生成器）。足元の半径 R_FOOT・闘技場の床から頂まで Hc。
       結晶は台の上（z0）から生やし、床から 1.2m より下は r R_FOOT − 0.3 の内（[C2NC-CORE] で検査）。戻り = 寸法"""
    apex_want = Z_ARENA + Hc
    m = B.M["CORE"]
    n0 = len(m.I)
    top = CG.mountain(m, 0.0, 0.0, z0, R_FOOT - 0.5, apex_want - z0, G.Rng(seed))
    P = [m.P[m.I[t]] for t in range(n0, len(m.I))]
    xs, ys = [p[0] for p in P], [p[1] for p in P]
    low = [p for p in P if p[2] < Z_ARENA + 1.2]
    foot = max((math.hypot(p[0], p[1]) for p in low), default=0.0)
    wx, wy = max(xs) - min(xs), max(ys) - min(ys)
    return {"apex": top, "height": top - Z_ARENA, "width_x": wx, "width_y": wy, "ratio": max(wx, wy) / (top - Z_ARENA),
            "half": R_FOOT, "tris": (len(m.I) - n0) // 3, "foot_low_r": foot}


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


MIRROR_Y_KINDS = ("halo_top", "pylon_crown", "shade")   # 射線の届く半径の内・遊びに関わる = 青と赤で鏡像（陣営の公平）


def crys(B, kind, x, y, z, n, h_lo, h_hi, spread, seed, tilt=28.0, rock=None, sym="xy"):
    """🔴 C-2N-C: 結晶の群生 1 つ（design_default.crystals の置き換え・同じ引数）。写しごとに種を変える:
       x の写し（東西）= 別の種 / y の写し（青と赤）= MIRROR_Y_KINDS は鏡像・ほかは別の種。B.crys に記録（規則の検査）・B.crys_shapes に形の記述子"""
    size = h_hi
    density = max(0.6, min(1.6, n / 7.0))
    # 🔴 根元の広がりの上限（[C2NC-FLOAT]）: 岩の上 = 岩の短い辺の半分 − 0.4m・柱の冠 = 柱の内接半径 1.41 − 0.3m・水道橋の上 / 外環の門 = 呼び出しの spread
    if rock:
        reach = max(0.8, min(spread, min(rock[0], rock[1]) / 2.0 - 0.4))
    else:
        reach = {"pylon_crown": 1.1, "halo_top": spread, "rim_gate": spread}.get(kind)
    opening = 1.0
    top = [z]
    for sx, sy in D._variants(sym):
        mirror_y = (sy < 0) and (kind in MIRROR_Y_KINDS)
        s_eff = seed * 16 + (0 if sx > 0 else 1) + (0 if (sy > 0 or mirror_y) else 2)
        rng = G.Rng(s_eff)

        roots = []

        def build(mm, rng=rng, roots=roots):
            t_, desc = CG.cluster(mm, 0.0, 0.0, z, size, rng, opening=opening, density=density, tilt_max=tilt, roots=roots, reach=reach, kind=kind)   # L-B: kind = 結晶 v2 の濃淡の規則が読む
            return t_, desc
        t_, desc = CG.mirrored_place(B._mesh("CRYSTAL"), build, sx * x, sy * y, sx_mirror=False, sy_mirror=mirror_y)   # 🔴 C-2N-G: 置く物の文脈（dup）なら PXD へ
        top[0] = max(top[0], t_)
        wr = [(sx * x + px, sy * y + (-py if mirror_y else py), r0) for px, py, r0 in roots]
        B.crys_shapes.append({"kind": kind, "x": sx * x, "y": sy * y, "z": z, "seed": s_eff, "mirror_y": mirror_y, "desc": desc, "roots": wr})
    if rock:
        L, T, yaw, zb = rock[:4]
        solid = rock[4] if len(rock) > 4 else False
        B.box("shade_rock" if kind == "shade" else "crys_rock", x, y, L, T, z - zb, yaw, zb, "CLIFF", mirror=False, solid=solid, sym=sym)
    B.crys.append({"kind": kind, "x": x, "y": y, "z": z, "top": top[0], "spread": spread, "n": n, "copies": len(D._variants(sym)), "rock": bool(rock)})
    return top[0]


def rim_crys(B, R, n, offset, h, n_per, seed, z=0.0, skip_axes=(), sym="xy"):
    """🔴 C-2N-C: 縁の結晶（c2n_kit.rim_crystals の置き換え）= 点ごとに種（4 つの写しも別の種）"""
    rng = G.Rng(seed)
    out = []
    span = {None: 360.0, "x": 180.0, "y": 180.0, "xy": 90.0}[sym]
    a0 = {None: 0.0, "x": -90.0, "y": 0.0, "xy": 0.0}[sym]
    nn = max(1, int(round(n * span / 360.0)))
    for k in range(nn):
        a = math.radians(a0 + span * (k + 0.5 + rng.r(-0.3, 0.3)) / nn)
        rr = R + rng.r(*offset)
        # 🔴 C-2N-C 敵対的レビュー 8: 群れの大きさ hh を主の列から引いていた = 1 点ごとに 1 回多く引き、後の点の位置が C-2N-B からずれた
        #    （縁の結晶 20 → 24 か所・岩の外で宙に浮いた群れ）→ 大きさは点ごとの別の列から引く（主の列 = C-2N-B の rim_crystals と同じ順 = 位置が同じ）
        hh = G.Rng(seed * 7919 + k).r(*h)
        npk = rng.r(*n_per)
        for vi, (sx, sy, _) in enumerate(K._variants(sym)):
            x, y = sx * rr * math.cos(a), sy * rr * math.sin(a)
            ad = math.degrees(math.atan2(y, x))
            if any(abs(((ad - s_ + 180) % 360) - 180) < 14 for s_ in skip_axes):
                continue
            s_eff = seed * 1009 + k * 8 + vi
            rng2 = G.Rng(s_eff)

            # 🔴 C-2N-C [C2NC-FLOAT]: 縁の結晶は雲海の上（r 255〜288・z 4）で、C-2N-B から真下に何も無かった（20 か所のうち 16 か所）
            #    → 群れごとに雲から立つ岩の柱（平らな頂 = 群れの高さ + 0.4m・下は雲海の下 −50m・5〜8 角）を立て、根元を柱の頂の内に収める
            rng3 = G.Rng(s_eff * 31 + 7)
            n_sides = int(rng3.r(5.0, 8.99))
            pr = 0.30 * hh + 2.0      # 🔴 7 回目: 0.17 × hh + 1.5 は細く、群れが頂の小さな房に縮んで「燭台」に見えた（再点検 N1）= 太くして群れの広がりを残す
            # 🔴 C-2N-E: 台の柱 = 縁の岩の仮の形（手続き生成の見え）へ（崖の資産のときは隠す = 崖の頂に載る = C-173）。位置と形は前のまま（[C2NC-FLOAT] は同じ）
            with B.slot("rim_rock", mode="render", record=False):
                B.pillar("rim_base", x, y, pr, z + 0.4 + 50.0, z=-50.0, sides=n_sides, tip=0.0, mat="ROCK", mirror=False, solid=False)
            reach_r = max(1.0, pr * math.cos(math.pi / n_sides) - 0.4)
            roots = []

            def build(mm, rng2=rng2, roots=roots, reach_r=reach_r):
                return CG.cluster(mm, 0.0, 0.0, z, hh, rng2, opening=1.25, density=max(0.6, min(1.6, npk / 6.0)), roots=roots, reach=reach_r, kind="rim")
            t_, desc = CG.mirrored_place(B._mesh("CRYSTAL"), build, x, y)
            B.crys_shapes.append({"kind": "rim", "x": x, "y": y, "z": z, "seed": s_eff, "mirror_y": False, "desc": desc,
                                  "roots": [(x + px, y + py, r0) for px, py, r0 in roots]})
            # 🔴 C-2N-E: 崖の資産の錨（cc_slots が崖をこの結晶の群れの下に置く）。根元の実物 = 結晶の根元の x, y, r0（崖の頂の面をこの点で確かめる）
            B.add_slot("rim_anchor", None, x, y, z + 0.4, 0.0, 2.0 * pr, 2.0 * pr, 0.0, reach=reach_r, seed=s_eff, cluster_z=z,
                       roots=[(x + px, y + py, r0) for px, py, r0 in roots])
            out.append((x, y))
    return out


def rep_pairs(shapes, tol=0.02):
    """[C2NC-REP] 同じ形の繰り返し: 群れの記述子（大きい順の 6 本の 長さ・太さ・傾き ÷ 群れの大きさ = 向き・鏡映に依らない）の差が tol 以下の対を数える。
       戻り = (同じ形の対, うち鏡像の対〔y の写し = 青と赤〕, 群れの数)"""
    def vec(d):
        v = []
        for p in d[:6]:
            v += [p[1], p[2] * 4.0, p[3] / 90.0]
        return v + [0.0] * (18 - len(v))
    V = [vec(s["desc"]) for s in shapes]
    same = mirror = 0
    for i in range(len(V)):
        for j in range(i + 1, len(V)):
            dmax = max(abs(a - b) for a, b in zip(V[i], V[j]))
            if dmax <= tol:
                same += 1
                if shapes[i]["mirror_y"] or shapes[j]["mirror_y"]:
                    mirror += 1
    return same, mirror, len(V)


# ---------------------------------------------------------------- 盤面
def make(core_h=None, state=None, mark_mode=None, routes=True, quiet=False):
    core_h = CORE_H if core_h is None else float(core_h)
    state = STATE if state is None else state
    mark_mode = MARK_MODE if mark_mode is None else mark_mode
    th, Z_TER, Z_CLOUD, TH = D.th, D.Z_TER, D.Z_CLOUD, D.TH
    B = K.Board("design_c2nc", "C2NC（C2NB の盤面・結晶 = CC の手続き生成・コア = 山 %.0fm）" % core_h)
    B.team_mirror = "y"
    B.crys = []
    B.crys_shapes = []
    for k_ in CG.TIP_STATS:
        CG.TIP_STATS[k_] = 0 if k_ != "gain" else 0.0
    B.far_items = []
    zr, zl, zj, zp, zb = Z_ROAD, Z_ROAD, Z_PLAZA, ZP, Z_PLAZA
    B.walk_low = min(Z_ARENA, zr) - 0.05

    # ---------------- R15 コアの寸法（先に決める = 制圧エリアと遮蔽の半径がここから決まる）
    z0 = Z_ARENA + DAIS_STEP
    cm = core_mountain(B, z0, core_h, CORE_RATIO)
    r_in = R_FOOT                                          # 台の縁 = コアの足元 = 制圧エリアの内の縁（結晶は台の内 = [C2NC-CORE]）
    r_out = ZONE_R_OUT                                     # 🔴 L-A §0: 外の縁は固定（コアを縮めた分だけ内の縁が内へ = 制圧エリアが広がる）
    r_cov = COVER_R
    reach = r_out + RANGE
    B.facts = ("青の拠点 = 南（手前・6 時）・赤の拠点 = 北（奥・0 時）・太陽 = 西（9 時・仰角 32°）・コア広場は 6m 沈んだ闘技場（8 本の口が坂）・"
               "コア = 裾の広い結晶の山（高さ %.0fm・底の幅 %.0fm）・制圧エリア = 山の足元の外の環 r %.1f〜%.1f・外環（r 209〜221）も走れる・"
               "道は空洞の上の土手道・高さ 8m の壁は無い（縁は低い柵）" % (cm["height"], 2 * cm["half"], r_in, r_out))

    # ---------------- 台地・段丘（= 茶色の地面）・雲海（見えだけ）
    # 🔴 C-2N-F（Ric 2026-11-11・docs/78 §5b）: 盤面は天空に浮かぶ = 盤面の下の地面（台地の円柱・段丘・台地の縁の滝）を地面ごと取り除き、下は霧の層。
    #    当たりは元から無い（CLIFF / GRASS / WATER = 当たりでない類・UE でも当たり無効 = 機体は触れられない。数 = REPORT_C2NF §3）。
    #    消さずに置く物の種類 "ground"（ビット 8192・既定 = 立つ = 地面が無い）の仮の形 PX へ書く = xgear.CCKitAsset からビットを引くと前の地面が戻る（同じランの前後・Ric の切り替え）
    with B.slot("ground", mode="render", record=False):
        B.deck_disc("plateau", 0, 0, 226, z=Z_TER - 0.5, depth=-Z_CLOUD + Z_TER + 0.5 + 2, mat="CLIFF", walk=False)
        B.deck_disc("terrace", 0, 0, 223, z=Z_TER, depth=0.4, mat="GRASS", walk=False)
    B.cloud(Z_CLOUD, 14000.0)
    # 🔴 C-2N-F: 盤面の下の霧の層（雲の海）= 半透明の雲の面（類 MIST・18 が雲の材 = 流れるノイズ + 奥行きで溶ける を作る）。上面 = 橋脚・円柱の下端 −14m のすぐ下（切り口を隠す）・
    #    半径 232 = 台地の縁の崖の内の縁（234）に掛けない（外の雲海 −60m・縁の崖の見えは変えない）。置く物の種類 "mist"（ビット 16384・既定 = 立つ = 在る）の PXA = ビットを引くと消える（性能の前後）
    with B.slot("mist", mode="asset_extra", record=False):
        m_mist = B._mesh("MIST")                       # 走れる面の記録（decks）には入れない = 見えだけの面（扇形 128 枚・上向き）
        z_mist = Z_TER - 0.05
        for k in range(128):
            a0_, a1_ = 2.0 * math.pi * k / 128, 2.0 * math.pi * (k + 1) / 128
            m_mist.tri_flat((0.0, 0.0, z_mist), (MIST_R * math.cos(a0_), MIST_R * math.sin(a0_), z_mist), (MIST_R * math.cos(a1_), MIST_R * math.sin(a1_), z_mist))
    B.mist = {"r": MIST_R, "z": Z_TER - 0.05, "fade_r": 8.0, "fade_depth": 6.0, "scale": 0.012, "speed": [0.006, 0.0045]}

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
    # 🔴 C-2N-C: 環の中（r 44）・口と口の間（207.5° / 252.5° を xy で写す = 8 基）。口の軸の上に置くと坂の出口を塞ぐ
    # 🔴 C-2N-D: 遮蔽 = 置く物（資産 CC_COVER_LOW_10 / _06）。当たりは設計の箱のまま（COVER の類に書く = 前と同じ頂点）・見えだけ資産へ（資産の箱 = 当たりの箱）
    # 🔴 C-2N-E（Ric 裁定）: 遮蔽の見え = 手続き生成へ戻す（資産は当たりと合わない = 見えない当たり）。当たり = 設計の箱のまま（COVER の頂点は前と同じ）・
    #   見え = 箱と同じ寸法の面取りの箱（石 + ガンメタの縁 + 上の縁の白い線 = 発注の言葉・cc_proc.chamfered_box）。資産 CC_COVER_LOW_* は xgear.CCKitAsset のビット 8 で戻せる
    cov_list = []
    for ang in (207.5, 252.5):
        x, y = th(r_cov, ang)
        cov_list.append(("plaza_cov", x, y, 10.0, 2.0, 1.8, ang + 90, Z_ARENA, "xy", 0.0))
    cov_list.append(("lane_cov1", 0, -146, 10.0, 2.0, 1.8, 0, zr, "y", 0.0))
    z_cov2 = zr + (Z_ARENA - zr) * (92 - 78) / 44.0
    cov_list.append(("lane_cov2", 0, -78, 10.0, 2.0, 1.8, 0, z_cov2, "y", 0.35))       # 坂の上 = 低い側の床との隙間を見えだけ下へ伸ばして隠す
    with B.slot("cover", key="CC_COVER_LOW_10", mode="collide_only"):
        for nm_, x_, y_, L_, T_, h_, yw_, z_, sym_, _sk in cov_list:
            B.box(nm_, x_, y_, L_, T_, h_, yw_, z_, "COVER", sym=sym_)
    with B.slot("cover", mode="render", record=False):
        for _nm, x_, y_, L_, T_, h_, yw_, z_, sym_, sk_ in cov_list:
            CP.chamfered_box(B, x_, y_, L_, T_, h_, yw_, z_, "COVER", "GUNMETAL", "GLOW_W", skirt=sk_, sym=sym_)
    # 🔴 サブ拠点の遮蔽（CC の連絡 ②）: C-2N = 長さ 10m を x −95（東西の口の坂の付け根の 3m 手前）= 遮蔽の端（|y| 5）と坂の口の縁（|y| 8）の間 3.0m（船幅 2m）。
    #    → 長さ 6m（CC_COVER_LOW_06）を x −98 へ = 横の隙間 5.0m・遮蔽の東の面から坂の口まで 5m（c2nb_numbers.md ②b）
    fa = D.FA_SAT + (D.FA_BASE - D.FA_SAT) * 0.35
    fx, fy = D.arcpt(D.FR - 3.5, fa)
    cov_list_6 = [("sub_cov", SUB_COV[0], 0.0, SUB_COV[1], 2.0, 1.8, 90.0, zj, "x"), ("flank_cov", fx, fy, 6.0, 2.0, 1.8, fa, zr, "xy")]
    with B.slot("cover", key="CC_COVER_LOW_06", mode="collide_only"):
        for nm_, x_, y_, L_, T_, h_, yw_, z_, sym_ in cov_list_6:
            B.box(nm_, x_, y_, L_, T_, h_, yw_, z_, "COVER", sym=sym_)
    with B.slot("cover", mode="render", record=False):
        for _nm, x_, y_, L_, T_, h_, yw_, z_, sym_ in cov_list_6:
            CP.chamfered_box(B, x_, y_, L_, T_, h_, yw_, z_, "COVER", "GUNMETAL", "GLOW_W", sym=sym_)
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
    ringA = (cm["apex"] + RING_A_DZ, 14.0, 0.7)
    ringB = (cm["apex"] + RING_B_DZ, 24.0, 1.2)
    B.torus(0, 0, ringA[0], ringA[1], ringA[2], mat="GLOW_W")
    for k in range(8):
        torus_seg(B, "MARK" if k % 2 == 0 else "MARK2", ringB[0], ringB[1], ringB[2], 45.0 * k, 45.0 * (k + 1))

    # ---------------- ハローの水道橋（8 弧）と口の柱 16（C-2N のまま）
    for k, (a0, a1) in enumerate(D.HALO_ARCS):
        # 🔴 C-2N-F: 床板（手続き生成の環 = 梁）は資産の梁 CC_BEAM_01 / 02（kit/cc_beams.py の規則 = 2 列・弧ごとの区画・crc で A/B）へ。
        #    環は置く物 "beam" の仮の形 PX（xgear.CCKitAsset のビット 4096 を切ると戻る）。上の飾りの列（光の線・欄干の資産）はそのまま載る（z 12 = 梁の上面）
        with B.slot("beam", mode="render", record=False):
            B.deck_ring("halo_%d" % k, 0, 0, 75, 81, a0, a1, z=12.0, thick=2.0, mat="BRIDGE", walk=False)
        n_hp = max(1, int((78.0 * math.radians(a1 - a0)) // 14))      # = D.arc_piers の橋脚の数（区画の境と足の落ち所を cc_beams が照らす）
        B.add_slot("beam", None, 0.0, 0.0, 10.0, 0.0, 0.0, 6.0, 2.0, name="halo_%d" % k, a0=a0, a1=a1, r_in=75.0, r_out=81.0, z_top=12.0,
                   piers=[a0 + (a1 - a0) * (j + 0.5) / n_hp for j in range(n_hp)])
        B.glow_arc(0, 0, 78, a0, a1, 12.0, w=1.2, mat="GLOW_W")
        # 🔴 C-2N-D: ハローの橋脚 16 = 置く物（CC_AQUEDUCT_PIER_01・資産の箱 = 仮の形の箱 3 × 3 × 24）。PIER は当たりでない類 = 仮の形は PIER から取り出す
        with B.slot("halo_pier", key="CC_AQUEDUCT_PIER_01"):
            D.arc_piers(B, "halo_pier", 0, 0, 78, a0, a1, 14, 3, 3, 10.0, Z_TER)
    # 🔴 C-2N-E: 橋脚 = 手続き生成へ（箱 PX_HALO_PIER_PIER = 3 × 3 × 24 = 発注の比率 1:1:8 のまま）+ 細部（横の目地・頭の張り出し・アーチの起点）を足す。資産は xgear.CCKitAsset のビット 4 で戻せる
    with B.slot("halo_pier", mode="render", record=False):
        for s_ in [q_ for q_ in B.slots if q_["kind"] == "halo_pier"]:
            CP.pier_details(B, s_)
    # 🔴 C-2N-E: 柵の資産の置き場 = 機体が届かない水道橋の床の縁（走れない・z 12）。資産は「飾り」（Ric 裁定: 機体が触れる縁は見えない当たり 0% を満たせない）
    for k, (a0, a1) in enumerate(D.HALO_ARCS):
        arc_len = math.radians(a1 - a0)
        for side, rr in (("in", 75.45), ("out", 80.55)):
            n_ = max(1, int((rr * arc_len) // 5.2))
            for j in range(n_):
                a_ = a0 + (a1 - a0) * (j + 0.5) / n_
                x_, y_ = th(rr, a_)
                B.add_slot("rail", None, x_, y_, 12.0, (a_ + 90.0) % 360.0, 5.0, 0.7, 1.5, arc=k, side=side)
    pylons_sw = []
    for ang, w in D.SPOKES:
        half = math.degrees((w / 2 + 3) / 78.0)
        for sg in (-1, 1):
            x, y = th(78, ang + sg * (half + 1.2))
            # 🔴 C-2N-D: 口の柱 16 = 置く物（CC_GATE_PYLON_01・発注 4 × 4 × 18）。当たり = 手続きの柱（TRIM・前と同じ頂点）。
            #   資産の頂 = 手続きの柱の頂（14m）= 冠の結晶（z 10.8）を動かさない・合格した見えの輪郭の高さを変えない → 資産の底 −4m。
            #   その下（−14〜−4m）= 手続きの石の台 4 × 4（資産のときだけ見える = 発注の「下の台は手続き生成の石柱」）
            # 🔴 C-2N-E: 柱の見え = 手続き生成へ（発注の比率 1:1:4.5 = 4 × 4 × 18m のオベリスク・台 + 細る軸 + 平らな頂 + ガンメタの帯 = cc_proc.pylon_visual）。当たり = 前の柱のまま（collide_only = TRIM の頂点は同じ）。資産は xgear.CCKitAsset のビット 1 で戻せる
            with B.slot("pylon", mode="collide_only", record=False):
                B.pillar("pylon", x, y, 2.0, 14 - Z_TER, z=Z_TER, sides=4, tip=0.12, mat="TRIM", mirror=False)
            with B.slot("pylon", mode="render", record=False):
                CP.pylon_visual(B, x, y)
            ya = math.degrees(math.atan2(y, x)) % 360.0     # 柱の面をコアへ向ける（放射の向き）
            with B.slot("pylon", mode="asset_extra", record=False):
                B.box("pylon_base", x, y, 4.0, 4.0, -4.0 - Z_TER, ya, Z_TER, "TRIM", mirror=False, solid=False)
            B.add_slot("pylon", "CC_GATE_PYLON_01", x, y, -4.0, ya, 4.0, 4.0, 18.0)
            if x < -0.01 and y < -0.01:
                pylons_sw.append((x, y))
    for k, a_ in enumerate((194.0, 207.9, 221.5, 250.7)):
        x, y = th(78.0, a_)
        crys(B, "halo_top", x, y, 12.0, 6, 3.5, 8.0 if k != 1 else 10.0, 2.2, 300 + k)
    # 🔴 C-2N-G（Ric 2026-11-11 判定 4）: 資産の柱 CC_GATE_PYLON_01 は頂に意匠（石の尖り・4 面の小さな冠）を持つ = 手続きの冠の結晶を重ねない。
    #    冠は生成して PXD（既定で出さない・xgear.CCCrystalDup 1 で前後）へ = 群れの数・形の検査（[C2N-CRYS]・[C2NC-REP]・[C2NC-FLOAT]）は前のまま
    for k, (x, y) in enumerate(sorted(set((round(x, 3), round(y, 3)) for x, y in pylons_sw))):
        with B.slot("pylon", mode="dup", record=False):
            crys(B, "pylon_crown", x, y, 10.8, 5, 3.0, 6.5, 1.5, 320 + k, tilt=30.0)

    # ---------------- 標（サブ拠点・中継・衛星）と拠点の尖塔。🔴 サブ拠点の標 = 門の道の両脇の 2 本（(±128, ±10.5)・道の縁から 3m）
    B.pillar("sub_mark", -128, 10.5, 1.5, 16 - Z_TER, z=Z_TER, sides=6, tip=0.35, mat="SUB", sym="xy")
    B.pillar("relay_pylon", 16, -98, 1.0, 8 - Z_TER, z=Z_TER, sides=4, tip=0.25, mat="RELAY", sym="xy")
    px, py = th(127, 235)
    B.pillar("sat_spire", px, py, 1.5, 12 - Z_TER, z=Z_TER, sides=6, tip=0.35, mat="RES", sym="xy")
    tmp = G.Mesh("tmp")
    CG.cluster(tmp, 0.0, -210.0, zb, 16.0, G.Rng(41), opening=0.7, density=1.0)
    for t in range(0, len(tmp.I), 3):
        p1, p2, p3 = (tmp.P[tmp.I[t + k]] for k in range(3))
        B.M["GLOW_A"].tri_flat(p1, p2, p3)
        B.M["GLOW_B"].tri_flat((p3[0], -p3[1], p3[2]), (p2[0], -p2[1], p2[2]), (p1[0], -p1[1], p1[2]))
    for nm, cy in (("spireA", -210.0), ("spireB", 210.0)):
        B.solids.append({"name": nm, "pts": [(4 * math.cos(2 * math.pi * k / 8), cy + 4 * math.sin(2 * math.pi * k / 8)) for k in range(8)],
                         "z0": zb, "z1": 16.0})

    # ---------------- 外環の門 CC_RIM_GATE_01（仮の形）= 門の広場の外の縁の先（x ±237）。塔 2 + 頂の梁 + 塔の頭の結晶。走れる面の外（道を塞がない）
    # 🔴 C-2N-D: 門 = 置く物（CC_RIM_GATE_01・発注 30 × 8 × 24）。当たり = 前と同じ箱（collide_only = TRIM の頂点は変えない）。
    #   見え: 手続き生成 = 前と同じ箱（PX）/ 資産のとき = 資産（0〜24m）+ 塔の足（−20〜0m = 手続きの箱 PXA・道の外の崖の下へ伸びる）
    with B.slot("rim_gate", mode="collide_only", record=False):
        B.box("rim_gate_tower", -237.0, 11.5, 8.0, 7.0, 44.0, 0.0, -20.0, "TRIM", mirror=False, solid=False, sym="xy")
        B.box("rim_gate_arch", -237.0, 0.0, 8.0, 30.0, 4.0, 0.0, 20.0, "TRIM", mirror=False, solid=False, sym="x")
    # 🔴 C-2N-E: 門の見え（手続き生成）= 発注の言葉「塔 2 本 + 尖ったアーチ」（cc_proc.rim_gate_visual）。当たりの箱を内に含む。資産 = xgear.CCKitAsset のビット 2（既定 0 = 手続き生成・Ric が確認部屋で選ぶ）
    with B.slot("rim_gate", mode="render", record=False):
        CP.rim_gate_visual(B, -237.0, stone="TRIM", trim="GUNMETAL", sym="x")
    with B.slot("rim_gate", mode="asset_extra", record=False):
        B.box("rim_gate_foot", -237.0, 11.5, 8.0, 7.0, 20.0, 0.0, -20.0, "TRIM", mirror=False, solid=False, sym="xy")
    B.add_slot("rim_gate", "CC_RIM_GATE_01", -237.0, 0.0, 0.0, 90.0, 30.0, 8.0, 24.0, sym="x")
    # 🔴 C-2N-G（Ric 2026-11-11 判定 4・添付 c2nf_gate_crystal_dup.png）: 資産の門 CC_RIM_GATE_01 は塔の頭に結晶が彫り込まれている = 手続きの結晶を重ねない。
    #    生成は残して PXD（既定で出さない・xgear.CCCrystalDup 1 で前後）へ
    with B.slot("rim_gate", mode="dup", record=False):
        crys(B, "rim_gate", -237.0, 11.5, 24.0, 7, 4.0, 10.0, 3.0, 380, tilt=20.0)

    # ---------------- 陰の結晶列（C-2N のまま）
    for k, (cx, cy, yaw) in enumerate(D.SHADE):
        crys(B, "shade", cx, cy, -2.0, 7, 7.0, 11.0, 3.4, 60 + k, tilt=22.0, rock=(8, 4, yaw, Z_TER, True))

    # ---------------- 結晶: 衛星のまわり。🔴 内側の 2 つ（C-2N の (100°, 25m)・(15°, 25m) = r 92 / 90）は射線の届く半径（r_out + 66）の内 → 外側へ
    for k, (da, dd, zb_, hh, rk) in enumerate(((222.0, 33.0, -3.0, 9.0, True), (262.0, 31.0, -3.0, 8.5, True),
                                                (200.0, 26.0, Z_TER, 19.0, False), (250.0, 26.0, Z_TER, 18.0, False))):
        x, y = sx_ + dd * math.cos(math.radians(da)), sy_ + dd * math.sin(math.radians(da))
        crys(B, "satellite", x, y, zb_, 7, hh * 0.45, hh, 3.0, 340 + k, tilt=24.0, rock=(7, 5, da, Z_TER) if rk else None)
    for k, a_ in enumerate((208.0, 249.0)):
        x, y = th(66.0, a_)
        crys(B, "cavity_low", x, y, Z_TER, 9, 5.0, 13.2 + PZ, 3.4, 360 + k, tilt=22.0)
    for k, (x, y, hh) in enumerate(((-52.0, -178.0, 18.0), (-72.0, -150.0, 21.0), (-98.0, -122.0, 20.0))):
        crys(B, "outer_cavity", x, y, Z_TER, 8, hh * 0.45, hh, 4.0, 370 + k, tilt=24.0)

    # ---------------- 床の光の線: 制圧エリアの縁 2 本 = ZONE（制圧の光・状態で色が変わる）/ 遮蔽の輪・闘技場の縁 = 白（GLOW_W）
    B.glow_arc(0, 0, r_out, 0, 360, Z_ARENA, w=0.6, mat="ZONE")
    B.glow_arc(0, 0, r_in + 0.6, 0, 360, Z_ARENA, w=0.4, mat="ZONE")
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
    # 🔴 C-2N-F: 滝 = 台地の縁から落ちていた水 = 地面と一緒に取り除く（種類 "ground" の PX・ビット 8192 を切ると戻る）
    with B.slot("ground", mode="render", record=False):
        for ang in (15.0, 45.0, 75.0):
            x, y = th(227, ang)
            B.waterfall(x, y, -2.0, Z_CLOUD, 10.0, ang + 90.0, sym="xy")
    # 🔴 C-2N-D: 縁の岩場 = 置く物（CC_RimRock_01〜04・種類・向き・大きさは export が乱数で決める = 同じ形の並びを出さない）。ROCK は当たりでない類
    B.rim_ring(226, 32, (14, 45), (-2, 18), (16, 30), (12, 22), Z_CLOUD, seed=21, tiers=2, mat="ROCK", sym="xy", slot="rim_rock")
    B.rim_ring(226, 20, (45, 105), (-8, 14), (20, 36), (16, 28), Z_CLOUD, seed=22, tiers=2, mat="ROCK", sym="xy", slot="rim_rock")
    B.rim_ring(226, 16, (200, 700), (-10, 30), (10, 20), (8, 16), Z_CLOUD, seed=24, tiers=1, mat="ROCK", sym="xy", slot="rim_rock")
    B.rim_out = rim_crys(B, 226, 32, (20, 70), (14, 26), (5, 8), seed=23, z=4.0, skip_axes=(0, 90, 180, 270), sym="xy")
    # 🔴 C-2N-E: 縁の崖・岩の配置の材料（cc_slots.resolve が読む）= 台地の半径・滝の角（滝の前に岩を置かない）
    B.rim_meta = {"plateau_r": 226.0, "falls_deg": [15.0, 45.0, 75.0, 105.0, 135.0, 165.0], "rim_rocks": 44}
    # 🔴 C-2N-E: 遠景の巨大構造 CC_GIANT_MACHINE_01（候補・Ric が選ぶ = 既定 OFF）= 方位 120° / 240°・3.5km（発注の R12）。
    #   発注の比率 1.7 : 0.45 : 1 に対し資産は 0.775 : 0.272 : 1（縦長）= 形は変えず高さ 900m に合わせる（幅 ≒ 700m）。リングの面を盤面へ向ける
    for az_ in (120.0, 240.0):
        ca_, sa_ = math.cos(math.radians(az_)), math.sin(math.radians(az_))
        yaw_ = math.degrees(math.atan2(-ca_, sa_))    # 資産の奥行きの軸（glTF の Z = 局所の v）を盤面へ向ける
        B.add_slot("giant", "CC_GIANT_MACHINE_01", 3500.0 * ca_, 3500.0 * sa_, -120.0, yaw_, 0.0, 0.0, 900.0, az=az_)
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
    lines.append("[C2NC-CORE] コア = 山 高さ %.1fm（闘技場の床から）・幅 %.1f / %.1fm・底 ÷ 高さ %.2f・三角形 %d ｜ 足元の半径 r %.1f・🔴 床から 1.2m より下の最も外 r %.2f %s ｜ 足元 ÷ 外環の外縁（440.8m）= %.1f%%" % (
        cm["height"], cm["width_x"], cm["width_y"], cm["ratio"], cm["tris"], R_FOOT, cm["foot_low_r"],
        "✅" if cm["foot_low_r"] <= R_FOOT else "🔴 環に出る", 100.0 * 2 * R_FOOT / 440.8))
    same, mir, ncl = rep_pairs(B.crys_shapes)
    lines.append("[C2NC-REP] 結晶の群れ %d（写しを含む）｜ 同じ形の対（記述子の差 ≤ 2%%）%d・うち鏡像（青と赤 = MIRROR_Y_KINDS）%d・🔴 鏡像でない同じ形 %d" % (ncl, same, mir, same - mir))
    B.rep_counts = {"clusters": ncl, "same": same, "mirror": mir}
    lines += pos_and_float(B)
    ts = CG.TIP_STATS
    lines.append("[C2NC-TIP] 先端の規則（先端 ≥ 2.6 × 肩の半径）が長くした結晶 %d / %d 本（%.0f%%）・平均 +%.2fm（長くした物だけ）" % (
        ts["lengthened"], ts["n"], 100.0 * ts["lengthened"] / max(1, ts["n"]), ts["gain"] / max(1, ts["lengthened"])))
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
    B.c2nb = {"core_h": core_h, "core": cm, "r_in": r_in, "r_out": r_out, "r_cov": r_cov, "reach": reach, "zone_w": r_out - r_in,
              "z_arena": Z_ARENA, "ringA": ringA, "ringB": ringB, "state": state, "mark_mode": mark_mode,
              "n_outer_arch": n_outer_arch, "zone_area_formula": math.pi * (r_out ** 2 - r_in ** 2),
              "parapet": {"a0": pa0, "a1": pa1, "n": n_par, "L": L_par, "frac": par_frac, "len_total": n_par * L_par},
              "sub_cov": SUB_COV}
    B.outer_info = {"piers": 0, "beams": 0, "beam_len": 0.0, "spans": 0, "arc_deg": 0.0, "top_area": 0.0}   # 外の廃墟の弧は無い（外環 = 走れる土手道）
    # export_ue.py（CC の建てる道具）が読む値: 制圧エリアの外 / 内の縁・コアの台の半径・落下の高さ
    B.zone_r, B.zone_r_in, B.core_base_r, B.fall_z = r_out, r_in, r_in, -10.0
    B.loop_arena_r = (40.5, 41.0, 47.5, 47.0, 40.0)        # 坂の周回の闘技場の弧（遮蔽 r 43〜45 とコアの台 r 38 から 2.4m 以上）
    return B


def build():
    return make()


# ---------------------------------------------------------------- 🔴 C-2N-C: 置き方の主張に計器を付ける（敵対的レビュー 8 で「位置は C-2N-B のまま」が偽だった = 計器が無かった）
SUPPORT_SKIP = ("CRYSTAL", "CORE", "GLOW_A", "GLOW_B", "GLOW_W", "GLOW_V", "MARK", "MARK2", "ZONE", "CLOUD", "WATER", "MARKER")


def _ground_index(B, cell=4.0):
    """支えになる形（結晶・光・雲・水を除く全部の類）の三角形を xy の格子へ"""
    idx = {}
    tris = []
    for cls, m in B.M.items():
        # 🔴 C-2N-F: 取り除いた地面（PX_GROUND_* = 既定で無い）と霧の面（PXA_MIST_*）は支えに数えない（黙って合格にしない）
        if cls in SUPPORT_SKIP or cls.startswith("PX_GROUND_") or cls.startswith("PXA_MIST_"):
            continue
        P, I = m.P, m.I
        for t in range(0, len(I), 3):
            a, b, c = P[I[t]], P[I[t + 1]], P[I[t + 2]]
            k = len(tris)
            tris.append((a, b, c))
            x0, x1 = min(a[0], b[0], c[0]), max(a[0], b[0], c[0])
            y0, y1 = min(a[1], b[1], c[1]), max(a[1], b[1], c[1])
            for gx in range(int(math.floor(x0 / cell)), int(math.floor(x1 / cell)) + 1):
                for gy in range(int(math.floor(y0 / cell)), int(math.floor(y1 / cell)) + 1):
                    idx.setdefault((gx, gy), []).append(k)
    return idx, tris, cell


def _ground_below(gi, x, y, zmax):
    """(x, y) の真下で zmax 以下の最も高い面の z（無ければ None）"""
    idx, tris, cell = gi
    best = None
    for k in idx.get((int(math.floor(x / cell)), int(math.floor(y / cell))), ()):
        a, b, c = tris[k]
        d = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(d) < 1e-12:
            continue
        l1 = ((b[1] - c[1]) * (x - c[0]) + (c[0] - b[0]) * (y - c[1])) / d
        l2 = ((c[1] - a[1]) * (x - c[0]) + (a[0] - c[0]) * (y - c[1])) / d
        l3 = 1.0 - l1 - l2
        if min(l1, l2, l3) < -1e-6:
            continue
        z = l1 * a[2] + l2 * b[2] + l3 * c[2]
        if z <= zmax and (best is None or z > best):
            best = z
    return best


def _ground_above(gi, x, y, zlo, zhi):
    """(x, y) の真上 zlo〜zhi に支えの面があるか（= 根元が形の中に埋まっている）"""
    idx, tris, cell = gi
    for k in idx.get((int(math.floor(x / cell)), int(math.floor(y / cell))), ()):
        a, b, c = tris[k]
        d = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(d) < 1e-12:
            continue
        l1 = ((b[1] - c[1]) * (x - c[0]) + (c[0] - b[0]) * (y - c[1])) / d
        l2 = ((c[1] - a[1]) * (x - c[0]) + (a[0] - c[0]) * (y - c[1])) / d
        l3 = 1.0 - l1 - l2
        if min(l1, l2, l3) < -1e-6:
            continue
        z = l1 * a[2] + l2 * b[2] + l3 * c[2]
        if zlo < z <= zhi:
            return True
    return False


def pos_and_float(B):
    """[C2NC-POS] 群れの置き場が C-2N-B と同じか（錨 = crys の引数・縁の結晶の点）/ [C2NC-FLOAT] 結晶の根元が地面に乗っているか"""
    import contextlib
    import io as _io
    import design_c2nb as CB
    with contextlib.redirect_stdout(_io.StringIO()):
        Bb = CB.make(routes=False)
    ka = sorted((c["kind"], round(c["x"], 2), round(c["y"], 2), round(c["z"], 2)) for c in Bb.crys)
    kc = sorted((c["kind"], round(c["x"], 2), round(c["y"], 2), round(c["z"], 2)) for c in B.crys)
    ra = sorted((round(x, 2), round(y, 2)) for x, y in Bb.rim_out)
    rc = sorted((round(s_["x"], 2), round(s_["y"], 2)) for s_ in B.crys_shapes if s_["kind"] == "rim")
    d_anchor = len(set(ka) ^ set(kc))
    d_rim = len(set(ra) ^ set(rc))
    ok = (d_anchor == 0 and d_rim == 0)
    out = ["[C2NC-POS] 群れの置き場（C-2N-B との違い）: 群れの錨 %d / %d・縁の結晶の点 %d / %d（C-2N-B %d か所 / C-2N-C %d か所）%s" % (
        d_anchor, len(kc), d_rim, len(rc), len(ra), len(rc), " ✅" if ok else " 🔴 置き場が変わった")]
    gi = _ground_index(B)
    # 🔴 C-2N-F: 地面を取り除いた = 段丘（−14m）に立っていた群れの根元は霧の面（z = MIST の上面）の中へ沈む。霧は支えでなく「見えの床」= 別に数えて名指し（黙って合格にしない）
    mist = getattr(B, "mist", None)
    n_root = n_float = n_none = n_mist = 0
    bad, in_mist = [], set()
    for s_ in B.crys_shapes:
        z0 = s_["z"]
        worst = 0.0
        for (x, y, r0) in s_["roots"]:
            n_root += 1
            if _ground_above(gi, x, y, z0 + 0.5, z0 + 6.0):
                continue            # 根元が形の中に埋まっている（柱の頂・岩の中）= 乗っている
            g = _ground_below(gi, x, y, z0 + 0.5)
            bot = z0 - (0.35 * r0 + 0.05)          # 埋めた根元の下端
            if mist and math.hypot(x, y) <= mist["r"] and bot <= mist["z"] + 0.30 and (g is None or g < mist["z"]):
                n_mist += 1                        # 根元の下端が霧の面の下（≤ +0.30m）= 霧の中に立つ
                in_mist.add((s_["kind"], round(s_["x"], 1), round(s_["y"], 1)))
                continue
            if g is None:
                n_none += 1
                worst = max(worst, 99.0)
                continue
            gap = bot - g                          # 埋めた根元の下端 − 地面（正 = 浮いている）
            if gap > 0.30:
                n_float += 1
                worst = max(worst, gap)
        if worst > 0.0:
            bad.append((round(worst, 2), s_["kind"], round(s_["x"], 1), round(s_["y"], 1)))
    bad.sort(reverse=True)
    worst_txt = ""
    if bad:
        worst_txt = "（悪い順: " + "・".join("%s (%.1f, %.1f) %s" % (k_, x_, y_, ("支え無し" if w_ >= 99 else "%.2fm" % w_)) for w_, k_, x_, y_ in bad[:8]) + "）"
    out.append("[C2NC-FLOAT] 結晶の根元 %d 本: 浮く（埋めた根元の下端が地面より 0.30m 以上上）%d 本・真下に支えが無い %d 本 ｜ 浮く根元のある群れ %d %s%s" % (
        n_root, n_float, n_none, len(bad), "✅" if not bad else "🔴", worst_txt))
    if mist:
        kinds_m = {}
        for k_, _x, _y in in_mist:
            kinds_m[k_] = kinds_m.get(k_, 0) + 1
        out.append("[C2NF-MIST] 地面を取り除いた後、霧の面（z %.2f・r %.0f）の中に立つ根元 %d 本・群れ %d（%s）= 地面の代わりは霧（支えでなく見えの床・Ric が確認部屋で見る = RUNBOOK M3）" % (
            mist["z"], mist["r"], n_mist, len(in_mist), "・".join("%s %d" % kv for kv in sorted(kinds_m.items())) or "なし"))
    B.pos_float = {"anchor_diff": d_anchor, "rim_diff": d_rim, "roots": n_root, "float": n_float, "none": n_none, "bad": bad,
                   "mist_roots": n_mist, "mist_clusters": sorted(in_mist)}
    return out
