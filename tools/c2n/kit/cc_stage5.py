# -*- coding: utf-8 -*-
"""🔴 C-4H 段 4（Ric 2026-11-17 = 可動橋の部品 9 体を置いた・docs/81 §0a の E4〜E14）: 可動橋の仮の形 → 資産。export_ue.build が呼ぶ。
   測った数と決めた理由 = tools/look/c4h/assets_report3.md。前の類（PH_SOLID・PH_STONE）は 1 つも変えない（網・材は前のまま）。
   新しい種類のビット（xgear.CCKitAsset）が入のとき、前の類を隠して「資産 + 残りの写し（PXA_S5_*）」を出す = C-4H の s4_cpier と同じ形（C++ は変えない）。
     s5_tower（33554432・◎）: E4 軸の塔 CC_TB_TOWER_01 = 塔 1 本 = 3 段（docs/81 は 2 段 = 長さ・厚みの倍率 0.692・0.684 = 物差しの外）。
                               置いた後の頂点で物差し（機体の帯 ±10cm）を測り直し、外れたら建てない。当たり = 前の箱（類 PH_SOLID）のまま
     s5_stone（33554432 = 塔と同じビット・🔴 β ビットの整理 2026-11-25 で畳んだ・前 67108864）    : E5 天秤の腕 CC_TB_LIFTBEAM_01（1 本 = 3 節）・E6 釣り合い重り CC_TB_COUNTERWEIGHT_01（吊りの鎖の役も持つ = 手続きの鎖を外す）・
                               E9 巻き上げ機の小屋 CC_TB_WINCH_01（下は段丘まで橋脚の材の足 = 類 PXA_S5_STONE_PIER）・E10 受け台 CC_TB_SADDLE_01（横に 3 個）
                               = 当たり無し・腕と重りは前の仮の形と同じ「倒れた姿の向き」で動かない（C++ に腕・重りの動きは無い）
   棚（置かない = 仮の形 / 手続きの形のまま）= TB_SHELF。動く組（葉 = 組 L）と閂（出入り）に載る部品は 1 つも物差しを通らなかった。
   向き・位置の式: 18 の place_assets と同じ（ue_xyz(x, y, z)・Rotator(roll, pitch, yaw = −yaw)・scale）。傾けて置く物（腕）だけ pitch を持つ（18 が読む）。"""
import math
import os
import sys

KIT = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(KIT)))
sys.path.insert(0, os.path.join(REPO, "tools"))
import numpy as np  # noqa: E402
import cc_face_fit as FF  # noqa: E402
import cc_stage2 as S2  # noqa: E402
import cc_slots as CS  # noqa: E402

KEY_TOWER, KEY_BEAM, KEY_CW = "CC_TB_TOWER_01", "CC_TB_LIFTBEAM_01", "CC_TB_COUNTERWEIGHT_01"
KEY_WINCH, KEY_SADDLE = "CC_TB_WINCH_01", "CC_TB_SADDLE_01"
TB_TOWER_STACK = 3          # 塔 1 本（5 × 5 × 26m の箱）を何段の資産で積むか。2 = docs/81 の数（8 個）= 物差しの外 / 3 = 12 個（物差しの内）
TB_BEAM_SEG = 3             # 腕 1 本（30m）の節の数（docs/81 = 3 節 × 4 本 = 12）
TB_CW_SPAN = 4.4            # 重りの水平の差し渡しの最大 m（docs/81 = 4.4 × 4.4 × 6）
TB_SADDLE = "row3"          # 受け台: "row3" = 一様の倍率（高さ = 箱の高さ）で横に 3 個（伸ばさない）/ "off" = 仮の形のまま
TB_TEX_AS_IS = ()           # 資産のテクスチャの色のまま塗る鍵（既定 = 無し = ほかの資産と同じ「表の色へ合わせる」= export_ue の asset_mats）
CW_RING_INTO_BEAM = 0.05    # 重りの輪の頂を腕の下面へ差し込む m（吊った形に見せる）
# 置かない部品（棚）と理由（測った数 = tools/look/c4h/assets3/ruler3.txt・shape3.txt）
TB_SHELF = {
    "CC_TB_RIB_01": "肋の枠が立っている（正面 L×H の向こうが見える 29.5%）・深さ ÷ 幅 0.48（発注 0.25）= 幅 10m で深さ 4.8〜6.7m（今の肋 0.9m）",
    "CC_TB_BUFFER_01": "◎ 物差しの外（ずれ p5 −18.0cm・面の欠け 8.6%）= 基部が胴より 18% 広い・比 1.33 : 1.32 : 1（発注 4 : 1 : 1）",
    "CC_TB_BAR_01": "◎ 物差しの外（面の欠け 16.0〜18.6%・p5 −10.5cm）= 2 本の柱の間で梁の下が抜けている（正面の向こうが見える 19.8%）",
    "CC_TB_HATCH_COLLAR_01": "L 字でない（上から見た占有 95%・4 象限とも ≥ 0.89）= 下 40% が全面の板・上 60% は 25% × 29% の小さな立ち上がり",
}


