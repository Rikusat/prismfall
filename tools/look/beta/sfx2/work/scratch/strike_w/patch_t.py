import os
p = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tune.py')
s = open(p, encoding='utf-8').read()
a = "        nf = len(bad) + len(badc)\n"
b = """        extra = []
        for cond in [c_ for c_ in os.environ.get('TGT', '').split(',') if c_]:
            k_, v_ = cond.split('>=') if '>=' in cond else cond.split('<=')
            val = m[k_]
            if ('>=' in cond and val < float(v_)) or ('<=' in cond and val > float(v_)): extra.append('狙い ' + cond + ' (%.2f)' % val)
        bad = bad + extra
        nf = len(bad) + len(badc)
"""
assert s.count(a) == 1; s = s.replace(a, b)
a2 = "att %.0f pk %.0f cen %.0f flat %.2f | %s' % ("
b2 = "att %.0f pk %.0f cen %.0f flat %.2f | br %.0f Wflat %.2f 2-5k %.0f >5k %.0f | %s' % ("
assert s.count(a2) == 1; s = s.replace(a2, b2)
a3 = "mm['attack_ms'], mm['peak_ms'], mm['centroid'], mm['flat'], '・'.join(r[4])))"
b3 = "mm['attack_ms'], mm['peak_ms'], mm['centroid'], mm['flat'], m['bright_pct'], m['flat'], m['harsh_pct'], m['high_pct'], '・'.join(r[4])))"
assert s.count(a3) == 1; s = s.replace(a3, b3)
open(p, 'w', encoding='utf-8').write(s)
