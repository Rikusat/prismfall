# -*- coding: utf-8 -*-
# tune5 旧の音の差し替え 1 回目: 網の監査 r1（tools/look/cc_final/net_audit_tune5_r1.md = 破り 0・直してから 0・軽い 6・判断できない 1）の軽い物の直し。
#   L-r1 文 = 分身の弾が「ジャマーの役」になる理由の道（弾の持ち主は本物 = From も本物）= Rules.cpp のコメント・台帳の注・docs/97
#   L-r2 文 = docs/86 §6 の「被弾の向き」の行に FromRole・「場の効果」の行に 19 の帰結（L-r4）
#   L-r3 (a) 文 = 被弾の役が前の相手の役で鳴る 3 つの場面を docs/97・RUNBOOK に書く（直すかは Ric の耳）/ (c) コード = Rep1Swap で使った役を −1 に戻す
#   L-r5 道具 = 形 A の役の道具 ④ の型を \[CC-REP(-[A-Z]+)?\] にまとめる（[CC-REP-TEST] も拾う）
#   L-r6 コード = ResetRep で口の覚え（GRqModeLogged）も戻す = 世界 2 でも [CC-REP-MODE] の行が出る
import io
import os

REPO = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", ".."))
OUT = {}


def load(rel):
    if rel in OUT:
        return OUT[rel][0]
    t = io.open(os.path.join(REPO, rel), encoding="utf-8", newline="").read()
    OUT[rel] = [t.replace("\r\n", "\n"), "\r\n" in t]
    return OUT[rel][0]


def rep(rel, a, b):
    s = load(rel)
    assert s.count(a) == 1, (rel, a[:60], s.count(a))
    OUT[rel][0] = s.replace(a, b)


def line_append(rel, start, add):
    s = load(rel)
    L = s.split("\n")
    hits = [i for i, l in enumerate(L) if l.startswith(start)]
    assert len(hits) == 1, (rel, start, len(hits))
    l = L[hits[0]]
    assert l.endswith("|"), (rel, start)
    L[hits[0]] = l[:-1].rstrip() + add + " |"
    OUT[rel][0] = "\n".join(L)


CPP = "tools/ue/cpp_src/XGear/"
# L-r1
rep(CPP + "XGearCCRules.cpp", "（分身の弾 = 分身もジャマーの役・役は全員に見える = 敵に配らない値でない）",
    "（分身の弾 = 弾の持ち主は本物〔FireDecoyShots・DecoyAct の Pr.Owner〕= From も本物 = 本物の弾と同じ値・役は全員に見える = 敵に配らない値でない・網の監査 r1 L-r1）")
rep("data/cc_net_registry.json", "分身の弾 = 分身の役もジャマー（Configure で本体の写し）",
    "分身の弾 = 弾の持ち主は本物（XGearCCCombat.cpp の FireDecoyShots・XGearCCSkills.cpp の DecoyAct の Pr.Owner）= ApplyDamage の From も本物 = 本物の弾と同じ値（ジャマー）")
rep("docs/97_SFX_Record.md", "ジャマー N23-4（分身の弾も = 分身の役は本体の写し）",
    "ジャマー N23-4（分身の弾も = 弾の持ち主は本物 = 本物の弾と同じ役・網の監査 r1 L-r1）")
# L-r3 (c)・L-r6
rep(CPP + "XGearCCSoundRep.cpp", "\t\tQ = RqHitRow(GRqHitRole);\n\t\tif (GRqHitRole < 0) { ++GRqHitNoRole; }",
    "\t\tQ = RqHitRow(GRqHitRole);\n\t\tif (GRqHitRole < 0) { ++GRqHitNoRole; }\n\t\tGRqHitRole = -1;   // 🔴 網の監査 r1 L-r3 (c): 使った役は戻す（被弾の音を鳴らすのは HUD と試しだけ = どちらも鳴らす直前に置く）")
rep(CPP + "XGearCCSoundRep.cpp", "\tGRqHitRole = -1; GRqForceInCore = -1;",
    "\tGRqHitRole = -1; GRqForceInCore = -1;\n\tGRqModeLogged = -1;   // 🔴 網の監査 r1 L-r6: 世界 2 でも [CC-REP-MODE] の行を出す（録音の道具が区間を切る行）")
