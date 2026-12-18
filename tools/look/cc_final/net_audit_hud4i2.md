# 網の監査 HUD4i の記録（2 回目 = 破-1 の直しの読み直し）

> 監査役 = 記憶の無い新しい役（xgear-net-auditor・モデル Fable）。2026-12-18。「CC の扱い」より上は監査役の返りをそのまま保存した物。前の回 = `net_audit_hud4i.md`。

# 網の監査 HUD4i 2 回目（破-1 の直しの読み直し・読むだけ）

## 結論

**判断できない物がある（破っている 0 件・判断できない 4 件 = 前の回の持ち越しだけ・新規 0）。**

- 前の回の 破-1 は閉じた（問い a）。
- 問い b は「前の回の指摘は直った。ただし新しい文に、破に数えないずれが 2 つ残る」。
- 問い c・d は守っている。
- 「通す」と書かない理由は 1 つ。この版（build_i5）のゲート一式がまだ無い。build_i4 の証拠（net_k4 ほか）は build_i5 の証拠ではない。

範囲: `git diff 3a207744..HEAD -- tools/ue/cpp_src/XGear docs/86_CC_Network_Design.md` = 4 ファイル・各 1 行（置き換え）。作業ツリーの `tools/ue/cpp_src`・`data`・`docs` に未コミットの差分は無い。ファイルは 1 つも変えていない。UE・ビルド・ゲートは走らせていない。

道具: 通った（`[NET-AUDIT] 全部の行が線の内`・CC のファイル 83・口 5・複製の変数 83）。道具は許可表・Cheat の印・HUD の文を見ないので、下は目で読んだ。

略: Pb = XGearCCProbe.cpp / HL = XGearCCHUDLook.cpp / HW = XGearCCHudWidget.cpp / GM = XGearCCGameMode.cpp。行番号は HEAD。

## 破っている

無し。

## 問い a（破-1 は閉じたか）= 閉じた

許可表 `GAllow`（Pb:51-93）の 40 行の宣言を、今回は全部自分で読んだ（前の回は 37 行を pkg1b の読みから引いていた）。

- 40 行 = cvar 38 個 + cvar でない名前 2 個。
  - cvar でない 2 個は計器が直に扱う: `DisableAllScreenMessages`（Pb:181-183・旗を直に下ろす）と `xgear.ProbeLoad`（Pb:187〜）。
- Cheat の印が在る宣言は 6 個:

| 名前 | 宣言 |
|---|---|
| `xgear.Shell` | XGearShell.cpp:33-35 |
| `xgear.CCShotBobT` | GM:112 |
| `xgear.CCShotList` | GM:113 |
| `xgear.CCShotPair` | GM:114-115 |
| `xgear.CCShotBannerAge` | HL:443 |
| `xgear.CCHudMock` | XGearCCCfg.cpp:488 |

- 残りの cvar 32 個は、宣言の終わりまで読んで印なし。
  - XGearCCRules.cpp:27-36（CCMatch・CCMatchSec・CCEndgameSec・CCPreSec）
  - XGearCCBots.cpp:25・87
  - GM:104・134・148・171・174・177・190・361
  - XGearCCCfg.cpp:47・512・580
  - XGearCCFx2.cpp:31-32、XGearCCSkyFlow.cpp:11-13
  - XGearGameMode.cpp:206・214、XGearPawn.cpp:187
  - HL:447・451・636・641・4321・4883・4887・4889・5277・5279
- 3 つの集合が名前で一致する: docs/86:226 の 6 個、Pb:47 の注釈の 6 個、宣言から数えた 6 個。
- docs/86:226 の同じ文の残りも合う。
  - `CCMatch`・`CCMatchSec`・`CCRole`・`CCTeamColor` は印なし。
  - `CCFxSet` は印なし。
  - `CCVfxOldHitGate` は印あり（XGearCCCombatView.cpp:115）で、表に無い。
