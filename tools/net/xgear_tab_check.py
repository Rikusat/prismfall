#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_tab_check.py — 試合中の Tab の得点表（docs/78 §5k-3）= 敵の行は撃破・アシスト・被撃破だけ → 影分身を見分けさせない。
   計器 [CC-DECOY-TAB] = 敵の手元に届く行（GameState::TabRows）だけを使って分身を見分けようとする者:
     名札の同じ機体が 2 以上で、コアの内部がちょうど 1 の回り = 機会。その回りに敵に届く制圧の秒が増えたら「見分けた」。
   🔴 欄の比べ（[CC-DECOY-REP] 送る直前）では見えない漏れ（人ごとの数と機体の位置の組み合わせ）= この行が要る。
   回し方（台本 21 = 本物だけがコアの内部・分身は外）:
     SHOTS="2" bash tools/look/cc_final/run_meas.sh tab21_def 22 "xgear.CCMatch 1, xgear.CCRuleTest 21, xgear.CCPreSec 4"
     SHOTS="2" bash tools/look/cc_final/run_meas.sh tab21_neg 22 "xgear.CCMatch 1, xgear.CCRuleTest 21, xgear.CCPreSec 4, xgear.CCTabAll 1"   ← 陰性対照（全部配る版）
     py -3 -X utf8 tools/net/xgear_tab_check.py C:/xgear_tools/meas/tab21_def.log --neg C:/xgear_tools/meas/tab21_neg.log"""
import io
import re
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

RE_T = re.compile(r"\[CC-DECOY-TAB\] (.+?): 敵に見える得点表で分身を見分けた回数 (\d+)（本物を当てた (\d+)）・機会（.*?）(\d+) 回り（名札の同じ機体が 2 以上 (\d+) 回り")
RE_TAB = re.compile(r"\[CC-TAB\] 得点表 = 全員の行 (\d+)（人ごと・分身の行なし）・敵に配る欄 = (\S+)")
RE_DEC = re.compile(r"分身が居る間の全員の行 (-?\d+)〜(-?\d+)（分身 最大 (\d+) 体）")
RE_REP = re.compile(r"\[CC-DECOY-REP\] 送る直前（毎回り）.*?: 比べた回数 (\d+)・名札の欄の違い = (\S+)")


def read(path):
    L = io.open(path, encoding="utf-8", errors="replace").read().splitlines()
    t = [RE_T.search(l) for l in L]
    t = [m for m in t if m]
    tab = [RE_TAB.search(l) for l in L]
    tab = [m for m in tab if m]
    rp = [RE_REP.search(l) for l in L]
    rp = [m for m in rp if m]
    last = t[-1] if t else None
    dc = [RE_DEC.search(l) for l in L]
    dc = [m for m in dc if m]
    return {"hit": int(last.group(2)) if last else -1, "real": int(last.group(3)) if last else -1, "opp": int(last.group(4)) if last else -1,
            "rows": int(tab[-1].group(1)) if tab else -1, "cols": tab[-1].group(2) if tab else "未測定",
            "rep_n": int(rp[-1].group(1)) if rp else -1, "rep_diff": rp[-1].group(2) if rp else "未測定",
            "dec_rows": (int(dc[-1].group(1)), int(dc[-1].group(2))) if dc else (-1, -1), "dec_n": int(dc[-1].group(3)) if dc else 0}


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    d = read(sys.argv[1])
    R = [
        (d["dec_n"] >= 1 and d["dec_rows"] == (8, 8), "得点表の全員の行 = 8（分身が居る間に数えた = 分身の行なし・監査 段 6 b C-3）", "%s（分身 最大 %d 体）" % (d["dec_rows"], d["dec_n"])),
        (d["cols"].startswith("撃破・アシスト・被撃破"), "敵に配る欄 = 撃破・アシスト・被撃破だけ", d["cols"]),
        (d["opp"] >= 60, "証人: 見分ける機会（名札の同じ機体が 2 以上・コアの内部がちょうど 1）≥ 60 回り = 場面が在った", "%d 回り" % d["opp"]),
        (d["hit"] == 0, "敵に見える得点表で分身を見分けた回数 = 0（🔴 構造上の 0 = 経路が在る事は下の陰性対照で示す）", "%d" % d["hit"]),
        (d["rep_n"] >= 60 and d["rep_diff"] == "—", "欄の比べ（送る直前・毎回り）の違い = 0（B-1 の直しのまま）", "%d 回・%s" % (d["rep_n"], d["rep_diff"])),
    ]
    if "--neg" in sys.argv:
        n = read(sys.argv[sys.argv.index("--neg") + 1])
        R += [
            (n["cols"].startswith("全部"), "陰性対照: 敵に配る欄 = 全部（xgear.CCTabAll 1）", n["cols"]),
            (n["hit"] >= 1 and n["real"] == n["hit"], "陰性対照: 全部配る版では見分けられる（見分けた ≥ 1・すべて本物）", "%d（本物 %d）・機会 %d" % (n["hit"], n["real"], n["opp"])),
            (n["rep_diff"] == "—", "陰性対照: 欄の比べでは見えない（= この行が要る）", "%d 回・%s" % (n["rep_n"], n["rep_diff"])),
        ]
    for ok, name, got in R:
        print("  %s %s ｜ %s" % ("✅" if ok else "❌", name, got))
    ng = sum(1 for r in R if not r[0])
    print("[TAB-CHECK] %s %d / %d 行" % ("✅" if ng == 0 else "❌", len(R) - ng, len(R)))
    return 0 if ng == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
