# 網の監査 — RI1 段 5c A の実装（1 巡目・2026-12-27・記憶の無い新しい役・範囲 9a4b7579..ed3b746c・ビルド s5c_a1）

結論: 受けてよい（破り 0 件・後でよい 8 件・判断できない 3 件）。コードを読んだ上での結論。段を閉じるには形 A の出力が要る（「判断できない」の 1）。

道具: `py -3 -X utf8 tools/net/xgear_net_audit.py` を 1 回 = CC のファイル 97・口 5・複製の変数 90。全部の行が線の内（赤い行なし・n10_pre_deal 0）。自己試験は回していない。

置き場（行番号は ed3b746c。監査したファイルに手元の未コミットの変更なし）
- C++ = C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear\
- 道具 = C:\Users\佐藤　陸\prismfall\prismfall\tools\net\xgear_net_audit.py
- 読み取り役 = C:\Users\佐藤　陸\prismfall\prismfall\tools\net\xgear_rdm_pre_check.py
- 台帳 = C:\Users\佐藤　陸\prismfall\prismfall\data\cc_net_registry.json
- 決まり = C:\Users\佐藤　陸\prismfall\prismfall\docs\86_CC_Network_Design.md
- 設計 = C:\Users\佐藤　陸\prismfall\prismfall\tools\look\beta\ri1\DESIGN_ri1.md

# 破り
無し。

# 後でよい

**1. 道具の穴（xgear_net_audit.py:729-771）= 次の字を消しても、足しても素通りする**

サーバーの側
- a. XGearCCRedeem.cpp:682 の `bShow && ` を消す（673 を true にしても同じ）。
  - 口 16 が切の組（8・15・47）でも枠が出る。RdmItemOn は口 8 と 32 しか見ず、657 は bClear が真でも PreSlots が勝つため。
  - bRdmWasOn が偽のままなので、枠の欄は試合の終わりまで残る。
  - 道具が見るのは `RdmNet(P, !bShow, V);` の字だけ。
- b. XGearCCSkills.cpp:1958 の `RdmPreShow(Ri)` を `0` にする = 枠が 1 度も見えない。
- c. XGearCCSkills.cpp:1960 の `PreRi = Ri;` を消す = 63 → 0 の戻しが効かない。配った行が毎回り出て、証人の行は「配っていない」になる。
- d. 足す形 2 つ。
  - StartPlaying（XGearCCRules.cpp:235-244）に `RRi = PreRi;` を 1 行 = ストアの回りが 1 回り早く始まる（`RRi = XGearCCCfg::Ri();` の形なら 768-770 が拾う）。口 0 の同じ種でも出ない。
  - RdmPreShow の中から `RdmSlotsStep(P);` を呼ぶ = 規則の控えに枠を置く。道具は 4 関数の本体の字だけを見て、呼んだ先は見ない。

手元の側
- e. XGearCCHUD.cpp:1759 の `GsTune->Phase != EXGearCCPhase::PreMatch && ` を消す = 口 2 が切の組で、秒読みに「置けない」の合図が鳴る。
- f. XGearCCHUDLook.cpp の 3 か所と XGearCCPawn.cpp:2723。
  - 4893 を消す = 理由の字が出ない。
  - 4901 の `if (!bPreS)` を消す = 秒読みに「+N/s」が出る。
  - 4905 の ` && S.WaitKind != 3` を消す = 出撃の後 1.6 秒「次の品を待っている」と嘘が出る。
  - XGearCCPawn.cpp:2723 の `bPre ? 3 : ` を消す = 出撃の後に「この枠に品は無い」と嘘が出る。
  - 4816 の ` && !bPreS` は、残高 0 の間は効きが無い = 見張らなくてよい。

ランの側では、読み取り役の 80 行（--back 15）が a を、138 行が b と c を拾う作りに読める。d・e・f は、道具も読み取り役も見ていない。

