import io, json, os
SPD = r"C:\Users\佐藤　陸\AppData\Local\Temp\claude\dc90ace8c32ba409\ad2869fa-7737-4e8e-95cf-745a2cbd6296\scratchpad"
p = os.path.join(SPD, "gen_energy.py")
s = io.open(p, encoding="utf-8").read()


def rep(a, b, cnt=1):
    global s
    assert s.count(a) == cnt, (s.count(a), a)
    s = s.replace(a, b)


rep('''swell(-6.0, 84, 250, 260, h2=0.6, h3=0.2),''', '''swell(-5.0, 84, 250, 260, h2=0.6, h3=0.2),''')
rep('''swell(-8.0, 96, 65, 150, off=175, h2=0.4)],''', '''swell(-5.0, 96, 65, 150, off=175, h2=0.4)],''')
rep('''S("top", "whine", -6.0, 0, f0=330, f1=660, len_ms=300, curve=0.8, amp="flat", fade_in_ms=30, fade_out_ms=120),
                     sub(-4.0, 94, 300, 35, 150, f1=110, glide=120, h2=0.4)],''', '''S("top", "whine", -6.0, 0, f0=330, f1=660, len_ms=300, curve=0.8, amp="flat", fade_in_ms=30, fade_out_ms=120),
                     sub(-2.0, 94, 300, 35, 150, f1=110, glide=120, h2=0.4)],''')
io.open(p, "w", encoding="utf-8").write(s)
N = {"beam_repair": {"pick": "A"}, "beam_stun": {"pick": "B"}, "scan": {"pick": "A"}, "drone": {"pick": "A"},
     "scope_in": {"pick": "C"}, "barrier_on": {"pick": "B"}, "road": {"pick": "A"}, "fly_up": {"pick": "A"}, "cloak_on": {"pick": "A"},
     "ray_warn": {"pick": "A"}, "recovery_field": {"pick": "B"}, "mirage": {"pick": "C"}}
json.dump(N, open(os.path.join(SPD, "notes.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("ok")
