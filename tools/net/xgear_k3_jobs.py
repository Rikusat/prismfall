#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_k3_jobs.py — 役の仕事の数（完成フェーズ 段 7・docs/90 K3「役の仕事の数が 0 でない」・「スキル 15 個が全部 1 試合に 1 回以上」）。

  入力 = 束のサーバーのログの置き場（C:/xgear_tools/s5/batch/<名前>/s*_c*/server.log）と、同じ名前の jsonl（結果の行）。
  試合ごとに数える物（ログの行から。サーバーへは何も渡さない）:
    アサルト     突入の撃破       = 撃破の行の武器が ブレードラッシュ / ゲートインパクト
    ディフェンダー 壁が止めた弾     = [CC-JOBS] の行（無い試合 = 「未測定」。p165 の後のビルドから出る）
    サポート     回復した量       = 結果の行の bot ごとの heal（サポートの機体の和）
    オペレーター   スキャンで見せた = リコンスキャンの行「敵 N 機に S 秒の印」の N × S の和（機体 × 秒）
    ジャマー     分身が受けた弾   = 「影分身が割れた（… ← 撃った機体）」の数（割れた = 弾を受けた）
  スキル: 結果の行の bot ごとの Q / E / F の使用数。その試合に居たロールの 3 つが、そのロールの誰かに 1 回以上使われたか。
  🔴 0 件の扱い（docs/56 D = 空振りの合格を作らない）: 役が居なかった試合は数に入れない。居たのに 0 = その行が「0」。
     ログが無い試合は「ログ無し」と数える（合格にしない）。
  使い方: py -3 -X utf8 tools/net/xgear_k3_jobs.py --name k3_omit [--root C:/xgear_tools/s5/batch]
"""
import argparse
import io
import json
import os
import re
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
ROLE = ["アサルト", "ディフェンダー", "サポート", "オペレーター", "ジャマー"]
JOB = ["突入の撃破", "壁が止めた弾", "回復した量", "スキャンで見せた 機体×秒", "分身が受けた弾"]
RE_DOWN = re.compile(r"\[CC-RULE\] t=[\d.]+ 撃破 \S+?（チーム [AB]）← \S+?（([^）]*)）")
RE_SCAN = re.compile(r"\[CC-SKILL\] t=[\d.]+ リコンスキャン \S+（r [\d.]+ m・敵 (\d+) 機に ([\d.]+) 秒の印）")
RE_POP = re.compile(r"\[CC-SKILL\] t=[\d.]+ 影分身が割れた（")
RE_JOBS = re.compile(r"\[CC-JOBS\] 試合の終わり: 壁が止めた弾 (\d+)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", required=True)
    ap.add_argument("--root", default="C:/xgear_tools/s5/batch")
    a = ap.parse_args()
    jl = os.path.join(REPO, "tools", "look", "cc_final", "s5", a.name + ".jsonl")
    rows = [json.loads(l) for l in io.open(jl, encoding="utf-8") if l.strip()]
    rows = [r for r in rows if not r.get("fail")]
    per = [[] for _ in range(5)]       # 役が居た試合ごとの数
    nolog = 0
    wall_unmeasured = 0
    sk_slots = sk_unused = 0
    unused_list = []
    for r in rows:
        d = os.path.join(a.root, a.name, "s%03d_c%d" % (int(r["seed_arg"]), int(r["comp_arg"])), "server.log")
        present = set(int(b["role"]) for b in r.get("bots", []))
        u = {}
        for b in r.get("bots", []):
            x = u.setdefault(int(b["role"]), [0, 0, 0])
            x[0] += int(b.get("useq", 0))
            x[1] += int(b.get("usee", 0))
            x[2] += int(b.get("usef", 0))
        for ro, x in u.items():
            for j in range(3):
                sk_slots += 1
                if x[j] == 0:
                    sk_unused += 1
                    unused_list.append("種 %s 編成 %s %s の %s" % (r["seed_arg"], r["comp_arg"], ROLE[ro], "QEF"[j]))
        if not os.path.exists(d):
            nolog += 1
            continue
        dive = scan = pop = 0
        wall = None
        for l in io.open(d, encoding="utf-8", errors="replace"):
            m = RE_DOWN.search(l)
            if m and m.group(1) in ("ブレードラッシュ", "ゲートインパクト"):
                dive += 1
                continue
            m = RE_SCAN.search(l)
            if m:
                scan += int(m.group(1)) * float(m.group(2))
                continue
            if RE_POP.search(l):
                pop += 1
                continue
            m = RE_JOBS.search(l)
            if m:
                wall = int(m.group(1))
        heal = sum(float(b.get("heal", 0)) for b in r.get("bots", []) if int(b["role"]) == 2)
        vals = [dive, wall, heal, scan, pop]
        for ro in range(5):
            if ro in present:
                if ro == 1 and wall is None:
                    wall_unmeasured += 1
                    continue
                per[ro].append(vals[ro])
    print("束 %s ｜ 試合 %d（ログ無し %d）" % (a.name, len(rows), nolog))
    ok_all = True
    for ro in range(5):
        v = per[ro]
        if not v:
            print("  %s ｜ %s = 未測定（役が居た試合 0・壁の行の無い試合 %d）" % (ROLE[ro], JOB[ro], wall_unmeasured if ro == 1 else 0))
            ok_all = False
            continue
        z = sum(1 for x in v if x == 0)
        ok_all = ok_all and z == 0
        print("  %s ｜ %s: 役が居た試合 %d・0 だった試合 %d・中央値 %.0f・最小 %.0f・最大 %.0f%s" % (
            ROLE[ro], JOB[ro], len(v), z, sorted(v)[len(v) // 2], min(v), max(v), ("（壁の行の無い試合 %d = 未測定）" % wall_unmeasured) if ro == 1 and wall_unmeasured else ""))
    print("  スキル: 試合 × 居たロール × 3 = %d 枠・使われなかった %d%s" % (sk_slots, sk_unused, ("（%s）" % "・".join(unused_list[:6])) if unused_list else ""))
    print("[K3-JOBS] 役の仕事が 0 の試合 = %s ｜ 使われなかったスキル %d / %d" % ("無し" if ok_all else "有り or 未測定", sk_unused, sk_slots))
    return 0


if __name__ == "__main__":
    sys.exit(main())
