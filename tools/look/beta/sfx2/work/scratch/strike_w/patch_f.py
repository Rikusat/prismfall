import os
p = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gen', 'picks.py')
s = open(p, encoding='utf-8').read()
a = "W7 は hit_taken（ほかの群）のファイルの low ≤ −8.6・punch ≤ −6.2 に依る。"
b = "W7 の相手 = hit_taken（ほかの群・まとめ役の数 = ファイルの low ≤ −9.8・punch ≤ −7.6）= 奥の手 3 つの最小（low −6.7・punch −4.3）で余白 low 1.1 dB・punch 1.3 dB。"
assert s.count(a) == 1; open(p, 'w', encoding='utf-8').write(s.replace(a, b))
