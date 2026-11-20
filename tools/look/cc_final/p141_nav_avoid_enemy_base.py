import io, os
X = "tools/ue/cpp_src/XGear/"
def patch(name, reps):
    p = X + name
    raw = open(p, "rb").read(); crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for a, b in reps:
        assert s.count(a) == 1, (name, s.count(a), a[:60])
        s = s.replace(a, b)
    if crlf: s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode("utf-8")); print("ok", name)
patch("XGearCCBot.h", [
 ("\t\t          const TArray<FWallSeg, TInlineAllocator<4>>& Walls, TArray<FVector2D>& Out, float& OutLenM) const;\n",
  "\t\t          const TArray<FWallSeg, TInlineAllocator<4>>& Walls, TArray<FVector2D>& Out, float& OutLenM,\n"
  "\t\t          const FVector2D& AvoidC = FVector2D::ZeroVector, float AvoidRM = 0.f) const;   // AvoidC / AvoidRM = 通らない円（相手の拠点の区画 = 入れない）\n"),
])
patch("XGearCCBotNav.cpp", [
 ("                const TArray<FWallSeg, TInlineAllocator<4>>& Walls, TArray<FVector2D>& Out, float& OutLenM) const\n{\n",
  "                const TArray<FWallSeg, TInlineAllocator<4>>& Walls, TArray<FVector2D>& Out, float& OutLenM, const FVector2D& AvoidC, float AvoidRM) const\n{\n"),
 ("\t\t\tif (!Path(From, FromZ, Nodes[Gr].P, Nodes[Gr].Z, false, false, Walls, P1, L1)) { continue; }\n",
  "\t\t\tif (!Path(From, FromZ, Nodes[Gr].P, Nodes[Gr].Z, false, false, Walls, P1, L1, AvoidC, AvoidRM)) { continue; }\n"),
 ("\t\t\tif (Closed[J]) { continue; }\n\t\t\tconst FNavNode& B = Nodes[J];\n",
  "\t\t\tif (Closed[J]) { continue; }\n\t\t\tconst FNavNode& B = Nodes[J];\n"
  "\t\t\tif (AvoidRM > 0.f && J != G && FVector2D::DistSquared(B.P, AvoidC) < AvoidRM * AvoidRM) { continue; }   // 相手の拠点の区画は通れない（運動が縁で止める）\n"),
])
patch("XGearCCBotBrain.cpp", [
 ("\t\t\tif (Nav->Path(Me.Pos, Me.Z - 1.f, Goal, GoalZ - 1.f, bBridgeOpen, bNeedBridge && bBridgeOpen, W.Walls, NewPath, Len))\n",
  "\t\t\tif (Nav->Path(Me.Pos, Me.Z - 1.f, Goal, GoalZ - 1.f, bBridgeOpen, bNeedBridge && bBridgeOpen, W.Walls, NewPath, Len, W.BaseFoe, BaseZoneRM + 5.f))\n"),
])
