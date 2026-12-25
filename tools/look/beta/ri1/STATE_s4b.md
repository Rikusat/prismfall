# RI1 段 4b の状態（途中で止まった時にここから続ける）

依頼 = Rb 2026-12-26 02:3x「RI1 段 4b(ストアの直し)」。報告 = `REPORT_ri1_s4b.md`。設計 = `DESIGN_ri1.md` §16.18。

## 今（2026-12-26）

- **A（C: を空ける）= 済み**。`C:\xgear_tools\vfx_s1` → `D:\xgear_tools\vfx_s1`（12,700 個・9.417 GiB・数と大きさと sha256 が同じ）。C: 22.06 → 29.91 GiB。記録 = `D:/xgear_tools/ri1s4b/dev/moved_*.txt`。
- **B の設計 = 書いた（§16.18）→ 設計の監査役が読んでいる**。返り = `tools/look/cc_final/net_audit_ri1_s4b_design.md`（まだ）。C++ は 1 行も変えていない（HEAD の C++ = 62e6749b = ビルド s4q）。
- **C（口 7 の通信量の元）= 道具だけ**。`tools/net/xgear_nprof.py`（エンジンのプロファイラのファイルを読む・自己試験 12 / 12）。本物のファイルではまだ試していない。ランは 0 本。
- 今の DLL = s4q（控え = `D:/xgear_tools/ri1s4b/dll_s4q/`・sha256 の頭 2a92613af5b9495d）。

## 次

1. 設計の監査の返りを保存して、直しを設計に入れる。
2. C: 前のビルド s3i（C++ = 5b5ebd76）を手元の枝で建てて DLL を控える → s3i 2 本 → s4q 4 本 → s3i 2 本（`D:/xgear_tools/ri1s4b/dev/c_run.sh`）→ 道具で山の中身を名指し。
3. B を作る（B-1〜B-6）→ 道具 → 実装の監査役 → ゲート。
4. 買う形で 2 本 → 確認部屋 3 行を窓で開く → 報告・読み替えの表 → `_archive` の片付け。

## 道具と置き場

- 台本 = `D:/xgear_tools/ri1s4b/dev/`（`bld.sh`・`rt.sh`・`sh.sh`・`netA.sh`・`w5.sh`・`cc.sh`・`c_run.sh`・`a_scan.py`・`a_links.py`・`a_move.py`）。リポジトリ = `tools/look/beta/ri1/scripts/s4b_build.sh`・`s4b_shot.sh`・`s4b_ritest.sh`・`g4b.sh`。
- 守る線 = 口 16 は既定で切・基準は取り直さない・段 5 のコードは書かない・試しの品 2 つは残す。
