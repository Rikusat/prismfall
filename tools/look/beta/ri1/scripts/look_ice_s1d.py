import sys
sys.path.insert(0, r"C:/Users/佐藤　陸/prismfall/prismfall/tools/vfx")
sys.stdout.reconfigure(encoding="utf-8")
from x2_look import *
BG = "C:/xgear_tools/ri1s1c/shot_F3/off_s_1_start.jpg"
which = sys.argv[1] if len(sys.argv) > 1 else "a"
out = sys.argv[2] if len(sys.argv) > 2 else "C:/xgear_tools/ri1s1d/lk_sh.jpg"
L = Look(1280, 720, bg=BG, name="sherbet")
def field(t, e=-1, c=RED, pos=(1300, 0, 4), yaw=0, mat="IceSherbet", spikes=True, grains=True, tm=12.34):
    if grains and mat == "IceSherbet":
        L.draw("IceGrains", "IceGrain", pos=pos, yaw=yaw, P=dict(P0=t, P1=e, P2=1, P3=0), vp=dict(Col=c + (1.0,)), tm=tm)
    L.draw("IceDisc2" if mat == "IceSherbet" else "IceDisc", mat, pos=pos, yaw=yaw, scale=14.0, P=dict(P0=t, P1=e, P2=1, P3=0.37, Rm=14.0), vp=dict(Rim=c + (1.0,)), tm=tm)
    if spikes:
        L.draw("IceSpikes3", "IceSpike3", pos=pos, yaw=yaw, P=dict(P0=t, P1=e, P2=1, P3=math.radians(yaw)), vp=dict(Col=c + (1.0,)), tm=tm)
if which == "a":
    L.frame("絵だけ"); field(5.0, grains=False)
    L.frame("絵 + かけらの網"); field(5.0)
    print(L.render(out, sheet_cols=1))
if which == "b":   # 自チームが青・場の中から
    L.frame("青・前 13 m"); field(5.0, c=BLUE)
    L.frame("青・自分の足元"); field(5.0, c=BLUE, pos=(0, 0, 4), yaw=40)
    print(L.render(out, sheet_cols=1))
if which == "t":
    for t, e in ((0.35, -1), (0.5, -1), (0.8, -1), (1.1, -1), (1.3, -1), (1.6, -1), (8, 0.15), (8, 0.35), (8, 0.55)):
        L.frame("%.2f 秒%s" % (t, "" if e < 0 else "・終わり + %.2f" % e)); field(t, e)
    print(L.render(out, sheet_cols=3, scale=0.5))
if which == "z":   # 拡大（実際の大きさ 1920 の一部）: 赤・青
    L = Look(1920, 1080, bg=BG, name="sherbetz", ss=2)
    field(5.0, c=RED, pos=(1300, 0, 4))
    L.frame(""); L.frames[-1] = []; 
    L.labels = ["", ""]
    field(5.0, c=BLUE, pos=(0, 0, 4), yaw=40)
    ims = L.render("", save=False, label=False)
    w, h = 1250, 560
    s = Image.new("RGB", (w, h * 2 + 4))
    s.paste(ims[0].crop((60, 450, 60 + w, 450 + h)), (0, 0)); s.paste(ims[1].crop((0, 420, w, 420 + h)), (0, h + 4)); s.save(out, quality=90)
