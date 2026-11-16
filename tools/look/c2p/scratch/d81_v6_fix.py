# -*- coding: utf-8 -*-
# d81_v6.py の直し（走らせる前）: E5 は v5 の寸法のまま・動く物の文に「全部の面を仕上げる」を自動で足す
import io
p = r"C:\Users\佐藤　陸\AppData\Local\Temp\claude\dc90ace8c32ba409\9275d9ef-9828-4311-8e27-9ea194115cc7\scratchpad\c2p\d81_v6.py"
s = io.open(p, encoding="utf-8").read()


def rep(a, b):
    global s
    assert s.count(a) == 1, (a[:60], s.count(a))
    s = s.replace(a, b)


rep("""def pr(k, name):
    return "```text\\n%s %s\\n%s```\\n" % (k, name, prompts[k])
""", """def pr(k, name):
    body = prompts[k]
    if k in ("E5", "E6", "E8"):
        # 動く物 = 裏も下も見える
        lines = body.rstrip("\\n").split("\\n")
        assert lines[-1].startswith("no "), lines[-1]
        lines.insert(len(lines) - 1, "finished on all sides including the underside;")
        body = "\\n".join(lines) + "\\n"
    return "```text\\n%s %s\\n%s```\\n" % (k, name, body)
""")
rep("| E5 | CC_TB_LIFTBEAM_01 | 天秤の腕の節（3 節つなぐ）| 10 × 1.6 × 1.6（v5 の 2.5 角から建てた太さへ）| 12 | 3,000〜6,000 | 無し |",
    "| E5 | CC_TB_LIFTBEAM_01 | 天秤の腕の節（3 節つなぐ）| 10 × 2.5 × 2.5（仮の形の太さは 1.6 m。比 4 の内で頼む = 太さは見えだけ・当たり無し）| 12 | 3,000〜6,000 | 無し |")
rep("| E8 | CC_TB_RIB_01 | 葉の下面の肋（5 m ごと）| 10 × 5 × 0.9（建てた肋 = 幅 10・奥行き 0.6・深さ 0.9 を、桁 2 本 + 横の肋の枠 1 節にまとめる）| 68（34 × 2 本）| ≤ 4,000 | 無し |",
    "| E8 | CC_TB_RIB_01 | 葉の下面の肋の節（5 m ごと・桁 2 本 + 横の肋の枠）| 10 × 5 × 2.5（建てた肋は床板の下へ 0.9 m。深さは置くときに合わせる）| 68（34 × 2 本）| ≤ 4,000 | 無し |")
rep("""- 動く物（E5・E6・E8・E11・E14）は文の末尾の前に "finished on all sides including the underside" が入っているか確かめて貼る（v5 から持ってきた E5・E6・E8 の文には無い = 🔴 貼るときに足す）。
""", """- 動く物（E5・E6・E8・E10・E11・E14）の文には "finished on all sides including the underside" を入れてある（裏も下も見える）。
""")
io.open(p, "w", encoding="utf-8").write(s)
print("ok fix")
