import os
G = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gen')
def patch(fn, pairs):
    p = os.path.join(G, fn); s = open(p, encoding='utf-8').read()
    for a, b in pairs:
        assert s.count(a) == 1, (fn, a, s.count(a)); s = s.replace(a, b)
    open(p, 'w', encoding='utf-8').write(s)
patch('s_armor_break.py', [
 ('L("top", "energy-blade-ignite", off_ms=PRE, gain_db=-14, decay_ms=140, hold_ms=120)', 'L("top", "energy-blade-ignite", off_ms=PRE, gain_db=-9, decay_ms=140, hold_ms=120)'),
 ('L("core", "blacksmith-anvil-strike", off_ms=HIT - 18, gain_db=-5)', 'L("core", "blacksmith-anvil-strike", off_ms=HIT - 18, gain_db=-2)'),
 ('"bus": {"harm_db": -3, "high_shelf": [1500, 5], "len_ms": 450},', '"bus": {"harm_db": -3, "len_ms": 450},'),
])
