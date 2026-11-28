import os, sys
G = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gen')
def patch(fn, pairs):
    p = os.path.join(G, fn); s = open(p, encoding='utf-8').read()
    for a, b in pairs:
        assert s.count(a) == 1, (fn, a, s.count(a)); s = s.replace(a, b)
    open(p, 'w', encoding='utf-8').write(s)
patch('s_ray_land.py', [
 ('S("body", "sub", f0=60, f1=50, glide_ms=50, decay_ms=60, h2=0.8, h3=0.5, drive=1.3, len_ms=450, gain_db=-1)', 'S("body", "sub", f0=60, f1=50, glide_ms=50, decay_ms=60, h2=0.8, h3=0.5, drive=1.3, len_ms=450, gain_db=1)'),
 ('L("top", "glass-wall-collapse", gain_db=-6, lpf=7000)', 'L("top", "glass-wall-collapse", gain_db=1, lpf=7000)'),
 ('S("top", "crackle", rate=900, band=[1800, 7000], decay_ms=90, len_ms=350, gain_db=-11)', 'S("top", "crackle", rate=900, band=[1800, 7000], decay_ms=90, len_ms=350, gain_db=-6)'),
])
