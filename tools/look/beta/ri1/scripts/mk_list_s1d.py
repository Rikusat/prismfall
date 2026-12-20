# -*- coding: utf-8 -*-
"""RI1 段 1d: 止めた姿の撮りの一覧（撮る口 17）を作る。
使い方: mk_list_s1d.py <組の名前>  … 命令の 1 行を出す（s1d_shot.sh の 3 つ目の引数へそのまま渡す）
  組: F = 奥の手（赤・入口の床）/ FB = 奥の手（青）/ FC = 奥の手（コアの近く・灰の床）/ H = 回復 / HB = 回復（青）/ HC = 回復（コアの近く）
  批評の組（段 1d と段 1c = o を同じランで・同じ秒）: CF = 昼・赤の床（e = 敵チームの色・n = 層を抜いた版）/ CN = 夜・赤（床と回復）/ CB = 昼・青（床と回復）
  項目の名前: s = 足元・f = 前 16 m・o = 段 1c の見え・n = 層を抜いた版。数字 = 秒 × 100
"""
import sys

BASE = "xgear.CCRole 1, xgear.CCBots 1, xgear.CCIdleFwd 0, xgear.CCSkyT 90, xgear.CCTeamColor %d, xgear.CCShotJitter 3, xgear.CCShotJitterDF 1, xgear.CCShotPair 17"


def field(n, t, fwd=0, old=0, neg=0, foe=0):
    return "%s@xgear.CCRiDemoPin=1+xgear.CCRiDemoT=%.2f+xgear.CCRiDemoNeg=%d+xgear.CCRiDemoFoe=%d+xgear.CCRiDemoFwd=%d+xgear.CCRiDemoOld=%d" % (n, t, neg, foe, fwd, old)


def heal(n, t, old=0, neg=0, k=1.3):
    return "%s@xgear.CCRiDemoPin=2+xgear.CCRiDemoT=%.2f+xgear.CCRiDemoNeg=%d+xgear.CCRiDemoOld=%d+xgear.CCRiHealK=%.1f" % (n, t, neg, old, k)


OFF = "@xgear.CCRiDemoPin=0+xgear.CCRiDemoT=0.00+xgear.CCRiDemoNeg=0+xgear.CCRiDemoFoe=0+xgear.CCRiDemoFwd=0+xgear.CCRiDemoOld=0+xgear.CCRiHealK=1.3"


def flist(full=True):
    L = ["off" + OFF]
    for t in ((0.40, 0.60, 0.90, 1.20, 1.36, 1.60, 2.00, 5.00, 8.20, 8.43, 8.70) if full else (1.36, 1.60, 5.00)):
        L.append(field("s%03d" % round(t * 100), t))
    for t in ((1.10, 1.36, 1.60, 5.00, 8.43) if full else (1.60, 5.00)):
        L.append(field("f%03d" % round(t * 100), t, fwd=16))
    L.append(field("os160", 1.60, old=3)); L.append(field("os500", 5.0, old=3)); L.append(field("of500", 5.0, fwd=16, old=3))
    if full:
        L.append(field("ns500", 5.0, neg=1)); L.append(field("nf500", 5.0, fwd=16, neg=1)); L.append(field("ff500", 5.0, fwd=16, foe=1))
    L.append("off2" + OFF)
    return L


def hlist(full=True):
    L = ["off" + OFF]
    for t in ((0.20, 0.35, 0.60, 0.75, 0.90, 1.20, 1.65, 1.95, 2.20, 2.35, 2.48, 2.60, 2.80, 3.10) if full else (0.60, 1.65, 2.20, 2.60)):
        L.append(heal("h%03d" % round(t * 100), t))
    for t in ((0.20, 0.35, 0.60, 1.65, 2.20, 2.60, 2.80) if full else (0.60, 2.60)):
        L.append(heal("o%03d" % round(t * 100), t, old=3))
    if full:
        L.append(heal("n120", 1.20, neg=1))
    L.append("off2" + OFF)
    return L


def clist(k):
    L = ["off" + OFF]
    if k == "CF":
        for t in (0.90, 1.36, 1.60, 5.00, 8.43):
            L.append(field("s%03d" % round(t * 100), t)); L.append(field("os%03d" % round(t * 100), t, old=3))
        for t in (1.36, 1.60, 5.00, 8.43):
            L.append(field("f%03d" % round(t * 100), t, fwd=16)); L.append(field("of%03d" % round(t * 100), t, fwd=16, old=3))
        L.append(field("e500", 5.0, fwd=16, foe=1)); L.append(field("oe500", 5.0, fwd=16, foe=1, old=3))
        L.append(field("ns500", 5.0, neg=1)); L.append(field("nf500", 5.0, fwd=16, neg=1))
    else:
        for t in (1.60, 5.00):
            L.append(field("s%03d" % round(t * 100), t)); L.append(field("os%03d" % round(t * 100), t, old=3))
        L.append(field("f500", 5.0, fwd=16)); L.append(field("of500", 5.0, fwd=16, old=3))
        for t in ((0.60, 1.65, 2.60) if k == "CN" else (0.35, 1.65, 2.60)):
            L.append(heal("h%03d" % round(t * 100), t)); L.append(heal("o%03d" % round(t * 100), t, old=3))
    L.append("off2" + OFF)
    return L


def main():
    k = sys.argv[1]
    if k in ("CF", "CN", "CB"):
        s = BASE % (1 if k == "CB" else 2)
        if k == "CN":
            s = s.replace("xgear.CCSkyT 90", "xgear.CCSkyT 330, xgear.CCNightT 300")
        print(s + ", xgear.CCShotList " + "/".join(clist(k)))
        return
    team = {"F": 2, "FB": 1, "FC": 2, "H": 2, "HB": 1, "HC": 2, "HCb": 1}[k]
    at = {"FC": "0:-62:90", "HC": "0:-62:90", "HCb": "0:-62:90"}.get(k)
    items = flist(k != "FB") if k[0] == "F" else hlist(k != "HB")
    s = BASE % team
    if at:
        s += ", xgear.CCRiDemoAt " + at
    print(s + ", xgear.CCShotList " + "/".join(items))


if __name__ == "__main__":
    main()
