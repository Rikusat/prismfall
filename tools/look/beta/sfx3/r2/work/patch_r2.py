# -*- coding: utf-8 -*-
"""批評 第 2 ラウンドの上位 5 件の直し。🔴 当てる土台 = 第 2 ラウンドの直しの前のコミット（引数 1・既定 HEAD）。HEAD に直しが入った後は、その前のコミットを渡す（2 度当てない）。"""
import json
import subprocess
import sys

ROOT = r"C:\Users\佐藤　陸\prismfall\prismfall"
BASE = sys.argv[1] if len(sys.argv) > 1 else "HEAD"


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
    assert "r2_fix" not in c, "🔴 2 度当てた（土台のコミットが違う）"
    c["r2_fix"] = s


def gain(c, src, g, field="gain_db"):
    n = 0
    for L in c["layers"]:
        if L.get("src") == src:
            L[field] = g
            n += 1
    assert n, src


# 1 当てられた（役 B 1）
core = load("core3")
c = cand(row(core, "hit_taken"))
n = 0
for L in c["layers"]:
    if L.get("syn") == "sub" and L.get("f0") in (190, 228, 266):
        L["gain_db"] = -3.5
        n += 1
assert n == 3
note(c, "第 3 段 批評 第 2 ラウンド（役 B 1）: H12 小スピーカーの余り 0.11 dB（−2.39）= 胴の鳴り 3 本（190・228・266 Hz）−5 → −3.5 dB。🔴 H12 小と W1 low が 1:1 で逆を向く角（探した 96 通り）= いちばん小さい余りの最大 0.11 → 0.18 dB（小 −2.32・low −12.82）")
save("core3", core)

br = load("bridge")
# 2 残りの音の小スピーカー（役 B 12）: 倒れ切る
c = cand(row(br, "bridge_land"))
gain(c, "close-concussion-wave", 1.0)
gain(c, "masonry-dust-blast", -2.0)
c["bus"]["high_shelf"] = [400, 0.7]
note(c, "第 3 段 批評 第 2 ラウンド（役 B 12・役 A 4・役 A 10）: 小スピーカー −2.83 dB・2 kHz より上 1.99% = 圧の一打 −1 → +1 dB・石の粉 0 → −2 dB・400 Hz より上の棚 +0.7 dB。🔴 R3 low の余り（0.24 dB）は R5 の t20 ≥ 500 と両立して広げられない角（探した 72 通り = 頭を上げると t20 が 410 ms へ）= 余りは保つ")
# 3 軋みが重すぎて鈍い（役 A 7）
c = cand(row(br, "bridge_creak"))
gain(c, "deep-quarry-explosion-rock-slap", -14.0)
gain(c, "armored-drive-sprocket-under-strain", 250, "hpf")
gain(c, "armored-drive-sprocket-under-strain", 0.0)
n = 0
for L in c["layers"]:
    if L.get("syn") == "noise" and L.get("band") == [40, 200]:
        L["gain_db"] = -24.0
        n += 1
assert n == 1
note(c, "第 3 段 批評 第 2 ラウンド（役 A 7）: 軋みが倒れ切るより重い（形 low −11.6 > −12.8）・鉄の擦れが薄い（2 kHz より上 1.56%）= 石の打ち −7 → −14 dB・40〜200 Hz の雑音 −18 → −24 dB・駆動輪の軋み（鉄）0 dB・高域通過 80 → 250 Hz")
# 4 橋の知らせの上の層（役 A 6）
c = cand(row(br, "bridge"))
gain(c, "masonry-dust-blast", -5.0)
note(c, "第 3 段 批評 第 2 ラウンド（役 A 6・役 B 12）: 鉄と粉の上の層が薄い（2 kHz より上 0.96%）・小スピーカー −2.84 dB = 石の粉 −10 → −5 dB")
save("bridge", br)

rh = load("result_hud")
c = cand(row(rh, "match_end"))
c["bus"]["high_shelf"] = [400, 5.5]
note(c, "第 3 段 批評 第 2 ラウンド（役 B 12）: 小スピーカー −2.81 dB = 400 Hz より上の棚 +3.5 → +5.5 dB（重心 324 → 400 Hz = 負けとさらに離れる）")
# 5 負けの上の層（役 A 8）
c = cand(row(rh, "lose"))
c["layers"].append({"role": "top", "syn": "ring", "f": 2350.0, "ratios": [1.0, 1.37, 1.83], "decay_ms": 300, "len_ms": 900, "off_ms": 0, "gain_db": -9.0})
note(c, "第 3 段 批評 第 2 ラウンド（役 A 8）: 上の層がほぼ無い（2 kHz より上 0.17%）= 薄い金属の鳴り 2.35 kHz（部分音 1.37・1.83 倍・300 ms で消える・−9 dB）")
save("result_hud", rh)

st = load("state")
for n_, g_ in (("tracked", 2.5), ("fly_low", 1.5), ("boost", 2.0)):
    c = cand(row(st, n_))
    old = (c["bus"].get("high_shelf") or [400, 0.0])[1]
    c["bus"]["high_shelf"] = [400, g_]
    note(c, "第 3 段 批評 第 2 ラウンド（役 B 12）: 小スピーカーが −3 の際 = 400 Hz より上の棚 +%.1f → +%.1f dB" % (old, g_))
save("state", st)
print("ok")
