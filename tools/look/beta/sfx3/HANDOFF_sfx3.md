# 引き継ぎ — 音の第 3 段（残りの音 46 個 + 芯の練り直し・docs/78 §5z-5・Ric 2026-11-29）

> 🔴 **締めの後は `docs/97_SFX_Record.md` を読む**（音の磨きは 2026-11-29 に第 3 段で締めた = この文書は作業中の記録）。

- 続ける役は、この文書 → `tools/look/c4h/STATE.md` の [SFX3-*] → `tools/look/beta/sfx3/CRITERIA3.md` の順に読む。報告 = `tools/look/beta/REPORT_beta_sfx3.md`（まだ）。
- 依頼の本文（Ric）= 会話の頭の貼り付け（0〜5・止まる所）。要点 = §1。

## 0. 今どこか（更新するたびに頭へ書く）

> 2026-11-29 07:35（Opus 5.5）: **全部済み = 報告して待つ（Ric の耳）**。報告 = `tools/look/beta/REPORT_beta_sfx3.md`。批評 2 ラウンドで止めた（ぶれ）→ 敵対役の指摘を全部扱った（`r2/adversary_fixes.md`）→ 一式の判定 0 → ビルド s3_build7 → 確かめ（`final/` = 8 分の録音・空の重ね替え・重さ 2 本・ゲート・pak）。聴く用 = `assets/audio/cc/listen/stage3/`（173 個・作り直した）・RUNBOOK の BF 群（BF10 = 耳で決める 5 つ）。走らせかけの UE のジョブ = 無し。
> 次に来る物（Ric の判定の後）: 戻したい音は `xgear.CCSfxSet 2` ↔ `3` と候補 A・B・C / 基準 v4 の候補（`r1/fixes.md` §4・`r2/adversary_fixes.md` §5）/ ゲームスレッド +0.24 ms の出どころ（Insights で測る）。

> 2026-11-29 05:00（Opus 5.5）: 批評 第 1 ラウンド = 済み（A 8.05・B 8.56・C 7.65 = 3 体 8.09・陰性対照 全部・誤り 0・`r1/critics_summary.md`）→ 上位 5 件の直し（`r1/fixes.md` = 拠点の割り当て〔C++〕・大事な音の小スピーカーの余り・知らせ 4 つの小スピーカー・W7 の余り〔ディフェンダーは 36 通り探して今が最良 = 変えない〕・負けの頭）→ 一式の判定 0（`r1/judge3_after.md`）・混ぜ直し 全部の線の内 → ビルド s3_build4 rc 0 → 短い試合 s3_cap1 で自分の側 → 中立 = cap_lost を確かめた（`r1/ue_cap.md`）。**今 = 批評 第 2 ラウンドの採点中**（`r2/packet`・種 201・材料に近い組の r_spec・r_env と継ぎ目を跨ぐ跳びと小スピーカーの後の大きさを足した・🔴 鍵 = `C:\xgear_tools\sfx3_keys\r2_key.json`・答え = Temp の `scratchpad\crit3_r2\<A|B|C>\out_<役>.md`）。UE はその間 回さない。🔴 `r1/work/patch_r1.py` は直しの前のコミット `5a9c7b35` から当てる（HEAD から当てると 2 度当たる）。

> 2026-11-29 04:10（Opus 5.5）: 2 = 済み（設計役 6 体が返った・64 音・一式の機械の判定 0 = r0/judge3.md・混ぜ直し 全部の線の内 = r0/remix3.md・ビルド s3_build3 = rc 0 = UE に 64 音・聴き比べ 6 で 64 組とも鳴った r0/ab6_ue.md・部屋を移ると切れる = 導線のラン・新しい出来事 4 つ = 短い試合 s3_ev で鳴った）。4 の聴く用 = 済み（listen/stage3・RUNBOOK の BF 群）。**今 = 批評 第 1 ラウンドの採点中**（r1/packet・種 101・🔴 鍵 = `C:\xgear_tools\sfx3_keys\r1_key.json`・答え = Temp の `scratchpad\crit3_r1\<A|B|C>\out_<役>.md`）。UE はその間 回さない。次 = 集計 → 鍵と答えをまとめてコミット → 上位 5 件を直す → r2。

> 2026-11-29 01:55（Opus 5.5）: 1 = 済み（基準 v3 を固定・報告 1 を出した・b2ed1068）。2 = 道具と UE の口が済み（s3_build1 = rc 0）・**設計役 6 体が作業中**（bridge・capnote・result_hud・state・amb・core3 = 返りは `tools/look/beta/sfx3/parts/<群>.md`・断片 `data/audio/specs3_parts/<群>.json`）。走らせかけの UE のジョブ = 無し。

## 1. 依頼の要点

