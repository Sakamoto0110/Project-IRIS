param(
    [Parameter(Mandatory)][string] $Stage,
    [Parameter(Mandatory)][string] $Root,
    [ValidateSet("initial", "retry", "oval")][string] $Phase = "initial",
    [string] $Chrome = (Join-Path $env:ProgramFiles 'Google/Chrome/Application/chrome.exe')
)
$ErrorActionPreference='Stop'
$Stage = (Get-Item -LiteralPath $Stage).FullName
$Root = (Get-Item -LiteralPath $Root).FullName
$source = if ($Phase -eq 'initial') { 'index.html' } else { 'galeria-revisada.html' }
$count = @{initial=4; retry=7; oval=8}[$Phase]
$first = @{
    initial='003-faceShape-b275-square'
    retry='002-faceShape-b275-round-r1'
    oval='001-faceShape-b275-oval-v2'
}[$Phase]
$dir=([uri]::new($Root+'\')).AbsoluteUri
$html=Get-Content -LiteralPath "$Root\$source" -Raw -Encoding utf8
$checks=@"
<script>
const check=(ok,why)=>{if(!ok)throw new Error(why)};
function runTests(){
  check(rows.length===140,'catalog');
  check(document.querySelectorAll('nav button').length===22,'sections');
  check(document.querySelectorAll('article').length===8,'faceShape entries');
  document.getElementById('uniform').click();
  check(document.querySelectorAll('article').length===$count,'outfit flag count');
  document.getElementById('paper').click();
  document.getElementById('face').click();
  check(document.querySelectorAll('.face article').length===$count&&document.body.classList.contains('dark'),'zoom');
  check(document.getElementById('cards').querySelector('a').href.includes('upscaled/$first-up-2x-tta.png'),'full size path');
  document.getElementById('uniform').click();
  for(const group of groups){
    location.hash=group.key;
    show();
    check(document.querySelectorAll('article').length===group.rows.length,group.key);
  }
  location.hash='faceShape';show();
  document.getElementById('uniform').click();
  document.title='PASSED-'+document.querySelectorAll('article').length;
}
try{runTests()}catch(e){document.title='FAILED-'+e.message;}
</script>
"@
$page=Join-Path $Stage 'local-review-test.html'
$html=$html.Replace('<title>',"<base href='$dir'><title>").Replace('</html>',$checks+'</html>')
Set-Content -LiteralPath $page -Value $html -Encoding utf8
$doc=[uri]::new($page)
$opts=@('--headless=new','--disable-gpu','--no-first-run','--disable-extensions','--disable-background-networking','--disable-sync','--no-default-browser-check','--window-size=1320,890','--virtual-time-budget=3000',('--user-data-dir="' + $Stage + '\browser-test"'),'--dump-dom',$doc.AbsoluteUri)
$proc=Start-Process -FilePath $chrome -WindowStyle Hidden -PassThru -ArgumentList $opts -RedirectStandardError "$Stage\chrome-test.log" -RedirectStandardOutput "$Stage\results-dom.txt"
if(!$proc.WaitForExit(15000)){throw "Timeout"}
$str=Get-Content "$Stage\results-dom.txt" -Raw -Encoding utf8
[regex]::Match($str,'<title>([^<]+)</title>').Value
if($str -notmatch "<title>PASSED-$count</title>"){throw 'Layout test failed'}
