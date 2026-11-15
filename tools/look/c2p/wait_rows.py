# -*- coding: utf-8 -*-
"""Foreground wait (do not end the turn): wait until rows `run<i>|` exist in a gate runs file. args: runs file, i, [limit sec = 570]"""
import io
import os
import subprocess
import sys
import time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
path, tag = sys.argv[1], "run%s|" % sys.argv[2]
limit = float(sys.argv[3]) if len(sys.argv) > 3 else 570.0
t0 = time.time()
mt0 = os.path.getmtime(path) if os.path.exists(path) else 0.0
while time.time() - t0 < limit:
    if os.path.exists(path) and os.path.getmtime(path) > mt0:
        rows = [l for l in io.open(path, encoding="utf-8", errors="replace").read().splitlines() if l.startswith(tag)]
        if rows:
            ok = sum(1 for l in rows if "✅" in l)
            ng = sum(1 for l in rows if "❌" in l or "未測定" in l)
            print("%s rows %d ok %d ng %d %s" % (tag, len(rows), ok, ng, time.strftime("%H:%M:%S")))
            for l in rows:
                if "❌" in l or "未測定" in l:
                    print(l[:260])
            sys.exit(0)
    time.sleep(4)
print("still waiting", time.strftime("%H:%M:%S"))
try:
    r = subprocess.run(["powershell", "-NoProfile", "-Command", "[int]((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1024)"], capture_output=True, text=True, timeout=20)
    print("free MB:", r.stdout.strip())
except Exception:  # noqa: BLE001
    pass
