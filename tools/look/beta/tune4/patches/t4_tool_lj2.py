# -*- coding: utf-8 -*-
# 監査 j L-j2: 形 A の比べる道具の ④（サーバーで音の側の行が 0）の型に、監査 i・j で足した世界の始めの証人の行 2 つを足す
#   （[CC-ROLE] を全部に当てる形にはしない = サーバーの撮るリグの行 [CC-ROLE] 乗り換えの台本 に当たって偽の赤になる）。1 回だけ当てる台本（正規表現は heredoc で書かない）
import io

p = "tools/net/xgear_role_net_check.py"
s = io.open(p, encoding="utf-8", newline="").read()
a = 'SND = re.compile(r"\\[CC-ROLE\\] t=\\d+ 口|ロール別の音の資産を読んだ|\\[CC-ROLE-EV\\]|\\[CC-ROLE-PERF\\]")'
b = 'SND = re.compile(r"\\[CC-ROLE\\] t=\\d+ 口|ロール別の音の資産を読んだ|\\[CC-ROLE-EV\\]|\\[CC-ROLE-PERF\\]|\\[CC-ROLE\\] 世界の始めに|\\[CC-SOUND\\] 世界の始めに")   # 監査 j L-j2: 世界の始めの証人の行 2 つ（監査 i L-i1・j L-j3）'
assert s.count(a) == 1, s.count(a)
s = s.replace(a, b)
io.open(p, "w", encoding="utf-8", newline="").write(s)
import re
ns = {}
line = [l for l in io.open(p, encoding="utf-8").read().split("\n") if l.startswith("SND = re.compile(")][0]
exec("import re\n" + line.split("#")[0], ns)
S = ns["SND"]
tests = [("[CC-ROLE] 世界の始めに前の世界の時刻を消した: 上昇 64.5", True), ("[CC-SOUND] 世界の始めに前の世界の時刻を消した: 下げの窓の終わり 74.9", True),
         ("[CC-ROLE] t=30 口 1 ｜ 波を替えた 0", True), ("[CC-ROLE-EV] t=1.0 一発", True), ("[CC-ROLE] 乗り換えの台本", False), ("[CC-SOUND] 試合の終わり: 大事な音", False)]
bad = [(t, w) for t, w in tests if bool(S.search(t)) != w]
print(("✅ " if not bad else "🔴 ") + "SND の型 %d / %d" % (len(tests) - len(bad), len(tests)), bad)
assert not bad
