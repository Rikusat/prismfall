# -*- coding: utf-8 -*-
"""C-4H 段 4（資産の役）: 可動橋の部品（仮の形 → 資産）の kit の置き換え。apply_kit3.py が読む。
   P = [(ファイル, [(前, 後), …])] / NEW = [(ファイル, 中身)]（新しいファイル = tools/c2n/kit/cc_stage5.py）
   🔴 C++ は変えない。前の類（PH_SOLID・PH_STONE）の網と材は 1 バイトも変えない（新しいビットで出し分ける = C-4H の s4_cpier と同じ形）。"""
import io
import os

_HERE = os.path.dirname(os.path.abspath(__file__))
NEW = [("tools/c2n/kit/cc_stage5.py", io.open(os.path.join(_HERE, "cc_stage5.py"), encoding="utf-8").read().replace("\r\n", "\n"))]
P = []

# ================================================================ cc_slots.py（種類とビット = 単一の真実源）
P.append(("tools/c2n/kit/cc_slots.py", [
    ('''    "s4_cpier": (16777216, "PIER", True),         # 道の橋脚（類 PIER の箱 163 = 前からの道 159 + 中州の入口の橋 4）→ CC_CAUSEWAY_PIER_M01・M02・N01・N02（当たり無し）
}
''',
     '''    "s4_cpier": (16777216, "PIER", True),         # 道の橋脚（類 PIER の箱 163 = 前からの道 159 + 中州の入口の橋 4）→ CC_CAUSEWAY_PIER_M01・M02・N01・N02（当たり無し）
    # 🔴 C-4H 段 4（Ric 2026-11-17 = 可動橋の部品 9 体 = docs/81 E4〜E14）: 仮の形の類（PH_SOLID・PH_STONE）は 1 つも変えずに残し、新しいビットで資産へ出し分ける（tools/c2n/kit/cc_stage5.py）。
    #    組み込み前に戻す = xgear.CCKitAsset 29323511（= C-4H を閉じたときの既定）。既定 = 29323511 + 33554432 + 67108864 = 129986807
    "s5_tower": (33554432, "PH_SOLID", True),     # E4 軸の塔 CC_TB_TOWER_01（◎ = 物差しの内・塔 1 本 = 3 段 × 4 本）。当たり = 前の箱（類 PH_SOLID・見えだけ隠す）
    "s5_stone": (67108864, "PH_STONE", True),     # E5 腕・E6 重り・E9 巻き上げ機の小屋（+ 橋脚の材の足）・E10 受け台（当たり無し・腕と重りは倒れた姿の向きで動かない）
}
'''),
]))

