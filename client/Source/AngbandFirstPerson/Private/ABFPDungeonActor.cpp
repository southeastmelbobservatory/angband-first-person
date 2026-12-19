#include "ABFPDungeonActor.h"

#include "ABFPCreatureActor.h"
#include "ABFPItemActor.h"
#include "ABFPVisualCatalog.h"
#include "Components/AudioComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/PostProcessComponent.h"
#include "Components/SceneComponent.h"
#include "Components/SkyAtmosphereComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/TextRenderComponent.h"
#include "Engine/Texture2D.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "Sound/SoundBase.h"
#include "TextureResource.h"
#include "UObject/ConstructorHelpers.h"

namespace
{
    constexpr int32 ABFP_LightFieldGridTiles = 32;
    constexpr int32 ABFP_LightFieldTexSize = ABFP_LightFieldGridTiles * 2; /* 64x64: 2x2 sub-texels per tile */

    bool IsOpenSightTerrain(EABFPTerrain T)
    {
        return T != EABFPTerrain::Unknown &&
            T != EABFPTerrain::Wall &&
            T != EABFPTerrain::Vein &&
            T != EABFPTerrain::Door;
    }
    uint32 DeterministicCellHash(int32 X, int32 Y, int32 Salt)
    {
        uint32 H = static_cast<uint32>(X) * 73856093u ^
            static_cast<uint32>(Y) * 19349663u ^
            static_cast<uint32>(Salt) * 83492791u;
        H ^= (H >> 13);
        H *= 1274126177u;
        return H ^ (H >> 16);
    }

    bool IsWallLike(const FABFPCell* Cell)
    {
        if (!Cell) return false;
        return Cell->Terrain == EABFPTerrain::Wall ||
            Cell->Terrain == EABFPTerrain::Vein ||
            Cell->Terrain == EABFPTerrain::Shop;
    }

    FTransform ComposeVariantTransform(const FVector& TileCenter, const FRotator& TileRot,
        const FABFPMeshVariant& Variant)
    {
        const FRotator CombinedRot = (TileRot.Quaternion() * Variant.RotationOffset.Quaternion()).Rotator();
        const FVector CombinedLoc = TileCenter + TileRot.RotateVector(Variant.LocationOffset);
        return FTransform(CombinedRot, CombinedLoc, Variant.Scale);
    }

    FTransform ComposePoolTransform(const FVector& TileCenter, const FRotator& TileRot,
        const FABFPMeshPoolEntry& Entry)
    {
        const FRotator CombinedRot = (TileRot.Quaternion() * Entry.RotationOffset.Quaternion()).Rotator();
        const FVector CombinedLoc = TileCenter + TileRot.RotateVector(Entry.LocationOffset);
        return FTransform(CombinedRot, CombinedLoc, Entry.Scale);
    }
}

AABFPDungeonActor::AABFPDungeonActor()
{
    PrimaryActorTick.bCanEverTick = true;
    SceneRoot = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
    SetRootComponent(SceneRoot);

    auto MakeLayer = [this](const TCHAR* Name, bool bCastShadow) -> UInstancedStaticMeshComponent*
    {
        UInstancedStaticMeshComponent* Comp = CreateDefaultSubobject<UInstancedStaticMeshComponent>(Name);
        Comp->SetupAttachment(SceneRoot);
        Comp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Comp->SetGenerateOverlapEvents(false);
        Comp->SetCanEverAffectNavigation(false);
        Comp->SetCastShadow(bCastShadow);
        return Comp;
    };

    Floors = MakeLayer(TEXT("FloorInstances"), false);
    RememberedFloors = MakeLayer(TEXT("RememberedFloorInstances"), false);
    Ceilings = MakeLayer(TEXT("CeilingInstances"), false);
    RememberedCeilings = MakeLayer(TEXT("RememberedCeilingInstances"), false);
    Walls = MakeLayer(TEXT("WallInstances"), false);
    RememberedWalls = MakeLayer(TEXT("RememberedWallInstances"), false);
    Veins = MakeLayer(TEXT("VeinInstances"), false);
    RememberedVeins = MakeLayer(TEXT("RememberedVeinInstances"), false);
    DoorFrames = MakeLayer(TEXT("DoorFrameInstances"), false);
    DoorsClosed = MakeLayer(TEXT("DoorClosedInstances"), false);
    DoorsOpen = MakeLayer(TEXT("DoorOpenInstances"), false);
    DoorsBroken = MakeLayer(TEXT("DoorBrokenInstances"), false);
    StairsUp = MakeLayer(TEXT("StairsUpInstances"), false);
    StairsDown = MakeLayer(TEXT("StairsDownInstances"), false);
    Rubble = MakeLayer(TEXT("RubbleInstances"), false);
    Shops = MakeLayer(TEXT("ShopInstances"), false);
    Traps = MakeLayer(TEXT("TrapInstances"), false);
    LavaFloors = MakeLayer(TEXT("LavaFloorInstances"), false);
    WallTorches = MakeLayer(TEXT("WallTorchInstances"), false);
    TorchFlames = MakeLayer(TEXT("TorchFlameInstances"), false);
    DarknessShroud = MakeLayer(TEXT("DarknessShroudInstances"), false);
    DarknessBridgeFloors = MakeLayer(TEXT("DarknessBridgeFloorInstances"), false);
    DarknessBridgeCeilings = MakeLayer(TEXT("DarknessBridgeCeilingInstances"), false);

    DungeonFog = CreateDefaultSubobject<UExponentialHeightFogComponent>(TEXT("DungeonFog"));
    DungeonFog->SetupAttachment(SceneRoot);
    DungeonFog->FogDensity = 0.0035f;
    DungeonFog->FogHeightFalloff = 0.18f;
    DungeonFog->StartDistance = 450.0f;
    DungeonFog->bEnableVolumetricFog = false;

    DungeonAmbientAudio = CreateDefaultSubobject<UAudioComponent>(TEXT("DungeonAmbientAudio"));
    DungeonAmbientAudio->SetupAttachment(SceneRoot);
    DungeonAmbientAudio->bAutoActivate = false;
    DungeonAmbientAudio->bAllowSpatialization = false;
    DungeonAmbientAudio->bIsUISound = true;
    DungeonAmbientAudio->SetVolumeMultiplier(0.22f);

    AmbientSky = CreateDefaultSubobject<USkyLightComponent>(TEXT("AmbientSky"));
    AmbientSky->SetupAttachment(SceneRoot);
    AmbientSky->bRealTimeCapture = false;
    AmbientSky->SetIntensity(0.95f);
    AmbientSky->bLowerHemisphereIsBlack = false;
    AmbientSky->SetLowerHemisphereColor(FLinearColor(0.22f, 0.20f, 0.18f));

    TownSky = CreateDefaultSubobject<USkyAtmosphereComponent>(TEXT("TownSky"));
    TownSky->SetupAttachment(SceneRoot);
    TownSky->GroundAlbedo = FColor(44, 40, 35, 255);
    TownSky->SetVisibility(false);

    /* Wide recessed ground apron beneath sunlit Town so distant streets past ABFP_SNAPSHOT_RADIUS
       never expose a glaring white lower-hemisphere sky void. */
    TownGroundSkirt = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("TownGroundSkirt"));
    TownGroundSkirt->SetupAttachment(SceneRoot);
    TownGroundSkirt->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    TownGroundSkirt->SetGenerateOverlapEvents(false);
    TownGroundSkirt->SetCanEverAffectNavigation(false);
    TownGroundSkirt->SetCastShadow(false);
    TownGroundSkirt->SetRelativeLocation(FVector(0.0f, 0.0f, -9.0f));
    TownGroundSkirt->SetRelativeScale3D(FVector(800.0f, 800.0f, 0.10f));
    TownGroundSkirt->SetVisibility(false);

    TownSunLight = CreateDefaultSubobject<UDirectionalLightComponent>(TEXT("TownSunLight"));
    TownSunLight->SetupAttachment(SceneRoot);
    TownSunLight->SetRelativeRotation(FRotator(-28.0f, -45.0f, 0.0f));
    TownSunLight->SetIntensity(2.4f);
    TownSunLight->SetLightColor(FLinearColor(1.0f, 0.84f, 0.66f));
    TownSunLight->SetAtmosphereSunLight(true);
    TownSunLight->AtmosphereSunLightIndex = 0;
    TownSunLight->ForwardShadingPriority = 2;
    TownSunLight->SetCastShadows(false);
    TownSunLight->SetVisibility(false);

    /* Soft opposite sky-bounce fill in sunlit Town so walls facing away from the sun never clip black. */
    TownSkyFillLight = CreateDefaultSubobject<UDirectionalLightComponent>(TEXT("TownSkyFillLight"));
    TownSkyFillLight->SetupAttachment(SceneRoot);
    TownSkyFillLight->SetRelativeRotation(FRotator(-34.0f, 135.0f, 0.0f));
    TownSkyFillLight->SetIntensity(0.85f);
    TownSkyFillLight->SetLightColor(FLinearColor(0.76f, 0.86f, 1.00f));
    TownSkyFillLight->SetAtmosphereSunLight(false);
    TownSkyFillLight->AtmosphereSunLightIndex = 1;
    TownSkyFillLight->ForwardShadingPriority = 0;
    TownSkyFillLight->bAffectTranslucentLighting = false;
    TownSkyFillLight->SetCastShadows(false);
    TownSkyFillLight->SetVisibility(false);

    AtmospherePostProcess = CreateDefaultSubobject<UPostProcessComponent>(TEXT("AtmospherePostProcess"));
    AtmospherePostProcess->SetupAttachment(SceneRoot);
    AtmospherePostProcess->bUnbound = true;
    AtmospherePostProcess->Settings.bOverride_BloomIntensity = true;
    AtmospherePostProcess->Settings.BloomIntensity = 0.65f;
    AtmospherePostProcess->Settings.bOverride_BloomThreshold = true;
    AtmospherePostProcess->Settings.BloomThreshold = 0.85f;
    AtmospherePostProcess->Settings.bOverride_VignetteIntensity = true;
    AtmospherePostProcess->Settings.VignetteIntensity = 0.36f;
    AtmospherePostProcess->Settings.bOverride_ColorContrast = true;
    AtmospherePostProcess->Settings.ColorContrast = FVector4(1.06f, 1.06f, 1.06f, 1.0f);
    AtmospherePostProcess->Settings.bOverride_ColorSaturation = true;
    AtmospherePostProcess->Settings.ColorSaturation = FVector4(1.04f, 1.04f, 1.04f, 1.0f);
    AtmospherePostProcess->Settings.bOverride_AutoExposureMinBrightness = true;
    AtmospherePostProcess->Settings.AutoExposureMinBrightness = 0.45f;
    AtmospherePostProcess->Settings.bOverride_AutoExposureMaxBrightness = true;
    AtmospherePostProcess->Settings.AutoExposureMaxBrightness = 1.6f;

    static ConstructorHelpers::FObjectFinder<UStaticMesh> SphereMesh(
        TEXT("/Engine/BasicShapes/Sphere.Sphere"));
    if (SphereMesh.Succeeded())
    {
        FallbackSphereMesh = SphereMesh.Object;
        TorchFlames->SetStaticMesh(FallbackSphereMesh);
    }

    static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeMesh(
        TEXT("/Engine/BasicShapes/Cube.Cube"));
    if (CubeMesh.Succeeded())
    {
        FallbackCubeMesh = CubeMesh.Object;
        Floors->SetStaticMesh(FallbackCubeMesh);
        RememberedFloors->SetStaticMesh(FallbackCubeMesh);
        Ceilings->SetStaticMesh(FallbackCubeMesh);
        RememberedCeilings->SetStaticMesh(FallbackCubeMesh);
        Walls->SetStaticMesh(FallbackCubeMesh);
        RememberedWalls->SetStaticMesh(FallbackCubeMesh);
        Veins->SetStaticMesh(FallbackCubeMesh);
        RememberedVeins->SetStaticMesh(FallbackCubeMesh);
        DoorFrames->SetStaticMesh(FallbackCubeMesh);
        DoorsClosed->SetStaticMesh(FallbackCubeMesh);
        DoorsOpen->SetStaticMesh(FallbackCubeMesh);
        DoorsBroken->SetStaticMesh(FallbackCubeMesh);
        StairsUp->SetStaticMesh(FallbackCubeMesh);
        StairsDown->SetStaticMesh(FallbackCubeMesh);
        Rubble->SetStaticMesh(FallbackCubeMesh);
        Shops->SetStaticMesh(FallbackCubeMesh);
        Traps->SetStaticMesh(FallbackCubeMesh);
        LavaFloors->SetStaticMesh(FallbackCubeMesh);
        WallTorches->SetStaticMesh(FallbackCubeMesh);
        DarknessShroud->SetStaticMesh(FallbackCubeMesh);
        DarknessBridgeFloors->SetStaticMesh(FallbackCubeMesh);
        DarknessBridgeCeilings->SetStaticMesh(FallbackCubeMesh);
        if (TownGroundSkirt) TownGroundSkirt->SetStaticMesh(FallbackCubeMesh);
    }

    static ConstructorHelpers::FObjectFinder<UMaterialInterface> BasicMaterial(
        TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));
    if (BasicMaterial.Succeeded())
    {
        UMaterialInterface* BaseMat = BasicMaterial.Object;
        BaseShapeMat = BaseMat;
        auto MakeColorMat = [this, BaseMat](const FLinearColor& Color) -> UMaterialInstanceDynamic*
        {
            UMaterialInstanceDynamic* Mat = UMaterialInstanceDynamic::Create(BaseMat, this);
            Mat->SetVectorParameterValue(TEXT("Color"), Color);
            return Mat;
        };

        FallbackFloorMat = MakeColorMat(FLinearColor(0.14f, 0.15f, 0.17f));
        FallbackMemoryFloorMat = MakeColorMat(FLinearColor(0.045f, 0.05f, 0.065f));
        FallbackCeilingMat = MakeColorMat(FLinearColor(0.10f, 0.11f, 0.13f));
        FallbackWallMat = MakeColorMat(FLinearColor(0.28f, 0.29f, 0.32f));
        FallbackMemoryWallMat = MakeColorMat(FLinearColor(0.08f, 0.09f, 0.11f));
        FallbackVeinMat = MakeColorMat(FLinearColor(0.46f, 0.36f, 0.16f));
        FallbackDoorFrameMat = MakeColorMat(FLinearColor(0.14f, 0.13f, 0.12f));
        FallbackDoorMat = MakeColorMat(FLinearColor(0.32f, 0.16f, 0.055f));
        FallbackUpStairMat = MakeColorMat(FLinearColor(0.48f, 0.43f, 0.32f));
        FallbackDownStairMat = MakeColorMat(FLinearColor(0.24f, 0.29f, 0.38f));
        FallbackRubbleMat = MakeColorMat(FLinearColor(0.26f, 0.22f, 0.17f));
        FallbackShopMat = MakeColorMat(FLinearColor(0.62f, 0.36f, 0.08f));
        FallbackTrapMat = MakeColorMat(FLinearColor(0.62f, 0.12f, 0.08f));
        FallbackLavaMat = MakeColorMat(FLinearColor(1.0f, 0.24f, 0.04f));
        FallbackTorchMat = MakeColorMat(FLinearColor(0.85f, 0.48f, 0.12f));
        FallbackFlameMat = MakeColorMat(FLinearColor(1.0f, 0.72f, 0.18f));
        DarknessShroudMat = MakeColorMat(FLinearColor(0.002f, 0.0025f, 0.004f));
        TownGroundSkirtMat = MakeColorMat(FLinearColor(0.20f, 0.18f, 0.15f));

        Floors->SetMaterial(0, FallbackFloorMat);
        RememberedFloors->SetMaterial(0, FallbackMemoryFloorMat);
        Ceilings->SetMaterial(0, FallbackCeilingMat);
        RememberedCeilings->SetMaterial(0, FallbackMemoryFloorMat);
        Walls->SetMaterial(0, FallbackWallMat);
        RememberedWalls->SetMaterial(0, FallbackMemoryWallMat);
        Veins->SetMaterial(0, FallbackVeinMat);
        RememberedVeins->SetMaterial(0, FallbackMemoryWallMat);
        DoorFrames->SetMaterial(0, FallbackDoorFrameMat);
        DoorsClosed->SetMaterial(0, FallbackDoorMat);
        DoorsOpen->SetMaterial(0, FallbackDoorMat);
        DoorsBroken->SetMaterial(0, FallbackDoorMat);
        StairsUp->SetMaterial(0, FallbackUpStairMat);
        StairsDown->SetMaterial(0, FallbackDownStairMat);
        Rubble->SetMaterial(0, FallbackRubbleMat);
        Shops->SetMaterial(0, FallbackShopMat);
        Traps->SetMaterial(0, FallbackTrapMat);
        LavaFloors->SetMaterial(0, FallbackLavaMat);
        WallTorches->SetMaterial(0, FallbackTorchMat);
        TorchFlames->SetMaterial(0, FallbackFlameMat);
        DarknessShroud->SetMaterial(0, DarknessShroudMat);
        DarknessBridgeFloors->SetMaterial(0, FallbackMemoryFloorMat);
        DarknessBridgeCeilings->SetMaterial(0, DarknessShroudMat);
        if (TownGroundSkirt) TownGroundSkirt->SetMaterial(0, TownGroundSkirtMat);
    }
}

void AABFPDungeonActor::SetVisualCatalog(UABFPVisualCatalog* InCatalog)
{
    VisualCatalog = InCatalog;
    ConfiguredVisualDepthCategory = INDEX_NONE;
    bHasBuiltTerrainOnce = false;
    if (VisualCatalog)
    {
        CellSize = VisualCatalog->CellSize;
        WallHeight = VisualCatalog->WallHeight;
        EnsureRoomLightPool(VisualCatalog->MaxDynamicRoomLights);
    }
    else
    {
        EnsureRoomLightPool(10);
    }
}

void AABFPDungeonActor::EnsureRoomLightPool(int32 DesiredCount)
{
    if (!GetWorld()) return;
    DesiredCount = FMath::Clamp(DesiredCount, 0, 6);

    while (RoomLights.Num() < DesiredCount)
    {
        const int32 Index = RoomLights.Num();
        UPointLightComponent* Light = NewObject<UPointLightComponent>(this);
        Light->SetupAttachment(SceneRoot);
        Light->SetMobility(EComponentMobility::Movable);
        Light->SetCastShadows(false);
        Light->SetUseInverseSquaredFalloff(false);
        Light->SetLightFalloffExponent(1.8f);
        const float SafeTorchIntensity = VisualCatalog ? FMath::Clamp(VisualCatalog->RoomTorchIntensity, 0.5f, 25.0f) : 5.5f;
        Light->SetIntensity(SafeTorchIntensity);
        Light->SetAttenuationRadius(VisualCatalog ? VisualCatalog->RoomTorchRadius : 1850.0f);
        Light->SpecularScale = 0.45f;
        Light->SetLightColor(VisualCatalog ? VisualCatalog->RoomTorchColor : FLinearColor(1.0f, 0.65f, 0.32f));
        Light->SetVisibility(false);
        Light->RegisterComponent();
        RoomLights.Add(Light);
        RoomLightPhases.Add(static_cast<float>(Index) * 1.37f);
        RoomLightBaseIntensities.Add(SafeTorchIntensity);
    }

    for (int32 Idx = DesiredCount; Idx < RoomLights.Num(); ++Idx)
    {
        if (RoomLights[Idx]) RoomLights[Idx]->SetVisibility(false);
    }
}

void AABFPDungeonActor::ConfigureMeshPool(
    TArray<FABFPMeshPoolEntry>& Pool,
    const TArray<FABFPMeshVariant>& Variants,
    UMaterialInterface* OverrideMat,
    bool bCastShadow,
    const FString& Prefix,
    const FLinearColor* DynamicTint)
{
    for (FABFPMeshPoolEntry& Existing : Pool)
    {
        if (Existing.Component)
        {
            Existing.Component->ClearInstances();
            Existing.Component->DestroyComponent();
        }
    }
    Pool.Empty();

    if (!GetWorld()) return;

    for (int32 Index = 0; Index < Variants.Num(); ++Index)
    {
        const FABFPMeshVariant& Variant = Variants[Index];
        if (!Variant.IsValid()) continue;

        UInstancedStaticMeshComponent* Comp = NewObject<UInstancedStaticMeshComponent>(
            this, *FString::Printf(TEXT("%s_%d"), *Prefix, Index));
        Comp->SetupAttachment(SceneRoot);
        Comp->SetStaticMesh(Variant.Mesh);
        Comp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Comp->SetGenerateOverlapEvents(false);
        Comp->SetCanEverAffectNavigation(false);
        Comp->SetCastShadow(bCastShadow);
        UMaterialInterface* ChosenMat = nullptr;
        if (DynamicTint && Variant.MaterialOverride)
        {
            UMaterialInstanceDynamic* DimMat = UMaterialInstanceDynamic::Create(Variant.MaterialOverride.Get(), this);
            if (DimMat)
            {
                DimMat->SetVectorParameterValue(TEXT("Tint"), *DynamicTint);
                DynamicPoolMaterials.Add(DimMat);
                ChosenMat = DimMat;
            }
        }
        if (!ChosenMat)
        {
            ChosenMat = OverrideMat ? OverrideMat : Variant.MaterialOverride.Get();
        }
        if (ChosenMat)
        {
            if (!DynamicTint)
            {
                ChosenMat = WrapLightFieldMaterial(ChosenMat);
            }
            const int32 NumMats = FMath::Max(1, Comp->GetNumMaterials());
            for (int32 MatIdx = 0; MatIdx < NumMats; ++MatIdx)
            {
                Comp->SetMaterial(MatIdx, ChosenMat);
            }
        }
        else if (!DynamicTint)
        {
            const int32 NumMats = Comp->GetNumMaterials();
            for (int32 MatIdx = 0; MatIdx < NumMats; ++MatIdx)
            {
                UMaterialInterface* SlotMat = Comp->GetMaterial(MatIdx);
                UMaterialInterface* Wrapped = WrapLightFieldMaterial(SlotMat);
                if (Wrapped && Wrapped != SlotMat)
                {
                    Comp->SetMaterial(MatIdx, Wrapped);
                }
            }
        }
        Comp->RegisterComponent();

        FABFPMeshPoolEntry Entry;
        Entry.Component = Comp;
        Entry.LocationOffset = Variant.LocationOffset;
        Entry.RotationOffset = Variant.RotationOffset;
        Entry.Scale = Variant.Scale;
        Pool.Add(MoveTemp(Entry));
    }
}