直しの案（この断片は回していない。数は今の字を grep で数えた）
```python
    hu6_, hl6_ = F.get("XGearCCHUD.cpp", ""), F.get("XGearCCHUDLook.cpp", "")
    if "const bool bShow = (Ri & 16) != 0;" not in ps6_ or "bShow && k < 3" not in ps6_:
        bad.append("RdmPreShow の口 16 の門（bShow）が無い = 口 16 が切の組でも枠を見せる")
    if "const int32 N = RdmPreShow(Ri);" not in dp6_ or "PreRi = Ri;" not in dp6_:
        bad.append("DealPre が初めの枠を見せていない・配った口を覚えていない")
    w3_ = {"XGearCCRules.h": 1, "XGearCCRules.cpp": 1, "XGearCCSkills.cpp": 1}
    for nm_, want_ in (("RRi", {"XGearCCRules.h": 1, "XGearCCSkills.cpp": 1}), ("R5t", w3_), ("RTune", w3_)):
        g_ = {f: len(re.findall(r"\b%s\s*(?:=[^=]|\|=|&=|\^=|\+=|-=)" % nm_, F[f])) for f in F}
        g_ = {f: n_ for f, n_ in g_.items() if n_}
        if g_ != want_:
            bad.append("規則の控え %s の書き手の数が違う（今 %s）" % (nm_, g_))
    ss_ = {f: len(re.findall(r"\bRdmSlotsStep\(", F[f])) for f in F if re.search(r"\bRdmSlotsStep\(", F[f])}
    if ss_ != {"XGearCCRules.h": 1, "XGearCCRedeem.cpp": 2}:
        bad.append("枠を置く RdmSlotsStep( の呼び手の数が違う（今 %s）" % ss_)
    if ("GsTune->Phase != EXGearCCPhase::PreMatch" not in hu6_ or "U.WaitKind = bPre ? 3 :" not in pw6_
            or any(s_ not in hl6_ for s_ in ("if (bPreS && !bOpen) {", "if (!bPreS) {", "S.WaitKind != 3)"))):
        bad.append("秒読みの間の HUD の門（合図・理由の字・+N/s・出撃をまたぐ字）が抜けている")
```
陰性対照も 1 つずつ足す。StartPlaying の RdmReset（554-567）・RdmBuy の !InPlay()（549）・持ち主だけ（494）・RdmSlots へ書く所 1 つ（607-608）は、ほかの鍵がもう見ている。

**2. 台帳の古い文（cc_net_registry.json:563・317）**
- 563 の後ろの文「RI1 段 5b D: 書くのは試合の相の技の回りだけ = 秒読みの間と…は 0」が、同じ注の新しい文（秒読みの枝 DealPre も呼ぶ）と食い違う。
- 同じ注と XGearCCGameState.h:70 は「必ずビットで読む」。スコープの門（XGearCCPawn.cpp:1305）だけは `RuleRi != 0` で読む。式は配る条件と同じで正しい = 注に例外を書く。
- 317（NetSkill）に「秒読みの間から枠を見せる」が無い。
- 500-503（Rule5t）と 565-569（RdmCfg）は合っている。

**3. docs/86:219 の「働きが変わる所 = スコープだけ」**
コードでは 3 つ在る = スコープ・XGearCCHUD.cpp:1759 の合図・XGearCCCombatView.cpp:490 の壁の下見（秒読みに出なくなる）。設計 §16.21 の D には正しく書いてある。

**4. R の画面を開いたまま出撃すると、開いたままになる**
- bOpen の書き手は XGearCCPawn.cpp:2669・2698・2706 だけ。R か Esc まで照準と射撃が止まる。
- 設計に出撃の瞬間の決めが無い。網の破りではない。
- 案 = §16.21 に「受ける」と 1 行書くか、相が PreMatch から替わった回りに閉じる。

**5. 口を出撃の境目で替えた時（最後の秒読みの回りと次の TickSkills の間に 63 → 15）**
- bRdmWasOn が偽なので RdmOff が呼ばれず（XGearCCRules.cpp:2874）、RdmSlots と RdmCfg が残る。HUD は口 16 の門で描かない = 記録だけでもよい。
- 直すなら、XGearCCSkills.cpp:1975 の後に `if ((RRi & 16) == 0 && (PreRi & 16) != 0) { PreRi &= ~16; if (!bRdmWasOn) { RdmPreShow(RRi); } }`。
- 2874 の条件に PreRi を足す形は不可。出撃の次の回り（RRi はまだ 0）に、見せた枠が消える。

**6. 1 台の時、出撃の直後 約 2 回りの内に始めた長押し**
XGearCCRedeem.cpp:749 の RdmReset で「離すまで数えない」になり、輪は満ちるが答えが来ない。残高 0 なので買い損ねは無い = 受けてよい大きさ。

**7. 古い注**
- XGearCCRedeem.cpp:2（口 16 が切 = 呼ばれない → 口 8・15・47 では秒読みに RdmPreShow と RdmNet が呼ばれる）
- XGearCCRedeem.cpp:27（値段の組は秒読みの間も読む）
- XGearCCCfg.h:159（既定 0 → 63・ビット 6 つ）

