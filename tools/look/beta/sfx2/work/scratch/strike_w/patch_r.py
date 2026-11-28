import os
p = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'mkreport.py')
s = open(p, encoding='utf-8').read()
a = "head = open(os.path.join(ST, 'report_head.md'), encoding='utf-8').read()\ntail = open(os.path.join(ST, 'report_tail.md'), encoding='utf-8').read()\n"
assert a in s
s = s.replace(a, "from report_text import HEAD as head, TAIL as tail\n")
b = "dst = 'tools/look/beta/sfx2/parts/strike.md'\nopen(dst, 'w', encoding='utf-8').write('\n'.join(o))\nprint('wrote', dst, len('\n'.join(o)))\n"
assert b in s
s = s.replace(b, "import sys\nsys.stdout.reconfigure(encoding='utf-8')\nprint('\n'.join(o))\n")
s = s.replace("import json, os\n", "import json, os, sys\nsys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))\n", 1)
open(p, 'w', encoding='utf-8').write(s)