def _unit(v):
    n = math.sqrt(sum(x * x for x in v))
    return tuple(x / n for x in v)


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def ue_rot(pitch, yaw, roll):
    """UE の FRotationMatrix（FRotator → 行 = 回した X・Y・Z の軸を UE の座標で）"""
    p, y, r = (math.radians(a) for a in (pitch, yaw, roll))
    SP, CP, SY, CY, SR, CR = math.sin(p), math.cos(p), math.sin(y), math.cos(y), math.sin(r), math.cos(r)
    return ((CP * CY, CP * SY, SP), (SR * SP * CY - CR * SY, SR * SP * SY + CR * CY, -SR * CP), (-(CR * SP * CY + SR * SY), CY * SR - CR * SP * SY, CR * CP))


def inst_axes(kind, key, name, center, Lhat, Hhat, sx, sy, sz):
    """資産の外接の箱の中心を盤面の点 center（m）へ・長手（L = 局所 X）を盤面の向き Lhat・上（H = 局所 Z）を Hhat へ（直交の単位でなくてよい）。
       戻り = 18 の place_assets の口（x, y, z = 外接の箱の原点・yaw = 盤面の向き〔UE の yaw = −yaw〕・pitch・roll = UE の度）。
       yaw だけの置き方では S2._inst と同じ値になる（self_test で確かめる）"""
    _t, e, c = S2.local(key)
    to_ue = lambda v: (v[0], -v[1], v[2])  # noqa: E731
    Lu, Hu = _unit(to_ue(Lhat)), _unit(to_ue(Hhat))
    assert abs(_dot(Lu, Hu)) < 1e-6, "🔴 C-4H 段 4: 長手と上が直交していない（%s）" % name
    Tu = _cross(Hu, Lu)                                     # 回転の行列の列: Y = Z × X（成分の式）
    pitch = math.degrees(math.asin(max(-1.0, min(1.0, Lu[2]))))
    yaw_ue = math.degrees(math.atan2(Lu[1], Lu[0]))
    roll = math.degrees(math.atan2(-Tu[2], Hu[2]))
    X, Y, Z = ue_rot(pitch, yaw_ue, roll)
    err = max(abs(a - b) for a, b in zip(X + Y + Z, Lu + Tu + Hu))
    assert err < 1e-6, "🔴 C-4H 段 4: UE の回転へ組み直すと軸がずれる %.2e（%s）" % (err, name)
    lc = (c[0] * sx, c[1] * sy, (c[2] + e[2] / 2.0) * sz)    # 局所の外接の箱の中心（UE の局所 X = L・Y = T・Z = H）
    cu = to_ue(center)
    t = tuple(cu[k] - (X[k] * lc[0] + Y[k] * lc[1] + Z[k] * lc[2]) for k in range(3))
    out = {"kind": kind, "key": key, "name": name, "x": t[0], "y": -t[1], "z": t[2], "yaw": (-yaw_ue) % 360.0, "sx": sx, "sy": sy, "sz": sz}
    if abs(pitch) > 1e-9 or abs(roll) > 1e-9:
        out.update({"pitch": pitch, "roll": roll})
    return out


