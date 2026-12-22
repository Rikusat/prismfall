# 台本 7（T4a）の判定: xgear_corr_cause.py の出力（corr.txt）の 1 回ごとの戻しと、サーバーの証人の行の数から 1 行を出す
#   線（s2_gate_plan.md の B・走らせる前に決めた）= 30 cm 超の戻し 0（出だしの 1 回を除く）・サーバーに「台本 7: … 結晶の壁」「アンカーフィールド」の行 ≥ 1
#   🔸 戻しの行が 0 でも ✅ にしない形 = 自機の [CC-NET] の行（別の計器）が 1 以上（試合が走った証人）を要る
import io
import re
import sys

d = sys.argv[1]
corr = io.open(d + "/corr.txt", encoding="utf-8", errors="replace").read()
srv = io.open(d + "/server.log", encoding="utf-8", errors="replace").read().splitlines()
m_read = re.search(r"\[CORR-CAUSE\] 読んだ行: 1 回ごと (\d+)・集計 (\d+)・\[CC-NET\] 自機 (\d+)", corr)
m_cnt = re.search(r"戻し (\d+) 回（別の計器 (\d+)）", corr)
big = re.findall(r"t ([0-9.]+) (\S+) ([0-9.]+) cm", corr.split("大きい順 5 つ:")[-1].split("\n")[0]) if "大きい順 5 つ:" in corr else []
wit = [l for l in srv if ("台本 7: " in l and "結晶の壁" in l) or "アンカーフィールド" in l]
consist = "[CORR-CAUSE] ✅" in corr
ev = sorted((float(t), k, float(cm)) for t, k, cm in big)
over = [e for e in ev[1:] if e[2] > 30.0] if ev else []
first = ev[0] if ev else None
bad = []
if not m_read or int(m_read.group(3)) < 1:
    bad.append("自機の [CC-NET] の行が無い = 試合が走った証人が無い")
if not consist:
    bad.append("corr_cause の札の和と別の計器が一致しない")
if over:
    bad.append("30 cm 超の戻し %d 回（出だしの 1 回を除く）: %s" % (len(over), "・".join("t %.1f %s %.0f cm" % e for e in over)))
if not wit:
    bad.append("サーバーに「台本 7: … 結晶の壁」「アンカーフィールド」の行が無い（証人）")
line = "%s 台本 7（T4a）: 戻し %s 回（別の計器 %s）・大きい順 %s ｜ 出だしの 1 回 = %s ｜ 30 cm 超（出だしを除く）%d 回 ｜ サーバーの証人 %d 行 ｜ 自機の [CC-NET] %s 行%s" % (
    "✅" if not bad else "🔴", m_cnt.group(1) if m_cnt else "—", m_cnt.group(2) if m_cnt else "—",
    "・".join("t %.1f %s %.0f cm" % e for e in sorted(ev, key=lambda e: -e[2])) or "—",
    ("t %.1f %s %.0f cm" % first) if first else "—", len(over), len(wit), m_read.group(3) if m_read else "—",
    "" if not bad else " ｜ " + " / ".join(bad))
io.open(d + "/judge.txt", "w", encoding="utf-8", newline="\n").write(line + "\n")
print(line)
sys.exit(0 if not bad else 1)
