#include "ABFPFirstPersonPawn.h"

#include "ABFPDungeonActor.h"
#include "ABFPVisualCatalog.h"
#include "Camera/CameraComponent.h"
#include "Components/InputComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "GameFramework/GameUserSettings.h"
#include "GameFramework/InputSettings.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "HAL/PlatformMisc.h"
#include "HAL/PlatformProcess.h"
#include "InputCoreTypes.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Sound/SoundBase.h"
#include "UObject/ConstructorHelpers.h"

AABFPFirstPersonPawn::AABFPFirstPersonPawn()
{
    PrimaryActorTick.bCanEverTick = true;
    AutoPossessPlayer = EAutoReceiveInput::Player0;
    bUseControllerRotationYaw = true;

    SceneRoot = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
    SetRootComponent(SceneRoot);

    Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("FirstPersonCamera"));
    Camera->SetupAttachment(SceneRoot);
    Camera->SetRelativeLocation(FVector(0.0f, 0.0f, CameraBaseHeight));
    Camera->bUsePawnControlRotation = true;

    Lantern = CreateDefaultSubobject<UPointLightComponent>(TEXT("Lantern"));
    Lantern->SetupAttachment(Camera);
    Lantern->SetRelativeLocation(FVector(52.0f, -18.0f, 8.0f));
    Lantern->SetUseInverseSquaredFalloff(false);
    Lantern->SetLightFalloffExponent(1.65f);
    Lantern->SetIntensity(6.8f);
    Lantern->SetAttenuationRadius(2600.0f);
    Lantern->SetSourceRadius(22.0f);
    Lantern->SpecularScale = 0.44f;
    Lantern->SetLightColor(FLinearColor(1.0f, 0.80f, 0.56f));
    Lantern->SetCastShadows(false);
    Lantern->LightingChannels.bChannel0 = true;
    Lantern->LightingChannels.bChannel1 = false;

    ViewModelFillLight = CreateDefaultSubobject<UPointLightComponent>(TEXT("ViewModelFillLight"));
    ViewModelFillLight->SetupAttachment(Camera);
    ViewModelFillLight->SetRelativeLocation(FVector(36.0f, -24.0f, 10.0f));
    ViewModelFillLight->SetUseInverseSquaredFalloff(false);
    ViewModelFillLight->SetLightFalloffExponent(1.25f);
    ViewModelFillLight->SetIntensity(1.30f);
    ViewModelFillLight->SetAttenuationRadius(220.0f);
    ViewModelFillLight->SetSourceRadius(14.0f);
    ViewModelFillLight->SpecularScale = 0.26f;
    ViewModelFillLight->SetLightColor(FLinearColor(1.0f, 0.80f, 0.56f));
    ViewModelFillLight->SetCastShadows(false);
    ViewModelFillLight->LightingChannels.bChannel0 = false;
    ViewModelFillLight->LightingChannels.bChannel1 = true;

    ViewModelMount = CreateDefaultSubobject<USceneComponent>(TEXT("ViewModelMount"));
    ViewModelMount->SetupAttachment(Camera);
    ViewModelMount->SetRelativeLocation(FVector(44.0f, 22.0f, -22.0f));

    HeldWeaponMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("HeldWeaponMesh"));
    HeldWeaponMesh->SetupAttachment(ViewModelMount);
    HeldWeaponMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    HeldWeaponMesh->SetCastShadow(false);
    HeldWeaponMesh->LightingChannels.bChannel0 = false;
    HeldWeaponMesh->LightingChannels.bChannel1 = true;
    HeldWeaponMesh->SetVisibility(false);

    LanternMount = CreateDefaultSubobject<USceneComponent>(TEXT("LanternMount"));
    LanternMount->SetupAttachment(Camera);
    LanternMount->SetRelativeLocation(FVector(44.0f, -22.0f, -24.0f));

    HeldLanternMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("HeldLanternMesh"));
    HeldLanternMesh->SetupAttachment(LanternMount);
    HeldLanternMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    HeldLanternMesh->SetCastShadow(false);
    HeldLanternMesh->LightingChannels.bChannel0 = false;
    HeldLanternMesh->LightingChannels.bChannel1 = true;
    HeldLanternMesh->SetVisibility(false);

    HeldTorchFlameMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("HeldTorchFlameMesh"));
    HeldTorchFlameMesh->SetupAttachment(HeldLanternMesh);
    HeldTorchFlameMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    HeldTorchFlameMesh->SetCastShadow(false);
    HeldTorchFlameMesh->LightingChannels.bChannel0 = false;
    HeldTorchFlameMesh->LightingChannels.bChannel1 = true;
    HeldTorchFlameMesh->SetRelativeLocation(FVector(0.0f, 0.0f, 44.5f));
    HeldTorchFlameMesh->SetRelativeScale3D(FVector(0.095f, 0.095f, 0.155f));
    HeldTorchFlameMesh->SetVisibility(false);
    static ConstructorHelpers::FObjectFinder<UStaticMesh> TorchFlameSphere(
        TEXT("/Engine/BasicShapes/Sphere.Sphere"));
    if (TorchFlameSphere.Succeeded())
    {
        HeldTorchFlameMesh->SetStaticMesh(TorchFlameSphere.Object);
    }

    HotbarSlots.SetNum(9);
}

void AABFPFirstPersonPawn::ApplyViewModelVariant(UStaticMeshComponent* MeshComp, const FABFPMeshVariant& Variant)
{
    if (!MeshComp) return;
    if (!Variant.IsValid())
    {
        MeshComp->SetVisibility(false);
        return;
    }
    MeshComp->EmptyOverrideMaterials();
    MeshComp->SetStaticMesh(Variant.Mesh);
    if (Variant.MaterialOverride)
    {
        MeshComp->SetMaterial(0, Variant.MaterialOverride);
    }
    MeshComp->SetRelativeLocation(Variant.LocationOffset);
    MeshComp->SetRelativeRotation(Variant.RotationOffset);
    MeshComp->SetRelativeScale3D(Variant.Scale);
    MeshComp->SetVisibility(true);
}

void AABFPFirstPersonPawn::ConfigureFirstPersonViewModels()
{
    if (!LoadedVisualCatalog) return;

    if (HeldTorchFlameMesh)
    {
        if (LoadedVisualCatalog->TorchFlameMesh)
        {
            HeldTorchFlameMesh->SetStaticMesh(LoadedVisualCatalog->TorchFlameMesh);
            HeldTorchFlameMesh->SetRelativeLocation(FVector(0.0f, 0.0f, 39.5f));
            HeldTorchFlameMesh->SetRelativeScale3D(FVector(0.11f, 0.11f, 0.145f));
            bUsingSculptedTorchFlame = true;
        }
        if (LoadedVisualCatalog->TorchFlameMaterial)
        {
            HeldTorchFlameMesh->SetMaterial(0, LoadedVisualCatalog->TorchFlameMaterial);
        }
    }

    UpdateEquippedViewModels(true);
}

void AABFPFirstPersonPawn::UpdateExploredLevelMap(bool bResetMap)
{
    if (bResetMap || ExploredMapDepth != CurrentSnapshot.DungeonDepth || CurrentSnapshot.Birth.bActive)
    {
        ExploredLevelMap.Reset();
        ExploredMapDepth = CurrentSnapshot.DungeonDepth;
    }
    if (CurrentSnapshot.Birth.bActive) return;

    const FABFPLevelMap& LM = CurrentSnapshot.LevelMap;
    if (LM.Width > 0 && LM.Height > 0 && LM.Tiles.Num() == LM.Width * LM.Height)
    {
        ExploredLevelMap.Reset();
        ExploredLevelMap.Reserve(LM.Tiles.Num() / 2);
        for (int32 Y = 0; Y < LM.Height; ++Y)
        {
            const int32 RowOffset = Y * LM.Width;
            for (int32 X = 0; X < LM.Width; ++X)
            {
                const EABFPTerrain T = static_cast<EABFPTerrain>(LM.Tiles[RowOffset + X]);
                if (T != EABFPTerrain::Unknown)
                {
                    ExploredLevelMap.Add(FIntPoint(LM.MinX + X, LM.MinY + Y), T);
                }
            }
        }
    }

    for (const FABFPCell& Cell : CurrentSnapshot.Cells)
    {
        if (Cell.Terrain != EABFPTerrain::Unknown)
        {
            ExploredLevelMap.Add(FIntPoint(Cell.X, Cell.Y), Cell.Terrain);
        }
    }
}

void AABFPFirstPersonPawn::UpdateEquippedViewModels(bool bForceRefresh)
{
    if (!LoadedVisualCatalog) return;

    /* Before the first authoritative snapshot (or demo inventory) arrives, show default showcase gear. */
    if (!bHaveAuthoritativeState && CurrentSnapshot.Inventory.IsEmpty())
    {
        if (bForceRefresh || LastEquippedLightKey != TEXT("SHOWCASE"))
        {
            LastEquippedLightKey = TEXT("SHOWCASE");
            ApplyViewModelVariant(HeldLanternMesh, LoadedVisualCatalog->FirstPersonLantern);
            if (HeldTorchFlameMesh) HeldTorchFlameMesh->SetVisibility(false);
            bHoldingLitTorch = false;
            ActiveLightColor = FLinearColor(1.0f, 0.80f, 0.56f);
            ActiveLightIntensity = 7.5f;
            ActiveLightRadius = 2600.0f;
            ActiveLightFlickerAmp = 0.035f;
        }
        if (bForceRefresh || LastEquippedWeaponKey != TEXT("SHOWCASE"))
        {
            LastEquippedWeaponKey = TEXT("SHOWCASE");
            ApplyViewModelVariant(HeldWeaponMesh, LoadedVisualCatalog->FirstPersonWeapon);
        }
        return;
    }

    const FABFPInventoryItem* EquippedWeapon = nullptr;
    const FABFPInventoryItem* EquippedLauncher = nullptr;
    const FABFPInventoryItem* EquippedLight = nullptr;

    for (const FABFPInventoryItem& Item : CurrentSnapshot.Inventory)
    {
        if (!Item.bEquipped) continue;
        const FString SlotLower = Item.SlotName.ToLower();
        if (!EquippedWeapon &&
            (Item.CategoryId == 6 || Item.CategoryId == 7 || Item.CategoryId == 8 || Item.CategoryId == 9 ||
             SlotLower.Contains(TEXT("wield"))))
        {
            EquippedWeapon = &Item;
        }
        else if (!EquippedLauncher &&
            (Item.CategoryId == 5 || SlotLower.Contains(TEXT("shoot"))))
        {
            EquippedLauncher = &Item;
        }
        else if (!EquippedLight &&
            (Item.CategoryId == 19 || SlotLower.Contains(TEXT("light"))))
        {
            EquippedLight = &Item;
        }
    }

    /* 1. Right-hand melee weapon (or equipped bow/crossbow/sling when unarmed) viewmodel */
    FString WeaponKey = TEXT("NONE");
    const FABFPMeshVariant* WeaponVariant = nullptr;
    FABFPMeshVariant SynthesizedWeaponVariant;
    if (EquippedWeapon)
    {
        const FString Lower = EquippedWeapon->Name.ToLower();
        auto PickOrFallback = [this](const FABFPMeshVariant& Preferred) -> const FABFPMeshVariant*
        {
            return Preferred.IsValid() ? &Preferred : &LoadedVisualCatalog->FirstPersonWeapon;
        };

        auto TryCatalogItemViewModel = [this, &SynthesizedWeaponVariant](const TCHAR* LookupName,
            const FVector& LocOffset, const FRotator& RotOffset, const FVector& ScaleVal) -> const FABFPMeshVariant*
        {
            FABFPEntity Probe;
            Probe.Type = EABFPEntityType::Object;
            Probe.CategoryId = 7; /* TV_HAFTED */
            Probe.Name = LookupName;
            if (const FABFPItemVisualEntry* Entry = LoadedVisualCatalog->FindItemVisual(Probe))
            {
                if (Entry->StaticMesh)
                {
                    SynthesizedWeaponVariant.Mesh = Entry->StaticMesh;
                    SynthesizedWeaponVariant.MaterialOverride = Entry->MaterialOverride;
                    SynthesizedWeaponVariant.LocationOffset = LocOffset;
                    SynthesizedWeaponVariant.RotationOffset = RotOffset;
                    SynthesizedWeaponVariant.Scale = ScaleVal;
                    return &SynthesizedWeaponVariant;
                }
            }
            return nullptr;
        };

        if (EquippedWeapon->CategoryId == 6 ||
            Lower.Contains(TEXT("pick")) || Lower.Contains(TEXT("shovel")) || Lower.Contains(TEXT("mattock")))
        {
            WeaponKey = TEXT("PICKAXE");
            WeaponVariant = PickOrFallback(LoadedVisualCatalog->FirstPersonPickaxe);
        }
        else if (Lower.Contains(TEXT("quarterstaff")) || Lower.Contains(TEXT("staff")))
        {
            WeaponKey = TEXT("STAFF");
            WeaponVariant = PickOrFallback(LoadedVisualCatalog->FirstPersonStaff);
        }
        else if (Lower.Contains(TEXT("axe")) || Lower.Contains(TEXT("hatchet")) || Lower.Contains(TEXT("lochaber")))
        {
            WeaponKey = TEXT("AXE");
            WeaponVariant = PickOrFallback(LoadedVisualCatalog->FirstPersonAxe);
        }
        else if (Lower.Contains(TEXT("whip")))
        {
            WeaponKey = TEXT("WHIP");
            WeaponVariant = TryCatalogItemViewModel(TEXT("whip"),
                FVector(6.0f, 3.0f, -6.0f), FRotator(-18.0f, -12.0f, 6.0f), FVector(0.42f));
            if (!WeaponVariant) WeaponVariant = PickOrFallback(LoadedVisualCatalog->FirstPersonMace);
        }
        else if (Lower.Contains(TEXT("flail")) || Lower.Contains(TEXT("morningstar")) ||
            Lower.Contains(TEXT("morning star")) || Lower.Contains(TEXT("ball-and-chain")))
        {
            WeaponKey = TEXT("FLAIL");
            WeaponVariant = TryCatalogItemViewModel(TEXT("flail"),
                FVector(6.0f, 3.0f, -6.0f), FRotator(-14.0f, -10.0f, 8.0f), FVector(0.42f));
            if (!WeaponVariant) WeaponVariant = PickOrFallback(LoadedVisualCatalog->FirstPersonMace);
        }
        else if (EquippedWeapon->CategoryId == 7 ||
            Lower.Contains(TEXT("mace")) || Lower.Contains(TEXT("hammer")) ||
            Lower.Contains(TEXT("club")) || Lower.Contains(TEXT("maul")) ||
            Lower.Contains(TEXT("lucerne")) || Lower.Contains(TEXT("moondust")))
        {
            WeaponKey = TEXT("MACE");
            WeaponVariant = PickOrFallback(LoadedVisualCatalog->FirstPersonMace);
        }
        else if (EquippedWeapon->CategoryId == 8 ||
            Lower.Contains(TEXT("spear")) || Lower.Contains(TEXT("pike")) || Lower.Contains(TEXT("halberd")) ||
            Lower.Contains(TEXT("trident")) || Lower.Contains(TEXT("lance")) || Lower.Contains(TEXT("glaive")) ||
            Lower.Contains(TEXT("scythe")) || Lower.Contains(TEXT("fauchard")) ||
            Lower.Contains(TEXT("gisarme")) || Lower.Contains(TEXT("ranseur")))
        {
            WeaponKey = TEXT("SPEAR");
            WeaponVariant = PickOrFallback(LoadedVisualCatalog->FirstPersonSpear);
        }
        else if (Lower.Contains(TEXT("dagger")) || Lower.Contains(TEXT("knife")) || Lower.Contains(TEXT("dirk")) ||
            Lower.Contains(TEXT("gauche")) || Lower.Contains(TEXT("stiletto")) || Lower.Contains(TEXT("scalpel")) ||
            Lower.Contains(TEXT("baselard")) || Lower.Contains(TEXT("tanto")))
        {
            WeaponKey = TEXT("DAGGER");
            WeaponVariant = PickOrFallback(LoadedVisualCatalog->FirstPersonDagger);
        }
        else
        {
            WeaponKey = TEXT("SWORD");
            WeaponVariant = &LoadedVisualCatalog->FirstPersonWeapon;
            const bool bLooksLikeSword = Lower.Contains(TEXT("sword")) || Lower.Contains(TEXT("blade")) ||
                Lower.Contains(TEXT("rapier")) || Lower.Contains(TEXT("sabre")) ||
                Lower.Contains(TEXT("scimitar")) || Lower.Contains(TEXT("cutlass")) ||
                Lower.Contains(TEXT("katana")) || Lower.Contains(TEXT("tulwar")) ||
                Lower.Contains(TEXT("estoc")) || Lower.Contains(TEXT("claymore")) ||
                Lower.Contains(TEXT("zweihander")) || Lower.Contains(TEXT("falchion"));
            if (!bLooksLikeSword)
            {
                const FString AuditKey = FString::Printf(TEXT("VM_W:%s"), *EquippedWeapon->Name);
                if (!LoggedViewModelAuditKeys.Contains(AuditKey))
                {
                    LoggedViewModelAuditKeys.Add(AuditKey);
                    UE_LOG(LogTemp, Warning,
                        TEXT("[ABFP VisualAudit] DEFAULT_WEAPON_VIEWMODEL name=\"%s\" tval=%d fallback=\"FirstPersonWeapon(Sword)\""),
                        *EquippedWeapon->Name, EquippedWeapon->CategoryId);
                }
            }
        }
    }
    else if (EquippedLauncher)
    {
        const FString Lower = EquippedLauncher->Name.ToLower();
        if (Lower.Contains(TEXT("sling")) && LoadedVisualCatalog->FirstPersonSling.IsValid())
        {
            WeaponKey = TEXT("SLING");
            WeaponVariant = &LoadedVisualCatalog->FirstPersonSling;
        }
        else if (Lower.Contains(TEXT("crossbow")) && LoadedVisualCatalog->FirstPersonCrossbow.IsValid())
        {
            WeaponKey = TEXT("CROSSBOW");
            WeaponVariant = &LoadedVisualCatalog->FirstPersonCrossbow;
        }
        else if (LoadedVisualCatalog->FirstPersonBow.IsValid())
        {
            WeaponKey = TEXT("BOW");
            WeaponVariant = &LoadedVisualCatalog->FirstPersonBow;
        }
    }

    if (bForceRefresh || WeaponKey != LastEquippedWeaponKey)
    {
        LastEquippedWeaponKey = WeaponKey;
        if (WeaponVariant && WeaponVariant->IsValid())
        {
            ApplyViewModelVariant(HeldWeaponMesh, *WeaponVariant);
        }
        else if (HeldWeaponMesh)
        {
            HeldWeaponMesh->SetVisibility(false);
        }
    }

    if (Dungeon)
    {
        EABFPWeaponImpactStyle ImpactStyle = EABFPWeaponImpactStyle::Slash;
        const FString ActiveWeaponLower = EquippedWeapon
            ? EquippedWeapon->Name.ToLower()
            : (EquippedLauncher ? EquippedLauncher->Name.ToLower() : FString());

        if (ActiveWeaponLower.Contains(TEXT("fire")) || ActiveWeaponLower.Contains(TEXT("flame")) ||
            ActiveWeaponLower.Contains(TEXT("burning")) || ActiveWeaponLower.Contains(TEXT("hellfire")))
        {
            ImpactStyle = EABFPWeaponImpactStyle::FireBrand;
        }
        else if (ActiveWeaponLower.Contains(TEXT("frost")) || ActiveWeaponLower.Contains(TEXT("cold")) ||
                 ActiveWeaponLower.Contains(TEXT("ice")) || ActiveWeaponLower.Contains(TEXT("freezing")))
        {
            ImpactStyle = EABFPWeaponImpactStyle::ColdBrand;
        }
        else if (ActiveWeaponLower.Contains(TEXT("shock")) || ActiveWeaponLower.Contains(TEXT("lightning")) ||
                 ActiveWeaponLower.Contains(TEXT("elec")) || ActiveWeaponLower.Contains(TEXT("thunder")))
        {
            ImpactStyle = EABFPWeaponImpactStyle::ElecBrand;
        }
        else if (ActiveWeaponLower.Contains(TEXT("acid")) || ActiveWeaponLower.Contains(TEXT("venom")) ||
                 ActiveWeaponLower.Contains(TEXT("poison")) || ActiveWeaponLower.Contains(TEXT("melting")))
        {
            ImpactStyle = EABFPWeaponImpactStyle::AcidPois;
        }
        else if (ActiveWeaponLower.Contains(TEXT("holy")) || ActiveWeaponLower.Contains(TEXT("blessed")) ||
                 ActiveWeaponLower.Contains(TEXT("westernesse")) || ActiveWeaponLower.Contains(TEXT("gondolin")) ||
                 ActiveWeaponLower.Contains(TEXT("slay evil")) || ActiveWeaponLower.Contains(TEXT("starlight")) ||
                 ActiveWeaponLower.Contains(TEXT("light")))
        {
            ImpactStyle = EABFPWeaponImpactStyle::HolyArcane;
        }
        else if (WeaponKey == TEXT("AXE") || WeaponKey == TEXT("PICKAXE"))
        {
            ImpactStyle = EABFPWeaponImpactStyle::Cleave;
        }
        else if (WeaponKey == TEXT("MACE") || WeaponKey == TEXT("FLAIL") ||
                 WeaponKey == TEXT("WHIP") || WeaponKey == TEXT("STAFF"))
        {
            ImpactStyle = EABFPWeaponImpactStyle::Crush;
        }
        else if (WeaponKey == TEXT("DAGGER") || WeaponKey == TEXT("SPEAR") ||
                 WeaponKey == TEXT("BOW") || WeaponKey == TEXT("CROSSBOW") || WeaponKey == TEXT("SLING"))
        {
            ImpactStyle = EABFPWeaponImpactStyle::Pierce;
        }
        else
        {
            ImpactStyle = EABFPWeaponImpactStyle::Slash;
        }
        Dungeon->SetPlayerWeaponImpactStyle(ImpactStyle);
    }

    /* 2. Left-hand light source viewmodel & dynamic illumination */
    UpdateFuelFromEquipment(EquippedLight);

    FString LightKey = TEXT("NONE");
    if (EquippedLight)
    {
        const FString Lower = EquippedLight->Name.ToLower();
        const bool bOutOfFuel = Lower.Contains(TEXT("(0 turns")) ||
            Lower.Contains(TEXT("0 turns of light")) || Lower.Contains(TEXT("(empty)"));

        if (Lower.Contains(TEXT("phial")) || Lower.Contains(TEXT("arkenstone")) ||
            Lower.Contains(TEXT("palantir")) || Lower.Contains(TEXT("elendil")) ||
            Lower.Contains(TEXT("galadriel")) || Lower.Contains(TEXT("thrain")) ||
            Lower.Contains(TEXT("star of")))
        {
            LightKey = TEXT("ARTIFACT");
        }
        else if (Lower.Contains(TEXT("torch")))
        {
            LightKey = bOutOfFuel ? TEXT("TORCH_EMPTY") : TEXT("TORCH_LIT");
        }
        else
        {
            LightKey = bOutOfFuel ? TEXT("LANTERN_EMPTY") : TEXT("LANTERN_LIT");
        }
    }

    if (bForceRefresh || LightKey != LastEquippedLightKey)
    {
        LastEquippedLightKey = LightKey;
        if (LightKey == TEXT("NONE"))
        {
            if (HeldLanternMesh) HeldLanternMesh->SetVisibility(false);
            if (HeldTorchFlameMesh) HeldTorchFlameMesh->SetVisibility(false);
            bHoldingLitTorch = false;
            ActiveLightColor = FLinearColor(0.55f, 0.62f, 0.78f);
            ActiveLightIntensity = 0.55f;
            ActiveLightRadius = 650.0f;
            ActiveLightFlickerAmp = 0.0f;
        }
        else if (LightKey == TEXT("TORCH_LIT") || LightKey == TEXT("TORCH_EMPTY"))
        {
            const FABFPMeshVariant& Variant = LoadedVisualCatalog->FirstPersonTorch.IsValid()
                ? LoadedVisualCatalog->FirstPersonTorch
                : LoadedVisualCatalog->FirstPersonLantern;
            ApplyViewModelVariant(HeldLanternMesh, Variant);
            bHoldingLitTorch = (LightKey == TEXT("TORCH_LIT"));
            if (HeldTorchFlameMesh) HeldTorchFlameMesh->SetVisibility(bHoldingLitTorch);
            if (bHoldingLitTorch)
            {
                ActiveLightColor = FLinearColor(1.0f, 0.64f, 0.24f);
                ActiveLightIntensity = 6.2f;
                ActiveLightRadius = 2050.0f;
                ActiveLightFlickerAmp = 0.075f;
            }
            else
            {
                ActiveLightColor = FLinearColor(0.55f, 0.62f, 0.78f);
                ActiveLightIntensity = 0.55f;
                ActiveLightRadius = 650.0f;
                ActiveLightFlickerAmp = 0.0f;
            }
        }
        else if (LightKey == TEXT("ARTIFACT"))
        {
            const FABFPMeshVariant& Variant = LoadedVisualCatalog->FirstPersonArtifactLight.IsValid()
                ? LoadedVisualCatalog->FirstPersonArtifactLight
                : LoadedVisualCatalog->FirstPersonLantern;
            ApplyViewModelVariant(HeldLanternMesh, Variant);
            if (HeldTorchFlameMesh) HeldTorchFlameMesh->SetVisibility(false);
            bHoldingLitTorch = false;
            ActiveLightColor = FLinearColor(0.76f, 0.90f, 1.0f);
            ActiveLightIntensity = 9.2f;
            ActiveLightRadius = 3300.0f;
            ActiveLightFlickerAmp = 0.015f;
        }
        else
        {
            ApplyViewModelVariant(HeldLanternMesh, LoadedVisualCatalog->FirstPersonLantern);
            if (HeldTorchFlameMesh) HeldTorchFlameMesh->SetVisibility(false);
            bHoldingLitTorch = false;
            if (LightKey == TEXT("LANTERN_LIT"))
            {
                ActiveLightColor = FLinearColor(1.0f, 0.80f, 0.56f);
                ActiveLightIntensity = 7.8f;
                ActiveLightRadius = 2650.0f;
                ActiveLightFlickerAmp = 0.035f;
            }
            else
            {
                ActiveLightColor = FLinearColor(0.55f, 0.62f, 0.78f);
                ActiveLightIntensity = 0.55f;
                ActiveLightRadius = 650.0f;
                ActiveLightFlickerAmp = 0.0f;
            }
        }
    }
}

bool AABFPFirstPersonPawn::IsFullscreenWindowMode() const
{
    if (const UGameUserSettings* UserSettings = GEngine ? GEngine->GetGameUserSettings() : nullptr)
    {
        return UserSettings->GetFullscreenMode() != EWindowMode::Windowed;
    }
    return false;
}

void AABFPFirstPersonPawn::ApplyStandaloneDisplayDefaults()
{
    if (GIsEditor) return;
    if (FParse::Param(FCommandLine::Get(), TEXT("windowed"))) return;

    if (UGameUserSettings* UserSettings = GEngine ? GEngine->GetGameUserSettings() : nullptr)
    {
        if (UserSettings->GetFullscreenMode() == EWindowMode::WindowedFullscreen)
        {
            const FIntPoint DesktopRes = UserSettings->GetDesktopResolution();
            if (DesktopRes.X >= 640 && DesktopRes.Y >= 480 &&
                UserSettings->GetScreenResolution() != DesktopRes)
            {
                UserSettings->SetScreenResolution(DesktopRes);
                UserSettings->ApplyResolutionSettings(false);
            }
        }
    }
}

void AABFPFirstPersonPawn::ToggleFullscreenMode()
{
    if (UGameUserSettings* UserSettings = GEngine ? GEngine->GetGameUserSettings() : nullptr)
    {
        const bool bCurrentlyFullscreen = (UserSettings->GetFullscreenMode() != EWindowMode::Windowed);
        if (bCurrentlyFullscreen)
        {
            UserSettings->SetFullscreenMode(EWindowMode::Windowed);
            UserSettings->SetScreenResolution(FIntPoint(1280, 720));
        }
        else
        {
            const FIntPoint DesktopRes = UserSettings->GetDesktopResolution();
            UserSettings->SetFullscreenMode(EWindowMode::WindowedFullscreen);
            if (DesktopRes.X >= 640 && DesktopRes.Y >= 480)
            {
                UserSettings->SetScreenResolution(DesktopRes);
            }
        }
        UserSettings->ApplySettings(false);
        UserSettings->SaveSettings();
    }
}

void AABFPFirstPersonPawn::SaveAndQuitGame()
{
    StopRunning();
    StopAutoExplore();
    StopSmartRest();
    if (bLiveMode && bHaveAuthoritativeState && !CurrentSnapshot.bPlayerDead &&
        !CurrentSnapshot.Birth.bActive && NetworkClient.IsConnected())
    {
        NetworkClient.SendCommand(TEXT("SAVE"));
        if (ManagedHostProcess.IsValid())
        {
            FPlatformProcess::Sleep(0.18f);
        }
    }
    NetworkClient.Disconnect();
    ShutdownManagedHost();

    APlayerController* TargetPC = Cast<APlayerController>(GetController());
    UKismetSystemLibrary::QuitGame(this, TargetPC, EQuitPreference::Quit, false);
}

bool AABFPFirstPersonPawn::FindBundledHostExecutable(FString& OutExePath, FString& OutWorkingDir) const
{
    OutExePath.Reset();
    OutWorkingDir.Reset();

#if PLATFORM_WINDOWS
    const FString ExeName = TEXT("angband-host.exe");
#else
    const FString ExeName = TEXT("angband-host");
#endif

    TArray<FString> Candidates;
    Candidates.Add(FPaths::Combine(FPaths::RootDir(), TEXT("AngbandHost"), ExeName));
    Candidates.Add(FPaths::Combine(FPaths::ProjectDir(), TEXT("AngbandHost"), ExeName));
    Candidates.Add(FPaths::Combine(FPlatformProcess::BaseDir(), TEXT("AngbandHost"), ExeName));
    Candidates.Add(FPaths::Combine(FPlatformProcess::BaseDir(), TEXT(".."), TEXT(".."), TEXT(".."), TEXT("AngbandHost"), ExeName));
    Candidates.Add(FPaths::Combine(FPaths::ProjectDir(), TEXT(".."), TEXT("build-angband-win64"), TEXT("dist"), ExeName));

    IFileManager& FileMgr = IFileManager::Get();
    for (const FString& RawCandidate : Candidates)
    {
        const FString FullExe = FPaths::ConvertRelativePathToFull(RawCandidate);
        if (!FileMgr.FileExists(*FullExe)) continue;

        const FString HostDir = FPaths::GetPath(FullExe);
        const FString GamedataProbe = FPaths::Combine(HostDir, TEXT("lib"), TEXT("gamedata"), TEXT("monster.txt"));
        if (!FileMgr.FileExists(*GamedataProbe)) continue;

        OutExePath = FullExe;
        OutWorkingDir = HostDir;
        return true;
    }
    return false;
}

FString AABFPFirstPersonPawn::ResolveBundledPlayerName(const FString& UserDir, const FString& SaveDir) const
{
    auto SanitizeName = [](const FString& Raw) -> FString
    {
        FString Clean;
        const FString Trimmed = Raw.TrimStartAndEnd();
        for (int32 Idx = 0; Idx < Trimmed.Len() && Clean.Len() < 31; ++Idx)
        {
            const TCHAR Ch = Trimmed[Idx];
            if (FChar::IsAlnum(Ch) || Ch == TEXT(' ') || Ch == TEXT('-') || Ch == TEXT('_') || Ch == TEXT('\''))
            {
                Clean.AppendChar(Ch);
            }
        }
        return Clean.TrimStartAndEnd();
    };

    IFileManager& FileMgr = IFileManager::Get();
    const FString MarkerPath = FPaths::Combine(UserDir, TEXT("abfp_last_save.txt"));
    FString MarkerContent;
    if (FileMgr.FileExists(*MarkerPath) && FFileHelper::LoadFileToString(MarkerContent, *MarkerPath))
    {
        TArray<FString> MarkerLines;
        MarkerContent.ParseIntoArrayLines(MarkerLines, true);
        if (MarkerLines.Num() > 0)
        {
            const FString CandidateName = SanitizeName(MarkerLines[0]);
            if (!CandidateName.IsEmpty() && FileMgr.FileExists(*FPaths::Combine(SaveDir, CandidateName)))
            {
                return CandidateName;
            }
        }
    }

    TArray<FString> SaveFiles;
    FileMgr.FindFiles(SaveFiles, *FPaths::Combine(SaveDir, TEXT("*")), true, false);
    FDateTime LatestTime = FDateTime::MinValue();
    FString LatestName;
    for (const FString& FileName : SaveFiles)
    {
        if (FileName.StartsWith(TEXT(".")) ||
            FileName.EndsWith(TEXT(".new"), ESearchCase::IgnoreCase) ||
            FileName.EndsWith(TEXT(".old"), ESearchCase::IgnoreCase) ||
            FileName.EndsWith(TEXT(".panic"), ESearchCase::IgnoreCase))
        {
            continue;
        }
        const FString CleanFile = SanitizeName(FileName);
        if (CleanFile.IsEmpty()) continue;
        const FDateTime Stamp = FileMgr.GetTimeStamp(*FPaths::Combine(SaveDir, FileName));
        if (LatestName.IsEmpty() || Stamp > LatestTime)
        {
            LatestTime = Stamp;
            LatestName = CleanFile;
        }
    }
    if (!LatestName.IsEmpty())
    {
        return LatestName;
    }

    return TEXT("ABFPPlayer");
}

