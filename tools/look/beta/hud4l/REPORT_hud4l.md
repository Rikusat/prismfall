# HUD4l の報告（書きかけ）

（結論・推しで進めた物・Ric が決めること・確認部屋で見る順は、測り終えてから頭に書く）

## 0. 始める前（2026-12-19 10:10〜10:24）

- XGear5 と UnrealEditor = 0 個。
- 🔴 新しい決まり（Ric 2026-12-19）の確かめ: OBS の本体（obs64）と動画の編集のアプリ（Clipchamp）は動いていない。残っていた物 = OBS の録画の子のプロセス `obs-ffmpeg-mux.exe`（12-15 03:12 から・親は居ない・5 秒の間の CPU 0）と、動画を見るアプリ（映画 & テレビ `Video.UI`・12-10 から・CPU 0）。どちらも「開いている OBS・動画の編集」ではない = 止めずに進めた（Ric の物は止めない）。測る前ごとに `scripts/env_snap.ps1` で、決まりの名前と CPU を使ったプロセスを控えた（`C:\xgear_tools\hud4l\env_*.txt`）。
- C: の空き 22.2〜23.3 GB（15 GB の線まで 7 GB 以上）。この版の見込み = §6。

## 1. Ric の物の受け取り

- docs/78（§5z-59）・docs/96（§6.4〜6.7）・docs/100（§10.5）をコミットした（3dc54644）。
- `C:\xgear_tools\incoming\ric_bp194_client_20261219.png` → `tools/look/beta/hud4k/img/ric_bp194_client_20261219.png`（2.8 MB・sha256 が元と同じ）。
- `incoming\XGEAR_HUD4_role_items_v1.zip` = そのまま（解いていない）。
- `C:\xgear_tools\ref_private\`（2 個）= git の中に同じ中身が無い事を確かめた（`git hash-object` の番号が、リポジトリの物の中に 0 個・名前も 0 個）。消さない置き場の守り（`tools/ue/pkg_guard.py`）に足した（selftest 断るはず 26・通すはず 15・外れ 0）。中の画は開いていない（守りの一覧の控えも、名前・大きさ・時刻だけ）。

## 5. 盤面 B の 88 → 80 fps の切り分け

- 同じビルド（HUD4k の最後 = build_k3・開発の版の dll 12-19 04:06）のまま、他のアプリを閉じた状態で盤面 B を 1 本（ゲートの表に混ぜない・UE のログを残した = `C:\xgear_tools\hud4l\cckiso_k3_keep`）= **12 行 ✅・最小 88.0 fps**（窓 43・中央 99・平均 100.1・最大 121）。
- 前の記録: HUD4c〜HUD4j の 8 本 = 最小 88〜89 fps（HUD4i の 37 fps = 測る版が開いたままの回・C-398）/ HUD4k = 80.0 fps（OBS と動画の編集が開いたままの回）。
- 名指し: **80.0 fps の元は、測った時に開いていたアプリ**（コードは同じ・アプリを閉じたら 88.0 に戻った）。OBS と動画の編集のどちらかは分けていない（Ric の決まり = 開いたまま測らない）。

## 6. DIST1 への申し送り（この版では直さない・台帳 C-408・C-409）

- **配る版から外す物の一覧（C-408・新しく作った）**: `xgear.CCKillTestFrom`・`xgear.CCKillTestNear`。今の製品の版の exe（`hud4k\stage_dist`・`hud4k\stage`）の中の字の数 = 0（開発の版の dll には在る = `#if !UE_BUILD_SHIPPING` の中）。DIST1 で、配る版の exe の字の数を梱包の中身のゲート (a) の行にする・口を消すか残すかを決める（RUNBOOK の BP194・BP197 が使う）。同じ形の物（参考）= 撮る口のそろえ `xgear.CCShotJitter`・`xgear.CCShotJitterDF` は配る版の exe にも字が在る（Cheat の印・既定は何もしない）。
- **丸ごとの梱包のための空きの候補（C-409）**: 丸ごとの梱包は途中で 7〜9 GB 減る（HUD4k の見込み）= 今の 23 GB からだと 15 GB の線の近くまで下がる → 始める前に 5 GB 以上を空ける。数えた物 = `free_cands.txt`（読むだけ・固いリンクで守りの置き場と共有する分は「空く」に数えない）。

| 物 | 空く量 | 誰の物 |
|---|---|---|
| CC の作業の置き場 `C:\xgear_tools\board`（11-23 の撮りなど）| 28.3 GB | CC |
| 同 `ui`（11-23〜11-25）/ `vfx_m1`（12-07）/ `vfx_s1`（12-04）/ `hud4b`（12-16）| 14.4 / 10.5 / 9.4 / 8.0 GB | CC |
| 同 前の梱包 `pkg_ship`・`pkg_ship_old_*` 3 つ（11-29〜12-04）| 4.6 GB | CC |
| 同 ほかの CC の作業の置き場（tune5〜tune9・vfx・crit・map3d ほか）| 合わせて 約 45 GB | CC |
| UE のビルドの途中の物 `C:\UE\XGear5\Intermediate` | 6.8 GB | UE（消すとビルドが全部やり直し = 推しは消さない）|
| UE のエンジンの計算の控え `AppData\Local\UnrealEngine` | 8.6 GB | UE（消すと次の起動と梱包が長い = 推しは消さない）|
| UE の撮影の控え `_archive`（12-18・12-19 の分だけ）| 3.6 GB | CC（Ric の決まり = 消してよいのは 12-01〜12-17 = 今は 0）|
| `Downloads` / `Videos` / 動画の編集のアプリの置き場 | 10.0 / 6.6 / 6.4 GB | Ric |

  - 推し（消すのは Ric が選んでから）= CC の古い作業の置き場から 1〜2 個（例 `board` か `ui`）。🔴 古い REPORT が枚の道を指している置き場がある = 消す前に、Ric が見返す枚が無いかを Ric が見る。
