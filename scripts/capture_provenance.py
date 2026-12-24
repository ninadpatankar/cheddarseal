"""Minimal local dependency inventory. Never capture direct_url, environment vars, or host paths."""
from __future__ import annotations
import argparse
import hashlib
import importlib.metadata as md
import json
import platform
from pathlib import Path
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
PACKAGES = {"PyYAML": ("6.0.3", "runtime"), "setuptools": ("84.2.1", "build"), "wheel": ("0.48.0", "build-tool"), "pip": ("26.3", "build-tool")}
ACTION_PINS = {"actions/checkout": "3d3c42e5aac5ba805825da76410c181273ba90b1", "actions/setup-python": "6d4fd22b20465ccc0f7354476588e8df7c9ca0e0"}

def sha(data):
    return hashlib.sha256(data).hexdigest()

def collect(profile):
    result=[]
    required = PACKAGES if profile == "local" else {"PyYAML": ("6.0.5","runtime"), "setuptools": ("84.2.1","build"), "pip": ("26.3.1","build-tool")}
    for name, (version, role) in required.items():
        dist=md.distribution(name)
        if dist.version != version:
            raise ValueError(f"{name}: observed version differs from local replay constraint")
        license=dist.metadata.get("License-Expression") or dist.metadata.get("License")
        if license != "MIT":
            raise ValueError(f"{name}: unsupported or unknown primary license")
        license_files=[]
        for f in dist.files or []:
            rel=str(f)
            if ".dist-info/licenses/" in rel and Path(rel).name in ("LICENSE","LICENSE.txt") and "/src/" not in rel and "/_vendor/" not in rel:
                license_files.append({"name":Path(rel).name,"sha256":sha(dist.locate_file(f).read_bytes())})
        if not license_files:
            raise ValueError(f"{name}: primary license file missing")
        result.append({"name":name, "version":version, "role":role, "license":license,
                       "requires_python":dist.metadata.get("Requires-Python"),
                       "primary_license_files":sorted(license_files,key=lambda x:x["name"])})
    return result

def inventory_vendored():
    from email import message_from_bytes
    import re
    records=[]
    for parent in ("setuptools","pip"):
        dist=md.distribution(parent)
        files=list(dist.files or [])
        licenses=[]
        for file in files:
            name=str(file)
            if "_vendor" in name and any(Path(name).name.upper().startswith(prefix) for prefix in ("LICENSE","COPYING","NOTICE","AUTHORS")):
                # Relative package path only, never host filesystem location.
                licenses.append({"relative_package_path":name,"sha256":sha(dist.locate_file(file).read_bytes())})
        children=[]
        for file in files:
            name=str(file)
            if "_vendor/" in name and name.endswith("/METADATA"):
                m=message_from_bytes(dist.locate_file(file).read_bytes())
                expression=m["License-Expression"]
                legacy=m["License"]
                children.append({"name":m["Name"],"version":m["Version"],"license_expression":expression,
                                 "legacy_license":legacy if legacy and len(legacy)<=80 else None,
                                 "license_review":"pending" if not expression else "metadata_only"})
            elif name.endswith("/_vendor/vendor.txt"):
                for line in dist.locate_file(file).read_text().splitlines():
                    match=re.fullmatch(r"\s*([A-Za-z0-9_.-]+)==([A-Za-z0-9_.+-]+)\s*",line)
                    if match:
                        children.append({"name":match[1],"version":match[2],"license_expression":None,"legacy_license":None,"license_review":"pending"})
        records.append({"parent":parent,"components":sorted(children,key=lambda x:x["name"].lower()),
                        "notice_files":sorted(licenses,key=lambda x:x["relative_package_path"]),
                        "scope":"bundled metadata and notice-file hashes, not complete license adjudication"})
    return records

OWN_WHEEL_ENTRIES = frozenset({
    "cheddarseal/__init__.py", "cheddarseal/__main__.py", "cheddarseal/cli.py", "cheddarseal/lint.py",
    *("cheddarseal-0.1.1.dist-info/"+p for p in ("METADATA","RECORD","WHEEL","entry_points.txt","licenses/LICENSE","top_level.txt"))
})
def validate_wheel_names(names):
    if len(names)!=len(OWN_WHEEL_ENTRIES) or set(names)!=OWN_WHEEL_ENTRIES:
        raise ValueError("unexpected, missing, or duplicate wheel entries")
def validate_entry_points(data):
    from configparser import ConfigParser
    config = ConfigParser(interpolation=None, strict=True)
    config.optionxform = str
    config.read_string(data.decode("utf-8"))
    if config.sections() != ["console_scripts"] or dict(config["console_scripts"]) != {"cheddarseal":"cheddarseal.cli:main"} or config.defaults():
        raise ValueError("unexpected, missing, or colliding console entrypoint")

