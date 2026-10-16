#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_gear_check.py — 🔴 機体の **profile 値 ↔ 実効値** の一致ゲート（v109）。

🔴 由来（docs/56 §3-P）: **設定値が実挙動に効いていることは、設定値を読んでも分からない。**
   v107/v108 では profile の 3 軸（1〜5）を出すログしか無く、
   「速度 1 の SIEGE が本当に最鈍か」を**一度も測れなかった**。

本ツールは `[GEARMETER]` 行（`ApplyProfile` が出す**実際のゲーム量**）を集め、
**profile の順位と実効値の順位が一致するか**を確かめる。

🔴 設計:
  - **分母を併記**（何機測れたか）。8 機そろわなければ ✅ を出さない（C-44 の作法）。
  - **絶対値ではなく順位**で見る（軸の係数が変わっても成立する）。
  - 一致しない機体は**名指し**する。

使い方:
    py -3 tools/xgear_gear_check.py <ログ> [<ログ> ...]
"""
import io
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

LINE = re.compile(
    r"\[GEARMETER\] (\S+) profile\(速(\d) 網(\d) 射(\d)\) → 実効: "
    r"\*\*VMax ([\d\.]+) m/s\*\* / \*\*射程 ×([\d\.]+)\*\* / \*\*ネットLv上限 (\d)\*\* / 合計 (\d+)")

# 🔴 v115: **ここも決め打ちだった**（9 機目を足したら「分母 9/8 機」と出た）。
#   検査自身が機体数を持つと、機体が増えるたびに**検査の方が古くなる**。
#   registry（data/gear_profiles.txt）が唯一の真実 = 製品と同じ出どころから数える。
def _registry_n():
    import os as _os
    rp = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..",
                       "data", "gear_profiles.txt")
    try:
        with io.open(rp, encoding="utf-8") as f:
            return sum(1 for ln in f
                       if ln.strip() and not ln.lstrip().startswith("#") and "|" in ln)
    except OSError:
        return 0


WANT_N = _registry_n()   # 🔴 全機そろって初めて順位を言える（registry の数）


def rank_ok(rows, axis_i, eff_i, name):
    """profile 軸の大小と実効値の大小が**矛盾しない**か（同値は同値 or どちらでもよい）。"""
    bad = []
    for a in rows:
        for b in rows:
            if a[0] == b[0]:
                continue
            if a[axis_i] > b[axis_i] and a[eff_i] < b[eff_i] - 1e-6:
                bad.append("%s(軸%d/実効%.3f) < %s(軸%d/実効%.3f)"
                           % (a[0], a[axis_i], a[eff_i], b[0], b[axis_i], b[eff_i]))
    return (not bad), bad


def main():
    files = sys.argv[1:]
    if not files:
        print("[GEAR-CHK] ログを渡すこと")
        return 2
    seen = {}
    for f in files:
        T = io.open(f, encoding="utf-8", errors="replace").read()
        for m in LINE.finditer(T):
            seen[m.group(1)] = (m.group(1), int(m.group(2)), int(m.group(3)), int(m.group(4)),
                                float(m.group(5)), float(m.group(6)), int(m.group(7)),
                                int(m.group(8)))
    rows = sorted(seen.values(), key=lambda r: -r[1])

    print("=" * 96)
    print("[GEAR-CHK] 機体の profile ↔ 実効値  / 🔴 **分母 = 測れた %d 機 / 設計 %d 機**"
          % (len(rows), WANT_N))
    print("=" * 96)
    print("  %-10s %-14s %-12s %-10s %-10s %s"
          % ("機体", "profile(速網射)", "実効VMax", "実効射程", "網Lv上限", "合計"))
    for r in rows:
        print("  %-10s 速%d 網%d 射%d      %6.2f m/s    ×%.3f      %d          %d"
              % (r[0], r[1], r[2], r[3], r[4], r[5], r[6], r[7]))
    print("-" * 96)

    checks = []
    if len(rows) < WANT_N:
        print("  ⚠ **判定不能** — %d 機しか測れていない（設計 %d 機）。"
              "`xgear.ProfileNow N` で全機を通してから判定する（C-44）" % (len(rows), WANT_N))
        print("=" * 96)
        return 2

    ok, bad = rank_ok(rows, 1, 4, "速度")
    checks.append(("速度の順位（軸 ↔ 実効VMax）", ok,
                   "最速 %s %.2f / 最鈍 %s %.2f" % (rows[0][0], rows[0][4], rows[-1][0], rows[-1][4])
                   if ok else "🔴 逆転 " + " / ".join(bad[:2])))
    ok2, bad2 = rank_ok(rows, 3, 5, "射程")
    checks.append(("射程の順位（軸 ↔ 実効×）", ok2,
                   "×%.3f〜×%.3f" % (min(r[5] for r in rows), max(r[5] for r in rows))
                   if ok2 else "🔴 逆転 " + " / ".join(bad2[:2])))
    ok3, bad3 = rank_ok(rows, 2, 6, "網")
    checks.append(("網の順位（軸 ↔ ネットLv上限）", ok3,
                   "上限 %d〜%d" % (min(r[6] for r in rows), max(r[6] for r in rows))
                   if ok3 else "🔴 逆転 " + " / ".join(bad3[:2])))
    sums = set(r[7] for r in rows)
    checks.append(("合計が全機そろう（R-2）", len(sums) == 1,
                   "合計 = %s" % sorted(sums)))

    n_ok = sum(1 for _, o, _ in checks if o)
    for name, o, detail in checks:
        print("  [%s] %-28s %s" % ("PASS" if o else "FAIL", name, detail))
    print("-" * 96)
    print("[GEAR-CHK] %s (%d/%d) ｜ 分母 %d/%d 機"
          % ("✅ ALL PASS" if n_ok == len(checks) else "🔴 %d 件 FAIL" % (len(checks) - n_ok),
             n_ok, len(checks), len(rows), WANT_N))
    print("=" * 96)
    return 0 if n_ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
