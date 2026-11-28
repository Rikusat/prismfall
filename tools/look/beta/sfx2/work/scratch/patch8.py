import io
p = r"C:\Users\佐藤　陸\AppData\Local\Temp\claude\dc90ace8c32ba409\ad2869fa-7737-4e8e-95cf-745a2cbd6296\scratchpad\gen_energy.py"
s = io.open(p, encoding="utf-8").read()


def rep(a, b, cnt=1):
    global s
    assert s.count(a) == cnt, (s.count(a), a)
    s = s.replace(a, b)


# road = 暗く温かい側（高域の切り 6.5 kHz）/ cloak_on = 明るく薄い側（10.5 kHz）
rep('''snd("road", "マジックディメンション（サポート右クリック）", "alt", 3, -23, 9000, 420, {''',
    '''snd("road", "マジックディメンション（サポート右クリック）", "alt", 3, -23, 6500, 420, {''')
rep('''L("core", "wind-rising-against-a-sash", -6.0, 50, trim_ms=[230, 550], fade_in_ms=190, fade_out_ms=110, lpf=5000),''',
    '''L("core", "wind-rising-against-a-sash", -6.0, 50, trim_ms=[230, 550], fade_in_ms=190, fade_out_ms=110, lpf=2200),''')
rep('''L("core", "fictional-arc-blade-emergency-power-down", -1.0, 180, pitch_st=7, trim_ms=[280, 620], fade_in_ms=40, fade_out_ms=120),''',
    '''L("core", "fictional-arc-blade-emergency-power-down", -1.0, 180, pitch_st=7, trim_ms=[280, 620], hpf=500, fade_in_ms=40, fade_out_ms=120),''')
rep('''swell(-6.0, 108, 60, 110, off=172, h2=0.5, h3=0.2),''', '''swell(-4.0, 108, 60, 110, off=172, h2=0.5, h3=0.2),''')
# mirage
rep('''"layers": [L("core", "energy-shield-overload-collapse", 0.0, 0, trim_ms=[130, 1130], fade_in_ms=30, fade_out_ms=250),
                     DISCH_M(-2.0), FLUT(-12.0),
                     sub(-3.0, 76, 950, 90, 330, h2=0.45, h3=0.15)],''', '''"layers": [L("core", "energy-shield-overload-collapse", -3.0, 0, trim_ms=[130, 1130], fade_in_ms=30, fade_out_ms=250),
                     DISCH_M(-2.0), FLUT(-8.0),
                     sub(-4.0, 76, 950, 90, 330, h2=0.45, h3=0.15)],''')
rep('''sub(-1.0, 80, 950, 90, 330, h2=0.5, h3=0.2)],''', '''sub(-2.0, 80, 950, 90, 330, h2=0.5, h3=0.2)],''')
io.open(p, "w", encoding="utf-8").write(s)
print("ok")
