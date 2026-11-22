# 網の監査 — β P3a（p227〜p234 = `deba437..e04631c`・`tools/ue/cpp_src` と台帳）

（監査役 = 読むだけ。コード・docs・git は変えていない。UE・ビルド・ゲートは回していない。回したのは監査の道具と `git diff / log` だけ。保存 = 主のセッションが返りをそのまま写した）

```
結論: 直してから（破っている 1 件 = B-1・既定の味方の影が、見通しの無い敵の方位を「影が消える」で教える）。
      守っている 30 件・判断できない 6 件・後で 9 件。
      N-13（形 A）とゲートの証拠は、このビルドでは 0 本（STATE.md:378 = これから回す段取り）。
道具: 全 21 行が線の内・赤の行 0（CC のファイル 51・口 5・複製の変数 67 = P1c と同じ数。運動のファイルの cvar 63 = 線 63 のまま）。
      --selftest = 陰性対照 33 / 33 を名指し。
台帳に足す行: なし（差分の + 行に Replicated / DOREPLIFETIME / UFUNCTION(Server・Client・NetMulticast) は 0 件。台帳は差分に出ていない）。
```

行番号はすべて HEAD（e04631c）のファイルの番号。

---

## 破っている

### B-1（N-10 の目の項目・前例 = 段 6 b A-1・段 6 cd B-1・docs/78 §5m-4）既定の味方の影（`xgear.CCAllySil 1`）が、壁の向こうの敵の方位を教える

- 所: `XGearCCPawn.cpp:595-612`（p233 の「手前の機体」の輪）。
- 何が起きているか:
  - 壁越しの味方の影を出す前に、全機体 Q を回し、「倒れていない・Body が見える旗・この味方より 1 m 以上手前・カメラの前・角で重なる」なら影を出さない（`:606`・`:609`・`:611`）。
  - Q が敵のとき、見通しの確かめが無い。`Body->IsVisible()` は部品の旗で、遮蔽は見ない。
  - だから、壁の向こうに居て画面に写っていない敵が、壁越しの味方と角で重なると、その味方の影が消える。
  - 手元の人は、見えている機体（自機・味方・見えている敵）で説明の付かない「影の消え」から、その方位に、味方より手前に、見えない機体が居ると読める。動けば影が点滅する。
- なぜ決まりに反するか:
  - 複製の違反ではない（位置は元から全員に届く = `XGearCCPawn.cpp:288` `bAlwaysRelevant`・docs/86 §6 の「見通しの外の敵の位置」の行）。
  - ただし手元の画面が「前は出なかった敵の位置の手掛かり」を出す。同じ物差し = `XGearCCVfx::FoeSeen`（`XGearCCVfx.h:20-22` の注「見通しの無い敵の位置を、効果で教えない」）・docs/78 §5m-4（見通しのある時だけ）。前例の段 6 cd B-1（状態の効果）・段 6 b A-1（頭上の印）と同じ類。
- 強さ（正直に）:
  - 「無い事」の合図で、分かるのは方位の円錐（2 機の見えの球の角の和）と「その味方より手前」まで。距離・ロール・状態は分からない。
  - 壁越しの味方がその線の上に居る時だけ起きる。
  - 分身と本物は同じ扱い（輪は `Decoys` も `bIsDecoy` も読まない）= 位置の話で、分身の見分けの話ではない。
- 直し方（1 行）: 角の重なりを通った後、敵の Q は見通しの門を通った時だけ数える。`:611` の前に `if (Q->Team != Lt && !XGearCCVfx::FoeSeen(W, Q, Lt)) { continue; }`。見えていない敵は画面に居ないので、影が塗って困る物が無い。線は重なった時だけ引くので増えはわずか（重さは未測定）。
- 直す前の再現（今ある撮るリグで）:
  1. `xgear.CCVfxDo hide:ally`（`[CC-VFX] リグ hide:ally: 置いた（前 F m…・塞ぐ物 …）` を読む）。
  2. `xgear.CCVfxDo infront:foe:<m>`。m = 塞ぐ物より奥で、味方より 1 m 以上手前。
  3. 同じランで、置いた敵への見通しが 0 本である事を確かめる（今の行には無い = 計器を足す）。
  4. 見る行 = `:614` の `[CC-LOOK] 味方の影 …: 手前に機体が重なる = 出さない`。
