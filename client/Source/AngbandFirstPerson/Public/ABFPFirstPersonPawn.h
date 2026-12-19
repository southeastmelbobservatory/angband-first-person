#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Pawn.h"
#include "HAL/PlatformProcess.h"
#include "ABFPProtocol.h"
#include "ABFPNetworkClient.h"
#include "ABFPFirstPersonPawn.generated.h"

class UCameraComponent;
class USceneComponent;
class UPointLightComponent;
class UStaticMeshComponent;
class AABFPDungeonActor;
class UABFPVisualCatalog;

struct FABFPCombatCallout
{
    FVector WorldLocation = FVector::ZeroVector;
    FString Text;
    FLinearColor Color = FLinearColor::White;
    float Age = 0.0f;
    float Duration = 1.05f;
    float Scale = 1.05f;
    bool bScreenCentered = false;
};

struct FABFPHotbarSlot
{
    bool bBound = false;
    bool bIsSpell = false;
    int32 SpellIndex = INDEX_NONE;
    int32 ItemCategoryId = 0;
    FString MatchName;
    FString ShortLabel;
    FLinearColor Accent = FLinearColor(0.76f, 0.72f, 0.56f);
};

UCLASS(Config=Game, Blueprintable)
class ANGBANDFIRSTPERSON_API AABFPFirstPersonPawn : public APawn
{
    GENERATED_BODY()

public:
    AABFPFirstPersonPawn();

    UFUNCTION(BlueprintPure, Category="Angband|State")
    const FABFPSnapshot& GetCurrentSnapshot() const { return CurrentSnapshot; }

    UFUNCTION(BlueprintPure, Category="Angband|State")
    const TArray<FABFPMessage>& GetMessageHistory() const { return MessageHistory; }

    UFUNCTION(BlueprintPure, Category="Angband|State")
    bool IsLiveMode() const { return bLiveMode; }

    UFUNCTION(BlueprintPure, Category="Angband|State")
    bool IsWaitingForManagedHost() const { return bWaitingForManagedHost; }

    UFUNCTION(BlueprintPure, Category="Angband|State")
    bool IsFullscreenWindowMode() const;

    UFUNCTION(BlueprintPure, Category="Angband|State")
    bool HasAuthoritativeState() const { return bHaveAuthoritativeState; }

    UFUNCTION(BlueprintPure, Category="Angband|State")
    bool IsAwaitingServerTurn() const { return bAwaitingServerTurn; }

    UFUNCTION(BlueprintPure, Category="Angband|State")
    bool IsRunModeEnabled() const { return bRunModeEnabled; }

    UFUNCTION(BlueprintPure, Category="Angband|State")
    bool IsRunning() const { return bIsRunning; }

    UFUNCTION(BlueprintPure, Category="Angband|State")
    bool IsAutoExploring() const { return bAutoExploring; }

    UFUNCTION(BlueprintPure, Category="Angband|State")
    bool IsSmartResting() const { return bSmartResting; }

    UFUNCTION(BlueprintPure, Category="Angband|State")
    int32 GetEquippedLightFuelTurns() const { return EquippedLightFuelTurns; }

    UFUNCTION(BlueprintPure, Category="Angband|State")
    const FString& GetEquippedLightLabel() const { return EquippedLightLabel; }

    UFUNCTION(BlueprintPure, Category="Angband|State")
    int32 GetMessageScrollOffset() const { return MessageScrollOffset; }

    const TArray<FABFPHotbarSlot>& GetHotbarSlots() const { return HotbarSlots; }
    int32 ResolveHotbarItemQuantity(const FABFPHotbarSlot& Slot, bool* OutCanUse = nullptr) const;

    UFUNCTION(BlueprintPure, Category="Angband|State")
    float GetDamageFlashAlpha() const { return FMath::Clamp(PlayerDamageFlashSeconds / 0.35f, 0.0f, 1.0f); }

    const TArray<FABFPCombatCallout>& GetCombatCallouts() const { return CombatCallouts; }

