# RI1 段 4 の状態（途中で止まった時にここから続ける）

依頼 = Rb 2026-12-25 17:1x「RI1 段 4(財布・買う仕組み・ポーチ・並び)」。報告 = `REPORT_ri1_s4.md`。

## 今（2026-12-26 01:30 ごろ）= **済んで止まった・Rb の判定待ち**

- 終わりのビルド = **s4q**（C++ = 62e6749b）。A・B・C 済み・ゲート全部通った（報告 §5）・網の監査 5 巡（3・4・5 巡目 = 通す）。
- 確認部屋 = `RUNBOOK_Ric.md` の BP238〜240（CC が窓で 1 回ずつ開いた = `D:/xgear_tools/ri1s4/room_bp238`・`239`・`240`）。
- UE のプロセス 0・裏のジョブ 0・未コミット 0（触らない未追跡 = `concept/ref/CORE_CONQUEST/RMB_in_U51C_A4 - コピー.png`・`tools/look/cc_final/s5/*.jsonl`）。
- 口 16 は既定で切。基準（同じ種 z5・HUD の画素・世界の見え）は取り直していない・登録していない。
- C: の余り 約 19.4 GiB（線 15）・D: 約 1,806 GiB。`_archive` は片付けた（15 フォルダ・0.73 GiB）。

## 次（Rb の判定の後）

- 段 5（ロール専用アイテム・既定を入れる・基準の取り直し 1 回）= **依頼が来てから**。コードは書いていない。
- 段 5 の前に = 台帳 C-465（通信量の類ごとの計器）・C-466（V の押しっぱなし）・C-469（仮の見えの気づき）・試しの品 2 つを行ごと消す。
- Rb が決める事 7 つ = 報告 §2。

## 道具と置き場（段 5 でも使う）

- 台本 = `D:/xgear_tools/ri1s4/dev/`（`bld.sh`・`rt.sh`・`sh.sh`・`netA.sh`・`w5.sh`・`cc.sh`・`fr.sh`・`bw.py`）。リポジトリ = `tools/look/beta/ri1/scripts/g4.sh`・`room_hold.ps1`・`bw_table.py`。
- 🔴 余りの門は札の頭で見込みを決める: 重さの撮り = `sh<数字>…`・場面の撮り = `w…`・窓 = `room_…`（`tools/xgear_job.py` の表 `DISK_NEED`）。分からない札の撮りは 5.0 GiB で断られる。
- 形 A の残高のリグは `after:31`（人が入る前は空振り）。サーバーの命令に試合の行（`xgear.CCMatch 1, xgear.CCPreSec 3, xgear.CCBots 0|1, xgear.CCMatchSec 400`）を自分で書く。
- 道具: `tools/net/xgear_net_audit.py`（自己試験 98 / 98・約 10 分）・`xgear_rdm_stats.py <server.log>`・`xgear_rdm_store_check.py <ue.log>`・`xgear_ritest_check.py <ue.log> <台本> <数>`。
- 前の梱包 3 つ = `D:/xgear_tools/dist1_old/`。
