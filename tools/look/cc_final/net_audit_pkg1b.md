# 網の監査 PKG1b の記録（Ric の答えの後の続き・計器の許可表とビルドの旗）

> 監査役 = 記憶の無い新しい役（xgear-net-auditor・モデル Fable）。2026-12-18。「CC の扱い」より上は監査役の返りをそのまま保存した物（監査役はファイルを書けない）。前の回 = `net_audit_pkg1.md`。

# 網の監査 PKG1b（計器の許可表・ビルドの旗・撮る口 17 の揺れの時計・輪の先読み / 読むだけ）

範囲: `git diff 995baceb..7de3c739 -- tools/ue/cpp_src/XGear docs/86_CC_Network_Design.md`（C++ 9 ファイル + docs/86 の 1 行）。
作業ツリーの C++ は 7de3c739 と差分 0。UE・ビルド・ゲートは走らせていない。ファイルは 1 つも変えていない。
略: Pb = XGearCCProbe.cpp / Ph = XGearCCProbe.h / GM = XGearCCGameMode.cpp / Pw = XGearCCPawn.cpp / Cfg = XGearCCCfg.cpp / HL = XGearCCHUDLook.cpp / CV = XGearCCCombatView.cpp。

守る線についての申告:
- 打ってよい一覧の外の読むだけの命令を打った（`git status --short`・`git grep`・`awk`・`wc`・`tail`・`cut`・`head`）。どれも書き込みは無い。
- `tools/net/xgear_probe_allow.py` は走らせていない（Read で読んだ）。
- エンジンの源（UE_5.7）は、下に行番号を書いた所だけ読んだ。

## 結論

**直してから（破っている 1 件）。判断できない 7 件。**

- 前の監査の「破-1」（計器が Cheat の印の口を製品の版で開ける）は、コードの読みでは閉じた。表を通って置ける Cheat の印の口は 5 個で、どれも網の形で規則・配る物・見通しの門に届かない。
- ただし docs/86:226 に足した文「見通しの門・規則・配る物を変える口は表に入れない」は、表と合っていない。うち 1 つ（`xgear.CCFxSet 0`）は、離れたクライアントで手元の門（透明・見通し）が外れる道になる。この口は Cheat の印が無いので、計器が開けた道ではなく、旗 0 の配る版でも ini で置ける。
- このコミットは「ビルドの前」なので、旗 0 の exe・形 A・同じ種・画素の証拠はどれもまだ無い。

道具: 通った（`[NET-AUDIT] 全部の行が線の内`・CC のファイル 83・口 5・複製の変数 83）。道具は許可表も Cheat の印も見ないので、下の 破-A を覆っていない。

## 破っている

**破-A（docs/86:226 の足した文に、許可表が反する。N-10 の目の物差し + docs/86 §6 の 174 行・189 行）**

A-1. `xgear.CCFxSet`（Pb:75）= 0 で、手元の透明の門と見通しの門が外れる枝が在る。
- 何が起きているか:
  - CV:306 `bFx2h = XGearCCFx2::On(W)` は `GFxSet >= 1`（XGearCCFx2.cpp:270・XGearCCFx2.h:22）。
  - 新しい道（CV:313-375）は、見せ弾が機体に当たった所の効果を `bShow = !P->bDead && !P->IsLookGone() && HitFlashGate(...)`（CV:322）の内側だけで出す。注釈は「見えない敵の位置を光で教えない = 基準 M18」（CV:315）。
  - 前の道（CV:376-378）は `XGearCCVfx::Hit(W, Hit.ImpactPoint, …, P != nullptr, …)` をそのまま呼ぶ。`Hit`（XGearCCVfx.cpp:186-194）の中に門は無い。
  - 見せ弾の線は撃った側のチームだけを除き（CV:263）、Pawn の箱に当たる（CV:227-230）。= 透明の敵・見通しの無い敵に味方の見せ弾が当たった所に、当たりの効果が出る。
- 口の素性: Cheat の印なし（XGearCCFx2.cpp:31-32）。製品の版でも Engine.ini の `[ConsoleVariables]` が当たり（ConfigCacheIni.cpp:6665）、印の無い口は置ける（ConfigUtilities.cpp:336 `bAllowChange = !bCheatFlag || bAllowCheating`）。
- なぜ反するか: docs/86:226 と Pb:45 が「見通しの門を変える口は表に入れない」と書いている。docs/86:174・189 は敵の機体に付く物に `IsLookGone` と見通しの門を求めている。透明の音の行（docs/86:190）は「出荷の版の ini で広げられない = チートの口」を歯止めに取っている。
- 確かめていない事: 走らせて再現していない（読みだけ）。`!bFx2` のほかの枝（CV:90-91 の砲口・CV:292-294 の天蓋・CV:513-514）は 1 つずつ門を読んでいない。撃破の効果は枝の前に門が在る（XGearCCVfx.cpp:453-461）。状態の効果は前の道でも門を通る（CV:137-146。`Gap()` は `On(W, 2)` を含む = XGearCCFx2.cpp:451）。
- 直し方: CV:377 の前の道にも同じ門を掛ける（`P` が在る時は `!P->IsLookGone() && XGearCCVfx::HitFlashGate(W, P, LocalTeam)`）。これで計器の道と ini の道の両方が閉じる。表から外すだけでは ini の道が残り、撮りの台本 `STATIC`（xgear_probe_allow.py:37 が `xgear.CCFxSet 0` を使う）も落ちる。
- 直す前に計器で見る物: 形 A・クライアントに `xgear.CCFxSet 0`・敵のジャマーを透明にして味方が撃つ → 敵の位置の当たりの効果の数（0 のはず）。

