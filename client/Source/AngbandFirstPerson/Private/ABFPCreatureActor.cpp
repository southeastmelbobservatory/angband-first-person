#include "ABFPCreatureActor.h"
#include "ABFPVisualCatalog.h"

#include "Animation/AnimInstance.h"
#include "Animation/AnimMontage.h"
#include "Animation/AnimSequenceBase.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/SceneComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Sound/SoundBase.h"
#include "UObject/ConstructorHelpers.h"

AABFPCreatureActor::AABFPCreatureActor()
{
    PrimaryActorTick.bCanEverTick = true;
    PrimaryActorTick.bStartWithTickEnabled = false;

    SceneRoot = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
    SetRootComponent(SceneRoot);

    SkeletalMeshComp = CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("SkeletalMesh"));
    SkeletalMeshComp->SetupAttachment(SceneRoot);
    SkeletalMeshComp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    SkeletalMeshComp->SetGenerateOverlapEvents(false);
    SkeletalMeshComp->SetCanEverAffectNavigation(false);
    SkeletalMeshComp->SetCastShadow(false);
    SkeletalMeshComp->bCastInsetShadow = false;
    SkeletalMeshComp->bComponentUseFixedSkelBounds = true;
    SkeletalMeshComp->BoundsScale = 1.5f;
    SkeletalMeshComp->bEnableUpdateRateOptimizations = true;
    SkeletalMeshComp->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::OnlyTickPoseWhenRendered;
    SkeletalMeshComp->SetVisibility(false);

    CustomStaticMeshComp = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("CustomStaticMesh"));
    CustomStaticMeshComp->SetupAttachment(SceneRoot);
    CustomStaticMeshComp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    CustomStaticMeshComp->SetGenerateOverlapEvents(false);
    CustomStaticMeshComp->SetCanEverAffectNavigation(false);
    CustomStaticMeshComp->SetCastShadow(false);
    CustomStaticMeshComp->BoundsScale = 1.5f;
    CustomStaticMeshComp->SetVisibility(false);

    ContactShadowComp = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("ContactShadow"));
    ContactShadowComp->SetupAttachment(SceneRoot);
    ContactShadowComp->SetRelativeLocation(FVector(0.0f, 0.0f, 1.5f));
    ContactShadowComp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    ContactShadowComp->SetGenerateOverlapEvents(false);
    ContactShadowComp->SetCanEverAffectNavigation(false);
    ContactShadowComp->SetCastShadow(false);
    ContactShadowComp->bReceivesDecals = false;
    ContactShadowComp->SetVisibility(false);

    HealthBarRoot = CreateDefaultSubobject<USceneComponent>(TEXT("HealthBarRoot"));
    HealthBarRoot->SetupAttachment(SceneRoot);
    HealthBarRoot->SetRelativeLocation(FVector(0.0f, 0.0f, 255.0f));

    static ConstructorHelpers::FObjectFinder<UStaticMesh> SphereMesh(
        TEXT("/Engine/BasicShapes/Sphere.Sphere"));
    static ConstructorHelpers::FObjectFinder<UStaticMesh> CylinderMesh(
        TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
    static ConstructorHelpers::FObjectFinder<UStaticMesh> ConeMesh(
        TEXT("/Engine/BasicShapes/Cone.Cone"));
    static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeMesh(
        TEXT("/Engine/BasicShapes/Cube.Cube"));
    static ConstructorHelpers::FObjectFinder<UStaticMesh> PlaneMesh(
        TEXT("/Engine/BasicShapes/Plane.Plane"));
    static ConstructorHelpers::FObjectFinder<UMaterialInterface> BasicMaterial(
        TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));

    CachedSphereMesh = SphereMesh.Succeeded() ? SphereMesh.Object : nullptr;
    CachedCylinderMesh = CylinderMesh.Succeeded() ? CylinderMesh.Object.Get() : CachedSphereMesh.Get();
    CachedConeMesh = ConeMesh.Succeeded() ? ConeMesh.Object.Get() : CachedSphereMesh.Get();
    CachedCubeMesh = CubeMesh.Succeeded() ? CubeMesh.Object : nullptr;
    CachedPlaneMesh = PlaneMesh.Succeeded() ? PlaneMesh.Object : nullptr;
    CachedBasicMat = BasicMaterial.Succeeded() ? BasicMaterial.Object : nullptr;

    if (ContactShadowComp && CachedPlaneMesh)
    {
        ContactShadowComp->SetStaticMesh(CachedPlaneMesh);
        ContactShadowComp->SetRelativeScale3D(FVector(BaseShadowScale, BaseShadowScale, 1.0f));
    }
    AnimPhaseOffset = FMath::FRandRange(0.0f, 6.283185f);
    DeathRollSign = (FMath::FRand() >= 0.5f) ? 1.0f : -1.0f;
}

void AABFPCreatureActor::EnsureHealthBar()
{
    if (HealthBarBg || !GetWorld() || !CachedCubeMesh) return;

    auto MakeBar = [this](const FVector& Loc, const FVector& Scale) -> UStaticMeshComponent*
    {
        UStaticMeshComponent* Comp = NewObject<UStaticMeshComponent>(this);
        Comp->SetupAttachment(HealthBarRoot);
        Comp->SetStaticMesh(CachedCubeMesh);
        Comp->SetRelativeLocation(Loc);
        Comp->SetRelativeScale3D(Scale);
        Comp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Comp->SetGenerateOverlapEvents(false);
        Comp->SetCanEverAffectNavigation(false);
        Comp->SetCastShadow(false);
        Comp->RegisterComponent();
        return Comp;
    };

    HealthBarBg = MakeBar(FVector::ZeroVector, FVector(0.02f, 0.86f, 0.09f));
    HealthBarFill = MakeBar(FVector(0.4f, 0.0f, 0.0f), FVector(0.024f, 0.82f, 0.065f));
    if (CachedBasicMat)
    {
        UMaterialInstanceDynamic* HealthBgMat = UMaterialInstanceDynamic::Create(CachedBasicMat, this);
        HealthBarFillMat = UMaterialInstanceDynamic::Create(CachedBasicMat, this);
        if (HealthBgMat)
        {
            HealthBgMat->SetVectorParameterValue(TEXT("Color"), FLinearColor(0.06f, 0.05f, 0.05f));
            HealthBarBg->SetMaterial(0, HealthBgMat);
        }
        if (HealthBarFillMat)
        {
            HealthBarFillMat->SetVectorParameterValue(TEXT("Color"), FLinearColor(0.88f, 0.16f, 0.12f));
            HealthBarFill->SetMaterial(0, HealthBarFillMat);
        }
    }
}

void AABFPCreatureActor::EnsureProceduralParts()
{
    if (Body || !GetWorld()) return;

    auto MakePart = [this](UStaticMesh* Mesh, const FVector& Location,
        const FVector& Scale, const FRotator& Rot = FRotator::ZeroRotator, bool bStartVis = true) -> UStaticMeshComponent*
    {
        UStaticMeshComponent* Part = NewObject<UStaticMeshComponent>(this);
        Part->SetupAttachment(SceneRoot);
        if (Mesh) Part->SetStaticMesh(Mesh);
        Part->SetRelativeLocation(Location);
        Part->SetRelativeRotation(Rot);
        Part->SetRelativeScale3D(Scale);
        Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Part->SetGenerateOverlapEvents(false);
        Part->SetCanEverAffectNavigation(false);
        Part->SetCastShadow(false);
        Part->SetVisibility(bStartVis);
        Part->RegisterComponent();
        return Part;
    };

    Body = MakePart(CachedSphereMesh, FVector(0, 0, 105), FVector(0.48f, 0.38f, 0.66f));
    Head = MakePart(CachedSphereMesh, FVector(0, 0, 205), FVector(0.30f, 0.29f, 0.32f));
    LeftArm = MakePart(CachedCylinderMesh, FVector(0, -42, 112), FVector(0.12f, 0.12f, 0.48f));
    RightArm = MakePart(CachedCylinderMesh, FVector(0, 42, 112), FVector(0.12f, 0.12f, 0.48f));
    LeftLeg = MakePart(CachedCylinderMesh, FVector(0, -18, 34), FVector(0.14f, 0.14f, 0.38f));
    RightLeg = MakePart(CachedCylinderMesh, FVector(0, 18, 34), FVector(0.14f, 0.14f, 0.38f));
    LeftEye = MakePart(CachedSphereMesh, FVector(24, -12, 211), FVector(0.055f, 0.055f, 0.055f));
    RightEye = MakePart(CachedSphereMesh, FVector(24, 12, 211), FVector(0.055f, 0.055f, 0.055f));
    Tail = MakePart(CachedConeMesh, FVector(-72, 0, 68), FVector(0.16f, 0.16f, 0.72f), FRotator(0, 0, -90), false);
    LeftWing = MakePart(CachedConeMesh, FVector(-8, -68, 155), FVector(0.58f, 0.12f, 0.34f), FRotator(0, 0, -35), false);
    RightWing = MakePart(CachedConeMesh, FVector(-8, 68, 155), FVector(0.58f, 0.12f, 0.34f), FRotator(0, 0, 35), false);
    LeftHorn = MakePart(CachedConeMesh, FVector(26, -18, 245), FVector(0.09f, 0.09f, 0.28f), FRotator::ZeroRotator, false);
    RightHorn = MakePart(CachedConeMesh, FVector(26, 18, 245), FVector(0.09f, 0.09f, 0.28f), FRotator::ZeroRotator, false);

    if (CachedBasicMat)
    {
        CreatureMaterial = UMaterialInstanceDynamic::Create(CachedBasicMat, this);
        UMaterialInstanceDynamic* EyeMaterial = UMaterialInstanceDynamic::Create(CachedBasicMat, this);
        if (CreatureMaterial)
        {
            CreatureMaterial->SetVectorParameterValue(TEXT("Color"), BaseColor);
            Body->SetMaterial(0, CreatureMaterial);
            Head->SetMaterial(0, CreatureMaterial);
            LeftArm->SetMaterial(0, CreatureMaterial);
            RightArm->SetMaterial(0, CreatureMaterial);
            LeftLeg->SetMaterial(0, CreatureMaterial);
            RightLeg->SetMaterial(0, CreatureMaterial);
            Tail->SetMaterial(0, CreatureMaterial);
            LeftWing->SetMaterial(0, CreatureMaterial);
            RightWing->SetMaterial(0, CreatureMaterial);
            LeftHorn->SetMaterial(0, CreatureMaterial);
            RightHorn->SetMaterial(0, CreatureMaterial);
        }
        if (EyeMaterial)
        {
            EyeMaterial->SetVectorParameterValue(TEXT("Color"), FLinearColor(0.95f, 0.55f, 0.08f));
            LeftEye->SetMaterial(0, EyeMaterial);
            RightEye->SetMaterial(0, EyeMaterial);
        }
    }
}

void AABFPCreatureActor::SetProceduralPartsVisible(bool bVisible)
{
    if (bVisible && !Body)
    {
        EnsureProceduralParts();
    }
    if (Body) Body->SetVisibility(bVisible);
    if (Head) Head->SetVisibility(bVisible);
    if (LeftArm) LeftArm->SetVisibility(bVisible);
    if (RightArm) RightArm->SetVisibility(bVisible);
    if (LeftLeg) LeftLeg->SetVisibility(bVisible);
    if (RightLeg) RightLeg->SetVisibility(bVisible);
    if (LeftEye) LeftEye->SetVisibility(bVisible);
    if (RightEye) RightEye->SetVisibility(bVisible);
    if (!bVisible)
    {
        if (Tail) Tail->SetVisibility(false);
        if (LeftWing) LeftWing->SetVisibility(false);
        if (RightWing) RightWing->SetVisibility(false);
        if (LeftHorn) LeftHorn->SetVisibility(false);
        if (RightHorn) RightHorn->SetVisibility(false);
    }
}

void AABFPCreatureActor::SetCastShadowsEnabled(bool bEnableShadows)
{
    if (SkeletalMeshComp) SkeletalMeshComp->SetCastShadow(bEnableShadows);
    if (CustomStaticMeshComp) CustomStaticMeshComp->SetCastShadow(bEnableShadows);
}

void AABFPCreatureActor::SetContactShadowMaterial(UMaterialInterface* ShadowMat)
{
    bHasContactShadowMat = (ShadowMat != nullptr);
    if (!ContactShadowComp) return;
    if (ShadowMat)
    {
        ContactShadowComp->SetMaterial(0, ShadowMat);
        RefreshContactShadowSize();
        ContactShadowComp->SetVisibility(!bDying);
    }
    else
    {
        ContactShadowComp->SetVisibility(false);
    }
}

void AABFPCreatureActor::RefreshContactShadowSize()
{
    if (!ContactShadowComp) return;
    float FootprintDiameter = 120.0f;
    float MeshTopZ = 185.0f;
    bHasCachedLocalBounds = false;
    if (bUsingSkeletalVisual && SkeletalMeshComp && SkeletalMeshComp->GetSkeletalMeshAsset())
    {
        const FBoxSphereBounds Bounds = SkeletalMeshComp->GetSkeletalMeshAsset()->GetBounds();
        CachedLocalBoundsMin = Bounds.Origin - Bounds.BoxExtent;
        CachedLocalBoundsMax = Bounds.Origin + Bounds.BoxExtent;
        bHasCachedLocalBounds = true;
        const float SpanX = Bounds.BoxExtent.X * 2.0f * FMath::Abs(BaseSkeletalScale.X);
        const float SpanY = Bounds.BoxExtent.Y * 2.0f * FMath::Abs(BaseSkeletalScale.Y);
        FootprintDiameter = FMath::Max(SpanX, SpanY);
        MeshTopZ = BaseSkeletalLocation.Z + (Bounds.Origin.Z + Bounds.BoxExtent.Z) * FMath::Abs(BaseSkeletalScale.Z);
    }
    else if (bUsingCustomVisual && CustomStaticMeshComp && CustomStaticMeshComp->GetStaticMesh())
    {
        const FBoxSphereBounds Bounds = CustomStaticMeshComp->GetStaticMesh()->GetBounds();
        CachedLocalBoundsMin = Bounds.Origin - Bounds.BoxExtent;
        CachedLocalBoundsMax = Bounds.Origin + Bounds.BoxExtent;
        bHasCachedLocalBounds = true;
        const float SpanX = Bounds.BoxExtent.X * 2.0f * FMath::Abs(BaseCustomScale.X);
        const float SpanY = Bounds.BoxExtent.Y * 2.0f * FMath::Abs(BaseCustomScale.Y);
        FootprintDiameter = FMath::Max(SpanX, SpanY);
        MeshTopZ = BaseCustomLocation.Z + (Bounds.Origin.Z + Bounds.BoxExtent.Z) * FMath::Abs(BaseCustomScale.Z);
    }

    CachedMeshTopZ = FMath::Clamp(MeshTopZ * VariantScaleMul.Z, 64.0f, 290.0f);
    if (HealthBarRoot)
    {
        const float BarZ = FMath::Clamp(CachedMeshTopZ + 22.0f, 76.0f, 296.0f);
        HealthBarRoot->SetRelativeLocation(FVector(0.0f, 0.0f, BarZ));
    }

    /* Plane basic shape is 100x100cm; soft radial fade peaks near center, so ~1.25x footprint looks grounded. */
    const float VariantHoriz = FMath::Max(VariantScaleMul.X, VariantScaleMul.Y);
    BaseShadowScale = FMath::Clamp((FootprintDiameter * VariantHoriz * 1.22f) / 100.0f, 0.72f, 2.95f);
    if (bFloatingSpecies)
    {
        BaseShadowScale *= 0.84f;
    }
    ContactShadowComp->SetRelativeScale3D(FVector(BaseShadowScale, BaseShadowScale, 1.0f));
}

