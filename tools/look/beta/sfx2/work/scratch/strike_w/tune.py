# -*- coding: utf-8 -*-
# 設計のつまみを振って線を満たす組を探す（線は動かさない・探すのは設計の数）
#   py -3 -X utf8 tune.py <名前> <候補> <N> "layers.1.gain_db=-9,-6,-3" "bus.harm_db=-6,-2" ...   [--obj low|punch|none]
import copy, importlib, itertools, json, os, random, sys, time
import numpy as np
ROOT = os.getcwd()
sys.path.insert(0, os.path.join(ROOT, 'tools', 'audio'))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gen'))
import xgear_sfx_render2 as R2
import xgear_sfx_judge2 as J
import xgear_sfx_analyze as A
S1 = {s['name']: s for s in json.load(open('data/audio/cc_sfx_specs.json', encoding='utf-8'))['sounds']}
RL = json.load(open('data/audio/cc_sfx_reflook.json', encoding='utf-8'))
LOOK = {n: RL['looks'][k] for k, ns in RL['map'].items() for n in ns if k in RL['looks']}
ULT = ('impact', 'anchor_field', 'ray_land')
def setp(d, path, v):
    ks = path.split('.')
    for k in ks[:-1]:
        d = d[int(k)] if isinstance(d, list) else d[k]
    k = ks[-1]
    if isinstance(d, list): d[int(k)] = v
    else: d[k] = v
def evaluate(name, sp, cand):
    y, info = R2.finish(sp, cand, 0)
    y = np.round(np.clip(y, -1, 1) * 32767) / 32768.0
    fs = R2.FS
    roles, rec = R2.n_layers(cand)
    m, res = J.judge_one(name, y, fs, roles, len(rec), sp.get('jitter'))
    bad = [r[0] for r in res if not r[1]]
    mm = A.metrics(y, fs, False)
    s = dict(S1[name]); s['target_lufs'] = sp['target_lufs']
    F = A.judge(name, s, mm, LOOK.get(name))
    badc = [c for c, v in F.items() if v]
    return m, mm, info, bad, badc
if __name__ == '__main__':
    name, k, N = sys.argv[1], sys.argv[2], int(sys.argv[3])
    args = [x for x in sys.argv[4:] if not x.startswith('--')]
    grid = {}
    for a in args:
        p, vs = a.split('=')
        grid[p] = [json.loads(v) for v in vs.split(';')] if '[' in vs else [float(v) for v in vs.split(',')]
    sp = importlib.import_module('s_' + name).SOUND
    base = sp['cands'][k]
    combos = list(itertools.product(*grid.values()))
    random.seed(1); random.shuffle(combos)
    rows = []
    t0 = time.time()
    for c in combos[:N]:
        cand = copy.deepcopy(base)
        spx = dict(sp)
        for p, v in zip(grid, c):
            if p == 'lpf_hz': spx['lpf_hz'] = v
            else: setp(cand, p, v)
        try:
            m, mm, info, bad, badc = evaluate(name, spx, cand)
        except Exception as e:
            print('ERR', c, e); continue
        extra = []
        for cond in [c_ for c_ in os.environ.get('TGT', '').split(',') if c_]:
            k_, v_ = cond.split('>=') if '>=' in cond else cond.split('<=')
            val = m[k_]
            if ('>=' in cond and val < float(v_)) or ('<=' in cond and val > float(v_)): extra.append('狙い ' + cond + ' (%.2f)' % val)
        bad = bad + extra
        nf = len(bad) + len(badc)
        # W7 の目安: 奥の手 = ファイルの low・punch を上げる / 技 = low ≤ −12・punch ≤ −10 に収める
        if name in ULT:
            pen = max(0, -7.0 - m['file_low_db']) + max(0, -5.0 - m['file_punch_db']) + 5 * max(0, sp['target_lufs'] - 0.05 - info['lufs_after'])
        else:
            pen = max(0, m['file_low_db'] + 12.0) + max(0, m['file_punch_db'] + 10.0)
        short = abs(info['peak_short_db']) + max(0, abs(info['lufs_after'] - sp['target_lufs']) - 0.3)
        rows.append((nf, round(pen + short, 2), -m['file_low_db'], c, bad + badc, m, info, mm))
    rows.sort(key=lambda r: (r[0], r[1], r[2]))
    print('%d 組・%.0f 秒' % (len(rows), time.time() - t0), list(grid))
    for r in rows[:8]:
        m, info = r[5], r[6]
        mm = r[7]
        print('不合格 %d 罰 %.2f | %s | 形 low %.1f sub %.1f pun %.1f t20 %.0f harm %.1f small %.1f sub%% %.0f bands %d o63 %.0f | file low %.1f pun %.1f lufs %.1f 削り %.1f 足りない %.1f | att %.0f pk %.0f cen %.0f flat %.2f | br %.0f Wflat %.2f 2-5k %.0f >5k %.0f | %s' % (
            r[0], r[1], r[3], m['low_db'], m['sub_db'], m['punch_db'], m['t20_ms'], m['harm_db'], m['small_drop'], m['sub_pct'], m['bands20'], m['oct63_db'], m['file_low_db'], m['file_punch_db'], info['lufs_after'], info['limit_db'], info['peak_short_db'], mm['attack_ms'], mm['peak_ms'], mm['centroid'], mm['flat'], m['bright_pct'], m['flat'], m['harsh_pct'], m['high_pct'], '・'.join(r[4])))
