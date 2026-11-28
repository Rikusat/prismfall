# -*- coding: utf-8 -*-
"""第 2 ラウンドの直しの候補を試す（ファイルは変えない・版 0）。py -3 -X utf8 opt2.py <群>
群: land / bridge / creak / caplost / boost / flydown / notices"""
import copy
import itertools
import json
import os
import sys

import numpy as np

ROOT = r"C:\Users\佐藤　陸\prismfall\prismfall"
sys.path.insert(0, os.path.join(ROOT, "tools", "audio"))
import xgear_sfx_render3 as R3  # noqa: E402
import xgear_sfx_weight as W  # noqa: E402
import xgear_sfx_judge2 as J2  # noqa: E402
import xgear_sfx_judge3 as J3  # noqa: E402
import xgear_sfx_analyze as A1  # noqa: E402

S = json.load(open(os.path.join(ROOT, "data", "audio", "cc_sfx_specs3.json"), encoding="utf-8"))
rows = {r["name"]: r for r in S["sounds"]}
FS = R3.FS
D2 = os.path.join(ROOT, "assets", "audio", "cc", "new2")


def render(name, cand=None, spec=None):
    sp = spec or rows[name]
    c = cand or sp["cands"][sp["pick"]]
    y, info, acct = R3.finish3(sp, c, 0)
    return y


def nums(name, y):
    z = J3.norm(y, FS)
    m = W.measure(z, FS, name)
    ma = A1.metrics(y, FS, False)
    return {"small": m["small_drop"], "low": m["low_db"], "sub": m["sub_db"], "punch": m["punch_db"], "rise": m["rise_ms"], "pure": m["pure"],
            "cen": ma["centroid"], "lo300": J2.band_pct(z, FS, 20, 300), "k25": J2.band_pct(z, FS, 2000, 5000), "gt2k": J2.band_pct(z, FS, 2000, FS / 2 - 1),
            "len": 1000 * len(y) / FS, "t20": m["t20_ms"], "lt20": m["low_t20_ms"], "tail": m["tail_pct"], "harm": m["harm_db"]}


def near(ya, yb):
    rs = float(np.corrcoef(A1.mel_profile(ya, FS), A1.mel_profile(yb, FS))[0, 1])
    re_ = float(np.corrcoef(A1.env600(ya, FS), A1.env600(yb, FS))[0, 1])
    da, db = len(ya) / FS, len(yb) / FS
    return rs, re_, max(da, db) / min(da, db)


def show(tag, d, extra=""):
    print("%-44s small %.2f low %.2f sub %.2f punch %.2f rise %.1f pure %.2f cen %.0f <300 %.1f 2-5k %.2f >2k %.2f len %.0f t20 %d lt20 %d tail %.1f harm %.2f %s" % (
        tag, d["small"], d["low"], d["sub"], d["punch"], d["rise"], d["pure"], d["cen"], d["lo300"], d["k25"], d["gt2k"], d["len"], d["t20"], d["lt20"], d["tail"], d["harm"], extra))


def layer(c, key, val, field="gain_db"):
    for L in c["layers"]:
        if L.get("src") == key or (key.startswith("syn:") and L.get("syn") == key.split(":")[1] and (len(key.split(":")) < 3 or str(L.get("f0", L.get("f", ""))) == key.split(":")[2])):
            L[field] = val


g = sys.argv[1]
if g == "land":
    base = rows["bridge_land"]["cands"][rows["bridge_land"]["pick"]]
    show("now", nums("bridge_land", render("bridge_land")))
    for harm, slide, roll, hs in itertools.product([-6, -2, 2], [-3, -1.5], [-6, -4], [None, [400, 1.0]]):
        c = copy.deepcopy(base)
        c["bus"]["harm_db"] = harm
        layer(c, "stone-rubble-slide-after-collapse", slide)
        layer(c, "distant-blast-roll", roll)
        if hs:
            c["bus"]["high_shelf"] = hs
        d = nums("bridge_land", render("bridge_land", c))
        if True:
            show("harm %s slide %s roll %s hs %s" % (harm, slide, roll, hs), d)
elif g == "bridge":
    base = rows["bridge"]["cands"][rows["bridge"]["pick"]]
    show("now", nums("bridge", render("bridge")))
    for dust, hs, ringg in itertools.product([-10, -7, -5], [1.5, 2.5], [-17, -13]):
        c = copy.deepcopy(base)
        layer(c, "masonry-dust-blast", dust)
        c["bus"]["high_shelf"] = [400, hs]
        for L in c["layers"]:
            if L.get("syn") == "ring" and L.get("f") == 177:
                L["gain_db"] = ringg
        d = nums("bridge", render("bridge", c))
        show("dust %s hs %s ring %s" % (dust, hs, ringg), d)