bool AABFPFirstPersonPawn::TryLaunchBundledHost()
{
    bAttemptedAutoLaunchHost = true;

    if (!bAutoLaunchLocalHost) return false;
    if (FParse::Param(FCommandLine::Get(), TEXT("NoAutoHost"))) return false;
    if (!HostAddress.Equals(TEXT("127.0.0.1")) &&
        !HostAddress.Equals(TEXT("localhost"), ESearchCase::IgnoreCase))
    {
        return false;
    }
    if (ManagedHostProcess.IsValid() && FPlatformProcess::IsProcRunning(ManagedHostProcess))
    {
        return true;
    }

    FString ExePath;
    FString WorkingDir;
    if (!FindBundledHostExecutable(ExePath, WorkingDir))
    {
        UE_LOG(LogTemp, Log, TEXT("ABFP: No bundled AngbandHost executable found; skipping auto-launch."));
        return false;
    }

    FString UserDataRoot = FPaths::Combine(FPlatformProcess::UserSettingsDir(), TEXT("AngbandFirstPerson"));
    if (UserDataRoot.IsEmpty() || FPlatformProcess::UserSettingsDir() == nullptr || FPlatformProcess::UserSettingsDir()[0] == 0)
    {
        UserDataRoot = FPaths::Combine(FPaths::ProjectSavedDir(), TEXT("AngbandData"));
    }
    UserDataRoot = FPaths::ConvertRelativePathToFull(UserDataRoot);

    auto PrepareNativeDir = [](const FString& DirPath) -> FString
    {
        IFileManager::Get().MakeDirectory(*DirPath, true);
        FString NativeDir = FPaths::ConvertRelativePathToFull(DirPath);
        FPaths::MakePlatformFilename(NativeDir);
        while (NativeDir.EndsWith(TEXT("\\")) || NativeDir.EndsWith(TEXT("/")))
        {
            NativeDir.LeftChopInline(1);
        }
        return NativeDir;
    };

    const FString UserDir = PrepareNativeDir(FPaths::Combine(UserDataRoot, TEXT("user")));
    const FString SaveDir = PrepareNativeDir(FPaths::Combine(UserDataRoot, TEXT("save")));
    const FString ScoresDir = PrepareNativeDir(FPaths::Combine(UserDataRoot, TEXT("scores")));
    const FString PanicDir = PrepareNativeDir(FPaths::Combine(UserDataRoot, TEXT("panic")));
    const FString ArchiveDir = PrepareNativeDir(FPaths::Combine(UserDataRoot, TEXT("archive")));

    const FString ResolvedName = ResolveBundledPlayerName(UserDir, SaveDir);

    FPlatformMisc::SetEnvironmentVar(TEXT("ABFP_HEADLESS"), TEXT("1"));
    FPlatformMisc::SetEnvironmentVar(TEXT("ABFP_CLIENT_BIRTH"), TEXT("1"));
    FPlatformMisc::SetEnvironmentVar(TEXT("ABFP_BIND_ADDRESS"), *HostAddress);

    FString NativeExe = ExePath;
    FPaths::MakePlatformFilename(NativeExe);
    FString NativeWorkDir = WorkingDir;
    FPaths::MakePlatformFilename(NativeWorkDir);

    const FString HostArgs = FString::Printf(
        TEXT("-mtest \"-duser=%s\" \"-dsave=%s\" \"-dscores=%s\" \"-dpanic=%s\" \"-darchive=%s\" \"-u%s\""),
        *UserDir, *SaveDir, *ScoresDir, *PanicDir, *ArchiveDir, *ResolvedName);

    uint32 HostPid = 0;
    ManagedHostProcess = FPlatformProcess::CreateProc(
        *NativeExe,
        *HostArgs,
        false,  /* bLaunchDetached */
        true,   /* bLaunchHidden */
        true,   /* bLaunchReallyHidden */
        &HostPid,
        0,
        *NativeWorkDir,
        nullptr,
        nullptr);

    if (!ManagedHostProcess.IsValid())
    {
        UE_LOG(LogTemp, Warning, TEXT("ABFP: Failed to launch bundled Angband host: %s"), *NativeExe);
        return false;
    }

    UE_LOG(LogTemp, Log, TEXT("ABFP: Launched bundled Angband host (PID %u): %s %s"),
        HostPid, *NativeExe, *HostArgs);
    return true;
}

void AABFPFirstPersonPawn::ShutdownManagedHost()
{
    if (!ManagedHostProcess.IsValid()) return;
    if (FPlatformProcess::IsProcRunning(ManagedHostProcess))
    {
        FPlatformProcess::TerminateProc(ManagedHostProcess, true);
    }
    FPlatformProcess::CloseProc(ManagedHostProcess);
    ManagedHostProcess.Reset();
    bWaitingForManagedHost = false;
}

void AABFPFirstPersonPawn::BeginPlay()
{
    Super::BeginPlay();
    ApplyStandaloneDisplayDefaults();

    TargetControlYaw = -90.0f;
    CurrentControlYaw = -90.0f;
    if (APlayerController* PC = Cast<APlayerController>(GetController()))
    {
        PC->SetControlRotation(FRotator(0.0f, CurrentControlYaw, 0.0f));
    }

    if (!VisualCatalogAsset.IsNull())
    {
        LoadedVisualCatalog = VisualCatalogAsset.LoadSynchronous();
        if (LoadedVisualCatalog)
        {
            UE_LOG(LogTemp, Log, TEXT("ABFP: Loaded visual catalog %s"), *LoadedVisualCatalog->GetName());
        }
        else
        {
            UE_LOG(LogTemp, Warning, TEXT("ABFP: VisualCatalogAsset %s not found; using procedural fallback."),
                *VisualCatalogAsset.ToString());
        }
    }

    ConfigureFirstPersonViewModels();

    FActorSpawnParameters Params;
    Params.Owner = this;
    Dungeon = GetWorld()->SpawnActor<AABFPDungeonActor>(
        AABFPDungeonActor::StaticClass(), FVector::ZeroVector,
        FRotator::ZeroRotator, Params);

    if (Dungeon && LoadedVisualCatalog)
    {
        Dungeon->SetVisualCatalog(LoadedVisualCatalog);
    }

    bLiveMode = false;
    bAttemptedAutoLaunchHost = false;
    bWaitingForManagedHost = false;
    bPauseReturnToBirth = false;
    bOfflineDemoInitialized = false;
    ReconnectRetrySeconds = 3.0f;
    InitialConnectGraceSeconds = 0.35f;

    if (NetworkClient.BeginConnect(HostAddress, HostPort))
    {
        if (NetworkClient.IsConnected())
        {
            bLiveMode = true;
            InitialConnectGraceSeconds = 0.0f;
            AddStatusMessage(FString::Printf(TEXT("Connected to Angband host %s:%d. Waiting for state..."),
                *HostAddress, HostPort));
        }
    }
    else if (TryLaunchBundledHost())
    {
        bWaitingForManagedHost = true;
        InitialConnectGraceSeconds = 5.0f;
        ReconnectRetrySeconds = 0.15f;
        AddStatusMessage(TEXT("Starting bundled Angband 4.2.6 engine..."));
    }
    else
    {
        InitialConnectGraceSeconds = 0.0f;
        StartOfflineShowcase();
    }
}

void AABFPFirstPersonPawn::StartOfflineShowcase()
{
    if (bOfflineDemoInitialized || bHaveAuthoritativeState || bLiveMode) return;
    bOfflineDemoInitialized = true;
    BuildDemoSnapshot();
    UpdateExploredLevelMap(true);
    UpdateEquippedViewModels(true);
    const float GridCellSize = Dungeon ? Dungeon->CellSize : 400.0f;
    SetActorLocation(FVector(CurrentSnapshot.PlayerX * GridCellSize,
        CurrentSnapshot.PlayerY * GridCellSize, 0.0f));
    TargetPawnLocation = GetActorLocation();
    if (Dungeon) Dungeon->ApplySnapshot(CurrentSnapshot);
    AppendMessages(CurrentSnapshot.Messages);
}

