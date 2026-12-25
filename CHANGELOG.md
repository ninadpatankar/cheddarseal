# Changelog

## Unreleased — v0.1.1

- Correct top-level Markdown fence tracking by marker character, length and closing-line syntax; recognize only Markdown line endings and keep heuristic scanning active inside examples.

- Rename the project, Python import, installed command and distribution to CheddarSeal to avoid collision with an unrelated third-party linter.
- Preserve lint rules, report schema, policy and example semantics.
- Tighten package-name and console-entrypoint checks; refresh the historical validation and dependency scope.

## Private v0.1.0 prototype (not released)

- Original independently reviewed static analyzer and synthetic fixture evaluator.
- Independent CI on CPython 3.11–3.13 passed 25 unit tests and 9 executable acceptance checks; exact historical commit documented in [validation and limitations](docs/LOCAL-VALIDATION.md).
