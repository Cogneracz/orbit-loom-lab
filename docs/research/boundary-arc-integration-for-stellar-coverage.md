---
forge_research: 1
topic: boundary-arc-integration-for-stellar-coverage
title: Boundary arc integration for stellar coverage
status: active
researched_at: 2026-12-02
issue: 2
job: oR-Tt47BwN3c
chosen_approach: Reuse the existing boundary-arc implementation and retained research decision. Compute covered area as area(star intersect P) plus area(star intersect Q) minus area(star intersect P intersect Q), including foreground planets only. Preserve containment handling, rational overlap predicates, higher-precision intersection construction and stable small-segment evaluation. Add no geometry dependency. Treat numerical accuracy as a verification obligation; the arithmetic choices alone do not establish the required tolerance.
sources:
  - title: "Gordon and Agol: Analytic Light Curve for Mutual Transits of Two Bodies Across a Limb-darkened Star"
    url: https://arxiv.org/pdf/2207.06024
  - title: Reuleaux maintainer repository
    url: https://github.com/hippke/reuleaux
  - title: "Go Wiki: WebAssembly"
    url: https://go.dev/wiki/WebAssembly
---

# Boundary arc integration for stellar coverage

Researched by Forge on 2026-12-02 for issue #2 at repository revision `f6e73851e55a57647f61d33a020e138747c77ae0`. Status: active. Reuse this decision instead of researching the topic again; mark it `status: superseded` when its scope no longer applies. Research does not establish implementation, test, acceptance or deployment success.

## Problem

Compute the stellar area covered by two foreground planets without double-counting their overlap. The checkout already contains the exhibit and a Go boundary-arc implementation; the README-only description in the job evidence is stale. The decision is whether to reuse that implementation or introduce another geometry solution.

## Chosen approach

Reuse the existing boundary-arc implementation and retained research decision. Compute covered area as area(star intersect P) plus area(star intersect Q) minus area(star intersect P intersect Q), including foreground planets only. Preserve containment handling, rational overlap predicates, higher-precision intersection construction and stable small-segment evaluation. Add no geometry dependency. Treat numerical accuracy as a verification obligation; the arithmetic choices alone do not establish the required tolerance.

## Why it fits

Gordon and Agol derive boundary integration for exactly two mutually overlapping occultors, including uniform emission, matching this exhibit's coverage problem. Reuleaux documents a closely related three-disk construction and provides a concrete library comparison. Official Go guidance supports the existing compiler/runtime pairing. These sources support retaining the design; they do not prove this repository's implementation or its tests correct.

## Constraints

- REQ-005 requires uniform-light union coverage within 0.001 percentage point and exactly 100% light for clear scenes.
- REQ-003 and REQ-009 require deterministic synchronized results through real Go WebAssembly, with explicit computation failure.
- Observed pins are Go 1.26.4, Node 24.18.0, TypeScript 5.9.3, Vite 7.3.8 and Playwright 1.65.2.
- The kernel admits finite parameter magnitudes up to 1,000,000, positive axes and radii, and periods of at least 0.000001.
- Preserve relative static hosting and an experience requiring no account, tracking, private data or paid service.
- This session permits reading and research only.

## Local reuse

- docs/research/boundary-arc-integration-for-stellar-coverage.md:`chosen_approach` — active dated decision already selects the implemented geometry strategy.
- wasm/transit.go:Compute — classifies foreground crossings and combines stellar-clipped areas through inclusion-exclusion.
- wasm/coverage.go:intersectionArea — reduces containment and separation cases, selects circular boundary arcs and accumulates their areas.
- wasm/coverage.go:positiveOverlap, crossings, arcWithin, segment — existing rational comparisons, higher-precision constructions and small-segment evaluation.
- wasm/transit.go:validate, DecodeRequest — existing numerical admission and required-field validation.
- wasm/`transit_test`.go:TestUnionFixturesAgainstAnalyticArea, TestTripleDiskCoverageAgainstAnalyticArea — independent analytic fixtures already cover ordinary and genuine three-disk intersections.
- wasm/`transit_test`.go:TestLargeDiskThinGap, TestNearlyCoincidentLargeDisksKeepHalfLight, TestNearlyCoincidentSmallDisks — existing difficult-geometry regressions.
- scripts/build-wasm.mjs — pins Go 1.26.4 and copies `wasm_exec`.js from the compiler installation.
- src/transit.ts:loadTransit — existing relative-path loader, readiness handshake and response validation.
- tests/wasm.test.ts:real compiled Go bridge computes scenes and survives invalid requests — existing actual-module integration coverage.

