<# CHECK FOR UPDATE with the finished Windows program, which replaces itself while it runs: a pretend GitHub on this PC (update_server.py, from Quintet Recomp) offers
   the same package one version higher. No window (SDL's dummy driver). About 30 s:
     pwsh -File tools\update_windows.ps1 -Package release\ActRaiser2-Windows.zip -Rom ROM -Out NEW_DIR #>
param([Parameter(Mandatory)][string]$Package, [Parameter(Mandatory)][string]$Rom, [Parameter(Mandatory)][string]$Out)
$ErrorActionPreference = 'Stop'; if (Test-Path $Out) { throw "exists: $Out" }
$Package = (Resolve-Path $Package).ProviderPath; $Rom = (Resolve-Path $Rom).ProviderPath; $Out = (New-Item -ItemType Directory $Out).FullName; $exe = 'Actraiser2SNESRecomp.exe'
Expand-Archive $Package "$Out\p"; $d = (Get-ChildItem "$Out\p" -Directory)[0].FullName; Copy-Item $Rom "$d\ActRaiser 2 (USA).sfc"
New-Item -ItemType Directory "$d\saves", "$Out\shots" | Out-Null; Set-Content "$d\saves\mine.sav" 'mine' -NoNewline; Set-Content "$d\menu.ini" "fps=1`n" -NoNewline
$port = 8731; $server = Start-Process py -ArgumentList '-3.12', "`"$PSScriptRoot\update_server.py`"", "`"$Package`"", $exe, $port, 60 -PassThru -NoNewWindow -RedirectStandardOutput "$Out\server.txt"
Start-Sleep 3; $w = '.' * 16; $was = (Get-FileHash "$d\$exe").Hash; $keep = 'saves\mine.sav', 'menu.ini', 'ActRaiser 2 (USA).sfc'; $before = $keep | ForEach-Object { (Get-FileHash "$d\$_").Hash }
$env:SDL_VIDEODRIVER = 'dummy'; $env:SDL_AUDIODRIVER = 'dummy'; $env:SDL_RENDER_DRIVER = 'software'; $env:START_SCRIPT = "..sDDDA${w}sA$($w * 3)sA$w"; $env:START_SHOTS = "$Out\shots"; $env:UPDATE_TEST_SERVER = "http://127.0.0.1:$port"
try { $p = Start-Process "$d\$exe" -WorkingDirectory $d -PassThru; $null = $p.WaitForExit(40000); if (-not $p.HasExited) { 'first program: still there'; $p.Kill() } }
finally { Remove-Item Env:SDL_VIDEODRIVER, Env:SDL_AUDIODRIVER, Env:SDL_RENDER_DRIVER, Env:START_SCRIPT, Env:START_SHOTS, Env:UPDATE_TEST_SERVER -ErrorAction Ignore }
Start-Sleep 12; $new = Get-Process | Where-Object { $_.Path -eq "$d\$exe" }; $ran = @($new).Count; $new | Stop-Process -Force; if (-not $server.HasExited) { $server.Kill($true) }
$after = $keep | ForEach-Object { (Get-FileHash "$d\$_").Hash }; $bytes = [Text.Encoding]::Latin1.GetString([IO.File]::ReadAllBytes("$d\$exe")); $want = ((Get-Content "$Out\server.txt")[0] -split '-> ')[1]
$ok = (Get-FileHash "$d\$exe").Hash -ne $was -and $bytes.Contains("`0$want`0") -and -not (Compare-Object $before $after) -and -not (Get-ChildItem $d -Filter 'update.pack*')
"$(Get-Content "$Out\server.txt"): replaced and the player's files kept: $ok; the new program was running at the end: $ran; pictures: $((Get-ChildItem "$Out\shots").Count)"
# The old program may still be closing when the new one tidies up; then the next start does it (update.c, Clear; found by ActRaiser 1). Nothing may stay for good.
$env:SDL_VIDEODRIVER = 'dummy'; $env:SDL_AUDIODRIVER = 'dummy'; $env:SDL_RENDER_DRIVER = 'software'; $env:START_SCRIPT = '....DDDDA'
try { $p = Start-Process "$d\$exe" -WorkingDirectory $d -PassThru; if (-not $p.WaitForExit(15000)) { 'next start: did not end'; $p.Kill(); $ok = $false } }
finally { Remove-Item Env:SDL_VIDEODRIVER, Env:SDL_AUDIODRIVER, Env:SDL_RENDER_DRIVER, Env:START_SCRIPT -ErrorAction Ignore }
$left = @(Get-ChildItem $d -Filter 'update*'); "left over after the next start: $($left.Name -join ' ')"; if ($left.Count) { $ok = $false }
if (-not $ok) { exit 1 }
