## Purpose

Let operators reproduce, safely admit, atomically select and verify immutable Orbit Loom artifacts with tracker-independent delivery and genuine verified rollback.

## ADDED Requirements

### Requirement: REQ-013 — Deterministic revision-bound archive
WHEN a release archive is built from identical source and pinned build inputs, the tooling SHALL produce identical tar.gz SHA-256 values and embed the exact source revision without self-referential deployment metadata.

#### Scenario: Two clean identical builds have identical archive hashes
- **GIVEN** the same authorized revision, lockfile, compiler and compression inputs
- **WHEN** the reproduction command performs two clean builds and packaging runs
- **THEN** both archives have the same full SHA-256, embed the exact source.json revision and omit release.json and deployment-specific values
EVIDENCE acceptance-test: scripts/reproduce.mjs

#### Scenario: Archive metadata ignores filesystem incidental differences
- **GIVEN** identical site bytes with different creation order, mtimes, umask and output filename
- **WHEN** the standard-library packager creates both archives
- **THEN** sorted USTAR members have normalized ownership/modes/times and explicit gzip metadata, and the archive hashes remain equal
EVIDENCE acceptance-test: tests/test_archive.py

#### Scenario: Source or unsupported input mismatch stops packaging
- **GIVEN** tracked source differs from the declared revision or a site input is a link or exceeds USTAR limits
- **WHEN** the packager runs
- **THEN** it exits nonzero and does not publish an artifact labeled as that revision
EVIDENCE acceptance-test: tests/test_archive.py

### Requirement: REQ-014 — Rivet QA and staging delivery contract
WHERE Rivet consumes this application's delivery configuration, it SHALL receive the file-artifact v1 actions and both QA and staging profiles with the specified source-bound Temper gate.

#### Scenario: Both profiles declare the same immutable delivery actions
- **GIVEN** deploy/rivet.json in the source checkout
- **WHEN** the delivery contract is parsed
- **THEN** schemaVersion is rivet.deploy.v1, artifactKind is file, migration is none, action paths are the required activate/verify/rollback scripts, and qa/staging server aliases are orbit-loom-qa/orbit-loom-stage
EVIDENCE acceptance-test: tests/test_deploy.py

#### Scenario: The isolated release gate remains same-project
- **GIVEN** the same delivery contract
- **WHEN** the Temper binding and optional environment forwarding are inspected by the consumer
- **THEN** projectId is LYd1u83oV7BB, profile is release, requiredCriteria is [orbit-route], postDeploy is false, and passEnvironment contains only the three requested ORBIT names
EVIDENCE acceptance-test: tests/test_deploy.py

### Requirement: REQ-015 — Validated operator context
WHEN a release action resolves its runtime inputs, it SHALL validate Rivet identity and derive missing settings only from the operator-owned configuration for the permitted canonical environment.

#### Scenario: A canonical colon ID loads private configuration
- **GIVEN** orbit-loom-lab:qa with unsupplied ORBIT values and a private valid operator JSON file
- **WHEN** activate, verify or rollback resolves its settings
- **THEN** it selects the single-colon filename and obtains releaseRoot, artifactCache and publicUrl without shipping operator values in the repository
EVIDENCE acceptance-test: tests/test_deploy.py

#### Scenario: Explicit settings override their own keys
- **GIVEN** a valid staging context with one or all ORBIT settings supplied
- **WHEN** the action resolves settings
- **THEN** each supplied value wins for its corresponding key, missing values come from the valid configuration and a configured sshTarget remains optional
EVIDENCE acceptance-test: tests/test_deploy.py

#### Scenario: Unsafe environment or identity is refused before lookup
- **GIVEN** an environment containing traversal/separators/a second colon or a foreign app, or a revision/reference/kind/digest mismatch
- **WHEN** a release action begins
- **THEN** it exits nonzero before reading a derived unsafe file or modifying a release pointer
EVIDENCE acceptance-test: tests/test_deploy.py

