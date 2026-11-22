# -*- coding: utf-8 -*-
"""β の盤面の見えの直し（Ric 2026-11-22〜23・docs/78 §5o-6）: 渓谷（CC_FAR_CANYON_01 = 片側の台地 × 2・CC_FAR_CANYON_02 = 崩れたかけら）を置く。
   真実源 = 設計の B.canyon（design_c2p.CANYON）。当たり無し・影なし・見えだけ（近い台地と同じ扱い = 種類 s7_canyon は s4_mesa と同じビット）。
   置き方: 谷の軸 = 盤面から見て放射の向き（西）。片側の台地を 2 つ、長手を軸に沿わせ、1 つを 180° 回して崖の面（資産の +v = glTF の +Z）を向かい合わせる。
     盤面 = 置き場 + u·(cos, sin) + v·(sin, −cos)（cc_stage2._inst と同じ写像）= yaw の資産の +v は方位 yaw − 90° を向く。
   流れる水と滝は PV 用だけ = ここでは置かない。場所だけを配置ファイルの param（pv_canyon）に書く（C++ が xgear.CCPv 1 のときだけ読んで置く）。"""
import math

import cc_stage2 as S2

KEY_WALL = "CC_FAR_CANYON_01"
KEY_CHUNK = "CC_FAR_CANYON_02"
KIND = "s7_canyon"


def build(B, A):
    cz = getattr(B, "canyon", None)
    if not cz:
        return None
    miss = [k for k in (KEY_WALL, KEY_CHUNK) if k not in A or A[k].get("missing")]
    if miss:
        raise SystemExit("🔴 渓谷: 置く資産の conform が無い（%s）= tools/cc_kit_intake.py を先に" % ", ".join(miss))
    aw, ac = A[KEY_WALL], A[KEY_CHUNK]
    u = float(cz["u"])
    Lw, Tw, Hw = aw["L"] * u, aw["T"] * u, aw["H"] * u
    az = math.radians(float(cz["axis_az"]))                 # 谷の軸の向き（盤面の中心 → 谷の奥）
    ax, ay = math.cos(az), math.sin(az)
    nx, ny = -ay, ax                                        # 軸の左手（反時計回り 90°）
    r0, gap0, gap1 = float(cz["mouth_r"]), float(cz["gap_mouth"]), float(cz["gap_back"])
    zb = float(cz["z_bottom"])
    taper = math.degrees(math.atan2(0.5 * (gap0 - gap1), Lw))   # 奥へ向かって狭まる角（片側）
    inst, lines, walls = [], [], []
    for side in (+1, -1):
        # 壁の箱の中心: 軸に沿って口 + L / 2・横へ（口と奥の幅の平均 / 2 + T / 2）
        gm = 0.5 * (gap0 + gap1)
        cx = (r0 + 0.5 * Lw) * ax + side * (0.5 * gm + 0.5 * Tw) * nx
        cy = (r0 + 0.5 * Lw) * ay + side * (0.5 * gm + 0.5 * Tw) * ny
        # 崖の面（+v）を谷へ向ける: +v の向き = yaw − 90°。左手の壁（side +1）は +v を右手（−n）へ = yaw − 90 = 軸 − 90 → yaw = 軸。右手の壁は 180° 回す
        yaw = (math.degrees(az) + (0.0 if side > 0 else 180.0) + (-side) * taper * (1.0 if cz.get("taper", True) else 0.0)) % 360.0
        if cz.get("flip_face"):
            yaw = (yaw + 180.0) % 360.0                     # 資産の崖の面が −v の側だった時の口（枚で確かめて決める）
        inst.append(S2._inst(KIND, KEY_WALL, "canyon_wall_%s" % ("L" if side > 0 else "R"), cx, cy, zb, yaw, u, u, u))
        walls.append({"side": side, "cx": round(cx, 2), "cy": round(cy, 2), "yaw": round(yaw, 2)})
    for k, ch in enumerate(cz.get("chunks") or []):
        uc = float(ch["u"])
        inst.append(S2._inst(KIND, KEY_CHUNK, "canyon_chunk_%d" % k, float(ch["x"]), float(ch["y"]), float(ch.get("z_bottom", zb)), float(ch.get("yaw", 0.0)), uc, uc, uc))
        lines.append("[S7-CANYON] かけら %d: (%.0f, %.0f)・倍率 %.0f = %.0f × %.0f × 高さ %.0f m（頂 z %.0f）・向き %.0f°" % (
            k, ch["x"], ch["y"], uc, ac["L"] * uc, ac["T"] * uc, ac["H"] * uc, float(ch.get("z_bottom", zb)) + ac["H"] * uc, float(ch.get("yaw", 0.0))))
    top = zb + Hw
    mouth = (r0 * ax, r0 * ay)
    # 試合の場所から見た谷の口の幅（度）: コア・青の拠点・赤の拠点・西の外環
    def ang_w(px, py):
        d = math.hypot(mouth[0] - px, mouth[1] - py)
        return math.degrees(2.0 * math.atan2(0.5 * gap0, d)), d, math.degrees(math.atan2(top - 3.0, d))
    spots = [("コア", 0.0, 0.0), ("青の拠点", 0.0, -196.0), ("赤の拠点", 0.0, 196.0), ("西の外環", -215.0, 0.0), ("東の外環", 215.0, 0.0)]
    lines.insert(0, "[S7-CANYON] 渓谷: 壁 2（%s・倍率 %.0f = 長さ %.0f × 厚み %.0f × 高さ %.0f m・底 z %.0f・頂 z %.0f）・谷の軸 %.0f°・口 = 中心から %.0f m・谷の幅 口 %.0f m → 奥 %.0f m（片側 %.1f° 狭まる）・奥 = 中心から %.0f m ｜ 当たり無し・影なし・種類 %s" % (
        KEY_WALL, u, Lw, Tw, Hw, zb, top, math.degrees(az), r0, gap0, gap1, taper, r0 + Lw, KIND))
    lines.insert(1, "[S7-CANYON] 見える大きさ（口の幅の角・距離・頂の仰角）: " + " / ".join("%s %.1f°・%.0f m・%.1f°" % ((n,) + ang_w(x, y)) for n, x, y in spots))
    # PV 用の水と滝の場所（param）: 軸の向き・口の距離・壁の長さ・谷の幅 口 / 奥・水面の高さ・滝の落ちる先（雲海）
    pv = "%.1f,%.1f,%.1f,%.1f,%.1f,%.1f,%.1f" % (math.degrees(az), r0, Lw, gap0, gap1, float(cz.get("water_z", zb + 0.32 * Hw)), float(cz.get("cloud_z", -60.0)))
    return {"instances": inst, "lines": lines, "walls": walls, "pv_param": pv, "top_z": top,
            "report": {"u": u, "L": round(Lw, 1), "T": round(Tw, 1), "H": round(Hw, 1), "mouth_r": r0, "gap": [gap0, gap1], "top_z": round(top, 1), "walls": walls}}
