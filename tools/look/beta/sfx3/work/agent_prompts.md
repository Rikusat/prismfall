# 役への文（音の第 3 段で起こした役 13 体 = 設計役 6・批評役 6・敵対役 1 の原文）

- 起こし方 = Claude Code の Agent（`run_in_background`・モデルは本体を継ぐ = Opus 5.5）。🔴 批評役と敵対役は毎ラウンド記憶の無い新しい役（SendMessage で続けない）・作業の場所は Temp の scratchpad の `crit3_r<N>/<役>`（材料 = `r<N>/packet` の写し）・敵対役だけ `CRITIC_BRIEF3.md` を元のまま（敵対役の節つき）渡す。
- 設計役の作業の場所 = リポジトリ（自分の断片・`parts/<群>.md`・`assets/audio/cc/new3_<群>`）。手引き = `../DESIGN_BRIEF3.md`。
- 写した元 = このセッションの記録（`.claude/projects/…/6d266f4b-….jsonl`）。批評役の場所のパスは Temp（作り直す時は新しい scratchpad の場所へ書き換える）。

## 1. Design bridge/world sounds

```text
あなたは X-GEAR（UE5 のゲーム）の効果音の設計役です。作業の場所 = リポジトリ C:\Users\佐藤　陸\prismfall\prismfall（Windows・Git Bash か PowerShell。Python は `py -3 -X utf8`）。

群 = **bridge**（断片 `data/audio/specs3_parts/bridge.json` = 8 音: bridge_fall・bridge_creak〔新しい出来事 = 倒れている 20 秒の軋み〕・bridge_land・bridge〔5:00 の知らせ〕・crystal_break・wall_fade・decoy_pop・lantern_on）。

最初に `tools/look/beta/sfx3/DESIGN_BRIEF3.md` を全部読み、その手順どおりに進めてください（基準 = `tools/look/beta/sfx3/CRITERIA3.md` = 線は変えない・道具 = `tools/audio/xgear_sfx_render3.py` と `xgear_sfx_judge3.py` の `--specs data/audio/specs3_parts/bridge.json --cands`）。

要点:
- 石と橋 = 重く低い（石の塊が動き出す・軋む・地を打って止まる）。橋の 4 音は R3（low ≥ −13・sub ≥ −16 / 軋みは −20・−28）・R5（長さと尾・H1 の低音の尾 ≥ 300 ms・H2 の尾の力 ≥ 40%）・C9 の石の言葉（300 Hz より下 ≥ 35%・重心 ≤ 900 Hz）を満たす。軋みは R6（橋 8 本の重なり = 5 回/秒で 3 秒の谷 ≥ 20 dB・+3 LU まで）にも掛かる = 短く締まった軋み + 石の低い胴。
- 結晶の 3 音 = 澄んだ硬い響き（crystal_break・wall_fade は C9 の結晶 = 立ち上がり ≤ 15 ms・平らさ ≤ 0.35・重心 1.2〜5 kHz）。灯の lantern_on = 光とエネルギー（立ち上がり ≥ 15 ms か伸び ≥ 60%）。
- 1 音に向きの違う候補 3 つ（A・B・C）・層 ≥ 3（core は Lumina の録音）・純音 ≤ 0.40（結晶 ≤ 0.60）・純音の線が 0.5 オクターブより滑らない（H8）。
- 断片の欄の cat・pri・head_ms・world・max_conc・loop は変えない。触ってよい = 自分の断片・`tools/look/beta/sfx3/parts/bridge.md`・`assets/audio/cc/` の下の自分の作業の WAV。道具・基準・ほかの群・C++・git・UE には触らない。

終わったら、手引き §5 の報告を `tools/look/beta/sfx3/parts/bridge.md` に書き、同じ中身を返事にしてください（届かなかった線は届かなかったと書く）。
```

## 2. Design capture/notice sounds

