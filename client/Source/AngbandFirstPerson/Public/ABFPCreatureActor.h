#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "ABFPProtocol.h"
#include "ABFPCreatureActor.generated.h"

class UStaticMesh;
class UStaticMeshComponent;
class USkeletalMeshComponent;
class USceneComponent;
class UMaterialInterface;
class UMaterialInstanceDynamic;
class UAnimSequenceBase;
class UAnimMontage;
class USoundBase;
struct FABFPCreatureVisualEntry;

UCLASS(Blueprintable)
class ANGBANDFIRSTPERSON_API AABFPCreatureActor : public AActor
{
    GENERATED_BODY()

public:
    AABFPCreatureActor();

    UFUNCTION(BlueprintCallable, Category="Angband|Creature")
    void PlayHitReaction(int32 Damage);

    UFUNCTION(BlueprintCallable, Category="Angband|Creature")
    void PlayAttackReaction();

    UFUNCTION(BlueprintCallable, Category="Angband|Creature")
    void PlayDeathReaction();

    UFUNCTION(BlueprintPure, Category="Angband|Creature")
    bool IsDying() const { return bDying; }

    UFUNCTION(BlueprintPure, Category="Angband|Creature")
    bool IsMoving() const { return bInterpolating; }

    UFUNCTION(BlueprintPure, Category="Angband|Creature")
    FString GetCreatureName() const { return CreatureName; }

    UFUNCTION(BlueprintPure, Category="Angband|Creature")
    int32 GetCurrentHitPoints() const { return CurrentHitPoints; }

    UFUNCTION(BlueprintPure, Category="Angband|Creature")
    int32 GetMaxHitPoints() const { return MaxHitPoints; }

    void SetTargetLocation(const FVector& Location, const FRotator& Rotation);
    void SetCreatureAppearance(const FString& Name, int32 KindId);
    void ApplyVisualEntry(const FABFPCreatureVisualEntry* Entry);
    void SetContactShadowMaterial(UMaterialInterface* ShadowMat);
    void SetIdleAnimationActive(bool bActive);
    void SetCastShadowsEnabled(bool bEnableShadows);
    void UpdateEntityState(const FABFPEntity& Entity);

protected:
    virtual void Tick(float DeltaSeconds) override;

    UFUNCTION(BlueprintImplementableEvent, Category="Angband|Creature")
    void OnCreatureConfigured(const FABFPEntity& EntityData);

    UFUNCTION(BlueprintImplementableEvent, Category="Angband|Creature")
    void OnCreatureMovementChanged(bool bIsMoving);

    UFUNCTION(BlueprintImplementableEvent, Category="Angband|Creature")
    void OnCreatureDamaged(int32 Damage, int32 RemainingHP, int32 MaxHP);

    UFUNCTION(BlueprintImplementableEvent, Category="Angband|Creature")
    void OnCreatureDied();

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components")
    TObjectPtr<USceneComponent> SceneRoot;

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components")
    TObjectPtr<USkeletalMeshComponent> SkeletalMeshComp;

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components")
    TObjectPtr<UStaticMeshComponent> CustomStaticMeshComp;

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components")
    TObjectPtr<UStaticMeshComponent> ContactShadowComp;

private:
    void EnsureProceduralParts();
    void EnsureHealthBar();
    void SetProceduralPartsVisible(bool bVisible);
    void RefreshContactShadowSize();
    void RefreshTickState();
    void UpdateHealthBar();
    void UpdateSkeletalAnimationState(float DeltaSeconds);
    void PlaySkeletalOneShot(UAnimSequenceBase* Clip, uint8 NewState, float MinHoldSeconds, float MaxOneShotSeconds = 0.65f);
    float ComputeFloorSafeLiftZ(const FRotator& ComposedRot, const FVector& AppliedScale,
        const FVector& BaseLocOffset, float MinClearanceZ) const;
    float ComputeGroundedScaleOffsetZ(const FVector& BaseLoc, const FVector& BaseScale,
        float TotalZScaleMul) const;
    void ApplyVariantMetadata(const FString& Name, int32 VariantId, int32 CategoryId);
    void ConfigureCreatureAccessory(const FString& LowerName);

    UPROPERTY(Transient) TObjectPtr<UStaticMesh> CachedSphereMesh;
    UPROPERTY(Transient) TObjectPtr<UStaticMesh> CachedCylinderMesh;
    UPROPERTY(Transient) TObjectPtr<UStaticMesh> CachedConeMesh;
    UPROPERTY(Transient) TObjectPtr<UStaticMesh> CachedCubeMesh;
    UPROPERTY(Transient) TObjectPtr<UStaticMesh> CachedPlaneMesh;
    UPROPERTY(Transient) TObjectPtr<UMaterialInterface> CachedBasicMat;

    UPROPERTY() TObjectPtr<USceneComponent> HealthBarRoot;
    UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> HealthBarBg;
    UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> HealthBarFill;
    UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> HealthBarFillMat;
    UPROPERTY(Transient) TObjectPtr<USceneComponent> AccessoryRoot;
    UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> AccessoryParts;
    UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> AccessoryMat;

    UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Body;
    UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Head;
    UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> LeftArm;
    UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> RightArm;
    UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> LeftLeg;
    UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> RightLeg;
    UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> LeftEye;
    UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> RightEye;
    UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Tail;
    UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> LeftWing;
    UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> RightWing;
    UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> LeftHorn;
    UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> RightHorn;
    UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> CreatureMaterial;
    UPROPERTY(Transient) TArray<TObjectPtr<UMaterialInstanceDynamic>> VariantDynamicMaterials;
    UPROPERTY(Transient) TObjectPtr<UAnimSequenceBase> ActiveIdleAnim;
    UPROPERTY(Transient) TObjectPtr<UAnimSequenceBase> ActiveWalkAnim;
    UPROPERTY(Transient) TObjectPtr<UAnimSequenceBase> ActiveAttackAnim;
    UPROPERTY(Transient) TObjectPtr<UAnimSequenceBase> ActiveHitAnim;
    UPROPERTY(Transient) TObjectPtr<UAnimSequenceBase> ActiveDeathAnim;
    UPROPERTY(Transient) TObjectPtr<UAnimMontage> ActiveHitMontage;
    UPROPERTY(Transient) TObjectPtr<UAnimMontage> ActiveDeathMontage;
    UPROPERTY(Transient) TObjectPtr<USoundBase> ActiveHitSound;
    UPROPERTY(Transient) TObjectPtr<USoundBase> ActiveDeathSound;

    FString CreatureName;
    int32 CreatureKindId = INDEX_NONE;
    int32 AppliedVariantId = INDEX_NONE;
    FString AppliedVariantName;
    FVector VariantScaleMul = FVector::OneVector;
    FLinearColor VariantTintColor = FLinearColor::White;
    FLinearColor BaseRimColor = FLinearColor(0.24f, 0.20f, 0.16f, 1.0f);
    float BaseRimStrength = 0.12f;
    bool bVariantHasTint = false;
    bool bIsUniqueBoss = false;
    bool bAttrMulti = false;
    bool bAttrClear = false;
    bool bAttrFlicker = false;
    bool bAttrInvisible = false;
    bool bStatusAsleep = false;
    bool bStatusAfraid = false;
    bool bStatusConfused = false;
    bool bStatusStunned = false;
    bool bStatusHeld = false;
    bool bCustomRimDirty = false;
    int32 CurrentHitPoints = 0;
    int32 MaxHitPoints = 0;
    bool bUsingCustomVisual = false;
    bool bUsingSkeletalVisual = false;
    bool bUsingAnimBlueprint = false;
    bool bHasCachedLocalBounds = false;
    bool bIdleAnimActive = false;
    bool bFloatingSpecies = false;
    bool bWingedSpecies = false;
    bool bSlitherSpecies = false;
    bool bStationaryFloraSpecies = false;
    bool bHoppingSpecies = false;
    bool bScuttlingSpecies = false;
    bool bHasContactShadowMat = false;
    bool bHasSentAnimFacing = false;
    FVector LastAnimFacingSent = FVector::ZeroVector;
    float LastAnimStridePhaseSent = -1000.0f;
    float LastAnimStrideAmpSent = -1.0f;
    float LastAnimSlitherAmpSent = -1.0f;
    float LastAnimWingAmpSent = -1.0f;
    float LastAnimAttackSent = -1.0f;
    uint8 AccessoryKind = 0; /* 0=None, 1=BossCrownHalo, 2=ArcaneSpellOrb, 3=EliteShieldCrest */
    uint8 ActiveSkelAnimState = 0; /* 0=None, 1=Idle, 2=Walk, 3=Attack, 4=Hit, 5=Death */
    uint8 DeathFallStyle = 0; /* 0=BackTopple, 1=SideTopple, 2=BellyUpFlip */
    float CachedMeshTopZ = 185.0f;
    FVector CachedLocalBoundsMin = FVector(-35.0f, -35.0f, 0.0f);
    FVector CachedLocalBoundsMax = FVector(35.0f, 35.0f, 165.0f);
    FVector BaseAccessoryLocation = FVector::ZeroVector;
    FVector BaseCustomLocation = FVector::ZeroVector;
    FRotator BaseCustomRotation = FRotator::ZeroRotator;
    FVector BaseCustomScale = FVector::OneVector;
    FVector BaseSkeletalLocation = FVector::ZeroVector;
    FRotator BaseSkeletalRotation = FRotator::ZeroRotator;
    FVector BaseSkeletalScale = FVector::OneVector;
    float BaseShadowScale = 1.35f;
    float AnimPhaseOffset = 0.0f;
    float AttackLungeSeconds = 0.0f;
    float AttackDuration = 0.36f;
    float HitDuration = 0.28f;
    float HitRecoilSign = 1.0f;
    float OneShotAnimRemaining = 0.0f;
    float WalkGraceSeconds = 0.0f;
    float MoveStrideBlend = 0.0f;
    float StridePhase = 0.0f;
    float SmoothedTurnBank = 0.0f;
    float DeathRollSign = 1.0f;
    bool bDeathUsesSkeletalClip = false;
    FVector LastMotionOffset = FVector::ZeroVector;
    FRotator LastMotionRotDelta = FRotator::ZeroRotator;
    FVector DeathStartOffset = FVector::ZeroVector;
    FRotator DeathStartRotDelta = FRotator::ZeroRotator;
    FLinearColor BaseColor = FLinearColor(0.12f, 0.19f, 0.11f);
    FVector BaseBodyScale = FVector(0.48f, 0.38f, 0.66f);
    FVector BaseHeadScale = FVector(0.30f, 0.29f, 0.32f);
    FVector BaseBodyLocation = FVector(0, 0, 105);
    FVector BaseHeadLocation = FVector(0, 0, 205);
    bool bDying = false;
    float DeathSeconds = 0.0f;
    float DeathDuration = 1.45f;
    float Elapsed = 0.0f;
    float DamageFlashSeconds = 0.0f;
    FVector TargetLocation = FVector::ZeroVector;
    FRotator TargetRotation = FRotator::ZeroRotator;
    bool bInterpolating = false;
    bool bTurning = false;
};
