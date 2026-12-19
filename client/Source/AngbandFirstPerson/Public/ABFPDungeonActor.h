#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "ABFPProtocol.h"
#include "ABFPDungeonActor.generated.h"

class UInstancedStaticMeshComponent;
class USceneComponent;
class UAudioComponent;
class UExponentialHeightFogComponent;
class USkyLightComponent;
class USkyAtmosphereComponent;
class UDirectionalLightComponent;
class UPointLightComponent;
class UPostProcessComponent;
class UMaterialInterface;
class UMaterialInstanceDynamic;
class UStaticMesh;
class UStaticMeshComponent;
class UTextRenderComponent;
class UTexture2D;
class UABFPVisualCatalog;
struct FABFPMeshVariant;

UENUM()
enum class EABFPWeaponImpactStyle : uint8
{
    Slash = 0,     /* Swords, cutlasses, scimitars, katanas: diagonal silver-gold blade arc + steel sparks */
    Pierce = 1,    /* Daggers, spears, arrows/bolts: razor forward piercing streak + crisp burst */
    Crush = 2,     /* Maces, hammers, flails, clubs, staves: radial kinetic shockwave disc + impact burst */
    Cleave = 3,    /* Axes, halberds, pickaxes: heavy X-cross cleave + crimson-gold sparks */
    FireBrand = 4, /* Flaming / fire weapons or fire spells: molten fire explosion burst */
    ColdBrand = 5, /* Frost / cold weapons or ice spells: icy cyan crystal shard cross burst */
    ElecBrand = 6, /* Lightning / shock weapons or lightning spells: electric cyan-white bolt flash */
    AcidPois = 7,  /* Acid / venom weapons or caustic spells: emerald-lime caustic splash */
    HolyArcane = 8 /* Holy Avenger / blessed / Westernesse / arcane: radiant gold-white starburst */
};

USTRUCT()
struct FABFPActiveProjectile
{
    GENERATED_BODY()

    UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Mesh = nullptr;
    UPROPERTY(Transient) TObjectPtr<UPointLightComponent> Light = nullptr;
    UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> Material = nullptr;
    FVector StartPos = FVector::ZeroVector;
    FVector EndPos = FVector::ZeroVector;
    FVector BaseScale = FVector(0.25f);
    float Elapsed = 0.0f;
    float Duration = 0.24f;
    bool bIsExplosion = false;
    bool bActive = false;
};

USTRUCT()
struct FABFPActiveSpellRing
{
    GENERATED_BODY()

    UPROPERTY(Transient) TObjectPtr<USceneComponent> Root = nullptr;
    UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Segments;
    UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> Material = nullptr;
    UPROPERTY(Transient) TObjectPtr<UPointLightComponent> Light = nullptr;
    float Elapsed = 0.0f;
    float Duration = 0.56f;
    float StartScale = 0.35f;
    float EndScale = 2.45f;
    float BaseLightIntensity = 5.5f;
    float SpinSpeed = 120.0f;
    bool bActive = false;
};

USTRUCT()
struct FABFPActiveHitEffect
{
    GENERATED_BODY()

    UPROPERTY(Transient) TObjectPtr<USceneComponent> Root = nullptr;
    UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> PrimaryMesh = nullptr;
    UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> SecondaryMesh = nullptr;
    UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> TertiaryMesh = nullptr;
    UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> PrimaryMat = nullptr;
    UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> AccentMat = nullptr;
    UPROPERTY(Transient) TObjectPtr<UPointLightComponent> Light = nullptr;
    EABFPWeaponImpactStyle Style = EABFPWeaponImpactStyle::Slash;
    FVector AnchorPos = FVector::ZeroVector;
    FRotator ImpactRot = FRotator::ZeroRotator;
    float Elapsed = 0.0f;
    float Duration = 0.24f;
    float BaseLightIntensity = 9.0f;
    float SlashSign = 1.0f;
    float IntensityScale = 1.0f;
    bool bActive = false;
};

