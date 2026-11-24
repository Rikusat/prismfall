# -*- coding: utf-8 -*-
"""docs/78 §5t の形 A（台本 25）を読む: 人の機体へ 12 秒ごとに 2 秒 = 敵の進む壁 / 6 秒 = 味方の道 / 9 秒 = 敵の道。
   クライアントの [CC-NETCAUSE]（戻し 1 回ごと・試合の時刻 t・cm・札）を、出来事の後 2.5 秒の窓と、それ以外の窓（対照）で数える。
   🔴 陰性対照 = 出来事の無い窓（周期の 0〜2・4.5〜6・11.5〜12 秒）。押しが効いた証人 = サーバーの [CC-5T] の「押し出された刻み」・クライアントの [CC-SKILLV] の速さ。
   py -3 -X utf8 forma25_read.py <形 A の出力 dir>"""
import io
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
d = sys.argv[1]
cl = io.open(os.path.join(d, "client.log"), encoding="utf-8", errors="replace").read()
sv = io.open(os.path.join(d, "server.log"), encoding="utf-8", errors="replace").read()
RE_C = re.compile(r"\[CC-NETCAUSE\] 戻し t=([\d.]+) 機体=\S+ seq=\d+ cm=([\d.]+) 札=(\S+)")
RE_E = re.compile(r"\[CC-SKILL\] t=([\d.]+) 台本 25: 人 \S+ (の前 11 m から向かってくる敵の進む壁 を出した|の向きへ 味方 の道|の向きへ 敵 の道|[^\n]*)")
ev = []
for t, what in RE_E.findall(sv):
    k = "壁" if "進む壁 を出した" in what else ("味方の道" if "味方 の道" in what else ("敵の道" if "敵 の道" in what else None))
    if k:
        ev.append((float(t), k))
corr = [(float(t), float(cm), why) for t, cm, why in RE_C.findall(cl)]
print("出来事 %d（壁 %d・味方の道 %d・敵の道 %d）・クライアントの戻し %d 回" % (len(ev), sum(1 for e in ev if e[1] == "壁"), sum(1 for e in ev if e[1] == "味方の道"), sum(1 for e in ev if e[1] == "敵の道"), len(corr)))
win = {"壁": [], "味方の道": [], "敵の道": []}
used = set()
for t0, k in ev:
    xs = [c for c in corr if t0 <= c[0] < t0 + 2.5]
    win[k].append(xs)
    used.update(id(c) for c in xs)
for k, ws in win.items():
    n = sum(len(x) for x in ws)
    mx = max([c[1] for x in ws for c in x] or [0.0])
    sm = sum(c[1] for x in ws for c in x)
    why = {}
    for x in ws:
        for c in x:
            why[c[2]] = why.get(c[2], 0) + 1
    print("  %s の後 2.5 秒（%d 回）: 戻し %d 回・合計 %.0f cm・最大 %.1f cm ｜ 札 %s" % (k, len(ws), n, sm, mx, why or "—"))
# 対照 = 出来事の窓の外
t_end = max([c[0] for c in corr] + [e[0] for e in ev] + [0.0])
t_first = min([e[0] for e in ev] + [t_end])
ctrl = [c for c in corr if id(c) not in used and c[0] >= t_first]
span = max(1.0, t_end - t_first - 2.5 * len(ev))
print("  対照（出来事の窓の外・%.0f 秒）: 戻し %d 回 = 2.5 秒あたり %.2f 回・最大 %.1f cm" % (span, len(ctrl), len(ctrl) / span * 2.5, max([c[1] for c in ctrl] or [0.0])))
m = re.search(r"\[CC-5T\][^\n]*押し出された刻み (\d+)", sv)
print("  サーバーの押し出された刻み = %s（証人）" % (m.group(1) if m else "行が無い"))
lk = re.findall(r"\[CC-ALT\] 見え (\S+): (-?\d) → (\d)", cl)
print("  クライアントの見えの切り替え（透明）: %d 回（→ 1 = 敵の画面で描かない %d・→ 2 = 味方の半透明 %d）" % (len(lk), sum(1 for x in lk if x[2] == "1"), sum(1 for x in lk if x[2] == "2")))
