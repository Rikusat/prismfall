#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_skill_check27.py — スキルの台本 27（xgear.CCRuleTest 27 = docs/78 §5z-4 ③）の [CC-SKILL] の行を、決まりと比べる。

  決まり（Ric 2026-11-28）: 姿を消したジャマーが E（ジャミングパルス）を使うと、右クリックの透明が解ける。
    ・ミラージュ（F）の透明は解けない / E そのものは今までどおり効く（敵は封印）/ 解けた後は離して押し直すまで入らない（待ちの 3 秒は付かない）
  回し方:
    既定（ビット 32 入）: SHOTS="2" bash tools/look/cc_final/run_meas.sh y_s27_on 30 "xgear.CCMatch 1, xgear.CCRi 0, xgear.CCTune 0, xgear.CC5t 47, xgear.CCRuleTest 27, xgear.CCPreSec 4"
    陰性対照（ビット 32 切）: … y_s27_off 30 "xgear.CCMatch 1, xgear.CCRi 0, xgear.CCTune 0, xgear.CCRuleTest 27, xgear.CCPreSec 4, xgear.CC5t 15"
    py -3 -X utf8 tools/net/xgear_skill_check27.py C:/xgear_tools/meas/y_s27_on.log
    py -3 -X utf8 tools/net/xgear_skill_check27.py C:/xgear_tools/meas/y_s27_off.log --off
  終了コード 0 = 全部の行が決まりどおり。行が 1 つでも読めなければ ❌（「未測定」を通さない）。
  --selftest = 陰性対照: 既定のログを --off の決まりで読むと落ちる・切のログを既定の決まりで読むと落ちる（2 本のログが要る）。
   🔴 xgear.CCRi 0, xgear.CCTune 0, xgear.CC5t 47 = この道具の線が書かれた時の技の形（今の既定 = xgear.CCRi 63・xgear.CCTune 255・xgear.CC5t 175 で回すと数が違う）。2026-12-28 に最後のビルド s5c_a2 で空回し = 37 / 37 行（RI1 段 5c C-5）
