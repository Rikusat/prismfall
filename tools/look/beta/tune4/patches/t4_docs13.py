# -*- coding: utf-8 -*-
# 網の監査 round h の軽い物（文と台帳の注）: L-h3 docs/59 C-382 ⑦ の言い方 / L-h4 台帳の NetSkill の注 / L-h2 ③ の陰性対照を docs/97 に / L-h5 の記録。1 回だけ当てる台本（🔴 書いた後に grep で数える = 記録を実物より先にしない）
import io
import json

# ---- docs/59 C-382 ----
p = "docs/59_Candidate_Ledger.md"
s = io.open(p, encoding="utf-8", newline="").read()
a = "⑦ 見通しの無い割れの陰性対照は 1 台のラン（撮るリグ `popdecoy`）だけ = 形 A の bot の試合では起きなかった / "
b = ("⑦ 見通しの無い割れの陰性対照は、人の機体では 1 台のラン（撮るリグ `popdecoy`）だけ = 形 A では人の機体の見送りは起きなかった"
     "（bot の見送りは形 A のサーバーにも出る = 監査 h 軽-h3。bot の分は聞く手元が無い = 音の側の陰性対照にならない）/ ")
assert s.count(a) == 1
s = s.replace(a, b)
a = "⑨ 試しの口を 2 つ足した（`xgear.CCVfxDo popdecoy`・`xgear.CCRigDroneHuman`・どちらも出荷の版に無い）。"
b = ("⑨ 試しの口を 2 つ足した（`xgear.CCVfxDo popdecoy`・`xgear.CCRigDroneHuman` = どちらも口は出荷の版に無い。ただし RigDroneTick の本体と `RigDroneNextT` は"
     "出荷の版にもコンパイルされる = 呼ぶ所が無く口も 0 = 走らない・前からの RigKill2Tick と同じ形 = 監査 h 軽-h5）。")
assert s.count(a) == 1
s = s.replace(a, b)
io.open(p, "w", encoding="utf-8", newline="").write(s)

# ---- 台帳の NetSkill の注（L-h4）----
p = "data/cc_net_registry.json"
d = json.loads(io.open(p, encoding="utf-8").read())
k = 0
for r in d["replicated"]:
    if r.get("name") == "AXGearCCPawn::NetSkill":
        a = "本人のチームの印が付いた分身だけ（網の監査 f D-1"
        assert r["note"].count(a) == 1
        r["note"] = r["note"].replace(a, "本人のチームの印が付いた分身だけ・倒れた本人は数えない（網の監査 f D-1・g 軽-g1")
        k += 1
assert k == 1
io.open(p, "w", encoding="utf-8", newline="").write(json.dumps(d, ensure_ascii=False, indent=1) + "\n")

# ---- docs/97 §8g: ③ の陰性対照（L-h2）----
p = "docs/97_SFX_Record.md"
s = io.open(p, encoding="utf-8", newline="").read()
a = " `fa_role_warn2`（相手にオペレーター・試しの口 `xgear.CCRigDroneHuman 30`）= 6 / 6 = クライアントで「ドローンに狙われた本人」4 回・札に出ないビット 4 だけのフレーム 232。"
b = (" `fa_role_warn2`（相手にオペレーター・試しの口 `xgear.CCRigDroneHuman 30`）= 6 / 6 = クライアントで「ドローンに狙われた本人」4 回・札に出ないビット 4 だけのフレーム 232"
     "（③ の陰性対照 = 試しの口なしの `fa_role_warn` = 相手のドローンが人の機体を 1 度も狙わず ③ の 2 行が 🔴 = 4 / 6 = 空振りでは通らない）。"
     "② は壁の時計で 0.5 秒の内に 1 対 1 の組（遅れ 93・100 ms）= 監査 h 軽-h1・h2 で比べる道具を直した（陰性対照は元が合格で本当に行を消した時だけ数える）。")
assert s.count(a) == 1
s = s.replace(a, b)
io.open(p, "w", encoding="utf-8", newline="").write(s)

# ---- 書いた後に数える ----
c59 = io.open("docs/59_Candidate_Ledger.md", encoding="utf-8").read()
c97 = io.open("docs/97_SFX_Record.md", encoding="utf-8").read()
reg = io.open("data/cc_net_registry.json", encoding="utf-8").read()
checks = [("docs/59 ⑦", "人の機体の見送りは起きなかった" in c59), ("docs/59 ⑨", "監査 h 軽-h5" in c59),
          ("台帳 L-h4", "倒れた本人は数えない（網の監査 f D-1・g 軽-g1" in reg), ("docs/97 ③", "③ の陰性対照 = 試しの口なしの" in c97)]
for nm, ok in checks:
    print(("✅ " if ok else "🔴 ") + nm)
assert all(ok for _n, ok in checks)