void AABFPDungeonActor::ConfigureSingleLayer(
    UInstancedStaticMeshComponent* Component,
    const FABFPMeshVariant& Variant,
    UStaticMesh* FallbackMesh,
    UMaterialInterface* FallbackMat,
    UMaterialInterface* OverrideMat)
{
    if (!Component) return;
    if (Variant.IsValid())
    {
        Component->SetStaticMesh(Variant.Mesh);
        if (OverrideMat)
        {
            Component->SetMaterial(0, OverrideMat);
        }
        else if (Variant.MaterialOverride)
        {
            Component->SetMaterial(0, Variant.MaterialOverride);
        }
        else
        {
            Component->EmptyOverrideMaterials();
        }
    }
    else
    {
        if (FallbackMesh) Component->SetStaticMesh(FallbackMesh);
        if (FallbackMat) Component->SetMaterial(0, FallbackMat);
    }

    const int32 NumMats = Component->GetNumMaterials();
    for (int32 MatIdx = 0; MatIdx < NumMats; ++MatIdx)
    {
        UMaterialInterface* SlotMat = Component->GetMaterial(MatIdx);
        UMaterialInterface* Wrapped = WrapLightFieldMaterial(SlotMat);
        if (Wrapped && Wrapped != SlotMat)
        {
            Component->SetMaterial(MatIdx, Wrapped);
        }
    }
}

void AABFPDungeonActor::EnsureLightFieldTexture()
{
    if (LightFieldTexture) return;

    LightFieldTexture = UTexture2D::CreateTransient(
        ABFP_LightFieldTexSize, ABFP_LightFieldTexSize, PF_B8G8R8A8);
    if (!LightFieldTexture) return;

    LightFieldTexture->SRGB = false;
    LightFieldTexture->CompressionSettings = TC_Masks;
    LightFieldTexture->Filter = TF_Bilinear;
    LightFieldTexture->AddressX = TA_Clamp;
    LightFieldTexture->AddressY = TA_Clamp;
    LightFieldTexture->NeverStream = true;

    if (FTexturePlatformData* PlatformData = LightFieldTexture->GetPlatformData())
    {
        if (PlatformData->Mips.Num() > 0)
        {
            FTexture2DMipMap& Mip = PlatformData->Mips[0];
            constexpr int32 TotalPixels = ABFP_LightFieldTexSize * ABFP_LightFieldTexSize;
            const int64 ExpectedBytes = static_cast<int64>(TotalPixels) * static_cast<int64>(sizeof(FColor));
            if (void* Dest = Mip.BulkData.Lock(LOCK_READ_WRITE))
            {
                if (Mip.BulkData.GetBulkDataSize() >= ExpectedBytes)
                {
                    FColor* Pixels = static_cast<FColor*>(Dest);
                    for (int32 i = 0; i < TotalPixels; ++i)
                    {
                        Pixels[i] = FColor(255, 255, 255, 255);
                    }
                }
                Mip.BulkData.Unlock();
            }
        }
    }
    LightFieldTexture->UpdateResource();
}

UMaterialInterface* AABFPDungeonActor::WrapLightFieldMaterial(UMaterialInterface* BaseMat)
{
    if (!BaseMat) return nullptr;

    if (UMaterialInstanceDynamic** Cached = LightFieldMidLookup.Find(BaseMat))
    {
        if (IsValid(*Cached))
        {
            return *Cached;
        }
    }

    /* Runtime backwards-compatibility probe: only wrap materials built with the
       world-space light-field shader parameters (ABFP_UseLightField). Legacy assets
       before re-running setup-assets.ps1 fall back cleanly to split Remembered pools. */
    float DummyUseLF = 0.0f;
    if (!BaseMat->GetScalarParameterValue(
            FHashedMaterialParameterInfo(FName(TEXT("ABFP_UseLightField"))), DummyUseLF))
    {
        return BaseMat;
    }

    EnsureLightFieldTexture();
    UMaterialInstanceDynamic* DynMat = UMaterialInstanceDynamic::Create(BaseMat, this);
    if (!DynMat) return BaseMat;

    DynMat->SetScalarParameterValue(TEXT("ABFP_UseLightField"), 1.0f);
    if (LightFieldTexture)
    {
        DynMat->SetTextureParameterValue(TEXT("ABFP_LightField"), LightFieldTexture.Get());
    }
    DynMat->SetVectorParameterValue(TEXT("ABFP_ShadowTint"), ActiveBiomeShadowTint);

    LightFieldMaterials.Add(DynMat);
    LightFieldMidLookup.Add(BaseMat, DynMat);
    LightFieldMidLookup.Add(DynMat, DynMat);
    bLightFieldShaderActive = true;
    return DynMat;
}

void AABFPDungeonActor::SyncLightFieldMaterialParams()
{
    const float SafeCellSize = FMath::Max(CellSize, 1.0f);
    const float GridTilesF = static_cast<float>(ABFP_LightFieldGridTiles);
    const float UVScale = 1.0f / (SafeCellSize * GridTilesF);
    const float UVOffsetX = (static_cast<float>(LightFieldOriginX) - 0.5f) / GridTilesF;
    const float UVOffsetY = (static_cast<float>(LightFieldOriginY) - 0.5f) / GridTilesF;
    const FLinearColor LightBounds(UVOffsetX, UVOffsetY, UVScale, 1.0f);

    for (TObjectPtr<UMaterialInstanceDynamic>& DynMat : LightFieldMaterials)
    {
        if (!DynMat) continue;
        DynMat->SetScalarParameterValue(TEXT("ABFP_UseLightField"), 1.0f);
        if (LightFieldTexture)
        {
            DynMat->SetTextureParameterValue(TEXT("ABFP_LightField"), LightFieldTexture.Get());
        }
        DynMat->SetVectorParameterValue(TEXT("ABFP_LightBounds"), LightBounds);
        DynMat->SetVectorParameterValue(TEXT("ABFP_ShadowTint"), ActiveBiomeShadowTint);
    }
}

void AABFPDungeonActor::UpdateLightFieldTexture(const FABFPSnapshot& Snapshot,
    const TMap<FIntPoint, const FABFPCell*>& CellMap,
    const TSet<FIntPoint>& MonsterOccupiedCells)
{
    EnsureLightFieldTexture();
    if (!LightFieldTexture) return;

    constexpr int32 GridSize = ABFP_LightFieldGridTiles;
    constexpr int32 GridCells = GridSize * GridSize;
    constexpr int32 HalfGrid = GridSize / 2;

    LightFieldOriginX = Snapshot.PlayerX - HalfGrid;
    LightFieldOriginY = Snapshot.PlayerY - HalfGrid;
    const bool bIsTown = (Snapshot.DungeonDepth <= 0);

    TArray<EABFPTerrain> GridTerrain;
    GridTerrain.Init(EABFPTerrain::Unknown, GridCells);
    TArray<uint8> GridFlags; /* bit 0 = bVisible, bit 1 = bLit */
    GridFlags.Init(0, GridCells);
    /* Role: 0 = Known, 1 = DarknessBridge, 2 = FrontierUnknown, 3 = FlankUnknown, 4 = BuriedRock */
    TArray<uint8> GridRole;
    GridRole.Init(4, GridCells);

    auto Idx = [](int32 GX, int32 GY) -> int32 { return GY * ABFP_LightFieldGridTiles + GX; };
    auto InGrid = [](int32 GX, int32 GY) -> bool
    {
        return GX >= 0 && GX < ABFP_LightFieldGridTiles && GY >= 0 && GY < ABFP_LightFieldGridTiles;
    };

    for (const FABFPCell& Cell : Snapshot.Cells)
    {
        const int32 GX = Cell.X - LightFieldOriginX;
        const int32 GY = Cell.Y - LightFieldOriginY;
        if (!InGrid(GX, GY)) continue;
        const int32 I = Idx(GX, GY);
        GridTerrain[I] = Cell.Terrain;
        GridFlags[I] = (Cell.bVisible ? 1u : 0u) | (Cell.bLit ? 2u : 0u);
        if (Cell.Terrain != EABFPTerrain::Unknown)
        {
            GridRole[I] = 0;
        }
    }

    auto HasKnownWalkableAlong = [&CellMap, &MonsterOccupiedCells](int32 StartX, int32 StartY, int32 StepX, int32 StepY) -> bool
    {
        for (int32 Dist = 1; Dist <= 6; ++Dist)
        {
            const FIntPoint ProbePt(StartX + StepX * Dist, StartY + StepY * Dist);
            if (MonsterOccupiedCells.Contains(ProbePt)) return true;
            const FABFPCell* const* Found = CellMap.Find(ProbePt);
            if (Found && *Found)
            {
                const EABFPTerrain T = (*Found)->Terrain;
                if (T == EABFPTerrain::Wall || T == EABFPTerrain::Vein) return false;
                if (T != EABFPTerrain::Unknown) return true;
            }
        }
        return false;
    };

    static const int32 OrthDX[4] = { 1, -1, 0, 0 };
    static const int32 OrthDY[4] = { 0, 0, 1, -1 };

    /* Pass 1: Classify unknown cells into DarknessBridge, True Frontier, Frontier Flank, or Buried Rock. */
    if (!bIsTown)
    {
        for (int32 GY = 0; GY < GridSize; ++GY)
        {
            for (int32 GX = 0; GX < GridSize; ++GX)
            {
                const int32 I = Idx(GX, GY);
                if (GridRole[I] == 0) continue;

                bool bAdjOpenSight = false;
                for (int32 d = 0; d < 4; ++d)
                {
                    const int32 NX = GX + OrthDX[d];
                    const int32 NY = GY + OrthDY[d];
                    if (InGrid(NX, NY) && IsOpenSightTerrain(GridTerrain[Idx(NX, NY)]))
                    {
                        bAdjOpenSight = true;
                        break;
                    }
                }
                const int32 WX = LightFieldOriginX + GX;
                const int32 WY = LightFieldOriginY + GY;
                const bool bHasVisibleMonster = MonsterOccupiedCells.Contains(FIntPoint(WX, WY));
                if (!bAdjOpenSight && !bHasVisibleMonster) continue;

                const bool bBridgeNS = HasKnownWalkableAlong(WX, WY, 0, -1) &&
                    HasKnownWalkableAlong(WX, WY, 0, 1);
                const bool bBridgeEW = HasKnownWalkableAlong(WX, WY, -1, 0) &&
                    HasKnownWalkableAlong(WX, WY, 1, 0);
                GridRole[I] = (bHasVisibleMonster || bBridgeNS || bBridgeEW) ? 1 : 2;
            }
        }

        /* Flanking unknown tiles next to a frontier void (corridor walls meeting DarknessShroud)
           also fade to darkness so floor, walls, and ceiling dim in lockstep at the shroud edge. */
        for (int32 GY = 0; GY < GridSize; ++GY)
        {
            for (int32 GX = 0; GX < GridSize; ++GX)
            {
                const int32 I = Idx(GX, GY);
                if (GridRole[I] != 4) continue;

                bool bAdjFrontierOrBridge = false;
                for (int32 d = 0; d < 4; ++d)
                {
                    const int32 NX = GX + OrthDX[d];
                    const int32 NY = GY + OrthDY[d];
                    if (InGrid(NX, NY))
                    {
                        const uint8 NR = GridRole[Idx(NX, NY)];
                        if (NR == 2 || NR == 1)
                        {
                            bAdjFrontierOrBridge = true;
                            break;
                        }
                    }
                }
                if (!bAdjFrontierOrBridge) continue;

                bool bAdjOpen8 = false;
                for (int32 DY = -1; DY <= 1 && !bAdjOpen8; ++DY)
                {
                    for (int32 DX = -1; DX <= 1; ++DX)
                    {
                        if (DX == 0 && DY == 0) continue;
                        const int32 NX = GX + DX;
                        const int32 NY = GY + DY;
                        if (InGrid(NX, NY) && IsOpenSightTerrain(GridTerrain[Idx(NX, NY)]))
                        {
                            bAdjOpen8 = true;
                            break;
                        }
                    }
                }
                if (bAdjOpen8)
                {
                    GridRole[I] = 3;
                }
            }
        }
    }

    /* Pass 2: Base light (L) and visibility tint blend (V) per tile. */
    TArray<float> BaseL;
    TArray<float> BaseV;
    BaseL.Init(0.0f, GridCells);
    BaseV.Init(0.0f, GridCells);

    for (int32 GY = 0; GY < GridSize; ++GY)
    {
        for (int32 GX = 0; GX < GridSize; ++GX)
        {
            const int32 I = Idx(GX, GY);
            const uint8 CellRole = GridRole[I];
            if (CellRole == 0)
            {
                const bool bVis = (GridFlags[I] & 1u) != 0;
                const bool bLit = (GridFlags[I] & 2u) != 0;
                if (bIsTown)
                {
                    BaseL[I] = bVis ? 1.0f : 0.62f;
                    BaseV[I] = bVis ? 1.0f : 0.25f;
                }
                else if (bVis && bLit)
                {
                    BaseL[I] = 1.0f;
                    BaseV[I] = 1.0f;
                }
                else if (bVis)
                {
                    BaseL[I] = 0.76f;
                    BaseV[I] = 0.68f;
                }
                else
                {
                    BaseL[I] = 0.48f;
                    BaseV[I] = 0.16f;
                }
            }
            else if (CellRole == 1) /* DarknessBridge: dark corridor gap between known sections */
            {
                BaseL[I] = 0.20f;
                BaseV[I] = 0.06f;
            }
            else if (CellRole == 2 || CellRole == 3) /* Frontier / Flank Unknown: solid fog-of-war */
            {
                BaseL[I] = 0.0f;
                BaseV[I] = 0.0f;
            }
            else if (bIsTown) /* Town outer unknown blends softly into horizon fog */
            {
                BaseL[I] = 0.48f;
                BaseV[I] = 0.15f;
            }
        }
    }

    /* Buried rock behind known walls / sealed room corners inherits 94% of adjacent known wall
       light so lit room corners stay clean and natural without dark fog-of-war smudges. */
    if (!bIsTown)
    {
        for (int32 GY = 0; GY < GridSize; ++GY)
        {
            for (int32 GX = 0; GX < GridSize; ++GX)
            {
                const int32 I = Idx(GX, GY);
                if (GridRole[I] != 4) continue;

                float SumL = 0.0f;
                float SumV = 0.0f;
                int32 Count = 0;
                for (int32 d = 0; d < 4; ++d)
                {
                    const int32 NX = GX + OrthDX[d];
                    const int32 NY = GY + OrthDY[d];
                    if (InGrid(NX, NY) && GridRole[Idx(NX, NY)] == 0)
                    {
                        SumL += BaseL[Idx(NX, NY)];
                        SumV += BaseV[Idx(NX, NY)];
                        ++Count;
                    }
                }
                if (Count == 0)
                {
                    for (int32 DY = -1; DY <= 1; DY += 2)
                    {
                        for (int32 DX = -1; DX <= 1; DX += 2)
                        {
                            const int32 NX = GX + DX;
                            const int32 NY = GY + DY;
                            if (InGrid(NX, NY) && GridRole[Idx(NX, NY)] == 0)
                            {
                                SumL += BaseL[Idx(NX, NY)];
                                SumV += BaseV[Idx(NX, NY)];
                                ++Count;
                            }
                        }
                    }
                }
                if (Count > 0)
                {
                    const float Inv = 0.94f / static_cast<float>(Count);
                    BaseL[I] = SumL * Inv;
                    BaseV[I] = SumV * Inv;
                }
            }
        }
    }

    /* Pass 3: Generate 2x2 sub-texels per tile (64x64) with smooth cross-tile diffusion and
       velvety dark falloff into true unexplored frontiers so DarknessShroud has zero hard edge. */
    TArray<FColor> Pixels;
    Pixels.SetNumZeroed(ABFP_LightFieldTexSize * ABFP_LightFieldTexSize);

    auto IsDarkFrontier = [&](int32 GX, int32 GY) -> bool
    {
        if (bIsTown || !InGrid(GX, GY)) return false;
        const uint8 R = GridRole[Idx(GX, GY)];
        return (R == 2 || R == 3);
    };

    for (int32 GY = 0; GY < GridSize; ++GY)
    {
        for (int32 GX = 0; GX < GridSize; ++GX)
        {
            const int32 I = Idx(GX, GY);
            const float L0 = BaseL[I];
            const float V0 = BaseV[I];
            const bool bSelfVoid = IsDarkFrontier(GX, GY);
            const bool bIsWall = (GridTerrain[I] == EABFPTerrain::Wall ||
                GridTerrain[I] == EABFPTerrain::Vein);

            for (int32 SY = 0; SY < 2; ++SY)
            {
                const int32 DY = (SY == 0) ? -1 : 1;
                const int32 TY = GY * 2 + SY;
                for (int32 SX = 0; SX < 2; ++SX)
                {
                    const int32 DX = (SX == 0) ? -1 : 1;
                    const int32 TX = GX * 2 + SX;

                    float OutL = 0.0f;
                    float OutV = 0.0f;
                    if (!bSelfVoid)
                    {
                        const int32 NX = GX + DX;
                        const int32 NY = GY + DY;
                        const bool bVoidX = IsDarkFrontier(NX, GY);
                        const bool bVoidY = IsDarkFrontier(GX, NY);
                        const bool bVoidD = IsDarkFrontier(NX, NY);

                        if (bVoidX || bVoidY)
                        {
                            /* Far quarter of tile touching DarknessShroud: drop steeply so the exact
                               seam hits ~0.01..0.02 and vanishes smoothly into the fog shroud. */
                            OutL = L0 * 0.16f;
                            OutV = V0 * 0.14f;
                        }
                        else if (bVoidD && !bIsWall)
                        {
                            OutL = L0 * 0.42f;
                            OutV = V0 * 0.36f;
                        }
                        else
                        {
                            const float LX = InGrid(NX, GY) ? BaseL[Idx(NX, GY)] : L0;
                            const float VX = InGrid(NX, GY) ? BaseV[Idx(NX, GY)] : V0;
                            const float LY = InGrid(GX, NY) ? BaseL[Idx(GX, NY)] : L0;
                            const float VY = InGrid(GX, NY) ? BaseV[Idx(GX, NY)] : V0;
                            const float LD = InGrid(NX, NY) ? BaseL[Idx(NX, NY)] : L0;
                            const float VD = InGrid(NX, NY) ? BaseV[Idx(NX, NY)] : V0;

                            OutL = 0.68f * L0 + 0.13f * LX + 0.13f * LY + 0.06f * LD;
                            OutV = 0.68f * V0 + 0.13f * VX + 0.13f * VY + 0.06f * VD;

                            if (IsDarkFrontier(GX - DX, GY) || IsDarkFrontier(GX, GY - DY))
                            {
                                OutL *= 0.90f;
                                OutV *= 0.90f;
                            }
                        }
                    }

                    const uint8 ByteL = static_cast<uint8>(FMath::Clamp(FMath::RoundToInt(OutL * 255.0f), 0, 255));
                    const uint8 ByteV = static_cast<uint8>(FMath::Clamp(FMath::RoundToInt(OutV * 255.0f), 0, 255));
                    Pixels[TY * ABFP_LightFieldTexSize + TX] = FColor(ByteL, ByteV, 255, 255);
                }
            }
        }
    }

    if (FTexturePlatformData* PlatformData = LightFieldTexture->GetPlatformData())
    {
        if (PlatformData->Mips.Num() > 0)
        {
            FTexture2DMipMap& Mip = PlatformData->Mips[0];
            const int64 ExpectedBytes = static_cast<int64>(Pixels.Num()) * static_cast<int64>(sizeof(FColor));
            if (void* Dest = Mip.BulkData.Lock(LOCK_READ_WRITE))
            {
                if (Mip.BulkData.GetBulkDataSize() >= ExpectedBytes)
                {
                    FMemory::Memcpy(Dest, Pixels.GetData(), static_cast<SIZE_T>(ExpectedBytes));
                }
                Mip.BulkData.Unlock();
            }
        }
    }
    LightFieldTexture->UpdateResource();
    SyncLightFieldMaterialParams();
}