    UFUNCTION(BlueprintPure, Category="Angband|State")
    float GetThreatIndicatorAlpha() const { return FMath::Clamp(ThreatIndicatorSeconds / 1.55f, 0.0f, 1.0f); }

    UFUNCTION(BlueprintPure, Category="Angband|State")
    float GetThreatWorldYaw() const { return ThreatWorldYaw; }

    UFUNCTION(BlueprintPure, Category="Angband|State")
    bool IsHelpVisible() const { return bShowHelpOverlay; }

    UFUNCTION(BlueprintPure, Category="Angband|State")
    bool IsMinimapExpanded() const { return bExpandedMinimap; }

    const TMap<FIntPoint, EABFPTerrain>& GetExploredLevelMap() const { return ExploredLevelMap; }

    UFUNCTION(BlueprintPure, Category="Angband|State")
    EABFPMenuMode GetActiveMenu() const { return ActiveMenu; }

    UFUNCTION(BlueprintPure, Category="Angband|State")
    int32 GetSelectedMenuIndex() const { return SelectedMenuIndex; }

    UFUNCTION(BlueprintPure, Category="Angband|State")
    int32 GetBirthFocusColumn() const { return BirthFocusColumn; }

    UFUNCTION(BlueprintPure, Category="Angband|State")
    int32 GetBirthSelectedStat() const { return BirthSelectedStat; }

    UFUNCTION(BlueprintPure, Category="Angband|State")
    const FString& GetBirthDraftName() const { return BirthDraftName; }

    UFUNCTION(BlueprintPure, Category="Angband|State")
    int32 GetLastCastSpellIndex() const { return LastCastSpellIndex; }

    UFUNCTION(BlueprintPure, Category="Angband|State")
    int64 GetLockedTargetId() const { return LockedTargetId; }

    const FABFPEntity* GetActiveRangedTarget(bool* OutIsManualLock = nullptr) const;
    bool HasClearLineOfFireTo(int32 TargetX, int32 TargetY, FString* OutBlocker = nullptr) const;
    const FABFPSpellEntry* GetQuickCastSpell() const;
    const FABFPMonsterLore& GetActiveMonsterLore() const { return ActiveMonsterLore; }

    UFUNCTION(BlueprintPure, Category="Angband|State")
    bool IsFreeLooking() const { return bFreeLooking; }

    UFUNCTION(BlueprintPure, Category="Angband|State")
    FIntPoint GetFacingGridDelta() const;

    UFUNCTION(BlueprintPure, Category="Angband|State")
    int32 GetFacingKeypadDirection() const;

    UFUNCTION(BlueprintPure, Category="Angband|State")
    float GetFacingYawDegrees() const { return TargetControlYaw; }

    UFUNCTION(BlueprintPure, Category="Angband|Visuals")
    UABFPVisualCatalog* GetVisualCatalog() const { return LoadedVisualCatalog; }

    UFUNCTION(BlueprintCallable, Category="Angband|Presentation")
    void PlayPlayerAttackSwing();

    void PlayPlayerSpellCast();
    void PlayPlayerRangedShot();

    TArray<int32> GetMenuInventoryIndices(bool bEquippedOnly) const;

protected:
    virtual void BeginPlay() override;
    virtual void Tick(float DeltaSeconds) override;
    virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
    virtual void SetupPlayerInputComponent(UInputComponent* PlayerInputComponent) override;

    UFUNCTION(BlueprintImplementableEvent, Category="Angband|Presentation")
    void OnPlayerAttackSwing();

    UFUNCTION(BlueprintImplementableEvent, Category="Angband|Presentation")
    void OnPlayerDamaged(int32 Damage);

    UPROPERTY(Config, EditAnywhere, BlueprintReadWrite, Category="Angband|Connection")
    FString HostAddress = TEXT("127.0.0.1");

    UPROPERTY(Config, EditAnywhere, BlueprintReadWrite, Category="Angband|Connection")
    int32 HostPort = 47652;

    /** When true (default), automatically launch a bundled native AngbandHost/angband-host.exe if no local host is running. */
    UPROPERTY(Config, EditAnywhere, BlueprintReadWrite, Category="Angband|Connection")
    bool bAutoLaunchLocalHost = true;

