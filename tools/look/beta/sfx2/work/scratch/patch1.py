import io
p = r"C:\Users\佐藤　陸\AppData\Local\Temp\claude\dc90ace8c32ba409\ad2869fa-7737-4e8e-95cf-745a2cbd6296\scratchpad\gen_energy.py"
s = io.open(p, encoding="utf-8").read()


def rep(a, b, cnt=1):
    global s
    assert s.count(a) == cnt, (s.count(a), a)
    s = s.replace(a, b)


# helper: swell
rep('''def room(t60, wet=-15, pre=10):''', '''def swell(g, f0, crest, tail, off=0.0, f1=None, h2=0.4, h3=0.0, role="body"):
    """low body that rises to its crest at off+crest and is gone tail ms later (sub: attack = decay = crest -> t*exp(-t/crest) peaks at crest)"""
    d = sub(g, f0, crest + tail, crest, crest, off=off, f1=f1, h2=h2, h3=h3, role=role, glide=max(60, crest))
    d["fade_out_ms"] = tail
    return d


def room(t60, wet=-15, pre=10):''')

# beam_repair A
rep('''L("core", "energy-shield-collapse", 0.0, 95, lpf=5000),
                     sub(-4.0, 104, 520, 250, 240, f1=100, h2=0.35),
                     BLOOM(-3.0),''', '''L("core", "energy-shield-collapse", -3.0, 95, lpf=5000),
                     swell(-8.0, 104, 250, 260, f1=100, h2=0.35),
                     BLOOM(-1.0),''')
rep('''sub(-9.0, 98, 500, 200, 220, h2=0.25),
                     BLOOM(-2.0),''', '''swell(-11.0, 98, 220, 250, h2=0.25),
                     BLOOM(-2.0),''')
rep('''sub(-5.0, 110, 520, 200, 220, f1=104, h2=0.4),
                     BLOOM(-2.0),''', '''swell(-8.0, 110, 240, 250, f1=104, h2=0.4),
                     BLOOM(-2.0),''')
# beam_stun
rep('''"layers": [TICK_S(0.0), RISE_S(-8.0),
                     L("core", "decommissioned-conduit-arc", -4.0, 238, dur=0.21, lpf=6500),
                     GRAB(0.0),
                     sub(-3.0, 92, 400, 205, 90, off=30, h2=0.45, h3=0.15)],''', '''"layers": [TICK_S(3.0), RISE_S(-8.0),
                     L("core", "decommissioned-conduit-arc", -4.0, 238, dur=0.21, lpf=6500),
                     GRAB(0.0),
                     swell(-7.0, 92, 215, 170, off=30, h2=0.45, h3=0.15)],''')
rep('''"layers": [TICK_S(0.0),
                     S("top", "whine", -12.0, 30, f0=300, f1=1100, len_ms=210, curve=1.4, amp="up", fade_out_ms=12),
                     L("core", "energy-shield-block", 0.0, 238, trim_ms=[0, 215], fade_out_ms=60),
                     GRAB(-5.0),
                     S("top", "crackle", -12.0, 240, rate=500, band=[2500, 7500], decay_ms=70, len_ms=200),
                     sub(-9.0, 96, 400, 205, 90, off=30, h2=0.4)],''', '''"layers": [TICK_S(5.0),
                     S("top", "whine", -12.0, 30, f0=300, f1=1100, len_ms=210, curve=1.4, amp="up", fade_out_ms=12),
                     L("core", "energy-shield-block", -2.0, 238, trim_ms=[0, 215], fade_in_ms=6, fade_out_ms=60),
                     GRAB(-5.0),
                     S("top", "crackle", -12.0, 240, rate=500, band=[2500, 7500], decay_ms=70, len_ms=200),
                     swell(-12.0, 96, 215, 170, off=30, h2=0.4)],''')
rep('''"layers": [TICK_S(0.0), RISE_S(-8.0),
                     L("core", "tripod-leg-clamp-lock", 0.0, 238, trim_ms=[0, 215], fade_out_ms=60),
                     GRAB(-4.0),
                     S("top", "ring", -12.0, 240, f=960, decay_ms=70, len_ms=200),
                     sub(-8.0, 88, 400, 205, 90, off=30, h2=0.5, h3=0.2)],''', '''"layers": [TICK_S(5.0), RISE_S(-8.0),
                     L("core", "tripod-leg-clamp-lock", -3.0, 238, trim_ms=[0, 215], fade_out_ms=60),
                     GRAB(-3.0),
                     S("top", "ring", -12.0, 240, f=960, decay_ms=70, len_ms=200),
                     swell(-11.0, 88, 215, 170, off=30, h2=0.5, h3=0.2)],''')
