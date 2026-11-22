# 網の監査 — β P0（p191 = `8aa3d00`・p192 = `a642110`）

（監査役 = 記憶の無い新しい役・読むだけ。役には書く道具が無いので、返りの全文を CC がこのファイルへ保存した = 2026-11-22）

読んだ木 = 作業木。`git diff 68043fe -- tools/ue/cpp_src data/cc_net_registry.json` は空なので、行番号は `68043fe` の物です。HEAD は `7bf5271`（上の 2 コミットは docs と記録だけ）。ソースの置き場 = `tools/ue/cpp_src/XGear/`（下はファイル名:行）。

```
結論: 通す（破っている 0 件）。守っている 19 件・判断できない 4 件・後で 8 件。
道具: 全 21 行が線の内（CC のファイル 51・口 5・複製の変数 67 = 段 8 b と同じ数）・赤の行 0。
      --selftest = 陰性対照 33 / 33 を名指しした
```

見た証拠は 1 台のラン 2 本だけです（`-game -RenderOffscreen`・サーバーとクライアントの 2 本ではない）:
- `C:\xgear_tools\p0\flow1\flow.log`（台本あり）
- `C:\xgear_tools\p0\flow2\flow.log`（台本なし）

`C:\xgear_tools\p0` のほかの物は、影の名指し（shadow1）・PRISMFALL の見えの A/B（pf_trail）・ビルドの記録でした。形 A・bot の束・ゲートの表は在りませんでした。

## 破っている
なし。

## 親の問い 1〜7 への答え

1. **口・複製の変数** = 増えていない。
   - 道具の数は口 5・複製 67 で、段 8 b と同じ。台帳の差分も 0。
   - 台帳に足す行は無い。

2. **画面の選びが効く機械** = 親（GameMode の居る機械）だけ。
   - クライアントから変える道は無い（読み）。キーを読むのは `GetFirstPlayerController()` の `WasInputKeyJustPressed`（`XGearCCGameMode.cpp:1167-1168`）とマウスの位置で、口は足していない。設定ファイルはその機械の手元の物。
   - 専用サーバーには、新しい `XGearSettings()` の読み（`:1204`・`:1335`）は届かない（読み・走らせた証拠なし）。
     - この 2 つは RoleSelect の中だけ。
     - RoleSelect になるのは `XGearShellCCMatchPending()` が真のときだけ（`:418-424`）。
     - 真にするのは `RequestCCMatch`（`XGearShell.cpp:1668`）だけで、呼ぶ所は画面の操作 3 つ（`XGearShell.cpp:1585`・`XGearCCGameMode.cpp:1289`・`:1296`）。
     - 新しいプロセスのサーバーは「導線の外」（`:403`）のままなので、`TickFlow` は `:1165` で戻る。
   - 設定の読み自体は、差分の前から専用サーバーでも起きている（`:396` の `ApplySettings`・`:441` の名前）。`xgear_net_run.py:125` はサーバーにも `-XGearNoSavedSettings` を付ける。
   - 導線の試合は今は 1 台。`RequestCCMatch` は listen を付けずに開く（`XGearShell.cpp:1670-1672`）。繋いだ人が居る形でこの画面を通した証拠は無い。

3. **static の残り** = 無人の束とゲートには残らない（読み）。
   - 別のプロセスなので初期値 −1 のまま。書くのは `StartFlowMatch`（`:1337`）と `LeaveFlowToTitle`（`:1358`）だけで、どちらも導線の中。
   - 製品の出口 3 つ（`:1236`・`:1269`・`:1298`）は全部 `LeaveFlowToTitle` を通る。証人 = 両方のログの「リザルト → 導線の外」。
   - 「もう一度 / ロールを変えて」（`:1289`・`:1296`）は戻さないが、次の `StartFlowMatch` が入れ直す。
   - 戻さない所が 1 つ在る = L-1。

