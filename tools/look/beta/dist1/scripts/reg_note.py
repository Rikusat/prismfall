# DIST1: 網の監査 net_audit_dist1 の「台帳に足す行」= 既存の 3 行の note の末尾に足す（新しい行は 0・意味の欄は触らない）
#   🔴 1 回目は json.dumps で書き直して、書式ごと 1,063 行が変わった → 前へ戻し、字の置き換えだけで足す（note の終わりの字 + 閉じ引用符を 1 か所ずつ）
import io, json
P = r"C:\Users\佐藤　陸\prismfall\prismfall\data\cc_net_registry.json"
ADD = {
    "AXGearCCPawn::NetPose": "・🔴 DIST1 4（C-411・2026-12-19）: クライアントの他機（ClientProxy）の傾き・機首・速さで変わる上下の揺れの幅を、置いた姿（Pos・Yaw・Vel）と Serial から手元で作る（XGearCCPawn.cpp の TiltRoot の塊・見えだけ = 当たり・照準・カメラ・砲口は Hull と VisRoot）。足元の灯（スロットル = 入力）は推さない。新しく配る物は 0。戻す口 xgear.CCProxyMotion（配る版は 1 に固定）",
    "AXGearCCGameState::MoveKind": "・🔴 DIST1（2026-12-19）: 道具のランの引数（-XGearNoSavedSettings / -XGearSettingsFile=）を読むのは開発の版・測る版だけ。配る版（旗 XGEAR_WITH_PROBE = 0）は読まない = 自動はいつも 1。クライアントは配られた値を使う = 版の混ざった網でも食い違わない",
    "AXGearCCGameState::BlueTeam": "・🔴 DIST1（2026-12-19）: 道具のランの「引かない」と -XGearColorRoll は開発の版・測る版だけ。配る版はいつも引く（XGearCCColorNoRoll）",
}
raw = io.open(P, encoding="utf-8").read()
d = json.loads(raw)
out = raw
for e in d["replicated"]:
    if not isinstance(e, dict) or e.get("name") not in ADD:
        continue
    note = e.get("note", "")
    if ADD[e["name"]] in note:
        continue
    enc = json.dumps(note, ensure_ascii=False)          # 字のまま（"…" の形）= ファイルの中の書き方と同じはず
    assert out.count(enc) == 1, (e["name"], out.count(enc))
    out = out.replace(enc, json.dumps(note + ADD[e["name"]], ensure_ascii=False), 1)
json.loads(out)   # 壊していない
io.open(P, "w", encoding="utf-8", newline="").write(out)
print("✅ 足した（字の置き換え）")
