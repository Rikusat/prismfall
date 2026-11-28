# -*- coding: utf-8 -*-
"""音の第 3 段: RUNBOOK の BF 群の「聴く順」の表を、設計の聴く順（cc_sfx_specs3.json の listen_first = xgear.CCSoundAB 6 と同じ）から作る。

  py -3 -X utf8 tools/audio/xgear_sfx_runbook3.py [--md tools/look/beta/sfx3/final/listen_order.md]
  🔴 番号は UE の聴き比べ 6 の番号と同じ（listen_first の並び = 名前の表の LISTEN3 = 生成物）。手で番号を書かない（ずれる）。
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

NOTE = {
    "cap_lost": "重く沈む・撃ち合いの中でも埋もれないか（大事な音）",
    "hit_taken": "胴に来る重い衝撃・撃たれ続けてもうるさくないか", "killed": "とどめの割れ → 低く沈む", "impact": "床を走る重い衝撃", "anchor_field": "重い鉄の格子",
    "ray_warn": "上がっていく前触れ・落ちる時刻が読めるか", "ray_land": "落雷の割れ + 光", "mirage": "沈む + 澄んだ鳴り", "recovery_field": "包む光",
    "bridge_fall": "石の塊が動き出す（重く低い）", "bridge_creak": "倒れている 20 秒の軋み（石と鉄の継ぎ手）・うるさくないか", "bridge_land": "地を打って止まる", "bridge": "5:00 の知らせ（重い石の合図）",
    "cap_tick": "制圧の刻み（10% ごとに少し上がる）", "cap_taken": "締まって明るく上がる", "cap_neutral": "色が抜ける（勝ちでも負けでもない）",
    "countdown": "重い機械の錠と鐘（1 秒ごと）", "endgame_warn": "重い機体の鐘（おもちゃのチャイムでない）", "overtime": "段が上がる打ち", "match_end": "闘技場の扉が閉じる 1 打",
    "win": "鐘が 3 段上がる", "lose": "鐘が 3 段沈む", "draw": "同じ高さで 2 打（動かない）", "respawn": "装甲が立ち上がる", "ult_ready": "結晶の階段が上がる",
    "amb_morning": "朝 = 澄んだ風と遠い鳥", "amb_day": "昼 = 明るい高い風（刺さらないか）", "amb_sunset": "夕焼け = 低く暖かい風・遠い雷", "amb_night": "夜 = 冷えた静けさと結晶のきらめき",
    "amb_wind": "雲海の風（4 つの空の下にずっと）", "amb_crystal": "遠い結晶が風で鳴る（まばら）", "lantern_on": "灯が点く柔らかい唸り", "lantern_loop": "灯のそばの温かい唸り",
    "ui_move": "なぞる（ガラスの盤）", "confirm": "決める（澄んで明るい）", "ui_back": "戻る（暗く柔らかい）", "ui_tick": "値（目盛りの爪）", "ui_open": "開く（板が滑る）", "ui_deny": "使えない（押し返す 2 打）",
    "stunned": "麻痺", "sealed": "封印", "slowed": "減速", "armor_broken": "装甲の割れ", "tracked": "覗かれている", "fly_low": "飛ぶ力が尽きる",
    "barrier_off": "バリアが切れる（入りより暗く）", "scope_out": "スコープが切れる", "cloak_off": "透明が切れる", "fly_down": "着地", "fly_loop": "飛んでいる間", "boost": "ブーストの噴き",
    "crystal_break": "壁の節が割れる（澄んだ硬い割れ）", "wall_fade": "壁がほどけて消える", "decoy_pop": "分身が割れる",
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--md", default=os.path.join(ROOT, "tools", "look", "beta", "sfx3", "final", "listen_order.md"))
    a = ap.parse_args()
    d3 = json.load(open(os.path.join(ROOT, "data", "audio", "cc_sfx_specs3.json"), encoding="utf-8"))
    s1 = {s["name"] for s in json.load(open(os.path.join(ROOT, "data", "audio", "cc_sfx_specs.json"), encoding="utf-8"))["sounds"]}
    s2 = {s["name"] for s in json.load(open(os.path.join(ROOT, "data", "audio", "cc_sfx_specs2.json"), encoding="utf-8"))["sounds"]}
    by = {s["name"]: s for s in d3["sounds"]}
    L = ["| 順 | 名前 | 日本語の名 | 先に鳴る音（第 2 段の口）| 聴く所 |", "|---:|---|---|---|---|"]
    for i, n in enumerate(d3["listen_first"], 1):
        s = by[n]
        prev = "第 2 段の音" if n in s2 else ("第 1 段の音（作り直していなかった）" if n in s1 else "無し（第 3 段で初めて鳴る）")
        L.append("| %d | `%s` | %s | %s | %s%s |" % (i, n, s.get("label", n), prev, NOTE.get(n, "第 2 段から練った音"), "（ループ = 5 秒ずつ）" if s.get("loop") else ""))
    os.makedirs(os.path.dirname(os.path.abspath(a.md)), exist_ok=True)
    open(a.md, "w", encoding="utf-8", newline="\n").write("\n".join(L) + "\n")
    print("[SFX3-RUNBOOK] 聴く順 %d 個 → %s" % (len(d3["listen_first"]), os.path.relpath(a.md, ROOT)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
