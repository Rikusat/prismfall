# -*- coding: utf-8 -*-
"""PKG1: 監査 pkg1d の記録を保存する（監査役の返り + CC の扱い）"""
import io

raw = io.open("C:/xgear_tools/pkg1/audit_pkg1d_raw.md", encoding="utf-8").read().rstrip("\n")
head = """# 網の監査 PKG1d の記録（pkg1c 破-1 の直しの読み直し）

> 監査役 = 記憶の無い新しい役（xgear-net-auditor・モデル Fable）。2026-12-18。「CC の扱い」より上は監査役の返りをそのまま保存した物。前の回 = `net_audit_pkg1c.md`。

"""
tail = """

---

## CC の扱い（2026-12-18）

| 指摘 | 扱い |
|---|---|
| 破っている 0 件（白い写しの透明の門は閉じた読み）| コードはこのまま（build_k6）で梱包とゲートへ進む |
| 判 1（遅れ 100 ms の形 A）・判 2（同じ種の一致）| ゲート一式（REPORT §16）で取る |
| 判 3（直す前の「出した 5」は「呼んだ」数 = 実際に描かれた数は 0〜5 のどこか）| REPORT の文を「呼んだ」に直す。直した後の「0」は呼ぶ所が 2 つだけ = 構造で確か（監査役の読み）。描かれた数までは測っていない = 未測定と書く |
| 気づき 1・4（記録の行と cvar の説明の字が実際より強い・白い写しもこの口で戻る事が書かれていない）| 計器の字だけ = 次に C++ を触る時に直す（今は建て直さない）。REPORT には正しい意味で書く |
| 気づき 2・3・5・6 | 読み方の注意として REPORT に 1 行 |
"""
io.open("C:/Users/佐藤　陸/prismfall/prismfall/tools/look/cc_final/net_audit_pkg1d.md", "w", encoding="utf-8", newline="\n").write(head + raw + tail)

p = "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/pkg1/REPORT_pkg1.md"
s = io.open(p, encoding="utf-8", newline="").read()
crlf = "\r\n" in s
if crlf:
    s = s.replace("\r\n", "\n")
a = "  - この直しも監査役へ戻した（`net_audit_pkg1d.md`）。\n"
assert s.count(a) == 1
s = s.replace(a, "  - この直しも監査役へ戻した（`net_audit_pkg1d.md`）= **破っている 0 件**・判断できない 3（形 A・同じ種の証拠 = ゲート一式で取る / 下の数え方）。\n"
                 "  - 🔴 数え方の注意: 上の「白い写しを出した 5 回」は「描く関数を呼んだ」数。呼んだ後に間引き（機体ごとに 0.12 秒に 1 回）と見通しの門で戻る回が在る = 実際に描かれた数は 0〜5 のどこか（未測定）。直した後の 0 は、呼ぶ所が 2 つだけ = 構造で確か。\n")
if crlf:
    s = s.replace("\n", "\r\n")
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("ok")
