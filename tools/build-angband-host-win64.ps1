[CmdletBinding()]
param(
    [Parameter(Mandatory = $false)]
    [string]$BuildDir = "",

    [Parameter(Mandatory = $false)]
    [string]$OutputDir = "",

    [Parameter(Mandatory = $false)]
    [switch]$Clean
)

$ErrorActionPreference = "Stop"

$RepoRoot = [System.IO.Path]::GetFullPath((Join-Path $PSScriptRoot ".."))
if (-not $BuildDir) {
    $BuildDir = Join-Path $RepoRoot "build-angband-win64"
}
$BuildDir = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($BuildDir)

if (-not $OutputDir) {
    $OutputDir = Join-Path $BuildDir "dist"
}
$OutputDir = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($OutputDir)

$UpstreamUrl = "https://github.com/angband/angband.git"
$UpstreamCommit = "f3082213b73f3e463e3d0d60bff4b00462beae6e"
$UpstreamDir = Join-Path $RepoRoot "engine\upstream\angband"
$PatchFile = Join-Path $RepoRoot "engine\upstream\patches\angband-4.2.6-abfp.patch"

function Resolve-CmakeExe {
    $Cmd = Get-Command cmake.exe -ErrorAction SilentlyContinue
    if ($Cmd) {
        return $Cmd.Source
    }

    $StdPath = Join-Path $env:ProgramFiles "CMake\bin\cmake.exe"
    if (Test-Path $StdPath) {
        return $StdPath
    }

    $VsWhere = Join-Path ${env:ProgramFiles(x86)} "Microsoft Visual Studio\Installer\vswhere.exe"
    if (Test-Path $VsWhere) {
        $VsPaths = & $VsWhere -all -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath 2>$null
        foreach ($VsPath in $VsPaths) {
            if (-not $VsPath) { continue }
            $Candidate = Join-Path $VsPath "Common7\IDE\CommonExtensions\Microsoft\CMake\CMake\bin\cmake.exe"
            if (Test-Path $Candidate) {
                return $Candidate
            }
        }
    }

    $VsGlobs = @(
        "C:\Program Files\Microsoft Visual Studio\*\*\Common7\IDE\CommonExtensions\Microsoft\CMake\CMake\bin\cmake.exe",
        "C:\Program Files (x86)\Microsoft Visual Studio\*\*\Common7\IDE\CommonExtensions\Microsoft\CMake\CMake\bin\cmake.exe"
    )
    foreach ($Pattern in $VsGlobs) {
        $Match = Get-ChildItem -Path $Pattern -ErrorAction SilentlyContinue | Select-Object -First 1
        if ($Match) {
            return $Match.FullName
        }
    }

    throw "cmake.exe was not found. Install CMake (https://cmake.org) or enable 'C++ CMake tools for Windows' in the Visual Studio Installer."
}

$GitCmd = Get-Command git.exe -ErrorAction SilentlyContinue
if (-not $GitCmd) {
    throw "git.exe was not found on PATH."
}
$CmakeExe = Resolve-CmakeExe

Write-Host "=== Building Native Win64 Headless Angband 4.2.6 Host ===" -ForegroundColor Cyan
Write-Host "CMake:   $CmakeExe"
Write-Host "Build:   $BuildDir"
Write-Host "Output:  $OutputDir"

# 1. Bootstrap pinned Angband 4.2.6 source
if (Test-Path (Join-Path $UpstreamDir ".git")) {
    $CurrentHead = (& git -C $UpstreamDir rev-parse HEAD 2>$null)
    if ($CurrentHead) { $CurrentHead = $CurrentHead.Trim() }
    if ($CurrentHead -ne $UpstreamCommit) {
        Write-Host "Fetching pinned Angband 4.2.6 commit..."
        & git -C $UpstreamDir fetch --tags
        if ($LASTEXITCODE -ne 0) { throw "git fetch failed for upstream Angband." }
    }
}
else {
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $UpstreamDir) | Out-Null
    Write-Host "Cloning pinned Angband 4.2.6 source..."
    & git clone --filter=blob:none $UpstreamUrl $UpstreamDir
    if ($LASTEXITCODE -ne 0) { throw "git clone failed for upstream Angband." }
}

$CurrentHead = (& git -C $UpstreamDir rev-parse HEAD).Trim()
if ($CurrentHead -ne $UpstreamCommit) {
    & git -C $UpstreamDir checkout --force --detach $UpstreamCommit
    if ($LASTEXITCODE -ne 0) { throw "Failed to checkout pinned Angband commit $UpstreamCommit." }
}

