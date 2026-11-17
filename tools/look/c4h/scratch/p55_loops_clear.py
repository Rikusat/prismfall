# -*- coding: utf-8 -*-
"""C-4H 段 5（Ric 2026-11-18 の判定 6「当たりを測ってから直す・当たりを変えるなら変える前に名指しして止まる」）:
測った物（build 38 の盤面 B 全段 run1 + 建材の柵の箱）:
  OPERATOR（幅 3.20 m = 半幅 1.60・半対角 2.05）が外環の縁の周回 ring_in を 1 周の 0.27 の間に柵（見えない当たりの箱）へ 14,801 回当たり、
  柵の角（-23.5, 207.5 = 赤の拠点の脇の縁の折れ）で 8 秒止まった。周回の道は縁から 1.5 m = 柵の面から 1.15〜2.0 m（ASSAULT 幅 2.04 の前提）。
  build 29・30 は OPERATOR の役に ASSAULT の形を代わりに使っていた = 当たり 0 回（同じ道）。
直す物 = 周回の道（リグの試しの道）だけ。柵・走れる面・当たりは変えない。
  外環の周回 ring_in 210.5 → 211.5 m・ring_out 219.5 → 218.5 m = 柵の面まで最短 2.15 / 2.19 m（一番幅の広い OPERATOR の半幅 1.60 + 0.3 = 1.9 m 以上・半対角 2.05 も越える）
  + 中州の周回の値を名前にした（当てた後に値を 20.0 → 19.0 m・3.0 → 1.6 m へ = 入口の角の柵まで 1.33 → 2.06 m・tools/look/c4h/c4h5/loop_fence_clear.py で測った）"""
import io

P = r"C:\Users\佐藤　陸\prismfall\prismfall\tools\c2n\designer\design_c2p.py"
s = io.open(P, encoding="utf-8").read()


def sub(old, new):
    global s
    assert s.count(old) == 1, old[:90]
    s = s.replace(old, new)


sub('''    "ent_ang": 233.0, "ent_w": 12.0, "ent_r0": 212.0,
''', '''    "ent_ang": 233.0, "ent_w": 12.0, "ent_r0": 212.0,
    # ---- 🔴 C-4H 段 5: リグの周回の道（試しの道 = 走れる面・柵・当たりは変えない）。外環の縁の周回は柵の面から「一番幅の広い機体の半幅 + 0.3 m」以上
    #      （OPERATOR 幅 3.20 = 半幅 1.60 → 1.9 m）。前 = 縁から 1.5 m（210.5 / 219.5）= 柵の面から 1.15 m = ASSAULT（半幅 1.02）の前提だった
    #      （build 38: OPERATOR が ring_in で柵に 14,801 回当たり、縁の折れの角で止まった = 台帳 C-323）
    "loop_ring_in_r": 211.5, "loop_ring_out_r": 218.5,
    "loop_isl_orbit": 20.0, "loop_isl_lane": 3.0,      # 中州の周回 = 中州の中心からの半径・入口の車線の横のずれ（今は前の値）
''')
sub('''        r = 210.5 - (9.5 * (0.5 + 0.5 * math.cos(math.pi * d / 5.5)) if d < 5.5 else 0.0)
        pin.append(th(r, a))
    out.append({"name": "ring_in", "pts": pin, "kind": "edge"})
    out.append({"name": "ring_out", "pts": [th(219.5, 3.0 * k) for k in range(120)], "kind": "edge"})''',
    '''        r = P["loop_ring_in_r"] - (9.5 * (0.5 + 0.5 * math.cos(math.pi * d / 5.5)) if d < 5.5 else 0.0)
        pin.append(th(r, a))
    out.append({"name": "ring_in", "pts": pin, "kind": "edge"})
    out.append({"name": "ring_out", "pts": [th(P["loop_ring_out_r"], 3.0 * k) for k in range(120)], "kind": "edge"})''')
sub('''    orbit = [loc(-20.0 * math.cos(math.radians(ps)), 20.0 * math.sin(math.radians(ps))) for ps in range(55, 306, 25)]
    ring_in_pt = (i["s"][0] + rt_[0] * 3.0, i["s"][1] + rt_[1] * 3.0)        # 外環の帯の中（r 212 のあたり）で入口の車線へ乗る
    ring_out_pt = (i["s"][0] - rt_[0] * 3.0, i["s"][1] - rt_[1] * 3.0)''',
    '''    orbit = [loc(-P["loop_isl_orbit"] * math.cos(math.radians(ps)), P["loop_isl_orbit"] * math.sin(math.radians(ps))) for ps in range(55, 306, 25)]
    ring_in_pt = (i["s"][0] + rt_[0] * P["loop_isl_lane"], i["s"][1] + rt_[1] * P["loop_isl_lane"])        # 外環の帯の中（r 212 のあたり）で入口の車線へ乗る
    ring_out_pt = (i["s"][0] - rt_[0] * P["loop_isl_lane"], i["s"][1] - rt_[1] * P["loop_isl_lane"])''')
sub('''    pts += [ring_in_pt, loc(-P["isl_R"], 3.0)] + orbit + [loc(-P["isl_R"], -3.0), ring_out_pt]''',
    '''    pts += [ring_in_pt, loc(-P["isl_R"], P["loop_isl_lane"])] + orbit + [loc(-P["isl_R"], -P["loop_isl_lane"]), ring_out_pt]''')
io.open(P, "w", encoding="utf-8", newline="\n").write(s)
print("ok")