USTRUCT()
struct FABFPMeshPoolEntry
{
    GENERATED_BODY()

    UPROPERTY(Transient) TObjectPtr<UInstancedStaticMeshComponent> Component = nullptr;
    UPROPERTY(Transient) FVector LocationOffset = FVector::ZeroVector;
    UPROPERTY(Transient) FRotator RotationOffset = FRotator::ZeroRotator;
    UPROPERTY(Transient) FVector Scale = FVector::OneVector;
};

UCLASS(Blueprintable)
class ANGBANDFIRSTPERSON_API AABFPDungeonActor : public AActor
{
    GENERATED_BODY()

public:
    AABFPDungeonActor();

    UFUNCTION(BlueprintCallable, Category="Angband")
    void SetVisualCatalog(UABFPVisualCatalog* InCatalog);

    UFUNCTION(BlueprintCallable, Category="Angband")
    void ApplySnapshot(const FABFPSnapshot& Snapshot);

    void SetPlayerWeaponImpactStyle(EABFPWeaponImpactStyle InStyle) { ActiveWeaponImpactStyle = InStyle; }
    void SpawnSpellEffectRing(const FVector& WorldPos, const FLinearColor& Color,
        float StartScale = 0.35f, float EndScale = 2.45f, float Duration = 0.56f, float LightIntensity = 5.5f);
    void SetLockedTargetVisual(bool bVisible, const FVector& WorldPos, bool bClearLineOfFire, bool bIsUnique);

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Dungeon")
    float CellSize = 400.0f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Dungeon")
    float WallHeight = 320.0f;

protected:
    virtual void Tick(float DeltaSeconds) override;

private:
    FVector GridToWorld(int32 X, int32 Y) const;
    void ConfigureMeshPool(
        TArray<FABFPMeshPoolEntry>& Pool,
        const TArray<FABFPMeshVariant>& Variants,
        UMaterialInterface* OverrideMat,
        bool bCastShadow,
        const FString& Prefix,
        const FLinearColor* DynamicTint = nullptr);
    void ConfigureSingleLayer(
        UInstancedStaticMeshComponent* Component,
        const FABFPMeshVariant& Variant,
        UStaticMesh* FallbackMesh,
        UMaterialInterface* FallbackMat,
        UMaterialInterface* OverrideMat);
    void ApplyTerrainVisualsForDepth(int32 DungeonDepth);
    void EnsureLightFieldTexture();
    UMaterialInterface* WrapLightFieldMaterial(UMaterialInterface* BaseMat);
    void SyncLightFieldMaterialParams();
    void UpdateLightFieldTexture(const FABFPSnapshot& Snapshot,
        const TMap<FIntPoint, const FABFPCell*>& CellMap,
        const TSet<FIntPoint>& MonsterOccupiedCells);
    void UpdateDynamicRoomLights(const FABFPSnapshot& Snapshot,
        const TMap<FIntPoint, const FABFPCell*>& CellMap,
        TMap<UInstancedStaticMeshComponent*, TArray<FTransform>>& PendingBatches);
    void EnsureRoomLightPool(int32 DesiredCount);
    void EnsureProjectilePool(int32 PoolSize);
    void SpawnProjectileEffect(const FABFPEvent& Event);
    void SpawnImpactFlash(const FVector& WorldPos, const FLinearColor& Color,
        float MaxRadiusScale, float Duration, float LightIntensity = 10.0f);
    void TickActiveProjectiles(float DeltaSeconds);
    void EnsureSpellRingPool(int32 PoolSize);
    void TickActiveSpellRings(float DeltaSeconds);
    void EnsureHitEffectPool(int32 PoolSize);
    void SpawnWeaponHitEffect(const FVector& HitPos, const FVector& AttackerPos,
        EABFPWeaponImpactStyle Style, bool bIsLethal = false);
    void TickActiveHitEffects(float DeltaSeconds);