**8. xgear.CCShotStartSec（XGearCCGameMode.cpp:130-131）と負の秒の枝（1469-1474）が、出荷の版の囲いの外**
使える道は無い（問い 6）= 直さなくてもよい。

# 判断できない
1. N-13 = 形 A（サーバー + クライアント・往復 100 ms）の証拠。受け取った範囲に在るのは口 0 の同じ種 8 本だけ。要る物 = 設計 G の 6 a・b、7 a・b（rig cross と crossbug）、13 のログと読み取り役の出力。
2. U-1 = 秒読みの字のはみ出し。要る物 = G の 14 の画素の出力（居座る画素・証人・陰性対照）。
3. 見えの資産の先読みが秒読みの頭へ移った重さ（XGearCCCombatView9.cpp:746）。要る物 = [CC-X5] の ms と、そのフレームの長さ。

# 問いへの答え

**問い 1（口 0）**: 製品の道で違うのは XGearCCSkills.cpp:1953 の記録 1 行だけ（1 試合に 1 回）。
- GameState・機体の欄・運動・乱数に触る行は無い。
- DealPre は 1954 で返る。TickSkills の TuneNow と DealBits は前と同じ整数の式。
- 買う入力は XGearCCPawn.cpp:2623、ストアの HUD は XGearCCHUDLook.cpp:4438 の門で止まる。スコープの門は RuleRi 0 で偽。XGearCCHUD.cpp:1759 は秒読みの TuneBits が 0 なので前も後も偽。
- 負の秒のリグは、使った時だけ違う。

**問い 2（出撃の後の順）**: 規則の側に、1 回りでもずれる道は無い。
- 回り N = DealPre → StartPlaying → 返る。N+1 = RRi はまだ 0 なのでストアは走らず、TickSkills が RRi を入れる（写しは同じ値 = 書かない）。N+2 = TickRedeem の最初の回り。前と同じ。
- 控え 9 つへ秒読みの枝から書く行は 0（書き手を grep で数えた）。
- 前と違うのは、N+1 の bot の頭が読む写しだけ。bot の回り（XGearCCGameMode.cpp:1584）は規則の回り（1588）より先 = 前は 0、今は 63・175・255 で考える。
- ビットを読む枝を読んだ（XGearCCBotBrain.cpp・XGearCCBotEye.cpp・XGearCCBots.cpp）。N+1 は的なし・壁 0・区画 0・体力いっぱい・控えの枠と残高 0 なので、同じ覚えと同じ入力を返し、乱数も引かない。

**問い 3（門）**: 買える・使える・持ち越せる道は見つからない。
- サーバー = 秒読みは TickRedeem が走らない（XGearCCRules.cpp:2864-2870）。RdmBuy の !InPlay()（XGearCCRedeem.cpp:402）。出撃の RdmReset（XGearCCRules.cpp:242）と最初の回りの RdmReset（XGearCCRedeem.cpp:749）で、押し続けは 1 度離すまで数えない。
- 手元 = 押したままのキーは、出撃の後に「押した」にならない。
- スコープ = 押し続けていれば出撃の瞬間に入る（前と同じ）。留めは残らない。
- HUD の字 = 相で消える。WaitKind 3 の字と横揺れは出撃の後に出ない。
- ロールの選び直し・途中で入る人 = 次の秒読みの回りまでに枠が届く。倒れた時 = 門は働かない。
- 残るのは R の画面だけ（後でよい 4）。

**問い 4（N-10・N-17）**: 敵と味方へ新しく届く欄は無い。
- 全員へ早く届くのは盤面の決まり 3 つだけ（値は出撃の後と同じ）。
- RdmSlots は COND_OwnerOnly（XGearCCPawn.cpp:2245）。
- bot の目は控え RdmS（秒読みは 0）と全員の写しだけを読み、頭は秒読みの間は何も押さずに返る（XGearCCBotBrain.cpp:671-691）。

**問い 5**: 後でよい 1〜3。

**問い 6（出荷の版）**: 使える形で残る口は無い。
- CCPreDeal・CCPreGate は const に固定。CCRdmRigHold・CCStoreRigKeys・CCRoleScriptFile は、口も使う所も囲いの中。
- CCShotStartSec は字と枝が残るが、ECVF_Cheat なのでエンジンが閉じる。C:\Program Files\Epic Games\UE_5.7\Engine\Source\Runtime\ の下で読んだ行:
  - Core\Public\Misc\Build.h:440
  - Core\Public\HAL\IConsoleManager.h:448
  - Core\Private\HAL\ConsoleManager.cpp:2974・3183
  - Core\Private\Misc\ConfigUtilities.cpp:336
  - Core\Private\Misc\ConfigCacheIni.cpp:6635-6662
  - Engine\Private\DeviceProfiles\DeviceProfileManager.cpp:699-755
