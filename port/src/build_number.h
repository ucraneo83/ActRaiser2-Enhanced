/* tools/pack.py and tools/build_android.sh refuse another number. */
#define AR2_BUILD "20"
#define AR2_PATCH "0"          /* goes up when a version that somebody already has is corrected; 0 for a new build */
/* What the player sees, everywhere the same (the user's rule, 2027-01-01): start screen, packages, READMEs, details of the program file. */
#define AR2_NUMBER "0." AR2_BUILD "." AR2_PATCH
#define AR2_VERSION "v" AR2_NUMBER
/* The number alone, as a text of its own in the program: an older version looks for it in the new program before it takes it (update.c, Names).
 * The zero byte in front is part of it: the linker would else make it the tail of "v0.20.0". Used from its second byte on. */
#define AR2_NUMBER_ALONE "\0" AR2_NUMBER
