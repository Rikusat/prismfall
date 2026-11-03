# -*- coding: utf-8 -*-
"""v193 §3: 試合中 HUD の**全数列挙**（docs/74 §2.5 の撤廃の前段）。

🔴 **消さない。数えるだけ。** 削除は Ric が列挙を見てから（v194）。

なぜ生成器にするか:
  手で書いた一覧は、次の版で要素が増えたときに**黙って古くなる**。
  ソースから引けるもの（関数名・行番号・呼び出しの有無）は機械で引き、
  判断の要るもの（画面位置の意味・何の情報を運ぶか・光で代替されているか）は
  **表として持ち、出典を併記**する。どちらがどちらかを混ぜない（§5.33）。

使い方:
  py -3 tools/xgear_hud_census.py
"""
from __future__ import annotations

import io
import os
import re
import sys

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HUD = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear", "XGearHUD.cpp")

# 🔴 ここは**判断**（ソースからは引けない）。出典を併記する。
#   「光で運ばれているか」= その情報が HUD 以外（機体の発光・実ライト・世界の見え）でも
#   読めるか。docs/74 §2.5 の撤廃可否を Ric が判断するための材料。
MEANING = {
    "DrawStatusPanel":   ("左上", "HP / RPM / evo 段 / スコア",
                          "△ 一部", "evo 段は機体の見た目で読める（docs/00 §5b R-3）。"
                                    "HP/RPM は光で運ばれていない"),
    "DrawSessionBar":    ("上中央", "残り時間 / 幕の進行",
                          "✗ なし", "時計は光にできない（§2.1 = 計器を狂わせない / 嘘にもできない）"),
    "DrawRadar":         ("右下", "周囲の機体・PE の方角",
                          "△ 一部", "ルナ = 1 位の位置（v188）/ 巣リング / PE の発光。"
                                    "ただし背後の情報は光では運べない"),
    "DrawRanking":       ("右上", "順位表（スコア）",
                          "△ 一部", "ルナ・マータが 1 位を示す（docs/72 §3）。2 位以下は不明"),
    "DrawActionBar":     ("下中央", "キルストリークの在庫 / キー",
                          "✗ なし", "在庫は光で運ばれていない"),
    "DrawWarnings":      ("中央", "警告（失速・捕捉・阻害）",
                          "△ 一部", "失速は機体の回転と音で読める。捕捉はルナの姿"),
    "DrawShotGauge":     ("右下", "射撃の残弾・回復（スピードメーター型）",
                          "✗ なし", "docs/36 §5 の要求でゲージ化した経緯がある"),
    "DrawCrosshair":     ("中央", "カーソル照準（弾の飛ぶ先）",
                          "✗ なし", "🔴 撤廃すると**狙えない**（docs/37 §1 = 全武器カーソルレイ）"),
    "DrawMarked":        ("中央上", "MARKED（王に狙われている）",
                          "✅ 代替済", "🔴 v188 で**既に止めている**（xgear.LunaMark 0）。"
                                     "情報はルナの姿が運ぶ = 撤廃の前例"),
    "DrawIdleFwd":       ("下", "アイドリング前進の到達",
                          "✗ なし", "v177 の検収用。製品の情報ではない"),
    "DrawCaptureBanner": ("中央", "捕獲の成立と得点",
                          "△ 一部", "バルーンの浮上と破裂で読める。得点の数値は HUD のみ"),
    "DrawPracticeBar":   ("左端", "確認部屋のボタン列",
                          "— 対象外", "🔴 確認部屋のみ（試合では描かれない）"),
    "DrawStore":         ("全画面", "ストア（B で開閉）",
                          "— 対象外", "docs/64 §4 = 別画面。試合 HUD の撤廃対象とは別"),
    "DrawInspect":       ("全画面", "INSPECT コンソール",
                          "— 対象外", "🔴 検証用（試合では描かれない）"),
    "DrawGearSelect":    ("全画面", "機体選択",
                          "— 対象外", "シェル側の画面"),
    # 🔴 v195 §1: v193 の census に**無かった**要素（実写 shot_00_t08 で名指し）。
    #   DrawStageList は DrawPracticeBar の**門の前**で呼ばれ、試合でも左半分に描かれていた。
    # 🔴 v196 §2: DrawStageList は撤去（選択画面 UXGearStageSelectScreen へ移動）。項は履歴として残す。
    "DrawStageList":     ("左", "過去ステージの一覧（v165 §2 → v196 で撤去）",
                          "— 対象外", "v196 §2 で HUD から消えた（ステージ選択画面へ）。census には出ない"),
    "DrawPlate":         ("世界座標", "敵機の名札 + HP バー",
                          "△ 一部", "🔴 v195 §1 で既定 0（xgear.NameTagGear）。位置は発光が運ぶ / HP は運べない"),
}

