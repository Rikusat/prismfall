# title — CORE CONQUEST のタイトルの背景（Ric 2026-11-24 指示 9 = ゲームの中で撮った静止画 1 枚）

- `CC_TITLE_BG.jpg` = ハローベイスン（XGear_CCK_HaloB）を UE の中で撮った 1 枚（HUD なし・1600 × 900）。CC が撮った（Ric の原本ではない = 撮り直してよい）。
- 撮り方 = 框のリグ（置いたカメラ）: `py -3 tools/xgear_ready.py --field cc --map /Game/XGear/Maps/XGear_CCK_HaloB --skip-content --skip-build --lookdev --kill --lookdev-sec 55 --shots 50 --force-attack 0 --exec-extra "xgear.CCRig 8, xgear.CCHud 0, xgear.CCFrameOnly t1, xgear.CCFrameExtra t1/aerial/-120/-260/45/65/-9/72"`（Git Bash は先頭に `MSYS_NO_PATHCONV=1`）→ `Saved/Screenshots/XGearAuto/frame_*_t1.png`。
- 置いたら: ready が `tools/ui/xgear_ui_prep.py`（→ `_game/T_CC_TitleBG.jpg`）と content 25（→ `/Game/XGear/UI/CC/T_CC_TitleBG`）を回す。
- 入口の画面（タイトル・試合の用意・設定）の間は世界を描かない（= この絵だけ）。絵が無ければ暗い地で、世界も描いたまま。
