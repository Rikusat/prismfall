# -*- coding: utf-8 -*-
# 座標表（第 2 段の道具に写す形）を n1_model.build() からそのまま書き出す。手で写さない。
import math
import n1_model as m
W, C, O = m.build(False)
def f(v):
    return f"{v:.2f}".rstrip("0").rstrip(".") if isinstance(v, float) else str(v)
lines = []
for r in W:
    k = r[0]
    if k == "disc":  lines.append(f"walk_disc  | {r[1]:12s} | cx {f(r[2])} | cy {f(r[3])} | r {f(r[4])} | z 0 | mx {r[5]} | my {r[6]}")
    if k == "rect":  lines.append(f"walk_rect  | {r[1]:12s} | x {f(r[2])}〜{f(r[4])} | y {f(r[3])}〜{f(r[5])} | z 0 | mx {r[6]} | my {r[7]}")
    if k == "line":  lines.append(f"walk_line  | {r[1]:12s} | ({f(r[2])}, {f(r[3])}) → ({f(r[4])}, {f(r[5])}) | 幅 {f(r[6])} | 端は丸 | z 0 | mx {r[7]} | my {r[8]}")
    if k == "arc":   lines.append(f"walk_arc   | {r[1]:12s} | 中心 ({f(r[2])}, {f(r[3])}) | r {f(r[4])}〜{f(r[5])} | 角 {f(r[6])}→{f(r[7])}° | z 0 | mx {r[8]} | my {r[9]}")
for r in C:
    k = r[0]
    if k == "cdisc": lines.append(f"cover_disc | {r[1]:12s} | cx {f(r[2])} | cy {f(r[3])} | r {f(r[4])} | 高さ {f(r[5])} | mx {r[6]} | my {r[7]}")
    if k == "cbox":  lines.append(f"cover_box  | {r[1]:12s} | 中心 ({f(r[2])}, {f(r[3])}) | 長さ {f(r[4])} × 厚さ {f(r[5])} | 長さの向き {f(r[6])}° | 高さ {f(r[7])} | mx {r[8]} | my {r[9]}")
    if k == "carc":  lines.append(f"cover_arc  | {r[1]:12s} | 中心 ({f(r[2])}, {f(r[3])}) | r {f(r[4])}〜{f(r[5])} | 角 {f(r[6])}→{f(r[7])}° | 高さ {f(r[8])} | mx {r[9]} | my {r[10]}")
for r in O:
    k = r[0]
    if k == "odisc": lines.append(f"solid_disc | {r[1]:12s} | cx {f(r[2])} | cy {f(r[3])} | r {f(r[4])} | z {f(r[5])}〜{f(r[6])} | mx {r[7]} | my {r[8]}")
    if k == "obox":  lines.append(f"solid_box  | {r[1]:12s} | 中心 ({f(r[2])}, {f(r[3])}) | 長さ {f(r[4])} × 厚さ {f(r[5])} | 長さの向き {f(r[6])}° | z {f(r[7])}〜{f(r[8])} | mx {r[9]} | my {r[10]}")
    if k == "oarc":  lines.append(f"solid_arc  | {r[1]:12s} | 中心 ({f(r[2])}, {f(r[3])}) | r {f(r[4])}〜{f(r[5])} | 角 {f(r[6])}→{f(r[7])}° | z {f(r[8])}〜{f(r[9])} | mx {r[10]} | my {r[11]}")
open("n1_table.txt", "w", encoding="utf-8").write("\n".join(lines) + "\n")
print("\n".join(lines))
print(len(lines), "行（写しの前）")