- 入れない名前 18 個（`tools/net/xgear_probe_allow.py`:32-35）は表に 1 つも無い（目で突き合わせた）。
- 後から印を付け外しする所は見つからなかった。探したのは `SetFlags` / `ClearFlags` と `ECVF_Cheat` が同じ行に在る形だけ（0 件）。
- 古い「5 個」は docs/ に残っていない。残るのは過去の監査の記録と、直しの台本の中の置き換え前の字だけ。

## 問い b（`xgear.CCShotBannerAge` の文）= 前の回の指摘は直った・ずれが 2 つ残る（破に数えない）

直った所:
- 「撮る時だけ」は Pb:69 と HL:443 から消えた。
- 「値が 0 以上の間ずっと効く」は HL:1397 の `>= 0.f` と合う。
- 「知らせと終盤までの時計も出ない」は `bLookBannerOn` を読む 7 か所（HL:1378・1499・2098・2683・2855・3069・3568）と合う。7 か所とも手元の描きを省くだけ。

残るずれ（どちらも手元の描きだけで、網・規則に届かない。前の回と同じ等級）:

1. **「合図が消えず」が成り立つのは、値が 0 より大きく 3 より小さい時だけ**（HL:1405 `Age < 3.f`・HL:1408 の不透明度の式）。
   - 値が 3 以上: 決着を除き、合図は一度も出ない。知らせと時計は出る。文と逆になる。
   - 値がちょうど 0: 不透明度が 0 で合図は見えない。知らせと時計は消える。
   - 前の回の監査は本文で「0〜3 の値では」と限っていたが、直し方の案がその限りを落としていた。CC は案どおりに写した形。
   - 測りで置いた値は 1.0206（前の回の証拠）で、この範囲の内。
2. **対象の広さが文ごとに違う。**
   - コードは区切りの帯の全部に効く。HL:1386-1388 の開始・終盤・延長と、見えの枝の全部（HL:1436-1492）。
   - HL:443 の文「試合開始・終盤・延長の合図」は合う。
   - Pb:69 と docs/86:226 の括弧は「試合開始の合図」だけで、狭い。
   - 値を置いたまま終盤に入ると、終盤の砂時計の合図も消えずに残る。

直すなら文だけで足りる。「0 より大きく 3 未満の間は合図が消えない・3 以上は出ない」と「開始・終盤・延長の合図」。docs/86 は正典なので、直すかは CC に返す。

## 問い c（HW:49 の 1 行）= 守っている

- 変えた行は `#if WITH_EDITOR`（HW:46-56）の内で、通るのは材が読めなかった時（`!M`）だけ。
- 材が読めた時の道（HW:50-55）は 1 字も変わっていない。
- 製品の版では関数の中身が空のままで、`GRadEnsured` は 0 のまま。
- `GRadEnsured` を読み書きする所は HW:29・47・49・50・443 だけ。値で枝を分けるのは HW:47 の `!= 0` の 1 か所で、−1 は 1 と同じく「もう試さない」になる。申告どおり。
- 気づき（記録だけ・開発の版だけ）:
  - HW:443 の記録の行「先に揃えたか %d」に −1 が出うるようになった。
  - 読めずに止めた事を告げる行は無い。1 回目に読めないと、そのプロセスの間は黙って前の作り（初めて描く時に頼む）に戻る。証人は HW:443 の −1 だけ。

## 問い d（型・口・複製・試合の計算）= 触っていない・新しく開いた物は無い

- 4 行の中身は、字の列 2 つ（HL:443 の口の説明・Pb:69 の表の文）、文書 1 句（docs/86:226）、`#if WITH_EDITOR` の内の代入 1 つ（HW:49）。
- `UCLASS`・`USTRUCT`・`UENUM`・`UFUNCTION`・`UPROPERTY`・`DOREPLIFETIME` の増減は 0（差分を数えた）。
- ヘッダ・`data/cc_net_registry.json`・`tools/net` は範囲に差分なし。台帳に足す行は無い。
- 許可表の行の数（40）・名前・所（Where）・印は変わっていない。変わったのは Pb:69 の What の字だけ。新しく開いた口は 0。
- 運動・規則・bot のファイルに差分なし。
- この 4 行は描きを変えないので、U-1 の新しい件は無い。

