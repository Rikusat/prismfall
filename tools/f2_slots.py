"""
PRISMFALL F-2 — スロット manifest v3 骨格の生成（docs/25 §9 / 生成物到着前の構造確定）

  py -3 tools/f2_slots.py   → data/f2_slot_manifest.json（3.0.0）

アセット未着カテゴリは pending_asset=true のプレースホルダ。到着時は asset キーを
実ファイルへ差し替えるだけで 10_build_f2.py（v2 予定）が配置に使える。
座標系: サイト 450×450m・中心原点・m 単位。レイアウトは docs/25 §3【暫定裁定 案B' ループ+弦】。
"""

import json
import os
import sys

sys.stdout.reconfigure(errors="replace")
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(REPO, "data", "f2_slot_manifest.json")

slots = []

# ① 走行面（Text-to-3D ①。不合格時 = プロシージャル平面へ差し替え可 = docs/25 §0 保険）
slots.append(dict(slot_id="TRK_01", category="TRACK_SURFACE", asset="TRK_CIRCUIT_01",
                  position=[0, 0], rotation_yaw=0, scale_note="S = 450 / raw長辺",
                  pending_asset=True,
                  accept="check_field_flat PASS（tilt>2° ≤3% / >5° ≤0.5% / z-RMS ≤0.15m）"))

# ② 外縁景観モジュール（Text-to-3D ②。外周 800m ÷ 幅 80m ≈ 10 基から開始）
for i in range(10):
    ang = 36.0 * i
    slots.append(dict(slot_id=f"SCN_{i:02d}", category="SCENERY_EDGE", asset="SCN_EDGE_01",
                      position_note=f"外周リング外側 r≈235m 方位 {ang:.0f}°（走路確定後に接線合わせ）",
                      rotation_yaw=ang + 90, scale_note="S = 80 / raw幅", pending_asset=True))

# ③ ランドマーク円環ゲート（Text-to-3D ③。弦入口 ×2 + 北直線 ×1）
for i, note in enumerate(("弦W入口", "弦E入口", "北直線")):
    slots.append(dict(slot_id=f"LND_{i:02d}", category="LANDMARK_GATE", asset="LND_GATE_01",
                      position_note=note, scale_note="S = 60 / raw高（開口 ≥40m・ヘッドルーム ≥12m）",
                      pending_asset=True))

# ④ 塔（受領済み TWR_SPIRAL_01。配置3候補 = docs/25 §6d。v1 実装は T-B のみ推奨）
for sid, pos_note, enabled in (("TWR_A", "北直線中腹・外縁側プラザ（EXECRATOR 管轄の縁）", False),
                               ("TWR_B", "VOID_LANCER 管轄セクター中央（高価値の門番）", True),
                               ("TWR_C", "中央交差点そば（全ルートの焦点）", False)):
    slots.append(dict(slot_id=sid, category="TWR_SPIRAL", asset="TWR_SPIRAL_01",
                      position_note=pos_note, scale=100.0, enabled_v1=enabled,
                      pending_asset=False, ramp="F2_RAMP_ENTRY（別メッシュ・自動生成）",
                      accept="[TOWERBOT] TOP reached（docs/25 §6e）"))

# ⑤ 管轄 nest（F-1 の距離ベースロジックへ座標だけ供給 = docs/25 §5）
for sid, key, note in (("JR_A", "SEN_EXECRATOR", "北直線の中央（最速区間 120m）"),
                       ("JR_B", "SEN_CRUSHER_WARDEN", "中央交差点（弦×弦）"),
                       ("JR_C", "SEN_VOID_LANCER", "塔 T-B セクター")):
    slots.append(dict(slot_id=sid, category="JURISDICTION", asset=key,
                      position_note=note, radius_m=70.0, pending_asset=False))

# ⑥ スポーンリング（v9.2 の 12 方位リングを走路上の非管轄区間へ再マップ）
slots.append(dict(slot_id="SPAWN_01", category="SPAWN_RING",
                  position_note="外周南セクター（非管轄）r=候補 12 方位・XG_DECK 空き検査は現行 C++",
                  pending_asset=False))

manifest = dict(_meta=dict(
    version="3.0.0", field="F-2 circuit", canon="docs/25_F2_Circuit_Spec.md",
    layout="案B' ループ+弦（外周 ~800m + 弦 25m ×2 / 本線 40m / サイト 450m）",
    counts={c: sum(1 for s in slots if s["category"] == c)
            for c in ("TRACK_SURFACE", "SCENERY_EDGE", "LANDMARK_GATE",
                      "TWR_SPIRAL", "JURISDICTION", "SPAWN_RING")},
    note="position 未確定スロットは position_note のみ（走行面 glb 到着後に数値化）"),
    slots=slots)

os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(manifest, f, ensure_ascii=False, indent=2)
print(f"OK {OUT}")
for c, n in manifest["_meta"]["counts"].items():
    print(f"  {c}: {n}")
