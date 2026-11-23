# -*- coding: utf-8 -*-
"""p280: 台本 25（xgear.CCRuleTest 25・形 A の確かめ = docs/78 §5t の押し出しと道）。12 秒ごとに、人の機体へ:
     2 秒 = 前 11 m から向かってくる敵の進む壁（人を後ろへ押す）/ 6 秒 = 人の向きへ味方の道（速く）/ 9 秒 = 人の向きへ敵の道（遅く）
   行 = [CC-SKILL] t=… 台本 25: …（形 A の戻しの数 [CC-NETCAUSE]・[CC-SKILLV] と時刻で突き合わせる）。もう一度回しても同じ"""
import io, os
SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", "ue", "cpp_src", "XGear")
p = os.path.join(SRC, "XGearCCSkills.cpp")
s = io.open(p, encoding="utf-8").read()
old = '''	// ---- 2. 機体ごとのスキル ----'''
new = '''	// ---- 試し（台本 25 = 形 A・docs/78 §5t）: 12 秒ごとに、人の機体へ 2 秒 = 前 11 m から向かってくる敵の進む壁 / 6 秒 = 味方の道 / 9 秒 = 敵の道（押し出しと道の戻しを形 A で数える）----
	if (RuleTestMode() == 25 && InPlay())
	{
		for (TActorIterator<AXGearCCPawn> It(W); It; ++It)
		{
			AXGearCCPawn* H = *It;
			if (!H->IsPlayerControlled() || H->bDead || !H->Move || H->MaxHP <= 0.f || H->InOwnBaseZone()) { continue; }
			const float El = GS->Elapsed();
			const int32 Cyc = FMath::FloorToInt(El / 12.f);
			const float Ct = El - 12.f * float(Cyc);
			const int32 Ev = (Ct >= 2.f && Ct < 2.5f) ? 1 : ((Ct >= 6.f && Ct < 6.5f) ? 2 : ((Ct >= 9.f && Ct < 9.5f) ? 3 : 0));
			const int32 Key = Cyc * 4 + Ev;
			if (Ev != 0 && Key != SkillTestPh)
			{
				SkillTestPh = Key;
				const FVector L = H->GetActorLocation();
				const float Yaw = float(H->GetActorRotation().Yaw);
				const FVector Fw = H->GetActorForwardVector();
				if (Ev == 1)
				{
					const FVector C0 = L + FVector(Fw.X, Fw.Y, 0.f).GetSafeNormal() * 1100.f;
					float Zf = 0.f;
					FActorSpawnParameters SP;
					SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
					AXGearCCWall* Wl = AXGearCCWall::WaveFloorOK(W, C0, H->Move->FloorZCm, Zf) ? W->SpawnActor<AXGearCCWall>(AXGearCCWall::StaticClass(), FVector(C0.X, C0.Y, Zf), FRotator(0.f, Yaw + 180.f, 0.f), SP) : nullptr;
					if (Wl)
					{
						Wl->WaveOwner = H;   // 置いた機体 = 人（倒れたら止まる）
						Wl->ServerInitWave(1 - H->Team, FVector(C0.X, C0.Y, Zf), Yaw + 180.f, Now(), Alt::WaveSpeedMps * 100.f, Alt::WaveMaxM * 100.f);
					}
					UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 25: 人 %s の前 11 m から向かってくる敵の進む壁 %s"), MatchT(), *H->GetName(), Wl ? TEXT("を出した") : TEXT("→ 床が無い（この周期は出さない）"));
				}
				else
				{
					FXGearCCField Fd;
					Fd.Pos = L - FVector(Fw.X, Fw.Y, 0.f).GetSafeNormal() * 400.f;   // 人の 4 m 後ろから前へ
					Fd.Yaw = Yaw;
					Fd.Len = Alt::RoadLenM;
					Fd.R = Alt::RoadHalfWM;
					Fd.StartTime = Now() + Alt::RoadDelaySec;
					Fd.EndTime = Fd.StartTime + 2.5f;
					Fd.Kind = 6;
					Fd.Team = int8(Ev == 2 ? H->Team : 1 - H->Team);
					Fd.AllyPct = uint8(FMath::RoundToInt(Alt::RoadAllyK * 100.f));
					Fd.FoePct = uint8(FMath::RoundToInt(Alt::RoadFoeK * 100.f));
					GS->Fields.Add(Fd);
					FieldOwners.Add(nullptr);
					FieldHP.Add(0.f);
					UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 25: 人 %s の向きへ %s の道（2.5 秒）"), MatchT(), *H->GetName(), Ev == 2 ? TEXT("味方") : TEXT("敵"));
				}
			}
			break;
		}
	}
	// ---- 2. 機体ごとのスキル ----'''
if new not in s:
    assert s.count(old) == 1
    s = s.replace(old, new)
    io.open(p, "w", encoding="utf-8", newline="").write(s)
print("p280 ok")
