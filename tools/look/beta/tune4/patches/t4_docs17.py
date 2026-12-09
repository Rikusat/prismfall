# -*- coding: utf-8 -*-
# RUNBOOK: BP12 の「32 本」→ 表の 44 行 / BP22・BP26 を bot の試合で起きる形に（味方のサポートの bot は 30 m の内・見える・HP が減った味方へ
# 右クリックの回復ビームを押し続ける = XGearCCBotBrain.cpp の case 2 の bNeed）。1 回だけ当てる台本
import io

p = "RUNBOOK_Ric.md"
s = io.open(p, encoding="utf-8", newline="").read()


def rep(a, b):
    global s
    assert s.count(a) == 1, (s.count(a), a[:60])
    s = s.replace(a, b)


rep("| BP12 | 試合中に `xgear.CCRoleTest 1` | 32 本が表の順に 1.5 秒おきに 1 回ずつ",
    "| BP12 | 試合中に `xgear.CCRoleTest 1` | 表の 44 行（右クリックの 9 行を含む）が表の順に 1.5 秒おきに 1 回ずつ")
rep("| BP22 | ディフェンダー: 右クリック（バリア）→ 敵に撃たせる（撃たれる側）|",
    "| BP22 | ディフェンダー: 撃ってくる敵（bot）の方へ右クリック（バリア）を押し続ける（撃たれる側）|")
rep("| BP26 | 回復される側: 味方のサポートに回復ビームを当ててもらう |",
    "| BP26 | 回復される側: 敵に撃たれて HP が減った状態で、味方のサポート（bot）の 30 m の内・見える所に居る（bot が回復ビームを当ててくる）|")
io.open(p, "w", encoding="utf-8", newline="").write(s)
c = io.open(p, encoding="utf-8").read()
ok = ("表の 44 行（右クリックの 9 行を含む）" in c and "32 本が表の順に" not in c
      and "撃ってくる敵（bot）の方へ右クリック" in c and "味方のサポート（bot）の 30 m の内" in c)
print(("✅ " if ok else "🔴 ") + "RUNBOOK BP12・BP22・BP26")
assert ok
