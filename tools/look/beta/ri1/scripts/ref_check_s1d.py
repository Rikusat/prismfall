# -*- coding: utf-8 -*-
"""RI1 段 1d 手順 0（Ric 2026-12-21 02:17）: 戻せない変更をした物・する物を、基準の画・REPORT・RUNBOOK・docs・台本が指していないかを確かめる（UE なし・読むだけ）。
  jpg  = 段 1c で JPG に替えた PNG 1,568 枚（C:/xgear_tools/ri1s1c/PNG2JPG.tsv）
  arch = これから消す撮影の控え _archive の 97 フォルダ
  探す所 = ① リポジトリの追跡している物の全部（git grep）② git に入れていないリポジトリの中の物 ③ git の外の記録（C:/xgear_tools の下の小さい文の物 = md・txt・tsv・json・csv・py・sh・ps1・log）
          ④ 基準の登録（HUD の画素の基準・守る置き場 pkg_guard.PROTECTED・守る置き場の一覧 keep）
  指す形 = フォルダの道（前後の斜線どちらも）・PNG の名前。
使い方: py -3 -X utf8 ref_check_s1d.py jpg|arch"""
import collections
import io
import os
import re
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = "C:/Users/佐藤　陸/prismfall/prismfall"
TSV = "C:/xgear_tools/ri1s1c/PNG2JPG.tsv"
ARCH = "C:/UE/XGear5/Saved/Screenshots/XGearAuto/_archive"
OUT = "C:/xgear_tools"
TEXT = {".md", ".txt", ".tsv", ".json", ".csv", ".py", ".sh", ".ps1", ".log", ".jsonl", ".bat", ".done", ".html"}
sys.path.insert(0, REPO + "/tools/ue")
import pkg_guard  # noqa: E402


def git_lines(pat, fixed=False):
    r = subprocess.run(["git", "-C", REPO, "grep", "-n", "-I", "--untracked", "-F" if fixed else "-E", pat], capture_output=True, text=True, encoding="utf-8", errors="replace")
    return [ln for ln in r.stdout.splitlines() if ln.strip()]


def outside_files():
    for root, dirs, files in os.walk(OUT):
        dirs[:] = [d for d in dirs if d not in ("ref_private", ".git", "node_modules")]
        for f in files:
            if os.path.splitext(f)[1].lower() in TEXT:
                p = os.path.join(root, f).replace("\\", "/")
                try:
                    if os.path.getsize(p) <= 60 * 1024 * 1024:
                        yield p
                except OSError:
                    pass


def scan_outside(rx, skip):
    hit = collections.Counter()
    first = {}
    n = 0
    for p in outside_files():
        if any(s in p for s in skip):
            continue
        n += 1
        try:
            t = io.open(p, encoding="utf-8", errors="replace").read()
        except OSError:
            continue
        m = rx.search(t)
        if m:
            hit[p] += len(rx.findall(t))
            i = t.rfind("\n", 0, m.start()) + 1
            first[p] = t[i:i + 180].split("\n")[0]
    return n, hit, first


mode = sys.argv[1]
prot = [q.replace("\\", "/") for q, _w in pkg_guard.PROTECTED]
if mode == "jpg":
    rows = [ln.rstrip("\n").split("\t") for ln in io.open(TSV, encoding="utf-8")][1:]
    png = [r[0].replace("\\", "/") for r in rows]
    dirs = sorted({os.path.dirname(p) for p in png})
    tags = sorted({os.path.basename(d)[5:] for d in dirs}, key=lambda t: (-len(t), t))
    names = collections.Counter(os.path.basename(p) for p in png)
    print("[REF jpg] 替えた PNG %d 枚・フォルダ %d・名前の種類 %d" % (len(png), len(dirs), len(names)))
    # ① 道で指す（ri1s1c の shot_<札>）
    tagrx = "ri1s1c[\\\\/]+shot_(" + "|".join(tags) + ")([^A-Za-z0-9]|$)"
    a = git_lines(tagrx)
    print("--- 道で指す行（リポジトリ・未追跡も）= %d" % len(a))
    for ln in a[:40]:
        print("   " + ln[:230])
    b = [ln for ln in git_lines("shot_(" + "|".join(tags) + ")[\\\\/\"'`]") if "ri1" in ln]
    print("--- shot_<札> だけで指す行（ri1 の物）= %d" % len(b))
    for ln in b[:40]:
        print("   " + ln[:230])
    # ② 名前で指す（PNG の名前そのもの）
    cnt = 0
    for nm in sorted(names):
        h = git_lines(nm, fixed=True)
        if h:
            cnt += 1
            print("   名前 %s ← %s" % (nm, " ／ ".join(x[:130] for x in h[:3])))
    print("--- PNG の名前で指す物 = %d 種" % cnt)
    # ③ git の外の記録
    rx = re.compile(r"ri1s1c[\\/]+shot_(?:" + "|".join(tags) + r")[\\/]+[A-Za-z0-9_]+\.png")
    n, hit, first = scan_outside(rx, ("ri1s1c/PNG2JPG.tsv",))
    print("--- git の外の文の物 %d 個のうち、替えた PNG の道を含む物 = %d" % (n, len(hit)))
    for p, k in hit.most_common(40):
        print("   %d 回 %s ｜ %s" % (k, p, first[p][:150]))
    # ④ 基準・守る置き場
    over = [q for q in prot for d in dirs if d.lower().startswith(q.lower()) or q.lower().startswith(d.lower())]
    print("--- 守る置き場（PROTECTED %d 件）と重なる物 = %d" % (len(prot), len(over)))
else:
    names = sorted(os.listdir(ARCH))
    print("[REF arch] フォルダ %d（%s 〜 %s）" % (len(names), names[0], names[-1]))
    odd = [n for n in names if not re.match(r"^20261(220|221)_\d{6}$", n)]
    print("--- 名前が日付の形でない物 = %d %s" % (len(odd), odd[:5]))
    a = git_lines("|".join(names))
    print("--- フォルダの名前で指す行（リポジトリ・未追跡も）= %d" % len(a))
    for ln in a[:40]:
        print("   " + ln[:230])
    rx = re.compile("|".join(names))
    n, hit, first = scan_outside(rx, ())
    print("--- git の外の文の物 %d 個のうち、フォルダの名前を含む物 = %d" % (n, len(hit)))
    for p, k in hit.most_common(60):
        print("   %d 回 %s ｜ %s" % (k, p, first[p][:150]))
    b = [ln for ln in git_lines("_archive") if re.search(r"XGearAuto", ln)]
    print("--- 「XGearAuto/_archive」を指す行 = %d" % len(b))
    for ln in b[:40]:
        print("   " + ln[:210])
    over = [q for q in prot if q.lower().startswith(ARCH.lower()) or ARCH.lower().startswith(q.lower())]
    print("--- 守る置き場（PROTECTED %d 件）と重なる物 = %d" % (len(prot), len(over)))
    ext = collections.Counter()
    size = 0
    nf = 0
    for root, _d, files in os.walk(ARCH):
        for f in files:
            ext[os.path.splitext(f)[1].lower()] += 1
            nf += 1
            size += os.path.getsize(os.path.join(root, f))
    print("--- 中身 = ファイル %d・%.2f GiB・種類 %s" % (nf, size / 2 ** 30, dict(ext)))
