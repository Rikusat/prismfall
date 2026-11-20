# 網の監査 — 完成フェーズ 段 5（bot）の 1 回目（`ff7d353..HEAD`・34 コミット）

- 監査役: `.claude/agents/xgear-net-auditor.md` の決まり（読むだけ・UE もビルドもゲートも走らせていない・コードも docs も変えていない。作ったのはこの報告 1 つ）。依頼 = 2026-11-21。
- 読んだ差分: `git diff ff7d353..HEAD -- tools/ue/cpp_src/XGear tools/net data/cc_net_registry.json`（28 ファイル・+2,873 / −20）。読み始めの HEAD = `964a15d`。bot の 5 ファイル（`XGearCCBot.h`・`BotEye.h/.cpp`・`BotBrain.cpp`・`Bots.cpp`）と `XGearCCCombat.cpp`・`xgear_bot_same.py`・`xgear_t3move_check.py`（頭 80 行 = 全部の判定）は全文、C++ のほかのファイルは差分 + 呼ばれる先（`ApplyDamage`・`CanHarm`・`SendFoeHP`・`TickSpotted`・`AssignRole`・スキャン）を読んだ。🔴 全部は読んでいない物: `XGearCCBotNav.cpp`（世界と機体に触る行を grep で拾っただけ・379 行のうち 6 行）・`xgear_bot_batch.py`（頭 60 行と起動の行）・`xgear_bot_stats.py`（関数の頭と落ちた試合の行だけ）= K2・K4 の読みの道具の中身は見ていない。
- 打った物（定義の表の外も在る・全部読むだけ）: 道具と `--selftest`・`git diff / log / show / status`・`sed -n`・`grep`・`ls`・`find`・`cat`・`wc`・台帳を読む `py -c`（表示だけ）。書いたのはこの報告だけ（行の番号と監査の見直しの直しに py の置き換えを 3 回）。
- 証拠のランは読むだけで見た: `C:/xgear_tools/s5/` の下 4 段までの `client.log` を全部並べた（17 個 = `t3_move` + `t3m_*` 16）・その `server.log` の起動の引数と数の行・`batch/k4_end/s001_c0` と `det_a` の起動の引数・`C:/UE/XGear5/Binaries/Win64/UnrealEditor-XGear5.dll` の時刻。

```
結論: 直してから（破っている 4 件 = いま直す 3 + 後で 1）・判断できない物がある（6 件）
重さ: 直してから（いま直す）3 ／ 後で（段 7・段 8）11（破っている 1 = L-1・決まりの文言の外の docs と丈夫さ 10）／ 判断できない 6
いちばん大事な 1 件（B-1）: 頭の有る bot を入れた形 A（サーバーに bot 7・クライアントに人 1・往復 100 ms）のランが 1 本も無い。
  クライアントの付いた 17 本は全部 xgear.CCBotDummy 1（頭なし = 輪を回るだけ・撃たない・スキルなし）。
  頭の有る bot の約 140 試合は全部サーバー 1 本（クライアントなし）= N-13 の「1 台で動いた = 証拠にしない」に当たる。
コードの形（3 つの層・入力の口・巻き戻しがサーバーで閉じる・新しい複製なし・既定の cvar）は決まりどおり。
```

## 道具

- `py -3 -X utf8 tools/net/xgear_net_audit.py` = ✅ 21 行とも線の内（CC のファイル 44・口 5・複製の変数 67）。🔴 の行なし。
- `--selftest` = ✅ 陰性対照 29 / 29 を名指し（段 5 の 7 種 = `n17_brain_knows_pawn`・`n17_bot_clock_random`・`n17_eye_foe_fields` × 3・`n17_decoy_read_untagged`・`n6_bot_outside_server`）。
- 🔴 道具が ✅ のまま見逃す形は、下の「道具の行の抜け道」に 7 つ名指しした（B-3 はその 1 つが実際に通っていた例）。

## 破っている — 直してから（いま直す）

### B-1 N-13 頭の有る bot を入れた形 A（往復 100 ms）の証拠が無い

