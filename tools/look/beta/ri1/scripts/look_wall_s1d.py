# 壁の下見: 今の形（細い筋）と新しい形を、同じ画に描く
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/vfx")
from x2_look import Look, BLUE, RED
from PIL import Image
BG = "C:/xgear_tools/ri1s1c/shot_F3/off_s_1_start.jpg"
which = sys.argv[1] if len(sys.argv) > 1 else "a"
out = sys.argv[2] if len(sys.argv) > 2 else "C:/xgear_tools/ri1s1d/lk_w.jpg"


def wall(L, new, pos, yaw, team, mask=31, P=None, tm=12.3):
    import math
    for i in range(5):
        if not (mask >> i) & 1:
            continue
        a = math.radians(yaw); o = (i - 2) * 280.0
        p = (pos[0] - math.sin(a) * o, pos[1] + math.cos(a) * o, pos[2])
        q = dict(Phase=2.0, Grow=1.0, Flash=0.0)
        if new:
            q["EdgeL"] = 0.35 if i == 0 else (0.0 if (mask >> (i - 1)) & 1 else 1.0)
            q["EdgeR"] = 0.35 if i == 4 else (0.0 if (mask >> (i + 1)) & 1 else 1.0)
        q.update(P or {})
        L.draw(("WallN_%d" if new else "Wall_%d") % i, "CrystalWall3" if new else "CrystalWall2", pos=p, yaw=yaw, team=team, P=q, tm=tm)


if which == "a":
    L = Look(1280, 720, bg=BG, name="wall", ss=2)
    L.frame("今の形（細い筋）・12 m・置いた側から"); wall(L, False, (500, 0, 0), 0, BLUE)
    L.frame("新しい形・12 m・置いた側から"); wall(L, True, (500, 0, 0), 0, BLUE)
    print(L.render(out, sheet_cols=1))
if which == "b":
    L = Look(1280, 720, bg=BG, name="wall", ss=2)
    L.frame("新しい形・赤・16 m・相手の側から斜め 35 度"); wall(L, True, (900, 100, 0), 180 + 35, RED)
    L.frame("新しい形・青・左から 2 番目の節が割れた・9 m"); wall(L, True, (200, 0, 0), 0, BLUE, mask=31 & ~2)
    print(L.render(out, sheet_cols=1))

BG2 = "C:/xgear_tools/ri1s1b/shot_core0/hk150_s_1_start.png"
if which == "c":   # 灰色の床: 青 14 m・赤 14 m（斜め）・青の節が割れた 10 m・今の形
    L = Look(960, 540, bg=BG2, name="wall", ss=2)
    L.frame("新しい形・青・14 m"); wall(L, True, (680, 0, 0), 0, BLUE)
    L.frame("新しい形・赤・14 m・相手の側から斜め"); wall(L, True, (680, 60, 0), 180 + 28, RED)
    L.frame("新しい形・青・節が 1 つ割れた・10 m"); wall(L, True, (300, 0, 0), 0, BLUE, mask=31 & ~8)
    L.frame("今の形（細い筋）・青・14 m"); wall(L, False, (680, 0, 0), 0, BLUE)
    print(L.render(out, sheet_cols=2))
if which == "p":   # 進む間・固まる瞬間・近く・遠く
    L = Look(960, 540, bg=BG2, name="wall", ss=2)
    L.frame("進む間（Phase 0）・12 m・相手から"); wall(L, True, (500, 0, 0), 180, RED, P=dict(Phase=0.0))
    L.frame("固まった瞬間（Flash 1）・14 m"); wall(L, True, (680, 0, 0), 0, BLUE, P=dict(Flash=0.7))
    L.frame("すぐ前（カメラから 9 m = 機体の 2 m 前）・青"); wall(L, True, (180, 200, 0), 0, BLUE)
    L.frame("遠く・35 m・赤と青"); wall(L, True, (2800, -900, 0), 180, RED); wall(L, True, (2800, 900, 0), 0, BLUE)
    print(L.render(out, sheet_cols=2))
