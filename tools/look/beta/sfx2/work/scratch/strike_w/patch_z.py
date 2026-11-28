import os
G = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gen')
def patch(fn, pairs):
    p = os.path.join(G, fn); s = open(p, encoding='utf-8').read()
    for a, b in pairs:
        assert s.count(a) == 1, (fn, a, s.count(a)); s = s.replace(a, b)
    open(p, 'w', encoding='utf-8').write(s)
patch('s_impact.py', [
 ('S("body", "sub", f0=54, f1=46, glide_ms=70, decay_ms=50, h2=0.8, h3=0.5, drive=1.2, len_ms=500, gain_db=2)', 'S("body", "sub", f0=54, f1=46, glide_ms=70, decay_ms=45, h2=0.8, h3=0.5, drive=1.2, len_ms=500, gain_db=3)'),
 ('hpf=350, gain_db=-10, fade_in_ms=30, decay_ms=260, hold_ms=120)', 'hpf=350, gain_db=-7, fade_in_ms=30, decay_ms=260, hold_ms=120)'),
 ('"room": {"t60_ms": 420, "wet_db": -10, "pre_ms": 14, "hpf": 300, "lpf": 4200},\n     "bus": {"harm_db": -6, "drive": 1.8,', '"room": {"t60_ms": 420, "wet_db": -8, "pre_ms": 14, "hpf": 300, "lpf": 4200},\n     "bus": {"harm_db": -3, "drive": 1.8,'),
])
patch('s_anchor_field.py', [
 ('S("body", "sub", f0=50, f1=44, glide_ms=80, decay_ms=60, h2=0.8, h3=0.5, drive=1.2, len_ms=500, gain_db=2, off_ms=38)', 'S("body", "sub", f0=50, f1=44, glide_ms=80, decay_ms=45, h2=0.8, h3=0.5, drive=1.2, len_ms=500, gain_db=4, off_ms=38)'),
 ('L("body", "steel-drum-burst", off_ms=36, gain_db=-2, decay_ms=300, hold_ms=100)', 'L("body", "steel-drum-burst", off_ms=36, gain_db=1, decay_ms=300, hold_ms=100)'),
 ('"bus": {"harm_db": -4, "drive": 1.4, "high_shelf": [2500, 4], "len_ms": 1000},\n     "post": {"limit_max_db": 10}}\nB = {', '"bus": {"harm_db": -1, "drive": 1.4, "high_shelf": [2500, 4], "len_ms": 1000},\n     "post": {"limit_max_db": 10}}\nB = {'),
])
patch('s_wall_push.py', [
 ('off_ms=HIT - 12, pitch_st=-3, gain_db=-2, fade_in_ms=6', 'off_ms=HIT - 12, pitch_st=-3, gain_db=0, fade_in_ms=6'),
 ('gain_db=-8, fade_in_ms=20, decay_ms=160, hold_ms=120, lpf=1500)', 'gain_db=-8, fade_in_ms=20, decay_ms=160, hold_ms=120, lpf=3000)'),
 ('"room": {"t60_ms": 260, "wet_db": -14, "pre_ms": 10, "hpf": 400, "lpf": 5000},\n     "bus": {"harm_db": -3, "len_ms": 560},\n     "post": {}}\nB = {', '"room": {"t60_ms": 260, "wet_db": -11, "pre_ms": 10, "hpf": 400, "lpf": 5000},\n     "bus": {"harm_db": -3, "len_ms": 560},\n     "post": {}}\nB = {'),
])
