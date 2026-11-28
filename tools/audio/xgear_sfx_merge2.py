# -*- coding: utf-8 -*-
"""音の第 2 段の設計を 1 つにまとめる = data/audio/specs2_parts/*.json（群ごとの候補と pick）+ 第 1 段の出来事の欄 → data/audio/cc_sfx_specs2.json。

- 出来事・頭・溜め・距離・同時の数・言葉（event・head_ms・windup_ms・pre_ms・world・max_conc・lang・cat・pri）= 第 1 段の行（data/audio/cc_sfx_specs.json）のまま。
  第 2 段で変える物 = 候補（cands）・pick・target_lufs・lpf_hz・len_ms・jitter・variants（断片が書く）。
- 第 2 段で初めて鳴る音（面の着弾・連射の始めと終わり）の出来事の欄はこの道具の NEW が持つ。
- 断片がまだ無い音 = cands 空のまま載せる（C++ の名前の表は作れる）。--strict = 37 個とも候補と pick が在ること。
使い方: py -3 -X utf8 tools/audio/xgear_sfx_merge2.py [--strict]
"""
import argparse
import glob
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
S1 = os.path.join(ROOT, "data", "audio", "cc_sfx_specs.json")
PARTS = os.path.join(ROOT, "data", "audio", "specs2_parts")
OUT = os.path.join(ROOT, "data", "audio", "cc_sfx_specs2.json")

# 聴く順 = 影響度の高い音から（大事な音 → 主射撃と連射の始め終わり → 着弾・撃破 → 技 → 右クリック）
ORDER = ["hit_taken", "killed", "impact", "anchor_field", "ray_warn", "ray_land", "mirage", "recovery_field",
         "shot_assault", "shot_spin_assault", "shot_tail_assault", "shot_defender", "shot_support", "shot_spin_support", "shot_tail_support",
         "shot_operator", "shot_jammer", "decoy_shot", "hit_dealt", "hit_surface", "kill",
         "rush", "armor_break", "wall_push", "crystal_grow", "canopy", "jam_pulse", "decoy_out",
         "beam_repair", "beam_stun", "scan", "drone", "scope_in", "barrier_on", "road", "fly_up", "cloak_on"]
