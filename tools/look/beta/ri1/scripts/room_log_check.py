# -*- coding: utf-8 -*-
"""確認部屋の窓のテスト（room_hold.ps1）が写した ue.log が、このランの物かを確かめる（網の監査 9 巡目 気づき 5・2026-12-23）。
  room_hold.ps1 は「起こした後に書かれた一番新しい XGear5*.log」を写す = 別の UE が並んで動くと、別のランのログ（XGear5_2.log）を写しうる。
  確かめ = command.txt（room_hold.ps1 が書いた起こす命令）の uproject より後ろ と、ue.log の「LogInit: Command Line:」の行の中身が 1 字ずつ同じか。
  使い方: py -3 -X utf8 room_log_check.py <room_<札> のフォルダ> [--append <oscap.txt>]   → 1 行を出す（✅ / 🔴）。終わりの値 0 / 1。
  --append = 同じ 1 行をそのファイルの末尾へ UTF-8 で足す（pwsh のパイプを通すと字が化けうる = 自分で書く）。
  🔸 UE は Command Line に exe と uproject を書かない（room_s2a〜c の ue.log で見た）= 比べるのは地図より後ろ。
"""
import io
import os
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

d = sys.argv[1]
APP = sys.argv[sys.argv.index("--append") + 1] if "--append" in sys.argv else ""
KEY = 'XGear5.uproject" '
TAG = "LogInit: Command Line:"


def rd(p):
    return io.open(p, encoding="utf-8-sig", errors="replace").read()


bad = []
want = got = ""
pc, pu = os.path.join(d, "command.txt"), os.path.join(d, "ue.log")
if not os.path.exists(pc):
    bad.append("command.txt が無い")
else:
    cmd = rd(pc).strip()
    if cmd.count(KEY) != 1:
        bad.append("command.txt に uproject の引数がちょうど 1 つ無い（%d）" % cmd.count(KEY))
    else:
        want = cmd.split(KEY, 1)[1].strip()
if not os.path.exists(pu):
    bad.append("ue.log が無い")
else:
    L = [l for l in rd(pu).splitlines() if TAG in l]
    if len(L) != 1:
        bad.append("ue.log の「%s」の行が %d 行（1 行のはず）" % (TAG, len(L)))
    else:
        got = L[0].split(TAG, 1)[1].strip()
if not bad and want != got:
    bad.append("ue.log の起こす命令が command.txt と違う = 別のランのログを写した疑い ｜ command.txt: %s ｜ ue.log: %s" % (want[-120:], got[-120:]))
line = ("🔴 ue.log の確かめ（監査 9 巡目 気づき 5）: " + " / ".join(bad)) if bad else ("✅ ue.log の確かめ（監査 9 巡目 気づき 5）: 起こす命令が command.txt と 1 字ずつ同じ（地図より後ろ %d 字）" % len(want))
print(line)
if APP:
    with io.open(APP, "a", encoding="utf-8", newline="\n") as fh:
        fh.write(line + "\n")
sys.exit(1 if bad else 0)
