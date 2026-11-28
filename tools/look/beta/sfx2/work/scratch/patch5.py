import io
p = r"C:\Users\佐藤　陸\AppData\Local\Temp\claude\dc90ace8c32ba409\ad2869fa-7737-4e8e-95cf-745a2cbd6296\scratchpad\gen_energy.py"
s = io.open(p, encoding="utf-8").read()


def rep(a, b, cnt=1):
    global s
    assert s.count(a) == cnt, (s.count(a), a)
    s = s.replace(a, b)


# cloak_on: 第 1 段の時の形（頭の一打 → 静かな吸い上げ → 230 ms で本体）へ戻す = 芯の録音は本体の時刻から
rep('''snd("cloak_on", "透明 入（ジャマー右クリック）", "alt", 3, -23, 8500, 400, {''', '''snd("cloak_on", "透明 入（ジャマー右クリック）", "alt", 3, -23, 10500, 400, {''')
rep('''"layers": [TICK(-1.0),
                     L("top", "silk-title-rise", -12.0, 30, dur=0.2, fade_in_ms=150, fade_out_ms=20),
                     L("core", "energy-shield-collapse", -2.0, 70, lpf=4500),
                     DISS(-6.0),''', '''"layers": [TICK(3.0),
                     L("top", "silk-title-rise", -15.0, 30, dur=0.2, fade_in_ms=150, fade_out_ms=20),
                     L("core", "energy-shield-collapse", -2.0, 196, trim_ms=[150, 400], fade_in_ms=35, fade_out_ms=120, lpf=5000),
                     DISS(-4.0),''')
rep('''"layers": [TICK(-1.0),
                     L("core", "fictional-arc-blade-emergency-power-down", -1.0, 20, pitch_st=7, trim_ms=[0, 560], fade_out_ms=120),
                     DISS(-7.0),''', '''"layers": [TICK(3.0),
                     L("top", "silk-title-rise", -15.0, 30, dur=0.2, fade_in_ms=150, fade_out_ms=20),
                     L("core", "fictional-arc-blade-emergency-power-down", -1.0, 180, pitch_st=7, trim_ms=[280, 620], fade_in_ms=40, fade_out_ms=120),
                     DISS(-5.0),''')
rep('''"layers": [TICK(-1.0),
                     L("core", "habitat-airlock-pressure-equalize", -3.0, 60, trim_ms=[0, 330], lpf=3800, hpf=300, fade_out_ms=120),
                     DISS(-5.0),''', '''"layers": [TICK(3.0),
                     L("core", "habitat-airlock-pressure-equalize", -3.0, 188, trim_ms=[110, 330], lpf=4500, hpf=300, fade_in_ms=35, fade_out_ms=120),
                     DISS(-4.0),''')
io.open(p, "w", encoding="utf-8").write(s)
print("ok")