    UPROPERTY() TObjectPtr<USceneComponent> SceneRoot;
    UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Floors;
    UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> RememberedFloors;
    UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Ceilings;
    UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> RememberedCeilings;
    UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Walls;
    UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> RememberedWalls;
    UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Veins;
    UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> RememberedVeins;
    UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> DoorFrames;
    UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> DoorsClosed;
    UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> DoorsOpen;
    UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> DoorsBroken;
    UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> StairsUp;
    UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> StairsDown;
    UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Rubble;
    UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Shops;
    UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Traps;
    UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> LavaFloors;
    UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> WallTorches;
    UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> TorchFlames;
    UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> DarknessShroud;
    UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> DarknessBridgeFloors;
    UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> DarknessBridgeCeilings;

    UPROPERTY(Transient) TArray<TObjectPtr<UMaterialInterface>> DynamicPoolMaterials;
    UPROPERTY(Transient) TObjectPtr<UTexture2D> LightFieldTexture;
    UPROPERTY(Transient) TArray<TObjectPtr<UMaterialInstanceDynamic>> LightFieldMaterials;
    UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> DarknessShroudDynamicMat;
    TMap<const UMaterialInterface*, UMaterialInstanceDynamic*> LightFieldMidLookup;
    FLinearColor ActiveBiomeShadowTint = FLinearColor(0.76f, 0.86f, 1.15f, 1.0f);
    FLinearColor ActiveBiomeStoneTint = FLinearColor(0.96f, 0.94f, 0.90f, 1.0f);
    FLinearColor ActiveBiomeFogColor = FLinearColor(0.0020f, 0.0026f, 0.0044f, 1.0f);
    int32 LightFieldOriginX = 0;
    int32 LightFieldOriginY = 0;
    bool bLightFieldShaderActive = false;

    UPROPERTY(Transient) TArray<FABFPMeshPoolEntry> CustomFloorPools;
    UPROPERTY(Transient) TArray<FABFPMeshPoolEntry> CustomRememberedFloorPools;
    UPROPERTY(Transient) TArray<FABFPMeshPoolEntry> CustomCeilingPools;
    UPROPERTY(Transient) TArray<FABFPMeshPoolEntry> CustomWallPools;
    UPROPERTY(Transient) TArray<FABFPMeshPoolEntry> CustomRememberedWallPools;
    UPROPERTY(Transient) TArray<FABFPMeshPoolEntry> CustomVeinPools;
    UPROPERTY(Transient) TArray<FABFPMeshPoolEntry> CustomRememberedVeinPools;
    UPROPERTY(Transient) TArray<FABFPMeshPoolEntry> CustomPillarPools;
    UPROPERTY(Transient) TArray<FABFPMeshPoolEntry> CustomWallDecorPools;

    UPROPERTY() TObjectPtr<UExponentialHeightFogComponent> DungeonFog;
    UPROPERTY() TObjectPtr<UAudioComponent> DungeonAmbientAudio;
    UPROPERTY() TObjectPtr<USkyLightComponent> AmbientSky;
    UPROPERTY() TObjectPtr<USkyAtmosphereComponent> TownSky;
    UPROPERTY() TObjectPtr<UDirectionalLightComponent> TownSunLight;
    UPROPERTY() TObjectPtr<UDirectionalLightComponent> TownSkyFillLight;
    UPROPERTY() TObjectPtr<UStaticMeshComponent> TownGroundSkirt;
    UPROPERTY() TObjectPtr<UPostProcessComponent> AtmospherePostProcess;
    UPROPERTY(Transient) TArray<TObjectPtr<UPointLightComponent>> RoomLights;
    UPROPERTY(Transient) TArray<float> RoomLightPhases;
    TArray<float> RoomLightBaseIntensities;
    UPROPERTY(Transient) TArray<TObjectPtr<UTextRenderComponent>> ShopSignPool;
    TMap<FIntPoint, FString> KnownShopNames;
    FLinearColor ActiveBiomeTorchColor = FLinearColor(1.0f, 0.62f, 0.28f);