def inspect_wheel(path):
    with zipfile.ZipFile(path) as z:
        names=z.namelist()
        validate_wheel_names(names)
        metadata_name=next(n for n in names if n.endswith(".dist-info/METADATA"))
        from email import message_from_bytes
        m=message_from_bytes(z.read(metadata_name))
        if m["Name"] != "cheddarseal" or m["Version"] != "0.1.1" or m["License-Expression"] != "MIT":
            raise ValueError("wheel metadata mismatch")
        if not any(n.endswith(".dist-info/licenses/LICENSE") for n in names):
            raise ValueError("own MIT license not included")
        if any(not (n.startswith("cheddarseal/") or ".dist-info/" in n) for n in names):
            raise ValueError("unexpected wheel content")
        validate_entry_points(z.read("cheddarseal-0.1.1.dist-info/entry_points.txt"))
        if z.read("cheddarseal-0.1.1.dist-info/top_level.txt").decode("utf-8").strip() != "cheddarseal":
            raise ValueError("unexpected top-level import")
        actual=m.get_all("Requires-Dist") or []
        if actual != ["PyYAML<7,>=6.0.5"]:
            raise ValueError("wheel runtime declaration changed")
        return {"filename":path.name,"sha256":sha(path.read_bytes()),"file_count":len(names),
                "requires_dist":actual,"own_license":"MIT","third_party_code_bundled":False,
                "entries":[{"name":n,"sha256":sha(z.read(n))} for n in sorted(names) if not n.endswith("/")]}

def bom(packages, artifact, vendor_records, libyaml, qualified):
    components=[]
    for p in packages:
        components.append({"type":"library","name":p["name"],"version":p["version"],
                           "bom-ref":"pypi:"+p["name"]+"@"+p["version"],
                           "licenses":[{"license":{"id":p["license"]}}],
                           "properties":[{"name":"inventory:role","value":p["role"]}]})
    for n,v in ACTION_PINS.items():
        components.append({"type":"application","name":n,"version":v,"bom-ref":"github:"+n+"@"+v,
                           "properties":[{"name":"inventory:role","value":"ci-action"},
                                         {"name":"inventory:license-verification","value":"primary source notices separate; whole runner not attested"}]})
    for parent in vendor_records:
        for v in parent["components"]:
            components.append({"type":"library","name":v["name"],"version":v["version"],
                               "bom-ref":"vendored:"+parent["parent"]+":"+v["name"]+"@"+v["version"],
                               "properties":[{"name":"inventory:role","value":"build-tool-vendored"},
                                             {"name":"inventory:license-verification","value":v["license_review"]}]})
    yaml_ref="pypi:PyYAML@"+next(p["version"] for p in packages if p["name"]=="PyYAML")
    lib_ref="embedded:libyaml@"+libyaml
    components.append({"type":"library","name":"LibYAML","version":libyaml,"bom-ref":lib_ref,
                       "licenses":[{"license":{"id":"MIT"}}],
                       "externalReferences":[{"type":"license","url":"https://github.com/yaml/libyaml/blob/"+libyaml+"/License"}],
                       "properties":[{"name":"inventory:role","value":"runtime-native-extension-backend"},
                                     {"name":"inventory:qualification","value":"qualified_ci_runtime" if qualified else "local_below_runtime_floor"}]})
    return {"bomFormat":"CycloneDX","specVersion":"1.6","version":1,
            "metadata":{"component":{"type":"application","name":"cheddarseal","version":"0.1.1",
                                     "bom-ref":"application:cheddarseal@0.1.1",
                                     "hashes":[{"alg":"SHA-256","content":artifact["sha256"]}],
                                     "licenses":[{"license":{"id":"MIT"}}]},
                        "properties":[{"name":"inventory:scope","value":"observed local top-level runtime/build tools and pinned CI actions; not full transitive or vendored inventory; schema not independently validated"}]},
            "components":components,"dependencies":[{"ref":"application:cheddarseal@0.1.1","dependsOn":[yaml_ref]},{"ref":yaml_ref,"dependsOn":[lib_ref]},{"ref":lib_ref,"dependsOn":[]}]}

