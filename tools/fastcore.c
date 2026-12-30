/* The Snes9x core without pictures and sound, for searching routes (tools/fast.py). No game data.
 *   cc -O2 -shared -fPIC fastcore.c -o fastcore.so -ldl
 * With fc_god(1) it plays with our build's own God mode (port/src/god_mode.c, the same source). */
#include <dlfcn.h>
#include <stdarg.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

struct game_info { const char *path; const void *data; size_t size; const char *meta; };
static unsigned s_pad;
static int s_av = 0;                        /* bit 0 picture, bit 1 sound */
static const char *s_dir = "/tmp";
static void (*p_run)(void);
static size_t (*p_size)(void);
static bool (*p_save)(void *, size_t), (*p_load)(const void *, size_t);
static void *(*p_mem)(unsigned);
static uint8_t *s_ram;

#define GOD_MODE_ONLY
#define g_ram s_ram
static void Qm_Save(void) {}
#include "../port/src/god_mode.c"
#undef g_ram

static bool env(unsigned c, void *d) {
    switch (c & 0xffff) {
    case 3: *(bool *)d = true; return true;
    case 9: case 31: *(const char **)d = s_dir; return true;
    case 10: return true;
    case 47: *(int *)d = s_av; return true;
    }
    return false;
}
static void video(const void *d, unsigned w, unsigned h, size_t p) { (void)d; (void)w; (void)h; (void)p; }
static void audio(int16_t l, int16_t r) { (void)l; (void)r; }
static size_t batch(const int16_t *d, size_t n) { (void)d; return n; }
static void poll(void) {}
static int16_t input(unsigned port, unsigned dev, unsigned idx, unsigned id) {
    (void)idx;
    if (port || dev != 1) return 0;
    if (id == 256) return (int16_t)s_pad;
    return id < 16 ? s_pad >> id & 1 : 0;
}

int fc_open(const char *core, const char *rom, const void *data, size_t n) {
    void *h = dlopen(core, RTLD_NOW | RTLD_LOCAL);
    if (!h) { fprintf(stderr, "%s\n", dlerror()); return 0; }
#define F(t, name) ((t)dlsym(h, name))
    F(void (*)(void *), "retro_set_environment")((void *)env);
    F(void (*)(void), "retro_init")();
    F(void (*)(void *), "retro_set_video_refresh")((void *)video);
    F(void (*)(void *), "retro_set_audio_sample")((void *)audio);
    F(void (*)(void *), "retro_set_audio_sample_batch")((void *)batch);
    F(void (*)(void *), "retro_set_input_poll")((void *)poll);
    F(void (*)(void *), "retro_set_input_state")((void *)input);
    struct game_info g = { rom, data, n, NULL };
    if (!F(bool (*)(const void *), "retro_load_game")(&g)) return 0;
    p_run = F(void (*)(void), "retro_run");
    p_size = F(size_t (*)(void), "retro_serialize_size");
    p_save = F(bool (*)(void *, size_t), "retro_serialize");
    p_load = F(bool (*)(const void *, size_t), "retro_unserialize");
    p_mem = F(void *(*)(unsigned), "retro_get_memory_data");
    s_ram = p_mem(2);
    return s_ram != NULL;
}
uint8_t *fc_ram(void) { return s_ram; }
/* What God mode remembers. It is kept with a state, so that a way holds without loading states. */
struct god { Spot spot[kSpots]; int spots, makeshift, still, since, known, x, y; uint32_t room; };
size_t god_size(void) { return sizeof(struct god); }
void god_get(void *p) {
    struct god g = { .spots = s_spots, .makeshift = s_makeshift, .still = s_still, .since = s_since, .known = s_known,
                     .x = s_x, .y = s_y, .room = s_room };
    memcpy(g.spot, s_spot, sizeof s_spot);
    memcpy(p, &g, sizeof g);
}
void god_put(const void *p) {                           /* NULL: nothing remembered */
    struct god g;
    GodMode_Forget();
    if (!p) return;
    memcpy(&g, p, sizeof g);
    memcpy(s_spot, g.spot, sizeof s_spot);
    s_spots = g.spots; s_makeshift = g.makeshift; s_still = g.still; s_since = g.since; s_known = g.known;
    s_x = g.x; s_y = g.y; s_room = g.room;
}
/* For tools/ref.py, which runs the core itself: one frame of God mode on that core's work RAM. */
void god_frame(uint8_t *ram) { s_ram = ram; GodMode_Frame(); }

/* A state is Snes9x's, then God mode's part. One without it (tools/ref.py) starts with nothing remembered. */
size_t fc_size(void) { return p_size() + god_size(); }
int fc_save(void *p, size_t n) {
    const size_t k = p_size();
    if (n < k + god_size() || !p_save(p, k)) return 0;
    god_get((char *)p + k);
    return 1;
}
int fc_load(const void *p, size_t n) {
    const size_t k = p_size();
    if (n < k || !p_load(p, k)) return 0;
    god_put(n < k + god_size() ? NULL : (const char *)p + k);
    return 1;
}
void fc_god(int on) { GodMode_Set(NULL, on); }
void fc_av(int on) { s_av = on; }
void fc_run(unsigned pad, int n) { s_pad = pad; while (n-- > 0) { p_run(); GodMode_Frame(); } }
