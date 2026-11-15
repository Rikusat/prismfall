# -*- coding: utf-8 -*-
"""ext0（設計役）: 仮の形の框（Blender・設計の道具の光）で、青と赤の対応する框の明るさを画素から測る（kit の c2n_post と同じ計器）。
   🔴 UE の画素ではない（設計の道具の描画 = 形と光の向きの見当。製品の見えの合否ではない）。
   py -3 -X utf8 -B tools/c2n/ext0/ext0_light_px.py   → 印字 + tools/c2n/ext0/ext0_light_px.txt"""
import io
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import design_ext0 as X  # noqa: E402

sys.path.insert(0, X.KIT)
import c2n_post as PO  # noqa: E402

PAIRS = {
    "up": [("d1", "d1R", "出撃点 → コア（青 / 赤）"), ("m2", "m2R", "中継 → コア（青 = 南 / 赤 = 北）"), ("d4", "d4R", "中央レーンの坂の上 → コア"),
           ("x_ent_SE", "x_ent_NW", "外環の入口 → 自陣側の中州（青 = 南東 / 赤 = 北西）"), ("x_base_SW", "x_base_NE", "出撃点 → 自陣側の橋（青 = 南西 / 赤 = 北東）")],
    "down": [("m2", "m2R", "中継 → コア"), ("d4", "d4R", "中央レーンの坂の上 → コア（闘技場の床が写る）"),
             ("x_ent_SE", "x_ent_NW", "外環の入口 → 自陣側の中州"), ("x_deck_SW", "x_deck_NE", "倒れた橋の上（60%）→ コア（青 = 南西 / 赤 = 北東）")],
}


def main():
    out = ["# ext0_light_px.txt — 置き方 R（参照どおり = 180° 回転）の仮の形の框の画素【測】（Blender・設計の道具の光・1600 × 900・16 標本）",
           "# 框の平均 L*（空とチーム色の型抜きを除く）・道の L* の中央値（道の型抜きの中）。青と赤の対応する框の差。🔴 UE の画素ではない"]
    for state, pairs in PAIRS.items():
        rdir = os.path.join(X.WORK, "run_R_%s" % state, "render")
        out.append("[EXT0-LPX] 橋 = %s" % {"up": "立った姿（終盤まで）", "down": "倒れた姿"}[state])
        for a, b, lab in pairs:
            row = []
            for nm in (a, b):
                p = os.path.join(rdir, nm + ".png")
                if not os.path.exists(p):
                    row.append(None)
                    continue
                f = PO.frame_L(p, os.path.join(rdir, nm + "__sky.png"), excl=(os.path.join(rdir, nm + "__team.png"),))
                r = PO.road_L(p, os.path.join(rdir, nm + "__road.png"))
                row.append((f, r))
            if None in row or not row[0][0] or not row[1][0]:
                out.append("  %-12s / %-12s %s: 枚が無い" % (a, b, lab))
                continue
            (fa, ra), (fb, rb) = row
            out.append("  %-10s / %-10s %-44s 框 L* 青 %.1f / 赤 %.1f（差 %+.1f・%+.0f%%）・暗い 10%% 青 %.1f / 赤 %.1f ｜ 道の L* 中央値 青 %s / 赤 %s" % (
                a, b, lab, fa["L"], fb["L"], fb["L"] - fa["L"], 100 * (fb["L"] / fa["L"] - 1), fa["L_p10"], fb["L_p10"],
                ("%.1f" % ra["med"]) if ra else "—", ("%.1f" % rb["med"]) if rb else "—"))
    print("\n".join(out))
    io.open(os.path.join(HERE, "ext0_light_px.txt"), "w", encoding="utf-8", newline="\n").write("\n".join(out) + "\n")


if __name__ == "__main__":
    main()
