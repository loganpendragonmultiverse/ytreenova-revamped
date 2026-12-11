# Static analysis of composed features

Baseline `1749c7991035263ac6dbe8774ac6bfb0cec2d4e9` passed the complete1770-test
suite. Its exhaustive hosted-version cppcheck2.13 gate scanned121 files and
failed; `/tmp/ytnova-archive-hint-cppcheck.log` preserves the exact diagnostics.

This isolated correction covers four source surfaces only: const source input
for Move conflict endpoint facts; explicit archive capability expression
precedence; a const inline-key temporary confined to its branch; and consistent
InputChoiceWithDetail declaration/definition parameter names. These preserve
behavior and interfaces. Captured child descriptor-close platform diagnostics
are a separate owner correction and are not hidden by this checkpoint.

A clean build passed; resolver, unlogged archive Move, overwrite comparison,
Control formatting and preview hint tests passed115 cases in89.77 seconds.
`make qa-code-quality` passed. Exhaustive scoped cppcheck on the four source
files passed with the existing suppression list minus the inapplicable global
`checkLevelNormal` entry. No checked-in suppression changed and no allowance
was added. The initial narrow invocation with the unchanged global list
reported only that unmatched suppression (exit1); the stricter scoped list
removed that unused exemption and exited0. Logs:

- `/tmp/ytnova-analysis-reconciliation-build.log`
- `/tmp/ytnova-analysis-reconciliation-focused.log`
- `/tmp/ytnova-analysis-reconciliation-cppcheck-stricter-scope.log`
- `/tmp/ytnova-analysis-reconciliation-quality.log`

Whole-tree cppcheck with the unmodified checked-in policy still must pass after
the separate captured-child owner correction. This is no release or complete
static-analysis readiness claim.
