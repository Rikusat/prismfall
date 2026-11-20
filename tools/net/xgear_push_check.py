#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_push_check.py — 台本 19（xgear.CCRuleTest 19・監査 段 4 波 4 B-2）: 押し合いの相手の一覧に、接している機体が全部入っているかを数える。
   台本 = 3 秒ごとに、人でない機体の全部 + 分身 3 体を周回の道の上に 1.5 m 刻みで 1 列に並べ、置いた次の回りから 3 回、
          「接している組（船体の半径の和より近い）のうち、押し合いの相手の一覧に入っていない組」をサーバーが数える。
   回し方: SHOTS="2" bash tools/look/cc_final/run_meas.sh s19 22 "xgear.CCMatch 1, xgear.CCRuleTest 19, xgear.CCPreSec 4"
           py -3 -X utf8 tools/net/xgear_push_check.py C:/xgear_tools/meas/s19.log
   陰性対照（エンジンの中）= 直す前のビルド（前 = アクタの並びの先頭から 8 機）のログ C:/xgear_tools/meas/pre_s19.log は「一覧に無い組」> 0（--expect-off）。"""
import io
import re
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

RE_PUT = re.compile(r"\[CC-SKILL\] t=([-0-9.]+) 台本 19: (\d+) 機を 1\.5 m 刻みで 1 列に並べた（分身 (\d+)）")
RE_PULSE = re.compile(r"\[CC-SKILL\] t=([-0-9.]+) 台本 19: パルスの後 = 封印の旗が立った 本物 (\d+) / (\d+) 機・分身 (\d+) / (\d+) 体")   # 監査 波 4 B-1 (e)
RE_CHK = re.compile(r"\[CC-SKILL\] t=([-0-9.]+) 台本 19: 接している組 (\d+)・押し合いの相手の一覧に無い組 (\d+)・一覧が 8 で埋まった機体 (\d+) ｜ 押し合う機体 (\d+)")


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    puts, chks, pulses = [], [], []
    for ln in io.open(sys.argv[1], encoding="utf-8", errors="replace"):
        m = RE_PUT.search(ln)
        if m:
            puts.append((float(m.group(1)), int(m.group(2)), int(m.group(3))))
            continue
        m = RE_PULSE.search(ln)
        if m:
            pulses.append(tuple(int(x) for x in m.groups()[1:]))
            continue
        m = RE_CHK.search(ln)
        if m:
            chks.append(dict(t=float(m.group(1)), nc=int(m.group(2)), miss=int(m.group(3)), full=int(m.group(4)), n=int(m.group(5))))
    miss = sum(c["miss"] for c in chks)
    print("[PUSH-CHECK] %s ｜ 並べた %d 回・数えた %d 回 ｜ 接している組の合計 %d・一覧に無い組の合計 %d" % (sys.argv[1], len(puts), len(chks), sum(c["nc"] for c in chks), miss))
    if "--expect-pulse-off" in sys.argv:
        # 🔴 監査 波 4 B-1 (e) の陰性対照（xgear.CCDecoyTell 2 = パルスが分身を飛ばす前の作り）: 分身の旗の行だけが落ち、本物の旗の行（陽性対照）は通るはず
        dec_bad = bool(pulses) and any(p[2] < p[3] for p in pulses)
        real_ok = bool(pulses) and all(p[1] >= 1 and p[0] == p[1] for p in pulses)
        print("[PUSH-CHECK] 陰性対照（パルスが分身を飛ばす）%s 分身 %s・本物 %s" % ("✅ 名指しした" if (dec_bad and real_ok) else "🔴 見逃した",
              ["%d / %d" % (p[2], p[3]) for p in pulses], ["%d / %d" % (p[0], p[1]) for p in pulses]))
        return 0 if (dec_bad and real_ok) else 1
    if "--expect-off" in sys.argv:
        ok = miss > 0
        print("[PUSH-CHECK] 陰性対照（直す前のビルド）%s 一覧に無い組 %d" % ("✅ 名指しした" if ok else "🔴 見逃した", miss))
        return 0 if ok else 1
    R = [
        (len(puts) >= 3 and all(p[2] >= 3 for p in puts), "並べた回数 ≥ 3・毎回 分身 3 体（機体は 9 機を越える = 前の作りが溢れた形）", "%d 回・分身 %s" % (len(puts), sorted(set(p[2] for p in puts)))),
        (len(chks) >= 6, "数えた回数 ≥ 6", "%d" % len(chks)),
        (bool(chks) and min(c["nc"] for c in chks) >= 10, "接している組が毎回 10 以上（= 試しが効いている証人）", "最小 %d" % (min(c["nc"] for c in chks) if chks else -1)),
        (bool(chks) and min(c["n"] for c in chks) >= 10, "押し合う機体が毎回 10 以上", "最小 %d" % (min(c["n"] for c in chks) if chks else -1)),
        (bool(chks) and miss == 0, "接しているのに押し合いの相手の一覧に無い組 = 0", "%d" % miss),
        (bool(pulses) and all(p[3] >= 1 and p[2] == p[3] for p in pulses), "パルスの後 = J の敵の分身（16 m の内）の全部に封印の旗 4（監査 波 4 B-1 (e)）", "%s" % ["分身 %d / %d" % (p[2], p[3]) for p in pulses]),
        (bool(pulses) and all(p[1] >= 1 and p[0] == p[1] for p in pulses), "パルスの後 = J の敵の本物（16 m の内）の全部に封印の旗 4（陽性対照）", "%s" % ["本物 %d / %d" % (p[0], p[1]) for p in pulses]),
    ]
    for ok, name, got in R:
        print("  %s %s ｜ 実測 %s" % ("✅" if ok else "❌", name, got))
    ng = sum(1 for r in R if not r[0])
    print("[PUSH-CHECK] %s %d / %d 行" % ("✅" if ng == 0 else "❌", len(R) - ng, len(R)))
    return 0 if ng == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