- 所: `C:/xgear_tools/s5/` で `client.log` の在るランは `t3_move` + `t3m_*` 16 本だけ（`find` で下 4 段まで = 17 個）。束の道具は `--server-only`（`xgear_bot_batch.py:122`）= クライアントを起こさない。サーバーの起動の引数は全部 `xgear.CCBots 1, xgear.CCBotDummy 1, xgear.CCMoveTargets 1`（例 `t3m_w4_on2/server.log` の Command Line）。`CCBotDummy 1` = `XGearCCBots.cpp:208〜211`（頭は輪を回るだけ・`bFire`・`bQ`・`bE`・`bF`・`bAlt`・`WantRole` を消す・人の側の bot は止まる）。頭の有るラン（`w1_a`〜`w3_a`・`batch/*`）は `server.log` だけ（`det_a` は台本 21 = bot なし）。
- なぜ: N-13 =「遅れ 100 ms を入れた形 A で動かしてから通す（1 台で動いた = 証拠にしない）」。段 5 で形 A を通ったのは巻き戻し（頭なしの的）だけで、目・頭・スキル 15・乗り換え・bot のジャマーの分身・bot どうしの撃ち合いの下りは 1 度も人のクライアントへ流れていない。
- 足りない物（名指し）:
  1. 形 A・往復 100 ms ±10・`xgear.CCBots 1`（Dummy なし・MoveTargets なし）・人 1 + bot 7 の 1 試合ぶんの `net_run.txt`。
  2. その下りの通信量（N-11 = 1 人 ≤ 20 KB/s）。段 4 の実測（docs/86 §9.1）は置いてあるだけの機体。bot 7 機の `MultiFire`（1 発ごと・全員）・壁・分身・区画が乗った数は未測定。docs/86 §9 の見出しは「段 2 と段 5 で実測」、docs/90 は T5 を段 8 = どちらで測るかを決めて書く。
  3. サーバーの 1 刻みの重さ（T5 の線 ≤ 8 ms）。目は毎フレーム bot ごとに味方の見通しの線を引く（`XGearCCBotEye.cpp:190〜197`・10 回/秒に絞っているのは敵の線だけ）。
  4. そのクライアントのログで `[CC-BOT` 0 行（N-6 の機械の確かめ）と、`[CC-DECOY-REP]` の名札の欄の違い 0（bot のジャマーの分身が人のクライアントへ届く形）。頭なしの 3 本では `client.log` の `[CC-BOT` = 0 行・`server.log` = 8 行を確かめた（`t3m_w0_on`・`t3m_w2_on`・`t3m_w4_on2`）。
  5. docs/86 §10.2 の表の「T4a 可動橋 = 未測定 → 段 5（bot の周回）で測る」。`REPORT_stage5.md` に行が無い。
- 直し方: `xgear_net_run.py` で 1〜2 本（頭の有る bot・100 ms）回し、上の 1〜4 の行を `REPORT_stage5.md` に足す。5 は測るか、段 8 へ送ると docs/86 に書く。

### B-2 N-13 動く的の T3 の証拠が最終のビルドより前・散弾は同じ設定の 2 本で結果が割れている

- 所: `t3m_*` の時刻 = 2026-11-20 22:38〜23:06。最終のビルド = 2026-11-21 01:07（dll）。その間に武器の側が変わった = `e5e0607`（`PelletFlatK 0.25` = 散弾の散り方・`XGearCCTuning.h:132`）・`e93c8e8`・`c85a2fa`（誘導ダートと散弾の数）。巻き戻しのコード（`XGearCCCombat.cpp`）はその後変わっていない。
- 数（ログから写した。食い違い = max(0, 手元 − サーバー) ÷ 手元）:

| 武器 | ラン | 見せ弾 | 手元 | サーバー | 食い違い | 報告に載った |
|---|---|---:|---:|---:|---:|---|
| A パルス砲 | `t3m_w0_on` | 478 | 193 | 192 | 0.5% | ○ |
| D 重砲 | `t3m_w1_on`（60 秒）| 70 | 26 | 22 | 15.4% | × |
| D 重砲 | `t3m_w1_on2`（150 秒）| 171 | 39 | 47 | 0% | ○ |
| S ニードル | `t3m_w2_on` | 359 | 159 | 159 | 0% | ○ |
| J アーク散弾 | `t3m_w4_on`（60 秒）| 144 | 34 | 32 | 5.9% | × |
| J アーク散弾 | `t3m_w4_on2`（170 秒）| 138 | 34 | 35 | 0% | ○ |

