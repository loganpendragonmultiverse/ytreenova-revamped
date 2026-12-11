/***************************************************************************
 *
 * src/util/completion_utils.c
 * Filename completion data preparation utilities
 *
 ***************************************************************************/

#include "ytnova_defs.h"
#include "ytnova_appstate_modal.h"
#include <stdlib.h>
#include <string.h>

#ifdef READLINE_SUPPORT
#include <readline/readline.h>
#include <readline/tilde.h>
#endif

static void FreeTabMatches(ViewContext *ctx) {
  if (ctx->tab_mtchs != NULL) {
    int i;
    for (i = 0; ctx->tab_mtchs[i] != NULL; i++) {
      free(ctx->tab_mtchs[i]);
    }
    free(ctx->tab_mtchs);
    ctx->tab_mtchs = NULL;
  }
}

char *PrepareCompletionMatches(ViewContext *ctx, char *base, BOOL ignore_case,
                               int *show_dialog) {
  if (show_dialog != NULL)
    *show_dialog = 0;

  FreeTabMatches(ctx);

#ifdef READLINE_SUPPORT
  char *expanded_base = tilde_expand(base);
  BOOL restore_case = FALSE;

  if (expanded_base == NULL)
    return NULL;

  if (ignore_case) {
    const char *setting = rl_variable_value("completion-ignore-case");
    restore_case = !setting || strcmp(setting, "on") != 0;
    if (restore_case)
      (void)rl_variable_bind("completion-ignore-case", "on");
  }

  ctx->tab_mtchs = rl_completion_matches(expanded_base,
                                        rl_filename_completion_function);
  if (restore_case)
    (void)rl_variable_bind("completion-ignore-case", "off");

  if (!ctx->tab_mtchs || !ctx->tab_mtchs[0]) {
    free(expanded_base);
    return NULL;
  }

  for (ctx->tab_total_matches = 0; ctx->tab_mtchs[ctx->tab_total_matches];
       ctx->tab_total_matches++)
    ;

  const char *prefix = ctx->tab_mtchs[0];
  if (strcmp(expanded_base, prefix) != 0 &&
      (ctx->tab_total_matches == 1 || strlen(prefix) > strlen(expanded_base))) {
    char *match = xstrdup(prefix);
    free(expanded_base);
    return match;
  }

  free(expanded_base);
  if (ctx->tab_total_matches > 1 &&
      AppStateCommitCompletionViewport(ctx, 1, 0) && show_dialog != NULL)
    *show_dialog = 1;

  return NULL;
#else
  (void)ctx;
  (void)base;
  (void)ignore_case;
  return NULL;
#endif
}
