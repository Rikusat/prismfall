# -*- coding: utf-8 -*-
"""C-4H 段 7（設計の役）: 樹を「参照と同じ物差し」で読む = 横から見た投影で、棘 1 本ごとの投影の角（鉛直の上から・右 +）・投影の長さ・先端の高さ（H を 1）を出し、
   参照（ref_001 の画素の線 = subtree7/ref_numbers.json）と並べる。見る向き ψ を 360° 回して、見える数（長い棘の別の向き）と包絡の角の分布も出す。
   投影 = 正射影（参照の框はほぼ水平の遠い視点 = 鉛直の比は保たれる・ref_numbers の注を見よ）+ 透視（距離 1.8 H・目の高さ 1.9 m）の 2 通り。
   py -3 -X utf8 tree_sig.py <ref_numbers.json> <出力の頭> [<見る向き ψ°（既定 = 南西の中州の入口の向き 88.6）>]"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
for p in (os.path.join(HERE, "kit_new"), os.path.join(REPO, "tools", "c2n", "kit"), os.path.join(REPO, "tools")):
    if p not in sys.path:
        sys.path.insert(0, p)
import numpy as np  # noqa: E402
import crystal_tree as CT  # noqa: E402

refp, out = sys.argv[1], sys.argv[2]
psi0 = float(sys.argv[3]) if len(sys.argv) > 3 else 88.6
ref = json.load(open(refp, encoding="utf-8"))
oct_l = CT.oct_local_poly(3.0)
clear_l = 0.069 + CT.CLEAR_M - 1.269
bottom_l = 0.069 - 1.269


def project(c, H, psi, persp=None):
    """結晶の軸（根元 O → 先 O + ax L）を、向き psi（見る向き = カメラ → 樹）の画面へ。戻り = (角°, 長さ ÷ H, 先の高さ ÷ H, 根元の横 ÷ H)"""
    d = np.array([math.cos(math.radians(psi)), math.sin(math.radians(psi)), 0.0])
    r = np.array([d[1], -d[0], 0.0])          # 画面の右（見る向きの右）
    O = c["O"]
    T = c["O"] + c["ax"] * c["L"]
    if persp is None:
        x0, y0, x1, y1 = O @ r, O[2], T @ r, T[2]
    else:
        D, zc = persp       # カメラ = 樹の軸から −d 方向へ D・高さ zc（台座の上面から）
        cam = -d * D + np.array([0.0, 0.0, zc])

        def pr(P):
            v = P - cam
            depth = v @ d
            return (v @ r) / depth * D, (v[2]) / depth * D + zc      # 樹の軸の距離 D の面へ写す（その面で 1 m = 1 m）
        x0, y0 = pr(O)
        x1, y1 = pr(T)
    dx, dy = x1 - x0, y1 - y0
    ang = math.degrees(math.atan2(dx, dy))
    return ang, math.hypot(dx, dy) / H, y1 / H, x0 / H, x1 / H


def signature(cs, H, psi, persp=None):
    rows = []
    for c in cs:
        if not str(c["part"]).startswith(("fan", "center", "heart", "sheath")):
            continue
        a, ln, th, xb, xt = project(c, H, psi, persp)
        rows.append({"part": c["part"], "ang": a, "len": ln, "tip_h": th, "tip_x": xt})
    longs = sorted([q for q in rows if q["len"] >= 0.55 and abs(q["ang"]) >= 3.0 and q["part"].startswith("fan")], key=lambda q: q["ang"])
    # 別の向き = 投影の角が 3° より離れている（重なった棘は 1 本に見える）
    distinct = []
    for q in longs:
        if not distinct or abs(q["ang"] - distinct[-1]["ang"]) > 3.0:
            distinct.append(q)
    env = max([abs(q["ang"]) for q in longs] + [0.0])
    return rows, distinct, env


def env_lr(angs):
    """包絡の別の決まり = 左の外（最小の角）と右の外（最大の角）の絶対値の平均"""
    angs = list(angs)
    if not angs:
        return 0.0
    return 0.5 * (abs(min(angs)) + abs(max(angs)))


def merge3(angs):
    out_ = []
    for x in sorted(angs):
        if not out_ or abs(x - out_[-1]) > 3.0:
            out_.append(x)
    return out_


def main():
    lines = []
    lines.append("[TREE-SIG] 樹を参照と同じ物差しで読む（投影の角 = 鉛直の上から・右 + / 長さ・先の高さ = H を 1）。参照 = %s" % refp)
    R = ref["fan_long"]
    lines.append("  参照（ref_001）の長い棘: %s ｜ 見える別の向き %d・包絡 %.1f°（左右の平均）・外の棘の先の高さ %.2f〜%.2f H" % (
        " / ".join("%+.1f°(%s%.2f)" % (q["ang"], "≥" if q["cut"] else "", q["len_H"]) for q in R), len(R), ref["envelope_deg"], ref["outer_tip_h"][0], ref["outer_tip_h"][1]))
    ra = [q["ang"] for q in R]
    lines.append("  🔴 同じ決まり（3° 以内を 1 本・包絡 = 最大 / 左右の外の平均）で読んだ参照: 別の向き %d（%s）・包絡 最大 %.1f° / 左右の平均 %.1f°（参照の表の 48.4° = 外の 3 本の平均 = 別の決まり）" % (
        len(merge3(ra)), " ".join("%+.1f" % x for x in merge3(ra)), max(abs(x) for x in ra), env_lr(ra)))
    res = {}
    for tier, H in sorted(CT.TIERS.items()):
        cs, col, rec = CT.tree_local(H, oct_l, clear_l, bottom_l)
        for mode, persp in (("正射影", None), ("透視 1.8H", (1.8 * H, 1.9 - 1.2))):
            rows, distinct, env = signature(cs, H, psi0, persp)
            outer = [q for q in rows if q["part"] == "fan_outer"]
            def nd(parts):
                a = sorted(q["ang"] for q in rows if q["part"] in parts)
                out_ = []
                for x in a:
                    if not out_ or abs(x - out_[-1]) > 3.0:
                        out_.append(x)
                return out_
            md, ht = nd(("fan_medium",)), nd(("heart", "sheath"))
            lines.append("  段 %d（H %.0f m）%s・向き ψ %.1f°: 長い棘の別の向き %d（%s）・包絡 %.1f° ｜ 外の群の先の高さ %.2f〜%.2f H ｜ 中心の先 %.2f H ｜ 中くらいの別の向き %d（%s）・心臓（刃 + 縦）の別の向き %d（%s）" % (
                tier, H, mode, psi0, len(distinct), " ".join("%+.0f" % q["ang"] for q in distinct), env,
                min(q["tip_h"] for q in outer), max(q["tip_h"] for q in outer), max(q["tip_h"] for q in rows if q["part"] == "center"),
                len(md), " ".join("%+.0f" % x for x in md), len(ht), " ".join("%+.0f" % x for x in ht)))
            lines.append("    同じ決まり: 別の向き %d・包絡 最大 %.1f° / 左右の平均 %.1f°" % (len(distinct), env, env_lr([q["ang"] for q in rows if q["len"] >= 0.55 and abs(q["ang"]) >= 3.0 and q["part"].startswith("fan")])))
        # 向きを回した分布（正射影）
        ns, envs = [], []
        for psi in range(0, 360, 5):
            _r, dd, ee = signature(cs, H, float(psi))
            ns.append(len(dd))
            envs.append(ee)
        res[tier] = {"n_distinct": ns, "env": envs}
        lines.append("  段 %d: 向きを 5° ずつ 360° 回した 長い棘の別の向き 最小 %d / 中央 %.0f / 最大 %d ｜ 包絡 最小 %.1f / 中央 %.1f / 最大 %.1f°" % (
            tier, min(ns), float(np.median(ns)), max(ns), min(envs), float(np.median(envs)), max(envs)))
    print("\n".join(lines))
    open(out + ".txt", "w", encoding="utf-8").write("\n".join(lines) + "\n")
    json.dump(res, open(out + ".json", "w", encoding="utf-8"), indent=1)


if __name__ == "__main__":
    main()
