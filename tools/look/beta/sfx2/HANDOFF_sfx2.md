# 引き継ぎ — 音の第 2 段（質の向上・docs/78 §5z-4・Ric 2026-11-28）

> 🔴 **締めの後は `docs/97_SFX_Record.md` を読む**（音の磨きは 2026-11-29 に第 3 段で締めた = この文書は作業中の記録）。

- 書いた時: 2026-11-28 夕（Fable 5.2 の枠が切れる前）。次に続ける役（Opus 5.5 など）は、この文書 → `tools/look/c4h/STATE.md` の [SFX2-*] → `tools/look/beta/REPORT_beta_sfx2.md` の順に読む。
- 依頼の本文（Ric）= 会話の頭の貼り付け（§0〜§7）。要点はこの文書の §1 に写した。**作業の中身と止まる所は変えない**（Ric の追記）。

## 0. 今どこか（1 画面）

> 🔴 **更新（2026-11-29 未明・Opus 5.5）= これが正 = 報告して待つ**: 批評 5 ラウンド（r1〜r5）+ 最後の敵対役 = 済み。🔶 推し = 批評を 5 回で止めた（`r5/decision.md`）。直し = `r1/`〜`r5/fixes.md`（r5 = 敵対役の 23 件と基準の穴 12 件を全部扱った）。最後のビルド z_build13・7 の確かめ = 済み（REPORT の B-8）。報告 = `../REPORT_beta_sfx2.md` の B 節（Ric が決めること 6 つ = B-3・聴く順 = B-4 = RUNBOOK の BE 群）。続けるなら = 第 6 ラウンドから（§4 の手順・種 61・鍵はリポジトリの外）。

> 🔴 **更新（2026-11-28 20:15・Opus 5.5）= これが正**: 第 2 ラウンド = 済み（Opus 5.5 の 3 体・種 21・写しの手がかり除く）= 生の平均 7.85（+0.02 横ばい）・差 2.99（+0.39 横ばいでない）= 割れた → 第 3 ラウンドへ（`rounds.md`）。第 2 ラウンドの直し = 済み（`r2/fixes.md`・判定 0・0・W11 138 / 138・W12 −21.6）。UE = z_build10（尾の消し `xgear.CCSfxTailCut` + 取り込み）・聴き比べの口 5 と尾の消しを UE で確かめた（`r2/tailcut_ue.md`）。**今 = 第 3 ラウンドの採点中**（`r3/packet`・種 31・🔴 鍵 = `C:\xgear_tools\sfx2_keys\r3_key.json`・答え = Temp の `scratchpad\crit_r3\<役>\out_<役>.md`）。新しい道具 = `xgear_sfx_burst2.py`（唸り・尾を重ねた連射の谷）・`xgear_sfx_tailcut2.py`（尾の消しを録音で）・`xgear_sfx_rounds2.py`（ラウンドの表）・書き出しの `bus.low_pulse`。細部 = STATE [SFX2-12]・[SFX2-13]。下の古い更新と表は経緯。

> 🔴 **更新（2026-11-28 18:45・Opus 5.5 へ）**: 第 2 ラウンドの批評役 3 体は使用枠の切れで止まった = 答えは使わない・起こし直す。r2/key.json が git に入った = 第 2 ラウンドは新しい種で材料を作り直す。走らせかけの UE のジョブ = 無し・runlock の印 = 無し。細部 = STATE [SFX2-10]。

> 🔴 **更新（2026-11-28 18:35）**: 第 1 ラウンドの直しは 5 件とも済み（`r1/fixes.md`）・直しの後の機械の判定は全部 0・UE へ取り込み直し済み（z_build7）。**今 = 第 2 ラウンドの採点中**（`r2/packet`・答えは Temp の `scratchpad\crit_r2\<役>\out_<役>.md` と役の返事）。未ビルドの C++ = 聴き比べ `xgear.CCSoundAB 5`（1 組ずつ）。RUNBOOK の BE 群 = 書いた。細部 = STATE [SFX2-8]・[SFX2-9]。下の表と §5 の「状態」の列は 18:20 より前の書き方の所が残る = この更新が正。