elif g == "creak":
    base = rows["bridge_creak"]["cands"][rows["bridge_creak"]["pick"]]
    show("now", nums("bridge_creak", render("bridge_creak")))
    show("landing", nums("bridge_land", render("bridge_land")))
    for slap, nz, spr_hpf, chain in itertools.product([-7, -11, -14], [-18, -24], [80, 250], [-17, -12]):
        c = copy.deepcopy(base)
        layer(c, "deep-quarry-explosion-rock-slap", slap)
        for L in c["layers"]:
            if L.get("syn") == "noise" and L.get("band") == [40, 200]:
                L["gain_db"] = nz
        layer(c, "armored-drive-sprocket-under-strain", spr_hpf, "hpf")
        layer(c, "chain-pulled-slowly-through-a-ring", chain)
        y = render("bridge_creak", c)
        d = nums("bridge_creak", y)
        dep, glu, _ = J3.train_full(y, FS, 5.0, gains_db=[20 * np.log10(max(0.05, (60.0 - dd) / 40.0)) for dd in np.random.default_rng(5).uniform(20, 60, 16)])
        show("slap %s nz %s sprocket-hpf %s chain %s" % (slap, nz, spr_hpf, chain), d, "| R6 谷 %.1f 並べ %+.1f" % (dep, glu))
elif g == "caplost":
    base = rows["cap_lost"]["cands"][rows["cap_lost"]["pick"]]
    ct = nums("cap_taken", render("cap_taken"))
    show("cap_taken", ct)
    show("now", nums("cap_lost", render("cap_lost")))
    for s56, s210 in itertools.product([-19, -17, -15, -13], [-9, -7.5, -6]):
        c = copy.deepcopy(base)
        for L in c["layers"]:
            if L.get("syn") == "sub" and L.get("f0") == 56:
                L["gain_db"] = s56
            if L.get("syn") == "sub" and L.get("f0") == 210:
                L["gain_db"] = s210
        y = render("cap_lost", c)
        d = nums("cap_lost", y)
        show("sub56 %s sub210 %s" % (s56, s210), d, "| R8 low の差 %.2f・HPF %.1f" % (d["low"] - ct["low"], J3.hpf_lufs(y, FS)))
elif g == "boost":
    import soundfile as sf
    fu, ffs = sf.read(os.path.join(D2, "fly_up.wav"))
    fu = fu.mean(axis=1) if fu.ndim > 1 else fu
    base = rows["boost"]["cands"][rows["boost"]["pick"]]
    y0 = render("boost")
    show("now", nums("boost", y0), "| fly_up r_spec %.3f r_env %.3f 長さの比 %.2f（fly_up %.0f ms）" % (near(y0, fu) + (1000 * len(fu) / ffs,)))
    for blen, whoosh, hs, end in itertools.product([460, 495, 520], [0, 1.5], [1.0, 2.0], [640, 690]):
        c = copy.deepcopy(base)
        c["bus"]["len_ms"] = blen
        c["bus"]["high_shelf"] = [400, hs]
        for L in c["layers"]:
            if L.get("src") == "rocket-launch-whoosh":
                L["gain_db"] = whoosh
                L["trim_ms"] = [180, end]
        sp = dict(rows["boost"], len_ms=blen - 5)
        y = render("boost", c, sp)
        d = nums("boost", y)
        dep, glu, _ = J3.train_full(y, FS, 1.0 / 1.2)
        show("len %s whoosh %s hs %s end %s" % (blen, whoosh, hs, end), d, "| fly_up %.3f / %.3f / %.2f | R6 谷 %.1f 並べ %+.1f" % (near(y, fu) + (dep, glu)))
elif g == "flydown":
    import soundfile as sf
    fu, ffs = sf.read(os.path.join(D2, "fly_up.wav"))
    fu = fu.mean(axis=1) if fu.ndim > 1 else fu
    cfu = A1.metrics(fu, ffs, False)["centroid"]
    base = rows["fly_down"]["cands"][rows["fly_down"]["pick"]]
    show("now", nums("fly_down", render("fly_down")), "| fly_up 重心 %.0f" % cfu)
    for top, nz, hs, harm in itertools.product([-8, -12], [-13, -18], [None, [2500, -3.0]], [-10, -5]):
        c = copy.deepcopy(base)
        layer(c, "survey-quadcopter-settle-onto-landing-marker", top)
        for L in c["layers"]:
            if L.get("syn") == "noise" and L.get("band") == [4000, 10000]:
                L["gain_db"] = nz
        c["bus"].pop("high_shelf", None)
        if hs:
            c["bus"]["high_shelf"] = hs
        c["bus"]["harm_db"] = harm
        d = nums("fly_down", render("fly_down", c))
        show("top %s nz %s hs %s harm %s" % (top, nz, hs, harm), d, "| 重心 ÷ fly_up %.2f" % (d["cen"] / cfu))
elif g == "notices":
    for n, opts in (("match_end", [3.5, 4.5, 5.5]), ("tracked", [1.5, 2.5, 3.5]), ("fly_low", [0.0, 1.5, 2.5])):
        base = rows[n]["cands"][rows[n]["pick"]]
        for gsh in opts:
            c = copy.deepcopy(base)
            if gsh:
                c["bus"]["high_shelf"] = [400, gsh]
            else:
                c["bus"].pop("high_shelf", None)
            show("%s hs %s" % (n, gsh), nums(n, render(n, c)))
