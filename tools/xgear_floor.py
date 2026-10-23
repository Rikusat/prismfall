# -*- coding: utf-8 -*-
"""xgear_floor.py — 🔴 v129: ゲートの『雑音の床』の台帳を読む（docs/56 §5.7）。

🔴 床は**版の性質ではなく測定の性質**（Ric 裁定 v129）。
   毎回測り直さない。一度測って `data/gate_floors.json` に記録し、**定数として使う**。
   測り直すのは次の 2 つだけ:
     ① そのゲートの実装を変えたとき
     ② 測っている対象の実装を変えたとき

使い方（検査ツール側）:
    from xgear_floor import floor_of, fmt
    f = floor_of("hunt.nohunt_max")        # -> dict or None
    print(fmt("hunt.nohunt_max"))          # -> "床 198.47（v129 / 4 本）"

使い方（棚卸しの表示）:
    py -3 tools/xgear_floor.py
"""
import io
import json
import os
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:  # noqa: BLE001
    pass

PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                    "data", "gate_floors.json")
_CACHE = None


def _load():
    global _CACHE
    if _CACHE is None:
        try:
            _CACHE = json.loads(io.open(PATH, encoding="utf-8").read()).get("floors", {})
        except OSError:
            _CACHE = {}
    return _CACHE


def floor_of(key):
    return _load().get(key)


def fmt(key):
    """合格行へ差し込む 1 片。床が無ければ『床 —（未測定）』。"""
    e = floor_of(key)
    if not e:
        return "床 —（未測定）"
    m = e.get("measured") or {}
    n = m.get("samples")
    return "**床 %.3f**（%s / %s）" % (
        e["floor"], m.get("version", "?"), ("%s 本" % n) if n else m.get("how", "構造的"))


def weak(key):
    """🔴 検出力が無い（床がしきい値に近い / power < 3）ゲートか。

    報告に**明示する義務**があるもの（docs/56 §5.7）。
    """
    e = floor_of(key)
    if not e:
        return None
    p = e.get("power")
    pct = e.get("floor_pct_of_threshold")
    if p is not None and p < 3.0:
        return "検出力 %.1fx（陰性対照の変化 ÷ 床）= **低い**" % p
    if pct is not None and pct >= 30.0:
        return "床がしきい値の %.0f%% = **検出力が乏しい**" % pct
    return None


def main():
    fl = _load()
    if not fl:
        print("🔴 床の台帳が読めない: %s" % PATH)
        return 2
    print("=" * 104)
    print("[FLOOR] ゲートの雑音の床（docs/56 §5.7 / 🔴 床は測定の性質 = 一度測って定数化）")
    print("=" * 104)
    print("  %-22s %10s %10s %8s %9s  %s"
          % ("指標", "床", "しきい値", "床/閾", "検出力", "測定"))
    weakly = []
    for k in sorted(fl):
        e = fl[k]
        m = e.get("measured") or {}
        th = e.get("threshold")
        pct = e.get("floor_pct_of_threshold")
        p = e.get("power")
        w = weak(k)
        if w:
            weakly.append((k, w))
        print("  %s%-20s %10.3f %10s %7s %9s  %s/%s"
              % ("🔴 " if w else "   ", k, e["floor"],
                 ("%.3f" % th) if th is not None else "—",
                 ("%.0f%%" % pct) if pct is not None else "—",
                 ("%.1fx" % p) if p is not None else "🔴 無",
                 m.get("version", "?"), m.get("date", "?")))
    # 🔴 v130 §3: **検出力を出せない指標は「無い」と明示する**（docs/56 §5.8）。
    #   空欄にすると「測ったが良かった」と「そもそも測れていない」が区別できない。
    nopow = [(k, fl[k].get("power_note", "陰性対照が無い")) for k in sorted(fl)
             if fl[k].get("power") is None]
    if nopow:
        print("-" * 104)
        print("  🔴 **検出力を出せない指標（陰性対照が無い）= %d / %d**" % (len(nopow), len(fl)))
        for k, note in nopow:
            print("     %-22s %s" % (k, note))
    print("-" * 104)
    if weakly:
        print("  🔴 **検出力が乏しいゲート（報告に明示すること）**:")
        for k, w in weakly:
            print("     %-22s %s" % (k, w))
            print("        → %s" % fl[k].get("note", ""))
    else:
        print("  ✅ 検出力の乏しいゲートは無い")
    print("=" * 104)
    return 0


if __name__ == "__main__":
    sys.exit(main())
