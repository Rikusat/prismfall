# -*- coding: utf-8 -*-
"""敵対役の指摘の直し（音の第 3 段）。🔴 当てる土台 = 敵対役の直しの前のコミット（引数 1）。2 度当てない（印 adv_fix があれば止まる）。"""
import json
import subprocess
import sys

ROOT = r"C:\Users\佐藤　陸\prismfall\prismfall"
BASE = sys.argv[1]


def load(part):
    txt = subprocess.run(["git", "-C", ROOT, "show", "%s:data/audio/specs3_parts/%s.json" % (BASE, part)], capture_output=True, check=True).stdout.decode("utf-8")
    return json.loads(txt)


def save(part, d):
    with open(ROOT + r"\data\audio\specs3_parts\%s.json" % part, "w", encoding="utf-8", newline="\n") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
        f.write("\n")


def row(d, name):
    return next(r for r in d["sounds"] if r["name"] == name)


def cand(r):
    return r["cands"][r["pick"]]


def note(c, s):
    assert "adv_fix" not in c, "🔴 2 度当てた"
    c["adv_fix"] = s


def ring_scale(c, fac, dgain):
    n = 0
    for L in c["layers"]:
        if L.get("syn") == "ring" and L.get("ratios") == [1.0] and L.get("role") == "top":
            L["decay_ms"] = round(L["decay_ms"] * fac)
            L["len_ms"] = round(L["decay_ms"] * 3.2)
            L["gain_db"] = L["gain_db"] + dgain
            n += 1
    assert n, "ring"


rh = load("result_hud")
# 1-1 勝ち・引き分け・秒読み = 純音の和音の尾
c = cand(row(rh, "win"))
ring_scale(c, 0.4, -2)
for L in c["layers"]:
    if L.get("src") == "blacksmith-anvil-strike" and L.get("off_ms"):
        L.pop("decay_ms", None)
        L["gain_db"] += 3
    if L.get("syn") == "noise" and L.get("band") == [1800, 5000]:
        L["gain_db"], L["decay_ms"], L["len_ms"] = -16, 650, 1100
c["layers"].append({"role": "body", "src": "blacksmith-anvil-strike", "pitch_st": -12, "lpf": 900, "gain_db": 0})
note(c, "敵対役 1-1: 尾が純音の和音（後ろ半分の pure 0.40）= 鐘の部分音の減衰 ×0.4・−2 dB / 2・3 打目の金床の録音を切らずに鳴らす（+3 dB）/ 金属の粒の息 −24 → −16 dB・650 ms / 金床の録音を 1 オクターブ下げた胴（900 Hz より下）")
c = cand(row(rh, "draw"))
ring_scale(c, 0.6, -1)
note(c, "敵対役 1-1: 尾が純音の和音 = 鐘の部分音の減衰 ×0.6・−1 dB")
c = cand(row(rh, "countdown"))
ring_scale(c, 0.5, -1)
c["layers"].append({"role": "top", "syn": "noise", "band": [1800, 5000], "attack_ms": 20, "decay_ms": 185, "len_ms": 370, "off_ms": 0, "gain_db": -20})
for L in c["layers"]:
    if L.get("src") == "closing-an-iron-stove-damper":
        L["decay_ms"] = 220
row(rh, "countdown")["target_lufs"] = -21.4
note(c, "敵対役 1-1: 尾が純音の和音（後ろ半分の pure 0.39）= 鐘の部分音の減衰 ×0.5・−1 dB + 金属の粒の息（1.8〜5 kHz・−20 dB）+ 鉄の蓋の胴を 60 → 220 ms（尾を録音で持つ・大きさの目標 −21 に届く = 部分音を縮めただけでは −22.4 LUFS・真の最大の削り −6 dB で届かなかった）・目標 −21 → −21.4 LUFS（真の最大の線 −3.0 dBTP の際 = 削りの上限で 0.1〜0.2 dB 足りない）")
save("result_hud", rh)

