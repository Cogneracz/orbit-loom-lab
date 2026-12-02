---
forge_research: 1
topic: filesystem-namespace-separation-for-safe-ssh-release-roots
title: Filesystem namespace separation for safe SSH release roots
status: active
researched_at: 2026-12-02
issue: 2
job: oR-Tt47BwN3c
chosen_approach: "Reuse Python's standard-library pathlib and os APIs with application-specific boundary policy. First validate any supplied sshTarget using the existing alias grammar and length limit; an empty or malformed supplied alias must fail rather than select local behavior. In SSH mode, validate the original releaseRoot string with PurePosixPath and explicit raw-input checks: require one leading slash and a non-root canonical spelling; reject controls, backslashes, empty components, dot/dot-dot components, repeated or trailing separators, and relative or authority-style forms. Reject invalid spelling rather than silently normalize it. Do not call resolve, exists, stat, is_symlink, iterdir, or local overlap comparisons on this remote value. Continue validating HOME, configuration, and cache locally. Without SSH, retain the complete local release-root checks. On the destination, repeat lexical validation, then inspect every candidate path component without following symlinks. Separate HOME/CWD policy from sensitive-directory policy: reject HOME/CWD equality and ancestors, but allow a strict descendant only after confirming the preexisting application directory is owned by the effective user, has mode 0700, and is dedicated. Keep symmetric equality/ancestor/descendant exclusions for remote-visible credential, configuration, data, runtime, cache, and source-checkout boundaries. Derive those boundaries from the target environment and filesystem, never from operator-local path strings. Check the marker as a regular, nonlinked, protected file with the exact environment value; admit an empty unmarked directory only for initial activation. Reject unrelated root contents and unsafe existing control directories before creating the marker, staging directories, or transport files. Preserve the intentionally managed current symlink and the existing promotion/proof/abort/rollback implementation. This policy is a project-specific inference from the retrieved APIs and the supplied requirements, not a guarantee supplied by pathlib."
sources:
  - title: Python 3.12 pathlib documentation
    url: https://docs.python.org/3.12/library/pathlib.html
  - title: Python 3.12 os filesystem documentation
    url: https://docs.python.org/3.12/library/os.html
  - title: OpenSSH client configuration manual
    url: https://man.openbsd.org/ssh_config
  - title: XDG Base Directory Specification
    url: https://specifications.freedesktop.org/basedir-spec/latest/
---

# Filesystem namespace separation for safe SSH release roots

Researched by Forge on 2026-12-02 for issue #2 at repository revision `3712a6fc773419c5e902d1834b0fd359cd209aff`. Status: active. Reuse this decision instead of researching the topic again; mark it `status: superseded` when its scope no longer applies. Research does not establish implementation, test, acceptance or deployment success.

## Problem

Two existing validation rules prevent a legitimate SSH deployment before activation. deploy/context.py:`load_settings` dereferences the remote releaseRoot on the operator computer and compares it with local boundaries. deploy/bootstrap.py:main rejects every descendant of the target HOME or CWD, including an explicitly provisioned private application directory.

## Chosen approach

Reuse Python's standard-library pathlib and os APIs with application-specific boundary policy. First validate any supplied sshTarget using the existing alias grammar and length limit; an empty or malformed supplied alias must fail rather than select local behavior. In SSH mode, validate the original releaseRoot string with PurePosixPath and explicit raw-input checks: require one leading slash and a non-root canonical spelling; reject controls, backslashes, empty components, dot/dot-dot components, repeated or trailing separators, and relative or authority-style forms. Reject invalid spelling rather than silently normalize it. Do not call resolve, exists, stat, `is_symlink`, iterdir, or local overlap comparisons on this remote value. Continue validating HOME, configuration, and cache locally. Without SSH, retain the complete local release-root checks. On the destination, repeat lexical validation, then inspect every candidate path component without following symlinks. Separate HOME/CWD policy from sensitive-directory policy: reject HOME/CWD equality and ancestors, but allow a strict descendant only after confirming the preexisting application directory is owned by the effective user, has mode 0700, and is dedicated. Keep symmetric equality/ancestor/descendant exclusions for remote-visible credential, configuration, data, runtime, cache, and source-checkout boundaries. Derive those boundaries from the target environment and filesystem, never from operator-local path strings. Check the marker as a regular, nonlinked, protected file with the exact environment value; admit an empty unmarked directory only for initial activation. Reject unrelated root contents and unsafe existing control directories before creating the marker, staging directories, or transport files. Preserve the intentionally managed current symlink and the existing promotion/proof/abort/rollback implementation. This policy is a project-specific inference from the retrieved APIs and the supplied requirements, not a guarantee supplied by pathlib.

