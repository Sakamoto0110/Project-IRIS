param(
    [Parameter(Mandatory)][string] $Stage,
    [Parameter(Mandatory)][string] $Root,
    [Parameter(Mandatory)][ValidateRange(1, 44)][int] $From,
    [Parameter(Mandatory)][ValidateRange(1, 44)][int] $To,
    [ValidateRange(1, 44)][int] $Cols = 7
)
$ErrorActionPreference='Stop'
if ($To -lt $From) { throw 'The study range is reversed.' }
Add-Type -AssemblyName System.Drawing
$w=211; $h=312; $dy=335; $n=$To-$From+1; $nums=@(Get-Content -LiteralPath "$Stage\retry-02\plan.json" -Raw -Encoding utf8 | ConvertFrom-Json | ForEach-Object { [int]$_.meta.id.Substring(0,3) })
$view=New-Object System.Drawing.Bitmap ($Cols*$w),([int]([Math]::Ceiling($n/$Cols)*$dy))
$g=[Drawing.Graphics]::FromImage($view)
$g.Clear([Drawing.Color]::FromArgb(38,34,49))
$g.InterpolationMode=[Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
$font=New-Object Drawing.Font 'Consolas',10
foreach($file in Get-ChildItem -Path "$Root\*\upscaled\*-r1-up-2x-tta.png" -File){
  $num=[int]$file.Name.Substring(0,3)
  $pos=$nums.IndexOf($num)+1; if($pos -lt $From -or $pos -gt $To) {continue}
  $i=$pos-$From; $x=[int](($i%$Cols)*$w); $y=[int]([Math]::Floor($i/$Cols)*$dy)
  $pic=[Drawing.Image]::FromFile($file.FullName)
  $g.DrawImage($pic,[Drawing.Rectangle]::new($x,$y,208,$h))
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
