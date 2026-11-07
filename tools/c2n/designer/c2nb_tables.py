# -*- coding: utf-8 -*-
"""C-2N-B §0: c2nb_numbers.md を出力から機械で作る（手で写さない）。
   入力: out_c2nb\\（最後の描画・1600 × 900・32・中立）の numbers.json・view_masks.json・view_fair.json /
         状態の描画 out_c2nb_st_<状態>\\（外環の 4 点だけ・同じ解像度）/ c2nb_cand.json（コアの高さの候補）/ c2nb_see.json（解析の計器・外環を上げる高さ）/
         c2nb_cc_checks.json（CC の道具の検査）/ design_c2nb.make()（寸法）
   py -3 -B -X utf8 c2nb_tables.py [出力フォルダ] → ..\\c2nb_numbers.md"""
import contextlib
import io
import json
import math
import os
import sys

H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(H, "..", "kit"))
sys.path.insert(0, H)
import c2n_kit as K  # noqa: E402
import design_c2nb as C  # noqa: E402

OUT = sys.argv[1] if len(sys.argv) > 1 else "out_c2nb"
ST = {"blue": "out_c2nb_st_blue", "red": "out_c2nb_st_red", "contested": "out_c2nb_st_contested", "coreblue": "out_c2nb_st_coreblue"}
BLUE = ("d1", "d2", "d3", "d4", "d5", "d2m", "d3m", "d6", "d7", "gw", "ge", "osw", "ose", "m1", "m2", "m3")
OUTER = ("gw", "ge", "osw", "ose")
INNER = ("m1", "m2", "m3")
LAB = {"d1": "青の出撃点 → 北", "d2": "西の側面・拠点から 15%", "d3": "東の側面・拠点から 15%", "d4": "中央の坂の上 r 82", "d5": "南西の衛星 → コア",
       "d2m": "西の側面の弧の 50%", "d3m": "東の側面の弧の 50%", "d6": "東のサブ拠点 → 西", "d7": "南東の衛星 → コア",
       "gw": "外環・西の門 → コア", "ge": "外環・東の門 → コア", "osw": "外環の南西 r 215・225°", "ose": "外環の南東 r 215・315°",
       "m1": "中環 r 108・247°（口と口の間）", "m2": "中継（中環 × 中央）", "m3": "中央の坂の上 r 92"}


def J(d, f):
    p = os.path.join(H, d, f) if d else os.path.join(H, f)
    return json.load(io.open(p, encoding="utf-8")) if os.path.exists(p) else None


def pct(v, nd=2):
    return ("%." + str(nd) + "f%%") % (100.0 * v)


def fg(v):
    if not v or "L" not in v:
        return "写らない"
    return "%.0f・%.0f・%s・%.0f%%・%+.1f" % (v["L"], v["C"], ("%.0f°" % v["h"]) if v.get("h") is not None else "—", 100 * v["blown"], v["dL"] or 0)


def ok(b):
    return "✅" if b else "🔴"


def glow_ok(v):
    return bool(v and "L" in v and v["C"] >= 25 and v["blown"] <= 0.20 and (v["dL"] or 0) >= 10)


def dE(d, nm, g, ring_px=14):
    """【この表で足した派生の数・道具の計器ではない】型抜きの中と、まわりの輪（glow_stats と同じ 14px）の平均の Lab の差 ΔE*ab（compare_fix1.py と同じ式）"""
    import numpy as np
    from PIL import Image, ImageFilter
    import c2n_post as PO
    r = os.path.join(H, d, "render")
    p, mp = os.path.join(r, nm + "_bloom.png"), os.path.join(r, "%s__%s.png" % (nm, g))
    if not (os.path.exists(p) and os.path.exists(mp)):
        return None
    im = Image.open(p).convert("RGB")
    mk = Image.open(mp).convert("L").resize(im.size, Image.NEAREST)
    m = np.asarray(mk) > 127
    if m.sum() < 20:
        return None
    ring = (np.asarray(mk.filter(ImageFilter.MaxFilter(2 * ring_px + 1))) > 127) & ~m
    L, a, b = PO._lab(np.asarray(im))
    c1 = np.array([L[m].mean(), a[m].mean(), b[m].mean()])
    c2_ = np.array([L[ring].mean(), a[ring].mean(), b[ring].mean()])
    return float(np.linalg.norm(c1 - c2_))


