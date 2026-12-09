# -*- coding: utf-8 -*-
# 監査 i（tools/look/cc_final/net_audit_tune4_i.md）の文の直し: L-i2（docs/59 C-383 ③ の誤り・docs/97 §8h の見分けを誤った時の大きさ・docs/86 §6 の判定待ちの掛かり先）/
# L-i3（台帳の注 3 つ）/ D-i1・L-i1 の直しと確かめ（ビルド t4_3c）。1 回だけ当てる台本（最後に書けたかを数える）
import io
import json


def rd(p):
    return io.open(p, encoding="utf-8", newline="").read()


def wr(p, s):
    io.open(p, "w", encoding="utf-8", newline="").write(s)


def rep1(s, a, b):
    assert s.count(a) == 1, (s.count(a), a[:60])
    return s.replace(a, b)


# ---- docs/59 C-383 ----
p = "docs/59_Candidate_Ledger.md"
s = rd(p)
s = rep1(s, "③ 透明の見分け（右クリック / F）はほかの機体ではミラージュの湧きの検出に頼る = 湧きが見えない時（遠い・壁の向こう）は右クリックの音になる / ",
         "③ 透明の見分け（右クリック / F）はほかの機体ではミラージュの湧きの検出に頼る（🔴 監査 i L-i2 で訂正 = 湧きの検出は見通しの門より前・機体は全部いつも届く = 遠さと壁は効かない）。"
         "小さい側（右クリックの音・敵に 8 m・−18 dB）へ誤る時 = (a) 右クリックの透明の間に F を使った（変わり目が無い）(b) ミラージュの待ち 3 秒が両チームで 1 つ（3 秒の内の 2 つ目のチームの F は記録されない）(c) 分身 4 体が 0.5 秒の内に届かない。"
         "大きい側へ誤る D-i1（F の後に続く右クリックの透明が F の大きさで鳴った）は監査 i で直した（透明の入りから F の秒 + 0.3 秒で右クリックへ倒す・ビルド t4_3c）。"
         "世界の始めに機体が並ぶ所を湧きと数える事がある（1 台のリグで t=0.1・チーム 1 = 試合の前なので見分けには効かない・本物の導線のゲートではミラージュの音 0 回）/ ")
s = rep1(s, "⑥ 試しの口 `xgear.CCVfxDo allyskill:` を足した（出荷の版に無い）。",
         "⑥ 試しの口 `xgear.CCVfxDo allyskill:` を足した（出荷の版に無い）/ "
         "⑦ 監査 i の直し 2 つ（D-i1・L-i1）は 1 台のリグで確かめた（台本 `tools/look/beta/tune4/scripts/role_Di1.txt`・`role_Li1.txt` = 同じ地図を開き直して世界を替える）。形 A で離れたクライアントが F を F と見分けるか = 閉じの形 A のログで見る（監査 i の判断できない 2）。")
wr(p, s)

# ---- docs/97 §8h ----
p = "docs/97_SFX_Record.md"
s = rd(p)
s = rep1(s, "見分けを誤っても鳴るのはどちらかの透明の音 1 本（同時には鳴らない）。",
         "見分けを誤っても鳴るのはどちらかの透明の音 1 本（同時には鳴らない）。🔴 ただし誤ると敵に聞こえる大きさも変わる（F 15 m・−12 dB / 右クリック 8 m・−18 dB）"
         "= 大きい側へは誤らせない: 透明の入りから F の秒（表の 6 秒）+ 0.3 秒を過ぎても透明なら右クリックへ倒す（監査 i D-i1 = F の切れ目に右クリックを押したままだと旗が 0 にならず、F の大きさで鳴り続けた）。"
         "小さい側へ誤る時（右クリックの透明の間に F・3 秒の内の 2 つ目のチームの F・分身が 0.5 秒の内に届かない）は右クリックの値で鳴る。")
s = rep1(s, "回復（回復する本人と、撮るリグ `allyskill` で回復された本人）。",
         "回復（回復する本人と、撮るリグ `allyskill` で回復された本人）。監査 i の直しの後（t4_3c）: B3c 10 / 10（オペレーター・ジャマー・敵の側・口 2 の 3 区間は録音が完全に 0）。")
