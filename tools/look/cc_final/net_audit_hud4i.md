# 網の監査 HUD4i の記録（1 回目）

> 監査役 = 記憶の無い新しい役（xgear-net-auditor・モデル Fable）。2026-12-18。「CC の扱い」より上は監査役の返りをそのまま保存した物（会話の記録から取り出した）。

# 網の監査 HUD4i（撮る口・細い全円・倒れの前の板・輪の先揃え・撃破の印の計器・許可表 +3・リグ CCKillTestNear / 読むだけ）

範囲: `git diff 6a01c73e..HEAD -- tools/ue/cpp_src/XGear`（5 ファイル・+130 −4）。C++ は 3a207744（build_i4）から HEAD まで差分 0。作業ツリーの `tools/ue/cpp_src`・`data`・`docs` に未コミットの差分なし。UE・ビルド・ゲートは走らせていない。ファイルは 1 つも変えていない。
略: HU = XGearCCHUD.cpp / HL = XGearCCHUDLook.cpp / HW = XGearCCHudWidget.cpp / Pb = XGearCCProbe.cpp / Ph = XGearCCProbe.h / Ru = XGearCCRules.cpp / GM = XGearCCGameMode.cpp / Pw = XGearCCPawn.cpp。行番号は HEAD。

申告:
- 一覧の外の読むだけの命令を打った: `git status --short`、`grep`・`head`・`cut`・`echo` へのパイプ。書き込みは無い。
- `tools/net/xgear_probe_allow.py` は一覧に無いので走らせていない（Read で読んだ）。
- `C:\xgear_tools\hud4i\` のログと `tools/look/beta/hud4i/REPORT_hud4i.md` を読んだ（下の「見た証拠」）。

## 結論

**直してから（破っている 1 件）。判断できない 4 件。**

- 破は文書の 1 句だけ。docs/86:226 が「表の Cheat の印の口は 5 個」と名前を並べたままで、コードの表は 6 個になった。
- 申告 1〜7 のコードは、読みでは試合の計算・複製・運動へ届かない。型・口（RPC）・複製の変数の増減は 0。
- 「通す」と書けないもう 1 つの理由は、この版のゲート一式（同じ種・形 A ほか）がまだ無い事。

道具: 通った（`[NET-AUDIT] 全部の行が線の内`・CC のファイル 83・口 5・複製の変数 83）。道具は許可表・Cheat の印・HUD の描きを見ないので、下は目で読んだ。

## 破っている

**破-1（docs/86 §8 の 226 行とコードの表が合わない = pkg1b 破 A-2 と同じ型）**
- 何が起きているか: `docs/86_CC_Network_Design.md:226` は「表の Cheat の印の口は 5 個（`xgear.Shell`・`CCShotPair`・`CCShotList`・`CCShotBobT`・`CCHudMock`）」。Pb:47 の注釈と表（Pb:69）は 6 個（`xgear.CCShotBannerAge` が増えた・HL:443 `ECVF_Cheat`）。この範囲に docs/86 の差分は無い。
- なぜ反するか: 正典 1 番が名前を閉じて並べている。「計器が新しく開ける口はこれだけ」の線が文書とコードでずれる。
- 直し方: docs/86:226 の 1 句を「6 個（…・`CCShotBannerAge`・…）」に直す。C++ は変えなくてよい。
- 6 個の根拠:
  - 宣言の直読み: XGearShell.cpp:33-35・GM:112・GM:113・GM:114-115・XGearCCCfg.cpp:488・HL:443。
  - 測る版の記録: `c1_ship_day\probe.txt` の X の行で「（Cheat の印）」が付くのは 6 行（45・60〜64 行）。
  - 前から在る 37 行の残りは pkg1b の表の読みを引いた（今回は 1 行ずつ読み直していない）。
  - 新しい 2 行 `CCH4ArcClose`・`CCH4DeadOld` は印なし（HL:447・451）。

## 問い a（1〜5 は見えだけか）= 守っている（読み）

- 型・口・複製: `UCLASS`・`USTRUCT`・`UENUM`・`UFUNCTION`・`UPROPERTY`・`DOREPLIFETIME` の増減は 0（差分の grep）。ヘッダの差分は 0。`data/cc_net_registry.json` はこの範囲で差分 0。台帳に足す行は要らない。
- 1 `xgear.CCShotBannerAge`（HL:442-443・1394-1403）:
  - 替わるのは描く時の `Age` だけ。`LookBannerT`（HL:1384）は書き換えない。
  - `Age` の先は帯の絵と `bLookBannerOn`（HL:1405）。`bLookBannerOn` を読むのは HUD の描きの 7 か所だけ（HL:1378・1499・2098・2683・2855・3069・3568）で、どれも「帯が出ている間は知らせ・終盤までの時計を描かない」。
  - 足した `XGearCCProbe::Fact`（HL:1402）は計器が入の時だけ。旗 0 では空（Ph:23-24）。
- 2 `xgear.CCH4ArcClose`（HL:450-451・3478-3479）: `H3Arc` の折れ線の点の並びだけ。負の値は 0 に切る。上限は無い（大きい値 = 円を何周も粗く描く・見えだけ）。
- 3 `xgear.CCH4DeadOld`（HL:446-448・2514-2522）: 描く枝と記録の行だけ（問い d）。
- 4 `xgear.CCH4RadialEnsure`（HW:17-57・439-444、呼ぶ所 HL:596・4349）:
  - `LoadObject` と `EnsureIsComplete` は `#if WITH_EDITOR` の内だけ（HW:46-56）。`ShaderCompiler.h` と `GShaderCompilingManager` も同じ囲いの内（HW:18-20・38-42）。
  - 囲いの外に在る物: cvar の登録（HW:25-26）・`GRadDrawN` の数え（HW:439-441）・最初の 16 回の記録の行（HW:442-443・`RadShaderComplete` は読むだけ）。「製品の版では空」は関数 `XGearCCHudRadialEnsure` 1 つの話。
  - 描かないサーバー（`-server -nullrhi`）は HUD が無いので走らない（読み）。
