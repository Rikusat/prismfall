# -*- coding: utf-8 -*-
# 台帳 data/cc_net_registry.json の注を段 1 の実装に合わせる（監査 1 の 破-2・監査役の「台帳に足す行」+ 1e の FlyAutoT）。数（口 5・複製の変数 77）は変わらない
import io, json
p = "C:\\Users\\佐藤　陸\\prismfall\\prismfall\\data\\cc_net_registry.json"
d = json.loads(io.open(p, encoding="utf-8").read())
MARK = "docs/78 §5z-15"


def rep_of(name):
    hits = [r for r in d["replicated"] if r["name"] == name]
    assert len(hits) == 1, (name, len(hits))
    return hits[0]


def rpc_of(name):
    hits = [r for r in d["rpcs"] if r["name"] == name]
    assert len(hits) == 1, (name, len(hits))
    return hits[0]


def add(row, key, text):
    if text[:40] in row[key]:
        return
    row[key] = row[key] + text


r = rep_of("AXGearCCGameState::Rule5t")
r["rate"] = "変わったとき・上限 10 /s（試合の頭に 1 回・サーバーの cvar を変えた時）"
r["note"] = ("🔴 uint16（docs/78 §5z-15 で uint8 から広げた・複製の変数の数は変わらない）。下の 8 ビット = サーバーの xgear.CC5t（1 右クリックのアビリティ / 2 ジャマーの強化 / 4 進む壁 / 8 bot が使う / 16 進む壁が自陣の拠点の区画の中の機体も押す / 32 姿を消したジャマーが E を使うと右クリックの透明が解ける = docs/78 §5z-4 ③・既定 47）。"
             "上の 8 ビット = サーバーの xgear.CCTune（1 重散弾 / 2 アサルトの威力 / 4 低空飛行と着地 / 8 衛星攻撃 / 16 ジャマーの分身と奥の手の間の射撃の止め / 32 サポートの付け替えと加速パネル / 64 bot が使う・0 = 前の仕様）= 読むのは TuneBits()。"
             "書くのは XGearCCSkills.cpp の TickSkills の頭だけ。手元の見え（武器の行 = 見せ弾の間隔と散り・4 枠目・サポートの枠と音・衛星攻撃の対象なしの印・奥の手の間の見せ弾の止め・進む壁の拠点の免除・飛行の低空の区域と輪の帯 = 機体が運動へ入れる数）と bot の目（Bits5t・BitsTune）が読む = 規則は全員に知られてよい。"
             "読む側は必ずマスクする（下 = & 255 かビットごと・上 = TuneBits()）。ビット 32（CC5t）は手元は読まない（透明は予測しない = AltBits が届いてから見えが変わる）・bot の頭が読む（W.Bits5t）")
add(rep_of("AXGearCCGameState::Fields"), "note",
    "・🔴 docs/78 §5z-15: 7 加速パネル（サポートの Q・長方形 = Pos 中心・Yaw・Len・R 半幅・AllyPct = 速さの頭打ちの倍率 %・StartTime = 置いた時刻・EndTime = 置いた時刻 + 36000 秒 = 試合の終わりまで残る・チームで 3 枚まで）。踏んだ判定はサーバーだけ（TickPanels）= 運動の刻みへは渡さない（速さは SpeedK → 持ち主の SpeedPct・入りの蹴りは Ext*）。"
    "4 のうち StartTime > 0 = 衛星攻撃の予告（1 回に 9 個・終盤 12 個を 0.3 秒おき・各 1.3 秒で着弾・足すたびに ForceNetUpdate）= 前のサテライトレイは StartTime 0。対象の一覧は配らない（届くのは予告の位置だけ = 印の付いた敵本人には、足元の予告で印が分かる）")
add(rep_of("AXGearCCPawn::NetSkill"), "note",
    "・🔴 docs/78 §5z-15（xgear.CCTune のビット 32・サポート）: ReadyQ = 加速パネルの再使用が明ける時刻 / Charges = 置いてあるチームのパネルの枚数 / UseQ = パネルを置いた・UseAlt = リペアビームを繋いだ（鍵の付け替え）。ビット 8（オペレーター）: UseF = 衛星攻撃を使った（対象 0 で退けた時は進まない）")
add(rep_of("AXGearCCPawn::NetOwn"), "note",
    "・🔴 docs/78 §5z-15: 加速パネルを踏んだ時 = SpeedPct（× 1.5 を 3 秒・回復ビームとミラージュの倍率に掛かる・積は 2.55 で頭打ち = uint8）と外からの押し（ExtVX・ExtVY・ExtT・ExtT0 = 入りの蹴り 14 m/s・0.35 秒・押されている最中は蹴らない）をサーバーが書く = 切り替えごとに照合で 1 回 戻る（形 A の実測 = REPORT_tune1_stage1）。"
    "FlyAutoT = 自動の着地の秒（前の監査の宿題 = docs/83 §13.15・持ち主だけ・踏み直しの土台に入る）")
add(rpc_of("ServerMove"), "checks",
    " ｜ 🔴 docs/78 §5z-15（xgear.CCTune）: サポート（ビット 32）= リペアビームの鍵は右クリック（押した瞬間 = SkillEdge の 8・中身の確かめは前のまま）・Q = 加速パネル（再使用 120 秒・封印 / 麻痺 / 撃破で不可・飛行中と落下中は不可・コアの内部 r 31 m は不可・橋の倒れる先は不可・下 4 m に床・動く物の上は不可・チームで 3 枚 = 4 枚目で古い 1 枚が消える・敵の拠点の区画には運動の押し戻しで入れない）"
    "｜ オペレーター（ビット 8）= 衛星攻撃: 奥の手 100・自陣の拠点の区画の中からは出せない・対象（自チームの印 + 自チームのドローンの的・CanHarm を通る・透明で印の無い敵は除く）が 0 なら退ける（たまりは残る）・対象と落とす点はサーバーが決める（照準を読まない）"
    "｜ ジャマー（ビット 16）= ミラージュの透明の間は主射撃のビットを捨てる（E は通す）・右クリックの透明は入れない"
    "｜ オペレーターの飛行（ビット 4）= 高さは位置の関数（コアから 85 m の内は床 + 4 m）・輪の帯（30.5〜41.5 m）は入口の ±12° の内だけ・飛行の床は走れる面だけ・降りる柱に物が在る点へは降りない（全部 運動の刻みの中 = 両側で同じ式）")
add(rpc_of("ClientHit"), "rate",
    " / 衛星攻撃（xgear.CCTune のビット 8）= 1 発ごとに相手ごと 1 回・同じ相手へは 0.6 秒に 1 回まで（1 回の発動で 9 発・終盤 12 発）")
add(rpc_of("MultiFire"), "rate",
    " / 分身（xgear.CCTune のビット 16）= 的を持つ分身は本体が撃たなくても自分の間隔で呼ぶ（アーク散弾 2 /s × 分身 最大 6 体）/ 重散弾 = 1 発（9 粒）に 1 回")
io.open(p, "w", encoding="utf-8", newline="\n").write(json.dumps(d, ensure_ascii=False, indent=1) + "\n")
print("registry ok", MARK)
