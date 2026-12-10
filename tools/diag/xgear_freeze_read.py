# -*- coding: utf-8 -*-
"""xgear_freeze_read.py — xgear_freeze_mon.py の記録を区間ごとに読む（読むだけ）。

  py -3 -X utf8 tools/diag/xgear_freeze_read.py <記録のフォルダ> [--win "名前=HH:MM:SS-HH:MM:SS" …]

区間を渡さない時 = events.log の「新しい起動」「ロール =」「相 = 試合」「試合の途中で抜けた」の行から、起動ごと・試合ごとに自分で切る。
欄ごとに 最小・中央・最大 と、区間の始め 10 秒と終わり 10 秒の平均（増え続けているか）を出す。
"""
import csv
import os
import re
import statistics
import sys


def tsec(s):
    h, m, x = s.split(":")
    return int(h) * 3600 + int(m) * 60 + float(x)


def main():
    d = sys.argv[1]
    wins = []
    for i, a in enumerate(sys.argv):
        if a == "--win":
            nm, r = sys.argv[i + 1].split("=")
            a0, a1 = r.split("-")
            wins.append((nm, tsec(a0), tsec(a1)))
    rows = []
    with open(os.path.join(d, "mon.csv"), encoding="utf-8") as f:
        for r in csv.DictReader(f):
            try:
                r["_t"] = tsec(r["time"])
            except Exception:  # noqa: BLE001
                continue
            rows.append(r)
    print("記録: %d 行・%s 〜 %s・行の間が 1.5 秒を越えた所 %d" % (len(rows), rows[0]["time"], rows[-1]["time"], sum(1 for a, b in zip(rows, rows[1:]) if b["_t"] - a["_t"] > 1.5)))
    if not wins:
        ev = open(os.path.join(d, "events.log"), encoding="utf-8", errors="replace").read().splitlines()
        marks = []
        for l in ev:
            t = tsec(l.split(" ｜ ")[0])
            if "新しい起動" in l:
                marks.append((t, "起動"))
            elif "[CC-FLOW] ロール = " in l:
                marks.append((t, "役 " + re.search(r"ロール = (\S+)", l).group(1)))
            elif "相 = 試合（出撃）" in l:
                marks.append((t, "出撃"))
            elif "試合の途中で抜けた → レベル再読込" in l:
                marks.append((t, "抜けた"))
            elif "相 = 決着" in l or "相 = 終わり" in l or "[CC-FLOW] 試合 → リザルト" in l:
                marks.append((t, "決着"))
        for t, k in marks:
            print("  印 %02d:%02d:%02d %s" % (int(t // 3600), int(t % 3600 // 60), int(t % 60), k))
    cols = [("free_phys_mb", "物理メモリの空き MB"), ("commit_mb", "予約済み（コミット）MB"), ("pagefile_pct", "ページファイルの使用 %"), ("pages_in_s", "ページの読み戻し /秒"),
            ("pages_out_s", "ページの書き出し /秒"), ("ue_ws_mb", "UE の作業セット MB"), ("ue_private_mb", "UE の private MB"), ("ue_cpu_pct", "UE の CPU %（全コア）"),
            ("cpu_pct", "CPU %"), ("core_max_pct", "コアの最大 %"), ("cpu_perf_pct", "CPU の出せる速さ %"), ("gpu_temp_c", "GPU の温度 ℃"), ("gpu_util_pct", "GPU の使用率 %"),
            ("gpu_power_w", "GPU の電力 W"), ("gpu_mem_mb", "GPU のメモリ MB"), ("gpu_fan_pct", "GPU のファン %"), ("C_write_kbs", "C: 書き KB/s"), ("C_lat_ms", "C: 1 回の時間 ms"),
            ("C_queue", "C: 待ちの数"), ("D_write_kbs", "D: 書き KB/s"), ("D_read_kbs", "D: 読み KB/s"), ("D_lat_ms", "D: 1 回の時間 ms"), ("ue_fps_est", "UE の fps（見積もり）"),
            ("late_ms", "記録の遅れ ms"), ("wr_ms", "記録の書き込み ms"), ("mon_cpu_pct", "記録の台本の CPU %")]
    for nm, a0, a1 in wins:
        seg = [r for r in rows if a0 <= r["_t"] < a1]
        print("\n== %s（%d 行）==" % (nm, len(seg)))
        if not seg:
            continue
        thr = sorted(set(r["gpu_throttle"] for r in seg))
        ps = sorted(set(r["gpu_pstate"] for r in seg))
        print("| 欄 | 最小 | 中央 | 最大 | 始めの 10 秒 | 終わりの 10 秒 |")
        print("|---|---:|---:|---:|---:|---:|")
        for c, lab in cols:
            v = []
            for r in seg:
                try:
                    v.append(float(r[c]))
                except Exception:  # noqa: BLE001
                    pass
            if not v:
                print("| %s | — | — | — | — | — |" % lab)
                continue
            h, t = v[:10], v[-10:]
            print("| %s | %.1f | %.1f | %.1f | %.1f | %.1f |" % (lab, min(v), statistics.median(v), max(v), sum(h) / len(h), sum(t) / len(t)))
        print("GPU の絞りの理由（ビット）: %s ｜ pstate: %s" % (" ".join(thr), " ".join(ps)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