def world_tris(i):
    """インスタンスの三角形を盤面の座標（m）へ（18 の写像 = UE の Rotator の行列で。検算用）"""
    lt, e, c0 = S2.local(i["key"])
    A = np.array(lt, np.float64) + np.array([c0[0], c0[1], c0[2]])     # glb の原点からの局所（u = X・v = Y〔glTF z〕・h = Z）
    A = A * np.array([i["sx"], i["sy"], i["sz"]])
    X, Y, Z = (np.array(v) for v in ue_rot(float(i.get("pitch", 0.0)), -float(i["yaw"]), float(i.get("roll", 0.0))))
    W = A[:, :, 0:1] * X + A[:, :, 1:2] * Y + A[:, :, 2:3] * Z      # UE の座標（m）
    W = W + np.array([i["x"], -i["y"], i["z"]])
    W[:, :, 1] *= -1.0                                                # 盤面の座標へ（y の向き）
    return W


def self_test():
    """inst_axes の yaw だけの置き方 = S2._inst と同じ値か（式の写しの証人）"""
    _t, e, c = S2.local(KEY_WINCH)
    for yaw in (0.0, 35.0, 325.0, 123.4):
        a = S2._inst("t", KEY_WINCH, "t", 10.0, -20.0, 1.5, yaw, 2.0, 3.0, 4.0)
        cs, sn = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        b = inst_axes("t", KEY_WINCH, "t", (10.0, -20.0, 1.5 + e[2] / 2.0 * 4.0), (cs, sn, 0.0), (0.0, 0.0, 1.0), 2.0, 3.0, 4.0)
        d = max(abs(a[k] - b[k]) for k in ("x", "y", "z")) + abs(((a["yaw"] - b["yaw"] + 180.0) % 360.0) - 180.0)
        assert d < 1e-6 and "pitch" not in b, "🔴 C-4H 段 4: inst_axes が S2._inst と違う（yaw %.1f・差 %.2e）" % (yaw, d)
    return True


