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
    SkeletalMeshComp->bEnableUpdateRateOptimizations = true;
    SkeletalMeshComp->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::OnlyTickPoseWhenRendered;
    SkeletalMeshComp->SetVisibility(false);

    CustomStaticMeshComp = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("CustomStaticMesh"));
    CustomStaticMeshComp->SetupAttachment(SceneRoot);
    CustomStaticMeshComp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    CustomStaticMeshComp->SetGenerateOverlapEvents(false);
    CustomStaticMeshComp->SetCanEverAffectNavigation(false);
    CustomStaticMeshComp->SetCastShadow(false);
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
    if (bUsingSkeletalVisual && SkeletalMeshComp && SkeletalMeshComp->GetSkeletalMeshAsset())
    {
        const FBoxSphereBounds Bounds = SkeletalMeshComp->GetSkeletalMeshAsset()->GetBounds();
        const float SpanX = Bounds.BoxExtent.X * 2.0f * FMath::Abs(BaseSkeletalScale.X);
        const float SpanY = Bounds.BoxExtent.Y * 2.0f * FMath::Abs(BaseSkeletalScale.Y);
        FootprintDiameter = FMath::Max(SpanX, SpanY);
        MeshTopZ = BaseSkeletalLocation.Z + (Bounds.Origin.Z + Bounds.BoxExtent.Z) * FMath::Abs(BaseSkeletalScale.Z);
    }
    else if (bUsingCustomVisual && CustomStaticMeshComp && CustomStaticMeshComp->GetStaticMesh())
    {
        const FBoxSphereBounds Bounds = CustomStaticMeshComp->GetStaticMesh()->GetBounds();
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

void AABFPCreatureActor::SetIdleAnimationActive(bool bActive)
{
    if (bIdleAnimActive == bActive) return;
    bIdleAnimActive = bActive;
    if (!bIdleAnimActive && !bDying && DamageFlashSeconds <= 0.0f && AttackLungeSeconds <= 0.0f)
    {
        if (bUsingSkeletalVisual && SkeletalMeshComp)
        {
            SkeletalMeshComp->SetRelativeLocation(BaseSkeletalLocation);
            SkeletalMeshComp->SetRelativeRotation(BaseSkeletalRotation);
            SkeletalMeshComp->SetRelativeScale3D(BaseSkeletalScale * VariantScaleMul);
        }
        else if (bUsingCustomVisual && CustomStaticMeshComp)
        {
            CustomStaticMeshComp->SetRelativeLocation(BaseCustomLocation);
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

    FVector ComputeVariantScaleMul(const FString& Lower, bool bUnique)
    {
        FVector Mul(1.0f, 1.0f, 1.0f);
        if (Lower.Contains(TEXT("small ")) || Lower.Contains(TEXT("baby ")) ||
            Lower.Contains(TEXT("little ")) || Lower.Contains(TEXT("scruffy ")) || Lower.Contains(TEXT("tiny ")))
        {
            Mul = FVector(0.76f, 0.76f, 0.74f);
        }
        else if (Lower.Contains(TEXT("young ")) || Lower.Contains(TEXT("novice ")) ||
                 Lower.Contains(TEXT("apprentice")) || Lower.Contains(TEXT("acolyte")) ||
                 Lower.Contains(TEXT("filthy ")) || Lower.Contains(TEXT("pitiful")))
        {
            Mul = FVector(0.88f, 0.88f, 0.88f);
        }
        else if (Lower.Contains(TEXT("ancient ")) || Lower.Contains(TEXT("great ")) ||
                 Lower.Contains(TEXT("greater ")) || Lower.Contains(TEXT("elder ")) ||
                 Lower.Contains(TEXT("grand master")) || Lower.Contains(TEXT("archlich")) || Lower.Contains(TEXT("wyrm")))
        {
            Mul = FVector(1.20f, 1.22f, 1.24f);
        }
        else if (Lower.Contains(TEXT("uruk")) || Lower.Contains(TEXT("captain")) ||
                 Lower.Contains(TEXT("chieftain")) || Lower.Contains(TEXT("chief")) ||
                 Lower.Contains(TEXT("king")) || Lower.Contains(TEXT("lord")) || Lower.Contains(TEXT("master ")))
        {
            Mul = FVector(1.12f, 1.15f, 1.12f);
        }
        else if (Lower.Contains(TEXT("large ")) || Lower.Contains(TEXT("mature ")) ||
                 Lower.Contains(TEXT("cave ")) || Lower.Contains(TEXT("veteran")))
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
    const bool bNeedTick = !bUsingCustomVisual || bNeedIdleCustom || bInterpolating || bTurning || bDying ||
        DamageFlashSeconds > 0.0f || AttackLungeSeconds > 0.0f || bHealthBarVisible;
    SetActorTickEnabled(bNeedTick);
}

void AABFPCreatureActor::ApplyVisualEntry(const FABFPCreatureVisualEntry* Entry)
{
    ActiveHitMontage = nullptr;
    ActiveDeathMontage = nullptr;
    ActiveHitSound = nullptr;
    ActiveDeathSound = nullptr;
    VariantDynamicMaterials.Reset();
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
            SkeletalMeshComp->SetAnimationMode(EAnimationMode::AnimationBlueprint);
            SkeletalMeshComp->SetAnimInstanceClass(Entry->AnimClass.Get());
        }
        else if (Entry->IdleAnim)
        {
            SkeletalMeshComp->SetAnimationMode(EAnimationMode::AnimationSingleNode);
            SkeletalMeshComp->PlayAnimation(Entry->IdleAnim, true);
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

    bVariantHasTint = (Attr >= 0) || bAttrMulti;
    VariantTintColor = (Attr >= 0) ? AngbandColorFromAttr(Attr) : FLinearColor::White;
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
    else
    {
        BaseRimColor = FLinearColor(
            FMath::Clamp(VariantTintColor.R * 0.45f + 0.14f, 0.0f, 1.0f),
            FMath::Clamp(VariantTintColor.G * 0.45f + 0.12f, 0.0f, 1.0f),
            FMath::Clamp(VariantTintColor.B * 0.45f + 0.10f, 0.0f, 1.0f),
            1.0f);
        BaseRimStrength = 0.14f;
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

            const float TintAmt = bVariantHasTint ? (bAttrClear ? 0.52f : 0.82f) : 0.0f;
            const bool bStationaryFlora = Lower.Contains(TEXT("mold")) || Lower.Contains(TEXT("mushroom")) ||
                Lower.Contains(TEXT("shrieker")) || Lower.Contains(TEXT("statue")) || Lower.Contains(TEXT("golem"));
            const float VertexAnimAmp = bStatusHeld ? 0.0f
                : (bStatusAsleep ? 0.70f : (bUsingSkeletalVisual ? 0.85f : (bStationaryFlora ? 1.05f : 2.65f)));
            const float VertexWingAmp = (bWingedSpecies && !bStatusAsleep && !bStatusHeld) ? 6.2f : 0.0f;
            const float VertexAnimSpeed = bStatusAsleep ? 0.18f
                : (bWingedSpecies ? 0.72f : (bFloatingSpecies ? 0.48f : 0.36f));
            const float VertexAnimPhase = AnimPhaseOffset / 6.283185f;
            for (UMaterialInstanceDynamic* DMI : VariantDynamicMaterials)
            {
                if (!DMI) continue;
                DMI->SetVectorParameterValue(TEXT("VariantTint"), VariantTintColor);
                DMI->SetScalarParameterValue(TEXT("TintStrength"), TintAmt);
                DMI->SetVectorParameterValue(TEXT("RimColor"), BaseRimColor);
                DMI->SetScalarParameterValue(TEXT("RimStrength"), BaseRimStrength);
                DMI->SetScalarParameterValue(TEXT("AnimAmp"), VertexAnimAmp);
                DMI->SetScalarParameterValue(TEXT("AnimWingAmp"), VertexWingAmp);
                DMI->SetScalarParameterValue(TEXT("AnimSpeed"), VertexAnimSpeed);
                DMI->SetScalarParameterValue(TEXT("AnimPhase"), VertexAnimPhase);
            }
        }
        RefreshContactShadowSize();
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
    if (bUsingCustomVisual && !bDying)
    {
        const bool bHasSculptedCrown = LowerName.Contains(TEXT("morgoth")) || LowerName.Contains(TEXT("sauron")) ||
            LowerName.Contains(TEXT("archlich")) || LowerName.Contains(TEXT("witch-king")) ||
            LowerName.Contains(TEXT("nazg")) || LowerName.Contains(TEXT("ringwraith"));
        const bool bIsRoyaltyOrBoss = bIsUniqueBoss || LowerName.Contains(TEXT("king")) ||
            LowerName.Contains(TEXT("queen")) || LowerName.Contains(TEXT("emperor")) ||
            LowerName.Contains(TEXT("chieftain")) || LowerName.Contains(TEXT("overlord")) ||
            LowerName.Contains(TEXT("lord"));
        const bool bIsSpellcaster = LowerName.Contains(TEXT("mage")) || LowerName.Contains(TEXT("wizard")) ||
            LowerName.Contains(TEXT("sorcerer")) || LowerName.Contains(TEXT("shaman")) ||
            LowerName.Contains(TEXT("priest")) || LowerName.Contains(TEXT("druid")) ||
            LowerName.Contains(TEXT("necromancer")) || LowerName.Contains(TEXT("illusionist")) ||
            LowerName.Contains(TEXT("mystic")) || LowerName.Contains(TEXT("conjurer")) ||
            LowerName.Contains(TEXT("warlock")) || LowerName.Contains(TEXT("acolyte")) ||
            LowerName.Contains(TEXT("apprentice")) || LowerName.Contains(TEXT("witch")) ||
            LowerName.Contains(TEXT("lich"));
        const bool bIsArmoredElite = LowerName.Contains(TEXT("knight")) || LowerName.Contains(TEXT("paladin")) ||
            LowerName.Contains(TEXT("captain")) || LowerName.Contains(TEXT("warlord")) ||
            LowerName.Contains(TEXT("champion")) || LowerName.Contains(TEXT("guard")) ||
            LowerName.Contains(TEXT("berserker")) || LowerName.Contains(TEXT("uruk")) ||
            LowerName.Contains(TEXT("veteran")) || LowerName.Contains(TEXT("gladiator"));

        if (bIsRoyaltyOrBoss && !bHasSculptedCrown)
        {
            DesiredKind = 1; /* Radiant golden boss/monarch halo crown */
        }
        else if (bIsSpellcaster)
        {
            DesiredKind = 2; /* Orbiting elemental spell-focus orb */
        }
        else if (bIsArmoredElite)
        {
            DesiredKind = 3; /* Forged-steel heraldic buckler crest */
        }
    }

    AccessoryKind = DesiredKind;
    if (AccessoryKind == 0)
    {
        if (AccessoryRoot) AccessoryRoot->SetVisibility(false, true);
        return;
    }
    if (!GetWorld() || !CachedBasicMat || !CachedSphereMesh || !CachedCylinderMesh || !CachedCubeMesh || !CachedConeMesh)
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

    if (AccessoryKind == 1)
    {
        /* Floating 3-spike radiant gold crown/halo centered cleanly above the boss's head. */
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
    }
    else if (AccessoryKind == 2)
    {
        /* Luminous orbiting spell-focus crystal orb + twin hovering rune shards beside casting hand. */
        BaseAccessoryLocation = FVector(24.0f, 48.0f * VariantScaleMul.Y, FMath::Clamp(CachedMeshTopZ * 0.62f, 52.0f, 165.0f));
        FLinearColor OrbCol = bVariantHasTint ? VariantTintColor : FLinearColor(0.36f, 0.82f, 1.0f);
        OrbCol.R = FMath::Clamp(OrbCol.R * 1.15f + 0.16f, 0.18f, 1.0f);
        OrbCol.G = FMath::Clamp(OrbCol.G * 1.15f + 0.16f, 0.18f, 1.0f);
        OrbCol.B = FMath::Clamp(OrbCol.B * 1.15f + 0.20f, 0.22f, 1.0f);
        if (AccessoryMat) AccessoryMat->SetVectorParameterValue(TEXT("Color"), OrbCol);
        AccessoryParts[0]->SetStaticMesh(CachedSphereMesh.Get());
        AccessoryParts[0]->SetRelativeLocation(FVector::ZeroVector);
        AccessoryParts[0]->SetRelativeRotation(FRotator::ZeroRotator);
        AccessoryParts[0]->SetRelativeScale3D(FVector(0.16f, 0.16f, 0.16f));
        AccessoryParts[0]->SetVisibility(true);
        AccessoryParts[1]->SetStaticMesh(CachedConeMesh.Get());
        AccessoryParts[1]->SetRelativeLocation(FVector(14.0f, 0.0f, 4.0f));
        AccessoryParts[1]->SetRelativeRotation(FRotator(0.0f, 0.0f, 25.0f));
        AccessoryParts[1]->SetRelativeScale3D(FVector(0.045f, 0.045f, 0.095f));
        AccessoryParts[1]->SetVisibility(true);
        AccessoryParts[2]->SetStaticMesh(CachedConeMesh.Get());
        AccessoryParts[2]->SetRelativeLocation(FVector(-14.0f, 0.0f, -4.0f));
        AccessoryParts[2]->SetRelativeRotation(FRotator(180.0f, 0.0f, -25.0f));
        AccessoryParts[2]->SetRelativeScale3D(FVector(0.045f, 0.045f, 0.095f));
        AccessoryParts[2]->SetVisibility(true);
        AccessoryParts[3]->SetVisibility(false);
    }
    else
    {
        /* Darkened steel + brass kite buckler emblem at off-hand flank for knights/captains/warlords. */
        BaseAccessoryLocation = FVector(26.0f, -46.0f * VariantScaleMul.Y, FMath::Clamp(CachedMeshTopZ * 0.56f, 48.0f, 155.0f));
        FLinearColor ShieldCol = bVariantHasTint
            ? FLinearColor::LerpUsingHSV(FLinearColor(0.24f, 0.26f, 0.30f), VariantTintColor, 0.42f)
            : FLinearColor(0.32f, 0.34f, 0.38f);
        if (AccessoryMat) AccessoryMat->SetVectorParameterValue(TEXT("Color"), ShieldCol);
        AccessoryParts[0]->SetStaticMesh(CachedCubeMesh.Get());
        AccessoryParts[0]->SetRelativeLocation(FVector::ZeroVector);
        AccessoryParts[0]->SetRelativeRotation(FRotator(0.0f, 14.0f, 0.0f));
        AccessoryParts[0]->SetRelativeScale3D(FVector(0.055f, 0.34f, 0.44f));
        AccessoryParts[0]->SetVisibility(true);
        AccessoryParts[1]->SetStaticMesh(CachedSphereMesh.Get());
        AccessoryParts[1]->SetRelativeLocation(FVector(4.0f, 0.0f, 2.0f));
        AccessoryParts[1]->SetRelativeRotation(FRotator::ZeroRotator);
        AccessoryParts[1]->SetRelativeScale3D(FVector(0.06f, 0.11f, 0.11f));
        AccessoryParts[1]->SetVisibility(true);
        AccessoryParts[2]->SetVisibility(false);
        AccessoryParts[3]->SetVisibility(false);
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
    bFloatingSpecies = Lower.Contains(TEXT("eye")) || Lower.Contains(TEXT("beholder")) ||
        Lower.Contains(TEXT("bat")) || Lower.Contains(TEXT("ghost")) ||
        Lower.Contains(TEXT("wraith")) || Lower.Contains(TEXT("phantom")) ||
        Lower.Contains(TEXT("spirit")) || Lower.Contains(TEXT("spectre")) ||
        Lower.Contains(TEXT("poltergeist")) || Lower.Contains(TEXT("shadow")) ||
        Lower.Contains(TEXT("banshee")) || Lower.Contains(TEXT("wisp")) ||
        Lower.Contains(TEXT("phoenix")) || Lower.Contains(TEXT("wyvern")) ||
        Lower.Contains(TEXT("drake")) || Lower.Contains(TEXT("dragon")) ||
        Lower.Contains(TEXT("hornet")) || Lower.Contains(TEXT("vortex")) ||
        Lower.Contains(TEXT("raven")) || Lower.Contains(TEXT("eagle")) ||
        Lower.Contains(TEXT("bird")) || Lower.Contains(TEXT("crow")) ||
        Lower.Contains(TEXT("hawk")) || Lower.Contains(TEXT("falcon")) ||
        Lower.Contains(TEXT("owl")) || Lower.Contains(TEXT("sparrow")) ||
        Lower.Contains(TEXT("pigeon")) || Lower.Contains(TEXT("woodpecker")) ||
        Lower.Contains(TEXT("harpy")) || Lower.Contains(TEXT("griffin")) ||
        Lower.Contains(TEXT("griffon")) || Lower.Contains(TEXT("hippogriff")) ||
        Lower.Contains(TEXT("wasp")) || Lower.Contains(TEXT("bee")) ||
        Lower.Contains(TEXT("mosquito")) || Lower.Contains(TEXT("butterfly")) ||
        Lower.Contains(TEXT("moth")) || Lower.Contains(TEXT("dragonfly")) ||
        Lower.Contains(TEXT("bluebottle")) || Lower.Contains(TEXT("flies")) ||
        Lower.Contains(TEXT("fruit fly")) || Lower.Contains(TEXT("hummerhorn")) ||
        Lower.Contains(TEXT("midge")) || Lower.Contains(TEXT("gnat")) ||
        Lower.Contains(TEXT("imp")) || Lower.Contains(TEXT("quasit")) ||
        Lower.Contains(TEXT("mephit")) || Lower.Contains(TEXT("homunculus")) ||
        Lower.Contains(TEXT("angel")) || Lower.Contains(TEXT("seraph")) ||
        Lower.Contains(TEXT("sylph")) || Lower.Contains(TEXT("fairy")) ||
        Lower.Contains(TEXT("pixie")) || Lower.Contains(TEXT("gargoyle"));
    bWingedSpecies = Lower.Contains(TEXT("bat")) || Lower.Contains(TEXT("dragon")) ||
        Lower.Contains(TEXT("drake")) || Lower.Contains(TEXT("wyrm")) ||
        Lower.Contains(TEXT("wyvern")) || Lower.Contains(TEXT("balrog")) ||
        Lower.Contains(TEXT("eagle")) || Lower.Contains(TEXT("raven")) ||
        Lower.Contains(TEXT("bird")) || Lower.Contains(TEXT("crow")) ||
        Lower.Contains(TEXT("hawk")) || Lower.Contains(TEXT("falcon")) ||
        Lower.Contains(TEXT("owl")) || Lower.Contains(TEXT("harpy")) ||
        Lower.Contains(TEXT("griffin")) || Lower.Contains(TEXT("griffon")) ||
        Lower.Contains(TEXT("hippogriff")) || Lower.Contains(TEXT("wasp")) ||
        Lower.Contains(TEXT("bee")) || Lower.Contains(TEXT("hornet")) ||
        Lower.Contains(TEXT("mosquito")) || Lower.Contains(TEXT("moth")) ||
        Lower.Contains(TEXT("dragonfly")) || Lower.Contains(TEXT("flies")) ||
        Lower.Contains(TEXT("butterfly")) || Lower.Contains(TEXT("hummerhorn")) ||
        Lower.Contains(TEXT("phoenix")) || Lower.Contains(TEXT("imp")) ||
        Lower.Contains(TEXT("angel")) || Lower.Contains(TEXT("seraph")) ||
        Lower.Contains(TEXT("gargoyle")) || Lower.Contains(TEXT("fairy")) ||
        Lower.Contains(TEXT("pixie"));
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
    DamageFlashSeconds = 0.24f;
    RefreshTickState();

    if (bUsingSkeletalVisual && SkeletalMeshComp && ActiveHitMontage)
    {
        if (UAnimInstance* AnimInst = SkeletalMeshComp->GetAnimInstance())
        {
            AnimInst->Montage_Play(ActiveHitMontage);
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
    AttackLungeSeconds = 0.28f;
    RefreshTickState();
}

void AABFPCreatureActor::PlayDeathReaction()
{
    if (bDying) return;
    bDying = true;
    if (ContactShadowComp) ContactShadowComp->SetVisibility(false);
    if (AccessoryRoot) AccessoryRoot->SetVisibility(false, true);
    UpdateHealthBar();
    RefreshTickState();
    DeathSeconds = 0.0f;
    DeathDuration = 0.72f;
    if (bInterpolating)
    {
        bInterpolating = false;
        OnCreatureMovementChanged(false);
    }
    bTurning = false;
    SetActorEnableCollision(false);

    if (bUsingSkeletalVisual && SkeletalMeshComp && ActiveDeathMontage)
    {
        if (UAnimInstance* AnimInst = SkeletalMeshComp->GetAnimInstance())
        {
            const float PlayedDuration = AnimInst->Montage_Play(ActiveDeathMontage);
            if (PlayedDuration > 0.1f)
            {
                DeathDuration = PlayedDuration;
            }
        }
    }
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
        if (!bUsingSkeletalVisual || !ActiveDeathMontage)
        {
            const float Alpha = FMath::Clamp(DeathSeconds / DeathDuration, 0.0f, 1.0f);
            const float RemainingScale = 1.0f - Alpha * 0.78f;
            SetActorScale3D(FVector(RemainingScale, RemainingScale, RemainingScale));
            AddActorLocalRotation(FRotator(0.0f, 0.0f, 190.0f * DeltaSeconds));
            if (!bUsingCustomVisual && CreatureMaterial)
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

    if (bInterpolating || bTurning)
    {
        bool bStateChanged = false;
        if (bInterpolating)
        {
            const FVector CurrentLocation = FMath::VInterpTo(
                GetActorLocation(), TargetLocation, DeltaSeconds, 8.0f);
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
                GetActorRotation(), TargetRotation, DeltaSeconds, 10.0f);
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
        const float HitAlpha = FMath::Sin(FMath::Clamp(DamageFlashSeconds / 0.24f, 0.0f, 1.0f) * PI);
        const float LungeAlpha = FMath::Sin(FMath::Clamp(AttackLungeSeconds / 0.28f, 0.0f, 1.0f) * PI);

        FVector Offset = FVector::ZeroVector;
        FRotator RotDelta = FRotator::ZeroRotator;
        FVector ScaleMul = FVector::OneVector;

        /* Visceral combat feedback on every custom mesh: lunge forward on attack, recoil backward on hit. */
        if (LungeAlpha > 0.001f)
        {
            Offset.X += LungeAlpha * 46.0f;
            Offset.Z += LungeAlpha * 10.0f;
            RotDelta.Pitch -= LungeAlpha * 11.0f;
        }
        if (HitAlpha > 0.001f)
        {
            Offset.X -= HitAlpha * 24.0f;
            RotDelta.Pitch += HitAlpha * 12.0f;
            const float Squash = 1.0f + HitAlpha * 0.075f;
            ScaleMul = FVector(Squash, Squash, 1.0f / Squash);
        }

        /* Live monster status postures: asleep slouch, afraid tremble, confused dizzy sway, stunned stagger */
        if (bStatusAsleep)
        {
            const float SlowBreath = FMath::Sin(Phase * 0.95f);
            ScaleMul.Z *= (0.90f + SlowBreath * 0.018f);
            ScaleMul.X *= 1.04f;
            ScaleMul.Y *= 1.04f;
            RotDelta.Pitch += 11.0f + SlowBreath * 1.8f;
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
                if (ContactShadowComp && bHasContactShadowMat)
                {
                    const float ShadowPulse = BaseShadowScale * (1.0f - (Hover / 110.0f));
                    ContactShadowComp->SetRelativeScale3D(FVector(ShadowPulse, ShadowPulse, 1.0f));
                }
            }
            else if (!bUsingSkeletalVisual)
            {
                /* Subtle organic breathing + menacing weight shift on static meshes (zero-stall, nearby only). */
                const float Breath = FMath::Sin(Phase * 2.2f);
                ScaleMul.Z *= (1.0f + Breath * 0.024f);
                ScaleMul.X *= (1.0f - Breath * 0.010f);
                ScaleMul.Y *= (1.0f - Breath * 0.010f);
                RotDelta.Yaw += FMath::Sin(Phase * 0.95f) * 2.8f;
                if (bInterpolating)
                {
                    Offset.Z += FMath::Abs(FMath::Sin(Phase * 11.0f)) * 9.0f;
                }
            }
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

        if (bUsingSkeletalVisual && SkeletalMeshComp)
        {
            const FRotator ComposedRot = (RotDelta.Quaternion() * BaseSkeletalRotation.Quaternion()).Rotator();
            SkeletalMeshComp->SetRelativeLocation(BaseSkeletalLocation + Offset);
            SkeletalMeshComp->SetRelativeRotation(ComposedRot);
            SkeletalMeshComp->SetRelativeScale3D(BaseSkeletalScale * VariantScaleMul * ScaleMul);
        }
        else if (CustomStaticMeshComp)
        {
            const FRotator ComposedRot = (RotDelta.Quaternion() * BaseCustomRotation.Quaternion()).Rotator();
            CustomStaticMeshComp->SetRelativeLocation(BaseCustomLocation + Offset);
            CustomStaticMeshComp->SetRelativeRotation(ComposedRot);
            CustomStaticMeshComp->SetRelativeScale3D(BaseCustomScale * VariantScaleMul * ScaleMul);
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

        if (AccessoryKind != 0 && AccessoryRoot && AccessoryRoot->IsVisible())
        {
            if (AccessoryKind == 1)
            {
                const float CrownBob = FMath::Sin(Phase * 2.4f) * 4.5f;
                AccessoryRoot->SetRelativeLocation(BaseAccessoryLocation + FVector(Offset.X * 0.5f, 0.0f, Offset.Z + CrownBob));
                AccessoryRoot->SetRelativeRotation(FRotator(0.0f, FMath::Fmod(Phase * 42.0f, 360.0f), 0.0f));
            }
            else if (AccessoryKind == 2)
            {
                const float OrbBob = FMath::Sin(Phase * 3.4f) * 6.5f;
                const float OrbOrbit = FMath::Cos(Phase * 1.9f) * 5.0f;
                AccessoryRoot->SetRelativeLocation(BaseAccessoryLocation + FVector(Offset.X + OrbOrbit, 0.0f, Offset.Z + OrbBob));
                AccessoryRoot->SetRelativeRotation(FRotator(0.0f, FMath::Fmod(Phase * 78.0f, 360.0f), FMath::Sin(Phase * 2.0f) * 14.0f));
            }
            else
            {
                AccessoryRoot->SetRelativeLocation(BaseAccessoryLocation + Offset);
                AccessoryRoot->SetRelativeRotation(FRotator(RotDelta.Pitch * 0.6f, RotDelta.Yaw, RotDelta.Roll * 0.6f));
            }
        }

        const bool bNeedIdleCustom = (bIdleAnimActive || bHasStatusVisual) &&
            (!bUsingSkeletalVisual || bFloatingSpecies || bAttrMulti || bAttrFlicker || bIsUniqueBoss ||
             bHasStatusVisual || AccessoryKind != 0);
        if (!bNeedIdleCustom && DamageFlashSeconds <= 0.0f && AttackLungeSeconds <= 0.0f &&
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