- 足す計器: 影を出さなかった理由の内訳 3 つ（自機か味方 / 見えている敵 / 見通しの無い敵）。直す前「見通しの無い敵」> 0 → 直した後 0。証人 =「見えている機体が理由」> 0（m を壁の手前にした同じ手順）。

---

## 問いへの答え（短く）

1. **結晶の見えが読む値** = `MatchStartTime`・`CoreOwner`・`bCoreContested`・`SubOwner0/1`・`SubCapTeam0/1` と手元のチームだけ（`XGearCCBoardView.cpp:1077-1081`・`:1125-1128`・`:1263-1265`）。
   - 全部が条件なしの全員向け（`XGearCCGameState.cpp:38`・`:45`・`:48-52`）。docs/86 §6 の表の値には触れていない。`CoreCapTeam`・進み（`CoreProgress`・`SubProgress`）・TeamState は読んでいない。
   - 争奪の揺れ = 材の `Time` ノードの正弦だけ（`tools/ue/18_build_cc_kit.py:2167-2171`）。C++ が書くのは 2 色と `GlowHold`（−1 = 時間・`:1155`）。進みや内部の数では動かない。
   - サブ拠点の揺れの条件 = `CapT >= 0 && CapT != OwnT`（`:1128`）。HUD の札は同じ条件に `Pg > 0` を足して、色の満ちと「相手 n%」を出している（`XGearCCHUDLook.cpp:277-285`・`:289-291`）。規則は制圧の側を立てた同じ回りに進みを足す（`XGearCCRules.cpp:525-533`）ので、条件は実質同じ。世界の側は HUD より少ない（進みを出さない）= 新しい事を教えない。
   - `bCoreContested` は「本物が両方居る」の 1 ビットで、前から全員に届き HUD が出している（`XGearCCHUD.cpp:105`）。世界の側は同じビットの写し。
2. **専用サーバー** = 新しい関数 4 つは何もしない。前から在る関数に足した分は走る（下の L-1）。
3. **味方の影・名札** = 敵の機体・分身には付かない（読み）。新しく分かる事は B-1 の 1 つ。途中参加・復帰・ロール替えで敵へ付く道は、今の編成（人は全員チーム 0）では無い（下の L-3 に将来の但し書き）。
4. **p229** = 運動の結果を変えていない（読み）。運動のファイルの歯止めは越えていない（道具）。Shipping は判断できない（J-2）。
5. **撮るリグ** = 口は前と同じ作法（`ECVF_Cheat` の命令 1 つ）。`xy:` と `wall:` は規則の値（HP・得点・制圧）を直に書かない。出荷で命令が閉じる証人は開いたまま（J-4）。
6. **道具** = 上の表のとおり。

---

## 守っている（新しく足された物の全部）