# 🔴 計器が持つ「HUD 除外矩形」= ソースから引く（下記 RECT_FILES を走査）
RECT_FILES = ["xgear_glow_check.py", "xgear_rift_pixel.py", "xgear_practice_light.py"]


def match_path_calls():
    """DrawHUD の**試合経路**で呼ばれる合成描画を、ソースから引く。"""
    src = io.open(HUD, encoding="utf-8", errors="replace").read().splitlines()
    start = next(i for i, l in enumerate(src) if l.startswith("void AXGearHUD::DrawHUD()"))
    end = next((i for i, l in enumerate(src[start + 1:], start + 1)
                if l.startswith("void AXGearHUD::")), len(src))
    # 🔴 v195 §1: DrawPlate は**要素**（名札）なので prim から外す（v193 は原始図形扱いで取りこぼした）
    prim = ("DrawPanel", "DrawFrameLine", "DrawBar", "DrawRing", "DrawText", "DrawRect",
            "DrawLine", "DrawTexture", "DrawVerbGlyph", "DrawActionIcon", "DrawHUD")
    out = []
    for i in range(start, end):
        for m in re.finditer(r"\b(Draw[A-Z][A-Za-z]*)\s*\(", src[i]):
            fn = m.group(1)
            if fn in prim:
                continue
            # コメント行は数えない
            if src[i].lstrip().startswith("//"):
                continue
            out.append((fn, i + 1, src[i].strip()[:70]))
    # 同じ関数が複数回呼ばれることがある（フォールバック経路）。初出の行を代表にする。
    seen, uniq = set(), []
    for fn, ln, txt in out:
        if fn in seen:
            continue
        seen.add(fn)
        uniq.append((fn, ln, txt))
    # 🔴 v195 §1: **入れ子**も引く。DrawHUD から呼ばれた関数の中で、さらに Draw* を呼ぶもの
    #   （DrawPracticeBar → DrawStageList）。v193 はここを見ておらず、試合で描かれていた窓を
    #   「部屋のみ」と分類した（類型 B の census 版 = 在るのに数えない）。
    for fn, ln, txt in list(uniq):
        s2 = next((i for i, l in enumerate(src) if l.startswith(f"void AXGearHUD::{fn}(")), None)
        if s2 is None:
            continue
        e2 = next((i for i, l in enumerate(src[s2 + 1:], s2 + 1)
                   if l.startswith("void AXGearHUD::")), len(src))
        for i in range(s2, e2):
            if src[i].lstrip().startswith("//"):
                continue
            for m in re.finditer(r"\b(Draw[A-Z][A-Za-z]*)\s*\(", src[i]):
                f2 = m.group(1)
                if f2 in prim or f2 == fn or f2 in seen:
                    continue
                seen.add(f2)
                uniq.append((f2, i + 1, (src[i].strip()[:60] + "  ← 入れ子 in " + fn)))
    return uniq


