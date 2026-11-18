# -*- coding: utf-8 -*-
"""C-4H 段 8（Ric 2026-11-19「受け入れの記録・参照もすべて付け替える」）: DEFENDER_01 → JAMMER_01 の参照の付け替え（資産の役の一覧 = gears_report8.md §6）。
  今も読まれる記録 = 書き換える（docs/81 の棚の行・docs/82 の帯の行・RUNBOOK の G 群の 3 行）。
  日付つきの過去の記録 = 書き換えず対応の 1 行を足す（HANDOFF の古い引き継ぎ・台帳 C-111・REPORT_C1 §1.6）。
  tools/c2n/kit/cc_face_fit.py の頭書き = 残す（kit の digest に入る = 1 行直すと次の content で盤面 B が建て直る〔出力は同じ〕= 次に kit を変える版で直す）。"""
import os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))


def fix(rel, pairs):
    p = os.path.join(REPO, rel)
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for old, new in pairs:
        c = s.count(old)
        if c != 1:
            raise SystemExit("PATCH FAIL %s expected 1 found %d :: %r" % (rel, c, old[:90]))
        s = s.replace(old, new)
    if crlf:
        s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode("utf-8"))
    print("ok", rel)


N8 = "🔴 C-4H 段 8（2026-11-19）: 前の DEFENDER_01 は JAMMER_01 へ改名（ジャマーの機体・向きは前のまま）・新しい DEFENDER_01（元 DEFENDER_NEW）と SUPPORT_01 を受け入れた = docs/84 §12"

fix("docs/81_CC_Order_Sheet.md", [
    ("| — | ASSAULT_01 / DEFENDER_01 / OPERATOR_01（v9 で受領 = §0c・SUPPORT = 未着）| 機体 | 最長辺 3.2 | 約 13,000 | 4 | gears/ | 変わらない |",
     "| — | ASSAULT_01 / DEFENDER_01（🔴 段 8 = 新しい機体・元 DEFENDER_NEW）/ SUPPORT_01（段 8）/ OPERATOR_01 / JAMMER_01（段 8 = 前の DEFENDER_01 を改名）（v9 で受領 = §0c・段 8 = docs/84 §12）| 機体 | 最長辺 3.2 × 役割の倍率 | 約 13,000〜15,000 | 5 | gears/ | 変わらない |"),
])
fix("docs/82_LB_Design.md", [
    ("（ASSAULT_01 = 船体 長 3.20 × 幅 2.04 × 高 0.86m・[CC-GEAR] の実測。DEFENDER_01 = 高 0.76m）。SUPPORT・OPERATOR は未着 = 0.86m を超えたら名指しして測り直す。",
     "（ASSAULT_01 = 船体 長 3.20 × 幅 2.04 × 高 0.86m・[CC-GEAR] の実測。前の DEFENDER_01 = 高 0.76m = 🔴 C-4H 段 8 で JAMMER_01 へ改名）。SUPPORT・OPERATOR は未着 = 0.86m を超えたら名指しして測り直す。"
     "🔴 C-4H 段 8: 0.86m を超える機体が来た = 新しい DEFENDER_01（当たりの箱の高さ 1.69m・倍率 0.98）・SUPPORT_01（1.11m・0.905）・OPERATOR_01（1.26m）= 帯の上の端の測り直しは未着手（台帳 C-346）。"),
])
fix("RUNBOOK_Ric.md", [
    ("🔴 機体は ASSAULT_01 / DEFENDER_01 を回転だけで仮にそろえたもの（再発行待ち）。SUPPORT / OPERATOR は資産が無いので ASSAULT の形で代用。",
     "🔴 機体は ASSAULT_01 / DEFENDER_01 を回転だけで仮にそろえたもの（再発行待ち）。SUPPORT / OPERATOR は資産が無いので ASSAULT の形で代用。（" + N8 + "・5 機とも資産・代用なし）"),
    ("| **G10** | DEFENDER の前後 | キー **4** で DEFENDER | 機首が前を向いているか（形からの推定で、両端の断面の差が 2.4 倍しか無い）|",
     "| **G10** | DEFENDER の前後（🔴 段 8 = この機体は JAMMER_01 へ改名 = キー 4 の 5 番目。新しい DEFENDER・SUPPORT の前後 = AD 群・`C4H8_gears_views.jpg`）| キー **4** で DEFENDER | 機首が前を向いているか（形からの推定で、両端の断面の差が 2.4 倍しか無い）|"),
    ("| **G12** | 船体の大きさ | — | 最長辺 3.2m（ASSAULT 3.20 × 2.04 × 0.86m / DEFENDER 3.20 × 3.04 × 0.76m）でよいか。当たり = 船体の箱 |",
     "| **G12** | 船体の大きさ | — | 最長辺 3.2m（ASSAULT 3.20 × 2.04 × 0.86m / DEFENDER 3.20 × 3.04 × 0.76m = 🔴 段 8 で JAMMER へ・今は ×1.054 = 3.37 × 3.20 × 0.81m）でよいか。当たり = 船体の箱 |"),
])
fix("HANDOFF.md", [
    ("> **CC の機体 2 機（Ric 配置・git 追跡外）**: `assets/ai_models/core_conquest/gears/ASSAULT_01.glb`（14,305 tris・機首 +Z）/ `DEFENDER_01.glb`（13,215・機首 +X）。",
     "> （" + N8 + "）\n> **CC の機体 2 機（Ric 配置・git 追跡外）**: `assets/ai_models/core_conquest/gears/ASSAULT_01.glb`（14,305 tris・機首 +Z）/ `DEFENDER_01.glb`（13,215・機首 +X）。"),
])
fix("docs/59_Candidate_Ledger.md", [
    ("｜ DEFENDER_01 = 13,215 tris・X 0.981 / Y 0.234 / Z 0.931・**機首 +X**。",
     "｜ DEFENDER_01 = 13,215 tris・X 0.981 / Y 0.234 / Z 0.931・**機首 +X**。（" + N8 + "）"),
])
fix("REPORT_C1.txt", [
    ("■ 1.6 配置済みの CC 専用機体 2 機の実測（読み取りのみ・自作の読み取り器）\n",
     "■ 1.6 配置済みの CC 専用機体 2 機の実測（読み取りのみ・自作の読み取り器）\n  （" + N8 + "）\n"),
])
print("ok p103")
