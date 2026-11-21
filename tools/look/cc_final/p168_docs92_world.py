# -*- coding: utf-8 -*-
"""p168 — docs/92 に、段 7 の世界の側の 3 つの手（p166）を足す（§6.5・§8 の切り替えの表）。
   py -3 -X utf8 tools/look/cc_final/p168_docs92_world.py"""
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
P = os.path.join(REPO, "docs", "92_CC_HUD_VFX_Design_Language.md")

SEC = """### 6.5 世界の側に写す（段 7・批評役 5 ラウンドの残り = HUD の外の物）

ラウンド 4・5 は HUD と効果の直しで 6 のまま頭打ちになり、残った指摘は HUD の外（機体・世界）だった。次の 3 つは**見えだけ**（試合の数・判定・複製は変えない）。

- 敵味方（F 軸）: **機体の輪郭がチームの色で光る**（重ね描きの材 `M_CC_TeamRim` = 足し算・光を受けない・縁の強さ =（1 − 法線とカメラの内積）^2.5）。体の材（資産）は触らない。自機には付けない。影分身も本物と同じ。近い所（4〜8 m）は薄く = 至近の滲みを作らない（docs/13 §19）・遠い所（10〜40 m）は少し強く = 遠目の見分けを助ける。
- 倒した（B 軸）: **倒した相手の位置に「撃破」の印**（割れて離れる菱形 + 名前・1.8 秒・琥珀）。出せたフレームは中央下の板を出さない（同じ知らせを 2 か所に出さない = 点検 ⑤）。相手が画面の外・後ろなら前どおり中央下の板。
- 🔴 **敵の位置に出す物の物差しは 1 つ（Ric の判定 docs/78 §5m-4）**: 敵の機体の上・位置に出す物（状態の効果・撃破の効果〔上へ抜ける光の筋〕・「撃破」の印）は、**見通しのある時だけ**出す。物差し = `XGearCCVfx::FoeSeen`（味方の印が付いている、またはカメラから船体の箱の中の点が見える）。見通しの無い敵の位置を、効果や印で教えない（docs/86 N-10）。撃破の印は見通しが無ければ中央下の板へ。味方の機体には掛けない（味方の位置は元から分かる）。陰性対照の口 = `xgear.CCVfxFoeLos 0`・`xgear.CCVfxKillLos 0`・`xgear.CCHudKillMarkLos 0`。
- 起伏（G 軸）: **終盤と決着で画の色を区切る**（カメラの後処理・1.5 秒で移る）。終盤・延長 = 少し暖かく・彩度 × 1.08・周辺減光 + 0.15 / 決着 = 彩度 × 0.45・周辺減光 + 0.25。🔴 計器（時計・得点・順位）は変えない = CLAUDE.md §2.1（世界の側を変える ✅ / 計器を狂わせる ❌）。

"""

ROWS = """| `xgear.CCTeamRim` | 機体の輪郭のチームの色（§6.5）: **1 = 既定** / 0 = 前の形。強さ `xgear.CCTeamRimK`（1.2）。`xgear.CCFxLook 2` のときだけ |
| `xgear.CCHudKillMark` | 倒した相手の位置の「撃破」の印（§6.5）: **1 = 既定** / 0 = 前の中央下の板だけ。`xgear.CCHudLook 2` のときだけ |
| `xgear.CCPhaseGrade` | 終盤・決着の画の色（§6.5）: **1 = 既定** / 0 = 前の形。`xgear.CCFxLook 2` のときだけ |
"""


def main():
    raw = open(P, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    if "### 6.5 世界の側に写す" in s:
        print("もう在る")
        return 0
    a = "### 6.4 重さの予算"
    if s.count(a) != 1:
        raise SystemExit("🔴 錨が %d 個: %s" % (s.count(a), a))
    s = s.replace(a, SEC + a)
    b = "| `xgear.CCHud 0` | HUD を全部描かない（撮影・陰性対照）|\n"
    if s.count(b) != 1:
        raise SystemExit("🔴 錨が %d 個: %s" % (s.count(b), b[:40]))
    s = s.replace(b, ROWS + b)
    if crlf:
        s = s.replace("\n", "\r\n")
    open(P, "wb").write(s.encode("utf-8"))
    print("ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
