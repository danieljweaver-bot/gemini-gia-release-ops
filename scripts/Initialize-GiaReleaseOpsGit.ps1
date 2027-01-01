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
$missing = @(@($rulesetPath, $GhWrapper, $CredHelper) | Where-Object { -not (Test-Path -LiteralPath $_) })
if ($missing.Count -gt 0) {
    Write-Error "Missing required onboarding file: $($missing[0])"
    exit 1
}

if ($DryRun) {
    Write-Output (([ordered]@{
        mode = "DRY_RUN"
        repo = $Repo
        remote_url = $remoteUrl
        controller_login = $ControllerLogin
        ruleset_path = $rulesetPath
    }) | ConvertTo-Json -Depth 3)
    exit 0
}

$probe = & $GhWrapper api "repos/$Repo" --jq ".full_name"
if ($LASTEXITCODE -ne 0 -or ($probe | Out-String).Trim() -ne $Repo) {
    Write-Error "Cannot access repos/$Repo via .gh-gemini.ps1. Confirm the private repo exists and is checked in the danieljweaver-bot fine-grained PAT."
    exit 1
}

function Invoke-CheckedGit([string[]]$GitArgs, [string]$ErrMsg) {
    & git -C $RepoRoot @GitArgs
    if ($LASTEXITCODE -ne 0) {
        Write-Error $ErrMsg
        exit 1
    }
}
Invoke-CheckedGit @("config", "--local", "core.autocrlf", "false") "Failed to configure core.autocrlf."
Invoke-CheckedGit @("config", "--local", "credential.usehttppath", "true") "Failed to configure credential.usehttppath."
$proc = [System.Diagnostics.Process]::Start((New-Object System.Diagnostics.ProcessStartInfo("git", "-C `"$RepoRoot`" config --local --replace-all credential.helper `"`"") -Property @{ UseShellExecute = $false }))
$proc.WaitForExit()
if ($proc.ExitCode -ne 0) {
    Write-Error "Failed to reset local credential.helper."
    exit 1
}
Invoke-CheckedGit @("config", "--local", "--add", "credential.helper", "!powershell.exe -NoProfile -NonInteractive -ExecutionPolicy Bypass -File `"$helperPosix`"") "Failed to add local credential.helper."
$curOrigin = git -C $RepoRoot remote get-url origin
if ($LASTEXITCODE -ne 0) {
    Invoke-CheckedGit @("remote", "add", "origin", $remoteUrl) "Failed to add origin remote."
} elseif (($curOrigin | Out-String).Trim() -ne $remoteUrl) {
    Invoke-CheckedGit @("remote", "set-url", "origin", $remoteUrl) "Failed to update origin remote URL."
}

$branchesRaw = & $GhWrapper api "repos/$Repo/branches"
if ($LASTEXITCODE -ne 0) {
    Write-Error "Failed to query repos/$Repo/branches."
    exit 1
}
$branches = @((($branchesRaw | Out-String) | ConvertFrom-Json))
if (@($branches | Where-Object { $_.name -eq "main" }).Count -eq 0) {
    $mainSha = (git -C $RepoRoot rev-parse main | Out-String).Trim()
    $intSha = (git -C $RepoRoot rev-parse integration | Out-String).Trim()
    git -C $RepoRoot merge-base --is-ancestor main integration
    if ($LASTEXITCODE -ne 0 -or $mainSha -eq $intSha) {
        Write-Error "Local main must be a strict ancestor of integration before initial baseline push."
        exit 1
    }
    Invoke-CheckedGit @("push", "-u", "origin", "main") "Initial baseline main push failed."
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

function Test-ActiveProtectMain {
    $raw = & $GhWrapper api "repos/$Repo/rulesets"
    $list = if ($LASTEXITCODE -eq 0 -and ($raw | Out-String).Trim()) { @((($raw | Out-String) | ConvertFrom-Json)) } else { @() }
    return (@($list | Where-Object { $_.name -eq "Protect main" -and $_.enforcement -eq "active" }).Count -gt 0)
}
if (-not (Test-ActiveProtectMain)) {
    & $GhWrapper api -X POST "repos/$Repo/rulesets" --input $rulesetPath | Out-Null
    if (-not (Test-ActiveProtectMain)) {
        Write-Error "Protect main ruleset is not active on $Repo. Import $rulesetPath in Settings -> Rules -> Rulesets."
        exit 1
    }
}
Write-Output "Verified active Protect main ruleset on $Repo."