A-2. 「規則・配る物を変える口は表に入れない」と、表の 9 行。
- 当たる行: `xgear.CCMatch`・`CCMatchSec`・`CCEndgameSec`・`CCPreSec`（XGearCCRules.cpp:27-36 → :107・:166-167・:191。`MatchLengthSec`・`EndgameAtSec` は配る値）/ `CCBots`（XGearCCBots.cpp:25 → :96 → GM:1445）/ `CCBotPlayer`（XGearCCBots.cpp:87 → :175・:299）/ `CCRole`（GM:190 → :804・:903-916・:1467）/ `CCTeamColor`（GM:361 → :376-393 = 複製の `BlueTeam` を書く）/ `xgear.SmokeSec`（XGearGameMode.cpp:205 → :540-587 = プロセスを終える）。
- 実害の読み: 9 個とも読む側は権限の側（GameMode・規則・bot を回す役）だけ。離れたクライアントで置いても読む所が無い。9 個とも Cheat の印が無く、前から ini で置ける（stage5_a L-9 の既知）。docs/86:225「リッスンの親は不正できる」の内で、計器が新しく開けた道ではない。
- 直し方: 文を実際の線に合わせる。例「監査 破-1 が名指しした 17 個（Cheat の印の付いた見通しの門・規則・配る物の口）は表に入れない。表に在る規則の口は Cheat の印の無い口で、効くのは権限の側だけ」。Pb:45 の注釈も同じ。

## 問い a への答え

### a-1. 「破-1」は閉じたか = コードの読みでは閉じた

- `-XGearExec` は `AllowFind(Name, 1)` を通った名前だけを扱う（Pb:171-174）。`GEngine->Exec` と `IConsoleCommand::Execute` の呼び出しは Pb に無い（include の `OutputDeviceNull.h` も消えた）。
- 表の 37 行のうち Cheat の印が付くのは 5 個: `xgear.Shell`（XGearShell.cpp:33-35）・`xgear.CCShotPair`（GM:114-115）・`xgear.CCShotList`（GM:113）・`xgear.CCShotBobT`（GM:112）・`xgear.CCHudMock`（Cfg:488）。計器が新しく開けるのはこの 5 個だけ。
  - `Shell`: 読むのは `ShellEnabled()`（GM:748 ほか）。入口の役を使うかだけ。
  - `CCShotPair`・`CCShotList`・`CCShotBobT`: 撮る口が始まるのは `NM_Standalone` の時だけ（GM:1387-1389・:2347・:1372）。網の形では普通の枚だけ。GameMode は離れたクライアントに無い。
  - `CCHudMock`: HUD が本物の数の代わりに固定の見本を描く（HL:3990-4070・4317-4318・4552-4567・4649-4701・4727-4775・5264-5317）。敵の値は増えない。口・入力の止めは呼ばない（下の文の食い違い 6 だけ例外）。
- 破-1 が名指しした 17 個は表に無い（表を目で読んだ。道具の DENY = xgear_probe_allow.py:32-34 と同じ並び）。

### a-2. 37 行の 1 つずつ

「印」= Cheat の印。「離れた側」= 離れたクライアントで置いた時。

