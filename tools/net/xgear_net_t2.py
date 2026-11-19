#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_net_t2.py — T2（自機の予測）の表の 1 行を、形 A のランのログから作る（完成フェーズ 段 2・docs/86 §12）。

  使い方:
    py -3 -X utf8 tools/net/xgear_net_t2.py <ランの置き場>... [--expect-corr] [--label 名前]
      <ランの置き場> = xgear_net_run.py の --out（client.log・server.log・net_run.txt が在る）
      --expect-corr = 陰性対照（わざと食い違わせた回）= 戻しが数えられていれば ✅

  数える窓 = クライアントの「自機の台本を始める」の後の最初の [CC-NET] 自機 の行 〜 最後の行（出だしの落ち着きは数えない）。
  線（docs/86 §12・遅れ 100 ms）: 戻し 10 秒に 1 回以下・平均 10 cm 以下・30 cm 超 0。
  証人: 予測の刻み > 0・照合 > 0・他機の刻みが増えていない・サーバーが使った入力 > 0・食い違いの証人 [CC-PARITY] が両側で同じ。
  🔴 証人が欠けた行は「未測定」（✅ にしない）。
"""
import io
import os
import re
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

OWN = re.compile(r"\[CC-NET\] 自機 \S+ ｜ 予測の刻み (\d+)・送った包み (\d+)（入力 (\d+)）・届いた姿 (\d+)・照合 (\d+)（番号が控えに無い (\d+)）｜ 戻し (\d+) 回（平均 ([\d.]+) cm・最大 ([\d.]+) cm・30 cm 超 (\d+)）・踏み直した刻み (\d+)・跳んだ (\d+) ｜ 照合の差の最大 ([\d.]+) cm ｜ この窓: 戻しの最大 ([\d.]+) cm・照合の差の最大 ([\d.]+) cm・戻しの合計 ([\d.]+) cm ｜ 控え (\d+) ｜ 他機 (\d+) 機の刻み (\d+)")
SRV = re.compile(r"\[CC-NET\] サーバー \S+ ｜ 届いた包み (\d+)・使った入力 (\d+)・くり返した刻み (\d+)・溜め直し (\d+) 回・溢れて捨てた (\d+)・重なり (\d+) ｜ 列 (\d+)・最後に使った番号 \d+ ｜ 待った刻み (\d+)・追い付いた刻み (\d+)・遅れて届いて捨てた (\d+)・抜けを埋めた (\d+)")
PAR = re.compile(r"\[CC-PARITY\] \S+ ｜ \S+ ｜ (.*)$")


def read(p):
    return io.open(p, encoding="utf-8", errors="replace").read().split("\n") if os.path.exists(p) else []


def one(d, expect_corr):
    cl, sv = read(os.path.join(d, "client.log")), read(os.path.join(d, "server.log"))
    meta = " ".join([l for l in read(os.path.join(d, "net_run.txt")) if l.strip()][-1:])
    m = re.search(r"遅れ 往復 (\d+) ms・揺れ (\d+)・欠け ([\d.]+)%", meta)
    cond = ("遅れ %s ms・揺れ %s・欠け %s%%" % m.groups()) if m else "条件 ?"
    i0 = next((i for i, l in enumerate(cl) if "自機の台本を始める" in l), None)
    own = [(i, OWN.search(l)) for i, l in enumerate(cl)]
    own = [(i, [float(x) for x in mm.groups()]) for i, mm in own if mm]
    srv = [[float(x) for x in mm.groups()] for mm in (SRV.search(l) for l in sv) if mm]
    pa = next((PAR.search(l).group(1).strip() for l in sv if PAR.search(l)), None)
    pb = next((PAR.search(l).group(1).strip() for l in cl if PAR.search(l)), None)
    name = os.path.basename(os.path.normpath(d))
    if i0 is None or len([o for o in own if o[0] > i0]) < 3 or len(srv) < 2:
        print("| %s | %s | 🔴 未測定（台本の後の [CC-NET] の行が足りない: 自機 %d・サーバー %d・台本 %s）|" % (name, cond, len(own), len(srv), "在る" if i0 is not None else "無い"))
        return False
    win = [o[1] for o in own if o[0] > i0]
    a, b = win[0], win[-1]
    steps = b[0] - a[0]
    sec = steps / 120.0
    corr = b[6] - a[6]
    big = b[9] - a[9]
    csum = b[15] - a[15]
    avg = (csum / corr) if corr > 0 else 0.0
    cmax = max(w[13] for w in win[1:])
    emax = max(w[14] for w in win[1:])
    acks = b[4] - a[4]
    miss = b[5] - a[5]
    proxy = b[18] - a[18]
    hist = max(w[16] for w in win)
    s0 = next((s for s in srv if s[1] >= a[0] * 0.5), srv[0])
    used, starve, drop = srv[-1][1] - s0[1], srv[-1][2] - s0[2], srv[-1][4] - s0[4]
    wait, catch, late, gap = (srv[-1][k] - s0[k] for k in (7, 8, 9, 10))
    qmax = max(s[6] for s in srv)
    per10 = corr / sec * 10.0 if sec > 0 else 0.0
    # 走っている証人: 台本の後の [CC-PAWN] の行の速さ（自機だけが出す行）
    sp = sorted(float(m.group(1)) for m in (re.search(r"\[CC-PAWN\] t=.*速さ ([\d.]+) m/s", l) for l in cl[i0:]) if m)
    vmed = sp[len(sp) // 2] if sp else -1.0
    vfast = (sum(1 for v in sp if v >= 10.0) * 100.0 / len(sp)) if sp else 0.0
    wit = (steps > 0 and acks > 0 and proxy == 0 and used > 0 and pa is not None and pb is not None)
    par = "同じ" if (pa is not None and pa == pb) else ("🔴 違う" if (pa and pb) else "🔴 無い")
    in_line = (per10 <= 1.0 and avg <= 10.0 and big == 0)
    if not wit:
        verdict = "🔴 未測定（証人）"
    elif expect_corr:
        verdict = "✅ 陰性対照（戻しが数えられた）" if corr > 0 else "🔴 陰性対照なのに戻し 0 = 計器を疑う"
    else:
        verdict = "✅ 線の内" if in_line else "線の外"
    print("| %s | %s | %.0f 秒（刻み %d・速さ 中央値 %.1f m/s・10 m/s 以上 %.0f%%）| 戻し %d 回 = 10 秒に %.2f 回・平均 %.1f cm・最大 %.1f cm・30 cm 超 %d | 照合 %d（控えに無い %d）・差の最大 %.2f cm・控え 最大 %d 刻み | サーバー: 使った %d・当て推量 %d・溢れて捨てた %d・待った %d・追い付いた %d・遅れて捨てた %d・抜けを埋めた %d・列 最大 %d | 他機の刻み +%d・証人の行 %s | %s |" % (
        name, cond, sec, steps, vmed, vfast, corr, per10, avg, cmax, big, acks, miss, emax, hist, used, starve, drop, wait, catch, late, gap, qmax, proxy, par, verdict))
    return (corr > 0) if expect_corr else (wit and True)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    exp = "--expect-corr" in sys.argv
    print("| ラン | 条件 | 窓 | 戻し（自機が戻された回数と距離）| 照合 | サーバーの入力 | 証人 | 判定 |")
    print("|---|---|---|---|---|---|---|---|")
    ok = True
    for d in args:
        ok = one(d, exp) and ok
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