    UPROPERTY(Transient) TObjectPtr<UStaticMesh> FallbackCubeMesh;
    UPROPERTY(Transient) TObjectPtr<UStaticMesh> FallbackSphereMesh;
    UPROPERTY(Transient) TObjectPtr<UMaterialInterface> FallbackFlameMat;
    UPROPERTY(Transient) TObjectPtr<UMaterialInterface> FallbackFloorMat;
    UPROPERTY(Transient) TObjectPtr<UMaterialInterface> FallbackMemoryFloorMat;
    UPROPERTY(Transient) TObjectPtr<UMaterialInterface> FallbackCeilingMat;
    UPROPERTY(Transient) TObjectPtr<UMaterialInterface> FallbackWallMat;
    UPROPERTY(Transient) TObjectPtr<UMaterialInterface> FallbackMemoryWallMat;
    UPROPERTY(Transient) TObjectPtr<UMaterialInterface> FallbackVeinMat;
    UPROPERTY(Transient) TObjectPtr<UMaterialInterface> FallbackDoorFrameMat;
    UPROPERTY(Transient) TObjectPtr<UMaterialInterface> FallbackDoorMat;
    UPROPERTY(Transient) TObjectPtr<UMaterialInterface> FallbackUpStairMat;
    UPROPERTY(Transient) TObjectPtr<UMaterialInterface> FallbackDownStairMat;
    UPROPERTY(Transient) TObjectPtr<UMaterialInterface> FallbackRubbleMat;
    UPROPERTY(Transient) TObjectPtr<UMaterialInterface> FallbackShopMat;
    UPROPERTY(Transient) TObjectPtr<UMaterialInterface> FallbackTrapMat;
    UPROPERTY(Transient) TObjectPtr<UMaterialInterface> FallbackLavaMat;
    UPROPERTY(Transient) TObjectPtr<UMaterialInterface> FallbackTorchMat;
    UPROPERTY(Transient) TObjectPtr<UMaterialInterface> DarknessShroudMat;
    UPROPERTY(Transient) TObjectPtr<UMaterialInterface> TownGroundSkirtMat;

    UPROPERTY(Transient) TObjectPtr<UABFPVisualCatalog> VisualCatalog;
    UPROPERTY(Transient) TMap<int64, TObjectPtr<AActor>> SpawnedEntities;
    TMap<int64, FIntPoint> LastMonsterGrids;
    TMap<int64, FRotator> LastMonsterFacings;
    TMap<int64, bool> MonsterMovingAway;
    UPROPERTY(Transient) TArray<FABFPActiveProjectile> ActiveProjectiles;
    UPROPERTY(Transient) TArray<FABFPActiveSpellRing> ActiveSpellRings;
    UPROPERTY(Transient) TArray<FABFPActiveHitEffect> ActiveHitEffects;
    UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> TargetRingMesh;
    UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> TargetRingMat;
    float TargetRingElapsed = 0.0f;
    bool bTargetRingVisible = false;
    UPROPERTY(Transient) TObjectPtr<UMaterialInterface> BaseShapeMat;

    EABFPWeaponImpactStyle ActiveWeaponImpactStyle = EABFPWeaponImpactStyle::Slash;
    int32 HitSlashCounter = 0;
    int32 LastDepth = INDEX_NONE;
    int32 ConfiguredVisualDepthCategory = INDEX_NONE;
    uint64 LastTerrainSignature = 0;
    bool bHasBuiltTerrainOnce = false;
    float FlickerElapsed = 0.0f;
    float FlickerUpdateAccum = 0.0f;
    TSet<FString> LoggedVisualAuditKeys;
};
