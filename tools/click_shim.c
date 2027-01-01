/* Put before SDL 2 (LD_PRELOAD) by tools/test_menu_button.py: clicks at places of the window at their times (CLICKS="ms:x:y ...") and keeps the window's picture every
 * half second in SHOTS. From Quintet Enhanced Recomp's tests/menu_button.py; same maintainer, PolyForm Noncommercial 1.0.0. */
#define _GNU_SOURCE
#include <SDL.h>
#include <SDL_opengl.h>
#include <dlfcn.h>
#include <stdio.h>
#include <stdlib.h>
static Uint32 t0,next; static int ww,wh;
SDL_Window*SDL_CreateWindow(const char*t,int x,int y,int a,int b,Uint32 f){ static SDL_Window*(*r)(const char*,int,int,int,int,Uint32); if(!r)r=dlsym(RTLD_NEXT,"SDL_CreateWindow"); return r(t,x,y,ww?ww:(ww=atoi(getenv("WIN_W"))),wh?wh:(wh=atoi(getenv("WIN_H"))),f); }
void SDL_SetWindowSize(SDL_Window*w,int a,int b){ static void(*r)(SDL_Window*,int,int); if(!r)r=dlsym(RTLD_NEXT,"SDL_SetWindowSize"); r(w,ww,wh); }
int SDL_PollEvent(SDL_Event*e){ static int(*r)(SDL_Event*); static const char*k=(char*)1; if(!r)r=dlsym(RTLD_NEXT,"SDL_PollEvent"); if(k==(char*)1){k=getenv("CLICKS");t0=SDL_GetTicks();}
 while(k&&*k){ unsigned ms,x,y; int n; if(sscanf(k,"%u:%u:%u%n",&ms,&x,&y,&n)!=3||SDL_GetTicks()-t0<ms)break; k+=n; while(*k==' ')k++; for(int d=1;d>=0;d--){ SDL_Event v; SDL_zero(v); v.type=d?SDL_MOUSEBUTTONDOWN:SDL_MOUSEBUTTONUP; v.button.button=SDL_BUTTON_LEFT; v.button.state=d; v.button.clicks=1; v.button.x=x; v.button.y=y; SDL_PushEvent(&v); } fprintf(stderr,"CLICK %u\n",ms); }
 return r(e); }
static int g_n=-1;
static void keep(unsigned char*q,int w,int h,int up){ char p[500]; sprintf(p,"%s/%06u.ppm",getenv("SHOTS"),g_n>0?(unsigned)g_n:SDL_GetTicks()-t0); FILE*o=fopen(p,"wb"); fprintf(o,"P6\n%d %d\n255\n",w,h); for(int y=0;y<h;y++)fwrite(q+(up?h-1-y:y)*w*3,3,w,o); fclose(o); }
static int shown(void){ static int n; static const char*k=(char*)1; if(k==(char*)1)k=getenv("EVERY"); return k?(++n%atoi(k)?0:n):-1; }   /* EVERY=n: each n-th picture shown, named by its number, in place of the clock */
static int due(void){ if((g_n=shown())>=0)return g_n>0; Uint32 n=SDL_GetTicks()-t0; if(!t0||n<next)return 0; next=n+500; return 1; }
void SDL_RenderPresent(SDL_Renderer*r){ static void(*f)(SDL_Renderer*); if(!f)f=dlsym(RTLD_NEXT,"SDL_RenderPresent"); if(due()){ int w,h; SDL_GetRendererOutputSize(r,&w,&h); unsigned char*q=malloc(w*h*3); if(!SDL_RenderReadPixels(r,0,SDL_PIXELFORMAT_RGB24,q,w*3))keep(q,w,h,0); free(q); } f(r); }
void SDL_GL_SwapWindow(SDL_Window*v){ static void(*f)(SDL_Window*); if(!f)f=dlsym(RTLD_NEXT,"SDL_GL_SwapWindow"); if(due()){ int w,h; SDL_GL_GetDrawableSize(v,&w,&h); unsigned char*q=malloc(w*h*3); void(*rp)(int,int,int,int,int,int,void*)=SDL_GL_GetProcAddress("glReadPixels"); void(*ps)(int,int)=SDL_GL_GetProcAddress("glPixelStorei"); ps(GL_PACK_ALIGNMENT,1); rp(0,0,w,h,GL_RGB,GL_UNSIGNED_BYTE,q); keep(q,w,h,1); free(q); } f(v); }
