ACTRAISER 2 - PC AND STEAM DECK PORT
=============================================

Builds (CRC32 of the program)
  @VERSION@, @DATE@: Windows @WIN@, Steam Deck @DECK@
    Widescreen: enemies at the sides are awake now. They act, hit and can be hit
    wherever you see them; before, they stood still until they reached the old 4:3
    picture. So a wide picture can be a little harder. 4:3 ORIGINAL plays exactly
    as before.
    SHAPE: two shapes now, 4:3 ORIGINAL and 16:9; AUTO takes the one that fills
    more of your screen. On a Steam Deck that is 16:9 with a thin black bar above
    and below. 16:10 is gone; whoever had chosen it gets 16:9.
    Things that fall or fly in no longer appear in the middle of the wide picture's
    sides; they come from its edge or spread over its whole width.
    CHOOSE ROM on a Steam Deck: the first choice is where to look, and a memory
    card is called SD CARD. The installer says which entry in Steam is the old one.
    PICTURE > HD MODE 7 is off at first now: the turning world map is the console's
    own. Whoever wants the finer one switches it on, from the next start on.
  v0.20.1, 2027-01-01: Windows 0593DC73, Steam Deck 8B8238B3
    Corrected: on a screen that takes fewer than 60 pictures a second (a Steam Deck
    with its frame limit at 40, a 50 Hz television) the whole game ran slower and
    the sound crackled. Now the game keeps its speed, and pictures are left out.
    Corrected: messages on the SAVE STATES page lay on each other.
    The start screen no longer flashes black when the program opens.
  v0.20.0, 2027-01-01: Windows 3A9368B7, Steam Deck 5254B34A
    No more slowdown: where the console could not finish its work in time, the
    game stood still for moments (the intro, Industen, Death Field). PICTURE >
    SLOWDOWN: ORIGINAL brings that back.
    CONTINUE on the start screen goes on exactly where you left off. The place is
    kept when you leave, and about once a minute while you play. It fits only the same
    version: after an update use a save state. SAVE STATES > CONTINUE switches it off.
    CLEARER SOUND, off at first: less muffled than the original.
    CHECK FOR UPDATE on the start screen asks GitHub for the latest version, only
    when you press it, shows what is new, and after UPDATE NOW downloads it, checks
    it and goes on as the new version. Saves, settings and the ROM stay.
    Steam Deck: an installer puts the game into your Games folder and into Steam
    (see STEAM DECK below). The start screen names the MENU button there.
    The choice which button means OK is now only in CONTROLS > MENU ACCEPTS.
  v0.19.4, 2027-01-01: Windows 0099AC6F, Steam Deck 6D9C9CA4
    FAST FORWARD: the button R2 (CONTROLS > CONTROLLER chooses another; on the
    keyboard Tab) switches it on and off, or works while held. CONTROLS > FAST
    SPEED: 2X, 3X, 4X or MAXIMUM, as far as the device can go. A small sign shows
    while it is on; it is off after a start, a reset or a loaded state. Flashes
    come faster then: REDUCED FLASHING works at every speed.
    On a Steam Deck in Gaming Mode the program fills the screen by itself.
    A round MENU button at the top left on a Steam Deck and on PCs with a touch
    screen opens and closes the settings. CONTROLS > MENU BUTTON hides it; a tap
    on its place shows it again for some seconds.
    CHOOSE ROM, two new lines above the folders: OTHER DRIVES leads to the home
    folder, memory cards, sticks and disks by their names, and the whole
    computer (Windows: the drive letters); UP ONE FOLDER. Both in a colour of
    their own since v0.19.1; v0.19.0 was given out for the Steam Deck only.
    Corrected in v0.19.4: closed through Steam, the game could wait for ever for
    somebody to read its messages, and the Steam Deck stood still.
    Corrected in v0.19.3, after play on a Steam Deck: PAUSE and START stand in the
    middle of a wide picture; the sign of fast forward is whole on the map;
    insects no longer vanish in full view at the sides, they fly away; the empty
    line at the bottom of the stages (often brown) is filled; asked to close, for
    instance by Steam, the program is gone within five seconds even if it hangs.
    The app is now simply called ActRaiser 2. File names, saves and settings stay.
    PICTURE > HD MODE 7, on at first: the turning world map with more dots than the
    console draws, with RENDERER on AUTO or OPENGL. It is switched from the next
    start on. OFF: the console's own map.
    PICTURE > RENDERER: how the picture gets to the screen, from the next start
    on. AUTO is right for nearly everybody.
    CONTROLS > RUN-AHEAD, 1 to 3: a button shows its effect sooner, for more work
    of the processor. Off at first.
  (Versions were called builds before: build 18 is v0.18.0.)
  v0.18.0, 2026-12-31: Windows FBE86CCF, Steam Deck C6FB94F1
    EXPORT / IMPORT SAVES, a new line of the start screen: all save states, or
    those you tick, go into one zip in your folder Downloads, and come back from
    a zip or a single file. Before a state is replaced the program asks; the old
    one stays beside it as .before. (The game has passwords and no battery save,
    so there is no .srm.) The message how to open the menu goes when the menu opens.
    Corrected: in the wide picture parts of an enemy (the hands of the goblins in
    the first stage) vanished for a moment as it came into the original picture.
    All bosses, the sound and the flashes were compared with an emulator by
    script: no difference found. See CHECKED below.
  v0.17.0, 2026-12-31: Windows CA812EF6, Steam Deck 011D92DF
    WIDESCREEN, a new page of the settings menu: a really wider view in the
    stages, not a stretched one. It is on from the start: AUTO takes your screen's
    shape, 16:9 at most. 4:3 ORIGINAL, 16:9 or 16:10 can be chosen there and the
    choice is kept. At the end of a room the view stops there and
    shows more on the other side. The game itself plays the same in every shape:
    enemies at the sides stand still until they come into the original picture. The map, title, passwords, rooms one
    screen wide, the last fight in the Palace and the last two in Death Heim keep
    the original shape. Changing the shape with the menu open: new sides are
    black until the menu closes.
  v0.16.0, 2026-12-31: Windows F90EB55E, Steam Deck C3CA649D
    God mode: after falling into a pit twice within two seconds the hero fell for
    ever (versions v0.2.0 to v0.15.0). Corrected. Every start says when God mode is on.
    PICTURE > SPRITE LIMIT is REMOVED at first again: sprites do not flicker as
    they did on the console. If you chose ORIGINAL before, choose it once more;
    from now on the choice is kept.
    The whole game has been played through by script; see CHECKED below.
  v0.15.0, 2026-12-30: Windows 68E329F8, Steam Deck D8FE5DA9
    PICTURE > SPRITE LIMIT is now ORIGINAL at first: sprites can flicker as on
    the console. REMOVED stops that. Before, this choice was forgotten at every
    start; now it is kept. Everything else is for Android only.
  v0.14.0, 2026-12-30: Windows 156AE5F7, Steam Deck 37A6078A
    A new start screen of our own, the same on Windows, Steam Deck and Android:
    PLAY, CHOOSE ROM, EXIT GAME, skip it next time, and which button means OK.
    PICTURE > START SCREEN in the settings menu brings it back. The lines of the
    settings menu can be clicked or tapped.
  v0.13.0, 2026-12-30: Windows 2EB6B986, Steam Deck E33BC221
    New setting in GAME OPTIONS, off by default: SMOOTH CROUCH SLASH. In the
    original game the hero stands up for one frame after a slash made while
    crouching; with the setting he is shown crouching there. Only the picture
    changes, not the game. Left stick: a direction holds until the stick has
    clearly left it, so a trembling thumb no longer makes it jump.
    SAVE STATES is now a page of the settings menu, with picture and date; chosen
    with a controller it closed again at once before. Select + R opens it too.
    CONTROLS > MENU ACCEPTS: which button means OK in menus, A/Cross (as before)
    or B/Circle; the other one goes back. The buttons in the game do not change.
    The start window shows our own mark and controller drawing.
  v0.12.0, 2026-12-30: Windows B0C4D4A2, Steam Deck 2AF4868D
    Windows: on PCs with an old graphics driver the start window and the game
    stayed black. Corrected: seen on the screen of such a PC (Windows 11).
    Steam Deck: as v0.11.0.
  v0.11.0, 2026-12-30: Windows 57B81E91, Steam Deck 13212779
    In the settings menu one push of the stick moves one line; before, it could
    jump several. The start window has an EXIT button.
  v0.10.0, 2026-12-30: Windows 9B2E571D, Steam Deck 21D60CBD
    The ROM may stay inside a zip. The start window shows a drawn cartridge.
    The picture's pixels are all equally large at every screen size: before,
    some columns and lines were wider than others and shimmered in motion.
    Every start shows how to open the menu: hold Select + Start.
  v0.9.0, 2026-12-30: Windows 571CD86E, Steam Deck 5D979155
    God mode: a rescue after a deadly hit could make the game crash some seconds
    later (versions v0.2.0 to v0.8.0). Corrected. Without God mode nothing changes.
  v0.8.0, 2026-12-30: Windows 33A93FCD, Steam Deck 859BA1E2
    Menu: Select + Start held for a second opens it; L2 and R2 can be chosen as
    buttons; the dead zone chosen there counts; holding left or right turns a
    switch once. A second controller also plays the game. Settings files are no
    longer emptied when the disk is full. All licence texts are now included.
    Versions v0.3.0 to v0.7.0 were for Android only.
  v0.2.0, 2026-12-29: Windows ECAAEC73, Steam Deck 7FC88F31
    God mode for test runs, off by default. Everything else as in v0.1.0.
  v0.1.0, 2026-12-29: Windows 44A0861B, Steam Deck 13E0158E
    First test build.

