#include "ABFPItemActor.h"
#include "ABFPVisualCatalog.h"

#include "Components/PointLightComponent.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "UObject/ConstructorHelpers.h"

namespace
{
    FLinearColor AngbandItemColorForAttr(int32 Attr)
    {
        switch (Attr)
        {
        case 1:  return FLinearColor(0.95f, 0.95f, 0.98f); /* TERM_WHITE */
        case 2:  return FLinearColor(0.55f, 0.58f, 0.64f); /* TERM_SLATE */
        case 3:  return FLinearColor(0.98f, 0.52f, 0.14f); /* TERM_ORANGE */
        case 4:  return FLinearColor(0.92f, 0.16f, 0.14f); /* TERM_RED */
        case 5:  return FLinearColor(0.18f, 0.76f, 0.28f); /* TERM_GREEN */
        case 6:  return FLinearColor(0.20f, 0.44f, 0.96f); /* TERM_BLUE */
        case 7:  return FLinearColor(0.62f, 0.40f, 0.20f); /* TERM_UMBER */
        case 8:  return FLinearColor(0.38f, 0.40f, 0.46f); /* TERM_L_DARK */
        case 9:  return FLinearColor(0.76f, 0.78f, 0.84f); /* TERM_L_WHITE */
        case 10: return FLinearColor(0.72f, 0.28f, 0.94f); /* TERM_L_PURPLE */
        case 11: return FLinearColor(1.00f, 0.86f, 0.22f); /* TERM_YELLOW */
        case 12: return FLinearColor(1.00f, 0.42f, 0.48f); /* TERM_L_RED */
        case 13: return FLinearColor(0.36f, 0.96f, 0.48f); /* TERM_L_GREEN */
        case 14: return FLinearColor(0.32f, 0.84f, 1.00f); /* TERM_L_BLUE */
        case 15: return FLinearColor(0.84f, 0.64f, 0.40f); /* TERM_L_UMBER */
        case 16: return FLinearColor(0.56f, 0.16f, 0.80f); /* TERM_PURPLE */
        case 17: return FLinearColor(0.76f, 0.34f, 0.98f); /* TERM_VIOLET */
        case 18: return FLinearColor(0.16f, 0.78f, 0.74f); /* TERM_TEAL */
        case 19: return FLinearColor(0.62f, 0.56f, 0.32f); /* TERM_MUD */
        case 20: return FLinearColor(1.00f, 0.94f, 0.48f); /* TERM_L_YELLOW */
        case 21: return FLinearColor(0.96f, 0.34f, 0.68f); /* TERM_MAGENTA */
        case 22: return FLinearColor(0.34f, 0.96f, 0.92f); /* TERM_L_TEAL */
        case 23: return FLinearColor(0.84f, 0.56f, 1.00f); /* TERM_L_VIOLET */
        case 24: return FLinearColor(1.00f, 0.56f, 0.78f); /* TERM_L_PINK */
        case 25: return FLinearColor(0.92f, 0.76f, 0.24f); /* TERM_MUSTARD */
        case 26: return FLinearColor(0.46f, 0.54f, 0.76f); /* TERM_BLUE_SLATE */
        case 27: return FLinearColor(0.18f, 0.52f, 0.96f); /* TERM_DEEP_L_BLUE */
        default: return FLinearColor(0.92f, 0.88f, 0.76f);
        }
    }
}

