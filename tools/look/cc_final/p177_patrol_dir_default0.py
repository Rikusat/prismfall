# -*- coding: utf-8 -*-
"""p177 — 巡回の向きの既定を前の作りへ戻す（xgear.CCBotPatrolDir 0）。
   測った物（鏡の編成 2・3 × 種 1〜5・s5/sm_dir2 = 向きだけ逆・乱数と回す順は前のまま）:
     勝ちの側が side_mirror と同じ 9 / 10・サブの取り返し 南 33% / 北 67%（side_mirror = 南 44 / 北 75）= 向きを逆にしても北の有利は動かない
     = 先に書いた線（向きが原因なら南 > 北へ入れ替わる）は外れた → 向きは原因でない。
   効きを示せなかった変更を既定にしない = 既定 0（前の作り = チーム A は減る向き・B は増える向き = 鏡の形の盤面では鏡どうし）。口は残す（1 = チームの中の並びの偶奇 / 2 = 逆）。
   py -3 -X utf8 tools/look/cc_final/p177_patrol_dir_default0.py"""
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


def main():
    p = os.path.join(X, "XGearCCBots.cpp")
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    pairs = [
        ("static int32 GXGearCCBotPatrolDir = 1;\n", "static int32 GXGearCCBotPatrolDir = 0;\n"),
        ("\tTEXT(\"CC bot: 巡回の輪を回る向きの決め方。1 = 既定 = チームの中の並びの偶奇（どちらのチームも 2 機ずつ）/ 0 = 前の作り = 並びの番号の偶奇（チーム A は全機同じ向き・B は逆）/ 2 = 前の作りの逆（試し）\"));\n",
         "\tTEXT(\"CC bot: 巡回の輪を回る向きの決め方。0 = 既定 = 並びの番号の偶奇（チーム A は全機 減る向き・B は全機 増える向き = 鏡どうし）/ 1 = チームの中の並びの偶奇（どちらのチームも 2 機ずつ）/ 2 = 既定の逆（試し）。🔴 段 7 で測った: 向きを逆にしても北の有利は動かなかった（s5/sm_dir2）= 向きは原因でない\"));\n"),
        ("// 🔴 段 7（赤の有利の名指し）: 並びの番号（出撃点の並び = A・B・A・B…）の偶奇で決めていた 2 つを、チームに依らない形へ\n",
         "// 🔴 段 7（赤の有利の名指し）: 並びの番号（出撃点の並び = A・B・A・B…）の偶奇で決まる 2 つの切り替え口。既定で変えたのは乱数の種の混ぜだけ（巡回の向きは測って原因でなかった）\n"),
    ]
    for a, b in pairs:
        if s.count(a) != 1:
            raise SystemExit("🔴 錨が %d 個: %s" % (s.count(a), a[:80]))
        s = s.replace(a, b)
    if crlf:
        s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode("utf-8"))
    print("ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
