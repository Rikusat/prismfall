import os, sys
G = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gen')
def patch(fn, pairs):
    p = os.path.join(G, fn); s = open(p, encoding='utf-8').read()
    for a, b in pairs:
        assert s.count(a) == 1, (fn, a, s.count(a)); s = s.replace(a, b)
    open(p, 'w', encoding='utf-8').write(s)
patch('s_wall_push.py', [
 ('off_ms=HIT - 12, pitch_st=-3, gain_db=0, fade_in_ms=6', 'off_ms=HIT - 12, pitch_st=-3, gain_db=-2, fade_in_ms=6'),
 ('S("body", "sub", f0=54, f1=48, glide_ms=40, decay_ms=45, h2=0.6, h3=0.6, drive=1.0, len_ms=300, off_ms=HIT, gain_db=-3)', 'S("body", "sub", f0=54, f1=48, glide_ms=40, decay_ms=60, h2=0.6, h3=0.6, drive=1.0, len_ms=300, off_ms=HIT, gain_db=-5)'),
])
patch('s_armor_break.py', [
 ('S("body", "sub", f0=66, f1=58, glide_ms=30, decay_ms=30, h2=0.6, h3=0.6, drive=1.0, len_ms=220, off_ms=HIT, gain_db=-3)', 'S("body", "sub", f0=66, f1=58, glide_ms=30, decay_ms=40, h2=0.6, h3=0.6, drive=1.0, len_ms=220, off_ms=HIT, gain_db=-3)'),
])
patch('s_canopy.py', [
 ('L("core", "energy-shield-block", off_ms=HIT, gain_db=0, decay_ms=110, hold_ms=60)', 'L("core", "energy-shield-block", off_ms=HIT, gain_db=-2, decay_ms=110, hold_ms=60)'),
 ('S("body", "sub", f0=62, f1=56, glide_ms=30, decay_ms=35, h2=0.6, h3=0.6, drive=1.0, len_ms=220, off_ms=HIT + 2, gain_db=-4)', 'S("body", "sub", f0=62, f1=56, glide_ms=30, decay_ms=45, h2=0.6, h3=0.6, drive=1.0, len_ms=220, off_ms=HIT + 2, gain_db=-4)'),
 ('decay_ms=160, len_ms=200, off_ms=HIT + 2, gain_db=-8)', 'decay_ms=160, len_ms=200, off_ms=HIT + 2, gain_db=-5)'),
])
