# -*- coding: utf-8 -*-
"""C-4H 段 7: 4 対 4（docs/78 §5d-2）の docs の直し（CC の物だけ = docs/83・docs/84・台帳。docs/78・79・85 は Ric の物 = 触らない）+ 画素の基準の登録の保留（台帳）。"""
import io, os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))


def edit(rel, fn):
    p = os.path.join(REPO, rel)
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    s = fn(s)
    if crlf:
        s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode("utf-8"))
    print("ok", rel)


def d83(s):
    old = "| 広さ | 5 機で 1 機 412 m²・10 機で 206 m² | 物差し = コア広場 1 機 754 m²（10 機）。"
    assert s.count(old) == 1
    return s.replace(old, "| 広さ | 5 機で 1 機 412 m²・10 機で 206 m²（🔴 4 対 4 = 8 機で 258 m² = docs/78 §5d-2・C-4H 段 7）| 物差し = コア広場 1 機 754 m²（10 機）・943 m²（8 機）。")


def d84(s):
    assert "### 11.3" not in s
    return s.rstrip("\n") + "\n\n" + """### 11.3 4 対 4（計 8 機）= docs/78 §5d-2（Ric 2026-11-17 / 2026-11-18「前の依頼どおり行ってよい」）
- 決まり: `xgear.CCTeamSize`（既定 **4** / 5 = 前の 5 対 5）= 1 チームの機体の数。編成 4 = 各ロール 1 機（ASSAULT・DEFENDER・SUPPORT・OPERATOR = docs/78 §5d-2 のディレクターの読み・同じロールを 2 機にできるかは C-4）/ 5 = 前の A2 D1 S1 O1。出撃点（配置ファイル = 1 チーム 5 つ）は残す = CFG で戻せる。起動の行に `teamsize`（ゲートの起動の行 = players = 2 × teamsize）。
- 試しのリグ: 坂の周回は前から「周回の道が機体より多い = 2 回目」で 14 本を全部走る。🔴 コアの内部（周回 10 本）には 2 回目が無かった = 8 機だと 2 本が走られないまま「10 本」と出る（空振りの合格の型）→ 段 18 = コアの内部の 2 回目（xgear.CCRig 11 の段 = 1 5 10 13 15 18 17）。ゲートのコアの行 = 総括の行を全部読み、走った周回の和で 10 本を全部覆うこと。
- 確かめた事（build 49・8 機で 1 本 = Ric「盤面の数は 10 機で通っているので測り直しは要らない。8 機で 1 本だけ確かめる」）: 盤面 B 全段 11 / 11 ✅（坂の周回 8 機 2 回・コアの内部 2 回で 10 / 10 本・落とし口 45 / 45）・最小 79.0 fps（10 機の build 48 = 91.0 fps より低い = 機体が減ったのに重い = 内容でなく GPU の状態の揺れと読む・未確定）。
"""


def ledger(s):
    assert "### C-337" not in s
    return s.rstrip("\n") + "\n\n" + """### C-337 [計器・Ric の判断] 画素の基準の登録が道具の安全弁で止まった（C-4H 段 7・Ric 2026-11-18 AB 群「今の見えで 1 回だけ登録」）。既定の見え（build 48 = アサルト ×0.84 + E 系）は ① 設定 ✅・② 画素 osw 平均 +2.0%（許容 2%）・**③ 見えの決まり「主色 ≥ 0.50 かつ 主色 + 暖色 ≥ 0.90」= 0.501 / 0.896**（前の基準 0.511 / 0.909）。原因 = 自機（ASSAULT）が ×0.84 で小さくなった（前の基準は 2026-11-16 = ×1.00）: 主色の 8 框のうち d2m・m2・osw は自機の後ろからの框 = 青紫の胴体の画素が減り暖色の床が増えた（主色 −0.03〜−0.05・暖色 +0.02〜+0.05）・盤面の色は框ごとに ±0.02 の内。決まりは主色と暖色の中央値を別々に取って足す = 框ごとの和はほぼ同じでも和の値が下がる。「暗い東」の決まりは自機の窓を除くが主色の決まりは除かない = 計器が自機を数えている。指示と docs（見えの決まり）の食い違い = docs を優先して登録は保留（前の基準は残した・控え = scratch c4h7/baseline_before_c4h6・今の見えの仮の控え = scratch c4h7/provisional_ref_b48）。直し方 = ① 決まりを框ごとの和の中央値で測る（今 0.937・前 0.941）② 線を 0.89 へ ③ 自機の胴体を類の色で除く（框の窓で除くと前の基準も 0.893 に下がる = 窓は床も消す）。証拠 = `tools/look/c4h/c4h7/`。

### C-338 [仕様・Ric の依頼] 4 対 4（計 8 機）= `xgear.CCTeamSize 4`（5 = 前）・編成 = 各ロール 1 機・コアの内部の試しの 2 回目（段 18）・ゲートの行（坂の周回・コアの内部 = 機体 ≥ 8・起動 = players = 2 × teamsize）。8 機で 1 本 = 盤面 B 全段 11 / 11 ✅（build 49）。docs/78・79・85 の「5v5・10 機」は Ric の物 = 触らない（docs/78 §5d-2 の読み替え）・CC の docs = docs/83 の広さ・docs/84 §11.3。正典 = docs/84 §11.3。
"""


edit("docs/83_CC_Extension_Design.md", d83)
edit("docs/84_CC_Handling_and_Aim.md", d84)
edit("docs/59_Candidate_Ledger.md", ledger)
print("ok p80")
