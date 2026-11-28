import os
G = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gen')
def patch(fn, pairs):
    p = os.path.join(G, fn); s = open(p, encoding='utf-8').read()
    for a, b in pairs:
        assert s.count(a) == 1, (fn, a, s.count(a)); s = s.replace(a, b)
    open(p, 'w', encoding='utf-8').write(s)
patch('s_jam_pulse.py', [
 ('trem_hz=40, trem_depth=0.6, gain_db=-10,', 'trem_hz=40, trem_depth=0.6, gain_db=-10,'),
 ('L("core", "decommissioned-conduit-arc", trim_ms=[96, 520], off_ms=HIT, gain_db=-1)', 'L("core", "decommissioned-conduit-arc", trim_ms=[96, 520], off_ms=HIT, gain_db=2)'),
 ('S("top", "crackle", rate=700, band=[2000, 6000], decay_ms=90, len_ms=260, off_ms=HIT, gain_db=-10),\n        S("top", "noise", band=[300, 7500], decay_ms=90, len_ms=260, off_ms=HIT, gain_db=-8),',
  'S("top", "crackle", rate=700, band=[2000, 6000], decay_ms=90, len_ms=260, off_ms=HIT, gain_db=-1),\n        S("top", "noise", band=[300, 7500], decay_ms=90, len_ms=260, off_ms=HIT, gain_db=-6),'),
 ('SOUND = sound("jam_pulse", "ジャミングパルス（ジャマー E）", "skill", 2, -22, 6000, 500,', 'SOUND = sound("jam_pulse", "ジャミングパルス（ジャマー E）", "skill", 2, -22, 8000, 500,'),
 ('弾ける放電の束 + 短い低い胴 + 電源が落ちる低い唸り（16 m の輪の電気の弾け）', '弾ける放電の束と広い帯の電気のざらつき + 短い低い胴 + 電源が落ちる低い唸り（16 m の輪の電気の弾け）'),
])
patch('s_decoy_out.py', [
 ('S("top", "whine", f0=300, f1=700, len_ms=228, off_ms=28, amp="up", curve=1.4, trem_hz=18, trem_depth=0.6, gain_db=-14, fade_in_ms=10, fade_out_ms=12),\n        L("core", "portal-snap-closed"',
  'S("top", "whine", f0=1300, f1=420, len_ms=228, off_ms=28, amp="up", curve=1.4, trem_hz=26, trem_depth=0.6, noise=0.35, band=[1800, 6500], gain_db=-12, fade_in_ms=10, fade_out_ms=12),\n        L("core", "portal-snap-closed"'),
 ('        S("top", "ring", f=990, ratios=[1.0, 1.07, 2.0, 2.14], decay_ms=120, len_ms=180, off_ms=HIT, gain_db=-12),\n     ],\n     "room": {"t60_ms": 200, "wet_db": -15, "pre_ms": 8, "hpf": 400, "lpf": 5000},\n     "bus": {"harm_db": -3, "len_ms": 450},\n     "post": {}}\nB = {',
  '        S("top", "ring", f=990, ratios=[1.0, 1.07, 2.0, 2.14], decay_ms=120, len_ms=180, off_ms=HIT, gain_db=-12),\n        L("top", "decommissioned-conduit-arc", trim_ms=[96, 330], off_ms=HIT + 4, gain_db=-6),\n        S("top", "crackle", rate=500, band=[2500, 8000], decay_ms=70, len_ms=180, off_ms=HIT, gain_db=-9),\n     ],\n     "room": {"t60_ms": 200, "wet_db": -15, "pre_ms": 8, "hpf": 400, "lpf": 5000},\n     "bus": {"harm_db": -3, "len_ms": 450},\n     "post": {}}\nB = {'),
 ('門が閉じる録音を芯に = 空気の裂けの前打ち → 揺らぎが育つ → 像が分かれる低い吸い込みの一打 + うなる 2 本の鳴り（屈折の揺らぎ）', '門が閉じる録音を芯に = 空気の裂けの前打ち → 下がりながら育つ電気の揺らぎ → 像が分かれる低い吸い込みの一打 + うなる 2 本の鳴り + 電気の弾け（屈折の揺らぎ・ジャマーの電気の印）'),
])