void AABFPFirstPersonPawn::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    LanternElapsed += DeltaSeconds;
    if (LanternElapsed > 6283.1853f)
    {
        LanternElapsed = FMath::Fmod(LanternElapsed, 6283.1853f);
    }
    PlayerDamageFlashSeconds = FMath::Max(0.0f, PlayerDamageFlashSeconds - DeltaSeconds);
    ThreatIndicatorSeconds = FMath::Max(0.0f, ThreatIndicatorSeconds - DeltaSeconds);
    for (int32 CalloutIdx = CombatCallouts.Num() - 1; CalloutIdx >= 0; --CalloutIdx)
    {
        CombatCallouts[CalloutIdx].Age += DeltaSeconds;
        if (CombatCallouts[CalloutIdx].Age >= CombatCallouts[CalloutIdx].Duration)
        {
            CombatCallouts.RemoveAtSwap(CalloutIdx);
        }
    }
    AttackSwingSeconds = FMath::Max(0.0f, AttackSwingSeconds - (HitStopSeconds > 0.0f ? 0.0f : DeltaSeconds));
    HitStopSeconds = FMath::Max(0.0f, HitStopSeconds - DeltaSeconds);
    SpellCastFlashSeconds = FMath::Max(0.0f, SpellCastFlashSeconds - DeltaSeconds);
    CameraTrauma = FMath::Max(0.0f, CameraTrauma - DeltaSeconds * 3.4f);
    CameraKickPitch = FMath::FInterpTo(CameraKickPitch, 0.0f, DeltaSeconds, 14.0f);
    CameraKickRoll = FMath::FInterpTo(CameraKickRoll, 0.0f, DeltaSeconds, 14.0f);
    NewCharConfirmSeconds = FMath::Max(0.0f, NewCharConfirmSeconds - DeltaSeconds);
    DeleteSaveConfirmSeconds = FMath::Max(0.0f, DeleteSaveConfirmSeconds - DeltaSeconds);
    if (DeleteSaveConfirmSeconds <= 0.0f) DeleteSaveConfirmIndex = INDEX_NONE;

    if (IsTypingCharacterName())
    {
        TickCharacterNameInput();
    }
    else if (IsLetterMenuActive())
    {
        TickMenuLetterInput();
    }
    else if (ActiveMenu == EABFPMenuMode::None && !CurrentSnapshot.Birth.bActive && !CurrentSnapshot.bPlayerDead)
    {
        if (APlayerController* HotbarPC = Cast<APlayerController>(GetController()))
        {
            const bool bMod = HotbarPC->IsInputKeyDown(EKeys::LeftControl) || HotbarPC->IsInputKeyDown(EKeys::RightControl) ||
                HotbarPC->IsInputKeyDown(EKeys::LeftAlt) || HotbarPC->IsInputKeyDown(EKeys::RightAlt) ||
                HotbarPC->IsInputKeyDown(EKeys::LeftShift) || HotbarPC->IsInputKeyDown(EKeys::RightShift);
            if (!bMod)
            {
                static const FKey HotbarKeys[9] = {
                    EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four, EKeys::Five,
                    EKeys::Six, EKeys::Seven, EKeys::Eight, EKeys::Nine
                };
                for (int32 SlotIdx = 0; SlotIdx < 9; ++SlotIdx)
                {
                    if (HotbarPC->WasInputKeyJustPressed(HotbarKeys[SlotIdx]))
                    {
                        ExecuteHotbarSlot(SlotIdx);
                        break;
                    }
                }
            }
        }
    }

    /* Smoothly interpolate discrete 45/90-degree pure-keyboard turns. */
    if (!FMath::IsNearlyEqual(CurrentControlYaw, TargetControlYaw, 0.1f))
    {
        const FRotator InterpRot = FMath::RInterpTo(
            FRotator(0.0f, CurrentControlYaw, 0.0f),
            FRotator(0.0f, TargetControlYaw, 0.0f),
            DeltaSeconds, 14.0f);
        CurrentControlYaw = InterpRot.Yaw;
        if (FMath::Abs(FMath::FindDeltaAngleDegrees(CurrentControlYaw, TargetControlYaw)) < 0.25f)
        {
            CurrentControlYaw = TargetControlYaw;
        }
    }

    /* Pure-keyboard controls: keep free-look offsets zeroed. */
    bFreeLooking = false;
    FreeLookYawOffset = 0.0f;
    FreeLookPitchOffset = 0.0f;

    if (bAwaitingServerTurn)
    {
        AwaitingTurnSeconds += DeltaSeconds;
        if (AwaitingTurnSeconds > 5.0f)
        {
            bAwaitingServerTurn = false;
            AwaitingTurnSeconds = 0.0f;
            if (bIsRunning) StopRunning();
            if (bAutoExploring) StopAutoExplore();
            if (bSmartResting) StopSmartRest();
        }
    }

    const EABFPConnectionState PrevConnState = NetworkClient.GetConnectionState();
    const EABFPConnectionState ConnState = NetworkClient.TickConnect();

    if (PrevConnState == EABFPConnectionState::Connecting &&
        ConnState == EABFPConnectionState::Connected)
    {
        bLiveMode = true;
        bWaitingForManagedHost = false;
        bHaveAuthoritativeState = false;
        bAwaitingServerTurn = false;
        AwaitingTurnSeconds = 0.0f;
        bInterpolatingMove = false;
        if (bIsRunning) StopRunning();
        InitialConnectGraceSeconds = 0.0f;
        AddStatusMessage(FString::Printf(TEXT("Connected to Angband host %s:%d"),
            *HostAddress, HostPort));
    }
    else if (PrevConnState == EABFPConnectionState::Connecting &&
        ConnState == EABFPConnectionState::Disconnected)
    {
        if (!bLiveMode && !bHaveAuthoritativeState && !bAttemptedAutoLaunchHost && TryLaunchBundledHost())
        {
            bWaitingForManagedHost = true;
            InitialConnectGraceSeconds = 5.0f;
            ReconnectRetrySeconds = 0.15f;
            AddStatusMessage(TEXT("Starting bundled Angband 4.2.6 engine..."));
        }
        else if (bWaitingForManagedHost && InitialConnectGraceSeconds > 0.0f)
        {
            ReconnectRetrySeconds = 0.15f;
        }
        else
        {
            ReconnectRetrySeconds = bLiveMode ? 1.5f : 3.0f;
        }
    }

    if (ConnState != EABFPConnectionState::Connected)
    {
        if (bLiveMode && bHaveAuthoritativeState)
        {
            bHaveAuthoritativeState = false;
            bAwaitingServerTurn = false;
            AwaitingTurnSeconds = 0.0f;
            if (bIsRunning) StopRunning();
            ReconnectRetrySeconds = 1.0f;
            AddStatusMessage(TEXT("Disconnected from Angband host. Reconnecting..."));
        }

        if (bWaitingForManagedHost && InitialConnectGraceSeconds > 0.0f)
        {
            InitialConnectGraceSeconds -= DeltaSeconds;
            if (InitialConnectGraceSeconds <= 0.0f)
            {
                bWaitingForManagedHost = false;
                if (!bLiveMode && !bHaveAuthoritativeState && !bOfflineDemoInitialized)
                {
                    StartOfflineShowcase();
                }
            }
        }

        if (ConnState == EABFPConnectionState::Connecting)
        {
            if (!bWaitingForManagedHost && InitialConnectGraceSeconds > 0.0f)
            {
                InitialConnectGraceSeconds -= DeltaSeconds;
                if (InitialConnectGraceSeconds <= 0.0f && !bLiveMode && !bHaveAuthoritativeState && !bOfflineDemoInitialized)
                {
                    if (!bAttemptedAutoLaunchHost && TryLaunchBundledHost())
                    {
                        bWaitingForManagedHost = true;
                        InitialConnectGraceSeconds = 5.0f;
                        ReconnectRetrySeconds = 0.15f;
                        AddStatusMessage(TEXT("Starting bundled Angband 4.2.6 engine..."));
                    }
                    else
                    {
                        StartOfflineShowcase();
                    }
                }
            }
        }
        else
        {
            if (!bWaitingForManagedHost && !bLiveMode && !bHaveAuthoritativeState && !bOfflineDemoInitialized)
            {
                if (!bAttemptedAutoLaunchHost && TryLaunchBundledHost())
                {
                    bWaitingForManagedHost = true;
                    InitialConnectGraceSeconds = 5.0f;
                    ReconnectRetrySeconds = 0.15f;
                    AddStatusMessage(TEXT("Starting bundled Angband 4.2.6 engine..."));
                }
                else
                {
                    InitialConnectGraceSeconds = 0.0f;
                    StartOfflineShowcase();
                }
            }

            ReconnectRetrySeconds -= DeltaSeconds;
            if (ReconnectRetrySeconds <= 0.0f)
            {
                ReconnectRetrySeconds = bWaitingForManagedHost ? 0.15f : (bLiveMode ? 1.5f : 3.0f);
                if (NetworkClient.BeginConnect(HostAddress, HostPort) && NetworkClient.IsConnected())
                {
                    bLiveMode = true;
                    bWaitingForManagedHost = false;
                    bHaveAuthoritativeState = false;
                    bAwaitingServerTurn = false;
                    AwaitingTurnSeconds = 0.0f;
                    bInterpolatingMove = false;
                    InitialConnectGraceSeconds = 0.0f;
                    AddStatusMessage(FString::Printf(TEXT("Connected to Angband host %s:%d"),
                        *HostAddress, HostPort));
                }
            }
        }
    }
    else
    {
        bLiveMode = true;
        FABFPSnapshot AuthoritativeSnapshot;
        if (NetworkClient.PollSnapshot(AuthoritativeSnapshot))
        {
            const float CalloutCellSize = Dungeon ? Dungeon->CellSize : 400.0f;
            const int32 PrevPlayerHP = CurrentSnapshot.PlayerHitPoints;
            for (const FABFPEvent& Event : AuthoritativeSnapshot.Events)
            {
                if (Event.Type == EABFPEventType::Damage && Event.TargetId == 1)
                {
                    PlayerDamageFlashSeconds = 0.35f;
                    CameraTrauma = FMath::Clamp(CameraTrauma + 0.85f, 0.0f, 1.0f);
                    CameraKickPitch = -2.8f;
                    CameraKickRoll = ((Event.Turn & 1) == 0 ? 1.0f : -1.0f) * 3.4f;
                    OnPlayerDamaged(Event.Value);
                    if (Event.Value > 0)
                    {
                        AddCombatCallout(
                            FVector::ZeroVector,
                            FString::Printf(TEXT("-%d HP"), Event.Value),
                            FLinearColor(1.0f, 0.28f, 0.24f, 1.0f),
                            1.05f,
                            1.18f,
                            true);
                    }

                    /* Determine attacker bearing for directional hit chevron:
                       prefer message-matched attacker, else nearest awake monster. */
                    bool bFoundAttacker = false;
                    int32 AttackerDX = 0;
                    int32 AttackerDY = 0;
                    for (const FABFPMessage& Msg : AuthoritativeSnapshot.Messages)
                    {
                        const FString LowMsg = Msg.Text.ToLower();
                        const bool bIsEnemyAttackMsg =
                            LowMsg.Contains(TEXT("hits you")) || LowMsg.Contains(TEXT("bites you")) ||
                            LowMsg.Contains(TEXT("claws you")) || LowMsg.Contains(TEXT("stings you")) ||
                            LowMsg.Contains(TEXT("touches you")) || LowMsg.Contains(TEXT("gazes at you")) ||
                            LowMsg.Contains(TEXT("crushes you")) || LowMsg.Contains(TEXT("breathes")) ||
                            LowMsg.Contains(TEXT("casts")) || LowMsg.Contains(TEXT("shoots")) ||
                            LowMsg.Contains(TEXT("fires")) || LowMsg.Contains(TEXT("spits")) ||
                            LowMsg.Contains(TEXT("scratches you"));
                        if (!bIsEnemyAttackMsg) continue;
                        for (const FABFPEntity& Ent : AuthoritativeSnapshot.Entities)
                        {
                            if (Ent.Type != EABFPEntityType::Monster || Ent.HitPoints <= 0 || Ent.Name.IsEmpty()) continue;
                            if (LowMsg.Contains(Ent.Name.ToLower()))
                            {
                                AttackerDX = Ent.X - AuthoritativeSnapshot.PlayerX;
                                AttackerDY = Ent.Y - AuthoritativeSnapshot.PlayerY;
                                if (AttackerDX != 0 || AttackerDY != 0)
                                {
                                    bFoundAttacker = true;
                                    break;
                                }
                            }
                        }
                        if (bFoundAttacker) break;
                    }
                    if (!bFoundAttacker)
                    {
                        int32 BestThreatScore = MAX_int32;
                        for (const FABFPEntity& Ent : AuthoritativeSnapshot.Entities)
                        {
                            if (Ent.Type != EABFPEntityType::Monster || Ent.HitPoints <= 0) continue;
                            if ((Ent.VariantId & ABFPMonsterStatusFlags::Asleep) != 0) continue;
                            const int32 DX = Ent.X - AuthoritativeSnapshot.PlayerX;
                            const int32 DY = Ent.Y - AuthoritativeSnapshot.PlayerY;
                            if (DX == 0 && DY == 0) continue;
                            const int32 Cheb = FMath::Max(FMath::Abs(DX), FMath::Abs(DY));
                            const int32 Score = Cheb * 100 + DX * DX + DY * DY;
                            if (Score < BestThreatScore)
                            {
                                BestThreatScore = Score;
                                AttackerDX = DX;
                                AttackerDY = DY;
                                bFoundAttacker = true;
                            }
                        }
                    }
                    if (bFoundAttacker)
                    {
                        ThreatWorldYaw = YawForGridDelta(AttackerDX, AttackerDY);
                        ThreatIndicatorSeconds = 1.55f;
                    }

                    if (LoadedVisualCatalog && LoadedVisualCatalog->PlayerHitSound)
                    {
                        UGameplayStatics::PlaySound2D(this, LoadedVisualCatalog->PlayerHitSound);
                    }
                }
                else if (Event.Type == EABFPEventType::Damage && Event.TargetId != 1 && Event.Value > 0)
                {
                    if (Event.Value >= 15)
                    {
                        HitStopSeconds = FMath::Max(HitStopSeconds, 0.028f);
                        CameraKickPitch = FMath::Min(CameraKickPitch, -1.5f);
                        CameraTrauma = FMath::Max(CameraTrauma, 0.30f);
                    }
                    const float Jitter = static_cast<float>((CombatCallouts.Num() % 5) - 2) * 14.0f;
                    const FVector HitWorldPos(
                        Event.ToX * CalloutCellSize + Jitter,
                        Event.ToY * CalloutCellSize - Jitter * 0.5f,
                        152.0f);
                    const FLinearColor HitCol = (Event.Value >= 15)
                        ? FLinearColor(1.0f, 0.56f, 0.16f, 1.0f)
                        : FLinearColor(1.0f, 0.84f, 0.28f, 1.0f);
                    AddCombatCallout(
                        HitWorldPos,
                        FString::Printf(TEXT("-%d"), Event.Value),
                        HitCol,
                        1.05f,
                        (Event.Value >= 15) ? 1.24f : 1.08f,
                        false);
                }
                else if (Event.Type == EABFPEventType::Spell && Event.SubjectId == 1)
                {
                    PlayPlayerSpellCast();
                }
                else if (Event.Type == EABFPEventType::Attack && Event.SubjectId == 1)
                {
                    PlayPlayerAttackSwing();
                    CameraTrauma = FMath::Max(CameraTrauma, 0.22f);
                }
                else if (Event.Type == EABFPEventType::Death && Event.SubjectId != 1 &&
                         Event.TargetId != 1 && !AuthoritativeSnapshot.bPlayerDead)
                {
                    HitStopSeconds = FMath::Max(HitStopSeconds, 0.042f);
                    CameraKickPitch = FMath::Min(CameraKickPitch, -1.9f);
                    CameraTrauma = FMath::Max(CameraTrauma, 0.38f);
                    const FVector SlainPos(
                        Event.ToX * CalloutCellSize,
                        Event.ToY * CalloutCellSize,
                        204.0f);
                    AddCombatCallout(
                        SlainPos,
                        TEXT("SLAIN!"),
                        FLinearColor(1.0f, 0.90f, 0.30f, 1.0f),
                        1.25f,
                        1.22f,
                        false);
                }
            }

            const bool bFirstState = !bHaveAuthoritativeState;
            const bool bExitedBirth = bWasInBirthMode && !AuthoritativeSnapshot.Birth.bActive;
            const bool bLevelChanged = bHaveAuthoritativeState &&
                AuthoritativeSnapshot.DungeonDepth != CurrentSnapshot.DungeonDepth;
            const int32 PrevGold = CurrentSnapshot.PlayerGold;
            const int32 PrevLevel = CurrentSnapshot.PlayerLevel;
            if (!bFirstState && !bExitedBirth && !bLevelChanged &&
                !AuthoritativeSnapshot.Birth.bActive && !AuthoritativeSnapshot.bPlayerDead &&
                AuthoritativeSnapshot.PlayerHitPoints >= PrevPlayerHP + 4)
            {
                bool bHealActionMsg = false;
                for (const FABFPMessage& Msg : AuthoritativeSnapshot.Messages)
                {
                    const FString Low = Msg.Text.ToLower();
                    if (Low.Contains(TEXT("feel better")) || Low.Contains(TEXT("healed")) ||
                        Low.Contains(TEXT("restored")) || Low.Contains(TEXT("quaff")) ||
                        Low.Contains(TEXT("cast")))
                    {
                        bHealActionMsg = true;
                        break;
                    }
                }
                if (bHealActionMsg)
                {
                    AddCombatCallout(
                        FVector::ZeroVector,
                        FString::Printf(TEXT("+%d HP"), AuthoritativeSnapshot.PlayerHitPoints - PrevPlayerHP),
                        FLinearColor(0.32f, 0.96f, 0.54f, 1.0f),
                        1.10f,
                        1.14f,
                        true);
                }
            }
            if (bLevelChanged || bExitedBirth)
            {
                CombatCallouts.Reset();
                ThreatIndicatorSeconds = 0.0f;
            }
            AppendMessages(AuthoritativeSnapshot.Messages);
            if (!bFirstState && !bExitedBirth && !AuthoritativeSnapshot.Birth.bActive && LoadedVisualCatalog)
            {
                if (AuthoritativeSnapshot.PlayerLevel > PrevLevel && LoadedVisualCatalog->LevelUpSound)
                {
                    UGameplayStatics::PlaySound2D(this, LoadedVisualCatalog->LevelUpSound, 0.90f);
                }
                else if (AuthoritativeSnapshot.PlayerGold > PrevGold && LoadedVisualCatalog->GoldPickupSound)
                {
                    UGameplayStatics::PlaySound2D(this, LoadedVisualCatalog->GoldPickupSound, 0.85f);
                }

                bool bPlayedMsgSfx = false;
                for (const FABFPMessage& Msg : AuthoritativeSnapshot.Messages)
                {
                    if (bPlayedMsgSfx) break;
                    const FString Low = Msg.Text.ToLower();
                    if ((Low.Contains(TEXT("quaff")) || Low.Contains(TEXT("feel better")) ||
                         Low.Contains(TEXT("taste")) || Low.Contains(TEXT("potion"))) &&
                        LoadedVisualCatalog->PotionQuaffSound)
                    {
                        UGameplayStatics::PlaySound2D(this, LoadedVisualCatalog->PotionQuaffSound, 0.82f);
                        bPlayedMsgSfx = true;
                    }
                    else if ((Low.Contains(TEXT("scroll")) || Low.Contains(TEXT("read")) ||
                              Low.Contains(TEXT("word of recall"))) &&
                             LoadedVisualCatalog->ScrollReadSound)
                    {
                        UGameplayStatics::PlaySound2D(this, LoadedVisualCatalog->ScrollReadSound, 0.82f);
                        bPlayedMsgSfx = true;
                    }
                    else if ((Low.Contains(TEXT("trap")) || Low.Contains(TEXT("pit")) ||
                              Low.Contains(TEXT("dart")) || Low.Contains(TEXT("fall through")) ||
                              Low.Contains(TEXT("ceiling falls")) || Low.Contains(TEXT("ground shakes"))) &&
                             LoadedVisualCatalog->TrapTriggerSound)
                    {
                        UGameplayStatics::PlaySound2D(this, LoadedVisualCatalog->TrapTriggerSound, 0.88f);
                        bPlayedMsgSfx = true;
                    }
                }
            }
            if (AuthoritativeSnapshot.MonsterLore.bActive)
            {
                ActiveMonsterLore = AuthoritativeSnapshot.MonsterLore;
            }
            CurrentSnapshot = MoveTemp(AuthoritativeSnapshot);

            if (CurrentSnapshot.Birth.bActive)
            {
                if (!bWasInBirthMode)
                {
                    ActiveMenu = EABFPMenuMode::CharacterCreation;
                    BirthFocusColumn = 0;
                    BirthSelectedStat = 0;
                    BirthDraftName = CurrentSnapshot.Birth.Name.IsEmpty()
                        ? TEXT("Hero") : CurrentSnapshot.Birth.Name;
                    LockedTargetId = 0;
                    LastCastSpellIndex = INDEX_NONE;
                }
                else if (BirthFocusColumn != 3 && !CurrentSnapshot.Birth.Name.IsEmpty() && BirthDraftName.IsEmpty())
                {
                    BirthDraftName = CurrentSnapshot.Birth.Name;
                }
                bWasInBirthMode = true;
                ClampSelectedMenuIndex();
            }
            else
            {
                if (bWasInBirthMode)
                {
                    if (ActiveMenu == EABFPMenuMode::CharacterCreation)
                    {
                        ActiveMenu = EABFPMenuMode::None;
                        SelectedMenuIndex = 0;
                    }
                    bWasInBirthMode = false;
                }
                if (!CurrentSnapshot.Shop.bActive &&
                    (ActiveMenu == EABFPMenuMode::ShopBuy || ActiveMenu == EABFPMenuMode::ShopSell))
                {
                    ActiveMenu = EABFPMenuMode::None;
                    SelectedMenuIndex = 0;
                }
                ClampSelectedMenuIndex();
            }

            if (Dungeon) Dungeon->ApplySnapshot(CurrentSnapshot);
            UpdateExploredLevelMap(bFirstState || bLevelChanged || bExitedBirth);

            if (!CurrentSnapshot.Birth.bActive)
            {
                const float GridCellSize = Dungeon ? Dungeon->CellSize : 400.0f;
                TargetPawnLocation = FVector(CurrentSnapshot.PlayerX * GridCellSize,
                    CurrentSnapshot.PlayerY * GridCellSize, 0.0f);
                if (bFirstState || bLevelChanged || bExitedBirth)
                {
                    SetActorLocation(TargetPawnLocation);
                    bInterpolatingMove = false;
                    StepBobElapsed = 0.0f;
                    AttackSwingSeconds = 0.0f;
                    if (Camera)
                    {
                        Camera->SetRelativeLocation(FVector(0.0f, 0.0f, CameraBaseHeight));
                    }
                    if (ViewModelMount)
                    {
                        ViewModelMount->SetRelativeLocation(FVector(44.0f, 22.0f, -22.0f));
                        ViewModelMount->SetRelativeRotation(FRotator::ZeroRotator);
                    }
                    if (LanternMount)
                    {
                        LanternMount->SetRelativeLocation(FVector(44.0f, -22.0f, -24.0f));
                        LanternMount->SetRelativeRotation(FRotator::ZeroRotator);
                    }
                    if (bLevelChanged)
                    {
                        StopRunning();
                    }
                }
                else if (FVector::DistSquared(GetActorLocation(), TargetPawnLocation) > 4.0f)
                {
                    bInterpolatingMove = true;
                    if (LoadedVisualCatalog && LoadedVisualCatalog->FootstepSound)
                    {
                        UGameplayStatics::PlaySound2D(this, LoadedVisualCatalog->FootstepSound);
                    }
                }
            }

            if (!PendingEffectSpellName.IsEmpty() && Dungeon && !CurrentSnapshot.Birth.bActive && !bFirstState)
            {
                bool bAlreadyHadPlayerSpellEvent = false;
                for (const FABFPEvent& Ev : CurrentSnapshot.Events)
                {
                    if (Ev.Type == EABFPEventType::Spell && Ev.SubjectId == 1)
                    {
                        bAlreadyHadPlayerSpellEvent = true;
                        break;
                    }
                }
                if (!bAlreadyHadPlayerSpellEvent)
                {
                    const FString SpLow = PendingEffectSpellName.ToLower();
                    FLinearColor EffectCol(0.46f, 0.72f, 1.0f);
                    if (SpLow.Contains(TEXT("heal")) || SpLow.Contains(TEXT("cure")) || SpLow.Contains(TEXT("restor")) || SpLow.Contains(TEXT("satisfy")))
                        EffectCol = FLinearColor(0.28f, 0.96f, 0.56f);
                    else if (SpLow.Contains(TEXT("light")) || SpLow.Contains(TEXT("bless")) || SpLow.Contains(TEXT("hero")) || SpLow.Contains(TEXT("holy")) || SpLow.Contains(TEXT("protection")))
                        EffectCol = FLinearColor(1.00f, 0.88f, 0.34f);
                    else if (SpLow.Contains(TEXT("fire")) || SpLow.Contains(TEXT("flame")) || SpLow.Contains(TEXT("heat")))
                        EffectCol = FLinearColor(1.00f, 0.42f, 0.10f);
                    else if (SpLow.Contains(TEXT("cold")) || SpLow.Contains(TEXT("frost")) || SpLow.Contains(TEXT("phase")) || SpLow.Contains(TEXT("teleport")) || SpLow.Contains(TEXT("detect")) || SpLow.Contains(TEXT("sense")))
                        EffectCol = FLinearColor(0.32f, 0.88f, 1.00f);
                    else if (SpLow.Contains(TEXT("resist")) || SpLow.Contains(TEXT("shield")) || SpLow.Contains(TEXT("haste")) || SpLow.Contains(TEXT("glyph")))
                        EffectCol = FLinearColor(0.74f, 0.44f, 1.00f);

                    PlayPlayerSpellCast();
                    Dungeon->SpawnSpellEffectRing(TargetPawnLocation + FVector(0.0f, 0.0f, 6.0f), EffectCol, 0.38f, 2.55f, 0.60f, 6.2f);
                }
                PendingEffectSpellName.Reset();
            }

            bAwaitingServerTurn = false;
            AwaitingTurnSeconds = 0.0f;
            bHaveAuthoritativeState = true;
            UpdateEquippedViewModels(bFirstState || bExitedBirth || bLevelChanged);

            if (bIsRunning)
            {
                EvaluatePostStepRunStop(CurrentSnapshot.Events, bLevelChanged);
            }
            if (bAutoExploring || bSmartResting)
            {
                EvaluatePostStepAutomation(CurrentSnapshot.Events, bLevelChanged);
            }
            SyncLockedTargetRing();
        }
    }

    const bool bPlayerBlind = (CurrentSnapshot.PlayerStatusFlags & ABFPPlayerStatusFlags::Blind) != 0;
    const bool bPlayerConfused = (CurrentSnapshot.PlayerStatusFlags & (ABFPPlayerStatusFlags::Confused | ABFPPlayerStatusFlags::Image)) != 0;
    const bool bPlayerFast = (CurrentSnapshot.PlayerStatusFlags & ABFPPlayerStatusFlags::Fast) != 0;
    const bool bLowFuelLight = (EquippedLightFuelTurns > 0 && EquippedLightFuelTurns < 500 && CurrentSnapshot.DungeonDepth > 0);
    const float LowFuelUrgency = bLowFuelLight
        ? FMath::Clamp((500.0f - static_cast<float>(EquippedLightFuelTurns)) / 420.0f, 0.0f, 1.0f)
        : 0.0f;

    if (Lantern)
    {
        LanternFlickerAccum += DeltaSeconds;
        FLinearColor DesiredColor = ActiveLightColor;
        if (bLowFuelLight)
        {
            DesiredColor = FLinearColor::LerpUsingHSV(DesiredColor, FLinearColor(1.0f, 0.34f, 0.08f), LowFuelUrgency * 0.45f);
        }
        if (PlayerDamageFlashSeconds > 0.0f)
        {
            DesiredColor = FLinearColor(1.0f, 0.08f, 0.04f);
        }
        else if (SpellCastFlashSeconds > 0.0f)
        {
            const float Blend = FMath::Clamp(SpellCastFlashSeconds / 0.30f, 0.0f, 1.0f);
            DesiredColor = FLinearColor::LerpUsingHSV(ActiveLightColor, FLinearColor(0.36f, 0.78f, 1.0f), Blend * 0.85f);
        }
        if (!DesiredColor.Equals(LastAppliedLanternColor, 0.004f))
        {
            Lantern->SetLightColor(DesiredColor);
            if (ViewModelFillLight)
            {
                const FLinearColor FillCol = (CurrentSnapshot.DungeonDepth == 0)
                    ? FLinearColor(1.0f, 0.94f, 0.84f)
                    : DesiredColor;
                ViewModelFillLight->SetLightColor(FillCol);
            }
            LastAppliedLanternColor = DesiredColor;
        }
        float EffectiveRadius = bPlayerBlind ? 540.0f : ActiveLightRadius;
        if (!bPlayerBlind && EquippedLightFuelTurns > 0 && EquippedLightFuelTurns < 150 && CurrentSnapshot.DungeonDepth > 0)
        {
            const float FuelScale = FMath::Lerp(0.56f, 0.90f, static_cast<float>(EquippedLightFuelTurns) / 150.0f);
            EffectiveRadius *= FuelScale;
        }
        if (FMath::Abs(EffectiveRadius - LastAppliedLanternRadius) > 1.0f)
        {
            Lantern->SetAttenuationRadius(EffectiveRadius);
            LastAppliedLanternRadius = EffectiveRadius;
        }
        if (LanternFlickerAccum >= 0.066f || LastAppliedLanternIntensity < 0.0f || SpellCastFlashSeconds > 0.0f)
        {
            LanternFlickerAccum = 0.0f;
            float BaseLanternIntensity = (CurrentSnapshot.DungeonDepth == 0) ? 0.35f : ActiveLightIntensity;
            if (bPlayerBlind)
            {
                BaseLanternIntensity *= 0.14f;
            }
            else if (EquippedLightFuelTurns > 0 && EquippedLightFuelTurns < 150 && CurrentSnapshot.DungeonDepth > 0)
            {
                BaseLanternIntensity *= FMath::Lerp(0.62f, 0.92f, static_cast<float>(EquippedLightFuelTurns) / 150.0f);
            }
            if (SpellCastFlashSeconds > 0.0f)
            {
                BaseLanternIntensity += (SpellCastFlashSeconds / 0.30f) * 4.2f;
            }
            const float EffectiveFlickerAmp = ActiveLightFlickerAmp +
                (bLowFuelLight ? (0.04f + LowFuelUrgency * 0.14f) : 0.0f);
            const float Flicker = (EffectiveFlickerAmp > 0.0001f)
                ? (1.0f +
                    FMath::Sin(LanternElapsed * 7.2f) * EffectiveFlickerAmp +
                    FMath::Sin(LanternElapsed * 15.8f) * (EffectiveFlickerAmp * 0.55f))
                : 1.0f;
            const float DesiredIntensity = BaseLanternIntensity * Flicker;
            if (FMath::Abs(DesiredIntensity - LastAppliedLanternIntensity) > 0.02f)
            {
                Lantern->SetIntensity(DesiredIntensity);
                if (ViewModelFillLight)
                {
                    float FillIntensity = (CurrentSnapshot.DungeonDepth == 0)
                        ? 1.15f
                        : (bPlayerBlind ? 0.28f : (1.28f * Flicker));
                    if (SpellCastFlashSeconds > 0.0f)
                    {
                        FillIntensity += (SpellCastFlashSeconds / 0.30f) * 0.55f;
                    }
                    ViewModelFillLight->SetIntensity(FillIntensity);
                }
                LastAppliedLanternIntensity = DesiredIntensity;
            }
        }
    }

    if (HeldTorchFlameMesh && bHoldingLitTorch)
    {
        const float FlamePulse = 1.0f + FMath::Sin(LanternElapsed * 17.0f) * 0.12f +
            FMath::Sin(LanternElapsed * 29.0f) * 0.08f;
        const float FlameStretch = 1.0f + FMath::Sin(LanternElapsed * 21.0f + 0.7f) * 0.16f;
        const float FuelFlameScale = (EquippedLightFuelTurns > 0 && EquippedLightFuelTurns < 200)
            ? FMath::Lerp(0.45f, 1.0f, static_cast<float>(EquippedLightFuelTurns) / 200.0f)
            : 1.0f;
        const float BaseXY = (bUsingSculptedTorchFlame ? 0.11f : 0.095f) * FuelFlameScale;
        const float BaseZ = (bUsingSculptedTorchFlame ? 0.145f : 0.155f) * FuelFlameScale;
        HeldTorchFlameMesh->SetRelativeScale3D(FVector(
            BaseXY * FlamePulse,
            BaseXY * FlamePulse,
            BaseZ * FlameStretch));
    }

    if (ViewModelMount)
    {
        const float Dur = FMath::Max(0.12f, AttackSwingDuration);
        const float SwingFrac = FMath::Clamp(AttackSwingSeconds / Dur, 0.0f, 1.0f);
        const float Progress = 1.0f - SwingFrac;
        const float Sway = FMath::Sin(LanternElapsed * 2.0f) * 0.85f;
        const float WalkBob = bInterpolatingMove ? FMath::Sin(StepBobElapsed * (bPlayerFast ? 15.0f : 12.0f)) * 1.8f : 0.0f;

        FVector Offset(44.0f, 22.0f, -22.0f + Sway + WalkBob);
        FRotator Rot = FRotator::ZeroRotator;

        if (SwingFrac > 0.001f)
        {
            auto Smooth01 = [](float T) -> float
            {
                const float C = FMath::Clamp(T, 0.0f, 1.0f);
                return C * C * (3.0f - 2.0f * C);
            };
            auto EaseOutCubic = [](float T) -> float
            {
                const float U = 1.0f - FMath::Clamp(T, 0.0f, 1.0f);
                return 1.0f - U * U * U;
            };

            if (ActiveSwingStyle == 1)
            {
                /* Rapid dagger jab / slash-stab: quick coil -> explosive center thrust -> snap return */
                const float ComboDir = bSwingComboBackhand ? -1.0f : 1.0f;
                if (Progress < 0.20f)
                {
                    const float K = Smooth01(Progress / 0.20f);
                    Offset += FVector(-K * 8.0f, K * 4.0f * ComboDir, -K * 2.0f);
                    Rot = FRotator(K * 10.0f, K * 10.0f * ComboDir, -K * 14.0f * ComboDir);
                }
                else if (Progress < 0.52f)
                {
                    const float K = EaseOutCubic((Progress - 0.20f) / 0.32f);
                    Offset += FVector(
                        FMath::Lerp(-8.0f, 34.0f, K),
                        FMath::Lerp(4.0f * ComboDir, -14.0f * ComboDir, K),
                        FMath::Lerp(-2.0f, 3.0f, K));
                    Rot = FRotator(
                        FMath::Lerp(10.0f, -18.0f, K),
                        FMath::Lerp(10.0f * ComboDir, -24.0f * ComboDir, K),
                        FMath::Lerp(-14.0f * ComboDir, 38.0f * ComboDir, K));
                }
                else
                {
                    const float K = Smooth01((Progress - 0.52f) / 0.48f);
                    Offset += FVector(
                        FMath::Lerp(34.0f, 0.0f, K),
                        FMath::Lerp(-14.0f * ComboDir, 0.0f, K),
                        FMath::Lerp(3.0f, 0.0f, K));
                    Rot = FRotator(
                        FMath::Lerp(-18.0f, 0.0f, K),
                        FMath::Lerp(-24.0f * ComboDir, 0.0f, K),
                        FMath::Lerp(38.0f * ComboDir, 0.0f, K));
                }
            }
            else if (ActiveSwingStyle == 5)
            {
                /* Spear / Polearm / Staff: long-reach axial lunge right along crosshair with wrist twist */
                if (Progress < 0.24f)
                {
                    const float K = Smooth01(Progress / 0.24f);
                    Offset += FVector(-K * 13.0f, -K * 4.0f, -K * 3.0f);
                    Rot = FRotator(K * 6.0f, -K * 6.0f, -K * 12.0f);
                }
                else if (Progress < 0.56f)
                {
                    const float K = EaseOutCubic((Progress - 0.24f) / 0.32f);
                    Offset += FVector(
                        FMath::Lerp(-13.0f, 40.0f, K),
                        FMath::Lerp(-4.0f, -16.0f, K),
                        FMath::Lerp(-3.0f, 5.0f, K));
                    Rot = FRotator(
                        FMath::Lerp(6.0f, -10.0f, K),
                        FMath::Lerp(-6.0f, -12.0f, K),
                        FMath::Lerp(-12.0f, 28.0f, K));
                }
                else
                {
                    const float K = Smooth01((Progress - 0.56f) / 0.44f);
                    Offset += FVector(
                        FMath::Lerp(40.0f, 0.0f, K),
                        FMath::Lerp(-16.0f, 0.0f, K),
                        FMath::Lerp(5.0f, 0.0f, K));
                    Rot = FRotator(
                        FMath::Lerp(-10.0f, 0.0f, K),
                        FMath::Lerp(-12.0f, 0.0f, K),
                        FMath::Lerp(28.0f, 0.0f, K));
                }
            }
            else if (ActiveSwingStyle == 2)
            {
                /* Heavy overhead cleave (Axe / Mace / Hammer / Flail / Pickaxe): weighty lift -> crushing slam -> rebound */
                if (Progress < 0.30f)
                {
                    const float K = Smooth01(Progress / 0.30f);
                    Offset += FVector(-K * 9.0f, K * 6.0f, K * 21.0f);
                    Rot = FRotator(K * 38.0f, K * 14.0f, -K * 18.0f);
                }
                else if (Progress < 0.58f)
                {
                    const float K = EaseOutCubic((Progress - 0.30f) / 0.28f);
                    Offset += FVector(
                        FMath::Lerp(-9.0f, 27.0f, K),
                        FMath::Lerp(6.0f, -24.0f, K),
                        FMath::Lerp(21.0f, -19.0f, K));
                    Rot = FRotator(
                        FMath::Lerp(38.0f, -66.0f, K),
                        FMath::Lerp(14.0f, -32.0f, K),
                        FMath::Lerp(-18.0f, 28.0f, K));
                }
                else
                {
                    const float K = Smooth01((Progress - 0.58f) / 0.42f);
                    const float Rebound = FMath::Sin(K * PI) * 4.5f;
                    Offset += FVector(
                        FMath::Lerp(27.0f, 0.0f, K),
                        FMath::Lerp(-24.0f, 0.0f, K),
                        FMath::Lerp(-19.0f, 0.0f, K) + Rebound);
                    Rot = FRotator(
                        FMath::Lerp(-66.0f, 0.0f, K) + Rebound * 1.4f,
                        FMath::Lerp(-32.0f, 0.0f, K),
                        FMath::Lerp(28.0f, 0.0f, K));
                }
            }
            else if (ActiveSwingStyle == 3)
            {
                /* Crisp ranged bow/crossbow/sling release kickback + smooth settle */
                if (Progress < 0.25f)
                {
                    const float K = EaseOutCubic(Progress / 0.25f);
                    Offset += FVector(-K * 14.0f, K * 2.0f, K * 5.0f);
                    Rot = FRotator(K * 17.0f, 0.0f, -K * 6.0f);
                }
                else
                {
                    const float K = Smooth01((Progress - 0.25f) / 0.75f);
                    Offset += FVector(FMath::Lerp(-14.0f, 0.0f, K), FMath::Lerp(2.0f, 0.0f, K), FMath::Lerp(5.0f, 0.0f, K));
                    Rot = FRotator(FMath::Lerp(17.0f, 0.0f, K), 0.0f, FMath::Lerp(-6.0f, 0.0f, K));
                }
            }
            else if (ActiveSwingStyle == 4)
            {
                /* Arcane cast right-hand flourish sweeping outward & upward */
                const float Arc = FMath::Sin(Progress * PI);
                const float Sweep = Smooth01(Progress);
                Offset += FVector(Arc * 17.0f, FMath::Lerp(-6.0f, 10.0f, Sweep) * Arc, Arc * 11.0f);
                Rot = FRotator(Arc * 22.0f, FMath::Lerp(-24.0f, 12.0f, Sweep) * Arc, -Arc * 20.0f);
            }
            else
            {
                /* Fluid 2-hit alternating sword combo: forehand diagonal slash / sweeping backhand return */
                if (!bSwingComboBackhand)
                {
                    if (Progress < 0.22f)
                    {
                        const float K = Smooth01(Progress / 0.22f);
                        Offset += FVector(-K * 5.0f, K * 11.0f, K * 12.0f);
                        Rot = FRotator(K * 22.0f, K * 18.0f, -K * 24.0f);
                    }
                    else if (Progress < 0.56f)
                    {
                        const float K = EaseOutCubic((Progress - 0.22f) / 0.34f);
                        const float ArcFwd = FMath::Sin(K * PI) * 14.0f;
                        Offset += FVector(
                            FMath::Lerp(-5.0f, 20.0f, K) + ArcFwd,
                            FMath::Lerp(11.0f, -34.0f, K),
                            FMath::Lerp(12.0f, -15.0f, K));
                        Rot = FRotator(
                            FMath::Lerp(22.0f, -44.0f, K),
                            FMath::Lerp(18.0f, -54.0f, K),
                            FMath::Lerp(-24.0f, 46.0f, K));
                    }
                    else
                    {
                        const float K = Smooth01((Progress - 0.56f) / 0.44f);
                        Offset += FVector(
                            FMath::Lerp(20.0f, 0.0f, K),
                            FMath::Lerp(-34.0f, 0.0f, K),
                            FMath::Lerp(-15.0f, 0.0f, K));
                        Rot = FRotator(
                            FMath::Lerp(-44.0f, 0.0f, K),
                            FMath::Lerp(-54.0f, 0.0f, K),
                            FMath::Lerp(46.0f, 0.0f, K));
                    }
                }
                else
                {
                    /* Backhand sweep from low-left across to high-right */
                    if (Progress < 0.22f)
                    {
                        const float K = Smooth01(Progress / 0.22f);
                        Offset += FVector(-K * 4.0f, -K * 24.0f, -K * 10.0f);
                        Rot = FRotator(-K * 18.0f, -K * 42.0f, K * 52.0f);
                    }
                    else if (Progress < 0.56f)
                    {
                        const float K = EaseOutCubic((Progress - 0.22f) / 0.34f);
                        const float ArcFwd = FMath::Sin(K * PI) * 15.0f;
                        Offset += FVector(
                            FMath::Lerp(-4.0f, 18.0f, K) + ArcFwd,
                            FMath::Lerp(-24.0f, 16.0f, K),
                            FMath::Lerp(-10.0f, 8.0f, K));
                        Rot = FRotator(
                            FMath::Lerp(-18.0f, -24.0f, K),
                            FMath::Lerp(-42.0f, 28.0f, K),
                            FMath::Lerp(52.0f, -38.0f, K));
                    }
                    else
                    {
                        const float K = Smooth01((Progress - 0.56f) / 0.44f);
                        Offset += FVector(
                            FMath::Lerp(18.0f, 0.0f, K),
                            FMath::Lerp(16.0f, 0.0f, K),
                            FMath::Lerp(8.0f, 0.0f, K));
                        Rot = FRotator(
                            FMath::Lerp(-24.0f, 0.0f, K),
                            FMath::Lerp(28.0f, 0.0f, K),
                            FMath::Lerp(-38.0f, 0.0f, K));
                    }
                }
            }
        }

        ViewModelMount->SetRelativeLocation(Offset);
        ViewModelMount->SetRelativeRotation(Rot);
    }

    if (LanternMount)
    {
        const float SwayZ = FMath::Sin(LanternElapsed * 1.7f + 1.1f) * 0.9f;
        const float SwayRoll = FMath::Sin(LanternElapsed * 1.4f) * 2.2f;
        const float WalkBob = bInterpolatingMove ? FMath::Sin(StepBobElapsed * 12.0f + PI) * 1.6f : 0.0f;
        const float CastAlpha = FMath::Sin(FMath::Clamp(SpellCastFlashSeconds / 0.30f, 0.0f, 1.0f) * PI);
        LanternMount->SetRelativeLocation(FVector(
            44.0f + CastAlpha * 14.0f,
            -22.0f + CastAlpha * 6.0f,
            -24.0f + SwayZ + WalkBob + CastAlpha * 10.0f));
        LanternMount->SetRelativeRotation(FRotator(CastAlpha * 18.0f, CastAlpha * 10.0f, SwayRoll));
    }

    if (Camera)
    {
        const float ShakeSq = CameraTrauma * CameraTrauma;
        const float ShakePitch = CameraKickPitch + FMath::Sin(LanternElapsed * 47.0f) * ShakeSq * 1.6f;
        const float ShakeRoll = CameraKickRoll + FMath::Cos(LanternElapsed * 53.0f) * ShakeSq * 2.2f
            + (bPlayerConfused ? FMath::Sin(LanternElapsed * 2.1f) * 1.6f : 0.0f);
        const float CombinedPitch = FMath::Clamp(FreeLookPitchOffset + ShakePitch, -65.0f, 65.0f);
        const float CombinedYaw = FRotator::NormalizeAxis(CurrentControlYaw + FreeLookYawOffset);
        Camera->SetRelativeRotation(FRotator(CombinedPitch, 0.0f, ShakeRoll));

        if (APlayerController* CamPC = Cast<APlayerController>(GetController()))
        {
            const bool bNeedsCtrlRot = bFreeLooking || bPrevAppliedFreeLook ||
                !FMath::IsNearlyZero(FreeLookYawOffset, 0.01f) ||
                !FMath::IsNearlyZero(CombinedPitch, 0.01f) ||
                !FMath::IsNearlyZero(ShakeRoll, 0.01f) ||
                !FMath::IsNearlyEqual(CamPC->GetControlRotation().Yaw, CombinedYaw, 0.05f);
            if (bNeedsCtrlRot)
            {
                CamPC->SetControlRotation(FRotator(CombinedPitch, CombinedYaw, ShakeRoll));
                bPrevAppliedFreeLook = bFreeLooking ||
                    !FMath::IsNearlyZero(FreeLookYawOffset, 0.01f) ||
                    !FMath::IsNearlyZero(CombinedPitch, 0.01f) ||
                    !FMath::IsNearlyZero(ShakeRoll, 0.01f);
            }
        }

        const float TargetFov = bPlayerFast ? 94.0f : 90.0f;
        if (!FMath::IsNearlyEqual(CurrentFieldOfView, TargetFov, 0.05f))
        {
            CurrentFieldOfView = FMath::FInterpTo(CurrentFieldOfView, TargetFov, DeltaSeconds, 6.0f);
            Camera->SetFieldOfView(CurrentFieldOfView);
        }
    }

    if (bIsRunning && !bAwaitingServerTurn)
    {
        const float DistSqToTarget = FVector::DistSquared(GetActorLocation(), TargetPawnLocation);
        if (!bInterpolatingMove || DistSqToTarget <= 1600.0f)
        {
            ExecuteRunStep();
        }
    }
    else if (bAutoExploring && !bAwaitingServerTurn)
    {
        const float DistSqToTarget = FVector::DistSquared(GetActorLocation(), TargetPawnLocation);
        if (!bInterpolatingMove || DistSqToTarget <= 1600.0f)
        {
            ExecuteAutoExploreStep();
        }
    }
    else if (bSmartResting && !bAwaitingServerTurn)
    {
        ExecuteSmartRestStep();
    }

    SyncLockedTargetRing();

    if (bInterpolatingMove)
    {
        StepBobElapsed += DeltaSeconds;
        const bool bFastMove = bIsRunning || bAutoExploring;
        const FVector Current = bFastMove
            ? FMath::VInterpConstantTo(GetActorLocation(), TargetPawnLocation, DeltaSeconds, 2200.0f)
            : FMath::VInterpTo(GetActorLocation(), TargetPawnLocation, DeltaSeconds, 12.0f);
        SetActorLocation(Current);
        if (Camera)
        {
            const float BobFreq = bFastMove ? 18.0f : 12.0f;
            const float BobAmp = bFastMove ? 7.0f : 5.0f;
            const float BobZ = FMath::Abs(FMath::Sin(StepBobElapsed * BobFreq)) * BobAmp;
            Camera->SetRelativeLocation(FVector(0.0f, 0.0f, CameraBaseHeight + BobZ));
        }
        if (FVector::DistSquared(Current, TargetPawnLocation) < 4.0f)
        {
            SetActorLocation(TargetPawnLocation);
            bInterpolatingMove = false;
            if (!bFastMove)
            {
                StepBobElapsed = 0.0f;
                if (Camera) Camera->SetRelativeLocation(FVector(0.0f, 0.0f, CameraBaseHeight));
            }
        }
    }
    else if (Camera)
    {
        const FVector CamLoc = Camera->GetRelativeLocation();
        if (!FMath::IsNearlyEqual(CamLoc.Z, CameraBaseHeight, 0.1f))
        {
            Camera->SetRelativeLocation(FVector(0.0f, 0.0f,
                FMath::FInterpTo(CamLoc.Z, CameraBaseHeight, DeltaSeconds, 10.0f)));
        }
    }
}

void AABFPFirstPersonPawn::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
    StopRunning();
    StopAutoExplore();
    StopSmartRest();
    if (bLiveMode && bHaveAuthoritativeState && !CurrentSnapshot.bPlayerDead &&
        !CurrentSnapshot.Birth.bActive && NetworkClient.IsConnected())
    {
        NetworkClient.SendCommand(TEXT("SAVE"));
        if (ManagedHostProcess.IsValid())
        {
            FPlatformProcess::Sleep(0.18f);
        }
    }
    NetworkClient.Disconnect();
    ShutdownManagedHost();
    Super::EndPlay(EndPlayReason);
}

void AABFPFirstPersonPawn::SetupPlayerInputComponent(UInputComponent* PlayerInputComponent)
{
    Super::SetupPlayerInputComponent(PlayerInputComponent);

    PlayerInputComponent->BindAction("MoveForward", IE_Pressed, this, &AABFPFirstPersonPawn::MoveForward);
    PlayerInputComponent->BindAction("MoveBackward", IE_Pressed, this, &AABFPFirstPersonPawn::MoveBackward);
    PlayerInputComponent->BindAction("TurnLeft", IE_Pressed, this, &AABFPFirstPersonPawn::TurnLeft);
    PlayerInputComponent->BindAction("TurnRight", IE_Pressed, this, &AABFPFirstPersonPawn::TurnRight);
    PlayerInputComponent->BindAction("StrafeLeft", IE_Pressed, this, &AABFPFirstPersonPawn::StrafeLeft);
    PlayerInputComponent->BindAction("StrafeRight", IE_Pressed, this, &AABFPFirstPersonPawn::StrafeRight);
    PlayerInputComponent->BindAction("QuickTurnLeft", IE_Pressed, this, &AABFPFirstPersonPawn::QuickTurnLeft90);
    PlayerInputComponent->BindAction("QuickTurnRight", IE_Pressed, this, &AABFPFirstPersonPawn::QuickTurnRight90);
    PlayerInputComponent->BindAction("ToggleRun", IE_Pressed, this, &AABFPFirstPersonPawn::ToggleRun);
    PlayerInputComponent->BindAction("AutoExplore", IE_Pressed, this, &AABFPFirstPersonPawn::ToggleAutoExplore);
    PlayerInputComponent->BindAction("Interact", IE_Pressed, this, &AABFPFirstPersonPawn::InteractForward);
    PlayerInputComponent->BindAction("WaitTurn", IE_Pressed, this, &AABFPFirstPersonPawn::WaitTurn);
    PlayerInputComponent->BindAction("GoUp", IE_Pressed, this, &AABFPFirstPersonPawn::GoUp);
    PlayerInputComponent->BindAction("GoDown", IE_Pressed, this, &AABFPFirstPersonPawn::GoDown);
    PlayerInputComponent->BindAction("AutoPickup", IE_Pressed, this, &AABFPFirstPersonPawn::AutoPickup);
    PlayerInputComponent->BindAction("ToggleHelp", IE_Pressed, this, &AABFPFirstPersonPawn::ToggleHelp);
    PlayerInputComponent->BindAction("ToggleMinimap", IE_Pressed, this, &AABFPFirstPersonPawn::ToggleMinimap);
    PlayerInputComponent->BindAction("ToggleInventory", IE_Pressed, this, &AABFPFirstPersonPawn::ToggleInventory);
    PlayerInputComponent->BindAction("ToggleEquipment", IE_Pressed, this, &AABFPFirstPersonPawn::ToggleEquipment);
    PlayerInputComponent->BindAction("ToggleCharacterSheet", IE_Pressed, this, &AABFPFirstPersonPawn::ToggleCharacterSheet);
    PlayerInputComponent->BindAction("ToggleShop", IE_Pressed, this, &AABFPFirstPersonPawn::ToggleShop);
    PlayerInputComponent->BindAction("QuickQuaff", IE_Pressed, this, &AABFPFirstPersonPawn::QuickQuaff);
    PlayerInputComponent->BindAction("QuickEat", IE_Pressed, this, &AABFPFirstPersonPawn::QuickEat);
    PlayerInputComponent->BindAction("RestTurn", IE_Pressed, this, &AABFPFirstPersonPawn::RestTurn);
    PlayerInputComponent->BindAction("MenuConfirm", IE_Pressed, this, &AABFPFirstPersonPawn::MenuConfirm);
    PlayerInputComponent->BindAction("MenuTab", IE_Pressed, this, &AABFPFirstPersonPawn::MenuTab);
    PlayerInputComponent->BindAction("MenuClose", IE_Pressed, this, &AABFPFirstPersonPawn::MenuClose);
    PlayerInputComponent->BindAction("QuickFire", IE_Pressed, this, &AABFPFirstPersonPawn::QuickFire);
    PlayerInputComponent->BindAction("ToggleSpells", IE_Pressed, this, &AABFPFirstPersonPawn::ToggleSpells);
    PlayerInputComponent->BindAction("QuickCast", IE_Pressed, this, &AABFPFirstPersonPawn::QuickCast);
    PlayerInputComponent->BindAction("QuickSave", IE_Pressed, this, &AABFPFirstPersonPawn::QuickSave);
    PlayerInputComponent->BindAction("ToggleSaves", IE_Pressed, this, &AABFPFirstPersonPawn::ToggleSaves);

    /* Guarantee keybindings remain active even if a user has an older Saved/Config Input.ini. */
    auto HasActionKey = [](const FName ActionName, const FKey& Key) -> bool
    {
        if (const UInputSettings* InputSettings = UInputSettings::GetInputSettings())
        {
            TArray<FInputActionKeyMapping> Maps;
            InputSettings->GetActionMappingByName(ActionName, Maps);
            for (const FInputActionKeyMapping& Mapping : Maps)
            {
                if (Mapping.Key == Key) return true;
            }
        }
        return false;
    };
    if (!HasActionKey(FName("QuickSave"), EKeys::P))
    {
        PlayerInputComponent->BindKey(EKeys::P, IE_Pressed, this, &AABFPFirstPersonPawn::QuickSave);
    }
    if (!HasActionKey(FName("ToggleSaves"), EKeys::O))
    {
        PlayerInputComponent->BindKey(EKeys::O, IE_Pressed, this, &AABFPFirstPersonPawn::ToggleSaves);
    }
    if (!HasActionKey(FName("ToggleCharacterSheet"), EKeys::K))
    {
        PlayerInputComponent->BindKey(EKeys::K, IE_Pressed, this, &AABFPFirstPersonPawn::ToggleCharacterSheet);
    }
    if (!HasActionKey(FName("AutoExplore"), EKeys::Multiply))
    {
        PlayerInputComponent->BindKey(EKeys::Multiply, IE_Pressed, this, &AABFPFirstPersonPawn::ToggleAutoExplore);
    }
    if (!HasActionKey(FName("StrafeLeft"), EKeys::NumPadSeven))
    {
        PlayerInputComponent->BindKey(EKeys::NumPadSeven, IE_Pressed, this, &AABFPFirstPersonPawn::StrafeLeft);
    }
    if (!HasActionKey(FName("StrafeRight"), EKeys::NumPadNine))
    {
        PlayerInputComponent->BindKey(EKeys::NumPadNine, IE_Pressed, this, &AABFPFirstPersonPawn::StrafeRight);
    }
    if (!HasActionKey(FName("QuickTurnLeft"), EKeys::NumPadOne))
    {
        PlayerInputComponent->BindKey(EKeys::NumPadOne, IE_Pressed, this, &AABFPFirstPersonPawn::QuickTurnLeft90);
    }
    if (!HasActionKey(FName("QuickTurnRight"), EKeys::NumPadThree))
    {
        PlayerInputComponent->BindKey(EKeys::NumPadThree, IE_Pressed, this, &AABFPFirstPersonPawn::QuickTurnRight90);
    }
    PlayerInputComponent->BindKey(EKeys::L, IE_Pressed, this, &AABFPFirstPersonPawn::ToggleMonsterLore);
    PlayerInputComponent->BindKey(EKeys::T, IE_Pressed, this, &AABFPFirstPersonPawn::QuickEscape);
    PlayerInputComponent->BindKey(EKeys::Hyphen, IE_Pressed, this, &AABFPFirstPersonPawn::ScrollMessageLogUp);
    PlayerInputComponent->BindKey(EKeys::Equals, IE_Pressed, this, &AABFPFirstPersonPawn::ScrollMessageLogDown);
}

