[CmdletBinding()]
param(
    [Parameter(Mandatory = $false)]
    [string]$EngineRoot = $env:UE_5_ROOT,

    [Parameter(Mandatory = $false)]
    [string]$ProjectPath = "",

    [Parameter(Mandatory = $false)]
    [ValidateSet("Shipping", "Development")]
    [string]$Configuration = "Shipping",

    [Parameter(Mandatory = $false)]
    [string]$OutputDir = "",

    [Parameter(Mandatory = $false)]
    [switch]$SkipHostBuild,

    [Parameter(Mandatory = $false)]
    [switch]$SkipSync,

    [Parameter(Mandatory = $false)]
    [switch]$NoZip,

    [Parameter(Mandatory = $false)]
    [switch]$Clean
)

$ErrorActionPreference = "Stop"

$RepoRoot = [System.IO.Path]::GetFullPath((Join-Path $PSScriptRoot ".."))
$SourceClientDir = Join-Path $RepoRoot "client"

if (-not $ProjectPath) {
    $Client58Proj = Join-Path $RepoRoot "client 5.8\AngbandFirstPerson.uproject"
    $Client58Catalog = Join-Path $RepoRoot "client 5.8\Content\Data\DA_DungeonVisualCatalog.uasset"
    if ((Test-Path $Client58Proj) -and (Test-Path $Client58Catalog)) {
        $ProjectPath = $Client58Proj
    }
    elseif (Test-Path $Client58Proj) {
        $ProjectPath = $Client58Proj
    }
    else {
        $ProjectPath = Join-Path $SourceClientDir "AngbandFirstPerson.uproject"
    }
}
$ProjectPath = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($ProjectPath)

if (-not (Test-Path $ProjectPath)) {
    throw "Unreal project was not found: $ProjectPath"
}
$ProjectDir = Split-Path -Parent $ProjectPath

if (-not $OutputDir) {
    $OutputDir = Join-Path $RepoRoot "dist\AngbandFirstPerson"
}
$OutputDir = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($OutputDir)

function Resolve-UnrealEngineRoot {
    param([string]$RequestedRoot)

    if ($RequestedRoot) {
        return $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($RequestedRoot)
    }

    $EpicGamesRoot = Join-Path $env:ProgramFiles "Epic Games"
    if (Test-Path $EpicGamesRoot) {
        $InstalledEngines = Get-ChildItem -Path $EpicGamesRoot -Directory |
            Where-Object { $_.Name -match '^UE_[56]\.' } |
            Sort-Object {
                [version]($_.Name -replace '^UE_', '')
            } -Descending

        foreach ($InstalledEngine in $InstalledEngines) {
            $CandidateUat = Join-Path $InstalledEngine.FullName "Engine\Build\BatchFiles\RunUAT.bat"
            if (Test-Path $CandidateUat) {
                return [System.IO.Path]::GetFullPath($InstalledEngine.FullName)
            }
        }
    }

    throw "Unreal Engine 5 was not found. Pass -EngineRoot or set UE_5_ROOT to its installation directory."
}

