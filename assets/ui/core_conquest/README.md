# assets/ui/core_conquest — UI の部品の置き場（docs/94）

- 発注表 = `docs/94_UI_Order_Sheet.md`。ファイル名は表の ID で始める（例 `U21_skill_assault_q.png`）。
- 群（Ric 2026-11-24 の置き場）:
  - `style`（U00 = 様式の見本）
  - `icon_skill`（スキル U21〜U35 = この直下）
  - `icon_skill/new_ability`（右クリック U46〜U50 = 役の印も兼ねる。docs/94 の `new/` は誤り）
  - `trait`（特性 U36〜U40）
  - `icon_status`（状態 U41〜U45）
  - `frame`（スキルの枠 U51 = `U51_frame_skill_new.png`・案 C = `frame/new_frame/` の同じ絵の写し）
  - `frame/new_frame`（🔴 Ric 2026-11-25 = ガラスの板 U81・U83〜U89・決着の帯 U72・U73・スキルの枠 U51。表と組み方 = docs/94 §2.8 の追記 2。置き場の表 = `style/UI_placement_sheet.png`）
  - `map`（地図 U61〜U65）
  - `misc`（その他）
- 🔴 撤廃（Ric 2026-11-24）: 古い枠（自機の板・得点の板・名札・警告の帯・ロール選択の札）と紋章は使わない。置き場に戻さない（受け入れの道具が「表に無い」で名指しする）。枠が要る画面は当面、試合と同じガラスの板（U81〜U89 は 2026-11-25 に届いた = 見え 6・`xgear.CCHudLook 6`）。決着の帯の前の絵（misc/ の U72・U73）は 2026-11-25 に消した = U72・U73 の ID はガラス版で生き返った。
- 置いたら: `py -3 -X utf8 tools/ui/xgear_ui_accept.py`（透過・欠け・大きさ・置き場を確かめ、まだ無い ID を並べる）。
- 🔴 はみ出しと要らない光（Ric 2026-11-25）: `py -3 -X utf8 tools/ui/xgear_ui_bleed.py --parts`（部品の段 = 生成物の芯の外に不透明度が残っていないか・ぼかしの形が芯の内か）/ `--screen <枚の置き場>`（画面の段 = 撮る口 7 の枚）。
- UE に入れる形へ整える = `py -3 -X utf8 tools/ui/xgear_ui_prep.py`（ready が content の前に回す）→ `_game/`（生成物・手で直さない）→ UE の content 25 が取り込む（表に無い部品の写しと取り込みは消す）。
- 透過 PNG。透過にできないときは真っ黒の単色の背景（CC が抜く）。字と数字は絵に入れない。
- 🔴 試合中の HUD の部品（Ric 2026-12-10・`XGEAR_HUD_match_parts_v2.zip`）: 置き場 = `hud_match/`（照準 `XGEAR_HUD_crosshair_{blue|red}_{役}.png` 10・印 `XGEAR_HUD_enemymark_{blue|red}_{役}.png` 10・体力の棒 `XGEAR_HUD_enemymark_hpbar_{blue|red}.png` 2・名前はそのまま）と `hud_match/_ref/`（置き方の見本 2 枚 = ゲームには入れない）。整える = 同じ `xgear_ui_prep.py`（群 hud_match・縮めない・照準は狙いの中心を板の真ん中へ）。印の部品は名前が enemymark だが、自分のパネルとキルログにも使う。口と確かめ = `tools/look/beta/tune5/REPORT_tune5_hud.md`。
