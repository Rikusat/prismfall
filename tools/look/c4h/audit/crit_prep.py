# -*- coding: utf-8 -*-
"""C-4H 段 4: 可動橋の見えの監査の資料を作る（Ric 2026-11-17 = L-B 段 0 の作法 = tools/look/lb0/crit_prep.py の写し）。

  枚 = 1 本のラン（框のリグ = xgear.CCRig 8・置いたカメラ・HUD なし・1600 × 900）で、框ごとに 6 つの状態を撮る:
    A  = 組み込み後・立った姿 / B1 = 組み込み前（CFG で戻した仮の形）・立った姿
    B2 = 組み込み後・倒れた姿 / B3 = 組み込み前・倒れた姿
    B4 = 組み込み後・倒れる途中（xgear.CCBridgeAngle）/ B5 = 組み込み前・倒れる途中
  組（どれも同じビルド・同じラン）:
    P = 組み込み後・南東の橋の框（採点の対象）
    Q = 組み込み後・北東の橋の框（y の鏡映の対 = 陰性対照）
    R = 組み込み前・南東の橋の框（陽性対照 = 「前」の点）
  批評役 4 体（記憶なし・1 体が 2 組・割り当ては明示で順を逆に）: C1 = (P, Q)・C2 = (Q, P)・C3 = (P, R)・C4 = (R, P)。組の名前は無作為の札。
  出力 = <out>/criteria.md（= tools/look/c4h/audit/criteria.md の写し・批評役を起こす前に書いた物）・<out>/set_<札>/NN_<框>.jpg・<out>/brief_C<n>.txt
         ・<out>/../crit_assign.json（CC だけが読む = 批評役が読めない場所）

  py -3 -X utf8 crit_prep.py <撮った枚の dir> <出力 dir（scratch の crit）> [--round <名前>]
"""
import glob
import io
import json
import os
import random
import shutil
import sys

from PIL import Image

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(HERE))))
REF = os.path.join(REPO, "concept", "ref", "look_target", "look_target_aaa_ref.png")
CRITERIA = os.path.join(HERE, "criteria.md")

# 状態 → 枚の札（後 = 組み込み後 / 前 = 組み込み前）
SFX = {("後", "up"): "A", ("前", "up"): "B1", ("後", "down"): "B2", ("前", "down"): "B3", ("後", "mid"): "B4", ("前", "mid"): "B5"}
STATE_JA = {"up": "立った姿", "down": "倒れた姿", "mid": "倒れる途中"}
# 監査の框 = (名前, 南東の框, 北東の框, 状態, 説明)。🔴 位置は frames.txt（撮るランの CCFrameExtra）と一致させる
FRAMES = [
    ("01_side_up", "a_up", "a_upR", "up", "遠く: 外環の側の上空から仰いで、立った葉と軸の塔"),
    ("02_side_mid", "a_up", "a_upR", "mid", "遠く: 外環の側の上空から仰いで、倒れる途中の葉と軸の塔"),
    ("03_side_down", "a_side", "a_sideR", "down", "遠く: 外環の側の上空から橋の全体"),
    ("04_high_down", "xbrE", "xbrER", "down", "遠く: 外の上空 120m から橋と中央の結晶"),
    ("05_root_up", "p_br_root", "p_br_rootR", "up", "近く（機体の目の高さ）: 台の上・軸の塔のあいだから中央を見る"),
    ("06_root_mid", "p_br_root", "p_br_rootR", "mid", "近く（機体の目の高さ）: 台の上・軸の塔のあいだから中央を見る"),
    ("07_root_down", "p_br_root", "p_br_rootR", "down", "近く（機体の目の高さ）: 台の上・軸の塔のあいだから中央を見る"),
    ("08_leaf_down", "a_leaf", "a_leafR", "down", "近く（機体の目の高さ）: 倒れた葉の道の上"),      # 🔴 r2 から置いたカメラ（r1 = p_br_leaf は葉が写らなかった）
    ("09_head_down", "a_head", "a_headR", "down", "近く: 葉の先の部の上（床板 + 6m）から採取台と落とし口を見下ろす"),   # 🔴 r2 から置いたカメラ（r1 = p_br_head）
    ("10_under_down", "a_under", "a_underR", "down", "近く: 結晶の内部の床から落とし口の下面を見上げる"),
    ("11_top_up", "a_top", "a_topR", "up", "近く: 塔の頂の天秤の腕と釣り合い重り"),
    ("12_top_mid", "a_top", "a_topR", "mid", "近く: 塔の頂の天秤の腕と釣り合い重り"),
]

