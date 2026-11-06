# -*- coding: utf-8 -*-
"""C-2N 批評役の資料の組を作る（新しい設計案 / 盤面 A = 陰性対照 で同じ形）。
   py -3 -X utf8 c2n_crit_prep.py <組の名前> <設計の出力フォルダ> <批評役の数> [--extra-numbers <文字のファイル>]
   作る物: 無作為のフォルダに 図・絵コンテ・走行の框 3 枚 + ブリーフ（基準・数の表・見えの表・参照）。設計役の説明は入れない。"""
import io
import json
import os
import secrets
import shutil
import sys

S = os.path.dirname(os.path.abspath(__file__))
REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
tag, outd, n = sys.argv[1], sys.argv[2], int(sys.argv[3])
extra = io.open(sys.argv[sys.argv.index("--extra-numbers") + 1], encoding="utf-8").read() if "--extra-numbers" in sys.argv else ""

REFS = [
    ("R1", os.path.join(REPO, "concept", "ref", "CORE_CONQUEST", "map_concept_v3.png"), "参照 v3（斜め・空・遠景・質感・構造物）"),
    ("R2", os.path.join(REPO, "concept", "ref", "CORE_CONQUEST", "map_concept_top_v1.png"), "参照 上空図（真上・円形・放射・環状・縁）"),
    ("R3", os.path.join(S, "video", "look_target_t0.0s.png"), "参照動画の框 t=0.0s（走行の視点。上に重なる HUD・文字・計器は盤面ではない）"),
    ("R4", os.path.join(S, "video", "look_target_t2.5s.png"), "参照動画の框 t=2.5s（同上）"),
    ("R5", os.path.join(S, "video", "look_target_t4.5s.png"), "参照動画の框 t=4.5s（同上）"),
]
man = json.load(io.open(os.path.join(outd, "glb", "manifest.json"), encoding="utf-8"))


def _orient(m):
    """🔴 C-2N の修正: 以前は「西 = 拠点 A」を固定で書いていた（盤面 A 用）。新しい設計案（青 = 南）の組に誤記が入った → 拠点の座標から書く"""
    def side(s):
        x, y = s["x"], s["y"]
        return ("東" if x > 0 else "西") if abs(x) > abs(y) else ("北" if y > 0 else "南")
    bs = {s["team"]: s for s in m["sites"] if s["kind"] == "base"}
    return "%s = 拠点 A（青）・%s = 拠点 B（赤）" % (side(bs["A"]), side(bs["B"]))
CAMS = sys.argv[sys.argv.index("--cams") + 1].split(",") if "--cams" in sys.argv else None
drive = [c for c in man["cams"] if c["kind"] == "drive" and c.get("team", "A") == "A" and (CAMS is None or c["name"] in CAMS)]
drive_r = {c["name"]: c for c in man["cams"] if c["kind"] == "drive" and c.get("team") == "B"}
FR = [("M1", os.path.join(outd, "map_neutral.png"), "真上の図（設計の図。線 = 拠点 A からコアの制圧エリアの縁までの経路・点 = 場所・扇 = 走行の框の位置と向き。1 目盛り 100m）"),
      ("M2", os.path.join(outd, "render", "top_bloom.png"), "真上から描いた仮の形（北が上・%s）" % _orient(man)),
      ("M3", os.path.join(outd, "render", "v3_labels.png"), "絵コンテ = 参照 v3 と同じ構図（南の上空から北を見下ろす）で描いた仮の形。白い札は場所の名前")]
for k, c in enumerate(drive):
    FR.append(("D%d" % (k + 1), os.path.join(outd, "render", c["name"] + "_bloom.png"),
               "走行中の画面（製品のカメラ = 機体の 3m 後ろ・床 + 1.45m・俯角 −8°・水平画角 88°）: %s" % (c.get("label") or c["name"])))
    if c["name"] + "R" in drive_r:
        FR.append(("D%dR" % (k + 1), os.path.join(outd, "render", c["name"] + "R_bloom.png"),
                   "D%d と対応する相手の陣営の位置（陣営の写しの位置と向き）の走行中の画面" % (k + 1)))
numbers = io.open(os.path.join(outd, "numbers_neutral.txt"), encoding="utf-8").read()
masks = json.load(io.open(os.path.join(outd, "view_masks.json"), encoding="utf-8"))
ana = json.load(io.open(os.path.join(outd, "view_analytic.json"), encoding="utf-8"))
vlines = []
for k, c in enumerate(drive):
    st = masks.get(c["name"], {})
    a = ana.get(c["name"]) or {}

    def f(g):
        x = st.get(g)
        if not x or not x.get("bbox"):
            return "写らない"
        return "画面の %.1f%%（上から %d〜%d%% の高さ）" % (100 * x["frac"], x["bbox"][2], x["bbox"][3])
    gl = st.get("glow", {})

    def fg(g):
        v = gl.get(g)
        if not v or "L" not in v:
            return "写らない"
        return "明るさ L* %.0f・彩度 %.0f・白飛び %.0f%%・まわりとの明るさの差 %+.0f" % (v["L"], v["C"], 100 * v["blown"], v["dL"] or 0)
    vlines.append("  D%d: コア %s ｜ 遠景（山並み・雲海・縁の岩・滝）%s ｜ 空 %s" % (k + 1, f("core"), f("far"), f("sky")))
    if a:
        vlines.append("      コアまで %.0fm・コアの頂の仰角 %.1f°・その方向で遮る物の頂の仰角 %.1f° ・画面の上端 %.1f°" % (
            a["dist"], a["el_core_top"], a["el_block"], a["screen_top_el"]))
    vlines.append("      発光の読め方: コア %s / チーム色 %s / 結晶 %s" % (fg("core"), fg("team"), fg("crystal")))