AABFPItemActor::AABFPItemActor()
{
    PrimaryActorTick.bCanEverTick = true;
    PrimaryActorTick.bStartWithTickEnabled = false;
    SceneRoot = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
    SetRootComponent(SceneRoot);

    CustomMeshComp = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("CustomItemMesh"));
    CustomMeshComp->SetupAttachment(SceneRoot);
    CustomMeshComp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    CustomMeshComp->SetGenerateOverlapEvents(false);
    CustomMeshComp->SetCanEverAffectNavigation(false);
    CustomMeshComp->SetCastShadow(false);
    CustomMeshComp->SetVisibility(false);

    ContactShadowComp = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("ItemContactShadow"));
    ContactShadowComp->SetupAttachment(SceneRoot);
    ContactShadowComp->SetRelativeLocation(FVector(0.0f, 0.0f, 1.2f));
    ContactShadowComp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    ContactShadowComp->SetGenerateOverlapEvents(false);
    ContactShadowComp->SetCanEverAffectNavigation(false);
    ContactShadowComp->SetCastShadow(false);
    ContactShadowComp->bReceivesDecals = false;
    ContactShadowComp->SetVisibility(false);

    static ConstructorHelpers::FObjectFinder<UStaticMesh> SphereMesh(
        TEXT("/Engine/BasicShapes/Sphere.Sphere"));
    static ConstructorHelpers::FObjectFinder<UStaticMesh> ConeMesh(
        TEXT("/Engine/BasicShapes/Cone.Cone"));
    static ConstructorHelpers::FObjectFinder<UStaticMesh> CylinderMesh(
        TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
    static ConstructorHelpers::FObjectFinder<UStaticMesh> PlaneMesh(
        TEXT("/Engine/BasicShapes/Plane.Plane"));
    static ConstructorHelpers::FObjectFinder<UMaterialInterface> BasicMaterial(
        TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));

    CachedSphereMesh = SphereMesh.Succeeded() ? SphereMesh.Object : nullptr;
    CachedConeMesh = ConeMesh.Succeeded() ? ConeMesh.Object.Get() : CachedSphereMesh.Get();
    CachedCylinderMesh = CylinderMesh.Succeeded() ? CylinderMesh.Object : nullptr;
    CachedPlaneMesh = PlaneMesh.Succeeded() ? PlaneMesh.Object : nullptr;
    CachedBasicMat = BasicMaterial.Succeeded() ? BasicMaterial.Object : nullptr;

    if (ContactShadowComp && CachedPlaneMesh)
    {
        ContactShadowComp->SetStaticMesh(CachedPlaneMesh);
        ContactShadowComp->SetRelativeScale3D(FVector(BaseShadowScale, BaseShadowScale, 1.0f));
    }
}

void AABFPItemActor::SetContactShadowMaterial(UMaterialInterface* ShadowMat)
{
    bHasContactShadowMat = (ShadowMat != nullptr);
    if (!ContactShadowComp) return;
    if (ShadowMat)
    {
        ContactShadowComp->SetMaterial(0, ShadowMat);
        RefreshContactShadowSize();
        ContactShadowComp->SetVisibility(bUsingCustomVisual);
    }
    else
    {
        ContactShadowComp->SetVisibility(false);
    }
}

void AABFPItemActor::RefreshContactShadowSize()
{
    if (!ContactShadowComp) return;
    float FootprintDiameter = 56.0f;
    if (bUsingCustomVisual && CustomMeshComp && CustomMeshComp->GetStaticMesh())
    {
        const FBoxSphereBounds Bounds = CustomMeshComp->GetStaticMesh()->GetBounds();
        const FVector S = CustomMeshComp->GetRelativeScale3D().GetAbs();
        const float SpanX = Bounds.BoxExtent.X * 2.0f * S.X;
        const float SpanY = Bounds.BoxExtent.Y * 2.0f * S.Y;
        FootprintDiameter = FMath::Max(SpanX, SpanY);
    }
    BaseShadowScale = FMath::Clamp((FootprintDiameter * 1.18f) / 100.0f, 0.34f, 1.45f);
    ContactShadowComp->SetRelativeScale3D(FVector(BaseShadowScale, BaseShadowScale, 1.0f));
}