def main():
    with contextlib.redirect_stdout(io.StringIO()):
        B = C.make()
    c2 = B.c2nb
    N, M, F = J(OUT, "numbers.json"), J(OUT, "view_masks.json"), J(OUT, "view_fair.json")
    CAND, SEE, CCK = J("", "c2nb_cand.json"), J("", "c2nb_see.json"), J("", "c2nb_cc_checks.json")
    out = []
    W = out.append
    W("# C-2N-B §0 — 建てる前の設計の更新（盤面 C2NB）の数")
    W("")
    W("- 機械で作った表（`designer\\c2nb_tables.py`）。設計 = `designer\\design_c2nb.py`・描いた物 = `designer\\%s\\`（1600 × 900・32 サンプル・中立の状態）。" % OUT)
    W("- 依頼主の承認（2026-11-07・この版の前提）: R2 = 外環を走れる面（N1R）/ コア広場 = N2 のクレーター（−6m・口は坂）/ 天候は変えない / R15 = コアは v3 の山 / R14 受け入れ / R16 は後の工程 / R13 = (a) 前進の出撃の待ちを延ばす / 材の表は 1 つ・点光なし。")
    W("- 計器は 2 通り: **描いた型抜き**（Blender・`run.py`）と **解析の計器**（`c2nb_view.py` = 対象の三角形の奥行き + 光線を地面・遮るもの・浮いた板に当てる）。"
      "解析の計器の陽性対照 = C-2N の N1 の描いた型抜き（d1 1.35% / d4 5.90% / d6 3.99%）→ 解析 1.37% / 5.90% / 3.99%。")
    W("")
    # ------------------------------------------------------------------ 要旨（下の表から組む）
    sel0 = [r for r in CAND if r["routes"] and abs(r["H"] - c2["core_h"]) < 0.01][0]
    fwd0 = [r for r in N["routes"] if r["team"] == "A" and r["name"] == "fwd_sub"][0]
    out0 = [r for r in N["routes"] if r["team"] == "A" and r["name"] == "outer_W"][0]
    cen0 = [r for r in N["routes"] if r["team"] == "A" and r["name"] == "center"][0]
    W("## 要旨")
    W("")
    W("1. **コア = v3 の山 %.0fm**（底の幅 %.0fm・比 %.2f・闘技場の床から）。制圧エリア = 足元の外の環 r %.1f〜%.1f（%.0f m²・C-2N 1,102 m²）。d1 で画面の %s・頂は中環より外（%.0fm 以上）なら画面に入る。中央の ASSAULT の D %.2fs（下限 21.4s）。" % (
        c2["core_h"], 2 * c2["core"]["half"], c2["core"]["ratio"], c2["r_in"], c2["r_out"], c2["zone_area_formula"], pct(M["d1"]["core"]["frac"]), sel0["cut"], cen0["roles"][0]["D"]))
    W("2. **前進の出撃の待ち = %.1fs**（前進の経路 %.1fm・C-2N なら 12.8s）。**外環を通る経路 %.1fm は待ち 0s でも ASSAULT %.1fs > 34.4s = 奇襲の経路**。" % (
        math.ceil((K.BAND[0] - fwd0["roles"][0]["travel"]) * 10) / 10.0, fwd0["L"], out0["L"], out0["roles"][0]["travel"]))
    W("3. **外環の 4 点から闘技場の床は見えない**（解析 0.00%%・描いた型抜き %s〜%s = 中環の床板の下の筋だけ）= CC の見込みどおり。床は中環（m1 %s）・中継（m2 %s）・坂の上（m3 %s）から見え始める。" % (
        pct(min(M[n]["arena"]["frac"] for n in OUTER), 3), pct(max(M[n]["arena"]["frac"] for n in OUTER), 3), pct(M["m1"]["arena"]["frac"]), pct(M["m2"]["arena"]["frac"]), pct(M["m3"]["arena"]["frac"])))
    W("4. **手当て（推奨）= 高い所の制圧の印**（コアの上の光の輪 B が中立 = 菫 / 青 / 赤 / 争奪 = 交互）= 外環の 4 点で画面の %s・地形を変えない。別案 = 外環を上げる（制圧エリアの線の半分に +%.1f〜%.1fm・坂 %.0f〜%.0fm）= 依頼主の裁定。" % (
        pct(sum(M[n]["mark"]["frac"] for n in OUTER) / 4), min(SEE["raise"][n]["h_zone_half"] for n in OUTER), max(SEE["raise"][n]["h_zone_half"] for n in OUTER),
        min(SEE["raise"][n]["h_zone_half"] for n in OUTER) * SEE["ramp_per_m"], max(SEE["raise"][n]["h_zone_half"] for n in OUTER) * SEE["ramp_per_m"]))
    W("5. CC の連絡の直し: 走れる面の上の当たり（意図しない物）26 → 0・周回 4/8 → 8/8・サブ拠点の遮蔽の脇 3.0 → 5.0m・坂の継ぎ目 ≤ 1.9cm・勾配 ≤ 7.88°（東西の坂の 0.27〜0.33m の段差を直した）。")
    W("")
    # ------------------------------------------------------------------ ①
    W("## ① コアの高さ（R15 = v3 の山）— 選んだ値 = **%.0fm**" % c2["core_h"])
    W("")
    W("- 形: 中心の 1 本が最も高く、外の 5 つの輪ほど低い（包絡 = 円錐）・外へ 3〜16° だけ傾く（上へ開く冠ではない）・1/4 を作り xy で写す。**底の幅 ÷ 高さ = %.2f**（v3 ≈ 0.85・参照動画 ≈ 0.9〜1.1 の間）。"
      "足元 = 闘技場の床（z %.1f）の上の台 2 段（下 r %.1f = コアの当たり・上 r %.1f）。" % (c2["core"]["ratio"], c2["z_arena"], c2["r_in"], 0.72 * c2["r_in"]))
    W("- 制圧エリア = 台の縁（コアの足元）の外の環・幅 %.0fm（C-2N = r 7〜20 の 13m に近い値）。広場の低い遮蔽 8 = 制圧エリアの縁 + %.0fm。射線の届く半径 = 制圧エリアの縁 + 66m（結晶の規則 ① の半径）。" % (C.ZONE_W, C.COVER_OFF))
    W("- 候補はすべて同じ規則（比 0.90・環の幅 12m）で組み、**描かずに解析の計器で**比べた（`c2nb_cand.py`）。選んだ 40m は描いた型抜きでも測った（下の「描いて確かめた」）。")
    W("")
    W("| 候補 | 頂 z | 底の幅（比） | 制圧エリア r（面積・式 / 格子） | d1 のコア（画面の %・上から %） | 頂が画面に入る距離（中央の道・機体からコアまで）/ 平らな床なら | 中央 D（A） | 側面 D（D） | 前進の待ち | 帯 |")
    W("|---|---:|---|---|---|---|---:|---:|---:|---|")
    C2N_OUT = os.path.join(H, "..", "..", "c2n", "designer")       # C-2N の出力（前の版・読むだけ）

    def c2n_D(var):
        p = os.path.join(C2N_OUT, "out_alt" if var == "N2" else "out_default", "numbers.json")
        if not os.path.exists(p):
            return "—", "—"
        NN = json.load(io.open(p, encoding="utf-8"))
        rr = {x["name"]: x for x in NN["routes"] if x["team"] == "A"}
        return "%.2fs" % rr["center"]["roles"][0]["D"], "%.2fs" % rr["flank_W"]["roles"][-1]["D"]
    for r in CAND:
        if r["routes"] is None:
            dA, dD = c2n_D("N2" if "N2" in r["label"] else "N1")
            W("| %s | %.1f | %.1f（%.2f） | r 7〜20（%.0f m²） | %s（%.0f〜%.0f%%） | %.1fm / %.1fm | %s | %s | — | — |" % (
                r["label"], r["apex"], r["width"], r["ratio"], r["zone_area"], pct(r["d1"]["frac"]), r["d1"]["rows"][0], r["d1"]["rows"][1], r["cut"], r["cut_flat"], dA, dD))
            continue
        W("| %s%s | %.1f | %.1f（%.2f） | r %.1f〜%.1f（%.0f / %.0f m²） | %s（%.0f〜%.0f%%） | %.1fm / %.1fm | %.2fs | %.2fs | %.1fs | %s |" % (
            "**" + r["label"] + "**" if abs(r["H"] - c2["core_h"]) < 0.01 else r["label"], "（選んだ）" if abs(r["H"] - c2["core_h"]) < 0.01 else "",
            r["apex"], r["width"], r["ratio"], r["r_in"], r["r_out"], r["zone_area"], r["zone_cells"], pct(r["d1"]["frac"]), r["d1"]["rows"][0], r["d1"]["rows"][1],
            r["cut"], r["cut_flat"], r["routes"]["center"]["D"][0], r["routes"]["flank_W"]["D"][-1], r["fwd_wait"], ok(r["band_ok"])))
    W("")
    sel = [r for r in CAND if r["routes"] and abs(r["H"] - c2["core_h"]) < 0.01][0]
    c55 = CAND[0]
    W("**選んだ理由（%.0fm）**:" % c2["core_h"])
    W("1. **d1 の存在感**: 画面の %s = C-2N の冠 55m（%s）の %.0f%%。30m（%s）・35m（%s）より大きい。山は闘技場の床から立つので、d1 では下の約 4.5m がクレーターの縁に隠れる（上から %.0f〜%.0f%% = 水平線 37%% の上まで）= 「盆の中の山」の絵。" % (
        pct(sel["d1"]["frac"]), pct(c55["d1"]["frac"]), 100 * sel["d1"]["frac"] / c55["d1"]["frac"], pct(CAND[2]["d1"]["frac"]), pct(CAND[3]["d1"]["frac"]),
        sel["d1"]["rows"][0], sel["d1"]["rows"][1]))
    W("2. **頂が画面に入る距離 %.1fm**: 中環（r 101〜115）・坂の上（r 92）・衛星（r 100）からは山の頂まで画面に入る。坂を下りて闘技場に入ると頂は切れる（動画の近景と同じ）。45m は %.1fm = 中環の内の縁でぎりぎり。C-2N の冠は 140.5m（N1）/ 124.5m（N2）から切れていた。" % (
        sel["cut"], CAND[-1]["cut"]))
    W("3. **帯の余白**: 中央の ASSAULT の D %.2fs = 下限 21.4s まで %.2fs（%.1fm 分）。45m は %.2fs（余白 %.2fs = %.1fm 分）= 建てるときの数 m の誤差で割る。" % (
        sel["routes"]["center"]["D"][0], sel["routes"]["center"]["D"][0] - K.BAND[0], (sel["routes"]["center"]["D"][0] - K.BAND[0]) * 12.5,
        CAND[-1]["routes"]["center"]["D"][0], CAND[-1]["routes"]["center"]["D"][0] - K.BAND[0], (CAND[-1]["routes"]["center"]["D"][0] - K.BAND[0]) * 12.5))
    W("4. **制圧エリアの面積 %.0f m²（C-2N 1,102 m² の %+.0f%%）**: 環の幅は C-2N（13m）に近い 12m に保った（環の中ほどの半径 %.1fm = 機体の旋回半径 11m の 2 倍以上・山のまわりで交差できる）。"
      "面積を C-2N と同じにすると環の幅が %.1fm（r %.1f〜%.1f）になる = 外の縁が %.1fm 内へ入り経路が同じだけ長く、帯の余白は約 +%.2fs（式 = 長さ ÷ 12.5 m/s）。幅を保つ方を採った。" % (
          c2["zone_area_formula"], 100 * (c2["zone_area_formula"] / 1102.0 - 1), (c2["r_in"] + c2["r_out"]) / 2,
          math.sqrt(1102.0 / math.pi + c2["r_in"] ** 2) - c2["r_in"], c2["r_in"], math.sqrt(1102.0 / math.pi + c2["r_in"] ** 2),
          c2["r_out"] - math.sqrt(1102.0 / math.pi + c2["r_in"] ** 2), (c2["r_out"] - math.sqrt(1102.0 / math.pi + c2["r_in"] ** 2)) / 12.5))
    W("5. 🔴 参照動画（コアから 82m で頂が上から 13〜20%）に合わせるなら 30m（解析で 82m 先の頂 = 上から約 10%）が近いが、d1 の存在感が C-2N の 1/4 になる。動画の框は AI 生成で幾何がぶれる（docs/80 §5）ので、d1（最も長く見る框）を優先した。")
    W("")
    # ------------------------------------------------------------------ ②
    W("## ② 経路と D と帯（`%s\\numbers.txt`）" % OUT)
    W("")
    W("- 経路 = 盤面のラスタから引き直した（`c2nb_route.py` = C-2N と同じ作り: 縁と遮蔽から 2m あけた 1m 格子の 16 近傍の最短路を見通しで引き締め・終点 = 制圧エリアの縁 r %.1f・坂の z は 1m おきに面から読む）。"
      "陽性対照 = C-2N の N2 に当てて中央 166.6 / 西の側面 198.8 / 前進 92.4m（C-2N の数 166.6 / 198.9 / 92.5m）。" % c2["r_out"])
    W("- 式: D = 待ち + L / v + v / (2a)（待ち = 8s・v = 12.5 / 11.0 / 10.0 / 9.0 m/s）。帯 = 最速の D ≥ 21.4s・最遅の D ≤ 34.4s。括弧 = 盤面 A の実測の膨らみ ×1.085。")
    W("- 走れる面 **%.0f m²**（1 機 %.0f m²）・主戦場（闘技場 r ≤ 50 の走れる面 = コアの台を除く）**%.0f m²**（1 機 %.0f m²）・制圧エリア（走れる面の格子）%.0f m²。C-2N の N1R = 55,548 / 7,860 m²（台を含む）。" % (
        N["area"], N["per_machine"], N["plaza_area"], N["plaza_per_machine"], sel["zone_cells"]))
    W("")
    W("| 経路 | 長さ m | 中央比 | 最大勾配 | D（A / O / S / D）s | +8.5% の D | 帯 | 青 / 赤 | 太陽が画面に入る（青 / 赤・加速時） |")
    W("|---|---:|---:|---:|---|---|---|---|---|")
    sym = {s["name"]: s for s in N["symmetry"]}
    for r in N["routes"]:
        if r["team"] != "A":
            continue
        ds = " / ".join("%.2f" % x["D"] for x in r["roles"])
        dm = " / ".join("%.1f" % x["D_meas"] for x in r["roles"])
        if r["spawn"] == "fwd":
            band = "対象外（前進の出撃 = 待ちで帯へ → 下）"
        elif r["kind"] == "outer":
            band = "🔴 外（奇襲の経路 → 下）"
        else:
            band = ok(r["roles"][0]["D"] >= K.BAND[0] and r["roles"][-1]["D"] <= K.BAND[1])
        s = sym[r["name"]]
        W("| %s | %.1f | %+.0f%% | %.1f° | %s | %s | %s | %+.2f%% | %.0f%% / %.0f%%・%.0f%% / %.0f%% |" % (
            r["name"], r["L"], 100 * r["vs_center"], r["slope_max"], ds, dm, band, 100 * s["diff"], 100 * s["sunA"], 100 * s["sunB"], 100 * s["sunA_b"], 100 * s["sunB_b"]))
    W("")
    fwd = [r for r in N["routes"] if r["team"] == "A" and r["name"] == "fwd_sub"][0]
    outer = [r for r in N["routes"] if r["team"] == "A" and r["name"] == "outer_W"][0]
    tA = fwd["roles"][0]["travel"]
    wait = K.BAND[0] - tA
    W("**前進の出撃の待ち（R13 = (a)）**: 前進の経路（サブ拠点 西 → 制圧エリアの縁）%.1fm・ASSAULT の到達 %.2fs → **待ち = 21.4 − %.2f = %.2fs**（切り上げて **%.1fs**）。"
      "C-2N の値（92.0m）なら 12.8s。この待ちのときの D（A / O / S / D）= %s s（最遅 %s 34.4s = 帯の中 %s）。" % (
          fwd["L"], tA, tA, wait, math.ceil(wait * 10) / 10.0,
          " / ".join("%.2f" % (math.ceil(wait * 10) / 10.0 + x["travel"]) for x in fwd["roles"]),
          "≤" if math.ceil(wait * 10) / 10.0 + fwd["roles"][-1]["travel"] <= K.BAND[1] else ">",
          ok(math.ceil(wait * 10) / 10.0 + fwd["roles"][-1]["travel"] <= K.BAND[1])))
    W("")
    W("**外環を通る経路（奇襲の経路）**: 拠点 → 外環（南西 r 215・225° を通る）→ 西の門 → 門の道 → サブ拠点 西 → 東西の坂 → 制圧エリアの縁 = **%.1fm**（中央比 %+.0f%%・C-2N の N1R = 531.0m）。"
      "D（待ち 8s）= %s s。🔴 **待ちを 0s にしても最速の ASSAULT の到達だけで %.2fs > 帯の上限 34.4s**（上限を %.1fs 超える）= どの待ちでも帯に入らない = **復帰の経路ではなく奇襲の経路**。"
      "帯に入るには経路が 34.4s × 12.5 m/s − 15.6m ≈ %.0fm 以下でなければならない（いまの %.0f%%）。" % (
          outer["L"], 100 * outer["vs_center"], " / ".join("%.1f" % x["D"] for x in outer["roles"]), outer["roles"][0]["travel"],
          outer["roles"][0]["travel"] - K.BAND[1], (K.BAND[1] - 1.25) * 12.5, 100 * outer["L"] / ((K.BAND[1] - 1.25) * 12.5)))
    W("")
    W("- 青と赤の対称: 全経路 %s（形を y → −y の写しで作る）。太陽が画面に入る道のり: 全経路 0%%（加速時の画角 108° でも）= 太陽の仰角 32° > 画面の上端 +20.5°（加速時 +29.7°・揺れ 0.5° で余白 1.8°）。" % (
        " ・ ".join("%s %+.2f%%" % (s["name"], 100 * s["diff"]) for s in N["symmetry"])))
    W("")
    # ②b CC の連絡
    W("### ②b CC の連絡（設計の不具合 2 件）の直し — 走れる面の上の当たり・通り幅")
    W("")
    W("| 検査（2 通り） | 土台 make(\"N2\", outer=\"walk\")（陽性対照） | C2NB |")
    W("|---|---|---|")
    base, mine = CCK[0], CCK[1]
    W("| CC の道具 `export_ue.solid_overlaps`（0.5m 格子）の意図しない当たり | %d 個（%s） | **%d 個** %s |" % (
        len(base["bad"]), "・".join("%s %d" % (b[0], b[1]) for b in base["bad"] if not b[0].endswith(("_mx", "_my", "_mxy"))), len(mine["bad"]), ok(len(mine["bad"]) == 0)))
    W("| 設計の道具 `c2nb_route.solids_on_walk`（1m 格子・設計の build で毎回印字 `[C2NB-SOLID]`） | — | **%d セル** %s |" % (B.solid_bad, ok(B.solid_bad == 0)))
    W("| CC の道具 `make_loops`（坂の周回 = 縁から 1.3m・当たりから 1.6m） | %d / %d | **%d / %d** %s |" % (base["loops_ok"], base["loops_all"], mine["loops_ok"], mine["loops_all"], ok(mine["loops_ok"] == mine["loops_all"])))
    W("")
    par = c2["parapet"]
    W("- ① 胸壁: 側面の道の内の縁（R + 7〜8.5m）の足元を 0.75m 広げた線が、側面の道のほかの走れる面（中環・中央レーン・拠点の円・衛星の円）に入らない最も長い区間だけに置いた = 弧の %.0f〜%.0f%%・%d 区画・1 本 %.1fm（直し 2 = 8〜92%%・11 区画・約 91m）。"
      "🔴 側面の道の中ほどの隠れ方（§2.2 = 中央レーンの中ほどから 0%%）は測り直していない（射線の計器が無い = 建てる版の bot と射線で確かめる）。" % (
          100 * par["frac"][0], 100 * par["frac"][1], par["n"], par["len_total"]))
    W("- ② サブ拠点の遮蔽: C-2N = 長さ 10m を x −95（坂の口の 3m 手前）= 遮蔽の端（|y| 5）と坂の口の縁（|y| 8）の間 **3.0m**（船幅 2m = 片側 0.5m）。"
      "→ **長さ 6m を x %.0f** = 間 **5.0m**（片側 1.5m）・遮蔽の東の面から坂の口まで 5m。CC の周回の東西の口の横のずらし −7.0m → **−5.0m**。前進の出撃点（−108, 0）から遮蔽の西の面まで 9m。" % C.SUB_COV[0])
    W("- 付け: サブ拠点の標（(±128, 0)・門の道の上）→ 門の道の両脇の 2 本 (±128, ±10.5)。")
    W("")
    W("### ②c 坂の継ぎ目と勾配（CC の依頼 = 両端は隣の面の高さとぴったり・継ぎ目 ≤ 2cm・勾配 ≤ 8°）")
    W("")
    W("- 直したこと: ① 東西の坂の始まりがサブ拠点の円（x ±90 まで）の下に 2m 潜り、円の縁に **0.27〜0.33m の段差**（C-2N の N2 から = CC が見つけた）→ x ±92〜±90 は平らなつなぎ・坂は ±90 → ±47（**43m**）。"
      "② 描き分けの高さ: 道・中環・坂の上端 = %.3f / 辻の広場（中継・衛星・サブ拠点・門）と拠点 = %.3f（C-2N = 中環 0.06・広場 0.08・拠点 0.12 = 坂の上端と広場の継ぎ目 3cm）。坂の下端 = 闘技場の床 %.1f にぴったり。" % (C.Z_ROAD, C.Z_PLAZA, c2["z_arena"]))
    W("- 計器 1 = 設計の道具（`ramp_seams`・面の式を連続に読む）: 継ぎ目 = 坂の端の ±0.3m を 2mm おき（2mm の坂の分 0.03cm を含む）・勾配 = 坂の内側の進む向きの 1m の窓。"
      "計器 2 = CC と同じ 0.5m のラスタ（`c2nb_cc_checks.py`・格子の中心の差 ÷ **軸に射影した距離**）。🔴 CC の「斜めの口 0.09m / 0.5m ≈ 10°」は斜めの隣の格子（0.71m 離れる）の差を 0.5m で割った読み = 軸に沿って測ると 7.70°。")
    W("")
    W("| 口 | 坂（上端 r → 下端 r・長さ） | 上端の継ぎ目（計器 1） | 下端の継ぎ目（計器 1） | 勾配 計器 1 / 計器 2 | 上の面の z / 下の面の z | 土台（陽性対照）の計器 2 |")
    W("|---|---|---:|---:|---|---|---|")
    rr_c = {x["ang"]: x for x in CCK[1]["ramps_raster"]}
    rr_b = {x["ang"]: x for x in CCK[0]["ramps_raster"]}
    for r in sorted(B.ramps, key=lambda x: x["ang"]):
        W("| %03d° | r %.0f → %.0f・%.0fm | %.2fcm %s | %.2fcm %s | %.2f° / %.2f° %s | %.3f / %.3f | 勾配 %.2f°・上端の段差 %.1fcm |" % (
            r["ang"], r["r_top"], r["r_bot"], r["r_top"] - r["r_bot"], 100 * r["top"], ok(r["top"] <= 0.02), 100 * r["bot"], ok(r["bot"] <= 0.02),
            r["slope"], rr_c[r["ang"]]["slope"], ok(max(r["slope"], rr_c[r["ang"]]["slope"]) <= 8.0), r["z_top"], r["z_bot"],
            rr_b[r["ang"]]["slope"], 100 * rr_b[r["ang"]]["seam_top"]))
    W("")
    W("- 計器 2（0.5m のラスタ）は 1 格子の坂（0.5m × tan 7.7° = 6.8cm）より小さい継ぎ目を分解できない = 継ぎ目は計器 1 の値。計器 2 は勾配の確かめと陽性対照（土台の東西の段差を勾配 33.8° として捉える）に使った。")
    W("")
    # ------------------------------------------------------------------ ③
    W("## ③ 外周から中心が見えるか（依頼主の狙い）— 闘技場の床と制圧の光の画面の %")
    W("")
    W("- 🔴 **CC の見込み「外環の 4 点からは中環の床が闘技場の床を全部隠す（床 0%%）」は当たった（面としては）**: 解析の計器は 4 点とも 0.00%%（遮る物を除いた射影だけなら 0.32〜0.33%% = 隠しているのは中環の内の縁と口の上のサブ拠点の円の縁）。"
      "描いた型抜きは %s〜%s = **画面の上から 40〜41%% の 1〜2 画素の筋**（800 × 450 の型抜きで 60〜216 画素）= 中環の土手道の床板（厚さ 1.5m）の**下**を橋脚の間から覗いた所。"
      "解析の計器は道を地面まで詰まった柱として数えるので 0 になる（2 つの計器の差の理由）。制圧エリアの床の線はどちらも 0%%。" % (
          pct(min(M[n]["arena"]["frac"] for n in OUTER), 3), pct(max(M[n]["arena"]["frac"] for n in OUTER), 3)))
    W("- 制圧の光 = 制圧エリアの床の光の線（ZONE）+ 高い所の印（光の輪 B = MARK）。外環からは**床の線は 0%・写るのは高い印だけ**。")
    W("- 列: 描いた型抜き（`view_masks.json`）/ 解析（`c2nb_see.json`）。「射影」= 遮る物を除いた解析の値（何が隠しているかの読み）。")
    W("")
    W("| 框 | 場所（カメラのコアからの距離） | 闘技場の床 描いた / 解析（射影） | 制圧の光 描いた / 解析 | うち床の線 描いた / 解析 | うち高い印 描いた / 解析 | コア 描いた / 解析 |")
    W("|---|---|---|---|---|---|---|")
    for nm in OUTER + INNER + ("d1", "d2", "d2m", "d4", "d5", "d6"):
        m = M.get(nm, {})
        s = SEE["views"].get(nm)
        if not m or not s:
            continue
        W("| %s | %s（%.0fm） | **%s** / %s（%s） | %s / %s | %s / %s | %s / %s | %s / %s |" % (
            nm, LAB[nm], s["dist"], pct(m["arena"]["frac"]), pct(s["arena"]["frac"]), pct(s["arena"]["frac_raw"]),
            pct(m["zone"]["frac"]), pct(s["zone"]["frac"]), pct(m["zline"]["frac"], 3), pct(s["zline"]["frac"], 3),
            pct(m["mark"]["frac"]), pct(s["mark"]["frac"]), pct(m["core"]["frac"]), pct(s["core"]["frac"])))
    W("")
    W("- 2 つの計器の差が大きい框（例 d2m のコア %s / %s・m1 の床 %s / %s）= 解析の計器が遮る物として数えない**結晶の群生**（陰の結晶列 = 地上 9m・水道橋の上と口の柱の頭の結晶）が前に立つ所。"
      "外環の 4 点の床と高い印は両者がほぼ一致（床 ≈ 0・高い印 %s / %s）= 外環からの結論は計器に依らない。" % (
          pct(M["d2m"]["core"]["frac"]), pct(SEE["views"]["d2m"]["core"]["frac"]), pct(M["m1"]["arena"]["frac"]), pct(SEE["views"]["m1"]["arena"]["frac"]),
          pct(sum(M[n]["mark"]["frac"] for n in OUTER) / 4), pct(sum(SEE["views"][n]["mark"]["frac"] for n in OUTER) / 4)))
    W("- **床が見え始める所**: 口と口の間 = 中環（m1・カメラ r 111 = 中環の内の縁の 10m 外）で %s / 中央の口 = 中継の辻（m2・r 111）で %s・坂の上（m3・r 95）で %s・坂の途中（d4・r 85）で %s / 東西の口 = サブ拠点（d6・r 111）で %s。"
      "外環（r 218）・側面の道（d2・d2m = r 138〜169）・青の出撃点（d1 = 187m）は 0%%。= **中環が境目**（中環に出ると床が見え、外環と側面の道からは見えない）。" % (
          pct(M["m1"]["arena"]["frac"]), pct(M["m2"]["arena"]["frac"]), pct(M["m3"]["arena"]["frac"]), pct(M["d4"]["arena"]["frac"]), pct(M["d6"]["arena"]["frac"])))
    W("")
    # ------------------------------------------------------------------ ④
    W("## ④ 床が外周から見えないことの手当て 2 つ")
    W("")
    W("### ④-1 高い所の制圧の印（推奨）= コアの上の光の輪 B が制圧の状態で色を変える")
    W("")
    rb = c2["ringB"]
    W("- 形: 光の輪 B = 頂 + 16m（z %.1f）・R %.0fm・管の太さ %.1fm（docs/80 §2.1 の「コアの上の光の輪」）を 8 区画に分け、**中立 = コアの菫 / 青が制圧 = チームの青 / 赤が制圧 = チームの赤 / 争奪 = 区画を青と赤で交互**（UE では交互にゆっくり回す）。"
      "光の輪 A（頂 + %.0fm・R %.0f・白）は飾りのまま。床の光の線（ZONE）も同じ色で変わる（近くからの読み）。" % (rb[0], rb[1], rb[2], c2["ringA"][0] - c2["core"]["apex"], c2["ringA"][1]))
    W("- 外環の 4 点から: 高い印は画面の **%s**（描いた・4 点の平均）= コア（%s）と同じ桁。空を背にする（上から %s〜%s%%）= 山や中環に隠れない。" % (
        pct(sum(M[n]["mark"]["frac"] for n in OUTER) / 4), pct(sum(M[n]["core"]["frac"] for n in OUTER) / 4),
        min(M[n]["mark"]["bbox"][2] for n in OUTER), max(M[n]["mark"]["bbox"][3] for n in OUTER)))
    W("")
    W("- 状態ごとの描画 = `designer\\out_c2nb_st_<状態>\\`（外環の 4 点だけ・同じ 1600 × 900・32）。ΔE = 型抜きの中と、まわりの輪（14px）の平均の Lab の差（【この表で足した派生の数】= 明るさの差が出ない逆光の框でも色で読めるか）。")
    W("")
    W("| 状態 | 框 | 高い印の L*・彩度・色相・白飛び・まわりとの差 | ΔE | 目安（彩度 ≥ 25・白飛び ≤ 20%・差 ≥ +10） | チームの色相との差（青 / 赤） |")
    W("|---|---|---|---:|---|---|")
    th_b = [M[n]["glow"]["team"]["h"] for n in ("d1", "d2", "d3") if M[n]["glow"]["team"] and M[n]["glow"]["team"].get("h") is not None]
    th_r = [M[n]["glow"]["team"]["h"] for n in ("d1R", "d2R", "d3R") if M.get(n) and M[n]["glow"]["team"] and M[n]["glow"]["team"].get("h") is not None]

    def hdiff(v):
        if v and v.get("h") is not None and th_b and th_r:
            return "%.0f° / %.0f°" % (min(abs(((v["h"] - x) + 180) % 360 - 180) for x in th_b), min(abs(((v["h"] - x) + 180) % 360 - 180) for x in th_r))
        return ""
    rows4 = [("中立", OUT, "mark"), ("青が制圧（強さ %.1f）" % C.STATE_EK["blue"], ST["blue"], "mark"), ("赤が制圧（強さ %.1f）" % C.STATE_EK["red"], ST["red"], "mark"),
             ("争奪（青の区画・🔴 青の強さ 2.4 = 直す前の値で描いた）", ST["contested"], "markA"), ("争奪（赤の区画）", ST["contested"], "markB"),
             ("比べる案: コアの色（青が制圧）", ST["coreblue"], "core"),
             ("（A/B）青が制圧・強さ 2.4 = 直す前", "out_c2nb_st_blue_ek24", "mark")]
    for st, d, g in rows4:
        MM = J(d, "view_masks.json")
        if not MM:
            W("| %s | — | （描いていない） | — | — | — |" % st)
            continue
        for n in OUTER:
            v = MM.get(n, {}).get("glow", {}).get(g)
            e = dE(d, n, g)
            W("| %s | %s | %s | %s | %s | %s |" % (st, n, fg(v), ("%.0f" % e) if e is not None else "—", ok(glow_ok(v)), hdiff(v)))
    W("")
    W("- 争奪の青の区画は「青が制圧」と同じ材の値（MARK の色と強さ）= いまの値（強さ %.1f）の読みは「青が制圧」の行。争奪の描画は青の強さを下げる前（2.4）に描いた（下の A/B の行と同じ値 = 彩度 24〜25 で境目）。" % C.STATE_EK["blue"])
    cb = J(ST["coreblue"], "view_masks.json")
    if cb:
        W("- 🔴 逆光の框（ge = 東の門 → 西）では、比べる案（コアの色）の方が読める（コアは山と遠景を背にする = 彩度 %.0f・差 %+.1f）。高い印は空を背にするので太陽の方位では空に負ける（彩度 %.0f・差 %+.1f）。"
          "手当ての候補 = 印の管を太く・印の内側を暗く縁を明るく（UE の材）・コアの台の縁に状態の色の帯を足す = 逆光のコア（R16）と一緒に後の工程。" % (
              cb["ge"]["glow"]["core"]["C"], cb["ge"]["glow"]["core"]["dL"], J(ST["blue"], "view_masks.json")["ge"]["glow"]["mark"]["C"], J(ST["blue"], "view_masks.json")["ge"]["glow"]["mark"]["dL"]))
        W("- 比べる案（コアそのものを制圧の色にする）: 外環の 4 点でコアは画面の %s（高い印 %s の約 %.1f 倍）だが、コアをチームの色にするとコアとチームの色相の差（≥ 40°）の規則を自分で破る・"
          "中立のときにしか「コアの菫」が見えない = コアの見分け（盤面の主）と状態の印が同じ物に重なる。→ 推奨は光の輪 B（コアの菫は中立の色として残す）。" % (
              pct(sum(M[n]["core"]["frac"] for n in OUTER) / 4), pct(sum(M[n]["mark"]["frac"] for n in OUTER) / 4),
              (sum(M[n]["core"]["frac"] for n in OUTER) / max(sum(M[n]["mark"]["frac"] for n in OUTER), 1e-9))))
    W("")
    W("### ④-2 外環を高くする（地形の変更 = 依頼主の裁定・描いていない）")
    W("")
    W("- 外環（とカメラ）を +h m 上げたとき、外環の 4 点から闘技場の床・制圧エリアの床の線が見え始める h（解析の計器の二分法・遮る物は同じ）と、コアの中心を通る線の上の閉じた式。坂の長さ = h ÷ tan 8.5° = **%.2f × h**。" % SEE["ramp_per_m"])
    W("")
    W("| 框 | 床の最初の画素（画面の 0.01%）| 制圧エリアの線の最初の画素 | 線の半分が見える | 床の半分が見える | 線の半分に要る坂（片側）|")
    W("|---|---:|---:|---:|---:|---:|")
    for n in OUTER:
        r = SEE["raise"][n]
        W("| %s | +%s m | +%s m | **+%s m** | +%s m | %.0fm |" % (n, r["h_first"], r["h_zone_any"], r["h_zone_half"], r["h_arena_half"], (r["h_zone_half"] or 0) * SEE["ramp_per_m"]))
    W("")
    for k, v in SEE["closed"].items():
        W("- 閉じた式（%s・手前側）: コアの足元が見えるのに +%.1fm / 制圧エリアの外の縁 +%.1fm / 闘技場の手前の縁 +%.1fm。" % (k, *v.values()))
    hz = max(SEE["raise"][n]["h_zone_half"] for n in OUTER)
    L1 = hz * SEE["ramp_per_m"]
    th_g = math.atan(hz / 80.0)
    d_ramp = L1 * (1 / math.cos(math.radians(8.5)) - 1)
    d_gate = 80.0 * (1 / math.cos(th_g) - 1)
    W("- 経路の変化（制圧エリアの線の半分が 4 点すべてから見える +%.1fm で外環を一周上げる場合）: 外環が拠点の円（z %.3f）と門の道（サブ拠点 z %.3f）につながる所に坂が要る = "
      "拠点の両脇に %.0fm（8.5°）× 2 本 × 2 拠点 / 門の道（80m）を坂にすると勾配 %.1f°（8.5° で上げられる上限 = 80 × tan 8.5° = %.1fm）。"
      "外環を通る経路（拠点 → 外環 → 門 → 門の道 → サブ拠点）の 3D の長さは +%.2fm（拠点の脇の坂）+ %.2fm（門の道）= +%.2fm = 帯の外のまま。中央・側面・前進の経路は外環を通らない = 変わらない。"
      "🔴 外環の上でカメラが +%.0fm 高い = 外環の上の撃ち合いが撃ち下ろしの高所になる・坂の 8.5° は C-2N-B の勾配 ≤ 8° の依頼を超える（8° なら坂は %.0fm）= 裁定は依頼主。" % (
          hz, C.Z_PLAZA, C.Z_PLAZA, L1, math.degrees(th_g), 80 * math.tan(math.radians(8.5)), d_ramp, d_gate, d_ramp + d_gate, hz, hz / math.tan(math.radians(8.0))))
    W("")
    cnt = []
    for st, d, g in rows4[:5]:
        MM = J(d, "view_masks.json")
        if MM:
            cnt.append("%s %d/4" % (st, sum(1 for n in OUTER if glow_ok(MM.get(n, {}).get("glow", {}).get(g)))))
    hz0, hz1 = min(SEE["raise"][n]["h_zone_half"] for n in OUTER), max(SEE["raise"][n]["h_zone_half"] for n in OUTER)
    W("**推奨 = ④-1（高い印）**: 地形を変えずに外環の 4 点から画面の %s に写る（空を背にする = 隠れない）。色の目安（彩度・白飛び・まわりとの差）を満たす框 = %s。"
      "満たさないのは太陽の方位を向く框（ge = 東の門 → 西・ose = 南東 → 北西の半逆光）の**まわりとの明るさの差** = 明るい西の空の前では印の明るさが空に負ける（R16 の逆光の框と同じ種類 = 後の工程）。"
      "そこでも ΔE（色の差）は表のとおり残る。④-2 は制圧エリアの線の半分を見せるのに外環を +%.1f〜%.1fm 上げ、拠点と門のつなぎに %.0f〜%.0fm（8.5°）の坂が要る = 地形の変更（依頼主の裁定）。" % (
        pct(sum(M[n]["mark"]["frac"] for n in OUTER) / 4), "・".join(cnt), hz0, hz1, hz0 * SEE["ramp_per_m"], hz1 * SEE["ramp_per_m"]))
    W("")
    # ------------------------------------------------------------------ ⑤
    W("## ⑤ 光の公平と発光（新しい盤面で測り直した・`%s\\view_fair.json`・`view_masks.json`）" % OUT)
    W("")
    W("| 組 | 青 L* | 赤 L* | 陣営の差（≤ ±3%） | 赤を反転して重ねた差 | 暗く潰れた画素 青 / 赤 |")
    W("|---|---:|---:|---|---:|---|")
    mx = 0.0
    for nm in BLUE:
        p = F["pairs"].get(nm)
        if not p:
            continue
        mx = max(mx, abs(p["diff_pct"]))
        W("| %s | %.1f | %.1f | %+.2f%% %s | %.1f | %.1f%% / %.1f%% |" % (nm, p["LA"], p["LB"], p["diff_pct"], ok(abs(p["diff_pct"]) <= 3), p["flip_mad"], 100 * p["darkA"], 100 * p["darkB"]))
    W("")
    W("- 陣営の差の最大 = %.2f%% %s（gw / ge は y 0 の上 = 赤の框は同じ框）。" % (mx, ok(mx <= 3)))
    st_rows = [(nm, F["struct"][nm]) for nm in sorted(F["struct"])]
    worst = min(v["p10"] for _, v in st_rows)
    W("- 構造物の面（COVER・WALL・TRIM・BRIDGE・PIER・CLIFF・CRADLE の画素）の p10 の最小 = **%.1f**（%s）・L* 20 未満の最大 %.1f%% %s（目安 p10 ≥ 20・≤ 5%%）。" % (
        worst, min(st_rows, key=lambda x: x[1]["p10"])[0], 100 * max(v["dark20"] for _, v in st_rows), ok(worst >= 20 and max(v["dark20"] for _, v in st_rows) <= 0.05)))
    sides = F["sides"]["A"]

    def Y(L):
        return ((L + 16.0) / 116.0) ** 3
    dw = dict(sides["W"])
    de = dict(sides["E"])
    for w, e in (("d2m", "d3m"), ("d2", "d3")):
        W("- 西 / 東（%s / %s）: 西 L* %.1f（p10 %.1f）・東 L* %.1f（p10 %.1f・潰れ %.1f%%）= 東は輝度 %+.0f%% %s・暗い側の p10 ≥ 20 %s。" % (
            w, e, dw[w]["L"], dw[w]["L_p10"], de[e]["L"], de[e]["L_p10"], 100 * de[e]["dark"], 100 * (Y(de[e]["L"]) / Y(dw[w]["L"]) - 1), ok(de[e]["L"] < dw[w]["L"]), ok(de[e]["L_p10"] >= 20)))
    W("- 太陽が画面に入るか: 全経路・青 / 赤・加速時とも 0%%（② の表）。真上の框の道の L* = %.1f（露出の規則 45 ± 3 %s）。" % (F["road"]["top"]["med"], ok(abs(F["road"]["top"]["med"] - 45) <= 3)))
    W("")
    W("| 框 | コア（L*・彩度・色相・白飛び・差） | コアとチームの色相の差（青 / 赤） | チーム色 | 結晶 | 目安（コア・チーム・結晶） |")
    W("|---|---|---|---|---|---|")
    tb = [M[n]["glow"]["team"]["h"] for n in ("d1", "d2", "d3") if M[n]["glow"]["team"] and M[n]["glow"]["team"].get("h") is not None]
    tr = [M[n]["glow"]["team"]["h"] for n in ("d1R", "d2R", "d3R") if M[n]["glow"]["team"] and M[n]["glow"]["team"].get("h") is not None]
    bad = []
    for nm in [x for b_ in BLUE for x in ((b_, b_ + "R") if b_ in ("d1",) else (b_,))]:
        g = M[nm]["glow"]
        core = g.get("core")
        hd = "—"
        if core and core.get("h") is not None and tb and tr:
            hb = min(abs(((core["h"] - x) + 180) % 360 - 180) for x in tb)
            hr = min(abs(((core["h"] - x) + 180) % 360 - 180) for x in tr)
            hd = "%.0f° / %.0f° %s" % (hb, hr, ok(hb >= 40 and hr >= 40))
        # チーム色の目安は d1 / d1R（拠点の出撃点 = チーム色が近くで写る框）だけに当てる（C-2N §11.4 (6) と同じ規則）。ほかの框のチーム色は参考
        oks = [glow_ok(g.get(k)) for k in ("core", "crystal") if g.get(k) and "L" in g.get(k)]
        if nm in ("d1", "d1R") and g.get("team") and "L" in g.get("team"):
            oks.append(glow_ok(g.get("team")))
        if core and core.get("h") is not None and tb and tr:
            oks.append(hb >= 40 and hr >= 40)
        if not all(oks):
            bad.append(nm)
        W("| %s | %s | %s | %s%s | %s | %s |" % (nm, fg(core), hd, fg(g.get("team")), "" if nm in ("d1", "d1R") or not (g.get("team") and "L" in g.get("team")) else "（参考）",
                                               fg(g.get("crystal")), ok(all(oks))))
    W("")
    W("- チーム色の目安は d1 / d1R だけ（C-2N §11.4 (6) と同じ）。ほかの框のチーム色は参考 = 例 gw は框の両端の青と赤の拠点を 1 つの型抜きで平均する（色相が青と赤の間に出る）・m1 は遠くの拠点の 0.01%。")
    W("- チームの色相（同じ回の team の型抜き）: 青 %s / 赤 %s。目安を満たさない框: %s。" % (
        "・".join("%.0f°" % x for x in tb), "・".join("%.0f°" % x for x in tr), "・".join(bad) if bad else "なし"))
    why = {"d2m": "コアは画面の右の縁に %s だけ（弧の 50%% の框 = 西 / 東の明るさの計器）・すぐ上に光の輪 = まわりとの差だけ足りない" % pct(M["d2m"]["core"]["frac"]),
           "d6": "太陽の方位（西）を向く逆光の框 = R16（後の工程・依頼主の承認で触らない）", "ge": "東の門 → 西 = d6 と同じ逆光（R16）",
           "gw": "（コアは満たす）"}
    for nm in bad:
        if nm in why:
            W("  - %s: %s" % (nm, why[nm]))
    W("")
    W("- 🔴 コアの材を直した（直し 2 の値では山の形で色相が 305〜313° = チームの青 268.7° から 36〜44° に割れた = 日陰の面を見る框ほど青へ寄る）: "
      "体 (0.05, 0, 0.26) → **(%.2f, %.2f, %.2f)**・粗さ 0.25 → **%.2f**（空の映り込みを減らす = 框ごとの色相の幅 8° → 6°）・発光 (0.50, 0.19, 1.00) → **(%.3f, %.2f, %.2f)**（窓の真ん中へ）・強さ %.2f のまま。"
      "試し（960 × 540・16・同じ 9 框）: 体を暗く → 幅 6° / 赤を足す → 309〜316° / 強さ 1.95 → まわりとの差は全框 ≥ +10 だが色相 309〜320°・彩度 24 = 窓と彩度を割る（`out_c2nb_t3a〜t3f`）。"
      "🔴 最後の解像度（1600 × 900・32）では同じ値で色相が約 +1.5° 赤へ寄る（0.59 で 310〜317° = 近い框が赤から 38.9〜39.5°）→ 発光の赤を 0.562 に（`out_c2nb_t4` = 13 框で 309.0〜315.5°）。"
      "高い印の中立の色もこの菫（同じ値）。" % (tuple(C.MATS["CORE"]["base"]) + (C.MATS["CORE"]["rough"],) + tuple(C.MATS["CORE"]["emis"]) + (C.MATS["CORE"]["ek"],)))
    W("")
    W("## ⑥ 材の類（CC の依頼 = 外周から中心の見えを UE の同じランの A/B で測るための別の類）")
    W("")
    W("| 類 | 覆う物 | 材の値 | 型抜き（描く道具） |")
    W("|---|---|---|---|")
    W("| `ARENA` | 闘技場の床 = クレーターの床（r %.1f〜50・z %.1f）の上面と 0.4m の縁（坂は含まない = 坂は ROAD）| PLAZA と同じ値（base・rough・metal・言葉）| arena（と露出の計器の road）|" % (c2["r_in"], c2["z_arena"]))
    W("| `ZONE` | 制圧エリアの床の光の線 2 本（r %.1f・幅 0.4m / r %.1f・幅 0.6m = 判定の縁）| 中立 = コアの菫（発光 ek %.1f・筋）。制圧で青 / 赤 | zline・zone |" % (c2["r_in"] + 0.6, c2["r_out"], C.ZONE_EK["neutral"]))
    W("| `MARK` / `MARK2` | 高い所の制圧の印 = 空の光の輪 B（頂 + 16m = z %.1f・R %.0f・管 %.1fm）の 8 区画の偶数 / 奇数（争奪で青 / 赤の交互）| 中立 = コアの菫（ek %.1f・筋）| mark・zone |" % (
        c2["ringB"][0], c2["ringB"][1], c2["ringB"][2], C.STATE_EK["neutral"]))
    W("| `GLOW_W`（変えていない）| 空の光の輪 A（頂 + 10m・R 24・白 = 飾り・制圧の光ではない）・遮蔽の輪と闘技場の縁の線・道の縁の線・水道橋の縁の光 | 直し 2 のまま | （型抜きなし）|")
    W("")
    W("- 「制圧の光」= `ZONE` + `MARK` + `MARK2`。CC の例の名前（ZONE_GLOW / HALO_GLOW）ではなく上の名前にした（作業場所の道具・発注表・型抜きがこの名前で通っている）。🔴 リポジトリの `c2n_kit.CLASSES` にこの 4 つが無いと `B.M[\"ARENA\"]` で落ちる。"
      "`export_ue.py` の `NO_SHADOW` に ZONE・MARK・MARK2 を足すのが要るかは CC が決める（光の筋 = 影を落とさない方が絵と同じ）。")
    W("- 盤面の名前: `design_c2nb.BOARD_LABEL = \"%s\"`（HUD が読む）。" % C.BOARD_LABEL)
    W("")
    W("## ⑦ 道具（作業場所 `c2nb\\` の中・リポジトリの外）と直した物")
    W("")
    W("| ファイル | 中身 |")
    W("|---|---|")
    W("| `designer\\design_c2nb.py` | 🔴 盤面 C2NB の真実源（`make(core_h, state, mark_mode)`・`build()`）。材の表 = `MATS`（design_default.MATS + ARENA・ZONE・MARK・MARK2）。`export_ue.py` が読む `zone_r`・`zone_r_in`・`core_base_r`・`SPOKES` を持つ |")
    W("| `designer\\c2nb_route.py` | 経路（格子の最短路）・走れる面の上の当たりの検査 `solids_on_walk`・面の高さ `z_at` |")
    W("| `designer\\c2nb_view.py` | 解析の計器（対象の類が画面の何 % に写るか）|")
    W("| `designer\\c2nb_route_ctl.py` / `c2nb_view_ctl.py` | 陽性対照（経路の道具を C-2N の N2 に当てる = 166.6 / 198.8 / 92.4m・解析の計器を C-2N の N1 に当てる = 描いた型抜きと一致）|")
    W("| `designer\\out_c2nb_t1`〜`t4\\`・`out_c2nb_st_blue_ek24\\` | 試しの描画（A/B の記録: t1 / t2 = 960 × 540・16 の全框と輪 A の高さ・t3a〜t3f = コアの材・t4 = 最後の解像度でコアの赤 0.562・st_blue_ek24 = 青の印の強さ 2.4）|")
    W("| `designer\\c2nb_cand.py` → `c2nb_cand.json` / `c2nb_see.py` → `c2nb_see.json` / `c2nb_cc_checks.py` → `c2nb_cc_checks.json` | ① の候補 / ③④ の解析・外環を上げる高さ / CC の道具の検査（陽性対照つき） |")
    W("| `designer\\order_c2nb.py` → `order_c2nb.md` | 材の表・発注表・英語のプロンプト・頼む順・面数 |")
    W("| `kit\\`（リポジトリ tools/c2n/kit の写し）| 🔴 CC が写すこと: `c2n_kit.CLASSES` に ARENA・ZONE・MARK・MARK2 / `bl_render.py` の型抜きに arena・zone・zline・mark・markA・markB（ARENA は road にも）と既定の材 / `run.py` の型抜きの数と発光の計器（`[C2NB-SEE]`）/ `c2n_post.COL` の ARENA。元の写し = `kit_orig\\` |")
    W("")
    W("## ⑧ 揺らぎ・裁定待ち・残り（[F]）")
    W("")
    W("- **R5（RELIC_01）**: 山の形（R15）には冠の空洞が無い → C2NB では置いていない・コアの発注のプロンプトからも空洞を外した（no hollow chamber）。残すなら頂か台の前 = **Ric の裁定待ち**。")
    W("- **制圧エリアの面積 %.0f m²（C-2N の %+.0f%%）**: 環の幅 12m を保った設計の判断。面積を C-2N に合わせるなら幅 %.1fm（① の 4）= 裁定で変えられる。" % (
        c2["zone_area_formula"], 100 * (c2["zone_area_formula"] / 1102.0 - 1), math.sqrt(1102.0 / math.pi + c2["r_in"] ** 2) - c2["r_in"]))
    W("- **胸壁を空洞の上だけにした分の側面の隠れ方は測っていない**（§2.2 の「中央レーンの中ほどから 0%」は直し 2 の胸壁の数）= 建てる版の bot と射線で確かめる。")
    W("- **コアのまわりとの差が目安を割る框**（d2m %+.1f・d6 %+.1f・ge %+.1f）と、**太陽の方位を向く框での高い印**（ge・ose）= 逆光（R16）と同じ種類 = 後の工程。d2m はコアが画面の縁に少しだけ写る框。" % (
        M["d2m"]["glow"]["core"]["dL"], M["d6"]["glow"]["core"]["dL"], M["ge"]["glow"]["core"]["dL"]))
    W("- **争奪の描画は青の強さ 2.4（直す前）で描いた** = 同じ材の値のいまの読みは「青が制圧（強さ %.1f）」の行。描き直していない（CC の性能計測のため GPU を返した後）。" % C.STATE_EK["blue"])
    W("- **外環を上げる案（④-2）は数だけ**（描いていない）= 地形の変更は依頼主の裁定。")
    W("- **CC へ**: ① `design_c2nb.py` は `c2nb_route.py` を import する（一緒に写す）。経路の覚え `c2nb_routes_cache.json` は設計と同じフォルダに書かれる（リポジトリに写すと designer に生成物が出る = 置き場は CC が決める）。"
      "② `c2n_kit.CLASSES` に ARENA・ZONE・MARK・MARK2 を足す（無いと設計が落ちる）。③ CC が凍結した後に変えた値は **STATE_EK・ZONE_EK の青 2.4 → %.1f だけ**（CORE の発光 (%.3f, %.2f, %.2f) は通知済み）。"
      "④ 制圧の光（ZONE・MARK・MARK2）を `export_ue.py` の NO_SHADOW に入れるかは CC が決める。" % ((C.STATE_EK["blue"],) + tuple(C.MATS["CORE"]["emis"])))
    io.open(os.path.join(H, "..", "c2nb_numbers.md"), "w", encoding="utf-8").write("\n".join(out) + "\n")
    print("\n".join(out[:12]))


if __name__ == "__main__":
    main()