| # | 決まり | 物 | どこで守っているか |
|---|---|---|---|
| 1 | N-10・N-2 | `CoreMarkEff`・`CoreGlow`・`SubGlow`・`GlowTeam` | `XGearCCBoardView.cpp:1062-1130`。全員向けの GameState と手元のチームだけ。GameMode を読まない。専用サーバーは中立を返す（`:1076`・`:1111`）|
| 2 | N-5（見え）| 争奪・制圧中の揺れ | 材の Time だけ（`18_build_cc_kit.py:2167-2171`）。規則の時刻でも手元の `+= Dt` でもない = 見えだけ |
| 3 | N-1 | `SetGlowParams` | `:1132-1162`。材の引数だけ |
| 4 | N-1・N-2 | `TickBoardV2` | `:1255-1314`。専用サーバーは頭で戻る（`:1257`）。鍵が変わった時だけ配る。MPC・灯の色・材だけ |
| 5 | N-1 | `ApplyCanyon`・`ShowKitActor` の渓谷の口 | `:1164-1176`・`:586`。隠すだけ（当たりは変えない）。呼ぶのは `TickBoardV2` だけ |
| 6 | N-1・N-4 | `ApplyPv`（PV 用の水と滝）・`PvActors`・`PvMIDs` | `:1178-1253`。専用サーバーは戻る（`:1182`）。既定 0 = 作らない・`FindObject` だけ。作る板は当たり無し（`:1230-1232`）・複製なし |
| 7 | N-1 | `ApplyLBRender` の雲海の材・`LBMistBuiltMat` | `:702-720`。材の差し替えだけ |
| 8 | N-1 | `ApplyKitMaterials` の足し（`MarkEff`・中州の印・`CLOUD_SEA`・山の影絵・コアと樹の内側の光）| `:1373`・`:1491-1513`・`:1599`・`:1626-1637`。材だけ |
| 9 | N-1 | `ApplyKitLook` のコアの染める灯の色 | `:2014`。前から在る灯の色だけ |
| 10 | N-1 | `ApplySubTree` の段 0〜6・`SubTreeTierDefault 5`・`BoardV2Default 31` | `:775-794`・`XGearCCTuning.h:409-410`。C++ は隠すだけ。資産の側は J-6 |
| 11 | — | cvar `xgear.CCBoardV2`・`CCCanyon`・`CCPv`・`CCGlowHold`・`CCSubWobble` | `:191-208`。見えだけ。運動のファイルに無い |
| 12 | N-15 | `XGearTuning.h` の定数 34 個 | `:2803-2837`。`LB::CC` の中の足しだけ。PRISMFALL のクラスに CC の網は混ぜていない。ゲートの前後は J-1 |
| 13 | N-10 | 味方の名札の新しい見え（`xgear.CCHudAllyLook`）| `XGearCCHUD.cpp:327-357`。入るのは `bAlly`（`:292`）だけ。読む値は前と同じ（位置・役・名札）。壁越しは前より出す物が減る。味方の分身は何も描かない（味方だけに届く `Decoys`）|
| 14 | N-10 | 敵の名札の字（`LookNameAt` へ差し替え）| `:454`・`:467`。前からの見通しの門（`:297-323`）の内。出る条件は変えていない。分身と本物は同じ道 |
| 15 | — | `LookNamePx`・`LookNameAt`・`xgear.CCHudNamePx`・計器 3 つ | `XGearCCHUDLook.cpp:26`・`:216-237`・`XGearCCHUD.cpp:1269`。描くだけ |
| 16 | — | `HudFontLight`・`FXGearCCHudText::Face`・`FontOf` / `MeasurePx` の引数 | `XGearCCCfg.cpp:318-350`・`XGearCCHudWidget.h:24`・`.cpp:16`。手元の書体だけ。呼ぶのは HUD の描きだけ |
| 17 | N-10 | `TickAllySil` の対象 | `XGearCCPawn.cpp:573-581`。手元の人の機体が居て、同じチームの時だけ。居ない間は誰にも付けない（`Lt = −1`）。自機・敵・倒れた機体・味方の分身は外。敵のチームの器は読まない |
| 18 | N-1・N-7・N-9 | 部品 `AllySil`・`AllySilMID` | `:620-644`。登録の前に当たり無し・重なり無し・影無し・ナビ無し。複製なし。専用サーバーでは作らない（`:564`）。CC の線は当たりのある物だけ拾う |
| 19 | N-10 | 方式 2 の CustomDepth | `:567-568`。チームを見る前に全機体へ同じに掛ける = 分身と本物・敵と味方で差が無い。読む物は影の材 1 つだけ（grep = `24_build_cc_team_rim.py:210`）。端は J-3 |
| 20 | N-10 | `HullLosN`・`AllyLosN`・`AllyLosFrame` | `XGearCCVfx.cpp:397-411`・`XGearCCPawn.h:299-300`。味方にだけ使う。配らない素の欄 |
| 21 | — | cvar `xgear.CCAllySil`・`CCAllySilOp`・`CCAllySilGlow`・材の読み込み | `XGearCCPawn.cpp:119-140`。手元の見えだけ。`CCAllySilGlow` は `ECVF_Cheat` |
| 22 | N-3・N-4 | p229 の刻みの前後の読み | `XGearCCMovement.cpp:510`・`:519`・`:890`・`:894`・`:968`・`:972`。`PushSteps`（`StepOnce` の中 `:1202` が数える）を前後で読むだけ。`StepOnce` と、そこから呼ばれる物に差分は無い |
| 23 | N-3・N-4 | `FCCSaved::bPush` | `XGearCCMovement.h:246`。読むのは `Reconcile` の札の集計だけ（`:942-943`）。照合の条件（`:918-923`）・`CaptureState` / `RestoreState`・入力には入らない。複製しない |
| 24 | N-3・N-14 | `Reconcile` の札（`FCCCorrCause`・`NetCauseN`・`NetCauseCm`・`LastCause`）| `:930-949`・`:986-996`。戻すと決めた後に読むだけ。早い return（`:906`・`:909`・`:926`）より後。`++NetCorr` は 1 か所（`:978`）で必ず `++NetCauseN` に届く。札 0 ⇔ `bSwitch` = `NetCorrSwitch` と同じ条件。数はどこでも 0 に戻さない（`ResetNet` `:753-762`）= 集計の 2 つの自己点検は読みで合う |
| 25 | N-3（道具）| 運動のファイルの歯止め | cvar 63 = 線 63・手元の時刻 0・乱数 0・入力の機器 0・自機の枝 0。足した線 `CzGapCm` は定数 |
| 26 | N-11・N-12 | `[CC-NETCAUSE]` の行と `xgear.CCNetCauseMax` | `XGearCCPawn.cpp:1529`・`:1762-1771`・`:2256-2265`。ログだけ。口・複製 0 |
| 27 | N-1 | リグの動詞 `ally:`・`foe:`・`infront:` | `XGearCCGameMode.cpp:1146-1152`・`:1214-1227`。前からの `Put`（`:1135-1143`）= 規則の口 `RigRevive` + 置くだけ |
| 28 | N-1 | リグの動詞 `hide:ally`・`hide:foe` | `:1153-1198`。線を引いて `Put` |
| 29 | N-1 | リグの動詞 `xy:` | `:1199-1213`。`RigRevive`（`XGearCCRules.cpp:314-322`）+ `PlaceAtLevel`（`XGearCCPawn.cpp:1436-1445`）。HP・得点・制圧を直に書かない（道具 `n1_server_only_writes` 0）|
| 30 | N-1・N-5 | リグの動詞 `wall:`・`#include "XGearCCWall.h"` | `:1228-1253`・`:16`。壁の欄は壁の口 `ServerInit`（権限の確かめ `XGearCCWall.cpp:76`）を通す。時刻は GameState の時計。節 31 = 5 枚全部。飛ばす物 = 置き場の確かめ・残り回数・再使用 = リグだけ（前例 = 台本 7 `XGearCCSkills.cpp:1288`）。GameMode はサーバーにしか無い・命令は `ECVF_Cheat`（`:103-108`）|
| （30 に含む）| — | p232 の重さの集計・`[CC-FRAMEMS]`・`xgear.CCFrameUi` | `:186-193`・`:2047-2052`・`:2996-3004`。框のリグの中だけ。撮る枚に UI を入れるかの旗だけ |