## Trade-offs

- At most three disks produce a bounded number of geometric events, avoiding a spatial sampling resolution. Multiprecision arithmetic and allocations still require performance measurement.
- Local reuse avoids another integration layer, but the project retains responsibility for numerical robustness and maintenance.
- Reuleaux documents Python/NumPy requirements and GPL-3.0 licensing. Its fetched repository does not establish a stable v1 release, significant adoption or recent maintenance sufficient for dependency selection.
- Retaining the current implementation adds no third-party source or paid service. Copying an alternative implementation would require separate license review.
- The current omission of radii below 0.0001 has a derived maximum coverage effect below 0.000002 percentage point for two disks. That allowance and final rounding must remain within the total error budget.
- Rational predicates operate on projected float64 inputs. Subsequent float64 coordinates, angles and area accumulation still need independent accuracy checks.

## Rejected alternatives

- Adopt Reuleaux directly — Its documented Python/NumPy interface does not fit the standard Go browser kernel. Integration, maturity and licensing considerations add work while a suitable local implementation already exists. It remains a useful methodological reference.
- Replace boundary integration with fixed spatial-strip sampling — A fixed grid can miss narrow features across the admitted geometry domain. Increasing resolution alone does not establish the required error bound, and replacing the existing implementation would introduce unnecessary work.

## Verification implications

- Retain ordinary crossing, exact clear light, containment, disjointness, identical disks, stellar clipping and genuine triple-intersection fixtures.
- Retain repeatability, planet-order symmetry, foreground-only coverage, finite bounded light and malformed-request recovery checks.
- Exercise internal/external tangency, major arcs, near-coincident circles, vanishing triple intersections and thin gaps at large admitted radii.
- Strengthen TestLargeDiskThinGap with an independent upper bound or expected value: its current assertion establishes only a lower bound, so excessive light could pass.
- Account for projection, intersection construction, float64 conversion, arc classification, angle subtraction, accumulation, tiny-disk omission and output rounding when assessing tolerance.
- After authorized geometry changes, run the impacted native Go tests, rebuild with the pinned compiler and run tests/wasm.test.ts against the rebuilt module. Use affected browser tests for synchronized output, relative hosting and explicit module failure.
- Existing fixture declarations and historical ledger results do not establish a current-session test PASS.

## Evidence

- Gordon and Agol: Analytic Light Curve for Mutual Transits of Two Bodies Across a Limb-darkened Star — <https://arxiv.org/pdf/2207.06024> — retrieved 2026-12-02 — version July 14, 2022 draft — supports: Derives a Green's-theorem boundary treatment for two overlapping occultors and a uniform-emission component, supporting the geometric strategy used here.
- Reuleaux maintainer repository — <https://github.com/hippke/reuleaux> — retrieved 2026-12-02 — supports: Documents containment reduction, directed circular-boundary traversal and Taylor evaluation for thin segments in three-disk intersections; identifies Python/NumPy requirements and GPL-3.0 licensing.
- Go Wiki: WebAssembly — <https://go.dev/wiki/WebAssembly> — retrieved 2026-12-02 — version Unversioned official guidance — supports: Documents js/wasm compilation, browser runtime imports, Node execution and matching Go compiler/runtime support versions, supporting the existing build boundary.

## Limitations

- No files were changed, commands or examples executed, packages installed, work delegated or credentials requested.
- Exact Go 1.26.4 package documentation and tagged-source retrieval failed. General official guidance does not establish patch-specific compatibility.
- Context7 was unavailable; public search and direct full-URL retrieval supplied the supporting documents.
- The bounded search did not establish a vetted drop-in Go alternative; this does not prove that none exists.
- Maintainer accuracy and performance claims were not reproduced. Representative phone latency and end-to-end numerical accuracy remain unmeasured.
- Historical research descriptions of strip sampling and missing triple-intersection fixtures are stale relative to the inspected production code and tests.
- This focused decision does not reassess release security or establish acceptance, reproducibility or deployment success.
- Research date: 2026-12-02. The matching dated record already exists under docs/research/boundary-arc-integration-for-stellar-coverage.md; this read-only session did not update it.
