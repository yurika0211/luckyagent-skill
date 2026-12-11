param([string]$pattern='HMAC_SHA1')
Add-Type -TypeDefinition (Get-Content -Raw '\\wsl.localhost\Ubuntu\tmp\memscan.cs')
$dir='C:\Users\Administrator\AppData\Local\Temp\qmem2'
New-Item -ItemType Directory -Force -Path $dir | Out-Null
$pat=[Text.Encoding]::ASCII.GetBytes($pattern)
foreach($p in (Get-Process QQ).Id){
  $h=[MemScan]::Handle($p); if($h -eq [IntPtr]::Zero){continue}
  $scanned=[long]0
  $hits=[MemScan]::Scan($h,$pat,[ref]$scanned)
  Write-Output "pid $p hits=$($hits.Count)"
  $n=0
  foreach($a in $hits){
    $ctx=[MemScan]::Read($h,[Math]::Max([long]0,([long]$a-4096)),8192)
    if($ctx -ne $null){ [IO.File]::WriteAllBytes("$dir\c_${p}_$n.bin",$ctx); Write-Output "  hit $n at $a" }
    $n++; if($n -ge 60){break}
  }
  [MemScan]::Close($h)
}
