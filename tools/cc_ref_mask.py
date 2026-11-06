# -*- coding: utf-8 -*-
"""cc_ref_mask.py — C-2R: 上空の参照（concept/ref/CORE_CONQUEST/map_concept_top_v1.png）の盤面の内側を塗りつぶす。
   Ric 2026-11-06: この図の盤面は円形・放射・6 小拠点 = 盤面 A と配置が違う → 盤面の中は基準にしない。批評役に渡すのは塗った版。
   使うのは盤面の外（断崖・岩場の密度・縁の結晶の群生・雲海）だけ・3d と 3e を F2（真上）で採点するときだけ（REPORT_C2R §6b）。
   py -3 -X utf8 tools/cc_ref_mask.py <出力 png> [cx cy a b]（既定 = 楕円 中心 (724, 528)・半径 668 × 520px + 北と南の門の帯）
   🔴 出力は concept/ に置かない（Ric の資料の置き場）。批評役の作業場（scratchpad 等）へ"""
import sys

from PIL import Image, ImageDraw

SRC = r"C:\Users\佐藤　陸\prismfall\prismfall\concept\ref\CORE_CONQUEST\map_concept_top_v1.png"
out = sys.argv[1]
if "concept" in [p.lower() for p in out.replace("\\", "/").split("/")]:
    sys.exit("🔴 出力を concept/ の下に置かない（Ric の資料の置き場）: %s" % out)
cx, cy, a, b = (float(v) for v in (sys.argv[2:6] if len(sys.argv) >= 6 else (724, 528, 668, 520)))
im = Image.open(SRC).convert("RGB")
d = ImageDraw.Draw(im)
d.ellipse((cx - a, cy - b, cx + a, cy + b), fill=(58, 58, 62))
# 北と南の門（盤面の構造）が楕円の上下の端からはみ出す分も塗る
d.rectangle((cx - 130, 0, cx + 130, cy - b + 40), fill=(58, 58, 62))
d.rectangle((cx - 130, cy + b - 60, cx + 130, im.size[1]), fill=(58, 58, 62))
im.save(out)
W, H = im.size
inside = sum(1 for y in range(0, H, 4) for x in range(0, W, 4) if ((x - cx) / a) ** 2 + ((y - cy) / b) ** 2 <= 1.0)
total = len(range(0, H, 4)) * len(range(0, W, 4))
print("塗りつぶした楕円 中心 (%.0f, %.0f)・半径 %.0f × %.0f px ｜ 画面の %.0f%% を塗った ｜ %s" % (cx, cy, a, b, 100.0 * inside / total, out))