float AABFPCreatureActor::ComputeFloorSafeLiftZ(
    const FRotator& ComposedRot,
    const FVector& AppliedScale,
    const FVector& BaseLocOffset,
    float MinClearanceZ) const
{
    const FVector BoxMin = bHasCachedLocalBounds ? CachedLocalBoundsMin : FVector(-35.0f, -35.0f, 0.0f);
    const FVector BoxMax = bHasCachedLocalBounds ? CachedLocalBoundsMax : FVector(35.0f, 35.0f, 165.0f);
    const FQuat RotQ = ComposedRot.Quaternion();
    float MinCornerZ = TNumericLimits<float>::Max();
    for (int32 CornerIdx = 0; CornerIdx < 8; ++CornerIdx)
    {
        const FVector LocalCorner(
            (CornerIdx & 1) ? BoxMax.X : BoxMin.X,
            (CornerIdx & 2) ? BoxMax.Y : BoxMin.Y,
            (CornerIdx & 4) ? BoxMax.Z : BoxMin.Z);
        const FVector RotatedCorner = RotQ.RotateVector(LocalCorner * AppliedScale);
        const float CornerZ = BaseLocOffset.Z + RotatedCorner.Z;
        MinCornerZ = FMath::Min(MinCornerZ, CornerZ);
    }
    return FMath::Max(0.0f, MinClearanceZ - MinCornerZ);
}

float AABFPCreatureActor::ComputeGroundedScaleOffsetZ(
    const FVector& BaseLoc,
    const FVector& BaseScale,
    float TotalZScaleMul) const
{
    if (bFloatingSpecies || !bHasCachedLocalBounds || BaseLoc.Z <= 1.0f || CachedLocalBoundsMin.Z >= -1.0f)
    {
        return 0.0f;
    }
    const float GroundPivotZ = FMath::Clamp(-CachedLocalBoundsMin.Z * FMath::Abs(BaseScale.Z), 0.0f, BaseLoc.Z);
    return GroundPivotZ * (TotalZScaleMul - 1.0f);
}

void AABFPCreatureActor::PlaySkeletalOneShot(UAnimSequenceBase* Clip, uint8 NewState, float MinHoldSeconds, float MaxOneShotSeconds)
{
    if (!bUsingSkeletalVisual || bUsingAnimBlueprint || !SkeletalMeshComp || !Clip) return;
    const float ClipLen = Clip->GetPlayLength();
    float RateScale = 1.0f;
    if (ClipLen > MaxOneShotSeconds && MaxOneShotSeconds > 0.1f)
    {
        RateScale = FMath::Clamp(ClipLen / MaxOneShotSeconds, 1.0f, 2.25f);
    }
    SkeletalMeshComp->SetAnimationMode(EAnimationMode::AnimationSingleNode);
    SkeletalMeshComp->GlobalAnimRateScale = RateScale;
    SkeletalMeshComp->PlayAnimation(Clip, false);
    ActiveSkelAnimState = NewState;
    const float EffectiveLen = (ClipLen > 0.08f) ? (ClipLen / RateScale) : MinHoldSeconds;
    OneShotAnimRemaining = FMath::Max(MinHoldSeconds, EffectiveLen);
}

void AABFPCreatureActor::UpdateSkeletalAnimationState(float DeltaSeconds)
{
    if (!bUsingSkeletalVisual || bUsingAnimBlueprint || !SkeletalMeshComp || bDying) return;

    if (bInterpolating)
    {
        WalkGraceSeconds = 0.18f;
    }
    else if (WalkGraceSeconds > 0.0f)
    {
        WalkGraceSeconds = FMath::Max(0.0f, WalkGraceSeconds - DeltaSeconds);
    }

    if (OneShotAnimRemaining > 0.0f)
    {
        OneShotAnimRemaining = FMath::Max(0.0f, OneShotAnimRemaining - DeltaSeconds);
        if (OneShotAnimRemaining > 0.0f)
        {
            return;
        }
        ActiveSkelAnimState = 0;
    }

    const bool bWantWalk = (bInterpolating || WalkGraceSeconds > 0.0f) && (ActiveWalkAnim != nullptr);
    if (bWantWalk)
    {
        if (ActiveSkelAnimState != 2)
        {
            SkeletalMeshComp->SetAnimationMode(EAnimationMode::AnimationSingleNode);
            SkeletalMeshComp->GlobalAnimRateScale = 1.22f;
            SkeletalMeshComp->PlayAnimation(ActiveWalkAnim, true);
            ActiveSkelAnimState = 2;
        }
        return;
    }

    if (ActiveIdleAnim)
    {
        if (ActiveSkelAnimState != 1)
        {
            SkeletalMeshComp->SetAnimationMode(EAnimationMode::AnimationSingleNode);
            SkeletalMeshComp->GlobalAnimRateScale = bStatusAsleep ? 0.35f : 1.0f;
            SkeletalMeshComp->PlayAnimation(ActiveIdleAnim, true);
            ActiveSkelAnimState = 1;
        }
        else
        {
            SkeletalMeshComp->GlobalAnimRateScale = bStatusAsleep ? 0.35f : 1.0f;
        }
    }
    else if (ActiveWalkAnim)
    {
        /* Rigged species that only ship locomotion clips (e.g. zombie/werewolf/yeti/golem) shamble gently at rest. */
        if (ActiveSkelAnimState != 1)
        {
            SkeletalMeshComp->SetAnimationMode(EAnimationMode::AnimationSingleNode);
            SkeletalMeshComp->GlobalAnimRateScale = bStatusAsleep ? 0.08f : 0.26f;
            SkeletalMeshComp->PlayAnimation(ActiveWalkAnim, true);
            ActiveSkelAnimState = 1;
        }
        else
        {
            SkeletalMeshComp->GlobalAnimRateScale = bStatusAsleep ? 0.08f : 0.26f;
        }
    }
}

void AABFPCreatureActor::SetIdleAnimationActive(bool bActive)
{
    if (bIdleAnimActive == bActive) return;
    bIdleAnimActive = bActive;
    if (!bIdleAnimActive && !bDying && DamageFlashSeconds <= 0.0f && AttackLungeSeconds <= 0.0f)
    {
        if (bUsingSkeletalVisual && SkeletalMeshComp)
        {
            const float GroundAdjZ = ComputeGroundedScaleOffsetZ(BaseSkeletalLocation, BaseSkeletalScale, VariantScaleMul.Z);
            SkeletalMeshComp->SetRelativeLocation(BaseSkeletalLocation + FVector(0.0f, 0.0f, GroundAdjZ));
            SkeletalMeshComp->SetRelativeRotation(BaseSkeletalRotation);
            SkeletalMeshComp->SetRelativeScale3D(BaseSkeletalScale * VariantScaleMul);
        }
        else if (bUsingCustomVisual && CustomStaticMeshComp)
        {
            const float GroundAdjZ = ComputeGroundedScaleOffsetZ(BaseCustomLocation, BaseCustomScale, VariantScaleMul.Z);
            CustomStaticMeshComp->SetRelativeLocation(BaseCustomLocation + FVector(0.0f, 0.0f, GroundAdjZ));
            CustomStaticMeshComp->SetRelativeRotation(BaseCustomRotation);
            CustomStaticMeshComp->SetRelativeScale3D(BaseCustomScale * VariantScaleMul);
        }
    }
    RefreshTickState();
}

namespace
{
    FRotator ResolveCreatureBaseRotation(const FABFPCreatureVisualEntry* Entry)
    {
        if (!Entry) return FRotator::ZeroRotator;
        if (!Entry->RotationOffset.IsNearlyZero())
        {
            return Entry->RotationOffset;
        }
        FString Key = Entry->EntryName.ToString().ToLower();
        if (Key.StartsWith(TEXT("default_")))
        {
            Key.RightChopInline(8);
        }
        if (Key.StartsWith(TEXT("cc0_house_cat")) || Key.StartsWith(TEXT("cc0_wolf")))
        {
            /* Native +X forward in glTF -> already aligned with UE +X. */
            return FRotator::ZeroRotator;
        }
        if (Key.StartsWith(TEXT("cc0_eagle")) || Key.StartsWith(TEXT("cc0_bear")))
        {
            /* Native -Z forward in glTF -> UE -Y -> +90 deg Yaw faces UE +X. */
            return FRotator(0.0f, 90.0f, 0.0f);
        }
        /* Native +Z forward in glTF -> UE +Y -> -90 deg Yaw faces UE +X. */
        return FRotator(0.0f, -90.0f, 0.0f);
    }

    FLinearColor AngbandColorFromAttr(int32 Attr)
    {
        /* Authoritative Angband 4.2.6 angband_color_table (z-color.c), sRGB -> linear. */
        static const FColor Table[29] = {
            FColor(38,  38,  44),  /*  0 COLOUR_DARK (deep charcoal so it stays legible) */
            FColor(238, 240, 246), /*  1 COLOUR_WHITE */
            FColor(132, 138, 148), /*  2 COLOUR_SLATE */
            FColor(255, 132, 18),  /*  3 COLOUR_ORANGE */
            FColor(198, 28,  24),  /*  4 COLOUR_RED */
            FColor(28,  146, 68),  /*  5 COLOUR_GREEN */
            FColor(36,  92,  235), /*  6 COLOUR_BLUE */
            FColor(136, 78,  34),  /*  7 COLOUR_UMBER */
            FColor(88,  92,  102), /*  8 COLOUR_L_DARK */
            FColor(196, 200, 208), /*  9 COLOUR_L_WHITE */
            FColor(218, 56,  224), /* 10 COLOUR_L_PURPLE */
            FColor(246, 222, 34),  /* 11 COLOUR_YELLOW */
            FColor(255, 76,  68),  /* 12 COLOUR_L_RED */
            FColor(56,  226, 74),  /* 13 COLOUR_L_GREEN */
            FColor(52,  212, 244), /* 14 COLOUR_L_BLUE */
            FColor(194, 132, 74),  /* 15 COLOUR_L_UMBER */
            FColor(148, 32,  162), /* 16 COLOUR_PURPLE */
            FColor(144, 58,  248), /* 17 COLOUR_VIOLET */
            FColor(22,  166, 166), /* 18 COLOUR_TEAL */
            FColor(116, 114, 56),  /* 19 COLOUR_MUD */
            FColor(252, 242, 146), /* 20 COLOUR_L_YELLOW */
            FColor(240, 38,  166), /* 21 COLOUR_MAGENTA */
            FColor(54,  236, 212), /* 22 COLOUR_L_TEAL */
            FColor(184, 168, 255), /* 23 COLOUR_L_VIOLET */
            FColor(255, 132, 148), /* 24 COLOUR_L_PINK */
            FColor(186, 180, 28),  /* 25 COLOUR_MUSTARD */
            FColor(156, 188, 208), /* 26 COLOUR_BLUE_SLATE */
            FColor(34,  174, 255), /* 27 COLOUR_DEEP_L_BLUE */
            FColor(58,  60,  68),  /* 28 COLOUR_SHADE */
        };
        const int32 Clamped = FMath::Clamp(Attr, 0, 28);
        return FLinearColor::FromSRGBColor(Table[Clamped]);
    }

    int32 InferAttrFromMonsterName(const FString& Lower)
    {
        if (Lower.Contains(TEXT("crimson")) || Lower.Contains(TEXT("fire")) || Lower.Contains(TEXT("red")) || Lower.Contains(TEXT("blood")) || Lower.Contains(TEXT("hell"))) return 4;
        if (Lower.Contains(TEXT("blue")) || Lower.Contains(TEXT("water")) || Lower.Contains(TEXT("frost")) || Lower.Contains(TEXT("cold")) || Lower.Contains(TEXT("storm")) || Lower.Contains(TEXT("uruk"))) return 6;
        if (Lower.Contains(TEXT("green")) || Lower.Contains(TEXT("forest")) || Lower.Contains(TEXT("acid")) || Lower.Contains(TEXT("poison")) || Lower.Contains(TEXT("venom"))) return 5;
        if (Lower.Contains(TEXT("white")) || Lower.Contains(TEXT("snow")) || Lower.Contains(TEXT("ice")) || Lower.Contains(TEXT("silver")) || Lower.Contains(TEXT("clear")) || Lower.Contains(TEXT("ghost"))) return 1;
        if (Lower.Contains(TEXT("black")) || Lower.Contains(TEXT("dark")) || Lower.Contains(TEXT("shadow")) || Lower.Contains(TEXT("night"))) return 8;
        if (Lower.Contains(TEXT("gold")) || Lower.Contains(TEXT("yellow")) || Lower.Contains(TEXT("light")) || Lower.Contains(TEXT("sun"))) return 11;
        if (Lower.Contains(TEXT("orange")) || Lower.Contains(TEXT("copper")) || Lower.Contains(TEXT("bronze")) || Lower.Contains(TEXT("amber"))) return 3;
        if (Lower.Contains(TEXT("purple")) || Lower.Contains(TEXT("violet")) || Lower.Contains(TEXT("amethyst")) || Lower.Contains(TEXT("chaos")) || Lower.Contains(TEXT("nexus")) || Lower.Contains(TEXT("plasma")) || Lower.Contains(TEXT("witch")) || Lower.Contains(TEXT("necromancer"))) return 17;
        if (Lower.Contains(TEXT("brown")) || Lower.Contains(TEXT("umber")) || Lower.Contains(TEXT("ochre")) || Lower.Contains(TEXT("clay")) || Lower.Contains(TEXT("earth")) || Lower.Contains(TEXT("wood"))) return 15;
        if (Lower.Contains(TEXT("grey")) || Lower.Contains(TEXT("gray")) || Lower.Contains(TEXT("stone")) || Lower.Contains(TEXT("iron")) || Lower.Contains(TEXT("steel")) || Lower.Contains(TEXT("slate")) || Lower.Contains(TEXT("mithril"))) return 2;
        return -1;
    }

    bool ContainsWholeWord(const FString& LowerText, const TCHAR* Word)
    {
        if (!Word || !*Word) return false;
        const FString Needle(Word);
        const int32 NeedleLen = Needle.Len();
        const int32 TextLen = LowerText.Len();
        int32 SearchFrom = 0;
        while (SearchFrom <= TextLen - NeedleLen)
        {
            const int32 FoundIdx = LowerText.Find(Needle, ESearchCase::CaseSensitive, ESearchDir::FromStart, SearchFrom);
            if (FoundIdx == INDEX_NONE) return false;
            const bool bLeftOk = (FoundIdx == 0) || !FChar::IsAlpha(LowerText[FoundIdx - 1]);
            const int32 RightIdx = FoundIdx + NeedleLen;
            const bool bRightOk = (RightIdx >= TextLen) || !FChar::IsAlpha(LowerText[RightIdx]);
            if (bLeftOk && bRightOk)
            {
                return true;
            }
            SearchFrom = FoundIdx + 1;
        }
        return false;
    }

