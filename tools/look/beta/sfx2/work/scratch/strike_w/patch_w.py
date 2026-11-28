import os
G = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gen')
def patch(fn, pairs):
    p = os.path.join(G, fn); s = open(p, encoding='utf-8').read()
    for a, b in pairs:
        assert s.count(a) == 1, (fn, a, s.count(a)); s = s.replace(a, b)
    open(p, 'w', encoding='utf-8').write(s)
patch('s_decoy_out.py', [
 ('trem_hz=26, trem_depth=0.6, noise=0.35, band=[1800, 6500], gain_db=-12,', 'trem_hz=26, trem_depth=0.6, noise=0.35, band=[1800, 6500], gain_db=-8,'),
 ('L("top", "decommissioned-conduit-arc", trim_ms=[96, 330], off_ms=HIT + 4, gain_db=-6)', 'L("top", "decommissioned-conduit-arc", trim_ms=[96, 330], off_ms=HIT + 4, gain_db=3)'),
 ('S("top", "crackle", rate=500, band=[2500, 8000], decay_ms=70, len_ms=180, off_ms=HIT, gain_db=-9)', 'S("top", "crackle", rate=500, band=[2500, 8000], decay_ms=70, len_ms=180, off_ms=HIT, gain_db=-4)'),
])