cap = load("capnote")
# 3-2 取られたの専用の印（掛け金の 2 打）+ C 9（取った より重い = R8 の余り）
c = cand(row(cap, "cap_lost"))
latch = next(L for L in c["layers"] if L.get("src") == "trunk-latch-final-close")
c2 = dict(latch)
c2["off_ms"] = 120
c2["gain_db"] = -4
c["layers"].append(c2)
for L in c["layers"]:
    if L.get("syn") == "sub" and L.get("f0") == 56:
        L["gain_db"] = -15
    if L.get("syn") == "sub" and L.get("f0") == 210:
        L["gain_db"] = -6
note(c, "敵対役 3-2: 取られたに専用の印が無い = 掛け金の 2 打目（120 ms 後・−4 dB = カチャッ・カチャッの拍は知らせに無い）/ 第 2 ラウンドの C 9（取った ↔ 取られた の low の余り 0.93 dB）= 56 Hz −19 → −15・210 Hz −9 → −6 dB")
save("capnote", cap)

st = load("state")
# 1-3・3-5 切が芯の音と同じ形（長さの比 1.00・r_env 0.996 / 0.997）
c = cand(row(st, "barrier_off"))
c["bus"]["len_ms"] = 290
for L in c["layers"]:
    if L.get("src") == "car-door-latch-half-catches-and-releases":
        L["trim_ms"] = [200, 420]
    if L.get("src") == "ceramic-shield-frame-loses-power":
        L["dur"] = 0.28
row(st, "barrier_off")["len_ms"] = 287
note(c, "敵対役 1-3: バリア 切 ↔ 飛ぶ（入）= r_env 0.997・長さの比 1.00 = 377 → 290 ms（長さの比 1.32・r_env 0.807）")
# 1-7 降りる = 第 2 ラウンドで見つけた設定
c = cand(row(st, "fly_down"))
c["bus"]["high_shelf"] = [2500, -3.0]
note(c, "敵対役 1-7（第 2 ラウンドの C 11）: 降りるの重心 = 飛ぶ（入）の 0.92 倍 = 2.5 kHz より上の棚 −3 dB（0.71 倍・小スピーカー −2.51 → −2.83 dB）。🔴 4〜10 kHz の息を下げる手（0.77 倍）はリペアビームと近すぎた（r_spec 0.957・r_env 0.928）")
# 2-5 ブースト = 噴きを主に・低い胴を短く
c = cand(row(st, "boost"))
for L in c["layers"]:
    if L.get("syn") == "sub":
        L["gain_db"], L["len_ms"] = -18, 140
    if L.get("src") == "rocket-launch-whoosh":
        L["gain_db"] = 2
note(c, "敵対役 2-5: 2 回/秒で重い一打 = 56 Hz の胴 −13 → −18 dB・260 → 140 ms・噴きの録音 0 → +2 dB。2 回/秒の谷 81.8 dB・並べた − 1 発 −1.1 LU（測った）")
# 3-5 麻痺 ↔ マジックディメンション（長さの比 1.04）= 長くする（5 回目の痙攣）
c = cand(row(st, "stunned"))
c["layers"] = [L for L in c["layers"] if float(L.get("off_ms", 0)) < 300]
for L in c["layers"]:
    if L.get("src") == "decommissioned-conduit-arc":
        L["trim_ms"] = [0, 320]
    if L.get("syn") == "pulse":
        L["len_ms"] = 290
c["bus"]["len_ms"] = 330
row(st, "stunned")["len_ms"] = 325
note(c, "敵対役 3-5: 麻痺 ↔ マジックディメンション = r_spec 0.942・r_env 0.945・長さの比 1.04 = 痙攣 4 回 → 3 回・434 → 330 ms（長さの比 1.28・r_env 0.820）。🔴 長くする手（540 ms）は v1 C10 のお手本の 2.0 倍を越えた / 胴を 125 Hz より上へ上げる手は r_spec が下がらなかった（0.942 → 0.950）")
save("state", st)

br = load("bridge")
# 1-7 分身が割れる = ガラスの帯に戻す
c = cand(row(br, "decoy_pop"))
for L in c["layers"]:
    if L.get("syn") == "sub":
        L["gain_db"] = -13
    if L.get("syn") == "crackle":
        L["gain_db"] = -5
