# -*- coding: utf-8 -*-
import sys, os, json
ROOT = r"C:\Users\佐藤　陸\prismfall\prismfall"
sys.path.insert(0, os.path.join(ROOT, "tools", "audio"))
import numpy as np, soundfile as sf
import xgear_sfx_judge2 as J, xgear_sfx_weight as W, xgear_sfx_analyze as AN, xgear_sfx_render2 as R2
D = json.load(open(os.path.join(ROOT, "data/audio/specs2_parts/hits.json"), encoding="utf-8"))
d = os.path.join(ROOT, "assets/audio/cc/new2_hits")
E1 = {'hit_dealt': 240, 'hit_surface': 240, 'hit_taken': 300, 'kill': 550, 'killed': 660}
LANG = {'kill': 'crystal'}
s1 = {r["name"]: r for r in json.load(open(os.path.join(ROOT, "tools/look/beta/sfx2/diag/s1_norm.json"), encoding="utf-8"))}
s1f = {r["name"]: r for r in json.load(open(os.path.join(ROOT, "tools/look/beta/sfx2/diag/s1_file.json"), encoding="utf-8"))}
s1t = {r["name"]: r for r in json.load(open(os.path.join(ROOT, "tools/look/beta/sfx2/diag/s1_train.json"), encoding="utf-8"))}
Y = {}
print("| 音 | 版 | low_db | sub_db | punch | rise ms | t20 ms | 低音の尾 ms | 連射の谷 dB | 連射 −1 発 LU | 純音 | 下降 oct | 倍音 dB | 小スピーカー dB | ファイル LUFS | 真の最大 | ファイル low | ファイル punch | 長さ ms |")
print("|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
for s in D["sounds"]:
    n = s["name"]
    r = s1.get(n)
    if r:
        t = s1t.get(n, {}); f = s1f.get(n, {})
        print("| `%s` | 第 1 段 | %.1f | %.1f | %.1f | %.1f | %.0f | %.0f | %s | — | %.2f | %.2f | %.1f | %.1f | %.1f | — | %.1f | %.1f | %.0f |" % (n, r["low_db"], r["sub_db"], r["punch_db"], r["rise_ms"], r["t20_ms"], r["low_t20_ms"], ("%.1f" % t["train_depth_db"]) if "train_depth_db" in t else "—", r["pure"], r["sweep_oct"], r["harm_db"], r["small_drop"], f.get("lufs", 0), f.get("low_db", 0), f.get("punch_db", 0), r["dur_ms"]))
    else:
        print("| `%s` | 第 1 段 | （無い）| | | | | | | | | | | | | | | | |" % n)
    for vi in range(int(s.get("variants", 1))):
        p = os.path.join(d, n + R2.VAR_SUFFIX[vi] + ".wav")
        y, fs = J.rd(p)
        Y[(n, vi)] = y
        roles, rec = R2.n_layers(s["cands"][s["pick"]])
        m, res = J.judge_one(n, y, fs, roles, len(rec), s.get("jitter"))
        am = AN.metrics(y, fs)
        F = AN.judge(n, {"name": n, "group": "hit", "cat": 0, "target_lufs": s["target_lufs"], "lang": LANG.get(n, "none"), "windup_ms": 0, "len_exception": True}, am)
        cf = ["%s %s" % (k, x) for k, v in F.items() for x in v]
        tp = am["tpeak"]
        print("| `%s` | 第 2 段 %s | %.1f | %.1f | %.1f | %.1f | %.0f | %.0f | %s | %s | %.2f | %.2f | %.1f | %.1f | %.1f | %.1f | %.1f | %.1f | %.0f |" % (n, "abc"[vi], m["low_db"], m["sub_db"], m["punch_db"], m["rise_ms"], m["t20_ms"], m["low_t20_ms"],
              ("%.1f" % m["train_depth_db"]) if "train_depth_db" in m else "—", ("%+.1f" % m["train_gain_lu"]) if "train_gain_lu" in m else "—", m["pure"], m["sweep_oct"], m["harm_db"], m["small_drop"], m["file_lufs"], tp, m["file_low_db"], m["file_punch_db"], am["audible_ms"]))
        print("    <!-- %s%s fails %d | C: aud %.0f (E1 %d) lead %.1f att %.0f pk %.0f lo %.0f mid %.0f harsh %.0f hi %.0f cen %.0f flat %.2f sus %.0f tail %.0f clip %d | CFAIL %s | bands %d oct %s bright %.0f sub%% %.0f 2-5k %.0f >5k %.0f -->" % (n, "abc"[vi], sum(1 for x in res if not x[1]), am["audible_ms"], E1[n], am["lead_ms"], am["attack_ms"], am["peak_ms"], 100*am["lo"], 100*am["mid"], 100*am["harsh"], 100*am["hi"], am["centroid"], am["flat"], 100*am["sustain"], am["tail_db"], am["clip"], cf, m["bands20"], m["oct_db"], m["bright_pct"], m["sub_pct"], m["harsh_pct"], m["high_pct"]))
print()
fl = {n: W.measure(Y[(n, 0)], 44100, n)["low_db"] for n in ("hit_dealt", "hit_surface", "hit_taken", "kill", "killed")}
print("W5 (file low_db, 版 a):", {k: round(v, 1) for k, v in fl.items()})
print("  kill − hit_dealt = %.1f（線 ≥ 2）/ killed − kill = %.1f（線 ≥ 0）" % (fl["kill"] - fl["hit_dealt"], fl["killed"] - fl["kill"]))
# 聞き分け hit_dealt ↔ hit_surface（C8 の測り方）
a, b = Y[("hit_dealt", 0)], Y[("hit_surface", 0)]
ma, mb = AN.mel_profile(a, 44100), AN.mel_profile(b, 44100)
ea, eb = AN.env600(a, 44100), AN.env600(b, 44100)
k = min(len(ea), len(eb))
print("hit_dealt ↔ hit_surface: r_spec(mel) %.3f r_env %.3f 長さの比 %.2f | judge2.spec_corr %.2f" % (float(np.corrcoef(ma, mb)[0, 1]), float(np.corrcoef(ea[:k], eb[:k])[0, 1]), max(len(a), len(b)) / min(len(a), len(b)), J.spec_corr(a, b, 44100)))
for x, y_ in (("hit_dealt", "hit_taken"), ("kill", "killed"), ("hit_surface", "hit_taken")):
    a, b = Y[(x, 0)], Y[(y_, 0)]
    ma, mb = AN.mel_profile(a, 44100), AN.mel_profile(b, 44100)
    ea, eb = AN.env600(a, 44100), AN.env600(b, 44100); k = min(len(ea), len(eb))
    print("%s ↔ %s: r_spec %.3f r_env %.3f" % (x, y_, float(np.corrcoef(ma, mb)[0, 1]), float(np.corrcoef(ea[:k], eb[:k])[0, 1])))
# killed の形（10 ms の流れ）
y = Y[("killed", 0)]
fl10 = 20 * np.log10(np.maximum(W.rms_flow(y, 44100, 0.010), 1e-6))
print("killed 10ms flow dBFS (first 40):", " ".join("%.0f" % v for v in fl10[:40]))
y = Y[("kill", 0)]
fl10 = 20 * np.log10(np.maximum(W.rms_flow(y, 44100, 0.010), 1e-6))
print("kill 10ms flow dBFS (first 40):", " ".join("%.0f" % v for v in fl10[:40]))
