#ifndef YTNOVA_COMMAND_PROMPT_H
#define YTNOVA_COMMAND_PROMPT_H

#include "ytnova_defs.h"

typedef struct {
  BOOL enabled;
  BOOL pasting;
} CommandPromptInput;

void CommandPromptBegin(const ViewContext *ctx, CommandPromptInput *input);
BOOL CommandPromptFilter(CommandPromptInput *input, int *key, const char *line);
void CommandPromptEnd(CommandPromptInput *input);

#endif