WHAT YOU NEED
  Your own ROM: ActRaiser 2 (USA).sfc, 1.5 MB, CRC32 4901F718.
  It may stay inside a zip: the program finds it there by its checksum.
  Any other version is refused. No part of the game is in this package.

STEAM DECK
  Set the Steam Deck's frame limit to 60 (the minimum): press the ... button,
  Performance.
  1. In Desktop Mode, unpack ActRaiser2-SteamDeck.tar.gz.
  2. Put the ROM into the unpacked folder (or choose it later on the start screen).
  3. Open "Install on Steam Deck" there. It copies the game to Games/ActRaiser2 in
     your home folder and adds it to Steam, under Non-Steam. If there are saves in an
     older copy that Steam knows, it asks whether to take them along.
  4. Play it from Gaming Mode. Do not turn on Proton: this is a Linux program.
  Later versions: CHECK FOR UPDATE on the start screen, or the installer again.
  Without the installer: start Actraiser2SNESRecomp, and in Steam use Games > Add a
  Non-Steam Game.

WINDOWS
  Unpack the zip, start Actraiser2SNESRecomp.exe and choose the ROM. Windows may
  warn about an unknown program.
  Each build is opened and run by script on a Windows 11 PC. The maintainer
  plays on a Steam Deck and a phone.

