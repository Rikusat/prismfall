# assets/ui/core_conquest — UI の部品の置き場（docs/94）

- 発注表 = `docs/94_UI_Order_Sheet.md`。ファイル名は表の ID で始める（例 `U21_skill_assault_q.png`）。
- 群（Ric 2026-11-24 の置き場）:
  - `style`（U00 = 様式の見本）
  - `icon_skill`（スキル U21〜U35 = この直下）
  - `icon_skill/new_ability`（右クリック U46〜U50 = 役の印も兼ねる。docs/94 の `new/` は誤り）
  - `trait`（特性 U36〜U40）
  - `icon_status`（状態 U41〜U45）
  - `frame`（スキルの枠 U51 = `U51_frame_skill_new.png`・案 C）
  - `map`（地図 U61〜U65）
  - `misc`（その他）
- 🔴 撤廃（Ric 2026-11-24）: 古い枠（自機の板・得点の板・名札・警告の帯・ロール選択の札）と紋章は使わない。置き場に戻さない（受け入れの道具が「表に無い」で名指しする）。枠が要る画面は当面、試合と同じガラスの板（U81〜U89 が届いたら差し替える）。
- 置いたら: `py -3 -X utf8 tools/ui/xgear_ui_accept.py`（透過・欠け・大きさ・置き場を確かめ、まだ無い ID を並べる）。
- UE に入れる形へ整える = `py -3 -X utf8 tools/ui/xgear_ui_prep.py`（ready が content の前に回す）→ `_game/`（生成物・手で直さない）→ UE の content 25 が取り込む（表に無い部品の写しと取り込みは消す）。
- 透過 PNG。透過にできないときは真っ黒の単色の背景（CC が抜く）。字と数字は絵に入れない。
