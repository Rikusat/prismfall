# -*- coding: utf-8 -*-
"""RI1 段 2（段 1d の締めを含む）: ゲートが 1 つ終わるたびに、結果の行を data/gates_s2.txt へ写してコミットして push する（Ric 2026-12-20 23:26「通るたびにコミット」・段 1d の gate_log_s1d.py の写し）。
  通った = 終わりの印の rc が 0 で、結果のファイルの行が --ok の形に当たる時だけ。通らなければ 🔴 の行を書き、rc 1 で終わる（コミットもする = 落ちた事も残す）。
  🔴 札の使い回しで前の結果を読まない: 終わりの印の時刻が --after（既定 = この道具を呼ぶ 40 分前）より古ければ通さない。
使い方: py -3 -X utf8 gate_log.py <名前> <終わりの印 .done> <結果のファイル> --pick <行を選ぶ正規表現> --ok <通ったと言える正規表現> [--after-min 40] [--also <一緒にコミットするファイル>…]"""
import argparse
import io
import os
import re
import subprocess
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = "C:/Users/佐藤　陸/prismfall/prismfall"
LOG = "tools/look/beta/ri1/data/gates_s2.txt"
ap = argparse.ArgumentParser()
ap.add_argument("name")
ap.add_argument("done")
ap.add_argument("res")
ap.add_argument("--pick", required=True)
ap.add_argument("--ok", required=True)
ap.add_argument("--after-min", type=float, default=40.0)
ap.add_argument("--also", nargs="*", default=[])
ap.add_argument("--after-at", default="")   # "YYYY-mm-dd HH:MM" より後の終わりの印だけ通す（接続切れの後に、前に済んだランを書く時。札が 1 回だけ走った事は jobs.txt で確かめてから）
ap.add_argument("--no-commit", action="store_true")   # 行だけ書く（何行かを 1 つのコミットにまとめる時）
a = ap.parse_args()
why = ""
dtxt = io.open(a.done, encoding="utf-8", errors="replace").read().strip() if os.path.exists(a.done) else ""
m = re.search(r"rc=(\d+)", dtxt)
rc = int(m.group(1)) if m else 99
age = (time.time() - os.path.getmtime(a.done)) / 60.0 if dtxt else 1e9
line = ""
if os.path.exists(a.res):
    for ln in io.open(a.res, encoding="utf-8", errors="replace"):
        if re.search(a.pick, ln):
            line = ln.strip()
if a.after_at:
    fresh = bool(dtxt) and os.path.getmtime(a.done) >= time.mktime(time.strptime(a.after_at, "%Y-%m-%d %H:%M"))
else:
    fresh = age <= a.after_min
good = rc == 0 and bool(line) and re.search(a.ok, line) is not None and fresh
if not dtxt:
    why = "終わりの印が無い"
elif rc != 0:
    why = "rc=%d" % rc
elif not line:
    why = "結果の行が無い"
elif not fresh:
    why = ("終わりの印が %s より前 = 前の結果" % a.after_at) if a.after_at else ("終わりの印が %.0f 分前 = 前の結果" % age)
elif not good:
    why = "行が通った形でない"
row = "%s ｜ %s %s ｜ %s ｜ %s%s" % (time.strftime("%m-%d %H:%M:%S"), "✅" if good else "🔴", a.name, dtxt, line[:260], (" ｜ 🔴 " + why) if why else "")
new = not os.path.exists(os.path.join(REPO, LOG))
with io.open(os.path.join(REPO, LOG), "a", encoding="utf-8", newline="\n") as f:
    if new:
        f.write("# RI1 段 2 のゲート（版は札の字で分かる = 行の中の札）: 1 行 = 1 つ（書いた時刻 ｜ 通ったか と 名前 ｜ 終わりの印 ｜ 結果の行）。元のファイル = C:/xgear_tools/ri1s2/gates/\n")
    f.write(row + "\n")
print(row)
if a.no_commit:
    sys.exit(0 if good else 1)
subprocess.run(["git", "add", LOG] + a.also, cwd=REPO, check=True, capture_output=True)
msg = "RI1 段 2 のゲート: %s %s\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>" % (a.name, "✅" if good else "🔴（" + why + "）")
r = subprocess.run(["git", "commit", "-q", "-m", msg], cwd=REPO, capture_output=True, text=True, encoding="utf-8", errors="replace")
p = subprocess.run(["git", "push", "-q"], cwd=REPO, capture_output=True, text=True, encoding="utf-8", errors="replace")
h = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=REPO, capture_output=True, text=True).stdout.strip()
print("コミット %s ｜ commit rc=%d ・ push rc=%d%s" % (h, r.returncode, p.returncode, (" 🔴 " + (r.stderr + p.stderr)[-200:]) if r.returncode or p.returncode else ""))
sys.exit(0 if good else 1)