s = rep1(s, "（前の撮影の場面 g31 と同じ手順）。",
         "（前の撮影の場面 g31 と同じ手順）。"
         "🔴 網の監査 i（`tools/look/cc_final/net_audit_tune4_i.md`・直してから通す）の直し 2 つ（ビルド t4_3c・台本 = `tools/look/beta/tune4/scripts/`）: "
         "D-i1（上の透明の見分け）= 直す前（`role_Di1pre`）は F の切れ目で右クリックの透明に入っても F の音が離すまで 2.5 秒 鳴った → 直した後（`role_Di1post`）は切れ目の 0.31 秒後に右クリックの音へ替わり、F だけの時は切れ目の後に右クリックの音は出ない / "
         "L-i1 世界が替わると世界の時計は 0 から = 前の世界の時刻（上昇の守り・バリアの記録・ミラージュの湧き・30 秒の行）が残り、世界 2 で上昇とバリアの音が鳴らなかった"
         "（同じ地図を開き直す台本・直す前 `role_Li1pre` = 世界 2 の上昇の音 0・盾の当たり 8 回 → 音 0〔数の上限で 8 回 見送り〕・30 秒の行が 30・60 秒で抜けた）→ 世界の始めに消す"
         "（直した後 `role_Li1post` = 上昇の音 1・盾の当たり 8 回 → 音 3・30 秒の行 0・30・60 秒・消す前の値を証人の行 `[CC-ROLE] 世界の始めに前の世界の時刻を消した` に出す）。")
wr(p, s)

# ---- docs/86 §6 ----
p = "docs/86_CC_Network_Design.md"
s = rd(p)
s = rep1(s, "ほかは手元のミラージュの湧きの検出（新しく配る値 0）。止める = `xgear.CCRoleCloakFoe 0`（両方）。🔴 **Ric の判定待ち**（監査 f の材料:",
         "ほかは手元のミラージュの湧きの検出（新しく配る値 0）。見分けを誤った時・ミラージュの後に続く透明は右クリックの値で鳴らす（透明の入りから F の秒 + 0.3 秒で右クリックへ倒す = 監査 i D-i1）。"
         "止める = `xgear.CCRoleCloakFoe 0`（両方）。🔴 **Ric の判定待ち**（F の透明の音。右クリックの数〔8 m・−18 dB〕は Ric の文に沿った CC の読み = RUNBOOK BP24 で Ric が耳で決める。監査 f の材料:")
wr(p, s)

# ---- 台帳の注（L-i3）= 書式を崩さないように、注の文字列だけを差し替える ----
p = "data/cc_net_registry.json"
raw = rd(p)
d = json.loads(raw)


def find(o, name):
    if isinstance(o, dict):
        if o.get("name") == name:
            return o
        for v in o.values():
            r = find(v, name)
            if r:
                return r
    if isinstance(o, list):
        for v in o:
            r = find(v, name)
            if r:
                return r
    return None


ADD = {
    "AXGearCCPawn::BeamAlly": " ｜ 2026-12-10（tune4 監査 i L-i3）: 手元の音 = 味方のサポートの相手が自機の時、自機の周りで回復の泉のループ（回復される本人・XGearCCSoundRole.cpp）。敵の機体の BeamAlly は読まない。",
    "AXGearCCPawn::NetSkill": " ｜ 2026-12-10（tune4 監査 i L-i3）: 自機の AltOn = 自分の透明が右クリック（インビジブル）か F（ミラージュ）かの見分け（手元の音だけ・他の機体の NetSkill は読まない）。",
    "AXGearCCPawn::AltBits": " ｜ 2026-12-10（tune4 監査 i L-i3）: 手元の音 = ビット 1 の入りで透明の 2 本（右クリック / F）を見分ける（同じチームのミラージュの湧き 1 秒の内 = F・透明の入りから F の秒 + 0.3 を過ぎたら右クリックへ倒す = 監査 i D-i1）。敵には見通しの内だけ（F 15 m・−12 dB / 右クリック 8 m・−18 dB・上限はコード）。",
}
for nm, add in ADD.items():
    o = find(d, nm)
    assert o is not None, nm
    old = json.dumps(o["note"], ensure_ascii=False)
    assert raw.count(old) == 1, (nm, raw.count(old))
    raw = raw.replace(old, json.dumps(o["note"] + add, ensure_ascii=False))
json.loads(raw)   # 書いた後も JSON として読める事
wr(p, raw)

# ---- 書いた後に数える ----
c59 = io.open("docs/59_Candidate_Ledger.md", encoding="utf-8").read()
c97 = io.open("docs/97_SFX_Record.md", encoding="utf-8").read()
c86 = io.open("docs/86_CC_Network_Design.md", encoding="utf-8").read()
dr = json.loads(io.open("data/cc_net_registry.json", encoding="utf-8").read())
checks = [("docs/59 ③", "監査 i L-i2 で訂正" in c59), ("docs/59 ⑦", "⑦ 監査 i の直し 2 つ" in c59),
          ("docs/97 見分け", "大きい側へは誤らせない" in c97), ("docs/97 B3c", "B3c 10 / 10" in c97), ("docs/97 直し", "網の監査 i（`tools/look/cc_final/net_audit_tune4_i.md`" in c97),
          ("docs/86", "RUNBOOK BP24 で Ric が耳で決める" in c86)]
for nm in ADD:
    checks.append(("台帳 " + nm, "tune4 監査 i L-i3" in find(dr, nm)["note"]))
for nm, ok in checks:
    print(("✅ " if ok else "🔴 ") + nm)
assert all(ok for _n, ok in checks)