# scan
rep('''PING1(0.0),
                     sub(-3.0, 96, 460, 170, 170, off=30, h2=0.4)],''', '''PING1(0.0),
                     swell(-9.0, 96, 175, 250, off=30, h2=0.5, h3=0.15)],''')
rep('''L("core", "clipped-energy-shot-in-a-tunnel", -4.0, 150, trim_ms=[0, 350], lpf=1500, fade_in_ms=40, fade_out_ms=150),
                     PING1(0.0),
                     sub(-8.0, 90, 460, 170, 170, off=30, h2=0.4)],''', '''L("core", "clipped-energy-shot-in-a-tunnel", -7.0, 150, trim_ms=[0, 350], lpf=1500, fade_in_ms=40, fade_out_ms=150),
                     PING1(0.0),
                     swell(-12.0, 90, 175, 250, off=30, h2=0.5)],''')
rep('''"layers": [PING0(-1.0), SPOOL_N(-6.0),
                     L("core", "energy-shield-block", -2.0, 195,''', '''"layers": [PING0(2.0), SPOOL_N(-6.0),
                     L("core", "energy-shield-block", -4.0, 195,''')
rep('''sub(-12.0, 100, 460, 170, 170, off=30, h2=0.4)],''', '''swell(-14.0, 100, 175, 250, off=30, h2=0.4)],''')
# drone
rep('''"layers": [BAY(-2.0),
                     L("core", "drone-motor-arms-click", 0.0, 110),
                     L("top", "survey-quadcopter-vertical-launch", -8.0, 250, trim_ms=[850, 1100], fade_in_ms=40, fade_out_ms=150),
                     sub(-4.0, 112, 440, 200, 110, off=60, f1=118, glide=150, h2=0.4)],''', '''"layers": [BAY(-3.0),
                     L("top", "drone-motor-arms-click", 1.0, 0, trim_ms=[0, 70], fade_out_ms=20),
                     L("core", "drone-motor-arms-click", -1.0, 170, trim_ms=[90, 330], fade_in_ms=10, fade_out_ms=60),
                     L("top", "survey-quadcopter-vertical-launch", -8.0, 250, trim_ms=[850, 1100], fade_in_ms=40, fade_out_ms=150),
                     swell(-9.0, 112, 200, 180, off=60, f1=118, h2=0.4)],''')
rep('''"layers": [BAY(-2.0),
                     L("top", "drone-landing-gear-deploy", -8.0, 0, trim_ms=[0, 240], fade_out_ms=40),
                     L("core", "pneumatic-launcher-practice-report", -1.0, 268, lpf=6000, decay_ms=70, hold_ms=60, trim_ms=[0, 230]),
                     sub(-8.0, 108, 440, 200, 110, off=60, h2=0.4)],''', '''"layers": [BAY(-5.0),
                     L("top", "drone-landing-gear-deploy", -2.0, 0, trim_ms=[0, 200], decay_ms=50, hold_ms=30, fade_out_ms=40),
                     L("core", "pneumatic-launcher-practice-report", 0.0, 268, lpf=6000, decay_ms=70, hold_ms=60, trim_ms=[0, 230]),
                     swell(-12.0, 108, 210, 180, off=60, h2=0.4)],''')
rep('''"layers": [BAY(-3.0),
                     L("core", "armored-hatch-latch-dogs-engage", -1.0, 240, trim_ms=[440, 640], fade_out_ms=60),
                     L("top", "ducted-fan-scout-lifts-into-transit", -9.0, 240, trim_ms=[100, 360], fade_in_ms=50, fade_out_ms=150),
                     sub(-5.0, 104, 440, 200, 110, off=60, h2=0.45)],''', '''"layers": [BAY(-4.0),
                     L("top", "armored-hatch-latch-dogs-engage", 0.0, 0, trim_ms=[0, 60], fade_out_ms=20),
                     L("core", "armored-hatch-latch-dogs-engage", -2.0, 240, trim_ms=[440, 640], fade_out_ms=60),
                     L("top", "ducted-fan-scout-lifts-into-transit", -9.0, 240, trim_ms=[100, 360], fade_in_ms=50, fade_out_ms=150),
                     swell(-9.0, 104, 200, 180, off=60, h2=0.45)],''')
# scope_in C
rep('''"layers": [L("core", "electric-mirror-folding", 0.0, 0, trim_ms=[20, 290], fade_out_ms=90),
                     ZOOM(-6.0),
                     L("top", "lens-hood-bayonet-click", -6.0, 170, trim_ms=[190, 320]),
                     sub(-7.0, 124, 240, 50, 80, off=20, h2=0.35)],''', '''"layers": [L("core", "electric-mirror-folding", 0.0, 0, trim_ms=[20, 290], fade_out_ms=90),
                     ZOOM(-6.0),
                     L("top", "lens-hood-bayonet-click", -2.0, 170, trim_ms=[190, 320]),
                     sub(-3.0, 104, 240, 50, 80, off=20, h2=0.45)],''')
