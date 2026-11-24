# 監査: 見え 6（ガラスの板）+ はみ出しと要らない光（2026-11-25・記憶の無い新しい役・差分 4aa85c3..HEAD）

CC の覚え: 役の返りをそのまま写した（役は書けない）。対応は末尾の「CC の対応」と `tools/look/beta/REPORT_beta_glass.md` の 7 節。

---

結論: 直してから（破っている 1 件 = U-1 の ③ の枚の名前だけ・軽い）+ 判断できない物がある（7 件 = U-1 が 6・出荷の版の閉じ方が 1）。N-1〜N-17 は破っている 0 件。

見た範囲: `git diff 4aa85c3..HEAD`。走っている間に HEAD が 7da4974 → 0c726e5 へ進んだ（c2aa4cb・0c726e5）。その 2 つは HANDOFF・REPORT・GATES.md・overlay の表・STATE だけで、C++・`tools/ui/`・`tools/ue/25_import_cc_ui_parts.py` は 7da4974 から変わっていない。報告の下書きは HEAD（0c726e5）の版で読んだ。
回した物: `xgear_net_audit.py` だけ。`xgear_ui_bleed.py` は打ってよい一覧に無いので回していない = `bleed/` の出力は書かれた字のまま読んだ（再現はしていない）。エンジンのソース（UE_5.7）と `C:\xgear_tools\ui\aud6b`・`audneg` の `ue.log` は読んだ。

道具: 通った。`[NET-AUDIT] CC のファイル 52・口 5・複製の変数 77` / 21 行とも線の内（n2_gm_reads 0・n12_rpc_unregistered 0・n12_rep_unregistered 0・n10_team_only_leak 0・n14_move_local_branch 0・n3_move_cvar_reads 63 ≤ 63）。🔴 の行は無い。台帳 `data/cc_net_registry.json` の差分は 0。

## 破っている

- U-1 ③  `C:\xgear_tools\ui\audneg\au_*.png`（陰性対照の枚）  枚の名前が陽性のラン（aud6b）と同じ `au_all_m_040.png` などで、NEG が付いていない（置き場の名前 `audneg` と出力 `screen_NEG_auditbad.txt` だけ）→ 点検表の U-1 は「枚は NEG と名付く」。置き場から出すと見え 6 の枚と見分けられない → 直し方 = 置き場を `NEG_auditbad` に変えるか、`xgear.CCHudAuditBad != 0` の間は撮る口 7 の枚の頭に `NEG_` を付ける（`XGearCCGameMode.cpp:789-797` の表の Pre）。

## 守っている（新しく足された物だけ）

