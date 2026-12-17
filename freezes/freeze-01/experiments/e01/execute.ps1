# ============================================================
# freezes/freeze-01/experiments/e01/execute.ps1
# ============================================================
# WHAT: Runs experiment e01: acquires pinned native inputs, runs the official
#       MMT system, and writes a run record.
#
# WHY: One script for local runs (Windows, macOS, Linux) and the manual
#      GitHub Actions workflow, so both execute the same steps.
#
# USAGE (PowerShell 7):
#   Rehearsal (engineering validation; record stays in the work folder):
#     pwsh freezes/freeze-01/experiments/e01/execute.ps1 -Work <folder> -Rehearsal
#   Formal run (registration must already be on main):
#     pwsh freezes/freeze-01/experiments/e01/execute.ps1 -Work <folder> `
#       -RunId 20270101T120000Z -FreezeTag freeze-01-a01
#
# REQ: Requires java on PATH, git, and uv. Installs nothing.
# REQ: A formal run requires registrations/freeze-01/<RunId>.toml.
# REQ: Execution failure is recorded as status = "failed" with the failed step;
#      what MMT reports (errors, exit status) is an observation, not a failure.
# OBS: Following MMT's own CI, ':setup --auto --auto --no-content --no-jedit'
#      runs first; it writes MMT configuration in the user's home folder.
# ============================================================

[CmdletBinding()]
param(
    [Parameter(Mandatory)] [string] $Work,
    [string] $RunId,
    [string] $FreezeTag,
    [switch] $Rehearsal
)

$ErrorActionPreference = "Stop"
$Experiment = $PSScriptRoot
$Freeze = (Resolve-Path (Join-Path $Experiment "../..")).Path
$Repo = (Resolve-Path (Join-Path $Freeze "../..")).Path

if ($Rehearsal -eq [bool]$RunId) {
    throw "Give either -Rehearsal or -RunId (with -FreezeTag), not both."
}
if ($Rehearsal) {
    $RunId = "rehearsal"
    $Out = Join-Path $Work "record"
} else {
    if (-not $FreezeTag) { throw "A formal run requires -FreezeTag." }
    $Registration = Join-Path $Repo "registrations/freeze-01/$RunId.toml"
    if (-not (Test-Path $Registration)) { throw "Not registered: $Registration" }
    $Out = Join-Path $Repo "results/freeze-01/$RunId"
    if (Test-Path $Out) { throw "Run record already exists: $Out" }
    $FreezeCommit = (git -C $Repo rev-parse "$FreezeTag^{commit}").Trim()
}

New-Item -ItemType Directory -Force $Work, $Out | Out-Null
$Work = (Resolve-Path $Work).Path
$Env = Get-Content (Join-Path $Experiment "environment.toml") -Raw
$Steps = [ordered]@{}
$Status = "completed"
$FailedStep = ""

