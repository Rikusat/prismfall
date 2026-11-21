# 網の監査 — 完成フェーズ 段 8（`e25f68f..919775e` の cpp_src 11 ファイル・+54 / −22 = p186・p187）

（監査役 = 記憶の無い新しい役・`.claude/agents/xgear-net-auditor.md`・読むだけ。役はファイルに書けないので、親が報告の本文を保存した。答えは末尾の「答え」節。）

- 監査役: `.claude/agents/xgear-net-auditor.md` の決まりに従った（記憶の無い役・読むだけ）。2026-11-22。
- 読んだ差分: `git diff e25f68f HEAD -- tools/ue/cpp_src`（11 ファイル全部）と周りのコード。読んでいる間に HEAD は 8e4eb54（記録だけのコミット）へ進んだが、cpp_src と台帳は差なし = 下の行の番号は 919775e のコードの物。
- 読んだ証拠（Grep / Read で読むだけ）: `C:\xgear_tools\s5\batch\{c_decoy6,c_trail06,y_det,y_lvl_01}\*\server.log`・`C:\xgear_tools\s8\formA1\{server.log,client.log,net_run.txt}`・`REPORT_stage8.md`（§7 まで）・`net_audit_stage7b.md`・`docs/86` §6・`docs/78` §5m。

```
結論: 通す（破っている 0 件）。既定の値のままなら、読みで見つけた決まりの破りは無い。
      候補の口 xgear.CCDecoyPopHits > 1 は、既定にする前に直す物が 1 件（A-1 = 撃った本人だけに「分身」が分かる）。判断できない 3 件・後で 8 件。
道具: 全 21 行が線の内（CC のファイル 51・口 5・複製の変数 67）・赤の行 0。--selftest = 陰性対照 33 / 33 を名指しした
```

## 破っている（直してから）
なし。

## 既定にする前に直す物（候補の口・既定では起きない）

**A-1（N-10）`xgear.CCDecoyPopHits` > 1: 割れない当たりは、撃った本人に何も返さない = 1 発目で分身と分かり、分身は残る**

読んで確かめた事:
- 割れない当たりは 0 を返す（`XGearCCRules.cpp:267`）。
- 撃った本人への知らせは全部「返り > 0」の中に在る: 弾 = `XGearCCCombat.cpp:251-255`（`ClientHit`）・爆風 = `:65`・当てた敵の HP の棒 = `XGearCCRules.cpp:309`（`SendFoeHP` は分身の return の後ろ）・奥の手のたまり = `:284`。
- 本物に当てると届く物 = 当たりの印 0.25 秒・数字・`SrvHits`（`XGearCCPawn.cpp:1729-1735`）・HP の棒 2 秒（`:1738-1741`）。分身の「割れない当たり」では 0。
- サーバーの弾は分身の所で消える（`XGearCCCombat.cpp:281`）。
- = 既定（1）は同じ当たりで分身が消えるので「分かった時には無い」。N > 1 は「分かった後も N − 1 発ぶん残る」。docs/86 §6 の「敵には本物と同じ形で届く」の外。Ric の判定 §5m-1 と同じ類。
- `[CC-DECOY-REP]` は複製の欄だけを比べる = 届かない口は見えない。`c_decoy6` の「名札の欄の違い = —」は、この件の証拠にならない。

推測（読み切っていない）:
- 撃った人の画面で見せ弾がどう見えるか（計器は在る: `[CC-SHOT] … 手元で敵に当たって見えた N・サーバーから届いた当たり M`）。
- 破甲の弾は返り > 0 のときだけ破甲を付ける = 割れない分身には付かない（状態の旗は全員に届く = 2 つ目の手掛かりになりうる）。
- bot は「当たりの知らせが来ない」を読まない（`XGearCCBotEye.cpp:252-266`）= `c_decoy6` の数（点差 163 → 98）は「撃っても分からない相手」での数。人が相手なら分身の価値はこれより小さい見込み。

直し方（既定にする日）: 割れない当たりにも本物と同じ知らせを返す（分身に仮の HP・`ClientHit`・`ClientFoeHP`・破甲を本物と同じ道で。成績と奥の手には入れない）。確かめ = 形 A で人がジャマーの分身を撃つ台本・クライアントの `[CC-SHOT]`。

## 守っている（新しく足された物の全部）

