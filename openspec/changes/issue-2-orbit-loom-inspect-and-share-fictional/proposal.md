# Orbit Loom: inspect and share fictional transits

## Why

At approved source `30a4f4e0d8df0521f9cdebffeda2be513e555693`, `README.md:1` only names the project. `openspec/project.md:1` describes the intended exhibit and constraints; there is no application, manifest, build, test suite, deployment code, or existing main capability spec. Issue #2 therefore requires a complete first working static exhibit and its operator-owned release interface.

## What Changes

- Deliver the entire visitor contract reproduced below with a paused TypeScript/Vite/SVG interface, two fictional presets, deterministic simultaneous scene/readings, canonical share URLs, direct instant entry, keyboard operation, narrow layout, and reduced motion.
- Compile and run a standard Go `js/wasm` kernel for all projection, crossing and foreground union coverage calculations; ship the matching standard `wasm_exec.js`. A loading failure becomes a visible error, never a JavaScript calculation substitute.
- Build relative assets with `base: './'`; prove a bundled site at `/exhibit/orbit/` over HTTP with real Wasm execution. Add focused Go, TypeScript, Wasm, browser and Python release tests.
- Produce deterministic USTAR/gzip file artifacts with the exact source revision in `source.json`. Create `release.json` only during activation, outside the hashed archive, to avoid a self-referential digest.
- Supply tracker-independent Rivet v1 actions and QA/staging profiles, safe local and optional SSH delivery, bounded archive intake, private staging on the target filesystem, atomic promotion, live-byte verification and previously verified rollback.
- Supply the exact-source Temper release gate, executable `orbit-route` flow and managed static-server target. Document reproducible installation, bundling and focused verification. Real deployments remain Rivet's responsibility.

## Capabilities

### New Capabilities

- `transit-exhibit`: visitor state, fictional geometry and light, URL restoration, accessibility, real Go/Wasm, relative hosting, privacy and reproducible build instructions (REQ-001 through REQ-012).
- `verified-release`: reproducible artifact identity, Rivet configuration, operator configuration, archive bounds, activation, HTTP runtime evidence, rollback, SSH transport and the Temper gate (REQ-013 through REQ-021).

### Modified Capabilities

None. `openspec/specs/` contains only its existing placeholder file.

## Approved issue contract, verbatim

