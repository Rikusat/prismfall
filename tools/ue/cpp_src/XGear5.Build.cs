// Copyright Epic Games, Inc. All Rights Reserved.

using UnrealBuildTool;

public class XGear5 : ModuleRules
{
	public XGear5(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;

		PublicDependencyModuleNames.AddRange(new string[] {
			"Core",
			"CoreUObject",
			"Engine",
			"InputCore",
			"EnhancedInput",
			"AIModule",
			"StateTreeModule",
			"GameplayStateTreeModule",
			"UMG",
			"Slate",
			"SlateCore",       // v43 §6a: UMG C++ 構築の直描画（FSlateDrawElement/FSlateBrush 直呼び）
			"RenderCore",      // v13: GGameThreadTime / GRenderThreadTime（律速の切り分け）
			"RHI",             // v13: GGPUFrameTime（GPU 律速の判定）
			// v26 音（docs/29 / 裁定 S2）: USynthComponent による**手続き型合成**。
			// 波形素材も .uasset も要らない = v26「バイナリは git に入れない」と両立する。
			"AudioMixer",
			"SignalProcessing",
			// 🔴 v135 / docs/67 §3.2: 亜空間の裂け目。**幾何プリミティブの輪郭を持たない**
			//   形が要るので、頂点を毎フレーム揺らせる手続きメッシュを使う。
			//   球・円盤・箱のどれでもない形は、既存の StaticMesh では作れない。
			"ProceduralMeshComponent",
			// 🔴 完成フェーズ 段 6 c（docs/92 §6・Ric 2026-11-21）: CORE CONQUEST の効果（撃つ・当たる・倒す・スキル）= Niagara
			"Niagara"
		});

		PrivateDependencyModuleNames.AddRange(new string[] { "Synthesis", "SlateRHIRenderer" });   // 🔴 HUD4（2026-12-14）: SlateRHIRenderer = すりガラスの 1 枚のぼかし（Slate の post buffer の設定）   // 🔴 docs/78 §5z-26: ドローンの向きの部品（Panner・StereoDelay = エンジンの既定で有効なプラグイン）
		// 🔴 段 6 c: Niagara の効果を雛形から組む道具（XGearCCVfxBuild）= エディタのビルドだけ
		if (Target.bBuildEditor)
		{
			PrivateDependencyModuleNames.AddRange(new string[] { "NiagaraEditor", "NiagaraCore", "UnrealEd", "MeshDescription", "StaticMeshDescription" });   // docs/93 P1: 欠片のメッシュ（SM_CC_VfxShard）を作る
		}

		PublicIncludePaths.AddRange(new string[] {
			"XGear5",
			"XGear5/Variant_Platforming",
			"XGear5/Variant_Platforming/Animation",
			"XGear5/Variant_Combat",
			"XGear5/Variant_Combat/AI",
			"XGear5/Variant_Combat/Animation",
			"XGear5/Variant_Combat/Gameplay",
			"XGear5/Variant_Combat/Interfaces",
			"XGear5/Variant_Combat/UI",
			"XGear5/Variant_SideScrolling",
			"XGear5/Variant_SideScrolling/AI",
			"XGear5/Variant_SideScrolling/Gameplay",
			"XGear5/Variant_SideScrolling/Interfaces",
			"XGear5/Variant_SideScrolling/UI"
		});

		// Uncomment if you are using Slate UI
		// PrivateDependencyModuleNames.AddRange(new string[] { "Slate", "SlateCore" });

		// Uncomment if you are using online features
		// PrivateDependencyModuleNames.Add("OnlineSubsystem");

		// To include OnlineSubsystemSteam, add it to the plugins section in your uproject file with the Enabled attribute set to true
	}
}
