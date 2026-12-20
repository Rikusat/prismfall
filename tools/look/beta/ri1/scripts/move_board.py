# -*- coding: utf-8 -*-
"""RI1 段 1c（Ric 2026-12-20 23:26）: ゲートとビルドの結果を C:\\xgear_tools\\board から C:\\xgear_tools\\ri1s1c\\gates\\ へ移す。
  わけ = board は DIST1（2026-12-19）で消した置き場と同じ名前（古い報告が指す枚の対応表 = C:\\xgear_tools\\board_ref\\map.tsv）= 取り違えを避ける。
  段 1c の物 = gates\\ の直下 / その前の段の物 = gates\\before\\<段>\\（混ぜない）。移すだけ（中身は変えない・消さない）。
  移した物の一覧 = gates\\MOVED_from_board.tsv（前の道・後の道・種類・個数・バイト）。空になった board のフォルダだけを外す（空でなければ外さない）。
使い方: py -3 -X utf8 move_board.py [--do]   （--do なし = 分け方と数だけ）"""
import os
import re
import sys

SRC = r"C:\xgear_tools\board"
DST = r"C:\xgear_tools\ri1s1c\gates"
RULES = [   # 上から当てる（1 つの物は 1 つの段だけ）
    ("ri1_s1c", r"^ri1c_|_c8(_|\.|$)"),
    ("ri1_s1b", r"^ri1b_|_b3(ri)?(_|\.|$)"),
    ("dist1", r"^build_d\d|_d1(_|\.|$)"),
    ("ri1_s1", r"^ri1_|_s1(_|\.|$)|_s2(ri)?(_|\.|$)|^gate_flow_x(\.|$)"),
]


def tree(p):
    """(ファイルの数, バイト)"""
    if os.path.isfile(p):
        return 1, os.path.getsize(p)
    n = b = 0
    for d, _s, fs in os.walk(p):
        for f in fs:
            n += 1
            b += os.path.getsize(os.path.join(d, f))
    return n, b


do = "--do" in sys.argv
items = sorted(os.listdir(SRC))
plan, other = [], []
for it in items:
    hit = [g for g, rx in RULES if re.search(rx, it)]
    if not hit:
        other.append(it)
        continue
    g = hit[0]
    plan.append((g, it, os.path.join(DST, it) if g == "ri1_s1c" else os.path.join(DST, "before", g, it)))
    if len(hit) > 1:
        print("⚠ 2 つの段に当たった（上の決まりを使う）:", it, hit)
nf, nb = tree(SRC)
print("board: 直下 %d 個 ・ ファイル %d 個 ・ %.2f MB" % (len(items), nf, nb / 1048576.0))
for g, _rx in RULES:
    sel = [p for p in plan if p[0] == g]
    t = [tree(os.path.join(SRC, p[1])) for p in sel]
    print("  %-8s 直下 %3d 個 ・ ファイル %3d 個 ・ %7.2f MB → %s" % (g, len(sel), sum(x[0] for x in t), sum(x[1] for x in t) / 1048576.0,
                                                          DST if g == "ri1_s1c" else os.path.join(DST, "before", g)))
if other:
    print("🔴 どの段にも当たらない:", other)
    sys.exit(9)
clash = [p[2] for p in plan if os.path.exists(p[2])]
if clash:
    print("🔴 移す先に同じ名前が在る:", clash[:6])
    sys.exit(8)
if not do:
    print("（--do なし = 移していない）")
    sys.exit(0)
rows = []
for g, it, dst in plan:
    src = os.path.join(SRC, it)
    n, b = tree(src)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    os.rename(src, dst)   # 同じドライブの中 = 名前の付け替えだけ（中身は動かない）
    n2, b2 = tree(dst)
    assert (n, b) == (n2, b2), (it, n, b, n2, b2)
    rows.append((src, dst, g, n, b))
with open(os.path.join(DST, "MOVED_from_board.tsv"), "w", encoding="utf-8", newline="\n") as f:
    f.write("前の道\t後の道\t段\tファイルの数\tバイト\n")
    for r in rows:
        f.write("\t".join(str(x) for x in r) + "\n")
left = os.listdir(SRC)
print("移した: 直下 %d 個 ・ ファイル %d 個 ・ %.2f MB ｜ 残り %d 個" % (len(rows), sum(r[3] for r in rows), sum(r[4] for r in rows) / 1048576.0, len(left)))
assert sum(r[3] for r in rows) == nf and sum(r[4] for r in rows) == nb
if not left:
    os.rmdir(SRC)   # 空のフォルダだけ（中身が在れば失敗する）
    print("空になった %s を外した ｜ 在るか = %s" % (SRC, os.path.exists(SRC)))
