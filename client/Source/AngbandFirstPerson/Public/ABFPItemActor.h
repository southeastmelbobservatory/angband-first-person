#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "ABFPProtocol.h"
#include "ABFPItemActor.generated.h"

class UStaticMesh;
class UStaticMeshComponent;
class USceneComponent;
class UPointLightComponent;
class UMaterialInterface;
class UMaterialInstanceDynamic;
struct FABFPItemVisualEntry;

UCLASS(Blueprintable)
class ANGBANDFIRSTPERSON_API AABFPItemActor : public AActor
{
    GENERATED_BODY()

public:
    AABFPItemActor();

    void SetItemAppearance(const FString& Name, int32 CategoryId, int32 VariantId);
    void ApplyVisualEntry(const FABFPItemVisualEntry* Entry);
    void SetContactShadowMaterial(UMaterialInterface* ShadowMat);
    void UpdateEntityState(const FABFPEntity& Entity);

    UFUNCTION(BlueprintPure, Category="Angband|Item")
    FString GetItemName() const { return ItemName; }

protected:
    virtual void Tick(float DeltaSeconds) override;

    UFUNCTION(BlueprintImplementableEvent, Category="Angband|Item")
    void OnItemConfigured(const FABFPEntity& EntityData);

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components")
    TObjectPtr<USceneComponent> SceneRoot;

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components")
    TObjectPtr<UStaticMeshComponent> CustomMeshComp;

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components")
    TObjectPtr<UStaticMeshComponent> ContactShadowComp;

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components")
    TObjectPtr<UPointLightComponent> AccentLight;

private:
    void EnsureProceduralParts();
    void EnsureAccentLight();
    void EnsureRarityBeam();
    void EnsureCustomDynamicMaterials();
    void RefreshContactShadowSize();
    void ApplyItemVisualMetadata(const FABFPEntity& Entity);

    UPROPERTY(Transient) TObjectPtr<UStaticMesh> CachedSphereMesh;
    UPROPERTY(Transient) TObjectPtr<UStaticMesh> CachedConeMesh;
    UPROPERTY(Transient) TObjectPtr<UStaticMesh> CachedCylinderMesh;
    UPROPERTY(Transient) TObjectPtr<UStaticMesh> CachedPlaneMesh;
    UPROPERTY(Transient) TObjectPtr<UMaterialInterface> CachedBasicMat;
    UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> RarityBeamComp;
    UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> RarityBeamMat;
    UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Core;
    UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> ShardA;
    UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> ShardB;
    UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> CoreMaterial;
    UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> ShardMaterial;
    UPROPERTY(Transient) TArray<TObjectPtr<UMaterialInstanceDynamic>> CustomDynamicMaterials;

    FString ItemName;
    int32 ItemCategoryId = INDEX_NONE;
    int32 ItemVariantId = INDEX_NONE;
    int32 LastMetaPacked = INDEX_NONE;
    FLinearColor BaseColor = FLinearColor(0.08f, 0.52f, 0.72f);
    FLinearColor AccentGlowColor = FLinearColor(0.35f, 0.78f, 1.0f);
    float BaseAccentIntensity = 0.0f;
    bool bCatalogEmitLight = false;
    bool bCatalogFloatAndSpin = false;
    bool bIsArtifactItem = false;
    bool bIsEgoMagicItem = false;
    bool bIsCursedItem = false;
    bool bUsingCustomVisual = false;
    bool bFloatAndSpin = true;
    bool bHasContactShadowMat = false;
    bool bHasAppliedRestYaw = false;
    float BaseShadowScale = 0.72f;
    float BaseHeightZ = 38.0f;
    float Elapsed = 0.0f;
};
