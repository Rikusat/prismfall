# -*- coding: utf-8 -*-
import json, os
def L(role, src=None, **k):
    d = {"role": role}
    if src: d["src"] = src
    d.update(k); return d
def S(role, syn, **k):
    d = {"role": role, "syn": syn}; d.update(k); return d
def sound(name, label, group, pri, tgt, lpf, len_ms, jitter, cands, pick="A", pick_why="", open_="", **extra):
    d = {"name": name, "label": label, "group": group, "pri": pri, "target_lufs": tgt, "lpf_hz": lpf, "len_ms": len_ms, "jitter": jitter}
    d.update(extra)
    d.update({"pick": pick, "cands": cands, "pick_why": pick_why, "open": open_})
    return d