    /**
     * Optional DataAsset mapping Angband terrain, monsters, and items to
     * high-fidelity Static/Skeletal Meshes, Materials, and Audio.
     * Can be set in a Pawn Blueprint or in Config/DefaultGame.ini.
     */
    UPROPERTY(Config, EditAnywhere, BlueprintReadWrite, Category="Angband|Visuals")
    TSoftObjectPtr<UABFPVisualCatalog> VisualCatalogAsset;

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components")
    TObjectPtr<USceneComponent> SceneRoot;

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components")
    TObjectPtr<UCameraComponent> Camera;

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components")
    TObjectPtr<UPointLightComponent> Lantern;

    /** Dedicated soft fill light on Lighting Channel 1 so held weapons/torches get rich
     *  sculptural torchlight without blowing out pure white from the close high-intensity world Lantern. */
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components")
    TObjectPtr<UPointLightComponent> ViewModelFillLight;

    /** Mount point for the right-hand first-person weapon mesh. */
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components")
    TObjectPtr<USceneComponent> ViewModelMount;

    /** Mount point for the left-hand first-person lantern mesh. */
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components")
    TObjectPtr<USceneComponent> LanternMount;

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components")
    TObjectPtr<UStaticMeshComponent> HeldWeaponMesh;

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components")
    TObjectPtr<UStaticMeshComponent> HeldLanternMesh;

    /** Glowing flame overlay attached to HeldLanternMesh when carrying a lit wooden torch. */
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components")
    TObjectPtr<UStaticMeshComponent> HeldTorchFlameMesh;

private:
    void MoveForward();
    void MoveBackward();
    void TurnLeft();
    void TurnRight();
    void StrafeLeft();
    void StrafeRight();
    void QuickTurnLeft90();
    void QuickTurnRight90();
    void ToggleRun();
    void ToggleAutoExplore();
    void StartSmartRest();
    void ToggleCharacterSheet();
    void ScrollMessageLogUp();
    void ScrollMessageLogDown();
    void InteractForward();
    void PrimaryContextAction();
    void ExecuteHotbarSlot(int32 SlotIdx);
    void PinSelectedToHotbar(int32 SlotIdx);
    void ExecuteInventoryItem(const FABFPInventoryItem& Item);
    void StopAutoExplore(const FString& Reason = FString());
    void StopSmartRest(const FString& Reason = FString());
    bool ComputeNextAutoExploreStep(int32& OutDX, int32& OutDY) const;
    void ExecuteAutoExploreStep();
    void ExecuteSmartRestStep();
    void EvaluatePostStepAutomation(const TArray<FABFPEvent>& StepEvents, bool bLevelChanged);
    void UpdateFuelFromEquipment(const FABFPInventoryItem* EquippedLight);
    void SyncLockedTargetRing();
    void WaitTurn();
    void GoUp();
    void GoDown();
    void AutoPickup();
    void ToggleHelp();
    void ToggleMinimap();
    void ToggleInventory();
    void ToggleEquipment();
    void ToggleShop();
    void ToggleSpells();
    void QuickFire();
    void QuickCast();
    void NewCharacter();
    void QuickSave();
    void ToggleSaves();
    void ToggleMonsterLore();
    void RequestInspectActiveTarget();
    void QuickQuaff();
    void QuickEscape();
    void QuickEat();
    void RestTurn();
    void MenuConfirm();
    void MenuUseSelected();
    void MenuWieldSelected();
    void MenuTakeOffSelected();
    void MenuDropSelected();
    void MenuRefillSelected();
    void MenuThrowSelected();
    void MenuTab();
    void MenuClose();
    void ToggleFullscreenMode();
    void SaveAndQuitGame();

    bool FindBundledHostExecutable(FString& OutExePath, FString& OutWorkingDir) const;
    FString ResolveBundledPlayerName(const FString& UserDir, const FString& SaveDir) const;
    bool TryLaunchBundledHost();
    void ShutdownManagedHost();
    void ApplyStandaloneDisplayDefaults();