FIntPoint AABFPFirstPersonPawn::GetFacingGridDelta() const
{
    const FVector WorldDirection = FRotationMatrix(FRotator(0.0f, TargetControlYaw, 0.0f))
        .TransformVector(FVector(1.0f, 0.0f, 0.0f));
    const int32 DX = FMath::Abs(WorldDirection.X) > 0.35f ?
        static_cast<int32>(FMath::Sign(WorldDirection.X)) : 0;
    const int32 DY = FMath::Abs(WorldDirection.Y) > 0.35f ?
        static_cast<int32>(FMath::Sign(WorldDirection.Y)) : 0;
    return FIntPoint(DX, DY);
}

int32 AABFPFirstPersonPawn::GetFacingKeypadDirection() const
{
    const FIntPoint D = GetFacingGridDelta();
    if (D.X == 0 && D.Y < 0) return 8;
    if (D.X == 0 && D.Y > 0) return 2;
    if (D.X < 0 && D.Y == 0) return 4;
    if (D.X > 0 && D.Y == 0) return 6;
    if (D.X < 0 && D.Y < 0) return 7;
    if (D.X > 0 && D.Y < 0) return 9;
    if (D.X < 0 && D.Y > 0) return 1;
    if (D.X > 0 && D.Y > 0) return 3;
    return 5;
}

FString AABFPFirstPersonPawn::DirectionCommandName(const TCHAR* Prefix, int32 DX, int32 DY)
{
    if (DX == 0 && DY < 0) return FString::Printf(TEXT("%s_NORTH"), Prefix);
    if (DX == 0 && DY > 0) return FString::Printf(TEXT("%s_SOUTH"), Prefix);
    if (DX < 0 && DY == 0) return FString::Printf(TEXT("%s_WEST"), Prefix);
    if (DX > 0 && DY == 0) return FString::Printf(TEXT("%s_EAST"), Prefix);
    if (DX < 0 && DY < 0) return FString::Printf(TEXT("%s_NORTH_WEST"), Prefix);
    if (DX > 0 && DY < 0) return FString::Printf(TEXT("%s_NORTH_EAST"), Prefix);
    if (DX < 0 && DY > 0) return FString::Printf(TEXT("%s_SOUTH_WEST"), Prefix);
    if (DX > 0 && DY > 0) return FString::Printf(TEXT("%s_SOUTH_EAST"), Prefix);
    return FString();
}

void AABFPFirstPersonPawn::PlayPlayerAttackSwing()
{
    bSwingComboBackhand = !bSwingComboBackhand;
    if (LastEquippedWeaponKey == TEXT("DAGGER"))
    {
        ActiveSwingStyle = 1;
        AttackSwingDuration = 0.22f;
        CameraKickRoll = bSwingComboBackhand ? -1.1f : 1.1f;
    }
    else if (LastEquippedWeaponKey == TEXT("SPEAR") || LastEquippedWeaponKey == TEXT("STAFF"))
    {
        ActiveSwingStyle = 5;
        AttackSwingDuration = 0.28f;
        CameraKickPitch = -0.9f;
    }
    else if (LastEquippedWeaponKey == TEXT("AXE") || LastEquippedWeaponKey == TEXT("MACE") ||
             LastEquippedWeaponKey == TEXT("FLAIL") || LastEquippedWeaponKey == TEXT("WHIP") ||
             LastEquippedWeaponKey == TEXT("PICKAXE"))
    {
        ActiveSwingStyle = 2;
        AttackSwingDuration = 0.36f;
        CameraKickPitch = -1.8f;
        CameraKickRoll = -1.5f;
    }
    else if (LastEquippedWeaponKey == TEXT("BOW") || LastEquippedWeaponKey == TEXT("CROSSBOW") ||
             LastEquippedWeaponKey == TEXT("SLING"))
    {
        ActiveSwingStyle = 3;
        AttackSwingDuration = 0.26f;
        CameraKickPitch = 1.4f;
    }
    else
    {
        ActiveSwingStyle = 0;
        AttackSwingDuration = 0.29f;
        CameraKickRoll = bSwingComboBackhand ? 1.5f : -1.5f;
        CameraKickPitch = -0.8f;
    }
    AttackSwingSeconds = AttackSwingDuration;
    if (LoadedVisualCatalog && LoadedVisualCatalog->AttackSwingSound)
    {
        UGameplayStatics::PlaySound2D(this, LoadedVisualCatalog->AttackSwingSound);
    }
    OnPlayerAttackSwing();
}

void AABFPFirstPersonPawn::PlayPlayerSpellCast()
{
    ActiveSwingStyle = 4;
    AttackSwingDuration = 0.28f;
    AttackSwingSeconds = AttackSwingDuration;
    SpellCastFlashSeconds = 0.30f;
    CameraTrauma = FMath::Max(CameraTrauma, 0.16f);
    if (LoadedVisualCatalog && LoadedVisualCatalog->SpellCastSound)
    {
        UGameplayStatics::PlaySound2D(this, LoadedVisualCatalog->SpellCastSound, 0.88f);
    }
    else if (LoadedVisualCatalog && LoadedVisualCatalog->AttackSwingSound)
    {
        UGameplayStatics::PlaySound2D(this, LoadedVisualCatalog->AttackSwingSound, 0.85f, 1.28f);
    }
    OnPlayerAttackSwing();
}

void AABFPFirstPersonPawn::PlayPlayerRangedShot()
{
    ActiveSwingStyle = 3;
    AttackSwingDuration = 0.22f;
    AttackSwingSeconds = AttackSwingDuration;
    CameraKickPitch = 1.4f;
    if (LoadedVisualCatalog && LoadedVisualCatalog->AttackSwingSound)
    {
        UGameplayStatics::PlaySound2D(this, LoadedVisualCatalog->AttackSwingSound);
    }
    OnPlayerAttackSwing();
}

void AABFPFirstPersonPawn::AddStatusMessage(const FString& Text)
{
    if (Text.IsEmpty()) return;
    FABFPMessage Msg;
    Msg.Type = 0;
    Msg.Text = Text;
    AppendMessages({ Msg });
}

void AABFPFirstPersonPawn::AppendMessages(const TArray<FABFPMessage>& NewMessages)
{
    bool bAddedAny = false;
    for (const FABFPMessage& Msg : NewMessages)
    {
        if (Msg.Text.IsEmpty()) continue;
        bAddedAny = true;

        if (MessageHistory.Num() > 0 && MessageHistory.Last().Type == Msg.Type)
        {
            FString PrevBase = MessageHistory.Last().Text;
            int32 PrevCount = 1;
            const int32 SuffixIdx = PrevBase.Find(TEXT(" (x"), ESearchCase::CaseSensitive, ESearchDir::FromEnd);
            if (SuffixIdx != INDEX_NONE && PrevBase.EndsWith(TEXT(")")))
            {
                const FString NumPart = PrevBase.Mid(SuffixIdx + 3, PrevBase.Len() - SuffixIdx - 4);
                if (NumPart.IsNumeric())
                {
                    PrevCount = FMath::Max(1, FCString::Atoi(*NumPart));
                    PrevBase = PrevBase.Left(SuffixIdx);
                }
            }
            if (PrevBase.Equals(Msg.Text, ESearchCase::CaseSensitive))
            {
                MessageHistory.Last().Text = FString::Printf(TEXT("%s (x%d)"), *PrevBase, PrevCount + 1);
                continue;
            }
        }
        MessageHistory.Add(Msg);
    }
    constexpr int32 MaxHistory = 120;
    if (MessageHistory.Num() > MaxHistory)
    {
        MessageHistory.RemoveAt(0, MessageHistory.Num() - MaxHistory);
    }
    if (bAddedAny)
    {
        MessageScrollOffset = 0;
    }
}

void AABFPFirstPersonPawn::AddCombatCallout(const FVector& WorldLoc, const FString& Text,
    const FLinearColor& Color, float Duration, float Scale, bool bScreenCentered)
{
    if (Text.IsEmpty()) return;
    if (CombatCallouts.Num() >= 18)
    {
        CombatCallouts.RemoveAt(0);
    }
    FABFPCombatCallout Entry;
    Entry.WorldLocation = WorldLoc;
    Entry.Text = Text;
    Entry.Color = Color;
    Entry.Age = 0.0f;
    Entry.Duration = FMath::Max(0.25f, Duration);
    Entry.Scale = Scale;
    Entry.bScreenCentered = bScreenCentered;
    CombatCallouts.Add(MoveTemp(Entry));
}

TArray<int32> AABFPFirstPersonPawn::GetMenuInventoryIndices(bool bEquippedOnly) const
{
    TArray<int32> Result;
    for (int32 i = 0; i < CurrentSnapshot.Inventory.Num(); ++i)
    {
        if (CurrentSnapshot.Inventory[i].bEquipped == bEquippedOnly)
        {
            Result.Add(i);
        }
    }
    return Result;
}

int32 AABFPFirstPersonPawn::GetActiveMenuItemCount() const
{
    switch (ActiveMenu)
    {
    case EABFPMenuMode::Inventory:
    case EABFPMenuMode::ShopSell:
        return GetMenuInventoryIndices(false).Num();
    case EABFPMenuMode::Equipment:
        return GetMenuInventoryIndices(true).Num();
    case EABFPMenuMode::ShopBuy:
        return CurrentSnapshot.Shop.Items.Num();
    case EABFPMenuMode::Spellbook:
        return CurrentSnapshot.Spells.Num();
    case EABFPMenuMode::SaveLoad:
        return CurrentSnapshot.Saves.Num();
    case EABFPMenuMode::PauseMenu:
        return 6;
    case EABFPMenuMode::CharacterSheet:
        return 0;
    default:
        return 0;
    }
}

bool AABFPFirstPersonPawn::IsTypingCharacterName() const
{
    return ActiveMenu == EABFPMenuMode::CharacterCreation && BirthFocusColumn == 3;
}

bool AABFPFirstPersonPawn::IsLetterMenuActive() const
{
    return ActiveMenu == EABFPMenuMode::Inventory ||
        ActiveMenu == EABFPMenuMode::Equipment ||
        ActiveMenu == EABFPMenuMode::ShopBuy ||
        ActiveMenu == EABFPMenuMode::ShopSell ||
        ActiveMenu == EABFPMenuMode::Spellbook ||
        ActiveMenu == EABFPMenuMode::SaveLoad;
}

void AABFPFirstPersonPawn::SelectMenuItemByLetter(TCHAR Letter)
{
    const TCHAR Target = FChar::ToLower(Letter);
    if (Target < TEXT('a') || Target > TEXT('z')) return;

    int32 MatchedRow = INDEX_NONE;
    if (ActiveMenu == EABFPMenuMode::Inventory || ActiveMenu == EABFPMenuMode::ShopSell)
    {
        const TArray<int32> Pack = GetMenuInventoryIndices(false);
        for (int32 Row = 0; Row < Pack.Num(); ++Row)
        {
            const FString& Label = CurrentSnapshot.Inventory[Pack[Row]].Label;
            if (Label.Len() == 1 && FChar::ToLower(Label[0]) == Target)
            {
                MatchedRow = Row;
                break;
            }
        }
    }
    else if (ActiveMenu == EABFPMenuMode::Equipment)
    {
        const TArray<int32> Gear = GetMenuInventoryIndices(true);
        for (int32 Row = 0; Row < Gear.Num(); ++Row)
        {
            const FString& Label = CurrentSnapshot.Inventory[Gear[Row]].Label;
            if (Label.Len() == 1 && FChar::ToLower(Label[0]) == Target)
            {
                MatchedRow = Row;
                break;
            }
        }
    }
    else if (ActiveMenu == EABFPMenuMode::ShopBuy ||
             ActiveMenu == EABFPMenuMode::Spellbook ||
             ActiveMenu == EABFPMenuMode::SaveLoad)
    {
        const int32 Row = static_cast<int32>(Target - TEXT('a'));
        if (Row >= 0 && Row < GetActiveMenuItemCount())
        {
            MatchedRow = Row;
        }
    }

    if (MatchedRow != INDEX_NONE)
    {
        if (ActiveMenu == EABFPMenuMode::SaveLoad && DeleteSaveConfirmIndex != MatchedRow)
        {
            DeleteSaveConfirmIndex = INDEX_NONE;
            DeleteSaveConfirmSeconds = 0.0f;
        }
        SelectedMenuIndex = MatchedRow;
    }
}

void AABFPFirstPersonPawn::SelectMenuItemByDigit(TCHAR Digit)
{
    if (ActiveMenu != EABFPMenuMode::Inventory && ActiveMenu != EABFPMenuMode::ShopSell) return;
    if (Digit < TEXT('0') || Digit > TEXT('9')) return;

    const TArray<int32> Pack = GetMenuInventoryIndices(false);
    const FString QuiverLabel = FString::Printf(TEXT("f%c"), Digit);
    const FString PlainLabel = FString::Printf(TEXT("%c"), Digit);
    for (int32 Row = 0; Row < Pack.Num(); ++Row)
    {
        const FString& Label = CurrentSnapshot.Inventory[Pack[Row]].Label;
        if (Label.Equals(QuiverLabel, ESearchCase::IgnoreCase) ||
            Label.Equals(PlainLabel, ESearchCase::IgnoreCase))
        {
            SelectedMenuIndex = Row;
            break;
        }
    }
}

void AABFPFirstPersonPawn::TickMenuLetterInput()
{
    if (bSuppressMenuLetterInputThisTick)
    {
        bSuppressMenuLetterInputThisTick = false;
        return;
    }

    APlayerController* PC = Cast<APlayerController>(GetController());
    if (!PC) return;

    const bool bCtrl = PC->IsInputKeyDown(EKeys::LeftControl) || PC->IsInputKeyDown(EKeys::RightControl);
    const bool bAlt = PC->IsInputKeyDown(EKeys::LeftAlt) || PC->IsInputKeyDown(EKeys::RightAlt);
    if (bCtrl || bAlt) return;

    if (PC->WasInputKeyJustPressed(EKeys::Delete))
    {
        MenuDropSelected();
        return;
    }

    const bool bShift = PC->IsInputKeyDown(EKeys::LeftShift) || PC->IsInputKeyDown(EKeys::RightShift);
    if (bShift)
    {
        if (PC->WasInputKeyJustPressed(EKeys::U)) { MenuUseSelected(); return; }
        if (PC->WasInputKeyJustPressed(EKeys::W)) { MenuWieldSelected(); return; }
        if (PC->WasInputKeyJustPressed(EKeys::T)) { MenuTakeOffSelected(); return; }
        if (PC->WasInputKeyJustPressed(EKeys::D)) { MenuDropSelected(); return; }
        if (PC->WasInputKeyJustPressed(EKeys::L)) { MenuRefillSelected(); return; }
        if (PC->WasInputKeyJustPressed(EKeys::K)) { MenuThrowSelected(); return; }
        if (ActiveMenu == EABFPMenuMode::SaveLoad)
        {
            if (PC->WasInputKeyJustPressed(EKeys::S) || PC->WasInputKeyJustPressed(EKeys::P))
            {
                ExecuteQuickSave();
                return;
            }
            if (PC->WasInputKeyJustPressed(EKeys::N))
            {
                ExecuteNewCharacter();
                return;
            }
        }
        return;
    }

    static const TPair<FKey, TCHAR> LetterKeys[] = {
        {EKeys::A, TEXT('a')}, {EKeys::B, TEXT('b')}, {EKeys::C, TEXT('c')}, {EKeys::D, TEXT('d')},
        {EKeys::E, TEXT('e')}, {EKeys::F, TEXT('f')}, {EKeys::G, TEXT('g')}, {EKeys::H, TEXT('h')},
        {EKeys::I, TEXT('i')}, {EKeys::J, TEXT('j')}, {EKeys::K, TEXT('k')}, {EKeys::L, TEXT('l')},
        {EKeys::M, TEXT('m')}, {EKeys::N, TEXT('n')}, {EKeys::O, TEXT('o')}, {EKeys::P, TEXT('p')},
        {EKeys::Q, TEXT('q')}, {EKeys::R, TEXT('r')}, {EKeys::S, TEXT('s')}, {EKeys::T, TEXT('t')},
        {EKeys::U, TEXT('u')}, {EKeys::V, TEXT('v')}, {EKeys::W, TEXT('w')}, {EKeys::X, TEXT('x')},
        {EKeys::Y, TEXT('y')}, {EKeys::Z, TEXT('z')}
    };
    for (const auto& Pair : LetterKeys)
    {
        if (PC->WasInputKeyJustPressed(Pair.Key))
        {
            SelectMenuItemByLetter(Pair.Value);
            return;
        }
    }

    static const TPair<FKey, TCHAR> DigitKeys[] = {
        {EKeys::Zero, TEXT('0')}, {EKeys::One, TEXT('1')}, {EKeys::Two, TEXT('2')}, {EKeys::Three, TEXT('3')},
        {EKeys::Four, TEXT('4')}, {EKeys::Five, TEXT('5')}, {EKeys::Six, TEXT('6')}, {EKeys::Seven, TEXT('7')},
        {EKeys::Eight, TEXT('8')}, {EKeys::Nine, TEXT('9')}
    };
    for (const auto& Pair : DigitKeys)
    {
        if (PC->WasInputKeyJustPressed(Pair.Key))
        {
            if ((ActiveMenu == EABFPMenuMode::Inventory || ActiveMenu == EABFPMenuMode::Spellbook) &&
                Pair.Value >= TEXT('1') && Pair.Value <= TEXT('9'))
            {
                PinSelectedToHotbar(static_cast<int32>(Pair.Value - TEXT('1')));
            }
            else
            {
                SelectMenuItemByDigit(Pair.Value);
            }
            return;
        }
    }
}

void AABFPFirstPersonPawn::TickCharacterNameInput()
{
    APlayerController* PC = Cast<APlayerController>(GetController());
    if (!PC) return;

    const bool bShift = PC->IsInputKeyDown(EKeys::LeftShift) || PC->IsInputKeyDown(EKeys::RightShift);
    if (PC->WasInputKeyJustPressed(EKeys::BackSpace))
    {
        if (!BirthDraftName.IsEmpty())
        {
            BirthDraftName.LeftChopInline(1);
        }
        return;
    }

    if (BirthDraftName.Len() >= 24) return;

    auto TryAppend = [&](const FKey& Key, TCHAR LowerCh, TCHAR UpperCh)
    {
        if (PC->WasInputKeyJustPressed(Key))
        {
            const bool bAutoCap = BirthDraftName.IsEmpty() || BirthDraftName.EndsWith(TEXT(" ")) || BirthDraftName.EndsWith(TEXT("-"));
            BirthDraftName.AppendChar((bShift || bAutoCap) ? UpperCh : LowerCh);
        }
    };

    static const TPair<FKey, TCHAR> LetterKeys[] = {
        {EKeys::A, TEXT('a')}, {EKeys::B, TEXT('b')}, {EKeys::C, TEXT('c')}, {EKeys::D, TEXT('d')},
        {EKeys::E, TEXT('e')}, {EKeys::F, TEXT('f')}, {EKeys::G, TEXT('g')}, {EKeys::H, TEXT('h')},
        {EKeys::I, TEXT('i')}, {EKeys::J, TEXT('j')}, {EKeys::K, TEXT('k')}, {EKeys::L, TEXT('l')},
        {EKeys::M, TEXT('m')}, {EKeys::N, TEXT('n')}, {EKeys::O, TEXT('o')}, {EKeys::P, TEXT('p')},
        {EKeys::Q, TEXT('q')}, {EKeys::R, TEXT('r')}, {EKeys::S, TEXT('s')}, {EKeys::T, TEXT('t')},
        {EKeys::U, TEXT('u')}, {EKeys::V, TEXT('v')}, {EKeys::W, TEXT('w')}, {EKeys::X, TEXT('x')},
        {EKeys::Y, TEXT('y')}, {EKeys::Z, TEXT('z')}
    };
    for (const auto& Pair : LetterKeys)
    {
        TryAppend(Pair.Key, Pair.Value, FChar::ToUpper(Pair.Value));
    }

    static const TPair<FKey, TCHAR> DigitKeys[] = {
        {EKeys::Zero, TEXT('0')}, {EKeys::One, TEXT('1')}, {EKeys::Two, TEXT('2')}, {EKeys::Three, TEXT('3')},
        {EKeys::Four, TEXT('4')}, {EKeys::Five, TEXT('5')}, {EKeys::Six, TEXT('6')}, {EKeys::Seven, TEXT('7')},
        {EKeys::Eight, TEXT('8')}, {EKeys::Nine, TEXT('9')}
    };
    for (const auto& Pair : DigitKeys)
    {
        if (PC->WasInputKeyJustPressed(Pair.Key))
        {
            BirthDraftName.AppendChar(Pair.Value);
        }
    }

    if (PC->WasInputKeyJustPressed(EKeys::SpaceBar) && !BirthDraftName.IsEmpty() && !BirthDraftName.EndsWith(TEXT(" ")))
    {
        BirthDraftName.AppendChar(TEXT(' '));
    }
    if (PC->WasInputKeyJustPressed(EKeys::Hyphen))
    {
        BirthDraftName.AppendChar(TEXT('-'));
    }
}

const FABFPEntity* AABFPFirstPersonPawn::GetActiveRangedTarget(bool* OutIsManualLock) const
{
    if (OutIsManualLock) *OutIsManualLock = false;

    if (LockedTargetId != 0)
    {
        for (const FABFPEntity& Entity : CurrentSnapshot.Entities)
        {
            if (Entity.Type == EABFPEntityType::Monster && Entity.Id == LockedTargetId && Entity.HitPoints > 0)
            {
                if (OutIsManualLock) *OutIsManualLock = true;
                return &Entity;
            }
        }
    }

    const FVector Forward = FRotationMatrix(FRotator(0.0f, TargetControlYaw, 0.0f))
        .TransformVector(FVector(1.0f, 0.0f, 0.0f));
    const FVector2D Fwd2D(Forward.X, Forward.Y);
    const FABFPEntity* Best = nullptr;
    float BestScore = 1e9f;

    for (const FABFPEntity& Entity : CurrentSnapshot.Entities)
    {
        if (Entity.Type != EABFPEntityType::Monster || Entity.HitPoints <= 0) continue;
        const FVector2D Delta(static_cast<float>(Entity.X - CurrentSnapshot.PlayerX),
            static_cast<float>(Entity.Y - CurrentSnapshot.PlayerY));
        const float Dist = Delta.Size();
        if (Dist < 0.5f || Dist > 10.5f) continue;
        const float CosAngle = FVector2D::DotProduct(Delta / Dist, Fwd2D);
        if (CosAngle < 0.72f) continue; /* ~44-degree half-cone directly ahead of camera */
        if (!HasClearLineOfFireTo(Entity.X, Entity.Y)) continue; /* Never auto-target monsters hidden behind walls/corners */
        /* Prefer monsters directly centered in view, then closest. */
        const float Score = Dist + (1.0f - CosAngle) * 12.0f;
        if (Score < BestScore)
        {
            BestScore = Score;
            Best = &Entity;
        }
    }
    return Best;
}

bool AABFPFirstPersonPawn::HasClearLineOfFireTo(int32 TargetX, int32 TargetY, FString* OutBlocker) const
{
    if (OutBlocker) OutBlocker->Reset();

    int32 X0 = CurrentSnapshot.PlayerX;
    int32 Y0 = CurrentSnapshot.PlayerY;
    if (X0 == TargetX && Y0 == TargetY) return true;

    const int32 DX = FMath::Abs(TargetX - X0);
    const int32 DY = FMath::Abs(TargetY - Y0);
    const int32 SX = (X0 < TargetX) ? 1 : -1;
    const int32 SY = (Y0 < TargetY) ? 1 : -1;
    int32 Err = DX - DY;

    int32 Steps = 0;
    while (Steps++ < 64)
    {
        const int32 E2 = Err * 2;
        if (E2 > -DY)
        {
            Err -= DY;
            X0 += SX;
        }
        if (E2 < DX)
        {
            Err += DX;
            Y0 += SY;
        }
        if (X0 == TargetX && Y0 == TargetY)
        {
            return true;
        }

        const FABFPCell* StepCell = FindCellAt(X0, Y0);
        if (!StepCell ||
            StepCell->Terrain == EABFPTerrain::Unknown ||
            StepCell->Terrain == EABFPTerrain::Wall ||
            StepCell->Terrain == EABFPTerrain::Vein ||
            StepCell->Terrain == EABFPTerrain::Door ||
            StepCell->Terrain == EABFPTerrain::Rubble ||
            StepCell->Terrain == EABFPTerrain::Shop)
        {
            if (OutBlocker)
            {
                if (StepCell && StepCell->Terrain == EABFPTerrain::Door) *OutBlocker = TEXT("DOOR");
                else if (StepCell && StepCell->Terrain == EABFPTerrain::Rubble) *OutBlocker = TEXT("RUBBLE");
                else *OutBlocker = TEXT("WALL");
            }
            return false;
        }

        if (const FABFPEntity* StepMon = FindEntityAt(X0, Y0, EABFPEntityType::Monster))
        {
            if (StepMon->HitPoints > 0)
            {
                if (OutBlocker) *OutBlocker = StepMon->Name;
                return false;
            }
        }
    }
    return true;
}

const FABFPSpellEntry* AABFPFirstPersonPawn::GetQuickCastSpell() const
{
    if (LastCastSpellIndex != INDEX_NONE)
    {
        for (const FABFPSpellEntry& Sp : CurrentSnapshot.Spells)
        {
            if (Sp.Index == LastCastSpellIndex && (Sp.Flags & ABFPSpellFlags::Learned) != 0)
            {
                return &Sp;
            }
        }
    }
    for (const FABFPSpellEntry& Sp : CurrentSnapshot.Spells)
    {
        if ((Sp.Flags & ABFPSpellFlags::CanCast) != 0)
        {
            return &Sp;
        }
    }
    for (const FABFPSpellEntry& Sp : CurrentSnapshot.Spells)
    {
        if ((Sp.Flags & ABFPSpellFlags::Learned) != 0)
        {
            return &Sp;
        }
    }
    return nullptr;
}

void AABFPFirstPersonPawn::CycleRangedTarget()
{
    TArray<const FABFPEntity*> Monsters;
    for (const FABFPEntity& Entity : CurrentSnapshot.Entities)
    {
        if (Entity.Type == EABFPEntityType::Monster && Entity.HitPoints > 0)
        {
            Monsters.Add(&Entity);
        }
    }
    if (Monsters.IsEmpty())
    {
        LockedTargetId = 0;
        AddStatusMessage(TEXT("No visible monsters to target."));
        return;
    }

    Monsters.Sort([this](const FABFPEntity& A, const FABFPEntity& B)
    {
        const int32 DA = FMath::Square(A.X - CurrentSnapshot.PlayerX) + FMath::Square(A.Y - CurrentSnapshot.PlayerY);
        const int32 DB = FMath::Square(B.X - CurrentSnapshot.PlayerX) + FMath::Square(B.Y - CurrentSnapshot.PlayerY);
        return DA != DB ? (DA < DB) : (A.Id < B.Id);
    });

    int32 CurIdx = INDEX_NONE;
    for (int32 i = 0; i < Monsters.Num(); ++i)
    {
        if (Monsters[i]->Id == LockedTargetId)
        {
            CurIdx = i;
            break;
        }
    }
    if (CurIdx == Monsters.Num() - 1)
    {
        LockedTargetId = 0;
        AddStatusMessage(TEXT("Target lock cleared (auto-aiming ahead)."));
    }
    else
    {
        const FABFPEntity* Next = Monsters[CurIdx + 1];
        LockedTargetId = Next->Id;
        AddStatusMessage(FString::Printf(TEXT("Target locked: %s."),
            Next->Name.IsEmpty() ? TEXT("creature") : *Next->Name));
    }
}

FString AABFPFirstPersonPawn::BuildAimSuffix() const
{
    const int32 Dir = GetFacingKeypadDirection();
    if (const FABFPEntity* Target = GetActiveRangedTarget())
    {
        return FString::Printf(TEXT("%d %d %d"), Dir, Target->X, Target->Y);
    }
    return FString::Printf(TEXT("%d"), Dir);
}

void AABFPFirstPersonPawn::RecalcDemoBirthStats()
{
    FABFPBirthState& B = CurrentSnapshot.Birth;
    if (B.StatsBase.Num() < 5) B.StatsBase.Init(10, 5);
    if (B.StatsTotal.Num() < 5) B.StatsTotal.Init(10, 5);
    if (B.PointsSpent.Num() < 5) B.PointsSpent.Init(0, 5);
    if (B.PointsInc.Num() < 5) B.PointsInc.Init(1, 5);

    static const int32 Costs[19] = { 0,0,0,0,0,0,0,0,0,0,0, 1,1,1,1,1,1,2,4 };
    const FABFPBirthOption* RaceOpt = B.Races.IsValidIndex(B.RaceIndex) ? &B.Races[B.RaceIndex] : nullptr;
    const FABFPBirthOption* ClassOpt = B.Classes.IsValidIndex(B.ClassIndex) ? &B.Classes[B.ClassIndex] : nullptr;
    for (int32 s = 0; s < 5; ++s)
    {
        const int32 Base = FMath::Clamp(B.StatsBase[s], 8, 18);
        const int32 Adj = (RaceOpt && RaceOpt->StatAdj.IsValidIndex(s) ? RaceOpt->StatAdj[s] : 0) +
            (ClassOpt && ClassOpt->StatAdj.IsValidIndex(s) ? ClassOpt->StatAdj[s] : 0);
        int32 Tot = Base + Adj;
        if (Tot > 18) Tot = 18 + (Tot - 18) * 10;
        B.StatsTotal[s] = FMath::Max(3, Tot);
        B.PointsInc[s] = (!B.bRolled && Base < 18) ? Costs[Base + 1] : 0;
    }
    B.HitPoints = 10 + (RaceOpt ? RaceOpt->HitDie : 10) + (ClassOpt ? ClassOpt->HitDie : 6);
    B.Gold = 200 + 50 * B.PointsLeft;
}

void AABFPFirstPersonPawn::OpenDemoCharacterCreation()
{
    FABFPBirthState& B = CurrentSnapshot.Birth;
    B = FABFPBirthState();
    B.bActive = true;
    B.bRolled = false;
    B.RaceIndex = 0;
    B.ClassIndex = 0;
    B.PointsLeft = 20;
    B.Name = CurrentSnapshot.PlayerName.IsEmpty() ? TEXT("Hero") : CurrentSnapshot.PlayerName;
    B.StatsBase = { 10, 10, 10, 10, 10 };
    B.StatsTotal = { 10, 10, 10, 10, 10 };
    B.PointsSpent = { 0, 0, 0, 0, 0 };
    B.PointsInc = { 1, 1, 1, 1, 1 };

    auto AddOpt = [](TArray<FABFPBirthOption>& Arr, int32 Idx, const TCHAR* Name,
        int32 s0, int32 s1, int32 s2, int32 s3, int32 s4, int32 HD, int32 Exp, bool bMagic)
    {
        FABFPBirthOption O;
        O.Index = Idx; O.Name = Name; O.StatAdj = { s0, s1, s2, s3, s4 };
        O.HitDie = HD; O.ExpFactor = Exp; O.bHasMagic = bMagic;
        Arr.Add(MoveTemp(O));
    };
    AddOpt(B.Races, 0, TEXT("Human"),      0,  0,  0,  0,  0, 10, 100, false);
    AddOpt(B.Races, 1, TEXT("Half-Elf"),   0,  1,  0,  1, -1, 10, 110, false);
    AddOpt(B.Races, 2, TEXT("Elf"),       -1,  2,  1,  1, -1,  9, 120, false);
    AddOpt(B.Races, 3, TEXT("Hobbit"),    -2,  2,  1,  3,  2,  7, 110, false);
    AddOpt(B.Races, 4, TEXT("Gnome"),     -1,  2,  0,  2,  1,  8, 125, false);
    AddOpt(B.Races, 5, TEXT("Dwarf"),      2, -3,  2, -2,  2, 11, 120, false);
    AddOpt(B.Races, 6, TEXT("Half-Orc"),   2, -1,  0,  0,  1, 10, 110, false);
    AddOpt(B.Races, 7, TEXT("Half-Troll"), 4, -4, -2, -4,  3, 12, 120, false);
    AddOpt(B.Races, 8, TEXT("Dunadan"),    1,  2,  2,  2,  3, 10, 140, false);
    AddOpt(B.Races, 9, TEXT("High-Elf"),   1,  3, -1,  3,  1, 10, 145, false);
    AddOpt(B.Races,10, TEXT("Kobold"),    -1, -1,  0,  2,  2,  8, 115, false);

    AddOpt(B.Classes, 0, TEXT("Warrior"),     3, -2, -2,  2,  2, 9, 100, false);
    AddOpt(B.Classes, 1, TEXT("Mage"),       -3,  3,  0,  0, -2, 0, 130, true);
    AddOpt(B.Classes, 2, TEXT("Druid"),      -2,  0,  3, -2,  0, 2, 120, true);
    AddOpt(B.Classes, 3, TEXT("Priest"),     -1, -3,  3, -1,  1, 2, 120, true);
    AddOpt(B.Classes, 4, TEXT("Necromancer"),-3,  3,  0,  0, -2, 0, 130, true);
    AddOpt(B.Classes, 5, TEXT("Paladin"),     1, -3,  1, -1,  2, 6, 135, true);
    AddOpt(B.Classes, 6, TEXT("Rogue"),       0,  1, -3,  3, -1, 4, 125, true);
    AddOpt(B.Classes, 7, TEXT("Ranger"),      0,  0,  2,  1,  1, 4, 130, true);
    AddOpt(B.Classes, 8, TEXT("Blackguard"),  2,  0, -3,  0,  2, 8, 135, true);

    RecalcDemoBirthStats();
    BirthFocusColumn = 0;
    BirthSelectedStat = 0;
    BirthDraftName = B.Name;
    ActiveMenu = EABFPMenuMode::CharacterCreation;
}

