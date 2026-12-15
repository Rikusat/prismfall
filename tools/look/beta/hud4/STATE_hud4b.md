# STATE — HUD4b（Ric 2026-12-15・docs/78 §5z-38・docs/94 §2.19〜2.21）

置き場 = `C:/xgear_tools/hud4b`（包みの台本は `H4D=/c/xgear_tools/hud4b` で使う）・見張り = `C:/xgear_tools/monitor/20261215_hud4b`（py 30200 → python 12012・裏の仕事 byuyxjk2o）

## 0. 用意（済み）
- docs/78・94 をコミット（2fcb3493）・見張り・C: の空き 14.2 → 59.0 GB（`C:/xgear_tools/hud4/cleanup_20261215.txt`）
- xgear_tools の古いフォルダ 81・100.4 GB の一覧（消さない）= `C:/xgear_tools/hud4/xgear_tools_folders_20261215.md` → REPORT §0.2
- 決め 6: 3 件は消えていない = 2e8d5e2b で git に入った（台帳の道具は追跡外だけを数える）→ REPORT §0.3・台帳は更新しない
- 確認の画 3 枚は incoming に無い → docs/94 §2.21 の数で進めた（REPORT §0.5）

## 段 F（済み・最後のビルド = build_f7・コード 713b2025）
- [x] F1〜F4・決め 1・直し 3〜6（印 = 絵・青の中 = 見本の色・小さい字の縁取り 2 px = xgear.CCHud4SmallEdge）
- [x] 批評役 3 回（critic/F_round1〜3.md・陰性対照を 3 回とも名指し）・直し 6 は画素で確かめた（批評役に見せていない）
- [x] 重さ shot_ms_f1: HUD3 8.10 / 段 F の前 8.16〜8.17 / 今 8.16 GPU ms（差なし）
- [x] ゲート全部 ✅（REPORT §F.7）・freeze_check_F.txt（登録しない）
- [x] REPORT §F・RUNBOOK BP144〜147

## 段 G（差し込みは書いた・まだ当てていない = 段 F のゲートの後）
- 順: h4b_g0_prep.py（整える台本）→ `py -3 -X utf8 tools/ui/xgear_ui_prep.py` → h4b_g1_band.py → h4b_g2_resp.py → h4b_g3_victory.py → h4b_g4_small.py → ビルド（content あり = 新しい絵 hud4_motion_cc）
- 写しで当ててみた = 4 つとも当たる（C:/xgear_tools/hud4b/dry_run.py）
- 部品 = scripts/h4_motion_parts.py が描き直した（assets/ui/core_conquest/hud4_motion_cc・比べ img/G/G0_parts_redraw.jpg）
- 🔴 レリックとエナジーシールドはまだ試合に無い（docs/100 = 実装の前）= 帯と知らせの行は見本の口で見る
- 妨害 = ジャマーの E ジャミングパルスの封印（StatusBits 4）
- 見本の動画のコマ = C:/xgear_tools/hud4b/mframes（帯 30 コマ = banner30・秒読み = resp30・勝利 = vic）

## 段 H（未着手・設計のメモ）
- H0 は REPORT に書いた（全体を 1 px ≈ 1.84 m・北が上・回らない）
- 地図の絵 = 作戦会議の真上の絵（H4MC_board_halo_b・±250 m・北が上）の外の雑音を消した写し / 回す・寄せる・丸く切る = 新しい UI の材（M_CC_UI_MapRot・種類 11）
- 全体の地図（M 長押し）= 照準と射撃を止める（XGearCCPawn.cpp の StoreOpen() の 3 か所と同じ）= 網の道具 → 監査役 → ゲート。M は今どこにも使っていない
