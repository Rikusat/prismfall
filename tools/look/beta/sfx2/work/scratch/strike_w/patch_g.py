import os
G = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gen')
def patch(fn, pairs):
    p = os.path.join(G, fn); s = open(p, encoding='utf-8').read()
    for a, b in pairs:
        assert s.count(a) == 1, (fn, a, s.count(a)); s = s.replace(a, b)
    open(p, 'w', encoding='utf-8').write(s)
patch('s_impact.py', [
 ('S("body", "sub", f0=54, f1=46, glide_ms=70, decay_ms=70, h2=0.8, h3=0.5, drive=1.2, len_ms=500, gain_db=0)', 'S("body", "sub", f0=54, f1=46, glide_ms=70, decay_ms=50, h2=0.8, h3=0.5, drive=1.2, len_ms=500, gain_db=2)'),
 ('"bus": {"harm_db": -6, "drive": 1.4, "high_shelf": [2500, 4], "len_ms": 900},\n     "post": {"limit_max_db": 10}}\nB = {', '"bus": {"harm_db": -6, "drive": 1.8, "high_shelf": [2500, 4], "len_ms": 900},\n     "post": {"limit_max_db": 10}}\nB = {'),
])
patch('picks.py', [
 ('形 low −10.6（B −10.7・C −10.9 と同じ幅の内）・ファイルの low −6.6・punch −4.2（3 つの中で punch がいちばん大きい）。', 'E3 でも A（形 low −9.8 ↔ B −10.7・C −10.9 = 第 1 段の −9.7 と同じ高さ）・ファイルの low −5.8・punch −3.6（3 つの中でいちばん大きい）。'),
 ('ファイルの low −6.6 は W10', 'ファイルの low −5.8 は W10'),
 ('奥の手 3 つの最小（low −6.7・punch −4.3）で余白 low 1.1 dB・punch 1.3 dB。', '奥の手 3 つの最小（ray_land の low −6.7・punch −4.3）で、まとめ役の狙い（low ≥ −7.6・punch ≥ −5.4）まで余白 low 0.9 dB・punch 1.1 dB。'),
])
