#include "ABFPHUD.h"

#include "ABFPFirstPersonPawn.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/Font.h"
#include "Engine/World.h"

namespace
{
    FString FormatAngbandStat(int32 Value)
    {
        if (Value <= 18)
        {
            return FString::Printf(TEXT("%d"), Value);
        }
        const int32 Bonus = Value - 18;
        if (Bonus >= 200)
        {
            return TEXT("18/***");
        }
        return FString::Printf(TEXT("18/%02d"), Bonus);
    }

    FString FormatSigned(int32 Value)
    {
        return Value > 0 ? FString::Printf(TEXT("+%d"), Value) : FString::Printf(TEXT("%d"), Value);
    }

    FString FormatStatModSummary(const TArray<int32>& Adj)
    {
        static const TCHAR* Names[5] = { TEXT("STR"), TEXT("INT"), TEXT("WIS"), TEXT("DEX"), TEXT("CON") };
        FString Out;
        for (int32 s = 0; s < 5 && s < Adj.Num(); ++s)
        {
            if (!Out.IsEmpty()) Out += TEXT("  ");
            Out += FString::Printf(TEXT("%s %s"), Names[s], *FormatSigned(Adj[s]));
        }
        return Out;
    }

    FString GetBiomeNameForDepth(int32 Depth)
    {
        if (Depth <= 0)  return TEXT("Sunlit Town");
        if (Depth <= 4)  return TEXT("Stone Crypts");
        if (Depth <= 9)  return TEXT("Damp Catacombs");
        if (Depth <= 14) return TEXT("Dwarven Halls");
        if (Depth <= 19) return TEXT("Abyssal Caverns");
        return TEXT("Volcanic Depths");
    }

    FLinearColor GetBiomeAccentForDepth(int32 Depth)
    {
        if (Depth <= 0)  return FLinearColor(0.96f, 0.84f, 0.44f, 1.0f);
        if (Depth <= 4)  return FLinearColor(0.92f, 0.72f, 0.34f, 1.0f);
        if (Depth <= 9)  return FLinearColor(0.36f, 0.84f, 0.62f, 1.0f);
        if (Depth <= 14) return FLinearColor(0.96f, 0.74f, 0.28f, 1.0f);
        if (Depth <= 19) return FLinearColor(0.46f, 0.78f, 0.98f, 1.0f);
        return FLinearColor(0.98f, 0.36f, 0.22f, 1.0f);
    }

    FLinearColor GetItemDisplayColor(int32 CategoryId, int32 Flags, const FString& Name, bool bSelected, bool bDimmed)
    {
        if (bDimmed)
        {
            return bSelected ? FLinearColor(0.76f, 0.74f, 0.68f) : FLinearColor(0.48f, 0.48f, 0.52f);
        }
        const bool bArtifact = (Flags & ABFPItemFlags::Artifact) != 0;
        const bool bCursed = (Flags & ABFPItemFlags::Cursed) != 0 ||
            Name.Contains(TEXT("{cursed"), ESearchCase::IgnoreCase);
        const bool bEgoMagic = (Flags & ABFPItemFlags::EgoMagic) != 0 ||
            Name.Contains(TEXT("(+")) || Name.Contains(TEXT(", +")) || Name.Contains(TEXT("[+"));

        if (bArtifact)
        {
            return bSelected ? FLinearColor(1.0f, 0.92f, 0.44f) : FLinearColor(1.0f, 0.82f, 0.24f);
        }
        if (bCursed)
        {
            return bSelected ? FLinearColor(1.0f, 0.62f, 0.62f) : FLinearColor(0.96f, 0.34f, 0.34f);
        }
        if (bEgoMagic)
        {
            return bSelected ? FLinearColor(0.74f, 0.94f, 1.0f) : FLinearColor(0.46f, 0.82f, 1.0f);
        }
        if (bSelected)
        {
            return FLinearColor(1.0f, 0.96f, 0.78f);
        }
        if (CategoryId >= 30 && CategoryId <= 34) /* Spellbooks */
        {
            return FLinearColor(0.78f, 0.64f, 1.0f);
        }
        if ((Flags & ABFPItemFlags::Potion) != 0 || CategoryId == 26)
        {
            return FLinearColor(0.46f, 0.92f, 0.60f);
        }
        if ((Flags & ABFPItemFlags::Scroll) != 0 || CategoryId == 25)
        {
            return FLinearColor(0.96f, 0.88f, 0.62f);
        }
        if (CategoryId >= 20 && CategoryId <= 22) /* Wands / Staves / Rods */
        {
            return FLinearColor(0.48f, 0.88f, 0.94f);
        }
        if (CategoryId == 23 || CategoryId == 24) /* Rings / Amulets */
        {
            return FLinearColor(0.98f, 0.78f, 0.36f);
        }
        if ((Flags & (ABFPItemFlags::Food | ABFPItemFlags::Fuel)) != 0 || CategoryId == 28 || CategoryId == 29)
        {
            return FLinearColor(0.90f, 0.76f, 0.48f);
        }
        return FLinearColor(0.88f, 0.89f, 0.90f);
    }

    int32 ParseArmorClassFromName(const FString& Name)
    {
        const int32 OpenIdx = Name.Find(TEXT("["));
        if (OpenIdx == INDEX_NONE) return -999;
        const int32 CloseIdx = Name.Find(TEXT("]"), ESearchCase::CaseSensitive, ESearchDir::FromStart, OpenIdx + 1);
        if (CloseIdx == INDEX_NONE || CloseIdx <= OpenIdx + 1) return -999;

        const FString Inside = Name.Mid(OpenIdx + 1, CloseIdx - OpenIdx - 1).TrimStartAndEnd();
        int32 CommaIdx = INDEX_NONE;
        if (Inside.FindChar(TEXT(','), CommaIdx))
        {
            const int32 Base = FCString::Atoi(*Inside.Left(CommaIdx).TrimStartAndEnd());
            const int32 Bonus = FCString::Atoi(*Inside.Mid(CommaIdx + 1).TrimStartAndEnd());
            return Base + Bonus;
        }
        if (Inside.StartsWith(TEXT("+")) || Inside.StartsWith(TEXT("-")) || FChar::IsDigit(Inside[0]))
        {
            return FCString::Atoi(*Inside);
        }
        return -999;
    }

    float ParseWeaponAvgDmgFromName(const FString& Name)
    {
        /* Parse "(XdY)" and optional "(+H,+D)" from Angband melee weapons */
        int32 SearchPos = 0;
        float BaseAvg = -999.0f;
        int32 BonusDam = 0;
        while (SearchPos < Name.Len())
        {
            const int32 OpenIdx = Name.Find(TEXT("("), ESearchCase::CaseSensitive, ESearchDir::FromStart, SearchPos);
            if (OpenIdx == INDEX_NONE) break;
            const int32 CloseIdx = Name.Find(TEXT(")"), ESearchCase::CaseSensitive, ESearchDir::FromStart, OpenIdx + 1);
            if (CloseIdx == INDEX_NONE) break;
            const FString Inside = Name.Mid(OpenIdx + 1, CloseIdx - OpenIdx - 1).TrimStartAndEnd();
            int32 DIdx = INDEX_NONE;
            int32 CommaIdx = INDEX_NONE;
            if (BaseAvg < -900.0f && Inside.FindChar(TEXT('d'), DIdx) && DIdx > 0 && DIdx + 1 < Inside.Len())
            {
                const FString L = Inside.Left(DIdx);
                const FString R = Inside.Mid(DIdx + 1);
                if (L.IsNumeric() && R.IsNumeric())
                {
                    const int32 NumDice = FCString::Atoi(*L);
                    const int32 Sides = FCString::Atoi(*R);
                    if (NumDice > 0 && Sides > 0)
                    {
                        BaseAvg = static_cast<float>(NumDice) * (static_cast<float>(Sides) + 1.0f) * 0.5f;
                    }
                }
            }
            else if (BaseAvg > -900.0f && Inside.FindChar(TEXT(','), CommaIdx))
            {
                BonusDam = FCString::Atoi(*Inside.Mid(CommaIdx + 1).TrimStartAndEnd());
            }
            SearchPos = CloseIdx + 1;
        }
        return (BaseAvg > -900.0f) ? (BaseAvg + static_cast<float>(BonusDam)) : -999.0f;
    }

    FString ComputeGearDeltaTag(int32 CategoryId, const FString& Name, const FABFPSnapshot& Snapshot, FLinearColor& OutColor)
    {
        /* Melee weapons: TV_DIGGING(6), TV_HAFTED(7), TV_POLEARM(8), TV_SWORD(9) */
        if (CategoryId >= 6 && CategoryId <= 9)
        {
            const float CandDmg = ParseWeaponAvgDmgFromName(Name);
            if (CandDmg <= -900.0f) return FString();
            float EquippedDmg = 0.0f;
            bool bFoundEquipped = false;
            for (const FABFPInventoryItem& Eq : Snapshot.Inventory)
            {
                if (!Eq.bEquipped) continue;
                if ((Eq.CategoryId >= 6 && Eq.CategoryId <= 9) || Eq.SlotName.Contains(TEXT("wield"), ESearchCase::IgnoreCase))
                {
                    const float D = ParseWeaponAvgDmgFromName(Eq.Name);
                    if (D > -900.0f) { EquippedDmg = D; bFoundEquipped = true; }
                    break;
                }
            }
            const float Delta = bFoundEquipped ? (CandDmg - EquippedDmg) : CandDmg;
            if (FMath::Abs(Delta) < 0.05f) return FString();
            OutColor = (Delta > 0.0f) ? FLinearColor(0.34f, 0.94f, 0.52f) : FLinearColor(0.96f, 0.38f, 0.34f);
            return FString::Printf(TEXT("%+.1f Dmg"), Delta);
        }

        /* Armor slots: Boots(10), Gloves(11), Helm(12), Crown(13), Shield(14), Cloak(15), Soft/Hard/Dragon Armor(16..18) */
        if (CategoryId >= 10 && CategoryId <= 18)
        {
            const int32 CandAC = ParseArmorClassFromName(Name);
            if (CandAC <= -900) return FString();
            int32 EquippedAC = 0;
            for (const FABFPInventoryItem& Eq : Snapshot.Inventory)
            {
                if (!Eq.bEquipped) continue;
                const bool bSameArmorBody = (CategoryId >= 16 && CategoryId <= 18 && Eq.CategoryId >= 16 && Eq.CategoryId <= 18);
                const bool bSameHead = ((CategoryId == 12 || CategoryId == 13) && (Eq.CategoryId == 12 || Eq.CategoryId == 13));
                if (Eq.CategoryId == CategoryId || bSameArmorBody || bSameHead)
                {
                    const int32 A = ParseArmorClassFromName(Eq.Name);
                    if (A > -900) EquippedAC = A;
                    break;
                }
            }
            const int32 Delta = CandAC - EquippedAC;
            if (Delta == 0) return FString();
            OutColor = (Delta > 0) ? FLinearColor(0.34f, 0.94f, 0.52f) : FLinearColor(0.96f, 0.38f, 0.34f);
            return FString::Printf(TEXT("%+d AC"), Delta);
        }

        return FString();
    }

    FString GetMonsterHealthCondition(int32 HP, int32 MaxHP)
    {
        if (MaxHP <= 0) return FString();
        const float Pct = static_cast<float>(HP) / static_cast<float>(MaxHP);
        if (Pct >= 0.99f) return TEXT("Unhurt");
        if (Pct >= 0.72f) return TEXT("Lightly Wounded");
        if (Pct >= 0.40f) return TEXT("Wounded");
        if (Pct >= 0.16f) return TEXT("Badly Wounded");
        return TEXT("Near Death");
    }

