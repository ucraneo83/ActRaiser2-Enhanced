# Android APK: assessment and plan

Rule (user, 2026-12-29): recomps and ports also ship an Android APK, without the ROM or any game data.
**Practical for this project.** Written on 2026-12-29, last changed on 2026-12-31. The maintainer has played it on a real
Android phone: build 9 on 2026-12-30 (good speed, controller works) and again on 2026-12-31 (build not noted, no faults
mentioned). Builds 12 to 18 and v0.19.4 were also run in the Android 14 emulator (`tools/test_android.sh`). In builds up to 8, God mode can make the game crash. Builds 1 to 7 lack the licence texts of the launcher's fonts and of Dear ImGui.
Since build 16, held sideways on 16:9 and tablet shapes: the settings menu is drawn at 2/3 between the buttons; tapping its lines works. On a tablet (4:3) the cross still lies over the
lower left corner of the menu, over the word BACK on the PICTURE page: a finger beside the cross on that line works (seen with build 17), and B leads back.
Build 3 is withdrawn: see "Controllers".

## What is already there

- snesrecomp (`eab7bcb`) has an Android path: `android_host.c` (touch buttons, pause, quit, save slot),
  `android_present.c`, the data folder from `SNESRECOMP_DATA_DIR`, and SDL's own renderer instead of desktop OpenGL.
- recomp-ui (`d83b79f`) has the launcher on OpenGL ES 2, held in landscape, and a hook for Android's file picker.
- `src/main.c` already names its entry point the way SDL's Android activity expects.
- On this PC (WSL): Android SDK 34, NDK 27.3, build tools, JDK, Gradle 8.7 with the Android plugin in its cache, and
  the SDL2 2.32.10 source (`~/android/src`, shared: `build_android.sh` works on a copy).
- The Android emulator (Android 14, x86_64), shared by all projects: `tools/emulator.sh`. The emulator gets a second APK, built
  from the same source for x86_64; the one handed out holds the program for phones (arm64) only and is checked by file.
- Our program runs the ROM through the interpreter, so no recompiled game code exists that could end up in the APK.

## What we wrote

- `port/android/`: the app. `ActRaiser2Activity.java` unpacks the program's files, copies the file the player chooses into
  the app's own folder, where the start screen checks it, and starts the program; `TouchPad.java` draws SNES buttons on the screen while no controller is
  connected. The phone's Back button opens the settings menu. Two permissions since v0.20.0, both only for CHECK FOR UPDATE: internet, and asking the phone's installer.
- `port/src/android_glue.c`: file picker, buttons, and the state kept while the app is in the background
  (`background.state`, loaded once at the next start if Android closed the app). The program's messages go to
  `Android/data/app.actraiser2.enhanced/files/log.txt`.
- `tools/build_android.sh BUILD_NUMBER [ABI ...]`: compiles the program, packs, signs and checks the APK, offline. The check
  (`tools/check_apk.py`) looks for ROM pieces, saves and personal names, and that nothing needed is missing.
- Android 9 or newer: the framework's launcher code uses a system call that older versions lack.

## Steps

| # | Step | Done when |
|---|---|---|
| 1 | Compile the program as `libmain.so` for arm64 (phones) and x86_64 (emulator), with SDL2 | links without errors |
| 2 | App: data folder in the app's private storage; launcher pictures, fonts and mods unpacked from the APK at first start | the launcher opens |
| 3 | Choose the ROM with Android's file picker, as it is or **inside a zip file** (user, 2026-12-29: "All android apks shpuld support zip files like quintet"), found by checksum; copy it into private storage | a wrong file is refused, the right one starts. In the app from build 5; since build 14 the shared start screen looks into the file (`tools/test_rom_zip.sh`, `tools/test_start_screen.sh`) |
| 4 | Into the background: pause, silence, save battery RAM and a state; continue on return, also after Android closed the app | tested by script in an emulator, or stated as not tested |
| 5 | Controller works at once, in the game and in the menus; all 12 game buttons can be remapped (CONTROLS), saved at once. **Required** (user, 2026-12-29); on-screen buttons are an extra | see "Controllers" |
| 6 | GOD MODE and reduced flashing in GAME OPTIONS, off by default; correct picture shape | same menu as on PC |
| 7 | Signed APK with a fixed name; `rombytes`-style search for pieces of the ROM; README and TESTING lines | nothing found; docs say it has not been run on a real device |

## Controllers

Tested in the Steam Deck program with a simulated controller (`tools/test_controller.py`, 10 of 10 checks, 2026-12-30); Android
shares its menu and input code. The 12 default buttons reach the game; Select + Start held opens the settings; the d-pad and
A walk through them; a game button can be moved to R2 and stays there after a new start; a controller that SDL counts as the
second plays; two at once both play; the menu's dead zone counts. Those three fail on the programs before their fixes. New in build 8: holding right turns a
switch once (seven times in a second and a half before); reduced flashing and its strength are kept after a new start; a full disk leaves a
settings file as it was (`port/src/safe_file.h`; the first two faults were found by U.N. Squadron, the launcher's files by
Quintet, Demon's Crest and Cybernator).
Not tested: a real controller, and what concerns only Android in the list below. That was found by reading the code, here and
in the U.N. Squadron, Cybernator, Gargoyle's Quest and Quintet ports. Build 7 is the first with all of these fixes.

- SDL lists the phone's motion sensor as a joystick, first of all: switched off.
- Fingerprint readers and remotes can appear as a controller with a cross and one button: they lose the seat to a real one.
- SDL counts a real controller as player 2 when such a device came first, and this game has one player. The simulated
  controller showed that fault in the program up to build 5. Build 6 closed seat 2, which shuts out a second controller, for
  example one beside a handheld's own buttons. From build 7 on both seats play player 1, on every platform.
- The menu's dead zone for the stick lost to the one the host saves with its other settings (from build 7 on it counts).
- The launcher ties player 1 to one device or to the keyboard: on Android every controller may play.
- SDL's own USB driver registers a receiver in a way that ends the app at the start on Android 14: registered properly,
  driver switched off. The app is marked as made for Android 14 (targetSdk 34): Google Play Protect blocks older ones.
- Controllers without clickable sticks could not open the settings: Select + Start held for a second does. L2 and R2 can be
  chosen as buttons. A touch in the page for keyboard keys no longer overwrites a key.

## Risks

- **Speed.** The interpreter ran at 137 to 172 pictures a second on this PC's one core; a slower phone may miss 60.
  Only the user's phone can tell.
- The APK is signed with one key for all the user's projects (user, 2026-12-29), through a script outside the repository.
  The key must be kept: an app signed with another one cannot update this one, and uninstalling loses the saves.
- The launcher's restart does nothing on Android, so anything that relies on it needs another way.
- The emulator takes about 2 GB of the PC's memory. On 2026-12-30 it started and the app was installed, but free memory fell from 2.7 to
  0.7 GB and WSL stopped answering, so it was closed before the app was started. It needs a quiet PC. Its image has no file
  picker, so choosing the ROM can only be tried on a phone.
- `tools/test_android.sh` starts the app in the emulator and touches its buttons. The emulator image `aosp_atd` has
  `debug.hwui.drawing_enabled=0`: what an app draws itself is not to be seen until that is set to 1 (before the app starts).
  It found that MENU, touched a little longer, closed the settings and opened them again (corrected in build 12).
