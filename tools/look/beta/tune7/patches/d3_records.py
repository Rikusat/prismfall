# -*- coding: utf-8 -*-
# tune7 の締めの記録: STATE.md の末尾・HANDOFF.md の頭（現在地）・tools/look/beta/board/GATES.md の末尾。読むだけの物は変えない（行を足すだけ）。
import io
import os

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", ".."))


def rd(rel):
    return io.open(os.path.join(ROOT, rel), encoding="utf-8", newline="").read()


def wr(rel, s):
    io.open(os.path.join(ROOT, rel), "w", encoding="utf-8", newline="").write(s)


# ---- STATE ----
rel = "tools/look/beta/tune7/STATE.md"
s = rd(rel)
NL = "\r\n" if "\r\n" in s else "\n"
add = """
## [T7-締め] 2026-12-11 23:30 の時点（最後のビルド = t7_f4・content 25 = t7_c25c）

- 段 A・段 B のコードは全部コミット済み。デフォルメの機体 v5（2 層）= 既定（`xgear.CCHudChibiVer 5`）・v1 は残した。
- 見つけて直した物: 起動の直後に 3 つに割って伸ばす描きの端が潰れる（ブラシが仮の 32 × 32 の絵の大きさを控える）= `patches/a8b_slice_fix.py`。
- 最後のビルドの画: `hud/h3_goal_8c.jpg`・`chibi_places.jpg`・`chibi_5roles.jpg`・`chibi_assault_jammer.jpg`・`respawn_knobs.jpg`（`op_fix_compare.jpg` はビルド t7_a4 の枚のまま = その後 カメラと透かしのコードは触っていない）。
- 最後のビルドのゲート（口は切）: 網の道具 ✅・同じ種 8 本（t7g_*）= z3 と同じ・入口 16 / 16・導線 44 / 44・形 A 3 / 3・チームの撃破 15 / 15・出荷のコンパイル 成功・盤面 B 12 / 12（最小 87.0 fps）・暗闇に固定 12 / 12（最小 86.0 fps）・盤面 A 14 / 14（最小 131.0 fps）。
- 口ごとの戻りの画素 = ラン `hud_t7_rv2_red`・照準の中心 = ラン `hud_t7_v5d`（全部通った）・前の HUD = ラン `hud_t7_old4`（6 行中 5 行・1 行は板の 5 画素下の世界の画素 3 個）。
- 試作の本番のラン = `proto_f1`・`proto_f1l`（ビルド t7_f1 = 試作のコードは最後のビルドと同じ・その後の差分は HUD のファイルだけ）。
- 網の監査: 1 回目 =「直してから」→ 直した（b7）→ 2 回目（最後の差分）= `tools/look/cc_final/net_audit_tune7.md` の末尾。
- 報告 = `REPORT_tune7.md`・RUNBOOK BP72〜BP88。**Ric の判定待ち**。
- 取れていない物 = 報告 §G。
"""
wr(rel, s.rstrip("\r\n") + NL + add.replace("\n", NL))

# ---- HANDOFF ----
rel = "HANDOFF.md"
s = rd(rel)
NL = "\r\n" if "\r\n" in s else "\n"
a = "> Last updated: **"
assert s.count(a) == 1
s = s.replace(a, "> Last updated: **2026-12-11 夜（tune7 = HUD の直しと操作の試作 = 済んで止まった・`tools/look/beta/tune7/REPORT_tune7.md`）** / 前: **", 1)
b = "> 🔴 **現在地（2026-12-11 昼 / tune6 段 4・5"
assert s.count(b) == 1
now = ("> 🔴 **現在地（2026-12-11 夜 / tune7 = HUD の直し（段 A）と操作の試作（段 B）・Fable 5.2・枝 main・最後のビルド t7_f4・content 25 済み）**: Ric 2026-12-11 17:36 の文 + 追記 3 つ"
       "（docs/94 §2.14 の末尾・docs/78 §5z-33・docs/80 §13.25・docs/100 §8.7）= 段 A（枠 = 自チームの色・砂時計を外す・照準 0.175・左下のパネル・デフォルメの機体 v5 = 2 層・復帰の輪の印 = 倒した敵・"
       "オペレーターの対策の口 `xgear.CCOpFix`）と段 B（`xgear.CCProto 1` = 牛歩・Ctrl ブレーキ・Space 押しっぱなしのブースト・滑り・壁の跳ね返り・3 つの組・既定は切 = 同じ種 8 本一致）はゲートまで済み。"
       "**Ric の判定待ち**（報告 = `tools/look/beta/tune7/REPORT_tune7.md` §0 = 決めること 10 個・確認部屋 = RUNBOOK BP72〜BP88）。🔴 人の手での手触りは未確認。"
       "取れていない物 = 報告 §G（アサルト以外の速さ・動画・親 + 繋いだ人の形での歯止めの行・v5 の目隠しの採点 など）。材 `M_CC_HullHole` は git と content の列の外（③ を選んだら入れる）。"
       "画素の基準は登録していない。5 対 5 と Redeem は触っていない。途中の状態 = `tools/look/beta/tune7/STATE.md`。")