- 5 `[CC-HUD-KM]`（HU:43・918-927・939-944）: 静的な数を読むのは記録の 2 行だけ。`Me->KillFlashT`・`GetNetMode()`・`Kt`・`Ak` は読むだけ。
- 同じ種の一致:
  - 運動・bot のファイルに差分なし。規則のファイルの差分は `#if !UE_BUILD_SHIPPING` の内のリグだけで、既定では比べ 2 つで抜ける（問い c）。
  - 既定で走る新しい道のうち、描く以外の事をするのは開発の版の先揃えだけ（同期の読み + 止まるフレーム）。
  - 走らせた証拠は無い（判 1）。ゲートがずれた時に最初に切る口は `xgear.CCH4RadialEnsure 0`。

## 問い b（許可表の 3 行）= コードは守っている / 文書は 破-1

| 名前（Pb の行） | 印 | 読む側 | 敵の値・見通しの門・規則に届くか |
|---|---|---|---|
| `xgear.CCShotBannerAge`（69・所 3） | 有（HL:443） | HL:1397-1405 → 帯の絵と `bLookBannerOn` | 届かない。手元の HUD で知らせが減る方向だけ |
| `xgear.CCH4ArcClose`（70・所 3） | 無（HL:451） | HL:3478 | 届かない |
| `xgear.CCH4DeadOld`（71・所 3） | 無（HL:447） | HL:2514 | 届かない（1 = 前の板を描く。板の中身は前から在る倒した相手の紋章と残り秒） |

- pkg1b 破-1 の類は開け直していない。3 つとも見通しの門・規則・配る物を読まない。道具の「入れてはいけない名前」18 個（xgear_probe_allow.py:32-35）は表に無い（表を目で読んだ）。
- 表は 40 行（Pb:51-93 を数えた）。
- 配る版（旗 0）:
  - 計器の道は口ごと無い。Pb は `#if XGEAR_WITH_PROBE`（Pb:25〜308）の内で、3 行もその内。`ShotCvarAllowed` は常に偽（Ph:27）。
  - cvar そのものは配る版にも在る。`CCShotBannerAge` は Cheat の印で置けない。`CCH4ArcClose`・`CCH4DeadOld`・`CCH4RadialEnsure` は印なしで ini で置ける（手元の見えだけ・tune7 J-3 の類）。
  - REPORT §1b の「配る版には口ごと無い」は計器の道の話で、cvar が無い訳ではない。