    void CycleRangedTarget();
    FString BuildAimSuffix() const;
    bool IsTypingCharacterName() const;
    void TickCharacterNameInput();
    bool IsLetterMenuActive() const;
    void TickMenuLetterInput();
    void SelectMenuItemByLetter(TCHAR Letter);
    void SelectMenuItemByDigit(TCHAR Digit);
    void ExecuteQuickSave();
    void ExecuteNewCharacter();
    void OpenDemoCharacterCreation();
    void RecalcDemoBirthStats();
    void MoveMenuSelection(int32 Delta);
    int32 GetActiveMenuItemCount() const;
    void ClampSelectedMenuIndex();
    void ConfigureFirstPersonViewModels();
    void ApplyViewModelVariant(UStaticMeshComponent* MeshComp, const struct FABFPMeshVariant& Variant);
    void UpdateEquippedViewModels(bool bForceRefresh = false);
    void UpdateExploredLevelMap(bool bResetMap);

    void SendSimpleCommand(const FString& Command);
    void MoveRelative(FVector2D LocalDirection);
    void StartRun(int32 DX, int32 DY);
    void StopRunning(const FString& Reason = FString());
    void CaptureRunBaseline();
    EABFPTerrain GetKnownTerrainAt(int32 X, int32 Y) const;
    bool IsKnownWalkableForRun(int32 X, int32 Y) const;
    bool FindTunnelTurnDirection(int32& OutDX, int32& OutDY, FString& OutStopReason) const;
    bool CheckPreStepRunObstacle(int32 NextX, int32 NextY, FString& OutReason) const;
    void EvaluatePostStepRunStop(const TArray<FABFPEvent>& StepEvents, bool bLevelChanged);
    void ExecuteRunStep();
    const FABFPCell* FindCellAt(int32 X, int32 Y) const;
    const FABFPEntity* FindEntityAt(int32 X, int32 Y, EABFPEntityType Type) const;
    void StartOfflineShowcase();
    void BuildDemoSnapshot();
    void TryDemoStep(int32 DX, int32 DY);
    void TryDemoInteract(int32 DX, int32 DY);
    void AddStatusMessage(const FString& Text);
    void AppendMessages(const TArray<FABFPMessage>& NewMessages);
    void AddCombatCallout(const FVector& WorldLoc, const FString& Text, const FLinearColor& Color,
        float Duration = 1.05f, float Scale = 1.05f, bool bScreenCentered = false);
    static FString DirectionCommandName(const TCHAR* Prefix, int32 DX, int32 DY);
    static float YawForGridDelta(int32 DX, int32 DY);
    static bool IsSolidWallForRun(EABFPTerrain Terrain);
    static bool IsBreakFeatureForRun(EABFPTerrain Terrain);
    static void GetFlankDeltas(const FIntPoint& Dir, FIntPoint& OutLeft, FIntPoint& OutRight);

    UPROPERTY(Transient) TObjectPtr<UABFPVisualCatalog> LoadedVisualCatalog;
    UPROPERTY() TObjectPtr<AABFPDungeonActor> Dungeon;

