#ifndef YTNOVA_APPLICATION_BACKGROUND_H
#define YTNOVA_APPLICATION_BACKGROUND_H

#include "ytnova_defs.h"

extern void ApplicationBackgroundPoll(void);
extern void ApplicationBackgroundStop(void);
extern int ApplicationBackgroundStart(char *command_line, const char *directory,
                                      const char *label);
extern BOOL ApplicationBackgroundActive(void);
extern const char *ApplicationBackgroundLabel(void);
extern const char *ApplicationBackgroundStatus(void);

#endif
