#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""規則の台本（xgear.CCRuleTest N）のまとめの行を読む = 「まとめが出ないまま止まった」を ✅ と読まない

  使い方: py -3 -X utf8 tools/net/xgear_ritest_check.py <ue.log> <台本の番号> <✅ の数> [--selftest]
  🔴 になる時: まとめの行が 0（途中の段で止まった・口が違う）/ ❌ が 1 以上 / ✅ a / b の a ≠ b / b ≠ 渡した数
  由来: 網の監査 RI1 段 4 の 2 巡目 気づき 12（台本 80 の段 23・25 は「生きている」を待つ = 復帰しなければまとめの行が出ないまま止まる）
"""
import io
import re
import sys

PAT = r"\[CC-RITEST\] t=([\d.]+) 台本 %d まとめ（(.*?)）: \S+ ✅ (\d+) / (\d+) ｜ ❌ (\d+)"


def check(text, num, want):
    rows = [(float(m.group(1)), m.group(2), int(m.group(3)), int(m.group(4)), int(m.group(5))) for m in re.finditer(PAT % num, text)]
    bad = []
    if not rows:
        last = [ln[ln.index("[CC-RITEST]"):][:110] for ln in text.splitlines() if "[CC-RITEST]" in ln][-1:]
        bad.append("まとめの行が 0（台本が終わりまで行っていない）｜ 最後の [CC-RITEST] の行 = %s" % (last[0] if last else "無し = 台本が始まっていない"))
    for t, head, ok, n, ng in rows:
        if ng != 0 or ok != n or n != want:
            bad.append("t=%.2f（%s）: ✅ %d / %d・❌ %d（渡した数 %d）" % (t, head, ok, n, ng, want))
    return rows, bad


def main():
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    if len(a) != 3:
        print(__doc__)
        return 2
    text = io.open(a[0], encoding="utf-8", errors="replace").read()
    num, want = int(a[1]), int(a[2])
    rows, bad = check(text, num, want)
    if "--selftest" in sys.argv:
        if bad:
            print("[RITEST-CHECK] 🔴 自己試験の元の記録が ✅ でない = 陰性対照にならない")
            return 1
        cases = [("まとめの行を抜く", re.sub(r"[^\n]*台本 %d まとめ[^\n]*\n" % num, "", text)),
                 ("❌ を 1 に", re.sub(r"(台本 %d まとめ[^\n]*?｜ ❌ )0" % num, r"\g<1>1", text, count=1)),
                 ("✅ の数を 1 減らす", re.sub(r"(台本 %d まとめ[^\n]*?✅ )(\d+)( / )" % num, lambda m: "%s%d%s" % (m.group(1), int(m.group(2)) - 1, m.group(3)), text, count=1)),
                 ("渡す数を 1 増やす", None)]
        hit = 0
        for nm, t2 in cases:
            if t2 == text:
                print("  🔴 %s: 写しが元と同じ" % nm)
                continue
            _, b2 = check(text if t2 is None else t2, num, want + (1 if t2 is None else 0))
            hit += 1 if b2 else 0
            print("  %s 陰性対照（%s）%s" % ("✅" if b2 else "🔴", nm, "" if not b2 else ": " + b2[0][:90]))
        print("[RITEST-CHECK] 自己試験 %d / %d" % (hit, len(cases)))
        return 0 if hit == len(cases) else 1
    for t, head, ok, n, ng in rows:
        print("  t=%.2f 台本 %d（%s）: ✅ %d / %d・❌ %d" % (t, num, head, ok, n, ng))
    for b in bad:
        print("  🔴 %s" % b)
    print("[RITEST-CHECK] %s 台本 %d = まとめ %d 行・渡した数 %d" % ("🔴" if bad else "✅", num, len(rows), want))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
