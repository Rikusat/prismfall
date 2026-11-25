# 網の監査 — Ric の判定 §5z の反映（2026-11-25・記憶の無い新しい監査役・読むだけ）

範囲 = `git diff c253972..HEAD -- tools/ue/cpp_src/XGear/`（11 ファイル・b_glass10 まで）。以下は監査役の返事をそのまま写した（CC は書き換えていない）。CC の対応は末尾。

---

結論: 判断できない物が 3 件あります。決まりを破っている物は 0 件です。この範囲で変わったのは HUD の見え・撮るリグ・起動の証人だけで、口・複製の変数・運動・規則・bot・弾には触れていません。
道具: 通りました（`py -3 -X utf8 tools/net/xgear_net_audit.py` の 21 行すべてが線の内・口 5・複製の変数 77・運動の cvar 63 / 63 は前のまま・赤の行 0）。
コードの置き場 = C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear\（下のファイル名はすべてここ）。エンジン = C:\Program Files\Epic Games\UE_5.7\Engine\Source\Runtime\

破っている: なし

守っている（差分の新しい物）:
- N-1・N-2 HUD の足し（書体の組 7 と字の種類 3・HudFaceDy・板の中の記録と隠す口・SiteFit・LineUnder・リザルトの点の 3 分け）
  - 読むのは GameState と自機だけです（XGearCCHUD.cpp:935 の GSf = GameState）。
  - 書くのは HUD の中の静的な値だけです（XGearCCHUDLook.cpp:768-781・XGearCCHudWidget.cpp:366-384・403・421）。
  - GameMode を読む所は 0（道具）。
- 引き分けの板と色（XGearCCHUDLook.cpp:854・873・883 / XGearCCHUD.cpp:1067）
  - 複製される Winner（XGearCCGameState.h:57 = −1 / 0 / 1 / 2）で分けています。
  - Phase と Winner は同じ関数で書かれます（XGearCCRules.cpp:206・216）。同じ更新で届くので、帯の字を決める所（XGearCCHUDLook.cpp:847-857）でもサーバーとクライアントが同じ字になります。
- 撮るリグが置く cvar（CCHudPartHide・CCHudSkillGlow・CCHud・CCHudGlassIn・CCHudFontSet・CCKitEV）は見えだけです。
  - 規則・運動・機体・bot のファイルはどれも読みません（grep 0 件。CCKitEV は XGearCCBoardView.cpp:2219 の露出だけ）。
  - 置いた手元だけが変わり、規則の値は食い違いません。
- EndPlay の戻し（撮る口 7〜9）
  - 控えは GameMode の持ち物です（XGearCCGameMode.h:145-152）。戻しは Unset です（XGearCCGameMode.cpp:1936-1954・1956）。
  - UE 5.7 は Set のたびに優先度の履歴を持つので（Core\Private\HAL\ConsoleManager.cpp:1102-1111・1150-1157）、Unset で元の層へ戻ります。
  - 証人 = C:\xgear_tools\ui\g10_endplay\ue.log:9365。予備の置き直しの行は 0（g8_* と g10_* の 9 ラン全部）。
- 出荷の版で閉じるか
  - 新しい口 CCShotMenus（XGearCCGameMode.cpp:102）・CCShotDarkEV（:106）と、広げた CCShotPair（:93）・CCHudPartHide（XGearCCHUDLook.cpp:65）・CCHudAuditBad（:69）・CCHudSeqVar（XGearCCHUD.cpp:62）は全部 ECVF_Cheat です。
  - 測り: C:\xgear_tools\pkg\ship_wit\console.txt（Shipping でこの 6 口とも unchanged・対照 2 / 2 は CHANGED）と late.txt（-ExecCmds の 5 口は 0 / 5）。
  - ini の道もエンジンが cheat を退けます（Core\Private\Misc\ConfigUtilities.cpp:336・ConfigCacheIni.cpp:6635）。
  - cheat でない新しい口 3 つ（CCHudFaceDy = XGearCCCfg.cpp:409・CCHudSiteFit = XGearCCHUDLook.cpp:73・CCHudLineUnder = XGearCCHudWidget.cpp:18）は、見えを戻すための CFG です（試しの口ではない）。
- N-13: 形 A（往復 100 ms・揺れ 10・欠け 0%・150 秒）が b_glass10 で 3 / 3（C:\xgear_tools\board\gate_forma_glass10.txt:25・29、REPORT_beta_v7.md:77）。
- N-8・N-10〜N-12: 口と複製の変数の足しは 0 です（差分に UPROPERTY・UFUNCTION・DOREPLIFETIME の行が無い。GameMode.h の新しい欄は複製しない）。
- N-3〜N-7・N-9・N-14・N-16・N-17: 該当する物が差分に無い（運動・規則・bot・弾のファイルの変更 0。GameMode の変更は撮るリグの枝と TickFlow の撮る口の頭だけ）。
- U-1（引き分け以外）: C:\xgear_tools\ui\g8_match\bleed.txt で 13 群とも居座る はみ出し 0・遠い光 0・証人 > 0（例 U81 内 104035）。陰性対照の C:\xgear_tools\ui\g8_neg\bleed.txt は NEG で U88 近い・U81 遠い・字・中身を名指しで落とし、巻き込み 0。

