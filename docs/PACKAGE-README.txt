ACTRAISER 2 ENHANCED - PC AND STEAM DECK PORT
=============================================

Builds (CRC32 of the program)
  Build @BUILD@, @DATE@: Windows @WIN@, Steam Deck @DECK@
    First test build.

WHAT YOU NEED
  Your own ROM: ActRaiser 2 (USA).sfc, 1.5 MB, CRC32 4901F718.
  Any other version is refused. No part of the game is in this package.

STEAM DECK
  1. In Desktop Mode, unpack ActRaiser2-SteamDeck.tar.gz into your home folder.
  2. Put the ROM in the same folder.
  3. Start Actraiser2SNESRecomp once and choose the ROM in the start window.
  4. In Steam: Games > Add a Non-Steam Game > Browse, and choose the program.
     Do not turn on Proton: this is a Linux program.
  5. Play it from Gaming Mode.

WINDOWS
  Unpack the zip, start Actraiser2SNESRecomp.exe and choose the ROM. Windows may
  warn about an unknown program.
  NOBODY HAS PLAYED THE WINDOWS BUILD YET. It was only run by script, without a
  window, on one Windows 11 PC. The maintainer tests on a Steam Deck.

CONTROLS
  Settings menu: Select + L3, or Esc or Insert. The game pauses behind it.
  Save states: Select + R. Rewind: Select + R3.
  Controller: same places as on the Super Nintendo. In the stages A and B jump,
  X and Y attack.
  Keyboard: arrows, Z = B, X = A, A = Y, S = X, C = L, V = R, Enter = Start,
  right Shift = Select. Tab fast forward, Alt+Enter full screen.
  Buttons and keys can be changed in the menu under CONTROLS.

SAVING
  The game itself only gives passwords. Use save states to save anywhere. They are
  kept in the program's folder; keep that folder when you change to a new build.

REDUCED FLASHING
  Settings menu > ACCESSIBILITY, or the Mods page of the start window. Off by
  default. It softens sudden flashes of the whole screen; during one, the
  picture can trail for a few frames. It lowers the risk but is no guarantee
  for people with photosensitive epilepsy. Small flashes stay. While it is on,
  the map and title are drawn as on the console, without the sharper Mode 7.

CHECKED (by script, without a window, not on a Steam Deck)
  Opening, title, map and part of the first stage: Windows and Linux programs
  give the same pictures and sound. Settings menu: all pages, and the flashing
  choice is kept for the next start. Start window: drawn, finds the ROM.
  Reduced flashing on these routes: at Standard, the only visible change is a cut
  to black before the stage, which fades for about 0.2 seconds.

NOT CHECKED YET
  A real screen, a real controller, how it sounds, speed on the Steam Deck, sleep
  and wake, bosses, magic and every other stage. Not compared with an emulator.

CREDITS AND LICENCE
  Built on snesrecomp and recomp-ui by their authors; SDL 2 by its authors. The
  settings menu comes from the Quintet Enhanced Recomp project; it grew out of
  Soul Blazer's by NineKain (PolyForm Noncommercial 1.0.0). All credits:
  licenses/CREDITS.txt.
  What this project adds was built with Claude, from Anthropic, under the
  maintainer's supervision. Licence: PolyForm Noncommercial 1.0.0.
  ActRaiser 2 belongs to its rights holders. No claim is made over the game.
