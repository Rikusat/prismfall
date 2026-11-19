# CORE CONQUEST 完成フェーズ 段 0 — 今ある物の棚卸し（読むだけ）

- 調べた日: 2026-11-19 ／ 調べ方: grep・ls・find と読み（UE・ビルド・ゲートは走らせていない。コード・docs・git は触っていない）。
- 行の番号は `tools/ue/cpp_src/XGear/` の下のファイルの物（以下、ファイル名だけで書く）。数は「コメント行（`//` で始まる行）を除いた行数」と断った所以外は grep の一致の数。
- 「未確認」= 画面で見ていない・走らせていないので確かめられなかった物。

## 結論（10 行）

1. **そのまま使える物**: シェルの状態機械と画面の土台（`AXGearShell`・`UXGearShellScreen` の MkText / MkButton / PlaceFrac）・マップの読み直し（`ReloadToMap` + `?game=`）・設定の保存の抽象（`IXGearSettingsStore`）・ロスターの抽象（`IXGearSession`）・手続きの音の部品（`UXGearPulseSynth`）・火花（`AXGearShardBurst`・PF のクラスに依らない）・光の尾と床の筋（`FXGearLATrail`・CC で使用中）・性能と起動の計器（親の `AXGearGameMode`）・盤面のデータ（site 17・spawn 10・route 10・loop 14）。
2. **改造で使える物**: MODE_SELECT の登録簿（CC の行が無い・マップを替えない）・LOBBY（7 人固定）・RESULT（`AXGearPawn` と `AXGearF1GameMode` を直に読む）・SETTINGS（4 項目だけ・感度なし・CC の PlayerDefaults と繋がっていない）・弾（`AXGearShotProj` = 射手も的も `AXGearPawn` 固定・HP を削らない）・CC の経路追従（`LoopFollow` / `RigFollow` = 操縦の口 `SetDrive` はそのまま使える）。
3. **使えない物（作り直し）**: PF の HUD（`AXGearHUD` = `AXGearPawn` 31 行・`AXGearF1GameMode` 16 行に結び付き・CC の HUD は継いでいない）・PF の bot の頭（`UXGearBotBrain` = `AXGearPawn` 18 行・F1 7 行）・機体選択の画面（PF の profile 前提）。
4. **無い物**: CC の規則の全部（得点・時計・HP・制圧・武器・スキル・リスポーン = コードに 0）・CC の本番の入口（確認部屋だけ）・CC の音（0 か所）・音の資産（リポジトリも UE の Content も 0 個）・Niagara の自前の資産（0・コードの使用も 0）・プロジェクトのフォント資産（0 = エンジンの既定）・敵を見る AI / 目的地を選ぶ AI（CC に 0）・キルログ・ミニマップ（CC に 0）。
5. 🔴 依頼の前提との食い違い: 「PF には音がある」= 実体は **Guardian の接近音と足音 + 機体のフィードバック音（一発の低音）だけ**（波形の資産 0・`PlaySound` / `SpawnSound` / `AudioComponent` の一致 0）。「PF には HUD がある」= v195 で**試合中は照準と時計 + 生存ゲージ（v197 の暫定・XGearHUD.cpp:1651）だけ**が既定（残りは `xgear.HudLegacy 1` の裏）。
6. 🔴 盤面のデータの食い違い: `param players_per_team 5`（cc_halo_b.txt:20）に対し、コードの既定は 4 対 4（`xgear.CCTeamSize`・XGearCCGameMode.cpp:819-822）。出撃点は 1 チーム 5 つ在る。`session_sec 600`・`target_score 4000` は起動の行に印字するだけ（XGearCCGameMode.cpp:867-868）。

## 前提になる事実（クラスの継ぎ方と結び付き）

| クラス | 親 | 場所 |
|---|---|---|
| `AXGearCCGameMode` | `AXGearGameMode`（← `AGameModeBase`） | XGearCCGameMode.h:31 |
| `AXGearCCPawn` | `APawn`（`AXGearPawn` を継がない） | XGearCCPawn.h:23 |
| `UXGearCCMovement` | `UPawnMovementComponent` | XGearCCMovement.h:22 |
| `AXGearCCHUD` | `AHUD`（`AXGearHUD` を継がない） | XGearCCHUD.h:12 |
| `AXGearF1GameMode`（PF の規則） | `AXGearVSGameMode` ← `AXGearGameMode` | XGearF1GameMode.h:19 |
| `AXGearPawn`（PF の機体） | `APawn` | XGearPawn.h:78 |

PF・共通の部品が PF のクラスをどれだけ名指ししているか（コメント行を除いた行数・.cpp）:

| ファイル | `AXGearPawn` | `AXGearF1GameMode` | `XGearCC*` |
|---|---|---|---|
| XGearShotProj | 3 | 0 | 0 |
| XGearBotBrain | 18 | 7 | 0 |
| XGearHUD | 31 | 16 | 0 |
| XGearAudio | 0 | 0 | 0 |
| XGearVfx | 0 | 0 | 0 |
| XGearLATrail | 0 | 0 | 0 |
| XGearShell | 4 | 0 | 0 |
| XGearShellWidgets | 5 | 1 | 0 |
| XGearCaptureNet | 8 | 1 | 0 |
| XGearSemtex | 5 | 0 | 0 |
| XGearMashProj | 3 | 0 | 0 |
| XGearGearSelectWidget | 2 | 0 | 0 |

CC のゲートに「PRISMFALL のクラス 0 体」「PRISMFALL の規則のタグ 0 行」が在る（項目 10）。中身（tools/xgear_cc_guard.py:35-45・tools/xgear_gate_table.py:444-490）:
- クラス: `[CLASS-CENSUS]` = クラス名が XGear で始まる**アクタ**を数える（部品 = コンポーネントは数えない・XGearGameMode.h の計器）。許可表 `CC_CLASSES` = **4 種**（XGearCCGameMode・XGearCCPawn・XGearCCHUD・XGearShell）。これ以外のアクタが 1 体でも居れば落ちる。
- タグ: LogTemp の行頭の `[タグ]`。許可 = CC・CLASS-CENSUS・SPIN-CHK・SMOKE・SHELL・STAGE-LIST・STAGE-SELECT・PRAC-STAGE・PRAC-LIGHT・PRACTICE・HUD-PX・VFX・PLATFORM・SETTINGS・LA・LB・LC・GTPROBE と、頭が `CC-`・`LOOK-`・`PERF`・`VIS-`・`LA-`・`LB-`・`GTPROBE-` の物。
- = PF のアクタ（弾・火花・PE・bot の付いた PF の機体）を CC の世界へ置くと落ちる。使い回しは「作りを写す / 共通の部品へ切り出す / 許可表へ足す（中立の部品だけ）」になる。CC の規則のログは `[CC-…]` のタグで出せば許可表を触らずに済む。

---

## 1. シェル（画面の導線）

