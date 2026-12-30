/* test_rom_zip.sh: rom_zip_test ROM yes|no FILE ...   Is the ROM what a file reads as? */
#include <stdio.h>
#include "rom_zip.h"
static uint8_t *load(const char *p, size_t *n) {
  FILE *f = fopen(p, "rb");
  if (!f) { fprintf(stderr, "cannot open %s\n", p); exit(2); }
  fseek(f, 0, SEEK_END); *n = (size_t)ftell(f); rewind(f);
  uint8_t *b = malloc(*n + 1);
  if (fread(b, 1, *n, f) != *n) exit(2);
  fclose(f);
  return b;
}
int main(int argc, char **argv) {
  size_t rn, n; int bad = 0;
  uint8_t *rom = load(argv[1], &rn);
  for (int i = 2; i + 1 < argc; i += 2) {
    uint8_t *b = load(argv[i + 1], &n);
    rom_zip_unwrap(&b, &n);
    const size_t head = n == rn + 512 ? 512 : 0;                /* the program itself takes a copier's bytes off */
    const int is = n - head == rn && !memcmp(b + head, rom, rn);
    printf("%s %s: %s\n", is == (argv[i][0] == 'y') ? "ok  " : "BAD ", argv[i + 1], is ? "the ROM" : "not the ROM");
    bad |= is != (argv[i][0] == 'y');
    free(b);
  }
  free(rom);
  return bad;
}