    bool ShouldApplyColorVariantTint(const FString& Lower, bool bAttrMulti, bool bAttrClear, bool bAttrFlicker)
    {
        if (bAttrMulti || bAttrClear || bAttrFlicker)
        {
            return true;
        }
        static const TCHAR* ColorVariantWords[] = {
            TEXT("white"), TEXT("black"), TEXT("red"), TEXT("crimson"), TEXT("scarlet"),
            TEXT("blood"), TEXT("bloodshot"), TEXT("fire"), TEXT("flame"), TEXT("hell"),
            TEXT("blue"), TEXT("azure"), TEXT("cobalt"), TEXT("frost"), TEXT("ice"),
            TEXT("cold"), TEXT("water"), TEXT("snow"), TEXT("winter"),
            TEXT("green"), TEXT("emerald"), TEXT("jade"), TEXT("acid"), TEXT("poison"),
            TEXT("venom"), TEXT("rot"),
            TEXT("yellow"), TEXT("gold"), TEXT("golden"), TEXT("amber"), TEXT("orange"),
            TEXT("copper"), TEXT("copperhead"), TEXT("bronze"), TEXT("brass"),
            TEXT("purple"), TEXT("violet"), TEXT("amethyst"), TEXT("magenta"), TEXT("pink"),
            TEXT("rose"), TEXT("brown"), TEXT("umber"), TEXT("ochre"), TEXT("clay"),
            TEXT("sand"), TEXT("earth"), TEXT("mud"),
            TEXT("grey"), TEXT("gray"), TEXT("silver"), TEXT("mithril"), TEXT("platinum"),
            TEXT("iron"), TEXT("steel"), TEXT("metallic"), TEXT("slate"), TEXT("stone"), TEXT("ash"),
            TEXT("dark"), TEXT("shadow"), TEXT("night"), TEXT("ebony"), TEXT("obsidian"),
            TEXT("ivory"), TEXT("pale"),
            TEXT("clear"), TEXT("crystal"), TEXT("ethereal"), TEXT("spectral"),
            TEXT("shimmering"), TEXT("multi-hued"), TEXT("rainbow"), TEXT("prismatic"),
            TEXT("chaos"), TEXT("nexus"), TEXT("plasma"), TEXT("aether"), TEXT("gravity"),
            TEXT("inertia"), TEXT("time"), TEXT("sound"), TEXT("shards"),
            TEXT("disenchanter"), TEXT("radiation"), TEXT("light"), TEXT("air"),
            TEXT("lightning"), TEXT("storm"), TEXT("electric"), TEXT("energy"), TEXT("mana"),
            TEXT("law"), TEXT("balance"), TEXT("power"),
        };
        for (const TCHAR* Word : ColorVariantWords)
        {
            if (ContainsWholeWord(Lower, Word))
            {
                return true;
            }
        }
        static const TCHAR* ChromaticFamilies[] = {
            TEXT("jelly"), TEXT("ooze"), TEXT("icky thing"), TEXT("mold"),
            TEXT("mushroom"), TEXT("worm mass"), TEXT("vortex"), TEXT("hound"),
            TEXT("quylthulg"), TEXT("elemental"), TEXT("creeping"),
        };
        for (const TCHAR* Fam : ChromaticFamilies)
        {
            if (Lower.Contains(Fam))
            {
                return true;
            }
        }
        return false;
    }

    FLinearColor RefineVariantTintColor(const FString& Lower, int32 Attr, const FLinearColor& RawAttrColor)
    {
        /* Angband's classic terminal palette maps "black" monsters to COLOUR_L_DARK (medium grey)
           or COLOUR_SLATE so they stay visible against black terminal backgrounds. On 3D PBR meshes
           under torchlight, honour explicit color names cleanly so black ants/nagas/dragons are truly
           glossy obsidian-black and white/silver/gold/copper variants are unmistakably distinct. */
        if (!Lower.Contains(TEXT("multi-hued")))
        {
            if (ContainsWholeWord(Lower, TEXT("black")) || ContainsWholeWord(Lower, TEXT("ebony")) || ContainsWholeWord(Lower, TEXT("obsidian")))
            {
                return FLinearColor::FromSRGBColor(FColor(34, 36, 44));
            }
            if (ContainsWholeWord(Lower, TEXT("white")) || ContainsWholeWord(Lower, TEXT("ivory")) || ContainsWholeWord(Lower, TEXT("snow")))
            {
                return FLinearColor::FromSRGBColor(FColor(246, 248, 252));
            }
            if (ContainsWholeWord(Lower, TEXT("silver")) || ContainsWholeWord(Lower, TEXT("mithril")))
            {
                return FLinearColor::FromSRGBColor(FColor(206, 214, 226));
            }
            if (ContainsWholeWord(Lower, TEXT("gold")) || ContainsWholeWord(Lower, TEXT("golden")))
            {
                return FLinearColor::FromSRGBColor(FColor(250, 206, 44));
            }
            if (ContainsWholeWord(Lower, TEXT("copper")) || ContainsWholeWord(Lower, TEXT("copperhead")) || ContainsWholeWord(Lower, TEXT("bronze")))
            {
                return FLinearColor::FromSRGBColor(FColor(214, 118, 56));
            }
        }
        return (Attr >= 0) ? RawAttrColor : FLinearColor::White;
    }

    FVector ComputeVariantScaleMul(const FString& Lower, bool bUnique)
    {
        FVector Mul(1.0f, 1.0f, 1.0f);
        if (ContainsWholeWord(Lower, TEXT("small")) || ContainsWholeWord(Lower, TEXT("baby")) ||
            ContainsWholeWord(Lower, TEXT("little")) || ContainsWholeWord(Lower, TEXT("scruffy")) ||
            ContainsWholeWord(Lower, TEXT("tiny")))
        {
            Mul = FVector(0.76f, 0.76f, 0.74f);
        }
        else if (ContainsWholeWord(Lower, TEXT("young")) || ContainsWholeWord(Lower, TEXT("novice")) ||
                 ContainsWholeWord(Lower, TEXT("apprentice")) || ContainsWholeWord(Lower, TEXT("acolyte")) ||
                 ContainsWholeWord(Lower, TEXT("filthy")) || ContainsWholeWord(Lower, TEXT("pitiful")))
        {
            Mul = FVector(0.88f, 0.88f, 0.88f);
        }
        else if (ContainsWholeWord(Lower, TEXT("ancient")) || ContainsWholeWord(Lower, TEXT("great")) ||
                 ContainsWholeWord(Lower, TEXT("greater")) || ContainsWholeWord(Lower, TEXT("elder")) ||
                 ContainsWholeWord(Lower, TEXT("grand master")) || ContainsWholeWord(Lower, TEXT("archlich")) ||
                 ContainsWholeWord(Lower, TEXT("wyrm")))
        {
            Mul = FVector(1.20f, 1.22f, 1.24f);
        }
        else if (ContainsWholeWord(Lower, TEXT("uruk")) || ContainsWholeWord(Lower, TEXT("captain")) ||
                 ContainsWholeWord(Lower, TEXT("chieftain")) || ContainsWholeWord(Lower, TEXT("chief")) ||
                 ContainsWholeWord(Lower, TEXT("king")) || ContainsWholeWord(Lower, TEXT("lord")) ||
                 ContainsWholeWord(Lower, TEXT("master")))
        {
            Mul = FVector(1.12f, 1.15f, 1.12f);
        }
        else if (ContainsWholeWord(Lower, TEXT("dwarf")) || ContainsWholeWord(Lower, TEXT("dwarven")) ||
                 Lower.Contains(TEXT("stonefoot")))
        {
            Mul = FVector(1.06f, 1.08f, 0.78f);
        }
        else if (ContainsWholeWord(Lower, TEXT("hobbit")) || ContainsWholeWord(Lower, TEXT("halfling")) ||
                 ContainsWholeWord(Lower, TEXT("gnome")))
        {
            Mul = FVector(0.84f, 0.84f, 0.72f);
        }
        else if (Lower.Contains(TEXT("pseudo-dragon")) || Lower.Contains(TEXT("pseudodragon")))
        {
            Mul = FVector(0.84f, 0.84f, 0.84f);
        }
        else if (ContainsWholeWord(Lower, TEXT("large")) || ContainsWholeWord(Lower, TEXT("mature")) ||
                 ContainsWholeWord(Lower, TEXT("cave")) || ContainsWholeWord(Lower, TEXT("veteran")))
        {
            Mul = FVector(1.09f, 1.11f, 1.07f);
        }
        if (bUnique)
        {
            Mul *= 1.10f;
        }
        Mul.X = FMath::Clamp(Mul.X, 0.66f, 1.44f);
        Mul.Y = FMath::Clamp(Mul.Y, 0.66f, 1.44f);
        Mul.Z = FMath::Clamp(Mul.Z, 0.66f, 1.44f);
        return Mul;
    }
}

void AABFPCreatureActor::RefreshTickState()
{
    const bool bHealthBarVisible = HealthBarBg && HealthBarBg->IsVisible();
    const bool bHasStatusVisual = bStatusAsleep || bStatusAfraid || bStatusConfused || bStatusStunned || bStatusHeld;
    const bool bNeedIdleCustom = bUsingCustomVisual && (bIdleAnimActive || bHasStatusVisual) &&
        (!bUsingSkeletalVisual || bFloatingSpecies || bAttrMulti || bAttrFlicker || bIsUniqueBoss ||
         bHasStatusVisual || AccessoryKind != 0);
    const bool bHasMotionSettle = (MoveStrideBlend > 0.005f) || (FMath::Abs(SmoothedTurnBank) > 0.05f) ||
        (WalkGraceSeconds > 0.0f) || (OneShotAnimRemaining > 0.0f) ||
        (!bUsingSkeletalVisual && (LastAnimStrideAmpSent > 0.05f || FMath::Abs(LastAnimAttackSent) > 0.005f));
    const bool bNeedTick = !bUsingCustomVisual || bNeedIdleCustom || bInterpolating || bTurning || bDying ||
        bHasMotionSettle || DamageFlashSeconds > 0.0f || AttackLungeSeconds > 0.0f || bHealthBarVisible;
    SetActorTickEnabled(bNeedTick);
}

void AABFPCreatureActor::ApplyVisualEntry(const FABFPCreatureVisualEntry* Entry)
{
    ActiveIdleAnim = nullptr;
    ActiveWalkAnim = nullptr;
    ActiveAttackAnim = nullptr;
    ActiveHitAnim = nullptr;
    ActiveDeathAnim = nullptr;
    ActiveHitMontage = nullptr;
    ActiveDeathMontage = nullptr;
    ActiveHitSound = nullptr;
    ActiveDeathSound = nullptr;
    bUsingAnimBlueprint = false;
    ActiveSkelAnimState = 0;
    OneShotAnimRemaining = 0.0f;
    WalkGraceSeconds = 0.0f;
    VariantDynamicMaterials.Reset();
    bHasSentAnimFacing = false;
    LastAnimFacingSent = FVector::ZeroVector;
    LastAnimStridePhaseSent = -1000.0f;
    LastAnimStrideAmpSent = -1.0f;
    LastAnimSlitherAmpSent = -1.0f;
    LastAnimWingAmpSent = -1.0f;
    LastAnimAttackSent = -1.0f;
    AppliedVariantId = INDEX_NONE;
    AppliedVariantName.Reset();

    if (!Entry)
    {
        bUsingCustomVisual = false;
        bUsingSkeletalVisual = false;
        if (SkeletalMeshComp) SkeletalMeshComp->SetVisibility(false);
        if (CustomStaticMeshComp) CustomStaticMeshComp->SetVisibility(false);
        SetProceduralPartsVisible(true);
        RefreshTickState();
        return;
    }

    ActiveIdleAnim = Entry->IdleAnim;
    ActiveWalkAnim = Entry->WalkAnim;
    ActiveAttackAnim = Entry->AttackAnim;
    ActiveHitAnim = Entry->HitAnim;
    ActiveDeathAnim = Entry->DeathAnim;
    ActiveHitMontage = Entry->HitMontage;
    ActiveDeathMontage = Entry->DeathMontage;
    ActiveHitSound = Entry->HitSound;
    ActiveDeathSound = Entry->DeathSound;

    if (Entry->SkeletalMesh && SkeletalMeshComp)
    {
        bUsingCustomVisual = true;
        bUsingSkeletalVisual = true;
        SetProceduralPartsVisible(false);
        if (CustomStaticMeshComp) CustomStaticMeshComp->SetVisibility(false);

        SkeletalMeshComp->SetSkeletalMeshAsset(Entry->SkeletalMesh);
        BaseSkeletalLocation = Entry->LocationOffset;
        BaseSkeletalRotation = ResolveCreatureBaseRotation(Entry);
        BaseSkeletalScale = Entry->Scale;
        SkeletalMeshComp->SetRelativeLocation(BaseSkeletalLocation);
        SkeletalMeshComp->SetRelativeRotation(BaseSkeletalRotation);
        SkeletalMeshComp->SetRelativeScale3D(BaseSkeletalScale);
        if (Entry->MaterialOverride)
        {
            const int32 NumMats = FMath::Max(1, SkeletalMeshComp->GetNumMaterials());
            for (int32 MatIdx = 0; MatIdx < NumMats; ++MatIdx)
            {
                SkeletalMeshComp->SetMaterial(MatIdx, Entry->MaterialOverride);
            }
        }
        if (Entry->AnimClass)
        {
            bUsingAnimBlueprint = true;
            SkeletalMeshComp->SetAnimationMode(EAnimationMode::AnimationBlueprint);
            SkeletalMeshComp->SetAnimInstanceClass(Entry->AnimClass.Get());
        }
        else if (ActiveIdleAnim)
        {
            SkeletalMeshComp->SetAnimationMode(EAnimationMode::AnimationSingleNode);
            SkeletalMeshComp->GlobalAnimRateScale = 1.0f;
            SkeletalMeshComp->PlayAnimation(ActiveIdleAnim, true);
            ActiveSkelAnimState = 1;
        }
        else if (ActiveWalkAnim)
        {
            SkeletalMeshComp->SetAnimationMode(EAnimationMode::AnimationSingleNode);
            SkeletalMeshComp->GlobalAnimRateScale = 0.26f;
            SkeletalMeshComp->PlayAnimation(ActiveWalkAnim, true);
            ActiveSkelAnimState = 1;
        }
        SkeletalMeshComp->SetVisibility(true);
        RefreshContactShadowSize();
        RefreshTickState();
        return;
    }

    if (Entry->StaticMeshFallback && CustomStaticMeshComp)
    {
        bUsingCustomVisual = true;
        bUsingSkeletalVisual = false;
        SetProceduralPartsVisible(false);
        if (SkeletalMeshComp) SkeletalMeshComp->SetVisibility(false);

        CustomStaticMeshComp->SetStaticMesh(Entry->StaticMeshFallback);
        BaseCustomLocation = Entry->LocationOffset;
        BaseCustomRotation = ResolveCreatureBaseRotation(Entry);
        BaseCustomScale = Entry->Scale;
        CustomStaticMeshComp->SetRelativeLocation(BaseCustomLocation);
        CustomStaticMeshComp->SetRelativeRotation(BaseCustomRotation);
        CustomStaticMeshComp->SetRelativeScale3D(BaseCustomScale);
        if (Entry->MaterialOverride)
        {
            const int32 NumMats = FMath::Max(1, CustomStaticMeshComp->GetNumMaterials());
            for (int32 MatIdx = 0; MatIdx < NumMats; ++MatIdx)
            {
                CustomStaticMeshComp->SetMaterial(MatIdx, Entry->MaterialOverride);
            }
        }
        CustomStaticMeshComp->SetVisibility(true);
        RefreshContactShadowSize();
        RefreshTickState();
        return;
    }

    if (Entry->ActorClassOverride)
    {
        bUsingCustomVisual = true;
        bUsingSkeletalVisual = false;
        SetProceduralPartsVisible(false);
        RefreshTickState();
        return;
    }

    bUsingCustomVisual = false;
    bUsingSkeletalVisual = false;
    if (SkeletalMeshComp) SkeletalMeshComp->SetVisibility(false);
    if (CustomStaticMeshComp) CustomStaticMeshComp->SetVisibility(false);
    SetProceduralPartsVisible(true);
    RefreshTickState();
}

