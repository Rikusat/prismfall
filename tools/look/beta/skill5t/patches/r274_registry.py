# -*- coding: utf-8 -*-
"""r274: docs/78 §5t の複製の変数と bot の目の許可表を台帳 data/cc_net_registry.json へ（docs/86 N-12）。もう一度回しても同じ"""
import io, json, os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", ".."))
P = os.path.join(REPO, "data", "cc_net_registry.json")
d = json.load(io.open(P, encoding="utf-8"))
have = set(r["name"] for r in d["replicated"])
WALL = "🔴 docs/78 §5t（Ric 2026-11-24）: 進む壁 = ディフェンダーの Q の作り替え。位置はサーバーの時刻の関数（始点・向き・速さ・始めた時刻・止まった所）= 動きの複製は使わない・進む間は当たりを出さない（機体の押し出しは運動の刻みの中で両側が同じ式）。止まる決めはサーバーだけ（壁・縁・落ちる先・相手の拠点・前の物・床・もう一度 Q）"
add = [
    ("AXGearCCGameState::Rule5t", "全員", "変わったとき・上限 10 /s", "🔴 docs/78 §5t: サーバーの xgear.CC5t（1 右クリックのアビリティ / 2 ジャマーの強化 / 4 進む壁 / 8 bot が使う）の写し。書くのは XGearCCSkills.cpp の TickSkills の頭だけ。手元の見え（スコープ・4 枠目・壁の下見）と bot の目が読む = 規則は全員に知られてよい"),
    ("AXGearCCPawn::AltBits", "全員", "変わったとき（エンジンの上限 120 /s）", "🔴 docs/78 §5t: 1 = 透明（ジャマーの右クリック・ミラージュ）/ 2 = バリア（ディフェンダーの右クリック）。書くのは XGearCCSkills.cpp の「4. 集めた効果を…」と、解けた瞬間の ApplyDamage・FireFrom だけ。敵の手元 = 透明の機体を描かない・名札を出さない（XGearCCPawn::TickAltLook・XGearCCHUD）。🔴 透明でも位置（NetPose）は配ったまま = Ric 2026-11-24「今は考えなくて良い」（改造した道具で見える恐れ → docs/93 P5 の前に扱う）。分身は 0（透明にならない）= 分身と本物の違いは「動きの欄」（CompareDecoyRep）"),
    ("AXGearCCPawn::AltYaw8", "全員", "変わったとき（バリアの間だけ書く）", "🔴 docs/78 §5t: バリアの向き（世界のヨー × 256 / 360）= 敵にも向きが見えないと読めない（板は XGearCCCombatView が描く）。照準の向き = 撃つ向きと同じ（見せ弾で元から見える物）"),
    ("AXGearCCWall::bWave", "全員", "出すとき（ForceNetUpdate）", WALL + "・1 = 進む壁"),
    ("AXGearCCWall::WaveOrigin", "全員", "出すとき（ForceNetUpdate）", WALL + "・始めの中心（床の高さ）"),
    ("AXGearCCWall::WaveYaw", "全員", "出すとき（ForceNetUpdate）", WALL + "・進む向き（世界のヨー）"),
    ("AXGearCCWall::WaveT0", "全員", "出すとき（ForceNetUpdate）", WALL + "・進み始めたサーバーの時刻"),
    ("AXGearCCWall::WaveSpeedCm", "全員", "出すとき（ForceNetUpdate）", WALL + "・速さ cm/s"),
    ("AXGearCCWall::WaveMaxCm", "全員", "出すとき（ForceNetUpdate）", WALL + "・進める距離 cm"),
    ("AXGearCCWall::WaveStopCm", "全員", "止まったとき（ForceNetUpdate）", WALL + "・止まった距離（< 0 = 進んでいる）。届くまでクライアントの自機は進む壁で押され続ける = 早く止まった時だけ 1 回の戻し（固まるまでの 0.25 秒が先行分を吸う）"),
]
n = 0
for name, to, rate, note in add:
    if name in have:
        continue
    d["replicated"].append({"name": name, "to": to, "rate": rate, "note": note})
    n += 1
# 区画（Fields）の注に種類 6 を足す
for r in d["replicated"]:
    if r["name"] == "AXGearCCGameState::Fields" and "種類 6" not in r["note"]:
        r["note"] += "・🔴 docs/78 §5t: 6 追い風の道（サポートのマジックディメンション = 長方形・欄 Yaw / Len / StartTime / AllyPct / FoePct）= 味方・敵の運動に効く（速さの頭打ちの倍率は区画に載せて配る = 運動は cvar を読まない・効き始め StartTime は出してから 0.25 秒 = クライアントの自機の先行分より後 = 両側が同じ刻みから効く）"
    if r["name"] == "AXGearCCPawn::NetSkill" and "AltOn" not in r["note"]:
        r["note"] += "・🔴 docs/78 §5t: AltOn（右クリックの技が効いている）/ AltLockUntil（ジャマーが攻撃を受けて透明になれない終わり）/ AltReady（サポートの道の再使用）/ UseAlt（使った回数）= 持ち主だけ（敵の EN・再使用は配らない = N-10）"
if "AltBits" not in d["bot_eye_foe_fields"]:
    d["bot_eye_foe_fields"].append("AltBits")
    d["_bot_eye_note"] += " 🔴 docs/78 §5t: AltBits（透明・バリア）= 全員に配られた欄 = 人の画面と同じ（透明の敵は印かぶつかる距離 4 m の内だけ見える）。"
io.open(P, "w", encoding="utf-8", newline="\n").write(json.dumps(d, ensure_ascii=False, indent=1) + "\n")
print("r274: 足した %d 行" % n)