# barrier_on
rep('''"layers": [EDGE(-3.0), FRAME(-3.0),
                     L("core", "energy-shield-block", 0.0, 262, trim_ms=[0, 160], fade_out_ms=50),
                     S("top", "ring", -12.0, 268, f=740, ratios=[1.0, 2.76, 5.4], decay_ms=90, len_ms=150),
                     sub(-6.0, 86, 380, 225, 100, off=40, h2=0.5, h3=0.2)],''', '''"layers": [EDGE(4.0), FRAME(-3.0),
                     L("core", "energy-shield-block", -2.0, 262, trim_ms=[0, 160], fade_in_ms=6, fade_out_ms=50),
                     S("top", "ring", -12.0, 268, f=740, ratios=[1.0, 2.76, 5.4], decay_ms=90, len_ms=150),
                     swell(-10.0, 86, 225, 130, off=40, h2=0.5, h3=0.2)],''')
rep('''"layers": [EDGE(-3.0), FRAME(-3.0),
                     L("core", "tripod-leg-clamp-lock", 0.0, 265, trim_ms=[0, 155], fade_out_ms=50),
                     S("top", "ring", -10.0, 268, f=620, ratios=[1.0, 2.76, 5.4], decay_ms=80, len_ms=150),
                     sub(-7.0, 90, 380, 225, 100, off=40, h2=0.5, h3=0.2)],''', '''"layers": [EDGE(5.0), FRAME(-3.0),
                     L("core", "tripod-leg-clamp-lock", -3.0, 265, trim_ms=[0, 155], fade_out_ms=50),
                     S("top", "ring", -10.0, 268, f=620, ratios=[1.0, 2.76, 5.4], decay_ms=80, len_ms=150),
                     swell(-11.0, 90, 225, 130, off=40, h2=0.5, h3=0.2)],''')
rep('''"layers": [EDGE(-3.0), FRAME(-4.0),
                     L("core", "heavy-metal-door-slam", 0.0, 262, trim_ms=[0, 158], decay_ms=55, hold_ms=50, lpf=3500),
                     L("top", "relay-panel-brownout-warning", -9.0, 268, trim_ms=[0, 150], fade_out_ms=80),
                     sub(-12.0, 84, 380, 225, 100, off=40, h2=0.5, h3=0.2)],''', '''"layers": [EDGE(5.0), FRAME(-4.0),
                     L("core", "heavy-metal-door-slam", -3.0, 262, trim_ms=[0, 158], decay_ms=55, hold_ms=50, lpf=3500),
                     L("top", "relay-panel-brownout-warning", -8.0, 268, trim_ms=[0, 150], fade_out_ms=80),
                     swell(-14.0, 84, 225, 130, off=40, h2=0.5, h3=0.2)],''')
# road
rep('''"layers": [PING_R(-10.0), SPOOL_R(-5.0),
                     L("core", "portal-unfold", 0.0, 220, trim_ms=[650, 860], fade_in_ms=25, fade_out_ms=110),
                     STRETCH(-13.0),
                     sub(-5.0, 96, 400, 215, 110, off=30, h2=0.4)],''', '''"layers": [PING_R(-10.0), SPOOL_R(-9.0),
                     L("core", "portal-unfold", 0.0, 215, trim_ms=[860, 1060], fade_in_ms=30, fade_out_ms=110),
                     STRETCH(-10.0),
                     swell(-10.0, 96, 220, 150, off=30, h2=0.4)],''')
rep('''"layers": [PING_R(-10.0), SPOOL_R(-3.0),
                     L("core", "wind-rising-against-a-sash", -5.0, 40, trim_ms=[120, 500], fade_in_ms=160, fade_out_ms=130, lpf=5000),
                     STRETCH(-8.0),
                     sub(-4.0, 92, 400, 215, 110, off=30, h2=0.4)],''', '''"layers": [PING_R(-10.0), SPOOL_R(-7.0),
                     L("core", "wind-rising-against-a-sash", -7.0, 40, trim_ms=[200, 560], fade_in_ms=200, fade_out_ms=140, lpf=5000),
                     STRETCH(-3.0),
                     swell(-8.0, 92, 220, 150, off=30, h2=0.4)],''')
rep('''STRETCH(-14.0),
                     sub(-6.0, 100, 400, 215, 110, off=30, h2=0.4)],''', '''STRETCH(-12.0),
                     swell(-9.0, 100, 220, 150, off=30, h2=0.4)],''')
