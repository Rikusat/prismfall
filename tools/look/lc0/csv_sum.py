# -*- coding: utf-8 -*-
"""UE の csvprofile の表を読む: 窓（起動からの秒）の平均。使い方: py -3 csv_sum.py <csv> [t0 t1] [--json out]"""
import csv, io, sys, json
sys.stdout.reconfigure(encoding="utf-8")
p = sys.argv[1]
nums = [a for a in sys.argv[2:] if not a.startswith("--")]
t0, t1 = (float(nums[0]), float(nums[1])) if len(nums) >= 2 else (60.0, 180.0)
r = csv.reader(io.open(p, encoding="utf-8", errors="replace"))
hdr = next(r)
ix = {h: i for i, h in enumerate(hdr)}
fi = ix["FrameTime"]
t = 0.0
acc = {}
n = 0
worst = 0.0
for row in r:
    if len(row) < len(hdr):   # 途中で列が後ろに足される（切られた表は最後の見出しが無い = 先頭の見出しの列だけ読む）
        continue
    try:
        ft = float(row[fi])
    except ValueError:
        continue
    t += ft / 1000.0
    if t < t0 or t > t1:
        continue
    n += 1
    worst = max(worst, ft)
    for h, i in ix.items():
        if h == "EVENTS":
            continue
        try:
            acc[h] = acc.get(h, 0.0) + float(row[i])
        except ValueError:
            pass
m = {h: v / n for h, v in acc.items()}
print("frames %d ・窓 %.0f〜%.0fs ・FrameTime 平均 %.2f ms（最悪 %.1f）・GPUTime %.2f ・GameThread %.2f ・RenderThread %.2f ・RHIThread %.2f" % (
    n, t0, t1, m["FrameTime"], worst, m["GPUTime"], m["GameThreadTime"], m["RenderThreadTime"], m.get("RHIThreadTime", 0)))
print("DrawCalls %.0f ・PrimitivesDrawn %.0f ・灯 %.0f（影の地図を更新 %.1f）・GPUScene のインスタンス %.0f ・アクタ %.0f" % (
    m["RHI/DrawCalls"], m["RHI/PrimitivesDrawn"], m.get("LightCount/All", 0), m.get("LightCount/UpdatedShadowMaps", 0), m.get("GPUSceneInstanceCount", 0), m.get("ActorCount/TotalActorCount", 0)))
g = sorted(((v, h) for h, v in m.items() if h.startswith("GPU/")), reverse=True)
tot = sum(v for v, _ in g)
print("GPU の区分の和 %.2f ms:" % tot)
for v, h in g:
    if v >= 0.02:
        print("  %-28s %6.2f ms  %4.1f%%" % (h[4:], v, 100 * v / tot))
rt = sorted(((v, h) for h, v in m.items() if h.startswith("Exclusive/RenderThread/")), reverse=True)[:8]
print("描画スレッド（上位）: " + " / ".join("%s %.2f" % (h.split("/")[-1], v) for v, h in rt))
gt = sorted(((v, h) for h, v in m.items() if h.startswith("Exclusive/GameThread/")), reverse=True)[:6]
print("ゲームスレッド（上位）: " + " / ".join("%s %.2f" % (h.split("/")[-1], v) for v, h in gt))
for a in sys.argv:
    if a == "--json":
        json.dump(m, io.open(sys.argv[sys.argv.index(a) + 1], "w", encoding="utf-8"), ensure_ascii=False, indent=0)
