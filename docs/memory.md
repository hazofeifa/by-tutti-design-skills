# Evolutive design memory / Memoria evolutiva (v2.6)

The optional `bytutti memory` CLI stores user-reported decisions in a private local SQLite database. It recalls only explicitly confirmed decisions relevant to the current case. It does not train a model, synchronize chats, access prior conversations, automatically confirm suggestions, edit artwork or publish your data.

## Private location

By default the database is `~/.by-tutti/memory.sqlite3`. Use `--db /path/outside/repo/memory.sqlite3` before the subcommand to select an alternative. The tool refuses a path in a source checkout or a symlink database. It creates a new database exclusively (will never overwrite an existing one). It uses owner-only permissions on newly created files/directories where the OS supports POSIX permissions; existing directory permissions and Windows ACLs are the user's responsibility. The database is **not encrypted**. Store it in a private folder, outside shared/public repositories. Avoid customer names, credentials or unnecessary personal data; use non-sensitive local identifiers. Private backups should use an appropriate OS/SQLite backup method; do not copy a live database during writes.

## Workflow

```bash
bytutti memory init
bytutti memory propose examples/memory/proposal.json
bytutti memory list
# Only after explicit authorization, record the actual evidence of approval:
bytutti memory approve demo-delicate-strokes --evidence "Fictional demo approval; not a real customer"
bytutti memory recall examples/memory/query.json
bytutti memory history demo-delicate-strokes
# If an established decision is no longer appropriate, explicitly retire it:
bytutti memory retire demo-delicate-strokes --evidence "Fictional demo retirement"
```

The example approval above is a synthetic demonstration, not permission to approve a real rule. A connected assistant must obtain the user's actual authorization of the lasting decision; do not infer global approval from one order. Retired records stay in the local history and are excluded from retrieval. The tool does not erase them or make claims about the authenticity of reported approval. A replacement proposal names the previous confirmed ID in supersedes, with identical scope, conditions and key; approval atomically retires the old record and confirms the new one. Proposed replacements do not hide active decisions. Stale replacements are rejected.

## Decision contract

| Field | Meaning |
|---|---|
| id | Unique non-sensitive identifier |
| scope | global, brand or order |
| scope_id | global for global scope; otherwise explicit brand/order ID |
| product, technique | Optional exact-match ID or null for any |
| key | Stable semantic rule identifier (e.g. stroke-weight) |
| value | Concise actual preference or rule |
| evidence | Source or correction actually observed |
| supersedes | Earlier confirmed ID with identical selector or null |

Status transitions: proposed → confirmed → retired; proposed → retired is also supported. No automatic promotion based on frequency, repetitions, or technical PASS. All records retain the event history with UTC timestamps and evidence. A rule can be applicable to a brand without being applicable to every product or technique. Use a distinct private database for unrelated studios when practical.

## Retrieval and precedence

The query contains schema_version 1, brand_id, order_id, product, technique (IDs or null), and current (map of explicit brief keys to text values). Matching requires exact ID equality for non-null conditions. No fuzzy matching or remote lookups.

1. Current explicit brief keys take precedence over stored rules.
2. Order scope beats brand, then global.
3. Within the same scope a more specific product/technique selection wins.
4. Equal-ranked identical values are coalesced; conflicting values are returned as unresolved with no suggestion for that key.
5. Proposed, retired, mismatched brand/order and unrelated product/technique records do not influence suggestions.

Recall returns advisory suggestions with sources, approval evidence, conflicts, ignored current-key overrides and shadowed IDs. Values are free text; this engine cannot judge semantic conflicts across different keys or override visual constraints. A compatible assistant must review every suggestion against the actual brief, exact text, locked elements, technique and permitted changes. No result modifies the brief.

## Orchestration integration

Include the `memory` feature in the workflow job. After art direction completes, the design-memory role becomes ready. Generate its handoff and matching private memory in one local command:

```bash
bytutti memory packet state-1.json examples/memory/query.json
```

