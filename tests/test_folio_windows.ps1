# Windows desktop regression test. Load the actual TTF files into WPF without
# installing them. Run in an STA PowerShell session from any working directory.
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName PresentationFramework
$fontDirectory = [Uri]::new((Resolve-Path -LiteralPath "$PSScriptRoot/../dist").Path + '\')

function Get-FolioGlyphRun {
    param([string]$Family, [string]$Text, [bool]$First, [bool]$Second)
    $block = [System.Windows.Controls.TextBlock]::new()
    $block.FontFamily = [Windows.Media.FontFamily]::new($fontDirectory, "./$Family.ttf#$Family")
    $block.FontSize = 1000
    $block.Typography.StandardLigatures = $true
    $block.Typography.StylisticSet1 = $First
    $block.Typography.StylisticSet2 = $Second
    $block.Text = $Text
    $infinite = [double]::PositiveInfinity
    $block.Measure([Windows.Size]::new($infinite, $infinite))
    $block.Arrange([Windows.Rect]::new($block.DesiredSize))
    $block.UpdateLayout()
    $group = [Windows.Media.VisualTreeHelper]::GetDrawing($block)
    $runs = @($group.Children.Children | Where-Object { $_ -is [Windows.Media.GlyphRunDrawing] })
    if ($runs.Count -ne 1) { throw "Expected one run of $Family for $Text" }
    return $runs[0].GlyphRun
}

$total = 0
foreach ($w in 1..9) {
    foreach ($h in 1..9) {
        if ($w * $h -eq 1) { continue }
        $rows = ('.' * $w + '/') * $h
        $text = '[S' + $rows.Substring(1, $rows.Length - 3) + 'E]'
        foreach ($plan in $false, $true) {
            foreach ($hidden in $false, $true) {
                $run = Get-FolioGlyphRun Ariadne $text $plan $hidden
                if ($run.GlyphIndices.Count -ne (1 + $h * ($w + 1))) {
                    throw "Unexpected number of glyphs in $text"
                }
                for ($j = 0; $j -lt $h; $j++) {
                    for ($i = 0; $i -lt $w; $i++) {
                        $u = $i - ($w - 1) / 2
                        $v = $j - ($h - 1) / 2
                        $point = $run.GlyphOffsets[1 + $j * ($w + 1) + $i]
                        if ($plan) {
                            $x, $y = (500 + 100*$u), (350 - 100*$v)
                        } else {
                            $x, $y = (500 + 52*($u-$v)), (350 - 30*($u+$v))
                        }
                        if ([Math]::Abs($point.X-$x) -gt 0.1 -or [Math]::Abs($point.Y-$y) -gt 0.1) {
                            throw "Bad tile at ($i,$j) in $text. Expected ($x,$y), got $point"
                        }
                    }
                }
                $total++
            }
        }
    }
}
Write-Output "Ariadne: $total WPF boards, all tile positions correct."
foreach ($item in @(@('Roseglass', '[Alice]', 1000), @('Ridgeline', '[468964201357642]', 3702),
                    @('Clockwork', '[12>36>18]', 1152), @('Delta', '[989/767/545]', 1000))) {
    $base = Get-FolioGlyphRun $item[0] $item[1] $false $false
    $labels = Get-FolioGlyphRun $item[0] $item[1] $true $false
    foreach ($run in $base, $labels) {
        $advance = ($run.AdvanceWidths | Measure-Object -Sum).Sum
        if ([Math]::Abs($advance-$item[2]) -gt 0.1) { throw "Bad width for $($item[1])" }
    }
    if (($base.GlyphIndices -join ',') -eq ($labels.GlyphIndices -join ',')) {
        throw "Stylistic set 1 had no effect on $($item[0])"
    }
    Write-Output "$($item[0]): WPF advance and optional labels correct."
}

foreach ($n in 1..8) {
    $text = '[' + 'A' * $n + '|' + 'B' * $n + ']'
    $scene = Get-FolioGlyphRun Parallax $text $false $false
    if ($scene.GlyphIndices.Count -ne (3*$n+2)) { throw "Bad Parallax glyph count in $text" }
    for ($i=0; $i -lt $n; $i++) {
        $wall = $scene.GlyphOffsets[1+3*$i]
        $block = $scene.GlyphOffsets[3+3*$i]
        if ([math]::Abs($wall.X-72-144*$i) -gt .1 -or [math]::Abs($block.X-552-288*$i) -gt .1) {
            throw "Bad projection at $i in $text"
        }
    }
    foreach ($right in $false,$true) {
        $view = Get-FolioGlyphRun Parallax $text (!$right) $right
        $advance = ($view.AdvanceWidths | Measure-Object -Sum).Sum
        if ([math]::Abs($advance-30*(6*$n+2)) -gt .1) { throw "Bad wall advance in $text" }
    }
}
Write-Output "Parallax: 8 WPF galleries and 16 wall views correct."

foreach ($w in 2..9) {
    foreach ($h in 2..9) {
        $rows = foreach ($i in 1..$h) { '987654321'.Substring(0,$w) }
        $text = '[' + ($rows -join '/') + ']'
        $run = Get-FolioGlyphRun Delta $text $false $true
        if ($run.GlyphIndices.Count -ne (2+2*($w+$h+1)+$h+4*$w*$h)) { throw "Bad Delta grid in $text" }
        $end = $run.GlyphOffsets[$run.GlyphOffsets.Count-2]
        if ([math]::Abs($end.X-500-45*($w-1)) -gt .1 -or [math]::Abs($end.Y-350+45*($h-1)) -gt .1) {
            throw "Bad Delta cell position in $text"
        }
    }
}
Write-Output "Delta: all 64 WPF map sizes positioned correctly."
