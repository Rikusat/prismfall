# -*- coding: utf-8 -*-
# tune4 の閉じ（文）: docs/97 = §1 の注・口の表・§8d の末尾・新しい §8e（数に依らない所）。1 回だけ当てる台本
import io

p = "docs/97_SFX_Record.md"
s = io.open(p, encoding="utf-8", newline="").read()
assert "\r\n" not in s


def rep(a, b):
    global s
    assert s.count(a) == 1, (s.count(a), a[:80])
    s = s.replace(a, b)


# §1 の注
a = "（`xgear.CCVoKillChain 1`・`xgear.CCVoKillEcho 2`・`xgear.CCKillTpl 1` = §8d）が既定に入った。報告 = `tools/look/beta/tune3/REPORT_tune3.md` §7。\n"
rep(a, a + "\n> 🔴 2026-12-09（tune4・docs/78 §5z-24）: **撃破のアナウンスをチームで共有した**（`xgear.CCVoKillTeam 1` = 既定 = チームの誰かが敵を倒すたびに、撃破した側のチームの全員へ撃破の音の型を鳴らす・数はチームで 1 つ = サーバーが数える = §8e）。tune3 の 9 件は Ric の判定で全部 今のまま確定（2026-12-09 13:16）。報告 = `tools/look/beta/tune4/REPORT_tune4.md`\n")

# 口の表
rep("| `xgear.CCVoKillChain`・`xgear.CCVoKillChainSec` | 1・10 | 0 | 🔴 連続キルの声（§8d）/ 続きと数える秒 |\n",
    "| `xgear.CCVoKillChain`・`xgear.CCVoKillChainSec` | 1・10 | 0 | 🔴 連続キルの声（§8d）/ 続きと数える秒（tune4 から = チームの最後の撃破からの秒。サーバーの規則も読む = 形 A ではサーバーに入れる）|\n"
    "| `xgear.CCVoKillTeam` | 1 | 0 | 🔴 撃破のアナウンスのチーム共有（§8e）。サーバーが読む（手元はサーバーが器に載せる印に従う）。0 = 前（撃破した本人だけ・本人の数）。試合の前に入れる |\n"
    "| `xgear.CCVoKillEchoAlly` | 3 | — | 味方が撃破した時の型の響きの段（0〜3・§8e）。自分の撃破 = `xgear.CCVoKillEcho` |\n")
rep("| `xgear.CCVoKillTest` | 0 | — | 試し: 1 = 型を 3.5 秒おきに 1 → 4 キル / 2 = 1 キルの型を響きの段 0 → 3（済むと 0 に戻る）|\n",
    "| `xgear.CCVoKillTest` | 0 | — | 試し: 1 = 型を 3.5 秒おきに 1 → 4 キル / 2 = 1 キルの型を響きの段 0 → 3 / 3 = 味方の撃破の鳴り方（響きの段 `xgear.CCVoKillEchoAlly`）で 1 → 4 キル（済むと 0 に戻る）|\n")

# §8d の末尾
a = "済むと 0 に戻る。前へ戻す = `xgear.CCKillTpl 0, xgear.CCVoKillChain 0, xgear.CCVoKillEcho 0`。\n"
rep(a, a + "- 🔴 **tune4 から、数え方と聞く人は §8e（チームの共有）に替わった**。上の「数え方」（本人の数・倒されたら 1）は `xgear.CCVoKillTeam 0` の時の形。\n")