| 段（依頼の番号）| 状態 |
|---|---|
| 0 ③ 規則（透明のジャマーが E で解ける）| ✅ 済み（ビルド y_build4・監査役の扱いまで）。報告 = REPORT A-1・A-3。Ric が決めること 2 つは §6 |
| 2 診断 | ✅ 済み = `DIAG.md`（結論は §2）|
| 最初の報告（0 ③ と 2）| ✅ 出した・コミット・push 済み（8d35a3a8）|
| 3 攻めの基準 | ✅ 固定 = `CRITERIA2.md`（72d91e41 = 音を 1 つも書き出す前）。**線は動かさない** |
| 4 作る（芯の音 37 個・候補 3 つずつ）| ✅ 第 1 ラウンドの材料（r0）まで。設計 = `data/audio/specs2_parts/*.json` → `data/audio/cc_sfx_specs2.json` |
| 5 敵対的レビュー | 🔶 **第 1 ラウンド 済み → 直しの途中**（strike = 済み・hits と shots = 設計役が作業中だった）。残り = 第 2 ラウンド〜・2 ラウンド横ばいで止める・最後に敵対役 1 体 |
| 6 Ric が聴く用意 | 🔶 UE の口と聴き比べは在る（`xgear.CCSfxSet 2`・`xgear.CCSoundAB 3`）・聴く用のフォルダの道具も在る。**RUNBOOK の群（1 行の案内つき）は未記入** |
| 7 確かめ | 🔶 途中の 8 分の試合 1 本（r0 の音・音割れ 0）。**最後のビルドでのゲート全部・重さ・Cook（C-359）の pak の確かめ・最後の音での試合の録音は未了** |
| 報告して待つ | ⬜ `REPORT_beta_sfx2.md` の B 以降（診断・基準・ラウンドの表・敵対役の指摘と扱い・聴く順）を書く |

- **走らせかけの UE のジョブ = 無し**（最後の UE のラン = z4_m9・終わっている）。
- **最後に通ったビルド = z_build6**（C++・18:18。🔴 z_build5 は rc 3 = 名前の表が設計と合わず ready が止めた = 設計をまとめ直したら必ず `xgear_sfx_cpp.py` を回してからビルド）。UE に取り込んである第 2 段の音 = **r0 の版**（17:20 の取り込み）= 設計を直した後は取り込み直しが要る（§4 の手順 5）。
- 作業中だった設計役（このセッションの中の役 = 新しいセッションからは呼べない見込み）: hits（`hit_taken`・`hit_dealt`・`killed` の直し）・shots（主射撃の細い線・アサルトのざらつき ほか）。**断片の更新の時刻で済んだかを見る**（§5）。済んでいなければ §5 の指摘を新しい設計役か自分で直す。

## 1. 依頼の要点（Ric・原文の趣旨）

