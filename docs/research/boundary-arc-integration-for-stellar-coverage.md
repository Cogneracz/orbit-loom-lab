---
forge_research: 1
topic: boundary-arc-integration-for-stellar-coverage
title: Boundary arc integration for stellar coverage
status: active
researched_at: 2026-12-02
issue: 2
job: oR-Tt47BwN3c
chosen_approach: Reuse the existing Go boundary-arc implementation and its retained research decision. Compute covered area as A(star intersect P) + A(star intersect Q) - A(star intersect P intersect Q), including only foreground planets. Keep explicit containment and disjointness handling, rational predicates, higher-precision intersection construction, and chord-plus-circular-segment area evaluation. Do not introduce another geometry library or restore spatial sampling. Treat the current fixed 256-bit construction and subsequent float64 conversion as implementation choices requiring validation, rather than a numerical guarantee. Preserve the existing geometry error budget of 0.0001 percentage point within the required 0.001 total tolerance, accounting for coordinate conversion, arc classification, accumulation, omitted tiny disks and final rounding.
sources:
  - title: "Gordon and Agol: Analytic Light Curve for Mutual Transits of Two Bodies Across a Limb-darkened Star"
    url: https://arxiv.org/pdf/2207.06024
  - title: Reuleaux maintainer repository
    url: https://github.com/hippke/reuleaux
  - title: Go standard-library math/big documentation
    url: https://pkg.go.dev/math/big
  - title: "Go Wiki: WebAssembly"
    url: https://go.dev/wiki/WebAssembly
---

# Boundary arc integration for stellar coverage

Researched by Forge on 2026-12-02 for issue #2 at repository revision `fd4a4296b22adeb8c034f79766dc0d8f5a1385ed`. Status: active. Reuse this decision instead of researching the topic again; mark it `status: superseded` when its scope no longer applies. Research does not establish implementation, test, acceptance or deployment success.

## Problem

The checkout already contains the exhibit, WebAssembly computation, tests and research records. The remaining design decision is whether to retain its circular boundary algorithm for foreground disk coverage. REQ-005 requires overlapping planets to count once and light error to remain within 0.001 percentage point, including difficult admitted geometries.

## Chosen approach

Reuse the existing Go boundary-arc implementation and its retained research decision. Compute covered area as A(star intersect P) + A(star intersect Q) - A(star intersect P intersect Q), including only foreground planets. Keep explicit containment and disjointness handling, rational predicates, higher-precision intersection construction, and chord-plus-circular-segment area evaluation. Do not introduce another geometry library or restore spatial sampling. Treat the current fixed 256-bit construction and subsequent float64 conversion as implementation choices requiring validation, rather than a numerical guarantee. Preserve the existing geometry error budget of 0.0001 percentage point within the required 0.001 total tolerance, accounting for coordinate conversion, arc classification, accumulation, omitted tiny disks and final rounding.

## Why it fits

Gordon and Agol address exactly two mutually overlapping occultors and derive a uniform-emission boundary integral, matching this exhibit's coverage problem. Reuleaux documents a closely related three-disk boundary construction and stable thin-segment evaluation. These support the mathematical strategy already present in the repository. Go's arithmetic facilities and official WebAssembly guidance support retaining the current language and runtime boundary. This is a ready design recommendation, not certification that the inspected implementation satisfies every admitted input.

## Constraints

- Exactly two fictional planets, a unit stellar disk and uniform stellar brightness.
- Preserve deterministic projection, foreground classification, planet order, six-decimal light rounding and exactly 100% light for clear scenes.
- Preserve the admitted input domain: finite magnitudes at most 1,000,000, positive axes and radii, and periods at least 0.000001.
- Use actual standard Go WebAssembly without a JavaScript geometry substitute or unbounded iterative solver.
- Observed repository pins are Go 1.26.4, Node 24.18.0, TypeScript 5.9.3, Vite 7.3.8 and Playwright 1.65.2; installed versions were not checked.
- Retain relative static hosting and an experience requiring no account, tracking, private data or paid service.
- This investigation permits reads and public research only.

## Local reuse

- docs/research/boundary-arc-integration-for-stellar-coverage.md:`chosen_approach` — existing active decision already recommends boundary integration and explicit numerical error accounting.
- wasm/transit.go:Compute — already applies foreground filtering and stellar-clipped inclusion-exclusion.
- wasm/coverage.go:intersectionArea — existing implementation handles containment, disjointness, boundary events and circular segment contributions.
- wasm/coverage.go:distanceSquared, within, crossings, segment — reuse exact rational comparisons, higher-precision intersection construction and small-angle evaluation.
- wasm/transit.go:validate, DecodeRequest — preserve existing admission and malformed-input contracts.
- wasm/`transit_test`.go:TestUnionFixturesAgainstAnalyticArea, TestTripleDiskCoverageAgainstAnalyticArea, TestLargeDiskThinGap, TestNearlyCoincidentLargeDisksKeepHalfLight — existing independent fixtures and difficult geometries.
- wasm/`bridge_js`.go:main; src/transit.ts:loadTransit — retain the JSON bridge, readiness handshake, typed response validation and explicit loading failure.
- scripts/build-wasm.mjs — retain the pinned Go compiler, js/wasm target and runtime support copied from the same toolchain.
- tests/wasm.test.ts:real compiled Go bridge computes scenes and survives invalid requests — existing compiled-module verification includes malformed-request recovery and thin-gap coverage.

## Trade-offs