## Why it fits

The inspected checkout already implements the requested exhibit and release machinery. The repair belongs primarily in context.py and bootstrap.py, with alias-policy reuse from remote.py and regression coverage in the existing deployment tests. Python 3.12 documentation matches the minimum destination runtime documented in README.md; the selected APIs also avoid features introduced after that minimum. Node 24, TypeScript 5, Vite 7, Playwright 1, and Go 1.26 do not need an architectural change for this deployment correction.

## Constraints

- Research only: no edits, commands, examples, installations, delegation, credentials, or deployment.
- Retain full local releaseRoot validation when sshTarget is absent, and strong operator-side HOME, private configuration, and artifact-cache validation in both modes.
- For SSH, validate releaseRoot lexically as an absolute normalized POSIX non-root path without consulting the operator filesystem.
- Validate the enrolled SSH alias before transport; preserve strict host checking, batch mode, disabled agent forwarding, framed transfer, and independent artifact verification.
- Permit strict target HOME/CWD descendants only when explicitly designated, preprovisioned, owned, private, dedicated, and free of symlink components.
- Reject protected directories, unsafe ownership or permissions, incompatible enrollment, unrelated contents, and sensitive directory overlaps before mutation.
- Preserve operator-side served-byte proof, atomic activation, abort compensation, verified immutable rollback, all visitor acceptance criteria, and exact-source release gates.
- Use Python 3.12-compatible release APIs; deterministic packaging remains pinned to CPython 3.14.6 and zlib 1.2.12.

## Local reuse

- deploy/context.py:`_absolute_unlinked`, `load_settings` — retain filesystem validation for local paths; separate remote path syntax from local filesystem admission.
- deploy/remote.py:ALIAS, `run_remote`, `_invoke` — reuse the existing alias grammar, bounded data transport, artifact checks, and SSH security options.
- deploy/bootstrap.py:main — repair target-side admission before its first persistent write while retaining independent digest verification.
- deploy/archive.py:`copy_verified_cache` — existing no-follow regular-file admission provides a reusable pattern for inspecting opened filesystem objects.
- deploy/release.py:`_prepare_root`, `_pointer`, `_select`, `_remote_phase`, `_retained` — retain environment enrollment, managed pointer semantics, pending proof, and rollback eligibility.
- tests/`test_remote`.py:RemoteTests — extend the local SSH-process double and existing refusal, served-byte failure, and rollback cases.
- tests/`test_deploy`.py:DeployTests — reuse private configuration, local root, immutable release, and loopback HTTP fixtures.
- docs/research/deterministic-archives-and-verified-atomic-release.md — retain the established archive and activation decision; this research addresses path admission only.

## Trade-offs

- Standard-library reuse introduces no package, paid service, or new dependency license. Existing Python/OpenSSH license obligations remain; redistribution terms were not separately audited.
- The change adds small, focused admission rules to existing helpers. Work scales with path depth, protected boundaries, and directory entries inspected; no recursive scan of an entire HOME is needed.
- Strict canonical spelling deliberately rejects some otherwise usable POSIX filenames. Document this configuration contract and test rejection without rewriting the configured destination.
- Mode 0700 and protected-location exclusions provide a narrow descendant exception. Ownership or a matching marker alone must not authorize a shared directory.
- Filesystem checks and later pathname operations are not a hostile same-UID sandbox. Preserve the existing trusted-operator and single-writer assumptions; sequential symlink checks alone do not eliminate replacement races.
- Atomic pointer replacement retains the existing activation semantics; it does not establish crash durability or prove that HTTP serves the expected bytes.

## Rejected alternatives

- Keep resolving and inspecting SSH releaseRoot on the operator computer — This is the reproduced defect. An identical absolute pathname can refer to unrelated objects on macOS and Linux, so operator-local symlinks, existence, ownership, or overlap cannot establish remote safety.
- Keep the blanket rejection of every target HOME/CWD descendant — It rejects the explicitly authorized, preprovisioned private application directory despite satisfying ownership, permissions, dedication, and symlink requirements.
- Remove descendant checks without additional target admission — That would also admit protected configuration, credentials, shared data/cache locations, or directories inside source checkouts. The exception must retain independent sensitive-boundary and dedication checks.

## Verification implications

