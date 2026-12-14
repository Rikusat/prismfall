# -*- coding: utf-8 -*-
"""HUD4 段 D: 作戦会議の実キーのリグ（xgear.CCMeetRig 1・導線の中）の判定。UE なし。
  py -3 -X utf8 tools/look/beta/hud4/scripts/h4_meet_check.py <ue.log> [--neg 行の番号]
  行 = 会議の始め〜出撃の間の [CC-MEET] の行が、決まった順に 1 つずつ現れるか（前の行の後ろで探す）
     + 線の点が 5 以上（間引きを通った）+ 準備完了の取り消しが無い（台本は 1 回だけ押す）+ 押してから出撃まで ≈ 5 秒（4〜6.5）
     + 出撃のロール = 札で選んだロール（[CC-FLOW] ロール = サポート）+ 出撃で線とステッカーを消した（線 1・ステッカー 2）
  --neg N = 陰性対照: 行 N の手がかりの行をログから抜いた写しで判定（その行が 🔴 になるはず）
"""
import io
import re
import sys
from datetime import datetime

ROWS = [
    ("会議が始まった", r"\[CC-MEET\] 作戦会議を始めた"),
    ("札 3 のクリック = ロール サポート・bot が譲る", r"\[CC-MEET\] ロール = サポート（札のクリック）｜ 譲った味方の bot = (?!なし)"),
    ("2 キー = ステッカー 2 を選んだ", r"\[CC-MEET\] ステッカー 2 を選んだ"),
    ("盤面を左クリック = ステッカー 2 を置いた", r"\[CC-MEET\] ステッカー 2 を置いた"),
    ("左の長押し = 線を描き始めた", r"\[CC-MEET\] 線を描き始めた"),
    ("離した = 線を引いた（矢印）", r"\[CC-MEET\] 線を引いた（(\d+) 点"),
    ("Z = 線を 1 つ戻した", r"\[CC-MEET\] Z = 線 を 1 つ戻した"),
    ("線 2", r"\[CC-MEET\] 線を引いた（(\d+) 点"),
    ("右クリック = ステッカー 2 を消した", r"\[CC-MEET\] 右クリック = ステッカー（種類 2） を消した"),
    ("5 → 置いた", r"\[CC-MEET\] ステッカー 5 を置いた"),
    ("C = 自分の物を全部消した（2 個 = 線 2 とステッカー 5）", r"\[CC-MEET\] C = 自分の物を全部消した（2 個）"),
    ("線 3（残す）", r"\[CC-MEET\] 線を引いた（(\d+) 点"),
    ("ステッカー 1 を置いた", r"\[CC-MEET\] ステッカー 1 を置いた"),
    ("ステッカー 6 を置いた", r"\[CC-MEET\] ステッカー 6 を置いた"),
    ("Space = 準備完了 → 残り 5 秒", r"\[CC-MEET\] 準備完了 = 押した（Space）→ 残り 5\.0 秒"),
    ("出撃 = 線 1・ステッカー 2 を消した", r"\[CC-MEET\] 会議の終わり（出撃）= 線 1 本・ステッカー 2 個"),
    ("出撃のロール = サポート（重なり 0）", r"\[CC-FLOW\] ロール = サポート ｜ .* ｜ 自分のチームのロールの重なり 0"),
]
TS = re.compile(r"^\[(\d{4})\.(\d\d)\.(\d\d)-(\d\d)\.(\d\d)\.(\d\d):(\d{3})\]")


def ts(l):
    m = TS.match(l)
    if not m:
        return None
    y, mo, d, h, mi, s, ms = (int(x) for x in m.groups())
    return datetime(y, mo, d, h, mi, s, ms * 1000)


def main():
    a = sys.argv[1:]
    neg = None
    if "--neg" in a:
        i = a.index("--neg")
        neg = int(a[i + 1])
        a = a[:i] + a[i + 2:]
    lines = [l.rstrip("\n") for l in io.open(a[0], encoding="utf-8", errors="replace")]
    if neg is not None:
        pos = 0
        for k, (_n, rx) in enumerate(ROWS):
            j = next((i for i in range(pos, len(lines)) if re.search(rx, lines[i])), None)
            if j is None:
                break
            if k == neg - 1:
                lines = lines[:j] + lines[j + 1:]
                break
            pos = j + 1
        print("[MEET-CHECK] 陰性対照: 行 %d（%s）の手がかりの行を抜いた写しで判定" % (neg, ROWS[neg - 1][0]))
    ok, ng, pos = 0, 0, 0
    found = {}
    for n, (name, rx) in enumerate(ROWS, 1):
        j = next((i for i in range(pos, len(lines)) if re.search(rx, lines[i])), None)
        if j is None:
            print("  🔴 %2d %s ｜ 前の行の後ろに無い" % (n, name))
            ng += 1
            continue
        found[n] = j
        l = lines[j]
        print("  ✅ %2d %s ｜ %s" % (n, name, l[l.index("[CC-"):][:90]))
        ok += 1
        pos = j + 1
    # 線の点（間引きを通った点）≥ 5
    pts = [int(re.search(r"線を引いた（(\d+) 点", lines[found[k]]).group(1)) for k in (6, 8, 12) if k in found]
    good = len(pts) == 3 and min(pts) >= 5
    print("  %s %2d 線の点 ≥ 5（左の長押しで動かした = 6 px・1 秒 20 点の間引きを通った）｜ %s" % ("✅" if good else "🔴", len(ROWS) + 1, pts))
    ok += good
    ng += not good
    # 準備完了の取り消しが無い
    cx = [l for l in lines if "[CC-MEET] 準備完了 = 取り消した" in l]
    good = len(cx) == 0
    print("  %s %2d 準備完了の取り消しが無い（台本は Space を 1 回）｜ %d 行" % ("✅" if good else "🔴", len(ROWS) + 2, len(cx)))
    ok += good
    ng += not good
    # 押してから出撃まで ≈ 5 秒
    if 15 in found and 16 in found and ts(lines[found[15]]) and ts(lines[found[16]]):
        dt = (ts(lines[found[16]]) - ts(lines[found[15]])).total_seconds()
        good = 4.0 <= dt <= 6.5
        print("  %s %2d 準備完了から出撃まで ≈ 5 秒（全員の準備完了 = 残り 5 秒）｜ %.2f 秒" % ("✅" if good else "🔴", len(ROWS) + 3, dt))
    else:
        good = False
        print("  🔴 %2d 準備完了から出撃までの秒が読めない" % (len(ROWS) + 3))
    ok += good
    ng += not good
    print("[MEET-CHECK] %s %d / %d 行" % ("✅" if ng == 0 else "🔴", ok, ok + ng))
    return 0 if ng == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
