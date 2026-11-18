# -*- coding: utf-8 -*-
"""C-4H 段 6（資産の役）: 可動橋・受けの部品（仮の形 → 資産）の kit の置き換え。apply_kit6.py が読む。
   P = [(ファイル, [(前, 後), …])] / NEW = [(ファイル, 中身)]（新しいファイル = tools/c2n/kit/cc_stage6.py）
   🔴 C++ は変えない（要る変更は assets_report6.md §C++ に列挙）。前の類と前のインスタンス（段 5 まで）は 1 バイトも変えない（類の表へ鍵 px_swap / pxoff が足されるだけ）。"""
import io
import os

_HERE = os.path.dirname(os.path.abspath(__file__))
NEW = [("tools/c2n/kit/cc_stage6.py", io.open(os.path.join(_HERE, "cc_stage6.py"), encoding="utf-8").read().replace("\r\n", "\n"))]
P = []

# ================================================================ cc_slots.py（種類とビット = 単一の真実源）
P.append(("tools/c2n/kit/cc_slots.py", [
    ('''# 種類 → (xgear.CCKitAsset のビット, 元の類 = 材の表の行・群れ, 既定の見え = ビットが立つ)
''',
     '''# 🔴 C-4H 段 6: 段 6 の 4 種類の既定（True = 既定で資産 = C++ の CCK_PXOFF と CCK_MOVE が入った後 / False = 既定は段 5 のまま = C++ が入る前に content を回すとき）
S6_DEFAULT = True
# 種類 → (xgear.CCKitAsset のビット, 元の類 = 材の表の行・群れ, 既定の見え = ビットが立つ)
'''),
    ('''    "s5_stone": (67108864, "PH_STONE", True),     # E5 腕・E6 重り・E9 巻き上げ機の小屋（+ 橋脚の材の足）・E10 受け台（当たり無し・腕と重りは倒れた姿の向きで動かない）
}
''',
     '''    "s5_stone": (67108864, "PH_STONE", True),     # E5 腕・E6 重り・E9 巻き上げ機の小屋（+ 橋脚の材の足）・E10 受け台（当たり無し・腕と重りは倒れた姿の向きで動かない）
    # 🔴 C-4H 段 6（Ric 2026-11-18 = E 系 13 体を置いた・tools/c2n/kit/cc_stage6.py）: 前の類・前の割り当ては 1 つも変えずに残し、新しいビットで資産へ出し分ける。
    #    組み込み前に戻す = xgear.CCKitAsset 129986807（= 段 5 の既定）/ 段 4 の前 = 29323511。既定 = 129986807 + 2^27 + 2^28 + 2^29 + 2^30 = 2143252727（S6_DEFAULT = True）。
    #    🔴 2^31 は使えない（int32）= これで空きのビットは無い（出し直しの E2・E13・E14 は Ric の合格の後に段 5・段 6 のビットを畳む版で）
    #    🔴 段 6 は C++ の 2 つ（CCK_PXOFF_<ビット> = そのビットが入なら隠す・CCK_MOVE_<名>_LEAF / _ARM = 葉・腕と一緒に動かす）が要る = assets_report6.md §C++。
    #       C++ が入る前に content / ビルドを回すなら S6_DEFAULT = False（既定 = 129986807 のまま・段 6 は xgear.CCKitAsset 2143252727 で出す = 受けの塔の仮の形が重なり、葉の部品は倒れた姿で止まる）
    "s6_support": (134217728, "PH_STONE", S6_DEFAULT),  # 受けの塔 = #40〜#43 の 2 組（動かない・当たり無し・🔴 PXOFF が要る）
    "s6_leaf": (268435456, "PH_STONE", S6_DEFAULT),     # 葉と動く物 = E8 肋・E11 車止め ◎（当たり = 前の葉の箱のまま・CCK_MOVE_<名>_LEAF = C++ が葉の角で回す）
    "s6_fit": (536870912, "PH_STONE", S6_DEFAULT),      # 金具 = E18 塔の頂の軸受け 4・E19 索の留め金具 8（葉 4 = CCK_MOVE_<名>_LEAF・腕 4 = CCK_MOVE_<名>_ARM）
    "s6_corbel": (1073741824, "PH_STONE", S6_DEFAULT),  # E16 葉の先の受け 2（動かない・当たり無し・光の輪 B の外 3m = 結晶とコアに近い・葉が立った姿で宙に浮く = 単独で切れる）
}
'''),
]))

