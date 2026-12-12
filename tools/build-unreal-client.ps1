[CmdletBinding()]
param(
    [Parameter(Mandatory = $false)]
    [string]$EngineRoot = $env:UE_5_ROOT,

    [Parameter(Mandatory = $false)]
    [string]$ProjectPath = ""
)

$ErrorActionPreference = "Stop"

$RepoRoot = [System.IO.Path]::GetFullPath((Join-Path $PSScriptRoot ".."))
$SourceClientDir = Join-Path $RepoRoot "client"
if (-not $ProjectPath) {
    $Client58Proj = Join-Path $RepoRoot "client 5.8\AngbandFirstPerson.uproject"
    if (Test-Path $Client58Proj) {
        $ProjectPath = $Client58Proj
    }
    else {
        $ProjectPath = Join-Path $SourceClientDir "AngbandFirstPerson.uproject"
    }
}
$ProjectPath = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($ProjectPath)

# Keep upgraded project copies (e.g. "client 5.8") synced with tracked client\Source & client\Config.
$ProjectDir = Split-Path -Parent $ProjectPath
$NormFrom = [System.IO.Path]::GetFullPath($SourceClientDir).TrimEnd("\")
$NormTo = [System.IO.Path]::GetFullPath($ProjectDir).TrimEnd("\")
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

if (-not $EngineRoot) {
    $EpicGamesRoot = Join-Path $env:ProgramFiles "Epic Games"
    $InstalledEngines = @()

    if (Test-Path $EpicGamesRoot) {
        $InstalledEngines = Get-ChildItem -Path $EpicGamesRoot -Directory |
            Where-Object { $_.Name -match '^UE_[56]\.' } |
            Sort-Object {
                [version]($_.Name -replace '^UE_', '')
            } -Descending
    }

    foreach ($InstalledEngine in $InstalledEngines) {
        $CandidateBuildBat = Join-Path `
            $InstalledEngine.FullName `
            "Engine\Build\BatchFiles\Build.bat"

        if (Test-Path $CandidateBuildBat) {
            $EngineRoot = $InstalledEngine.FullName
            break
        }
    }
}

if (-not $EngineRoot) {
    throw "Unreal Engine 5 was not found. Pass -EngineRoot or set UE_5_ROOT to its installation directory."
}

$EngineRoot = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($EngineRoot)

$BatchFilesPath = Join-Path $EngineRoot "Engine\Build\BatchFiles"
$BuildBat = Join-Path $BatchFilesPath "Build.bat"

if (-not (Test-Path $BuildBat)) {
    throw "Build.bat was not found under EngineRoot '$EngineRoot'."
}

if (-not (Test-Path $ProjectPath)) {
    throw "Unreal project was not found: $ProjectPath"
}

Write-Host "Building AngbandFirstPersonEditor for Win64 Development"
Write-Host "Engine:  $EngineRoot"
Write-Host "Project: $ProjectPath"
Write-Host "Working directory: $BatchFilesPath"

Push-Location $BatchFilesPath

try {
    & $BuildBat `
        "AngbandFirstPersonEditor" `
        "Win64" `
        "Development" `
        "-Project=$ProjectPath" `
        "-WaitMutex" `
        "-FromMsBuild"

    if ($LASTEXITCODE -ne 0) {
        throw "UnrealBuildTool failed with exit code $LASTEXITCODE."
    }
}
finally {
    Pop-Location
}

Write-Host "Unreal editor target compiled successfully."