4. **`ReapplyLevels` と決定性** = 乱数と記憶には触れない。
   - 書くのは `B.Par` だけ（`XGearCCBots.cpp:163`）。
   - `MakeParams` は段と幅だけの式で、乱数を引かない（`XGearCCBotBrain.cpp:414-426`・差分に無い）。
   - 既定（導線の外）の `LevelFor` は、static が −1 なので前の式 `(A/B ≥ 0) ? A/B : CCBotLevel` と同じ。乱数の種・付ける順・記録の行の書式も同じ。
   - ここまでは読みで、「前のビルドと同じ結果」の証人は無い = D-2。
   - この枝は今の道では通らない = L-2。

5. **bot の頭の決まり（N-17）** = 触れていない。
   - 頭（`XGearCCBotBrain.cpp`）と目は差分に無い。
   - 回す役が足したのは、段を決める静的な関数と `B.Par` の書き直しだけ。`B.View`・`B.Mem` へ敵の情報を足していない。時計も種の無い乱数も読まない。
   - 道具の `n17_*` 4 行と `n6` は 0。

6. **出荷で閉じる口** = `xgear.CCFlowRigBot` は台本の口で、閉じる側です。
   - `ECVF_Cheat` は 3 つとも付いていない（`XGearCCGameMode.cpp:95-97`・`XGearCCPawn.cpp:149-151`・`XGearPawn.cpp:2302-2304`）。
   - 隣の `xgear.CCFlowRig` も同じ扱い（`XGearCCGameMode.cpp` と `XGearCCBots.cpp` に `ECVF_Cheat` は 0 か所）。
   - docs/93 P0 の「出荷の版で試しの口が閉じる証人」はまだ取られていない。docs/86 に `ECVF_Cheat` の決まりは無いので、破りには数えず L-5 に置いた。
   - `xgear.CCTrail`・`xgear.PFTrail` は見えの戻す口（docs/70 の「CFG で戻せる」）。規則には届かない。

7. **HUD が毎フレーム `XGearSettings()` を読む副作用** = 無い（読み + 証人）。
   - 初回の読み込み（ファイルの入出力）は、差分の前から GameMode の `:396` で先に起きる。証人 = 設定の行がフレーム 1（`C:\xgear_tools\p0\flow1\flow.log:1314`）・ロール選択はフレーム 598（同 `:2185`）。
   - 2 回目からは static を返すだけ。書くのは選びが変わったフレームだけ。
   - 守り `GetNetMode() != NM_Client`（`XGearCCHUD.cpp:800`）の意味: クライアントの `XGearSettings()` は自分の手元のファイルで、親が決めた強さではない。行を出すと嘘の計器になる。
   - 今はクライアントで導線の段が「外」のままなので、`:739` で先に戻る。この守りは二重で、通った証人は無い。
   - 分けているのは見えだけ = N-14 の内。

## 守っている（差分に在る新しい物）

p191:

| # | 決まり | 物 | どこで守っているか |
|---|---|---|---|
| 1 | N-1・N-7・N-9 | `xgear.CCTrail` と守り 2 つ | `XGearCCPawn.cpp:149-151`・`:2387`・`:2401`。帯は当たり無し・影無しの手続きメッシュ（`XGearLATrail.cpp:22-23`）。作らない間の `Tick` は部品無しで戻る（`:59-60`）。点の数と見えの読みも安全（`:51-55`） |
| 2 | N-3・N-4 | 運動に触れない | 読むのは `Move->FwdSpeedMps`・`HalfHeightCm` だけ（`XGearCCPawn.cpp:2403-2404`）。`XGearCCMovement.cpp` は差分に無い。`n3_move_cvar_reads` は 63（線 63）のまま |
| 3 | N-5 | 時間の物を足していない | 帯の時刻は見えだけの手元の時刻（`XGearLATrail.cpp:67`・前から） |
| 4 | N-1・N-17 | 規則と bot に届かない（読み） | 機体の外形の箱を読むのは色の計器 1 つ（`XGearCCGameMode.cpp:609`）。規則・bot の目・HUD の見通しは読まない（`GetActorBounds` は CC のファイルに 2 か所・もう 1 つは橋 = `XGearCCExt.cpp:268`） |
| 5 | — | `[LA-TRAIL]` の書式 | `XGearCCPawn.cpp:2412`。タグ名は同じ。この行の数を読む道具は tools の py / sh に無い（grep） |
| 6 | N-15 | `xgear.PFTrail` | `XGearPawn.cpp:2302-2308`・`:2323`。PRISMFALL の類に足したのは cvar 1 つと早い戻りだけ（CC の網なし）。ゲートの前後は D-3 |

