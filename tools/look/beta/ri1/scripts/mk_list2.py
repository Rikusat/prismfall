# -*- coding: utf-8 -*-
"""RI1 段 1b: 撮る口 17 の項目の並び（xgear.CCShotList）。同じランの中で、段 1b の見え（既定）・段 1 の見え（xgear.CCRiDemoOld 1）・大きさ 1.3 / 1.5・相手チームの色・前へ置いた版を撮る。
使い方: py -3 -X utf8 mk_list2.py <look|pulse|key>  → 1 行（標準出力）
  look  = 見本と同じ秒（場 11・弾 10）+ 段 1 の見えの対 + 大きさ 1.5 の対
  pulse = 弾の 1 拍（2 拍目 = 撃ってから 0.60〜1.20 秒）を 0.05 秒刻み（段 1b と段 1）
  key   = 鍵のコマだけ（チームの色 × 時刻の 2 × 2 を回す時の短い並び）"""
import sys

SF = ["0.10", "0.30", "0.43", "0.57", "0.73", "1.00", "1.50", "5.00", "8.17", "8.43", "8.70"]
HQ = ["0.20", "0.45", "0.80", "1.10", "1.50", "2.00", "2.40", "2.60", "2.85", "3.20"]
LOCK = 0.65


def it(name, pin, t=0.0, neg=0, foe=0, fwd=0, old=0, k=1.3):
    return ("%s@xgear.CCRiDemoPin=%d+xgear.CCRiDemoT=%.2f+xgear.CCRiDemoNeg=%d+xgear.CCRiDemoFoe=%d+xgear.CCRiDemoFwd=%d+xgear.CCRiDemoOld=%d+xgear.CCRiHealK=%.1f"
            % (name, pin, t, neg, foe, fwd, old, k))


def tag(t):
    return t.replace(".", "")


mode = sys.argv[1] if len(sys.argv) > 1 else "look"
L = [it("off", 0)]
if mode == "look":
    L += [it("sf" + tag(t), 1, float(t)) for t in SF]
    L += [it("so" + tag(t), 1, float(t), old=1) for t in ("0.73", "1.00", "1.50", "5.00", "8.43")]
    L += [it("fw" + tag(t), 1, float(t), fwd=16) for t in ("1.00", "1.50", "5.00", "8.30", "8.43", "8.55")]
    L += [it("fo150", 1, 1.5, fwd=16, old=1), it("ff150", 1, 1.5, foe=1, fwd=16), it("nw150", 1, 1.5, neg=1, fwd=16)]
    L += [it("offm", 0)]
    L += [it("hq" + tag(t), 2, float(t) - 0.10) for t in HQ]
    L += [it("hk" + tag(t), 2, float(t) - 0.10, k=1.5) for t in HQ]
    L += [it("ho" + tag(t), 2, float(t) - 0.10, old=1) for t in HQ]
elif mode == "pulse":
    for i in range(13):
        tt = 0.60 + 0.05 * i
        L.append(it("pn%03d" % round(tt * 100), 2, tt + LOCK))
    for i in range(13):
        tt = 0.60 + 0.05 * i
        L.append(it("pk%03d" % round(tt * 100), 2, tt + LOCK, k=1.5))
    for i in range(13):
        tt = 0.60 + 0.05 * i
        L.append(it("po%03d" % round(tt * 100), 2, tt + LOCK, old=1))
else:
    L += [it("sf150", 1, 1.5), it("sf500", 1, 5.0), it("fw150", 1, 1.5, fwd=16), it("fw843", 1, 8.43, fwd=16), it("ff150", 1, 1.5, foe=1, fwd=16), it("so150", 1, 1.5, old=1),
          it("offm", 0), it("hq110", 2, 1.0), it("hq150", 2, 1.4), it("hq260", 2, 2.5), it("hk150", 2, 1.4, k=1.5), it("ho150", 2, 1.4, old=1)]
L += [it("off2", 0)]
print("/".join(L))