- 評価:「現在の私の評価としてはまだおもちゃの音であり迫力が足りない」。迫力の向き = **重い低音の機体感**（発砲に腹に来る低い打撃・着弾に重い衝撃・機体の金属の鳴り。光の弾でも「重い兵器」）。
- 範囲 = 戦いの芯だけ（主射撃 5・着弾〔面と機体〕・自分の被弾・撃破・スキルと右クリックの発動・奥の手 5）。橋・拠点・環境・HUD は触らない。VFX は作らない。
- イメージ =「APEX のハボックのような」= ① 撃つ前に短い溜めの唸り ② 1 発ごとが低く太い打撃（ピュンでなく「ドッ」）+ 電気のざらつきと弾ける高い成分 ③ 連射しても 1 発ずつの山がつぶれない ④ 撃ち終わりに短い放電の尾。🔴 その音を録らない・写さない・似せない（素材は Lumina の物と自作だけ）。主射撃 5 つは役ごとに性格を変える。溜めは音だけ（弾は引き金と同時）。
- 守る: 主射撃は 8 分で約 1,000 回 = 聞き疲れない・連射で低音が溜まらない・大事な音が埋もれない率を前回より下げない・音割れ 0・同時に鳴る数の上限は今のまま・小さなスピーカーでも重く / ヘッドホンでうるさくない。
- 流れ: 作る前に診断 → 攻めの基準を先に書く（後から動かさない）→ 録音の素材を芯に・1 つの音に候補 3 つ → 敵対的レビュー（記憶の無い批評役 3 体以上・数と画だけ・目隠し・陰性対照と陽性対照・影響度でランク付け・2 ラウンド横ばいで止める・最後に敵対役 1 体）→ 聴く用意（第 1 段 ↔ 第 2 段・前の合成にも戻せる・**確認部屋で口を入れた直後にどちらが鳴るかを RUNBOOK に 1 行**）→ 確かめ（8 分の試合の録音・重さ・残すゲート全部・C-359）→ 報告して待つ。合否は Ric の耳。
- 実行方式 a・ビルドが通るたびにコミット + push・段が変わるたびに STATE。Node = v24（`C:\Program Files\nodejs\node.exe`）を道具がそのコマンドの中だけで使う（PC の設定は変えない）。

## 2. 診断の結論（`DIAG.md`）

1. 第 1 段の主射撃 5 つは、大きさを揃えても 300 Hz より下の打撃が Lumina の重い録音より 12〜33 dB 弱い・40〜120 Hz は 26〜43 dB 弱い。
2. 原因は基準と段取り: 全部「合成の 1 層」（録音の層 0）・いちばん小さい段（−26 LUFS）・余韻 50〜170 ms・3 役は高い所から落ちる形（ピュン）・基準に重さの項目が無く、同点は「短い方・小さい方」。
3. 立ち上がりと帯の広がりは足りていた。直す所 = 低い 2 帯・層・尾。
4. 録音のままの長い尾は連射でつぶれる（8 発/秒で +8 LU）= 尾は短く切る。UE の出口で低音は削られていない（`diag/abcheck2_z2.md` = 全体の倍率と低音の倍率の差 +0.0〜+0.2 dB）。

## 3. 基準と合格の線（`CRITERIA2.md` = 正）

- W1 低音の量（形 low_db・sub_db の下限 = 音ごとの表）/ W2 頭の打撃（punch ≥ −11・rise ≤ 8 ms = 主射撃・着弾・被弾・撃破〔倒されたも〕/ 打つ奥の手 punch ≥ −9）/ W3 層 ≥ 3（core 録音・body・top）と帯 / W4 余韻と低音の尾 / W5 発砲と着弾の対 / W6 役の重さの順（ディフェンダー > オペレーター > アサルト > サポート > ジャマー > 分身・隣 ≥ 1.5 dB・明るさはジャマー最大 / ディフェンダー最小）/ W7 打つ奥の手は被弾ほかより low・punch とも 2 dB 上・奥の手の段がいちばん上 / W8 連射（谷 ≥ 14 か 20 dB・+3 LU まで・版 3 つ）/ W9 下降する純音でない / W10 小さなスピーカー / W11 大事な音が埋もれない（m8 の同じ出来事の列・Ric の読み = 別の大事な音が重なる窓を数えない・**第 1 段より下がらない = 今は 138 / 138 ↔ 137 / 137**）/ W12 低音の溜まり。
- 第 1 段の守りの基準 C1〜C10 は残す（例外 E1〜E8 = CRITERIA2 §3）。
- 合格 = 機械の線が全部 内 + 批評 3 体の役ごとの平均 ≥ 7.0 + 敵対役の指摘を全部扱った。最後は Ric の耳。
- 🔴 音どうしの段は余白が薄い（今の数 = §5 の「守る数」）。1 つの音の段を動かすと W5・W7・W11 が動く。

## 4. 道具と回し方（全部 `tools/audio/`・UE なし）

