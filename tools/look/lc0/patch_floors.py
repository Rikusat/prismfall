# -*- coding: utf-8 -*-
# data/gate_floors.json: 盤面 B の画素の基準（ccfreeze.*）を足す + PE の凍結の基準を登録し直した記録（L-B を閉じる・Ric 2026-11-13）
import io, json, copy
p = r"C:\Users\佐藤　陸\prismfall\prismfall\data\gate_floors.json"
d = json.load(io.open(p, encoding="utf-8"))
F = d["floors"]

HOW = ("同じ既定（最後のビルド）を 2 ラン × 同じランの中の 2 回（A・A2）= 17 框 × 4 枚（scratch の lc0/a1・a2）。床 =（最大 − 最小）/ 基準 の 17 框の最大。"
       "置いたカメラの框（世界は止まっている = CCRig 8）なので揺れは小さい")
NEG = ("同じランの中の xgear.GearShadow 1（機体の本体が影を落とす）= 4 框で平均 3〜5% 差 ❌ / xgear.LB 0（C-2N-G の見え）= 27 件 ❌ / "
       "設定の改ざん（--tamper = CC.AOMin +1.0）❌ / 別ランの同じ既定（a1）✅")
BASE_FROM = "L-B を閉じる版（腰壁 2 体・加速の揺れなし・機体は影を落とさない）= Ric の合格の見え（R 群・2026-11-13）の 17 框（scratch の lc0/a2・状態 A）= REPORT_LB_4"


def entry(metric, floor, thr, base_note):
    return {
        "gate": "xgear_cc_freeze",
        "metric": metric,
        "floor": floor,
        "threshold": thr,
        "floor_pct_of_threshold": round(100.0 * floor / thr, 1),
        "power": None,
        "note": "L-B（2026-11-14）: 盤面 B（XGear_CCK_HaloB）の画素の基準を初めて登録した。撮り方 = py -3 tools/xgear_cc_freeze.py --capture（17 框・状態 A + 類の色）。" + base_note,
        "measured": {"version": "L-B", "date": "2026-11-14", "samples": 4, "how": HOW},
        "power_note": "陰性対照 = " + NEG,
        "negative_control": "lc0/a2 の状態 B1（xgear.GearShadow 1）・B4（xgear.LB 0）",
        "baseline": {"value": None, "from": BASE_FROM, "registered": "2026-11-14", "version": "L-B", "previous": None},
    }


F["ccfreeze.mean"] = entry("基準画との平均輝度の比（17 框のそれぞれ）", 0.002, 0.02,
                           "床 0.19%（d1 の 141.43〜141.70）・許容 2%")
F["ccfreeze.mean"]["baseline"]["value"] = "框ごと = C:/UE/XGear5/Saved/Screenshots/XGearCCBaseline/cc_freeze.json（例 d3m 151.27・d3mR 149.54・vf 169.06）"
F["ccfreeze.bright"] = entry("基準画との明るい画素（≥ 200）の割合の比（分母の下限 0.5%）", 0.015, 0.10,
                             "床 1.5%（osw の 8.53〜8.66%）・許容 10%")
F["ccfreeze.bright"]["baseline"]["value"] = "框ごと（例 vf 15.96%・xcc 32.59%・d3m 4.19%）"
F["ccfreeze.top02"] = entry("基準画との上位 0.2% の平均輝度の比", 0.0005, 0.02,
                            "床 0.05% 未満（4 枚とも同じ値に丸まる）・許容 2%")
F["ccfreeze.top02"]["baseline"]["value"] = "框ごと（例 vf 244.7・d3m 241.3）"
F["ccfreeze.rules"] = {
    "gate": "xgear_cc_freeze",
    "metric": "見えの決まり（向きのある絶対の線・基準からの差ではない）",
    "floor": None,
    "threshold": "暗い東の下限 d3m・d3mR の L* p10 ≥ 37 / 白飛びの芯 ≤ 1.5%（8 框の中央値）/ 主色 ≥ 0.50 かつ 主色 + 暖色 ≥ 0.90",
    "note": ("L-B（2026-11-14）: 登録のときの値 = p10 44.0 / 42.9・白飛びの芯 0.88%・主色 0.548（+ 暖色 = 0.925）。別ランの同じ既定（a1）= 44.1 / 42.8・0.87%・0.549（0.927）。"
             "🔴 検査の向き: 主色の決まりは docs/80 §13.11 で書き直した形（夕暮れの暖色を主色の外の違反に数えない = 主色 ≥ 0.50 かつ 主色 + 暖色 ≥ 0.90）。"
             "ほかの線（p10 ≥ 37・白飛びの芯 ≤ 1.5%）の向きは変えていない"),
    "measured": {"version": "L-B", "date": "2026-11-14", "samples": 2, "how": "lc0/a1・a2 の状態 A（同じ既定・別ラン）"},
}

NOTE = (" ｜ 🔴 L-B 追記（2026-11-14・Ric 合格 = R 群・L-B を閉じる）: 走路の材（石の肌理・縁の線の光の溜まり）が入った見えで登録し直した。"
        "撮った 3 本（capture_cmd は変えていない・最後のビルド）= 平均 23.56 / 32.55 / 27.52・発光画素 2.44 / 5.20 / 3.18%・上位 0.2% 241.2 / 245.4 / 242.1。"
        "前の基準（28.56・4.34%・241.6）に対して 1 本目は発光画素が 44% 差で ❌（床がしきい値を超える撮り方 = C-102 のまま）。"
        "基準にした枚 = 3 本の平均の中央（pe3）。同じ撮り方の xgear.LB 0（前）= 36.71・4.85%（1 本 = 揺れの内で、L-B の分はこの検査では分けられない）。"
        "前の基準は scratch の lc0/pe_baseline_before_LB に控えた。新しい基準に対して pe1 ✅・pe2 ❌（発光画素 64% 差）・設定の改ざん ❌")
for k, val, prev in (("pefreeze.mean", 27.52, 28.561), ("pefreeze.bright", 3.18, 4.343), ("pefreeze.top02", 242.09, 241.573)):
    e = F[k]
    e["note"] = e.get("note", "") + NOTE
    old = copy.deepcopy(e.get("baseline"))
    e["baseline"] = {"value": val, "from": "L-B を閉じる版（Ric 合格の見え・2026-11-13 の R 群）の確認部屋 t=20 の 3 本の中央の 1 枚（lc0/pe3）= REPORT_LB_4",
                     "registered": "2026-11-14", "version": "L-B", "previous": old}
    print(k, "baseline", (old or {}).get("value"), "->", val)

io.open(p, "w", encoding="utf-8", newline="\n").write(json.dumps(d, ensure_ascii=False, indent=1) + "\n")
print("ok", len(F))