---

## 判断できない

- **J-1（N-13・N-15）このビルドの形 A とゲートの行が無い。** 渡された物に `net_run.txt` もゲートの行も無い。要る行:
  - client.log = `[CC-BOARDV2] 制圧の見え`（試合の鍵がコア 1・2・3 とサブの制圧中へ動く）・`[CC-LOOK] 味方の影` の「出した / 隠した」・`[CC-NETCAUSE] 集計`（札の和と切り替えの計器が 2 つとも合う）・`[CC-NET]` の戻しの帯が p226 と同じ（`tools/net/xgear_corr_cause.py`）。
  - server.log = L-1 の「0 行の側」と「出る側」。
  - 盤面 A / B・導線・PRISMFALL の前後（`XGearTuning.h` を触った）。
  - 同じ種の束 50 / 50 は p229 と見えの証拠にならない（束は描かないサーバーだけ = `History` も `Reconcile` も影も走らない）。
- **J-2 Shipping のコンパイル（p229・p232）。** `UE_LOG` の中だけで使う局所変数が在る（`XGearCCPawn.cpp:1766-1767` の `Cz`・`GSc`、`:2257-2258` の `CzSum`・`GSc`）。`GGameThreadTime`・`GRenderThreadTime`・`GGPUFrameTime`（`XGearCCGameMode.cpp:2050-2051`）も同じ。設計の覚え書きは「コンパイルしていない」（`tools/look/beta/net_corr_cause_design.md:103`）。要る物 = Shipping のコンパイルのゲートの行。
- **J-3 方式 2（`xgear.CCAllySil 2`・既定でない）の端。** 材は「いちばん手前の不透明な物が機体」の画素を塗らない。許容 = 距離の 0.4% か 8 cm の大きい方（`tools/ue/24_build_cc_team_rim.py:180-182`）。CustomDepth は壁で切られないので、許容より薄い遮蔽のすぐ裏に敵が居ると、影に機体の形の穴が開きうる（結晶の壁は厚さ 1.2 m = 100 m 以内は許容の外）。要る物 = 盤面でいちばん薄い遮蔽の厚さと、方式 2 で B-1 と同じリグの枚。
- **J-4 出荷で `xgear.CCVfxDo` が閉じる証人。** 前の D-4・E-9 のまま。`tools/look/beta/cvar_witness_shipping.txt` に `CCVfxDo` も命令の行も無い（grep 0 件）= 在る証人は変数の分だけ。要る物 = Shipping で `xgear.CCVfxDo wall:9` と `xy:foe:0:0` を打って `[CC-VFX] リグ` が 0 行（同じログに他のタグが在る事も・`-ExecCmds` の道も）。
- **J-5 影と名札の画の証拠。** 読みでは敵に付かない。枚は見ていない。要る物 = 敵と味方が同時に壁越しに居る枚で、影が味方だけ・敵のクライアントで分身と本物が同じ（P1c の J-4・J-5 と同じ類）。復帰・ロール替えの後の `[CC-LOOK] 味方の影の部品を作った`（`:630`）の機体名が味方だけである事。
- **J-6 樹の段 4〜6 の当たり。** 既定が 28 m → 44 m に変わった。C++ は隠すだけで当たりを配らない。段の物が当たりを持つかは kit の側（差分の外・読んでいない）。持つなら弾・見通し・bot の目に効く。要る物 = kit の `build.json` の subtree の当たりの設定か、盤面 B のゲートの運動の行と `[CC-CAMPILLAR]` の機体に当たる数。