- N-1  撮る口 7 / 8（表 T7・T8）  `XGearCCGameMode.cpp:784-834`。サーバーだけのクラス。書くのは時間の倍率と手元の cvar だけ（HP・得点・制圧・再使用は書かない）。
- N-2  HUD の新しい手（`RectLog`・`LBlur`・`LBlurIn`・`LPart`・`LPart5`・`PartHidden`・`GlassIn`・`HasPart5` = `XGearCCHUDLook.cpp:209-262`、`LookEndPlateAt` = `:2179`）・ウィジェットの板の種類 7 / 8（`XGearCCHudWidget.cpp:163`・`:190`）・`GlassMatReady`（`:79`）  GameMode の読み 0。向きは GameMode → HUD の静的な口だけ（`XGearCCGameMode.cpp:1902` → `XGearCCHUDLook.cpp:2196` `RequestAreaLog`）。
- N-5  新しい「時間で動く物」0。HUD の脈は前からの `Rt = GetWorld()->GetTimeSeconds()`（`XGearCCHUDLook.cpp:1497`・`:2210`・`:2338`）= 撮る口が止めた間は止まる。
- N-10  見え 6 の描く所が読む値は前と同じ欄だけ: 得点・時計・拠点の持ち主・コアの進み（GameState の全員向け）/ 自分の HP・ブースト・奥の手（`Me->NetSkill.Ult`）/ 味方の `AllyHP`・`bDead`・`RoleIdx`・`NameTag`。敵の再使用・EN・奥の手・分身・着地の予定の読みは足されていない。`xgear.CCHudTabMode 2` が出すのは自分の HP。`[CC-HUD-RECT]`（`XGearCCHUDLook.cpp:487-495`）は板の箱だけ。
- N-11・N-12  新しい口 0・複製の変数 0。足した `UPROPERTY` は `Transient` の `GlassMat`・`GlassMids`（`XGearCCHudWidget.h`）だけ。
- N-13  形 A（サーバー + クライアント・往復 100 ms = `tools/look/beta/board/GATES.md:12`）の行が報告 §6 に在る（forma glass2 3 / 3）。ただし 3 行はサーバーの側の行で、クライアントの HUD が見え 6 で描けた行（クライアントのログの「ガラスの板 在る」）は報告に無い。
- N-14  差分に `IsLocallyControlled`・`GetNetMode()` の新しい枝 0。
- N-15  C++ の 8 ファイルは全部 `XGearCC*`。`XGearShell`・`XGearLook*` の差分 0。材 `M_CC_UI_Glass`（新）と `M_CC_UI_Skill`（skill-v5）は `/Game/XGear/UI/CC` の下だけ。生成物 `XGearCCHudPartsGen.h` は定数だけ。
- 既定の変更  `xgear.CCHudLook` 5 → 6（`XGearCCCfg.cpp:22`）・`xgear.CCShotLookA / B` 4 / 5 → 5 / 6（`XGearCCGameMode.cpp:96-99`）= 描きとリグだけ。同じ種 50 / 50 × 2 本（報告 §6）が規則の不変の証拠。
- cvar 6 つ（`XGearCCHUDLook.cpp:53-68`）  GlassIn・PctOut・TabMode・SkillGlow = Cheat なし = ファイルの中の静的な変数で、読むのは描く所と撮る口 8 の表だけ → 試合の結果・敵に見える物に効かない。PartHide・AuditBad = `ECVF_Cheat`。付き方は妥当。
- N-3・N-4・N-6〜N-9・N-16・N-17  差分が触れていない（運動・bot・弾・スキルの規則の差分 0）。
- U-1  3 つとも出力に在る: ① 見え 6 = 11 群とも居座る はみ出し 0 画素（`screen_look6.txt`）② 証人 = 11 群とも内の画素 13,824〜373,283 ③ 陰性対照 = U88 だけ ❌ 1,917 画素・ほか 10 群 0（`screen_NEG_auditbad.txt`）。部品の段 = 11 部品 ✅・陰性対照 3 種とも名指し・巻き込み 0。直す前（見え 5）= U51 ❌ 1,516 画素。

## 問い 2: 撮る口は普通の試合・出荷の版で動くか