def def_line(fn):
    """定義行。🔴 メンバ関数だけでなく**自由関数**も探す
    （DrawCaptureBanner はメンバではないので、メンバだけ見ていると -1 になる）。"""
    src = io.open(HUD, encoding="utf-8", errors="replace").read().splitlines()
    for i, l in enumerate(src):
        if l.startswith(f"void AXGearHUD::{fn}("):
            return i + 1
    for i, l in enumerate(src):
        if re.match(rf"^(static\s+)?\w[\w:<>*& ]*\s{re.escape(fn)}\s*\(", l):
            return i + 1
    return -1


def main() -> int:
    calls = match_path_calls()
    W = 112
    print("=" * W)
    print("[HUD-CENSUS] 試合中 HUD の全数列挙（docs/74 §2.5 / 🔴 消さない・数えるだけ）")
    print("=" * W)
    print("  🔴 機械で引いたもの = 関数名 / 呼び出し行 / 定義行")
    print("  🔴 判断（表に持つ）  = 画面位置 / 運ぶ情報 / 光で代替されているか")
    print("-" * W)
    print("  %-20s %6s %6s %-8s %-26s %-9s" %
          ("要素（関数）", "呼出行", "定義行", "位置", "運ぶ情報", "光で代替"))
    n_match = 0
    n_light = {"✅ 代替済": 0, "△ 一部": 0, "✗ なし": 0, "— 対象外": 0}
    for fn, ln, _ in calls:
        pos, info, light, _why = MEANING.get(fn, ("?", "🔴 未分類", "?", ""))
        if light not in n_light:
            n_light[light] = 0
        n_light[light] += 1
        if light != "— 対象外":
            n_match += 1
        print("  %-20s %6d %6d %-8s %-26s %-9s" % (fn, ln, def_line(fn), pos, info, light))
    print("-" * W)
    print(f"  呼び出し **{len(calls)} 件** / うち試合で描かれる **{n_match} 件**"
          f"（残りは部屋・INSPECT・シェル）")
    print("  光での代替: " + " / ".join(f"{k} {v}" for k, v in n_light.items() if v))
    unk = [c[0] for c in calls if c[0] not in MEANING]
    if unk:
        print(f"  🔴 **表に無い要素 {len(unk)} 件**: {', '.join(unk)}"
              f" → 分類を足すまで撤廃の判断材料にならない")
    print()
    print("  理由（撤廃の可否を Ric が判断するための根拠）:")
    for fn, _ln, _ in calls:
        if fn in MEANING and MEANING[fn][3]:
            print(f"    {fn:<20} {MEANING[fn][3]}")

    # ---- 計器が持つ HUD 除外矩形（ソースから引く）----
    print()
    print("-" * W)
    print("  🔴 HUD 除外矩形を持つ計器（§5.40 同型全数）:")
    tot = 0
    n_band = 0
    for f in RECT_FILES:
        p = os.path.join(REPO, "tools", f)
        if not os.path.exists(p):
            print(f"    {f:<28} 🔴 無い")
            continue
        src = io.open(p, encoding="utf-8", errors="replace").read()
        # 🔴 v195 §1: 帯（HUD_BOTTOM / HUD_TOP）か、要素の実矩形（[HUD-RECT] をログから読む）か
        band = re.findall(r"^(HUD_(?:BOTTOM|TOP))\s*=\s*([\d.]+)", src, re.M)
        uses_rect = "HUD-RECT" in src or "xgear_hudrect" in src
        tot += 1
        if band:
            n_band += len(band)
            print(f"    {f:<28} 🔴 帯 " + " / ".join(f"{n}={v}" for n, v in band)
                  + "（世界の光まで除外する = v195 で廃止の対象）")
        elif uses_rect:
            print(f"    {f:<28} ✅ 要素の実矩形（[HUD-RECT] をログから読む / 帯なし）")
        else:
            print(f"    {f:<28} ⚪ 本文で上 55% を直書き（ライティング比較の帯 = HUD 除外ではなく"
                  f"「ライティングが効く帯」の選択。v195 は据え置き = [F]）")
    print(f"  → 計器 **{tot} 件** / 🔴 帯が残る **{n_band} 件**（0 が条件 / v195 §1）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
