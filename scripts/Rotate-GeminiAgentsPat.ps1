param(
    [string]$SecretPath = "$HOME\.gemini\secrets\gemini-agents-pat.dpapi"
)

$ErrorActionPreference = "Stop"
$sec = $null
$bstr = [IntPtr]::Zero
$tmpPath = "$SecretPath.tmp.$PID"
try {
    $sec = Read-Host -Prompt "Paste updated danieljweaver-bot fine-grained PAT (input hidden)" -AsSecureString
    if ($null -eq $sec -or $sec.Length -lt 40 -or $sec.Length -gt 256) {
        throw "PAT character length must be in 40..256; refusing to overwrite $SecretPath."
    }
    $bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($sec)
    for ($i = 0; $i -lt $sec.Length; $i++) {
        $ch = [Runtime.InteropServices.Marshal]::ReadInt16($bstr, ($i * 2))
        if ($ch -lt 33 -or $ch -gt 126) {
            throw "PAT contains whitespace or non-ASCII characters; refusing to overwrite $SecretPath."
        }
    }
    $dir = Split-Path -Parent $SecretPath
    if (-not (Test-Path -LiteralPath $dir)) {
        New-Item -ItemType Directory -Force -Path $dir | Out-Null
    }
    $enc = ConvertFrom-SecureString -SecureString $sec
    [System.IO.File]::WriteAllText($tmpPath, ($enc + "`n"), [System.Text.UTF8Encoding]::new($false))
    Move-Item -LiteralPath $tmpPath -Destination $SecretPath -Force
    Write-Output "DPAPI token sealed atomically to $SecretPath."
} finally {
    if ($bstr -ne [IntPtr]::Zero) {
        [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr)
    }
    if ($null -ne $sec) {
        $sec.Dispose()
    }
    if (Test-Path -LiteralPath $tmpPath) {
        Remove-Item -LiteralPath $tmpPath -Force -ErrorAction SilentlyContinue
    }
    cmd /c "echo off | clip" | Out-Null
}
