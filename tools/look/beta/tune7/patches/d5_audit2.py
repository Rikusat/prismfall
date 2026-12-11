# -*- coding: utf-8 -*-
# tune7: 2 回目の網の監査（tools/look/cc_final/net_audit_tune7_final.md =「このまま通してよい」）の後の記録。コードは変えない。
#   軽い 3 = docs/86 の N-14 と形 B の行に例外の但し書き / 軽い 4 = 台帳の KillFeed の注 / 報告 §C と §0 / STATE
import io
import os

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", ".."))


def rd(rel):
    return io.open(os.path.join(ROOT, rel), encoding="utf-8", newline="").read()


def wr(rel, s):
    io.open(os.path.join(ROOT, rel), "w", encoding="utf-8", newline="").write(s)


def rep(s, a, b, rel=""):
    assert s.count(a) == 1, (rel, a[:50], s.count(a))
    return s.replace(a, b)


EXC = ("🔴 例外（tune7 2026-12-11・操作の試作 `xgear.CCProto` = チートの口・既定 0）= 1 人の時だけ（網の役 Local・bot でない・手元の人・この世界に手元でない PlayerController が 0）、"
       "人の機体は別の関数（`ProtoGround`・`ProtoBounce`）で踏む。繋いできた人が居る世界と出荷の版では式は 1 本のまま。"
       "オンラインにする回で、試作の欄を状態の一覧・網の姿・台帳へ足し、分身と bot も同じ式にしてから、この例外を消す（監査 `tools/look/cc_final/net_audit_tune7_final.md` 軽い 3）")

# ---- docs/86 ----
rel = "docs/86_CC_Network_Design.md"
s = rd(rel)
NL = "\r\n" if "\r\n" in s else "\n"
lines = s.split(NL)
n14 = [i for i, l in enumerate(lines) if l.startswith("| N-14 |")]
assert len(n14) == 1, n14
l = lines[n14[0]].rstrip()
assert l.endswith("|") and "xgear.CCProto" not in l
lines[n14[0]] = l[:-1].rstrip() + " " + EXC + " |"
s = NL.join(lines)
s = rep(s, "親の機体も **同じ運動の式（`StepOnce` 1 本）** で動く。",
        "親の機体も **同じ運動の式（`StepOnce` 1 本）** で動く（🔴 例外 = 1 人の時だけの操作の試作 `xgear.CCProto`・チートの口・既定 0 = §10 N-14 の欄）。", rel)
wr(rel, s)

# ---- 台帳（注の末尾に足すだけ・行と budgets は変えない）----
rel = "data/cc_net_registry.json"
s = rd(rel)
i = s.find('"name": "AXGearCCGameState::KillFeed"')
assert i > 0 and s.count('"name": "AXGearCCGameState::KillFeed"') == 1
a = "行の欄は足していない（監査 2026-11-24 = tools/look/cc_final/net_audit_beta_p2_5v.md）"
j = s.find(a, i)
assert 0 < j - i < 6000 and s.count(a) == 1, (i, j, s.count(a))
add = (" tune7（HUD3・xgear.CCHud3Killer）: 復帰の輪の印（XGearCCHUDLook.cpp の DrawH3Respawn）が Victim・Killer・KillerTeam・Time を読み、Killer の名札とチームで機体を探して RoleIdx の印を輪の上の決まった所に描く"
       "（倒されてから 1.5 秒の間だけ探して控える・位置も名前も描かない・分身は本体の写し = 見分けにならない）。行の欄は足していない（監査 2026-12-11 = tools/look/cc_final/net_audit_tune7_final.md）")
s = s[:j + len(a)] + add + s[j + len(a):]
wr(rel, s)

# ---- 報告 ----
rel = "tools/look/beta/tune7/REPORT_tune7.md"
s = rd(rel)
NL = "\r\n" if "\r\n" in s else "\n"
a = "## C. 網の監査（`tools/look/cc_final/net_audit_tune7.md`）"
b = """## C. 網の監査（1 回目 `tools/look/cc_final/net_audit_tune7.md`・2 回目 `net_audit_tune7_final.md`）

- **2 回目（最後の差分の全部 = 11 ファイル・記憶の無い新しい役）=「このまま通してよい」**（破っている 0・判断できない 3・軽い指摘 9）。口が切の道 = 枝は bool 1 つの短絡だけ・前の式に因子なし・新しい口と複製の変数 0・同じ種 16 組を監査役が自分で比べて一致。HUD（倒した敵の印・輪の中の印・デフォルメの画）は敵に配らない値を新しく漏らしていない。カメラと透かしの口は手元の見えだけ。
  - した事（コードは変えていない）: docs/86 の N-14 の欄と形 B の行に「1 人の時だけの試作 = 例外」の但し書き / 台帳の KillFeed の注に新しい読み手（復帰の輪の印）。道具を回し直した = 全部の行が線の内。
  - 🔴 直していない（コードを変えると最後のビルドのゲートと画を全部取り直す = 次にそのファイルを触る回で）: ① 人が親へ入ったフレームの 1 フレームだけ試作の式が残る・試作の間に生まれたジャマーの分身が人が入った後に見分けられうる（どちらも口が入 + 試合の途中で親へ人が入る時だけ。固め = 「スタンドアロンの世界でだけ掛ける」1 行）② 倒した敵の印の控えが、生きている間ずっと HUD3 が描かれなかった後にもう一度倒れると前の相手のまま残りうる（見えだけ）。
  - 判断できない 3 = 直しの走らせた証人が無い（下）/ 試合の途中で親へ人が入れる導線が今の版に在るか（コードと道具に `?listen` は 0 件・コンソールの `open …?listen` は開発の版に残る）/ カメラと見えの口を出荷の版でどう扱うか（§0 の表 11）。
- 以下は 1 回目（試作と A-7 の 4 ファイル）の記録。
"""
s = rep(s, a + NL, b.replace("\n", NL), rel)
a = "| 10 | 2560 × 1440 用の大きい部品を作るか | 自分のパネルと復帰の輪の軌道の 2 つ | 1.5 倍を越えるのはこの 2 つ（§A-8 の表）|"
b = a + NL + "| 11 | カメラと見えの口（`xgear.CCRoleCamUp`・`xgear.CCOpFix`・`xgear.CCHullHole`）を出荷の版でどう扱うか | 対策を選んだ後、選んだ値を既定に焼いて口は開発の版だけに | 今は出荷の版の設定ファイルから自分のカメラを最大 3 m 上げられる（前から在る `xgear.CCCamHeight` などと同じ類・網の決まりには当たらない = 監査 J-3）|"
s = rep(s, a, b, rel)
wr(rel, s)

# ---- STATE ----
rel = "tools/look/beta/tune7/STATE.md"
s = rd(rel)
s = rep(s, "→ 2 回目（最後の差分）= `tools/look/cc_final/net_audit_tune7.md` の末尾。",
        "→ 2 回目（最後の差分・新しい役）= `tools/look/cc_final/net_audit_tune7_final.md` =「このまま通してよい」（破 0）。docs/86 の N-14 に例外の但し書き・台帳の KillFeed の注を足した（コードは変えていない）。直していない軽い指摘 = 報告 §C。", rel)
wr(rel, s)
print("d5 ok")
