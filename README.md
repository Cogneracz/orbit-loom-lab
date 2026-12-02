# Orbit Loom

Orbit Loom is a static, account-free exhibit of two fictional planetary systems. Choose a system and instant, compare its known crossing and clear instant, or copy the browser address to share the exact view. The circular-orbit and uniform-light models are illustrations, not astronomical measurements.

## Pinned toolchain and build

Use Node 24.18.0, npm 11.19.0, Go 1.26.4, and CPython 3.14.6 with zlib 1.2.12 for deterministic packaging. Release activation, verification, rollback and the SSH destination policy support standard-library Python 3.12 or later; the release scripts choose an installed supported interpreter when the default `python3` is older. Dependencies are locked in `package-lock.json`; the Go source uses only the standard library. Run from a clean checkout of the exact approved revision:

```sh
npm ci
npm run test:browser:setup
npm run lint
go test ./wasm
npm run test:state
npm run build
npm run test:wasm
npm run test:browser
npm run test:deploy
npm test
npm run reproduce
```

`npm run lint` is strict TypeScript checking. `npm test` runs the focused suites in build order and uses `npm run build:preview` so a patched working tree can be tested. The preview writes `validated: false` and a null source revision; it cannot be packaged. The reproducibility command removes generated output before each of two full builds, packages both through Python USTAR/gzip normalization and compares their full SHA-256 digests. The release build checks that the source is clean before and after compilation and writes validated provenance only after Vite finishes. Packaging refuses a dirty checkout, unvalidated build, or a built `source.json` that does not match Git HEAD. It prints the logical `orbit-loom-<40-hex-revision>.tar.gz` name and the separate full archive digest. The archive contains `source.json` with revision and toolchain inventory; activation adds `release.json` outside the hashed archive. A digest binds artifact bytes, not source authorization or a signature.

For a manual local browser check, run `npm run serve` after building and open `http://127.0.0.1:4173/exhibit/orbit/`. The Vite build uses a relative base (`./`); the server publishes JS, runtime support, and Wasm below `/exhibit/orbit/`. The scene starts paused. Ember Reach has inclusive time range [-6, 6], default and known crossing 0, and clear comparison 3. Veil Harbor has range [0, 24], default and crossing 6, and clear comparison 10. Type 0.125 into the exact instant field to retain fractional precision. Unknown presets select Ember Reach; missing or malformed times use the resolved preset's default; finite out-of-range values clamp to the nearest bound. Slider input replaces the current history entry; explicit preset and comparison selections add entries. Back, Forward and a copied URL restore the resolved scene. A clear instant reads exactly 100% relative light; overlapping foreground planet disks count only once. Go computes foreground disk coverage from circular boundary arcs, rounds light to six decimal places and is checked against analytic circle lenses and a large-disk thin gap within 0.001 percentage point.

The focused checks cover crossing, clear, both boundaries, malformed input, analytic three-disk overlap, compiled Go/Wasm, keyboard and direct entry, a 360-pixel viewport, reduced motion, non-root hosting, and blocked module loading. Browser setup installs Chromium for the locked Playwright version and its required platform packages. The Playwright harness starts and stops its own loopback server. Visitors need no account, tracking, paid API, private data or non-static request.

## Operator delivery

`deploy/rivet.json` declares QA (`orbit-loom-lab:qa`, server alias `orbit-loom-qa`) and staging (`orbit-loom-lab:staging`, alias `orbit-loom-stage`) for a file artifact with no migration. Rivet supplies all six `RIVET_*` identity fields: environment ID, deployment ID, source revision, artifact kind, logical reference and full digest. Optional `ORBIT_RELEASE_ROOT`, `ORBIT_ARTIFACT_CACHE` and `ORBIT_PUBLIC_URL` values override their corresponding keys in the operator-owned JSON file at `~/.config/orbit-loom/rivet/<validated-environment-id>.json`. That private file may also provide an already enrolled `sshTarget` alias. Never put operator locations, hosts, credentials or URLs in this repository.

Rivet invokes `deploy/activate.sh`, `deploy/verify.sh` and `deploy/rollback.sh`. The artifact cache holds `<bare-sha256>.tar.gz`. The release root must be a dedicated application directory. The operator's static server follows its `current` symlink and preserves older hashed assets for existing clients. Admission verifies the full cached digest before bounded decompression and member extraction under private staging on that filesystem. An atomic sibling-pointer replacement selects an immutable digest directory; live HTTP verification checks identity and every served artifact byte at the configured URL subpath. Only live success writes protected rollback eligibility. Rollback selects a previously verified retained artifact and repeats live HTTP checks. A failed candidate restores and reverifies the prior verified pointer. Successful verification prints only `rivet.runtime.v1` JSON.

If the private configuration supplies `sshTarget`, the transport verifies the artifact locally before sending bounded framed data over SSH with strict host checking, batch mode and agent forwarding disabled. The destination uses its `python3` (3.12 or later), verifies the digest again, admits the release and selects the candidate. The operator then checks release metadata, asset digests and served bytes through its configured public URL, which may be an SSH-forwarded loopback URL with a different port from the destination listener. Only after that proof does the destination write the protected verified record. A failed proof restores the prior pointer and rechecks its served bytes from the operator side. Enrollment, source approval, real deployment and rollback are operator responsibilities. This worktree's tests use only temporary local roots and loopback HTTP; they do not contact an enrolled server.

For SSH, `releaseRoot` belongs to the destination filesystem. Supply a canonical absolute POSIX path with one leading slash, no trailing or repeated separators, dot/traversal components, backslashes or control characters; `/` is refused. The operator does not inspect that path locally. HOME, private configuration and artifact-cache paths still undergo local validation. A supplied empty or malformed SSH alias is an error. Without `sshTarget`, full local release-root checks apply.

On the destination, a release root beneath the login HOME or working directory must already exist, belong to the effective user and have mode 0700. HOME, the working directory and their ancestors are refused. Every root component must be free of symlinks. Credential, configuration, executable, data, runtime, cache and source-checkout boundaries remain excluded, including target-side XDG locations and their ancestors/descendants. An empty directory can enroll during initial activation; later operations require its matching owner-only environment marker. Unrelated contents, mismatched markers and unsafe control directories are refused before creating transport files. Provision the dedicated directory explicitly; the release action does not relocate it or alter another directory's ownership or permissions.

The exact-source release gate is `.temper/release-criteria.json` plus `.temper/target.yaml`: the managed target selects the Node/npm pair declared in `package.json`, builds this static site and `orbit-route` clicks the clear comparison instant before asserting instant 3 and 100% light. Local browser success is not a native Temper receipt. Rivet must retain that same-project `release` profile result for the exact submitted source SHA before protected publication.
