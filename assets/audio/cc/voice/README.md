# assets/audio/cc/voice — Ric が用意する声・アナウンスの原本（ElevenLabs ほか）

- 置く物: `XGEAR_kill_FrameDown_v2_TB_R1.wav`（撃破のボイスアナウンス・48 kHz / 16 bit / mono・全体 0.77 秒・Ric 2026-12-08 15:22 = 前の `XGEAR_kill_FrameDown_mix_1.wav` から差し替え）。
- ここは content の工程 27〜29（Lumina の音）も資産の台帳（`tools/asset_ledger.py` = `assets/audio/` を走査しない）も読まない = いつ置いてもビルドは止まらない。
- 取り込むのは声専用の工程（`tools/ue/31_import_cc_voice.py`）だけ = 表 `data/audio/cc_voice_manifest.json` に名前の在る物を名指しで読む。置かれていない間は「未着」と出して何も取り込まない（ゲームは鳴らさないだけ・落ちない）。
- 原本は作り直せない物 = 5 MiB 未満なら git に入れる（`.gitignore` の `assets/audio/**/*.wav` の例外）。出どころ・作った日・声の名前・許諾は表と docs/97 に書く。
