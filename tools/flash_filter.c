/* The flash filter of the build (port/src/reduced_flashing.c) on pictures from the Snes9x core, for tools/flashes_whole.py. PolyForm Noncommercial 1.0.0.
 *   P=~/ar2-recomp/projects/Actraiser2SNESRecomp; gcc -O2 -shared -fPIC -I$P/src -I$P/recomp-ui/src tools/flash_filter.c $P/recomp-ui/src/common/recomp_flash_guard.c -lm -o OUT.so */
#include <math.h>
#include <stdint.h>
#include <string.h>

#include "recomp_flash_guard.h"
#include "flash_flicker.h"

static RecompFlashGuard *guard[2];
static FlashFlicker flicker[2];
static uint8_t pic[256 * 224 * 4];
static float lin[256];

void ff_reset(void) {
    for (int i = 0; i < 256; i++) lin[i] = i <= 10 ? i / 255.f / 12.92f : powf((i / 255.f + .055f) / 1.055f, 2.4f);
    for (int k = 0; k < 2; k++) {
        if (!guard[k]) guard[k] = recomp_flash_guard_create();
        recomp_flash_guard_reset(guard[k]);
        memset(&flicker[k], 0, sizeof flicker[k]);
    }
}
static void light(float *out) {              /* relative luminance of 14 x 16 blocks of 16 x 16 dots */
    memset(out, 0, 224 * sizeof *out);
    for (int y = 0; y < 224; y++)
        for (int x = 0; x < 256; x++) {
            const uint8_t *p = pic + (y * 256 + x) * 4;
            out[(y >> 4) * 16 + (x >> 4)] += (.0722f * lin[p[0]] + .7152f * lin[p[1]] + .2126f * lin[p[2]]) / 256;
        }
}
/* RGB565, 256 x 224: out[0..223] as it is, [224..] with the option at STANDARD, [448..] at MAXIMUM */
void ff_step(const uint16_t *src, int pitch_words, float *out) {
    for (int k = -1; k < 2; k++) {
        for (int y = 0; y < 224; y++)
            for (int x = 0; x < 256; x++) {
                const unsigned v = src[y * pitch_words + x], r = v >> 11, g = v >> 5 & 63, b = v & 31;
                uint8_t *p = pic + (y * 256 + x) * 4;
                p[0] = (uint8_t)(b << 3 | b >> 2); p[1] = (uint8_t)(g << 2 | g >> 4); p[2] = (uint8_t)(r << 3 | r >> 2); p[3] = 255;
            }
        if (k >= 0) (void)FlashFlicker_Apply(&flicker[k], guard[k], k ? kRecompFlashGuardMaximum : kRecompFlashGuardStandard, pic, 256, 224, 256 * 4);
        light(out + 224 * (k + 1));
    }
}
