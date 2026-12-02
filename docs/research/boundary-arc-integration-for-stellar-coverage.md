---
forge_research: 1
topic: boundary-arc-integration-for-stellar-coverage
title: Boundary arc integration for stellar coverage
status: active
researched_at: 2026-12-02
issue: 2
job: oR-Tt47BwN3c
chosen_approach: Retain the existing Go implementation and active research decision. Compute covered area as area(star intersect P) + area(star intersect Q) - area(star intersect P intersect Q), including foreground planets only. Keep explicit containment and separation handling, circular boundary arcs and stable small-segment evaluation. Add no geometry dependency. Treat the current rational comparisons, 256-bit constructions and subsequent float64 calculations as implementation choices requiring validation, rather than an end-to-end accuracy guarantee. Preserve the retained decision's geometry error budget within the specification's total tolerance.
sources:
  - title: "Gordon and Agol: Analytic Light Curve for Mutual Transits of Two Bodies Across a Limb-darkened Star"
    url: https://arxiv.org/pdf/2207.06024
  - title: Reuleaux maintainer repository
    url: https://github.com/hippke/reuleaux
  - title: "Go Wiki: WebAssembly"
    url: https://go.dev/wiki/WebAssembly
---

# Boundary arc integration for stellar coverage

Researched by Forge on 2026-12-02 for issue #2 at repository revision `244a8a2aeff6edd3dddee7e501cb3e7caaeb7cce`. Status: active. Reuse this decision instead of researching the topic again; mark it `status: superseded` when its scope no longer applies. Research does not establish implementation, test, acceptance or deployment success.

## Problem

Compute the stellar area covered by two foreground planets, counting their shared coverage once. The checkout already implements this calculation; the decision is whether to retain its Go boundary-arc implementation rather than introduce another algorithm or dependency.

## Chosen approach

Retain the existing Go implementation and active research decision. Compute covered area as area(star intersect P) + area(star intersect Q) - area(star intersect P intersect Q), including foreground planets only. Keep explicit containment and separation handling, circular boundary arcs and stable small-segment evaluation. Add no geometry dependency. Treat the current rational comparisons, 256-bit constructions and subsequent float64 calculations as implementation choices requiring validation, rather than an end-to-end accuracy guarantee. Preserve the retained decision's geometry error budget within the specification's total tolerance.

## Why it fits

Gordon and Agol address two mutually overlapping occultors and derive a boundary-integral solution with a uniform-brightness component, matching this exhibit's coverage model. Reuleaux documents a closely related three-disk boundary construction and provides a relevant library comparison. Official Go guidance supports retaining the existing browser compilation and matching runtime boundary. These sources justify the design strategy; they do not establish this implementation's correctness.

## Constraints

- REQ-005 requires uniform-light coverage within 0.001 percentage point, with exactly 100% light for clear scenes.
- REQ-003 and REQ-009 require deterministic synchronized results computed through actual Go WebAssembly, with explicit computation failure.
- Observed repository pins are Go 1.26.4, Node 24.18.0, TypeScript 5.9.3, Vite 7.3.8 and Playwright 1.65.2.
- The admitted geometry includes finite parameter magnitudes up to 1,000,000, positive axes and radii, and periods of at least 0.000001.
- Preserve relative static hosting and an experience requiring no account, tracking, private data or paid service.
- This investigation permits reads and public research only.

## Local reuse

- docs/research/boundary-arc-integration-for-stellar-coverage.md:`chosen_approach` — active dated decision already selects boundary integration and explicit numerical error accounting.
- wasm/transit.go:Compute — applies foreground classification and stellar-clipped inclusion-exclusion, returning positions, states and light together.
- wasm/coverage.go:intersectionArea — handles containment, disjointness, boundary events and circular-segment contributions.
- wasm/coverage.go:positiveOverlap, crossings, arcWithin, segment — retain the existing arithmetic and arc-classification implementation pending numerical verification.
- wasm/transit.go:validate, DecodeRequest — existing numeric admission, required-field and two-planet validation.
- wasm/`transit_test`.go:TestUnionFixturesAgainstAnalyticArea, TestTripleDiskCoverageAgainstAnalyticArea, TestLargeDiskThinGap, TestNearlyCoincidentLargeDisksKeepHalfLight — existing analytic and difficult-geometry fixtures.
- scripts/build-wasm.mjs — pins Go 1.26.4, builds js/wasm and copies runtime support from that compiler installation.
- src/transit.ts:loadTransit — existing relative-path loader, readiness handshake, response validation and explicit startup failure.
- tests/wasm.test.ts:real compiled Go bridge computes scenes and survives invalid requests — existing compiled-module coverage and invalid-request recovery.