void AABFPItemActor::EnsureAccentLight()
{
    if (AccentLight || !GetWorld()) return;
    AccentLight = NewObject<UPointLightComponent>(this);
    AccentLight->SetupAttachment(SceneRoot);
    AccentLight->SetMobility(EComponentMobility::Movable);
    AccentLight->SetRelativeLocation(FVector(0.0f, 0.0f, 34.0f));
    AccentLight->SetUseInverseSquaredFalloff(false);
    AccentLight->SetLightFalloffExponent(1.85f);
    AccentLight->SetIntensity(1.8f);
    AccentLight->SetAttenuationRadius(210.0f);
    AccentLight->SpecularScale = 0.55f;
    AccentLight->SetCastShadows(false);
    AccentLight->SetVisibility(false);
    AccentLight->RegisterComponent();
}

void AABFPItemActor::EnsureRarityBeam()
{
    if (RarityBeamComp || !GetWorld() || !CachedCylinderMesh || !CachedBasicMat) return;
    RarityBeamComp = NewObject<UStaticMeshComponent>(this);
    RarityBeamComp->SetupAttachment(SceneRoot);
    RarityBeamComp->SetStaticMesh(CachedCylinderMesh);
    RarityBeamComp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    RarityBeamComp->SetGenerateOverlapEvents(false);
    RarityBeamComp->SetCanEverAffectNavigation(false);
    RarityBeamComp->SetCastShadow(false);
    RarityBeamComp->bReceivesDecals = false;
    RarityBeamComp->SetRelativeLocation(FVector(0.0f, 0.0f, 72.0f));
    RarityBeamComp->SetRelativeScale3D(FVector(0.028f, 0.028f, 1.25f));
    RarityBeamMat = UMaterialInstanceDynamic::Create(CachedBasicMat, this);
    if (RarityBeamMat)
    {
        RarityBeamComp->SetMaterial(0, RarityBeamMat);
    }
    RarityBeamComp->SetVisibility(false);
    RarityBeamComp->RegisterComponent();
}

void AABFPItemActor::EnsureCustomDynamicMaterials()
{
    if (!CustomMeshComp || CustomDynamicMaterials.Num() > 0) return;
    const int32 NumMats = CustomMeshComp->GetNumMaterials();
    for (int32 i = 0; i < NumMats; ++i)
    {
        if (UMaterialInstanceDynamic* Dyn = CustomMeshComp->CreateAndSetMaterialInstanceDynamic(i))
        {
            CustomDynamicMaterials.Add(Dyn);
        }
    }
}

void AABFPItemActor::EnsureProceduralParts()
{
    if (Core || !GetWorld()) return;

    auto MakePart = [this](UStaticMesh* Mesh, const FVector& Location,
        const FVector& Scale) -> UStaticMeshComponent*
    {
        UStaticMeshComponent* Part = NewObject<UStaticMeshComponent>(this);
        Part->SetupAttachment(SceneRoot);
        if (Mesh) Part->SetStaticMesh(Mesh);
        Part->SetRelativeLocation(Location);
        Part->SetRelativeScale3D(Scale);
        Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Part->SetGenerateOverlapEvents(false);
        Part->SetCanEverAffectNavigation(false);
        Part->SetCastShadow(false);
        Part->RegisterComponent();
        return Part;
    };

    Core = MakePart(CachedSphereMesh, FVector(0, 0, 35), FVector(0.22f, 0.22f, 0.22f));
    ShardA = MakePart(CachedConeMesh, FVector(0, -16, 43), FVector(0.10f, 0.10f, 0.20f));
    ShardB = MakePart(CachedConeMesh, FVector(0, 16, 43), FVector(0.10f, 0.10f, 0.20f));

    if (CachedBasicMat)
    {
        CoreMaterial = UMaterialInstanceDynamic::Create(CachedBasicMat, this);
        ShardMaterial = UMaterialInstanceDynamic::Create(CachedBasicMat, this);
        if (CoreMaterial)
        {
            CoreMaterial->SetVectorParameterValue(TEXT("Color"), BaseColor);
            Core->SetMaterial(0, CoreMaterial);
        }
        if (ShardMaterial)
        {
            ShardMaterial->SetVectorParameterValue(TEXT("Color"), FLinearColor(0.28f, 0.82f, 0.94f));
            ShardA->SetMaterial(0, ShardMaterial);
            ShardB->SetMaterial(0, ShardMaterial);
        }
    }
}

