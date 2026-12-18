# 網の監査 PKG1d の記録（pkg1c 破-1 の直しの読み直し）

> 監査役 = 記憶の無い新しい役（xgear-net-auditor・モデル Fable）。2026-12-18。「CC の扱い」より上は監査役の返りをそのまま保存した物。前の回 = `net_audit_pkg1c.md`。

# 網の監査 PKG1d（pkg1c 破-1 の直しの読み直し / 読むだけ）

範囲: `git diff dbb917ec..HEAD -- tools/ue/cpp_src/XGear docs/86_CC_Network_Design.md`（`XGearCCCombatView.cpp` の 4 か所 + docs/86 §8 の 1 句。HEAD = a9974845・作業ツリーは HEAD と同じ = この範囲に未コミットの差分なし）。
UE・ビルド・ゲートは走らせていない。ファイルは 1 つも変えていない。
略: CV = XGearCCCombatView.cpp / Vfx = XGearCCVfx.cpp / Pw = XGearCCPawn.cpp。行番号は HEAD。

申告:
- 打ってよい一覧の外の読むだけの命令を打った（`sed -n`・`grep -c`・`head`・`tail` へのパイプ・`git show HEAD:<ファイル>`）。書き込みは無い。
- `C:\xgear_tools\pkg1\rg6_oldhit_gate0\ue.log`・`rg6_oldhit_gate1b\ue.log` を Grep で読んだ。
- 範囲の外で読んだのは、問いに要る所だけ（`AddHitFlash` の中身・`HitFlashGate`・`IsLookGone` の定義・透明の見えを当てる所・撃破の隠し・`tools/net/xgear_probe_allow.py` の差分 3 行）。

## 結論

**破っている 0 件。判断できない物がある（3 件）。**

- 前の回の 破-1（白い写しの透明の門）は、コードの読みでは閉じた。門の式は新しい道と同じ。
- 出るべき白い写し（見えている敵・味方・自分が透明の時の自分の画面）が消える道は見つからなかった。
- 足した数と記録の行は、試合の計算・複製へ届かない（読み）。添え字は枝の条件と合う。
- docs/86 §8 の直した 1 句はコードと合う。
- 型・口（RPC）・複製の変数の増減は 0。台帳に足す行は無い。
- 「通す」と書けない理由 = 遅れ 100 ms の形 A と同じ種の一致の証拠が、渡された物に無い（下の 判 1・判 2）。

道具: 通った（`[NET-AUDIT] 全部の行が線の内`・CC のファイル 83・口 5・複製の変数 83）。道具は見えの門を見ないので、問い a は目で読んだ。

## 問い a（破-1 は閉じたか）= 守っている（読み）

閉じた根拠:
- `AddHitFlash` を呼ぶ所は CV:323 と CV:325 の 2 つだけ（リポジトリの C++ の grep）。どちらも CV:318 の同じ枝の中。
- CV:321 で `P->IsLookGone()` なら、`xgear.CCVfxOldHitGate` が 0 でない限り呼ばない（CV:323）。既定は 1（CV:114）・Cheat の印（CV:115）。
- つまり既定では、透明の機体の白い写しは呼ぶ側で止まる。`AddHitFlash` の中の見通しの門（CV:1568）は前のまま残る。

出るべき写しが消えないか（`IsLookGone` = `IsHidden() || CloakLookSeen == 1`・XGearCCPawn.h:185）:

| 場合 | `CloakLookSeen` | 白い写し | 新しい道の `bShow`（CV:340）|
|---|---|---|---|
| 見えている敵・味方（透明でない）| 0 か −1 | 呼ぶ（前と同じ）| 同じ式 |
| 味方が透明 | 2（Pw:1278）| 呼ぶ | 同じ |
| 自分が透明の時の自分の画面 | 2（自分のチーム = 手元のチーム）| 呼ぶ | 同じ |
| スコープの自機 | 3（Pw:1279）| 呼ぶ | 同じ |
| 敵が透明 | 1 | 止める | 同じ |
| 敵が透明 + スキャンの印つき | 1 | 止める | 同じ（docs/86:189「敵の手元は機体を描かない」に合う）|

- `IsHidden()` の側: 機体のアクタの隠しを書くのは撃破だけ（Pw:2208）。倒れた機体は CV:318 の `!P->bDead` で先に外れ、当たりも切れている（Pw:2209）。
- 透明でない機体の道（CV:325）は前の 1 行と同じ呼び方。条件の式（CV:318）は 1 字も変わっていない。

## 問い b（数と記録の行）= 守っている（読み）

