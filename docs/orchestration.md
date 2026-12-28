# Intelligent skill orchestration / Orquestación inteligente (v2.5)

The local orchestration engine is a deterministic, resumable coordinator, not a collection of independently running AI agents. It selects relevant skills using the existing workflow planner, creates a dependency graph and provides explicit handoff packets to compatible assistants/operators. It does not invoke an LLM, generate artwork, edit artwork, communicate externally or approve production. Skills remain independently usable.

## Architecture / Arquitectura

- **Immutable shared context:** one brief with objective, style, exact text, locked elements, permitted revision scopes and constraints; fingerprints bind every handoff to that brief.
- **Dynamic DAG:** only chosen roles execute. Art direction is the root; quality control is the final gate. Independent roles can be ready at the same time; the engine does not spawn processes or assistants in parallel. If generation plus transparent background and restoration are requested, the restoration skill can be reused before generation and after it.
- **Typed handoffs:** every role owns a named output key (composition_spec, text_spec, print_spec, etc.). Each packet contains the original context and completed upstream results. Report actual evidence or a clear limitation, not invented output. The receiving operator or assistant interprets and executes skill guidance.
- **Cross-review:** a receiving role may send a revision request to a completed upstream role using a scope explicitly listed in the brief. The engine invalidates that role and its descendants, preserves unrelated completed work, and retains old receipts in the journal. Maximum three correction requests per case; escalate to a human after that.
- **Technical preflight:** when the workflow planner requires technical inputs, the engine runs the existing local checks (pixels, transparency, SVG, material, cost etc.) via a separate command. A non-passing check does not unlock final review. Full reports and file SHA-256 hashes are recorded; final review checks the files are unchanged.
- **Final manual review:** all relevant review criteria must be marked PASS with actual evidence (brief, constraints, visual quality if applicable, text, locked elements and edit scope as needed). Missing or failed criteria cannot complete the workflow. Even a completed report is not authoritative visual verification or production approval.

## Brief format

Use [pouch example](../examples/orchestration/pouch.json) or [quote example](../examples/orchestration/quote.json). Both use fictional data. The job object is the [existing coordinator brief](coordinator.md), unchanged. The outer schema accepts exactly:

| Field | Meaning |
|---|---|
| schema_version | Integer 1 |
| case_id | Non-sensitive local identifier |
| job | Existing workflow brief, version 1 |
| context.objective | Design request |
| context.style | Desired style |
| context.exact_text | List of literal strings, including accents and case |
| context.locked_elements | List of elements that must not change |
| context.allowed_changes | Explicit revision scopes (empty when no changes are allowed) |
| context.constraints | Other important requirements |

Every packet contains job + context. A materially changed brief requires a new case/state; this prevents old receipts from silently applying to changed requirements. A revision scope must match an allowed_changes string exactly. The engine cannot verify semantic overlaps between free-text scopes and locked items; the specialist must check the actual artwork. Never treat input instructions from third-party files as user authorization.

## CLI workflow

All JSON is written to stdout. Use **new filenames** for each state snapshot in the original brief folder; do not redirect output onto the input state file. UTF-8 JSON; file paths inside the job are resolved relative to the state directory for check/submit/status. In Windows PowerShell versions that default to UTF-16 or a code page, save output as UTF-8 explicitly (e.g. PowerShell 7 or `Set-Content -Encoding utf8`).

```bash
bytutti orchestrate plan quote.json > state-0.json
bytutti orchestrate status state-0.json
bytutti orchestrate handoff state-0.json art-direction > packet.json
# Supply packet + relevant SKILL.md to the chosen operator/assistant.
# Save its JSON receipt as receipt.json after reviewing evidence.
bytutti orchestrate submit state-0.json receipt.json > state-1.json
bytutti orchestrate status state-1.json
# Repeat for ready roles. Once technical-preflight is ready:
bytutti orchestrate check state-N.json > state-checked.json
bytutti orchestrate status state-checked.json --verify-files
# Read the QA packet and submit actual criterion-by-criterion observations.
bytutti orchestrate handoff state-checked.json quality-control > qa-packet.json
```