if g == "creak2":
    base = rows["bridge_creak"]["cands"][rows["bridge_creak"]["pick"]]
    for hpf, pst, spr in itertools.product([0, 150, 250, 350], [-3, 0], [-3, 0]):
        c = copy.deepcopy(base)
        layer(c, "deep-quarry-explosion-rock-slap", -14)
        for L in c["layers"]:
            if L.get("syn") == "noise" and L.get("band") == [40, 200]:
                L["gain_db"] = -24
            if L.get("src") == "folding-ladder-hinge-stop":
                L["pitch_st"] = pst
                if hpf:
                    L["hpf"] = hpf
                else:
                    L.pop("hpf", None)
            if L.get("src") == "armored-drive-sprocket-under-strain":
                L["hpf"] = 250
                L["gain_db"] = spr
        y = render("bridge_creak", c)
        d = nums("bridge_creak", y)
        dep, glu, _ = J3.train_full(y, FS, 5.0, gains_db=[20 * np.log10(max(0.05, (60.0 - dd) / 40.0)) for dd in np.random.default_rng(5).uniform(20, 60, 16)])
        show("hinge hpf %s pitch %s sprocket %s" % (hpf, pst, spr), d, "| R6 谷 %.1f 並べ %+.1f" % (dep, glu))
if g == "land2":
    base = rows["bridge_land"]["cands"][rows["bridge_land"]["pick"]]
    for conc, mas, rock, hs in itertools.product([-1, 1, 3], [0, -2], [-1, 1], [None, [400, 0.7]]):
        c = copy.deepcopy(base)
        layer(c, "close-concussion-wave", conc)
        layer(c, "masonry-dust-blast", mas)
        layer(c, "rock-pile-impact", rock)
        if hs:
            c["bus"]["high_shelf"] = hs
        d = nums("bridge_land", render("bridge_land", c))
        mg = min(d["low"] + 13.0, (d["small"] + 3.0), d["punch"] + 9.0, d["sub"] + 16.0)
        show("conc %s mas %s rock %s hs %s | min %.2f" % (conc, mas, rock, hs, mg), d)
if g == "lose":
    base = rows["lose"]["cands"][rows["lose"]["pick"]]
    win = nums("win", render("win"))
    show("win", win)
    show("now", nums("lose", render("lose")))
    for kind, gain, dec in itertools.product(["ring2350", "ring2900", "crk"], [-16, -12, -9], [150, 300]):
        c = copy.deepcopy(base)
        if kind.startswith("ring"):
            f = float(kind[4:])
            c["layers"].append({"role": "top", "syn": "ring", "f": f, "ratios": [1.0, 1.37, 1.83], "decay_ms": dec, "len_ms": dec * 3, "off_ms": 0, "gain_db": gain})
        else:
            c["layers"].append({"role": "top", "syn": "crackle", "rate": 140, "band": [2000, 4500], "decay_ms": dec, "len_ms": dec * 2, "off_ms": 0, "gain_db": gain})
        d = nums("lose", render("lose", c))
        show("%s gain %s decay %s" % (kind, gain, dec), d, "| 勝ち ÷ 負け 重心 %.2f（≥ 1.25）・<300 負け %.1f ≥ 勝ち %.1f" % (win["cen"] / d["cen"], d["lo300"], win["lo300"]))


def tailnums(name, y):
    z = J3.norm(y, FS)
    m = W.measure(z, FS, name)
    h = len(z) // 2
    mt = W.measure(J3.norm(y[h:], FS), FS, name)
    return {"hold": J3.low_hold_ms(z, FS), "len": 1000 * len(y) / FS, "pure_all": m["pure"], "pure_tail": mt["pure"], "cen": A1.metrics(y, FS, False)["centroid"],
            "lo250": A1.metrics(y, FS, False)["lo"] * 100}


def tshow(tag, name, y):
    d = nums(name, y)
    t = tailnums(name, y)
    print("%-40s 胴の持続 %d / %d ms（%.0f%%）・pure 全体 %.2f 後ろ半分 %.2f・重心 %.0f・<250 %.0f%% | low %.2f sub %.2f punch %.2f rise %.1f t20 %d small %.2f" % (
        tag, t["hold"], t["len"], 100 * t["hold"] / t["len"], t["pure_all"], t["pure_tail"], t["cen"], t["lo250"], d["low"], d["sub"], d["punch"], d["rise"], d["t20"], d["small"]))


def ring_scale(c, fac_decay, dgain, roles=("top",)):
    for L in c["layers"]:
        if L.get("syn") == "ring" and L.get("ratios") == [1.0] and L.get("role") in roles:
            L["decay_ms"] = round(L["decay_ms"] * fac_decay)
            L["len_ms"] = round(L["decay_ms"] * 3.2)
            L["gain_db"] = L["gain_db"] + dgain


if g == "chord":
    for n in ("win", "draw", "countdown", "lose"):
        tshow("%s now" % n, n, render(n))
    # 勝ち
    base = rows["win"]["cands"][rows["win"]["pick"]]
    for fac, dg, body in itertools.product([1.0, 0.75, 0.6], [0, -2, -4], [None, -6, -3]):
        c = copy.deepcopy(base)
        ring_scale(c, fac, dg)
        for L in c["layers"]:
            if L.get("src") == "blacksmith-anvil-strike" and L.get("off_ms"):
                L.pop("decay_ms", None)
                L["gain_db"] = L["gain_db"] + 3
        if body is not None:
            c["layers"].append({"role": "body", "src": "blacksmith-anvil-strike", "pitch_st": -12, "lpf": 900, "gain_db": body, "decay_ms": 500})
        tshow("win dec×%.2f gain%+d body %s" % (fac, dg, body), "win", render("win", c))