```
1. 設計をまとめる      py -3 -X utf8 tools/audio/xgear_sfx_merge2.py --strict
2. 書き出す（版つき）   py -3 -X utf8 tools/audio/xgear_sfx_render2.py            （一部 = --only 名前,名前・突合 = --check）
3. 判定（3 つとも 0）   py -3 -X utf8 tools/audio/xgear_sfx_judge2.py    --md <ラウンド>/judge2.md    --json <ラウンド>/judge2.json     （攻めの線 W1〜W10 + 音どうしの段）
                       py -3 -X utf8 tools/audio/xgear_sfx_judge1on2.py --md <ラウンド>/judge1on2.md --json <ラウンド>/judge1on2.json  （守りの線 C1〜C5・C8〜C10）
                       py -3 -X utf8 tools/audio/xgear_sfx_remix2.py C:/xgear_tools/meas/sfx_m8.log --md <ラウンド>/remix.md --json <ラウンド>/remix.json  （W11・W12・落ちた窓の名指し）
4. 批評の材料          py -3 -X utf8 tools/audio/xgear_sfx_packet2.py --round r2 --seed 2     → tools/look/beta/sfx2/r2/packet/（渡す）+ r2/key.json（渡さない・ラウンドが終わるまでコミットしない）
   集計                py -3 -X utf8 tools/audio/xgear_sfx_critics.py --round r2 --base sfx2 --dir tools/look/beta/sfx2/r2 --md tools/look/beta/sfx2/r2/critics_summary.md   （答えを r2/out_A.md・out_B.md・out_C.md に置いて回す）
5. UE へ               py -3 -X utf8 tools/audio/xgear_sfx_cpp.py （名前の表・設計の版の数や揺らしが変わった時）→ bash tools/look/beta/board/run_ready.sh <名前> --skip-pull --content 28 --no-launch --kill
6. 聴く用と表          py -3 -X utf8 tools/audio/xgear_sfx_listen2.py   → assets/audio/cc/listen/stage2/（git の外）・tools/look/beta/sfx2/final/event_table.md・sound_table.md
7. UE の確かめ         聴き比べ: SHOTS="2" bash tools/look/cc_final/run_meas.sh <名前> 140 "xgear.CCMatch 1, xgear.CCPreSec 4, xgear.CCSoundAB 3, xgear.CCSoundLog 1, xgear.CCSfxRec 130"
                         → py -3 -X utf8 tools/audio/xgear_sfx_abcheck2.py C:/xgear_tools/meas/<名前>.log <録音の WAV> --md …
                       8 分の試合（裏で起こして前景で wait_job.py）: run_meas.sh <名前> 515 "xgear.CCMatch 1, xgear.CCPreSec 4, xgear.CCBots 1, xgear.CCBotSeed 1, xgear.CCBotPlayer 1, xgear.CCSoundLog 1, xgear.CCSfxRec 495"
                         → py -3 -X utf8 tools/audio/xgear_sfx_recstat2.py <ログ> <録音> --log2 C:/xgear_tools/meas/sfx_m8.log --wav2 C:/UE/XGear5/Saved/XGearAuto/sfx_rec_20261128_110018.wav --md …
                         🔴 2026-12-08: 相手の録音（`sfx_rec_20261128_110018.wav`）は無い（CC の台本が消した・取り直さない = Ric 2026-12-08 21:59・docs/78 §5z-19）= `--log2`・`--wav2` を外して 1 組で回すか、並べたい時は相手を録り直す。
```