# fly_up
rep('''"layers": [L("core", "survey-quadcopter-vertical-launch", -5.0, 0, trim_ms=[880, 1200], fade_in_ms=30, fade_out_ms=120),
                     DISCH_F(0.0), SPOOL_F(-10.0),
                     sub(-4.0, 94, 300, 35, 150, f1=110, glide=120, h2=0.4)],''', '''"layers": [L("core", "survey-quadcopter-vertical-launch", -8.0, 0, trim_ms=[880, 1200], fade_in_ms=30, fade_out_ms=120),
                     DISCH_F(0.0), SPOOL_F(-12.0),
                     S("top", "whine", -9.0, 0, f0=330, f1=660, len_ms=300, curve=0.8, amp="flat", fade_in_ms=30, fade_out_ms=120),
                     sub(-7.0, 94, 300, 35, 150, f1=110, glide=120, h2=0.4)],''')
rep('''"layers": [L("core", "arcade-missile-compact-ignition-snap", -5.0, 0, trim_ms=[0, 320], lpf=2200, fade_in_ms=18, decay_ms=110, hold_ms=40),
                     DISCH_F(-1.0),
                     S("top", "whine", -12.0, 0, f0=260, f1=900, len_ms=300, curve=0.8, amp="flat", fade_in_ms=30, fade_out_ms=120),
                     sub(-10.0, 98, 300, 35, 150, f1=112, glide=120, h2=0.4)],''', '''"layers": [L("core", "arcade-missile-compact-ignition-snap", -6.0, 0, trim_ms=[0, 320], lpf=1600, fade_in_ms=18, decay_ms=110, hold_ms=40),
                     DISCH_F(0.0),
                     S("top", "whine", -8.0, 0, f0=260, f1=780, len_ms=300, curve=0.8, amp="flat", fade_in_ms=30, fade_out_ms=120),
                     sub(-7.0, 98, 300, 35, 150, f1=112, glide=120, h2=0.4)],''')
rep('''"layers": [L("core", "armored-elevation-motor-free-play", -2.0, 0, trim_ms=[40, 360], pitch_st=3, fade_in_ms=20, fade_out_ms=120),
                     DISCH_F(-2.0), SPOOL_F(-9.0),
                     sub(-6.0, 100, 300, 35, 150, f1=116, glide=120, h2=0.4)],''', '''"layers": [L("core", "armored-elevation-motor-free-play", -6.0, 0, trim_ms=[40, 360], pitch_st=3, fade_in_ms=20, fade_out_ms=120),
                     DISCH_F(0.0), SPOOL_F(-12.0),
                     S("top", "whine", -10.0, 0, f0=392, f1=588, len_ms=300, curve=1.0, amp="flat", fade_in_ms=30, fade_out_ms=120),
                     sub(-8.0, 100, 300, 35, 150, f1=116, glide=120, h2=0.4)],''')
# cloak A
rep('''sub(-6.0, 100, 380, 210, 110, off=20, f1=94, h2=0.35)],''', '''swell(-9.0, 100, 215, 140, off=20, f1=94, h2=0.35)],''')
# ray_warn
rep('''S("body", "whine", -3.0, 0, f0=52, f1=104,''', '''S("body", "whine", -7.0, 0, f0=52, f1=104,''')
rep('''sub(-3.0, 62, 1480, 1300, 6000, h2=0.5, h3=0.2)],''', '''sub(-8.0, 62, 1480, 1300, 6000, h2=0.6, h3=0.3),
                     S("top", "crackle", -14.0, 700, rate=140, band=[2500, 6500], decay_ms=3000, len_ms=780, fade_in_ms=300, fade_out_ms=20)],''')
rep('''S("body", "whine", -6.0, 0, f0=70, f1=105,''', '''S("body", "whine", -9.0, 0, f0=70, f1=105,''')
# recovery B
rep('''L("core", "clipped-energy-shot-in-a-tunnel", -5.0, 0, trim_ms=[0, 950], lpf=1800,''', '''L("core", "clipped-energy-shot-in-a-tunnel", -7.0, 0, trim_ms=[0, 950], lpf=1800,''')
# mirage
rep('''DISCH_M(0.0), FLUT(-12.0),
                     sub(-1.0, 80, 950, 90, 330, h2=0.45, h3=0.15)],''', '''DISCH_M(0.0), FLUT(-12.0),
                     sub(-4.0, 80, 950, 90, 330, h2=0.5, h3=0.2)],''')
rep('''"layers": [L("core", "sci-fi-barricade-power-loss", 0.0, 0, trim_ms=[0, 1000], fade_out_ms=250),
                     DISCH_M(-2.0)]
                    + [S("top", "ring", -14.0,''', '''"layers": [L("core", "sci-fi-barricade-power-loss", -3.0, 0, trim_ms=[0, 1000], lpf=2500, fade_out_ms=250),
                     DISCH_M(0.0)]
                    + [S("top", "ring", -9.0,''')
io.open(p, "w", encoding="utf-8").write(s)
print("ok")