---

## 後で

- **L-1（問い 2 の答え）前から在る関数に足した分は、描かないサーバーでも走る。**
  - 根拠（読み）: GameMode が View を生み（`XGearCCGameMode.cpp:323`）、`Tick` が守り無しで呼ぶ（`:519`・`:540`・`:583`・`:595`・`:603`・`Tick` の頭 `:502` からここまで早い return 無し）。`XGearCCBoardView.cpp` と `XGearCCGameMode.cpp` の網の形の守りは、新しい 4 か所だけ（grep）。
  - 根拠（ログ）: 前の形 A の server.log に `[CC-KITMARK]`・`[LB-ATMOS]`・`[CC-SUBTREE]`・`[CC-ISLESTATE]` が在る（`C:/xgear_tools/s6b/formA4/server.log`・`C:/xgear_tools/s5/formA_bots/server.log` = どちらも 4 行）。
  - サーバーで走る足し: 雲海の材の読み込みと差し替え（`:702-720`）・`CLOUD_SEA` と山の影絵の材の読み込み（`:1503`・`:1509-1512`）・内側の光の引数（`:1599`・`:1635`）・行 3 種。アクタは作らない。規則・当たりには触れない。決まりに無いので破りではない。
  - ゲートの行は文言で分ける（同じタグ `[CC-BOARDV2]` が両側に出る）。
    - server.log に出る側（盤面 B）: `足場の雲の層`・`材を配った`・`[CC-SUBTREE] 大きい段`。
    - server.log で 0 行の側: `制圧の見え`・`xgear.CCBoardV2 …（実効`・`[CC-CANYON]`・`[CC-PV]`・`[CC-LOOK] 味方の影`。
  - 軽くするなら、`TickViewMats` の見えの配りをサーバーで丸ごと飛ばす（前からの宿題と一緒に）。