void AABFPDungeonActor::ApplyTerrainVisualsForDepth(int32 DungeonDepth)
{
    /* 6-tier atmospheric dungeon progression:
       0: DL 0      Sunlit Medieval Town
       1: DL 1..4   Torchlit Stone Crypts
       2: DL 5..9   Damp Mossy Catacombs
       3: DL 10..14 Ancient Dwarven Halls
       4: DL 15..19 Abyssal / Frostbound Caverns
       5: DL 20+    Volcanic Depths of Angband */
    const int32 DepthCategory =
        (DungeonDepth <= 0)  ? 0 :
        (DungeonDepth <= 4)  ? 1 :
        (DungeonDepth <= 9)  ? 2 :
        (DungeonDepth <= 14) ? 3 :
        (DungeonDepth <= 19) ? 4 : 5;
    if (ConfiguredVisualDepthCategory == DepthCategory) return;
    ConfiguredVisualDepthCategory = DepthCategory;

    if (TownSky)
    {
        TownSky->SetVisibility(DepthCategory == 0);
    }
    if (TownSunLight)
    {
        TownSunLight->SetVisibility(DepthCategory == 0);
    }
    if (TownSkyFillLight)
    {
        TownSkyFillLight->SetVisibility(DepthCategory == 0);
    }
    if (TownGroundSkirt)
    {
        TownGroundSkirt->SetVisibility(DepthCategory == 0);
    }
    if (AmbientSky)
    {
        switch (DepthCategory)
        {
        case 0: /* Sunlit Town */
            AmbientSky->SetIntensity(1.38f);
            AmbientSky->SetLightColor(FLinearColor(0.90f, 0.90f, 0.98f));
            AmbientSky->SetLowerHemisphereColor(FLinearColor(0.24f, 0.22f, 0.19f));
            break;
        case 1: /* Stone Crypts (DL 1-4) */
            AmbientSky->SetIntensity(0.25f);
            AmbientSky->SetLightColor(FLinearColor(0.54f, 0.62f, 0.80f));
            AmbientSky->SetLowerHemisphereColor(FLinearColor(0.012f, 0.014f, 0.020f));
            break;
        case 2: /* Damp Mossy Catacombs (DL 5-9) */
            AmbientSky->SetIntensity(0.22f);
            AmbientSky->SetLightColor(FLinearColor(0.36f, 0.66f, 0.56f));
            AmbientSky->SetLowerHemisphereColor(FLinearColor(0.008f, 0.018f, 0.014f));
            break;
        case 3: /* Ancient Dwarven Halls (DL 10-14) */
            AmbientSky->SetIntensity(0.24f);
            AmbientSky->SetLightColor(FLinearColor(0.80f, 0.60f, 0.34f));
            AmbientSky->SetLowerHemisphereColor(FLinearColor(0.018f, 0.013f, 0.007f));
            break;
        case 4: /* Abyssal Caverns (DL 15-19) */
            AmbientSky->SetIntensity(0.20f);
            AmbientSky->SetLightColor(FLinearColor(0.38f, 0.62f, 0.94f));
            AmbientSky->SetLowerHemisphereColor(FLinearColor(0.008f, 0.014f, 0.024f));
            break;
        default: /* Volcanic Depths (DL 20+) */
            AmbientSky->SetIntensity(0.20f);
            AmbientSky->SetLightColor(FLinearColor(0.88f, 0.34f, 0.22f));
            AmbientSky->SetLowerHemisphereColor(FLinearColor(0.024f, 0.008f, 0.006f));
            break;
        }
        AmbientSky->RecaptureSky();
    }
    switch (DepthCategory)
    {
    case 0: /* Sunlit Town */
        ActiveBiomeFogColor = FLinearColor(0.32f, 0.30f, 0.28f, 1.0f);
        ActiveBiomeShadowTint = FLinearColor(0.84f, 0.88f, 1.04f, 1.0f);
        ActiveBiomeStoneTint = FLinearColor(1.00f, 0.98f, 0.94f, 1.0f);
        break;
    case 1: /* Stone Crypts (DL 1-4) */
        ActiveBiomeFogColor = FLinearColor(0.0020f, 0.0026f, 0.0044f, 1.0f);
        ActiveBiomeShadowTint = FLinearColor(0.76f, 0.86f, 1.15f, 1.0f);
        ActiveBiomeStoneTint = FLinearColor(0.96f, 0.94f, 0.90f, 1.0f);
        break;
    case 2: /* Damp Mossy Catacombs (DL 5-9) */
        ActiveBiomeFogColor = FLinearColor(0.0018f, 0.0046f, 0.0038f, 1.0f);
        ActiveBiomeShadowTint = FLinearColor(0.72f, 1.08f, 0.96f, 1.0f);
        ActiveBiomeStoneTint = FLinearColor(0.76f, 0.94f, 0.80f, 1.0f);
        break;
    case 3: /* Ancient Dwarven Halls (DL 10-14) */
        ActiveBiomeFogColor = FLinearColor(0.0046f, 0.0034f, 0.0018f, 1.0f);
        ActiveBiomeShadowTint = FLinearColor(1.06f, 0.90f, 0.72f, 1.0f);
        ActiveBiomeStoneTint = FLinearColor(1.04f, 0.90f, 0.74f, 1.0f);
        break;
    case 4: /* Abyssal Caverns (DL 15-19) */
        ActiveBiomeFogColor = FLinearColor(0.0018f, 0.0036f, 0.0068f, 1.0f);
        ActiveBiomeShadowTint = FLinearColor(0.68f, 0.88f, 1.22f, 1.0f);
        ActiveBiomeStoneTint = FLinearColor(0.72f, 0.86f, 1.06f, 1.0f);
        break;
    default: /* Volcanic Depths (DL 20+) */
        ActiveBiomeFogColor = FLinearColor(0.0066f, 0.0020f, 0.0016f, 1.0f);
        ActiveBiomeShadowTint = FLinearColor(1.18f, 0.72f, 0.66f, 1.0f);
        ActiveBiomeStoneTint = FLinearColor(0.88f, 0.62f, 0.56f, 1.0f);
        break;
    }
    if (DungeonFog)
    {
        switch (DepthCategory)
        {
        case 0:
            DungeonFog->SetFogDensity(0.0009f);
            DungeonFog->StartDistance = 650.0f;
            break;
        case 1:
            DungeonFog->SetFogDensity(0.0044f);
            DungeonFog->StartDistance = 300.0f;
            break;
        case 2:
            DungeonFog->SetFogDensity(0.0049f);
            DungeonFog->StartDistance = 270.0f;
            break;
        case 3:
            DungeonFog->SetFogDensity(0.0046f);
            DungeonFog->StartDistance = 290.0f;
            break;
        case 4:
            DungeonFog->SetFogDensity(0.0052f);
            DungeonFog->StartDistance = 260.0f;
            break;
        default:
            DungeonFog->SetFogDensity(0.0058f);
            DungeonFog->StartDistance = 240.0f;
            break;
        }
        DungeonFog->SetFogInscatteringColor(ActiveBiomeFogColor);
    }
    switch (DepthCategory)
    {
    case 2:  ActiveBiomeTorchColor = FLinearColor(0.88f, 0.72f, 0.32f); break;
    case 3:  ActiveBiomeTorchColor = FLinearColor(1.00f, 0.72f, 0.26f); break;
    case 4:  ActiveBiomeTorchColor = FLinearColor(0.66f, 0.84f, 1.00f); break;
    case 5:  ActiveBiomeTorchColor = FLinearColor(1.00f, 0.42f, 0.14f); break;
    default: ActiveBiomeTorchColor = VisualCatalog ? VisualCatalog->RoomTorchColor : FLinearColor(1.0f, 0.64f, 0.28f); break;
    }
    if (AtmospherePostProcess)
    {
        AtmospherePostProcess->Settings.AutoExposureMinBrightness = (DepthCategory == 0) ? 0.45f : 0.78f;
    }

    if (!VisualCatalog) return;

    DynamicPoolMaterials.Empty();
    LightFieldMaterials.Empty();
    LightFieldMidLookup.Empty();
    DarknessShroudDynamicMat = nullptr;
    bLightFieldShaderActive = false;
    EnsureLightFieldTexture();

    const FABFPTerrainVisualSet& TerrainSet = VisualCatalog->GetTerrainSetForDepth(DungeonDepth);
    UMaterialInterface* RememberedMat = TerrainSet.RememberedMaterialOverride ?
        TerrainSet.RememberedMaterialOverride.Get() : FallbackMemoryWallMat.Get();
    FLinearColor RememberedTint(0.26f, 0.28f, 0.34f, 1.0f);
    switch (DepthCategory)
    {
    case 0:  RememberedTint = FLinearColor(0.42f, 0.44f, 0.50f, 1.0f); break;
    case 2:  RememberedTint = FLinearColor(0.22f, 0.30f, 0.28f, 1.0f); break;
    case 3:  RememberedTint = FLinearColor(0.32f, 0.28f, 0.22f, 1.0f); break;
    case 4:  RememberedTint = FLinearColor(0.22f, 0.28f, 0.38f, 1.0f); break;
    case 5:  RememberedTint = FLinearColor(0.34f, 0.22f, 0.20f, 1.0f); break;
    default: break;
    }

    ConfigureMeshPool(CustomFloorPools, TerrainSet.FloorVariants, nullptr, false, TEXT("CustomFloor"));
    ConfigureMeshPool(CustomRememberedFloorPools, TerrainSet.FloorVariants, RememberedMat, false, TEXT("CustomMemFloor"), &RememberedTint);
    ConfigureMeshPool(CustomCeilingPools, TerrainSet.CeilingVariants, nullptr, false, TEXT("CustomCeiling"));
    ConfigureMeshPool(CustomWallPools, TerrainSet.WallVariants, nullptr, false, TEXT("CustomWall"));
    ConfigureMeshPool(CustomRememberedWallPools, TerrainSet.WallVariants, RememberedMat, false, TEXT("CustomMemWall"), &RememberedTint);
    ConfigureMeshPool(CustomVeinPools, TerrainSet.VeinWallVariants, nullptr, false, TEXT("CustomVein"));
    ConfigureMeshPool(CustomRememberedVeinPools, TerrainSet.VeinWallVariants, RememberedMat, false, TEXT("CustomMemVein"), &RememberedTint);
    ConfigureMeshPool(CustomPillarPools, TerrainSet.WallPillarVariants, nullptr, false, TEXT("CustomPillar"));
    ConfigureMeshPool(CustomWallDecorPools, TerrainSet.WallDecorVariants, nullptr, false, TEXT("CustomWallDecor"));

    ConfigureSingleLayer(DoorFrames, TerrainSet.DoorFrame, FallbackCubeMesh,
        TerrainSet.DoorFrame.MaterialOverride ? TerrainSet.DoorFrame.MaterialOverride.Get() : FallbackDoorFrameMat.Get(),
        nullptr);
    ConfigureSingleLayer(DoorsClosed, TerrainSet.DoorClosedPanel, FallbackCubeMesh,
        TerrainSet.DoorClosedPanel.MaterialOverride ? TerrainSet.DoorClosedPanel.MaterialOverride.Get() : FallbackDoorMat.Get(),
        nullptr);
    ConfigureSingleLayer(DoorsOpen, TerrainSet.DoorOpenPanel, FallbackCubeMesh,
        TerrainSet.DoorOpenPanel.MaterialOverride ? TerrainSet.DoorOpenPanel.MaterialOverride.Get() : FallbackDoorMat.Get(),
        nullptr);
    ConfigureSingleLayer(DoorsBroken, TerrainSet.DoorBrokenPanel, FallbackCubeMesh,
        TerrainSet.DoorBrokenPanel.MaterialOverride ? TerrainSet.DoorBrokenPanel.MaterialOverride.Get() : FallbackDoorMat.Get(),
        nullptr);
    ConfigureSingleLayer(StairsUp, TerrainSet.StairsUp, FallbackCubeMesh, FallbackUpStairMat, nullptr);
    ConfigureSingleLayer(StairsDown, TerrainSet.StairsDown, FallbackCubeMesh, FallbackDownStairMat, nullptr);
    ConfigureSingleLayer(Rubble, TerrainSet.Rubble, FallbackCubeMesh, FallbackRubbleMat, nullptr);
    ConfigureSingleLayer(Shops, TerrainSet.ShopFacade, FallbackCubeMesh,
        TerrainSet.ShopFacade.MaterialOverride ? TerrainSet.ShopFacade.MaterialOverride.Get() : FallbackDoorMat.Get(),
        nullptr);
    ConfigureSingleLayer(Traps, TerrainSet.TrapMarker, FallbackCubeMesh, FallbackTrapMat, nullptr);
    ConfigureSingleLayer(WallTorches, TerrainSet.WallTorchProp, FallbackCubeMesh, FallbackTorchMat, nullptr);

    if (TorchFlames)
    {
        UStaticMesh* FlameMesh = VisualCatalog->TorchFlameMesh ?
            VisualCatalog->TorchFlameMesh.Get() : FallbackSphereMesh.Get();
        if (FlameMesh) TorchFlames->SetStaticMesh(FlameMesh);
        UMaterialInterface* FlameMat = VisualCatalog->TorchFlameMaterial ?
            VisualCatalog->TorchFlameMaterial.Get() : FallbackFlameMat.Get();
        if (FlameMat) TorchFlames->SetMaterial(0, FlameMat);
    }
    if (DarknessShroud && DarknessBridgeCeilings && DarknessBridgeFloors)
    {
        UMaterialInterface* VoidMat = TerrainSet.RememberedMaterialOverride ?
            TerrainSet.RememberedMaterialOverride.Get() : DarknessShroudMat.Get();
        UMaterialInterface* ShroudMatToUse = VoidMat;
        if (VoidMat)
        {
            DarknessShroudDynamicMat = UMaterialInstanceDynamic::Create(VoidMat, this);
            if (DarknessShroudDynamicMat)
            {
                const FLinearColor ShroudColor(
                    ActiveBiomeFogColor.R * 0.70f,
                    ActiveBiomeFogColor.G * 0.70f,
                    ActiveBiomeFogColor.B * 0.70f,
                    1.0f);
                DarknessShroudDynamicMat->SetVectorParameterValue(TEXT("FogColor"), ShroudColor);
                DarknessShroudDynamicMat->SetVectorParameterValue(TEXT("Color"), ShroudColor);
                ShroudMatToUse = DarknessShroudDynamicMat;
            }
            DarknessShroud->SetMaterial(0, ShroudMatToUse);
        }

        if (bLightFieldShaderActive)
        {
            UMaterialInterface* BridgeFloorMat = (CustomFloorPools.Num() > 0 && CustomFloorPools[0].Component)
                ? CustomFloorPools[0].Component->GetMaterial(0)
                : FallbackMemoryFloorMat.Get();
            if (BridgeFloorMat)
            {
                DarknessBridgeFloors->SetMaterial(0, BridgeFloorMat);
            }
            UMaterialInterface* BridgeCeilingMat = (CustomCeilingPools.Num() > 0 && CustomCeilingPools[0].Component)
                ? CustomCeilingPools[0].Component->GetMaterial(0)
                : ShroudMatToUse;
            if (BridgeCeilingMat)
            {
                DarknessBridgeCeilings->SetMaterial(0, BridgeCeilingMat);
            }
        }
        else
        {
            if (ShroudMatToUse)
            {
                DarknessBridgeCeilings->SetMaterial(0, ShroudMatToUse);
            }
            UMaterialInterface* BridgeFloorMat = (CustomRememberedFloorPools.Num() > 0 && CustomRememberedFloorPools[0].Component)
                ? CustomRememberedFloorPools[0].Component->GetMaterial(0)
                : FallbackMemoryFloorMat.Get();
            if (BridgeFloorMat)
            {
                DarknessBridgeFloors->SetMaterial(0, BridgeFloorMat);
            }
        }
    }

    if (bLightFieldShaderActive)
    {
        SyncLightFieldMaterialParams();
    }

    /* Apply per-biome stone albedo tinting across architecture pools + harmonize the paler
       worn-stone secondary floor variant so adjacent tiles never checkerboard harshly. */
    auto ApplyBiomeTintToPool = [](TArray<FABFPMeshPoolEntry>& Pool, const FLinearColor& TintCol, bool bHarmonizeAltFloor)
    {
        for (int32 Idx = 0; Idx < Pool.Num(); ++Idx)
        {
            UInstancedStaticMeshComponent* Comp = Pool[Idx].Component;
            if (!Comp) continue;
            const FLinearColor UseTint = (bHarmonizeAltFloor && Idx > 0)
                ? FLinearColor(TintCol.R * 0.90f, TintCol.G * 0.82f, TintCol.B * 0.72f, 1.0f)
                : TintCol;
            if (UMaterialInstanceDynamic* MID = Cast<UMaterialInstanceDynamic>(Comp->GetMaterial(0)))
            {
                MID->SetVectorParameterValue(TEXT("Tint"), UseTint);
            }
        }
    };
    ApplyBiomeTintToPool(CustomFloorPools, ActiveBiomeStoneTint, DepthCategory > 0);
    ApplyBiomeTintToPool(CustomCeilingPools, ActiveBiomeStoneTint, false);
    ApplyBiomeTintToPool(CustomWallPools, ActiveBiomeStoneTint, false);
    ApplyBiomeTintToPool(CustomVeinPools, ActiveBiomeStoneTint, false);
    if (DoorFrames)
    {
        if (UMaterialInstanceDynamic* FrameMID = Cast<UMaterialInstanceDynamic>(DoorFrames->GetMaterial(0)))
        {
            FrameMID->SetVectorParameterValue(TEXT("Tint"), ActiveBiomeStoneTint);
        }
    }

    if (DungeonAmbientAudio)
    {
        if (DepthCategory > 0 && VisualCatalog->DungeonAmbientSound)
        {
            if (DungeonAmbientAudio->Sound != VisualCatalog->DungeonAmbientSound.Get())
            {
                DungeonAmbientAudio->SetSound(VisualCatalog->DungeonAmbientSound.Get());
            }
            const float AmbientVol = FMath::Clamp(0.18f + 0.02f * static_cast<float>(DepthCategory), 0.18f, 0.28f);
            DungeonAmbientAudio->SetVolumeMultiplier(AmbientVol);
            if (!DungeonAmbientAudio->IsPlaying())
            {
                DungeonAmbientAudio->FadeIn(1.2f, AmbientVol);
            }
        }
        else if (DungeonAmbientAudio->IsPlaying())
        {
            DungeonAmbientAudio->FadeOut(0.8f, 0.0f);
        }
    }
}

FVector AABFPDungeonActor::GridToWorld(int32 X, int32 Y) const
{
    return FVector(X * CellSize, Y * CellSize, 0.0f);
}

void AABFPDungeonActor::UpdateDynamicRoomLights(const FABFPSnapshot& Snapshot,
    const TMap<FIntPoint, const FABFPCell*>& CellMap,
    TMap<UInstancedStaticMeshComponent*, TArray<FTransform>>& PendingBatches)
{
    const bool bEnableTorches = !VisualCatalog || VisualCatalog->bSpawnLitRoomTorches;
    const int32 MaxTorches = bEnableTorches ?
        (VisualCatalog ? VisualCatalog->MaxDynamicRoomLights : 6) : 0;
    const int32 DesiredLights = MaxTorches + 2; /* +2 reserved for visible stairwell beacons */
    EnsureRoomLightPool(DesiredLights);

    if (DesiredLights <= 0 || Snapshot.DungeonDepth == 0)
    {
        for (TObjectPtr<UPointLightComponent>& Light : RoomLights)
        {
            if (Light && Light->IsVisible()) Light->SetVisibility(false);
        }
        return;
    }

    const FABFPTerrainVisualSet* TerrainSet = VisualCatalog ?
        &VisualCatalog->GetTerrainSetForDepth(Snapshot.DungeonDepth) : nullptr;
    const bool bHasCustomTorchMesh = TerrainSet && TerrainSet->WallTorchProp.IsValid();
    const bool bHasSculptedFlame = VisualCatalog && VisualCatalog->TorchFlameMesh != nullptr;
    const FLinearColor DesiredColor = ActiveBiomeTorchColor;
    const float DesiredRadius = VisualCatalog ? VisualCatalog->RoomTorchRadius : 1600.0f;
    const float TorchIntensity = VisualCatalog ? FMath::Clamp(VisualCatalog->RoomTorchIntensity, 0.5f, 25.0f) : 5.5f;

    TArray<FIntPoint> PlacedCoords;
    int32 LightIndex = 0;

    static const FIntPoint CardinalDirs[4] = {
        FIntPoint(0, -1), FIntPoint(1, 0), FIntPoint(0, 1), FIntPoint(-1, 0)
    };
    static const float WallFacingYaw[4] = { 90.0f, 180.0f, -90.0f, 0.0f };

    for (const FABFPCell& Cell : Snapshot.Cells)
    {
        if (LightIndex >= MaxTorches || LightIndex >= RoomLights.Num()) break;
        if (!Cell.bVisible || !Cell.bLit) continue;
        if (Cell.Terrain != EABFPTerrain::Floor && Cell.Terrain != EABFPTerrain::DoorOpen) continue;

        bool bTooClose = false;
        for (const FIntPoint& Used : PlacedCoords)
        {
            if (FMath::Abs(Used.X - Cell.X) + FMath::Abs(Used.Y - Cell.Y) < 4)
            {
                bTooClose = true;
                break;
            }
        }
        if (bTooClose) continue;

        /* Prefer mounting a torch sconce on an adjacent wall facing this lit floor tile. */
        int32 AdjacentWallDir = INDEX_NONE;
        for (int32 DirIdx = 0; DirIdx < 4; ++DirIdx)
        {
            const FABFPCell* const* Neighbor = CellMap.Find(FIntPoint(Cell.X + CardinalDirs[DirIdx].X,
                Cell.Y + CardinalDirs[DirIdx].Y));
            if (Neighbor && IsWallLike(*Neighbor))
            {
                AdjacentWallDir = DirIdx;
                break;
            }
        }
        if (AdjacentWallDir == INDEX_NONE) continue;

        const FVector Tile = GridToWorld(Cell.X, Cell.Y);
        const FIntPoint WallDir = CardinalDirs[AdjacentWallDir];
        const FVector SconceOffset(
            WallDir.X * (CellSize * 0.44f),
            WallDir.Y * (CellSize * 0.44f),
            WallHeight * 0.66f);
        const FRotator SconceRot(0.0f, WallFacingYaw[AdjacentWallDir], 0.0f);

        if (UPointLightComponent* Light = RoomLights[LightIndex])
        {
            const FVector TargetLoc = Tile + SconceOffset - FVector(WallDir.X * 28.0f, WallDir.Y * 28.0f, -14.0f);
            if (!Light->GetComponentLocation().Equals(TargetLoc, 1.0f))
            {
                Light->SetWorldLocation(TargetLoc);
            }
            if (!Light->GetLightColor().Equals(DesiredColor, 0.004f))
            {
                Light->SetLightColor(DesiredColor);
            }
            if (FMath::Abs(Light->AttenuationRadius - DesiredRadius) > 1.0f)
            {
                Light->SetAttenuationRadius(DesiredRadius);
            }
            if (RoomLightBaseIntensities.IsValidIndex(LightIndex))
            {
                RoomLightBaseIntensities[LightIndex] = TorchIntensity;
            }
            if (!Light->IsVisible())
            {
                Light->SetVisibility(true);
            }
        }

        if (bHasCustomTorchMesh)
        {
            PendingBatches.FindOrAdd(WallTorches).Add(ComposeVariantTransform(
                Tile + SconceOffset, SconceRot, TerrainSet->WallTorchProp));
        }
        else
        {
            PendingBatches.FindOrAdd(WallTorches).Add(FTransform(SconceRot, Tile + SconceOffset, FVector(0.14f, 0.14f, 0.42f)));
        }

        if (TorchFlames)
        {
            const FVector FlamePos = Tile + SconceOffset -
                FVector(WallDir.X * 28.0f, WallDir.Y * 28.0f, -22.0f);
            const FVector FlameScale = bHasSculptedFlame
                ? FVector(0.30f, 0.30f, 0.36f)
                : FVector(0.16f, 0.16f, 0.24f);
            PendingBatches.FindOrAdd(TorchFlames).Add(FTransform(SconceRot, FlamePos, FlameScale));
        }

        PlacedCoords.Add(FIntPoint(Cell.X, Cell.Y));
        ++LightIndex;
    }

    /* Atmospheric stairwell beacons: eerie cyan glow rising from Stairs Down, warm daylight shaft on Stairs Up */
    int32 StairLightsPlaced = 0;
    for (const FABFPCell& Cell : Snapshot.Cells)
    {
        if (StairLightsPlaced >= 2 || LightIndex >= RoomLights.Num()) break;
        if (!Cell.bVisible) continue;
        if (Cell.Terrain != EABFPTerrain::StairsDown && Cell.Terrain != EABFPTerrain::StairsUp) continue;

        if (UPointLightComponent* Light = RoomLights[LightIndex])
        {
            const bool bDown = (Cell.Terrain == EABFPTerrain::StairsDown);
            const FVector BeaconLoc = GridToWorld(Cell.X, Cell.Y) + FVector(0.0f, 0.0f, bDown ? 75.0f : 225.0f);
            const FLinearColor BeaconCol = bDown
                ? FLinearColor(0.24f, 0.72f, 1.0f)
                : FLinearColor(1.0f, 0.90f, 0.68f);
            const float BeaconIntensity = bDown ? 4.8f : 5.4f;
            if (!Light->GetComponentLocation().Equals(BeaconLoc, 1.0f))
            {
                Light->SetWorldLocation(BeaconLoc);
            }
            if (!Light->GetLightColor().Equals(BeaconCol, 0.004f))
            {
                Light->SetLightColor(BeaconCol);
            }
            if (FMath::Abs(Light->AttenuationRadius - 950.0f) > 1.0f)
            {
                Light->SetAttenuationRadius(950.0f);
            }
            if (RoomLightBaseIntensities.IsValidIndex(LightIndex))
            {
                RoomLightBaseIntensities[LightIndex] = BeaconIntensity;
            }
            Light->SetIntensity(BeaconIntensity);
            if (!Light->IsVisible())
            {
                Light->SetVisibility(true);
            }
            ++LightIndex;
            ++StairLightsPlaced;
        }
    }

    for (int32 Idx = LightIndex; Idx < RoomLights.Num(); ++Idx)
    {
        if (RoomLights[Idx] && RoomLights[Idx]->IsVisible())
        {
            RoomLights[Idx]->SetVisibility(false);
        }
    }
}