- 第 2 段 = 合格（「まだ満点ではありませんが、第二段としてはひとまず合格」）・決めること 6 つ = 全部 CC の推し（docs/78 §5z-5）。
- 0 確かめ: 「盤面 B 12 / 0」= ゲートの要約 ok=12 ng=0 の写し = 12 / 12（STATE [SFX3-0]）。
- 1 新しい基準（作る前に固定・動かさない）= `CRITERIA3.md`（v2 + 穴 12 件 H1〜H12 + 雛形 H13 + C9 をスタンとドローン + 残り R1〜R10 + ループ L1〜L9 + 違いの表 §9）。
- 2 範囲: ① 残りの音（可動橋 = 倒れる・止まる・軋み / 拠点 = 刻み・取った・取られた・中立 / 環境 = 4 つの空・ランタン・雲海の風・結晶の鳴り = 空の時刻で滑らかに / HUD = 選ぶ・決める・戻る・秒読み・決着の帯 / ほか第 1 段のまま）② 芯の満点でない所（敵対役の直さない理由 11 件を v3 で読み直す・ドローンの C9・役の雛形）。世界観 = 結晶 澄んだ硬い / 光 柔らかい唸り / 石と橋 重く低い / HUD 短く小さく澄む・チームで変えない。
- 3 敵対的レビュー（第 2 段と同じ流れ・記憶の無い 3 体以上・目隠し・鍵は採点が終わるまでコミットしない・陰性 / 陽性対照・上位だけ直す・前と後の数・2 つの上がり幅が横ばいで止める・割れたらもう 1 回・ぶれ > 線なら書いて止めて耳で・最後に敵対役 1 体・どのモデルが採点したか）。
- 4 聴く用意: 聴き比べ「第 2 段 ↔ 第 3 段」を 1 組ずつ（= `xgear.CCSoundAB 6`）・🔴 前回の無音（口を入れたまま部屋を移った）の直しと RUNBOOK の 1 行ずつ・`assets/audio/cc/listen/stage3/`・環境音は `xgear.CCSkyT` と組。
- 5 確かめ: 8 分の試合の録音・重さ（ms・メモリ）・残すゲート全部・pak に新しい音が全部。
- 止まる所: 全部済んだら、基準の違い・ラウンドの表・敵対役の指摘と扱い・聴く順を揃えて報告して待つ。合否は Ric の耳。

## 2. 道具（全部 `tools/audio/`・UE なし）

```
設計をまとめる   py -3 -X utf8 tools/audio/xgear_sfx_merge3.py [--strict]          （断片 data/audio/specs3_parts/*.json → data/audio/cc_sfx_specs3.json）
書き出す         py -3 -X utf8 tools/audio/xgear_sfx_render3.py [--only a,b]        （pick → assets/audio/cc/new3/ + data/audio/cc_sfx_manifest3.json・--check・--selftest）
判定（一式）     py -3 -X utf8 tools/audio/xgear_sfx_judge3.py --md <r>/judge3.md --json <r>/judge3.json   （v3 の線 全部・--selftest = 陰性対照 6）
混ぜ直し         py -3 -X utf8 tools/audio/xgear_sfx_remix3.py C:/xgear_tools/meas/sfx_m8.log --md <r>/remix3.md --json <r>/remix3.json   （W11・W12・H3・H4）
C++ の名前の表   py -3 -X utf8 tools/audio/xgear_sfx_cpp.py                         （specs3 の行・版・揺らし・長さ・sky_mix を変えたら → ビルド）
UE へ            bash tools/look/beta/board/run_ready.sh <名前> --skip-pull --content 29 --no-launch --kill   （裏で起こして前景で py -3 -X utf8 tools/look/beta/wait_job.py <印> <ログ> 560）
批評の材料       py -3 -X utf8 tools/audio/xgear_sfx_packet3.py --round rN --seed <N01> --key-out C:/xgear_tools/sfx3_keys/rN_key.json --critic-model "Opus 5.5"
集計             py -3 -X utf8 tools/audio/xgear_sfx_critics.py --round rN --base sfx3 --dir tools/look/beta/sfx3/rN --key C:/xgear_tools/sfx3_keys/rN_key.json --md tools/look/beta/sfx3/rN/critics_summary.md
聴く用           py -3 -X utf8 tools/audio/xgear_sfx_listen3.py                    （→ assets/audio/cc/listen/stage3/・tools/look/beta/sfx3/final/event_table.md・sound_table.md）
診断（作る前）   py -3 -X utf8 tools/audio/xgear_sfx_diag3.py --md … --json …
```

- 設計役への手引き = `DESIGN_BRIEF3.md`・批評役への手引き = `CRITIC_BRIEF3.md`（敵対役の節つき = 材料の写しでは外す）。
- 🔴 設計役は `--cands` と `--out assets/audio/cc/new3_<群>` だけを使う（表 manifest3 は書かない）。最後の `render3`（--out なし）はまとめ役だけ。
- 🔴 judge3 の --cands は H11（録音の層の低音の割合）を見ない = render3 の候補の行の「録音 N（低音の X%）」が同じ数。一式の判定（--cands なし）は表から読む（第 2 段のままの芯の音も同じ設計から計算）。