- 既定では通らない。`ShotStep` が 1 になるのは `XGearCCGameMode.cpp:964` だけ（`GXGearCCShotPair != 0` かつ枚の名前が出たとき）。外の条件 `:749` は `CCShotEvery > 0 || ShotStep > 0`。既定は両方 0 → `SetGlobalTimeDilation`（`:812`）に届かない。
- 要る cvar = `xgear.CCShotPair` 7 / 8（Cheat・`:94`）+ `xgear.CCShotEvery > 0`（Cheat でない・`:90`）。`CCShotEvery` だけなら定期の枚だけで、時間は止まらない。
- 置けるのは GameMode が在る機械（サーバー・親・1 台）のコンソールだけ。クライアントの cvar では動かない。新しい口が無いので、クライアントからサーバーの cvar は置けない。
- 出荷の版（エンジンのソースの読み・走らせた証拠ではない）: `Build.h:440` で Shipping は `DISABLE_CHEAT_CVARS` / コンソールの入力は `IConsoleManager.h:446-453` と `ConsoleManager.cpp:2968-2977` で退ける / ini は `ConfigUtilities.cpp:336`（`bAllowCheating` が偽）で退ける・ConsoleVariables.ini の [Startup] は `ConfigCacheIni.cpp:6635` で Shipping から外れる。上書きの語（`ALLOW_CONSOLE_IN_SHIPPING`・`bUseConsoleInShipping`・`ALLOW_CHEAT_CVARS`）は `C:\UE\XGear5` の `*.cs`・`*.ini` と `tools/` に 0 件。
- 専用サーバー: `:784` の枝に NetMode の守りが無い。開発の版の専用サーバーで運用者が 2 つ置けば、全クライアントの時間が 80 ティック以上止まる。口 4 / 5 / 6（`:764`・`:844`）と同じ形 = 決まりの破りではない。固くするなら `#if !UE_BUILD_SHIPPING`（前例 `:1525`）+ 専用サーバーでは入らない。
- リグの弱い所（開発の版だけ）:
  - 途中で `CCShotPair` を 7 / 8 から変えると `:901` の枝へ落ち、時間が 0.0001 のまま・cvar が戻らない。
  - 途中で GameMode が作り直されると、静的な `GPrevCv7` の戻しが走らず `CCHudPartHide`・`CCHud` が残る。
  - 戻しを `ECVF_SetByConsole` で置くので、その cvar の優先度が上がったまま残る。

## 問い 3: 測る道具（`tools/ui/xgear_ui_bleed_screen.py`）の穴

1. 状態で出る はみ出しを落とす（`:160-162` の「半分以上の瞬間」）。直す前の U51 の外の差は 6 瞬間のうち 3 つにしか出ていない（m_040 1,573・s_1_start 3,465・s_2_endgame 1,678 = 計 6,716。残り 3 瞬間は 0）。要る数はちょうど 3 = Ric の例は下限ぎりぎりで落ちた。2 瞬間なら通っていた。
2. 帯（芯 + 3 + 24 画素）より遠い差は判定に入らない（`:134-135`）。「帯より遠い差」は隣の板の内と本当に遠い所を足した数なので、打たれた数では白とも黒とも言えない。
3. `& ~union`（`:119`・`:134`）は、隣の部品の形に乗った はみ出しを数えない。隙間は U51 と U88 が 3.6 px（841.5 → 845.1）・U83 と U84 が 1.8 px（95.4 → 97.2）で、両方を 3 画素広げると全部 union の内。窓（WIN85・WIN86・TAB86）と GROOVE・DISC89 は板の内に在る。
4. 床は判定の物差しになっていない。床 = au_c と au_c2（隣どうし・列の最後）、測る差 = au_all（4 番目）と au_h<k>（最大 11 項目後）と au_all2（12 項目後）。間隔が違うので、落ち着く途中の揺れは床に出ず外の差に出る。
5. 証人は瞬間をまたいだ合計（`:162` の `ins > 0`）。しきい 10 / 255・解像度 1600 × 900・役 0 の 1 通りだけ。
6. 決めた形はテクスチャの芯から作る（`:85-87`）= 絵そのものが形を決める。ぼかしの行は画面の段で読み飛ばす（`:74`）= 記録した箱が芯の内かを実寸で確かめていない。部品の段の大きさは U72 0.46 W・U73 0.40 W（`xgear_ui_bleed.py:102`）で、ゲームは 0.42 / 0.36（`XGearCCHUDLook.cpp:810`）と 0.34 / 0.29（`XGearCCHUD.cpp:1054`）= 「変えたら両方」が合っていない。
7. 陰性対照は大きく不透明で動かない はみ出しだけ（1.6 倍・最大の差 199）。しきいの近く・状態で出る物・遠い物への感度は示されていない。手元の枚で足せる対照 = 見え 6 + `xgear.CCHudSkillGlow 1`（`screen_look6.txt` の 6,124 画素）を `--expect-bad U51` で。
8. 群の札「U72/U73」は 2 つを 1 つに数える。
9. `xgear_ui_prep.py` の GLASS の表は `sha=""` が全部 = 「原本が測った時と違う」の 🔴（`art_moved`）は 1 度も出ない空振り。ヘッダの書き直しの 🔴 は出る。