- なぜ: (a) J は散り方を変える前の数 = 最終のビルドの J の行は未測定。(b) J と D は手元の当たり 26〜39 = 1 発が 2.6〜3.8% = 線 5% は 2 発で越える。同じ引数の 2 本（`w4_on` と `w4_on2` の Command Line は同じ・回した秒は 60 と 170・同じビルドかは確かめていない）で ❌ と ✅ に割れた。「報告に載った」の列は、コミット `96529dd` の文（A 0.5%・D 0%・S 0%・J 0%）と数を突き合わせた読み = 道具に渡した引数そのものは見ていない。道具の下限は 20（`xgear_t3move_check.py:56`）。(c) 「入」の行は全部 `xgear.CCRewind 1`（全部の武器）。製品の既定 `-1`（武器の表 = `XGearCCCombat.cpp:68` の枝）で回したランは無い。
- 直し方: 最終のビルドで J と D を既定の `xgear.CCRewind -1` で取り直す（手元の当たり 100 以上になる長さ）。道具の下限を 100 へ・割れた 2 本は両方を報告に書く。

### B-3 N-17 目が敵の HP を「届いた数」でなく今の値で 2 秒読む・許可表の `HP` が道具を素通しにしている

- 所: `XGearCCBotEye.cpp:257〜260` = 自分の枠 `Me->Sk.FoeHp` に相手が居て `C.Now - Sl.At <= 2.f` の間、毎フレーム `F.HPKnown = Foe->HP`。人に届くのは当てた時の 1 つの数（`ClientFoeHP`・`XGearCCSkills.cpp:719`・同じ相手へ 0.1 秒に 1 回）。台帳の注（`_bot_eye_note`）も「当てた本人に届く数」。
- なぜ: 当てるのをやめた後の 2 秒、人の棒は止まったままだが、bot は味方のビームの回復・修理点・他機の与ダメを生で読む。使い道 = 的選び（`XGearCCBotBrain.cpp:213`）と逃げ道を切る壁（`:280`・HP 45% 未満）。量は小さいが「人に無い情報」。加えて、許可表に `HP` が在るので、印の中なら条件なしの `Foe->HP` も道具（`n17_eye_foe_fields`）を通る。
- 直し方: 枠に送った数を控える（`FFoeHpSlot` に `int32 Sent`・`SendNow` で書く）→ 目は `Sl.Sent` を読む → 許可表から `HP` を外す（下の JSON）。

## 後で（段 7・段 8 でよい）— 破っている 1 件（L-1）+ 決まりの文言の外（docs の食い違い・丈夫さ・計器）10 件

