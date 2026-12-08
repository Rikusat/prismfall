# 網の監査 tune3_b（段 1〜3 の差分・2026-12-09 08:02〜08:19・監査役 = xgear-net-auditor・記憶の無い役・読むだけ）

渡した差分 = `git diff fa802ed6..HEAD -- tools/ue/cpp_src/XGear`（14 ファイル）+ 材の式。下は監査役の返事の本文（CC が保存した・中身は変えていない）。

---

判定: 直してから（破っている 1 件・判断できない 3 件・軽い指摘 9 件）

破の 1 件はコードの読みで出した物で、走らせていません。道具は「全部の行が線の内」でした。

## 0. 監査した範囲

- 読んだ差分は `git diff fa802ed6..HEAD -- tools/ue/cpp_src/XGear`（14 ファイル）と、材の式・content 30 の差分です。
- 監査の途中で HEAD が `d882fd23` から `dbf730b9` へ進みました（音の 2 コミット）。追跡されている `tools/ue/cpp_src/XGear` は `26401ede`（t3_2m）から `dbf730b9` まで差分 0 行です。
- 作業ツリーの未追跡 `XGearCCSoundAmb.cpp/.h` と音の 2 コミットは見ていません。
- 道具: `[NET-AUDIT] 全部の行が線の内`（21 行・口 5・複製の変数 77 = 増えていない・`n3_move_cvar_reads` 63 / 63）。

## 1. 破っている（1 件）

**破-1（N-8・N-1）: 規則が退けた Q が、新しい形の「速さの上げ」を残す**

何が起きるか（読み）:
1. Q を押した刻みに `PanelFactor` が「自分で置いた所」を踏んだ扱いにし、`PanT = PanSecIn`・`bPanEnterStep = true` にします（`XGearCCMovement.cpp:1285-1292`・`:1296-1300`・`:1316-1328`）。
2. 同じ刻みの `:1589` → `PanShortApply`（`:1359-1366`）が、前向きの速さを目標（頭打ち × 2.0 × スロットル）まで一度に上げます。
3. その後、規則の `Cancel`（`XGearCCSkills.cpp:1253`）が戻すのは `PanT`・`ExtT`・`PanOwnT`・`PanCdT` だけです。速度と `EnvMps` は戻しません。
4. `PanT` が 0 になるので `:1589` の条件が偽になり、新しい下げ（40 m/s²）も働きません。残るのは前からの戻り `OverBleedMps2`（既定 6 m/s²・`XGearCCMovement.h:221`）だけです。

なぜ決まりに反するか:
- docs/86 の加速パネル v2 の行（`docs/86_CC_Network_Design.md:195`）は「退けた時 = 加速の残りを押す前の値へ戻し、蹴りも消す」です。
- tune1 の監査 4 破-1（`net_audit_tune1_d.md:9`）と同じ類で、前は蹴り（約 2.45 m）、今は 2 倍の速さが残ります。2 倍から元へ約 2 秒【導・6 m/s² の時】、退けた後の再使用は 1 秒です。
- 両側は合います（サーバーの速度が正解として届く）。予測の割れではなく規則の穴です。

再現の計器:
- 台本 37 ⑥（`xgear.CCRuleTest 37`）。行は `[CC-SKILL] … 台本 37 ⑥ 規則が退けた Q（台本の口）… 押した後の最高 X m/s（表 Y）`、線は `XGearCCRules.cpp:1773-1774` の `VMax <= VBase * 1.05f` です。
- 読みでは、既定（`PanelShape` 1）で X ≒ 2Y − 0.6【導】になり落ちます。対照は `xgear.CC5tP PanelShape=0`（通るはず）です。
- 台本 37 を回すゲートの台本は `tools` の下の py / sh / json / txt に見つかりませんでした。tune1 の md にも回し方の行はありません。手で回さない限り、閉じのゲートはこれを拾いません。
- tune3 の STATE に台本 37 を回した記録はありません。

直し方: 退けた時（押す前の残りが 0）は、この押しが上げた分の速さと頭打ちも押す前へ戻す。直した後に成り立つべき事は、⑥ の今ある線が既定で通り、`PanelShape=0` で同じ種の一致が崩れない事です。

## 2. 判断できない（3 件）