## 判断できない（前の回の持ち越し 4 件・この 4 行で増えた物は無い）

1. 同じ種の一致: build_i5 の同じ種 8 本（`z3_det_*` と同じである事）がまだ無い。
2. N-13 と残りのゲート: build_i5 の、既定の値での形 A 一式・入口・導線・チーム撃破・盤面 B がまだ無い。
3. U-1: HUD4i の版としての、はみ出しの道具の出力 3 つ（居座るはみ出しの画素の数・証人・陰性対照）が渡されていない。
4. 配る版（旗 0）の exe: `xgear_pkg_check.py --want-probe 0` の行と、計器の引数を渡して何も出ない記録が無い。

## 守っている（この差分の新しい物の全部）

- N-8・N-11・N-12: 口と複製の変数は 0・台帳の差分 0。
- N-10: 配る物は足していない。直した文に敵の値は無い。
- N-1・N-3〜N-7・N-9・N-14・N-16・N-17: 規則・運動・bot・当たりのファイルに差分なし。
- N-2: HUD に GameMode の読みは足していない（道具 0）。
- N-15: C++ の差分は `XGearCC*` の 3 ファイルだけ。
- 物ごと: HL:443 の説明の字 / HW:49 の `GRadEnsured = -1` / Pb:69 の What の字 / docs/86:226 の 1 句。

## 申告

- 打ってよい一覧の外の読むだけの物: Bash の `cd … &&` の前置き、`grep -cE` へのパイプ、`echo`。書き込みは無い。
- 大きい検索の結果を、道具が置いたリポジトリの外の `tool-results` のファイルから Read で読んだ。
- `tools/net/xgear_probe_allow.py` は走らせていない（Read で読んだ）。
- 前の回の証拠のログ（`C:\xgear_tools\hud4i\`）は今回読み直していない。b の「1.0206」は前の回の記録からの引き。

## 見たファイル

- `C:\Users\佐藤　陸\prismfall\prismfall\docs\86_CC_Network_Design.md`（226）
- `C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear\XGearCCProbe.cpp`（1-130・181-208）
- `C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear\XGearCCHudWidget.cpp`（1-70・439-443）
- `C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear\XGearCCHUDLook.cpp`（443・1340-1504 と `bLookBannerOn` の 7 か所）
- 宣言の行: 同じフォルダの XGearShell.cpp・XGearCCGameMode.cpp・XGearCCCfg.cpp・XGearCCRules.cpp・XGearCCBots.cpp・XGearCCFx2.cpp・XGearCCSkyFlow.cpp・XGearCCCombatView.cpp・XGearGameMode.cpp・XGearPawn.cpp
- `C:\Users\佐藤　陸\prismfall\prismfall\tools\net\xgear_probe_allow.py`（24-39）
- `C:\Users\佐藤　陸\prismfall\prismfall\tools\look\cc_final\net_audit_hud4i.md`（全部）

---

## CC の扱い（2026-12-18）

| 指摘 | 扱い |
|---|---|
| 破っている 0 件・破-1 は閉じた | — |
| b のずれ 1「合図が消えず」は 0 より大きく 3 未満の時だけ | docs/86 §8 の 1 句に書いた（0 < 値 < 3 の間は合図が消えない・3 以上は出ない）。C++ の説明の字は変えていない（監査した C++ のままゲートを回す・撮りで置く値は 1.0140〜1.0206）|
| b のずれ 2 対象は開始・終盤・延長の合図の全部 | docs/86 §8 の 1 句を「区切りの帯（開始・終盤・延長）の合図」に直した。許可表の文（試合開始の合図）は次に C++ を触る版で合わせる |
| c の気づき（読めずに止めた事を告げる行が無い）| 記録だけ = そのまま（材は content が作る・無ければ起動の行 `[CC-HUD4] 輪の満ちの材 … 🔴 無い` が出る）|
| 判 1〜4（build_i5 のゲート一式・はみ出しの出力・配る版の exe）| REPORT_hud4i.md §7 |
