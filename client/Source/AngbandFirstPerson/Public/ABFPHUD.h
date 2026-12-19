#pragma once

#include "CoreMinimal.h"
#include "GameFramework/HUD.h"
#include "ABFPProtocol.h"
#include "ABFPHUD.generated.h"

class AABFPFirstPersonPawn;

/**
 * 2D HUD presenting authoritative Angband vitals (HP, MP, AC, Speed, Food, EXP),
 * compact/expanded tactical minimap, look-ahead target & shop prompts,
 * keyboard-driven Inventory / Equipment / Shop overlays, and message log.
 */
UCLASS(Blueprintable)
class ANGBANDFIRSTPERSON_API AABFPHUD : public AHUD
{
    GENERATED_BODY()

public:
    virtual void DrawHUD() override;

private:
    void DrawVitalsPanel(const AABFPFirstPersonPawn* Pawn, const FABFPSnapshot& Snapshot);
    void DrawStatusPills(const AABFPFirstPersonPawn* Pawn, const FABFPSnapshot& Snapshot, float PanelX, float TopY, float PanelW);
    void DrawCompassBar(const AABFPFirstPersonPawn* Pawn, const FABFPSnapshot& Snapshot);
    void DrawCombatFeedback(const AABFPFirstPersonPawn* Pawn, const FABFPSnapshot& Snapshot);
    void DrawCrosshair(const AABFPFirstPersonPawn* Pawn, const FABFPSnapshot& Snapshot);
    void DrawEventBanner(const AABFPFirstPersonPawn* Pawn, const FABFPSnapshot& Snapshot);
    void DrawMessageLog(const AABFPFirstPersonPawn* Pawn);
    void DrawMinimap(const AABFPFirstPersonPawn* Pawn, const FABFPSnapshot& Snapshot);
    void DrawTargetAndPrompt(const AABFPFirstPersonPawn* Pawn, const FABFPSnapshot& Snapshot);
    void DrawQuickActionBar(const AABFPFirstPersonPawn* Pawn, const FABFPSnapshot& Snapshot);
    void DrawControlsHelp(const AABFPFirstPersonPawn* Pawn);
    void DrawActiveMenu(const AABFPFirstPersonPawn* Pawn, const FABFPSnapshot& Snapshot);
    void DrawSpellbookMenu(const AABFPFirstPersonPawn* Pawn, const FABFPSnapshot& Snapshot);
    void DrawCharacterCreationMenu(const AABFPFirstPersonPawn* Pawn, const FABFPSnapshot& Snapshot);
    void DrawSaveLoadMenu(const AABFPFirstPersonPawn* Pawn, const FABFPSnapshot& Snapshot);
    void DrawMonsterLoreMenu(const AABFPFirstPersonPawn* Pawn, const FABFPSnapshot& Snapshot);
    void DrawCharacterSheetMenu(const AABFPFirstPersonPawn* Pawn, const FABFPSnapshot& Snapshot);
    void DrawPauseMenu(const AABFPFirstPersonPawn* Pawn, const FABFPSnapshot& Snapshot);
    void DrawStatusOverlay(const AABFPFirstPersonPawn* Pawn, const FABFPSnapshot& Snapshot);
    float GetHudScale() const;

    int32 LastObservedDepth = INDEX_NONE;
    int32 LastObservedLevel = 0;
    int32 LastObservedBannerTurn = INDEX_NONE;
    FString LastObservedHeroName;
    FString ActiveBannerTitle;
    FString ActiveBannerSubtitle;
    FLinearColor ActiveBannerAccent = FLinearColor(0.95f, 0.80f, 0.36f, 1.0f);
    double ActiveBannerStartTime = -100.0;
    float ActiveBannerDuration = 3.2f;
};
