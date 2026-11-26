# -*- coding: utf-8 -*-
"""β F3（Ric 2026-11-26・docs/81 §000・STATE [F2-1]）: 置かれた部品の「組んだ下書き」= 🔴 既定は切（今のゲームの見えと当たりは前のまま）。export_ue が呼ぶ。

  種類（cc_slots.KINDS が真実源・ビット = xgear.CCKitAsset）:
    s9_halo   = 2^27（134217728）: ハローの 8 区間 = 支柱 32（H1 の写し CC_HALO_PILLAR_01_STR = 軸の帯だけ縦に伸ばした 6 × 6 × 22 m）
                + 🔴 途切れ目 8 = 今の梁（CC_BEAM_01 / 02）を延ばして繋ぐ（Ric 2026-11-26 03:09 = H2 CC_HALO_SPAN_01 は高さ・厚み・上の形が合わない = 棚）:
                  列ごとに途切れ目の両側の端の梁 1 本ずつ + 途切れ目 を同じ梁で並べ直す（1 本の倍率 0.85〜1.21・端の梁はこのビットが入なら隠す）+ 胸壁の段（CC_RAIL）を
                  同じ間隔で + 梁の上の光の線（PXA_S9_HALO_GLOW_W）+ 結晶（途切れ目の真ん中に 1 群れ・v2 の類 S9_CRYS2 = 面の表の末尾）
                + 🔴 梁の当たりの箱（halo_col = 入にしたときに出ている梁 1 本に 1 箱 = 18 が置き・
                C++ がこのビットが入のときだけ当たりを有効にする・機体だけを止める = 物の種類 Destructible・Pawn だけ Block = カメラの柱と同じ作り = 弾〔物の種類の問い〕・
                Visibility・カメラは抜ける。🔴 監査役 2026-11-26 X-1 で直した = 前の案〔BlockAll から Visibility と Camera を外す〕は物の種類 WorldStatic のまま = 弾も止めた）。
                前の柱（halo_pier・s2_halo・pylon の資産・仮の形・資産のときの手続き）= このビットが入なら隠す（CCK_PXOFF_134217728・当たりは前のまま）
    s9_bridge = 2^26（67108864）: 可動橋の閂 E13（4 節 × 2 = 8・◎ 台の側の面）+ 落とし口の襟 E14（4 角 × 4 口 = 16・葉と回る）
    s9_plinth = 2^28（268435456）: サブ拠点の台座 E2（中州 2・◎ 縦の 8 面・上面）
  色 = 種類の類（BRIDGE = 梁と同じ・PH_STONE / PH_SOLID = 可動橋の部品と同じ）の色へ「テクスチャの平均 → 表の色」で合わせる（18 の make_asset_mat = 白い部品も同じ淡い灰紫へ）。
  🔴 途切れ目の下を通る余裕 = 並べ直した梁の下（前の梁と同じ z 7.65〜7.84）− 足跡の下の道 ≥ 8.9 m（Ric 2026-11-26「余裕（8.9〜10 m）は保つ」）。
  （前の案 = H2 を梁と同じ 4.35 m の高さで弦に置いた = 2026-11-26 03:00 のビルド f3_build1・画 P11_2 = Ric が見て外した）
"""
import math
import os
import sys

import numpy as np

KIT = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(KIT)))
sys.path.insert(0, os.path.join(REPO, "tools"))
sys.path.insert(0, os.path.join(REPO, "tools", "c2n", "designer"))
import cc_stage2 as S2  # noqa: E402
import cc_stage5 as S5  # noqa: E402

K_HALO, K_BRIDGE, K_PLINTH = "s9_halo", "s9_bridge", "s9_plinth"
BIT_HALO, BIT_BRIDGE, BIT_PLINTH = 134217728, 67108864, 268435456
KEY_PILLAR, KEY_SPAN = "CC_HALO_PILLAR_01_STR", "CC_HALO_SPAN_01"
KEY_BAR, KEY_COLLAR, KEY_PLINTH = "CC_TB_BAR_01", "CC_TB_HATCH_COLLAR_01", "CC_RELIC_PLINTH_01"

# ---- ハロー（設計の数 = design_default.HALO_ARCS・梁 = 置いた CC_BEAM_01 / 02 の実物）
PILLAR_W, PILLAR_H = 6.0, 22.0          # H1 = 6 × 6 × 22 m（docs/81 §000）
PILLAR_TOP = 8.0                        # 頂 = 梁の下（z 7.65〜7.84）へ食い込ませる（継ぎ目を隠す）→ 底 z −14.0（雲の層 −9.3 の下）
PILLAR_BOTTOM_MAX = -10.5               # 底はこれより下（雲の下 = 浮いて見えない）
SPAN_TOP, SPAN_BOT = 12.0, 7.65         # 繋ぎの上面 = 梁の上面・下 = 梁の下（余裕を保つ）
SPAN_W = 6.6                            # 厚み = 梁の 2 列（r 74.70〜81.30 = 内 76.35 ± 1.65・外 79.65 ± 1.65）
SPAN_R = 78.0                           # 繋ぎの芯の半径（梁の 2 列の真ん中）
SPAN_OVERLAP = 0.8                      # 端を梁の端へ食い込ませる長さ（片側）= 弦と放射の端の角のすき間を隠す
CLEAR_MIN = 8.9                         # 途切れ目の下の道 → 当たりの箱の下の余裕の下限（前の梁の下と同じ = Ric 2026-11-26）
# 🔴 Ric 2026-11-26 03:09（frame_89_hS_B を見て）: H2 は両側の梁と高さ・厚み・上の形が合わない = 使わない（棚・消さない）→ 今の梁を延ばして途切れ目を繋ぐ
S_MIN, S_MAX = 0.85, 1.22               # 並べ直す梁 1 本の長さの倍率（両側の梁の長さの平均に対して）= 「1 本の伸ばしは 1.2 倍くらいまで（胸壁の段・彫り・結晶が潰れない範囲）」
FILL_KEY = "CC_BEAM_01"                 # 途切れ目を繋ぐ梁の種類（下の面が高い方 = 下を通る余裕 ≥ 8.9 m を保つ）
NF_KEY = {"CC_BEAM_01": "CC_BEAM_01_NF", "CC_BEAM_02": "CC_BEAM_02_NF"}      # 足（受けの石）を平らにした写し（tools/cc_kit_derive.py）
NF_SWAP = {"CC_BEAM_02": "CC_BEAM_01_NF"}   # 🔴 02 の足は底の無い筒 = 平らにすると梁の下面に穴（材は片面）→ 入にしたときは 01 の平らな写しへ替える（02_NF は作るが使わない）
KEY_FOOT = "CC_BEAM_01_FOOT"            # 01 の左の足だけの写し = 支柱の頂の中心へ置く受けの石
CORBEL_TOP_BAND = 0.05                  # 支柱の頂の実寸を測る帯（頂から m）= 頂の縁の面取りの下（頂から 2 cm は 5.8 × 5.5 m・5 cm で 5.85 × 5.93 m）
CORBEL_EDGE = 0.06                      # 受けの石の外の面を頂の縁から内へ（m）
CORBEL_GAP_HALF = 0.03                  # 2 つの受けの石の間（芯の線の片側・m）
RAIL_SPACING = 5.2                      # 胸壁の段（CC_RAIL）の区画 m = 設計の rail の置き方（design_c2nc の 5.2）
# 🔴 β 夜 追記（Ric 2026-11-26 22:05「途切れ目を繋ぐために足した梁の上に乗っている結晶を消す・元からある梁の上の結晶は今のまま残す」）:
#    途切れ目の真ん中の結晶の群れ 8（類 S9_CRYS2・143 本・当たり無し）を出さない。元の梁の上の結晶（halo_top = 弧の内の角 194・207.9・221.5・250.7° と写し）は設計の側 = 触れない。
#    戻す = True（content を建て直す）。光の線（PXA_S9_HALO_GLOW_W）は残す
GAP_CRYSTALS = False
CRYS_SEED, CRYS_SIZE, CRYS_DENSITY, CRYS_REACH = 391, 8.0, 6.0 / 7.0, 2.2      # 途切れ目の上の結晶 = halo_top と同じ作り（群れ 6 本 → 密度 6/7・大きさ 8・広がり 2.2）・種は新しい
S9_SHELF = {KEY_SPAN: "H2 = 両側の梁と高さ・厚み・上の形が合わない（Ric 2026-11-26 03:09・frame_89_hS_B）= 使わない。conform と UE の取り込みは残す（消さない）"}

# ---- 可動橋（design_c2p.add_bridge の閂 BR_<名>_BAR = 台の側 hinge + rhat × 0.6・厚 0.8 × 長 tb_w + 4 × 高 1.2）
BAR_PIECE = (3.5, 0.8, 1.2)             # E13 = 3.5 × 0.8 × 1.2 m（docs/81 §000）× 4 節
BAR_OFF = (-5.25, -1.75, 1.75, 5.25)    # 4 節の芯（横の位置・長さ 14 m = tb_w 10 + 4）
COLLAR_ARM, COLLAR_H = 2.0, 1.0         # E14 = 2 × 2 × 1 m（腕 2 m・高さ 1 m）= 床板の下面で落とし口の 4 つの角を巻く

# ---- 台座（design_c2p.add_isle = PH_SOLID の八角柱 r 3.0・高 1.2・頂点の角 0° + 45°k）
E2_SXY = 5.683                          # 面を当たりの面の間 5.54 m へ（tools/look/c4h/c4h9/e2_accept.py の「各軸」の置き方 = 2026-11-26 の数）
E2_H, E2_SINK = 2.4, 1.2                # 全高 2.4 m・下 1.2 m を床に沈める（Ric 2026-11-26）
E2_APO = 3.0 * math.cos(math.pi / 8)    # 当たりの面までの距離 2.772 m
BAND_LO, BAND_HI = 0.15, 1.01           # 機体の高さの帯（床 +0.15〜+1.01 m = cc_face_fit）
TOL_CM, MEAN_CM = 10.0, 5.0

# 前の柱の見え（このビットが入なら隠す）= 種類（資産のインスタンス）と類（仮の形・資産のときの手続き・重なる飾り）
HIDE_KINDS = ("halo_pier", "s2_halo", "pylon")
HIDE_CLASSES = ("PX_HALO_PIER_GUNMETAL", "PX_HALO_PIER_PIER", "PX_HALO_PIER_TRIM", "PX_PYLON_GUNMETAL", "PX_PYLON_TRIM", "PXA_PYLON_TRIM", "PXD_PYLON_CRYSTAL")
PLINTH_HIDE_CLASSES = ("PXA_S5_TOWER_PH_SOLID",)      # 台座の八角の見え（s5_tower が入 = 既定のときの写し = 台座 2 つだけ）


def _u(v):
    n = math.sqrt(sum(c * c for c in v)) or 1.0
    return tuple(c / n for c in v)


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def _raster(B):
    return getattr(B, "_R", None) or B.raster()


def _walk_top(B, x, y):
    R = _raster(B)
    i, j = int((x - R["x0"]) / R["res"]), int((y - R["y0"]) / R["res"])
    if 0 <= i < R["nx"] and 0 <= j < R["ny"]:
        z = float(R["top"][j, i])
        return z if z > -1e8 else None
    return None