| 物 | 在る場所 | 何が出来るか | CC から | 理由 |
|---|---|---|---|---|
| 状態機械 `AXGearShell` | XGearShell.h:36-67（状態の enum）・:101（クラス）・XGearShell.cpp（1,575 行） | Boot / Title / ModeSelect / Lobby / GearSelect / Match / Result / Settings / Practice / Inspect / StageSelect の 11 状態。遷移は `Transition()` の 1 か所。Esc = 1 段戻る（XGearShell.cpp:1507-1517）| **そのまま**（状態と遷移）| 状態の持ち方に PF の規則は無い。CC の GameMode は既にこのシェルを自分で生んでいる（XGearCCGameMode.cpp:888-911）|
| TITLE | XGearShell.cpp:779-783・XGearShellWidgets.cpp:265-292（ボタン = START / PRACTICE / INSPECT / …）| 王の蓋（`AXGearKingLid` = PF のクラス）を建てて背景にする | **改造が要る** | CC のマップでは TITLE を出していない（王の蓋を建てさせないため・XGearCCGameMode.cpp:885-887）。TITLE は PF の正典マップ（XGear_F2）の上で出る前提 |
| MODE_SELECT | 登録簿 `Modes()` = XGearShell.cpp:253-265 ／ `RequestMode` = :1495-1505 | 行 = PRISMFALL（使える）・TIME ATTACK・SQUAD（どちらも COMING SOON）の 3 行 | **改造が要る** | 🔴 **CORE CONQUEST の行が無い**。`RequestMode` は `ModeIdx` を書いて LOBBY へ行くだけ = **マップも GameMode も替えない**（今居るマップ = F-2 でそのまま試合）|
| LOBBY | XGearShell.cpp:787-791・`IXGearSession`（XGearPlatform.h:77-91）・実装 XGearPlatform.cpp:59-136 | bot の名簿が 1 人ずつ着席 → MATCH FOUND → 3 秒 | **改造が要る** | 席の数 = 7 の定数（XGearPlatform.cpp:136 `Desired = 7`）。チームの列（4 対 4）・ロールの欄は無い。`FXGearRosterEntry`（XGearPlatform.h:69-75）にチームもロールも無い |
| GEAR_SELECT | XGearShell.cpp:792-803（シェルは画面を消すだけ）・描くのは `AXGearHUD::DrawGearSelect`（XGearHUD.h:83）と `UXGearGearSelectWidget` | PF の機体（profile）を数字キーで選ぶ | **使えない** | 描くのも入力も PF の HUD と `AXGearPawn::PendingProfileIdx`。CC のロール選択は新しく作る |
| MATCH | `BeginMatch` = XGearShell.cpp:763-772 | 機体の凍結を解く・フォーカスを返す・`XGearSession().StartMatch()` | **改造が要る** | 凍結は `AXGearPawn` だけ（`SetPawnsFrozen` = :745-759）。ただし CC の機体は自分でシェルの状態を読んで止まる（`AXGearCCPawn::IsFrozenByShell` = XGearCCPawn.cpp:411-420・シェルが居るなら Practice か Match のときだけ動く）= Match へ入れば動く作りは在る |
| 試合の終わり → RESULT | `NotifyMatchEnded` = XGearShell.cpp:1529-1532 | RESULT へ遷移 | **改造が要る** | 呼ぶのは PF だけ（XGearF1GameMode.cpp:3584 の 1 か所）。CC に呼ぶ所は無い（時計が無い）|
| RESULT | `UXGearResultScreen` = XGearShellWidgets.cpp:561-664 | 見出し「RESULT」・順位の行 7 行（順位・名前・スコア）・「この試合の合計 捕獲 / 奪取」「あなたのスコア・順位」・ボタン「もう一度」「タイトルへ」| **改造が要る** | 中身は `TActorIterator<AXGearPawn>` と `AXGearF1GameMode::V46Steals`・`XGearNet::Stats().Captures` を直に読む（:602-655）。CC では行が全部空になる。チーム別の表・勝敗・個人の撃破数の欄は無い。枠とボタンと「もう一度 = レベルの読み直し」（XGearShell.cpp:1545-1575）は使える |
| SETTINGS | `UXGearSettingsScreen` = XGearShellWidgets.cpp:667-720 | 表示: 名前・音量・画質・ウィンドウ・キー（表示だけ・PF のキー）・保存先。ボタン: 音量 +・画質 切替・戻る | **改造が要る** | スタブ。感度・キーの付け替え・CC のキーの表示は無い |
| 設定の保存の抽象（docs/53 §2c）| `IXGearSettingsStore`（XGearPlatform.h:103-110）・`FXGearSettings`（:93-99）・実装 `FXGearLocalSettingsStore`（XGearPlatform.cpp:140-・保存先 `Saved/XGearSettings.txt` = :191）| Load / Save / 保存先の説明・往復の検査（`XGearSettingsRoundTripCheck`）| **改造が要る**（仕組みはそのまま）| 🔴 項目は 4 つだけ（PlayerName・MasterVolume・QualityPreset・bBorderless）= **感度が無い**。保存は SETTINGS を出るときだけ（XGearShell.cpp:901）|
| CC の `PlayerDefaults` | XGearCCTuning.h:175-184 | 挙動の組 3・エイムの組 3・照準 0.160 °/カウント・自由アングル 0.096・方式・戻り方 | — | 🔴 **設定の保存と繋がっていない**（`XGearSettings` / `XGearSettingsStore` を CC のファイルで grep = 0 件。陽性対照 = XGearShell.cpp:901・XGearShellWidgets.cpp:688, 701, 706 に在る）。コメントにも「保存はまだ無い（C-6 で docs/53 §2 の置き場へ載せる）」（XGearCCTuning.h:171-173）。今は cvar と確認部屋のキーで変える |
| PRACTICE → CC の入口 | TITLE の PRACTICE → `RequestPractice`（XGearShell.cpp:1403）→ StageSelect → `RequestStage`（:1438-1472）→ `OpenLevel(マップ, "game=<7 列目>")` → 着いた世界の初回 Tick で `EnterPracticeStage`（:1411-1436）| ステージの登録簿 = `data/stages.txt`（stage 6 行 + tool 2 行）。CC の行 = `XGear_CC_BasinA`（盤面 A）と `XGear_CCK_HaloB`（盤面 B）・7 列目 = `/Script/XGear5.XGearCCGameMode` | **そのまま** | 動いている道（RUNBOOK の G〜AE 群の入口）。CC のマップへ直に起動したときは `XGearShellSetPendingStage` で確認部屋へ直行（XGearCCGameMode.cpp:902-906）|
| 🔴 CC の「試合」（本番）の入口 | — | — | **無い** | MODE_SELECT に行が無い・`RequestMode` はマップを替えない・CC の GameMode は起動すると必ず確認部屋へ行く（上の行）。`ReloadToMap(マップ, Options, …)`（XGearShell.cpp:1553-1568）は任意のマップ + `?game=` で開ける = 入口を作る部品は在る |
| シェルを飛ばす口 | `xgear.Shell 0`・`ready --nomenu`（XGearShell.h:11-15）| 無人リグはシェル無しで直に入る | **そのまま** | CC も `ShellEnabled()` が偽ならシェルを作らない（XGearCCGameMode.cpp:888）|

