import io
p = r"C:\Users\佐藤　陸\AppData\Local\Temp\claude\dc90ace8c32ba409\ad2869fa-7737-4e8e-95cf-745a2cbd6296\scratchpad\gen_energy.py"
s = io.open(p, encoding="utf-8").read()


def rep(a, b, cnt=1):
    global s
    assert s.count(a) == cnt, (s.count(a), a)
    s = s.replace(a, b)


# ---- identity layers: pitch by Lumina macros (same as stage 1), not by resampling ----
rep('''TICK_S = lambda g: L("top", "radial-menu-detent-short-tick", g, 0, dur=0.06, pitch_st=-5)''',
    '''TICK_S = lambda g: L("top", "radial-menu-detent-short-tick", g, 0, dur=0.06, macros={"pitchShift": -5})''')
rep('''RISE_S = lambda g: L("top", "capacitor-charge-up", g, 30, dur=0.21, pitch_st=6, fade_in_ms=170, fade_out_ms=12)''',
    '''RISE_S = lambda g: L("top", "capacitor-charge-up", g, 30, dur=0.21, macros={"pitchShift": 6}, fade_in_ms=170, fade_out_ms=12)''')
rep('''GRAB = lambda g: L("body", "tractor-beam-grab", g, 240, dur=0.21, pitch_st=4)''',
    '''GRAB = lambda g: L("body", "tractor-beam-grab", g, 240, dur=0.21, macros={"pitchShift": 4})''')
rep('''SPOOL_N = lambda g: L("top", "power-core-spool-up", g, 30, dur=0.17, pitch_st=7, fade_in_ms=140, fade_out_ms=12)''',
    '''SPOOL_N = lambda g: L("top", "power-core-spool-up", g, 30, dur=0.17, macros={"pitchShift": 7}, fade_in_ms=140, fade_out_ms=12)''')
rep('''PING_R = lambda g: L("top", "hologram-scan-ping", g, 0, dur=0.12, pitch_st=-3)''',
    '''PING_R = lambda g: L("top", "hologram-scan-ping", g, 0, dur=0.12, macros={"pitchShift": -3})''')
rep('''SPOOL_R = lambda g: L("top", "power-core-spool-up", g, 30, dur=0.19, pitch_st=2, fade_in_ms=160, fade_out_ms=12)''',
    '''SPOOL_R = lambda g: L("top", "power-core-spool-up", g, 30, dur=0.19, macros={"pitchShift": 2}, fade_in_ms=160, fade_out_ms=12)''')
rep('''DISCH_F = lambda g: L("top", "prism-repeater-clear-energy-discharge", g, 0, dur=0.32, pitch_st=3)''',
    '''DISCH_F = lambda g: L("top", "prism-repeater-clear-energy-discharge", g, 0, dur=0.32, macros={"pitchShift": 3})''')
rep('''SPOOL_F = lambda g: L("top", "power-core-spool-up", g, 0, dur=0.32, pitch_st=5)''',
    '''SPOOL_F = lambda g: L("top", "power-core-spool-up", g, 0, dur=0.32, macros={"pitchShift": 5})''')
rep('''TICK = lambda g: L("top", "settings-focus-felt-tick", g, 0, dur=0.055, pitch_st=3)''',
    '''TICK = lambda g: L("top", "settings-focus-felt-tick", g, 0, dur=0.055, macros={"pitchShift": 3})''')
rep('''HUM = lambda g: L("body", "energy-blade-hum-loop", g, 0, dur=0.95, pitch_st=7, fade_in_ms=50, fade_out_ms=150)''',
    '''HUM = lambda g: L("body", "energy-blade-hum-loop", g, 0, dur=0.95, macros={"pitchShift": 7}, fade_in_ms=50, fade_out_ms=150)''')
rep('''DISCH_M = lambda g: L("top", "prism-repeater-clear-energy-discharge", g, 0, dur=0.3, pitch_st=5)''',
    '''DISCH_M = lambda g: L("top", "prism-repeater-clear-energy-discharge", g, 0, dur=0.3, macros={"pitchShift": 5})''')