void AABFPDungeonActor::EnsureProjectilePool(int32 PoolSize)
{
    if (!GetWorld() || !FallbackSphereMesh || !BaseShapeMat) return;
    while (ActiveProjectiles.Num() < PoolSize)
    {
        UStaticMeshComponent* MeshComp = NewObject<UStaticMeshComponent>(this);
        MeshComp->SetupAttachment(SceneRoot);
        MeshComp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        MeshComp->SetGenerateOverlapEvents(false);
        MeshComp->SetCanEverAffectNavigation(false);
        MeshComp->SetCastShadow(false);
        MeshComp->SetStaticMesh(FallbackSphereMesh.Get());
        MeshComp->SetVisibility(false);

        UMaterialInstanceDynamic* Mat = UMaterialInstanceDynamic::Create(BaseShapeMat.Get(), this);
        if (Mat)
        {
            Mat->SetVectorParameterValue(TEXT("Color"), FLinearColor(0.55f, 0.72f, 1.0f));
            MeshComp->SetMaterial(0, Mat);
        }
        MeshComp->RegisterComponent();

        UPointLightComponent* LightComp = NewObject<UPointLightComponent>(this);
        LightComp->SetupAttachment(SceneRoot);
        LightComp->SetMobility(EComponentMobility::Movable);
        LightComp->SetCastShadows(false);
        LightComp->SetUseInverseSquaredFalloff(false);
        LightComp->SetLightFalloffExponent(1.6f);
        LightComp->SetIntensity(8.0f);
        LightComp->SetAttenuationRadius(650.0f);
        LightComp->SetVisibility(false);
        LightComp->RegisterComponent();

        FABFPActiveProjectile Slot;
        Slot.Mesh = MeshComp;
        Slot.Light = LightComp;
        Slot.Material = Mat;
        Slot.bActive = false;
        ActiveProjectiles.Add(MoveTemp(Slot));
    }
}

void AABFPDungeonActor::SpawnProjectileEffect(const FABFPEvent& Event)
{
    EnsureProjectilePool(10);
    if (ActiveProjectiles.IsEmpty()) return;

    FABFPActiveProjectile* Chosen = nullptr;
    for (FABFPActiveProjectile& Slot : ActiveProjectiles)
    {
        if (!Slot.bActive)
        {
            Chosen = &Slot;
            break;
        }
    }
    if (!Chosen)
    {
        /* Recycle the oldest active slot if all 10 are busy. */
        Chosen = &ActiveProjectiles[0];
        for (FABFPActiveProjectile& Slot : ActiveProjectiles)
        {
            if (Slot.Elapsed > Chosen->Elapsed) Chosen = &Slot;
        }
    }

    const bool bIsExplosion = (Event.Value >= 1000);
    const bool bIsPhysicalMissile = (Event.Value == 0);
    const int32 ProjIdx = bIsExplosion ? (Event.Value - 1000) : (bIsPhysicalMissile ? -1 : (Event.Value - 1));

    /* Full Angband 4.2.6 list-elements.h elemental VFX color palette */
    FLinearColor Color(0.55f, 0.72f, 1.0f);
    if (bIsPhysicalMissile || ProjIdx == 24)               Color = FLinearColor(1.00f, 0.86f, 0.46f); /* Arrow / Physical */
    else if (ProjIdx == 0)                                 Color = FLinearColor(0.58f, 0.98f, 0.18f); /* Acid */
    else if (ProjIdx == 1)                                 Color = FLinearColor(0.74f, 0.92f, 1.00f); /* Lightning */
    else if (ProjIdx == 2 || ProjIdx == 19 || ProjIdx == 20) Color = FLinearColor(1.00f, 0.36f, 0.08f); /* Fire / Plasma / Meteor */
    else if (ProjIdx == 3 || ProjIdx == 13 || ProjIdx == 14) Color = FLinearColor(0.32f, 0.88f, 1.00f); /* Cold / Water / Ice */
    else if (ProjIdx == 4)                                 Color = FLinearColor(0.18f, 0.88f, 0.28f); /* Poison */
    else if (ProjIdx == 5 || ProjIdx == 23)                Color = FLinearColor(1.00f, 0.94f, 0.56f); /* Light / Holy Orb */
    else if (ProjIdx == 6 || ProjIdx == 10)                Color = FLinearColor(0.46f, 0.16f, 0.76f); /* Dark / Nether */
    else if (ProjIdx == 7)                                 Color = FLinearColor(0.98f, 0.84f, 0.34f); /* Sound */
    else if (ProjIdx == 8)                                 Color = FLinearColor(0.84f, 0.62f, 0.38f); /* Shards */
    else if (ProjIdx == 9 || ProjIdx == 11)                Color = FLinearColor(0.96f, 0.24f, 0.84f); /* Nexus / Chaos */
    else if (ProjIdx == 12)                                Color = FLinearColor(0.68f, 0.42f, 0.96f); /* Disenchant */
    else if (ProjIdx == 15 || ProjIdx == 16 || ProjIdx == 17) Color = FLinearColor(0.74f, 0.78f, 0.88f); /* Gravity / Inertia / Force */
    else if (ProjIdx == 18)                                Color = FLinearColor(0.42f, 0.96f, 0.86f); /* Time */
    else if (ProjIdx == 21 || ProjIdx == 22)               Color = FLinearColor(0.46f, 0.58f, 1.00f); /* Missile / Mana */

    const FVector StartPos = GridToWorld(Event.FromX, Event.FromY) + FVector(0.0f, 0.0f, 145.0f);
    const FVector EndPos = GridToWorld(Event.ToX, Event.ToY) + FVector(0.0f, 0.0f, 128.0f);
    const FVector Delta = EndPos - StartPos;
    const FRotator Orient = Delta.IsNearlyZero() ? FRotator::ZeroRotator : Delta.Rotation();
    const bool bHasCustomArrow = VisualCatalog && VisualCatalog->ProjectileArrowMesh != nullptr;
    const bool bHasCustomSpell = VisualCatalog && VisualCatalog->ProjectileSpellMesh != nullptr;
    const FVector BaseScale = bIsExplosion
        ? (bHasCustomSpell ? FVector(1.55f, 1.55f, 1.55f) : FVector(0.55f, 0.55f, 0.55f))
        : (bIsPhysicalMissile
            ? (bHasCustomArrow ? FVector(1.15f, 1.15f, 1.15f) : FVector(0.82f, 0.07f, 0.07f))
            : (bHasCustomSpell ? FVector(1.32f, 0.88f, 0.88f) : FVector(0.52f, 0.22f, 0.22f)));

    if (Chosen->Mesh)
    {
        UStaticMesh* DesiredMesh = bIsPhysicalMissile
            ? (bHasCustomArrow ? VisualCatalog->ProjectileArrowMesh.Get() : FallbackCubeMesh.Get())
            : (bHasCustomSpell ? VisualCatalog->ProjectileSpellMesh.Get() : FallbackSphereMesh.Get());
        if (Chosen->Mesh->GetStaticMesh() != DesiredMesh)
        {
            Chosen->Mesh->SetStaticMesh(DesiredMesh);
        }
        Chosen->Mesh->SetWorldLocation(StartPos);
        Chosen->Mesh->SetWorldRotation(Orient);
        Chosen->Mesh->SetWorldScale3D(BaseScale);
        Chosen->Mesh->SetVisibility(true);
    }
    if (Chosen->Material)
    {
        Chosen->Material->SetVectorParameterValue(TEXT("Color"), Color);
    }
    if (Chosen->Light)
    {
        Chosen->Light->SetLightColor(Color);
        Chosen->Light->SetIntensity(bIsExplosion ? 15.0f : (bIsPhysicalMissile ? 3.5f : 9.0f));
        const float DesiredRad = bIsExplosion ? 1250.0f : 680.0f;
        if (FMath::Abs(Chosen->Light->AttenuationRadius - DesiredRad) > 1.0f)
        {
            Chosen->Light->SetAttenuationRadius(DesiredRad);
        }
        Chosen->Light->SetWorldLocation(StartPos);
        Chosen->Light->SetVisibility(true);
    }
    if (!bIsPhysicalMissile && VisualCatalog && VisualCatalog->SpellCastSound && Event.SubjectId != 1)
    {
        UGameplayStatics::PlaySoundAtLocation(this, VisualCatalog->SpellCastSound, StartPos, 0.65f, 0.92f);
    }

    Chosen->StartPos = StartPos;
    Chosen->EndPos = EndPos;
    Chosen->BaseScale = BaseScale;
    Chosen->Elapsed = 0.0f;
    Chosen->Duration = bIsExplosion ? 0.36f : FMath::Clamp(Delta.Size() / 4200.0f, 0.14f, 0.32f);
    Chosen->bIsExplosion = bIsExplosion;
    Chosen->bActive = true;

    /* Expanding arcane ground ring ONLY for magic / effect / area spells (never physical arrows). */
    if (!bIsPhysicalMissile)
    {
        const FVector FloorPos(EndPos.X, EndPos.Y, 6.0f);
        if (bIsExplosion)
        {
            SpawnSpellEffectRing(FloorPos, Color, 0.42f, 2.85f, 0.58f, 6.8f);
        }
        else
        {
            SpawnSpellEffectRing(FloorPos, Color, 0.24f, 1.32f, 0.38f, 4.2f);
        }
    }
}

void AABFPDungeonActor::SpawnImpactFlash(const FVector& WorldPos, const FLinearColor& Color,
    float MaxRadiusScale, float Duration, float LightIntensity)
{
    EnsureProjectilePool(10);
    if (ActiveProjectiles.IsEmpty()) return;

    FABFPActiveProjectile* Chosen = nullptr;
    for (FABFPActiveProjectile& Slot : ActiveProjectiles)
    {
        if (!Slot.bActive)
        {
            Chosen = &Slot;
            break;
        }
    }
    if (!Chosen)
    {
        Chosen = &ActiveProjectiles[0];
        for (FABFPActiveProjectile& Slot : ActiveProjectiles)
        {
            if (Slot.Elapsed > Chosen->Elapsed) Chosen = &Slot;
        }
    }

    const FVector BaseScale(MaxRadiusScale * 0.32f);
    if (Chosen->Mesh)
    {
        UStaticMesh* FlashMesh = (VisualCatalog && VisualCatalog->ProjectileSpellMesh)
            ? VisualCatalog->ProjectileSpellMesh.Get() : FallbackSphereMesh.Get();
        if (FlashMesh && Chosen->Mesh->GetStaticMesh() != FlashMesh)
        {
            Chosen->Mesh->SetStaticMesh(FlashMesh);
        }
        Chosen->Mesh->SetWorldLocation(WorldPos);
        Chosen->Mesh->SetWorldRotation(FRotator::ZeroRotator);
        Chosen->Mesh->SetWorldScale3D(BaseScale);
        Chosen->Mesh->SetVisibility(true);
    }
    if (Chosen->Material)
    {
        Chosen->Material->SetVectorParameterValue(TEXT("Color"), Color);
    }
    if (Chosen->Light)
    {
        Chosen->Light->SetLightColor(Color);
        Chosen->Light->SetIntensity(LightIntensity);
        Chosen->Light->SetAttenuationRadius(750.0f);
        Chosen->Light->SetWorldLocation(WorldPos);
        Chosen->Light->SetVisibility(true);
    }

    Chosen->StartPos = WorldPos;
    Chosen->EndPos = WorldPos;
    Chosen->BaseScale = BaseScale;
    Chosen->Elapsed = 0.0f;
    Chosen->Duration = FMath::Max(0.10f, Duration);
    Chosen->bIsExplosion = true;
    Chosen->bActive = true;
}

void AABFPDungeonActor::TickActiveProjectiles(float DeltaSeconds)
{
    for (FABFPActiveProjectile& Proj : ActiveProjectiles)
    {
        if (!Proj.bActive) continue;
        Proj.Elapsed += DeltaSeconds;
        const float Alpha = FMath::Clamp(Proj.Elapsed / FMath::Max(0.01f, Proj.Duration), 0.0f, 1.0f);

        if (Alpha >= 1.0f)
        {
            Proj.bActive = false;
            if (Proj.Mesh) Proj.Mesh->SetVisibility(false);
            if (Proj.Light) Proj.Light->SetVisibility(false);
            continue;
        }

        if (Proj.bIsExplosion)
        {
            const float ScaleMult = FMath::Lerp(0.5f, 3.4f, FMath::Sin(Alpha * PI * 0.65f));
            if (Proj.Mesh) Proj.Mesh->SetWorldScale3D(Proj.BaseScale * ScaleMult);
            if (Proj.Light) Proj.Light->SetIntensity(14.0f * (1.0f - Alpha));
        }
        else
        {
            const FVector Pos = FMath::Lerp(Proj.StartPos, Proj.EndPos, Alpha);
            if (Proj.Mesh) Proj.Mesh->SetWorldLocation(Pos);
            if (Proj.Light)
            {
                Proj.Light->SetWorldLocation(Pos);
                Proj.Light->SetIntensity(8.0f * (1.0f - Alpha * 0.5f));
            }
        }
    }
}

void AABFPDungeonActor::EnsureSpellRingPool(int32 PoolSize)
{
    if (!GetWorld() || !FallbackCubeMesh || !BaseShapeMat) return;
    while (ActiveSpellRings.Num() < PoolSize)
    {
        FABFPActiveSpellRing Slot;
        Slot.Root = NewObject<USceneComponent>(this);
        Slot.Root->SetupAttachment(SceneRoot);
        Slot.Root->RegisterComponent();

        Slot.Material = UMaterialInstanceDynamic::Create(BaseShapeMat.Get(), this);
        if (Slot.Material)
        {
            Slot.Material->SetVectorParameterValue(TEXT("Color"), FLinearColor(0.36f, 0.84f, 1.0f));
        }

        constexpr int32 SegCount = 12;
        constexpr float RingRadius = 110.0f;
        for (int32 SegIdx = 0; SegIdx < SegCount; ++SegIdx)
        {
            UStaticMeshComponent* SegMesh = NewObject<UStaticMeshComponent>(this);
            SegMesh->SetupAttachment(Slot.Root);
            SegMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            SegMesh->SetGenerateOverlapEvents(false);
            SegMesh->SetCanEverAffectNavigation(false);
            SegMesh->SetCastShadow(false);
            SegMesh->SetStaticMesh(FallbackCubeMesh.Get());
            if (Slot.Material) SegMesh->SetMaterial(0, Slot.Material.Get());
            const float AngleRad = (2.0f * PI * static_cast<float>(SegIdx)) / static_cast<float>(SegCount);
            const float AngleDeg = FMath::RadiansToDegrees(AngleRad);
            SegMesh->SetRelativeLocation(FVector(
                FMath::Cos(AngleRad) * RingRadius,
                FMath::Sin(AngleRad) * RingRadius,
                0.0f));
            SegMesh->SetRelativeRotation(FRotator(0.0f, AngleDeg, 0.0f));
            SegMesh->SetRelativeScale3D(FVector(0.08f, 0.56f, 0.030f));
            SegMesh->RegisterComponent();
            Slot.Segments.Add(SegMesh);
        }

        Slot.Light = NewObject<UPointLightComponent>(this);
        Slot.Light->SetupAttachment(Slot.Root);
        Slot.Light->SetRelativeLocation(FVector(0.0f, 0.0f, 36.0f));
        Slot.Light->SetMobility(EComponentMobility::Movable);
        Slot.Light->SetCastShadows(false);
        Slot.Light->SetUseInverseSquaredFalloff(false);
        Slot.Light->SetLightFalloffExponent(1.6f);
        Slot.Light->SetIntensity(5.5f);
        Slot.Light->SetAttenuationRadius(480.0f);
        Slot.Light->RegisterComponent();

        Slot.Root->SetVisibility(false, true);
        Slot.bActive = false;
        ActiveSpellRings.Add(MoveTemp(Slot));
    }
}

void AABFPDungeonActor::SpawnSpellEffectRing(const FVector& WorldPos, const FLinearColor& Color,
    float StartScale, float EndScale, float Duration, float LightIntensity)
{
    EnsureSpellRingPool(6);
    if (ActiveSpellRings.IsEmpty()) return;

    FABFPActiveSpellRing* Chosen = nullptr;
    for (FABFPActiveSpellRing& Slot : ActiveSpellRings)
    {
        if (!Slot.bActive) { Chosen = &Slot; break; }
    }
    if (!Chosen)
    {
        Chosen = &ActiveSpellRings[0];
        for (FABFPActiveSpellRing& Slot : ActiveSpellRings)
        {
            if (Slot.Elapsed > Chosen->Elapsed) Chosen = &Slot;
        }
    }

    Chosen->StartScale = FMath::Max(0.10f, StartScale);
    Chosen->EndScale = FMath::Max(Chosen->StartScale + 0.1f, EndScale);
    Chosen->Duration = FMath::Max(0.16f, Duration);
    Chosen->Elapsed = 0.0f;
    Chosen->BaseLightIntensity = LightIntensity;
    Chosen->SpinSpeed = 115.0f;
    Chosen->bActive = true;

    if (Chosen->Material)
    {
        Chosen->Material->SetVectorParameterValue(TEXT("Color"), Color);
    }
    if (Chosen->Light)
    {
        Chosen->Light->SetLightColor(Color);
        Chosen->Light->SetIntensity(LightIntensity);
    }
    if (Chosen->Root)
    {
        Chosen->Root->SetWorldLocation(FVector(WorldPos.X, WorldPos.Y, FMath::Max(5.0f, WorldPos.Z)));
        Chosen->Root->SetWorldRotation(FRotator::ZeroRotator);
        Chosen->Root->SetWorldScale3D(FVector(Chosen->StartScale, Chosen->StartScale, 1.0f));
        Chosen->Root->SetVisibility(true, true);
    }
}

void AABFPDungeonActor::SetLockedTargetVisual(bool bVisible, const FVector& WorldPos, bool bClearLineOfFire, bool bIsUnique)
{
    if (!bVisible)
    {
        bTargetRingVisible = false;
        if (TargetRingMesh)
        {
            TargetRingMesh->SetVisibility(false, true);
        }
        return;
    }

    if (!TargetRingMesh && GetWorld() && FallbackCubeMesh && BaseShapeMat)
    {
        TargetRingMesh = NewObject<UStaticMeshComponent>(this);
        TargetRingMesh->SetupAttachment(SceneRoot);
        TargetRingMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        TargetRingMesh->SetGenerateOverlapEvents(false);
        TargetRingMesh->SetCanEverAffectNavigation(false);
        TargetRingMesh->SetCastShadow(false);
        TargetRingMesh->RegisterComponent();

        TargetRingMat = UMaterialInstanceDynamic::Create(BaseShapeMat.Get(), this);

        constexpr int32 SegCount = 12;
        constexpr float RingRadius = 118.0f;
        for (int32 SegIdx = 0; SegIdx < SegCount; ++SegIdx)
        {
            /* Leave 4 crisp cardinal notches by drawing 8 bright arc segments */
            if ((SegIdx % 3) == 0) continue;
            UStaticMeshComponent* Seg = NewObject<UStaticMeshComponent>(this);
            Seg->SetupAttachment(TargetRingMesh);
            Seg->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            Seg->SetGenerateOverlapEvents(false);
            Seg->SetCanEverAffectNavigation(false);
            Seg->SetCastShadow(false);
            Seg->bReceivesDecals = false;
            Seg->SetStaticMesh(FallbackCubeMesh.Get());
            if (TargetRingMat) Seg->SetMaterial(0, TargetRingMat.Get());

            const float AngleRad = (2.0f * PI * static_cast<float>(SegIdx)) / static_cast<float>(SegCount);
            const float AngleDeg = FMath::RadiansToDegrees(AngleRad);
            Seg->SetRelativeLocation(FVector(
                FMath::Cos(AngleRad) * RingRadius,
                FMath::Sin(AngleRad) * RingRadius,
                0.0f));
            Seg->SetRelativeRotation(FRotator(0.0f, AngleDeg, 0.0f));
            Seg->SetRelativeScale3D(FVector(0.075f, 0.44f, 0.028f));
            Seg->RegisterComponent();
        }
    }

    if (!TargetRingMesh) return;

    const FLinearColor RingCol = !bClearLineOfFire
        ? FLinearColor(1.00f, 0.24f, 0.14f)
        : (bIsUnique
            ? FLinearColor(1.00f, 0.80f, 0.18f)
            : FLinearColor(0.20f, 0.94f, 0.72f));
    if (TargetRingMat)
    {
        TargetRingMat->SetVectorParameterValue(TEXT("Color"), RingCol);
    }

    TargetRingMesh->SetWorldLocation(FVector(WorldPos.X, WorldPos.Y, 4.5f));
    if (!bTargetRingVisible)
    {
        bTargetRingVisible = true;
        TargetRingMesh->SetVisibility(true, true);
    }
}

