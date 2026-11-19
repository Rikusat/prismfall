# 完成フェーズ 段 1 ④-2: 盤面の見えの適用を AXGearCCGameMode から AXGearCCBoardView へ移す。
#   🔴 入力は常に HEAD の GameMode.h / .cpp（git show HEAD:）= 何度回しても同じ出力（やり直しはこのスクリプトを回し直すだけ）。
#   関数の本体・cvar の行・メンバの宣言は元の行を切って貼る（打ち直さない）。変えるのは:
#     関数の頭の AXGearCCGameMode:: → AXGearCCBoardView:: / Tick の 5 区間を View->TickView*() の 1 行へ / FirstTick の見えの行を View->BeginView() へ /
#     GameMode に残る所の SiteLights・SiteLightKinds・CoreCd()・LastScenery → View-> / GameMode も読む cvar 3 つの static を外す（extern）。
import io, os, re, subprocess, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ref1"))
from common import SRC, wr, func_range, strip_code, sub_code

REPO = os.path.normpath(os.path.join(SRC, "..", "..", "..", ".."))


def head(name):
    b = subprocess.check_output(["git", "show", "7e8d389:tools/ue/cpp_src/XGear/" + name], cwd=REPO)
    return b.decode("utf-8")


cpp_src = head("XGearCCGameMode.cpp")
hdr_src = head("XGearCCGameMode.h")
assert "\r" not in cpp_src and "\r" not in hdr_src
cpp = cpp_src.split("\n")
hdr = hdr_src.split("\n")

MOVE = ["ShowKitActor", "ApplyLBRender", "CrystalLookEff", "ApplySubTree", "ApplyCamPillars", "ApplyKitAssets",
        "ApplyScenery", "ApplyCCMPC", "ApplyZoneLine", "ApplyCoreLightShape", "ApplyBlockLid", "ApplyCloudFog",
        "ApplyKitMaterials", "ApplyKitLook", "ApplyCoreScale", "ApplyLightSpecs", "ApplyFloorLook", "SpawnSiteLights",
        "RefreshLooks", "CoreColor", "CoreCd", "BaseCd", "LampSpec", "SiteSpec", "CoreSpec"]
# GameMode もまだ読み書きする見えの cvar（定義は BoardView.cpp・extern は BoardView.h）
EXTERN_CV = ["GXGearCCCoreOwner", "GXGearCCScenery", "GXGearCCKitAsset"]
VIEW_CV = ["GXGearCCCoreOwner", "GXGearCCCoreCd", "GXGearCCBaseCd", "GXGearCCScenery", "GXGearCCLampSpec", "GXGearCCSiteSpec",
           "GXGearCCCoreSpec", "GXGearCCCloudFog", "GXGearCCZoneLine", "GXGearCCZoneLineEmis", "GXGearCCCoreShadow",
           "GXGearCCCoreSrcR", "GXGearCCZoneAlbedo", "GXGearCCCradleRough", "GXGearCCCradleTint", "GXGearCCRockTop",
           "GXGearCCLidAlbedo", "GXGearCCSiteCd", "GXGearCCBlockLid", "GXGearCCFloorLook", "GXGearCCKitSun",
           "GXGearCCKitSunRGB", "GXGearCCKitSky", "GXGearCCKitFog", "GXGearCCKitAtmos", "GXGearCCKitParts",
           "GXGearCCKitAsset", "GXGearCCCrystalLook", "GXGearCCKitVSM", "GXGearCCKitDFAO", "GXGearCCCrystalSort",
           "GXGearCCCrystalDup", "GXGearCCKitMoss", "GXGearCCKitEV", "GXGearCCKitEmis", "GXGearCCKitSkyLum",
           "GXGearCCKitMark", "GXGearCCKitHide", "GXGearCCMarkState", "GXGearCCSubTree", "GXGearCCIsleState",
           "GXGearCCIsleBody", "GXGearCCCamPillar", "GXGearCCKitSDF", "GXGearCCKitGeom", "GXGearCCCoreScale",
           "GXGearCCCoreLook", "GXGearCCCorePulse"]
