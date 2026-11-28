# -*- coding: utf-8 -*-
import json, os, sys, io, copy
ROOT = r"C:\Users\佐藤　陸\prismfall\prismfall"
OUT = os.path.join(ROOT, "data", "audio", "specs2_parts", "hits.json")
_o = sys.stdout; sys.stdout = io.StringIO()
import d9, d13, s3, s6, s4, k1, k11, k13, q1, q3, q4, z1, z5
import u12
sys.stdout = _o

def S(base, cands, pick, why="", opn=""):
    s = copy.deepcopy(base); s["cands"] = cands; s["pick"] = pick; s["pick_why"] = why; s["open"] = opn
    return s

def intent(c, t):
    d = {"intent": t}; d.update(c); return d

def build(notes=None):
    N = notes or {}
    dealt = S(d9.S, {
        "A": intent(d9.mkA(kg=-2, hd=46, rg=-10, wet=-16, tg=-5), "砲の録音（頭の一打 + 短く切った低域）を芯に + 機体の胴の低い鳴り 3 本（190・228・266 Hz）+ 金床の録音と板の鳴り = 重い弾が装甲を叩いて胴が鳴る"),
        "B": intent(d13.B3(pt=83, ct=23, rg=-5, rd=100, at=27), "金属の録音が芯（金床 + 装甲の留め金）+ 落とした装甲板と車の扉の録音の胴 = 鉄を叩く硬い音が前・低音は録音だけ"),
        "C": intent(d9.mkC(eg=-2, tg=-6, kg=-10, wet=-14, harm=-3, bd=30), "エネルギーの盾に当たる録音が芯 + 爆圧の録音の低域 + 光の着弾の録音と弾ける粒 = 光の弾が装甲で弾ける"),
    }, "A", N.get("hit_dealt", ""), N.get("hit_dealt_open", ""))
    dealt.update({"label": "当てた", "pri": 2, "len_ms": 238, "rate_hz": 8, "jitter": {"pitch_pct": 4, "vol_db": 1.0}, "variants": 3})
    surf = S(s3.S, {
        "A": intent(s3.sA3(ng=-7, bg=-4, rp=-9, gg=-6, kg=-11, rd=55, wet=-12, bd=28, sg=-9, rg=1), "石の録音（岩の山に当たる・9 半音下げ）を芯に + 爆圧の録音の低域 + 石の粉の雑音 + ガラスの欠片の録音と粒 = 石を割る鈍い衝撃 → 欠片が散る"),
        "B": intent(s6.sB2(cg=-10, wet=-10), "結晶の録音（瓶が割れる）を芯に + 岩の録音を 14 半音下げた胴 + 結晶の鳴り（自作・非整数比）= 結晶が割れる澄んだ音が前"),
        "C": intent(s4.sC(), "散る爆圧の録音が芯 + 自作の低い胴と石の粉 + 瓦の割れる録音 = 着弾の爆ぜが前・欠片は瓦"),
    }, "A", N.get("hit_surface", ""), N.get("hit_surface_open", ""))
    surf.update({"len_ms": 234})
    taken = S(k1.S, {
        "A": intent(u12.mk12(order=0, ho=(2.5, 3.41), hf=(192, 268), rg=-3.5, wet=-17.5, xg=-5.3, xd=150, tg=-12.0, drive=1.0, hg=-3.3, sg=-1.3, md=200, mlen=82, mfade=36, harm=-14.5, h2=0.06, clpf=450, cg=-10.7, kg=-11.0), "（第 2 版 = W7 のために頭を低く）銃の録音（頭の一打 + 短く切った低域）を芯に + 自機の胴の低い鳴り 2 本（192・268 Hz）と 58 Hz の腹を「50 ms 平らに保ってから落とす」形に（山を 10 ms に集めない）+ 装甲の割れの録音と胴の鳴りの尾 = 胴を叩かれて機体が鳴る・頭の 10 ms は前より 1.9 dB 低い"),
        "B": intent(k11.tB(sg=-10, cg=-5, harm=-3, dp=8, xg=-5, drive=2.0, ag=-6), "機体の中で聞く打撃 = 車の扉を中から閉める録音（8 半音上げ）を芯に + 砲の録音の低域 + 装甲板 = 胴の中にこもる一打"),
        "C": intent(k13.tC3(et=12, bg=-4, sg=-9, eg=0, kg=-2, harm=-4), "エネルギーの盾に当たる録音が芯 + 衝撃波の録音の低域 + 電気の弾け + 盾が落ちる録音 = 盾ごしに来る衝撃"),
    }, "A", N.get("hit_taken", ""), N.get("hit_taken_open", ""))
    taken.update({"len_ms": 293, "target_lufs": -16.5})
    kill = S(q1.S, {
        "A": intent(q3.qA3(lg=-1.5, ub=-4.5, wg=0, r1=-3, r2=-5, drive=0.8, rd=190), "第 1 段のガラスの封の録音を芯に残し + 窓ガラスの割れの録音 + 低い割れ（118・176・236 Hz の 3 本 + 62 Hz + 氷の割れの録音の低域）+ 結晶の鳴り（自作・非整数比）= 澄んだ結晶が砕ける + 腹に来る低い割れ"),
        "B": intent(q4.qB(harm=-4, cg=-1), "機体が砕ける = 装甲の割れと留め金の録音が芯 + 砲の録音の低域 + ガラスの壁が崩れる録音の欠片"),
        "C": intent(q4.qC(harm=-2, sg=-9), "氷の割れの録音（低い割れの山）が芯 + 瓶の割れの録音 + 結晶の鳴りと粒 = 割れそのものが低い"),
    }, "A", N.get("kill", ""), N.get("kill_open", ""))
    killed = S(z1.S, {
        "A": intent(z5.zAf(), "第 1 段の形のまま重く = 瓶の割れ + 装甲の割れ（とどめ・頭）→ 110 ms から氷の割れの録音 + 胴の低い鳴り 3 本 + 58→47.5 Hz の腹（低い割れの山）→ 低い唸りの録音が沈む"),
        "B": intent(z5.zB(xg=-1, cg=-8, bg=2), "機体が壊れる = 装甲の割れ（頭）→ 砲の録音の低い打撃 + 車の衝突の金属とガラス → 盾の過負荷の落ちの録音（沈む）"),
        "C": intent(z5.zC(sg=-9, harm=0, ng=-7), "爆圧が芯 = 瓶の割れ（頭）→ ガラスごしの爆発の録音の低い山 → 自作の低い雑音が沈む（音の高さを持たない沈み）"),
    }, "A", N.get("killed", ""), N.get("killed_open", ""))
    return {"sounds": [dealt, surf, taken, kill, killed]}

if __name__ == "__main__":
    notes = json.load(open("notes.json", encoding="utf-8")) if os.path.isfile("notes.json") else {}
    D = build(notes)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(D, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("wrote", OUT, [(s["name"], s["pick"], sorted(s["cands"])) for s in D["sounds"]])
