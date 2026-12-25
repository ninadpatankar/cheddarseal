# Product requirements — CheddarSeal 0.1.1

## Problem and users
Developers share agent skills as Markdown instruction packages. Before adopting one, they need a repeatable way to check manifest hygiene, capability declarations and link boundaries without executing it. Primary user: a developer reviewing a local skill before committing it; secondary user: maintainers adding a CI gate.

## Non-goals
No agent integration, execution, sandbox enforcement, LLM classification, network calls, security certification, supply-chain verification, arbitrary script audit, remote deployment, or scanning private account data. No user-data telemetry.

## Experience
Run `cheddarseal ./skills --policy policy.toml --strict --format json`; view a deterministic machine-readable report, act on rule codes, and gate CI on a nonzero exit. The policy is explicitly supplied by a trusted reviewer, not auto-loaded from untrusted scanned files.

## Acceptance criteria
| ID | Requirement | Gate |
|---|---|---|
| A01 | Clean fixture with name/description and valid link | CLI exit 0, 1 skill, 0 findings |
| A02 | Invalid/duplicate/aliased/tagged YAML | Error and nonzero, no execution |
| A03 | Traversal including encoded path or escaping symlink | L001 error, no linked file read |
| A04 | Missing local link | L002 error |
| A05 | Explicit tools/permissions outside allowlist | P005/P006 errors |
| A06 | Heuristic override/disclosure/bypass | H001/H002/H003 warnings with line numbers, not verdict |
| A07 | Warning-only fixture | normal 0, strict 1 |
| A08 | Invalid input, empty directory, invalid policy | exit 2 |
| A09 | Stable identical JSON across unchanged repeated runs | byte-identical, relative paths, SHA256 |
| A10 | Reports do not contain raw source body/excerpts or absolute paths | secret sentinel absent |
| A11 | Dependency and security constraints | PyYAML SafeLoader, aliases/anchors/tags rejected, file/token/depth limits |
| A13 | Inaccessible directory during traversal | Fail closed with exit 2, even if other valid skills were found |
| A12 | CI and docs | clean fixture command and test matrix; limitations documented; no unsupported public claims |
| A15 | Top-level Markdown fence state | Ignore literal links in valid fenced examples, resume checking prose links after matching close; preserve heuristic scanning in code; only LF/CRLF/CR delimit lines |
| A14 | Distinct package/import/command identity | wheel metadata and entrypoint use cheddarseal only; reject legacy-name files or entrypoints |

## Risk assessment
Static-only findings can miss attacks or report benign examples. Misinterpretation of permission declarations as enforcement is a product risk, mitigated by explicit documentation and exact allowlist terminology. Filesystem race handling requires stable local directories; a scanner is not an adversarial filesystem sandbox. Skill filenames and capability names may themselves reveal information. Evidence JSON is unsigned.

## Release gate
Independent evaluator runs the fixture-oriented eval script and regression suite at exact commit. Critical PM checks whether the primary user can benefit within stated scope; QA reviews parser, containment, report disclosure and CLI failure semantics. Release requires all automated acceptance checks passing and human/independent QA signoff. Remote CI matrix must be independently verified after publication; local tests do not prove remote CI.
