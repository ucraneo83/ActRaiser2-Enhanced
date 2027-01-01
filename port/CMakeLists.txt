cmake_minimum_required(VERSION 3.20)
project(Actraiser2SNESRecomp C CXX)

set(CMAKE_C_STANDARD 11)

# Release pin for lobby matching. Release builds stamp the VERSION file so two
# peers can prove they are the same build; everything else stamps "dev".
file(READ "${CMAKE_CURRENT_SOURCE_DIR}/VERSION" _GAME_VER_RAW)
string(STRIP "${_GAME_VER_RAW}" GAME_RELEASE_VERSION)
set(SNESRECOMP_BUILD_VERSION "" CACHE STRING
    "Lobby release pin (empty = Release uses VERSION, else dev)")
if(SNESRECOMP_BUILD_VERSION STREQUAL "")
    get_property(_is_multi GLOBAL PROPERTY GENERATOR_IS_MULTI_CONFIG)
    if(_is_multi)
        set(SNESRECOMP_BUILD_VERSION "$<IF:$<CONFIG:Release>,${GAME_RELEASE_VERSION},dev>")
    elseif(CMAKE_BUILD_TYPE STREQUAL "Release")
        set(SNESRECOMP_BUILD_VERSION "${GAME_RELEASE_VERSION}")
    else()
        set(SNESRECOMP_BUILD_VERSION "dev")
    endif()
endif()

set(SNESRECOMP_ROOT "${CMAKE_SOURCE_DIR}/snesrecomp" CACHE PATH
    "Path to the snesrecomp checkout used by this game")
if(NOT EXISTS "${SNESRECOMP_ROOT}/runner/runner.cmake")
    message(FATAL_ERROR
        "snesrecomp submodule missing at ${SNESRECOMP_ROOT}.\n"
        "Run: git submodule update --init --recursive")
endif()
# Mod packages are part of every project, not an option. The launcher's Mods
# page, the .snesmod loader, the trusted-plugin registry and netplay's mod-set
# gate all hang off this one switch; a build without it cannot exchange mods
# with a peer that has them, and the framework says so at every lobby init.
# Must precede the include: runner.cmake reads it to add the loader sources.
set(SNESRECOMP_ENABLE_MODS ON CACHE BOOL
    "Mod package loader + trusted plugins (required for every title)" FORCE)
include(${SNESRECOMP_ROOT}/runner/runner.cmake)

if(ANDROID)
    # SDL2 from source, linked into the program, which is the library that SDL's activity loads (tools/build_android.sh). Linked in,
    # because the drawing takes SDL's own lock, which a separate library does not hand out (src/sharp_scale.h, DrawLock).
    set(SDL_SHARED OFF CACHE BOOL "" FORCE)
    set(SDL_STATIC ON CACHE BOOL "" FORCE)
    set(SDL_STATIC_PIC ON CACHE BOOL "" FORCE)
    set(SDL_TEST OFF CACHE BOOL "" FORCE)
    add_subdirectory("${AR2_SDL2_SOURCE}" "${CMAKE_BINARY_DIR}/SDL2" EXCLUDE_FROM_ALL)
    if(NOT TARGET SDL2::SDL2)
        add_library(SDL2::SDL2 ALIAS SDL2-static)
    endif()
    add_library(Actraiser2SNESRecomp SHARED src/android_glue.c)
    set_target_properties(Actraiser2SNESRecomp PROPERTIES OUTPUT_NAME main)
    target_link_libraries(Actraiser2SNESRecomp PRIVATE android log)
else()
    add_executable(Actraiser2SNESRecomp)
