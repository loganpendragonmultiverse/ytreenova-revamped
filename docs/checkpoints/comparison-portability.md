# Native comparison protocol validation

The built-in J view accepts the unified-diff variants observed in the OmniOS
r151060 native guest while validating every result against the captured input.
The external FILEDIFF command and comparison navigation remain unchanged.

The native receipts showed three differences from GNU/BSD diff:

- Equal inputs print `No differences encountered` followed by a newline.
- An empty full-file range begins at one with an explicit zero count.
- Missing final newlines produce separate diagnostic lines naming the snapshots.

The existing bounded capture combines stdout and stderr. Normalization removes
only complete diagnostic lines with the exact observed wording and one of the
owned snapshot paths, when that input actually lacks its final newline. Each
side permits at most one such diagnostic. Complete lines may occur before,
between or after buffered unified output; partial lines and unknown messages
remain invalid. The scan is linear, with at most two buffer compactions.

An equal-input message requires provider exit zero and byte-equal original
inputs. NUL input bytes are already rejected, so the stored original length and
entire LF-to-NUL transformed buffer retain byte identity, including the final
newline. Captured provider NUL bytes are rejected before string parsing. An
empty-range origin of zero or one requires the corresponding actual empty
input and explicit zero count. All nonempty range and payload validation stays
in place.

Provider limits, child status handling, cancellation, direct-child reaping and
temporary-file cleanup are unchanged: ten seconds and five MiB of output.
Unknown warnings, duplicate diagnostics, incorrect paths, contradictory equal
reports and malformed payloads do not become successful comparisons.

Validation before the product change used the actual J entrypoint with fake
providers: ten failures and sixteen passing controls. Nine failures reproduced
the native protocol; one exposed embedded-NUL metadata acceptance. Focused
GREEN has twenty-seven passing cases, including ordering, mixed output,
unterminated warning floods, newline-containing temporary paths, payload text
resembling diagnostics, original-file preservation and cleanup.

The prepared FreeBSD and OmniOS guests remain separate from the host and from
other workers. Exact committed-source native reruns and final combined-release
verification remain required. This checkpoint does not claim a release or
platform-wide approval. Detailed native evidence is retained in the private
verification workspace; no bulk guest-log upload is part of this workflow.
