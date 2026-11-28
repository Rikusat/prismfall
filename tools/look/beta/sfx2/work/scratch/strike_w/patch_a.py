import os, sys
G = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gen')
def patch(fn, pairs):
    p = os.path.join(G, fn); s = open(p, encoding='utf-8').read()
    for a, b in pairs:
        assert s.count(a) == 1, (fn, a, s.count(a)); s = s.replace(a, b)
    open(p, 'w', encoding='utf-8').write(s)
patch('s_jam_pulse.py', [
 ('L("top", "decommissioned-conduit-arc", trim_ms=[0, 50], gain_db=2, fade_out_ms=20)', 'L("top", "decommissioned-conduit-arc", trim_ms=[0, 50], gain_db=4, fade_out_ms=20)'),
 ('trem_hz=40, trem_depth=0.6, gain_db=-14,', 'trem_hz=40, trem_depth=0.6, gain_db=-10,'),
 ('decay_ms=32, h2=0.6, h3=0.6, drive=1.2, len_ms=220, off_ms=HIT, gain_db=-2)', 'decay_ms=32, h2=0.6, h3=0.6, drive=1.2, len_ms=220, off_ms=HIT, gain_db=-7)'),
 ('lpf=600, gain_db=-6, fade_in_ms=4', 'lpf=600, gain_db=-10, fade_in_ms=4'),
 ('L("top", "electrical-arc-snap", trim_ms=[0, 50], gain_db=2, fade_out_ms=20)', 'L("top", "electrical-arc-snap", trim_ms=[0, 50], gain_db=4, fade_out_ms=20)'),
 ('trim_ms=[334, 700], off_ms=HIT - 4, gain_db=0, fade_in_ms=3', 'trim_ms=[334, 700], off_ms=HIT - 4, gain_db=-4, fade_in_ms=3'),
 ('S("body", "sub", f0=70, f1=60, glide_ms=30, decay_ms=32, h2=0.6, h3=0.6, drive=1.2, len_ms=220, off_ms=HIT, gain_db=-5)', 'S("body", "sub", f0=70, f1=60, glide_ms=30, decay_ms=22, h2=0.6, h3=0.6, drive=1.2, len_ms=220, off_ms=HIT, gain_db=-3)'),
 ('L("top", "decommissioned-conduit-arc", trim_ms=[96, 400], off_ms=HIT + 6, gain_db=-5)', 'L("top", "decommissioned-conduit-arc", trim_ms=[96, 400], off_ms=HIT + 6, gain_db=-1)'),
 ('L("top", "energy-cell-seating", trim_ms=[14, 70], gain_db=3, fade_out_ms=20)', 'L("top", "energy-cell-seating", trim_ms=[14, 70], gain_db=4, fade_out_ms=20)'),
 ('trim_ms=[272, 600], off_ms=HIT - 8, gain_db=0, fade_in_ms=3', 'trim_ms=[272, 600], off_ms=HIT - 8, gain_db=-6, fade_in_ms=3'),
 ('L("top", "electrical-arc-snap", off_ms=HIT, gain_db=-4, decay_ms=120, hold_ms=120)', 'L("top", "electrical-arc-snap", off_ms=HIT, gain_db=0, decay_ms=120, hold_ms=120)'),
 ('S("body", "sub", f0=78, f1=66, glide_ms=30, decay_ms=30, h2=0.6, h3=0.6, drive=1.2, len_ms=220, off_ms=HIT, gain_db=-3)', 'S("body", "sub", f0=78, f1=66, glide_ms=30, decay_ms=22, h2=0.6, h3=0.6, drive=1.2, len_ms=220, off_ms=HIT, gain_db=-4)'),
])
