# QA handoff (independent signoff pending)
1. Check PRD risk boundaries against README and implementation.
2. Run `python -m unittest discover -s tests -v` and `python evals/run.py` at the exact commit.
3. Try malformed YAML, excessive inputs, symlink escapes, encoded traversal; inspect privacy of JSON and error handling.
4. Verify example, script entrypoint and installable console command; review local vs remote CI evidence independently.
5. Critical PM: reject claims of enforcement, certification or detector accuracy; ensure feature is useful for before-install review.
6. Record exact commit hash, environment, commands, failures and disposition. Do not approve publication until independent reviewer signs off; no public release is claimed.
