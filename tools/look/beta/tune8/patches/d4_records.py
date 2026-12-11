# -*- coding: utf-8 -*-
# tune8 の締めの記録: STATE.md の末尾・HANDOFF.md の頭（現在地）・tools/look/beta/board/GATES.md の末尾。行を足すだけ。
import io
import os

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", ".."))


def rd(rel):
    return io.open(os.path.join(ROOT, rel), encoding="utf-8", newline="").read()


def wr(rel, s):
    io.open(os.path.join(ROOT, rel), "w", encoding="utf-8", newline="").write(s)


rel = "tools/look/beta/tune8/STATE.md"
s = rd(rel)
NL = "\r\n" if "\r\n" in s else "\n"
add = """
## [T8-締め] 2026-12-12 04:40 の時点（最後のビルド = t8_f2・content 25 = t8_c25a）

- 網の監査 = `tools/look/cc_final/net_audit_tune8.md`（新しい役 =「このまま通してよい」・直しの読み直しも同じ）。直し = `patches/c1_audit.py`・`c2_comment.py`・`d2_net_docs.py`（docs/86 N-14・台帳の注）。
- 証人のラン（スタンドアロンでない世界で口を入れる）= `C:/xgear_tools/tune8/net_wit_a`（クライアントに歯止めの行 1・「入」0）。🔴 この shell の grep は 4 バイトの字（🔴）に当たらない = 行を探す字に絵文字を入れない。
- 最後のビルドのゲート（口は切）: 網の道具 ✅・同じ種 8 本（t8f_*）= z3 と同じ・入口 16 / 16・導線 44 / 44・形 A 3 / 3・チームの撃破 15 / 15・出荷のコンパイル 成功・盤面 B 12 / 12（最小 87.0）・暗闇に固定 12 / 12（最小 82.0・tune7 = 86.0）・盤面 A 14 / 14（最小 122.0・tune7 = 131.0）。
- 画素の框を最後のビルドで撮り直した（`C:/xgear_tools/tune8/freeze_t8f2`）= 段 A の枚との差 最大 2.7%（自機の浮き沈み）。🔴 基準の登録はしていない（Ric が決める = 報告 §0 の 1）。
- メモリの門 = 61 回 打って全部通った。tune8 のジョブの間 = 空きの中央 2,722 MB・2 GB を切った秒 7.4%・最小 600 MB。
- 報告 = `REPORT_tune8.md`（Ric が決めること 11）・RUNBOOK BP89〜BP98。**Ric の判定待ち**。
"""
wr(rel, s.rstrip("\r\n") + NL + add.replace("\n", NL))

rel = "HANDOFF.md"
s = rd(rel)
NL = "\r\n" if "\r\n" in s else "\n"
a = "> Last updated: **"
assert s.count(a) == 1
s = s.replace(a, "> Last updated: **2026-12-12 未明（tune8 = HUD の直し 3 つと操作の試作の 2 回目 = 済んで止まった・`tools/look/beta/tune8/REPORT_tune8.md`）** / 前: **", 1)
b = "> 🔴 **現在地（2026-12-11 夜 / tune7 = HUD の直し（段 A）と操作の試作（段 B）"
assert s.count(b) == 1
now = ("> 🔴 **現在地（2026-12-12 未明 / tune8 = HUD の直し 3 つ（段 A）と操作の試作の 2 回目（段 B）・Fable 5.2・枝 main・最後のビルド t8_f2・content 25 済み）**: Ric 2026-12-12 00:34 の判定の文 + 00:40 の追記"
       "（docs/94 の末尾）= 段 A（デフォルメの機体 v6 = `xgear.CCHudChibiVer 6`・復帰の輪の印 = 倒した敵のデフォルメの機体 + 敵の色の枠 = `xgear.CCHud3Killer 2`・カメラを上げた視点を全ロールの既定に = `xgear.CCCamUpSet 1`・H = 視点の切り替え・"
       "確認部屋の落とし口の練習は H → G〔仮〕）と段 B（`xgear.CCProto 1` の既定の組 = 3 = 強い組の浮きと滑り + 今の操作の速さと加速 + 押す力が速さに応じて強くなる + 速さの上限・組 4・5・`xgear.CCProtoSet 1` = tune7 の既定）はゲートまで済み。"
       "**Ric の判定待ち**（報告 = `tools/look/beta/tune8/REPORT_tune8.md` §0 = 決めること 11・確認部屋 = RUNBOOK BP89〜BP98）。"
       "🔴 **画素の基準は登録できていない**（`tools/xgear_cc_freeze.py --register` が断る = 白飛びの芯 1.89% > 決まり 1.5%・tune8 の変更ではない）= Ric が線を決めてから `--register --dir C:/xgear_tools/tune8/freeze_t8f2`（その前に最後のビルドで撮り直す）。"
       "🔴 「Space の長押しで定期的にブースト」は今の操作にも試作にも見つからず、作っていない。🔴 ビルドと UE のジョブの前に `py -3 -X utf8 tools/look/beta/tune8/scripts/mem_gate.py`（Ric 2026-12-12 00:40・線の根拠は報告の頭）。"
       "見張り = `C:/xgear_tools/monitor/20261212_t8`（止める = stop の空のファイル）。途中の状態 = `tools/look/beta/tune8/STATE.md`。")