## 2. HUD の作り

**CC の HUD が今描いている物**（`AXGearCCHUD::DrawHUD` = XGearCCHUD.cpp:21-158。作り = **Canvas の直描き**〔`FCanvasTextItem` / `FCanvasLineItem` / `FCanvasTileItem`〕・UMG の使用 0。🔴 依頼は「XGearCCGameMode.cpp の中の描画」も挙げているが、**GameMode の中に画面への描画は無い**: `DrawItem / FCanvas / UCanvas / DrawDebug / AddOnScreenDebugMessage` をコメント行を除いて数えると XGearCCHUD.cpp 12・XGearCCExt.cpp 3・XGearCCExt.h 2・**XGearCCGameMode.cpp 0・XGearCCPawn.cpp 0・XGearCCMovement.cpp 0**。GameMode が持つのは HUD が読む値だけ）:

| # | 要素 | 行 |
|---|---|---|
| 1 | 見出し「CORE CONQUEST — 確認部屋（盤面の名前）」| :57 |
| 2 | 役割・速さ・舵・船体の寸法 | :58-60 |
| 3 | チーム色の候補の名前 | :61 |
| 4 | 挙動の組・最高速・旋回半径・ブーストの状態と % | :63-68 |
| 5 | エイムの組・感度・追従・照準の角 | :69-71 |
| 6 | 自由アングルの設定と状態 | :74-83 |
| 7 | キーの案内 3 行 | :84-86 |
| 8 | 可動橋の姿・仮の形の数（盤面 B）| :87-94 |
| 9 | 仮の形の札（世界の点を画面へ写す・最大 16 枚）| :95・XGearCCExt.cpp:850-891 |
| 10 | 照準（十字 4 本・画面の中心）| :98-110 |
| 11 | 「自由アングル・進行方向を固定」の札 | :112-122 |
| 12 | 船首の印（山形）| :124-140 |
| 13 | ブーストの計器（下・中央の帯 + 点火の下限の印）| :143-157 |

- 出す条件: シェルが Practice か Match のとき（:36-40）。切る = `xgear.CCHud 0`（:17-19）。寸法は画面の高さの比（:44-46）。
- 1〜9 は確認部屋の文字（製品の HUD ではない）。製品の表示は 10〜13 だけ。HP・時計・得点・コアの状態・ミニマップ・キルログ・スキルの CD は **無い**。

**PF の HUD**: `AXGearHUD`（XGearHUD.h:27・XGearHUD.cpp 3,533 行）。作り = **Canvas の直描き**（`AHUD::DrawText` / `DrawRect` / `DrawLine` 系・コメントを除いて 122 行）。UMG は機体選択の窓 1 つだけ（`UXGearGearSelectWidget`・XGearHUD.cpp:974-979）。v195 で試合中は**照準と時計 + 生存ゲージ（v197 の暫定 `DrawEvoGaugeProv` = XGearHUD.cpp:1651）だけ**が既定（`xgear.HudLegacy 1` で旧 HUD の全部 = XGearHUD.cpp:161-170）。

| PF の部品 | 場所 | CC から | 理由 |
|---|---|---|---|
| 板・枠の線・帯・輪（`DrawPanel` / `DrawFrameLine` / `DrawBar` / `DrawRing`）| XGearHUD.h:36-40 | **改造が要る** | `AXGearHUD` のメンバー関数。CC の HUD は継いでいない = 自由関数へ切り出すか、同じ物を書く。中身に PF の規則は無い |
| 名札（`DrawPlate` = 世界の点 → 画面）| XGearHUD.h:41 | **改造が要る** | 同上 |
| 状態の板（HP / EN / RPM）`DrawStatusPanel` | XGearHUD.h:45 | **使えない** | `AXGearPawn` の値を直に読む。旧 HUD の裏 |
| 時計と得点の帯 `DrawSessionBar` | XGearHUD.h:46 | **使えない**（配置の作法だけ参考）| PF のセッション時計・幕・順位を読む |
| レーダー `DrawRadar`（`RadarProject`）| XGearHUD.h:47, 148 | **使えない**（写す式だけ参考）| 地形・管轄・オーブを描く（敵は出さない裁定）。旧 HUD の裏 |
| 順位 `DrawRanking` | XGearHUD.h:48 | **使えない** | 個人の順位。CC はチーム戦 |
| 行動の帯 `DrawActionBar`・`DrawActionIcon`・`DrawVerbGlyph` | XGearHUD.h:49, 91, 97 | **改造が要る** | キーの印 + CD の作りはスキルの CD に近い。`AXGearPawn` を引数に取る |
| 戦況アナウンス（優先度のキュー）| XGearF1GameMode.h:117-122（`Announce`）| **使えない**（作りは参考）| キューが PF の GameMode の中 |
| 射撃のゲージ `DrawShotGauge`・照準 `DrawCrosshair` | XGearHUD.h:80-81 | **使えない** | CC は自前の照準を持つ（上の 10）|
| HUD の矩形のログ `[HUD-RECT]`（`LogHudRects`）| XGearHUD.cpp:172- | **改造が要る** | docs/78 §3.5 が「作法」として使い回す対象に挙げている。関数は `AXGearHUD` の中 |
| シェルの画面の部品（`MkText` / `MkButton` / `PlaceAt` / `PlaceFrac`）| XGearShellWidgets.h:30-76・.cpp:57-90 | **そのまま** | C++ で組む UMG・PF の規則なし。CC の画面（ロール選択・リザルト）の土台に使える |
| キルログ | — | **無い** | PF にも専用の部品は無い（全 .cpp / .h で KillLog / KillFeed / Minimap / MiniMap = コードの一致 0 件）|
| ミニマップ | — | **無い** | CC に 0。PF はレーダー（上）だけ |

**フォント**: プロジェクトのフォント資産は **0**（UE の Content で `FontFace|/Script/Engine.Font` を含む .uasset = 0・.ttf / .otf はリポジトリにも Content にも 0・Config の ini に Font の行 0）。全部エンジンの既定（`GEngine->GetSmallFont()` / `GetMediumFont()` / `GetLargeFont()`・シェルの UMG も `GetSmallFont()` を差す = XGearShellWidgets.cpp:73-78）。**日本語**: CC の HUD もシェルも日本語の文字列をこのフォントで描いている（XGearCCHUD.cpp:57 ほか）。Ric は RUNBOOK で HUD の案内を読んでいる = 出てはいる。どの字形（エンジンの代替フォント）で出ているか・大きい字での見えは **未確認**。

## 3. 音