BRIEF = """あなたは 3D ゲームの背景美術と描画の品質を審査する批評役です。前提知識は不要で、渡された画像と基準だけで判断してください。

## 読んでよいファイル（これだけ。ほかのファイル・フォルダは開かない）
- 基準: {crit}
- 参照（到達してほしい作り込みの水準。橋は写っていない）: {ref}
- 組 {a}（{n} 枚）: {da}
- 組 {b}（{n} 枚）: {db}
  どちらの組も同じゲームの同じ盤面（円形の闘技盤）の「可動橋」（外の台から中央の結晶へ倒れて道になる跳ね橋）を撮った物です。2 つの組の関係は知らせません（同じかもしれないし、違うかもしれません）。
  框（構図）の名前・撮った場所・橋の姿は両方の組で共通です:
{caps}

## 手順
1. 基準のファイルを読む。参照画像を見る。
2. 🔴 先に組 {a} を全部見て、組 {a} を採点し、発見事項を書く。その後で組 {b} を全部見て、組 {b} を採点し、発見事項を書く（組 {a} の点を後から直さない）。
3. 各組について、基準 8 個（P M J O U W V K）それぞれに 0〜10 の整数を付ける。画像に見えた事実だけを根拠にする（推測しない・見えない物は書かない）。
4. 各組について発見事項を最大 10 件（影響の大きい順）。
5. 結果を次の JSON で {out} に書き出す（UTF-8）。同じ JSON を最後の返答にも貼る。

```json
{{
  "critic": "{cid}",
  "opened_files": ["開いたファイルの一覧"],
  "sets": {{
    "{a}": {{"scores": {{"P": 0, "M": 0, "J": 0, "O": 0, "U": 0, "W": 0, "V": 0, "K": 0}},
            "findings": [{{"criterion": "J", "frames": ["06_root_mid"], "seen": "…", "ref": "…", "impact": 5}}],
            "overall": "この組を一言で（2 文以内）"}},
    "{b}": {{"scores": {{}}, "findings": [], "overall": ""}}
  }},
  "relation_guess": "2 つの組の関係について気づいたこと（任意・1 文）"
}}
```

注意: 甘く付けない。参照と並べたとき専門家がどう言うかで付ける。色相・配色・暗さの絶対値・盤面の配置・HUD・機体・空と遠景の山は採点しない（基準のファイルの「採点しない物」）。
"""


def main():
    src, out = sys.argv[1], sys.argv[2]
    rnd = sys.argv[sys.argv.index("--round") + 1] if "--round" in sys.argv else "r0"
    rng = random.Random(hash(rnd) & 0xFFFF)
    if os.path.isdir(out):
        shutil.rmtree(out)
    os.makedirs(out)
    shutil.copy2(CRITERIA, os.path.join(out, "criteria.md"))
    Image.open(REF).convert("RGB").save(os.path.join(out, "reference_level.png"))
    tags = []
    while len(tags) < 8:
        t = "%04x" % rng.randrange(0x1000, 0xFFFF)
        if t not in tags:
            tags.append(t)
    kinds = {"P": (1, "後"), "Q": (2, "後"), "R": (1, "前")}   # (框の列 = 1 南東 / 2 北東, 状態)
    assign = {"C1": ("P", "Q"), "C2": ("Q", "P"), "C3": ("P", "R"), "C4": ("R", "P")}
    amap, ti = {}, 0
    for cid, (ka, kb) in assign.items():
        dirs = []
        for k in (ka, kb):
            tag = tags[ti]
            ti += 1
            d = os.path.join(out, "set_" + tag)
            os.makedirs(d)
            col, when = kinds[k]
            for f in FRAMES:
                nm, fr, st = f[0], f[col], f[3]
                hits = glob.glob(os.path.join(src, "frame_*_%s_%s.png" % (fr, SFX[(when, st)])))
                if len(hits) != 1:
                    raise SystemExit("枚が無い / 重複: %s %s（%d 枚）" % (fr, SFX[(when, st)], len(hits)))
                Image.open(hits[0]).convert("RGB").save(os.path.join(d, nm + ".jpg"), quality=93)
            dirs.append((tag, d, k))
        caps = "\n".join("  - %s = %s（%s）" % (f[0], f[4], STATE_JA[f[3]]) for f in FRAMES)
        res = os.path.join(out, "result_%s.json" % cid)
        io.open(os.path.join(out, "brief_%s.txt" % cid), "w", encoding="utf-8").write(BRIEF.format(
            crit=os.path.join(out, "criteria.md"), ref=os.path.join(out, "reference_level.png"), a=dirs[0][0], b=dirs[1][0],
            n=len(FRAMES), da=dirs[0][1], db=dirs[1][1], caps=caps, out=res, cid=cid))
        amap[cid] = {"first": {"tag": dirs[0][0], "kind": dirs[0][2]}, "second": {"tag": dirs[1][0], "kind": dirs[1][2]}, "out": res}
    ap = os.path.join(os.path.dirname(os.path.abspath(out)), "crit_assign_%s.json" % rnd)   # 🔴 crit の外（批評役が読めない場所）
    json.dump(amap, io.open(ap, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("組と札 →", ap)
    print(json.dumps(amap, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
