# Render every PDF and every Word file of a publish folder to page images, for looking at the layout.
# Usage (PowerShell 7):  pwsh -File check_pages.ps1 -Publish <publish folder> -Work <ascii work folder>
# Word files are first exported to PDF by Microsoft Word, so what is checked is Word's own layout.
param([Parameter(Mandatory)][string]$Publish, [Parameter(Mandatory)][string]$Work)
$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
Remove-Item -Recurse -Force $Work -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Force $Work | Out-Null
$n = 0
$map = @()
foreach ($f in Get-ChildItem (Join-Path $Publish 'pdf') -Filter *.pdf | Sort-Object Name) {
  $n++; $id = 'pdf{0:d2}' -f $n; Copy-Item -LiteralPath $f.FullName (Join-Path $Work "$id.pdf"); $map += "$id = pdf/$($f.Name)"
}
# Word stops answering now and then when it converts several files in a row: one instance per file, three tries.
$n = 0
foreach ($f in Get-ChildItem (Join-Path $Publish 'word') -Filter *.docx | Sort-Object Name) {
  $n++; $id = 'doc{0:d2}' -f $n
  $copy = Join-Path $Work "$id.docx"; Copy-Item -LiteralPath $f.FullName $copy
  $pdf = Join-Path $Work "$id.pdf"
  for ($try = 1; $try -le 3 -and -not (Test-Path $pdf); $try++) {
    $word = $null
    try {
      $word = New-Object -ComObject Word.Application
      $word.Visible = $false; $word.DisplayAlerts = 0
      $doc = $word.Documents.Open($copy)
      $doc.ExportAsFixedFormat($pdf, 17)
      $doc.Close(0)
    } catch { Start-Sleep -Seconds 2 } finally { if ($word) { try { $word.Quit() } catch {} }; Start-Sleep -Seconds 1 }
  }
  if (-not (Test-Path $pdf)) { throw "Word could not export $($f.Name)" }
  $map += "$id = word/$($f.Name)"
}
foreach ($p in Get-ChildItem $Work -Filter *.pdf | Sort-Object Name) {
  powershell.exe -NoProfile -ExecutionPolicy Bypass -File (Join-Path $here 'pdf2png.ps1') -Pdf $p.FullName -OutDir (Join-Path $Work $p.BaseName) -Width 900 | Out-Null
}
$map | Set-Content (Join-Path $Work 'map.txt') -Encoding UTF8
$map
