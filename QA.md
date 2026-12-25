# QA handoff (exact new revision signoff required)
1. Check PRD risk boundaries against README and implementation.
2. Run `python -m unittest discover -s tests -v` and `python evals/run.py` at the exact commit.
3. Try malformed YAML, excessive inputs, symlink escapes, encoded traversal; inspect privacy of JSON and error handling.
4. Verify example, script entrypoint and installable console command; review local vs remote CI evidence independently.
5. Critical PM: reject claims of enforcement, certification or detector accuracy; ensure feature is useful for before-install review.
6. Verify installed CheddarSeal command and import coexist with a separately installed unrelated-name stub; wheel allowlist must reject legacy names.
7. Record exact commit hash, environment, commands, failures and disposition. Do not approve a new revision until independent reviewer signs off; verify exact public source separately. No package-registry release or production deployment is claimed.