NO_LEADING_COMMENT = {"GXGearCCCoreOwner"}   # 上の 2 行は「CFG の節」の見出し = GameMode に残す

take = set()          # GameMode.cpp から外す行（0 始まり）


def stmt_end(i):
    """i 行から始まる文の終わり（; で閉じる行）"""
    depth = 0
    for j in range(i, len(cpp)):
        for ch in strip_code(cpp[j]):
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
            elif ch == ";" and depth == 0:
                return j
    raise SystemExit("🔴 文の終わりが無い: %r" % cpp[i])


def lead_comments(i):
    k = i
    while k - 1 >= 0 and cpp[k - 1].startswith("//"):
        k -= 1
    return k


# ---- cvar（変数の行 + 登録の文。元の並び = 変数の行の並び）----
cv_items = []   # (開始行, [行])
for name in VIEW_CV:
    vi = [i for i, l in enumerate(cpp) if re.match(r"^static (int32|float|FString|bool) %s\b" % name, l)]
    assert len(vi) == 1, name
    vi = vi[0]
    ri = [i for i, l in enumerate(cpp) if re.match(r"^static FAutoConsoleVariableRef CVar%s\(" % name[1:], l)]
    assert len(ri) == 1, name
    ri = ri[0]
    re_ = stmt_end(ri)
    s = vi if name in NO_LEADING_COMMENT else lead_comments(vi)
    lines = []
    # 変数の行と登録の文が隣り合う（間に別の物が無い）ならその範囲・離れていれば 2 つを並べる
    if ri == vi + 1:
        rng = list(range(s, re_ + 1))
    else:
        rng = list(range(s, vi + 1)) + list(range(ri, re_ + 1))
    for i in rng:
        assert i not in take, (name, i)
        take.add(i)
        l = cpp[i]
        if i == vi and name in EXTERN_CV:
            assert l.startswith("static ")
            l = l[len("static "):]
        lines.append(l)
    cv_items.append((s, lines))
# SubTreeEff（見えだけが使う file static の関数・1 行）
ste = [i for i, l in enumerate(cpp) if l.startswith("static int32 SubTreeEff()")]
assert len(ste) == 1
take.add(ste[0])
cv_items.append((ste[0], [cpp[ste[0]]]))
cv_items.sort()

# ---- 関数 ----
fn_items = []
for i, l in enumerate(cpp):
    m = re.match(r"^[A-Za-z].*?AXGearCCGameMode::(\w+)\(", l)
    if m and m.group(1) in MOVE:
        s, e = func_range(cpp, i)
        assert not cpp[i - 1].startswith("//"), m.group(1)
        body = cpp[s:e + 1]
        assert body[0].count("AXGearCCGameMode::") == 1
        body[0] = body[0].replace("AXGearCCGameMode::", "AXGearCCBoardView::")
        for k in range(s, e + 1):
            take.add(k)
        if e + 1 < len(cpp) and cpp[e + 1] == "" and (s == 0 or cpp[s - 1] == ""):
            take.add(e + 1)   # 空行が 2 つ続かないように
        fn_items.append((s, m.group(1), body))
assert sorted(f for _s, f, _b in fn_items) == sorted(MOVE), sorted(set(MOVE) - set(f for _s, f, _b in fn_items))


# ---- Tick の見えの 5 区間 ----
def find(pat, start=0):
    hits = [i for i in range(start, len(cpp)) if re.search(pat, cpp[i])]
    assert hits, pat
    return hits[0]


def close_at(i):
    """i 行で開いた {} の閉じ（同じ深さの最後の行）"""
    _s, e = func_range(cpp, i)
    return e


