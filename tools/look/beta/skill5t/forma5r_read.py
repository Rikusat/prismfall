# -*- coding: utf-8 -*-
"""監査 β §5t 破-3 の形 A を読む（C:/xgear_tools/board/forma5r.sh の出力）。
   クライアントの自機が §5t の押し方（xgear.CCNetAutoSkill 6 = 試合の時計の 12 秒の周期: 0.5〜2.5 秒 右クリック / 4.0 秒 Q / 4.6 秒 もう一度 Q / 10.0 秒 F）。
   出す物:
     ① 自機の技の窓ごとの戻し（右クリック 0.5〜3.0 / Q 4.0〜6.5 / F 10.0〜12.0）と対照（それ以外 = 6.5〜10.0）= T4a（30 cm 超）の数も
     ② 手元の証人: 敵の透明（[CC-ALT] 見え → 1）・他機のバリア（[CC-ALT] バリア 入 = 敵 / 味方）・分身の写しの比べ（[CC-DECOY-REP]）・下りの最大（[CC-SKILLV]）
     ③ サーバーの証人: 自機（クライアント）の技 = [CC-5T] の行・進む壁を出した / 止めた（もう一度 Q）・ロールの依頼
   🔴 陰性対照 = 対照の窓（自機は何も押さない 6.5〜10.0 秒）。空振りの合格を避ける = 各証人の数を必ず出す（0 なら 0 と書く）。
   py -3 -X utf8 forma5r_read.py <出力 dir>"""
import io
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
d = sys.argv[1]
cl = io.open(os.path.join(d, "client.log"), encoding="utf-8", errors="replace").read()
sv = io.open(os.path.join(d, "server.log"), encoding="utf-8", errors="replace").read()
RE_C = re.compile(r"\[CC-NETCAUSE\] 戻し t=([\d.]+) 機体=\S+ seq=\d+ cm=([\d.]+) 札=(\S+)")
corr = [(float(t), float(cm), why) for t, cm, why in RE_C.findall(cl)]
win = {"右クリック 0.5〜3.0": (0.5, 3.0), "Q 4.0〜6.5": (4.0, 6.5), "F 10.0〜12.0": (10.0, 12.0), "対照 6.5〜10.0": (6.5, 10.0)}
t_first = 15.0   # 試合の頭の 15 秒は除く（C-352 = 前からの頭の戻し）
print("クライアントの戻し（試合の頭 15 秒を除く）: %d 回" % sum(1 for c in corr if c[0] >= t_first))
for k, (a, b) in win.items():
    xs = [c for c in corr if c[0] >= t_first and a <= (c[0] % 12.0) < b]
    n = len(xs)
    big = sum(1 for c in xs if c[1] > 30.0)
    mx = max([c[1] for c in xs] or [0.0])
    span = (b - a)
    print("  %s（周期あたり %.1f 秒）: 戻し %d 回・30 cm 超 %d・最大 %.1f cm ｜ 札 %s" % (k, span, n, big, mx, {w: sum(1 for c in xs if c[2] == w) for w in sorted(set(c[2] for c in xs))} or "—"))
lk = re.findall(r"\[CC-ALT\] 見え (\S+): (-?\d) → (\d)", cl)
print("手元: 他機の見えの切り替え %d 回（→ 1 = 敵の透明を描かない %d・→ 2 = 味方の半透明 %d）" % (len(lk), sum(1 for x in lk if x[2] == "1"), sum(1 for x in lk if x[2] == "2")))
bar = re.findall(r"\[CC-ALT\] バリア (\S+): (入|切)（向き (-?\d+)°・(敵|味方)）", cl)
print("手元: 他機のバリアの変わり目 %d 回（敵の入 %d・味方の入 %d・向きの種類 %d）" % (len(bar), sum(1 for x in bar if x[1] == "入" and x[3] == "敵"), sum(1 for x in bar if x[1] == "入" and x[3] == "味方"), len(set(x[2] for x in bar))))
dr = re.findall(r"\[CC-DECOY-REP\] t=[\d.]+ 分身 \S+（元 \S+・[^・]*・ロール (\d)）: 比べた欄 名札 (\d+)・動き (\d+)[^｜]*｜ 違う名札の欄 (\d+)", cl + sv)
print("分身の写しの比べ [CC-DECOY-REP]: %d 行・違う名札の欄が在る行 %d" % (len(dr), sum(1 for x in dr if x[3] != "0")))
dn = [int(x) for x in re.findall(r"\[CC-SKILLV\][^\n]*下り (-?\d+) B/s", cl)]
dn_ok = [x for x in dn if x >= 0]
print("手元の下り（[CC-SKILLV]・0.25 秒ごと）: 標本 %d・最大 %d B/s・中央 %d B/s" % (len(dn_ok), max(dn_ok or [0]), sorted(dn_ok)[len(dn_ok) // 2] if dn_ok else 0))
m5 = re.search(r"\[CC-5T\] 試合の終わり[^\n]*", sv)
print("サーバー [CC-5T]: %s" % (m5.group(0)[:600] if m5 else "行が無い"))
rq = re.findall(r"\[CC-ROLE\][^\n]*", cl)
print("ロールの依頼（手元）: %s" % (rq[0][:160] if rq else "行が無い"))
ws = len(re.findall(r"進む壁 を出した|進む壁を出した", sv))
wq = re.findall(r"進む壁が止まった（もう一度 Q[^\n]*", sv)
print("サーバー: 進む壁が止まった（もう一度 Q）%d 回" % len(wq))
