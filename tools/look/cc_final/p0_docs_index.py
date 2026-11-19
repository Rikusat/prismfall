# -*- coding: utf-8 -*-
"""完成フェーズ 段 0: docs/81 v15（§2-F = スキルの発注）と CLAUDE.md の索引（docs/85〜90）と ref_sheets.py の出力先の直し。コードは変えない。"""
import os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))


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


F = """### 2-F. 🔴 スキルの物の発注（v15・2026-11-19・完成フェーズ 段 0 = docs/89 §4・docs/90 §3）

- 壁・天蓋・弾・分身・前触れ・ビーム・区画は**結晶と光 = CC の手続き生成と材**（発注しない）。資産が要るのは下の 2 体だけ。届くまでは仮の形（印つき）で進める。
- 置き場 = `assets/ai_models/core_conquest/skills/`（新しい群）。🔴 置く前に CC が受け入れの道具に群の扱い（前の向き・大きさ）を足す = 段 4 の前に報告で知らせる。先に置いても壊れない（回転と原点だけの加工が走る）。

| 番号 | ファイル | 役 | 寸法の目安 m | 置く数 | 面数の目安 | 触れるか |
|---|---|---|---|---:|---:|---|
| F1（優先 A）| CC_SKILL_DRONE_01 | オペレーターの追尾ドローン（敵を追って張り付く小さな機械）| 1.2 × 1.2 × 0.5 | 実行時に最大 2 | ≤ 6,000 | 弾が当たる（HP 150）・機体は素通り |
| F2（優先 B）| CC_REPAIR_PAD_01 | 修理点の装置（資源点 4 か所の床に置く低い台・上に乗れる）| 6 × 6 × 0.4 | 4 | 3,000〜6,000 | ◎ 上面は平ら ±5 cm・縁の段は 0.15 m 以下（機体が乗り上げる）|

```text
F1 CC_SKILL_DRONE_01
Small hovering scout drone for a sci-fi arena game: compact body about two and a half times wider than tall;
one faceted crystal eye lens at the front (the front is clearly readable), three short swept blade-like fins arranged symmetrically around the body;
no propellers, no legs, no landing gear, no weapons, no antennae thinner than a finger;
gunmetal armor panels with thin recessed seams, the eye lens and seams are emissive in neutral white (team color is applied in engine);
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like; flat-ish underside;
single object, centered, no base, no stand, game asset, PBR, no baked shadows
```

```text
F2 CC_REPAIR_PAD_01
Low octagonal repair platform set into the floor of an ancient crystal mining site: exactly eight equal sides, fifteen times wider than tall;
the top is one flat face with shallow flush-cut channels radiating from a small central crystal node that does not rise above the top face;
the outer edge is a single low bevel a vehicle can drive over, no rim, no walls, no posts, no steps;
pale grey-violet stone (light lavender-grey, not dark) with thin emissive neutral-white lines cut flush into the top;
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like;
no metal railings, nothing rising above the top face; single object, game asset, PBR, no baked shadows
```

"""

fix("docs/81_CC_Order_Sheet.md", [
    ("- **版: v14（2026-11-19・C-4H 段 9 = Ric が出し直した E2 を測った = §0f）**",
     "- **版: v15（2026-11-19・完成フェーズ 段 0 = docs/89・docs/90）**: スキルの物の発注を足した（§2-F = **追尾ドローン F1**・修理点の台 F2）。壁・天蓋・弾・分身は CC の手続き生成（発注なし）。E2 は Ric が八角の下絵から作り直し中（§0f）。\n"
     "- **前の版: v14（2026-11-19・C-4H 段 9 = Ric が出し直した E2 を測った = §0f）**"),
    ("## 3. 頼む順\n", F + "## 3. 頼む順\n"),
])

ROWS = """| 85 | `docs/85_Network_Research.md` | **ネットワークの調査**（Ric 配置）。サーバー権威 + 自機の予測 + 他機の補間・自前の運動・標準の複製・最初はリッスン + Steam 中継・段 S0〜S6 | 網に触る前 |
| 86 | `docs/86_CC_Network_Design.md` | 🔴 **CORE CONQUEST のネットワークの設計**（CC 起案・Ric の段 0 の判定待ち）。形 A（描かないサーバー + クライアント）/ 形 B（親 + bot 7）・運動 = 固定の刻み + 入力と状態の構造体・時刻で動く物・弾・**敵に配らない値**・**決まり N-1〜N-15**・試験 T1〜T7・監査役 | **CC の網・規則・スキルを触るとき** |
| 87 | `docs/87_CORE_CONQUEST_Completion_Brief.md` | 🔴 **完成フェーズの要綱（Ric 配置 = 承認・このフェーズの正）**。ゴール = 次の確認で普通に遊べる完成レベル・権限と守る線 7 つ・必ず入れるスキル・ネットワークと監査役・段 0 で 1 回だけ止まる | **完成フェーズの間は常に最初** |
| 88 | `docs/88_CC_Reference_Reading.md` | **参照の読み取り**（CC 起案）。読んだ物と読めなかった物・ゴールライン・取り込みの表（採る / 採らない）・コマで数えた数・**批評役の採点の基準 8 軸** | HUD・手応え・敵対レビューを触るとき |
| 89 | `docs/89_CC_Game_Design.md` | 🔴 **CORE CONQUEST のゲームの設計書**（CC 起案・Ric の段 0 の判定待ち）。8:00・600 P・終盤 5:00・制圧と得点・HP と主射撃・**5 ロールのスキル 15 + 特性 5**（★ = Ric の必須）・ロール選択・仮の印・HUD・導線・音・bot・完成の外 | **CC の規則・数・スキル・HUD・bot を触るとき** |
| 90 | `docs/90_CC_Completion_Plan.md` | **段の切り方と「完成」の条件**（CC 起案）。K1〜K11（陰性対照つき）・段 1〜8・発注・Ric が最後に遊ぶ見る順 | 段を進めるとき / 完成を名乗る前 |
"""
fix("CLAUDE.md", [
    ("| 70 | `docs/70_Shelved_Specs.md` |", ROWS + "| 70 | `docs/70_Shelved_Specs.md` |"),
])
p = os.path.join(REPO, "tools", "look", "cc_final", "ref_sheets.py")
s = open(p, encoding="utf-8").read()
old = 'out = os.path.join(r"C:\\xgear_tools\\ref_frames", name)'
assert s.count(old) == 1
s = s.replace(old, 'out = os.path.join(os.environ.get("REF_OUT", r"C:\\xgear_tools\\ref_frames"), name)   # 🔴 商用の画面 = git に入れない場所へ')
open(p, "w", encoding="utf-8").write(s)
print("ok ref_sheets.py")
print("ok p0")
