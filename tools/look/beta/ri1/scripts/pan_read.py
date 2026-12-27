# -*- coding: utf-8 -*-
"""形 A の加速パネルの測りを読む: 起動の引数に口の字が在るか・サーバーが置いた時刻・手元の戻しの行（大きさ・札）。"""
import io, re, sys, os, time
d = sys.argv[1]
sv = io.open(os.path.join(d, "server.log"), encoding="utf-8", errors="replace").read().split("\n")
cl = io.open(os.path.join(d, "client.log"), encoding="utf-8", errors="replace").read().split("\n")
def cmdline(L):
    for l in L:
        if "Command Line" in l:
            m = re.search(r'ExecCmds="([^"]*)"', l)
            return m.group(1) if m else l[:200]
    return "?"
print("置いた時刻 =", time.strftime("%H:%M", time.localtime(os.path.getmtime(os.path.join(d, "server.log")))))
for nm, L in (("サーバー", sv), ("クライアント", cl)):
    c = cmdline(L)
    print(nm, "の命令に xgear.CCRi の字:", "在る = " + ",".join(re.findall(r"xgear\.CCRi \d+", c)) if "xgear.CCRi " in c else "無い", "｜ 壊す口:", ",".join(re.findall(r"xgear\.CCRdmBug \d+", c)) or "無い")
print("サーバーの [CC-RDM] の行:", sum(1 for l in sv if "CC-RDM]" in l))
put = [l for l in sv if "CC-RDM]" in l and ("置いた" in l) and ("pan" in l or "加速パネル" in l)]
for l in put[:8]:
    print("  置いた:", re.sub(r"^\[[^\]]*\]\[[ 0-9]*\]LogTemp: \w+: ", "", l)[:170])
rej = [l for l in sv if "CC-RDM]" in l and ": 退けた" in l]
print("サーバーが退けた行:", len(rej))
corr = [l for l in cl if "CC-NETCAUSE] 戻し" in l]
big = []
for l in corr:
    m = re.search(r"cm=([0-9.]+)", l)
    if m and float(m.group(1)) > 30.0: big.append(l)
vals = [float(re.search(r"cm=([0-9.]+)", l).group(1)) for l in corr if re.search(r"cm=([0-9.]+)", l)]
print("手元の戻しの行:", len(corr), "・最大", max(vals) if vals else 0, "cm・30 cm 超", len(big))
for l in corr[:12]:
    print("  ", " ".join(re.findall(r"(?:t|cm|札|sw|v)=\S+", l)))
