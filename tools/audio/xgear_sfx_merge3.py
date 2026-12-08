# -*- coding: utf-8 -*-
"""音の第 3 段の設計を 1 つにまとめる = data/audio/specs3_parts/*.json（群ごとの候補と pick）→ data/audio/cc_sfx_specs3.json。

- 残りの音（第 1 段のまま 42 個）= 出来事・頭・溜め・距離・同時の数・言葉・種類・大事さ・ループ（KEEP1）は第 1 段の行（cc_sfx_specs.json）のまま。
- 芯の音を練る物（群 core3）= 第 2 段の行（cc_sfx_specs2.json）が土台（KEEP2）。
- 新しい出来事 4 つ（橋の軋み・中立に戻る・雲海の風・結晶の鳴り）= この道具の NEW3 が欄を持つ。
- 断片が書く物（FROM_PART）= 候補・pick・target_lufs・lpf_hz・len_ms・rate_hz・jitter・variants・loop_sec・pick_why・open。
- 🔴 C++ は第 1 段（芯は第 2 段）の鳴らし方の骨組み（SAME_KEYS）で鳴らす = 断片が骨組みを変えたら止める（黙って片方を捨てない）。
- 根の sky_mix = 空の時刻の重ね替え（UE と判定の道具が同じ数を使う = tools/audio/xgear_sfx_cpp.py が C++ に写す）。
使い方:
  py -3 -X utf8 tools/audio/xgear_sfx_merge3.py [--strict]
  py -3 -X utf8 tools/audio/xgear_sfx_merge3.py --skeleton     断片がまだ無い群に、欄だけの断片（cands 空）を書く（設計役の出発点）
"""
import argparse
import glob
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
S1 = os.path.join(ROOT, "data", "audio", "cc_sfx_specs.json")
S2 = os.path.join(ROOT, "data", "audio", "cc_sfx_specs2.json")
PARTS = os.path.join(ROOT, "data", "audio", "specs3_parts")
OUT = os.path.join(ROOT, "data", "audio", "cc_sfx_specs3.json")

GROUPS = {
    "bridge": ["bridge_fall", "bridge_creak", "bridge_land", "bridge", "crystal_break", "wall_fade", "decoy_pop", "lantern_on"],
    "capnote": ["cap_tick", "cap_taken", "cap_lost", "cap_neutral", "endgame_warn", "overtime", "respawn", "ult_ready"],
    "result_hud": ["countdown", "match_end", "win", "lose", "draw", "ui_move", "confirm", "ui_back", "ui_tick", "ui_open", "ui_deny"],
    "state": ["stunned", "sealed", "slowed", "armor_broken", "tracked", "fly_low", "barrier_off", "scope_out", "cloak_off", "fly_down", "boost"],
    "amb": ["amb_morning", "amb_day", "amb_sunset", "amb_night", "amb_wind", "amb_crystal", "lantern_loop", "fly_loop"],
}
# 聴く順（聴き比べ xgear.CCSoundAB 6・聴く用のフォルダ）= 影響度の高い音から
ORDER = (["cap_lost"]
         + ["hit_taken", "killed", "impact", "anchor_field", "ray_warn", "ray_land", "mirage", "recovery_field"]
         + ["bridge_fall", "bridge_creak", "bridge_land", "bridge", "cap_tick", "cap_taken", "cap_neutral",
            "countdown", "endgame_warn", "overtime", "match_end", "win", "lose", "draw", "respawn", "ult_ready",
            "amb_morning", "amb_day", "amb_sunset", "amb_night", "amb_wind", "amb_crystal", "lantern_on", "lantern_loop",
            "ui_move", "confirm", "ui_back", "ui_tick", "ui_open", "ui_deny",
            "stunned", "sealed", "slowed", "armor_broken", "tracked", "fly_low",
            "barrier_off", "scope_out", "cloak_off", "fly_down", "fly_loop", "boost", "crystal_break", "wall_fade", "decoy_pop"]
         + ["shot_assault", "shot_spin_assault", "shot_tail_assault", "shot_defender", "shot_support", "shot_spin_support", "shot_tail_support",
            "shot_operator", "shot_jammer", "decoy_shot", "hit_dealt", "hit_surface", "kill",
            "rush", "armor_break", "wall_push", "crystal_grow", "canopy", "jam_pulse", "decoy_out",
            "beam_repair", "beam_stun", "scan", "drone", "scope_in", "barrier_on", "road", "fly_up", "cloak_on"]
         # 🔴 機体とスキルの調整・段 3（docs/78 §5z-15・§5z-17・Ric 2026-12-08）= 新しい出来事 8 つ（末尾 = 前の行の並びと添字を変えない）
         + ["shot_shotgun", "panel_place", "panel_boost", "barrage_warn", "barrage_land", "decoy_scout", "fly_shift_down", "fly_shift_up"])