"""
import io
import re
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

MARK = re.compile(r"\[CC-SKILL\] t=([-0-9.]+) 台本 27 段 (\d+): (.*?) ｜ 規則のビット (\d+)・J の全員に見える透明の欄 (\d)・右クリックの透明 (\d)・ミラージュの透明 (\d)・E で解けた (\d+)・撃って解けた (\d+)・被弾で解けた (\d+)"
                  r"・封印した (\d+)・E1 の状態 (\d+)・J の EN ([-0-9.]+)・E の再使用まで ([-0-9.]+)・J と E1 の距離 ([-0-9.]+) m")
ALT = re.compile(r"\[CC-ALT\] t=([-0-9.]+) (\S+) (.*)")


def parse(path):
    marks, alts = {}, []
    for ln in io.open(path, encoding="utf-8", errors="replace"):
        m = MARK.search(ln)
        if m:
            g = m.groups()
            marks[int(g[1])] = dict(t=float(g[0]), what=g[2], bits=int(g[3]), seen=int(g[4]), cloak=int(g[5]), mirage=int(g[6]), brk_e=int(g[7]), brk_fire=int(g[8]), brk_hit=int(g[9]),
                                    sil=int(g[10]), e1=int(g[11]), en=float(g[12]), cd=float(g[13]), dist=float(g[14]))
            continue
        a = ALT.search(ln)
        if a:
            alts.append((float(a.group(1)), a.group(2), a.group(3).strip()))
    return marks, alts


def rows(marks, alts, on):
    R = []

    def add(name, step, key, want):
        got = marks.get(step, {}).get(key)
        R.append((got is not None and got == want, name, "未測定" if got is None else str(got), str(want)))

    def add_n(name, got, want_ok, want_txt):
        R.append((got is not None and want_ok(got), name, "未測定" if got is None else str(got), want_txt))

    b = marks.get(0, {}).get("bits")
    add_n("規則のビット 32（%s）" % ("入" if on else "切"), None if b is None else (b & 32), (lambda v: v == 32) if on else (lambda v: v == 0), "32" if on else "0")
    add_n("J と E1 の距離（パルスの 16 m の内）", marks.get(0, {}).get("dist"), lambda v: 8.0 <= v <= 15.5, "8〜15.5 m")
    # 1. 透明が入る（陽性の土台 = これが無いと「解けた」を測れていない）
    add("段 1: 右クリックで透明が入る（全員に見える欄）", 1, "seen", 1)
    add("段 1: 右クリックの透明", 1, "cloak", 1)
    add("段 1: まだ E では解けていない", 1, "brk_e", 0)
    # 2. 透明の間に E
    add("段 2: 透明の間に E → 全員に見える欄（%s）" % ("下りる" if on else "立ったまま = 前の決まり"), 2, "seen", 0 if on else 1)
    add("段 2: 右クリックの透明", 2, "cloak", 0 if on else 1)
    add("段 2: E で解けた数", 2, "brk_e", 1 if on else 0)
    add("段 2: E は効いた（封印した数 = 1）", 2, "sil", 1)
    add_n("段 2: E1 の状態に封印（ビット 4）", marks.get(2, {}).get("e1"), lambda v: (v & 4) == 4, "ビット 4")
    add("段 2: 撃って解けた（混ざっていない）", 2, "brk_fire", 0)
    add("段 2: 被弾で解けた（混ざっていない）", 2, "brk_hit", 0)
    # 3. 押したまま = 入らない
    add("段 3: 押したまま 1.8 秒 → 透明（%s）" % ("入らない" if on else "入ったまま"), 3, "seen", 0 if on else 1)
    # 4. 離して押し直す = 入る
    add("段 4: 離して押し直す → 透明が入る（待ちの 3 秒なし）", 4, "seen", 1)
    add("段 4: 右クリックの透明", 4, "cloak", 1)
    # 5. 再使用の待ちの E（出ない）では解けない
    add("段 5: 透明の間に再使用の待ちの E → 透明は入ったまま（出ない E では解けない）", 5, "seen", 1)
    add("段 5: 右クリックの透明", 5, "cloak", 1)
    add("段 5: E で解けた数は増えない", 5, "brk_e", 1 if on else 0)
    add("段 5: 封印した数は増えない（E は出ていない）", 5, "sil", 1)
    add_n("段 5: E は再使用の待ちの中だった", marks.get(5, {}).get("cd"), lambda v: v > 1.0, "> 1 秒")
    # 7〜8. ミラージュの透明は解けない
    add("段 7: F → ミラージュの透明", 7, "mirage", 1)
    add("段 7: 全員に見える欄", 7, "seen", 1)
    add("段 7: 右クリックの透明は切（ミラージュだけ）", 7, "cloak", 0)
    add("段 8: ミラージュの透明の間に E → 欄は立ったまま", 8, "seen", 1)
    add("段 8: E は効いた（封印した数 = 2）", 8, "sil", 2)
    add("段 8: E で解けた数は増えない", 8, "brk_e", 1 if on else 0)
    # 8〜9. 両方の透明
    add("段 9: ミラージュの間に右クリックも入る", 9, "cloak", 1)
    add("段 10: 両方の間に E → 右クリックの透明（%s）" % ("解ける" if on else "残る"), 10, "cloak", 0 if on else 1)
    add("段 10: 全員に見える欄はミラージュの間 立ったまま", 10, "seen", 1)
    add("段 10: E で解けた数", 10, "brk_e", 2 if on else 0)
    add("段 10: 封印した数 = 3", 10, "sil", 3)
    # 10. ミラージュが切れた
    add("段 11: ミラージュが切れた → 欄が下りる", 11, "seen", 0)
    add("段 11: ミラージュの透明", 11, "mirage", 0)
    # 記録の行（証人）
    n_cut = sum(1 for _, _, b2 in alts if b2.startswith("透明 切（E を使った）"))
    n_keep = sum(1 for _, _, b2 in alts if "透明のまま E を使った" in b2)
    n_mir = sum(1 for _, _, b2 in alts if "ミラージュの透明の間に E を使った" in b2)
    add_n("記録の行「透明 切（E を使った）」", n_cut, (lambda v: v == 2) if on else (lambda v: v == 0), "2" if on else "0")
    add_n("記録の行「透明のまま E を使った（ビット 32 が切）」", n_keep, (lambda v: v == 0) if on else (lambda v: v == 2), "0" if on else "2")
    add_n("記録の行「ミラージュの透明の間に E を使った（解けない）」", n_mir, lambda v: v == 1, "1")
    add_n("台本の終わりの段まで来た（段 12）", 1 if 12 in marks else None, lambda v: v == 1, "1")
    return R


def show(R, title):
    ok = sum(1 for r in R if r[0])
    print("== %s: %d / %d ==" % (title, ok, len(R)))
    for r in R:
        print("  %s %s ｜ 測った %s ｜ 決まり %s" % ("✅" if r[0] else "❌", r[1], r[2], r[3]))
    return ok == len(R)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if "--selftest" in sys.argv:
        if len(args) < 2:
            print("--selftest <既定のログ> <切のログ>")
            return 2
        mo, ao = parse(args[0])
        mf, af = parse(args[1])
        a = show(rows(mo, ao, True), "既定のログ × 既定の決まり（通る）")
        b = show(rows(mf, af, False), "切のログ × 切の決まり（通る）")
        c = not show(rows(mo, ao, False), "陰性対照: 既定のログ × 切の決まり（落ちる）")
        d = not show(rows(mf, af, True), "陰性対照: 切のログ × 既定の決まり（落ちる）")
        e = not show(rows({}, [], True), "陰性対照: 空のログ（落ちる）")
        print("selftest: %s" % ("✅" if (a and b and c and d and e) else "❌"))
        return 0 if (a and b and c and d and e) else 1
    if not args:
        print(__doc__)
        return 2
    on = "--off" not in sys.argv
    marks, alts = parse(args[0])
    return 0 if show(rows(marks, alts, on), "台本 27（%s）" % ("既定 = ビット 32 入" if on else "陰性対照 = ビット 32 切")) else 1


if __name__ == "__main__":
    sys.exit(main())
