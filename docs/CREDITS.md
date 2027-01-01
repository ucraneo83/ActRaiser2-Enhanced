# Credits: where everything comes from

This project stands on other people's work.

| Part | What it does | Licence |
|---|---|---|
| [snesrecomp](https://github.com/RetroPortingToolKit/snesrecomp) by its authors (RetroPortingToolKit, Matthew Stanley) | the framework that runs the game, and the project scaffold | PolyForm Noncommercial 1.0.0; its own sources are listed in `THIRD_PARTY_ATTRIBUTION` |
| [recomp-ui](https://github.com/mstan/recomp-ui) by Matthew Stanley | the flash filter behind "Reduced flashing", and parts of the host; its start window is still inside but no longer opens | MIT; carries Dear ImGui, stb and tinyfiledialogs with their own licences |
| [SDL 2](https://www.libsdl.org) | picture, sound, controllers | zlib |
| Lato, Noto Sans Symbols 2, OpenMoji, Noto Color Emoji | fonts and flag pictures of that start window | SIL OFL 1.1 (Lato, both Noto), CC BY-SA 4.0 (OpenMoji); the texts are in each package's `licenses` folder |
| Start screen, settings menu, flicker detector, even pixels at any screen size (`sharp_scale.h`), glibc header, build method, reading a ROM out of a zip, export and import of saves, fast forward, the MENU button on touch screens, the check whether OpenGL reaches the window (`gl_show.h`), other drives in the ROM list, an exit that never waits for the messages' pipe (`end_guard.h`) | from the Quintet Enhanced Recomp project; the menu grew out of soulblazerecomp's by [NineKain](https://github.com/NineKain/soulblazerecomp) | PolyForm Noncommercial 1.0.0 |
| Going on after Android closed the app when the ROM is a zip; fast forward fitted to this host; faults found in the common part | from the ActRaiser 1 recomp of the same maintainer | PolyForm Noncommercial 1.0.0 |
| The settings menu drawn between the touch buttons on shorter screens | from the Demon's Crest recomp of the same maintainer | MIT |
| How the menu and the flash filter are connected, the menu's controller fixes (Select + Start, L2 and R2), Android's false controllers | from the U.N. Squadron recomp of the same maintainer | PolyForm Noncommercial 1.0.0 |

## AI disclosure

What this project adds was written with Claude, an AI model from Anthropic, under the maintainer's supervision.

ActRaiser 2 belongs to its rights holders (Enix, Quintet). No claim is made over the game or its data.
