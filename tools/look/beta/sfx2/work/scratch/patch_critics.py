# -*- coding: utf-8 -*-
import io

p = "C:/Users/佐藤　陸/prismfall/prismfall/tools/audio/xgear_sfx_critics.py"
s = io.open(p, encoding="utf-8", newline="").read()
crlf = "\r\n" in s
t = s.replace("\r\n", "\n")
rep = [
    ('    ap.add_argument("--md")\n',
     '    ap.add_argument("--md")\n    ap.add_argument("--base", default="sfx", help="ラウンドの置き場の親（tools/look/beta/<base>/<round>/key.json）。音の第 2 段 = sfx2")\n'),
    ('    key = json.load(open(os.path.join(ROOT, "tools", "look", "beta", "sfx", a.round, "key.json"), encoding="utf-8"))\n    ctrl = {i: v for i, v in key.items() if v.get("control")}\n',
     '    key = json.load(open(os.path.join(ROOT, "tools", "look", "beta", a.base, a.round, "key.json"), encoding="utf-8"))\n'
     '    key = {i: v for i, v in key.items() if not i.startswith("_")}   # _sets など（番号でない欄）\n'
     '    ctrl = {i: v for i, v in key.items() if v.get("control")}\n'
     '    pos = {i for i, v in key.items() if v.get("positive")}   # 陽性対照（第 2 段）= 平均から外し、点を別に出す\n'),
    ('        real = [v for i, v in scores.items() if i not in ctrl]\n',
     '        real = [v for i, v in scores.items() if i not in ctrl and i not in pos]\n'
     '        if "ver" in next(iter(key.values()), {}):   # 第 2 段: 版ごとの平均（s1 = 第 1 段の音・s2 = 第 2 段の音）と陽性対照の点\n'
     '            byv = {}\n'
     '            for i, v in scores.items():\n'
     '                if i in key and i not in ctrl:\n'
     '                    byv.setdefault(key[i]["ver"], []).append(v)\n'
     '            detail.append("- 役 %s: 版ごとの平均 = %s" % (role, "・".join("%s %.2f（%d 個）" % (k, sum(v) / len(v), len(v)) for k, v in sorted(byv.items()))))\n'
     '            real = byv.get("s2", real)   # 平均の点 = 第 2 段の音だけ（第 1 段の音は比べの土台）\n'),
]
for a_, b_ in rep:
    assert t.count(a_) == 1, a_[:60]
    t = t.replace(a_, b_)
# 第 2 段の版ごとの平均を summary にも入れる
a_ = '        summary[role] = {"use": use, "avg": avg,'
assert t.count(a_) == 1
t = t.replace(a_, '        summary[role] = {"by_ver": ({k: sum(v) / len(v) for k, v in byv.items()} if "ver" in next(iter(key.values()), {}) else {}), "use": use, "avg": avg,')
if crlf:
    t = t.replace("\n", "\r\n")
io.open(p, "w", encoding="utf-8", newline="").write(t)
print("ok")