tick0 = find(r"^void AXGearCCGameMode::Tick\(")
tick_end = close_at(tick0)
T = {}
a = find(r"^\tif \(LastKitHide != GXGearCCKitHide\)$", tick0); T["Hide"] = (a, close_at(a))
a = find(r"^\t// ---- CFG が変わったら配る ----$", tick0); T["Colors"] = (a, close_at(a + 1))
a = find(r"^\tif \(LastScenery != GXGearCCScenery\)$", tick0); b = find(r"^\tif \(LastSubTree != GXGearCCSubTree", tick0); T["Scenery"] = (a, close_at(b))
a = find(r"^\tif \(LastLampSpec != LampSpec\(\)", tick0); b = find(r"^\tif \(bFirstTickDone && LastKitParts != GXGearCCKitParts\)$", tick0); T["Mats"] = (a, close_at(b))
a = find(r"^\t\tconst FString KK = FString::Printf", tick0) - 1; b = find(r"^\tif \(LastFloorLook != GXGearCCFloorLook\)$", tick0); T["Look"] = (a, close_at(b))
assert cpp[T["Look"][0]] == "\t{"
order = ["Hide", "Colors", "Scenery", "Mats", "Look"]
for k in order:
    s, e = T[k]
    assert tick0 < s <= e < tick_end
    print("[REF2] Tick 区間 %-8s %4d〜%4d（%d 行）｜ %s … %s" % (k, s + 1, e + 1, e - s + 1, cpp[s].strip()[:50], cpp[e].strip()[:30]))
for x, y in zip(order, order[1:]):
    assert T[x][1] < T[y][0]
    print("[REF2]   間（GameMode に残る）%4d〜%4d: %s" % (T[x][1] + 2, T[y][0], " / ".join(cpp[i].strip()[:40] for i in range(T[x][1] + 1, T[y][0]) if cpp[i].strip().startswith(("if", "//", "{", "XGEAR", "for", "Tick")))[:300]))
# LBGen: Mats で Poll した値を Look が使う
lbg = find(r"^\tconst int32 LBGen = XGearLookLB::Poll\(\);$", tick0)
assert T["Mats"][0] <= lbg <= T["Mats"][1]
assert sum(1 for i in range(tick0, tick_end) if "XGearLookLB::Poll" in cpp[i]) == 1
assert any("LBGen" in cpp[i] for i in range(*T["Look"]))
seg_body = {}
for k in order:
    s, e = T[k]
    body = cpp[s:e + 1]
    if k == "Mats":
        j = lbg - s
        body = body[:j + 1] + ["\tLBGenNow = LBGen;   // 🔴 ④-2: TickViewLook が同じ値を使う（Poll は 1 フレームに 1 回 = 前と同じ）"] + body[j + 1:]
    if k == "Look":
        body = ["\tconst int32 LBGen = LBGenNow;   // 🔴 ④-2: TickViewMats が Poll した値（前は Tick の中の同じ局所変数）"] + body
    seg_body[k] = body
    for i in range(s, e + 1):
        take.add(i)

# ---- FirstTick の見えの行 ----
ft0 = find(r"^void AXGearCCGameMode::FirstTick\(\)")
ft_end = close_at(ft0)
fA = find(r"^\tLastBlue = BlueCandIdx\(\);$", ft0)
assert cpp[fA + 1] == "\tLastCoreOwner = GXGearCCCoreOwner;" and cpp[fA + 2] == "\tLastRole = GXGearCCRole;" and cpp[fA + 3] == "\tLastMobK = GXGearCCMobK;"
assert cpp[fA + 4] == "\tRefreshLooks();"
fB = find(r"^\tLastLampSpec = LampSpec\(\); LastSiteSpec = SiteSpec\(\); LastCoreSpec = CoreSpec\(\);$", ft0)
assert cpp[fB + 1] == "\tLogBoot();" and fB < ft_end
begin_body = [cpp[fA], cpp[fA + 1]] + cpp[fA + 4:fB + 1]
for i in [fA, fA + 1] + list(range(fA + 4, fB + 1)):
    take.add(i)

# ---- BeginPlay ----
bp = find(r"^void AXGearCCGameMode::BeginPlay\(\)")
bps = find(r"^\tSpawnSiteLights\(\);$", bp)
assert bps < close_at(bp)