void AABFPCreatureActor::UpdateHealthBar()
{
    const bool bShowBar = !bDying && MaxHitPoints > 0 && CurrentHitPoints > 0 && CurrentHitPoints < MaxHitPoints;
    if (bShowBar && !HealthBarBg)
    {
        EnsureHealthBar();
    }
    if (HealthBarBg) HealthBarBg->SetVisibility(bShowBar);
    if (HealthBarFill) HealthBarFill->SetVisibility(bShowBar);
    RefreshTickState();
    if (!bShowBar || !HealthBarFill) return;

    const float Ratio = FMath::Clamp(
        static_cast<float>(CurrentHitPoints) / static_cast<float>(MaxHitPoints), 0.04f, 1.0f);
    HealthBarFill->SetRelativeScale3D(FVector(0.024f, 0.82f * Ratio, 0.065f));
    HealthBarFill->SetRelativeLocation(FVector(0.4f, -(1.0f - Ratio) * 41.0f, 0.0f));
    if (HealthBarFillMat)
    {
        const FLinearColor BarColor = Ratio > 0.55f ? FLinearColor(0.24f, 0.78f, 0.24f)
            : (Ratio > 0.28f ? FLinearColor(0.92f, 0.62f, 0.12f) : FLinearColor(0.92f, 0.14f, 0.10f));
        HealthBarFillMat->SetVectorParameterValue(TEXT("Color"), BarColor);
    }
}

void AABFPCreatureActor::UpdateEntityState(const FABFPEntity& Entity)
{
    CurrentHitPoints = Entity.HitPoints;
    MaxHitPoints = Entity.MaxHitPoints;
    SetCreatureAppearance(Entity.Name, Entity.KindId);
    ApplyVariantMetadata(Entity.Name, Entity.VariantId, Entity.CategoryId);
    UpdateHealthBar();
    OnCreatureConfigured(Entity);
}

void AABFPCreatureActor::ApplyVariantMetadata(const FString& Name, int32 VariantId, int32 CategoryId)
{
    if (AppliedVariantId == VariantId && AppliedVariantName == Name)
    {
        return;
    }
    AppliedVariantId = VariantId;
    AppliedVariantName = Name;

    const FString Lower = Name.ToLower();
    int32 Attr = -1;
    bIsUniqueBoss = false;
    bAttrMulti = false;
    bAttrClear = false;
    bAttrFlicker = false;
    bAttrInvisible = false;
    bStatusAsleep = false;
    bStatusAfraid = false;
    bStatusConfused = false;
    bStatusStunned = false;
    bStatusHeld = false;

    if (VariantId != 0)
    {
        const int32 EncodedAttr = (VariantId & 0xFF);
        if (EncodedAttr > 0)
        {
            Attr = EncodedAttr - 1;
        }
        bIsUniqueBoss = (VariantId & (1 << 8)) != 0;
        bAttrMulti = (VariantId & (1 << 9)) != 0;
        bAttrClear = (VariantId & (1 << 10)) != 0;
        bAttrFlicker = (VariantId & (1 << 11)) != 0;
        bAttrInvisible = (VariantId & (1 << 12)) != 0;
        bStatusAsleep = (VariantId & ABFPMonsterStatusFlags::Asleep) != 0;
        bStatusAfraid = (VariantId & ABFPMonsterStatusFlags::Afraid) != 0;
        bStatusConfused = (VariantId & ABFPMonsterStatusFlags::Confused) != 0;
        bStatusStunned = (VariantId & ABFPMonsterStatusFlags::Stunned) != 0;
        bStatusHeld = (VariantId & ABFPMonsterStatusFlags::Held) != 0;
    }
    else
    {
        /* Legacy fallback when running against an older host binary before rebuild. */
        Attr = InferAttrFromMonsterName(Lower);
        bAttrMulti = Lower.Contains(TEXT("multi-hued")) || Lower.Contains(TEXT("shimmering"));
        bAttrClear = Lower.Contains(TEXT("clear "));
        bAttrInvisible = Lower.Contains(TEXT("invisible")) || Lower.Contains(TEXT("ghost")) || Lower.Contains(TEXT("phantom"));
        bAttrFlicker = Lower.Contains(TEXT("chaos")) || Lower.Contains(TEXT("nexus")) || Lower.Contains(TEXT("illusionist"));
    }

    if (Attr < 0)
    {
        Attr = InferAttrFromMonsterName(Lower);
    }
    const bool bApplyColorTint = ((Attr >= 0) || bAttrMulti) &&
        ShouldApplyColorVariantTint(Lower, bAttrMulti, bAttrClear, bAttrFlicker);
    bVariantHasTint = bApplyColorTint;
    const FLinearColor RawAttrColor = (Attr >= 0) ? AngbandColorFromAttr(Attr) : FLinearColor::White;
    VariantTintColor = bApplyColorTint
        ? RefineVariantTintColor(Lower, Attr, RawAttrColor)
        : FLinearColor::White;
    VariantScaleMul = ComputeVariantScaleMul(Lower, bIsUniqueBoss);

    if (bIsUniqueBoss)
    {
        BaseRimColor = FLinearColor(1.0f, 0.78f, 0.22f, 1.0f);
        BaseRimStrength = 0.56f;
    }
    else if (bAttrClear || bAttrInvisible)
    {
        BaseRimColor = FLinearColor(0.45f, 0.88f, 1.0f, 1.0f);
        BaseRimStrength = 0.78f;
    }
    else if (bAttrFlicker)
    {
        BaseRimColor = VariantTintColor * 1.35f;
        BaseRimStrength = 0.48f;
    }
    else if (bApplyColorTint)
    {
        BaseRimColor = FLinearColor(
            FMath::Clamp(VariantTintColor.R * 0.45f + 0.14f, 0.0f, 1.0f),
            FMath::Clamp(VariantTintColor.G * 0.45f + 0.12f, 0.0f, 1.0f),
            FMath::Clamp(VariantTintColor.B * 0.45f + 0.10f, 0.0f, 1.0f),
            1.0f);
        BaseRimStrength = 0.14f;
    }
    else
    {
        /* Neutral warm dungeon rim for uncolored natural creatures/townsfolk so ASCII colors never bleed */
        BaseRimColor = FLinearColor(0.24f, 0.21f, 0.18f, 1.0f);
        BaseRimStrength = 0.08f;
    }

    if (bUsingCustomVisual)
    {
        UMeshComponent* ActiveMesh = bUsingSkeletalVisual
            ? static_cast<UMeshComponent*>(SkeletalMeshComp.Get())
            : static_cast<UMeshComponent*>(CustomStaticMeshComp.Get());
        if (ActiveMesh)
        {
            const FVector BaseScale = bUsingSkeletalVisual ? BaseSkeletalScale : BaseCustomScale;
            ActiveMesh->SetRelativeScale3D(BaseScale * VariantScaleMul);
            RefreshContactShadowSize();

            if (VariantDynamicMaterials.Num() == 0)
            {
                const int32 NumMats = ActiveMesh->GetNumMaterials();
                for (int32 SlotIdx = 0; SlotIdx < NumMats; ++SlotIdx)
                {
                    if (UMaterialInstanceDynamic* DMI = ActiveMesh->CreateAndSetMaterialInstanceDynamic(SlotIdx))
                    {
                        VariantDynamicMaterials.Add(DMI);
                    }
                }
            }

            const float TintAmt = bVariantHasTint ? (bAttrClear ? 0.62f : 0.96f) : 0.0f;
            const bool bRootedFlora = bStationaryFloraSpecies || Lower.Contains(TEXT("mold")) ||
                Lower.Contains(TEXT("mushroom")) || Lower.Contains(TEXT("shrieker")) || Lower.Contains(TEXT("statue"));
            const float VertexAnimAmp = bStatusHeld ? 0.0f
                : (bStatusAsleep
                    ? (bUsingSkeletalVisual ? 0.35f : 0.65f)
                    : (bUsingSkeletalVisual ? 0.60f : (bRootedFlora ? 1.15f : 2.65f)));
            const float VertexWingAmp = (!bUsingSkeletalVisual && bWingedSpecies && !bStatusAsleep && !bStatusHeld)
                ? 9.5f : 0.0f;
            const float VertexSlitherAmp = (!bUsingSkeletalVisual && !bStatusAsleep && !bStatusHeld)
                ? (bSlitherSpecies ? 8.5f : (bRootedFlora ? 2.4f : 0.0f)) : 0.0f;
            const float VertexAnimSpeed = bStatusAsleep ? 0.18f
                : (bWingedSpecies ? 0.72f : (bSlitherSpecies ? 0.54f : (bFloatingSpecies ? 0.48f : 0.36f)));
            const float VertexAnimPhase = AnimPhaseOffset / 6.283185f;
            FVector InitFwd = GetActorForwardVector().GetSafeNormal2D();
            if (InitFwd.IsNearlyZero()) InitFwd = FVector(1.0f, 0.0f, 0.0f);
            const float MeshHeightCm = FMath::Max(CachedMeshTopZ, 50.0f);
            const FLinearColor InitFacing(InitFwd.X, InitFwd.Y, MeshHeightCm, 0.0f);

            for (UMaterialInstanceDynamic* DMI : VariantDynamicMaterials)
            {
                if (!DMI) continue;
                DMI->SetVectorParameterValue(TEXT("VariantTint"), VariantTintColor);
                DMI->SetScalarParameterValue(TEXT("TintStrength"), TintAmt);
                DMI->SetVectorParameterValue(TEXT("RimColor"), BaseRimColor);
                DMI->SetScalarParameterValue(TEXT("RimStrength"), BaseRimStrength);
                DMI->SetVectorParameterValue(TEXT("AnimFacing"), InitFacing);
                DMI->SetScalarParameterValue(TEXT("AnimAmp"), VertexAnimAmp);
                DMI->SetScalarParameterValue(TEXT("AnimWingAmp"), VertexWingAmp);
                DMI->SetScalarParameterValue(TEXT("AnimSpeed"), VertexAnimSpeed);
                DMI->SetScalarParameterValue(TEXT("AnimPhase"), VertexAnimPhase);
                DMI->SetScalarParameterValue(TEXT("AnimStridePhase"), 0.0f);
                DMI->SetScalarParameterValue(TEXT("AnimStrideAmp"), 0.0f);
                DMI->SetScalarParameterValue(TEXT("AnimSlitherAmp"), VertexSlitherAmp);
                DMI->SetScalarParameterValue(TEXT("AnimAttackPulse"), 0.0f);
            }
            bHasSentAnimFacing = true;
            LastAnimFacingSent = FVector(InitFwd.X, InitFwd.Y, MeshHeightCm);
            LastAnimStridePhaseSent = 0.0f;
            LastAnimStrideAmpSent = 0.0f;
            LastAnimSlitherAmpSent = VertexSlitherAmp;
            LastAnimWingAmpSent = VertexWingAmp;
            LastAnimAttackSent = 0.0f;
        }
        else
        {
            RefreshContactShadowSize();
        }
        ConfigureCreatureAccessory(Lower);
    }
    else if (bVariantHasTint && CreatureMaterial)
    {
        BaseColor = VariantTintColor;
        CreatureMaterial->SetVectorParameterValue(TEXT("Color"), BaseColor);
    }

    RefreshTickState();
}

void AABFPCreatureActor::ConfigureCreatureAccessory(const FString& LowerName)
{
    uint8 DesiredKind = 0;
    if (bUsingCustomVisual && !bDying && bIsUniqueBoss)
    {
        const bool bHasSculptedCrown = ContainsWholeWord(LowerName, TEXT("morgoth")) || ContainsWholeWord(LowerName, TEXT("sauron")) ||
            ContainsWholeWord(LowerName, TEXT("archlich")) || ContainsWholeWord(LowerName, TEXT("witch-king")) ||
            LowerName.Contains(TEXT("nazg")) || ContainsWholeWord(LowerName, TEXT("ringwraith"));
        if (!bHasSculptedCrown)
        {
            DesiredKind = 1; /* Radiant golden boss halo crown strictly for unique bosses without sculpted crowns */
        }
    }

    AccessoryKind = DesiredKind;
    if (AccessoryKind == 0)
    {
        if (AccessoryRoot) AccessoryRoot->SetVisibility(false, true);
        return;
    }
    if (!GetWorld() || !CachedBasicMat || !CachedCylinderMesh || !CachedConeMesh)
    {
        return;
    }

    if (!AccessoryRoot)
    {
        AccessoryRoot = NewObject<USceneComponent>(this, TEXT("AccessoryRoot"));
        AccessoryRoot->SetupAttachment(SceneRoot);
        AccessoryRoot->RegisterComponent();
    }
    if (!AccessoryMat)
    {
        AccessoryMat = UMaterialInstanceDynamic::Create(CachedBasicMat.Get(), this);
    }

    while (AccessoryParts.Num() < 4)
    {
        UStaticMeshComponent* AccPart = NewObject<UStaticMeshComponent>(this);
        AccPart->SetupAttachment(AccessoryRoot);
        AccPart->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        AccPart->SetGenerateOverlapEvents(false);
        AccPart->SetCanEverAffectNavigation(false);
        AccPart->SetCastShadow(false);
        if (AccessoryMat) AccPart->SetMaterial(0, AccessoryMat.Get());
        AccPart->RegisterComponent();
        AccessoryParts.Add(AccPart);
    }

    /* Floating 3-spike radiant gold crown/halo centered cleanly above the unique boss's head. */
    BaseAccessoryLocation = FVector(0.0f, 0.0f, CachedMeshTopZ + 11.0f);
    if (AccessoryMat) AccessoryMat->SetVectorParameterValue(TEXT("Color"), FLinearColor(1.0f, 0.80f, 0.22f));
    AccessoryParts[0]->SetStaticMesh(CachedCylinderMesh.Get());
    AccessoryParts[0]->SetRelativeLocation(FVector::ZeroVector);
    AccessoryParts[0]->SetRelativeRotation(FRotator::ZeroRotator);
    AccessoryParts[0]->SetRelativeScale3D(FVector(0.38f, 0.38f, 0.045f));
    AccessoryParts[0]->SetVisibility(true);
    for (int32 SpIdx = 0; SpIdx < 3; ++SpIdx)
    {
        const float Ang = static_cast<float>(SpIdx) * (2.0f * PI / 3.0f);
        UStaticMeshComponent* Spike = AccessoryParts[SpIdx + 1];
        Spike->SetStaticMesh(CachedConeMesh.Get());
        Spike->SetRelativeLocation(FVector(FMath::Cos(Ang) * 16.0f, FMath::Sin(Ang) * 16.0f, 9.0f));
        Spike->SetRelativeRotation(FRotator::ZeroRotator);
        Spike->SetRelativeScale3D(FVector(0.075f, 0.075f, 0.14f));
        Spike->SetVisibility(true);
    }

    AccessoryRoot->SetRelativeLocation(BaseAccessoryLocation);
    AccessoryRoot->SetRelativeRotation(FRotator::ZeroRotator);
    AccessoryRoot->SetVisibility(true, false);
}