def _rect_samples(cx, cy, yaw_deg, L, T, step=0.5):
    c, s = math.cos(math.radians(yaw_deg)), math.sin(math.radians(yaw_deg))
    nu, nv = max(2, int(L / step) + 1), max(2, int(T / step) + 1)
    for a in np.linspace(-L / 2, L / 2, nu):
        for b in np.linspace(-T / 2, T / 2, nv):
            yield cx + a * c - b * s, cy + a * s + b * c


# ================================================================ ハロー
def halo(B, A, inst_before, lines, rep):
    import design_default as D
    out, col = [], []
    # ---- 支柱 32 = 橋脚 16（halo_pier の置き場）+ 端の柱 16（pylon の置き場）
    a = A[KEY_PILLAR]
    sx, sy, sz = PILLAR_W / a["L"], PILLAR_W / a["T"], PILLAR_H / a["H"]
    pts = [(s_["x"], s_["y"], "pier") for s_ in B.slots if s_["kind"] == "halo_pier"] + [(s_["x"], s_["y"], "pylon") for s_ in B.slots if s_["kind"] == "pylon"]
    z_bot = PILLAR_TOP - PILLAR_H
    assert z_bot <= PILLAR_BOTTOM_MAX, "🔴 F3: 支柱の底 %.2f が雲の層の下（%.1f）に届かない" % (z_bot, PILLAR_BOTTOM_MAX)
    n_walk = 0
    for k, (x, y, what) in enumerate(pts):
        ang = math.degrees(math.atan2(y, x))
        i = S5.inst_axes(K_HALO, KEY_PILLAR, "halo_pillar_%02d" % k, (x, y, z_bot + PILLAR_H / 2.0), (math.cos(math.radians(ang)), math.sin(math.radians(ang)), 0.0),
                         (0.0, 0.0, 1.0), sx, sy, sz)
        out.append(i)
        # 足跡（6 × 6）の下に走れる面があるか（支柱の高さの帯 = 底〜頂）
        for (px, py) in _rect_samples(x, y, ang, PILLAR_W, PILLAR_W):
            zt = _walk_top(B, px, py)
            if zt is not None and z_bot - 0.5 <= zt <= PILLAR_TOP + 0.5:
                n_walk += 1
    rep["pillars"] = {"n": len(out), "pier": sum(1 for p in pts if p[2] == "pier"), "pylon": sum(1 for p in pts if p[2] == "pylon"),
                      "scale": [sx, sy, sz], "z": [z_bot, PILLAR_TOP], "walk_cells": n_walk}
    lines.append("[S9-HALO] 支柱 %d（橋脚の置き場 %d + 端の柱の置き場 %d）= %s × %.3f / %.3f / %.3f（6 × 6 × 22 m）・z %.2f〜%.2f（梁の下 7.65〜7.84 へ食い込む・底は雲の層の下）"
                 "・足跡（6 × 6・0.5 m の格子）の下の走れる面 %d 点 %s"
                 % (len(out), rep["pillars"]["pier"], rep["pillars"]["pylon"], KEY_PILLAR, sx, sy, sz, z_bot, PILLAR_TOP, n_walk, "✅" if n_walk == 0 else "🔴"))
    if n_walk:
        raise SystemExit("🔴 F3: 支柱の足跡が走れる面に掛かる（%d 点）= 建てない" % n_walk)
    # ---- 🔴 途切れ目 8 = 今の梁を延ばして繋ぐ（Ric 2026-11-26 03:09 = H2 は使わない・棚）。列（内 r 76.35・外 r 79.65）ごとに、途切れ目の両側の端の梁 1 本ずつ + 途切れ目 を
    #      同じ梁で並べ直す（両側の梁の長さの平均に最も近い本数・1 本の倍率 S_MIN〜S_MAX = 胸壁の段・彫り・結晶が潰れない範囲）。端の梁 2 本はこのビットが入なら隠す（CCK_PXOFF）。
    #      向きと種類（01 / 02）は両側の端の梁を交互に写す。断面（厚み・高さ）と高さ z は写した梁のまま。並べ直した梁の上の胸壁の段（CC_RAIL）は前のまま
    arcs = sorted(D.HALO_ARCS)
    gaps = []
    for k in range(len(arcs)):
        g0, g1 = arcs[k][1], arcs[(k + 1) % len(arcs)][0] + (360.0 if k == len(arcs) - 1 else 0.0)
        gaps.append((k, g0, g1))
    beams = [i for i in inst_before if i["kind"] == "beam"]
    rows = {}
    for i in beams:
        r_ = round(math.hypot(i["x"], i["y"]), 2)
        rows.setdefault(r_, []).append(i)
    assert len(rows) == 2, "🔴 F3: 梁の列が 2 でない（%s）" % sorted(rows)

    def _ang(i):
        return math.degrees(math.atan2(i["y"], i["x"])) % 360.0

    def _arc_of(a_):
        for k_, (a0_, a1_) in enumerate(arcs):
            if a0_ - 1e-6 <= a_ <= a1_ + 1e-6:
                return k_
        return None

    def _sec(i, r_):
        """梁 1 本の区画（弧の n 等分）の角の幅 = その弧の梁の芯の間隔"""
        k_ = _arc_of(_ang(i))
        n_ = sum(1 for j in rows[r_] if _arc_of(_ang(j)) == k_)
        return (arcs[k_][1] - arcs[k_][0]) / max(1, n_)
    replaced, fill, frows = [], [], []
    for r_, lst in sorted(rows.items()):
        for (k, g0, g1) in gaps:
            left = max((i for i in lst if _arc_of(_ang(i)) == k), key=_ang)
            right = min((i for i in lst if _arc_of(_ang(i)) == (k + 1) % len(arcs)), key=lambda i: (_ang(i) - g1) % 360.0)
            wl, wr = _sec(left, r_), _sec(right, r_)
            t0 = _ang(left) - wl / 2.0
            t1 = _ang(right) + (360.0 if _ang(right) < _ang(left) else 0.0) + wr / 2.0
            Rdeg = t1 - t0
            Lref = (wl + wr) / 2.0
            best = None
            # 🔴 伸ばす側（1.0〜S_MAX）を先に選ぶ（Ric「1 本の伸ばしは 1.2 倍くらいまで・潰れない範囲」）。伸ばす側に無いときだけ縮める側（S_MIN〜1.0）の 1.0 に近い物
            for n_ in range(1, 8):
                s_ = Rdeg / (n_ * Lref)
                if 1.0 <= s_ <= S_MAX and (best is None or s_ < best[1]):
                    best = (n_, s_)
            if best is None:
                for n_ in range(1, 8):
                    s_ = Rdeg / (n_ * Lref)
                    if S_MIN <= s_ < 1.0 and (best is None or s_ > best[1]):
                        best = (n_, s_)
            if best is None:
                raise SystemExit("🔴 F3: 途切れ目 %d（列 r %.2f）を倍率 %.2f〜%.2f の同じ梁で並べられない（区間 %.1f°・梁 %.2f°）" % (k, r_, S_MIN, S_MAX, Rdeg, Lref))
            n_, s_ = best
            dth = Rdeg / n_
            # 🔴 並べ直す梁 = CC_BEAM_01 だけ（下の面 z 7.844 = 02 の 7.646 より 0.2 m 高い）: 外の列（r 81 の縁）の下の道は坂で z −1.12 まで上がる = 02 だと余裕 8.77 m < 8.9 m。
            #    断面と高さ z は同じ列の 01 の梁のまま。向き（彫りの面の内・外）は両側の端の梁を交互に写す
            proto = next(i for i in lst if i["key"] == FILL_KEY)
            for j in range(n_):
                side = left if j % 2 == 0 else right
                src = proto
                th = t0 + dth * (j + 0.5)
                ab = A[src["key"]]
                seg = math.radians(dth) * r_ * 1.035          # 区画の長さ × 1.035 = 継ぎ目を重ねる（今の梁と同じ = C-207 の直し）
                off = (float(side["yaw"]) - _ang(side)) % 360.0
                ni = dict(src)
                ni.pop("pxoff", None)
                ni.update({"kind": K_HALO, "name": "halo_fill_%d_%d_%d" % (k, int(r_), j), "x": r_ * math.cos(math.radians(th)), "y": r_ * math.sin(math.radians(th)),
                           "yaw": (th + off) % 360.0, "sx": seg / ab["L"]})
                fill.append(ni)
            for i in (left, right):
                if not any(i is q for q in replaced):
                    replaced.append(i)
            frows.append({"gap": k, "deg": ((g0 + g1) / 2.0) % 360.0, "row_r": r_, "gap_m": math.radians(g1 - g0) * r_, "region_m": math.radians(Rdeg) * r_,
                          "ref_m": math.radians(Lref) * r_, "n": n_, "scale": s_})
    # 🔴 Ric 2026-11-26 05:23（P11_5 を見て「受けの石は必ず支柱 H1 の頂に乗る・支柱の無い所には受けの石を出さない」）:
    #    支柱の間隔（7〜33 m）と梁の足の間隔（7〜8 m）が合わない = 継ぐ位置をずらすだけでは足が乗らない → 入にしたときの梁は全部「足を平らにした写し」（CC_BEAM_0x_NF = 原本は書かない）へ替え、
    #    受けの石は「01 の足だけの写し」（CC_BEAM_01_FOOT）を支柱 32 × 列 2 の頂の中心へ置く（ずれ 0 = 宙に浮く受けの石 0）。前の梁 48 本は全部このビットが入なら隠す
    for i in beams:
        i["pxoff"] = sorted(set(list(i.get("pxoff") or []) + [BIT_HALO]))
    keep = [b_ for b_ in beams if not any(b_ is q for q in replaced)]

    def _nf(i, name):
        ni = dict(i)
        ni.pop("pxoff", None)
        if i["key"] in NF_SWAP:
            # 🔴 2026-11-26 06:4x: CC_BEAM_02 の足は底の無い筒（下から見て足の内に下を向く面が無い）+ 体の下面は足の上の 15% だけ = 平らにすると下面に四角い穴が開く
            #    （材は片面 = 空が透ける）→ 01 の平らな写しへ替える。長さ = 前の梁のまま・断面と高さ = 同じ列の 01（並べ直した梁と同じ）
            k_nf = NF_SWAP[i["key"]]
            pr_ = next(j for j in rows[round(math.hypot(i["x"], i["y"]), 2)] if j["key"] == FILL_KEY)
            ni.update({"kind": K_HALO, "key": k_nf, "name": name, "sx": float(i["sx"]) * A[i["key"]]["L"] / A[k_nf]["L"], "sy": float(pr_["sy"]), "sz": float(pr_["sz"]),
                       "z": float(pr_["z"]) + (A[FILL_KEY]["H"] - A[k_nf]["H"]) * float(pr_["sz"]), "swapped_from": i["key"]})
            return ni
        k_nf = NF_KEY[i["key"]]
        # 頂を前と同じ高さへ（平らにした写しは底が体の下面 = 背が低い）: z + (元の高さ − 写しの高さ) × 倍率
        ni.update({"kind": K_HALO, "key": k_nf, "name": name, "sx": float(i["sx"]) * A[i["key"]]["L"] / A[k_nf]["L"],
                   "z": float(i["z"]) + (A[i["key"]]["H"] - A[k_nf]["H"]) * float(i["sz"])})
        return ni
    nf_keep = [_nf(i, "halo_nf_keep_%d" % k_) for k_, i in enumerate(keep)]
    fill = [_nf(i, i["name"] + "_nf") for i in fill]
    out += nf_keep + fill
    sw = [(i, j) for i, j in zip(keep, nf_keep) if j.get("swapped_from")]
    if sw:
        dtop = [(float(S5.world_tris(j).reshape(-1, 3)[:, 2].max()) - float(S5.world_tris(i).reshape(-1, 3)[:, 2].max())) * 100.0 for i, j in sw]
        rep["nf_swap"] = {"n": len(sw), "top_diff_cm": dtop, "deg": [math.degrees(math.atan2(i["y"], i["x"])) % 360.0 for i, _ in sw]}
        lines.append("[S9-HALO] 底の無い足の梁（%s）%d 本 → %s へ替えた（平らにすると下面に穴 = 材は片面）・方位 %s ｜ 頂の高さの差（替えた後 − 前の梁）%s cm"
                     % ("/".join(sorted(NF_SWAP)), len(sw), "/".join(sorted(set(NF_SWAP.values()))), " / ".join("%.1f°" % d for d in rep["nf_swap"]["deg"]),
                        " / ".join("%+.1f" % v for v in dtop)))
    # 受けの石 = 支柱ごとに 2 つ（梁の 2 列の下）。🔴 2026-11-26 06:0x の直し: 列の芯（r 76.35 / 79.65）に奥行き 3.25 m のまま置くと、2 つで 6.5 m = 支柱の頂（放射 ±2.93 m）から
    #    内と外へ 31 cm ずつはみ出していた（前の検査は放射に 0.40 m の許容を持っていた = 黙って甘い検査）→ 支柱の頂の実寸（下の帯で測る）の内へ収める:
    #    2 つを支柱の芯に対して対称に（芯の線で 2 × CORBEL_GAP_HALF 空ける・頂の縁から CORBEL_EDGE 内へ）・奥行きだけ倍率（足の形 = 01 の足のまま・長さと高さは列の梁の倍率）。
    #    頂 = 梁の体の下面（平らにした写しの底）+ 0.01 m 食い込む・底は支柱の頂（z 8.0）へ食い込む（前の足と同じ = 7.81）
    #    🔴 検査 = 許容なし: 受けの石の三角形の全部の点を支柱の座標（輪に沿う t・放射 r）へ写し、頂の実寸の内か + 底 ≤ 頂 + 上の梁の下面と接するか
    pil0 = out[0]
    Wp = S5.world_tris(pil0).reshape(-1, 3)
    th0 = math.atan2(pil0["y"], pil0["x"])
    band = Wp[:, 2] >= PILLAR_TOP - CORBEL_TOP_BAND
    t0_ = (Wp[band, 0] - pil0["x"]) * -math.sin(th0) + (Wp[band, 1] - pil0["y"]) * math.cos(th0)
    r0_ = (Wp[band, 0] - pil0["x"]) * math.cos(th0) + (Wp[band, 1] - pil0["y"]) * math.sin(th0)
    W_t = float(min(-t0_.min(), t0_.max()))
    W_r = float(min(-r0_.min(), r0_.max()))
    depth = W_r - CORBEL_EDGE - CORBEL_GAP_HALF
    af = A[KEY_FOOT]
    nf_rows = {}
    for i in nf_keep + fill:
        nf_rows.setdefault(round(math.hypot(i["x"], i["y"]), 2), []).append(i)
    nf_bot = {id(i): float(S5.world_tris(i).reshape(-1, 3)[:, 2].min()) for i in nf_keep + fill}
    corbels, ctab = [], []
    for (px_, py_, what_) in pts:
        th = math.atan2(py_, px_)
        th_p = math.degrees(th) % 360.0
        tvec, rvec = (-math.sin(th), math.cos(th)), (math.cos(th), math.sin(th))
        pr_ = None
        cs_ = []
        for side, (r_, lst) in zip((-1.0, 1.0), sorted(rows.items())):
            pr_ = next(i for i in lst if i["key"] == FILL_KEY)
            s_ = float(pr_["sz"])
            z_body = float(pr_["z"]) + (A[FILL_KEY]["H"] - A[NF_KEY[FILL_KEY]]["H"]) * s_
            hf = af["H"] * s_
            rc = side * (CORBEL_GAP_HALF + depth / 2.0)          # 支柱の芯からの放射の位置（内 = −・外 = +）
            cx, cy = px_ + rvec[0] * rc, py_ + rvec[1] * rc
            ci = S5.inst_axes(K_HALO, KEY_FOOT, "halo_corbel_%d_%d" % (int(th_p * 10), int(r_)), (cx, cy, z_body + 0.01 - hf / 2.0),
                              (tvec[0], tvec[1], 0.0), (0.0, 0.0, 1.0), s_, depth / af["T"], s_)
            corbels.append(ci)
            W = S5.world_tris(ci).reshape(-1, 3)
            tl = (W[:, 0] - px_) * tvec[0] + (W[:, 1] - py_) * tvec[1]
            rl = (W[:, 0] - px_) * rvec[0] + (W[:, 1] - py_) * rvec[1]
            # 上の梁（同じ列の平らにした写しのうち、受けの石の輪に沿う芯を長さの内に含む物）の下面との すき間（+ = 宙に浮いた梁・− = 受けの石が梁へ食い込む）
            ctn = (float(tl.min()) + float(tl.max())) / 2.0
            above = []
            for b_ in nf_rows.get(r_, []):
                bt = (b_["x"] - px_) * tvec[0] + (b_["y"] - py_) * tvec[1]
                bd = math.atan2(b_["y"], b_["x"]) - th
                bd = (bd + math.pi) % (2 * math.pi) - math.pi
                if abs(bd) < math.radians(20.0) and abs(bt - ctn) <= A[b_["key"]]["L"] * float(b_["sx"]) / 2.0:
                    above.append(nf_bot[id(b_)])
            gap_cm = (min(above) - float(W[:, 2].max())) * 100.0 if above else None
            cs_.append({"row_r": r_, "t0": float(tl.min()), "t1": float(tl.max()), "r0": float(rl.min()), "r1": float(rl.max()),
                        "bottom_z": float(W[:, 2].min()), "top_z": float(W[:, 2].max()), "gap_cm": gap_cm, "n_above": len(above)})
        tc = [(c["t0"] + c["t1"]) / 2.0 for c in cs_]
        rcn = [(c["r0"] + c["r1"]) / 2.0 for c in cs_]
        pair_off = math.hypot(sum(tc) / 2.0, sum(rcn) / 2.0) * 100.0
        t_off = max(abs(v) for v in tc) * 100.0
        margin = min(min(W_t - max(-c["t0"], c["t1"]), W_r - max(-c["r0"], c["r1"])) for c in cs_) * 100.0
        on_top = all(c["bottom_z"] <= PILLAR_TOP for c in cs_)
        touch = all(c["gap_cm"] is not None and c["gap_cm"] <= 0.5 for c in cs_)
        ok = margin >= 0.0 and on_top and touch
        ctab.append({"deg": th_p, "what": what_, "pair_off_cm": pair_off, "t_off_cm": t_off, "margin_cm": margin, "on_top": on_top, "touch": touch, "ok": ok, "rows": cs_})
    out += corbels
    # 🔴 陰性対照 = 05:23 のビルドの置き方（列の芯 r 76.35 / 79.65・奥行き 3.25 m = 倍率そのまま）を同じ検査に通す → 縁までの余りが − = 🔴 を返すこと（検査が効く）
    px_, py_, _w = pts[0]
    th = math.atan2(py_, px_)
    tvec, rvec = (-math.sin(th), math.cos(th)), (math.cos(th), math.sin(th))
    neg = []
    for r_, lst in sorted(rows.items()):
        s_ = float(next(i for i in lst if i["key"] == FILL_KEY)["sz"])
        cn = S5.inst_axes(K_HALO, KEY_FOOT, "neg", (r_ * math.cos(th), r_ * math.sin(th), 8.8), (tvec[0], tvec[1], 0.0), (0.0, 0.0, 1.0), s_, s_, s_)
        W = S5.world_tris(cn).reshape(-1, 3)
        rl = (W[:, 0] - px_) * rvec[0] + (W[:, 1] - py_) * rvec[1]
        tl = (W[:, 0] - px_) * tvec[0] + (W[:, 1] - py_) * tvec[1]
        neg.append(min(W_t - max(-float(tl.min()), float(tl.max())), W_r - max(-float(rl.min()), float(rl.max()))) * 100.0)
    rep["corbel_neg"] = {"margin_cm": neg}
    lines.append("[S9-CORBEL] 陰性対照（05:23 のビルドの置き方 = 列の芯・奥行き 3.25 m）: 縁までの余り %s cm → %s"
                 % (" / ".join("%+.1f" % v for v in neg), "外れた ✅（検査が効く）" if min(neg) < 0 else "🔴 外れない = 検査が効いていない"))
    if min(neg) >= 0:
        raise SystemExit("🔴 F3: 受けの石の検査の陰性対照が外れない")
    floating = sum(1 for c_ in ctab if not c_["ok"])
    rep["corbels"] = {"n": len(corbels), "floating": floating, "table": ctab, "pillar_top": {"half_r": W_r, "half_t": W_t, "band_m": CORBEL_TOP_BAND}, "depth": depth,
                      "pair_off_max_cm": max(c_["pair_off_cm"] for c_ in ctab), "t_off_max_cm": max(c_["t_off_cm"] for c_ in ctab), "margin_min_cm": min(c_["margin_cm"] for c_ in ctab),
                      "gap_max_cm": max(c["gap_cm"] for c_ in ctab for c in c_["rows"])}
    rc_ = rep["corbels"]
    lines.append("[S9-CORBEL] 受けの石 %d（支柱 %d × 2・%s・奥行き %.2f m = 倍率 ×%.3f）｜ 支柱の頂の実寸（頂から %.0f cm の帯）放射 ±%.3f・輪に沿う ±%.3f m ｜ 2 つの中心 ↔ 支柱の頂の中心のずれ 最大 %.1f cm・"
                 "輪に沿うずれ 最大 %.1f cm・頂の縁までの余り 最小 %.1f cm・上の梁の下面とのすき間 最大 %+.1f cm ｜ 宙に浮く受けの石 %d %s ｜ 梁 = 足を平らにした写し（前の梁 %d → 写し %d + 途切れ目 %d）= 梁の足 0"
                 % (len(corbels), len(ctab), KEY_FOOT, depth, depth / (af["T"] * float(pr_["sz"])), CORBEL_TOP_BAND * 100, W_r, W_t, rc_["pair_off_max_cm"], rc_["t_off_max_cm"],
                    rc_["margin_min_cm"], rc_["gap_max_cm"], floating, "✅" if floating == 0 else "🔴", len(beams), len(nf_keep), len(fill)))
    for c_ in sorted(ctab, key=lambda q: q["deg"]):
        lines.append("[S9-CORBEL-ROW] 支柱 %5.1f°（%s）: 中心のずれ %.1f cm・輪に沿う %.1f cm・縁までの余り %.1f cm・底 z %.2f / %.2f（頂 %.1f）・梁とのすき間 %+.1f / %+.1f cm %s"
                     % (c_["deg"], "橋脚の置き場" if c_["what"] == "pier" else "端の柱の置き場", c_["pair_off_cm"], c_["t_off_cm"], c_["margin_cm"], c_["rows"][0]["bottom_z"],
                        c_["rows"][1]["bottom_z"], PILLAR_TOP, c_["rows"][0]["gap_cm"], c_["rows"][1]["gap_cm"], "✅" if c_["ok"] else "🔴"))
    if floating:
        raise SystemExit("🔴 F3: 支柱の頂に乗らない受けの石 %d = 建てない" % floating)
    sc = [f_["scale"] for f_ in frows]
    rep["fill"] = {"rows": frows, "pieces": len(fill), "replaced": len(replaced), "scale": [min(sc), max(sc)]}
    lines.append("[S9-HALO] 途切れ目 %d × 列 2 = 両側の端の梁 1 本ずつ（%d 本 = このビットが入なら隠す）+ 途切れ目 を同じ梁 %d 本で並べ直した ｜ 1 本の倍率 %.3f〜%.3f（決まり %.2f〜%.2f）・"
                 "向きと種類は両側の端の梁を交互に・継ぎ目の重ね × 1.035 = 今の梁と同じ ｜ 🔴 H2（%s）は使わない = 棚（Ric 2026-11-26 03:09）"
                 % (len(gaps), len(replaced), len(fill), min(sc), max(sc), S_MIN, S_MAX, KEY_SPAN))
    for f_ in frows:
        lines.append("[S9-FILL] 途切れ目 %d（方位 %.1f°）列 r %.2f: 途切れ目 %.1f m + 両側の端の梁 = 区間 %.1f m ÷ 梁 %d 本（両側の平均 %.2f m）= 1 本 × %.3f"
                     % (f_["gap"], f_["deg"], f_["row_r"], f_["gap_m"], f_["region_m"], f_["n"], f_["ref_m"], f_["scale"]))
    # ---- 胸壁の段（CC_RAIL_01 / 02 = 梁の内と外の縁の石の列）を途切れ目の上にも同じ間隔で（設計の rail の置き方 = 区画 ≈ 5.2 m の芯・向き = 方位 + 90°）
    rails = [i for i in inst_before if i["kind"] == "rail"]
    rail_rows = {}
    for i in rails:
        rail_rows.setdefault(round(math.hypot(i["x"], i["y"]), 2), []).append(i)
    n_rail = 0
    for rr, lst in sorted(rail_rows.items()):
        keys = sorted({i["key"] for i in lst})
        proto = {k_: next(i for i in lst if i["key"] == k_) for k_ in keys}
        for (k, g0, g1) in gaps:
            n_ = max(1, int((rr * math.radians(g1 - g0)) // RAIL_SPACING))
            for j in range(n_):
                a_ = g0 + (g1 - g0) * (j + 0.5) / n_
                src = proto[keys[(j + k) % len(keys)]]
                ni = dict(src)
                ni.pop("pxoff", None)
                ni.update({"kind": K_HALO, "name": "halo_rail_%d_%d_%d" % (k, int(rr * 10), j), "x": rr * math.cos(math.radians(a_)), "y": rr * math.sin(math.radians(a_)),
                           "yaw": (a_ + 90.0) % 360.0})
                out.append(ni)
                n_rail += 1
    rep["rails"] = n_rail
    lines.append("[S9-HALO] 胸壁の段（CC_RAIL_01 / 02）を途切れ目の上へ %d 個（内と外の縁・区画 ≈ %.1f m・向き = 方位 + 90°・倍率は今の段と同じ）" % (n_rail, RAIL_SPACING))
    # ---- 下を通る余裕 = 途切れ目に掛かる梁の下 − その足跡の下の走れる面の最も高い所（前と同じ決まり ≥ 8.9 m）
    clear = []
    for (k, g0, g1) in gaps:
        zs, zb = [], []
        for i in fill:
            th = _ang(i)
            th2 = th + (360.0 if th < g0 - 180.0 else 0.0)
            if not (g0 - 6.0 <= th2 <= g1 + 6.0):
                continue
            W = S5.world_tris(i).reshape(-1, 3)
            zb.append(float(W[:, 2].min()))
            ab = A[i["key"]]
            for (px, py) in _rect_samples(i["x"], i["y"], float(i["yaw"]), ab["L"] * float(i["sx"]), ab["T"] * float(i["sy"])):
                pa = math.degrees(math.atan2(py, px)) % 360.0
                pa2 = pa + (360.0 if pa < g0 - 180.0 else 0.0)
                if not (g0 <= pa2 <= g1):
                    continue          # 途切れ目の角の範囲の床だけ（その外は前から梁の下 = 前の余裕のまま）
                z = _walk_top(B, px, py)
                if z is not None:
                    zs.append(z)
        zmax = max(zs) if zs else None
        clear.append({"gap": k, "deg": ((g0 + g1) / 2.0) % 360.0, "beam_bottom": min(zb) if zb else None, "floor_max": zmax,
                      "clear": (min(zb) - zmax) if (zb and zmax is not None) else None, "floor_n": len(zs)})
    rep["clear"] = clear
    cl = [c_["clear"] for c_ in clear if c_["clear"] is not None]
    lines.append("[S9-HALO] 途切れ目の下を通る余裕（並べ直した梁の下 − 足跡の下の道の最も高い所）%.2f〜%.2f m（決まり ≥ %.1f m）%s"
                 % (min(cl) if cl else float("nan"), max(cl) if cl else float("nan"), CLEAR_MIN, "✅" if cl and min(cl) >= CLEAR_MIN - 0.05 else "🔴"))
    if cl and min(cl) < CLEAR_MIN - 0.05:
        raise SystemExit("🔴 F3: 途切れ目の下の余裕 %.2f m が %.1f m を割る = 建てない" % (min(cl), CLEAR_MIN))
    # ---- 当たりの箱 = 入にしたときに出ている梁 1 本に 1 箱（前の梁のうち隠さない物 + 並べ直した梁）= 資産の外接の箱 × 倍率・梁の実物の高さ
    nb = 0
    for i in nf_keep + fill:
        ab = A[i["key"]]
        Lb, Tb = ab["L"] * float(i["sx"]), ab["T"] * float(i["sy"])
        W = S5.world_tris(i).reshape(-1, 3)
        c0 = W.min(0) + (W.max(0) - W.min(0)) / 2.0
        col.append({"name": "beam_%d" % nb, "cx": float(c0[0]), "cy": float(c0[1]), "z0": float(W[:, 2].min()), "z1": float(W[:, 2].max()),
                    "len": Lb, "thick": Tb, "yaw": float(i["yaw"]) % 360.0})
        nb += 1
    rep["col"] = {"beams": nb, "keep": len(nf_keep), "fill": len(fill), "n": len(col)}
    out += lanterns(B, A, nf_keep + fill, corbels, pts, gaps, lines, rep)      # 🔴 段 2（docs/80 §13.21）
    lines.append("[S9-HALOCOL] 当たりの箱 %d = 前の梁の写し %d + 並べ直した梁 %d（どちらも足を平らにした写し = 体だけ）｜ 機体だけを止める（物の種類 Destructible・Pawn だけ Block = 弾・Visibility・カメラは抜ける）・既定は有効（Ric 2026-11-26 = 組んだ下書きを既定に・切る = xgear.CCKitAsset から %d を引く）"
                 % (len(col), len(nf_keep), len(fill), BIT_HALO))
    return out, col


# ================================================================ ランタン（Ric 2026-11-26・docs/80 §13.21「平らにした足の代わりにランタンを吊るす・夜になってきたあたりで明かりが点く」）
#   部品 = halo/CC_HALO_LANTERN_01.glb（Ric 配置 = 琥珀の結晶の珠を暗い結晶の籠で包んだ形・上に吊るす輪）。当たりは付けない。ビット = ハロー（2^27）。
#   吊るす点 = 足を平らにした写し（CC_BEAM_01_NF）の記録 hooks（跡の中心・覆いの底）= 跡 1 つに 1 つ。支柱の頂（柱頭・受けの石）に近い跡には吊るさない（食い込む）。
#   跡の板は写しの側で覆ってある（tools/cc_kit_derive.py = 体の下面の写しを重ねる）= ランタンの無い跡も板は見えない。
KEY_LANTERN = "CC_HALO_LANTERN_01"
LANTERN_H = 1.9                         # 全高 m（珠の差し渡し ≈ 0.97 m）。途切れ目の下の道の余裕 10.83 − 1.9 ≈ 8.9 m（当たりは無い = 見えの余裕）
LANTERN_EMBED = 0.05                    # 吊るす輪の頭を覆いへ食い込ませる m（すき間を作らない）
LANTERN_PILLAR_CLEAR = 3.7              # 支柱の芯からこの内（m・水平）の跡には吊るさない = 柱頭（6 m 角）と受けの石に当たる
LANTERN_ORB_FRAC = 0.43                 # 珠の中心の高さ（底 0 → 頂 1 = tools/look/beta/board/n2_lantern_read.py の帯ごとの半径 = 0.30〜0.55 が最大）
LAMP = {"lum0": 0.085, "lum_k": 13.0, "warm0": 0.012, "warm_k": 28.0, "col": [1.0, 0.56, 0.17], "gain": 9.0, "base_k": 0.55}      # 珠だけを光らせる切り出し（線形の色）: 明るさ × 暖かさ（R − B）
LIGHT_PER_GAP = 1                       # 実際の点の光 = 途切れ目 1 つに 1 つ（道の真上のランタン）= 8。残りは発光の材だけ


def _world_pt(i, u, v, h):
    """資産の局所の点（glb の原点から u 長手・v 短手・h 上・m）→ 盤面の座標（S5.world_tris と同じ式）"""
    import numpy as np
    X, Y, Z = (np.array(q) for q in S5.ue_rot(float(i.get("pitch", 0.0)), -float(i["yaw"]), float(i.get("roll", 0.0))))
    W = (u * i["sx"]) * X + (v * i["sy"]) * Y + (h * i["sz"]) * Z + np.array([i["x"], -i["y"], i["z"]])
    return float(W[0]), float(-W[1]), float(W[2])


def lanterns(B, A, nf_beams, corbels, pillar_pts, gaps, lines, rep):
    import numpy as np
    import cc_kit_intake as KI
    hooks = {}
    for key in sorted({i["key"] for i in nf_beams}):
        js, _bn, _ = KI.read_glb(os.path.join(KI.OUT_SUB, key + "_ai.glb"))
        rec = (((js.get("extras") or {}).get("prismfall_derive") or {}).get("record") or {})
        hk = rec.get("hooks")
        if not hk:
            raise SystemExit("🔴 段 2: 写し %s に吊るす点の記録（hooks）が無い = tools/cc_kit_derive.py を先に（版 N2 以降）" % key)
        hooks[key] = hk
    al = A[KEY_LANTERN]
    s = LANTERN_H / al["H"]
    cb = [(float(W[:, 0].min()), float(W[:, 0].max()), float(W[:, 1].min()), float(W[:, 1].max()), float(W[:, 2].min()), float(W[:, 2].max()))
          for W in (S5.world_tris(c).reshape(-1, 3) for c in corbels)]
    out, tab, hook_err = [], [], 0.0
    n_scar = n_pillar = 0
    for bi, i in enumerate(nf_beams):
        Wb = S5.world_tris(i).reshape(-1, 3)
        zb = float(Wb[:, 2].min())
        for hi, (hx, hy, hz) in enumerate(hooks[i["key"]]):
            n_scar += 1
            wx, wy, wz = _world_pt(i, hx, hz, hy)
            # 🔴 式を推測で終えない: 吊るす点は梁の実物（世界の三角形）の外接の箱の内・高さは梁の底から 5 cm 以内
            inside = Wb[:, 0].min() - 0.01 <= wx <= Wb[:, 0].max() + 0.01 and Wb[:, 1].min() - 0.01 <= wy <= Wb[:, 1].max() + 0.01
            hook_err = max(hook_err, abs(wz - zb), 0.0 if inside else 9.0)
            dp = min(math.hypot(wx - px, wy - py) for (px, py, _w) in pillar_pts)
            if dp < LANTERN_PILLAR_CLEAR:
                n_pillar += 1
                tab.append({"beam": i["name"], "hook": hi, "x": wx, "y": wy, "z": wz, "what": "pillar", "pillar_m": dp})
                continue
            ztop = wz + LANTERN_EMBED
            yaw = (bi * 47.0 + hi * 90.0) % 360.0
            li = S5.inst_axes(K_HALO, KEY_LANTERN, "halo_lantern_%03d" % len(out), (wx, wy, ztop - LANTERN_H / 2.0), (math.cos(math.radians(yaw)), math.sin(math.radians(yaw)), 0.0),
                              (0.0, 0.0, 1.0), s, s, s)
            Wl = S5.world_tris(li).reshape(-1, 3)
            lb = (float(Wl[:, 0].min()), float(Wl[:, 0].max()), float(Wl[:, 1].min()), float(Wl[:, 1].max()), float(Wl[:, 2].min()), float(Wl[:, 2].max()))
            hit = sum(1 for c in cb if lb[0] < c[1] and lb[1] > c[0] and lb[2] < c[3] and lb[3] > c[2] and lb[4] < c[5] and lb[5] > c[4])
            zf = _walk_top(B, wx, wy)
            out.append(li)
            tab.append({"beam": i["name"], "hook": hi, "x": wx, "y": wy, "z": wz, "what": "lantern", "pillar_m": dp, "bottom": lb[4], "top": lb[5], "corbel_hit": hit,
                        "floor": zf, "clear": (lb[4] - zf) if zf is not None else None, "deg": math.degrees(math.atan2(wy, wx)) % 360.0, "r": math.hypot(wx, wy)})
    if hook_err > 0.05:
        raise SystemExit("🔴 段 2: 吊るす点が梁の実物と合わない（底からの差 / 箱の外 = %.3f m）= 局所の座標の写像を確かめる" % hook_err)
    lan = [t for t in tab if t["what"] == "lantern"]
    n_hit = sum(t["corbel_hit"] for t in lan)
    over = [t for t in lan if t["clear"] is not None]
    cmin = min((t["clear"] for t in over), default=None)
    # 実際の点の光 = 途切れ目ごとに、道（走れる面）の真上のランタンのうち途切れ目の芯にいちばん近い 1 つ
    lights = []
    for (k, g0, g1) in gaps:
        gc = ((g0 + g1) / 2.0) % 360.0
        cand = sorted(over, key=lambda t: min(abs(t["deg"] - gc), 360.0 - abs(t["deg"] - gc)))
        for t in cand[:LIGHT_PER_GAP]:
            if min(abs(t["deg"] - gc), 360.0 - abs(t["deg"] - gc)) <= (g1 - g0) / 2.0 + 6.0:
                lights.append({"x": t["x"], "y": t["y"], "z": t["bottom"] + LANTERN_H * LANTERN_ORB_FRAC, "gap": k})
    rep["lanterns"] = {"scars": n_scar, "n": len(lan), "pillar": n_pillar, "corbel_hit": n_hit, "over_floor": len(over), "clear_min": cmin, "scale": s, "height": LANTERN_H,
                       "tris_each": al.get("tris"), "lights": len(lights), "hook_err_m": hook_err, "table": tab}
    rep["lantern_lights"] = lights
    lines.append("[S9-LANTERN] 足の跡 %d（梁 %d × 2）→ ランタン %d・支柱の頂に近い跡（吊るさない・%.1f m の内）%d ｜ %s × %.3f（全高 %.1f m・珠 ≈ %.2f m）・頭を覆いへ %.0f cm 食い込ませる ｜ "
                 "吊るす点 ↔ 梁の実物の底 最大 %.1f cm ｜ 受けの石への食い込み %d %s ｜ 走れる面の真上のランタン %d・下の余裕（ランタンの底 − 床）最小 %s m ｜ 実際の点の光 %d（途切れ目ごとに道の真上の 1 つ）・残りは発光の材だけ"
                 % (n_scar, len(nf_beams), len(lan), LANTERN_PILLAR_CLEAR, n_pillar, KEY_LANTERN, s, LANTERN_H, LANTERN_H * 0.51, LANTERN_EMBED * 100, hook_err * 100, n_hit,
                    "✅" if n_hit == 0 else "🔴", len(over), ("%.2f" % cmin) if cmin is not None else "—", len(lights)))
    if n_hit:
        raise SystemExit("🔴 段 2: ランタンが受けの石に食い込む（%d）= 建てない" % n_hit)
    if cmin is not None and cmin < CLEAR_MIN - 0.05:
        raise SystemExit("🔴 段 2: ランタンの下の余裕 %.2f m が %.1f m を割る = 建てない（全高を下げる）" % (cmin, CLEAR_MIN))
    return out


def design_extra(B):
    """🔴 β F3: 書き出しの前に設計へ足す物（このビットが入のときだけ出る類）= 途切れ目の上の光の線（PXA_S9_HALO_GLOW_W）と結晶の群れの記録（B.s9_crys_recc → crystal_gen2 が
       面の表の末尾へ v2 の結晶を足す = 類 S9_CRYS2）。今の結晶（halo_top = 群れ 6 本・大きさ 8・広がり 2.2・傾き 28°）と同じ作りで、途切れ目の真ん中に 1 群れ
       （両側の結晶の間隔 13.5〜15.7° と同じ並び = 途切れ目の両側の結晶の間の真ん中）"""
    import design_default as D
    import crystal_gen as CG
    import cc_scenery_gen as G
    arcs = sorted(D.HALO_ARCS)
    lines = []
    tmp = G.Mesh("S9_CRYS_TMP")
    n_glow = 0
    mids = []
    # 🔴 glow_arc は置く物の文脈（_mesh）を通らずに類 self.M[mat] へ直に書く（2026-11-26 f3_build2 で既定の類 GLOW_W に 148 三角形が混ざった = 既定の見えが変わる）
    #    → PXA の類を先に作り（px_from = GLOW_W = 材・群れ・影は元の類）、その名前を mat に渡す = 書き出しが PXA・種類 s9_halo の類として扱う
    pxa = "PXA_%s_GLOW_W" % K_HALO.upper()
    if pxa not in B.M:
        B.M[pxa] = G.Mesh(pxa)
        B.px_from[pxa] = "GLOW_W"
    for k in range(len(arcs)):
        g0, g1 = arcs[k][1], arcs[(k + 1) % len(arcs)][0] + (360.0 if k == len(arcs) - 1 else 0.0)
        B.glow_arc(0, 0, 78, g0, g1, 12.0, w=1.2, mat=pxa)
        n_glow += 1
        mids.append(((g0 + g1) / 2.0) % 360.0)
    # 結晶: 北（赤の側 y > 0）と軸の上（東・西）を作り、南（青の側）は北の鏡像（halo_top = MIRROR_Y_KINDS = 陣営の公平・記録の sy = −1 = crystal_gen2 が同じ種の鏡像を組む）
    recc = []
    for k, md in enumerate(sorted(mids)):
        th = math.radians(md)
        y = 78.0 * math.sin(th)
        if y < -1e-6:
            continue
        rng = G.Rng(CRYS_SEED + 16 * k)
        n0 = len(getattr(tmp, "RECC", None) or [])
        CG.cluster(tmp, 78.0 * math.cos(th), y, 12.0, CRYS_SIZE, rng, opening=1.0, density=CRYS_DENSITY, tilt_max=28.0, roots=[], reach=CRYS_REACH, kind="halo_top")
        rc = tmp.RECC[n0]
        recc.append(rc)
        if y > 1e-6:
            recc.append(dict(rc, y=-rc["y"], sy=-1.0 * float(rc.get("sy", 1.0))))
    if not GAP_CRYSTALS:
        lines.append("[S9-EXTRA] 途切れ目の上の結晶の群れ %d を出さない（GAP_CRYSTALS = False・Ric 2026-11-26 22:05）" % len(recc))
        recc = []
    B.s9_crys_recc = recc
    lines.append("[S9-EXTRA] 途切れ目の上: 光の線 %d（GLOW_W・r 78・z 12・幅 1.2 = 梁の上の線と同じ）・結晶の群れ %d（halo_top と同じ作り・途切れ目の真ん中）= どちらもビット %d のときだけ"
                 % (n_glow, len(B.s9_crys_recc), BIT_HALO))
    for ln in lines:
        print(ln)
    return {"glow": n_glow, "crys": len(B.s9_crys_recc), "lines": lines}


# ================================================================ 可動橋（閂・落とし口の襟）
def bridge(B, A, lines, rep):
    dm = getattr(B, "_design_mod", None)
    assert dm is not None and hasattr(dm, "bridge_geom") and hasattr(dm, "P"), "🔴 F3: 設計の台本の道具（bridge_geom・P）を読めない"
    P = dm.P
    zr = float(dm.Z_ROAD)
    out = []
    ab, ac = A[KEY_BAR], A[KEY_COLLAR]
    bsx, bsy, bsz = BAR_PIECE[0] / ab["L"], BAR_PIECE[1] / ab["T"], BAR_PIECE[2] / ab["H"]
    assert abs(4 * BAR_PIECE[0] - (float(P["tb_w"]) + 4.0)) < 1e-6, "🔴 F3: 閂 4 節の長さが閂の箱（tb_w + 4）と違う"
    # 襟の局所の形: V 字の内の角（局所 u ≈ 0 の最も低い v）と腕の長さ（頂 → 先の外の縁）
    lt, e, _c = S2.local(KEY_COLLAR)
    V = np.asarray(lt, np.float64).reshape(-1, 3)
    mid = np.abs(V[:, 0]) <= 0.03 * e[0]
    v_in = float(V[mid, 1].min())
    v_apex = float(V[mid, 1].max())
    tip = V[np.abs(V[:, 0]) >= 0.47 * e[0]]
    arm = math.hypot(e[0] / 2.0, v_apex - float(tip[:, 1].max()))      # 腕の外の縁 = 外の角（頂）→ 先の外の角
    csx = csy = COLLAR_ARM / arm
    csz = COLLAR_H / ac["H"]
    rows_bar, rows_col = [], []
    for br in (getattr(B, "bridges", None) or []):
        nm = br["name"]
        g = dm.bridge_geom(br["ang"])
        rhat, that, hinge = g["rhat"], g["that"], g["hinge"]
        # ---- 閂 4 節（台の側 = +rhat の面が当たりの面 hinge + 1.0）
        for k, off in enumerate(BAR_OFF):
            c = (hinge[0] + rhat[0] * 0.6 + that[0] * off, hinge[1] + rhat[1] * 0.6 + that[1] * off, zr + BAR_PIECE[2] / 2.0)
            i = S5.inst_axes(K_BRIDGE, KEY_BAR, "bar_%s_%d" % (nm, k), c, (that[0], that[1], 0.0), (0.0, 0.0, 1.0), bsx, bsy, bsz)
            i["move"] = "%s_BAR" % nm        # C++ の閂の組（倒れ切ったら隠す）
            out.append(i)
            rows_bar.append(i)
        # ◎ 台の側の面 = 当たりの面 hinge + 1.0（rhat の向き）: 帯 床 +0.15〜+1.01 m・節ごと（cc_face_fit の作法 = 面の端 10 cm を除く）・
        #    (横 10 cm × 高さ 10 cm) の格子ごとに最も外の面（+ = 見えが当たりより外 = 台の側へ出る / − = 内へ引っ込む）
        devs = []
        for k, off in enumerate(BAR_OFF):
            Wt = S5.world_tris(rows_bar[-4 + k])
            d = (Wt[:, :, 0] - hinge[0]) * rhat[0] + (Wt[:, :, 1] - hinge[1]) * rhat[1] - 1.0     # + = 当たりの面より台の側（外）
            t = (Wt[:, :, 0] - hinge[0]) * that[0] + (Wt[:, :, 1] - hinge[1]) * that[1] - off
            loc = np.stack([t, 3.0 - d, Wt[:, :, 2] - zr], 2)      # 面の 3 m 外（台の側）から見た奥行き
            devs.append(_face_rows(loc, BAR_PIECE[0], BAR_PIECE[2], BAND_HI))
        st = _stats(np.concatenate(devs))
        ok = st["pass"]
        if not rep.get("bar"):
            # 陰性対照（1 回だけ）: 1 節を台の側へ 0.15 m ずらした写し = 見えが当たりより外 15 cm → 外れるはず（物差しが効いている証人）
            ic = dict(rows_bar[-4], x=rows_bar[-4]["x"] + rhat[0] * 0.15, y=rows_bar[-4]["y"] + rhat[1] * 0.15)
            Wc = S5.world_tris(ic)
            dc = (Wc[:, :, 0] - hinge[0]) * rhat[0] + (Wc[:, :, 1] - hinge[1]) * rhat[1] - 1.0
            tc = (Wc[:, :, 0] - hinge[0]) * that[0] + (Wc[:, :, 1] - hinge[1]) * that[1] - BAR_OFF[0]
            sc_ = _stats(_face_rows(np.stack([tc, 3.0 - dc, Wc[:, :, 2] - zr], 2), BAR_PIECE[0], BAR_PIECE[2], BAND_HI))
            rep["bar_neg"] = sc_
            lines.append("[S9-BAR] 陰性対照（1 節を台の側へ 0.15 m ずらす）: p5 %+.1f / p95 %+.1f cm → %s" % (sc_["p5"], sc_["p95"], "外れた ✅（物差しが効く）" if not sc_["pass"] else "🔴 通った = 物差しを信じない"))
            if sc_["pass"]:
                raise SystemExit("🔴 F3: 閂の物差しの陰性対照が通った = 物差しを信じない")
        rep.setdefault("bar", []).append(dict(st, bridge=nm))
        lines.append("[S9-BAR] %s: 閂 E13 × 4 節（%s × %.3f / %.3f / %.3f = 3.5 × 0.8 × 1.2 m）◎ 台の側の面 − 当たりの面（帯 +0.15〜+1.01・節ごと・面を描いた奥行き・+ = 見えが当たりより内）"
                     "p5 %+.1f / p50 %+.1f / p95 %+.1f cm・平均 %.1f・欠け %.1f%% %s"
                     % (nm, KEY_BAR, bsx, bsy, bsz, st["p5"], st["p50"], st["p95"], st["mean"], 100 * st["miss"], "✅" if ok else "🔴"))
        if not ok:
            raise SystemExit("🔴 F3: 閂 E13 が物差し（±10 cm）の外（%s）= 建てない" % nm)
        # ---- 落とし口の襟 4 角 × 2 口（床板の下面・葉の頭の枠 u2・v・n2 = 倒れた姿）
        u2, n2, v, kink, L2 = g["u2"], g["n2"], g["v"], g["kink"], g["L2"]
        head_t, head_r = P["tb_head"]
        Lh2 = head_r / math.cos(math.radians(P["tb_slope2"]))
        Lj = L2 - Lh2
        ht = float(P["tb_thick"]) / 2.0
        ht_w, hr, ho = P["tb_hatch"]
        hu, hv = hr / math.cos(math.radians(P["tb_slope2"])) / 2.0, ht_w / 2.0
        c1 = tuple(kink[q] + u2[q] * (Lj + Lh2 / 2.0) - n2[q] * ht for q in range(3))
        under = tuple(c1[q] - n2[q] * ht for q in range(3))
        for so in (-1, 1):
            hc = tuple(under[q] + v[q] * so * ho for q in range(3))
            for su in (-1, 1):
                for sv in (-1, 1):
                    K = tuple(hc[q] + u2[q] * su * hu + v[q] * sv * hv for q in range(3))
                    dvec = _u(tuple(u2[q] * su + v[q] * sv for q in range(3)))
                    best = None
                    for sg in (1, -1):
                        Lhat = _u(tuple(sg * c_ for c_ in _cross(n2, dvec)))
                        ctr = tuple(K[q] - dvec[q] * v_in * csy - n2[q] * (COLLAR_H / 2.0) for q in range(3))
                        i = S5.inst_axes(K_BRIDGE, KEY_COLLAR, "collar_%s_%d_%d_%d" % (nm, so, su, sv), ctr, Lhat, n2, csx, csy, csz)
                        Wc = S5.world_tris(i).reshape(-1, 3)
                        rel = Wc - np.asarray(hc)
                        pu, pv = rel @ np.asarray(u2), rel @ np.asarray(v) - so * 0.0
                        inside = int(((np.abs(pu) < hu - 0.05) & (np.abs(pv) < hv - 0.05)).sum())
                        up = float((rel @ np.asarray(n2)).max())
                        if best is None or inside < best[0]:
                            best = (inside, up, i)
                    inside, up, i = best
                    i["move"] = "%s_LEAF" % nm      # 葉と一緒に回る（C++ の CCK_MOVE_<名>_LEAF）
                    out.append(i)
                    rows_col.append({"bridge": nm, "hatch": so, "corner": (su, sv), "inside_pts": inside, "above_deck_cm": 100.0 * up})
        rep["collar"] = rows_col
    nin = sum(r_["inside_pts"] for r_ in rows_col)
    upmax = max((r_["above_deck_cm"] for r_ in rows_col), default=0.0)
    lines.append("[S9-COLLAR] 落とし口の襟 E14 × %d（%s × %.3f / %.3f / %.3f = 腕 %.1f m・高さ %.1f m・V 字の内の角を口の角へ）｜ 口の中へ入る頂点 %d・床板の下面より上 最大 %+.1f cm %s"
                 % (len(rows_col), KEY_COLLAR, csx, csy, csz, COLLAR_ARM, COLLAR_H, nin, upmax, "✅" if nin == 0 and upmax <= 2.0 else "🔴"))
    return out


# ================================================================ ◎ 物差し（cc_face_fit の作法 = 面の外から見た最初の見えの面 − 当たりの面・面を描いた奥行きの地図）
def _face_rows(loc, w, Hc, band_hi, edge_m=0.10):
    """loc = 面の局所の三角形（x = 面に沿う −w/2〜w/2・y = 面の 3 m 外からの奥行き・z = 床からの高さ）→ 帯の格子のずれ（cm・+ = 見えが当たりより内）"""
    import cc_face_fit as FF
    lo, hi = np.array([-w / 2, 0.0, 0.0]), np.array([w / 2, 6.0, Hc])
    dmin, _dmax = FF.depth_maps(loc, lo, hi)[1]
    zz = (np.arange(FF.N) + 0.5) / FF.N * Hc
    band = (zz >= BAND_LO) & (zz <= band_hi)
    xs = (np.arange(FF.N) + 0.5) / FF.N
    edge = max(edge_m / w, 0.03)
    keep = (xs >= edge) & (xs <= 1.0 - edge)
    d = dmin[keep][:, band] * 6.0 - 3.0
    return np.where(np.isfinite(d), d * 100.0, 999.0).ravel()


def _stats(dv):
    ok_ = dv[dv < 999.0]
    p5, p50, p95 = (float(np.percentile(dv, q)) for q in (5, 50, 95))
    mean = float(np.abs(ok_).mean()) if len(ok_) else float("nan")
    return {"p5": p5, "p50": p50, "p95": p95, "mean": mean, "miss": float((dv >= 999.0).mean()),
            "pass": bool(p5 >= -TOL_CM and p95 <= TOL_CM and mean <= MEAN_CM)}


def octa_fit(Wt, cx, cy, z0):
    """台座: 置いた三角形（盤面）→ 当たりの八角（r 3.0・頂点の角 0° + 45°k・床から 1.2 m）の 8 面ごとの物差し（tools/look/c4h/c4h9/e2_accept.py の poly_fit と同じ式）"""
    T = np.asarray(Wt, np.float64).copy()
    T[:, :, 0] -= cx
    T[:, :, 1] -= cy
    T[:, :, 2] -= z0
    T = T[(T[:, :, 2].max(1) >= -0.05) & (T[:, :, 2].min(1) <= 1.2 + 0.05)]
    w = 2 * 3.0 * math.sin(math.pi / 8)
    devs, rows = [], []
    for k in range(8):
        am = math.radians((k + 0.5) * 45.0)
        nx, ny = math.cos(am), math.sin(am)
        tt = T[:, :, 0] * -ny + T[:, :, 1] * nx
        nn = T[:, :, 0] * nx + T[:, :, 1] * ny
        sel = (tt.max(1) >= -w / 2 - 0.05) & (tt.min(1) <= w / 2 + 0.05) & (nn.max(1) >= E2_APO - 3.0)
        loc = np.stack([tt[sel], E2_APO + 3.0 - nn[sel], T[sel][:, :, 2]], 2)
        dv = _face_rows(loc, w, 1.2, 1.2)
        devs.append(dv)
        rows.append({"face": k, "p5": float(np.percentile(dv, 5)), "p95": float(np.percentile(dv, 95))})
    st = _stats(np.concatenate(devs))
    st["faces"] = rows
    return st


# ================================================================ 台座 E2
def _octa_dev(W, cx, cy, z0):
    """置いた三角形の頂点で、帯（床 +0.15〜+1.2）の外の面 − 当たりの八角（面までの距離 2.772・頂点の角 0° + 45°k）= 面の法線ごとの支え（max）の差"""
    P = W.reshape(-1, 3)
    z = P[:, 2] - z0
    m = (z >= BAND_LO) & (z <= 1.2)
    X, Y = P[m, 0] - cx, P[m, 1] - cy
    ns = [(math.cos(math.radians(22.5 + 45.0 * k)), math.sin(math.radians(22.5 + 45.0 * k))) for k in range(8)]
    sup = np.max(np.stack([X * a + Y * b for a, b in ns], 0), 0)
    edge = sup >= E2_APO - 0.30
    d = (sup[edge] - E2_APO) * 100.0
    if not len(d):
        return None
    # 方位 1° × 高さ 10 cm の格子ごとに最も外の点（面の外から見た最初の面 = cc_face_fit の作法の近似）
    t = np.floor(np.degrees(np.arctan2(Y[edge], X[edge])) + 180.0).astype(np.int64)
    zi = np.floor(z[m][edge] / 0.1).astype(np.int64)
    key = t * 100 + zi
    uk, inv = np.unique(key, return_inverse=True)
    mx = np.full(len(uk), -1e9)
    np.maximum.at(mx, inv, d)
    return {"p5": float(np.percentile(mx, 5)), "p95": float(np.percentile(mx, 95)), "mean": float(np.abs(mx).mean()), "cells": int(len(mx))}


def plinth(B, A, lines, rep):
    dm = getattr(B, "_design_mod", None)
    zp = float(dm.Z_PLAZA)
    a = A[KEY_PLINTH]
    sz = E2_H / a["H"]
    out = []
    for isl in (getattr(B, "isles", None) or []):
        best = None

        def _try(psi):
            i_ = S5.inst_axes(K_PLINTH, KEY_PLINTH, "plinth_%s" % isl["name"], (isl["x"], isl["y"], zp - E2_SINK + E2_H / 2.0),
                              (math.cos(math.radians(psi)), math.sin(math.radians(psi)), 0.0), (0.0, 0.0, 1.0), E2_SXY, E2_SXY, sz)
            return i_, _octa_dev(S5.world_tris(i_), isl["x"], isl["y"], zp)
        # 向き = 8 角の周期 45°: 1° 刻みで粗く → 最も良い所の ±1° を 0.25° 刻みで
        for psi in [float(q) for q in range(45)]:
            i, r_ = _try(psi)
            if r_ is not None and (best is None or max(abs(r_["p5"]), abs(r_["p95"])) < best[0]):
                best = (max(abs(r_["p5"]), abs(r_["p95"])), psi, i, r_)
        p0 = best[1]
        for psi in [p0 + 0.25 * q for q in range(-4, 5)]:
            i, r_ = _try(psi % 45.0)
            if r_ is not None and max(abs(r_["p5"]), abs(r_["p95"])) < best[0]:
                best = (max(abs(r_["p5"]), abs(r_["p95"])), psi % 45.0, i, r_)
        _sc, psi, i, r_ = best
        Wt = S5.world_tris(i)
        W = Wt.reshape(-1, 3)
        top = float(W[:, 2].max()) - zp
        f8 = octa_fit(Wt, isl["x"], isl["y"], zp)      # 選んだ向きを面を描いた物差しで測り直す（合否はこちら）
        ok = f8["pass"] and abs(top - 1.2) <= 0.05
        if not rep.get("plinth"):
            # 陰性対照（1 回だけ）: 横を 1.06 倍（面が 17 cm 外へ）→ 外れるはず
            ineg = dict(i, sx=float(i["sx"]) * 1.06, sy=float(i["sy"]) * 1.06)
            fn = octa_fit(S5.world_tris(ineg), isl["x"], isl["y"], zp)
            rep["plinth_neg"] = {k_: fn[k_] for k_ in ("p5", "p95", "mean", "pass")}
            lines.append("[S9-PLINTH] 陰性対照（横を 1.06 倍）: p5 %+.1f / p95 %+.1f cm → %s" % (fn["p5"], fn["p95"], "外れた ✅（物差しが効く）" if not fn["pass"] else "🔴 通った = 物差しを信じない"))
            if fn["pass"]:
                raise SystemExit("🔴 F3: 台座の物差しの陰性対照が通った = 物差しを信じない")
        rep.setdefault("plinth", []).append({"isle": isl["name"], "yaw": psi, "p5": f8["p5"], "p95": f8["p95"], "mean": f8["mean"], "miss": f8["miss"], "top_m": top,
                                             "pass": bool(ok), "vertex_p5": r_["p5"], "vertex_p95": r_["p95"]})
        lines.append("[S9-PLINTH] %s: 台座 E2 %s × %.3f / %.3f / %.3f（5.56 × 5.54 × 2.40 m・下 %.1f m を沈める）・向き %.2f° ｜ ◎ 縦の 8 面 − 当たりの八角（帯 +0.15〜+1.2・面を描いた奥行き）"
                     "p5 %+.1f / p95 %+.1f cm・平均 %.1f・欠け %.1f%%・頂 = 床 %+.3f m %s ｜ 面ごと p5/p95 %s"
                     % (isl["name"], KEY_PLINTH, E2_SXY, E2_SXY, sz, E2_SINK, psi, f8["p5"], f8["p95"], f8["mean"], 100 * f8["miss"], top, "✅" if ok else "🔴",
                        " ".join("%d:%+.0f/%+.0f" % (q["face"], q["p5"], q["p95"]) for q in f8["faces"])))
        if not ok:
            raise SystemExit("🔴 F3: 台座 E2 が物差しの外（%s）= 建てない" % isl["name"])
        out.append(i)
    return out


# ================================================================ 入口
# ================================================================ 可動橋の葉の一式（Ric 2026-11-26 段 3 = 前回の見えの監査の弱点「縞の板・黒い角棒・無地の箱」）
#   葉の桁（両縁の低い壁 1.2 m・類 BR_<名>_LEAF の中の箱 = 仮の形の縞の板）→ 棚の腰壁 CC_WAISTWALL_01 を並べる（葉と一緒に回る = CCK_MOVE_<名>_LEAF）。
#     当たりは前の箱のまま（類 BR_<名>_LEAF は変えない）。見え = 桁の箱の三角形を除いた残りの写し PXA_S9_LEAF_BR_<名>_LEAF（2^26 が入のときだけ出す）+
#     前の残りの写し PXA_S6_LEAF_BR_<名>_LEAF は 2^26 が入なら隠す（CCK_PXOFF）。◎ 桁の内の面（道の側）= 当たりの面 ± 10 cm（cc_face_fit の作法）。
#   軌条（類 BR_<名>_LEAFV の中の黒い角棒 0.24 × 0.12 m）→ 手続きの軌条（底の板 + 腹 + 頭 = 高さは前と同じ 0.12 m・鋼の色）+ 枕の板（1.25 m ごと・床板に沿う薄い板）。
#     前の残りの写し PXA_S6_LEAF_BR_<名>_LEAFV（軌条だけが残っている）は 2^26 が入なら隠す。
#   葉の床板 = 残りの写しに C++ が床の材（_FLR = UE の材・前から）を掛ける（CCK_PXOF_<元の類> の印で拾う）= 桁を除いた写しにも同じ材が掛かる。
#   🔴 2^26（s9_bridge）は 2^25（可動橋の資産）と一緒に使う（2^25 を切って 2^26 だけ入れると、元の類と新しい写しが重なる）。
KEY_GIRDER = "CC_WAISTWALL_01"
GIRDER_T, GIRDER_H = 0.5, 1.2           # 桁の箱（厚 0.5 × 高 1.2 m = design_c2p の tb_parapet）
RAIL_H = 0.12                           # 軌条の頭の高さ（前の角棒と同じ = 浮きの高さ 0.15 m より低い）
TIE_STEP, TIE_HALF_W, TIE_HALF_L, TIE_T = 1.25, 1.9, 0.11, 0.03
RAIL_MAT_CLS = "TRIM"                   # 軌条の材 = 類 TRIM（水道橋の縁取りの淡い石と金属 = L-A の構造物の材）。前 = 類 BR_<名>_LEAFV の暗い砲金（「黒い角棒」）。見えの仮の形は元の類の材を借りる作り（18 の place_px）
TIE_MAT_CLS = "PLAZA"                   # 枕の板の材 = 類 PLAZA（暗い磨いた石）


def leaf_pre(B, s6res, K):
    """書き出しの前: 桁の資産の置き方（インスタンス）・桁を除いた葉の写し・軌条と枕の板の類を作る。戻り = {"instances", "classes": {類: {...}}, "pxoff": {類: [種類]}, "lines", "report"}"""
    import cc_face_fit as FF
    T = sys.modules.get("c2p_tools")
    dm = getattr(B, "_design_mod", None)
    obs = getattr(B, "obox_rec", None) or []
    bridges = getattr(B, "bridges", None) or []
    out = {"instances": [], "classes": {}, "pxoff": {}, "lines": [], "report": {"girder": [], "rail": []}}
    if not bridges or dm is None or T is None or not s6res:
        return out
    P = dm.P
    lines, rep = out["lines"], out["report"]
    ph_ = float(P["tb_parapet"]) / 2.0
    assert abs(2 * ph_ - GIRDER_H) < 1e-6, "🔴 段 3: 桁の高さが設計（tb_parapet）と違う"
    tris_g, e_g, _c = S2.local(KEY_GIRDER)
    uH = GIRDER_H / e_g[2]
    dev_all, neg_done = [], False
    for br in bridges:
        nm = br["name"]
        g = dm.bridge_geom(br["ang"])
        hinge, vax = g["hinge"], g["v"]
        cls, clsv = "BR_%s_LEAF" % nm, "BR_%s_LEAFV" % nm
        gird = [o for o in obs if o.get("cls") == cls and abs(o["h"][2] - ph_) < 1e-6 and abs(min(o["h"][0], o["h"][1]) - GIRDER_T / 2.0) < 1e-6]
        if len(gird) != 8:
            raise SystemExit("🔴 段 3: 葉 %s の桁の箱 %d ≠ 8（主部 2・先の部 2・採取台の肩 2・採取台の脇 2）= 設計が変わった = 建てない" % (nm, len(gird)))
        drop = set(s6res["drop"].get(cls, set()))
        n_piece = 0
        for gi, o in enumerate(gird):
            along_u = o["h"][0] >= o["h"][1]
            a_long, a_th = (o["u"], o["v"]) if along_u else (o["v"], o["u"])
            Len, th_half = 2.0 * (o["h"][0] if along_u else o["h"][1]), (o["h"][1] if along_u else o["h"][0])
            # 触れる面 = 道の側: 脇の桁（長手 = 葉の向き）は葉の芯の線の側 / 肩（長手 = 横）は採取台の側（+u = 葉の先の向き）
            if along_u:
                d = sum((o["c"][q] - hinge[q]) * vax[q] for q in range(3))
                tdir = tuple(-x for x in a_th) if d > 0 else tuple(a_th)
            else:
                tdir = tuple(a_th)
            slot = ("胸壁", Len, GIRDER_T, GIRDER_H, 1)
            f = FF.fit(tris_g, e_g, slot, S2._MAPS, KEY_GIRDER)
            face = "+T" if "+T" in f["face"] else "-T"
            Lp = Len / f["n"]
            med = S2.face_meds(KEY_GIRDER, GIRDER_H, Lp)[face]
            y_face = (e_g[1] / 2.0 - med * e_g[1]) * uH
            Lhat = a_long
            tb = _t_board6(Lhat, o["w"])
            sgn = 1.0 if face == "+T" else -1.0
            if sum(a * b_ for a, b_ in zip(tb, tdir)) * sgn < 0:
                Lhat = tuple(-x for x in a_long)
            tb = _t_board6(Lhat, o["w"])
            assert sum(a * b_ for a, b_ in zip(tb, tdir)) * sgn > 0.999, "🔴 段 3: 桁の触れる面が道の側へ向かない（%s・%d）" % (nm, gi)
            face_pt = tuple(o["c"][q] + tdir[q] * th_half for q in range(3))          # 当たりの面（道の側）の芯
            for j in range(f["n"]):
                t = (j + 0.5) * Lp - Len / 2.0
                ctr = tuple(o["c"][q] + a_long[q] * t + tdir[q] * (th_half - y_face) for q in range(3))
                i = S5.inst_axes(K_BRIDGE, KEY_GIRDER, "girder_%s_%d_%02d" % (nm, gi, j), ctr, Lhat, o["w"], f["kL"] * uH, uH, uH)
                i["move"] = "%s_LEAF" % nm
                out["instances"].append(i)
                n_piece += 1
                # ◎ 置いた後の頂点で測り直す: 道の側の面 − 当たりの面（帯 床板 +0.15〜+1.01 m・面の 3 m 外から見た最初の見え・+ = 見えが当たりより内）
                Wt = S5.world_tris(i)
                rel = Wt - np.asarray(face_pt)
                dd = rel @ np.asarray(tdir)
                tt_ = rel @ np.asarray(a_long) - t
                zz = (Wt - (np.asarray(o["c"]) - np.asarray(o["w"]) * ph_)) @ np.asarray(o["w"])
                dv = _face_rows(np.stack([tt_, 3.0 - dd, zz], 2), Lp, GIRDER_H, BAND_HI)
                dev_all.append(dv)
                if not neg_done:
                    neg_done = True
                    dvn = _face_rows(np.stack([tt_, 3.0 - (dd + 0.15), zz], 2), Lp, GIRDER_H, BAND_HI)      # 陰性対照 = 道の側へ 0.15 m ずらした写し
                    sn_ = _stats(dvn)
                    rep["girder_neg"] = sn_
                    lines.append("[S9-GIRDER] 陰性対照（1 個を道の側へ 0.15 m ずらす）: p5 %+.1f / p95 %+.1f cm → %s" % (sn_["p5"], sn_["p95"], "外れた ✅（物差しが効く）" if not sn_["pass"] else "🔴 通った = 物差しを信じない"))
                    if sn_["pass"]:
                        raise SystemExit("🔴 段 3: 桁の物差しの陰性対照が通った = 物差しを信じない")
            S5._box_tri_check(B.M[cls], {"cls": cls, "name": "桁 %d" % gi}, o["i0"], o["i1"], S5._in_obox(o))
            drop.update(range(o["i0"], o["i1"]))
            rep["girder"].append({"bridge": nm, "box": gi, "len": Len, "n": f["n"], "kL": f["kL"], "face": face, "along": "u" if along_u else "v"})
        # ---- 桁を除いた葉の写し（2^26 が入のときだけ出す）
        m0 = B.M[cls]
        name9 = "PXA_S9_LEAF_%s" % cls
        m9 = K.G.Mesh(name9)
        ntri = len(m0.I) // 3
        for t_ in range(ntri):
            if t_ not in drop:
                m9.tri_flat(*(m0.P[m0.I[3 * t_ + k_]] for k_ in range(3)))
        B.M[name9] = m9
        out["classes"][name9] = {"src": cls, "move": "%s_LEAF" % nm, "tris": len(m9.I) // 3, "src_tris": ntri, "dropped": len(drop), "inherit": "PXA_S6_LEAF_%s" % cls}
        out["pxoff"]["PXA_S6_LEAF_%s" % cls] = [K_BRIDGE]
        # ---- 軌条（前の角棒の箱の場所へ: 底の板 + 腹 + 頭）と枕の板
        rails = [o for o in obs if o.get("cls") == clsv and abs(o["h"][1] - 0.12) < 1e-6 and abs(o["h"][2] - 0.06) < 1e-6]
        if len(rails) != 4:
            raise SystemExit("🔴 段 3: 葉 %s の軌条の箱 %d ≠ 4 = 設計が変わった = 建てない" % (nm, len(rails)))
        nr, nt = "PXA_S9_RAIL_BR_%s" % nm, "PXA_S9_TIE_BR_%s" % nm
        mr, mt = K.G.Mesh(nr), K.G.Mesh(nt)
        n_tie = 0
        for o in rails:
            u_, v_, w_ = o["u"], o["v"], o["w"]
            p0 = tuple(o["c"][q] - w_[q] * o["h"][2] for q in range(3))            # 床板の上面の上の軌条の芯
            hu = o["h"][0]
            for (zc, hv_, hw_) in ((TIE_T + 0.0075, 0.075, 0.0075), (TIE_T + 0.0375, 0.016, 0.0225), (TIE_T + 0.075, 0.04, 0.015)):      # 底の板 / 腹 / 頭（頂 = 0.12 m）
                T.obox(mr, tuple(p0[q] + w_[q] * zc for q in range(3)), u_, v_, w_, hu, hv_, hw_)
            d = sum((o["c"][q] - hinge[q]) * vax[q] for q in range(3))
            if d > 0:
                # 枕の板は軌条 2 本に 1 列（+ の側の軌条から葉の芯へ 1.5 m = 2 本の真ん中）
                sgv = 1.0 if sum(v_[q] * vax[q] for q in range(3)) > 0 else -1.0
                k_ = TIE_STEP / 2.0
                while k_ < 2.0 * hu - 0.2:
                    cc_ = tuple(p0[q] + u_[q] * (k_ - hu) - v_[q] * sgv * abs(d) + w_[q] * (TIE_T / 2.0) for q in range(3))
                    T.obox(mt, cc_, u_, v_, w_, TIE_HALF_L, TIE_HALF_W, TIE_T / 2.0)
                    n_tie += 1
                    k_ += TIE_STEP
        B.M[nr], B.M[nt] = mr, mt
        out["classes"][nr] = {"src": clsv, "move": "%s_LEAF" % nm, "tris": len(mr.I) // 3, "inherit": "PXA_S6_LEAF_%s" % clsv, "mat_cls": RAIL_MAT_CLS}
        out["classes"][nt] = {"src": clsv, "move": "%s_LEAF" % nm, "tris": len(mt.I) // 3, "inherit": "PXA_S6_LEAF_%s" % clsv, "mat_cls": TIE_MAT_CLS}
        out["pxoff"]["PXA_S6_LEAF_%s" % clsv] = [K_BRIDGE]
        rep["rail"].append({"bridge": nm, "rails": len(rails), "ties": n_tie, "rail_tris": len(mr.I) // 3, "tie_tris": len(mt.I) // 3})
        lines.append("[S9-GIRDER] %s: 桁の箱 8（三角形 %d を見えから除く）→ %s × %d 個（× %.3f・1 個 %.2f〜%.2f m）・葉と一緒に回る ｜ 残りの写し %s 三角形 %d（元 %d）｜ 軌条 4 本（底の板 + 腹 + 頭・頂 %.2f m）%d 三角形・枕の板 %d 枚"
                     % (nm, len(drop) - len(s6res["drop"].get(cls, set())), KEY_GIRDER, n_piece, uH, min(r_["len"] / r_["n"] for r_ in rep["girder"] if r_["bridge"] == nm),
                        max(r_["len"] / r_["n"] for r_ in rep["girder"] if r_["bridge"] == nm), name9, len(m9.I) // 3, ntri, RAIL_H, len(mr.I) // 3, n_tie))
    st = _stats(np.concatenate(dev_all))
    rep["girder_ruler"] = st
    lines.append("[S9-GIRDER] ◎ 桁の道の側の面 − 当たりの面（置いた後の頂点・帯 床板 +%.2f〜+%.2f m・%d 個・+ = 見えが当たりより内）: p5 %+.1f / p50 %+.1f / p95 %+.1f cm・平均 %.1f・欠け %.1f%% %s"
                 % (BAND_LO, BAND_HI, len(dev_all), st["p5"], st["p50"], st["p95"], st["mean"], 100 * st["miss"], "✅" if st["pass"] else "🔴"))
    if not st["pass"]:
        print("\n".join(lines))
        raise SystemExit("🔴 段 3: 桁が物差し（±10 cm）の外 = 建てない")
    return out


def _t_board6(Lhat, Hhat):
    import cc_stage6 as S6
    return S6._t_board(Lhat, Hhat)


def leaf_flags(classes, pre):
    """類の表へ: 新しい写し（PXA_S9_*）= 元にする写しの印を継ぐ + ビット 2^26・葉と動く ｜ 前の写し = 2^26 が入なら隠す"""
    for c_, v_ in (pre.get("classes") or {}).items():
        if c_ not in classes:
            continue
        inh = classes.get(v_["inherit"]) or classes.get(v_["src"]) or {}
        classes[c_].update({k_: inh[k_] for k_ in ("base", "rough", "metal", "emis", "ek", "nanite", "shadow", "tag") if k_ in inh})
        classes[c_].update({"collide": False, "walk": False, "px": "PXA", "slot_kind": K_BRIDGE, "move": v_["move"], "pxof": v_["src"], "movable": True, "s9_leaf_of": v_["src"]})
        classes[c_].pop("placeholder", None)
        if v_.get("mat_cls"):
            mc_ = classes.get(v_["mat_cls"]) or {}
            classes[c_].update({k_: mc_[k_] for k_ in ("base", "rough", "metal", "emis", "ek") if k_ in mc_})
            classes[c_].update({"mat_cls": v_["mat_cls"], "pxof": v_["mat_cls"]})      # 軌条・枕の板 = 借りる類の材（葉の縞・床の材の差し替えには乗らない）
        else:
            classes[c_]["mat_cls"] = v_["src"]     # 葉の写し = 元の類の材（C++ が床の材 _FLR へ差し替える）
    for c_, offs in (pre.get("pxoff") or {}).items():
        if c_ in classes:
            classes[c_]["pxoff"] = sorted(set(list(classes[c_].get("pxoff") or []) + list(offs)))


def build(B, A, inst_before):
    """設計 B・資産の寸法 A・ほかの段のインスタンス（梁の実物）→ {"instances", "halo_col", "lines", "report"}"""
    lines, rep = [], {}
    need = [KEY_PILLAR, KEY_BAR, KEY_COLLAR, KEY_PLINTH, KEY_FOOT, KEY_LANTERN] + sorted(NF_KEY.values())
    miss = [k for k in need if k not in A or A[k].get("missing")]
    if miss:
        raise SystemExit("🔴 F3: 置く資産の conform / 写しが無い（%s）= tools/cc_kit_intake.py を先に" % ", ".join(miss))
    try:
        h_inst, col = halo(B, A, inst_before, lines, rep)
        b_inst = bridge(B, A, lines, rep)
        p_inst = plinth(B, A, lines, rep)
    except SystemExit:
        print("\n".join(lines))      # 止まる前に、それまでの数の行を出す（なぜ止まったかを数で読む）
        raise
    inst = h_inst + b_inst + p_inst
    lines.append("[S9] 棚（置かない・消さない）: " + " ｜ ".join("%s = %s" % (k_, v_) for k_, v_ in S9_SHELF.items()))
    lines.append("[S9] 組んだ下書き = インスタンス %d（ハロー %d・可動橋 %d・台座 %d）+ 当たりの箱 %d ｜ 既定で入（Ric 2026-11-26・切る = xgear.CCKitAsset から %d / %d / %d を引く）"
                 % (len(inst), len(h_inst), len(b_inst), len(p_inst), len(col), BIT_HALO, BIT_BRIDGE, BIT_PLINTH))
    return {"instances": inst, "halo_col": col, "lantern_lights": rep.get("lantern_lights") or [], "lines": lines, "report": rep}


def mark_hide(inst, classes):
    """前の柱・台座の見え = 新しいビットが入なら隠す（CCK_PXOFF）。インスタンスは i["pxoff"]（ビットの列）・類は classes[c]["pxoff"]（種類の名の列 = 18 の作法）"""
    n_i = n_c = 0
    for i in inst:
        if i["kind"] in HIDE_KINDS:
            i["pxoff"] = sorted(set(list(i.get("pxoff") or []) + [BIT_HALO]))
            n_i += 1
    for c in HIDE_CLASSES:
        if c in classes:
            classes[c]["pxoff"] = sorted(set(list(classes[c].get("pxoff") or []) + [K_HALO]))
            n_c += 1
    for c in PLINTH_HIDE_CLASSES:
        if c in classes:
            classes[c]["pxoff"] = sorted(set(list(classes[c].get("pxoff") or []) + [K_PLINTH]))
            n_c += 1
    return n_i, n_c