The query order must be null or equal to the orchestration case ID; supplied technique must exist in the job. The packet uses the case order ID, the original immutable context and the relevant suggestions. Evaluate them against the current brief before recording an approved_preferences receipt via `bytutti orchestrate submit`. Do not blindly approve or copy a conflict. This command does not complete the stage or alter the state. The existing `bytutti evaluate feedback` is unchanged: it validates legacy feedback structures rather than writing to the memory database. Transfer useful earlier feedback deliberately via proposal/approval; no bulk automatic promotion.

## Limits and privacy

- Local SQLite transactions protect updates, not malicious tampering. The database is not a signed audit trail.
- One explicit init is required; read-only commands never create a database. Maximum 10,000 decision records; review scope and archive privately before starting a new store.
- CLI commands print JSON to stdout; reports may contain private rules, scope IDs and evidence. Do not publish these outputs or DB files. All public examples are fictional.
- No new dependencies or API key required; no network calls. No direct integration with ChatGPT's persistent memory or other chats. To use another device, deliberately transfer a private backup and select it with --db.
- The tool records evidence of user-reported decisions, not model fine-tuning or automatic creative learning.

## Continuous learning / Aprendizaje continuo (v2.10)

Enable the additive learning extension explicitly on a private database (after making a private backup if it already contains real data). Existing v1 decisions and events are untouched; the base schema version remains 1. New databases also require this opt-in. Use the current toolkit for all writes: older versions do not enforce stale-learning approval guards.

```bash
bytutti memory learning-init
bytutti memory feedback examples/memory/feedback-1.json
bytutti memory feedback examples/memory/feedback-2.json
bytutti memory learning-review fictional-brand
# Copy the current candidate_id from the report, review its actual source,
# and provide a fresh identifier for the proposed memory rule.
bytutti memory learning-stage fictional-brand CANDIDATE_SHA256 demo-strokes
bytutti memory learning-provenance demo-strokes
# Only when the user explicitly confirms the scope/value:
bytutti memory approve demo-strokes --evidence "Actual explicit approval of this exact scope and value"
bytutti memory learning-history fictional-brand
```

Feedback is a **user-reported observation**, not a rule or an authorization to store customer data. The strict JSON fields are schema_version (1), id, case_id, brand_id, product, technique, key, value, kind, reuse, evidence. IDs are non-sensitive; product and technique can be null. Record the intended correction or accepted criterion as value, not the unwanted error. Use minimal evidence or a private reference, not full chats, client names, photos, invoice data or credentials.

| Classification | Meaning |
|---|---|
| order-only | A one-off correction or approval. Never generalized. |
| potential | A correction/approval explicitly selected for learning review; requires matching value across at least two distinct cases with known product and technique. |
| explicit | A reported, explicitly enduring preference; kind must be preference. Can propose even with one case or a broad brand scope if truly requested. |
| rejection | A reported objection to reuse of the value; flagged as conflicting evidence. No automatic deletion. |

Only the latest reusable observation per case and exact selector counts; multiple attempts in a single order cannot inflate support. Compare exact brand, product, technique and rule key; competing values or matching-value rejection block a candidate. A known active different rule requires an explicitly named supersedes ID; multiple active rules require manual review. No global rules are generated. One proposal is staged per evidence fingerprint. New evidence or changed active decisions invalidate a stale candidate or pending approval. Provenance retrieves the exact supporting private observations. An explicitly approved durable instruction can provide approval evidence without asking again if scope and value were already authorized; ordinary approval of an individual design cannot.

Candidate statuses are READY_FOR_REVIEW, INSUFFICIENT_EVIDENCE, CONFLICT_REVIEW, REPLACEMENT_REVIEW, ALREADY_CONFIRMED and STAGED. Staging is a proposal, not confirmation. If feedback conflicts, reconcile it with the user and use the existing explicit decision workflow when a durable choice has actually been made. Retain rejected/obsolete proposals as history. The current brief and locked elements still prevail at recall. The extension is local, optional, unencrypted, not model training and not a background listener. No private state is published or retrieved from other chats automatically.
