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