| # | 決まり | 所 | 何が | 直し方 |
|---|---|---|---|---|
| L-1 | N-17 | `XGearCCBotEye.cpp:263〜267`・`XGearCCSkills.cpp:811`・`XGearCCRules.cpp:1240` | 目が読む「味方のスキャンの時刻と位置」（`ScanAt`・`ScanXY`）はサーバーの中だけの値で、どのクライアントにも配っていない。人の味方がスキャンを知る手掛かりは付いた印だけ（音は撃った本人だけ = `XGearCCHUD.cpp:648`）。円の内に本物が 0 機（印 0）のとき、人はスキャンが有った事も分からないが、bot は円の内の的を全部「分身」と読む（`XGearCCBotBrain.cpp:208`）。docs/89 §10.1-2 の「人が見て分かる手掛かりだけ」と食い違う場面 | どちらか: 味方だけの器にスキャンの時刻と位置を足して HUD に輪を出す（人も同じ物を見る）/ 目は「HP つきの印が 1 つ以上付いた」ときだけ円を読む |
| L-2 | N-14（文言）| `XGearCCCombat.cpp:67` | 巻き戻しは `IsPlayerControlled() && !IsLocallyControlled()` で当たりの見方を分ける。docs/86 §5 の設計どおり（正典）だが、§10 の N-14 は「役で分けてよいのは入力の源と見えだけ」のまま | N-14 に「弾の巻き戻しの量（遅れ = 親と bot は 0）」を例外として書く |
| L-3 | docs | docs/86 §5 の表 1 行目 | 「撃った人の遅れの半分だけ先へ進めて始める」は実装に無い（`FireFrom` = `XGearCCCombat.cpp:17〜38`・段 3 の監査 D-2）。巻き戻しの量（往復 + 100 + 30）は「進めない」前提 = 両方入れると二重 | 表の行を「進めない（巻き戻しで吸う）」へ |
| L-4 | docs | docs/86 §10・`.claude/agents/xgear-net-auditor.md` | N-17 が §7 の文中だけで、§10 の表と監査役の点検表（N-1〜N-16）に無い。監査役の定義の「陰性対照 5 種」も古い（今 29）| 表と定義に足す |
| L-5 | N-7 | `XGearCCPawn.h:111`・`XGearCCCombat.cpp:126` | 控え `Rew` は置き直し（復帰・`PlaceAt`）で消さない = 最大 0.3 秒、前の場所の箱が当たりになる。復帰は拠点の区画の中 = `CanHarm`（`XGearCCRules.cpp:232`・今の位置で見る）が退ける = 実害は見つけていない | 置き直しと復帰で `Rew.Reset()` |
| L-6 | N-7 | `XGearCCCombat.cpp:40〜57` | 爆風（重砲）は巻き戻さない（今の位置）。直撃だけ巻き戻す = 表の D で「サーバー 47 > 手元 39」の内訳が読めない | 道具に符号つきの差（サーバー − 手元）を出す・爆風の扱いを docs/86 §5 に書く |
| L-7 | N-6 | `XGearCCBots.cpp:139〜147`・`XGearCCGameMode.cpp:661` | 回す役が止まる道（リグが動き出す・台本・`Wanted()` が偽に変わる）で `bBotIn` と最後の `BotIn` が残る = その bot は最後の入力（撃つ・踏む）を続ける | 止まる道で全機の `bBotIn = false` |
| L-8 | N-6 | `XGearCCMovement.cpp:536〜548` | 可変の刻み（`xgear.CCSimHz 0`）の道は `BotIn` を当てない = bot は黙って動かない | その道でも当てるか、1 行出す |
| L-9 | N-1・N-14 | `XGearCCBots.cpp:24〜59`・`XGearCCRules.cpp:567`・`XGearCCCombat.cpp:61` | 試しの cvar（`CCBotCheat`・`CCMoveTargets`・`CCBotPlayer`・`CCBotFreeze`・`CCBotDummy`・`CCRewind`）は出荷のビルドでも在る（`UE_BUILD_SHIPPING` の囲いは規則のファイルに 2 か所だけ）。効くのはサーバー（親）の値だけ = 「親は不正できる」（docs/86 §8）の内 | 段 8: 出荷では既定に固定 |
| L-10 | N-17（計器）| `XGearCCBotEye.cpp:274〜284`・`XGearCCBots.cpp:334` | `[CC-BOT-EYE]` の「比べた欄 / 除いた欄」の行に `Status`・`bScanCovered`・`Z` が無い（どちらにも数えていない）。「分身を狙って撃った 79 / 機会 1,206」は本物を撃った率が無いので、> 0 以上の事は言えない | 比べる欄に `Status` を足す・本物の「機会 / 撃った」も同じ行に出す |
| L-11 | N-5 | `XGearCCTuning.h:263`・`XGearCCBotEye.cpp:132` | `Bot::BridgeFallSec = 20` は配置ファイルの bridge 行の写し = 盤面を変えると bot の「渡れるまで」だけずれる | `XGearCCExt` の値を読む |

- 小さい物: `B.Mem.Rng.Initialize(Seed * 7919 + Slot * 104729 + 17)`（`XGearCCBots.cpp:125`）は種 約 27 万（271,181）を越えると int32 を越える（未定義の動き）。同じ種 = 同じ結果は実測で出ているが、`uint32` で計算する。

## 守っている（新しく足された物）