# ---- beam_repair ----
rep('''swell(-8.0, 104, 250, 260, f1=100, h2=0.35),
                     BLOOM(-1.0),''', '''swell(-6.0, 84, 250, 260, h2=0.6, h3=0.2),
                     BLOOM(-1.0),''')
rep('''L("core", "bright-energy-impact-on-armor", -2.0, 170, fade_in_ms=70, decay_ms=160, hold_ms=120),
                     swell(-8.0, 110, 240, 250, f1=104, h2=0.4),
                     BLOOM(-2.0),''', '''L("core", "bright-energy-impact-on-armor", -4.0, 170, fade_in_ms=70, decay_ms=160, hold_ms=120),
                     swell(-8.0, 110, 240, 250, f1=104, h2=0.4),
                     BLOOM(0.0),''')
# ---- scan ----
rep('''swell(-9.0, 96, 175, 250, off=30, h2=0.5, h3=0.15)],''', '''swell(-7.0, 96, 175, 250, off=30, h2=0.5, h3=0.15)],''')
rep('''swell(-12.0, 90, 175, 250, off=30, h2=0.5)],''', '''swell(-10.0, 90, 175, 250, off=30, h2=0.5)],''')
rep('''swell(-14.0, 100, 175, 250, off=30, h2=0.4)],''', '''swell(-10.0, 100, 175, 250, off=30, h2=0.4)],''')
# ---- drone B ----
rep('''L("top", "drone-landing-gear-deploy", -2.0, 0, trim_ms=[0, 200], decay_ms=50, hold_ms=30, fade_out_ms=40),''',
    '''L("top", "drone-landing-gear-deploy", -5.0, 0, trim_ms=[0, 200], decay_ms=50, hold_ms=30, fade_out_ms=40),''')
# ---- barrier_on ----
rep('''"layers": [EDGE(4.0), FRAME(-3.0),
                     L("core", "energy-shield-block", -2.0, 262, trim_ms=[0, 160], fade_in_ms=6, fade_out_ms=50),
                     S("top", "ring", -12.0, 268, f=740, ratios=[1.0, 2.76, 5.4], decay_ms=90, len_ms=150),
                     swell(-10.0, 86, 225, 130, off=40, h2=0.5, h3=0.2)],''', '''"layers": [EDGE(3.0), FRAME(-3.0),
                     L("core", "energy-shield-block", -1.0, 262, trim_ms=[0, 160], fade_in_ms=6, fade_out_ms=50),
                     S("top", "ring", -12.0, 268, f=740, ratios=[1.0, 2.76, 5.4], decay_ms=90, len_ms=150),
                     swell(-7.0, 86, 225, 130, off=40, h2=0.5, h3=0.2)],''')
rep('''"layers": [EDGE(5.0), FRAME(-3.0),
                     L("core", "tripod-leg-clamp-lock", -3.0, 265, trim_ms=[0, 155], fade_out_ms=50),
                     S("top", "ring", -10.0, 268, f=620, ratios=[1.0, 2.76, 5.4], decay_ms=80, len_ms=150),
                     swell(-11.0, 90, 225, 130, off=40, h2=0.5, h3=0.2)],''', '''"layers": [EDGE(2.0), FRAME(-3.0),
                     L("core", "tripod-leg-clamp-lock", 0.0, 265, trim_ms=[0, 155], fade_out_ms=50),
                     S("top", "ring", -10.0, 268, f=620, ratios=[1.0, 2.76, 5.4], decay_ms=80, len_ms=150),
                     swell(-8.0, 90, 225, 130, off=40, h2=0.5, h3=0.2)],''')
