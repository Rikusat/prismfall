# -*- coding: utf-8 -*-
import io

p = "C:/Users/佐藤　陸/prismfall/prismfall/tools/audio/xgear_sfx_packet2.py"
s = io.open(p, encoding="utf-8").read()
a = s.index("def sheet(path, items, title):")
b = s.index("def fmt(v):")
new = '''def sheet(path, items, title):
    """種類ごとの画 = 第 1 段の道具の画（xgear_sfx_analyze.sheet = 波形・スペクトログラム・10 ms の大きさの流れ・PIL）。matplotlib はこの PC に無い。"""
    import xgear_sfx_analyze as A
    A.sheet([(y, fs, sid, sub) for sid, sub, y, fs in items], path, cols=3)


'''
s = s[:a] + new + s[b:]
a_ = '''                sheet(os.path.join(pk, "sheet_%s_%d.png" % (g, k // 16 + 1)), [("%s %s" % (it["id"], it["kind"][:14]), it["kind"], it["y"], it["fs"]) for it in its[k:k + 16]], "%s（%d）" % (gl, k // 16 + 1))'''
assert s.count(a_) == 1
s = s.replace(a_, '''                sheet(os.path.join(pk, "sheet_%s_%d.png" % (g, k // 12 + 1)),
                      [(it["id"], "%.0f ms  low<300Hz %.1f dBFS  rate %s" % (1000.0 * len(it["y"]) / it["fs"], W.measure(J.norm(it["y"], it["fs"]), it["fs"])["low_db"], it["rate"] or "-"), it["y"], it["fs"]) for it in its[k:k + 12]], "")''')
s = s.replace("for k in range(0, len(its), 16):", "for k in range(0, len(its), 12):")
s = s.replace("  sheet_*.png 種類ごとの画（波形・スペクトログラム 30 Hz〜16 kHz・300 Hz より下の 10 ms の流れ）", "  sheet_*.png 種類ごとの画（波形・スペクトログラム・10 ms の大きさの流れ = 第 1 段の道具の画・番号は items.md と同じ）")
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
p = "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/sfx2/CRITIC_BRIEF.md"
s = io.open(p, encoding="utf-8").read()
a_ = "| `sheet_*.png` | 画（上 = 波形 / 中 = スペクトログラム 30 Hz〜16 kHz・点線 = 300 Hz / 下 = 10 ms の大きさの流れ〔灰 = 全体・赤 = 300 Hz より下〕）|"
assert s.count(a_) == 1
s = s.replace(a_, "| `sheet_*.png` | 画（1 コマ = 1 つの番号: 波形・スペクトログラム〔対数の周波数 50 Hz〜16 kHz〕・10 ms の大きさの流れ。コマの頭に番号・長さ・形の low_db・連射の速さ）。種類ごと（shot / hit / skill / alt / ult）に分けてある |")
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("ok")
