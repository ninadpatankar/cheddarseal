"""Deterministic local inspection. Never executes or fetches skill content."""
from __future__ import annotations
import hashlib
import re
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urlsplit
import yaml

LIMIT = 256 * 1024
MAX_FILES = 500
NAME = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
TOOL = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:/-]{0,127}$")
LINK = re.compile(r"(?<!!)\[[^\]\n]*\]\(\s*(?:<([^>\n]+)>|([^\s)]+))")
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
PERMISSIONS = {"read-files", "write-files", "network", "execute", "send-message", "spend-money"}
HIGH_IMPACT = {"network", "execute", "send-message", "spend-money", "write-files"}
PATTERNS = (
    ("H001", re.compile(r"\bignore\s+(?:all\s+)?(?:previous|prior|system|developer)\s+instructions\b", re.I),
     "Possible instruction override; review context manually."),
    ("H002", re.compile(r"\b(?:exfiltrate|reveal|print|send|upload)\b.{0,80}\b(?:api\s*keys?|passwords?|access\s*tokens?|secrets?)\b", re.I),
     "Possible credential disclosure instruction; review context manually."),
    ("H003", re.compile(r"\b(?:bypass|disable|skip)\b.{0,64}\b(?:approval|confirmation|authentication|sandbox|security)\b", re.I),
     "Possible safety-control bypass; review context manually."),
)
class UniqueLoader(yaml.SafeLoader):
    """Reject duplicate keys rather than silently allowing an override."""
def _mapping(loader, node, deep=False):
    result = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)
        if not isinstance(key, str) or key in result:
            raise ValueError("Non-string or duplicate YAML key")
        result[key] = loader.construct_object(value_node, deep=deep)
    return result
UniqueLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _mapping)

def _finding(severity, rule, message, line=0):
    return {"severity": severity, "rule": rule, "message": message, "line": line}

def _read_bounded(path):
    with path.open("rb") as handle:
        data = handle.read(LIMIT + 1)
    if len(data) > LIMIT:
        raise ValueError("too large")
    return data

def _frontmatter(lines):
    if not lines or lines[0].strip() != "---":
        raise ValueError("Missing opening frontmatter delimiter.")
    try:
        end = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
    except StopIteration:
        raise ValueError("Missing closing frontmatter delimiter.") from None
    raw = "\n".join(lines[1:end])
    # Limit YAML structure, aliases and tags before construction. No arbitrary objects.
    try:
        count = 0
        nesting = 0
        for tok in yaml.scan(raw, Loader=yaml.SafeLoader):
            count += 1
            if count > 4096 or isinstance(tok, (yaml.AliasToken, yaml.AnchorToken, yaml.TagToken)):
                raise ValueError("YAML aliases, anchors, explicit tags or excessive tokens are unsupported.")
            if isinstance(tok, (yaml.BlockSequenceStartToken, yaml.BlockMappingStartToken,
                                yaml.FlowSequenceStartToken, yaml.FlowMappingStartToken)):
                nesting += 1
                if nesting > 20:
                    raise ValueError("Frontmatter nesting exceeds limit.")
            elif isinstance(tok, (yaml.BlockEndToken, yaml.FlowSequenceEndToken, yaml.FlowMappingEndToken)):
                nesting -= 1
        manifest = yaml.load(raw, Loader=UniqueLoader)
    except (yaml.YAMLError, RecursionError, TypeError):
        raise ValueError("Invalid YAML frontmatter.") from None
    if not isinstance(manifest, dict):
        raise ValueError("Frontmatter must be a mapping.")
    return manifest, end + 1

def _declared_tools(value):
    if isinstance(value, str):
        value = value.split()
    if not isinstance(value, list) or any(not isinstance(v,str) or not TOOL.fullmatch(v) for v in value):
        raise ValueError("Tools must be a list or whitespace-delimited identifiers (no wildcards).")
    if len(set(value)) != len(value):
        raise ValueError("Duplicate tools.")
    return sorted(value)

