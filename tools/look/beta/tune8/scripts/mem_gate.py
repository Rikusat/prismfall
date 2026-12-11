# -*- coding: utf-8 -*-
"""tune8（Ric 2026-12-12 00:40「空きメモリが 2 GB を切りそうになったら、ビルドの前に一度止まって報告する」）: ビルドと UE のジョブの前に打つ門（読むだけ）。

  py -3 -X utf8 tools/look/beta/tune8/scripts/mem_gate.py [札]

  線（UE が動いていない時に測る。どれか 1 つでも破れば 終了コード 1 = 起こさずに止まって Ric へ報告）:
    ① UnrealEditor が 0 個（Ric の確認部屋が開いていない・前のジョブが残っていない）
    ② 空きの物理メモリ ≥ 4,500 MB
    ③ コミットの余り（上限 − 今）≥ 9,000 MB
    ④ C: の空き ≥ 12 GB
  線の根拠（tune7 の見張りの記録 C:/xgear_tools/monitor/20261211_t7/mon.csv を数えた）:
    UE が無い間 = 空きの中央 6,729 MB・下から 5% 5,050 MB・最小 2,733 MB ／ UE のジョブの間 = 中央 2,796 MB・2 GB を切った秒 15.9%・最小 576 MB
    = ジョブ 1 本は空きを約 3.9 GB 使う。ジョブの間の「2 GB」は線に出来ない（tune7 は 15.9% の秒で切っていた）。
    Ric の確認部屋が開いていた 00:00〜00:19 = 空き 1.6〜2.2 GB・コミット 26.5〜27.0 GB / 上限 32.7 GB = そこへもう 1 つ UE を起こすとコミットが尽きる。
  結果は C:/xgear_tools/tune8/mem_gate.log に 1 行ずつ足す（消さない）。
"""
import ctypes
import datetime
import os
import shutil
import subprocess
import sys


class MEMSTAT(ctypes.Structure):
    _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong), ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong), ("ullTotalVirtual", ctypes.c_ulonglong),
                ("ullAvailVirtual", ctypes.c_ulonglong), ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]


def main():
    tag = sys.argv[1] if len(sys.argv) > 1 else "-"
    m = MEMSTAT()
    m.dwLength = ctypes.sizeof(MEMSTAT)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    free_mb = m.ullAvailPhys / 1048576.0
    commit_left_mb = m.ullAvailPageFile / 1048576.0
    commit_limit_mb = m.ullTotalPageFile / 1048576.0
    disk_gb = shutil.disk_usage("C:/").free / 1073741824.0
    out = subprocess.run(["tasklist"], capture_output=True, text=True, errors="replace").stdout.lower()
    ue = out.count("unrealeditor")
    rows = [("UnrealEditor 0 個", ue == 0, "%d 個" % ue), ("空きの物理メモリ ≥ 4500 MB", free_mb >= 4500, "%.0f MB" % free_mb),
            ("コミットの余り ≥ 9000 MB", commit_left_mb >= 9000, "%.0f MB（上限 %.0f）" % (commit_left_mb, commit_limit_mb)), ("C: の空き ≥ 12 GB", disk_gb >= 12, "%.1f GB" % disk_gb)]
    ok = all(r[1] for r in rows)
    line = "%s %s %s ｜ %s" % (datetime.datetime.now().strftime("%m-%d %H:%M:%S"), tag, "✅" if ok else "🔴 止まって報告", " ・ ".join("%s %s = %s" % ("✅" if r[1] else "🔴", r[0], r[2]) for r in rows))
    os.makedirs("C:/xgear_tools/tune8", exist_ok=True)
    with open("C:/xgear_tools/tune8/mem_gate.log", "a", encoding="utf-8") as f:
        f.write(line + "\n")
    print("[MEM-GATE] " + line)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