function Get-Pin([string] $Key) {
    if ($Env -match "(?m)^$Key\s*=\s*`"([^`"]+)`"") { return $Matches[1] }
    throw "environment.toml has no $Key"
}

function Invoke-Step([string] $Name, [scriptblock] $Body) {
    if ($script:Status -ne "completed") { return }
    Write-Host "[e01] $Name"
    try {
        $script:Steps[$Name] = & $Body
    } catch {
        $script:Status = "failed"
        $script:FailedStep = "$Name`: $($_.Exception.Message)" -replace '\s+', ' '
        Write-Host "[e01] FAILED: $script:FailedStep"
    }
}

function Write-Text([string] $Path, [string] $Text) {
    # REQ: encoding = "utf-8"; newline = "\n"
    [IO.File]::WriteAllText($Path, ($Text -replace "`r`n", "`n"), [Text.UTF8Encoding]::new($false))
}

$Jar = Join-Path $Work "mmt.jar"
$MathHub = Join-Path $Work "MathHub"

Invoke-Step "environment" {
    $java = (& java -version 2>&1 | Out-String).Trim()
    if ($LASTEXITCODE -ne 0) { throw "java is not available" }
    "java = '''$java'''`npwsh = `"$($PSVersionTable.PSVersion)`"`nos = `"$([Runtime.InteropServices.RuntimeInformation]::OSDescription)`"`ngit = `"$((git --version).Trim())`"`nuv = `"$((uv --version).Trim())`""
}

Invoke-Step "mmt-jar" {
    if (-not (Test-Path $Jar)) { Invoke-WebRequest (Get-Pin "jar_url") -OutFile $Jar }
    $digest = (Get-FileHash $Jar -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($digest -ne (Get-Pin "jar_sha256")) { throw "mmt.jar digest $digest differs from the pin" }
    "sha256 = `"$digest`""
}

Invoke-Step "archives" {
    $lines = @()
    $blocks = [regex]::Matches($Env, '(?ms)^\[\[archives\]\](.*?)(?=^\[|\z)')
    foreach ($block in $blocks) {
        $text = $block.Groups[1].Value
        $id = [regex]::Match($text, 'id = "([^"]+)"').Groups[1].Value
        $url = [regex]::Match($text, 'url = "([^"]+)"').Groups[1].Value
        $commit = [regex]::Match($text, 'commit = "([^"]+)"').Groups[1].Value
        if ($text -notmatch 'load = true') { $lines += "`"$id`" = `"declared, not cloned`""; continue }
        $dir = Join-Path $MathHub $id
        if (-not (Test-Path $dir)) {
            git clone --quiet --no-checkout $url $dir
            if ($LASTEXITCODE -ne 0) { throw "clone failed: $id" }
        }
        git -C $dir -c advice.detachedHead=false checkout --quiet $commit
        $head = (git -C $dir rev-parse HEAD).Trim()
        if ($head -ne $commit) { throw "$id is at $head, not $commit" }
        $lines += "`"$id`" = `"$head`""
    }
    $lines -join "`n"
}

Invoke-Step "mmt" {
    Copy-Item (Join-Path $Experiment "verify.msl") (Join-Path $Work "verify.msl") -Force
    Push-Location $Work
    try {
        $exits = @()
        foreach ($pair in @(
            @("setup", @(":setup", "--auto", "--auto", "--no-content", "--no-jedit")),
            @("urtheories", @(":file", (Join-Path $MathHub "MMT/urtheories/build.msl"))),
            @("verify", @(":file", (Join-Path $Work "verify.msl")))
        )) {
            $log = Join-Path $Out "mmt-$($pair[0]).log"
            $text = (& java -jar $Jar @($pair[1]) 2>&1 | Out-String)
            Write-Text $log $text
            $exits += "$($pair[0])_exit_status = $LASTEXITCODE"
            $exits += "$($pair[0])_command = '''java -jar $Jar $($pair[1] -join ' ')'''"
        }
        $exits -join "`n"
    } finally {
        Pop-Location
    }
}

Invoke-Step "compare" {
    $archive = Join-Path $MathHub "MMT/examples"
    & uv run --project $Freeze --frozen --quiet python -I -m mmt_native_verification.compare `
        --archive $archive --log (Join-Path $Out "mmt-verify.log") --out $Out
    if ($LASTEXITCODE -ne 0) { throw "comparison refused its inputs (exit $LASTEXITCODE)" }
    "exit = 0"
}

# === Run record ===

$execution = @(
    "# Execution record for freeze-01 experiment e01 (observations, not interpretation)."
)
foreach ($name in $Steps.Keys) { $execution += "`n[$name]`n$($Steps[$name])" }
Write-Text (Join-Path $Out "EXECUTION.toml") (($execution -join "`n") + "`n")

$run = @(
    "freeze = `"freeze-01`""
    "run_id = `"$RunId`""
)
if (-not $Rehearsal) {
    $run += "freeze_tag = `"$FreezeTag`""
    $run += "freeze_commit = `"$FreezeCommit`""
}
$run += "status = `"$Status`""
if ($FailedStep) { $run += "reason = `"$($FailedStep -replace '"', "'")`"" }
Write-Text (Join-Path $Out "RUN.toml") (($run -join "`n") + "`n")

Write-Host "[e01] status: $Status; record: $Out"
if ($Status -ne "completed") { exit 1 }
