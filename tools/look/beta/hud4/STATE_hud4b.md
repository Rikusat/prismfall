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

## 段 G（済み・最後のビルド = build_g16・コード c8abfbad = 直し 14）
- [x] G0〜G4・直し 1〜14（直し 10 = 計器 xgear.CCHudStamp / 直し 13 = 字間を 1 字ずつ・xgear.CCHudTrackAll は既定 0 / 直し 14 = 勝利の間も TickSounds）
- [x] 批評役 5 回（critic/G_round1〜5.md・陰性対照を 5 回とも名指し）・直し 13・14 は画素で確かめた
- [x] 重さ shot_ms_g1・g1b・g2（REPORT §G.5）
- [x] ゲート全部 ✅（build_g16・入口は build_g15 で 14/15 → 直し 14 で 16/16）・freeze_check_G.txt（登録しない）
- [x] REPORT §G・RUNBOOK BP148〜151
- 撮る時は xgear.CCHudStamp 1 を足す → 比べの道具（h4_cmpG.stamps / frame_times）が刻みで時刻を読む

## 段 H（済み・最後のビルド = build_h11・コード 10d11c4b = 直し 7b）
- [x] H1（ミニマップ v2 = 材 M_CC_UI_MapRot・地図の絵 T_CC_H4MP_map_halo_b）・H2（M の全体の地図）・直し 1〜7b
- [x] 批評役 2 回（critic/H_round1・2.md・陰性対照 = 前の地図を 2 回とも名指し）・直し 7・7b は画で確かめた
- [x] 監査役（tools/look/cc_final/net_audit_hud4b_H.md・破っている 0・指摘 2 件を直した）・地図のリグ xgear.CCStoreRig 3（0 / 504・陰性対照 136）・はみ出し（角の漏れ 0）
- [x] 重さ shot_ms_h1・ゲート全部 ✅（網の検査 11/11 は 2 本目）・freeze_check_H.txt（登録しない）
- [x] REPORT §H・RUNBOOK BP152・153・REPORT の要約

## 終わり
- 見張り（byuyxjk2o）を止める → 報告 1 行
