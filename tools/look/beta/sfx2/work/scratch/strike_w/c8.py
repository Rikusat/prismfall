# C8 の組（r_spec・r_env・長さの比）を候補の WAV どうしで: py c8.py a__A b__B ...（cand2 の名前）/ 名前だけ = new2_strike の pick
import sys, os
import numpy as np
sys.path.insert(0, 'tools/audio')
import xgear_sfx_analyze as A
def ld(t):
    p = os.path.join('assets/audio/cc/cand2', t + '.wav') if '__' in t else os.path.join('assets/audio/cc/new2_strike', t + '.wav')
    y, fs = A.load(p); return y, fs, A.metrics(y, fs, False)
T = sys.argv[1:]
D = {t: ld(t) for t in T}
MP = {t: A.mel_profile(D[t][0], D[t][1]) for t in T}; EV = {t: A.env600(D[t][0], D[t][1]) for t in T}
rows = []
for i in range(len(T)):
    for j in range(i + 1, len(T)):
        x, z = T[i], T[j]
        if x.split('__')[0] == z.split('__')[0]: continue
        rs = float(np.corrcoef(MP[x], MP[z])[0, 1]); re_ = float(np.corrcoef(EV[x], EV[z])[0, 1])
        dr = max(D[x][2]['audible_ms'], D[z][2]['audible_ms']) / min(D[x][2]['audible_ms'], D[z][2]['audible_ms'])
        rows.append((rs >= 0.95 and re_ >= 0.90 and dr <= 1.25, min(rs - 0.95, re_ - 0.90), x, z, rs, re_, dr))
rows.sort(key=lambda r: -r[1])
for r in rows[:int(os.environ.get('TOP', '12'))]:
    print('%s %-18s ↔ %-18s r_spec %.3f r_env %.3f 比 %.2f' % ('🔴' if r[0] else '  ', r[2], r[3], r[4], r[5], r[6]))