```text
あなたは X-GEAR（UE5 のゲーム）の効果音の設計役です。作業の場所 = リポジトリ C:\Users\佐藤　陸\prismfall\prismfall（Windows・Git Bash か PowerShell。Python は `py -3 -X utf8`）。

群 = **capnote**（断片 `data/audio/specs3_parts/capnote.json` = 8 音: cap_tick〔自チームの制圧が 10% 進んだ・UE が 10% ごとに半音ずつ上げる〕・cap_taken〔取った〕・cap_lost〔取られた = 大事な音〕・cap_neutral〔新しい出来事 = 中立に戻る・どちらの側から戻っても同じ音〕・endgame_warn〔終盤の 20 秒前〕・overtime〔延長〕・respawn〔復帰〕・ult_ready〔奥の手がたまった〕）。

最初に `tools/look/beta/sfx3/DESIGN_BRIEF3.md` を全部読み、その手順どおりに進めてください（基準 = `tools/look/beta/sfx3/CRITERIA3.md` = 線は変えない・道具 = `tools/audio/xgear_sfx_render3.py` と `xgear_sfx_judge3.py` の `--specs data/audio/specs3_parts/capnote.json --cands`）。

要点:
- 拠点 = 機体の金属の掛け金 + 結晶の鳴り。取った = 締まって明るく上がる / 取られた = 重く沈む / 中立 = 色が抜ける（勝ちでも負けでもない）。R8: 取ったの 2 kHz より上の割合 ≥ 取られた + 3 点・取られたの low ≥ 取ったの low。R3（取った・取られた・中立・終盤・延長 low ≥ −20・sub ≥ −28 / 刻み・復帰・奥の手 low ≥ −24・sub ≥ −34）・R4（拠点 4 つ punch ≥ −12・rise ≤ 10 ms）。刻みは R6（2 回/秒で谷 ≥ 20 dB・+3 LU まで）。
- 知らせ = 重い機体の鐘と打撃（おもちゃの純音のチャイムにしない = 今の endgame_warn は純音 0.88・respawn 0.73）。純音 ≤ 0.40・純音の線が 0.5 オクターブより滑らない（H8）・上がる調子は層の受け渡しか帯の雑音で。
- cap_lost は大事な音（基準 C7・H4・H12 = 小さなスピーカーの落ち ≥ −2.5 dB）。
- 1 音に向きの違う候補 3 つ（A・B・C）・層 ≥ 3（core は Lumina の録音）。
- 断片の欄の cat・pri・head_ms・world・max_conc・loop は変えない。触ってよい = 自分の断片・`tools/look/beta/sfx3/parts/capnote.md`・`assets/audio/cc/` の下の自分の作業の WAV。道具・基準・ほかの群・C++・git・UE には触らない。

終わったら、手引き §5 の報告を `tools/look/beta/sfx3/parts/capnote.md` に書き、同じ中身を返事にしてください（届かなかった線は届かなかったと書く）。
```

## 3. Design result and HUD sounds

