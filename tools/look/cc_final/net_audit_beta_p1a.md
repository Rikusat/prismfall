# 網の監査 — β P1a（p196〜p204 = `7bdd754..dc8e6c6`）

（監査役 = 記憶の無い新しい役・読むだけ。書く道具が無いので、返りの全文を CC がこのファイルへ保存した = 2026-11-22）

読んだ木 = 作業木。`tools/ue/cpp_src` と `data/cc_net_registry.json` は HEAD（`dc8e6c6`）と同じなので、行番号は HEAD の物です。範囲の中で台帳・`tools/net`・docs/86 の差分は 0。ソースの置き場 = `tools/ue/cpp_src/XGear/`（下はファイル名:行）。

```
結論: 通す（破っている 0 件）。ただし N-13 の証拠は無い（形 A・無人の束・ゲートは未実施）。
      守っている 21 件・判断できない 8 件（既定 0 のままでも要る 5・既定を 3 にする前に要る 3）・後で 10 件。
道具: 全 21 行が線の内（CC のファイル 51・口 5・複製の変数 67 = P0 と同じ数）・赤の行 0。
      --selftest = 陰性対照 33 / 33 を名指しした
```

見た証拠は 1 台のラン 4 本だけです（`-game -RenderOffscreen`・どれも権限のある側）:
- `C:\xgear_tools\vfx\r1_ra2\XGear5.log`・`C:\xgear_tools\vfx\r1_rb2\XGear5.log`（撮るリグ）
- `C:\xgear_tools\vfx\w1\XGear5.log`・`C:\xgear_tools\vfx\w2\XGear5.log`（bot の試合 + 重さの台本）

4 本とも `Ensure / Assertion / Fatal` は 0 行、置き場（pool）の警告も 0 行（同じログに `[CC-VFX]` のタグは在る）。

## 破っている
なし。

## 既定（xgear.CCFxP1 0・命令なし）で前と変わる物
規則・運動・bot の側は変わらない（読み）。見えの側で変わるのは先読みだけ:
- 見せ弾の器の最初の Tick で、効果の系 62 個と残骸の資産 5 個を同期で読む（`XGearCCCombatView.cpp:141-163`）。口が切でも走る。
  - 証人 = フレーム 1 で 1,508〜1,562 ms（r1_ra2:1641・r1_rb2:1643・w1:1662・w2:1662）。エディタの `-game` の数で、焼いた版は未測定。
- 見えない大きさ（0.002 倍）の欠片 4 個を 1 秒描く。
- P1 の資産（content の工程 22 の v10）が無い環境では、口が切でも `[CC-VFX] 効果の資産が無い` が立つ（`XGearCCVfx.cpp:53-58`）。
- `[CC-VFX] 読んだ` が 106 行（先読み 62 + 鍵の食い違いの 2 度目 44 = L-2）・`[CC-VFX] P1（…）` の行が 10 秒ごとに 1 行。`[CC-VFX]` の行を読む道具は tools の py / sh に無かった（grep・パッチのファイルを除く）。

## 親の問い 1〜8 への答え

1. **口・複製の変数** = 増えていない。道具の数は口 5・複製 67 で P0 と同じ。台帳の差分 0。足す行は無い。
   - 足した類 `AXGearCCCombatView` の欄（置き場 2 つ・材）は `UPROPERTY()` だけで、器は `bReplicates = false`（`XGearCCCombatView.cpp:31`）。

2. **効果の側は規則・当たり・結果に触れない**（読み）。
   - `AddWreck` / `AddWreckAt` は `const AXGearCCPawn*` を読むだけ（位置・`Body` の形・チーム・名前）。書く先は自分の置き場と計器の数（`NoteWreck`）。
   - 残骸と写しの部品は `NoCollision`・重なりの知らせ無し・影無し・経路に効かない（`XGearCCCombatView.cpp:652-655`・登録の前に設定）。見せ弾の線（`:231`）・サーバーの弾・見通しの線（`XGearCCVfx.cpp:334`）・押し合い・カメラのアームのどれにも当たらない。
   - 床を探す線 1 本（`:694-697`）は読むだけ。
   - `[CC-DIGEST]` の中身は得点・コア・サブ・規則の弾の数・全機の位置と HP（`XGearCCBots.cpp:430-431`）。見えの側の数（`LocalShots` など）は入っていない。
   - 親（リッスン）と 1 台の形では、`AddWreck` が規則の回りの中で呼ばれる（`Kill` → `SetDead` → `OnRep_Dead` → `KillPawn`）。読むだけなので結果には届かない。

