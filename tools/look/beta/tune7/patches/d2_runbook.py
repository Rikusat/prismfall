# -*- coding: utf-8 -*-
# tune7: RUNBOOK の BP76・BP88 をデフォルメの機体 v5（2 層・機体が枠をくぐる）に合わせる + 報告の空欄（ゲートの 2 行・見張りの行）を埋める。
#   使い方: py -3 -X utf8 tools/look/beta/tune7/patches/d2_runbook.py "<暗闇に固定の結果>" "<盤面 A の結果>" "<見張りの行>"
import io
import os
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", ".."))


def rw(rel, pairs):
    p = os.path.join(ROOT, rel)
    s = io.open(p, encoding="utf-8", newline="").read()
    for (a, b) in pairs:
        assert s.count(a) == 1, (rel, a[:60], s.count(a))
        s = s.replace(a, b)
    io.open(p, "w", encoding="utf-8", newline="").write(s)


rw("RUNBOOK_Ric.md", [
    ("| 4 か所とも、ひし形の枠の線が絵の縁に乗っているか。**キルログ（約 24 px）と名札（約 31 px）で役の見分けが付くか**。",
     "| 画 = v5（2 層 = 機体が全部見え、後ろ半分は枠の線の下・機首の側は枠の線の上 = **機体が枠をくぐって見えるか**）。4 か所とも、ひし形の枠の線がチームの色か。**キルログ（約 24 px）と名札（約 31 px）で役の見分けが付くか**。隣の行の機体と重なって読みにくくないか（味方の列 = 最大 6 U 重なり得る）。前の 1 層の画（v1）= `xgear.CCHudChibiVer 1`。"),
    ("画 = `tune7/hud/chibi_places.jpg` |",
     "画 = `tune7/hud/chibi_places.jpg`（4 か所）・`tune7/hud/chibi_5roles.jpg`（5 ロール）・`tune7/hud/chibi_assault_jammer.jpg`（アサルトとジャマー）。画面に並べて見る = `xgear.CCHudChibiSheet 1`（出荷の版に無い）|"),
    ("| `assets/ui/core_conquest/hud_chibi/XGEAR_HUD_chibi_<役>.png` を置き換え → ",
     "| v5（2 層）= `assets/ui/core_conquest/hud_chibi/v5/XGEAR_HUD_chibi_<役>_base.png`・`_front.png`（384 四方の透過の PNG・ひし形 = 中央の 256）を置き換え（v1 = `hud_chibi/XGEAR_HUD_chibi_<役>.png`）→ "),
    ("ビルドは要らない（画の数が 5 のまま）。ひし形の外に画素が在れば道具が切って印字する |",
     "ビルドは要らない（画の数が 5 のまま）。v5 は 384 四方でなければ道具が止まる。v1 はひし形の外に画素が在れば道具が切って印字する |"),
])
rw("tools/look/beta/tune7/REPORT_tune7.md", [
    ("@@FIX@@", sys.argv[1]),
    ("@@CC@@", sys.argv[2]),
    ("- @@MON@@", "- " + sys.argv[3]),
])
print("d2 ok")