- Add expected, edge, and error regressions through `load_settings` and the existing bootstrap process double. Confirm the reproduced cases fail against the unfixed implementation before applying the repair.
- Simulate a remote POSIX root whose matching operator-side prefix is a symlink, overlaps local HOME/cache/workspace, is absent, or contains unrelated local files. SSH settings must preserve the remote spelling without filesystem access to that candidate; local-mode equivalents must retain their refusals.
- Parameterize lexical refusals for root, relative paths, leading double slashes, traversal, dot components, repeated/trailing separators, backslashes, control characters, malformed types, and invalid or empty SSH aliases. Assert rejection before invoking SSH.
- Use a temporary target HOME/CWD and a precreated owned mode-0700 strict descendant. Exercise initialization, activation, separate verification, and two-release verified rollback using real fixture HTTP.
- Reject target HOME/CWD equality or ancestors; source-checkout and protected credential/configuration/data/cache overlaps; symlinks at every root component; wrong owner; modes such as 0750, 0707, or group-writable; missing preprovisioning for the descendant exception; nonregular or incompatible markers; and unrelated contents. Assert no mutation, unchanged pointers/eligibility, empty stdout, and no outside writes.
- Retain staging-symlink, corrupt/truncated transfer, independent digest, HTTP-proof failure, abort restoration, strict runtime JSON, and unverified rollback refusal cases.
- Run impacted tests/`test_remote`.py and tests/`test_deploy`.py first, plus tests/`test_archive`.py if shared admission changes. Run with an actual Python 3.12 interpreter and the pinned packaging interpreter. `test_shell_actions_use_available_python_312` only aliases sys.executable under another filename and does not establish Python 3.12 compatibility.
- The implementation phase must run the standard Forge gates and applicable build/browser checks, including relative hosting and actual Wasm. Exact-source native Temper and physical Rivet deployment/verify/rollback remain operator-owned; historical receipts cannot certify a repaired revision.

## Evidence

- Python 3.12 pathlib documentation — <https://docs.python.org/3.12/library/pathlib.html> — retrieved 2026-12-02 — version Python 3.12 — supports: PurePosixPath performs POSIX path computations without filesystem access. Pure paths collapse single-dot components and redundant slashes, preserve double-dot components and leading double slashes, and provide lexical ancestry operations. This directly supports operator-side validation of a remote Linux pathname and explains why raw spelling must be checked before normalization.
- Python 3.12 os filesystem documentation — <https://docs.python.org/3.12/library/os.html> — retrieved 2026-12-02 — version Python 3.12 — supports: lstat and stat with `follow_symlinks`=False support non-following inspection; stat results expose ownership, file type, and permissions. Directory-relative APIs and no-follow flags are platform-dependent. Successful os.replace is atomic and may fail across filesystems. These APIs support target-side admission and the existing same-filesystem pointer replacement, without themselves proving race-free deployment correctness.
- OpenSSH client configuration manual — <https://man.openbsd.org/ssh_config> — retrieved 2026-12-02 — version Current maintainer manual; installed OpenSSH version not established — supports: Host configuration supports aliases; BatchMode disables interactive prompts; StrictHostKeyChecking=yes prevents automatic enrollment and refuses changed host keys; ForwardAgent controls authentication-agent forwarding. The manual also identifies SSH configuration and identity locations. This supports retaining the existing enrolled-alias transport and protecting SSH-related directories rather than broadening deployment access.
- XDG Base Directory Specification — <https://specifications.freedesktop.org/basedir-spec/latest/> — retrieved 2026-12-02 — version 0.8 — supports: The specification defines configurable absolute configuration, data, state, cache, and runtime directories, including HOME-relative defaults. It supports checking target-side configured locations as protected boundaries instead of assuming that only literal .config or .cache names matter. Excluding those locations from release roots is the application's safety policy.

## Limitations

- No implementation, test, build, native verification, SSH connection, deployment, or rollback was executed. Ready describes the researched design decision only.
- The current transport frame does not inventory arbitrary target-specific source, credential, or cache locations. Target admission must establish remote-visible protected boundaries and dedication; operator-local paths cannot substitute for that evidence.
- Context7 was unavailable. Direct public documentation retrieval succeeded; five distinct supporting pages were opened, with four cited here. The XDG URL redirected to https://specifications.freedesktop.org/basedir/latest/.
- The agent-reach skill file was inaccessible through the available worktree-only readers; research used the available web tools.
- No file was written. Persist this decision and its exact sources as docs/research/filesystem-namespace-separation-for-safe-ssh-release-roots.md dated 2026-12-02 in the authorized implementation phase.
- The protected physical target remains untouched. No recovered physical deployment or revision-specific PASS is claimed.
