# -*- coding: utf-8 -*-
"""C-2N-B: CC の建てる道具（リポジトリ tools/c2n/kit/export_ue.py・読むだけ）の検査を C2NB に当てる = 2 通り目の計器。
   ① solid_overlaps（0.5m 格子・走れる面の上の当たり）② make_loops（坂の周回が作れるか = 遮蔽の脇の通り幅）。
   陽性対照 = 土台 make("N2", outer="walk")（CC が見つけた胸壁 00〜02・08〜10・標が出ること）。py -3 -B -X utf8 c2nb_cc_checks.py → c2nb_cc_checks.json"""
import contextlib
import io
import json
import os
import sys

H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(H, "..", "kit"))
sys.path.insert(0, H)
import c2n_kit as K  # noqa: E402,F401  （作業場所の道具 = 型抜きの類を足した版を先に読む）
import design_default as D  # noqa: E402
import design_c2nb as C  # noqa: E402

REPO_KIT = r"C:\Users\佐藤　陸\prismfall\prismfall\tools\c2n\kit"
sys.path.insert(1, REPO_KIT)
sys.path.insert(2, r"C:\Users\佐藤　陸\prismfall\prismfall\tools")
import export_ue as EX  # noqa: E402


def ramps_raster(B, ew_ends, res=0.5):
    """2 通り目の坂の計器（CC と同じ 0.5m のラスタ）: 口ごとに坂の軸に沿って 5 本の線（中心・± 幅/4・± 幅/2 − 1m）を 5cm おきに歩き、
       通る格子が変わるたびに、2 つの格子の中心の差を「軸に射影した距離」で割る（CC が見た 10° = 斜めの隣の格子の差を 0.5m で割った読み）。
       r 0.25m 未満の射影（横に並ぶ格子）は勾配に使わない。継ぎ目 = 坂の端 ±0.6m の中の格子どうしの差から「その距離の坂の分」（射影 × tan 坂の勾配）を引いた最大
       ew_ends = 東西の坂の (上端 r, 下端 r)（土台 = (92, 48)・C2NB = (90, 47)）"""
    import math
    R = B.raster(res=res)
    top = R["top"]
    out = []
    for ang, w in D.SPOKES:
        ew = ang in (0, 180)
        r_top, r_bot = ew_ends if ew else (92.0, 48.0)
        tn = (0.05 + 5.9) / (r_top - r_bot)              # 坂の勾配の tan（上端 z 0.05 → 下端 z −5.9）
        ux, uy = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        nx_, ny_ = -uy, ux
        sl, seam_t, seam_b = 0.0, 0.0, 0.0
        for o in (0.0, w / 4.0, -w / 4.0, w / 2.0 - 1.0, -(w / 2.0 - 1.0)):
            cells = []
            r = r_top + 3.0
            while r >= r_bot - 3.0:
                x, y = ux * r + nx_ * o, uy * r + ny_ * o
                i, j = int((x - R["x0"]) / res), int((y - R["y0"]) / res)
                if not cells or cells[-1][:2] != (i, j):
                    cx, cy = R["x0"] + (i + 0.5) * res, R["y0"] + (j + 0.5) * res
                    cells.append((i, j, cx * ux + cy * uy, float(top[j, i])))
                r -= 0.05
            for (i0, j0, r0, z0), (i1, j1, r1, z1) in zip(cells, cells[1:]):
                if z0 < -1e8 or z1 < -1e8:
                    continue
                dz, dr = abs(z1 - z0), abs(r1 - r0)
                rm = (r0 + r1) / 2
                if abs(rm - r_top) <= 0.6:
                    seam_t = max(seam_t, dz - dr * tn)
                elif abs(rm - r_bot) <= 0.6:
                    seam_b = max(seam_b, dz - dr * tn)
                elif r_bot < rm < r_top and dr >= 0.25:
                    sl = max(sl, math.degrees(math.atan2(dz, dr)))
        out.append({"ang": ang, "slope": sl, "seam_top": seam_t, "seam_bot": seam_b})
    B.raster()
    return out


def one(label, B, ew_ends):
    bad, ok = EX.solid_overlaps(B, res=0.5)
    loops, rep = EX.make_loops(B, D.SPOKES)
    rr = ramps_raster(B, ew_ends)
    return {"label": label, "bad": bad, "ok": ok, "loops_ok": len(loops), "loops_all": len(D.SPOKES), "report": rep, "ramps_raster": rr}


def main():
    out = []
    with contextlib.redirect_stdout(io.StringIO()):
        B0 = D.make("N2", outer="walk")
    out.append(one("土台 make(\"N2\", outer=\"walk\")（陽性対照）", B0, (92.0, 48.0)))
    with contextlib.redirect_stdout(io.StringIO()):
        B1 = C.make(routes=False)
    out.append(one("C2NB（design_c2nb.make）", B1, (-C.RAMP_EW[0], -C.RAMP_EW[1])))
    for r in out:
        print("[CC-CHECK] %s ｜ 意図しない当たり %d 個 %s ｜ 意図した物 %d 個 ｜ 周回 %d / %d" % (
            r["label"], len(r["bad"]), "・".join("%s %d" % b for b in r["bad"]) or "なし", len(r["ok"]), r["loops_ok"], r["loops_all"]))
        for ln in r["report"]:
            print("    " + ln)
        print("    坂（0.5m のラスタ・格子の中心の差 ÷ 軸に射影した距離）: " + " / ".join(
            "%03d° 勾配 %.2f°・上 %.1fcm・下 %.1fcm" % (x["ang"], x["slope"], 100 * x["seam_top"], 100 * x["seam_bot"]) for x in r["ramps_raster"]))
    io.open(os.path.join(H, "c2nb_cc_checks.json"), "w", encoding="utf-8").write(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