- With at most three disks, geometry involves a constant number of circle pairs and boundary events. Arithmetic cost still depends on precision and operand representation.
- Reusing existing code avoids dependency and integration costs, but the project retains responsibility for topology handling, rounding analysis and independent verification.
- Exact predicates operate on represented coordinates. Exact comparison of a midpoint after float64 rounding does not prove that the rounded midpoint selected the mathematically correct arc.
- The implementation does not explicitly canonicalize internal disk ordering. Existing symmetry fixtures are useful, but broader order-invariance checks remain appropriate.
- The current radius-below-0.0001 omission has an independently derived upper bound: two omitted disks reduce light by less than 100 times 2 times 0.0001 squared, or 0.000002 percentage point. That allowance must remain part of the total error budget.
- The fetched Go package documentation identifies BSD-3-Clause licensing and substantial adoption. Standard-library reuse adds no external runtime dependency.
- Reuleaux documents Python and NumPy requirements, GPL-3.0 licensing and zero repository stars. The retrieved material does not establish a stable v1 release, sufficient adoption or maintenance history for direct dependency selection. Use its mathematical description as reference; assess licensing before any source-code reuse.
- No paid service is required. Remaining costs are numerical review, regression tests and measuring Go/Wasm startup size and interaction latency.

## Rejected alternatives

- Restore or increase the former fixed midpoint sampling grid — The retained research records document a thin-gap failure, and a fixed grid can miss narrow admitted features. Increasing sample count alone supplies no domain-wide error guarantee. The current boundary implementation already avoids spatial sampling.
- Adopt Reuleaux directly — Its documented Python/NumPy interface does not fit the existing standard Go js/wasm kernel. It adds integration and GPL licensing considerations, while maturity and adoption criteria were not established. The local implementation already uses the relevant mathematical approach.

## Verification implications

- Retain expected-use coverage for normal crossing, clear scenes, identical disks, containment, disjoint disks and partial stellar clipping against independent analytic values.
- Extend boundary coverage for major arcs, near-coincident circles, internal and external tangency, empty triple intersections despite pairwise intersections, and translated or rotated thin gaps near the admitted bounds.
- Test radii immediately below, at and above 0.0001. Confirm that coverage omission remains bounded and does not change the independently computed crossing state.
- Use independent high-precision reference values or enclosing area bounds for difficult large-radius cases. The binary64 circle-lens test helper can itself lose precision; the existing thin-gap lower bound is not a two-sided accuracy check.
- Account explicitly for the 256-bit construction, conversion to float64, midpoint classification, angle subtraction, segment-series truncation and accumulation. Increasing precision or clamping final light does not establish correctness.
- Require finite light in \[0,100\], exact clear-scene light, repeatability and planet-order symmetry across representative and adversarial inputs.
- Preserve error cases for malformed JSON, missing fields, wrong planet count and invalid numeric parameters, followed by a successful valid request.
- After any geometry change, run the impacted native Go tests, rebuild with Go 1.26.4, and run tests/wasm.test.ts against the newly compiled module. Existing browser checks should verify synchronized output, relative-path loading and visible module failure.
- Reconcile stale sampling descriptions in the OpenSpec tasks and historical implementation ledger with the current boundary-arc code during an authorized documentation update. Historical test claims do not establish current-source PASS.

## Evidence

- Gordon and Agol: Analytic Light Curve for Mutual Transits of Two Bodies Across a Limb-darkened Star — <https://arxiv.org/pdf/2207.06024> — retrieved 2026-12-02 — version arXiv:2207.06024v1, July 2022 — supports: Derives a Green's-theorem boundary treatment for two mutually overlapping occultors, including a uniform-emission primitive. This supports the exhibit's boundary-area strategy without establishing the accuracy of its Go implementation.
- Reuleaux maintainer repository — <https://github.com/hippke/reuleaux> — retrieved 2026-12-02 — supports: Documents three-circle overlap using containment reduction, counterclockwise boundary traversal, atan2 angles and Taylor evaluation for thin segments. Documents Python/NumPy requirements and GPL-3.0 licensing; reported accuracy and performance were not reproduced.
- Go standard-library math/big documentation — <https://pkg.go.dev/math/big> — retrieved 2026-12-02 — version Rendered documentation: go1.27.4; pinned go1.26.4 documentation fetch failed — supports: Documents exact finite float64-to-Rat conversion, configurable Float precision and square-root operations. These support the existing arithmetic building blocks, but supply neither circle topology nor an end-to-end coverage error proof.
- Go Wiki: WebAssembly — <https://go.dev/wiki/WebAssembly> — retrieved 2026-12-02 — version Unversioned official guidance; distinguishes support-file locations through Go 1.23 — supports: Documents browser compilation with GOOS=js and GOARCH=wasm, runtime support from lib/wasm, matching compiler/runtime versions and Node execution. This supports retaining the repository's existing build and real-module testing boundary.

## Limitations

- No files were changed, commands or examples executed, packages installed, work delegated or credentials requested. No correctness, performance, build or deployment result was established.
- This decision addresses coverage and its existing WebAssembly integration. It does not certify the separate release, SSH, archive-admission or native acceptance-gate mechanisms.
- The exact Go 1.26.4 documentation URL was unavailable. The successfully retrieved newer documentation supports the API concepts; compatibility remains subject to pinned-toolchain verification.
- Context7 was not exposed among available tools. Public search and direct full-URL retrieval supplied the supporting evidence.
- The agent-reach skill file lies outside the available linked-worktree read interface and could not be inspected.
- Research completed on 2026-12-02. The matching dated record already exists at docs/research/boundary-arc-integration-for-stellar-coverage.md; this read-only session did not update it.
