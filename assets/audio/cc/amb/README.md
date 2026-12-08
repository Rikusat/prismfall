# assets/audio/cc/amb — Ric が用意した環境音の原本（ElevenLabs Sound Effects v3）

- 置いた物（Ric 2026-12-09 05:35〜05:41 の追記・`Downloads/XGEAR_amb_v1.zip` から CC が写した・中身は変えていない）: 7 本・48 kHz / 16 bit / ステレオ・ループ用。
  - `XGEAR_amb_A1_sky_bed_1.wav` = 昼の土台（朝・昼・夕焼け）・20 秒
  - `XGEAR_amb_A6_night_bed_3.wav` = 夜の土台（5:00〜）・20 秒
  - `XGEAR_amb_A2_edge_updraft_1.wav` = 島の縁と落とし口の吹き上げ・10 秒
  - `XGEAR_amb_A3_bridge_wind_3.wav` = 可動橋の風・10 秒
  - `XGEAR_amb_A4_core_interior_2.wav`・`_3.wav` = コアの中の空気・各 15 秒
  - `XGEAR_amb_A5_crystal_hum_3.wav` = サブ拠点の結晶の鳴り・10 秒
- 出どころと許諾: ElevenLabs Sound Effects v3・Ric の有料プランで作成（商用に使える）。記録 = docs/97。
- ここは content の工程 27〜29・31 も資産の台帳（`tools/asset_ledger.py`）も読まない。取り込むのは環境音の工程（`tools/ue/32_import_cc_amb.py`）だけ = 表 `data/audio/cc_amb_manifest.json` の名指し。
- 原本は作り直せない物 = git に入れる（`.gitignore` の例外）。🔴 原本は加工しない。場所に置く音（A2・A3・A5）を 1 本（モノラル）にするのは取り込みの時（左の ch だけ = 足すと打ち消す・表に相関の数）。