## Trade-offs

- With at most three disks, the number of geometric events is bounded independently of a spatial sampling resolution. Arithmetic cost still depends on precision and representation.
- Local reuse avoids another dependency and integration layer, but leaves numerical robustness and maintenance with this project.
- Reuleaux documents Python/NumPy requirements and GPL-3.0 licensing. Its repository did not establish the required stable-release, adoption and recent-maintenance criteria for direct dependency selection.
- Keeping existing code introduces no additional third-party source or paid service. Copying an alternative implementation would require a separate license assessment.
- The current omission of planets with radius below 0.0001 has a derived maximum coverage effect below 0.000002 percentage point for two disks; that allowance must remain within the total error budget.
- Go/Wasm startup size, synchronous interaction latency and representative phone performance remain unmeasured.

## Rejected alternatives

- Adopt Reuleaux directly — Its documented Python/NumPy interface does not fit the existing standard Go browser kernel. Integration and licensing work are unnecessary while a suitable local implementation exists; dependency maturity criteria were not established.
- Restore fixed spatial-strip sampling — The current implementation already avoids spatial sampling. A fixed grid can miss narrow features, and increasing its resolution alone does not establish accuracy over the admitted geometry domain. Existing thin-gap fixtures specifically exercise that risk.

## Verification implications

- Retain independent expected-value tests for ordinary crossings, clear scenes, identical disks, containment, disjoint disks, stellar clipping and genuine three-disk intersections.
- Retain repeatability, planet-order symmetry, finite light in \[0,100\], foreground-only coverage and exact clear-scene light assertions.
- Exercise internal and external tangency, major arcs, near-coincident circles, vanishing triple intersections and thin gaps at large admitted radii.
- Strengthen difficult-geometry references with independent high-precision expectations or enclosing bounds. The current thin-gap test supplies only a lower bound, not a two-sided accuracy check.
- Account for intersection construction, float64 conversion, arc classification, angle subtraction, accumulation, tiny-disk omission and final rounding. Higher precision and output clamping alone do not prove the tolerance.
- Preserve malformed JSON, missing-field, wrong-arity and invalid-parameter cases followed by a successful valid request.
- After any geometry change, run the impacted native Go tests, rebuild with the pinned compiler and run tests/wasm.test.ts against the rebuilt module. Use affected browser tests for synchronized output, relative hosting and visible loading failure.
- Reconcile obsolete strip-sampling descriptions in the OpenSpec tasks and historical research commentary during an authorized documentation update.

## Evidence

- Gordon and Agol: Analytic Light Curve for Mutual Transits of Two Bodies Across a Limb-darkened Star — <https://arxiv.org/pdf/2207.06024> — retrieved 2026-12-02 — version arXiv:2207.06024v1, July 2022 — supports: Derives a Green's-theorem boundary treatment for two overlapping occultors, including uniform emission. Supports the geometric strategy, not the numerical accuracy of the repository implementation.
- Reuleaux maintainer repository — <https://github.com/hippke/reuleaux> — retrieved 2026-12-02 — supports: Documents containment reduction, counterclockwise circular-boundary traversal and thin-segment evaluation for three-disk intersection; identifies Python/NumPy requirements and GPL-3.0 licensing. Maintainer accuracy and performance claims were not reproduced.
- Go Wiki: WebAssembly — <https://go.dev/wiki/WebAssembly> — retrieved 2026-12-02 — version Unversioned official guidance; distinguishes support-file locations through Go 1.23 — supports: Documents js/wasm compilation, browser runtime imports, Node execution and matching compiler/runtime support versions. This supports retaining the repository's existing build boundary.

## Limitations

- No files were changed, commands or examples executed, packages installed, work delegated or credentials requested. No test PASS, performance result or release approval was established.
- Exact Go 1.26.4 package documentation and tagged source retrieval failed. The official general guidance does not establish patch-specific compatibility; pinned-toolchain verification remains necessary.
- Context7 was not available. Public search and direct full-URL retrieval supplied the supporting evidence.
- The bounded library search did not establish a vetted drop-in Go alternative; this is not proof that none exists.
- This decision addresses coverage and its WebAssembly boundary. It does not reassess archive admission, SSH delivery, atomic activation, rollback or native release gates.
- Research was performed on 2026-12-02. The matching dated record already exists under docs/research/; this read-only session did not update it.
