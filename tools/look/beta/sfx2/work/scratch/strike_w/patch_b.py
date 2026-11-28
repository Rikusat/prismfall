import os, sys
G = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gen')
def patch(fn, pairs):
    p = os.path.join(G, fn); s = open(p, encoding='utf-8').read()
    for a, b in pairs:
        assert s.count(a) == 1, (fn, a, s.count(a)); s = s.replace(a, b)
    open(p, 'w', encoding='utf-8').write(s)
patch('s_wall_push.py', [('trim_ms=[126, 620], off_ms=40, gain_db=-5, fade_in_ms=6', 'trim_ms=[126, 620], off_ms=40, gain_db=1, fade_in_ms=6')])
patch('s_decoy_out.py', [('L("top", "armored-track-tensioner-snaps-once", trim_ms=[0, 50], gain_db=2, fade_out_ms=20)', 'L("top", "armored-track-tensioner-snaps-once", trim_ms=[0, 50], gain_db=6, fade_out_ms=20)'),
                         ('trim_ms=[316, 520], off_ms=HIT - 6, gain_db=0, fade_in_ms=4)', 'trim_ms=[316, 520], off_ms=HIT - 6, gain_db=-3, fade_in_ms=4)')])
