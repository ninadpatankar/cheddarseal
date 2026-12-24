# Third-party dependency scope and notices

CheddarSeal's release scope is its own original MIT-licensed source, documentation, synthetic fixtures, and optionally its own wheel. The project imports PyYAML as a separately installed runtime dependency and does not bundle PyYAML, LibYAML, build tools, runner code, GitHub Actions, or any dependency distributions. Do not redistribute a wheelhouse, container image, modified dependency, CI bundle, or generated third-party code under this notice; review the additional distribution obligations first.

## Direct dependency and pinned tooling

| Component | Scope | License | Primary source |
|---|---|---|---|
| PyYAML 6.0.5 | Runtime; no declared mandatory transitive Python dependencies | MIT | [license at 6.0.5](https://github.com/yaml/pyyaml/blob/6.0.5/LICENSE) |
| LibYAML 0.2.6 | Native C backend measured in pinned PyYAML Linux wheels | MIT | [license at 0.2.6](https://github.com/yaml/libyaml/blob/0.2.6/License) |
| setuptools 84.2.1 | Build only | MIT, with separate licenses for vendored code | [exact release](https://github.com/pypa/setuptools/tree/v84.2.1) |
| pip 26.3.1 | Build only | MIT, with separate licenses for vendored code | [exact release](https://github.com/pypa/pip/tree/26.3.1) |
| actions/checkout | External CI, pinned | MIT, with separate licenses for its dependencies | [exact pin](https://github.com/actions/checkout/tree/3d3c42e5aac5ba805825da76410c181273ba90b1) |
| actions/setup-python | External CI, pinned | MIT, with separate licenses for its dependencies | [exact pin](https://github.com/actions/setup-python/tree/6d4fd22b20465ccc0f7354476588e8df7c9ca0e0) |

The Linux CPython 3.11–3.13 wheel input hashes are fixed in [ci-lock.txt](ci-lock.txt). Historical local compatibility profile (PyYAML 6.0.3/LibYAML 0.2.5) is below the actual runtime floor, which is why that profile alone does not qualify the current release. The pinned external CPython 3.12 artifacts were also checked against their wheel metadata and license notices; PyYAML's recorded MIT notice identifies Ingy döt Net and Kirill Simonov and links above retain the native backend's separate MIT attribution. The PyYAML input wheel itself is not redistributed.

## Build-tool vendored licenses

The exact build-wheel archives were inspected, including separate vendored notices and installed metadata; none of these tools or their vendored components is shipped in CheddarSeal's wheel.

- setuptools 84.2.1 vendors `autocommand` (LGPLv3), `importlib_metadata` (Apache-2.0), `packaging` (Apache-2.0 OR BSD-2-Clause), and the following MIT components: backports.tarfile, jaraco.context, jaraco.functools, jaraco.text, more-itertools, platformdirs, tomli, wheel, zipp. Its generated validation tooling includes separate MPL-2.0 (validate-pyproject) and BSD-3-Clause (fastjsonschema) notices. See its [vendored files](https://github.com/pypa/setuptools/tree/v84.2.1/setuptools/_vendor) and [validation notices](https://github.com/pypa/setuptools/tree/v84.2.1/setuptools/config).
- pip 26.3.1 vendors MIT components (platformdirs, pyproject-hooks, rich, setuptools/pkg_resources, tomli, tomli-w, truststore, urllib3); Apache-2.0 components (CacheControl, distro, msgpack, requests); BSD-3-Clause components (idna, pygments); packaging (Apache-2.0 OR BSD-2-Clause); distlib (Python license terms); certifi's certificate bundle (MPL-2.0); resolvelib (ISC). See its [exact vendor inventory and notices](https://github.com/pypa/pip/tree/26.3.1/src/pip/_vendor).
- For the pinned external actions, all 24 checkout and 46 setup-python production lock entries reconcile to their exact upstream license cache entries. The caches/locks are in the exact pinned trees linked above. External license families include MIT, ISC, Apache-2.0, BSD-3-Clause, BlueOak-1.0.0 and 0BSD. Some cache classifications are less specific than lock metadata (e.g. HTTP-client MIT text is labeled "other"); protobuf runtime combines Apache-2.0 and BSD-3-Clause per its [package notice](https://www.npmjs.com/package/%40protobuf-ts/runtime), and @nodable/entities declares MIT in both its lock and cache but the cache only records an MIT statement, not a full text. These external actions are referenced, not redistributed.

The project wheel's exact allowlist admits only four project modules and six project metadata/own-license entries. Runtime and build-tool evidence JSON is deliberately a bounded, observed inventory, not a complete runner-image SBOM or an official compliance attestation. Re-review if the release distribution expands or a dependency/action pin changes.
