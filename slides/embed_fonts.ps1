# Saves the presentation again with the Poppins font embedded, so the slides
# look the same on a computer that does not have Poppins installed.
# Run from the project folder (needs PowerPoint):  pwsh slides/embed_fonts.ps1
$deck = Join-Path (Split-Path $PSScriptRoot -Parent) "OR_CEAI322_Project_Slides.pptx"
$copy = Join-Path $env:TEMP "OR_CEAI322_Project_Slides_embedded.pptx"
if (Test-Path $copy) { Remove-Item $copy }
$ppt = New-Object -ComObject PowerPoint.Application
try {
    $pres = $ppt.Presentations.Open($deck, $false, $false, $true)
    $pres.SaveAs($copy, 24, [int]-1)     # 24 = .pptx, -1 = embed fonts
    $pres.Close()
} finally { $ppt.Quit() }
Start-Sleep -Seconds 2
Copy-Item $copy $deck -Force
"Fonts embedded in $deck"
