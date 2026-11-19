# -*- coding: utf-8 -*-
"""C-4H 段 9 を閉じる（Ric 2026-11-19 AE 群の判定 = 大きさ OK・回し直す・オペレーターもそろえる・ジャマーのカメラは受け入れ・台座は Ric が作り直す・盤面 B 全段が通ったら止まる）。
   docs/84 §13.8・docs/81 §0f・台帳 C-348 / C-349 の注・RUNBOOK AE（判定済み）・HANDOFF の頭・報告 §11。行単位で置き換える（頭の行は長い = 行の頭で探す）。"""
import os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))

GATE = ("盤面 B 全段 × 1（オペレーター 0.787 を入れた build・content の回し直しの後）= **11 / 11 ✅**・最小 90.0 fps（data/gate_runs_cck.txt の run1）: "
        "起動（8 機 = 4 対 4）・坂の周回（周回の道 14 本・2 回とも stall 0・周回 最少 8.84）・コアの内部（10 本 × 2 回・stall 0）・到達時間（10 レーン ±0.1%）・"
        "落とし口 45 / 45・降下の行（落ち始め 52・外 0・着地 46・内部の床の外 0）。要約の行の「ng=1」は、落とし口の行の本文の「未測定 0」の文字を数えた要約の数え違い（行は ✅）")


def edit(rel, fn):
    p = os.path.join(REPO, rel)
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    s2 = fn(s)
    assert s2 != s, rel
    if crlf:
        s2 = s2.replace("\n", "\r\n")
    open(p, "wb").write(s2.encode("utf-8"))
    print("ok", rel)


def rep1(s, old, new):
    assert s.count(old) == 1, (old[:80], s.count(old))
    return s.replace(old, new)


def line_starting(s, head, new_line):
    L = s.split("\n")
    idx = [i for i, l in enumerate(L) if l.startswith(head)]
    assert len(idx) == 1, (head[:60], idx)
    L[idx[0]] = new_line
    return "\n".join(L)


# ---------------------------------------------------------------- docs/84 §13.8
D84 = """
### 13.8 AE 群の判定の後（Ric 2026-11-19 =「機体の大きさは OK」）
- 判定: ⓪ 止められた工程を回し直す（content → 盤面 B 全段・1 本ずつ前景・返事を終えて裏で待たない）/ ① **オペレーターもそろえる**（部屋で比べた 0.787 の向き）/ ジャマーのカメラを寄せる形は受け入れ / 台座 E2 は Ric が作り直す（八角の下絵から Image to 3D）/ 盤面 B 全段が通ったら止まる。
- 入れた: `RoleCamK` の OPERATOR 1.00 → **0.787**（アーム 4.80 → 3.78 m・sweep1 の内挿）= 4 体（DEFENDER・SUPPORT・OPERATOR・JAMMER）がアサルトの面積にそろった。OPERATOR の船体の倍率は 1.00 のまま（当たりは変わらない）。
- 確かめ（table2・同じ build・框 rb / rc・51 枚）= 面積 ÷ アサルト: OPERATOR **+1.3 / +0.9%**・DEFENDER +1.2 / +1.6%・SUPPORT +1.6 / +1.1%・JAMMER −0.4 / −0.7%（4 体とも ±3% の内・框 ra も +0.5 / +0.4 / +0.4 / +2.2%）。
  幅 / 高さ ÷ アサルト: OPERATOR +29% / −24〜−25%・DEFENDER −33% / −9%・SUPPORT −19% / −18%・JAMMER +33% / −43%。枚 = `assets/preview/CC/C4H9_1_ride_size.jpg`（作り直した）。
- カメラのいちばん高い所（同じラン・エンジンの数）: OPERATOR 4.91 → **4.19 m**。いちばん高いのは DEFENDER 5.14 m のまま（余裕 0.16 m = C-347 は残る）。
- ゲート: """ + GATE + """。盤面 A のゲートは回していない（依頼の外 = 未測定）。JAMMER は bot の編成に居ない（周回は未測定のまま）。
- content の回し直し: 盤面 A（17）89 秒・盤面 B（18）432 秒 = OK・台座は「棚」の行・取り込みと書き出しは SKIP = **Ric の次の起動で建て直しは走らない**（17・18 が OK まで見えた）。
"""
edit("docs/84_CC_Handling_and_Aim.md", lambda s: s.rstrip("\n") + "\n" + D84)