def main():
    p=argparse.ArgumentParser();p.add_argument("--wheel",type=Path,required=True);p.add_argument("--out",type=Path,required=True);p.add_argument("--profile",choices=("local","ci"),default="local");p.add_argument("--wheel-inputs",type=Path);args=p.parse_args()
    packages=collect(args.profile)
    import yaml
    from yaml import _yaml
    libyaml=_yaml.get_version_string()
    if args.profile=="ci" and libyaml!="0.2.6":
        raise ValueError("unexpected LibYAML version for reviewed hosted wheel")
    # pip inspect is parsed in memory; never persist direct_url or other raw metadata.
    inspection=json.loads(subprocess.run([sys.executable,"-m","pip","inspect","--local"],capture_output=True,text=True,check=True).stdout)
    observed={row["metadata"]["name"].lower():row["metadata"]["version"] for row in inspection["installed"]}
    if any(observed.get(p["name"].lower())!=p["version"] for p in packages):
        raise ValueError("pip inspect disagrees with importlib.metadata")
    input_artifacts=[]
    if args.profile=="ci":
        if platform.python_implementation()!="CPython" or platform.system()!="Linux" or platform.machine()!="x86_64" or sys.version_info[:2] not in {(3,11),(3,12),(3,13)}:
            raise ValueError("unexpected CI Python/OS/architecture")
        if args.wheel_inputs is None:
            raise ValueError("CI requires dependency wheel input evidence")
        expected_hashes={
            "setuptools-84.2.1-py3-none-any.whl":"ca140b45d5325a9478f880e351484f62fef15f336462e449ca0c03c873d589c2",
            "pip-26.3.1-py3-none-any.whl":"5a08f47025d7d2502ca1434017098ba9ad26ab253cbfde8065aa4accc0d22afb",
        }
        py_tag=f"cp{sys.version_info.major}{sys.version_info.minor}"
        expected_yaml_hash={
            "cp311":"de71486f7196b2a0300b1df9688baefd98f4795ef18d9b67d0b284a62bec6fae",
            "cp312":"16aa9de7f6e3f71936a4bd131b00fe968a35c5964ae7a2af6395c69686860426",
            "cp313":"7ff4001d34d9ff63ad938638843db68848258d6c7f5d3590b2fd95ace847002e",
        }[py_tag]
        input_artifacts=[{"filename":w.name,"sha256":sha(w.read_bytes())} for w in sorted(args.wheel_inputs.glob("*.whl"))]
        set_rows=[w for w in input_artifacts if w["filename"]=="setuptools-84.2.1-py3-none-any.whl" and w["sha256"]==expected_hashes[w["filename"]]]
        pip_rows=[w for w in input_artifacts if w["filename"]=="pip-26.3.1-py3-none-any.whl" and w["sha256"]==expected_hashes[w["filename"]]]
        yaml_rows=[w for w in input_artifacts if w["filename"].lower().startswith(f"pyyaml-6.0.5-{py_tag}-{py_tag}-") and "x86_64" in w["filename"] and "manylinux" in w["filename"] and w["sha256"]==expected_yaml_hash]
        if len(input_artifacts)!=3 or len(set_rows)!=1 or len(yaml_rows)!=1 or len(pip_rows)!=1:
            raise ValueError("CI dependency inputs do not match exact name/platform/hash review")
        # Verify the actual installed project's Python module bytes against the replayed wheel.
        project=md.distribution("cheddarseal")
        with zipfile.ZipFile(args.wheel) as z:
            for name in z.namelist():
                if name.startswith("cheddarseal/") and not name.endswith("/"):
                    if sha(project.locate_file(name).read_bytes())!=sha(z.read(name)):
                        raise ValueError("installed project module differs from replayed wheel")
    
    workflow=yaml.safe_load((ROOT/".github/workflows/ci.yml").read_text())
    steps=workflow["jobs"]["test"]["steps"]
    actual=[step["uses"] for step in steps if "uses" in step]
    expected=[name+"@"+rev for name,rev in ACTION_PINS.items()]
    if actual!=expected:
        raise ValueError("CI exact parsed action pins differ from reviewed input")
    vendor_records=inventory_vendored()
    artifact=inspect_wheel(args.wheel)
    evidence={"profile":args.profile,"scope":"observed top-level subset only","runtime_qualified":args.profile=="ci","libyaml_version":libyaml,"dependency_input_artifacts":input_artifacts,"pip_inspect_schema":inspection.get("version"), "python":platform.python_version(),"os":platform.system(),"architecture":platform.machine(),
              "packages":packages,"vendored_inventory":vendor_records,"complete_license_review":False,"artifact":artifact,"action_pins":ACTION_PINS,
              "limitations":["Local PyYAML 6.0.3 is below the candidate runtime floor; local test runs are compatibility regression only." if args.profile=="local" else "This CI evidence covers this runner only, not the entire matrix.",
                            "No external dependency distributions downloaded locally, no dependency archive hashes available." if args.profile=="local" else "CI input archives verified against reviewed hashes.",
                            "This runtime inventory records observed metadata and notice digests; external build/tool license review is separate and the runner is not fully attested.",
                            "CycloneDX-shaped JSON not validated against official schema; no claim of compliance, SLSA or signed attestation."]}
    args.out.mkdir(parents=True,exist_ok=True)
    for name, record in (("observed-"+args.profile+".json",evidence),("bom.cdx.json",bom(packages,artifact,vendor_records,libyaml,args.profile=="ci"))):
        (args.out/name).write_text(json.dumps(record,indent=2,sort_keys=True)+"\n")
if __name__=="__main__":
    main()