void AABFPItemActor::ApplyVisualEntry(const FABFPItemVisualEntry* Entry)
{
    if (!Entry || (!Entry->StaticMesh && !Entry->ActorClassOverride))
    {
        bUsingCustomVisual = false;
        bFloatAndSpin = true;
        SetActorTickEnabled(true);
        BaseHeightZ = 38.0f;
        if (CustomMeshComp) CustomMeshComp->SetVisibility(false);
        if (AccentLight) AccentLight->SetVisibility(false);
        EnsureProceduralParts();
        if (Core) Core->SetVisibility(true);
        return;
    }

    bUsingCustomVisual = true;
    bCatalogFloatAndSpin = Entry->bFloatAndSpin;
    bFloatAndSpin = bCatalogFloatAndSpin;
    bCatalogEmitLight = Entry->bEmitSubtleLight;
    AccentGlowColor = Entry->AccentLightColor;
    BaseAccentIntensity = bCatalogEmitLight ? 1.8f : 0.0f;
    CustomDynamicMaterials.Empty();
    LastMetaPacked = INDEX_NONE;
    SetActorTickEnabled(bFloatAndSpin);
    BaseHeightZ = Entry->LocationOffset.Z;

    if (Core) Core->SetVisibility(false);
    if (ShardA) ShardA->SetVisibility(false);
    if (ShardB) ShardB->SetVisibility(false);

    if (Entry->StaticMesh && CustomMeshComp)
    {
        CustomMeshComp->SetStaticMesh(Entry->StaticMesh);
        CustomMeshComp->SetRelativeLocation(FVector(Entry->LocationOffset.X, Entry->LocationOffset.Y, 0.0f));
        CustomMeshComp->SetRelativeRotation(Entry->RotationOffset);
        CustomMeshComp->SetRelativeScale3D(Entry->Scale);
        if (Entry->MaterialOverride)
        {
            CustomMeshComp->SetMaterial(0, Entry->MaterialOverride);
        }
        CustomMeshComp->SetVisibility(true);

        /* Floor-safe grounding: verify all 8 transformed AABB corners stay cleanly above the flagstones. */
        const FBoxSphereBounds MeshBounds = Entry->StaticMesh->GetBounds();
        const FVector BoxMin = MeshBounds.Origin - MeshBounds.BoxExtent;
        const FVector BoxMax = MeshBounds.Origin + MeshBounds.BoxExtent;
        const FQuat RotQ = Entry->RotationOffset.Quaternion();
        float MinCornerZ = TNumericLimits<float>::Max();
        for (int32 CornerIdx = 0; CornerIdx < 8; ++CornerIdx)
        {
            const FVector LocalCorner(
                (CornerIdx & 1) ? BoxMax.X : BoxMin.X,
                (CornerIdx & 2) ? BoxMax.Y : BoxMin.Y,
                (CornerIdx & 4) ? BoxMax.Z : BoxMin.Z);
            const FVector RotCorner = RotQ.RotateVector(LocalCorner * Entry->Scale);
            MinCornerZ = FMath::Min(MinCornerZ, RotCorner.Z);
        }
        const float GroundedZ = FMath::Max(0.0f, 1.6f - MinCornerZ);
        BaseHeightZ = bFloatAndSpin ? FMath::Max(BaseHeightZ, GroundedZ + 4.0f) : FMath::Max(BaseHeightZ, GroundedZ);
    }

    if (bCatalogEmitLight)
    {
        EnsureAccentLight();
        if (AccentLight)
        {
            AccentLight->SetLightColor(AccentGlowColor);
            AccentLight->SetIntensity(BaseAccentIntensity);
            AccentLight->SetVisibility(true);
        }
    }
    else if (AccentLight)
    {
        AccentLight->SetVisibility(false);
    }

    RefreshContactShadowSize();
    if (ContactShadowComp)
    {
        ContactShadowComp->SetVisibility(bHasContactShadowMat);
        ContactShadowComp->SetRelativeLocation(FVector(0.0f, 0.0f, 1.2f - BaseHeightZ));
    }

    const FVector Loc = GetActorLocation();
    SetActorLocation(FVector(Loc.X, Loc.Y, BaseHeightZ));
    if (!bFloatAndSpin && !bHasAppliedRestYaw)
    {
        /* Natural non-grid-locked resting angle deterministic by floor tile coordinates. */
        const uint32 Seed = static_cast<uint32>(FMath::RoundToInt(Loc.X) * 73856093) ^
            static_cast<uint32>(FMath::RoundToInt(Loc.Y) * 19349663);
        const float RestYaw = static_cast<float>((Seed >> 4) % 360u);
        SetActorRotation(FRotator(0.0f, RestYaw, 0.0f));
        bHasAppliedRestYaw = true;
    }
}

