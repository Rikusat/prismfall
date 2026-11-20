#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_bot_same.py — 無人の試合の「同じ結果」（完成フェーズ 段 5・docs/89 §10.1-6・docs/90 K4）。

  2 本のサーバーのログから [CC-DIGEST]（10 秒ごと: 得点・コア・全機の位置 0.01 cm・向き 0.001°・HP 0.01）と [CC-MATCH] 結果 を抜き、文字まで同じかを比べる。
  🔴 比べている物 = エンジンの固定の刻み（-UseFixedTimeStep -FPS=60 -FixedSeed）で回した試合の全部（運動・規則・弾・スキル・bot の頭）。
     歩調（xgear.CCPace）を変えても計算は同じ = 「1 倍と 4 倍」の行だけでは弱い → 同じ種 2 回 = 同じ・陰性対照（種 +1）= 違う を組で出す。

  使い方:
    py -3 -X utf8 tools/net/xgear_bot_same.py <a/server.log> <b/server.log> [--expect-differ] [--label "同じ種 2 回"]
  終了コード 0 = 期待どおり。
"""
import io
import re
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

RE = re.compile(r"(\[CC-DIGEST\].*|\[CC-MATCH\] 結果.*)")
RE_K = re.compile(r"killsA=(\d+) killsB=(\d+)")


def load(p):
    out = []
    for l in io.open(p, encoding="utf-8", errors="replace"):
        m = RE.search(l)
        if m:
            out.append(m.group(1).rstrip())
    return out


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) < 2:
        print(__doc__)
        return 2
    differ = "--expect-differ" in sys.argv
    label = sys.argv[sys.argv.index("--label") + 1] if "--label" in sys.argv else ("陰性対照" if differ else "同じ結果")
    A, B = load(args[0]), load(args[1])
    res = [l for l in A if l.startswith("[CC-MATCH]")]
    kills = sum(int(x) for x in RE_K.search(res[0]).groups()) if res and RE_K.search(res[0]) else -1
    n = min(len(A), len(B))
    first = next((i for i in range(n) if A[i] != B[i]), -1)
    same = (len(A) == len(B)) and first < 0 and len(A) > 0
    wit = len(A) >= 8 and len(res) == 1 and kills > 0   # 証人: 行が在る・結果の行が 1 つ・撃破が起きている（動かない試合の一致は証拠にならない）
    if differ:
        ok = wit and not same
        print("  %s %s: 違う行を名指し ｜ 行 %d / %d・最初の違い = %s 行目 ｜ 証人: 撃破 %d" % (
            "✅" if ok else "❌", label, len(A), len(B), (first + 1) if first >= 0 else ("長さ" if len(A) != len(B) else "無し"), kills))
        if first >= 0:
            print("     a: %s\n     b: %s" % (A[first][:150], B[first][:150]))
    else:
        ok = wit and same
        print("  %s %s: 10 秒ごとの行と結果が文字まで同じ ｜ 行 %d / %d・違い %s ｜ 証人: 結果の行 %d・撃破 %d" % (
            "✅" if ok else "❌", label, len(A), len(B), "無し" if first < 0 and len(A) == len(B) else ("%d 行目" % (first + 1) if first >= 0 else "長さ"), len(res), kills))
        if first >= 0:
            print("     a: %s\n     b: %s" % (A[first][:200], B[first][:200]))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