# 新しい §8e
a = "\n## 9. やってはいけない事"
rep(a, "\n## 8e. 🔴 撃破のアナウンスのチーム共有（Ric 2026-12-09 13:16・docs/78 §5z-24・tune4）\n\n"
    "- **何が変わったか**: 撃破の音の型（§8d = 0 秒 金属音 → 0.8 秒後に 声 + 祝福 2 つ）を、撃破した本人だけでなく **撃破した側のチームの全員**へ鳴らす（倒されている最中の味方にも）。敵のチームには鳴らさない。1 の時の声は今のまま空の流れで 3 本（TB → TC → TA）。\n"
    "- **数え方**: 数はチームで 1 つ・サーバーの規則が持つ（`UXGearCCRules::TeamKillCall`）。チームの誰かが敵を倒すたびに +1。チームの最後の撃破から `xgear.CCVoKillChainSec`（10 秒）過ぎたら 1 へ。撃破した本人が倒されても戻さない。5 から後は 4 の型。数はサーバーの時刻（試合の時計）で数える。\n"
    "- **響き**: 自分の撃破 = `xgear.CCVoKillEcho`（段 2）/ 味方の撃破 = `xgear.CCVoKillEchoAlly`（段 3 = 最大）。金属音・声・祝福に同じ段。位置は今の撃破の声と同じ（自機 か カメラの前・耳元にしない・高台にしない）。\n"
    "- **型が鳴っている最中にチームの次の撃破** = 前の残り（鳴っている部品・声・反響・まだ鳴らしていない後半）を切って、新しい数の型を 0 秒から。網の 1 回の配りにまとまって届いた撃破（同じ刻みの 2 機など）は、型 1 回（後の数で）。まとまった中に自分の撃破が入っていれば、自分の撃破（段 2）として鳴らす。\n"
    "- **網の作り**（docs/86 §10.3・§6）: サーバー → 味方だけに配る器（`AXGearCCTeamState::KillCall` = 通し番号・数・撃破した機体・印 On）。手元は通し番号の変わり目で型を鳴らすだけ = **型を鳴らす源は 1 つ**。撃破の知らせ（`ClientHit`）の側は計器だけ（前の版の「0.35 秒 待って来なければ前の道で鳴らす」作りは、同じ刻みの 2 機で 1 つ多い段を鳴らし直し・次の撃破が無音になった = 監査 tune4_a 直-2・直-3 を再現してから消した）。器が届いていない・サーバーの印が 0 = §8d の前の道（本人の数）で鳴らす = 黙って無音にしない。HUD が 1 秒より長く止まっていた後の古い知らせは鳴らさない。\n"
    "- **前の撃破の音（`kill`）と二重にしない**: 型の間（`xgear.CCKillTpl 1`）は、自分の撃破でも味方の撃破でも前の撃破の音は鳴らさない（味方の撃破には前から音が無い）。`xgear.CCKillTpl 0` の時 = 自分の撃破は前の撃破の音 + 声・味方の撃破は声だけ。\n"
    "- **口と戻し方**: `xgear.CCVoKillTeam 0` = 前（本人だけ・本人の数 = tune3 の形）。サーバーが読む（形 A ではサーバーに・1 台の試合ではコンソールに）。試合の前に入れる（試合中に替えると、替えた瞬間の 1 つの撃破が鳴らない・二重に鳴る事がある）。味方の響き = `xgear.CCVoKillEchoAlly 0〜3`。試し = `xgear.CCVoKillTest 3`（味方の撃破の鳴り方で 1 → 2 → 3 → 4 → 4 キル・3.5 秒おき）。\n"
    "- **試しのリグ（出荷の版に無い）**: `xgear.CCRigKill2 <秒>` = 人の機体が同じ刻みに 2 機 → +1.5 秒 1 機 → +3 秒 敵が人の機体を倒す → +4 秒 味方の bot が 1 機（人は倒れている）→ 人の機体の復帰の後 人 → 味方の順で同じ刻みに 1 機ずつ / `xgear.CCRigKill2Lag ±秒` = 段 1 の撃破の知らせを後に（+）/ 先に（−）。比べる道具 = `tools/net/xgear_entry_check.py`（1 台・2 試合）・`tools/net/xgear_teamkill_check.py`（形 A）・段ごとの回数 = `tools/audio/xgear_killchain_count.py <server.log> …`（撃破の行から数え直し、サーバーの数の行と突き合わせる）。\n"
    "\n## 9. やってはいけない事")
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("docs97 ok")
