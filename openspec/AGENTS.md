# CogneraSpec Instructions

Instructions for AI coding assistants using CogneraSpec for spec-driven development.

## TL;DR Quick Checklist

- Search existing work: `openspec spec list --long`, `openspec list` (use `rg` only for full-text search)
- Decide scope: new capability vs modify existing capability
- Pick a unique `change-id`: kebab-case, verb-led (`add-`, `update-`, `remove-`, `refactor-`)
- Scaffold with `openspec change new <change-id>` — the only supported scaffolding path; it writes `proposal.md`, `tasks.md`, and `specs/README.md` with the canonical formats
- Write deltas: use `## ADDED|MODIFIED|REMOVED|RENAMED Requirements`; give every requirement a `REQ-NNN` anchor and one `#### Scenario:` per distinct outcome, each ending with an `EVIDENCE acceptance-test:` line
- Validate: `openspec validate [change-id] --strict --no-interactive` and `openspec coverage [change-id]`; fix issues
- Tag human-only tasks in `tasks.md` with `[manual]` so automation can skip them
- Request approval: Do not start implementation until proposal is approved

## Three-Stage Workflow

### Stage 1: Creating Changes
Create a proposal to add features, make breaking changes (API, schema), change architecture or patterns, change behavior for performance, or update security patterns. Skip it for bug fixes that restore intended behavior, typos and formatting, non-breaking dependency updates, configuration changes, and tests for existing behavior. When unsure, create one.

**Workflow**
1. Review `openspec/project.md`, `openspec list`, and `openspec list --specs` to understand current context.
2. Choose a unique verb-led `change-id` and scaffold with `openspec change new <id>` — never by hand; the scaffold carries the canonical templates.
3. Draft spec deltas using `## ADDED|MODIFIED|REMOVED Requirements`. Anchor every requirement (`### Requirement: REQ-001 — <Short Name>`), give it one scenario per distinct outcome (see Spec File Format), and end each scenario with `EVIDENCE acceptance-test: <pointer>`.
4. Run `openspec validate <id> --strict --no-interactive` plus `openspec coverage <id>` and resolve any issues before sharing the proposal.

### Stage 2: Implementing Changes
Track these steps as TODOs and complete them one by one.
1. **Read proposal.md** - Understand what's being built
2. **Read design.md** (if exists) - Review technical decisions
3. **Read tasks.md** - Get implementation checklist
4. **Implement tasks sequentially** - Complete in order
5. **Never silently invent** - When the proposal leaves a decision unspecified, halt with `MISSING: <task-id> | <file> | <gap>` (non-interactive) or ask one narrow question (interactive)
6. **Confirm completion** - Ensure every item in `tasks.md` is finished before updating statuses
7. **Update checklist** - After all work is done, set every task to `- [x]` so the list reflects reality
8. **Approval gate** - Do not start implementation until the proposal is reviewed and approved

**Tests**
- Write the fewest tests that would fail if the change broke: one per distinct behavior, through the public interface, at the lowest level that can observe it. Extend an existing test before adding a file.
- Add an edge or error case only for a different equivalence class, boundary, or code path, or to guard a known failure. For a bug fix, run the new regression test once against the unfixed code and confirm it fails for the expected reason.
- Assert observable outcomes and contracts — not implementation details, mock call sequences, or whole sentences of prose. Do not test documentation, CI configuration, or test infrastructure unless a program parses that file.
- Use the repository's own test framework, location, and idioms; fold near-identical cases into the language's parameterized form (Go table-driven subtests, `pytest.mark.parametrize`, JUnit `@ParameterizedTest`, xUnit `[Theory]`, `it.each`, RSpec shared examples, PHPUnit data providers).
- Keep tests fast and deterministic: no real sleeps, network, or shared state; a unit test over ~100 ms is slow.
- Never delete, skip, or weaken an existing test to get green; change a test only when the behavior it pins changed, and say why.

### Stage 3: Archiving Changes
After deployment, create separate PR to:
- Move `changes/[name]/` → `changes/archive/YYYY-MM-DD-[name]/`
- Update `specs/` if capabilities changed
- Use `openspec archive <change-id> --skip-specs --yes` for tooling-only changes (always pass the change ID explicitly)
- Run `openspec validate --all --strict --no-interactive` to confirm the tree passes checks (a target or `--all` is required in non-interactive mode)

## Before Any Task

- Read relevant specs in `specs/[capability]/spec.md` and `openspec/project.md` for conventions
- Check pending changes (`openspec list`) for conflicts and existing capabilities (`openspec list --specs`) before creating one; prefer modifying an existing spec over a duplicate
- Inspect details with `openspec show <spec-id> --type spec` or `openspec show <change-id> --json --deltas-only`; full-text search with `rg -n "Requirement:|Scenario:" openspec/specs`
- If the request is ambiguous, ask 1–2 clarifying questions before scaffolding

