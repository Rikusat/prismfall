# -*- coding: utf-8 -*-
"""HUD4k の直し 3（網の監査 hud4k の軽い指摘 1〜5）。
  1. 事実の鍵を項目ごとに（製品の版の probe.txt に全部の項目の行が残る）+ そろわなかった数の鍵
  2. xgear.CCShotJitter の説明の「最大 64 コマ」→ 150 コマ・範囲を書く
  3. 待ちのコマの数を、口 17 の頭（時間を止めた時）で 0 に戻す
  4. xgear.CCKillTestFrom に Cheat の印
  5. Near 2 の HP 1 は、0.3 秒前に置いた機体そのものに掛ける（人の敵が近くに居ても別の機体に掛からない）
  使い方: py -3 -X utf8 k5.py [--dry]
"""
import io
import sys

R = "C:/Users/佐藤　陸/prismfall/prismfall/tools/ue/cpp_src/XGear/"
DRY = "--dry" in sys.argv


def load(p):
    s = io.open(p, encoding="utf-8", newline="").read()
    crlf = "\r\n" in s
    return (s.replace("\r\n", "\n") if crlf else s), crlf


def save(p, s, crlf):
    if not DRY:
        io.open(p, "w", encoding="utf-8", newline="").write(s.replace("\n", "\r\n") if crlf else s)


def rep(s, a, b):
    assert s.count(a) == 1, (s.count(a), a[:80])
    return s.replace(a, b)


p = R + "XGearCCGameMode.cpp"
s, crlf = load(p)
assert "GShotJitBad" not in s
# 2
s = rep(s, "1〜10 = その番号のコマが来るまで待ってから撮る（最大 64 コマ）", "1〜10 = その番号のコマが来るまで待ってから撮る（最大 150 コマ・10 を越える値は一巡の長さに依って来ない事が在る = そろわなければ 🔴 の行）")
# 1・3
s = rep(s, "static int32 GShotJitWait = 0;\n", "static int32 GShotJitWait = 0;\nstatic int32 GShotJitBad = 0;   // 監査 hud4k 軽 1: この口 17 の回で、そろわなかった項目の数\n")
s = rep(s, "\t\t\t\t\t\tif (XGearCCProbe::On()) { XGearCCProbe::Fact(TEXT(\"jitter\"), Jl); }\n",
        "\t\t\t\t\t\t// 監査 hud4k 軽 1: 事実の鍵は項目ごと（同じ鍵は上書きされる = ログの無い製品の版でも、全部の項目の行と、そろわなかった数が probe.txt に残る）\n"
        "\t\t\t\t\t\tif (!(bJitOk && JitLast >= 0)) { ++GShotJitBad; }\n"
        "\t\t\t\t\t\tif (XGearCCProbe::On())\n"
        "\t\t\t\t\t\t{\n"
        "\t\t\t\t\t\t\tXGearCCProbe::Fact(*FString::Printf(TEXT(\"jitter_%s\"), *Items[Kk].Key), Jl);\n"
        "\t\t\t\t\t\t\tXGearCCProbe::Fact(TEXT(\"jitter_bad\"), FString::Printf(TEXT(\"そろわなかった項目 %d 個（0 であるべき）\"), GShotJitBad));\n"
        "\t\t\t\t\t\t}\n")
a = "\t\t\tif (Ph == 0) { ShotPrevDil = UGameplayStatics::GetGlobalTimeDilation(this);"
assert s.count(a) == 1
s = s.replace(a, "\t\t\tif (Ph == 0) { GShotJitWait = 0; GShotJitBad = 0; }   // 監査 hud4k 軽 3: 前の回の待ちの残りを持ち越さない\n" + a)
save(p, s, crlf)

p = R + "XGearCCRules.cpp"
s, crlf = load(p)
assert "KtPlaced" not in s
# 4
a = "（手で起こす対戦の形は入る時刻がばらつく・拠点の中からは弾が効かない）\"));\n"
assert s.count(a) == 1
s = s.replace(a, "（手で起こす対戦の形は入る時刻がばらつく・拠点の中からは弾が効かない）。人が 1 人の形で使う計器（2 人以上では、起点は最初に出た人・撃つ役は並びの最後の人）\"), ECVF_Cheat);\n")
# 5
s = rep(s, "\tfloat KtClock = MatchT();\n",
        "\tfloat KtClock = MatchT();\n"
        "\tstatic TWeakObjectPtr<AXGearCCPawn> KtPlaced;   // 監査 hud4k 軽 5: 0.3 秒前に前 30 m へ置いた機体（Near 2 の HP 1 はこの機体に掛ける）\n")
s = rep(s, "\t\t\t\tNearW = GetWorld();\n", "\t\t\t\tNearW = GetWorld();\n\t\t\t\tKtPlaced = En;\n")
s = rep(s,
        "\t\t\t\tEk->HP = 1.f;\n"
        "\t\t\t\tEk->SetDrive(0.f, 0.f, true);\n",
        "\t\t\t\t// 監査 hud4k 軽 5: 置いた機体そのものに掛ける（「いちばん近い敵」は人も含む = 人の敵が近くに居ると別の機体になりうる）\n"
        "\t\t\t\tif (AXGearCCPawn* Pl = KtPlaced.Get()) { if (!Pl->bDead && Pl->Team != Hk->Team && Pl->GetWorld() == GetWorld()) { Ek = Pl; Bk = FVector::DistSquared(Pl->GetActorLocation(), Hk->GetActorLocation()); } }\n"
        "\t\t\t\tEk->HP = 1.f;\n"
        "\t\t\t\tEk->SetDrive(0.f, 0.f, true);\n")
save(p, s, crlf)
print("ok（%s）" % ("空走り" if DRY else "書いた"))