# ---- GameMode.cpp を組み立てる ----
out = []
rep = {}   # 置き換え: 行 → 新しい行の並び
rep[bps] = ["\t// 🔴 完成フェーズ 段 1 ④-2: 盤面の見え（拠点の点光・資産の出し入れ・材・光・霧）は AXGearCCBoardView。この段では生むのも呼ぶのも GameMode（1 フレームの中の順番を前と同じに保つ）",
            "\tFActorSpawnParameters ViewSP;",
            "\tViewSP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;",
            "\tView = GetWorld()->SpawnActor<AXGearCCBoardView>(AXGearCCBoardView::StaticClass(), FVector::ZeroVector, FRotator::ZeroRotator, ViewSP);",
            "\tcheck(View);",
            "\tView->InitView();   // = 前の SpawnSiteLights()"]
rep[fA + 2] = [cpp[fA + 2]]
rep[fA + 3] = [cpp[fA + 3], "\tView->BeginView();   // 🔴 ④-2: 前のここ（LastBlue・LastCoreOwner の控え → RefreshLooks → ApplyLightSpecs … → 控え）= 中身はそのまま View へ"]
rep[T["Hide"][0]] = ["\tPushStateToGameState();   // 🔴 ④-2: 見えが読む規則の真実を GameState へ写す（View は GameMode を読まない）",
                     "\tView->TickViewHide(DeltaSeconds);"]
rep[T["Colors"][0]] = ["\tView->TickViewColors(DeltaSeconds);"]
rep[T["Scenery"][0]] = ["\tView->TickViewScenery(DeltaSeconds);"]
rep[T["Mats"][0]] = ["\tView->TickViewMats(DeltaSeconds);"]
rep[T["Look"][0]] = ["\tView->TickViewLook(DeltaSeconds);"]
for i, l in enumerate(cpp):
    if i in rep:
        out.extend(rep[i])
    elif i in take:
        continue
    else:
        out.append(l)
gm = "\n".join(out)
# include
gm = gm.replace('#include "XGearCCGameState.h"', '#include "XGearCCBoardView.h"   // 🔴 完成フェーズ 段 1 ④-2: 盤面の見えの適用\n#include "XGearCCGameState.h"', 1)
# GameMode に残る所の見えの読み → View->
#   SetColorRow（拠点の灯を消す・コアの灯の強さ）/ 框のリグ（LastScenery）
cr0 = gm.index("void AXGearCCGameMode::SetColorRow(bool bOn)")
cr1 = gm.index("\n}\n", cr0)
seg, ch1 = sub_code(gm[cr0:cr1], r"(?<![\w>.:])(SiteLights|SiteLightKinds)\b", r"View->\1")
seg, ch2 = sub_code(seg, r"(?<![\w>.:])CoreCd\(\)", r"View->CoreCd()")
gm = gm[:cr0] + seg + gm[cr1:]
fr0 = gm.index("void AXGearCCGameMode::TickFrameRig(float Dt, AXGearCCPawn* P)")
fr1 = gm.index("\n}\n", fr0)
seg, ch3 = sub_code(gm[fr0:fr1], r"(?<![\w>.:])LastScenery\b", r"View->LastScenery")
gm = gm[:fr0] + seg + gm[fr1:]
se0 = gm.index("void AXGearCCGameMode::OnSmokeEnd()")
se1 = gm.index("\n}\n", se0)
seg, ch4 = sub_code(gm[se0:se1], r"(?<![\w>.:])SiteLights\b", r"View->SiteLights")
gm = gm[:se0] + seg + gm[se1:]
for ln, a, b in ch1 + ch2 + ch3 + ch4:
    print("[REF2] View-> : %s" % b.strip()[:140])
