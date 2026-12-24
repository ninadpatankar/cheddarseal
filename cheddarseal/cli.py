import argparse
import json
import sys
import tomllib
from pathlib import Path

from . import __version__
from .lint import scan, _declared_tools, PERMISSIONS

def _load_policy(path):
    with path.open("rb") as handle:
        data = handle.read(65537)
    if len(data)>65536:
        raise ValueError("Policy exceeds size limit.")
    raw = tomllib.loads(data.decode("utf-8"))
    if set(raw)!={"tools","permissions"}:
        raise ValueError("Policy must contain tools and permissions arrays.")
    if not isinstance(raw["tools"], list):
        raise ValueError("Policy tools must be an array.")
    tools = set(_declared_tools(raw["tools"]))
    perms = raw["permissions"]
    if not isinstance(perms,list) or any(not isinstance(p,str) or p not in PERMISSIONS for p in perms):
        raise ValueError("Invalid policy permissions.")
    return {"tools":tools,"permissions":set(perms)}

def main(argv=None):
    parser = argparse.ArgumentParser(description="Offline linting of agent SKILL.md directories")
    parser.add_argument("directory",type=Path)
    parser.add_argument("--policy",type=Path,help="Trusted TOML allowlist")
    parser.add_argument("--format",choices=("text","json"),default="text")
    parser.add_argument("--strict",action="store_true",help="Return failure on warnings as well as errors")
    parser.add_argument("--version",action="version",version=__version__)
    args = parser.parse_args(argv)
    if not args.directory.is_dir() or args.directory.is_symlink():
        parser.error("Directory must exist and not be a symlink.")
    try:
        policy = _load_policy(args.policy) if args.policy else None
        report = scan(args.directory,policy)
    except (OSError,ValueError,UnicodeError):
        print("Could not scan directory or parse policy safely.",file=sys.stderr)
        return 2
    if args.format=="json":
        print(json.dumps(report,sort_keys=True,indent=2,ensure_ascii=True))
    else:
        for row in report["skills"]:
            for finding in row["findings"]:
                print(f'{row["path"]!r}:{finding["line"]}: {finding["severity"].upper()} {finding["rule"]}: {finding["message"]}')
        summary=report["summary"]
        print(f'{summary["skills"]} skills; {summary["error"]} errors; {summary["warning"]} warnings')
    if not report["summary"]["skills"]:
        return 2
    if report["summary"]["error"] or (args.strict and report["summary"]["warning"]):
        return 1
    return 0