- 計器の自己検査: `xgear_sfx_weight.py --selftest`・`xgear_sfx_judge2.py --selftest`・`xgear_sfx_burst2.py --selftest`。
- 🔴 **連射の始めと終わりを重ねた谷**（第 2 ラウンドで足した・W8 の線を唸り + 弾・尾 + 撃ち直しの列に当てる = 判定の道具 judge2 の W8 は弾だけ）: `py -3 -X utf8 tools/audio/xgear_sfx_burst2.py --tail-cut 0.04 --md <ラウンド>/burst.md`（rc 2 = 線を割った）。
- **尾の消しを UE の録音で**: 同じ設定の 150 秒を 2 本（`xgear.CCSfxTailCut 0.04` / `0`・`xgear.CCBots 1, xgear.CCBotPlayer 1, xgear.CCSoundLog 1, xgear.CCSfxRec 130`）→ `py -3 -X utf8 tools/audio/xgear_sfx_tailcut2.py <消す.log> <消す.wav> <消さない.log> <消さない.wav>`（各ランの中で撃ち直しの谷 ↔ 対照の谷。🔴 2 本の差では読まない = 実時間のランは同じ種でも同じに進まない）。
- **ラウンドの表**: `py -3 -X utf8 tools/audio/xgear_sfx_rounds2.py`（→ `rounds.md`・生の平均と「第 2 段 − 第 1 段」の差の両方・横ばい = 上がりも下がりも 0.3 未満・割れたらもう 1 ラウンド）。
- WAV は git の外（`assets/audio/**/*.wav`）。作り直し = 手順 1 → 2（Lumina の 1 層の控え `assets/audio/cc/cache2/` が無ければ書き出し直す = 数分）。陽性対照の録音 = `xgear_sfx_raw.py --dest assets/audio/cc/ref2 <id…>`（id は `DIAG.md` と `xgear_sfx_packet2.py`）。
- 設計役が使った作業の台（候補の探し・C8 の確かめ・報告の表）= `tools/look/beta/sfx2/work/scratch/`（Temp の scratchpad の写し・道具ではない = 参考）。strike の報告の表 = `work/scratch/strike_w/mkreport.py` → `work/scratch/save_strike.py`（パスは Temp を指している = 使う時は直す）。
- 設計役への手引き = `DESIGN_BRIEF.md`・批評役への手引き = `CRITIC_BRIEF.md`。

### 批評役の起こし方（毎ラウンド 記憶の無い新しい 3 体・UE はその間 回さない）

1. `xgear_sfx_packet2.py --round rN --seed N` → `rN/packet/` の中身と `CRITIC_BRIEF.md` を、役ごとの作業の場所（Temp の `crit_rN/A`・`B`・`C`）へ写す。`key.json` は写さない。
2. 役への文（3 体とも同じ形・役の名だけ替える = A 迫力と重さ / B 試合の聞きやすさと疲れ / C 世界観と役の聞き分け）:
   「ゲームの効果音の批評役をお願いします。役 = **A 迫力と重さ**。作業の場所（このフォルダの中だけを読む）: <場所>。最初に `CRITIC_BRIEF.md` を全部読む → `CRITERIA2.md`（B と C は `CRITERIA1.md` も）→ `items.md`・`trains.md`・`sets.md`・`events.md` → 画 `sheet_*.png`。役の項目だけで全部の番号を採点。材料に書いてある事だけで判断・書式は手引き §3 のとおり・答えは同じフォルダの `out_A.md`（Write が断ったら Bash か Python で書いてよい）・返事にも同じ本文・ほかのフォルダと git には触らない・音を作ったり測り直したりしない。」
3. 返りを `rN/out_<役>.md` に置いて集計 → `rN/critic_<役>.md` として残す → 上位 5 件を直す → 前と後の数を表に。
4. 止める = 2 ラウンド続けて「機械の不合格の減り < 2 かつ 批評の平均の上がり < 0.3」。機械は r0 から 0 のまま = 平均の上がりで決まる。
5. 最後に敵対役 1 体（`CRITIC_BRIEF.md` の末尾の節・同じ材料）→ 指摘は全部直すか、直さない理由を書く。

## 5. 第 1 ラウンド（r1）の結果と、直しの中身

