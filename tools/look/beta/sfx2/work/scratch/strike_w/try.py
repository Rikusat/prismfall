# -*- coding: utf-8 -*-
# 速い回し: 設計のモジュール（gen/s_<名前>.py）を読み、WAV を書かずに W の線 + C の線 + ファイルの段を出す
#   py -3 -X utf8 try.py impact [A,B]
import importlib, json, os, sys
import numpy as np
ROOT = os.getcwd()
sys.path.insert(0, os.path.join(ROOT, 'tools', 'audio'))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gen'))
import xgear_sfx_render2 as R2
import xgear_sfx_judge2 as J
import xgear_sfx_analyze as A
import xgear_sfx_weight as W
S1 = {s['name']: s for s in json.load(open('data/audio/cc_sfx_specs.json', encoding='utf-8'))['sounds']}
RL = json.load(open('data/audio/cc_sfx_reflook.json', encoding='utf-8'))
LOOK = {n: RL['looks'][k] for k, ns in RL['map'].items() for n in ns if k in RL['looks']}
name = sys.argv[1]
ks = sys.argv[2].split(',') if len(sys.argv) > 2 else None
sp = importlib.import_module('s_' + name).SOUND
for k in sorted(sp['cands']):
    if ks and k not in ks: continue
    cand = sp['cands'][k]
    y, info = R2.finish(sp, cand, 0)
    y = np.round(np.clip(y, -1, 1) * 32767) / 32768.0   # 16 bit と同じ
    fs = R2.FS
    roles, rec = R2.n_layers(cand)
    m, res = J.judge_one(name, y, fs, roles, len(rec), sp.get('jitter'))
    bad = [r[2] for r in res if not r[1]]
    mm = A.metrics(y, fs, False)
    s = dict(S1[name]); s['target_lufs'] = sp['target_lufs']
    F = A.judge(name, s, mm, LOOK.get(name))
    badc = ['%s: %s' % (c, '; '.join(v)) for c, v in F.items() if v]
    print('%s__%s  W 不合格 %d/%d  C 不合格 %d | %.1f LUFS tp %.1f 削り %.1f 足りない %.1f | len %.0f att %.0f pk %.0f cen %.0f flat %.2f lo %.0f%% harsh %.0f%% hi %.0f%%' % (
        name, k, len(bad), len(res), len(badc), info['lufs_after'], info['tpeak_db'], info['limit_db'], info['peak_short_db'], mm['audible_ms'], mm['attack_ms'], mm['peak_ms'], mm['centroid'], mm['flat'], 100 * mm['lo'], 100 * mm['harsh'], 100 * mm['hi']))
    print('   形: low %.1f sub %.1f punch %.1f rise %.1f t20 %.0f lt20 %.0f | bands %d oct %s | harm %.1f small %.1f sub%% %.0f br%% %.0f | ファイル: low %.1f punch %.1f' % (
        m['low_db'], m['sub_db'], m['punch_db'], m['rise_ms'], m['t20_ms'], m['low_t20_ms'], m['bands20'], m['oct_db'], m['harm_db'], m['small_drop'], m['sub_pct'], m['bright_pct'], m['file_low_db'], m['file_punch_db']))
    for b in bad: print('   ❌', b)
    for b in badc: print('   ❌', b)
