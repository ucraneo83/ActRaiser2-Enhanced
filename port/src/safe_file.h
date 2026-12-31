/*
 * Settings files that survive a full disk: write to "<path>.new", and only a file that was written completely takes
 * the old one's place. Opening the old file for writing empties it first, so a full disk would lose every setting.
 */
#ifndef AR2_SAFE_FILE_H
#define AR2_SAFE_FILE_H
#include <stdio.h>
#ifdef _WIN32
#include <wchar.h>
__declspec(dllimport) int __stdcall MoveFileExA(const char *from, const char *to, unsigned long flags);
__declspec(dllimport) int __stdcall MoveFileExW(const wchar_t *from, const wchar_t *to, unsigned long flags);
#endif

static inline FILE *SafeFile_Open(const char *path, const char *mode, char *temp, size_t cap) {
  const int n = snprintf(temp, cap, "%s.new", path);
  return n > 0 && (size_t)n < cap ? fopen(temp, mode) : NULL;
}

/* Closes f. 1 = the new file is in place; 0 = the old one is untouched. */
static inline int SafeFile_Commit(FILE *f, const char *temp, const char *path) {
  int ok = !ferror(f);
  if (fclose(f)) ok = 0;
#ifdef _WIN32
  if (ok) ok = MoveFileExA(temp, path, 1 /* replace */) != 0;
#else
  if (ok) ok = rename(temp, path) == 0;
#endif
  if (!ok) {
    remove(temp);
    fprintf(stderr, "settings: %s could not be written, the old file stays\n", path);
  }
  return ok;
}
/* The names Quintet Recomp's shared files use. */
static inline FILE *SafeOpen(char *temp, size_t cap, const char *path, const char *mode) { return SafeFile_Open(path, mode, temp, cap); }
static inline int SafeClose(FILE *f, const char *temp, const char *path) { return SafeFile_Commit(f, temp, path); }
#endif