#### Scenario: Digest prefixes resolve one immutable cache entry
- **GIVEN** a valid 64-hex digest supplied bare or with one sha256: prefix
- **WHEN** the action resolves orbit-loom-<40hex commit>.tar.gz
- **THEN** both digest forms select artifactCache/<bare-sha256>.tar.gz and emit one canonical sha256-prefixed identity
EVIDENCE acceptance-test: tests/test_deploy.py

#### Scenario: Unowned settings or release roots are refused
- **GIVEN** missing/invalid/writable-by-others configuration or a symlink/non-dedicated/foreign marked root
- **WHEN** the action resolves its release boundary
- **THEN** it exits nonzero without adopting another directory, following an unsafe path or printing private configuration contents
EVIDENCE acceptance-test: tests/test_deploy.py

### Requirement: REQ-016 — Bounded safe archive admission
WHEN an archive is admitted, the release tooling SHALL verify its complete digest before bounded member-by-member extraction in operator-private staging on the designated release filesystem.

#### Scenario: An ordinary site is admitted at the boundary
- **GIVEN** a digest-correct ordinary-file/directory site with its expected source identity
- **WHEN** the action inspects and extracts it
- **THEN** only approved site bytes appear under private same-filesystem staging and no link, external write or activation occurs before admission completes
EVIDENCE acceptance-test: tests/test_deploy.py

#### Scenario: Unsafe archive leaves the active release intact
- **GIVEN** an active verified release and a candidate containing traversal, links, devices, sparse entries, duplicates, case aliases, conflicts or release.json
- **WHEN** activation attempts admission
- **THEN** it exits nonzero, cleans candidate staging, leaves current unchanged and creates no verification record for the candidate
EVIDENCE acceptance-test: tests/test_deploy.py

#### Scenario: Unsafe SSH staging is refused before transport writes
- **GIVEN** a marked release root whose existing .staging is a symlink outside that root or allows group or other access
- **WHEN** SSH activation receives a digest-correct artifact
- **THEN** it exits nonzero before creating transport directories or writing helpers or artifact bytes, preserves outside files and leaves current unchanged
EVIDENCE acceptance-test: tests/test_remote.py

#### Scenario: Exact finite limits differ from over-limit input
- **GIVEN** archives at and one unit above compressed 32 MiB, decompressed 128 MiB, per-file 16 MiB, total payload 64 MiB, 2048 members, 240-byte names or 12-component paths
- **WHEN** the admission routine reads each input
- **THEN** exact-boundary inputs are admitted when otherwise valid and each excess is refused before output exceeds its declared bound
EVIDENCE acceptance-test: tests/test_archive.py

#### Scenario: Corruption and digest mismatch stop before promotion
- **GIVEN** a wrong digest, truncated gzip stream, oversized metadata or invalid tar input
- **WHEN** activation inspects the candidate
- **THEN** it exits nonzero without promotion, eligibility or writes outside the private application staging tree
EVIDENCE acceptance-test: tests/test_deploy.py

### Requirement: REQ-017 — Verified atomic activation
WHEN a candidate passes artifact and source verification, activation SHALL select its immutable release through one same-filesystem atomic pointer replacement and establish eligibility only after served-byte verification.

#### Scenario: Verified candidate becomes current through one pointer replacement
- **GIVEN** a source-matching digest-verified site and the operator static server following the application current pointer
- **WHEN** activation finalizes the site and promotes it
- **THEN** HTTP serves the candidate identity and expected bytes, the immutable release remains retained and only then a protected verification record is created
EVIDENCE acceptance-test: tests/test_deploy.py

#### Scenario: Failed live verification restores the previous verified release
- **GIVEN** verified release A is current and candidate B passes local admission but HTTP serves stale or corrupted bytes
- **WHEN** activation promotes B and runs live verification
- **THEN** activation fails, A is restored through the app pointer and reverified, and B gains no rollback eligibility
EVIDENCE acceptance-test: tests/test_deploy.py

