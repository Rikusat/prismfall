# -*- coding: utf-8 -*-
"""批評 第 1 ラウンドの上位 5 件の直し（音の設計 = data/audio/specs3_parts/*.json の pick の候補へ）。
何度走らせても同じ結果（git の版から読み直して当てる = `git show HEAD:<file>`）。"""
import copy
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
    for r in d["sounds"]:
        if r["name"] == name:
            return r
    raise KeyError(name)


def cand(r):
    return r["cands"][r["pick"]]


def note(c, s):
    c["r1_fix"] = (c.get("r1_fix", "") + " / " if c.get("r1_fix") else "") + s


P = {}
# ---- 2: 大事な音の小さなスピーカーの余り（H12 段・B 2 + A 1）----
cap = load("capnote")
r = row(cap, "cap_lost")
c = cand(r)
r["target_lufs"] = -17
r["lpf_hz"] = 6500
for L in c["layers"]:
    if L.get("src") == "trunk-latch-final-close":
        L["gain_db"] = -1
        L["hpf"] = 900
c["layers"].append({"role": "top", "syn": "crackle", "rate": 160, "band": [2200, 5000], "decay_ms": 60, "len_ms": 200, "off_ms": 2, "gain_db": -20})
note(c, "第 3 段 批評 第 1 ラウンド（役 B 2・役 A 1）: H12 段の余り 0.6 dB（−21.1 ≥ −24.7 + 3）= 目標 −18 → −17 LUFS・掛け金の金属を 2〜5 kHz に出す（掛け金の録音 −4 → −1 dB・高域通過 150 → 900 Hz・鉄の継ぎ目のざらつき 2.2〜5 kHz −20 dB・LPF 5000 → 6500 Hz）")
# 1: 中立に戻るの出来事の文（UE の割り当てを直した = 自分の側 → 中立は「取られた」）
row(cap, "cap_lost")["event"] = "持ち主が自チームでなくなった（取られた・自分の側から中立になった）= 自分の側 → 中立と、中立 / どこか → 相手の側"
rn = row(cap, "cap_neutral")
rn["event"] = "相手の側の拠点が −1（中立）になった（相手の色が抜けた・コア 0.85・サブ 0.7）。🔴 自分の側 → 中立は「取られた」（大事な音・批評 第 1 ラウンドの直し）。切り替え = xgear.CCSfxCapNeutral（1 = 今・2 = 第 1 ラウンドの割り当て = どちらの側から戻っても中立の音・0 = 第 2 段の割り当て）"
save("capnote", cap)

core = load("core3")
r = row(core, "killed")
c = cand(r)
r["target_lufs"] = -16.0
note(c, "第 3 段 批評 第 1 ラウンド（役 B 2）: H12 段の余り 0.6 dB = 目標 −17 → −16 LUFS（W5 の倒された ≥ 撃破・H6 の倒された ≥ 当てられたの向きは広がる）")

# ---- 4: 役の順の余り（H9・W6・W10 = 役 A 5・B 10・C 8）----
r = row(core, "shot_assault")
r["target_lufs"] = -24.0
note(cand(r), "第 3 段 批評 第 1 ラウンド（役 C 8）: W6 オペレーター − アサルト 1.6 dB（線 1.5）= 目標 −23.5 → −24.0 LUFS（W5 の当てた ≥ 主射撃の中央の余りも 0.5 → 1.0 dB）")
r = row(core, "hit_taken")
r["target_lufs"] = -16.6
note(cand(r), "第 3 段 批評 第 1 ラウンド（役 A 12）: W7 の余り 0.09 dB（インパクトの頭 −4.0 ≥ 当てられた −6.1 + 2）= 当てられたの目標 −16.25 → −16.6 LUFS。🔴 インパクトの頭は真の最大の天井で −4.0 に止まる（目標を上げても drive を上げても上がらない・探した 17 通り）= 当てられた側を下げた。H12 段の余り 1.2 → 0.85 dB・W5 2.67 → 2.32 dB")
save("core3", core)

# ---- 3: 全員への知らせの小さなスピーカー（W10 = 役 B 6）----
rh = load("result_hud")
r = row(rh, "match_end")
c = cand(r)
c["bus"]["high_shelf"] = [400, 3.5]
note(c, "第 3 段 批評 第 1 ラウンド（役 B 6・役 C 11）: 小さなスピーカーの落ち −3.65 dB（W10 ≥ −3）= 400 Hz より上の棚 +3.5 dB（低音の倍音 −6 → −2.5 dB は −3.54・棚 +2 dB は −3.17・+3 dB は −2.93 = 余り 0.07）。重心が上がる = 負けの音と離れる")
# ---- 5: 負けの頭（役 A 8・役 C 11）----
r = row(rh, "lose")
c = cand(r)
c["layers"].insert(0, {"role": "core", "src": "closing-an-iron-stove-damper", "trim_ms": [3, 200], "lpf": 3200, "hpf": 120, "decay_ms": 60, "fade_out_ms": 40, "gain_db": -2})
c["layers"].insert(1, {"role": "top", "syn": "ring", "f": 1180, "ratios": [1.0, 1.47, 2.09], "decay_ms": 160, "len_ms": 450, "off_ms": 0, "gain_db": -6})
note(c, "第 3 段 批評 第 1 ラウンド（役 A 8・役 C 11）: 頭が無い（rise 172 ms・2〜5 kHz 0.05%・帯 4）・決着の音と同じ高さ（重心 253 / 277 Hz）= 0 ms に鉄の蓋の打ち（LPF 3.2 kHz）と短い鐘の打ち 1.18 kHz（160 ms で消える・−6 dB）を足す = 打たれてから沈む")
save("result_hud", rh)

br = load("bridge")
r = row(br, "bridge")
c = cand(r)
c["bus"]["high_shelf"] = [400, 1.5]
note(c, "第 3 段 批評 第 1 ラウンド（役 B 6・役 A 10）: 小さなスピーカーの落ち −3.29 dB（W10 ≥ −3）・上の層が薄い（2 kHz より上 0.72%）= 400 Hz より上の棚 +1.5 dB（R3 の low ≥ −13 の余り 1.0 dB の内）")
save("bridge", br)

st = load("state")
for n, g in (("tracked", 1.5), ("boost", 1.0)):
    r = row(st, n)
    c = cand(r)
    c["bus"]["high_shelf"] = [400, g]
    note(c, "第 3 段 批評 第 1 ラウンド（役 B 6）: 小さなスピーカーの落ち（W10 ≥ −3）= 400 Hz より上の棚 +%.1f dB" % g)
save("state", st)
print("ok")