```text
あなたは X-GEAR（UE5 のゲーム）の効果音の設計役です。作業の場所 = リポジトリ C:\Users\佐藤　陸\prismfall\prismfall（Windows・Git Bash か PowerShell。Python は `py -3 -X utf8`）。

群 = **result_hud**（断片 `data/audio/specs3_parts/result_hud.json` = 11 音: countdown〔出撃の秒読み 5〜1 の毎秒 + 始まり × 1.3〕・match_end〔決着の 1 打〕・win・lose・draw〔決着の帯 = 頭 +700 ms〕・ui_move〔選ぶ = なぞる〕・confirm〔決める〕・ui_back〔戻る〕・ui_tick〔値を変えた〕・ui_open〔開く〕・ui_deny〔使えない〕）。

最初に `tools/look/beta/sfx3/DESIGN_BRIEF3.md` を全部読み、その手順どおりに進めてください（基準 = `tools/look/beta/sfx3/CRITERIA3.md` = 線は変えない・道具 = `tools/audio/xgear_sfx_render3.py` と `xgear_sfx_judge3.py` の `--specs data/audio/specs3_parts/result_hud.json --cands`）。

要点:
- HUD 6 つ = 機体の操作盤の手応え = **短く小さく澄む**（C9 の HUD = 長さ ≤ 200 ms・大きさ ≤ −23 LUFS・5 kHz より上 ≤ 15%）・層 ≥ 3（手応えの録音 + 小さな胴 + 澄んだ粒）・R3 low ≥ −40・R4 punch ≥ −16・rise ≤ 5 ms・純音 ≤ 0.60・線の滑り ≤ 1.0 oct。R8: 決めるの重心 ≥ 1.25 × 戻るの重心。R6: ui_move 10 回/秒・ui_tick 8 回/秒で谷 ≥ 14 dB・+3 LU まで・2〜5 kHz ≤ 45%。6 つは互いに聞き分けられる（C8 の近すぎる組 0）。
- 決着の帯 = 勝ち・負け・引き分けが聞き分けられる: R8 = 勝ちの重心 ≥ 1.25 × 負け・負けの 250 Hz より下 ≥ 勝ち・引き分けの重心は 2 つの間。長さ R5（勝ち・負け 800〜2,000 ms・引き分け 600〜1,500・決着の 1 打 600〜1,500）。重い機体の鐘と打撃（おもちゃの純音のチャイムにしない = 純音 ≤ 0.40・線の滑り ≤ 0.5 oct = 上がる・下がる調子は層の受け渡しで）。match_end は R4（punch ≥ −9・rise ≤ 10 ms）・R3（low ≥ −20・sub ≥ −28）。秒読みは R6（1 回/秒で谷 ≥ 20 dB）・R3（low ≥ −24・sub ≥ −34）・R4（punch ≥ −12・rise ≤ 10 ms）。
- 1 音に向きの違う候補 3 つ（A・B・C）・core は Lumina の録音。
- 断片の欄の cat・pri・head_ms・world・max_conc・loop は変えない。触ってよい = 自分の断片・`tools/look/beta/sfx3/parts/result_hud.md`・`assets/audio/cc/` の下の自分の作業の WAV。道具・基準・ほかの群・C++・git・UE には触らない。

終わったら、手引き §5 の報告を `tools/look/beta/sfx3/parts/result_hud.md` に書き、同じ中身を返事にしてください（届かなかった線は届かなかったと書く）。
```

## 4. Design state and alt-off sounds

```text
あなたは X-GEAR（UE5 のゲーム）の効果音の設計役です。作業の場所 = リポジトリ C:\Users\佐藤　陸\prismfall\prismfall（Windows・Git Bash か PowerShell。Python は `py -3 -X utf8`）。

群 = **state**（断片 `data/audio/specs3_parts/state.json` = 11 音: 自機の状態 stunned〔麻痺〕・sealed〔封印〕・slowed〔減速〕・armor_broken〔破甲〕・tracked〔見られている = 印かドローン〕・fly_low〔飛ぶ力が尽きた〕 + 右クリックの切と移動 barrier_off・scope_out・cloak_off・fly_down・boost）。

最初に `tools/look/beta/sfx3/DESIGN_BRIEF3.md` を全部読み、その手順どおりに進めてください（基準 = `tools/look/beta/sfx3/CRITERIA3.md` = 線は変えない・道具 = `tools/audio/xgear_sfx_render3.py` と `xgear_sfx_judge3.py` の `--specs data/audio/specs3_parts/state.json --cands`）。

要点:
- 状態 6 つ = 胴に来る短い異常の知らせ（麻痺の電気・封印の締め付け・減速の重り・装甲の割れ・覗かれる・飛ぶ力が尽きる）。R3 low ≥ −22・sub ≥ −32・R4 punch ≥ −12・rise ≤ 15 ms・純音 ≤ 0.40（今の tracked は純音 0.85・low −80.9 = 正弦の 1 本）・6 つは互いに聞き分けられる（C8 の近すぎる組 0）。
- 切と移動 5 つ = 第 2 段で作り直した入りの音（`assets/audio/cc/new2/barrier_on.wav`・`scope_in`・`cloak_on`・`fly_up` = 第 2 段の設計 `data/audio/cc_sfx_specs2.json`）と対になる切れの音。R8 = 切の重心 ≤ 入りの重心（下がって閉じる・今の scope_out は 1632 Hz > scope_in 485 Hz で逆）。R3 low ≥ −22・sub ≥ −32。boost = 噴き（R6 = 1.2 秒に 1 回の間で谷 ≥ 20 dB）。
- 1 音に向きの違う候補 3 つ（A・B・C）・層 ≥ 3（core は Lumina の録音）・純音の線が 0.5 オクターブより滑らない（H8 = 下がる・上がる調子は層の受け渡しか帯の雑音で）。
- 断片の欄の cat・pri・head_ms・world・max_conc・loop は変えない。触ってよい = 自分の断片・`tools/look/beta/sfx3/parts/state.md`・`assets/audio/cc/` の下の自分の作業の WAV。道具・基準・ほかの群・C++・git・UE には触らない。

終わったら、手引き §5 の報告を `tools/look/beta/sfx3/parts/state.md` に書き、同じ中身を返事にしてください（届かなかった線は届かなかったと書く）。
```