- **判-1（破-1 が本試合で届くか）**: 規則だけが退ける枝は `XGearCCSkills.cpp:1254`（`bCan` 偽 = 同じ回りの麻痺・封印・撃破）と `:1261-1270`（台本の口・下に床が無い・動く物の上）です。落とし口と橋の倒れる先は運動が先に受けません（`XGearCCMovement.cpp:1285-1286`）。
  - 要る情報: 落とし口と橋の表の外で、機体が立てる Movable の部品・床の線が当たらない所が盤面に在るか。
  - 形 A の 4 本（`fa_o1`・`fa_o2`・`fa_s1`・`fa_s2` の `server.log`）は「規則が退けて取り消した 0」で、この枝を通っていません。
- **判-2（依頼の (b) = 踏んだ刻みが 1 つずれた時の戻し）**: 読みでは、1 刻みのずれは前が蹴りだけ（14 m/s ÷ 120 ≒ 11.7 cm）、今はそこへ（2.0 − 1）× 頭打ち × スロットル ÷ 120 がその刻みで乗ります【導】。
  - `fa_s1` の 1 行（t=79.9・sw=160・err 11.7 cm）は蹴りだけの大きさです。上げを伴うずれを踏んだ証拠は、5 本に在りません。
  - 新しい形では `PanT` が速さに連続で効くので、照合の線（`XGearCCMovement.cpp:1157` の 0.06 秒）の内のずれは、旗 128 なしの位置の戻しとして出えます。旗の付いた行だけ数えると漏れます。
- **判-3（N-13）**: 形 A の 5 本は両側 `PktLag 50`・両側同じ `xgear.CC5tP` です（各ログの `[CC-5T]` と `PktLag set to 50` で読みました）。足りない物は次のとおりです。
  - 自機が踏んだ回数（依頼の (i)）。サーバーの終わりの行は全機の和だけです。
  - 今の HEAD のゲート（依頼の (ii)）。
  - 段 3 と段 2 を含むビルドでの新しい形のうち、終わりの行が在るのは `fa_s2` だけです（`fa_s3` の `server.log` に行が無い）。

## 3. 守っている（差分の新しい物の全部）

**段 1（運動）**

| 決まり | 物 | どこで守っているか |
|---|---|---|
| N-3 | `PanShortApply`・`PanelFactor` の新しい枝 | 欄だけを読む。数は機体が入れる（`XGearCCPawn.cpp:2694-2696`）。道具の cvar の数は 63 のまま |
| N-4（依頼の (a)）| `bPanEnterStep` | `XGearCCMovement.cpp:1312` で毎刻み倒し、`:1328` で立て、同じ刻みの `:1361-1362` で使って倒す。元は状態の欄（`PanT`・`PanOwnT`・位置・`ClkStep`）と表だけ。踏み直し（`:1109-1121`）も同じ `StepOnce` を通る |
| N-4 | `PanT`・`PanPrevT`・`Ext*`・`EnvMps` | 状態の一覧に在る（`XGearCCMovement.h:26`）。状態の欄は足していない |
| N-4 | `PanEnters`・`PanSteps`・`PanSnaps` | 一覧に無い = 手元は踏み直しで多く数える（行にそう書いてある）。規則は読まない（読むのは `XGearCCSkills.cpp:1353` のログと台本だけ）|
| N-5 | 新しい形の残り | 刻みの数で進む状態の欄 |
| N-14 | 親だけの近道 | 無い（道具 0）|
| N-10 | 分身 | 新しい欄は `PanKIn` と同じ塊で入る（`XGearCCPawn.cpp:2691-2700`）。`PanT` は出た時に写す（`XGearCCSkills.cpp:578`）。本体と違う形にする枝は読んだ範囲に無い |

**依頼の (c)（両側の値）**: 倍率だけが区画の `AllyPct` で届きます（`XGearCCPawn.cpp:2738`）。`PanelShape`・`PanelSec`・`PanelBleed` は各側の手元の `AltP` です。前の裁き（`net_audit_tune1_d.md:15` = Cheat の口・出荷は表の値で両側同じ）と同じ扱いで、破にしません。

