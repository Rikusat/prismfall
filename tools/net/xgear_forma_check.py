# -*- coding: utf-8 -*-
"""xgear_forma_check.py — 形 A（サーバー + クライアント）のランで「サーバーで試合が始まった」を見る（監査 β CC だけ 破-1・2026-11-24）。UE なし・数秒。

  py -3 -X utf8 tools/net/xgear_forma_check.py <net_run の --out の dir>

🔴 なぜ要るか: 形 A のゲート（gate_p3a.sh forma）の ✅ は net_run の rc = 「2 本が生きて繋がった」だけだった。
   専用サーバーが CC のタイトルへ入って試合が始まらなくても rc は 0 = ✅ になった（docs/56 の類型 D = 空振りの合格・gate_forma_repro_front5 で再現）。
行（全部 ✅ で rc 0）:
  1. サーバーのログに [CC-RULE] 試合を始める が 1 行以上
  2. サーバーのログに「[CC] 起動 → CC のタイトル」が 0 行（専用サーバーは画面の段へ入らない）
  3. サーバーのログに [CC-BOT]（bot が動いた）と [CC-HIT]（弾が当たった）が 1 行以上ずつ（試合の規則が動いた証人。前のよいラン forma_p5t = 52 行・98 行）
陰性対照 = gate_forma_repro_front5（直す前のビルド）= 1・3 が ❌ になること。
"""
import io
import os
import re
import sys


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    d = sys.argv[1]
    p = os.path.join(d, "server.log")
    if not os.path.exists(p):
        print("[FORMA-CHECK] ❌ サーバーのログが無い: %s" % p)
        return 1
    L = io.open(p, encoding="utf-8", errors="replace").read().splitlines()
    ns = sum(1 for l in L if "[CC-RULE] 試合を始める" in l)
    nt = sum(1 for l in L if "[CC] 起動 → CC のタイトル" in l)
    nb = sum(1 for l in L if "[CC-BOT]" in l)
    nh = sum(1 for l in L if "[CC-HIT]" in l)
    R = [(ns >= 1, "サーバーで試合が始まった（[CC-RULE] 試合を始める）", "%d 行" % ns),
         (nt == 0, "専用サーバーは CC のタイトルへ入らない", "%d 行" % nt),
         (nb >= 1 and nh >= 1, "試合の規則が動いた（[CC-BOT] = bot が動いた・[CC-HIT] = 弾が当たった）", "%d 行・%d 行" % (nb, nh))]
    for ok, name, got in R:
        print("  %s %s ｜ %s" % ("✅" if ok else "❌", name, got))
    ng = sum(1 for r in R if not r[0])
    print("[FORMA-CHECK] %s %d / %d 行 ｜ %s" % ("✅" if ng == 0 else "❌", len(R) - ng, len(R), p))
    return 0 if ng == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