NEW = {
    "hit_surface": {"label": "面に当たった", "cat": 0, "group": "hit", "pri": 3, "head_ms": 0, "windup_ms": 0, "len_ms": 220, "rate_hz": 8,
                    "event": "自機の見せ弾が面（床・壁・結晶）で止まった（手元の見え = CombatView の弾の筋・0.125 秒に 1 回まで・機体に当たった弾では鳴らない = 当てたの音がサーバーの当たりで鳴る）",
                    "world": {"near_m": 12, "far_m": 70}, "jitter": {"pitch_pct": 4, "vol_db": 1.5}, "max_conc": 3, "lang": "stone"},
    "shot_spin_assault": {"label": "撃ち始めの溜めの唸り（アサルト）", "cat": 0, "group": "shot", "pri": 3, "head_ms": 0, "windup_ms": 0, "len_ms": 300,
                          "event": "連射の 1 発目（前の自機の弾から 0.6 秒以上あいた）= 弾が出たのと同じ刻み（AddShot）。🔴 弾は待たせない = 音だけ",
                          "jitter": {"pitch_pct": 2, "vol_db": 0.5}, "max_conc": 1, "lang": "none"},
    "shot_spin_support": {"label": "撃ち始めの溜めの唸り（サポート）", "cat": 0, "group": "shot", "pri": 3, "head_ms": 0, "windup_ms": 0, "len_ms": 300,
                          "event": "同じ（サポート）", "jitter": {"pitch_pct": 2, "vol_db": 0.5}, "max_conc": 1, "lang": "none"},
    "shot_tail_assault": {"label": "撃ち終わりの放電の尾（アサルト）", "cat": 0, "group": "shot", "pri": 3, "head_ms": 0, "windup_ms": 0, "len_ms": 420,
                          "event": "3 発以上の連射の後、最後の弾から 1.6 発ぶんの間（アサルト 0.20 秒）撃っていない（手元の見え）",
                          "jitter": {"pitch_pct": 3, "vol_db": 1.0}, "max_conc": 1, "lang": "none"},
    "shot_tail_support": {"label": "撃ち終わりの放電の尾（サポート）", "cat": 0, "group": "shot", "pri": 3, "head_ms": 0, "windup_ms": 0, "len_ms": 420,
                          "event": "同じ（サポート 0.27 秒）", "jitter": {"pitch_pct": 3, "vol_db": 1.0}, "max_conc": 1, "lang": "none"},
}
KEEP1 = ["label", "cat", "group", "pri", "event", "head_ms", "windup_ms", "pre_ms", "len_ms", "rate_hz", "world", "jitter", "max_conc", "lang", "old_as", "loop", "len_exception"]
FROM_PART = ["label", "target_lufs", "lpf_hz", "len_ms", "rate_hz", "jitter", "variants", "pick", "cands", "pick_why", "open", "world"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--strict", action="store_true")
    a = ap.parse_args()
    for _s in (sys.stdout, sys.stderr):
        try:
            _s.reconfigure(encoding="utf-8", errors="replace")
        except Exception:  # noqa: BLE001
            pass
    d1 = json.load(open(S1, encoding="utf-8"))
    by1 = {s["name"]: s for s in d1["sounds"]}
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
        print("🔴 断片に、芯の音の一覧に無い名前: %s" % extra)
        return 1
    out, miss = [], []
    for n in ORDER:
        base = dict(NEW[n]) if n in NEW else {k: by1[n][k] for k in KEEP1 if k in by1[n]}
        row = {"name": n}
        row.update(base)
        row["stage1"] = n not in NEW   # 第 1 段にも在る音か（無い = 口 1・0 では鳴らさない）
        if n in parts:
            src, s = parts[n]
            for k in FROM_PART:
                if k in s:
                    row[k] = s[k]
            row["part"] = src
        if not row.get("cands") or not row.get("pick") or row["pick"] not in row["cands"]:
            miss.append(n)
            row.setdefault("cands", {})
            row.setdefault("pick", None)
        row.setdefault("variants", 1)
        if n.startswith("shot_spin_"):
            # 溜めの唸り = 上がり調子の音（CRITERIA2 E5）= 第 1 段の C2 の「溜めのある音」の枝で読む（山か終わりが溜めの長さ ± 50 ms）。🔴 コードの溜めは無い = 弾は待たせない = 音だけ
            row["windup_ms"] = int(row.get("len_ms", 300))
        out.append(row)
    D = {"version": 1,
         "doc": "音の第 2 段（docs/78 §5z-4・Ric 2026-11-28）= 芯の音 37 個の設計。生成物（tools/audio/xgear_sfx_merge2.py が specs2_parts/*.json と第 1 段の出来事の欄から作る・手で直さない = 直すのは断片）。"
                "書き出し = tools/audio/xgear_sfx_render2.py・判定 = xgear_sfx_judge2.py・基準 = tools/look/beta/sfx2/CRITERIA2.md。第 1 段（cc_sfx_specs.json）は上書きしない。",
         "important": d1["important"], "listen_first": ORDER, "sounds": out}
    json.dump(D, open(OUT, "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
    print("[SFX2-MERGE] %s %s（音 %d・候補と pick が在る %d・まだ無い %d%s）" % ("✅" if not miss else ("🔴" if a.strict else "…"), os.path.relpath(OUT, ROOT), len(out), len(out) - len(miss), len(miss),
                                                                 (" = " + "・".join(miss)) if miss else ""))
    return 1 if (a.strict and miss) else 0


if __name__ == "__main__":
    sys.exit(main())
