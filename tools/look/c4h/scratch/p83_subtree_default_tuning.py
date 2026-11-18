# -*- coding: utf-8 -*-
"""C-4H 段 7: xgear.CCSubTree を「−1 = CC の推しの既定（XGearCC::SubTreeTierDefault）」の形へ（p82 の続き）。
  理由: 凍結の道具（xgear_cc_freeze.py）は既定の見えを cvar の −1 で撮る作法。段を数で固定すると、既定を替えたとき道具が前の段を黙って撮り続ける（黙って甘くなる型）。"""
import os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
SRC = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


class Patch:
    def __init__(self, name):
        self.p = os.path.join(SRC, name)
        raw = open(self.p, "rb").read()
        self.crlf = b"\r\n" in raw
        self.s = raw.decode("utf-8").replace("\r\n", "\n")

    def rep(self, old, new, n=1):
        c = self.s.count(old)
        if c != n:
            raise SystemExit("PATCH FAIL %s expected %d found %d :: %r" % (os.path.basename(self.p), n, c, old[:100]))
        self.s = self.s.replace(old, new)

    def save(self):
        s = self.s.replace("\n", "\r\n") if self.crlf else self.s
        open(self.p, "wb").write(s.encode("utf-8"))
        print("ok", os.path.basename(self.p))


t = Patch("XGearCCTuning.h")
t.rep('	// ---- 計測リグ ----\n	constexpr float RigLookaheadM = 9.f;',
      '	// ---- 🔴 C-4H 段 7: サブ拠点の結晶の樹（Ric 2026-11-18・docs/78 §5c.5）----\n'
      '	constexpr int32 SubTreeTierDefault = 2;   // xgear.CCSubTree −1 のときの段（1・2・3 = 大きさ。既定 = CC の推し・Ric が部屋で選ぶ）\n\n'
      '	// ---- 計測リグ ----\n	constexpr float RigLookaheadM = 9.f;')
t.save()

g = Patch("XGearCCGameMode.cpp")
g.rep('static int32 GXGearCCSubTree = 2;\n',
      'static int32 GXGearCCSubTree = -1;\n')
g.rep('	TEXT("CC サブ拠点の結晶の樹（C-4H 段 7）: 0 = 出さない（前 = レリックの中州・xgear.CCRelic 1 と組で前の見え）/ 1・2・3 = 大きさの段（既定 = CC の推し・Ric が部屋で選ぶ）"));\n',
      '	TEXT("CC サブ拠点の結晶の樹（C-4H 段 7）: −1 = 既定の段（XGearCC::SubTreeTierDefault = CC の推し・Ric が部屋で選ぶ）/ 0 = 出さない（前 = レリックの中州・xgear.CCRelic 1 と組で前の見え）/ 1・2・3 = 大きさの段"));\n'
      'static int32 SubTreeEff() { return (GXGearCCSubTree >= 0) ? GXGearCCSubTree : XGearCC::SubTreeTierDefault; }\n')
g.rep('		if (TS.StartsWith(TEXT("CCK_SUBTREE_"))) { return GXGearCCSubTree == FCString::Atoi(*TS.RightChop(12)); }\n',
      '		if (TS.StartsWith(TEXT("CCK_SUBTREE_"))) { return SubTreeEff() == FCString::Atoi(*TS.RightChop(12)); }\n')
g.rep('	UE_LOG(LogTemp, Warning, TEXT("[CC-SUBTREE] サブ拠点の結晶の樹 xgear.CCSubTree %d ｜ 樹を出さないときの物 %d/%d・段 1 %d/%d・段 2 %d/%d・段 3 %d/%d（出している/在る）%s"),\n'
      '	       GXGearCCSubTree, NShownBy[0], NBy[0], NShownBy[1], NBy[1], NShownBy[2], NBy[2], NShownBy[3], NBy[3],\n',
      '	UE_LOG(LogTemp, Warning, TEXT("[CC-SUBTREE] サブ拠点の結晶の樹 xgear.CCSubTree %d（実効の段 %d・既定 %d）｜ 樹を出さないときの物 %d/%d・段 1 %d/%d・段 2 %d/%d・段 3 %d/%d（出している/在る）%s"),\n'
      '	       GXGearCCSubTree, SubTreeEff(), XGearCC::SubTreeTierDefault, NShownBy[0], NBy[0], NShownBy[1], NBy[1], NShownBy[2], NBy[2], NShownBy[3], NBy[3],\n')
g.save()
print("ok p83")