if g == "chord2":
    lose = nums("lose", render("lose"))
    base = rows["win"]["cands"][rows["win"]["pick"]]
    for fac, nzg, body in itertools.product([0.6, 0.4, 0.3], [-24, -16, -12], [-3, 0, 3]):
        c = copy.deepcopy(base)
        ring_scale(c, fac, -2)
        for L in c["layers"]:
            if L.get("src") == "blacksmith-anvil-strike" and L.get("off_ms"):
                L.pop("decay_ms", None)
                L["gain_db"] = L["gain_db"] + 3
            if L.get("syn") == "noise" and L.get("band") == [1800, 5000]:
                L["gain_db"] = nzg
                L["decay_ms"] = 650
                L["len_ms"] = 1100
        c["layers"].append({"role": "body", "src": "blacksmith-anvil-strike", "pitch_st": -12, "lpf": 900, "gain_db": body})
        y = render("win", c)
        d = nums("win", y)
        tshow("win dec×%.2f noise %s body %s" % (fac, nzg, body), "win", y)
if g == "chord3":
    for n, facs in (("draw", [0.6, 0.4]), ("countdown", [0.7, 0.5])):
        base = rows[n]["cands"][rows[n]["pick"]]
        for fac, nzg in itertools.product(facs, [None, -20, -16]):
            c = copy.deepcopy(base)
            ring_scale(c, fac, -1)
            if nzg is not None:
                L0 = rows[n]["len_ms"]
                c["layers"].append({"role": "top", "syn": "noise", "band": [1800, 5000], "attack_ms": 20, "decay_ms": round(L0 * 0.45), "len_ms": round(L0 * 0.9), "off_ms": 0, "gain_db": nzg})
            tshow("%s dec×%.2f noise %s" % (n, fac, nzg), n, render(n, c))
if g == "adv":
    import soundfile as sf

    def rd2(n):
        for d in (os.path.join(ROOT, "assets", "audio", "cc", "new3"), D2):
            p = os.path.join(d, n + ".wav")
            if os.path.isfile(p):
                y, fs = sf.read(p)
                return (y.mean(axis=1) if y.ndim > 1 else y)
        raise FileNotFoundError(n)
    cen = lambda y: A1.metrics(y, FS, False)["centroid"]  # noqa: E731
    # ブースト（2 回/秒で測る）
    base = rows["boost"]["cands"][rows["boost"]["pick"]]
    fu, mdim, sdef = rd2("fly_up"), rd2("road"), rd2("shot_defender")
    for conc, sub, slen, wh, air in itertools.product([-2, -8], [-13, -18], [260, 140], [0, 2], [None, -10, -6]):
        c = copy.deepcopy(base)
        for L in c["layers"]:
            if L.get("src") == "close-concussion-wave":
                L["gain_db"] = conc
            if L.get("syn") == "sub":
                L["gain_db"] = sub
                L["len_ms"] = slen
            if L.get("src") == "rocket-launch-whoosh":
                L["gain_db"] = wh
        if air is not None:
            c["layers"].append({"role": "top", "syn": "air", "band": [500, 4000], "mod_hz": 6.0, "mod_db": 2.0, "len_ms": 420, "gain_db": air, "fade_in_ms": 8, "fade_out_ms": 160})
        y = render("boost", c)
        d = nums("boost", y)
        dep, glu, _ = J3.train_full(y, FS, 2.0)
        nf, nm, nd = near(y, fu), near(y, mdim), near(y, sdef)
        bad = sum(1 for r in (nf, nm, nd) if r[0] >= 0.95 and r[1] >= 0.90 and r[2] <= 1.25)
        print("boost conc %s sub %s/%s whoosh %s air %s | 2/s 谷 %.1f 並べ %+.1f | hold %d | low %.1f small %.2f cen %.0f | 飛ぶ %.3f/%.3f/%.2f・MD %.3f/%.3f・Def %.3f/%.3f | 近すぎ %d" % (
            conc, sub, slen, wh, air, dep, glu, J3.low_hold_ms(J3.norm(y, FS), FS), d["low"], d["small"], d["cen"], nf[0], nf[1], nf[2], nm[0], nm[1], nd[0], nd[1], bad))