# ---------------------------------------------------------------- 設計の obox の記録（形は変えない）
def obox_begin():
    """設計の台本が c2p_tools.obox（seg_box も中で呼ぶ）で書く箱を記録する包みへ替える（形は前と同じ = 元の関数を呼ぶだけ）"""
    T = sys.modules.get("c2p_tools")
    if T is None or getattr(T, "_s5_rec", None) is not None:
        return None
    rec, orig = [], T.obox

    def obox_rec(m, c, u, v, w, hu, hv, hw):
        i0 = len(m.I) // 3
        orig(m, c, u, v, w, hu, hv, hw)
        rec.append({"m": m, "i0": i0, "i1": len(m.I) // 3, "c": tuple(c), "u": tuple(u), "v": tuple(v), "w": tuple(w), "h": (hu, hv, hw)})
    T.obox = obox_rec
    T._s5_rec = (orig, rec)
    return rec


def obox_end(B):
    """包みを外す（B = None = 設計の台本が落ちたとき = 外すだけ）"""
    T = sys.modules.get("c2p_tools")
    if T is None or getattr(T, "_s5_rec", None) is None:
        if B is not None:
            B.obox_rec = getattr(B, "obox_rec", None) or []
        return
    orig, rec = T._s5_rec
    T.obox = orig
    T._s5_rec = None
    if B is None:
        return
    ids = {id(m): k for k, m in B.M.items()}
    B.obox_rec = [dict({k: v for k, v in r.items() if k != "m"}, cls=ids.get(id(r["m"]))) for r in rec]


def _near(h, want, tol=0.02):
    return all(abs(a - b) <= tol for a, b in zip(h, want))


def _box_tri_check(src, b, i0, i1, inside):
    """三角形 i0〜i1 の頂点が全部「その形の中」か（記録と網の照らし）"""
    for t in range(i0, i1):
        for k in range(3):
            if not inside(src.P[src.I[3 * t + k]]):
                raise SystemExit("🔴 C-4H 段 4: 類 %s の三角形 %d の頂点が %s の外（記録と網がずれた）= 建てない" % (b["cls"], t, b["name"]))


def _in_box(b):
    cs, sn = math.cos(math.radians(b["yaw"])), math.sin(math.radians(b["yaw"]))

    def f(p):
        du, dv = (p[0] - b["x"]) * cs + (p[1] - b["y"]) * sn, -(p[0] - b["x"]) * sn + (p[1] - b["y"]) * cs
        return abs(du) <= b["L"] / 2 + 1e-3 and abs(dv) <= b["T"] / 2 + 1e-3 and b["z"] - 1e-3 <= p[2] <= b["z"] + b["H"] + 1e-3
    return f


def _in_obox(o):
    def f(p):
        d = [p[k] - o["c"][k] for k in range(3)]
        return all(abs(_dot(d, ax)) <= h + 1e-3 for ax, h in ((o["u"], o["h"][0]), (o["v"], o["h"][1]), (o["w"], o["h"][2])))
    return f


# ---------------------------------------------------------------- 置き方
def build(B):
    """設計 B（obox の記録つき）→ {"instances", "lines", "drop": {類: 除く三角形の集合}, "feet": [(x, y, yaw, L, T, z0, z1)], "slots": 物差しの置き場, "report"}"""
    assert self_test()
    boxes = [b for b in (getattr(B, "boxes", None) or []) if b["cls"] in ("PH_SOLID", "PH_STONE") and b["base"].startswith("tb_")]
    obs = [o for o in (getattr(B, "obox_rec", None) or []) if o.get("cls") == "PH_STONE"]
    inst, lines, slots, feet = [], [], [], []
    drop = {"PH_SOLID": set(), "PH_STONE": set()}
    rep = {"tower": [], "beam": [], "cw": [], "winch": [], "saddle": []}
    # ---- E4 軸の塔（◎）: 箱 5 × 5 × 26 → TB_TOWER_STACK 段。高さ = 一様の倍率・長さと厚み = 帯の面の中央値を当たりの面へ（cc_face_fit.fit の両面 + 端）
    towers = [b for b in boxes if b["cls"] == "PH_SOLID" and b["base"].startswith("tb_tower_") and not b["base"].startswith("tb_tower_foot")]
    tris_t, ext_t, _c = S2.local(KEY_TOWER)
    for b in towers:
        Hs = b["H"] / TB_TOWER_STACK
        f = FF.fit(tris_t, ext_t, ("遮蔽", b["L"], b["T"], Hs, 2), S2._MAPS, KEY_TOWER)
        u = Hs / ext_t[2]
        kL, kT = float(f["kL"]), float(f["kT"])
        Lp, Tv = ext_t[0] * u * kL, ext_t[1] * u * kT
        med = S2.face_meds(KEY_TOWER, Hs, Lp)
        uc, vc = 0.5 * (med["-L"] - med["+L"]) * Lp, 0.5 * (med["-T"] - med["+T"]) * Tv      # 帯の面の中央値でできる箱の中心（資産の局所）
        sg = int(b["base"].rsplit("_", 1)[1])
        yaw = b["yaw"] + (0.0 if sg > 0 else 180.0)            # 溝のある面（+T）を橋の中心線へ向ける
        cs, sn = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        x0, y0 = b["x"] - (uc * cs + vc * sn), b["y"] - (uc * sn - vc * cs)
        i_first = len(inst)
        for j in range(TB_TOWER_STACK):
            inst.append(S2._inst("s5_tower", KEY_TOWER, "tower_%s_%d" % (b["base"][len("tb_tower_"):], j), x0, y0, b["z"] + j * Hs, yaw, kL * u, kT * u, u))
        slots.append({"kind": "s5_tower", "key": KEY_TOWER, "name": b["name"], "cx": b["x"], "cy": b["y"], "L": b["L"], "T": b["T"], "H": Hs, "yaw": b["yaw"], "z0": b["z"],
                      "sides": [1.0, -1.0], "n": 1, "kL": kL, "kT": kT, "i0": i_first})
        rep["tower"].append({"name": b["name"], "kL": kL, "kT": kT, "u": u, "fit": {k: f[k] for k in ("p5", "p95", "mean", "end_p5", "end_p95", "pass")}})
        _box_tri_check(B.M["PH_SOLID"], b, b["i0"], b["i1"], _in_box(b))
        drop["PH_SOLID"].update(range(b["i0"], b["i1"]))
    # ---- E5 天秤の腕: 箱 30 × 1.6 × 1.6（a_out → a_in・倒れた姿の向き）→ 3 節（一様の倍率 = 1 節 10m）
    tris_b, ext_b, _c = S2.local(KEY_BEAM)
    beams = [o for o in obs if _near(o["h"][1:], (0.8, 0.8)) and o["h"][0] > 5.0]
    a_outs = []
    for k, o in enumerate(beams):
        Lb = 2.0 * o["h"][0]
        s = (Lb / TB_BEAM_SEG) / ext_b[0]
        for j in range(TB_BEAM_SEG):
            t = (j + 0.5) * Lb / TB_BEAM_SEG - Lb / 2.0
            ctr = tuple(o["c"][q] + o["u"][q] * t for q in range(3))
            inst.append(inst_axes("s5_stone", KEY_BEAM, "beam_%d_%d" % (k, j), ctr, o["u"], o["w"], s, s, s))
        a_out = tuple(o["c"][q] - o["u"][q] * o["h"][0] for q in range(3))
        under = ext_b[2] * s / 2.0 / max(1e-6, math.sqrt(o["u"][0] ** 2 + o["u"][1] ** 2))     # 腕の芯から下面までの鉛直の距離（傾き 12° の分）
        a_outs.append((a_out, under))
        rep["beam"].append({"seg": TB_BEAM_SEG, "scale": s, "T": ext_b[1] * s, "H": ext_b[2] * s, "tilt_deg": math.degrees(math.asin(abs(o["u"][2])))})
        _box_tri_check(B.M["PH_STONE"], {"cls": "PH_STONE", "name": "腕 %d" % k}, o["i0"], o["i1"], _in_obox(o))
        drop["PH_STONE"].update(range(o["i0"], o["i1"]))
    # ---- E6 釣り合い重り: 箱 4.4 × 4.4 × 6（腕の外の端の下）+ 吊りの鎖（1m）→ 資産 1 個（輪の頂 = 腕の下面・水平の差し渡し 4.4m）
    tris_w, ext_w, _c = S2.local(KEY_CW)
    cws = [o for o in obs if _near(o["h"], (2.2, 2.2, 3.0))]
    hangers = [o for o in obs if _near(o["h"][1:], (0.18, 0.18)) and o["h"][0] < 2.0]
    for k, o in enumerate(cws):
        a_out, under = min(a_outs, key=lambda q: math.hypot(q[0][0] - o["c"][0], q[0][1] - o["c"][1]))
        assert math.hypot(a_out[0] - o["c"][0], a_out[1] - o["c"][1]) < 0.05, "🔴 C-4H 段 4: 重りの真上に腕の外の端が無い"
        s = TB_CW_SPAN / max(ext_w[0], ext_w[1])
        top = a_out[2] - under + CW_RING_INTO_BEAM
        yaw = math.degrees(math.atan2(o["u"][1], o["u"][0]))
        inst.append(S2._inst("s5_stone", KEY_CW, "cw_%d" % k, a_out[0], a_out[1], top - ext_w[2] * s, yaw, s, s, s))
        rep["cw"].append({"scale": s, "H": ext_w[2] * s, "top": top, "bottom": top - ext_w[2] * s, "box_bottom": o["c"][2] - o["h"][2]})
        _box_tri_check(B.M["PH_STONE"], {"cls": "PH_STONE", "name": "重り %d" % k}, o["i0"], o["i1"], _in_obox(o))
        drop["PH_STONE"].update(range(o["i0"], o["i1"]))
    for k, o in enumerate(hangers):
        _box_tri_check(B.M["PH_STONE"], {"cls": "PH_STONE", "name": "吊りの鎖 %d" % k}, o["i0"], o["i1"], _in_obox(o))
        drop["PH_STONE"].update(range(o["i0"], o["i1"]))        # 重りの資産の輪が吊りの役を持つ
    # ---- E9 巻き上げ機の小屋: 箱（段丘 −14 〜 +6m・8 × 6）→ 床から上 = 資産（高さ = 一様の倍率）・下 = 橋脚の材の足（類 PXA_S5_STONE_PIER）
    tris_n, ext_n, _c = S2.local(KEY_WINCH)
    dm = getattr(B, "_design_mod", None)
    assert dm is not None and hasattr(dm, "Z_ROAD"), "🔴 C-4H 段 4: 設計の床の高さ（Z_ROAD）を読めない = 小屋の高さを決められない"
    z_floor = float(dm.Z_ROAD)
    for b in [b for b in boxes if b["base"].startswith("tb_winch_")]:
        top = b["z"] + b["H"]
        u = (top - z_floor) / ext_n[2]
        inst.append(S2._inst("s5_stone", KEY_WINCH, "winch_%s" % b["base"][len("tb_winch_"):], b["x"], b["y"], z_floor, b["yaw"], u, u, u))   # +T（口の側）= 橋の中心線へ
        feet.append((b["x"], b["y"], b["yaw"], ext_n[0] * u, ext_n[1] * u, b["z"], z_floor))
        rep["winch"].append({"scale": u, "L": ext_n[0] * u, "T": ext_n[1] * u, "H": ext_n[2] * u, "box": (b["L"], b["T"]), "foot": (b["z"], z_floor)})
        _box_tri_check(B.M["PH_STONE"], b, b["i0"], b["i1"], _in_box(b))
        drop["PH_STONE"].update(range(b["i0"], b["i1"]))
    # ---- E10 受け台: 箱（水道橋の上 z 12・4 × 10 × 2.12）→ 一様の倍率（高さ = 箱の高さ）・長手を葉の幅の向きへ・横に 3 個（伸ばさない）
    if TB_SADDLE == "row3":
        tris_s, ext_s, _c = S2.local(KEY_SADDLE)
        for b in [b for b in boxes if b["base"].startswith("tb_saddle_")]:
            u = b["H"] / ext_s[2]
            Ln = ext_s[0] * u
            n = max(1, int(round(b["T"] / Ln)))
            if n * Ln > b["T"] + 1e-6:
                n -= 1
            yaw = b["yaw"] + 90.0
            cs, sn = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
            for j in range(n):
                t = (j + 0.5 - n / 2.0) * Ln
                inst.append(S2._inst("s5_stone", KEY_SADDLE, "saddle_%s_%d" % (b["base"][len("tb_saddle_"):], j), b["x"] + t * cs, b["y"] + t * sn, b["z"], yaw, u, u, u))
            rep["saddle"].append({"scale": u, "n": n, "L": Ln, "T": ext_s[1] * u, "H": b["H"], "covered_m": n * Ln, "box": (b["L"], b["T"])})
            _box_tri_check(B.M["PH_STONE"], b, b["i0"], b["i1"], _in_box(b))
            drop["PH_STONE"].update(range(b["i0"], b["i1"]))
    # ---- 数の照らし（設計の形が変わったら止まる = 黙って替えない・黙って残さない）
    want = {"tower": 4, "beam": 4, "cw": 4, "hanger": 4, "winch": 2, "saddle": 2 if TB_SADDLE == "row3" else 0}
    got = {"tower": len(towers), "beam": len(beams), "cw": len(cws), "hanger": len(hangers), "winch": len(rep["winch"]), "saddle": len(rep["saddle"])}
    if got != want:
        raise SystemExit("🔴 C-4H 段 4: 可動橋の仮の形の数が設計と違う（%s ≠ %s）= 建てない" % (got, want))
    n_by = {}
    for i in inst:
        n_by[i["key"]] = n_by.get(i["key"], 0) + 1
    rt, rb, rc_, rw, rs = rep["tower"], rep["beam"], rep["cw"], rep["winch"], rep["saddle"]
    lines.append("[S5-TB] 可動橋の部品（xgear.CCKitAsset s5_tower %d・s5_stone %d・当たりは前の箱のまま）: 資産 %d 個 = %s ｜ 塔 %d 本 × %d 段（長さの倍率 %.3f〜%.3f・厚み %.3f〜%.3f）｜ 腕 %d 本 × %d 節（一様 ×%.2f・太さ %.2f × %.2fm・傾き %.1f°）｜ 重り %d（×%.2f・高さ %.2fm・底 %.1f〜%.1fm〔前の箱の底 %.1fm〕）｜ 小屋 %d（×%.2f・%.2f × %.2f × %.2fm・足 段丘 %.1f〜床 %.2fm）｜ 受け台 %s" % (
        CS.KINDS["s5_tower"][0], CS.KINDS["s5_stone"][0], len(inst), "・".join("%s %d" % (k.replace("CC_TB_", ""), v) for k, v in sorted(n_by.items())),
        len(rt), TB_TOWER_STACK, min(r["kL"] for r in rt), max(r["kL"] for r in rt), min(r["kT"] for r in rt), max(r["kT"] for r in rt),
        len(rb), TB_BEAM_SEG, rb[0]["scale"], rb[0]["T"], rb[0]["H"], rb[0]["tilt_deg"],
        len(rc_), rc_[0]["scale"], rc_[0]["H"], min(r["bottom"] for r in rc_), max(r["bottom"] for r in rc_), rc_[0]["box_bottom"],
        len(rw), rw[0]["scale"], rw[0]["L"], rw[0]["T"], rw[0]["H"], rw[0]["foot"][0], rw[0]["foot"][1],
        ("%d か所 × %d 個（×%.2f・%.2f × %.2f × %.2fm・葉の幅 %.0fm のうち %.2fm・奥行き %.2fm / 箱 %.0fm）" % (len(rs), rs[0]["n"], rs[0]["scale"], rs[0]["L"], rs[0]["T"], rs[0]["H"], rs[0]["box"][1], rs[0]["covered_m"], rs[0]["T"], rs[0]["box"][0])) if rs else "仮の形のまま（TB_SADDLE = off）"))
    lines.append("[S5-TB] 棚（置かない = 仮の形 / 手続きの形のまま）: " + " ｜ ".join("%s = %s" % (k.replace("CC_TB_", ""), v) for k, v in TB_SHELF.items()))
    return {"instances": inst, "lines": lines, "drop": drop, "feet": feet, "slots": slots, "report": rep}


def verify(res):
    """◎ 塔: 置いた後の頂点で物差しを測り直す（S2.verify = 置き場の局所で、触れる面と端の面のずれ）。帯 = 今の決まり（床 +0.15〜+1.01m）で外れたら建てない。
       🔴 OPERATOR（当たりの箱の高さ 1.26m）の帯 +0.15〜+1.41m でも測って印字する（決まりではない = 名指し・cc_face_fit の頭書き）"""
    sub = {"instances": res["instances"], "report": {"slots": res["slots"]}}
    out_a, rows_a = S2.verify(sub)
    bh0 = FF.BAND_HI
    try:
        FF.BAND_HI = FF.BAND_LO + 1.26
        out_b, rows_b = S2.verify(sub)
    finally:
        FF.BAND_HI = bh0
    lines = [ln.replace("[S2-RULER]", "[S5-RULER] 帯 +%.2f〜+%.2fm:" % (FF.BAND_LO, bh0)) for ln in out_a]
    lines += [ln.replace("[S2-RULER]", "[S5-RULER] 帯 +%.2f〜+%.2fm（OPERATOR = 名指し・決まりではない）:" % (FF.BAND_LO, FF.BAND_LO + 1.26)) for ln in out_b]
    bad = sum(1 for r in rows_a if not r[6])
    return lines, rows_a, rows_b, bad


def make_rest(B, res, K):
    """類 PH_SOLID・PH_STONE から、資産へ替えた形の三角形だけを除いた写し（PXA_S5_*）と、巻き上げ機の小屋の足（類 PXA_S5_STONE_PIER）を B.M へ足す。
       前の類は触らない（網はバイト一致のまま）。戻り = {類: 三角形の数}"""
    out = {}
    for src, name in (("PH_SOLID", "PXA_S5_TOWER_PH_SOLID"), ("PH_STONE", "PXA_S5_STONE_PH_STONE")):
        m0 = B.M.get(src)
        if m0 is None:
            continue
        n = len(m0.I) // 3
        m = K.G.Mesh(name)
        for t in range(n):
            if t not in res["drop"][src]:
                m.tri_flat(*(m0.P[m0.I[3 * t + k]] for k in range(3)))
        B.M[name] = m
        out[name] = {"src": src, "tris": len(m.I) // 3, "src_tris": n, "dropped": len(res["drop"][src])}
    if res["feet"]:
        m = K.G.Mesh("PXA_S5_STONE_PIER")
        for (x, y, yaw, L, T, z0, z1) in res["feet"]:
            cs, sn = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
            pts = [(x + a * L / 2 * cs - b_ * T / 2 * sn, y + a * L / 2 * sn + b_ * T / 2 * cs) for a, b_ in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            m.quad_flat((pts[0][0], pts[0][1], z1), (pts[1][0], pts[1][1], z1), (pts[2][0], pts[2][1], z1), (pts[3][0], pts[3][1], z1))      # 頂
            for q in range(4):
                p0, p1 = pts[q], pts[(q + 1) % 4]
                m.quad_flat((p0[0], p0[1], z0), (p1[0], p1[1], z0), (p1[0], p1[1], z1), (p0[0], p0[1], z1))                                # 側面
        B.M["PXA_S5_STONE_PIER"] = m
        out["PXA_S5_STONE_PIER"] = {"src": "PIER", "tris": len(m.I) // 3, "feet": len(res["feet"])}
    return out