| 数える物 | 数 | 確かめ方 |
|---|---|---|
| リポジトリの音のファイル（.wav / .ogg / .mp3 / .flac）| **0** | `find`（.git を除く）。audio / sound / sfx の名のフォルダも 0 |
| UE の Content（`C:\UE\XGear5\Content`・2,168 ファイル = uasset 2,136・umap 13・txt 18・ほか 1）の音の資産（SoundWave / SoundCue / MetaSoundSource / SoundAttenuation）| **0** | `grep -rlaE` で .uasset の中の型名を探した。陽性対照 = 同じやり方で NiagaraSystem / NiagaraEmitter は 9 個に当たる |
| `PlaySound` / `SpawnSound` / `AudioComponent` / `USoundBase` / `USoundWave` / `USoundCue`（全 .cpp / .h）| **0** | grep |
| 音の部品 | `UXGearPulseSynth`（`USynthComponent`・手続きの合成・波形の資産なし）= XGearAudio.h:98-137・XGearAudio.cpp（243 行）| |
| 音の種類（`EXGearSfx`）| 2（GuardianPulse・GuardianStep）= XGearAudio.h:31-36 | |
| 鳴らす所（`UXGearPulseSynth` / `XGearAudio::` / `SetPulse` / `TriggerThump`・XGearAudio.* を除く）| 15 行 = XGearWarden.cpp 10・XGearWarden.h 1・XGearPawn.cpp 2・XGearPawn.h 1・XGearGameMode.cpp 1（検証の行）| grep |
| 機体のフィードバック音（一発の音 `PlayFeedbackThump`）| 15 か所 = XGearPawn.cpp 7・XGearShotProj.cpp 3・XGearCaptureNet.cpp 2・XGearF1GameMode.cpp 1・XGearSemtex.cpp 1・XGearHUD.cpp 1（定義を含む）| 実体 = XGearPawn.cpp:11656-11664（`UXGearPulseSynth` を 1 つ生んで `TriggerThump(強さ, 高さ Hz)`）|
| 🔴 CC のコードが鳴らす音 | **0 か所** | CC の 11 ファイル（`XGearCC*`）の全部で audio / sound / synth / FeedbackThump（大小を問わず・コメント行を除く）= 一致 0（陽性対照 = 上の PF の 15 行）|

- CC から: `UXGearPulseSynth` は **そのまま使える**（PF のクラスへの依存 0・XGearAudio.cpp に `AXGearPawn` 0 行）。ただし出せる音は「低い脈動（持続）」と「一発の低音（強さ・高さ）」の 2 つだけ。射撃・爆発・被弾・制圧・UI の音色は**無い**（合成を足すか、波形を入れる）。`XGearAudio::Gate` の勘定（消灯・予告の静寂）は PF の規則 = CC では使わない。
- ビルドの依存は入っている（`AudioMixer`・`SignalProcessing` = Build.cs）。
- **docs/29 の要点 3 行**:
  1. **光 = 位置 / 音 = 状態**（S1）。音で位置を特定させない（「近い」は伝え「どこ」は伝えない）。
  2. 実装 = 素材ゼロ・発注ゼロで始める（S2 = MetaSounds 先行 → 実装は `USynthComponent` で Ric 承認済み = .uasset を増やさない）。手続きで先に埋め、質を上げたい音だけ後から差し替える（スロット方式）。
  3. 順番 = Guardian 接近 → 自機の状態 → 環境 → UI（S3）。BGM は後回し（S4）・素材は結果を見てから（S5）。済んでいるのは第 1 段（Guardian の接近音）だけ。
- 🔴 docs/29 は PF（索敵が光で成立する・消灯がある）の前提で書かれている。CC（チーム戦・HP 制）にそのまま当てはまるかは設計の判断。

## 4. 射撃・弾・ダメージ

| 物 | 場所 | 中身 | CC から | 理由 |
|---|---|---|---|---|
| 弾 `AXGearShotProj` | XGearShotProj.h:43-80・XGearShotProj.cpp（558 行）| アクタが毎 Tick 自分で進む（`Vel × Dt`）。当たり = **手動の判定**: 機体 = 全 `AXGearPawn` を回して「点と線分の距離 ≤ 1.2 m」（XGearShotProj.cpp:471-477・`SHOT_GearHitRM` = XGearTuning.h:473）／ 床 = 下向きのときだけ WorldStatic への**線のトレース**（:339-352）。当たりの部品（コリジョン）は使わない | **改造が要る** | `Init(AXGearPawn* 射手, 向き, 色)`（:225）・的のループが `AXGearPawn` 固定・射手の profile を読む（:316, :509）。🔴 壁（横向き）への当たりが無い = 遮蔽を抜ける。作り（線分で掃く・曳光・射程の花火）は写せる |
| 弾の数 | XGearTuning.h:2571-2577・472-473・879-884 | 弾速 55 m/s・寿命 1.2 s（射程 ≒ 66 m）・連射 0.18 s・1 発 = RPMn 3.5%・近接帯 12 m・減衰の終わり 40 m（最小 ×0.3）・ノックバック 7.5 m/s | 参考値 | 名前空間 `XGearTuning`（PF の定数の表）|
| 妨害の効果 | XGearShotProj.cpp:479-520・XGearPawn.h:657（`ApplyPushback`）・:619（`ApplyParalyze`）・:526（転倒 FLIP）| ノックバック（射線の向き）・近接の RPM チップ 0.03・4WayGun の麻痺。**HP は削らない**（XGearShotProj.h:3）| **使えない** | 全部 `AXGearPawn` のメンバー。CC の機体（`UXGearCCMovement`）に押される口は無い（未確認: 外から速度を足す関数の有無は読んでいない）|
| 撃つ口 | `AXGearPawn::TryFireShot`（XGearPawn.h:290）| RPM の弾倉・失速圏は撃てない | **使えない** | PF の機体のメンバー |
| ほかの飛び道具 | XGearSemtex（463 行）・XGearMashProj（172 行）・XGearCaptureNet（557 行）| 放物線の爆弾（転倒）・押し出す壁・捕獲の網 | **改造が要る**（作りを写す）| どれも `AXGearPawn` を名指し（表: 5・3・8 行）|
| 🔴 HP に当たる値 | `AXGearPawn::HP` / `HPn()`（XGearPawn.h:112-119・hp_max 1000）／ `AXGearMob::MobHealth`（XGearMob.h:277）／ `AXGearClashDummy::Health`（XGearClashDummy.h:42, 55）| PF の機体・PE・ダミー | **使えない** | CC の機体に HP は**無い**（CC の 11 ファイルの全部で HP / Health = 2 行だけ・どちらも「まだ無い」と書いた文 = 起動の行「規則（制圧・得点・HP・bot）= C-3 で入れる」XGearCCGameMode.cpp:871 と、XGearCCPawn.h:6 のコメント「HP・撃破・リスポーン・射撃・スキルは C-3 以降」|
| CC の中の「射撃」の名の物 | `xgear.CCAimShot`・`xgear.CCHatchShot`（XGearCCGameMode.cpp:387-388, 4862-4863）| リグの**撮影**（スクリーンショット）の口。弾ではない | — | 名前の取り違えに注意 |
| ロールの火力・耐久の倍率 | `XGearCC::Roles`（XGearCCTuning.h:66-74）= Fire / Dur / Mob / Sup（ASSAULT 1.40 / 0.80 / 1.50 / 0.70 ほか・JAMMER は全部 1.00 = 仮）| 表は在る。使っているのは Mob（機動）だけ | そのまま | Fire・Dur・Sup を読む規則が無い |

