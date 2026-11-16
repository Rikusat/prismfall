# -*- coding: utf-8 -*-
"""edit tools/look/c4h/apply_kit.py: a family that is not in CPIER_FAM stays procedural (tested switch for [F2] / perf split)."""
import io
p = r"C:\Users\佐藤　陸\prismfall\prismfall\tools\look\c4h\apply_kit.py"
s = io.open(p, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in s else "\n"
s = s.replace("\r\n", "\n")


def rep(old, new, n=1):
    global s
    assert s.count(old) == n, (s.count(old), old[:80])
    s = s.replace(old, new)


rep('''            raise SystemExit("🔴 C-4H: 類 PIER に知らない箱 %s（資産へ替えるか手続きのまま残すかを決めていない = cc_stage2.causeway_boxes）" % b["name"])
        reps.append(dict(b, fam=fam))
''', '''            raise SystemExit("🔴 C-4H: 類 PIER に知らない箱 %s（資産へ替えるか手続きのまま残すかを決めていない = cc_stage2.causeway_boxes）" % b["name"])
        if fam not in CPIER_FAM:
            keep.append(b)          # CPIER_FAM から外した系統 = 手続きの箱のまま残す（外環の塔を使わない案・系統ごとの費用の切り分け）
            continue
        reps.append(dict(b, fam=fam))
''')
rep('''CPIER_KEEP = ("tb_",)       # 手続きのまま残す箱の名前の頭（可動橋の台の下の塊・軸の塔の足 = 段丘まで「今の橋脚の材」= docs/81 §2-E.1）
''', '''CPIER_KEEP = ("tb_",)       # 手続きのまま残す箱の名前の頭（可動橋の台の下の塊・軸の塔の足 = 段丘まで「今の橋脚の材」= docs/81 §2-E.1）
#                             系統ごと外すには CPIER_FAM からその行を消す（その系統の箱は類 PIER の残りの写しへ入り、手続きのまま出る）
''')
io.open(p, "w", encoding="utf-8", newline="").write(s.replace("\n", nl))
print("ok")
