# f1_slots.py — F-1 スロットマニフェスト生成（単一真実源 = data/f1_slot_manifest.json）
#
# 実行: uv run --isolated --no-project --python 3.12 python tools/f1_slots.py
# 決定論: 乱数は slot_id の md5 から導出（固定シードすら不要 = 再実行で常に同一 JSON）。
# 分類学・点数・帯は docs/16 §4 / docs/17 発注シートと同値を保つこと。
# 07_build_field.py（プロキシ配置）と 08_swap_f1_slots.py（差し替え）は本 JSON を読むだけ。

import hashlib
import json
import math
import os

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(REPO, "data", "f1_slot_manifest.json")

# ---- CFG（docs/16 §1・§4 と同値） -------------------------------------------------
FIELD_M = 420.0
JR_RADIUS = 70.0
JR_CENTER_DIST = 120.0
JR = [("A", 90.0), ("B", 210.0), ("C", 330.0)]   # (zone, 方位deg)
NEST_R = 18.0
GUARD_PATROL_R = 30.0        # Guardian 巡回リング（大型物はこの帯を避ける）
EDGE_KEEPOUT = 35.0          # 外周山胸壁の内側マージン

CATS = {
    # category: (band_min, band_max, proxy, 備考)
    "ORE_SPIRE_L":   (25.0, 45.0, "cone",     "管轄縁のランドマーク"),
    "ORE_CLUSTER_M": (6.0, 12.0,  "cone",     "鉱石クラスタ"),
    "ORE_SHARD_S":   (1.5, 3.0,   "cone",     "小鉱石スキャッタ"),
    "RUIN_PYLON":    (30.0, 50.0, "cube_tall", "廃メガパイロン"),
    "RUIN_ARCH":     (20.0, 35.0, "arch",     "中立回廊のアーチ遺構"),
    "RING_PLATFORM": (20.0, 30.0, "cyl_flat", "環状プラットフォーム遺構"),
    "NEST_CORE":     (8.0, 14.0,  "sphere",   "巣コア（発光体）"),
    "DEBRIS_PILE":   (2.0, 5.0,   "cube",     "瓦礫遮蔽（≥1.10m）"),
    # 不具合10（垂直性）: 見上げる構造物
    "MEGA_SPIRE":    (60.0, 90.0, "cone",     "超構造物スパイア（管轄バックドロップ）"),
    "NEST_PILLAR":   (30.0, 45.0, "cyl_tall", "巣の垂直モノリス（巣の存在感）"),
    # v8（docs/21 G-9 = 動画準拠の世界観 / docs/16 §2c・docs/17 改訂）
    "RING_ARCH":         (26.0, 42.0, "ring_seg",  "環状アーチ（動画の巨大トーラス門・回廊に連続配置）"),
    "TIER_PLATFORM":     (16.0, 26.0, "cyl_stack", "多層高架/段状タワー（回廊の並走構造）"),
    "CRYSTAL_SPIRE_TALL": (45.0, 70.0, "cone",     "細長結晶尖塔（地平線密度 = 動画のスカイライン）"),
}


def h01(sid, salt):
    d = hashlib.md5(f"{sid}:{salt}".encode()).digest()
    return int.from_bytes(d[:4], "little") / 0xFFFFFFFF


def centers():
    return {z: (JR_CENTER_DIST * math.cos(math.radians(a)),
                JR_CENTER_DIST * math.sin(math.radians(a))) for z, a in JR}


C = centers()
slots = []


def add(cat, zone, x, y, note=""):
    sid = f"F1_{cat}_{len([s for s in slots if s['category'] == cat]):03d}"
    lo, hi = CATS[cat][0], CATS[cat][1]
    scale = round(lo + (hi - lo) * h01(sid, "scale"), 2)
    slots.append({
        "slot_id": sid, "category": cat,
        "position": [round(x, 1), round(y, 1), 0.0],   # z=0: 07 が地形へ接地させる
        "rotation_yaw": round(360.0 * h01(sid, "yaw"), 1),
        "scale_band": [lo, hi], "scale": scale,
        "zone": zone, "notes": note or CATS[cat][3],
    })


