# -*- coding: utf-8 -*-
"""xgear_hudrect.py — 🔴 v195 §1: 試合中 HUD の**実矩形**をログから読む（計器の除外矩形の真実源）。

  v194 まで、計器（glow_check / rift_pixel）は HUD を**帯**（下 15% / 上 12%）で除外していた。
  v195 で試合中 HUD は**照準と時計の 2 件**だけになったので、帯を残すと
  **世界の光（PE の階級発光・火花・巣リング）まで除外してしまう**。
  → HUD 自身が毎秒出す `[HUD-RECT]` 行（残った要素の実矩形）を読んで除外する。
     矩形を Python 側に写さない（docs/56 §5.28 = 値の複製は必ず乖離する）。

  行の書式（C++ = AXGearHUD::LogHudRects）:
    [HUD-RECT] why=<理由> canvas=WxH n=<件数> HudLegacy=<0/1> | <名> x,y,w,h | ...

  🔴 行が無いときは None を返す。**呼ぶ側は黙って帯へ落ちず 🔴 で止まる**こと（docs/13 §12）。
"""
from __future__ import annotations

import io
import os
import re

DEF_LOG = r"C:\UE\XGear5\Saved\Logs\XGear5.log"

RE_HEAD = re.compile(
    r"\[HUD-RECT\] why=(\S+) canvas=(\d+)x(\d+) n=(\d+) HudLegacy=(\d+)(.*)$")
RE_ENT = re.compile(r"\|\s*(\S+)\s+(-?\d+),(-?\d+),(-?\d+),(-?\d+)")


def parse_line(line):
    m = RE_HEAD.search(line)
    if not m:
        return None
    rects = []
    for e in RE_ENT.finditer(m.group(6)):
        rects.append((e.group(1), int(e.group(2)), int(e.group(3)),
                      int(e.group(4)), int(e.group(5))))
    return {"why": m.group(1), "canvas": (int(m.group(2)), int(m.group(3))),
            "n": int(m.group(4)), "hudlegacy": int(m.group(5)),
            "named": rects, "rects": [r[1:] for r in rects]}


def read_hud_rects(log_path=DEF_LOG, why=None):
    """最後に出た [HUD-RECT] 行（why を指定すればその理由の最後の行）を返す。無ければ None。"""
    if not os.path.exists(log_path):
        return None
    best = None
    with io.open(log_path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            if "[HUD-RECT]" not in line:
                continue
            r = parse_line(line)
            if r is None:
                continue
            if why is not None and r["why"] != why:
                continue
            best = r
    return best


def describe(r):
    if r is None:
        return "🔴 [HUD-RECT] 行なし"
    return "[HUD-RECT] why=%s canvas=%dx%d n=%d HudLegacy=%d: %s" % (
        r["why"], r["canvas"][0], r["canvas"][1], r["n"], r["hudlegacy"],
        " / ".join("%s(%d,%d,%dx%d)" % (n, x, y, w, h) for n, x, y, w, h in r["named"])
        or "（HUD 要素なし）")


def mask(rects, sw, sh, scale=1.0, pad=2):
    """縮小格子 (sw×sh) 上の除外マスク（True = HUD）。scale = 元画像 px / 格子 1 目盛り。"""
    m = [[False] * sw for _ in range(sh)]
    for (x, y, w, h) in rects:
        x0 = max(0, int((x - pad) / scale))
        y0 = max(0, int((y - pad) / scale))
        x1 = min(sw - 1, int((x + w + pad) / scale))
        y1 = min(sh - 1, int((y + h + pad) / scale))
        for yy in range(y0, y1 + 1):
            row = m[yy]
            for xx in range(x0, x1 + 1):
                row[xx] = True
    return m
