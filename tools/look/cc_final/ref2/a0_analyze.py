# 完成フェーズ 段 1 ④-2: 移す関数・メンバ・cvar の使われ方を数える（読むだけ・書かない）
import os, re, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ref1"))
from common import rd, func_range, strip_code

MOVE = ["ShowKitActor", "ApplyLBRender", "CrystalLookEff", "ApplySubTree", "ApplyCamPillars", "ApplyKitAssets",
        "ApplyScenery", "ApplyCCMPC", "ApplyZoneLine", "ApplyCoreLightShape", "ApplyBlockLid", "ApplyCloudFog",
        "ApplyKitMaterials", "ApplyKitLook", "ApplyCoreScale", "ApplyLightSpecs", "ApplyFloorLook", "SpawnSiteLights",
        "RefreshLooks", "CoreColor", "CoreCd", "BaseCd", "LampSpec", "SiteSpec", "CoreSpec"]

# 🔴 移す前の形（HEAD）を読む = 移した後の作業ツリーでは区間の目印が無くなる
import subprocess
_REPO = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
_head = lambda n: subprocess.check_output(["git", "show", "7e8d389:tools/ue/cpp_src/XGear/" + n], cwd=_REPO).decode("utf-8")
cpp = _head("XGearCCGameMode.cpp").split("\n")
hdr = _head("XGearCCGameMode.h").split("\n")


def ranges():
    out = {}
    for i, l in enumerate(cpp):
        m = re.match(r"^[A-Za-z].*?AXGearCCGameMode::(\w+)\(", l)
        if m and m.group(1) in MOVE:
            out[m.group(1)] = func_range(cpp, i)
    return out


R = ranges()
missing = [f for f in MOVE if f not in R]
print("missing", missing)
# Tick / FirstTick の見えの区間（中身の目印で決める）
def seg(start_pat, end_pat, start_from=0):
    s = next(i for i in range(start_from, len(cpp)) if re.search(start_pat, cpp[i]))
    e = next(i for i in range(s, len(cpp)) if re.search(end_pat, cpp[i]))
    return s, e

tick0 = next(i for i, l in enumerate(cpp) if l.startswith("void AXGearCCGameMode::Tick("))
SEG = {
    "T1_kithide": seg(r"if \(LastKitHide != GXGearCCKitHide\)", r"^\t}$", tick0),
}
SEG["T2_refresh"] = seg(r"// ---- CFG が変わったら配る ----", r"^\t}$", tick0)
SEG["T3_scenery"] = seg(r"if \(LastScenery != GXGearCCScenery\)", r"ApplySubTree\(\);", tick0)
SEG["T3_scenery"] = (SEG["T3_scenery"][0], SEG["T3_scenery"][1] + 1)
SEG["T4_mats"] = seg(r"if \(LastLampSpec != LampSpec\(\)", r"\[CC-KITPARTS\]", tick0)
SEG["T4_mats"] = (SEG["T4_mats"][0], SEG["T4_mats"][1] + 2)
SEG["T5_look"] = seg(r"const FString KK = FString::Printf", r"ApplyFloorLook\(GXGearCCFloorLook\);", tick0)
SEG["T5_look"] = (SEG["T5_look"][0] - 1, SEG["T5_look"][1] + 1)
for k, (s, e) in SEG.items():
    print("SEG", k, s + 1, e + 1, "|", cpp[s].strip()[:60], "...", cpp[e].strip()[:60])

inside = set()
for s, e in list(R.values()) + list(SEG.values()):
    inside.update(range(s, e + 1))

# file-scope cvar の変数
cv = []
for i, l in enumerate(cpp):
    m = re.match(r"^static (?:int32|float|FString|bool) (GX?\w+)\b", l)
    if m:
        cv.append((m.group(1), i))
# 関数 static
sf = []
for i, l in enumerate(cpp):
    m = re.match(r"^static [\w:<>&\* ]+?\b(\w+)\((?!TEXT)", l)
    if m and not m.group(1).startswith("CVar"):
        sf.append((m.group(1), i))


def uses(name):
    pat = re.compile(r"(?<![\w>.:])" + re.escape(name) + r"\b")
    ins, outs = [], []
    for i, l in enumerate(cpp):
        c = strip_code(l)
        if pat.search(c):
            (ins if i in inside else outs).append(i + 1)
    return ins, outs

print("\n== cvar ==")
for n, i in cv:
    ins, outs = uses(n)
    outs = [o for o in outs if o != i + 1 and not re.search(r"FAutoConsoleVariableRef", cpp[o - 1])]
    tag = "VIEW" if ins and not outs else ("BOTH" if ins else "GM")
    if tag != "GM":
        print(tag, n, "in", len(ins), "out", outs[:20])
print("\n== static funcs ==")
for n, i in sf:
    ins, outs = uses(n)
    outs = [o for o in outs if o != i + 1]
    print("SF", n, "def", i + 1, "in", len(ins), "out", outs[:20])

# ヘッダのメンバ
print("\n== members ==")
mem = set()
for l in hdr:
    c = strip_code(l)
    if "(" in c.split("=")[0]:
        continue
    for m in re.finditer(r"\b([A-Z]\w*|b[A-Z]\w*)\s*(?:=|;|\[|,)", c):
        mem.add(m.group(1))
for n in sorted(mem):
    ins, outs = uses(n)
    if ins:
        print("VIEW" if not outs else "BOTH", n, "in", len(ins), "out", outs[:25])
# 関数（移す物）の外からの呼び出し
print("\n== moved funcs called outside ==")
for f in MOVE + ["TeamColor", "GlowMul", "HeadMul", "IsKitBoard", "BlueCandIdx", "PlayerPawn", "Brd", "HandIdx"]:
    ins, outs = uses(f)
    s0 = R.get(f, (None,))[0]
    outs = [o for o in outs if s0 is None or o != s0 + 1]
    print(f, "in", len(ins), "out", outs[:30])