void AABFPFirstPersonPawn::ClampSelectedMenuIndex()
{
    const int32 Count = GetActiveMenuItemCount();
    if (Count <= 0)
    {
        SelectedMenuIndex = 0;
    }
    else
    {
        SelectedMenuIndex = FMath::Clamp(SelectedMenuIndex, 0, Count - 1);
    }
}

void AABFPFirstPersonPawn::MoveMenuSelection(int32 Delta)
{
    const int32 Count = GetActiveMenuItemCount();
    if (Count <= 0)
    {
        SelectedMenuIndex = 0;
        return;
    }
    SelectedMenuIndex = (SelectedMenuIndex + Delta + Count) % Count;
}

void AABFPFirstPersonPawn::MoveForward()
{
    if (ActiveMenu == EABFPMenuMode::CharacterCreation)
    {
        FABFPBirthState& B = CurrentSnapshot.Birth;
        if (BirthFocusColumn == 0 && B.Races.Num() > 0)
        {
            const int32 Next = (B.RaceIndex - 1 + B.Races.Num()) % B.Races.Num();
            if (bLiveMode) SendSimpleCommand(FString::Printf(TEXT("BIRTH_RACE %d"), Next));
            else { B.RaceIndex = Next; RecalcDemoBirthStats(); }
        }
        else if (BirthFocusColumn == 1 && B.Classes.Num() > 0)
        {
            const int32 Next = (B.ClassIndex - 1 + B.Classes.Num()) % B.Classes.Num();
            if (bLiveMode) SendSimpleCommand(FString::Printf(TEXT("BIRTH_CLASS %d"), Next));
            else { B.ClassIndex = Next; RecalcDemoBirthStats(); }
        }
        else if (BirthFocusColumn == 2)
        {
            BirthSelectedStat = (BirthSelectedStat + 4) % 5;
        }
        else if (BirthFocusColumn == 3)
        {
            if (bLiveMode && !BirthDraftName.TrimStartAndEnd().IsEmpty())
            {
                SendSimpleCommand(FString::Printf(TEXT("BIRTH_NAME %s"), *BirthDraftName.TrimStartAndEnd()));
            }
            BirthFocusColumn = 2;
        }
        else if (BirthFocusColumn == 4)
        {
            BirthFocusColumn = 3;
        }
        return;
    }
    if (ActiveMenu != EABFPMenuMode::None)
    {
        MoveMenuSelection(-1);
        return;
    }
    MoveRelative(FVector2D(1.0f, 0.0f));
}

void AABFPFirstPersonPawn::MoveBackward()
{
    if (ActiveMenu == EABFPMenuMode::CharacterCreation)
    {
        FABFPBirthState& B = CurrentSnapshot.Birth;
        if (BirthFocusColumn == 0 && B.Races.Num() > 0)
        {
            const int32 Next = (B.RaceIndex + 1) % B.Races.Num();
            if (bLiveMode) SendSimpleCommand(FString::Printf(TEXT("BIRTH_RACE %d"), Next));
            else { B.RaceIndex = Next; RecalcDemoBirthStats(); }
        }
        else if (BirthFocusColumn == 1 && B.Classes.Num() > 0)
        {
            const int32 Next = (B.ClassIndex + 1) % B.Classes.Num();
            if (bLiveMode) SendSimpleCommand(FString::Printf(TEXT("BIRTH_CLASS %d"), Next));
            else { B.ClassIndex = Next; RecalcDemoBirthStats(); }
        }
        else if (BirthFocusColumn == 2)
        {
            BirthSelectedStat = (BirthSelectedStat + 1) % 5;
        }
        else if (BirthFocusColumn == 3)
        {
            BirthFocusColumn = 4;
        }
        return;
    }
    if (ActiveMenu != EABFPMenuMode::None)
    {
        MoveMenuSelection(1);
        return;
    }
    MoveRelative(FVector2D(-1.0f, 0.0f));
}

void AABFPFirstPersonPawn::TurnLeft()
{
    if (ActiveMenu == EABFPMenuMode::CharacterCreation)
    {
        if (BirthFocusColumn == 2)
        {
            if (bLiveMode)
            {
                SendSimpleCommand(FString::Printf(TEXT("BIRTH_SELL %d"), BirthSelectedStat));
            }
            else if (!CurrentSnapshot.Birth.bRolled && CurrentSnapshot.Birth.StatsBase.IsValidIndex(BirthSelectedStat) &&
                CurrentSnapshot.Birth.StatsBase[BirthSelectedStat] > 10)
            {
                static const int32 Costs[19] = { 0,0,0,0,0,0,0,0,0,0,0, 1,1,1,1,1,1,2,4 };
                const int32 Cur = CurrentSnapshot.Birth.StatsBase[BirthSelectedStat];
                CurrentSnapshot.Birth.StatsBase[BirthSelectedStat] = Cur - 1;
                CurrentSnapshot.Birth.PointsLeft += Costs[Cur];
                CurrentSnapshot.Birth.PointsSpent[BirthSelectedStat] -= Costs[Cur];
                RecalcDemoBirthStats();
            }
        }
        else
        {
            if (BirthFocusColumn == 3 && bLiveMode && !BirthDraftName.TrimStartAndEnd().IsEmpty())
            {
                SendSimpleCommand(FString::Printf(TEXT("BIRTH_NAME %s"), *BirthDraftName.TrimStartAndEnd()));
            }
            BirthFocusColumn = (BirthFocusColumn + 4) % 5;
        }
        return;
    }
    if (ActiveMenu != EABFPMenuMode::None)
    {
        MenuTab();
        return;
    }
    if (bIsRunning) StopRunning();
    if (bAutoExploring) StopAutoExplore();
    if (bSmartResting) StopSmartRest();
    FreeLookYawOffset = 0.0f;
    FreeLookPitchOffset = 0.0f;
    bFreeLooking = false;
    TargetControlYaw = FRotator::NormalizeAxis(TargetControlYaw - 45.0f);
}

void AABFPFirstPersonPawn::TurnRight()
{
    if (ActiveMenu == EABFPMenuMode::CharacterCreation)
    {
        if (BirthFocusColumn == 2)
        {
            if (bLiveMode)
            {
                SendSimpleCommand(FString::Printf(TEXT("BIRTH_BUY %d"), BirthSelectedStat));
            }
            else if (!CurrentSnapshot.Birth.bRolled && CurrentSnapshot.Birth.StatsBase.IsValidIndex(BirthSelectedStat) &&
                CurrentSnapshot.Birth.StatsBase[BirthSelectedStat] < 18)
            {
                static const int32 Costs[19] = { 0,0,0,0,0,0,0,0,0,0,0, 1,1,1,1,1,1,2,4 };
                const int32 Cur = CurrentSnapshot.Birth.StatsBase[BirthSelectedStat];
                const int32 Cost = Costs[Cur + 1];
                if (Cost <= CurrentSnapshot.Birth.PointsLeft)
                {
                    CurrentSnapshot.Birth.StatsBase[BirthSelectedStat] = Cur + 1;
                    CurrentSnapshot.Birth.PointsLeft -= Cost;
                    CurrentSnapshot.Birth.PointsSpent[BirthSelectedStat] += Cost;
                    RecalcDemoBirthStats();
                }
            }
        }
        else
        {
            if (BirthFocusColumn == 3 && bLiveMode && !BirthDraftName.TrimStartAndEnd().IsEmpty())
            {
                SendSimpleCommand(FString::Printf(TEXT("BIRTH_NAME %s"), *BirthDraftName.TrimStartAndEnd()));
            }
            BirthFocusColumn = (BirthFocusColumn + 1) % 5;
        }
        return;
    }
    if (ActiveMenu != EABFPMenuMode::None)
    {
        MenuTab();
        return;
    }
    if (bIsRunning) StopRunning();
    if (bAutoExploring) StopAutoExplore();
    if (bSmartResting) StopSmartRest();
    FreeLookYawOffset = 0.0f;
    FreeLookPitchOffset = 0.0f;
    bFreeLooking = false;
    TargetControlYaw = FRotator::NormalizeAxis(TargetControlYaw + 45.0f);
}

void AABFPFirstPersonPawn::StrafeLeft()
{
    if (ActiveMenu != EABFPMenuMode::None || CurrentSnapshot.bPlayerDead) return;
    MoveRelative(FVector2D(0.0f, -1.0f));
}

void AABFPFirstPersonPawn::StrafeRight()
{
    if (ActiveMenu != EABFPMenuMode::None || CurrentSnapshot.bPlayerDead) return;
    MoveRelative(FVector2D(0.0f, 1.0f));
}

void AABFPFirstPersonPawn::QuickTurnLeft90()
{
    if (ActiveMenu != EABFPMenuMode::None) return;
    if (bIsRunning) StopRunning();
    if (bAutoExploring) StopAutoExplore();
    if (bSmartResting) StopSmartRest();
    TargetControlYaw = FRotator::NormalizeAxis(TargetControlYaw - 90.0f);
}

void AABFPFirstPersonPawn::QuickTurnRight90()
{
    if (ActiveMenu != EABFPMenuMode::None) return;
    if (bIsRunning) StopRunning();
    if (bAutoExploring) StopAutoExplore();
    if (bSmartResting) StopSmartRest();
    TargetControlYaw = FRotator::NormalizeAxis(TargetControlYaw + 90.0f);
}

void AABFPFirstPersonPawn::ToggleRun()
{
    if (IsTypingCharacterName() || ActiveMenu != EABFPMenuMode::None) return;
    if (CurrentSnapshot.bPlayerDead) return;

    /* Ignore Shift+. ('>' GoDown) so descending stairs never toggles Run Mode. */
    if (APlayerController* PC = Cast<APlayerController>(GetController()))
    {
        if (PC->IsInputKeyDown(EKeys::LeftShift) || PC->IsInputKeyDown(EKeys::RightShift))
        {
            return;
        }
    }

    if (bAutoExploring) StopAutoExplore();
    if (bSmartResting) StopSmartRest();

    if (bIsRunning)
    {
        StopRunning();
        bRunModeEnabled = false;
        AddStatusMessage(TEXT("Run mode OFF."));
        return;
    }

    bRunModeEnabled = !bRunModeEnabled;
    AddStatusMessage(bRunModeEnabled
        ? TEXT("Run mode ON: press [Num8/Up] or [Num2/Down] to run, [Num. / .] to toggle off.")
        : TEXT("Run mode OFF."));
}

void AABFPFirstPersonPawn::ToggleCharacterSheet()
{
    if (IsTypingCharacterName() || ActiveMenu == EABFPMenuMode::CharacterCreation ||
        ActiveMenu == EABFPMenuMode::PauseMenu || CurrentSnapshot.Birth.bActive)
    {
        return;
    }
    if (ActiveMenu == EABFPMenuMode::CharacterSheet)
    {
        ActiveMenu = EABFPMenuMode::None;
        SelectedMenuIndex = 0;
        return;
    }
    if (IsLetterMenuActive()) return;
    if (bIsRunning) StopRunning();
    if (bAutoExploring) StopAutoExplore();
    if (bSmartResting) StopSmartRest();
    ActiveMenu = EABFPMenuMode::CharacterSheet;
    SelectedMenuIndex = 0;
}

void AABFPFirstPersonPawn::ScrollMessageLogUp()
{
    if (IsTypingCharacterName()) return;
    const int32 MaxOffset = FMath::Max(0, MessageHistory.Num() - 7);
    if (MaxOffset <= 0) return;
    MessageScrollOffset = FMath::Clamp(MessageScrollOffset + 3, 0, MaxOffset);
}

void AABFPFirstPersonPawn::ScrollMessageLogDown()
{
    if (IsTypingCharacterName()) return;
    MessageScrollOffset = FMath::Max(0, MessageScrollOffset - 3);
}

void AABFPFirstPersonPawn::ToggleHelp()
{
    if (IsTypingCharacterName() || IsLetterMenuActive() || ActiveMenu == EABFPMenuMode::PauseMenu) return;
    bShowHelpOverlay = !bShowHelpOverlay;
}

void AABFPFirstPersonPawn::ToggleMinimap()
{
    if (IsTypingCharacterName() || IsLetterMenuActive() || ActiveMenu == EABFPMenuMode::PauseMenu) return;
    bExpandedMinimap = !bExpandedMinimap;
}

void AABFPFirstPersonPawn::ToggleInventory()
{
    if (ActiveMenu == EABFPMenuMode::CharacterCreation || ActiveMenu == EABFPMenuMode::PauseMenu ||
        CurrentSnapshot.Birth.bActive || IsLetterMenuActive()) return;
    if (bIsRunning) StopRunning();
    if (bAutoExploring) StopAutoExplore();
    if (bSmartResting) StopSmartRest();
    ActiveMenu = EABFPMenuMode::Inventory;
    SelectedMenuIndex = 0;
    bSuppressMenuLetterInputThisTick = true;
    ClampSelectedMenuIndex();
}

void AABFPFirstPersonPawn::ToggleEquipment()
{
    if (ActiveMenu == EABFPMenuMode::CharacterCreation || ActiveMenu == EABFPMenuMode::PauseMenu ||
        CurrentSnapshot.Birth.bActive || IsLetterMenuActive()) return;
    if (bIsRunning) StopRunning();
    if (bAutoExploring) StopAutoExplore();
    if (bSmartResting) StopSmartRest();
    ActiveMenu = EABFPMenuMode::Equipment;
    SelectedMenuIndex = 0;
    bSuppressMenuLetterInputThisTick = true;
    ClampSelectedMenuIndex();
}

void AABFPFirstPersonPawn::ToggleShop()
{
    if (ActiveMenu == EABFPMenuMode::CharacterCreation || ActiveMenu == EABFPMenuMode::PauseMenu ||
        CurrentSnapshot.Birth.bActive || IsLetterMenuActive()) return;
    if (bIsRunning) StopRunning();
    if (bAutoExploring) StopAutoExplore();
    if (bSmartResting) StopSmartRest();
    if (!CurrentSnapshot.Shop.bActive)
    {
        AddStatusMessage(TEXT("Stand in a town shop entrance to trade."));
        return;
    }
    ActiveMenu = EABFPMenuMode::ShopBuy;
    SelectedMenuIndex = 0;
    bSuppressMenuLetterInputThisTick = true;
    ClampSelectedMenuIndex();
}

void AABFPFirstPersonPawn::ToggleSpells()
{
    if (ActiveMenu == EABFPMenuMode::CharacterCreation || ActiveMenu == EABFPMenuMode::PauseMenu ||
        CurrentSnapshot.Birth.bActive || IsLetterMenuActive()) return;
    if (bIsRunning) StopRunning();
    if (bAutoExploring) StopAutoExplore();
    if (bSmartResting) StopSmartRest();
    ActiveMenu = EABFPMenuMode::Spellbook;
    SelectedMenuIndex = 0;
    bSuppressMenuLetterInputThisTick = true;
    ClampSelectedMenuIndex();
}

void AABFPFirstPersonPawn::QuickFire()
{
    if (ActiveMenu != EABFPMenuMode::None) return;
    if (CurrentSnapshot.bPlayerDead) return;
    if (bIsRunning) StopRunning();
    if (bAutoExploring) StopAutoExplore();
    if (bSmartResting) StopSmartRest();

    if (!CurrentSnapshot.bHasLauncher)
    {
        AddStatusMessage(TEXT("Equip a bow, sling, or crossbow in [I] before firing."));
        return;
    }

    if (bLiveMode)
    {
        PlayPlayerRangedShot();
        SendSimpleCommand(FString::Printf(TEXT("FIRE -1 %s"), *BuildAimSuffix()));
    }
    else
    {
        PlayPlayerRangedShot();
        if (const FABFPEntity* Target = GetActiveRangedTarget())
        {
            AddStatusMessage(FString::Printf(TEXT("You fire an arrow at %s!"), *Target->Name));
        }
        else
        {
            AddStatusMessage(TEXT("You fire an arrow down the corridor."));
        }
        ++CurrentSnapshot.Turn;
    }
}

void AABFPFirstPersonPawn::QuickCast()
{
    if (ActiveMenu != EABFPMenuMode::None) return;
    if (CurrentSnapshot.bPlayerDead) return;
    if (bIsRunning) StopRunning();
    if (bAutoExploring) StopAutoExplore();
    if (bSmartResting) StopSmartRest();

    const FABFPSpellEntry* Spell = GetQuickCastSpell();
    if (!Spell)
    {
        if (CurrentSnapshot.Spells.Num() > 0)
        {
            ToggleSpells();
            AddStatusMessage(TEXT("Select a spell in your Spellbook [S] and press [Enter] to study it first."));
        }
        else
        {
            AddStatusMessage(TEXT("You carry no spellbooks you can cast from."));
        }
        return;
    }

    LastCastSpellIndex = Spell->Index;
    PendingEffectSpellName = Spell->Name;
    if (bLiveMode)
    {
        if ((Spell->Flags & ABFPSpellFlags::NeedsAim) != 0)
        {
            SendSimpleCommand(FString::Printf(TEXT("CAST %d %s"), Spell->Index, *BuildAimSuffix()));
        }
        else
        {
            SendSimpleCommand(FString::Printf(TEXT("CAST %d %d"), Spell->Index, GetFacingKeypadDirection()));
        }
    }
    else
    {
        PlayPlayerSpellCast();
        if (Dungeon)
        {
            Dungeon->SpawnSpellEffectRing(GetActorLocation() + FVector(0.0f, 0.0f, 6.0f),
                FLinearColor(0.38f, 0.84f, 1.0f), 0.38f, 2.55f, 0.60f, 6.0f);
        }
        PendingEffectSpellName.Reset();
        CurrentSnapshot.PlayerMana = FMath::Max(0, CurrentSnapshot.PlayerMana - Spell->Mana);
        AddStatusMessage(FString::Printf(TEXT("You cast %s!"), *Spell->Name));
        ++CurrentSnapshot.Turn;
    }
}

void AABFPFirstPersonPawn::NewCharacter()
{
    if (IsTypingCharacterName() || IsLetterMenuActive() || ActiveMenu == EABFPMenuMode::PauseMenu) return;
    ExecuteNewCharacter();
}

void AABFPFirstPersonPawn::ExecuteNewCharacter()
{
    if (ActiveMenu == EABFPMenuMode::CharacterCreation) return;
    if (CurrentSnapshot.Birth.bActive)
    {
        ActiveMenu = EABFPMenuMode::CharacterCreation;
        SelectedMenuIndex = 0;
        DeleteSaveConfirmSeconds = 0.0f;
        DeleteSaveConfirmIndex = INDEX_NONE;
        return;
    }
    if (bIsRunning) StopRunning();

    if (!CurrentSnapshot.bPlayerDead && NewCharConfirmSeconds <= 0.0f)
    {
        NewCharConfirmSeconds = 4.0f;
        AddStatusMessage(ActiveMenu == EABFPMenuMode::SaveLoad
            ? TEXT("Press [Shift+N] again within 4s to save & create a brand-new character.")
            : TEXT("Press [Enter] on New Character again within 4s to save & roll a new hero."));
        return;
    }

    NewCharConfirmSeconds = 0.0f;
    ActiveMenu = EABFPMenuMode::None;
    SelectedMenuIndex = 0;
    DeleteSaveConfirmSeconds = 0.0f;
    DeleteSaveConfirmIndex = INDEX_NONE;
    if (bLiveMode)
    {
        if (NetworkClient.SendCommand(TEXT("NEW_CHAR")))
        {
            bAwaitingServerTurn = true;
            AwaitingTurnSeconds = 0.0f;
            AddStatusMessage(TEXT("Opening Character Creation..."));
        }
    }
    else
    {
        OpenDemoCharacterCreation();
    }
}

void AABFPFirstPersonPawn::QuickSave()
{
    if (IsTypingCharacterName() || IsLetterMenuActive()) return;
    ExecuteQuickSave();
}

void AABFPFirstPersonPawn::ExecuteQuickSave()
{
    if (CurrentSnapshot.Birth.bActive || CurrentSnapshot.bPlayerDead)
    {
        AddStatusMessage(TEXT("Create or load a living character before saving."));
        return;
    }
    if (bIsRunning) StopRunning();

    if (bLiveMode)
    {
        if (!bHaveAuthoritativeState)
        {
            AddStatusMessage(TEXT("Waiting for Angband host state before saving..."));
            return;
        }
        SendSimpleCommand(TEXT("SAVE"));
        return;
    }

    /* Offline demo save simulation */
    const FString HeroName = CurrentSnapshot.PlayerName.IsEmpty() ? TEXT("Hero") : CurrentSnapshot.PlayerName;
    const FString Desc = FString::Printf(TEXT("%s, L%d %s %s, at DL%d"),
        *HeroName, CurrentSnapshot.PlayerLevel, *CurrentSnapshot.PlayerRaceName,
        *CurrentSnapshot.PlayerClassName, CurrentSnapshot.DungeonDepth);
    FABFPSaveEntry* Existing = CurrentSnapshot.Saves.FindByPredicate(
        [&HeroName](const FABFPSaveEntry& E) { return E.Name == HeroName; });
    if (Existing)
    {
        Existing->Description = Desc;
        Existing->bIsCurrent = true;
        Existing->bIsDead = false;
    }
    else
    {
        FABFPSaveEntry Entry;
        Entry.Name = HeroName;
        Entry.Description = Desc;
        Entry.bIsCurrent = true;
        Entry.bIsDead = false;
        CurrentSnapshot.Saves.Insert(MoveTemp(Entry), 0);
    }
    AddStatusMessage(FString::Printf(TEXT("Demo game saved (%s)."), *Desc));
}

void AABFPFirstPersonPawn::ToggleSaves()
{
    if (IsTypingCharacterName() || IsLetterMenuActive()) return;
    if (bIsRunning) StopRunning();

    ActiveMenu = EABFPMenuMode::SaveLoad;
    SelectedMenuIndex = 0;
    bSuppressMenuLetterInputThisTick = true;
    DeleteSaveConfirmSeconds = 0.0f;
    DeleteSaveConfirmIndex = INDEX_NONE;
    ClampSelectedMenuIndex();
}

void AABFPFirstPersonPawn::RequestInspectActiveTarget()
{
    const FABFPEntity* Target = GetActiveRangedTarget(nullptr);
    if (!Target)
    {
        int32 BestDistSq = MAX_int32;
        for (const FABFPEntity& E : CurrentSnapshot.Entities)
        {
            if (E.Type != EABFPEntityType::Monster || E.HitPoints <= 0) continue;
            const int32 DSq = FMath::Square(E.X - CurrentSnapshot.PlayerX) +
                FMath::Square(E.Y - CurrentSnapshot.PlayerY);
            if (DSq < BestDistSq)
            {
                BestDistSq = DSq;
                Target = &E;
            }
        }
    }
    if (!Target)
    {
        AddStatusMessage(TEXT("No visible monster to inspect."));
        ActiveMenu = EABFPMenuMode::None;
        return;
    }
    LockedTargetId = Target->Id;
    if (bLiveMode)
    {
        if (!ActiveMonsterLore.bActive || ActiveMonsterLore.KindId != Target->KindId)
        {
            ActiveMonsterLore = FABFPMonsterLore();
            ActiveMonsterLore.bActive = true;
            ActiveMonsterLore.KindId = Target->KindId;
            ActiveMonsterLore.Name = Target->Name;
            ActiveMonsterLore.Level = (Target->VariantId >> 16) & 0x7F;
            ActiveMonsterLore.bUnique = (Target->VariantId & (1 << 8)) != 0;
            ActiveMonsterLore.Body = TEXT("Consulting monster memory...");
        }
        SendSimpleCommand(FString::Printf(TEXT("INSPECT %d"), Target->KindId));
    }
    else
    {
        ActiveMonsterLore = FABFPMonsterLore();
        ActiveMonsterLore.bActive = true;
        ActiveMonsterLore.KindId = Target->KindId;
        ActiveMonsterLore.Name = Target->Name;
        ActiveMonsterLore.Level = FMath::Max(1, CurrentSnapshot.DungeonDepth);
        ActiveMonsterLore.Speed = 0;
        ActiveMonsterLore.ArmorClass = 16;
        ActiveMonsterLore.AvgHitPoints = Target->MaxHitPoints;
        ActiveMonsterLore.Body = FString::Printf(
            TEXT("The %s\nOffline preview creature standing at (%d, %d) with %d/%d HP."),
            *Target->Name, Target->X, Target->Y, Target->HitPoints, Target->MaxHitPoints);
    }
}

void AABFPFirstPersonPawn::ToggleMonsterLore()
{
    if (IsTypingCharacterName() || IsLetterMenuActive()) return;
    if (ActiveMenu == EABFPMenuMode::CharacterCreation || CurrentSnapshot.Birth.bActive) return;
    if (ActiveMenu == EABFPMenuMode::MonsterLore)
    {
        ActiveMenu = EABFPMenuMode::None;
        return;
    }
    if (ActiveMenu != EABFPMenuMode::None) return;
    if (bIsRunning) StopRunning();

    ActiveMenu = EABFPMenuMode::MonsterLore;
    RequestInspectActiveTarget();
}

void AABFPFirstPersonPawn::MenuClose()
{
    APlayerController* ClosePC = Cast<APlayerController>(GetController());
    const bool bEscapePressed = ClosePC && ClosePC->WasInputKeyJustPressed(EKeys::Escape);
    const bool bBackSpacePressed = ClosePC && ClosePC->WasInputKeyJustPressed(EKeys::BackSpace);

    if (ActiveMenu == EABFPMenuMode::PauseMenu)
    {
        ActiveMenu = (bPauseReturnToBirth && CurrentSnapshot.Birth.bActive)
            ? EABFPMenuMode::CharacterCreation : EABFPMenuMode::None;
        bPauseReturnToBirth = false;
        SelectedMenuIndex = 0;
        return;
    }
    if (ActiveMenu == EABFPMenuMode::CharacterCreation)
    {
        if (BirthFocusColumn == 3)
        {
            /* BackSpace erases characters via TickCharacterNameInput(); only Escape leaves the name box. */
            if (bBackSpacePressed)
            {
                return;
            }
            if (bLiveMode && !BirthDraftName.TrimStartAndEnd().IsEmpty())
            {
                SendSimpleCommand(FString::Printf(TEXT("BIRTH_NAME %s"), *BirthDraftName.TrimStartAndEnd()));
            }
            BirthFocusColumn = 4;
            return;
        }
        if (bEscapePressed)
        {
            ActiveMenu = EABFPMenuMode::PauseMenu;
            bPauseReturnToBirth = true;
            SelectedMenuIndex = 0;
            return;
        }
        if (!bLiveMode)
        {
            CurrentSnapshot.Birth.bActive = false;
            ActiveMenu = EABFPMenuMode::None;
        }
        return;
    }
    if (ActiveMenu == EABFPMenuMode::SaveLoad)
    {
        ActiveMenu = CurrentSnapshot.Birth.bActive
            ? EABFPMenuMode::CharacterCreation : EABFPMenuMode::None;
        SelectedMenuIndex = 0;
        DeleteSaveConfirmSeconds = 0.0f;
        DeleteSaveConfirmIndex = INDEX_NONE;
        return;
    }
    if (ActiveMenu != EABFPMenuMode::None)
    {
        ActiveMenu = EABFPMenuMode::None;
        SelectedMenuIndex = 0;
    }
    else if (bExpandedMinimap)
    {
        bExpandedMinimap = false;
    }
    else if (bShowHelpOverlay)
    {
        bShowHelpOverlay = false;
    }
    else if (bIsRunning)
    {
        StopRunning();
    }
    else if (bAutoExploring)
    {
        StopAutoExplore(TEXT("Auto-explore cancelled."));
    }
    else if (bSmartResting)
    {
        StopSmartRest(TEXT("Resting cancelled."));
    }
    else if (bEscapePressed)
    {
        ActiveMenu = EABFPMenuMode::PauseMenu;
        bPauseReturnToBirth = CurrentSnapshot.Birth.bActive;
        SelectedMenuIndex = 0;
    }
}

void AABFPFirstPersonPawn::MenuTab()
{
    if (ActiveMenu == EABFPMenuMode::None)
    {
        CycleRangedTarget();
        return;
    }
    if (ActiveMenu == EABFPMenuMode::MonsterLore)
    {
        CycleRangedTarget();
        RequestInspectActiveTarget();
        return;
    }
    if (ActiveMenu == EABFPMenuMode::CharacterCreation)
    {
        if (BirthFocusColumn == 3 && bLiveMode && !BirthDraftName.TrimStartAndEnd().IsEmpty())
        {
            SendSimpleCommand(FString::Printf(TEXT("BIRTH_NAME %s"), *BirthDraftName.TrimStartAndEnd()));
        }
        BirthFocusColumn = (BirthFocusColumn + 1) % 5;
        return;
    }
    if (ActiveMenu == EABFPMenuMode::Inventory)
    {
        ActiveMenu = EABFPMenuMode::Equipment;
    }
    else if (ActiveMenu == EABFPMenuMode::Equipment)
    {
        ActiveMenu = EABFPMenuMode::CharacterSheet;
    }
    else if (ActiveMenu == EABFPMenuMode::CharacterSheet)
    {
        ActiveMenu = EABFPMenuMode::Inventory;
    }
    else if (ActiveMenu == EABFPMenuMode::ShopBuy)
    {
        ActiveMenu = EABFPMenuMode::ShopSell;
    }
    else if (ActiveMenu == EABFPMenuMode::ShopSell)
    {
        ActiveMenu = EABFPMenuMode::ShopBuy;
    }
    SelectedMenuIndex = 0;
    bSuppressMenuLetterInputThisTick = true;
    ClampSelectedMenuIndex();
}

void AABFPFirstPersonPawn::SendSimpleCommand(const FString& Command)
{
    if (!bLiveMode || !bHaveAuthoritativeState || bAwaitingServerTurn || Command.IsEmpty()) return;
    if (NetworkClient.SendCommand(Command))
    {
        bAwaitingServerTurn = true;
        AwaitingTurnSeconds = 0.0f;
    }
}