# ================================================================ export_ue.py
P.append(("tools/c2n/kit/export_ue.py", [
    # ---- 内容ハッシュ（省略の三条件 ①）: 新しい置き方も入力
    ('''             os.path.join(KIT, "cc_stage2.py"), os.path.join(KIT, "cc_face_fit.py")]  # 🔴 L-B 段 2: 資産の置き方と物差しも入力
''',
     '''             os.path.join(KIT, "cc_stage2.py"), os.path.join(KIT, "cc_face_fit.py"),  # 🔴 L-B 段 2: 資産の置き方と物差しも入力
             os.path.join(KIT, "cc_stage5.py")]  # 🔴 C-4H 段 4: 可動橋の部品の置き方も入力（変えたら必ず建て直す）
'''),
    # ---- 設計の台本の obox（腕・重り・吊りの鎖・葉の部品）を記録する（形は変えない）
    ('''    spec.loader.exec_module(mod)
    B = mod.build()
    B._design_mod = mod      # L-B 段 1: 設計の地面の道具（_ground_index）を結晶 v2 の浮きの検査が使う
''',
     '''    spec.loader.exec_module(mod)
    import cc_stage5 as _S5      # 🔴 C-4H 段 4: 設計の台本が c2p_tools.obox で書く箱（box() の記録に入らない形）を記録する。網へ書く物は変えない
    _S5.obox_begin()
    try:
        B = mod.build()
    except BaseException:
        _S5.obox_end(None)
        raise
    _S5.obox_end(B)
    B._design_mod = mod      # L-B 段 1: 設計の地面の道具（_ground_index）を結晶 v2 の浮きの検査が使う
'''),
    # ---- 置き方と残りの写し（書き出しの前）
    ('''    pier_rest = make_pier_rest(B)  # 🔴 C-4H: 道の橋脚を資産へ替えるとき（xgear.CCKitAsset の s4_cpier）に出す「類 PIER の残り」の類
''',
     '''    pier_rest = make_pier_rest(B)  # 🔴 C-4H: 道の橋脚を資産へ替えるとき（xgear.CCKitAsset の s4_cpier）に出す「類 PIER の残り」の類
    # 🔴 C-4H 段 4: 可動橋の部品（仮の形 → 資産 = cc_stage5）。置き方と残りの写し（PXA_S5_*）を書き出しの前に作る。可動橋の無い設計 = 何もしない
    import cc_stage5 as S5
    s5res = S5.build(B) if any(b_["base"].startswith("tb_") for b_ in (getattr(B, "boxes", None) or [])) else None
    s5rest = S5.make_rest(B, s5res, K) if s5res else {}
    for c_, v_ in s5rest.items():
        print("[CC-KIT] 類 %s（資産のときだけ出す手続きの形・元 = 類 %s）: 三角形 %d%s" % (c_, v_["src"], v_["tris"], ("（%s の %d − 資産へ替えた形 %d）" % (v_["src"], v_["src_tris"], v_["dropped"])) if "src_tris" in v_ else "（巻き上げ機の小屋の足 %d = 段丘から床まで）" % v_.get("feet", 0)))
'''),
    # ---- 類の表: 仮の形の類 = s5 のビットが切のときだけ出す / 残りの写し = 入のときだけ出す
    ('''    # 🔴 C-2N-E: 見えの仮の形の元の類に本体が無い類（GUNMETAL・縁の岩を全部 PX へ出した ROCK）= 材だけ作る
    mat_only = {}
''',
     '''    if s5rest:
        # 🔴 C-4H 段 4: 仮の形の類 PH_SOLID（軸の塔 + レリックの台座）・PH_STONE（腕・重り・吊りの鎖・小屋・受けの塔・受け台）= 種類 s5_* のビットが切のときだけ出す
        #    （18 が CCK_PX + CCK_SLOTBIT のタグを焼く・網と材と当たりは前のまま = 隠れても当たる）。残りの写し = 資産のときだけ出す手続きの形（PXA・当たり無し）
        for c_, (src_, kind_) in (("PXA_S5_TOWER_PH_SOLID", ("PH_SOLID", "s5_tower")), ("PXA_S5_STONE_PH_STONE", ("PH_STONE", "s5_stone")), ("PXA_S5_STONE_PIER", ("PIER", "s5_stone"))):
            if c_ in classes and src_ in classes:
                classes[c_].update({k_: classes[src_][k_] for k_ in ("base", "rough", "metal", "emis", "ek", "nanite", "shadow", "tag")})
                classes[c_].update({"collide": False, "walk": False, "mat_cls": src_, "px": "PXA", "slot_kind": kind_, "s5_rest_of": src_})
        for src_, kind_ in (("PH_SOLID", "s5_tower"), ("PH_STONE", "s5_stone")):
            if src_ in classes:
                classes[src_]["px_swap"] = kind_
    # 🔴 C-2N-E: 見えの仮の形の元の類に本体が無い類（GUNMETAL・縁の岩を全部 PX へ出した ROCK）= 材だけ作る
    mat_only = {}
'''),
    # ---- 段 2 の後ろへ可動橋の部品のインスタンス（物差しで外れたら建てない）
    ('''    inst = inst + s2["instances"]
    if srep.get("missing"):
''',
     '''    inst = inst + s2["instances"]
    if s5res:
        # 🔴 C-4H 段 4: 可動橋の部品（cc_stage5）。◎ 軸の塔は置いた後の頂点で物差しを測り直す（機体の帯 ±10cm）= 外れたら建てない
        s5_lines, _r5a, _r5b, s5_bad = S5.verify(s5res)
        for ln in s5res["lines"] + s5_lines:
            print(ln)
        if s5_bad:
            raise SystemExit("🔴 C-4H 段 4: 軸の塔の資産が物差し（機体の帯 ±10cm）の外（上の [S5-RULER] の行）= 建てない")
        s5_missing = sorted({i["key"] for i in s5res["instances"] if A.get(i["key"], {}).get("missing") or i["key"] not in A})
        if s5_missing:
            raise SystemExit("🔴 C-4H 段 4: 置く資産の conform が無い（%s）= tools/cc_kit_intake.py を先に" % ", ".join(s5_missing))
        inst = inst + s5res["instances"]
    if srep.get("missing"):
'''),
    # ---- 材: 色の偏ったテクスチャ（重りの紫ほか）は表の色相 × テクスチャの輝度（橋脚と同じ枝）
    ('''        if kind == "s4_cpier" and A[key].get("tex_mean") and t.get("base"):
''',
     '''        if s5res and key in S5.TB_TEX_AS_IS and A[key].get("tex_mean"):
            amats[key]["base"] = list(A[key]["tex_mean"])      # 🔴 C-4H 段 4: 資産のテクスチャの色のまま（cc_stage5.TB_TEX_AS_IS・既定 = 無し）
        elif kind in ("s4_cpier", "s5_tower", "s5_stone") and A[key].get("tex_mean") and t.get("base"):
'''),
    # ---- 建材の記録
    ('''          "crystal2": crys2,
''',
     '''          "crystal2": crys2,
          # 🔴 C-4H 段 4: 可動橋の部品（行・数・残りの写し）= 記録（読む者 = 報告と前後の比べ）
          "tb5": ({"lines": s5res["lines"], "report": s5res["report"], "rest": s5rest, "shelf": S5.TB_SHELF} if s5res else None),
'''),
]))

# ================================================================ tools/ue/18_build_cc_kit.py（向き = pitch・roll を読むだけ・C++ は変えない）
P.append(("tools/ue/18_build_cc_kit.py", [
    ('''        a = eas.spawn_actor_from_class(unreal.StaticMeshActor, ue_xyz(i["x"], i["y"], i["z"]), unreal.Rotator(roll=0.0, pitch=0.0, yaw=-float(i["yaw"])))
''',
     '''        # 🔴 C-4H 段 4: 傾けて置く資産（可動橋の腕 = 倒れた姿の向き）は pitch・roll を持つ（UE の度・tools/c2n/kit/cc_stage5.inst_axes）。持たない物は前と同じ 0
        a = eas.spawn_actor_from_class(unreal.StaticMeshActor, ue_xyz(i["x"], i["y"], i["z"]),
                                       unreal.Rotator(roll=float(i.get("roll", 0.0)), pitch=float(i.get("pitch", 0.0)), yaw=-float(i["yaw"])))
'''),
]))
