# STATE — RI1 段 5a（ロール専用アイテム 5 つ・既定は切のまま）

依頼 = Rb 2026-12-26 15:3x（「RI1 段 5a」）。モデル = Fable 5.2。置き場 = `D:\xgear_tools\ri1s5a\`（台本 = `dev\`・確認部屋の台本 = `room\`）。
🔴 この文書は「止まった時に続きが分かる」ための控え = 数は報告 `REPORT_ri1_s5a.md`（まだ無い）に書く。

## いま（2026-12-26 20:05 ごろ）
- 枝 main・HEAD の C++ = ビルド **s5a_d6**（コミット 303a2a8a）。未コミットの変更なし。UE のプロセス 0。
- **動いている物** = ① 網の道具の自己試験（裏・出力 `D:/xgear_tools/ri1s5a/dev/na_selftest_d7.txt`・約 15〜20 分）② 実装の監査役 1 巡目（依頼文 `D:/xgear_tools/ri1s5a/dev/audit_impl1_brief.md`・返りは `tools/look/cc_final/net_audit_ri1_s5a_impl1.md` へ保存する）。**この 2 つが終わるまで UE を回さない・C++ の木と網の道具を書き換えない。**

## 済んだ物（A〜D）
- A（4 品を枠ごとの並びに）・B1〜B4（専用アイテム 5 つ・見え）・C（bot の買い方）= 前の区間でビルド・コミット済み（06c60cfb〜d0005768）。
- D（残っていた確かめ）= 測り終えた:
  - D-1 人 2 人の形（`gates/net_d1_two`）= 持ち主だけの欄が別の人に届かない（ほかの機体 8 機が 0）。🔸 敵どうしの人 2 人は未測定。
  - D-2 買うビットが届いた行 `[CC-RDM-IN]`（`net_d2_def`・対照 `net_d2_bug22b`）。
  - D-3 数え直しの後の V（前の形の再現 `net_d3_old` → 直した形 `net_d3_new`）。
  - D-4 試しの品 2 つを行ごと消した（台本 81 = 36 / 36・台本 80 = 68 / 68・壊す口 3・7・12 で ❌）。
  - D-5 ストアのはみ出し（道具 `tools/ui/xgear_ui_bleed_store.py`・`shot_d5d` と `shot_d5e` = 外の塊 0・陰性対照を名指し）。
  - 天蓋を同じ所で 2 回（`rt_d4_dome2` = 出の絵 2）・口 0 の同じ種 p（s5a_d4 で 行 50 / 50）。
- 道具と文書 = 網の道具に `n10_rdm_jam`・`n10_field_kinds`・台帳の注・docs/86 §6 の段 5a の行・DESIGN_ri1 §16.19 N・台帳 C-466 と C-472 の閉じ・RUNBOOK の BP239・BP242 の印・M の表の道具 `tools/net/xgear_rdm_m_table.py`。
- 確認部屋の台本 5 本（`tools/look/beta/ri1/room_s5a/` = `D:/xgear_tools/ri1s5a/room/` と同じ）と、開発の版だけのリグ（`rdm:<相手>:use / role / halve`・`sen:<前>:<右>`）。画面の外で試した = ③（`rt_d5_kit`）・④（`rt_d6_bea`）・⑤（`rt_d6_sen`）・①（`rt_d6_pan`）とも落ちる機体 0。

## 残り（この順）
1. 自己試験の結果を読む（`na_selftest_d7.txt` の最後 = 「rc=0」と 🔴 0 行）。🔴 が在れば道具を直してもう一度。
2. 監査の返りを保存 →「直してから」は直す前に計器で再現 → 直す → ビルド → コミット → 必要なら 2 巡目（新しい役）。
3. 最後のビルドで回帰とゲート（1 回の呼び出しに 1 本・前景・前にプロセス 0）:
   - 同じ種 8 本 `bash tools/look/beta/ri1/scripts/g5a.sh <札> det <g|j|l|m|n|o|p|q>`
   - 台本 80（`rt.sh <札> 60 "xgear.CCRi 24, xgear.CCRuleTest 80"` の形 = `bug1.sh 0`）・台本 81（`bug81.sh 0`）・壊す口（80 = 1〜14・81 = 15〜19・21・23 ほか）
   - 入口 `entry`・導線 `flow`・形 A `forma`・チーム撃破 `teamkill`・出荷のコンパイル `ship`・盤面 B `cck`（約 22 分）・HUD の画素 `shot day / night / resp`
   - 形 A での専用アイテム（戻しの数・通信量）・重さの A-B-A（置く物 2 つを出した場面）
4. 8 本の束 `g5a.sh <札> botk1 63 <1〜8>` → `py -3 -X utf8 tools/net/xgear_rdm_m_table.py <server.log × 8> --out …`。
5. 確認部屋 5 行（BP244〜BP248）= RUNBOOK に足す → 最後のビルドの窓で CC が同じ順に押す（`pwsh -NoProfile -File tools/look/beta/ri1/scripts/room_hold.ps1 -Tag <札> -Cmds '<命令>' -At "…" -Hold "36:down:3;37.6:up:3;40:tap:V;…" -Root D:\xgear_tools\ri1s5a`）。
   - 命令の形 = `xgear.Shell 0, xgear.CCMatch 1, xgear.CCPreSec 3, xgear.CCBots 0, xgear.CCMoveKind 1, xgear.CCRi 56, xgear.CCRole <N>, xgear.CCRdmStart 60000, xgear.CCRoleScriptFile D:/xgear_tools/ri1s5a/room/s5a_<品>.txt`
   - ロール = ① パネル 2 / ② 防御崩し 0 / ③ キット 1 / ④ ビーコン 4 / ⑤ センサー 3。
6. 報告 `tools/look/beta/ri1/REPORT_ri1_s5a.md`・HANDOFF・台帳 docs/59・記憶・`_archive` の片付け（`py -3 -X utf8 tools/xgear_archive_clean.py list` → `delete`）・相談役 → Rb へ報告。

## 守る線（この回）
- 既定は入れない（口 32 は切のまま）。基準（同じ種・HUD の画素・世界の見え）は取り直さない・登録しない。
- Rb の docs（78・91・94・96・100・101・102）に書き込まない。
- C: の余りが 15 GiB を下回りそうなら止まって聞く（いま 約 28.5 GiB）。

## 報告に書く事の控え（忘れない）
- 推しで進めた物: D-3 の直し（戻し方 = `RdmReset` の `bPrevRdmUse` を `false` へ）・bot は 0.8 秒の長押しを通らない・加速パネルは先読みしない・補修キットの「割れた節は分母に入れない」・センサー 1 人 1 つ・確認部屋 ③ は押す物なし（台本が E / Q を押す）。
- Rb が決める事: DESIGN_ri1 §16.19 M の 9 つ + センサーの価値（bot の 1 試合で「センサーが決めた延べ 0」）。
- ロールの乗り換えの道が 3 つ残っている（`ServerRequestRole`〔倒れている間は通る〕・bot の `WantRole`・`xgear.CCBotSwap` の既定 1）。
- 誤りと訂正: D-4 の順（先に消した）・壊す口 22 の対照の空振り（欄が機体ごとだった）・比べる道具が bot の行を数えた・はみ出しの道具の 1 回目（交互に撮って世界の揺れを拾った・砂時計の印の箱が決め打ちの幅）・自己試験 121 / 125（1 つの破りに知らせ 2 つ）・確認部屋の台本で仮の相手が盤面の縁から落ちた。
- 未測定: 敵どうしの人 2 人・R の画面と飛ぶ動きの途中のはみ出し・1920 × 1080 のほかの大きさ。