    FString NormalizeHudItemMatchKey(const FString& RawName)
    {
        FString S = RawName.TrimStartAndEnd().ToLower();
        const int32 ParenIdx = S.Find(TEXT(" ("));
        if (ParenIdx != INDEX_NONE) S = S.Left(ParenIdx);
        const int32 BrackIdx = S.Find(TEXT(" ["));
        if (BrackIdx != INDEX_NONE) S = S.Left(BrackIdx);
        const int32 BraceIdx = S.Find(TEXT(" {"));
        if (BraceIdx != INDEX_NONE) S = S.Left(BraceIdx);
        S = S.TrimStartAndEnd();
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

    int32 FindHotbarSlotForInventoryItem(const AABFPFirstPersonPawn* Pawn, const FABFPInventoryItem& Item)
    {
        if (!Pawn) return INDEX_NONE;
        const FString Key = NormalizeHudItemMatchKey(Item.Name);
        const TArray<FABFPHotbarSlot>& Slots = Pawn->GetHotbarSlots();
        for (int32 i = 0; i < Slots.Num(); ++i)
        {
            if (Slots[i].bBound && !Slots[i].bIsSpell && Slots[i].MatchName.Equals(Key, ESearchCase::IgnoreCase))
            {
                return i;
            }
        }
        return INDEX_NONE;
    }

    int32 FindHotbarSlotForSpell(const AABFPFirstPersonPawn* Pawn, int32 SpellIndex)
    {
        if (!Pawn) return INDEX_NONE;
        const TArray<FABFPHotbarSlot>& Slots = Pawn->GetHotbarSlots();
        for (int32 i = 0; i < Slots.Num(); ++i)
        {
            if (Slots[i].bBound && Slots[i].bIsSpell && Slots[i].SpellIndex == SpellIndex)
            {
                return i;
            }
        }
        return INDEX_NONE;
    }
}

float AABFPHUD::GetHudScale() const
{
    if (!Canvas) return 1.0f;
    return FMath::Clamp(Canvas->ClipY / 1080.0f, 0.78f, 1.80f);
}

void AABFPHUD::DrawHUD()
{
    Super::DrawHUD();
    if (!Canvas || !GEngine) return;

    const AABFPFirstPersonPawn* Pawn = Cast<AABFPFirstPersonPawn>(GetOwningPawn());
    if (!Pawn) return;

    const FABFPSnapshot& Snapshot = Pawn->GetCurrentSnapshot();
    if (Pawn->IsWaitingForManagedHost() && !Pawn->HasAuthoritativeState())
    {
        const float W = Canvas->ClipX;
        const float H = Canvas->ClipY;
        DrawRect(FLinearColor(0.02f, 0.022f, 0.032f, 0.94f), 0.0f, 0.0f, W, H);
        UFont* MedFont = GEngine->GetMediumFont();
        UFont* SmallFont = GEngine->GetSmallFont();
        const FString Title = TEXT("ANGBAND: FIRST PERSON");
        const FString Sub = TEXT("Starting bundled Angband 4.2.6 engine...");
        float TitleW = 0.0f, TitleH = 0.0f;
        float SubW = 0.0f, SubH = 0.0f;
        GetTextSize(Title, TitleW, TitleH, MedFont, 1.35f);
        GetTextSize(Sub, SubW, SubH, SmallFont, 1.0f);
        const float BoxW = FMath::Max(440.0f, FMath::Max(TitleW, SubW) + 64.0f);
        const float BoxH = 112.0f;
        const float BoxX = (W - BoxW) * 0.5f;
        const float BoxY = (H - BoxH) * 0.5f;
        DrawRect(FLinearColor(0.05f, 0.055f, 0.08f, 0.96f), BoxX, BoxY, BoxW, BoxH);
        DrawRect(FLinearColor(0.84f, 0.66f, 0.28f, 0.95f), BoxX, BoxY, BoxW, 3.0f);
        DrawText(Title, FLinearColor(0.98f, 0.85f, 0.44f), (W - TitleW) * 0.5f, BoxY + 24.0f, MedFont, 1.35f);
        DrawText(Sub, FLinearColor(0.82f, 0.85f, 0.90f), (W - SubW) * 0.5f, BoxY + 66.0f, SmallFont, 1.0f);
        return;
    }

    if (Pawn->GetActiveMenu() == EABFPMenuMode::CharacterCreation ||
        (Snapshot.Birth.bActive && Pawn->GetActiveMenu() != EABFPMenuMode::SaveLoad))
    {
        LastObservedDepth = INDEX_NONE;
        LastObservedLevel = 0;
        LastObservedBannerTurn = INDEX_NONE;
        DrawCharacterCreationMenu(Pawn, Snapshot);
        if (Pawn->GetActiveMenu() == EABFPMenuMode::PauseMenu)
        {
            DrawPauseMenu(Pawn, Snapshot);
        }
        return;
    }

    const bool bFullLevelMapOpen = !Snapshot.Birth.bActive &&
        Pawn->IsMinimapExpanded() &&
        Pawn->GetActiveMenu() == EABFPMenuMode::None;

    if (!Snapshot.Birth.bActive)
    {
        DrawStatusOverlay(Pawn, Snapshot);
        DrawVitalsPanel(Pawn, Snapshot);
        if (!bFullLevelMapOpen)
        {
            DrawMinimap(Pawn, Snapshot);
        }
    }
    DrawMessageLog(Pawn);
    if (Pawn->GetActiveMenu() == EABFPMenuMode::None)
    {
        if (!bFullLevelMapOpen)
        {
            DrawCompassBar(Pawn, Snapshot);
            DrawCombatFeedback(Pawn, Snapshot);
            DrawCrosshair(Pawn, Snapshot);
            DrawTargetAndPrompt(Pawn, Snapshot);
            DrawQuickActionBar(Pawn, Snapshot);
            DrawEventBanner(Pawn, Snapshot);
        }
        DrawControlsHelp(Pawn);
        if (bFullLevelMapOpen)
        {
            DrawMinimap(Pawn, Snapshot);
        }
    }
    else
    {
        DrawActiveMenu(Pawn, Snapshot);
    }
}

void AABFPHUD::DrawStatusOverlay(const AABFPFirstPersonPawn* Pawn, const FABFPSnapshot& Snapshot)
{
    const float Now = GetWorld() ? static_cast<float>(GetWorld()->GetTimeSeconds()) : 0.0f;
    const float W = Canvas->ClipX;
    const float H = Canvas->ClipY;
    const int32 SFlags = Snapshot.PlayerStatusFlags;

    auto DrawEdgeVignette = [this, W, H](const FLinearColor& Color, float Thickness)
    {
        if (Color.A <= 0.005f || Thickness <= 0.5f) return;
        const FLinearColor Outer(Color.R, Color.G, Color.B, Color.A);
        const FLinearColor Inner(Color.R, Color.G, Color.B, Color.A * 0.42f);
        DrawRect(Outer, 0.0f, 0.0f, W, Thickness);
        DrawRect(Outer, 0.0f, H - Thickness, W, Thickness);
        DrawRect(Outer, 0.0f, Thickness, Thickness, H - Thickness * 2.0f);
        DrawRect(Outer, W - Thickness, Thickness, Thickness, H - Thickness * 2.0f);
        const float T2 = Thickness * 1.4f;
        DrawRect(Inner, Thickness, Thickness, W - Thickness * 2.0f, T2 * 0.45f);
        DrawRect(Inner, Thickness, H - Thickness - T2 * 0.45f, W - Thickness * 2.0f, T2 * 0.45f);
    };

    /* Subtle blind darkness framing */
    if ((SFlags & ABFPPlayerStatusFlags::Blind) != 0 && !Snapshot.bPlayerDead)
    {
        DrawRect(FLinearColor(0.01f, 0.01f, 0.02f, 0.52f), 0.0f, 0.0f, W, H);
        DrawEdgeVignette(FLinearColor(0.0f, 0.0f, 0.0f, 0.65f), 42.0f);
    }

    /* Status-specific subtle peripheral vignettes */
    if ((SFlags & ABFPPlayerStatusFlags::Poisoned) != 0 && !Snapshot.bPlayerDead)
    {
        const float Pulse = 0.14f + 0.06f * FMath::Sin(Now * 3.4f);
        DrawEdgeVignette(FLinearColor(0.10f, 0.72f, 0.24f, Pulse), 14.0f);
    }
    if ((SFlags & (ABFPPlayerStatusFlags::Confused | ABFPPlayerStatusFlags::Image)) != 0 && !Snapshot.bPlayerDead)
    {
        const float Pulse = 0.13f + 0.07f * FMath::Sin(Now * 4.6f);
        DrawEdgeVignette(FLinearColor(0.68f, 0.24f, 0.88f, Pulse), 13.0f);
    }
    if ((SFlags & ABFPPlayerStatusFlags::Recall) != 0 && !Snapshot.bPlayerDead)
    {
        const float Pulse = 0.11f + 0.07f * FMath::Sin(Now * 5.2f);
        DrawEdgeVignette(FLinearColor(0.28f, 0.76f, 0.98f, Pulse), 10.0f);
    }

    /* Low-HP heartbeat border pulse below 28% HP */
    if (!Snapshot.bPlayerDead && Snapshot.PlayerMaxHitPoints > 0)
    {
        const float HpRatio = static_cast<float>(Snapshot.PlayerHitPoints) / static_cast<float>(Snapshot.PlayerMaxHitPoints);
        if (HpRatio < 0.28f)
        {
            const float Severity = FMath::Clamp((0.28f - HpRatio) / 0.28f, 0.15f, 1.0f);
            const float Heartbeat = 0.5f + 0.5f * FMath::Sin(Now * 5.4f);
            const float Alpha = (0.12f + 0.20f * Heartbeat) * Severity;
            DrawEdgeVignette(FLinearColor(0.86f, 0.06f, 0.05f, Alpha), 14.0f + 8.0f * Severity);
        }
    }

    const float FlashAlpha = Pawn->GetDamageFlashAlpha();
    if (FlashAlpha > 0.01f)
    {
        const FLinearColor FlashColor(0.85f, 0.06f, 0.04f, FlashAlpha * 0.28f);
        DrawRect(FlashColor, 0.0f, 0.0f, W, H);
    }

    if (Snapshot.bPlayerDead)
    {
        DrawRect(FLinearColor(0.05f, 0.01f, 0.01f, 0.68f), 0.0f, 0.0f, W, H);
        UFont* LargeFont = GEngine->GetLargeFont();
        UFont* MedFont = GEngine->GetMediumFont();
        const FString Banner = TEXT("YOU HAVE DIED");
        float TextW = 0.0f, TextH = 0.0f;
        GetTextSize(Banner, TextW, TextH, LargeFont, 1.8f);
        const float BannerY = H * 0.40f;
        DrawText(Banner, FLinearColor(0.95f, 0.18f, 0.14f, 1.0f),
            (W - TextW) * 0.5f, BannerY, LargeFont, 1.8f);

        const FString Sub = Snapshot.Saves.Num() > 0
            ? TEXT("Press [Enter] for New Hero   |   [O / F9] Load Saved Character")
            : TEXT("Press [Enter] to Create a New Character");
        float SubW = 0.0f, SubH = 0.0f;
        GetTextSize(Sub, SubW, SubH, MedFont, 1.0f);
        DrawText(Sub, FLinearColor(0.96f, 0.85f, 0.48f, 1.0f),
            (W - SubW) * 0.5f, BannerY + TextH + 20.0f, MedFont, 1.0f);
    }
}

void AABFPHUD::DrawCompassBar(const AABFPFirstPersonPawn* Pawn, const FABFPSnapshot& Snapshot)
{
    UFont* SmallFont = GEngine->GetSmallFont();
    const float BarW = 300.0f;
    const float BarH = 22.0f;
    const float BarX = (Canvas->ClipX - BarW) * 0.5f;
    const float BarY = 10.0f;
    const float CenterX = BarX + BarW * 0.5f;

    DrawRect(FLinearColor(0.035f, 0.04f, 0.055f, 0.80f), BarX, BarY, BarW, BarH);
    DrawRect(FLinearColor(0.55f, 0.43f, 0.22f, 0.65f), BarX, BarY + BarH - 1.5f, BarW, 1.5f);
    /* Center heading needle tick */
    DrawRect(FLinearColor(0.98f, 0.86f, 0.46f, 0.92f), CenterX - 1.0f, BarY, 2.0f, 5.0f);

    const float Yaw = Pawn->GetFacingYawDegrees();
    const float HalfFovSpanDeg = 105.0f;

    auto DrawDirTick = [this, BarX, BarY, BarW, CenterX, Yaw, HalfFovSpanDeg, SmallFont](
        const TCHAR* Label, float WorldYawDeg, bool bCardinal)
    {
        const float Delta = FMath::FindDeltaAngleDegrees(Yaw, WorldYawDeg);
        if (FMath::Abs(Delta) > HalfFovSpanDeg) return;
        const float Norm = Delta / HalfFovSpanDeg;
        const float TX = CenterX + Norm * (BarW * 0.46f);
        const float Alpha = FMath::Clamp(1.0f - FMath::Abs(Norm) * 0.65f, 0.25f, 1.0f);
        const bool bActive = FMath::Abs(Delta) < 22.5f;
        const FLinearColor Col = bActive
            ? FLinearColor(1.0f, 0.88f, 0.42f, 1.0f)
            : (bCardinal ? FLinearColor(0.84f, 0.84f, 0.82f, Alpha) : FLinearColor(0.56f, 0.58f, 0.62f, Alpha * 0.85f));
        float TW = 0.0f, TH = 0.0f;
        const float Scale = bCardinal ? 0.90f : 0.78f;
        GetTextSize(Label, TW, TH, SmallFont, Scale);
        DrawText(Label, Col, TX - TW * 0.5f, BarY + (bCardinal ? 4.0f : 5.0f), SmallFont, Scale);
    };

    /* Unreal grid mapping: E=0, SE=45, S=90, SW=135, W=180, NW=-135, N=-90, NE=-45 */
    DrawDirTick(TEXT("N"),  -90.0f, true);
    DrawDirTick(TEXT("NE"), -45.0f, false);
    DrawDirTick(TEXT("E"),    0.0f, true);
    DrawDirTick(TEXT("SE"),  45.0f, false);
    DrawDirTick(TEXT("S"),   90.0f, true);
    DrawDirTick(TEXT("SW"), 135.0f, false);
    DrawDirTick(TEXT("W"),  180.0f, true);
    DrawDirTick(TEXT("NW"), -135.0f, false);

    /* Radar blips along the bottom rim of the compass for nearby visible monsters & stairs down */
    const int64 LockedId = Pawn->GetLockedTargetId();
    for (const FABFPEntity& Entity : Snapshot.Entities)
    {
        if (Entity.Type != EABFPEntityType::Monster || Entity.HitPoints <= 0) continue;
        const float DX = static_cast<float>(Entity.X - Snapshot.PlayerX);
        const float DY = static_cast<float>(Entity.Y - Snapshot.PlayerY);
        if (FMath::Abs(DX) < 0.1f && FMath::Abs(DY) < 0.1f) continue;
        const float Bearing = FMath::RadiansToDegrees(FMath::Atan2(DY, DX));
        const float Delta = FMath::FindDeltaAngleDegrees(Yaw, Bearing);
        if (FMath::Abs(Delta) > HalfFovSpanDeg) continue;
        const float BX = CenterX + (Delta / HalfFovSpanDeg) * (BarW * 0.46f);
        const bool bLocked = (Entity.Id == LockedId);
        const bool bUnique = (Entity.VariantId & (1 << 8)) != 0;
        const FLinearColor BlipCol = bLocked
            ? FLinearColor(1.0f, 0.90f, 0.22f, 1.0f)
            : (bUnique ? FLinearColor(0.98f, 0.54f, 0.16f, 0.95f) : FLinearColor(0.95f, 0.22f, 0.18f, 0.90f));
        const float BSize = (bLocked || bUnique) ? 5.0f : 3.5f;
        DrawRect(BlipCol, BX - BSize * 0.5f, BarY + BarH - BSize - 1.5f, BSize, BSize);
    }

    for (const FABFPCell& Cell : Snapshot.Cells)
    {
        if (Cell.Terrain != EABFPTerrain::StairsDown && Cell.Terrain != EABFPTerrain::StairsUp) continue;
        const float DX = static_cast<float>(Cell.X - Snapshot.PlayerX);
        const float DY = static_cast<float>(Cell.Y - Snapshot.PlayerY);
        if (FMath::Abs(DX) < 0.1f && FMath::Abs(DY) < 0.1f) continue;
        const float Bearing = FMath::RadiansToDegrees(FMath::Atan2(DY, DX));
        const float Delta = FMath::FindDeltaAngleDegrees(Yaw, Bearing);
        if (FMath::Abs(Delta) > HalfFovSpanDeg) continue;
        const float BX = CenterX + (Delta / HalfFovSpanDeg) * (BarW * 0.46f);
        const FLinearColor SCol = (Cell.Terrain == EABFPTerrain::StairsDown)
            ? FLinearColor(0.24f, 0.84f, 1.0f, 0.92f)
            : FLinearColor(0.92f, 0.94f, 1.0f, 0.88f);
        DrawRect(SCol, BX - 2.0f, BarY + 1.5f, 4.0f, 3.0f);
    }
}

void AABFPHUD::DrawCombatFeedback(const AABFPFirstPersonPawn* Pawn, const FABFPSnapshot& Snapshot)
{
    if (Snapshot.Birth.bActive) return;

    UFont* MedFont = GEngine->GetMediumFont();
    UFont* SmallFont = GEngine->GetSmallFont();
    const float W = Canvas->ClipX;
    const float H = Canvas->ClipY;
    const float Now = GetWorld() ? static_cast<float>(GetWorld()->GetTimeSeconds()) : 0.0f;

    /* 1. 3D-projected floating combat numbers (-14, SLAIN!, -9 HP, +18 HP) */
    const TArray<FABFPCombatCallout>& Callouts = Pawn->GetCombatCallouts();
    for (int32 Idx = 0; Idx < Callouts.Num(); ++Idx)
    {
        const FABFPCombatCallout& C = Callouts[Idx];
        const float T = FMath::Clamp(C.Age / FMath::Max(0.1f, C.Duration), 0.0f, 1.0f);
        const float EaseOut = 1.0f - (1.0f - T) * (1.0f - T);
        const float Alpha = (T < 0.65f) ? 1.0f : FMath::Clamp((1.0f - T) / 0.35f, 0.0f, 1.0f);
        if (Alpha <= 0.02f) continue;

        float ScreenX = 0.0f;
        float ScreenY = 0.0f;
        if (C.bScreenCentered)
        {
            const float StackOffset = static_cast<float>(Idx % 3) * 20.0f;
            ScreenX = W * 0.5f;
            ScreenY = H * 0.67f - EaseOut * 44.0f - StackOffset;
        }
        else
        {
            const FVector WorldPos = C.WorldLocation + FVector(0.0f, 0.0f, EaseOut * 66.0f);
            const FVector Projected = Canvas->Project(WorldPos);
            if (Projected.Z <= 0.0f) continue;
            if (Projected.X < -60.0f || Projected.X > W + 60.0f ||
                Projected.Y < -40.0f || Projected.Y > H + 40.0f)
            {
                continue;
            }
            ScreenX = Projected.X;
            ScreenY = Projected.Y;
        }

        float TW = 0.0f, TH = 0.0f;
        GetTextSize(C.Text, TW, TH, MedFont, C.Scale);
        const float DrawX = ScreenX - TW * 0.5f;
        const float DrawY = ScreenY - TH * 0.5f;
        DrawText(C.Text, FLinearColor(0.02f, 0.02f, 0.03f, 0.88f * Alpha), DrawX + 1.5f, DrawY + 1.5f, MedFont, C.Scale);
        DrawText(C.Text, FLinearColor(C.Color.R, C.Color.G, C.Color.B, Alpha), DrawX, DrawY, MedFont, C.Scale);
    }

    if (Snapshot.bPlayerDead) return;

    const float PlayerYaw = Pawn->GetFacingYawDegrees();
    auto DrawEdgeChevron = [this, W, H, SmallFont](int32 Side, const FLinearColor& Col, const TCHAR* Label, float Thick)
    {
        /* Side: 0=Left, 1=Right, 2=Bottom (Behind) */
        const float CY = H * 0.5f;
        const float CX = W * 0.5f;
        if (Side == 0)
        {
            const float TipX = 34.0f;
            DrawLine(TipX, CY, TipX + 22.0f, CY - 24.0f, Col, Thick);
            DrawLine(TipX, CY, TipX + 22.0f, CY + 24.0f, Col, Thick);
            DrawRect(FLinearColor(Col.R, Col.G, Col.B, Col.A * 0.36f), 0.0f, CY - 78.0f, 9.0f, 156.0f);
            if (Label && Label[0] != 0)
            {
                DrawText(Label, Col, TipX + 28.0f, CY - 7.0f, SmallFont, 0.80f);
            }
        }
        else if (Side == 1)
        {
            const float TipX = W - 34.0f;
            DrawLine(TipX, CY, TipX - 22.0f, CY - 24.0f, Col, Thick);
            DrawLine(TipX, CY, TipX - 22.0f, CY + 24.0f, Col, Thick);
            DrawRect(FLinearColor(Col.R, Col.G, Col.B, Col.A * 0.36f), W - 9.0f, CY - 78.0f, 9.0f, 156.0f);
            if (Label && Label[0] != 0)
            {
                float LW = 0.0f, LH = 0.0f;
                GetTextSize(Label, LW, LH, SmallFont, 0.80f);
                DrawText(Label, Col, TipX - 28.0f - LW, CY - 7.0f, SmallFont, 0.80f);
            }
        }
        else
        {
            const float TipY = H - 118.0f;
            DrawLine(CX, TipY, CX - 26.0f, TipY - 18.0f, Col, Thick);
            DrawLine(CX, TipY, CX + 26.0f, TipY - 18.0f, Col, Thick);
            DrawRect(FLinearColor(Col.R, Col.G, Col.B, Col.A * 0.36f), CX - 86.0f, H - 9.0f, 172.0f, 9.0f);
            if (Label && Label[0] != 0)
            {
                float LW = 0.0f, LH = 0.0f;
                GetTextSize(Label, LW, LH, SmallFont, 0.80f);
                DrawText(Label, Col, CX - LW * 0.5f, TipY - 36.0f, SmallFont, 0.80f);
            }
        }
    };

    /* 2. Directional hit indicator when taking damage from side/rear */
    bool bHitSideActive[3] = { false, false, false };
    const float HitAlpha = Pawn->GetThreatIndicatorAlpha();
    if (HitAlpha > 0.02f)
    {
        const float Delta = FMath::FindDeltaAngleDegrees(PlayerYaw, Pawn->GetThreatWorldYaw());
        const FLinearColor HitCol(1.0f, 0.22f, 0.16f, FMath::Clamp(HitAlpha * 1.15f, 0.0f, 0.96f));
        if (FMath::Abs(Delta) >= 125.0f)
        {
            DrawEdgeChevron(2, HitCol, TEXT("HIT FROM BEHIND"), 3.8f);
            bHitSideActive[2] = true;
        }
        else if (Delta <= -35.0f)
        {
            DrawEdgeChevron(0, HitCol, TEXT("HIT LEFT"), 3.8f);
            bHitSideActive[0] = true;
        }
        else if (Delta >= 35.0f)
        {
            DrawEdgeChevron(1, HitCol, TEXT("HIT RIGHT"), 3.8f);
            bHitSideActive[1] = true;
        }
    }

    /* 3. Live adjacent flank/rear monster danger awareness */
    bool bFlankLeft = false;
    bool bFlankRight = false;
    bool bFlankBehind = false;
    for (const FABFPEntity& Entity : Snapshot.Entities)
    {
        if (Entity.Type != EABFPEntityType::Monster || Entity.HitPoints <= 0) continue;
        if ((Entity.VariantId & ABFPMonsterStatusFlags::Asleep) != 0) continue;
        const int32 DX = Entity.X - Snapshot.PlayerX;
        const int32 DY = Entity.Y - Snapshot.PlayerY;
        if (FMath::Max(FMath::Abs(DX), FMath::Abs(DY)) != 1) continue;
        const float Bearing = FMath::RadiansToDegrees(FMath::Atan2(static_cast<float>(DY), static_cast<float>(DX)));
        const float Delta = FMath::FindDeltaAngleDegrees(PlayerYaw, Bearing);
        if (FMath::Abs(Delta) >= 128.0f) bFlankBehind = true;
        else if (Delta <= -52.0f) bFlankLeft = true;
        else if (Delta >= 52.0f) bFlankRight = true;
    }

    const float FlankPulse = 0.42f + 0.30f * (0.5f + 0.5f * FMath::Sin(Now * 5.2f));
    const FLinearColor FlankCol(0.98f, 0.56f, 0.18f, FlankPulse);
    if (bFlankLeft && !bHitSideActive[0])   DrawEdgeChevron(0, FlankCol, TEXT("FLANK"), 2.4f);
    if (bFlankRight && !bHitSideActive[1])  DrawEdgeChevron(1, FlankCol, TEXT("FLANK"), 2.4f);
    if (bFlankBehind && !bHitSideActive[2]) DrawEdgeChevron(2, FlankCol, TEXT("BEHIND"), 2.4f);
}

void AABFPHUD::DrawCrosshair(const AABFPFirstPersonPawn* Pawn, const FABFPSnapshot& Snapshot)
{
    if (Snapshot.bPlayerDead) return;

    const float CX = Canvas->ClipX * 0.5f;
    const float CY = Canvas->ClipY * 0.5f;
    const FIntPoint Facing = Pawn->GetFacingGridDelta();
    const int32 AheadX = Snapshot.PlayerX + Facing.X;
    const int32 AheadY = Snapshot.PlayerY + Facing.Y;

    bool bAdjacentEnemy = false;
    for (const FABFPEntity& Entity : Snapshot.Entities)
    {
        if (Entity.Type == EABFPEntityType::Monster && Entity.HitPoints > 0 &&
            Entity.X == AheadX && Entity.Y == AheadY)
        {
            bAdjacentEnemy = true;
            break;
        }
    }

    bool bManualLock = false;
    const FABFPEntity* RangedTarget = Pawn->GetActiveRangedTarget(&bManualLock);
    const FABFPSpellEntry* QuickSpell = Pawn->GetQuickCastSpell();
    const bool bHasRangedOption = Snapshot.bHasLauncher ||
        (QuickSpell != nullptr && (QuickSpell->Flags & ABFPSpellFlags::NeedsAim) != 0);
    FString LofBlocker;
    const bool bLofBlocked = (RangedTarget != nullptr && bManualLock && bHasRangedOption && !bAdjacentEnemy) &&
        !Pawn->HasClearLineOfFireTo(RangedTarget->X, RangedTarget->Y, &LofBlocker);
    bool bInteractAhead = Snapshot.Shop.bActive;
    if (!bInteractAhead)
    {
        for (const FABFPCell& Cell : Snapshot.Cells)
        {
            if (Cell.X == AheadX && Cell.Y == AheadY &&
                (Cell.Terrain == EABFPTerrain::Door || Cell.Terrain == EABFPTerrain::Trap ||
                 Cell.Terrain == EABFPTerrain::Rubble || Cell.Terrain == EABFPTerrain::Shop))
            {
                bInteractAhead = true;
                break;
            }
        }
    }

    FLinearColor ReticleCol(0.94f, 0.90f, 0.78f, 0.42f);
    float Gap = 5.0f;
    float Arm = 6.0f;
    if (bAdjacentEnemy)
    {
        ReticleCol = FLinearColor(0.98f, 0.24f, 0.18f, 0.88f);
        Gap = 4.0f;
        Arm = 8.0f;
    }
    else if (bLofBlocked)
    {
        ReticleCol = FLinearColor(0.96f, 0.40f, 0.16f, 0.90f);
        Gap = 5.5f;
        Arm = 7.0f;
    }
    else if (RangedTarget && bManualLock)
    {
        ReticleCol = FLinearColor(1.0f, 0.84f, 0.24f, 0.85f);
        Gap = 4.5f;
        Arm = 7.5f;
    }
    else if (bInteractAhead)
    {
        ReticleCol = FLinearColor(0.36f, 0.94f, 0.58f, 0.72f);
        Gap = 4.5f;
        Arm = 6.5f;
    }

    const float Thick = 1.6f;
    DrawRect(ReticleCol, CX - Gap - Arm, CY - Thick * 0.5f, Arm, Thick);
    DrawRect(ReticleCol, CX + Gap,       CY - Thick * 0.5f, Arm, Thick);
    DrawRect(ReticleCol, CX - Thick * 0.5f, CY - Gap - Arm, Thick, Arm);
    DrawRect(ReticleCol, CX - Thick * 0.5f, CY + Gap,       Thick, Arm);
    DrawRect(ReticleCol, CX - 1.0f, CY - 1.0f, 2.0f, 2.0f);

    float TagY = CY + Gap + Arm + 8.0f;
    if (bLofBlocked)
    {
        UFont* SmallFont = GEngine->GetSmallFont();
        FString TagText = LofBlocker.IsEmpty()
            ? TEXT("SHOT BLOCKED")
            : FString::Printf(TEXT("SHOT BLOCKED BY %s"), *LofBlocker.Left(18).ToUpper());
        float TW = 0.0f, TH = 0.0f;
        GetTextSize(TagText, TW, TH, SmallFont, 0.82f);
        const float PillW = TW + 14.0f;
        DrawRect(FLinearColor(0.14f, 0.04f, 0.03f, 0.80f), CX - PillW * 0.5f, TagY, PillW, 18.0f);
        DrawRect(FLinearColor(0.96f, 0.36f, 0.14f, 0.85f), CX - PillW * 0.5f, TagY, PillW, 1.5f);
        DrawText(TagText, FLinearColor(1.0f, 0.62f, 0.34f), CX - TW * 0.5f, TagY + 3.0f, SmallFont, 0.82f);
    }
}

void AABFPHUD::DrawEventBanner(const AABFPFirstPersonPawn* Pawn, const FABFPSnapshot& Snapshot)
{
    if (!GetWorld() || Snapshot.bPlayerDead) return;
    if (!Pawn->HasAuthoritativeState() && Pawn->IsLiveMode()) return;

    const double Now = GetWorld()->GetTimeSeconds();

    /* Detect hero reset / new game cleanly without false level-up banner */
    const bool bHeroChanged = !LastObservedHeroName.IsEmpty() && !Snapshot.PlayerName.IsEmpty() &&
        LastObservedHeroName != Snapshot.PlayerName;
    if (bHeroChanged)
    {
        LastObservedDepth = INDEX_NONE;
        LastObservedLevel = 0;
        LastObservedBannerTurn = INDEX_NONE;
    }
    if (!Snapshot.PlayerName.IsEmpty())
    {
        LastObservedHeroName = Snapshot.PlayerName;
    }

    if (LastObservedDepth == INDEX_NONE)
    {
        LastObservedDepth = Snapshot.DungeonDepth;
        LastObservedLevel = Snapshot.PlayerLevel;
    }
    else
    {
        if (Snapshot.PlayerLevel > LastObservedLevel && LastObservedLevel > 0)
        {
            ActiveBannerTitle = FString::Printf(TEXT("LEVEL UP!  LEVEL %d"), Snapshot.PlayerLevel);
            ActiveBannerSubtitle = Snapshot.PlayerNewSpells > 0
                ? FString::Printf(TEXT("You feel more experienced  ·  +%d Spell%s to Study [S]"),
                    Snapshot.PlayerNewSpells, Snapshot.PlayerNewSpells == 1 ? TEXT("") : TEXT("s"))
                : TEXT("Your prowess grows deeper in the dungeons of Angband");
            ActiveBannerAccent = FLinearColor(1.0f, 0.86f, 0.26f, 1.0f);
            ActiveBannerStartTime = Now;
            ActiveBannerDuration = 3.4f;
        }
        else if (Snapshot.DungeonDepth != LastObservedDepth)
        {
            if (Snapshot.DungeonDepth == 0)
            {
                ActiveBannerTitle = TEXT("TOWN  —  SURFACE");
                ActiveBannerSubtitle = TEXT("Rest, resupply, and prepare for your next descent");
            }
            else
            {
                ActiveBannerTitle = FString::Printf(TEXT("DEPTH %d  —  %d FT"),
                    Snapshot.DungeonDepth, Snapshot.DungeonDepth * 50);
                ActiveBannerSubtitle = GetBiomeNameForDepth(Snapshot.DungeonDepth).ToUpper();
            }
            ActiveBannerAccent = GetBiomeAccentForDepth(Snapshot.DungeonDepth);
            ActiveBannerStartTime = Now;
            ActiveBannerDuration = 3.2f;
        }
        LastObservedDepth = Snapshot.DungeonDepth;
        LastObservedLevel = Snapshot.PlayerLevel;
    }

    if (Snapshot.Turn != LastObservedBannerTurn)
    {
        LastObservedBannerTurn = Snapshot.Turn;
        for (const FABFPMessage& Msg : Snapshot.Messages)
        {
            const FString LowMsg = Msg.Text.ToLower();
            if (LowMsg.Contains(TEXT("ceiling falls in behind you")))
            {
                ActiveBannerTitle = TEXT("CEILING COLLAPSED BEHIND YOU!");
                ActiveBannerSubtitle = TEXT("Block-fall trap sealed the tunnel  ·  Face wall + [F] to tunnel or [T] to escape");
                ActiveBannerAccent = FLinearColor(1.0f, 0.44f, 0.14f, 1.0f);
                ActiveBannerStartTime = Now;
                ActiveBannerDuration = 4.4f;
                break;
            }
            if (LowMsg.Contains(TEXT("cave ceiling collapses")) || LowMsg.Contains(TEXT("the ground shakes")))
            {
                ActiveBannerTitle = TEXT("EARTHQUAKE!");
                ActiveBannerSubtitle = TEXT("Rock shifts around you  ·  Use [F] to clear rubble or tunnel through walls");
                ActiveBannerAccent = FLinearColor(0.98f, 0.54f, 0.18f, 1.0f);
                ActiveBannerStartTime = Now;
                ActiveBannerDuration = 3.8f;
                break;
            }
        }
    }

    const float Elapsed = static_cast<float>(Now - ActiveBannerStartTime);
    if (Elapsed < 0.0f || Elapsed > ActiveBannerDuration || ActiveBannerTitle.IsEmpty()) return;

    float Alpha = 1.0f;
    if (Elapsed < 0.30f) Alpha = Elapsed / 0.30f;
    else if (Elapsed > ActiveBannerDuration - 0.75f) Alpha = FMath::Clamp((ActiveBannerDuration - Elapsed) / 0.75f, 0.0f, 1.0f);

    UFont* LargeFont = GEngine->GetLargeFont();
    UFont* SmallFont = GEngine->GetSmallFont();
    float TW = 0.0f, TH = 0.0f, SW = 0.0f, SH = 0.0f;
    GetTextSize(ActiveBannerTitle, TW, TH, LargeFont, 1.15f);
    GetTextSize(ActiveBannerSubtitle, SW, SH, SmallFont, 0.96f);

    const float BoxW = FMath::Max(FMath::Max(TW, SW) + 56.0f, 340.0f);
    const float BoxH = TH + SH + 28.0f;
    const float BoxX = (Canvas->ClipX - BoxW) * 0.5f;
    const float BoxY = 122.0f;

    DrawRect(FLinearColor(0.03f, 0.035f, 0.05f, 0.78f * Alpha), BoxX, BoxY, BoxW, BoxH);
    DrawRect(FLinearColor(ActiveBannerAccent.R, ActiveBannerAccent.G, ActiveBannerAccent.B, 0.92f * Alpha),
        BoxX, BoxY, BoxW, 2.5f);
    DrawRect(FLinearColor(ActiveBannerAccent.R, ActiveBannerAccent.G, ActiveBannerAccent.B, 0.45f * Alpha),
        BoxX + 24.0f, BoxY + BoxH - 1.5f, BoxW - 48.0f, 1.5f);

    DrawText(ActiveBannerTitle,
        FLinearColor(ActiveBannerAccent.R, ActiveBannerAccent.G, ActiveBannerAccent.B, Alpha),
        (Canvas->ClipX - TW) * 0.5f, BoxY + 9.0f, LargeFont, 1.15f);
    DrawText(ActiveBannerSubtitle,
        FLinearColor(0.90f, 0.88f, 0.82f, Alpha * 0.94f),
        (Canvas->ClipX - SW) * 0.5f, BoxY + TH + 15.0f, SmallFont, 0.96f);
}

void AABFPHUD::DrawStatusPills(const AABFPFirstPersonPawn* Pawn, const FABFPSnapshot& Snapshot,
    float PanelX, float TopY, float PanelW)
{
    const int32 S = Snapshot.PlayerStatusFlags;
    if (S == 0) return;

    struct FPillSpec
    {
        FString Label;
        FLinearColor TextCol;
        FLinearColor BgCol;
    };

    TArray<FPillSpec> Pills;
    auto AddPill = [&Pills](const FString& Text, const FLinearColor& TextCol, const FLinearColor& BgCol)
    {
        Pills.Add({ Text, TextCol, BgCol });
    };

    /* Urgent debuffs first */
    if (S & ABFPPlayerStatusFlags::Paralyzed) AddPill(TEXT("PARALYZED"), FLinearColor(1.0f, 0.30f, 0.28f), FLinearColor(0.24f, 0.04f, 0.04f, 0.92f));
    if (S & ABFPPlayerStatusFlags::Blind)     AddPill(TEXT("BLIND"),     FLinearColor(0.96f, 0.55f, 0.24f), FLinearColor(0.18f, 0.08f, 0.03f, 0.92f));
    if (S & ABFPPlayerStatusFlags::Poisoned)  AddPill(TEXT("POISON"),    FLinearColor(0.32f, 0.98f, 0.40f), FLinearColor(0.05f, 0.20f, 0.07f, 0.92f));
    if (S & ABFPPlayerStatusFlags::Confused)  AddPill(TEXT("CONFUSED"),  FLinearColor(0.88f, 0.54f, 1.0f),  FLinearColor(0.18f, 0.06f, 0.24f, 0.92f));
    if (S & ABFPPlayerStatusFlags::Stunned)   AddPill(TEXT("STUNNED"),   FLinearColor(1.0f, 0.62f, 0.26f),  FLinearColor(0.22f, 0.10f, 0.04f, 0.92f));
    if (S & ABFPPlayerStatusFlags::Cut)       AddPill(TEXT("BLEEDING"),  FLinearColor(0.98f, 0.34f, 0.32f), FLinearColor(0.22f, 0.05f, 0.05f, 0.92f));
    if (S & ABFPPlayerStatusFlags::Afraid)    AddPill(TEXT("AFRAID"),    FLinearColor(0.96f, 0.78f, 0.30f), FLinearColor(0.20f, 0.14f, 0.04f, 0.92f));
    if (S & ABFPPlayerStatusFlags::Image)     AddPill(TEXT("HALLUC"),    FLinearColor(0.98f, 0.50f, 0.90f), FLinearColor(0.20f, 0.06f, 0.20f, 0.92f));
    if (S & ABFPPlayerStatusFlags::Slow)      AddPill(TEXT("SLOWED"),    FLinearColor(0.88f, 0.58f, 0.36f), FLinearColor(0.16f, 0.09f, 0.05f, 0.92f));

    /* Recall & positive buffs */
    if (S & ABFPPlayerStatusFlags::Recall)
    {
        const FString RecText = Snapshot.PlayerRecallTurns > 0
            ? FString::Printf(TEXT("RECALL (%d)"), Snapshot.PlayerRecallTurns)
            : TEXT("RECALL");
        AddPill(RecText, FLinearColor(0.42f, 0.92f, 1.0f), FLinearColor(0.05f, 0.16f, 0.24f, 0.92f));
    }
    if (S & ABFPPlayerStatusFlags::Fast)      AddPill(TEXT("HASTE"),     FLinearColor(0.40f, 0.98f, 0.64f), FLinearColor(0.05f, 0.18f, 0.12f, 0.90f));
    if (S & ABFPPlayerStatusFlags::Berserk)   AddPill(TEXT("BERSERK"),   FLinearColor(1.0f, 0.48f, 0.28f),  FLinearColor(0.22f, 0.08f, 0.04f, 0.90f));
    if (S & ABFPPlayerStatusFlags::Hero)      AddPill(TEXT("HERO"),      FLinearColor(1.0f, 0.86f, 0.36f),  FLinearColor(0.20f, 0.15f, 0.04f, 0.90f));
    if (S & ABFPPlayerStatusFlags::Blessed)   AddPill(TEXT("BLESSED"),   FLinearColor(0.96f, 0.92f, 0.60f), FLinearColor(0.16f, 0.15f, 0.06f, 0.90f));
    if (S & ABFPPlayerStatusFlags::Shield)    AddPill(TEXT("SHIELD"),    FLinearColor(0.56f, 0.86f, 1.0f),  FLinearColor(0.06f, 0.14f, 0.22f, 0.90f));
    if (S & ABFPPlayerStatusFlags::ProtEvil)  AddPill(TEXT("PROT EVIL"), FLinearColor(0.92f, 0.86f, 0.56f), FLinearColor(0.16f, 0.14f, 0.07f, 0.90f));
    if (S & ABFPPlayerStatusFlags::Telepathy) AddPill(TEXT("ESP"),       FLinearColor(0.76f, 0.66f, 1.0f),  FLinearColor(0.12f, 0.08f, 0.22f, 0.90f));
    if (S & ABFPPlayerStatusFlags::SeeInvis)  AddPill(TEXT("SEE INV"),   FLinearColor(0.66f, 0.90f, 0.98f), FLinearColor(0.06f, 0.14f, 0.18f, 0.90f));
    if (S & ABFPPlayerStatusFlags::OppFire)   AddPill(TEXT("rFIRE"),     FLinearColor(1.0f, 0.56f, 0.28f),  FLinearColor(0.20f, 0.08f, 0.04f, 0.90f));
    if (S & ABFPPlayerStatusFlags::OppCold)   AddPill(TEXT("rCOLD"),     FLinearColor(0.58f, 0.90f, 1.0f),  FLinearColor(0.06f, 0.14f, 0.20f, 0.90f));
    if (S & ABFPPlayerStatusFlags::OppAcid)   AddPill(TEXT("rACID"),     FLinearColor(0.64f, 0.96f, 0.42f), FLinearColor(0.08f, 0.18f, 0.05f, 0.90f));
    if (S & ABFPPlayerStatusFlags::OppElec)   AddPill(TEXT("rELEC"),     FLinearColor(0.68f, 0.82f, 1.0f),  FLinearColor(0.06f, 0.11f, 0.22f, 0.90f));
    if (S & ABFPPlayerStatusFlags::OppPois)   AddPill(TEXT("rPOIS"),     FLinearColor(0.46f, 0.96f, 0.58f), FLinearColor(0.05f, 0.18f, 0.09f, 0.90f));

    if (Pills.Num() == 0) return;

    UFont* SmallFont = GEngine->GetSmallFont();
    const float PillH = 19.0f;
    const float GapX = 5.0f;
    const float GapY = 4.0f;
    float CurX = PanelX;
    float CurY = TopY - PillH - 5.0f;

    for (const FPillSpec& P : Pills)
    {
        float TW = 0.0f, TH = 0.0f;
        GetTextSize(P.Label, TW, TH, SmallFont, 0.80f);
        const float PW = TW + 12.0f;
        if (CurX > PanelX && CurX + PW > PanelX + PanelW + 40.0f)
        {
            CurX = PanelX;
            CurY -= (PillH + GapY);
        }
        DrawRect(P.BgCol, CurX, CurY, PW, PillH);
        DrawRect(FLinearColor(P.TextCol.R, P.TextCol.G, P.TextCol.B, 0.85f), CurX, CurY, PW, 1.5f);
        DrawText(P.Label, P.TextCol, CurX + 6.0f, CurY + 3.0f, SmallFont, 0.80f);
        CurX += PW + GapX;
    }
}

void AABFPHUD::DrawVitalsPanel(const AABFPFirstPersonPawn* Pawn, const FABFPSnapshot& Snapshot)
{
    UFont* SmallFont = GEngine->GetSmallFont();
    UFont* MedFont = GEngine->GetMediumFont();

    const bool bHasIdentity = !Snapshot.PlayerName.IsEmpty() || !Snapshot.PlayerClassName.IsEmpty();
    const float PanelW = 358.0f;
    float PanelH = 152.0f;
    if (Snapshot.PlayerMaxMana > 0) PanelH += 22.0f;
    if (bHasIdentity) PanelH += 17.0f;

    const float X = 20.0f;
    const float Y = Canvas->ClipY - PanelH - 20.0f;
    float TopOfStackY = Y;

    auto DrawAutoModeBanner = [&](const FString& Text, const FLinearColor& Bg, const FLinearColor& Accent)
    {
        const float PillH = 22.0f;
        const float PillY = TopOfStackY - PillH - 5.0f;
        TopOfStackY = PillY;
        DrawRect(Bg, X, PillY, PanelW, PillH);
        DrawRect(Accent, X, PillY, PanelW, 2.0f);
        DrawText(Text, Accent, X + 10.0f, PillY + 4.0f, SmallFont, 0.85f);
    };

    if (Pawn->IsAutoExploring())
    {
        DrawAutoModeBanner(
            TEXT(">> AUTO-EXPLORING  ([Any Move / Esc] stop)"),
            FLinearColor(0.04f, 0.14f, 0.16f, 0.92f),
            FLinearColor(0.32f, 0.92f, 0.96f, 0.96f));
    }
    else if (Pawn->IsSmartResting())
    {
        DrawAutoModeBanner(
            TEXT(">> RESTING TO FULL  ([Any Move / Esc] stop)"),
            FLinearColor(0.05f, 0.12f, 0.18f, 0.92f),
            FLinearColor(0.54f, 0.86f, 1.00f, 0.96f));
    }
    else if (Pawn->IsRunModeEnabled() || Pawn->IsRunning())
    {
        const bool bRunningNow = Pawn->IsRunning();
        DrawAutoModeBanner(
            bRunningNow
                ? TEXT(">> RUNNING  ([Any Key] stop | [Num. / .] off)")
                : TEXT("RUN MODE: ON  ([Num8/Up] run | [Num. / .] off)"),
            bRunningNow ? FLinearColor(0.06f, 0.16f, 0.10f, 0.90f) : FLinearColor(0.12f, 0.09f, 0.04f, 0.88f),
            bRunningNow ? FLinearColor(0.32f, 0.94f, 0.52f, 0.95f) : FLinearColor(0.95f, 0.74f, 0.24f, 0.92f));
    }

    DrawStatusPills(Pawn, Snapshot, X, TopOfStackY, PanelW);

    DrawRect(FLinearColor(0.04f, 0.045f, 0.06f, 0.86f), X, Y, PanelW, PanelH);
    DrawRect(GetBiomeAccentForDepth(Snapshot.DungeonDepth), X, Y, PanelW, 2.5f);

    /* Sleek connection indicator dot + depth/biome header (replaces debug banner text) */
    const FLinearColor DotColor = Pawn->IsLiveMode()
        ? (Pawn->HasAuthoritativeState() ? FLinearColor(0.28f, 0.94f, 0.48f) : FLinearColor(0.96f, 0.78f, 0.22f))
        : FLinearColor(0.94f, 0.68f, 0.24f);
    DrawRect(DotColor, X + 12.0f, Y + 11.0f, 8.0f, 8.0f);

    const FString DepthLabel = Snapshot.DungeonDepth == 0
        ? TEXT("Town  ·  Surface")
        : FString::Printf(TEXT("DL %d (%dft)  ·  %s"),
            Snapshot.DungeonDepth, Snapshot.DungeonDepth * 50, *GetBiomeNameForDepth(Snapshot.DungeonDepth));
    DrawText(DepthLabel, FLinearColor(0.94f, 0.89f, 0.74f), X + 26.0f, Y + 8.0f, SmallFont, 0.92f);

    int32 PackSlotCount = 0;
    for (const FABFPInventoryItem& It : Snapshot.Inventory)
    {
        if (!It.bEquipped && (It.Flags & ABFPItemFlags::Quiver) == 0) ++PackSlotCount;
    }
    const FString PackText = FString::Printf(TEXT("Pack %d/23"), PackSlotCount);
    const FLinearColor PackCol = (PackSlotCount >= 21)
        ? FLinearColor(0.98f, 0.44f, 0.28f)
        : FLinearColor(0.72f, 0.78f, 0.84f);
    DrawText(PackText, PackCol, X + PanelW - 76.0f, Y + 8.0f, SmallFont, 0.84f);

    float CurY = Y + 27.0f;
    if (bHasIdentity)
    {
        const FString NamePart = Snapshot.PlayerName.IsEmpty() ? TEXT("Hero") : Snapshot.PlayerName;
        const FString RolePart = (!Snapshot.PlayerRaceName.IsEmpty() && !Snapshot.PlayerClassName.IsEmpty())
            ? FString::Printf(TEXT("%s %s"), *Snapshot.PlayerRaceName, *Snapshot.PlayerClassName)
            : (Snapshot.PlayerClassName.IsEmpty() ? Snapshot.PlayerRaceName : Snapshot.PlayerClassName);
        const FString IdLine = RolePart.IsEmpty()
            ? NamePart
            : FString::Printf(TEXT("%s  -  %s"), *NamePart, *RolePart);
        DrawText(IdLine, FLinearColor(0.86f, 0.82f, 0.72f), X + 12.0f, CurY, SmallFont, 0.86f);
        CurY += 17.0f;
    }

    /* Health bar */
    const float BarX = X + 12.0f;
    const float BarW = PanelW - 24.0f;
    const float BarH = 18.0f;
    const float HpRatio = Snapshot.PlayerMaxHitPoints > 0
        ? FMath::Clamp(static_cast<float>(Snapshot.PlayerHitPoints) / static_cast<float>(Snapshot.PlayerMaxHitPoints), 0.0f, 1.0f)
        : 0.0f;
    const FLinearColor HpColor = HpRatio > 0.55f ? FLinearColor(0.18f, 0.68f, 0.28f)
        : (HpRatio > 0.25f ? FLinearColor(0.86f, 0.56f, 0.12f) : FLinearColor(0.85f, 0.14f, 0.12f));

    DrawRect(FLinearColor(0.12f, 0.12f, 0.14f, 0.92f), BarX, CurY, BarW, BarH);
    DrawRect(HpColor, BarX, CurY, BarW * HpRatio, BarH);
    const FString HpText = Snapshot.PlayerMaxHitPoints > 0
        ? FString::Printf(TEXT("HP  %d / %d"), Snapshot.PlayerHitPoints, Snapshot.PlayerMaxHitPoints)
        : TEXT("HP  --");
    DrawText(HpText, FLinearColor::White, BarX + 8.0f, CurY + 2.0f, SmallFont, 0.95f);

    float StatsY = CurY + 24.0f;
    if (Snapshot.PlayerMaxMana > 0)
    {
        const float MpRatio = FMath::Clamp(
            static_cast<float>(Snapshot.PlayerMana) / static_cast<float>(Snapshot.PlayerMaxMana), 0.0f, 1.0f);
        DrawRect(FLinearColor(0.10f, 0.12f, 0.18f, 0.92f), BarX, StatsY, BarW, 14.0f);
        DrawRect(FLinearColor(0.20f, 0.45f, 0.92f), BarX, StatsY, BarW * MpRatio, 14.0f);
        DrawText(FString::Printf(TEXT("MP  %d / %d"), Snapshot.PlayerMana, Snapshot.PlayerMaxMana),
            FLinearColor(0.88f, 0.94f, 1.0f), BarX + 8.0f, StatsY, SmallFont, 0.85f);
        if (Snapshot.PlayerNewSpells > 0)
        {
            DrawText(FString::Printf(TEXT("+%d Study [S]"), Snapshot.PlayerNewSpells),
                FLinearColor(1.0f, 0.88f, 0.34f), BarX + BarW - 92.0f, StatsY, SmallFont, 0.84f);
        }
        StatsY += 21.0f;
    }

    const FString StatsLine = FString::Printf(TEXT("Lv %d   AC %d   Gold %d"),
        Snapshot.PlayerLevel, Snapshot.PlayerArmorClass, Snapshot.PlayerGold);
    DrawText(StatsLine, FLinearColor(0.95f, 0.86f, 0.60f), BarX, StatsY + 2.0f, MedFont, 0.86f);
    if (Snapshot.PlayerMaxMana == 0 && Snapshot.PlayerNewSpells > 0)
    {
        DrawText(FString::Printf(TEXT("+%d Spells [S]"), Snapshot.PlayerNewSpells),
            FLinearColor(1.0f, 0.88f, 0.34f), BarX + BarW - 98.0f, StatsY + 4.0f, SmallFont, 0.84f);
    }

    const FString SpeedStr = Snapshot.PlayerSpeed == 0
        ? TEXT("Norm")
        : (Snapshot.PlayerSpeed > 0
            ? FString::Printf(TEXT("+%d"), Snapshot.PlayerSpeed)
            : FString::Printf(TEXT("%d"), Snapshot.PlayerSpeed));

    const FString FoodLabel = Snapshot.PlayerFoodPct >= 80 ? TEXT("Fed")
        : (Snapshot.PlayerFoodPct >= 30 ? TEXT("OK")
            : (Snapshot.PlayerFoodPct >= 15 ? TEXT("Hungry") : TEXT("Weak!")));
    const FLinearColor FoodColor = Snapshot.PlayerFoodPct >= 30
        ? FLinearColor(0.76f, 0.80f, 0.78f)
        : (Snapshot.PlayerFoodPct >= 15 ? FLinearColor(0.95f, 0.72f, 0.22f) : FLinearColor(0.95f, 0.25f, 0.20f));

    const FString SubLine1 = Snapshot.PlayerNextExp > Snapshot.PlayerExp
        ? FString::Printf(TEXT("EXP %d/%d   Spd %s   Turn %lld"),
            Snapshot.PlayerExp, Snapshot.PlayerNextExp, *SpeedStr, Snapshot.Turn)
        : FString::Printf(TEXT("EXP %d   Spd %s   Turn %lld"),
            Snapshot.PlayerExp, *SpeedStr, Snapshot.Turn);
    DrawText(SubLine1, FLinearColor(0.76f, 0.80f, 0.84f), BarX, StatsY + 24.0f, SmallFont, 0.84f);

    /* Sleek XP progress bar beneath EXP line */
    const float XpBarY = StatsY + 39.0f;
    const float XpRatio = (Snapshot.PlayerNextExp > 0)
        ? FMath::Clamp(static_cast<float>(Snapshot.PlayerExp) / static_cast<float>(Snapshot.PlayerNextExp), 0.0f, 1.0f)
        : 1.0f;
    DrawRect(FLinearColor(0.10f, 0.10f, 0.13f, 0.90f), BarX, XpBarY, BarW, 4.0f);
    DrawRect(FLinearColor(0.92f, 0.72f, 0.22f, 0.92f), BarX, XpBarY, BarW * XpRatio, 4.0f);

    DrawText(FString::Printf(TEXT("Food: %s (%d%%)"), *FoodLabel, Snapshot.PlayerFoodPct),
        FoodColor, BarX, StatsY + 47.0f, SmallFont, 0.85f);

    /* Live equipped light source & remaining fuel turns */
    const int32 FuelTurns = Pawn->GetEquippedLightFuelTurns();
    const FString& LightLabel = Pawn->GetEquippedLightLabel();
    FString FuelText;
    FLinearColor FuelCol(0.94f, 0.80f, 0.46f);
    if (FuelTurns == -2)
    {
        FuelText = FString::Printf(TEXT("%s: Inf"), LightLabel.IsEmpty() ? TEXT("Light") : *LightLabel);
        FuelCol = FLinearColor(0.58f, 0.90f, 1.0f);
    }
    else if (FuelTurns > 0)
    {
        FuelText = FString::Printf(TEXT("%s: %dt"), LightLabel.IsEmpty() ? TEXT("Light") : *LightLabel, FuelTurns);
        if (FuelTurns < 150)
        {
            const float Now = GetWorld() ? static_cast<float>(GetWorld()->GetTimeSeconds()) : 0.0f;
            const float Pulse = 0.55f + 0.45f * FMath::Sin(Now * 6.5f);
            FuelCol = FLinearColor(1.0f, 0.22f + 0.16f * Pulse, 0.16f);
        }
        else if (FuelTurns < 500)
        {
            FuelCol = FLinearColor(0.98f, 0.72f, 0.22f);
        }
    }
    else if (FuelTurns == 0)
    {
        FuelText = FString::Printf(TEXT("%s: EMPTY!"), LightLabel.IsEmpty() ? TEXT("Light") : *LightLabel);
        FuelCol = FLinearColor(1.0f, 0.24f, 0.18f);
    }
    else
    {
        FuelText = TEXT("Light: None");
        FuelCol = FLinearColor(0.62f, 0.64f, 0.70f);
    }
    DrawText(FuelText, FuelCol, BarX + 148.0f, StatsY + 47.0f, SmallFont, 0.84f);

    if (Snapshot.bHasLauncher)
    {
        int32 AmmoTotal = 0;
        for (const FABFPInventoryItem& Item : Snapshot.Inventory)
        {
            if (!Item.bEquipped && (Item.Flags & ABFPItemFlags::Ammo) != 0)
            {
                AmmoTotal += FMath::Max(1, Item.Quantity);
            }
        }
        const FString AmmoText = AmmoTotal > 0
            ? FString::Printf(TEXT("Ammo: %d [Z]"), AmmoTotal)
            : TEXT("No Ammo [Z]");
        const FLinearColor AmmoColor = AmmoTotal > 0
            ? FLinearColor(0.62f, 0.84f, 0.96f)
            : FLinearColor(0.92f, 0.62f, 0.28f);
        DrawText(AmmoText, AmmoColor, BarX, StatsY + 64.0f, SmallFont, 0.84f);
    }
    else
    {
        DrawText(TEXT("[K] Sheet   [I] Pack   [Num*] Explore"),
            FLinearColor(0.62f, 0.68f, 0.76f), BarX, StatsY + 64.0f, SmallFont, 0.80f);
    }
}

void AABFPHUD::DrawMessageLog(const AABFPFirstPersonPawn* Pawn)
{
    const TArray<FABFPMessage>& History = Pawn->GetMessageHistory();
    if (History.Num() == 0) return;

    UFont* SmallFont = GEngine->GetSmallFont();
    const int32 VisibleLines = FMath::Min(History.Num(), 7);
    const int32 MaxScroll = FMath::Max(0, History.Num() - VisibleLines);
    const int32 ScrollOff = FMath::Clamp(Pawn->GetMessageScrollOffset(), 0, MaxScroll);
    const float LineHeight = 18.0f;
    const float PanelW = FMath::Min(620.0f, Canvas->ClipX * 0.48f);
    const float PanelH = VisibleLines * LineHeight + 18.0f;
    const float X = Canvas->ClipX - PanelW - 20.0f;
    const float Y = Canvas->ClipY - PanelH - 20.0f;

    DrawRect(FLinearColor(0.04f, 0.045f, 0.06f, 0.78f), X, Y, PanelW, PanelH);
    DrawRect(ScrollOff > 0 ? FLinearColor(0.94f, 0.76f, 0.28f, 0.86f) : FLinearColor(0.55f, 0.43f, 0.22f, 0.60f),
        X, Y, PanelW, 2.0f);

    const int32 StartIdx = FMath::Max(0, History.Num() - VisibleLines - ScrollOff);
    const int32 MaxChars = FMath::Max(24, static_cast<int32>((PanelW - 20.0f) / 7.5f));
    for (int32 Row = 0; Row < VisibleLines; ++Row)
    {
        const FABFPMessage& Msg = History[StartIdx + Row];
        const float AgeAlpha = FMath::Lerp(0.52f, 1.0f, static_cast<float>(Row + 1) / static_cast<float>(VisibleLines));
        const FString Lower = Msg.Text.ToLower();
        FLinearColor TextColor(0.88f, 0.86f, 0.80f, AgeAlpha);
        if (Lower.Contains(TEXT("welcome to level")) || Lower.Contains(TEXT("level up")) ||
            Lower.Contains(TEXT("artifact")) || Lower.Contains(TEXT("yanked")) || Lower.Contains(TEXT("recall")))
        {
            TextColor = FLinearColor(1.0f, 0.88f, 0.30f, AgeAlpha);
        }
        else if (Lower.Contains(TEXT("low hitpoint")) || Lower.Contains(TEXT("poisoned")) ||
                 Lower.Contains(TEXT("confused")) || Lower.Contains(TEXT("blind")) ||
                 Lower.Contains(TEXT("paralyz")) || Lower.Contains(TEXT("stunned")) ||
                 Lower.Contains(TEXT("trap")) || Lower.Contains(TEXT("afraid")) ||
                 Lower.Contains(TEXT("ceiling falls")) || Lower.Contains(TEXT("ground shakes")) ||
                 Lower.Contains(TEXT("die.")))
        {
            TextColor = FLinearColor(1.0f, 0.34f, 0.42f, AgeAlpha);
        }
        else if (Lower.Contains(TEXT("hits you")) || Lower.Contains(TEXT("bites you")) ||
                 Lower.Contains(TEXT("claws you")) || Lower.Contains(TEXT("touches you")) ||
                 Lower.Contains(TEXT("gazes at you")) || Lower.Contains(TEXT("stings you")) ||
                 Lower.Contains(TEXT("crushes you")) || Lower.Contains(TEXT("breathes")))
        {
            TextColor = FLinearColor(1.0f, 0.42f, 0.32f, AgeAlpha);
        }
        else if (Lower.Contains(TEXT("you have slain")) || Lower.Contains(TEXT("you destroy")) ||
                 Lower.Contains(TEXT("you hit")) || Lower.Contains(TEXT("critical")) ||
                 Lower.Contains(TEXT("damage")) || Lower.Contains(TEXT("killed")))
        {
            TextColor = FLinearColor(1.0f, 0.66f, 0.34f, AgeAlpha);
        }
        else if (Lower.Contains(TEXT("feel better")) || Lower.Contains(TEXT("healed")) ||
                 Lower.Contains(TEXT("no longer")) || Lower.Contains(TEXT("righteous")) ||
                 Lower.Contains(TEXT("heroic")) || Lower.Contains(TEXT("faster")) ||
                 Lower.Contains(TEXT("saved")))
        {
            TextColor = FLinearColor(0.42f, 0.92f, 0.56f, AgeAlpha);
        }
        else if (Lower.Contains(TEXT("pick")) || Lower.Contains(TEXT("gold")) ||
                 Lower.Contains(TEXT("bought")) || Lower.Contains(TEXT("sold")) ||
                 Lower.Contains(TEXT("you have")))
        {
            TextColor = FLinearColor(0.95f, 0.82f, 0.34f, AgeAlpha);
        }
        else if (Lower.Contains(TEXT("cast")) || Lower.Contains(TEXT("spell")) ||
                 Lower.Contains(TEXT("learned")) || Lower.Contains(TEXT("bolt")) ||
                 Lower.Contains(TEXT("scroll")) || Lower.Contains(TEXT("wand")))
        {
            TextColor = FLinearColor(0.56f, 0.84f, 1.0f, AgeAlpha);
        }
        FString DisplayText = Msg.Text;
        if (DisplayText.Len() > MaxChars)
        {
            DisplayText = DisplayText.Left(MaxChars - 3) + TEXT("...");
        }
        DrawText(DisplayText, TextColor, X + 10.0f, Y + 9.0f + Row * LineHeight, SmallFont, 0.92f);
    }
    if (MaxScroll > 0)
    {
        const FString ScrollHint = ScrollOff > 0
            ? FString::Printf(TEXT("[-/=] +%d older"), ScrollOff)
            : FString::Printf(TEXT("[-/=] Log (%d)"), History.Num());
        float SW = 0.0f, SH = 0.0f;
        GetTextSize(ScrollHint, SW, SH, SmallFont, 0.76f);
        DrawText(ScrollHint,
            ScrollOff > 0 ? FLinearColor(1.0f, 0.86f, 0.36f) : FLinearColor(0.58f, 0.62f, 0.70f),
            X + PanelW - SW - 8.0f, Y + 4.0f, SmallFont, 0.76f);
    }
}

void AABFPHUD::DrawMinimap(const AABFPFirstPersonPawn* Pawn, const FABFPSnapshot& Snapshot)
{
    const TMap<FIntPoint, EABFPTerrain>& ExploredMap = Pawn->GetExploredLevelMap();
    if (Snapshot.Cells.Num() == 0 && ExploredMap.Num() == 0) return;

    UFont* SmallFont = GEngine->GetSmallFont();
    UFont* MedFont = GEngine->GetMediumFont();
    const bool bExpanded = Pawn->IsMinimapExpanded() && Pawn->GetActiveMenu() == EABFPMenuMode::None;

    auto GetTerrainColor = [](EABFPTerrain Terrain, bool bVisible, bool bLit) -> FLinearColor
    {
        switch (Terrain)
        {
        case EABFPTerrain::Wall:
            return bVisible ? FLinearColor(0.46f, 0.48f, 0.54f) : FLinearColor(0.24f, 0.27f, 0.33f);
        case EABFPTerrain::Vein:
            return bVisible ? FLinearColor(0.80f, 0.62f, 0.26f) : FLinearColor(0.42f, 0.34f, 0.16f);
        case EABFPTerrain::Floor:
            return bVisible
                ? (bLit ? FLinearColor(0.20f, 0.21f, 0.23f) : FLinearColor(0.13f, 0.14f, 0.17f))
                : FLinearColor(0.085f, 0.095f, 0.125f);
        case EABFPTerrain::Door:
            return bVisible ? FLinearColor(0.84f, 0.48f, 0.16f) : FLinearColor(0.58f, 0.34f, 0.12f);
        case EABFPTerrain::DoorOpen:
        case EABFPTerrain::DoorBroken:
            return bVisible ? FLinearColor(0.56f, 0.38f, 0.18f) : FLinearColor(0.36f, 0.26f, 0.14f);
        case EABFPTerrain::StairsUp:
            return FLinearColor(0.94f, 0.94f, 1.0f);
        case EABFPTerrain::StairsDown:
            return FLinearColor(0.24f, 0.78f, 1.0f);
        case EABFPTerrain::Rubble:
            return bVisible ? FLinearColor(0.50f, 0.42f, 0.34f) : FLinearColor(0.30f, 0.26f, 0.22f);
        case EABFPTerrain::Shop:
            return FLinearColor(0.98f, 0.68f, 0.18f);
        case EABFPTerrain::Trap:
            return FLinearColor(0.96f, 0.22f, 0.18f);
        case EABFPTerrain::Lava:
            return bVisible ? FLinearColor(1.0f, 0.32f, 0.06f) : FLinearColor(0.58f, 0.18f, 0.04f);
        default:
            return FLinearColor(0.18f, 0.20f, 0.24f);
        }
    };

    if (!bExpanded)
    {
        const int32 Radius = 10;
        const int32 GridSide = Radius * 2 + 1;
        const float TilePx = 8.0f;
        const float MapSize = GridSide * TilePx;
        const float Pad = 10.0f;
        const float HeaderH = 18.0f;
        const float OriginX = Canvas->ClipX - MapSize - Pad * 2.0f - 20.0f;
        const float OriginY = 20.0f;

        DrawRect(FLinearColor(0.03f, 0.035f, 0.05f, 0.84f), OriginX, OriginY, MapSize + Pad * 2.0f, MapSize + Pad * 2.0f + HeaderH);
        DrawRect(FLinearColor(0.55f, 0.43f, 0.22f, 0.70f), OriginX, OriginY, MapSize + Pad * 2.0f, 2.0f);
        DrawText(TEXT("MAP  ([M / Num/] full)"),
            FLinearColor(0.90f, 0.82f, 0.56f), OriginX + Pad, OriginY + 5.0f, SmallFont, 0.80f);

        const float BaseX = OriginX + Pad;
        const float BaseY = OriginY + Pad + HeaderH;

        for (const FABFPCell& Cell : Snapshot.Cells)
        {
            if (Cell.Terrain == EABFPTerrain::Unknown) continue;
            const int32 RelX = Cell.X - Snapshot.PlayerX + Radius;
            const int32 RelY = Cell.Y - Snapshot.PlayerY + Radius;
            if (RelX < 0 || RelX >= GridSide || RelY < 0 || RelY >= GridSide) continue;

            const FLinearColor Color = GetTerrainColor(Cell.Terrain, Cell.bVisible, Cell.bLit);
            DrawRect(Color, BaseX + RelX * TilePx, BaseY + RelY * TilePx, TilePx - 1.0f, TilePx - 1.0f);
        }

        const int64 LockedId = Pawn->GetLockedTargetId();
        for (const FABFPEntity& Entity : Snapshot.Entities)
        {
            const int32 RelX = Entity.X - Snapshot.PlayerX + Radius;
            const int32 RelY = Entity.Y - Snapshot.PlayerY + Radius;
            if (RelX < 0 || RelX >= GridSide || RelY < 0 || RelY >= GridSide) continue;
            FLinearColor DotColor = (Entity.Type == EABFPEntityType::Monster)
                ? FLinearColor(0.95f, 0.20f, 0.16f)
                : FLinearColor(0.98f, 0.84f, 0.22f);
            if (Entity.Type == EABFPEntityType::Monster && Entity.Id == LockedId)
            {
                DotColor = FLinearColor(1.0f, 0.92f, 0.22f);
            }
            DrawRect(DotColor, BaseX + RelX * TilePx + 1.5f, BaseY + RelY * TilePx + 1.5f, TilePx - 3.0f, TilePx - 3.0f);
        }

        const float PlayerCenterX = BaseX + Radius * TilePx + TilePx * 0.5f;
        const float PlayerCenterY = BaseY + Radius * TilePx + TilePx * 0.5f;
        const FIntPoint Facing = Pawn->GetFacingGridDelta();
        DrawLine(PlayerCenterX, PlayerCenterY,
            PlayerCenterX + Facing.X * TilePx * 1.6f,
            PlayerCenterY + Facing.Y * TilePx * 1.6f,
            FLinearColor(0.32f, 0.96f, 0.58f), 2.0f);
        DrawRect(FLinearColor(0.32f, 0.96f, 0.58f),
            BaseX + Radius * TilePx + 1.0f, BaseY + Radius * TilePx + 1.0f, TilePx - 2.0f, TilePx - 2.0f);
        return;
    }

    /* Full-level discovered map overlay */
    DrawRect(FLinearColor(0.01f, 0.012f, 0.02f, 0.50f), 0.0f, 0.0f, Canvas->ClipX, Canvas->ClipY);

    TMap<FIntPoint, const FABFPCell*> LiveCells;
    LiveCells.Reserve(Snapshot.Cells.Num());
    for (const FABFPCell& Cell : Snapshot.Cells)
    {
        LiveCells.Add(FIntPoint(Cell.X, Cell.Y), &Cell);
    }

    int32 MinX = Snapshot.PlayerX;
    int32 MaxX = Snapshot.PlayerX;
    int32 MinY = Snapshot.PlayerY;
    int32 MaxY = Snapshot.PlayerY;
    int32 DiscoveredCount = 0;

    if (ExploredMap.Num() > 0)
    {
        for (const TPair<FIntPoint, EABFPTerrain>& Pair : ExploredMap)
        {
            if (Pair.Value == EABFPTerrain::Unknown) continue;
            MinX = FMath::Min(MinX, Pair.Key.X);
            MaxX = FMath::Max(MaxX, Pair.Key.X);
            MinY = FMath::Min(MinY, Pair.Key.Y);
            MaxY = FMath::Max(MaxY, Pair.Key.Y);
            ++DiscoveredCount;
        }
    }
    else
    {
        for (const FABFPCell& Cell : Snapshot.Cells)
        {
            if (Cell.Terrain == EABFPTerrain::Unknown) continue;
            MinX = FMath::Min(MinX, Cell.X);
            MaxX = FMath::Max(MaxX, Cell.X);
            MinY = FMath::Min(MinY, Cell.Y);
            MaxY = FMath::Max(MaxY, Cell.Y);
            ++DiscoveredCount;
        }
    }

    const int32 MarginTiles = 1;
    const int32 GridW = FMath::Max(1, (MaxX - MinX + 1) + MarginTiles * 2);
    const int32 GridH = FMath::Max(1, (MaxY - MinY + 1) + MarginTiles * 2);

    const float Pad = 14.0f;
    const float HeaderH = 26.0f;
    const float LegendH = 22.0f;
    const float MaxPanelW = FMath::Clamp(Canvas->ClipX - 72.0f, 420.0f, 1280.0f);
    const float MaxPanelH = FMath::Clamp(Canvas->ClipY - 196.0f, 220.0f, 700.0f);
    const float AvailW = MaxPanelW - Pad * 2.0f;
    const float AvailH = MaxPanelH - Pad * 2.0f - HeaderH - LegendH;

    const float FitTilePx = FMath::Min(AvailW / static_cast<float>(GridW), AvailH / static_cast<float>(GridH));
    const float TilePx = FMath::Clamp(FitTilePx, 2.5f, 12.0f);
    const float MapW = GridW * TilePx;
    const float MapH = GridH * TilePx;

    const float PanelW = FMath::Max(520.0f, MapW + Pad * 2.0f);
    const float PanelH = FMath::Max(200.0f, MapH + Pad * 2.0f + HeaderH + LegendH);
    const float OriginX = (Canvas->ClipX - PanelW) * 0.5f;
    const float OriginY = FMath::Max(20.0f, (Canvas->ClipY - PanelH) * 0.42f);

    DrawRect(FLinearColor(0.032f, 0.038f, 0.056f, 0.94f), OriginX, OriginY, PanelW, PanelH);
    DrawRect(FLinearColor(0.72f, 0.56f, 0.24f, 0.90f), OriginX, OriginY, PanelW, 3.0f);
    DrawRect(FLinearColor(0.32f, 0.26f, 0.14f, 0.70f), OriginX, OriginY + PanelH - 2.0f, PanelW, 2.0f);

    const FString DepthTitle = (Snapshot.DungeonDepth == 0)
        ? TEXT("Town")
        : FString::Printf(TEXT("Depth %d (%dft)"), Snapshot.DungeonDepth, Snapshot.DungeonDepth * 50);
    const FString HeaderText = FString::Printf(
        TEXT("LEVEL MAP  —  %s  (%d tiles discovered)"), *DepthTitle, DiscoveredCount);
    DrawText(HeaderText, FLinearColor(0.98f, 0.86f, 0.48f), OriginX + Pad, OriginY + 7.0f, MedFont, 0.86f);
    DrawText(TEXT("[M / Esc] Close"), FLinearColor(0.78f, 0.82f, 0.88f),
        OriginX + PanelW - 116.0f, OriginY + 9.0f, SmallFont, 0.86f);
    DrawRect(FLinearColor(0.28f, 0.25f, 0.18f, 0.60f), OriginX + Pad, OriginY + HeaderH + 2.0f, PanelW - Pad * 2.0f, 1.0f);

    const float BaseX = OriginX + (PanelW - MapW) * 0.5f;
    const float BaseY = OriginY + HeaderH + Pad + (PanelH - HeaderH - LegendH - Pad * 2.0f - MapH) * 0.5f;
    const float Gap = (TilePx >= 5.5f) ? 1.0f : 0.0f;
    const float DrawTileSize = FMath::Max(1.5f, TilePx - Gap);

    auto DrawDiscoveredCell = [&](int32 CellX, int32 CellY, EABFPTerrain Terrain)
    {
        if (Terrain == EABFPTerrain::Unknown) return;
        const FABFPCell* const* LivePtr = LiveCells.Find(FIntPoint(CellX, CellY));
        const bool bVisible = LivePtr && *LivePtr && (*LivePtr)->bVisible;
        const bool bLit = LivePtr && *LivePtr && (*LivePtr)->bLit;
        const FLinearColor Color = GetTerrainColor(Terrain, bVisible, bLit);
        const float PX = BaseX + (CellX - MinX + MarginTiles) * TilePx;
        const float PY = BaseY + (CellY - MinY + MarginTiles) * TilePx;
        DrawRect(Color, PX, PY, DrawTileSize, DrawTileSize);
    };

    if (ExploredMap.Num() > 0)
    {
        for (const TPair<FIntPoint, EABFPTerrain>& Pair : ExploredMap)
        {
            DrawDiscoveredCell(Pair.Key.X, Pair.Key.Y, Pair.Value);
        }
    }
    else
    {
        for (const FABFPCell& Cell : Snapshot.Cells)
        {
            DrawDiscoveredCell(Cell.X, Cell.Y, Cell.Terrain);
        }
    }

    const int64 LockedId = Pawn->GetLockedTargetId();
    const float EntityInset = FMath::Min(1.5f, TilePx * 0.18f);
    const float EntitySize = FMath::Max(3.0f, TilePx - EntityInset * 2.0f);
    for (const FABFPEntity& Entity : Snapshot.Entities)
    {
        if (Entity.X < MinX - MarginTiles || Entity.X > MaxX + MarginTiles ||
            Entity.Y < MinY - MarginTiles || Entity.Y > MaxY + MarginTiles) continue;
        FLinearColor DotColor = (Entity.Type == EABFPEntityType::Monster)
            ? FLinearColor(0.98f, 0.22f, 0.18f)
            : FLinearColor(0.98f, 0.86f, 0.24f);
        if (Entity.Type == EABFPEntityType::Monster && Entity.Id == LockedId)
        {
            DotColor = FLinearColor(1.0f, 0.94f, 0.26f);
        }
        const float EX = BaseX + (Entity.X - MinX + MarginTiles) * TilePx + (TilePx - EntitySize) * 0.5f;
        const float EY = BaseY + (Entity.Y - MinY + MarginTiles) * TilePx + (TilePx - EntitySize) * 0.5f;
        DrawRect(DotColor, EX, EY, EntitySize, EntitySize);
    }

    /* Prominent player position + facing vector arrow */
    const float PlayerTileX = BaseX + (Snapshot.PlayerX - MinX + MarginTiles) * TilePx;
    const float PlayerTileY = BaseY + (Snapshot.PlayerY - MinY + MarginTiles) * TilePx;
    const float PlayerCenterX = PlayerTileX + TilePx * 0.5f;
    const float PlayerCenterY = PlayerTileY + TilePx * 0.5f;
    const float PlayerMarkerSize = FMath::Max(5.0f, TilePx);
    const float ArrowLen = FMath::Max(10.0f, TilePx * 2.0f);
    const FIntPoint Facing = Pawn->GetFacingGridDelta();
    DrawLine(PlayerCenterX, PlayerCenterY,
        PlayerCenterX + Facing.X * ArrowLen,
        PlayerCenterY + Facing.Y * ArrowLen,
        FLinearColor(0.32f, 0.98f, 0.58f), 2.2f);
    DrawRect(FLinearColor(0.32f, 0.98f, 0.58f),
        PlayerCenterX - PlayerMarkerSize * 0.5f,
        PlayerCenterY - PlayerMarkerSize * 0.5f,
        PlayerMarkerSize, PlayerMarkerSize);

    const float LegendY = OriginY + PanelH - LegendH;
    DrawRect(FLinearColor(0.28f, 0.25f, 0.18f, 0.60f), OriginX + Pad, LegendY - 2.0f, PanelW - Pad * 2.0f, 1.0f);
    DrawText(TEXT("Green: You   Cyan: Stairs Down   White: Stairs Up   Orange: Doors/Shops   Red: Creatures   Gold: Items"),
        FLinearColor(0.78f, 0.80f, 0.84f), OriginX + Pad, LegendY + 4.0f, SmallFont, 0.80f);
}

void AABFPHUD::DrawTargetAndPrompt(const AABFPFirstPersonPawn* Pawn, const FABFPSnapshot& Snapshot)
{
    UFont* SmallFont = GEngine->GetSmallFont();
    UFont* MedFont = GEngine->GetMediumFont();
    const FIntPoint Facing = Pawn->GetFacingGridDelta();

    bool bManualLock = false;
    const FABFPEntity* TargetMonster = Pawn->GetActiveRangedTarget(&bManualLock);

    if (TargetMonster)
    {
        const int32 Dist = FMath::Max(
            FMath::Abs(TargetMonster->X - Snapshot.PlayerX),
            FMath::Abs(TargetMonster->Y - Snapshot.PlayerY));

        const bool bUnique = (TargetMonster->VariantId & (1 << 8)) != 0;
        const int32 MonDepth = (TargetMonster->VariantId >> 16) & 0x7F;
        FString StatusTags;
        if (TargetMonster->VariantId & ABFPMonsterStatusFlags::Asleep)   StatusTags += TEXT(" [SLEEPING]");
        if (TargetMonster->VariantId & ABFPMonsterStatusFlags::Afraid)   StatusTags += TEXT(" [FLEEING]");
        if (TargetMonster->VariantId & ABFPMonsterStatusFlags::Confused) StatusTags += TEXT(" [CONFUSED]");
        if (TargetMonster->VariantId & ABFPMonsterStatusFlags::Stunned)  StatusTags += TEXT(" [STUNNED]");
        if (TargetMonster->VariantId & ABFPMonsterStatusFlags::Held)     StatusTags += TEXT(" [HELD]");

        const float PlateW = 388.0f;
        const float PlateH = 70.0f;
        const float PlateX = (Canvas->ClipX - PlateW) * 0.5f;
        const float PlateY = 40.0f;
        DrawRect(FLinearColor(0.04f, 0.045f, 0.06f, 0.88f), PlateX, PlateY, PlateW, PlateH);
        const FLinearColor Accent = bUnique
            ? FLinearColor(1.0f, 0.78f, 0.20f, 0.96f)
            : (bManualLock
                ? FLinearColor(0.98f, 0.78f, 0.22f, 0.92f)
                : FLinearColor(0.80f, 0.22f, 0.16f, 0.86f));
        DrawRect(Accent, PlateX, PlateY, PlateW, 2.5f);

        const FString NameStr = TargetMonster->Name.IsEmpty() ? TEXT("Unknown Creature") : TargetMonster->Name;
        const FString UniquePrefix = bUnique ? TEXT("* ") : TEXT("");
        const FString DepthTag = MonDepth > 0 ? FString::Printf(TEXT("  DL%d"), MonDepth) : TEXT("");
        const FString Header = FString::Printf(TEXT("%s%s  (%d %s)%s%s"),
            *UniquePrefix, *NameStr, Dist, Dist == 1 ? TEXT("tile") : TEXT("tiles"),
            *DepthTag, bManualLock ? TEXT("  [LOCKED]") : TEXT(""));
        DrawText(Header,
            bUnique ? FLinearColor(1.0f, 0.86f, 0.42f) : FLinearColor(0.96f, 0.88f, 0.70f),
            PlateX + 10.0f, PlateY + 6.0f, MedFont, 0.82f);

        const float Ratio = TargetMonster->MaxHitPoints > 0
            ? FMath::Clamp(static_cast<float>(TargetMonster->HitPoints) / static_cast<float>(TargetMonster->MaxHitPoints), 0.0f, 1.0f)
            : 1.0f;
        const float BarY = PlateY + 29.0f;
        const float BarH = 14.0f;
        DrawRect(FLinearColor(0.14f, 0.10f, 0.10f, 0.92f), PlateX + 10.0f, BarY, PlateW - 20.0f, BarH);
        const FLinearColor BarFill = bUnique
            ? FLinearColor(0.90f, 0.36f, 0.14f)
            : FLinearColor(0.86f, 0.18f, 0.14f);
        DrawRect(BarFill, PlateX + 10.0f, BarY, (PlateW - 20.0f) * Ratio, BarH);

        const FString CondStr = GetMonsterHealthCondition(TargetMonster->HitPoints, TargetMonster->MaxHitPoints);
        const FString HpOverlay = TargetMonster->MaxHitPoints > 0
            ? FString::Printf(TEXT("%d / %d HP  (%s)%s"),
                TargetMonster->HitPoints, TargetMonster->MaxHitPoints, *CondStr, *StatusTags)
            : StatusTags;
        DrawText(HpOverlay, FLinearColor(0.98f, 0.96f, 0.92f), PlateX + 16.0f, BarY, SmallFont, 0.80f);

        const bool bClearLOF = Pawn->HasClearLineOfFireTo(TargetMonster->X, TargetMonster->Y);
        FString ActionHint;
        if (Dist == 1)
        {
            ActionHint += TEXT("[Num8 / Enter] Melee   ");
        }
        if (Snapshot.bHasLauncher)
        {
            ActionHint += bClearLOF ? TEXT("[Z] Fire   ") : TEXT("[Z] Blocked   ");
        }
        if (const FABFPSpellEntry* QuickSp = Pawn->GetQuickCastSpell())
        {
            FString SpLabel = QuickSp->Name;
            if (SpLabel.Len() > 14) SpLabel = SpLabel.Left(13) + TEXT(".");
            ActionHint += FString::Printf(TEXT("[V] %s   "), *SpLabel);
        }
        ActionHint += TEXT("[Tab] Cycle   [L] Lore");
        DrawText(ActionHint, FLinearColor(0.78f, 0.84f, 0.90f), PlateX + 10.0f, PlateY + 49.0f, SmallFont, 0.78f);
    }

    /* Context action hint (active shop, underfoot items/stairs, item ahead, or door/trap/rubble ahead). */
    FString Prompt;
    FLinearColor PromptAccent(0.65f, 0.50f, 0.22f, 0.78f);
    if (Snapshot.Shop.bActive)
    {
        const FString ShopName = Snapshot.Shop.Name.IsEmpty() ? TEXT("Shop") : Snapshot.Shop.Name;
        Prompt = FString::Printf(TEXT("[B / F / Enter] Enter %s"), *ShopName);
    }

    if (Prompt.IsEmpty())
    {
        FString FirstItemName;
        int32 UnderfootCount = 0;
        int32 BestRarityMeta = 0;
        for (const FABFPEntity& Entity : Snapshot.Entities)
        {
            if (Entity.Type == EABFPEntityType::Object &&
                Entity.X == Snapshot.PlayerX && Entity.Y == Snapshot.PlayerY)
            {
                if (UnderfootCount == 0 || (Entity.HitPoints & ABFPObjectMetaFlags::Artifact) != 0)
                {
                    FirstItemName = Entity.Name.IsEmpty() ? TEXT("item") : Entity.Name;
                    BestRarityMeta = Entity.HitPoints;
                }
                ++UnderfootCount;
            }
        }
        if (UnderfootCount > 0)
        {
            if (BestRarityMeta & ABFPObjectMetaFlags::Artifact)
            {
                PromptAccent = FLinearColor(1.0f, 0.84f, 0.22f, 0.96f);
            }
            else if (BestRarityMeta & ABFPObjectMetaFlags::EgoMagic)
            {
                PromptAccent = FLinearColor(0.36f, 0.76f, 1.0f, 0.92f);
            }
            else if (BestRarityMeta & ABFPObjectMetaFlags::Cursed)
            {
                PromptAccent = FLinearColor(0.92f, 0.26f, 0.34f, 0.92f);
            }
            Prompt = UnderfootCount > 1
                ? FString::Printf(TEXT("[Num0 / E / Enter] Pick up %s (+%d more)"), *FirstItemName, UnderfootCount - 1)
                : FString::Printf(TEXT("[Num0 / E / Enter] Pick up %s"), *FirstItemName);
        }
    }

    if (Prompt.IsEmpty())
    {
        const FABFPCell* Underfoot = Snapshot.Cells.FindByPredicate(
            [&Snapshot](const FABFPCell& C) { return C.X == Snapshot.PlayerX && C.Y == Snapshot.PlayerY; });
        if (Underfoot && Underfoot->Terrain == EABFPTerrain::StairsDown)
            Prompt = TEXT("[Num+ / > / Enter] Descend Stairs");
        else if (Underfoot && Underfoot->Terrain == EABFPTerrain::StairsUp)
            Prompt = TEXT("[Num- / < / Enter] Ascend Stairs");
        else if (Underfoot && Underfoot->Terrain == EABFPTerrain::Lava)
        {
            Prompt = TEXT("Standing in Molten Lava!");
            PromptAccent = FLinearColor(1.0f, 0.30f, 0.06f, 0.96f);
        }
    }

    if (Prompt.IsEmpty())
    {
        const int32 AheadX = Snapshot.PlayerX + Facing.X;
        const int32 AheadY = Snapshot.PlayerY + Facing.Y;
        const FABFPCell* Ahead = Snapshot.Cells.FindByPredicate(
            [AheadX, AheadY](const FABFPCell& C) { return C.X == AheadX && C.Y == AheadY; });
        if (Ahead)
        {
            if (Ahead->Terrain == EABFPTerrain::Door) Prompt = TEXT("[Num8 / F] Open Door");
            else if (Ahead->Terrain == EABFPTerrain::DoorOpen) Prompt = TEXT("[F] Close Door");
            else if (Ahead->Terrain == EABFPTerrain::Trap) Prompt = TEXT("[F / Enter] Disarm Trap");
            else if (Ahead->Terrain == EABFPTerrain::Rubble) Prompt = TEXT("[F / Enter] Clear Rubble");
            else if (Ahead->Terrain == EABFPTerrain::Vein)
            {
                Prompt = TEXT("[F / Enter] Dig Mineral Vein");
                PromptAccent = FLinearColor(0.95f, 0.78f, 0.28f, 0.90f);
            }
            else if (Ahead->Terrain == EABFPTerrain::Wall && Snapshot.DungeonDepth > 0)
            {
                Prompt = TEXT("[F] Tunnel / Dig Wall");
                PromptAccent = FLinearColor(0.56f, 0.62f, 0.72f, 0.74f);
            }
            else if (Ahead->Terrain == EABFPTerrain::Lava)
            {
                Prompt = TEXT("Caution: Molten Lava Ahead");
                PromptAccent = FLinearColor(1.0f, 0.34f, 0.08f, 0.92f);
            }
        }
        if (Prompt.IsEmpty())
        {
            FString AheadItem;
            int32 AheadItemCount = 0;
            for (const FABFPEntity& Entity : Snapshot.Entities)
            {
                if (Entity.Type == EABFPEntityType::Object && Entity.X == AheadX && Entity.Y == AheadY)
                {
                    if (AheadItemCount == 0)
                    {
                        AheadItem = Entity.Name.IsEmpty() ? TEXT("item") : Entity.Name;
                    }
                    ++AheadItemCount;
                }
            }
            if (AheadItemCount > 0)
            {
                Prompt = AheadItemCount > 1
                    ? FString::Printf(TEXT("Ahead: %s (+%d more)"), *AheadItem, AheadItemCount - 1)
                    : FString::Printf(TEXT("Ahead: %s"), *AheadItem);
                PromptAccent = FLinearColor(0.52f, 0.56f, 0.66f, 0.72f);
            }
        }
    }

    if (!Prompt.IsEmpty())
    {
        float TextW = 0.0f, TextH = 0.0f;
        GetTextSize(Prompt, TextW, TextH, SmallFont, 1.05f);
        const float BoxW = TextW + 24.0f;
        const float BoxH = TextH + 12.0f;
        const float BoxX = (Canvas->ClipX - BoxW) * 0.5f;
        const float BoxY = Canvas->ClipY * 0.62f;
        DrawRect(FLinearColor(0.04f, 0.045f, 0.06f, 0.84f), BoxX, BoxY, BoxW, BoxH);
        DrawRect(PromptAccent, BoxX, BoxY, BoxW, 2.0f);
        DrawText(Prompt, FLinearColor(0.98f, 0.88f, 0.56f), BoxX + 12.0f, BoxY + 6.0f, SmallFont, 1.05f);
    }
}

void AABFPHUD::DrawQuickActionBar(const AABFPFirstPersonPawn* Pawn, const FABFPSnapshot& Snapshot)
{
    if (Snapshot.Birth.bActive || Snapshot.bPlayerDead) return;
    UFont* SmallFont = GEngine->GetSmallFont();

    int32 HealCount = 0;
    int32 EscapeCount = 0;
    int32 FoodCount = 0;
    int32 AmmoCount = 0;
    for (const FABFPInventoryItem& It : Snapshot.Inventory)
    {
        if (It.bEquipped) continue;
        const FString Low = It.Name.ToLower();
        if ((It.Flags & ABFPItemFlags::Potion) != 0 &&
            (Low.Contains(TEXT("cure")) || Low.Contains(TEXT("heal")) || Low.Contains(TEXT("restore life"))))
        {
            HealCount += FMath::Max(1, It.Quantity);
        }
        if ((It.Flags & ABFPItemFlags::Scroll) != 0 &&
            (Low.Contains(TEXT("phase door")) || Low.Contains(TEXT("teleport"))))
        {
            EscapeCount += FMath::Max(1, It.Quantity);
        }
        if ((It.Flags & ABFPItemFlags::Food) != 0)
        {
            FoodCount += FMath::Max(1, It.Quantity);
        }
        if ((It.Flags & (ABFPItemFlags::Ammo | ABFPItemFlags::Quiver)) != 0)
        {
            AmmoCount += FMath::Max(1, It.Quantity);
        }
    }

    struct FQuickSlot
    {
        FString Key;
        FString Label;
        FLinearColor Accent;
        bool bAvailable = false;
        bool bUrgent = false;
    };
    const float HpPct = (Snapshot.PlayerMaxHitPoints > 0)
        ? static_cast<float>(Snapshot.PlayerHitPoints) / static_cast<float>(Snapshot.PlayerMaxHitPoints)
        : 1.0f;

    TArray<FQuickSlot> Slots;
    Slots.Add({ TEXT("Q"), FString::Printf(TEXT("Heal x%d"), HealCount),
        FLinearColor(0.92f, 0.30f, 0.28f), HealCount > 0, (HpPct < 0.45f && HealCount > 0) });
    Slots.Add({ TEXT("T"), FString::Printf(TEXT("Escape x%d"), EscapeCount),
        FLinearColor(0.38f, 0.80f, 1.0f), EscapeCount > 0, (HpPct < 0.30f && EscapeCount > 0) });
    Slots.Add({ TEXT("X"), FString::Printf(TEXT("Food x%d"), FoodCount),
        FLinearColor(0.94f, 0.74f, 0.30f), FoodCount > 0, (Snapshot.PlayerFoodPct < 30 && FoodCount > 0) });

    if (const FABFPSpellEntry* QuickSp = Pawn->GetQuickCastSpell())
    {
        FString ShortName = QuickSp->Name;
        if (ShortName.Len() > 11) ShortName = ShortName.Left(10) + TEXT(".");
        const bool bCanCast = (QuickSp->Flags & ABFPSpellFlags::CanCast) != 0;
        Slots.Add({ TEXT("V"), FString::Printf(TEXT("%s (%dm)"), *ShortName, QuickSp->Mana),
            FLinearColor(0.56f, 0.68f, 1.0f), bCanCast, false });
    }
    if (Snapshot.bHasLauncher)
    {
        Slots.Add({ TEXT("Z"), FString::Printf(TEXT("Fire x%d"), AmmoCount),
            FLinearColor(0.96f, 0.82f, 0.40f), AmmoCount > 0, false });
    }

    /* Collect any pinned top-row [1]-[9] custom hotbar slots */
    TArray<FQuickSlot> CustomSlots;
    const TArray<FABFPHotbarSlot>& Hotbar = Pawn->GetHotbarSlots();
    for (int32 SlotIdx = 0; SlotIdx < Hotbar.Num(); ++SlotIdx)
    {
        const FABFPHotbarSlot& HS = Hotbar[SlotIdx];
        if (!HS.bBound) continue;
        bool bCanUse = false;
        const int32 Val = Pawn->ResolveHotbarItemQuantity(HS, &bCanUse);
        const FString Label = HS.bIsSpell
            ? FString::Printf(TEXT("%s (%dm)"), *HS.ShortLabel, Val)
            : FString::Printf(TEXT("%s x%d"), *HS.ShortLabel, Val);
        CustomSlots.Add({ FString::Printf(TEXT("%d"), SlotIdx + 1), Label, HS.Accent, bCanUse, false });
    }

    const TArray<FABFPMessage>& History = Pawn->GetMessageHistory();
    const int32 VisibleLines = FMath::Min(History.Num(), 7);
    const float MsgPanelW = FMath::Min(620.0f, Canvas->ClipX * 0.48f);
    const float MsgPanelH = (VisibleLines > 0) ? (VisibleLines * 18.0f + 18.0f) : 0.0f;
    const float MsgRightX = Canvas->ClipX - 20.0f;
    const float BarH = 26.0f;
    const float BarY = (VisibleLines > 0)
        ? (Canvas->ClipY - MsgPanelH - 20.0f - BarH - 6.0f)
        : (Canvas->ClipY - BarH - 20.0f);

    const float Gap = 6.0f;
    const float Now = GetWorld() ? static_cast<float>(GetWorld()->GetTimeSeconds()) : 0.0f;

    auto DrawSlotRow = [&](const TArray<FQuickSlot>& RowSlots, float RowY) -> float
    {
        float RowTotalW = 0.0f;
        TArray<float> Widths;
        Widths.Reserve(RowSlots.Num());
        for (const FQuickSlot& S : RowSlots)
        {
            const FString Text = FString::Printf(TEXT("[%s] %s"), *S.Key, *S.Label);
            float TW = 0.0f, TH = 0.0f;
            GetTextSize(Text, TW, TH, SmallFont, 0.82f);
            const float W = TW + 15.0f;
            Widths.Add(W);
            RowTotalW += W;
        }
        if (RowSlots.Num() > 1) RowTotalW += Gap * (RowSlots.Num() - 1);

        float CurX = FMath::Max(20.0f, MsgRightX - RowTotalW);
        for (int32 i = 0; i < RowSlots.Num(); ++i)
        {
            const FQuickSlot& S = RowSlots[i];
            const float W = Widths[i];
            const float Pulse = S.bUrgent ? (0.55f + 0.45f * FMath::Sin(Now * 6.5f)) : 0.0f;
            const FLinearColor Bg = S.bUrgent
                ? FLinearColor(0.14f + 0.14f * Pulse, 0.06f, 0.06f, 0.90f)
                : FLinearColor(0.04f, 0.045f, 0.062f, S.bAvailable ? 0.84f : 0.56f);
            DrawRect(Bg, CurX, RowY, W, BarH);
            const FLinearColor TopCol = S.bAvailable
                ? FLinearColor(S.Accent.R, S.Accent.G, S.Accent.B, 0.88f)
                : FLinearColor(0.32f, 0.34f, 0.38f, 0.48f);
            DrawRect(TopCol, CurX, RowY, W, 2.0f);

            const FLinearColor TxtCol = S.bAvailable
                ? FLinearColor(0.94f, 0.93f, 0.88f)
                : FLinearColor(0.50f, 0.52f, 0.56f);
            DrawText(FString::Printf(TEXT("[%s] %s"), *S.Key, *S.Label),
                TxtCol, CurX + 7.5f, RowY + 6.0f, SmallFont, 0.82f);
            CurX += W + Gap;
        }
        return RowTotalW;
    };

    const float TotalW = DrawSlotRow(Slots, BarY);
    float TopOfBarsY = BarY;
    if (CustomSlots.Num() > 0)
    {
        TopOfBarsY = BarY - BarH - 5.0f;
        DrawSlotRow(CustomSlots, TopOfBarsY);
    }

    /* Urgent low-HP survival banner directly above quick/hotbar strips */
    if (HpPct < 0.32f && Snapshot.PlayerMaxHitPoints > 0)
    {
        const int32 HpPctInt = FMath::RoundToInt(HpPct * 100.0f);
        FString Advice;
        if (HealCount > 0 && EscapeCount > 0)
            Advice = FString::Printf(TEXT("CRITICAL HP (%d%%)  —  [Q] Heal x%d  |  [T] Escape x%d"), HpPctInt, HealCount, EscapeCount);
        else if (HealCount > 0)
            Advice = FString::Printf(TEXT("CRITICAL HP (%d%%)  —  Press [Q] Heal (x%d)"), HpPctInt, HealCount);
        else if (EscapeCount > 0)
            Advice = FString::Printf(TEXT("CRITICAL HP (%d%%)  —  Press [T] Escape (x%d)"), HpPctInt, EscapeCount);
        else
            Advice = FString::Printf(TEXT("CRITICAL HP (%d%%)  —  Retreat or Rest [Shift+R]"), HpPctInt);

        float AW = 0.0f, AH = 0.0f;
        GetTextSize(Advice, AW, AH, SmallFont, 0.88f);
        const float AlertW = FMath::Max(AW + 20.0f, TotalW);
        const float AlertH = 22.0f;
        const float AlertX = MsgRightX - AlertW;
        const float AlertY = TopOfBarsY - AlertH - 5.0f;
        const float AlertPulse = 0.55f + 0.45f * FMath::Sin(Now * 7.2f);
        DrawRect(FLinearColor(0.24f + 0.16f * AlertPulse, 0.04f, 0.04f, 0.92f), AlertX, AlertY, AlertW, AlertH);
        DrawRect(FLinearColor(1.0f, 0.24f, 0.18f, 0.95f), AlertX, AlertY, AlertW, 2.0f);
        DrawText(Advice, FLinearColor(1.0f, 0.88f, 0.82f), AlertX + 10.0f, AlertY + 4.0f, SmallFont, 0.88f);
    }
}

void AABFPHUD::DrawSpellbookMenu(const AABFPFirstPersonPawn* Pawn, const FABFPSnapshot& Snapshot)
{
    UFont* SmallFont = GEngine->GetSmallFont();
    UFont* MedFont = GEngine->GetMediumFont();

    DrawRect(FLinearColor(0.01f, 0.014f, 0.028f, 0.52f), 0.0f, 0.0f, Canvas->ClipX, Canvas->ClipY);

    const float PanelW = FMath::Min(760.0f, Canvas->ClipX - 72.0f);
    const float PanelH = FMath::Min(476.0f, Canvas->ClipY - 196.0f);
    const float X = (Canvas->ClipX - PanelW) * 0.5f;
    const float Y = FMath::Max(24.0f, (Canvas->ClipY - PanelH) * 0.42f);

    DrawRect(FLinearColor(0.042f, 0.05f, 0.08f, 0.95f), X, Y, PanelW, PanelH);
    DrawRect(FLinearColor(0.36f, 0.62f, 0.96f, 0.92f), X, Y, PanelW, 3.0f);
    DrawRect(FLinearColor(0.24f, 0.36f, 0.58f, 0.72f), X, Y + PanelH - 2.0f, PanelW, 2.0f);

    const FABFPSpellEntry* QuickSp = Pawn->GetQuickCastSpell();
    const FString QuickName = QuickSp ? QuickSp->Name : TEXT("None");

    DrawText(TEXT("SPELLBOOK & ARCANE STUDY"), FLinearColor(0.70f, 0.88f, 1.0f), X + 16.0f, Y + 12.0f, MedFont, 1.0f);
    const FString Subtitle = FString::Printf(
        TEXT("MP: %d / %d   |   Open Study Slots: %d   |   Quick-Cast [V]: %s"),
        Snapshot.PlayerMana, Snapshot.PlayerMaxMana, Snapshot.PlayerNewSpells, *QuickName);
    DrawText(Subtitle, FLinearColor(0.80f, 0.85f, 0.92f), X + 16.0f, Y + 36.0f, SmallFont, 0.90f);
    DrawRect(FLinearColor(0.24f, 0.34f, 0.52f, 0.65f), X + 12.0f, Y + 56.0f, PanelW - 24.0f, 1.0f);

    const float ColNameX = X + 18.0f;
    const float ColLvX = X + PanelW - 360.0f;
    const float ColMpX = X + PanelW - 318.0f;
    const float ColFailX = X + PanelW - 270.0f;
    const float ColInfoX = X + PanelW - 214.0f;
    const float ColTagX = X + PanelW - 86.0f;

    const float HeaderY = Y + 61.0f;
    const FLinearColor HeaderCol(0.62f, 0.72f, 0.86f);
    DrawText(TEXT("Spell"), HeaderCol, ColNameX, HeaderY, SmallFont, 0.84f);
    DrawText(TEXT("Lv"), HeaderCol, ColLvX, HeaderY, SmallFont, 0.84f);
    DrawText(TEXT("MP"), HeaderCol, ColMpX, HeaderY, SmallFont, 0.84f);
    DrawText(TEXT("Fail"), HeaderCol, ColFailX, HeaderY, SmallFont, 0.84f);
    DrawText(TEXT("Effect"), HeaderCol, ColInfoX, HeaderY, SmallFont, 0.84f);
    DrawText(TEXT("Status"), HeaderCol, ColTagX, HeaderY, SmallFont, 0.84f);

    const float ListTop = Y + 80.0f;
    const float RowH = 22.0f;
    const float FooterH = 34.0f;
    const int32 MaxVisible = FMath::Max(4, static_cast<int32>((PanelH - 80.0f - FooterH) / RowH));
    const int32 Total = Snapshot.Spells.Num();
    const int32 Selected = Pawn->GetSelectedMenuIndex();

    if (Total == 0)
    {
        DrawText(TEXT("No spells available in your pack."),
            FLinearColor(0.84f, 0.84f, 0.88f), X + 22.0f, ListTop + 14.0f, SmallFont, 0.96f);
        DrawText(TEXT("Carry a spellbook for your class (Mage, Priest, Ranger, Rogue, Paladin, Druid, Necromancer, Blackguard)."),
            FLinearColor(0.62f, 0.66f, 0.74f), X + 22.0f, ListTop + 36.0f, SmallFont, 0.86f);
    }
    else
    {
        const int32 ScrollStart = FMath::Clamp(Selected - MaxVisible / 2, 0, FMath::Max(0, Total - MaxVisible));
        const int32 EndIdx = FMath::Min(Total, ScrollStart + MaxVisible);
        for (int32 Row = ScrollStart; Row < EndIdx; ++Row)
        {
            const FABFPSpellEntry& Sp = Snapshot.Spells[Row];
            const float RowY = ListTop + (Row - ScrollStart) * RowH;
            const bool bSel = (Row == Selected);
            if (bSel)
            {
                DrawRect(FLinearColor(0.14f, 0.24f, 0.42f, 0.92f), X + 12.0f, RowY - 1.0f, PanelW - 24.0f, RowH);
            }

            const bool bLearned = (Sp.Flags & ABFPSpellFlags::Learned) != 0;
            const bool bCanCast = (Sp.Flags & ABFPSpellFlags::CanCast) != 0;
            const bool bCanStudy = (Sp.Flags & ABFPSpellFlags::CanStudy) != 0;
            const bool bIsQuick = (QuickSp && QuickSp->Index == Sp.Index);

            FLinearColor NameColor = FLinearColor(0.52f, 0.56f, 0.64f);
            FString Tag;
            FLinearColor TagColor(0.54f, 0.56f, 0.62f);

            if (bLearned && bCanCast)
            {
                NameColor = bSel ? FLinearColor(1.0f, 0.97f, 0.82f) : FLinearColor(0.90f, 0.94f, 0.98f);
                Tag = TEXT("[CAST]");
                TagColor = FLinearColor(0.36f, 0.92f, 0.56f);
            }
            else if (bLearned)
            {
                NameColor = bSel ? FLinearColor(0.94f, 0.90f, 0.78f) : FLinearColor(0.70f, 0.76f, 0.86f);
                Tag = (Sp.Mana > Snapshot.PlayerMana) ? TEXT("[NO MP]") : TEXT("[KNOWN]");
                TagColor = (Sp.Mana > Snapshot.PlayerMana)
                    ? FLinearColor(0.45f, 0.62f, 0.92f)
                    : FLinearColor(0.88f, 0.72f, 0.34f);
            }
            else if (bCanStudy)
            {
                NameColor = bSel ? FLinearColor(1.0f, 0.94f, 0.68f) : FLinearColor(0.96f, 0.86f, 0.48f);
                Tag = TEXT("[STUDY]");
                TagColor = FLinearColor(1.0f, 0.84f, 0.26f);
            }
            else
            {
                if (bSel) NameColor = FLinearColor(0.78f, 0.80f, 0.84f);
                Tag = (Sp.Level > Snapshot.PlayerLevel)
                    ? FString::Printf(TEXT("[LV %d]"), Sp.Level)
                    : TEXT("[LOCKED]");
            }

            const TCHAR Letter = static_cast<TCHAR>('a' + (Row % 26));
            const int32 HotbarSlot = FindHotbarSlotForSpell(Pawn, Sp.Index);
            const FString PinPrefix = (HotbarSlot != INDEX_NONE)
                ? FString::Printf(TEXT("[%d] "), HotbarSlot + 1)
                : FString();
            const FString NameText = FString::Printf(TEXT("%s%c) %s%s"),
                bIsQuick ? TEXT("*") : TEXT(" "), Letter, *PinPrefix, *Sp.Name);
            DrawText(NameText, NameColor, ColNameX, RowY + 3.0f, SmallFont, 0.90f);
            DrawText(FString::Printf(TEXT("%2d"), Sp.Level), NameColor, ColLvX, RowY + 3.0f, SmallFont, 0.88f);
            DrawText(FString::Printf(TEXT("%2d"), Sp.Mana),
                Sp.Mana <= Snapshot.PlayerMana ? FLinearColor(0.54f, 0.78f, 1.0f) : FLinearColor(0.88f, 0.38f, 0.34f),
                ColMpX, RowY + 3.0f, SmallFont, 0.88f);
            DrawText(FString::Printf(TEXT("%d%%"), Sp.FailPct), NameColor, ColFailX, RowY + 3.0f, SmallFont, 0.88f);
            if (!Sp.Info.IsEmpty())
            {
                FString ShortInfo = Sp.Info;
                if (ShortInfo.Len() > 17) ShortInfo = ShortInfo.Left(16) + TEXT(".");
                DrawText(ShortInfo, FLinearColor(0.74f, 0.78f, 0.84f), ColInfoX, RowY + 3.0f, SmallFont, 0.84f);
            }
            DrawText(Tag, TagColor, ColTagX, RowY + 3.0f, SmallFont, 0.86f);
        }
    }

    DrawRect(FLinearColor(0.24f, 0.34f, 0.52f, 0.65f), X + 12.0f, Y + PanelH - FooterH, PanelW - 24.0f, 1.0f);
    DrawText(TEXT("[a-z / Up/Dn] Select   [Enter] Cast or Study   [1-9] Pin Hotbar   [Esc / Bksp] Close"),
        FLinearColor(0.82f, 0.88f, 0.98f), X + 16.0f, Y + PanelH - FooterH + 9.0f, SmallFont, 0.84f);
}

void AABFPHUD::DrawCharacterCreationMenu(const AABFPFirstPersonPawn* Pawn, const FABFPSnapshot& Snapshot)
{
    UFont* SmallFont = GEngine->GetSmallFont();
    UFont* MedFont = GEngine->GetMediumFont();

    const FABFPBirthState& B = Snapshot.Birth;
    const int32 FocusCol = Pawn->GetBirthFocusColumn();
    const int32 SelectedStat = Pawn->GetBirthSelectedStat();

    /* Full-screen medieval slate backdrop */
    DrawRect(FLinearColor(0.022f, 0.025f, 0.036f, 0.94f), 0.0f, 0.0f, Canvas->ClipX, Canvas->ClipY);

    const float PanelW = FMath::Min(1060.0f, Canvas->ClipX - 40.0f);
    const float PanelH = FMath::Min(610.0f, Canvas->ClipY - 40.0f);
    const float X = (Canvas->ClipX - PanelW) * 0.5f;
    const float Y = (Canvas->ClipY - PanelH) * 0.5f;

    DrawRect(FLinearColor(0.045f, 0.050f, 0.072f, 0.98f), X, Y, PanelW, PanelH);
    DrawRect(FLinearColor(0.76f, 0.60f, 0.26f, 0.95f), X, Y, PanelW, 3.0f);
    DrawRect(FLinearColor(0.38f, 0.30f, 0.14f, 0.80f), X, Y + PanelH - 2.0f, PanelW, 2.0f);

    const FABFPBirthOption* CurRace = B.Races.IsValidIndex(B.RaceIndex) ? &B.Races[B.RaceIndex] : nullptr;
    const FABFPBirthOption* CurClass = B.Classes.IsValidIndex(B.ClassIndex) ? &B.Classes[B.ClassIndex] : nullptr;
    const FString RaceName = CurRace ? CurRace->Name : TEXT("Human");
    const FString ClassName = CurClass ? CurClass->Name : TEXT("Warrior");
    const FString DraftName = Pawn->GetBirthDraftName().IsEmpty() ? TEXT("Hero") : Pawn->GetBirthDraftName();

    /* Top title & live summary */
    DrawText(TEXT("ANGBAND  -  CHARACTER CREATION"), FLinearColor(0.98f, 0.85f, 0.44f), X + 18.0f, Y + 12.0f, MedFont, 1.05f);
    const FString Summary = FString::Printf(TEXT("%s  |  %s %s  |  HP %d  |  Gold %d gp"),
        *DraftName, *RaceName, *ClassName, B.HitPoints, B.Gold);
    DrawText(Summary, FLinearColor(0.84f, 0.88f, 0.92f), X + 18.0f, Y + 38.0f, SmallFont, 0.94f);
    DrawRect(FLinearColor(0.32f, 0.27f, 0.16f, 0.70f), X + 14.0f, Y + 58.0f, PanelW - 28.0f, 1.0f);

    const float Gap = 14.0f;
    const float InnerW = PanelW - 36.0f;
    const float Col0W = InnerW * 0.27f;
    const float Col1W = InnerW * 0.29f;
    const float Col2W = InnerW - Col0W - Col1W - Gap * 2.0f;
    const float Col0X = X + 18.0f;
    const float Col1X = Col0X + Col0W + Gap;
    const float Col2X = Col1X + Col1W + Gap;

    const float BodyTop = Y + 68.0f;
    const float BottomBarH = 74.0f;
    const float FooterH = 32.0f;
    const float ColH = PanelH - 68.0f - BottomBarH - FooterH - 18.0f;

    auto DrawSectionBox = [&](float BX, float BY, float BW, float BH, const FString& Heading, bool bFocused)
    {
        DrawRect(bFocused ? FLinearColor(0.08f, 0.085f, 0.12f, 0.95f) : FLinearColor(0.035f, 0.04f, 0.058f, 0.92f),
            BX, BY, BW, BH);
        DrawRect(bFocused ? FLinearColor(0.98f, 0.80f, 0.30f, 0.98f) : FLinearColor(0.34f, 0.30f, 0.22f, 0.70f),
            BX, BY, BW, bFocused ? 3.0f : 1.5f);
        DrawText(Heading, bFocused ? FLinearColor(1.0f, 0.88f, 0.44f) : FLinearColor(0.76f, 0.74f, 0.66f),
            BX + 10.0f, BY + 8.0f, SmallFont, 0.92f);
    };

    /* Column 0: Races */
    DrawSectionBox(Col0X, BodyTop, Col0W, ColH, TEXT("[1] RACE"), FocusCol == 0);
    const float RowH = 22.0f;
    const float ListStartY = BodyTop + 32.0f;
    for (int32 i = 0; i < B.Races.Num(); ++i)
    {
        const float RY = ListStartY + i * RowH;
        if (RY + RowH > BodyTop + ColH - 46.0f) break;
        const bool bSel = (i == B.RaceIndex);
        if (bSel)
        {
            DrawRect(FocusCol == 0 ? FLinearColor(0.30f, 0.24f, 0.11f, 0.92f) : FLinearColor(0.16f, 0.16f, 0.20f, 0.88f),
                Col0X + 6.0f, RY - 1.0f, Col0W - 12.0f, RowH);
        }
        const FLinearColor Color = bSel ? FLinearColor(1.0f, 0.95f, 0.74f) : FLinearColor(0.82f, 0.84f, 0.86f);
        DrawText(FString::Printf(TEXT("%s %s"), bSel ? TEXT(">") : TEXT(" "), *B.Races[i].Name),
            Color, Col0X + 10.0f, RY + 3.0f, SmallFont, 0.90f);
    }
    if (CurRace)
    {
        const float InfoY = BodyTop + ColH - 40.0f;
        DrawRect(FLinearColor(0.24f, 0.22f, 0.18f, 0.55f), Col0X + 8.0f, InfoY - 4.0f, Col0W - 16.0f, 1.0f);
        DrawText(FString::Printf(TEXT("HD %s   EXP %d%%"), *FormatSigned(CurRace->HitDie), CurRace->ExpFactor),
            FLinearColor(0.86f, 0.82f, 0.66f), Col0X + 10.0f, InfoY + 1.0f, SmallFont, 0.82f);
        DrawText(FormatStatModSummary(CurRace->StatAdj),
            FLinearColor(0.66f, 0.74f, 0.82f), Col0X + 10.0f, InfoY + 17.0f, SmallFont, 0.74f);
    }

    /* Column 1: Classes */
    DrawSectionBox(Col1X, BodyTop, Col1W, ColH, TEXT("[2] CLASS"), FocusCol == 1);
    for (int32 i = 0; i < B.Classes.Num(); ++i)
    {
        const float RY = ListStartY + i * RowH;
        if (RY + RowH > BodyTop + ColH - 46.0f) break;
        const bool bSel = (i == B.ClassIndex);
        if (bSel)
        {
            DrawRect(FocusCol == 1 ? FLinearColor(0.30f, 0.24f, 0.11f, 0.92f) : FLinearColor(0.16f, 0.16f, 0.20f, 0.88f),
                Col1X + 6.0f, RY - 1.0f, Col1W - 12.0f, RowH);
        }
        const FLinearColor Color = bSel ? FLinearColor(1.0f, 0.95f, 0.74f) : FLinearColor(0.82f, 0.84f, 0.86f);
        DrawText(FString::Printf(TEXT("%s %s"), bSel ? TEXT(">") : TEXT(" "), *B.Classes[i].Name),
            Color, Col1X + 10.0f, RY + 3.0f, SmallFont, 0.90f);
        if (B.Classes[i].bHasMagic)
        {
            DrawText(TEXT("[Magic]"), FLinearColor(0.46f, 0.78f, 1.0f),
                Col1X + Col1W - 64.0f, RY + 3.0f, SmallFont, 0.80f);
        }
    }
    if (CurClass)
    {
        const float InfoY = BodyTop + ColH - 40.0f;
        DrawRect(FLinearColor(0.24f, 0.22f, 0.18f, 0.55f), Col1X + 8.0f, InfoY - 4.0f, Col1W - 16.0f, 1.0f);
        DrawText(FString::Printf(TEXT("HD %s   EXP %d%%   %s"),
                *FormatSigned(CurClass->HitDie), CurClass->ExpFactor,
                CurClass->bHasMagic ? TEXT("Spellcaster") : TEXT("Martial")),
            FLinearColor(0.86f, 0.82f, 0.66f), Col1X + 10.0f, InfoY + 1.0f, SmallFont, 0.82f);
        DrawText(FormatStatModSummary(CurClass->StatAdj),
            FLinearColor(0.66f, 0.74f, 0.82f), Col1X + 10.0f, InfoY + 17.0f, SmallFont, 0.74f);
    }

    /* Column 2: Stats & Point-Buy / Random Roll */
    DrawSectionBox(Col2X, BodyTop, Col2W, ColH, TEXT("[3] ABILITY SCORES"), FocusCol == 2);
    const FString PointsHeader = B.bRolled
        ? TEXT("Mode: Random Roll   ([R] Re-Roll   [X] Switch to Point-Buy)")
        : FString::Printf(TEXT("Points Left: %d   ([Left/Right] -/+   [R] Roll   [X] Reset)"), B.PointsLeft);
    DrawText(PointsHeader, B.bRolled ? FLinearColor(0.62f, 0.86f, 1.0f) : FLinearColor(1.0f, 0.86f, 0.36f),
        Col2X + 12.0f, BodyTop + 32.0f, SmallFont, 0.84f);

    const float StatHeaderY = BodyTop + 58.0f;
    const float SColName = Col2X + 14.0f;
    const float SColBase = Col2X + 80.0f;
    const float SColMod = Col2X + 150.0f;
    const float SColTot = Col2X + 210.0f;
    const float SColSpent = Col2X + 286.0f;
    const float SColNext = Col2X + 344.0f;
    const FLinearColor StatHdrCol(0.64f, 0.70f, 0.78f);

    DrawText(TEXT("Stat"), StatHdrCol, SColName, StatHeaderY, SmallFont, 0.84f);
    DrawText(TEXT("Base"), StatHdrCol, SColBase, StatHeaderY, SmallFont, 0.84f);
    DrawText(TEXT("Mod"), StatHdrCol, SColMod, StatHeaderY, SmallFont, 0.84f);
    DrawText(TEXT("Total"), StatHdrCol, SColTot, StatHeaderY, SmallFont, 0.84f);
    DrawText(TEXT("Spent"), StatHdrCol, SColSpent, StatHeaderY, SmallFont, 0.84f);
    DrawText(TEXT("Next"), StatHdrCol, SColNext, StatHeaderY, SmallFont, 0.84f);

    static const TCHAR* StatNames[5] = { TEXT("STR"), TEXT("INT"), TEXT("WIS"), TEXT("DEX"), TEXT("CON") };
    const float StatRowH = 30.0f;
    const float StatStartY = BodyTop + 80.0f;
    for (int32 s = 0; s < 5; ++s)
    {
        const float RY = StatStartY + s * StatRowH;
        const bool bSel = (FocusCol == 2 && s == SelectedStat);
        if (bSel)
        {
            DrawRect(FLinearColor(0.30f, 0.24f, 0.11f, 0.92f), Col2X + 8.0f, RY - 2.0f, Col2W - 16.0f, StatRowH - 2.0f);
        }

        const int32 Base = B.StatsBase.IsValidIndex(s) ? B.StatsBase[s] : 10;
        const int32 Tot = B.StatsTotal.IsValidIndex(s) ? B.StatsTotal[s] : Base;
        const int32 Spent = B.PointsSpent.IsValidIndex(s) ? B.PointsSpent[s] : 0;
        const int32 Inc = B.PointsInc.IsValidIndex(s) ? B.PointsInc[s] : 0;
        const int32 Mod = (CurRace && CurRace->StatAdj.IsValidIndex(s) ? CurRace->StatAdj[s] : 0) +
            (CurClass && CurClass->StatAdj.IsValidIndex(s) ? CurClass->StatAdj[s] : 0);

        const FLinearColor RowColor = bSel ? FLinearColor(1.0f, 0.96f, 0.78f) : FLinearColor(0.86f, 0.88f, 0.90f);
        DrawText(StatNames[s], RowColor, SColName, RY + 5.0f, SmallFont, 0.94f);
        const FString BaseStr = (bSel && !B.bRolled)
            ? FString::Printf(TEXT("< %2d >"), Base)
            : FString::Printf(TEXT("  %2d"), Base);
        DrawText(BaseStr, RowColor, SColBase - 8.0f, RY + 5.0f, SmallFont, 0.92f);

        const FLinearColor ModColor = Mod > 0
            ? FLinearColor(0.38f, 0.90f, 0.52f)
            : (Mod < 0 ? FLinearColor(0.94f, 0.42f, 0.36f) : FLinearColor(0.62f, 0.66f, 0.72f));
        DrawText(FormatSigned(Mod), ModColor, SColMod, RY + 5.0f, SmallFont, 0.90f);
        DrawText(FormatAngbandStat(Tot), FLinearColor(0.98f, 0.88f, 0.52f), SColTot, RY + 5.0f, MedFont, 0.86f);
        DrawText(FString::Printf(TEXT("%d"), Spent), FLinearColor(0.74f, 0.78f, 0.84f), SColSpent + 8.0f, RY + 5.0f, SmallFont, 0.88f);

        FString NextStr = TEXT("--");
        FLinearColor NextCol(0.54f, 0.56f, 0.62f);
        if (!B.bRolled)
        {
            if (Inc > 0)
            {
                NextStr = FString::Printf(TEXT("+%d pt"), Inc);
                NextCol = (Inc <= B.PointsLeft) ? FLinearColor(0.42f, 0.90f, 0.56f) : FLinearColor(0.88f, 0.36f, 0.32f);
            }
            else if (Base >= 18)
            {
                NextStr = TEXT("MAX");
                NextCol = FLinearColor(0.95f, 0.80f, 0.32f);
            }
        }
        DrawText(NextStr, NextCol, SColNext, RY + 5.0f, SmallFont, 0.86f);
    }

    const float SummaryY = StatStartY + 5 * StatRowH + 16.0f;
    DrawRect(FLinearColor(0.24f, 0.22f, 0.18f, 0.55f), Col2X + 10.0f, SummaryY - 6.0f, Col2W - 20.0f, 1.0f);
    DrawText(FString::Printf(TEXT("Starting Hit Points:  %d       Starting Gold:  %d gp"), B.HitPoints, B.Gold),
        FLinearColor(0.94f, 0.88f, 0.66f), Col2X + 14.0f, SummaryY + 4.0f, SmallFont, 0.92f);
    DrawText(TEXT("Unspent points convert directly into extra starting gold for Town gear & spellbooks."),
        FLinearColor(0.64f, 0.70f, 0.78f), Col2X + 14.0f, SummaryY + 24.0f, SmallFont, 0.78f);

    /* Shop Economy Toggle: Classic Selling vs Modern Angband Donations (5x Dungeon Gold) */
    const float EconY = SummaryY + 48.0f;
    const float EconH = FMath::Max(54.0f, (BodyTop + ColH) - EconY - 8.0f);
    if (EconH >= 44.0f)
    {
        const FLinearColor EconBg = B.bNoSelling
            ? FLinearColor(0.06f, 0.085f, 0.13f, 0.92f)
            : FLinearColor(0.11f, 0.095f, 0.045f, 0.94f);
        const FLinearColor EconAccent = B.bNoSelling
            ? FLinearColor(0.46f, 0.78f, 1.0f, 0.95f)
            : FLinearColor(0.98f, 0.82f, 0.30f, 0.98f);
        DrawRect(EconBg, Col2X + 10.0f, EconY, Col2W - 20.0f, EconH);
        DrawRect(EconAccent, Col2X + 10.0f, EconY, 3.0f, EconH);

        const FString EconMode = B.bNoSelling
            ? TEXT("DONATIONS  (No Selling, 5x Dungeon Gold)")
            : TEXT("SELLING  (Sell Loot to Shops for Gold)");
        DrawText(FString::Printf(TEXT("[G] Shop Economy:  %s"), *EconMode),
            EconAccent, Col2X + 20.0f, EconY + 7.0f, SmallFont, 0.86f);

        const FString EconDesc = B.bNoSelling
            ? TEXT("Shops take unwanted gear for free (IDs runes); monsters & vaults drop 5x more gold.")
            : TEXT("Classic Angband: haul dungeon loot back to Town shops and sell items for gold.");
        DrawText(EconDesc, FLinearColor(0.76f, 0.80f, 0.86f),
            Col2X + 20.0f, EconY + 27.0f, SmallFont, 0.75f);
    }

    /* Bottom interactive row: [4] Name + [5] Begin Adventure */
    const float BottomY = BodyTop + ColH + 12.0f;
    const float NameBoxW = InnerW * 0.54f;
    const float AcceptBoxW = InnerW - NameBoxW - Gap;
    const float AcceptBoxX = Col0X + NameBoxW + Gap;

    DrawSectionBox(Col0X, BottomY, NameBoxW, BottomBarH,
        FocusCol == 3 ? TEXT("[4] CHARACTER NAME  (TYPING - Enter/Tab when done)") : TEXT("[4] CHARACTER NAME"),
        FocusCol == 3);
    const bool bBlink = GetWorld() && FMath::Fmod(GetWorld()->GetTimeSeconds(), 1.0f) < 0.55f;
    const FString NameField = (FocusCol == 3 && bBlink) ? (Pawn->GetBirthDraftName() + TEXT("_")) : Pawn->GetBirthDraftName();
    DrawRect(FLinearColor(0.02f, 0.024f, 0.036f, 0.95f), Col0X + 12.0f, BottomY + 32.0f, NameBoxW - 24.0f, 30.0f);
    DrawText(NameField.IsEmpty() ? TEXT("(type name)") : NameField,
        FocusCol == 3 ? FLinearColor(1.0f, 0.96f, 0.76f) : FLinearColor(0.88f, 0.90f, 0.92f),
        Col0X + 20.0f, BottomY + 39.0f, MedFont, 0.94f);

    const bool bAcceptFocused = (FocusCol == 4);
    DrawRect(bAcceptFocused ? FLinearColor(0.14f, 0.38f, 0.20f, 0.96f) : FLinearColor(0.08f, 0.16f, 0.11f, 0.92f),
        AcceptBoxX, BottomY, AcceptBoxW, BottomBarH);
    DrawRect(bAcceptFocused ? FLinearColor(0.45f, 0.98f, 0.58f, 1.0f) : FLinearColor(0.28f, 0.56f, 0.34f, 0.80f),
        AcceptBoxX, BottomY, AcceptBoxW, bAcceptFocused ? 3.0f : 1.5f);

    const FString BtnTitle = bAcceptFocused ? TEXT(">>  [5] BEGIN ADVENTURE  <<") : TEXT("[5] BEGIN ADVENTURE");
    float BtnW = 0.0f, BtnH = 0.0f;
    GetTextSize(BtnTitle, BtnW, BtnH, MedFont, 0.96f);
    DrawText(BtnTitle, bAcceptFocused ? FLinearColor(0.95f, 1.0f, 0.86f) : FLinearColor(0.76f, 0.90f, 0.78f),
        AcceptBoxX + (AcceptBoxW - BtnW) * 0.5f, BottomY + 16.0f, MedFont, 0.96f);

    const FString BtnSub = TEXT("Press [Enter] (or [F]) to enter Town");
    float SubW = 0.0f, SubH = 0.0f;
    GetTextSize(BtnSub, SubW, SubH, SmallFont, 0.82f);
    DrawText(BtnSub, FLinearColor(0.74f, 0.88f, 0.78f),
        AcceptBoxX + (AcceptBoxW - SubW) * 0.5f, BottomY + 46.0f, SmallFont, 0.82f);

    /* Footer controls */
    DrawRect(FLinearColor(0.32f, 0.27f, 0.16f, 0.70f), X + 14.0f, Y + PanelH - FooterH, PanelW - 28.0f, 1.0f);
    const FString BirthFooter = Snapshot.Saves.Num() > 0
        ? TEXT("[Tab] Next  [Up/Dn] Pick  [L/R] Stat  [R] Roll  [X] Reset  [G] Sell/Donate  [Enter] Begin  [O] Load")
        : TEXT("[Tab] Next  [Up/Dn] Pick  [L/R] Stat  [R] Roll  [X] Reset  [G] Sell/Donate  [Enter] Begin");
    DrawText(BirthFooter,
        FLinearColor(0.88f, 0.80f, 0.56f), X + 18.0f, Y + PanelH - FooterH + 8.0f, SmallFont, 0.84f);
}

void AABFPHUD::DrawSaveLoadMenu(const AABFPFirstPersonPawn* Pawn, const FABFPSnapshot& Snapshot)
{
    UFont* SmallFont = GEngine->GetSmallFont();
    UFont* MedFont = GEngine->GetMediumFont();

    DrawRect(FLinearColor(0.01f, 0.012f, 0.02f, 0.58f), 0.0f, 0.0f, Canvas->ClipX, Canvas->ClipY);

    const float PanelW = FMath::Min(740.0f, Canvas->ClipX - 72.0f);
    const float PanelH = FMath::Min(460.0f, Canvas->ClipY - 200.0f);
    const float X = (Canvas->ClipX - PanelW) * 0.5f;
    const float Y = FMath::Max(24.0f, (Canvas->ClipY - PanelH) * 0.42f);

    DrawRect(FLinearColor(0.045f, 0.05f, 0.07f, 0.95f), X, Y, PanelW, PanelH);
    DrawRect(FLinearColor(0.74f, 0.58f, 0.24f, 0.92f), X, Y, PanelW, 3.0f);
    DrawRect(FLinearColor(0.34f, 0.28f, 0.14f, 0.72f), X, Y + PanelH - 2.0f, PanelW, 2.0f);

    DrawText(TEXT("SAVE & LOAD CHARACTERS"), FLinearColor(0.98f, 0.86f, 0.46f), X + 16.0f, Y + 12.0f, MedFont, 1.0f);

    FString Subtitle;
    if (!Snapshot.Birth.bActive && !Snapshot.bPlayerDead && !Snapshot.PlayerName.IsEmpty())
    {
        const FString DepthStr = Snapshot.DungeonDepth == 0
            ? TEXT("Town")
            : FString::Printf(TEXT("Depth %d (%dft)"), Snapshot.DungeonDepth, Snapshot.DungeonDepth * 50);
        Subtitle = FString::Printf(TEXT("Current: %s (Lv %d %s %s, %s)   |   [Shift+S] Quick Save Now"),
            *Snapshot.PlayerName, Snapshot.PlayerLevel, *Snapshot.PlayerRaceName,
            *Snapshot.PlayerClassName, *DepthStr);
    }
    else
    {
        Subtitle = FString::Printf(TEXT("%d saved %s on disk   |   Select a living hero and press [Enter] to load"),
            Snapshot.Saves.Num(), Snapshot.Saves.Num() == 1 ? TEXT("character") : TEXT("characters"));
    }
    DrawText(Subtitle, FLinearColor(0.78f, 0.82f, 0.86f), X + 16.0f, Y + 36.0f, SmallFont, 0.88f);
    DrawRect(FLinearColor(0.30f, 0.26f, 0.16f, 0.65f), X + 12.0f, Y + 56.0f, PanelW - 24.0f, 1.0f);

    const float ListTop = Y + 64.0f;
    const float RowH = 26.0f;
    const float FooterH = 34.0f;
    const int32 MaxVisible = FMath::Max(4, static_cast<int32>((PanelH - 64.0f - FooterH) / RowH));
    const int32 Total = Snapshot.Saves.Num();
    const int32 Selected = Pawn->GetSelectedMenuIndex();

    if (Total == 0)
    {
        DrawText(TEXT("(No saved characters found yet)"),
            FLinearColor(0.72f, 0.72f, 0.76f), X + 22.0f, ListTop + 14.0f, SmallFont, 0.96f);
        DrawText(TEXT("Press [P / F5] during gameplay to save, or [Shift+N] here for a new hero."),
            FLinearColor(0.58f, 0.62f, 0.68f), X + 22.0f, ListTop + 38.0f, SmallFont, 0.86f);
    }
    else
    {
        const int32 ScrollStart = FMath::Clamp(Selected - MaxVisible / 2, 0, FMath::Max(0, Total - MaxVisible));
        const int32 EndIdx = FMath::Min(Total, ScrollStart + MaxVisible);
        for (int32 Row = ScrollStart; Row < EndIdx; ++Row)
        {
            const FABFPSaveEntry& Entry = Snapshot.Saves[Row];
            const float RowY = ListTop + (Row - ScrollStart) * RowH;
            const bool bSel = (Row == Selected);
            if (bSel)
            {
                DrawRect(FLinearColor(0.26f, 0.22f, 0.11f, 0.92f), X + 12.0f, RowY - 1.0f, PanelW - 24.0f, RowH);
            }

            const FLinearColor NameColor = Entry.bIsDead
                ? (bSel ? FLinearColor(0.86f, 0.56f, 0.52f) : FLinearColor(0.56f, 0.44f, 0.44f))
                : (bSel ? FLinearColor(1.0f, 0.95f, 0.76f) : FLinearColor(0.88f, 0.88f, 0.85f));
            const TCHAR Letter = static_cast<TCHAR>('a' + (Row % 26));
            const FString DescText = Entry.Description.IsEmpty() ? Entry.Name : Entry.Description;
            const FString BaseLine = DescText.StartsWith(Entry.Name, ESearchCase::IgnoreCase)
                ? DescText
                : FString::Printf(TEXT("%s - %s"), *Entry.Name, *DescText);
            const FString LineText = FString::Printf(TEXT("%c) %s"), Letter, *BaseLine);
            DrawText(LineText, NameColor, X + 18.0f, RowY + 5.0f, SmallFont, 0.92f);

            const FString Tag = Entry.bIsCurrent ? TEXT("[ACTIVE]")
                : (Entry.bIsDead ? TEXT("[FALLEN]") : TEXT("[ALIVE]"));
            const FLinearColor TagColor = Entry.bIsCurrent ? FLinearColor(0.32f, 0.92f, 0.48f)
                : (Entry.bIsDead ? FLinearColor(0.88f, 0.30f, 0.26f) : FLinearColor(0.95f, 0.80f, 0.34f));
            DrawText(Tag, TagColor, X + PanelW - 84.0f, RowY + 5.0f, SmallFont, 0.86f);
        }
    }

    DrawRect(FLinearColor(0.30f, 0.26f, 0.16f, 0.65f), X + 12.0f, Y + PanelH - FooterH, PanelW - 24.0f, 1.0f);
    DrawText(TEXT("[a-z] Select   [Enter] Load   [Shift+S] Save   [Del / Sh+D x2] Delete   [Shift+N] New   [Esc] Close"),
        FLinearColor(0.88f, 0.80f, 0.56f), X + 16.0f, Y + PanelH - FooterH + 9.0f, SmallFont, 0.84f);
}

void AABFPHUD::DrawMonsterLoreMenu(const AABFPFirstPersonPawn* Pawn, const FABFPSnapshot& Snapshot)
{
    UFont* SmallFont = GEngine->GetSmallFont();
    UFont* MedFont = GEngine->GetMediumFont();
    const FABFPMonsterLore& Lore = Pawn->GetActiveMonsterLore();

    DrawRect(FLinearColor(0.01f, 0.012f, 0.02f, 0.48f), 0.0f, 0.0f, Canvas->ClipX, Canvas->ClipY);

    const float PanelW = FMath::Min(720.0f, Canvas->ClipX - 72.0f);
    const float PanelH = FMath::Min(440.0f, Canvas->ClipY - 180.0f);
    const float X = (Canvas->ClipX - PanelW) * 0.5f;
    const float Y = FMath::Max(28.0f, (Canvas->ClipY - PanelH) * 0.42f);

    DrawRect(FLinearColor(0.042f, 0.046f, 0.068f, 0.96f), X, Y, PanelW, PanelH);
    const FLinearColor Accent = Lore.bUnique
        ? FLinearColor(0.96f, 0.52f, 0.98f, 0.95f)
        : FLinearColor(0.86f, 0.66f, 0.28f, 0.94f);
    DrawRect(Accent, X, Y, PanelW, 3.0f);
    DrawRect(FLinearColor(0.32f, 0.26f, 0.14f, 0.72f), X, Y + PanelH - 2.0f, PanelW, 2.0f);

    const FString Header = Lore.bUnique
        ? FString::Printf(TEXT("MONSTER LORE  -  * %s * (UNIQUE)"), *Lore.Name)
        : FString::Printf(TEXT("MONSTER LORE  -  %s"), Lore.Name.IsEmpty() ? TEXT("Unknown Foe") : *Lore.Name);
    DrawText(Header, Lore.bUnique ? FLinearColor(0.98f, 0.72f, 1.0f) : FLinearColor(0.98f, 0.86f, 0.46f),
        X + 16.0f, Y + 12.0f, MedFont, 1.0f);

    const FString SpdStr = (Lore.Speed == 0)
        ? TEXT("Norm")
        : FString::Printf(TEXT("%+d"), Lore.Speed);
    const FString AcStr = (Lore.ArmorClass >= 0) ? FString::Printf(TEXT("%d"), Lore.ArmorClass) : TEXT("?");
    const FString HpStr = (Lore.AvgHitPoints >= 0) ? FString::Printf(TEXT("~%d"), Lore.AvgHitPoints) : TEXT("?");
    const FString StatBar = FString::Printf(
        TEXT("Native Depth: DL %d (%dft)   |   Speed: %s   |   AC: %s   |   Avg HP: %s   |   Kills: %d (All: %d)"),
        Lore.Level, Lore.Level * 50, *SpdStr, *AcStr, *HpStr, Lore.Kills, Lore.TotalKills);
    DrawRect(FLinearColor(0.075f, 0.082f, 0.115f, 0.92f), X + 12.0f, Y + 40.0f, PanelW - 24.0f, 24.0f);
    DrawText(StatBar, FLinearColor(0.86f, 0.90f, 0.94f), X + 20.0f, Y + 45.0f, SmallFont, 0.86f);
    DrawRect(FLinearColor(0.30f, 0.26f, 0.16f, 0.65f), X + 12.0f, Y + 70.0f, PanelW - 24.0f, 1.0f);

    /* Word-wrap Angband's spoiler-free monster recall text cleanly inside the panel */
    const float TextMaxW = PanelW - 40.0f;
    const float LineH = 19.0f;
    const float FooterH = 34.0f;
    float CurY = Y + 80.0f;
    const float MaxY = Y + PanelH - FooterH - 8.0f;

    TArray<FString> Paragraphs;
    Lore.Body.ParseIntoArray(Paragraphs, TEXT("\n"), false);
    for (int32 p = 0; p < Paragraphs.Num() && CurY + LineH <= MaxY; ++p)
    {
        const FString Para = Paragraphs[p].TrimStartAndEnd();
        if (Para.IsEmpty())
        {
            CurY += 6.0f;
            continue;
        }
        TArray<FString> Words;
        Para.ParseIntoArrayWS(Words);
        FString Line;
        for (const FString& W : Words)
        {
            const FString Candidate = Line.IsEmpty() ? W : (Line + TEXT(" ") + W);
            float CW = 0.0f, CH = 0.0f;
            GetTextSize(Candidate, CW, CH, SmallFont, 0.92f);
            if (!Line.IsEmpty() && CW > TextMaxW)
            {
                DrawText(Line, (p == 0) ? FLinearColor(0.96f, 0.88f, 0.62f) : FLinearColor(0.88f, 0.90f, 0.92f),
                    X + 20.0f, CurY, SmallFont, 0.92f);
                CurY += LineH;
                if (CurY + LineH > MaxY) break;
                Line = W;
            }
            else
            {
                Line = Candidate;
            }
        }
        if (!Line.IsEmpty() && CurY + LineH <= MaxY)
        {
            DrawText(Line, (p == 0) ? FLinearColor(0.96f, 0.88f, 0.62f) : FLinearColor(0.88f, 0.90f, 0.92f),
                X + 20.0f, CurY, SmallFont, 0.92f);
            CurY += LineH;
        }
    }

    DrawRect(FLinearColor(0.30f, 0.26f, 0.16f, 0.65f), X + 12.0f, Y + PanelH - FooterH, PanelW - 24.0f, 1.0f);
    DrawText(TEXT("[Tab] Next Visible Monster   [L / Esc / Bksp] Close Recall"),
        FLinearColor(0.88f, 0.80f, 0.56f), X + 16.0f, Y + PanelH - FooterH + 9.0f, SmallFont, 0.86f);
}

void AABFPHUD::DrawCharacterSheetMenu(const AABFPFirstPersonPawn* Pawn, const FABFPSnapshot& Snapshot)
{
    UFont* SmallFont = GEngine->GetSmallFont();
    UFont* MedFont = GEngine->GetMediumFont();

    DrawRect(FLinearColor(0.01f, 0.012f, 0.02f, 0.54f), 0.0f, 0.0f, Canvas->ClipX, Canvas->ClipY);

    const float PanelW = FMath::Min(820.0f, Canvas->ClipX - 64.0f);
    const float PanelH = FMath::Min(500.0f, Canvas->ClipY - 170.0f);
    const float X = (Canvas->ClipX - PanelW) * 0.5f;
    const float Y = FMath::Max(24.0f, (Canvas->ClipY - PanelH) * 0.44f);

    DrawRect(FLinearColor(0.042f, 0.048f, 0.070f, 0.96f), X, Y, PanelW, PanelH);
    DrawRect(FLinearColor(0.86f, 0.68f, 0.28f, 0.95f), X, Y, PanelW, 3.0f);
    DrawRect(FLinearColor(0.34f, 0.28f, 0.14f, 0.78f), X, Y + PanelH - 2.0f, PanelW, 2.0f);

    const FString HeroName = Snapshot.PlayerName.IsEmpty() ? TEXT("Adventurer") : Snapshot.PlayerName;
    const FString RoleStr = FString::Printf(TEXT("%s %s"), *Snapshot.PlayerRaceName, *Snapshot.PlayerClassName).TrimStartAndEnd();
    DrawText(FString::Printf(TEXT("CHARACTER SHEET  —  %s"), *HeroName),
        FLinearColor(0.98f, 0.86f, 0.46f), X + 18.0f, Y + 12.0f, MedFont, 1.04f);

    const FString DepthStr = Snapshot.DungeonDepth == 0
        ? TEXT("Town (Surface)")
        : FString::Printf(TEXT("DL %d (%dft) · %s"),
            Snapshot.DungeonDepth, Snapshot.DungeonDepth * 50, *GetBiomeNameForDepth(Snapshot.DungeonDepth));
    DrawText(FString::Printf(TEXT("Lv %d %s   |   %s   |   Turn %lld   |   Gold %d gp"),
            Snapshot.PlayerLevel, *RoleStr, *DepthStr, Snapshot.Turn, Snapshot.PlayerGold),
        FLinearColor(0.80f, 0.84f, 0.90f), X + 18.0f, Y + 38.0f, SmallFont, 0.88f);
    DrawRect(FLinearColor(0.32f, 0.27f, 0.16f, 0.65f), X + 14.0f, Y + 58.0f, PanelW - 28.0f, 1.0f);

    const float LeftX = X + 20.0f;
    const float ColGap = 24.0f;
    const float LeftW = (PanelW - 40.0f - ColGap) * 0.48f;
    const float RightX = LeftX + LeftW + ColGap;
    const float RightW = PanelW - 40.0f - ColGap - LeftW;
    const float BodyY = Y + 68.0f;

    /* Left Column: Core Vitals, Combat & 5 Attributes */
    DrawText(TEXT("VITALS & COMBAT"), FLinearColor(0.96f, 0.82f, 0.42f), LeftX, BodyY, SmallFont, 0.90f);
    DrawRect(FLinearColor(0.45f, 0.36f, 0.18f, 0.65f), LeftX, BodyY + 17.0f, LeftW, 1.0f);

    const float Blows = static_cast<float>(FMath::Max(100, Snapshot.PlayerBlowsX100)) / 100.0f;
    const FString SpeedStr = (Snapshot.PlayerSpeed == 0) ? TEXT("Normal (+0)") : FormatSigned(Snapshot.PlayerSpeed);
    int32 PackCount = 0;
    FString WeaponDesc = TEXT("Unarmed");
    FString LauncherDesc = TEXT("None");
    for (const FABFPInventoryItem& It : Snapshot.Inventory)
    {
        if (!It.bEquipped)
        {
            if ((It.Flags & ABFPItemFlags::Quiver) == 0) ++PackCount;
            continue;
        }
        if ((It.CategoryId >= 6 && It.CategoryId <= 9) || It.SlotName.Contains(TEXT("wield"), ESearchCase::IgnoreCase))
            WeaponDesc = It.Name;
        else if (It.CategoryId == 5 || It.SlotName.Contains(TEXT("shoot"), ESearchCase::IgnoreCase))
            LauncherDesc = It.Name;
    }

    const int32 FuelTurns = Pawn->GetEquippedLightFuelTurns();
    const FString FuelSummary = (FuelTurns == -2) ? FString::Printf(TEXT("%s (Infinite)"), *Pawn->GetEquippedLightLabel())
        : (FuelTurns > 0 ? FString::Printf(TEXT("%s (%d turns)"), *Pawn->GetEquippedLightLabel(), FuelTurns)
            : (FuelTurns == 0 ? TEXT("Empty (0 turns)") : TEXT("None")));

    float LY = BodyY + 24.0f;
    auto DrawKV = [&](float KX, float KY, const TCHAR* Key, const FString& Val, const FLinearColor& ValCol)
    {
        DrawText(Key, FLinearColor(0.68f, 0.72f, 0.78f), KX, KY, SmallFont, 0.86f);
        DrawText(Val, ValCol, KX + 106.0f, KY, SmallFont, 0.88f);
    };

    DrawKV(LeftX, LY, TEXT("Hit Points"), FString::Printf(TEXT("%d / %d"), Snapshot.PlayerHitPoints, Snapshot.PlayerMaxHitPoints),
        FLinearColor(0.42f, 0.92f, 0.56f)); LY += 19.0f;
    DrawKV(LeftX, LY, TEXT("Spell Mana"), Snapshot.PlayerMaxMana > 0
        ? FString::Printf(TEXT("%d / %d"), Snapshot.PlayerMana, Snapshot.PlayerMaxMana) : TEXT("N/A"),
        FLinearColor(0.52f, 0.80f, 1.0f)); LY += 19.0f;
    DrawKV(LeftX, LY, TEXT("Armor Class"), FString::Printf(TEXT("%d AC"), Snapshot.PlayerArmorClass),
        FLinearColor(0.96f, 0.88f, 0.58f)); LY += 19.0f;
    DrawKV(LeftX, LY, TEXT("Speed / Blows"), FString::Printf(TEXT("%s   ·   %.1f / rd"), *SpeedStr, Blows),
        FLinearColor(0.90f, 0.92f, 0.94f)); LY += 19.0f;
    DrawKV(LeftX, LY, TEXT("Experience"), FString::Printf(TEXT("%d / %d"), Snapshot.PlayerExp, FMath::Max(Snapshot.PlayerExp, Snapshot.PlayerNextExp)),
        FLinearColor(0.95f, 0.82f, 0.36f)); LY += 19.0f;
    DrawKV(LeftX, LY, TEXT("Food / Pack"), FString::Printf(TEXT("%d%%   ·   %d / 23 slots"), Snapshot.PlayerFoodPct, PackCount),
        FLinearColor(0.86f, 0.86f, 0.84f)); LY += 19.0f;
    DrawKV(LeftX, LY, TEXT("Light Source"), FuelSummary,
        (FuelTurns > 0 && FuelTurns < 150) ? FLinearColor(1.0f, 0.34f, 0.24f) : FLinearColor(0.96f, 0.82f, 0.46f)); LY += 26.0f;

    DrawText(TEXT("ATTRIBUTES"), FLinearColor(0.96f, 0.82f, 0.42f), LeftX, LY, SmallFont, 0.90f);
    DrawRect(FLinearColor(0.45f, 0.36f, 0.18f, 0.65f), LeftX, LY + 17.0f, LeftW, 1.0f);
    LY += 24.0f;

    static const TCHAR* StatLabels[5] = { TEXT("Strength (STR)"), TEXT("Intel.   (INT)"), TEXT("Wisdom   (WIS)"), TEXT("Dexter.  (DEX)"), TEXT("Constit. (CON)") };
    for (int32 s = 0; s < 5; ++s)
    {
        const int32 Val = Snapshot.PlayerLiveStats.IsValidIndex(s) ? Snapshot.PlayerLiveStats[s] : 10;
        const FLinearColor StatCol = (Val >= 18) ? FLinearColor(0.40f, 0.96f, 0.58f) : FLinearColor(0.96f, 0.90f, 0.68f);
        DrawText(StatLabels[s], FLinearColor(0.76f, 0.80f, 0.86f), LeftX, LY, SmallFont, 0.88f);
        DrawText(FormatAngbandStat(Val), StatCol, LeftX + 132.0f, LY, MedFont, 0.84f);
        LY += 21.0f;
    }

    LY += 8.0f;
    FString ShortWeapon = WeaponDesc;
    if (ShortWeapon.Len() > 36) ShortWeapon = ShortWeapon.Left(35) + TEXT(".");
    FString ShortLauncher = LauncherDesc;
    if (ShortLauncher.Len() > 36) ShortLauncher = ShortLauncher.Left(35) + TEXT(".");
    DrawKV(LeftX, LY, TEXT("Melee"), ShortWeapon, FLinearColor(0.94f, 0.90f, 0.78f)); LY += 18.0f;
    DrawKV(LeftX, LY, TEXT("Launcher"), ShortLauncher, FLinearColor(0.76f, 0.86f, 0.94f));

    /* Right Column: Elemental & Status Resistances Matrix (Live Status + Equipped Gear Inference) */
    DrawText(TEXT("RESISTANCES & IMMUNITIES"), FLinearColor(0.96f, 0.82f, 0.42f), RightX, BodyY, SmallFont, 0.90f);
    DrawRect(FLinearColor(0.45f, 0.36f, 0.18f, 0.65f), RightX, BodyY + 17.0f, RightW, 1.0f);

    FString AllGearNamesLower;
    for (const FABFPInventoryItem& It : Snapshot.Inventory)
    {
        if (It.bEquipped)
        {
            AllGearNamesLower += TEXT(" ");
            AllGearNamesLower += It.Name.ToLower();
        }
    }

    const int32 SF = Snapshot.PlayerStatusFlags;
    const bool bBaseFour = AllGearNamesLower.Contains(TEXT("elvenkind")) ||
        AllGearNamesLower.Contains(TEXT("permanence")) ||
        AllGearNamesLower.Contains(TEXT("resistance")) ||
        AllGearNamesLower.Contains(TEXT("multi-hued dragon")) ||
        AllGearNamesLower.Contains(TEXT("power dragon"));

    struct FResRow
    {
        const TCHAR* Name;
        bool bTemp;
        bool bGear;
    };
    const FResRow ResRows[] = {
        { TEXT("Acid"),        (SF & ABFPPlayerStatusFlags::OppAcid) != 0,   bBaseFour || AllGearNamesLower.Contains(TEXT("resist acid")) || AllGearNamesLower.Contains(TEXT("black dragon")) },
        { TEXT("Lightning"),   (SF & ABFPPlayerStatusFlags::OppElec) != 0,   bBaseFour || AllGearNamesLower.Contains(TEXT("resist lightning")) || AllGearNamesLower.Contains(TEXT("blue dragon")) },
        { TEXT("Fire"),        (SF & ABFPPlayerStatusFlags::OppFire) != 0,   bBaseFour || AllGearNamesLower.Contains(TEXT("resist fire")) || AllGearNamesLower.Contains(TEXT("red dragon")) || AllGearNamesLower.Contains(TEXT("resist heat")) },
        { TEXT("Cold"),        (SF & ABFPPlayerStatusFlags::OppCold) != 0,   bBaseFour || AllGearNamesLower.Contains(TEXT("resist cold")) || AllGearNamesLower.Contains(TEXT("white dragon")) },
        { TEXT("Poison"),      (SF & ABFPPlayerStatusFlags::OppPois) != 0,   AllGearNamesLower.Contains(TEXT("resist poison")) || AllGearNamesLower.Contains(TEXT("green dragon")) || Snapshot.PlayerRaceName.Equals(TEXT("Kobold"), ESearchCase::IgnoreCase) },
        { TEXT("Free Action"), false,                                        AllGearNamesLower.Contains(TEXT("free action")) || AllGearNamesLower.Contains(TEXT("westernesse")) || AllGearNamesLower.Contains(TEXT("gondolin")) },
        { TEXT("See Invis"),   (SF & ABFPPlayerStatusFlags::SeeInvis) != 0,  AllGearNamesLower.Contains(TEXT("see invisible")) || AllGearNamesLower.Contains(TEXT("seeing")) || Snapshot.PlayerRaceName.Equals(TEXT("High-Elf"), ESearchCase::IgnoreCase) },
        { TEXT("Blindness"),   false,                                        AllGearNamesLower.Contains(TEXT("seeing")) || Snapshot.PlayerRaceName.Equals(TEXT("Dwarf"), ESearchCase::IgnoreCase) },
        { TEXT("Confusion"),   false,                                        AllGearNamesLower.Contains(TEXT("chaos")) || AllGearNamesLower.Contains(TEXT("confusion")) },
        { TEXT("Prot. Evil"),  (SF & ABFPPlayerStatusFlags::ProtEvil) != 0,  AllGearNamesLower.Contains(TEXT("protection")) || AllGearNamesLower.Contains(TEXT("holy avenger")) },
        { TEXT("Telepathy"),   (SF & ABFPPlayerStatusFlags::Telepathy) != 0, AllGearNamesLower.Contains(TEXT("telepathy")) || AllGearNamesLower.Contains(TEXT("esp")) },
        { TEXT("Infravision"), (SF & ABFPPlayerStatusFlags::Infra) != 0,     Snapshot.PlayerRaceName.Contains(TEXT("Elf")) || Snapshot.PlayerRaceName.Contains(TEXT("Dwarf")) || Snapshot.PlayerRaceName.Contains(TEXT("Orc")) || Snapshot.PlayerRaceName.Contains(TEXT("Gnome")) || Snapshot.PlayerRaceName.Contains(TEXT("Kobold")) }
    };

    float RY = BodyY + 26.0f;
    const float HalfW = RightW * 0.5f;
    for (int32 i = 0; i < UE_ARRAY_COUNT(ResRows); ++i)
    {
        const int32 Col = i % 2;
        const int32 Row = i / 2;
        const float CellX = RightX + Col * HalfW;
        const float CellY = RY + Row * 24.0f;

        DrawRect(FLinearColor(0.06f, 0.068f, 0.095f, 0.85f), CellX, CellY, HalfW - 8.0f, 20.0f);
        DrawText(ResRows[i].Name, FLinearColor(0.84f, 0.86f, 0.90f), CellX + 8.0f, CellY + 3.0f, SmallFont, 0.84f);

        FString Badge = TEXT("--");
        FLinearColor BadgeCol(0.44f, 0.48f, 0.54f);
        if (ResRows[i].bTemp && ResRows[i].bGear)
        {
            Badge = TEXT("BOTH");
            BadgeCol = FLinearColor(0.32f, 0.98f, 0.68f);
        }
        else if (ResRows[i].bTemp)
        {
            Badge = TEXT("TEMP");
            BadgeCol = FLinearColor(0.36f, 0.88f, 1.0f);
        }
        else if (ResRows[i].bGear)
        {
            Badge = TEXT("GEAR");
            BadgeCol = FLinearColor(1.0f, 0.84f, 0.30f);
        }
        DrawText(Badge, BadgeCol, CellX + HalfW - 54.0f, CellY + 3.0f, SmallFont, 0.82f);
    }

    /* Active Effects Summary */
    const float EffTop = RY + 6 * 24.0f + 16.0f;
    DrawText(TEXT("ACTIVE EFFECTS & BUFFS"), FLinearColor(0.96f, 0.82f, 0.42f), RightX, EffTop, SmallFont, 0.90f);
    DrawRect(FLinearColor(0.45f, 0.36f, 0.18f, 0.65f), RightX, EffTop + 17.0f, RightW, 1.0f);

    TArray<FString> ActiveEffects;
    if (SF & ABFPPlayerStatusFlags::Fast)      ActiveEffects.Add(TEXT("Haste"));
    if (SF & ABFPPlayerStatusFlags::Hero)      ActiveEffects.Add(TEXT("Heroism"));
    if (SF & ABFPPlayerStatusFlags::Blessed)   ActiveEffects.Add(TEXT("Blessed"));
    if (SF & ABFPPlayerStatusFlags::Berserk)   ActiveEffects.Add(TEXT("Berserk"));
    if (SF & ABFPPlayerStatusFlags::Shield)    ActiveEffects.Add(TEXT("Shield"));
    if (SF & ABFPPlayerStatusFlags::Recall)    ActiveEffects.Add(FString::Printf(TEXT("Word of Recall (%d)"), Snapshot.PlayerRecallTurns));
    if (SF & ABFPPlayerStatusFlags::Poisoned)  ActiveEffects.Add(TEXT("POISONED"));
    if (SF & ABFPPlayerStatusFlags::Blind)     ActiveEffects.Add(TEXT("BLIND"));
    if (SF & ABFPPlayerStatusFlags::Confused)  ActiveEffects.Add(TEXT("CONFUSED"));
    if (SF & ABFPPlayerStatusFlags::Cut)       ActiveEffects.Add(TEXT("BLEEDING"));
    if (SF & ABFPPlayerStatusFlags::Stunned)   ActiveEffects.Add(TEXT("STUNNED"));
    if (SF & ABFPPlayerStatusFlags::Afraid)    ActiveEffects.Add(TEXT("AFRAID"));
    if (SF & ABFPPlayerStatusFlags::Slow)      ActiveEffects.Add(TEXT("SLOWED"));

    const FString EffLine = ActiveEffects.Num() > 0
        ? FString::Join(ActiveEffects, TEXT("  ·  "))
        : TEXT("None — clear of temporary buffs and afflictions.");
    DrawText(EffLine, ActiveEffects.Num() > 0 ? FLinearColor(0.76f, 0.92f, 1.0f) : FLinearColor(0.58f, 0.62f, 0.68f),
        RightX, EffTop + 26.0f, SmallFont, 0.84f);

    DrawText(TEXT("Tip: Pin your favorite potions, scrolls, or spells to [1]-[9] from [I] Pack or [S] Spellbook."),
        FLinearColor(0.62f, 0.68f, 0.76f), RightX, EffTop + 56.0f, SmallFont, 0.78f);

    const float FooterH = 34.0f;
    DrawRect(FLinearColor(0.30f, 0.26f, 0.16f, 0.65f), X + 14.0f, Y + PanelH - FooterH, PanelW - 28.0f, 1.0f);
    DrawText(TEXT("[Tab] Backpack   [I] Pack   [C] Equipment   [K / Esc / Bksp] Close"),
        FLinearColor(0.88f, 0.80f, 0.56f), X + 18.0f, Y + PanelH - FooterH + 9.0f, SmallFont, 0.86f);
}

void AABFPHUD::DrawActiveMenu(const AABFPFirstPersonPawn* Pawn, const FABFPSnapshot& Snapshot)
{
    const EABFPMenuMode Mode = Pawn->GetActiveMenu();
    if (Mode == EABFPMenuMode::None) return;
    if (Mode == EABFPMenuMode::SaveLoad)
    {
        DrawSaveLoadMenu(Pawn, Snapshot);
        return;
    }
    if (Mode == EABFPMenuMode::MonsterLore)
    {
        DrawMonsterLoreMenu(Pawn, Snapshot);
        return;
    }
    if (Mode == EABFPMenuMode::CharacterSheet)
    {
        DrawCharacterSheetMenu(Pawn, Snapshot);
        return;
    }
    if (Mode == EABFPMenuMode::Spellbook)
    {
        DrawSpellbookMenu(Pawn, Snapshot);
        return;
    }
    if (Mode == EABFPMenuMode::PauseMenu)
    {
        DrawPauseMenu(Pawn, Snapshot);
        return;
    }
    if (Mode == EABFPMenuMode::CharacterCreation)
    {
        DrawCharacterCreationMenu(Pawn, Snapshot);
        return;
    }

    UFont* SmallFont = GEngine->GetSmallFont();
    UFont* MedFont = GEngine->GetMediumFont();

    /* Subtle dark modal backdrop */
    DrawRect(FLinearColor(0.01f, 0.012f, 0.02f, 0.48f), 0.0f, 0.0f, Canvas->ClipX, Canvas->ClipY);

    const float PanelW = FMath::Min(700.0f, Canvas->ClipX - 80.0f);
    const float PanelH = FMath::Min(460.0f, Canvas->ClipY - 210.0f);
    const float X = (Canvas->ClipX - PanelW) * 0.5f;
    const float Y = FMath::Max(24.0f, (Canvas->ClipY - PanelH) * 0.42f);

    DrawRect(FLinearColor(0.045f, 0.05f, 0.07f, 0.94f), X, Y, PanelW, PanelH);
    DrawRect(FLinearColor(0.68f, 0.54f, 0.25f, 0.90f), X, Y, PanelW, 3.0f);
    DrawRect(FLinearColor(0.32f, 0.26f, 0.14f, 0.70f), X, Y + PanelH - 2.0f, PanelW, 2.0f);

    FString Title;
    FString Subtitle;
    FString Footer;

    if (Mode == EABFPMenuMode::Inventory)
    {
        int32 PackSlots = 0;
        for (const FABFPInventoryItem& It : Snapshot.Inventory)
        {
            if (!It.bEquipped && (It.Flags & ABFPItemFlags::Quiver) == 0) ++PackSlots;
        }
        Title = TEXT("BACKPACK & QUIVER");
        Subtitle = FString::Printf(TEXT("Pack: %d/23 slots   |   Gold: %d gp   |   [1-9] Pin Hotbar   |   [Tab] Equipment"),
            PackSlots, Snapshot.PlayerGold);
        Footer = TEXT("[a-z] Sel  [Enter] Use/Wield  [1-9] Pin Hotbar  [Sh+W] Wield  [Sh+K] Throw  [Sh+L] Fuel  [Del] Drop  [Esc] Close");
    }
    else if (Mode == EABFPMenuMode::Equipment)
    {
        Title = TEXT("WORN EQUIPMENT");
        const float Blows = static_cast<float>(FMath::Max(100, Snapshot.PlayerBlowsX100)) / 100.0f;
        Subtitle = FString::Printf(TEXT("Lv %d   AC %d   HP %d/%d   Blows %.1f/rd   Spd %s   |   [Tab] Character Sheet"),
            Snapshot.PlayerLevel, Snapshot.PlayerArmorClass,
            Snapshot.PlayerHitPoints, Snapshot.PlayerMaxHitPoints,
            Blows, *FormatSigned(Snapshot.PlayerSpeed));
        Footer = TEXT("[a-z / Up/Dn] Select   [Enter] Take Off   [Del / Shift+D] Drop   [Tab] Sheet   [Esc / Bksp] Close");
    }
    else if (Mode == EABFPMenuMode::ShopBuy)
    {
        const FString ShopName = Snapshot.Shop.Name.IsEmpty() ? TEXT("Town Shop") : Snapshot.Shop.Name;
        Title = Snapshot.Shop.bIsHome
            ? FString::Printf(TEXT("%s  —  RETRIEVE ITEMS"), *ShopName)
            : FString::Printf(TEXT("%s  —  BUY GOODS"), *ShopName);
        Subtitle = Snapshot.Shop.Owner.IsEmpty()
            ? FString::Printf(TEXT("Your Gold: %d gp   |   [Tab] Switch to %s"),
                Snapshot.PlayerGold, Snapshot.Shop.bIsHome ? TEXT("Stash") : TEXT("Sell"))
            : FString::Printf(TEXT("Proprietor: %s   |   Your Gold: %d gp   |   [Tab] %s"),
                *Snapshot.Shop.Owner, Snapshot.PlayerGold,
                Snapshot.Shop.bIsHome ? TEXT("Stash") : (Snapshot.Shop.bNoSelling ? TEXT("Donate") : TEXT("Sell")));
        Footer = Snapshot.Shop.bIsHome
            ? TEXT("[a-z / Up/Dn] Select   [Enter] Retrieve 1   [Tab] Stash from Pack   [Esc / Bksp] Leave")
            : (Snapshot.Shop.bNoSelling
                ? TEXT("[a-z / Up/Dn] Select   [Enter] Buy 1   [Tab] Donate from Pack   [Esc / Bksp] Leave")
                : TEXT("[a-z / Up/Dn] Select   [Enter] Buy 1   [Tab] Sell from Pack   [Esc / Bksp] Leave"));
    }
    else if (Mode == EABFPMenuMode::ShopSell)
    {
        const FString ShopName = Snapshot.Shop.Name.IsEmpty() ? TEXT("Town Shop") : Snapshot.Shop.Name;
        Title = Snapshot.Shop.bIsHome
            ? FString::Printf(TEXT("%s  —  STASH FROM PACK"), *ShopName)
            : (Snapshot.Shop.bNoSelling
                ? FString::Printf(TEXT("%s  —  DONATE FROM PACK (NO-SELLING)"), *ShopName)
                : FString::Printf(TEXT("%s  —  SELL FROM PACK"), *ShopName));
        Subtitle = FString::Printf(TEXT("Your Gold: %d gp   |   [Tab] Switch to %s"),
            Snapshot.PlayerGold, Snapshot.Shop.bIsHome ? TEXT("Retrieve") : TEXT("Buy"));
        Footer = Snapshot.Shop.bIsHome
            ? TEXT("[a-z / Up/Dn] Select   [Enter] Stash 1   [Tab] Retrieve from Home   [Esc / Bksp] Leave")
            : (Snapshot.Shop.bNoSelling
                ? TEXT("[a-z / Up/Dn] Select   [Enter] Donate 1   [Tab] Buy Goods   [Esc / Bksp] Leave")
                : TEXT("[a-z / Up/Dn] Select   [Enter] Sell 1   [Tab] Buy Goods   [Esc / Bksp] Leave"));
    }

    DrawText(Title, FLinearColor(0.98f, 0.85f, 0.46f), X + 16.0f, Y + 12.0f, MedFont, 1.0f);
    DrawText(Subtitle, FLinearColor(0.76f, 0.80f, 0.84f), X + 16.0f, Y + 36.0f, SmallFont, 0.90f);

    float HeaderBottom = Y + 56.0f;
    if (Mode == EABFPMenuMode::Equipment && Snapshot.PlayerLiveStats.Num() >= 5)
    {
        const FString StatStrip = FString::Printf(
            TEXT("STR %s   INT %s   WIS %s   DEX %s   CON %s   |   EXP %d / %d"),
            *FormatAngbandStat(Snapshot.PlayerLiveStats[0]),
            *FormatAngbandStat(Snapshot.PlayerLiveStats[1]),
            *FormatAngbandStat(Snapshot.PlayerLiveStats[2]),
            *FormatAngbandStat(Snapshot.PlayerLiveStats[3]),
            *FormatAngbandStat(Snapshot.PlayerLiveStats[4]),
            Snapshot.PlayerExp, FMath::Max(Snapshot.PlayerExp, Snapshot.PlayerNextExp));
        DrawRect(FLinearColor(0.08f, 0.085f, 0.115f, 0.92f), X + 12.0f, Y + 55.0f, PanelW - 24.0f, 22.0f);
        DrawText(StatStrip, FLinearColor(0.96f, 0.88f, 0.62f), X + 20.0f, Y + 59.0f, SmallFont, 0.88f);
        HeaderBottom = Y + 82.0f;
    }

    DrawRect(FLinearColor(0.28f, 0.25f, 0.18f, 0.60f), X + 12.0f, HeaderBottom, PanelW - 24.0f, 1.0f);

    const float ListTop = HeaderBottom + 8.0f;
    const float RowH = 22.0f;
    const float FooterH = 34.0f;
    const int32 MaxVisible = FMath::Max(4, static_cast<int32>((PanelH - (ListTop - Y) - FooterH) / RowH));
    const int32 Selected = Pawn->GetSelectedMenuIndex();

    if (Mode == EABFPMenuMode::ShopBuy)
    {
        const int32 Total = Snapshot.Shop.Items.Num();
        if (Total == 0)
        {
            DrawText(Snapshot.Shop.bIsHome ? TEXT("(Your home is empty)") : TEXT("(No goods currently in stock)"),
                FLinearColor(0.65f, 0.66f, 0.70f), X + 20.0f, ListTop + 12.0f, SmallFont, 0.95f);
        }
        else
        {
            const int32 ScrollStart = FMath::Clamp(Selected - MaxVisible / 2, 0, FMath::Max(0, Total - MaxVisible));
            const int32 EndIdx = FMath::Min(Total, ScrollStart + MaxVisible);
            for (int32 Row = ScrollStart; Row < EndIdx; ++Row)
            {
                const FABFPShopItem& Item = Snapshot.Shop.Items[Row];
                const float RowY = ListTop + (Row - ScrollStart) * RowH;
                const bool bSel = (Row == Selected);
                if (bSel)
                {
                    DrawRect(FLinearColor(0.26f, 0.22f, 0.11f, 0.90f), X + 12.0f, RowY - 1.0f, PanelW - 24.0f, RowH);
                }
                const TCHAR Letter = static_cast<TCHAR>('a' + (Row % 26));
                const bool bAffordable = Snapshot.Shop.bIsHome || (Item.Price <= Snapshot.PlayerGold);
                const FLinearColor NameColor = GetItemDisplayColor(
                    Item.CategoryId, 0, Item.Name, bSel, !bAffordable);
                DrawText(FString::Printf(TEXT("%c) %s"), Letter, *Item.Name),
                    NameColor, X + 18.0f, RowY + 3.0f, SmallFont, 0.92f);

                FLinearColor DeltaCol;
                const FString DeltaTag = ComputeGearDeltaTag(Item.CategoryId, Item.Name, Snapshot, DeltaCol);
                if (!DeltaTag.IsEmpty())
                {
                    DrawText(DeltaTag, DeltaCol, X + PanelW - 186.0f, RowY + 3.0f, SmallFont, 0.84f);
                }

                if (!Snapshot.Shop.bIsHome)
                {
                    const FString PriceStr = FString::Printf(TEXT("%d gp"), Item.Price);
                    const FLinearColor PriceColor = bAffordable
                        ? FLinearColor(0.95f, 0.82f, 0.30f)
                        : FLinearColor(0.88f, 0.28f, 0.24f);
                    DrawText(PriceStr, PriceColor, X + PanelW - 96.0f, RowY + 3.0f, SmallFont, 0.92f);
                }
            }
        }
    }
    else
    {
        const bool bEquip = (Mode == EABFPMenuMode::Equipment);
        const TArray<int32> Indices = Pawn->GetMenuInventoryIndices(bEquip);
        const int32 Total = Indices.Num();
        if (Total == 0)
        {
            DrawText(bEquip ? TEXT("(No items equipped)") : TEXT("(Your pack is empty)"),
                FLinearColor(0.65f, 0.66f, 0.70f), X + 20.0f, ListTop + 12.0f, SmallFont, 0.95f);
        }
        else
        {
            const int32 ScrollStart = FMath::Clamp(Selected - MaxVisible / 2, 0, FMath::Max(0, Total - MaxVisible));
            const int32 EndIdx = FMath::Min(Total, ScrollStart + MaxVisible);
            for (int32 Row = ScrollStart; Row < EndIdx; ++Row)
            {
                const FABFPInventoryItem& Item = Snapshot.Inventory[Indices[Row]];
                const float RowY = ListTop + (Row - ScrollStart) * RowH;
                const bool bSel = (Row == Selected);
                if (bSel)
                {
                    DrawRect(FLinearColor(0.26f, 0.22f, 0.11f, 0.90f), X + 12.0f, RowY - 1.0f, PanelW - 24.0f, RowH);
                }

                const FString Label = Item.Label.IsEmpty() ? TEXT("-") : Item.Label;
                FString RowText;
                if (bEquip && !Item.SlotName.IsEmpty())
                {
                    RowText = FString::Printf(TEXT("%s) [%-10s]  %s"), *Label, *Item.SlotName, *Item.Name);
                }
                else
                {
                    RowText = FString::Printf(TEXT("%s) %s"), *Label, *Item.Name);
                }

                bool bDimmed = false;
                if (Mode == EABFPMenuMode::ShopSell && !Snapshot.Shop.bIsHome &&
                    (Item.Flags & ABFPItemFlags::Sellable) == 0)
                {
                    bDimmed = true;
                }

                const FLinearColor NameColor = GetItemDisplayColor(
                    Item.CategoryId, Item.Flags, Item.Name, bSel, bDimmed);
                DrawText(RowText, NameColor, X + 18.0f, RowY + 3.0f, SmallFont, 0.92f);

                if (Mode == EABFPMenuMode::Equipment)
                {
                    if ((Item.Flags & ABFPItemFlags::Artifact) != 0)
                    {
                        DrawText(TEXT("[ARTIFACT]"), FLinearColor(1.0f, 0.84f, 0.24f),
                            X + PanelW - 104.0f, RowY + 3.0f, SmallFont, 0.84f);
                    }
                    else if ((Item.Flags & ABFPItemFlags::Cursed) != 0)
                    {
                        DrawText(TEXT("[CURSED]"), FLinearColor(0.96f, 0.34f, 0.34f),
                            X + PanelW - 104.0f, RowY + 3.0f, SmallFont, 0.84f);
                    }
                    else if ((Item.Flags & ABFPItemFlags::EgoMagic) != 0)
                    {
                        DrawText(TEXT("[MAGIC]"), FLinearColor(0.46f, 0.82f, 1.0f),
                            X + PanelW - 104.0f, RowY + 3.0f, SmallFont, 0.84f);
                    }
                }
                else if (Mode == EABFPMenuMode::ShopSell && !Snapshot.Shop.bIsHome)
                {
                    if ((Item.Flags & ABFPItemFlags::Sellable) != 0)
                    {
                        if (Snapshot.Shop.bNoSelling)
                        {
                            DrawText(TEXT("Donate"),
                                FLinearColor(0.56f, 0.80f, 0.98f), X + PanelW - 96.0f, RowY + 3.0f, SmallFont, 0.90f);
                        }
                        else
                        {
                            DrawText(FString::Printf(TEXT("+%d gp"), Item.SellPrice),
                                FLinearColor(0.42f, 0.92f, 0.48f), X + PanelW - 96.0f, RowY + 3.0f, SmallFont, 0.92f);
                        }
                    }
                    else
                    {
                        DrawText(TEXT("Unsellable"),
                            FLinearColor(0.50f, 0.46f, 0.46f), X + PanelW - 102.0f, RowY + 3.0f, SmallFont, 0.86f);
                    }
                }
                else if (Mode == EABFPMenuMode::Inventory)
                {
                    const int32 HotbarSlot = FindHotbarSlotForInventoryItem(Pawn, Item);
                    if (HotbarSlot != INDEX_NONE)
                    {
                        DrawText(FString::Printf(TEXT("[%d]"), HotbarSlot + 1),
                            FLinearColor(1.0f, 0.88f, 0.36f), X + PanelW - 216.0f, RowY + 3.0f, SmallFont, 0.84f);
                    }

                    FLinearColor DeltaCol;
                    const FString DeltaTag = ComputeGearDeltaTag(Item.CategoryId, Item.Name, Snapshot, DeltaCol);
                    if (!DeltaTag.IsEmpty())
                    {
                        DrawText(DeltaTag, DeltaCol, X + PanelW - 184.0f, RowY + 3.0f, SmallFont, 0.84f);
                    }

                    FString Tag;
                    FLinearColor TagColor(0.62f, 0.76f, 0.92f);
                    if ((Item.Flags & ABFPItemFlags::Quiver) != 0)
                    {
                        Tag = Snapshot.bHasLauncher ? TEXT("[Quiver/Fire]") : TEXT("[Quiver]");
                        TagColor = FLinearColor(0.96f, 0.80f, 0.36f);
                    }
                    else if ((Item.Flags & ABFPItemFlags::Ammo) != 0)
                    {
                        Tag = Snapshot.bHasLauncher ? TEXT("[Fire]") : TEXT("[Ammo]");
                        TagColor = FLinearColor(0.62f, 0.88f, 0.98f);
                    }
                    else if ((Item.Flags & ABFPItemFlags::Potion) != 0) Tag = TEXT("[Quaff]");
                    else if ((Item.Flags & ABFPItemFlags::Scroll) != 0) Tag = TEXT("[Read]");
                    else if ((Item.Flags & ABFPItemFlags::Food) != 0) Tag = TEXT("[Eat]");
                    else if ((Item.Flags & ABFPItemFlags::Fuel) != 0) Tag = TEXT("[Fuel]");
                    else if ((Item.Flags & ABFPItemFlags::Usable) != 0) Tag = TEXT("[Use]");
                    else if ((Item.Flags & ABFPItemFlags::Wearable) != 0) Tag = TEXT("[Wield]");
                    if (!Tag.IsEmpty())
                    {
                        DrawText(Tag, TagColor, X + PanelW - 104.0f, RowY + 3.0f, SmallFont, 0.84f);
                    }
                }
            }
        }
    }

    DrawRect(FLinearColor(0.28f, 0.25f, 0.18f, 0.60f), X + 12.0f, Y + PanelH - FooterH, PanelW - 24.0f, 1.0f);
    DrawText(Footer, FLinearColor(0.86f, 0.78f, 0.56f), X + 16.0f, Y + PanelH - FooterH + 9.0f, SmallFont, 0.84f);
}

void AABFPHUD::DrawPauseMenu(const AABFPFirstPersonPawn* Pawn, const FABFPSnapshot& Snapshot)
{
    UFont* MedFont = GEngine->GetMediumFont();
    UFont* SmallFont = GEngine->GetSmallFont();

    const float W = Canvas->ClipX;
    const float H = Canvas->ClipY;
    DrawRect(FLinearColor(0.01f, 0.012f, 0.02f, 0.62f), 0.0f, 0.0f, W, H);

    const float PanelW = FMath::Min(480.0f, W - 40.0f);
    const float PanelH = 346.0f;
    const float X = (W - PanelW) * 0.5f;
    const float Y = (H - PanelH) * 0.5f;

    DrawRect(FLinearColor(0.042f, 0.048f, 0.070f, 0.96f), X, Y, PanelW, PanelH);
    DrawRect(FLinearColor(0.84f, 0.66f, 0.28f, 0.96f), X, Y, PanelW, 3.0f);
    DrawRect(FLinearColor(0.36f, 0.28f, 0.14f, 0.85f), X, Y + PanelH - 2.0f, PanelW, 2.0f);

    DrawText(TEXT("ANGBAND: FIRST PERSON"), FLinearColor(0.98f, 0.85f, 0.44f), X + 22.0f, Y + 16.0f, MedFont, 1.08f);

    FString Subtitle;
    if (Snapshot.Birth.bActive)
    {
        Subtitle = TEXT("Character Creation  |  Game Menu");
    }
    else
    {
        const FString HeroLabel = Snapshot.PlayerName.IsEmpty() ? TEXT("Adventurer") : Snapshot.PlayerName;
        const FString DepthText = (Snapshot.DungeonDepth == 0)
            ? TEXT("Town")
            : FString::Printf(TEXT("Dungeon Level %d"), Snapshot.DungeonDepth);
        Subtitle = FString::Printf(TEXT("%s  (Lv %d)  |  %s"),
            *HeroLabel, FMath::Max(1, Snapshot.PlayerLevel), *DepthText);
    }
    DrawText(Subtitle, FLinearColor(0.76f, 0.80f, 0.86f), X + 22.0f, Y + 44.0f, SmallFont, 0.90f);
    DrawRect(FLinearColor(0.32f, 0.27f, 0.16f, 0.72f), X + 16.0f, Y + 66.0f, PanelW - 32.0f, 1.0f);

    const FString DisplayLabel = Pawn->IsFullscreenWindowMode()
        ? TEXT("Display: Borderless Fullscreen  [F11]")
        : TEXT("Display: Windowed (1280x720)    [F11]");

    const FString Options[6] = {
        TEXT("Resume Game"),
        TEXT("Save Game                       [P / F5]"),
        TEXT("Save & Load Characters          [O / F9]"),
        TEXT("New Character                   [Confirm x2]"),
        DisplayLabel,
        TEXT("Save & Quit to Desktop")
    };

    const int32 Selected = Pawn->GetSelectedMenuIndex();
    const float StartY = Y + 82.0f;
    const float RowH = 34.0f;
    for (int32 Idx = 0; Idx < 6; ++Idx)
    {
        const float RowY = StartY + Idx * RowH;
        const bool bSel = (Idx == Selected);
        if (bSel)
        {
            const FLinearColor Highlight = (Idx == 5)
                ? FLinearColor(0.34f, 0.12f, 0.12f, 0.92f)
                : FLinearColor(0.28f, 0.22f, 0.10f, 0.92f);
            DrawRect(Highlight, X + 16.0f, RowY, PanelW - 32.0f, RowH - 4.0f);
            const FLinearColor Bar = (Idx == 5)
                ? FLinearColor(0.95f, 0.34f, 0.28f, 0.96f)
                : FLinearColor(0.98f, 0.82f, 0.34f, 0.96f);
            DrawRect(Bar, X + 16.0f, RowY, 3.0f, RowH - 4.0f);
        }

        const bool bDisabled = (Idx == 1 && (Snapshot.Birth.bActive || Snapshot.bPlayerDead));
        FLinearColor TextColor = bSel
            ? ((Idx == 5) ? FLinearColor(1.0f, 0.78f, 0.72f) : FLinearColor(1.0f, 0.95f, 0.74f))
            : ((Idx == 5) ? FLinearColor(0.90f, 0.62f, 0.58f) : FLinearColor(0.86f, 0.87f, 0.88f));
        if (bDisabled)
        {
            TextColor = FLinearColor(0.48f, 0.50f, 0.54f);
        }

        const FString Prefix = bSel ? TEXT("> ") : TEXT("  ");
        DrawText(Prefix + Options[Idx], TextColor, X + 26.0f, RowY + 7.0f, SmallFont, 0.95f);
    }

    const float FooterH = 32.0f;
    DrawRect(FLinearColor(0.28f, 0.25f, 0.18f, 0.65f), X + 16.0f, Y + PanelH - FooterH, PanelW - 32.0f, 1.0f);
    DrawText(TEXT("[Num8/2 / Up/Dn] Select   [Enter] Confirm   [Esc] Resume"),
        FLinearColor(0.86f, 0.78f, 0.56f), X + 22.0f, Y + PanelH - FooterH + 9.0f, SmallFont, 0.85f);
}

void AABFPHUD::DrawControlsHelp(const AABFPFirstPersonPawn* Pawn)
{
    UFont* SmallFont = GEngine->GetSmallFont();
    UFont* MedFont = GEngine->GetMediumFont();

    if (!Pawn->IsHelpVisible())
    {
        const float PillX = 20.0f;
        const float PillY = 20.0f;
        DrawRect(FLinearColor(0.04f, 0.045f, 0.06f, 0.74f), PillX, PillY, 134.0f, 24.0f);
        DrawRect(FLinearColor(0.76f, 0.60f, 0.26f, 0.75f), PillX, PillY, 134.0f, 2.0f);
        DrawText(TEXT("[H / F1] Keys"), FLinearColor(0.90f, 0.84f, 0.66f), PillX + 12.0f, PillY + 5.0f, SmallFont, 0.88f);
        return;
    }

    /* Centered 2-column pure-keyboard & Numpad reference modal */
    DrawRect(FLinearColor(0.01f, 0.012f, 0.02f, 0.54f), 0.0f, 0.0f, Canvas->ClipX, Canvas->ClipY);

    const float PanelW = FMath::Min(900.0f, Canvas->ClipX - 56.0f);
    const float PanelH = FMath::Min(548.0f, Canvas->ClipY - 96.0f);
    const float X = (Canvas->ClipX - PanelW) * 0.5f;
    const float Y = FMath::Max(20.0f, (Canvas->ClipY - PanelH) * 0.46f);

    DrawRect(FLinearColor(0.040f, 0.046f, 0.068f, 0.96f), X, Y, PanelW, PanelH);
    DrawRect(FLinearColor(0.86f, 0.68f, 0.28f, 0.96f), X, Y, PanelW, 3.0f);
    DrawRect(FLinearColor(0.36f, 0.28f, 0.14f, 0.80f), X, Y + PanelH - 2.0f, PanelW, 2.0f);

    DrawText(TEXT("KEYBOARD & NUMPAD CONTROLS"), FLinearColor(0.98f, 0.86f, 0.46f), X + 20.0f, Y + 12.0f, MedFont, 1.04f);
    DrawText(TEXT("Pure Keyboard  ·  Right Hand on Numpad (or Arrows)  ·  Left Hand on Combat, Magic & 1-9 Hotbar"),
        FLinearColor(0.76f, 0.82f, 0.88f), X + 20.0f, Y + 37.0f, SmallFont, 0.86f);
    DrawRect(FLinearColor(0.32f, 0.27f, 0.16f, 0.65f), X + 16.0f, Y + 57.0f, PanelW - 32.0f, 1.0f);

    struct FKeyRow
    {
        const TCHAR* Keys;
        const TCHAR* Desc;
    };

    const FString RunStatus = Pawn->IsRunModeEnabled() ? TEXT("Toggle Run Mode [ON]  (or hold Shift)") : TEXT("Toggle Run Mode  (or hold Shift+Move)");
    const FKeyRow MoveRows[] = {
        { TEXT("Num 8 / Up"),       TEXT("Step / Melee ahead (auto-opens doors)") },
        { TEXT("Num 2 / Down"),     TEXT("Step backward") },
        { TEXT("Num 4 / 6 (L / R)"),TEXT("Turn 45 deg left / right") },
        { TEXT("Num 7 / 9 ([ / ])"),TEXT("Strafe left / right") },
        { TEXT("Num 1 / 3"),        TEXT("Quick-turn 90 deg left / right") },
        { TEXT("Num 5 / Space"),    TEXT("Wait 1 turn") },
        { TEXT("Num . / . / Shift"),*RunStatus },
        { TEXT("Num * / A"),        TEXT("Auto-Explore level (stops on danger)") },
        { TEXT("Num - / < / PgUp"), TEXT("Ascend stairs") },
        { TEXT("Num + / > / PgDn"), TEXT("Descend stairs") }
    };

    const FKeyRow SystemRows[] = {
        { TEXT("Num / / M"),        TEXT("Toggle full explored level map") },
        { TEXT("Num 0 / E / G"),    TEXT("Pick up item underfoot") },
        { TEXT("F / Enter"),        TEXT("Interact / Open / Disarm / Dig / Stairs") },
        { TEXT("- / ="),            TEXT("Scroll message log older / newer") },
        { TEXT("P / F5"),           TEXT("Quick Save current character") },
        { TEXT("O / F9"),           TEXT("Save & Load character roster") },
        { TEXT("H / F1"),           TEXT("Toggle this Keys Reference") },
        { TEXT("Esc / F11"),        TEXT("Pause Menu (New Hero / Quit) / Fullscreen") }
    };

    const FKeyRow CombatRows[] = {
        { TEXT("Enter / NumEnter"), TEXT("Context Attack / Interact / Pickup / Fire") },
        { TEXT("Tab"),              TEXT("Cycle / Lock visible ranged target") },
        { TEXT("Z"),                TEXT("Fire equipped bow / crossbow / sling") },
        { TEXT("S / V"),            TEXT("Spellbook / Quick-cast active spell") },
        { TEXT("L"),                TEXT("Inspect target Monster Lore") },
        { TEXT("1 - 9 (top row)"),  TEXT("Use pinned Hotbar item or cast spell") },
        { TEXT("Q / T"),            TEXT("Quick Heal potion / Quick Escape scroll") },
        { TEXT("X"),                TEXT("Quick Eat food ration") },
        { TEXT("R / Shift+R"),      TEXT("Rest / Smart Rest to full HP & MP") }
    };

    const FKeyRow MenuRows[] = {
        { TEXT("I / C / K"),        TEXT("Backpack / Equipment / Character Sheet") },
        { TEXT("B"),                TEXT("Enter Town Shop / Home") },
        { TEXT("a-z / Up / Down"),  TEXT("Select item or spell row in menus") },
        { TEXT("Tab (in menus)"),   TEXT("Cycle Pack -> Gear -> Sheet / Buy <-> Sell") },
        { TEXT("1-9 (Pack/Spell)"), TEXT("Pin highlighted item or spell to Hotbar") },
        { TEXT("Shift + W / T / K"),TEXT("Wield / Take Off / Throw selected item") },
        { TEXT("Shift + L / Del"),  TEXT("Refill Light fuel / Drop selected item") },
        { TEXT("Esc / Backspace"),  TEXT("Close menu or stop Run / Explore / Rest") }
    };

    const float ColGap = 24.0f;
    const float ColW = (PanelW - 40.0f - ColGap) * 0.5f;
    const float ColLeftX = X + 20.0f;
    const float ColRightX = ColLeftX + ColW + ColGap;
    const float KeyColW = 136.0f;
    const float RowH = 19.0f;

    auto DrawSection = [&](float SX, float SY, const TCHAR* Title, const FKeyRow* Rows, int32 Count) -> float
    {
        DrawText(Title, FLinearColor(0.98f, 0.84f, 0.40f), SX, SY, SmallFont, 0.90f);
        DrawRect(FLinearColor(0.55f, 0.44f, 0.20f, 0.72f), SX, SY + 16.0f, ColW, 1.5f);
        float CurY = SY + 22.0f;
        for (int32 i = 0; i < Count; ++i)
        {
            if ((i & 1) == 0)
            {
                DrawRect(FLinearColor(0.06f, 0.068f, 0.095f, 0.58f), SX, CurY - 1.0f, ColW, RowH - 1.0f);
            }
            DrawText(Rows[i].Keys, FLinearColor(0.98f, 0.90f, 0.56f), SX + 6.0f, CurY + 2.0f, SmallFont, 0.83f);
            DrawText(Rows[i].Desc, FLinearColor(0.84f, 0.87f, 0.90f), SX + KeyColW, CurY + 2.0f, SmallFont, 0.82f);
            CurY += RowH;
        }
        return CurY + 12.0f;
    };

    float LeftY = Y + 68.0f;
    LeftY = DrawSection(ColLeftX, LeftY, TEXT("NUMPAD & MOVEMENT"), MoveRows, UE_ARRAY_COUNT(MoveRows));
    DrawSection(ColLeftX, LeftY, TEXT("WORLD & SYSTEM"), SystemRows, UE_ARRAY_COUNT(SystemRows));

    float RightY = Y + 68.0f;
    RightY = DrawSection(ColRightX, RightY, TEXT("COMBAT, MAGIC & HOTBAR"), CombatRows, UE_ARRAY_COUNT(CombatRows));
    DrawSection(ColRightX, RightY, TEXT("MENUS & CHARACTER"), MenuRows, UE_ARRAY_COUNT(MenuRows));

    const float FooterH = 32.0f;
    DrawRect(FLinearColor(0.32f, 0.27f, 0.16f, 0.65f), X + 16.0f, Y + PanelH - FooterH, PanelW - 32.0f, 1.0f);
    DrawText(TEXT("Press [H], [F1], or [Esc] to return to the dungeon  ·  NumLock ON recommended for Numpad play"),
        FLinearColor(0.88f, 0.80f, 0.56f), X + 20.0f, Y + PanelH - FooterH + 9.0f, SmallFont, 0.85f);
}