endif()
target_sources(Actraiser2SNESRecomp PRIVATE
    ${SNESRECOMP_RUNNER_SOURCES}
    src/main.c
    src/host_contract.c
    src/game_rtl.c
    src/reduced_flashing.c
    src/god_mode.c
    src/smooth_crouch.c
    src/fine_map.c
    src/pace.c
    src/keep_place.c
    src/update.c
    src/quintet_menu.c
    src/start_screen.c
    src/save_files.c
    src/gen_stubs.c
)
# Windows: the version in the details of the program file.
if(WIN32)
    target_link_libraries(Actraiser2SNESRecomp PRIVATE winhttp)          # CHECK FOR UPDATE: the system's own
    enable_language(RC)
    file(STRINGS src/build_number.h _ar2_build REGEX "define AR2_BUILD ")
    string(REGEX REPLACE "[^0-9]*2[^0-9]*([0-9]+).*" "\\1" _ar2_build "${_ar2_build}")
    file(STRINGS src/build_number.h _ar2_patch REGEX "define AR2_PATCH ")
    string(REGEX REPLACE "[^0-9]*2[^0-9]*([0-9]+).*" "\\1" _ar2_patch "${_ar2_patch}")
    set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS src/build_number.h)
    file(WRITE "${CMAKE_BINARY_DIR}/ar2_version.rc.new" "1 VERSIONINFO
FILEVERSION 0,${_ar2_build},${_ar2_patch},0
PRODUCTVERSION 0,${_ar2_build},${_ar2_patch},0
FILEOS 0x40004
FILETYPE 1
{
BLOCK \"StringFileInfo\" { BLOCK \"040904B0\" {
VALUE \"ProductName\", \"ActRaiser 2\"
VALUE \"FileDescription\", \"ActRaiser 2 (native recompilation, bring your own ROM)\"
VALUE \"FileVersion\", \"v0.${_ar2_build}.${_ar2_patch}\"
VALUE \"ProductVersion\", \"v0.${_ar2_build}.${_ar2_patch}\"
VALUE \"OriginalFilename\", \"Actraiser2SNESRecomp.exe\"
} }
BLOCK \"VarFileInfo\" { VALUE \"Translation\", 0x409, 1200 }
}
")
    configure_file("${CMAKE_BINARY_DIR}/ar2_version.rc.new" "${CMAKE_BINARY_DIR}/ar2_version.rc" COPYONLY)
    target_sources(Actraiser2SNESRecomp PRIVATE "${CMAKE_BINARY_DIR}/ar2_version.rc")
endif()

# ROM identity. rom_identity.txt is the one place the digests live: the build
# turns it into snesrecomp_rom_identity.h (SNESRECOMP_ROM_EXPECTED_SHA256 and
# friends) for src/main.c, and tools/regen.sh, scripts/package_release.sh and
# the release workflow read the same file. A revision bump is one edit there.
snesrecomp_rom_identity(Actraiser2SNESRecomp ${CMAKE_SOURCE_DIR}/rom_identity.txt)

# Generated recompiler output. Not committed: it is derived from a copyrighted
# ROM, so every developer regenerates it locally from their own copy -- and a
# release does not ship it either. With -DSNESRECOMP_SETUP_HOST=ON and an empty
# src/gen/, this builds the SETUP HOST instead: the same executable minus the
# recompiled code, whose only path is the launcher's Generate & rebuild wizard.
# That is what release zips contain; the player's machine produces the
# playable binary from their own ROM. Without the option an empty src/gen/ is
# still a hard error (the framework owns the message).
snesrecomp_target_generated_code(Actraiser2SNESRecomp ${CMAKE_SOURCE_DIR}/src/gen)

# The mod catalog. This names WHERE the packages are; the framework owns the
# layout they are staged into beside the executable, and stages them on every
# build OF THE EXECUTABLE -- including the launcher's own Generate & rebuild on
# a player's machine, which builds only this target and would skip a sibling
# ALL target. mods/preloaded/packages/ holds reviewed, default-disabled
# packages; players install .snesmod archives through the launcher.
# snesrecomp/docs/MOD_PACKAGES.md.
#
# It used to be `snesrecomp_target_stage_dir(... ${CMAKE_SOURCE_DIR}/mods mods)`
# -- the destination spelled per title, which is how three ports in the same
# workspace ended up shipping an empty Mods page and nothing said so. Declaring
# it is now also enforced: a project with packages that never calls this fails
# to configure.
snesrecomp_target_mod_catalog(Actraiser2SNESRecomp ${CMAKE_SOURCE_DIR}/mods/preloaded)
# Any other directory the game reads exe-relative (a translations/ table, ...)
# is staged with snesrecomp_target_stage_dir, never with a separate ALL target.

