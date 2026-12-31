#ifndef ANDROID_GLUE_H
#define ANDROID_GLUE_H
/* Android only: file picker, on-screen buttons, and the state kept while the app is in the background. */
void AndroidGlue_Install(void);      /* before the host starts */
void AndroidGlue_Frame(void);        /* once after every simulated frame */
void AndroidGlue_Finish(void);       /* the host has returned */
int AndroidGlue_Touch(void);         /* the on-screen buttons are shown: no controller is there */
#endif