## 判断できない

- U-1 (a)  リザルトの題の U72 / U73（`XGearCCHUD.cpp:1054`・幅 0.34 / 0.29 W）  測った瞬間に入っていない（撮る口 7 は試合の中だけ）。見え 6 のランが測ったのは U73 だけで、U72 は陰性対照のランだけ（両方の `ue.log` の `[CC-HUD-RECT]` で確かめた）。要る物 = 勝ちの試合の見え 6 のラン + リザルトの画面を入れた瞬間の出力。
- U-1 (b)  どの群にも入っていない描く物（隠すビットが無い）: 制圧の棒と争奪の線・真ん中の白い線（`XGearCCHUDLook.cpp:2295` の先 = 溝の上下へ 1〜2.7 px 出る作り）/ 奥の手の弧（`:1721-1722`・半径を変えた）/ 味方の行の倒れた印 U65（`:2029`）/ 板に合わせて置き直した字。要る物 = それぞれの群のビットと出力、または「測らない」と決めた理由。
- U-1 (c)  窓の中の印（群 10）  板の内は union で除かれるので、印が窓から出て板の上に乗る形は数えられない。出た 0 画素は板の外だけの数。要る物 = この群だけ union を外した出力（決めた形 = 窓の箱）。
- U-1 (d)  s_1_start の外の差  見え 6 で U88 612（最大の差 48）・U51 170・U86 140・U89 79・U87 66 画素、同じ帯の床は 6 瞬間の合計で 29・9・2・0・2。1 瞬間だけなので判定から落ちている。陰性対照のランでも同じ瞬間に出ている（U86 630・U87 138・U51 134）。STATE [B7-10] は「世界の揺れ」と書くが、名指した出力は無い。要る物 = s_1_start の赤く塗った拡大図か、瞬間ごとの帯の床（同じ間隔で測った物）。
- U-1 (e)  Ric が選ぶ値での出力が無い  測ったのは中の不透明度 0.40 だけ。CC の推しは 0.55。`CCHudPctOut 0`・`CCHudTabMode 1 / 2` も未測定。要る物 = 決まった値での撮る口 7 の 1 本。
- U-1 (f)  スキルの枠の縁の色  材の `col = lerp(gc, col, smoothstep(0.0, 0.25, a))`（`tools/ue/25_import_cc_ui_parts.py:101`）は `GlowCol.a = 0` でも、枠の外の縁の不透明度 0.25 より薄い画素の色を白っぽい `GlowCol.rgb` に替える。場所は芯 + 3 画素の内 = 道具は数えない。外の光そのものは `:100` で Ready・Flash・Ult とも `GlowCol.a` に掛かって 0。読みだけで、画素では確かめていない。要る物 = au_g0 の枠の縁の拡大。
- 出荷の版  `-ExecCmds` が `ProcessUserConsoleInput` を通る事は読んでいない。出荷のゲートはコンパイルだけ。要る物 = Shipping の版で `xgear.CCShotPair 7` を打って退けられたログ（`XGearPlatform.cpp:360` の Cheat の証人の行でもよい）。

## 問い 4: 報告の下書き（HEAD 0c726e5）と出力の食い違い