判断できない:
1. U-1 引き分けの帯（試合の中・リザルト）
   - 最後の版で測っていません。C:\xgear_tools\ui\g10_draw_m は撮る口 8 の v_* だけで bleed.txt が無く、リザルトの引き分けは「撮っていない」と書いてあります（REPORT_beta_v7.md:58）。
   - 帯の板 LGlass（XGearCCHUDLook.cpp:336-344）は隠すビットを持たず、13 群のどれにも入りません。
   - 要る物 = b_glass10 で引き分けに終わる試合を撮る口 9 で撮った bleed の出力（証人つき）と、LGlass の板の群。
2. N-15
   - 共通のファイル 2 つ（XGearPlatform.cpp:366-429・XGear5.cpp:15）を変えたのに、PRISMFALL のゲートの前後がありません。
   - tools\look\beta\board\GATES.md:3 は Ric の指示 8 で pf を止めており、docs/86:270 の N-15 と食い違います。
   - コードを読んだ限り、引数が無ければすぐ return します（XGearPlatform.cpp:375）。
   - 要る物 = Ric の決め、または pf のゲート 1 本（約 1.1 分）。
3. 撮るリグを形 A で使ったとき
   - 時間の止め（XGearCCGameMode.cpp:772・827・852）は AWorldSettings::TimeDilation を書きます。これは複製される値なので（Engine\Classes\GameFramework\WorldSettings.h:706）、クライアントへは遅れて届きます。
   - リグには網の形の確かめがありません（:757・:1662）。forma も xgear_net_run.py もこの口を使わないので、予測の戻しへの効きは未測定です。出荷では閉じるので、遊ぶ人には起きません。
   - 要る物 = 形 A で CCShotPair 7 を入れた 1 本の戻しの数、またはリグを NM_Standalone に限る 1 行。

注意（決まりの外・事実だけ）:
- 撮る口 1〜6 は、控えと EndPlay の戻しの外です（XGearCCGameMode.cpp:762-938 = 静的な控え・Console で置き戻す）。EndPlay の行（:1963）は 1〜6 の途中でも「戻した」と書きます（戻す数は 0）。
- -XGearCvarWitnessLate= と前からの -XGearCvarWitness= は出荷の版でも動きます（C:\xgear_tools\pkg\ship_wit.txt = config=Shipping）。引数のパスへ上書きして終わります（XGearPlatform.cpp:423・361）。残すなら、書く先を Saved の下に限る案があります。
- 範囲の外: xgear.CCShotEvery（XGearCCGameMode.cpp:90）は cheat でない試しの口です（証人の対照としてわざと）。書くのは Saved\Screenshots の枚だけです（:1972）。
- gate_forma_glass10.txt:2-22 に、出力を読む糸の UnicodeDecodeError が 2 つあります。何の出力が消えたかは判断できません。結果の 3 行は server.log から読んでいます。

台帳に足す行: 無し（口も複製の変数も足していない）。

---

## CC の対応（2026-11-25）

1. 判断できない 1（引き分けの帯を最後の版で監査していない）→ 引き分けを撮る口 9 で撮って監査した: 試合の中の帯（`C:/xgear_tools/ui/g11_draw_m`・3 瞬間）❌ 0・字の群の証人 39,043 画素 / リザルト（`g11_flow_d`）❌ 0（1 回目は背景の世界のちらつきで中身 6 画素 = ほかの群を隠した枚でも 16〜23 違った → 1 枚だけの画面は、その群を描いている全部の枚も不安定の参照にした）。🔴 LGlass の板そのもの（Slate のガラス・引き分けの帯・メニューの板・撃破の列 ほか）は今も群に入っていない（隠すビットが無い）= 監査の外（未測定）。板の中の字と中身は群 11・12 で測っている。
2. 判断できない 2（N-15）→ Ric の指示 8（pf を止めた）に従い回していない。変えた共通のファイルは証人 2 つ（引数が無ければすぐ戻る = XGearPlatform.cpp の頭）。Ric の決めを待つ（報告の「Ric が決めること」）。
3. 判断できない 3（撮るリグを網の形で使ったとき）→ 撮る口 1〜9 を 1 人の時（NM_Standalone）に限った（b_glass11 = 前回の約束「専用サーバーでは入らない守り」も兼ねる）。網の形では普通の枚だけ撮る。証人 = 専用サーバーに撮る口 9 を入れた 1 本（`C:/xgear_tools/board/net_rig_guard/server.log`）で「撮る口 9 は 1 人の時（NM_Standalone）だけ = 網の形（1）では普通の枚だけ撮る」が 1 行・撮る口の並び（撮る口 9: 〜 枚）0 回。
- 注意 1（EndPlay の字）→ 撮る口 1〜6 は「1〜6 は前の作り（控えは静的）= EndPlay では戻していない」と書くように直した（b_glass11）。
- 注意 2（証人が出荷の版で引数のパスへ書く）→ 直していない。出荷の前に決める（報告の「Ric が決めること」）。
- 注意 4（形 A の出力を読む糸の UnicodeDecodeError）→ 直していない（結果の 3 行は server.log から読む = 合否に効かない）。
- b_glass11 のゲート: 出荷 ✅・導線 43 / 43・形 A 3 / 3・同じ種 50 / 50 × 2・盤面 B 12 / 12（最低 90 fps）・網の線 ✅。
