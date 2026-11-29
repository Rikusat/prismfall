# -*- coding: utf-8 -*-
"""m3d_run.py — ハローベイスンの書き出し（Muse 向け・docs/98）の UE ラン 1 本を回す。

- UE の工程の印（tools/xgear_runlock.py）を取ってから -game で起動する（同時実行の事故を避ける）。
- 中の仕事は UE の Python（-ExecCmds の `py <台本>`）がする。この道具は起動・時間切れ・ログの退避だけ。
- 使い方: py -3 -X utf8 m3d_run.py <UE の中で走る台本.py> --tag <札> [--timeout 秒] [--res 1600x900] [--exec "xgear.X 1, ..."]
"""
import argparse
import os
import shutil
import subprocess
import sys
import time

REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
sys.path.insert(0, os.path.join(REPO, "tools"))
sys.dont_write_bytecode = True
# 🔴 錠の持ち主の印 = CC（2026-11-29 = 印を付け忘れて「by: ric」と出た件の直し）。acquire が読む環境変数
os.environ["XGEAR_RUN_BY"] = "cc"
from xgear_runlock import acquire, release  # noqa: E402

ED = r"C:\Program Files\Epic Games\UE_5.7\Engine\Binaries\Win64\UnrealEditor.exe"
UP = r"C:\UE\XGear5\XGear5.uproject"
MAP = "/Game/XGear/Maps/XGear_CCK_HaloB"
UE_LOG = r"C:\UE\XGear5\Saved\Logs\XGear5.log"
WORK = os.path.dirname(os.path.abspath(__file__))
DONE_MARK = os.path.join(WORK, "_ue_done.txt")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("script")
    ap.add_argument("--tag", default="run")
    ap.add_argument("--timeout", type=int, default=660)   # 🔴 Ric 2026-11-29: 1 本のジョブは 10 分前後まで（GPU を長く占めない）
    ap.add_argument("--res", default="1600x900")
    ap.add_argument("--exec", dest="ex", default="")
    a = ap.parse_args()
    script = os.path.abspath(a.script).replace("\\", "/")
    if any(ord(ch) > 127 or ch in " ," for ch in script):
        print("[M3D] 台本の道に ASCII 以外・空白・カンマがある = UE の py が読めない: " + script)
        sys.exit(2)
    if not acquire("map3d export (docs/98) " + a.tag):
        sys.exit(3)
    try:
        if os.path.exists(DONE_MARK):
            os.remove(DONE_MARK)
        rx, ry = a.res.split("x")
        ex = "xgear.Shell 0"
        if a.ex:
            ex += ", " + a.ex
        ex += ", py " + script
        cmd = [ED, UP, MAP, "-game", "-RenderOffscreen", "-ResX=" + rx, "-ResY=" + ry,
               "-unattended", "-nosplash", "-log", "-XGearNoSavedSettings", "-ExecCmds=" + ex]
        print("[M3D] 起動 " + time.strftime("%H:%M:%S") + " : " + " ".join(cmd[2:]), flush=True)
        t0 = time.time()
        p = subprocess.Popen(cmd)
        rc = None
        while True:
            rc = p.poll()
            if rc is not None:
                break
            if time.time() - t0 > a.timeout:
                print("[M3D] 🔴 時間切れ %d 秒 = 止める" % a.timeout, flush=True)
                subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)], capture_output=True)
                rc = -999
                break
            time.sleep(2.0)
        dur = time.time() - t0
        os.makedirs(os.path.join(WORK, "logs"), exist_ok=True)
        dst = os.path.join(WORK, "logs", a.tag + ".log")
        try:
            if os.path.getmtime(UE_LOG) >= t0 - 5:
                shutil.copy2(UE_LOG, dst)
            else:
                print("[M3D] ⚠ UE のログが古い（このランの物でない）: " + UE_LOG, flush=True)
        except OSError as e:
            print("[M3D] ⚠ ログを写せない: %s" % e, flush=True)
        print("[M3D] 終了 rc=%s・%.0f 秒・印 %s・ログ %s" % (rc, dur, "在る" if os.path.exists(DONE_MARK) else "無い", dst), flush=True)
    finally:
        release()


if __name__ == "__main__":
    main()
