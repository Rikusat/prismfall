# -*- coding: utf-8 -*-
"""HUD4i: 基準の道具（tools/xgear_cc_hudfreeze.py）に、合図の歳をそろえる口・ストアだけ登録し直す口を足す。"""
import io

P = "C:/Users/佐藤　陸/prismfall/prismfall/tools/xgear_cc_hudfreeze.py"
s = io.open(P, encoding="utf-8", newline="").read()
crlf = "\r\n" in s
if crlf:
    s = s.replace("\r\n", "\n")


def rep(s, a, b):
    assert s.count(a) == 1, (s.count(a), a[:60])
    return s.replace(a, b)


s = rep(s, "BOB_OVERRIDE = []\n",
        "BOB_OVERRIDE = []\n"
        "# 🔴 HUD4i（Ric 2026-12-18・docs/78 §5z-55・REPORT_hud4i.md §1）: 撮る口 17 が時間を止めた瞬間の「試合開始の合図（印 + 広がる輪）の歳」をそろえる値（秒・xgear.CCShotBannerAge）。\n"
        "#    合図の歳は 1.000 秒 + ランごとのフレームの切れ目のずれ（0〜1 フレーム分）= 輪が 10 ms で 0.83 px 動く（製品の版の昼の 5 場面が 47〜150 画素 ずれた元）。\n"
        "#    値 = 登録済みの基準の枚の輪の半径から逆算し、1 本のランで値を振って基準の枚と比べて決めた（C:/xgear_tools/hud4i/i1_banscan*）。None = そろえない。--banner <秒> で上書き（-1 = そろえない）\n"
        "BANNER_T = {\"day\": 1.0175, \"night\": 1.0107, \"resp\": 1.0175}\n"
        "BANNER_OVERRIDE = []\n"
        "EXTRA = []   # --extra \"<命令>\" = 足す命令（組の前置きの後ろ・例: xgear.CCH4ArcClose 0 = 直しの前の見えで撮る）\n")
s = rep(s, "    bobs = (\", xgear.CCShotBobT %s\" % bob) if bob is not None else \"\"\n    return \"%s%s, xgear.CCShotList %s, xgear.CCShotPair 17\" % (pre, bobs, lst)\n",
        "    bobs = (\", xgear.CCShotBobT %s\" % bob) if bob is not None else \"\"\n"
        "    ban = BANNER_OVERRIDE[0] if BANNER_OVERRIDE else BANNER_T.get(group)\n"
        "    if ban is not None and float(ban) >= 0.0:\n"
        "        bobs += \", xgear.CCShotBannerAge %s\" % ban\n"
        "    if EXTRA:\n"
        "        bobs += \", \" + \", \".join(EXTRA)\n"
        "    return \"%s%s, xgear.CCShotList %s, xgear.CCShotPair 17\" % (pre, bobs, lst)\n")
s = rep(s, "    ap.add_argument(\"--register\", action=\"store_true\")\n",
        "    ap.add_argument(\"--banner\", help=\"撮る口 17 の合図の歳をそろえる値（秒）を上書き（-1 = そろえない）\")\n"
        "    ap.add_argument(\"--extra\", action=\"append\", default=[], help=\"足す命令（例: 'xgear.CCH4ArcClose 0'）\")\n"
        "    ap.add_argument(\"--register\", action=\"store_true\")\n"
        "    ap.add_argument(\"--only\", help=\"--register と一緒に: 組/場面 を 1 つだけ登録し直す（例 day/store）。枚と床だけ替える・覆いは前のまま・ほかの場面は触らない。要る物 = --<組> <枚の置き場> --floor-<組> <床の置き場>\")\n")
s = rep(s, "    if a.bob is not None:\n        BOB_OVERRIDE.append(a.bob)\n",
        "    if a.bob is not None:\n        BOB_OVERRIDE.append(a.bob)\n"
        "    if a.banner is not None:\n        BANNER_OVERRIDE.append(a.banner)\n"
        "    EXTRA.extend(a.extra)\n")
s = rep(s, "    if a.register:\n        floors = {\"day\": a.floor_day, \"night\": a.floor_night, \"resp\": a.floor_resp}\n",
        "    if a.register and a.only:\n"
        "        # 🔴 HUD4i（Ric 2026-12-18: 確認部屋で長押しの輪を見て合格）: 場面 1 つだけを登録し直す。覆い（世界の揺れを除く範囲）は前のまま = 新しく隠す所を作らない\n"
        "        g, n = a.only.split(\"/\")\n"
        "        floors = {\"day\": a.floor_day, \"night\": a.floor_night, \"resp\": a.floor_resp}\n"
        "        meta = json.load(io.open(META, encoding=\"utf-8\"))\n"
        "        key = \"%s/%s\" % (g, n)\n"
        "        if key not in meta[\"scenes\"] or not dirs.get(g) or not floors.get(g):\n"
        "            print(\"🔴 --only %s: 登録済みの場面でない・または --%s / --floor-%s が無い\" % (key, g, g))\n"
        "            return 2\n"
        "        p, q = shot(dirs[g], n), shot(floors[g], n)\n"
        "        if not p or not q:\n"
        "            print(\"🔴 %s の枚が無い（%s / %s）\" % (key, p, q))\n"
        "            return 1\n"
        "        sc = meta[\"scenes\"][key]\n"
        "        M = np.asarray(Image.open(os.path.join(BASE_DIR, sc[\"mask\"])).convert(\"L\")) > 127\n"
        "        old = load(os.path.join(BASE_DIR, sc[\"file\"]))\n"
        "        A = load(p)\n"
        "        d_old = compare(old, A, M)\n"
        "        f = compare(A, load(q), M)\n"
        "        ch = changed(old, A) & ~M\n"
        "        ys, xs = np.nonzero(ch)\n"
        "        box = [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1] if xs.size else []\n"
        "        shutil.copyfile(p, os.path.join(BASE_DIR, sc[\"file\"]))\n"
        "        now = datetime.datetime.now().isoformat(timespec=\"seconds\")\n"
        "        sc[\"floor\"] = f\n"
        "        sc[\"reregistered\"] = {\"at\": now, \"build\": a.note, \"git\": git_head(), \"vs_old\": d_old, \"vs_old_box\": box}\n"
        "        for pth in (META, META_REPO):\n"
        "            io.open(pth, \"w\", encoding=\"utf-8\", newline=\"\\n\").write(json.dumps(meta, ensure_ascii=False, indent=1) + \"\\n\")\n"
        "        print(\"[CC-HUDFREEZE] ✅ 登録し直し %s だけ（覆いは前のまま %.2f %%）｜ 前の基準との差（覆いの外）= 塊の和 %d・最大 %d・変わった画素 %d・箱 %s ｜ 床 = 塊の和 %d・最大 %d\" % (key, sc.get(\"mask_pct\", -1), d_old[\"sum\"], d_old[\"max\"], d_old[\"px\"], box, f[\"sum\"], f[\"max\"]))\n"
        "        return 0\n"
        "    if a.register:\n        floors = {\"day\": a.floor_day, \"night\": a.floor_night, \"resp\": a.floor_resp}\n")
if crlf:
    s = s.replace("\n", "\r\n")
io.open(P, "w", encoding="utf-8", newline="").write(s)
print("ok")
