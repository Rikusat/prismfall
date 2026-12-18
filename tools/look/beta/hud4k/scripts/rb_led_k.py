# -*- coding: utf-8 -*-
"""HUD4k: RUNBOOK（BP194 の行を直す・BP197・BP198）と台帳（C-402 の名指し・C-404〜C-407）・REPORT の節の番号の直し。"""
import io

R = "C:/Users/佐藤　陸/prismfall/prismfall/"


def load(p):
    s = io.open(p, encoding="utf-8", newline="").read()
    crlf = "\r\n" in s
    return (s.replace("\r\n", "\n") if crlf else s), crlf


def save(p, s, crlf):
    io.open(p, "w", encoding="utf-8", newline="").write(s.replace("\n", "\r\n") if crlf else s)


def rep(s, a, b):
    assert s.count(a) == 1, (s.count(a), a[:60])
    return s.replace(a, b)


# REPORT の節の番号
p = R + "tools/look/beta/hud4k/REPORT_hud4k.md"
s, crlf = load(p)
s = rep(s, "直した行（計器 2 つを足した = 開発の版だけ・§5）で測った:", "直した行（計器 2 つを足した = 開発の版だけ・§6）で測った:")
save(p, s, crlf)

# RUNBOOK
p = R + "RUNBOOK_Ric.md"
s, crlf = load(p)
lines = s.split("\n")
idx = [i for i, l in enumerate(lines) if l.startswith("| BP194 |")]
assert len(idx) == 1 and not any(l.startswith("| BP197 |") for l in lines)
lines[idx[0]] = (
    "| BP194 | 🔴 HUD4k で行を直した（Ric 2026-12-19・docs/78 §5z-58・報告 `tools/look/beta/hud4k/REPORT_hud4k.md` §2a）。前の行（サーバーの命令 `xgear.CCKillTest 1` だけ）は、印が出ない作りだった = CC の誤り"
    "（入った瞬間に 368 m 先の敵を台本が倒す・当たりの知らせを送らない）。**直した行**: BP197 の行で対戦の形を起こす。サーバーの命令 = `xgear.CCMatch 1, xgear.CCKillTest 3, xgear.CCKillTestFrom 1, xgear.CCKillTestNear 2`。"
    "クライアントで入る → `Space` で前へ進んで拠点を出る → 3 秒後に、まっすぐ前 30 m に敵が 1 機置かれる（HP 1）→ 左クリックで撃つ"
    " | 倒した瞬間に、相手の位置に撃破の印（砕ける結晶）が出て、**約 1.7 秒**で薄れて消える。中央に「VESPER 撃破」・左上に札・与えたダメージが 0 でなくなる。"
    "CC の測り（本物の弾）= 出るまで 0.05〜0.08 秒・出ている 1.69 秒。撃たずに見る = `xgear.CCKillTestNear 1`（その瞬間に台本が倒す・印は同じ）。"
    "🔴 相手が壁の向こう・画面の外で倒れた時は、印は相手の位置ではなく中央下の板になる（作りどおり）。印の長さ 1.8 秒は前の判定どおり |")
idx6 = [i for i, l in enumerate(lines) if l.startswith("| BP196 |")]
assert len(idx6) == 1
add = [
    "| BP197 | HUD4k: 対戦の形を手で起こす行（開発の版・2 つの窓）。① サーバー = `\"C:\\Program Files\\Epic Games\\UE_5.7\\Engine\\Binaries\\Win64\\UnrealEditor.exe\" \"C:\\UE\\XGear5\\XGear5.uproject\" /Game/XGear/Maps/XGear_CCK_HaloB -server -nullrhi -unattended -nosplash -log -port=7787 -log=XGearNet_server.log -ini:Engine:[/Script/OnlineSubsystemUtils.IpNetDriver]:NetServerMaxTickRate=60 -ExecCmds=\"<サーバーの命令>\"`"
    " ② 15 秒ほど待ってからクライアント = `\"C:\\Program Files\\Epic Games\\UE_5.7\\Engine\\Binaries\\Win64\\UnrealEditor.exe\" \"C:\\UE\\XGear5\\XGear5.uproject\" 127.0.0.1:7787 -game -nosplash -log=XGearNet_client.log`"
    " | `<サーバーの命令>` が `xgear.CCMatch 1` だけだと **bot が入らない**（味方も敵も出撃点で止まったまま = BP194 で Ric が見た空の試合）。bot を入れる = `xgear.CCMatch 1, xgear.CCBots 1`（CC の確かめ = 70 秒で弾 1,069 発・得点が動く）。"
    "窓は枠なしの全画面 1920×1080（確認部屋は 1600×900 の窓）。終わる時は両方の窓を閉じる |",
    "| BP198 | 🔴 HUD4k（Ric の判断待ち・直していない = REPORT §10 の 1）: BP197 の対戦の形のクライアントの色を、確認部屋（1 人の起動）と見比べる"
    " | クライアントの方が、色が浅く（彩度 1.00 対 1.22）・光のにじみが弱く（ブルーム 0.68 対 2.00）・色の表（LUT）が掛かっていない。機体の光の尾も出ない。"
    "並べた画 = `tools/look/beta/hud4k/img/field_4way.jpg` の A（クライアント）と B（1 人の起動）。原因 = 色の仕上げ（L-A）が盤面の種類をゲームモードに聞いている（クライアントには居ない）|",
]
lines[idx6[0] + 1:idx6[0] + 1] = add
save(p, "\n".join(lines), crlf)

