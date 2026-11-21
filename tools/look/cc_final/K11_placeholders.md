# K11 — 仮の物の一覧（CORE CONQUEST・段 7 で作った下書き / 段 8 で実物と突き合わせる）

docs/90 K11:「仮の音・仮の印・仮の形・仮の書体を一覧にして報告」。ここに載る物は**遊べるが、出す前に差し替える物**。

| 類 | 何が仮か | 今の物（出どころ）| 差し替えの口 |
|---|---|---|---|
| 音 | 33 個すべて = コードで合成した仮の音（参照の音は読んでいない = docs/88 §0）| `tools/ue/cpp_src/XGear/XGearCCSound.cpp` の表（下に名前）| 同じ名前の音の資産を置けば表の行を差し替え。質は Ric の耳で決める |
| チームの印 | 頭上の印（味方 ◇ / 相手 ▽・役の字）・機体の縁の光・名札と体力の棒の色 | docs/89 §6・`XGearCCHUD.cpp` | Ric の旗のデザインが来たら差し替え（docs/89 §6）|
| 役の印 | 役の字（突 盾 癒 探 幻）= 1 字の仮の印（批評役 = 役が 1 字でしか分からない）| `XGearCCHUDLook.cpp` の LookRoleGlyph | 役の紋章の絵が来たら差し替え |
| スキルの印 | 15 個 = 線で描いた仮の絵 | `XGearCCHUDLook.cpp` の SkillGlyph | 印の絵（UI の材のテクスチャ）が来たら差し替え |
| 効果 | Niagara の 32 個 = エンジンの雛形（DirectionalBurst ほか）から組んだ仮の効果。スキル 15 個ごとの専用の効果は無い（共通の形）| `tools/ue/22_build_cc_vfx.py` → `XGearCCVfxBuild.cpp` の表 | 表の行を差し替え（content の工程で作り直し）|
| 形 | 追尾ドローン = 仮の形 / 可動橋の残りの仮の形（docs/89 の残り表）| `XGearCCDrone.cpp` ほか | 資産の発注（docs/81）|
| 書体 | HUD = 欧文 Roboto（エンジン同梱）+ 日本語 `Content/XGearFonts/XGearJP.ttf`（OFL・`OFL.txt` 同梱）か、無ければエンジン同梱の DroidSansFallback | `XGearCCCfg.cpp` の HudFont・`xgear.CCHudFont` | 出す前に書体と利用条件（OFL）の同梱を確かめる = 段 8 |
| 名前 | bot の名前 10 個（VESPER ほか）| `XGearCCGameMode.cpp` の BotNames | 名前の表 |

## 音の名前（33）

shot_assault 主射撃（アサルト）/ shot_defender 主射撃（ディフェンダー）/ shot_support 主射撃（サポート）/ shot_operator 主射撃（オペレーター）/ shot_jammer 主射撃（ジャマー）/ hit_dealt 当てた / hit_taken 当てられた / kill 撃破 / killed 倒された / crystal_grow 壁・天蓋 生える / crystal_break 壁・天蓋 割れる / beam_repair ビーム（リペア）/ beam_stun ビーム（スタン）/ stunned 麻痺 / scan スキャン / drone ドローン / decoy_out 分身 出る / decoy_pop 分身 割れる / sealed 封印 / rush 突進 / impact 衝撃 / ray_warn レイ 前触れ / ray_land レイ 着弾 / boost ブースト / cap_tick 制圧 進む / cap_taken 制圧 取った / cap_lost 制圧 取られた / endgame_warn 終盤の予告 / bridge 橋 / countdown 秒読み / win 勝ち / lose 負け / confirm 画面の決定
