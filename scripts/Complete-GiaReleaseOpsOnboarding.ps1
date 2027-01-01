param(
    [string]$Repo = "danieljweaver-bot/gemini-gia-release-ops",
    [string]$ControllerLogin = "danieljweaver-controller",
    [string]$RepoRoot = (Split-Path -Parent $PSScriptRoot),
    [string]$GhWrapper = "C:\Antigravity.Development\.gh-gemini.ps1",
    [string]$CredHelper = "C:/Antigravity.Development/.git-cred-gemini.ps1",
    [string]$PrTitle = "feat(v1.1.0): BUILD-01..04 SecOps Cockpit MCP App, iOS Lock, Starter Firewall, SDK Harnesses & Repo Onboarding",
    [string]$PrBody = "Promotes Session 1 (BUILD-01..03 + Endor Phase 1 STRIDE), Session 2 (BUILD-04 9-hook Antigravity SDK security harnesses and read-only CLI auditors), and U-ONBOARD Two-Account ruleset parity from integration to main after Gate 3 and Red GM Gate 4 PASS.",
    [int]$CiTimeoutSeconds = 180,
    [switch]$DryRun
)

$initScript = Join-Path $PSScriptRoot "Initialize-GiaReleaseOpsGit.ps1"
if (-not (Test-Path -LiteralPath $initScript)) {
    Write-Error "Missing bootstrap script: $initScript"
    exit 1
}

if ($DryRun) {
    & $initScript -Repo $Repo -ControllerLogin $ControllerLogin -RepoRoot $RepoRoot -GhWrapper $GhWrapper -CredHelper $CredHelper -DryRun
    exit $LASTEXITCODE
}

& $initScript -Repo $Repo -ControllerLogin $ControllerLogin -RepoRoot $RepoRoot -GhWrapper $GhWrapper -CredHelper $CredHelper
if ($LASTEXITCODE -ne 0) {
    exit $LASTEXITCODE
}

$localHead = (git -C $RepoRoot rev-parse integration).Trim()
$openRaw = & $GhWrapper pr list --repo $Repo --state open --base main --head integration --json "number,url,headRefOid"
if ($LASTEXITCODE -ne 0) {
    Write-Error "Failed to inspect open PRs on $Repo before pushing integration (L#64)."
    exit 1
}
$openPrs = if (($openRaw | Out-String).Trim()) { @((($openRaw | Out-String) | ConvertFrom-Json)) } else { @() }
if ($openPrs.Count -gt 0) {
    $prNum = $openPrs[0].number
    $viewRaw = & $GhWrapper pr view $prNum --repo $Repo --json "reviewDecision,mergeStateStatus,headRefOid,url"
    if ($LASTEXITCODE -ne 0) {
        Write-Error "Failed to inspect PR #$prNum review state on $Repo."
        exit 1
    }
    $prInfo = (($viewRaw | Out-String) | ConvertFrom-Json)
    if ($prInfo.reviewDecision -eq "APPROVED") {
        Write-Error "PR #$prNum is already APPROVED ($($prInfo.url)). Merge it before pushing new commits to integration (L#64)."
        exit 1
    }
    if ($prInfo.headRefOid -eq $localHead) {
        Write-Output "Pull Request already open at current integration HEAD ($localHead): $($prInfo.url)"
        exit 0
    }
    Write-Error "Open unmerged PR #$prNum exists at $($prInfo.headRefOid). Freeze integration until PR #$prNum closes or merges (L#33)."
    exit 1
}

git -C $RepoRoot push -u origin integration
if ($LASTEXITCODE -ne 0) {
    Write-Error "Integration branch push failed."
    exit 1
}

$deadline = (Get-Date).AddSeconds($CiTimeoutSeconds)
$ciGreen = $false
while ((Get-Date) -lt $deadline) {
    $runsRaw = & $GhWrapper run list --repo $Repo --branch integration --limit 5 --json "headSha,event,status,conclusion"
    if ($LASTEXITCODE -eq 0 -and ($runsRaw | Out-String).Trim()) {
        $runs = @((($runsRaw | Out-String) | ConvertFrom-Json))
        $hit = $runs | Where-Object { $_.headSha -eq $localHead -and $_.event -eq "push" } | Select-Object -First 1
        if ($null -ne $hit -and $hit.status -eq "completed") {
            if ($hit.conclusion -ne "success") {
                Write-Error "Integration push CI finished with conclusion=$($hit.conclusion); halting before PR creation (L#33)."
                exit 1
            }
            $ciGreen = $true
            break
        }
    }
    Start-Sleep -Seconds 8
}
if (-not $ciGreen) {
    Write-Error "Timed out waiting for green integration push CI on $localHead."
    exit 1
}

& $GhWrapper api "repos/$Repo/collaborators/$ControllerLogin" | Out-Null
if ($LASTEXITCODE -eq 0) {
    & $GhWrapper pr create --repo $Repo --base main --head integration --reviewer $ControllerLogin --title $PrTitle --body $PrBody
} else {
    & $GhWrapper pr create --repo $Repo --base main --head integration --title $PrTitle --body $PrBody
    Write-Output "Accept collaborator invite at https://github.com/$Repo/invitations to review and approve."
}
exit $LASTEXITCODE
