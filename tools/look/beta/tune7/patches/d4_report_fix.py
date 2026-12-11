# -*- coding: utf-8 -*-
# tune7 の報告の直し（助言の指摘 4 つ）:
#   ① 口ごとの戻りの表 = 基準の枚との差（時計の字と世界の動きが積もる）→ その口だけが違う時刻の近い枚との差（道具 t7_revert_uniq.py）に替える
#   ② RUNBOOK に、既定で入っている口 2 つ（xgear.CCHud3RingClear・xgear.CCHud3Fit）を足す
#   ③ op_fix_compare.jpg のビルドと、その後に変わった事を §A-7 に書く・STATE の行を直す
#   ④ 試作のラン proto_f1 を最後のビルドの証拠に使う根拠（f1 → 最後のビルドの差分のファイル）を §B に書く
import io
import os

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", ".."))


def rd(rel):
    return io.open(os.path.join(ROOT, rel), encoding="utf-8", newline="").read()


def wr(rel, s):
    io.open(os.path.join(ROOT, rel), "w", encoding="utf-8", newline="").write(s)


def rep(s, a, b, rel=""):
    assert s.count(a) == 1, (rel, a[:50], s.count(a))
    return s.replace(a, b)


# ---- REPORT ----
rel = "tools/look/beta/tune7/REPORT_tune7.md"
s = rd(rel)
NL = "\r\n" if "\r\n" in s else "\n"
a = "- 口ごとに「切ると狙った所だけ変わり"
b = "- 🔴 `CCHud3Killer` と `CCHud3RingClear` は"
i, j = s.find(a), s.find(b)
assert 0 < i < j and s.count(a) == 1 and s.count(b) == 1, (i, j)
new = """- 口ごとに「切ると狙った所が変わる」を、同じランの画素で確かめた（ラン `C:/xgear_tools/tune5/hud_t7_rv2_red`・道具 `scripts/t7_revert_uniq.py`）。数 = 口を切った枚と、**その口だけが違う時刻の近い枚**との、24 より大きく違う画素（箱ごと・**太字** = その口が効くはずの箱）:

| 口 | 味方の列 | 砂時計の所 | 照準 | パネルの受け | パネルの板と棒 |
|---|---:|---:|---:|---:|---:|
| 物差し（口に関わりの無い 2 枚・3 組の最大）| 97 | 0 | 552 | 0 | 367 |
| `CCHud3TeamFrame 0` | **4423** | 0 | 543 | **5713** | **8616** |
| `CCHud3Hourglass 1` | 0 | **771** | —（相手の枚が照準の口）| 0 | 311 |
| `CCHudXhair5 0.35` | 0 | —（相手の枚が砂時計の口）| **3771** | 0 | 311 |
| `CCHud3Panel 0` | 0 | 0 | —（同上）| **7963** | **19909** |
| `CCHud3Fit 0`（デフォルメを切った上で）| **1070** | 0 | 0 | **2655** | 189 |
| `CCHudChibi 0` | **2779** | 0 | 0 | **6667** | 506 |
| `CCHudChibiVer 1` | **2743** | 0 | 94 | **6629** | 718 |

  - 太字の箱はどれも物差しの 3 倍より大きい。照準の箱と板の箱は、止めた場面でも世界が動く（敵の機体・HP の字）= 物差しが 367〜552 在る。
  - 戻したら基準へ戻るか = 「基準 → 戻した枚」が物差しの行そのもの（受け 0・砂時計の所 0・味方の列 97・照準 552・板と棒 367 = 世界の動きの大きさ）。前の HUD 全体（`CCHud3 0`）は基準の枚との差で 左上 32254・上の中央 53459・左下 68189（道具 `scripts/t7_revert_diff.py`）。
  - 🔴 測れていない: `CCHudChibi` のビット 4（キルログ）と 8（名札）= この台本の場面に倒した知らせと名札の箱が無い（試合の枚 `hud/chibi_places.jpg` で目では見た）。
"""
s = s[:i] + new.replace("\n", NL) + s[j:]
s = rep(s, "RingClear を切った窓の枚に、輪の中へ敵が写った瞬間が無い = 効きの画素の比べは取れていない（直す前の枚 = `C:/xgear_tools/tune7/match_c_red1/m_020.png` に重なりが写っている）。",
        "RingClear を切った窓の枚（`C:/xgear_tools/tune7/match_g_rk1/m_076.png`）には、輪の中に味方の名札の印が写っている（= 切ると描く）。既定の窓の枚（m_106）の輪の中に印は無い。🔴 同じ瞬間の比べではない（既定の枚のその瞬間に、輪の中へ機体が居たかは分からない）= 効きの画素の比べは取れていない。", rel)