#### Scenario: A first failed activation does not invent a predecessor
- **GIVEN** no prior verified release and a candidate failing live verification
- **WHEN** activation attempts its first promotion
- **THEN** it exits nonzero, removes only its own failed active pointer and does not create a healthy or previously-verified claim
EVIDENCE acceptance-test: tests/test_deploy.py

#### Scenario: Concurrent or mutated state is refused
- **GIVEN** a held environment writer lock, wrong current pointer or modified existing digest directory
- **WHEN** another action attempts promotion
- **THEN** it exits nonzero without overwriting an unrelated pointer or immutable release
EVIDENCE acceptance-test: tests/test_deploy.py

### Requirement: REQ-018 — Served-byte verification and strict runtime JSON
WHEN verification checks an expected release, it SHALL compare its identity and artifact bytes with actual bounded HTTP responses at the configured application URL and emit only strict native healthy JSON on success.

#### Scenario: Live subpath identity and asset bytes match the expected artifact
- **GIVEN** a live site served below an application subpath and a verified expected archive
- **WHEN** deploy/verify.sh runs with its expected Rivet context
- **THEN** release.json, entry HTML, referenced bundle, runtime and Wasm bytes match the artifact and stdout is exactly one rivet.runtime.v1 object with environmentId, sourceRevision, artifact {kind,reference,digest} and healthy true
EVIDENCE acceptance-test: tests/test_deploy.py

#### Scenario: Stale identity or corrupt served bytes fail verification
- **GIVEN** a stale release.json, missing/corrupt bundle or Wasm, wrong MIME type, redirect or changed identity between requests
- **WHEN** deploy/verify.sh performs its HTTP checks
- **THEN** it exits nonzero with stderr diagnostics and emits no healthy JSON or verification eligibility
EVIDENCE acceptance-test: tests/test_deploy.py

#### Scenario: The local pointer alone cannot prove health
- **GIVEN** the requested local release is valid but the configured HTTP endpoint serves a different release or is unavailable
- **WHEN** deploy/verify.sh runs
- **THEN** it fails rather than declaring the local filesystem healthy as a substitute for the served application
EVIDENCE acceptance-test: tests/test_deploy.py

### Requirement: REQ-019 — Previously verified immutable rollback
WHEN rollback selects an explicit expected artifact, it SHALL activate only a retained immutable release with matching prior successful verification evidence and verify the actual served result again.

#### Scenario: Rollback restores verified A after verified B
- **GIVEN** A and B were each successfully verified for this environment and B is current
- **WHEN** rollback receives A's exact revision, reference and digest
- **THEN** the pointer selects the retained A bytes and HTTP verification returns A's source/artifact identity with healthy true without rebuilding A
EVIDENCE acceptance-test: tests/test_deploy.py

#### Scenario: Unverified or modified rollback target is refused
- **GIVEN** an arbitrary cached artifact, missing record, foreign-environment record or modified retained release
- **WHEN** rollback requests that target
- **THEN** it exits nonzero, leaves current unchanged and does not grant eligibility from cache presence alone
EVIDENCE acceptance-test: tests/test_deploy.py

#### Scenario: Rollback HTTP failure remains a failure
- **GIVEN** A and B are prior verified releases but HTTP does not serve A after selection
- **WHEN** rollback selects A and checks the endpoint
- **THEN** it reports nonzero, restores the previous verified pointer B and rechecks B without claiming the failed rollback succeeded
EVIDENCE acceptance-test: tests/test_deploy.py

### Requirement: REQ-020 — Enrolled SSH delivery without connection leakage
WHERE an operator profile supplies sshTarget, release actions SHALL use the already-enrolled alias with strict host checking, batch mode and no agent forwarding while preserving local and destination artifact verification and release-root containment.

