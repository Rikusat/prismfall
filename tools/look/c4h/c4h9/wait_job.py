# -*- coding: utf-8 -*-
"""C-4H 段 9（Ric 2026-11-19「1 本ずつ前景で回す・返事を終えて裏で待たない」= 段 9 の前半で、通知待ちの間にメモリ不足で止められた）:
   裏で起こした 1 本の工程を、ターンの中の前景で待つ（1 回 ≤ 570 秒 = 前景の上限 600 秒の内）。終わり方を 3 通りとも拾う:
     ① 終わりの印（ラッパーが最後に書くファイル）がある → その中身（rc）を出す = 成功か FAIL
     ② 印が無く、UE も python（ready）も居ない → 「止められた」と出す（回し直さない = Ric の指示を待つ）
     ③ 印が無く、まだ居る → ログの最後の行と UE・python の数を出して返る（もう一度呼ぶ）
   py -3 -X utf8 wait_job.py <印のファイル> <ログ> [待つ秒 = 570]"""
import os
import subprocess
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
mark, log = sys.argv[1], sys.argv[2]
lim = float(sys.argv[3]) if len(sys.argv) > 3 else 570.0


def procs():
    try:
        out = subprocess.run(["tasklist"], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
    except Exception:  # noqa: BLE001
        return -1, -1
    ue = sum(1 for l in out.splitlines() if l.lower().startswith("unrealeditor"))
    py = sum(1 for l in out.splitlines() if l.lower().startswith(("python.exe", "py.exe")))
    return ue, py


def last_line():
    try:
        with open(log, "rb") as fh:
            data = fh.read()[-4000:].decode("utf-8", errors="replace").strip().splitlines()
        return data[-1][:220] if data else "（ログが空）"
    except Exception as e:  # noqa: BLE001
        return "（ログを読めない: %r）" % e


t0 = time.time()
gone_since = None
while True:
    if os.path.exists(mark):
        print("① 終わった: %s ｜ 待った %.0f 秒 ｜ ログの最後: %s" % (open(mark, encoding="utf-8", errors="replace").read().strip(), time.time() - t0, last_line()))
        sys.exit(0)
    ue, py = procs()
    if ue == 0 and py == 0:
        gone_since = gone_since or time.time()
        if time.time() - gone_since > 20:          # 印を書く間の短い空きは待つ
            print("② 🔴 止められた（印が無く、UE も python も居ない）｜ ログの最後: %s" % last_line())
            sys.exit(2)
    else:
        gone_since = None
    if time.time() - t0 >= lim:
        print("③ まだ走っている（%.0f 秒待った・UE %d・python %d）｜ ログの最後: %s" % (time.time() - t0, ue, py, last_line()))
        sys.exit(3)
    time.sleep(10)