# L-r5
rep("tools/net/xgear_role_net_check.py", "|\\[CC-REP\\]|\\[CC-REP-EV\\]|\\[CC-REP-MODE\\]",
    "|\\[CC-REP(-[A-Z]+)?\\]")
# L-r2・L-r4（docs/86 §6）
line_append("docs/86_CC_Network_Design.md", "| 被弾の向き | ",
            "。🔴 tune5（docs/78 §5z-28 の 23・網の監査 r1 L-r2）: 同じ欄に撃った機体の役 FromRole（1 バイト・同じ枝・同じ頻度）を足した = 持ち主の手元が被弾の音を替える。役は前から全員に届く（RoleIdx・見せ弾の武器の番号）= 新しく分かるのは「その弾が自分に当たった」事だけ。分身の弾は持ち主 = 本物なので同じ値。帰結 = 見ていない当たり（爆風・後ろのドローン）でも、向きとロールが耳で分かる（P5 で見通しの外の位置を絞る時はこの 1 バイトも見直す）。🔴 前の相手の役で鳴る場面（L-r3 = Ric の耳で決める）: 2 つの源が 0.1 秒の内に重なると先の源の役・張り付いたドローンの 4 秒はほぼオペレーター・撃った機体が消えた後に届いた弾は前の役・まだ当たりが無い時はアサルト")
line_append("docs/86_CC_Network_Design.md", "| 場の効果（P1 VFX 第 3 段・2026-12-04",
            "。🔴 tune5（docs/78 §5z-28 の 19・網の監査 r1 L-r4）: 「相手がこちらのコアを制圧している」の音は、前から全員に配っている CoreOwner・CoreCapTeam・CoreProgress だけを読む（新しく配る物 0）。帰結 = 進み 10% ごとに鳴る間隔から、相手の内部に居る本物の数の段が耳で読める（1 機 1.0 秒・2 機 0.8 秒・3 機以上 0.67 秒 = 規則の既定の数から計算・未測定。分身と飛行は数えない・透明は数える）= 前から HUD の棒の伸びる速さで読めた物を耳で読める形にした（R-2 と一緒に Ric の判定へ）")
# L-r3 (a)（docs/97 §8j・RUNBOOK）
rep("docs/97_SFX_Record.md", "- **可動橋の知らせ**（Ric「N17_bridgewarn1 はコア内での聞こえ方」）",
    "  - 🔴 前の相手の役で鳴る場面（網の監査 r1 L-r3 = 記録だけ・直すかは Ric の耳）: ① 2 つの源が 0.1 秒の内に重なる = 先の源の役（サーバーの HitFrom は 10 回/秒まで）/ ② 追尾ドローンが張り付いた 4 秒 = 毎フレームのドローンの当たりが窓を取る = ほかのロールの弾もほぼ「オペレーターから」/ ③ 撃った機体が消えた後に届いた弾・持ち主が消えたドローン = 前の役（まだ 1 度も当たっていない時 = アサルト）。直すなら (b) = サーバーで、窓の中に別の機体の当たりが来たら続けて当たる物（ドローン）が役を譲る（弧の向きの意味も変わる = 形 A と台帳の注を取り直す）。\n"
    "- **可動橋の知らせ**（Ric「N17_bridgewarn1 はコア内での聞こえ方」）")
line_append("RUNBOOK_Ric.md", "| BP31 | ",
            "。🔴 前の相手の役で鳴る場面がある（網の監査 r1 L-r3）: 2 つの源が 0.1 秒の内に重なると先の源の役・ドローンが張り付いた 4 秒はほぼ「オペレーターから」・まだ当たりが無い時はアサルト = 違って聞こえたら教えてほしい（直す道 = サーバーで役を譲る）")

for rel, (txt, crlf) in OUT.items():
    io.open(os.path.join(REPO, rel), "w", encoding="utf-8", newline="").write(txt.replace("\n", "\r\n") if crlf else txt)
print("written", sorted(OUT))