CONTROLS
  Settings menu: Select + L3, or hold Select + Start for a second, or Esc or
  Insert. The game pauses behind it.
  Save states: Select + R. Rewind: Select + R3.
  Controller: same places as on the Super Nintendo. In the stages A and B jump,
  X and Y attack.
  Keyboard: arrows, Z = B, X = A, A = Y, S = X, C = L, V = R, Enter = Start,
  right Shift = Select. Tab = fast forward, Alt+Enter full screen.
  Buttons and keys can be changed in the menu under CONTROLS.

SAVING
  The game itself only gives passwords. Use save states to save anywhere. They are
  kept in the program's folder; keep that folder when you change to a new build.
  CONTINUE keeps one place more, by itself, in files of its own (saves/continue_*).

GOD MODE (FOR TEST RUNS)
  Settings menu > GAME OPTIONS. Off by default; the choice is kept until you
  change it. Hits throw the hero back but take no health. After spikes, lava or
  a pit he is put back on the last firm ground and blinks for two seconds. The
  clock can reach 00 without harm. While it is off, the game runs as before.

REDUCED FLASHING
  Settings menu > ACCESSIBILITY. Off by default. It softens sudden flashes of the whole screen; during one, the
  picture can trail for a few frames. It lowers the risk but is no guarantee
  for people with photosensitive epilepsy. Small flashes stay. While it is on,
  the map is drawn as on the console, also with HD MODE 7 on.

