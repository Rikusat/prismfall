# -*- coding: utf-8 -*-
"""β F3（Ric 2026-11-26・docs/81 §000・STATE [F2-1]）: 置かれた部品の「組んだ下書き」= 🔴 既定は切（今のゲームの見えと当たりは前のまま）。export_ue が呼ぶ。

  種類（cc_slots.KINDS が真実源・ビット = xgear.CCKitAsset）:
    s9_halo   = 2^27（134217728）: ハローの 8 区間 = 支柱 32（H1 の写し CC_HALO_PILLAR_01_STR = 軸の帯だけ縦に伸ばした 6 × 6 × 22 m）
                + 途切れ目 8 の繋ぎ（H2 CC_HALO_SPAN_01 = 長さ・高さ・厚みを別々に合わせる）+ 🔴 梁 48 本と繋ぎ 8 の当たりの箱（halo_col = 18 が置き・
                C++ がこのビットが入のときだけ当たりを有効にする・機体だけを止める = 物の種類 Destructible・Pawn だけ Block = カメラの柱と同じ作り = 弾〔物の種類の問い〕・
                Visibility・カメラは抜ける。🔴 監査役 2026-11-26 X-1 で直した = 前の案〔BlockAll から Visibility と Camera を外す〕は物の種類 WorldStatic のまま = 弾も止めた）。
                前の柱（halo_pier・s2_halo・pylon の資産・仮の形・資産のときの手続き）= このビットが入なら隠す（CCK_PXOFF_134217728・当たりは前のまま）
    s9_bridge = 2^26（67108864）: 可動橋の閂 E13（4 節 × 2 = 8・◎ 台の側の面）+ 落とし口の襟 E14（4 角 × 4 口 = 16・葉と回る）
    s9_plinth = 2^28（268435456）: サブ拠点の台座 E2（中州 2・◎ 縦の 8 面・上面）
  色 = 種類の類（BRIDGE = 梁と同じ・PH_STONE / PH_SOLID = 可動橋の部品と同じ）の色へ「テクスチャの平均 → 表の色」で合わせる（18 の make_asset_mat = 白い部品も同じ淡い灰紫へ）。
  🔴 繋ぎの高さ = 梁と同じ 4.35 m（上面 z 12 = 梁と面一・下 z 7.65 = 梁の下と同じ）: 途切れ目の下の道から当たりの箱の下まで = 前の梁の下と同じ余裕（8.9〜10 m）を保つ
     （発注の 6 m だと口の縁の下が 7.65 より下がる = Ric 2026-11-26「途切れ目の下を床の機体が通れる高さの余裕（8.9〜10 m）は保つ」）。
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
    # ---- 途切れ目 8 = HALO_ARCS の隣どうしの間（弦で置く・長さを合わせる・高さと厚みは梁と同じ）
    arcs = sorted(D.HALO_ARCS)
    a2 = A[KEY_SPAN]
    gaps = []
    for k in range(len(arcs)):
        g0, g1 = arcs[k][1], arcs[(k + 1) % len(arcs)][0] + (360.0 if k == len(arcs) - 1 else 0.0)
        gaps.append((g0, g1))
    clear = []
    for k, (g0, g1) in enumerate(gaps):
        dl = g1 - g0
        th = math.radians((g0 + g1) / 2.0)
        chord = 2.0 * SPAN_R * math.sin(math.radians(dl) / 2.0)
        L = chord + 2.0 * SPAN_OVERLAP
        rc = SPAN_R * math.cos(math.radians(dl) / 2.0)
        cx, cy = rc * math.cos(th), rc * math.sin(th)
        tang = (-math.sin(th), math.cos(th), 0.0)
        i = S5.inst_axes(K_HALO, KEY_SPAN, "halo_span_%d" % k, (cx, cy, (SPAN_TOP + SPAN_BOT) / 2.0), tang, (0.0, 0.0, 1.0),
                         L / a2["L"], SPAN_W / a2["T"], (SPAN_TOP - SPAN_BOT) / a2["H"])
        out.append(i)
        yaw = (math.degrees(th) + 90.0) % 360.0
        col.append({"name": "span_%d" % k, "cx": cx, "cy": cy, "z0": SPAN_BOT, "z1": SPAN_TOP, "len": L, "thick": SPAN_W, "yaw": yaw})
        # 下を通る余裕 = 当たりの箱の下 − その足跡の下の走れる面の最も高い所
        zs = [z for z in (_walk_top(B, px, py) for (px, py) in _rect_samples(cx, cy, yaw, L, SPAN_W)) if z is not None]
        zmax = max(zs) if zs else None
        clear.append({"k": k, "deg": (math.degrees(th)) % 360.0, "gap_m": SPAN_R * math.radians(dl), "chord": chord, "len": L, "sagitta": SPAN_R - rc,
                      "floor_max": zmax, "clear": (SPAN_BOT - zmax) if zmax is not None else None, "floor_n": len(zs)})
    rep["spans"] = clear
    cl = [c_["clear"] for c_ in clear if c_["clear"] is not None]
    lines.append("[S9-HALO] 繋ぎ %d = %s・上面 z %.2f / 下 z %.2f（梁と同じ 4.35 m）・厚み %.1f m・弦の中ほどが内へ %.2f〜%.2f m ｜ 下を通る余裕（箱の下 − 足跡の下の道の最も高い所）%.2f〜%.2f m %s"
                 % (len(gaps), KEY_SPAN, SPAN_TOP, SPAN_BOT, SPAN_W, min(c_["sagitta"] for c_ in clear), max(c_["sagitta"] for c_ in clear),
                    min(cl) if cl else float("nan"), max(cl) if cl else float("nan"), "✅" if cl and min(cl) >= CLEAR_MIN - 0.05 else "🔴"))
    for c_ in clear:
        lines.append("[S9-SPAN] %d: 方位 %.1f°・途切れ目 %.1f m（弦 %.2f + 食い込み 2 × %.1f = 長さ %.2f m）・足跡の下の道 %d 点・最も高い所 %s → 余裕 %s"
                     % (c_["k"], c_["deg"], c_["gap_m"], c_["chord"], SPAN_OVERLAP, c_["len"], c_["floor_n"],
                        ("z %.2f" % c_["floor_max"]) if c_["floor_max"] is not None else "—", ("%.2f m" % c_["clear"]) if c_["clear"] is not None else "—（道が無い）"))
    if cl and min(cl) < CLEAR_MIN - 0.05:
        raise SystemExit("🔴 F3: 途切れ目の下の余裕 %.2f m が %.1f m を割る = 建てない" % (min(cl), CLEAR_MIN))
    # ---- 梁の当たりの箱 = 置いた梁 1 本に 1 箱（資産の外接の箱 × 倍率・梁の実物の高さ）
    nb = 0
    for i in inst_before:
        if i["kind"] != "beam":
            continue
        ab = A[i["key"]]
        Lb, Tb, Hb = ab["L"] * float(i["sx"]), ab["T"] * float(i["sy"]), ab["H"] * float(i["sz"])
        W = S5.world_tris(i).reshape(-1, 3)
        c0 = W.min(0) + (W.max(0) - W.min(0)) / 2.0
        col.append({"name": "beam_%d" % nb, "cx": float(c0[0]), "cy": float(c0[1]), "z0": float(W[:, 2].min()), "z1": float(W[:, 2].max()),
                    "len": Lb, "thick": Tb, "yaw": float(i["yaw"]) % 360.0})
        nb += 1
    rep["col"] = {"beams": nb, "spans": len(gaps), "n": len(col)}
    lines.append("[S9-HALOCOL] 当たりの箱 %d = 梁 %d（置いた CC_BEAM_01 / 02 の外接の箱）+ 繋ぎ %d ｜ 機体だけを止める（物の種類 Destructible・Pawn だけ Block = 弾・Visibility・カメラは抜ける）・既定は無効（C++ が xgear.CCKitAsset の %d で有効）"
                 % (len(col), nb, len(gaps), BIT_HALO))
    return out, col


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
def build(B, A, inst_before):
    """設計 B・資産の寸法 A・ほかの段のインスタンス（梁の実物）→ {"instances", "halo_col", "lines", "report"}"""
    lines, rep = [], {}
    need = [KEY_PILLAR, KEY_SPAN, KEY_BAR, KEY_COLLAR, KEY_PLINTH]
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
    lines.append("[S9] 組んだ下書き = インスタンス %d（ハロー %d・可動橋 %d・台座 %d）+ 当たりの箱 %d ｜ 🔴 既定は切（xgear.CCKitAsset の %d / %d / %d を足すと出る）"
                 % (len(inst), len(h_inst), len(b_inst), len(p_inst), len(col), BIT_HALO, BIT_BRIDGE, BIT_PLINTH))
    return {"instances": inst, "halo_col": col, "lines": lines, "report": rep}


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