void AABFPDungeonActor::TickActiveSpellRings(float DeltaSeconds)
{
    for (FABFPActiveSpellRing& Ring : ActiveSpellRings)
    {
        if (!Ring.bActive) continue;
        Ring.Elapsed += DeltaSeconds;
        const float Alpha = FMath::Clamp(Ring.Elapsed / FMath::Max(0.01f, Ring.Duration), 0.0f, 1.0f);
        if (Alpha >= 1.0f)
        {
            Ring.bActive = false;
            if (Ring.Root) Ring.Root->SetVisibility(false, true);
            continue;
        }
        /* Crisp ease-out radial expansion with smooth vertical taper as the spell dissipates. */
        const float EaseOut = 1.0f - (1.0f - Alpha) * (1.0f - Alpha);
        const float RadiusScale = FMath::Lerp(Ring.StartScale, Ring.EndScale, EaseOut);
        const float FadeZ = FMath::Clamp(1.0f - Alpha * Alpha, 0.04f, 1.0f);
        if (Ring.Root)
        {
            Ring.Root->SetWorldScale3D(FVector(RadiusScale, RadiusScale, FadeZ));
            Ring.Root->SetWorldRotation(FRotator(0.0f, FMath::Fmod(Ring.Elapsed * Ring.SpinSpeed, 360.0f), 0.0f));
        }
        if (Ring.Light)
        {
            Ring.Light->SetIntensity(Ring.BaseLightIntensity * (1.0f - Alpha) * (1.0f - Alpha));
        }
    }
}

void AABFPDungeonActor::EnsureHitEffectPool(int32 PoolSize)
{
    if (!GetWorld() || !FallbackCubeMesh || !FallbackSphereMesh || !BaseShapeMat) return;
    while (ActiveHitEffects.Num() < PoolSize)
    {
        FABFPActiveHitEffect Slot;
        Slot.Root = NewObject<USceneComponent>(this);
        Slot.Root->SetupAttachment(SceneRoot);
        Slot.Root->RegisterComponent();

        Slot.PrimaryMat = UMaterialInstanceDynamic::Create(BaseShapeMat.Get(), this);
        Slot.AccentMat = UMaterialInstanceDynamic::Create(BaseShapeMat.Get(), this);

        auto MakeEffectPart = [this, &Slot](UStaticMesh* MeshAsset, UMaterialInstanceDynamic* Mat) -> UStaticMeshComponent*
        {
            UStaticMeshComponent* Comp = NewObject<UStaticMeshComponent>(this);
            Comp->SetupAttachment(Slot.Root);
            Comp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            Comp->SetGenerateOverlapEvents(false);
            Comp->SetCanEverAffectNavigation(false);
            Comp->SetCastShadow(false);
            Comp->SetStaticMesh(MeshAsset);
            if (Mat) Comp->SetMaterial(0, Mat);
            Comp->RegisterComponent();
            return Comp;
        };

        Slot.PrimaryMesh = MakeEffectPart(FallbackCubeMesh.Get(), Slot.PrimaryMat.Get());
        Slot.SecondaryMesh = MakeEffectPart(FallbackCubeMesh.Get(), Slot.AccentMat.Get());
        Slot.TertiaryMesh = MakeEffectPart(FallbackSphereMesh.Get(), Slot.AccentMat.Get());

        Slot.Light = NewObject<UPointLightComponent>(this);
        Slot.Light->SetupAttachment(Slot.Root);
        Slot.Light->SetMobility(EComponentMobility::Movable);
        Slot.Light->SetCastShadows(false);
        Slot.Light->SetUseInverseSquaredFalloff(false);
        Slot.Light->SetLightFalloffExponent(1.6f);
        Slot.Light->SetAttenuationRadius(640.0f);
        Slot.Light->SetIntensity(9.0f);
        Slot.Light->RegisterComponent();

        Slot.Root->SetVisibility(false, true);
        Slot.bActive = false;
        ActiveHitEffects.Add(MoveTemp(Slot));
    }
}

void AABFPDungeonActor::SpawnWeaponHitEffect(const FVector& HitPos, const FVector& AttackerPos,
    EABFPWeaponImpactStyle Style, bool bIsLethal)
{
    EnsureHitEffectPool(8);
    if (ActiveHitEffects.IsEmpty()) return;

    FABFPActiveHitEffect* Chosen = nullptr;
    for (FABFPActiveHitEffect& Slot : ActiveHitEffects)
    {
        if (!Slot.bActive) { Chosen = &Slot; break; }
    }
    if (!Chosen)
    {
        Chosen = &ActiveHitEffects[0];
        for (FABFPActiveHitEffect& Slot : ActiveHitEffects)
        {
            if (Slot.Elapsed > Chosen->Elapsed) Chosen = &Slot;
        }
    }

    FVector ToAttacker = AttackerPos - HitPos;
    ToAttacker.Z = 0.0f;
    const FRotator FacingRot = ToAttacker.IsNearlyZero() ? FRotator::ZeroRotator : ToAttacker.Rotation();
    const float Sign = ((HitSlashCounter++ & 1) == 0) ? 1.0f : -1.0f;
    const float SizeBoost = bIsLethal ? 1.48f : 1.0f;

    FLinearColor PrimaryCol(0.98f, 0.94f, 0.80f);
    FLinearColor AccentCol(1.00f, 0.68f, 0.22f);
    float Dur = bIsLethal ? 0.32f : 0.22f;
    float LightPower = bIsLethal ? 13.5f : 8.5f;

    switch (Style)
    {
        case EABFPWeaponImpactStyle::Slash:
            PrimaryCol = FLinearColor(0.96f, 0.98f, 1.00f);
            AccentCol = FLinearColor(1.00f, 0.78f, 0.30f);
            Dur = bIsLethal ? 0.30f : 0.20f;
            break;
        case EABFPWeaponImpactStyle::Pierce:
            PrimaryCol = FLinearColor(1.00f, 0.95f, 0.74f);
            AccentCol = FLinearColor(0.96f, 0.44f, 0.16f);
            Dur = bIsLethal ? 0.26f : 0.17f;
            break;
        case EABFPWeaponImpactStyle::Crush:
            PrimaryCol = FLinearColor(1.00f, 0.78f, 0.34f);
            AccentCol = FLinearColor(0.88f, 0.56f, 0.22f);
            Dur = bIsLethal ? 0.36f : 0.26f;
            LightPower = bIsLethal ? 15.0f : 10.5f;
            break;
        case EABFPWeaponImpactStyle::Cleave:
            PrimaryCol = FLinearColor(1.00f, 0.86f, 0.52f);
            AccentCol = FLinearColor(0.98f, 0.26f, 0.12f);
            Dur = bIsLethal ? 0.34f : 0.24f;
            LightPower = bIsLethal ? 15.0f : 10.5f;
            break;
        case EABFPWeaponImpactStyle::FireBrand:
            PrimaryCol = FLinearColor(1.00f, 0.42f, 0.06f);
            AccentCol = FLinearColor(1.00f, 0.88f, 0.22f);
            Dur = bIsLethal ? 0.38f : 0.28f;
            LightPower = bIsLethal ? 16.5f : 12.0f;
            break;
        case EABFPWeaponImpactStyle::ColdBrand:
            PrimaryCol = FLinearColor(0.42f, 0.92f, 1.00f);
            AccentCol = FLinearColor(0.88f, 0.98f, 1.00f);
            Dur = bIsLethal ? 0.36f : 0.26f;
            LightPower = bIsLethal ? 14.0f : 10.0f;
            break;
        case EABFPWeaponImpactStyle::ElecBrand:
            PrimaryCol = FLinearColor(0.76f, 0.94f, 1.00f);
            AccentCol = FLinearColor(0.32f, 0.62f, 1.00f);
            Dur = bIsLethal ? 0.28f : 0.18f;
            LightPower = bIsLethal ? 17.0f : 13.0f;
            break;
        case EABFPWeaponImpactStyle::AcidPois:
            PrimaryCol = FLinearColor(0.44f, 0.98f, 0.18f);
            AccentCol = FLinearColor(0.82f, 1.00f, 0.32f);
            Dur = bIsLethal ? 0.36f : 0.26f;
            LightPower = bIsLethal ? 13.5f : 9.5f;
            break;
        case EABFPWeaponImpactStyle::HolyArcane:
            PrimaryCol = FLinearColor(1.00f, 0.94f, 0.56f);
            AccentCol = FLinearColor(0.76f, 0.64f, 1.00f);
            Dur = bIsLethal ? 0.36f : 0.26f;
            LightPower = bIsLethal ? 15.5f : 11.5f;
            break;
    }

    /* Pull impact slightly toward the viewer so slashes read crisply in front of the creature torso. */
    const FVector ForwardOffset = ToAttacker.GetSafeNormal() * 44.0f;
    const FVector Anchor = HitPos + ForwardOffset;

    if (Chosen->PrimaryMat) Chosen->PrimaryMat->SetVectorParameterValue(TEXT("Color"), PrimaryCol);
    if (Chosen->AccentMat) Chosen->AccentMat->SetVectorParameterValue(TEXT("Color"), AccentCol);
    if (Chosen->Light)
    {
        Chosen->Light->SetLightColor(PrimaryCol);
        Chosen->Light->SetIntensity(LightPower);
    }

    if (Chosen->PrimaryMesh && Chosen->SecondaryMesh && Chosen->TertiaryMesh)
    {
        if (Style == EABFPWeaponImpactStyle::Crush || Style == EABFPWeaponImpactStyle::FireBrand || Style == EABFPWeaponImpactStyle::AcidPois)
        {
            Chosen->PrimaryMesh->SetStaticMesh(FallbackSphereMesh.Get());
            Chosen->SecondaryMesh->SetStaticMesh(FallbackCubeMesh.Get());
            Chosen->TertiaryMesh->SetStaticMesh(FallbackSphereMesh.Get());
        }
        else
        {
            Chosen->PrimaryMesh->SetStaticMesh(FallbackCubeMesh.Get());
            Chosen->SecondaryMesh->SetStaticMesh(FallbackCubeMesh.Get());
            Chosen->TertiaryMesh->SetStaticMesh(FallbackSphereMesh.Get());
        }
        Chosen->PrimaryMesh->SetRelativeLocation(FVector::ZeroVector);
        Chosen->SecondaryMesh->SetRelativeLocation(FVector::ZeroVector);
        Chosen->TertiaryMesh->SetRelativeLocation(FVector::ZeroVector);
        Chosen->PrimaryMesh->SetRelativeRotation(FRotator::ZeroRotator);
        Chosen->SecondaryMesh->SetRelativeRotation(FRotator::ZeroRotator);
        Chosen->TertiaryMesh->SetRelativeRotation(FRotator::ZeroRotator);
    }

    Chosen->Style = Style;
    Chosen->AnchorPos = Anchor;
    Chosen->ImpactRot = FacingRot;
    Chosen->Elapsed = 0.0f;
    Chosen->Duration = Dur;
    Chosen->BaseLightIntensity = LightPower;
    Chosen->SlashSign = Sign;
    Chosen->IntensityScale = SizeBoost;
    Chosen->bActive = true;

    if (Chosen->Root)
    {
        Chosen->Root->SetWorldLocation(Anchor);
        Chosen->Root->SetWorldRotation(FacingRot);
        Chosen->Root->SetWorldScale3D(FVector::OneVector);
        Chosen->Root->SetVisibility(true, true);
    }
}

void AABFPDungeonActor::TickActiveHitEffects(float DeltaSeconds)
{
    for (FABFPActiveHitEffect& Fx : ActiveHitEffects)
    {
        if (!Fx.bActive) continue;
        Fx.Elapsed += DeltaSeconds;
        const float Alpha = FMath::Clamp(Fx.Elapsed / FMath::Max(0.01f, Fx.Duration), 0.0f, 1.0f);
        if (Alpha >= 1.0f)
        {
            Fx.bActive = false;
            if (Fx.Root) Fx.Root->SetVisibility(false, true);
            continue;
        }

        const float EaseOut = 1.0f - (1.0f - Alpha) * (1.0f - Alpha);
        const float Taper = FMath::Clamp(1.0f - Alpha, 0.02f, 1.0f);
        const float S = Fx.IntensityScale;
        const float Dir = Fx.SlashSign;

        if (Fx.Light)
        {
            Fx.Light->SetIntensity(Fx.BaseLightIntensity * Taper * Taper);
        }

        if (!Fx.PrimaryMesh || !Fx.SecondaryMesh || !Fx.TertiaryMesh) continue;

        if (Fx.Style == EABFPWeaponImpactStyle::Slash)
        {
            /* Fast gleaming diagonal sword slash sweeping across the target + twin flying spark streaks. */
            const float ArcLen = FMath::Lerp(0.35f, 2.25f, EaseOut) * S;
            const float ArcThin = FMath::Lerp(0.14f, 0.015f, Alpha) * S;
            const float SweepY = FMath::Lerp(-24.0f * Dir, 26.0f * Dir, EaseOut) * S;
            const float SweepZ = FMath::Lerp(22.0f, -22.0f, EaseOut) * S;
            Fx.PrimaryMesh->SetRelativeLocation(FVector(0.0f, SweepY, SweepZ));
            Fx.PrimaryMesh->SetRelativeRotation(FRotator(0.0f, 0.0f, 38.0f * Dir));
            Fx.PrimaryMesh->SetRelativeScale3D(FVector(0.04f, ArcLen, ArcThin));

            Fx.SecondaryMesh->SetRelativeLocation(FVector(4.0f, SweepY * 1.35f, SweepZ * 1.15f + 10.0f));
            Fx.SecondaryMesh->SetRelativeRotation(FRotator(0.0f, 0.0f, 24.0f * Dir));
            Fx.SecondaryMesh->SetRelativeScale3D(FVector(0.03f, ArcLen * 0.58f, ArcThin * 0.65f));

            const float CoreS = FMath::Lerp(0.32f, 0.04f, Alpha) * S;
            Fx.TertiaryMesh->SetRelativeLocation(FVector(0.0f, 0.0f, 0.0f));
            Fx.TertiaryMesh->SetRelativeScale3D(FVector(CoreS));
        }
        else if (Fx.Style == EABFPWeaponImpactStyle::Cleave)
        {
            /* Brutal X-cross heavy axe cleave tearing across both diagonals + heavy impact burst. */
            const float Len = FMath::Lerp(0.45f, 2.45f, EaseOut) * S;
            const float Thick = FMath::Lerp(0.22f, 0.02f, Alpha) * S;
            Fx.PrimaryMesh->SetRelativeLocation(FVector(0.0f, 0.0f, 0.0f));
            Fx.PrimaryMesh->SetRelativeRotation(FRotator(0.0f, 0.0f, 44.0f));
            Fx.PrimaryMesh->SetRelativeScale3D(FVector(0.06f, Len, Thick));

            Fx.SecondaryMesh->SetRelativeLocation(FVector(3.0f, 0.0f, 0.0f));
            Fx.SecondaryMesh->SetRelativeRotation(FRotator(0.0f, 0.0f, -44.0f));
            Fx.SecondaryMesh->SetRelativeScale3D(FVector(0.06f, Len * 0.90f, Thick * 0.90f));

            const float Burst = FMath::Lerp(0.25f, 0.92f, FMath::Sin(Alpha * PI * 0.65f)) * S * Taper;
            Fx.TertiaryMesh->SetRelativeLocation(FVector(-6.0f, 0.0f, 0.0f));
            Fx.TertiaryMesh->SetRelativeScale3D(FVector(Burst));
        }
        else if (Fx.Style == EABFPWeaponImpactStyle::Pierce)
        {
            /* Razor-sharp forward thrust lance punching straight along impact axis + starburst sparks. */
            const float ThrustX = FMath::Lerp(28.0f, -38.0f, EaseOut) * S;
            const float LanceLen = FMath::Lerp(0.55f, 2.15f, EaseOut) * S;
            const float LanceThin = FMath::Lerp(0.12f, 0.014f, Alpha) * S;
            Fx.PrimaryMesh->SetRelativeLocation(FVector(ThrustX, 0.0f, 0.0f));
            Fx.PrimaryMesh->SetRelativeRotation(FRotator::ZeroRotator);
            Fx.PrimaryMesh->SetRelativeScale3D(FVector(LanceLen, LanceThin, LanceThin));

            const float CrossW = FMath::Lerp(0.18f, 1.05f, EaseOut) * S;
            Fx.SecondaryMesh->SetRelativeLocation(FVector(4.0f, 0.0f, 0.0f));
            Fx.SecondaryMesh->SetRelativeRotation(FRotator(0.0f, 0.0f, Alpha * 140.0f * Dir));
            Fx.SecondaryMesh->SetRelativeScale3D(FVector(0.03f, CrossW, LanceThin * 0.8f));

            const float FlashS = FMath::Lerp(0.42f, 0.03f, Alpha) * S;
            Fx.TertiaryMesh->SetRelativeLocation(FVector(6.0f, 0.0f, 0.0f));
            Fx.TertiaryMesh->SetRelativeScale3D(FVector(FlashS));
        }
        else if (Fx.Style == EABFPWeaponImpactStyle::Crush)
        {
            /* Heavy blunt shockwave disc expanding outward + dense kinetic core flash. */
            const float Disc = FMath::Lerp(0.32f, 1.85f, EaseOut) * S;
            const float DiscThin = FMath::Lerp(0.20f, 0.018f, Alpha) * S;
            Fx.PrimaryMesh->SetRelativeLocation(FVector(0.0f, 0.0f, 0.0f));
            Fx.PrimaryMesh->SetRelativeRotation(FRotator::ZeroRotator);
            Fx.PrimaryMesh->SetRelativeScale3D(FVector(DiscThin, Disc, Disc));

            const float DebrisSpread = FMath::Lerp(8.0f, 72.0f, EaseOut) * S;
            Fx.SecondaryMesh->SetRelativeLocation(FVector(6.0f, DebrisSpread * Dir, 24.0f * EaseOut - 34.0f * Alpha * Alpha));
            Fx.SecondaryMesh->SetRelativeRotation(FRotator(Alpha * 240.0f, Alpha * 180.0f, 0.0f));
            Fx.SecondaryMesh->SetRelativeScale3D(FVector(0.16f * Taper * S));

            Fx.TertiaryMesh->SetRelativeLocation(FVector(4.0f, -DebrisSpread * 0.85f * Dir, 18.0f * EaseOut - 30.0f * Alpha * Alpha));
            Fx.TertiaryMesh->SetRelativeScale3D(FVector(0.22f * Taper * S));
        }
        else if (Fx.Style == EABFPWeaponImpactStyle::FireBrand || Fx.Style == EABFPWeaponImpactStyle::AcidPois)
        {
            /* Fiery explosion / caustic splash: expanding fiery sphere + rising secondary plume + diagonal slash spark. */
            const float Expl = FMath::Lerp(0.28f, 1.45f, FMath::Sin(Alpha * PI * 0.65f)) * S;
            Fx.PrimaryMesh->SetRelativeLocation(FVector(0.0f, 0.0f, EaseOut * 16.0f));
            Fx.PrimaryMesh->SetRelativeScale3D(FVector(Expl * Taper + 0.05f));

            const float FlareLen = FMath::Lerp(0.4f, 1.9f, EaseOut) * S;
            Fx.SecondaryMesh->SetRelativeLocation(FVector(6.0f, 0.0f, EaseOut * 22.0f));
            Fx.SecondaryMesh->SetRelativeRotation(FRotator(0.0f, 0.0f, 36.0f * Dir + Alpha * 40.0f * Dir));
            Fx.SecondaryMesh->SetRelativeScale3D(FVector(0.06f, FlareLen, 0.14f * Taper * S));

            Fx.TertiaryMesh->SetRelativeLocation(FVector(-6.0f, 28.0f * Dir * EaseOut, 36.0f * EaseOut));
            Fx.TertiaryMesh->SetRelativeScale3D(FVector(0.55f * Taper * S));
        }
        else if (Fx.Style == EABFPWeaponImpactStyle::ColdBrand || Fx.Style == EABFPWeaponImpactStyle::HolyArcane)
        {
            /* Crystalline ice starburst / radiant holy cross spinning crisp facets outward. */
            const float StarLen = FMath::Lerp(0.35f, 2.10f, EaseOut) * S;
            const float StarThin = FMath::Lerp(0.15f, 0.02f, Alpha) * S;
            const float Spin = Alpha * 65.0f * Dir;
            Fx.PrimaryMesh->SetRelativeLocation(FVector::ZeroVector);
            Fx.PrimaryMesh->SetRelativeRotation(FRotator(0.0f, 0.0f, Spin));
            Fx.PrimaryMesh->SetRelativeScale3D(FVector(0.05f, StarLen, StarThin));

            Fx.SecondaryMesh->SetRelativeLocation(FVector(2.0f, 0.0f, 0.0f));
            Fx.SecondaryMesh->SetRelativeRotation(FRotator(0.0f, 0.0f, Spin + 90.0f));
            Fx.SecondaryMesh->SetRelativeScale3D(FVector(0.05f, StarLen, StarThin));

            const float Halo = FMath::Lerp(0.24f, 0.95f, EaseOut) * Taper * S;
            Fx.TertiaryMesh->SetRelativeLocation(FVector::ZeroVector);
            Fx.TertiaryMesh->SetRelativeScale3D(FVector(Halo));
        }
        else /* ElecBrand */
        {
            /* Jagged high-energy lightning bolt zigzag cracking across the target. */
            const float BoltLen = FMath::Lerp(0.65f, 2.35f, EaseOut) * S;
            const float Jitter = FMath::Sin(Fx.Elapsed * 140.0f) * 8.0f;
            Fx.PrimaryMesh->SetRelativeLocation(FVector(0.0f, Jitter, 16.0f));
            Fx.PrimaryMesh->SetRelativeRotation(FRotator(0.0f, 0.0f, 58.0f * Dir));
            Fx.PrimaryMesh->SetRelativeScale3D(FVector(0.05f, BoltLen * 0.72f, 0.09f * Taper * S));

            Fx.SecondaryMesh->SetRelativeLocation(FVector(2.0f, -Jitter, -18.0f));
            Fx.SecondaryMesh->SetRelativeRotation(FRotator(0.0f, 0.0f, -52.0f * Dir));
            Fx.SecondaryMesh->SetRelativeScale3D(FVector(0.05f, BoltLen * 0.72f, 0.09f * Taper * S));

            Fx.TertiaryMesh->SetRelativeLocation(FVector(0.0f, 0.0f, 0.0f));
            Fx.TertiaryMesh->SetRelativeScale3D(FVector(0.58f * Taper * S));
        }
    }
}

