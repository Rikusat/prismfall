# -*- coding: utf-8 -*-
"""RI1 段 1: 撮る口 17 の項目の並び（xgear.CCShotList）を作る。同じランの中で、今の版と陰性対照（層を抜いた版）と相手チームの色と前へ置いた版を撮る。
使い方: py -3 -X utf8 mk_list.py <full|night|small>  → 1 行（標準出力）"""
import sys

SF = ["0.10", "0.30", "0.43", "0.57", "0.73", "1.00", "1.50", "5.00", "8.17", "8.43", "8.70"]   # 見本（スローフィールド）のコマの秒
HQ = ["0.20", "0.45", "0.80", "1.10", "1.50", "2.00", "2.40", "2.60", "2.85", "3.20"]           # 見本（回復の弾）のコマの秒（UE の口の秒 = − 0.10）


def it(name, pin, t=0.0, neg=0, foe=0, fwd=0):
    return "%s@xgear.CCRiDemoPin=%d+xgear.CCRiDemoT=%.2f+xgear.CCRiDemoNeg=%d+xgear.CCRiDemoFoe=%d+xgear.CCRiDemoFwd=%d" % (name, pin, t, neg, foe, fwd)


def tag(t):
    return t.replace(".", "")


mode = sys.argv[1] if len(sys.argv) > 1 else "full"
L = [it("off", 0)]
if mode == "full":
    L += [it("sf" + tag(t), 1, float(t)) for t in SF]
    L += [it("nf" + tag(t), 1, float(t), neg=1) for t in SF]
    L += [it("fo" + tag(t), 1, float(t), foe=1) for t in ("1.50", "5.00")]
    L += [it("fw" + tag(t), 1, float(t), fwd=16) for t in ("0.43", "1.00", "1.50", "5.00", "8.43")]
    L += [it("ff150", 1, 1.5, foe=1, fwd=16), it("nw150", 1, 1.5, neg=1, fwd=16)]
    L += [it("offm", 0)]   # 同じ状態の 3 枚目（揺れの床を、覆いを作った 2 枚と別の枚で測る）
    L += [it("hq" + tag(t), 2, float(t) - 0.10) for t in HQ]
    L += [it("nq" + tag(t), 2, float(t) - 0.10, neg=1) for t in HQ]
elif mode == "night":
    L += [it("sf" + tag(t), 1, float(t)) for t in ("0.43", "1.00", "1.50", "5.00", "8.43")]
    L += [it("nf" + tag(t), 1, float(t), neg=1) for t in ("1.50",)]
    L += [it("fw" + tag(t), 1, float(t), fwd=16) for t in ("1.50", "5.00")]
    L += [it("offm", 0)]   # 同じ状態の 3 枚目（揺れの床を、覆いを作った 2 枚と別の枚で測る）
    L += [it("hq" + tag(t), 2, float(t) - 0.10) for t in HQ]
    L += [it("nq" + tag(t), 2, float(t) - 0.10, neg=1) for t in ("1.50", "2.40")]
else:
    L += [it("sf150", 1, 1.5), it("fw150", 1, 1.5, fwd=16), it("ff150", 1, 1.5, foe=1, fwd=16), it("hq150", 2, 1.4), it("hq240", 2, 2.3)]
L += [it("off2", 0)]
print("/".join(L))
