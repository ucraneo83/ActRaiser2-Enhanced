<# Launch check of the finished Windows package on this PC (user's rule, 2026-12-30). Not a play test. Needs a ticket (5 minutes).
     pwsh -File tools\launch_windows.ps1 -Package release\ActRaiser2-Windows.zip -Rom <your ROM or its zip> -Out <new folder>
   Unpacks the package as it is, opens it twice without sound: the start window, then the game with the ROM. Each must stay up and
   draw something; only the process started here is ended. What counts is the window as it stands on the screen
   (start-screen.png, game-screen.png): it is put on top and only its own inner rectangle is copied. The program's own
   picture (start.png, game.png) can be right while the window is black: with SDL 2's Direct3D 9 on this PC, found by the
   Gargoyle's Quest port. -Driver direct3d11 (or opengl, direct3d, direct3d12, software) sets the game's way of drawing. If Windows asks something (Defender,
   SmartScreen, firewall), this script does not answer: look at the message and report it. #>
param([Parameter(Mandatory)][string]$Package, [Parameter(Mandatory)][string]$Rom, [Parameter(Mandatory)][string]$Out, [int]$Seconds = 14, [string]$Driver = '', [switch]$Pages)
$ErrorActionPreference = 'Stop'
if (Test-Path $Out) { throw "exists: $Out" }
$Package = (Resolve-Path $Package).ProviderPath; $Rom = (Resolve-Path $Rom).ProviderPath
$Out = (New-Item -ItemType Directory $Out).FullName
Expand-Archive $Package "$Out\p"
$exe = (Get-ChildItem "$Out\p" -Recurse -Filter *.exe | Select-Object -First 1).FullName
Add-Type -AssemblyName System.Drawing
Add-Type @'
using System; using System.Runtime.InteropServices;
public static class Win {
  [StructLayout(LayoutKind.Sequential)] public struct R { public int L, T, Rt, B; }
  [StructLayout(LayoutKind.Sequential)] public struct P { public int X, Y; }
  [DllImport("user32.dll")] public static extern bool SetProcessDpiAwarenessContext(IntPtr c);
  [DllImport("user32.dll")] public static extern IntPtr SetThreadDpiAwarenessContext(IntPtr c);
  [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr h, out R r);
  [DllImport("user32.dll")] public static extern bool ClientToScreen(IntPtr h, ref P p);
  [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h, IntPtr after, int x, int y, int w, int c, uint f);
}
'@
function Copy-Window($h, $to) {                          # the inside of this one window as it stands on the screen
    [void][Win]::SetThreadDpiAwarenessContext([IntPtr](-4))
    [void][Win]::SetWindowPos($h, [IntPtr](-1), 0, 0, 0, 0, 0x41)          # on top, at the upper left; not resized
    Start-Sleep -Milliseconds 1200
    $r = New-Object Win+R; $o = New-Object Win+P
    [void][Win]::GetClientRect($h, [ref]$r); [void][Win]::ClientToScreen($h, [ref]$o)
    # Only the upper left part, with the window at the upper left of the screen: that keeps clear of whatever else the desktop
    # may show on top, at the lower right.
    $m = New-Object Drawing.Bitmap ([Math]::Min($r.Rt, 1000)), ([Math]::Min($r.B, 520)); $g = [Drawing.Graphics]::FromImage($m)
    $g.CopyFromScreen($o.X, $o.Y, 0, 0, $m.Size); $g.Dispose(); $m.Save($to); $m.Dispose()
}
function Save-Ppm($from, $to) {                          # one of the program's own pictures as a PNG
    $b = [IO.File]::ReadAllBytes($from); $s = -split [Text.Encoding]::ASCII.GetString($b, 0, 20); $w = [int]$s[1]; $h = [int]$s[2]; $o = $b.Length - $w * $h * 3
    $line = New-Object byte[] ($w * 3); $m = New-Object Drawing.Bitmap $w, $h, ([Drawing.Imaging.PixelFormat]::Format24bppRgb)
    $d = $m.LockBits((New-Object Drawing.Rectangle 0, 0, $w, $h), 'WriteOnly', $m.PixelFormat)
    for ($i = $o; $i -lt $b.Length; $i += 3) { $x = $b[$i]; $b[$i] = $b[$i + 2]; $b[$i + 2] = $x }          # red and blue the other way round
    for ($y = 0; $y -lt $h; $y++) { [Runtime.InteropServices.Marshal]::Copy($b, $o + $y * $w * 3, [IntPtr]::Add($d.Scan0, $y * $d.Stride), $line.Length) }
    $m.UnlockBits($d); $m.Save($to); $m.Dispose()
}
function Get-Colours($file) {
    $m = New-Object Drawing.Bitmap $file; $c = @{}
    for ($y = 0; $y -lt $m.Height; $y += 7) { for ($x = 0; $x -lt $m.Width; $x += 7) { $c[$m.GetPixel($x, $y).ToArgb()] = 1 } }
    $m.Dispose(); $c.Count
}
$env:SDL_AUDIODRIVER = 'dummy'
if ($Driver) { Set-Content (Join-Path (Split-Path $exe) 'config.ini') "[Graphics]`nRenderer = $Driver" }
$ok = $true
# With nobody at this PC Windows shows 4 pictures a second, and the start screen would wait for each: so without that wait here.
foreach ($run in @(@('start', @('--launcher')), @('game', @('--rom', "`"$Rom`"", '--no-launcher')))) {
    $name = $run[0]
    if ($name -eq 'start') { $env:SDL_RENDER_VSYNC = '0'; $env:START_SHOTS = $Out; $env:START_SCRIPT = ('.' * 30) + 'w' + ('.' * 2000) }
    else { $env:SNESRECOMP_SCREENSHOT = "$Out\game.ppm"; $env:SNESRECOMP_SCREENSHOT_FRAME = '640' }   # in the opening, not between scenes
    $p = Start-Process $exe -ArgumentList $run[1] -WorkingDirectory (Split-Path $exe) -PassThru
    Remove-Item Env:SDL_RENDER_VSYNC, Env:START_SHOTS, Env:START_SCRIPT, Env:SNESRECOMP_SCREENSHOT, Env:SNESRECOMP_SCREENSHOT_FRAME -ErrorAction Ignore
    Start-Sleep $Seconds
    $p.Refresh(); $few = if ($name -eq 'start') { 8 } else { 20 }          # the start screen is drawn with a dozen colours
    if ($p.HasExited) { "${name}: ENDED BY ITSELF, exit code $($p.ExitCode)"; $ok = $false; continue }
    if ($name -eq 'start' -and (Test-Path "$Out\window_00.ppm")) { Save-Ppm "$Out\window_00.ppm" "$Out\start.png"; Remove-Item "$Out\window_00.ppm" }
    if (Test-Path "$Out\game.ppm") { Save-Ppm "$Out\game.ppm" "$Out\game.png" }
    $colours = if (Test-Path "$Out\$name.png") { Get-Colours "$Out\$name.png" } else { 0 }
    $window = $p.MainWindowHandle -ne [IntPtr]::Zero
    $shown = 0
    if ($window) { try { Copy-Window $p.MainWindowHandle "$Out\$name-screen.png"; $shown = Get-Colours "$Out\$name-screen.png" } catch { "${name}: the screen could not be copied: $_" } }
    "${name}: up after $Seconds s, window: $window '$($p.MainWindowTitle)', answers: $($p.Responding), $colours colours in its own picture, $shown ON THE SCREEN, memory $([int]($p.WorkingSet64 / 1MB)) MB"
    $ok = $ok -and $window -and $p.Responding -and $colours -gt $few -and $shown -gt $few
    Stop-Process -Id $p.Id                              # only the one started here
    $p.WaitForExit(5000) | Out-Null
}
Remove-Item Env:SDL_AUDIODRIVER -ErrorAction Ignore
# The speed, from the program's own log: a picture can look right and come far too slowly. The console makes 60.1 a second; the start
# costs a little. With nobody at this PC Windows itself may show only 3 or 4 pictures a second: then repeat it before blaming the game.
$log = Get-ChildItem (Join-Path (Split-Path $exe) 'logs') -Filter *.log | Sort-Object LastWriteTime | Select-Object -Last 1 | Get-Content -Raw
$from = [regex]::Match($log, '\+([\d.]+)s\] first frame simulated'); $to = [regex]::Match($log, '\+([\d.]+)s\] screenshot: .* at frame (\d+)')
if ($from.Success -and $to.Success) {
    $speed = [double]::Parse($to.Groups[2].Value) / ([double]::Parse($to.Groups[1].Value, [cultureinfo]::InvariantCulture) - [double]::Parse($from.Groups[1].Value, [cultureinfo]::InvariantCulture))
    'speed: {0:N1} pictures a second' -f $speed; $ok = $ok -and $speed -gt 50
} else { 'speed: NOT MEASURED'; $ok = $false }
if ($Pages) {                                            # every page of the settings, as ui_pictures.py does it: window_NN.ppm and hint.ppm in $Out
    $env:SDL_AUDIODRIVER = 'dummy'; $env:QM_OPEN = '760'; $env:QM_SCRIPT = '..s A..s B D A..s B D A..s B DD A..s D A..s B B D A..s B D A..s A...s'
    $env:SNESRECOMP_DUMP_DIR = $Out; $env:AR2_TEST_HINT = "$Out\hint.ppm"
    $p = Start-Process $exe -ArgumentList '--rom', "`"$Rom`"", '--no-launcher', '--exit-at-frame', '1360' -WorkingDirectory (Split-Path $exe) -PassThru
    if (-not $p.WaitForExit(60000)) { Stop-Process -Id $p.Id; 'pages: did not end'; $ok = $false }
    Remove-Item Env:SDL_AUDIODRIVER, Env:QM_OPEN, Env:QM_SCRIPT, Env:SNESRECOMP_DUMP_DIR, Env:AR2_TEST_HINT -ErrorAction Ignore
    "pages: $(@(Get-ChildItem "$Out\window_*.ppm").Count) of 9, hint: $(Test-Path "$Out\hint.ppm")"
}
if ($ok) { 'OPENS ON WINDOWS (look at start-screen.png and game-screen.png)' } else { 'NOT AS WANTED'; exit 1 }
