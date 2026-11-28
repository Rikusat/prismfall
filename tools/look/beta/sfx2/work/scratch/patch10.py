import io, os
SPD = r"C:\Users\佐藤　陸\AppData\Local\Temp\claude\dc90ace8c32ba409\ad2869fa-7737-4e8e-95cf-745a2cbd6296\scratchpad"
p = os.path.join(SPD, "gen_energy.py")
s = io.open(p, encoding="utf-8").read()


def rep(a, b, cnt=1):
    global s
    assert s.count(a) == cnt, (s.count(a), a)
    s = s.replace(a, b)


# 奥の手 2 つ（場・ミラージュ）: 全体に軽い飽和 = 山を丸める（真の最大の削りを 0 に = 段が目標ちょうどに乗る）
rep('''"room": room(320, -14, 12), "bus": {"harm_db": -10, "len_ms": 950},''', '''"room": room(320, -14, 12), "bus": {"harm_db": -10, "drive": 0.4, "len_ms": 950},''', 2)
rep('''"room": room(340, -14, 12), "bus": {"harm_db": -10, "len_ms": 950},''', '''"room": room(340, -14, 12), "bus": {"harm_db": -10, "drive": 0.4, "len_ms": 950},''')
rep('''"room": room(360, -14, 12), "bus": {"harm_db": -10, "len_ms": 1000},''', '''"room": room(360, -14, 12), "bus": {"harm_db": -10, "drive": 0.4, "len_ms": 1000},''', 3)
# 低い胴を 1 dB 足す（飽和で形の low_db が 0.3〜0.5 dB 下がる分）
rep('''sub(-0.5, 66, 900, 150, 330, h2=0.5, h3=0.15)],''', '''sub(0.5, 66, 900, 150, 330, h2=0.5, h3=0.15)],''')
rep('''sub(-2.0, 72, 900, 140, 300, h2=0.45)],''', '''sub(-1.0, 72, 900, 140, 300, h2=0.45)],''')
rep('''sub(-6.0, 60, 900, 150, 320, h2=0.5)],''', '''sub(-5.0, 60, 900, 150, 320, h2=0.5)],''')
rep('''+ [sub(-6.0, 84, 950, 90, 330, h2=0.45, h3=0.15)],''', '''+ [sub(-5.0, 84, 950, 90, 330, h2=0.45, h3=0.15)],''')
io.open(p, "w", encoding="utf-8").write(s)
print("ok")
