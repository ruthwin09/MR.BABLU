# Keep MR.BABLU manual-only, including after a drive migration.
$ErrorActionPreference = 'Stop'
$folder = [Environment]::GetFolderPath('Startup')
if (!$folder) { throw 'No Startup folder available.' }
$path = Join-Path $folder 'MR.BABLU.lnk'
if (Test-Path -LiteralPath $path -PathType Leaf) {
    $shell = New-Object -ComObject WScript.Shell
    $link = $shell.CreateShortcut($path)
    if ($link.Description -ne 'Bablu voice assistant' -or
        $link.Arguments -notmatch '\\bablu\.py"\s+--standby\s*$') {
        Write-Warning "Unrecognized shortcut left unchanged: $path"
        return
    }
    Remove-Item -LiteralPath $path -Force
    if (Test-Path -LiteralPath $path) { throw 'Could not remove the MR.BABLU shortcut.' }
}
Write-Host 'MR.BABLU sign-in shortcut is absent. Use Start-Bablu.cmd to launch manually.'
