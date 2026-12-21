# -*- coding: utf-8 -*-
"""RI1 段 1d の締め（段 2 の依頼の 1-d）: UE の撮影の控え（Saved/Screenshots/XGearAuto/_archive）の 38 フォルダ（12-21 02:55 〜 11:29・段 1d の CC の撮り）を、確かめてから消す。
  Ric 2026-12-21 13:0x = 消す（docs/78 §5z-67）。範囲 = 下の FIRST 〜 LAST の名前・ちょうど 38 個・約 2.49 GiB。数が違えば消さない。
  確かめ = ① 数と始まりと終わりが Ric の決めた範囲と同じ ② 守る置き場（pkg_guard.PROTECTED）と重ならない ③ 守る物に見える名前が無い
          ④ 基準の画・REPORT・RUNBOOK・docs・台本が名指していない（追跡している物 + 未追跡の物・git grep。この台本の一覧は別の置き場）
          ⑤ 中身が画とログだけ ⑥ 中に別の所へ飛ぶ印（ジャンクション・リンク）が無い ⑦ UE のプロセスが 0（書いている最中に消さない）
  どれかに当たれば消さずに rc 3。消した名前の一覧 = C:/xgear_tools/ri1s2/arch_removed_s2.tsv
使い方: py -3 -X utf8 arch_clean_s1d.py count | delete"""
import io
import os
import re
import shutil
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = "C:/Users/佐藤　陸/prismfall/prismfall"
ARCH = "C:/UE/XGear5/Saved/Screenshots/XGearAuto/_archive"
LIST = "C:/xgear_tools/ri1s2/arch_removed_s2.tsv"
FIRST, LAST, COUNT = "20261221_025521", "20261221_112936", 38
sys.path.insert(0, REPO + "/tools/ue")
import pkg_guard  # noqa: E402

mode = sys.argv[1] if len(sys.argv) > 1 else "count"
BADNAME = re.compile(r"baseline|基準|控え|keep", re.I)
OKEXT = {".png", ".log"}
bad = []
names = sorted(os.listdir(ARCH))
target = [n for n in names if re.match(r"^\d{8}_\d{6}$", n) and FIRST <= n <= LAST and os.path.isdir(ARCH + "/" + n)]
other = [n for n in names if n not in target]
if len(target) != COUNT or not target or target[0] != FIRST or target[-1] != LAST:
    bad.append("範囲が Ric の決めた物と違う: %d 個・%s 〜 %s" % (len(target), target[0] if target else "-", target[-1] if target else "-"))
a = os.path.normcase(os.path.abspath(ARCH))
for q, _w in pkg_guard.PROTECTED:
    p = os.path.normcase(os.path.abspath(q))
    if p.startswith(a) or a.startswith(p):
        bad.append("守る置き場と重なる: " + p)
r = subprocess.run(["git", "-C", REPO, "grep", "-n", "-I", "--untracked", "-E", "|".join(n for n in target if n not in (FIRST, LAST)) or "x^"],
                   capture_output=True, text=True, encoding="utf-8", errors="replace")
for ln in [x for x in r.stdout.splitlines() if x.strip()][:20]:
    bad.append("名指している物: " + ln[:180])
r2 = subprocess.run(["git", "-C", REPO, "grep", "-n", "-I", "--untracked", "-E", FIRST + "|" + LAST], capture_output=True, text=True, encoding="utf-8", errors="replace")
for ln in [x for x in r2.stdout.splitlines() if x.strip() and "arch_clean_s2.py" not in x][:20]:
    bad.append("端のフォルダを名指している物: " + ln[:180])
rows, n_files, size, exts = [], 0, 0, {}
for n in target:
    d0 = ARCH + "/" + n
    k, s = 0, 0
    for root, dirs, files in os.walk(d0):
        for d in dirs:
            p = os.path.join(root, d)
            if os.path.islink(p) or os.path.isjunction(p):
                bad.append("別の所へ飛ぶ印: " + p)
            if BADNAME.search(d):
                bad.append("守る物に見える名前: " + p)
        for f in files:
            p = os.path.join(root, f)
            e = os.path.splitext(f)[1].lower()
            exts[e] = exts.get(e, 0) + 1
            k += 1
            s += os.path.getsize(p)
            if e not in OKEXT:
                bad.append("画とログでない物: " + p)
            if BADNAME.search(f):
                bad.append("守る物に見える名前: " + p)
    rows.append((n, k, s))
    n_files += k
    size += s
ps = subprocess.run(["tasklist", "/FO", "CSV", "/NH"], capture_output=True, text=True, encoding="cp932", errors="replace").stdout
live = [x for x in ps.splitlines() if re.search(r"UnrealEditor|XGear5", x)]
if live:
    bad.append("UE のプロセスが居る: %d" % len(live))
free0 = shutil.disk_usage("C:/").free
print("[ARCH] 消す範囲 = %s 〜 %s ｜ フォルダ %d・ファイル %d・%.2f GiB ｜ 種類 %s" % (
    target[0] if target else "-", target[-1] if target else "-", len(target), n_files, size / 2 ** 30, " ".join("%s %d" % kv for kv in sorted(exts.items()))))
print("[ARCH] 範囲の外で残す物 = %d 個（%s）" % (len(other), "・".join(other[:6])))
print("[ARCH] C: の空き（前）= %.2f GiB" % (free0 / 2 ** 30))
if bad:
    print("[ARCH] 🔴 当たった = 消さない（%d 件）" % len(bad))
    for b in bad[:20]:
        print("   " + b)
    sys.exit(3)
print("[ARCH] ✅ 確かめ 7 つとも通った")
if mode == "delete":
    with io.open(LIST, "w", encoding="utf-8") as fo:
        fo.write("フォルダ\tファイルの数\tバイト\n")
        for n, k, s in rows:
            fo.write("%s\t%d\t%d\n" % (n, k, s))
    done = 0
    for n in target:
        shutil.rmtree(ARCH + "/" + n)
        done += 1
    left = sorted(os.listdir(ARCH))
    free1 = shutil.disk_usage("C:/").free
    print("[ARCH] 消した %d フォルダ ｜ 残り %d 個（消す前の「残す物」%d 個と同じ = %s）｜ C: の空き（後）= %.2f GiB（+ %.2f GiB）｜ 一覧 = %s" % (
        done, len(left), len(other), left == other, free1 / 2 ** 30, (free1 - free0) / 2 ** 30, LIST))