3. **敵に配らない値** = 新しい道は見つからなかった（読み）。
   - 門: `AddWreck` は `KillPawn` の中で、見通しの門の戻り（`XGearCCVfx.cpp:346`）の後ろ（`:351`）。Kill2 も同じ門の内（`:349`）。出すのは `OnRep_Dead` の変わり目の 1 回（`XGearCCPawn.cpp:1416-1417`）。これは構造の読みで、数の突き合わせは D-7。
   - 分身は `SetDead` を通らない、を自分で読んだ。出口 3 つとも `Destroy`:
     - 割れる = `XGearCCRules.cpp:264-271` → `XGearCCSkills.cpp:546-554`
     - 本体が倒れた同じ刻み = `XGearCCRules.cpp:329-339`
     - 時間切れ = `XGearCCSkills.cpp:579-593`
   - 「割れる」と「倒れる」は元から別の出来事。docs/86:180 =「撃破は全員に見える出来事。分身が割れるのは撃破でない = 行に出ない」。差分の前から、本物 = 撃破の効果 + 撃破の列、分身 = 消えるだけ。残骸と写しは「起きた後の撃破」を濃くするだけで、生きている機体の真偽は教えない。本物が倒れると分身は同じ刻みで消える。
   - 分身は撃たない。ただし守りの行は無い: `TickCombat` は `bFire` だけを見る（`XGearCCCombat.cpp:118`）。分身は頭が付かず（`XGearCCBots.cpp:172`）`bFire` が立たないだけ。docs/86:171 の「残る限界（撃たない = Ric の判定）」のまま。弾の筋・砲口・当たりは撃った機体なら誰でも同じ関数なので、この差分は差を足していない。
   - 写しは倒れた機体の `Body` の形と変形をその場で読む（`XGearCCCombatView.cpp:701-712`）。門を通った敵か味方だけ。

4. **専用サーバー** = 効果の道は走らない（読み）。
   - `On()` は `NM_DedicatedServer` と描かない所で偽（`XGearCCVfx.cpp:118-121`）。`Get` は nullptr（`XGearCCCombatView.cpp:41`）。
   - `AddWreck` を呼ぶのは `KillPawn`（`On()` の後ろ）と重さの台本（器の Tick の中 = 器が無ければ走らない）の 2 か所だけ（grep）。
   - `VfxDo` の `volley` は器が無ければ何もしない（`XGearCCGameMode.cpp:1136`・`:1140`）。`killfoe` は規則だけなのでサーバーでも効く（リグ）。
   - 権限の無いクライアント: `OnRep_Dead` は `KillPawn` の後で隠す（`:1416` → `:1418`）ので、`Body` の変形はその時の物。`Body` と形の null は守っている（`:701`）。走った証人は無い = D-6。

5. **`RigRevive` と `VfxDo`** = 既定では規則は変わらない（読み）。
   - `RigRevive` を呼ぶのは `XGearCCGameMode.cpp:1130` の 1 か所だけ（grep）。そこは命令 `xgear.CCVfxDo` からしか届かない（`:102-107`）。
   - 書く値（HP・倒れ・スキル・`bFrozen`・復帰の予約）は規則のファイルの中。規則の器は GameMode が持つ = サーバーだけ（`:752`）。道具 `n1_server_only_writes` = 0。
   - 出荷で閉じるか = エンジンの読みまで（UE 5.7）:
     - `Engine\Source\Runtime\Core\Public\Misc\Build.h:440` = `DISABLE_CHEAT_CVARS` は Shipping で真。
     - `…\Public\HAL\IConsoleManager.h:446-453` = `ECVF_Cheat` の物は `IsEnabled()` が偽。
     - `…\Private\HAL\ConsoleManager.cpp:2892`・`:2974` = `ProcessUserConsoleInput` は `IsEnabled()` が偽の物（変数も命令も）を退ける。
     - `-ExecCmds` がこの関数を通るかは読んでいない。出荷のビルドの証人も無い = D-4。
   - `ECVF_Cheat` が付いた物 4 つ: `xgear.CCVfxDo`・`xgear.CCVfxRigDistM`・`xgear.CCVfxSeq`・`xgear.CCVfxSeqSec`。付いていない物は L-5。

6. **見えだけの乱数と手元の時刻** = bot・運動・規則のファイルには足されていない。
   - 足した `FPlatformTime` は `XGearCCVfx.cpp:172`・`:184`・`:226`・`:229`・`:234`（先読みの計時と撮る順）だけ。
   - 足した `FRandomStream` は `XGearCCCombatView.cpp:720` の 1 つ。手元の変数で、エンジンの共通の乱数を引かない。種は名前のハッシュと世界の時刻。
   - 道具の `n1_random_any` の式は `FMath::(F?Rand|RandRange|VRand|SRand)`（`tools/net/xgear_net_audit.py:90`）で、`FRandomStream` は見ない。ここは目で読んだ。
   - 道具 `n3_*`・`n17_bot_clock_random` は 0。

