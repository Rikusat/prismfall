# 2 つの音の設計のつまみを振って C8（r_spec）を離す: 片方（名前 候補）を振り、相手は固定の WAV
#   py c8tune.py decoy_out A armor_break__A N "bus.high_shelf=[2500,-5];[2500,0]" ...
import copy, importlib, itertools, json, os, random, sys
import numpy as np
sys.path.insert(0, os.path.join(os.getcwd(), 'tools', 'audio'))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gen'))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import xgear_sfx_render2 as R2, xgear_sfx_analyze as A
import tune as T
name, k, others, N = sys.argv[1], sys.argv[2], sys.argv[3].split(','), int(sys.argv[4])
grid = {}
for a in sys.argv[5:]:
    p, vs = a.split('=')
    grid[p] = [json.loads(v) for v in vs.split(';')] if '[' in vs else [float(v) for v in vs.split(',')]
sp = importlib.import_module('s_' + name).SOUND
base = sp['cands'][k]
OT = {}
for o in others:
    p = os.path.join('assets/audio/cc/cand2', o + '.wav') if '__' in o else os.path.join('assets/audio/cc/new2_strike', o + '.wav')
    y, fs = A.load(p); OT[o] = (A.mel_profile(y, fs), A.env600(y, fs))
combos = list(itertools.product(*grid.values())); random.seed(2); random.shuffle(combos)
rows = []
for c in combos[:N]:
    cand = copy.deepcopy(base); spx = dict(sp)
    for p, v in zip(grid, c):
        if p == 'lpf_hz': spx['lpf_hz'] = v
        else: T.setp(cand, p, v)
    y, info = R2.finish(spx, cand, 0); y = np.round(np.clip(y, -1, 1) * 32767) / 32768.0
    m, mm, info, bad, badc = T.evaluate(name, spx, cand)
    mp, ev = A.mel_profile(y, R2.FS), A.env600(y, R2.FS)
    rs = {o: (float(np.corrcoef(mp, OT[o][0])[0, 1]), float(np.corrcoef(ev, OT[o][1])[0, 1])) for o in others}
    worst = max(min(a_ - 0.95, b_ - 0.90) for a_, b_ in rs.values())
    rows.append((len(bad) + len(badc), worst, c, rs, bad + badc, m, mm))
rows.sort(key=lambda r: (r[0], r[1]))
for r in rows[:8]:
    m, mm = r[5], r[6]
    print('不合格 %d | %s | %s | low %.1f sub %.1f pun %.1f small %.1f bands %d file low %.1f pun %.1f att %.0f pk %.0f cen %.0f br %.0f | %s' % (r[0], r[2], ' '.join('%s %.3f/%.3f' % (o, a_, b_) for o, (a_, b_) in r[3].items()), m['low_db'], m['sub_db'], m['punch_db'], m['small_drop'], m['bands20'], m['file_low_db'], m['file_punch_db'], mm['attack_ms'], mm['peak_ms'], mm['centroid'], m['bright_pct'], '・'.join(r[4])))