- **L-2 `ECVF_Cheat` の無い新しい cvar 11 個**（前の L-5 / L-6 の一覧へ）: `xgear.CCBoardV2`・`CCCanyon`・`CCPv`・`CCGlowHold`・`CCSubWobble`・`CCFrameUi`・`CCHudAllyLook`・`CCHudNamePx`・`CCAllySil`・`CCAllySilOp`・`CCNetCauseMax`。どれも敵の情報を開けない（`CCHudAllyLook 0` は味方の壁越しの札が戻るだけ）。`CCAllySil` は B-1 の直しの後、陰性対照の口として残すなら閉じる側へ。
- **L-3 `TickAllySil` の守りに「設定が届いた後」が無い。** `Team` の既定は 0（`XGearCCPawn.h:172`）。今は人が全員チーム 0（`XGearCCGameMode.h:44`・書く所 0 = grep）なので既定と本当の値が同じ = 道は無い。人がチーム 1 に入る形（対人）にした時、入った直後の手元でチーム 0 の敵が味方扱いになりうる（影と味方の名札）。`:576` に `MeP->ConfigSerial > 0` を足せば閉じる。HUD の `bAlly`（`XGearCCHUD.cpp:292`）と `XGearCCCfg::LocalTeam`（居なければ 0 = `XGearCCCfg.cpp:187-201`）も同じ前提。
- **L-4 味方の分身が出た直後の 1〜数フレーム。** 分身の機体が `Decoys` の一覧より先に届くと、味方の画面で分身に影と名札が付く。味方だけの話で、敵には何も出ない。
- **L-5 状態が変わるたびに `ApplyKitMaterials` を丸ごと配り直す**（`:1300`）。コアの争奪のビットは縁で頻繁に変わりうる。行も毎回 4 種以上出る。重さは未測定（軽さの方針 = `[CC-FRAMEMS]` か csv で名指し）。
- **L-6 `HullLosN` は結晶の壁も「塞ぐ物」に数える**（WorldStatic）。透ける壁の向こうの味方が「壁越し」扱い（名札なし・影あり）。リグの `hide:` は結晶の壁を除いている（`XGearCCGameMode.cpp:1182`）= 物差しが 2 つ。網の話ではない = Ric の目。
- **L-7 文言。** 材が無い時の行は「v5 を回す」（`XGearCCPawn.cpp:136`）・作る側は `VER = "v6"`（`24_build_cc_team_rim.py:17`）。`xgear.CCVfxDo` の説明（`XGearCCGameMode.cpp:104`）に新しい動詞 6 つが無い。
- **L-8 docs/86 に行が無い。** 「世界の側の制圧の見え = 全員向けの値だけ」「味方の影 = 手元だけ・敵の機体は見通しの門」（P1c の L-7 の続き）。B-1 の直しと一緒に §6 へ。
- **L-9 前の開いたまま。** P1c の L-8（M-1・M-4・M-5・M-8〜M-11・E-4・E-8）はこの差分で動いていない。

---

## 主のセッションの対応（この下は監査役の文ではない）

対応は `tools/look/beta/REPORT_beta_P3a.md` の「監査」の節と STATE の [B3A-2] に書く。
