# -*- coding: utf-8 -*-
# docs/100 §7.1: 網の台帳（data/cc_net_registry.json）に、足した複製の変数 AXGearCCGameState::BlueTeam と、サーバーだけが書く値の行を足す。
import io
import os

REG = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", "..", "data", "cc_net_registry.json"))
g = io.open(REG, encoding="utf-8", newline="").read()
assert "AXGearCCGameState::BlueTeam" not in g
# 複製の変数: Rule5t の行の前に足す
anchor = '"name": "AXGearCCGameState::Rule5t",'
assert g.count(anchor) == 1
i = g.index(anchor)
j = g.rfind("{", 0, i)
ind = g[g.rfind("\n", 0, j) + 1:j]
entry = ('{\n' + ind + ' "name": "AXGearCCGameState::BlueTeam",\n' + ind + ' "to": "全員",\n' + ind +
         ' "rate": "変わったとき（世界の始めに 1 回・同じ世界の 2 試合目からは試合の始めに 1 回・口 xgear.CCTeamColor を替えた時）= 1 バイト",\n' + ind +
         ' "note": "🔴 docs/100 §7.1（Ric 2026-12-10 22:15）: 青で描くチームの番号（0 = チーム A / 1 = チーム B）。見えだけ = 規則・運動・bot は読まない（読むのは色を決める手元の関数 XGearCCCfg::SyncBlueTeam だけ）。'
         '決めるのはサーバーの GameMode（XGearCCDecideBlue・実時間の時計の下のビット = 試合の種と FMath の乱数を使わない・自動のランは自チーム青に固定）。全員に同じ値 = 敵に隠す物ではない（色の割り当て）"\n' + ind + '},\n' + ind)
g = g[:j] + entry + g[j:]
# サーバーだけが書く値
anchor2 = '"name": "同じ種の番号（DetSerial・DetDecoySerial = サーバーだけ・複製しない = C-381）",'
assert g.count(anchor2) == 1
i = g.index(anchor2)
j = g.rfind("{", 0, i)
ind = g[g.rfind("\n", 0, j) + 1:j]
entry2 = ('{\n' + ind + ' "name": "青のチームの番号（GameState::BlueTeam = docs/100 §7.1）",\n' + ind +
          ' "pattern": "(->|\\\\.)BlueTeam\\\\s*(=[^=]|\\\\+=|-=|\\\\+\\\\+|--)",\n' + ind +
          ' "allow_files": [\n' + ind + '  "XGearCCGameMode\\\\.(cpp|h)",\n' + ind + '  "XGearCCGameState\\\\.h"\n' + ind + ' ]\n' + ind + '},\n' + ind)
g = g[:j] + entry2 + g[j:]
io.open(REG, "w", encoding="utf-8", newline="").write(g)
print("registry: +1 replicated（BlueTeam）・+1 server_only_writes")