The source is [work issue #2](https://github.com/Cogneracz/orbit-loom-lab/issues/2). The bullets in Acceptance Criteria have stable IDs AC-001 through AC-016 in their displayed order. This snapshot preserves every full criterion rather than the truncated intake list.

### Product Rules


- A planet is *crossing* when it is in front of the star and its projected disk overlaps the stellar disk. Otherwise its displayed state is *clear*.
- An unobscured star has **100% relative light**. Foreground planets reduce that reading by the combined area of the stellar disk they cover. Where the planets overlap each other, the covered area counts only once. The reading is an illustrative result of the fictional model, not an astronomical measurement.
- Each preset has a documented valid time range and a default instant within it. A numeric time outside that range resolves to the nearest bound. A missing or malformed time resolves to the selected preset’s default. An unknown preset resolves to the default preset.
- The same preset and instant always produce the same scene, crossing states, and relative light reading.

## Scope

**In scope:** a paused, labeled exhibit; two fictional presets; time selection; comparison instants; shareable state; accessible use; and a static TypeScript site with real WebAssembly transit computation.

**Deferred proposal for operator review:** testing the two-planet view against a simpler labeled diagram with visitors and teachers, including touch assistive technology users. The accepted research recommends this comparison but does not make it a prerequisite for the requested exhibit.

**Explicit restrictions:** the experience requires no account, private data, tracking, or paid service.

## Acceptance Criteria

- [ ] The site opens with “Orbit Loom” visible and the scene paused.
- [ ] The opening view identifies the selected system and instant, names both planets, and states each planet’s crossing state in text. A legend or distinct shape identifies each planet without relying on color.
- [ ] A visitor can select an instant with a pointer, touch, or keyboard. A direct way to enter an instant lets a visitor reach a specific value without repeated slider movements.
- [ ] Changing the instant updates the projected scene, both text states, and the relative light reading together. Reopening the same preset and instant reproduces those results.
- [ ] The exhibit identifies at least one known crossing instant and one clear instant that visitors can select and compare.
- [ ] At a clear instant the relative light reading is 100%. During a crossing it reflects the foreground planets’ combined coverage of the star, counting any overlap between the planets only once.
- [ ] Visitors can select at least two named fictional presets, each with its own documented valid time range.
- [ ] The page URL reflects the selected preset and instant. Opening a copied URL in a fresh tab restores both and displays the corresponding scene and readings.
- [ ] Unknown presets, missing or malformed times, and numeric times outside a preset’s range recover according to the Product Rules above. The displayed instant and shareable URL reflect the resolved value.
- [ ] The exhibit remains readable and operable at a 360-pixel-wide viewport without horizontal scrolling needed to reach its controls or readings.
- [ ] All controls have explicit labels, can be used by keyboard alone, and show a visible focus indicator.
- [ ] With reduced motion enabled, selecting an instant or preset does not require nonessential animation to understand the resulting state.
- [ ] The deliverable is a static site written in TypeScript, and transit state is computed through a real WebAssembly module.
- [ ] The site, its assets, and the WebAssembly module load when the site is served from a relative base path.
- [ ] The project documents a reproducible build and verification covering a normal crossing, a clear instant, a boundary value, and malformed input.
- [ ] A visitor can use the exhibit without an account, private data, tracking, or a paid service; the interface identifies its transit models as fictional illustrations.


## Discussion and approved handoff

The issue has three analysis comments: a request to add verifiable criteria; authorization to add them and the resulting body update; then a clear analysis. Its timeline has no close/reopen event. There are no referenced implementation PRs and no open PR matching issue #2 or Orbit Loom. [Issue #1](https://github.com/Cogneracz/orbit-loom-lab/issues/1) is the original relayed request, not a second implementation target. No issue or intake relay is to be edited by this work.

Retain the approved `go-wasm-bridge` design: source revision `30a4f4e0d8df0521f9cdebffeda2be513e555693`, approved issue body SHA-256 `86ad8e91ea6aa88eb70d05ab21b9d6d39204124f1f5e4074bcad668edb959198`, design ID `design_z6h9c00q53z7`, design digest `8d7c66f9ef4a5704da2929d61645cbf4e0b6e44b39e2b410e9e045ed8754cd27`. The direct Go bridge is chosen over a Worker: two disks do not justify asynchronous result ordering, an additional script and another asset lifecycle. TypeScript owns inputs, history and SVG, while one Go scene result owns both planets and light. The design has no open product decisions.

The approved research record `docs/research/deterministic-archives-and-verified-atomic-release.md` and the existing research index in `AGENTS.md` remain intact. Its Python standard-library packaging, admission and promotion approach is binding. Research is context, not proof of implementation, tests, native acceptance or deployment.

## Operator delivery contract

The following requirements supplement every visitor criterion; none replaces one.

- `deploy/rivet.json` declares `schemaVersion: rivet.deploy.v1` and only `environments` at the root. Each `qa` and `staging` profile independently declares `artifactKind: file`, `migration: none`, object actions `deploy.path: deploy/activate.sh`, `verify.path: deploy/verify.sh`, `rollback.path: deploy/rollback.sh` with empty args, passEnvironment and the same-project Temper gate. Environment `qa` uses server alias `orbit-loom-qa`; `staging` uses `orbit-loom-stage`. QA's canonical ID is `orbit-loom-lab:qa`; staging's is `orbit-loom-lab:staging`.
- Temper uses the same project `LYd1u83oV7BB`, profile `release`, `requiredCriteria: ["orbit-route"]`, `postDeploy: false`. Both profiles use the same source authorization and immutable artifact/revision checks. Optional `passEnvironment` contains `ORBIT_RELEASE_ROOT`, `ORBIT_ARTIFACT_CACHE`, `ORBIT_PUBLIC_URL` only.
- Consume `RIVET_ENVIRONMENT_ID`, `RIVET_DEPLOYMENT_ID`, `RIVET_SOURCE_REVISION`, `RIVET_ARTIFACT_KIND`, `RIVET_ARTIFACT_REFERENCE`, `RIVET_ARTIFACT_DIGEST`. File kind is required. The reference equals `orbit-loom-<40hex commit>.tar.gz`; the cache lookup is `<artifactCache>/<full-sha256>.tar.gz`. Accept a standard optional `sha256:` digest prefix and normalize it consistently.
- Unsupplied ORBIT settings come from the operator-owned JSON configuration below the user's configuration directory at `.config/orbit-loom/rivet/<validated-environment-id>.json`, using `releaseRoot`, `artifactCache`, `publicUrl`. Validate `application:environment` with exactly one colon, reject separators and traversal, and require this application's permitted environments before any configuration lookup. Never commit operator files or instance values.
- An optional `sshTarget` is an already enrolled SSH alias. Enforce `StrictHostKeyChecking=yes`, `BatchMode=yes`, `ForwardAgent=no`; never enroll a host, forward credentials, or discover connection details. Verify the artifact locally before transfer and again remotely before extraction. All remote writes stay in the designated application release root.
- A release must expose exact Git revision and full archive SHA-256. Its digest is not included inside the bytes being hashed. Bound compression input, decompressed input, archive metadata, member size, aggregate output, member count, names and depth. Admit members individually through the standard parser and explicit data filter, in operator-private staging on the release filesystem; reject links, sparse entries, traversal, duplicates and conflicts.
- Promote only verified local bytes atomically. Live HTTP verification through the configured application URL must compare `release.json`, entry HTML, a served bundle, runtime and Wasm to the expected artifact, retaining its URL subpath. Only live success establishes rollback eligibility. A genuine rollback selects an already-verified immutable release and repeats actual served-byte verification.
- On successful `deploy/verify.sh`, stdout contains only strict JSON with `schemaVersion: rivet.runtime.v1`, `environmentId`, `sourceRevision`, `artifact: {kind, reference, digest}`, and `healthy: true`. Failures return nonzero; diagnostics go to stderr. No local receipt, secret, address, account, DNS entry, private URL, operator path or provider metadata belongs in public artifacts.
- `.temper/release-criteria.json` is a nonempty array. Each executable case has `id`, `text`, `surface: web`, `priority: must`, `testability: executable`, and `oracle: {kind: browser_flow, value: {steps: [...]}}`; steps use `{kind,args}`. `orbit-route` performs a real visitor action before deterministic visible-result assertions.
- `.temper/target.yaml` supplies `installCommand`, `buildCommand`, `backend: {command, readyPath}`, `frontend: {disabled: true}`, `database: {disabled: true}`. Use the runner-injected `PORT`, a real static HTTP process, correct JavaScript/Wasm MIME types and relative routes. No absolute app URL, external account, paid API or persistent background process is required.
- Include affirmative, edge and refusal release tests; commands to install, build, test, reproduce an archive twice and compare full hashes; and browser checks for keyboard input, non-root hosting and actual Go/Wasm. Do not contact production or run real remote deploy, push or rollback during implementation.

## Impact

- Existing code boundaries: `README.md:1` will become the build/visitor/operator runbook; `openspec/project.md:5` supplies the constraints. There is no old runtime behavior or persistent visitor data to migrate.
- Proposed interface boundary: `src/presets.ts` → `src/state.ts` → `src/main.ts` → `src/transit.ts` → `cmd/transit/bridge_js.go` → `wasm/transit.go` → a single returned scene → SVG, text, controls and URL. History restoration re-enters the same resolver.
- Proposed build boundary: `package.json`, `package-lock.json`, `go.mod`, `tsconfig.json`, `vite.config.ts`, `index.html`, `scripts/build-wasm.mjs`, `scripts/serve.mjs`, `scripts/package.py`, and `scripts/reproduce.mjs`. Build-generated `public/` and `dist/` are excluded from Git. `source.json` and a toolchain inventory are deterministic build outputs, not deployment settings.
- Proposed delivery boundary: `deploy/rivet.json`, three required shell entrypoints, `deploy/release.py`, `deploy/archive.py`, `deploy/context.py`, `deploy/remote.py`, `deploy/http_verify.py`. Helpers are small standard-library modules with one purpose and no visitor runtime dependency.
- Proposed tests: `wasm/transit_test.go`, `tests/state.test.ts`, `tests/wasm.test.ts`, `tests/app.test.ts`, `tests/test_archive.py`, `tests/test_deploy.py`, `tests/test_remote.py`. Add `playwright.config.ts` for the HTTP browser harness. `.temper/release-criteria.json` and `.temper/target.yaml` are consumed by the native release gate at the source SHA.
- Compatibility/operation: current stable browsers supporting Wasm and native form controls; no account or server-side app API. Operators provide Python, filesystem ownership, private configuration, a static server and an enrolled SSH alias only when using SSH. Source approval stays upstream: a SHA-256 digest proves bytes, not signature authenticity. No upstream gate may be weakened or fabricated.

## Assumptions

- **[ASSUMPTION]** Names, orbital parameters and comparison instants are product choices, because the issue intentionally does not prescribe them. `design.md` fixes concrete fixtures so implementation and browser assertions agree.
- **[ASSUMPTION]** A preset change selects that preset's default instant. Back/forward restores the prior resolved pair. Input events replace the current URL while committed comparison/preset changes add history entries; no frame-by-frame history spam.
- **[ASSUMPTION]** `artifactCache` is local to the operator invoking Rivet, even for an SSH profile. `releaseRoot` names the target-side application root. The optional alias is read only from operator configuration. The same canonical release policy executes at the destination.
- **[ASSUMPTION]** Rivet serializes deployments per environment. App-owned filesystem locking rejects overlapping writers; release ownership excludes an adversarial process with the same operator permissions. Retain previous releases and immutable assets; no retention/GC feature is requested.

## Issue Criteria Deviations

None.

## Proposal validation status

The live public issue body SHA-256 was checked and equals the approved `86ad8e91ea6aa88eb70d05ab21b9d6d39204124f1f5e4074bcad668edb959198`. The installed OpenSpec 1.7.0 scaffold repaired the missing minimal root configuration using its supported `new change` operation; `openspec doctor --json` now reports a healthy local root. `openspec validate issue-2-orbit-loom-inspect-and-share-fictional --type change --strict --json --no-interactive` passes with no reported issues, and native `show` recognizes 21 added requirement deltas.

A separate local structural audit found and corrected a missing task anchor, then passed all 21 requirement/matrix titles and task references, all 16 AC mappings and verbatim criteria, 54 scenario evidence declarations, 17 unchecked tasks, the 500-line file bound and the check for local paths/internal receipts. This is a structural audit, not the native coverage gate. Running `openspec coverage issue-2-orbit-loom-inspect-and-share-fictional --strict --require-evidence` fails with `unknown command 'coverage'`; that required gate is unavailable in this CLI and remains pending. No runtime tests, browser checks, archive comparisons, native Temper verdict, Rivet validation or deployment have run. Every implementation task remains unchecked.

## Testing Strategy

No test runner or tests exist yet. Introduce the minimum development tools for strict TypeScript/Vite builds and real Playwright browser checks; use Go's test package, Node's built-in test runner for TypeScript state/Wasm, and Python unittest for deployment. New behavior receives expected-use, edge and refusal coverage through public contracts. Test names/comments contain their REQ/AC anchors. A single parameterized test can pin multiple related cases.

Run impacted tests after each slice before the aggregate check. The final commands will include `npm ci`, `npm run lint`, `go test ./wasm`, `npm run test:state`, `npm run build`, `npm run test:wasm`, `npm run test:browser`, `python3 -m unittest discover -s tests -p 'test_*.py'`, and `npm run reproduce`. The package scripts must implement these names; they are proposed commands, not commands currently present or passing. Full completion additionally requires strict OpenSpec validation and native coverage, Temper on the exact head, and operator-owned Rivet gates; local tests cannot impersonate those services.

## Coverage Matrix

| REQ-ID | Title | Tasks (from tasks.md) | Acceptance scenarios / tests |
| --- | --- | --- | --- |
| REQ-001 | Paused identified exhibit | 2.1, 2.3 | Scenario "Opening view names the paused scene"; tests/app.test.ts |
| REQ-002 | Direct and accessible instant selection | 2.1, 2.3 | Scenario "Keyboard entry selects an exact instant"; tests/app.test.ts |
| REQ-003 | Synchronized deterministic scene | 1.2, 1.3, 2.2, 2.3 | Scenario "Changing and reopening an instant preserves every reading"; tests/app.test.ts |
| REQ-004 | Selectable comparison instants | 1.1, 2.1, 2.3 | Scenario "Crossing and clear buttons show contrasting readings"; tests/app.test.ts |
| REQ-005 | Foreground union coverage | 1.2, 1.3 | Scenario "Overlapping foreground disks count once"; wasm/transit_test.go |
| REQ-006 | Two documented fictional presets | 1.1, 1.3, 2.1 | Scenario "Selecting Veil Harbor shows its range"; tests/state.test.ts |
| REQ-007 | Resolved shareable state and history | 1.1, 1.3, 2.2, 2.3 | Scenario "Fresh tab and history restore the resolved pair"; tests/app.test.ts; tests/state.test.ts |
| REQ-008 | Narrow layout and reduced motion | 2.1, 2.3 | Scenario "A narrow reduced-motion visitor reaches all controls"; tests/app.test.ts |
| REQ-009 | Real Go WebAssembly with explicit failure | 1.2, 1.3, 2.2, 2.3 | Scenario "Compiled Go calculates a browser scene"; tests/wasm.test.ts; tests/app.test.ts |
| REQ-010 | Relative static hosting | 1.1, 2.2, 2.3 | Scenario "Bundled assets execute below a non-root path"; tests/app.test.ts |
| REQ-011 | Reproducible build and verification guide | 1.1, 3.1, 6.1, 6.2 | Scenario "A clean checkout can reproduce and verify the site"; README.md; scripts/reproduce.mjs |
| REQ-012 | Public fictional experience | 2.1, 2.3 | Scenario "Visitor calculations require only same-origin static requests"; tests/app.test.ts |
| REQ-013 | Deterministic revision-bound archive | 3.1, 3.2, 6.2 | Scenario "Two clean identical builds have identical archive hashes"; scripts/reproduce.mjs; tests/test_archive.py |
| REQ-014 | Rivet QA and staging delivery contract | 4.1, 4.4, 6.1 | Scenario "Both profiles declare the same immutable delivery actions"; tests/test_deploy.py |
| REQ-015 | Validated operator context | 4.1, 4.4 | Scenario "A canonical colon ID loads private configuration"; tests/test_deploy.py |
| REQ-016 | Bounded safe archive admission | 3.1, 3.2, 4.2, 4.4 | Scenario "Unsafe archive leaves the active release intact"; tests/test_archive.py; tests/test_deploy.py |
| REQ-017 | Verified atomic activation | 4.2, 4.4 | Scenario "Verified candidate becomes current through one pointer replacement"; tests/test_deploy.py |
| REQ-018 | Served-byte verification and strict runtime JSON | 4.3, 4.4 | Scenario "Live subpath identity and asset bytes match the expected artifact"; tests/test_deploy.py |
| REQ-019 | Previously verified immutable rollback | 4.2, 4.4 | Scenario "Rollback restores verified A after verified B"; tests/test_deploy.py |
| REQ-020 | Enrolled SSH delivery without connection leakage | 5.1, 5.2 | Scenario "Remote activation requires local and target digest checks"; tests/test_remote.py |
| REQ-021 | Exact-source native Temper release gate | 2.3, 4.1, 5.3, 6.2 | Scenario "Orbit route changes the instant before asserting light"; tests/app.test.ts; .temper/release-criteria.json; .temper/target.yaml |

## Risks

Numerical integration has a fixed precision and must be checked against independent analytic fixtures, especially tangency, containment and overlapping disks. Go/Wasm adds download size; keep its support script tied to its compiler. Static caches may serve stale identity or asset bytes; HTTP verification must fail on such mismatches. Atomic filesystem replacement is not a transaction across HTTP requests or a crash-durability guarantee. Reproducibility requires the same source and complete toolchain/compression inputs. Private staging plus explicit limits reduces archive exposure but is not a general sandbox; operators maintain a patched Python runtime and resource limits.

The complete change requires more than the routing map's 16 distinct-file limit. Leave bounded routing ineligible and omit `routing-plan.json`; do not merge modules/tests merely to obtain an attestation. Detailed rationale is in `design.md`. No native coverage, Temper run, release, signature or browser PASS is established by this proposal.

## Apply delivery status

The source implementation and focused local tests are present in this worktree. Task 6.2 in `tasks.md` records two matching clean archive hashes for implementation revision `b17b79098fe72256fbdc117d74d23405cc97fd33` and the operator-reported terminal same-project Temper release-profile PASS `vf_lqak669zm2rv` pinned to that revision. The implementation ledger retains the exact digest, test results and native verdict details. The analytic verification follow-up extends the existing geometry and compiled-Wasm tests under the retained research decision, with production code unchanged. The final immutable source SHA still requires clean reproduction and a new same-project release verification; earlier receipts apply only to their recorded revisions. Protected QA/staging activation, served-byte verification and rollback receipts remain mandatory; no remote operator action is represented by this source change.
