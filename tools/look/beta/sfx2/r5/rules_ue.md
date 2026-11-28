# UE に足した音の鳴らし方の口 4 つ = 試合で働くかの確かめ（z_build13・2026-11-28）

- ラン = `run_meas.sh z2_rules 175`（`xgear.CCMatch 1, xgear.CCPreSec 4, xgear.CCBots 1, xgear.CCBotSeed 1, xgear.CCBotPlayer 1, xgear.CCSoundLog 1, xgear.CCMatchSec 120, xgear.CCEndgameSec 80`・自機も bot = アサルト）。ログ = `C:/xgear_tools/meas/z2_rules.log`。
- 🔴 試合の終わりの集計の行は出ていない（120 秒の試合が終わり切る前にランが閉じた）= 下の数は全部 `[CC-SOUND-EV]` の出来事の行から数えた。

| 口（既定・0 で前の形）| 何を | 確かめ（出来事の行）|
|---|---|---|
| `xgear.CCSfxSpinAfterTail` 1.0 | 尾が鳴り始めてから 1 秒の内の撃ち始めには溜めの唸りを鳴らさない（敵対役 2-1）| 唸りの候補（前の弾から 0.6 秒以上あいた撃ち始め）23 回 = 尾の後 1 秒の内 5 回 → 唸り **0** / それ以外 18 回 → 唸り **18** |
| `xgear.CCSfxHitFast` 0.12・`xgear.CCSfxHitFastDb` −3 | 被弾・当てたが前の同じ音から 0.12 秒より短い間で続いたら −3 dB（敵対役 2-3・2-4 = 上限の速さで +4.3・+5.6 LU）| 被弾: 速い 5 回の平均の音量 = ほか 49 回より **−2.88 dB** / 当てた: 速い 49 回 = ほか 119 回より **−3.06 dB** |
| `xgear.CCSfxHitYield` 0.15 | 被弾から 0.15 秒の内に近い敵の奥の手か倒されたが鳴ったら、被弾を 50 ms で消す（敵対役 3-1・3-3 = 今の `xgear.CCSfxHitMerge` は奥の手が先の時だけ）| 「hit_taken 譲った」**6 回**（例: `t=112.242 impact・被弾から 0.000 秒` = 同じ刻み / `t=16.712 killed・0.131 秒`）|
| `xgear.CCSfxSurfGap` 0.25（前 0.125）| 面の着弾を 2 発に 1 発（敵対役 2-7）| 73 回・間の最小 **0.250 秒**・0.25 より短い間 0 |
| （第 2 ラウンドの口）`xgear.CCSfxTailCut` 0.04 | 撃ち直しで尾を消す | 「尾を消した」16 回 |

- 混ぜ直し（W11・W12）にも同じ 4 つを写した（`xgear_sfx_remix2.py` の `--surf-gap`・`--spin-after-tail`・`--hit-fast`・`--hit-yield`）= m8 の列で 速い連打で下げた 192・被弾を譲った 11。W11 138 / 138・W12 −22.1 dBFS（口なしの同じ音 = W12 は口の分だけ下がる）。