void AABFPItemActor::ApplyItemVisualMetadata(const FABFPEntity& Entity)
{
    if (!bUsingCustomVisual) return;
    const int32 Meta = Entity.HitPoints;
    if (Meta == LastMetaPacked && ItemCategoryId == Entity.CategoryId && ItemName == Entity.Name)
    {
        return;
    }
    LastMetaPacked = Meta;

    const int32 AttrPlus1 = Meta & ABFPObjectMetaFlags::AttrMask;
    const int32 Attr = (AttrPlus1 > 0) ? (AttrPlus1 - 1) : -1;
    bIsArtifactItem = (Meta & ABFPObjectMetaFlags::Artifact) != 0;
    bIsEgoMagicItem = (Meta & ABFPObjectMetaFlags::EgoMagic) != 0;
    bIsCursedItem = (Meta & ABFPObjectMetaFlags::Cursed) != 0;

    const int32 Tval = Entity.CategoryId;
    const FString LowerItemName = Entity.Name.ToLower();
    const bool bGemTreasure = (Tval == 35) &&
        (LowerItemName.Contains(TEXT("garnet")) || LowerItemName.Contains(TEXT("opal")) ||
         LowerItemName.Contains(TEXT("sapphire")) || LowerItemName.Contains(TEXT("rub")) ||
         LowerItemName.Contains(TEXT("emerald")) || LowerItemName.Contains(TEXT("diamond")));
    /* Flavor-colored Angband categories: Amulet(20), Ring(21), Staff(22), Wand(23), Rod(24),
       Potion(26), Mushroom(29), Spellbooks(30..34), and Precious Gems (35). */
    const bool bFlavorColored = (Tval == 20 || Tval == 21 || Tval == 22 || Tval == 23 ||
        Tval == 24 || Tval == 26 || Tval == 29 || (Tval >= 30 && Tval <= 34) || bGemTreasure);
    const bool bScrollItem = (Tval == 25);
    const bool bGoldItem = (Tval == 35);

    FLinearColor FlavorTint = (Attr >= 0) ? AngbandItemColorForAttr(Attr) : AccentGlowColor;
    if (bGoldItem && Attr < 0)
    {
        FlavorTint = FLinearColor(1.0f, 0.80f, 0.22f);
    }

    /* Apply dynamic Angband flavor tint & rarity rim sheen when material supports it */
    if (bFlavorColored || bIsArtifactItem || bIsEgoMagicItem || bIsCursedItem)
    {
        EnsureCustomDynamicMaterials();
        const float TintStrength = bFlavorColored ? 0.72f : 0.0f;
        FLinearColor RimColor = FlavorTint;
        float RimStrength = 0.0f;
        if (bIsArtifactItem)
        {
            RimColor = FLinearColor(1.0f, 0.82f, 0.24f);
            RimStrength = 1.65f;
        }
        else if (bIsCursedItem)
        {
            RimColor = FLinearColor(0.86f, 0.14f, 0.52f);
            RimStrength = 1.15f;
        }
        else if (bIsEgoMagicItem)
        {
            RimColor = FLinearColor(0.34f, 0.78f, 1.0f);
            RimStrength = 0.90f;
        }
        else if (bFlavorColored)
        {
            RimStrength = 0.20f;
        }

        for (TObjectPtr<UMaterialInstanceDynamic>& Dyn : CustomDynamicMaterials)
        {
            if (!Dyn) continue;
            if (TintStrength > 0.01f)
            {
                Dyn->SetVectorParameterValue(TEXT("VariantTint"), FlavorTint);
                Dyn->SetScalarParameterValue(TEXT("TintStrength"), TintStrength);
            }
            if (RimStrength > 0.01f)
            {
                Dyn->SetVectorParameterValue(TEXT("RimColor"), RimColor);
                Dyn->SetScalarParameterValue(TEXT("RimStrength"), RimStrength);
            }
        }
    }

    /* Subtle floor glint & rarity beacon light so valuable loot stands out clearly in dark corridors */
    bool bWantLight = bCatalogEmitLight || bIsArtifactItem || bIsEgoMagicItem || bIsCursedItem || bFlavorColored || bGoldItem || bScrollItem;
    float DesiredIntensity = bCatalogEmitLight ? 1.6f : 0.0f;
    float DesiredRadius = 200.0f;
    FLinearColor DesiredColor = AccentGlowColor;

    if (bIsArtifactItem)
    {
        DesiredColor = FLinearColor(1.0f, 0.82f, 0.26f);
        DesiredIntensity = 3.8f;
        DesiredRadius = 310.0f;
    }
    else if (bIsCursedItem)
    {
        DesiredColor = FLinearColor(0.84f, 0.16f, 0.54f);
        DesiredIntensity = 2.0f;
        DesiredRadius = 210.0f;
    }
    else if (bIsEgoMagicItem)
    {
        DesiredColor = FLinearColor(0.36f, 0.78f, 1.0f);
        DesiredIntensity = 2.2f;
        DesiredRadius = 230.0f;
    }
    else if (bGoldItem)
    {
        DesiredColor = (Attr >= 0) ? FlavorTint : FLinearColor(1.0f, 0.80f, 0.24f);
        DesiredIntensity = 1.45f;
        DesiredRadius = 185.0f;
    }
    else if (bFlavorColored)
    {
        DesiredColor = FlavorTint;
        DesiredIntensity = (Tval == 26 || Tval == 21 || Tval == 20 || (Tval >= 30 && Tval <= 33)) ? 1.45f : 1.05f;
        DesiredRadius = 180.0f;
    }
    else if (bScrollItem)
    {
        DesiredColor = FLinearColor(0.96f, 0.84f, 0.56f);
        DesiredIntensity = 0.72f;
        DesiredRadius = 155.0f;
    }

    AccentGlowColor = DesiredColor;
    BaseAccentIntensity = DesiredIntensity;
    if (bWantLight && DesiredIntensity > 0.05f)
    {
        EnsureAccentLight();
        if (AccentLight)
        {
            AccentLight->SetLightColor(DesiredColor);
            AccentLight->SetIntensity(DesiredIntensity);
            AccentLight->SetAttenuationRadius(DesiredRadius);
            AccentLight->SetVisibility(true);
        }
    }
    else if (AccentLight)
    {
        AccentLight->SetVisibility(false);
    }

    /* Slender vertical rarity spire for Artifact (gold), Ego/Magic (cyan), and Cursed (crimson) loot */
    if (bIsArtifactItem || bIsEgoMagicItem || bIsCursedItem)
    {
        EnsureRarityBeam();
        if (RarityBeamComp && RarityBeamMat)
        {
            const FLinearColor BeamCol = bIsArtifactItem
                ? FLinearColor(1.00f, 0.82f, 0.22f)
                : (bIsCursedItem
                    ? FLinearColor(0.92f, 0.16f, 0.56f)
                    : FLinearColor(0.32f, 0.82f, 1.00f));
            const float BeamHeight = bIsArtifactItem ? 1.45f : 0.95f;
            const float BeamWidth = bIsArtifactItem ? 0.032f : 0.022f;
            RarityBeamMat->SetVectorParameterValue(TEXT("Color"), BeamCol);
            RarityBeamComp->SetRelativeLocation(FVector(0.0f, 0.0f, BeamHeight * 52.0f));
            RarityBeamComp->SetRelativeScale3D(FVector(BeamWidth, BeamWidth, BeamHeight));
            RarityBeamComp->SetVisibility(true);
        }
    }
    else if (RarityBeamComp)
    {
        RarityBeamComp->SetVisibility(false);
    }

    /* Artifacts hover with a gentle arcane pulse; ordinary armor/weapons stay grounded */
    bFloatAndSpin = bCatalogFloatAndSpin || bIsArtifactItem;
    const bool bNeedTick = bFloatAndSpin || bIsArtifactItem || bIsEgoMagicItem || bIsCursedItem;
    SetActorTickEnabled(bNeedTick);
}