s = rep(s, "- 並べた画 = `hud/op_fix_compare.jpg`（同じ場面 = 出撃点で止まった自機・同じランの中で口を切り替えた）。",
        "- 並べた画 = `hud/op_fix_compare.jpg`（同じ場面 = 出撃点で止まった自機・同じランの中で口を切り替えた）。🔴 この画だけ途中のビルド t7_a4 の枚（HUD の板の外を切り出した画 = 左下のパネルは写っていない）。その後にカメラと透かしのコードで変わったのは「倒れている間は透かしを外す」の 1 つだけ = 撮り直していない。", rel)
s = rep(s, "ラン = `C:/xgear_tools/tune7/proto_old1`（今）・`proto_set0`・`proto_f1`（既定・最後の試作のコード）・`proto_set2`。",
        "ラン = `C:/xgear_tools/tune7/proto_old1`（今）・`proto_set0`・`proto_f1`（既定・最後の試作のコード）・`proto_set2`。🔴 試作のランはビルド t7_f1 までの物。t7_f1 → 最後のビルド t7_f4 で変わったファイル = HUD の 5 つだけ（XGearCCCfg.cpp/.h = デフォルメの版の口 3 行・XGearCCHUDLook.cpp・XGearCCHudPartsGen.h・XGearCCHudWidget.cpp。運動と機体のファイルの差分 0 = git で確かめた）= 最後のビルドでは撮り直していない。", rel)
wr(rel, s)

# ---- RUNBOOK ----
rel = "RUNBOOK_Ric.md"
s = rd(rel)
s = rep(s, "落下など相手が居ない時は印が出ない。前（自分のロールの印を輪の上の端に）= `xgear.CCHud3Killer 0` |",
        "落下など相手が居ない時は印が出ない。前（自分のロールの印を輪の上の端に）= `xgear.CCHud3Killer 0`。🔴 **復帰待ちの間、輪の中に写る機体の印・名札・体力の棒は描かない**（数字に重なるのを避けた = 既定 `xgear.CCHud3RingClear 1`・味方の印も輪の中では消える）。困るなら `xgear.CCHud3RingClear 0` |", rel)
s = rep(s, "角の切り欠きが潰れていないか。前の形 = `xgear.CCHud3Panel 0` |",
        "角の切り欠きが潰れていないか。前の形 = `xgear.CCHud3Panel 0`。印（デフォルメを切った時の v5 のひし形の印）が受けの真ん中に収まるか = 既定 `xgear.CCHud3Fit 1`（前の置き方 = `0`）|", rel)
wr(rel, s)

# ---- GATES ----
rel = "tools/look/beta/board/GATES.md"
s = rd(rel)
s = rep(s, "→ `py -3 -X utf8 tools/look/beta/tune7/scripts/t7_revert_diff.py C:/xgear_tools/tune5/hud_<札>`（「基準へ戻した枚」の数 = 揺れの大きさ。狙った箱だけが それより 1 桁 大きい事）。",
        "→ `py -3 -X utf8 tools/look/beta/tune7/scripts/t7_revert_uniq.py C:/xgear_tools/tune5/hud_<札>`（口を切った枚を、その口だけが違う時刻の近い枚と比べる。★ の箱が物差しの 3 倍を越える事 = 道具が ✅ / 🔴 を出す。口を足したら道具の PAIRS と台本に 1 行ずつ足す）。🔴 基準の枚との差で数える `t7_revert_diff.py` は、後の枚ほど時計の字と世界の動きが積もる（上の中央の箱は戻した枚でも 2,000 前後）= 砂時計の口が物差しに埋もれた。", rel)
wr(rel, s)

# ---- STATE ----
rel = "tools/look/beta/tune7/STATE.md"
s = rd(rel)
s = rep(s, "（`op_fix_compare.jpg` はビルド t7_a4 の枚のまま = その後 カメラと透かしのコードは触っていない）",
        "（`op_fix_compare.jpg` はビルド t7_a4 の枚のまま = その後 カメラと透かしのコードで変わったのは「倒れている間は透かしを外す」だけ）", rel)
s = rep(s, "- 口ごとの戻りの画素 = ラン `hud_t7_rv2_red`・", "- 口ごとの戻りの画素 = ラン `hud_t7_rv2_red`（道具 `scripts/t7_revert_uniq.py` = 全部 ✅）・", rel)
wr(rel, s)
print("d4 ok")
