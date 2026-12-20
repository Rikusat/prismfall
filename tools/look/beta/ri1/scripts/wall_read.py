# -*- coding: utf-8 -*-
"""台本 62・63 の行を読む（読むだけ）: ① 幅 = 見え・箱・押しの差 ② 走り = 形の答えと結果"""
import io, re, sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
p = sys.argv[1]; full = "--full" in sys.argv
L = io.open(p, encoding="utf-8", errors="replace").read().splitlines()
R = {0:"アサルト",1:"ディフェンダー",2:"サポート",3:"オペレーター",4:"ジャマー"}
def spans(s):
    return [(float(a), float(b)) for a, b in re.findall(r"\[(-?[\d.]+),(-?[\d.]+)\]", s)]
def length(a): return sum(y - x for x, y in a)
def inter(a, b):
    t = 0.0
    for x, y in a:
        for u, v in b:
            t += max(0.0, min(y, v) - max(x, u))
    return t
for l in L:
    if "測る場所" in l: print(l[l.find("[CC-SKILL]"):][:200])
rx = re.compile(r"壁の幅 (.+?) ｜ 役 (\d)（幅 ([\d.]+) × 長 ([\d.]+) m・丸の半径 ([\d.]+)）・向き (\d+)°（横への張り出し ([\d.]+)）｜ 節 (\d+)・当たりの箱 (\d+) ｜ 見え (.*?)（厚み (-?[\d.]+)〜(-?[\d.]+)）｜ 箱 (.*?) ｜ 押し (.*?) ｜")
rows = []
for l in L:
    m = rx.search(l)
    if not m: continue
    rows.append((m.group(1), int(m.group(2)), int(m.group(6)), int(m.group(8)), int(m.group(9)), spans(m.group(10)), spans(m.group(13)), spans(m.group(14)), l))
print("幅の行", len(rows))
print("節 | 役 | 向き | 見えの幅 | 箱の幅 | 押しの幅 | 見えの無い所を押す幅 | 箱 − 見え（端ごとの最大の差）")
def edges(a, b):
    ea = sorted([x for s in a for x in s]); eb = sorted([x for s in b for x in s])
    if len(ea) != len(eb): return None
    return max(abs(x - y) for x, y in zip(ea, eb)) if ea else 0.0
for who, r, hd, mask, box, see, bx, ps, l in rows:
    if not full and hd != 0: continue
    ghost = length(ps) - inter(ps, see)
    e = edges(bx, see); e2 = edges(ps, see)
    print("%s %2d(箱%2d) %-6s %3d° 見え %5.2f 箱 %5.2f 押し %5.2f  余り %5.2f  箱の端の差 %s 押しの端の差 %s ｜ 見え %s 押し %s" % (who[-12:], mask, box, R[r][:6], hd, length(see), length(bx), length(ps), ghost,
        "%.2f" % e if e is not None else "本数が違う", "%.2f" % e2 if e2 is not None else "本数が違う", see, ps))
rr = re.compile(r"壁の走り (台本 6\d.*?)｜ 役 (\d)（幅 ([\d.]+) m）・(前から|後ろから)・(.*?) ｜ 節 (\d+) ｜ 形の答え (\S+) → 結果 (通った|止まった)(.*?) (✅|🔴) ｜ (.*)")
tot = collections.Counter(); tab = collections.defaultdict(list)
for l in L:
    m = rr.search(l)
    if not m: continue
    key = (m.group(5).split("・横")[0], m.group(7))
    tab[key].append((R[int(m.group(2))], m.group(4), m.group(8), m.group(10), m.group(11)[:80], m.group(1)))
    tot[m.group(10)] += 1
print("走り", dict(tot))
for k, v in tab.items():
    print("■", k[0], "｜ 形の答え =", k[1])
    for x in v: print("    ", x)
for l in L:
    if "終わり:" in l and "台本 62" in l: print(l[l.find("[CC-SKILL]"):][:200])
    if "壁の走り 台本 63" in l and "手元" in l: print(l[l.find("[CC-SKILL]"):][:260])
