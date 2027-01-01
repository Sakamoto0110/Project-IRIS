param(
    [Parameter(Mandatory)][string] $Stage,
    [Parameter(Mandatory)][string] $Root,
    [ValidateRange(1, 182)][int] $Cols = 5
)
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Drawing
$w=228; $h=339; $dy=367; $nums = @(Get-Content -LiteralPath "$Stage\retry-01\plan.json" -Raw -Encoding utf8 | ConvertFrom-Json | ForEach-Object { [int]$_.meta.id.Substring(0,3) })
$n = 2 * $nums.Count
$view=New-Object System.Drawing.Bitmap ($Cols*$w),([int]([Math]::Ceiling($n/$Cols)*$dy))
$g=[Drawing.Graphics]::FromImage($view)
$g.Clear([Drawing.Color]::FromArgb(38,34,49))
$g.InterpolationMode=[Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
$font=New-Object Drawing.Font 'Consolas',10
foreach($file in Get-ChildItem -Path "$Root\*\upscaled\*-up-2x-tta.png" -File){
  $num=[int]$file.Name.Substring(0,3)
  if($num -notin $nums) {continue}
  $i=$nums.IndexOf($num); if($file.Name -match "-r1-up-") {$i+=$nums.Count}; $x=[int](($i%$Cols)*$w); $y=[int]([Math]::Floor($i/$Cols)*$dy)
  $pic=[Drawing.Image]::FromFile($file.FullName)
  $g.DrawImage($pic,[Drawing.Rectangle]::new($x,$y,226,$h))
  $pic.Dispose()
  $g.DrawString($file.Name.Substring(0,3),$font,[Drawing.Brushes]::White,$x+70,$y+$h)
}
$ms=[IO.MemoryStream]::new()
$view.Save($ms,[Drawing.Imaging.ImageFormat]::Jpeg)
$g.Dispose()
$view.Dispose()
$font.Dispose()
[Convert]::ToBase64String($ms.ToArray())
$ms.Dispose()