- 集計（`r1/critics_summary.md`）: 3 体とも陰性対照を落とした（A = 軽くした 2・B = 濁らせた 2 + クリップ 2・C は 6 個とも挙げた）。**第 2 段の音の平均 = A 7.93・B 7.92・C 7.64**（第 1 段の音 3.94・6.75・4.98 / 陽性対照 6.12・6.75・5.50）。役 C には割り当てた陰性対照が無い（弱い所 = 報告に書く）。
- 第 1 ラウンドの材料（r0）の機械の判定 = 攻めの線 0・守りの線 0・W11 137 / 137・W12 ✅（`r0/`）。8 分の試合（r0 の音・`r0/match_m9.md`）= 音割れ 0・最大 −4.3 dBFS・同時の最大 14・低音の割合 65%（第 1 段 −8.0・10・38%）。

直す上位 5 件（影響度の順）と状態:

| # | 指摘（役）| 直し | 状態 |
|---:|---|---|---|
| 1 ✅ | `hit_taken`（B 高・A 高・C）: 撃たれ続けると +2.3 LU = −13.9 LUFS で奥の手より大きい / punch の余白 0.2 dB・2 kHz より上 1.5%・尻が細い線 2 本 / ディフェンダーの発砲と同じ帯の配分 | 長さ 230 ms 辺り・連射 − 1 発を +1.5 LU より下・2 kHz より上 ≥ 5%（装甲の録音の割れ）・尻を広い帯の短い尾に・胴の線の高さを重砲と変える。守る数 = ファイルの punch ≤ −6.4・low −10.8〜−8.9・大きさ −16.15 より下（目標 −16.25）| ✅ hits の役が済ませた（18:11・連射 − 1 発 +2.3 → +1.3 LU・230 ms・2 kHz より上 7%・尻は広い帯の尾）。🔴 残り = punch の余白 0.36〜0.76 dB（1 dB には届かない）・重砲との帯の配分は数では離れていない（`parts/hits.md`）|
| 2 | `hit_dealt`（A 高・B・C）: 2 kHz より上 1.9%（金属が中域の線 1 本・面の着弾より暗い）・t20 90 ms・低い胴が 125 ms の間を越える（谷の底 −39 dBFS・+2.3 LU）| 金属の上の層（2 kHz より上 ≥ 10%）・t20 110〜160 ms・低音の尾 ≤ 60 ms・+2.0 LU より下。守る数 = ファイルの low −18.3 より上・`kill` より 2 dB 以上 下。あわせて面の着弾の間を 0.07 → 0.125 秒（C++ と remix2 = 済み）| ✅ hits の役が済ませた（2 kHz より上 1.9 → 11%・t20 120 ms・低音の尾 50 ms・+1.75 LU）|
| 3 | 主射撃（A・B・C・設計役自身）: ディフェンダーとオペレーターに一定の高さの細い線が全長に続く（純音 0.34 / 0.36・オペレーターは録音の芯が力の 15%）/ アサルトの 2 kHz より上 8.9%（電気のざらつきが細い・重い 3 役の明るさの幅が狭い）/ 小物 = `decoy_shot` の 5 kHz より上 10.8%・`shot_tail_assault` の低音の尾 370 ms・`shot_spin_support` がアサルトの溜めと同じ重さ | 自作の鳴りを「頭の後で減る」形か機体の録音へ・純音 ≤ 0.30・オペレーターの録音の芯 ≥ 30% / アサルトの 2 kHz より上 13〜18% / 5 kHz より上 ≤ 8%・低音の尾 ≤ 230 ms・サポートの溜めを 1.5 dB 以上軽く。守る数 = W6 の順・ディフェンダーのファイルの low ≤ −13.8・アサルト ≤ −18.3 | shots の役が作業中だった |
| 4 | `killed`（A・B）: rise 116.9 ms = W2 の rise ≤ 8 ms を外す（判定の道具が倒されたに W2 を当てていなかった = 道具の漏れ・足した）| とどめの割れを 0 ms の頭に置いて全体の最大に（低い山は頭より 1 dB 以上 下）。形は「とどめの割れ → 低い割れ → 沈む」のまま | ✅ hits の役が済ませた（rise 117 → 0.6 ms・頭が全体の最大・低い山は 1.3 dB 下）|
| 5 | 奥の手とジャマーの技の聞き分け（C）・小さなスピーカーの余白（B）: `ray_land` ↔ `impact` が近い / `jam_pulse`・`decoy_out` から電気の印が消えた（`canopy` ↔ `decoy_out`・`armor_break` ↔ `jam_pulse` が近い）/ 打つ奥の手と `wall_push` の小さなスピーカーの落ち −2.6〜−2.8（線 −3）| `ray_land` に光の成分（2 kHz より上 5 → 12.8%）・`jam_pulse` の平らさ 0.20 → 0.41 / 2 kHz より上 18 → 32%（`lpf_hz` 8,000）・`decoy_out` 4.7 → 16% / 小さなスピーカー −2.2 台へ | ✅ strike の役が済ませた（`parts/strike.md` §5）|