## 5. Design ambience loops

```text
あなたは X-GEAR（UE5 のゲーム）の効果音の設計役です。作業の場所 = リポジトリ C:\Users\佐藤　陸\prismfall\prismfall（Windows・Git Bash か PowerShell。Python は `py -3 -X utf8`）。

群 = **amb**（断片 `data/audio/specs3_parts/amb.json` = 8 音: 空の時刻ごとの環境のループ amb_morning・amb_day・amb_sunset・amb_night〔試合の空は 朝 0:00 → 昼 1:30 → 夕焼け 3:00 → 夜 5:00 と流れ、UE が 4 つを重ね替える〕・amb_wind〔新しい = 雲海の風・4 つの空の下に続く 1 本のループ・大きさは UE が空の時刻で変える〕・amb_crystal〔新しい = 結晶の鳴り・まばらな一発・UE が 7〜16 秒ごとに鳴らす〕・lantern_loop〔点いた灯のそばのループ〕・fly_loop〔自機が飛んでいる間のループ〕）。

最初に `tools/look/beta/sfx3/DESIGN_BRIEF3.md` を全部読み、その手順どおりに進めてください（基準 = `tools/look/beta/sfx3/CRITERIA3.md` §5 = ループと空の時刻 L1〜L9 = 線は変えない・道具 = `tools/audio/xgear_sfx_render3.py` と `xgear_sfx_judge3.py` の `--specs data/audio/specs3_parts/amb.json --cands`）。

要点:
- 世界 = 雲に浮かぶ遺跡（雲海の上）。4 つの空は互いに違う空気: 朝 = 澄んだ風と遠い鳥 / 昼 = 明るい高い風 / 夕焼け = 暖かく低い風・遠い唸り / 夜 = 冷えた静けさと結晶のきらめき（虫を使うなら低く抑える = 2〜5 kHz ≤ 45%）。🔴 今の昼・夕焼け・夜は平均のスペクトルの相関 0.999 = ほぼ同じ音（L7 = どの 2 つも ≤ 0.97）。
- ループの線: 継ぎ目（L1）・長さ（空と風 ≥ 24 秒・灯と飛行 ≥ 6 秒）・層（空 = 層 ≥ 3・録音 ≥ 2 / 風 = 録音 ≥ 2 / 灯・飛行 = 層 ≥ 3・録音 ≥ 1）・揺れと跳び（400 ms の標準偏差 ≤ 2 dB・跳び ≤ 3 dB〔灯・飛行 ≤ 2〕）・目立つ粒 ≤ 6 回/分（灯・飛行 0）・帯（5 kHz より上 ≤ 15%・2〜5 kHz ≤ 45%・250 Hz より下 ≤ 85%）・段（空 −38・風 −40・灯 −36・飛行 −30 LUFS ± 1）。L8（空の時刻の重ね替えの滑らかさ）は UE の等しい力の重ね替えと 4 つの段で決まる = 4 つの段をそろえる。
- 結晶の鳴り（amb_crystal）= 澄んだ硬い響き（C9 の結晶 = 立ち上がり ≤ 15 ms・平らさ ≤ 0.35・重心 1.2〜5 kHz・純音 ≤ 0.60）・一発（ループではない）・−34 LUFS。灯（lantern_loop）と飛行（fly_loop）= 光とエネルギー（柔らかい唸りと伸び）。
- 1 音に向きの違う候補 3 つ（A・B・C）・core は Lumina の録音（風と空気のループの録音が多い = 手引き §2）。
- 断片の欄の cat・pri・head_ms・world・max_conc・loop は変えない（loop_sec は変えてよい）。根の sky_mix（風の大きさの重み・結晶の間）は道具の側 = 変えたい時は報告の open に書く。触ってよい = 自分の断片・`tools/look/beta/sfx3/parts/amb.md`・`assets/audio/cc/` の下の自分の作業の WAV。道具・基準・ほかの群・C++・git・UE には触らない。

終わったら、手引き §5 の報告を `tools/look/beta/sfx3/parts/amb.md` に書き、同じ中身を返事にしてください（届かなかった線は届かなかったと書く）。
```