- 注釈「Cheat の印の口は 6 個」（Pb:47）は表と合う。合わないのは docs/86:226（破-1）。
- 撮る口 17 の項目の道（所 2）: 製品の版は `ShotApply`（GM:2649-2657）が表の名前だけ置き、`ShotRestore`（GM:2660〜）が戻す。前からの作り。
- 測る版の証拠（`c1_ship_day\probe.txt`）: `exec_ok=23・exec_rejected=0・shot_rejected=0`、A の行に 3 つ、`X|xgear.CCShotBannerAge 1.0206|口・置いた → 1.0206（Cheat の印）`、`F|banner|合図の歳 手元 -0.0000 秒 → そろえた 1.0206 秒`。ほかの置き場の probe.txt は読んでいない。

**表の文が振る舞いと合わない所（破には数えない）**
- Pb:69 と HL:443 の「撮る時だけ」は違う。値が 0 以上の間、口 17 の瞬間に限らずずっと効く。
  - 証拠: `shot_i1ens1day\ue.log:2099`「手元 -0.0000 秒 → 1.0206 秒」= 合図が生まれたフレームから。
  - 0〜3 の値では合図が消えず、`bLookBannerOn` が真のまま = 中央上の知らせと終盤までの時計がそのランの間ずっと出ない。
  - `xgear.CCShotBobT`（口 17 の枝の中でだけ置く・GM:1225）とは作りが違う。
  - 直し方: What を「値が 0 以上の間ずっと（合図が消えず、知らせと終盤までの時計も出ない）」に。

## 問い c（リグ `xgear.CCKillTestNear`）= 守っている（読み）

- 製品の版: 宣言（Ru:91-92）も本体（Ru:2771-2792・2804）も `#if !UE_BUILD_SHIPPING`（Ru:89-94・2768-2808）の内。口は `ECVF_Cheat`（Ru:92）。
- 既定（0）の時:
  - 置く塊は `GXGearCCKillTest > 0.f && GXGearCCKillTestNear != 0 && …`（Ru:2771）で入らない。
  - ClientHit は `if (GXGearCCKillTestNear != 0)`（Ru:2804）で送らない。
  - `xgear.CCKillTest` も 0 なら、足した物は比べ 2 つだけ。
- サーバーだけか: 規則は GameMode が作る（GM:1444）= 権限の側だけ。クライアントで口を置いても読む所が無い。
- ほかのリグと同じ作りか:
  - `Kill(Ek, Hk, …)` → `Hk->ClientHit(Ek, 1.f, Ek->bDead)`（Ru:2803-2804）は `RigKill2Tick` の Ru:3024 と同じ形。
  - 置き方 `PlaceAt` + `SetDrive(0, 0, true)`（Ru:2787-2788）は規則の台本（Ru:2710-2719）と同じ道具。`PlaceAt` は巻き戻しの控えを消す（Pw:1639）。
- `static TWeakObjectPtr<UWorld> NearW`（Ru:2773）:
  - `bKillTestDone` を偽に戻す所は無い（XGearCCRules.h:256・Ru:2802 だけ）。`Rules` を作るのは GM:1444 の 1 か所で、空にする所は無い（grep）。
  - つまり 1 つの世界で台本は 1 回。NearW が先に止める場面は無い。「同じ世界の 2 回目に効かない」は NearW でなく `bKillTestDone`（HUD4f からの作り）で決まる。
  - 世界が替われば（open）弱い参照は別物（番号 + 通し番号の比べ）= 前の世界を掴まない。
  - 置けなかった刻み（人か敵が居ない）は NearW を置かないので、次の刻みにやり直す。
- 走らせた証拠（開発の版・サーバー + クライアント・往復 100 ms）:
  - `net_k4\server.log:1913`「t=44.71 … VESPER を PLAYER 1 の前 30 m に置いた」→ `:1917`「t=45.02 … 倒した（28 m）」。k5・k6 も同じ形（k5 `:1922`・`:1927`、k6 `:1907`・`:1912`）。
  - クライアント: `net_k4\client.log:2489`「撃破の印の決め … 見通しが在って相手の位置に出した 1・見通しが無い 0」→ `:2490` と `:2527` の `[CC-HUD-KM]`（出た・消えた）。k5・k6 も同じ形。
  - ビルドの証人: 「前 30 m に置いた」の行は build_i4 のコードにしか無い。