s = s.replace(b, now + NL + ">" + NL + b, 1)
wr(rel, s)

# ---- GATES ----
rel = "tools/look/beta/board/GATES.md"
s = rd(rel)
NL = "\r\n" if "\r\n" in s else "\n"
add = """
🔴 2026-12-11 夜（tune7 = docs/94 §2.14 の末尾・docs/78 §5z-33・報告 `tools/look/beta/tune7/REPORT_tune7.md`）:
- 同じ種の基準は替わっていない（z3_det_*）。最後のビルド t7_f4 = 8 本（t7g_*）とも同じ。閉じのゲート = 報告 §D。
- **試合中の HUD の口を足した・変えた時** = 同じランの中で口を 1 つずつ切り替えて、基準の枚との違う画素を箱ごとに数える: `bash tools/look/beta/tune5/scripts/hud_shot.sh <札> <絶対パス>/tools/look/beta/tune7/scripts/hud_revert.txt 34 "xgear.CCFxSet 0, xgear.CCTeamColor 2"` → `py -3 -X utf8 tools/look/beta/tune7/scripts/t7_revert_diff.py C:/xgear_tools/tune5/hud_<札>`（「基準へ戻した枚」の数 = 揺れの大きさ。狙った箱だけが それより 1 桁 大きい事）。
- **照準 v5 の大きさを変えた時** = 前の道具 `tools/ui/xgear_hud_match_check.py --v5` は、前の線の照準より小さい大きさでは偽の赤を出す → `bash tools/look/beta/tune5/scripts/hud_shot.sh <札> <絶対パス>/tools/look/beta/tune5/scripts/t5_hud.txt 70 "xgear.CCFxSet 0"` → `py -3 -X utf8 tools/look/beta/tune7/scripts/t7_xhair_pair.py C:/xgear_tools/tune5/hud_<札> --xh5=<大きさ>`（青の絵の枚と赤の絵の枚の差で中心とはみ出しを測る・陰性対照つき）。
- **前の HUD へ戻るか**（`xgear.CCHud3 0` + `tools/ui/xgear_hud2_check.py`）の ② キルログの行は、板の外 16 画素の帯の世界の画素（石の縁）の揺れで 1〜3 画素 出る事が在る（4 本中 2 本）= 🔴 が出たら、違う画素の位置を出して板から何画素 離れているかを見る（板の 5 画素下 = 世界）。
- **3 つに割って伸ばす描き（HUD の板の種類 3）を足した時** = 撮影の台本のラン（起動してすぐ HUD を描く）で端が潰れていないかを枚で見る。bot の試合のランだけでは出ない（絵の読み込みが先に終わる）。
- **運動の試作（`xgear.CCProto`）に触った時** = 口は切で同じ種 8 本 + 試作のラン `bash tools/look/beta/tune7/scripts/t7_proto_shot.sh <札> 0 <絶対パス>/tools/look/beta/tune7/scripts/proto_c.txt <秒> "xgear.CCProto 1" <間隔>` → `py -3 -X utf8 tools/look/beta/tune7/scripts/t7_proto_read.py C:/xgear_tools/tune7/proto_<札>`（速さ・横すべり・跳ね返り・降下の数の表）。形 A のゲートのログに `[CC-PROTO]` の行が 0 である事。
- デフォルメの機体の画を替えた時 = RUNBOOK BP88 → 並べる台本 `tools/look/beta/tune7/scripts/chibi_np5.txt`（`xgear.CCHudChibiSheet 1`）。
"""
wr(rel, s.rstrip("\r\n") + NL + add.replace("\n", NL))
print("d3 ok")
