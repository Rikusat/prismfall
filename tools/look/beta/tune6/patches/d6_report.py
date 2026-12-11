# -*- coding: utf-8 -*-
# tune6 段 4・5 の記録の改め（批評の後の直し = ビルド t6_s4d・ゲートの取り直し・xgear.CCHud3 0 の確かめ・設計書 v2.1）。足す + 数の行の差し替え。
import io
import os

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", ".."))


def rd(rel):
    s = io.open(os.path.join(ROOT, rel), encoding="utf-8", newline="").read()
    return s, ("\r\n" if "\r\n" in s else "\n")


def wr(rel, s):
    io.open(os.path.join(ROOT, rel), "w", encoding="utf-8", newline="").write(s)


def rep(s, a, b):
    assert s.count(a) == 1, (a[:60], s.count(a))
    return s.replace(a, b)


# ---- REPORT ----
s, nl = rd("tools/look/beta/tune6/REPORT_tune6.md")
s = rep(s, "| ゲート（ビルド t6_s4c）| 網の道具 ✅・入口 16 / 16・導線 44 / 44・形 A 3 / 3・チームの撃破 15 / 15・出荷のコンパイル 成功・同じ種 8 本（t6e_*）とも基準 z3 と文字まで同じ・盤面 B 既定 12 / 12（最小 87.0 fps）・暗闇に固定 12 / 12（最小 85.0 fps）・盤面 A 14 / 14（最小 131.0 fps）| `C:/xgear_tools/board/gate_*_t6s4.*`・`t6s4_cck`・`t6s4_cc` |",
        "| ゲート（**最後のビルド t6_s4d** = 批評の後の直しを入れた版・全部取り直した）| 網の道具 ✅・入口 16 / 16・導線 44 / 44・形 A 3 / 3（クライアントに HUD3 の行 15・サーバー 0）・チームの撃破 15 / 15・出荷のコンパイル 成功・同じ種 8 本（t6f_*）とも基準 z3 と文字まで同じ・盤面 B 既定 12 / 12（最小 87.0 fps）・暗闇に固定 12 / 12（最小 85.0 fps）・盤面 A 14 / 14（最小 132.0 fps）| `C:/xgear_tools/board/gate_*_t6s4d.*`・`t6s4d_cck`・`t6s4d_cc`（1 つ前のビルド t6_s4c でも同じ段が全部通っている）|" + nl
        + "| 口で前の HUD 全体へ戻るか（`xgear.CCHud3 0`）| 前の HUD の確かめの道具が全部通った（自分のパネルの印・キルログ・A-B-A・丸・押し込み）・そのランの HUD3 の行 0 | `py -3 -X utf8 tools/ui/xgear_hud2_check.py C:/xgear_tools/tune5/hud_t6_old1`（台本 `t5_hud2.txt` + `xgear.CCHud3 0`）|")
s = rep(s, "- 🔴 批評で一番重い欠け（3 人とも）= **明るい白い床と結晶の上で、新しい HUD の細い線・復帰待ちの数字と輪・暗くした自分のパネルが沈む**。直しの案（未実装）= 復帰の輪と数字に暗い下敷き・倒れている間のパネルの暗い板は薄くしない・暗い板の既定を 0.60 より濃く（`xgear.CCHud3Back` で試せる）。",
        "- 🔴 批評で一番重い欠け（3 人とも）= **明るい白い床と結晶の上で、新しい HUD の細い線・復帰待ちの数字と輪・暗くした自分のパネルが沈む**。"
        "→ **直した（ビルド t6_s4d）**: 復帰の輪の内側に暗い円 + 輪の下に暗い縁（濃さは `xgear.CCHud3Back` に比例・0 で敷かない）/ 倒れている間のパネルと味方の行は色だけ暗くして、下の暗い板は薄くしない（前 = 全体を半透明 = 白い床の上で乳白色に見えた）。"
        "画 = `hud3/h3_respawn_pair.jpg`（同じ撃破の中の前の HUD と新しい HUD）。🔴 直した後の枚は目隠しの採点に掛けていない（採点は直す前の枚）。上の中央の細い線が白い空に沈む件は直していない = 暗い板の濃さ（`xgear.CCHud3Back`・既定 0.60 = 指示の値）を Ric が画で決める。")
s = rep(s, "- 青チーム・暗闇・復帰待ちの枚。", "- 青チーム・暗闇・復帰待ちの枚。直しの後（t6_s4d）の枚は 明るい場面の復帰待ち 1 組だけ（`h3_goal_compare.jpg`・`h3_old_new.jpg`・`h3_dark_dim.jpg` は 1 つ前のビルドの枚 = 復帰待ちの下敷きとパネルの暗さだけが違う）。")
s = rep(s, "- 板の中のはみ出しの監査（`tools/ui/xgear_ui_bleed_screen.py`）= HUD3 の部品の箱を記録していないので **未測定**（前の HUD の群は「測っていない」と出るだけで落ちない）。",
        "- 板の中のはみ出しの監査（`tools/ui/xgear_ui_bleed_screen.py`）= HUD3 の部品の箱を記録していないので **未測定**。いつものゲート（入口・導線・形 A・チームの撃破）のログに「測っていない」「未測定」の行は 0 = いつものゲートは既定の HUD の箱を見ていない（前からそう）。")