target_include_directories(Actraiser2SNESRecomp PRIVATE
    ${SNESRECOMP_RUNNER_INCLUDE_DIRS}
    # common_rtl.c includes "config.h": the desktop key-map / Config contract
    # the framework host supplies (snesrecomp_target_desktop_host below).
    ${SNESRECOMP_ROOT}/runner/src/desktop
    ${CMAKE_SOURCE_DIR}/src
    ${CMAKE_SOURCE_DIR}/recomp
)
target_link_libraries(Actraiser2SNESRecomp PRIVATE ${SNESRECOMP_RUNNER_LIBRARIES})
target_compile_definitions(Actraiser2SNESRecomp PRIVATE
    SNES_GAME_VERSION="${SNESRECOMP_BUILD_VERSION}"
    SNES_GAME_TITLE="ActRaiser 2"
    # The ROM inside a zip is found by this (src/rom_zip.h); the same numbers as in rom_identity.txt.
    ROM_ZIP_WANTED_CRC=0x4901F718u
    ROM_ZIP_WANTED_SIZE=1572864u
)

# The wider view in the stages (docs/WIDESCREEN.md): on the settings menu's page, AUTO at first; the original 256 columns can be chosen.
target_sources(Actraiser2SNESRecomp PRIVATE src/widescreen.c)
target_compile_definitions(Actraiser2SNESRecomp PRIVATE AR2_WIDESCREEN=1)
snesrecomp_target_sdl(Actraiser2SNESRecomp)

# The desktop host: launcher flow, ROM resolution, config.ini + [KeyMap],
# window + SDL/OpenGL presenters, audio, gamepads, the save-state browser and
# rewind filmstrip, the pacing clock, crash handlers and the post-mortem
# report. src/main.c is the shim that names this title and supplies its
# hooks; the host is the framework's and improves on a submodule pull.
# Add TIER2 once this port reads the interpreter-gap manifest after each run.
snesrecomp_target_desktop_host(Actraiser2SNESRecomp)
# rom.cfg (the ROM the wizard set this project up from; git-ignored) is
# staged beside the executable when none is there yet, so the first launch
# opens on that dump rather than asking for one.
snesrecomp_target_rom_cache(Actraiser2SNESRecomp)

# Shared Dear ImGui pre-boot launcher (ROM picker, verification, display /
# audio / input settings). Self-contained: it brings its own ImGui, GL link and
# staged assets, and defines RECOMP_LAUNCHER so src/main.c compiles its GUI path.
set(RECOMP_UI_ROOT "${CMAKE_SOURCE_DIR}/recomp-ui" CACHE PATH
    "Root directory of the recomp-ui launcher repo" FORCE)
if(NOT EXISTS "${RECOMP_UI_ROOT}/recomp_ui.cmake")
    message(FATAL_ERROR
        "recomp-ui missing at ${RECOMP_UI_ROOT}.\n"
        "Run: git submodule update --init --recursive recomp-ui")
endif()
include(${RECOMP_UI_ROOT}/recomp_ui.cmake)
# BOXART stages launcher_assets/img/boxart.tga beside the exe; the launcher
# shows assets/img/boxart.tga by default. EXISTS-guarded in recomp_ui.cmake,
# so this configures cleanly before any art is fetched.
recomp_target_launcher_ui(Actraiser2SNESRecomp CONSOLE snes
    BOXART "${CMAKE_SOURCE_DIR}/launcher_assets/img/boxart.tga"
    BRAND "${CMAKE_SOURCE_DIR}/assets/brand_game.tga"   # our own drawing (tools/make_mark.py), not the console's mark
    PAD "${CMAKE_SOURCE_DIR}/assets/pad.tga"
    THEME "${CMAKE_SOURCE_DIR}/assets/theme_game.ini")
# The library's own mark of the console is not used and must not be in the packages.
if(NOT ANDROID)
    add_custom_command(TARGET Actraiser2SNESRecomp POST_BUILD
        COMMAND ${CMAKE_COMMAND} -E rm -f $<TARGET_FILE_DIR:Actraiser2SNESRecomp>/assets/img/brand_mark.tga VERBATIM)
endif()

# Generate & rebuild from inside the launcher: pick ROM -> recompile locally
# -> cmake --build -> relaunch. The implementation is the framework's; this
# project contributes no configuration (snesrecomp_codegen_host_autowire in
# src/main.c). recomp-ui/src is on the include path because the host speaks
# RecompLauncherCGameInfo.
target_sources(Actraiser2SNESRecomp PRIVATE
    ${SNESRECOMP_ROOT}/host/snesrecomp_codegen_host.c)
target_include_directories(Actraiser2SNESRecomp PRIVATE
    ${SNESRECOMP_ROOT}/host
    ${RECOMP_UI_ROOT}/src)

# Netplay is not built into this target.
# No multitap: two seats, one controller per port.