void AABFPFirstPersonPawn::MenuConfirm()
{
    if (ActiveMenu == EABFPMenuMode::PauseMenu)
    {
        switch (SelectedMenuIndex)
        {
        case 0: /* Resume Game */
            MenuClose();
            break;
        case 1: /* Save Game */
            ActiveMenu = (bPauseReturnToBirth && CurrentSnapshot.Birth.bActive)
                ? EABFPMenuMode::CharacterCreation : EABFPMenuMode::None;
            bPauseReturnToBirth = false;
            SelectedMenuIndex = 0;
            ExecuteQuickSave();
            break;
        case 2: /* Save & Load Characters */
            ActiveMenu = EABFPMenuMode::SaveLoad;
            bPauseReturnToBirth = false;
            SelectedMenuIndex = 0;
            bSuppressMenuLetterInputThisTick = true;
            ClampSelectedMenuIndex();
            break;
        case 3: /* New Character */
            ExecuteNewCharacter();
            break;
        case 4: /* Toggle Fullscreen / Windowed */
            ToggleFullscreenMode();
            break;
        case 5: /* Save & Quit to Desktop */
            SaveAndQuitGame();
            break;
        default:
            MenuClose();
            break;
        }
        return;
    }

    if (ActiveMenu == EABFPMenuMode::None)
    {
        if (CurrentSnapshot.bPlayerDead)
        {
            NewCharacter();
        }
        else
        {
            PrimaryContextAction();
        }
        return;
    }

    if (ActiveMenu == EABFPMenuMode::CharacterCreation)
    {
        if (BirthFocusColumn < 4)
        {
            if (BirthFocusColumn == 3 && bLiveMode && !BirthDraftName.TrimStartAndEnd().IsEmpty())
            {
                SendSimpleCommand(FString::Printf(TEXT("BIRTH_NAME %s"), *BirthDraftName.TrimStartAndEnd()));
            }
            ++BirthFocusColumn;
            return;
        }
        FString FinalName = BirthDraftName.TrimStartAndEnd();
        if (FinalName.IsEmpty()) FinalName = TEXT("Hero");
        if (bLiveMode)
        {
            SendSimpleCommand(FString::Printf(TEXT("BIRTH_ACCEPT %s"), *FinalName));
        }
        else
        {
            FABFPBirthState& B = CurrentSnapshot.Birth;
            CurrentSnapshot.PlayerName = FinalName;
            if (B.Races.IsValidIndex(B.RaceIndex)) CurrentSnapshot.PlayerRaceName = B.Races[B.RaceIndex].Name;
            if (B.Classes.IsValidIndex(B.ClassIndex)) CurrentSnapshot.PlayerClassName = B.Classes[B.ClassIndex].Name;
            CurrentSnapshot.PlayerHitPoints = B.HitPoints;
            CurrentSnapshot.PlayerMaxHitPoints = B.HitPoints;
            CurrentSnapshot.PlayerGold = B.Gold;
            B.bActive = false;
            ActiveMenu = EABFPMenuMode::None;
            AddStatusMessage(FString::Printf(TEXT("Welcome, %s the %s %s!"),
                *CurrentSnapshot.PlayerName, *CurrentSnapshot.PlayerRaceName, *CurrentSnapshot.PlayerClassName));
        }
        return;
    }

    if (ActiveMenu == EABFPMenuMode::SaveLoad)
    {
        if (!CurrentSnapshot.Saves.IsValidIndex(SelectedMenuIndex))
        {
            AddStatusMessage(TEXT("No saved characters available. Press [P] in-game to save or [N] for a new hero."));
            return;
        }
        const FABFPSaveEntry Save = CurrentSnapshot.Saves[SelectedMenuIndex];
        if (Save.bIsDead)
        {
            AddStatusMessage(FString::Printf(
                TEXT("Cannot load fallen hero '%s'. Press [Del] or [Shift+D] twice to delete it or select a living save."),
                *Save.Name));
            return;
        }
        ActiveMenu = EABFPMenuMode::None;
        SelectedMenuIndex = 0;
        DeleteSaveConfirmSeconds = 0.0f;
        DeleteSaveConfirmIndex = INDEX_NONE;
        if (bLiveMode)
        {
            if (NetworkClient.SendCommand(FString::Printf(TEXT("LOAD %s"), *Save.Name)))
            {
                bAwaitingServerTurn = true;
                AwaitingTurnSeconds = 0.0f;
                bHaveAuthoritativeState = false;
                bWasInBirthMode = false;
                bInterpolatingMove = false;
                AddStatusMessage(FString::Printf(TEXT("Loading saved hero '%s'..."), *Save.Name));
            }
        }
        else
        {
            AddStatusMessage(FString::Printf(TEXT("Loaded demo hero '%s'."), *Save.Name));
        }
        return;
    }

    if (ActiveMenu == EABFPMenuMode::Spellbook)
    {
        if (!CurrentSnapshot.Spells.IsValidIndex(SelectedMenuIndex)) return;
        FABFPSpellEntry& Spell = CurrentSnapshot.Spells[SelectedMenuIndex];
        if ((Spell.Flags & ABFPSpellFlags::Learned) != 0)
        {
            LastCastSpellIndex = Spell.Index;
            PendingEffectSpellName = Spell.Name;
            ActiveMenu = EABFPMenuMode::None;
            SelectedMenuIndex = 0;
            if (bLiveMode)
            {
                if ((Spell.Flags & ABFPSpellFlags::NeedsAim) != 0)
                {
                    SendSimpleCommand(FString::Printf(TEXT("CAST %d %s"), Spell.Index, *BuildAimSuffix()));
                }
                else
                {
                    SendSimpleCommand(FString::Printf(TEXT("CAST %d %d"), Spell.Index, GetFacingKeypadDirection()));
                }
            }
            else
            {
                PlayPlayerSpellCast();
                if (Dungeon)
                {
                    Dungeon->SpawnSpellEffectRing(GetActorLocation() + FVector(0.0f, 0.0f, 6.0f),
                        FLinearColor(0.38f, 0.84f, 1.0f), 0.38f, 2.55f, 0.60f, 6.0f);
                }
                PendingEffectSpellName.Reset();
                CurrentSnapshot.PlayerMana = FMath::Max(0, CurrentSnapshot.PlayerMana - Spell.Mana);
                AddStatusMessage(FString::Printf(TEXT("You cast %s!"), *Spell.Name));
                ++CurrentSnapshot.Turn;
            }
        }
        else if ((Spell.Flags & ABFPSpellFlags::CanStudy) != 0)
        {
            if (bLiveMode)
            {
                SendSimpleCommand(FString::Printf(TEXT("STUDY %d %d"), Spell.Index, Spell.BookIndex));
            }
            else
            {
                Spell.Flags |= (ABFPSpellFlags::Learned | ABFPSpellFlags::CanCast);
                Spell.Flags &= ~ABFPSpellFlags::CanStudy;
                CurrentSnapshot.PlayerNewSpells = FMath::Max(0, CurrentSnapshot.PlayerNewSpells - 1);
                AddStatusMessage(FString::Printf(TEXT("You have learned the spell of %s."), *Spell.Name));
            }
        }
        else
        {
            AddStatusMessage(FString::Printf(TEXT("Cannot study %s yet (requires Lv %d and an open study slot)."),
                *Spell.Name, Spell.Level));
        }
        return;
    }

    if (ActiveMenu == EABFPMenuMode::Inventory)
    {
        const TArray<int32> Pack = GetMenuInventoryIndices(false);
        if (!Pack.IsValidIndex(SelectedMenuIndex)) return;
        const FABFPInventoryItem& Item = CurrentSnapshot.Inventory[Pack[SelectedMenuIndex]];
        if ((Item.Flags & ABFPItemFlags::Ammo) != 0 && CurrentSnapshot.bHasLauncher)
        {
            ActiveMenu = EABFPMenuMode::None;
            SelectedMenuIndex = 0;
            if (bLiveMode)
            {
                SendSimpleCommand(FString::Printf(TEXT("FIRE %d %s"), Item.Index, *BuildAimSuffix()));
            }
            else
            {
                PlayPlayerAttackSwing();
                AddStatusMessage(FString::Printf(TEXT("You fire %s!"), *Item.Name));
            }
            return;
        }
        if ((Item.Flags & (ABFPItemFlags::Potion | ABFPItemFlags::Scroll |
            ABFPItemFlags::Food | ABFPItemFlags::Usable | ABFPItemFlags::Fuel)) != 0)
        {
            MenuUseSelected();
        }
        else if ((Item.Flags & ABFPItemFlags::Wearable) != 0)
        {
            MenuWieldSelected();
        }
        else
        {
            AddStatusMessage(FString::Printf(TEXT("Cannot directly use %s."), *Item.Name));
        }
        return;
    }

    if (ActiveMenu == EABFPMenuMode::Equipment)
    {
        MenuTakeOffSelected();
        return;
    }

    if (ActiveMenu == EABFPMenuMode::ShopBuy)
    {
        if (!CurrentSnapshot.Shop.bActive || !CurrentSnapshot.Shop.Items.IsValidIndex(SelectedMenuIndex)) return;
        const FABFPShopItem& ShopItem = CurrentSnapshot.Shop.Items[SelectedMenuIndex];
        if (!CurrentSnapshot.Shop.bIsHome && ShopItem.Price > CurrentSnapshot.PlayerGold)
        {
            AddStatusMessage(TEXT("You do not have enough gold."));
            return;
        }
        if (bLiveMode)
        {
            SendSimpleCommand(FString::Printf(TEXT("BUY %d 1"), ShopItem.Index));
        }
        else
        {
            CurrentSnapshot.PlayerGold -= ShopItem.Price;
            AddStatusMessage(FString::Printf(TEXT("You buy %s for %d gold."), *ShopItem.Name, ShopItem.Price));
        }
        return;
    }

    if (ActiveMenu == EABFPMenuMode::ShopSell)
    {
        if (!CurrentSnapshot.Shop.bActive) return;
        const TArray<int32> Pack = GetMenuInventoryIndices(false);
        if (!Pack.IsValidIndex(SelectedMenuIndex)) return;
        const FABFPInventoryItem& Item = CurrentSnapshot.Inventory[Pack[SelectedMenuIndex]];
        if (!CurrentSnapshot.Shop.bIsHome && (Item.Flags & ABFPItemFlags::Sellable) == 0)
        {
            AddStatusMessage(TEXT("This shop does not buy that item."));
            return;
        }
        if (bLiveMode)
        {
            SendSimpleCommand(FString::Printf(TEXT("SELL %d 1"), Item.Index));
        }
        else
        {
            CurrentSnapshot.PlayerGold += Item.SellPrice;
            AddStatusMessage(FString::Printf(TEXT("You sell %s for %d gold."), *Item.Name, Item.SellPrice));
        }
    }
}

void AABFPFirstPersonPawn::ExecuteInventoryItem(const FABFPInventoryItem& Item)
{
    if (bLiveMode)
    {
        if ((Item.Flags & ABFPItemFlags::Ammo) != 0 && CurrentSnapshot.bHasLauncher)
        {
            ActiveMenu = EABFPMenuMode::None;
            SelectedMenuIndex = 0;
            PlayPlayerRangedShot();
            SendSimpleCommand(FString::Printf(TEXT("FIRE %d %s"), Item.Index, *BuildAimSuffix()));
            return;
        }
        if ((Item.Flags & ABFPItemFlags::Potion) != 0)
        {
            SendSimpleCommand(FString::Printf(TEXT("QUAFF %d"), Item.Index));
        }
        else if ((Item.Flags & ABFPItemFlags::Scroll) != 0)
        {
            PendingEffectSpellName = Item.Name;
            SendSimpleCommand(FString::Printf(TEXT("READ %d"), Item.Index));
        }
        else if ((Item.Flags & ABFPItemFlags::Food) != 0)
        {
            SendSimpleCommand(FString::Printf(TEXT("EAT %d"), Item.Index));
        }
        else if ((Item.Flags & ABFPItemFlags::Fuel) != 0)
        {
            SendSimpleCommand(FString::Printf(TEXT("REFILL %d"), Item.Index));
        }
        else if ((Item.Flags & ABFPItemFlags::Usable) != 0)
        {
            ActiveMenu = EABFPMenuMode::None;
            SelectedMenuIndex = 0;
            PendingEffectSpellName = Item.Name;
            SendSimpleCommand(FString::Printf(TEXT("USE %d %s"), Item.Index, *BuildAimSuffix()));
        }
        else if ((Item.Flags & ABFPItemFlags::Wearable) != 0)
        {
            SendSimpleCommand(FString::Printf(TEXT("WIELD %d"), Item.Index));
        }
        else
        {
            AddStatusMessage(FString::Printf(TEXT("You cannot use %s."), *Item.Name));
        }
        return;
    }

    AddStatusMessage(FString::Printf(TEXT("You use %s."), *Item.Name));
    if ((Item.Flags & ABFPItemFlags::Potion) != 0)
    {
        CurrentSnapshot.PlayerHitPoints = CurrentSnapshot.PlayerMaxHitPoints;
    }
    ++CurrentSnapshot.Turn;
}

void AABFPFirstPersonPawn::MenuUseSelected()
{
    if (ActiveMenu == EABFPMenuMode::Spellbook)
    {
        MenuConfirm();
        return;
    }
    if (ActiveMenu != EABFPMenuMode::Inventory) return;
    const TArray<int32> Pack = GetMenuInventoryIndices(false);
    if (!Pack.IsValidIndex(SelectedMenuIndex)) return;
    const FABFPInventoryItem& Item = CurrentSnapshot.Inventory[Pack[SelectedMenuIndex]];
    ExecuteInventoryItem(Item);
}

void AABFPFirstPersonPawn::MenuWieldSelected()
{
    if (ActiveMenu != EABFPMenuMode::Inventory) return;
    const TArray<int32> Pack = GetMenuInventoryIndices(false);
    if (!Pack.IsValidIndex(SelectedMenuIndex)) return;
    const FABFPInventoryItem& Item = CurrentSnapshot.Inventory[Pack[SelectedMenuIndex]];
    if ((Item.Flags & ABFPItemFlags::Wearable) == 0)
    {
        AddStatusMessage(FString::Printf(TEXT("You cannot wield or wear %s."), *Item.Name));
        return;
    }
    if (bLiveMode)
    {
        SendSimpleCommand(FString::Printf(TEXT("WIELD %d"), Item.Index));
    }
    else
    {
        AddStatusMessage(FString::Printf(TEXT("You equip %s."), *Item.Name));
    }
}

void AABFPFirstPersonPawn::MenuTakeOffSelected()
{
    if (ActiveMenu != EABFPMenuMode::Equipment) return;
    const TArray<int32> Gear = GetMenuInventoryIndices(true);
    if (!Gear.IsValidIndex(SelectedMenuIndex)) return;
    const FABFPInventoryItem& Item = CurrentSnapshot.Inventory[Gear[SelectedMenuIndex]];
    if (bLiveMode)
    {
        SendSimpleCommand(FString::Printf(TEXT("TAKEOFF %d"), Item.Index));
    }
    else
    {
        AddStatusMessage(FString::Printf(TEXT("You take off %s."), *Item.Name));
    }
}

void AABFPFirstPersonPawn::MenuDropSelected()
{
    if (ActiveMenu == EABFPMenuMode::SaveLoad)
    {
        if (!CurrentSnapshot.Saves.IsValidIndex(SelectedMenuIndex)) return;
        const FABFPSaveEntry& Save = CurrentSnapshot.Saves[SelectedMenuIndex];
        if (Save.bIsCurrent && !CurrentSnapshot.bPlayerDead && !CurrentSnapshot.Birth.bActive)
        {
            AddStatusMessage(TEXT("Cannot delete the currently active hero."));
            return;
        }
        if (DeleteSaveConfirmIndex != SelectedMenuIndex || DeleteSaveConfirmSeconds <= 0.0f)
        {
            DeleteSaveConfirmIndex = SelectedMenuIndex;
            DeleteSaveConfirmSeconds = 3.5f;
            AddStatusMessage(FString::Printf(
                TEXT("Press [Del] or [Shift+D] again within 3.5s to permanently delete save '%s'."), *Save.Name));
            return;
        }
        const FString TargetName = Save.Name;
        DeleteSaveConfirmIndex = INDEX_NONE;
        DeleteSaveConfirmSeconds = 0.0f;
        if (bLiveMode)
        {
            if (NetworkClient.SendCommand(FString::Printf(TEXT("DELETE_SAVE %s"), *TargetName)))
            {
                bAwaitingServerTurn = true;
                AwaitingTurnSeconds = 0.0f;
            }
        }
        else
        {
            CurrentSnapshot.Saves.RemoveAt(SelectedMenuIndex);
            ClampSelectedMenuIndex();
            AddStatusMessage(FString::Printf(TEXT("Deleted demo save '%s'."), *TargetName));
        }
        return;
    }
    if (ActiveMenu != EABFPMenuMode::Inventory && ActiveMenu != EABFPMenuMode::Equipment) return;
    const TArray<int32> List = GetMenuInventoryIndices(ActiveMenu == EABFPMenuMode::Equipment);
    if (!List.IsValidIndex(SelectedMenuIndex)) return;
    const FABFPInventoryItem& Item = CurrentSnapshot.Inventory[List[SelectedMenuIndex]];
    if (bLiveMode)
    {
        SendSimpleCommand(FString::Printf(TEXT("DROP %d 1"), Item.Index));
    }
    else
    {
        AddStatusMessage(FString::Printf(TEXT("You drop %s."), *Item.Name));
    }
}

void AABFPFirstPersonPawn::MenuRefillSelected()
{
    if (ActiveMenu != EABFPMenuMode::Inventory) return;
    const TArray<int32> Pack = GetMenuInventoryIndices(false);
    if (!Pack.IsValidIndex(SelectedMenuIndex)) return;
    const FABFPInventoryItem& Item = CurrentSnapshot.Inventory[Pack[SelectedMenuIndex]];
    if ((Item.Flags & ABFPItemFlags::Fuel) == 0)
    {
        AddStatusMessage(TEXT("Select a flask of oil or torch to refill your light."));
        return;
    }
    if (bLiveMode)
    {
        SendSimpleCommand(FString::Printf(TEXT("REFILL %d"), Item.Index));
    }
    else
    {
        AddStatusMessage(TEXT("You refill your lantern."));
    }
}

void AABFPFirstPersonPawn::MenuThrowSelected()
{
    if (ActiveMenu != EABFPMenuMode::Inventory) return;
    const TArray<int32> Pack = GetMenuInventoryIndices(false);
    if (!Pack.IsValidIndex(SelectedMenuIndex)) return;
    const FABFPInventoryItem& Item = CurrentSnapshot.Inventory[Pack[SelectedMenuIndex]];
    ActiveMenu = EABFPMenuMode::None;
    SelectedMenuIndex = 0;
    if (bLiveMode)
    {
        SendSimpleCommand(FString::Printf(TEXT("THROW %d %s"), Item.Index, *BuildAimSuffix()));
    }
    else
    {
        PlayPlayerAttackSwing();
        AddStatusMessage(FString::Printf(TEXT("You throw %s!"), *Item.Name));
        ++CurrentSnapshot.Turn;
    }
}

void AABFPFirstPersonPawn::QuickQuaff()
{
    if (ActiveMenu != EABFPMenuMode::None) return;
    if (bIsRunning) StopRunning();
    if (bAutoExploring) StopAutoExplore();
    if (bSmartResting) StopSmartRest();

    int32 BestIdx = INDEX_NONE;
    FString BestName;
    for (const FABFPInventoryItem& Item : CurrentSnapshot.Inventory)
    {
        if (Item.bEquipped || (Item.Flags & ABFPItemFlags::Potion) == 0) continue;
        const FString Lower = Item.Name.ToLower();
        if (BestIdx == INDEX_NONE || Lower.Contains(TEXT("cure")) || Lower.Contains(TEXT("heal")))
        {
            BestIdx = Item.Index;
            BestName = Item.Name;
            if (Lower.Contains(TEXT("cure")) || Lower.Contains(TEXT("heal"))) break;
        }
    }

    if (BestIdx == INDEX_NONE)
    {
        AddStatusMessage(TEXT("No potions in your pack."));
        return;
    }
    if (bLiveMode)
    {
        SendSimpleCommand(FString::Printf(TEXT("QUAFF %d"), BestIdx));
    }
    else
    {
        CurrentSnapshot.PlayerHitPoints = CurrentSnapshot.PlayerMaxHitPoints;
        AddStatusMessage(FString::Printf(TEXT("You quaff %s."), *BestName));
    }
}

void AABFPFirstPersonPawn::QuickEscape()
{
    if (IsTypingCharacterName() || IsLetterMenuActive()) return;
    if (ActiveMenu != EABFPMenuMode::None) return;
    if (bIsRunning) StopRunning();
    if (bAutoExploring) StopAutoExplore();
    if (bSmartResting) StopSmartRest();

    int32 BestIdx = INDEX_NONE;
    int32 BestScore = -1;
    FString BestName;
    for (const FABFPInventoryItem& Item : CurrentSnapshot.Inventory)
    {
        if (Item.bEquipped || (Item.Flags & ABFPItemFlags::Scroll) == 0) continue;
        const FString Low = Item.Name.ToLower();
        int32 Score = 0;
        if (Low.Contains(TEXT("phase door"))) Score = 100;
        else if (Low.Contains(TEXT("teleport level"))) Score = 70;
        else if (Low.Contains(TEXT("teleportation"))) Score = 85;
        if (Score > BestScore)
        {
            BestScore = Score;
            BestIdx = Item.Index;
            BestName = Item.Name;
        }
    }
    if (BestIdx == INDEX_NONE)
    {
        AddStatusMessage(TEXT("No Phase Door or Teleportation scrolls in your pack."));
        return;
    }
    if (bLiveMode)
    {
        PendingEffectSpellName = BestName;
        SendSimpleCommand(FString::Printf(TEXT("READ %d"), BestIdx));
    }
    else
    {
        AddStatusMessage(FString::Printf(TEXT("You read %s."), *BestName));
    }
}

void AABFPFirstPersonPawn::QuickEat()
{
    if (ActiveMenu == EABFPMenuMode::CharacterCreation)
    {
        if (IsTypingCharacterName()) return;
        if (bLiveMode)
        {
            SendSimpleCommand(TEXT("BIRTH_RESET 1"));
        }
        else
        {
            CurrentSnapshot.Birth.bRolled = false;
            CurrentSnapshot.Birth.PointsLeft = 20;
            CurrentSnapshot.Birth.StatsBase = { 10, 10, 10, 10, 10 };
            CurrentSnapshot.Birth.PointsSpent = { 0, 0, 0, 0, 0 };
            RecalcDemoBirthStats();
        }
        return;
    }
    if (ActiveMenu != EABFPMenuMode::None) return;
    if (bIsRunning) StopRunning();
    if (bAutoExploring) StopAutoExplore();
    if (bSmartResting) StopSmartRest();

    for (const FABFPInventoryItem& Item : CurrentSnapshot.Inventory)
    {
        if (Item.bEquipped || (Item.Flags & ABFPItemFlags::Food) == 0) continue;
        if (bLiveMode)
        {
            SendSimpleCommand(FString::Printf(TEXT("EAT %d"), Item.Index));
        }
        else
        {
            CurrentSnapshot.PlayerFoodPct = 100;
            AddStatusMessage(FString::Printf(TEXT("You eat %s."), *Item.Name));
        }
        return;
    }
    AddStatusMessage(TEXT("No food in your pack."));
}

void AABFPFirstPersonPawn::RestTurn()
{
    if (ActiveMenu == EABFPMenuMode::CharacterCreation)
    {
        if (IsTypingCharacterName()) return;
        if (bLiveMode)
        {
            SendSimpleCommand(TEXT("BIRTH_ROLL"));
        }
        else
        {
            CurrentSnapshot.Birth.bRolled = true;
            CurrentSnapshot.Birth.PointsLeft = 0;
            for (int32 s = 0; s < 5; ++s)
            {
                CurrentSnapshot.Birth.StatsBase[s] = FMath::RandRange(10, 17);
                CurrentSnapshot.Birth.PointsSpent[s] = 0;
            }
            RecalcDemoBirthStats();
        }
        return;
    }
    if (ActiveMenu != EABFPMenuMode::None) return;
    if (bIsRunning) StopRunning();
    if (bAutoExploring) StopAutoExplore();

    if (APlayerController* PC = Cast<APlayerController>(GetController()))
    {
        if (PC->IsInputKeyDown(EKeys::LeftShift) || PC->IsInputKeyDown(EKeys::RightShift))
        {
            StartSmartRest();
            return;
        }
    }

    if (bSmartResting)
    {
        StopSmartRest(TEXT("Resting stopped."));
        return;
    }

    if (bLiveMode)
    {
        SendSimpleCommand(TEXT("REST"));
        return;
    }
    CurrentSnapshot.PlayerHitPoints = CurrentSnapshot.PlayerMaxHitPoints;
    CurrentSnapshot.PlayerMana = CurrentSnapshot.PlayerMaxMana;
    CurrentSnapshot.Turn += 10;
    AddStatusMessage(TEXT("You rest and recover your strength."));
}

void AABFPFirstPersonPawn::InteractForward()
{
    if (IsTypingCharacterName() || IsLetterMenuActive()) return;
    if (ActiveMenu == EABFPMenuMode::CharacterCreation)
    {
        BirthFocusColumn = 4;
        MenuConfirm();
        return;
    }
    if (ActiveMenu != EABFPMenuMode::None) return;
    if (bIsRunning) StopRunning();
    if (bAutoExploring) StopAutoExplore();
    if (bSmartResting) StopSmartRest();

    if (CurrentSnapshot.Shop.bActive)
    {
        ToggleShop();
        return;
    }

    const FIntPoint Delta = GetFacingGridDelta();
    const FABFPCell* AheadCell = (Delta.X != 0 || Delta.Y != 0)
        ? FindCellAt(CurrentSnapshot.PlayerX + Delta.X, CurrentSnapshot.PlayerY + Delta.Y)
        : nullptr;
    const bool bInteractableAhead = AheadCell && (
        AheadCell->Terrain == EABFPTerrain::Door ||
        AheadCell->Terrain == EABFPTerrain::DoorOpen ||
        AheadCell->Terrain == EABFPTerrain::Trap ||
        AheadCell->Terrain == EABFPTerrain::Rubble ||
        AheadCell->Terrain == EABFPTerrain::Vein ||
        AheadCell->Terrain == EABFPTerrain::Shop);

    if (!bInteractableAhead)
    {
        if (FindEntityAt(CurrentSnapshot.PlayerX, CurrentSnapshot.PlayerY, EABFPEntityType::Object) != nullptr)
        {
            AutoPickup();
            return;
        }
        if (const FABFPCell* UnderfootCell = FindCellAt(CurrentSnapshot.PlayerX, CurrentSnapshot.PlayerY))
        {
            if (UnderfootCell->Terrain == EABFPTerrain::StairsDown)
            {
                GoDown();
                return;
            }
            if (UnderfootCell->Terrain == EABFPTerrain::StairsUp)
            {
                GoUp();
                return;
            }
        }
    }

    if (Delta.X == 0 && Delta.Y == 0) return;

    if (bLiveMode)
    {
        SendSimpleCommand(DirectionCommandName(TEXT("ALTER"), Delta.X, Delta.Y));
        return;
    }

    TryDemoInteract(Delta.X, Delta.Y);
}

void AABFPFirstPersonPawn::PrimaryContextAction()
{
    if (ActiveMenu != EABFPMenuMode::None || bExpandedMinimap) return;
    if (CurrentSnapshot.bPlayerDead || CurrentSnapshot.Birth.bActive) return;
    if (bIsRunning)
    {
        StopRunning();
        return;
    }
    if (bAutoExploring)
    {
        StopAutoExplore(TEXT("Auto-explore stopped."));
        return;
    }
    if (bSmartResting)
    {
        StopSmartRest(TEXT("Resting stopped."));
        return;
    }

    const FIntPoint Delta = GetFacingGridDelta();
    const int32 AheadX = CurrentSnapshot.PlayerX + Delta.X;
    const int32 AheadY = CurrentSnapshot.PlayerY + Delta.Y;

    /* 1. Melee attack creature standing directly ahead */
    if ((Delta.X != 0 || Delta.Y != 0) &&
        FindEntityAt(AheadX, AheadY, EABFPEntityType::Monster) != nullptr)
    {
        MoveRelative(FVector2D(1.0f, 0.0f));
        return;
    }

    /* 2. Open shop or interact with door / trap / rubble directly ahead */
    if (CurrentSnapshot.Shop.bActive)
    {
        ToggleShop();
        return;
    }
    if (const FABFPCell* AheadCell = FindCellAt(AheadX, AheadY))
    {
        if (AheadCell->Terrain == EABFPTerrain::Door ||
            AheadCell->Terrain == EABFPTerrain::Trap ||
            AheadCell->Terrain == EABFPTerrain::Rubble ||
            AheadCell->Terrain == EABFPTerrain::Vein ||
            AheadCell->Terrain == EABFPTerrain::Shop)
        {
            InteractForward();
            return;
        }
    }

    /* 3. Pick up item directly underfoot */
    if (FindEntityAt(CurrentSnapshot.PlayerX, CurrentSnapshot.PlayerY, EABFPEntityType::Object) != nullptr)
    {
        AutoPickup();
        return;
    }

    /* 4. Ascend / descend stairs underfoot */
    if (const FABFPCell* UnderfootCell = FindCellAt(CurrentSnapshot.PlayerX, CurrentSnapshot.PlayerY))
    {
        if (UnderfootCell->Terrain == EABFPTerrain::StairsDown)
        {
            GoDown();
            return;
        }
        if (UnderfootCell->Terrain == EABFPTerrain::StairsUp)
        {
            GoUp();
            return;
        }
    }

    /* 5. Fire equipped launcher at aimed visible monster with clear line of fire */
    if (CurrentSnapshot.bHasLauncher)
    {
        const FABFPEntity* AimTarget = GetActiveRangedTarget(nullptr);
        if (AimTarget && HasClearLineOfFireTo(AimTarget->X, AimTarget->Y))
        {
            bool bHasAmmo = false;
            for (const FABFPInventoryItem& InvItem : CurrentSnapshot.Inventory)
            {
                if (!InvItem.bEquipped && (InvItem.Flags & (ABFPItemFlags::Ammo | ABFPItemFlags::Quiver)) != 0)
                {
                    bHasAmmo = true;
                    break;
                }
            }
            if (bHasAmmo)
            {
                QuickFire();
                return;
            }
        }
    }
}

namespace
{
    FString NormalizeHotbarItemKey(const FString& RawName)
    {
        FString S = RawName.TrimStartAndEnd().ToLower();
        const int32 ParenIdx = S.Find(TEXT(" ("));
        if (ParenIdx != INDEX_NONE) S = S.Left(ParenIdx);
        const int32 BrackIdx = S.Find(TEXT(" ["));
        if (BrackIdx != INDEX_NONE) S = S.Left(BrackIdx);
        const int32 BraceIdx = S.Find(TEXT(" {"));
        if (BraceIdx != INDEX_NONE) S = S.Left(BraceIdx);
        S = S.TrimStartAndEnd();

        /* Strip leading quantity ("2 ", "15 ") or article ("a ", "an ", "the "). */
        int32 SpaceIdx = INDEX_NONE;
        if (S.FindChar(TEXT(' '), SpaceIdx) && SpaceIdx > 0)
        {
            const FString First = S.Left(SpaceIdx);
            if (First.IsNumeric() || First == TEXT("a") || First == TEXT("an") || First == TEXT("the") || First == TEXT("no"))
            {
                S = S.Mid(SpaceIdx + 1).TrimStartAndEnd();
            }
        }
        S.ReplaceInline(TEXT("potions of "), TEXT("potion of "));
        S.ReplaceInline(TEXT("scrolls of "), TEXT("scroll of "));
        S.ReplaceInline(TEXT("rations of "), TEXT("ration of "));
        S.ReplaceInline(TEXT("flasks of "), TEXT("flask of "));
        S.ReplaceInline(TEXT("wands of "), TEXT("wand of "));
        S.ReplaceInline(TEXT("staves of "), TEXT("staff of "));
        S.ReplaceInline(TEXT("rods of "), TEXT("rod of "));
        S.ReplaceInline(TEXT("mushrooms of "), TEXT("mushroom of "));
        S.ReplaceInline(TEXT("wooden torches"), TEXT("wooden torch"));
        return S;
    }

    FString MakeShortHotbarLabel(const FString& RawName)
    {
        FString Clean = NormalizeHotbarItemKey(RawName);
        const int32 OfIdx = Clean.Find(TEXT(" of "));
        if (OfIdx != INDEX_NONE && OfIdx + 4 < Clean.Len())
        {
            Clean = Clean.Mid(OfIdx + 4);
        }
        /* Title-case and cap at 11 chars for crisp HUD badge readability. */
        bool bCapNext = true;
        for (int32 i = 0; i < Clean.Len(); ++i)
        {
            if (Clean[i] == TEXT(' ') || Clean[i] == TEXT('-'))
            {
                bCapNext = true;
            }
            else if (bCapNext)
            {
                Clean[i] = FChar::ToUpper(Clean[i]);
                bCapNext = false;
            }
        }
        if (Clean.Len() > 11)
        {
            Clean = Clean.Left(10) + TEXT(".");
        }
        return Clean;
    }
}

