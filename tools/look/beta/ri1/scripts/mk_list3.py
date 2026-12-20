# -*- coding: utf-8 -*-
"""RI1 段 1c: 撮る口 17 の項目の並び（xgear.CCShotList）。同じランの中で、段 1c の見え（既定）と段 1b の見え（xgear.CCRiDemoOld 2）を撮る。
  時刻は段 1c の動きに合わせて選び直した（杭 = 予告 0.30〜0.92 秒 → 飛び出し 1.15〜1.60 秒 / 弾 = 拍 0.6 秒）。
使い方: py -3 -X utf8 mk_list3.py <f|fo|h|ho|pulse|key>  → 1 行（標準出力）
  f     = 場（自機の足元 = 中心）の 段 1c 14 コマ + 16 m 前の 6 コマ + 杭なしの対
  fo    = 同じ時刻の 段 1b（対照）
  h     = 弾 段 1c 12 コマ + 1.5 倍の対 3 コマ
  ho    = 同じ時刻の 段 1b（対照）
  pulse = 弾の 1 拍（撃ってから 0.60〜1.20 秒・0.05 秒刻み）= 段 1c と段 1b
  key   = 鍵のコマだけ（色や昼夜を替えて回す短い並び）"""
import sys

MODE = sys.argv[1] if len(sys.argv) > 1 else "f"
LOCK = 0.65
SF = ["0.40", "0.60", "0.90", "1.10", "1.20", "1.28", "1.36", "1.45", "1.60", "2.00", "5.00", "8.20", "8.43", "8.70"]
FW = ["1.10", "1.36", "1.60", "5.00", "8.43", "8.60"]
HQ = ["0.45", "0.70", "0.85", "1.00", "1.15", "1.30", "1.45", "1.75", "1.90", "2.05", "2.30", "2.60"]   # 見本の秒（押してから）: 0.75 で離す・弾は 1.2 秒飛ぶ・1.95 で当たる


def it(name, pin, t=0.0, neg=0, foe=0, fwd=0, old=0, k=1.3):
    if name in ("off", "off2", "offm"):
        return "%s@xgear.CCRiDemoPin=0+xgear.CCRiDemoT=0.00+xgear.CCRiDemoNeg=0+xgear.CCRiDemoFoe=0+xgear.CCRiDemoFwd=0+xgear.CCRiDemoOld=0+xgear.CCRiHealK=1.3" % name
    if pin == 1:
        return "%s@xgear.CCRiDemoPin=1+xgear.CCRiDemoT=%.2f+xgear.CCRiDemoNeg=%d+xgear.CCRiDemoFoe=%d+xgear.CCRiDemoFwd=%d+xgear.CCRiDemoOld=%d" % (name, t, neg, foe, fwd, old)
    return "%s@xgear.CCRiDemoPin=2+xgear.CCRiDemoT=%.2f+xgear.CCRiDemoNeg=%d+xgear.CCRiDemoOld=%d+xgear.CCRiHealK=%.1f" % (name, t, neg, old, k)


def tag(t):
    return ("%.2f" % float(t)).replace(".", "")


L = [it("off", 0)]
if MODE in ("f", "fo"):
    o = 2 if MODE == "fo" else 0
    L += [it("sf" + tag(t), 1, float(t), old=o) for t in SF]
    L += [it("fw" + tag(t), 1, float(t), fwd=16, old=o) for t in FW]
    L += [it("ff136", 1, 1.36, foe=1, fwd=16, old=o), it("nw160", 1, 1.60, neg=1, fwd=16, old=o), it("ns160", 1, 1.60, neg=1, old=o)]
elif MODE in ("h", "ho"):
    o = 2 if MODE == "ho" else 0
    L += [it("hq" + tag(t), 2, float(t) - 0.10, old=o) for t in HQ]
    if MODE == "h":
        L += [it("hk" + tag(t), 2, float(t) - 0.10, k=1.5) for t in ("1.00", "1.30", "2.05")]
        L += [it("hn130", 2, 1.20, neg=1)]
elif MODE == "fc":   # 批評用: 同じランの中で 段 1c（全部）と 段 1b（鍵の時刻だけ）
    L += [it("sf" + tag(t), 1, float(t)) for t in SF]
    L += [it("fw" + tag(t), 1, float(t), fwd=16) for t in FW]
    L += [it("so" + tag(t), 1, float(t), old=2) for t in ("0.60", "0.90", "1.10", "1.28", "1.45", "1.60", "2.00", "5.00", "8.43")]
    L += [it("fo" + tag(t), 1, float(t), fwd=16, old=2) for t in ("1.36", "1.60", "5.00", "8.43")]
    L += [it("ns160", 1, 1.60, neg=1), it("nw160", 1, 1.60, neg=1, fwd=16)]
elif MODE == "hc":   # 批評用: 同じランの中で 段 1c・1.5 倍の対・段 1b
    L += [it("hq" + tag(t), 2, float(t) - 0.10) for t in HQ]
    L += [it("hk" + tag(t), 2, float(t) - 0.10, k=1.5) for t in ("1.00", "1.30", "2.05")]
    L += [it("ho" + tag(t), 2, float(t) - 0.10, old=2) for t in HQ]
    L += [it("hn130", 2, 1.20, neg=1)]
elif MODE == "fin":   # 最後の版の鍵のコマ（切 / 入の画素の差・ロックの印・当たりの後も含む。止めた姿の弾は 1.8 秒飛ぶ = 口の秒 2.45 で当たる）
    L += [it("sf110", 1, 1.10), it("sf145", 1, 1.45), it("sf160", 1, 1.60), it("sf500", 1, 5.0), it("fw160", 1, 1.60, fwd=16), it("fw843", 1, 8.43, fwd=16), it("so160", 1, 1.60, old=2),
          it("offm", 0), it("hl030", 2, 0.30), it("hq100", 2, 0.90), it("hq130", 2, 1.20), it("hk130", 2, 1.20, k=1.5), it("ht260", 2, 2.60), it("ht275", 2, 2.75), it("ht290", 2, 2.90), it("ho130", 2, 1.20, old=2)]
elif MODE == "pulse":
    for (hd, o) in (("pn", 0), ("po", 2)):
        for i in range(13):
            tt = 0.60 + 0.05 * i
            L.append(it("%s%03d" % (hd, round(tt * 100)), 2, tt + LOCK, old=o))
elif MODE == "key":
    L += [it("sf110", 1, 1.10), it("sf136", 1, 1.36), it("sf160", 1, 1.60), it("sf500", 1, 5.0), it("fw160", 1, 1.60, fwd=16), it("fw843", 1, 8.43, fwd=16), it("so160", 1, 1.60, old=2),
          it("offm", 0), it("hq100", 2, 0.90), it("hq130", 2, 1.20), it("hq205", 2, 1.95), it("hk130", 2, 1.20, k=1.5), it("ho130", 2, 1.20, old=2)]
L += [it("off2", 0)]
s = "/".join(L)
if len(s) > 6800:
    sys.stderr.write("🔴 長すぎる（%d 字・起動の命令は 約 8,000 字で切れる）\n" % len(s)); sys.exit(9)
print(s)
