import os, sys
G = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gen')
def patch(fn, pairs):
    p = os.path.join(G, fn); s = open(p, encoding='utf-8').read()
    for a, b in pairs:
        assert s.count(a) == 1, (fn, a, s.count(a)); s = s.replace(a, b)
    open(p, 'w', encoding='utf-8').write(s)
patch('s_armor_break.py', [
 ('L("top", "energy-blade-ignite", off_ms=PRE, gain_db=-9, decay_ms=140, hold_ms=120)', 'L("top", "energy-blade-ignite", off_ms=PRE, gain_db=-14, decay_ms=140, hold_ms=120)'),
 ('trim_ms=[70, 330], off_ms=HIT - 4, gain_db=-6, fade_in_ms=3)', 'trim_ms=[70, 330], off_ms=HIT - 4, gain_db=-10, fade_in_ms=3)'),
 ('''     "bus": {"harm_db": -3, "len_ms": 450},
     "post": {}}
B = {''', '''     "bus": {"harm_db": -3, "high_shelf": [1500, 5], "len_ms": 450},
     "post": {}}
B = {'''),
])
