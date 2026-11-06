param(
    [Parameter(Mandatory = $true)][string]$PptPath,
    [Parameter(Mandatory = $true)][string]$PdfPath,
    [Parameter(Mandatory = $true)][string]$SlidesDir
)

$ErrorActionPreference = "Stop"
$powerPoint = $null
$presentation = $null

try {
    New-Item -ItemType Directory -Force -Path $SlidesDir | Out-Null
    $powerPoint = New-Object -ComObject PowerPoint.Application
    $powerPoint.Visible = -1
    $presentation = $powerPoint.Presentations.Open($PptPath, $true, $false, $false)
    $presentation.SaveAs($PdfPath, 32)
    $presentation.Export($SlidesDir, "PNG", 1920, 1080)
    Write-Output "POWERPOINT_RENDER_PASS"
    Write-Output "SLIDES=$($presentation.Slides.Count)"
    Write-Output "PDF=$PdfPath"
    Write-Output "IMAGES=$SlidesDir"
}
finally {
    if ($presentation -ne $null) {
        $presentation.Close()
        [System.Runtime.InteropServices.Marshal]::ReleaseComObject($presentation) | Out-Null
    }
    if ($powerPoint -ne $null) {
        $powerPoint.Quit()
        [System.Runtime.InteropServices.Marshal]::ReleaseComObject($powerPoint) | Out-Null
    }
    [GC]::Collect()
    [GC]::WaitForPendingFinalizers()
}