届く先:
- 足した静的な数 `GCCOldHitWhy[3]`・`GCCOldFlashGoneShown`・`GCCOldFlashGoneHeld`・`GCCOldHitLogT`（CV:117-119）を読むのは CV:406 の記録の行だけ。
- CombatView は複製しないアクタで、規則・運動・bot・乱数は読まない。
- 透明の機体で `AddHitFlash` を呼ばなくなって変わる物は、手元の見えの物だけ（機体ごとの間引きの表 CV:1563・写しの部品の置き場 CV:1570・`HitFlashGate` の線引きと計器の数 Vfx:470-474）。
- 白い写しの枝（CV:318）は `XGearCCVfx::On(W)` が真の時だけ入る = 描かないランでは足した 2 つの数は動かない。前の道の枝（CV:396-408）で足したのは、数 1 つと記録の行の文と時刻の比べだけ。

添え字 `P->bDead ? 0 : (P->IsLookGone() ? 1 : 2)`（CV:401）:
- 枝に入る条件 = `!bIn` = `bDead || IsLookGone || !HitFlashGate`（CV:399）。
- 0 = 倒れた / 1 = 倒れていなくて `IsLookGone` / 2 = 残り = 見通しの門だけで落ちた。条件と合う。添え字は 0〜2 で、配列は 3 個。
- 記録の行の `%d` は 10 個・引数も 10 個・並びも合う（CV:406）。
- 渡されたログで内訳の和が「門の外」に合う: 口 0 = 0 + 5 + 251 = 256（ue.log:7274）/ 既定 = 0 + 9 + 290 = 299（ue.log:8397）。
- 「透明」の数と「白い写し」の数が 2 本とも一致する（5 = 5・9 = 9）。別の所で数えた 2 つの数が合う = 読みと合う。

時刻の比べ（CV:402-405）:
- double にそろえた。同じフレームに何行も出る件は、2 本のログの最後の 5〜6 行が約 5 秒おきに 1 行ずつで、出ていない（gate0 の ue.log:6454-7274・gate1b の 7691-8397）。

## 問い c（docs/86 §8 の 1 句）= 合っている

| 文 | コード | 合うか |
|---|---|---|
| 当たりの絵と火花に透明の門と見通しの門 | CV:399-401・409-413（`Vfx::Hit` と `Flashes` の両方）| 合う |
| 当たった機体の白い写しに透明の門を足した | CV:321-325 | 合う |
| 戻す口 `xgear.CCVfxOldHitGate` = Cheat の印 | CV:115 `ECVF_Cheat` | 合う |
| 前の道のほかの枝は全部は読めていない | pkg1c の「読んでいない所」の一覧 | 合う（今回も読んでいない）|

## 問い d = 増減 0

- `UCLASS`・`USTRUCT`・`UENUM`・`UFUNCTION`・`UPROPERTY`・`DOREPLIFETIME` の増減: 0（差分の grep）。
- 口（RPC）・複製の変数: 0。`data/cc_net_registry.json` はこの範囲で差分 0。
- 足した物は静的な数だけ（int32 の配列 1・int32 2 個・float 1 個を double に）。cvar の増減も 0。

## 破っている

無し。

## 判断できない

1. **N-13（遅れ 100 ms の形 A）**: 渡された証拠は 1 人の世界の 2 本だけ。要る物 = HEAD のビルドの形 A のゲートの行か `net_run.txt`。離れたクライアントに `xgear.CCFxSet 0` を置いた 1 本が在れば、門が離れた側で働く証人になる。
2. **同じ種の一致**: 読みでは規則・複製へ届かないが、走らせた証拠は渡されていない。要る物 = HEAD のビルドで同じ種の 8 本が `z3_det_*` と同じである事（比べる道具が `[CC-VFX-OLDHIT]` の行を拾わない事も）。
3. **直す前の再現が「描いた」まで届いているか**: 口 0 の「透明の機体に出した 5」は、`AddHitFlash` を呼んだ数（CV:323）。呼んだ後に、機体ごとの 0.12 秒の間引き・材の有無・見通しの門（CV:1561-1568）で戻る回が在る。実際に写しが描かれた数は 0〜5 のどこか分からない。
   - 要る物 = `AddHitFlash` の中で、`G->SetVisibility(true)`（CV:1576）まで届いた回のうち `Victim->IsLookGone()` の数（前の回が頼んだ数え方）。または枚。
   - 既定の側の「出した 0」は、呼ぶ所が 2 つだけなので構造で確か。直しの効きは読みで言える。言えないのは「直す前に本当に漏れていたか」の量だけ。

## 守っている（差分の新しい物の全部）

