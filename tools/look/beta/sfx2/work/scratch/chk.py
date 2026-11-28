# -*- coding: utf-8 -*-
"""残した音の確かめ（道具は読むだけ）: 包絡・C2・C8・溜めの唸りの覆い・第 1 段との並べ。"""
import sys, os, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from h import *
import xgear_sfx_analyze as AN

D = os.path.join(ROOT, "assets", "audio", "cc", "new2_shots")
S1 = {r["name"]: r for r in json.load(open(os.path.join(ROOT, "tools/look/beta/sfx2/diag/s1_norm.json"), encoding="utf-8"))}
NAMES = ["shot_defender", "shot_operator", "shot_assault", "shot_support", "shot_jammer", "decoy_shot", "shot_spin_assault", "shot_spin_support", "shot_tail_assault", "shot_tail_support"]


def rd(n):
    return J2.rd(os.path.join(D, n + ".wav"))[0]


print("## 包絡（10 ms の大きさ・dB・最大 = 0）と C2")
for n in NAMES:
    y = rd(n)
    m = AN.metrics(y, FS)
    fl = W.rms_flow(y, FS, 0.010)
    e = 20 * np.log10(np.maximum(fl, 1e-6)); e -= e.max()
    on = np.nonzero(np.abs(y) >= W.SIL)[0]
    print("%-18s 頭の無音 %.1f ms | %s" % (n, 1000.0 * on[0] / FS, " ".join("%3.0f" % v for v in e[:42])))

print()
print("## C8（主射撃 5 + 分身の弾 の 2 つずつ）")
P = {n: (AN.mel_profile(rd(n), FS), AN.env600(rd(n), FS), len(rd(n))) for n in NAMES}
for grp in (NAMES[:6], NAMES[6:]):
    for i, a in enumerate(grp):
        for b in grp[i + 1:]:
            rs = float(np.corrcoef(P[a][0], P[b][0])[0, 1]); re_ = float(np.corrcoef(P[a][1], P[b][1])[0, 1])
            dr = max(P[a][2], P[b][2]) / min(P[a][2], P[b][2])
            bad = rs >= 0.95 and re_ >= 0.90 and dr <= 1.25
            print("  %-18s ↔ %-18s r_spec %.3f r_env %.3f 長さの比 %.2f %s" % (a, b, rs, re_, dr, "🔴" if bad else ""))

print()
print("## 溜めの唸りが 1 発目を覆わないか（ファイルの段のまま重ねる・連射の 3 発）")
for role, rate in (("assault", 8.0), ("support", 6.0)):
    shot = rd("shot_" + role); spin = rd("shot_spin_" + role)
    n = int(0.6 * FS)
    tr = np.zeros(n); sp = np.zeros(n)
    sp[: len(spin)] = spin
    for i in range(3):
        s = int(i / rate * FS)
        tr[s: s + len(shot)] += shot[: n - s]
    mix = tr + sp
    pad = int(0.25 * FS)
    lo_t, lo_m, lo_s = (W.band(x, FS, None, 300)[pad: pad + n] for x in (tr, mix, sp))
    for i in range(3):
        s = int(i / rate * FS)
        w = slice(s, s + int(0.060 * FS))
        def lowdb(z):
            return W.db(W.rms_max(z[w], FS, 0.050))
        def punch(z):
            return W.db(W.rms_max(z[s: s + int(0.030 * FS)], FS, 0.010))
        def lv(z):
            return W.db(math.sqrt(float(np.mean(z[w] ** 2))))
        print("  %s %d 発目（%3.0f ms）: low_db 弾だけ %.1f → 重ねた %.1f（%+.2f dB）・punch 弾だけ %.1f → 重ねた %.1f（%+.2f dB）・その 60 ms の唸り %.1f dBFS（弾 %.1f = 差 %.1f dB）・300 Hz より下の唸り %.1f（弾 %.1f = 差 %.1f dB）" % (
            role, i + 1, 1000.0 * i / rate, lowdb(lo_t), lowdb(lo_m), lowdb(lo_m) - lowdb(lo_t), punch(tr), punch(mix), punch(mix) - punch(tr), lv(sp), lv(tr), lv(tr) - lv(sp), lv(lo_s), lv(lo_t), lv(lo_t) - lv(lo_s)))
    print("  %s: 唸りの最大の位置 %.0f ms・唸りの段 %.1f LUFS・弾の段 %.1f LUFS・3 発 + 唸りの大きさ − 3 発だけ = %+.2f LU" % (
        role, 10.0 * int(np.argmax(W.rms_flow(spin, FS, 0.010))), W.lufs_k(spin, FS), W.lufs_k(shot, FS), W.lufs_k(mix, FS) - W.lufs_k(tr, FS)))

print()
print("## 放電の尾: 最後の弾の後ろに置いた時（最後の弾の頭から 1/速さ 秒後に始まる）")
for role, rate in (("assault", 8.0), ("support", 6.0)):
    shot = rd("shot_" + role); tail = rd("shot_tail_" + role)
    print("  %s: 尾の頭の 10 ms %.1f dBFS・最大の 10 ms %.1f dBFS（位置 %.0f ms）・弾の最大の 10 ms %.1f dBFS・尾の low_db（段）%.1f・弾の low_db（段）%.1f" % (
        role, W.db(W.rms_flow(tail, FS, 0.010)[0]), W.db(W.rms_flow(tail, FS, 0.010).max()), 10.0 * int(np.argmax(W.rms_flow(tail, FS, 0.010))), W.db(W.rms_flow(shot, FS, 0.010).max()),
        W.measure(tail, FS)["low_db"], W.measure(shot, FS)["low_db"]))

print()
print("## 残した音の数（形 = −20 LUFS に揃えた）と第 1 段")
JD = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "judge_dir.json"), encoding="utf-8"))
print("| 音 | 段 | low_db | sub_db | punch | rise ms | t20 ms | 低音の尾 ms | 連射の谷 dB | 連射 − 1 発 LU | >2 kHz % | 純音 | 下降 oct | 倍音 dB | 小スピーカー dB | ファイル low_db | LUFS |")
print("|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
for r in JD["rows"]:
    n, m = r["name"], r["m"]
    def g(k, f="%.1f"):
        return (f % m[k]) if k in m else "—"
    print("| `%s` | 第 2 段 | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (n, g("low_db"), g("sub_db"), g("punch_db"), g("rise_ms"), g("t20_ms", "%.0f"), g("low_t20_ms", "%.0f"), g("train_depth_db"), g("train_gain_lu", "%+.1f"),
          g("bright_pct", "%.0f"), g("pure", "%.2f"), g("sweep_oct", "%+.2f"), g("harm_db"), g("small_drop"), g("file_low_db"), g("file_lufs")))
    if n in S1:
        s = S1[n]
        print("| | 第 1 段 | %.1f | %.1f | %.1f | %.1f | %.0f | %.0f | — | — | %.0f | %.2f | %+.2f | %.1f | %.1f | — | — |" % (s["low_db"], s["sub_db"], s["punch_db"], s["rise_ms"], s["t20_ms"], s["low_t20_ms"], s["bright_pct"], s["pure"], s["sweep_oct"], s["harm_db"], s["small_drop"]))
    else:
        print("| | 第 1 段 | （無い = 新しい音）| | | | | | | | | | | | | | |")