**直しの後に足した物（まとめ役）**: 被弾を短くした分、W11 が 1 窓落ちた（137 / 138・被弾 +2.2 dB・相手は撃破 36%）→ 第 2 段の口の時だけ「大事な音で ほかを下げる量」を 0.4 → **0.35**（`xgear.CCSfxDuck2`・口 1 / 0 は 0.4 のまま・remix2 の `--duck2`）= 138 / 138。対照 = `--duck2 0.4` で 137 / 138。

直さずに残した指摘（次のラウンドか報告で扱う）: 前打ちの無い技の山が遅い（B 8 = 第 1 段の形のまま）・`recovery_field` の低音の尾 760 ms（A 11）・`shot_assault` ↔ `shot_support` が近い（C 8 = 3 の直しで離れる見込み）・役 C の「被弾 ↔ 重砲」（1 の直しに入れた）。

**守る数（全体の段・r0 + ここまでの調整）**: `hit_taken` 目標 −16.25（ファイル −16.2・low −8.9・punch −7.1）/ `kill` 目標 −19.8 / `ray_warn` 目標 −16 / 打つ奥の手 low −6.0・−6.0・−6.5・punch −3.6・−3.5・−4.1 / 主射撃のファイルの low = ディフェンダー −14.0・オペレーター −16.5・アサルト −18.4・サポート −21.2・ジャマー −23.9・分身 −29.7 / `hit_dealt` −17.6。

**続ける役がまずやる事**:
1. hits（18:11）と strike（17:51）の直しは入っている。**shots（表の 3）だけが途中**（18:15 の `shots.json` は役が書いている途中の版 = その時の判定は主射撃で 27 行落ちた: アサルトの W1・ディフェンダーとオペレーターの W4 尾と W9 下降・サポートの版・W6 のサポート − ジャマー 1.2 dB・C8 のディフェンダー ↔ オペレーター）。役の返り（`parts/shots.md` の更新）が無ければ、`git log -- data/audio/specs2_parts/shots.json` で第 1 ラウンドの材料の版（2b187079 の時の物 = 機械の不合格 0）へ戻すか、表の 3 を直す。
2. §4 の手順 1〜3（まとめる → 書き出す → 判定 3 つ）。不合格が出たら名指しの音だけ直す。`r1/` に前と後の数の表（`r1/fixes.md`）を書く。
3. 手順 5（UE へ取り込み直し）→ 第 2 ラウンド（手順 4・新しい批評役 3 体・seed 2）。
4. 横ばいで止まったら敵対役 → 直し → 6（RUNBOOK・聴く用）→ 7（確かめ）→ 報告。

## 6. Ric が決めること（今までに出ている物 = 報告に並べる）