# PushStateToGameState（TeamColor の転送の後へ）
push = """
void AXGearCCGameMode::PushStateToGameState()
{
	// 🔴 完成フェーズ 段 1 ④-2: 規則の真実源（このクラス）→ 全員に配る試合の状態。見え（AXGearCCBoardView）はこちらだけを読む
	//   CoreState → CoreOwner: OwnedA = 0 / OwnedB = 1 / ほか（Neutral・CapturingA・CapturingB・Contested）= −1（中立）
	AXGearCCGameState* GS = AXGearCCGameState::Get(GetWorld());
	check(GS);
	GS->CoreOwner = (CoreState == EXGearCCCore::OwnedA) ? 0 : ((CoreState == EXGearCCCore::OwnedB) ? 1 : -1);
	GS->CoreProgress = CaptureGauge;
	GS->ScoreA = float(Score[0]);
	GS->ScoreB = float(Score[1]);
}
"""
anchor = "FLinearColor AXGearCCGameMode::TeamColor(int32 Team) const { return XGearCCCfg::TeamColor(Team, PlayerTeam); }\n"
assert gm.count(anchor) == 1
gm = gm.replace(anchor, anchor + push, 1)

# ---- GameMode.h ----
def hl(prefix):
    hits = [i for i, l in enumerate(hdr) if l.startswith(prefix)]
    assert len(hits) == 1, (prefix, hits)
    return hits[0]

h_take = set()
h_decl = set()   # 公の宣言 5 行（View.h には下の vh で入れる）
for p in ["\tFLinearColor CoreColor() const;", "\tfloat CoreCd() const;", "\tfloat BaseCd() const;", "\tvoid RefreshLooks();", "\tvoid SpawnSiteLights();"]:
    i = hl(p); h_take.add(i); h_decl.add(i)
a = hl("\tUPROPERTY() TArray<TObjectPtr<APointLight>> SiteLights;"); assert hdr[a + 1].startswith("\tTArray<FString> SiteLightKinds;")
h_take.update([a, a + 1])
lb = hl("\tint32 LastBlue = -99, LastCoreOwner = -99, LastRole = -99;")
a = hl("\tfloat LastCoreCd = -99.f"); b = hl("\tTArray<FVector2D> CamPillarZ;")
assert a == lb + 1
h_take.update(range(a, b + 1))
a = hl("\tint32 LastCrystalLook = -999"); b = hl("\tvoid ApplyFloorLook(int32 Look);")
h_take.update(range(a, b + 1))
a = hl("\tFString LastKitHide;"); assert hdr[a + 1] == "\tTArray<TWeakObjectPtr<AActor>> KitHidden;"
h_take.update([a, a + 1])
view_members = []
for i in sorted((h_take - h_decl) | {lb}):
    if i == lb:
        view_members.append("\tint32 LastBlue = -99, LastCoreOwner = -99;")
    else:
        view_members.append(hdr[i])
h_out = []
for i, l in enumerate(hdr):
    if i == lb:
        h_out.append("\tint32 LastRole = -99;   // 🔴 ④-2: LastBlue・LastCoreOwner は AXGearCCBoardView")
    elif i in h_take:
        continue
    else:
        h_out.append(l)
gh = "\n".join(h_out)
gh = gh.replace("class AXGearShell;\n", "class AXGearShell;\nclass AXGearCCBoardView;\n", 1)
anchor = "\tUPROPERTY() TObjectPtr<AXGearShell> ShellActor;\n"
assert gh.count(anchor) == 1
gh = gh.replace(anchor, anchor + "\tUPROPERTY() TObjectPtr<AXGearCCBoardView> View;   // 🔴 完成フェーズ 段 1 ④-2: 盤面の見えの適用（この段では GameMode が生んで呼ぶ）\n"
                "\tvoid PushStateToGameState();      // 規則の真実源 → AXGearCCGameState（View->TickView* の直前）\n", 1)