# ================================================================ export_ue.py
P.append(("tools/c2n/kit/export_ue.py", [
    # ---- 内容ハッシュ（省略の三条件 ①）: 新しい置き方も入力
    ('''             os.path.join(KIT, "cc_stage5.py")]  # 🔴 C-4H 段 4: 可動橋の部品の置き方も入力（変えたら必ず建て直す）
''',
     '''             os.path.join(KIT, "cc_stage5.py"),  # 🔴 C-4H 段 4: 可動橋の部品の置き方も入力（変えたら必ず建て直す）
             os.path.join(KIT, "cc_stage6.py")]  # 🔴 C-4H 段 6: 受け・葉・金具の部品の置き方も入力
'''),
    # ---- 置き方と残りの写し（書き出しの前）
    ('''    man = B.export(gen_dir)
    walk_cls = sorted({d["mat"] for d in B.decks if d["walk"]})
''',
     '''    # 🔴 C-4H 段 6: 受け・葉・金具の部品（cc_stage6）。段 5 の置き方（塔・腕）を読む = 段 5 が無い設計は何もしない。残りの写し（PXA_S6_*）を書き出しの前に作る
    import cc_stage6 as S6
    s6res = S6.build(B, s5res) if s5res else None
    s6rest = S6.make_rest(B, s6res, K) if s6res else {}
    for c_, v_ in s6rest.items():
        print("[CC-KIT] 類 %s（資産のときだけ出す手続きの形・元 = 類 %s%s）: 三角形 %d（%s の %d − 資産へ替えた形 %d）" % (
            c_, v_["src"], "・葉と動く" if v_.get("move") else "", v_["tris"], v_["src"], v_["src_tris"], v_["dropped"]))
    man = B.export(gen_dir)
    walk_cls = sorted({d["mat"] for d in B.decks if d["walk"]})
'''),
    # ---- 類の表: 隠す類（px_swap）・PXOFF・残りの写し
    ('''        for src_, kind_ in (("PH_SOLID", "s5_tower"), ("PH_STONE", "s5_stone")):
            if src_ in classes:
                classes[src_]["px_swap"] = kind_
''',
     '''        for src_, kind_ in (("PH_SOLID", "s5_tower"), ("PH_STONE", "s5_stone")):
            if src_ in classes:
                classes[src_]["px_swap"] = kind_
    if s6res:
        # 🔴 C-4H 段 6: 類 BR_*_LEAF(V) = s6_leaf のビットが切のときだけ出す（当たりは前のまま）/ PH_STONE・PXA_S5_STONE_PH_STONE = s6_support が入なら隠す（CCK_PXOFF）/
        #    残りの写し PXA_S6_* = 元の類の材・群れ・影（葉の写しは葉と動く = move・pxof）
        S6.class_flags(classes, s6res, s6rest)
'''),
    # ---- 段 5 の後ろへ段 6 のインスタンス（検算で外れたら建てない）
    ('''        inst = inst + s5res["instances"]
    if srep.get("missing"):
''',
     '''        inst = inst + s5res["instances"]
    if s6res:
        # 🔴 C-4H 段 6: ◎ E11 は置いた後の頂点で物差しを測り直す（葉の傾いた枠）・E16 は結晶の当たりとコアの網に触れない = 外れたら建てない
        s6_lines, s6_bad = S6.verify(B, s6res)
        for ln in s6res["lines"] + s6_lines:
            print(ln)
        if s6_bad:
            raise SystemExit("🔴 C-4H 段 6: 受け・葉の部品が検算の外（上の [S6-RULER]・[S6-E16] の行）= 建てない")
        s6_missing = sorted({i["key"] for i in s6res["instances"] if A.get(i["key"], {}).get("missing") or i["key"] not in A})
        if s6_missing:
            raise SystemExit("🔴 C-4H 段 6: 置く資産の conform が無い（%s）= tools/cc_kit_intake.py を先に" % ", ".join(s6_missing))
        inst = inst + s6res["instances"]
    if srep.get("missing"):
'''),
    # ---- 材: 色の偏ったテクスチャ（表の色相 × テクスチャの輝度）の枝を段 6 へも
    ('''        elif kind in ("s4_cpier", "s5_tower", "s5_stone") and A[key].get("tex_mean") and t.get("base"):
''',
     '''        elif kind in ("s4_cpier", "s5_tower", "s5_stone", "s6_support", "s6_leaf", "s6_fit") and A[key].get("tex_mean") and t.get("base"):
'''),
    # ---- 建材の記録
    ('''          "tb5": ({"lines": s5res["lines"], "report": s5res["report"], "rest": s5rest, "shelf": S5.TB_SHELF} if s5res else None),
''',
     '''          "tb5": ({"lines": s5res["lines"], "report": s5res["report"], "rest": s5rest, "shelf": S5.TB_SHELF} if s5res else None),
          # 🔴 C-4H 段 6: 受け・葉・金具の部品（行・数・残りの写し・棚）= 記録（読む者 = 報告と前後の比べ）
          "tb6": ({"lines": s6res["lines"], "report": s6res["report"], "rest": s6rest, "shelf": S6.TB6_SHELF} if s6res else None),
'''),
]))

