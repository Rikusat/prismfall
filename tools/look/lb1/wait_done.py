# -*- coding: utf-8 -*-
"""前景で待つ（ターンを終えない）。引数 = 完了の印のファイル名（lb0/ の中）/ 秒の上限 / 途中経過を見るログ"""
import io
import os
import subprocess
import sys
import time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
S = os.path.dirname(os.path.abspath(__file__)) + os.sep
name = sys.argv[1]
limit = float(sys.argv[2]) if len(sys.argv) > 2 else 570.0
log = sys.argv[3] if len(sys.argv) > 3 else None
t0 = time.time()
while time.time() - t0 < limit:
    if os.path.exists(S + name):
        print(io.open(S + name, encoding="utf-8", errors="replace").read().strip())
        sys.exit(0)
    time.sleep(3)
if log and os.path.exists(S + log):
    tail = io.open(S + log, encoding="utf-8", errors="replace").read().splitlines()[-3:]
    print("\n".join(x[:200] for x in tail))
try:
    n = len([f for f in os.listdir(r"C:\UE\XGear5\Saved\Screenshots\XGearAuto") if f.startswith("frame_")])
    print("frames so far:", n)
except OSError:
    pass
try:
    r = subprocess.run(["powershell", "-NoProfile", "-Command", "[int]((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1024)"], capture_output=True, text=True, timeout=20)
    print("free MB:", r.stdout.strip(), time.strftime("%H:%M:%S"))
except Exception as e:  # noqa: BLE001
    print("mem?", e)
print("STILL_RUNNING")