| 名前（Pb の行） | 印 | 宣言 → 読む側 | 離れた側 | 判定 |
|---|---|---|---|---|
| `xgear.Shell`（49） | 有 | XGearShell.cpp:33 → `ShellEnabled()` GM:748 ほか | 手元の入口だけ | 守 |
| `xgear.CCMatch`（50） | 無 | Rules:27 → :107 → GM:1436 | 読む所なし | 破 A-2 |
| `xgear.CCPreSec`（51） | 無 | Rules:36 → :191 | 読む所なし | 破 A-2 |
| `xgear.CCMatchSec`（52） | 無 | Rules:30 → :166 | 読む所なし | 破 A-2 |
| `xgear.CCEndgameSec`（53） | 無 | Rules:34 → :167 | 読む所なし | 破 A-2 |
| `xgear.CCBots`（54） | 無 | Bots:25 → :96 → GM:1445 | 読む所なし | 破 A-2 |
| `xgear.CCBotPlayer`（55） | 無 | Bots:87 → :175・:299 | 読む所なし（親の自機だけ bot が操る） | 破 A-2 |
| `xgear.CCRole`（56） | 無 | GM:190 → :804・:903-916・:1467 | 読む所なし | 破 A-2 + 文 2 |
| `xgear.AutoPilot`（57） | 無 | XGearPawn.cpp:187 → 同ファイルだけ | CC の機体は読まない（文は合う） | 守 |
| `xgear.SmokeSec`（58） | 無 | XGearGameMode.cpp:205 → :522-587 | 読む所なし | 破 A-2 |
| `xgear.ShotSec`（59） | 無 | XGearGameMode.cpp:213 → :345-367 | 読む所なし（枚だけ） | 守 |
| `xgear.CCIdleFwd`（60） | 無 | Cfg:47 → Pw:2045（`PollInput`） | 自分のスロットルが 0 になる | 守（下の注） |
| `DisableAllScreenMessages`（61） | — | Pb:175-180 = 旗を直に下ろす | 手元の字だけ | 守 |
| `xgear.CCShotEvent`（63） | 無 | GM:134 → :1349 | 読む所なし | 守 |
| `xgear.CCShotEvery`（64） | 無 | GM:104 → :1067・:1365 | 読む所なし | 守 |
| `xgear.CCShotPair`（65） | 有 | GM:114 → :1389・:2347 | 読む所なし | 守 + 文 3 |
| `xgear.CCShotList`（66） | 有 | GM:113 → :1207 | 読む所なし | 守 + 文 4 |
| `xgear.CCShotBobT`（67） | 有 | GM:112 → :1225 | 読む所なし | 守 |
| `xgear.CCFlowRig`・`Bot`・`Set`・`Prac`（68-71） | 無 | GM:148・171・174・177 → GameMode の中だけ | 読む所なし | 守（読む側の中身は 1 行ずつ読んでいない） |
| `xgear.CCH4RadialWarm`（72） | 無 | HL:4288 → :4303 | HUD の板 1 枚 | 守 |
| `xgear.ProbeLoad`（73） | — | Pb:181-191 = `/Game/` の下・`..` と空白を退けて `LoadPackage` | パッケージを 1 つ読むだけ | 守 |
| `xgear.CCFxSet`（75） | 無 | Fx2:31 → 見えの 11 ファイル + GM:2591 | 0 で門が外れる | **破 A-1** + 文 5 |
| `xgear.CCSkyT`（76） | 無 | XGearCCSkyFlow.cpp:11 → BoardView:3102・Sound:1051 | 自分の空が止まる | Ric の判定へ（下の注） |
| `xgear.CCTeamColor`（77） | 無 | GM:361 → :376-393・:849 | 何も起きない（`NM_Client` で戻る） | 破 A-2 + 文 1 |
| `xgear.CCHudMock`（79） | 有 | Cfg:488 → :616-622 → HL の 12 か所 | 自分の HUD が見本の数になる | 守 + 文 6 |
| `xgear.CCHudMockAllyHp`・`AllyN`（80-81） | 無 | HL:623・628 → :4564・4567・4681 | 見本の場面の中だけ | 守 |
| `xgear.CCH4MapMock`（82） | 無 | Cfg:512 → HL:6821 | M を押したのと同じ | 守 |
| `xgear.CCH4KillMock`・`KillAt`・`KillNotice`（83-85） | 無 | HL:4844-4850 → :5154・5188-5193・5317 | 手元の知らせだけ | 守 |
| `xgear.CCResp4MockRun`・`MockAt`・`BlinkAt`（86-88） | 無 | Cfg:580・HL:5238-5240 → HL:5276-5278・5374・5443・5577 | 見本の場面の中だけ | 守 |

注:
- `CCIdleFwd`: 入力を作る側だけで、運動の刻みは読まない（N-3 は守）。0 にすると「入力なし・ブレーキなしでスロットル 0」が送れる。サーバーが受ける値の範囲の内で、止まる事自体は B でもできる。
- `CCSkyT`: 固定すると、その画面では終盤の暗闇の重みも時刻から読むので掛からない（BoardView:3101-3103・3168）。見えだけ。`xgear.CCDark`・`CCNight`・`CCKitEV` も印が無く同じ事ができる。tune7 J-3（見えの口を出荷の版でどう扱うか = 決まりが無い）の類で、計器が開けた道ではない。

### a-3. 表の What の文が振る舞いと合わない所

1. `xgear.CCTeamColor`「手元の描く色だけ」: サーバーが複製の `GS->BlueTeam` を書き、全員の色が替わる（GM:379-392）。離れたクライアントで置くと何も起きない。口 3（今すぐ引き直す）も在る。
2. `xgear.CCRole`「自機の役割」: 権限の側で、人が操る機体の全部の `RoleIdx` を `AssignRole` を通さずに替える（GM:907-915）。入ってきた人の希望の役にも使う（GM:1467）。
3. `xgear.CCShotPair`「17 = …」: 番号は何でも通る。1〜6 は GM:1070 の `SetCv` が表を通さずに固定の 9 個（`CCHudLook`・`CCFxLook`・`CCHud`・`CCHudFontSet`・`CCHudBlur`・`CCTeamRim`・`CCHudKillMark`・`CCPhaseGrade`・`CCPhaseGradeSnap`）を置く（GM:1081-1336）。9 個とも Cheat の印は無い。7〜16 は製品の版で項目の口が全部退けられ（`xgear.CCHud`・`CCHudPartHide` などが表の所 2 に無い）、中身の同じ枚が名前だけ違って出る。
4. `xgear.CCShotList`「項目の口もこの表を通る」: 通るのは製品の版だけ（GM:2647-2649）。Pb:17「開発の版でも同じ表を通す」は `-XGearExec` の事で、項目には当たらない。= 開発の版の空走りでは S の行が 0 のままで、項目が表の外でも分からない（道具 xgear_probe_allow.py は両方を見る）。
5. `xgear.CCFxSet`「0 = 場の粒を止める」: 0 は前の VFX の道の全部（手触りも切・破 A-1 の枝を含む）。権限の側の決着の間（`xgear.CCEndHoldSec`）も `On(W, 3)` を読む（GM:2591）。
6. `xgear.CCHudMock`「描くだけ」（Cfg:488 の文と REPORT §13a）: 見本 5 は HUD から会議の手元の状態を書く（HL:5929-5934 = `XGearCCMeet::Begin`・`SetMyRole(0)`・名簿）。作戦会議の段の最中に入っていると、時間切れの出撃のロールが 0 になる（GM:5798-5809）。導線を回す機械（1 人・親）の自分のロールだけで、敵の値には届かない。

