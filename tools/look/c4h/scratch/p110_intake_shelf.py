# -*- coding: utf-8 -*-
"""C-4H 段 9: 棚の台座 E2 の原本で content の工程が止まる（cc_kit_intake = 原点が水平に底の中心から 1.1 cm 外れている → conform は Y だけ動かす → 止める）。
   🔴 このままだと Ric の部屋の起動（content あり）も同じ所で止まる → 受け入れの道具に「棚の資産は conform しない」表を足す（理由を印字 = docs/52 §3 の③・黙って飛ばさない）。
   加工済み（前の 1 体目の conform）と UE の網はそのまま = 置かないので見えは変わらない。3 体目が来たら表の行を外す。
   + docs/81 §0f の「この版の content で作り直した」を実際に合わせて直す。"""
import os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))


def fix(rel, pairs):
    p = os.path.join(REPO, rel)
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for old, new in pairs:
        c = s.count(old)
        if c != 1:
            raise SystemExit("PATCH FAIL %s expected 1 found %d :: %r" % (rel, c, old[:90]))
        s = s.replace(old, new)
    if crlf:
        s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode("utf-8"))
    print("ok", rel)


fix("tools/cc_kit_intake.py", [
    ("RATIO_TOL = 0.15                 # 比率のずれ（発注に対して ±15% を越えたら名指し）\n",
     "RATIO_TOL = 0.15                 # 比率のずれ（発注に対して ±15% を越えたら名指し）\n"
     "# 🔴 C-4H 段 9: 棚の資産のうち conform しない物（受け入れの物差しの外 = 盤面に置かない + conform の作法の外で止まる物）= 理由を印字して進む。\n"
     "#    加工済み（前の版の conform）と UE の網はそのまま = 置かないので見えは変わらない。出し直しが来たら行を外す（外さないと新しい原本が取り込まれない）\n"
     "#    置かない物の表 = tools/c2n/kit/cc_stage6.py の TB6_SHELF（こちらは「conform もしない」物だけ）\n"
     "SHELF_NO_CONFORM = {\n"
     "    \"CC_RELIC_PLINTH_01\": \"C-4H 段 9 = E2 の 2 体目も棚（docs/81 §0f）。原本の原点が水平に底の中心から 1.1 cm 外れている（conform は Y だけ動かす = 止まる）\",\n"
     "}\n"),
    ("        out = os.path.join(OUT_SUB, r[\"key\"] + \"_ai.glb\")\n        if a.if_needed and os.path.exists(out):\n",
     "        out = os.path.join(OUT_SUB, r[\"key\"] + \"_ai.glb\")\n"
     "        if r[\"key\"] in SHELF_NO_CONFORM:\n"
     "            print(\"  棚 %s — conform しない（%s）・加工済みは%s\" % (r[\"key\"], SHELF_NO_CONFORM[r[\"key\"]], \"前の版のまま（置かない）\" if os.path.exists(out) else \"無い（置かない）\"))\n"
     "            continue\n"
     "        if a.if_needed and os.path.exists(out):\n"),
])

fix("docs/81_CC_Order_Sheet.md", [
    ("原本は置き場に残した。この版の content で加工済みと UE の網を新しい原本から作り直した（置かない = 見えは変わらない・Ric の起動の content で盤面の建て直しが走らないように）。",
     "原本は置き場に残した。🔴 受け入れの道具（`tools/cc_kit_intake.py`）は、この原本の原点が水平に底の中心から 1.1 cm 外れている（許し = 最長辺の 1%）で止まった = Ric の起動の content も止まる → "
     "**棚の資産は conform しない表 `SHELF_NO_CONFORM` に入れた**（理由を印字して進む）= 加工済みと UE の網は前の 1 体目（6 角）のまま（置かない = 見えは変わらない）。**3 体目が来たらその行を外す**。"),
])
print("ok p110")
