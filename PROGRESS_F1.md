# PROGRESS_F1 — ソロモード用フィールド F-1 制作（長時間自立実行 / 2026-08-16 開始）

> 中断復帰用の単一進捗記録。各フェーズ末に追記。【暫定裁定】は本文と最終報告の両方に記録。
> 不可侵: 凍結定数（ClashPower/k_hp/floor/WardenChaseMps）/ XGear_VSlice とテンポ課題3件 /
> docs 単一真実源 / 冪等 / CFG 化・直値ゼロ / [F] 運用。

| Phase | 状態 | 成果物 |
|-------|------|--------|
| 0 棚卸し | ✅ 2026-08-16 | 参照ダイジェスト = docs/16 §0（Kling 2本を imageio-ffmpeg でフレーム化・代表6枚 = assets/preview/F1/ref_*.jpg）/ Guardian 3体特定 =【暫定 P0-1】WARDEN + SEN_CORE_KEEPER(06_32・10.0m) + SEN_SHARD_HOUND(02_04・差し渡し8.0m)。EXECRATOR は含めない（raw 不在・正典保護） |
| 1 設計文書 | ✅ 2026-08-16 | docs/16_F1_FieldDesign.md（420m/管轄70m×3/価値テーブル/ゾーン色相=琥珀金・シアン・マゼンタ/スロット分類学8種150点/§2b×蟲毒の両立記述） |
| 2 Guardian 取り込み | ✅ 2026-08-16 | conform ×2 全チェック PASS（KEEPER 7.22×4.36×**10.00h** 1.96M tris / HOUND **8.00ext**×3.21×3.83h 1.44M tris・Emissive なし）。**独立突合 OK**（accessor 実寸 vs 目標 <2%）。manifest **1.6.0**（`dims_status: ai_conformed_provisional` + 暫定注記）。02/05 KEYS へ追加済み |
| 3 ブロックアウト | ⬜ | 地形 GLB + 07_build_field.py + レビュー2周 |
| 4 配置系 | ⬜ | Guardian/敵/アイテム/機体/スポーン CFG |
| 5 差し替えパイプライン | ⬜ | slot manifest / swap スクリプト / 発注シート |
| 6 統合検証・最終報告 | ⬜ | カウント検証 / 品質自己審査 / Ric 手順 |

## 暫定裁定ログ（随時追記 → 最終報告に一覧化）

- P0-0: ツール導入は uv 隔離実行のみ（imageio-ffmpeg 同梱バイナリでフレーム抽出。システムインストールなし）
- P0-1: Guardian 3体 = WARDEN（既存 12.0）+ SEN_CORE_KEEPER（06_32・全高 10.0 暫定）+ SEN_SHARD_HOUND（02_04・差し渡し 8.0 暫定）。EXECRATOR は raw 不在のため含めず正典保護
- P0-2: B-7（02_04=HOUND 40P 案）は Guardian 転用で整理
- P0-3: APEX は F-1 非配置（ボス=段階的 objective の正典を守りイベント枠温存）
- P1-1: フィールド 420m / 管轄 70m×3 / 中心距離 120m（8 m/s 導出・docs/16 §1）
- P1-2: ゾーン色相 = 琥珀金/シアン/マゼンタ/紫（レア5色体系から接続）
