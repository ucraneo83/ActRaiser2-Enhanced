/*
 * ActRaiser2 — per-game runtime glue.
 *
 * THIS FILE IS THE PORT. Everything else the scaffold produced is layout,
 * build wiring, and packaging; this is where the actual work happens.
 *
 * The framework does not, and cannot, drive an arbitrary SNES game on its
 * own. Two responsibilities always land on the game host:
 *
 *   1. Deciding what "one frame" means for THIS title, and returning from
 *      run_frame() at that boundary. A real ROM's reset vector never
 *      returns — it enters a main loop that waits on vblank — so somebody
 *      has to choose the yield point.
 *   2. Delivering NMI/IRQ at the hardware edge (see
 *      snesrecomp/docs/FRAME_MODEL_HOSTS.md).
 *
 * A new port starts on the framework's beam-aligned driver
 * (runner/src/beam_frame_driver.h): one frame is one PPU field, cut at the
 * beam's vblank edge; interrupts -- raster splits and a coprocessor's IRQ
 * line -- are taken where the beam latches them; parked time still runs the
 * beam, APU and coprocessors; and the field is rasterized from the raster
 * journal with real HDMA. It is the framework's, so a fix to it reaches this
 * port on a submodule pull.
 *
 * This file used to hold its own copy of a simpler driver: frames measured
 * from wherever the CPU last stopped, NMI delivered at an arbitrary beam
 * position, the field drawn with end-of-frame register state. A game that
 * uploads in vblank between INIDISP=$80 and $0F flickered black, and one
 * that chains raster splits fell apart. Replace these calls only for what
 * the driver does not do; MetalWarriorsSNESRecomp's src/mw_rtl.c and
 * GundamWingEndlessDuelSNESRecomp's src/game_rtl.c are developed examples of
 * title-specific drivers.
 */

#include "game_rtl.h"
#include "smooth_crouch.h"

#include "beam_frame_driver.h"
#include "common_rtl.h"
#include "snes/ppu.h"

void GameRunOneFrame(void)
{
    snes_beam_frame_driver_run_frame();
}

void GameDrawPpuFrame(void)
{
    snes_beam_frame_driver_draw_ppu_frame();
}

void GameSessionReset(void)
{
    /* Rematch / soft-return: clear anything that must not survive a new
     * session. recomp-ai-rules/NETPLAY.md §3 — sticky state that "has always
     * been fine" is the usual desync culprit, because single-player never
     * re-enters the boot path twice in one process. */
    snes_beam_frame_driver_reset();
}

/* The record of the picture being drawn still holds the settings from before the load. The first picture afterwards would put
 * them back over the loaded ones, and what the game sets only when a room starts would stay wrong until the next room (found by
 * the Demon's Crest port). Not on a run-ahead step back: that one lands inside a picture still to be drawn. */
static void GameStateLoaded(uint32_t version)
{
    if (!RtlIsRollbackLoad()) { ppu_rasterReset(); SmoothCrouch_Loaded(); }
    snes_beam_frame_driver_state_loaded(version);
}

/* Does somebody play? The room is $0A on the world map and $14 or more in the stages, where the hero has his slot and a full health. The title (1), its demo (8),
 * stories and high scores (2, 3, 4) have no full health, or that of the last game; $518 asks for another room. Measured over 16,000 pictures of a title left
 * alone, and on the map and in the stages, 2027-01-01. Not at zero health: nobody wants to go on there. */
int GameRtl_Playing(void)
{
    const unsigned room = g_ram[0x51a] | g_ram[0x51b] << 8, change = g_ram[0x518] | g_ram[0x519] << 8;
    const unsigned full = g_ram[0x91f] | g_ram[0x920] << 8, hero = g_ram[0x649] | g_ram[0x64a] << 8;
    if (change) return 0;
    return room == 0x0a || (room >= 0x14 && room < 0x100 && hero == 0x1030 && full > 0 && full < 100 && (g_ram[0x91d] | g_ram[0x91e]));
}

const RtlGameInfo kGameInfo = {
    .title = "actraiser2",
    .initialize = NULL,
    .run_frame = &GameRunOneFrame,
    .draw_ppu_frame = &GameDrawPpuFrame,
    .save_name_prefix = "save",
    .session_reset = &GameSessionReset,
    .hardware_reset = &GameSessionReset,
    .state_save_extra = &snes_beam_frame_driver_state_save,
    .state_load_extra = &snes_beam_frame_driver_state_load,
    .on_state_loaded = &GameStateLoaded,
    .snapshot_guard_identity = &snes_beam_frame_driver_state_identity,
    .snapshot_preflight = &snes_beam_frame_driver_state_preflight,
};