| 番号 | 物 | どこで守っているか |
|---|---|---|
| N-17・N-6 | p186 巡回の向きの既定 `xgear.CCBotPatrolDir 1` | 入れるのは回す役（`XGearCCBots.cpp:176-180`）。元 = 先に付けた同じチームの bot の数。頭は覚えから読むだけ（`XGearCCBotBrain.cpp:516・548`）。🔴 bot の動きは設計どおり変わる。証人 = `c_decoy6/s001_c0/server.log:1257-1272`（両チームとも 2 機ずつ）・`s8/formA1/server.log:1283-1290` |
| N-17・N-3 | p187 段の幅 `xgear.CCBotLevelGapK` と `MakeParams(Level, GapK)` | cvar を読むのは回す役（`XGearCCBots.cpp:163`）。頭は引数で受けるだけ（`XGearCCBotBrain.cpp:414-426`）。呼ぶ所は 1 つ。段 1 は `T[1] + 0 × K` = 表の値そのまま。道具 `n17_*` = 0 |
| N-1 | `[CC-BOT] 強さの段の幅` の行 | `XGearCCBots.cpp:194`。サーバーの記録だけ |
| N-1・N-7・N-10 | p187 `xgear.CCDecoyPopHits`（既定 1）・`DecoyHitN`・`DecoySoakN` | 書くのはサーバーの `ApplyDamage` だけ（`XGearCCRules.cpp:264-271`）。既定は前と同じ道。複製しない。証人 = `y_det`（割れずに受けた 0）・`c_decoy6`（30〜101）。N > 1 = A-1 |
| N-1・N-5 | p187 `xgear.CCTrailRespawnK`・`CCTrailGap`・`TrailRespawnN` | `XGearCCRules.cpp:353-355`。既定は前と同じ。HUD の秒読みは持ち主だけに届く `NetSkill.RespawnAt` を読む（`XGearCCHUDLook.cpp:542`）= 手元の定数を使わない。bot の目も `RespawnInOf`。= 口を入れても HUD・bot と食い違わない。証人 = `c_trail06`（短くした 11〜29）|
| N-1・N-5 | p187 `xgear.CCEndgameScoreK` | `XGearCCRules.cpp:477-478`。既定は前と同じ。HUD は届いた点だけを描く。🔴 既定でない値は未測定 |
| N-1 | 計器 `[CC-RULE8]` | `XGearCCRules.cpp:209-210`。サーバーの `EndMatch` の記録だけ |
| N-10 | p186 `ECVF_Cheat` 8 つ | 8 つとも差分に在る。既定の値は変えていない。効き目 = D-1 |
| N-8・N-11・N-12 | 口と複製 | 新しい口 0・新しい `DOREPLIFETIME` 0。通信量の形は同じ |
| N-3・N-4・N-9・N-14 | 運動 | `XGearCCMovement.*`・`XGearCCPawn.*` は差分に無い |
| N-13 | 既定の形 A | `C:\xgear_tools\s8\formA1`（✅・往復 100 ms ±10）。p187 のビルドである事は `server.log:1284`・`:2266` で確かめた |
| N-15・N-16 | 共通の部品・着地 | 変えたのは `XGearCC*` だけ |

- 「p187 は既定で `z_det_a` と 50 / 50 行 同じ」は REPORT の申告。監査役は比べていない。

## 判断できない

**D-1（N-10）`ECVF_Cheat` が口を閉じる事の証人が無い**: 在る証拠は「開発の版では効く」（`z_sideswap` の `[CC-SIDE]`）だけ。旗が出荷の構成（Shipping）でだけ効くかどうかは確かめていない。要る情報 = 出荷の構成のビルドで 8 つを打って退けられたログ、またはエンジンの `DISABLE_CHEAT_CVARS` の行と出荷に使うビルドの構成の名前。

**D-2（N-13）候補の口を入れた形 A が無い**: `c_decoy6`・`c_trail06` はサーバーだけの束。A-1 は撃った人のクライアントにしか出ない。要る情報（既定にする前）= `xgear.CCDecoyPopHits 6` の形 A（クライアントの `[CC-SHOT]`）・`xgear.CCTrailRespawnK 0.6` の形 A（クライアントの復帰までの秒がサーバーと合う事）。

**D-3 `xgear.CCEndgameScoreK` は 1.0 以外で 1 回も走っていない**（読みでは HUD と食い違わない）。

## 後で

- **L-1** `CCDecoyPopHits` の「当たり」の数え方が物によって違う（`ApplyDamage` の呼び出しの回数 = 張り付いたドローンは毎回り・突進は 1 回・散弾は弾ごと・爆風は 1 回）。直すなら、ダメージの量で数える。
- **L-2** `DecoyHitN` は割れた時にしか消さない（寿命・本物と一緒に消えた分身の行が残る・弱い参照なので取り違えは起きない）。
- **L-3** `CCEndgameScoreK` は 1 つ目の点の枝だけ（争奪の枝 `xgear.CCContestMajorityK` には掛からない）。
- **L-4** `[CC-RULE8]` は切る前の値を書く（効くのは Clamp 後・倍率 > 1 でも「短くした回数」と数える）。
- **L-5** 既定にする日の HUD と docs（R-3・CLAUDE.md §2.1）: 負けている側の復帰が短い事・終盤の点の倍率は画面のどこにも出ない = 規則にするなら docs/89 と HUD に書く。
- **L-6** `ECVF_Cheat` を足す候補（位置は元から配っている = 決まりの内）:

