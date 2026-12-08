using UnrealBuildTool;
using System.Collections.Generic;

public class AngbandFirstPersonTarget : TargetRules
{
    public AngbandFirstPersonTarget(TargetInfo Target) : base(Target)
    {
        Type = TargetType.Game;
        DefaultBuildSettings = BuildSettingsVersion.V7;
        IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
        ExtraModuleNames.Add("AngbandFirstPerson");
    }
}
