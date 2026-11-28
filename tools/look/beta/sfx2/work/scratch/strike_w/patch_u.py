import os
B = os.path.dirname(os.path.abspath(__file__))
p = os.path.join(B, 'tune.py'); s = open(p, encoding='utf-8').read()
a = "        for p, v in zip(grid, c): setp(cand, p, v)\n        try:\n            m, mm, info, bad, badc = evaluate(name, sp, cand)\n"
b = "        spx = dict(sp)\n        for p, v in zip(grid, c):\n            if p == 'lpf_hz': spx['lpf_hz'] = v\n            else: setp(cand, p, v)\n        try:\n            m, mm, info, bad, badc = evaluate(name, spx, cand)\n"
assert s.count(a) == 1; open(p, 'w', encoding='utf-8').write(s.replace(a, b))
p = os.path.join(B, 'gen', 's_jam_pulse.py'); s = open(p, encoding='utf-8').read()
a = '        S("top", "crackle", rate=700, band=[2000, 6000], decay_ms=90, len_ms=260, off_ms=HIT, gain_db=-10),\n     ],'
b = '        S("top", "crackle", rate=700, band=[2000, 6000], decay_ms=90, len_ms=260, off_ms=HIT, gain_db=-10),\n        S("top", "noise", band=[300, 7500], decay_ms=90, len_ms=260, off_ms=HIT, gain_db=-8),\n     ],'
assert s.count(a) == 1; open(p, 'w', encoding='utf-8').write(s.replace(a, b))
