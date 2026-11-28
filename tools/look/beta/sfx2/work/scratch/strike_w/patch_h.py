import os
p = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gen', 'picks.py')
s = open(p, encoding='utf-8').read()
for a, b in [("impact（bright 3%・重心 383 Hz・山 30 ms・長さ 883 ms）", "impact（bright 3%・重心 395 Hz・山 30 ms・長さ 883 ms）"),
             ("ファイルの low −6.2・punch −3.7 = 3 つの奥の手でいちばん上（第 1 段の順 = アンカーがいちばん大きい、を低音で保つ）。", "ファイルの low −6.2・punch −3.7。")]:
    assert s.count(a) == 1, a; s = s.replace(a, b)
open(p, 'w', encoding='utf-8').write(s)