### a-4. `ShotApply`・`ShotRestore`

- 製品の版: 項目の名前は `ShotCvarAllowed`（Pb:284-293 = 所 2）を通った物だけ控えて置く（GM:2647-2653）。`ShotRestore`（GM:2656-2675）は控えた名前だけを戻す。= 表の外の口を置く道は残らない。
- 旗 0 の製品の版: `ShotCvarAllowed` は常に偽（Ph:27）= 全部退ける。そもそも撮る口を起こす `CCShotPair`・`CCShotLayer`・`CCShotMenus` が Cheat の印つきで、届かない。
- 開発の版: 通さない（意図どおり・`-ExecCmds` が在る）。
- 置く・戻すは `NM_Standalone` の間だけ。途中で GameMode が終わると `EndPlay` が戻す（GM:2676-2688。口 1〜6 は戻さない = 前からの作り）。

### a-5. 表を通らずに口を置く道（この差分の周り）

| 所 | 名前の出どころ | 製品の版で届くか |
|---|---|---|
| GM:186-189 `CCSetCvarInt` | 固定の `xgear.CCMatch` だけ（GM:744・765・782・2730・2745） | 届く。印の無い口・製品の導線 |
| GM:1070 `SetCv`（撮る口 1〜6） | 固定の 9 個（上の 3） | 測る版で `CCShotPair 1〜6` の時だけ。印の無い口だけ |
| XGearCCHUD.cpp:215-239 | データ由来（`xgear.CCHudSeqVar`） | 起こす口 `CCHudSeq`・`CCHudSeqVar` が Cheat の印つき（:171-178）で表の外 = 届かない |
| XGearCCFilm.cpp:411・459 `GEngine->Exec` | 台本のファイル | 起こす口 `xgear.CCFilm` が Cheat の印つき（:37-39）= 届かない |
| XGearCCFx2.cpp:591・629 / XGearCCSoundRole.cpp:545 | データ由来 | `#if !UE_BUILD_SHIPPING` の内（582-634 / 505-548） |
| GM:2284 `RunAbCmds` → `GEngine->Exec` | データ由来（`xgear.CCFrameABCmdA/B`・印なし GM:223-227） | Exec の入口は製品の版で Cheat の印の口を止める（tune7_final:85 の読みを引いた・今回は源を読み直していない）。框のリグの起点が製品の版で届くかは読んでいない |
| XGearPerf.cpp:231・245 | 固定の類の表 | 名前は固定 |
| XGearLook.cpp:816-834 `ApplyExtra` | データ由来（`xgear.LookProbeExtra`） | **判断できない 5** |
| `-XGearFrameRec=`・`-XGearJoin=` | — | 口は置かない。記録と `SetClientTravel` 1 回（XGearCCFrameRec.cpp:61-73・78-87） |
| ini | — | 印の無い口は置ける（上のエンジンの行）。印つきは置けない |

## 問い b（ビルドの旗）

- 旗 0 の製品の版（コードの読み）:
  - Pb は `#if XGEAR_WITH_PROBE`（:25-295）で空。登録・引数の読み・表の字は入らない。
  - `On()` は常に偽（Ph:23）→ `HudMock()` は 0（Cfg:617-618）。
  - `Fact`・`Miss`・`Hit` は空（Ph:24-26）。`ShotCvarAllowed` は偽（Ph:27）。
  - `-XGearProbe=`・`-XGearExec=` を読むコードは Pb:244・250 だけ = 旗 0 では読む所が無い。エンジンが知らない引数をどう扱うかは源を読んでいない。
- 製品の版が黙って 1 になる道:
  - `#if XGEAR_WITH_PROBE` を使うのは Ph と Pb だけ（grep）。Ph が先に `CoreMinimal.h` を読む = `UE_BUILD_SHIPPING` は定義済み。
  - `-ProjectDefine:` は UBT に在り（TargetRules.cs:2624-2625）、エンジンでないモジュールの定義に足される（UEBuildModuleCPP.cs:2682）。`-ubtargs=` は BuildCookRun に在る（ProjectParams.cs:1041）。
  - `C:\UE\XGear5` の `*.cs`・`*.ini` に `XGEAR_WITH_PROBE` は 0 行（grep・無視の決まりで読み落とした恐れは残る）。
  - 残る道 1: 測る版の後に配る版を同じ Intermediate で建てた時に、前の物が残る事。REPORT §12 は UBT が引数の変わりで作り直すと書く（TargetMakefile.cs:749 = 今回は読んでいない）。→ 判断できない 3。
  - 残る道 2: `pkg_ship.sh:10` は旗が 0 でも 1 でも同じ既定の置き場 `C:\xgear_tools\pkg1\stage` へ出す。`xgear_pkg_check.py --want-probe` の既定は −1（見るだけ = 落とさない・:116・:352-353）。配る前に `--want-probe 0` を必ず渡す手順が歯止めの全部。
  - 残る道 3: Test の版は旗の既定が 1（`!UE_BUILD_SHIPPING`）で、`ShotApply` の確かめは Shipping だけ。Test の版を人に渡すなら同じ穴（今は渡す話は無い）。