docs/78 §3.5 の扱い: 「射撃・衝突 = 既存。CC では HP ダメージを持つ。ダメージ値は CC 側の設定に置き、PF のコードに HP を混ぜない」。コードの実情 = 既存の弾は PF の機体に結び付いていて、CC の世界に置くと「PF のクラス 0 体」のゲートに当たる = **CC 用の弾のクラスを新しく書く**（作りは写す）のが実際の形。

## 5. bot

| 物 | 場所 | 作り | CC から | 理由 |
|---|---|---|---|---|
| PF の bot の頭 `UXGearBotBrain` | XGearBotBrain.h:24（233 行）・XGearBotBrain.cpp（1,915 行）| `UActorComponent`（AIController ではない）。状態 3 つ = COLLECT / HUNT / FLEE（.h:58）+ 性格 3 値（Aggression / Greed / Caution = .h:40-47）。目標の出どころの枝を数える計器（`EGoalSrc` = .h:144-）。人間化（回頭の制限・目標のヒステリシス・偏差 = .h:59-67）。押し付けを避ける `AvoidDir`（.h:74）| **使えない**（考え方は写せる）| 入力の渡し方 = `AXGearPawn::SetBotDrive(世界の向き, スピンアップ, ブレーキ)`（XGearPawn.h:183・呼び出し 5）+ `TryFireShot` 4・`TryLaunchNet`・`TryLaunchTurf`・`TryBlade`・`TryBurst`・`TryFireTier` 各 1。全方位へ動ける機体（回転体）の前提 = CC の舵の機体（前後 + 舵）と入力の形が違う。`AXGearPawn` 18 行・F1 7 行 |
| CC の操縦の口 | `AXGearCCPawn::SetDrive(Throttle, Steer, bBrake, bBoost)`（XGearCCPawn.h:48）・`bRigDriven`（:46）| リグ・あとの bot が機体を動かす口（入力と同じ道）| **そのまま** | コメントに「リグとあとの bot のための操縦の口」（XGearCCPawn.h:5）|
| CC の経路追従 | `RigFollow`（XGearCCGameMode.h:297）・`LoopFollow`（XGearCCGameMode.cpp:3679-3720）| 折れ線の上の先読み点（既定の先読み m × 速さの倍率）へ舵を切る・向きのずれで絞る・直線でブースト（`RigWantBoost` = .h:228）| **改造が要る** | GameMode のリグ（`xgear.CCRig`）の中に在る。経路をたどる**だけ**。試合の間に回す形になっていない（リグの段の中でだけ動く）|
| CC のリグの段 | `xgear.CCRig`（XGearCCGameMode.cpp:107-108）| 1 自転 / 2 停止時の舵 / 3 旋回半径 / 4 最高速 / 5 経路の到達時間 / 6 盤面の格子 / 7 実キー / 8 框の撮影 / 9 全部 / 10 坂の周回（全機）/ 11 新盤面の全段。ほかに 12 縁・13・15・17 落とし口・18 コアの内部（コードに在る）| 計測用 | 段 10 と 18 が「8 機が周回の道を走る」= 今の CC で機体が複数動く唯一の形 |
| 動かない機体 | `SpawnDummies`（XGearCCGameMode.cpp:817-846）・`xgear.CCDummies`（既定 1）| 出撃点の残りへ機体を置くだけ（4 対 4 = 8 機・編成 A・D・S・O）。ログに「動かない機体。bot は C-3」| — | |
| 🔴 敵を見る・目的地を選ぶ AI | — | — | **無い** | CC の 11 ファイルの全部で Enemy / PickTarget / Perceiv / LineOfSight = 0 件。経路は data の route 行（青の 10 本・赤は写し）と loop 行（14 本）+ コアの内部の周回（`BuildCoreLoops` = 通り抜け 6 + 円 4・XGearCCGameMode.cpp:3829）を**決まった順に**たどるだけ |

docs/78 §3.5 は「bot = RoamBots・bot brain に『コアへ向かう / 守る / 拠点へ戻る』を足す」と書くが、コードの結び付き（上の表）からは **CC 用の頭を新しく書き、`SetDrive` と経路追従（`LoopFollow` の式）を下回りに使う**形になる。

## 6. 盤面のデータ（data/cc_halo_b.txt・生成物 = 真実源は tools/c2n/designer/design_c2p.py）

行の種類ごとの件数（1 列目で数えた）:

| 種類 | 件数 | 中身 |
|---|---|---|
| param | 20 | 定数（下）|
| site | 17 | 場所 |
| spawn | 10 | 出撃点（A 5・B 5）|
| route | 10 | 青の経路（赤は GameMode が y → −y で写す）|
| loop | 14 | 周回の道 |
| frame | 54 | 撮影の框（chase 52・aerial 2）|
| ph | 30 | 仮の形（発注の番号つき）|
| drop | 4 | 落とし口（SE 2・NE 2）|
| bridge | 2 | 可動橋（SE = A・NE = B）|
| relic | 2 | 宙に浮くレリック |
| コメント `#` | 15 | |
| 空行 | 6 | |

site 行（名前 | kind | x | y | チーム）= 17 行・kind は 8 種:

| kind | 件数 | 名前（x, y）|
|---|---|---|
| core | 1 | core（0, 0）|
| base | 2 | baseA（0, −196）= A ／ baseA_B（0, 196）= B |
| court | 2 | courtW（−108, 0）／ courtE（108, 0）|
| relay | 2 | relayS（0, −108）／ relayS_my（0, 108）|
| res | 4 | resSW（−61.95, −88.47）／ resSW_mx（61.95, −88.47）／ resSW_my（−61.95, 88.47）／ resSW_mxy（61.95, 88.47）|
| gate | 2 | gateW（−215, 0）／ gateE（215, 0）|
| sub | 2 | isle_SW（−125.90, −101.95）／ isle_NW（−125.90, 101.95）|
| bridge | 2 | br_SE（166.29, −116.44）／ br_NE（166.29, 116.44）|

- 🔴 依頼の例に在った `resource` という kind は無い（`res`）。チームの列は base だけが A / B・ほかは N。
- コードが読む kind: core / base / sub / relay（拠点の灯 = XGearCCGameMode.cpp:772-786）・sub と bridge（区画の判定 = :1638, :1683-1684）・base（:3457）。court / res / gate を読む所は見つからない（grep `Kind == TEXT`）。
- param: name halo_b ／ level /Game/XGear/Maps/XGear_CCK_HaloB ／ builder kit ／ board_label ／ design ／ team_mirror y ／ zone_r 31 ／ zone_r_in 0 ／ spire_r 39 ／ spire_h 39.8425 ／ plaza_r 50 ／ bounds −233,−222,233,222 ／ fall_z −10 ／ site_lights 0 ／ raster_m 0.5 ／ **players_per_team 5** ／ **session_sec 600** ／ **target_score 4000** ／ route_arrive end ／ bridge_default up。
- spawn: A = y −184・x 0 / −7 / 7 / −14 / 14・向き 90° ／ B = y 184・同じ x・向き −90°。
- route の名前（10）: center・flank_W・flank_E・fwd_sub・outer_W・sub_own・sub_core・core_sub_enemy・bridge_root・bridge_core。
- loop の名前（14）: loop_000_055・loop_055_090・loop_090_125・loop_125_180・loop_180_235・loop_235_270・loop_270_305・loop_305_000・ring_in・ring_out・isle_SW・isle_NW・bridge_SE・bridge_NE。