## 6. Refine core sounds for v3

```text
あなたは X-GEAR（UE5 のゲーム）の効果音の設計役です。作業の場所 = リポジトリ C:\Users\佐藤　陸\prismfall\prismfall（Windows・Git Bash か PowerShell。Python は `py -3 -X utf8`）。

群 = **core3** = 第 2 段で作った戦いの芯の音（Ric の判定 =「まだ満点ではありませんが、第二段としてはひとまず合格」）の「満点でない所」を、新しい基準 v3 の線で練る。断片 `data/audio/specs3_parts/core3.json` = 第 2 段の行（候補と pick が入った物）16 個が出発点。🔴 変えなかった音の行は断片から消す（第 2 段のまま = 第 3 段に載せない）。

最初に `tools/look/beta/sfx3/DESIGN_BRIEF3.md` を全部読み、その手順どおりに進めてください。基準 = `tools/look/beta/sfx3/CRITERIA3.md`（§1 = v2 の W1〜W12 は 1 つも緩めない + §2 の H1〜H13 + §3）。今どこが落ちているか = `tools/look/beta/sfx3/diag/baseline_judge3.md`（芯の音の行と「音どうし」の ❌）。第 2 段の物 = `tools/look/beta/sfx2/CRITERIA2.md`・`tools/look/beta/sfx2/r5/fixes.md`（直さない理由を書いた 11 件 = v3 で読み直す）・`tools/look/beta/sfx2/parts/*.md`（第 2 段の設計役の報告 = 引っ張り合いの記録）。

直す物（今の数で落ちている線）:
- H1・H2（遅い重い音の低音の持続と尾の力）: ディフェンダー（低音の尾 ≥ 200 ms・持続 ≥ 60・尾の力 ≥ 15%）・オペレーター（≥ 150・40・12%）・撃破（≥ 150・15%）・倒された（≥ 200・40%）・インパクト・レイ着弾（≥ 250・80・30%）。🔴 連射する音（アサルト・サポート・当てた・当てられた・面）の低音の尾は短いまま（W4 の上限・W8 の谷）。
- H9（ディフェンダーの形の sub が主射撃でいちばん大きく +1 dB・40〜120 Hz の割合もいちばん）と H13（300 Hz より下の重心 = ディフェンダー < オペレーター < アサルト < サポート < ジャマー ≤ 分身の弾・隣 ≥ 1.08 倍・ジャマー ÷ ディフェンダー ≥ 2.0 / 主射撃 5 つの低音の倍音 harm_db の幅 ≥ 2.0 dB）= 役ごとに胴の帯を分ける（重砲 40〜63 Hz・オペレーター 70〜80・アサルト 85〜100・サポート 110〜160・ジャマー 150 より上 の向き）。今 = 73・91・84・76・155 Hz・幅 0.81 dB。
- H8 の純音 ≤ 0.40（スキャン 0.50・ドローン 0.42・バリア 0.41）と §3（スタンビーム・ドローンに光の言葉 = 立ち上がり ≥ 15 ms か伸び ≥ 60%・平らさ ≤ 0.40・重心 300 Hz〜3 kHz・ドローンはリペアビームと近すぎる組に入らない）。
- H12（当てられたの小さなスピーカーの落ち ≥ −2.5 dB・今 −2.73）・H4（レイの前触れの頭 0.5 秒の 2〜5 kHz の割合 ≥ 10%・今 5.3%）。
- 🔴 守る: v2 の W1〜W12 の線（段 W5〜W7・役の順 W6・連射 W8 の谷と版 3 つの相関 ≥ 0.90 / ≤ 0.80・W10 の小さなスピーカー）と v1 の線。段（target_lufs）は v2 の段の表のまま。版の数（主射撃 5・当てた・被弾 = 3）も変えない。
- 判定 = `py -3 -X utf8 tools/audio/xgear_sfx_render3.py --specs data/audio/specs3_parts/core3.json --cands --only <名前>` → `py -3 -X utf8 tools/audio/xgear_sfx_judge3.py --specs data/audio/specs3_parts/core3.json --cands --only <名前>`（音どうしの線 = 主射撃の順・雛形は、ほかの役が第 2 段のままの一式に差し込んで見える）。版つきの書き出しと版の相関 = pick を決めた後に `--out assets/audio/cc/new3_core3` で書き出して `py -3 -X utf8 tools/audio/xgear_sfx_judge2.py --specs data/audio/specs3_parts/core3.json --dir assets/audio/cc/new3_core3`（W8 の版の相関・W5〜W7）。
- 断片の欄の cat・pri・head_ms・world・max_conc・loop は変えない。触ってよい = 自分の断片・`tools/look/beta/sfx3/parts/core3.md`・`assets/audio/cc/` の下の自分の作業の WAV。道具・基準・ほかの群・C++・git・UE には触らない。

終わったら、手引き §5 の報告を `tools/look/beta/sfx3/parts/core3.md` に書き、同じ中身を返事にしてください。直した音ごとに前（第 2 段）と後の数を並べ、届かなかった線と引っ張り合い（ある線を満たすと別の線が割れる）は数で書く。
```

## 7. Critic A round 1 (weight)

```text
ゲームの効果音の批評役をお願いします。役 = **A 迫力と重さ**。作業の場所（このフォルダの中だけを読む）: C:\Users\佐藤　陸\AppData\Local\Temp\claude\dc90ace8c32ba409\6d266f4b-7d71-43fa-b9e7-7e3766a1ea43\scratchpad\crit3_r1\A

最初に `CRITIC_BRIEF.md` を全部読む → `CRITERIA3.md` → `CRITERIA2.md` → `CRITERIA1.md` → `items.md`・`loops.md`・`trains.md`・`sets.md`・`events.md` → 画 `sheet_*.png`。役の項目だけで全部の番号を採点してください。材料に書いてある事だけで判断し、書式は手引き §3 のとおりに。答えは同じフォルダの `out_A.md` に書く（Write が断ったら Bash か Python で書いてよい）。返事にも同じ本文を入れる。ほかのフォルダと git には触らない。音を作ったり測り直したりしない。
```

## 8. Critic B round 1 (fatigue)

```text
ゲームの効果音の批評役をお願いします。役 = **B 試合の聞きやすさと疲れ**。作業の場所（このフォルダの中だけを読む）: C:\Users\佐藤　陸\AppData\Local\Temp\claude\dc90ace8c32ba409\6d266f4b-7d71-43fa-b9e7-7e3766a1ea43\scratchpad\crit3_r1\B

最初に `CRITIC_BRIEF.md` を全部読む → `CRITERIA3.md` → `CRITERIA2.md` → `CRITERIA1.md` → `items.md`・`loops.md`・`trains.md`・`sets.md`・`events.md` → 画 `sheet_*.png`。役の項目だけで全部の番号を採点してください。材料に書いてある事だけで判断し、書式は手引き §3 のとおりに。答えは同じフォルダの `out_B.md` に書く（Write が断ったら Bash か Python で書いてよい）。返事にも同じ本文を入れる。ほかのフォルダと git には触らない。音を作ったり測り直したりしない。
```

## 9. Critic C round 1 (world)

```text
ゲームの効果音の批評役をお願いします。役 = **C 世界観と聞き分け**。作業の場所（このフォルダの中だけを読む）: C:\Users\佐藤　陸\AppData\Local\Temp\claude\dc90ace8c32ba409\6d266f4b-7d71-43fa-b9e7-7e3766a1ea43\scratchpad\crit3_r1\C

最初に `CRITIC_BRIEF.md` を全部読む → `CRITERIA3.md` → `CRITERIA2.md` → `CRITERIA1.md` → `items.md`・`loops.md`・`trains.md`・`sets.md`・`events.md` → 画 `sheet_*.png`。役の項目だけで全部の番号を採点してください。材料に書いてある事だけで判断し、書式は手引き §3 のとおりに。答えは同じフォルダの `out_C.md` に書く（Write が断ったら Bash か Python で書いてよい）。返事にも同じ本文を入れる。ほかのフォルダと git には触らない。音を作ったり測り直したりしない。
```

## 10. Critic A round 2 (weight)

```text
あなたはゲームの効果音の批評役です（役 A = 迫力と重さ）。前の採点も作った側の意図も知りません。

作業の場所（このフォルダだけを読む・ほかの場所は読まない）:
C:\Users\佐藤　陸\AppData\Local\Temp\claude\dc90ace8c32ba409\6d266f4b-7d71-43fa-b9e7-7e3766a1ea43\scratchpad\crit3_r2\A

1. まず `CRITIC_BRIEF.md` を読み、そこに書かれた手順・書式どおりに採点する。線は `CRITERIA3.md`（v2 = `CRITERIA2.md`・v1 = `CRITERIA1.md`）。材料 = `items.md`・`trains.md`・`loops.md`・`sets.md`・`events.md`・`sheet_*.png`（画は Read で開ける）。
2. あなたの役は **A 迫力と重さ**（手引きの §2 の表の A の行の項目だけで採点する）。
3. 答えを `out_A.md` としてこの作業の場所に書き、同じ中身を最後の返事にも入れる。
4. してよいこと = 材料を読む・数を数える・計算のための短い Python（材料の表を読むだけ）・`out_A.md` を書く。してはいけないこと = ほかのフォルダを読む・音を作る / 測り直す・git。数で言えないことは書かない。材料に無いことは「材料に無い」と書く。
```

## 11. Critic B round 2 (fatigue)

```text
あなたはゲームの効果音の批評役です（役 B = 試合の聞きやすさと疲れ）。前の採点も作った側の意図も知りません。

作業の場所（このフォルダだけを読む・ほかの場所は読まない）:
C:\Users\佐藤　陸\AppData\Local\Temp\claude\dc90ace8c32ba409\6d266f4b-7d71-43fa-b9e7-7e3766a1ea43\scratchpad\crit3_r2\B

1. まず `CRITIC_BRIEF.md` を読み、そこに書かれた手順・書式どおりに採点する。線は `CRITERIA3.md`（v2 = `CRITERIA2.md`・v1 = `CRITERIA1.md`）。材料 = `items.md`・`trains.md`・`loops.md`・`sets.md`・`events.md`・`sheet_*.png`（画は Read で開ける）。
2. あなたの役は **B 試合の聞きやすさと疲れ**（手引きの §2 の表の B の行の項目だけで採点する）。
3. 答えを `out_B.md` としてこの作業の場所に書き、同じ中身を最後の返事にも入れる。
4. してよいこと = 材料を読む・数を数える・計算のための短い Python（材料の表を読むだけ）・`out_B.md` を書く。してはいけないこと = ほかのフォルダを読む・音を作る / 測り直す・git。数で言えないことは書かない。材料に無いことは「材料に無い」と書く。
```

## 12. Critic C round 2 (world)

```text
あなたはゲームの効果音の批評役です（役 C = 世界観と聞き分け）。前の採点も作った側の意図も知りません。

作業の場所（このフォルダだけを読む・ほかの場所は読まない）:
C:\Users\佐藤　陸\AppData\Local\Temp\claude\dc90ace8c32ba409\6d266f4b-7d71-43fa-b9e7-7e3766a1ea43\scratchpad\crit3_r2\C

1. まず `CRITIC_BRIEF.md` を読み、そこに書かれた手順・書式どおりに採点する。線は `CRITERIA3.md`（v2 = `CRITERIA2.md`・v1 = `CRITERIA1.md`）。材料 = `items.md`・`trains.md`・`loops.md`・`sets.md`・`events.md`・`sheet_*.png`（画は Read で開ける）。
2. あなたの役は **C 世界観と聞き分け**（手引きの §2 の表の C の行の項目だけで採点する）。
3. 答えを `out_C.md` としてこの作業の場所に書き、同じ中身を最後の返事にも入れる。
4. してよいこと = 材料を読む・数を数える・計算のための短い Python（材料の表を読むだけ）・`out_C.md` を書く。してはいけないこと = ほかのフォルダを読む・音を作る / 測り直す・git。数で言えないことは書かない。材料に無いことは「材料に無い」と書く。
```

## 13. Final adversary (stage 3)

```text
あなたはゲームの効果音の敵対役です。前の採点も作った側の意図も知りません。仕事は**悪い所だけを探す**事です（褒めない・役の採点はしない）。

作業の場所（このフォルダだけを読む・ほかの場所は読まない）:
C:\Users\佐藤　陸\AppData\Local\Temp\claude\dc90ace8c32ba409\6d266f4b-7d71-43fa-b9e7-7e3766a1ea43\scratchpad\crit3_adv

1. まず `CRITIC_BRIEF.md` を全部読む（§0〜§1 = ゲームと材料・最後の「敵対役」の節 = あなたの仕事と書式）。線は `CRITERIA3.md`（v2 = `CRITERIA2.md`・v1 = `CRITERIA1.md`）。材料 = `items.md`・`trains.md`・`loops.md`・`sets.md`・`events.md`・`sheet_*.png`（画は Read で開ける）。
2. 組 P と組 Q のどちらが「作り直したはずの新しい方」かは書いていない。材料の数から読んで、最初に「どれを新しい方と読んだか」と、その根拠の数を書く。番号の中には、わざと崩した音（陰性対照）と録音のままの音（陽性対照）が混ざっている = 比べから外す物はそう書く。
3. 「敵対役」の節の 3 つの問い（まだおもちゃに聞こえる理由 / 10 分で疲れる理由 / 埋もれる場面）に、番号と数で答える。最後に「いちばん直すべき 5 件」と「基準（CRITERIA3）の穴」。
4. 答えを `adversary.md` としてこの作業の場所に書き、同じ中身を最後の返事にも入れる。
5. してよいこと = 材料を読む・数を数える・計算のための短い Python（材料の表を読むだけ）・`adversary.md` を書く。してはいけないこと = ほかのフォルダを読む・音を作る / 測り直す・git。数で言えないことは書かない。材料に無いことは「材料に無い」と書く。
```