| 決まり | 物 | どこで |
|---|---|---|
| N-6 | 回す役 `UXGearCCBots` はサーバーだけ | 作るのは GameMode の Tick だけ（`XGearCCGameMode.cpp:661〜665`）・リグが動いている間と台本の間は回さない（`XGearCCBots.cpp:142〜147`）|
| N-6 | bot は入力だけを置く | `XGearCCBots.cpp:274〜284`（`FCCInput` → `BotIn`）。bot のファイルに位置・速度・HP・スキルの状態の書き込みは 0（grep）。機体へ書くのは `bBotIn`・`BotIn` と、`CCBotPlayer` のときの照準の見えだけ（`:288〜289`）|
| N-14 | 運動の口 `BotIn / bBotIn` | `XGearCCMovement.cpp:508` = クライアントの自機・離れた人の枝の後ろ = 人の入力に勝たない。式は同じ `StepOnce` |
| N-14 | `xgear.CCBotPlayer`・`if (bMe && Move && Move->bBotIn)` | 既定 0。1 でも「この機械の人」だけ（`XGearCCBots.cpp:117`・`:204`）。離れた人の機体には付かない・人の機体は毎回り `bBotIn = false`（`:205`）。`XGearCCPawn.cpp:2249` は入力の源の切り替えだけ |
| N-17 | 頭は機体・世界・規則を知らない | `XGearCCBotBrain.cpp:6〜7` = 読み込むのは `XGearCCBot.h` と `XGearCCTuning.h` だけ。`Id` は等しいかどうかだけに使う（`:209`・`:212`・`:218`・`:364`）= 番号の大小から分身を推していない |
| N-17 | 頭へ入る道 = 写し・網・強さ・覚え | 写し = 目 + 回す役の 1 行（味方の bot の目的 `XGearCCBots.cpp:190〜196`）。覚えに回す役が書くのは `bDummy`・乗り換えの数・種だけ。網は試合の頭の世界の形だけ（`XGearCCBotNav.cpp:25`・`:56` = WorldStatic）。敵の情報が入る道は印の間の 1 つの関数だけ |
| N-17 | 敵の写し `FFoe` の欄 | `Role`・`HpMax`・`Status`・帯・姿 = 台帳で「全員」の欄。`bLos` = 自分の線（壁の節は全チャンネルを止める `XGearCCWall.cpp:46`）。見えない敵は入れない（`XGearCCBotEye.cpp:237`）。`bMarked`・`Spotted`・印の HP = 味方だけの器（分身も `Spotted` に入る = `XGearCCRules.cpp:1206`）。`FireAgo` = `MultiFire`（全員）の出来事。`bCheatDecoy` = 陰性対照の枝だけ（`:268`）。🔴 `HPKnown` = B-3・`bScanCovered` = L-1 |
| N-17 | `FSelf`・`FAlly`・`FWorldV` | 自分の欄 = 持ち主に届く物。味方の HP = 味方だけの器。世界 = GameState の「全員」の欄・壁のアクタ（全員）・区画（全員）。着地の予定（味方だけ）は読んでいない |
| N-3 | 時計と乱数 | bot の 5 ファイルに手元の時刻・種の無い乱数は 0。時間 = 渡された Dt とサーバーの時刻（`XGearCCBots.cpp:155`）。`Pace`（眠るだけ・固定の刻みのときだけ `XGearCCSimStat.cpp:138`）と `EntropySeed`（bot の種だけ `XGearCCBots.cpp:69`）は規則・運動の式に入らない |
| N-1・N-7 | 巻き戻しはサーバーの中だけ | `XGearCCCombat.cpp:65〜72`・`:116〜131`・`:202〜227` = 規則のクラスの中。控え `Rew` と `LastFireT` は `UPROPERTY` なし = 配らない（`XGearCCPawn.h:108〜111`）|
| N-7 | 巻き戻しの掛かる弾・上限 | 離れた人の弾だけ（bot・親 = 0）・武器の表（誘導ダートは切）・上限 0.30 秒 < 控え 0.35 秒（`XGearCCTuning.h:248〜249`）|
| N-7 | 壁・天蓋・ドローンとの順 | 世界の線（今の姿）を先に引き、巻き戻した箱はそれより手前のときだけ勝つ（`:202〜216`）。天蓋は線を先に切る（`:173〜190`）|
| N-7 | 安全地帯・誤射なし・分身 | 巻き戻した当たりも `ApplyDamage` → `CanHarm`（今の位置の拠点の区画）を通る。箱を見るのは相手のチームだけ・味方は線から外したまま（`:167`・`:208`）。分身も同じ控え・同じ箱（`:118〜131` は全機）= 当たれば同じに割れる |
| N-7 | 誘導の先 | 巻き戻すときは曲がる先も同じ姿（`:151〜153`）|
| N-1 | 修理点 | `XGearCCRules.cpp:528〜541` = 規則のファイル・サーバーだけ。運動の状態には入らない（HP とスキルの EN）= N-4 に触れない。docs/89 §2 の数と同じ |
| N-1 | `xgear.CCMoveTargets` | 既定 0（`XGearCCRules.cpp:567`）。HP を書くのは規則のファイルの中 |
| N-8 | bot の乗り換え | 人と同じ `AssignRole`（`bForce = false`）= 倒れている間だけ・人が使うロールは退ける（`XGearCCGameMode.cpp:3842〜3858`）。渡す前に味方の使用と 45 秒を確かめる（`XGearCCBots.cpp:218〜231`）|
| N-10・N-12 | 新しい複製の変数・口 | 0（差分に `UPROPERTY(Replicated`・`DOREPLIFETIME`・口の `UFUNCTION` の追加なし・道具の突き合わせ ✅）|
| N-15 | PRISMFALL・共通の部品 | 触っていない（変えたのは `XGearCC*` と道具と台帳だけ）|
| N-1 | 規則の読む口（`TeamStateOf`・`InCoreOf`・`RespawnInOf`・`HomeOf`・`NumHomes`・`HomePawn`・`TestModeOf`・`LastScanOf`）・`EndWhy` | 読むだけ（`XGearCCRules.h:35〜44`・`XGearCCRules.cpp:1228〜1246`）。書くのは `EndWhy`（`EndMatch` の中）と `ScanAt / ScanXY`（スキルのファイル）= どれも規則のクラスの中。🔴 `TeamStateOf` は味方だけの器を丸ごと返す = 相手のチームの番号を渡せば相手の器も読める（今の呼び出しは `Me->Team` だけ `XGearCCBotEye.cpp:207`・道具は見ない = 抜け道 1）|
| N-6 | 8 機めの補い・編成の入れ替え | `XGearCCGameMode.cpp:311`（`CCBotFill 1` かつ人の機体が無いときだけ自機の出撃点にも置く）・`:320〜322`（`CCBotComp`）= どちらも既定 0 で前と同じ。🔴 描かないサーバーは置く時に人が居ない = `CCBotFill 1` のまま人が入ると 9 機（試しの組み合わせ・既定では起きない）|
| N-1 | `[CC-COMP]`・`xgear.CCShotEvery` | ログ 1 行と枚だけ（`XGearCCGameMode.cpp:445〜455`・`:641〜649`）= 規則を書かない。`CCShotEvery` 既定 0 |
| N-7 | 武器の数（誘導ダート 60 → 48・`PelletFlatK`）| 表と式は `XGearCCTuning.h:128`・`:132〜139` の 1 か所 = サーバーの弾と見せ弾が同じ `PelletDir` を読む（食い違わない）。🔴 動く的の T3 はこの変更の前の数 = B-2 |
| N-5 | 盤面の `PtFlags`（葉の上・落とし口の印）| 配置ファイルの字から 1 回（`XGearCCBoard.cpp:148〜151`）= 時間で動かない・読むのは道の網だけ |
| N-14 | `xgear.CCNetAutoFire 2`（偏差つきの自動射撃）| 手元の自機の試しの枝（`XGearCCPawn.cpp:1593〜1598`）・既定 0・読むのは届いた速度 `NetPose.Vel` = サーバーの当たりには入らない |
| 道具 | `xgear_bot_same.py`・`xgear_net_run.py` の追加 | 同じ結果の比べは、行が 8 未満・結果の行が 1 つでない・撃破 0 のとき ❌（証人つき = 空のログ 2 本は通らない `:49`）。`net_run.py` は引数 2 つ（`--server-args`・`--until`）だけ = 遅れの入れ方は前のまま |
| 既定 | cvar | `CCBots -1`（導線の試合だけ）・`CCBotFill 0`・`CCBotComp 0`・`CCBotCheat 0`・`CCBotDummy 0`・`CCBotFreeze -1`・`CCBotPlayer 0`・`CCMoveTargets 0`・`CCPace 0`・`CCDigest 0`・`CCShotEvery 0` = 既定で規則を変えない。`CCBotSwap 1`（docs/89 §10.1-7）と `CCRewind -1`（docs/86 §5）は設計どおり既定で効く |