NEW3 = {
    "bridge_creak": {"label": "可動橋が倒れている間の軋み（橋ごと・距離）", "cat": 0, "group": "world", "pri": 3, "head_ms": 0, "windup_ms": 0, "len_ms": 900,
                     "event": "可動橋が倒れている 20 秒（BridgeUpFrac が 1 → 0）に橋ごとに一発ずつ（間 0.9〜2.5 秒 = 倒れる速さで詰まる・音の専用の乱数・橋の上の 0.2〜0.8 の所から）",
                     "world": {"near_m": 15, "far_m": 220}, "jitter": {"pitch_pct": 4, "vol_db": 2.0}, "max_conc": 4, "lang": "stone", "target_lufs": -26, "lpf_hz": 8000},
    "cap_neutral": {"label": "拠点が中立に戻った（どちらの持ち物でもない）", "cat": 1, "group": "cap", "pri": 2, "head_ms": 0, "windup_ms": 0, "len_ms": 650,
                    "event": "相手の側の拠点の持ち主が −1（中立）になった（相手の色が抜けた・コア 0.85・サブ 0.7）。自分の側 → 中立は「取られた」の音（大事な音）。切り替え = xgear.CCSfxCapNeutral（1 = 今・2 = どちらの側から戻っても中立の音・0 = 第 2 段 = 相手の側 → 中立は鳴らさない）",
                    "jitter": {"pitch_pct": 0, "vol_db": 0.0}, "max_conc": 2, "lang": "none", "target_lufs": -20, "lpf_hz": 10000},
    "amb_wind": {"label": "雲海の風（4 つの空の下に続く 1 本）", "cat": 0, "group": "amb", "pri": 5, "head_ms": 0, "windup_ms": 0, "loop": True,
                 "event": "ずっと続くループ（大きさ = 空の時刻の重み sky_mix.wind_keys・0.4 秒でなめらかに・環境の口 xgear.CCSfxAmb）",
                 "jitter": {"pitch_pct": 0, "vol_db": 0.0}, "max_conc": 1, "lang": "none", "target_lufs": -40, "lpf_hz": 9000},
    # 🔴 機体とスキルの調整・段 3（docs/78 §5z-15・§5z-17）
    "shot_shotgun": {"label": "主射撃（ディフェンダー・重散弾）", "cat": 0, "group": "shot", "pri": 3, "head_ms": 0, "windup_ms": 0, "len_ms": 430, "rate_hz": 1.1,
                     "event": "自機の主射撃の 1 回が出た（重散弾 = 9 粒・0.9 秒おき・xgear.CCTune のビット 1 の間は重砲の音の代わり）",
                     "jitter": {"pitch_pct": 3, "vol_db": 0.8}, "max_conc": 2, "lang": "none", "target_lufs": -22.0, "lpf_hz": 9000},
    "panel_place": {"label": "加速パネルを置いた（サポート Q・距離）", "cat": 0, "group": "skill", "pri": 2, "head_ms": 0, "windup_ms": 0, "len_ms": 620,
                    "event": "加速パネル（区画の種類 7）が増えた（置いた所から・自分で置いた時も同じ音）",
                    "world": {"near_m": 6, "far_m": 60}, "jitter": {"pitch_pct": 2, "vol_db": 0.5}, "max_conc": 2, "lang": "crystal", "target_lufs": -22, "lpf_hz": 10000},
    "panel_boost": {"label": "加速パネルを踏んだ = 加速の入り（距離）", "cat": 0, "group": "move", "pri": 3, "head_ms": 0, "windup_ms": 0, "len_ms": 600,
                    "event": "機体の旗 32（加速パネルの加速中）が立った（自機 = 2D・ほかの機体 = その位置から）",
                    "world": {"near_m": 6, "far_m": 60}, "jitter": {"pitch_pct": 3, "vol_db": 0.8}, "max_conc": 3, "lang": "energy", "target_lufs": -23, "lpf_hz": 9000},
    "barrage_warn": {"label": "衛星攻撃の予告（2 秒・距離）", "cat": 0, "group": "ult", "pri": 1, "head_ms": 0, "windup_ms": 2000, "len_ms": 1980,
                     "event": "衛星攻撃の予告の輪（区画 4・StartTime > 0・予告 2.0 秒）が出た（1 回の奥の手で 16 個 = 1.2 秒に 1 回まで・輪の位置から・終わりで着弾）",
                     "world": {"near_m": 10, "far_m": 100}, "jitter": {"pitch_pct": 0, "vol_db": 0.0}, "max_conc": 2, "lang": "none", "target_lufs": -17, "lpf_hz": 7500,
                     "len_exception": "コードの予告 2.0 秒（Tune::Barrage2WindupSec）= 予告の長さはコードに合わせる"},
    "barrage_land": {"label": "衛星攻撃の着弾（距離・16 発が続く）", "cat": 0, "group": "ult", "pri": 1, "head_ms": 0, "windup_ms": 0, "len_ms": 700,
                     "event": "衛星攻撃の予告の輪の EndTime（着弾・0.15 秒おきに 16 発 = 同時に 4 つまで）",
                     "world": {"near_m": 10, "far_m": 100}, "jitter": {"pitch_pct": 3, "vol_db": 1.0}, "max_conc": 4, "lang": "none", "target_lufs": -17, "lpf_hz": 8000},
    "decoy_scout": {"label": "巡回する分身が探っている（味方にだけ・距離）", "cat": 0, "group": "skill", "pri": 3, "head_ms": 0, "windup_ms": 0, "len_ms": 320,
                    "event": "味方の分身（味方だけに届く分身の一覧）が生まれてから 0.9 秒ごと（足元の輪と同じ刻み・相手の画面では鳴らない）",
                    "world": {"near_m": 4, "far_m": 40}, "jitter": {"pitch_pct": 4, "vol_db": 1.0}, "max_conc": 2, "lang": "energy", "target_lufs": -30, "lpf_hz": 9000},
    "fly_shift_down": {"label": "飛行が低空へ切り替わった（距離）", "cat": 0, "group": "state", "pri": 2, "head_ms": 0, "windup_ms": 0, "len_ms": 480,
                       "event": "飛んでいる機体の高さが 高空（床 + 12 m）→ 低空（床 + 4 m）へ切り替わった（コアから 85〜97 m の帯を内へ）",
                       "world": {"near_m": 8, "far_m": 80}, "jitter": {"pitch_pct": 2, "vol_db": 0.5}, "max_conc": 2, "lang": "energy", "target_lufs": -24, "lpf_hz": 8000},
    "fly_shift_up": {"label": "飛行が高空へ切り替わった（距離）", "cat": 0, "group": "state", "pri": 2, "head_ms": 0, "windup_ms": 0, "len_ms": 480,
                     "event": "飛んでいる機体の高さが 低空 → 高空へ切り替わった（帯を外へ）",
                     "world": {"near_m": 8, "far_m": 80}, "jitter": {"pitch_pct": 2, "vol_db": 0.5}, "max_conc": 2, "lang": "energy", "target_lufs": -24, "lpf_hz": 8000},
    "amb_crystal": {"label": "結晶の鳴り（まばらな一発）", "cat": 0, "group": "amb", "pri": 5, "head_ms": 0, "windup_ms": 0, "len_ms": 1400,
                    "event": "環境の粒 = sky_mix.crystal_every_s 秒ごと（音の専用の乱数）に 1 回・2D・大きさ = 空の時刻の重み sky_mix.crystal_gain_keys・環境の口 xgear.CCSfxAmb",
                    "jitter": {"pitch_pct": 6, "vol_db": 2.0}, "max_conc": 2, "lang": "crystal", "target_lufs": -34, "lpf_hz": 12000},
}
SKY_MIX = {"equal_power": True,
           "wind_keys": [[0, 0.80], [90, 1.0], [180, 0.90], [300, 0.70]],
           "crystal_every_s": [7, 16],
           "crystal_gain_keys": [[0, 0.60], [90, 0.50], [180, 0.80], [300, 1.0]],
           "doc": "UE の TickLoops と同じ数（tools/audio/xgear_sfx_cpp.py が C++ に写す）: equal_power = 4 つの空の重ね替えを等しい力で（重み w → 大きさ √w = 真ん中で沈まない・基準 v3 L8）/ "
                  "wind_keys = 雲海の風の大きさ（空の時刻 秒 → 倍率・直線でつなぐ）/ crystal_every_s = 結晶の鳴りの間（最短・最長 秒・音の専用の乱数）/ crystal_gain_keys = 結晶の鳴りの大きさ"}
