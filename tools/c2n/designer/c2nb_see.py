# -*- coding: utf-8 -*-
"""C-2N-B §0 (4)(5)②: 外周から中心が見えるか = 解析の計器（c2nb_view.py・描いた型抜きと並べる 2 通り目）。
   (4) 走行の框（青の 16 か所）ごとに、闘技場の床（ARENA）・制圧の光（ZONE + MARK）・床の線だけ（ZONE）・高い印だけ（MARK）・コアが画面の何 %
       + 遮る前（射影だけ）の %（= 何が隠しているかの読み）
   (5)② 外環を +h m 上げたら（カメラが h だけ上がる・遮る物は同じ）外環の 4 点から床が見え始めるか: h を二分法で探す
       ・幾何（コアの中心を通る線の上）の閉じた式も並べる = 同じ量を 2 通りで
   py -3 -B -X utf8 c2nb_see.py → c2nb_see.json"""
import contextlib
import copy
import io
import json
import math
import os
import sys

H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(H, "..", "kit"))
sys.path.insert(0, H)
import c2n_kit as K  # noqa: E402
import design_c2nb as C  # noqa: E402
import c2nb_view as V  # noqa: E402

GROUPS = {"arena": ("ARENA",), "zone": ("ZONE", "MARK", "MARK2"), "zline": ("ZONE",), "mark": ("MARK", "MARK2"), "core": ("CORE", "CRADLE", "RELIC")}
OUTER = ("gw", "ge", "osw", "ose")
INNER = ("m1", "m2", "m3")
SLOPE_MAX = 8.5
THR_FIRST = 0.0001        # 床が「見え始める」= 画面の 0.01%（800 × 450 で 36 画素）


def raised(cam, h):
    c = copy.deepcopy(cam)
    c["loc"] = [c["loc"][0], c["loc"][1], c["loc"][2] + h]
    return c


def bisect_h(B, cam, S, classes, want, lo=0.0, hi=30.0, it=9, ratio=False):
    """frac（ratio=True なら 見える / 射影）≥ want になる最小の h（m）。hi でも届かなければ None"""
    def f(h):
        r = V.visible_frac(B, raised(cam, h), classes, S)
        return (r["frac"] / r["frac_raw"]) if (ratio and r["frac_raw"] > 0) else r["frac"]
    if f(hi) < want:
        return None
    if f(lo) >= want:
        return 0.0
    for _ in range(it):
        mid = (lo + hi) / 2
        if f(mid) >= want:
            hi = mid
        else:
            lo = mid
    return round(hi, 2)


def closed_form(R_c, z_cam, r_rim, z_rim, r_f, z_f):
    """コアの中心を通る線の上: カメラ（中心から R_c・高さ z_cam）→ 床の点（中心から r_f・手前側）が縁（r_rim・z_rim）を越えて見えるのに要るカメラの高さ"""
    k = (R_c - r_rim) / (R_c - r_f)
    z_need = (z_rim - z_f * k) / (1 - k)
    return z_need - z_cam


def main():
    with contextlib.redirect_stdout(io.StringIO()):
        B = C.make(routes=False)
    c2 = B.c2nb
    S = V.Scene(B)
    cams = {c["name"]: c for c in B.cams if c["kind"] == "drive" and not c["name"].endswith("R")}
    out = {"views": {}, "raise": {}, "closed": {}, "c2nb": {"r_in": c2["r_in"], "r_out": c2["r_out"], "z_arena": c2["z_arena"]}}
    for nm, cam in cams.items():
        row = {}
        for g, cls in GROUPS.items():
            r = V.visible_frac(B, cam, cls, S)
            row[g] = r
        row["dist"] = math.hypot(cam["loc"][0], cam["loc"][1])
        row["cam_z"] = cam["loc"][2]
        out["views"][nm] = row
        print("[C2NB-SEE] %-4s カメラ r %.0fm z %.2f ｜ 床 %.2f%%（射影 %.2f%%）｜ 制圧の光 %.2f%%（射影 %.2f%%）｜ 床の線 %.3f%% / 印 %.2f%% ｜ コア %.2f%%" % (
            nm, row["dist"], row["cam_z"], 100 * row["arena"]["frac"], 100 * row["arena"]["frac_raw"], 100 * row["zone"]["frac"], 100 * row["zone"]["frac_raw"],
            100 * row["zline"]["frac"], 100 * row["mark"]["frac"], 100 * row["core"]["frac"]))
    # (5)② 外環を上げる高さ（外環の 4 点）
    for nm in OUTER:
        cam = cams[nm]
        h_first = bisect_h(B, cam, S, GROUPS["arena"], THR_FIRST)
        h_zone_any = bisect_h(B, cam, S, GROUPS["zline"], THR_FIRST / 10)
        h_zone_half = bisect_h(B, cam, S, GROUPS["zline"], 0.5, ratio=True)
        h_arena_half = bisect_h(B, cam, S, GROUPS["arena"], 0.5, ratio=True)
        prof = {}
        for h in (0.0, 4.0, 8.0, 12.0, 16.0):
            ra = V.visible_frac(B, raised(cam, h), GROUPS["arena"], S)
            rz = V.visible_frac(B, raised(cam, h), GROUPS["zline"], S)
            prof["%g" % h] = {"arena": ra["frac"], "arena_raw": ra["frac_raw"], "zline": rz["frac"], "zline_raw": rz["frac_raw"]}
        out["raise"][nm] = {"h_first": h_first, "h_zone_any": h_zone_any, "h_zone_half": h_zone_half, "h_arena_half": h_arena_half, "profile": prof}
        print("[C2NB-RAISE] %-4s 床が見え始める +%s m ｜ 制圧エリアの線が見え始める +%s m ｜ 線の半分 +%s m ｜ 床の半分 +%s m" % (
            nm, h_first, h_zone_any, h_zone_half, h_arena_half))
    # 幾何の閉じた式（コアの中心を通る線・手前側）: 縁 = 西 / 東の門 → サブ拠点の円の内の縁（r 90・z 0.08）/ 南西・南東 → 中環の内の縁（r 101・z 0.06）
    R_c = 218.0
    zc = C.Z_ROAD + K.CAM_H
    for nm, r_rim, z_rim in (("gw / ge（口の上・サブ拠点の円の内の縁）", 90.0, C.Z_PLAZA), ("osw / ose（口と口の間・中環の内の縁）", 101.0, C.Z_ROAD)):
        out["closed"][nm] = {lab: round(closed_form(R_c, zc, r_rim, z_rim, r_f, c2["z_arena"]), 2)
                             for lab, r_f in (("コアの足元 r_in", c2["r_in"]), ("制圧エリアの外の縁 r_out", c2["r_out"]), ("闘技場の手前の縁 r 50", 50.0))}
        print("[C2NB-CLOSED] %s %s" % (nm, out["closed"][nm]))
    # 坂の長さ（勾配 ≤ 8.5°）
    out["ramp_per_m"] = 1.0 / math.tan(math.radians(SLOPE_MAX))
    io.open(os.path.join(H, "c2nb_see.json"), "w", encoding="utf-8").write(json.dumps(out, ensure_ascii=False, indent=1, default=float))


if __name__ == "__main__":
    main()