## 判断できない

| # | 決まり | 物 | 要る情報 |
|---|---|---|---|
| U-1 | N-11 | bot 7 機が撃ち合う形 A の下り・サーバーの 1 刻み | B-1 の 2・3 のラン（数が無い）|
| U-2 | N-7 | 巻き戻しの量の元 = `PlayerState::GetPingInMilliseconds()`（`XGearCCCombat.cpp:70`）をクライアントが大きく見せられるか | エンジンの ping の測り方（読んでいない）。上限 0.30 秒が歯止め・下限は 0.13 秒 |
| U-3 | N-7 | 往復 200 ms・上限 300 の食い違い / 撃たれた側の「隠れた後に当たる」量 | 在るのは上限 200 のときの 1 本（`t3m_r0_lag200_on` = 手元 197・サーバー 78）。測った ping は往復 100 で 129〜138 ms = 往復 約 140 ms から上限に掛かる |
| U-4 | N-6 | 人が抜けた機体を bot が継ぐか | 抜けたとき機体が消えるか・運動の役が `ServerRemote` のまま残るか（残れば `XGearCCMovement.cpp:507` の枝が `:508` より先 = `BotIn` は当たらない）|
| U-5 | N-6 | 同じ世界で 2 試合目を始めたとき、回す役（種・網・結果の旗）を作り直すか | 導線の再戦が世界を読み直すかどうか（`Bots` を作るのは `!Bots` のときだけ `XGearCCGameMode.cpp:663`）|
| U-6 | N-6 | bot の狙いの上下 ±89°（`XGearCCBots.cpp:281`）と、人のカメラで狙える範囲の差・bot の入力は丸めない（人は 0.01°）| 人の照準の上下の限り（照準の表の `PitchUpDeg`・`PitchDownDeg`）|

