import io
p = r"C:\Users\佐藤　陸\AppData\Local\Temp\claude\dc90ace8c32ba409\ad2869fa-7737-4e8e-95cf-745a2cbd6296\scratchpad\gen_energy.py"
s = io.open(p, encoding="utf-8").read()


def rep(a, b, cnt=1):
    global s
    assert s.count(a) == cnt, (s.count(a), a)
    s = s.replace(a, b)


# road: 第 1 段の時の形（頭から聞こえる溜め → 250 ms の山 → 短い尾）へ = 前を持ち上げ、山の後ろを短く
rep('''SPOOL_R = lambda g: L("top", "power-core-spool-up", g, 30, dur=0.19, macros={"pitchShift": 2}, fade_in_ms=160, fade_out_ms=12)''',
    '''SPOOL_R = lambda g: L("top", "power-core-spool-up", g, 30, dur=0.19, macros={"pitchShift": 2}, fade_in_ms=45, fade_out_ms=12)''')
rep('''"layers": [PING_R(-10.0), SPOOL_R(-9.0),
                     L("core", "portal-unfold", 0.0, 215, trim_ms=[860, 1060], fade_in_ms=30, fade_out_ms=110),
                     STRETCH(-6.0),
                     S("top", "ring", -13.0, 225, f=2640, ratios=[1.0, 1.5, 2.02], decay_ms=110, len_ms=180),
                     swell(-8.0, 96, 220, 150, off=30, h2=0.4)],''', '''"layers": [PING_R(-5.0), SPOOL_R(-3.0),
                     L("core", "portal-unfold", 0.0, 215, trim_ms=[860, 990], fade_in_ms=30, fade_out_ms=85),
                     STRETCH(-6.0),
                     S("top", "ring", -13.0, 225, f=2640, ratios=[1.0, 1.5, 2.02], decay_ms=110, len_ms=180),
                     swell(-7.0, 96, 220, 90, off=30, h2=0.4)],''')
rep('''"layers": [PING_R(-10.0), SPOOL_R(-7.0),
                     L("core", "wind-rising-against-a-sash", -7.0, 40, trim_ms=[200, 560], fade_in_ms=200, fade_out_ms=140, lpf=5000),
                     STRETCH(-3.0),
                     swell(-8.0, 92, 220, 150, off=30, h2=0.4)],''', '''"layers": [PING_R(-5.0), SPOOL_R(-3.0),
                     L("core", "wind-rising-against-a-sash", -6.0, 20, trim_ms=[200, 520], fade_in_ms=120, fade_out_ms=130, lpf=5000),
                     STRETCH(-3.0),
                     swell(-7.0, 92, 220, 90, off=30, h2=0.4)],''')
rep('''"layers": [PING_R(-10.0), SPOOL_R(-5.0),
                     L("core", "energy-shield-collapse", 0.0, 60, trim_ms=[0, 360], lpf=4500, fade_out_ms=120),
                     STRETCH(-12.0),
                     swell(-9.0, 100, 220, 150, off=30, h2=0.4)],''', '''"layers": [PING_R(-5.0), SPOOL_R(-3.0),
                     L("core", "energy-shield-collapse", 0.0, 60, trim_ms=[0, 300], lpf=4500, fade_out_ms=90),
                     STRETCH(-10.0),
                     swell(-7.0, 100, 220, 90, off=30, h2=0.4)],''')
# cloak_on A / B: 溶ける時に高いざらつき（自作の弾け）= 明るく薄い側へ（road の暗く温かい側と分ける）
rep('''DISS(-4.0),
                     swell(-3.0, 112, 60, 110, off=172, f1=104, h2=0.5, h3=0.2)],''', '''DISS(-4.0),
                     S("top", "crackle", -8.0, 228, rate=900, band=[4000, 9500], decay_ms=110, len_ms=170),
                     swell(-3.0, 112, 60, 110, off=172, f1=104, h2=0.5, h3=0.2)],''')
rep('''S("top", "crackle", -18.0, 230, rate=260, band=[2500, 7000], decay_ms=60, len_ms=150)],''',
    '''S("top", "crackle", -8.0, 228, rate=900, band=[4000, 9500], decay_ms=110, len_ms=170)],''')
io.open(p, "w", encoding="utf-8").write(s)
print("ok")