## 問い c（`xgear.CCShotBobT`・`RigPinBobClock`）= 守っている

- `LAClock` はただの float（XGearCCPawn.h:400・UPROPERTY でない・複製しない）。読むのは Pw:3537-3538 だけで、`LAZ` → `TiltRoot->SetRelativeLocation`（Pw:3618・3623）にだけ届く。
- `TiltRoot` は見た目の根（Pw:287-288）。`Body` は当たり無し（Pw:292）。銃口は `Hull` から読む（Pw:2401-2404）。
- `Body` の世界の位置を読むのは見えのファイルと味方の影（Pw:699・723・770）だけ。規則・スキル・運動・bot・TeamState・SoundWorld に `VisRoot`・`TiltRoot`・`Body` の位置の読みは 0（grep）。
- 置くのは GM:1225 の 1 か所（grep）。条件は `Ph == 0 && ShotMode == 17 && GXGearCCShotBobT >= 0`。口 17 に入る道は GM:1389（`NM_Standalone`）だけ（GM:2355 は 7〜9・GM:1378 は 15）。
- 既定 −1 = 置かない。足した記録は口 17 の時だけ（GM:1226-1227）。

## 問い d（`xgear.CCH4RadialWarm`）= 網は守っている / 画素は判断できない 4

- HUD の描きの中だけ（HL:4300-4310 = `DrawH4Store` ← HL:4177）。足すのは `PartTex`（絵を 1 つ読む = XGearCCHudWidget.cpp:89-104）と、一覧への板 1 枚（HL:581-586）。世界・入力・口には触らない。
- 材は不透明度 = 絵 × `Col.a` × 満ち（25_import_cc_ui_parts.py:98）= 色の不透明度 0 なら 0（読み）。
- 静的な `WarmW`・`WarmN`: 世界が替わると数え直す（HL:4302・弱い参照の比べ）。同じプロセスに世界が 2 つ在る時（エディタの PIE で 2 人）は毎フレーム数え直し、板と記録の行が出続ける（製品では起きない）。
- 専用サーバー: HUD が作られない = 走らない（読み）。
- `GL` が空の間も `WarmN` は進む（HL:583 で戻る）= 最初の 30 回が空の間に当たると先読みは空振りする。

## 問い e（`packages.txt`・`Fact` の囲い）= 守っている

- 計器が切: `ProbePackages` は `ProbeEndFrame` と終わりの受け口からだけ呼ばれ、どちらも `bOn` の後に登録される（Pb:241-256）。
- 旗 0: コードごと無い。
- 中身は `/Game/` で始まるパッケージの名前の一覧（Pb:151）。世界・規則・複製に触らない。
- `Fact` の 5 か所（XGearCCBoard.cpp:189・225・Cfg:381・GM:800・XGearShell.cpp:152）は `On()` で囲った。Pw:462 は前から囲い。`Miss` の 4 か所（Cfg:366・404・723・774）は囲っていないが、書体が無い時の枝だけ。

## 問い f（引数なしの道）

- 型: `UCLASS`・`USTRUCT`・`UENUM`・`UFUNCTION`・`UPROPERTY`・`DOREPLIFETIME` の増減は 0（差分の grep）。XGearCCPawn.h の 2 つは inline の素の関数。
- 口（RPC）・複製の変数: 0。台帳 `data/cc_net_registry.json` はこの範囲で差分 0。
- 足した口（cvar）: 2 個（`xgear.CCShotBobT` = Cheat の印つき / `xgear.CCH4RadialWarm` = 印なし・HUD だけ）。
- 時計・乱数: 計器が切の時、足した読みは無い。
- **前と違う所（既定の道）**: `xgear.CCH4RadialWarm` の既定が 30 = 試合の HUD の最初の 30 回に、絵の読み 1 つ（試合の頭へ前倒し）・見えない板 1 枚・記録の行 `[CC-STORE] 長押しの輪の先読み` 1 行。手元の HUD だけ。重さは未測定。
- `Fact` の囲いで引数の式が評価されなくなった（GM:800 の `Brd()` など）。前の監査の読み（どれも読むだけ）のとおりなら振る舞いは同じ。
- 権限の側の計算へ届く差は、読みでは無い。走らせた証拠は無い → 判断できない 2。

## 問い g（docs/86:226 の 1 行）