到達時間のゲートの行（data/gate_runs_cck.txt:6・このファイルに「到達時間」の行は 1 行・そのまま）:

```
run1|       到達時間（両陣営 ±5%・配置ファイルの経路の全部） 決定論的     ✅          10 レーン・両陣営 ±5% が条件 ｜ bridge_core A 24.22 / B 24.23 s（-0.0%） ｜ bridge_root A 12.12 / B 12.12 s（+0.0%） ｜ center A 8.78 / B 8.79 s（-0.1%） ｜ core_sub_enemy A 20.99 / B 21.00 s（-0.0%） ｜ flank_E A 11.30 / B 11.30 s（+0.0%） ｜ flank_W A 11.29 / B 11.29 s（+0.0%） ｜ fwd_sub A 4.78 / B 4.78 s（+0.0%） ｜ outer_W A 28.84 / B 28.85 s（-0.0%） ｜ sub_core A 19.27 / B 19.27 s（+0.0%） ｜ sub_own A 11.07 / B 11.07 s（+0.0%）
```

（どの役割・どの挙動の組で走った秒かは、この行には書かれていない = 未確認。）

## 7. エフェクト

| 物 | 場所 | 中身 | CC から | 理由 |
|---|---|---|---|---|
| Niagara の資産 | UE の Content | 自前（XGear/ の下）= **0**。在るのは UE のひな形の 3 つ（NS_JumpPad・NS_Damage・NS_Jump_Trail）+ それを参照する BP 6 つ | 使えない | ひな形の物。コードの使用 = 0 行（`Niagara` の一致は XGearCaptureNet.cpp と XGearF1GameMode.cpp のコメントだけ）。Build.cs に Niagara のモジュール無し |
| 光の尾・床の筋 `FXGearLATrail` | XGearLATrail.h:13-37・XGearLATrail.cpp（141 行）| 軌跡を 0.4 s 記録し、手続きの帯を毎フレーム作る（材 = M_XG_VertexEmissive）。光の尾（左右 2 本）+ 床の筋。色 = チーム色 | **そのまま（使用中）** | CC の機体が持つ（XGearCCPawn.cpp:1404-1423・XGearCCPawn.h:181-183）。切る = `xgear.LA` のビット 32（XGearLookLA.cpp:23）|
| 機体の灯（足元の点光・前照灯）| XGearCCPawn.cpp:380-404（`ApplyTeamLook`）・定数 XGearCCTuning.h:91-102 | 実ライト。足元 = チーム色 900・半径 4.6 m ／ 前照灯 = 冷白 → チーム色へ 0.65 寄せ・他機は弱く + 距離で切る | そのまま | cvar: `xgear.CCGlowMul`・`xgear.CCHeadMul`・`xgear.CCBlue`（青の候補）|
| 拠点の灯（点光）| XGearCCGameMode.cpp:753-786 | core（制圧エリアの半径に届く）・base（チーム色）・sub / relay（中立の冷白）| そのまま | cvar: `xgear.CCCoreCd`・`xgear.CCBaseCd`・`xgear.CCSiteCd`・`xgear.CCCoreSpec`・`xgear.CCSiteSpec`・`xgear.CCLampSpec`。🔴 **盤面 B は点光を置かない**（`param site_lights 0` = XGearCCGameMode.cpp:747-750「拠点の色は床と尖塔の発光」）= この灯が立つのは盤面 A だけ|
| 状態の色の見本 | cvar `xgear.CCCoreOwner`（XGearCCGameMode.cpp:56-57）・`xgear.CCMarkState`（:268-269 = 0 中立 / 1 青 / 2 赤 / 3 争奪）・`xgear.CCIsleState`（:277-278）・`xgear.CCCorePulse`（:302-303）・`xgear.CCZoneLine`（:132-133）・`xgear.CCZoneLineEmis`・`xgear.CCCoreLook` | 制圧の色を**手で切り替えて見る**口（光の輪・床の線・コア・中州の印の材を塗る）| **改造が要る** | 見えは在る。規則から駆動する所が無い（`CoreState` の enum は在るが「C-3 で CoreState から決める」= XGearCCGameMode.cpp:339・XGearCCGameMode.h:23, 43）|
| 火花 `AXGearShardBurst::SpawnBurst` | XGearVfx.h:32-54・XGearVfx.cpp:148- | インスタンスの粒 + 既存の閃光 1 つ。種類 6 = Shard / Impact / Graze / Stone / Arc / Membrane。円錐の向き・量・色・温度の遷移・路面で跳ねる・同時数の上限 | **改造が要る**（小）| PF のクラスへの依存 0（表）。ただし ① `AXGearGameMode::VisualV8Enabled(World)` が偽なら何も出さない（XGearVfx.cpp:152）。真になるのは `xgear.VisualV8 1`・マップ名が XGear_F1 / XGear_Handling / XGear_F2・**ステージ選択から開いた世界**（`XGearPracStageOpened()`）のとき（XGearGameMode.cpp:227-253）= CC は確認部屋の道では真・**本番の入口を別に作ると偽になる**（条件を足す必要）② 材が無いマップでは無効（XGearVfx.h のコメント）= CC のマップに材が在るかは **未確認** ③ アクタでクラス名が `XGear*` = CC のゲート「PF のクラス 0 体」の許可表（今は CCGameMode / CCPawn / CCHUD / Shell の 4 種 = tools/xgear_cc_guard.py:35）に足す必要。タグ `[VFX]` は許可済み |
| PF での火花の呼び出し | XGearPawn.cpp 9・XGearMob.cpp 5・XGearShotProj.cpp 5・XGearWarden.cpp 4・XGearF1GameMode.cpp 3・XGearSemtex.cpp 3・XGearCaptureNet.cpp 2 | 着弾・破裂・衝突・射程の花火 | 参考 | |
| 軌跡（PF）`UXGearTrailComponent` | XGearVfx.h:80-108 | インスタンスの帯（Traffic の材）| 使わない | CC は `FXGearLATrail` を使用中 |
| 発光の材の口 | `XGearMakeGlowMid`・`XGearMakeBleedMid`・`XGearBuildShowcaseFrame`（XGearVfx.h:117-132）| 色つきの発光の MID・内側から滲む発光・枠 | そのまま（材が在れば）| 自由関数。材の有無は未確認 |
| 弾の見え | XGearShotProj（エネルギー弾 = 全長 0.9 m・直径 0.13 m・曳光 0.65 m・XGearTuning.h:2581-2585）| 弾体 + 短い曳光 + マズルの火花 + 射程の花火 | 作りを写す | 項目 4 |
| 被弾の揺れ（PF・docs/67）| `AXGearPawn` の中 | 6 種の揺れ | 使えない | PF の機体のメンバー（場所の行は未確認）|

## 8. チーム

