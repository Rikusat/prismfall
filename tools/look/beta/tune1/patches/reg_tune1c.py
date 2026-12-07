# -*- coding: utf-8 -*-
# 台帳の注を docs/78 §5z-17（ビット 128）に合わせる: NetOwn（PanT・PanCdT・PanOwnT）/ StatusBits（16・32）/ Rule5t（128・xgear.CCTuneB）/ Fields（7 の踏む判定・4 の v2）/ ServerMove.checks（加速パネル）
import io, json
p = "C:/Users/佐藤　陸/prismfall/prismfall/data/cc_net_registry.json"
d = json.loads(io.open(p, encoding="utf-8").read())
def rep_(name):
    h = [r for r in d["replicated"] if r["name"] == name]
    assert len(h) == 1, name
    return h[0]
TAG = "🔴 docs/78 §5z-17"
r = rep_("AXGearCCPawn::NetOwn")
assert TAG not in r["note"]
r["note"] += ("・" + TAG + "（ビット 128）: PanT（加速パネルの加速の残り）・PanCdT（再使用の残り）・PanOwnT（自分で置いた所を仮のパネルとして踏む残り）= 運動の状態の欄 = 加速パネルは運動の刻みの中で決める（手元の先読み）。"
              "この時 上の「加速パネルを踏んだ時 = SpeedPct と外からの押しをサーバーが書く」は使わない（SpeedPct にパネルの倍率は入らない・蹴りは刻みの中で両側が同じ刻みに入れる）。"
              "照合 = PanT の有無と差 0.06 秒・PanOwnT の有無・PanCdT の差 0.3 秒が違えば踏み直す（原因の札のビット 128）。サーバーの規則が退けた時（落とし口の上・橋の倒れる先・床が無い・動く物の上・規則の bCan が偽）は PanT・PanOwnT・PanCdT を 0 に戻す = 手元は照合で取り消される")
r = rep_("AXGearCCPawn::StatusBits")
assert TAG not in r["note"]
r["note"] += ("・" + TAG + "（ビット 128）: 16 = アーマーブレイクの構え（アサルトの E の使用中 = 使った本人のオーラを全員の画面に出す元。前は持ち主だけの欄からしか読めず、他の画面に何も出なかった）・32 = 加速パネルの加速中（運動の PanT > 0・見えだけ）。"
              "どちらも敵にも届く = 見えている機体の「今 何を使っているか」で、位置・照準・HP は増えない。分身にも本体と同じに立つ（構えの終わりと PanT を出た時に写す）")
r = rep_("AXGearCCGameState::Rule5t")
assert TAG not in r["note"]
r["note"] += ("・" + TAG + ": 上の 8 ビットの 128 = 実走の判定の直し（加速パネル v2 = 運動の刻みの中で決める・× 2.0・コアの内部にも置ける ／ サーバーだけの xgear.CCTuneB〔配らない・既定 3〕= 1 衛星攻撃 v2・2 巡回する分身）。既定 255。127 = 段 1 の形。"
              "手元が読むのはビット 128 と 32（機体が運動へ bPanTune を入れる）と見え")
r = rep_("AXGearCCGameState::Fields")
assert TAG not in r["note"]
r["note"] += ("・" + TAG + "（ビット 128）: 7 加速パネル = 踏んだ判定は運動の刻みの中（機体が味方のパネルを運動へ入れる = PanCm・PanDirW・PanHalfLenCm・PanHalfWCm・PanZCm・PanStartS・倍率 PanKIn = AllyPct）。効き始め = StartTime + 0.30 秒（配られた区画が手元に届くまでの間 = 両側が同じ刻みから読む）。"
              "置いた本人は押した刻みから 0.50 秒の間「自分で置いた所」（運動の状態 PanOwnX・PanOwnY・PanOwnYaw = サーバーの規則が区画を置く所と同じ）を仮のパネルとして踏む。"
              "4 衛星攻撃の予告 v2 = 予告 2.0 秒・半径 6 m・16 発（終盤 20）・0.15 秒おき（同時に出る輪は 1 つの奥の手で最大 14【測】）= 位置は対象の今の位置・先回り・周りに散らした点（対象から 7〜16 m・乱数は使わない）= 予告の輪が、印の付いた敵のだいたいの位置を全員に教える（段 1 と同じ性質）")
h = [r for r in d["rpcs"] if r["name"] == "ServerMove"]
assert len(h) == 1 and TAG not in h[0]["checks"]
h[0]["checks"] += ("｜ " + TAG + "（ビット 128）加速パネル = 運動の刻みの中で決める: 自分で置く = Q の押した瞬間・サポートの役・再使用（状態 PanCdT）が明けている・地上（飛行中と落下中でない）・動ける・麻痺と封印でない → 押した刻みの位置と向きを状態に残す（サーバーの規則がその位置に区画を置く。"
                   "規則の側の確かめ = 落とし口の上・可動橋と橋の倒れる先・下に床が無い・動く物の上・規則の bCan → 退けたら状態を戻す）／ 踏む = 味方のパネルの長方形の内・パネルの高さ ± 2.5 m・地上 → 残りを満に戻す・入った刻みに蹴り（押されている最中は蹴らない）／ 速さの頭打ち × 倍率は残りが在る刻みだけ。"
                   "数（倍率・長さ・蹴り・再使用）は機体が運動へ入れる（サーバーの上書き xgear.CC5tP は、倍率だけ区画の AllyPct で手元へ届く。長さ・蹴り・再使用を上書きする時は形 A では両側に入れる）")
io.open(p, "w", encoding="utf-8", newline="\n").write(json.dumps(d, ensure_ascii=False, indent=1) + "\n")
print("registry c ok")