s = s.replace(b, now + NL + ">" + NL + b, 1)
wr(rel, s)

rel = "tools/look/beta/board/GATES.md"
s = rd(rel)
NL = "\r\n" if "\r\n" in s else "\n"
add = """
🔴 2026-12-12（tune8 = docs/94 の末尾・報告 `tools/look/beta/tune8/REPORT_tune8.md`）:
- 🔴 **ビルドと UE のジョブの前にメモリの門**（Ric 2026-12-12 00:40）= `py -3 -X utf8 tools/look/beta/tune8/scripts/mem_gate.py <札>`（UE 0 個・空き ≥ 4,500 MB・コミットの余り ≥ 9,000 MB・C: ≥ 12 GB。破れたら起こさずに止まって報告）。撮るリグ `tune8/scripts/t8_proto_shot.sh`・`t8_match_shot.sh` は中で打つ。ジョブの間の空きは 2 GB を切る事が在る（tune7 15.9%・tune8 7.4% の秒）= ジョブの間の値は線にしない。
- 同じ種の基準は替わっていない（z3_det_*）。最後のビルド t8_f2 = 8 本（t8f_*）とも同じ。閉じのゲート = 報告 §D。
- **カメラの既定を変えた時**（`xgear.CCCamUpSet`・上げ幅）= 上げ幅ごとの「照準の下の端から船体の上端までの空き」を枚で測る: `bash tools/look/beta/tune8/scripts/t8_proto_shot.sh <札> <役> <絶対パス>/tools/look/beta/tune8/scripts/cam_meas.txt 34 "xgear.CCIdleFwd 0, xgear.CCFxSet 0" 10` → `py -3 -X utf8 tools/look/beta/tune8/scripts/t8_cam_gap.py C:/xgear_tools/tune8/proto_<札>`（自機を消した枚との差で船体の画素を取る・機体の浮き沈みで ±8 画素 揺れる）。H の切り替え = `view_h.txt`。画素の基準は、自機の後ろから撮る框（10 枚）が動く。
- 🔴 **役の台本（xgear.CCRoleScriptFile）は HUD が回す** = 台本の中で `xgear.CCHud 0` を打つと、その後の行が読まれない。
- **復帰の輪の印・輪の中の印を触った時** = 決まった場面で撮る: `bash tools/look/beta/tune5/scripts/hud_shot.sh <札> <絶対パス>/tools/look/beta/tune8/scripts/ring_kill.txt 26 "xgear.CCFxSet 0, xgear.CCTeamColor 1"`（撮るリグの命令 `killme` = 置いた敵が自機を倒した事にする）。bot の試合の枚だけでは、近い敵が輪の中に居る瞬間が写るとは限らない（tune7 はそれで見落とした）。
- **画素の基準（`tools/xgear_cc_freeze.py`）**: `--register` は「見えの決まり」（白飛びの芯 ≤ 1.5% ほか）を満たさない枚を断る。2026-12-12 の時点で白飛びの芯 = 1.89%（カメラに依らない框でも 2.1〜2.2%）= 登録できていない（Ric が線を決める）。命令を 1 つ足して撮る = `py -3 -X utf8 tools/look/beta/tune8/scripts/freeze_cap_extra.py "<命令>"`（前の枚を上書きする = 先に別のフォルダへ写す）。
- **運動の試作の組を足した時** = 口は切で同じ種 8 本 + 速さの表 `speed5.txt` → `t8_speed_table.py`・縁 `edges2.txt`・移る場面 `handoff.txt`・グラフ `t8_push_graph.py`（線 = 式の写し・丸 = 記録の行 = 丸が線に乗る事）。スタンドアロンでない世界の証人 = `bash tools/look/beta/tune8/scripts/net_proto_witness.sh <札>`。
- 🔴 この shell の grep は 4 バイトの字（🔴 など）に当たらない = 行を数える・探す字に絵文字を入れない（数は Python で）。
"""
wr(rel, s.rstrip("\r\n") + NL + add.replace("\n", NL))
print("d4 ok")