# ---- BoardView.h ----
vh = []
vh.append("""// XGearCCBoardView — CORE CONQUEST の手元の盤面の見え（完成フェーズ 段 1 ④-2・docs/86 §2）。
//   拠点の点光・盤面の資産の出し入れ・材・結晶・樹・光・霧・カメラの柱を当てる。複製しない（bReplicates = false）= 各々の手元で当てる。
//   🔴 GameMode を読まない: 盤面の表 = UXGearCCBoard・設定 = XGearCCCfg と下の cvar・規則の真実 = AXGearCCGameState。
//   この段では生むのも呼ぶのも規則の側（自分の Tick は切ってある）= 1 フレームの中の順番を前と同じに保つ。
//   中身は規則の側のクラスから移した物（関数の本体・cvar の名前と既定と説明・ログの文はそのまま）。
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "XGearCCTuning.h"
#include "XGearCCBoard.h"
#include "XGearCCBoardView.generated.h"

class APointLight;
class UStaticMeshComponent;
class UMaterialInterface;

UCLASS()
class XGEAR5_API AXGearCCBoardView : public AActor
{
	GENERATED_BODY()

public:
	AXGearCCBoardView();

	// ---- 規則の側が呼ぶ口（この段）。Tick の中の 5 つの区間 = 前の Tick の並びのまま（間に規則の側の処理〔自機の戻し・役割・色見本・計器・框のカメラ〕が挟まる）----
	void InitView();                      // BeginPlay: 拠点の点光（前の SpawnSiteLights の位置）
	void BeginView();                     // 初回 Tick: 控え → RefreshLooks → ApplyLightSpecs … ApplyBlockLid → 控え（前の FirstTick の位置）
	void TickViewHide(float Dt);          // xgear.CCKitHide
	void TickViewColors(float Dt);        // チーム色の候補・コアの灯・灯の量 → RefreshLooks
	void TickViewScenery(float Dt);       // 群れ・資産・サブ拠点の樹とカメラの柱
	void TickViewMats(float Dt);          // 灯の Specular・霧・L-B の描画・材・コアの縮尺・部品
	void TickViewLook(float Dt);          // 盤面の光・R2 の組・コアの灯の読み戻し・床の材

	// ---- 前の GameMode の転送の口（中身は Board / Cfg = 移した関数の本体を書き換えないため）----
	UXGearCCBoard& Brd() const;
	static FVector MapToWorld(const FVector2D& P, float ZCm = 0.f) { return UXGearCCBoard::MapToWorld(P, ZCm); }
	bool IsKitBoard() const;
	FLinearColor TeamColor(int32 Team) const;   // 相対色: 自機のチーム（XGearCCCfg::LocalTeam）= 青の候補
	float GlowMul() const;
	float HeadMul() const;
	int32 BlueCandIdx() const;
	mutable UXGearCCBoard* BoardPtr = nullptr;
	bool bFirstTickDone = false;          // BeginView が立てる（移した条件の bFirstTickDone && … をそのまま読む）
	int32 LBGenNow = -1;                  // TickViewMats が XGearLookLB::Poll() した値（TickViewLook が使う）

	// ---- 規則の側から移した宣言（元の並び・元の行のまま）----""")
vh.extend(["\tFLinearColor CoreColor() const;   // コアの所有の灯の色（中立 = 無彩色）",
           "\tfloat CoreCd() const;             // コアの所有の灯の強さ cd（xgear.CCCoreCd・既定 = CoreLightLm）",
           "\tfloat BaseCd() const;             // 拠点の灯の強さ cd（xgear.CCBaseCd・既定 = BaseLightLm）",
           "\tvoid RefreshLooks();              // チーム色の候補が変わった → 灯と機体へ配る",
           "\tvoid SpawnSiteLights();"])
# 上の 5 行は元の行と同じか確かめる
for l in vh[-5:]:
    assert l in hdr, l
vh.extend(view_members)
vh.append("};")
vh.append("")
vh.append("// 規則の側（確認部屋のキー・計器・框のリグ）がまだ読み書きする見えの cvar の変数（定義 = XGearCCBoardView.cpp）")
for n in EXTERN_CV:
    t = re.match(r"^static (\w+) ", next(l for l in cpp if re.match(r"^static \w+ %s\b" % n, l))).group(1)
    vh.append("extern %s %s;" % (t, n))
vh.append("")
view_h = "\n".join(vh)