# 2. Apply ABFP patch cleanly (normalize to LF so Windows core.autocrlf never breaks git apply)
if (-not (Test-Path $PatchFile)) {
    throw "Patch file not found: $PatchFile"
}
$TmpPatch = Join-Path ([System.IO.Path]::GetTempPath()) ("abfp-patch-" + [System.Guid]::NewGuid().ToString("N") + ".patch")
try {
    $PatchBytes = [System.IO.File]::ReadAllBytes($PatchFile)
    $PatchText = [System.Text.Encoding]::UTF8.GetString($PatchBytes).Replace("`r`n", "`n")
    [System.IO.File]::WriteAllText($TmpPatch, $PatchText, (New-Object System.Text.UTF8Encoding($false)))

    & git -C $UpstreamDir apply --reverse --check $TmpPatch 2>$null
    $AlreadyApplied = ($LASTEXITCODE -eq 0)

    if ($AlreadyApplied) {
        Write-Host "ABFP Angband patch is already up to date."
    }
    else {
        # Reset any older patch state before applying the current patch.
        & git -C $UpstreamDir checkout -- .
        if ($LASTEXITCODE -ne 0) { throw "Failed to reset upstream Angband working tree." }

        & git -C $UpstreamDir apply --check $TmpPatch
        if ($LASTEXITCODE -ne 0) {
            throw "ABFP patch does not apply cleanly to Angband $UpstreamCommit."
        }
        & git -C $UpstreamDir apply $TmpPatch
        if ($LASTEXITCODE -ne 0) {
            throw "Failed to apply ABFP patch."
        }
        Write-Host "Applied ABFP headless host patch cleanly."
    }
}
finally {
    if (Test-Path $TmpPatch) { Remove-Item -Force $TmpPatch -ErrorAction SilentlyContinue }
}

# 3. Configure and compile native Win64 Release headless angband-host.exe (static CRT /MT)
if ($Clean -and (Test-Path $BuildDir)) {
    Write-Host "Cleaning previous Win64 host build directory..."
    Remove-Item -Recurse -Force $BuildDir
}

$CmakeArgs = @(
    "-S", $UpstreamDir,
    "-B", $BuildDir,
    "-DCMAKE_MSVC_RUNTIME_LIBRARY=MultiThreaded",
    "-DSUPPORT_TEST_FRONTEND=ON",
    "-DSUPPORT_WINDOWS_FRONTEND=OFF",
    "-DSUPPORT_GCU_FRONTEND=OFF",
    "-DSUPPORT_X11_FRONTEND=OFF",
    "-DSUPPORT_SDL_FRONTEND=OFF",
    "-DSUPPORT_SDL2_FRONTEND=OFF",
    "-DSUPPORT_SDL_SOUND=OFF",
    "-DSUPPORT_SDL2_SOUND=OFF",
    "-DSUPPORT_SPOIL_FRONTEND=OFF",
    "-DSUPPORT_STATS_FRONTEND=OFF",
    "-DSUPPORT_BORG=OFF",
    "-DBUILD_TESTS=OFF",
    "-DBUILD_DOC=OFF"
)
if ((-not $env:CMAKE_GENERATOR) -or ($env:CMAKE_GENERATOR -like "Visual Studio*")) {
    $CmakeArgs += @("-A", "x64")
}

Write-Host "Configuring CMake..."
& $CmakeExe @CmakeArgs
if ($LASTEXITCODE -ne 0) {
    throw "CMake configuration failed with exit code $LASTEXITCODE."
}

Write-Host "Compiling Release Win64 angband-host.exe..."
& $CmakeExe --build $BuildDir --config Release --target OurExecutable --parallel
if ($LASTEXITCODE -ne 0) {
    throw "CMake build failed with exit code $LASTEXITCODE."
}

$CandidateExes = @(
    (Join-Path $BuildDir "game\Release\angband.exe"),
    (Join-Path $BuildDir "game\angband.exe"),
    (Join-Path $BuildDir "Release\angband.exe"),
    (Join-Path $BuildDir "angband.exe")
)
$BuiltExe = $null
foreach ($Candidate in $CandidateExes) {
    if (Test-Path $Candidate) {
        $BuiltExe = $Candidate
        break
    }
}
if (-not $BuiltExe) {
    throw "Built angband.exe was not found under $BuildDir."
}

# 4. Stage self-contained AngbandHost directory (angband-host.exe + clean lib/)
if (Test-Path $OutputDir) {
    Remove-Item -Recurse -Force $OutputDir
}
New-Item -ItemType Directory -Force -Path $OutputDir | Out-Null

$DestExe = Join-Path $OutputDir "angband-host.exe"
Copy-Item -Force $BuiltExe $DestExe

$SrcLib = Join-Path $UpstreamDir "lib"
$DestLib = Join-Path $OutputDir "lib"
New-Item -ItemType Directory -Force -Path $DestLib | Out-Null

$ExcludedDirs = @("save", "scores", "panic", "user", "archive", ".deps")
$ExcludedFiles = @("Makefile", ".gitignore")

Get-ChildItem -Path $SrcLib -Force | ForEach-Object {
    if ($_.PSIsContainer) {
        if ($ExcludedDirs -contains $_.Name) { return }
        $TargetSub = Join-Path $DestLib $_.Name
        Copy-Item -Recurse -Force $_.FullName $TargetSub
    }
    else {
        if ($ExcludedFiles -contains $_.Name) { return }
        Copy-Item -Force $_.FullName (Join-Path $DestLib $_.Name)
    }
}

# Remove any nested Makefiles/.gitignore inside staged lib/
Get-ChildItem -Path $DestLib -Recurse -Force -File | Where-Object {
    $ExcludedFiles -contains $_.Name
} | Remove-Item -Force -ErrorAction SilentlyContinue

$GamedataCheck = Join-Path $DestLib "gamedata\monster.txt"
if (-not (Test-Path $GamedataCheck)) {
    throw "Staged Angband gamedata verification failed (missing $GamedataCheck)."
}

$ExeSizeKB = [math]::Round((Get-Item $DestExe).Length / 1KB, 1)
Write-Host "Staged native Win64 Angband host: $DestExe ($ExeSizeKB KB)" -ForegroundColor Green
Write-Host "Staged Angband runtime data:      $DestLib" -ForegroundColor Green