void AABFPCreatureActor::SetCreatureAppearance(const FString& Name, int32 KindId)
{
    if (CreatureName == Name && CreatureKindId == KindId) return;
    CreatureName = Name;
    CreatureKindId = KindId;

    const FString Lower = Name.ToLower();
    bFloatingSpecies = ContainsWholeWord(Lower, TEXT("eye")) || Lower.Contains(TEXT("eyeball")) ||
        Lower.Contains(TEXT("beholder")) || Lower.Contains(TEXT("spectator")) ||
        Lower.Contains(TEXT("gauth")) || ContainsWholeWord(Lower, TEXT("bat")) ||
        Lower.Contains(TEXT("doombat")) || Lower.Contains(TEXT("ghost")) ||
        Lower.Contains(TEXT("wraith")) || Lower.Contains(TEXT("phantom")) ||
        Lower.Contains(TEXT("spirit")) || Lower.Contains(TEXT("spectre")) ||
        ContainsWholeWord(Lower, TEXT("soul")) || ContainsWholeWord(Lower, TEXT("shade")) ||
        Lower.Contains(TEXT("dread")) || Lower.Contains(TEXT("poltergeist")) ||
        Lower.Contains(TEXT("shadow")) || Lower.Contains(TEXT("banshee")) ||
        Lower.Contains(TEXT("wisp")) || Lower.Contains(TEXT("phoenix")) ||
        Lower.Contains(TEXT("wyvern")) || Lower.Contains(TEXT("wyrm")) ||
        Lower.Contains(TEXT("drake")) || Lower.Contains(TEXT("dragon")) ||
        (Lower.Contains(TEXT("draco")) && !Lower.Contains(TEXT("quylthulg"))) ||
        Lower.Contains(TEXT("smaug")) || Lower.Contains(TEXT("ancalagon")) ||
        Lower.Contains(TEXT("scatha")) || Lower.Contains(TEXT("kavlax")) ||
        Lower.Contains(TEXT("glaurung")) || Lower.Contains(TEXT("itangast")) ||
        Lower.Contains(TEXT("jabberwock")) || Lower.Contains(TEXT("tarrasque")) ||
        Lower.Contains(TEXT("dragon fly")) || Lower.Contains(TEXT("neekerbreeker")) ||
        Lower.Contains(TEXT("hornet")) || Lower.Contains(TEXT("vortex")) ||
        Lower.Contains(TEXT("elemental")) || Lower.Contains(TEXT("stalker")) ||
        Lower.Contains(TEXT("ariel")) || Lower.Contains(TEXT("quaker")) ||
        Lower.Contains(TEXT("vargo")) || Lower.Contains(TEXT("waldern")) ||
        Lower.Contains(TEXT("storm")) || Lower.Contains(TEXT("maelstrom")) ||
        Lower.Contains(TEXT("raven")) || Lower.Contains(TEXT("eagle")) ||
        Lower.Contains(TEXT("craban")) || ContainsWholeWord(Lower, TEXT("roc")) ||
        Lower.Contains(TEXT("winged")) || ContainsWholeWord(Lower, TEXT("bird")) ||
        ContainsWholeWord(Lower, TEXT("crow")) || ContainsWholeWord(Lower, TEXT("hawk")) ||
        Lower.Contains(TEXT("falcon")) || ContainsWholeWord(Lower, TEXT("owl")) ||
        Lower.Contains(TEXT("sparrow")) || Lower.Contains(TEXT("pigeon")) ||
        Lower.Contains(TEXT("woodpecker")) || Lower.Contains(TEXT("harpy")) ||
        Lower.Contains(TEXT("siren")) || Lower.Contains(TEXT("erinys")) ||
        Lower.Contains(TEXT("griffin")) || Lower.Contains(TEXT("griffon")) ||
        Lower.Contains(TEXT("hippogriff")) || Lower.Contains(TEXT("manticore")) ||
        Lower.Contains(TEXT("chimaera")) || Lower.Contains(TEXT("gorgimaera")) ||
        Lower.Contains(TEXT("vrock")) || Lower.Contains(TEXT("pazuzu")) ||
        Lower.Contains(TEXT("wasp")) || ContainsWholeWord(Lower, TEXT("bee")) ||
        Lower.Contains(TEXT("mosquito")) || Lower.Contains(TEXT("butterfly")) ||
        ContainsWholeWord(Lower, TEXT("moth")) || Lower.Contains(TEXT("dragonfly")) ||
        Lower.Contains(TEXT("bluebottle")) || Lower.Contains(TEXT("flies")) ||
        Lower.Contains(TEXT("fruit fly")) || Lower.Contains(TEXT("hummerhorn")) ||
        Lower.Contains(TEXT("midge")) || Lower.Contains(TEXT("gnat")) ||
        ContainsWholeWord(Lower, TEXT("imp")) || Lower.Contains(TEXT("quasit")) ||
        Lower.Contains(TEXT("mephit")) || Lower.Contains(TEXT("homunculus")) ||
        Lower.Contains(TEXT("angel")) || Lower.Contains(TEXT("seraph")) ||
        ContainsWholeWord(Lower, TEXT("maia")) || Lower.Contains(TEXT("sylph")) ||
        Lower.Contains(TEXT("fairy")) || Lower.Contains(TEXT("pixie")) ||
        Lower.Contains(TEXT("gargoyle"));
    bWingedSpecies = ContainsWholeWord(Lower, TEXT("bat")) || Lower.Contains(TEXT("doombat")) ||
        Lower.Contains(TEXT("dragon")) || Lower.Contains(TEXT("dragon fly")) ||
        Lower.Contains(TEXT("drake")) ||
        (Lower.Contains(TEXT("draco")) && !Lower.Contains(TEXT("quylthulg"))) ||
        Lower.Contains(TEXT("wyrm")) || Lower.Contains(TEXT("wyvern")) ||
        Lower.Contains(TEXT("smaug")) || Lower.Contains(TEXT("ancalagon")) ||
        Lower.Contains(TEXT("scatha")) || Lower.Contains(TEXT("kavlax")) ||
        Lower.Contains(TEXT("glaurung")) || Lower.Contains(TEXT("itangast")) ||
        Lower.Contains(TEXT("jabberwock")) || Lower.Contains(TEXT("tarrasque")) ||
        Lower.Contains(TEXT("balrog")) || Lower.Contains(TEXT("eagle")) ||
        Lower.Contains(TEXT("raven")) || Lower.Contains(TEXT("craban")) ||
        ContainsWholeWord(Lower, TEXT("roc")) || Lower.Contains(TEXT("winged")) ||
        ContainsWholeWord(Lower, TEXT("bird")) || ContainsWholeWord(Lower, TEXT("crow")) ||
        ContainsWholeWord(Lower, TEXT("hawk")) || Lower.Contains(TEXT("falcon")) ||
        ContainsWholeWord(Lower, TEXT("owl")) || Lower.Contains(TEXT("harpy")) ||
        Lower.Contains(TEXT("siren")) || Lower.Contains(TEXT("erinys")) ||
        Lower.Contains(TEXT("griffin")) || Lower.Contains(TEXT("griffon")) ||
        Lower.Contains(TEXT("hippogriff")) || Lower.Contains(TEXT("manticore")) ||
        Lower.Contains(TEXT("chimaera")) || Lower.Contains(TEXT("gorgimaera")) ||
        Lower.Contains(TEXT("vrock")) || Lower.Contains(TEXT("pazuzu")) ||
        Lower.Contains(TEXT("pit fiend")) || Lower.Contains(TEXT("glabrezu")) ||
        Lower.Contains(TEXT("nalfeshnee")) || Lower.Contains(TEXT("hezrou")) ||
        Lower.Contains(TEXT("osyluth")) || Lower.Contains(TEXT("horned reaper")) ||
        Lower.Contains(TEXT("greater demon")) || Lower.Contains(TEXT("major demon")) ||
        Lower.Contains(TEXT("demon lord")) ||
        Lower.Contains(TEXT("neekerbreeker")) || Lower.Contains(TEXT("wasp")) ||
        ContainsWholeWord(Lower, TEXT("bee")) || Lower.Contains(TEXT("hornet")) ||
        Lower.Contains(TEXT("mosquito")) || ContainsWholeWord(Lower, TEXT("moth")) ||
        Lower.Contains(TEXT("dragonfly")) || Lower.Contains(TEXT("flies")) ||
        Lower.Contains(TEXT("fruit fly")) || Lower.Contains(TEXT("butterfly")) ||
        Lower.Contains(TEXT("hummerhorn")) || Lower.Contains(TEXT("phoenix")) ||
        ContainsWholeWord(Lower, TEXT("imp")) || Lower.Contains(TEXT("angel")) ||
        Lower.Contains(TEXT("seraph")) || ContainsWholeWord(Lower, TEXT("maia")) ||
        Lower.Contains(TEXT("gargoyle")) || Lower.Contains(TEXT("fairy")) ||
        Lower.Contains(TEXT("pixie"));
    bSlitherSpecies = Lower.Contains(TEXT("snake")) || Lower.Contains(TEXT("cobra")) ||
        Lower.Contains(TEXT("viper")) || Lower.Contains(TEXT("mamba")) ||
        Lower.Contains(TEXT("rattlesnake")) || Lower.Contains(TEXT("python")) ||
        Lower.Contains(TEXT("serpent")) || Lower.Contains(TEXT("crawler")) ||
        Lower.Contains(TEXT("wereworm")) || Lower.Contains(TEXT("gorgon")) ||
        Lower.Contains(TEXT("kavlax")) || Lower.Contains(TEXT("dracolisk")) ||
        ContainsWholeWord(Lower, TEXT("adder")) || ContainsWholeWord(Lower, TEXT("asp")) ||
        Lower.Contains(TEXT("anaconda")) || ContainsWholeWord(Lower, TEXT("worm")) ||
        ContainsWholeWord(Lower, TEXT("worms")) || ContainsWholeWord(Lower, TEXT("eel")) ||
        Lower.Contains(TEXT("hydra")) || Lower.Contains(TEXT("kraken")) ||
        ContainsWholeWord(Lower, TEXT("naga")) || Lower.Contains(TEXT("ooze")) ||
        Lower.Contains(TEXT("jelly")) || Lower.Contains(TEXT("slime")) ||
        Lower.Contains(TEXT("icky")) || Lower.Contains(TEXT("pudding")) ||
        Lower.Contains(TEXT("cube")) || Lower.Contains(TEXT("blob")) ||
        Lower.Contains(TEXT("amoeba")) || Lower.Contains(TEXT("shoggoth")) ||
        Lower.Contains(TEXT("leech")) || Lower.Contains(TEXT("centipede")) ||
        Lower.Contains(TEXT("vortex")) || Lower.Contains(TEXT("elemental")) ||
        Lower.Contains(TEXT("stalker")) || Lower.Contains(TEXT("storm")) ||
        Lower.Contains(TEXT("maelstrom")) || Lower.Contains(TEXT("ariel")) ||
        Lower.Contains(TEXT("quaker")) || Lower.Contains(TEXT("vargo")) ||
        Lower.Contains(TEXT("waldern")) || ContainsWholeWord(Lower, TEXT("eye")) ||
        Lower.Contains(TEXT("eyeball")) || Lower.Contains(TEXT("beholder")) ||
        Lower.Contains(TEXT("spectator")) || Lower.Contains(TEXT("gauth")) ||
        Lower.Contains(TEXT("tentacle"));
    bStationaryFloraSpecies = Lower.Contains(TEXT("mold")) || Lower.Contains(TEXT("mushroom")) ||
        Lower.Contains(TEXT("shrieker")) || Lower.Contains(TEXT("spore")) ||
        Lower.Contains(TEXT("quylthulg")) || Lower.Contains(TEXT("statue"));
    bHoppingSpecies = Lower.Contains(TEXT("frog")) || Lower.Contains(TEXT("toad")) ||
        ContainsWholeWord(Lower, TEXT("flea")) || Lower.Contains(TEXT("rabbit")) ||
        ContainsWholeWord(Lower, TEXT("hare"));
    bScuttlingSpecies = Lower.Contains(TEXT("spider")) || Lower.Contains(TEXT("scorpion")) ||
        Lower.Contains(TEXT("ungoliant")) || Lower.Contains(TEXT("shelob")) ||
        Lower.Contains(TEXT("carrion crawler")) || ContainsWholeWord(Lower, TEXT("ant")) ||
        ContainsWholeWord(Lower, TEXT("ants")) || Lower.Contains(TEXT("centipede")) ||
        Lower.Contains(TEXT("millipede")) || Lower.Contains(TEXT("louse")) ||
        Lower.Contains(TEXT("lice")) || Lower.Contains(TEXT("beetle")) ||
        Lower.Contains(TEXT("scarab")) || ContainsWholeWord(Lower, TEXT("tick")) ||
        ContainsWholeWord(Lower, TEXT("flea")) || ContainsWholeWord(Lower, TEXT("crab")) ||
        Lower.Contains(TEXT("roach")) || Lower.Contains(TEXT("tarantula"));
    const bool bFlipBellyUp = Lower.Contains(TEXT("spider")) || Lower.Contains(TEXT("beetle")) ||
        Lower.Contains(TEXT("scorpion")) || Lower.Contains(TEXT("ungoliant")) ||
        Lower.Contains(TEXT("shelob")) || Lower.Contains(TEXT("tarantula")) ||
        Lower.Contains(TEXT("carrion crawler")) ||
        ContainsWholeWord(Lower, TEXT("ant")) || ContainsWholeWord(Lower, TEXT("ants")) ||
        Lower.Contains(TEXT("centipede")) || Lower.Contains(TEXT("millipede")) ||
        Lower.Contains(TEXT("louse")) || Lower.Contains(TEXT("lice")) ||
        ContainsWholeWord(Lower, TEXT("tick")) || ContainsWholeWord(Lower, TEXT("flea")) ||
        ContainsWholeWord(Lower, TEXT("crab")) || ContainsWholeWord(Lower, TEXT("eye")) ||
        Lower.Contains(TEXT("eyeball")) || Lower.Contains(TEXT("beholder")) ||
        Lower.Contains(TEXT("spectator")) || Lower.Contains(TEXT("gauth")) ||
        ContainsWholeWord(Lower, TEXT("bat")) || Lower.Contains(TEXT("doombat")) ||
        Lower.Contains(TEXT("wasp")) || Lower.Contains(TEXT("hornet")) ||
        ContainsWholeWord(Lower, TEXT("bee")) || ContainsWholeWord(Lower, TEXT("fly")) ||
        Lower.Contains(TEXT("flies")) || Lower.Contains(TEXT("dragonfly")) ||
        Lower.Contains(TEXT("neekerbreeker")) || Lower.Contains(TEXT("hummerhorn")) ||
        ContainsWholeWord(Lower, TEXT("moth")) || Lower.Contains(TEXT("slime")) ||
        Lower.Contains(TEXT("jelly")) || Lower.Contains(TEXT("ooze")) ||
        Lower.Contains(TEXT("icky")) || Lower.Contains(TEXT("cube")) ||
        Lower.Contains(TEXT("mold")) || Lower.Contains(TEXT("mushroom"));
    const bool bSideRollBeast = Lower.Contains(TEXT("wolf")) || Lower.Contains(TEXT("hound")) ||
        Lower.Contains(TEXT("warg")) || Lower.Contains(TEXT("carcharoth")) ||
        Lower.Contains(TEXT("draugluin")) || Lower.Contains(TEXT("huan")) ||
        (ContainsWholeWord(Lower, TEXT("dog")) && !Lower.Contains(TEXT("dwar"))) ||
        Lower.Contains(TEXT("jackal")) || ContainsWholeWord(Lower, TEXT("fox")) ||
        ContainsWholeWord(Lower, TEXT("cat")) || Lower.Contains(TEXT("tevildo")) ||
        Lower.Contains(TEXT("displacer beast")) || Lower.Contains(TEXT("tiger")) ||
        ContainsWholeWord(Lower, TEXT("lion")) || Lower.Contains(TEXT("panther")) ||
        ContainsWholeWord(Lower, TEXT("bear")) || Lower.Contains(TEXT("werebear")) ||
        Lower.Contains(TEXT("beorn")) || ContainsWholeWord(Lower, TEXT("rat")) ||
        Lower.Contains(TEXT("wererat")) || Lower.Contains(TEXT("mouse")) ||
        Lower.Contains(TEXT("rodent")) || ContainsWholeWord(Lower, TEXT("boar")) ||
        ContainsWholeWord(Lower, TEXT("bull")) || Lower.Contains(TEXT("auroch")) ||
        Lower.Contains(TEXT("catoblepas")) || Lower.Contains(TEXT("mumak")) ||
        Lower.Contains(TEXT("mûmak")) || Lower.Contains(TEXT("night mare")) ||
        Lower.Contains(TEXT("dragon")) || Lower.Contains(TEXT("drake")) ||
        (Lower.Contains(TEXT("draco")) && !Lower.Contains(TEXT("quylthulg"))) ||
        Lower.Contains(TEXT("wyrm")) || Lower.Contains(TEXT("wyvern")) ||
        Lower.Contains(TEXT("smaug")) || Lower.Contains(TEXT("ancalagon")) ||
        Lower.Contains(TEXT("scatha")) || Lower.Contains(TEXT("kavlax")) ||
        Lower.Contains(TEXT("glaurung")) || Lower.Contains(TEXT("itangast")) ||
        Lower.Contains(TEXT("jabberwock")) || Lower.Contains(TEXT("winged horror")) ||
        Lower.Contains(TEXT("tarrasque")) || Lower.Contains(TEXT("basilisk")) ||
        Lower.Contains(TEXT("hydra")) || Lower.Contains(TEXT("snake")) ||
        Lower.Contains(TEXT("serpent")) || Lower.Contains(TEXT("nightcrawler")) ||
        Lower.Contains(TEXT("wereworm")) || Lower.Contains(TEXT("cobra")) ||
        Lower.Contains(TEXT("viper")) || Lower.Contains(TEXT("mamba")) ||
        Lower.Contains(TEXT("rattlesnake")) || Lower.Contains(TEXT("python")) ||
        ContainsWholeWord(Lower, TEXT("adder")) || ContainsWholeWord(Lower, TEXT("worm")) ||
        ContainsWholeWord(Lower, TEXT("worms")) || Lower.Contains(TEXT("lizard")) ||
        Lower.Contains(TEXT("salamander")) || Lower.Contains(TEXT("reptile")) ||
        Lower.Contains(TEXT("frog")) || Lower.Contains(TEXT("toad")) ||
        Lower.Contains(TEXT("griffin")) || Lower.Contains(TEXT("griffon")) ||
        Lower.Contains(TEXT("hippogriff")) || Lower.Contains(TEXT("manticore")) ||
        Lower.Contains(TEXT("chimaera")) || Lower.Contains(TEXT("gorgimaera")) ||
        ContainsWholeWord(Lower, TEXT("bird")) || Lower.Contains(TEXT("eagle")) ||
        Lower.Contains(TEXT("raven")) || Lower.Contains(TEXT("craban")) ||
        ContainsWholeWord(Lower, TEXT("crow"));
    DeathFallStyle = bFlipBellyUp ? 2 : (bSideRollBeast ? 1 : 0);
    RefreshContactShadowSize();
    RefreshTickState();

    if (bUsingCustomVisual) return;
    EnsureProceduralParts();

    const bool bDragon = Lower.Contains(TEXT("dragon")) || Lower.Contains(TEXT("wyrm"));
    const bool bSerpent = Lower.Contains(TEXT("snake")) ||
        Lower.Contains(TEXT("worm")) || Lower.Contains(TEXT("naga"));
    const bool bUndead = Lower.Contains(TEXT("skeleton")) ||
        Lower.Contains(TEXT("zombie")) || Lower.Contains(TEXT("wraith")) ||
        Lower.Contains(TEXT("ghost"));
    const bool bBrute = Lower.Contains(TEXT("troll")) ||
        Lower.Contains(TEXT("ogre")) || Lower.Contains(TEXT("giant"));
    const bool bDemon = Lower.Contains(TEXT("demon")) ||
        Lower.Contains(TEXT("devil"));

    BaseColor = bDragon ? FLinearColor(0.42f, 0.075f, 0.045f) :
        bSerpent ? FLinearColor(0.12f, 0.38f, 0.16f) :
        bUndead ? FLinearColor(0.48f, 0.58f, 0.66f) :
        bDemon ? FLinearColor(0.38f, 0.055f, 0.045f) :
        bBrute ? FLinearColor(0.30f, 0.34f, 0.12f) :
        Lower.Contains(TEXT("kobold")) || Lower.Contains(TEXT("goblin")) ?
            FLinearColor(0.20f, 0.34f, 0.12f) :
            FLinearColor(0.34f, 0.25f, 0.16f);

    const float KindTint = static_cast<float>(FMath::Abs(KindId) % 5) * 0.018f;
    BaseColor.R = FMath::Clamp(BaseColor.R + KindTint, 0.0f, 1.0f);
    BaseColor.G = FMath::Clamp(BaseColor.G + KindTint * 0.5f, 0.0f, 1.0f);

    if (CreatureMaterial)
        CreatureMaterial->SetVectorParameterValue(TEXT("Color"), BaseColor);

    const FVector BodyScale = bSerpent ? FVector(0.82f, 0.25f, 0.24f) :
        bDragon ? FVector(0.78f, 0.68f, 0.66f) :
        bBrute ? FVector(0.72f, 0.68f, 0.88f) :
        FVector(0.48f, 0.38f, 0.66f);
    BaseBodyScale = BodyScale;
    BaseBodyLocation = bSerpent ? FVector(0, 0, 52) : FVector(0, 0, 105);
    BaseHeadScale = bDragon || bBrute ? FVector(0.40f, 0.38f, 0.40f) :
        FVector(0.30f, 0.29f, 0.32f);
    BaseHeadLocation = bSerpent ? FVector(65, 0, 66) : FVector(0, 0, 205);
    if (Body) {
        Body->SetRelativeScale3D(BaseBodyScale);
        Body->SetRelativeLocation(BaseBodyLocation);
    }
    if (Head) {
        Head->SetRelativeScale3D(BaseHeadScale);
        Head->SetRelativeLocation(BaseHeadLocation);
    }

    const bool bArmedShape = !bSerpent;
    if (LeftArm) LeftArm->SetVisibility(bArmedShape);
    if (RightArm) RightArm->SetVisibility(bArmedShape);
    if (LeftLeg) LeftLeg->SetVisibility(bArmedShape);
    if (RightLeg) RightLeg->SetVisibility(bArmedShape);
    if (Tail) Tail->SetVisibility(bSerpent || bDragon);
    if (LeftWing) LeftWing->SetVisibility(bDragon);
    if (RightWing) RightWing->SetVisibility(bDragon);
    if (LeftHorn) LeftHorn->SetVisibility(bDragon || bDemon);
    if (RightHorn) RightHorn->SetVisibility(bDragon || bDemon);
}