7. **無人の束は前と同じはず**（読み・証人なし = D-2）。
   - 束 = `xgear_net_run.py --server-only` = `-server -nullrhi` + 固定の刻み（`tools/net/xgear_net_run.py:124`・`tools/net/xgear_bot_batch.py:145-146`）。`On()` は偽・器は無い = 見えのコードは 1 行も走らない。先読みも走らない。
   - サーバーの側に足された物は、呼ばれない `RigRevive`・cvar と命令・框のリグの待ちの式だけ。待ちの式は `xgear.CCFrameABSettleOnce` が負なら前と同じ（`XGearCCGameMode.cpp:2862`）。
   - 既定を 3 にしても、束の側は同じ読み（口を読むのは見えのファイルだけ）。
   - 描く 1 台のラン（盤面 A / B のゲート）では先読みと効果が同じプロセスで走る。規則には書かないが、フレームの長さは変わる = ゲートで見る（D-3）。

8. **部品の数と寿命** = 溜まり続ける道は見つからなかった（読み + 1 台の証人）。
   - `Tracers` を減らす所は 2 つだけ（`XGearCCCombatView.cpp:238`・`:259`・grep）。どちらも直前に `TracerEnd` を呼ぶ（`:237`・`:259`）。
   - 証人 = 出した・止めた・返した が同じ数で、待ちは 0: w1:3123 = 7,793 / 7,793 / 7,793、w2:3152 = 3,822 ×3、r1_ra2:3550 = 45 ×3。
   - 残骸の置き場 28・写し 6 は `TakeComp` の上限（`:646`）。埋まると残りを出さない（`:725`）。
   - 世界が替わるときの static の列は読み切れていない = D-5。

## 証拠の読み方（取り違えやすい所）
- `[CC-VFX] P1（xgear.CCFxP1 0）` の 0 は、行を出した時の値。出した数は、口が入っていた間の積み上げ。
- 製品の道（規則 → `OnRep_Dead` → `KillPawn` → `AddWreck`）の証人は r1_ra2 / r1_rb2 だけ:
  - r1_ra2 の撃破は 15 回。口のビット 1 が入っていた 5 回（敵 4・味方 1）→ 残骸 5・写し 5（:3550）。
  - 口が切、または `xgear.CCFxLook 0` の 10 回 → 残骸 0。口が切なら出ない、の対照にもなっている。
- w1 / w2 の残骸の数（133・129）は製品の道の証人ではない。重さの台本が口を見ずに `AddWreck` を直に呼ぶ（`XGearCCVfx.cpp:271`）。w1 では段 0（口 0）の間に残骸 0 → 7 → 15 と増えている。
- 門の計器: 塞がれていたのに出した 0（w1:3126 = 見通し 4・塞がれ 4・見送った 4、w2:3155 = 9・4・4）。これは Kill の数で、残骸とは突き合わせられない（台本が混ざる）= D-7。

## 守っている（差分に在る新しい物）

