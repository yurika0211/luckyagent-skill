Add-Type -TypeDefinition (Get-Content -Raw '\\wsl.localhost\Ubuntu\tmp\memstr.cs')
$i=0
foreach($p in (Get-Process QQ).Id){ [MemStr]::Dump($p, "C:\Users\Administrator\AppData\Local\Temp\qmem\str_$p.txt"); Write-Output "done $p"; $i++ }
