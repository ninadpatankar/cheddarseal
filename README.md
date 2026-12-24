# SkillLint

> **Project status:** early, AI-assisted, human-directed local prototype. Independent local QA accepted the narrow scope (21 unit tests; 9 executable acceptance checks). Hosted CI, package-registry distribution and production deployment are not yet verified. See [validation and limitations](docs/LOCAL-VALIDATION.md).

A local static analyzer for agent skill directories. A skill is a small Markdown instruction package with YAML frontmatter. SkillLint checks its structure, local links, declared capabilities, and suspicious instruction patterns before you install or share it.

> **Not a sandbox, prompt-injection detector, permission enforcer or safety certification.** Nothing is executed, no network calls are made, and a passing report is not proof that a skill is safe. Inspect referenced scripts and apply platform runtime permissions separately.

## Try it

Python 3.11+:

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install .
skilllint examples/clean --policy examples/local-only.toml --strict
skilllint examples/risky --policy examples/local-only.toml --format json
```

The first command reports one skill, zero findings. The second deliberately fails and reports policy violations, traversal, and suspicious instruction warnings.

## Checks

| Rule | Meaning |
|---|---|
| M001–M005 | YAML frontmatter delimiters, duplicate-safe parsing, name, description and body |
| F001–F002 | Regular bounded UTF-8 file |
| P001–P006 | Identifier declarations, allowlisted permissions/tools and broad-impact warnings |
| L001–L003 | Relative local links, missing targets, unsafe paths, symlinks or invalid URI scheme |
| H001–H003 | Heuristic flags for instruction overrides, secret disclosure and bypasses |

Uses an Agent Skills-inspired `name` and `description` layout. `allowed-tools` accepts an array or a whitespace-separated list of explicit identifiers; wildcard and parenthesized patterns are intentionally unsupported in this local profile. `permissions` is a **SkillLint extension**, not a standard or a runtime control. Optional TOML policy compares exact tool identifiers and permission names; no implicit capability inference.

The tool discovers SKILL.md files recursively; hidden and symlinked directories are excluded. Local inline Markdown links outside fenced code must point to existing files inside their individual skill directory. External URLs aren't fetched. Markdown reference definitions, raw HTML, script contents and nested prose resources aren't analyzed. Text heuristics can flag benign examples or miss attacks.

## Evidence format

```sh
skilllint ./examples/clean --format json > report.json
```

Reports contain a schema version, relative skill paths, SHA-256 of input bytes, declared tool names/permissions, finding rule IDs, severity, generic message and line number. The report excludes body excerpts and absolute paths; filenames/declarations themselves may be sensitive, so review before sharing. The digest identifies a scanned version, not a signed attestation.

Traversal failures fail closed (exit 2), so a partially readable directory cannot be reported as clean.

Exit codes: 0 = pass; 1 = error (or warning with `--strict`); 2 = missing skills, malformed arguments or scan/policy failure. JSON output is deterministic for unchanged files. Input limits are 256 KiB per skill, 500 skills, 4096 YAML tokens and nesting depth 20. Symlinks are rejected for skill files and links; use a stable trusted local filesystem to avoid concurrent file replacement.

## Development

```sh
python -m unittest discover -s tests -v
python -m skilllint examples/clean --strict
```

See [examples](examples/) for synthetic manifests. MIT licensed. No vendor integration, credentials, telemetry or payments.
