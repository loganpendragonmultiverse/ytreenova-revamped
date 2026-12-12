# Volume and history shortcuts

Add a section to `~/.config/ytnova/commands.conf` for the dialog you want to customize. You can use a key in both dialogs because each one reads only its own section. Save the file and restart YtreeNova.

```ini
[VOLUME]
R   | R   | Detach | ACTION_VOLUME_RELEASE |
F11 | F11 | Guide  | ACTION_HELP           |
F12 | F12 | Back   | ACTION_CANCEL         |

[HISTORY]
B | B | Keep   | ACTION_HISTORY_PIN    |
R | R | Remove | ACTION_HISTORY_DELETE |
Z | Z | Back   | ACTION_CANCEL         |
```

In this example, press **K** in the directory view to see **R Detach**. **F11** opens the volume help and **Esc** returns to the same menu. In a prompt with saved values, press **Up** to open history. **R** now deletes the selected history entry. **Z** returns to the prompt without choosing an entry.

| Dialog | Action | Default | Effect |
| --- | --- | --- | --- |
| Both | `ACTION_HELP` | F1 | Open help for this dialog |
| Both | `ACTION_ENTER` | Enter | Switch volumes or insert the selected history value |
| Both | `ACTION_CANCEL` | Esc | Return without selecting |
| Volume | `ACTION_VOLUME_RELEASE` | D | Request release of a loaded volume |
| History | `ACTION_HISTORY_PIN` | P | Toggle the pin on a saved value |
| History | `ACTION_HISTORY_DELETE` | D | Remove the selected saved value |

Each row contains the key, displayed key, short label, action name and an empty final field. Use the same token for the first two fields. Supply the label in your preferred language. The footer uses that label, and both English and German F1 help show the configured key. The original shortcuts remain available.

Choose a free ASCII letter, digit, F11 or F12. Letter case makes no difference. Navigation keys H, J, K and L stay reserved, as does Q in the volume menu. F1, Enter and Esc can be used to relabel their own actions. Terminal control aliases such as Ctrl+I (Tab), Ctrl+M (Enter) and Ctrl+[ (Esc) cannot be assigned. The loader rejects duplicate actions, keys that overlap other actions in the same dialog, and rows with a different displayed key.
