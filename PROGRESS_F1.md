# PROGRESS_F1 — ソロモード用フィールド F-1 制作（長時間自立実行 / 2026-08-16 開始）

> 中断復帰用の単一進捗記録。各フェーズ末に追記。【暫定裁定】は本文と最終報告の両方に記録。
> 不可侵: 凍結定数（ClashPower/k_hp/floor/WardenChaseMps）/ XGear_VSlice とテンポ課題3件 /
> docs 単一真実源 / 冪等 / CFG 化・直値ゼロ / [F] 運用。

| Phase | 状態 | 成果物 |
|-------|------|--------|
| 0 棚卸し | ✅ 2026-08-16 | 参照ダイジェスト = docs/16 §0（Kling 2本を imageio-ffmpeg でフレーム化・代表6枚 = assets/preview/F1/ref_*.jpg）/ Guardian 3体特定 =【暫定 P0-1】WARDEN + SEN_CORE_KEEPER(06_32・10.0m) + SEN_SHARD_HOUND(02_04・差し渡し8.0m)。EXECRATOR は含めない（raw 不在・正典保護） |
| 1 設計文書 | ✅ 2026-08-16 | docs/16_F1_FieldDesign.md（420m/管轄70m×3/価値テーブル/ゾーン色相=琥珀金・シアン・マゼンタ/スロット分類学8種150点/§2b×蟲毒の両立記述） |
| 2 Guardian 取り込み | ✅ 2026-08-16 | conform ×2 全チェック PASS（KEEPER 7.22×4.36×**10.00h** 1.96M tris / HOUND **8.00ext**×3.21×3.83h 1.44M tris・Emissive なし）。**独立突合 OK**（accessor 実寸 vs 目標 <2%）。manifest **1.6.0**（`dims_status: ai_conformed_provisional` + 暫定注記）。02/05 KEYS へ追加済み |
| 3 ブロックアウト | ✅ 2026-08-16 | `tools/f1_terrain.py`（決定論・19,881頂点・z −0.8〜13 m）→ `assets/stages/STAGE_F1_TERRAIN.glb`。**自己レビュー2周**（r1: 構造成立するが柔らかすぎ → r2: リッジギザ/方位変調/スラブ量子化/結晶歯外周で是正。`assets/preview/F1/blockout_r1_*/r2_*`） |
| 4 配置系 | ✅ 2026-08-16 | C++ v6.0（Warden 管轄モード bTerritorial: 非失速 aggro + 重撃250 + 境界リーシュ帰還・複数 Warden 追跡集合 / Showcase 破壊可能 = PE 化 / F1GameMode: 無制限セッション + 徘徊機体6）+ `07_build_field.py`（地形/ゾーン材/スロット/境界ポスト144/Guardian3/PE27枠/クリスタル~76/壁/カウント検証） |
| 5 差し替えパイプライン | ✅ 2026-08-16 | `data/f1_slot_manifest.json`（**135 スロット・決定論2回一致**）/ `08_swap_f1_slots.py`（DRY_RUN 既定・slot_id タグ突合・決定論バリアント配分）/ **docs/17 発注シート（18 モデルで充足）** |
| 6 統合検証・最終報告 | ✅ 2026-08-16 | 07 内カウント検証（機械判定）/ docs/16 §7 品質自己審査 / `README_f1.md` Ric 手順（チェック8点）/ 最終報告（チャット） |

## 差し戻し対応（2026-08-16 / v6.1）

- **再棚卸し**: guradian/ = 3枚（06_32 の配置で KEEPER 充当は裏付き / 08-15 新着 04_32_03 = トークン確定）。
  第3体 = **SEN_VOID_LANCER**（EXECRATOR 非該当を画像実見で確定・9.0m conform・独立突合 OK 6.12×9.00h×4.52）。
  旧 SHARD_HOUND → **MON_SHARD_HOUND**（PE 復帰・再 conform 2.0m 提案・GLB/manifest 1.7.0 移動済み）。
  新着 00_02_54 = PE 候補として保留。
- 不具合8: **a′ 導入**（VSlice へも適用 = docs/15 T-3 ✅）/ 不具合12: 管轄 aggro = 巣距離のみ + 2s デバッグ +
  座標突合ログ / 不具合11: 地形 complex-as-simple / 不具合9: F1-1〜F1-6 計測系を新設し VSlice と分離 +
  V-0 番人をマップ限定化 / 不具合10: 空再設計（SKY CFG）+ MEGA_SPIRE/NEST_PILLAR（**141 スロット**・
  zone_map_v61.png で俯瞰可読性を自己検証済み）。
- 肯定所見（重撃は避けられる = 塩梅良し）→ docs/16 §8b。複合交戦中の被重撃 = F1-3 中核指標として実装。

## 暫定裁定ログ（随時追記 → 最終報告に一覧化）

- P0-0: ツール導入は uv 隔離実行のみ（imageio-ffmpeg 同梱バイナリでフレーム抽出。システムインストールなし）
- P0-1: Guardian 3体 = WARDEN（既存 12.0）+ SEN_CORE_KEEPER（06_32・全高 10.0 暫定）+ SEN_SHARD_HOUND（02_04・差し渡し 8.0 暫定）。EXECRATOR は raw 不在のため含めず正典保護
- P0-2: B-7（02_04=HOUND 40P 案）は Guardian 転用で整理
- P0-3: APEX は F-1 非配置（ボス=段階的 objective の正典を守りイベント枠温存）
- P1-1: フィールド 420m / 管轄 70m×3 / 中心距離 120m（8 m/s 導出・docs/16 §1）
- P1-2: ゾーン色相 = 琥珀金/シアン/マゼンタ/紫（レア5色体系から接続）