- 合っている物（数え直した）: §3 の表の 3 行・部品の段・§4 の箱（`rects_flow_3_match_look6.txt`）・§5 の重さ（+0.47 / −0.06・GPU +0.54 / −0.12）・455 × 6.9 と 326 × 11.7。
- 床「11〜1,205 画素」: 陰性対照の出力には 1,800・1,802 が在る。3 本の幅は 11〜1,802。
- 「6,716 画素のうち 6,401 画素（95%）」: 2 つは別の枚の組の差で、包含は測っていない。「同じ帯で数えた 2 つの数の比」が正しい。
- §3 は「0 画素 × 11 群」だけで、外の差の合計（最大 612・最大の差 48）と帯より遠い差（1,035〜26,945。全画面の床は 6 瞬間の合計で 1,802）を書いていない。
- §6 の盤面 B「最低 90 fps」の証拠 `data/gate_runs_cck.txt` が未コミット（HEAD の版は前の 89.0 fps）。同じ種 2 本目の `tools/look/cc_final/s5/b_det_glass2b*.jsonl` も未追跡。
- §6「監査役 = 下の 7」だが、7 は「ビルドとコミット」。
- 出力が `bleed/` に無い数: ぼかしの数 8〜10 / 10〜12・テクスチャ 38 → 51 枚・5.47 MB・§2 の切った割合の表（新しい PNG 13 枚は差分と合う。ほかは STATE に同じ数が在るだけ）。
- docs/92 §8.7 と RUNBOOK AU6 の「右の端 −15 px」: コードの式で計算すると 412.8 → 399.2 = −13.6 px（読みからの計算）。
- `XGearCCCfg.cpp:24` の `xgear.CCHudLook` の説明が「5 = 既定」のままで 6 が無い。

## 台帳に足す行

なし（新しい口・複製の変数 0）。

## 見ていない物

`tools/ui/xgear_ui_accept.py`・`tools/look/beta/ui/glass_crops.py`・`retired_search.py`・`overlay_ref.py`・`parts.json` の中身・`assets/preview/CC/P7_*` の画・出荷の版に `/Game/XGear/UI/CC` が入るか。

---

## CC の対応（2026-11-25・UE を回さない物だけ）

- 破っている 1（NEG の名前）→ 直した: リグ `run_glass.sh` が、`xgear.CCHudAuditBad` の入ったランの枚の頭に `NEG_` を付ける・道具は `NEG_au_*` も読む。前のランの枚も付け替え、置き場を `C:/xgear_tools/ui/NEG_auditbad/` に。読み直し = U88 だけ ❌（1,922 画素）。
- 穴 1（半分以上）→ 「2 瞬間以上」に。穴 6 の後半（U72・U73 の大きさ）→ ゲームと同じ 0.42 / 0.36 W。穴 9（sha が空）→ 測った絵のハッシュを入れた。判断できない (c)（窓の中の印）→ この群は板の内も数える。直した後の出力 = `tools/look/beta/ui/bleed/`（見え 6 = 0 画素 × 11 群・直す前 = U51 ❌ 1,615・NEG = U88 だけ）。
- 判断できない (d)（試合開始の瞬間の外の差）→ 拡大図で名指し = 世界の床の境の線（`bleed/s_1_start_outside_is_world_edge.jpg`）。(f)（スキルの枠の縁の色）→ 拡大図で白い縁は見えない（`bleed/skill_frame_edge_look6_glow0_vs_look5_glow1.jpg`）。🔴 画で見ただけで、縁の画素の数は出していない。
- N-13 の注（クライアントの HUD）→ 形 A のクライアントのログに「ガラスの板 在る」「見え 6」の行が在る。
- まだ = (a) リザルトの題・(b) 群に入っていない描く物・(e) Ric が選ぶ値での 1 本・穴 2（帯より遠い光）・穴 4（床の間隔）・穴 7（弱い陰性対照）・出荷の版のリグ・C++ の説明の字とリグの弱い所 3 つ（次のビルド）。報告の 7 節に同じ物を書いた。
- 報告の数の直し: 床 11〜1,802・「95%」の言い方・外の差の合計と帯より遠い差・右の端 約 −14 px・証拠のファイルをコミット。
