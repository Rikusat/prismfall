# -*- coding: utf-8 -*-
"""p170 — 区切りで止まる（Ric 2026-11-21「Fable 5.2 の新しい会話に替える」）前に、STATE.md の最後へ書く。
   py -3 -X utf8 tools/look/cc_final/p170_state_stop.py"""
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
P = os.path.join(REPO, "tools", "look", "c4h", "STATE.md")

ADD = """- [S7-4] 🔴 区切りで止まった（Ric 2026-11-21: 候補の束が終わり集計を REPORT_stage7.md に足した所で止まる・次は Fable 5.2 の新しい会話）。
  - **今の地点**: 段 7 の途中。最後のコミット = 『段 7: 候補の数 bal1 の総当たり 40 試合 …』。ビルド = cpp_src の最後の変更 ca81115（[CC-JOBS] の行）が通った物。UE は動いていない。
    済んだ物 = 模擬試合の文字の実況（`tools/net/xgear_live.py`・RUNBOOK AH 群・実況あり / なしで 50 / 50 行 同じ）・ロールを 1 つ抜いた総当たり 2 本（`s5/k3_omit` = 段 5 の数・`s5/k3_bal1` = 候補）・K3 の道具 2 つ（`xgear_k3_matrix.py`・`xgear_k3_jobs.py`）・本物が倒れた刻みに分身も消す（p162・違い 1,075 → 0）・HUD と効果を入れた本試合の最低 fps（88）・監査 段 7 a（`net_audit_stage7a.md`・答えつき）・K11 の下書き（`K11_placeholders.md`）。
    🔴 当てていない物（台本だけ・空走りで写しの上の錨は全部一致）: p169 = 監査 L-2・L-3 の直し / p166 = K10 の世界の側の 3 つの手（縁の光・撃破の印・相の色）/ p168 = docs/92 §6.5。`tools/ue/24_build_cc_team_rim.py`（縁の光の材）は**未実行**・content の工程から外してある（p166 と一緒に `xgear_ready.py` の CC_CONTENT と `xgear_cache.py` の 2 か所へ足す）。批評役 6 ラウンド目の計画 = `crit/README.md`（まだ撮っていない）。
  - **次の 1 手**: p169 を当ててビルド → 同じ種 2 回（`xgear_bot_batch.py --name … --seeds 1 --comps 0 --exec "xgear.CCPace 4"` を 2 本 → `xgear_bot_same.py`）+ `[CC-RULE7]` の「消えかけの機体を的から外した」が 1 以上（証人）。その後の順 = p166（+ 24 の登録）→ ビルド（content あり）→ 段 5 の証拠を一度に取り直す（K4 20 試合・同じ種・歩調 1 倍 / 4 倍・強さ 3 段 + K2 の強い 対 弱い 5 試合を K 0 と K 1 で〔数だけ〕）→ 批評役 6 ラウンド目 → ゲート（盤面 A・B・PRISMFALL・導線）+ 形 A（下の D-1）→ 監査役（p166・p169 の差分）。
  - **Ric の判定へ回す物**（推しと理由）:
    1. `xgear.CCContestMajorityK` を既定にするか（監査 L-1）→ **推し = しない（0 のまま）**。理由: 争奪中に「持ち主の本物が多ければ点が入る」と、点が上がるかどうかで、見えている機体に分身が混じっているかが相手に分かる（公平性 = 価値階層の 1 位・N-10）。K2 の「強い 対 弱いで 600 P の決着」は今の規則のまま未達（段 5 の数 = 最大 486 P）。規則で届かせるなら、R-2（分身を制圧・争奪に数えるか）と一緒に決める必要がある。K = 1 で届くかの数はまだ測っていない（次の会話で 5 試合）。
    2. 候補 bal1（`xgear.CCBalance 1` = 主射撃のダメージ × アサルト 0.90・サポート 1.15・ジャマー 1.25）を既定にするか → **推し = しない（0 のまま）**。理由: 回す前に書いた線（50% からの差の最大と平均の両方が前より小さい）を満たさない（最大 31 = 前と同じ・平均 22.5 → 20.0）。サポートは 50% に寄ったが、オペレーター 31 → 19%・ディフェンダー 44 → 69% と離れ、ジャマーは 81% のまま。1 役 16 試合で揺れが大きく、bot の手の偏り（ジャマーの分身の使い方など）が混ざっている = 数は Ric が遊んでから。既定にするなら p169（L-2 = 倍率を表へ・壁 / 天蓋 / ドローンにも・火力の棒が追う）を一緒に当てる。
    3. 撃破の効果の上へ抜ける光の筋が、遮蔽の向こうから倒れた場所を教える（監査 L-7・段 6 c C-1）→ **推し = 状態の効果と同じ見通しの門を通す**（見通しの無い倒れには筋を出さない）。理由: 同じ物差し（N-10）で既に状態の効果を直した（段 6 c B-1）。
    4. 段 5 の頭で推しで決めた bot の 7 つ（入力の口・目・目的の重み・経路の網・強さ 3 段と偏差撃ち・乱数の種・ロールの取り合い）は前の報告のまま = 変えていない。
  - **監査の「判断できない 1」（D-1 = 段 7 のコードを形 A で動かした証拠）の取り方**: p169 を当てた後の最後のビルドで 1 本（UE は 2 つ = サーバー + クライアント。1 ジョブ）:
    `MSYS_NO_PATHCONV=1 py -3 -X utf8 tools/net/xgear_net_run.py --map /Game/XGear/Maps/XGear_CCK_HaloB --sec 270 --lag 100 --jitter 10 --server-exec "xgear.CCMatch 1, xgear.CCPreSec 3, xgear.CCBots 1, xgear.CCBotSeed 1, xgear.CCBotCost 1, xgear.CCMatchSec 240, xgear.CCEndgameSec 120, xgear.CCNetAuto 1" --client-exec "xgear.CCNetAuto 1, xgear.CCNetAutoFire 2, xgear.CCSkillProbe 1" --out C:/xgear_tools/s7/formA1`
    見る物（監査役の 5 項目）: ① サーバーの `[CC-RULE7]` の「本物が倒れた刻みに消した分身」≥ 1（0 なら種を替えてもう 1 本 = 既定の編成はチーム B にジャマー）② サーバーの `[CC-DECOY-REP] 送る直前` の違い = — ③ クライアントのログに `[CC-JOBS]`・`[CC-RULE7]`・`[CC-RULE]`・`[CC-SKILL]`・`[CC-BOT` が 0 行（証人 = サーバーに在る）④ 分身が消えた前後に、クライアントのログに解けない参照・消えたアクタの警告 0 ⑤ 下りの中央値と最大（`tools/net/xgear_skillv.py <client.log>`・前 = formA4 の 16.1 / 23.9 KB/s）。
  - **次の会話で見る物（Ric の判定ではない）**: ロールを抜いた編成でだけ赤の勝ちが帯の外（27 / 40・29 / 40）= 理由を名指ししていない。K4（編成 0 / 1）では帯の内。
"""


def main():
    raw = open(P, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    if "[S7-4]" in s:
        print("もう在る")
        return 0
    if not s.endswith("\n"):
        s += "\n"
    s += ADD
    if crlf:
        s = s.replace("\n", "\r\n")
    open(P, "wb").write(s.encode("utf-8"))
    print("ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