function Sync-ClientSourcesAndConfig {
    param(
        [string]$FromClientDir,
        [string]$ToProjectDir,
        [string]$ToProjectFile
    )

    $NormFrom = [System.IO.Path]::GetFullPath($FromClientDir).TrimEnd("\")
    $NormTo = [System.IO.Path]::GetFullPath($ToProjectDir).TrimEnd("\")

    if ($NormFrom.ToLowerInvariant() -ne $NormTo.ToLowerInvariant()) {
        Write-Host "Syncing client\Source and client\Config -> $NormTo ..." -ForegroundColor Cyan

        $SrcCodeDir = Join-Path $NormFrom "Source"
        $DstCodeDir = Join-Path $NormTo "Source"
        if (Test-Path $DstCodeDir) {
            Remove-Item -Recurse -Force $DstCodeDir
        }
        Copy-Item -Recurse -Force $SrcCodeDir $DstCodeDir

        $SrcCfgDir = Join-Path $NormFrom "Config"
        $DstCfgDir = Join-Path $NormTo "Config"
        New-Item -ItemType Directory -Force -Path $DstCfgDir | Out-Null
        Get-ChildItem -Path $SrcCfgDir -Filter "*.ini" -File | ForEach-Object {
            Copy-Item -Force $_.FullName (Join-Path $DstCfgDir $_.Name)
        }
    }

    # Ensure PythonScriptPlugin is restricted to Editor targets in the target .uproject (preserving EngineAssociation).
    $RawJson = Get-Content -Path $ToProjectFile -Raw -Encoding UTF8
    $ProjObj = $RawJson | ConvertFrom-Json
    $UpdatedUproject = $false
    if ($ProjObj.Plugins) {
        foreach ($Plugin in $ProjObj.Plugins) {
            if ($Plugin.Name -eq "PythonScriptPlugin") {
                $CurrentAllow = $Plugin.TargetAllowList
                if (-not $CurrentAllow -or ($CurrentAllow.Count -ne 1) -or ($CurrentAllow[0] -ne "Editor")) {
                    $Plugin | Add-Member -NotePropertyName "TargetAllowList" -NotePropertyValue @("Editor") -Force
                    $UpdatedUproject = $true
                }
            }
        }
    }
    if ($UpdatedUproject) {
        $NewJson = $ProjObj | ConvertTo-Json -Depth 10
        [System.IO.File]::WriteAllText($ToProjectFile, $NewJson + "`n", (New-Object System.Text.UTF8Encoding($false)))
        Write-Host "Updated $ToProjectFile (PythonScriptPlugin -> Editor-only TargetAllowList)."
    }
}

$ResolvedEngineRoot = Resolve-UnrealEngineRoot -RequestedRoot $EngineRoot
$RunUatBat = Join-Path $ResolvedEngineRoot "Engine\Build\BatchFiles\RunUAT.bat"
if (-not (Test-Path $RunUatBat)) {
    throw "RunUAT.bat was not found under '$ResolvedEngineRoot'."
}

Write-Host "=========================================================" -ForegroundColor Cyan
Write-Host "  Angband: First Person - Standalone Win64 Packager" -ForegroundColor Cyan
Write-Host "=========================================================" -ForegroundColor Cyan
Write-Host "Engine:        $ResolvedEngineRoot"
Write-Host "Project:       $ProjectPath"
Write-Host "Configuration: $Configuration"
Write-Host "OutputDir:     $OutputDir"
Write-Host ""

# Step 1: Sync C++ sources, INI configs, and Editor-only plugin allow-list
if (-not $SkipSync) {
    Sync-ClientSourcesAndConfig -FromClientDir $SourceClientDir -ToProjectDir $ProjectDir -ToProjectFile $ProjectPath
}

$CatalogAsset = Join-Path $ProjectDir "Content\Data\DA_DungeonVisualCatalog.uasset"
if (-not (Test-Path $CatalogAsset)) {
    Write-Warning "DA_DungeonVisualCatalog.uasset was not found at '$CatalogAsset'."
    Write-Warning "If you want the imported 3D creatures/items/textures included, pass -ProjectPath pointing to your UE 5.8 project with imported assets (e.g. '.\client 5.8\AngbandFirstPerson.uproject')."
}
else {
    Write-Host "Verified visual catalog asset: $CatalogAsset" -ForegroundColor Green
}

# Step 2: Build native Win64 headless Angband 4.2.6 host
$HostDistDir = Join-Path $RepoRoot "build-angband-win64\dist"
if (-not $SkipHostBuild) {
    $HostBuildScript = Join-Path $PSScriptRoot "build-angband-host-win64.ps1"
    $HostParams = @{ OutputDir = $HostDistDir }
    if ($Clean) { $HostParams["Clean"] = $true }
    & $HostBuildScript @HostParams
}

$StagedHostExe = Join-Path $HostDistDir "angband-host.exe"
$StagedHostGamedata = Join-Path $HostDistDir "lib\gamedata\monster.txt"
if (-not (Test-Path $StagedHostExe) -or -not (Test-Path $StagedHostGamedata)) {
    throw "Native Angband host build is missing under '$HostDistDir'. Re-run without -SkipHostBuild."
}

# Step 3: Cook, compile, stage, pak, and archive Unreal Win64 standalone build
if (Test-Path $OutputDir) {
    Write-Host "Removing previous archived output: $OutputDir"
    Remove-Item -Recurse -Force $OutputDir
}
New-Item -ItemType Directory -Force -Path $OutputDir | Out-Null

$UatArgs = @(
    "BuildCookRun",
    "-project=$ProjectPath",
    "-noP4",
    "-platform=Win64",
    "-clientconfig=$Configuration",
    "-serverconfig=$Configuration",
    "-map=/Engine/Maps/Entry",
    "-cook",
    "-build",
    "-stage",
    "-pak",
    "-compressed",
    "-prereqs",
    "-archive",
    "-archivedirectory=$OutputDir",
    "-utf8output"
)
if ($Configuration -eq "Shipping") {
    $UatArgs += "-nodebuginfo"
}
if ($Clean) {
    $UatArgs += "-clean"
}

Write-Host ""
Write-Host "=== Running Unreal Automation Tool (BuildCookRun - $Configuration Win64) ===" -ForegroundColor Cyan
& $RunUatBat @UatArgs
if ($LASTEXITCODE -ne 0) {
    throw "RunUAT BuildCookRun failed with exit code $LASTEXITCODE."
}

# Step 4: Locate packaged Windows directory and bundle AngbandHost/
$PackagedDir = Join-Path $OutputDir "Windows"
if (-not (Test-Path $PackagedDir)) {
    $FallbackDir = Join-Path $OutputDir "WindowsNoEditor"
    if (Test-Path $FallbackDir) {
        $PackagedDir = $FallbackDir
    }
    else {
        throw "Expected packaged output folder '$PackagedDir' was not created by RunUAT."
    }
}

$GameExe = Join-Path $PackagedDir "AngbandFirstPerson.exe"
if (-not (Test-Path $GameExe)) {
    throw "Packaged game executable not found: $GameExe"
}

$BundledHostDir = Join-Path $PackagedDir "AngbandHost"
if (Test-Path $BundledHostDir) {
    Remove-Item -Recurse -Force $BundledHostDir
}
Copy-Item -Recurse -Force $HostDistDir $BundledHostDir

$BundledExeCheck = Join-Path $BundledHostDir "angband-host.exe"
$BundledDataCheck = Join-Path $BundledHostDir "lib\gamedata\monster.txt"
if (-not (Test-Path $BundledExeCheck) -or -not (Test-Path $BundledDataCheck)) {
    throw "Failed to bundle AngbandHost into '$BundledHostDir'."
}

$ReadmePath = Join-Path $PackagedDir "README-PLAY.txt"
$ReadmeContent = @"
Angband: First Person (Standalone Win64 - $Configuration)
=========================================================

HOW TO PLAY:
  Double-click AngbandFirstPerson.exe.
  The bundled Angband 4.2.6 engine (AngbandHost\angband-host.exe) starts
  automatically in the background and shuts down cleanly when you quit.
  No Unreal Editor, WSL, or Python installation is required.

DISPLAY & CONTROLS:
  - Launches in Borderless Fullscreen by default.
  - Press [F11] or [Alt+Enter] at any time to toggle Fullscreen / Windowed.
  - Pass -windowed on the command line to start in a window.
  - Press [Esc] for the Pause / Save & Quit menu.
  - Press [H] in-game to toggle the controls reference card.

SAVE FILES:
  Your characters and monster memory are saved automatically in:
    %LOCALAPPDATA%\AngbandFirstPerson\save\
"@
[System.IO.File]::WriteAllText($ReadmePath, $ReadmeContent, (New-Object System.Text.UTF8Encoding($false)))

Write-Host ""
Write-Host "Bundled native Angband host into: $BundledHostDir" -ForegroundColor Green

# Step 5: Produce ready-to-share .zip archive (unless -NoZip)
$ZipPath = $null
if (-not $NoZip) {
    $DistParent = Split-Path -Parent $OutputDir
    $ZipName = "AngbandFirstPerson-Win64-$Configuration.zip"
    $ZipPath = Join-Path $DistParent $ZipName
    if (Test-Path $ZipPath) {
        Remove-Item -Force $ZipPath
    }

    Write-Host "Creating portable zip archive: $ZipPath ..." -ForegroundColor Cyan
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    [System.IO.Compression.ZipFile]::CreateFromDirectory(
        $PackagedDir,
        $ZipPath,
        [System.IO.Compression.CompressionLevel]::Optimal,
        $false
    )
    $ZipSizeMB = [math]::Round((Get-Item $ZipPath).Length / 1MB, 1)
    Write-Host "Created zip archive: $ZipPath ($ZipSizeMB MB)" -ForegroundColor Green
}

$FolderBytes = (Get-ChildItem -Path $PackagedDir -Recurse -File | Measure-Object -Property Length -Sum).Sum
$FolderMB = [math]::Round($FolderBytes / 1MB, 1)

Write-Host ""
Write-Host "=========================================================" -ForegroundColor Green
Write-Host "  STANDALONE BUILD COMPLETE!" -ForegroundColor Green
Write-Host "=========================================================" -ForegroundColor Green
Write-Host "Playable folder: $PackagedDir ($FolderMB MB)"
Write-Host "Launch game:     $GameExe"
if ($ZipPath) {
    Write-Host "Shareable zip:   $ZipPath"
}
