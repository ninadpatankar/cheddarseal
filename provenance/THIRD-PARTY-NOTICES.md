# Dependency notices (local scope)

This artifact contains original MIT-licensed project source only. The produced wheel requires a compatible separately installed PyYAML package and does not redistribute it. Build tools are not shipped in the wheel.

| Component | Observed local version | Role | Top-level installed metadata/license | Upstream |
|---|---:|---|---|---|
| PyYAML | 6.0.3 | runtime | MIT | https://github.com/yaml/pyyaml |
| setuptools | 84.2.1 | build | MIT | https://github.com/pypa/setuptools |
| wheel | 0.48.0 | build tool | MIT | https://github.com/pypa/wheel |
| pip | 26.3 | build tool | MIT | https://github.com/pypa/pip |
| actions/checkout | pinned commit in CI | CI | Unverified locally | https://github.com/actions/checkout |
| actions/setup-python | pinned commit in CI | CI | Unverified locally | https://github.com/actions/setup-python |

See the sanitized machine-readable observed inventory for primary installed license file hashes. This is not a comprehensive notice if distributing the dependencies themselves. Build-tool vendored dependencies, CI action code and transitive execution environment are not audited here. Do not redistribute them based solely on this file. Independently verify their complete notices before such redistribution.

Candidate CI selects PyYAML 6.0.5 and setuptools 84.2.1 with reviewed wheel hashes. Local PyYAML 6.0.3 is below the raised runtime floor; PyYAML 6.0.5 license and complete bundled LibYAML notices must be checked from the actual installed wheel in hosted CI.

Hosted CI additionally pins pip 26.3.1 (MIT, https://pypi.org/project/pip/26.3.1/). LibYAML is the PyYAML C extension backend: MIT upstream https://github.com/yaml/libyaml/blob/0.2.6/License; local observed 0.2.5, strict CI expected 0.2.6. The dependency inventory explicitly links PyYAML to the measured native LibYAML version, not an independently downloaded LibYAML archive.