    FABFPSnapshot CurrentSnapshot;
    FABFPMonsterLore ActiveMonsterLore;
    TArray<FABFPMessage> MessageHistory;
    FVector TargetPawnLocation = FVector::ZeroVector;
    float TargetControlYaw = -90.0f;
    float CurrentControlYaw = -90.0f;
    float FreeLookYawOffset = 0.0f;
    float FreeLookPitchOffset = 0.0f;
    bool bFreeLooking = false;
    bool bPrevAppliedFreeLook = false;
    float CameraBaseHeight = 170.0f;
    float StepBobElapsed = 0.0f;
    float LanternElapsed = 0.0f;
    float AttackSwingSeconds = 0.0f;
    float AttackSwingDuration = 0.24f;
    uint8 ActiveSwingStyle = 0; /* 0=SwordSlash, 1=DaggerJab, 2=HeavyCleave, 3=RangedRecoil, 4=SpellCast, 5=SpearThrust */
    bool bSwingComboBackhand = false;
    FString PendingEffectSpellName;
    float SpellCastFlashSeconds = 0.0f;
    float CameraTrauma = 0.0f;
    float CameraKickPitch = 0.0f;
    float CameraKickRoll = 0.0f;
    float CurrentFieldOfView = 90.0f;
    bool bInterpolatingMove = false;
    bool bRunModeEnabled = false;
    bool bIsRunning = false;
    bool bAutoExploring = false;
    int32 AutoExploreStepsTaken = 0;
    FIntPoint AutoExploreLastGrid = FIntPoint::ZeroValue;
    int32 AutoExploreLastHP = 0;
    bool bSmartResting = false;
    int32 SmartRestStepsTaken = 0;
    int32 SmartRestLastHP = 0;
    int32 SmartRestLastMP = 0;
    int32 EquippedLightFuelTurns = -1;
    FString EquippedLightLabel;
    int32 MessageScrollOffset = 0;
    float HitStopSeconds = 0.0f;
    TArray<FABFPHotbarSlot> HotbarSlots;
    FIntPoint RunDirection = FIntPoint::ZeroValue;
    int32 RunStepsTaken = 0;
    FIntPoint RunLastPlayerGrid = FIntPoint::ZeroValue;
    int32 RunLastPlayerHP = 0;
    bool bRunLeftWall = false;
    bool bRunRightWall = false;
    bool bRunRunningBackward = false;
    TMap<int64, FIntPoint> RunVisibleMonsters;
    TMap<FIntPoint, EABFPTerrain> ExploredLevelMap;
    int32 ExploredMapDepth = INDEX_NONE;
    bool bSuppressMenuLetterInputThisTick = false;
    bool bUsingSculptedTorchFlame = false;
    bool bLiveMode = false;
    bool bAttemptedAutoLaunchHost = false;
    bool bWaitingForManagedHost = false;
    bool bPauseReturnToBirth = false;
    bool bOfflineDemoInitialized = false;
    FProcHandle ManagedHostProcess;
    bool bAwaitingServerTurn = false;
    float AwaitingTurnSeconds = 0.0f;
    bool bHaveAuthoritativeState = false;
    bool bShowHelpOverlay = false;
    bool bExpandedMinimap = false;
    EABFPMenuMode ActiveMenu = EABFPMenuMode::None;
    int32 SelectedMenuIndex = 0;
    float ReconnectRetrySeconds = 0.0f;
    float InitialConnectGraceSeconds = 0.0f;
    float PlayerDamageFlashSeconds = 0.0f;
    float ThreatIndicatorSeconds = 0.0f;
    float ThreatWorldYaw = 0.0f;
    TArray<FABFPCombatCallout> CombatCallouts;
    float NewCharConfirmSeconds = 0.0f;
    float DeleteSaveConfirmSeconds = 0.0f;
    int32 DeleteSaveConfirmIndex = INDEX_NONE;
    int64 LockedTargetId = 0;
    int32 LastCastSpellIndex = INDEX_NONE;
    int32 BirthFocusColumn = 0;
    int32 BirthSelectedStat = 0;
    FString BirthDraftName;
    bool bWasInBirthMode = false;
    FString LastEquippedWeaponKey;
    FString LastEquippedLightKey;
    TSet<FString> LoggedViewModelAuditKeys;
    FLinearColor ActiveLightColor = FLinearColor(1.0f, 0.80f, 0.56f);
    float ActiveLightIntensity = 7.5f;
    float ActiveLightRadius = 2600.0f;
    float ActiveLightFlickerAmp = 0.035f;
    bool bHoldingLitTorch = false;
    float LastAppliedLanternRadius = -1.0f;
    float LastAppliedLanternIntensity = -1.0f;
    FLinearColor LastAppliedLanternColor = FLinearColor(-1.0f, -1.0f, -1.0f, 1.0f);
    float LanternFlickerAccum = 0.0f;
    FABFPNetworkClient NetworkClient;
};
