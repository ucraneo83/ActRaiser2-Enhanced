/* A wider view in the stages (docs/WIDESCREEN.md). Part of ActRaiser 2 Enhanced; PolyForm Noncommercial 1.0.0. */
#ifndef AR2_WIDESCREEN_H
#define AR2_WIDESCREEN_H
void Widescreen_PrepareFrame(int drawable_w, int drawable_h, int *frame_w, int *frame_h);
int  Widescreen_WindowBaseWidth(int frame_w);
void Widescreen_BeginSimFrame(unsigned number);   /* before a picture is drawn */
void Widescreen_Forget(void);                     /* reset, a loaded state */
#endif
