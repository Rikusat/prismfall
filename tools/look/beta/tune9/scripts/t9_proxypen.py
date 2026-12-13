# -*- coding: utf-8 -*-
"""tune9 段 2（docs/78 §5z-36 の 3 (a)）: 他機の姿が壁に潜って見えるかを、クライアントの画面で直に数える。
   [CC-PROXY] の pen = 置く前の姿の船体の箱が静的な壁（床・天井でない面・機体と技の壁を除く）に入った量（m）/ fix = 外へ戻した後にもう一度測った量（xgear.CCProxyDepen 0 なら pen と同じ）。
   🔴 段 1 の道具（t9_proxy.py の「食い込み」）は名札で突き合わせた = ジャマーの本体と分身が同じ名札・クライアントの時計のずれ・柱の面の向きで、別の機体・別の時刻の位置を数えていた（段 2 で名指し）。
   py -3 -X utf8 t9_proxypen.py <ランの dir> [...]"""
import io
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
PRX = re.compile(r"\[CC-PROXY\] gt=([\d.\-]+) (.+?) x=([\d.\-]+) y=([\d.\-]+) ex=([\d.\-]+) up=(\d) pen=([\d.\-]+) fix=([\d.\-]+)(?: mov=(\d+))?")


def pct(xs, q):
    if not xs:
        return 0.0
    s = sorted(xs)
    return s[min(len(s) - 1, int(round(q * (len(s) - 1))))]


def main():
    rc = 0
    for d in sys.argv[1:]:
        n = 0
        pens, fixes = [], []
        ex_pen = 0
        ev, ev_fix = 0, 0
        mov_f, mov_n = 0, 0   # 🔴 監査 s2b: 可動橋で除いた入り（1 cm 超）のフレーム・数（行に mov が無い版 = 数えない）
        last = {}
        for ln in io.open(os.path.join(d, "client.log"), encoding="utf-8", errors="replace"):
            m = PRX.search(ln)
            if not m:
                continue
            n += 1
            g = m.groups()
            p, f, ex = float(g[6]), float(g[7]), float(g[4])
            if p > 0.0:
                pens.append(p)
                if ex > 0.0:
                    ex_pen += 1
            if f > 0.0:
                fixes.append(f)
            if g[8] is not None and int(g[8]) > 0:
                mov_f += 1
                mov_n += int(g[8])
            # 出来事 = 同じ名札が 0.3 m 超で入り始めた（前のフレームは 0.3 m 以下）
            k = g[1].strip()
            if p > 0.3 and last.get(k, 0.0) <= 0.3:
                ev += 1
            last[k] = p
        if n == 0:
            print("🔴 %s ｜ [CC-PROXY] の pen の行が無い = 未測定" % d)
            rc = 1
            continue
        over = sum(1 for x in pens if x > 0.3)
        over_f = sum(1 for x in fixes if x > 0.3)
        print("[T9-PROXYPEN] %s ｜ 他機の姿 %d フレーム ｜ 戻す前: 壁に入った %d（%.3f%%）・0.3 m 超 %d（%.4f%%）・最大 %.2f m・90%% %.2f m（入った中）・先読みの間 %d・0.3 m 超に入った出来事 %d ｜ 戻した後: 入った %d・0.3 m 超 %d・最大 %.2f m" % (
            d, n, len(pens), 100.0 * len(pens) / n, over, 100.0 * over / n, max(pens) if pens else 0.0, pct(pens, 0.9), ex_pen, ev, len(fixes), over_f, max(fixes) if fixes else 0.0))
        print("[T9-PROXYPEN-MOV] %s ｜ 可動橋で除いた入り（1 cm 超・戻す前）%d フレーム・%d 個（行に mov が無い版は 0）" % (d, mov_f, mov_n))
    return rc


if __name__ == "__main__":
    sys.exit(main())