| 物 | 場所 | 中身 |
|---|---|---|
| 機体のチーム | `AXGearCCPawn::Team`（0 = A / 1 = B・XGearCCPawn.h:34）・`Configure(Team, Role, GearKey)`（:40）| |
| 自機のチーム | `AXGearCCGameMode::PlayerTeam = 0`（XGearCCGameMode.h:46）| 固定（選ぶ画面は無い）|
| 割り当て | `SpawnDummies`（XGearCCGameMode.cpp:817-846）| spawn 行のチームの列の順に置く。1 チーム `xgear.CCTeamSize` 機（既定 4・1〜5）。ロール = 4 機なら A・D・S・O ／ 5 機なら A・D・A・S・O。自機 = A の 1 番目の出撃点（:917-923）・ロール = `xgear.CCRole`（既定 0）|
| チーム色 | `TeamColor()`（XGearCCGameMode.cpp:331-335）| **相対色**: 自分のチーム = 青の候補（3 つ = XGearCCTuning.h:80-84・既定 0）／ 相手 = 赤（:87）。中立 = 冷白（:88）|
| 機体の見え | `ApplyTeamLook`（XGearCCPawn.cpp:380-404）| 足元の灯・前照灯・光の尾と床の筋（`LATeamCol`）へ配る |
| 拠点の灯 | XGearCCGameMode.cpp:779-782 | base = そのチームの色 |
| 配り直し | `RefreshLooks`（XGearCCGameMode.h:102）| 青の候補が変わったら灯と機体へ |
| site のチーム | `FXGearCCSite::Team`（XGearCCGameMode.h:25）| base だけ A / B |
| 🔴 無い物 | — | チームの得点・チームの人数の表・味方 / 敵の判定を使う規則・HUD の味方の表示・ロスターのチームの欄 |

## 9. 入力

- 方式: **旧式の polling**（`PC->IsInputKeyDown(EKeys::…)`）。`UInputAction` / `UEnhancedInput…` / `BindAxis` / `BindAction` / `SetupPlayerInputComponent` は CC のファイルで **0 件**（PF の XGearPawn.cpp・XGearF1GameMode.cpp でも `UInputAction|UEnhancedInput` = 0）。Build.cs に `EnhancedInput` のモジュールは入っている・Content/Input に `IMC_Default`・`IMC_MouseLook` が在る（UE のひな形の物・コードは使っていない）。
- マウス: 生のカウントを読む（`GetInputMouseDelta` を通さない = XGearCCPawn.cpp:582-）。マウスの捕まえ・カーソルの出し入れは機体が持つ（XGearCCPawn.cpp:507-531）。
- キーの付け替え（リマップ）の仕組みは無い（キーはコードに直書き）。

CC が今使っているキー（定義の場所）:

| キー | 何 | 場所 |
|---|---|---|
| W / S | 前後 | XGearCCPawn.cpp:1195 |
| A / D | 舵 | :1196 |
| B | ブレーキ | :1199 |
| Space | ブースト | :1205 |
| 左 Shift / 右 Shift | 自由アングル | :1206 |
| マウスの動き（MouseX / MouseY）| 照準 | :582- |
| 中クリック | 照準を船首へ | :589 |
| 1 / 2 / 3 | 青の候補（確認部屋）| XGearCCGameMode.cpp:2906-2907 の表 |
| 4 | 役割の切り替え | 同 |
| 5 | 色見本 | 同 |
| 6 | コアの灯 | 同 |
| R | 出撃点へ戻る | 同（:2906）|
| 7 | 採用の組 ↔ 前 | 同（:2937-2941）|
| 8 | 挙動 2 ↔ 3 | :2942 |
| 9 | エイムの組 | :2943 |
| 0 | 感度の段 | :2944 |
| T / Y / U | 自由アングルの方式 / 戻り方 / 数 | :2945-2947 |
| H | 落とし口の練習（盤面 B）| :2912-2928 |
| Esc | ステージ選択へ（シェル）| XGearShell.cpp:1077 |
| F2 | コンソール（親の GameMode が足す）| XGearGameMode.cpp:318 |

- 確認部屋のキー（1〜0・R・T・Y・U・H）は **シェルが Practice のときだけ**読む（XGearCCGameMode.cpp:2899）= 本番（Match）では空く。
- 🔴 空いているかの確かめ（CC の全 .cpp で `EKeys::` を数えた・コメント行を除く）:
  - **Q・E・F・G・V・C・X・Z・Tab・Ctrl・左クリック・右クリック・マウスのホイール = 使われていない（0 件）**。
  - **R = 使われている**（確認部屋で「出撃点へ」）。本番では空く。
  - **中クリック = 使われている**（照準を船首へ・製品の操作）。
  - 左 Alt は実キーのリグの中だけ（「Alt では止まらない」の試し = XGearCCGameMode.cpp:5237）= 機体は読まない。
  - CC の世界で動く共通のコード（XGearShell・XGearLook*・XGearGameMode・XGearPerf・XGearGTProbe・XGearVisualProbe・XGearSpringArm）が読むキー = Esc・F2 と、シェルの機体選択のリグ（1〜7 を**押す側**・PF の機体が居るときだけ = XGearShell.cpp:1090-1130）・W（シェルのリグ）。Q / E / R / F / マウスのボタンは読まない。
- 参考（PF の機体が使うキー・XGearPawn.cpp）: W A S D・Shift・Space・B・G・Q・R・T・V・左クリック・右クリック・Ctrl・Alt・Enter・↑↓・1〜9。SETTINGS の表示（XGearShellWidgets.cpp:694-695）= 「左 ショット / 右 ネット / E シールド / G アイテム / Shift ブースト / Space ダッシュ / V ブレード / R ロック」。

## 10. ゲートと道具

CC のゲート（tools/xgear_gate_table.py・`--mode cc` = `GATES_CC` :649-664 = **14 行** ／ `--mode cck` = `GATES_CCK` :893-905 = **11 行**）:

| # | cc（盤面 A）| cck（盤面 B）|
|---|---|---|
| 1 | cc_boot 🔴 起動する（筆頭・CC）| cck_boot 🔴 起動する（筆頭・新盤面）|
| 2 | cc_class PRISMFALL のクラス 0 体 | 同 |
| 3 | cc_tags PRISMFALL の規則のタグ 0 行 | 同 |
| 4 | cc_spin 胴体の自転 0° | 同 |
| 5 | cc_idle 入力なしで向きが変わらない | 同 |
| 6 | cc_rudder 舵（停止時・旋回半径）| — |
| 7 | cc_vmax 役割ごとの最高速 | — |
| 8 | cc_grid 盤面の実寸（設計の格子）| — |
| 9 | cc_routes 到達時間（両陣営 ±5%）| cc_routes 到達時間（両陣営 ±5%・配置ファイルの経路の全部）|
| 10 | cc_keys 実キーの経路（機体と確認部屋のキー）| — |
| 11 | cc_aim エイム（合成のマウス入力）| — |
| 12 | cc_boost ブーストの計器 | — |
| 13 | cc_fall 降下は落とし口から・内部の床へ（盤面 A = 降下 0）| cck_fall 降下は落とし口から・内部の床へ |
| 14 | cc_perf 性能（絶対判定・60 fps）| 同 |
| — | — | cck_slope 坂の周回（8 機 = 4 対 4・stall 0・落下 0 ほか）|
| — | — | cck_core コアの内部（通り抜け 6 + 内部の円 4 = 10 本）|
| — | — | cck_hatch 落とし口の入り方（段 17・45 試し）|

