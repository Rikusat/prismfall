# -*- coding: utf-8 -*-
"""β P3a の記録の直し（相談役の確かめ）: 古い数・足りない数・口の一覧。 py -3 -X utf8 tools/look/beta/board/docs_p3a_fix2.py"""
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))


def load(rel):
    raw = open(os.path.join(REPO, rel), "rb").read()
    return raw.decode("utf-8").replace("\r\n", "\n"), b"\r\n" in raw


def save(rel, s, crlf):
    open(os.path.join(REPO, rel), "wb").write((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))


def swap(s, a, b, n=1):
    if s.count(a) != n:
        raise SystemExit("錨 %d（期待 %d）: %s" % (s.count(a), n, a[:60]))
    return s.replace(a, b)


def line_swap(s, prefix, new):
    L = s.split("\n")
    idx = [i for i, ln in enumerate(L) if ln.startswith(prefix)]
    if len(idx) != 1:
        raise SystemExit("行の頭 %d 個: %s" % (len(idx), prefix))
    L[idx[0]] = new
    return "\n".join(L)


# ---- REPORT
rel = "tools/look/beta/REPORT_beta_P3a.md"
s, crlf = load(rel)
s = swap(s, "形 A の 6 本のうち 1 本で、", "形 A の 8 本のうち 1 本で、")
s = swap(s, "8. Ric が決めること = 5 つ（下）。", "8. Ric が決めること = 4 つ（下）。")
s = line_swap(s, "2. **味方の影の方式**",
              "2. **味方の影の方式** → 推し = **1**。1 = 手前に機体が重なる間は出さない（重さ = 揺れの内）/ 2 = 重なっても外側に影が残る（+0.19〜0.28 ms）。画 = `assets/preview/CC/P3A_7_allysil_fix.jpg`（今の版）。")
L = s.split("\n")
i5 = [i for i, ln in enumerate(L) if ln.startswith("5. **素材つきの版をどう進めるか**")]
assert len(i5) == 1
del L[i5[0]]
s = "\n".join(L)
s = swap(s, "- **素材つきの版（爆発のコマ送り・弾の尾・機体の部品）は既定に入れていない**。なぜ = 枚で見て、今の既定より良いと言えない。見る = `xgear.CCFxP1 23`。",
         "- **素材つきの版（爆発のコマ送り・弾の尾・機体の部品）は既定に入れていない**。なぜ = 枚で見て、今の既定より良いと言えない。見る = `xgear.CCFxP1 23`・画 = `assets/preview/CC/P3A_9_vfx_assets.jpg`（上 = 今の既定・下 = 素材つき）。\n"
         "- **素材つきの版の進め方 = 機体の部品の残骸は磨き続ける・爆発のコマ送りは作り方を変える**。なぜ = 白い盤面では、白く熱い芯が沈んで薄いもやに見える（濃い色の縁が要る）。違えば = 素材つきの版ごと止める（16 の位を使わない）。")
s = line_swap(s, "| 重さ | 盤面の見えの全部",
              "| 重さ | 盤面の見えの全部 +0.15 ms（青の拠点から）・+0.27 ms（コアから西）/ 味方の影（同じランの 1 枚ずつ・遮蔽の框）= 影なし 9.60 ms・方式 1 9.46〜9.55 ms（揺れの内）・方式 2 9.79 ms（+0.19〜0.28）/ 状態の材の配り 1 回 2.4 ms（前 約 10 ms）/ 素材つきの版 = 動かない場面で +0.02〜0.10 ms（順を入れ替えていない = 未確定）/ 🔴 試合の頭の先読み 1,301 → 1,633 ms（効果 74 → 96 個）+ 部品 35 個の読み込み = **素材つきの版を切っていても掛かる**（次のビルドで 16 の位の内へ入れる）|")
s = swap(s, "- **していない事**: 批評役のラウンド（素材つきの版は 0 回）/ スキル 15 個の効果（ビット 8）/ 弾の尾の絵を枚で確かめる事 / 試合の中の重さ（A-B-A）。",
         "- **していない事**: 批評役のラウンド（素材つきの版は 0 回）/ スキル 15 個の効果（ビット 8）/ 弾の尾の絵を枚で確かめる事 / 試合の中の重さ（A-B-A）/ 部品の色の縁の 切 ↔ 入 を同じランで比べる事（1 回目と 2 回目は別のラン）/ Ric が置いた参照の動画（`concept/ref/CORE_CONQUEST/skills/` = 壁・バフの光線・分身）を読む事 = スキルの効果に入る前に読む。\n"
         "- 🔴 **切っていても掛かる重さ**: 試合の頭の先読みが 1,301 → 1,633 ms（+0.33 秒・1 回だけ）・部品のメッシュ 35 個も読む。次のビルドで 16 の位の内へ入れる（既定の道に足さない）。")
save(rel, s, crlf)

# ---- docs/59 C-352
rel = "docs/59_Candidate_Ledger.md"
s, crlf = load(rel)
s = swap(s, "同じビルドの系で 6 本回したうちの **1 本**", "同じビルドの系で 8 本回したうちの **1 本**")
s = swap(s, "遅れて届いて捨てた 5,127 個（ほかの 5 本は 30〜36）", "遅れて届いて捨てた 5,127 個（ほかの 7 本は 30〜36・クライアントに素材つきの版を入れた 1 本は 82）")
s = swap(s, "**147 回（ほかは 2〜9）**", "**147 回（ほかは 2〜10）**")
save(rel, s, crlf)

# ---- docs/92 の「重さ 0」
rel = "docs/92_CC_HUD_VFX_Design_Language.md"
s, crlf = load(rel)
s = swap(s, "**この味方より手前の機体が画面で重なる間は、影を出さない**（重さ 0）。", "**この味方より手前の機体が画面で重なる間は、影を出さない**（重さ = 揺れの内: 遮蔽の框で 影なし 9.60 ms・方式 1 9.46〜9.55 ms・方式 2 9.79 ms = 同じランの 1 枚ずつ）。")
save(rel, s, crlf)

# ---- RUNBOOK の「全部を前へ戻す」
rel = "RUNBOOK_Ric.md"
s, crlf = load(rel)
s = swap(s, "`xgear.CCHudAllyLook 0`・`xgear.CCAllySil 0`・`xgear.CCHudNamePx 0`。",
         "`xgear.CCHudAllyLook 0`・`xgear.CCAllySil 0`・`xgear.CCHudNamePx 0`。細かい口（既定のままでよい）= `xgear.CCAllySilRect 0`（影の重なりを球で比べる = 前）・`xgear.CCLiveFull 1`（状態の材を丸ごと配る = 前）・`xgear.CCFxExpAuto 0`（効果の明るさを露出に合わせない = 前）。")
save(rel, s, crlf)

# ---- 監査 2 巡目の「主のセッションの対応」の行
rel = "tools/look/cc_final/net_audit_beta_p3a_r2.md"
s, crlf = load(rel)
s = swap(s, "（p240 = L-1 の行を試しの口の内へ・L-3 の対象の側・L-5 文言・L-6 添字）。",
         "（p240 = L-1 の行を試しの口の内へ・L-5 文言・L-6 添字。🔴 L-3 の対象の側の守りは p240 で入れて p243 で戻した = bot の機体は設定の版が 0 のまま → 味方の影が全部消えた。残りは 3 巡目の L-1）。")
save(rel, s, crlf)
print("fix2 ok")