if g == "adv2":
    import soundfile as sf

    def rd2(n):
        for d in (os.path.join(ROOT, "assets", "audio", "cc", "new3"), D2):
            p = os.path.join(d, n + ".wav")
            if os.path.isfile(p):
                y, fs = sf.read(p)
                return (y.mean(axis=1) if y.ndim > 1 else y)
        raise FileNotFoundError(n)
    cen = lambda y: A1.metrics(y, FS, False)["centroid"]  # noqa: E731
    sop, sin_, fu, bon, mdim, sdef, armb = rd2("shot_operator"), rd2("scope_in"), rd2("fly_up"), rd2("barrier_on"), rd2("road"), rd2("shot_defender"), rd2("armor_break")
    # スコープ 切
    base = rows["scope_out"]["cands"][rows["scope_out"]["pick"]]
    for blen, tend in ((300, 600), (235, 520), (225, 500)):
        c = copy.deepcopy(base)
        c["bus"]["len_ms"] = blen
        for L in c["layers"]:
            if L.get("src") == "electric-mirror-folding":
                L["trim_ms"] = [300, tend]
            if L.get("src") == "photo-viewfinder-focus-release":
                L["off_ms"] = min(190, blen - 70)
        y = render("scope_out", c, dict(rows["scope_out"], len_ms=blen - 5))
        d = nums("scope_out", y)
        print("scope_out len %s | 主射撃(オペ) %.3f/%.3f/%.2f | 切 重心 %.0f ≤ 入り %.0f | low %.1f punch %.1f rise %.1f small %.2f" % ((blen,) + near(y, sop) + (cen(y), cen(sin_), d["low"], d["punch"], d["rise"], d["small"])))
    # バリア 切
    base = rows["barrier_off"]["cands"][rows["barrier_off"]["pick"]]
    for blen, tend, dur in ((380, 500, 0.4), (300, 430, 0.3), (290, 420, 0.28)):
        c = copy.deepcopy(base)
        c["bus"]["len_ms"] = blen
        for L in c["layers"]:
            if L.get("src") == "car-door-latch-half-catches-and-releases":
                L["trim_ms"] = [200, tend]
            if L.get("src") == "ceramic-shield-frame-loses-power":
                L["dur"] = dur
        y = render("barrier_off", c, dict(rows["barrier_off"], len_ms=blen - 3))
        d = nums("barrier_off", y)
        print("barrier_off len %s | 飛ぶ %.3f/%.3f/%.2f | 切 重心 %.0f ≤ 入り %.0f | low %.1f punch %.1f small %.2f" % ((blen,) + near(y, fu) + (cen(y), cen(bon), d["low"], d["punch"], d["small"])))
    # 麻痺
    base = rows["stunned"]["cands"][rows["stunned"]["pick"]]
    for f0, band in ((64, [50, 250]), (132, [120, 400]), (150, [130, 450])):
        c = copy.deepcopy(base)
        for L in c["layers"]:
            if L.get("syn") == "sub":
                L["f0"] = f0
                L["f1"] = f0
            if L.get("syn") == "noise" and L.get("band") == [50, 250]:
                L["band"] = band
        y = render("stunned", c)
        d = nums("stunned", y)
        print("stunned f0 %s band %s | MD %.3f/%.3f/%.2f | オペ %.3f/%.3f | low %.1f sub %.1f punch %.1f rise %.1f small %.2f 低い重心 %.0f" % ((f0, band) + near(y, mdim) + near(y, sop)[:2] + (d["low"], d["sub"], d["punch"], d["rise"], d["small"], J3.low_centroid(J3.norm(y, FS), FS))))
    # 分身が割れる
    base = rows["decoy_pop"]["cands"][rows["decoy_pop"]["pick"]]
    for sub, crk, glass in itertools.product([-7, -13], [-9, -5], [None, -8, -4]):
        c = copy.deepcopy(base)
        for L in c["layers"]:
            if L.get("syn") == "sub":
                L["gain_db"] = sub
            if L.get("syn") == "crackle":
                L["gain_db"] = crk
        if glass is not None:
            c["layers"].append({"role": "top", "src": "arcade-glass-cluster-scattering", "hpf": 1500, "lpf": 8000, "decay_ms": 120, "fade_out_ms": 60, "gain_db": glass})
        y = render("decoy_pop", c)
        d = nums("decoy_pop", y)
        print("decoy_pop sub %s crk %s glass %s | Def %.3f/%.3f/%.2f | 重心 %.0f 低い重心 %.0f | punch %.1f rise %.1f low %.1f small %.2f" % ((sub, crk, glass) + near(y, sdef) + (cen(y), J3.low_centroid(J3.norm(y, FS), FS), d["punch"], d["rise"], d["low"], d["small"])))
