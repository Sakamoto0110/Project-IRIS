param(
    [Parameter(Mandatory)][string] $Stage,
    [Parameter(Mandatory)][string] $Root,
    [switch] $Pair,
    [int] $Width = 1420,
    [int] $Height = 920,
    [ValidatePattern('^[a-zA-Z]+$')][string] $Page = 'build',
    [string] $Chrome = (Join-Path $env:ProgramFiles 'Google/Chrome/Application/chrome.exe')
)
$ErrorActionPreference='Stop'
$Stage = (Get-Item -LiteralPath $Stage).FullName
$Root = (Get-Item -LiteralPath $Root).FullName
$html=Get-Content -Raw -Encoding utf8 -LiteralPath "$root\index.html"
$base=([uri]::new($root+'\')).AbsoluteUri
$checks=(Get-Content -Raw -LiteralPath "$PSScriptRoot/tests.html").Replace('__PAIR__', $Pair.IsPresent.ToString().ToLowerInvariant()).Replace('__PAGE__',$Page)
$pageFile=Join-Path $stage 'local-review-test.html'
$html=$html.Replace('<title>',"<base href='$base'><title>").Replace('</html>',$checks)
Set-Content -LiteralPath $pageFile -Value $html -Encoding utf8
$doc=[uri]::new($pageFile)
$opts=@('--headless=new','--disable-gpu','--no-first-run','--disable-extensions','--disable-background-networking','--disable-sync','--no-default-browser-check',"--window-size=$Width,$Height",'--virtual-time-budget=3500',('--user-data-dir="' + $stage + '\browser-test"'),('--screenshot="' + $stage + '\test.png"'),'--dump-dom',$doc.AbsoluteUri)
$proc=Start-Process -FilePath $chrome -WindowStyle Hidden -PassThru -ArgumentList $opts -RedirectStandardOutput "$stage\test-dom.txt" -RedirectStandardError "$stage\test-err.log"
if(!$proc.WaitForExit(24000)){throw 'Timeout'}
$dom=Get-Content "$stage/test-dom.txt" -Raw
[regex]::Match($dom,'<title>([^<]+)</title>').Value
if($dom -notmatch '<title>PASSED-'){throw 'UI test failed'}
