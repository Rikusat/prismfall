# -*- coding: utf-8 -*-
"""入口のゲートの比べる道具（tune4 段 2・docs/78 §5z-24）。

  導線の台本を 2 巡（xgear.CCFlowRigLoops 2）回したログを読む:
    起動のタイトル → 確認部屋（世界を読み直す）→ タイトル（読み直す）→ 設定 → 試合 1 → リザルト → タイトル（読み直す）→ 試合 2 → リザルト → タイトル（読み直す）
  見る物 = 世界を読み直した後・前の試合の後でも、落ちずに試合へ入れて、音の受け口と撃破の型が働くか。
  （tune3 = 音の部品の「読んだ」印を静的に持ち、2 つ目の世界で落ちた。CC の確かめのランは全部 1 世界だった）

  使い方: py -3 -X utf8 tools/net/xgear_entry_check.py <ログ> [--neg] [--expect-fail]
    --neg         = 陰性対照: 2 巡目の行から後ろを切った写しで落ちるか
    --expect-fail = 落ちるはずのログ（tune3 の落ちたランの抜き書き）= 落ちたら 0 を返す
"""
import io
import re
import sys

CRASH = re.compile(r"Assertion failed|=== Critical error|Fatal error|Unhandled Exception|Array index out of bounds")
RE_SINK = re.compile(r"\[CC-SOUND\] 受け口を作った")
RE_LOAD = re.compile(r"seconds to LoadMap\(/Game/XGear/Maps/XGear_CC")
RE_BEGIN = re.compile(r"\[CC-RULE\] 試合を始める")
RE_RES = re.compile(r"\[CC-FLOW\] 試合 → リザルト")
RE_LAP2 = re.compile(r"\[CC-FLOW-RIG\] タイトルへ戻った = 2 巡目へ")
RE_END = re.compile(r"\[CC-FLOW-RIG\] タイトルへ戻った = 台本は 2 巡で終わり")
RE_PRAC = re.compile(r"\[PRAC-STAGE\] 入室")
RE_TEAM = re.compile(r"手元のチーム (\d)")
RE_SRV = re.compile(r"\[CC-TUNE\] 試合の終わり: チームの連続の撃破（xgear\.CCVoKillTeam (\d).*?チーム A 1: (\d+)・2: (\d+)・3: (\d+)・4 以上: (\d+)（最大 (\d+)）｜ チーム B 1: (\d+)・2: (\d+)・3: (\d+)・4 以上: (\d+)")
RE_CLI = re.compile(r"\[CC-VOICE\] 試合の終わり: チームの撃破の知らせ（サーバーの印 (\d).*?自分の撃破 1: (\d+)・2: (\d+)・3: (\d+)・4 以上: (\d+) ｜ 味方の撃破 1: (\d+)・2: (\d+)・3: (\d+)・4 以上: (\d+) ｜ うち自分が倒れている間 (\d+)・声の口が切で鳴らさず (\d+)・同じ回りにまとまって届いた撃破 (\d+)（うち味方名義で自分の撃破が入っていた (\d+)）・止まっていた間の知らせを飲んだ (\d+) ｜ 自分の撃破 (\d+) 回の.*?1 秒の内に来なかった (\d+)")
RE_AMB = re.compile(r"\[CC-AMB\]")


def idx(lines, rx):
    return [i for i, l in enumerate(lines) if rx.search(l)]