リグの弱い所（開発の版だけ・結論は変えない）:
- 置く相手（人でない敵・T−0.3 秒・Ru:2780）と倒す相手（人も含むいちばん近い敵・T・Ru:2799）を別々に選ぶ。0.3 秒の間に bot は動く（ログで 30 m → 28 m）。別の敵が近ければ、置いた相手と倒す相手が違う。
- 分身と `MaxHP <= 0` を除いていない（`RigKill2Tick` は Ru:3002 で除く）。`Homes` に分身が載るかは読んでいない。
- 見通し・壁・盤面の内を確かめずに「前 30 m」へ置く。

## 問い d = 守っている（読み）

記録の行:
- `[CC-HUD-KM] 出た`（HU:924）は、見通しの門の `break`（HU:891）の後 = 印を描いた時だけ出る。中身は撃破の列の名前・歳・手元の撃破の残り・網の役。同じ所に前から在る行（HU:928）が名前と画面の位置を出している = 敵の値は増えていない。
- `消えた`（HU:942）は時刻と不透明度だけ。
- `[CC-HUD] 倒された時の前の板`（HL:2519）・`合図の歳をそろえた`（HL:1401）・`[CC-HUD4-RAD]`（HW:54・442）に、位置・分身の真偽・敵の再使用は無い。
- 製品の版は UE_LOG が無い。

倒された時の前の板（HL:2514-2522）:
- HL:2521 `Hud3Live() && !GH4RespTop` は前と同じ式で先に評価される = HUD3 の輪（`DrawH3Respawn`）と `xgear.CCResp4 0` の時の描きは消えない。
- `GH4RespTop` は同じフレームの中で先に決まる（HL:901 で偽 → HU:284 `DrawH4Respawn` → HU:409 `DrawLookSelf`）。
- 真になるのは HL:5622 の 1 か所で、HL:5338 の後は 5622 まで関数の return が無い（ラムダの中だけ）= 倒れている間に H4 の画面が描かれたフレームだけ真。
- H4 の画面が無い時（`!GL`・`Resp4() == 0` = HL:5300）は偽のまま = 前の描きが出る。
- 部品でない見えの板（HL:1725）は H4 の画面と同時に成り立たない（`Hud4Live` は `Hud3Live` を含む = HL:937、`Hud3Live` は見え 6 を含む = HL:928）。申告の「DrawLookSelf の中」の実体は `DrawPartsSelf`（HL:2514）。
- 残る窓（見えだけ）: H4 の数字は `bKnown && Kr0 > 0.01`（HL:5593）で出る = 入りの約 0.55 秒は残り秒がどこにも出ない。復帰の時刻が届く前の刻みは、前の板も 0 を出すだけだった。
- 証拠: `shot_i1dead2day\ue.log:2112`「描かない（xgear.CCH4DeadOld 0）」・`:2180`「描いた（前の作り）（xgear.CCH4DeadOld 1）」。

## 問い e（気づき・決まりの外）

1. **先揃えの止まるフレームは 45 ms より長い事が在る。** 開発の版のクライアントで 263.2 ms（`net_k4\client.log:1908`）・57.8 ms（k5 `:1926`）・65.5 ms（k6 `:1926`）。REPORT §2 は「45 ms」。入った直後の長いフレームは HUD4h の時計のずれの元と同じ類。開発の版だけ。
2. REPORT §2 の「世界ごとに 1 回」は違う。`GRadEnsured`（HW:29・47・50）はプロセスで 1 回。
3. 材が読めない時（HW:49 で戻る）は `GRadEnsured` が立たず、毎フレーム `LoadObject` を試す（HL:4349）。開発の版だけ。
4. 計器「揃っているか」は「写る」と同じでない。`shot_i1ens0day\ue.log:2194-2217` は 7 回続けて 0（見えたのは頭の 8 行）だが、REPORT は 2 回目から写ると書く。
5. 静的な計器（`GKm*`・`GDeadOld*`・`GShotBannerAgeLogged`）は世界をまたいで残る。次の世界の頭に古い「消えた」が 1 行出うる（記録だけ）。
6. `CCH4ArcClose` は既定で、呼ぶ側が重ねを渡さない全円の全部に効く（HL:3478）。細い線で描く満ちた輪も同じ。CC 自身が「与えたダメージの印の丸 = 未測定」と書いている（REPORT §3 ①）。
7. 撃破の印が歳 1.8 秒で消える（依頼の 3 秒と違う）のは前からの式（HU:864・892-893）。この差分は変えていない。
8. 台帳の `ClientHit` の `rate` にリグの呼び出しは書かれていない（前からの `RigKill2` も同じ）。足さなくてよい。