void AABFPDungeonActor::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    FlickerElapsed += DeltaSeconds;
    TickActiveProjectiles(DeltaSeconds);
    TickActiveSpellRings(DeltaSeconds);
    TickActiveHitEffects(DeltaSeconds);

    if (bTargetRingVisible && TargetRingMesh)
    {
        TargetRingElapsed += DeltaSeconds;
        const float Pulse = 1.0f + FMath::Sin(TargetRingElapsed * 4.4f) * 0.055f;
        TargetRingMesh->SetWorldRotation(FRotator(0.0f, FMath::Fmod(TargetRingElapsed * 38.0f, 360.0f), 0.0f));
        TargetRingMesh->SetWorldScale3D(FVector(Pulse, Pulse, 1.0f));
    }

    if (LastDepth <= 0) return;
    FlickerUpdateAccum += DeltaSeconds;
    if (FlickerUpdateAccum < 0.066f) return;
    FlickerUpdateAccum = 0.0f;

    const float DefaultBaseIntensity = VisualCatalog ? FMath::Clamp(VisualCatalog->RoomTorchIntensity, 0.5f, 25.0f) : 5.5f;
    for (int32 Idx = 0; Idx < RoomLights.Num(); ++Idx)
    {
        UPointLightComponent* Light = RoomLights[Idx];
        if (!Light || !Light->IsVisible()) continue;
        const float BaseIntensity = RoomLightBaseIntensities.IsValidIndex(Idx)
            ? RoomLightBaseIntensities[Idx] : DefaultBaseIntensity;
        const float Phase = RoomLightPhases.IsValidIndex(Idx) ? RoomLightPhases[Idx] : 0.0f;
        const float Flicker = 1.0f +
            FMath::Sin(FlickerElapsed * 7.3f + Phase) * 0.06f +
            FMath::Sin(FlickerElapsed * 13.7f + Phase * 2.1f) * 0.035f;
        Light->SetIntensity(BaseIntensity * Flicker);
    }
}