- **N-10 の目**: 白い写しの透明の門（CV:321-325）。読むのは `IsLookGone`（手元の見えの状態）だけ。分身の真偽は読まない。
- **N-1・N-7・N-8・N-9**: 規則の値・当たり・ダメージに触れていない。`LocalHits`（CV:313）と `bGone`（CV:415）は変わらない。
- **N-2・N-3・N-4・N-5・N-6・N-17**: GameMode の読み・運動・bot のファイルに差分なし（道具も 0）。
- **N-11・N-12**: 配る物 0・台帳の差分 0。
- **N-14**: 足した枝は手元の見えを分けるだけ。親だけの近道は足していない。
- **N-15**: PRISMFALL のクラス・共通の部品に差分なし。
- 新しい物ごと:
  - `GCCOldHitWhy[3]`（CV:117・401）
  - `GCCOldFlashGoneShown`・`GCCOldFlashGoneHeld`（CV:118・323）
  - `GCCOldHitLogT` の double と比べの式（CV:119・402-405）
  - `[CC-VFX-OLDHIT]` の行の文（CV:406）
  - 注釈 2 行（CV:112-113・320）
  - docs/86:226 の 1 句

## 気づき（決まりの外・どれも結論を変えない）

1. 記録の行の「透明の機体に出した」は「呼んだ」の意味（判 3）。行の字が実際より強い。
2. 「透明」の数（添え字 1）は `IsLookGone` 全体。アクタの隠しで倒れていない機体が在れば、それも入る（撮影の隠し XGearCCFilm.cpp:371 が機体を含むかは読んでいない）。
3. 「倒れた 0」は証人にならない。倒れた機体は当たりが切れる（Pw:2209）ので、添え字 0 にはまず入らない。
4. cvar の説明文（CV:115）は「機体への当たりの効果に、透明の門と見通しの門」のまま。白い写しもこの口で戻る事が書かれていない。
5. `[CC-VFX-LOS] 当たった機体の白い光` の数は CV:399 と CV:1568 の両方から足される。透明の機体では CV:1568 の分が減った。この行では白い写しだけを分けられない。
6. `CloakLookSeen` は機体の側で毎フレーム当て直す値（Pw:1278-1283）。透明に入ったフレームの順しだいで、1 フレーム前の値で門を引く回が在りうる。新しい道の `bShow` も同じ読み方。
7. 証拠の 2 本は別のランで、数は最後に記録された行の物。透明の当たりが 0 より多い（5・9）ので、前の回の 判 3（透明の門だけの証人）は埋まった。新しい書式の行が出ているので、直した後のコードで走った事は言える。
8. `tools/net/xgear_probe_allow.py` の「入れてはいけない名前」に `xgear.CCVfxOldHitGate` が足されている（差分 3 行・前の回の気づき 4）。

## 台帳に足す行

無し。

## 見たファイル

- `C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear\XGearCCCombatView.cpp`（109-119・286-425・1550-1579）
- `C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear\XGearCCCombatView.h`（51-52）
- `C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear\XGearCCVfx.cpp`（398-479）
- `C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear\XGearCCPawn.cpp`（1262-1297・2196-2210）
- `C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear\XGearCCPawn.h`（141・185・187）
- `C:\Users\佐藤　陸\prismfall\prismfall\docs\86_CC_Network_Design.md`（189・226 行）
- `C:\Users\佐藤　陸\prismfall\prismfall\tools\look\cc_final\net_audit_pkg1c.md`
- `C:\Users\佐藤　陸\prismfall\prismfall\tools\look\beta\pkg1\patches\k6_audit2.py`（頭の 60 行）
- `C:\Users\佐藤　陸\prismfall\prismfall\tools\net\xgear_probe_allow.py`（差分だけ）
- `C:\xgear_tools\pkg1\rg6_oldhit_gate0\ue.log`・`C:\xgear_tools\pkg1\rg6_oldhit_gate1b\ue.log`（`CC-VFX-OLDHIT` の行と `CC-VFX-LOS` の最初の 2 行だけ）

---

## CC の扱い（2026-12-18）

| 指摘 | 扱い |
|---|---|
| 破っている 0 件（白い写しの透明の門は閉じた読み）| コードはこのまま（build_k6）で梱包とゲートへ進む |
| 判 1（遅れ 100 ms の形 A）・判 2（同じ種の一致）| ゲート一式（REPORT §16）で取る |
| 判 3（直す前の「出した 5」は「呼んだ」数 = 実際に描かれた数は 0〜5 のどこか）| REPORT の文を「呼んだ」に直す。直した後の「0」は呼ぶ所が 2 つだけ = 構造で確か（監査役の読み）。描かれた数までは測っていない = 未測定と書く |
| 気づき 1・4（記録の行と cvar の説明の字が実際より強い・白い写しもこの口で戻る事が書かれていない）| 計器の字だけ = 次に C++ を触る時に直す（今は建て直さない）。REPORT には正しい意味で書く |
| 気づき 2・3・5・6 | 読み方の注意として REPORT に 1 行 |