#### Scenario: Remote root spelling is independent of the operator filesystem
- **GIVEN** a valid SSH alias and a canonical absolute POSIX releaseRoot whose prefix is a symlink or protected local directory on the operator computer
- **WHEN** settings are resolved
- **THEN** the remote spelling is preserved without local filesystem inspection, while local HOME/configuration/cache validation remains enforced and unsafe path spellings or supplied invalid aliases are refused
EVIDENCE acceptance-test: tests/test_context.py

#### Scenario: A preprovisioned private login descendant can host a release
- **GIVEN** a destination directory strictly beneath login HOME and CWD, owned by the effective user with mode 0700, empty and free of symlink components
- **WHEN** activation, separate verification, a second activation and verified rollback run
- **THEN** the directory enrolls for its environment, both immutable releases remain verified and rollback selects the first release through the existing operator-side served-byte proof
EVIDENCE acceptance-test: tests/test_remote.py

#### Scenario: A login descendant does not bypass destination admission
- **GIVEN** a root equal to or above HOME/CWD, a missing descendant, a protected boundary overlap, a symlink, unsafe ownership/permissions, an incompatible marker or unrelated contents
- **WHEN** the destination bootstrap receives the release request
- **THEN** it refuses before filesystem mutation and emits no healthy result or new current/pending pointer
EVIDENCE acceptance-test: tests/test_remote.py

#### Scenario: Remote activation requires local and target digest checks
- **GIVEN** a valid private staging profile with a safe enrolled alias and a locally digest-verified artifact
- **WHEN** the SSH transport executes against a local process double
- **THEN** argv includes StrictHostKeyChecking=yes, BatchMode=yes and ForwardAgent=no, the exact artifact reaches the destination policy, and target-side admission plus operator-side HTTP verification precede success
EVIDENCE acceptance-test: tests/test_remote.py

#### Scenario: Unsafe SSH input is refused without invocation
- **GIVEN** an sshTarget with a leading option, account/address syntax, path, whitespace or shell fragment
- **WHEN** a release action resolves the optional transport
- **THEN** it refuses before invoking SSH and interpolates no operator value into a remote shell command
EVIDENCE acceptance-test: tests/test_remote.py

#### Scenario: Remote corruption or transport failure cannot become healthy
- **GIVEN** a corrupt target-side artifact, failed SSH process or truncated framed transfer
- **WHEN** remote activation or rollback runs through the local double
- **THEN** it exits nonzero, creates no candidate verification record and leaves the prior verified release eligible and intact
EVIDENCE acceptance-test: tests/test_remote.py

#### Scenario: Remote rollback uses the same prior-verification policy
- **GIVEN** two verified immutable releases and a never-verified candidate in the destination fixture root
- **WHEN** the transport requests rollback to each target
- **THEN** only a prior verified unmodified release can become healthy after real fixture HTTP checks and every destination write stays inside its designated root
EVIDENCE acceptance-test: tests/test_remote.py

### Requirement: REQ-021 — Exact-source native Temper release gate
WHEN the same-project release gate evaluates a source SHA, it SHALL consume executable orbit-route criteria and a managed static-server target from that exact SHA before Rivet owns real releases.

#### Scenario: Orbit route changes the instant before asserting light
- **GIVEN** a nonempty release criteria array and a built site at the managed target
- **WHEN** orbit-route waits for the enabled control, clicks Clear instant and runs deterministic assert_text steps
- **THEN** the visible instant equals 3 and the light equals 100%, using native browser_flow value.steps with {kind,args} after a real visitor action
EVIDENCE acceptance-test: tests/app.test.ts

#### Scenario: Managed target serves built bytes on the injected port
- **GIVEN** a fresh exact-SHA checkout with the declared install/build commands
- **WHEN** the managed runner boots backend command with its injected PORT
- **THEN** the real foreground static HTTP server serves the bundled non-root route and JS/Wasm MIME types, readiness succeeds and teardown stops only that process with frontend/database disabled
EVIDENCE acceptance-test: tests/app.test.ts