| 文 | コード | 合うか |
|---|---|---|
| 計器は `XGEAR_WITH_PROBE=1` の測る版にだけ入る（既定 0 = コードごと無い） | Ph:9-11・Pb:25-295 | 合う（exe の証拠は未取得） |
| 測る版でも `-XGearExec` と撮る口 17 の項目は表の名前だけを置く | Pb:171-174・GM:2647-2649 | 合う。ただし撮る口 1〜6 は表を通さず固定の 9 個を置く（文 3） |
| 表の外は置かずに `probe.txt` に「退けた」と書く | Pb:173・206・284-293（S の行は 100 行まで・計器が入の時） | 合う |
| エンジンへ丸ごと渡す道は無い | Pb に `GEngine->Exec`・`Execute` 無し | 合う |
| 見通しの門・規則・配る物を変える口は表に入れない | 表の 10 行 | **合わない = 破-A** |
| 守り方 = `xgear_pkg_check.py --want-probe 0\|1` + `xgear_probe_allow.py` | :116・:337-356 / 在る | 合う（どちらも走らせていない・この版の出力は未取得） |
| `-XGearFrameRec=`・`-XGearJoin=` は配る版にも残る | XGearCCFrameRec.cpp:78-87 | 合う。ほかに残る引数は気づき 8 |

## 判断できない

1. **N-13**: この C++ で遅れ 100 ms の形 A を動かした証拠が無い（コミットの題が「ビルドの前」）。要る物 = 7de3c739 以降のビルドの形 A 3 / 3。
2. **(f) 同じ種**: 引数なしの道が前と同じという読みに、走らせた証拠が無い。要る物 = 同じ種 8 本が z3_det_* と文字まで同じ。先読みは HUD を描くランだけに効くので、基準のランが HUD を描く形かも一緒に。
3. **(b) 旗**: 旗 0 と 1 の exe がまだ無い。要る物:
   - 測る版 → 配る版の順に同じ Intermediate で建てた後の `xgear_pkg_check.py --want-probe 0` の F の行。逆の `--want-probe 1` も。
   - 旗 0 の exe に `-XGearProbe=… -XGearExec=…` を渡して何も出ない事。
   - 測る版に陰性対照の字（xgear_probe_allow.py:71-72）を渡した `probe.txt`（X の退け 5・S の退け 2）。
   - 旗 0 の証人には `-XGearCvarWitness=`（XGearPlatform.cpp:323）が使える。
4. **U-1（HUD の描く所に触った）**: 先読みの見えない板が 0 画素という画素の証拠が無い。台本 `day`・`day_nowarm` は輪が写るかを見る物で、板そのものは測らない（先読みの 30 回は撮る前に終わる読み）。要る物 = `xgear.CCH4RadialWarm` を大きくした枚と 0 の枚の、同じ瞬間の左上（80, 80）× 54 の箱の差 0。あわせて、直しが効いた証拠（開発の版で初回から輪が写る）と陰性対照（0 で写らない）。
5. **表を通らない道 `XGearLook.cpp:816-834`（この差分の外）**: `xgear.LookProbeExtra` の名前を :832 で直に `Set` する（Cheat の印を越える）。起こす口 `xgear.LookProbe`・`LookProbeExtra` は印なし（:124-137）で、`#if` の囲いも無い。走るのは PRISMFALL の F1 の世界と PRISMFALL の機体だけ（:1024・:1040）。世界が替わると戻さずに捨てる（:1031-1035）= 置いた値が残りうる。要る物 = 配る梱包（CC だけ）で F1 の世界へ入る道が在るか。在るなら旗 0 の版でも ini 1 行で Cheat の印の口が置ける。
6. **撮る口 1〜6 の先**: 前の HUD の見え（`xgear.CCHudLook 0〜2`）に見通しの門・透明の門が在るかは読んでいない。この口は印が無く前から ini で置けるので、計器の話ではない。要る物 = `CCHudLook` ごとの敵の印の枝。
7. **`CCFxSet 0` のほかの枝**: CV:90-91・292-294・513-514 と、`On(W, 2)`・`On(W, 3)` が偽の時の CombatView3〜6 の枝は、門を 1 つずつ読んでいない。破 A-1 を直す時に一緒に見る物。

## 守っている（差分の新しい物の全部）

- **N-1・N-7・N-8・N-9・N-16**: 規則の値を書く所・当たり・口（RPC）は足していない。
- **N-2**: HL と Pw に GameMode の読みは足していない（道具 0）。
- **N-3・N-4・N-5**: 運動のファイルに差分なし。`LAClock` は見た目だけ（問い c）。
- **N-6・N-17**: bot のファイルに差分なし。
- **N-10**: 複製の変数は足していない。計器の機体の行の鍵は「役割 / メッシュ」に替わった（Pw:466）= 分身と本物が同じ鍵と同じ値になる（前の監査の読みのまま）。
- **N-11・N-12**: 配る物 0・台帳の差分 0。
- **N-14**: GM:1222 の `GetFirstPlayerController` は撮るリグの記録だけ。運動・規則を分けない。
- **N-15**: XGearShell.cpp は `Fact` の囲い 1 行だけ。PRISMFALL のクラスに差分なし。表の `AutoPilot`・`SmokeSec`・`ShotSec` は PRISMFALL の口を置くだけ。
- 新しい物ごと:
  - `XGEAR_WITH_PROBE`（Ph:9-11・15-28・Pb:25・295）
  - `GAllow` 37 行・`AllowFind`（Pb:46-95）
  - `ProbeExec` の 4 つの枝（Pb:171-204）と結果の数（Pb:205）
  - `DisableAllScreenMessages` の直の旗（Pb:175-180）
  - `xgear.ProbeLoad`（Pb:181-191）
  - `ProbePackages`（Pb:145-156・238・255）
  - `ShotCvarAllowed`・S の行（Pb:284-293・109・135）
  - 事実の上限 400（Pb:265）・頭の行の版 2（Pb:124）・A の行（Pb:133）
  - `xgear.CCShotBobT` と止めた瞬間の枝（GM:111-112・1218-1228）
  - `ShotApply` の確かめ（GM:2647-2649）
  - `RigBobClock`・`RigPinBobClock`（XGearCCPawn.h:80-82）
  - `xgear.CCH4RadialWarm`・`WarmW`・`WarmN`（HL:4287-4288・4300-4310）
  - `Fact` の囲い 5 か所

