---
forge_research: 1
topic: boundary-arc-integration-for-stellar-coverage
title: Boundary arc integration for stellar coverage
status: active
researched_at: 2026-12-02
issue: 2
job: oR-Tt47BwN3c
chosen_approach: Replace midpoint integration with analytic circular-boundary integration for intersections of at most three disks. For the unit star S and foreground planets P and Q, calculate covered area as A(S intersect P) + A(S intersect Q) - A(S intersect P intersect Q), omitting absent foreground terms. Resolve coincident disks, containment, disjointness and tangency before constructing intersection vertices. Select the boundary arcs inside all participating disks and traverse them consistently. Evaluate area as a chord-polygon contribution plus circular-segment contributions; handle complete circles explicitly. Use stable intersection formulas, atan2-based arc angles and a bounded small-angle series for theta minus sin(theta), avoiding subtraction of large sector terms. Use standard-library math/big exact rational comparisons and higher-precision intersection construction when ordinary binary64 arithmetic cannot resolve a boundary safely. Canonically order internal geometry while preserving returned planet order. Budget combined geometry error at most pi*0.000001, corresponding to 0.0001 percentage point, with separate allowances for conversion and output rounding. Precision limits and any merging or omission of ambiguous geometry must be justified by conservative area bounds. Preserve the accepted input range; do not substitute zero light or silently fall back to the known inaccurate grid.
sources:
  - title: "Gordon and Agol: Analytic Light Curve for Mutual Transits of Two Bodies Across a Limb-darkened Star"
    url: https://arxiv.org/pdf/2207.06024
  - title: Reuleaux maintainer repository
    url: https://github.com/hippke/reuleaux
  - title: Gonum integrate/quad package documentation
    url: https://pkg.go.dev/gonum.org/v1/gonum/integrate/quad
  - title: Go standard-library math/big documentation
    url: https://pkg.go.dev/math/big
---

# Boundary arc integration for stellar coverage

Researched by Forge on 2026-12-02 for issue #2 at repository revision `895c55dbc65f0c4460d5fb02745bcf32f6beac3a`. Status: active. Reuse this decision instead of researching the topic again; mark it `status: superseded` when its scope no longer applies. Research does not establish implementation, test, acceptance or deployment success.

## Problem

REQ-005 requires foreground disk-union coverage within 0.001 percentage point. The inspected Compute implementation uses 65,536 midpoint strips without an error bound. Job evidence reports an admitted thin-gap input returning 0% despite an independent visible-area bound exceeding that tolerance. Extending tests while retaining this production integral cannot correct the failure.

## Chosen approach

Replace midpoint integration with analytic circular-boundary integration for intersections of at most three disks. For the unit star S and foreground planets P and Q, calculate covered area as A(S intersect P) + A(S intersect Q) - A(S intersect P intersect Q), omitting absent foreground terms. Resolve coincident disks, containment, disjointness and tangency before constructing intersection vertices. Select the boundary arcs inside all participating disks and traverse them consistently. Evaluate area as a chord-polygon contribution plus circular-segment contributions; handle complete circles explicitly. Use stable intersection formulas, atan2-based arc angles and a bounded small-angle series for theta minus sin(theta), avoiding subtraction of large sector terms. Use standard-library math/big exact rational comparisons and higher-precision intersection construction when ordinary binary64 arithmetic cannot resolve a boundary safely. Canonically order internal geometry while preserving returned planet order. Budget combined geometry error at most pi\*0.000001, corresponding to 0.0001 percentage point, with separate allowances for conversion and output rounding. Precision limits and any merging or omission of ambiguous geometry must be justified by conservative area bounds. Preserve the accepted input range; do not substitute zero light or silently fall back to the known inaccurate grid.

## Why it fits

This changes the failing production algorithm while retaining the existing application and WebAssembly interface. The original mutual-transit paper establishes boundary integration for exactly two overlapping occultors, including uniform emission. Reuleaux documents a relevant three-disk boundary method and stable thin-segment evaluation. The proposed Go implementation is an engineering adaptation of those methods, not a claim that either source certifies Orbit Loom's full numeric domain. Using standard Go arithmetic facilities avoids a Python runtime, cgo or a new visitor service.

## Constraints