rep('''"layers": [EDGE(5.0), FRAME(-4.0),
                     L("core", "heavy-metal-door-slam", -3.0, 262, trim_ms=[0, 158], decay_ms=55, hold_ms=50, lpf=3500),
                     L("top", "relay-panel-brownout-warning", -8.0, 268, trim_ms=[0, 150], fade_out_ms=80),
                     swell(-14.0, 84, 225, 130, off=40, h2=0.5, h3=0.2)],''', '''"layers": [EDGE(2.0), FRAME(-4.0),
                     L("core", "heavy-metal-door-slam", 0.0, 262, trim_ms=[0, 158], decay_ms=55, hold_ms=50, lpf=3500),
                     L("top", "relay-panel-brownout-warning", -8.0, 268, trim_ms=[0, 150], fade_out_ms=80),
                     swell(-9.0, 84, 225, 130, off=40, h2=0.5, h3=0.2)],''')
# ---- road A ----
rep('''STRETCH(-10.0),
                     swell(-10.0, 96, 220, 150, off=30, h2=0.4)],''', '''STRETCH(-6.0),
                     S("top", "ring", -13.0, 225, f=2640, ratios=[1.0, 1.5, 2.02], decay_ms=110, len_ms=180),
                     swell(-8.0, 96, 220, 150, off=30, h2=0.4)],''')
# ---- fly_up ----
rep('''S("top", "whine", -9.0, 0, f0=330, f1=660, len_ms=300, curve=0.8, amp="flat", fade_in_ms=30, fade_out_ms=120),
                     sub(-7.0, 94, 300, 35, 150, f1=110, glide=120, h2=0.4)],''', '''S("top", "whine", -6.0, 0, f0=330, f1=660, len_ms=300, curve=0.8, amp="flat", fade_in_ms=30, fade_out_ms=120),
                     sub(-4.0, 94, 300, 35, 150, f1=110, glide=120, h2=0.4)],''')
rep('''S("top", "whine", -8.0, 0, f0=260, f1=780, len_ms=300, curve=0.8, amp="flat", fade_in_ms=30, fade_out_ms=120),
                     sub(-7.0, 98, 300, 35, 150, f1=112, glide=120, h2=0.4)],''', '''S("top", "whine", -6.0, 0, f0=260, f1=780, len_ms=300, curve=0.8, amp="flat", fade_in_ms=30, fade_out_ms=120),
                     sub(-4.0, 98, 300, 35, 150, f1=112, glide=120, h2=0.4)],''')
rep('''S("top", "whine", -10.0, 0, f0=392, f1=588, len_ms=300, curve=1.0, amp="flat", fade_in_ms=30, fade_out_ms=120),
                     sub(-8.0, 100, 300, 35, 150, f1=116, glide=120, h2=0.4)],''', '''S("top", "whine", -6.0, 0, f0=392, f1=588, len_ms=300, curve=1.0, amp="flat", fade_in_ms=30, fade_out_ms=120),
                     sub(-5.0, 100, 300, 35, 150, f1=116, glide=120, h2=0.4)],''')
# ---- cloak B / C ----
rep('''sub(-10.0, 96, 360, 200, 110, off=30, h2=0.5, h3=0.2),''', '''swell(-9.0, 96, 205, 140, off=30, h2=0.5, h3=0.2),''')
rep('''sub(-6.0, 106, 380, 200, 100, off=20, f1=98, h2=0.55, h3=0.2),''', '''swell(-6.0, 106, 215, 140, off=20, f1=98, h2=0.55, h3=0.2),''')
# ---- mirage ----
rep('''sub(-4.0, 80, 950, 90, 330, h2=0.5, h3=0.2)],''', '''sub(-2.0, 80, 950, 90, 330, h2=0.5, h3=0.2)],''')
rep('''ratios=[1.0, 2.4, 3.9], decay_ms=140, len_ms=320) for i in range(6)]''', '''ratios=[1.0, 2.4, 3.9], decay_ms=220, len_ms=480) for i in range(6)]''')
io.open(p, "w", encoding="utf-8").write(s)
print("ok")
