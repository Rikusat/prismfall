import os
G = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gen')
def patch(fn, pairs):
    p = os.path.join(G, fn); s = open(p, encoding='utf-8').read()
    for a, b in pairs:
        assert s.count(a) == 1, (fn, a, s.count(a)); s = s.replace(a, b)
    open(p, 'w', encoding='utf-8').write(s)
patch('s_ray_land.py', [
 ('L("core", "thunder-at-a-quarry-floor-sharp-clap-and-return", trim_ms=[14, 700], fade_in_ms=2, gain_db=0, decay_ms=100, hold_ms=60)', 'L("core", "thunder-at-a-quarry-floor-sharp-clap-and-return", trim_ms=[14, 700], fade_in_ms=2, gain_db=0, decay_ms=70, hold_ms=60)'),
 ('S("body", "sub", f0=60, f1=50, glide_ms=50, decay_ms=60, h2=0.8, h3=0.5, drive=1.3, len_ms=450, gain_db=1)', 'S("body", "sub", f0=60, f1=50, glide_ms=50, decay_ms=40, h2=0.8, h3=0.5, drive=1.3, len_ms=450, gain_db=3.6)'),
 ('S("body", "sub", f0=205, f1=176, glide_ms=40, decay_ms=55, h2=0.4, h3=0.2, drive=1.0, len_ms=350, gain_db=-6)', 'S("body", "sub", f0=205, f1=176, glide_ms=40, decay_ms=40, h2=0.4, h3=0.2, drive=1.0, len_ms=350, gain_db=0)'),
 ('L("top", "bright-energy-impact-on-armor", gain_db=-6, decay_ms=70, hold_ms=330)', 'L("top", "bright-energy-impact-on-armor", gain_db=-10, decay_ms=70, hold_ms=330)'),
 ('L("top", "glass-wall-collapse", gain_db=1, lpf=7000)', 'L("top", "glass-wall-collapse", gain_db=-3, lpf=7000)'),
 ('L("body", "flash-charge-explosion-empty-corridor", gain_db=-6, hpf=160, decay_ms=120, hold_ms=60)', 'L("body", "flash-charge-explosion-empty-corridor", gain_db=-14, hpf=160, decay_ms=120, hold_ms=60)'),
 ('L("top", "glass-guard-screen-hard-impact-and-scatter", off_ms=8, hpf=1500, gain_db=-4, decay_ms=160, hold_ms=140)', 'L("top", "glass-guard-screen-hard-impact-and-scatter", off_ms=8, hpf=1500, gain_db=-5, decay_ms=160, hold_ms=140)'),
 ('S("top", "ring", f=2350, ratios=[1.0, 1.41, 1.93, 2.6], decay_ms=280, len_ms=500, gain_db=-8, spread=0.01)', 'S("top", "ring", f=2350, ratios=[1.0, 1.41, 1.93, 2.6], decay_ms=280, len_ms=500, gain_db=-7, spread=0.01)'),
 ('落雷の録音の割れを芯に = 頭の割れ + 低い胴 → 装甲に当たる光の一打の鳴り + 結晶の欠片', '落雷の録音の割れを芯に = 頭の割れ + 低い胴 → 光の成分（ガラスの面が砕けて散る録音 + 高い澄んだ鳴りの線 + 結晶の欠片）+ 装甲に当たる光の一打の鳴り'),
])
