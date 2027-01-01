/* end_guard.h - leaving the game always works: asked to end, the program is gone within seconds.              (PolyForm Noncommercial 1.0.0)
 * The user, 2027-01-01, Steam Deck: closing the game through Steam froze the screen, and the Deck had to be restarted. Quintet Enhanced Recomp had met the same on that Deck
 * and found the cause, ActRaiser 1 made it happen without a Deck; what is done about it is Quintet's (ExitGuard, same maintainer):
 *  - Steam gets the messages of a game through a pipe. When nobody reads it any more, every message waits for ever, and with it the way out; when it is closed, the next message
 *    kills the game. So the program opens the pipe once more for itself and never waits for it (the flag must not be set on the one it was given: other programs share it).
 *  - Steam asks with SIGTERM, and SDL passes that on only when the program next looks for events. So the request also starts a clock of the system, and a flag that the main loop reads.
 *  - The way out (sound, screen, controllers) has a clock too.
 * EndGuard_Start(): first thing in main, before the log is set up.  EndGuard_Signals(): after SDL has been started; may be called again.  EndGuard_Leaving(): what the player can
 * lose has been written.  EndGuard_WasAsked(): the main loop ends. Only Linux and the Steam Deck; elsewhere nothing happens. */
#ifndef END_GUARD_H
#define END_GUARD_H
#if defined(__linux__) && !defined(__ANDROID__)
#include <fcntl.h>
#include <signal.h>
#include <stddef.h>
#include <stdio.h>
#include <sys/stat.h>
#include <unistd.h>
enum { kEndGuardAsked = 5, kEndGuardLeaving = 4 };                    /* seconds */
static void (*s_end_guard_before[32])(int);
static volatile sig_atomic_t s_end_guard_asked;
static inline void EndGuard_TimeIsUp(int sig) { (void)sig; _exit(124); }
static inline void EndGuard_Asked(int sig) {
  s_end_guard_asked = 1;
  alarm(kEndGuardAsked);
  if (sig > 0 && sig < 32 && s_end_guard_before[sig]) s_end_guard_before[sig](sig);          /* SDL's own: the program is told, and ends properly if it can */
}
static inline int EndGuard_WasAsked(void) { return s_end_guard_asked != 0; }
static inline void EndGuard_Signals(void) {
  static const int kAsk[] = { SIGTERM, SIGINT, SIGHUP };
  for (unsigned i = 0; i < sizeof kAsk / sizeof kAsk[0]; i++) {
    struct sigaction was, now = { .sa_handler = EndGuard_Asked, .sa_flags = SA_RESTART };
    if (sigaction(kAsk[i], NULL, &was) || was.sa_handler == EndGuard_Asked || was.sa_handler == SIG_IGN || was.sa_flags & SA_SIGINFO) continue;
    if (was.sa_handler == SIG_DFL) continue;                          /* nobody waits for it: it ends the program at once as it is */
    s_end_guard_before[kAsk[i]] = was.sa_handler;
    sigemptyset(&now.sa_mask);
    sigaction(kAsk[i], &now, NULL);
  }
  signal(SIGALRM, EndGuard_TimeIsUp);
}
static inline void EndGuard_Leaving(void) { alarm(kEndGuardLeaving); }
static inline void EndGuard_Start(void) {
  alarm(0);                                                           /* a program started in the place of the one before takes its clock over */
  signal(SIGPIPE, SIG_IGN);
  signal(SIGALRM, EndGuard_TimeIsUp);
  for (int fd = 1; fd <= 2; fd++) {
    struct stat st;
    char name[32];
    if (fstat(fd, &st) || !S_ISFIFO(st.st_mode)) continue;
    snprintf(name, sizeof name, "/proc/self/fd/%d", fd);
    const int own = open(name, O_WRONLY | O_NONBLOCK);
    if (own >= 0) { dup2(own, fd); close(own); }                      /* else it stays as it is, and the clocks cover the end */
  }
}
#else
static inline void EndGuard_Start(void) { }
static inline void EndGuard_Signals(void) { }
static inline void EndGuard_Leaving(void) { }
static inline int EndGuard_WasAsked(void) { return 0; }
#endif
#endif
