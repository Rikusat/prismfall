# STATE — HUD4b（Ric 2026-12-15・docs/78 §5z-38・docs/94 §2.19〜2.21）

置き場 = `C:/xgear_tools/hud4b`（包みの台本は `H4D=/c/xgear_tools/hud4b` で使う）・見張り = `C:/xgear_tools/monitor/20261215_hud4b`（py 30200 → python 12012）

## 0. 用意
- [x] docs/78・94 をコミット（2fcb3493）
- [x] 見張りを起こした
- [x] C: の空き: 消す前 14.2 GB → `_archive` 14,091 MB・FilmShots 31,788 MB を消した → 59.0 GB（`C:/xgear_tools/hud4/cleanup_20261215.txt`）
- [x] xgear_tools の古いフォルダの一覧（81 フォルダ・100.4 GB・消さない）= `C:/xgear_tools/hud4/xgear_tools_folders_20261215.md` → REPORT へ
- [x] 決め 6: 台帳の欠落 3 件 = 消えていない。2e8d5e2b（2026-12-11 10:58）で git に入り、同じコミットで台帳にも載った = 台帳の道具は「追跡外」だけを数える → --update で「消える」と出る（ディスクの sha は台帳と同じ）。台帳は更新しない
- [x] Ric の確認の画 3 枚（ric_review_hud4_20261215.png・z_hp.jpg・z_top.jpg）は incoming に無い = docs/94 §2.21 の数で進める

## 段 F
- [x] F4 の名指し（画素）: HUD3 の板 = 描いていない / 形の絵 = 形どおり（口 0 の塗りは形どおり）/ 1 枚ぼかしのぼかし = 形の内（ぼかしだけの段で外 0）
      → 真の原因 = 使い回しのブラシが最初の部品の絵の大きさの資源を握り続ける（UE 5.7 SlateBrush.cpp UpdateRenderingResource）= 3 つに割る板の端の幅が狂う
      （F1・F2・F3 のラン: 得点の紋 2,408 画素・HP 2,815 画素〔ランで出ない時あり〕・撃破の札 225 画素が形の外）
- [x] 直し = h4b_f4_brush.py（xgear.CCHudBrushFix）+ h4b_f4_log.py（取り直した回数を [CC-HUD4] へ）
- [x] 口 1 の箱 = 形の外へ出る（得点の紋 21 %・ほか 1〜7 %）→ 形の内の帯 3 本（h4b_f4_prep.py = H4MBand・xgear.CCHud4BlurBand）
- [x] F1・F2・F3・決め 1 = h4b_f_stage.py（xgear.CCHud4SkillK 1.30・CCHud4StoreK 0.75・CCHud4MarkV 1・CCHud4MarkPx 34・CCHud4TeamTone 既定 1）+ h4b_f_look_log.py
- [ ] ビルド → 撮る（形の外 = 背景の数・口 0 の陰性対照・見本と同じ場面の比べ）→ 差の表 → 批評役（陰性対照）→ ゲート → コミット
## 段 G・H
- [ ] 未着手
