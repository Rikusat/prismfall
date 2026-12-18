# -*- coding: utf-8 -*-
"""PKG1: 監査 pkg1c の直しのうち C++ でない物（道具の「入れてはいけない名前」・docs/86 の文・監査の記録）"""
import io

R = "C:/Users/佐藤　陸/prismfall/prismfall/"


def edit(p, pairs):
    s = io.open(p, encoding="utf-8", newline="").read()
    crlf = "\r\n" in s
    if crlf:
        s = s.replace("\r\n", "\n")
    for a, b in pairs:
        assert s.count(a) == 1, (p, s.count(a), a[:50])
        s = s.replace(a, b)
    if crlf:
        s = s.replace("\n", "\r\n")
    io.open(p, "w", encoding="utf-8", newline="").write(s)
    print("ok", p[-36:])


edit(R + "tools/net/xgear_probe_allow.py", [
    ('"xgear.CCNetWaitAllow", "xgear.CCNetFirstHold"]', '"xgear.CCNetWaitAllow", "xgear.CCNetFirstHold",\n        "xgear.CCVfxOldHitGate"]   # 監査 pkg1c 気づき 4: 前の VFX の道の門を外す口（PKG1 で足した・Cheat の印）')])
edit(R + "docs/86_CC_Network_Design.md", [
    ("🔴 `xgear.CCFxSet 0`（前の VFX の道・印なし）の機体への当たりの効果には、透明の門と見通しの門を足した（破 A-1・`xgear.CCVfxOldHitGate`）。",
     "🔴 `xgear.CCFxSet 0`（前の VFX の道・印なし）の、見せ弾が機体に当たった所の効果（当たりの絵と火花）に透明の門と見通しの門を、当たった機体の白い写しに透明の門を足した（監査 pkg1b 破 A-1・pkg1c 破-1・戻す口 `xgear.CCVfxOldHitGate` = Cheat の印）。前の道のほかの枝は全部は読めていない（`net_audit_pkg1c.md` 問い b の「読んでいない所」）。")])

raw = io.open("C:/xgear_tools/pkg1/audit_pkg1c_raw.md", encoding="utf-8").read().rstrip("\n")
head = """# 網の監査 PKG1c の記録（pkg1b の直しの読み直し）

> 監査役 = 記憶の無い新しい役（xgear-net-auditor・モデル Fable）。2026-12-18。「CC の扱い」より上は監査役の返りをそのまま保存した物。前の回 = `net_audit_pkg1b.md`。

"""
tail = """

---

## CC の扱い（2026-12-18・差し込み `tools/look/beta/pkg1/patches/k6_audit2.py`）

| 指摘 | 扱い |
|---|---|
| 破 A-1 の名指しの所（当たりの絵と火花）| 監査役の読み = 閉じた・門は新しい道と同じ意味 |
| 破-1（同じ前の道の白い写し `AddHitFlash` に透明の門が無い）| **直す** = 透明の機体には出さない（戻す口は `xgear.CCVfxOldHitGate` を共用）。計器 = `[CC-VFX-OLDHIT]` に「白い写し: 透明の機体に出した・止めた」と、門の外の理由ごとの数（倒れた・透明・見通し）を足す。直す前に計器で再現（口 0）→ 既定で 0。🔴 bot の試合で透明の機体に弾が当たる回が出なければ「透明の門だけの証人」は取れない = その時は未測定と書く |
| 文の直し（docs/86 §8「透明の門と見通しの門を足した」が言い過ぎ）| 文を直した（当たりの絵と火花 = 両方の門・白い写し = 透明の門・ほかの枝は全部は読めていない）|
| 判 1・判 2（形 A・同じ種）| ゲート一式で取る。同じ種の基準のランは描かないサーバー = 足した枝に入る（規則・複製へは届かない読み）= 8 本が文字まで同じかで確かめる |
| 判 3（透明の門だけの証人）| 上の計器の理由ごとの数 |
| 判 4（問い b の読んでいない所）・判 5（帯の端 = 差分の外）| 未読 = 残る。Ric へ報告・台帳の行（前の VFX の道 `xgear.CCFxSet 0` を配る版で閉じるか = 口に Cheat の印を付けるかは Ric の判断。付けると撮りの台本と基準の撮り方が変わる）|
| 判 6（先読み 0 で描きが前と同じ）| REPORT §13c の表の 0 の行（8 場面 差 0）|
| 気づき 1（記録の行が同じフレームに何行も出る）| 時刻を double にして比べを直した |
| 気づき 2（数が世界をまたいで消えない）| 計器の数 = そのまま（行に累計と書く物ではないが、1 本 = 1 試合で読む）|
| 気づき 3（`[CC-VFX-LOS]` の行が前の道では 2 回数える）| この行を読むゲートは `xgear.CCFxSet 0` のランを使っていない（撮りの台本は弾が飛ばない）= そのまま |
| 気づき 4（道具の「入れてはいけない名前」に `xgear.CCVfxOldHitGate`）| 足した |
| 気づき 5・6 | そのまま（差分の外・開発の版の記録の文）|
"""
io.open(R + "tools/look/cc_final/net_audit_pkg1c.md", "w", encoding="utf-8", newline="\n").write(head + raw + tail)
print("ok audit record")
