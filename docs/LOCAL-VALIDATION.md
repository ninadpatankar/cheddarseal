# Validation and limitations

Historical evidence, before the project/import/package rename:

- Source revision `f8046f58e639eeeac8a738658ecf46545de0cc03` independently reviewed (21/21 unit tests, 9/9 executable acceptance checks). Synthetic examples only.
- Private GitHub source revision `7db81ba8e4452a4a57b7821d0e09e39a4fad1ad2`: GitHub Actions run `51583606600` independently checked from direct job logs: 3/3 successful jobs on CPython 3.11, 3.12 and 3.13, 25/25 tests and 9/9 checks in each. Each job reproduced identical project wheel bytes and measured PyYAML 6.0.5 with LibYAML 0.2.6. That evidence applies to the historic project name, not the new wheel bytes.

The original 0.1.1 naming and packaging milestone changed only the name, packaging checks and supporting documents. At that historical milestone, a local replay on CPython 3.12.16, using the exact reviewed PyYAML 6.0.5 (LibYAML 0.2.6), setuptools 84.2.1 and pip 26.3.1 wheel inputs, passed 26/26 unit tests and 9/9 checks; two clean builds produced the same 9,686-byte wheel (SHA-256 `7808ab17e9f8555cd7770c8983bd1670ec340b2ec18915917c012bfc1ee57755`). A fresh install outside the source directory exercised the console command, clean/risky examples, and confirmed a synthetic unrelated-name module and command were not overwritten. These are historical naming-milestone results, including the wheel size and hash; they are not evidence for the current maintenance candidate or a matrix-wide reproducibility guarantee.

The current maintenance increment corrects top-level Markdown fence matching and recognizes only LF, CRLF and CR as physical line endings. Its implementation candidate passed 34/34 unit tests and 9/9 executable acceptance checks locally on CPython 3.12.16. Independent technical review of that implementation candidate exercised 37 installed CLI probes, including all eight previously held separator cases; the technical checks passed. This evidence predates the final documentation-only clarification and does not establish exact final-revision hosted CI, full Markdown conformance, or general security.

Fresh hosted CI and exact-revision independent signoff are required for each new source revision. Historical runs do not prove a different commit. No package-registry or production deployment is claimed.

Reproduce the development path from a cloned checkout:

```sh
python -m pip install .
python -m unittest discover -s tests -v
python evals/run.py
cheddarseal --help
```

See `provenance/ci-lock.txt` for the reviewed Linux x86-64 wheel inputs and `provenance/THIRD-PARTY-NOTICES.md` for the source-only distribution scope. Reports are unsigned and the tool is not a security certification.
