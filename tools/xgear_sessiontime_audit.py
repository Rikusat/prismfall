# -*- coding: utf-8 -*-
"""v165 §3: **確認部屋で動く経路が SessionTime を読んでいないか**（docs/56 §5.46）。

  🔴 確認部屋は `BeginMatch()` を呼ばないので **SessionTime は 0 のまま進まない**
     （docs/66「試合には入らない / セッション時計は保留」）。
     そこで試合の時計を待つコードを書くと、確認部屋のランでは**永久に火が点かない**。

  2 度踏んだ:
    v149  FrameOn   … 確認部屋で枠が出なかった
    v164  GEARAXIS  … ゲートの証拠が出ず「未測定」のままだった
  C-60 として台帳に書いたが、**台帳は止めてくれなかった**（記録は横展開の代わりにならない）。
  → 機械で止める。

  検出 = 「確認部屋でも走る関数」の中で `SessionTime()` を**時刻の比較に使っている**箇所。
  🔴 ログに時刻を**表示**するだけの用途は誤検出なので除く（比較演算子の有無で見る）。

使い方:
  py -3 tools/xgear_sessiontime_audit.py            # 0 = 違反なし / 1 = 違反あり
"""
from __future__ import annotations

import io
import os
import re
import sys

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ue", "cpp_src", "XGear")

# 🔴 探すのは関数ではなく**失敗の形**。
#   v149（FrameOn）も v164（GEARAXIS）も、形は同じだった:
#       「一度だけ走る掛け金（bXxxDone / bXxxChecked / bXxxAudited）を
#         **試合の時計**で開ける」
#   確認部屋は BeginMatch を呼ばないので SessionTime は 0 のまま = 永久に開かない。
#   🔴 関数名で絞った初版は、巨大な Tick の**呼び出し地点**を拾って違反 52 件という
#      嘘の表を出し、`Tick` を足したら今度は試合用の正当な時刻判定まで拾った。
#      → 形で絞る。これなら試合専用の進行ロジック（正当）は引っかからない。
LATCH = re.compile(
    r"!\s*(b[A-Za-z0-9_]*(?:Done|Checked|Audited|Logged|Reported))\s*&&[^;{]{0,120}?"
    r"SessionTime\s*\(\s*\)\s*[<>]=?")

def main():
    hits, exempt, nfile = [], [], 0
    for fn in sorted(os.listdir(SRC)):
        if not fn.endswith(".cpp"):
            continue
        nfile += 1
        text = io.open(os.path.join(SRC, fn), encoding="utf-8", errors="replace").read()
        for m in LATCH.finditer(text):
            ln = text[:m.start()].count(chr(10)) + 1
            # 🔴 試合でしか意味を持たない掛け金は**コードで宣言**して除外する
            #   （黙って除外しない = 宣言が読める場所に残る）。
            line = text[text.rfind(chr(10), 0, m.start()) + 1:
                        text.find(chr(10), m.start())]
            prev = text[max(0, text.rfind(chr(10), 0, text.rfind(chr(10), 0, m.start()))):
                        m.start()]
            if "SESSIONTIME-OK" in line or "SESSIONTIME-OK" in prev:
                exempt.append((fn, ln, m.group(1)))
                continue
            hits.append((fn, ln, m.group(1), " ".join(m.group(0).split())))

    print("=" * 96)
    print("[SESSIONTIME-AUDIT] 一度だけの掛け金を**試合の時計**で開けていないか（docs/56 §5.46）")
    print(f"  走査 {nfile} ファイル ／ 探す形 = `!bXxxDone && … SessionTime() <cmp>`")
    print("=" * 96)
    if exempt:
        print(f"  ⚪ 宣言済みの例外 {len(exempt)} 件（試合専用と明記されたもの）: "
              + ", ".join(f"{f}:{l} {g}" for f, l, g in exempt))
    if not hits:
        print("  ✅ 違反なし（確認部屋でも開く掛け金になっている）")
        return 0
    for fn, ln, flag, ctx in hits:
        print(f"  🔴 {fn}:{ln}  掛け金 `{flag}`")
        print(f"       … {ctx}")
    print("-" * 96)
    print(f"  🔴 **違反 {len(hits)} 件** — 確認部屋では SessionTime が 0 のまま進まない。")
    print("     実時間（GetWorld()->GetTimeSeconds()）で待つこと。")
    return 1


if __name__ == "__main__":
    sys.exit(main())