# ---------------------------------------------------------------- docs/81 §0f
edit("docs/81_CC_Order_Sheet.md", lambda s: rep1(s,
     "- 🔴 次に頼むとき（3 回目 = 下絵から）: 比 2.5 : 1（幅 6 × 高さ 2.4）",
     "- ✅ **Ric の判断（2026-11-19 AE の判定）= Ric が作り直す（八角の下絵から Image to 3D）**。届くまでは今の八角の仮の形のまま。"
     "`SHELF_NO_CONFORM` の E2 の行は **3 体目を受け入れるときに外す**（鍵で飛ばす = 外さないと 3 体目も飛ばされる）。画素の基準は、台座が入って Ric の合格が出た後に 1 回だけ登録する。\n"
     "- 🔴 次に頼むとき（3 回目 = 下絵から）: 比 2.5 : 1（幅 6 × 高さ 2.4）"))

# ---------------------------------------------------------------- 台帳 C-348 / C-349
def ledger(s):
    L = s.split("\n")
    n = 0
    for i, l in enumerate(L):
        if l.startswith("### C-348 "):
            L[i] = l + " ✅ **Ric 2026-11-19**: Ric が八角の下絵から Image to 3D で作り直す。届くまで八角の仮の形のまま・3 体目を受け入れるときに `SHELF_NO_CONFORM` の行を外す。"
            n += 1
        if l.startswith("### C-349 "):
            L[i] = l + " ✅ **決まり（Ric 2026-11-19 AE の判定）= そろえる**: `RoleCamK` の OPERATOR 0.787 を入れた（面積 ÷ アサルト +0.9〜+1.3%・docs/84 §13.8）。"
            n += 1
    assert n == 2, n
    return "\n".join(L)
edit("docs/59_Candidate_Ledger.md", ledger)

# ---------------------------------------------------------------- RUNBOOK AE（判定済み）
def runbook(s):
    s = line_starting(s, "## 🔴 AE 群 — C-4H 段 9:",
                      "## ✅ AE 群 — C-4H 段 9: 5 ロールの大きさを「乗っているときの画面の面積 = アサルト」にそろえた + 台座 E2（2 体目）は棚 "
                      "**判定済み（Ric 2026-11-19）= 機体の大きさは OK・オペレーターもそろえる（0.787 = 入れた）・ジャマーのカメラは受け入れ・台座は Ric が八角の下絵から作り直す・"
                      "content と盤面 B 全段を回し直した（11 / 11 ✅）= 段 9 を閉じた・次の群は無し（台座の 3 体目と基準の登録は届いてから）**")
    s = line_starting(s, "🔴 **起動は content を飛ばす**:",
                      "✅ 起動は前と同じでよい（段 9 の続きで content を回し直した = content ありでも建て直しは走らない・`--skip-content` も可）。")
    return s
edit("RUNBOOK_Ric.md", runbook)

# ---------------------------------------------------------------- HANDOFF の頭
def handoff(s):
    s = line_starting(s, "> 🔴 **現在地（2026-11-19 / C-4H 段 9）= 🔴 content の工程",
                      "> 🔴 **現在地（2026-11-19 / C-4H 段 9 を閉じた = Ric の AE 群の判定〔大きさ OK・オペレーターもそろえる・ジャマーのカメラは受け入れ・台座は Ric が下絵から作り直す〕を入れ、"
                      "content と盤面 B 全段 × 1 を回し直した = 11 / 11 ✅・Ric の次の指示待ち）**\n"
                      "> **次**: ① 台座 E2 の 3 体目（Ric が八角の下絵から Image to 3D）が来たら、`tools/cc_kit_intake.py` の `SHELF_NO_CONFORM` の E2 の行を外して受け入れる"
                      "（`tools/look/c4h/c4h9/e2_accept.py` = docs/81 §0f の 5 条件・合えば中州の台座の仮の形を置き換え、樹の根元が台座の上に収まるかも確かめる）"
                      "② 台座が入って Ric の合格が出たら、画素の基準を 1 回だけ登録し直す（`xgear_cc_freeze.py --capture` → `--register`）"
                      "③ ジャマーのスキル = C-4・当たりの大きさの差 = C-3 / C-4（C-350）・いちばん高いカメラの余裕 0.16 m = C-347。🔴 ネットワーク（docs/85 → docs/86）は Ric が始めると言うまで止まる。\n"
                      "> **段 9 の続きの数**: オペレーター `RoleCamK` 0.787 = 面積 ÷ アサルト +0.9〜+1.3%（4 体とも ±3% の内）・カメラ 4.91 → 4.19 m / content 回し直し = 17 OK 89 秒・18 OK 432 秒 / "
                      + GATE + "。🔴 待ち方 = 裏で起こし、同じターンの前景で待つ（`tools/look/c4h/c4h9/wait_job.py`・1 回 ≤ 570 秒・終わり方 3 通り）。")
    s = line_starting(s, "> 🔴 **（段 9 の中身 = ", "> **（段 9 の前半 = Ric の AD 群の判定の反映〔5 ロールの大きさ = 乗っているときの画面の面積をアサルトにそろえた・チームの見分けは後回し〕+ 台座 E2 の 2 体目は棚）**")
    s = line_starting(s, "> **ゲート**: 🔴 未完 = 盤面 B 全段 × 1 は回していない。",
                      "> **ゲート（前半）**: 前半では content の工程がメモリ不足で止められて未完だった → 段 9 の続きで回し直した（上の「段 9 の続きの数」）。")
    return s