- Preserve the admitted input domain: finite magnitudes at most 1,000,000, positive axis and radius, period at least 0.000001, and exactly two orbits. Radius currently has no positive lower bound.
- Preserve the projected orbit model, foreground rule, synchronized Scene result, deterministic behavior and six-decimal light rounding.
- Keep Compute(Request) (Scene, error), the JSON scene/error envelope and actual standard Go WebAssembly execution.
- REQ-005 requires absolute light error at most 0.001 percentage point, equivalent to stellar-area error at most pi\*0.00001 before accounting for rounding.
- Observed repository pins are Go 1.26.4, Node 24.18.0, TypeScript 5.9.3, Vite 7.3.8 and Playwright 1.65.2. Installed versions were not verified.
- Retain relative static hosting and the public experience without accounts, tracking, private data or paid services.
- The current design prohibits unbounded iterative solvers. Numerical precision and exceptional-case handling must have documented deterministic bounds.
- This session is read-only: no files changed, commands run, examples executed, packages installed or work delegated.

## Local reuse

- wasm/transit.go:Compute — retain projection, planet records and clear-scene fast path; replace its fixed-strip coverage calculation.
- wasm/transit.go:validate, finiteBounded, DecodeRequest — preserve the existing admission domain and malformed-request handling.
- wasm/`transit_test`.go:TestUnionFixturesAgainstAnalyticArea — retain independent containment, disjoint, overlap, stellar-edge and covering fixtures.
- wasm/`transit_test`.go:TestTripleDiskCoverageAgainstAnalyticArea — retain genuine triple-overlap, tangency, repeatability and planet-order checks.
- wasm/`bridge_js`.go:main — retain the JSON callback, readiness handshake and error envelope.
- src/transit.ts:loadTransit — retain real-Wasm loading and typed scene validation without adding JavaScript geometry.
- tests/wasm.test.ts:real compiled Go bridge computes scenes and survives invalid requests — extend the existing compiled-module regression coverage.
- scripts/build-wasm.mjs — retain the pinned compiler, CGO-disabled js/wasm build and matching runtime support script.
- openspec/changes/issue-2-orbit-loom-inspect-and-share-fictional/specs/transit-exhibit/spec.md:REQ-005 — retain the numerical contract; the fixed-strip choice in design.md must be revised.

## Trade-offs

- For exactly two planets, the number of circle pairs and boundary events is constant: each three-disk calculation has at most six candidate pair-intersection points. Work follows geometry rather than a fixed spatial sampling grid.
- Topology handling and stable arithmetic require more implementation effort than midpoint integration. The project owns the adaptation, degenerate cases and numerical error analysis.
- Higher-precision fallback adds arithmetic cost and allocations. Define a bounded precision policy and measure actual Go/Wasm interaction latency; no source benchmark establishes browser performance.
- The inspected Reuleaux repository documents Python/NumPy, GPL-3.0 and zero stars; it does not establish a stable v1 release or sufficient adoption for direct dependency selection. Use its method as a reference without copying its code.
- Go's math/big is a maintained standard-library facility under BSD-3-Clause. It supplies arithmetic primitives, not circle topology or arbitrary-precision trigonometric functions.
- Gonum's fetched quad documentation exposes fixed quadrature, not a geometry-aware accuracy guarantee. Adding it would leave narrow-feature detection and coverage correctness with this project.
- No paid service is required. Costs are implementation, numerical review, tests and potential WebAssembly size or latency increases.

## Rejected alternatives

- Retain or increase the fixed midpoint grid and add analytic tests — The reported failure invalidates retaining the current kernel. Increasing a fixed count supplies no domain-wide guarantee that a narrower admitted visible region will be sampled; tests alone do not repair production coverage.
- Use generic adaptive quadrature driven only by sampled error estimates — Sample agreement cannot establish that an unsampled gap is absent. A defensible numerical alternative would also need explicit boundary partitioning, stable arithmetic and conservative error accounting. With only three circles and uniform emission, analytic boundary integration removes the spatial quadrature error.
- Adopt Reuleaux directly as the production dependency — Its documented Python/NumPy interface does not fit the standard Go js/wasm kernel. Direct adoption or source translation introduces runtime or licensing work, and the retrieved repository does not satisfy the project's preferred maturity and adoption criteria.

## Verification implications