s = rep(s, "- **`tools/look/beta/tune5/DESIGN_redeem.md`**（v2・432 行・正 = docs/100 §8）。", "- **`tools/look/beta/tune5/DESIGN_redeem.md`**（**v2.1**・正 = docs/100 §8・監査 1 回目の指摘を反映した版）。")
s = rep(s, "  - 網の設計は監査役に読ませた = `tools/look/beta/tune6/net_audit_redeem_design.md`。",
        "  - 網の設計は監査役に読ませた = `tools/look/beta/tune6/net_audit_redeem_design.md`（1 回目 = **直してから**: レリックの保有者を全員へ配る欄が、ジャマーの分身の真偽を敵に漏らす）。"
        "→ 設計書を v2.1 に直した（保有の印 = 機体の状態のビットを分身へ写す形・シールドが全部吸った時の門・長押しの決め・同じ回りの順・Gather の帳簿・コードの読みの直し 5 つ）。2 回目の返り = 同じファイルの末尾。" + nl
        + "  - 🔴 v2.1 で役が推しで既定にした物（どれも設計の中の口で戻せる・Ric の判定待ち = 設計書 §11 の 24〜34）: 透明の保有者の印 = 判定までは出さない / 分身が台座を通ると本体が取った事にする（規則が変わる）/ 長押しは本物の入力の刻みだけ数える。")
wr("tools/look/beta/tune6/REPORT_tune6.md", s)

# ---- STATE ----
s, nl = rd("tools/look/beta/tune6/STATE.md")
k = "## 次の 1 手"
i = s.index(k)
ST = [
    "## [T6-4b] 段 4 の締め（2026-12-11 13:50〜15:20・最後のビルド t6_s4d）",
    "",
    "- 批評の後の直し（`patches/s4c_hud3.py`）: 復帰の輪と数字の暗い下敷き・倒れている間のパネルと味方の行は色だけ暗く。画 = `hud3/h3_respawn_pair.jpg`。",
    "- `xgear.CCHud3 0` = 前の HUD の確かめの道具（`xgear_hud2_check.py`・ラン `hud_t6_old1`）が全部通った。",
    "- ゲート（t6_s4d・全部取り直し）: 網の道具 ✅・入口 16 / 16・導線 44 / 44・形 A 3 / 3・チームの撃破 15 / 15・出荷 成功・同じ種 8 本（t6f_*）= z3 と同じ・盤面 B 12 / 12（87.0）・暗闇に固定 12 / 12（85.0）・盤面 A 14 / 14（132.0）。",
    "- 設計書 `DESIGN_redeem.md` = v2.1（監査 1 回目の指摘を反映）。",
    "",
    k, "",
    "Ric の判定待ち（報告 `REPORT_tune6.md` §6・確認部屋 = RUNBOOK BP55〜BP71）。判定の後: 5 対 5 は 5 機用の編成（A·D·S·O·J）を作る段から / Redeem は段 R1（エナジーシールド）から（設計書 §11 の 🔴 の判定が先）/ 輪と暗闇は目隠しの採点をまだしていない。",
    "🔴 フリーズの見張り（task bvnww9r50）は止まったまま（起こし直していない = 指示が要る）。",
    "",
]
s = s[:i] + nl.join(ST)
wr("tools/look/beta/tune6/STATE.md", s)

# ---- HANDOFF ----
s, nl = rd("HANDOFF.md")
s = rep(s, "枝 main・最後のビルド t6_s4c・content 25 済み）**", "枝 main・最後のビルド t6_s4d・content 25 済み）**")
s = rep(s, "🔴 批評で出た欠け = 明るい床の上で復帰待ちの数字と輪が沈む（直していない）。", "批評で出た欠け（明るい床の上で復帰待ちの数字と輪が沈む）は直してゲートを取り直した。")
wr("HANDOFF.md", s)

# ---- RUNBOOK ----
s, nl = rd("RUNBOOK_Ric.md")
s = rep(s, "明るい床と白い結晶の前で、字と枠が沈まないか。濃すぎて盤面を隠さないか |", "明るい床と白い結晶の前で、字と枠が沈まないか。濃すぎて盤面を隠さないか。復帰待ちの輪の内側の暗い円もこの数に比例する |")
wr("RUNBOOK_Ric.md", s)

# ---- RESEARCH ----
s, nl = rd("tools/look/beta/tune5/RESEARCH_5v5.md")
s = rep(s, "## 3. 重さの見積もり（測った数 = 2026-12-11・ビルド t6_s4c = HUD の全刷新が入った版）", "## 3. 重さの見積もり（測った数 = 2026-12-11・HUD の全刷新が入った版。ゲートの段 = 最後のビルド t6_s4d・bot の試合 = 1 つ前のビルド t6_s4c）")
s = rep(s, "| 4 対 4（今の既定）| 盤面 B 既定 | **87.0**（12 / 12 段 ✅）| ゲート `t6s4_cck`（`C:/xgear_tools/t6s4_cck.done`）|", "| 4 対 4（今の既定）| 盤面 B 既定 | **87.0**（12 / 12 段 ✅）| ゲート `t6s4d_cck` |")
s = rep(s, "| 4 対 4（今の既定）| 盤面 B 暗闇に固定 | **85.0**（12 / 12 段 ✅）| ゲート `gate_fix_t6s4`（`C:/xgear_tools/board/gate_runs_cck_t6s4.txt`）|", "| 4 対 4（今の既定）| 盤面 B 暗闇に固定 | **85.0**（12 / 12 段 ✅）| ゲート `gate_fix_t6s4d`（`C:/xgear_tools/board/gate_runs_cck_t6s4d.txt`）|")
s = rep(s, "| 4 対 4（今の既定）| 盤面 A | **131.0**（14 / 14 段 ✅）| ゲート `t6s4_cc` |", "| 4 対 4（今の既定）| 盤面 A | **132.0**（14 / 14 段 ✅）| ゲート `t6s4d_cc` |")
wr("tools/look/beta/tune5/RESEARCH_5v5.md", s)
print("d6 ok")