p192:

| # | 決まり | 物 | どこで守っているか |
|---|---|---|---|
| 7 | N-8・N-11・N-12 | 口 0・複製 0 | 道具（口 5・複製 67）・台帳の差分 0 |
| 8 | N-15 | 設定の 2 欄と読み・書き・往復 | `XGearPlatform.h:105-107`・`XGearPlatform.cpp:187-188`（0〜2 に丸める）・`:207-208`・`:280`。共通の部品に足したのは手元の設定の欄だけ。自動のランは既定から（`:243`・証人 = 両方のログの「既定を使用」） |
| 9 | N-1・N-6 | `LevelFor` | `XGearCCBots.cpp:57-63`。呼ぶ所は `:154`・`:163`・`:183`・`:475` と `XGearCCGameMode.cpp:1339`。既定は前の式と同じ（読み） |
| 10 | N-1 | `SetFlowLevels` と static | `XGearCCBots.cpp:56`・`:64-68`。書くのは GameMode の 2 か所だけ（`:1337`・`:1358`）。丸める・複製しない |
| 11 | N-17・N-3 | `ReapplyLevels` | `XGearCCBots.cpp:160-165`。`B.Par` だけを書く。乱数・覚え・写しに触れない |
| 12 | N-17・N-6 | 頭と目 | 差分に無い。道具 `n17_*`・`n6` = 0 |
| 13 | N-1・N-14 | Z / X と枠 21〜33 の読み | `XGearCCGameMode.cpp:1203-1217`。親の機械のキーと HUD の枠。書く先は手元の設定だけ |
| 14 | N-11 | `XGearSaveSettings` | `:1214`。選びが変わったフレームだけ。証人 = `C:\xgear_tools\p0\flow1\flow.log:2413`・`:2416`・`:2421`（3 回・自動のランのファイル） |
| 15 | N-1 | `StartFlowMatch` の写し | `:1334-1341`。味方 / 相手をチーム A / B へ。規則と bot を回す役が出来る前（同じ Tick の `:624` → `:739-743`）。証人 = 下の 2 行 |
| 16 | N-1 | `LeaveFlowToTitle` の戻し | `:1358`。製品の出口 3 つが通る |
| 17 | N-6・N-14 | `xgear.CCFlowRigBot` と `FlowRigBotStep` | `XGearCCGameMode.cpp:95-97`・`:1218-1225`・`XGearCCGameMode.h:116`。`xgear.CCFlowRig` と一緒のときだけ。実キーの口 = 人と同じ道。1 フレームに 1 つ。既定 0 |
| 18 | N-2・N-14 | HUD の 2 行と守り | `XGearCCHUD.cpp:800-822`。GameMode を読まない（道具 `n2` = 0）。枠を表へ足すだけ。守りは見えの枝 |
| 19 | N-10・N-16 | 配らない値 | 触れていない。クリックの行の表記（`XGearCCGameMode.cpp:1191-1192`）は記録だけ |

15 番の証人（画面の選びが bot の側に届いた）:
- 台本あり = `C:\xgear_tools\p0\flow1\flow.log:2429`（味方 0・相手 2）→ `:2456`（始め: A 0 / B 2）。
- 台本なし = `C:\xgear_tools\p0\flow2\flow.log:2479`（1・1）→ `:2506`（A 1 / B 1）。

## 判断できない

- **D-1（N-13）形 A の行が無い。** 要る情報 = p192 を含むビルドの `xgear_net_run.py`（往復 100 ms）の行。見る点は 2 つ: サーバーの `[CC-BOT] 始め` の強さが cvar どおりか・クライアントのログに `[CC-FLOW] bot の強さ` が 0 行か。
- **D-2 既定の無人の束が前のビルドと同じ結果、の証人が無い。** 要る情報 = p191 と p192 を含むビルドで、同じ種の束を `xgear_bot_same.py` で前の束（`x_det` か `z_det_a`）と比べた行。
- **D-3（N-15）PRISMFALL と盤面 A / B のゲートが無い。** コミットの文も「ゲートはまだ」。`XGearPawn.cpp`（PRISMFALL の類の既定の見え）と `XGearPlatform`（共通）を変えている。要る情報 = PRISMFALL のゲートの前後と、盤面 A / B の全段。
  - `xgear.PFTrail 0` の早い戻りで、計測の口 `Pawn.TickLATrail` の行が出なくなる。この名前を待つ表が在るかは見ていない。
