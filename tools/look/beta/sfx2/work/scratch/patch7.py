import io
p = r"C:\Users\佐藤　陸\AppData\Local\Temp\claude\dc90ace8c32ba409\ad2869fa-7737-4e8e-95cf-745a2cbd6296\scratchpad\gen_energy.py"
s = io.open(p, encoding="utf-8").read()


def rep(a, b, cnt=1):
    global s
    assert s.count(a) == cnt, (s.count(a), a)
    s = s.replace(a, b)


# road B: 山を 250 ms へ
rep('''"layers": [PING_R(-5.0), SPOOL_R(-3.0),
                     L("core", "wind-rising-against-a-sash", -6.0, 20, trim_ms=[200, 520], fade_in_ms=120, fade_out_ms=130, lpf=5000),''',
    '''"layers": [PING_R(-5.0), SPOOL_R(-6.0),
                     L("core", "wind-rising-against-a-sash", -6.0, 50, trim_ms=[230, 550], fade_in_ms=190, fade_out_ms=110, lpf=5000),''')
# recovery_field
rep('''sub(-1.5, 66, 900, 150, 330, h2=0.5, h3=0.15)],''', '''sub(-0.5, 66, 900, 150, 330, h2=0.5, h3=0.15)],''')
rep('''L("core", "clipped-energy-shot-in-a-tunnel", -7.0, 0, trim_ms=[0, 950], lpf=1800,''', '''L("core", "clipped-energy-shot-in-a-tunnel", -9.0, 0, trim_ms=[0, 950], lpf=1800,''')
rep('''sub(-3.0, 72, 900, 140, 300, h2=0.45)],''', '''sub(-2.0, 72, 900, 140, 300, h2=0.45)],''')
rep('''HUM(-10.0),''', '''HUM(-12.0),''')
rep('''sub(-8.0, 60, 900, 150, 320, h2=0.5)],''', '''sub(-6.0, 60, 900, 150, 320, h2=0.5)],''')
# mirage
rep('''sub(-2.0, 80, 950, 90, 330, h2=0.5, h3=0.2)],''', '''sub(-1.0, 80, 950, 90, 330, h2=0.5, h3=0.2)],''')
rep('''sub(-4.0, 76, 950, 90, 330, h2=0.45, h3=0.15)],''', '''sub(-3.0, 76, 950, 90, 330, h2=0.45, h3=0.15)],''')
rep('''+ [sub(-8.0, 84, 950, 90, 330, h2=0.45, h3=0.15)],''', '''+ [sub(-6.0, 84, 950, 90, 330, h2=0.45, h3=0.15)],''')
rep('''"bus": {"harm_db": -10, "len_ms": 1000}, "post": {"limit_max_db": 8}},''',
    '''"bus": {"harm_db": -10, "len_ms": 1000}, "post": {"limit_max_db": 8, "shape_db": [[0, 0], [350, 0], [1000, -6]]}},''', 3)
# beam_repair
rep('''swell(-7.0, 84, 250, 260, h2=0.6, h3=0.2),''', '''swell(-6.0, 84, 250, 260, h2=0.6, h3=0.2),''')
rep('''swell(-8.0, 110, 240, 250, f1=104, h2=0.4),
                     BLOOM(0.0),''', '''swell(-7.0, 110, 240, 250, f1=104, h2=0.4),
                     BLOOM(0.0),''')
# beam_stun A: 電気の弧を前へ
rep('''L("core", "decommissioned-conduit-arc", -4.0, 238, dur=0.21, lpf=6500),
                     GRAB(0.0),''', '''L("core", "decommissioned-conduit-arc", -1.0, 238, dur=0.21, lpf=6500),
                     GRAB(-3.0),''')
# scan B
rep('''L("core", "clipped-energy-shot-in-a-tunnel", -7.0, 150, trim_ms=[0, 350], lpf=1500,''', '''L("core", "clipped-energy-shot-in-a-tunnel", -9.0, 150, trim_ms=[0, 350], lpf=1500,''')
# fly_up B
rep('''S("top", "whine", -4.0, 0, f0=260, f1=780,''', '''S("top", "whine", -3.0, 0, f0=260, f1=780,''')
io.open(p, "w", encoding="utf-8").write(s)
print("ok")