# ================================================================ tools/ue/18_build_cc_kit.py（タグと動かせる設定だけ）
P.append(("tools/ue/18_build_cc_kit.py", [
    # ---- 残りの写し（PXA）: 葉と動く印・元の類の名・PXOFF
    ('''    a.set_editor_property("tags", _slot_tags(js, c["slot_kind"], src, extra))
    on = (int(js.get("default_mask", 0)) & int(js["slot_kinds"][c["slot_kind"]]["bit"])) != 0      # 既定でこの種類は資産 / 手続きの足し物を見せるか（🔴 真実源 = cc_slots.KINDS）
    # 🔴 C-2N-G: PXD = 資産にすでにある意匠と重なる手続きの飾り = 既定で出さない（C++ の xgear.CCCrystalDup 1 で前後を比べる）
    a.set_actor_hidden_in_game(True if c["px"] == "PXD" else (on if c["px"] == "PX" else (not on)))
    return a
''',
     '''    # 🔴 C-4H 段 6: 葉と動く残りの写し = CCK_MOVE_<名>_LEAF + CCK_PXOF_<元の類>（C++ が _LOC・_FLR の材をこの名で探す）・動かせる /
    #    CCK_PXOFF_<ビット> = そのビットが入なら隠す（C++ の ShowKitActor = assets_report6.md §C++。読まない C++ = 前と同じ）
    off_ = [int(js["slot_kinds"][k_]["bit"]) for k_ in (c.get("pxoff") or [])]
    if c.get("move"):
        extra = list(extra) + ["CCK_MOVE_" + c["move"], "CCK_PXOF_" + str(c.get("pxof") or src)]
        smc.set_mobility(unreal.ComponentMobility.MOVABLE)
    if off_:
        extra = list(extra) + ["CCK_PXOFF_%d" % b_ for b_ in off_]
    a.set_editor_property("tags", _slot_tags(js, c["slot_kind"], src, extra))
    on = (int(js.get("default_mask", 0)) & int(js["slot_kinds"][c["slot_kind"]]["bit"])) != 0      # 既定でこの種類は資産 / 手続きの足し物を見せるか（🔴 真実源 = cc_slots.KINDS）
    # 🔴 C-2N-G: PXD = 資産にすでにある意匠と重なる手続きの飾り = 既定で出さない（C++ の xgear.CCCrystalDup 1 で前後を比べる）
    hid_ = True if c["px"] == "PXD" else (on if c["px"] == "PX" else (not on))
    if any((int(js.get("default_mask", 0)) & b_) != 0 for b_ in off_):
        hid_ = True
    a.set_actor_hidden_in_game(hid_)
    return a
'''),
    # ---- 資産: 葉・腕と動く印・動かせる
    ('''        ex_ = ["CCK_ASSET", "CCK_AKEY_" + key]
''',
     '''        ex_ = ["CCK_ASSET", "CCK_AKEY_" + key]
        if i.get("move"):
            # 🔴 C-4H 段 6: 葉（<名>_LEAF）・腕（<名>_ARM）と一緒に動く資産 = 倒れた姿の世界の座標に置いた（C++ が集めて動かす = assets_report6.md §C++）
            ex_.append("CCK_MOVE_" + i["move"])
            smc.set_mobility(unreal.ComponentMobility.MOVABLE)
'''),
    # ---- 類（本体）: PXOFF（段 5 の仮の形の類 PH_STONE = s6_support が入なら隠す）
    ('''            a.set_actor_hidden_in_game((int(js.get("default_mask", 0)) & b_sw) != 0)
        if c["walk"]:
''',
     '''            a.set_actor_hidden_in_game((int(js.get("default_mask", 0)) & b_sw) != 0)
        if c.get("pxoff"):
            # 🔴 C-4H 段 6: CCK_PXOFF_<ビット> = そのビットが入なら隠す（受けの塔を資産へ替える s6_support が入 = 類 PH_STONE も隠す。当たりは前のまま）
            b_off = [int(js["slot_kinds"][k_]["bit"]) for k_ in c["pxoff"]]
            tags += [unreal.Name("CCK_PXOFF_%d" % b_) for b_ in b_off]
            if any((int(js.get("default_mask", 0)) & b_) != 0 for b_ in b_off):
                a.set_actor_hidden_in_game(True)
        if c["walk"]:
'''),
]))
