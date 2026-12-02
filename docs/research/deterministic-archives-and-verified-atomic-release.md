---
forge_research: 1
topic: deterministic-archives-and-verified-atomic-release
title: Deterministic archives and verified atomic release activation
status: active
researched_at: 2026-12-02
issue: 2
job: oR-Tt47BwN3c
chosen_approach: Use Python's standard tarfile and gzip libraries for operator-side packaging and inspection, with os filesystem primitives for promotion. Keep application-specific identity, extraction, HTTP verification, and rollback policy in small app-owned helpers behind the required shell entrypoints. Package sorted application-relative paths with normalized timestamps, ownership, permissions, and archive format; prefer USTAR and fail explicitly if its limits are exceeded. Wrap the tar stream in gzip.GzipFile with filename='', mtime=0, and an explicit compression level. Pin the complete build and compression inputs. Include a deterministic source manifest containing the exact source revision, but exclude release.json and deployment-specific values from the archive. During activation, validate the Rivet identity and configuration, copy the cache artifact into private staging, verify its full digest, and inspect/extract it member by member using the standard parser. Apply an explicit data filter plus application checks; allow only ordinary files and directories, reject links, sparse entries, traversal, duplicates and path conflicts, and enforce finite compressed, decompressed, member-size, count, depth, and name limits. Bound decompressed input before parsing metadata. Finalize a content-addressed release directory, generate its release.json outside the archive, and atomically replace an app-controlled current pointer using a sibling temporary pointer on the same filesystem. Declare success and record rollback eligibility only after real HTTP verification matches the expected identity and artifact bytes. Rollback accepts only a previously verified immutable release and repeats live verification.
sources:
  - title: Python tarfile documentation
    url: https://docs.python.org/3/library/tarfile.html
  - title: "Reproducible Builds: Archive metadata"
    url: https://reproducible-builds.org/docs/archives/
  - title: Python gzip documentation
    url: https://docs.python.org/3/library/gzip.html
  - title: "Python os documentation: filesystem replacement"
    url: https://docs.python.org/3/library/os.html
---

# Deterministic archives and verified atomic release activation

Researched by Forge on 2026-12-02 for issue #2 at repository revision `30a4f4e0d8df0521f9cdebffeda2be513e555693`. Status: active. Reuse this decision instead of researching the topic again; mark it `status: superseded` when its scope no longer applies. Research does not establish implementation, test, acceptance or deployment success.

## Problem

Orbit Loom needs reproducible static-site artifacts and an app-owned Rivet delivery mechanism that safely activates the intended revision, verifies the bytes actually served, and supports genuine rollback. Repository inspection found documentation and OpenSpec guidance, but no application, dependency manifests, tests, build scripts, deployment implementation, or reusable release code.

## Chosen approach

Use Python's standard tarfile and gzip libraries for operator-side packaging and inspection, with os filesystem primitives for promotion. Keep application-specific identity, extraction, HTTP verification, and rollback policy in small app-owned helpers behind the required shell entrypoints. Package sorted application-relative paths with normalized timestamps, ownership, permissions, and archive format; prefer USTAR and fail explicitly if its limits are exceeded. Wrap the tar stream in gzip.GzipFile with filename='', mtime=0, and an explicit compression level. Pin the complete build and compression inputs. Include a deterministic source manifest containing the exact source revision, but exclude release.json and deployment-specific values from the archive. During activation, validate the Rivet identity and configuration, copy the cache artifact into private staging, verify its full digest, and inspect/extract it member by member using the standard parser. Apply an explicit data filter plus application checks; allow only ordinary files and directories, reject links, sparse entries, traversal, duplicates and path conflicts, and enforce finite compressed, decompressed, member-size, count, depth, and name limits. Bound decompressed input before parsing metadata. Finalize a content-addressed release directory, generate its release.json outside the archive, and atomically replace an app-controlled current pointer using a sibling temporary pointer on the same filesystem. Declare success and record rollback eligibility only after real HTTP verification matches the expected identity and artifact bytes. Rollback accepts only a previously verified immutable release and repeats live verification.

## Why it fits

This decision fills the missing release layer without changing the approved browser architecture or visitor behavior. Python is explicitly available for operator tooling, and the selected libraries avoid a new package dependency. The archive documentation explains why filter defaults are insufficient for this artifact intake. Reproducible Builds identifies environment-dependent metadata that would otherwise change Orbit Loom's archive digest. The gzip documentation supplies explicit header controls, while os documents the atomic replacement primitive and its filesystem restriction. Their use here is an engineering synthesis, not proof that an implementation is correct. For the proposed streaming implementation, target a patched CPython 3.13-or-newer installation with the required features, then pin and verify an exact supported release; no local runtime version was observed.