## 判断できない

1. **同じ種の一致**: この版の同じ種 8 本が無い。要る物 = HEAD のビルドで `z3_det_*` と同じである事。あわせて、比べる道具が新しい行（`[CC-HUD] 倒された時の前の板`・`[CC-HUD4-RAD]`・`[CC-HUD-KM]` = 壁の時計で数や値が変わる）を拾わない事。
2. **N-13 と残りのゲート**:
   - 在る: `net_k4\net_run.txt`「通った・サーバー + クライアント・75 秒・往復 100 ms・揺れ 10」。項目 5 と 7 の台本の場面（リグが入）だけ。k5・k6 は net_run.txt を読んでいない（ログの行だけ）。
   - 無い: 既定の値での形 A のゲート一式・入口・導線・チーム撃破・盤面 B。
3. **U-1（HUD の描く所に触った）**: はみ出しの道具（`tools/ui/xgear_ui_bleed.py --parts`・`--screen`）の出力 3 つ（居座るはみ出しの画素の数・証人・陰性対照）が渡されていない。
   - 在る物: REPORT §3 の同じ瞬間の前と後（① 7 か所 3〜9 画素・継ぎ目に最大 14 階調の残り / ③ 36,575 画素）と、画素の基準 20 場面の塊の和 0（§1b）。枚そのものは見ていない。
4. **build_i4 の配る版（旗 0）の exe**: 読みでは計器の道は入らない。この版の `xgear_pkg_check.py --want-probe 0` の F の行と、旗 0 の exe に計器の引数を渡して何も出ない記録は渡されていない。

## 守っている（差分の新しい物の全部）

- N-1・N-7・N-9: 規則の値を書く新しい所はリグだけ。サーバーだけの類の中・`#if !UE_BUILD_SHIPPING`（Ru:2768-2808）。
- N-2: HUD に GameMode の読みは足していない（道具 0）。
- N-3・N-4・N-5: 運動のファイルに差分なし。HU・HL の `FPlatformTime::Seconds()` は記録の行だけ。
- N-6・N-17: bot のファイルに差分なし。リグの `SetDrive` は台本の 1 刻み。
- N-8・N-11・N-12: 新しい口と複製の変数は 0。台帳の差分 0。
- N-10: 配る物は足していない。新しい記録の行に敵に配らない値は無い（問い d）。
- N-14: HU:924 の `GetNetMode()` は記録だけ。リグの `IsPlayerControlled` は台本の相手選びだけ。
- N-15: 差分は `XGearCC*` の 5 ファイルだけ。
- N-16: 着地の指定に触れていない。
- 新しい物ごと:
  - `GKm*`（HU:43）・`[CC-HUD-KM]` 2 行（HU:918-927・939-944）
  - `XGearCCProbe.h` の読み込みと前方宣言（HL:12・37）
  - `xgear.CCShotBannerAge`・`GShotBannerAgeLogged`（HL:442-444・1394-1403）
  - `xgear.CCH4DeadOld`・`GDeadOld*`（HL:446-448・2514-2522）
  - `xgear.CCH4ArcClose`（HL:450-451・3478-3479）
  - `XGearCCHudRadialEnsure` の呼び出し 2 つ（HL:596・4349）
  - `xgear.CCH4RadialEnsure`・`RadShaderComplete`・`RadJobsLeft`・`XGearCCHudRadialEnsure`（HW:17-57）・最初の 16 回の行（HW:439-444）
  - 許可表の 3 行と注釈（Pb:47・69-71）
  - `xgear.CCKillTestNear`（Ru:91-92）・置く塊（Ru:2771-2792）・ClientHit（Ru:2804）