if g == "fix8":
    import soundfile as sf

    def rd2(n):
        for d in (os.path.join(ROOT, "assets", "audio", "cc", "new3"), D2):
            p = os.path.join(d, n + ".wav")
            if os.path.isfile(p):
                y, fs = sf.read(p)
                return (y.mean(axis=1) if y.ndim > 1 else y)
        raise FileNotFoundError(n)
    cen = lambda y: A1.metrics(y, FS, False)["centroid"]  # noqa: E731
    sop, sin_, road, sdef, stail, rush, brep, fu = rd2("shot_operator"), rd2("scope_in"), rd2("road"), rd2("shot_defender"), rd2("shot_tail_assault"), rd2("rush"), rd2("beam_repair"), rd2("fly_up")
    # スコープ 切（長くする = 技の 300〜600 ms）
    base = rows["scope_out"]["cands"][rows["scope_out"]["pick"]]
    for blen, tend, voff in ((380, 680, 250), (400, 700, 270)):
        c = copy.deepcopy(base)
        c["bus"]["len_ms"] = blen
        for L in c["layers"]:
            if L.get("src") == "electric-mirror-folding":
                L["trim_ms"] = [300, tend]
                L["fade_out_ms"] = 120
            if L.get("src") == "photo-viewfinder-focus-release":
                L["off_ms"] = voff
        y = render("scope_out", c, dict(rows["scope_out"], len_ms=blen - 5))
        d = nums("scope_out", y)
        print("scope_out %s | オペ %.3f/%.3f/%.2f | 切 %.0f ≤ 入り %.0f | len %.0f low %.1f punch %.1f rise %.1f" % ((blen,) + near(y, sop) + (cen(y), cen(sin_), d["len"], d["low"], d["punch"], d["rise"])))
    # 麻痺（短くする）
    base = rows["stunned"]["cands"][rows["stunned"]["pick"]]
    for blen in (330, 320):
        c = copy.deepcopy(base)
        c["layers"] = [L for L in c["layers"] if float(L.get("off_ms", 0)) < 300]
        for L in c["layers"]:
            if L.get("src") == "decommissioned-conduit-arc":
                L["trim_ms"] = [0, blen - 10]
            if L.get("syn") == "pulse":
                L["len_ms"] = blen - 40
        c["bus"]["len_ms"] = blen
        y = render("stunned", c, dict(rows["stunned"], len_ms=blen - 5))
        d = nums("stunned", y)
        print("stunned %s | MD %.3f/%.3f/%.2f | len %.0f low %.1f sub %.1f punch %.1f rise %.1f" % ((blen,) + near(y, road) + (d["len"], d["low"], d["sub"], d["punch"], d["rise"])))
    # 秒読み（減衰 ×0.7）
    base = rows["countdown"]["cands"][rows["countdown"]["pick"]]
    for fac, nzg, coreg in itertools.product([0.7, 0.6], [-20, -24], [0, -2]):
        c = copy.deepcopy(base)
        ring_scale(c, fac, -1)
        for L in c["layers"]:
            if L.get("src") == "airframe-compartment-lock-bar-seats":
                L["gain_db"] = coreg
        c["layers"].append({"role": "top", "syn": "noise", "band": [1800, 5000], "attack_ms": 20, "decay_ms": 185, "len_ms": 370, "off_ms": 0, "gain_db": nzg})
        sp = rows["countdown"]
        y, info, acct = R3.finish3(sp, c, 0)
        t = tailnums("countdown", y)
        d = nums("countdown", y)
        print("countdown ×%.1f noise %s core %s | LUFS %.1f peak %.1f 削り %.1f | pure 後ろ %.2f | punch %.1f rise %.1f" % (fac, nzg, coreg, W.lufs_k(y, FS), 20 * np.log10(np.abs(y).max()), info.get("limit_db", info.get("gr_db", 0)) if isinstance(info, dict) else 0, t["pure_tail"], d["punch"], d["rise"]))
    # 分身が割れる（長さで離す）
    base = rows["decoy_pop"]["cands"][rows["decoy_pop"]["pick"]]
    print("shot_tail_assault len %.0f ms・rush %.0f・beam_repair %.0f・shot_defender %.0f" % (1000 * len(stail) / FS, 1000 * len(rush) / FS, 1000 * len(brep) / FS, 1000 * len(sdef) / FS))
    for blen, glass in itertools.product([420, 320, 300], [-4, -8]):
        c = copy.deepcopy(base)
        c["bus"]["len_ms"] = blen
        c["bus"]["gate_tail_ms"] = min(150, blen // 3)
        for L in c["layers"]:
            if L.get("src") == "arcade-glass-cluster-scattering":
                L["gain_db"] = glass
        y = render("decoy_pop", c, dict(rows["decoy_pop"], len_ms=blen - 5))
        d = nums("decoy_pop", y)
        print("decoy_pop %s glass %s | 尾 %.3f/%.3f/%.2f・Def %.3f/%.3f/%.2f | cen %.0f punch %.1f rise %.1f low %.1f len %.0f" % ((blen, glass) + near(y, stail) + near(y, sdef) + (cen(y), d["punch"], d["rise"], d["low"], d["len"])))
    # 軋み（長くする）
    base = rows["bridge_creak"]["cands"][rows["bridge_creak"]["pick"]]
    for blen, sprend in ((440, 240), (580, 400), (620, 440)):
        c = copy.deepcopy(base)
        c["bus"]["len_ms"] = blen
        for L in c["layers"]:
            if L.get("syn") == "creak":
                L["len_ms"] = blen - 40
                L["release_ms"] = 200
            if L.get("src") == "armored-drive-sprocket-under-strain":
                L["trim_ms"] = [20, sprend]
        y = render("bridge_creak", c, dict(rows["bridge_creak"], len_ms=blen - 20))
        d = nums("bridge_creak", y)
        dep, glu, _ = J3.train_full(y, FS, 5.0, gains_db=[20 * np.log10(max(0.05, (60.0 - dd) / 40.0)) for dd in np.random.default_rng(5).uniform(20, 60, 16)])
        print("creak %s | Def %.3f/%.3f/%.2f・rush %.3f/%.3f/%.2f | R6 谷 %.1f 並べ %+.1f | low %.1f cen %.0f <300 %.1f len %.0f" % ((blen,) + near(y, sdef) + near(y, rush) + (dep, glu, d["low"], cen(y), d["lo300"], d["len"])))
    # 降りる（別の設定）
    base = rows["fly_down"]["cands"][rows["fly_down"]["pick"]]
    for nz, harm, hs in ((-13, -10, None), (-18, -5, None), (-13, -10, [2500, -3.0]), (-15, -8, [2500, -2.0])):
        c = copy.deepcopy(base)
        for L in c["layers"]:
            if L.get("syn") == "noise" and L.get("band") == [4000, 10000]:
                L["gain_db"] = nz
        c["bus"]["harm_db"] = harm
        c["bus"].pop("high_shelf", None)
        if hs:
            c["bus"]["high_shelf"] = hs
        y = render("fly_down", c)
        d = nums("fly_down", y)
        print("fly_down nz %s harm %s hs %s | リペア %.3f/%.3f/%.2f | 重心 ÷ 飛ぶ %.2f | small %.2f" % ((nz, harm, hs) + near(y, brep) + (cen(y) / cen(fu), d["small"])))
if g == "fix8b":
    import soundfile as sf
    sdef = sf.read(os.path.join(D2, "shot_defender.wav"))[0]
    rush = sf.read(os.path.join(D2, "rush.wav"))[0]
    sdef = sdef.mean(axis=1) if sdef.ndim > 1 else sdef
    rush = rush.mean(axis=1) if rush.ndim > 1 else rush
    base = rows["countdown"]["cands"][rows["countdown"]["pick"]]
    for fac, nzg in itertools.product([1.0, 0.85, 0.75], [-20, -16, -13]):
        c = copy.deepcopy(base)
        if fac < 1.0:
            ring_scale(c, fac, 0)
        c["layers"].append({"role": "top", "syn": "noise", "band": [1800, 5000], "attack_ms": 20, "decay_ms": 185, "len_ms": 370, "off_ms": 0, "gain_db": nzg})
        y, info, acct = R3.finish3(rows["countdown"], c, 0)
        t = tailnums("countdown", y)
        d = nums("countdown", y)
        print("countdown ×%.2f noise %s | LUFS %.1f peak %.1f | pure 全体 %.2f 後ろ %.2f | punch %.1f rise %.1f cen %.0f" % (fac, nzg, W.lufs_k(y, FS), 20 * np.log10(np.abs(y).max()), t["pure_all"], t["pure_tail"], d["punch"], d["rise"], d["cen"]))
    base = rows["bridge_creak"]["cands"][rows["bridge_creak"]["pick"]]
    for hinge, slap, crk in itertools.product([0, -3, -5], [-14, -18], [-9, -6]):
        c = copy.deepcopy(base)
        c["bus"]["len_ms"] = 580
        for L in c["layers"]:
            if L.get("syn") == "creak":
                L["len_ms"], L["release_ms"], L["gain_db"] = 540, 200, crk
            if L.get("src") == "armored-drive-sprocket-under-strain":
                L["trim_ms"] = [20, 400]
            if L.get("src") == "folding-ladder-hinge-stop":
                L["gain_db"] = hinge
            if L.get("src") == "deep-quarry-explosion-rock-slap":
                L["gain_db"] = slap
        y = render("bridge_creak", c, dict(rows["bridge_creak"], len_ms=560))
        d = nums("bridge_creak", y)
        dep, glu, _ = J3.train_full(y, FS, 5.0, gains_db=[20 * np.log10(max(0.05, (60.0 - dd) / 40.0)) for dd in np.random.default_rng(5).uniform(20, 60, 16)])
        print("creak hinge %s slap %s crk %s | Def %.3f/%.3f/%.2f・rush %.3f/%.3f/%.2f | R6 谷 %.1f 並べ %+.1f | low %.1f sub %.1f cen %.0f <300 %.1f 2-5k %.2f" % ((hinge, slap, crk) + near(y, sdef) + near(y, rush) + (dep, glu, d["low"], d["sub"], A1.metrics(y, FS, False)["centroid"], d["lo300"], d["k25"])))
if g == "cd":
    base = rows["countdown"]["cands"][rows["countdown"]["pick"]]
    for fac, ddec, dg in itertools.product([1.0, 0.75, 0.6], [60, 140, 220], [3, 5]):
        c = copy.deepcopy(base)
        if fac < 1.0:
            ring_scale(c, fac, 0)
        for L in c["layers"]:
            if L.get("src") == "closing-an-iron-stove-damper":
                L["decay_ms"], L["gain_db"] = ddec, dg
        y, info, acct = R3.finish3(rows["countdown"], c, 0)
        t = tailnums("countdown", y)
        d = nums("countdown", y)
        print("countdown ×%.2f damper %s/%s | LUFS %.2f peak %.2f | pure 全体 %.2f 後ろ %.2f | punch %.1f rise %.1f cen %.0f low %.1f" % (fac, ddec, dg, W.lufs_k(y, FS), 20 * np.log10(np.abs(y).max()), t["pure_all"], t["pure_tail"], d["punch"], d["rise"], d["cen"], d["low"]))
if g == "so":
    import soundfile as sf

    def rd2(n):
        y = sf.read(os.path.join(D2, n + ".wav"))[0]
        return y.mean(axis=1) if y.ndim > 1 else y
    cen = lambda y: A1.metrics(y, FS, False)["centroid"]  # noqa: E731
    others = {n: rd2(n) for n in ("shot_operator", "shot_defender", "fly_up", "scope_in", "beam_repair", "rush", "road", "cloak_on", "barrier_on")}
    base = rows["scope_out"]["cands"][rows["scope_out"]["pick"]]
    for blen, tend, voff in ((510, 800, 360), (540, 840, 380)):
        c = copy.deepcopy(base)
        c["bus"]["len_ms"] = blen
        for L in c["layers"]:
            if L.get("src") == "electric-mirror-folding":
                L["trim_ms"] = [300, tend]
            if L.get("src") == "photo-viewfinder-focus-release":
                L["off_ms"] = voff
        y = render("scope_out", c, dict(rows["scope_out"], len_ms=blen - 5))
        d = nums("scope_out", y)
        bad = [(n, near(y, z)) for n, z in others.items()]
        print("scope_out %s len %.0f | 切 %.0f ≤ 入り %.0f | low %.1f punch %.1f | %s" % (blen, d["len"], cen(y), cen(others["scope_in"]), d["low"], d["punch"], "・".join("%s %.3f/%.3f/%.2f" % (n.replace("shot_", ""), *v) for n, v in bad)))
    base = rows["countdown"]["cands"][rows["countdown"]["pick"]]
    for coreg, nzg in itertools.product([0, -1, -2], [-20, -22]):
        c = copy.deepcopy(base)
        for L in c["layers"]:
            if L.get("src") == "airframe-compartment-lock-bar-seats":
                L["gain_db"] = coreg
            if L.get("syn") == "noise" and L.get("band") == [1800, 5000]:
                L["gain_db"] = nzg
        y, info, acct = R3.finish3(rows["countdown"], c, 0)
        tp = W.measure(y, FS, "countdown").get("tp_db", None)
        print("countdown core %s noise %s | LUFS %.2f sample peak %.2f | info %s" % (coreg, nzg, W.lufs_k(y, FS), 20 * np.log10(np.abs(y).max()), {k: info[k] for k in list(info)[:6]} if isinstance(info, dict) else info))
if g == "so2":
    import soundfile as sf

    def rd2(n, d=D2):
        y = sf.read(os.path.join(d, n + ".wav"))[0]
        return y.mean(axis=1) if y.ndim > 1 else y
    N3 = os.path.join(ROOT, "assets", "audio", "cc", "new3")
    cen = lambda y: A1.metrics(y, FS, False)["centroid"]  # noqa: E731
    others = {n: rd2(n) for n in ("shot_operator", "shot_defender", "fly_up", "scope_in", "beam_repair", "rush", "road", "cloak_on", "barrier_on")}
    for n in ("boost", "barrier_off", "cloak_off", "fly_down", "fly_low", "tracked", "sealed", "slowed", "armor_broken", "stunned"):
        others[n] = rd2(n, N3)
    base = rows["scope_out"]["cands"][rows["scope_out"]["pick"]]
    for sub, nz, core in itertools.product([-10, -16, -22], [-12, -18], [-2, 1]):
        c = copy.deepcopy(base)
        for L in c["layers"]:
            if L.get("syn") == "sub":
                L["gain_db"] = sub
            if L.get("syn") == "noise":
                L["gain_db"] = nz
            if L.get("src") == "electric-mirror-folding":
                L["gain_db"] = core
        y = render("scope_out", c)
        d = nums("scope_out", y)
        res = [(n, near(y, z)) for n, z in others.items()]
        bad = [n for n, v in res if v[0] >= 0.95 and v[1] >= 0.90 and v[2] <= 1.25]
        worst = max(res, key=lambda r: min(r[1][0] / 0.95, r[1][1] / 0.90) if r[1][2] <= 1.25 else 0)
        print("scope_out sub %s noise %s core %s | 近すぎ %s | いちばん近い %s %.3f/%.3f/%.2f | 切 %.0f ≤ 入り %.0f | low %.1f sub %.1f punch %.1f small %.2f" % (
            sub, nz, core, bad or "無し", worst[0], *worst[1], cen(y), cen(others["scope_in"]), d["low"], d["sub"], d["punch"], d["small"]))
if g == "so3":
    import soundfile as sf
    import subprocess as sp_

    def rd2(n, d=D2):
        y = sf.read(os.path.join(d, n + ".wav"))[0]
        return y.mean(axis=1) if y.ndim > 1 else y
    N3 = os.path.join(ROOT, "assets", "audio", "cc", "new3")
    cen = lambda y: A1.metrics(y, FS, False)["centroid"]  # noqa: E731
    others = {n: rd2(n) for n in ("shot_operator", "shot_defender", "fly_up", "scope_in", "beam_repair", "rush", "road", "cloak_on", "barrier_on", "shot_assault", "shot_support", "shot_jammer", "hit_dealt", "decoy_out")}
    for n in ("boost", "barrier_off", "cloak_off", "fly_down", "fly_low", "tracked", "sealed", "slowed", "armor_broken", "stunned", "ui_back", "confirm"):
        others[n] = rd2(n, N3)
    txt = sp_.run(["git", "-C", ROOT, "show", "9b2454c8:data/audio/specs3_parts/state.json"], capture_output=True, check=True).stdout.decode("utf-8")
    orig = next(r for r in json.loads(txt)["sounds"] if r["name"] == "scope_out")
    base = orig["cands"][orig["pick"]]
    for fin, vg, satk in itertools.product([5, 40, 70], [-10, -5, -2], [1.5, 30]):
        c = copy.deepcopy(base)
        for L in c["layers"]:
            if L.get("src") == "electric-mirror-folding":
                L["fade_in_ms"] = fin
            if L.get("src") == "photo-viewfinder-focus-release":
                L["gain_db"] = vg
            if L.get("syn") == "sub":
                L["attack_ms"] = satk
        y = render("scope_out", c, dict(rows["scope_out"], len_ms=orig["len_ms"]))
        d = nums("scope_out", y)
        res = [(n, near(y, z)) for n, z in others.items()]
        bad = [n for n, v in res if v[0] >= 0.95 and v[1] >= 0.90 and v[2] <= 1.25]
        op = dict(res)["shot_operator"]
        print("scope_out fin %s view %s subatk %s | 近すぎ %s | オペ %.3f/%.3f/%.2f | 切 %.0f ≤ 入り %.0f | len %.0f low %.1f punch %.1f rise %.1f small %.2f" % (
            fin, vg, satk, bad or "無し", *op, cen(y), cen(others["scope_in"]), d["len"], d["low"], d["punch"], d["rise"], d["small"]))
