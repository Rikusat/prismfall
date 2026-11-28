import sys, os, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from opt import *
D = json.load(open(os.path.join(ROOT, "data/audio/specs2_parts/shots.json"), encoding="utf-8"))
s = D["sounds"][0]
t = time.time(); c, ms = evalc(s, s["cands"]["A"]); print("eval %.2f s cost %.2f" % (time.time() - t, c))
show(s, s["cands"]["A"])
# sweep の中身
from scipy.signal import stft
y, info = R2.finish(s, s["cands"]["A"], 0)
ab = np.abs(y); on = np.nonzero(ab >= W.SIL)[0]; act = y[on[0]:on[-1] + 1]
f, t_, Z = stft(np.concatenate([np.zeros(512), act, np.zeros(512)]), fs=FS, nperseg=1024, noverlap=768, window="hann", boundary=None, padded=False)
P = np.abs(Z) ** 2; keep = (f >= 60) & (f <= 10000); P, f2 = P[keep], f[keep]; fe = P.sum(axis=0); good = fe >= fe.max() * 10 ** (-2.5)
print([int(f2[np.argmax(P[:, j])]) for j in np.nonzero(good)[0]])