KEEP1 = ["label", "cat", "group", "pri", "event", "head_ms", "windup_ms", "pre_ms", "len_ms", "rate_hz", "world", "jitter", "max_conc", "lang", "old_as", "loop", "len_exception", "target_lufs", "lpf_hz"]
KEEP2 = KEEP1 + ["stage1", "variants", "cands", "pick", "pick_why"]
FROM_PART = ["label", "target_lufs", "lpf_hz", "len_ms", "rate_hz", "jitter", "variants", "pick", "cands", "pick_why", "open", "loop_sec", "intent"]
SAME_KEYS = ("cat", "pri", "head_ms", "world", "max_conc", "loop")


def base_row(n, by1, by2):
    if n in NEW3:
        r = dict(NEW3[n])
        r["stage"] = "new3"
    elif n in by2:
        r = {k: by2[n][k] for k in KEEP2 if k in by2[n]}
        r["stage"] = "core"
    else:
        r = {k: by1[n][k] for k in KEEP1 if k in by1[n]}
        r["stage"] = "rest"
    r["name"] = n
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--strict", action="store_true")
    ap.add_argument("--skeleton", action="store_true")
    a = ap.parse_args()
    for _s in (sys.stdout, sys.stderr):
        try:
            _s.reconfigure(encoding="utf-8", errors="replace")
        except Exception:  # noqa: BLE001
            pass
    d1 = json.load(open(S1, encoding="utf-8"))
    d2 = json.load(open(S2, encoding="utf-8"))
    by1 = {s["name"]: s for s in d1["sounds"]}
    by2 = {s["name"]: s for s in d2["sounds"]}
    os.makedirs(PARTS, exist_ok=True)
    if a.skeleton:
        for g, ns in GROUPS.items():
            p = os.path.join(PARTS, g + ".json")
            if os.path.isfile(p):
                print("… 在る（触らない）: %s" % os.path.relpath(p, ROOT))
                continue
            rows = []
            for n in ns:
                r = base_row(n, by1, by2)
                r.pop("stage", None)
                r.update({"variants": 1, "pick": None, "cands": {}, "pick_why": "", "open": ""})
                if r.get("loop"):
                    r["loop_sec"] = 30 if n.startswith("amb_") else 8
                rows.append(r)
            json.dump({"group": g, "sounds": rows}, open(p, "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
            print("✅ 書いた: %s（%d 音）" % (os.path.relpath(p, ROOT), len(rows)))
        return 0
    parts = {}
    for p in sorted(glob.glob(os.path.join(PARTS, "*.json"))):
        try:
            d = json.load(open(p, encoding="utf-8"))
        except Exception as e:  # noqa: BLE001
            print("🔴 読めない断片: %s（%s）" % (os.path.basename(p), e))
            return 1
        for s in d.get("sounds", []):
            if s["name"] in parts:
                print("🔴 同じ名前が 2 つの断片に在る: %s" % s["name"])
                return 1
            parts[s["name"]] = (os.path.basename(p), s)
    extra = sorted(set(parts) - set(ORDER))
    if extra:
        print("🔴 断片に、第 3 段の一覧に無い名前: %s" % extra)
        return 1
    out, miss, bad = [], [], []
    for n in ORDER:
        if n not in parts:
            continue   # 第 3 段で触らない音（芯の残り）= 第 2 段のまま（載せない）
        src, s = parts[n]
        row = base_row(n, by1, by2)
        for k in FROM_PART:
            if k in s and s[k] not in (None, "") and not (k == "cands" and not s[k]):
                row[k] = s[k]
        if s.get("event3"):
            # 🔴 出来事の文の書き換え（UE の割り当てを変えた時だけ・断片の "event3"）。"event" は土台のまま（断片の "event" は写しなので読まない）
            #    = 批評 第 1 ラウンドの直し 1（自分の側 → 中立 = 取られた）の文が材料に届かなかった（events.md が前の割り当てのまま = 気づいた）
            row["event"] = s["event3"]
        for k in SAME_KEYS:   # 骨組みを断片が変えていないか
            if k in s and (s.get(k) or None) != (row.get(k) or None):
                bad.append("%s.%s（断片 %s ↔ 土台 %s）" % (n, k, s.get(k), row.get(k)))
        row["part"] = src
        row["stage1"] = n in by1
        row["stage2"] = n in by2
        if not row.get("cands") or not row.get("pick") or row["pick"] not in row["cands"]:
            miss.append(n)
            row.setdefault("cands", {})
            row["pick"] = row.get("pick") if row.get("pick") in (row.get("cands") or {}) else None
        row.setdefault("variants", 1)
        out.append(row)
    if bad:
        print("🔴 鳴らし方の骨組みを断片が変えた: %s（C++ は第 1 段〔芯は第 2 段〕の骨組みで鳴らす）" % "・".join(bad))
        return 1
    D = {"version": 1,
         "doc": "音の第 3 段（docs/78 §5z-5・Ric 2026-11-29）= 残りの音 46 個 + 芯の練り直しの設計。生成物（tools/audio/xgear_sfx_merge3.py が specs3_parts/*.json と第 1 段・第 2 段の出来事の欄から作る・手で直さない = 直すのは断片）。"
                "書き出し = tools/audio/xgear_sfx_render3.py・判定 = xgear_sfx_judge3.py・基準 = tools/look/beta/sfx3/CRITERIA3.md。第 1 段・第 2 段の設計は上書きしない。",
         "important": d1["important"], "listen_first": [r["name"] for r in out], "sky_mix": SKY_MIX, "sounds": out}
    json.dump(D, open(OUT, "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
    print("[SFX3-MERGE] %s %s（音 %d・候補と pick が在る %d・まだ無い %d%s）" % ("✅" if not miss else ("🔴" if a.strict else "…"), os.path.relpath(OUT, ROOT), len(out), len(out) - len(miss), len(miss),
                                                                 (" = " + "・".join(miss)) if miss else ""))
    return 1 if (a.strict and miss) else 0


if __name__ == "__main__":
    sys.exit(main())