| # | 決まり | 物 | どこで守っているか |
|---|---|---|---|
| 1 | N-8・N-11・N-12 | 口 0・複製 0 | 道具（口 5・複製 67）・台帳の差分 0 |
| 2 | N-1・N-7 | `xgear.CCFxP1`（既定 0） | `XGearCCCfg.cpp:339-346`。読むのは `XGearCCVfx.cpp`（`:126`・`:134`・`:142`・`:148`・`:351`）と記録の行だけ |
| 3 | N-1 | 命令 `xgear.CCVfxDo` | `XGearCCGameMode.cpp:102-107`。`ECVF_Cheat`。GameMode が無い機械（クライアント）では何もしない |
| 4 | N-1 | `xgear.CCVfxRigDistM` | `XGearCCGameMode.cpp:97`。`ECVF_Cheat`・リグの距離だけ |
| 5 | N-1 | `VfxDo` | `XGearCCGameMode.cpp:1116-1163`。倒す = `ApplyDamage`（規則の口）・`From` が null でも安全（`XGearCCRules.cpp:274`・`:281`・`:308` の守り）。分身は相手に選ばない（`:1123`） |
| 6 | N-1 | `UXGearCCRules::RigRevive` | `XGearCCRules.cpp:314-322`。呼ぶ所 1 つ・サーバーだけの類 |
| 7 | — | `xgear.CCFrameABSettleOnce`・`RunAbCmds` の戻し・`TickFrameRig` の式 | `XGearCCGameMode.cpp:99-100`・`:1167`・`:2862`。框のリグの待ちだけ。負なら前の式 |
| 8 | N-7・N-10 | Kill2 / Hit2 / Muzzle2 の切り替え | `XGearCCVfx.cpp:126`・`:134`・`:142`。資産の名前を替えるだけ。門と呼ぶ所は前のまま |
| 9 | N-7 | `TracerBegin` | `XGearCCVfx.cpp:146-158`。`On()` と口のビット 2 の後ろ。誘導ダートは出さない（`:149`）。当たりの部品なし |
| 10 | N-11（部品） | `TracerEnd` と返す列 `Retire` | `XGearCCVfx.cpp:160-167`・`:294-298`。止めて 0.05 秒後に置き場へ返す。弱い参照 |
| 11 | N-7 | `FTracer.Fx` と四角の頭を短く | `XGearCCCombatView.h:32-33`・`XGearCCCombatView.cpp:77`・`:340`。見えだけ |
| 12 | N-7・N-9 | 置き場 `TakeComp`（残骸 28・写し 6） | `XGearCCCombatView.cpp:643-660`。当たり無し・重なり無し・影無し |
| 13 | N-1・N-10 | `AddWreck` / `AddWreckAt` / `LoadWreckAssets` | `:662-748`。読むだけ・門の内側から呼ばれる |
| 14 | N-5 | `TickWreck` | `:749-790`。手元の経過時間で進むのは見えの欠片だけ（規則の時間の物ではない） |
| 15 | N-1・N-3 | `FRandomStream` | `:720`。見えのファイル・共通の乱数を引かない（道具の式の外 = 目） |
| 16 | N-7 | 床への線 | `:694-697`。動かない物だけ・読むだけ |
| 17 | N-10 | `KillPawn` の足し | `XGearCCVfx.cpp:351`。門の戻り（`:346`）の後ろ |
| 18 | — | `Preload`・`NoteWreck`・`LogStat` の行 | `XGearCCVfx.cpp:169-191`・`:301-302`。`On()` の後ろ。計器と読み込みだけ |
| 19 | — | `StageTick` の足し・`xgear.CCVfxSeq`・`xgear.CCVfxSeqSec` | `XGearCCVfx.cpp:30-33`・`:223-236`・`:266-273`。順の 2 つは `ECVF_Cheat`。見えの口だけを動かす |
| 20 | N-15 | `XGearCCVfxBuild.cpp`（資産を組む道具） | 全体が `#if WITH_EDITOR` の内（`:3`〜`:412`）。焼いたビルドは空 |
| 21 | N-15 | `XGear5.Build.cs` | `:41`。足したのはエディタのビルドだけの依存 2 つ。PRISMFALL の類は差分に無い |

触れていない決まり: N-2（道具 0）・N-4 と N-9（運動と押し合いは差分に無い）・N-6 と N-17（bot の頭・目・回す役は差分に無い・道具 5 行 0）・N-14（足した枝は見えの守りだけ）・N-16（着地は差分に無い）。

## 判断できない

既定 0 のままでも要る物:
- **D-1（N-13）形 A の行が無い。** 要る情報 = このビルドの `xgear_net_run.py`（往復 100 ms）。見る点 = クライアントのログで、先読みの行の前後の `[CC-NET]`（戻し・跳んだ数）が前のビルドと同じ帯か。
- **D-2 無人の束が前のビルドと同じ結果、の証人が無い。** 要る情報 = 同じ種の束を `xgear_bot_same.py` で、差分の前の束と比べた行。読みでは同じ（問い 7）。
- **D-3 盤面 A / B のゲートが無い。** 描く 1 台のランでは、フレーム 1 の 1.5 秒が足されている。ゲートの表に `資産が無い` の行を見る段が在るかは見ていない。
- **D-4 出荷で閉じる証人が無い**（P0 の L-5 の続き）。要る情報 = Shipping のビルドで `xgear.CCVfxDo killfoe` を打って `[CC-VFX] リグ` が 0 行（同じログにほかのタグが在る事も）。`-ExecCmds` の道も同じランで。
- **D-5 世界が替わるときの static。** `Retire` の古い部品が無効になって掃かれるかは、エンジンの側を読んでいない。要る情報 = 同じプロセスで 2 試合の導線のランの `[CC-VFX] P1` の行（待ちの数が増え続けないか）。

