# -*- coding: utf-8 -*-
"""台本 63（形 A）の行を、サーバーとクライアントで並べて読む（読むだけ）。
  RI1 段 1d（網の監査の推し・台帳 C-437）: 周期の始まりが手元の「自機の予測を始める」より前の周期は、
  人の機体の走りを 🔴 からも ✅ からも外す（手元の入力がその周期の頭から届いていない = 試しの入りの時刻の問題）。
  外した周期と元の結果は必ず 1 行出す（黙って外さない）。--keep-early = 外さない（前の数え方）。
  時刻は同じ PC の時計（サーバーとクライアントのログの頭の時刻）で比べる。"""
import io, re, sys, collections, datetime
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
d = sys.argv[1]; full = "--full" in sys.argv; keep_early = "--keep-early" in sys.argv
S = io.open(d + "/server.log", encoding="utf-8", errors="replace").read().splitlines()
C = io.open(d + "/client.log", encoding="utf-8", errors="replace").read().splitlines()
R = {0:"アサルト",1:"ディフェンダー",2:"サポート",3:"オペレーター",4:"ジャマー"}
TS = re.compile(r"^\[(\d{4})\.(\d\d)\.(\d\d)-(\d\d)\.(\d\d)\.(\d\d):(\d{3})\]")
def ts(l):
    m = TS.match(l)
    if not m: return None
    y, mo, dd, h, mi, s, ms = (int(x) for x in m.groups())
    return datetime.datetime(y, mo, dd, h, mi, s, ms * 1000)
def spans(s): return [(float(a), float(b)) for a, b in re.findall(r"\[(-?[\d.]+),(-?[\d.]+)\]", s)]
for l in S:
    if "測る場所" in l or ("🔴" in l and "台本" in l): print(l[l.find("[CC-"):][:200])
for l in C:
    if "CC-MOVEKIND" in l: print("客:", l[l.find("[CC-"):][:200]); break
# 手元の予測の始まり と 周期の始まり（壁の時計）
pred = None
for l in C:
    if "自機の予測を始める" in l:
        pred = ts(l); break
rs = re.compile(r"t=([\d.]+) 台本 63 周期 (\d+): .*?（周期の ([\d.]+) 秒）")
cstart = {}
for l in S:
    m = rs.search(l)
    t0 = ts(l)
    if m and t0 is not None:
        k = int(m.group(2))
        if k not in cstart:
            cstart[k] = t0 - datetime.timedelta(seconds=float(m.group(3)))
early = set()
if pred is None:
    print("🔴 手元の「自機の予測を始める」の行が無い = 途中で入った周期を外せない（全部数える）")
elif not keep_early:
    early = {k for k, t in cstart.items() if t < pred}
rx = re.compile(r"壁の幅 台本 63 周期 (\d+) (サーバー|手元) ｜ 役 (\d).*?節 (\d+)・当たりの箱 (\d+) ｜ 見え (.*?)（厚み.*?｜ 箱 (.*?) ｜ 押し (.*?) ｜")
W = collections.defaultdict(dict)
for L in (S, C):
    for l in L:
        m = rx.search(l)
        if m: W[int(m.group(1))][m.group(2)] = (int(m.group(3)), int(m.group(4)), int(m.group(5)), spans(m.group(6)), spans(m.group(7)), spans(m.group(8)))
def wd(a): return sum(y - x for x, y in a)
print("周期: サーバー（節・箱の幅・押しの幅）｜ 手元（節・見えの幅・箱の幅・押しの幅）")
for k in sorted(W):
    s = W[k].get("サーバー"); c = W[k].get("手元")
    if not full and k >= 8: continue
    print("  %2d: サーバー %s ｜ 手元 %s" % (k, "節 %2d 箱 %5.2f 押し %5.2f" % (s[1], wd(s[4]), wd(s[5])) if s else "—", "節 %2d 見え %5.2f 箱 %5.2f 押し %5.2f" % (c[1], wd(c[3]), wd(c[4]), wd(c[5])) if c else "—"))
same = sum(1 for k in W if len(W[k]) == 2 and W[k]["サーバー"][4] == W[k]["手元"][4] and W[k]["サーバー"][5] == W[k]["手元"][5])
print("幅がサーバーと手元で同じ周期 %d / %d" % (same, sum(1 for k in W if len(W[k]) == 2)))
rr = re.compile(r"壁の走り 台本 63 周期 (\d+) サーバー (人|bot) ｜ 役 (\d)（幅 ([\d.]+) m）・(前から|後ろから)・(.*?) ｜ 節 (\d+) ｜ 形の答え (\S+) → 結果 (\S+) (✅|🔴) ｜ (.*)")
rc = re.compile(r"壁の走り 台本 63 周期 (\d+) 手元 ｜ 役 (\d) ｜ 節 (\d+) ｜ 終わりの位置 = 壁の前 (-?[\d.]+) m・横 (-?[\d.]+) m ｜ この周期の戻し (\d+) 回・合計 (-?[\d.]+) cm")
cl = {}
for l in C:
    m = rc.search(l)
    if m: cl[int(m.group(1))] = (float(m.group(4)), float(m.group(5)), int(m.group(6)), float(m.group(7)))
tot = collections.Counter(); g = collections.defaultdict(collections.Counter)
corr = collections.defaultdict(list)
dropped = []
for l in S:
    m = rr.search(l)
    if not m: continue
    k = int(m.group(1)); who = m.group(2)
    if who == "人" and k in early:
        dropped.append("周期 %d = %s %s（%s）" % (k, m.group(9), m.group(10), m.group(6)))
        continue
    tot[(who, m.group(10))] += 1
    key = (who, m.group(6), m.group(8))
    g[key][m.group(9)] += 1
    if who == "人" and k in cl:
        sx = float(re.search(r"壁の前 (-?[\d.]+) m", m.group(11)).group(1))
        corr[m.group(6)].append((k, sx, cl[k][0], cl[k][2], cl[k][3]))
if pred is not None:
    tag = "外さない（--keep-early）" if keep_early else ("外した %d 周期: %s" % (len(dropped), "・".join(dropped) if dropped else "無し"))
    print("途中で入った周期（人の機体だけ・🔴 も ✅ も数えない）: %s ｜ 理由 = 周期の始まりが手元の予測の始まり %s より前 ｜ 周期の始まりを読めた周期 %d" % (tag, pred.strftime("%H:%M:%S.%f")[:-3], len(cstart)))
print("走り:", {"%s %s" % k: v for k, v in tot.items()})
for k in sorted(g): print("  %-4s %-34s 形の答え %s → %s" % (k[0], k[1], k[2], dict(g[k])))
print("人の機体: 周期・サーバーの終わりの位置・手元の終わりの位置・戻しの回数・戻しの合計 cm")
for k, v in corr.items(): print("  ■", k, v if full else v[:4])