def ring_pos(zone, r, ang_deg):
    cx, cy = C[zone]
    return (cx + r * math.cos(math.radians(ang_deg)),
            cy + r * math.sin(math.radians(ang_deg)))


# NEST_CORE: 各巣中心（3）
for z, _ in JR:
    add("NEST_CORE", z, *C[z], note="巣コア = Guardian の帰還点・深度勾配の原点")

# ORE_SPIRE_L: 各管轄の縁 4本（入口ギャップを避ける方位・リム上 r=70±4）
for z, a in JR:
    to_map = (math.degrees(math.atan2(-C[z][1], -C[z][0]))) % 360
    for k in range(4):
        ang = (to_map + 45 + k * 80) % 360          # ギャップ（to_map±16, +100±16）を外す
        r = JR_RADIUS + (-4 + 8 * h01(f"{z}{k}", "spr"))
        add("ORE_SPIRE_L", z, *ring_pos(z, r, ang))

# ORE_CLUSTER_M: 管轄 内8（r 22..40 と 42..66 交互）×3 + 中立 12
for z, _ in JR:
    for k in range(8):
        r = (22 + 18 * h01(f"{z}{k}", "cm_r")) if k % 2 == 0 else (42 + 24 * h01(f"{z}{k}", "cm_r2"))
        ang = 360.0 * h01(f"{z}{k}", "cm_a")
        add("ORE_CLUSTER_M", z, *ring_pos(z, r, ang))
for k in range(12):
    ang = k * 30.0 + 15.0
    r = 60 + 90 * h01(f"N{k}", "cm_n")
    x, y = r * math.cos(math.radians(ang)), r * math.sin(math.radians(ang))
    if all(math.hypot(x - C[z][0], y - C[z][1]) > JR_RADIUS + 6 for z, _ in JR):
        add("ORE_CLUSTER_M", "NEUTRAL", x, y)

# ORE_SHARD_S: 管轄 12×3（巣4/内4/外4）+ 中立 24（総 60 目標・重複域は自動間引き）
for z, _ in JR:
    for k in range(12):
        band = k % 3
        r = [6 + 10 * h01(f"{z}{k}", "s1"), 20 + 18 * h01(f"{z}{k}", "s2"),
             42 + 26 * h01(f"{z}{k}", "s3")][band]
        add("ORE_SHARD_S", z, *ring_pos(z, r, 360.0 * h01(f"{z}{k}", "sa")))
for k in range(24):
    ang = k * 15.0 + 7.0
    r = 40 + 130 * h01(f"NS{k}", "sn")
    x, y = r * math.cos(math.radians(ang)), r * math.sin(math.radians(ang))
    if all(math.hypot(x - C[z][0], y - C[z][1]) > JR_RADIUS + 4 for z, _ in JR) \
            and max(abs(x), abs(y)) < FIELD_M / 2 - EDGE_KEEPOUT:
        add("ORE_SHARD_S", "NEUTRAL", x, y)

# RUIN_PYLON: 管轄外周2×3 + 中立3（超文明遺構の垂直要素）
for z, _ in JR:
    for k in range(2):
        add("RUIN_PYLON", z, *ring_pos(z, 52 + 12 * h01(f"{z}{k}", "py"),
                                       120 + k * 150 + 40 * h01(f"{z}{k}", "pa")))
for k, ang in enumerate([30.0, 150.0, 270.0]):
    add("RUIN_PYLON", "NEUTRAL", *(v * 165.0 for v in
                                   (math.cos(math.radians(ang)), math.sin(math.radians(ang)))))

# RUIN_ARCH: 中立回廊（管轄ペアの中点方向）
for k, ang in enumerate([150.0, 270.0, 30.0]):
    add("RUIN_ARCH", "NEUTRAL", 120 * math.cos(math.radians(ang)),
        120 * math.sin(math.radians(ang)), note="管轄間回廊の門")

