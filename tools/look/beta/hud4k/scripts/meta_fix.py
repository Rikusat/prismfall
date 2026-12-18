# -*- coding: utf-8 -*-
"""HUD4k: 画素の基準の meta の「組の説明」を、登録し直した事に合わせる（--register --only は場面の欄だけを書き、組の欄 = 登録の時刻・ビルド・撮りの命令 を書かない）。
枚・覆い・許容・場面の欄は触らない。前の組の欄は prev に残す。"""
import datetime
import io
import json
import sys

sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools")
import xgear_cc_hudfreeze as hf   # noqa: E402

NOTE = "build_k3 = 34f6a8de（HUD4k・部品 v3.3.1・撮るコマのずらしの番号 TSR 3・陰 1 をそろえた）・Ric 2026-12-19 01:56 の確認部屋の合格（BP190〜193・195・196）・20 場面を場面ごとに登録し直した（覆いは前のまま）"
metas = [hf.META, hf.META_REPO]
m = json.load(io.open(hf.META, encoding="utf-8"))
now = datetime.datetime.now().isoformat(timespec="seconds")
for g in ("day", "night", "resp"):
    sc = [v for k, v in m["scenes"].items() if k.startswith(g + "/")]
    assert sc and all("reregistered" in v for v in sc), g
    prev = dict(m["group_info"].get(g, {}))
    prev.pop("prev", None)
    m["group_info"][g] = {"registered": max(v["reregistered"]["at"] for v in sc), "build": NOTE, "git": sc[0]["reregistered"]["git"], "prev": prev}
    m["groups"][g] = hf.exec_line(g)
m["meta_fixed"] = now
for p in metas:
    io.open(p, "w", encoding="utf-8", newline="\n").write(json.dumps(m, ensure_ascii=False, indent=1) + "\n")
print("ok", [m["group_info"][g]["registered"] for g in ("day", "night", "resp")], "CCShotJitter" in m["groups"]["day"])
