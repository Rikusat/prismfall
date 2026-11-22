# assets/ui/core_conquest — UI の部品の置き場（docs/94）

- 発注表 = `docs/94_UI_Order_Sheet.md`。ファイル名は表の ID で始める（例 `U21_skill_assault_q.png`）。
- 群: `style`（U00）/ `icon_role`（U11〜U15）/ `icon_skill`（U21〜U40・U46）/ `icon_status`（U41〜U44）/ `frame`（U51〜U55）/ `map`（U61〜U65）/ `misc`（U71〜U73）。
- 置いたら: `py -3 -X utf8 tools/ui/xgear_ui_accept.py`（透過・欠け・大きさ・置き場を確かめ、まだ無い ID を並べる）。
- 透過 PNG。透過にできないときは真っ黒の単色の背景（CC が抜く）。字と数字は絵に入れない。
