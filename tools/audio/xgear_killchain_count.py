# -*- coding: utf-8 -*-
"""撃破の音の型が 1 試合に何回 鳴るか・段ごとの回数を、サーバーのログの撃破の行から数える（tune4・docs/78 §5z-24）。

  読む行 = [CC-RULE] t=<秒> 撃破 <倒された機体>（チーム A|B）← <撃破した機体>（武器）
  数え方（チームの共有 = 新）: チームの最後の撃破から SEC 秒の内 = +1・過ぎたら 1。撃破した本人が倒されても戻さない。
  数え方（前 = 本人だけ）   : 撃破した本人の前の撃破から SEC 秒の内 = +1。本人が倒されたら戻す。聞くのは本人だけ。
  「後半が鳴る前に切られた」 = 同じチームの次の撃破が GAP 秒（既定 0.8）の内に来た型（声と祝福が鳴らない）。
  新しいビルドのログなら、サーバーの数の行（[CC-TUNE] 試合の終わり: チームの連続の撃破）と突き合わせる（合わなければ ❌）。

  使い方: py -3 -X utf8 tools/audio/xgear_killchain_count.py <server.log> [<server.log> ...] [--sec 10] [--gap 0.8]
"""
import io
import re
import sys

RE_K = re.compile(r"\[CC-RULE\] t=([\d.]+) 撃破 (\S+?)（チーム ([AB])）← (\S+?)（")
RE_SRV = re.compile(r"\[CC-TUNE\] 試合の終わり: チームの連続の撃破（xgear\.CCVoKillTeam (\d)・([\d.]+) 秒の内）段ごとの回数 = チーム A 1: (\d+)・2: (\d+)・3: (\d+)・4 以上: (\d+)（最大 (\d+)）｜ チーム B 1: (\d+)・2: (\d+)・3: (\d+)・4 以上: (\d+)（最大 (\d+)）")


def count(path, sec, gap):
    lines = io.open(path, encoding="utf-8", errors="replace").read().splitlines()
    ev = []
    for l in lines:
        m = RE_K.search(l)
        if m:
            ev.append((float(m.group(1)), m.group(2), m.group(3), m.group(4)))
    out = {}
    for tm in "AB":
        ks = [e for e in ev if e[2] != tm]          # このチームの撃破 = 相手のチームの機体が倒された行
        hist, n, last, mx, cut, run = [0, 0, 0, 0], 0, -1e9, 0, 0, []
        for i, e in enumerate(ks):
            n = n + 1 if (n > 0 and e[0] - last <= sec) else 1
            last = e[0]
            hist[min(n, 4) - 1] += 1
            mx = max(mx, n)
            if i + 1 < len(ks) and ks[i + 1][0] - e[0] < gap:
                cut += 1
        # 4 以上が続いた長さ（張り付き）= 4 以上の型が続けて鳴った回数の最大
        streak, best = 0, 0
        n, last = 0, -1e9
        for e in ks:
            n = n + 1 if (n > 0 and e[0] - last <= sec) else 1
            last = e[0]
            streak = streak + 1 if n >= 4 else 0
            best = max(best, streak)
        # 前の数え方（本人だけ）: 機体ごと・倒されたら戻す
        old = {}
        oh = {}
        for e in sorted(ev):
            t, tgt, tteam, kil = e
            if tteam != tm:
                st = old.get(kil, (0, -1e9))
                c = st[0] + 1 if (st[0] > 0 and t - st[1] <= sec) else 1
                old[kil] = (c, t)
                oh.setdefault(kil, [0, 0, 0, 0])[min(c, 4) - 1] += 1
            else:
                if tgt in old:
                    old[tgt] = (0, -1e9)
        per = sorted(oh.items())
        out[tm] = dict(n=len(ks), hist=hist, mx=mx, cut=cut, best4=best, old=per)
    srv = None
    for l in lines:
        m = RE_SRV.search(l)
        if m:
            g = m.groups()
            srv = dict(on=int(g[0]), sec=float(g[1]), A=[int(x) for x in g[2:6]], Amax=int(g[6]), B=[int(x) for x in g[7:11]], Bmax=int(g[11]))
    return out, srv, len(ev)


def main():
    a = sys.argv[1:]
    sec = float(a[a.index("--sec") + 1]) if "--sec" in a else 10.0
    gap = float(a[a.index("--gap") + 1]) if "--gap" in a else 0.8
    files = [x for i, x in enumerate(a) if not x.startswith("--") and (i == 0 or a[i - 1] not in ("--sec", "--gap"))]
    if not files:
        print(__doc__)
        return 2
    bad = 0
    tot = [0, 0, 0, 0]
    rows = 0
    print("[KILLCHAIN] 連続と数える秒 %.1f・後半までの間 %.1f 秒 ｜ 1 行 = 1 試合の 1 チーム（そのチームの全員が聞く型）" % (sec, gap))
    for f in files:
        o, srv, nev = count(f, sec, gap)
        nm = "/".join(f.replace("\\", "/").split("/")[-3:-1])
        for tm in "AB":
            d = o[tm]
            chk = ""
            if srv:
                same = srv[tm] == d["hist"] and srv[tm + "max"] == d["mx"] and abs(srv["sec"] - sec) < 1e-6
                chk = " ｜ サーバーの数の行 %s %s" % (srv[tm], "✅ 同じ" if same else "❌ 違う")
                bad += 0 if same else 1
            oldmax = max([sum(h) for _k, h in d["old"]] or [0])
            oldh = [sum(h[i] for _k, h in d["old"]) for i in range(4)]
            print("  %s チーム %s: 型 %3d 回 ｜ 段 1: %2d・2: %2d・3: %2d・4 以上: %2d（最大の数 %d・4 以上が続いた最大 %d 回）｜ 後半の前に切られた %d ｜ 前の数え方（本人だけ）= 1 人が聞く最大 %d 回・全員の合計の段 %s%s"
                  % (nm, tm, d["n"], d["hist"][0], d["hist"][1], d["hist"][2], d["hist"][3], d["mx"], d["best4"], d["cut"], oldmax, oldh, chk))
            for i in range(4):
                tot[i] += d["hist"][i]
            rows += 1
        if nev == 0:
            print("  🔴 %s: 撃破の行が 0（ログの形が違う・試合が回っていない）" % nm)
            bad += 1
    s = sum(tot)
    if rows and s:
        print("[KILLCHAIN] 合計 %d 行: 型 %d 回（1 行の平均 %.1f）｜ 段 1: %d（%.0f%%）・2: %d（%.0f%%）・3: %d（%.0f%%）・4 以上: %d（%.0f%%）" % (rows, s, s / rows, tot[0], 100.0 * tot[0] / s, tot[1], 100.0 * tot[1] / s, tot[2], 100.0 * tot[2] / s, tot[3], 100.0 * tot[3] / s))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