## Directory Structure

```
openspec/
├── project.md              # Project conventions
├── specs/                  # Current truth - what IS built
│   └── [capability]/spec.md
└── changes/                # Proposals - what SHOULD change
    ├── [change-name]/
    │   ├── proposal.md     # Why, what, impact
    │   ├── tasks.md        # Implementation checklist
    │   ├── design.md       # Technical decisions (optional; see criteria)
    │   └── specs/[capability]/spec.md   # ADDED/MODIFIED/REMOVED/RENAMED deltas
    └── archive/            # Completed changes
```

## Creating Change Proposals

1. **Scaffold:** `openspec change new <change-id>` (kebab-case, verb-led, unique). The scaffold writes `proposal.md`, `tasks.md`, and `specs/README.md` with the canonical formats — fill them in rather than recreating them by hand.

2. **Fill proposal.md.** Required sections: `## Why`, `## What Changes` (mark breaking changes with **BREAKING**), `## Impact` (list affected capabilities as inline code, e.g. `- **Affected specs:** \`auth\``). Optional sections — **Solution approach**, **Affected code** (with the existing code to reuse), **Testing strategy**, **Non-goals / Do-nots**, **Non-functional requirements** — are filled only when they carry a decision the implementer would otherwise have to guess; delete the rest rather than leaving N/A. The implementing agent has zero context outside these files. For a scope, security, or behavior choice with no safe default, write `[NEEDS CLARIFICATION: <question>? A) … B) … Recommended: A — <why>]` (at most three); `validate --strict` fails until a human answers and the answer replaces every statement it invalidates.

3. **Create spec deltas:** `specs/[capability]/spec.md`, one file per affected capability. A spec is a behavior contract, not an implementation plan: record observable inputs, outputs, constraints, and error behavior; keep internal classes, library choices, and execution steps in design or tasks.
```markdown
## ADDED Requirements
### Requirement: REQ-001 — Export rejects unauthorized users
WHEN a user requests a CSV export, the system SHALL return the file only to users holding the export permission.

#### Scenario: Authorized user downloads the export
- **WHEN** a user with the export permission requests the export
- **THEN** the response is a CSV file with a header row
EVIDENCE acceptance-test: test/export.test.ts

#### Scenario: Unauthorized user is rejected
- **WHEN** a user without the export permission requests the export
- **THEN** the response is 403 and no file is produced
EVIDENCE acceptance-test: test/export.test.ts

## MODIFIED Requirements
### Requirement: Existing Feature
[Complete modified requirement — copy the full original first]

## REMOVED Requirements
### Requirement: Old Feature
**Reason**: [Why removing]
**Migration**: [How to handle]
```

4. **Create tasks.md:** Before writing tasks, resolve every Open Question that could change the specs, approach, or task breakdown; only genuinely deferrable unknowns may remain. Each task names how its completion is verified (a test, a command, an observable behavior, or a delivered artifact); a task group lands the tests and documentation its own work calls for; copy limits, enum values, and error texts from the delta verbatim.
```markdown
## 1. Export
- [ ] 1.1 [REQ-001] Add the permission check to src/export.ts; verify: test/export.test.ts passes
- [ ] 1.2 [manual] Update the internal runbook in Notion
```

#### Task tags
The coverage parser recognizes exactly these tags right after the checkbox (an ordinal like `1.2` may precede them): `[REQ-NNN]` binds the task to a requirement; `[infra]`, `[test]`, `[tests]`, and `[docs]` mark work without a requirement; `[manual]` marks a human-only step that automation (Forge, CI) leaves unchecked and does not block on. Anything an AI agent could do should NOT be tagged `[manual]`.

5. **Create design.md when needed** — a cross-cutting change or new architectural pattern, a new external dependency or significant data model change, security, performance, or migration complexity, or ambiguity worth deciding in writing; otherwise omit it. The proposal owns why, observable what, scope, and a concise solution outline; design owns the detailed how. Reference proposal motivation and scope rather than restating them. Sections: Context, Goals / Non-Goals, Decisions (with `Simpler alternative rejected because:` for a decision that adds a layer, dependency, configuration, or public API), Risks / Trade-offs and consequences including negative ones, Migration Plan, Open Questions (only deferrable unknowns).

## Spec File Format

### Critical: Scenario Formatting

