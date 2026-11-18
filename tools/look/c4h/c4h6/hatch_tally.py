# -*- coding: utf-8 -*-
"""C-4H 段 6: 落とし口の入り方（段 17）のランを並べ、ブーストの斜め（boost）と外向きの斜め（out）が口ごとにどうなったかを数える。
  py -3 -X utf8 hatch_tally.py <名前=ログ> ... > 出力
分け方（ログの行の文字から・測る前に決めた）:
  縁へ戻った（降下なし）= ① 口の角を越えて向こうの縁で止まる（Ric 2026-11-18 の受け入れ ①）
  ⚪ 内部の遮蔽の上 = ② 遮蔽の上に乗って床へ降りる（受け入れ ②）
  ⚪ 内部の床の外寄り / 結晶の輪の斜面 / 内部の段差の上 = ③ 口から運ばれて内部の外寄り（結晶の輪の根元・斜面）に着地（段 6 で新しく見た）
  ✅ 内部の床 = 口の下の内部の床に直に着地
  🔴 = 外れ（そのランの決まりで）"""
import io
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
rows = []
for arg in sys.argv[1:]:
    name, path = arg.split("=", 1)
    L = io.open(path, encoding="utf-8", errors="replace").read().splitlines()
    summ = [l.split("[CC-HATCH-RIG] ", 1)[1] for l in L if "[CC-HATCH-RIG] 判定" in l]
    print("== %s ｜ %s" % (name, summ[-1][:90] if summ else "（判定の行が無い）"))
    for l in L:
        m = re.search(r"\[CC-HATCH-RIG\] (✅|🔴) 試し (\d+)/45 (\S+) .*（(boost|out)） ｜ (\S+) ｜ (.*)", l)
        if not m:
            continue
        mark, n, hatch, code, what, rest = m.groups()
        if "縁へ戻った（降下なし）" in rest:
            kind = "① 縁へ戻った"
        elif "⚪ 内部の遮蔽の上" in rest or "（内部の遮蔽の上）" in rest:
            kind = "② 遮蔽の上 → 床"
        elif re.search(r"⚪ (内部の床の外寄り|内部の外寄り|結晶の輪の斜面|内部の段差の上)", rest) or re.search(r"戻った 1（(内部の床の外寄り|内部の外寄り|結晶の輪の斜面|内部の段差の上)", rest):
            kind = "③ 内部の外寄りへ運ばれた → 床"
        elif code == "boost" and re.search(r"🔴 (内部の床の外|落とし口の外から落ちた)", rest):
            kind = "③ 内部の外寄りへ運ばれた（その版の決まりで 🔴）"   # b44 = 前の決まり（保留が無い）・b45 = 帯 3.5m の外（結晶の輪の斜面 4.3m）
        elif "✅ 内部の床（段差から）" in rest:
            kind = "② 遮蔽の上 → 床"
        elif "✅ 内部の床" in rest:
            kind = "内部の床に直に"
        else:
            kind = "（ほか）"
        land = re.search(r"着地の後 ([\d.]+)m 動いた", rest)
        print("  %s 試し %2s %-6s %-5s ｜ %-22s ｜ %s" % (mark, n, hatch, code, kind, (rest[:150] + "…")))
        rows.append((name, code, hatch, kind, mark))
print()
print("== 数（ラン × 口）")
for code in ("boost", "out"):
    kinds = {}
    for name, c, h, k, mk in rows:
        if c == code:
            kinds.setdefault(k, []).append("%s %s%s" % (name, h, "" if mk == "✅" else "🔴"))
    print("  %s:" % code)
    for k, v in sorted(kinds.items()):
        print("    %-24s %2d ｜ %s" % (k, len(v), " / ".join(v)))
