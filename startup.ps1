$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$python = Join-Path $PSScriptRoot '.venv\Scripts\pythonw.exe'
$ready = Test-Path -LiteralPath $python
if ($ready) {
    & .\.venv\Scripts\python.exe -c "import importlib.util as u; exit(0 if u.find_spec('pymupdf') else 1)"
    $ready = $LASTEXITCODE -eq 0
}
if (!$ready) {
    $python = (Get-Command pythonw.exe -ErrorAction Stop).Source
}
$console = Join-Path (Split-Path $python) 'python.exe'
& $console -c "import tkinter, pymupdf, bablu"
if ($LASTEXITCODE -ne 0) { throw 'Install Python with Tk and PyMuPDF before enabling startup.' }
$folder = [Environment]::GetFolderPath('Startup')
if (!$folder) { throw 'No Startup folder available.' }
$path = Join-Path $folder 'MR.BABLU.lnk'
$shell = New-Object -ComObject WScript.Shell
$link = $shell.CreateShortcut($path)
if ((Test-Path -LiteralPath $path) -and $link.Description -ne 'Bablu voice assistant') {
    throw 'A different shortcut already exists with this name.'
}
$link.TargetPath = $python
$link.Arguments = '"' + (Join-Path $PSScriptRoot 'bablu.py') + '" --standby'
$link.WorkingDirectory = $PSScriptRoot
$link.Description = 'Bablu voice assistant'
$link.Save()
$check = $shell.CreateShortcut($path)
if (!(Test-Path -LiteralPath $path) -or $check.TargetPath -ne $python -or $check.Arguments -ne $link.Arguments) {
    throw 'Could not verify shortcut.'
}
Write-Host "Verified startup shortcut: $path"