## 気づき（決まりの外）

1. `ShotRestore` は口を戻すが、口が動かした先は戻らない。`xgear.CCTeamColor` を項目で置くと `BlueTeam` が替わり、口を 0 に戻しても元の色へ戻らない（GM:849 → :376-390 = 口 0 で引かない時は何もしない）。揺れの時計も戻さない（GM:1223 は記録だけ）。1 人の時だけ。
2. `packages.txt` は累計でなく「今 在るパッケージ」の一覧で、数が変わった時だけ書く（Pb:151-155）。GC で消えた物は載らず、数が同じで中身が替わった時は書き直さない = ゲート C2 が甘い側へずれる。
3. `xgear_pkg_check.py:338-340` は見つけた exe の 1 つ目だけを見る。置き場に exe が 2 つ在ると片方は見ない。
4. 測る版で `CCShotPair 7〜16` を使うと、項目が全部退けられた枚が正しい名前で残る（S の行は出る）。製品の版では口 17 だけ受ける形にすると取り違えが減る。
5. 開発の版の空走りで項目の退けを見たいなら、`ShotApply` が開発の版でも「退けるはず」を S の行に書く（置くのは止めない）形が要る。
6. `xgear.CCBotPlayer` は印が無い = 配る版の親は ini 1 行で自機を bot に操らせられる（stage5_a L-9 の「出荷では既定に固定」がまだ）。
7. `xgear.CCRole` は印が無い = 親は ini で繋いできた人の役まで替えられる（GM:909）。「親は不正できる」の内だが、`AssignRole` の確かめを通らない。
8. 配る版に残る起動の引数は docs/86:226 の 2 つだけではない: `-XGearJoinAt=`（XGearCCFrameRec.cpp:87）・`-XGearEntryCover=`・`-XGearPreloadEarly=`（XGearCCPreload.cpp:98・118）・`-XGearCvarWitness=`・`-XGearCvarWitnessLate=`（XGearPlatform.cpp:326・377）・`-XGearNoSavedSettings`・`-XGearSettingsFile=`・`-XGearColorRoll`（GM:372-373・Cfg:966 = 走行の型の自動も替える）。囲いは FrameRec の外は 1 つずつ読んでいない。
9. 先読みは試合の HUD の最初のフレームで絵を同期で読む。重さは未測定（軽さの方針）。前倒しの一覧（XGearCCPreload）へ足す形も在る。
10. 項目の名前は枚のファイル名にそのまま入る（GM:1211・1234）。`\..\` を含む名前で置き場の外に PNG を書ける。手元の人の権限の内。

## 台帳に足す行

無し（口と複製の変数は 0）。

## 見たファイル

- `C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear\XGearCCProbe.cpp`・`XGearCCProbe.h`
- `…\XGearCCGameMode.cpp`・`XGearCCPawn.cpp`・`XGearCCPawn.h`・`XGearCCCfg.cpp`・`XGearCCHUDLook.cpp`・`XGearCCHUD.cpp`・`XGearCCHudWidget.cpp`
- `…\XGearCCCombatView.cpp`・`XGearCCVfx.cpp`・`XGearCCFx2.cpp`・`XGearCCFx2.h`・`XGearCCSkyFlow.cpp`・`XGearCCBoardView.cpp`・`XGearCCDark.cpp`
- `…\XGearCCBots.cpp`・`XGearCCRules.cpp`・`XGearCCFrameRec.cpp`・`XGearCCFilm.cpp`・`XGearCCMorning.cpp`・`XGearCCExt.cpp`
- `…\XGearShell.cpp`・`XGearGameMode.cpp`・`XGearPawn.cpp`・`XGearLook.cpp`・`XGearPerf.cpp`・`XGearPlatform.cpp`
- `C:\Users\佐藤　陸\prismfall\prismfall\docs\86_CC_Network_Design.md`・`docs\78_CORE_CONQUEST_Intake.md`（§5z-52・§5z-53）
- `C:\Users\佐藤　陸\prismfall\prismfall\tools\net\xgear_probe_allow.py`・`tools\net\xgear_pkg_check.py`・`tools\look\beta\pkg1\scripts\pkg_ship.sh`・`tools\look\beta\pkg1\REPORT_pkg1.md`・`tools\ue\25_import_cc_ui_parts.py`
- `C:\Users\佐藤　陸\prismfall\prismfall\tools\look\cc_final\net_audit_pkg1.md`・`net_audit_tune7.md`・`net_audit_tune7_final.md`
- エンジン: `C:\Program Files\Epic Games\UE_5.7\Engine\Source\Runtime\Core\Private\Misc\ConfigUtilities.cpp`（:318-392）・`ConfigCacheIni.cpp`（:6633-6665）・`Public\HAL\IConsoleManager.h`（:446-453）・`Public\Misc\Build.h`（:439-440）・`Programs\UnrealBuildTool\Configuration\TargetRules.cs`（:2624）・`UEBuildModuleCPP.cs`（:2682）・`Programs\AutomationTool\AutomationUtils\ProjectParams.cs`（:1041）

---

## CC の扱い（2026-12-18・ビルドの前・差し込み `tools/look/beta/pkg1/patches/k3_audit.py`）

| 指摘 | 扱い |
|---|---|
| 前の 破-1（計器が Cheat の印の口を開ける）| 監査役の読み = 閉じた（表の Cheat の印の口は 5 個・どれも規則・配る物・見通しの門に届かない）。走らせた証拠 = 測る版に陰性対照の字を渡した記録（退けた 7 行）を REPORT §14 に付ける |
| 破 A-1（`xgear.CCFxSet 0` = 前の VFX の道の機体への当たりの効果に、透明の門と見通しの門が無い）| **直す**。前から在った穴（口は印なし = 配る版でも ini で届く）。直し = 前の道にも新しい道と同じ門（`XGearCCCombatView.cpp`）。直す前に計器で再現 = 同じビルドで、前の作りへ戻す口 `xgear.CCVfxOldHitGate 0`（Cheat の印・許可表の外）と計器 `[CC-VFX-OLDHIT]`（門の外で出した数）→ 既定 1 で 0 になる事を見る。直しは監査役へ戻す |
| 破 A-2（足した文「規則・配る物を変える口は表に入れない」が表の 9 行と合わない）| 文を実際の線に直した（docs/86 §8・`XGearCCProbe.cpp` の注釈）= 名指しの 17 個は入れない・表の規則の口は印なしで権限の側だけ・表の Cheat の印の口は 5 個 |
| 表の文の食い違い 1〜6 | 表の What を振る舞いに合わせた（`CCTeamColor`・`CCRole`・`CCShotPair`・`CCShotList`・`CCFxSet`・`CCHudMock`）= REPORT §13a の表も作り直す |
| 文 3・気づき 4（撮る口 1〜16 は表を通らない固定の口を置く・項目が全部退けられた枚が正しい名前で残る）| 製品の版の `xgear.CCShotPair` は 0 と 17 だけ受ける（ほかは退けて記録）|
| 文 4・気づき 5（開発の版の空走りで項目の退けが見えない）| 項目の確かめを開発の版でも記録する（S の行「表の外」・置くのは止めない）|
| 問い b の残る道 2（旗 0 と 1 が同じ置き場へ出る）| 梱包の台本の既定の出す所を旗で分けた（測る版 = `pkg1\stage` / 配る版 = `pkg1\stage_dist`）。ゲートは `--want-probe 0 / 1` を必ず渡す（REPORT §14 の表）|
| 問い b の残る道 1・判 3（測る版 → 配る版の順に建てた後の exe）| 梱包 2 本の後に `xgear_pkg_check.py --want-probe` の F の行・旗 0 の exe に計器の引数を渡して何も出ない事・測る版の陰性対照 = REPORT §14 |
| 問い b の残る道 3（Test の版は旗の既定が 1）| 直していない。Test の版は作っていない・渡す話も無い = 台帳の行（配る時の点検）|
| 問い d（描く一覧が空の間も先読みの回数が進む）| 一覧が在る回だけ数える |
| 判 1・判 2（形 A・同じ種）| ゲート一式で取る（REPORT §16）|
| 判 4（先読みの見えない板が 0 画素か）| 同じ瞬間の 2 枚（先読み 0 と 大きい値）で、板の箱の差を数える（REPORT §14）|
| 判 5（`XGearLook.cpp` の `xgear.LookProbeExtra` = この差分の外・PRISMFALL の F1 の世界だけ）| 直していない = Ric へ報告（配る梱包は CC だけ・F1 のマップは梱包に無い = ゲート (a) の「配らない物」）。台帳の行 |
| 判 6・判 7（撮る口 1〜6 の先・`CCFxSet 0` のほかの枝）| 未読 = 残る。A-1 の直しの監査で一緒に見てもらう |
| 気づき 1（`ShotRestore` は口が動かした先を戻さない = チームの色）| 既知（hudfreeze は赤の場面を組の最後に置いている）= そのまま |
| 気づき 2（`packages.txt` が「今 在る物」）| 累計に直した |
| 気づき 3（exe が 2 つ在ると片方しか見ない）| 梱包の置き場に Shipping の exe は 1 つ = そのまま（F の行に見た exe の名前を出している）|
| 気づき 6・7（`CCBotPlayer`・`CCRole` は印なし = 親は ini で置ける）| この差分の外（前からの既知 stage5_a L-9）= Ric へ報告・台帳 |
| 気づき 8（配る版に残る起動の引数はほかにも在る）| docs/86 の文は「計器の 2 つを外す」の範囲。ほかの引数の一覧は REPORT §15 に 1 行 = 外すかは Ric の判断 |
| 気づき 9（先読みの重さ）| 未測定と書く（絵 1 つの読みを試合の頭へ前倒し・板 1 枚 × 30 回）|
| 気づき 10（項目の名前で置き場の外に PNG）| 手元の人の権限の内 = そのまま |
