# -*- coding: utf-8 -*-
"""C-4H 段 7（設計の役）: サブ拠点の結晶の樹の kit への組み込み = 置き換え（前の形 → 後の形・各 1 か所）+ 新しいファイル。
   読む者 = tools/look/c4h/apply_subtree7.py（--check / 当てる / --revert / --root）。
   P   = [(木の中の相対パス, [(前の形, 後の形), …])]
   NEW = [(木の中の相対パス, 中身)]（中身 = subtree7/kit_new/crystal_tree.py）"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))

# ---------------------------------------------------------------- crystal_gen2.py: 面の表を書く直前に樹を足す（末尾の行）
CG2_OLD = '''    u16 = tab.encode()
    os.makedirs(gen_dir, exist_ok=True)
    png = os.path.join(gen_dir, "CRYSTAB.png")'''
CG2_NEW = '''    # ---- 🔴 C-4H 段 7: サブ拠点の結晶の樹（crystal_tree.py・docs/78 §5c.5）= 面の表の末尾へ足す（前の行の番号は変えない = 前の結晶の glb はバイト一致）。
    #      中州の台座（設計の当たり isle_ped_*）が無い設計は何もしない。帯の決まり・鏡映が外れたら建てない
    if any(str(s.get("name", "")).startswith("isle_ped_") for s in (getattr(B, "solids", None) or [])):
        import crystal_tree as CT
        n_rows0 = len(tab.rows)
        st, st_lines = CT.build(B, tab, meshes, emit=emit)
        lines += st_lines
        info["subtree"] = {k_: v_ for k_, v_ in st.items() if k_ != "lines"}
        if st["bad"] or st["mirror_dev_m"] > 1e-6 or st["rows"][0] != n_rows0:
            for ln in lines:
                print(ln)
            raise SystemExit("🔴 [SUBTREE] 樹が決まりの外（%s）= 建てない" % ("帯: " + ",".join(st["bad"]) if st["bad"] else
                             ("鏡映の違い %.6f m" % st["mirror_dev_m"] if st["mirror_dev_m"] > 1e-6 else "行が表の末尾でない")))
    u16 = tab.encode()
    os.makedirs(gen_dir, exist_ok=True)
    png = os.path.join(gen_dir, "CRYSTAB.png")'''

# ---------------------------------------------------------------- export_ue.py
EX_DIG_OLD = '''             os.path.join(KIT, "crystal_gen2.py"),  # 🔴 L-B 段 1: 結晶 v2 の形と面の表も入力
'''
EX_DIG_NEW = '''             os.path.join(KIT, "crystal_gen2.py"),  # 🔴 L-B 段 1: 結晶 v2 の形と面の表も入力
             os.path.join(KIT, "crystal_tree.py"),  # 🔴 C-4H 段 7: サブ拠点の結晶の樹の形も入力（変えたら必ず建て直す）
'''
EX_CLS_OLD = '''    if ridge1f and "RIDGE1F" in classes and "RIDGE1" in classes:
'''
EX_CLS_NEW = '''    # 🔴 C-4H 段 7: サブ拠点の結晶の樹（SUBTREE_<中州>_T<段>）= 結晶 v2 の材（色の番号 5 = コアの状態の色の作り）・見えだけ（当たり無し）・影を落とす・
    #    群れ = CC_KIT_BOARD（前の光の環と同じ = xgear.CCKitParts のコア 4 / 結晶 1 の切り分けの計測〔lc0 の perf〕に混ぜない。樹の出し入れは xgear.CCSubTree）/
    #    襟（ISL_<中州>_MARK_T<段>）= 前の光の環（ISL_<中州>_MARK）と同じ材の値・見えだけ・影なし。どちらも subtree_tier = 段（18 が CCK_SUBTREE_<段> を焼く）。
    #    前の光の環は類の表を変えない（18 が subtree.tier0 を読んで CCK_SUBTREE_0 を焼く = 樹を出さないときだけ出す）
    subtree_js = None
    st_ = crys2.get("subtree") or {}
    if st_.get("classes"):
        m_core = mats.get("CORE", {})
        for c_, v_ in st_["classes"].items():
            if c_ not in classes:
                continue
            if c_.startswith("SUBTREE_"):
                classes[c_].update({"base": m_core.get("base"), "rough": m_core.get("rough"), "metal": m_core.get("metal"), "emis": m_core.get("emis"), "ek": m_core.get("ek"),
                                    "collide": False, "walk": False, "nanite": False, "shadow": True, "tag": "CC_KIT_BOARD",
                                    "crystal2_of": "SUBTREE", "crystal2_cid": int(st_.get("cid", 5)), "render": True, "subtree_tier": int(v_["tier"]), "subtree_isle": v_["isle"]})
            else:
                old_ = classes.get("ISL_%s_MARK" % v_["isle"]) or {}
                classes[c_].update({k_: old_.get(k_) for k_ in ("base", "rough", "metal", "emis", "ek", "tag")})
                classes[c_].update({"collide": False, "walk": False, "shadow": False, "subtree_tier": int(v_["tier"]), "subtree_isle": v_["isle"]})
        subtree_js = {k_: st_.get(k_) for k_ in ("tiers", "default", "clear_m", "cid", "seed", "phase_deg", "isles", "tier0", "rows", "mirror_dev_m")}
        subtree_js["classes"] = {c_: {k_: v_.get(k_) for k_ in ("isle", "tier", "H", "crystals", "tris", "apex_z", "crown_r", "band", "z_top") if k_ in v_}
                                 for c_, v_ in st_["classes"].items()}
        print("[CC-KIT] 🔴 C-4H 段 7: サブ拠点の結晶の樹 %d 類・襟 %d 類（段 %s・既定の推し T%d）・前の光の環 %s = CCK_SUBTREE_0" % (
            sum(1 for c_ in st_["classes"] if c_.startswith("SUBTREE_")), sum(1 for c_ in st_["classes"] if not c_.startswith("SUBTREE_")),
            "/".join("T%s %sm" % kv for kv in sorted(st_["tiers"].items())), int(st_.get("default", 0)), ",".join(st_.get("tier0") or [])))
    if ridge1f and "RIDGE1F" in classes and "RIDGE1" in classes:
'''
EX_JS_OLD = '''          "crystal2": crys2,
'''
EX_JS_NEW = '''          "crystal2": crys2,
          # 🔴 C-4H 段 7: サブ拠点の結晶の樹（段・帯・鏡映・類）= 記録（18 が tier0 を読む・C++ は類のタグを読む）
          "subtree": subtree_js,
'''

# ---------------------------------------------------------------- 18_build_cc_kit.py
K18_CID_OLD = '''    elif cid >= 2:
        e_ = c.get("emis") or [0.6, 0.5, 1.0]'''
K18_CID_NEW = '''    elif cid == 5:
        # 🔴 C-4H 段 7: サブ拠点の結晶の樹 = コアの結晶の作り（状態の色 State / PulseHold・吸収の土台 = コア）。芯の光の柱は無し（コアの Heart は盤面の軸の物）
        tint = _state_color(m, c, states or {}, -3400, 900)
        hh = 1.0
        cfg = (GEM_ABS_BASE[1], 1.0, 0.0, 0.0)
    elif cid >= 2:
        e_ = c.get("emis") or [0.6, 0.5, 1.0]'''
K18_CALL_OLD = '''            mat = make_gem_mat(f"M_CCK_{name}_{cls}", c, mpc, gem_tab, int(c.get("crystal2_cid") or 2))      # 標の結晶 = 類の発光の色'''
K18_CALL_NEW = '''            mat = make_gem_mat(f"M_CCK_{name}_{cls}", c, mpc, gem_tab, int(c.get("crystal2_cid") or 2), js.get("states") or {})      # 標の結晶 = 類の発光の色 / 🔴 C-4H 段 7: 樹（色の番号 5）= 状態の色'''
K18_TAG_OLD = '''            tags.append(unreal.Name("CCK_CRYS2SRC"))               # 標の元の類 = 結晶 v2 を出す間は見えを隠す
'''
K18_TAG_NEW = '''            tags.append(unreal.Name("CCK_CRYS2SRC"))               # 標の元の類 = 結晶 v2 を出す間は見えを隠す
        if c.get("subtree_tier") is not None:
            tags.append(unreal.Name("CCK_SUBTREE_%d" % int(c["subtree_tier"])))      # 🔴 C-4H 段 7: 樹と襟 = xgear.CCSubTree がその段のときだけ（C++ ShowKitActor）
        if cls in ((js.get("subtree") or {}).get("tier0") or []):
            tags.append(unreal.Name("CCK_SUBTREE_0"))      # 🔴 C-4H 段 7: 前の光の環（レリックのまわり）= 樹を出さないとき（xgear.CCSubTree 0）だけ
'''

P = [
    ("tools/c2n/kit/crystal_gen2.py", [(CG2_OLD, CG2_NEW)]),
    ("tools/c2n/kit/export_ue.py", [(EX_DIG_OLD, EX_DIG_NEW), (EX_CLS_OLD, EX_CLS_NEW), (EX_JS_OLD, EX_JS_NEW)]),
    ("tools/ue/18_build_cc_kit.py", [(K18_CID_OLD, K18_CID_NEW), (K18_CALL_OLD, K18_CALL_NEW), (K18_TAG_OLD, K18_TAG_NEW)]),
]
NEW = [("tools/c2n/kit/crystal_tree.py", open(os.path.join(HERE, "kit_new", "crystal_tree.py"), encoding="utf-8").read().replace("\r\n", "\n"))]