既定を 3 にする前に要る物:
- **D-6 権限の無いクライアントで製品の道が走った証人。** 要る情報 = 形 A で `xgear.CCFxP1 3` のクライアントのログ: `[CC-VFX] P1` の残骸 > 0・出した = 止めた = 返した・`[CC-VFX-LOS]` の「塞がれていたのに出した 0」。
- **D-7 門と残骸の数の突き合わせ。** 要る情報 = `xgear.CCVfxStage 0`・`xgear.CCFxP1 1` の bot の試合で、残骸の回数 =「見通しが在った」+ 味方の撃破。
  - 併せて: 弾の筋の材に深度の試しを切る語は `tools/ue/22_build_cc_vfx.py` に無かった（grep）。壁の向こうの敵の弾の筋が壁越しに見えない事は、枚では見ていない。
- **D-8 上限 96 と弾の筋。** `LiveCount` は生きている Niagara の部品を全部数える（`XGearCCVfx.cpp:87-97`）ので、弾の筋が上限を食う。w1:3124 は「上限で見送った 15,883・いま生きている 101」だが、重さの台本の数。要る情報 = `xgear.CCVfxStage 0` の bot の試合で、口 0 と 2 の「上限で見送った」。

## 後で

- **L-1 先読みが同期で 1.5 秒。** 既定で走る。親（リッスン）ではサーバーの止まり、クライアントでは自機が届いた直後の止まりになる。今は出撃の秒読みの間（フレーム 1）。P5（オンライン）の前に、読み込みの画面か非同期へ。
  - `bWreckLoaded` が「先読み済み」も兼ねる。器の最初の Tick の前に `AddWreck` が来ると先読みを飛ばす（`XGearCCCombatView.cpp:141`・`:673`）。手元の自機が居れば起きない（`XGearCCPawn.cpp:2221`）。
- **L-2 読み込みの鍵の食い違い。** 鍵にエンジンの雛形の道が入る（`XGearCCVfx.cpp:49`）。先読みは空で、砲口・当たり・撃破は雛形つきで引く = 2 度目の読みと「読んだ」の行。資産が無いときは 2 回数える。
- **L-3 弾の筋が上限 96 を食う**（D-8 の結果しだい）。弾の筋を数から外すか、上限を分ける。
- **L-4 重さの台本は入・切の両方の窓で残骸を出す**（`XGearCCVfx.cpp:271`）。入・切の差に残骸と写しの重さは入らない。弾の筋の差だけが測れている。
- **L-5 `ECVF_Cheat` の無い口。** `xgear.CCFrameABSettleOnce`（框のリグの待ち）と、前から在る `xgear.CCVfxStage`。後者は今 `AddShot(nullptr)` と自機の `AddWreck` に届く（見えだけ）。P0 の「閉じる証人」の一覧へ。
- **L-6 リグの混入。** 束・ゲートのランと混ぜない。
  - `place` は `bRigDriven` を立てたまま戻さない（`XGearCCGameMode.cpp:1131`）。仮配置の機体は bot の機体でもある。
  - 置くのは `SetActorLocationAndRotation`（`:1134`）で、置き直しの番号を配らない = 1 台のリグ。
  - `RigRevive` は `[CC-RULE] 復帰` の行を出さない = 撃破と復帰の数を比べる道具は合わなくなる。
  - `volley` は `LocalShots`（`[CC-SHOT]` の計器）を増やす。
- **L-7 計器の static が世界をまたぐ。**
  - P1 の数（出した・止めた・返した）は戻らない。世界が替わる時に飛んでいた弾の分だけ「出した > 止めた」が残る = 2 試合目から等号の判定は使えない。
  - `LastLog` が戻らない（前から）= 2 試合目は、前の試合の時刻を越えるまで `[CC-VFX]` の行が出ない。0 行を証拠にしない。
  - 返す列を掃くのは `On()` の後ろ（`:291`）。`xgear.CCFxLook` を 0 にしている間は待ちが残る（増えはしない）。
- **L-8 倒れたまま届いた機体。** 途中参加のクライアントでは、最初の複製で `OnRep_Dead` が走り、撃破の効果と残骸が出る（前からの道・機体は `bAlwaysRelevant` = `XGearCCPawn.cpp:242`）。残骸は約 4 秒残る。
- **L-9 弾の筋の速さが資産に焼かれている。** `XGearCCVfxBuild.cpp` の `Tracer_*` の速さは主射撃の表の写し。表を変えると見せ弾と筋がずれる（見えだけ）。`XGearCCVfx.h:28` の注（呼んだ側が毎フレーム動かす）は今の作りと違う。
- **L-10 口の説明のビット 4・8 は未実装**（`XGearCCCfg.cpp:342`）。既定を 3 にするなら説明も合わせる。

## 台帳に足す行
なし（口 0・複製の変数 0）。