c["layers"].append({"role": "top", "src": "arcade-glass-cluster-scattering", "hpf": 1500, "lpf": 8000, "decay_ms": 120, "fade_out_ms": 60, "gain_db": -8})
c["bus"]["len_ms"] = 320
c["bus"]["gate_tail_ms"] = 106
row(br, "decoy_pop")["len_ms"] = 315
note(c, "敵対役 1-7: 分身が割れる ↔ ディフェンダーの主射撃（r_spec 0.925・r_env 0.917）・いちばん軽い役の分身が重砲の形 = 低い胴 −7 → −13 dB・散る粒 −9 → −5 dB・ガラスの群れが散る録音（1.5 kHz より上・−8 dB）・370 → 320 ms（アサルトの放電の尾と長さの比 1.31 = 同じ長さだとガラスの尾が近すぎた）")
# 2-3・1-5 軋み = 版 3 つ + 擦れの周期
r = row(br, "bridge_creak")
r["variants"] = 3
c = cand(r)
for L in c["layers"]:
    if L.get("src") in ("folding-ladder-hinge-stop", "armored-drive-sprocket-under-strain"):
        L["var_st"] = 1.5
c["layers"].append({"role": "top", "syn": "creak", "rate": 26, "rate1": 16, "jitter": 0.3, "res": [[380, 9], [1100, 12], [2400, 14]], "noise": 0.3, "band": [600, 3000],
                    "len_ms": 540, "attack_ms": 15, "release_ms": 200, "gain_db": -9})
for L in c["layers"]:
    if L.get("src") == "armored-drive-sprocket-under-strain":
        L["trim_ms"] = [20, 400]
    if L.get("src") == "deep-quarry-explosion-rock-slap":
        L["gain_db"] = -18
c["bus"]["len_ms"] = 580
r["len_ms"] = 560
note(c, "敵対役 2-3・1-5: 20 秒で約 100 回 同じ波・擦れの周期が無い = 版 3 つ（録音の高さ ±1.5 半音）+ 止まって滑る擦れ（26 → 16 回/秒・380・1100・2400 Hz の共鳴・540 ms）・駆動輪の軋みを 400 ms まで・石の打ち −14 → −18 dB = 415 → 580 ms（ディフェンダーの主射撃・ラッシュと長さの比 1.38・1.47 = 同じ長さだと一打の形が近すぎた）")
save("bridge", br)

core = load("core3")
# 1-4 レイ着弾の下がる線（W9 の向き = 着弾は下がらない）
c = cand(row(core, "ray_land"))
n = 0
for L in c["layers"]:
    if L.get("syn") == "sub" and L.get("f1") is not None and L.get("f1") != L.get("f0"):
        L["f1"] = L["f0"]
        n += 1
assert n == 2
note(c, "敵対役 1-4: 1 kHz より下の右下がりの線（60 → 50 Hz・205 → 176 Hz の胴の下がり）= 下がりを外す（W9 の向き = 着弾は下がらない）")
save("core3", core)

amb = load("amb")
# 2-4 結晶の鳴り = 版 3 つ（部分音を変える）
r = row(amb, "amb_crystal")
r["variants"] = 3
c = cand(r)
for L in c["layers"]:
    if L.get("syn") == "ring":
        L["var_f"] = 0.06
    if L.get("src") == "glass-jar-lid-spun-home":
        L["var_st"] = 1.5
note(c, "敵対役 2-4: 1 つの波が 8 分で 30〜68 回 = 版 3 つ（結晶の鳴りの高さ ±6%・減衰 ±15%・録音の高さ ±1.5 半音）")
# 1-6 雲海の風 = 空と割り切れない長さ
r = row(amb, "amb_wind")
r["loop_sec"] = 37
note(cand(r), "敵対役 1-6: 4 つの空と風が同じ 30.00 秒 = 重ねた床が 30 秒ごとに同じに戻る = 風を 37 秒に（30 と割り切れない）")
save("amb", amb)
print("ok")