## Constraints

- Research only: no files changed, commands run, packages installed, examples executed, delegation, credentials requested, or deployments performed.
- The detected techStack is empty. No installed or pinned TypeScript, Vite, Go, Node, or Python version was established.
- Retain the approved TypeScript/Vite/SVG interface, relative base './', real Go js/wasm computation, and matching `wasm_exec`.js from the same Go installation.
- Preserve every visitor acceptance check: deterministic synchronized results, foreground disk union coverage, two documented presets, input recovery, shareable URLs, accessible controls, 360-pixel layout, reduced motion, and fictional-model labeling without accounts, tracking, private data, or paid services.
- Produce identical tar.gz SHA-256 values for identical source and build inputs. Expose the exact source revision and archive digest without including the archive's own digest inside it; generate release.json during activation.
- Keep extraction staging operator-private and on the release filesystem. Bound extraction, constrain writes to this application's designated release root, and atomically promote artifacts only after local verification.
- Preserve rivet.deploy.v1, artifactKind file, migration none, and the activate.sh, verify.sh, and rollback.sh entrypoints. Support qa with server alias orbit-loom-qa and staging with server alias orbit-loom-stage.
- Retain all six documented RIVET context inputs and optional `ORBIT_RELEASE_ROOT`, `ORBIT_ARTIFACT_CACHE`, and `ORBIT_PUBLIC_URL` overrides. Otherwise resolve settings from the operator-owned configuration file for a validated application:environment identifier.
- Use logical reference orbit-loom-\<40hex commit\>.tar.gz and digest-addressed cache lookup \<artifactCache\>/\<sha256\>.tar.gz; accept the optional sha256: digest prefix.
- Optional SSH uses an already enrolled alias with StrictHostKeyChecking=yes, BatchMode=yes, and ForwardAgent=no. Physical locations, connection details, and credentials remain operator-private; Rivet owns real releases.
- Preserve the same-project Temper release gate for project LYd1u83oV7BB, profile release, requiredCriteria \['orbit-route'\], and postDeploy false, including the executable browser scenario and managed static-server target.

## Local reuse

- README.md: project description — establishes the fictional transit exhibit; contains no implementation.
- AGENTS.md: project instructions — requires scoped changes and relative-base-path verification.
- openspec/project.md: Project constraints and Verification — supplies the existing TypeScript/WebAssembly, accessibility, privacy, and reproducibility contract.
- openspec/AGENTS.md: Stage 2 and Tests — provides the implementation and behavior-verification workflow.
- openspec/changes/issue-2-orbit-loom-inspect-and-share-fictional/: inspected directory is empty — no proposal implementation or reusable release helper is present.

## Trade-offs

- Standard-library reuse avoids maintaining an archive parser or adding a package, paid service, or visitor runtime dependency. The project still owns its release policy and tests.
- Reproducibility requires normalized archive metadata and identical built files. Pin Node, npm dependencies, Go, Python, zlib, compression settings, and relevant build options; archive normalization cannot repair nondeterministic build output.
- USTAR reduces variable extension metadata but constrains names and sizes. Oversized paths must fail packaging clearly rather than silently select another format.
- Private staging and finite limits reduce extraction exposure; Python's documentation does not promise a sandbox for malicious archives. Keep the runtime patched and require operator process-resource limits.
- Atomic replacement changes one filesystem entry; it does not make multiple HTTP requests transactional or guarantee crash durability. Require a single deployment writer per environment and preserve older content-hashed assets long enough for existing clients.
- Protected verification records and retained immutable releases consume disk space but provide the evidence needed to reject arbitrary rollback targets.
- SHA-256 binds artifact bytes, not source authenticity. Retain the approved upstream source authorization and revision binding rather than treating a matching digest as a signature.
- The fetched Python documentation identifies PSF License Version 2 and Zero Clause BSD licensing for examples. The Reproducible Builds guide identifies CC BY-SA 4.0 for its content. Cite and summarize the guidance; do not introduce copied implementation code or an unreviewed dependency.

## Rejected alternatives

- GNU tar with reproducibility flags — The Reproducible Builds guide documents this suitable packaging alternative, but its options depend on the tar implementation/version and it does not replace the required member-level admission policy. Available Python libraries can handle both packaging and inspection consistently.
- Direct extractall with the default or data filter — Python explicitly warns that filters do not prevent all unsafe behavior or denial of service. This does not satisfy the required bounds, private staging, and app-specific checks.
- Copy a release over the live directory and rollback by rebuilding an old revision — In-place copying exposes partial state. Rebuilding does not select an already verified immutable artifact. Retained releases and atomic pointer replacement satisfy both requirements.

