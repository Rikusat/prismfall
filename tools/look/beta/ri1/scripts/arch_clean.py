# -*- coding: utf-8 -*-
"""RI1 段 1b 手順 2: UE の撮りの控え（Saved/Screenshots/XGearAuto/_archive）の 2026-12-18〜12-20 の分を、確かめてから消す（Ric 2026-12-20 = 消す・docs/78 §5z-63）。
  確かめ = ① 日付の範囲の外のフォルダは触らない ② 守る置き場（tools/ue/pkg_guard.py の PROTECTED）と重ならない ③ 名前に Baseline・基準・控え・keep を含む物が無い
          ④ フォルダの名前（時刻）が、リポジトリの追跡している文書とスクリプトに出てこない（git grep）⑤ 中に画（png / jpg）と HUD の箱の文（txt / json / csv）以外の物が無い
  どれかに当たれば消さずに rc 3（当たった物を名指す）。
使い方: py -3 -X utf8 arch_clean.py count   （数えるだけ）
        py -3 -X utf8 arch_clean.py delete  （確かめが全部通った時だけ消す）"""
import os
import re
import shutil
import subprocess
import sys

REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
ARCH = r"C:\UE\XGear5\Saved\Screenshots\XGearAuto\_archive"
sys.path.insert(0, os.path.join(REPO, "tools", "ue"))
import pkg_guard  # noqa: E402

DAY = re.compile(r"^(20261218|20261219|20261220)_\d{6}$")
BADNAME = re.compile(r"baseline|基準|控え|keep", re.I)
OKEXT = {".png", ".jpg", ".jpeg", ".txt", ".json", ".csv", ".log"}
mode = sys.argv[1] if len(sys.argv) > 1 else "count"

names = sorted(os.listdir(ARCH))
target = [n for n in names if DAY.match(n) and os.path.isdir(os.path.join(ARCH, n))]
other = [n for n in names if n not in target]
bad = []
# ② 守る置き場と重ならない
prot = [os.path.normcase(os.path.abspath(q)) for q, _w in pkg_guard.PROTECTED]
a = os.path.normcase(os.path.abspath(ARCH))
for q in prot:
    if q.startswith(a) or a.startswith(q):
        bad.append("守る置き場と重なる: " + q)
# ④ 名前が文書に出てこない（追跡している物の全部を 1 回で）
pat = "|".join(target) if target else "x^"
r = subprocess.run(["git", "-C", REPO, "grep", "-l", "-E", pat], capture_output=True, text=True, encoding="utf-8", errors="replace")
hits = [ln for ln in r.stdout.splitlines() if ln.strip()]
for h in hits:
    bad.append("文書かスクリプトが名指す: " + h)
# 文書が「_archive/<日付>」の形で広く指していないか（日付だけの名指し）
r2 = subprocess.run(["git", "-C", REPO, "grep", "-n", "-E", r"_archive[\\/](2026121[89]|20261220)"], capture_output=True, text=True, encoding="utf-8", errors="replace")
for ln in r2.stdout.splitlines()[:10]:
    bad.append("文書が日付で指す: " + ln[:160])
n_files = 0
size = 0
exts = {}
for n in target:
    if BADNAME.search(n):
        bad.append("名前が守る物に見える: " + n)
    for root, dirs, files in os.walk(os.path.join(ARCH, n)):
        for d in dirs:
            if BADNAME.search(d):
                bad.append("中のフォルダの名前が守る物に見える: " + os.path.join(root, d))
        for f in files:
            p = os.path.join(root, f)
            e = os.path.splitext(f)[1].lower()
            exts[e] = exts.get(e, 0) + 1
            n_files += 1
            size += os.path.getsize(p)
            if e not in OKEXT:
                bad.append("画と文でない物: " + p)
            if BADNAME.search(f):
                bad.append("ファイルの名前が守る物に見える: " + p)
free0 = shutil.disk_usage("C:\\").free
print("[ARCH] 消す範囲 = %s 〜 %s ｜ フォルダ %d・ファイル %d・%.2f GB ｜ 種類 %s" % (
    target[0] if target else "-", target[-1] if target else "-", len(target), n_files, size / 1e9, " ".join("%s %d" % kv for kv in sorted(exts.items()))))
print("[ARCH] 範囲の外で残す物 = %d 個（%s）" % (len(other), "・".join(other[:6]) + ("…" if len(other) > 6 else "")))
print("[ARCH] C: の空き（前）= %.2f GB" % (free0 / 1e9))
if bad:
    print("[ARCH] 🔴 当たった = 消さない（%d 件）" % len(bad))
    for b in bad[:20]:
        print("   " + b)
    sys.exit(3)
print("[ARCH] ✅ 確かめ 5 つとも通った（守る置き場と重ならない・守る物の名前なし・文書とスクリプトの名指しなし・画と文だけ）")
if mode == "delete":
    for n in target:
        shutil.rmtree(os.path.join(ARCH, n))
    free1 = shutil.disk_usage("C:\\").free
    print("[ARCH] 消した %d フォルダ ｜ C: の空き（後）= %.2f GB（+ %.2f GB）" % (len(target), free1 / 1e9, (free1 - free0) / 1e9))
