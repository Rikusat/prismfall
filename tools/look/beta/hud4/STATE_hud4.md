# HUD4 の作業の状態（Ric 2026-12-14「tune9 段 2 の判定と次の作業」）

依頼の正 = docs/78 §5z-37・docs/94 §2.15〜2.18・docs/100 §8.9・§9.6・§9.7・各 zip の README と layout.json。
順 = 段 A HUD4 → 段 B ストアのガワ → 段 C リスポーン待ち → 段 D 作戦会議 → 段 E（分身の後退・30 cm の戻しの名指し）。
各段の終わり = 見本と同じ場面・同じ解像度の比べの画（左 = ゲーム・右 = 見本）+ 差の表（意図した差 / 直す差 → 直す差 0）+ 記憶の無い批評役（Opus）の目隠しの採点（崩した陰性対照 1 枚）→ コミット + push → 次へ。

## 0. はじめ（済み）
- 段 2 の片付け = 監査 s2b の空欄（陰性対照・ゲート）・t9_2h の落とし口の行・監査役の N-11 の送りの線 4 → 6 KB/s（Ric の指示）・Ric の docs 78 / 94 / 100 = コミット 1ebf51bb。
- メモリの見張り: 前の 20261213_t9 を止めた（stop の札）→ 新しい見張り = `C:/xgear_tools/monitor/20261214_hud4`（裏の作業 b6qnr6fz3）。ジョブの前のメモリの門 = `tools/look/beta/tune8/scripts/mem_gate.py`（前と同じ）。
- 部品 = `C:\xgear_tools\incoming\` の zip 6 つ → `C:/xgear_tools/hud4_in/<zip の名前>/`（1 つずつ空の置き場へ展開・パスの検査つき）。
- 受け入れ = `tools/look/beta/hud4/scripts/h4_accept.py`（寸法・透過・端の欠け・層のそろい・layout.json の 2 倍）→ 217 枚・🔴 9 枚 = 全部 framed/（見本の画・ひし形の頂点が画の端 = ゲームに入れない）・layout.json 61 行とも 2 倍で一致・manifest の item_slot 3 つの size は v1 の数（画 142 × 149 が正 = README の v2 の直し）。一覧の画 = `C:/xgear_tools/hud4_in/sheets/`。
- 書体: Noto Sans JP（= Noto Sans CJK の日本語の版・SIL OFL・assets/fonts/）と Chakra Petch（SIL OFL・assets/fonts/cand/chakrapetch/）は在る = 足さない。
- 見本の画に焼き込まれた棒の中身: ally_list4（青 4 本）・ally_row（青）・player_panel（緑・青）= 整える時に抜き、溝の箱を測ってゲームが中身を描く（HUD3 の制圧の棒と同じ）。respawn_ring_fill は弧の見本 = 使わない（弧は UE）。purchase_strip は使わない（Ric）。

## 1. 決め（推し）
- 口: `xgear.CCHud4` 1 = HUD4（既定）/ 0 = HUD3（前のまま・消さない）。HUD4 は HUD3 の配置の上で部品を替える。
- すりガラス = 層（下から）景色 → mask の所にすりガラス → glint → parts（線）→ 字。数の口（README の既定）= ぼかし 6 px（1672 幅）・白の混ぜ 6 %・#0A0E16 を 18 %・縁の照り 55 %・斜めの反射 5 %・字の影 0。
- 後ろのぼかしの作り = 2 つを作って ms で選ぶ:
  - 1 = 部品ごと（Slate の MakePostProcessBlur を板の内の箱に 1 つずつ）
  - 2 = 1 枚（Slate の post buffer = SPostBufferUpdate で試合の画を 1 回写してぼかす → 材が画面の座標で読み、mask の形で切り抜く。UE 5.7 の `Slate.CopyBackbufferToSlatePostRenderTargets`・`/Engine/EngineResources/SlatePost0_RT`・ぼかしの係 = USlatePostBufferBlur の子）
- 置き場（リポジトリ）: assets/ui/core_conquest/hud4/（parts_v2）・hud4_items/・hud4_logo/・hud4_store/・hud4_respawn/・hud4_meeting/。UE の絵の名前 = T_CC_H4_*（線）・_mask・_glint・_red / H4L_（ロゴ）/ H4I_（品）/ H4S_（ストア）/ H4R_（リスポーン）/ H4M_（作戦会議）。

## 2. 進み
- [ ] 段 A: 整える（xgear_ui_prep.py の hud4）・取り込み（25_import + 材 Glass4 / Glass4P）・C++（板の種類 9・HUD4 の描き・ロゴ・ストアの枠と絵・名札・撃破の札）・見本の場面の口・比べの画・差の表・批評・ms・ゲート
- [ ] 段 B ストアのガワ
- [ ] 段 C リスポーン待ち
- [ ] 段 D 作戦会議（入口のゲートの行を直す・理由を書く）
- [ ] 段 E 分身の後退・30 cm の戻しの名指し（直すかは Ric）
- [ ] REPORT_hud4.md・RUNBOOK の BP・一言で報告して待つ