void AABFPItemActor::UpdateEntityState(const FABFPEntity& Entity)
{
    ApplyItemVisualMetadata(Entity);
    SetItemAppearance(Entity.Name, Entity.CategoryId, Entity.VariantId);
    OnItemConfigured(Entity);
}

void AABFPItemActor::SetItemAppearance(const FString& Name,
    int32 CategoryId, int32 VariantId)
{
    if (ItemName == Name && ItemCategoryId == CategoryId &&
        ItemVariantId == VariantId) return;

    ItemName = Name;
    ItemCategoryId = CategoryId;
    ItemVariantId = VariantId;

    if (bUsingCustomVisual) return;
    EnsureProceduralParts();

    const FString Lower = Name.ToLower();
    const bool bPotion = Lower.Contains(TEXT("potion"));
    const bool bScroll = Lower.Contains(TEXT("scroll"));
    const bool bFood = Lower.Contains(TEXT("food")) ||
        Lower.Contains(TEXT("ration")) || Lower.Contains(TEXT("mushroom"));
    const bool bGold = Lower.Contains(TEXT("gold")) ||
        Lower.Contains(TEXT("treasure"));
    const bool bWeapon = Lower.Contains(TEXT("sword")) ||
        Lower.Contains(TEXT("dagger")) || Lower.Contains(TEXT("weapon")) ||
        Lower.Contains(TEXT("arrow")) || Lower.Contains(TEXT("bolt"));
    const bool bArmor = Lower.Contains(TEXT("armour")) ||
        Lower.Contains(TEXT("armor")) || Lower.Contains(TEXT("shield")) ||
        Lower.Contains(TEXT("helm"));
    const bool bRing = Lower.Contains(TEXT("ring"));

    BaseColor = bPotion ?
        (VariantId % 3 == 0 ? FLinearColor(0.12f, 0.30f, 0.88f) :
         VariantId % 3 == 1 ? FLinearColor(0.12f, 0.72f, 0.42f) :
                             FLinearColor(0.58f, 0.16f, 0.82f)) :
        bScroll ? FLinearColor(0.72f, 0.57f, 0.32f) :
        bFood ? FLinearColor(0.68f, 0.32f, 0.08f) :
        bGold ? FLinearColor(0.95f, 0.66f, 0.08f) :
        bWeapon || bArmor ? FLinearColor(0.48f, 0.58f, 0.66f) :
        bRing ? FLinearColor(0.90f, 0.68f, 0.18f) :
                FLinearColor(0.08f, 0.52f, 0.72f);

    if (CoreMaterial)
        CoreMaterial->SetVectorParameterValue(TEXT("Color"), BaseColor);
    if (ShardMaterial)
        ShardMaterial->SetVectorParameterValue(TEXT("Color"),
            bWeapon || bArmor ? FLinearColor(0.78f, 0.84f, 0.92f) :
            bGold || bRing ? FLinearColor(1.0f, 0.82f, 0.28f) :
            bScroll ? FLinearColor(0.92f, 0.80f, 0.56f) :
            FLinearColor(0.28f, 0.82f, 0.94f));

    if (Core) {
        Core->SetRelativeScale3D(
            bScroll ? FVector(0.13f, 0.13f, 0.42f) :
            bWeapon ? FVector(0.10f, 0.10f, 0.55f) :
            bRing ? FVector(0.13f, 0.13f, 0.13f) :
            bFood ? FVector(0.26f, 0.24f, 0.20f) :
                    FVector(0.22f, 0.22f, 0.22f));
    }
    if (ShardA && ShardB) {
        const bool bShowShards = !bScroll && !bFood;
        ShardA->SetVisibility(bShowShards);
        ShardB->SetVisibility(bShowShards);
        ShardA->SetRelativeScale3D(bWeapon ?
            FVector(0.07f, 0.07f, 0.62f) : FVector(0.10f, 0.10f, 0.20f));
        ShardB->SetRelativeScale3D(bWeapon ?
            FVector(0.16f, 0.16f, 0.10f) : FVector(0.10f, 0.10f, 0.20f));
        ShardA->SetRelativeLocation(bWeapon ?
            FVector(0, 0, 72) : FVector(0, -16, 43));
        ShardB->SetRelativeLocation(bWeapon ?
            FVector(0, 0, 22) : FVector(0, 16, 43));
    }
}