fair_p = os.path.join(outd, "view_fair.json")
if os.path.exists(fair_p):
    fair = json.load(io.open(fair_p, encoding="utf-8"))
    for k, c in enumerate(drive):
        ps = (fair.get("pairs") or {}).get(c["name"])
        if ps:
            vlines.append("  D%d と D%dR（相手の陣営の対応する位置）: 平均の明るさ L*（空とチームの色を除く）%.1f / %.1f（差 %+.1f%%）・D%dR を左右反転して重ねた差 %.1f" % (
                k + 1, k + 1, ps["LA"], ps["LB"], ps["diff_pct"], k + 1, ps["flip_mad"]))
L_extra_sides = []
rep = io.open(os.path.join(REPO, "REPORT_C2N.txt"), encoding="utf-8").read()
crit = rep[rep.index("  ① 参照の再現"):rep.index("■ 2. 順位の付け方")].rstrip()
reg_p = os.path.join(S, "crit_sessions.json")
reg = json.load(io.open(reg_p, encoding="utf-8")) if os.path.exists(reg_p) else {}
base = os.path.join(S, "crit")
os.makedirs(base, exist_ok=True)
for i in range(n):
    fol = secrets.token_hex(4)
    d = os.path.join(base, fol)
    os.makedirs(d)
    paths = []
    for fid, src, cap in FR:
        dst = os.path.join(d, fid + ".png")
        shutil.copyfile(src, dst)
        paths.append((fid, dst, cap))
    L = ["あなたは、ゲームの盤面の「設計案」を品質基準で採点する批評役。作った側の説明は渡さない。資料に見えるもの・書かれた数だけを根拠にする。",
         "🔴 図と絵コンテは仮の形（ブロックアウト）で描いてある。形・配置・見えの構図を採点し、材・質感・細部の作り込みは採点しない。",
         "🔴 下に挙げたファイル以外は読まないこと（ほかのファイルやフォルダを開かない・検索しない・コマンドを走らせない）。",
         "",
         "■ 盤面の事実: 5 対 5・10 分のチーム戦。中央のコアを制圧して点を取る。%s 機体は浮いて走る戦艦のような機体（止まると曲がれない）。" % (man.get("facts") or "拠点 A（青）と拠点 B（赤）から出撃する。"),
         "",
         "■ 設計案の資料（Read ツールで画像を開く）"]
    for fid, p, cap in paths:
        L.append("  %s %s : %s" % (fid, p, cap))
    L += ["", "■ 参照（目標の構造。画素や意匠を写す対象ではない。構造・空気・見えの構図の目標として見る）"]
    for fid, p, cap in REFS:
        L.append("  %s %s : %s" % (fid, p, cap))
    L += ["", "■ 設計案の数（道具で測った値。D = 復帰の時間 = リスポーン 8s + 出撃点からコアの制圧エリアの縁までの到達時間。帯 = 21.4〜34.4s が目安）",
          numbers.strip()]
    if extra:
        L += [extra.strip()]
    L += ["", "■ 走行中の画面の見え（D1〜D3 を描いた絵の型抜きで測った値）"] + vlines
    L += ["", "■ 品質基準（この項目で採点する）", crit, "",
          "■ 出すもの（次の JSON だけを ```json と ``` で囲んで出す）",
          '{"scores": {"1a": 整数0〜10, "1b": 整数, "1c": 整数, "1d": 整数, "1e": 整数, "1f": 整数, "1g": 整数, "2a": 整数, "2b": 整数, "2c": 整数, "2d": 整数, "2e": 整数,',
          '            "3a": 整数, "3b": 整数, "3c": 整数, "3d": 整数, "4a": 整数, "4b": 整数, "4c": 整数},',
          ' "findings": [{"id": "f1", "criterion": "2a", "frames": ["D1"], "impact": 整数1〜5, "evidence": "その資料のどこに何が見えるか・どの数か（1 文）", "what": "基準の何を満たしていないか（1 文）"}],',
          ' "opened": ["開いたファイルの完全なパスを全部（開いた順）"]}',
          " 採点の目安: 10 = 完全に満たす / 5 = 部分的 / 0 = まったく満たさない。impact = 直ったときにその項目の点がどれだけ上がるか（1〜5）。",
          " 資料で判断できない項目は 5 を付け、発見事項に「判断できない」と書く。発見事項は最大 10 件。直し方は書かない。"]
    bp = os.path.join(base, "%s_%s_brief.txt" % (tag, fol))
    io.open(bp, "w", encoding="utf-8").write("\n".join(L))
    reg["%s_%d" % (tag, i + 1)] = {"folder": fol, "brief": bp, "src": os.path.abspath(outd), "files": [p for _, p, _ in paths]}
    print("%s_%d → %s" % (tag, i + 1, bp))
io.open(reg_p, "w", encoding="utf-8").write(json.dumps(reg, ensure_ascii=False, indent=1))
