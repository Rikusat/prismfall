# 素材の下見（群 strike）: 頭を詰めた後（render2 の onset と同じ）の 20 ms ごとの大きさ（全帯 / 300 Hz より下 / 2 kHz より上）
import sys, os
import numpy as np
sys.path.insert(0, 'tools/audio')
import xgear_sfx_weight as W
import soundfile as sf
FS=44100
for i in sys.argv[1:]:
    p = os.path.join('assets/audio/cc/work_strike/raw', i + '.wav')
    y, fs = sf.read(p, dtype='float64', always_2d=True); y = y.mean(axis=1)
    pk = np.abs(y).max()
    on = np.nonzero(np.abs(y) >= pk * 10 ** (-34 / 20))[0]
    k = max(0, int(on[0]) - int(0.0015 * FS)); y = y[k:] / pk
    pad = int(0.25 * fs)
    lo = W.band(y, fs, None, 300)[pad:pad + len(y)]
    hi = W.band(y, fs, 2000, None)[pad:pad + len(y)]
    def fl(z):
        n = int(0.02 * fs); kk = len(z) // n
        return 20 * np.log10(np.maximum(np.sqrt(np.mean(z[:kk * n].reshape(kk, n) ** 2, axis=1)), 1e-6))
    a, b, c = fl(y), fl(lo), fl(hi)
    print('##', i, 'len %d ms' % (1000 * len(y) / fs))
    print(' all:', ' '.join('%3.0f' % v for v in a[:45]))
    print(' low:', ' '.join('%3.0f' % v for v in b[:45]))
    print(' >2k:', ' '.join('%3.0f' % v for v in c[:45]))
