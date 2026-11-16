# -*- coding: utf-8 -*-
"""C-4H: 坂の周回の総括の 1 行の要約。 py -3 -X utf8 slope_sum.py <log>"""
import io, re, sys
sys.stdout.reconfigure(encoding="utf-8")
L = io.open(sys.argv[1], encoding="utf-8", errors="replace").read().splitlines()
n = 0
for l in L:
    m = re.search(r"総括 (\d+) 秒・機体 (\d+) ｜ stall (\d+) 回.*落下 (\d+) 回・区間が進まない (\d+) 回.*周回 最少 ([\d.]+) 回 / 平均 ([\d.]+) 回.*最高速 ([\d.]+) m/s・押している間の下位 10% ([-\d.]+) m/s・最低 ([-\d.]+).*継ぎ目の超過 最大 ([-\d.]+)cm・2cm 超 (\d+) フレーム", l)
    if m:
        n += 1
        print("総括: %s 秒・%s 機 stall %s 落下 %s 進まない %s ｜ 周回 最少 %s 平均 %s ｜ 最高速 %s・下位 10%% %s・最低 %s m/s ｜ 継ぎ目 %scm（2cm 超 %s）" % m.groups())
    m = re.search(r"\[CC-BOOST\] 坂の周回.*", l)
    if m: print(m.group(0)[:150])
d = [l for l in L if "[CC-DROP] 降下 " in l]
m = [re.search(r"落差 ([\d.]+)m を ([\d.]+) 秒", l) for l in d]
if d: print("降下 %d 回・落差 %s m・秒 %s" % (len(d), sorted(set(x.group(1) for x in m if x)), sorted(set(x.group(2) for x in m if x))))
bad = [l for l in L if "[CC-STALL]" in l or "[CC-FALL]" in l or "[CC-STUCK]" in l or "GPU Crashed" in l]
for l in bad[:6]: print("🔴", l.split("LogTemp: ", 1)[-1][:200])
if n == 0: print("🔴 総括の行が無い")