**CORRECT** (use #### headers):
```markdown
#### Scenario: Expired session redirects to login
- **WHEN** a request arrives with a session older than 30 minutes
- **THEN** the response is a 302 redirect to /login
```

**WRONG** (don't use bullets or bold):
```markdown
- **Scenario: User login**  ❌
**Scenario**: User login     ❌
### Scenario: User login      ❌
```

Every requirement MUST have at least one scenario. Write one scenario per distinct outcome the requirement defines; add an edge or error scenario only where the requirement promises a different outcome for an input class, boundary, or failure. A non-branching requirement has one scenario; more than about five usually hides several rules — split the requirement. Each scenario has one trigger, a THEN on an observable outcome (not internal state or a database row), concrete values, and a title that names the case; a scenario that restates the requirement in other words tests nothing.

### Requirement Wording
- State one behavior per requirement in one sentence: `WHEN <trigger>`, `IF <unwanted condition>, THEN`, `WHILE <state>`, or `WHERE <feature>`, followed by `the system SHALL <response>`. Move examples and edge cases into scenarios; split a requirement that covers several behaviors.
- Use SHALL/MUST for normative requirements (avoid should/may unless intentionally non-normative); only the uppercase words are normative.
- Avoid vague terms (`appropriately`, `as needed`, `gracefully`, `handle correctly` and its inflections) — `validate --strict` flags them in delta specs, `proposal.md`, and `tasks.md`; name the specific decision instead. Also avoid escape and open-ended clauses (`if necessary`, `where possible`, `including but not limited to`). Quoting a term inside backticks is exempt.

### Requirement IDs and evidence

- Anchor every ADDED/MODIFIED requirement with a canonical id: `### Requirement: REQ-001 — <Short Name>`. Ids must be unique across the change and bind requirements to `[REQ-NNN]` task anchors in `tasks.md`.
- End every scenario with `EVIDENCE acceptance-test: <pointer>` naming what verifies it: a test file or test id (several scenarios may cite one test; an existing test counts), the check or script that consumes the artifact, the artifact itself for documentation or configuration requirements, or `[manual] <one-sentence procedure>`. Never write a test only to have a pointer. A test file may not exist until implementation; `openspec coverage <change-id> --strict --require-evidence` is the completion gate.
- `openspec coverage <change-id>` cross-checks REQ ids ↔ task anchors ↔ evidence files in both directions. Run it alongside `validate` before sharing and before archiving.

### Delta Operations

- `## ADDED Requirements` - New capabilities
- `## MODIFIED Requirements` - Changed behavior
- `## REMOVED Requirements` - Deprecated features
- `## RENAMED Requirements` - Name changes

Headers matched with `trim(header)` - whitespace ignored.

#### When to use ADDED vs MODIFIED
- ADDED: Introduces a new capability or sub-capability that can stand alone as a requirement. Prefer ADDED when the change is orthogonal (e.g., adding "Slash Command Configuration") rather than altering the semantics of an existing requirement.
- MODIFIED: Changes the behavior, scope, or acceptance criteria of an existing requirement. Always paste the full, updated requirement content (header + all scenarios). The archiver will replace the entire requirement with what you provide here; partial deltas will drop previous details.
- RENAMED: Use when only the name changes. If you also change behavior, use RENAMED (name) plus MODIFIED (content) referencing the new name.

Common pitfall: Using MODIFIED to add a new concern without including the previous text. This causes loss of detail at archive time. If you aren’t explicitly changing the existing requirement, add a new requirement under ADDED instead.

Authoring a MODIFIED requirement correctly:
1) Locate the existing requirement in `openspec/specs/<capability>/spec.md`.
2) Copy the entire requirement block (from `### Requirement: ...` through its scenarios).
3) Paste it under `## MODIFIED Requirements` and edit to reflect the new behavior.
4) Ensure the header text matches exactly (whitespace-insensitive) and keep at least one `#### Scenario:`.

Example for RENAMED:
```markdown
## RENAMED Requirements
- FROM: `### Requirement: Login`
- TO: `### Requirement: User Authentication`
```

## Troubleshooting

**"Change must have at least one delta"** — check that `changes/[name]/specs/<capability>/spec.md` exists and uses an operation header (`## ADDED Requirements`).

**"Requirement must have at least one scenario"** — scenarios use `#### Scenario: Name` (four hashes, column 0), never bullets or bold. Debug parsing with `openspec show [change] --json --deltas-only`.

## Best Practices

### Simplicity First
- Default to <100 lines of new code
- Single-file implementations until proven insufficient
- Avoid frameworks without clear justification
- Choose boring, proven patterns

### Complexity Triggers
Only add complexity with:
- Performance data showing current solution too slow
- Concrete scale requirements (>1000 users, >100MB data)
- Multiple proven use cases requiring abstraction

### Naming and References
- Capabilities: verb-noun (`user-auth`, `payment-capture`), single purpose, split if the description needs "AND"
- Change ids: kebab-case and verb-led (`add-two-factor-auth`); if taken, append `-2`, `-3`
- Use `file.ts:42` for code locations and `specs/auth/spec.md` for specs

Remember: Specs are truth. Changes are proposals. Keep them in sync.