- 相方の xgear.CCShotPair も同じ旗。C:\UE\XGear5\Source の .cs に、これを外す定義は無い。

# 守っている（新しく足された物の全部）
- N-1: TuneNow（XGearCCSkills.cpp:1922-1928）・DealBits（1931-1937）・DealPre（1940-1965・呼び手は XGearCCRules.cpp:2867 だけ）・RdmCfgWant（XGearCCRedeem.cpp:665）・欄 PreRi と bPreSaid（サーバーの規則の中だけ）
- N-10: RdmPreShow（XGearCCRedeem.cpp:670-692）・RdmNet の PreSlots（642-662）
- RdmLineOf・RdmItemOn の引数 RiB: 試合の呼び手は RRi を渡す（180・395・872）
- 証人の行（728-729・795-801・888）: 読むだけ
- N-8: 手元の門 bPre（XGearCCPawn.cpp:2636・2723・2736・2753・2845）+ 上のサーバーの守り
- スコープの門（XGearCCPawn.cpp:1305-1306）・HUD の門（XGearCCHUD.cpp:1759、XGearCCHUDLook.cpp:4740・4807・4816・4892-4907・4916・4954）: 見えだけ
- 陰性対照の口 2 つ・負の秒のリグ 4 つ: 問い 6 のとおり
- N-2: GameMode を読む所の追加 0
- N-3・N-4: 運動のファイルと状態の構造体の変更なし
- N-5: 手元の経過時間で進む規則なし
- N-6・N-17: bot のファイルの差分なし
- N-11・N-12: 新しい口 0・複製の変数 0。書く時刻が早まるだけで、増えるのはロールの選び直しの時だけ
- N-14: 役で規則を分ける所なし
- N-15: 変えた 12 ファイルは全部 XGearCC*
- N-7・N-9・N-16: 触る行なし
- 設計の監査の「後でよい」11 件は、読んだ限り C++ に入っている

# 台帳に足す行
無し（新しい口 0・複製の変数 0）。直す字:
- 563 の「RI1 段 5b D: 書くのは…ストアを描かない）。」を置き換え →「RI1 段 5c A: 0 の間 = 規則が始まる前と、手元に複製が届くまで（口 0 の試合はずっと 0）= その間の手元は前の技の名前と絵・ストアを描かない。例外: スコープの秒読みの門（XGearCCPawn.cpp の bPreSc）だけは != 0 で読む = 配る条件（口が 0 でない）と同じ。」
- 317 の末尾へ →「・RI1 段 5c A: RdmSlots は出撃の前の秒読みの間から、規則が初めに置く枠を RdmPreShow が RdmNet を通して見せる（残高・ポーチは 0 のまま・控え RdmS は触らない・口 16 が切なら 0）」
- docs/86:219 の最後の文 →「クライアントの読み手で働きが変わる所 = ① スコープ → 出撃の前は寄らない門（RuleRi が 0 の時は前の式のまま）② サポートの Q の「置けない」の合図（XGearCCHUD.cpp・口 2 が切の組だけ）→ 出撃の前は出さない門 ③ ディフェンダーの壁の下見（XGearCCCombatView.cpp）= 秒読みの間は出なくなる」

# 確かめた事・読んだだけの事・見ていない物
- 確かめた: 網の道具 1 回。書き手と読み手の grep（Rule5t・RuleRi・RdmCfg・RdmSlots・控え 9 つ・PreRi・WaitKind・bOpen）。穴の候補の字が道具に無い事。HEAD が ed3b746c で手元の変更なし。
- 読んだだけ: 問い 1〜4 と 6 の判断、道具の穴（写しに破りを入れて道具を回してはいない）、読み取り役の中身、エンジンの字。「口 0 の同じ種 8 / 8」と「既定のまま = 直す前と同じ」はコミットの文だけ。
- 見ていない: 同じ種 8 本と既定のままのランの中身、口 63 の同じ種の比べ、形 A、画素、REPORT_ri1_s5c.md。
- 断り: git の読むだけの出力を sed・grep・cut で切って読み、範囲を絞った git status も打った。変えた物・作った物は無い。