void AABFPDungeonActor::ApplySnapshot(const FABFPSnapshot& Snapshot)
{
    if (Snapshot.Birth.bActive && Snapshot.Cells.IsEmpty())
    {
        for (auto& Pair : SpawnedEntities)
        {
            if (IsValid(Pair.Value.Get())) Pair.Value->Destroy();
        }
        SpawnedEntities.Empty();
        LastMonsterGrids.Empty();
        LastMonsterFacings.Empty();
        MonsterMovingAway.Empty();
        for (FABFPActiveSpellRing& Ring : ActiveSpellRings)
        {
            Ring.bActive = false;
            if (Ring.Root) Ring.Root->SetVisibility(false, true);
        }
        for (FABFPActiveHitEffect& Fx : ActiveHitEffects)
        {
            Fx.bActive = false;
            if (Fx.Root) Fx.Root->SetVisibility(false, true);
        }
        for (UTextRenderComponent* SignComp : ShopSignPool)
        {
            if (SignComp) SignComp->SetVisibility(false);
        }
        KnownShopNames.Empty();
        LastDepth = INDEX_NONE;
        bHasBuiltTerrainOnce = false;
        return;
    }

    if (LastDepth != Snapshot.DungeonDepth)
    {
        const bool bChangedLevels = (LastDepth != INDEX_NONE);
        for (auto& Pair : SpawnedEntities)
        {
            if (IsValid(Pair.Value.Get())) Pair.Value->Destroy();
        }
        SpawnedEntities.Empty();
        LastMonsterGrids.Empty();
        LastMonsterFacings.Empty();
        MonsterMovingAway.Empty();
        KnownShopNames.Empty();
        for (UTextRenderComponent* SignComp : ShopSignPool)
        {
            if (SignComp) SignComp->SetVisibility(false);
        }
        LastDepth = Snapshot.DungeonDepth;
        bHasBuiltTerrainOnce = false;
        if (bChangedLevels && VisualCatalog && VisualCatalog->StairsSound)
        {
            UGameplayStatics::PlaySound2D(this, VisualCatalog->StairsSound);
        }
    }

    bool bShopNamesChanged = false;
    for (const FABFPShopSign& SignInfo : Snapshot.ShopSigns)
    {
        if (SignInfo.Name.IsEmpty()) continue;
        const FIntPoint ShopPt(SignInfo.X, SignInfo.Y);
        if (const FString* ExistingName = KnownShopNames.Find(ShopPt))
        {
            if (*ExistingName != SignInfo.Name)
            {
                KnownShopNames.Add(ShopPt, SignInfo.Name);
                bShopNamesChanged = true;
            }
        }
        else
        {
            KnownShopNames.Add(ShopPt, SignInfo.Name);
            bShopNamesChanged = true;
        }
    }
    if (Snapshot.Shop.bActive && !Snapshot.Shop.Name.IsEmpty())
    {
        const FIntPoint PlayerShopPt(Snapshot.PlayerX, Snapshot.PlayerY);
        const FString* ExistingName = KnownShopNames.Find(PlayerShopPt);
        if (!ExistingName || *ExistingName != Snapshot.Shop.Name)
        {
            KnownShopNames.Add(PlayerShopPt, Snapshot.Shop.Name);
            bShopNamesChanged = true;
        }
    }

    ApplyTerrainVisualsForDepth(Snapshot.DungeonDepth);

    if (TownGroundSkirt && Snapshot.DungeonDepth == 0)
    {
        const FVector PlayerTile = GridToWorld(Snapshot.PlayerX, Snapshot.PlayerY);
        TownGroundSkirt->SetRelativeLocation(FVector(PlayerTile.X, PlayerTile.Y, -9.0f));
    }

    TSet<FIntPoint> MonsterOccupiedCells;
    for (const FABFPEntity& EntCheck : Snapshot.Entities)
    {
        if (EntCheck.Type == EABFPEntityType::Monster)
        {
            MonsterOccupiedCells.Add(FIntPoint(EntCheck.X, EntCheck.Y));
        }
    }

    /* Hash terrain layout (depth + all cell coordinates/types/visibility/lighting).
       When only monsters/items move on known floor tiles, the terrain signature is identical —
       skip tearing down and rebuilding 1,500+ ISM instances! Only include monster occupancy on
       Unknown tiles so DarknessShroud immediately opens/closes around fleeing monsters. */
    uint64 TerrainSignature = static_cast<uint64>(Snapshot.DungeonDepth) * 0x9E3779B97F4A7C15ULL ^
        static_cast<uint64>(Snapshot.Cells.Num()) ^
        (static_cast<uint64>(static_cast<uint32>(Snapshot.PlayerX)) << 24) ^
        (static_cast<uint64>(static_cast<uint32>(Snapshot.PlayerY)) << 8);
    for (const FABFPCell& Cell : Snapshot.Cells)
    {
        const bool bUnknownHasMonster = (Cell.Terrain == EABFPTerrain::Unknown) &&
            (Cell.bOccupiedByMonster || MonsterOccupiedCells.Contains(FIntPoint(Cell.X, Cell.Y)));
        const uint64 Packed =
            (static_cast<uint64>(static_cast<uint32>(Cell.X)) << 32) ^
            (static_cast<uint64>(static_cast<uint32>(Cell.Y)) << 16) ^
            (static_cast<uint64>(Cell.Terrain) << 4) ^
            (bUnknownHasMonster ? 4ULL : 0ULL) ^
            (Cell.bVisible ? 2ULL : 0ULL) ^
            (Cell.bLit ? 1ULL : 0ULL);
        TerrainSignature ^= Packed + 0x9E3779B97F4A7C15ULL + (TerrainSignature << 6) + (TerrainSignature >> 2);
    }

    const bool bTerrainChanged = !bHasBuiltTerrainOnce || (TerrainSignature != LastTerrainSignature) || bShopNamesChanged;
    if (bTerrainChanged)
    {
        LastTerrainSignature = TerrainSignature;
        bHasBuiltTerrainOnce = true;

    /* Collect all instance transforms per ISMC on the CPU first, then commit each non-empty
       (or previously non-empty) component with ONE ClearInstances + ONE batched AddInstances()
       call. This avoids ~1,500 per-instance RenderState/GPU-Scene updates per turn! */
    TMap<UInstancedStaticMeshComponent*, TArray<FTransform>> PendingBatches;
    auto QueueInstance = [&PendingBatches](UInstancedStaticMeshComponent* Comp, const FTransform& Xform)
    {
        if (Comp)
        {
            PendingBatches.FindOrAdd(Comp).Add(Xform);
        }
    };

    TMap<FIntPoint, const FABFPCell*> CellMap;
    CellMap.Reserve(Snapshot.Cells.Num());
    for (const FABFPCell& Cell : Snapshot.Cells)
    {
        CellMap.Add(FIntPoint(Cell.X, Cell.Y), &Cell);
    }

    if (bLightFieldShaderActive)
    {
        UpdateLightFieldTexture(Snapshot, CellMap, MonsterOccupiedCells);
    }

    auto IsWallAt = [&CellMap](int32 X, int32 Y) -> bool
    {
        const FABFPCell* const* Found = CellMap.Find(FIntPoint(X, Y));
        return Found && IsWallLike(*Found);
    };

    /* Compute portal yaw so jambs span between opposite walls (works for both 2-wall corridors and 3-wall shop alcoves). */
    auto ComputePortalYaw = [&IsWallAt](int32 X, int32 Y) -> float
    {
        const bool bN = IsWallAt(X, Y - 1);
        const bool bS = IsWallAt(X, Y + 1);
        const bool bW = IsWallAt(X - 1, Y);
        const bool bE = IsWallAt(X + 1, Y);
        const bool bPairNS = bN && bS;
        const bool bPairEW = bW && bE;
        if (bPairNS && !bPairEW) return 90.0f;
        if (bPairEW && !bPairNS) return 0.0f;
        if ((bN || bS) && !(bW || bE)) return 90.0f;
        return 0.0f;
    };

    /* Compute stair entrance yaw so steps face an open walkable neighbor (preferring a back wall behind them). */
    auto ComputeStairEntranceYaw = [&CellMap, &IsWallAt](int32 X, int32 Y) -> float
    {
        static const FIntPoint Dirs[4] = {
            FIntPoint(1, 0), FIntPoint(0, 1), FIntPoint(-1, 0), FIntPoint(0, -1)
        };
        static const float Yaws[4] = { 0.0f, 90.0f, 180.0f, -90.0f };

        auto IsOpenFloorAt = [&CellMap](int32 NX, int32 NY) -> bool
        {
            const FABFPCell* const* Found = CellMap.Find(FIntPoint(NX, NY));
            if (!Found || !*Found) return false;
            const EABFPTerrain T = (*Found)->Terrain;
            return T == EABFPTerrain::Floor || T == EABFPTerrain::DoorOpen ||
                T == EABFPTerrain::Door || T == EABFPTerrain::DoorBroken ||
                T == EABFPTerrain::Shop || T == EABFPTerrain::Trap;
        };

        /* First pass: open neighbor with a wall directly opposite (ideal for 3-wall alcoves & room edges). */
        for (int32 i = 0; i < 4; ++i)
        {
            if (IsOpenFloorAt(X + Dirs[i].X, Y + Dirs[i].Y) &&
                IsWallAt(X - Dirs[i].X, Y - Dirs[i].Y))
            {
                return Yaws[i];
            }
        }
        /* Second pass: any open neighbor. */
        for (int32 i = 0; i < 4; ++i)
        {
            if (IsOpenFloorAt(X + Dirs[i].X, Y + Dirs[i].Y))
            {
                return Yaws[i];
            }
        }
        return 90.0f;
    };

    /* Compute outward street-facing yaw for Town shop entrances (local +X points into the street).
       Works in both daytime and night-time Town even when the street tile in front is Unknown. */
    auto ComputeShopFacingYaw = [&CellMap, &IsWallAt](int32 X, int32 Y) -> float
    {
        static const FIntPoint Dirs[4] = {
            FIntPoint(1, 0), FIntPoint(0, 1), FIntPoint(-1, 0), FIntPoint(0, -1)
        };
        static const float Yaws[4] = { 0.0f, 90.0f, 180.0f, -90.0f };

        auto IsStreetPassable = [&CellMap](int32 NX, int32 NY) -> bool
        {
            const FABFPCell* const* Found = CellMap.Find(FIntPoint(NX, NY));
            if (!Found || !*Found) return false;
            const EABFPTerrain T = (*Found)->Terrain;
            return T == EABFPTerrain::Floor || T == EABFPTerrain::StairsUp ||
                T == EABFPTerrain::StairsDown || T == EABFPTerrain::Trap ||
                T == EABFPTerrain::Rubble;
        };

        /* Pass 1: Known open street in front AND solid building wall directly behind. */
        for (int32 i = 0; i < 4; ++i)
        {
            if (IsStreetPassable(X + Dirs[i].X, Y + Dirs[i].Y) &&
                IsWallAt(X - Dirs[i].X, Y - Dirs[i].Y))
            {
                return Yaws[i];
            }
        }
        /* Pass 2: Night-time Town where the street in front is Unknown, but building wall is behind. */
        for (int32 i = 0; i < 4; ++i)
        {
            if (!IsWallAt(X + Dirs[i].X, Y + Dirs[i].Y) &&
                IsWallAt(X - Dirs[i].X, Y - Dirs[i].Y))
            {
                return Yaws[i];
            }
        }
        /* Pass 3: Any known street neighbor. */
        for (int32 i = 0; i < 4; ++i)
        {
            if (IsStreetPassable(X + Dirs[i].X, Y + Dirs[i].Y))
            {
                return Yaws[i];
            }
        }
        return 90.0f;
    };

    struct FPendingShopSign
    {
        FVector Location;
        FRotator Rotation;
        FString Label;
    };
    TArray<FPendingShopSign> PendingShopSigns;

    const FABFPTerrainVisualSet* TerrainSet = VisualCatalog ?
        &VisualCatalog->GetTerrainSetForDepth(Snapshot.DungeonDepth) : nullptr;
    const bool bShouldBuildCeilings = (Snapshot.DungeonDepth > 0) &&
        (!VisualCatalog || VisualCatalog->bBuildCeilings);
    const float CellScaleXY = CellSize / 100.0f;
    const float WallScaleZ = WallHeight / 100.0f;

    auto IsOpenPassableAt = [&CellMap](int32 NX, int32 NY) -> bool
    {
        const FABFPCell* const* Found = CellMap.Find(FIntPoint(NX, NY));
        if (!Found || !*Found) return false;
        const EABFPTerrain T = (*Found)->Terrain;
        return T != EABFPTerrain::Unknown && T != EABFPTerrain::Wall && T != EABFPTerrain::Vein;
    };

    /* Classify Room Interior vs Narrow 1-Tile Corridors so every room uses ONE cohesive,
       aligned floor & wall stone style without random per-tile patchwork hashing. */
    auto IsRoomChamberTile = [&CellMap](int32 NX, int32 NY) -> bool
    {
        const FABFPCell* const* Found = CellMap.Find(FIntPoint(NX, NY));
        if (!Found || !*Found) return false;
        const EABFPTerrain T = (*Found)->Terrain;
        return T == EABFPTerrain::Floor || T == EABFPTerrain::Trap ||
            T == EABFPTerrain::Rubble || T == EABFPTerrain::StairsUp ||
            T == EABFPTerrain::StairsDown;
    };

    TSet<FIntPoint> RoomFloorCells;
    RoomFloorCells.Reserve(Snapshot.Cells.Num() / 2);
    for (const FABFPCell& CellCheck : Snapshot.Cells)
    {
        if (!IsRoomChamberTile(CellCheck.X, CellCheck.Y)) continue;
        /* A cell belongs to a room whenever any 2x2 block touching it is open chamber space. */
        bool bIn2x2Room = false;
        for (int32 OY = -1; OY <= 0 && !bIn2x2Room; ++OY)
        {
            for (int32 OX = -1; OX <= 0 && !bIn2x2Room; ++OX)
            {
                const int32 BX = CellCheck.X + OX;
                const int32 BY = CellCheck.Y + OY;
                if (IsRoomChamberTile(BX, BY) &&
                    IsRoomChamberTile(BX + 1, BY) &&
                    IsRoomChamberTile(BX, BY + 1) &&
                    IsRoomChamberTile(BX + 1, BY + 1))
                {
                    bIn2x2Room = true;
                }
            }
        }
        if (bIn2x2Room)
        {
            RoomFloorCells.Add(FIntPoint(CellCheck.X, CellCheck.Y));
        }
    }

    /* Promote partially-explored room frontier tiles (adjacent to a room cell and NOT pinched
       between parallel corridor walls) so FOV edges inside a room never flicker tile style. */
    TArray<FIntPoint> FrontierPromotions;
    for (const FABFPCell& CellCheck : Snapshot.Cells)
    {
        if (!IsRoomChamberTile(CellCheck.X, CellCheck.Y)) continue;
        const FIntPoint Pt(CellCheck.X, CellCheck.Y);
        if (RoomFloorCells.Contains(Pt)) continue;
        const bool bPinchedNS = IsWallAt(CellCheck.X, CellCheck.Y - 1) && IsWallAt(CellCheck.X, CellCheck.Y + 1);
        const bool bPinchedEW = IsWallAt(CellCheck.X - 1, CellCheck.Y) && IsWallAt(CellCheck.X + 1, CellCheck.Y);
        if (bPinchedNS || bPinchedEW) continue;

        const bool bAdjRoom =
            RoomFloorCells.Contains(FIntPoint(CellCheck.X - 1, CellCheck.Y)) ||
            RoomFloorCells.Contains(FIntPoint(CellCheck.X + 1, CellCheck.Y)) ||
            RoomFloorCells.Contains(FIntPoint(CellCheck.X, CellCheck.Y - 1)) ||
            RoomFloorCells.Contains(FIntPoint(CellCheck.X, CellCheck.Y + 1));
        if (!bAdjRoom) continue;

        bool bTouchesUnseen = false;
        for (int32 DY = -1; DY <= 1 && !bTouchesUnseen; ++DY)
        {
            for (int32 DX = -1; DX <= 1 && !bTouchesUnseen; ++DX)
            {
                if (DX == 0 && DY == 0) continue;
                const FABFPCell* const* NFound = CellMap.Find(FIntPoint(CellCheck.X + DX, CellCheck.Y + DY));
                if (!NFound || !*NFound || (*NFound)->Terrain == EABFPTerrain::Unknown)
                {
                    bTouchesUnseen = true;
                }
            }
        }
        if (bTouchesUnseen)
        {
            FrontierPromotions.Add(Pt);
        }
    }
    for (const FIntPoint& PromotedPt : FrontierPromotions)
    {
        RoomFloorCells.Add(PromotedPt);
    }

    auto IsAdjacentToRoom = [&RoomFloorCells, &CellMap](int32 NX, int32 NY) -> bool
    {
        for (int32 DY = -1; DY <= 1; ++DY)
        {
            for (int32 DX = -1; DX <= 1; ++DX)
            {
                if (DX == 0 && DY == 0) continue;
                const FIntPoint NPt(NX + DX, NY + DY);
                if (RoomFloorCells.Contains(NPt)) return true;
                if (DX == 0 || DY == 0)
                {
                    const FABFPCell* const* NFound = CellMap.Find(NPt);
                    if (NFound && *NFound && ((*NFound)->Terrain == EABFPTerrain::Door ||
                        (*NFound)->Terrain == EABFPTerrain::DoorOpen ||
                        (*NFound)->Terrain == EABFPTerrain::DoorBroken ||
                        (*NFound)->Terrain == EABFPTerrain::Shop))
                    {
                        return true;
                    }
                }
            }
        }
        return false;
    };

    auto EmitFloorAndCeiling = [&](const FABFPCell& TargetCell, const FVector& TargetTile, uint32 /*TargetHash*/, bool bSkipFloor)
    {
        const FIntPoint TargetPt(TargetCell.X, TargetCell.Y);
        const bool bIsThreshold = (TargetCell.Terrain == EABFPTerrain::Door ||
            TargetCell.Terrain == EABFPTerrain::DoorOpen ||
            TargetCell.Terrain == EABFPTerrain::DoorBroken ||
            TargetCell.Terrain == EABFPTerrain::Shop ||
            TargetCell.Terrain == EABFPTerrain::StairsUp ||
            TargetCell.Terrain == EABFPTerrain::StairsDown);
        const bool bIsPinchWallFloor = (TargetCell.Terrain == EABFPTerrain::Wall || TargetCell.Terrain == EABFPTerrain::Vein);
        const bool bIsRoomStyle = (Snapshot.DungeonDepth == 0) || bIsThreshold ||
            RoomFloorCells.Contains(TargetPt) ||
            (bIsPinchWallFloor && IsAdjacentToRoom(TargetCell.X, TargetCell.Y));
        /* Only switch away from primary room stone when architecturally warranted:
           narrow 1-tile rough-hewn tunnels or collapsed rubble piles. */
        const bool bUseSecondaryFloor = (!bIsRoomStyle || TargetCell.Terrain == EABFPTerrain::Rubble);

        if (!bSkipFloor)
        {
            const bool bUsePrimaryFloor = bLightFieldShaderActive || TargetCell.bVisible;
            const TArray<FABFPMeshPoolEntry>& FloorPool =
                bUsePrimaryFloor ? CustomFloorPools : CustomRememberedFloorPools;
            if (FloorPool.Num() > 0)
            {
                const int32 FloorIdx = (bUseSecondaryFloor && FloorPool.Num() > 1) ? 1 : 0;
                const FABFPMeshPoolEntry& Pick = FloorPool[FloorIdx];
                if (Pick.Component)
                {
                    /* Consistent aligned orientation across tiles eliminates artificial patchwork seams. */
                    QueueInstance(Pick.Component, ComposePoolTransform(TargetTile, FRotator::ZeroRotator, Pick));
                }
            }
            else
            {
                UInstancedStaticMeshComponent* FloorLayer = TargetCell.bVisible ? Floors : RememberedFloors;
                QueueInstance(FloorLayer, FTransform(FRotator::ZeroRotator,
                    TargetTile - FVector(0.0f, 0.0f, 6.0f),
                    FVector(CellScaleXY, CellScaleXY, 0.12f)));
            }
        }

        if (bShouldBuildCeilings)
        {
            if (CustomCeilingPools.Num() > 0)
            {
                const int32 CeilIdx = (!bIsRoomStyle && CustomCeilingPools.Num() > 1) ? 1 : 0;
                const FABFPMeshPoolEntry& Pick = CustomCeilingPools[CeilIdx];
                if (Pick.Component)
                {
                    QueueInstance(Pick.Component, ComposePoolTransform(
                        TargetTile + FVector(0.0f, 0.0f, WallHeight), FRotator::ZeroRotator, Pick));
                }
            }
            else
            {
                UInstancedStaticMeshComponent* CeilingLayer = TargetCell.bVisible ? Ceilings : RememberedCeilings;
                QueueInstance(CeilingLayer, FTransform(FRotator::ZeroRotator,
                    TargetTile + FVector(0.0f, 0.0f, WallHeight + 6.0f),
                    FVector(CellScaleXY, CellScaleXY, 0.12f)));
            }
        }
    };

    for (const FABFPCell& Cell : Snapshot.Cells)
    {
        if (Cell.Terrain == EABFPTerrain::Unknown)
        {
            if (Snapshot.DungeonDepth == 0)
            {
                /* In outdoor Town (especially at night or unexplored courtyards), keep continuous
                   shaded cobblestone ground beneath Unknown cells so white sky void never shows
                   through the floor in front of distant Town walls. */
                EmitFloorAndCeiling(Cell, GridToWorld(Cell.X, Cell.Y),
                    DeterministicCellHash(Cell.X, Cell.Y, 0), false);
            }
            continue;
        }

        const FVector Tile = GridToWorld(Cell.X, Cell.Y);
        const uint32 CellHash = DeterministicCellHash(Cell.X, Cell.Y, Snapshot.DungeonDepth);

        if (Cell.Terrain == EABFPTerrain::Wall || Cell.Terrain == EABFPTerrain::Vein)
        {
            const bool bIsVein = (Cell.Terrain == EABFPTerrain::Vein);
            const bool bUsePrimaryWall = bLightFieldShaderActive || Cell.bVisible;
            const TArray<FABFPMeshPoolEntry>& Pool =
                (bIsVein && bUsePrimaryWall && CustomVeinPools.Num() > 0) ? CustomVeinPools :
                (bIsVein && !bUsePrimaryWall && CustomRememberedVeinPools.Num() > 0) ? CustomRememberedVeinPools :
                (bUsePrimaryWall ? CustomWallPools : CustomRememberedWallPools);

            const bool bOpenW = IsOpenPassableAt(Cell.X - 1, Cell.Y);
            const bool bOpenE = IsOpenPassableAt(Cell.X + 1, Cell.Y);
            const bool bOpenN = IsOpenPassableAt(Cell.X, Cell.Y - 1);
            const bool bOpenS = IsOpenPassableAt(Cell.X, Cell.Y + 1);
            const bool bPinchNW = bOpenW && bOpenN && IsWallAt(Cell.X - 1, Cell.Y - 1);
            const bool bPinchNE = bOpenE && bOpenN && IsWallAt(Cell.X + 1, Cell.Y - 1);
            const bool bPinchSW = bOpenW && bOpenS && IsWallAt(Cell.X - 1, Cell.Y + 1);
            const bool bPinchSE = bOpenE && bOpenS && IsWallAt(Cell.X + 1, Cell.Y + 1);
            const bool bAnyPinch = bPinchNW || bPinchNE || bPinchSW || bPinchSE;

            UInstancedStaticMeshComponent* WallTargetComp = nullptr;
            const FABFPMeshPoolEntry* WallPick = nullptr;
            if (Pool.Num() > 0)
            {
                /* Coherent masonry: rooms use uniform dressed ashlar (0); pure corridors use tunnel brick (1). */
                const bool bRoomWall = bIsVein || (Snapshot.DungeonDepth == 0) || IsAdjacentToRoom(Cell.X, Cell.Y);
                const int32 WallIdx = (!bRoomWall && Pool.Num() > 1) ? 1 : 0;
                WallPick = &Pool[WallIdx];
                WallTargetComp = WallPick->Component;
            }
            else
            {
                WallTargetComp = bIsVein
                    ? (Cell.bVisible ? Veins : RememberedVeins)
                    : (Cell.bVisible ? Walls : RememberedWalls);
            }

            if (WallTargetComp)
            {
                if (!bAnyPinch)
                {
                    if (WallPick)
                    {
                        QueueInstance(WallTargetComp, ComposePoolTransform(Tile, FRotator::ZeroRotator, *WallPick));
                    }
                    else
                    {
                        QueueInstance(WallTargetComp, FTransform(FRotator::ZeroRotator,
                            Tile + FVector(0.0f, 0.0f, WallHeight * 0.5f),
                            FVector(CellScaleXY, CellScaleXY, WallScaleZ)));
                    }
                }
                else
                {
                    EmitFloorAndCeiling(Cell, Tile, CellHash, false);

                    const float Half = CellSize * 0.5f;
                    const float Notch = CellSize * 0.2875f;
                    const float X0N = bPinchNW ? (-Half + Notch) : -Half;
                    const float X1N = bPinchNE ? (Half - Notch) : Half;
                    const float X0S = bPinchSW ? (-Half + Notch) : -Half;
                    const float X1S = bPinchSE ? (Half - Notch) : Half;

                    struct FBand { float Y0, Y1, X0, X1; };
                    FBand Bands[3] = {
                        { -Half, -Half + Notch, X0N, X1N },
                        { -Half + Notch, Half - Notch, -Half, Half },
                        { Half - Notch, Half, X0S, X1S }
                    };

                    TArray<FBand, TInlineAllocator<3>> Merged;
                    for (int32 b = 0; b < 3; ++b)
                    {
                        if (Merged.Num() > 0 &&
                            FMath::IsNearlyEqual(Merged.Last().X0, Bands[b].X0, 0.1f) &&
                            FMath::IsNearlyEqual(Merged.Last().X1, Bands[b].X1, 0.1f))
                        {
                            Merged.Last().Y1 = Bands[b].Y1;
                        }
                        else
                        {
                            Merged.Add(Bands[b]);
                        }
                    }

                    for (const FBand& B : Merged)
                    {
                        const float CX = 0.5f * (B.X0 + B.X1);
                        const float CY = 0.5f * (B.Y0 + B.Y1);
                        const float SX = (B.X1 - B.X0) / 100.0f;
                        const float SY = (B.Y1 - B.Y0) / 100.0f;
                        QueueInstance(WallTargetComp, FTransform(FRotator::ZeroRotator,
                            Tile + FVector(CX, CY, WallHeight * 0.5f),
                            FVector(SX, SY, WallScaleZ)));
                    }
                }
            }
            continue;
        }

        const bool bSkipFloorForSunkenStairs = (Cell.Terrain == EABFPTerrain::StairsDown) &&
            TerrainSet && TerrainSet->StairsDown.IsValid();
        const bool bIsLavaCell = (Cell.Terrain == EABFPTerrain::Lava);
        EmitFloorAndCeiling(Cell, Tile, CellHash, bSkipFloorForSunkenStairs || bIsLavaCell);
        if (bIsLavaCell)
        {
            QueueInstance(LavaFloors, FTransform(FRotator::ZeroRotator,
                Tile - FVector(0.0f, 0.0f, 8.0f),
                FVector(CellScaleXY, CellScaleXY, 0.14f)));
        }

        if (Cell.Terrain == EABFPTerrain::Door ||
            Cell.Terrain == EABFPTerrain::DoorOpen ||
            Cell.Terrain == EABFPTerrain::DoorBroken)
        {
            const float DoorYaw = ComputePortalYaw(Cell.X, Cell.Y);
            const FRotator DoorRot(0.0f, DoorYaw, 0.0f);

            if (TerrainSet && TerrainSet->DoorFrame.IsValid())
            {
                QueueInstance(DoorFrames, ComposeVariantTransform(Tile, DoorRot, TerrainSet->DoorFrame));
            }
            else
            {
                QueueInstance(DoorFrames, FTransform(DoorRot,
                    Tile + DoorRot.RotateVector(FVector(-CellSize * 0.44f, 0.0f, WallHeight * 0.44f)),
                    FVector(0.24f, 0.42f, (WallHeight * 0.88f) / 100.0f)));
                QueueInstance(DoorFrames, FTransform(DoorRot,
                    Tile + DoorRot.RotateVector(FVector(CellSize * 0.44f, 0.0f, WallHeight * 0.44f)),
                    FVector(0.24f, 0.42f, (WallHeight * 0.88f) / 100.0f)));
                QueueInstance(DoorFrames, FTransform(DoorRot,
                    Tile + FVector(0.0f, 0.0f, WallHeight * 0.92f),
                    FVector(CellScaleXY, 0.44f, 0.48f)));
            }

            if (Cell.Terrain == EABFPTerrain::Door)
            {
                if (TerrainSet && TerrainSet->DoorClosedPanel.IsValid())
                {
                    QueueInstance(DoorsClosed, ComposeVariantTransform(Tile, DoorRot, TerrainSet->DoorClosedPanel));
                }
                else
                {
                    QueueInstance(DoorsClosed, FTransform(DoorRot,
                        Tile + FVector(0.0f, 0.0f, WallHeight * 0.42f),
                        FVector(CellScaleXY * 0.84f, 0.22f, (WallHeight * 0.84f) / 100.0f)));
                }
            }
            else if (Cell.Terrain == EABFPTerrain::DoorOpen)
            {
                if (TerrainSet && TerrainSet->DoorOpenPanel.IsValid())
                {
                    QueueInstance(DoorsOpen, ComposeVariantTransform(Tile, DoorRot, TerrainSet->DoorOpenPanel));
                }
                else
                {
                    const FRotator SwungRot(0.0f, DoorYaw + 90.0f, 0.0f);
                    const FVector SwungOffset = DoorRot.RotateVector(
                        FVector(CellSize * 0.36f, CellSize * 0.38f, WallHeight * 0.42f));
                    QueueInstance(DoorsOpen, FTransform(SwungRot, Tile + SwungOffset,
                        FVector(CellScaleXY * 0.80f, 0.20f, (WallHeight * 0.84f) / 100.0f)));
                }
            }
            else if (Cell.Terrain == EABFPTerrain::DoorBroken)
            {
                if (TerrainSet && TerrainSet->DoorBrokenPanel.IsValid())
                {
                    QueueInstance(DoorsBroken, ComposeVariantTransform(Tile, DoorRot, TerrainSet->DoorBrokenPanel));
                }
                else
                {
                    const FRotator SplinterRot(12.0f, DoorYaw + 24.0f, 78.0f);
                    QueueInstance(DoorsBroken, FTransform(SplinterRot,
                        Tile + DoorRot.RotateVector(FVector(CellSize * 0.22f, CellSize * 0.14f, 18.0f)),
                        FVector(CellScaleXY * 0.48f, 0.18f, 0.65f)));
                }
            }
        }
        else if (Cell.Terrain == EABFPTerrain::StairsUp ||
            Cell.Terrain == EABFPTerrain::StairsDown)
        {
            const bool bUp = (Cell.Terrain == EABFPTerrain::StairsUp);
            const FABFPMeshVariant* CustomStair = TerrainSet ?
                (bUp ? &TerrainSet->StairsUp : &TerrainSet->StairsDown) : nullptr;
            UInstancedStaticMeshComponent* StairLayer = bUp ? StairsUp : StairsDown;
            const FRotator StairRot(0.0f, ComputeStairEntranceYaw(Cell.X, Cell.Y), 0.0f);
            if (CustomStair && CustomStair->IsValid())
            {
                QueueInstance(StairLayer, ComposeVariantTransform(Tile, StairRot, *CustomStair));
            }
            else
            {
                for (int32 Step = 0; Step < 5; ++Step)
                {
                    const int32 RampStep = bUp ? Step : 4 - Step;
                    const float OffsetX = (static_cast<float>(Step) - 2.0f) * (CellSize * 0.18f);
                    const float Height = 12.0f + RampStep * 26.0f;
                    QueueInstance(StairLayer, FTransform(StairRot,
                        Tile + StairRot.RotateVector(FVector(OffsetX, 0.0f, Height)),
                        FVector(CellSize / 520.0f, CellSize / 120.0f, 0.26f)));
                }
            }
        }
        else if (Cell.Terrain == EABFPTerrain::Rubble)
        {
            if (TerrainSet && TerrainSet->Rubble.IsValid())
            {
                const FRotator RandYaw(0.0f, static_cast<float>(CellHash % 360u), 0.0f);
                QueueInstance(Rubble, ComposeVariantTransform(Tile, RandYaw, TerrainSet->Rubble));
            }
            else
            {
                for (int32 Rock = 0; Rock < 4; ++Rock)
                {
                    const float OffsetX = (Rock - 1.5f) * CellSize * 0.16f;
                    const float OffsetY = ((Rock % 2) ? 1.0f : -1.0f) * CellSize * 0.14f;
                    const float Height = 18.0f + Rock * 8.0f;
                    QueueInstance(Rubble, FTransform(FRotator(Rock * 9.0f, Rock * 47.0f, Rock * 5.0f),
                        Tile + FVector(OffsetX, OffsetY, Height),
                        FVector(0.32f + Rock * 0.04f, 0.28f, 0.26f + Rock * 0.05f)));
                }
            }
        }
        else if (Cell.Terrain == EABFPTerrain::Shop)
        {
            const float ShopYaw = ComputeShopFacingYaw(Cell.X, Cell.Y);
            const FRotator ShopRot(0.0f, ShopYaw, 0.0f);

            if (TerrainSet && TerrainSet->ShopFacade.IsValid())
            {
                QueueInstance(Shops, ComposeVariantTransform(Tile, ShopRot, TerrainSet->ShopFacade));
            }
            else
            {
                /* Fallback full-depth masonry piers + continuous roof slab flush with adjacent building roofs. */
                QueueInstance(Shops, FTransform(ShopRot,
                    Tile + ShopRot.RotateVector(FVector(0.0f, -CellSize * 0.405f, WallHeight * 0.50f)),
                    FVector(CellScaleXY, CellScaleXY * 0.19f, WallScaleZ)));
                QueueInstance(Shops, FTransform(ShopRot,
                    Tile + ShopRot.RotateVector(FVector(0.0f, CellSize * 0.405f, WallHeight * 0.50f)),
                    FVector(CellScaleXY, CellScaleXY * 0.19f, WallScaleZ)));
                QueueInstance(Shops, FTransform(ShopRot,
                    Tile + FVector(0.0f, 0.0f, WallHeight * 0.909f),
                    FVector(CellScaleXY, CellScaleXY, (WallHeight * 0.182f) / 100.0f)));
            }

            FString ShopLabel = TEXT("SHOP");
            if (const FString* FoundName = KnownShopNames.Find(FIntPoint(Cell.X, Cell.Y)))
            {
                if (!FoundName->IsEmpty())
                {
                    ShopLabel = *FoundName;
                }
            }
            if (ShopLabel.StartsWith(TEXT("the "), ESearchCase::IgnoreCase))
            {
                ShopLabel.RightChopInline(4);
            }
            else if (ShopLabel.StartsWith(TEXT("a "), ESearchCase::IgnoreCase))
            {
                ShopLabel.RightChopInline(2);
            }
            else if (ShopLabel.StartsWith(TEXT("an "), ESearchCase::IgnoreCase))
            {
                ShopLabel.RightChopInline(3);
            }
            ShopLabel = ShopLabel.TrimStartAndEnd().ToUpper();

            FPendingShopSign SignRec;
            const float PlaqueOutX = (TerrainSet && TerrainSet->ShopFacade.IsValid())
                ? (CellSize * 0.5f + 12.5f)
                : (CellSize * 0.5f + 2.5f);
            const float PlaqueZ = WallHeight * (288.5f / 320.0f);
            SignRec.Location = Tile + ShopRot.RotateVector(FVector(PlaqueOutX, 0.0f, PlaqueZ));
            SignRec.Rotation = ShopRot;
            SignRec.Label = MoveTemp(ShopLabel);
            PendingShopSigns.Add(MoveTemp(SignRec));
        }
        else if (Cell.Terrain == EABFPTerrain::Trap)
        {
            if (TerrainSet && TerrainSet->TrapMarker.IsValid())
            {
                QueueInstance(Traps, ComposeVariantTransform(Tile, FRotator::ZeroRotator, TerrainSet->TrapMarker));
            }
            else
            {
                QueueInstance(Traps, FTransform(FRotator(0.0f, 45.0f, 0.0f),
                    Tile + FVector(0.0f, 0.0f, 4.0f),
                    FVector(CellScaleXY * 0.42f, CellScaleXY * 0.42f, 0.06f)));
            }
        }

        if (CustomPillarPools.Num() > 0)
        {
            const bool bN = IsWallAt(Cell.X, Cell.Y - 1);
            const bool bS = IsWallAt(Cell.X, Cell.Y + 1);
            const bool bW = IsWallAt(Cell.X - 1, Cell.Y);
            const bool bE = IsWallAt(Cell.X + 1, Cell.Y);
            auto PlaceCornerPillar = [&](float CornerX, float CornerY)
            {
                const FABFPMeshPoolEntry& Pick = CustomPillarPools[static_cast<int32>((CellHash >> 10) % static_cast<uint32>(CustomPillarPools.Num()))];
                if (Pick.Component)
                {
                    QueueInstance(Pick.Component, ComposePoolTransform(
                        Tile + FVector(CornerX, CornerY, 0.0f), FRotator::ZeroRotator, Pick));
                }
            };
            const float Half = CellSize * 0.48f;
            if (bN && bW) PlaceCornerPillar(-Half, -Half);
            if (bN && bE) PlaceCornerPillar(Half, -Half);
            if (bS && bW) PlaceCornerPillar(-Half, Half);
            if (bS && bE) PlaceCornerPillar(Half, Half);
        }

        const uint32 DecorMod = (Snapshot.DungeonDepth == 0) ? 11u : 7u;
        if (Cell.bVisible && Cell.Terrain == EABFPTerrain::Floor && CustomWallDecorPools.Num() > 0 &&
            (CellHash % DecorMod) == 0u)
        {
            static const FIntPoint DecorDirs[4] = {
                FIntPoint(0, -1), FIntPoint(1, 0), FIntPoint(0, 1), FIntPoint(-1, 0)
            };
            static const float DecorYaw[4] = { 90.0f, 180.0f, -90.0f, 0.0f };
            auto IsSolidStoneWallAt = [&CellMap](int32 NX, int32 NY) -> bool
            {
                const FABFPCell* const* Found = CellMap.Find(FIntPoint(NX, NY));
                return Found && *Found && ((*Found)->Terrain == EABFPTerrain::Wall || (*Found)->Terrain == EABFPTerrain::Vein);
            };
            auto IsPlainFloorAt = [&CellMap](int32 NX, int32 NY) -> bool
            {
                const FABFPCell* const* Found = CellMap.Find(FIntPoint(NX, NY));
                return Found && *Found && (*Found)->Terrain == EABFPTerrain::Floor;
            };
            for (int32 DirIdx = 0; DirIdx < 4; ++DirIdx)
            {
                const int32 CheckIdx = static_cast<int32>(((CellHash >> 6) + static_cast<uint32>(DirIdx)) & 3u);
                const FIntPoint Dir = DecorDirs[CheckIdx];
                const FIntPoint Perp(-Dir.Y, Dir.X);
                if (IsSolidStoneWallAt(Cell.X + Dir.X, Cell.Y + Dir.Y) &&
                    IsPlainFloorAt(Cell.X - Dir.X, Cell.Y - Dir.Y) &&
                    IsPlainFloorAt(Cell.X + Perp.X, Cell.Y + Perp.Y) &&
                    IsPlainFloorAt(Cell.X - Perp.X, Cell.Y - Perp.Y))
                {
                    const FABFPMeshPoolEntry& Pick = CustomWallDecorPools[
                        static_cast<int32>((CellHash >> 12) % static_cast<uint32>(CustomWallDecorPools.Num()))];
                    if (Pick.Component)
                    {
                        const FVector EdgePos = Tile + FVector(Dir.X * CellSize * 0.35f, Dir.Y * CellSize * 0.35f, 0.0f);
                        const FRotator EdgeRot(0.0f, DecorYaw[CheckIdx], 0.0f);
                        QueueInstance(Pick.Component, ComposePoolTransform(EdgePos, EdgeRot, Pick));
                    }
                    break;
                }
            }
        }
    }

    if (Snapshot.DungeonDepth > 0 && DarknessShroud && DarknessBridgeFloors && DarknessBridgeCeilings)
    {
        auto HasKnownWalkableAlong = [&CellMap, &MonsterOccupiedCells](int32 StartX, int32 StartY, int32 StepX, int32 StepY) -> bool
        {
            for (int32 Dist = 1; Dist <= 6; ++Dist)
            {
                const FIntPoint ProbePt(StartX + StepX * Dist, StartY + StepY * Dist);
                if (MonsterOccupiedCells.Contains(ProbePt)) return true;
                const FABFPCell* const* Found = CellMap.Find(ProbePt);
                if (Found && *Found)
                {
                    const EABFPTerrain T = (*Found)->Terrain;
                    if (T == EABFPTerrain::Wall || T == EABFPTerrain::Vein) return false;
                    if (T != EABFPTerrain::Unknown) return true;
                }
            }
            return false;
        };

        TSet<FIntPoint> VisitedUnknown;
        for (const FABFPCell& Cell : Snapshot.Cells)
        {
            if (Cell.Terrain == EABFPTerrain::Unknown ||
                Cell.Terrain == EABFPTerrain::Wall ||
                Cell.Terrain == EABFPTerrain::Vein)
            {
                continue;
            }
            for (int32 DY = -1; DY <= 1; ++DY)
            {
                for (int32 DX = -1; DX <= 1; ++DX)
                {
                    if (DX == 0 && DY == 0) continue;
                    const FIntPoint NeighborPt(Cell.X + DX, Cell.Y + DY);
                    if (VisitedUnknown.Contains(NeighborPt)) continue;
                    const FABFPCell* const* Found = CellMap.Find(NeighborPt);
                    if (Found && *Found && (*Found)->Terrain != EABFPTerrain::Unknown) continue;
                    VisitedUnknown.Add(NeighborPt);

                    const FVector NeighborTile = GridToWorld(NeighborPt.X, NeighborPt.Y);
                    const bool bMonsterOnUnknown = MonsterOccupiedCells.Contains(NeighborPt);
                    const bool bCorridorBridgeNS = HasKnownWalkableAlong(NeighborPt.X, NeighborPt.Y, 0, -1) &&
                        HasKnownWalkableAlong(NeighborPt.X, NeighborPt.Y, 0, 1);
                    const bool bCorridorBridgeEW = HasKnownWalkableAlong(NeighborPt.X, NeighborPt.Y, -1, 0) &&
                        HasKnownWalkableAlong(NeighborPt.X, NeighborPt.Y, 1, 0);

                    if (bMonsterOnUnknown || bCorridorBridgeNS || bCorridorBridgeEW)
                    {
                        QueueInstance(DarknessBridgeFloors, FTransform(FRotator::ZeroRotator,
                            NeighborTile - FVector(0.0f, 0.0f, 6.0f),
                            FVector(CellScaleXY, CellScaleXY, 0.12f)));
                        QueueInstance(DarknessBridgeCeilings, FTransform(FRotator::ZeroRotator,
                            NeighborTile + FVector(0.0f, 0.0f, WallHeight + 6.0f),
                            FVector(CellScaleXY, CellScaleXY, 0.12f)));
                    }
                    else
                    {
                        QueueInstance(DarknessShroud, FTransform(FRotator::ZeroRotator,
                            NeighborTile + FVector(0.0f, 0.0f, WallHeight * 0.5f),
                            FVector(CellScaleXY, CellScaleXY, (WallHeight + 24.0f) / 100.0f)));
                    }
                }
            }
        }
        /* Ensure any visible monster standing deeper in unexplored dark corridors still has
           dark floor + ceiling directly beneath/above it rather than floating in a void. */
        for (const FIntPoint& MonPt : MonsterOccupiedCells)
        {
            if (VisitedUnknown.Contains(MonPt)) continue;
            const FABFPCell* const* Found = CellMap.Find(MonPt);
            if (Found && *Found && (*Found)->Terrain != EABFPTerrain::Unknown) continue;
            VisitedUnknown.Add(MonPt);
            const FVector MonTile = GridToWorld(MonPt.X, MonPt.Y);
            QueueInstance(DarknessBridgeFloors, FTransform(FRotator::ZeroRotator,
                MonTile - FVector(0.0f, 0.0f, 6.0f),
                FVector(CellScaleXY, CellScaleXY, 0.12f)));
            QueueInstance(DarknessBridgeCeilings, FTransform(FRotator::ZeroRotator,
                MonTile + FVector(0.0f, 0.0f, WallHeight + 6.0f),
                FVector(CellScaleXY, CellScaleXY, 0.12f)));
        }
    }

    UpdateDynamicRoomLights(Snapshot, CellMap, PendingBatches);

    auto CommitLayer = [&PendingBatches](UInstancedStaticMeshComponent* Comp)
    {
        if (!Comp) return;
        const TArray<FTransform>* Batch = PendingBatches.Find(Comp);
        const bool bHasNew = (Batch && Batch->Num() > 0);
        if (!bHasNew && Comp->GetInstanceCount() == 0) return;
        Comp->ClearInstances();
        if (bHasNew)
        {
            Comp->AddInstances(*Batch, false);
        }
    };
    auto CommitPool = [&CommitLayer](TArray<FABFPMeshPoolEntry>& Pool)
    {
        for (FABFPMeshPoolEntry& Entry : Pool)
        {
            CommitLayer(Entry.Component);
        }
    };

    CommitLayer(Floors);
    CommitLayer(RememberedFloors);
    CommitLayer(Ceilings);
    CommitLayer(RememberedCeilings);
    CommitLayer(Walls);
    CommitLayer(RememberedWalls);
    CommitLayer(Veins);
    CommitLayer(RememberedVeins);
    CommitLayer(DoorFrames);
    CommitLayer(DoorsClosed);
    CommitLayer(DoorsOpen);
    CommitLayer(DoorsBroken);
    CommitLayer(StairsUp);
    CommitLayer(StairsDown);
    CommitLayer(Rubble);
    CommitLayer(Shops);
    CommitLayer(Traps);
    CommitLayer(LavaFloors);
    CommitLayer(WallTorches);
    CommitLayer(TorchFlames);
    CommitLayer(DarknessShroud);
    CommitLayer(DarknessBridgeFloors);
    CommitLayer(DarknessBridgeCeilings);
    CommitPool(CustomFloorPools);
    CommitPool(CustomRememberedFloorPools);
    CommitPool(CustomCeilingPools);
    CommitPool(CustomWallPools);
    CommitPool(CustomRememberedWallPools);
    CommitPool(CustomVeinPools);
    CommitPool(CustomRememberedVeinPools);
    CommitPool(CustomPillarPools);
    CommitPool(CustomWallDecorPools);

    /* Update pooled 3D gilded shop plaques mounted on top of every Town shop arch. */
    if (GetWorld())
    {
        while (ShopSignPool.Num() < PendingShopSigns.Num())
        {
            UTextRenderComponent* SignComp = NewObject<UTextRenderComponent>(this);
            SignComp->SetupAttachment(SceneRoot);
            SignComp->SetHorizontalAlignment(EHorizTextAligment::EHTA_Center);
            SignComp->SetVerticalAlignment(EVerticalTextAligment::EVRTA_TextCenter);
            SignComp->SetTextRenderColor(FColor(248, 214, 118, 255));
            SignComp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            SignComp->SetCanEverAffectNavigation(false);
            SignComp->SetCastShadow(false);
            SignComp->SetVisibility(false);
            SignComp->RegisterComponent();
            ShopSignPool.Add(SignComp);
        }
    }
    for (int32 SignIdx = 0; SignIdx < ShopSignPool.Num(); ++SignIdx)
    {
        UTextRenderComponent* SignComp = ShopSignPool[SignIdx];
        if (!SignComp) continue;
        if (SignIdx < PendingShopSigns.Num())
        {
            const FPendingShopSign& Spec = PendingShopSigns[SignIdx];
            const float FittedSize = FMath::Clamp(
                220.0f / FMath::Max(6.5f, static_cast<float>(Spec.Label.Len()) * 0.72f),
                15.0f, 25.0f);
            SignComp->SetRelativeLocation(Spec.Location);
            SignComp->SetRelativeRotation(Spec.Rotation);
            SignComp->SetWorldSize(FittedSize);
            SignComp->SetText(FText::FromString(Spec.Label));
            SignComp->SetVisibility(true);
        }
        else
        {
            SignComp->SetVisibility(false);
        }
    }
    } /* end if (bTerrainChanged) */

    TSet<int64> AttackingMonsters;
    TMap<int64, FIntPoint> MovedMonstersDelta;
    for (const FABFPEvent& Event : Snapshot.Events)
    {
        if ((Event.Type == EABFPEventType::Attack || Event.Type == EABFPEventType::Spell) &&
            Event.SubjectId != 1 && Event.SubjectId != 0)
        {
            AttackingMonsters.Add(Event.SubjectId);
        }
        else if (Event.Type == EABFPEventType::EntityMoved && Event.SubjectId != 1)
        {
            const FIntPoint Delta(Event.ToX - Event.FromX, Event.ToY - Event.FromY);
            if (Delta.X != 0 || Delta.Y != 0)
            {
                MovedMonstersDelta.Add(Event.SubjectId, Delta);
            }
        }
    }

    TSet<int64> CurrentIds;
    TMap<FIntPoint, int32> ItemStackSlotByTile;
    for (const FABFPEntity& Entity : Snapshot.Entities)
    {
        CurrentIds.Add(Entity.Id);
        FVector Location = GridToWorld(Entity.X, Entity.Y);
        if (Entity.Type == EABFPEntityType::Object)
        {
            const int32 StackIdx = ItemStackSlotByTile.FindOrAdd(FIntPoint(Entity.X, Entity.Y))++;
            if (StackIdx > 0)
            {
                const float Angle = static_cast<float>(StackIdx - 1) * 1.256637f;
                const float Radius = 36.0f + 12.0f * static_cast<float>((StackIdx - 1) / 5);
                Location.X += FMath::Cos(Angle) * Radius;
                Location.Y += FMath::Sin(Angle) * Radius;
            }
        }
        const FVector ToPlayer((Snapshot.PlayerX - Entity.X) * CellSize,
            (Snapshot.PlayerY - Entity.Y) * CellSize, 0.0f);
        const FRotator FacePlayer = ToPlayer.IsNearlyZero() ?
            FRotator::ZeroRotator : ToPlayer.Rotation();
        FRotator Facing = FacePlayer;

        if (Entity.Type == EABFPEntityType::Monster)
        {
            const FIntPoint CurGrid(Entity.X, Entity.Y);
            const int32 DistTiles = FMath::Max(
                FMath::Abs(Entity.X - Snapshot.PlayerX),
                FMath::Abs(Entity.Y - Snapshot.PlayerY));

            FIntPoint MoveDelta = FIntPoint::ZeroValue;
            bool bHasPrevGrid = false;
            FIntPoint PrevGrid = CurGrid;
            if (const FIntPoint* PrevPtr = LastMonsterGrids.Find(Entity.Id))
            {
                PrevGrid = *PrevPtr;
                MoveDelta = CurGrid - PrevGrid;
                bHasPrevGrid = true;
            }
            else if (const FIntPoint* EventDelta = MovedMonstersDelta.Find(Entity.Id))
            {
                MoveDelta = *EventDelta;
                PrevGrid = CurGrid - MoveDelta;
                bHasPrevGrid = true;
            }

            const bool bMoved = (MoveDelta.X != 0 || MoveDelta.Y != 0);
            const bool bAttacking = AttackingMonsters.Contains(Entity.Id);
            bool bMovingAway = MonsterMovingAway.FindRef(Entity.Id);

            if (bAttacking)
            {
                Facing = FacePlayer;
                bMovingAway = false;
            }
            else if (bMoved)
            {
                const FVector MoveVec(MoveDelta.X * CellSize, MoveDelta.Y * CellSize, 0.0f);
                const FRotator MoveRot = MoveVec.Rotation();
                const int32 CurDistSq = FMath::Square(Entity.X - Snapshot.PlayerX) +
                    FMath::Square(Entity.Y - Snapshot.PlayerY);
                const int32 PrevDistSq = bHasPrevGrid
                    ? (FMath::Square(PrevGrid.X - Snapshot.PlayerX) + FMath::Square(PrevGrid.Y - Snapshot.PlayerY))
                    : CurDistSq;
                const float TowardDot = FVector::DotProduct(MoveVec.GetSafeNormal(), ToPlayer.GetSafeNormal());

                if (CurDistSq > PrevDistSq || TowardDot < 0.35f)
                {
                    /* Fleeing, retreating, or patrolling laterally: face direction of travel. */
                    Facing = MoveRot;
                    bMovingAway = (CurDistSq > PrevDistSq);
                }
                else
                {
                    /* Advancing toward the player: square up when closing into melee, else face stride. */
                    Facing = (DistTiles <= 1) ? FacePlayer : MoveRot;
                    bMovingAway = false;
                }
            }
            else
            {
                if (DistTiles <= 1)
                {
                    Facing = FacePlayer;
                    bMovingAway = false;
                }
                else if (bMovingAway && LastMonsterFacings.Contains(Entity.Id))
                {
                    /* Keep retreat heading on turns where the player stepped and the fleeing monster paused. */
                    Facing = LastMonsterFacings[Entity.Id];
                }
                else
                {
                    Facing = FacePlayer;
                    bMovingAway = false;
                }
            }

            LastMonsterGrids.Add(Entity.Id, CurGrid);
            LastMonsterFacings.Add(Entity.Id, Facing);
            MonsterMovingAway.Add(Entity.Id, bMovingAway);
        }

        TObjectPtr<AActor>* Existing = SpawnedEntities.Find(Entity.Id);
        if (Existing && IsValid(Existing->Get()))
        {
            if (Entity.Type == EABFPEntityType::Monster)
            {
                if (AABFPCreatureActor* Creature = Cast<AABFPCreatureActor>(Existing->Get()))
                {
                    const int32 DistTiles = FMath::Max(
                        FMath::Abs(Entity.X - Snapshot.PlayerX),
                        FMath::Abs(Entity.Y - Snapshot.PlayerY));
                    Creature->UpdateEntityState(Entity);
                    Creature->SetIdleAnimationActive(DistTiles <= 7);
                    Creature->SetTargetLocation(Location, Facing);
                }
                else
                {
                    Existing->Get()->SetActorLocation(Location);
                }
            }
            else
            {
                if (AABFPItemActor* Item = Cast<AABFPItemActor>(Existing->Get()))
                {
                    Item->UpdateEntityState(Entity);
                }
                const FVector CurrentLoc = Existing->Get()->GetActorLocation();
                Existing->Get()->SetActorLocation(FVector(Location.X, Location.Y, CurrentLoc.Z));
            }
            continue;
        }

        if (!GetWorld()) continue;

        FActorSpawnParameters Params;
        Params.Owner = this;
        Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
        AActor* Spawned = nullptr;

        if (Entity.Type == EABFPEntityType::Monster)
        {
            const FABFPCreatureVisualEntry* VisualEntry = VisualCatalog ?
                VisualCatalog->FindCreatureVisual(Entity) : nullptr;
            if (!VisualCatalog || !VisualEntry || VisualEntry == &VisualCatalog->DefaultCreature)
            {
                const FString AuditKey = FString::Printf(TEXT("C:%d:%s"), Entity.KindId, *Entity.Name);
                if (!LoggedVisualAuditKeys.Contains(AuditKey))
                {
                    LoggedVisualAuditKeys.Add(AuditKey);
                    const FString FallbackName = VisualEntry ? VisualEntry->EntryName.ToString() : TEXT("ProceduralBasicShapes");
                    UE_LOG(LogTemp, Warning,
                        TEXT("[ABFP VisualAudit] DEFAULT_CREATURE name=\"%s\" kind=%d depth=%d fallback=\"%s\""),
                        *Entity.Name, Entity.KindId, Snapshot.DungeonDepth, *FallbackName);
                }
            }
            UClass* SpawnClass = (VisualEntry && VisualEntry->ActorClassOverride) ?
                VisualEntry->ActorClassOverride.Get() : AABFPCreatureActor::StaticClass();
            Spawned = GetWorld()->SpawnActor<AActor>(SpawnClass, Location, Facing, Params);
            if (AABFPCreatureActor* Creature = Cast<AABFPCreatureActor>(Spawned))
            {
                const int32 DistTiles = FMath::Max(
                    FMath::Abs(Entity.X - Snapshot.PlayerX),
                    FMath::Abs(Entity.Y - Snapshot.PlayerY));
                Creature->ApplyVisualEntry(VisualEntry);
                if (VisualCatalog && VisualCatalog->CreatureContactShadowMaterial)
                {
                    Creature->SetContactShadowMaterial(VisualCatalog->CreatureContactShadowMaterial);
                }
                Creature->SetCastShadowsEnabled(false);
                Creature->UpdateEntityState(Entity);
                Creature->SetIdleAnimationActive(DistTiles <= 7);
            }
        }
        else
        {
            const FABFPItemVisualEntry* VisualEntry = VisualCatalog ?
                VisualCatalog->FindItemVisual(Entity) : nullptr;
            if (!VisualCatalog || !VisualEntry || VisualEntry == &VisualCatalog->DefaultItem)
            {
                const FString AuditKey = FString::Printf(TEXT("I:%d:%d:%s"), Entity.CategoryId, Entity.VariantId, *Entity.Name);
                if (!LoggedVisualAuditKeys.Contains(AuditKey))
                {
                    LoggedVisualAuditKeys.Add(AuditKey);
                    const FString FallbackName = VisualEntry ? VisualEntry->EntryName.ToString() : TEXT("ProceduralBasicShapes");
                    UE_LOG(LogTemp, Warning,
                        TEXT("[ABFP VisualAudit] DEFAULT_ITEM name=\"%s\" kind=%d tval=%d sval=%d depth=%d fallback=\"%s\""),
                        *Entity.Name, Entity.KindId, Entity.CategoryId, Entity.VariantId, Snapshot.DungeonDepth, *FallbackName);
                }
            }
            UClass* SpawnClass = (VisualEntry && VisualEntry->ActorClassOverride) ?
                VisualEntry->ActorClassOverride.Get() : AABFPItemActor::StaticClass();
            Spawned = GetWorld()->SpawnActor<AActor>(SpawnClass, Location, FRotator::ZeroRotator, Params);
            if (AABFPItemActor* Item = Cast<AABFPItemActor>(Spawned))
            {
                Item->ApplyVisualEntry(VisualEntry);
                if (VisualCatalog && VisualCatalog->CreatureContactShadowMaterial)
                {
                    Item->SetContactShadowMaterial(VisualCatalog->CreatureContactShadowMaterial);
                }
                Item->UpdateEntityState(Entity);
            }
        }

        if (Spawned) SpawnedEntities.Add(Entity.Id, Spawned);
    }

    /*
     * Apply combat/world reactions before pruning entities absent from this
     * snapshot. A lethal hit removes the monster from the authoritative
     * entity list in the same packet as its damage/death events.
     */
    const FVector PlayerImpactOrigin = GridToWorld(Snapshot.PlayerX, Snapshot.PlayerY) + FVector(0.0f, 0.0f, 130.0f);
    TMap<FIntPoint, EABFPWeaponImpactStyle> SpellHitStylesByCell;
    for (const FABFPEvent& SpellEv : Snapshot.Events)
    {
        if (SpellEv.Type != EABFPEventType::Spell) continue;
        EABFPWeaponImpactStyle MappedStyle = EABFPWeaponImpactStyle::HolyArcane;
        if (SpellEv.Value == 0)
        {
            MappedStyle = EABFPWeaponImpactStyle::Pierce;
        }
        else
        {
            const int32 ProjIdx = (SpellEv.Value >= 1000) ? (SpellEv.Value - 1000) : (SpellEv.Value - 1);
            if (ProjIdx == 24)                                     MappedStyle = EABFPWeaponImpactStyle::Pierce;
            else if (ProjIdx == 0 || ProjIdx == 4)                 MappedStyle = EABFPWeaponImpactStyle::AcidPois;
            else if (ProjIdx == 1)                                 MappedStyle = EABFPWeaponImpactStyle::ElecBrand;
            else if (ProjIdx == 2 || ProjIdx == 19 || ProjIdx == 20) MappedStyle = EABFPWeaponImpactStyle::FireBrand;
            else if (ProjIdx == 3 || ProjIdx == 13 || ProjIdx == 14) MappedStyle = EABFPWeaponImpactStyle::ColdBrand;
            else if (ProjIdx == 7 || ProjIdx == 15 || ProjIdx == 16 || ProjIdx == 17) MappedStyle = EABFPWeaponImpactStyle::Crush;
            else                                                   MappedStyle = EABFPWeaponImpactStyle::HolyArcane;
        }
        SpellHitStylesByCell.Add(FIntPoint(SpellEv.ToX, SpellEv.ToY), MappedStyle);
    }

    for (const FABFPEvent& Event : Snapshot.Events)
    {
        if (Event.Type == EABFPEventType::Damage)
        {
            if (TObjectPtr<AActor>* Target = SpawnedEntities.Find(Event.TargetId))
            {
                if (AABFPCreatureActor* Creature = Cast<AABFPCreatureActor>(Target->Get()))
                {
                    Creature->PlayHitReaction(Event.Value);
                    const FVector HitPos = Creature->GetActorLocation() + FVector(0.0f, 0.0f, 112.0f);
                    EABFPWeaponImpactStyle HitStyle = ActiveWeaponImpactStyle;
                    if (const FIntPoint* MonGrid = LastMonsterGrids.Find(Event.TargetId))
                    {
                        if (const EABFPWeaponImpactStyle* SpellStyle = SpellHitStylesByCell.Find(*MonGrid))
                        {
                            HitStyle = *SpellStyle;
                        }
                    }
                    SpawnWeaponHitEffect(HitPos, PlayerImpactOrigin, HitStyle, false);
                }
            }
        }
        else if (Event.Type == EABFPEventType::Attack && Event.SubjectId != 1)
        {
            if (TObjectPtr<AActor>* Attacker = SpawnedEntities.Find(Event.SubjectId))
            {
                if (AABFPCreatureActor* Creature = Cast<AABFPCreatureActor>(Attacker->Get()))
                    Creature->PlayAttackReaction();
            }
        }
        else if (Event.Type == EABFPEventType::Death)
        {
            if (TObjectPtr<AActor>* Target = SpawnedEntities.Find(Event.SubjectId))
            {
                if (AABFPCreatureActor* Creature = Cast<AABFPCreatureActor>(Target->Get()))
                {
                    const FVector DeathPos = Creature->GetActorLocation() + FVector(0.0f, 0.0f, 100.0f);
                    EABFPWeaponImpactStyle KillStyle = ActiveWeaponImpactStyle;
                    if (const FIntPoint* MonGrid = LastMonsterGrids.Find(Event.SubjectId))
                    {
                        if (const EABFPWeaponImpactStyle* SpellStyle = SpellHitStylesByCell.Find(*MonGrid))
                        {
                            KillStyle = *SpellStyle;
                        }
                    }
                    SpawnWeaponHitEffect(DeathPos, PlayerImpactOrigin, KillStyle, true);
                    Creature->PlayDeathReaction();
                }
                SpawnedEntities.Remove(Event.SubjectId);
                LastMonsterGrids.Remove(Event.SubjectId);
                LastMonsterFacings.Remove(Event.SubjectId);
                MonsterMovingAway.Remove(Event.SubjectId);
            }
        }
        else if (Event.Type == EABFPEventType::TerrainChanged)
        {
            if (VisualCatalog && VisualCatalog->DoorOpenSound)
            {
                UGameplayStatics::PlaySoundAtLocation(this, VisualCatalog->DoorOpenSound,
                    GridToWorld(Event.ToX, Event.ToY));
            }
        }
        else if (Event.Type == EABFPEventType::Pickup)
        {
            if (VisualCatalog && VisualCatalog->PickupDefaultSound)
            {
                UGameplayStatics::PlaySoundAtLocation(this, VisualCatalog->PickupDefaultSound,
                    GridToWorld(Event.ToX, Event.ToY));
            }
        }
        else if (Event.Type == EABFPEventType::Spell)
        {
            SpawnProjectileEffect(Event);
        }
    }

    for (auto It = SpawnedEntities.CreateIterator(); It; ++It)
    {
        if (!CurrentIds.Contains(It.Key()))
        {
            const int64 PrunedId = It.Key();
            if (IsValid(It.Value())) It.Value()->Destroy();
            It.RemoveCurrent();
            LastMonsterGrids.Remove(PrunedId);
            LastMonsterFacings.Remove(PrunedId);
            MonsterMovingAway.Remove(PrunedId);
        }
    }
}
