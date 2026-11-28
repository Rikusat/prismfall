# -*- coding: utf-8 -*-
import json, os, sys, io, copy
ROOT = r"C:\Users\佐藤　陸\prismfall\prismfall"
OUT = os.path.join(ROOT, "data", "audio", "specs2_parts", "hits.json")
_o = sys.stdout; sys.stdout = io.StringIO()
import d9, d13, s3, s6, s4, k1, k11, k13, q1, q3, q4, z1, z5
import u12
import hd3, ht3, kd3
sys.stdout = _o

def S(base, cands, pick, why="", opn=""):
    s = copy.deepcopy(base); s["cands"] = cands; s["pick"] = pick; s["pick_why"] = why; s["open"] = opn
    return s

def intent(c, t):
    d = {"intent": t}; d.update(c); return d

def build(notes=None):
    N = notes or {}
    dealt = S(d9.S, {
        "A": intent(hd3.mk(**{"hf": [190, 228, 266], "ho": [1.5, 1.5, 1.5], "hg": -4.2, "sg": -1.2, "sf": 66, "so": 0.04, "md": 80, "mlen": 56, "mfade": 28, "kg": -1.5, "cg": -9.0, "cd": 8, "ag": -1, "ahpf": 2000, "ad": 90, "tg": -0.5, "thpf": 800, "td": 130, "tsrc": hd3.LATCH, "rg": -9.5, "rf": 2300, "rd": 95, "wet": -9, "t60": 400, "L": 198, "harm": -20.0, "drive": 0.6, "order": 1, "khpf": 350, "rhpf": 2200}), "（第 3 版 = 批評の第 1 ラウンドの直し）砲の録音（頭の一打 + 短く切った低域）を芯に + 機体の胴の低い鳴り 3 本（190・228・266 Hz）と 66 Hz の腹を 56 ms で落とす（連射の間 125 ms の内）+ 機体の金属の上の層（金床の録音 2 kHz より上・装甲の留め金の録音・2.3 kHz の非整数比の鳴り）+ 高域だけの短い部屋の尾 = 低い打撃と金属のきらめきの両方"),
        "B": intent(d13.B3(pt=83, ct=23, rg=-5, rd=100, at=27), "金属の録音が芯（金床 + 装甲の留め金）+ 落とした装甲板と車の扉の録音の胴 = 鉄を叩く硬い音が前・低音は録音だけ"),
        "C": intent(d9.mkC(eg=-2, tg=-6, kg=-10, wet=-14, harm=-3, bd=30), "エネルギーの盾に当たる録音が芯 + 爆圧の録音の低域 + 光の着弾の録音と弾ける粒 = 光の弾が装甲で弾ける"),
    }, "A", N.get("hit_dealt", ""), N.get("hit_dealt_open", ""))
    dealt.update({"label": "当てた", "pri": 2, "len_ms": 198, "rate_hz": 8, "jitter": {"pitch_pct": 4, "vol_db": 1.0}, "variants": 3})
    surf = S(s3.S, {
        "A": intent(s3.sA3(ng=-7, bg=-4, rp=-9, gg=-6, kg=-11, rd=55, wet=-12, bd=28, sg=-9, rg=1), "石の録音（岩の山に当たる・9 半音下げ）を芯に + 爆圧の録音の低域 + 石の粉の雑音 + ガラスの欠片の録音と粒 = 石を割る鈍い衝撃 → 欠片が散る"),
        "B": intent(s6.sB2(cg=-10, wet=-10), "結晶の録音（瓶が割れる）を芯に + 岩の録音を 14 半音下げた胴 + 結晶の鳴り（自作・非整数比）= 結晶が割れる澄んだ音が前"),
        "C": intent(s4.sC(), "散る爆圧の録音が芯 + 自作の低い胴と石の粉 + 瓦の割れる録音 = 着弾の爆ぜが前・欠片は瓦"),
    }, "A", N.get("hit_surface", ""), N.get("hit_surface_open", ""))
    surf.update({"len_ms": 234})
    taken = S(k1.S, {
        "A": intent(ht3.mk(**{"sg": 0, "sf": 58, "so": 2.72, "hf": [190, 228, 266], "ho": [3.51, 3.51, 3.51], "hg": -6.2, "md": 55, "mlen": 64, "mfade": 28, "dg": -5.7, "dp": 8, "dd": 22, "dlpf": 900, "pg": -7.5, "pp": 5, "cg": -14.3, "kg": -7.5, "khpf": 600, "xg": 1, "xhpf": 900, "xd": 60, "lg": -5.5, "lhpf": 2000, "ld": 110, "wet": -8.5, "t60": 320, "rhpf": 350, "L": 236, "harm": -11.5, "drive": 1.5, "order": 2, "vst": 1.0}), "（第 3 版 = 批評の第 1 ラウンドの直し）短く（230 ms）= 銃の録音（頭の一打）を芯に + 58 Hz の腹と自機の胴の鳴り 3 本を 64 ms で落とす + 録音の胴（車の扉を中から閉める音 8 半音上げ・落とした装甲板）+ 装甲の割れと留め金の録音（2 kHz より上 5% 以上）+ 広い帯の短い部屋の尾（細い鳴りの線はやめた）"),
        "B": intent(k11.tB(sg=-10, cg=-5, harm=-3, dp=8, xg=-5, drive=2.0, ag=-6), "機体の中で聞く打撃 = 車の扉を中から閉める録音（8 半音上げ）を芯に + 砲の録音の低域 + 装甲板 = 胴の中にこもる一打"),
        "C": intent(k13.tC3(et=12, bg=-4, sg=-9, eg=0, kg=-2, harm=-4), "エネルギーの盾に当たる録音が芯 + 衝撃波の録音の低域 + 電気の弾け + 盾が落ちる録音 = 盾ごしに来る衝撃"),
    }, "A", N.get("hit_taken", ""), N.get("hit_taken_open", ""))
    taken.update({"len_ms": 236, "target_lufs": -16.25})
    kill = S(q1.S, {
        "A": intent(q3.qA3(lg=-1.5, ub=-4.5, wg=0, r1=-3, r2=-5, drive=0.8, rd=190), "第 1 段のガラスの封の録音を芯に残し + 窓ガラスの割れの録音 + 低い割れ（118・176・236 Hz の 3 本 + 62 Hz + 氷の割れの録音の低域）+ 結晶の鳴り（自作・非整数比）= 澄んだ結晶が砕ける + 腹に来る低い割れ"),
        "B": intent(q4.qB(harm=-4, cg=-1), "機体が砕ける = 装甲の割れと留め金の録音が芯 + 砲の録音の低域 + ガラスの壁が崩れる録音の欠片"),
        "C": intent(q4.qC(harm=-2, sg=-9), "氷の割れの録音（低い割れの山）が芯 + 瓶の割れの録音 + 結晶の鳴りと粒 = 割れそのものが低い"),
    }, "A", N.get("kill", ""), N.get("kill_open", ""))
    kill["target_lufs"] = -19.8
    killed = S(z1.S, {
        "A": intent(kd3.mk(**{"kg": 3.5, "kf": [200, 280], "klen": 24, "kfade": 12, "jg": 4.0, "xg": -1.5, "ng": -4.5, "t0": 105, "ig": -11.5, "lf": [196, 276], "lg": -4.5, "md": 60, "mlen": 76, "mfade": 36, "la": 6.0, "sg": 2, "sd": 50, "wg": -21.0, "gg": -3.5, "wet": -12.0, "t60": 400, "L": 615, "harm": -3.5, "drive": 2.4}), "（第 3 版 = 批評の第 1 ラウンドの直し）とどめの割れを 0 ms の頭に置き全体の最大に = 瓶の割れ + 装甲の割れ + 砲の録音の頭 + 200・280 Hz の短い打撃（24 ms）→ 沈む（20〜100 ms）→ 105 ms から低い割れ（氷の割れの録音 + 196・276 Hz + 58→47.5 Hz の腹・頭より 1.3 dB 低い）→ 沈む"),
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
