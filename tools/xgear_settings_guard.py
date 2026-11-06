# -*- coding: utf-8 -*-
"""xgear_settings_guard.py — 試験起動が UE の保存設定（GameUserSettings.ini）を書き換えないよう守る（C-2R §0）。

  使い方:
      from xgear_settings_guard import SettingsGuard
      with SettingsGuard("lookdev"):
          ...UE を起動して、終わるまで待つ...

  起動の前にファイルの中身（バイト列）を控え、終了の後に違えば元のバイト列へ戻す。
  何が変わったか（項目 前→後）を 1 行出す。変わらなければ「不変」を 1 行出す（= 守りが動いた証人）。

  🔴 なぜ要るか（C-2・docs/56 §5.120）: 実ウィンドウのラン（--windowed）は、終了時にビューポートの寸法を
     ResolutionSizeX/Y・LastUserConfirmedResolutionSizeX/Y へ書く（UE の GameEngine.cpp OnViewportResized → PreExit の SaveSettings）。
     以後、解像度を引数で渡さないランは全部その解像度で走った（58 本）。画面の外のランは今は引数で固定しているが、
     保存設定は Ric の環境の値なので、試験起動では変えない。
  🔴 Ric の普段の起動（ready の launch = 遊ぶための起動）には掛けない（そこで変えた設定は Ric のもの）。
"""
from __future__ import annotations

import os
import re

INI = r"C:\UE\XGear5\Saved\Config\WindowsEditor\GameUserSettings.ini"
STATS = {"n": 0, "restored": 0, "failed": 0}


def _read(path):
    try:
        with open(path, "rb") as fh:
            return fh.read()
    except OSError:
        return None


def _kv(data):
    out = {}
    if not data:
        return out
    sec = ""
    for line in data.decode("utf-8", "replace").splitlines():
        s = line.strip()
        if s.startswith("[") and s.endswith("]"):
            sec = s
            continue
        m = re.match(r"([^=;#][^=]*)=(.*)$", s)
        if m:
            out[(sec, m.group(1).strip())] = m.group(2).strip()
    return out


def describe_change(before, after):
    """変わった項目を「名前 前→後」で返す（項目の並びは名前順）。"""
    a, b = _kv(before), _kv(after)
    rows = []
    for k in sorted(set(a) | set(b), key=lambda x: (x[0], x[1])):
        if a.get(k) != b.get(k):
            rows.append("%s %s→%s" % (k[1], a.get(k, "(無)"), b.get(k, "(無)")))
    return rows


class SettingsGuard:
    def __init__(self, tag, ini=INI):
        self.tag = tag
        self.ini = ini
        self.before = None

    def __enter__(self):
        self.before = _read(self.ini)
        return self

    def __exit__(self, exc_type, exc, tb):
        after = _read(self.ini)
        STATS["n"] += 1
        if after == self.before:
            print("[SETTINGS-GUARD] %s: 保存設定は不変" % self.tag, flush=True)
            return False
        rows = describe_change(self.before, after)
        try:
            if self.before is None:
                os.remove(self.ini)
            else:
                with open(self.ini, "wb") as fh:
                    fh.write(self.before)
            ok = _read(self.ini) == self.before
        except OSError:
            ok = False
        STATS["restored" if ok else "failed"] += 1
        what = "・".join(rows[:6]) + ("ほか %d 項目" % (len(rows) - 6) if len(rows) > 6 else "") if rows else "項目は同じ・バイト列だけ違う"
        print("[SETTINGS-GUARD] %s: 🔴 UE が保存設定を書き換えた（%s）→ %s" % (
            self.tag, what, "元へ戻した（中身はラン前と一致）" if ok else "🔴 戻せなかった"), flush=True)
        return False
