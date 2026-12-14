# STATE — HUD4b（Ric 2026-12-15・docs/78 §5z-38・docs/94 §2.19〜2.21）

置き場 = `C:/xgear_tools/hud4b`（包みの台本は `H4D=/c/xgear_tools/hud4b` で使う）・見張り = `C:/xgear_tools/monitor/20261215_hud4b`（py 30200 → python 12012・裏の仕事 byuyxjk2o）

## 0. 用意（済み）
- docs/78・94 をコミット（2fcb3493）・見張り・C: の空き 14.2 → 59.0 GB（`C:/xgear_tools/hud4/cleanup_20261215.txt`）
- xgear_tools の古いフォルダ 81・100.4 GB の一覧（消さない）= `C:/xgear_tools/hud4/xgear_tools_folders_20261215.md` → REPORT §0.2
- 決め 6: 3 件は消えていない = 2e8d5e2b で git に入った（台帳の道具は追跡外だけを数える）→ REPORT §0.3・台帳は更新しない
- 確認の画 3 枚は incoming に無い → docs/94 §2.21 の数で進めた（REPORT §0.5）

## 段 F（最後のビルド = build_f4）
- [x] F4 名指し（使い回しのブラシが最初の部品の大きさの資源を握り続ける）+ 直し（h4b_f4_brush.py + h4b_f4_brush2.py = 実寸と比べる・xgear.CCHudBrushFix）+ 口 1 を形の内の帯 3 本（h4b_f4_prep.py・H4MBand・xgear.CCHud4BlurBand）
- [x] F1 スキル 1.3 倍・F2 ストア 0.75 倍（字も・説明の欄は前の大きさ = xgear.CCHud4StoreInfoK）・F3 印を細い線で（直し 3 = 白い芯・8 U 下）・決め 1 TeamTone 既定 1
- [x] 撮影: shot_F5（昼・F4 の前と後）・shot_F8（夜 1672 = 見本の場面）・shot_F9（昼・build_f4）= 形の外の画素 得点板 2,461 → 0〜1・撃破の札 520 → 1〜6・ストア 274 → 2〜20
- [x] 批評役 1 回目（critic/F_round1.md・陰性対照 X7 を 4 か所名指し）→ 直し 3
- [ ] 批評役 2 回目（blindF2・鍵 img/F/blindF2_key.json・X4 = 陰性対照）→ 記録 critic/F_round2.md
- [ ] 重さ A-B-A（ms_F: HUD3 / 前の見え / 今）→ ゲート全部（同じ種 8・入口・導線・形 A・チームの撃破・出荷・盤面 B・夜に固定・盤面 A・画素の基準の差だけ）= 他のアプリ（Chrome）を閉じて
- [ ] REPORT §F・RUNBOOK BP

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