CHECKED (by script, without a window, not on a Steam Deck)
  The whole game from power-on to the credits, all 14 stages in one go, with God
  mode on, the console's sprite limit and its slowdown: the same as in the Snes9x emulator in
  6,564 of 6,628 compared pictures; the others differ for a moment, most of them
  on the flight over the map. No life lost. Without God mode, against Snes9x on
  the same buttons: a minute of each stage and 48 stretches of the fights with
  all bosses, 596 hits taken and 82 lives lost; the game's memory was the same
  but for a few working bytes at 26 of 7,264 places, and all 4,717 pictures of
  the fights matched. Most bosses were not beaten in these runs. Game over and
  the return to the stage: the same in three stages.
  Widescreen: the whole game at 16:9 and at 16:10, with the same timing as in
  4:3; stretches of all stages at 16:9 with the same game memory and the same
  picture in the shared part; pictures of every room looked at. 4:3 gives the
  same pictures as v0.16.0. Sound of all stage starts and boss fights measured
  against Snes9x: the same loudness and tone. In Gratis, v0.2.0 gave the same pictures on Windows
  and Linux. v0.1.0 on Windows and Linux: same pictures and
  sound in the opening and in part of the first stage. Settings menu: all pages,
  and the choices are kept for the next start. Start screen: finds the ROM, also
  in a zip, and refuses another file.
  Reduced flashing on these routes: at Standard, the only visible change is a cut
  to black before the stage, which fades for about 0.2 seconds. In the whole
  game one thing really flashes: the last enemy turns white at each hit, up to
  6 changes of brightness a second, 1 to 4 with the setting. The map coming
  closer before a stage is not softened.
  Save states go on the same on the other systems: tried between Linux, Windows
  and Android (in its emulator).
  v0.8.0, Steam Deck program: a simulated controller works the game and the
  menu, and changed buttons are kept; stopped for 20 seconds, as in sleep, the
  game goes on with its sound. Both packed programs, from the start to the title
  menu: the same pictures and sound on Windows and Linux.

  SLOWDOWN: the same buttons with ORIGINAL and REMOVED from the start of all 14
  stages: with REMOVED no picture stood still (before: up to one in five), and
  the game's memory was the same but for a few working bytes. Updates were tried
  against a pretend GitHub: broken off, damaged, disk full: nothing was changed.

KNOWN
  SLOWDOWN REMOVED gives the processor more to do in busy moments. On a weak
  device that could not keep up there, choose ORIGINAL.
  OpenGL stays black with some old graphics drivers on Windows; the program then
  shows the picture through Direct3D 11, about a second later. From the next
  start on it takes Direct3D 11 at once; HD MODE 7 is not to be had there.
  RUN-AHEAD together with GOD MODE: for one picture a rescue can show as it was
  before. The game itself is not touched.

NOT COVERED BY THE SCRIPTS
  How it feels and sounds on a real screen, speed and sleep on the Steam Deck
  itself. That is what play notes are for (TESTING.md).

AI DISCLOSURE
  What this project adds was written with Claude, an AI model from Anthropic,
  under the maintainer's supervision.

CREDITS AND LICENCE
  Built on snesrecomp and recomp-ui by their authors; SDL 2 by its authors. The
  settings menu comes from the Quintet Enhanced Recomp project; it grew out of
  Soul Blazer's by NineKain (PolyForm Noncommercial 1.0.0). All credits:
  licenses/CREDITS.txt.
  Licence of what this project adds: PolyForm Noncommercial 1.0.0.
  ActRaiser 2 belongs to its rights holders. No claim is made over the game.