# ---- BoardView.cpp ----
inc_end = find(r"^using namespace XGearCC;$")
incs = [l for l in cpp[:inc_end] if l.startswith("#include")]
skip_inc = ('"XGearCCGameMode.h"', '"XGearCCHUD.h"', '"XGearShell.h"', '"UnrealClient.h"', '"XGearPerf.h"', '"GameFramework/PlayerInput.h"',
            '"Camera/CameraActor.h"', '"Camera/PlayerCameraManager.h"')
vc = ['#include "XGearCCBoardView.h"']
for l in incs:
    if any(s in l for s in skip_inc):
        continue
    vc.append(l)
vc += ["", "using namespace XGearCC;", "",
       "// ════ 見えの cvar（🔴 完成フェーズ 段 1 ④-2: 規則の側のファイルから移した = 名前・既定・説明の文はそのまま）════"]
for _s, lines in cv_items:
    vc.extend(lines)
vc.append("""
AXGearCCBoardView::AXGearCCBoardView()
{
	PrimaryActorTick.bCanEverTick = false;   // この段では規則の側が呼ぶ（順番を前と同じに保つ）
	bReplicates = false;                     // 手元の見え = 配らない
}

UXGearCCBoard& AXGearCCBoardView::Brd() const
{
	if (!BoardPtr) { BoardPtr = UXGearCCBoard::Get(GetWorld()); }
	check(BoardPtr);
	return *BoardPtr;
}

bool AXGearCCBoardView::IsKitBoard() const { return Brd().IsKitBoard(); }
FLinearColor AXGearCCBoardView::TeamColor(int32 Team) const { return XGearCCCfg::TeamColor(Team, XGearCCCfg::LocalTeam(GetWorld())); }
float AXGearCCBoardView::GlowMul() const { return XGearCCCfg::GlowMul(); }
float AXGearCCBoardView::HeadMul() const { return XGearCCCfg::HeadMul(); }
int32 AXGearCCBoardView::BlueCandIdx() const { return XGearCCCfg::BlueCandIdx(); }

void AXGearCCBoardView::InitView()
{
	SpawnSiteLights();
}

void AXGearCCBoardView::BeginView()
{
	bFirstTickDone = true;""")
vc.extend(begin_body)
vc.append("}")
names = {"Hide": "TickViewHide", "Colors": "TickViewColors", "Scenery": "TickViewScenery", "Mats": "TickViewMats", "Look": "TickViewLook"}
for k in order:
    vc.append("")
    vc.append("void AXGearCCBoardView::%s(float Dt)" % names[k])
    vc.append("{")
    vc.extend(seg_body[k])
    vc.append("}")
fn_items.sort()
for _s, _n, body in fn_items:
    vc.append("")
    vc.extend(body)
vc.append("")
view_cpp = "\n".join(vc)
# Tick の区間の中の DeltaSeconds（引数の名前）
for k in order:
    for l in seg_body[k]:
        assert "DeltaSeconds" not in strip_code(l), (k, l)

for nm, txt in (("XGearCCBoardView.h", view_h), ("XGearCCBoardView.cpp", view_cpp)):
    assert "AXGearCCGameMode" not in txt, [l for l in txt.split("\n") if "AXGearCCGameMode" in l]
    assert "XGearCCGameMode" not in txt, [l for l in txt.split("\n") if "XGearCCGameMode" in l]

if "--dry" not in sys.argv:
    wr("XGearCCGameMode.cpp", gm)
    wr("XGearCCGameMode.h", gh)
    wr("XGearCCBoardView.h", view_h)
    wr("XGearCCBoardView.cpp", view_cpp)
print("[REF2] 関数 %d・cvar %d（extern %d）+ SubTreeEff・GameMode.cpp %d → %d 行・.h %d → %d 行・BoardView.cpp %d 行・.h %d 行"
      % (len(fn_items), len(VIEW_CV), len(EXTERN_CV), len(cpp), len(gm.split("\n")), len(hdr), len(gh.split("\n")),
         len(view_cpp.split("\n")), len(view_h.split("\n"))))