## Verification implications

- Reproducibility: perform two clean builds and packaging runs with identical declared inputs; compare full archive SHA-256 values. Vary filesystem creation order, source mtimes, umask, and output filename to test normalization. Independently confirm the embedded revision and absence of release.json from the archive.
- Archive admission: test a normal site archive, exact-limit boundaries, and refusals for traversal, links, sparse content, duplicate/conflicting names, oversized metadata or payloads, and truncated compression. Each refusal must leave the active release unchanged and clean private staging.
- Identity and configuration: test valid qa/staging identifiers, the single colon, malformed identifiers, digest prefix normalization, invalid hashes, revision/reference mismatches, missing configuration, and attempted writes outside the designated root. Verify optional overrides without committing instance values.
- Activation: verify the staged copy's digest before parsing, and recheck it on a remote target before extraction. Test failure before promotion, replacement failure, wrong served identity, stale responses, and corrupted served assets. A failed candidate must not gain rollback eligibility.
- HTTP verification: use the operator-configured application URL, preserving its subpath. Check release.json, the actual entry page, a referenced JavaScript bundle, and WASM/runtime assets against the verified artifact. Use bounded requests and fail on unexpected redirects or mismatches.
- Runtime output: assert that successful deploy/verify.sh stdout contains only strict JSON with schemaVersion rivet.runtime.v1, environmentId, sourceRevision, artifact {kind, reference, digest}, and healthy. Diagnostics belong on stderr; unsuccessful verification exits nonzero.
- Rollback: activate and verify release A, then B, then select A using protected prior-verification evidence. Confirm the HTTP endpoint serves A's identity and bytes. Refuse an unverified, modified, missing, or foreign-environment target.
- SSH contract: inspect generated invocation arguments for the three required security options and test rejection of unsafe aliases or command interpolation. Use local doubles for this research follow-up; do not contact staging or production from the implementation job.
- Visitor verification remains mandatory: focused Go geometry tests, actual browser execution of the compiled Go WASM, overlapping foreground disks without double counting, clear light exactly 100%, boundary/malformed URL recovery, deterministic scene restoration, keyboard operation, narrow layout, and reduced motion.
- Temper must exercise a real visitor action before a deterministic visible assertion in orbit-route. The managed target must serve the built site over real HTTP using injected PORT, correct JavaScript/WASM MIME types, and a non-root application path.
- Run the tests impacted by each implementation change and document reproducible installation, build, and verification commands. No test result or acceptance PASS is established by this research.

## Evidence

- Python tarfile documentation — <https://docs.python.org/3/library/tarfile.html> — retrieved 2026-12-02 — version Fetched unversioned page identifies Python 3.15.2, including unreleased changes; do not assume that runtime is installed. — supports: Provides the standard parser, member APIs, streaming support and extraction filters. Explicitly warns that filters do not ensure safety, resource limits or protection against concurrent filesystem changes.
- Reproducible Builds: Archive metadata — <https://reproducible-builds.org/docs/archives/> — retrieved 2026-12-02 — supports: Archive ordering, timestamps, owners, permissions and extension metadata can vary with the build environment. Normalizing them is directly relevant to identical Orbit Loom archive digests.
- Python gzip documentation — <https://docs.python.org/3/library/gzip.html> — retrieved 2026-12-02 — version Fetched page identifies Python 3.15.2; use explicit parameters and a pinned implementation. — supports: GzipFile exposes filename, mtime and compression-level controls. Empty filename suppresses the original filename header; mtime=0 removes creation-time dependence. Defaults have changed between releases.
- Python os documentation: filesystem replacement — <https://docs.python.org/3/library/os.html> — retrieved 2026-12-02 — version Fetched page identifies Python 3.15.2; os.replace is documented as available since Python 3.3. — supports: Successful os.replace is atomic, may fail across filesystems, and cannot replace a nonempty directory. This supports a same-filesystem pointer swap to retained release directories.

## Limitations

- Ready applies to this release-design decision. No implementation, build, archive, browser behavior, SSH environment, or deployment was executed or verified.
- Context7 and documentation catalogs were unavailable; public documentation was successfully retrieved directly. Four distinct external documents were opened.
- The transit geometry algorithm was not selected or validated in this focused release investigation. The approved Go kernel and all geometry acceptance checks remain binding.
- Single-writer deployment ownership, filesystem semantics, HTTP cache behavior, finite resource limits, runtime availability, and exact toolchain pins require implementation-time verification.
- No research file was written because this session is read-only. The implementation job should persist this dated decision and its exact sources under docs/research/deterministic-archives-and-verified-atomic-release-activation.md, dated 2026-12-02.