1. ③ 姿を消したジャマーは、E か射撃で透明が解けた後、離して押し直せばすぐ（約 2 回り = 34 ms）透明に入り直せる。推し = 今のまま（撃った時と同じ形 = §5t から）。試す口 = `xgear.CC5tP "CloakUseLockSec=1"`（解けた後に透明になれない秒・既定 0）。
2. ③ ミラージュ（F）の透明の間の E は、輪と位置つきの音が本体の位置に出る（透明は解けない）。推し = 今のまま（前からの作り）。
3. 打つ奥の手の頭は軽い飽和（`impact` の `bus.drive` 1.8）で作っている = 耳で荒れて聞こえたら 1.4 の版へ戻す（`parts/strike.md`）。
4. （出そろったら）同じ機械の点の候補から性格で選んだ音の一覧 = 各群の報告の「残した理由」。Ric の耳で違えば `pick` を替えるだけで戻せる（候補 A・B・C は設計に全部残してある）。

## 7. 7 の確かめで残っている物（最後のビルドで）

- 導線（flow）43 行・形 A（forma）3 行・同じ種（det）3 本〔種 1 既定 ↔ z_det_g・`CC5t 0` ↔ z_det_h・種 2 既定 ↔ z_det_i〕・出荷（ship）・盤面 B（cck・約 22 分 = 裏で起こして前景で待つ）・網の線。回し方 = `tools/look/beta/board/GATES.md`。🔴 det の札は使い回さない。1 段 = 1 ジョブ。
  - 🔴 既定の口が 2（第 2 段）に変わった = `xgear.CCSoundTest 1` を既定で回すと、第 2 段だけの 5 個の分で数が変わる（実装役の注）。導線のゲートが音の行を見ているなら数を確かめる。
- 重さ: 同じランの A-B-A（`tools/look/beta/board/p_sfx.sh` + `p_sfx_read.py` = `xgear.CCSfxABSec` は口 2 で始めると 2 ↔ 0 を入れ替える）。ms とメモリ（第 2 段の資産のファイルの和 1.62 MB = r0）。
- 8 分の試合の録音（最後の音で）= 鳴った数・同時の最大・音割れ・W11 / W12（remix2）・全体の低音の溜まり（recstat2）。
- C-359（Cook）: 設定は済み（`py -3 -X utf8 tools/ue/pkg_config.py --show` = CC・CC2 とも一覧に在る）。**pak に音が入ったかの確かめ（`tools/look/beta/pkg/run_pkg.sh` → `Saved/Cooked/Windows/XGear5/Content/XGear/Audio/CC2/` の数 = 53・`run_ship_witness.sh` で配る版の記録の行「第 2 段の音の資産を読んだ 37 / 37」）は未了**。docs/59 の C-359 に結果を書く。
- 描かないサーバーで音の行 0（形 A のサーバーのログ）。
- 監査役: 音の実装は見えだけ（規則・網で配る値に触っていない）= 道具（`xgear_net_audit.py` ✅）で足りる読み。③ の規則は監査済み。

## 8. UE 側（実装役が入れた物・`8a240107`）

- 口 `xgear.CCSfxSet`: **2 = 第 2 段（既定）/ 1 = 第 1 段 / 0 = 前の合成**。第 2 段の資産が無い音（芯の外の 41 個）は第 1 段で鳴る。第 2 段だけの音 5 個は口 1・0 では鳴らない。
- 資産 `/Game/XGear/Audio/CC2/<名前>`（版 = `_b`・`_c`）・取り込み `tools/ue/28_import_cc_sfx2.py`（content の列に入っている）・突合 `data/audio/cc_sfx_manifest2.json`。
- 新しい出来事（見えだけ・口 2 だけ）: 溜めの唸り（`xgear.CCSfxSpinGap` 0.6）・放電の尾（`xgear.CCSfxTailK` 1.6）・面に当たった（`xgear.CCSfxSurfGap` 0.125）・陰性対照 `xgear.CCSfxNewEv 0`。
- 聴き比べ `xgear.CCSoundAB`: 1・2 = 前の合成 → 第 1 段（前のまま）/ **3 = 芯の 37 個を「第 1 段 → 第 2 段（版 a）」の順**（先に鳴るのが第 1 段）/ 4 = 版 a → b → c。
- 🔴 設計（specs2）の版の数・揺らし・長さを変えたら `xgear_sfx_cpp.py` → ビルド（ready が `--check` で止める）。
