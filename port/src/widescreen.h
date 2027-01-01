/* A wider view in the stages (docs/WIDESCREEN.md). Part of the ActRaiser 2 recomp; PolyForm Noncommercial 1.0.0. */
#ifndef AR2_WIDESCREEN_H
#define AR2_WIDESCREEN_H
#include <stddef.h>
#include <stdint.h>
void Widescreen_PrepareFrame(int drawable_w, int drawable_h, int *frame_w, int *frame_h);
int  Widescreen_WindowBaseWidth(int frame_w);
void Widescreen_BeginSimFrame(unsigned number);   /* before a picture is drawn */
void Widescreen_FinishFrame(uint8_t *pixels, size_t pitch, int width, int height);   /* the finished picture */
void Widescreen_Forget(void);                     /* reset, a loaded state */
#endif
