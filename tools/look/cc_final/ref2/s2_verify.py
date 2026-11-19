# 完成フェーズ 段 1 ④-2 の確かめ（読むだけ）:
#   1. 移した関数の本体 = HEAD の本体（頭の AXGearCCGameMode:: → AXGearCCBoardView:: だけ）
#   2. 移した cvar の行 = HEAD の行（extern にした 3 つの static だけ）
#   3. 順番: 今の BeginPlay / FirstTick / Tick の View-> の呼び出しを View の本体で置き戻す = HEAD の本体（足した行を除いて一致）
#   4. GameMode.cpp の残り = HEAD から外した行と置き換えた行を除いて一致（difflib で差の行を全部出す）
#   5. 新しいファイルに AXGearCCGameMode の語が無い
import difflib, io, os, re, subprocess, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ref1"))
from common import SRC, rd, func_range

REPO = os.path.normpath(os.path.join(SRC, "..", "..", "..", ".."))
head = lambda n: subprocess.check_output(["git", "show", "7e8d389:tools/ue/cpp_src/XGear/" + n], cwd=REPO).decode("utf-8")
H = head("XGearCCGameMode.cpp").split("\n")
G = rd("XGearCCGameMode.cpp").split("\n")
V = rd("XGearCCBoardView.cpp").split("\n")
VH = rd("XGearCCBoardView.h")
bad = 0


def funcs(lines, cls):
    out = {}
    for i, l in enumerate(lines):
        m = re.match(r"^[A-Za-z].*?%s::(\w+)\(" % cls, l)
        if m:
            s, e = func_range(lines, i)
            out.setdefault(m.group(1), []).append(lines[s:e + 1])
    return out


HF, GF, VF = funcs(H, "AXGearCCGameMode"), funcs(G, "AXGearCCGameMode"), funcs(V, "AXGearCCBoardView")
MOVE = ["ShowKitActor", "ApplyLBRender", "CrystalLookEff", "ApplySubTree", "ApplyCamPillars", "ApplyKitAssets",
        "ApplyScenery", "ApplyCCMPC", "ApplyZoneLine", "ApplyCoreLightShape", "ApplyBlockLid", "ApplyCloudFog",
        "ApplyKitMaterials", "ApplyKitLook", "ApplyCoreScale", "ApplyLightSpecs", "ApplyFloorLook", "SpawnSiteLights",
        "RefreshLooks", "CoreColor", "CoreCd", "BaseCd", "LampSpec", "SiteSpec", "CoreSpec"]
n_same = 0
for f in MOVE:
    a = [l.replace("AXGearCCGameMode::", "AXGearCCBoardView::", 1) if k == 0 else l for k, l in enumerate(HF[f][0])]
    b = VF[f][0]
    if a != b:
        bad += 1; print("🔴 本体が違う:", f)
    else:
        n_same += 1
    if f in GF:
        bad += 1; print("🔴 GameMode にも残っている:", f)
print("1. 移した関数 %d / %d が HEAD の本体と一致（GameMode に残った 0 = %s）" % (n_same, len(MOVE), "✅" if not any(f in GF for f in MOVE) else "🔴"))

# 2. cvar
cvH = {m.group(1): l for l in H for m in [re.match(r"^static (?:int32|float|FString|bool) (GXGearCC\w+)\b", l)] if m}
cvV = {m.group(2): (m.group(1), l) for l in V for m in [re.match(r"^(static )?(?:int32|float|FString|bool) (GXGearCC\w+)\b", l)] if m}
n_cv = 0
for n, (st, l) in cvV.items():
    want = cvH[n] if st else cvH[n][len("static "):]
    if l != want:
        bad += 1; print("🔴 cvar の行が違う:", n)
    if any(re.match(r"^static (?:int32|float|FString|bool) %s\b" % n, x) for x in G):
        bad += 1; print("🔴 cvar が GameMode にも在る:", n)
    n_cv += 1
