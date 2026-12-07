# -*- coding: utf-8 -*-
# 台帳の ServerMove.checks の飛行の文を、既定 127 の実装に合わせる（監査 2 の 破-3・監査役の文 + 落とし口と飛び始めの項）
import io, json
p = "C:\\Users\\佐藤　陸\\prismfall\\prismfall\\data\\cc_net_registry.json"
d = json.loads(io.open(p, encoding="utf-8").read())
hits = [r for r in d["rpcs"] if r["name"] == "ServerMove"]
assert len(hits) == 1
r = hits[0]
key = "｜ オペレーターの飛行（ビット 4）= "
i = r["checks"].find(key)
assert i > 0, "飛行の文が見つからない"
new = ("｜ オペレーターの飛行（ビット 4・既定 入・新盤面だけ = 盤面 A ではサーバーが配るビットから 4 を引く）= 上の飛行の文のうち次が替わる: "
       "飛び始めの条件から「コアから 45 m の外」が無くなる（役・EN・落下中でない・封印でない・結晶の輪の帯の中でない）／ "
       "行ってよい点 = コアの円の条件は無い・代わりに結晶の輪の帯（中心から 30.5〜41.5 m・入口 4 つの ±12° の外）と落とし口（外接円 + 2.5 m）へは降りに行かない・道が輪の帯を横切る点は選ばない（盤面の境界・橋の倒れる先・敵の拠点の区画は前のまま）／ "
       "自動の降下が着かない時の諦め 3 秒（向かう間の 8 秒は前のまま）／ 高さは位置の関数（コアから 85 m の内は床 + 4 m・85 → 97 m で 12 m へ）／ "
       "飛んでいる機体は輪の帯に入れない（刻みの終わりに来た側の縁へ戻す）／ 飛行の床は走れる面だけ（印 CCK_CLS_ARENA・ROAD・PLAZA・BASE_A・BASE_B）／ "
       "降りる柱（今の高さ → 床）に走れる面でない物が在る点へは降りない（数える物 = 盤面の物〔印 CC_KIT〕と梁の箱〔CC_HALOCOL〕。追尾ドローン・カメラの柱・スキルの壁は数えない）。"
       "全部 運動の刻みの中。ビット 4 を切ると上の飛行の文のとおり")
r["checks"] = r["checks"][:i] + new
io.open(p, "w", encoding="utf-8", newline="\n").write(json.dumps(d, ensure_ascii=False, indent=1) + "\n")
print("registry b ok")