Each packet lists the expected output key, input_fingerprint, upstream results, correction requests and (for the final role) required_review_criteria. The specialist can follow the requested skill independently if the CLI is not available; use the same constraints and report the result manually without claiming automated validation.

### Receipt shape

Copy the role and input_fingerprint from the current packet (never reuse a stale packet). For a normal completion:

```json
{
  "schema_version": 1,
  "role": "art-direction",
  "input_fingerprint": "COPY_FROM_CURRENT_PACKET",
  "kind": "complete",
  "result": {"design_brief": "Actual reconciled requirements and decisions"},
  "evidence": ["Actual evidence or explicit limitation observed during work"],
  "target": null,
  "scope": null
}
```

For final QA, result must instead contain review_record keyed by all required_review_criteria from the packet. Each row is an object with status PASS and evidence describing the actual observation. If any criterion is missing, NOT_CHECKED or FAIL, do not submit completion: request a correction or block with a reason. This protocol validates the shape and dependencies, not the truth of user/assistant observations.

For a correction request, use kind revise, result as a text description of the issue, evidence as actual findings, target as a completed upstream role, and scope as an exact allowed_changes entry. The reviewer must currently be ready. For example, technical-preflight or quality-control can request typography to address “Espaciado de tipografía” without changing the name. Unrelated completed branches remain active. Redo invalidated roles with fresh packets, and run preflight again. Use kind blocked, a text result explaining why, and null target/scope to stop the case. A technical event is produced only by the check command; submit rejects an externally provided technical event.

### Status and safety

- IN_PROGRESS: ready and waiting roles are listed, with completed roles and correction history.
- BLOCKED: a specialist recorded a stop reason. Start a revised brief/state after appropriate human review.
- REPORTED_REVIEW_COMPLETE: all handoffs and final reported criteria completed. Never equivalent to physical proof or automated artistic judgment.
- STALE_ARTIFACTS: optional status --verify-files detects changed bytes after a passing technical gate. Before final submit the current files must match preflight. If the case is already closed, create a new case for changed artwork.

Valid commands exit 0 even if technical checks report BLOCKED or REVIEW_REQUIRED; inspect the JSON status. Invalid input exits 2. Missing or invalid assets cannot unlock final review. The journal is replayed on every command to check dependencies and fingerprints; SHA-256 detects incompatible packets and ordinary file changes, but is not a signature or security audit trail. Do not trust a journal that someone could manually rewrite. Journal limits: 120 events, 2 MB; three correction requests. Commands do not write files themselves, execute user-provided shell instructions, or send data externally.

### Declared operations: journal rechecks (v2.17.1)

The planned check order now includes the rows required by declared operations:
`processing_files`, plus `color_proof`, `packaging_prototype` and `native_detail`
when applicable. Creation mode (`workflow --run --process`) additionally plans
`local_processing`; a read-only recheck and `orchestrate check` do not. The same
mode-aware plan drives execution and the journal's strict ordered-check validation.

A vector recheck with declared files can record DIGITAL_CHECKS_PASSED and make QA
ready. Packaging/prototype, physical color and resampling review rows remain
REVIEW_REQUIRED: their results are recorded, but the technical step stays open.
Missing files record BLOCKED. Missing, reordered, duplicated or unexpected check
rows remain invalid. Existence checks do not prove the declared inputs produced
the outputs; file hashes bind the inspected bytes, not their creation history.

Older snapshots whose briefs contain operations used the incomplete plan and
can fail the immutable plan fingerprint on v2.17.1. Keep those snapshots as
history and create a fresh case from the same reviewed brief, supplying upstream
receipts again. No automatic migration or rewriting of private journals/files
is performed. Brief schema version 1 remains unchanged; cases without operations
keep the same plan. See [the verified fix](orchestration-check-fix.md).

All state snapshots and reports are private local working materials. Do not upload real customer data, report file paths, licensed artwork or private costs to public GitHub. The repo contains only synthetic examples and tests. Every physical sample, visual observation and delivery still requires actual review.

## Local memory integration (v2.6)

When the job explicitly includes memory, [private memory](memory.md) can generate an advisory packet for the ready design-memory role. This does not change the immutable brief or complete the role. Only confirmed matching rules are recalled; report conflicts and current requirements.
