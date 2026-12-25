# RI1 段 4 の状態（途中で止まった時にここから続ける）

依頼 = Rb 2026-12-25 17:1x「RI1 段 4(財布・買う仕組み・ポーチ・並び)」。報告 = `REPORT_ri1_s4.md`（締めで書く）。

## 今（2026-12-25 21:00 ごろ）

- HEAD = 98e7c047（push 済み）・ビルド **s4m**。
- 済み: A（前の梱包 3 つを D: へ・置き場を D: に）/ B（スキャンの印にシールド・監査 1 巡目の直しまで）/ C のビルド 1〜3（薄い 1 枚・規則・HUD と手元の入力）/ 道具 2 本（`tools/net/xgear_rdm_stats.py`・`xgear_rdm_store_check.py`）/ docs/86 §6 の行。
- 動いている物: 網の監査役（2 巡目・差分 `50232c83..HEAD`）= 返りを `tools/look/cc_final/net_audit_ri1_s4_2.md` に保存する。**役が動いている間は UE を回さない**。
- 当てる前の下書き（D:/xgear_tools/ri1s4/dev/）: `d_design_reply.py`（設計の監査への受け方 F-1〜F-11）・`d_design_L.py`（設計書 §16.17 の L）。

## 残り（順に）

1. 監査 2 巡目の返り → 保存 → 直し（直す前に計器で再現 → 直した後に同じ計器）→ 監査役へ戻す。
2. ゲート（終わりのビルドで・1 回の呼び出しに 1 本）:
   - 規則の台本 80: `bash D:/xgear_tools/ri1s4/dev/rt.sh <札> 50 "xgear.CCRuleTest 80, xgear.CCRi 24, xgear.CCRdmTest 1"` = 36 / 36
   - 実キーのリグ: `rt.sh <札> 45 "xgear.CCRi 24, xgear.CCRdmTest 1, xgear.CCRdmStart 43000, xgear.CCRigKillHumanOnce 31, xgear.CCStoreRigKeys 5:2:0.1/6:2:0.1/7:2:0.1/8:2:0.1/9:1:1.2/11:1:1.2/13:1:1.2/15:v:0.1/16:3:1.2/18:r:0.1/18.5:m20/19:l:1.2/21:m23/21.5:l:1.2/23:esc:0.1/24:1:0.5/25:esc:0.1/25.3:1:1.2/27:esc:0.1/28:1:1.2/32:r:0.1/32.5:m22/33:l:1.2/35:esc:0.1"` → `py -3 -X utf8 tools/net/xgear_rdm_store_check.py <ue.log>` = 10 / 10
   - 形 A: `netA.sh <札> 95 "xgear.CCMatch 1, xgear.CCPreSec 3, xgear.CCBots 0, xgear.CCMatchSec 400, xgear.CCJoinNoFree 1, xgear.CCIdleFwd 0, xgear.CCRi 24, xgear.CCRdmTest 1, xgear.CCVfxDo after:22:rdm:me:hash:43000, xgear.CCRigKillHumanOnce 50" "xgear.CCRdmRigHold 30:1.5:1/33:1.5:3/36:1.5:64/39:0.2:v/41:1.5:63/44:1.5:2/52:1.5:63/62:1.5:3"` → `xgear_rdm_stats.py <server.log>`・手元の `[CC-STORE-NET]` = ほかの機体 0
   - 同じ種 8 本（口 0 = 基準 z5）: `bash tools/look/beta/ri1/scripts/g4.sh <札> det <g|j|l|m|n|o|p|q>`
   - `g4.sh <札> entry|flow|forma|teamkill|ship`・`g4.sh <札> cck`（約 22 分）
   - HUD の画素: `g4.sh <札> shot day 80`・`night 80`・`resp 80` → `py -3 -X utf8 tools/xgear_cc_hudfreeze.py --check --day … --night … --resp …`
   - 世界の見え: `py -3 -X utf8 tools/xgear_job.py start wfz_<札> --dir D:/xgear_tools/ri1s4 -- py -3 -X utf8 tools/xgear_cc_freeze.py --capture` → `--check`（登録しない）
   - 重さ: `bash D:/xgear_tools/ri1s4/dev/w5.sh <札> xgear.CCRi 8:24:8:24:8`（ストアの見えの A-B-A）
   - 通信量（C-463）: 形 A・bot の試合・口 7 と 口 31 + 人が買う → `py -3 -X utf8 D:/xgear_tools/ri1s4/dev/bw.py <client.log>`
3. 確認部屋 3 行（BP238〜240）= RUNBOOK_Ric.md に足し、同じ行を窓で 1 回 開く（`tools/look/beta/ri1/scripts/room_hold.ps1`・キー 1・2・3・R・V・ESC・LMB・`秒:at:0.41x0.46` を足した）。
4. 締め: `_archive` の片付け → `REPORT_ri1_s4.md` → HANDOFF・台帳 docs/59・記憶 → コミットと push → 相談役 → Rb への返事。段 5 のコードは書かない。基準は取り直さない・登録しない。

## 置き場

- ゲートと撮り = `D:/xgear_tools/ri1s4/`（台本 = `dev/`）。同じ種と bot のログは `C:/xgear_tools/s5/batch`。
- 前の梱包 3 つ = `D:/xgear_tools/dist1_old/`（記録 `moved_20261225_171001.txt`）。
