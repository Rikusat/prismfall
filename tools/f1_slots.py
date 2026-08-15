# f1_slots.py — F-1 スロットマニフェスト生成 v2（field.glb 世界 / docs/23）
#
# 実行: py -3 tools/f1_slots.py
# v2（v9 フィールド刷新）: 景観は assets/field/field.glb 自体が持つため、CC 製プロキシ 12 カテゴリを
# 全廃し、スロットは **CRY_LANDMARK（cry1.glb の配置）のみ**に純化した（撤去一覧 = docs/23 §3）。
# 決定論: 位置・スケールは本ファイルに直書き（乱数不要の少数配置）。
# 07_build_field.py（配置）と 08_swap_f1_slots.py（差し替え）は本 JSON を読むだけ。

import json
import math
import os

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(REPO, "data", "f1_slot_manifest.json")

JR = [("A", 90.0), ("B", 210.0), ("C", 330.0)]   # (zone, 方位deg) — 数理は不変（docs/16 §1）
JR_CENTER_DIST = 120.0

CATS = {
    # category: (band_min, band_max, proxy, 備考)
    "CRY_LANDMARK": (18.0, 50.0, "cry1", "結晶祭壇（cry1.glb）— 中央/巣/中立のランドマーク"),
}

slots = []


def add(cat, zone, x, y, scale, note):
    sid = f"F1_{cat}_{len(slots):03d}"
    slots.append({
        "slot_id": sid, "category": cat,
        "position": [round(x, 1), round(y, 1), 0.0],   # z: 07 がライントレースで接地
        "rotation_yaw": round((len(slots) * 73.0) % 360.0, 1),   # 決定論の見た目バリエーション
        "scale_band": list(CATS[cat][0:2]), "scale": scale,
        "zone": zone, "notes": note,
    })


# 中央祭壇（docs/23 §4: 全域から見えるランドマーク）
add("CRY_LANDMARK", "NEUTRAL", 0.0, 0.0, 48.0, "中央祭壇 = 決戦場の軸")
# 3 巣コア（cry1 が巣の視覚言語を兼ねる）
for z, a in JR:
    add("CRY_LANDMARK", z,
        JR_CENTER_DIST * math.cos(math.radians(a)),
        JR_CENTER_DIST * math.sin(math.radians(a)), 30.0, f"巣コア {z}")
# 中立ランドマーク ×2
for a in (30.0, 270.0):
    add("CRY_LANDMARK", "NEUTRAL", 150.0 * math.cos(math.radians(a)),
        150.0 * math.sin(math.radians(a)), 20.0, "中立ランドマーク")

counts = {}
for s in slots:
    counts[s["category"]] = counts.get(s["category"], 0) + 1

manifest = {
    "_meta": {
        "version": "2.0.0", "field": "F1v2 (field.glb)",
        "generated_by": "tools/f1_slots.py v2（決定論・直書き）",
        "design": "docs/23", "order_sheet": "docs/17（旧カテゴリは凍結 note 参照）",
        "counts": counts, "total": len(slots),
        "zone_hues": {"A": "amber", "B": "cyan", "C": "magenta", "NEUTRAL": "purple"},
    },
    "slots": slots,
}
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(manifest, f, ensure_ascii=False, indent=1)
    f.write("\n")
print("counts:", counts, "total:", len(slots))
print("->", OUT)