- Add the exact reviewed thin-gap request when available. Run its regression against the unfixed kernel first and confirm failure for the expected accuracy reason; this session did not execute it.
- A separately derived admitted regression uses time 0 and two orbits with axis 1000000, period 8, epochs -1 and 1, impact 0, and common radius r = R - 0.00001, where R = 1000000\*sin(pi/4). Define h = R-r from the actual projected binary64 geometry. Both planets are foreground with centers near (+R,0) and (-R,0). The stellar strip |x| \< h is uncovered, giving an independent visible-area lower bound 2\*(h\*sqrt(1-h\*h)+asin(h)), or approximately 0.001273 percentage point of light. Its narrow gap lies between the existing central midpoint columns. This is a proposed mathematical fixture, not an observed test result.
- For full accuracy assertions on large-radius thin gaps, use independently computed high-precision reference values or enclosing bounds. The existing binary64 circle-lens helper can itself lose precision in this regime.
- Exercise normal crossing, clear and malformed requests, plus identical circles, concentric containment, internal/external tangency, major arcs, clipped triple overlap and empty triple intersection despite pairwise intersections.
- Test large radii and coordinates near admitted bounds, extremely small positive radii, near-coincident boundaries, gap translations and rotations, and gaps just above and below the required error threshold. Any discarded feature must have an explicit area bound.
- Require finite light in \[0,100\], exactly 100 for clear scenes, repeated-result equality and exact planet-order symmetry. Verify numerical results against the original 0.001 percentage-point requirement without weakening existing assertions.
- Document the combined error budget for topology uncertainty, intersection coordinates, segment-series truncation, accumulation, conversion and rounding. A larger precision setting alone is not an error proof; math/big supplies no trigonometric error certificate.
- After implementation, run impacted native Go geometry tests, rebuild with the pinned Go 1.26.4 toolchain, and run tests/wasm.test.ts against the newly compiled module. Confirm malformed requests still permit a subsequent valid computation.
- Use the existing browser checks for synchronized outputs, explicit module failure and relative-path loading. Measure representative mobile calculation latency before claiming the correction is responsive.
- Persist this dated decision under docs/research/boundary-arc-integration-for-stellar-coverage.md and supersede the earlier decisions' production-kernel retention advice. Retain their independent analytic verification guidance.

## Evidence

- Gordon and Agol: Analytic Light Curve for Mutual Transits of Two Bodies Across a Limb-darkened Star — <https://arxiv.org/pdf/2207.06024> — retrieved 2026-12-02 — version arXiv:2207.06024v1, July 2022 — supports: Establishes Green's-theorem boundary integration for two mutually overlapping occultors, includes the uniform-emission primitive, and discusses stable intersection angles using atan2 and a carefully parenthesized Heron formula. It supports replacing spatial sampling with boundary geometry, not an accuracy guarantee for this Go adaptation.
- Reuleaux maintainer repository — <https://github.com/hippke/reuleaux> — retrieved 2026-12-02 — supports: Documents containment reduction, pair-intersection vertices, directed boundary traversal, atan2 angles and Taylor evaluation for thin circular segments. Documents Python/NumPy requirements, GPL-3.0 and independent-quadrature testing. Its stability and benchmark figures are maintainer reports, not results reproduced here.
- Gonum integrate/quad package documentation — <https://pkg.go.dev/gonum.org/v1/gonum/integrate/quad> — retrieved 2026-12-02 — version v0.17.0 as rendered; page warns it is not the latest module version — supports: Documents Fixed as an n-point quadrature approximation, with serial evaluation available. It does not provide disk-boundary detection or the required coverage error guarantee. The rendered version is pre-v1 and BSD-3-Clause.
- Go standard-library math/big documentation — <https://pkg.go.dev/math/big> — retrieved 2026-12-02 — version go1.27.4 as rendered; exact go1.26.4 fetch failed — supports: Documents exact float64-to-Rat conversion, configurable Float precision and rounding, and rounded square roots. The relevant APIs predate Go 1.26; Float.Sqrt does not define Acc(). These facilities support robust predicates and intersection construction, but do not supply a complete geometry algorithm.

## Limitations

- No implementation, correctness test, performance measurement or build was executed. Ready means the retrieved evidence supports the design decision; it does not establish implementation correctness or test PASS.
- The reviewed thin-gap input's exact numeric request was absent from the supplied evidence and inspected wasm tests. The additional fixture above was derived independently and remains unexecuted.
- Exact Go 1.26.4 math/big documentation could not be fetched. The successfully retrieved documentation identifies older introduction dates for the proposed APIs; pinned-version compilation remains required.
- The newer three-disk paper, maintainer working notes and GSL documentation fetches failed and are excluded from supporting sources. No further pages were opened after the eight-distinct-URL ceiling, counting failed fetches conservatively.
- Context7 was not available among the exposed tools. Public search and direct URL retrieval provided supporting evidence. The agent-reach skill file was inaccessible through the confined repository read interface.
- This bounded search found relevant mathematical methods and reference implementations, but did not establish a suitable mature Go transit dependency. It is not an exhaustive claim that none exists.
- Prepared on 2026-12-02. Repository persistence and superseding older research records remain follow-up work because this session prohibits writes.
