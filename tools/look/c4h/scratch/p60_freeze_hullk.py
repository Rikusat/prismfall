# -*- coding: utf-8 -*-
"""C-4H 段 5: 凍結の道具（xgear_cc_freeze.py）と可動橋の撮影の道具（capture_bridge.py）に段 5 の切り替えを足す。
  CMD_A（= 建てた既定）: xgear.CCBridgeLook 7 → 15（葉の道の面 = 床の材）+ xgear.CCAssaultHullK -1（既定の倍率）
  --capture --hullk 1 = 縮める前の ASSAULT で撮る（組み込み前へ戻した見え = 登録済みの基準と一致するかを確かめるとき --kitasset 29323511 と一緒に。
     凍結の框のうち p_core_in・p_isle_in・p_core_front・p_edge_out は自機の後ろから撮る = 自機の大きさが写る）"""
import io

R = r"C:\Users\佐藤　陸\prismfall\prismfall\tools"


def patch(p, pairs):
    s = io.open(p, encoding="utf-8").read()
    for old, new in pairs:
        assert s.count(old) == 1, "%s: %s" % (p, old[:80])
        s = s.replace(old, new)
    io.open(p, "w", encoding="utf-8", newline="\n").write(s)
    print("ok", p)


patch(R + r"\xgear_cc_freeze.py", [
    ("""         # 🔴 C-4H 段 4: 可動橋の腕と索（既定 3）
         "|xgear.CCBridgeLook 7")""",
     """         # 🔴 C-4H 段 4: 可動橋の腕と索（既定 3）→ 段 5: 葉の道の面 = 床の材（既定 15）+ ASSAULT の船体の倍率（既定 = 表の値）
         "|xgear.CCBridgeLook 15|xgear.CCAssaultHullK -1")"""),
    ("""def capture_cmd(kitasset=None):
    # 🔴 C-4H: --kitasset <マスク> = 資産のマスクを渡して撮る（組み込み前に戻した状態 = 8351991 が、登録済みの基準と一致する事を確かめる口）。既定 = -1 = 建てた既定
    cmd_a = CMD_A if kitasset is None else CMD_A.replace("xgear.CCKitAsset -1", "xgear.CCKitAsset %d" % kitasset)
    assert kitasset is None or cmd_a != CMD_A""",
     """def capture_cmd(kitasset=None, hullk=None):
    # 🔴 C-4H: --kitasset <マスク> = 資産のマスクを渡して撮る（組み込み前に戻した状態 = 8351991 が、登録済みの基準と一致する事を確かめる口）。既定 = -1 = 建てた既定
    cmd_a = CMD_A if kitasset is None else CMD_A.replace("xgear.CCKitAsset -1", "xgear.CCKitAsset %d" % kitasset)
    assert kitasset is None or cmd_a != CMD_A
    # 🔴 C-4H 段 5: --hullk <倍率> = ASSAULT の船体の倍率を渡して撮る（1 = 縮める前 = 自機の後ろから撮る框 p_* を前の基準と比べるとき）
    if hullk is not None:
        c2 = cmd_a.replace("xgear.CCAssaultHullK -1", "xgear.CCAssaultHullK %g" % hullk)
        assert c2 != cmd_a
        cmd_a = c2"""),
    ("""    ap.add_argument("--kitasset", type=int, default=None, help="--capture: xgear.CCKitAsset のマスクを渡して撮る（既定 = -1 = 建てた既定。8351991 = C-4H の資産の組み込み前）")""",
     """    ap.add_argument("--kitasset", type=int, default=None, help="--capture: xgear.CCKitAsset のマスクを渡して撮る（既定 = -1 = 建てた既定。8351991 = C-4H の資産の組み込み前）")
    ap.add_argument("--hullk", type=float, default=None, help="--capture: xgear.CCAssaultHullK（C-4H 段 5・1 = 縮める前の ASSAULT）")"""),
    ("""        rc = subprocess.call(capture_cmd(a.kitasset), cwd=REPO, env=env)""",
     """        rc = subprocess.call(capture_cmd(a.kitasset, a.hullk), cwd=REPO, env=env)"""),
])
patch(R + r"\look\c4h\audit\capture_bridge.py", [
    ("""    assert cmd_a != FZ.CMD_A and "xgear.CCKitAsset -1" in cmd_a and "xgear.CCBridgeLook 7" in cmd_a
    before = "xgear.CCBridgeLook 0" if polish else "xgear.CCKitAsset %d" % PRE""",
     """    assert cmd_a != FZ.CMD_A and "xgear.CCKitAsset -1" in cmd_a and "xgear.CCBridgeLook 15" in cmd_a
    # 🔴 C-4H 段 5: --floor = 葉の道の面の床の材の前後（前 = xgear.CCBridgeLook 7 = 段 4 の既定）
    before = ("xgear.CCBridgeLook 7" if polish == "floor" else "xgear.CCBridgeLook 0") if polish else "xgear.CCKitAsset %d" % PRE"""),
    ("""    c, names = cmd(sec, polish="--polish" in sys.argv)""",
     """    c, names = cmd(sec, polish=("floor" if "--floor" in sys.argv else ("--polish" in sys.argv)))"""),
])
print("done")