void AABFPCreatureActor::PlayHitReaction(int32 Damage)
{
    if (bDying) return;
    HitDuration = 0.28f;
    DamageFlashSeconds = HitDuration;
    HitRecoilSign = -HitRecoilSign;
    RefreshTickState();

    if (bUsingSkeletalVisual && SkeletalMeshComp)
    {
        if (ActiveHitMontage)
        {
            if (UAnimInstance* AnimInst = SkeletalMeshComp->GetAnimInstance())
            {
                AnimInst->Montage_Play(ActiveHitMontage);
            }
        }
        else if (ActiveHitAnim)
        {
            PlaySkeletalOneShot(ActiveHitAnim, 4, 0.28f, 0.44f);
        }
    }
    if (ActiveHitSound)
    {
        UGameplayStatics::PlaySoundAtLocation(this, ActiveHitSound, GetActorLocation());
    }
    OnCreatureDamaged(Damage, CurrentHitPoints, MaxHitPoints);
}

void AABFPCreatureActor::PlayAttackReaction()
{
    if (bDying) return;
    AttackDuration = 0.36f;
    AttackLungeSeconds = AttackDuration;
    if (bUsingSkeletalVisual && SkeletalMeshComp && ActiveAttackAnim)
    {
        PlaySkeletalOneShot(ActiveAttackAnim, 3, 0.36f, 0.62f);
    }
    RefreshTickState();
}

void AABFPCreatureActor::PlayDeathReaction()
{
    if (bDying) return;
    bDying = true;
    bDeathUsesSkeletalClip = false;
    DeathStartOffset = LastMotionOffset;
    DeathStartRotDelta = LastMotionRotDelta;
    if (AccessoryRoot) AccessoryRoot->SetVisibility(false, true);
    UpdateHealthBar();
    DeathSeconds = 0.0f;
    DeathDuration = 1.48f;
    if (bInterpolating)
    {
        bInterpolating = false;
        OnCreatureMovementChanged(false);
    }
    bTurning = false;
    WalkGraceSeconds = 0.0f;
    OneShotAnimRemaining = 0.0f;
    MoveStrideBlend = 0.0f;
    SetActorEnableCollision(false);

    /* Freeze all living GPU vertex motion channels so the fallen corpse lies completely still. */
    for (UMaterialInstanceDynamic* DMI : VariantDynamicMaterials)
    {
        if (!DMI) continue;
        DMI->SetScalarParameterValue(TEXT("AnimAmp"), 0.0f);
        DMI->SetScalarParameterValue(TEXT("AnimWingAmp"), 0.0f);
        DMI->SetScalarParameterValue(TEXT("AnimStrideAmp"), 0.0f);
        DMI->SetScalarParameterValue(TEXT("AnimSlitherAmp"), 0.0f);
        DMI->SetScalarParameterValue(TEXT("AnimAttackPulse"), 0.0f);
    }
    LastAnimStrideAmpSent = 0.0f;
    LastAnimSlitherAmpSent = 0.0f;
    LastAnimWingAmpSent = 0.0f;
    LastAnimAttackSent = 0.0f;

    if (bUsingSkeletalVisual && SkeletalMeshComp)
    {
        if (ActiveDeathMontage)
        {
            if (UAnimInstance* AnimInst = SkeletalMeshComp->GetAnimInstance())
            {
                const float PlayedDuration = AnimInst->Montage_Play(ActiveDeathMontage);
                if (PlayedDuration > 0.1f)
                {
                    bDeathUsesSkeletalClip = true;
                    DeathDuration = FMath::Max(PlayedDuration + 0.45f, 1.35f);
                }
            }
        }
        else if (!bUsingAnimBlueprint && ActiveDeathAnim)
        {
            SkeletalMeshComp->SetAnimationMode(EAnimationMode::AnimationSingleNode);
            SkeletalMeshComp->GlobalAnimRateScale = 1.0f;
            SkeletalMeshComp->PlayAnimation(ActiveDeathAnim, false);
            ActiveSkelAnimState = 5;
            bDeathUsesSkeletalClip = true;
            const float ClipLen = ActiveDeathAnim->GetPlayLength();
            DeathDuration = FMath::Max(((ClipLen > 0.12f) ? ClipLen : 0.90f) + 0.45f, 1.35f);
        }
    }

    if (ContactShadowComp)
    {
        ContactShadowComp->SetVisibility(bHasContactShadowMat && bUsingCustomVisual);
    }
    RefreshTickState();
    if (ActiveDeathSound)
    {
        UGameplayStatics::PlaySoundAtLocation(this, ActiveDeathSound, GetActorLocation());
    }
    OnCreatureDied();
}

void AABFPCreatureActor::SetTargetLocation(const FVector& Location,
    const FRotator& Rotation)
{
    TargetLocation = Location;
    TargetRotation = Rotation;
    const bool bWasMoving = bInterpolating;
    bInterpolating = FVector::DistSquared(GetActorLocation(), TargetLocation) > 4.0f;
    bTurning = FMath::Abs(FMath::FindDeltaAngleDegrees(GetActorRotation().Yaw, TargetRotation.Yaw)) > 0.75f;
    if (bInterpolating)
    {
        WalkGraceSeconds = 0.18f;
    }
    if (!bInterpolating && !bTurning)
    {
        SetActorRotation(TargetRotation);
    }
    if (bWasMoving != bInterpolating)
    {
        OnCreatureMovementChanged(bInterpolating);
    }
    RefreshTickState();
}

