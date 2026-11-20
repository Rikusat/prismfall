#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_hitdir_check.py — 被弾の向き（監査 段 6 c C-1）+ 入ってきた人の空いているロール（監査 段 6 c C-2）。
   C-1: 向きはサーバーで当たった時に出し、その向きの 30 m 先の点を配る = 手元の自機が動いても弧が回らない。
     SHOTS="2" bash tools/look/cc_final/run_meas.sh hit_def 14 "xgear.CCMatch 1, xgear.CCPreSec 3, xgear.CCHitTest 5, xgear.CCHitTestNear 1, xgear.CCHitMoveTest 1"
     陰性対照: … , xgear.CCHitSrcOld 1（前の作り = 近い源をそのまま配る）→ hit_neg
   C-2: 形 A（往復 100 ms）でサーバー xgear.CCRole 3（希望 = オペレーター = 味方の bot が持つ）→ 空いているロール・重なり 0 / 陰性対照 xgear.CCJoinNoFree 1 = 重なり 1
     py -3 -X utf8 tools/net/xgear_hitdir_check.py --hit C:/xgear_tools/meas/hit_def.log --hitneg C:/xgear_tools/meas/hit_neg.log --join C:/xgear_tools/t4/role_join_def --joinneg C:/xgear_tools/t4/role_join_neg"""
import io
import os
import re
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

RE_HIT = re.compile(r"\[CC-HIT\] t=[\d.]+ 被弾の向き .*?: 配った向きと撃った機体への方位の差 (\d+)°・配った点まで (\d+) m")
RE_ROT = re.compile(r"\[CC-HUD\] 被弾の向きの弧: 0.9 秒の間に回った角 (\d+)°（自機が動いた ([\d.]+) m・配った点まで (\d+) m）")
RE_JOIN = re.compile(r"\[CC-ROLE\] 入ってきた: .+? = (\S+?)（希望 (\S+?)( は使われていた = 空いているロール)?）｜ 自分のチームのロールの重なり (\d+)")   # 名札は空白を含む（PLAYER 1）


def rd(p):
    return io.open(p, encoding="utf-8", errors="replace").read().splitlines() if p and os.path.exists(p) else []


def arg(n):
    return sys.argv[sys.argv.index(n) + 1] if n in sys.argv else None


def first(rx, lines):
    for l in lines:
        m = rx.search(l)
        if m:
            return m
    return None


def main():
    R = []
    if arg("--hit"):
        L = rd(arg("--hit"))
        h, r = first(RE_HIT, L), first(RE_ROT, L)
        R.append((h is not None and int(h.group(1)) <= 20 and int(h.group(2)) >= 25, "C-1 配った向き = 撃った機体への方位（差 ≤ 20°）・配った点は 30 m 先", "未測定" if h is None else "差 %s°・%s m" % (h.group(1), h.group(2))))
        R.append((r is not None and float(r.group(2)) >= 3.0, "C-1 証人: 当たった後に自機が 3 m 以上動いた", "未測定" if r is None else "%s m" % r.group(2)))
        R.append((r is not None and int(r.group(1)) <= 15, "C-1 手元の弧が 0.9 秒の間に回った角 ≤ 15°（動いてもずれない）", "未測定" if r is None else "%s°" % r.group(1)))
    if arg("--hitneg"):
        r = first(RE_ROT, rd(arg("--hitneg")))
        R.append((r is not None and int(r.group(1)) >= 60, "C-1 陰性対照（xgear.CCHitSrcOld 1 = 近い源）: 弧が大きく回る事を名指し", "未測定" if r is None else "%s°（点まで %s m）" % (r.group(1), r.group(3))))
    if arg("--join"):
        j = first(RE_JOIN, rd(os.path.join(arg("--join"), "server.log")))
        R.append((j is not None and j.group(3) is not None and int(j.group(4)) == 0, "C-2 入ってきた人の希望を bot が使っていた → 空いているロール・重なり 0", "未測定" if j is None else "%s（希望 %s）・重なり %s" % (j.group(1), j.group(2), j.group(4))))
    if arg("--joinneg"):
        j = first(RE_JOIN, rd(os.path.join(arg("--joinneg"), "server.log")))
        R.append((j is not None and int(j.group(4)) >= 1, "C-2 陰性対照（xgear.CCJoinNoFree 1 = 空きを探さない）: 重なりを名指し", "未測定" if j is None else "重なり %s" % j.group(4)))
    if not R:
        print(__doc__)
        return 2
    for ok, name, got in R:
        print("  %s %s ｜ %s" % ("✅" if ok else "❌", name, got))
    ng = sum(1 for x in R if not x[0])
    print("[HITDIR-CHECK] %s %d / %d 行" % ("✅" if ng == 0 else "❌", len(R) - ng, len(R)))
    return 0 if ng == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