## 3. UE の口（s3_build1・C++ = `tools/ue/cpp_src/XGear/XGearCCSound*.cpp`・`XGearCCHUD.cpp`）

- `xgear.CCSfxSet`: **3 = 第 3 段（既定）**→ 無い音は第 2 段 → 第 1 段 / 2 = 第 2 段（前の既定と同じ鳴り方）/ 1 / 0。資産 `/Game/XGear/Audio/CC3/<名前>`（版 `_b`・`_c`）・取り込み `tools/ue/29_import_cc_sfx3.py`（content の列・xgear_cache の宣言あり・pick の無い音は取り込まない）。
- 第 3 段だけの音 4 つ（名前の表の末尾 = 口 2 以下では鳴らさない）: `bridge_creak`（倒れている間・橋ごと・0.9〜2.5 秒・XGearCCSoundWorld）/ `cap_neutral`（持ち主 → −1・`xgear.CCSfxCapNeutral 0` で前の割り当て・XGearCCHUD）/ `amb_wind`（ループ・重み = sky_mix.wind_keys）/ `amb_crystal`（7〜16 秒ごと・`xgear.CCSfxCrystal 0` で切る）。
- 空の重ね替え = 等しい力（`xgear.CCSfxAmbEP` −1 = 口 3 で自動 / 1 / 0）。sky_mix の数 = 生成の XGearCCSoundGen.h（判定の L8 と同じ）。
- 聴き比べ: `xgear.CCSoundAB 6` = 第 3 段の音を 1 組ずつ（第 2 段の口の音 → 第 3 段・PageDown 次・PageUp 前・End もう一度・Home 最初・ループは 5 秒）。🔴 直し = 世界が替わったら切る（`xgear.CCSoundABAutoOff`・1 つ目の受け口 = 起動の -ExecCmds は切らない）/ 時計 = 機械の時計 / 聴き比べ中の字幕を左上に出し続ける / 大事な音の下げを外す / 口 5 でも第 2 段を読む（前は落としていた）。
- 記録の行: `[CC-SOUND] 音の第 3 段の表`・`第 3 段の音の資産を読んだ`・`第 3 段（口 …）`（LogCounts）・`[CC-SOUND-WORLD] … 橋 N（軋み M）`・`[CC-SOUND-AB] 世界が替わった = 聴き比べ … を切った`・`S3S 聴き比べ`。

## 4. 見つけた事（報告に書く）

- 第 1 段の昼・夕焼け・夜の環境音 = 平均のスペクトルの相関 0.9986〜0.9988（ほぼ同じ音）・今の UE の重ね替え = 振幅の直線 = 真ん中で 3.0 dB 沈む（L8 ① ✗）。
- 第 2 段の役の胴の重心 = 73〜91 Hz に集まる（サポート 76 Hz がディフェンダー 73 Hz と同じ低さ）・倍音の幅 0.81 dB = 同じ雛形（H13 ✗）。
- H11: 第 2 段の重い音の低音は録音の層からほぼ来ていない（hit_taken 0%・killed −1%・impact 5%・shot_assault 7%・kill 2%）= 自作の正弦の胴（敵対役 1-1）。
- 土台（今の一式を v3 で読む）= 不合格 156（音ごと 145・音どうし 11）= `diag/baseline_judge3.md`・混ぜ直し = `diag/baseline_remix3.md`（第 2 段で W11 138 / 138・H3 −16.6 dBFS）。

## 5. この後の手順

1. 設計役 6 体の返り → 各 `parts/<群>.md` を読む → `merge3 --strict` → `render3` → `judge3`（一式）→ 群をまたぐ線（C8・H10・R8・L7・L8・H13）の直し → `remix3`。
2. `xgear_sfx_cpp.py` → UE ビルド（content 29）→ 聴き比べ 6 と新しい出来事を UE で確かめる（短いラン）→ コミット + push。
3. 批評 第 1 ラウンド（packet3・種 101・記憶の無い 3 体 Opus 5.5）→ 集計 → 上位 5 件の直し → r2 …（止める決まり = CRITERIA3 §7-5）→ 敵対役 → 直し。
4. 聴く用（listen3）・RUNBOOK の BF 群（口を入れた直後の状態・鳴らない時の戻し方・CCSkyT と組）。
5. 確かめ: 8 分の試合（recstat2）・重さ A-B-A・ゲート全部（導線・形 A・同じ種 3 本・出荷・盤面 B・網の道具）・pak の CC3 の数。
6. 報告 `REPORT_beta_sfx3.md` → HANDOFF.md の頭 → STATE → コミット + push → 待つ。
