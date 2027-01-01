param(
    [string]$Repo = "danieljweaver-bot/gemini-gia-release-ops",
    [string]$ControllerLogin = "danieljweaver-controller",
    [string]$RepoRoot = (Split-Path -Parent $PSScriptRoot),
    [string]$GhWrapper = "C:\Antigravity.Development\.gh-gemini.ps1",
    [string]$CredHelper = "C:/Antigravity.Development/.git-cred-gemini.ps1",
    [switch]$DryRun
)

$rulesetPath = Join-Path $PSScriptRoot "protect-main-ruleset.json"
$remoteUrl = "https://github.com/$Repo.git"
$helperPosix = $CredHelper.Replace("\", "/")
if ($helperPosix -notmatch "^[A-Za-z0-9_./:-]+$") {
    Write-Error "Invalid characters in CredHelper path: $CredHelper"
    exit 1
}
foreach ($reqPath in @($rulesetPath, $GhWrapper, $CredHelper)) {
    if (-not (Test-Path -LiteralPath $reqPath)) {
        Write-Error "Missing required onboarding file: $reqPath"
        exit 1
    }
}

if ($DryRun) {
    $out = [ordered]@{ mode = "DRY_RUN"; repo = $Repo; remote_url = $remoteUrl; controller_login = $ControllerLogin; ruleset_path = $rulesetPath }
    Write-Output ($out | ConvertTo-Json -Depth 3)
    exit 0
}

$probe = & $GhWrapper api "repos/$Repo" --jq ".full_name"
if ($LASTEXITCODE -ne 0 -or ($probe | Out-String).Trim() -ne $Repo) {
    Write-Error "Cannot access repos/$Repo via .gh-gemini.ps1. Confirm the private repo exists and is checked in the danieljweaver-bot fine-grained PAT."
    exit 1
}

git -C $RepoRoot config --local core.autocrlf false
git -C $RepoRoot config --local credential.usehttppath true
$psi = New-Object System.Diagnostics.ProcessStartInfo("git", "-C `"$RepoRoot`" config --local --replace-all credential.helper `"`"")
$psi.UseShellExecute = $false
$proc = [System.Diagnostics.Process]::Start($psi)
$proc.WaitForExit()
if ($proc.ExitCode -ne 0) {
    Write-Error "Failed to reset local credential.helper."
    exit 1
}
git -C $RepoRoot config --local --add credential.helper "!powershell.exe -NoProfile -NonInteractive -ExecutionPolicy Bypass -File `"$helperPosix`""
$curOrigin = git -C $RepoRoot remote get-url origin
if ($LASTEXITCODE -ne 0) {
    git -C $RepoRoot remote add origin $remoteUrl
} elseif (($curOrigin | Out-String).Trim() -ne $remoteUrl) {
    git -C $RepoRoot remote set-url origin $remoteUrl
}

$branchesRaw = & $GhWrapper api "repos/$Repo/branches"
if ($LASTEXITCODE -ne 0) {
    Write-Error "Failed to query repos/$Repo/branches."
    exit 1
}
$branches = @((($branchesRaw | Out-String) | ConvertFrom-Json))
if (@($branches | Where-Object { $_.name -eq "main" }).Count -eq 0) {
    $mainSha = (git -C $RepoRoot rev-parse main).Trim()
    $intSha = (git -C $RepoRoot rev-parse integration).Trim()
    git -C $RepoRoot merge-base --is-ancestor main integration
    if ($LASTEXITCODE -ne 0 -or $mainSha -eq $intSha) {
        Write-Error "Local main must be a strict ancestor of integration before initial baseline push."
        exit 1
    }
    git -C $RepoRoot push -u origin main
    if ($LASTEXITCODE -ne 0) {
        Write-Error "Initial baseline main push failed."
        exit 1
    }
}

& $GhWrapper api "repos/$Repo/collaborators/$ControllerLogin" | Out-Null
if ($LASTEXITCODE -ne 0) {
    & $GhWrapper api -X PUT "repos/$Repo/collaborators/$ControllerLogin" -f permission=push | Out-Null
    if ($LASTEXITCODE -eq 0) {
        Write-Output "Collaborator invitation sent to @${ControllerLogin}: https://github.com/$Repo/invitations"
    } else {
        Write-Warning "Invite @$ControllerLogin (Write role) manually in Settings -> Collaborators."
    }
}

$rulesRaw = & $GhWrapper api "repos/$Repo/rulesets"
$rulesList = if ($LASTEXITCODE -eq 0 -and ($rulesRaw | Out-String).Trim()) { @((($rulesRaw | Out-String) | ConvertFrom-Json)) } else { @() }
if (@($rulesList | Where-Object { $_.name -eq "Protect main" -and $_.enforcement -eq "active" }).Count -eq 0) {
    & $GhWrapper api -X POST "repos/$Repo/rulesets" --input $rulesetPath | Out-Null
    $verifyRaw = & $GhWrapper api "repos/$Repo/rulesets"
    $verifyList = if ($LASTEXITCODE -eq 0 -and ($verifyRaw | Out-String).Trim()) { @((($verifyRaw | Out-String) | ConvertFrom-Json)) } else { @() }
    if (@($verifyList | Where-Object { $_.name -eq "Protect main" -and $_.enforcement -eq "active" }).Count -eq 0) {
        Write-Error "Protect main ruleset is not active on $Repo. Import $rulesetPath in Settings -> Rules -> Rulesets."
        exit 1
    }
}
Write-Output "Verified active Protect main ruleset on $Repo."
