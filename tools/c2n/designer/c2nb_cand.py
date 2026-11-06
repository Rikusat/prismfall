# -*- coding: utf-8 -*-
"""C-2N-B §0 (2): R15 のコアの高さの候補（30 / 35 / 40 / 45m）を数で比べる（描かない = 解析の計器 c2nb_view.py・陽性対照 = C-2N の N1 で描いた型抜きと一致）。
   各候補 = design_c2nb.make(core_h=H)（底の幅 ÷ 高さ = 0.90・制圧エリア = 台の縁から幅 12m・遮蔽 = 縁 + 10m）:
     ① d1（青の出撃点 → 北・カメラはコアから 187m）でコアが画面の何 %・上から何 %
     ② 頂が画面に入る距離（中央の道を北へ・機体からコアの中心まで）= 床の高さ（坂・闘技場 −5.9）を道ごとに読む / 平らな z 0 の床なら
     ③ 経路（中央・側面・前進・外環）の D と帯 ④ 制圧エリアの面積（式 / 走れる面の格子）
   py -3 -B -X utf8 c2nb_cand.py → c2nb_cand.json"""
import contextlib
import io
import json
import math
import os
import sys

H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(H, "..", "kit"))
sys.path.insert(0, H)
import numpy as np  # noqa: E402
import c2n_kit as K  # noqa: E402
import design_default as D  # noqa: E402
import design_c2nb as C  # noqa: E402
import c2nb_route as RT  # noqa: E402
import c2nb_view as V  # noqa: E402

CANDS = (30.0, 35.0, 40.0, 45.0)
TOP = K.CAM_TOP_EL


def apex_in_frame(B, apex_z, lane_x=0.0):
    """中央の道（x = lane_x）を北へ進む機体: 機体がコアの中心から d のとき、カメラ = (lane_x, −(d + 3))・床 + 1.45。
       頂の仰角が画面の上端（+20.5°）を超える = 頂が切れる。戻り = 頂が画面に入っている最も近い d（m・0.5m 刻み）"""
    best = None
    for k in range(400, 20, -1):
        d = k * 0.5
        y = -(d + 3.0)
        z = RT.z_at(B, lane_x, y)
        if z is None:
            z = B.floor_z(lane_x, y)
        el = math.degrees(math.atan2(apex_z - (z + K.CAM_H), math.hypot(lane_x, d + 3.0)))
        if el <= TOP:
            best = d
        else:
            break
    return best


def zone_cells(B, r_in, r_out):
    R = B._R
    X, Y = np.meshgrid(R["x0"] + (np.arange(R["nx"]) + 0.5) * R["res"], R["y0"] + (np.arange(R["ny"]) + 0.5) * R["res"])
    rr = np.hypot(X, Y)
    return float(((R["top"] > -1e8) & (rr >= r_in) & (rr <= r_out)).sum()) * R["res"] ** 2


def routes_of(B):
    N = B.numbers()
    out = {}
    for r in N["routes"]:
        if r["team"] != "A":
            continue
        out[r["name"]] = {"L": r["L"], "D": [x["D"] for x in r["roles"]], "D_meas": [x["D_meas"] for x in r["roles"]],
                          "travel": [x["travel"] for x in r["roles"]], "kind": r["kind"], "spawn": r["spawn"], "slope": r["slope_max"]}
    return out, N


def main():
    rows = []
    # 比べる相手 = C-2N（55m の冠・N1 と N2）
    for var in ("N1", "N2"):
        with contextlib.redirect_stdout(io.StringIO()):
            B = D.make(var)
        B.raster()
        S = V.Scene(B)
        cams = {c["name"]: c for c in B.cams}
        r1 = V.visible_frac(B, cams["d1"], ("CORE", "CRADLE", "RELIC"), S)
        apex = max(p[2] for p in B.M["CORE"].P)
        zs = [p[2] for p in B.M["CORE"].P]
        xs = [p[0] for p in B.M["CORE"].P]
        rows.append({"label": "C-2N %s（冠 55m）" % var, "H": apex - (-5.9 if var == "N2" else 0.0), "apex": apex,
                     "width": max(xs) - min(xs), "ratio": (max(xs) - min(xs)) / (apex - min(zs)),
                     "d1": r1, "cut": apex_in_frame(B, apex, -7.5), "cut_flat": (apex - (0.05 + K.CAM_H)) / math.tan(math.radians(TOP)) - 3.0,
                     "zone": [7.0, 20.0], "zone_area": math.pi * (20 ** 2 - 7 ** 2), "routes": None})
        print("[CAND] %s 頂 z %.1f・d1 %.2f%%（上から %s）・頂が入る距離 %.1fm" % (rows[-1]["label"], apex, 100 * r1["frac"], r1["rows"], rows[-1]["cut"] or -1))
    for Hc in CANDS:
        with contextlib.redirect_stdout(io.StringIO()):
            B = C.make(core_h=Hc)
        c2 = B.c2nb
        S = V.Scene(B)
        cams = {c["name"]: c for c in B.cams}
        r1 = V.visible_frac(B, cams["d1"], ("CORE", "CRADLE", "RELIC"), S)
        rts, N = routes_of(B)
        apex = c2["core"]["apex"]
        fwd = rts["fwd_sub"]
        wait = max(K.RESPAWN_S, K.BAND[0] - fwd["travel"][0])
        row = {"label": "C2NB %.0fm" % Hc, "H": Hc, "apex": apex, "width": 2 * c2["core"]["half"], "ratio": c2["core"]["ratio"],
               "tris": c2["core"]["tris"], "r_in": c2["r_in"], "r_out": c2["r_out"], "r_cov": c2["r_cov"], "reach": c2["reach"],
               "zone_area": c2["zone_area_formula"], "zone_cells": zone_cells(B, c2["r_in"], c2["r_out"]),
               "d1": r1, "cut": apex_in_frame(B, apex, -7.5), "cut_flat": (apex - (0.05 + K.CAM_H)) / math.tan(math.radians(TOP)) - 3.0,
               "routes": rts, "fwd_wait": wait, "area": N["area"], "plaza": N.get("plaza_area"),
               "crys_bad": B.check_bad, "solid_bad": B.solid_bad,
               "band_ok": all((r["D"][0] >= K.BAND[0] and r["D"][-1] <= K.BAND[1]) for nm, r in rts.items() if r["spawn"] == "base" and r["kind"] != "outer")}
        rows.append(row)
        print("[CAND] %s 幅 %.1f（比 %.2f）・頂 z %.1f・制圧 r %.1f〜%.1f（%.0f m²）・d1 %.2f%%（上から %s）・頂が入る距離 %.1fm（平らなら %.1fm）・"
              "中央 %.1fm D(A) %.2fs・側面 %.1fm D(D) %.2fs・前進 %.1fm 待ち %.1fs・帯 %s・結晶の違反 %d・当たり %d" % (
                  row["label"], row["width"], row["ratio"], apex, row["r_in"], row["r_out"], row["zone_area"], 100 * r1["frac"], r1["rows"],
                  row["cut"] or -1, row["cut_flat"], rts["center"]["L"], rts["center"]["D"][0], rts["flank_W"]["L"], rts["flank_W"]["D"][-1],
                  fwd["L"], wait, "✅" if row["band_ok"] else "🔴", row["crys_bad"], row["solid_bad"]))
    io.open(os.path.join(H, "c2nb_cand.json"), "w", encoding="utf-8").write(json.dumps(rows, ensure_ascii=False, indent=1, default=float))


if __name__ == "__main__":
    main()
