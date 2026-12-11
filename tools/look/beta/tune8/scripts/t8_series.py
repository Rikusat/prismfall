# -*- coding: utf-8 -*-
"""tune8 3 回目: 速さの時間の流れを、ランのログから取り出す（読むだけ）。

  py -3 -X utf8 tools/look/beta/tune8/scripts/t8_series.py <ue.log> [--dump]

  区間 = 台本の行（[CC-ROLE-SCRIPT] 打つ: xgear.CCProtoKeys …）で切る。時刻 = ログの行の頭の時刻（ミリ秒）。
  Space の区間ごとに: 上限（記録の行の「上限」）・上限に着いた秒（速さ ≥ 上限 − 0.05 の最初の行）・最高速・着いた後の速さの下と上・周期の加速が入った時刻（[CC-PROTO-PULSE] の行）・
  壁に当たった数（[CC-PROTO-HIT]）。同じ区間の前に打たれた組と周期の口（xgear.CCProtoSet・xgear.CCProtoPeriod）を名札にする。
"""
import io
import re
import sys

TS = re.compile(r"^\[(\d+)\.(\d+)\.(\d+)-(\d+)\.(\d+)\.(\d+):(\d+)\]")
RS = re.compile(r"\[CC-ROLE-SCRIPT\] t=[0-9.]+ 試合 ([0-9.]+) 打つ: (.*)")
RP = re.compile(r"\[CC-PROTO\] 速さ ([\-0-9.]+) m/s（前後 ([\-0-9.]+)・横 ([\-0-9.]+)）.*押す力 ([\-0-9.]+) m/s²・上限 ([\-0-9.]+)")
RU = re.compile(r"\[CC-PROTO-PULSE\] n=(\d+)")
RH = re.compile(r"\[CC-PROTO-HIT\]")


def stamp(l):
    m = TS.match(l)
    return None if not m else int(m.group(4)) * 3600 + int(m.group(5)) * 60 + int(m.group(6)) + int(m.group(7)) / 1000.0


def read(p):
    segs, cur = [], None
    st = {"set": "既定", "per": "既定"}
    for l in io.open(p, encoding="utf-8", errors="replace"):
        t = stamp(l)
        if t is None:
            continue
        m = RS.search(l)
        if m:
            cmd = m.group(2).strip()
            if cmd.startswith("xgear.CCProtoSet "):
                st["set"] = cmd.split()[-1]
            elif cmd.startswith("xgear.CCProtoPeriod "):
                st["per"] = cmd.split()[-1]
            elif cmd.startswith("xgear.CCProtoKeys"):
                keys = cmd[len("xgear.CCProtoKeys"):].strip() or "無操作"
                cur = {"keys": keys, "t0": t, "set": st["set"], "per": st["per"], "v": [], "pulse": [], "hits": 0, "cap": 0.0}
                segs.append(cur)
            continue
        if cur is None:
            continue
        m = RP.search(l)
        if m:
            cur["v"].append((t - cur["t0"], float(m.group(1)), float(m.group(4))))
            cur["cap"] = float(m.group(5)) or cur["cap"]
            continue
        if RU.search(l):
            cur["pulse"].append(t - cur["t0"])
        elif RH.search(l):
            cur["hits"] += 1
    return segs


def summary(s):
    v = s["v"]
    if not v:
        return None
    cap = s["cap"]
    tcap = next((t for (t, sp, _a) in v if cap > 0 and sp >= cap - 0.05), None)
    after = [sp for (t, sp, _a) in v if tcap is not None and t >= tcap + 0.3]
    return {"n": len(v), "dur": v[-1][0], "cap": cap, "tcap": tcap, "vmax": max(sp for (_t, sp, _a) in v), "lo": min(after) if after else None, "hi": max(after) if after else None,
            "last": v[-1][1], "pulse": s["pulse"], "hits": s["hits"]}


def main():
    p = sys.argv[1]
    for s in read(p):
        r = summary(s)
        if not r or r["dur"] < 1.0:
            continue
        print("組 %s・周期 %s・キー [%s] %.1f 秒: 最高速 %.2f・最後 %.2f m/s ｜ 上限 %.2f に着いた %s ｜ 着いた後 %s ｜ 周期の加速 %d 回（%s）｜ 当たり %d" % (
            s["set"], s["per"], s["keys"], r["dur"], r["vmax"], r["last"], r["cap"], ("%.2f 秒" % r["tcap"]) if r["tcap"] is not None else "—",
            ("%.2f〜%.2f" % (r["lo"], r["hi"])) if r["lo"] is not None else "—", len(r["pulse"]), " ".join("%.1f" % x for x in r["pulse"][:6]), r["hits"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