void AABFPFirstPersonPawn::UpdateFuelFromEquipment(const FABFPInventoryItem* EquippedLight)
{
    const int32 PrevFuel = EquippedLightFuelTurns;
    if (!EquippedLight)
    {
        EquippedLightFuelTurns = -1;
        EquippedLightLabel = TEXT("None");
        return;
    }

    const FString Lower = EquippedLight->Name.ToLower();
    if (Lower.Contains(TEXT("phial")) || Lower.Contains(TEXT("arkenstone")) ||
        Lower.Contains(TEXT("palantir")) || Lower.Contains(TEXT("elendil")) ||
        Lower.Contains(TEXT("galadriel")) || Lower.Contains(TEXT("thrain")) ||
        Lower.Contains(TEXT("star of")) || (EquippedLight->Flags & ABFPItemFlags::Artifact) != 0)
    {
        EquippedLightFuelTurns = -2;
        EquippedLightLabel = Lower.Contains(TEXT("phial")) ? TEXT("Phial") : TEXT("Artifact");
        return;
    }

    EquippedLightLabel = Lower.Contains(TEXT("torch")) ? TEXT("Torch") : TEXT("Lantern");
    if (Lower.Contains(TEXT("(empty)")) || Lower.Contains(TEXT("(0 turns")) || Lower.Contains(TEXT("0 turns of light")))
    {
        EquippedLightFuelTurns = 0;
        if (PrevFuel > 0)
        {
            AddStatusMessage(TEXT("Your light has gone out! Refill or equip a fresh torch in [I]."));
        }
        return;
    }

    /* Parse integer immediately preceding " turn" (e.g., "(with 3420 turns of light)"). */
    const int32 TurnsPos = Lower.Find(TEXT(" turn"));
    if (TurnsPos != INDEX_NONE && TurnsPos > 0)
    {
        int32 EndIdx = TurnsPos - 1;
        while (EndIdx >= 0 && Lower[EndIdx] == TEXT(' ')) --EndIdx;
        int32 StartIdx = EndIdx;
        while (StartIdx >= 0 && FChar::IsDigit(Lower[StartIdx])) --StartIdx;
        if (EndIdx > StartIdx)
        {
            const FString NumStr = Lower.Mid(StartIdx + 1, EndIdx - StartIdx);
            EquippedLightFuelTurns = FCString::Atoi(*NumStr);
            if (PrevFuel >= 150 && EquippedLightFuelTurns > 0 && EquippedLightFuelTurns < 150)
            {
                AddStatusMessage(FString::Printf(
                    TEXT("Warning: %s fuel low (%d turns left)! Refill or swap in [I]."),
                    *EquippedLightLabel, EquippedLightFuelTurns));
            }
            return;
        }
    }

    EquippedLightFuelTurns = -2;
}

void AABFPFirstPersonPawn::SyncLockedTargetRing()
{
    if (!Dungeon) return;
    if (CurrentSnapshot.bPlayerDead || CurrentSnapshot.Birth.bActive || ActiveMenu == EABFPMenuMode::CharacterCreation)
    {
        Dungeon->SetLockedTargetVisual(false, FVector::ZeroVector, true, false);
        return;
    }

    bool bManualLock = false;
    const FABFPEntity* Target = GetActiveRangedTarget(&bManualLock);
    if (!Target || Target->HitPoints <= 0)
    {
        Dungeon->SetLockedTargetVisual(false, FVector::ZeroVector, true, false);
        return;
    }

    const float GridCellSize = Dungeon->CellSize;
    const FVector TargetWorld(Target->X * GridCellSize, Target->Y * GridCellSize, 0.0f);
    const bool bClearLOF = HasClearLineOfFireTo(Target->X, Target->Y);
    const bool bIsUnique = (Target->VariantId & (1 << 8)) != 0;
    Dungeon->SetLockedTargetVisual(true, TargetWorld, bClearLOF, bIsUnique);
}

void AABFPFirstPersonPawn::PinSelectedToHotbar(int32 SlotIdx)
{
    if (!HotbarSlots.IsValidIndex(SlotIdx)) return;

    FABFPHotbarSlot& Slot = HotbarSlots[SlotIdx];
    if (ActiveMenu == EABFPMenuMode::Spellbook)
    {
        if (!CurrentSnapshot.Spells.IsValidIndex(SelectedMenuIndex)) return;
        const FABFPSpellEntry& Spell = CurrentSnapshot.Spells[SelectedMenuIndex];
        Slot.bBound = true;
        Slot.bIsSpell = true;
        Slot.SpellIndex = Spell.Index;
        Slot.ItemCategoryId = 0;
        Slot.MatchName = Spell.Name;
        Slot.ShortLabel = (Spell.Name.Len() > 11) ? (Spell.Name.Left(10) + TEXT(".")) : Spell.Name;
        Slot.Accent = FLinearColor(0.46f, 0.80f, 1.0f);
        AddStatusMessage(FString::Printf(TEXT("Pinned spell [%d] %s to hotbar."), SlotIdx + 1, *Spell.Name));
        return;
    }

    if (ActiveMenu == EABFPMenuMode::Inventory)
    {
        const TArray<int32> Pack = GetMenuInventoryIndices(false);
        if (!Pack.IsValidIndex(SelectedMenuIndex)) return;
        const FABFPInventoryItem& Item = CurrentSnapshot.Inventory[Pack[SelectedMenuIndex]];
        Slot.bBound = true;
        Slot.bIsSpell = false;
        Slot.SpellIndex = INDEX_NONE;
        Slot.ItemCategoryId = Item.CategoryId;
        Slot.MatchName = NormalizeHotbarItemKey(Item.Name);
        Slot.ShortLabel = MakeShortHotbarLabel(Item.Name);
        if ((Item.Flags & ABFPItemFlags::Potion) != 0)      Slot.Accent = FLinearColor(0.95f, 0.44f, 0.44f);
        else if ((Item.Flags & ABFPItemFlags::Scroll) != 0) Slot.Accent = FLinearColor(0.46f, 0.86f, 1.0f);
        else if ((Item.Flags & ABFPItemFlags::Food) != 0)   Slot.Accent = FLinearColor(0.95f, 0.78f, 0.36f);
        else if ((Item.Flags & ABFPItemFlags::Usable) != 0) Slot.Accent = FLinearColor(0.84f, 0.56f, 1.0f);
        else if ((Item.Flags & ABFPItemFlags::Fuel) != 0)   Slot.Accent = FLinearColor(1.0f, 0.66f, 0.24f);
        else                                                Slot.Accent = FLinearColor(0.76f, 0.84f, 0.68f);

        AddStatusMessage(FString::Printf(TEXT("Pinned [%d] %s to hotbar."), SlotIdx + 1, *Slot.ShortLabel));
    }
}

int32 AABFPFirstPersonPawn::ResolveHotbarItemQuantity(const FABFPHotbarSlot& Slot, bool* OutCanUse) const
{
    if (OutCanUse) *OutCanUse = false;
    if (!Slot.bBound) return 0;

    if (Slot.bIsSpell)
    {
        for (const FABFPSpellEntry& Sp : CurrentSnapshot.Spells)
        {
            if (Sp.Index == Slot.SpellIndex)
            {
                const bool bReady = (Sp.Flags & ABFPSpellFlags::CanCast) != 0 &&
                    CurrentSnapshot.PlayerMana >= Sp.Mana;
                if (OutCanUse) *OutCanUse = bReady;
                return Sp.Mana;
            }
        }
        return 0;
    }

    int32 TotalQty = 0;
    for (const FABFPInventoryItem& Item : CurrentSnapshot.Inventory)
    {
        if (Item.bEquipped) continue;
        if (NormalizeHotbarItemKey(Item.Name).Equals(Slot.MatchName, ESearchCase::IgnoreCase))
        {
            TotalQty += FMath::Max(1, Item.Quantity);
        }
    }
    if (OutCanUse) *OutCanUse = (TotalQty > 0);
    return TotalQty;
}

void AABFPFirstPersonPawn::ExecuteHotbarSlot(int32 SlotIdx)
{
    if (!HotbarSlots.IsValidIndex(SlotIdx)) return;
    if (ActiveMenu != EABFPMenuMode::None || CurrentSnapshot.bPlayerDead || CurrentSnapshot.Birth.bActive) return;

    const FABFPHotbarSlot& Slot = HotbarSlots[SlotIdx];
    if (!Slot.bBound)
    {
        AddStatusMessage(FString::Printf(TEXT("Hotbar [%d] empty. Highlight an item in [I] or spell in [S] and press [%d] to pin."),
            SlotIdx + 1, SlotIdx + 1));
        return;
    }

    if (bIsRunning) StopRunning();
    if (bAutoExploring) StopAutoExplore();
    if (bSmartResting) StopSmartRest();

    if (Slot.bIsSpell)
    {
        for (const FABFPSpellEntry& Sp : CurrentSnapshot.Spells)
        {
            if (Sp.Index == Slot.SpellIndex)
            {
                if ((Sp.Flags & ABFPSpellFlags::Learned) == 0)
                {
                    AddStatusMessage(FString::Printf(TEXT("You haven't learned %s yet."), *Sp.Name));
                    return;
                }
                LastCastSpellIndex = Sp.Index;
                PendingEffectSpellName = Sp.Name;
                if (bLiveMode)
                {
                    if ((Sp.Flags & ABFPSpellFlags::NeedsAim) != 0)
                    {
                        SendSimpleCommand(FString::Printf(TEXT("CAST %d %s"), Sp.Index, *BuildAimSuffix()));
                    }
                    else
                    {
                        SendSimpleCommand(FString::Printf(TEXT("CAST %d %d"), Sp.Index, GetFacingKeypadDirection()));
                    }
                }
                else
                {
                    PlayPlayerSpellCast();
                    CurrentSnapshot.PlayerMana = FMath::Max(0, CurrentSnapshot.PlayerMana - Sp.Mana);
                    AddStatusMessage(FString::Printf(TEXT("You cast %s!"), *Sp.Name));
                    ++CurrentSnapshot.Turn;
                }
                return;
            }
        }
        AddStatusMessage(FString::Printf(TEXT("Spell '%s' is not available right now."), *Slot.ShortLabel));
        return;
    }

    for (const FABFPInventoryItem& Item : CurrentSnapshot.Inventory)
    {
        if (Item.bEquipped) continue;
        if (NormalizeHotbarItemKey(Item.Name).Equals(Slot.MatchName, ESearchCase::IgnoreCase))
        {
            ExecuteInventoryItem(Item);
            return;
        }
    }
    AddStatusMessage(FString::Printf(TEXT("Out of '%s' (hotbar [%d])."), *Slot.ShortLabel, SlotIdx + 1));
}

void AABFPFirstPersonPawn::StopAutoExplore(const FString& Reason)
{
    const bool bWasActive = bAutoExploring;
    bAutoExploring = false;
    AutoExploreStepsTaken = 0;
    if (!bInterpolatingMove)
    {
        StepBobElapsed = 0.0f;
    }
    if (bWasActive && !Reason.IsEmpty())
    {
        AddStatusMessage(Reason);
    }
}

void AABFPFirstPersonPawn::StopSmartRest(const FString& Reason)
{
    const bool bWasActive = bSmartResting;
    bSmartResting = false;
    SmartRestStepsTaken = 0;
    if (bWasActive && !Reason.IsEmpty())
    {
        AddStatusMessage(Reason);
    }
}

bool AABFPFirstPersonPawn::ComputeNextAutoExploreStep(int32& OutDX, int32& OutDY) const
{
    OutDX = 0;
    OutDY = 0;

    const FIntPoint Start(CurrentSnapshot.PlayerX, CurrentSnapshot.PlayerY);
    auto IsWalkableForExplore = [this, &Start](int32 X, int32 Y) -> bool
    {
        if (X == Start.X && Y == Start.Y) return true;
        const EABFPTerrain T = GetKnownTerrainAt(X, Y);
        if (T != EABFPTerrain::Floor && T != EABFPTerrain::DoorOpen &&
            T != EABFPTerrain::DoorBroken && T != EABFPTerrain::Door &&
            T != EABFPTerrain::StairsUp && T != EABFPTerrain::StairsDown)
        {
            return false;
        }
        if (FindEntityAt(X, Y, EABFPEntityType::Monster) != nullptr) return false;
        if (const FABFPCell* Cell = FindCellAt(X, Y))
        {
            if (Cell->bOccupiedByMonster) return false;
        }
        return true;
    };

    auto TouchesUnknown = [this](int32 X, int32 Y) -> bool
    {
        static const FIntPoint Dirs8[8] = {
            FIntPoint(0, -1), FIntPoint(1, 0), FIntPoint(0, 1), FIntPoint(-1, 0),
            FIntPoint(1, -1), FIntPoint(1, 1), FIntPoint(-1, 1), FIntPoint(-1, -1)
        };
        for (const FIntPoint& D : Dirs8)
        {
            if (GetKnownTerrainAt(X + D.X, Y + D.Y) == EABFPTerrain::Unknown)
            {
                return true;
            }
        }
        return false;
    };

    static const FIntPoint StepDirs[8] = {
        FIntPoint(0, -1), FIntPoint(1, 0), FIntPoint(0, 1), FIntPoint(-1, 0),
        FIntPoint(1, -1), FIntPoint(1, 1), FIntPoint(-1, 1), FIntPoint(-1, -1)
    };

    TArray<FIntPoint> Queue;
    Queue.Reserve(1024);
    TMap<FIntPoint, FIntPoint> FirstStep;
    FirstStep.Reserve(1024);

    Queue.Add(Start);
    FirstStep.Add(Start, FIntPoint::ZeroValue);

    int32 Head = 0;
    while (Head < Queue.Num() && FirstStep.Num() < 4096)
    {
        const FIntPoint Cur = Queue[Head++];
        const FIntPoint CurFirst = FirstStep[Cur];

        if (Cur != Start)
        {
            const EABFPTerrain CurT = GetKnownTerrainAt(Cur.X, Cur.Y);
            if ((CurT == EABFPTerrain::Door && TouchesUnknown(Cur.X, Cur.Y)) ||
                (CurT != EABFPTerrain::Door && TouchesUnknown(Cur.X, Cur.Y)))
            {
                OutDX = CurFirst.X;
                OutDY = CurFirst.Y;
                return (OutDX != 0 || OutDY != 0);
            }
            /* Don't path THROUGH closed doors before opening them. */
            if (CurT == EABFPTerrain::Door) continue;
        }

        for (const FIntPoint& D : StepDirs)
        {
            const FIntPoint Next(Cur.X + D.X, Cur.Y + D.Y);
            if (FirstStep.Contains(Next)) continue;
            if (!IsWalkableForExplore(Next.X, Next.Y)) continue;

            FirstStep.Add(Next, (Cur == Start) ? D : CurFirst);
            Queue.Add(Next);
        }
    }

    return false;
}

void AABFPFirstPersonPawn::ToggleAutoExplore()
{
    if (IsTypingCharacterName() || ActiveMenu != EABFPMenuMode::None) return;
    if (CurrentSnapshot.bPlayerDead || CurrentSnapshot.Birth.bActive) return;

    if (bAutoExploring)
    {
        StopAutoExplore(TEXT("Auto-explore paused."));
        return;
    }

    if (bIsRunning) StopRunning();
    if (bSmartResting) StopSmartRest();

    if (CurrentSnapshot.DungeonDepth == 0)
    {
        AddStatusMessage(TEXT("Auto-explore is for dungeon levels. Descend the stairs [Num+ / >] first."));
        return;
    }

    for (const FABFPEntity& Ent : CurrentSnapshot.Entities)
    {
        if (Ent.Type == EABFPEntityType::Monster && Ent.HitPoints > 0)
        {
            AddStatusMessage(FString::Printf(TEXT("Cannot auto-explore: %s is in sight!"),
                Ent.Name.IsEmpty() ? TEXT("creature") : *Ent.Name));
            return;
        }
    }

    int32 TestDX = 0, TestDY = 0;
    if (!ComputeNextAutoExploreStep(TestDX, TestDY))
    {
        AddStatusMessage(TEXT("Auto-explore: no reachable unexplored tiles on this level."));
        return;
    }

    bAutoExploring = true;
    AutoExploreStepsTaken = 0;
    AutoExploreLastGrid = FIntPoint(CurrentSnapshot.PlayerX, CurrentSnapshot.PlayerY);
    AutoExploreLastHP = CurrentSnapshot.PlayerHitPoints;
    AddStatusMessage(TEXT("Auto-exploring... (press any movement key or [Esc] to stop)"));
    ExecuteAutoExploreStep();
}

void AABFPFirstPersonPawn::ExecuteAutoExploreStep()
{
    if (!bAutoExploring) return;
    if (bLiveMode && (!bHaveAuthoritativeState || bAwaitingServerTurn)) return;

    int32 DX = 0, DY = 0;
    if (!ComputeNextAutoExploreStep(DX, DY))
    {
        StopAutoExplore(TEXT("Auto-explore complete: level fully mapped."));
        return;
    }

    AutoExploreLastGrid = FIntPoint(CurrentSnapshot.PlayerX, CurrentSnapshot.PlayerY);
    AutoExploreLastHP = CurrentSnapshot.PlayerHitPoints;
    ++AutoExploreStepsTaken;
    TargetControlYaw = YawForGridDelta(DX, DY);

    const EABFPTerrain NextT = GetKnownTerrainAt(CurrentSnapshot.PlayerX + DX, CurrentSnapshot.PlayerY + DY);
    if (bLiveMode)
    {
        const TCHAR* Verb = (NextT == EABFPTerrain::Door) ? TEXT("ALTER") : TEXT("MOVE");
        const FString Cmd = DirectionCommandName(Verb, DX, DY);
        if (Cmd.IsEmpty() || !NetworkClient.SendCommand(Cmd))
        {
            StopAutoExplore();
            return;
        }
        bAwaitingServerTurn = true;
        AwaitingTurnSeconds = 0.0f;
    }
    else
    {
        TryDemoStep(DX, DY);
        EvaluatePostStepAutomation(TArray<FABFPEvent>(), false);
    }
}

void AABFPFirstPersonPawn::StartSmartRest()
{
    if (IsTypingCharacterName() || ActiveMenu != EABFPMenuMode::None) return;
    if (CurrentSnapshot.bPlayerDead || CurrentSnapshot.Birth.bActive) return;

    if (bSmartResting)
    {
        StopSmartRest(TEXT("Resting stopped."));
        return;
    }
    if (bIsRunning) StopRunning();
    if (bAutoExploring) StopAutoExplore();

    if (CurrentSnapshot.DungeonDepth > 0)
    {
        for (const FABFPEntity& Ent : CurrentSnapshot.Entities)
        {
            if (Ent.Type == EABFPEntityType::Monster && Ent.HitPoints > 0)
            {
                AddStatusMessage(FString::Printf(TEXT("Unsafe to rest: %s is nearby!"),
                    Ent.Name.IsEmpty() ? TEXT("creature") : *Ent.Name));
                return;
            }
        }
    }

    if (CurrentSnapshot.PlayerFoodPct > 0 && CurrentSnapshot.PlayerFoodPct < 25)
    {
        AddStatusMessage(TEXT("Too hungry to rest! Press [X] to eat food first."));
        return;
    }

    const uint32 RecoverableDebuffs = ABFPPlayerStatusFlags::Blind | ABFPPlayerStatusFlags::Confused |
        ABFPPlayerStatusFlags::Poisoned | ABFPPlayerStatusFlags::Afraid |
        ABFPPlayerStatusFlags::Paralyzed | ABFPPlayerStatusFlags::Image |
        ABFPPlayerStatusFlags::Stunned | ABFPPlayerStatusFlags::Cut | ABFPPlayerStatusFlags::Slow;
    const bool bNeedsHP = CurrentSnapshot.PlayerHitPoints < CurrentSnapshot.PlayerMaxHitPoints;
    const bool bNeedsMP = CurrentSnapshot.PlayerMaxMana > 0 && CurrentSnapshot.PlayerMana < CurrentSnapshot.PlayerMaxMana;
    const bool bHasDebuff = (CurrentSnapshot.PlayerStatusFlags & RecoverableDebuffs) != 0;

    if (!bNeedsHP && !bNeedsMP && !bHasDebuff)
    {
        AddStatusMessage(TEXT("Already at full HP and MP."));
        return;
    }

    bSmartResting = true;
    SmartRestStepsTaken = 0;
    SmartRestLastHP = CurrentSnapshot.PlayerHitPoints;
    SmartRestLastMP = CurrentSnapshot.PlayerMana;
    AddStatusMessage(TEXT("Resting until fully recovered... (press any key to stop)"));
    ExecuteSmartRestStep();
}

void AABFPFirstPersonPawn::ExecuteSmartRestStep()
{
    if (!bSmartResting) return;
    if (bLiveMode && (!bHaveAuthoritativeState || bAwaitingServerTurn)) return;

    SmartRestLastHP = CurrentSnapshot.PlayerHitPoints;
    SmartRestLastMP = CurrentSnapshot.PlayerMana;
    ++SmartRestStepsTaken;

    if (bLiveMode)
    {
        if (!NetworkClient.SendCommand(TEXT("REST")))
        {
            StopSmartRest();
            return;
        }
        bAwaitingServerTurn = true;
        AwaitingTurnSeconds = 0.0f;
    }
    else
    {
        CurrentSnapshot.PlayerHitPoints = CurrentSnapshot.PlayerMaxHitPoints;
        CurrentSnapshot.PlayerMana = CurrentSnapshot.PlayerMaxMana;
        CurrentSnapshot.Turn += 10;
        StopSmartRest(TEXT("You wake up fully rested."));
    }
}

void AABFPFirstPersonPawn::EvaluatePostStepAutomation(const TArray<FABFPEvent>& StepEvents, bool bLevelChanged)
{
    if (CurrentSnapshot.bPlayerDead || CurrentSnapshot.Birth.bActive ||
        CurrentSnapshot.Shop.bActive || ActiveMenu != EABFPMenuMode::None || bLevelChanged)
    {
        if (bAutoExploring) StopAutoExplore();
        if (bSmartResting) StopSmartRest();
        return;
    }

    auto FindVisibleMonster = [this]() -> const FABFPEntity*
    {
        if (CurrentSnapshot.DungeonDepth <= 0) return nullptr;
        for (const FABFPEntity& Ent : CurrentSnapshot.Entities)
        {
            if (Ent.Type == EABFPEntityType::Monster && Ent.HitPoints > 0)
            {
                return &Ent;
            }
        }
        return nullptr;
    };

    if (bAutoExploring)
    {
        if (CurrentSnapshot.PlayerHitPoints < AutoExploreLastHP)
        {
            StopAutoExplore(TEXT("Auto-explore stopped: you took damage!"));
            return;
        }
        for (const FABFPEvent& Ev : StepEvents)
        {
            if ((Ev.Type == EABFPEventType::Damage && Ev.TargetId == 1) ||
                (Ev.Type == EABFPEventType::Attack && Ev.TargetId == 1))
            {
                StopAutoExplore(TEXT("Auto-explore stopped: under attack!"));
                return;
            }
        }
        if (const FABFPEntity* Mon = FindVisibleMonster())
        {
            StopAutoExplore(FString::Printf(TEXT("Auto-explore stopped: spotted %s!"),
                Mon->Name.IsEmpty() ? TEXT("creature") : *Mon->Name));
            return;
        }
        if (const FABFPEntity* Item = FindEntityAt(CurrentSnapshot.PlayerX, CurrentSnapshot.PlayerY, EABFPEntityType::Object))
        {
            StopAutoExplore(FString::Printf(TEXT("Auto-explore stopped: %s underfoot."),
                Item->Name.IsEmpty() ? TEXT("item") : *Item->Name));
            return;
        }
        if (const FABFPCell* Under = FindCellAt(CurrentSnapshot.PlayerX, CurrentSnapshot.PlayerY))
        {
            if (Under->Terrain == EABFPTerrain::StairsDown || Under->Terrain == EABFPTerrain::StairsUp)
            {
                StopAutoExplore(TEXT("Auto-explore stopped: found stairs."));
                return;
            }
        }
        if (AutoExploreStepsTaken >= 140)
        {
            StopAutoExplore(TEXT("Auto-explore paused."));
            return;
        }
        /* If player didn't move AND wasn't opening a door, stop to avoid infinite stuck loop. */
        if (CurrentSnapshot.PlayerX == AutoExploreLastGrid.X && CurrentSnapshot.PlayerY == AutoExploreLastGrid.Y &&
            AutoExploreStepsTaken > 2)
        {
            int32 NextDX = 0, NextDY = 0;
            if (!ComputeNextAutoExploreStep(NextDX, NextDY) ||
                GetKnownTerrainAt(CurrentSnapshot.PlayerX + NextDX, CurrentSnapshot.PlayerY + NextDY) != EABFPTerrain::Door)
            {
                StopAutoExplore(TEXT("Auto-explore stopped: path blocked."));
                return;
            }
        }
    }

    if (bSmartResting)
    {
        if (CurrentSnapshot.PlayerHitPoints < SmartRestLastHP)
        {
            StopSmartRest(TEXT("Rest interrupted: you took damage!"));
            return;
        }
        for (const FABFPEvent& Ev : StepEvents)
        {
            if ((Ev.Type == EABFPEventType::Damage && Ev.TargetId == 1) ||
                (Ev.Type == EABFPEventType::Attack && Ev.TargetId == 1))
            {
                StopSmartRest(TEXT("Rest interrupted: under attack!"));
                return;
            }
        }
        if (const FABFPEntity* Mon = FindVisibleMonster())
        {
            StopSmartRest(FString::Printf(TEXT("Rest interrupted: %s appeared!"),
                Mon->Name.IsEmpty() ? TEXT("creature") : *Mon->Name));
            return;
        }
        if (CurrentSnapshot.PlayerFoodPct > 0 && CurrentSnapshot.PlayerFoodPct < 25)
        {
            StopSmartRest(TEXT("Rest stopped: growing hungry! Press [X] to eat."));
            return;
        }
        const uint32 RecoverableDebuffs = ABFPPlayerStatusFlags::Blind | ABFPPlayerStatusFlags::Confused |
            ABFPPlayerStatusFlags::Poisoned | ABFPPlayerStatusFlags::Afraid |
            ABFPPlayerStatusFlags::Paralyzed | ABFPPlayerStatusFlags::Image |
            ABFPPlayerStatusFlags::Stunned | ABFPPlayerStatusFlags::Cut | ABFPPlayerStatusFlags::Slow;
        const bool bFullHP = CurrentSnapshot.PlayerHitPoints >= CurrentSnapshot.PlayerMaxHitPoints;
        const bool bFullMP = CurrentSnapshot.PlayerMaxMana <= 0 || CurrentSnapshot.PlayerMana >= CurrentSnapshot.PlayerMaxMana;
        const bool bNoDebuffs = (CurrentSnapshot.PlayerStatusFlags & RecoverableDebuffs) == 0;
        if (bFullHP && bFullMP && bNoDebuffs)
        {
            StopSmartRest(TEXT("Rest complete: fully recovered."));
            return;
        }
        if (SmartRestStepsTaken >= 200)
        {
            StopSmartRest(TEXT("Rest paused."));
            return;
        }
    }
}

void AABFPFirstPersonPawn::WaitTurn()
{
    if (ActiveMenu != EABFPMenuMode::None) return;
    if (bIsRunning)
    {
        StopRunning();
        return;
    }
    if (bAutoExploring)
    {
        StopAutoExplore(TEXT("Auto-explore stopped."));
        return;
    }
    if (bSmartResting)
    {
        StopSmartRest(TEXT("Resting stopped."));
        return;
    }

    if (bLiveMode)
    {
        SendSimpleCommand(TEXT("WAIT"));
        return;
    }

    ++CurrentSnapshot.Turn;
}

void AABFPFirstPersonPawn::GoUp()
{
    if (ActiveMenu != EABFPMenuMode::None) return;
    if (bIsRunning) StopRunning();
    if (bAutoExploring) StopAutoExplore();
    if (bSmartResting) StopSmartRest();
    bRunModeEnabled = false;

    if (bLiveMode)
    {
        SendSimpleCommand(TEXT("GO_UP"));
        return;
    }

    if (CurrentSnapshot.DungeonDepth > 0)
    {
        --CurrentSnapshot.DungeonDepth;
        ++CurrentSnapshot.Turn;
        UpdateExploredLevelMap(true);
        if (Dungeon) Dungeon->ApplySnapshot(CurrentSnapshot);
    }
}

void AABFPFirstPersonPawn::GoDown()
{
    if (ActiveMenu != EABFPMenuMode::None) return;
    if (bIsRunning) StopRunning();
    if (bAutoExploring) StopAutoExplore();
    if (bSmartResting) StopSmartRest();
    bRunModeEnabled = false;

    if (bLiveMode)
    {
        SendSimpleCommand(TEXT("GO_DOWN"));
        return;
    }

    ++CurrentSnapshot.DungeonDepth;
    ++CurrentSnapshot.Turn;
    UpdateExploredLevelMap(true);
    if (Dungeon) Dungeon->ApplySnapshot(CurrentSnapshot);
}

void AABFPFirstPersonPawn::AutoPickup()
{
    if (ActiveMenu == EABFPMenuMode::CharacterCreation)
    {
        if (IsTypingCharacterName()) return;
        const bool bNextNoSelling = !CurrentSnapshot.Birth.bNoSelling;
        if (bLiveMode)
        {
            SendSimpleCommand(FString::Printf(TEXT("BIRTH_NO_SELLING %d"), bNextNoSelling ? 1 : 0));
        }
        else
        {
            CurrentSnapshot.Birth.bNoSelling = bNextNoSelling;
            CurrentSnapshot.Shop.bNoSelling = bNextNoSelling;
        }
        return;
    }
    if (ActiveMenu != EABFPMenuMode::None) return;
    if (bIsRunning) StopRunning();
    if (bAutoExploring) StopAutoExplore();
    if (bSmartResting) StopSmartRest();

    if (bLiveMode)
    {
        SendSimpleCommand(TEXT("AUTOPICKUP"));
        return;
    }

    const int32 Index = CurrentSnapshot.Entities.IndexOfByPredicate(
        [this](const FABFPEntity& Entity)
        {
            return Entity.Type == EABFPEntityType::Object &&
                Entity.X == CurrentSnapshot.PlayerX &&
                Entity.Y == CurrentSnapshot.PlayerY;
        });
    if (Index != INDEX_NONE)
    {
        AddStatusMessage(FString::Printf(TEXT("You pick up %s."), *CurrentSnapshot.Entities[Index].Name));
        CurrentSnapshot.Entities.RemoveAt(Index);
        if (Dungeon) Dungeon->ApplySnapshot(CurrentSnapshot);
    }
}

const FABFPCell* AABFPFirstPersonPawn::FindCellAt(int32 X, int32 Y) const
{
    return CurrentSnapshot.Cells.FindByPredicate(
        [X, Y](const FABFPCell& Cell) { return Cell.X == X && Cell.Y == Y; });
}

const FABFPEntity* AABFPFirstPersonPawn::FindEntityAt(int32 X, int32 Y, EABFPEntityType Type) const
{
    return CurrentSnapshot.Entities.FindByPredicate(
        [X, Y, Type](const FABFPEntity& Entity)
        {
            return Entity.Type == Type && Entity.X == X && Entity.Y == Y;
        });
}

float AABFPFirstPersonPawn::YawForGridDelta(int32 DX, int32 DY)
{
    return FRotator::NormalizeAxis(
        FMath::RadiansToDegrees(FMath::Atan2(static_cast<float>(DY), static_cast<float>(DX))));
}

bool AABFPFirstPersonPawn::IsSolidWallForRun(EABFPTerrain Terrain)
{
    return Terrain == EABFPTerrain::Wall ||
        Terrain == EABFPTerrain::Vein ||
        Terrain == EABFPTerrain::Rubble ||
        Terrain == EABFPTerrain::Unknown;
}

bool AABFPFirstPersonPawn::IsBreakFeatureForRun(EABFPTerrain Terrain)
{
    return Terrain == EABFPTerrain::Door ||
        Terrain == EABFPTerrain::DoorOpen ||
        Terrain == EABFPTerrain::DoorBroken ||
        Terrain == EABFPTerrain::Shop ||
        Terrain == EABFPTerrain::StairsUp ||
        Terrain == EABFPTerrain::StairsDown;
}

void AABFPFirstPersonPawn::GetFlankDeltas(const FIntPoint& Dir, FIntPoint& OutLeft, FIntPoint& OutRight)
{
    static const FIntPoint Compass8[8] = {
        FIntPoint(0, -1),  /* N  */
        FIntPoint(1, -1),  /* NE */
        FIntPoint(1, 0),   /* E  */
        FIntPoint(1, 1),   /* SE */
        FIntPoint(0, 1),   /* S  */
        FIntPoint(-1, 1),  /* SW */
        FIntPoint(-1, 0),  /* W  */
        FIntPoint(-1, -1)  /* NW */
    };
    int32 Idx = 0;
    for (int32 i = 0; i < 8; ++i)
    {
        if (Compass8[i] == Dir)
        {
            Idx = i;
            break;
        }
    }
    if ((Idx % 2) == 0)
    {
        OutLeft = Compass8[(Idx + 6) % 8];
        OutRight = Compass8[(Idx + 2) % 8];
    }
    else
    {
        OutLeft = Compass8[(Idx + 7) % 8];
        OutRight = Compass8[(Idx + 1) % 8];
    }
}

