# -*- coding: utf-8 -*-
"""RI1 段 2b: 止めた姿の撮りの一覧（撮る口 17）を作る = 金のオーラ。
使い方: mk_list_s2b.py <組> [色 1|2] [空の時刻]  … 命令の 1 行を出す（s2b_shot.sh の 3 つ目の引数へそのまま渡す）
  組: O = 自機（始まり → 続く間 → 散る）/ P = いちばん近いほかの機体 / OP = 両方 / Q = 短い組（自機 2・ほか 2）
  項目の名前: o = 自機・p = ほかの機体・off = オーラを描かない。数字 = 秒 × 100（4 秒を越えると散る所）
"""
import sys

A = sys.argv[1:]
K = A[0] if A else "O"
TEAM = int(A[1]) if len(A) > 1 else 2
SKY = int(A[2]) if len(A) > 2 else 90
BASE = ("xgear.CCRole 0, xgear.CCBots 1, xgear.CCRi 7, xgear.CCIdleFwd 0, xgear.CCSkyT %d, xgear.CCTeamColor %d, "
        "xgear.CCShotJitter 3, xgear.CCShotJitterDF 1, xgear.CCShotPair 17" % (SKY, TEAM))


def aura(n, t, foe=0):
    return "%s@xgear.CCRiDemoPin=3+xgear.CCRiDemoT=%.2f+xgear.CCRiDemoFoe=%d" % (n, t, foe)


OFF = "@xgear.CCRiDemoPin=0+xgear.CCRiDemoT=0.00+xgear.CCRiDemoFoe=0"
L = ["off" + OFF]
if "O" in K:
    for t in (0.03, 0.08, 0.14, 0.25, 0.50, 1.00, 1.70, 2.40, 3.20, 3.95, 4.10, 4.22):
        L.append(aura("o%03d" % round(t * 100), t))
if "P" in K:
    for t in (0.08, 0.25, 0.50, 1.70, 3.20, 4.15):
        L.append(aura("p%03d" % round(t * 100), t, 1))
if K == "Q":
    for t in (0.25, 1.70):
        L.append(aura("o%03d" % round(t * 100), t)); L.append(aura("p%03d" % round(t * 100), t, 1))
L.append("off2" + OFF)
print(BASE + ", xgear.CCShotList " + "/".join(L))
