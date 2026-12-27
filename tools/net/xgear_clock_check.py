#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_clock_check.py — 🔴 HUD4h（Ric 2026-12-17・docs/78 §5z-45）: 対戦の形（形 A = サーバー + クライアント）で、クライアントの HUD の時計がサーバーとどれだけずれるかを測る。

回し方（計器の口 xgear.CCClockLog = 製品では無い）:
  MSYS_NO_PATHCONV=1 py -3 -X utf8 tools/net/xgear_net_run.py --map /Game/XGear/Maps/XGear_CCK_HaloB --sec 70 --lag 100 --jitter 10 \
      --client-exec "xgear.CCSkillProbe 1, xgear.CCClockLog 0.5" \
      --server-exec "xgear.CCMatch 1, xgear.CCRuleTest 11, xgear.CCHitTest 20, xgear.CCKillTest 36, xgear.CCClockLog 0.5" --out <dir>
  py -3 -X utf8 tools/net/xgear_clock_check.py <dir> [--gate]
  🔴 LOAD1（2026-12-17）: 開発の版のクライアントの入りがサーバーの 21〜24 秒になった = xgear.CCHitTest 45, xgear.CCKillTest 55・--sec 95 で回す（台本 11 の撃破 = 26 秒は動かせない = 入りが 26 秒より後なら ③ の場面が 0 = 回し直す）

読む物（同じ PC の 2 つのプロセス = 壁の時計 FPlatformTime::Seconds は同じ物差し）:
  [CC-CLOCK]      サーバーとクライアントの時計の行（壁・世界・Now・差し・標本の平均と数・世界の遅れ・長いフレーム）
  [CC-CLOCK-RESP] クライアントの復帰の残り秒 / [CC-RULE] … 復帰（サーバーの実際の復帰 = UE のログの時刻 → 壁へ直す）
  [CC-CLOCK-FEED] クライアントの撃破の札の行の出入り / [CC-RULE] … 撃破（サーバーの撃破の時刻）
