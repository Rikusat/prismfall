# REPORT — HUD4b（Ric 2026-12-15・docs/78 §5z-38・docs/94 §2.19〜2.21）

（要約・Ric が決めること・確認部屋で見る順は、全部の段が終わってから最初に書く）

## 0. 用意

### 0.1 C: の空き（Ric の許可 = docs/78 §5z-38 の 4）
| 消した物 | 置き場 | 大きさ | ファイル |
|---|---|---|---|
| UE の _archive | `C:/UE/XGear5/Saved/Screenshots/XGearAuto/_archive` | 14,091 MB | 8,198 |
| FilmShots | `C:/UE/XGear5/Saved/FilmShots` | 31,788 MB | 21,370 |
- C: の空き = 消す前 14.2 GB → 消した後 **59.0 GB**（記録 = `C:/xgear_tools/hud4/cleanup_20261215.txt`）。

### 0.2 xgear_tools の古いフォルダ（消していない・Ric が見る）
- 全 81 フォルダ・100.4 GB。一覧（名前・大きさ・ファイルの数・最後に使った日 = 中のファイルの最新の更新）= `C:/xgear_tools/hud4/xgear_tools_folders_20261215.md`。
- 大きい順 12:

| フォルダ | 大きさ | 最後に使った日 |
|---|---|---|
| board | 28.02 GB | 2026-12-15（今も使う = ゲートの記録）|
| ui | 14.35 GB | 2026-12-08 |
| vfx_m1 | 10.51 GB | 2026-12-07 |
| vfx_s1 | 9.42 GB | 2026-12-07 |
| tune7 | 4.55 GB | 2026-12-11 |
| vfx | 3.20 GB | 2026-11-23 |
| crit | 3.02 GB | 2026-11-21 |
| tune5 | 2.98 GB | 2026-12-12 |
| tune6 | 2.94 GB | 2026-12-11 |
| map3d | 2.63 GB | 2026-12-01 |
| tune9 | 2.48 GB | 2026-12-15 |
| tune8 | 1.85 GB | 2026-12-15 |
- 今も使う物（消すと止まる）: `board`（ゲートの記録の置き場）・`hud4` / `hud4b`（この作業）・`monitor`（見張り）・`incoming`（Ric の物）・`ffmpeg.exe`・`gate_job.sh` などの道具。

### 0.3 決め 6: 台帳の欠落 3 件（git で調べた・台帳は更新していない）
- 3 件とも**消えていない**。ディスクに在り、sha256 も台帳と同じ。
- いつ: 2026-12-11 10:58 のコミット `2e8d5e2b`（「Ric の物の取り込み（C:/xgear_tools/incoming から）: 照準と印 v5」）で、3 枚が **git に追跡された**（1.33 / 1.35 / 1.44 MB = 5 MiB 未満）。同じコミットで台帳（`data/binary_ledger.json`）にも 3 行が足された。
- なぜ「欠落」と出たか: 台帳の道具（`tools/asset_ledger.py --update`）は「追跡外 かつ 1 MiB 超」だけを数える = 追跡された 3 枚は数えに入らない → 前の台帳の 3 行が「ディスクに実体が無い」と出た（言い方が実際と違う = 実体は在る・git に在る）。
- 3 枚: `assets/ui/core_conquest/hud3/ref/XGEAR_HUD3_parts_sheet_src.png`・`hud_match_v5/ref/hud3_crosshair_v5_ingame_compare_20261211.jpg`・`hud_match_v5/ref/hud3_icons_recolor_compare_v4_20261211.png`。
- Ric が決めること（下）: 台帳から 3 行を外す（git が持つ）か、git から外して台帳に残すか。

### 0.4 決め 1: `xgear.CCHud4TeamTone` の既定 = 1（部品の青と赤）= 段 F の最初のビルドから。

### 0.5 Ric の確認の画 3 枚が無い
- `ric_review_hud4_20261215.png`・`z_hp.jpg`・`z_top.jpg` は `C:/xgear_tools/incoming` にもリポジトリにも無い → docs/94 §2.21 の数（ディレクターが Ric の画から測った数）で進めた。