# RING_PLATFORM: 各管轄 内リング1（巡回帯の外側）
for z, _ in JR:
    add("RING_PLATFORM", z, *ring_pos(z, GUARD_PATROL_R + 14, 200 + 80 * h01(z, "rp")))

# MEGA_SPIRE: 各管轄1（マップ中心の反対側 = バックドロップ。入口と干渉しない）
for z, _ in JR:
    cx, cy = C[z]
    to_map = math.degrees(math.atan2(-cy, -cx))
    add("MEGA_SPIRE", z, *ring_pos(z, JR_RADIUS + 8, (to_map + 180) % 360))

# NEST_PILLAR: 各管轄1（巣の縁 r=8。コアの隣で垂直の存在感）
for z, _ in JR:
    add("NEST_PILLAR", z, *ring_pos(z, 8.0, 140 + 80 * h01(z, "np")))

# ---- v8（docs/21 G-9）: 動画準拠の世界観カテゴリ -----------------------------------
# RING_ARCH: 中央ハブ → 各管轄の進入回廊上に 2 連 ×3 方位（連続感 = docs/21 §2c-6 の回廊性）。
# r=32/48（中立・管轄境界 50 の手前 = 「門をくぐると死地」の閾値表現）。yaw = 径方向をくぐる向き。
for z, a in JR:
    for k, r_hub in enumerate([32.0, 48.0]):
        x = r_hub * math.cos(math.radians(a))
        y = r_hub * math.sin(math.radians(a))
        add("RING_ARCH", "NEUTRAL", x, y, note=f"回廊門 {z} 方位 {k + 1}/2")
        # rotation_yaw = 通行方位（= 径方向 a）。07 は環の面を yaw+90（左右×上下）に張る —
        # 旧 a+90 は環が進行方向へ縁向き（コインの側面）になる軸ズレだった（lookdev 実測で修正）
        slots[-1]["rotation_yaw"] = round(a % 360.0, 1)

# TIER_PLATFORM: 中立回廊の両脇（RUIN_ARCH 方位 ±22°・r=140）= 動画の並走する多層構造
for k, ang in enumerate([150.0, 270.0, 30.0]):
    for s_off in (-22.0, 22.0):
        aa = math.radians(ang + s_off)
        add("TIER_PLATFORM", "NEUTRAL", 140 * math.cos(aa), 140 * math.sin(aa))

# CRYSTAL_SPIRE_TALL: 外周帯 r=165 に 8 本 + 各管轄の外縁 1 本（地平線を埋める）
for k in range(8):
    ang = math.radians(k * 45.0 + 12.0)
    x, y = 165 * math.cos(ang), 165 * math.sin(ang)
    if all(math.hypot(x - C[z][0], y - C[z][1]) > JR_RADIUS + 4 for z, _ in JR):
        add("CRYSTAL_SPIRE_TALL", "NEUTRAL", x, y)
for z, a in JR:
    add("CRYSTAL_SPIRE_TALL", z, *ring_pos(z, JR_RADIUS + 14,
                                           (math.degrees(math.atan2(-C[z][1], -C[z][0])) + 140) % 360))

# DEBRIS_PILE: 管轄 6×3 + 中立 6（遮蔽 — 巡回帯付近の読み合い用）
for z, _ in JR:
    for k in range(6):
        r = 24 + 40 * h01(f"{z}{k}", "db")
        add("DEBRIS_PILE", z, *ring_pos(z, r, 360.0 * h01(f"{z}{k}", "da")))
for k in range(6):
    ang = k * 60.0 + 25.0
    add("DEBRIS_PILE", "NEUTRAL", 95 * math.cos(math.radians(ang)),
        95 * math.sin(math.radians(ang)))

counts = {}
for s in slots:
    counts[s["category"]] = counts.get(s["category"], 0) + 1

manifest = {
    "_meta": {
        "version": "1.1.0", "field": "F1", "generated_by": "tools/f1_slots.py（決定論・md5）",
        "design": "docs/16 §4", "order_sheet": "docs/17_F1_OrderSheet.md",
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
