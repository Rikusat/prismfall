# title — CORE CONQUEST のタイトルの背景（Ric 2026-11-24 指示 9 = ゲームの中で撮った静止画 1 枚）

- `CC_TITLE_BG.jpg` = ハローベイスン（XGear_CCK_HaloB）を UE の中で撮った 1 枚（HUD なし・1600 × 900）。CC が撮った（Ric の原本ではない = 撮り直してよい）。
- 撮り方 = 框のリグ（置いたカメラ）: `py -3 tools/xgear_ready.py --field cc --map /Game/XGear/Maps/XGear_CCK_HaloB --skip-content --skip-build --lookdev --kill --lookdev-sec 55 --shots 50 --force-attack 0 --exec-extra "xgear.CCRig 8, xgear.CCHud 0, xgear.CCFrameOnly t1, xgear.CCFrameExtra t1/aerial/-120/-260/45/65/-9/72"`（Git Bash は先頭に `MSYS_NO_PATHCONV=1`）→ `Saved/Screenshots/XGearAuto/frame_*_t1.png`。
- 🔴 2026-11-25 撮り直し（docs/80 13.20 = 雲に浮かぶフィールド: 遠景の山なし・中距離の台地 × 2.0・結晶の根元の荒い岩）: 同じ框（ttl）を `tools/look/beta/board/f1_cap.sh` の A（新しい既定）で撮った枚（`f1_rock1/frame_87_ttl_A.png` → JPEG 92）。前の絵は git の履歴（`e480e3f` の版）。前と同じカメラか = 前の状態（`xgear.CCRidgeHide 0`・`xgear.CCMesaFar 0`・`xgear.LB 32767`）で撮った枚と前の絵の差 = 空の帯 0.68・全体 3.83（動く機体と雲の流れの分）。
- 🔴 2026-11-25 夜 撮り直し（Ric の判定 = 台地は案 2 = 距離 × 2.8）: 同じ框（ttl）を `f1_cap.sh mesa2` の A で撮った枚（`f2_mesa2/frame_*_ttl_A.png`）。前（案 1）との並べ = `assets/preview/CC/P10_12_title_bg_plan1_plan2.jpg`。
- 置いたら: ready が `tools/ui/xgear_ui_prep.py`（→ `_game/T_CC_TitleBG.jpg`）と content 25（→ `/Game/XGear/UI/CC/T_CC_TitleBG`）を回す。
- 入口の画面（タイトル・試合の用意・設定）の間は世界を描かない（= この絵だけ）。絵が無ければ暗い地で、世界も描いたまま。
