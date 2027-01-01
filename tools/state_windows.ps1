# The Windows half of tools/test_state_move.sh: the packed Windows program loads save states made elsewhere, without a window, and plays 300 pictures on. Ticket, seconds.
#   pwsh -File state_windows.ps1 -Package ActRaiser2-Windows.zip -Rom ROM.sfc -States a.state[,b.state] -Out NEW_DIR
# The package is looked at by Defender first, as the player's PC would; if it finds something the test ends there. Only its own process is ever stopped.
param([string]$Package, [string]$Rom, [string[]]$States, [string]$Out)
$ErrorActionPreference = 'Stop'; $States = $States -split ','
New-Item -ItemType Directory $Out | Out-Null; $Out = (Resolve-Path $Out).Path; Copy-Item $Package "$Out\pkg.zip"; Expand-Archive "$Out\pkg.zip" "$Out\app"
$scan = (Get-ChildItem "$env:ProgramData\Microsoft\Windows Defender\Platform\*\MpCmdRun.exe" | Sort-Object FullName | Select-Object -Last 1).FullName
& $scan -Scan -ScanType 3 -File "$Out\app" -DisableRemediation | Select-Object -Last 1; if ($LASTEXITCODE) { throw 'Defender found something in the package: stop' }
Copy-Item $Rom "$Out\rom.sfc"; $exe = (Get-ChildItem "$Out\app" -Recurse -Filter Actraiser2SNESRecomp.exe).FullName
$env:SDL_VIDEODRIVER = 'dummy'; $env:SDL_AUDIODRIVER = 'dummy'; $env:AR2_TEST_STEADY = '1'; $env:SNESRECOMP_INPUT_CLOCK = 'ram:30'; $env:SNESRECOMP_GAME_FRAME_START = '1'
foreach ($s in $States) {
  $n = [IO.Path]::GetFileNameWithoutExtension($s); $o = "$Out\$n"; New-Item -ItemType Directory "$o\data" | Out-Null; Copy-Item $s "$o\in.state"
  Set-Content "$o\data\config.ini" "[Graphics]`nOutputMethod = SDL-Software`n"; Set-Content "$o\data\menu.ini" "aspect=1`ngodmode=0`n"
  $env:SNESRECOMP_RAM_SAVE = "${o}:200"; $env:SNESRECOMP_STATE_SAVE = "${o}:250"; $env:SNESRECOMP_INPUT_CLOCK_LOG = "$o\clock.txt"
  $a = '--rom', "$Out\rom.sfc", '--data-dir', "$o\data", '--config', "$o\data\config.ini", '--load-state', "$o\in.state", '--no-launcher', '--unpaced', '--exit-at-frame', '300',
       '--capture-out', $o, '--capture-size', '256x224', '--capture-every', '50'
  $p = Start-Process -PassThru -NoNewWindow -FilePath $exe -ArgumentList $a -RedirectStandardOutput "$o\out.txt" -RedirectStandardError "$o\run.log"
  if (-not $p.WaitForExit(40000)) { Stop-Process -Id $p.Id; "${n}: stopped after 40 s" } else { "${n}: exit $($p.ExitCode), $((Get-ChildItem $o -Filter wram_*.bin).Count) memory written" }
}
