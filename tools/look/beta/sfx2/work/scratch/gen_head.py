# -*- coding: utf-8 -*-
"""scratch generator: writes data/audio/specs2_parts/energy.json (the deliverable is the JSON; this file only keeps it consistent)."""
import json, os, sys
ROOT = r"C:\Users\佐藤　陸\prismfall\prismfall"
OUT = os.path.join(ROOT, "data", "audio", "specs2_parts", "energy.json")


def L(role, src, g=0.0, off=0.0, **kw):
    d = {"role": role, "src": src, "gain_db": g}
    if off:
        d["off_ms"] = off
    d.update(kw)
    return d


def S(role, kind, g=0.0, off=0.0, **kw):
    d = {"role": role, "syn": kind, "gain_db": g}
    if off:
        d["off_ms"] = off
    d.update(kw)
    return d


def sub(g, f0, len_ms, attack, decay, off=0.0, f1=None, h2=0.3, h3=0.0, drive=0.0, role="body", glide=60):
    d = S(role, "sub", g, off, f0=f0, f1=f1 if f1 else f0, glide_ms=glide, len_ms=len_ms, attack_ms=attack, decay_ms=decay, h2=h2)
    if h3:
        d["h3"] = h3
    if drive:
        d["drive"] = drive
    return d


SOUNDS = []


def snd(name, label, group, pri, target, lpf, len_ms, pick, cands, pick_why="", open_="", jitter=None):
    SOUNDS.append({"name": name, "label": label, "group": group, "pri": pri, "target_lufs": target, "lpf_hz": lpf, "len_ms": len_ms,
                   "jitter": jitter or {"pitch_pct": 1, "vol_db": 0.3}, "variants": 1, "pick": pick, "cands": cands, "pick_why": pick_why, "open": open_})


EXC = {"gain": 0.7, "drive": 6.0, "hpf_hz": 2000}

