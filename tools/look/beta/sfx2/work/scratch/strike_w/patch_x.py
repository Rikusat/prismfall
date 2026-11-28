import os
G = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gen')
p = os.path.join(G, 's_ray_land.py'); s = open(p, encoding='utf-8').read()
a = '        L("body", "flash-charge-explosion-empty-corridor", gain_db=-6, hpf=160, decay_ms=120, hold_ms=60),\n     ],'
b = '        L("body", "flash-charge-explosion-empty-corridor", gain_db=-6, hpf=160, decay_ms=120, hold_ms=60),\n        L("top", "glass-guard-screen-hard-impact-and-scatter", off_ms=8, hpf=1500, gain_db=-4, decay_ms=160, hold_ms=140),\n        S("top", "ring", f=2350, ratios=[1.0, 1.41, 1.93, 2.6], decay_ms=280, len_ms=500, gain_db=-8, spread=0.01),\n     ],'
assert s.count(a) == 1; open(p, 'w', encoding='utf-8').write(s.replace(a, b))
