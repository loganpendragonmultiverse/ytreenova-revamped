#ifndef YTNOVA_HELPER_THEME_H
#define YTNOVA_HELPER_THEME_H

#include "ytnova_defs.h"

enum { THEMED_HELPER_CAPACITY = PATH_LENGTH + 128 };
typedef enum { TERMINAL_HELPER_EDITOR, TERMINAL_HELPER_PAGER } TerminalHelperKind;

const char *ThemedTerminalHelper(const ViewContext *ctx, const char *command,
                                TerminalHelperKind kind, char *buffer,
                                size_t capacity);

#endif