**依頼の (d)（口を切った時）**: 守っています。
- 新しい枝は全部 `bPanShort`（`XGearCCMovement.cpp:1313`・`:1589`）と `xgear.CCTuneB` のビット 8（`XGearCCCfg.cpp:535`）の内です。
- 証拠 = `det_t32_n1.txt`（50 / 50）・`det_t32_n2.txt`（56 / 56）。`tools/look/cc_final/s5/t32_n1.jsonl`・`t32_n2.jsonl` の `exec` は `xgear.CCTuneB 7, xgear.CC5tP PanelShape=0` です。
- 切ったのはこの 2 つだけで、見えの口は入のままです。種 1 でサポートの bot は Q を 4 回ずつ使っています（前の枝は通っている）。

**段 3**

| 決まり | 物 | どこで守っているか |
|---|---|---|
| N-1 | `CloneCdSecOf` → `K.CloneReadyAt` | サーバーの規則だけが書く（`XGearCCSkills.cpp:910`）|
| N-10・N-11 | 再使用の配り方 | 変えていない。HUD は届いた残りから全体を数える（`XGearCCHUDLook.cpp:1116`）= 手元に 16 の定数は無い |

**段 2（見え）**

| 決まり | 物 | どこで守っているか |
|---|---|---|
| N-1・N-7・N-10 | ドームの欄 Q0〜Q6・当たりの光 | 手元の材の欄だけ（`XGearCCCombatView7.cpp:109-121`）。当たりの点は手元の見せ弾（`XGearCCCombatView6.cpp:107`）で、当たりもダメージも付かない |
| N-10 | 加速パネルの案 A / B | `bMine`（`XGearCCCombatView7.cpp:70`・`:172`）の内だけ。配る物は増えていない |
| N-2 | `xgear.CCFxTune3`・`xgear.CCFxPanelLook`・証人 `NTn3`・`NTn3Hit` | 手元の見えとログだけ。GameMode を読まない |
| — | 確かめの口 `xgear.CCFxDomePh/Bolt/Hit/Q` | 宣言も中身も出荷の囲いの内（`XGearCCFx2.cpp:87-93`・`:455-465`）|
| — | 重さの口 `xgear.CCFxABFrames/At` | 中身は囲いの内（`XGearCCFx2.cpp:582-634`）。宣言は外（`:104-106`）= 出荷では何もしない口 |
| — | 材の式（`x2_shaders.py`）・content 30 の `XG_X2_MATS` | 式と建てる工程だけ |

**リグ**

| 物 | 扉 |
|---|---|
| 台本 54・55〜60 | サーバーの `xgear.CCRuleTest`（既定 0）の内。`TickTest` に出荷の囲いは無く口に Cheat の印も無い = 前からの形（台本 1〜52 と同じ。前の裁き = `net_audit_stage4_w1.md:103`「出荷の版で閉じる一覧」）|
| 場面 15 以降 | 時間の伸び縮みに触らない（`XGearCCRules.cpp:1884`）|
| 撮る口 11・12 | `xgear.CCShotPair`（Cheat）かつ `NM_Standalone`（`XGearCCGameMode.cpp:1094-1096`）|
| 証人の行 | ログだけ（`XGearCCPawn.cpp:2509-2510`）|

**そのほか**
- N-6・N-9・N-16・N-17: 触れていません（N-17 は道具 0）。
- N-12: 口と複製の変数は足していません。
- N-15: PRISMFALL・共通の部品は差分に無い。
- U-1: 当たらない（HUD・UI の部品に触れていない）。

## 4. 軽い指摘

1. `XGearCCPawn.cpp:2509-2510`: `PanSteps` は `int64`（`XGearCCMovement.h:109`）なのに書式が `%d` です。サーバーの行（`XGearCCSkills.cpp:1354`）は `%lld`。
2. `XGearCCMovement.cpp:1589` の条件に `bPanTune` が無い。試合の途中でビットを切ると `bPanShort` と `PanT` が残り、下げが働き続けます（開発の時だけ・両側は同じ）。
3. `xgear.CCFxABFrames` は網の形でも手元で時間を止めます（`XGearCCFx2.cpp:595`）。撮る口と同じ「1 人の時だけ」の扉がありません（出荷の囲いの内・既定 0）。
4. STATE [T3-1b] は 5 本とも「07:05〜07:16・t3_2j」ですが、`fa_s1` のログは 05:38〜05:40 です（段 3・段 2 のコミットより前。運動のコードは `4a157dc8` の 1 つだけで HEAD と同じ）。
5. 新しい形で走った事はサーバーの行から読めます。加速していた刻み ÷ 始まった回数 = `fa_o1` 450・`fa_o2` 473 / `fa_s1` 150・`fa_s2` 140【導】。
6. 台本 54 の速さの跡は STATE に無く、コミット `35b01acd` の文だけです。
7. ブースト中に踏むと、ブーストの最高速 × 2 へ一度に上がります（台本 54 はブーストなし）。
8. パネルの上に居続けると 0.6 秒ごとに満へ戻り、速さを上げ直します（`:1316`・蹴りと回数は増えない）。7 と 8 は網の決まりの外で、Ric が実走で見る物です。
9. `XGearCCRules.cpp` の台本 54〜60 は bot の入力・位置・再使用を直に書きます（台本の口の内だけ）。

