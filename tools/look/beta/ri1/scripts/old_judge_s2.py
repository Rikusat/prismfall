# RI1 段 2: 旧の台本（自分で ✅ / 🔴 を書く台本 = 30・37 など）を口 0 のまま回したランを、前の基準のランと比べて 1 行を出す
#   使い方: py -3 -X utf8 old_judge_s2.py <ort_<札> の置き場> <台本の番号> <基準のログ>
#   線: 台本 N の行の ✅ の数 = 基準の ✅ の数・🔴 0・各 ①〜⑨ の印が基準と同じ並び（印の欠け = 🔴）
#   🔸 ✅ は台本自身の判定（台本の線は前の段で決めた物）。ここは「前と同じだけ通ったか」を見る。
import io
import re
import sys

d, n, ref = sys.argv[1].rstrip("/\\"), sys.argv[2], sys.argv[3]

def rows(path):
    out = []
    for l in io.open(path, encoding="utf-8", errors="replace"):
        m = re.search(r"台本 %s ([①-⑨])" % n, l)
        if m and ("✅" in l or "🔴" in l):
            out.append((m.group(1), "✅" in l and "🔴" not in l))
    return out

now = rows(d + "/ue.log")
base = rows(ref)
nok, bok = sum(1 for _, k in now if k), sum(1 for _, k in base if k)
nred = sum(1 for _, k in now if not k)
marks_now, marks_base = [m for m, _ in now], [m for m, _ in base]
bad = []
if not base:
    bad.append("基準のログに台本 %s の判定の行が無い（%s）" % (n, ref))
if not now:
    bad.append("今のランに台本 %s の判定の行が無い = 台本が動いていない" % n)
if nred:
    bad.append("🔴 の行 %d" % nred)
if nok != bok:
    bad.append("✅ の数 %d（基準 %d）" % (nok, bok))
if marks_now != marks_base:
    bad.append("印の並び %s（基準 %s）" % ("".join(marks_now), "".join(marks_base)))
line = "%s 旧の台本 %s（口 0）: ✅ %d 行（基準 %d 行・%s）・🔴 %d ｜ 印 %s%s" % (
    "✅" if not bad else "🔴", n, nok, bok, ref.replace("\\", "/").split("/")[-1], nred, "".join(marks_now), "" if not bad else " ｜ 🔴 " + " / ".join(bad))
io.open(d + "/judge.txt", "w", encoding="utf-8", newline="\n").write(line + "\n")
print(line)
sys.exit(0 if not bad else 1)
