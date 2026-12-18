# -*- coding: utf-8 -*-
"""HUD4j: RUNBOOK（BP191 の直し・BP195・BP196）と台帳（C-398・C-400 の閉じ・C-402・C-403）。"""
import io

R = "C:/Users/佐藤　陸/prismfall/prismfall/"


def load(p):
    s = io.open(p, encoding="utf-8", newline="").read()
    crlf = "\r\n" in s
    return (s.replace("\r\n", "\n") if crlf else s), crlf


def save(p, s, crlf):
    io.open(p, "w", encoding="utf-8", newline="").write(s.replace("\n", "\r\n") if crlf else s)


def rep(s, a, b):
    assert s.count(a) == 1, (s.count(a), a[:60])
    return s.replace(a, b)


p = R + "RUNBOOK_Ric.md"
s, crlf = load(p)
s = rep(s, "🔴 ストアで選んだ品の枠（光る枠）の丸は触っていない（丸の中に光が入る）|",
        "🔴 HUD4j で部品 v3.3.1（ディレクターが描き直した版）に替えた = 選んだ品の枠（光る枠）の丸の中の光も消えた（BP195）|")
lines = s.split("\n")
idx = [i for i, l in enumerate(lines) if l.startswith("| BP194 |")]
assert len(idx) == 1 and not any(l.startswith("| BP195 |") for l in lines)
add = [
    "| BP195 | 🔴 HUD4j（Ric 2026-12-18・docs/78 §5z-56・報告 `tools/look/beta/hud4j/REPORT_hud4j.md`）: 部品 v3.3.1 の節の丸。開発の版の確認部屋で、左上の味方の列・左の撃破の札・左下の自分の板・右下のミニマップの枠・右上の品の枠の小さな丸 + `R`（ストア）で**選んだ品の枠（光る枠）**の丸 | 丸の中に**線も光も無い**（後ろの景色がそのまま見える）。夜の空（終盤）の前が見えやすい。前との比べ = 画 `tools/look/beta/hud4j/img/v331_nodes_3way.png`（A = v3.3 / B = HUD4i / C = v3.3.1）。切り替えの口は無い（部品の絵）|",
    "| BP196 | 同: 丸ごとの梱包の配る版 = `C:\\xgear_tools\\hud4j\\stage_dist_full\\Windows\\XGear5.exe` を引数なしで起こす → `1` → `Enter` → 作戦会議 → 試合 | BP185〜BP188 と同じ物が出て、BP190（細い円の真上）・BP192（倒された時の下の方）・BP195（節の丸）の直しが入っている。🔴 窓を × で閉じた後、プロセスが 14〜40 秒 残る（タスクマネージャーに XGear5-Win64-Shipping が残る・REPORT §5）= 次を起こす前に消えた事を見る。測る版 = `C:\\xgear_tools\\hud4j\\stage`（🔴 Ric の PC の外へ出さない）|",
]
lines[idx[0] + 1:idx[0] + 1] = add
save(p, "\n".join(lines), crlf)

p = R + "docs/59_Candidate_Ledger.md"
s, crlf = load(p)
assert "### C-402 " not in s
i = s.index("### C-399 ")
s = s[:i].rstrip("\n") + "\n- → **閉じた（HUD4j 2026-12-18）**: 測る版を止めた後、同じビルドで 12 行 ✅・最小 88.0 fps（60 秒のランの性能の行 43 → 92 fps）。最後のビルド build_j1 でも 88.0 fps。メモリの門が XGear5 を見ない件は残る。\n\n" + s[i:]
i = s.index("### C-401 ")
s = s[:i].rstrip("\n") + "\n- → **閉じた（HUD4j 2026-12-18）**: 部品 v3.3.1（ディレクターが台本を直して描き直した版）で、選ばれた枠の丸の中の光も消えた（不透明度 103 → 0）。CC の道具の消す処理は外し、「残っていれば止まる検査」に替えた（v3.3.1 に当てると原本の内の縁を 187 画素 削ったため）。\n\n" + s[i:]
s = s.rstrip("\n") + "\n\n" + (
    "### C-402 [見え・道具 = 2026-12-18] **昼の場面の遠くの縁に、世界の側の暗い帯が時々出る**（HUD4j・報告 `tools/look/beta/hud4j/REPORT_hud4j.md` §5）\n"
    "コアの方向の印のすぐ後ろ（1080p の (930〜949, 417〜427)）。時間を止めた同じ瞬間の項目ごとに出たり出なかったりする。製品の版（HUD4j の梱包）3 本で 53・152・0 画素、開発の版でも 73 画素の回 = 画素の基準の昼の 1 場面が 1 本だけ ❌（塊 106・線 64）。部品の差し替えとは無関係。原因は未名指し（遠くの縁の影か映り込みの類）。測る版が動いていて遅かった間（43 fps）のランでは 0 だった。画素の基準を登録し直す版で、覆いに入れる前に原因を見る。\n\n"
    "### C-403 [製品の版 = 2026-12-18] 🔴 **窓を閉じても、製品の版のプロセスが 14〜40 秒 残る**（HUD4j §5）\n"
    "閉じる合図（× と同じ）からプロセスが終わるまで: 配る版のタイトル 13.8 秒・測る版の bot の試合（30 秒目）39.9 秒・4 時間半 回した bot の試合は 75 秒 待っても残った（CC が止めた）。Ric が「閉じた」つもりの測る版が動き続け、HUD4i の盤面 B が 37 fps になった（C-398）のと同じ類の危うさ。原因は未調査（終わりの処理が遅い）。配る前の版（DIST1）で調べる。\n")
save(p, s, crlf)
print("ok")