regH = {}
for i, l in enumerate(H):
    m = re.match(r"^static FAutoConsoleVariableRef CVar(XGearCC\w+)\(", l)
    if m:
        j = i
        while not H[j].rstrip().endswith(");"):
            j += 1
        regH[m.group(1)] = H[i:j + 1]
n_reg = 0
for i, l in enumerate(V):
    m = re.match(r"^static FAutoConsoleVariableRef CVar(XGearCC\w+)\(", l)
    if m:
        j = i
        while not V[j].rstrip().endswith(");"):
            j += 1
        if V[i:j + 1] != regH[m.group(1)]:
            bad += 1; print("🔴 cvar の登録の文が違う:", m.group(1))
        n_reg += 1
print("2. 移した cvar %d（登録の文 %d）= HEAD の行と一致（extern = static を外した %d）" % (n_cv, n_reg, sum(1 for st, _ in cvV.values() if not st)))

# 3. 順番: View の呼び出しを本体で置き戻す
def vbody(name):
    b = VF[name][0]
    return b[2:-1]   # 頭・{・} を外す


inl_map = {"\tView->TickViewHide(DeltaSeconds);": "TickViewHide", "\tView->TickViewColors(DeltaSeconds);": "TickViewColors",
           "\tView->TickViewScenery(DeltaSeconds);": "TickViewScenery", "\tView->TickViewMats(DeltaSeconds);": "TickViewMats",
           "\tView->TickViewLook(DeltaSeconds);": "TickViewLook"}
HAND = {"\tLBGenNow = LBGen;", "\tconst int32 LBGen = LBGenNow;", "\tbFirstTickDone = true;"}


def strip_hand(lines):
    return [l for l in lines if l.split("   //")[0] not in HAND]


for fn in ["Tick", "FirstTick", "BeginPlay"]:
    cur = GF[fn][0]
    out = []
    for l in cur:
        key = l.split("   //")[0]
        if key in inl_map:
            out.extend(strip_hand(vbody(inl_map[key])))
        elif key == "\tView->BeginView();":
            out.extend(strip_hand(vbody("BeginView")))
        elif key == "\tView->InitView();":
            out.extend(vbody("InitView"))
        else:
            out.append(l)
    d = [x for x in difflib.unified_diff(HF[fn][0], out, lineterm="", n=0) if not x.startswith(("---", "+++", "@@"))]
    print("3. %s を置き戻した差: %d 行" % (fn, len(d)))
    for x in d:
        print("     " + x[:170])

# 4. GameMode.cpp 全体の差（関数の外の物も含め、外した物・足した物を全部出す）
d = list(difflib.unified_diff(H, G, lineterm="", n=0))
minus = [x for x in d if x.startswith("-") and not x.startswith("---")]
plus = [x for x in d if x.startswith("+") and not x.startswith("+++")]
print("4. GameMode.cpp: 外した行 %d・足した行 %d" % (len(minus), len(plus)))
moved_lines = set()
for f in MOVE:
    moved_lines.update(HF[f][0])
# 外した行のうち、View.cpp に（そのまま or 頭の書き換えで）在る行は「移った」
vset = set(V) | set(l.replace("AXGearCCBoardView::", "AXGearCCGameMode::") for l in V)
not_moved = [x for x in minus if x[1:] not in vset and x[1:].replace("static ", "", 1) not in vset]
print("   外した行で View.cpp に無い物: %d" % len(not_moved))
for x in not_moved:
    print("     " + x[:170])

# 5. 語
for nm, txt in (("XGearCCBoardView.h", VH), ("XGearCCBoardView.cpp", "\n".join(V))):
    n = len(re.findall(r"AXGearCCGameMode|XGearCCGameMode", txt))
    print("5. %s の AXGearCCGameMode / XGearCCGameMode の語: %d %s" % (nm, n, "✅" if n == 0 else "🔴"))
    bad += n
print("🔴 不一致 %d" % bad if bad else "✅ 不一致 0")