| 口 | 読んだ事 | 手元で変えると |
|---|---|---|
| `xgear.CCNetAutoFire`（`XGearCCSimStat.cpp:39`）| `XGearCCPawn.cpp:1641-1658` = 手元の入力の道。射程の内のいちばん近い敵の中心を狙って撃つ・見通しを見ない | 自動照準 |
| `xgear.CCNetAutoSkill`・`CCNetAuto`・`CCRoleReq`・`CCRoleReqAt` | 手元の台本 | 得は小さい。試しの口 = 一緒に閉じる |
| `xgear.CCCamArmK`・`CCCamHeight`・`CCCamPitch`・`CCCamFov`・`CCRoleCamK`・`CCCamCollide` + 命令 `xgear.CCCamApply` | 上限なし。見通しの門は 2 つともカメラの位置から引く | カメラを上げる・壁を抜く = 壁の向こうの敵に頭上の印と効果が出る。閉じるか、幅を切る |
| `xgear.CCKitHide`・`CCKitParts` | 描かないだけ・当たりは変えない | 遮蔽・壁を描かない = 向こうの機体が見える |
| `xgear.CCTabAll`（サーバー）| 「分身を見分けられる版」| 陰性対照 = 同じ類 |

  - サーバーの側の陰性対照と規則の口は、離れたクライアントからは効かない。親（リッスン）に離れた人が繋がる形で出荷するなら、親が全部を変えられる = 出すなら「`xgear.CC*` は許可表の外を全部閉じる」が早い。
- **L-7** 古い注: `XGearCCBots.cpp:30`「既定で変えたのは乱数の種の混ぜだけ（巡回の向きは測って原因でなかった）」= p186 の後は違う / `XGearCCRules.cpp:271` の末尾の注「1 回当たると割れる」= 候補の口を入れると違う。
- **L-8** `xgear.CCBotLevelGapK 1.0` =「前の表のまま」は読み（走らせた証拠は無い）。

## 台帳に足す行
無し（新しい口 0・新しい複製の変数 0・`budgets` は動かない）。

## 申告（役）
- 決まりの許可の外の命令: Bash で `cd "<リポジトリ>" &&` を 3 回。`git diff --stat` に `&& echo` を 1 回。`C:\Program Files\Epic Games` への Glob を 1 回（時間切れ・何も読めていない）。
- 書き込み・UE・ビルド・ゲートは 0 回。
- 読み切っていない物: `XGearCCBoardView.cpp` の 48 口のうち説明だけ読んだ物・`xgear.CCFxLook`・`CCHudLook` の 0 / 1 の古い見えの道・`XGearCCMovement.cpp` の 18 口と `XGearCCCfg.cpp` の運動の口・`XGearCCGameMode.cpp` の口の中身・分身の状態の旗の更新・見せ弾の当たりの描き方。

---

## 答え（親・2026-11-22）

コードは変えていない（最後のゲートを通ったビルド = p187 のまま）。

| 指摘 | 答え |
|---|---|
| **A-1** `xgear.CCDecoyPopHits` > 1 は撃った本人に分身と分かる | 既定は 1 のまま（Ric の判定 = 数の既定は変えない）。`REPORT_stage8.md` §3.1 と `REPORT_completion.md` に「この候補は、既定にする前に直す物が在る（撃った本人に当たりの知らせが来ない = 1 発目で分身と分かる）・`c_decoy6` の数は、撃っても分からない相手（bot）での数」と書いた |
| **D-1** ECVF_Cheat の証人 | 出荷の構成のビルドは、この PC では作っていない（エディタの `-game` と描かないサーバーだけ）= 証人なし。「出荷の前にやる事」へ（`REPORT_completion.md`）|
| **D-2** 候補の口の形 A | 候補は既定にしていない = 既定にする日に取る |
| **D-3** `CCEndgameScoreK` | 測っていない（口だけ）と報告に書いてある |
| **L-6** 足す候補（自動照準の試しの口・カメラの口・描かない口・`CCTabAll`）| 「出荷の前にやる事」へ。カメラの口は Ric が確認部屋で使う口 = 閉じるか幅を切るかは Ric の判定 |
| **L-1〜L-5・L-8** | 候補を既定にする日の宿題として `REPORT_stage8.md` に書いた |
| **L-7** 古い注 | 次にコードを触るビルドで直す（今のビルドはゲートを通った物のまま動かさない）|
