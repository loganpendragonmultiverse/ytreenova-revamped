#include "ytnova_ui.h"
#include "ytnova_i18n.h"
#include "../src/ui/runtime_help.c"
#include <assert.h>

const char *I18n_PGettext(const char *context, const char *text) {
  (void)context;
  return text;
}

int main(int argc, char **argv) {
  RuntimeHelpPopupState state = {0};
  UIHelpLabelOverride binding = {0};
  GeneratedHelpTopic topic = {0};
  ParsedHelpLine line;
  size_t index;

  assert(argc == 6);
  binding.command_context = argv[1][0] ? argv[1] : NULL;
  binding.action_id = argv[2];
  (void)snprintf(binding.key_text, sizeof(binding.key_text), "%s", argv[3]);
  binding.available = argv[4][0] == '1';
  state.label_overrides = &binding;
  state.label_override_count = 1;
  topic.contextual_f1 = argv[5];
  state.topic = &topic;
  ParseHelpMarkdown(&state, argv[5], &line);
  printf("%s\n%zu %zu %d %d\n", line.text, line.span_count,
         state.inline_link_count, HelpLineIsUnavailableCommand(&state, argv[5]),
         HelpUsesDefaultKeyBindings(&state));
  for (index = 0; index < line.span_count; ++index)
    printf("%zu %zu %d\n", line.spans[index].start,
           line.spans[index].length, line.spans[index].kind);
  return 0;
}
