# -*- coding: utf-8 -*-
"""tune8 4 回目: 跳ね返りの表を「場面 × ロール」にまとめる（読むだけ）。

  py -3 -X utf8 tools/look/beta/tune8/scripts/t8_hits_roles.py <札の頭 例 4w> <札の頭 例 4w3>   （ラン = C:/xgear_tools/tune8/proto_<札>_r0〜r4/ue.log）

  各場面（置いた点と向き × キー）の最初の当たりの「当たる前 → 後 m/s」をロールごとに並べる。最後に 5 ロールの合計（最初の当たり・止まった・
  押し続けた 2 回目以降の当たり・面へ 4 m/s より速いのに跳ね返らなかった・後の速さが 1 m/s 未満）。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import t8_hits as H  # noqa: E402

O = "C:/xgear_tools/tune8/"
ROLES = ["アサルト", "ディフェンダー", "サポート", "オペレーター", "ジャマー"]
NAME = {"me:0:-150:270": "壁（自陣の裏の柵）・正面", "me:25:-195.7:225": "壁（同）・斜め 45°", "me:9:9:225:-5.9": "遮蔽物（コアの中）・正面",
        "me:9:-12:180:-5.9": "遮蔽物（同）・斜め 45°", "me:0:110:90": "見えない壁（敵の拠点の区画の円）・正面", "me:-12:158:45": "見えない壁（同）・斜め 45°",
        "me:18.4:145:90": "敵の拠点の入口の脇の柵・斜め 64°", "me:30:-182:225": "（置き場の誤り = 当たりなし・3 回目から）"}


def main():
    heads = sys.argv[1:]
    cells, tot = {}, {"first": 0, "stop": 0, "later": 0, "fastnob": 0, "slow": 0}
    order = []
    for r in range(5):
        for h in heads:
            for s in H.read(O + "proto_%s_r%d/ue.log" % (h, r)):
                key = (s["place"], s["keys"])
                if key not in order:
                    order.append(key)
                hs = s["hits"]
                if not hs:
                    cells[(key, r)] = "当たりなし"
                    continue
                f = hs[0]
                tot["first"] += 1
                if (not f["b"]) and f["v1"] < 1.0:
                    tot["stop"] += 1
                cells[(key, r)] = "%.1f → %.1f%s" % (f["v0"], f["v1"], "" if f["b"] else "（跳ね返らず）")
                for g in hs[1:]:
                    tot["later"] += 1
                    if not g["b"]:
                        tot["fastnob"] += 1 if g["into"] > 4.0 else 0
                        tot["slow"] += 1 if g["v1"] < 1.0 else 0
    print("| 場面 | キー | " + " | ".join(ROLES) + " |")
    print("|---|---|" + "---|" * 5)
    for key in order:
        if key[0] == "me:30:-182:225":
            continue
        print("| %s | %s | %s |" % (NAME.get(key[0], key[0]), "Space" if key[1] == "space" else ("W" if key[1] == "w" else key[1]),
                                    " | ".join(cells.get((key, r), "—") for r in range(5))))
    print("合計（5 ロール）: 最初の当たり %d 件・止まった %d 件 ｜ 押し続けた 2 回目以降の当たり %d 件・うち面へ 4 m/s より速いのに跳ね返らなかった %d 件・後の速さ 1 m/s 未満 %d 件（= 面へ 4 m/s より遅い当たり = 壁に付く）"
          % (tot["first"], tot["stop"], tot["later"], tot["fastnob"], tot["slow"]))


if __name__ == "__main__":
    main()
