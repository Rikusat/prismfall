# 日本語の書体 — 候補と使用条件（段 6 ④-f・2026-11-20）

入れた物 = **欧文 Roboto-Regular + 日本語 DroidSansFallback（どちらもエンジン同梱）** を CC の HUD の書体として 1 か所（`XGearCCCfg::HudFont`）に明示した。
大きさは前と同じ（エンジンの小さい書体の 10）。前は日本語がエンジンの暗黙の代わりで同じ DroidSansFallback から出ていた = 見えは変わらない（導線の枚で確かめた）。
差し替えの口 = `<UE のプロジェクト>/Content/XGearFonts/XGearJP.ttf`（か `.otf`）を置けば、日本語はその書体になる（コードは変えない）。`xgear.CCHudFont 0` = 前の形。

| 候補 | 使用条件（書体の中の name 表で確かめた物は ✔） | 再配布 | メモ |
|---|---|---|---|
| **DroidSansFallback**（入れた） | ✔ Apache License 2.0（name 13・14） | ○ | エンジン同梱 3.9 MB。字形は素朴（ゲームの文字としては弱い） |
| **Noto Sans JP**（推し・差し替え先） | ✔ SIL Open Font License 1.1（この PC の `C:\Windows\Fonts\NotoSansJP-VF.ttf` = 9.6 MB） | ○（OFL の文面を同梱・書体だけを売らない） | 🔴 この PC の物は**可変書体で既定の太さが 100（Thin）**。UE が可変書体の太さを選べるかは未確認 = 置くなら**静的な Regular（400）の 1 本**が要る（Google Fonts の static の物 = 外から取ってくる = Ric の判断）。5 MiB を超える = git に入れず台帳へ |
| Source Han Sans（源ノ角ゴシック） | SIL OFL 1.1（Adobe） | ○ | Noto Sans CJK と同じ字形の別名 |
| M PLUS 1 / M PLUS 2 | SIL OFL 1.1 | ○ | 丸みのある現代的な形（ゲーム向き）。外から取ってくる |
| BIZ UDPGothic（Google Fonts 版） | SIL OFL 1.1 | ○ | 読みやすさ（UD）重視。🔴 **この PC の `C:\Windows\Fonts\BIZ-UDGothicR.ttc` は Microsoft の同梱品**（✔ name 13 =「Microsoft supplied font … as permitted by the license terms … of the Microsoft product」）= **再配布できない**。使うなら Google Fonts 版を別に取る |
| Windows の書体（游ゴシック・メイリオ・MS ゴシック） | Microsoft の使用許諾 | ✕ | ゲームに入れて配れない |

決めること（Ric）: 差し替え先を Noto Sans JP（推し = 字の多さと太さの揃い）にするか。する場合は静的な Regular の 1 本を取ってきて置き場へ（台帳に記録・git の外）。