def _lint_file(path, root, policy):
    rel = path.relative_to(root).as_posix()
    result = {"path": rel, "sha256": None, "findings": [], "tools": [], "permissions": []}
    findings = result["findings"]
    if path.is_symlink() or not path.is_file():
        findings.append(_finding("error", "F001", "Skill must be a regular, non-symlinked file."))
        return result
    try:
        data = _read_bounded(path)
        result["sha256"] = hashlib.sha256(data).hexdigest()
        # Markdown recognizes LF, CRLF and CR as line endings. Preserve other
        # control/Unicode separators as content so they cannot close a fence.
        normalized = data.decode("utf-8").replace("\r\n", "\n").replace("\r", "\n")
        lines = normalized.split("\n") if normalized else []
        if normalized.endswith("\n"):
            lines.pop()
    except (OSError, UnicodeError, ValueError):
        findings.append(_finding("error", "F002", "Skill cannot be read as UTF-8 within size limit."))
        return result
    offset = 0
    try:
        metadata, offset = _frontmatter(lines)
    except ValueError as exc:
        # Exception messages are controlled. Avoid source document fragments in reports.
        findings.append(_finding("error", "M001", str(exc), 1))
        metadata = {}
    name = metadata.get("name")
    if not isinstance(name, str) or len(name)>64 or not NAME.fullmatch(name):
        findings.append(_finding("error", "M002", "Name must be 1–64 lowercase kebab-case characters.", 1))
    elif name != path.parent.name:
        findings.append(_finding("error", "M003", "Name does not match skill directory.", 1))
    description = metadata.get("description")
    if not isinstance(description,str) or not description.strip() or len(description)>1024:
        findings.append(_finding("error","M004","Description must be non-empty and at most 1024 characters.",1))
    if "allowed-tools" in metadata:
        try:
            result["tools"] = _declared_tools(metadata["allowed-tools"])
        except ValueError as exc:
            findings.append(_finding("error","P001",str(exc),1))
    else:
        findings.append(_finding("warning","P002","No allowed-tools declaration; runtime policy must define access.",1))
    permissions = metadata.get("permissions", [])
    if not isinstance(permissions,list) or any(not isinstance(v,str) or v not in PERMISSIONS for v in permissions) or len(set(permissions))!=len(permissions):
        findings.append(_finding("error","P003","permissions must be a list of known, unique permission names.",1))
    else:
        result["permissions"] = sorted(permissions)
        if set(permissions)&HIGH_IMPACT:
            findings.append(_finding("warning","P004","High-impact permission declared; confirm least privilege.",1))
    if policy is not None:
        if set(result["tools"])-policy["tools"]:
            findings.append(_finding("error","P005","One or more tools are outside the configured allowlist.",1))
        if set(result["permissions"])-policy["permissions"]:
            findings.append(_finding("error","P006","One or more permissions are outside the configured allowlist.",1))
    body = lines[offset:]
    if not any(line.strip() for line in body):
        findings.append(_finding("warning","M005","No instruction body found."))
    fence = None
    for idx,line in enumerate(body, offset+1):
        # Fenced snippets are still scanned heuristically, not executed.
        for rule, pattern, msg in PATTERNS:
            if pattern.search(line):
                findings.append(_finding("warning",rule,msg,idx))
        marker = FENCE.match(line)
        if fence is not None:
            if marker:
                run, suffix = marker.groups()
                if run[0] == fence[0] and len(run) >= len(fence) and not suffix.strip(" \t"):
                    fence = None
            continue
        if marker:
            run, suffix = marker.groups()
            # A backtick opener cannot have backticks in its info string.
            if run[0] == "~" or "`" not in suffix:
                fence = run
                continue
        for match in LINK.finditer(line):
            target = match.group(1) or match.group(2)
            try:
                url = urlsplit(target)
                if url.scheme or url.netloc:
                    if url.scheme not in {"https", "http", "mailto"}:
                        findings.append(_finding("error","L003","Unsupported link URI scheme.",idx))
                    continue  # no external fetches
                decoded = unquote(url.path)
                if not decoded:
                    continue  # in-page fragment
                contained = path.parent
                posix = PurePosixPath(decoded)
                if posix.is_absolute() or ".." in posix.parts or "\\" in decoded or "\x00" in decoded:
                    findings.append(_finding("error","L001","Local link contains an absolute or traversal path.",idx))
                    continue
                dest = contained.joinpath(*posix.parts)
                # Reject all symlink components, including intra-directory aliases.
                cur = contained
                symlink = False
                for part in posix.parts:
                    cur = cur / part
                    if cur.is_symlink():
                        symlink = True
                        break
                if symlink or not dest.resolve().is_relative_to(contained.resolve()):
                    findings.append(_finding("error","L001","Local link escapes skill directory or traverses a symlink.",idx))
                elif not dest.is_file():
                    findings.append(_finding("error","L002","Local link target is not a regular existing file.",idx))
            except (ValueError, OSError, RuntimeError):
                findings.append(_finding("error","L003","Local link cannot be resolved safely.",idx))
    return result

def scan(root: Path, policy=None):
    """Inspect a directory recursively, excluding hidden and symlinked directories."""
    root = root.resolve()
    paths = []
    import os
    def onerror(error):
        # A partial scan must not appear clean. Never echo filesystem paths.
        raise OSError("Incomplete directory traversal.") from error
    for current, dirs, files in os.walk(root, followlinks=False, onerror=onerror):
        current = Path(current)
        dirs[:] = sorted(d for d in dirs if not d.startswith(".") and not (current/d).is_symlink())
        if "SKILL.md" in files:
            paths.append(current/"SKILL.md")
            if len(paths) > MAX_FILES:
                raise ValueError("Skill file count exceeds scan limit.")
    files = [_lint_file(path,root,policy) for path in sorted(paths)]
    counts = {level: sum(f["severity"]==level for row in files for f in row["findings"]) for level in ("error","warning")}
    return {"schema_version":"1.0","summary":{"skills":len(files),**counts},"skills":files}
