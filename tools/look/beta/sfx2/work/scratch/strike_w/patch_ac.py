import os
p = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gen', 'picks.py'); s = open(p, encoding='utf-8').read()
a = "canopy との r_spec 0.58。"; assert s.count(a) == 1
open(p, 'w', encoding='utf-8').write(s.replace(a, "canopy との r_spec 0.61（r_env 0.87）。"))