## 5. 閉じのゲートで見る行

- 台本 37 の全段、とくに ⑥ の「押した後の最高」。直す前に既定で落ちる事、`PanelShape=0` で通る事を先に見ます。
- 形 A: `[CC-TUNE] 自機 … 踏んだ N 回・速さを上げた M 回`（手元は踏み直しの分 多い）とサーバーの終わりの「加速が始まった」「規則が退けて取り消した」。
- 形 A: `[CC-NETCAUSE] 戻し` は旗 128 の行だけでなく、踏んだ時刻の前後の行も読みます。
- 出荷のコンパイル（`XGearCCFx2.cpp` に `RHI.h`・`RHIStats.h` を足した・口が増えた）。
- 破-1 を直した後の同じ種: 口を切った形 ↔ `z_det_n` / `z_det_o`、と新しい既定の基準。
- 状態の欄を足すなら `xgear.CCStateTest` と網の道具の回し直し。

## 6. 台帳・docs に足す物

JSON の行は無し（口 5・複製の変数 77 のまま）。注の文だけです。

- `data/cc_net_registry.json` の「docs/78 §5z-17（ビット 128）: PanT（加速パネルの加速の残り）…」の注、と `docs/86_CC_Network_Design.md:195` の行に足す文:
  「tune3（docs/78 §5z-20）: 加速の形 = 踏んだ刻みに頭打ち × 倍率まで上げ、残り PanT の 2 乗で 1.2 秒かけて戻る。状態の欄は増えない。数の上書き PanelShape・PanelSec・PanelBleed は手元の値 = 形 A では両側に入れる（Cheat の口）。規則が退けた時は速さの上げも戻す（破-1 を直した後の形で書く）。」
- `docs/86` の分身の行（`:192`）か docs/89 の追記:
  「分身の再使用 16 → 12 秒（xgear.CCTuneB のビット 8・サーバーだけ・配る物は変わらない）。」
- `docs/89_CC_Game_Design.md:138`（影分身 16 秒）と `:447`（加速パネル × 1.5 を 3 秒）は今の既定と違います。

## 7. 使った道具

- `py -3 -X utf8 tools/net/xgear_net_audit.py`
- `git diff --stat fa802ed6..HEAD -- tools/ue/cpp_src/XGear`
- `git diff fa802ed6..HEAD -- <各ファイル>`（XGear の 14 ファイル・`tools/vfx/x2_shaders.py`・`tools/ue/30_build_cc_vfx2.py`）
- `git diff --stat fa802ed6..HEAD -- data/cc_net_registry.json docs/86… docs/89… tools/net …`
- `git diff 26401ede..HEAD --stat -- tools/ue/cpp_src/XGear`
- `git log --format=… fa802ed6..HEAD [-- 運動・機体・設定・スキルのファイル]`
- `git show --stat 35b01acd`
- `git show HEAD:docs/86_CC_Network_Design.md`・`git show HEAD:data/cc_net_registry.json`
- `git status --short`
- Read / Grep / Glob（コード・docs・STATE・前の監査の報告・`C:/xgear_tools/tune3/fa_*` のログ・`C:/xgear_tools/board/det_t32_*.txt`・`tools/look/cc_final/s5/t32_n*.jsonl`）

決まりの外の事: Bash の中で、許された命令のほかに `cd`・`ls`・`wc`・`head`・`sed`・`cut`・`awk`・`grep`・`git status` を使いました（読むだけ）。ファイルは 1 つも書いていません。UE・ビルド・ゲートは走らせていません。