- 種別: boot = 致命的・perf = 間欠的・ほか = 決定論的（`KINDS_CC` / `KINDS_CCK`）。直近の盤面 B の表 = data/gate_runs_cck.txt（11 行・run1）。
- 🔴 規則（得点・時計・HP・制圧・武器・リスポーン・bot の判断）を見るゲートは **0 行**。「PF の規則のタグ 0 行」は許可表の外のタグが出ると落ちる = CC の規則のログは `[CC-…]` で出す（頭が `CC-` のタグは許可済み）。別の頭のタグは許可表（`tools/xgear_cc_guard.py:39-45`）へ足す必要がある。

試合（本番）を無人で回す道具:

| 道具 | 何を回すか | CC で |
|---|---|---|
| `tools/xgear_ready.py` | ビルド → 起動。引数 38 個（`--smoke` `--smoke-sec` `--lookdev` `--lookdev-sec` `--shots` `--nomenu` `--shell` `--practice` `--map` `--field` `--exec-extra` `--force-attack` `--kill` `--windowed` ほか）| `--field cc --map …` で CC のマップへ直に入る（使用中）|
| `tools/xgear_match_fps.py --mode pf` | F-2 の本試合を 240 秒（自動操縦・機体 9 機・HUD あり）→ `[PERFW]` の 30 秒の窓の最小 fps（床 60）| — |
| `tools/xgear_match_fps.py --mode cc` | 🔴 **試合ではない**。盤面 B の**統制ラン**（`xgear.CCHud 0, xgear.CCRig 10` = 機体 10 機の坂の周回・HUD なし）240 秒 → 窓 t = 60〜180 の 5 本の最小 fps（床 60・目標 75）。道具の中に「規則が入ったら本試合のコマンドへ差し替える（差し替えたら n を取り直す）」（:11-12, :47-49）| 差し替えが要る |
| `tools/xgear_econ_check.py` | PF の経済の検査（中身は読んでいない = 未確認）| 使えない（PF の経済）|
| `tools/xgear_gate_runs.py`・`xgear_gate_stats.py` | ゲートの反復と統計 | そのまま（モード別）|
| シェルの全画面を実クリックするリグ `xgear.ShellFocusTest`（`RigClickAllScreens` = XGearShell.h:181）| TITLE → … → MATCH → RESULT → もう一度 を実クリックで通し、WASD が生きるかを測る | **改造が要る**（PF の機体で W を測る）|

PF の本試合の無人ラン = PF の bot（`UXGearBotBrain`）と自動操縦で試合が最後まで回る。CC にはそれに当たる物が無い（bot の頭が無い = 無人の試合が成り立たない）。

## 11. PRACTICE（確認部屋）— CC で今出来ること

入り方: `py -3 tools/xgear_ready.py` → TITLE → **PRACTICE** → ステージ選択の **5. CORE CONQUEST — 盤面 A** / **6. 盤面 B**（直に = `--field cc --map /Game/XGear/Maps/XGear_CCK_HaloB`）。Esc = ステージ選択へ戻る。

docs/66 の要点: 確認部屋は「試合に入らず、試合と同じライティングで、ボタンで即発動して見る」場（PF のキルストリーク 7 種が主・pt を消費しない）。CC の盤面は PF の部屋の機構（ボタンの列・的）を**立てない**（自分の GameMode で開く = data/stages.txt の 7 列目）。CC の部屋で出来ること（RUNBOOK の G〜AE 群の「操作」・HUD の案内 = XGearCCHUD.cpp:84-86）:

| 出来ること | 操作 |
|---|---|
| 乗る（舵の機体）| W / S 前後・A / D 舵・Space ブースト・B ブレーキ・マウス 照準・中クリック 照準を船首へ・Shift 自由アングル（進行方向を固定して全方向を見る）|
| ロールを替えて乗る（5 つ）| キー 4（ASSAULT → DEFENDER → SUPPORT → OPERATOR → JAMMER）・`xgear.CCRole 0〜4` |
| 大きさ・カメラの比べ | `xgear.CCRoleHullK A:D:S:O:J`・`xgear.CCRoleCamK A:D:S:O:J` |
| 挙動・エイムの乗り比べ | 7 = 採用の組 ↔ 前・8 = 挙動 2 ↔ 3・9 = エイムの組・0 = 感度の段・T / Y / U = 自由アングルの方式 / 戻り方 / 数 |
| チーム色の候補 | 1 / 2 / 3 = 青の候補・5 = 色見本（出撃点へ戻り、前に並ぶ）|
| コアの灯・制圧の色の見本 | 6 = コアの灯・`xgear.CCMarkState 0〜3`・`xgear.CCIsleState 0〜3`・`xgear.CCCoreOwner` |
| 出撃点へ戻る | R |
| 可動橋・落とし口（盤面 B）| H = 落とし口の練習（橋を倒し、次の口の手前へ置く）・`xgear.CCBridge 0 / 1 / 2` |
| 仮の形の札 | 黄の札（`xgear.CCPlaceholder 0` で消す）|
| 見えの切り替え | `xgear.CCKitAsset`・`xgear.LA`・`xgear.CCHud 0`（撮影用）ほか（CC の cvar = 名前で数えて 141 個・`xgear.CC*`・CC の 5 つの .cpp）|
| 見える物 | 自機 + 動かない機体 7 機（4 対 4）・盤面（外環・中州 2・可動橋 2・コア・結晶）・HUD の文字と照準とブーストの計器 |
| 🔴 出来ないこと | 撃つ・当たる・HP が減る・倒す / 倒される・リスポーン・制圧・得点・時計・スキル・相手が動く（リグの段 10 / 18 を掛けたときだけ周回する）・音 |

---

## 付記: 確かめられなかった物（未確認の一覧）

1. 日本語の文字がどの字形で出ているか・大きい字での見え（フォント資産 0・エンジンの既定に依る）。
2. `AXGearShardBurst`（火花）の材と発光の材（M_XG_*）が CC のマップから読めるか（走らせていない）。
3. （解決 = 項目 7: 盤面 B は点光を置かない。）
4. 到達時間の行の秒が、どの役割・どの挙動の組で走った物か。
5. `UXGearCCMovement` に外から速度を足す口（ノックバックに使える関数）が在るか（XGearCCMovement.h を `Impulse|Knock|Launch|Push` で grep = 0 件。全部は読んでいない）。
6. `tools/xgear_econ_check.py` の中身。
7. PF の被弾の揺れ（docs/67）の実装の行。
8. UE の Content の資産の型は .uasset の中の文字列で数えた（型名の一致）。音 0・フォント 0 はこのやり方での数（陽性対照 = Niagara 9 個）。
