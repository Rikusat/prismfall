# -*- coding: utf-8 -*-
# 群 strike の作業用の確かめ: 第 1 段の C1〜C5・C9・C10（xgear_sfx_analyze の judge をそのまま）+ ファイルの段（W7 の目安）+ C8（渡した音どうし）
#   py -3 -X utf8 chk.py --cands [--only a,b]        cand2/<名前>__<候補>.wav
#   py -3 -X utf8 chk.py --dir <dir> [--only a,b]    <dir>/<名前>.wav（pick）+ C8
#   py -3 -X utf8 chk.py --stage1                    第 1 段の WAV（土台）
import argparse, json, os, sys
import numpy as np
ROOT = os.getcwd()
sys.path.insert(0, os.path.join(ROOT, 'tools', 'audio'))
import xgear_sfx_analyze as A
import xgear_sfx_weight as W
MINE = ['rush', 'armor_break', 'wall_push', 'crystal_grow', 'canopy', 'jam_pulse', 'decoy_out', 'impact', 'anchor_field', 'ray_land']
ap = argparse.ArgumentParser()
ap.add_argument('--cands', action='store_true'); ap.add_argument('--stage1', action='store_true'); ap.add_argument('--dir', default=''); ap.add_argument('--only', default='')
ap.add_argument('--specs', default='data/audio/specs2_parts/strike.json'); ap.add_argument('--json', default='')
a = ap.parse_args()
S1 = {s['name']: s for s in json.load(open('data/audio/cc_sfx_specs.json', encoding='utf-8'))['sounds']}
RL = json.load(open('data/audio/cc_sfx_reflook.json', encoding='utf-8'))
LOOK = {n: RL['looks'][k] for k, ns in RL['map'].items() for n in ns if k in RL['looks']}
only = set(x for x in a.only.split(',') if x)
items = []
if a.stage1:
    for n in MINE:
        items.append((n, n, os.path.join('assets/audio/cc/new', n + '.wav'), S1[n]['target_lufs']))
else:
    D = json.load(open(a.specs, encoding='utf-8'))
    for s in D['sounds']:
        n = s['name']
        if only and n not in only: continue
        if a.cands:
            for k in sorted(s['cands']):
                items.append((n, n + '__' + k, os.path.join('assets/audio/cc/cand2', '%s__%s.wav' % (n, k)), s['target_lufs']))
        else:
            items.append((n, n, os.path.join(a.dir, n + '.wav'), s['target_lufs']))
print('%-18s %5s %4s %5s %5s %6s %5s | %6s %6s %6s | %5s %5s %5s %4s %4s %4s %5s %4s | C' % ('音', 'len', 'att', 'pk', 'lufs', 'tpeak', 'cen', 'fLow', 'fSub', 'fPun', 'sLow', 'sSub', 'sPun', 't20', 'lt20', 'br%', 'flat', 'sus'))
out = {}; Y = {}
for n, tag, p, tgt in items:
    y, fs = A.load(p)
    m = A.metrics(y, fs, False)
    s = dict(S1[n]); s['target_lufs'] = tgt
    F = A.judge(n, s, m, LOOK.get(n))
    f = W.measure(y, fs, n)
    g = W.measure(y * 10 ** ((-20.0 - f['lufs']) / 20), fs, n)
    bad = ['%s: %s' % (c, '; '.join(v)) for c, v in F.items() if v]
    print('%-18s %5.0f %4.0f %5.0f %5.1f %6.1f %5.0f | %6.1f %6.1f %6.1f | %5.1f %5.1f %5.1f %4.0f %4.0f %4.0f %5.2f %4.2f | %s' % (
        tag, m['audible_ms'], m['attack_ms'], m['peak_ms'], m['lufs'], m['tpeak'], m['centroid'], f['low_db'], f['sub_db'], f['punch_db'],
        g['low_db'], g['sub_db'], g['punch_db'], g['t20_ms'], g['low_t20_ms'], g['bright_pct'], m['flat'], m['sustain'], ' ／ '.join(bad) or '—'))
    out[tag] = {'m': {k: v for k, v in m.items()}, 'file': {k: v for k, v in f.items() if not isinstance(v, list)}, 'shape': {k: v for k, v in g.items() if not isinstance(v, list)}, 'bad': bad}
    Y[tag] = (y, fs, m)
if not a.cands and len(Y) > 1:
    tags = list(Y)
    MP = {t: A.mel_profile(Y[t][0], Y[t][1]) for t in tags}; EV = {t: A.env600(Y[t][0], Y[t][1]) for t in tags}
    rows = []
    for i in range(len(tags)):
        for j in range(i + 1, len(tags)):
            x, z = tags[i], tags[j]
            rs = float(np.corrcoef(MP[x], MP[z])[0, 1]); re_ = float(np.corrcoef(EV[x], EV[z])[0, 1])
            dr = max(Y[x][2]['audible_ms'], Y[z][2]['audible_ms']) / min(Y[x][2]['audible_ms'], Y[z][2]['audible_ms'])
            rows.append((rs + re_, x, z, rs, re_, dr, rs >= 0.95 and re_ >= 0.90 and dr <= 1.25))
    rows.sort(reverse=True)
    print('C8 近すぎる組 %d（上位 8）' % sum(1 for r in rows if r[6]))
    for r in rows[:8]:
        print('  %s ↔ %s  r_spec %.3f  r_env %.3f  長さの比 %.2f %s' % (r[1], r[2], r[3], r[4], r[5], '🔴' if r[6] else ''))
    out['_c8'] = [(r[1], r[2], r[3], r[4], r[5], r[6]) for r in rows]
if a.json:
    json.dump(out, open(a.json, 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=float)
