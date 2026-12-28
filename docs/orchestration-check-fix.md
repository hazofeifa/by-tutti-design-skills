# v2.17.1 — operation journal check regression

The [community report by John6666](https://discuss.huggingface.co/t/separating-ai-design-skills-from-local-file-processing-by-tutti-design-skills/194624/2) identified that a read-only workflow report
could pass digital checks but fail when recorded by `orchestrate check` with
`Technical check set differs from plan`.

## Reproduction and cause

Reproduced locally on v2.17.0 using only the public synthetic demo assets:

| Same 60 × 45 mm vector brief | Plan IDs | Actual IDs | Journal |
|---|---|---|---|
| With vectorize operation | skill_structure, svg_preflight | skill_structure, processing_files, svg_preflight | Error; no new state |
| Existing SVG without operation | skill_structure, svg_preflight | skill_structure, svg_preflight | Digital result recorded; QA ready |

Operation-dependent review and file-check rows were emitted before the normal
checks, but absent from the planner. The journal correctly refused the mismatched
ordered list. The same gap affected packaging, ICC and resampling rechecks.

## Correction and regression coverage

The workflow plan includes the operation rows in execution order. It distinguishes
creation from read-only rechecks: only creation includes `local_processing`.
The runner consumes the same plan and does not execute checks already recorded
by the operation prelude. The journal's strict length/order/status, report-hash,
artifact and final-QA validations remain unchanged. No new dependency or skill
is added; the library retains 18 skills and 24 dispatcher commands.

Tests first reproduced the error before the correction. Regressions verify:

- The vector pair records a passing result and unlocks QA without modifying files.
- Packaging prototype, ICC physical-proof and resampling reviews are recorded
  while the technical step remains pending and production approval remains false.
- Missing operation files record a blocked result rather than crashing the journal.
- Dropped, reordered, duplicate or unexpected rows are still rejected, even when
  the supplied report and its fingerprint are made consistent with that alteration.
- Creation/recheck planned check order matches the emitted successful report.
- CLI checks preserve the input state and artifact bytes. The installed package
  exercises vector, packaging/SVG optimization, ICC and resampling journal cases
  in temporary directories in the full nine-job CI matrix.

Commands after installing the package/build tools:

```text
python -m unittest discover -s tests -v
python scripts/evaluate_routes.py
python scripts/check_malformed_inputs.py --installed
python scripts/smoke_local_processing.py
python scripts/smoke_orchestration.py
python -m tools.distribution doctor
python -m tools.distribution validate
python scripts/build_release.py dist/orchestration-fix
```

Use a new bundle directory. Release publication follows passing PR and merged-main
CI; the tagged workflow runs tests and builds assets again before publication.

Local verification on macOS / Python 3.12.16 passed 332 unit/regression tests,
94/94 routing cases and 745 malformed-input corpus invocations in source and
fresh installed-wheel modes. Installed journal CLI checks for all four cases,
existing processing checks, the 18-skill resources, ZIPs, dependency consistency
and SHA256SUMS passed. The new mode-order regression also caught an intentionally
inverted creation/recheck condition, which was restored before the final run.
Remote CI results are verified separately in the PR and tagged release.

## Compatibility and limits

The corrected operation plan changes the immutable fingerprint for briefs with
operations. Preserve older snapshots and start a new case with reviewed upstream
receipts; do not delete operations to bypass the error or overwrite input state
files with redirected command output. No private snapshot is automatically changed.
Cases without operations retain their existing plan; schema version 1 is unchanged.

The fix records technical evidence and pending reviews. It does not execute
operations from `orchestrate check`, authenticate artifact creation history,
validate the truth of synthetic/manual receipts, approve physical prototypes or
perform real printer/cutter tests. All regression material is synthetic; no
external image calls or customer data were used. Community announcement drafts
remain unpublished.