EABFPTerrain AABFPFirstPersonPawn::GetKnownTerrainAt(int32 X, int32 Y) const
{
    if (const FABFPCell* Cell = FindCellAt(X, Y))
    {
        if (Cell->Terrain != EABFPTerrain::Unknown)
        {
            return Cell->Terrain;
        }
    }
    if (const EABFPTerrain* Remembered = ExploredLevelMap.Find(FIntPoint(X, Y)))
    {
        return *Remembered;
    }
    return EABFPTerrain::Unknown;
}

bool AABFPFirstPersonPawn::IsKnownWalkableForRun(int32 X, int32 Y) const
{
    if (GetKnownTerrainAt(X, Y) != EABFPTerrain::Floor) return false;
    if (FindEntityAt(X, Y, EABFPEntityType::Monster) != nullptr) return false;
    if (const FABFPCell* Cell = FindCellAt(X, Y))
    {
        if (Cell->bOccupiedByMonster) return false;
    }
    return true;
}

bool AABFPFirstPersonPawn::FindTunnelTurnDirection(int32& OutDX, int32& OutDY, FString& OutStopReason) const
{
    if (!bRunLeftWall || !bRunRightWall)
    {
        OutStopReason = TEXT("Run stopped at wall.");
        return false;
    }

    FIntPoint CandA, CandB;
    if (RunDirection.X == 0 || RunDirection.Y == 0)
    {
        GetFlankDeltas(RunDirection, CandA, CandB);
    }
    else
    {
        CandA = FIntPoint(RunDirection.X, 0);
        CandB = FIntPoint(0, RunDirection.Y);
    }

    const FIntPoint Candidates[2] = { CandA, CandB };
    TArray<FIntPoint> Walkable;
    for (const FIntPoint& Cand : Candidates)
    {
        const int32 CX = CurrentSnapshot.PlayerX + Cand.X;
        const int32 CY = CurrentSnapshot.PlayerY + Cand.Y;
        const EABFPTerrain T = GetKnownTerrainAt(CX, CY);
        if (T == EABFPTerrain::Unknown)
        {
            OutStopReason = TEXT("Run stopped at unexplored turn.");
            return false;
        }
        if (IsBreakFeatureForRun(T) || T == EABFPTerrain::Trap)
        {
            OutStopReason = TEXT("Run stopped at doorway.");
            return false;
        }
        if (T == EABFPTerrain::Floor)
        {
            if (FindEntityAt(CX, CY, EABFPEntityType::Monster) != nullptr)
            {
                OutStopReason = TEXT("Run stopped: creature around corner!");
                return false;
            }
            if (const FABFPCell* Cell = FindCellAt(CX, CY))
            {
                if (Cell->bOccupiedByMonster)
                {
                    OutStopReason = TEXT("Run stopped: creature around corner!");
                    return false;
                }
            }
            Walkable.Add(Cand);
        }
    }

    if (Walkable.Num() == 1)
    {
        OutDX = Walkable[0].X;
        OutDY = Walkable[0].Y;
        return true;
    }
    if (Walkable.Num() >= 2)
    {
        OutStopReason = TEXT("Run stopped at tunnel junction.");
        return false;
    }
    OutStopReason = TEXT("Run stopped at dead end.");
    return false;
}

void AABFPFirstPersonPawn::CaptureRunBaseline()
{
    RunLastPlayerGrid = FIntPoint(CurrentSnapshot.PlayerX, CurrentSnapshot.PlayerY);
    RunLastPlayerHP = CurrentSnapshot.PlayerHitPoints;
    RunVisibleMonsters.Reset();
    for (const FABFPEntity& Entity : CurrentSnapshot.Entities)
    {
        if (Entity.Type == EABFPEntityType::Monster && Entity.HitPoints > 0)
        {
            RunVisibleMonsters.Add(Entity.Id, FIntPoint(Entity.X, Entity.Y));
        }
    }
}

void AABFPFirstPersonPawn::StopRunning(const FString& Reason)
{
    const bool bWasActive = bIsRunning || bRunModeEnabled;
    bIsRunning = false;
    bRunModeEnabled = false;
    RunDirection = FIntPoint::ZeroValue;
    RunStepsTaken = 0;
    bRunLeftWall = false;
    bRunRightWall = false;
    bRunRunningBackward = false;
    RunVisibleMonsters.Reset();
    if (!bInterpolatingMove)
    {
        StepBobElapsed = 0.0f;
    }
    if (bWasActive && !Reason.IsEmpty())
    {
        AddStatusMessage(Reason);
    }
}

bool AABFPFirstPersonPawn::CheckPreStepRunObstacle(int32 NextX, int32 NextY, FString& OutReason) const
{
    if (const FABFPEntity* Mon = FindEntityAt(NextX, NextY, EABFPEntityType::Monster))
    {
        OutReason = FString::Printf(TEXT("Run stopped: %s in path."),
            Mon->Name.IsEmpty() ? TEXT("creature") : *Mon->Name);
        return false;
    }

    const FABFPCell* NextCell = FindCellAt(NextX, NextY);
    if (NextCell && NextCell->bOccupiedByMonster)
    {
        OutReason = TEXT("Run stopped: creature in path.");
        return false;
    }

    const EABFPTerrain NextTerrain = GetKnownTerrainAt(NextX, NextY);
    switch (NextTerrain)
    {
    case EABFPTerrain::Wall:
    case EABFPTerrain::Vein:
    case EABFPTerrain::Rubble:
        OutReason = TEXT("Run stopped at wall.");
        return false;
    case EABFPTerrain::Unknown:
        OutReason = TEXT("Run stopped at unexplored terrain.");
        return false;
    case EABFPTerrain::Door:
        OutReason = TEXT("Run stopped at closed door.");
        return false;
    case EABFPTerrain::DoorOpen:
    case EABFPTerrain::DoorBroken:
        OutReason = TEXT("Run stopped at doorway.");
        return false;
    case EABFPTerrain::Trap:
        OutReason = TEXT("Run stopped before trap!");
        return false;
    case EABFPTerrain::Lava:
        OutReason = TEXT("Run stopped before molten lava!");
        return false;
    case EABFPTerrain::Shop:
        OutReason = TEXT("Run stopped at shop entrance.");
        return false;
    default:
        return true;
    }
}

void AABFPFirstPersonPawn::EvaluatePostStepRunStop(const TArray<FABFPEvent>& StepEvents, bool bLevelChanged)
{
    if (!bIsRunning) return;

    if (CurrentSnapshot.bPlayerDead || CurrentSnapshot.Birth.bActive ||
        CurrentSnapshot.Shop.bActive || ActiveMenu != EABFPMenuMode::None || bLevelChanged)
    {
        StopRunning();
        return;
    }

    if (CurrentSnapshot.PlayerHitPoints < RunLastPlayerHP)
    {
        StopRunning(TEXT("Run stopped: you took damage!"));
        return;
    }

    for (const FABFPEvent& Ev : StepEvents)
    {
        if ((Ev.Type == EABFPEventType::Damage && Ev.TargetId == 1) ||
            (Ev.Type == EABFPEventType::Attack && Ev.TargetId == 1))
        {
            StopRunning(TEXT("Run stopped: under attack!"));
            return;
        }
    }

    if (CurrentSnapshot.PlayerX == RunLastPlayerGrid.X &&
        CurrentSnapshot.PlayerY == RunLastPlayerGrid.Y)
    {
        StopRunning(TEXT("Run stopped: path blocked."));
        return;
    }

    for (const FABFPEntity& Entity : CurrentSnapshot.Entities)
    {
        if (Entity.Type != EABFPEntityType::Monster || Entity.HitPoints <= 0) continue;
        const FString MonName = Entity.Name.IsEmpty() ? TEXT("a creature") : Entity.Name;
        if (CurrentSnapshot.DungeonDepth > 0)
        {
            StopRunning(FString::Printf(TEXT("Run stopped: spotted %s!"), *MonName));
            return;
        }
        const FIntPoint CurPos(Entity.X, Entity.Y);
        const FIntPoint* PrevPos = RunVisibleMonsters.Find(Entity.Id);
        const int32 Dist = FMath::Max(
            FMath::Abs(Entity.X - CurrentSnapshot.PlayerX),
            FMath::Abs(Entity.Y - CurrentSnapshot.PlayerY));
        if (!PrevPos || *PrevPos != CurPos || Dist <= 2)
        {
            StopRunning(FString::Printf(TEXT("Run stopped: %s nearby!"), *MonName));
            return;
        }
    }

    for (const FABFPEvent& Ev : StepEvents)
    {
        if (Ev.Type == EABFPEventType::EntityMoved && Ev.SubjectId != 1)
        {
            StopRunning(TEXT("Run stopped: a creature moved!"));
            return;
        }
    }

    const FABFPEntity* UnderfootItem = FindEntityAt(
        CurrentSnapshot.PlayerX, CurrentSnapshot.PlayerY, EABFPEntityType::Object);
    const FABFPCell* UnderfootCell = FindCellAt(CurrentSnapshot.PlayerX, CurrentSnapshot.PlayerY);
    if (UnderfootItem || (UnderfootCell && UnderfootCell->bOccupiedByObject))
    {
        const FString ItemName = (UnderfootItem && !UnderfootItem->Name.IsEmpty())
            ? UnderfootItem->Name : TEXT("an item");
        StopRunning(FString::Printf(TEXT("Run stopped: %s on floor."), *ItemName));
        return;
    }

    if (UnderfootCell)
    {
        if (UnderfootCell->Terrain == EABFPTerrain::StairsUp ||
            UnderfootCell->Terrain == EABFPTerrain::StairsDown)
        {
            StopRunning(TEXT("Run stopped at stairs."));
            return;
        }
        if (UnderfootCell->Terrain == EABFPTerrain::DoorOpen ||
            UnderfootCell->Terrain == EABFPTerrain::DoorBroken)
        {
            StopRunning(TEXT("Run stopped at doorway."));
            return;
        }
    }

    if (RunStepsTaken >= 100)
    {
        StopRunning(TEXT("Run stopped."));
        return;
    }

    const int32 PX = CurrentSnapshot.PlayerX;
    const int32 PY = CurrentSnapshot.PlayerY;
    FIntPoint LeftDelta, RightDelta;
    GetFlankDeltas(RunDirection, LeftDelta, RightDelta);

    const EABFPTerrain LeftT = GetKnownTerrainAt(PX + LeftDelta.X, PY + LeftDelta.Y);
    const EABFPTerrain RightT = GetKnownTerrainAt(PX + RightDelta.X, PY + RightDelta.Y);
    const EABFPTerrain AheadT = GetKnownTerrainAt(PX + RunDirection.X, PY + RunDirection.Y);

    if (IsBreakFeatureForRun(LeftT) || IsBreakFeatureForRun(RightT))
    {
        StopRunning(TEXT("Run stopped at doorway / wall break."));
        return;
    }

    if (AheadT == EABFPTerrain::Wall || AheadT == EABFPTerrain::Vein || AheadT == EABFPTerrain::Rubble)
    {
        int32 NewDX = 0, NewDY = 0;
        FString TurnStopReason;
        if (FindTunnelTurnDirection(NewDX, NewDY, TurnStopReason))
        {
            RunDirection = FIntPoint(NewDX, NewDY);
            const FIntPoint CamDir = bRunRunningBackward
                ? FIntPoint(-NewDX, -NewDY)
                : FIntPoint(NewDX, NewDY);
            TargetControlYaw = YawForGridDelta(CamDir.X, CamDir.Y);
            bRunLeftWall = true;
            bRunRightWall = true;
            CaptureRunBaseline();
            return;
        }
        StopRunning(TurnStopReason);
        return;
    }

    FString NextReason;
    if (!CheckPreStepRunObstacle(PX + RunDirection.X, PY + RunDirection.Y, NextReason))
    {
        StopRunning(NextReason);
        return;
    }

    const bool bLeftNowWall = IsSolidWallForRun(LeftT);
    const bool bRightNowWall = IsSolidWallForRun(RightT);
    if ((bRunLeftWall && !bLeftNowWall) || (bRunRightWall && !bRightNowWall))
    {
        StopRunning(TEXT("Run stopped at entryway / wall break."));
        return;
    }
    if (!bRunLeftWall && !bRunRightWall && bLeftNowWall && bRightNowWall)
    {
        StopRunning(TEXT("Run stopped at entryway."));
        return;
    }

    bRunLeftWall = bLeftNowWall;
    bRunRightWall = bRightNowWall;
    CaptureRunBaseline();
}

void AABFPFirstPersonPawn::StartRun(int32 DX, int32 DY)
{
    const int32 PX = CurrentSnapshot.PlayerX;
    const int32 PY = CurrentSnapshot.PlayerY;
    const FIntPoint Facing = GetFacingGridDelta();
    const bool bBackward = (Facing.X * DX + Facing.Y * DY) < 0;

    /* In the dungeon, never start a run past a visible creature; melee bump if directly ahead. */
    if (CurrentSnapshot.DungeonDepth > 0)
    {
        if (FindEntityAt(PX + DX, PY + DY, EABFPEntityType::Monster) != nullptr)
        {
            bRunModeEnabled = false;
            if (bLiveMode) SendSimpleCommand(DirectionCommandName(TEXT("MOVE"), DX, DY));
            else TryDemoStep(DX, DY);
            return;
        }
        for (const FABFPEntity& Entity : CurrentSnapshot.Entities)
        {
            if (Entity.Type == EABFPEntityType::Monster && Entity.HitPoints > 0)
            {
                const FString MonName = Entity.Name.IsEmpty() ? TEXT("a creature") : Entity.Name;
                StopRunning(FString::Printf(TEXT("Run stopped: %s in sight!"), *MonName));
                return;
            }
        }
    }

    /* If facing directly into a known tunnel L-bend wall, turn down the known tunnel automatically. */
    const EABFPTerrain InitialAheadT = GetKnownTerrainAt(PX + DX, PY + DY);
    bool bStartedOnCornerBend = false;
    if ((InitialAheadT == EABFPTerrain::Wall || InitialAheadT == EABFPTerrain::Vein ||
         InitialAheadT == EABFPTerrain::Rubble) && (DX == 0 || DY == 0))
    {
        FIntPoint LeftDelta, RightDelta;
        GetFlankDeltas(FIntPoint(DX, DY), LeftDelta, RightDelta);
        const EABFPTerrain LeftT = GetKnownTerrainAt(PX + LeftDelta.X, PY + LeftDelta.Y);
        const EABFPTerrain RightT = GetKnownTerrainAt(PX + RightDelta.X, PY + RightDelta.Y);
        const EABFPTerrain BackT = GetKnownTerrainAt(PX - DX, PY - DY);
        if (BackT == EABFPTerrain::Floor)
        {
            const bool bLeftOpen = (LeftT == EABFPTerrain::Floor);
            const bool bRightOpen = (RightT == EABFPTerrain::Floor);
            const bool bLeftSolid = (LeftT == EABFPTerrain::Wall || LeftT == EABFPTerrain::Vein || LeftT == EABFPTerrain::Rubble);
            const bool bRightSolid = (RightT == EABFPTerrain::Wall || RightT == EABFPTerrain::Vein || RightT == EABFPTerrain::Rubble);
            if (bLeftOpen && bRightSolid)
            {
                DX = LeftDelta.X;
                DY = LeftDelta.Y;
                bStartedOnCornerBend = true;
            }
            else if (bRightOpen && bLeftSolid)
            {
                DX = RightDelta.X;
                DY = RightDelta.Y;
                bStartedOnCornerBend = true;
            }
        }
    }

    const int32 NextX = PX + DX;
    const int32 NextY = PY + DY;
    FString BlockedReason;
    if (!CheckPreStepRunObstacle(NextX, NextY, BlockedReason))
    {
        const EABFPTerrain NextTerrain = GetKnownTerrainAt(NextX, NextY);
        bRunModeEnabled = false;
        if (NextTerrain == EABFPTerrain::Trap)
        {
            AddStatusMessage(TEXT("Trap directly ahead! Press [F] to disarm or step carefully."));
            return;
        }

        /* Standing right next to a door, monster, shop, or dead-end wall: fall back to a
         * single step and disengage Run mode so combat/doors/shops remain effortless. */
        if (bLiveMode)
        {
            SendSimpleCommand(DirectionCommandName(TEXT("MOVE"), DX, DY));
        }
        else
        {
            TryDemoStep(DX, DY);
        }
        return;
    }

    if (bStartedOnCornerBend)
    {
        const FIntPoint CamDir = bBackward ? FIntPoint(-DX, -DY) : FIntPoint(DX, DY);
        TargetControlYaw = YawForGridDelta(CamDir.X, CamDir.Y);
    }

    bIsRunning = true;
    RunDirection = FIntPoint(DX, DY);
    RunStepsTaken = 0;
    bRunRunningBackward = bBackward;

    if (bStartedOnCornerBend)
    {
        bRunLeftWall = true;
        bRunRightWall = true;
    }
    else
    {
        FIntPoint LeftDelta, RightDelta;
        GetFlankDeltas(RunDirection, LeftDelta, RightDelta);
        bRunLeftWall = IsSolidWallForRun(GetKnownTerrainAt(PX + LeftDelta.X, PY + LeftDelta.Y));
        bRunRightWall = IsSolidWallForRun(GetKnownTerrainAt(PX + RightDelta.X, PY + RightDelta.Y));
    }

    CaptureRunBaseline();
    ExecuteRunStep();
}

void AABFPFirstPersonPawn::ExecuteRunStep()
{
    if (!bIsRunning) return;
    if (bLiveMode && (!bHaveAuthoritativeState || bAwaitingServerTurn)) return;

    const int32 NextX = CurrentSnapshot.PlayerX + RunDirection.X;
    const int32 NextY = CurrentSnapshot.PlayerY + RunDirection.Y;
    FString Reason;
    if (!CheckPreStepRunObstacle(NextX, NextY, Reason))
    {
        StopRunning(Reason);
        return;
    }

    CaptureRunBaseline();
    ++RunStepsTaken;

    if (bLiveMode)
    {
        const FString Cmd = DirectionCommandName(TEXT("MOVE"), RunDirection.X, RunDirection.Y);
        if (Cmd.IsEmpty() || !NetworkClient.SendCommand(Cmd))
        {
            StopRunning();
            return;
        }
        bAwaitingServerTurn = true;
        AwaitingTurnSeconds = 0.0f;
    }
    else
    {
        TryDemoStep(RunDirection.X, RunDirection.Y);
        EvaluatePostStepRunStop(TArray<FABFPEvent>(), false);
    }
}

void AABFPFirstPersonPawn::MoveRelative(FVector2D LocalDirection)
{
    if (ActiveMenu != EABFPMenuMode::None) return;
    if (CurrentSnapshot.bPlayerDead) return;

    if (bIsRunning)
    {
        StopRunning();
        return;
    }
    if (bAutoExploring)
    {
        StopAutoExplore(TEXT("Auto-explore stopped."));
        return;
    }
    if (bSmartResting)
    {
        StopSmartRest(TEXT("Resting stopped."));
        return;
    }

    if (bInterpolatingMove) return;

    const FVector WorldDirection = FRotationMatrix(FRotator(0.0f, TargetControlYaw, 0.0f))
        .TransformVector(FVector(LocalDirection.X, LocalDirection.Y, 0.0f));

    const int32 DX = FMath::Abs(WorldDirection.X) > 0.35f ?
        static_cast<int32>(FMath::Sign(WorldDirection.X)) : 0;
    const int32 DY = FMath::Abs(WorldDirection.Y) > 0.35f ?
        static_cast<int32>(FMath::Sign(WorldDirection.Y)) : 0;

    if (DX == 0 && DY == 0) return;

    bool bShiftRun = false;
    if (APlayerController* PC = Cast<APlayerController>(GetController()))
    {
        bShiftRun = PC->IsInputKeyDown(EKeys::LeftShift) || PC->IsInputKeyDown(EKeys::RightShift);
    }

    if (bRunModeEnabled || bShiftRun)
    {
        StartRun(DX, DY);
        return;
    }

    if (bLiveMode)
    {
        /* Auto-open closed doors when stepping directly into them (no monster blocking). */
        const int32 NextX = CurrentSnapshot.PlayerX + DX;
        const int32 NextY = CurrentSnapshot.PlayerY + DY;
        const FABFPCell* NextCell = FindCellAt(NextX, NextY);
        const bool bClosedDoorAhead = NextCell && NextCell->Terrain == EABFPTerrain::Door &&
            FindEntityAt(NextX, NextY, EABFPEntityType::Monster) == nullptr;
        const TCHAR* Verb = bClosedDoorAhead ? TEXT("ALTER") : TEXT("MOVE");
        SendSimpleCommand(DirectionCommandName(Verb, DX, DY));
        return;
    }

    TryDemoStep(DX, DY);
}

void AABFPFirstPersonPawn::BuildDemoSnapshot()
{
    CurrentSnapshot = FABFPSnapshot();
    CurrentSnapshot.Turn = 1;
    CurrentSnapshot.DungeonDepth = 1;
    CurrentSnapshot.PlayerX = 7;
    CurrentSnapshot.PlayerY = 7;
    CurrentSnapshot.PlayerHitPoints = 34;
    CurrentSnapshot.PlayerMaxHitPoints = 42;
    CurrentSnapshot.PlayerMana = 14;
    CurrentSnapshot.PlayerMaxMana = 14;
    CurrentSnapshot.PlayerLevel = 1;
    CurrentSnapshot.PlayerGold = 185;
    CurrentSnapshot.PlayerExp = 45;
    CurrentSnapshot.PlayerMaxExp = 100;
    CurrentSnapshot.PlayerArmorClass = 14;
    CurrentSnapshot.PlayerSpeed = 0;
    CurrentSnapshot.PlayerFoodPct = 92;
    CurrentSnapshot.PlayerNewSpells = 1;
    CurrentSnapshot.bCanChooseSpells = true;
    CurrentSnapshot.bHasLauncher = true;
    CurrentSnapshot.PlayerName = TEXT("Hero");
    CurrentSnapshot.PlayerRaceName = TEXT("High-Elf");
    CurrentSnapshot.PlayerClassName = TEXT("Ranger");

    for (int32 Y = 0; Y < 15; ++Y)
    {
        for (int32 X = 0; X < 15; ++X)
        {
            FABFPCell Cell;
            Cell.X = X;
            Cell.Y = Y;
            Cell.Terrain = (X == 0 || Y == 0 || X == 14 || Y == 14) ?
                EABFPTerrain::Wall : EABFPTerrain::Floor;
            Cell.bVisible = true;
            Cell.bLit = (X >= 2 && X <= 9 && Y >= 2 && Y <= 10);

            if ((X == 0 && (Y == 5 || Y == 6)) || (Y == 0 && (X == 6 || X == 8)))
                Cell.Terrain = EABFPTerrain::Vein;

            if (X == 10 && Y > 1 && Y < 13)
                Cell.Terrain = EABFPTerrain::Wall;
            if (X == 10 && Y == 7)
                Cell.Terrain = EABFPTerrain::Door;
            if (X == 10 && Y == 4)
                Cell.Terrain = EABFPTerrain::DoorOpen;
            if (X == 4 && Y == 4)
                Cell.Terrain = EABFPTerrain::StairsDown;
            if (X == 3 && Y == 9)
                Cell.Terrain = EABFPTerrain::Rubble;
            if (X == 6 && Y == 5)
                Cell.Terrain = EABFPTerrain::Trap;

            CurrentSnapshot.Cells.Add(Cell);
        }
    }

    auto AddDemoItem = [this](int32 Idx, const TCHAR* Label, bool bEquip, int32 Flags,
        int32 Qty, int32 CatId, int32 SellPrice, const TCHAR* Slot, const TCHAR* Name)
    {
        FABFPInventoryItem Item;
        Item.Index = Idx;
        Item.Label = Label;
        Item.bEquipped = bEquip;
        Item.Flags = Flags;
        Item.Quantity = Qty;
        Item.CategoryId = CatId;
        Item.SellPrice = SellPrice;
        Item.SlotName = Slot;
        Item.Name = Name;
        CurrentSnapshot.Inventory.Add(MoveTemp(Item));
    };

    AddDemoItem(0, TEXT("a"), true, ABFPItemFlags::Wearable, 1, 9, 0, TEXT("wielding"), TEXT("a Long Sword (2d5) (+0,+0)"));
    AddDemoItem(1, TEXT("b"), true, ABFPItemFlags::Wearable, 1, 5, 0, TEXT("shooting"), TEXT("a Short Bow (x2) (+0,+0)"));
    AddDemoItem(2, TEXT("c"), true, ABFPItemFlags::Wearable, 1, 16, 0, TEXT("wearing"), TEXT("Soft Leather Armour [8,+0]"));
    AddDemoItem(3, TEXT("d"), true, ABFPItemFlags::Wearable, 1, 19, 0, TEXT("light"), TEXT("a Brass Lantern (with 6200 turns)"));
    AddDemoItem(10, TEXT("a"), false, ABFPItemFlags::Usable | ABFPItemFlags::Potion | ABFPItemFlags::Sellable, 2, 26, 15, TEXT(""), TEXT("2 Potions of Cure Light Wounds"));
    AddDemoItem(11, TEXT("b"), false, ABFPItemFlags::Usable | ABFPItemFlags::Scroll | ABFPItemFlags::Sellable, 3, 25, 20, TEXT(""), TEXT("3 Scrolls of Phase Door"));
    AddDemoItem(12, TEXT("c"), false, ABFPItemFlags::Usable | ABFPItemFlags::Food | ABFPItemFlags::Sellable, 4, 28, 3, TEXT(""), TEXT("4 Rations of Food"));
    AddDemoItem(13, TEXT("d"), false, ABFPItemFlags::Fuel | ABFPItemFlags::Throwable | ABFPItemFlags::Sellable, 1, 27, 10, TEXT(""), TEXT("a Flask of Oil"));
    AddDemoItem(14, TEXT("f0"), false, ABFPItemFlags::Ammo | ABFPItemFlags::Quiver | ABFPItemFlags::Throwable, 25, 3, 1, TEXT("quiver"), TEXT("25 Arrows (1d4) (+0,+0)"));

    auto AddDemoSpell = [this](int32 Idx, int32 Lv, int32 Mana, int32 Fail, int32 Flags, const TCHAR* Name, const TCHAR* Info)
    {
        FABFPSpellEntry Sp;
        Sp.Index = Idx; Sp.BookIndex = 10; Sp.Level = Lv; Sp.Mana = Mana; Sp.FailPct = Fail;
        Sp.Flags = Flags; Sp.Name = Name; Sp.Info = Info;
        CurrentSnapshot.Spells.Add(MoveTemp(Sp));
    };
    AddDemoSpell(0, 1, 1, 12, ABFPSpellFlags::Learned | ABFPSpellFlags::CanCast | ABFPSpellFlags::NeedsAim, TEXT("Magic Missile"), TEXT("dam 3d4"));
    AddDemoSpell(1, 1, 2, 18, ABFPSpellFlags::Learned | ABFPSpellFlags::CanCast, TEXT("Phase Door"), TEXT("range 10"));
    AddDemoSpell(2, 1, 2, 20, ABFPSpellFlags::CanStudy, TEXT("Cure Light Wounds"), TEXT("heal 15%"));

    FABFPEntity Goblin;
    Goblin.Id = 0x1000000000000001ull;
    Goblin.X = 7;
    Goblin.Y = 3;
    Goblin.Type = EABFPEntityType::Monster;
    Goblin.KindId = 1;
    Goblin.Name = TEXT("goblin");
    Goblin.HitPoints = 8;
    Goblin.MaxHitPoints = 12;
    CurrentSnapshot.Entities.Add(Goblin);

    FABFPEntity Skeleton;
    Skeleton.Id = 0x1000000000000002ull;
    Skeleton.X = 12;
    Skeleton.Y = 4;
    Skeleton.Type = EABFPEntityType::Monster;
    Skeleton.KindId = 2;
    Skeleton.Name = TEXT("skeleton");
    Skeleton.HitPoints = 16;
    Skeleton.MaxHitPoints = 16;
    CurrentSnapshot.Entities.Add(Skeleton);

    FABFPEntity Wraith;
    Wraith.Id = 0x1000000000000003ull;
    Wraith.X = 8;
    Wraith.Y = 10;
    Wraith.Type = EABFPEntityType::Monster;
    Wraith.KindId = 3;
    Wraith.Name = TEXT("wraith");
    Wraith.HitPoints = 22;
    Wraith.MaxHitPoints = 22;
    CurrentSnapshot.Entities.Add(Wraith);

    FABFPEntity Potion;
    Potion.Id = 0x2000000000000001ull;
    Potion.X = 8;
    Potion.Y = 6;
    Potion.Type = EABFPEntityType::Object;
    Potion.KindId = 1;
    Potion.CategoryId = 26;
    Potion.Name = TEXT("Potion of Healing");
    Potion.Quantity = 1;
    CurrentSnapshot.Entities.Add(Potion);

    FABFPEntity Sword;
    Sword.Id = 0x2000000000000002ull;
    Sword.X = 5;
    Sword.Y = 7;
    Sword.Type = EABFPEntityType::Object;
    Sword.KindId = 2;
    Sword.CategoryId = 9;
    Sword.Name = TEXT("Short Sword");
    Sword.Quantity = 1;
    CurrentSnapshot.Entities.Add(Sword);

    FABFPMessage Welcome;
    Welcome.Text = FString::Printf(TEXT("No Angband host at %s:%d - running offline renderer showcase."),
        *HostAddress, HostPort);
    CurrentSnapshot.Messages.Add(MoveTemp(Welcome));

    FABFPMessage Hint;
    Hint.Text = TEXT("Numpad/Arrows move · [Num*] Explore · [K] Sheet · [I] Pack · [H/F1] Keys.");
    CurrentSnapshot.Messages.Add(MoveTemp(Hint));
}

void AABFPFirstPersonPawn::TryDemoInteract(int32 DX, int32 DY)
{
    const int32 TargetX = CurrentSnapshot.PlayerX + DX;
    const int32 TargetY = CurrentSnapshot.PlayerY + DY;
    FABFPCell* Target = CurrentSnapshot.Cells.FindByPredicate(
        [TargetX, TargetY](const FABFPCell& Cell)
        {
            return Cell.X == TargetX && Cell.Y == TargetY;
        });
    if (!Target) return;

    if (Target->Terrain == EABFPTerrain::Door)
    {
        Target->Terrain = EABFPTerrain::DoorOpen;
        ++CurrentSnapshot.Turn;
        AddStatusMessage(TEXT("You open the door."));
        UpdateExploredLevelMap(false);
        if (Dungeon) Dungeon->ApplySnapshot(CurrentSnapshot);
    }
    else if (Target->Terrain == EABFPTerrain::DoorOpen)
    {
        Target->Terrain = EABFPTerrain::Door;
        ++CurrentSnapshot.Turn;
        AddStatusMessage(TEXT("You close the door."));
        UpdateExploredLevelMap(false);
        if (Dungeon) Dungeon->ApplySnapshot(CurrentSnapshot);
    }
    else if (Target->Terrain == EABFPTerrain::Trap)
    {
        Target->Terrain = EABFPTerrain::Floor;
        ++CurrentSnapshot.Turn;
        AddStatusMessage(TEXT("You disarm the trap."));
        UpdateExploredLevelMap(false);
        if (Dungeon) Dungeon->ApplySnapshot(CurrentSnapshot);
    }
}

void AABFPFirstPersonPawn::TryDemoStep(int32 DX, int32 DY)
{
    const int32 TargetX = CurrentSnapshot.PlayerX + DX;
    const int32 TargetY = CurrentSnapshot.PlayerY + DY;

    FABFPCell* Target = CurrentSnapshot.Cells.FindByPredicate(
        [TargetX, TargetY](const FABFPCell& Cell)
        {
            return Cell.X == TargetX && Cell.Y == TargetY;
        });

    if (!Target || Target->Terrain == EABFPTerrain::Wall ||
        Target->Terrain == EABFPTerrain::Vein ||
        Target->Terrain == EABFPTerrain::Rubble ||
        Target->Terrain == EABFPTerrain::Unknown) return;

    if (FindEntityAt(TargetX, TargetY, EABFPEntityType::Monster)) return;

    if (Target->Terrain == EABFPTerrain::Door)
    {
        TryDemoInteract(DX, DY);
        return;
    }

    CurrentSnapshot.PlayerX = TargetX;
    CurrentSnapshot.PlayerY = TargetY;
    ++CurrentSnapshot.Turn;

    UpdateExploredLevelMap(false);
    if (Dungeon) Dungeon->ApplySnapshot(CurrentSnapshot);
    const float GridCellSize = Dungeon ? Dungeon->CellSize : 400.0f;
    TargetPawnLocation = FVector(TargetX * GridCellSize, TargetY * GridCellSize, 0.0f);
    bInterpolatingMove = true;
}