## 道具の行の抜け道（✅ のまま通る形）

1. `n17_eye_foe_fields` は `Foe->` という名前だけを見る。印の中でも `It->`・別名の変数・敵を引数に取る関数（`C.Rules->…Of(Foe)`・`Ts->…(Foe)`）は見ない。
2. 許可表の `HP` と `bIsDecoy` = 印の中なら条件なしの読みも通る（`bIsDecoy` は `[BOT-EYE-NEG]` の字が在れば通り、`C.bCheat` の条件は見ない）。
3. 印の外は `Foe` という名前の読みだけを見る = 目のほかの関数や回す役が別の名前で敵の機体を読んでも通る。
4. 回す役（`XGearCCBots.cpp`）は機体を知っていて、写し（`B.View`）と覚え（`B.Mem`）に書ける。書く所を見る行が無い。`IsDecoyId(` の呼び出し（`:176`）は `bIsDecoy|DecoyOf` の型に当たらない = 結果を写しへ入れても通る。
5. `[BOT-EYE-OWN]`・`[BOT-EYE-INSTR]` は書いた側の申告 = 印を付ければ通る。
6. `n17_brain_knows_pawn` は禁じる名前の表。`GWorld`・`XGearCCExt::`・`XGearCCSimStat::`・`XGearCCWall.h`・`XGearCCDrone.h`・`XGearCCMovement.h` は入っていない → 読み込んでよいヘッダの表（今は 2 つ）にする方が固い。
7. `n17_bot_clock_random` に `FApp::`・`GetDeltaSeconds`・`GFrameCounter`・`XGearCCSimStat::EntropySeed` が無い。`n6_bot_outside_server` は bot のファイルの中の位置・速度の書き込み（`SetActorLocation`・`PlaceAt`・`Velocity =`）を見ない（今は 0 = 目で確かめた）。

## 台帳に足す行（そのまま貼れる JSON）

新しい複製の変数・口は無い = `rpcs`・`replicated` に足す行は無い。下は B-3 を直した後の許可表（`HP` を外す）と、抜け道 1・6 を塞ぐための表。🔴 順番: `HP` を外すのは B-3 のコードを直した後（先に外すと道具が 🔴）。`bot_eye_foe_calls`・`bot_brain_includes` は、読む行を道具に足すまで何もしない鍵（今の道具は読まない）:

```json
"bot_eye_foe_fields": ["Team", "bDead", "MaxHP", "GetUniqueID", "GetActorLocation", "GetActorRotation", "GetVelocity", "RoleIdx", "StatusBits", "BeamAlly", "BeamFoe", "LastFireT", "bIsDecoy"],
"bot_eye_foe_calls": ["IsMarked", "MarkHP", "LastScanOf", "TeamStateOf"],
"bot_brain_includes": ["XGearCCBot.h", "XGearCCTuning.h"]
```
