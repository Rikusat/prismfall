import io
p = r"C:\Users\佐藤　陸\AppData\Local\Temp\claude\dc90ace8c32ba409\ad2869fa-7737-4e8e-95cf-745a2cbd6296\scratchpad\gen_energy.py"
s = io.open(p, encoding="utf-8").read()


def rep(a, b, cnt=1):
    global s
    assert s.count(a) == cnt, (s.count(a), a)
    s = s.replace(a, b)


rep('''L("core", "energy-shield-collapse", -3.0, 95, lpf=5000),
                     swell(-6.0, 84, 250, 260, h2=0.6, h3=0.2),
                     BLOOM(-1.0),''', '''L("core", "energy-shield-collapse", -5.0, 95, lpf=5000),
                     swell(-7.0, 84, 250, 260, h2=0.6, h3=0.2),
                     BLOOM(0.0),''')
rep('''"layers": [PING0(-1.0), SPOOL_N(-6.0),
                     L("core", "radar-console-sweep-contacts", -5.0, 200,''', '''"layers": [PING0(2.0), SPOOL_N(-6.0),
                     L("core", "radar-console-sweep-contacts", -5.0, 200,''')
rep('''"layers": [L("core", "arcade-missile-compact-ignition-snap", -6.0, 0, trim_ms=[0, 320], lpf=1600, fade_in_ms=18, decay_ms=110, hold_ms=40),
                     DISCH_F(0.0),
                     S("top", "whine", -6.0, 0, f0=260, f1=780, len_ms=300, curve=0.8, amp="flat", fade_in_ms=30, fade_out_ms=120),
                     sub(-4.0, 98, 300, 35, 150, f1=112, glide=120, h2=0.4)],''', '''"layers": [L("core", "arcade-missile-compact-ignition-snap", -8.0, 0, trim_ms=[0, 320], lpf=1600, fade_in_ms=18, decay_ms=110, hold_ms=40),
                     DISCH_F(0.0),
                     S("top", "whine", -4.0, 0, f0=260, f1=780, len_ms=300, curve=0.8, amp="flat", fade_in_ms=30, fade_out_ms=120),
                     sub(-2.0, 98, 300, 35, 150, f1=112, glide=120, h2=0.4)],''')
io.open(p, "w", encoding="utf-8").write(s)
print("ok")