# 台帳
p = R + "docs/59_Candidate_Ledger.md"
s, crlf = load(p)
assert "### C-404 " not in s
i = s.index("### C-403 ")
s = s[:i].rstrip("\n") + (
    "\n- → **原因を名指しした（HUD4k 2026-12-19・`tools/look/beta/hud4k/REPORT_hud4k.md` §3）**: 世界の側（HUD なしの枚でも出る）。描く側の「画素の中のずらし」の一巡 = 輪郭の処理（TSR）17 コマ × 距離場の陰（DFAO）4 コマ = 68 コマ。"
    "その一部の組で、184 m 先の床の縁（画面の (928〜1018, 416〜427)）が 20〜25 階調 暗くなる。`r.AntiAliasingMethod=1` で周期ごと消える。"
    "撮る時にそろえる口（`xgear.CCShotJitter 3`・`xgear.CCShotJitterDF 1`）を撮る口 17 に足し、基準 20 場面を登録し直した = 製品の版の昼 3 本とも 8/8。"
    "🔴 製品の見えの揺らぎ（1/17 コマ）は直していない = Ric の判断（REPORT §10 の 2）。\n\n") + s[i:]
s = s.rstrip("\n") + "\n\n" + (
    "### C-404 [見え・網 = 2026-12-19] 🔴 **対戦のクライアントに、色の仕上げ（L-A の後処理）が掛かっていない**（HUD4k §2b・Ric の BP194「フィールドも何か違う」の元の 1 つ）\n"
    "`XGearLookLA::Mode()` が盤面の種類をゲームモード（`AXGearCCGameMode::Get`）に聞く = クライアントでは必ず「掛けない」。クライアント = 彩度 1.00・ブルーム 0.68・周辺減光 0.40・SSR 30・LUT 無し / 1 人の起動 = 1.22・2.00・0.25・100・LUT `T_LA_LUT_CC` 0.80。"
    "同じ口を通る「速さでの動き」と「機体の光の尾」も切れている。直す道 = クライアントにも居る物（手元の盤面の見えの役）に聞く形へ替える（3〜5 行・クライアントの見えだけ変わる）。**直していない = Ric がどちらの見えを正とするかを決めてから**。重さは未測定。\n\n"
    "### C-405 [道具 = 2026-12-19] **ロールの 4 組（12 場面）の基準は、撮るコマのずらしの番号をそろえていない**（HUD4k §8・§10 の 3）\n"
    "そろえる口を入れると、赤へ色を替える場面（`role<N>_red`）が前の基準から外れる（`role1_red` 塊の和 236 = 前の基準は「色を替えて 3 コマ後 = TSR が追い付く途中」の枚）。昼の `hud_red`・夜の `kill_red` も同じ理由で外れ、20 場面の登録し直しで直した。"
    "ロールの組は今回の許しの外 = 前の撮り方のまま 12/12（`tools/net/xgear_probe_allow.py` の `ROLE_JITTER = None`）。次に HUD を触る版で、基準を取り直してから `(3, 1)` にする。ロールの組の道具（`xgear_pkg_shot.py set`）には「覆いを前のまま枚だけ替える」形が無い = 足す。\n\n"
    "### C-406 [道具 = 2026-12-19] **撮る口のそろえの「そろわなかった数」を落とす道具が無い**（網の監査 hud4k2 の残る所 1-b・ほか 1-a・1-c・5-a・5-b）\n"
    "測る版の `probe.txt` に `F|jitter_bad|そろわなかった項目 N 個` と項目ごとの行は残るが、0 でない時に ❌ にする道具は無い（HUD4k では手で grep して 0 を確かめた）。`tools/net/xgear_pkg_probe.py` に鍵を足す。"
    "開発の版の計器の残り = 撃破の手柄の台本は人が 1 人の形で使う（2 人では起点と撃つ役がずれうる・Near 1 は人の敵も「いちばん近い敵」に数える）。\n\n"
    "### C-407 [RUNBOOK = 2026-12-19・閉じた] **BP194 の行は、撃破の印が出ない行だった**（HUD4k §2a・CC の誤り）\n"
    "`xgear.CCKillTest 1` だけ = 入った瞬間に 368 m 先の敵を台本が倒し、当たりの知らせ（`ClientHit`）を送らない = 印の道を通らない。HUD4i で CC が測った時は `xgear.CCKillTestNear 1` を足していたのに、行に書かなかった。"
    "→ 行を直した（`xgear.CCKillTest 3, xgear.CCKillTestFrom 1, xgear.CCKillTestNear 2` = 拠点を出て 3 秒後に前 30 m へ敵を置く・本物の弾で倒す）。本物の弾の撃破でも、クライアントに印が出る事を測った（出るまで 0.05〜0.08 秒・出ている 1.69 秒）。"
    "学び = Ric が手で見る行は、CC が測った時の命令と 1 字ずつ突き合わせてから書く。生の `xgear.CCMatch 1` は bot が入らない（`xgear.CCBots 1` を足す）事も行に書く。\n")
save(p, s, crlf)
print("ok")