edit("HANDOFF.md", handoff)

# ---------------------------------------------------------------- 報告 §11
R11 = """
■ 11. 続き（Ric 2026-11-19 AE 群の判定 =「機体の大きさは OK」の後）= 🔴 段 9 を閉じた
  ・判定: ⓪ 止められた工程を回し直す（content → 盤面 B 全段・1 本ずつ前景・返事を終えて裏で待たない）/ ① オペレーターもそろえる（部屋で比べた 0.787 の向き）/ ジャマーのカメラを寄せる形は受け入れ /
    台座 E2 は Ric が作り直す（八角の下絵から Image to 3D）・届くまで八角の仮の形・SHELF_NO_CONFORM の E2 の行は 3 体目を受け入れるときに外す / 盤面 B 全段が通ったら止まる / 画素の基準は台座が入って Ric の合格の後に 1 回だけ。
  ・推しで進めた物: 大きさの確かめのラン（table2）を content の前に 1 本足した（Ric の順は content → 盤面 B）。なぜ = 測っていない数は書かない（オペレーター 0.787 の面積）・ゲートの後に C++ を触らないため。
  ・入れた: XGearCCTuning.h の RoleCamK の OPERATOR 1.00 → 0.787（アーム 4.80 → 3.78 m・船体の倍率と当たりは変えていない）。build（30 秒）。
  ・確かめ（table2・51 枚・框 rb / rc）= 面積 ÷ アサルト: OPERATOR +1.3 / +0.9%・DEFENDER +1.2 / +1.6%・SUPPORT +1.6 / +1.1%・JAMMER −0.4 / −0.7%（4 体とも ±3% の内）。
    カメラのいちばん高い所: OPERATOR 4.91 → 4.19 m・いちばん高いのは DEFENDER 5.14 m のまま（余裕 0.16 m = C-347）。枚 = assets/preview/CC/C4H9_1_ride_size.jpg（作り直した）。
  ・content の回し直し（回す前に予想を書いた = 全部当たった）: 台座は「棚」の行・盤面 B の書き出しは SKIP（build.json は変わらない）・02 / 20 / 19 は SKIP・17 OK 89 秒・18 OK 432 秒・合計 626 秒。
    = Ric の次の起動（content あり）で建て直しは走らない（17・18 が OK まで見えた）。
  ・ゲート: """ + GATE + """。
  ・待ち方: 裏で起こし、同じターンの前景で待った（tools/look/c4h/c4h9/wait_job.py = 1 回 ≤ 570 秒・① 印 = 終わり / ② 印が無く UE も python も居ない = 止められた / ③ まだ走っている）。止められずに通った。
  ・回していない: 盤面 A のゲート（依頼の外 = 未測定）・PRISMFALL のゲート。JAMMER は bot の編成に居ない（周回は未測定のまま）。画素の基準は登録していない（台座が入って Ric の合格の後）。
  ・計器の名指し: tools/look/c2p/gate1.sh の要約の ng の数は、行の本文の「未測定 0」も数える（今回 ng=1 = 落とし口の行 ✅）= 数え違い。表（data/gate_runs_cck.txt）が真実源。
"""
def report(s):
    s = rep1(s, "🔴 止まった所 = 「大きさをそろえた 5 ロールに乗れて、中州が見られるところ」。",
             "✅ 続き（AE の判定の後）= オペレーターもそろえ、content と盤面 B 全段 × 1 を回し直した（11 / 11 ✅）= 段 9 を閉じた（§11）。\n"
             "🔴 前半の止まった所 = 「大きさをそろえた 5 ロールに乗れて、中州が見られるところ」。")
    return s.rstrip("\n") + "\n" + R11
edit("REPORT_C4H_9.txt", report)
print("ok p114")
