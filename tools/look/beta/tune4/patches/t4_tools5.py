# -*- coding: utf-8 -*-
# tune4 監査 d の軽い物（道具だけ・UE なし）:
#   軽-d2: 差の計器の陽性対照に「向き」を足す（--lag-rig=+ = 撃破の知らせを後に = チームの知らせが先 = 差は負 / --lag-rig=- = 知らせが先 = 差は正）。
#          線 60 ms は fa_b2_lagp を見た後で 120 から下げた（数の欄の 0.10 秒の道が先に拾う = −107 ms）= STATE に書く。
#   軽-d4: 形 A のゲート（forma・teamkill）= 始まりの印より新しいログだけを読む（札を使い回した時に前の回のログを読まない）。
import io

p = "tools/net/xgear_teamkill_check.py"
s = io.open(p, encoding="utf-8").read()


def rep(a, b):
    global s
    assert s.count(a) == 1, (s.count(a), a[:80])
    s = s.replace(a, b)


rep('    old, alln, noown, lagrig = "--old" in a, "--all" in a, "--no-own" in a, "--lag-rig" in a\n',
    '    old, alln, noown = "--old" in a, "--all" in a, "--no-own" in a\n'
    '    lagrig = next((x for x in a if x.startswith("--lag-rig")), "")\n'
    '    lagsign = lagrig[len("--lag-rig="):] if lagrig.startswith("--lag-rig=") else ""\n'
    '    if lagrig and lagsign not in ("+", "-"):\n'
    '        print("[TEAMKILL-CHECK] 🔴 --lag-rig には向きを付ける（--lag-rig=+ = 撃破の知らせを後に / --lag-rig=- = 先に）")\n'
    '        return 2\n')
i = s.index('                    R.append((60 <= max(abs(lo), abs(hi)) <= 350,')
j = s.index("\n", i) + 1
s = s[:i] + ('                    # 監査 tune4_d 軽-d2: 線 60 ms は fa_b2_lagp を見た後で 120 から下げた（撃破の知らせを後にしても、数の欄の 0.10 秒の道が先に拾う = −107 ms）。向きも見る\n'
             '                    if lagsign == "+":\n'
             '                        R.append((-350 <= lo <= -60, "計器の陽性対照（リグ xgear.CCRigKill2Lag +0.2 = 撃破の知らせを後に）: 差の計器が −60〜−350 ms を読んだ（負 = チームの知らせが先・0 しか読めない計器でない）", "平均 %d ms（%d〜%d）・%d 回" % (avg, lo, hi, nown)))\n'
             '                    else:\n'
             '                        R.append((60 <= hi <= 350, "計器の陽性対照（リグ xgear.CCRigKill2Lag −0.2 = 撃破の知らせを先に）: 差の計器が +60〜+350 ms を読んだ（正 = 撃破の知らせが先・0 しか読めない計器でない）", "平均 %d ms（%d〜%d）・%d 回" % (avg, lo, hi, nown)))\n') + s[j:]
rep("    --lag-rig = 差の計器の陽性対照のラン（リグ xgear.CCRigKill2Lag ±0.2 = 撃破の知らせとチームの知らせを別のコマに届ける）: 差の線と 音 ↔ 印 の行は見ない\n",
    "    --lag-rig=+ / --lag-rig=- = 差の計器の陽性対照のラン（リグ xgear.CCRigKill2Lag +0.2 / −0.2 = 撃破の知らせを後に / 先に）: 差の向きと大きさを見る・差の線と 音 ↔ 印 の行は見ない\n")
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("teamkill_check ok")

# ---- ゲートの台本: 始まりの印より新しいログだけ ----
p = "tools/look/beta/board/gate_p3a.sh"
s = io.open(p, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in s else "\n"
for key, chk in (("forma", "xgear_forma_check.py"), ("teamkill", "xgear_teamkill_check.py")):
    head = "  " + key + ")" + nl
    assert s.count(head) == 1, key
    i = s.index(head)
    j = s.index("    py -3 -X utf8 tools/net/xgear_net_run.py", i)
    s = s[:j] + ("    mkdir -p \"$O\"; touch \"$O.start\"   # 監査 tune4_d 軽-d4: 札を使い回しても前の回のログを読まない（始まりの印より新しいログだけ）" + nl) + s[j:]
    k = s.index("    py -3 -X utf8 tools/net/" + chk, j)
    s = s[:k] + ("    for f in server.log client.log; do [ -f \"$O/$f\" ] && [ ! \"$O/$f\" -nt \"$O.start\" ] && { echo \"🔴 $f が始まりの印より古い = 前の回のログ（この回は書いていない）\" >> \"$O.txt\"; rc=$((rc + 1)); }; done" + nl) + s[k:]
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("gate ok")