void AABFPCreatureActor::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    if (bDying)
    {
        DeathSeconds += DeltaSeconds;
        const float Alpha = FMath::Clamp(DeathSeconds / FMath::Max(0.1f, DeathDuration), 0.0f, 1.0f);

        if (bUsingCustomVisual)
        {
            UMeshComponent* ActiveMesh = bUsingSkeletalVisual
                ? static_cast<UMeshComponent*>(SkeletalMeshComp.Get())
                : static_cast<UMeshComponent*>(CustomStaticMeshComp.Get());
            const FVector BaseLoc = bUsingSkeletalVisual ? BaseSkeletalLocation : BaseCustomLocation;
            const FRotator BaseRot = bUsingSkeletalVisual ? BaseSkeletalRotation : BaseCustomRotation;
            const FVector BaseScale = (bUsingSkeletalVisual ? BaseSkeletalScale : BaseCustomScale) * VariantScaleMul;

            if (bDeathUsesSkeletalClip)
            {
                /* Hold the skeletal death pose cleanly on the stones, then gently dissolve at the tail end. */
                const float FadeT = FMath::Clamp((Alpha - 0.84f) / 0.16f, 0.0f, 1.0f);
                const float CorpseScale = FMath::Lerp(1.0f, 0.04f, FadeT * FadeT);
                if (ActiveMesh)
                {
                    const FVector AppliedScale = BaseScale * CorpseScale;
                    const float GroundAdjZ = ComputeGroundedScaleOffsetZ(
                        BaseLoc,
                        bUsingSkeletalVisual ? BaseSkeletalScale : BaseCustomScale,
                        VariantScaleMul.Z * CorpseScale);
                    ActiveMesh->SetRelativeScale3D(AppliedScale);
                    ActiveMesh->SetRelativeLocation(FVector(BaseLoc.X, BaseLoc.Y, BaseLoc.Z + GroundAdjZ));
                }
                if (ContactShadowComp && bHasContactShadowMat)
                {
                    const float ShScale = BaseShadowScale * (1.0f + FMath::Min(Alpha * 1.4f, 0.30f)) * CorpseScale;
                    ContactShadowComp->SetRelativeScale3D(FVector(ShScale, ShScale, 1.0f));
                }
            }
            else if (ActiveMesh)
            {
                /* 4-phase floor-safe physical topple/flip:
                   0.00..0.48 gravity-accelerated flip onto back/side/belly-up,
                   0.48..0.64 crisp floor-impact bounce & settle,
                   0.64..0.84 dramatic fallen rest beat ON TOP of the floor,
                   0.84..1.00 floor-anchored dissolve (always clamped strictly >= floor Z). */
                const float FallT = FMath::Clamp(Alpha / 0.48f, 0.0f, 1.0f);
                const float FallEase = FMath::Pow(FallT, 2.05f);

                float BounceZ = 0.0f;
                float BounceRock = 0.0f;
                if (Alpha > 0.48f && Alpha < 0.65f)
                {
                    const float BounceT = (Alpha - 0.48f) / 0.17f;
                    const float Env = FMath::Sin(BounceT * PI) * (1.0f - BounceT * 0.42f);
                    BounceZ = Env * 8.5f;
                    BounceRock = Env * 6.5f;
                }

                const float FadeT = FMath::Clamp((Alpha - 0.84f) / 0.16f, 0.0f, 1.0f);
                const float CorpseScale = FMath::Lerp(1.0f, 0.03f, FadeT * FadeT);
                const FVector AppliedScale = BaseScale * CorpseScale;

                FRotator TargetFallRot = FRotator::ZeroRotator;
                if (DeathFallStyle == 2)
                {
                    /* Spiders, insects, eyes, bats, slimes: dramatic flip over onto back/shell. */
                    TargetFallRot = FRotator(14.0f, DeathRollSign * 22.0f, DeathRollSign * (152.0f - BounceRock));
                }
                else if (DeathFallStyle == 1)
                {
                    /* Quadrupeds, hounds, beasts, dragons, serpents: roll cleanly onto side. */
                    TargetFallRot = FRotator(8.0f, DeathRollSign * 12.0f, DeathRollSign * (88.0f - BounceRock));
                }
                else
                {
                    /* Humanoids, undead, demons, orcs, brutes: stagger back and topple onto back. */
                    TargetFallRot = FRotator(88.0f - BounceRock, DeathRollSign * 14.0f, DeathRollSign * 10.0f);
                }

                const FRotator CurrentFallDelta(
                    FMath::Lerp(DeathStartRotDelta.Pitch, TargetFallRot.Pitch, FallEase),
                    FMath::Lerp(DeathStartRotDelta.Yaw, TargetFallRot.Yaw, FallEase),
                    FMath::Lerp(DeathStartRotDelta.Roll, TargetFallRot.Roll, FallEase));
                const FRotator ComposedRot = (CurrentFallDelta.Quaternion() * BaseRot.Quaternion()).Rotator();

                const float KnockFrac = FMath::Sqrt(FallT);
                const float KnockX = FMath::Lerp(DeathStartOffset.X, -30.0f, KnockFrac);
                const float KnockY = FMath::Lerp(DeathStartOffset.Y, DeathRollSign * 9.0f, KnockFrac);

                /* Floating/winged creatures drop cleanly from hover altitude onto the flagstones. */
                const float StartRelZ = BaseLoc.Z + DeathStartOffset.Z;
                const float GroundedBaseZ = (bFloatingSpecies || BaseLoc.Z > 18.0f) ? 0.0f : BaseLoc.Z;
                const float CurrentBaseZ = FMath::Lerp(StartRelZ, GroundedBaseZ, FallEase);

                /* Mathematical 8-corner AABB floor clamp: guarantees ZERO penetration into the floor! */
                const float FloorLiftZ = ComputeFloorSafeLiftZ(
                    ComposedRot, AppliedScale, FVector(0.0f, 0.0f, CurrentBaseZ), 2.0f);

                ActiveMesh->SetRelativeScale3D(AppliedScale);
                ActiveMesh->SetRelativeRotation(ComposedRot);
                ActiveMesh->SetRelativeLocation(FVector(
                    BaseLoc.X + KnockX,
                    BaseLoc.Y + KnockY,
                    CurrentBaseZ + FloorLiftZ + BounceZ));

                if (ContactShadowComp && bHasContactShadowMat)
                {
                    const float ElongX = BaseShadowScale * (1.0f + FallEase * ((DeathFallStyle == 0) ? 0.42f : 0.22f)) * CorpseScale;
                    const float ElongY = BaseShadowScale * (1.0f + FallEase * ((DeathFallStyle != 0) ? 0.42f : 0.18f)) * CorpseScale;
                    ContactShadowComp->SetRelativeLocation(FVector(KnockX * 0.55f, KnockY * 0.55f, 1.5f));
                    ContactShadowComp->SetRelativeScale3D(FVector(ElongX, ElongY, 1.0f));
                }
            }

            if (VariantDynamicMaterials.Num() > 0)
            {
                const float FlashOut = FMath::Max(0.0f, 1.0f - Alpha * 4.5f);
                const FLinearColor DeathRim = (FlashOut > 0.01f)
                    ? FLinearColor(1.0f, 0.18f, 0.08f, 1.0f)
                    : FLinearColor(0.04f, 0.03f, 0.03f, 1.0f);
                const float DeathRimStr = (FlashOut > 0.01f) ? (1.45f * FlashOut) : 0.0f;
                for (UMaterialInstanceDynamic* DMI : VariantDynamicMaterials)
                {
                    if (!DMI) continue;
                    DMI->SetVectorParameterValue(TEXT("RimColor"), DeathRim);
                    DMI->SetScalarParameterValue(TEXT("RimStrength"), DeathRimStr);
                }
            }
        }
        else
        {
            const float FallT = FMath::Clamp(Alpha / 0.55f, 0.0f, 1.0f);
            const float FallEase = FallT * FallT;
            const float FadeT = FMath::Clamp((Alpha - 0.80f) / 0.20f, 0.0f, 1.0f);
            const float RemainingScale = FMath::Lerp(1.0f, 0.05f, FadeT * FadeT);
            SetActorScale3D(FVector(RemainingScale, RemainingScale, RemainingScale));
            if (SceneRoot)
            {
                SceneRoot->SetRelativeRotation(FRotator(86.0f * FallEase, 0.0f, 0.0f));
            }
            if (CreatureMaterial)
            {
                CreatureMaterial->SetVectorParameterValue(TEXT("Color"),
                    FLinearColor::LerpUsingHSV(BaseColor, FLinearColor(0.015f, 0.012f, 0.01f), Alpha));
            }
        }

        if (DeathSeconds >= DeathDuration) Destroy();
        return;
    }

    Elapsed += DeltaSeconds;
    DamageFlashSeconds = FMath::Max(0.0f, DamageFlashSeconds - DeltaSeconds);
    AttackLungeSeconds = FMath::Max(0.0f, AttackLungeSeconds - DeltaSeconds);

    const FVector PrevActorLoc = GetActorLocation();
    const float PrevActorYaw = GetActorRotation().Yaw;
    float FrameDistMoved = 0.0f;
    float FrameYawDelta = 0.0f;

    if (bInterpolating || bTurning)
    {
        bool bStateChanged = false;
        if (bInterpolating)
        {
            const FVector CurrentLocation = FMath::VInterpTo(
                PrevActorLoc, TargetLocation, DeltaSeconds, 9.5f);
            FrameDistMoved = FVector::Dist2D(PrevActorLoc, CurrentLocation);
            SetActorLocation(CurrentLocation);
            if (FVector::DistSquared(CurrentLocation, TargetLocation) < 4.0f)
            {
                SetActorLocation(TargetLocation);
                bInterpolating = false;
                OnCreatureMovementChanged(false);
                bStateChanged = true;
            }
        }
        if (bTurning || bInterpolating)
        {
            const FRotator CurrentRotation = FMath::RInterpTo(
                GetActorRotation(), TargetRotation, DeltaSeconds, 11.5f);
            FrameYawDelta = FMath::FindDeltaAngleDegrees(PrevActorYaw, CurrentRotation.Yaw);
            SetActorRotation(CurrentRotation);
            if (FMath::Abs(FMath::FindDeltaAngleDegrees(CurrentRotation.Yaw, TargetRotation.Yaw)) < 0.75f)
            {
                SetActorRotation(TargetRotation);
                if (bTurning)
                {
                    bTurning = false;
                    bStateChanged = true;
                }
            }
        }
        if (bStateChanged)
        {
            RefreshTickState();
        }
    }

    /* Velocity-driven stride envelope + turn banking for fluid step/turn transitions. */
    const float TargetStrideBlend = (bInterpolating || WalkGraceSeconds > 0.04f) ? 1.0f : 0.0f;
    MoveStrideBlend = FMath::FInterpTo(
        MoveStrideBlend, TargetStrideBlend, DeltaSeconds, bInterpolating ? 14.0f : 7.5f);
    if (MoveStrideBlend < 0.002f) MoveStrideBlend = 0.0f;
    if (FrameDistMoved > 0.01f || bInterpolating)
    {
        StridePhase += FrameDistMoved * 0.025f + (bInterpolating ? DeltaSeconds * 3.2f : 0.0f);
    }
    const float SafeDt = FMath::Max(0.008f, DeltaSeconds);
    const float RawTurnBank = FMath::Clamp((FrameYawDelta / SafeDt) * 0.055f, -12.0f, 12.0f);
    SmoothedTurnBank = FMath::FInterpTo(SmoothedTurnBank, RawTurnBank, DeltaSeconds, 9.5f);
    if (FMath::Abs(SmoothedTurnBank) < 0.02f && !bTurning) SmoothedTurnBank = 0.0f;

    UpdateSkeletalAnimationState(DeltaSeconds);

    if (HealthBarRoot && HealthBarBg && HealthBarBg->IsVisible())
    {
        if (APlayerCameraManager* CamMgr = UGameplayStatics::GetPlayerCameraManager(this, 0))
        {
            const FVector ToCam = CamMgr->GetCameraLocation() - HealthBarRoot->GetComponentLocation();
            if (!ToCam.IsNearlyZero())
            {
                const FRotator BillboardRot(0.0f, ToCam.Rotation().Yaw, 0.0f);
                HealthBarRoot->SetWorldRotation(BillboardRot);
            }
        }
    }

    if (bUsingCustomVisual)
    {
        const float Phase = Elapsed + AnimPhaseOffset;
        const float HitNorm = FMath::Clamp(1.0f - (DamageFlashSeconds / FMath::Max(0.05f, HitDuration)), 0.0f, 1.0f);
        const float HitAlpha = (DamageFlashSeconds > 0.0f)
            ? (FMath::Sin(HitNorm * PI) * (1.0f - HitNorm * 0.25f))
            : 0.0f;

        FVector Offset = FVector::ZeroVector;
        FRotator RotDelta = FRotator::ZeroRotator;
        FVector ScaleMul = FVector::OneVector;

        /* 3-phase weighted strike animation: Telegraph Coil -> Explosive Strike Lunge -> Guard Recovery. */
        float VertexAttackPulse = 0.0f;
        if (AttackLungeSeconds > 0.0f)
        {
            const float AtkT = FMath::Clamp(1.0f - (AttackLungeSeconds / FMath::Max(0.05f, AttackDuration)), 0.0f, 1.0f);
            const float SkelAttackScale = (bUsingSkeletalVisual && ActiveAttackAnim) ? 0.38f : 1.0f;
            if (AtkT < 0.28f)
            {
                const float Coil = FMath::Sin((AtkT / 0.28f) * (PI * 0.5f));
                VertexAttackPulse = -0.35f * Coil;
                Offset.X -= Coil * 16.0f * SkelAttackScale;
                Offset.Z += Coil * 11.0f * SkelAttackScale;
                RotDelta.Pitch += Coil * 14.5f * SkelAttackScale;
                RotDelta.Yaw -= Coil * 9.0f * DeathRollSign * SkelAttackScale;
                ScaleMul.Z *= (1.0f - Coil * 0.045f * SkelAttackScale);
                ScaleMul.X *= (1.0f + Coil * 0.040f * SkelAttackScale);
            }
            else if (AtkT < 0.58f)
            {
                const float StrikeT = (AtkT - 0.28f) / 0.30f;
                const float Snap = FMath::Sin(StrikeT * PI * 0.5f);
                VertexAttackPulse = FMath::Lerp(-0.35f, 1.0f, Snap);
                const float ForwardX = FMath::Lerp(-16.0f, 56.0f, Snap);
                const float LiftZ = FMath::Lerp(11.0f, 5.0f, Snap);
                const float PitchDeg = FMath::Lerp(14.5f, -17.0f, Snap);
                const float YawDeg = FMath::Lerp(-9.0f, 13.0f, Snap) * DeathRollSign;
                Offset.X += ForwardX * SkelAttackScale;
                Offset.Z += LiftZ * SkelAttackScale;
                RotDelta.Pitch += PitchDeg * SkelAttackScale;
                RotDelta.Yaw += YawDeg * SkelAttackScale;
                ScaleMul.X *= (1.0f + Snap * 0.065f * SkelAttackScale);
                ScaleMul.Z *= (1.0f - Snap * 0.035f * SkelAttackScale);
            }
            else
            {
                const float RecT = (AtkT - 0.58f) / 0.42f;
                const float SmoothRec = 1.0f - (RecT * RecT * (3.0f - 2.0f * RecT));
                VertexAttackPulse = SmoothRec;
                Offset.X += 56.0f * SmoothRec * SkelAttackScale;
                Offset.Z += 5.0f * SmoothRec * SkelAttackScale;
                RotDelta.Pitch -= 17.0f * SmoothRec * SkelAttackScale;
                RotDelta.Yaw += 13.0f * DeathRollSign * SmoothRec * SkelAttackScale;
                ScaleMul.X *= (1.0f + 0.065f * SmoothRec * SkelAttackScale);
            }
        }

        /* Crisp directional hit stagger recoil. */
        if (HitAlpha > 0.001f)
        {
            Offset.X -= HitAlpha * 30.0f;
            Offset.Y += HitAlpha * 7.5f * HitRecoilSign;
            RotDelta.Pitch += HitAlpha * 17.5f;
            RotDelta.Roll += HitAlpha * 11.5f * HitRecoilSign;
            RotDelta.Yaw += HitAlpha * 10.0f * HitRecoilSign;
            const float Squash = 1.0f + HitAlpha * 0.085f;
            ScaleMul.X *= Squash;
            ScaleMul.Y *= Squash;
            ScaleMul.Z /= Squash;
        }

        /* Velocity-driven organic stride gait + turn banking (full articulation on static/merged,
           subtle weight reinforcement on skeletal creatures). */
        if (MoveStrideBlend > 0.002f || FMath::Abs(SmoothedTurnBank) > 0.05f)
        {
            const float GaitGain = (bUsingSkeletalVisual && ActiveWalkAnim) ? 0.18f : 1.0f;
            RotDelta.Roll += SmoothedTurnBank * (bFloatingSpecies ? 1.15f : 0.65f);
            RotDelta.Yaw += SmoothedTurnBank * 0.35f;

            if (MoveStrideBlend > 0.002f)
            {
                if (bFloatingSpecies)
                {
                    /* Gliding swoop forward into motion. */
                    RotDelta.Pitch -= MoveStrideBlend * 11.5f * GaitGain;
                    Offset.Z += FMath::Sin(StridePhase * 1.4f) * 8.5f * MoveStrideBlend;
                }
                else if (bHoppingSpecies)
                {
                    /* Springy parabolic leap for frogs, toads, and giant fleas. */
                    const float HopWave = FMath::Abs(FMath::Sin(StridePhase * 0.95f));
                    const float HopPitch = FMath::Cos(StridePhase * 0.95f) * 16.0f;
                    Offset.Z += HopWave * 30.0f * MoveStrideBlend * GaitGain;
                    RotDelta.Pitch += HopPitch * MoveStrideBlend * GaitGain;
                    const float HopStretch = (HopWave - 0.45f) * 0.14f * MoveStrideBlend * GaitGain;
                    ScaleMul.Z *= (1.0f + HopStretch);
                    ScaleMul.X *= (1.0f - HopStretch * 0.45f);
                    ScaleMul.Y *= (1.0f - HopStretch * 0.45f);
                }
                else if (bScuttlingSpecies)
                {
                    /* Rapid low-to-the-ground arthropod scuttle with crisp lateral skitter. */
                    const float SkitterSin = FMath::Sin(StridePhase * 2.35f);
                    const float SkitterCos = FMath::Cos(StridePhase * 2.35f);
                    Offset.Z += FMath::Abs(SkitterSin) * 4.5f * MoveStrideBlend * GaitGain;
                    Offset.Y += SkitterCos * 4.2f * MoveStrideBlend * GaitGain;
                    RotDelta.Roll += SkitterSin * 5.2f * MoveStrideBlend * GaitGain;
                    RotDelta.Yaw += SkitterCos * 6.8f * MoveStrideBlend * GaitGain;
                }
                else
                {
                    /* Crisp bipedal/quadrupedal step arc: push-off lift, hip weight roll, torso counter-twist. */
                    const float StepSin = FMath::Sin(StridePhase);
                    const float StepCos = FMath::Cos(StridePhase);
                    const float StepLift = FMath::Abs(StepSin) * 13.5f * MoveStrideBlend * GaitGain;
                    Offset.Z += StepLift;
                    RotDelta.Pitch -= MoveStrideBlend * 8.5f * GaitGain;
                    RotDelta.Roll += StepSin * 7.2f * MoveStrideBlend * GaitGain;
                    RotDelta.Yaw += StepCos * 5.8f * MoveStrideBlend * GaitGain;
                    const float StrideStretch = (FMath::Abs(StepSin) - 0.5f) * 0.055f * MoveStrideBlend * GaitGain;
                    ScaleMul.Z *= (1.0f + StrideStretch);
                    ScaleMul.X *= (1.0f - StrideStretch * 0.45f);
                    ScaleMul.Y *= (1.0f - StrideStretch * 0.45f);
                }
            }
        }

        /* Live monster status postures: asleep slouch, afraid tremble, confused dizzy sway, stunned stagger */
        if (bStatusAsleep)
        {
            const float SlowBreath = FMath::Sin(Phase * 0.95f);
            ScaleMul.Z *= (0.88f + SlowBreath * 0.020f);
            ScaleMul.X *= 1.05f;
            ScaleMul.Y *= 1.05f;
            RotDelta.Pitch += 4.5f + SlowBreath * 1.2f;
            if (bFloatingSpecies)
            {
                Offset.Z -= 18.0f + SlowBreath * 3.5f;
            }
        }
        else if (bIdleAnimActive)
        {
            if (bFloatingSpecies)
            {
                const float Hover = FMath::Sin(Phase * 2.6f) * 11.0f;
                Offset.Z += Hover;
                RotDelta.Roll += FMath::Sin(Phase * 1.4f) * 4.5f;
            }
            else if (!bUsingSkeletalVisual)
            {
                /* Multi-harmonic organic breathing + watchful weight shift on static/merged meshes. */
                const float IdleAtten = 1.0f - MoveStrideBlend * 0.75f;
                const float Breath = FMath::Sin(Phase * 2.2f);
                ScaleMul.Z *= (1.0f + Breath * 0.026f * IdleAtten);
                ScaleMul.X *= (1.0f - Breath * 0.011f * IdleAtten);
                ScaleMul.Y *= (1.0f - Breath * 0.011f * IdleAtten);
                RotDelta.Yaw += FMath::Sin(Phase * 0.95f) * 3.4f * IdleAtten;
                RotDelta.Roll += FMath::Sin(Phase * 1.35f) * 1.8f * IdleAtten;
            }
        }

        if (ContactShadowComp && bHasContactShadowMat)
        {
            const float ShadowPulse = BaseShadowScale * FMath::Clamp(1.0f - (Offset.Z / 125.0f), 0.70f, 1.12f);
            ContactShadowComp->SetRelativeLocation(FVector(Offset.X * 0.55f, Offset.Y * 0.55f, 1.5f));
            ContactShadowComp->SetRelativeScale3D(FVector(ShadowPulse, ShadowPulse, 1.0f));
        }

        if (bStatusConfused)
        {
            RotDelta.Roll += FMath::Sin(Phase * 4.2f) * 11.0f;
            RotDelta.Yaw += FMath::Cos(Phase * 2.8f) * 9.0f;
        }
        else if (bStatusStunned)
        {
            RotDelta.Pitch += FMath::Sin(Phase * 3.1f) * 8.0f;
            RotDelta.Roll += FMath::Cos(Phase * 2.4f) * 7.5f;
        }
        else if (bStatusAfraid)
        {
            RotDelta.Roll += FMath::Sin(Phase * 18.0f) * 3.6f;
        }

        LastMotionOffset = Offset;
        LastMotionRotDelta = RotDelta;

        if (bUsingSkeletalVisual && SkeletalMeshComp)
        {
            const FRotator ComposedRot = (RotDelta.Quaternion() * BaseSkeletalRotation.Quaternion()).Rotator();
            const FVector AppliedScale = BaseSkeletalScale * VariantScaleMul * ScaleMul;
            const float GroundAdjZ = ComputeGroundedScaleOffsetZ(
                BaseSkeletalLocation, BaseSkeletalScale, VariantScaleMul.Z * ScaleMul.Z);
            SkeletalMeshComp->SetRelativeLocation(BaseSkeletalLocation + Offset + FVector(0.0f, 0.0f, GroundAdjZ));
            SkeletalMeshComp->SetRelativeRotation(ComposedRot);
            SkeletalMeshComp->SetRelativeScale3D(AppliedScale);
        }
        else if (CustomStaticMeshComp)
        {
            const FRotator ComposedRot = (RotDelta.Quaternion() * BaseCustomRotation.Quaternion()).Rotator();
            const FVector AppliedScale = BaseCustomScale * VariantScaleMul * ScaleMul;
            const float GroundAdjZ = ComputeGroundedScaleOffsetZ(
                BaseCustomLocation, BaseCustomScale, VariantScaleMul.Z * ScaleMul.Z);
            CustomStaticMeshComp->SetRelativeLocation(BaseCustomLocation + Offset + FVector(0.0f, 0.0f, GroundAdjZ));
            CustomStaticMeshComp->SetRelativeRotation(ComposedRot);
            CustomStaticMeshComp->SetRelativeScale3D(AppliedScale);
        }

        /* Tier 2 GPU vertex-shader articulation for static meshes (zero-bone, dirty-gated DMI updates). */
        if (!bUsingSkeletalVisual && VariantDynamicMaterials.Num() > 0)
        {
            FVector CurFwd = GetActorForwardVector().GetSafeNormal2D();
            if (CurFwd.IsNearlyZero()) CurFwd = FVector(1.0f, 0.0f, 0.0f);
            const float CurMeshH = FMath::Max(CachedMeshTopZ, 50.0f);
            const FVector CurFacingVec(CurFwd.X, CurFwd.Y, CurMeshH);

            const bool bActiveMotion = !bStatusAsleep && !bStatusHeld;
            const float TargetGpuStrideAmp = (bActiveMotion && !bFloatingSpecies && !bSlitherSpecies && !bStationaryFloraSpecies)
                ? (15.0f * MoveStrideBlend)
                : 0.0f;
            const float TargetGpuStridePhase = FMath::Fmod(StridePhase / 6.283185f, 1.0f);
            const float TargetGpuAttack = bActiveMotion ? VertexAttackPulse : 0.0f;
            const float TargetGpuSlitherAmp = bActiveMotion
                ? (bSlitherSpecies
                    ? (8.5f + 7.5f * MoveStrideBlend + 5.0f * FMath::Max(0.0f, TargetGpuAttack))
                    : (bStationaryFloraSpecies ? 2.4f : 0.0f))
                : 0.0f;
            const float TargetGpuWingAmp = (bActiveMotion && bWingedSpecies)
                ? (9.5f + 7.5f * MoveStrideBlend + 6.5f * FMath::Max(0.0f, TargetGpuAttack))
                : 0.0f;

            const bool bFacingDirty = !bHasSentAnimFacing || !CurFacingVec.Equals(LastAnimFacingSent, 0.008f);
            const bool bStrideAmpDirty = FMath::Abs(TargetGpuStrideAmp - LastAnimStrideAmpSent) > 0.05f;
            const bool bStridePhaseDirty = (TargetGpuStrideAmp > 0.05f) &&
                (FMath::Abs(TargetGpuStridePhase - LastAnimStridePhaseSent) > 0.002f);
            const bool bSlitherDirty = FMath::Abs(TargetGpuSlitherAmp - LastAnimSlitherAmpSent) > 0.05f;
            const bool bWingDirty = FMath::Abs(TargetGpuWingAmp - LastAnimWingAmpSent) > 0.05f;
            const bool bAttackDirty = FMath::Abs(TargetGpuAttack - LastAnimAttackSent) > 0.005f;

            if (bFacingDirty || bStrideAmpDirty || bStridePhaseDirty || bSlitherDirty || bWingDirty || bAttackDirty)
            {
                const FLinearColor FacingVal(CurFacingVec.X, CurFacingVec.Y, CurFacingVec.Z, 0.0f);
                for (UMaterialInstanceDynamic* DMI : VariantDynamicMaterials)
                {
                    if (!DMI) continue;
                    if (bFacingDirty) DMI->SetVectorParameterValue(TEXT("AnimFacing"), FacingVal);
                    if (bStrideAmpDirty) DMI->SetScalarParameterValue(TEXT("AnimStrideAmp"), TargetGpuStrideAmp);
                    if (bStridePhaseDirty) DMI->SetScalarParameterValue(TEXT("AnimStridePhase"), TargetGpuStridePhase);
                    if (bSlitherDirty) DMI->SetScalarParameterValue(TEXT("AnimSlitherAmp"), TargetGpuSlitherAmp);
                    if (bWingDirty) DMI->SetScalarParameterValue(TEXT("AnimWingAmp"), TargetGpuWingAmp);
                    if (bAttackDirty) DMI->SetScalarParameterValue(TEXT("AnimAttackPulse"), TargetGpuAttack);
                }
                if (bFacingDirty)
                {
                    bHasSentAnimFacing = true;
                    LastAnimFacingSent = CurFacingVec;
                }
                if (bStrideAmpDirty) LastAnimStrideAmpSent = TargetGpuStrideAmp;
                if (bStridePhaseDirty) LastAnimStridePhaseSent = TargetGpuStridePhase;
                if (bSlitherDirty) LastAnimSlitherAmpSent = TargetGpuSlitherAmp;
                if (bWingDirty) LastAnimWingAmpSent = TargetGpuWingAmp;
                if (bAttackDirty) LastAnimAttackSent = TargetGpuAttack;
            }
        }

        const bool bHasStatusVisual = bStatusAsleep || bStatusAfraid || bStatusConfused || bStatusStunned || bStatusHeld;
        if (VariantDynamicMaterials.Num() > 0 &&
            (bAttrMulti || bAttrFlicker || bIsUniqueBoss || bHasStatusVisual || HitAlpha > 0.001f || bCustomRimDirty))
        {
            FLinearColor DynTint = VariantTintColor;
            FLinearColor DynRim = BaseRimColor;
            float DynRimStr = BaseRimStrength;

            if (bAttrMulti)
            {
                const uint8 HueByte = static_cast<uint8>(FMath::Fmod(Phase * 52.0f, 255.0f));
                DynTint = FLinearColor::MakeFromHSV8(HueByte, 232, 245);
                DynRim = DynTint * 1.25f;
                DynRimStr = 0.42f;
            }
            else if (bAttrFlicker || bIsUniqueBoss)
            {
                const float Pulse = 0.75f + 0.35f * FMath::Sin(Phase * (bAttrFlicker ? 6.5f : 2.6f));
                DynRimStr = BaseRimStrength * Pulse;
            }

            if (bStatusHeld)
            {
                DynRim = FLinearColor(0.28f, 0.88f, 1.0f, 1.0f);
                DynRimStr = FMath::Max(DynRimStr, 0.82f);
                bCustomRimDirty = true;
            }
            else if (bStatusConfused)
            {
                DynRim = FLinearColor(0.84f, 0.32f, 1.0f, 1.0f);
                DynRimStr = FMath::Max(DynRimStr, 0.68f);
                bCustomRimDirty = true;
            }
            else if (bStatusStunned)
            {
                DynRim = FLinearColor(1.0f, 0.56f, 0.16f, 1.0f);
                DynRimStr = FMath::Max(DynRimStr, 0.64f);
                bCustomRimDirty = true;
            }
            else if (bStatusAfraid)
            {
                DynRim = FLinearColor(0.98f, 0.78f, 0.20f, 1.0f);
                DynRimStr = FMath::Max(DynRimStr, 0.56f);
                bCustomRimDirty = true;
            }
            else if (bStatusAsleep)
            {
                DynRim = FLinearColor(0.32f, 0.44f, 0.78f, 1.0f);
                DynRimStr = 0.28f;
                bCustomRimDirty = true;
            }

            if (HitAlpha > 0.001f)
            {
                DynRim = FLinearColor(1.0f, 0.14f, 0.06f, 1.0f);
                DynRimStr = FMath::Max(DynRimStr, 1.65f * HitAlpha);
                bCustomRimDirty = true;
            }
            else if (!bHasStatusVisual)
            {
                bCustomRimDirty = false;
            }

            for (UMaterialInstanceDynamic* DMI : VariantDynamicMaterials)
            {
                if (!DMI) continue;
                if (bAttrMulti)
                {
                    DMI->SetVectorParameterValue(TEXT("VariantTint"), DynTint);
                }
                DMI->SetVectorParameterValue(TEXT("RimColor"), DynRim);
                DMI->SetScalarParameterValue(TEXT("RimStrength"), DynRimStr);
            }
        }

        if (AccessoryKind == 1 && AccessoryRoot && AccessoryRoot->IsVisible())
        {
            const float CrownBob = FMath::Sin(Phase * 2.4f) * 4.5f;
            AccessoryRoot->SetRelativeLocation(BaseAccessoryLocation + FVector(Offset.X * 0.5f, Offset.Y * 0.5f, Offset.Z + CrownBob));
            AccessoryRoot->SetRelativeRotation(FRotator(0.0f, FMath::Fmod(Phase * 42.0f, 360.0f), 0.0f));
        }

        const bool bNeedIdleCustom = (bIdleAnimActive || bHasStatusVisual) &&
            (!bUsingSkeletalVisual || bFloatingSpecies || bAttrMulti || bAttrFlicker || bIsUniqueBoss ||
             bHasStatusVisual || AccessoryKind != 0);
        const bool bHasMotionSettle = (MoveStrideBlend > 0.005f) || (FMath::Abs(SmoothedTurnBank) > 0.05f) ||
            (WalkGraceSeconds > 0.0f) || (OneShotAnimRemaining > 0.0f) ||
            (!bUsingSkeletalVisual && (LastAnimStrideAmpSent > 0.05f || FMath::Abs(LastAnimAttackSent) > 0.005f));
        if (!bNeedIdleCustom && !bHasMotionSettle && DamageFlashSeconds <= 0.0f && AttackLungeSeconds <= 0.0f &&
            !bCustomRimDirty && !bInterpolating && !bTurning && !(HealthBarBg && HealthBarBg->IsVisible()))
        {
            SetActorTickEnabled(false);
        }
        return;
    }

    const float Breath = FMath::Sin(Elapsed * 2.1f) * 3.0f;
    const float ArmSwing = FMath::Sin(Elapsed * 1.3f) * 7.0f;

    if (Body) Body->SetRelativeLocation(BaseBodyLocation + FVector(0, 0, Breath));
    if (Head) Head->SetRelativeRotation(FRotator(0, FMath::Sin(Elapsed * 0.7f) * 5.0f, 0));
    if (LeftArm) LeftArm->SetRelativeRotation(FRotator(ArmSwing, 0, -8));
    if (RightArm) RightArm->SetRelativeRotation(FRotator(-ArmSwing, 0, 8));

    if (CreatureMaterial)
        CreatureMaterial->SetVectorParameterValue(TEXT("Color"),
            DamageFlashSeconds > 0.0f ? FLinearColor(1.0f, 0.06f, 0.025f) : BaseColor);

    if (DamageFlashSeconds > 0.0f)
    {
        const float Punch = 1.0f + FMath::Sin(Elapsed * 45.0f) * 0.09f;
        if (Body) Body->SetRelativeScale3D(BaseBodyScale * Punch);
        if (Head) Head->SetRelativeScale3D(BaseHeadScale * Punch);
    }
    else
    {
        if (Body) Body->SetRelativeScale3D(BaseBodyScale);
        if (Head) Head->SetRelativeScale3D(BaseHeadScale);
    }
}
