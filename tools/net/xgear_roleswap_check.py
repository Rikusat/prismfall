#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_roleswap_check.py — ロールの乗り換え（A → B → A）= 再使用の時間と回数を持ち越す・奥の手のたまりだけ 0（docs/78 §5l-1・Ric 2026-11-20）。
   台本 xgear.CCRoleSwapTest 1: アサルトが E（アーマーブレイク・再使用 14 秒）→ 倒れる → ジャマー → アサルト → 戻った後の E の残り。
   回し方:
     SHOTS="2" bash tools/look/cc_final/run_meas.sh swap_def 16 "xgear.CCMatch 1, xgear.CCRi 0, xgear.CCPreSec 3, xgear.CCRoleSwapTest 1, xgear.CCHitTest 5, xgear.CCHitTestDmg 5000"
     SHOTS="2" bash tools/look/cc_final/run_meas.sh swap_neg 16 "…上と同じ…, xgear.CCRoleCarry 0"   ← 陰性対照（持ち越さない版）
     py -3 -X utf8 tools/net/xgear_roleswap_check.py C:/xgear_tools/meas/swap_def.log --neg C:/xgear_tools/meas/swap_neg.log
   🔴 xgear.CCRi 0 = この道具の線が書かれた時の技の形（今の既定 = xgear.CCRi 63・xgear.CCTune 255・xgear.CC5t 175 で回すと数が違う）。2026-12-28 に最後のビルド s5c_a2 で空回し = 4 / 4 行（RI1 段 5c C-5）
"""
import io
import re
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

RE = re.compile(r"\[CC-ROLE\] 乗り換えの台本: 戻った後の E の残り (-?[\d.]+) 秒（使った直後 (-?[\d.]+)）・奥の手 (\d+)・倒れている (\d)")


def read(path):
    L = io.open(path, encoding="utf-8", errors="replace").read().splitlines()
    m = [RE.search(l) for l in L]
    m = [x for x in m if x]
    sw = sum(1 for l in L if "乗り換えの台本 A → B: 認めた" in l) + sum(1 for l in L if "乗り換えの台本 B → A: 認めた" in l)
    if not m:
        return None, sw
    x = m[-1]
    return {"r1": float(x.group(1)), "r0": float(x.group(2)), "ult": int(x.group(3)), "dead": int(x.group(4))}, sw


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    d, sw = read(sys.argv[1])
    R = [
        (sw == 2, "乗り換えを 2 回認めた（A → B・B → A・倒れている間）", "%d 回" % sw),
        (d is not None and d["r0"] > 10.0, "使った直後の E の残り > 10 秒（再使用 14 秒）= 場面が在った", "未測定" if d is None else "%.1f 秒" % d["r0"]),
        (d is not None and d["r1"] > 0.5 and abs(d["r1"] - (d["r0"] - 3.2)) < 0.6, "戻った後の E の残り = 使った直後 − 経過 3.2 秒（持ち越した = 満にならない）", "未測定" if d is None else "%.1f 秒（期待 %.1f）" % (d["r1"], d["r0"] - 3.2)),
        (d is not None and d["ult"] == 0, "奥の手のたまり = 0（docs/89 §5【決】）", "未測定" if d is None else "%d" % d["ult"]),
    ]
    if "--neg" in sys.argv:
        n, nsw = read(sys.argv[sys.argv.index("--neg") + 1])
        R.append((n is not None and nsw == 2 and n["r1"] <= 0.05, "陰性対照（xgear.CCRoleCarry 0 = 持ち越さない版）: 戻った後に満に戻った事を名指し", "未測定" if n is None else "残り %.1f 秒" % n["r1"]))
    for ok, name, got in R:
        print("  %s %s ｜ %s" % ("✅" if ok else "❌", name, got))
    ng = sum(1 for r in R if not r[0])
    print("[ROLESWAP-CHECK] %s %d / %d 行" % ("✅" if ng == 0 else "❌", len(R) - ng, len(R)))
    return 0 if ng == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
