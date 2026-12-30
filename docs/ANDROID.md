# Android APK: assessment and plan

Rule (user, 2026-12-29): recomps and ports also ship an Android APK, without the ROM or any game data.
**Practical for this project.** Written on 2026-12-29. **Build 3
(APK CRC32 89E06265) is built, signed and checked by file, but it has never been started on any Android device.**
The program in it is build 2's plus the Android part; there is no Windows or Steam Deck build 3 yet.

## What is already there

- snesrecomp (`eab7bcb`) has an Android path: `android_host.c` (touch buttons, pause, quit, save slot),
  `android_present.c`, the data folder from `SNESRECOMP_DATA_DIR`, and SDL's own renderer instead of desktop OpenGL.
- recomp-ui (`d83b79f`) has the launcher on OpenGL ES 2, held in landscape, and a hook for Android's file picker.
- `src/main.c` already names its entry point the way SDL's Android activity expects.
- On this PC (WSL): Android SDK 34, NDK 27.3, build tools, JDK, Gradle 8.7 with the Android plugin in its cache, and
  the SDL2 2.32.10 source (`~/android/src`, shared: `build_android.sh` works on a copy).
- Our program runs the ROM through the interpreter, so no recompiled game code exists that could end up in the APK.

## What we wrote

- `port/android/`: the app. `ActRaiser2Activity.java` unpacks the launcher's files, copies the ROM the player chooses into
  the app's own folder and starts the program; `TouchPad.java` draws SNES buttons on the screen while no controller is
  connected. The phone's Back button opens the settings menu. The app asks for no permissions.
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
| 3 | Choose the ROM with Android's file picker; copy it into private storage; same identity check as on PC | a wrong file is refused, the right one starts |
| 4 | Into the background: pause, silence, save battery RAM and a state; continue on return, also after Android closed the app | tested by script in an emulator, or stated as not tested |
| 5 | Controller works at once and can be remapped; on-screen buttons for phones without one | both reach every menu |
| 6 | GOD MODE and reduced flashing in GAME OPTIONS, off by default; correct picture shape | same menu as on PC |
| 7 | Signed APK with a fixed name; `rombytes`-style search for pieces of the ROM; README and TESTING lines | nothing found; docs say it has not been run on a real device |

## Risks

- **Speed.** The interpreter ran at 137 to 172 pictures a second on this PC's one core; a slower phone may miss 60.
  Only the user's phone can tell.
- The APK is signed with one key for all the user's projects (user, 2026-12-29), through a script outside the repository.
  The key must be kept: an app signed with another one cannot update this one, and uninstalling loses the saves.
- The launcher's restart does nothing on Android, so anything that relies on it needs another way.
- No Android emulator is installed here, so without one the first real start will be on the user's phone.