def check(lines, quiet=False):
    R = []
    cr = idx(lines, CRASH)
    R.append((len(cr) == 0, "落ちた行（Assertion・Critical error・Fatal・配列の外）= 0", "%d 行%s" % (len(cr), (" ｜ 最初 = 行 %d: %s" % (cr[0] + 1, lines[cr[0]][-110:])) if cr else "")))
    sk, ld = idx(lines, RE_SINK), idx(lines, RE_LOAD)
    R.append((len(ld) >= 5, "世界を読んだ回数 ≥ 5（起動・確認部屋・タイトル・試合 1 の後・試合 2 の後）", "%d 回" % len(ld)))
    R.append((len(sk) >= 5, "音の受け口を作り直した回数 ≥ 5（世界ごと）", "%d 回" % len(sk)))
    R.append((len(idx(lines, RE_PRAC)) >= 1, "確認部屋に入った", "%d 回" % len(idx(lines, RE_PRAC))))
    bg, rs, l2, en = idx(lines, RE_BEGIN), idx(lines, RE_RES), idx(lines, RE_LAP2), idx(lines, RE_END)
    R.append((len(bg) == 2, "試合を始めた = 2 回", "%d 回" % len(bg)))
    R.append((len(rs) == 2, "試合が終わってリザルトへ = 2 回", "%d 回" % len(rs)))
    ok_order = len(bg) == 2 and len(rs) == 2 and len(l2) == 1 and bg[0] < rs[0] < l2[0] < bg[1] < rs[1] and any(rs[0] < k < bg[1] for k in ld)
    R.append((ok_order, "順 = 試合 1 → リザルト → 世界を読み直す → 2 巡目 → 試合 2 → リザルト", "行 %s / %s / 2 巡目 %s" % (bg, rs, l2)))
    R.append((len(en) == 1 and len(rs) == 2 and en[0] > rs[1], "試合 2 の後にタイトルへ戻って台本が終わった", "%d 行" % len(en)))
    # 撃破の型: サーバーの数えたチームの撃破 = 手元が鳴らした型（試合ごと・自分のチームだけ = 敵のチームの撃破は鳴らさない）
    tm = [int(m.group(1)) for m in (RE_TEAM.search(l) for l in lines) if m]
    my = tm[0] if tm else -1
    sv = [m for m in (RE_SRV.search(l) for l in lines) if m]
    cl = [m for m in (RE_CLI.search(l) for l in lines) if m]
    R.append((len(sv) == 2 and len(cl) == 2 and my in (0, 1), "試合の終わりの数の行 = サーバー 2・手元 2（試合ごと）・手元のチームが読めた", "サーバー %d・手元 %d・手元のチーム %d" % (len(sv), len(cl), my)))
    tot = own = dead = merged = ownin = 0
    for k in range(min(len(sv), len(cl))):
        g = [int(x) for x in sv[k].groups()]
        a, b = g[1:5], g[6:10]
        mine, foe = (a, b) if my == 0 else (b, a)
        c = [int(x) for x in cl[k].groups()]
        on, heard, mg, inally, stale, miss = c[0], [c[1 + i] + c[5 + i] for i in range(4)], c[11], c[12], c[13], c[15]
        okk = my in (0, 1) and g[0] == 1 and on == 1 and sum(heard) + mg == sum(mine) and c[10] == 0 and miss == 0 and stale == 0
        ownin += inally
        tot += sum(mine)
        own += sum(c[1:5])
        dead += c[9]
        merged += mg
        R.append((okk, "試合 %d: 手元が鳴らした型（自分 + 味方）+ 同じ回りにまとまった数 = サーバーが数えた自分のチームの撃破（敵のチームの撃破は足さない）・知らせが来なかった 0" % (k + 1),
                  "手元 段ごと %s（自分の撃破 %s・まとまった %d・倒れている間 %d・来なかった %d）｜ サーバー 自分のチーム %s・相手のチーム %s" % (heard, c[1:5], mg, c[9], miss, mine, foe)))
    R.append((tot >= 1, "証人: 2 試合で自分のチームの撃破が 1 回以上（0 回 = 型の行は何も確かめていない）", "%d 回" % tot))
    # 監査 tune4_a 判-2: 自分の撃破の枝・倒れている間・まとまった知らせの枝に証人（リグ xgear.CCRigKill2 が毎試合 通す）
    R.append((own >= 2, "証人: 自分の撃破で鳴らした型 ≥ 2（試合ごとに 1 回以上 = リグ）", "%d 回" % own))
    R.append((dead >= 1, "証人: 自分が倒れている間に鳴らした型 ≥ 1（倒されている最中の味方にも鳴る）", "%d 回" % dead))
    R.append((ownin >= 1, "証人: 味方名義のまとまった知らせに自分の撃破が入っていた ≥ 1（人の機体 → 味方の順で同じ刻み = 自分の撃破として 1 回 鳴らす）", "%d 回" % ownin))
    R.append((merged >= 1, "証人: 同じ回りにまとまって届いた撃破 ≥ 1（同じ刻みの 2 機 = 型は 1 回・二重に鳴らさない）", "%d 回" % merged))
    if not quiet:
        for ok, name, val in R:
            print("  %s %s ｜ %s" % ("✅" if ok else "❌", name, val))
    return all(r[0] for r in R), R


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    lines = io.open(sys.argv[1], encoding="utf-8", errors="replace").read().splitlines()
    if "--neg" in sys.argv:
        l2 = idx(lines, RE_LAP2)
        if not l2:
            print("[ENTRY-CHECK] 陰性対照 🔴 元のログに 2 巡目の行が無い")
            return 1
        ok, _ = check(lines[:l2[0]], quiet=True)
        print("[ENTRY-CHECK] 陰性対照（2 巡目の行から後ろを切った写し）%s" % ("✅ 名指しした（落ちた）" if not ok else "🔴 見逃した"))
        return 0 if not ok else 1
    print("[ENTRY-CHECK] %s" % sys.argv[1])
    ok, R = check(lines)
    n = sum(1 for r in R if r[0])
    if "--expect-fail" in sys.argv:
        print("[ENTRY-CHECK] 陰性対照（落ちるはずのログ）%s ｜ ✅ %d / %d" % ("✅ 名指しした（落ちた）" if not ok else "🔴 見逃した", n, len(R)))
        return 0 if not ok else 1
    print("[ENTRY-CHECK] %s ✅ %d / %d" % ("✅ 全部" if ok else "🔴 落ちた行がある", n, len(R)))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