出す物:
  ① 同じ瞬間（壁）のサーバーの Now とクライアントの Now の差（時間の並び）  ② 差の中身 = 世界の時計の遅れ・差しの追い付き
  ③ 復帰の残り秒の誤差（クライアントが 0 と読む瞬間 − サーバーの実際の復帰）  ④ 撃破の札の行が出ていた長さ（サーバーの撃破から数えて）
  --gate = 線（③ ≤ 0.1 秒・④ 8 秒 ± 0.25・① の最後の 10 秒の絶対値 ≤ 0.1）で ✅ / ❌ を出す。場面が無い（0 件）= 🔴"""
import datetime
import io
import os
import re
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

RE_TS = re.compile(r"^\[(\d{4})\.(\d\d)\.(\d\d)-(\d\d)\.(\d\d)\.(\d\d):(\d{3})\]")
RE_CLK = re.compile(r"\[CC-CLOCK\] 役 (\S+)（([^）]*)）｜ 壁 ([\d.]+) ｜ 世界 ([\d.\-]+) ｜ Now ([\d.\-]+) ｜ 差し ([\d.\-]+) ｜ 配られた世界 ([\d.\-]+) ｜ 標本の平均 ([\d.\-]+)（数 (\d+)）｜ 世界の遅れ ([\d.\-]+) 秒.*｜ 長いフレーム (\d+)・最長 ([\d.]+) ｜ フレーム (\d+)")
RE_LONG = re.compile(r"\[CC-CLOCK\] 🔴 長いフレーム（(\S+)）: 実 ([\d.]+) 秒.*｜ 壁 ([\d.]+)・世界 ([\d.\-]+)")
RE_RESP = re.compile(r"\[CC-CLOCK-RESP\] 残り ([\d.\-]+) 秒（復帰の時刻 ([\d.\-]+) − Now ([\d.\-]+)）｜ 壁 ([\d.]+)")
RE_RESP_END = re.compile(r"\[CC-CLOCK-RESP\] 倒れが終わったのを見た（復帰）｜ Now ([\d.\-]+) ｜ 壁 ([\d.]+)")
RE_FEED = re.compile(r"\[CC-CLOCK-FEED\] 撃破の札の行 (\d+) → (\d+) ｜ 出ている行の時刻 古い ([\d.\-]+)・新しい ([\d.\-]+) ｜ Now ([\d.\-]+) ｜ 壁 ([\d.]+)")
RE_KILL = re.compile(r"\[CC-RULE\] t=([\d.]+) 撃破 (\S+)（チーム (\S)）← (\S+)（([^）]*)）｜ 復帰まで ([\d.]+) 秒")
RE_BACK = re.compile(r"\[CC-RULE\] t=([\d.]+) 復帰 (\S+)（チーム")


def ts(l):
    m = RE_TS.match(l)
    if not m:
        return None
    y, mo, d, h, mi, s, ms = [int(x) for x in m.groups()]
    return datetime.datetime(y, mo, d, h, mi, s, ms * 1000).timestamp()


def rd(d, f):
    p = os.path.join(d, f)
    return io.open(p, encoding="utf-8", errors="replace").read().splitlines() if os.path.exists(p) else []


def interp(xs, ys, x):
    if not xs:
        return None
    if x <= xs[0]:
        i = 0
    elif x >= xs[-1]:
        i = len(xs) - 2
    else:
        i = max(k for k in range(len(xs) - 1) if xs[k] <= x)
    if len(xs) < 2:
        return ys[0]
    x0, x1, y0, y1 = xs[i], xs[i + 1], ys[i], ys[i + 1]
    return y0 + (y1 - y0) * (x - x0) / max(1e-9, x1 - x0)


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    d = sys.argv[1]
    gate = "--gate" in sys.argv
    S, C = rd(d, "server.log"), rd(d, "client.log")
    sv, cl, s_ts = [], [], []
    for l in S:
        m = RE_CLK.search(l)
        if m and m.group(1) == "サーバー":
            sv.append([float(m.group(k)) for k in (3, 4, 5, 10)] + [int(m.group(11)), float(m.group(12))])
            s_ts.append((ts(l), float(m.group(3))))
    for l in C:
        m = RE_CLK.search(l)
        if m and m.group(1) == "クライアント":
            cl.append([float(m.group(k)) for k in (3, 4, 5, 6, 7, 8)] + [int(m.group(9)), float(m.group(10)), int(m.group(11)), float(m.group(12))])
    longs = [(m.group(1), float(m.group(2)), float(m.group(3))) for l in S + C for m in [RE_LONG.search(l)] if m]
    print("[CLOCK-CHECK] %s ｜ 時計の行: サーバー %d・クライアント %d ｜ 長いフレーム（0.4 秒を越えた）の行 %d" % (d, len(sv), len(cl), len(longs)))
    if len(sv) < 4 or len(cl) < 4:
        print("[CLOCK-CHECK] 🔴 時計の行が足りない（xgear.CCClockLog を両方に渡す）")
        return 1
    sw, sn = [r[0] for r in sv], [r[2] for r in sv]
    # UE のログの時刻（UTC・ms）→ 壁（FPlatformTime）: サーバーの時計の行で差を取る（中央値）
    offs = sorted(w - t for t, w in s_ts if t is not None)
    off = offs[len(offs) // 2]
    w0 = cl[0][0]
    print("① 同じ瞬間のサーバーの Now とクライアントの Now（壁の時計で並べる・クライアントの入りからの秒）")
    print("   入りから | クライアント − サーバー | 差し − 標本の平均 | 標本の数 | 世界の遅れ（C）| 世界の遅れ（S）| 長いフレーム（C）")
    errs = []
    step = max(1, len(cl) // 28)
    for i, r in enumerate(cl):
        w, wt, now, dl, rp, avg, num, lost, lf, mx = r
        e = now - interp(sw, sn, w)
        errs.append((w - w0, e))
        if i % step == 0 or i == len(cl) - 1:
            sl = interp(sw, [x[3] for x in sv], w)
            print("   %6.1f 秒 | %+7.3f 秒 | %+7.3f | %4d | %6.3f | %6.3f | %d（最長 %.2f 秒）" % (w - w0, e, dl - avg, num, lost, sl, lf, mx))
    # 🔴 長いフレームの 1 枚（その描きの間は通信を受け取れない）とその後 1 秒は「追い付く間」= 別に数える。入りの最初の 1 秒（標本の前）も同じ
    lw = [w - w0 for who, _fr, w in longs if who == "クライアント"]
    def settled(t):
        return t >= 1.0 and all(not (-0.01 <= t - x < 1.0) for x in lw)
    st = [(t, e) for t, e in errs if settled(t)] or errs
    worst = max(st, key=lambda t: abs(t[1]))
    rec = []
    for x in lw:
        aft = [(t, e) for t, e in errs if t >= x - 0.01]
        ok_t = next((t for k, (t, e) in enumerate(aft) if all(abs(e2) <= 0.1 for _t2, e2 in aft[k:k + 5])), None)
        rec.append((x, (ok_t - x) if ok_t is not None else None, aft[0][1] if aft else 0.0))
    tail = [e for t, e in errs if t >= errs[-1][0] - 10.0]
    print("   → 追い付いた後（長いフレームから 1 秒より後）でいちばん外れた時 = 入りから %.1f 秒で %+.3f 秒 ｜ 最後の 10 秒 = %+.3f 〜 %+.3f 秒" % (worst[0], worst[1], min(tail), max(tail)))
    for x, rt, e0 in rec:
        print("   長いフレーム（入りから %.1f 秒）の直後の差 %+.3f 秒 → 0.1 秒以内に戻るまで %s" % (x, e0, ("%.2f 秒" % rt) if rt is not None else "🔴 戻らなかった"))
    # 自前の差しの跳び（追い付いた後・行どうしの差）= 網の監査 HUD4h の気づき 1（鋸の形）
    own = [(float(m.group(1)), float(m.group(2))) for l in C for m in [re.search(r"\[CC-CLOCK\] 役 クライアント.*｜ 壁 ([\d.]+) ｜.*｜ 自前の差し ([\d.\-]+)", l)] if m]
    own = [(w - w0, v) for w, v in own if settled(w - w0)]
    if len(own) > 20:
        st2 = [own[k + 1][1] - own[k][1] for k in range(len(own) - 1) if own[k + 1][0] - own[k][0] < 0.5]
        vs = [v for _t, v in own]
        # 🔴 RI1 段 5c C-5: 行の間が 0.5 秒以上（頭に書いてある回し方 = xgear.CCClockLog 0.5）だと、跳びを数える相手が 0 個 = 前はここで落ちて合否の行まで届かなかった
        hop = "行どうしの上向きの跳び 最大 %+.1f ms・下向き 最大 %+.1f ms" % (max(st2) * 1000.0, min(st2) * 1000.0) if st2 else "行どうしの跳び = 未測定（行の間が 0.5 秒以上 = 測る時は xgear.CCClockLog を 0.25 に）"
        print("   自前の差し（追い付いた後・%d 行）: 幅 %.1f ms ｜ %s" % (len(own), (max(vs) - min(vs)) * 1000.0, hop))
    snaps = [l.split("[CC-CLOCK] ")[1][:90] for l in C if "自前の差しをすぐ合わせた" in l]
    if snaps:
        print("   自前の差しをすぐ合わせた行 %d: %s" % (len(snaps), " / ".join(x.split(": ")[1].split("｜")[0].strip() for x in snaps[-4:])))
    for who, fr, w in longs[:12]:
        print("   長いフレーム（%s）: 実 %.3f 秒・入りから %.1f 秒" % (who, fr, w - w0))
    # ③ 復帰
    resp = [(float(m.group(1)), float(m.group(2)), float(m.group(3)), float(m.group(4))) for l in C for m in [RE_RESP.search(l)] if m]
    resp_end = [(float(m.group(1)), float(m.group(2))) for l in C for m in [RE_RESP_END.search(l)] if m]
    backs = [(ts(l) + off, m.group(2)) for l in S for m in [RE_BACK.search(l)] if m and ts(l)]
    kills = [(ts(l) + off, m.group(2), m.group(4), float(m.group(6))) for l in S for m in [RE_KILL.search(l)] if m and ts(l)]
    res3 = []
    print("③ 復帰の残り秒（クライアントの HUD が読む数）とサーバーの実際の復帰")
    if resp:
        # 倒れごと = 復帰の時刻（サーバーの時刻）で分ける
        groups = {}
        for rem, ra, now, w in resp:
            if ra > 0:
                groups.setdefault(round(ra, 1), []).append((rem, w))
        for ra, rows in sorted(groups.items()):
            # クライアントが 0 と読む壁 = 残り + 壁（各行）の中央値
            zs = sorted(w + rem for rem, w in rows)
            z = zs[len(zs) // 2]
            near = [b for b in backs if abs(b[0] - z) < 6.0]
            if not near:
                print("   復帰の時刻 %.2f: クライアントの行 %d・サーバーの復帰の行が近くに無い" % (ra, len(rows)))
                continue
            b = min(near, key=lambda t: abs(t[0] - z))
            e0 = z - b[0]
            first = rows[0]
            seen = [w for _n, w in resp_end if abs(w - b[0]) < 3.0]
            res3.append(e0)
            print("   復帰の時刻 %.2f: クライアントの行 %d ｜ 最初の残り %.2f 秒 ｜ HUD が 0 と読む瞬間 − サーバーの実際の復帰 = %+.3f 秒%s" % (ra, len(rows), first[0], e0, (" ｜ 手元が復帰を見たのは実際の復帰の %+.3f 秒後" % (seen[0] - b[0])) if seen else ""))
    else:
        print("   🔴 クライアントの復帰の行が無い（倒れの場面が無い）")
    # ④ 撃破の札
    feed = [(int(m.group(1)), int(m.group(2)), float(m.group(3)), float(m.group(4)), float(m.group(5)), float(m.group(6))) for l in C for m in [RE_FEED.search(l)] if m]
    res4 = []
    print("④ 撃破の札（8 秒の窓）: サーバーの撃破から、クライアントで行が消えるまで")
    if feed and kills:
        ups = [f for f in feed if f[1] > f[0]]
        downs = [f for f in feed if f[1] < f[0]]
        kt = sorted(set(round(k[0], 2) for k in kills))
        for k in kt:
            up = [f[5] for f in ups if 0 <= f[5] - k < 2.0]
            dn = [f[5] for f in downs if 6.0 <= f[5] - k < 14.0]
            if up and dn:
                res4.append(dn[0] - k)
                print("   撃破（サーバー・入りから %.1f 秒）: 手元に出た = +%.3f 秒 ｜ 手元で消えた = +%.3f 秒（8 秒との差 %+.3f）" % (k - w0, up[0] - k, dn[0] - k, dn[0] - k - 8.0))
        if not res4:
            print("   🔴 出入りの組が取れなかった（撃破 %d・手元の出 %d・消え %d）" % (len(kt), len(ups), len(downs)))
    else:
        print("   🔴 撃破の札の行が無い（撃破 %d・手元の行 %d）" % (len(kills), len(feed)))
    if gate:
        ok = True
        rows = []
        g1 = max(abs(min(tail)), abs(max(tail)))
        rows.append(("① 最後の 10 秒の時計の差 ≤ 0.1 秒", g1 <= 0.1, "%.3f 秒" % g1))
        rows.append(("①' 追い付いた後のいちばん大きい差 ≤ 0.1 秒（長いフレームから 1 秒より後の全部）", abs(worst[1]) <= 0.1, "%+.3f 秒（入りから %.1f 秒）" % (worst[1], worst[0])))
        rows.append(("①'' 長いフレームの後 1 秒以内に 0.1 秒以内へ戻る（長いフレーム ≥ 1 = 証人）", bool(rec) and all(rt is not None and rt <= 1.0 for _x, rt, _e in rec), ("%d 回・最長 %.2f 秒" % (len(rec), max((rt or 99.) for _x, rt, _e in rec))) if rec else "🔴 長いフレームが無い（この行は確かめていない）"))
        rows.append(("③ 復帰の残り秒の誤差 ≤ 0.1 秒（場面 ≥ 1）", bool(res3) and max(abs(x) for x in res3) <= 0.1, ("最大 %.3f 秒・%d 回" % (max(abs(x) for x in res3), len(res3))) if res3 else "🔴 場面が無い"))
        rows.append(("④ 撃破の札が 8 秒 ± 0.25 で消える（場面 ≥ 1）", bool(res4) and max(abs(x - 8.0) for x in res4) <= 0.25, ("8 秒との差 最大 %.3f 秒・%d 回" % (max(abs(x - 8.0) for x in res4), len(res4))) if res4 else "🔴 場面が無い"))
        for nm, g, v in rows:
            ok &= g
            print("  %s %s ｜ %s" % ("✅" if g else "❌", nm, v))
        print("[CLOCK-CHECK] %s %d / %d 行" % ("✅ 全部 ✅" if ok else "❌", sum(1 for _n, g, _v in rows if g), len(rows)))
        return 0 if ok else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