- **D-4（N-10・目）クライアントで `xgear.CCTrail 1` にしたとき、分身と本物の尾が同じに出るか。** 差分が足した露出ではない（帯は前から既定で出ていて、p191 は既定で切った側）。要る情報 = クライアントの上で分身と本物の `Move->FwdSpeedMps` が同じ道で入るか。代入は `XGearCCMovement.cpp:1020`・`:1115` の刻みの中だけに見えた。

## 後で

- **L-1 `XGearCCGameMode.cpp:398-403` が static を戻さない。** 「導線の外の入り方」の枝は、試合の旗と導線の旗は戻すが `SetFlowLevels(-1,-1)` は呼ばない。
  - 製品の出口は全部 `LeaveFlowToTitle` を通るので、残るのはコンソールの `open` などで導線の試合を抜けたときだけ。
  - 残ると、同じプロセスの確認部屋で bot を入れたとき、`xgear.CCBotLevel` でなく前の画面の選びが効く。`[CC-BOT] 始め` の行には実際の強さが出る。
  - 直し方 = `:403` に 1 行。
- **L-2 `ReapplyLevels` は証人の無い枝。** `Bots` を作るのは `:743` だけで、試合の旗を立てるのは `StartFlowMatch` 自身（`:1345`）。なので `:1340` の `if (Bots)` は今の道では偽。
  - 証人 = 両方のログに「強さを当て直した」が 0 行（同じログに `[CC-BOT] 始め` は在る）。
  - 残すなら通す台本を 1 つ。要らなければ外す。
- **L-3 HUD の印は設定を映す。** `xgear.CCBotLevelA / B ≥ 0` のとき、選んだ札の印と実際の強さが食い違う（計器の嘘の形）。直し方 = 試しの口が効いている間は行に「試しの口」と出す（読み口は `XGearCCFlow` に置く）。
- **L-4 文言。** `xgear.CCBotLevel` は導線の試合では効かなくなった（`StartFlowMatch` が必ず 0〜2 を入れる = docs/89:224 の順どおり）。
  - `tools/look/cc_final/REPORT_completion.md:31` は、この口を案内したまま。
  - `RUNBOOK_Ric.md` の AF2（`:601`）・AI7（`:996`）も同じ（`:1012` に注は在る）。
  - tools の py / sh には、導線のランでこの口だけを渡す物は無かった（grep）。
- **L-5 足した cvar 3 つに `ECVF_Cheat` が無い**（問い 6）。docs/93 P0 の「閉じる証人」の一覧へ入れる。
- **L-6 台本の「離す」の置き場が 1 つ。** `FlowRigKey`・`FlowRigUpAt` は 1 組なので、0.15 秒より長い止まりが 1.2〜1.8 秒に重なると、前のキーの離しが落ちる。
  - flow1 では起きていない（間隔 0.29〜0.31 秒）。
  - Z / X をほかで読む所は無い（grep）ので、今は害なし。
- **L-7 台本が設定の保存を通る。** `xgear.CCFlowRigBot 1` を Ric の起動（`-XGearNoSavedSettings` なし）で入れると、Ric の設定が味方 0・相手 2 に書き換わる。自動のランは別のファイル。
- **L-8 オンライン（P5）。** 強さは親の手元の設定で、繋いだ人には見えない（複製なし）。docs/89:224 が P5 へ送っている。そのときは複製の変数 1 つと台帳の行が要る。
  - 併せて: p191 で `[CC-COLOR] 機体` の外形の箱（`:609` = 当たり無しの部品も含む）から帯の部品が抜ける。この行を前のビルドと比べる道具は基準を取り直す。

## 台帳に足す行
なし（口 0・複製の変数 0）。
