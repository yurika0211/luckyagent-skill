Add-Type -TypeDefinition (Get-Content -Raw '\\wsl.localhost\Ubuntu\tmp\memstr2.cs')
foreach($p in (Get-Process QQ).Id){ [MemStr2]::Dump($p, "C:\Users\Administrator\AppData\Local\Temp\qmem\k16_$p.txt"); Write-Output "done $p" }
