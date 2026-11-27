# -*- coding: utf-8 -*-
"""今の仮の音 33 個の棚卸しの表（名前・どこで鳴るか・長さ・大きさ）を、測った CSV から作る。

- 測った数 = tools/look/beta/sfx/old_measure.csv（xgear_sfx_measure.py の出力）= 手で写さない。
- 「どこで鳴るか」= 呼び出し元のコードを読んで書いた（XGearCCHUD.cpp TickSounds / XGearCCCombatView.cpp AddShot / XGearCCGameMode.cpp 導線）。

使い方: py -3 -X utf8 tools/audio/xgear_sfx_inventory.py [--csv ...] [--md 出力]
"""
import argparse
import csv
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = os.path.join(ROOT, "tools", "ue", "cpp_src", "XGear", "XGearCCSound.cpp")

WHERE = {
    "shot_assault": "自機の主射撃（アサルト）を撃つたび。人が操る手元の機体だけ（bot・他の機体・分身の弾は鳴らない）",
    "shot_defender": "同じ（ディフェンダー）",
    "shot_support": "同じ（サポート）",
    "shot_operator": "同じ（オペレーター）",
    "shot_jammer": "同じ（ジャマー）",
    "hit_dealt": "自機の与ダメが増えた（0.06 秒に 1 回まで）",
    "hit_taken": "自機の HP が減った（0.08 秒に 1 回まで）",
    "kill": "自機の撃破の数が増えた",
    "killed": "自機が倒れた",
    "crystal_grow": "自機のディフェンダーの Q（進む壁）と E（天蓋）を使った瞬間 = 🔴 2 つの技で使い回し",
    "crystal_break": "盤面のどの壁でも節が減った（敵味方どちらでも・距離に関わらず同じ大きさ）",
    "beam_repair": "自機のサポートの Q（リペア）と F（リカバリーフィールド）= 🔴 使い回し",
    "beam_stun": "自機のサポートの E（スタンビーム）",
    "stunned": "自機が麻痺した",
    "scan": "自機のオペレーターの Q（リコンスキャン）",
    "drone": "自機のオペレーターの E（追尾ドローン）",
    "decoy_out": "自機のジャマーの Q（影分身）と F（ミラージュ）= 🔴 使い回し",
    "decoy_pop": "味方の分身の数が減った",
    "sealed": "自機が封印された + 自機のジャマーの E（ジャミングパルス）= 🔴 使い回し（使った音と、掛けられた音が同じ）",
    "rush": "自機のアサルトの Q（突進の立ち上がり）",
    "impact": "自機のアサルトの F（ゲートインパクト）・E（破甲 × 0.7）・ディフェンダーの F（アンカー × 0.8）= 🔴 3 つの技で使い回し",
    "ray_warn": "自機のオペレーターの F（サテライトレイの前触れ）",
    "ray_land": "同じ F の着弾（前触れの 1.5 秒後）",
    "boost": "自機のブースト（使い始め・0.5 秒あける）",
    "cap_tick": "自チームがコアを制圧している間（進みの 10% ごと）",
    "cap_taken": "コアかサブ拠点を取った（サブは × 0.7）",
    "cap_lost": "コアかサブ拠点を取られた・中立になった（サブは × 0.7）",
    "endgame_warn": "終盤の 20 秒前（4:40）",
    "bridge": "可動橋が倒れ始めた（5:00）= 知らせ 1 回",
    "countdown": "出撃の秒読み 5〜1（毎秒）+ 始まり（× 1.3）",
    "win": "勝ち",
    "lose": "負け（🔴 引き分けもこの音を × 0.6）",
    "confirm": "画面の決定（🔴 戻る × 0.6・設定の値 × 0.5・bot の強さ = 1 つの音を音量違いで使い回し）",
}


def labels():
    t = open(SRC, encoding="utf-8").read()
    s = t.index("const FRecipe GR[] = {")
    e = t.index("};", s)
    out = []
    for m in re.finditer(r'TEXT\("([a-z0-9_]+)"\),\s*TEXT\("([^"]*)"\),\s*(\d+)', t[s:e]):
        out.append((m.group(1), m.group(2), int(m.group(3))))
    return out


def f1(v):
    try:
        return f"{float(v):.1f}"
    except (TypeError, ValueError):
        return "—"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", default=os.path.join(ROOT, "tools", "look", "beta", "sfx", "old_measure.csv"))
    ap.add_argument("--md")
    a = ap.parse_args()
    meas = {r["name"]: r for r in csv.DictReader(open(a.csv, encoding="utf-8"))}
    lines = ["| # | 名前 | 日本語の名 | 種類 | どこで鳴るか | 長さ ms | 最大 dBFS | 大きさ LUFS(K) | 尻 dBFS |",
             "|---:|---|---|---|---|---:|---:|---:|---:|"]
    for i, (nm, lb, cat) in enumerate(labels()):
        m = meas.get(nm, {})
        lines.append(f"| {i + 1} | `{nm}` | {lb} | {'知らせ' if cat == 1 else '効果'} | {WHERE.get(nm, '?')} | {f1(m.get('len_ms'))} | {f1(m.get('peak_db'))} | {f1(m.get('lufs_k'))} | {f1(m.get('tail_db'))} |")
    out = "\n".join(lines)
    if a.md:
        open(a.md, "w", encoding="utf-8").write(out + "\n")
    print(out)
    missing = [n for n, _, _ in labels() if n not in WHERE or n not in meas]
    print(f"\n[SFX-INV] 行 {len(labels())}・どこで鳴るかが無い / 測っていない {len(missing)} {missing}")
    return 0 if not missing else 1


if __name__ == "__main__":
    sys.exit(main())
