# STATE — RI1 段 5c（秒読みの間の直し + 一覧 + 基準の取り直しの用意）

> 続きをする人は、この紙 → `DESIGN_ri1.md` §16.21 → `REPORT_ri1_s5c.md` の順に読む。依頼の原文 = Rb 2026-12-27「RI1 段 5c」+ その追記（する順 = B → C → A・設計は作る前に記憶の無い新しい監査役へ・実装の監査で 2 巡しても破りが残る時は A の差分を戻して止まる・使用枠が切れたら 1. Stop and wait）。
> 走っているモデル = Opus 5.6・相談役なし。置き場 = `D:/xgear_tools/ri1s5c/`（台本 `dev/`）。

## いま（2026-12-27 20:55）
- 最後に通ったビルド = **s5b_d1**（C++ = 9f8a4a00・`xgear.CCRi` の既定 63）。この回のビルド = まだ 0 回。UE は動いていない。
- **B ✅**（一覧 = `REPORT_ri1_s5c.md` §4-B・画 `assets/preview/CC/ri1_s5c_shards.jpg`・`ri1_s5c_weak.jpg`）。
- **C の用意 ✅**（台本 = `scripts/s5c_rebase.sh`・`s5c_rebase_read.py`・`s5c_rule.sh`・RUNBOOK の古い行）。空回し = A の後のビルドで 1 回・登録はしない。
- **A**: 直す前の画 ✅（`shot_pre0〜2`・ビルド s5b_d1）→ 設計 §16.21 ✅（d8a2feb2）→ 設計の監査 = 走行中（返りは `tools/look/cc_final/net_audit_ri1_s5c_design.md` に保存する）→ 直しの台本 = 用意済み・まだ本物に当てていない:
  - `dev/p_a1.py`（C++ 10 ファイル）・`dev/p_net1.py`（網の道具 + 自己試験の並列）・`dev/p_doc1.py`（台帳 5 か所 + docs/86）。どれもリポジトリの根で `py -3 -X utf8 <台本> [--dry]`。C++ と台帳・docs/86・網の道具は同じコミットで入れる。
  - 写し（`try1`・`try2`）で確かめた事 = 網の道具 ✅ 全部の行が線の内・自己試験 166 / 166 ✅（95 秒・前は約 30 分）。
  - 読み取り役 = `tools/net/xgear_rdm_pre_check.py`（直す前のログで 7 行 ❌ = 狙いどおり）・並べる台本 = `scripts/s5c_pre_pair.py`。

## 次にする事（順）
1. 監査の返り → §16.21 を直してコミット（口の名前 = `xgear.CCPreGate` ビット 1 = 買う / 2 = スコープ・`DealBits(int32 B5, int32 BTune, int32 Ri)`・G8 の字 = 口 0 ではスコープは前から入らない・G9 の陰性対照 `xgear.CCPreGate 1`）。
2. 台本 3 つを当てる → `bash dev/bld.sh s5c_a1` → コミット → **最初のゲート = 口 0 の同じ種 8 本**（`g5c.sh s5c_a1 deto <g|j|l|m|n|o|p|q> z5 "xgear.CCRi 0"`）+ 既定のまま（`d63.sh s5c_a1 1 da`）。
3. 網の道具・自己試験 → 実装の監査（新しい役）→ §16.21 G の 3〜10 → 直した後の画（札 post0〜2・`s5c_pre_pair.py pre post …`）。
4. C の空回し → 口 0 を明示する道具の行 → RUNBOOK の BP256〜BP258（`dev/p_rb1.py`）と窓の確かめ → 締め（`_archive`・報告・HANDOFF・台帳・記憶）→ 止まる。
