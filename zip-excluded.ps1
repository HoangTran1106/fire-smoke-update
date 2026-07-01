$root = $PSScriptRoot
$zipPath = "$root\excluded-files.zip"

$excludedExtensions = @(".docx", ".xlsx", ".pdf", ".pptx", ".doc", ".xls")
$excludedFolders = @("data", "__pycache__", ".venv", "venv", "env")

$files = Get-ChildItem -Path $root -Recurse -File | Where-Object {
    $rel = $_.FullName.Substring($root.Length + 1)
    $inExcludedFolder = $excludedFolders | Where-Object { $rel -like "$_\*" }
    $matchesExt = $excludedExtensions -contains $_.Extension.ToLower()
    ($inExcludedFolder -or $matchesExt) -and ($_.FullName -notlike "*\.git\*")
}

if ($files.Count -eq 0) {
    Write-Host "No excluded files found."
    exit
}

if (Test-Path $zipPath) { Remove-Item $zipPath -Force }

Add-Type -AssemblyName System.IO.Compression.FileSystem
$zip = [System.IO.Compression.ZipFile]::Open($zipPath, 'Create')

foreach ($file in $files) {
    $entryName = $file.FullName.Substring($root.Length + 1).Replace("\", "/")
    [System.IO.Compression.ZipFileExtensions]::CreateEntryFromFile($zip, $file.FullName, $entryName) | Out-Null
    Write-Host "Added: $entryName"
}

$zip.Dispose()
Write-Host "`nDone: $zipPath ($($files.Count) files)"
