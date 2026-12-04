# -*- coding: utf-8 -*-
"""P1 VFX: 批評の材料（目隠し）を作る。版ごとの撮影（run_s1.py --set crit --fixed 120）→ 場面ごとのコマの並び → 批評役ごとの置き場へ、組の名前（P・Q・R・S）だけで写す。
   答えの鍵はリポジトリの外（--key）へ書く。批評役の置き場には CRITERIA.md と画だけ（版の名前・組の意味・線は入れない）。

   py -3 -X utf8 tools/look/beta/vfx_s1/crit_prep.py --round r1 --src new=C:/…/r1_new,old=…,neg=…,over=… \
       --assign "c1=new,old,neg,over;c2=old,over,new,neg;c3=neg,new,over,old" [--pages default] [--extra c3=T:C:/…/ref_sheet.jpg]
   出力: C:/xgear_tools/vfx_s1/crit/<round>/<批評役>/<組>/p1.jpg…・CRITERIA.md / 鍵 = C:/xgear_tools/vfx_s1_keys/<round>_key.json"""
import argparse
import glob
import json
import os
import re
import shutil
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
# 頁 = (場面, 説明)。説明は版に依らない文（何が起きている場面か）だけ
PAGES = {
    "s1": [[("zm", "場面 1: 自分の機体（手前）が重い 1 発を撃つ。発射の光と弾"), ("zx", "場面 2: 撃ち合い。味方（青）と相手（赤）が 5 種の武器を同時に撃つ")],
           [("zh", "場面 3: 自分が重い 1 発を相手の機体（赤）に当てる"), ("zp", "場面 4: 自分が速い連射を相手の機体（赤）に当てる")],
           [("zf", "場面 5: 重い 1 発が石の床に当たる"), ("zw", "場面 6: 重い 1 発が守りの壁（結晶の壁）に当たる")],
           [("zk", "場面 7: 相手の機体（赤）を倒した瞬間から 1 秒")],
           [("zb", "場面 8: 守りの壁の一部が割れる"), ("zu", "場面 9: 自分の機体（手前）が相手の重い 1 発を受ける")],
           [("nh", "場面 10: 夜。自分が重い 1 発を相手の機体に当てる"), ("nk", "場面 11: 夜。相手の機体を倒した瞬間から 1 秒")],
           [("mk", "場面 12: 朝。相手の機体を倒した瞬間から 1 秒"), ("mp", "場面 13: 朝。自分が速い連射を相手の機体に当てる")]],
}
PAGES["s1b"] = [[("zm", "場面 1: 自分の機体（手前）が重い 1 発を撃つ。発射の光と弾"), ("zx", "場面 2: 撃ち合い。味方（青）と相手（赤）が 5 種の武器を同時に撃つ（画面の全体）")],
                [("zh", "場面 3: 自分が重い 1 発を相手の機体（赤）に当てる"), ("zp", "場面 4: 自分が速い連射を相手の機体（赤）に当てる")],
                [("ch", "場面 5: 近く（7 m）。自分が重い 1 発を相手の機体（赤）に当てる"), ("cu", "場面 6: 近く（7 m）。自分の機体（手前）が相手の重い 1 発を受ける")],
                [("zf", "場面 7: 重い 1 発が石の床に当たる"), ("zu", "場面 8: 自分の機体（手前）が相手の重い 1 発を受ける")],
                [("zk", "場面 9: 相手の機体（赤）を倒した瞬間から 1 秒")],
                [("nh", "場面 10: 夜。自分が重い 1 発を相手の機体に当てる"), ("nk", "場面 11: 夜。相手の機体を倒した瞬間から 1 秒")],
                [("mk", "場面 12: 朝。相手の機体を倒した瞬間から 1 秒"), ("mp", "場面 13: 朝。自分が速い連射を相手の機体に当てる")],
                [("zw", "場面 14: 重い 1 発が守りの壁（結晶の壁）に当たる"), ("zb", "場面 15: 守りの壁の一部が割れる")]]
