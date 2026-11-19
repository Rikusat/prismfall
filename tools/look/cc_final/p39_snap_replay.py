# -*- coding: utf-8 -*-
"""段 3: 形 A の「自機の撃破 → 復帰」（台本 3・遅れ 100 ms）= 復帰のたびに戻し 1 回・60〜110 cm（30 cm 超）。
   名指し: 置き直しの番号が進むと SnapToNet が控えを全部捨てる → サーバーは、飛んでいる途中の入力（往復の遅れ + 溜め ≈ 25 刻みぶん）を復帰の位置から使う
           = サーバーだけが先へ進む → 最初に合う番号で約 1 m 戻される。
   直し: 跳ぶときも、正解（番号 Seq のときの姿）を土台に、番号が Seq より後の入力（まだサーバーが使っていない物）を踏み直す。"""
import os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
p = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear", "XGearCCMovement.cpp")
raw = open(p, "rb").read()
crlf = b"\r\n" in raw
s = raw.decode("utf-8").replace("\r\n", "\n")
a = s.index("void UXGearCCMovement::SnapToNet(const FXGearCCNetState& S)\n")
b = s.index("bool UXGearCCMovement::Reconcile(")
NEW = '''void UXGearCCMovement::SnapToNet(const FXGearCCNetState& S)
{
	// 🔴 段 3: 跳ぶときも控えを捨てない = 番号が S.Seq より後の入力（サーバーがまだ使っていない物）を、正解の姿から踏み直す
	//    （前は全部捨てた → 復帰のたびに、飛んでいる途中の入力ぶんサーバーだけが先へ進み、約 1 m 戻された = 形 A・台本 3）
	if (!UpdatedComponent) { return; }
	TArray<FCCSaved> Rest;
	for (const FCCSaved& H : History) { if (H.Seq > S.Seq) { Rest.Add(H); } }
	const FCCInput Keep = MakeInput();
	FCCMoveState B;
	CaptureState(B);
	const bool bMineDropping = B.bDropping;
	CCApplyNet(B, S);
	RestoreState(B);
	AdoptNetFall(bMineDropping, S);
	History.Reset();
	FCCSaved Base;
	Base.Seq = S.Seq;
	CaptureState(Base.After);
	History.Add(Base);
	const float Dt = (FixedDt > 0.f) ? FixedDt : (1.f / XGearCC::SimHzDefault);
	for (const FCCSaved& R : Rest)
	{
		ApplyInput(R.In);
		PrevSimPos = UpdatedComponent->GetComponentLocation();
		PrevSimYaw = UpdatedComponent->GetComponentRotation().Yaw;
		StepOnce(Dt);
		++SimSteps;
		FCCSaved& H = History.AddDefaulted_GetRef();
		H.Seq = R.Seq; H.In = R.In;
		CaptureState(H.After);
	}
	ApplyInput(Keep);
	NetReplayed += Rest.Num();
	SimAccum = 0.f;
	bSimPrevValid = false;
}

'''
s = s[:a] + NEW + s[b:]
if crlf:
    s = s.replace("\n", "\r\n")
open(p, "wb").write(s.encode("utf-8"))
print("ok p39")
