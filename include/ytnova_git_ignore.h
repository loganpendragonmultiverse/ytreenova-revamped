#ifndef YTNOVA_GIT_IGNORE_H
#define YTNOVA_GIT_IGNORE_H

#include "ytnova_defs.h"

extern BOOL GitIgnoreFileExcluded(const FileEntry *file);
extern void GitIgnoreInvalidate(const char *root);

#endif