PAGES["s2"] = [[("aq", "場面 1: 相手（赤・アサルト）が突進のスキルを使う"), ("ae", "場面 2: 相手（アサルト）が装甲を割るスキルを使い、自分に連射を当てる")],
               [("af", "場面 3: 相手（アサルト）が奥の手 = 周りへの衝撃を使う"), ("ax", "場面 4: 自分（手前）が同じ奥の手 = 周りへの衝撃を使う")],
               [("dq", "場面 5: 相手（ディフェンダー）が結晶の壁を出す"), ("dx", "場面 6: 自分が結晶の壁を出す")],
               [("de", "場面 7: 自分（ディフェンダー）が結晶の天蓋を出す"), ("df", "場面 8: 相手（ディフェンダー）が奥の手 = 足止めの区画を出す")],
               [("da", "場面 9: 相手（ディフェンダー）が正面にバリアを張る"), ("sq", "場面 10: 自分（サポート）が味方（右の青）へ回復のビームを当てる")],
               [("se", "場面 11: 相手（サポート）が麻痺のビームを自分に当て続ける"), ("sf", "場面 12: 自分（サポート）が奥の手 = 回復の区画を出す")],
               [("sa", "場面 13: 自分（サポート）が速く走れる道を前へ敷く"), ("oq", "場面 14: 自分（オペレーター）が索敵の波を出す")],
               [("oe", "場面 15: 相手（オペレーター）が追尾のドローンを出し、自分に張り付く"), ("oa", "場面 16: 相手（オペレーター）が飛び上がり、降りる")],
               [("of", "場面 17: 相手（オペレーター）が奥の手 = 空からの一撃を自分の辺りへ落とす（前触れ → 着弾）")],
               [("jq", "場面 18: 相手（ジャマー）が分身を出す"), ("je", "場面 19: 相手（ジャマー）が妨害の波を出す")],
               [("jf", "場面 20: 相手（ジャマー）が奥の手 = 分身を何体も出して姿を消す"), ("ja", "場面 21: 相手（ジャマー）が姿を消し、現れる")]]
PAGES["s3"] = [[("ca", "場面 1: 中立のコア（中央の結晶）を自分のチーム（青）が制圧する（進み → 取った瞬間）")],
               [("cb", "場面 2: 中立のコアを相手のチーム（赤）が制圧する")],
               [("cr", "場面 3: 自分のチームのコアを相手が中立に戻し、続けて制圧する")],
               [("sc", "場面 4: 自分のチームの得点が節目（50 点ごと）に届いた"), ("ld", "場面 5: 得点のリードが自分のチームへ入れ替わった")],
               [("ea", "場面 6: 試合の決着。自分のチーム（青）の勝ち"), ("eb", "場面 7: 夕方。試合の決着。相手のチーム（赤）の勝ち")],
               [("su", "場面 8: 副拠点（結晶の樹）を自分のチームが制圧した"), ("rs", "場面 9: 倒された味方（青）が出撃点へ戻ってくる")],
               [("br", "場面 10: 跳ね橋（石の橋）が倒れてきて、倒れ切る")],
               [("mo", "場面 11: 夜。何も起きていない時のコアの周り（場の息づかい）")]]
BAD = ["陰性", "陽性", "対照", "前の版", "今の版", "崩", "予算", "old", "new", "neg", "over"]


# 締め（F2 の比べ）: 夜・コアの広場の中の撃ち合い（持ち主 = 相手 → 味方）
PAGES["fin"] = [[("y0", "場面 1: 夜。相手（赤）がコア（奥の結晶）を取った後の広場（何も起きていない）"), ("yx", "場面 2: 同じ所で撃ち合い。味方（青）と相手（赤）が 5 種の武器を同時に撃つ")],
                [("yk", "場面 3: 同じ所で、相手の機体を倒す")],
                [("yh", "場面 4: 相手の重い 1 発が自分に当たり、自分も撃ち返す"), ("ys", "場面 5: 相手（アサルト）が奥の手を使う")],
                [("w0", "場面 6: 夜。味方（青）がコアを取った後の広場（何も起きていない）"), ("wx", "場面 7: 同じ所で撃ち合い")],
                [("wk", "場面 8: 同じ所で、相手の機体を倒す")]]


