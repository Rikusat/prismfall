# assets/audio/cc/voice — Ric が用意する声・アナウンスの原本（ElevenLabs ほか）

- 置く物（撃破のボイスアナウンス・Ric 2026-12-08 の追記 3 = 前の `XGEAR_kill_FrameDown_mix_1.wav` と 1 本だけの案から差し替え・48 kHz / 16 bit / mono・全体 0.70〜0.77 秒）: `XGEAR_kill_FrameDown_v2_TB_R1.wav`（朝と昼 = 試合の 0:00〜3:00）/ `XGEAR_kill_FrameDown_v2_TC_R1.wav`（夕焼け = 3:00〜5:00）/ `XGEAR_kill_FrameDown_v2_TA_R1.wav`（夜 = 5:00〜）。無い音が在る時は在る音で代わりに鳴らす・全部無ければ鳴らさない。
- ここは content の工程 27〜29（Lumina の音）も資産の台帳（`tools/asset_ledger.py` = `assets/audio/` を走査しない）も読まない = いつ置いてもビルドは止まらない。
- 取り込むのは声専用の工程（`tools/ue/31_import_cc_voice.py`）だけ = 表 `data/audio/cc_voice_manifest.json` に名前の在る物を名指しで読む。置かれていない間は「未着」と出して何も取り込まない（ゲームは鳴らさないだけ・落ちない）。
- 原本は作り直せない物 = 5 MiB 未満なら git に入れる（`.gitignore` の `assets/audio/**/*.wav` の例外）。出どころ・作った日・声の名前・許諾は表と docs/97 に書く。
- 🔴 連続キルの声 3 本（Ric 2026-12-09 07:36〜07:41・docs/78 §5z-22・ElevenLabs・声 = XGEAR AURA-01 Robotic・Multilingual v2・速さ 1.2）: `XGEAR_kill_x2_TwoFramesDown_K2A_1.wav`（2 キル）/ `XGEAR_kill_x3_ThreeFramesDown_K3A_2.wav`（3 キル）/ `XGEAR_kill_x4_FourFramesDown_K4C_2.wav`（4 キルから）。
- 🔴 撃破の音の型の部品 12 本（Ric 2026-12-09 07:47〜08:24・docs/78 §5z-23・ElevenLabs Sound Effects v3）: `XGEAR_kill_sfx_x{1〜4}_metal.wav`（金属音）/ `_celebrate_crystal.wav`（祝福 = 結晶の粒）/ `_celebrate_chord.wav`（祝福 = 和音）。
- 🔴 型の見本 4 本 `XGEAR_kill_template_ref_x{1〜4}_dry.wav` = ゲームでは鳴らさない（表に入れない = 取り込まない）。ゲームの中で組んだ型の間と音量の比を比べる物差し（読んだ値 = 金属音 × 1.000 が 0 ms・声 × 1.000 と祝福が 800 ms・結晶 × 0.377 / 0.492 / 0.516 / 0.523・和音 × 0.321 / 0.418 / 0.439 / 0.444 = 1〜4 キル・残り −97 dB）。