## 台帳に足す行

無し（口と複製の変数は 0）。

## 見たファイル

- `C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear\XGearCCHUD.cpp`（262-321・840-964）
- `…\XGearCCHUDLook.cpp`（890-919・1386-1445・1494-1514・1724-1735・2470-2561・3458-3482・4336-4353・5262-5629）
- `…\XGearCCHudWidget.cpp`（差分の所）・`XGearCCProbe.cpp`（全部）・`XGearCCProbe.h`
- `…\XGearCCRules.cpp`（80-99・388-436・770-789・2700-2819・2940-3028）・`XGearCCRules.h`（256）
- `…\XGearCCGameMode.cpp`（109-115・1428-1451・2640-2666）・`XGearCCGameMode.h`（151）・`XGearCCPawn.cpp`（826-837・1637-1672・2550-2576）・`XGearCCCombat.cpp`（112-129）・`XGearCCCfg.cpp`・`XGearCCCfg.h`（Hud3Live・Hud4Live の所）
- `C:\Users\佐藤　陸\prismfall\prismfall\docs\86_CC_Network_Design.md`（224-227）・`data\cc_net_registry.json`（ClientHit の行）
- `C:\Users\佐藤　陸\prismfall\prismfall\tools\net\xgear_probe_allow.py`・`tools\look\beta\hud4i\REPORT_hud4i.md`
- `C:\Users\佐藤　陸\prismfall\prismfall\tools\look\cc_final\net_audit_pkg1b.md`・`net_audit_pkg1d.md`
- `C:\xgear_tools\hud4i\net_diff_hud4i.patch`

見た証拠（grep で当てた行だけ）:
- `C:\xgear_tools\hud4i\net_k4\server.log`・`client.log`・`net_run.txt`、`net_k5`・`net_k6` の `server.log`・`client.log`
- `C:\xgear_tools\hud4i\shot_i1ens1day\ue.log`・`shot_i1ens0day\ue.log`（頭の 8 行）・`shot_i1dead2day\ue.log`
- `C:\xgear_tools\hud4i\c1_ship_day\probe.txt`（P・A の 3 行・X・`F|banner`）

---

## CC の扱い（2026-12-18・build_i5）

| 指摘 | 扱い |
|---|---|
| 破-1 docs/86:226 の「Cheat の印の口は 5 個」| 直した = 6 個（`CCShotBannerAge` を足した）。C++ は変えていない |
| 表の文「撮る時だけ」が振る舞いと合わない | 許可表の文と口の説明を直した（値が 0 以上の間ずっと効く・合図が消えず知らせと終盤までの時計も出ない）。振る舞いは変えていない（撮りのランだけで置く口）|
| e1 先揃えの止まるフレーム 45 ms より長い事が在る（263 ms）| REPORT §2 を 45〜263 ms に直した |
| e2 「世界ごとに 1 回」は違う（プロセスで 1 回）| REPORT §2 を直した |
| e3 材が読めない時に毎フレーム読みに行く | 直した（1 回で止める・開発の版だけ）|
| e4 計器「揃っているか」は「写る」と同じでない | REPORT §2 の表に書いた |
| e5 静的な計器が世界をまたいで残る（古い「消えた」が 1 行出うる）| 記録だけ = そのまま |
| e6 `CCH4ArcClose` は細い全円の全部に効く・与えたダメージの印の丸は未測定 | REPORT §3 ① に未測定と書いてある = そのまま |
| リグの弱い所（置く相手と倒す相手を別に選ぶ・分身を除かない・見通しを確かめない）| 開発の版の測り用 = そのまま（測りの 3 本は置いた相手を倒した = ログ）|
| 判 1・判 2 この版のゲート一式が無い | 監査の後に回した（REPORT §7）|
| 判 3 U-1 はみ出しの道具の出力が無い | REPORT §7 |
| 判 4 配る版（旗 0）の exe の確かめが無い | REPORT §7 |