def font(px):
    for f in (r"C:\Windows\Fonts\meiryo.ttc", r"C:\Windows\Fonts\YuGothM.ttc", r"C:\Windows\Fonts\msgothic.ttc"):
        if os.path.exists(f):
            return ImageFont.truetype(f, px)
    return ImageFont.load_default()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", required=True)
    ap.add_argument("--src", required=True)
    ap.add_argument("--assign", required=True)
    ap.add_argument("--pages", default="s1")
    ap.add_argument("--extra", default="")
    ap.add_argument("--w", type=int, default=300)
    ap.add_argument("--cols", type=int, default=7)
    ap.add_argument("--crops", default="v1")
    ap.add_argument("--every", type=int, default=1)
    ap.add_argument("--root", default="C:/xgear_tools/vfx_s1/crit")
    ap.add_argument("--key", default="C:/xgear_tools/vfx_s1_keys")
    ap.add_argument("--criteria", default=os.path.join(HERE, "CRITERIA.md"))
    a = ap.parse_args()
    src = dict(kv.split("=", 1) for kv in a.src.split(","))
    fnt = font(17)
    # 版ごとの頁
    pages = {}
    for ver, d in src.items():
        sd = os.path.join(d, "strips_c")
        if os.path.isdir(sd):
            shutil.rmtree(sd)
        look = open(os.path.join(d, "states.txt"), encoding="utf-8").read().split(",")[-1].split(":")[0]
        r = subprocess.run([sys.executable, "-X", "utf8", os.path.join(HERE, "strip.py"), d, sd, "--look", look, "--w", str(a.w), "--cols", str(a.cols), "--crops", a.crops, "--every", str(a.every)], capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode != 0:
            print(r.stdout, r.stderr); return 1
        pages[ver] = []
        for pi, pg in enumerate(PAGES[a.pages]):
            ims = []
            for sc, cap in pg:
                f = os.path.join(sd, sc + ".jpg")
                if not os.path.exists(f):
                    print("🔴 並びが無い", ver, sc); return 1
                im = Image.open(f).convert("RGB")
                bar = Image.new("RGB", (im.width, 30), (24, 24, 28))
                ImageDraw.Draw(bar).text((8, 3), cap + "（左上から右へ・各コマの左上 = 出来事からの ms）", fill=(240, 240, 240), font=fnt)
                ims += [bar, im]
            out = Image.new("RGB", (max(i.width for i in ims), sum(i.height for i in ims)), (10, 10, 12))
            y = 0
            for i in ims:
                out.paste(i, (0, y)); y += i.height
            pages[ver].append(out)
    key = {"round": a.round, "critics": {}, "pages": a.pages}
    rdir = os.path.join(a.root, a.round)
    if os.path.isdir(rdir):
        shutil.rmtree(rdir)
    extra = dict(kv.split("=", 1) for kv in a.extra.split(";") if kv)
    for item in a.assign.split(";"):
        c, vs = item.split("=")
        cd = os.path.join(rdir, c)
        key["critics"][c] = {}
        for lab, ver in zip("PQRS", [v.rstrip("0123456789") if v not in src else v for v in vs.split(",")]):
            od = os.path.join(cd, lab)
            os.makedirs(od, exist_ok=True)
            for pi, im in enumerate(pages[ver]):
                im.save(os.path.join(od, "p%d.jpg" % (pi + 1)), quality=88)
            key["critics"][c][lab] = vs.split(",")["PQRS".index(lab)]
        if c in extra:
            lab, f = extra[c].split(":", 1)
            od = os.path.join(cd, lab)
            os.makedirs(od, exist_ok=True)
            shutil.copy(f, os.path.join(od, "p1.jpg"))
            key["critics"][c][lab] = "ref:" + f
        shutil.copy(a.criteria, os.path.join(cd, "CRITERIA.md"))
    os.makedirs(a.key, exist_ok=True)
    json.dump(key, open(os.path.join(a.key, a.round + "_key.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    # 目隠しの確かめ: 置き場の名前と基準の紙に、版を指す語が無い
    hits = []
    for f in glob.glob(os.path.join(rdir, "**", "*"), recursive=True):
        rel = os.path.relpath(f, rdir).replace("\\", "/")
        for b in BAD:
            if re.search(r"(^|[/_.\-])%s([/_.\-]|$)" % re.escape(b), rel):
                hits.append((rel, b))
        if f.endswith(".md"):
            t = open(f, encoding="utf-8").read()
            for b in BAD[:7]:
                if b in t:
                    hits.append((rel, "本文:" + b))
    n_img = len(glob.glob(os.path.join(rdir, "**", "*.jpg"), recursive=True))
    print("材料: %s ｜ 批評役 %d・画 %d 枚 ｜ 目隠しの確かめ（版を指す語）= %d 件 %s ｜ 鍵 = %s（リポジトリの外）" % (rdir, len(key["critics"]), n_img, len(hits), hits[:4], os.path.join(a.key, a.round + "_key.json")))
    return 0 if not hits else 1


if __name__ == "__main__":
    sys.exit(main())
