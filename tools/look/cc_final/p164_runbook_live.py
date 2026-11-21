# -*- coding: utf-8 -*-
"""p164 — RUNBOOK に AH 群（模擬試合の文字の実況の見方）を足す。
   py -3 -X utf8 tools/look/cc_final/p164_runbook_live.py"""
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
P = os.path.join(REPO, "RUNBOOK_Ric.md")

ADD = r"""## AH 群 — 模擬試合の文字の実況（段 7・Ric 2026-11-21）

CC が bot の模擬試合の束（描かないサーバー）を回している間、その試合を文字で追える。UE は増えない（観戦用の描く窓は作らない）。

| # | 見る物 | やり方 | 何を感じればよいか |
|---|---|---|---|
| AH1 | 実況 | VS Code で**別の端末**を開いて（CC の端末とは分ける）`Get-Content C:\xgear_tools\live\match_live.log -Wait -Tail 40 -Encoding UTF8` | 束の頭（名前・全何試合・倍率の組）→ 試合の頭（編成・bot の名前・強さ）→ 10 秒ごとの行（時計・得点・コア・サブ拠点・撃破の数・相）と出来事（撃破・コアの持ち主・サブ拠点・終盤・延長・乗り換え）→ 結果（勝敗・決着の形・機体ごとの撃破 / 被撃破 / スキルの数）→ 束の集計 |
| AH2 | 字が化けたとき | 先に `[Console]::OutputEncoding = [System.Text.Encoding]::UTF8` を打ってから AH1 をもう一度。それでも化けるなら `pwsh`（PowerShell 7）で開く | ファイルは UTF-8（頭に BOM）。化けるのは読む側の設定 |
| AH3 | 止める | 端末で Ctrl+C | 束は止まらない（読んでいるだけ）|

- 試合はサーバーの中で実時間の約 5 倍の速さで進む = 10 秒ごとの行は実時間で約 2 秒ごとに来る。
- 実況は読むだけ（試合の結果を変えない）: 4 倍の歩調・実況あり と 1 倍の歩調・実況なし で、10 秒ごとの行と結果が文字まで同じ（50 / 50 行）を確かめた。
- ファイルが 4 MB を越えたら、束の頭で古い分を `match_live.1.log` へ写して元を空にする（そのときは端末を一度止めて掛け直す）。

"""


def main():
    raw = open(P, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    if "## AH 群" in s:
        print("もう在る")
        return 0
    anchor = "## 🔴 判定後にこちらでやること"
    if s.count(anchor) != 1:
        raise SystemExit("🔴 錨が %d 個" % s.count(anchor))
    s = s.replace(anchor, ADD + anchor)
    if crlf:
        s = s.replace("\n", "\r\n")
    open(P, "wb").write(s.encode("utf-8"))
    print("ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
