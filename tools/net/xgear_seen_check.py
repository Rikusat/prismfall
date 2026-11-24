# -*- coding: utf-8 -*-
"""xgear_seen_check.py — 形 A で「見られている（U45）」の印のビットが持ち主へ届くかを見る（Ric 2026-11-24 §5t の判定 ④・監査 β CC だけ 判-1）。UE なし・数秒。

  py -3 -X utf8 tools/net/xgear_seen_check.py <net_run の --out の dir> --expect 0|1

  ラン = gate_p3a.sh の seen（既定 xgear.CCSeenBits 2 = ドローンだけ）/ seen_pos（サーバーに xgear.CCSeenBits 1 = 前の既定 = 陽性対照）。
  どちらもサーバーに xgear.CCRuleTest 9（6 秒ごとに両チームの器へ相手の全機の印を 3 秒）。
  行:
    1. サーバーが印を付けた（[CC-SKILL] 台本 9: 両チームの器に印を付けた）が 1 行以上 = 試しが起きた証人（0 なら何も測っていない = ❌）
    2. --expect 0: 持ち主のクライアントの「見られている」に印のビット（1 = 印）が 0 行（漏れ 0）
       --expect 1: 持ち主のクライアントの「見られている」に印のビットが 1 行以上（計器が印を見られる = 陽性対照）
  「見られている N」の N = ビット（1 = 印・2 = ドローン）。印のビットが立っている = N & 1。
"""
import io
import os
import re
import sys


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) < 4 or sys.argv[2] != "--expect":
        print(__doc__)
        return 2
    d, want = sys.argv[1], int(sys.argv[3])
    S = io.open(os.path.join(d, "server.log"), encoding="utf-8", errors="replace").read().splitlines() if os.path.exists(os.path.join(d, "server.log")) else []
    C = io.open(os.path.join(d, "client.log"), encoding="utf-8", errors="replace").read().splitlines() if os.path.exists(os.path.join(d, "client.log")) else []
    nm = sum(1 for l in S if "台本 9: 両チームの器に印を付けた" in l)
    vals = [int(m.group(1)) for m in (re.search(r"見られている (\d+)（", l) for l in C) if m]
    n1 = sum(1 for v in vals if v & 1)
    n2 = sum(1 for v in vals if v & 2)
    R = [(nm >= 1, "サーバーが印を付けた（台本 9）", "%d 回" % nm)]
    if want == 0:
        R.append((n1 == 0, "持ち主に印のビット（1）が届かない（既定 xgear.CCSeenBits 2 = ドローンだけ）", "印 %d 行・ドローン %d 行（見られているの行 %d）" % (n1, n2, len(vals))))
    else:
        R.append((n1 >= 1, "陽性対照: xgear.CCSeenBits 1 で持ち主に印のビット（1）が届く", "印 %d 行・ドローン %d 行（見られているの行 %d）" % (n1, n2, len(vals))))
    for ok, name, got in R:
        print("  %s %s ｜ %s" % ("✅" if ok else "❌", name, got))
    ng = sum(1 for r in R if not r[0])
    print("[SEEN-CHECK] %s %d / %d 行 ｜ %s" % ("✅" if ng == 0 else "❌", len(R) - ng, len(R), d))
    return 0 if ng == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