void AABFPItemActor::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    Elapsed += DeltaSeconds;

    if (bFloatAndSpin)
    {
        SetActorRotation(FRotator(0.0f, Elapsed * (bIsArtifactItem ? 40.0f : 28.0f), 0.0f));
        const float Lift = bIsArtifactItem ? 10.0f : 0.0f;
        const float HoverOffset = Lift + FMath::Sin(Elapsed * 2.2f) * (bIsArtifactItem ? 5.0f : 3.5f);
        const float CurZ = BaseHeightZ + HoverOffset;
        SetActorLocation(FVector(GetActorLocation().X, GetActorLocation().Y, CurZ));
        if (ContactShadowComp && bHasContactShadowMat)
        {
            const float ShPulse = BaseShadowScale * FMath::Clamp(1.0f - (HoverOffset / 75.0f), 0.72f, 1.05f);
            ContactShadowComp->SetRelativeLocation(FVector(0.0f, 0.0f, 1.2f - CurZ));
            ContactShadowComp->SetRelativeScale3D(FVector(ShPulse, ShPulse, 1.0f));
        }
    }

    if (AccentLight && AccentLight->IsVisible() && (bIsArtifactItem || bIsEgoMagicItem || bIsCursedItem))
    {
        const float Pulse = 1.0f + FMath::Sin(Elapsed * (bIsArtifactItem ? 4.2f : 2.6f)) * 0.22f;
        AccentLight->SetIntensity(BaseAccentIntensity * Pulse);
    }

    if (RarityBeamComp && RarityBeamComp->IsVisible())
    {
        const float SpirePulse = 1.0f + FMath::Sin(Elapsed * (bIsArtifactItem ? 3.8f : 2.5f)) * 0.18f;
        const float BaseHeight = bIsArtifactItem ? 1.45f : 0.95f;
        const float BaseWidth = bIsArtifactItem ? 0.032f : 0.022f;
        RarityBeamComp->SetWorldRotation(FRotator::ZeroRotator);
        RarityBeamComp->SetRelativeScale3D(FVector(BaseWidth * SpirePulse, BaseWidth * SpirePulse, BaseHeight * (0.95f + 0.08f * SpirePulse)));
    }
}
